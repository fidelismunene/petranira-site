"""
Petranira Earth & Wild Expeditions - AI Agent
Handles: FAQ replies, booking lead capture, manager notifications,
         Google Calendar sync, Gmail, daily social posts.

Usage:
  python agent.py faq "what should I pack for safari?"
  python agent.py post daily
  python agent.py leads
  python agent.py email_campaign --dry-run
"""
import os, sys, json, smtplib, base64, datetime, pathlib, random, textwrap
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

ROOT = pathlib.Path(__file__).parent.parent
DATA = ROOT / 'data'
CREDS = ROOT / '.credentials'

def load_json(path):
    with open(path, encoding='utf-8') as f: return json.load(f)

# Local secrets (.credentials/ is git-ignored) may carry the model API keys.
def load_env_file(path):
    if not path.exists(): return
    for line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = line.strip()
        if '=' in line and not line.startswith('#'):
            k, v = line.split('=', 1)
            os.environ.setdefault(k.strip(), v.strip())

load_env_file(CREDS / 'env.txt')
load_env_file(CREDS / 'x.env')

FAQ  = load_json(DATA / 'faq.json')          # original Italian operator replies (background corpus)
FAQ_EN = load_json(DATA / 'faq_en.json') if (DATA / 'faq_en.json').exists() else []
SAFA = load_json(DATA / 'safaris.json')
DEST = load_json(DATA / 'destinations.json')
MINE = load_json(DATA / 'minerals.json')

# â”€â”€ Real model (Gemini first, OpenAI fallback) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
COMPANY_PROMPT = """You are the assistant of Petranira Earth & Wild Expeditions, a Kenyan company that
sells African minerals, runs mine and geological expeditions, organizes safaris across Africa,
books lodgings/camps and arranges airport transfers.
Facts: email petraniraexpeditions@gmail.com, phone/WhatsApp +254794652858,
website petraniraexpeditions.com, offices Kenya.
Payments: credit card, PayPal, Western Union, bank wire; a deposit holds a seat, the balance can
be paid in EUR cash on arrival; a deposit converts to a voucher with no expiry if travel is not possible.
Rules:
1. Always answer in English, briefly and concretely.
2. Quote prices ONLY from the data provided; never invent a price.
3. Ask for the visitor's name, email and phone before quoting or booking.
4. Escalate payments disputes, refunds and mine permits to the manager.
Company data:"""

def grounding_text() -> str:
    lines = []
    for p in SAFA:
        lines.append(f"- {p['name']} | parks: {p['parks']} | 4p: {p['price_pp_4']} EUR | 6p: {p['price_pp_6']} EUR | child: {p.get('price_kid') or 'on request'}")
    for d in DEST:
        lines.append(f"- {d['name']}, {d['country']} ({d['type']}); best season {d['season']}")
    for m in MINE['items']:
        price = f"{m['price_per_kg']} EUR/kg" if m.get('price_per_kg') is not None else 'quoted on request'
        lines.append(f"- {m['name']} from {m['origin']}: {price}")
    for f in FAQ_EN[:25]:
        lines.append(f"- Q: {f['q']} A: {f['a']}")
    return '\n'.join(lines)

def _http_json(url: str, payload: dict, headers: dict) -> dict:
    import urllib.request
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json', **headers})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

