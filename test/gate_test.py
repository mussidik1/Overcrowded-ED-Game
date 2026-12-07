"""The private testing gate (v0.47): on edcodeblack.com the game opens on a Google sign-in screen. Testers on the list get in;
the owner's account also needs an authenticator code (set up once). Google, Supabase Auth and the database are stubbed."""
import os, json, mimetypes
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
from _browser import launch, ok, errors, finish
CALL = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'supabase', 'tests', 'client_call.json')))
STUB_ERR = sorted({'not_tester', 'mfa', 'signed_out'})   # the answers the stub below gives (R2.16-08: the same as the contract's)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CBURL = json.load(open(os.path.join(ROOT, 'src', 'backend.json')))['url'].rstrip('/')
state = {'on': True, 'enrolled': False, 'authorize': None, 'down': False}

def site(route):
    path = route.request.url.split('edcodeblack.com/', 1)[1].split('?')[0] or 'index.html'
    f = os.path.join(ROOT, path)
    if path == 'sw.js' or not os.path.isfile(f): route.fulfill(status=404, body=''); return
    route.fulfill(status=200, body=open(f, 'rb').read(), content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream')
def session(who):   # what Supabase Auth answers with a session
    return json.dumps({'access_token': 'tok-' + who, 'refresh_token': 'r-' + who, 'expires_in': 3600, 'user': {'email': who.split('-')[0] + '@example.com'}})
def backend(route):
    if state['down']: route.abort(); return
    u = urlparse(route.request.url); p = u.path; q = parse_qs(u.query); auth = route.request.headers.get('authorization', '')
    body = json.loads(route.request.post_data or '{}') if route.request.post_data else {}
    J = lambda o, st=200: route.fulfill(status=st, content_type='application/json', body=o if isinstance(o, str) else json.dumps(o))
    if p.endswith('/rpc/cb_gate_on'): return J(state['on'])
    if p.endswith('/rpc/cb_tester_check'):
        if not state['on']: return J({'ok': True})
        tok = auth.replace('Bearer ', '')
        return J({'tok-tester': {'ok': True}, 'tok-stranger': {'error': 'not_tester'}, 'tok-owner': {'error': 'mfa'}, 'tok-owner-aal2': {'ok': True}}.get(tok, {'error': 'signed_out'}))
    if p.endswith('/auth/v1/authorize'): state['authorize'] = q; return route.fulfill(status=200, content_type='text/html', body='<p>Google</p>')
    if p.endswith('/auth/v1/token') and q.get('grant_type') == ['pkce']:
        return J(session(body['auth_code'])) if body.get('code_verifier') else J({'error': 'bad'}, 400)
    if p.endswith('/auth/v1/user'): return J({'email': 'owner@example.com', 'factors': [{'id': 'f1', 'factor_type': 'totp', 'status': 'verified'}] if state['enrolled'] else []})
    if p.endswith('/auth/v1/factors') and route.request.method == 'POST':
        return J({'id': 'f1', 'totp': {'qr_code': 'data:image/svg+xml;utf-8,<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>', 'secret': 'JBSWY3DPEHPK3PXP', 'uri': 'otpauth://totp/x'}})
    if p.endswith('/challenge'): return J({'id': 'c1'})
    if p.endswith('/verify'):
        if body.get('code') == '123456': state['enrolled'] = True; return J(session('owner-aal2'))
        return J({'msg': 'Invalid TOTP code entered'}, 422)
    if p.endswith('/auth/v1/logout'): return route.fulfill(status=204, body='')
    route.fulfill(status=404, body='')

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, service_workers='block')
    ctx.add_init_script("try { localStorage.setItem('oc-3d', '0'); } catch (e) {}")
    ctx.route('https://edcodeblack.com/**', site); ctx.route(CBURL + '/**', backend)
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    gate_open = lambda: not page.locator('#gate').count() and page.is_visible('#title') and J("getComputedStyle(document.getElementById('title')).visibility") == 'visible'

    page.goto('https://edcodeblack.com/'); page.wait_for_timeout(900)
    ok(STUB_ERR == sorted(CALL['answers']['cb_tester_check']) and CALL['responses']['cb_tester_check'] == ['ok'] and CALL['calls']['cb_tester_check'] == {}, 'the stubbed tester check gives exactly the answers the contract file lists (R2.16-08)')
    ok(page.is_visible('#gate') and J("getComputedStyle(document.getElementById('title')).visibility") == 'hidden', 'edcodeblack.com opens on the sign-in screen, the game hidden')
    ok('Sign in with Google' in page.inner_text('#gate') and 'Code Black' in page.inner_text('#gate'), 'a plain front page: the name and Sign in with Google')
    ok(J("(() => { const d = document.querySelector('#gate .gate-priv'); return !!d && /email, name/.test(d.innerText) && /network address/.test(d.textContent) && /deleted at launch/.test(d.textContent); })()"), 'before signing in, the card says what Google sign-in shares and when it is deleted (R2.16-01)')
    page.screenshot(path=os.path.join(os.path.dirname(__file__), 'shots', 'gate.png'))
    for w, h in [(320, 640), (390, 844), (844, 390)]:
        page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(150)
        fit = J("(() => { const r = document.querySelector('#gateG').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.height >= 44; })()")
        ok(fit, f'{w}x{h}: the Google button fits and is 44 px tall')
    page.set_viewport_size({'width': 390, 'height': 844})

    page.click('#gateG'); page.wait_for_timeout(800)
    a = state['authorize'] or {}
    ok(a.get('provider') == ['google'] and a.get('code_challenge_method') == ['s256'] and len((a.get('code_challenge') or [''])[0]) == 43 and (a.get('redirect_to') or [''])[0].startswith('https://edcodeblack.com/'),
       f'it goes to Google through Supabase, with a PKCE challenge and edcodeblack.com to come back to ({a})')
    page.goto('https://edcodeblack.com/?code=tester'); page.wait_for_timeout(1200)
    ok(gate_open() and '?code' not in page.url, 'back from Google, a tester gets in, and the code leaves the address bar')
    page.reload(); page.wait_for_timeout(1200)
    ok(gate_open(), 'this device stays signed in')

    J("localStorage.removeItem('oc-auth'); localStorage.removeItem('oc-gate-ok'); sessionStorage.setItem('oc-pkce', 'v')")
    page.goto('https://edcodeblack.com/?code=stranger'); page.wait_for_timeout(1200)
    ok(page.is_visible('#gate') and 'isn’t on the tester list' in page.inner_text('#gate') and 'stranger@example.com' in page.inner_text('#gate') and 'person who invited you' in page.inner_text('#gate'), 'a Google account not on the list is told so, by email, with a next step')
    page.click('#gateOut'); page.wait_for_timeout(500)
    ok(page.is_visible('#gateG') and J("localStorage.getItem('oc-auth')") is None, 'Use another account signs out and offers Google again')

    J("sessionStorage.setItem('oc-pkce', 'v')")
    page.goto('https://edcodeblack.com/?code=owner'); page.wait_for_timeout(1200)
    ok(page.is_visible('#gate') and page.locator('#gate .gate-qr').count() == 1 and 'JBSWY3DPEHPK3PXP' in page.inner_text('#gate'), 'the owner sets up the authenticator first: a QR code and the key')
    page.screenshot(path=os.path.join(os.path.dirname(__file__), 'shots', 'gate_mfa.png'))
    page.fill('#gateC', '000000'); page.click('#gate button[type="submit"]'); page.wait_for_timeout(600)
    ok(page.is_visible('#gate') and 'isn’t right' in page.inner_text('#gate .gate-msg'), 'a wrong code is refused')
    page.fill('#gateC', '12'); page.click('#gate button[type="submit"]'); page.wait_for_timeout(300)
    ok('6 digits' in page.inner_text('#gate .gate-msg'), 'a short code asks for 6 digits')
    page.fill('#gateC', '123456'); page.click('#gate button[type="submit"]'); page.wait_for_timeout(1200)
    ok(gate_open(), 'the right code lets the owner in')

    J("localStorage.removeItem('oc-auth'); localStorage.removeItem('oc-gate-ok'); sessionStorage.setItem('oc-pkce', 'v')")
    page.goto('https://edcodeblack.com/?code=owner'); page.wait_for_timeout(1200)
    ok(page.is_visible('#gateC') and page.locator('#gate .gate-qr').count() == 0, 'next time, the owner just enters a code (no setup)')

    J("localStorage.setItem('oc-gate-ok', '1')"); state['down'] = True; page.goto('https://edcodeblack.com/'); page.wait_for_timeout(1500)
    ok(gate_open(), 'offline, a device that got in before plays')
    state['down'] = False; J("localStorage.clear()"); state['on'] = False; page.goto('https://edcodeblack.com/'); page.wait_for_timeout(1200)
    ok(gate_open(), 'with the gate switched off in the database (launch), anyone goes straight in')
    b.close()
finish()
