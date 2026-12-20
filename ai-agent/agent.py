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

FAQ  = load_json(DATA / 'faq.json')
SAFA = load_json(DATA / 'safaris.json')
DEST = load_json(DATA / 'destinations.json')
MINE = load_json(DATA / 'minerals.json')

# ── FAQ answer (retrieval) ──────────────────────────────────────────────────
def answer_faq(question: str) -> str:
    words = [w for w in question.lower().split() if len(w) > 2]
    best, best_score = None, 0
    for f in FAQ:
        hay = (f['q'] + ' ' + f['a']).lower()
        score = sum(1 for w in words if w in hay)
        if score > best_score:
            best_score = score; best = f
    if not best or best_score < 1:
        return ("Jambo! I can help with safaris, prices, lodgings, deposits, seasons and packing. "
                "For anything else please contact petraniraexpeditions@gmail.com or WhatsApp +254794652858.")
    return best['a']

# ── Google Gmail (SMTP via OAuth2) ─────────────────────────────────────────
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

# ── Google Calendar ─────────────────────────────────────────────────────────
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

# ── Booking lead handler ────────────────────────────────────────────────────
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
        send_gmail('petraniraexpeditions@gmail.com', f'New lead – {name} – {dest}', manager_body)
    except Exception as e:
        print('Manager email error:', e)

    # Confirm to visitor
    visitor_body = f"""Jambo {name}!

Thank you for reaching out to Petranira Earth & Wild Expeditions.

We received your request for: {dest}
Dates: {arr} → {dep}

The manager is checking lodgings near your chosen destination and will
reply within 24 hours by email or WhatsApp to confirm availability and
send a calendar invite.

Questions? Email petraniraexpeditions@gmail.com or WhatsApp +254794652858.

Karibu,
Petranira Earth & Wild Expeditions
"""
    try:
        send_gmail(email, 'Your trip request – Petranira', visitor_body)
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

# ── Daily social post ────────────────────────────────────────────────────────
PILLARS = [
    lambda: _post_safari(),
    lambda: _post_destination(),
    lambda: _post_mineral(),
    lambda: _post_tip(),
]

def _post_safari():
    p = random.choice(SAFA)
    return (f"🦁 {p['name']} – {p['parks']}\n\n"
            f"From €{int(p['price_pp_6'])} pp (group of 6). Book now ↓\n"
            f"petraniraexpeditions.com\n\n"
            f"#Kenya #Safari #Africa #PetraniraExpeditions")

def _post_destination():
    d = random.choice(DEST)
    return (f"📍 {d['name']}, {d['country']}\n\n"
            f"{d['blurb']}\n\nBest time: {d['season']}\n\n"
            f"Link in bio → petraniraexpeditions.com\n#Africa #Wildlife #{d['country'].replace(' ','')} #Petranira")

def _post_mineral():
    m = random.choice(MINE['items'])
    price = f"€{m['price_per_kg']}/kg" if m['price_per_kg'] else 'quoted on request'
    return (f"💎 {m['name']} – from {m['origin']}\n\n"
            f"{price}. Every purchase can be paired with an expedition to the mine itself.\n\n"
            f"petraniraexpeditions.com\n#Minerals #Gemstones #Kenya #Geology #Petranira")

def _post_tip():
    tips = [f['a'] for f in FAQ if 'PORTARE' in f['q'].upper() or 'SEASON' in f['q'].upper() or 'PERIODO' in f['q'].upper()]
    if not tips: tips = ["The best safari moment? Sunrise. Pack warm layers even in summer."]
    return random.choice(tips)[:280] + "\n\n—Petranira Earth & Wild Expeditions\n#SafariTips #Kenya"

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

# ── Email campaign (batched) ─────────────────────────────────────────────────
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
        subj = 'The Africa you remember – now with Petranira'
        body = f"""Jambo {name},

You are viewing this email because at one point in your life you have visited Africa –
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

Karibu tena – welcome back.

Petranira Earth & Wild Expeditions
petraniraexpeditions@gmail.com

──────────────────────────────
To stop receiving these emails, reply with UNSUBSCRIBE.
"""
        if dry_run:
            print(f'  DRY RUN → {c["email"]}: {subj}')
        else:
            try:
                send_gmail(c['email'], subj, body)
                state['sent'].append(c['email'])
            except Exception as e:
                print(f'  Error {c["email"]}: {e}')
    if not dry_run:
        state_file.write_text(json.dumps(state))
        print('Campaign state saved.')

# ── CLI ──────────────────────────────────────────────────────────────────────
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
