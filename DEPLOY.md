# Hosting on Cloudflare (domain already owned)

The site is fully static: `index.html`, `assets/`, `data/`. It deploys to Cloudflare Pages
with zero build step and then to the petraniraexpeditions.com domain you hold in Cloudflare.

## 1. Put the site in a git repo
Create a GitHub/GitLab repo (e.g. petranira-site) and push this folder's contents
(index.html, assets/, data/, ai-agent/ docs optional) to its main branch.

## 2. Create the Pages project
1. Cloudflare dashboard -> Workers & Pages -> Create -> Pages -> Connect to Git.
2. Pick the repo and branch `main`.
3. Build settings: Framework preset = None; Build command = empty; Output directory = `/`.
4. Save and Deploy. You get `https://<project>.pages.dev` immediately.

## 3. Bind the domain
1. In the Pages project -> Custom domains -> Set up a custom domain.
2. Enter `petraniraexpeditions.com` (and `www`). Because the domain's DNS is already in
   this Cloudflare account, it attaches automatically - no manual DNS records needed.
3. Wait for the certificate to say Active.

## 4. Real booking endpoint (replaces the mailto fallback)
The form currently opens the visitor's mail client and saves a local copy. To capture leads
in a database instead:

1. Add a Pages Function at `functions/book.js`:

```js
export async function onRequestPost({ request, env }) {
  const lead = await request.json();
  await env.LEADS.put(
    "lead:" + Date.now(),
    JSON.stringify(lead),
    { metadata: { email: lead.email } }
  );
  return new Response(JSON.stringify({ ok: true }), { headers: { "content-type": "application/json" } });
}
```

2. Create a KV namespace (Storage & Databases -> KV -> Create, name it `leads`) and bind it
   to the Pages project as variable `LEADS` in Settings -> Bindings.
3. In `assets/app.js`, replace the mailto block with:

```js
fetch('/book', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(data) });
```

4. Redeploy. Every submitted form lands in KV; the AI agent (see ai-agent/AGENT_PROMPT.md)
   polls it, replies to the visitor, and notifies the manager.

## 5. Payments wiring (after merchant accounts exist)
- Stripe Checkout or Payment Links for cards: paste hosted link per package in `data/safaris.json` (add `"pay_link"` per item).
- PayPal: payment buttons or paypal.me link for deposits.
- Western Union / wire: details live in the FAQ reply templates (`data/faq.json`) and are sent per-booking by the agent.

## 6. AI model key (assistant quality)
The chat widget calls `/api/chat`, a Pages Function (`functions/api/chat.js`) that answers with
a real model. Give it a key in the Pages project: Settings -> Environment variables ->
Production and Preview:

- `GEMINI_API_KEY` - from https://aistudio.google.com/app/apikey (preferred, free tier available)
- or `OPENAI_API_KEY` - from https://platform.openai.com/api-keys (fallback)
- optional `GEMINI_MODEL` (default `gemini-2.0-flash`) and `OPENAI_MODEL` (default `gpt-4o-mini`)

Redeploy after saving. The function grounds every answer in `data/safaris.json`,
`data/destinations.json`, `data/minerals.json` and `data/faq_en.json`, replies in English and
refuses to quote a price that is not in the catalogue. Until a key exists the site answers from
the English FAQ set, so the widget works before the key is added.
