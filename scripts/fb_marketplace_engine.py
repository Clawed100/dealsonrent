#!/usr/bin/env python3
"""
DealsOnRent — FB Marketplace Lead Engine
Generates ready-to-post listings for all 7 brands.
Outputs: data/fb_listings.json + printable markdown in data/fb_listings.md

Usage:
  python3 scripts/fb_marketplace_engine.py          # All brands
  python3 scripts/fb_marketplace_engine.py --brand dealsonrent
  python3 scripts/fb_marketplace_engine.py --city Houston
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

BASE     = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / 'data'
DATA_DIR.mkdir(exist_ok=True)

BASE_URL = 'https://clawed100.github.io/dealsonrent'

BRANDS = {
    'dealsonrent': {
        'name':        'DealsOnRent',
        'tagline':     'Apartment move-in specials & price drops',
        'emoji':       '🏠',
        'category':    'Housing',
        'url':         BASE_URL,
        'explorer':    f'{BASE_URL}/explorer.html',
        'product':     'apartment deal sheet',
        'audience':    'apartment hunters',
        'deal_type':   'move-in specials, free months, waived deposits',
        'pain_point':  'Tired of overpaying for rent or missing deals that expire in 48 hours?',
        'hook':        'I\'ve been tracking Austin apartment move-in specials so you don\'t have to.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
            {'label': '3-City Bundle',      'price': '$49',       'cta': 'Get the Bundle'},
            {'label': 'Monthly Updates',    'price': '$9.99/mo',  'cta': 'Subscribe'},
        ],
    },
    'dealsoncars': {
        'name':        'DealsOnCars',
        'tagline':     'Dealer incentives, lease deals & cash-back offers',
        'emoji':       '🚗',
        'category':    'Auto Parts',
        'url':         BASE_URL.replace('dealsonrent', 'dealsoncars'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'car deal sheet',
        'audience':    'car buyers',
        'deal_type':   'dealer incentives, lease specials, cash-back offers',
        'pain_point':  'Tired of walking into a dealership without knowing what deals are available?',
        'hook':        'I track Austin dealer incentives and lease specials weekly.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
            {'label': '3-City Bundle',      'price': '$49',       'cta': 'Get the Bundle'},
        ],
    },
    'dealsonfurniture': {
        'name':        'DealsOnFurniture',
        'tagline':     'Clearance deals, floor models & outlet pricing',
        'emoji':       '🛋️',
        'category':    'Home & Garden',
        'url':         BASE_URL.replace('dealsonrent', 'dealsonfurniture'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'furniture deal sheet',
        'audience':    'home furnishers',
        'deal_type':   'clearance sales, floor models, outlet pricing, bundle deals',
        'pain_point':  'Spending too much on furniture when deep discounts exist at local stores?',
        'hook':        'I track Austin furniture clearance deals, floor models and outlet pricing.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
        ],
    },
    'dealsontorage': {
        'name':        'DealOnStorage',
        'tagline':     'Storage unit move-in specials & first-month-free offers',
        'emoji':       '📦',
        'category':    'Housing',
        'url':         BASE_URL.replace('dealsonrent', 'dealsontorage'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'storage deal sheet',
        'audience':    'people needing storage',
        'deal_type':   'first month free, waived admin fees, discounted rates',
        'pain_point':  'Looking for a storage unit without paying full price?',
        'hook':        'I track Austin storage facility move-in specials and first-month-free offers.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
        ],
    },
    'eatsguide': {
        'name':        'EatsGuide',
        'tagline':     'Restaurant deals, happy hours & local food specials',
        'emoji':       '🍽️',
        'category':    'Entertainment',
        'url':         BASE_URL.replace('dealsonrent', 'eatsguide'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'restaurant deals guide',
        'audience':    'foodies & budget diners',
        'deal_type':   'happy hours, BOGO deals, weekly specials, chef\'s menu',
        'pain_point':  'Want to eat out more without blowing your budget?',
        'hook':        'I track Austin restaurant deals, happy hours and weekly food specials.',
        'tiers': [
            {'label': 'Weekly Deals Guide', 'price': '$9',        'cta': 'Get the Guide'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
        ],
    },
    'gymdealsnow': {
        'name':        'GymDealsNow',
        'tagline':     'Gym membership deals, no-contract options & free trials',
        'emoji':       '💪',
        'category':    'Health & Beauty',
        'url':         BASE_URL.replace('dealsonrent', 'gymdealsnow'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'gym deals sheet',
        'audience':    'fitness seekers',
        'deal_type':   'free trials, waived enrollment, discounted memberships',
        'pain_point':  'Paying too much for a gym membership or locked into a bad contract?',
        'hook':        'I track Austin gym deals, free trials and no-contract options weekly.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
        ],
    },
    'petfriendlypads': {
        'name':        'PetFriendlyPads',
        'tagline':     'Pet-friendly apartments with waived pet fees & deposits',
        'emoji':       '🐾',
        'category':    'Housing',
        'url':         BASE_URL.replace('dealsonrent', 'petfriendlypads'),
        'explorer':    BASE_URL + '/explorer.html',
        'product':     'pet-friendly apartment deal sheet',
        'audience':    'pet owners apartment hunting',
        'deal_type':   'waived pet deposits, reduced pet fees, pet-welcome specials',
        'pain_point':  'Struggling to find a good apartment that welcomes your pet without gouging you on fees?',
        'hook':        'I track Austin pet-friendly apartments with waived pet deposits and reduced fees.',
        'tiers': [
            {'label': 'Top 10 Deals',       'price': '$9',        'cta': 'Get the Quick List'},
            {'label': 'Full City Report',   'price': '$29',       'cta': 'Get the Full Report'},
            {'label': 'Monthly Updates',    'price': '$9.99/mo',  'cta': 'Subscribe'},
        ],
    },
}

CITIES = [
    'Austin', 'Dallas', 'Houston', 'San Antonio', 'Denver',
    'Atlanta', 'Charlotte', 'Nashville', 'Phoenix', 'Las Vegas',
    'Seattle', 'Portland', 'Chicago', 'Miami', 'Orlando',
]

RESPONSE_TEMPLATES = {
    'price_question': (
        "Hey! {brand_name} here. The {tier} is ${price} one-time — "
        "instant email delivery after checkout. Preview for free first: {explorer}"
    ),
    'what_is_this': (
        "Hi! {brand_name} tracks {deal_type} in {city} and compiles them into a "
        "sortable spreadsheet — updated weekly. You can preview the free explorer here: {explorer} "
        "Full report is {price} one-time, emailed instantly."
    ),
    'is_it_legit': (
        "Totally legit! {brand_name} manually verifies each listing before including it. "
        "All deals are live as of this week. Free preview: {explorer}"
    ),
    'still_available': (
        "Yes! The digital {product} is always available — it's an instant download after purchase. "
        "The deals inside are updated weekly. Grab it here: {url}"
    ),
}


def generate_listing(brand_key: str, city: str = 'Austin') -> dict:
    b = BRANDS[brand_key]
    city_slug = city.lower().replace(' ', '-')

    title = f'{b["name"]} — {city} {b["tagline"]} [Digital Download]'

    description = f"""{b['emoji']} {b['name']} — {city}

