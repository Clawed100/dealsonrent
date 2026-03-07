#!/usr/bin/env python3
"""
Deploy all 7 DealsOnRent sites to GitHub Pages.
Run from: ~/Desktop/dealsonrent/
Usage: python3 scripts/deploy_now.py
"""
import subprocess, os, sys
from pathlib import Path

GITHUB_USER = "Clawed100"
BASE_DIR = Path(__file__).resolve().parent.parent

SITES = [
    {"folder": "eats-guide-site",       "repo": "eatsguide",         "domain": "eatsguide.com"},
    {"folder": "gymdealsnow-site",       "repo": "gymdealsnow",       "domain": "gymdealsnow.com"},
    {"folder": "dealsonfurniture-site",  "repo": "dealsonfurniture",  "domain": "dealsonfurniture.com"},
    {"folder": "dealsontorage-site",     "repo": "dealsontorage",     "domain": "dealsontorage.com"},
    {"folder": "dealsoncars-site",       "repo": "dealsoncars",       "domain": "dealsoncars.com"},
    {"folder": "dealsonrent-site",       "repo": "dealsonrent",       "domain": "dealsonrent.com"},
    {"folder": "petfriendlypads-site",   "repo": "petfriendlypads",   "domain": "petfriendlypads.com"},
]

def run(cmd, cwd=None, check=True, capture=False):
    kwargs = dict(cwd=cwd, text=True)
    if capture:
        kwargs['capture_output'] = True
    result = subprocess.run(cmd, shell=True, **kwargs)
    if check and result.returncode != 0:
        return False
    return result if capture else True

def deploy_site(site):
    folder = site["folder"]
    repo   = site["repo"]
    domain = site["domain"]
    site_dir = BASE_DIR / folder

    if not site_dir.exists():
        print(f"  ⚠️  Folder not found: {site_dir}, skipping")
        return

    print(f"\n{'━'*50}")
    print(f"  📦 {repo} ({domain})")
    print(f"{'━'*50}")

    # Init git if needed
    if not (site_dir / ".git").exists():
        run("git init", cwd=site_dir)
        run("git checkout -b main", cwd=site_dir)
        print("  ✓ Initialized git repo")

    # Create .nojekyll
    (site_dir / ".nojekyll").touch()

    # Create .gitignore for non-web files
    gitignore = site_dir / ".gitignore"
    gitignore.write_text(
        ".DS_Store\n__pycache__/\n*.pyc\nnode_modules/\n.env\n"
        "memory/\nopenclaw/\norchestrator/\nprompts/\nscripts/\n"
    )

    # Stage web files
    files_to_add = [
        "index.html", "terms.html", "privacy.html", "success.html",
        "eula.html", "sitemap.xml", "analytics.js", "robots.txt",
        ".nojekyll", ".gitignore", "admin/", "blog/", "cities/"
    ]
    for f in files_to_add:
        run(f"git add {f}", cwd=site_dir, check=False)

    run('git config user.email "bot@dealsonrent.com"', cwd=site_dir, check=False)
    run('git config user.name "DealsOnRent Deploy"', cwd=site_dir, check=False)
    run(f'git commit -m "Deploy {repo} to GitHub Pages" --allow-empty', cwd=site_dir, check=False)

    # Check if repo exists
    result = run(f"gh repo view {GITHUB_USER}/{repo}", cwd=site_dir, check=False, capture=True)
    repo_exists = result and result.returncode == 0

    if not repo_exists:
        print(f"  Creating new repo: {GITHUB_USER}/{repo}")
        ok = run(
            f'gh repo create {repo} --public --description "{domain} — deal intelligence" --source . --push',
            cwd=site_dir
        )
        if not ok:
            print(f"  ❌ Failed to create repo {repo}")
            return
    else:
        print(f"  Pushing to existing repo: {GITHUB_USER}/{repo}")
        run(f"git remote set-url origin https://github.com/{GITHUB_USER}/{repo}.git",
            cwd=site_dir, check=False)
        run("git remote add origin https://github.com/{}/{}.git".format(GITHUB_USER, repo),
            cwd=site_dir, check=False)
        run("git branch -M main", cwd=site_dir, check=False)
        run("git push -u origin main --force", cwd=site_dir)

    # Enable GitHub Pages
    run(
        f'gh api -X PUT repos/{GITHUB_USER}/{repo}/pages '
        f'-f "source[branch]=main" -f "source[path]=/"',
        cwd=site_dir, check=False
    )

    print(f"  ✅ Live at: https://{GITHUB_USER}.github.io/{repo}/")

def main():
    print("\n" + "="*50)
    print("  DEPLOYING 7 SITES TO GITHUB PAGES")
    print("="*50)

    # Verify gh auth
    result = run("gh api user -q '.login'", capture=True, check=False)
    if not result or result.returncode != 0:
        print("ERROR: GitHub CLI not authenticated. Run: gh auth login")
        sys.exit(1)
    user = result.stdout.strip()
    print(f"\n✓ Authenticated as: {user}\n")

    for site in SITES:
        deploy_site(site)

    print("\n" + "="*50)
    print("  DEPLOYMENT COMPLETE!")
    print("="*50)
    print("\nYour sites:")
    for s in SITES:
        print(f"  https://{GITHUB_USER}.github.io/{s['repo']}/")
    print()

if __name__ == "__main__":
    main()
