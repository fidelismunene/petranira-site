# Connecting all accounts – step by step

## ⚠️ Security reminder
The Instagram password and X client secret appeared in the chat transcript.
1. Change the Instagram password at instagram.com/accounts/password/change
2. Rotate the X secret at developer.x.com → Your App → Keys → Regenerate

---

## 0. AI model key (do this first - it makes the assistant answer correctly)

1. Get a Gemini key at https://aistudio.google.com/app/apikey (free tier is enough),
   or an OpenAI key at https://platform.openai.com/api_keys.
2. Local agent: open `.credentials/env.txt` and add one line:
   `GEMINI_API_KEY=paste-your-key-here`
   (`.credentials/` is git-ignored, so the key never reaches GitHub.)
3. Hosted site chat: add the same key as `GEMINI_API_KEY` (or `OPENAI_API_KEY`) in
   Cloudflare Pages -> Settings -> Environment variables, then redeploy (see DEPLOY.md step 6).
4. Test locally: `python ai-agent/agent.py faq "how do I pay my deposit?"`

---

## 1. Gmail + Google Calendar (ready to authorize)

You uploaded the OAuth client. Run once from this folder:
```
pip install google-auth-oauthlib google-api-python-client
python ai-agent/gmail_auth.py
```
A browser tab opens → sign in as petraniraexpeditions@gmail.com → Allow.
Token saved to `.credentials/gmail_token.json`. Done.

---

## 2. X (Twitter) – @petranira

The X client ID you gave me needs Elevated access and a callback URL set.

**Step 1 – set callback URL in the developer portal:**
1. Go to developer.x.com → Your app → Settings → Authentication settings
2. Under "Callback URI / Redirect URL" add:
   `https://petraniraexpeditions.com/oauth/x/callback`
   (or `http://localhost:8787/oauth/x/callback` for local test)
3. Save.

**Step 2 – open this URL in your browser** (authorizes @petranira to post):
```
https://twitter.com/i/oauth2/authorize?response_type=code&client_id=cWRtdXZTdDQ2WmVXTkh1bVNUVUI6MTpjaQ&redirect_uri=https%3A%2F%2Fpetraniraexpeditions.com%2Foauth%2Fx%2Fcallback&scope=tweet.read+tweet.write+users.read+offline.access&state=3Htru7QSG-f6aFVGrWJx3Q&code_challenge=qtOKRaFMKbmjjkEFCo4bZ2Ob78K8cXragS1T-EWGOuE&code_challenge_method=S256
```

**Step 3** – after you approve, X redirects to your site with `?code=...&state=...`
Copy that full callback URL and paste it here. I'll exchange it for a token.

---

## 3. Instagram – petraniraexpeditions

Instagram posting requires the **Meta Graph API** (not a plain login).

**Step 1 – create a Meta Developer app:**
1. Go to developers.facebook.com → My Apps → Create App
2. Type: Business → add "Instagram Graph API"
3. Connect it to the petraniraexpeditions Facebook page (create the page first if it doesn't exist)
4. Set OAuth callback: `https://petraniraexpeditions.com/oauth/meta/callback`

**Step 2 – add to env.txt:**
```
META_APP_ID=<your app id>
META_APP_SECRET=<your app secret>
INSTAGRAM_ACCOUNT_ID=<your IG professional account id>
```

**Step 3 – open the login URL** (replace YOUR_APP_ID):
```
https://www.facebook.com/dialog/oauth?client_id=YOUR_APP_ID&redirect_uri=https://petraniraexpeditions.com/oauth/meta/callback&scope=instagram_basic,instagram_content_publish,pages_read_engagement&response_type=code
```
Paste the callback URL here. I'll save the long-lived token.

---

## 4. Facebook – Petraniraexpeditions

Covered by the same Meta app token above. Once META_APP_ID is set, the Graph API
posts to the Facebook page and the connected Instagram account.

---

## 5. TikTok – petraniraexpeditions

1. Apply for a TikTok Developer account at developers.tiktok.com
2. Create an app → enable "Content Posting API"
3. Add callback: `https://petraniraexpeditions.com/oauth/tiktok/callback`
4. Paste the app Client Key and Client Secret here.
5. I'll add the TikTok post function to agent.py.

---

## 6. Daily auto-post (once all tokens exist)

Schedule this once per day (e.g. via Windows Task Scheduler or a Cloudflare Cron Trigger):
```
python ai-agent/agent.py post send
```
It composes a post from the rotating content pillars and posts to X and Instagram.

## 7. Email campaign

After Gmail is authorized, run a dry-run first:
```
python ai-agent/agent.py campaign --dry-run
```
Check the output. When ready:
```
python ai-agent/agent.py campaign
```
Sends 50 emails per run (adjust `batch` in agent.py). Re-run daily until the list is done.
State is saved so it never re-sends to the same address.
