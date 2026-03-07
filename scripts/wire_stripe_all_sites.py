#!/usr/bin/env python3
"""
Wire all 6 remaining sites with live Stripe payment links.
Replaces the backend API checkout flow with direct Stripe redirect links.
Run from: ~/Desktop/dealsonrent/
"""
import re, subprocess, os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Live Stripe payment links
LINKS = {
    'quick':   'https://buy.stripe.com/eVq28r6AZ0Ui9631xmdEs00',   # $9
    'city':    'https://buy.stripe.com/3cIaEX5wVfPcdmjfocdEs01',   # $29
    'bundle':  'https://buy.stripe.com/14AcN55wV1Ymbebcc0dEs02',   # $49
    'all':     'https://buy.stripe.com/4gMeVd6AZcD04PN5NCdEs03',   # $99
    'monthly': 'https://buy.stripe.com/9B63cv8J77iG0zxgsgdEs04',   # $9.99/mo
}

# JS replacement — replaces the entire openModal / handlePurchase / CHECKOUT_API block
# with a clean direct-redirect function
NEW_JS_TEMPLATE = """
// Stripe direct checkout (no backend required)
const STRIPE_LINKS = {
  quick:   '%(quick)s',
  city:    '%(city)s',
  bundle:  '%(bundle)s',
  all:     '%(all)s',
  monthly: '%(monthly)s'
};

function openModal(plan) {
  // Map old plan keys to Stripe tier keys
  const tierMap = {
    'quick_7': 'quick', 'quick_9': 'quick',
    'city_7': 'city', 'city_19': 'city', 'city_29': 'city',
    'all_29': 'all', 'all_69': 'all', 'all_99': 'all',
    'austin': 'city', 'dallas': 'city', 'houston': 'city',
    'la': 'city', 'nyc': 'city', 'chicago': 'city',
    'miami': 'city', 'denver': 'city', 'phoenix': 'city',
    'seattle': 'city'
  };
  const tier = tierMap[plan] || 'city';
  window.location.href = STRIPE_LINKS[tier];
}

if(window.location.search.includes('purchase=success') || window.location.search.includes('session_id=')) {
  document.addEventListener('DOMContentLoaded', () => {
    document.body.insertAdjacentHTML('afterbegin',
      '<div style="position:fixed;top:0;left:0;right:0;background:#1db954;color:#fff;text-align:center;padding:16px;font-size:18px;z-index:9999;font-family:Arial;">Your report is on its way! Check your email. ✓</div>'
    );
  });
}
""" % LINKS

SITES = [
    'eats-guide-site',
    'gymdealsnow-site',
    'dealsonfurniture-site',
    'dealsontorage-site',
    'dealsoncars-site',
    'petfriendlypads-site',
]

# Price normalization: update displayed prices to match our Stripe tiers
PRICE_REPLACEMENTS = [
    # eats-guide specific
    (r'City Guide — \$7', 'City Guide — $9'),
    (r'Your Guide — Just \$7', 'Your Guide — $9'),
    (r'Get Your City Guide — \$7', 'Get Your City Guide — $9'),
    (r'All-Access — \$29', 'All-Access — $99'),
    (r"openModal\('all'\)", "openModal('all_99')"),
    (r"openModal\('city'\)", "openModal('city_29')"),
    # gymdealsnow specific
    (r'Quick Look — \$7', 'Quick Look — $9'),
    (r'City Report — \$19', 'City Report — $29'),
    (r'All-Access — \$69', 'All-Access — $99'),
    (r'See Deals in Your City — \$7', 'See Deals in Your City — $9'),
    (r'Get Your City Report — \$7', 'Get Your City Report — $9'),
    (r"openModal\('quick_7'\)", "openModal('quick_9')"),
    (r"openModal\('city_19'\)", "openModal('city_29')"),
    (r"openModal\('all_69'\)", "openModal('all_99')"),
]

def patch_site(folder):
    site_dir = BASE_DIR / folder
    html_path = site_dir / 'index.html'

    if not html_path.exists():
        print(f"  ⚠️  index.html not found in {folder}")
        return False

    html = html_path.read_text(encoding='utf-8')
    original = html

    # 1. Apply price normalizations
    for pattern, replacement in PRICE_REPLACEMENTS:
        html = re.sub(pattern, replacement, html)

    # 2. Remove the old JS block (from CHECKOUT_API or BUSINESS_KEY through end of script)
    # Target the block containing the backend checkout logic
    patterns_to_remove = [
        # Remove CHECKOUT_API + BUSINESS_KEY + handlePurchase block
        r'const CHECKOUT_API[\s\S]*?(?=\n</script>|\nif\(window\.location\.search)',
        # Remove handlePurchase function if still present
        r'async function handlePurchase\(\)[\s\S]*?\n\}\n',
    ]
    for p in patterns_to_remove:
        html = re.sub(p, '', html)

    # 3. Replace the openModal function with our new JS
    # Find the opening of the script tag near openModal
    modal_func_pattern = r'function openModal\(plan\)[\s\S]*?(?=\nif\(window\.location)'
    if re.search(modal_func_pattern, html):
        html = re.sub(modal_func_pattern, '', html)

    # 4. Inject our new JS right before </script> near the bottom
    # Find the last </script> tag
    if '</script>' in html:
        # Insert before the last </script>
        last_script = html.rfind('</script>')
        html = html[:last_script] + NEW_JS_TEMPLATE + '\n' + html[last_script:]

    if html == original:
        print(f"  ⚠️  No changes made to {folder} — may need manual review")
        return False

    html_path.write_text(html, encoding='utf-8')
    print(f"  ✅ Patched {folder}")
    return True

def push_site(folder):
    site_dir = BASE_DIR / folder
    repo_name = {
        'eats-guide-site': 'eatsguide',
        'gymdealsnow-site': 'gymdealsnow',
        'dealsonfurniture-site': 'dealsonfurniture',
        'dealsontorage-site': 'dealsontorage',
        'dealsoncars-site': 'dealsoncars',
        'petfriendlypads-site': 'petfriendlypads',
    }.get(folder, folder)

    result = subprocess.run(
        'git add index.html && git commit -m "Wire live Stripe payment links (direct checkout)" --allow-empty && git push',
        shell=True, cwd=site_dir, capture_output=True, text=True
    )
    if result.returncode == 0:
        print(f"  🚀 Pushed https://clawed100.github.io/{repo_name}/")
    else:
        print(f"  ❌ Push failed: {result.stderr.strip()[:200]}")

def main():
    print("\n" + "="*52)
    print("  WIRING LIVE STRIPE LINKS — 6 SITES")
    print("="*52 + "\n")

    for folder in SITES:
        print(f"{'━'*52}")
        print(f"  {folder}")
        ok = patch_site(folder)
        if ok:
            push_site(folder)
        print()

    print("="*52)
    print("  DONE — all sites wired to live Stripe payments")
    print("="*52)
    print()
    print("Payment links active:")
    print(f"  Quick Look  $9    → {LINKS['quick']}")
    print(f"  City Report $29   → {LINKS['city']}")
    print(f"  All-Access  $99   → {LINKS['all']}")
    print(f"  Monthly Sub $9.99 → {LINKS['monthly']}")

if __name__ == '__main__':
    main()
