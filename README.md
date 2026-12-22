# Justice & Co. — Task 2: Application Mapping and Attack Surface

**Internship training engagement:** localhost-only, authorized simulated Justice & Co. portal. No third-party testing or real-client information.

## Project outputs

- [`application-map.md`](application-map.md) — pages, forms, roles, parameters, cookie/session inventory, six **potential** weak points, captured status codes and evidence coverage.
- [`evidence/`](evidence/) — six authentic Burp screenshots from the intern's localhost VM, with session token values redacted.
- `Task2-Evidence-Redacted-Under3MB.pdf` — printable evidence copy.

**Current status:** Screenshot-supported application mapping is partially complete. `POST /intake` and `GET /case/10` have detailed capture. Login POST is shown in history but not selected with headers, the case-status `ref` query is not captured, and client-vs-admin authorization denial has not been captured. See the action list at the bottom of `application-map.md` before claiming full mentor acceptance.

## Reproduce on Ubuntu VM

```bash
cd ~/justice-co-portal-task1
python3 app.py
```

Use **Burp Suite Community → Proxy → Intercept → Open browser**, and leave **Intercept OFF** for history collection. Visit `http://127.0.0.1:5000`, sign in using the **fictional** sample accounts described in the Task 1 README. Capture client login, intake POST, case-status search with `ref`, case detail, logout, and admin access as both roles. Review the selected requests under **Proxy → HTTP history**. Save screenshot pairs with request and response side-by-side. Never include raw session tokens/passwords in evidence.

## Security boundaries

- Test only `127.0.0.1:5000` in your own Ubuntu lab.
- Use generated synthetic cases and accounts only.
- Do not expose the lab port or upload `data/`, `backups/`, SQLite databases, credentials, raw Burp project/session files, or real client data.
- **This Task 2 document is reconnaissance**; suspected vulnerabilities are candidates for Task 3, not proven exploitation.

## Suggested commits

1. `Add Task 2 application map and route inventory` — README + application-map.
2. `Document six candidate weak points and evidence limitations` — review/update of mapping.
3. `Add redacted localhost Burp request-response screenshots` — evidence folder and PDF.

The Task 1 repository can be retained as the source of the app. Link the Task 2 repository to it; do not duplicate generated databases.
