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

## 6. Optional: AI agent backend
A Cloudflare Worker (or the same Pages project with a second function) can host the assistant
endpoint: it reads `data/faq.json` + `data/safaris.json` as grounding and calls your chosen
LLM API. `assets/app.js` already works offline against the same files, so the widget works
before that endpoint exists.
