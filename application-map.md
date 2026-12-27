# Justice & Co. — Task 2 Application Map (Mentor Revision)

**Client scenario:** Justice & Co. Law Associates (fictional); **authorized target:** self-owned local Python/SQLite training portal; **data:** generated synthetic accounts and cases only. **Activity:** application mapping and low-impact observations, not a production penetration test.

## Evidence integrity and provenance

- The original Burp Suite screenshots in `evidence/01-...png` through `06-...png` came from the intern's Ubuntu localhost portal at **`127.0.0.1:5000`**. Session-token values are redacted.
- The supplementary **HTTP request/response text captures** in [`evidence/revision/INDEX.md`](evidence/revision/INDEX.md) are produced by [`scripts/capture_task2_evidence.py`](scripts/capture_task2_evidence.py), which starts the *same Task 1 application code* on **`127.0.0.1`** using a temporary SQLite database and an alternate local port (specified in the capture files). They contain the actual HTTP status, headers, and response body observed during that run. Password and `justice_sid` values are redacted before saving.
- This is deliberately **not** a claim that the automated captures were collected from Burp Suite: they are reproducible HTTP text captures. The original six images remain the Burp evidence. When submitting evidence as work performed in the intern's own VM, run the capture script in that VM and replace these supplemental files with that output.
- **Observed** means directly supported by a HTTP capture; **Source-derived** means inferred from `app.py` only. Suspected issues remain Task 3 candidates unless an observed behavior specifically proves the limited claim.

## Role access map

| Role/session | Pages and behavior observed | Request and response evidence |
|---|---|---|
| Public (no session) | `/` 200, `/login` 200, `/health` 200 JSON, `/static/style.css` 200 CSS | [01](evidence/revision/01-public-home.txt), [02](evidence/revision/02-login-form.txt), [03](evidence/revision/03-health.json.txt), [04](evidence/revision/04-static-css.txt) |
| Public (no session) | `/intake`, `/case-status`, `/case/4`, `/admin` redirect `303` to `/login` | [06](evidence/revision/06-anonymous-intake-redirect.txt), [08](evidence/revision/08-anonymous-search-redirect.txt), [07](evidence/revision/07-anonymous-case-redirect.txt), [05](evidence/revision/05-anonymous-admin-redirect.txt) |
| Client `sample_client_01` | Login 303, intake GET 200 and POST 303, search GET 200, own case GET 200, logout 303 | [10](evidence/revision/10-client-login-303-cookie.txt), [11](evidence/revision/11-client-intake-form.txt), [18](evidence/revision/18-client-intake-no-csrf.txt), [13](evidence/revision/13-client-case-search-ref.txt), [15](evidence/revision/15-client-own-case.txt), [20](evidence/revision/20-client-logout.txt) |
| Client `sample_client_01` | `GET /admin` is denied with **403**; `GET /case/4` returns a different synthetic client's case with **200** | [17](evidence/revision/17-client-admin-denied.txt), [16](evidence/revision/16-client-other-case.txt) |
| Admin `sample_admin` | Login 303; admin dashboard, intake form, case search, case detail and homepage GET 200; logout 303 | [22](evidence/revision/22-admin-login-303-cookie.txt), [23](evidence/revision/23-admin-dashboard-stored-html.txt), [24](evidence/revision/24-admin-intake-form.txt), [25](evidence/revision/25-admin-case-search-ref.txt), [26](evidence/revision/26-admin-case-detail.txt), [27](evidence/revision/27-admin-home.txt), [28](evidence/revision/28-admin-logout.txt) |

## All pages, forms, parameters and responses

