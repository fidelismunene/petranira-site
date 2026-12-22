# Petranira Earth & Wild Expeditions - website build

Built from the owner's plan document and the Discovery Kenya workbook upload.

## What is here

- `index.html` - single-page site: hero, safari packages, destinations, minerals catalogue,
  booking form, AI assistant widget, payments, contact and socials.
- `assets/styles.css`, `assets/app.js` - theme and logic. All content is rendered from JSON,
  so the catalogue changes when the data files change, not the HTML.
- `data/safaris.json` - 12 safari packages in English (name, parks, price per person
  for groups of 4 and 6, child rate, extras, photo).
- `data/faq_en.json` - approved English answer set distilled from ten years of operator
  replies; powers the assistant's offline fallback and grounds the model.
- `data/faq.json` - the original operator reply corpus (Italian). Background material for
  the agent only; the site never shows it to visitors.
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
Real photos, no AI-generated imagery: every destination, safari package and mineral carries a
CC-licensed or public-domain photo from Wikimedia Commons, stored in `assets/img/`.
`assets/img/CREDITS.md` lists each file, its author, licence and source page - keep it updated
when swapping photos. Owner footage can replace any file of the same name.

## Assistant model
The chat widget calls `POST /api/chat` (Cloudflare Pages Function in `functions/api/chat.js`),
which answers with a real model: **Gemini** when `GEMINI_API_KEY` is set, **OpenAI**
(`gpt-4o-mini`) when only `OPENAI_API_KEY` is set. Both paths are grounded in the site's own
safari, destination, mineral and FAQ data, and are instructed to answer in English and never
invent a price. With no key set, the site still answers from `data/faq_en.json`.
For the local CLI agent, put `GEMINI_API_KEY=` (or `OPENAI_API_KEY=`) on its own line in
`.credentials/env.txt` - that folder is git-ignored, so the key never reaches GitHub.

## Still blocked on owner access
- Social account API access (Instagram/X/TikTok/Facebook) and LinkedIn page creation.
- Sending mailbox or ESP access for the outreach campaign.
- Stripe/PayPal merchant accounts for real payment links.
- Google account for Calendar sync and WhatsApp Business API for the agent's channels.
- Cloudflare account delegation (or follow DEPLOY.md directly - it needs no code changes).