{b['pain_point']}

{b['hook']}

WHAT YOU GET:
• Verified {b['deal_type']}
• Updated weekly — always fresh data
• Sortable Excel (.xlsx) spreadsheet
• Leasing/contact info included
• Instant email delivery after purchase

PRICING:
{chr(10).join(f"• {t['label']}: {t['price']}" for t in b['tiers'])}

FREE PREVIEW:
→ {b['explorer']}

HOW IT WORKS:
1. Click the link below to purchase
2. Pay securely via credit card (Stripe)
3. Deal sheet emailed to you instantly
4. Open in Excel or Google Sheets

→ {b['url']}

Questions? Comment below or message {b['name']} directly."""

    tiers_formatted = '\n'.join(
        f"  {t['label']}: {t['price']} — {t['cta']}"
        for t in b['tiers']
    )

    return {
        'brand':       brand_key,
        'brand_name':  b['name'],
        'city':        city,
        'city_slug':   city_slug,
        'title':       title,
        'description': description,
        'price':       b['tiers'][1]['price'] if len(b['tiers']) > 1 else b['tiers'][0]['price'],
        'category':    b['category'],
        'url':         b['url'],
        'explorer':    b['explorer'],
        'tiers':       tiers_formatted,
        'responses':   {
            k: v.format(
                brand_name=b['name'],
                tier=b['tiers'][1]['label'] if len(b['tiers']) > 1 else b['tiers'][0]['label'],
                price=b['tiers'][1]['price'].replace('$', '') if len(b['tiers']) > 1 else b['tiers'][0]['price'].replace('$', ''),
                explorer=b['explorer'],
                deal_type=b['deal_type'],
                city=city,
                product=b['product'],
                url=b['url'],
            )
            for k, v in RESPONSE_TEMPLATES.items()
        },
    }


def generate_markdown(listings: list[dict]) -> str:
    lines = [
        f'# FB Marketplace Listings — Generated {datetime.now().strftime("%Y-%m-%d")}',
        '',
        '> All listings use brand names only. Never use personal names.',
        '',
    ]
    for listing in listings:
        lines += [
            f'---',
            f'## {listing["brand_name"]} — {listing["city"]}',
            f'**Category:** {listing["category"]}  ',
            f'**Price:** {listing["price"]}  ',
            f'**URL to paste in listing:** {listing["url"]}',
            '',
            '### Title',
            f'```',
            listing['title'],
            f'```',
            '',
            '### Description',
            f'```',
            listing['description'],
            f'```',
            '',
            '### Quick Responses (copy-paste when buyers message)',
            '',
        ]
        for key, text in listing['responses'].items():
            lines += [f'**{key.replace("_", " ").title()}:**', f'> {text}', '']
        lines.append('')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='FB Marketplace Lead Engine')
    parser.add_argument('--brand', help='Specific brand key (e.g. dealsonrent)')
    parser.add_argument('--city',  help='City name (default: Austin)', default='Austin')
    parser.add_argument('--all-cities', action='store_true', help='Generate for all cities')
    args = parser.parse_args()

    brand_keys = [args.brand] if args.brand else list(BRANDS.keys())
    cities     = CITIES if args.all_cities else [args.city]

    listings = []
    for brand_key in brand_keys:
        for city in cities:
            listing = generate_listing(brand_key, city)
            listings.append(listing)
            print(f'[OK] {listing["brand_name"]} — {city}')

    # Save JSON
    json_path = DATA_DIR / 'fb_listings.json'
    with open(json_path, 'w') as f:
        json.dump(listings, f, indent=2)
    print(f'\nSaved: {json_path}')

    # Save markdown
    md_path = DATA_DIR / 'fb_listings.md'
    with open(md_path, 'w') as f:
        f.write(generate_markdown(listings))
    print(f'Saved: {md_path}')

    print(f'\n{len(listings)} listing(s) generated.')
    print(f'\nNEXT STEPS:')
    print(f'1. Open data/fb_listings.md for all copy-paste ready listings')
    print(f'2. Post in FB Marketplace under the brand name (DealsOnRent, etc.)')
    print(f'3. Use the "Quick Responses" section when buyers message you')
    print(f'4. Re-run with --all-cities for full city coverage')


if __name__ == '__main__':
    main()
