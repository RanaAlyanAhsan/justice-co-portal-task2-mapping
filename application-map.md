# Justice & Co. — Task 2: Application Map and Attack Surface

**Engagement:** Simulated local penetration-test lab for Justice & Co. Law Associates  
**Captured target:** `http://127.0.0.1:5000` only  
**Test data:** Synthetic clients and cases; no real personal or legal records  
**Stage:** Reconnaissance and potential weak-point identification, **not confirmed exploits**.

## Evidence provenance and limitations

The six screenshots in `evidence/` were extracted from the intern's Burp Suite screenshots. Session token values, including their partially displayed copies in HTTP History, have been redacted. HTTP behavior below is marked **Observed** only where the screenshot actually shows it. Additional routes and weakness explanations were derived from Task 1 `app.py`; these are **Code-derived**, not extra captured traffic.

## Application roles and mapped pages

| Role | Available pages/routes from source | Access restriction |
|---|---|---|
| Public | `GET /`, `GET /login`, `GET /health`, `GET /static/style.css` | Public endpoints |
| Sample client | Public pages; `GET /intake`, `POST /intake`, `GET /case-status`, `GET /case/{id}`, `POST /logout` | Login required for intake, lookup and case details |
| Sample admin | Client routes plus `GET /admin` | Role check required for admin; client should receive 403 (not separately captured) |

Demo identities for testing: `sample_client_01` and `sample_admin` (password **not** included in this evidence repository). This table is sourced from the local portal's application code; the capture set alone does not prove the access denied cases.

## Requests, inputs, responses, and screenshot map

| Endpoint | Method | Input/parameter | Evidence status | Captured / source-derived response | Evidence |
|---|---|---|---|---|---|
| `/` | GET | None | **Observed** | `200 OK`, HTML home page | [01](evidence/01-home-request-response.png) |
| `/login` | GET | None | **Observed in HTTP History only** | `200` | [02](evidence/02-intake-form-get.png), HTTP History row |
| `/login` | POST | Form body `username`, `password` | **History entry only** | History shows `303`; detailed POST request/response not captured | [02](evidence/02-intake-form-get.png), HTTP History row |
| `/intake` | GET | None | **Observed** | `200 OK`, HTML intake form | [02](evidence/02-intake-form-get.png) |
| `/intake` | POST | `title=test`, `category=Civil`, `description=testing` (fake values) | **Observed** | `303 See Other`, `Location: /case/10` | [05](evidence/05-intake-submit-post.png) |
| `/case-status` | GET | Optional query `ref` | **Observed without `ref` query** | `200 OK`, HTML search form; result lookup not captured | [03](evidence/03-case-status-get.png) |
| `/case/{id}` | GET | Integer path parameter, e.g. `10` | **Observed** | `GET /case/10` -> `200 OK`, HTML case detail | [06](evidence/06-case-detail-get.png) |
| `/admin` | GET | None | **Observed** | `200 OK`, HTML admin page. Authenticated role not visible in screenshot. | [04](evidence/04-admin-get.png) |
| `/logout` | POST | None | **Code-derived; not captured** | `303` redirect to `/login`, invalidates session | Need screenshot |
| `/health` | GET | None | **Code-derived; not captured** | `200`, JSON status | Optional screenshot |
| `/static/style.css` | GET | None | **Code-derived; filtered in Burp** | `200`, CSS | Optional screenshot |

### Form and parameter inventory

- **Login:** POST `/login`; `username` and `password` (confirmed by Task 1 source; only method/route/status visible in current HTTP History).
- **Client intake:** POST `/intake`; text `title`, dropdown `category` and free text `description`. The actual tested body was `title=test&category=Civil&description=testing`.
- **Case status:** GET `/case-status?ref=...`; text `ref` parameter (code-derived; provided screenshot contains GET `/case-status` *without* `?ref=`).
- **Case detail:** GET `/case/{id}`; numeric path parameter `id` (observed `10`).
- **Admin:** GET `/admin`; no request body; access expected to be restricted to admin account.
- **Logout:** POST `/logout`; no form fields (code-derived).

### Cookies and session handling

- `justice_sid` appears in the captured **Cookie request header** and HTTP History. Its value is **redacted** in all evidence.
- `security=low` also appears in captured Cookie headers; **this is not set by Justice portal source** and may be leftover from another localhost lab. Do not count it as a Justice portal security control.
- Task 1 source issues `Set-Cookie: justice_sid=<token>; HttpOnly; SameSite=Lax; Path=/` on successful login; the `Secure` attribute is absent because the test server runs over HTTP loopback. These flags are **code-derived and have not been demonstrated by a visible login response-header screenshot**.
- The application stores session-token mappings in server memory (`SESSION_TOKENS`); cookie value is the session reference, not a role assertion.
- All captured requests target `127.0.0.1:5000` (Burp proxy listener port `8080` is separate and is not the web app target).

## Six candidate weak points (for Task 3 verification)

These are **review leads**, with observed routine behavior linked where possible, **not proven vulnerabilities**. Do not present them as successful attacks.

| ID | Candidate weak point | Source-based reason | Observed behavior / evidence | Next validation |
|---|---|---|---|---|
| WP-01 | SQL injection candidate, case search | `ref` is concatenated into a SQLite `LIKE` query | `GET /case-status` returns `200` search form: [03](evidence/03-case-status-get.png). **Search parameter not captured**. | Capture a normal query and a controlled malformed-input comparison. |
| WP-02 | IDOR / object-ownership gap | `/case/{id}` retrieves a case by ID without checking owner ID | `GET /case/10` returns `200`: [06](evidence/06-case-detail-get.png). **Cross-user access not tested**. | Compare access with two fake client logins and distinct owned cases. |
| WP-03 | Stored XSS risk in admin case descriptions | Admin template inserts a user-submitted description without HTML escaping | Intake POST creates synthetic case (`303`): [05](evidence/05-intake-submit-post.png); `/admin` returns `200`: [04](evidence/04-admin-get.png). **No XSS payload tested**. | Verify encoding using harmless, fictional input. |
| WP-04 | Missing per-request CSRF token | Login, intake and logout forms in source lack CSRF token | Intake POST successful: [05](evidence/05-intake-submit-post.png); no CSRF field appears in displayed body. | Examine form and SameSite conditions; confirm impact rather than assume exploitability. |
| WP-05 | Authentication rate-limiting concern | `/login` has no built-in throttling/lockout logic | HTTP History contains `POST /login` `303`: [02](evidence/02-intake-form-get.png). **No failed-attempt series**. | Perform only a handful of approved attempts and inspect response behavior. |
| WP-06 | Session transport hardening in production | `Secure` cookie flag is absent in source; lab uses plain HTTP loopback | `justice_sid` observed on request headers; [01](evidence/01-home-request-response.png). **Set-Cookie flags not captured**. | Capture login response flags. Recommend HTTPS + Secure in production. |

## Evidence still needed for a complete mentor-grade map

1. A **selected `POST /login`** Burp request + response screenshot showing username key (redact its value if desired), `password=[REDACTED]`, `303 Location: /` and the `Set-Cookie` flags with token value hidden.
2. A **selected `GET /case-status?ref=DEMO-2026-001`** request and response screenshot to demonstrate the `ref` parameter and actual search result.
3. **Client-role GET `/admin`** request + response confirming expected `403 Forbidden` (helps document roles and authorization boundary).
4. Optionally, `POST /logout` request/response and `GET /health` response for full route coverage.

These are follow-up captures, not part of the attached document. Do not claim they were supplied. Screenshots in this package are real, edited only to protect session token values.