def ask_model(question):
    """Call Gemini (preferred) or OpenAI with grounded data. Returns None when no key works."""
    system = f"{COMPANY_PROMPT}\n{grounding_text()}"
    gkey = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
    okey = os.environ.get('OPENAI_API_KEY')
    if gkey:
        try:
            model = os.environ.get('GEMINI_MODEL', 'gemini-2.0-flash')
            url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gkey}'
            data = _http_json(url, {
                'systemInstruction': {'parts': [{'text': system}]},
                'contents': [{'role': 'user', 'parts': [{'text': question}]}],
                'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 512}}, {})
            parts = data['candidates'][0]['content']['parts']
            text = ''.join(p.get('text','') for p in parts).strip()
            if text: return text
        except Exception as e:
            print('Gemini error:', e)
    if okey:
        try:
            model = os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')
            data = _http_json('https://api.openai.com/v1/chat/completions', {
                'model': model, 'temperature': 0.2, 'max_tokens': 512,
                'messages': [{'role': 'system', 'content': system},
                             {'role': 'user', 'content': question}]},
                {'Authorization': f'Bearer {okey}'})
            text = (data['choices'][0]['message']['content'] or '').strip()
            if text: return text
        except Exception as e:
            print('OpenAI error:', e)
    return None

FALLBACK_EN = ("I can help with safaris, prices, lodgings, deposits, seasons, minerals and packing. "
               "For anything else please contact petraniraexpeditions@gmail.com or WhatsApp +254794652858.")

# â”€â”€ FAQ answer (real model, grounded retrieval fallback) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def answer_faq(question: str) -> str:
    model_answer = ask_model(question)
    if model_answer:
        return model_answer
    corpus = FAQ_EN or FAQ
    words = [w for w in question.lower().split() if len(w) > 2]
    best, best_score = None, 0
    for f in corpus:
        hay = (f['q'] + ' ' + f['a']).lower()
        score = sum(1 for w in words if w in hay)
        if score > best_score:
            best_score = score; best = f
    if not best or best_score < 1:
        return FALLBACK_EN
    return best['a']

# â”€â”€ Google Gmail (SMTP via OAuth2) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def gmail_token() -> dict:
    token_file = CREDS / 'gmail_token.json'
    if not token_file.exists():
        raise RuntimeError("Gmail not authorized. Run: python ai-agent/gmail_auth.py")
    return json.loads(token_file.read_text())

def send_gmail(to: str, subject: str, body: str):
    import google.auth.transport.requests
    from google.oauth2.credentials import Credentials
    t = gmail_token()
    creds = Credentials(
        token=t['access_token'], refresh_token=t.get('refresh_token'),
        client_id=t['client_id'], client_secret=t['client_secret'],
        token_uri='https://oauth2.googleapis.com/token')
    if creds.expired: creds.refresh(google.auth.transport.requests.Request())
    from googleapiclient.discovery import build
    service = build('gmail', 'v1', credentials=creds)
    msg = MIMEMultipart()
    msg['To'] = to; msg['From'] = 'petraniraexpeditions@gmail.com'; msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId='me', body={'raw': raw}).execute()
    print(f'Email sent to {to}: {subject}')

# â”€â”€ Google Calendar â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def add_calendar_event(title: str, start: str, end: str, description: str = ''):
    """start/end: ISO 8601 e.g. 2026-07-07T09:00:00"""
    import google.auth.transport.requests
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    t = gmail_token()
    creds = Credentials(
        token=t['access_token'], refresh_token=t.get('refresh_token'),
        client_id=t['client_id'], client_secret=t['client_secret'],
        token_uri='https://oauth2.googleapis.com/token')
    if creds.expired: creds.refresh(google.auth.transport.requests.Request())
    service = build('calendar', 'v3', credentials=creds)
    event = {
        'summary': title,
        'description': description,
        'start': {'dateTime': start, 'timeZone': 'Africa/Nairobi'},
        'end':   {'dateTime': end,   'timeZone': 'Africa/Nairobi'},
    }
    result = service.events().insert(calendarId='primary', body=event).execute()
    print('Calendar event created:', result.get('htmlLink'))
    return result

# â”€â”€ Booking lead handler â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def handle_lead(lead: dict):
    """Called when a booking form is submitted. Notify manager + calendar."""
    name  = lead.get('name','?')
    email = lead.get('email','')
    dest  = lead.get('interest','')
    arr   = lead.get('arrival','')
    dep   = lead.get('departure','')
    adults= lead.get('adults','?')
    notes = lead.get('notes','')

    manager_body = f"""New trip request from {name}

Email: {email}
Phone: {lead.get('phone','')}
Destination / package: {dest}
Arrival: {arr}   Departure: {dep}
Adults: {adults}   Children: {lead.get('kids','')}
Notes: {notes}

Action needed: check lodgings near {dest} and reply to the client.
"""
    try:
        send_gmail('petraniraexpeditions@gmail.com', f'New lead â€“ {name} â€“ {dest}', manager_body)
    except Exception as e:
        print('Manager email error:', e)

    # Confirm to visitor
    visitor_body = f"""Hello {name}!

Thank you for reaching out to Petranira Earth & Wild Expeditions.

We received your request for: {dest}
Dates: {arr} â†’ {dep}

The manager is checking lodgings near your chosen destination and will
reply within 24 hours by email or WhatsApp to confirm availability and
send a calendar invite.

Questions? Email petraniraexpeditions@gmail.com or WhatsApp +254794652858.

Welcome aboard,
Petranira Earth & Wild Expeditions
"""
    try:
        send_gmail(email, 'Your trip request â€“ Petranira', visitor_body)
    except Exception as e:
        print('Visitor email error:', e)

    # Calendar block for manager
    if arr and dep:
        try:
            add_calendar_event(
                f'Guest: {name} | {dest}',
                arr + 'T08:00:00', dep + 'T20:00:00',
                f'Email: {email}\nPhone: {lead.get("phone","")}\nAdults: {adults}\nNotes: {notes}')
        except Exception as e:
            print('Calendar error:', e)

# â”€â”€ Daily social post â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
PILLARS = [
    lambda: _post_safari(),
    lambda: _post_destination(),
    lambda: _post_mineral(),
    lambda: _post_tip(),
]

def _post_safari():
    p = random.choice(SAFA)
    return (f"ðŸ¦ {p['name']} â€“ {p['parks']}\n\n"
            f"From â‚¬{int(p['price_pp_6'])} pp (group of 6). Book now â†“\n"
            f"petraniraexpeditions.com\n\n"
            f"#Kenya #Safari #Africa #PetraniraExpeditions")

def _post_destination():
    d = random.choice(DEST)
    return (f"ðŸ“ {d['name']}, {d['country']}\n\n"
            f"{d['blurb']}\n\nBest time: {d['season']}\n\n"
            f"Link in bio â†’ petraniraexpeditions.com\n#Africa #Wildlife #{d['country'].replace(' ','')} #Petranira")

def _post_mineral():
    m = random.choice(MINE['items'])
    price = f"â‚¬{m['price_per_kg']}/kg" if m['price_per_kg'] else 'quoted on request'
    return (f"ðŸ’Ž {m['name']} â€“ from {m['origin']}\n\n"
            f"{price}. Every purchase can be paired with an expedition to the mine itself.\n\n"
            f"petraniraexpeditions.com\n#Minerals #Gemstones #Kenya #Geology #Petranira")

def _post_tip():
    tips = [f['a'] for f in FAQ_EN if 'pack' in f['q'].lower() or 'season' in f['q'].lower()]
    if not tips: tips = ["The best safari moment? Sunrise. Pack warm layers even in summer."]
    return random.choice(tips)[:280] + "\n\nâ€”Petranira Earth & Wild Expeditions\n#SafariTips #Kenya"

def compose_daily_post() -> str:
    day = datetime.date.today().weekday()  # 0=Mon
    text = PILLARS[day % len(PILLARS)]()
    return text

def post_to_x(text: str):
    token_file = CREDS / 'x_token.json'
    if not token_file.exists():
        print('X not authorized. Visit the auth URL in CONNECT.md')
        return
    t = json.loads(token_file.read_text())
    access = t.get('access_token','')
    import urllib.request
    body = json.dumps({'text': text[:280]}).encode()
    req = urllib.request.Request(
        'https://api.twitter.com/2/tweets', data=body,
        headers={'Authorization': f'Bearer {access}', 'Content-Type': 'application/json'})
    try:
        resp = urllib.request.urlopen(req).read()
        print('X post OK:', resp[:100])
    except urllib.error.HTTPError as e:
        print('X post error:', e.code, e.read()[:200])

def post_to_instagram(caption: str, image_url: str = ''):
    """Uses Meta Graph API. Requires INSTAGRAM_ACCOUNT_ID and META_ACCESS_TOKEN."""
    token_file = CREDS / 'meta_token.json'
    if not token_file.exists():
        print('Instagram not authorized. Log in via browser first.')
        return
    t = json.loads(token_file.read_text())
    access = t.get('access_token','')
    acct = os.environ.get('INSTAGRAM_ACCOUNT_ID', t.get('instagram_account_id',''))
    if not acct:
        print('INSTAGRAM_ACCOUNT_ID not set in env.txt')
        return
    # Step 1: create media container
    import urllib.request, urllib.parse
    params = {'caption': caption, 'access_token': access}
    if image_url: params['image_url'] = image_url
    else: params['media_type'] = 'REELS'  # text-only not supported; skip if no image
    url = f'https://graph.facebook.com/v18.0/{acct}/media?' + urllib.parse.urlencode(params)
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, method='POST')).read())
        creation_id = r['id']
        # Step 2: publish
        pub_url = (f'https://graph.facebook.com/v18.0/{acct}/media_publish?'
                   + urllib.parse.urlencode({'creation_id': creation_id, 'access_token': access}))
        result = json.loads(urllib.request.urlopen(urllib.request.Request(pub_url, method='POST')).read())
        print('Instagram post OK:', result)
    except Exception as e:
        print('Instagram post error:', e)

