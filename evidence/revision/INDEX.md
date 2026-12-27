# Justice & Co. — Task 2 Supplemental Local Evidence

Evidence generated directly from HTTP traffic against an isolated, disposable local copy of Task 1 portal.
Captured at: 2026-12-27 08:46 UTC
The captured server ran on `127.0.0.1:5057`; a fresh SQLite DB contained 4 synthetic users and 9 synthetic cases.
No requests went to external systems. The main lab database and active server were not modified.
Passwords and `justice_sid` values are redacted at capture time.

| Capture | Role | Method | Path | Status | WP | Observed behavior |
|---|---|---|---|---|---|---|
| [01-public-home.txt](01-public-home.txt) | public | `GET` | `/` | `200` | - |  |
| [02-login-form.txt](02-login-form.txt) | public | `GET` | `/login` | `200` | WP-04 | Login form contains username/password but no csrf token field |
| [03-health.json.txt](03-health.json.txt) | public | `GET` | `/health` | `200` | - |  |
| [04-static-css.txt](04-static-css.txt) | public | `GET` | `/static/style.css` | `200` | - |  |
| [05-anonymous-admin-redirect.txt](05-anonymous-admin-redirect.txt) | public | `GET` | `/admin` | `303` | - | Unauthenticated user redirected to login |
| [06-anonymous-intake-redirect.txt](06-anonymous-intake-redirect.txt) | public | `GET` | `/intake` | `303` | - | Unauthenticated intake redirects to login |
| [07-anonymous-case-redirect.txt](07-anonymous-case-redirect.txt) | public | `GET` | `/case/4` | `303` | - | Unauthenticated case detail redirects to login |
| [08-anonymous-search-redirect.txt](08-anonymous-search-redirect.txt) | public | `GET` | `/case-status` | `303` | - | Unauthenticated search redirects to login |
| [09-login-failure-1.txt](09-login-failure-1.txt) | public | `POST` | `/login` | `401` | WP-05 | A single controlled invalid attempt returns 401; no 429 seen in this limited run |
| [09-login-failure-2.txt](09-login-failure-2.txt) | public | `POST` | `/login` | `401` | WP-05 | A single controlled invalid attempt returns 401; no 429 seen in this limited run |
| [09-login-failure-3.txt](09-login-failure-3.txt) | public | `POST` | `/login` | `401` | WP-05 | A single controlled invalid attempt returns 401; no 429 seen in this limited run |
| [10-client-login-303-cookie.txt](10-client-login-303-cookie.txt) | client | `POST` | `/login` | `303` | WP-06 | Session set-cookie flags captured; Secure absent on HTTP localhost |
| [11-client-intake-form.txt](11-client-intake-form.txt) | client | `GET` | `/intake` | `200` | WP-04 | Form fields shown; no csrf hidden input in response |
| [12-client-case-search-form.txt](12-client-case-search-form.txt) | client | `GET` | `/case-status` | `200` | - |  |
| [13-client-case-search-ref.txt](13-client-case-search-ref.txt) | client | `GET` | `/case-status?ref=DEMO-2026-001` | `200` | WP-01 | Expected normal case lookup returns one generated sample case |
| [14-client-case-search-quote.txt](14-client-case-search-quote.txt) | client | `GET` | `/case-status?ref=%27` | `200` | WP-01 | A single quote in ref triggers the app generic DB error response; candidate unsafe SQL construction |
| [15-client-own-case.txt](15-client-own-case.txt) | client | `GET` | `/case/1` | `200` | WP-02 | Client 001 can view their own generated case ID 1 |
| [16-client-other-case.txt](16-client-other-case.txt) | client | `GET` | `/case/4` | `200` | WP-02 | Same Client 001 session can view Client 002 generated case ID 4 |
| [17-client-admin-denied.txt](17-client-admin-denied.txt) | client | `GET` | `/admin` | `403` | - | Client user denied admin interface (403) |
| [18-client-intake-no-csrf.txt](18-client-intake-no-csrf.txt) | client | `POST` | `/intake` | `303` | WP-03, WP-04 | Controlled generated record submitted without a CSRF token; body contains harmless HTML marker |
| [19-client-intake-result-escaped.txt](19-client-intake-result-escaped.txt) | client | `GET` | `/case/10` | `200` | WP-03 | Case detail renders marker encoded, showing one safe output context |
| [20-client-logout.txt](20-client-logout.txt) | client | `POST` | `/logout` | `303` | - | Logout expires the session cookie |
| [21-client-cookie-after-logout.txt](21-client-cookie-after-logout.txt) | client | `GET` | `/intake` | `303` | - | Former client session no longer grants access after logout |
| [22-admin-login-303-cookie.txt](22-admin-login-303-cookie.txt) | admin | `POST` | `/login` | `303` | WP-06 | Admin cookie flags observed directly |
| [23-admin-dashboard-stored-html.txt](23-admin-dashboard-stored-html.txt) | admin | `GET` | `/admin` | `200` | WP-03 | Admin table response contains literal <b>LAB-MARKER-ONLY</b> in generated description, not HTML escaped |
| [24-admin-intake-form.txt](24-admin-intake-form.txt) | admin | `GET` | `/intake` | `200` | - | Admin role can view client intake form |
| [25-admin-case-search-ref.txt](25-admin-case-search-ref.txt) | admin | `GET` | `/case-status?ref=DEMO-2026-004` | `200` | - | Admin can perform case search |
| [26-admin-case-detail.txt](26-admin-case-detail.txt) | admin | `GET` | `/case/1` | `200` | - | Admin can view generated case detail |
| [27-admin-home.txt](27-admin-home.txt) | admin | `GET` | `/` | `200` | - | Admin can view authenticated homepage |
| [28-admin-logout.txt](28-admin-logout.txt) | admin | `POST` | `/logout` | `303` | - | Admin logout works |

## Interpretation and limits

- WP-01: normal case lookup returns a result; a malformed single quote produces a database-error response. This supports an unsafe SQL query construction concern, not automatically arbitrary data extraction.
- WP-02: sample client 001 can view case ID 4 owned by sample client 002. This demonstrates a broken object-ownership check in the training lab.
- WP-03: harmless `<b>` markup in a client-supplied case description is returned unescaped in the admin HTML; script execution was not tested in Task 2.
- WP-04: intake form and POST lack a CSRF token in the observed workflow; `SameSite=Lax` mitigates some cross-site request scenarios, so exploitability is not established here.
- WP-05: three controlled invalid login attempts returned 401 and no 429; three attempts alone cannot establish that an application never rate limits.
- WP-06: login `Set-Cookie` includes `HttpOnly; SameSite=Lax; Path=/` and lacks `Secure`, as expected for HTTP loopback. This is a production hardening consideration, not an exploit proven against localhost.

**Do not publish raw unredacted Burp captures or real personal data.**
