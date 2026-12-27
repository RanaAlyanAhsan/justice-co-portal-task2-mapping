#!/usr/bin/env python3
"""Capture reproducible Task-2 HTTP evidence against an isolated LOCAL copy.

This script never contacts a public hostname. It uses the Task-1 app.py and seed_data.py,
starts its own loopback instance on 127.0.0.1:5055 with a disposable SQLite database,
issues a small, bounded series of requests, redacts passwords and session cookie values,
and terminates the temporary server. No real people or client data are used.

Run from the Task-1 repository directory:
    python3 scripts/capture_task2_evidence.py
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import http.client
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlencode

BASE = Path(__file__).resolve().parents[1]
SAMPLE_PASSWORD = 'LabOnly!2026'   # Artificial training password only.
TOKEN_RE = re.compile(r'(justice_sid=)[^;\s]*', re.I)
PASS_RE = re.compile(r'((?:password|passwd)=)[^&\s]*', re.I)


def sanitized(s: str) -> str:
    return PASS_RE.sub(r'\1[REDACTED]', TOKEN_RE.sub(r'\1<REDACTED>', s))


def assert_local(port: int) -> None:
    if not 1024 <= port <= 65535:
        raise SystemExit('Port must be between 1024 and 65535')
    if not (BASE / 'app.py').is_file() or not (BASE / 'seed_data.py').is_file():
        raise SystemExit('Place script inside Task-1 portal: scripts/capture_task2_evidence.py')
    with socket.socket() as s:
        try:
            s.bind(('127.0.0.1', port))
        except OSError as exc:
            raise SystemExit(f'127.0.0.1:{port} is busy. Try --port 5056. Details: {exc}')


def request(port: int, method: str, path: str, form: dict | None = None, sid: str | None = None):
    headers = {'User-Agent': 'JusticeTask2-Evidence/1.0', 'Accept': 'text/html,application/json,text/css'}
    body = None
    if sid:
        headers['Cookie'] = f'justice_sid={sid}'
    if form is not None:
        body = urlencode(form)
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
    con = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        con.request(method, path, body=body, headers=headers)
        response = con.getresponse()
        raw_headers = list(response.getheaders())
        payload = response.read().decode('utf-8', errors='replace')
        return (response.status, response.reason, raw_headers, payload, headers, body)
    finally:
        con.close()


def header(headers, name):
    return next((value for key, value in headers if key.casefold() == name.casefold()), '')


def token_from(headers):
    sc = header(headers, 'Set-Cookie')
    match = re.search(r'justice_sid=([^;]+)', sc)
    if not match or not match.group(1):
        raise AssertionError('Expected Set-Cookie justice_sid after login')
    return match.group(1)


def main() -> None:
    parser = argparse.ArgumentParser(description='Capture local Justice Task 2 evidence using an isolated database')
    parser.add_argument('--port', type=int, default=5055, help='Only binds to 127.0.0.1 (default 5055)')
    args = parser.parse_args()
    port = args.port
    assert_local(port)
    out = BASE / 'evidence' / 'revision'
    out.mkdir(parents=True, exist_ok=True)
    captured = []

    def capture(filename, role, method, path, *, form=None, sid=None,
                status=200, markers=(), weakpoint='-', observation=''):
        result = request(port, method, path, form, sid)
        actual, reason, h, payload, sent_h, body = result
        if actual != status:
            raise AssertionError(f'{filename}: expected HTTP {status}, got {actual}: {payload[:220]}')
        for marker in markers:
            if marker not in payload and marker not in '\n'.join(f'{k}: {v}' for k, v in h):
                raise AssertionError(f'{filename}: expected response marker {marker!r} missing')
        request_lines = [f'{method} {path} HTTP/1.1', f'Host: 127.0.0.1:{port}']
        request_lines += [f'{k}: {v}' for k, v in sent_h.items()]
        if body is not None:
            request_lines.append(f'Content-Length: {len(body.encode("utf-8"))}')
        request_lines.append('')
        if body is not None:
            request_lines.append(body)
        response_lines = [f'HTTP/1.1 {actual} {reason}']
        response_lines.extend(f'{k}: {v}' for k, v in h)
        response_lines.extend(['', payload])
        content = (f'Justice & Co. — LOCAL HTTP capture, generated sample data only\n'
                   f'Role: {role}\nPotential weak point: {weakpoint}\n'
                   f'Observed: {observation}\n'
                   f'URL target: http://127.0.0.1:{port}\n'
                   f'Password and justice_sid token values: permanently redacted below.\n\n'
                   + 'REQUEST (sent, with redactions)\n' + '\n'.join(request_lines)
                   + '\n\nRESPONSE (received, with redactions)\n' + '\n'.join(response_lines) + '\n')
        (out / filename).write_text(sanitized(content), encoding='utf-8')
        captured.append((filename, role, method, path, actual, weakpoint, observation))
        print(f'PASS {actual:3d} {role:12} {method:4} {path:42} {filename}')
        return result

    with tempfile.TemporaryDirectory(prefix='justice_task2_disposable_') as temp:
        temp_db = Path(temp) / 'sample.db'
        seed = subprocess.run([sys.executable, str(BASE / 'seed_data.py'), '--db', str(temp_db)],
                              text=True, capture_output=True)
        if seed.returncode:
            raise SystemExit('Sample database seed failed: ' + seed.stderr)
        env = os.environ.copy()
        env['DB_PATH'] = str(temp_db)
        env['PORT'] = str(port)
        with open(os.devnull, 'w') as devnull:
            server = subprocess.Popen([sys.executable, str(BASE / 'app.py')],
                                      cwd=str(BASE), env=env, stdout=devnull, stderr=devnull)
            try:
                for _ in range(90):
                    if server.poll() is not None:
                        raise RuntimeError('Temporary server stopped unexpectedly')
                    try:
                        if request(port, 'GET', '/health')[0] == 200:
                            break
                    except (OSError, http.client.HTTPException):
                        time.sleep(0.1)
                else:
                    raise RuntimeError('Temporary server did not start')
                print('Isolated lab: http://127.0.0.1:%d — disposable sample SQLite DB' % port)

                # Public and anonymous route/role inventory.
                capture('01-public-home.txt', 'public', 'GET', '/', markers=('Clear information.',))
                capture('02-login-form.txt', 'public', 'GET', '/login', markers=('name="username"', 'name="password"'), weakpoint='WP-04', observation='Login form contains username/password but no csrf token field')
                capture('03-health.json.txt', 'public', 'GET', '/health', markers=('localhost-demo',))
                capture('04-static-css.txt', 'public', 'GET', '/static/style.css', markers=('{',))
                capture('05-anonymous-admin-redirect.txt', 'public', 'GET', '/admin', status=303, markers=('Location: /login',), observation='Unauthenticated user redirected to login')
                capture('06-anonymous-intake-redirect.txt', 'public', 'GET', '/intake', status=303, markers=('Location: /login',), observation='Unauthenticated intake redirects to login')
                capture('07-anonymous-case-redirect.txt', 'public', 'GET', '/case/4', status=303, markers=('Location: /login',), observation='Unauthenticated case detail redirects to login')
                capture('08-anonymous-search-redirect.txt', 'public', 'GET', '/case-status', status=303, markers=('Location: /login',), observation='Unauthenticated search redirects to login')

                # A few low-volume authentication failures, not a brute-force test.
                for i in range(1, 4):
                    capture(f'09-login-failure-{i}.txt', 'public', 'POST', '/login',
                            form={'username': 'sample_client_01', 'password': 'LabOnlyWrong!'},
                            status=401, markers=('Login failed',), weakpoint='WP-05',
                            observation='A single controlled invalid attempt returns 401; no 429 seen in this limited run')

                client_login = capture('10-client-login-303-cookie.txt', 'client', 'POST', '/login',
                      form={'username':'sample_client_01', 'password':SAMPLE_PASSWORD},
                      status=303, markers=('Location: /', 'Set-Cookie: justice_sid='),
                      weakpoint='WP-06', observation='Session set-cookie flags captured; Secure absent on HTTP localhost')
                client_sid = token_from(client_login[2])
                capture('11-client-intake-form.txt', 'client', 'GET', '/intake', sid=client_sid,
                        markers=('name="title"', 'name="category"', 'name="description"'),
                        weakpoint='WP-04', observation='Form fields shown; no csrf hidden input in response')
                capture('12-client-case-search-form.txt', 'client', 'GET', '/case-status', sid=client_sid,
                        markers=('name="ref"',))
                capture('13-client-case-search-ref.txt', 'client', 'GET', '/case-status?ref=DEMO-2026-001', sid=client_sid,
                        markers=('Results (1)', 'Sample contract review'),
                        weakpoint='WP-01', observation='Expected normal case lookup returns one generated sample case')
                capture('14-client-case-search-quote.txt', 'client', 'GET', '/case-status?ref=%27', sid=client_sid,
                        markers=('Unable to complete lookup.',), weakpoint='WP-01',
                        observation='A single quote in ref triggers the app generic DB error response; candidate unsafe SQL construction')
                capture('15-client-own-case.txt', 'client', 'GET', '/case/1', sid=client_sid,
                        markers=('Sample contract review', 'Sample Client 001'), weakpoint='WP-02',
                        observation='Client 001 can view their own generated case ID 1')
                capture('16-client-other-case.txt', 'client', 'GET', '/case/4', sid=client_sid,
                        markers=('Sample tenancy issue', 'Sample Client 002'), weakpoint='WP-02',
                        observation='Same Client 001 session can view Client 002 generated case ID 4')
                capture('17-client-admin-denied.txt', 'client', 'GET', '/admin', sid=client_sid,
                        status=403, markers=('Access denied', 'Admin users only'),
                        observation='Client user denied admin interface (403)')

                marker = '<b>LAB-MARKER-ONLY</b>'
                intake = capture('18-client-intake-no-csrf.txt', 'client', 'POST', '/intake', sid=client_sid,
                        form={'title':'Lab validation only','category':'Contract','description': marker},
                        status=303, markers=('Location: /case/10',), weakpoint='WP-03, WP-04',
                        observation='Controlled generated record submitted without a CSRF token; body contains harmless HTML marker')
                capture('19-client-intake-result-escaped.txt', 'client', 'GET', '/case/10', sid=client_sid,
                        markers=('LAB-MARKER-ONLY', '&lt;b&gt;'), weakpoint='WP-03',
                        observation='Case detail renders marker encoded, showing one safe output context')
                capture('20-client-logout.txt', 'client', 'POST', '/logout', sid=client_sid,
                        status=303, markers=('Location: /login', 'Max-Age=0'),
                        observation='Logout expires the session cookie')
                capture('21-client-cookie-after-logout.txt', 'client', 'GET', '/intake', sid=client_sid,
                        status=303, markers=('Location: /login',),
                        observation='Former client session no longer grants access after logout')

                admin_login = capture('22-admin-login-303-cookie.txt', 'admin', 'POST', '/login',
                        form={'username': 'sample_admin', 'password':SAMPLE_PASSWORD},
                        status=303, markers=('Location: /', 'Set-Cookie: justice_sid='),
                        weakpoint='WP-06', observation='Admin cookie flags observed directly')
                admin_sid = token_from(admin_login[2])
                capture('23-admin-dashboard-stored-html.txt', 'admin', 'GET', '/admin', sid=admin_sid,
                        markers=('Admin area', marker), weakpoint='WP-03',
                        observation='Admin table response contains literal <b>LAB-MARKER-ONLY</b> in generated description, not HTML escaped')
                capture('24-admin-intake-form.txt', 'admin', 'GET', '/intake', sid=admin_sid,
                        markers=('Client intake', 'name="title"'),
                        observation='Admin role can view client intake form')
                capture('25-admin-case-search-ref.txt', 'admin', 'GET', '/case-status?ref=DEMO-2026-004', sid=admin_sid,
                        markers=('Results (1)', 'Sample tenancy issue'),
                        observation='Admin can perform case search')
                capture('26-admin-case-detail.txt', 'admin', 'GET', '/case/1', sid=admin_sid,
                        markers=('Sample contract review',), observation='Admin can view generated case detail')
                capture('27-admin-home.txt', 'admin', 'GET', '/', sid=admin_sid,
                        markers=('Clear information.',), observation='Admin can view authenticated homepage')
                capture('28-admin-logout.txt', 'admin', 'POST', '/logout', sid=admin_sid,
                        status=303, markers=('Location: /login',), observation='Admin logout works')

            finally:
                server.terminate()
                try:
                    server.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=3)

    # Index and public-safe assertions are generated only after complete capture.
    lines = [
      '# Justice & Co. — Task 2 Supplemental Local Evidence', '',
      'Evidence generated directly from HTTP traffic against an isolated, disposable local copy of Task 1 portal.',
      'Captured at: ' + datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
      'The captured server ran on `127.0.0.1:%s`; a fresh SQLite DB contained 4 synthetic users and 9 synthetic cases.' % port,
      'No requests went to external systems. The main lab database and active server were not modified.',
      'Passwords and `justice_sid` values are redacted at capture time.',
      '', '| Capture | Role | Method | Path | Status | WP | Observed behavior |',
      '|---|---|---|---|---|---|---|'
    ]
    for filename, role, method, path, status, wp, observation in captured:
        clean_observation = observation.replace('|', '/')
        lines.append(f'| [{filename}]({filename}) | {role} | `{method}` | `{path}` | `{status}` | {wp} | {clean_observation} |')
    lines += [
        '', '## Interpretation and limits', '',
        '- WP-01: normal case lookup returns a result; a malformed single quote produces a database-error response. This supports an unsafe SQL query construction concern, not automatically arbitrary data extraction.',
        '- WP-02: sample client 001 can view case ID 4 owned by sample client 002. This demonstrates a broken object-ownership check in the training lab.',
        '- WP-03: harmless `<b>` markup in a client-supplied case description is returned unescaped in the admin HTML; script execution was not tested in Task 2.',
        '- WP-04: intake form and POST lack a CSRF token in the observed workflow; `SameSite=Lax` mitigates some cross-site request scenarios, so exploitability is not established here.',
        '- WP-05: three controlled invalid login attempts returned 401 and no 429; three attempts alone cannot establish that an application never rate limits.',
        '- WP-06: login `Set-Cookie` includes `HttpOnly; SameSite=Lax; Path=/` and lacks `Secure`, as expected for HTTP loopback. This is a production hardening consideration, not an exploit proven against localhost.',
        '', '**Do not publish raw unredacted Burp captures or real personal data.**'
    ]
    (out / 'INDEX.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'\nALL {len(captured)} LOCAL HTTP CHECKS PASSED')
    print('Evidence: ' + str(out))
    print('No real client data used; temp database and server removed.')


if __name__ == '__main__':
    main()
