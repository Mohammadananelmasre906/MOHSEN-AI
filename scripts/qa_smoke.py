from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.parse import urlencode
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def reserve_ports() -> tuple[int, int]:
    sockets: list[socket.socket] = []
    try:
        for _ in range(2):
            candidate = socket.socket()
            candidate.bind(("127.0.0.1", 0))
            sockets.append(candidate)
        return sockets[0].getsockname()[1], sockets[1].getsockname()[1]
    finally:
        for candidate in sockets:
            candidate.close()


def request(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    form: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
    opener: urllib.request.OpenerDirector | None = None,
) -> tuple[int, str]:
    if payload is not None and form is not None:
        raise ValueError("request accepts either JSON payload or form data, not both")
    if form is not None:
        data = urlencode(form).encode("utf-8")
    else:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
    request_headers = dict(headers or {})
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    elif form is not None:
        request_headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, method=method, headers=request_headers)
    client = opener or urllib.request.build_opener()
    try:
        with client.open(req, timeout=5) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def wait_ready(
    process: subprocess.Popen[bytes],
    url: str,
    log_path: Path,
    timeout: float = 20,
) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log = log_path.read_text(encoding="utf-8", errors="replace")
            raise RuntimeError(f"service exited with code {process.returncode}:\n{log}")
        try:
            status, _ = request(url)
            if status == 200:
                return
        except (OSError, TimeoutError, urllib.error.URLError):
            pass
        time.sleep(0.25)
    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise TimeoutError(f"service did not become ready at {url}:\n{log}")


def expect(status: int, expected: int, body: str, description: str) -> dict[str, Any]:
    if status != expected:
        raise AssertionError(f"{description}: expected HTTP {expected}, got {status}: {body}")
    if not body:
        return {}
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return {}