| Route | Method | Input(s) and where supplied | Roles / access | Actual observed response | Evidence |
|---|---|---|---|---|---|
| `/` | GET | None | Public; admin | `200` HTML homepage | [01](evidence/revision/01-public-home.txt), [27](evidence/revision/27-admin-home.txt) |
| `/login` | GET | None; form has `username`, `password` | Public | `200` login form | [02](evidence/revision/02-login-form.txt) |
| `/login` | POST | Form-urlencoded `username`, `password` | Public | Valid client/admin `303 Location: /` and `Set-Cookie`; bad credentials `401` | [10](evidence/revision/10-client-login-303-cookie.txt), [22](evidence/revision/22-admin-login-303-cookie.txt), [09](evidence/revision/09-login-failure-1.txt) |
| `/intake` | GET | Form `title`, `category`, `description` | Client/admin; public 303 | Authenticated `200`, unauthenticated `303` | [11](evidence/revision/11-client-intake-form.txt), [24](evidence/revision/24-admin-intake-form.txt), [06](evidence/revision/06-anonymous-intake-redirect.txt) |
| `/intake` | POST | Form-urlencoded `title`, `category`, `description` | Authenticated | `303 Location: /case/10` with synthetic test data | [18](evidence/revision/18-client-intake-no-csrf.txt); original [Burp POST](evidence/05-intake-submit-post.png) |
| `/case-status` | GET | Query string `ref`, e.g. `DEMO-2026-001`; may be empty | Client/admin; public 303 | `200 Results (1)` for sample ref, `200 Unable to complete lookup` for malformed quote; no session `303` | [13](evidence/revision/13-client-case-search-ref.txt), [14](evidence/revision/14-client-case-search-quote.txt), [25](evidence/revision/25-admin-case-search-ref.txt), [08](evidence/revision/08-anonymous-search-redirect.txt) |
| `/case/{id}` | GET | Numeric path segment `id`, e.g. 1, 4 or 10 | Authenticated; public 303 | `200` rendered case, including cross-owner case 4; public 303 | [15](evidence/revision/15-client-own-case.txt), [16](evidence/revision/16-client-other-case.txt), [19](evidence/revision/19-client-intake-result-escaped.txt), [07](evidence/revision/07-anonymous-case-redirect.txt) |
| `/admin` | GET | None | Admin allowed; client forbidden; public redirected | Admin `200`; client `403`; public `303` | [23](evidence/revision/23-admin-dashboard-stored-html.txt), [17](evidence/revision/17-client-admin-denied.txt), [05](evidence/revision/05-anonymous-admin-redirect.txt); original [Burp admin](evidence/04-admin-get.png) |
| `/logout` | POST | No form parameters; `justice_sid` cookie in request | Client/admin | `303 Location: /login`, cookie cleared `Max-Age=0`; old session denied | [20](evidence/revision/20-client-logout.txt), [21](evidence/revision/21-client-cookie-after-logout.txt), [28](evidence/revision/28-admin-logout.txt) |
| `/health` | GET | None | Public | `200` JSON `{"status":"ok","mode":"localhost-demo"}` | [03](evidence/revision/03-health.json.txt) |
| `/static/style.css` | GET | None | Public | `200` CSS | [04](evidence/revision/04-static-css.txt) |

**Inputs inventory:** `username`, `password` (login POST); `title`, `category`, `description` (intake POST); `ref` (case-status GET); `{id}` (case-details path). No documented admin POST action exists in the Task 1 source.

## Cookies, session tokens and response flags

| Item | Observed behavior | Evidence |
|---|---|---|
| `justice_sid` | Login response `Set-Cookie: justice_sid=<REDACTED>; HttpOnly; SameSite=Lax; Path=/`; request thereafter carries `Cookie: justice_sid=<REDACTED>` | [Client login](evidence/revision/10-client-login-303-cookie.txt), [authenticated request](evidence/revision/11-client-intake-form.txt) |
| Logout/invalidated session | `POST /logout` returns `303` with `Set-Cookie` and `Max-Age=0`; old cookie on `GET /intake` returns `303` to login | [Logout](evidence/revision/20-client-logout.txt), [old session rejected](evidence/revision/21-client-cookie-after-logout.txt) |
| `HttpOnly` | Present | [Client login](evidence/revision/10-client-login-303-cookie.txt) |
| `SameSite` | `Lax` | [Client login](evidence/revision/10-client-login-303-cookie.txt) |
| `Secure` | Absent on local HTTP response | [Client login](evidence/revision/10-client-login-303-cookie.txt) |
| `security=low` from older Burp captures | May be a leftover cookie from another lab on localhost; **not defined by this portal**. Never treat it as this portal's auth or authorization mechanism. | Original [Burp capture](evidence/01-home-request-response.png), source review |

Session is held in an in-memory server-side dictionary keyed by `justice_sid` (source-derived detail). The 30 supplemental captures show no additional app-created cookie. All credential values and session secrets are removed from public evidence.

## At least five candidate weak points — with observed behavior

