#!/usr/bin/env python3
"""
Wire the correct Stripe payment links into all 7 sites.
Reads from data/stripe_links.json and replaces old/test links.
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

# Load canonical links
links = json.loads((BASE / 'data' / 'stripe_links.json').read_text())
QL  = links['quick_look']    # $9
CR  = links['city_report']   # $29
MB  = links['metro_bundle']  # $49
NP  = links['national_pack'] # $99
MS  = links['monthly_sub']   # $9.99/mo

# Old link patterns → correct new links
REPLACEMENTS = [
    # Old placeholder live links (dEs00–dEs04)
    ('https://buy.stripe.com/eVq28r6AZ0Ui9631xmdEs00', QL),
    ('https://buy.stripe.com/3cIaEX5wVfPcdmjfocdEs01', CR),
    ('https://buy.stripe.com/14AcN55wV1Ymbebcc0dEs02', MB),
    ('https://buy.stripe.com/4gMeVd6AZcD04PN5NCdEs03', NP),
    ('https://buy.stripe.com/9B63cv8J77iG0zxgsgdEs04', MS),
    # Test mode links in playbook.html ($29 playbook → city_report)
    ('https://buy.stripe.com/test_00wdR85bXbfXbwR613cMM00', CR),
    # Test mode links in playbook.html ($49 kit → metro_bundle)
    ('https://buy.stripe.com/test_fZu28q5bXck1bwRahjcMM01', MB),
]

SITES = [
    'dealsonrent-site',
    'dealsoncars-site',
    'dealsonfurniture-site',
    'dealsontorage-site',
    'eats-guide-site',
    'gymdealsnow-site',
    'petfriendlypads-site',
]

changed_files = []

for site in SITES:
    site_path = BASE / site
    if not site_path.exists():
        print(f'  [SKIP] {site} — not found')
        continue
    for html_file in site_path.rglob('*.html'):
        content = html_file.read_text(encoding='utf-8')
        original = content
        for old, new in REPLACEMENTS:
            content = content.replace(old, new)
        if content != original:
            html_file.write_text(content, encoding='utf-8')
            count = sum(original.count(old) for old, _ in REPLACEMENTS)
            print(f'  [OK] {html_file.relative_to(BASE)} ({count} links updated)')
            changed_files.append(str(html_file))
        else:
            # Check if it already has correct links
            has_correct = any(new in content for _, new in REPLACEMENTS)
            if has_correct:
                print(f'  [--] {html_file.relative_to(BASE)} (already up to date)')

print(f'\nDone. {len(changed_files)} file(s) updated.')
print('\nActive payment links:')
print(f'  Quick Look  ($9)       → {QL}')
print(f'  City Report ($29)      → {CR}')
print(f'  Metro Bundle ($49)     → {MB}')
print(f'  National Pack ($99)    → {NP}')
print(f'  Monthly Sub ($9.99/mo) → {MS}')
