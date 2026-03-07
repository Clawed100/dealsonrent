#!/usr/bin/env python3
"""
DealsOnRent Stripe Setup
Creates products, prices, and payment links in your Stripe account.

Usage:
  python stripe_setup.py --setup     # Create all products and prices
  python stripe_setup.py --links     # Generate payment links
  python stripe_setup.py --status    # Check current products

Requires: pip install stripe python-dotenv --break-system-packages
Set STRIPE_SECRET_KEY in .env
"""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import stripe
except ImportError:
    print('Install stripe: pip install stripe --break-system-packages')
    sys.exit(1)

stripe.api_key = os.getenv('STRIPE_SECRET_KEY', '')
if not stripe.api_key:
    print('Set STRIPE_SECRET_KEY in .env')
    sys.exit(1)

BASE = Path(__file__).resolve().parent.parent

PRODUCTS = [
    {
        'name': 'Quick Look — Top 10 Deals',
        'description': 'Top 10 apartment move-in specials for your selected city with leasing office contact info.',
        'price_cents': 900,
        'recurring': False,
        'metadata': {'tier': 'quick_look'},
    },
    {
        'name': 'City Report — 100+ Deals',
        'description': '100+ verified apartment move-in specials for your city. Includes negotiation script and move-in checklist.',
        'price_cents': 2900,
        'recurring': False,
        'metadata': {'tier': 'city_report'},
    },
    {
        'name': 'Metro Bundle — 3 Cities',
        'description': 'Full deal reports for 3 cities. 100+ deals per city with all extras.',
        'price_cents': 4900,
        'recurring': False,
        'metadata': {'tier': 'metro_bundle'},
    },
    {
        'name': 'National Pack — All Cities',
        'description': 'Every city we cover (200+). Complete database access for relocators and investors.',
        'price_cents': 9900,
        'recurring': False,
        'metadata': {'tier': 'national_pack'},
    },
    {
        'name': 'Weekly Updates — Monthly Subscription',
        'description': 'Fresh deal sheet for your city every Monday. Cancel anytime.',
        'price_cents': 999,
        'recurring': True,
        'metadata': {'tier': 'monthly_sub'},
    },
]


def setup_products():
    """Create all products and prices in Stripe."""
    print('\n=== Creating Stripe Products ===\n')
    results = {}

    for p in PRODUCTS:
        try:
            # Create product
            product = stripe.Product.create(
                name=p['name'],
                description=p['description'],
                metadata=p['metadata'],
                statement_descriptor='DEALSONRENT',
            )
            print(f'[OK] Product: {p["name"]} ({product.id})')

            # Create price
            price_params = {
                'product': product.id,
                'unit_amount': p['price_cents'],
                'currency': 'usd',
                'metadata': p['metadata'],
            }
            if p['recurring']:
                price_params['recurring'] = {'interval': 'month'}

            price = stripe.Price.create(**price_params)
            print(f'     Price: ${p["price_cents"]/100:.2f} ({price.id})')

            results[p['metadata']['tier']] = {
                'product_id': product.id,
                'price_id': price.id,
                'amount': p['price_cents'],
            }

        except stripe.error.StripeError as e:
            print(f'[ERROR] {p["name"]}: {e}')

    # Save IDs for reference
    config_path = BASE / 'data' / 'stripe_config.json'
    with open(config_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f'\nConfig saved: {config_path}')

    return results


def create_payment_links(config=None):
    """Create Stripe Payment Links for each product."""
    config_path = BASE / 'data' / 'stripe_config.json'
    if not config:
        if config_path.exists():
            config = json.loads(config_path.read_text())
        else:
            print('Run --setup first')
            return

    print('\n=== Creating Payment Links ===\n')
    links = {}

    for tier, info in config.items():
        try:
            link = stripe.PaymentLink.create(
                line_items=[{'price': info['price_id'], 'quantity': 1}],
                after_completion={'type': 'redirect', 'redirect': {'url': 'https://clawed100.github.io/dealsonrent/success.html'}},
                metadata={'tier': tier},
                payment_method_types=['card'],
            )
            links[tier] = link.url
            print(f'[OK] {tier}: {link.url}')
        except stripe.error.StripeError as e:
            print(f'[ERROR] {tier}: {e}')

    # Save links
    links_path = BASE / 'data' / 'stripe_links.json'
    with open(links_path, 'w') as f:
        json.dump(links, f, indent=2)
    print(f'\nLinks saved: {links_path}')
    print('\nPaste these URLs into your website checkout buttons!')


def check_status():
    """Check existing Stripe products."""
    print('\n=== Stripe Products ===\n')
    products = stripe.Product.list(limit=20)
    for p in products:
        prices = stripe.Price.list(product=p.id, limit=5)
        for price in prices:
            recurring = ' /month' if price.recurring else ' one-time'
            print(f'  {p.name}: ${price.unit_amount/100:.2f}{recurring} (price: {price.id})')


def main():
    parser = argparse.ArgumentParser(description='DealsOnRent Stripe Setup')
    parser.add_argument('--setup', action='store_true', help='Create products and prices')
    parser.add_argument('--links', action='store_true', help='Generate payment links')
    parser.add_argument('--status', action='store_true', help='Check current products')
    args = parser.parse_args()

    if args.setup:
        config = setup_products()
        create_payment_links(config)
    elif args.links:
        create_payment_links()
    elif args.status:
        check_status()
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
