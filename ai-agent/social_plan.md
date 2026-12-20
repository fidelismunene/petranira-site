# Social posting plan (Instagram / X / TikTok / Facebook, LinkedIn to be created)

## Cadence
- Daily: one advert post per day per platform.
- Weekly: one authentic long-form post per week (team story, guest story, park fact, mineral fact).
- Every post needs a real photo/video - authentic open-licensed images of the actual places
  (Wikimedia Commons, or the owner's own footage). No AI-generated images.

## Rotating content pillars (7-day cycle)
1. Safari package spotlight (pull name/parks/price from data/safaris.json).
2. Park of the day (data/destinations.json).
3. Mineral of the day (data/minerals.json) with origin story.
4. Guest testimonial / booking window reminder (season note from FAQ set).
5. Lodging or camp feature near a destination.
6. Packing/season tip (from the FAQ templates).
7. Booking + payments how-to (deposit rules).

## Cadence for automation
- Scheduler: one cron job per platform, once per day; the agent composes the post text,
  attaches the chosen authentic media asset, and posts via each platform's API.
- Approval option: first two weeks run drafts-only, the manager approves in chat before
  the job switches to auto-post.

## Blocked on owner
API credentials / account access for Instagram, X, TikTok, Facebook (and creation of the
LinkedIn page). Nothing posts until access is granted.
