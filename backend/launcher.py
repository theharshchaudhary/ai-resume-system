"""Run by START.bat (Windows) and start.sh (Mac/Linux). Do not run it directly
unless you know what you're doing; those scripts pick the right Python first.

1. Installs the Python packages the first time (and again only if
   requirements.txt changes).
2. Makes sure the web page is built (frontend/dist ships in the download; with
   Node.js installed it can be rebuilt).
3. Starts the app on http://localhost:8000 and opens it in the browser. On the
   very first run the browser lands on the setup page.
"""
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
FRONTEND = ROOT / "frontend"
REQUIREMENTS = BACKEND / "requirements.txt"
INSTALLED_MARK = Path(sys.prefix) / ".resumeai-installed"
HOST = "127.0.0.1"  # this computer only; nobody else on the network can open it
PORT = int(os.environ.get("PORT", "8000"))
URL = f"http://localhost:{PORT}/"  # what the user sees and the browser opens
# Checked on 127.0.0.1 (not "localhost", which on Windows tries IPv6 first and
# waits ~2 s) against an endpoint that answers instantly; /health pings Ollama.
READY_URL = f"http://{HOST}:{PORT}/api/v1/setup/state"


def say(text: str = "") -> None:
    print(text, flush=True)


def stop(text: str) -> None:
    say()
    say("  " + text.replace("\n", "\n  "))
    say()
    sys.exit(1)


def install_packages() -> None:
    wanted = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    if INSTALLED_MARK.exists() and INSTALLED_MARK.read_text().strip() == wanted:
        return
    say("Installing the Python packages. The first time takes 5-15 minutes")
    say("depending on your internet; after that the app starts in seconds.")
    say()
    pip = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"]
    subprocess.call(pip + ["--quiet", "--upgrade", "pip"])
    if subprocess.call(pip + ["-r", str(REQUIREMENTS)]) != 0:
        stop("Installing the packages failed (see the messages above).\n"
             "Check your internet connection and run the start script again;\n"
             "it continues where it stopped.")
    INSTALLED_MARK.write_text(wanted)
    say()


def ensure_frontend() -> None:
    if (FRONTEND / "dist" / "index.html").exists():
        return
    npm = shutil.which("npm")
    if not npm:
        stop("The web page (frontend/dist) is missing and Node.js isn't installed to build it.\n"
             "Download the project again from GitHub (Code > Download ZIP), or install\n"
             "Node.js from https://nodejs.org and run the start script again.")
    say("Building the web page (one time)...")
    for step in (["ci"], ["run", "build"]):
        if subprocess.call([npm, *step], cwd=FRONTEND) != 0:
            stop("Building the web page failed (see the messages above).")


def already_running() -> bool:
    try:
        with urllib.request.urlopen(READY_URL, timeout=5):
            return True
    except Exception:
        return False


def port_busy() -> bool:
    with socket.socket() as s:
        return s.connect_ex((HOST, PORT)) == 0


def open_browser() -> None:
    if not os.environ.get("NO_BROWSER"):  # NO_BROWSER=1 on a server or in tests
        webbrowser.open(URL)


def open_browser_when_ready() -> None:
    for _ in range(240):
        if already_running():
            say(f"\n  ResumeAI is running at {URL}")
            say("  Keep this window open while you use it. Close it to stop the app.\n")
            open_browser()
            return
        time.sleep(0.5)


def main() -> None:
    say("=" * 60)
    say("  ResumeAI - AI resume analysis")
    say("=" * 60)
    say()
    if already_running():
        say(f"It's already running. Opening {URL}")
        open_browser()
        return
    if port_busy():
        stop(f"Another program is using port {PORT}.\n"
             f"Close it, or start on another port, e.g.  set PORT=8010  then START.bat again.")

    install_packages()
    ensure_frontend()

    say("Starting the app...")
    threading.Thread(target=open_browser_when_ready, daemon=True).start()
    os.chdir(BACKEND)
    try:
        code = subprocess.call([sys.executable, "-m", "uvicorn", "app.main:app",
                                "--host", HOST, "--port", str(PORT), "--log-level", "warning"])
    except KeyboardInterrupt:
        code = 0
    if code not in (0, 3221225786):  # 3221225786 = Ctrl+C on Windows
        stop("The app stopped with an error (see the messages above).")


if __name__ == "__main__":
    main()
