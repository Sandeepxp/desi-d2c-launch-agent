# Desi D2C Launch Agent 🇮🇳

**One product brief in → 3 marketplace listings out: Shopify + Meesho + Flipkart.**

Built for Indian D2C sellers who sell the same product on three platforms
and today rewrite the same listing three times, guess the GST, and discover
the real profit only after the payout arrives.

## Why this is different

Most "AI listing agents" on GitHub are generic: they call an LLM, produce
English copy, and stop. This one is **India-first and offline-first**:

- **3 marketplaces from 1 brief** — one JSON brief produces a Shopify
  `productCreate` payload, a Meesho catalogue JSON + CSV, and a Flipkart
  listing JSON. Fresh listings only — it never updates or overwrites a
  live product.
- **GST + profit built in, not bolted on** — apparel ≤ ₹1,000 = 5% GST,
  > ₹1,000 = 12%; bags/luggage = 18%. Per-platform take-home, profit and
  margin are computed for every listing, so you know *before* you publish
  which platform actually pays best.
- **COD + Indian sizes** — Hinglish copy alongside professional English,
  Indian size charts (S–XXL chest in inches, UK 6–11 for footwear),
  HSN codes per category.
- **Offline-first, no LLM required** — template-based copy, stdlib +
  Pillow only. An optional `OPENAI_API_KEY` polish hook exists but is
  never required. No paid APIs, no secrets in the repo.
- **Image QA, not just resize** — square crop per platform (Shopify
  2048×2048, Meesho/Flipkart 1000×1000), blur check, duplicate detection
  via average-hash, and a manifest you can audit.
- **No fake claims, ever** — no fake discounts (MRP must be ≥ selling
  price), no fake reviews, no licence/certification unless the brief
  states it.

## Quickstart

```bash
git clone <your-repo-url>
cd desi-d2c-launch-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

# Validate a brief
python -m desi_launch check --input examples/richiecrest-tee.json

# Build all 3 listings
python -m desi_launch launch --input examples/richiecrest-tee.json --out out/richiecrest-tee/

# Price check only
python -m desi_launch price --cost 550 --mrp 1999 --platform flipkart --category t-shirt --selling-price 1299
```

## Example output

`python -m desi_launch launch --input examples/richiecrest-tee.json --out out/richiecrest-tee/`
writes:

```
out/richiecrest-tee/
  shopify.json    # productCreate payload, DRAFT, variants S–XXL x Black/White
  meesho.json     # catalogue JSON
  meesho.csv      # bulk-upload CSV row
  flipkart.json   # listing JSON
  pricing.json    # take-home / profit per platform
  copy.md         # EN + Hinglish copy, bullets, SEO, size chart
  images/manifest.json   # blur / duplicate / resolution QA per photo
```

Example pricing — Richiecrest tee (cost ₹550, selling ₹1,299, MRP ₹1,999,
35% off MRP, GST 12%):

| Platform | Take-home | Profit | Margin on cost |
|----------|-----------|--------|----------------|
| Shopify  | ₹1,073.84 | ₹523.84 | 95.2% |
| Meesho   | ₹1,104.82 | ₹554.82 | 100.9% |
| Flipkart | ₹913.99   | ₹363.99 | 66.2% |

*(Exact numbers in `out/richiecrest-tee/pricing.json` — fees are the
configurable defaults below, not live rates.)*

Richpack backpack (cost ₹380, selling ₹699, MRP ₹1,499, GST 18%):
Shopify take-home ₹518.39 (profit ₹138.39), Meesho ₹537.37
(profit ₹157.37), Flipkart ₹455.53 (profit ₹75.53, margin 19.9%) —
Flipkart's commission eats most of the margin at this price point.
That is exactly the decision this agent surfaces.

## Architecture (text diagram)

```
examples/*.json  ──►  cli.py (launch / price / check)
                        │
        ┌───────────────┼───────────────────┐
        ▼               ▼                   ▼
  pricing.py      copygen.py          categories.py
  GST slabs,      EN + Hinglish,      Shopify ↔ Meesho
  fee tables,     title limits,       ↔ Flipkart maps,
  take-home,      5 bullets,          HSN, required
  suggest_price   SEO, size chart     attributes
        │               │                   │
        └───────┬───────┴───────┬───────────┘
                ▼               ▼
        platforms/         images.py
        shopify.py         square crop,
        meesho.py          blur + aHash
        flipkart.py        duplicate check
                │               │
                └───────┬───────┘
                        ▼
              out/<product>/  (json / csv / md / manifest)
```

## Fee disclaimer — read before you trust the numbers

`src/desi_launch/pricing.py` ships **configurable defaults** (Dec 2026):
Meesho 0% commission + seller-borne shipping; Flipkart ~14–16%
category commission + ₹25 fixed + 2% collection fee; Shopify no
commission + ~2% payment-gateway fee + seller shipping. **Live rates
change and vary by seller tier, category and promotion. Verify the live
rate card on each seller dashboard and edit `MARKETPLACE_FEES` /
`GST_SLABS` before publishing.** This tool is a planning aid, not tax
or legal advice — consult a CA for GST filing.

## Tests

```bash
pytest -q
```

Covers GST 5/12/18% boundaries, take-home < selling price, margin math,
title char limits, exactly-5 bullets, every category mapping to all
three platforms, and validate() catching a missing HSN / bad price.

## Roadmap

- [ ] Live seller-API upload (Shopify Admin API first; Meesho/Flipkart
      seller APIs behind explicit `--publish` + approval)
- [ ] Photo background cleanup + card-safe headroom check for fashion
- [ ] Hindi (Devanagari) copy variant alongside Hinglish
- [ ] Price-suggestion across all three platforms at once
- [ ] Flipkart/Meesho fee-rate fetcher (with a pinned, dated snapshot)

## Push to GitHub

```bash
git init
git add .
git commit -m "Desi D2C Launch Agent v0.1.0 — 1 brief, 3 listings"
git branch -M main
git remote add origin https://github.com/<you>/desi-d2c-launch-agent.git
git push -u origin main
```

Never commit real API keys — see `.env.example`. Uploads in v0.1.0 are
manual from the generated JSON/CSV; no live API calls are made.
