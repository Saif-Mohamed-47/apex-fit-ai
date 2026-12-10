#!/usr/bin/env python3
"""One command that turns a fresh clone into a running app.

Run it with `python dev.py` (or `dev.sh` / `dev.ps1`, which only call this).
It creates the backend virtualenv, installs both sets of dependencies, copies
the two env files from their examples, checks the values the app cannot start
without, starts the API and the web app together, waits for both to answer and
opens the browser. Ctrl+C stops both.

Nothing here changes how the app behaves: same commands the README documents,
in the right order, with the failure modes named out loud instead of surfacing
later as a broken page.
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import NoReturn

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
IS_WINDOWS = os.name == "nt"

API_PORT = 8000
WEB_PORT = 3000
API_URL = f"http://127.0.0.1:{API_PORT}"
WEB_URL = f"http://localhost:{WEB_PORT}"

# Values that mean "you copied the example and did not fill it in yet".
PLACEHOLDERS = {
    "https://your-project.supabase.co",
    "sb_publishable_xxxxxxxxxxxxxxxxxxxx",
    "sb_secret_xxxxxxxxxxxxxxxxxxxx",
    "change-me",
    "",
}

BACKEND_REQUIRED = {
    "SUPABASE_URL": "Supabase project -> Connect -> Project URL",
    "SUPABASE_PUBLISHABLE_KEY": "Supabase project -> Settings -> API Keys -> publishable (anon) key",
    "SUPABASE_SECRET_KEY": "Supabase project -> Settings -> API Keys -> secret key (server only)",
    "APP_TIMEZONE": "the day boundary for today's meals and the daily quota; Africa/Cairo for Egypt",
}
FRONTEND_REQUIRED = {
    "NEXT_PUBLIC_SUPABASE_URL": "same value as SUPABASE_URL in backend/.env",
    "NEXT_PUBLIC_SUPABASE_ANON_KEY": "same value as SUPABASE_PUBLISHABLE_KEY in backend/.env",
}

_print_lock = threading.Lock()


def _harden_output() -> None:
    """A console that cannot encode a character must not kill the run."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (ValueError, OSError):
            pass


def _encodable(text: str) -> bool:
    encoding = getattr(sys.stdout, "encoding", None) or "ascii"
    try:
        text.encode(encoding)
    except (LookupError, UnicodeEncodeError):
        return False
    return True


_harden_output()
# Windows consoles and redirected output are often not UTF-8; these two marks
# are the only non-ASCII characters this script prints on purpose.
FAIL_MARK = "✗" if _encodable("✗") else "x"
ARROW = "→" if _encodable("→") else "->"


def say(message: str = "") -> None:
    with _print_lock:
        print(message, flush=True)


def step(message: str) -> None:
    say(f"\n== {message}")


def fail(message: str) -> NoReturn:
    say(f"\n{FAIL_MARK} {message}\n")
    sys.exit(1)


# --- env files --------------------------------------------------------------


