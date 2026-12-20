# Petranira Earth & Wild Expeditions - website build

Built from the owner's plan document and the Discovery Kenya workbook upload.

## What is here

- `index.html` - single-page site: hero, safari packages, destinations, minerals catalogue,
  booking form, AI assistant widget, payments, contact and socials.
- `assets/styles.css`, `assets/app.js` - theme and logic. All content is rendered from JSON,
  so the catalogue changes when the data files change, not the HTML.
- `data/safaris.json` - 12 safari packages mined from the workbook's Prezzi sheet
  (name, parks, price per person for groups of 4 and 6, child rate, extras).
- `data/faq.json` - 93 real reply templates mined from the workbook's Testi sheet
  (ten years of operator answers). This is the training/grounding corpus for the AI agent
  and powers the on-site assistant widget today.
- `data/destinations.json` - Kenyan parks from the workbook plus researched African parks,
  geological sites and mineral belts.
- `data/minerals.json` - minerals catalogue with indicative EUR/kg prices (marked indicative;
  manager confirms live quotes).
- `data/bookings_sample.json` - real booking records (guest, dates, house, deposit) as the
  calendar-sync data shape.
- `data/marketing/campaign_list.csv` - 3,520 deduplicated name+email pairs from the uploaded
  contacts file, ready for the outreach campaign (see ai-agent/email_campaign.md).
- `ai-agent/AGENT_PROMPT.md` - grounding prompt for the visitor-facing AI agent.
- `ai-agent/email_campaign.md` - drafted outreach email and sending rules (not sent).
- `ai-agent/social_plan.md` - daily-ad + weekly-post cadence for all socials.
- `DEPLOY.md` - step-by-step Cloudflare Pages deployment and domain binding, plus the
  Pages Function that turns the booking form into real lead capture.

## How to run locally
Open `index.html` through any static server (the JSON fetches need http, not file://):
`python -m http.server 8000` then browse http://localhost:8000.

## Images
Placeholders are thematic gradients only. Swap in authentic photos of the actual places
(open-licensed, e.g. Wikimedia Commons, or owner footage) into `assets/` and reference them
in the hero and destination cards. No AI-generated imagery, per the owner's instruction.

## Still blocked on owner access
- Social account API access (Instagram/X/TikTok/Facebook) and LinkedIn page creation.
- Sending mailbox or ESP access for the outreach campaign.
- Stripe/PayPal merchant accounts for real payment links.
- Google account for Calendar sync and WhatsApp Business API for the agent's channels.
- Cloudflare account delegation (or follow DEPLOY.md directly - it needs no code changes).