def main() -> int:
    core_port, admin_port = reserve_ports()
    token = "qa-" + os.urandom(32).hex()
    admin_password = "qa-owner-" + os.urandom(24).hex()
    admin_session_secret = os.urandom(48).hex()
    processes: list[subprocess.Popen[bytes]] = []
    log_handles = []

    with tempfile.TemporaryDirectory(prefix="mohsen-qa-smoke-") as temp_dir:
        temp = Path(temp_dir)
        env = os.environ.copy()
        env["MOHSEN_API_TOKEN"] = token
        env["MOHSEN_DATABASE_PATH"] = str(temp / "mohsen-qa.sqlite3")
        env["MOHSEN_CORE_URL"] = f"http://127.0.0.1:{core_port}"
        env["MOHSEN_ADMIN_PASSWORD"] = admin_password
        env["MOHSEN_ADMIN_SESSION_SECRET"] = admin_session_secret

        try:
            core_log_path = temp / "core.log"
            core_log = core_log_path.open("w", encoding="utf-8")
            log_handles.append(core_log)
            core = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "mohsen_core.main:app",
                    "--app-dir",
                    str(ROOT / "apps" / "mohsen-core"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(core_port),
                    "--log-level",
                    "warning",
                ],
                cwd=ROOT,
                env=env,
                stdout=core_log,
                stderr=subprocess.STDOUT,
            )
            processes.append(core)
            core_url = f"http://127.0.0.1:{core_port}"
            wait_ready(core, f"{core_url}/health", core_log_path)

            admin_log_path = temp / "admin.log"
            admin_log = admin_log_path.open("w", encoding="utf-8")
            log_handles.append(admin_log)
            admin = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "mohsen_admin.main:app",
                    "--app-dir",
                    str(ROOT / "apps" / "mohsen-admin"),
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(admin_port),
                    "--log-level",
                    "warning",
                ],
                cwd=ROOT,
                env=env,
                stdout=admin_log,
                stderr=subprocess.STDOUT,
            )
            processes.append(admin)
            admin_url = f"http://127.0.0.1:{admin_port}"
            wait_ready(admin, f"{admin_url}/health", admin_log_path)

            anonymous_opener = urllib.request.build_opener()
            status, login_page = request(f"{admin_url}/", opener=anonymous_opener)
            if status != 200 or "تسجيل الدخول" not in login_page:
                raise AssertionError("Unauthenticated Admin dashboard did not redirect to login")
            status, body = request(
                f"{admin_url}/api/tasks",
                opener=anonymous_opener,
            )
            expect(status, 401, body, "Admin rejects unauthenticated API requests")

            admin_cookie_jar = CookieJar()
            admin_opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(admin_cookie_jar)
            )
            status, dashboard = request(
                f"{admin_url}/login",
                method="POST",
                form={"password": admin_password},
                headers={"Origin": admin_url},
                opener=admin_opener,
            )
            if status != 200 or "MOHSEN ADMIN" not in dashboard:
                raise AssertionError("Admin owner login did not open the dashboard")
            csrf_match = re.search(
                r'<meta name="csrf-token" content="([^"]+)"',
                dashboard,
            )
            if csrf_match is None:
                raise AssertionError("Admin dashboard did not provide its CSRF token")
            admin_headers = {"X-CSRF-Token": csrf_match.group(1)}

            status, body = request(
                f"{admin_url}/api/tasks",
                method="POST",
                payload={"title": "must be blocked without CSRF", "due_at": None},
                opener=admin_opener,
            )
            expect(status, 403, body, "Admin rejects state changes without a CSRF token")

            status, body = request(f"{core_url}/api/v1/tasks")
            expect(status, 401, body, "Core rejects unauthenticated API requests")

            status, body = request(
                f"{admin_url}/api/tasks",
                method="POST",
                payload={"title": "MOHSEN QA smoke task", "due_at": None},
                headers=admin_headers,
                opener=admin_opener,
            )
            task = expect(status, 201, body, "Admin creates a task through Core")
            if not task.get("id"):
                raise AssertionError("Core did not return the created task ID")

            status, body = request(
                f"{admin_url}/api/tasks",
                headers=admin_headers,
                opener=admin_opener,
            )
            tasks = expect(status, 200, body, "Admin lists tasks through Core")
            if not any(item.get("id") == task["id"] for item in tasks.get("items", [])):
                raise AssertionError("Created task was not returned by the Core API")

            status, body = request(
                f"{admin_url}/api/notes",
                method="POST",
                payload={"title": "QA smoke note", "content": "integration check"},
                headers=admin_headers,
                opener=admin_opener,
            )
            note = expect(status, 201, body, "Admin saves a note through Core")
            if not note.get("id"):
                raise AssertionError("Core did not return the created note ID")

            status, body = request(
                f"{admin_url}/api/notes?q=QA",
                opener=admin_opener,
            )
            notes = expect(status, 200, body, "Admin searches notes through Core")
            if not any(item.get("id") == note["id"] for item in notes.get("items", [])):
                raise AssertionError("Created note was not returned by the Core API")

            status, body = request(
                f"{admin_url}/api/assistant/message",
                method="POST",
                payload={"message": "add task: QA command smoke"},
                headers=admin_headers,
                opener=admin_opener,
            )
            command = expect(status, 200, body, "Admin proxies a supported assistant command")
            if command.get("action") != "task_created":
                raise AssertionError("Supported command did not create a task")

            status, body = request(
                f"{core_url}/api/v1/chat",
                method="POST",
                payload={"message": "Do not invent an answer"},
                headers={"Authorization": f"Bearer {token}"},
            )
            chat = expect(status, 503, body, "Untrained free-form chat remains disabled")
            if chat.get("status") != "model_not_ready":
                raise AssertionError("Chat endpoint did not report model_not_ready")

            print(
                "Real-process smoke test passed: Core/Admin startup, localhost binding, "
                "owner login/session, CSRF rejection, Core auth, task/note API "
                "integration, supported command proxy, and "
                "honest model-not-ready response."
            )
            return 0
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
            for handle in log_handles:
                handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