# â”€â”€ Email campaign (batched) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def run_email_campaign(dry_run=True, batch=50):
    import csv
    contacts_file = DATA / 'marketing' / 'campaign_list.csv'
    state_file = CREDS / 'campaign_state.json'
    state = json.loads(state_file.read_text()) if state_file.exists() else {'sent': []}
    sent_set = set(state['sent'])
    contacts = []
    with open(contacts_file, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['email'] not in sent_set:
                contacts.append(row)
    print(f'{len(contacts)} contacts remaining. Sending {"DRY RUN" if dry_run else "LIVE"} batch of {batch}.')
    for c in contacts[:batch]:
        name = (c['name'].split()[0].title() if c['name'] else 'friend')
        subj = 'The Africa you remember â€“ now with Petranira'
        body = f"""Hello {name},

You are viewing this email because at one point in your life you have visited Africa â€“
and people who have stood under that sky tend to want to come back.

I am the team at Petranira Earth & Wild Expeditions, a Kenyan company built by local
guides and operators with over ten years on the ground.

With Petranira you can:
- Return to the parks you loved, or discover new ones across Africa
- Walk the land itself: guided expeditions to gem mines and geological sites
- Buy minerals with documented origin, priced per kilogram
- Have lodgings, camps and airport transfers arranged end to end

Browse safaris and prices: https://petraniraexpeditions.com
WhatsApp: +254 794 652 858

Karibu - welcome back.

Petranira Earth & Wild Expeditions
petraniraexpeditions@gmail.com

â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
To stop receiving these emails, reply with UNSUBSCRIBE.
"""
        if dry_run:
            print(f'  DRY RUN â†’ {c["email"]}: {subj}')
        else:
            try:
                send_gmail(c['email'], subj, body)
                state['sent'].append(c['email'])
            except Exception as e:
                print(f'  Error {c["email"]}: {e}')
    if not dry_run:
        state_file.write_text(json.dumps(state))
        print('Campaign state saved.')

# â”€â”€ CLI â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'help'
    if cmd == 'faq':
        q = ' '.join(sys.argv[2:])
        print(answer_faq(q))
    elif cmd == 'post':
        text = compose_daily_post()
        print('--- post text ---')
        print(text)
        print('-----------------')
        if 'send' in sys.argv:
            post_to_x(text)
            post_to_instagram(text)
    elif cmd == 'campaign':
        dry = '--dry-run' in sys.argv
        run_email_campaign(dry_run=dry)
    elif cmd == 'lead':
        # test with a sample lead
        handle_lead({'name':'Test User','email':'test@example.com',
                     'interest':'Masai Mara','arrival':'2026-09-01','departure':'2026-09-05','adults':'2'})
    else:
        print(__doc__)
