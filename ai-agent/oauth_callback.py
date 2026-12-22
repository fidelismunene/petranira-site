"""
OAuth callback server - run once to capture X/Instagram tokens.
Run: python ai-agent/oauth_callback.py
Then visit the auth URL in your browser.
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json, urllib.request, urllib.parse, base64, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env = {}
for line in open(os.path.join(ROOT, '.credentials', 'env.txt')):
    k,_,v = line.strip().partition('=')
    if k: env[k]=v

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        p = urlparse(self.path)
        q = parse_qs(p.query)
        if '/oauth/x/callback' in p.path:
            code = q.get('code', [None])[0]
            state = q.get('state', [None])[0]
            if state != env.get('X_STATE'):
                self.respond(400, 'State mismatch'); return
            token = self.exchange_x(code)
            with open(os.path.join(ROOT, '.credentials', 'x_token.json'), 'w') as f:
                json.dump(token, f, indent=2)
            self.respond(200, 'X connected. You can close this tab.')
            print('X token saved:', token.get('access_token','')[:20]+'...')
        elif '/oauth/meta/callback' in p.path:
            code = q.get('code', [None])[0]
            token = self.exchange_meta(code)
            with open(os.path.join(ROOT, '.credentials', 'meta_token.json'), 'w') as f:
                json.dump(token, f, indent=2)
            self.respond(200, 'Facebook/Instagram connected.')
            print('Meta token saved')
        else:
            self.respond(404, 'Unknown path')

    def exchange_x(self, code):
        cid = env['X_CLIENT_ID']; cs = env['X_CLIENT_SECRET']
        verifier = env['X_VERIFIER']
        data = urllib.parse.urlencode({
            'code': code, 'grant_type': 'authorization_code',
            'redirect_uri': 'https://petraniraexpeditions.com/oauth/x/callback',
            'code_verifier': verifier
        }).encode()
        creds = base64.b64encode(f'{cid}:{cs}'.encode()).decode()
        req = urllib.request.Request('https://api.twitter.com/2/oauth2/token', data=data,
              headers={'Authorization': f'Basic {creds}', 'Content-Type': 'application/x-www-form-urlencoded'})
        return json.loads(urllib.request.urlopen(req).read())

    def exchange_meta(self, code):
        app_id = env.get('META_APP_ID','')
        app_secret = env.get('META_APP_SECRET','')
        data = urllib.parse.urlencode({
            'client_id': app_id, 'client_secret': app_secret,
            'redirect_uri': 'https://petraniraexpeditions.com/oauth/meta/callback',
            'code': code
        }).encode()
        req = urllib.request.Request('https://graph.facebook.com/v18.0/oauth/access_token',
              data=data, headers={'Content-Type': 'application/x-www-form-urlencoded'})
        return json.loads(urllib.request.urlopen(req).read())

    def respond(self, code, text):
        self.send_response(code)
        self.send_header('Content-Type','text/plain')
        self.end_headers()
        self.wfile.write(text.encode())
    def log_message(self, *a): pass

if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 8787), Handler).serve_forever()