def read_env(path: Path) -> dict:
    values = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def write_env_value(path: Path, key: str, value: str) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    replaced = False
    for line in lines:
        if line.strip().startswith(f"{key}=") and not line.strip().startswith("#"):
            out.append(f"{key}={value}")
            replaced = True
        else:
            out.append(line)
    if not replaced:
        out.append(f"{key}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def missing(values: dict, required: dict) -> list:
    return [key for key in required if values.get(key, "") in PLACEHOLDERS]


def ensure_env_files() -> None:
    """Copy each example env file into place when it is missing, and fail on blanks."""
    step("Checking the two .env files")
    pairs = [
        (BACKEND / ".env", BACKEND / ".env.example"),
        (FRONTEND / ".env.local", FRONTEND / ".env.example"),
    ]
    created = []
    for target, example in pairs:
        if not target.exists():
            if not example.exists():
                fail(f"{example.relative_to(ROOT)} is missing from the repo.")
            shutil.copyfile(example, target)
            created.append(target.relative_to(ROOT))
            say(f"  created {target.relative_to(ROOT)} from {example.name}")
        else:
            say(f"  found {target.relative_to(ROOT)}")

    backend_env = read_env(BACKEND / ".env")
    if backend_env.get("JWT_SECRET", "") in PLACEHOLDERS:
        # A local dev secret nobody has to invent: it only signs this machine's tokens.
        generated = secrets.token_hex(32)
        write_env_value(BACKEND / ".env", "JWT_SECRET", generated)
        say("  generated a local JWT_SECRET (it only signs tokens on this machine)")

    frontend_env = read_env(FRONTEND / ".env.local")
    if not frontend_env.get("BACKEND_URL"):
        write_env_value(FRONTEND / ".env.local", "BACKEND_URL", API_URL)
        say(f"  set BACKEND_URL={API_URL} in frontend/.env.local")

    problems = []
    for key in missing(backend_env, BACKEND_REQUIRED):
        problems.append(f"  backend/.env  {key}\n                {BACKEND_REQUIRED[key]}")
    for key in missing(frontend_env, FRONTEND_REQUIRED):
        problems.append(f"  frontend/.env.local  {key}\n                {FRONTEND_REQUIRED[key]}")

    if problems:
        say("")
        say(f"{FAIL_MARK} These values are still empty or still the example text:")
        say("\n".join(problems))
        say("")
        say("Fill them in and run this again. Nothing was started.")
        if created:
            say(f"  (the files were just created: {', '.join(str(c) for c in created)})")
        sys.exit(1)

    say("  every required value is set")
    if any(backend_env.get(key, "").startswith("gemini") for key in ("LLM_PROVIDER", "LLM_PRIMARY")) and backend_env.get("GEMINI_API_KEY", "").strip() in {"", "your_gemini_api_key_here"}:
        say("  optional: set GEMINI_API_KEY in backend/.env (Google AI Studio) to use Gemini chat")
    if not backend_env.get("DATABASE_URL"):
        say(f"  DATABASE_URL is empty: using SQLite at {(BACKEND / 'apexfit.db').relative_to(ROOT)}")


# --- dependencies -----------------------------------------------------------


def venv_python() -> Path:
    return BACKEND / "venv" / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")


def ensure_venv() -> Path:
    step("Backend virtualenv")
    python = venv_python()
    if python.exists():
        say(f"  found {python.relative_to(ROOT)}")
        return python

    say("  creating backend/venv (about 10 seconds)")
    result = subprocess.run([sys.executable, "-m", "venv", str(BACKEND / "venv")])
    if result.returncode != 0 or not python.exists():
        fail("Could not create the virtualenv. Is python3 with venv support installed?")
    return python


def requirements_stamp() -> Path:
    return BACKEND / "venv" / ".apexfit-requirements"


def ensure_backend_deps(python: Path) -> None:
    step("Backend dependencies")
    requirements = BACKEND / "requirements.txt"
    stamp = requirements_stamp()
    if stamp.exists() and stamp.stat().st_mtime >= requirements.stat().st_mtime:
        say("  already installed (requirements.txt has not changed)")
        return

    say("  pip install -r backend/requirements.txt (first run takes a minute or two)")
    result = subprocess.run([str(python), "-m", "pip", "install", "-q", "-r", str(requirements)])
    if result.returncode != 0:
        fail("pip install failed. Scroll up for the package that broke.")
    stamp.write_text("ok\n", encoding="utf-8")


def npm_command() -> str:
    npm = shutil.which("npm.cmd" if IS_WINDOWS else "npm")
    node = shutil.which("node")
    if not npm or not node:
        fail("Install Node.js 22 or newer (with npm), reopen the terminal, and try again.")
    result = subprocess.run([node, "-p", "process.versions.node.split('.')[0]"], capture_output=True, text=True)
    if result.returncode or not result.stdout.strip().isdigit() or int(result.stdout) < 22:
        fail("Node.js 22 or newer is required. Update Node.js, then reopen the terminal.")
    return npm


def ensure_frontend_deps() -> str:
    step("Frontend dependencies")
    npm = npm_command()
    node_modules = FRONTEND / "node_modules"
    package_lock = FRONTEND / "package-lock.json"
    installed = node_modules / ".package-lock.json"
    next_cli = node_modules / ".bin" / ("next.cmd" if IS_WINDOWS else "next")
    fresh = (
        next_cli.is_file()
        and installed.exists()
        and (not package_lock.exists() or installed.stat().st_mtime >= package_lock.stat().st_mtime)
    )
    if fresh:
        say("  already installed (node_modules matches package-lock.json)")
        return npm

    say("  npm install (first run takes a minute or two)")
    result = subprocess.run([npm, "install", "--no-fund", "--no-audit"], cwd=FRONTEND)
    if result.returncode != 0:
        fail("npm install failed. Scroll up for the package that broke.")
    return npm


# --- ports ------------------------------------------------------------------


def port_is_busy(port: int) -> bool:
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.4):
                return True
        except OSError:
            pass
    return False


