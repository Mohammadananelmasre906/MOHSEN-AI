"""Local owner-session primitives for the MOHSEN Admin web interface.

Sessions are short-lived, signed, HttpOnly cookies. No default password or
signing key is supplied: the interface fails closed until both are configured.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from urllib.parse import urlsplit

from fastapi import Request

from .config import settings

SESSION_COOKIE_NAME = "mohsen_admin_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
_LOGIN_WINDOW_SECONDS = 10 * 60
_MAX_LOGIN_FAILURES = 5
_login_lock = threading.Lock()
_login_failures: dict[str, tuple[float, int]] = {}


def auth_is_configured() -> bool:
    """Require a unique owner password and a separate high-entropy signing key."""
    password = settings.admin_password.get_secret_value()
    signing_key = settings.admin_session_secret.get_secret_value()
    return len(password) >= 16 and len(signing_key) >= 32


def verify_password(candidate: str) -> bool:
    expected = settings.admin_password.get_secret_value()
    return auth_is_configured() and secrets.compare_digest(
        candidate.encode("utf-8"), expected.encode("utf-8")
    )


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def create_session(now: int | None = None) -> tuple[str, str]:
    """Return a signed session cookie value and the session's CSRF token."""
    if not auth_is_configured():
        raise RuntimeError("Admin session authentication is not configured")
    csrf_token = secrets.token_urlsafe(32)
    payload = {
        "expires_at": (int(time.time()) if now is None else now) + SESSION_TTL_SECONDS,
        "csrf": csrf_token,
    }
    encoded = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    key = settings.admin_session_secret.get_secret_value().encode("utf-8")
    signature = hmac.new(key, encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64encode(signature)}", csrf_token


def verify_session(cookie_value: str | None, now: int | None = None) -> dict[str, str] | None:
    """Validate the signature and expiry without trusting cookie-supplied fields."""
    if not cookie_value or not auth_is_configured():
        return None
    try:
        encoded, supplied_signature = cookie_value.split(".", 1)
        key = settings.admin_session_secret.get_secret_value().encode("utf-8")
        expected_signature = hmac.new(key, encoded.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64decode(supplied_signature), expected_signature):
            return None
        payload = json.loads(_b64decode(encoded))
        if not isinstance(payload, dict):
            return None
        expires_at = payload.get("expires_at")
        csrf_token = payload.get("csrf")
        current_time = int(time.time()) if now is None else now
        if (
            not isinstance(expires_at, int)
            or expires_at <= current_time
            or not isinstance(csrf_token, str)
            or len(csrf_token) < 32
        ):
            return None
        return {"csrf": csrf_token}
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def request_origin_is_same(request: Request) -> bool:
    """Reject cross-origin login attempts when a browser Origin header is present."""
    origin = request.headers.get("origin")
    if not origin:
        return True
    try:
        parsed = urlsplit(origin)
    except ValueError:
        return False
    host = request.headers.get("host", "")
    return parsed.scheme == "http" and parsed.netloc.lower() == host.lower()


def login_is_rate_limited(client_key: str, now: float | None = None) -> bool:
    current = time.monotonic() if now is None else now
    with _login_lock:
        started, failures = _login_failures.get(client_key, (current, 0))
        if current - started >= _LOGIN_WINDOW_SECONDS:
            _login_failures.pop(client_key, None)
            return False
        return failures >= _MAX_LOGIN_FAILURES


def record_login_failure(client_key: str, now: float | None = None) -> None:
    current = time.monotonic() if now is None else now
    with _login_lock:
        started, failures = _login_failures.get(client_key, (current, 0))
        if current - started >= _LOGIN_WINDOW_SECONDS:
            started, failures = current, 0
        _login_failures[client_key] = (started, failures + 1)


def clear_login_failures(client_key: str) -> None:
    with _login_lock:
        _login_failures.pop(client_key, None)


def reset_login_rate_limits_for_tests() -> None:
    """Test helper; never called by the application request path."""
    with _login_lock:
        _login_failures.clear()
