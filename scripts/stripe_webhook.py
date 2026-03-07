#!/usr/bin/env python3
"""
DealsOnRent — Stripe Webhook + Auto-Fulfillment Server
Listens for successful Stripe checkouts and emails the deal sheet automatically.

Run:
  python3 scripts/stripe_webhook.py

Runs on port 4242 by default (set WEBHOOK_PORT in .env to override).
Expose publicly via: cloudflare tunnel, ngrok, or VPS.
"""

import json
import logging
import os
import smtplib
import sqlite3
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import stripe
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

BASE        = Path(__file__).resolve().parent.parent
SHEETS_DIR  = BASE / 'sheets'
DATA_DIR    = BASE / 'data'
LOGS_DIR    = BASE / 'logs'
LOGS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s',
    handlers=[
        logging.FileHandler(LOGS_DIR / 'webhook.log'),
        logging.StreamHandler(),
    ]
)
log = logging.getLogger(__name__)

stripe.api_key          = os.getenv('STRIPE_SECRET_KEY', '')
WEBHOOK_SECRET          = os.getenv('STRIPE_WEBHOOK_SECRET', '')
GMAIL_ADDRESS           = os.getenv('GMAIL_ADDRESS', '')
GMAIL_APP_PASSWORD      = os.getenv('GMAIL_APP_PASSWORD', '')
SUPPORT_EMAIL           = os.getenv('SUPPORT_EMAIL', 'support@dealsonrent.com')
BUSINESS_NAME           = os.getenv('BUSINESS_NAME', 'DealsOnRent')
PORT                    = int(os.getenv('WEBHOOK_PORT', 4242))

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db():
    db = sqlite3.connect(DATA_DIR / 'orders.db')
    db.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        stripe_session_id TEXT UNIQUE,
        customer_email TEXT,
        tier TEXT,
        city TEXT,
        amount_cents INTEGER,
        fulfilled INTEGER DEFAULT 0,
        created_at TEXT
    )''')
    db.commit()
    return db


# ---------------------------------------------------------------------------
# Tier → deal sheet mapping
# ---------------------------------------------------------------------------

TIER_CONFIG = {
    'quick_look': {
        'label': 'Quick Look — Top 10 Deals',
        'price': '$9',
        'cities': 1,
        'limit': 10,
    },
    'city_report': {
        'label': 'City Report — 100+ Deals',
        'price': '$29',
        'cities': 1,
        'limit': None,
    },
    'metro_bundle': {
        'label': 'Metro Bundle — 3 Cities',
        'price': '$49',
        'cities': 3,
        'limit': None,
    },
    'national_pack': {
        'label': 'National Pack — All Cities',
        'price': '$99',
        'cities': 999,
        'limit': None,
    },
    'monthly_sub': {
        'label': 'Weekly Updates — Monthly Subscription',
        'price': '$9.99/mo',
        'cities': 1,
        'limit': None,
    },
}


def find_sheets(city, max_cities, brand='dealsonrent'):
    """Return the most recent sheet file(s) for the given city/brand."""
    sheets = []
    if city:
        # Look for brand+city match first
        pattern = f'{brand}-{city.lower().replace(" ", "-")}-*.xlsx'
        matches = sorted(SHEETS_DIR.glob(pattern), reverse=True)
        if matches:
            sheets.append(matches[0])

    if not sheets:
        # Fall back to any dealsonrent sheet
        all_sheets = sorted(SHEETS_DIR.glob('dealsonrent-*.xlsx'), reverse=True)
        seen_cities = set()
        for s in all_sheets:
            # Extract city slug from filename
            parts = s.stem.split('-')
            if len(parts) >= 3:
                city_slug = '-'.join(parts[1:-1])  # strip brand prefix + date suffix
                if city_slug not in seen_cities:
                    sheets.append(s)
                    seen_cities.add(city_slug)
                    if len(sheets) >= max_cities:
                        break

    return sheets[:max_cities]


# ---------------------------------------------------------------------------
# Email fulfillment
# ---------------------------------------------------------------------------

EMAIL_HTML = """\
<!DOCTYPE html>
<html>
<body style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px;color:#333;">
  <div style="background:#1a1a2e;padding:20px;border-radius:8px 8px 0 0;text-align:center;">
    <h1 style="color:#fff;margin:0;">{brand_name}</h1>
    <p style="color:#a0aec0;margin:5px 0 0;">Your deal sheet is ready</p>
  </div>
  <div style="background:#f8f9fa;padding:30px;border-radius:0 0 8px 8px;">
    <h2 style="color:#1a1a2e;">Thanks for your order! 🏠</h2>
    <p>Your <strong>{tier_label}</strong> deal sheet is attached to this email.</p>
    <p>What's inside:</p>
    <ul>
      <li>Verified move-in specials</li>
      <li>Free months &amp; waived deposits</li>
      <li>Price drops vs. listed rates</li>
      <li>Leasing office contact info</li>
      <li>Negotiation tips &amp; move-in checklist</li>
    </ul>
    <p style="margin-top:25px;">
      <a href="https://clawed100.github.io/dealsonrent/explorer.html"
         style="background:#4CAF50;color:#fff;padding:12px 24px;text-decoration:none;border-radius:5px;">
        Browse the Free Explorer
      </a>
    </p>
    <hr style="margin:25px 0;border:none;border-top:1px solid #dee2e6;">
    <p style="font-size:12px;color:#6c757d;">
      Questions? Reply to this email or contact {support_email}<br>
      {business_name} · Austin, TX · <a href="https://clawed100.github.io/dealsonrent/terms.html">Terms</a>
    </p>
  </div>
</body>
</html>
"""


def send_fulfillment_email(customer_email, tier, city, sheets):
    cfg        = TIER_CONFIG.get(tier, {})
    tier_label = cfg.get('label', tier)

    msg = MIMEMultipart('mixed')
    msg['From']    = f'{BUSINESS_NAME} <{GMAIL_ADDRESS}>'
    msg['To']      = customer_email
    msg['Subject'] = f'Your {tier_label} — {BUSINESS_NAME}'
    msg['Reply-To'] = SUPPORT_EMAIL

    html_body = EMAIL_HTML.format(
        brand_name=BUSINESS_NAME,
        tier_label=tier_label,
        support_email=SUPPORT_EMAIL,
        business_name=BUSINESS_NAME,
    )
    msg.attach(MIMEText(html_body, 'html'))

    if sheets:
        for sheet_path in sheets:
            with open(sheet_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename="{sheet_path.name}"')
            msg.attach(part)
    else:
        log.warning(f'No sheets found for tier={tier} city={city}')

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            smtp.sendmail(GMAIL_ADDRESS, customer_email, msg.as_string())
        log.info(f'Email sent to {customer_email} ({tier}, {len(sheets)} attachment(s))')
        return True
    except Exception as e:
        log.error(f'Email failed for {customer_email}: {e}')
        return False


# ---------------------------------------------------------------------------
# Fulfillment entry point
# ---------------------------------------------------------------------------

def fulfill_order(session):
    email     = session.get('customer_details', {}).get('email') or session.get('customer_email')
    metadata  = session.get('metadata', {})
    tier      = metadata.get('tier', 'city_report')
    city      = metadata.get('city')  # optional — if not set, use best available
    amount    = session.get('amount_total', 0)
    session_id = session.get('id')

    if not email:
        log.error(f'No email in session {session_id}')
        return False

    cfg        = TIER_CONFIG.get(tier, TIER_CONFIG['city_report'])
    max_cities = cfg['cities']
    sheets     = find_sheets(city, max_cities)

    success = send_fulfillment_email(email, tier, city, sheets)

    db = get_db()
    db.execute(
        'INSERT OR REPLACE INTO orders '
        '(stripe_session_id, customer_email, tier, city, amount_cents, fulfilled, created_at) '
        'VALUES (?,?,?,?,?,?,?)',
        (session_id, email, tier, city, amount, int(success), datetime.utcnow().isoformat())
    )
    db.commit()
    db.close()

    return success


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/webhook', methods=['POST'])
def stripe_webhook():
    payload = request.get_data()
    sig     = request.headers.get('Stripe-Signature', '')

    try:
        if WEBHOOK_SECRET:
            event = stripe.Webhook.construct_event(payload, sig, WEBHOOK_SECRET)
        else:
            event = json.loads(payload)
            log.warning('No webhook secret — skipping signature verification')
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        log.error(f'Webhook signature error: {e}')
        return jsonify({'error': str(e)}), 400

    event_type = event.get('type')
    log.info(f'Webhook received: {event_type}')

    if event_type == 'checkout.session.completed':
        session = event['data']['object']
        payment_status = session.get('payment_status')
        if payment_status == 'paid':
            success = fulfill_order(session)
            if not success:
                return jsonify({'error': 'fulfillment failed'}), 500

    return jsonify({'status': 'ok'}), 200


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': BUSINESS_NAME + ' webhook', 'port': PORT})


@app.route('/orders', methods=['GET'])
def orders():
    """Simple order log — restrict to localhost in production."""
    if request.remote_addr not in ('127.0.0.1', '::1'):
        return jsonify({'error': 'local only'}), 403
    db = get_db()
    rows = db.execute(
        'SELECT stripe_session_id, customer_email, tier, city, amount_cents, fulfilled, created_at '
        'FROM orders ORDER BY created_at DESC LIMIT 50'
    ).fetchall()
    db.close()
    cols = ['session_id', 'email', 'tier', 'city', 'amount_cents', 'fulfilled', 'created_at']
    return jsonify([dict(zip(cols, r)) for r in rows])


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    log.info(f'Starting {BUSINESS_NAME} webhook server on port {PORT}')
    log.info(f'Sheets directory: {SHEETS_DIR} ({len(list(SHEETS_DIR.glob("*.xlsx")))} files)')
    if not WEBHOOK_SECRET:
        log.warning('STRIPE_WEBHOOK_SECRET not set — signature verification disabled')
    if not GMAIL_APP_PASSWORD:
        log.warning('GMAIL_APP_PASSWORD not set — email delivery will fail')
    app.run(host='0.0.0.0', port=PORT, debug=False)