def ensure_ports_free() -> None:
    step("Ports")
    busy = [port for port in (API_PORT, WEB_PORT) if port_is_busy(port)]
    if not busy:
        say(f"  {API_PORT} and {WEB_PORT} are free")
        return
    for port in busy:
        say(f"  {FAIL_MARK} port {port} is already in use")
    fail(
        "Close whatever is listening on those ports (a previous run of this script, "
        "or another dev server) and start again."
    )


# --- processes --------------------------------------------------------------


class Service:
    def __init__(self, name: str, command: list, cwd: Path) -> None:
        self.name = name
        self.command = command
        self.cwd = cwd
        self.process = None

    def start(self) -> None:
        # Both servers write UTF-8 (the Next.js banner is not ASCII); decode the
        # same way on every platform instead of trusting the Windows locale.
        kwargs = {
            "cwd": str(self.cwd),
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        self.process = subprocess.Popen(self.command, **kwargs)
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self) -> None:
        assert self.process and self.process.stdout
        for line in self.process.stdout:
            say(f"[{self.name}] {line.rstrip()}")

    def stop(self) -> None:
        if not self.process or self.process.poll() is not None:
            return
        if IS_WINDOWS:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(self.process.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        else:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            if not IS_WINDOWS:
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def wait_for(url: str, service: Service, timeout: float, what: str) -> None:
    deadline = time.monotonic() + timeout
    last_error = "no response"
    while time.monotonic() < deadline:
        if service.process and service.process.poll() is not None:
            fail(f"{what} stopped before it was ready. The last lines above say why.")
        try:
            with urllib.request.urlopen(url, timeout=3):
                return
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}"
        except (OSError, urllib.error.URLError):
            last_error = "no response"
        time.sleep(1)
    fail(f"{what} was not ready at {url} within {int(timeout)}s ({last_error}).")


def handle_stop(signum, frame) -> None:
    raise KeyboardInterrupt


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Apex Fit API and web app together.")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    args = parser.parse_args()

    say("Apex Fit - local dev")
    say(f"  repo: {ROOT}")

    if sys.version_info < (3, 10):
        fail(f"Python 3.10 or newer is required, this is {sys.version.split()[0]}.")

    ensure_env_files()
    ensure_ports_free()
    python = ensure_venv()
    ensure_backend_deps(python)
    npm = ensure_frontend_deps()

    step("Starting")
    api = Service("api", [str(python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(API_PORT)], BACKEND)
    web = Service("web", [npm, "run", "dev", "--", "--port", str(WEB_PORT)], FRONTEND)
    services = [api, web]
    signal.signal(signal.SIGINT, handle_stop)
    if not IS_WINDOWS:
        signal.signal(signal.SIGTERM, handle_stop)
    try:
        api.start()
        web.start()
        wait_for(f"{API_URL}/docs", api, 90, "The API")
        say("  API is up")
        wait_for(WEB_URL, web, 240, "The web app (first compile of the dev server is slow)")
        say("  web app is up")
        say("")
        say(f"  {ARROW} {WEB_URL}")
        say("  Ctrl+C stops both.")
        if not args.no_browser:
            if not webbrowser.open(WEB_URL):
                say(f"  No browser opened. Open {WEB_URL} yourself.")
        while True:
            time.sleep(0.5)
            for service in services:
                if service.process and service.process.poll() is not None:
                    fail(f"{service.name} exited (code {service.process.returncode}). The lines above say why.")
    except KeyboardInterrupt:
        say("\nStopping...")
        return 0
    finally:
        for service in reversed(services):
            service.stop()
        say("Both stopped.")


if __name__ == "__main__":
    sys.exit(main())