These are reconnaissance observations in the authorized lab. **Do not conflate the observation with a complete exploitability or CVSS determination.**

| ID | Reason / likely weak point | **Directly observed HTTP behavior** | Evidence and limits |
|---|---|---|---|
| **WP-01** | Case-status `ref` is concatenated into a SQLite `LIKE` SQL expression; SQL injection concern. | Normal `GET /case-status?ref=DEMO-2026-001` -> `200 Results (1)` with a generated case. `GET /case-status?ref=%27` -> `200 Unable to complete lookup.` | [Normal](evidence/revision/13-client-case-search-ref.txt) / [single-quote](evidence/revision/14-client-case-search-quote.txt). Error divergence supports unsafe SQL; does not prove arbitrary database extraction. |
| **WP-02** | Case-details lookup uses object ID without enforcing `owner_id` for the session. | Same Client 001 `justice_sid`: `GET /case/1` -> `200` own Sample Client 001 case; `GET /case/4` -> `200` Sample Client 002 case. Client `GET /admin` -> `403` (role-check contrast). | [Own](evidence/revision/15-client-own-case.txt) / [other owner](evidence/revision/16-client-other-case.txt) / [admin denied](evidence/revision/17-client-admin-denied.txt). Demonstrates training-lab object ownership weakness. |
| **WP-03** | Admin displays intake `description` without encoding; potential stored HTML injection / XSS. | `POST /intake` contains harmless `<b>LAB-MARKER-ONLY</b>` in synthetic description and returns `303`; `GET /case/10` contains escaped `&lt;b&gt;`; admin `GET /admin` returns literal `<b>LAB-MARKER-ONLY</b>` in HTML. | [Submit](evidence/revision/18-client-intake-no-csrf.txt), [escaped client view](evidence/revision/19-client-intake-result-escaped.txt), [unescaped admin](evidence/revision/23-admin-dashboard-stored-html.txt). Only inert markup used; no JavaScript executed in Task 2. |
| **WP-04** | No per-request CSRF token in login/intake/logout forms; possible CSRF exposure depending on browser/session conditions. | `GET /intake` shows fields `title`, `category`, `description`, no CSRF hidden input. Authenticated `POST /intake` with those three fields and no CSRF token is accepted -> `303 Location: /case/10`. | [Form](evidence/revision/11-client-intake-form.txt) / [accepted POST](evidence/revision/18-client-intake-no-csrf.txt). `SameSite=Lax` mitigates some cross-site requests; cross-origin exploitation not demonstrated. |
| **WP-05** | No visible login throttling/lockout in training source; online guessing concern. | Three deliberately invalid **low-rate** `POST /login` requests each receive `401` without a 429; subsequent valid `POST /login` succeeds with `303`. | [Fail 1](evidence/revision/09-login-failure-1.txt), [2](evidence/revision/09-login-failure-2.txt), [3](evidence/revision/09-login-failure-3.txt), [success](evidence/revision/10-client-login-303-cookie.txt). Three attempts cannot prove absence of all rate limits; no high-volume testing performed. |
| **WP-06** | Session cookie lacks `Secure`; deployment-dependent transport-hardening issue. | Successful `POST /login` responds `303` with `Set-Cookie: justice_sid=<REDACTED>; HttpOnly; SameSite=Lax; Path=/` and no `Secure`. | [Client](evidence/revision/10-client-login-303-cookie.txt), [Admin](evidence/revision/22-admin-login-303-cookie.txt). Lab is HTTP **localhost** by design; do not claim production exploitation. Recommend HTTPS and `Secure` for a real deployment. |

## Original Burp screenshot references (unaltered content except token redaction)

- [01 — Home](evidence/01-home-request-response.png)
- [02 — Intake GET](evidence/02-intake-form-get.png)
- [03 — Case-status form](evidence/03-case-status-get.png)
- [04 — Admin GET](evidence/04-admin-get.png)
- [05 — Intake POST / 303 redirect](evidence/05-intake-submit-post.png)
- [06 — Case detail GET](evidence/06-case-detail-get.png)

**How to recreate:** See [README.md](README.md) and execute `python3 scripts/capture_task2_evidence.py` from the Task 1 source folder in the Ubuntu VM. The script runs only on `127.0.0.1`, uses a disposable generated SQLite database, captures requests/responses and checks statuses/markers automatically. It makes no requests to real client systems.
