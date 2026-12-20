"""
One-time Gmail + Calendar OAuth authorization.
Run: python ai-agent/gmail_auth.py
Opens a browser, you approve, the token is saved to .credentials/gmail_token.json.
"""
import os, json, pathlib

ROOT = pathlib.Path(__file__).parent.parent
CREDS = ROOT / '.credentials'
OAUTH = CREDS / 'google_oauth.json'
TOKEN = CREDS / 'gmail_token.json'

SCOPES = [
    'https://mail.google.com/',
    'https://www.googleapis.com/auth/calendar',
]

def main():
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        print("Install first: pip install google-auth-oauthlib google-api-python-client")
        return

    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(OAUTH), SCOPES)
            creds = flow.run_local_server(port=8788, open_browser=True)
        with open(TOKEN, 'w') as f:
            # save with client_id and secret so the agent can refresh
            d = json.loads(creds.to_json())
            cco = json.loads(OAUTH.read_text())['web']
            d['client_id'] = cco['client_id']
            d['client_secret'] = cco['client_secret']
            json.dump(d, f, indent=2)
    print('Gmail + Calendar authorized. Token saved to .credentials/gmail_token.json')

if __name__ == '__main__':
    main()
