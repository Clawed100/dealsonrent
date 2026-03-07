#!/bin/bash
# ============================================================
# DEPLOY ALL 7 SITES TO GITHUB PAGES — FREE HOSTING
# ============================================================
# Run this script from your Mac Mini.
# Prerequisites:
#   1. Install GitHub CLI: brew install gh
#   2. Authenticate: gh auth login
#   3. Make this script executable: chmod +x deploy_github_pages.sh
#
# Each site gets its own GitHub repo and is served via GitHub Pages.
# Custom domains can be added later (free with GitHub Pages).
# ============================================================

set -e

# GitHub username — CHANGE THIS to your GitHub username
GITHUB_USER="Clawed100"

# Base directory where all site folders live
BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# Site configs: folder_name repo_name custom_domain
declare -A SITES
SITES=(
  ["eats-guide-site"]="eatsguide|eatsguide.com"
  ["gymdealsnow-site"]="gymdealsnow|gymdealsnow.com"
  ["dealsonfurniture-site"]="dealsonfurniture|dealsonfurniture.com"
  ["dealsontorage-site"]="dealsontorage|dealsontorage.com"
  ["dealsoncars-site"]="dealsoncars|dealsoncars.com"
  ["dealsonrent-site"]="dealsonrent|dealsonrent.com"
  ["petfriendlypads-site"]="petfriendlypads|petfriendlypads.com"
)

echo ""
echo "============================================"
echo "  DEPLOYING 7 SITES TO GITHUB PAGES"
echo "============================================"
echo ""

# Check prerequisites
if ! command -v gh &> /dev/null; then
  echo "ERROR: GitHub CLI (gh) not found. Install with: brew install gh"
  exit 1
fi

if ! gh auth status &> /dev/null; then
  echo "ERROR: Not authenticated. Run: gh auth login"
  exit 1
fi

echo "Authenticated as: $(gh api user -q '.login')"
echo ""

for FOLDER in "${!SITES[@]}"; do
  IFS='|' read -r REPO_NAME DOMAIN <<< "${SITES[$FOLDER]}"
  SITE_DIR="$BASE_DIR/$FOLDER"

  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "  $REPO_NAME ($DOMAIN)"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

  if [ ! -d "$SITE_DIR" ]; then
    echo "  WARNING: $SITE_DIR not found, skipping"
    continue
  fi

  cd "$SITE_DIR"

  # Initialize git repo if not already
  if [ ! -d ".git" ]; then
    git init
    echo "  Initialized git repo"
  fi

  # Create .nojekyll file (tells GitHub Pages to serve raw HTML)
  touch .nojekyll

  # Create CNAME file for custom domain (optional — remove if no domain yet)
  # echo "$DOMAIN" > CNAME

  # Create .gitignore
  cat > .gitignore << 'GITIGNORE'
.DS_Store
__pycache__/
*.pyc
node_modules/
.env
memory/
openclaw/
orchestrator/
prompts/
scripts/
GITIGNORE

  # Stage all web files
  git add index.html terms.html privacy.html success.html eula.html \
          sitemap.xml analytics.js robots.txt .nojekyll .gitignore \
          admin/ blog/ cities/ 2>/dev/null || true

  # Commit
  git commit -m "Deploy $REPO_NAME to GitHub Pages" --allow-empty 2>/dev/null || true

  # Create GitHub repo (public, for free GitHub Pages)
  if ! gh repo view "$GITHUB_USER/$REPO_NAME" &> /dev/null; then
    gh repo create "$REPO_NAME" --public --description "$DOMAIN — deal intelligence" --source . --push
    echo "  Created repo: $GITHUB_USER/$REPO_NAME"
  else
    # Repo exists, just push
    git remote set-url origin "https://github.com/$GITHUB_USER/$REPO_NAME.git" 2>/dev/null || \
    git remote add origin "https://github.com/$GITHUB_USER/$REPO_NAME.git" 2>/dev/null || true
    git branch -M main
    git push -u origin main --force
    echo "  Pushed to existing repo: $GITHUB_USER/$REPO_NAME"
  fi

  # Enable GitHub Pages on main branch
  gh api -X PUT "repos/$GITHUB_USER/$REPO_NAME/pages" \
    -f "source[branch]=main" -f "source[path]=/" 2>/dev/null || \
  gh api -X POST "repos/$GITHUB_USER/$REPO_NAME/pages" \
    -f "source[branch]=main" -f "source[path]=/" 2>/dev/null || true

  echo "  Live at: https://$GITHUB_USER.github.io/$REPO_NAME/"
  echo ""

done

echo ""
echo "============================================"
echo "  ALL 7 SITES DEPLOYED!"
echo "============================================"
echo ""
echo "Your sites are live at:"
echo ""
for FOLDER in "${!SITES[@]}"; do
  IFS='|' read -r REPO_NAME DOMAIN <<< "${SITES[$FOLDER]}"
  echo "  https://$GITHUB_USER.github.io/$REPO_NAME/"
done
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  NEXT STEPS:"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "  1. CUSTOM DOMAINS (free):"
echo "     - Buy domains (Cloudflare, Namecheap, or Porkbun)"
echo "     - For each domain, add a CNAME record:"
echo "       CNAME → $GITHUB_USER.github.io"
echo "     - Uncomment the CNAME line in this script"
echo "     - Re-run this script"
echo ""
echo "  2. BACKEND (Mac Mini):"
echo "     - Install Cloudflare Tunnel: brew install cloudflared"
echo "     - Run: cloudflared tunnel login"
echo "     - See: scripts/cloudflare_tunnel.sh"
echo ""
echo "  3. UPDATE SITES:"
echo "     - Edit your HTML files"
echo "     - Run: scripts/push_updates.sh"
echo ""
