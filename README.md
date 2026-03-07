# DealsOnRent — Rental Marketplace

Autonomous rental marketplace connecting renters directly with property owners. Zero broker fees.

## Structure

```
dealsonrent-site/
├── index.html                # Landing page (deploy to Vercel)
├── openclaw/config.yaml      # OpenClaw config (4 agents)
├── prompts/dealsonrent-agent.md  # Master agent prompt
├── memory/active_listings.md # Listing knowledge base
├── scripts/setup.sh          # One-time setup
├── scripts/daily_consolidation.sh # Nightly memory update
└── .env                      # API keys (created by setup.sh)
```

## Quick Start

```bash
chmod +x scripts/setup.sh && bash scripts/setup.sh
# Fill .env → vercel --prod → Point OpenClaw to prompts/
```

## Revenue

- Free to list and browse
- Premium featured listings: $10/month
- Lease templates: $5 each via Stripe
- Future: tenant screening, moving help

## Domain

dealsonrent.com
