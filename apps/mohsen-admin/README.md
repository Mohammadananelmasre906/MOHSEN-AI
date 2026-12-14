# MOHSEN ADMIN

A separate local owner-control application. It talks to the one original MOHSEN CORE through its authenticated API; it is not an alternative AI runtime.

The dashboard supports local task creation/completion/deletion, note creation/search, assistant command submission, and Core status viewing.

## Owner login

Before starting Admin, configure these values in the private `.env` file:

- `MOHSEN_ADMIN_PASSWORD`: a unique owner password of at least 16 characters. Do not reuse the Core API token.
- `MOHSEN_ADMIN_SESSION_SECRET`: a random signing secret of at least 32 characters. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

There are no default credentials. Admin fails closed when either value is missing or too short. Successful login creates an eight-hour signed HttpOnly/SameSite=Strict cookie. State-changing requests require a per-session CSRF token, and repeated failed logins are rate-limited. Logging out deletes the session cookie; rotating the session secret invalidates every existing session.

Run Admin bound to `127.0.0.1` only:

    uvicorn mohsen_admin.main:app --app-dir apps/mohsen-admin --host 127.0.0.1 --port 8766

This is a single-owner local interface. It is not hardened for LAN/public exposure or multi-user access.
