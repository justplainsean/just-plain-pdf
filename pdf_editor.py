#!/usr/bin/env python3
"""Just Plain PDF, browser version: a simple PDF editor to rotate, magnify, print, and save over the original.

Usage:
    python3 pdf_editor.py [file.pdf] [--no-browser]

Starts a small local server and opens the editor in your web browser.
Needs no extra Python packages; pdf.js and pdf-lib are bundled in vendor/.
The server quits on its own shortly after the editor's browser tab is closed.
"""
import http.server
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = secrets.token_urlsafe(24)
state = {"path": None}

# The page pings every 20s. Background tabs can be throttled to about one
# timer per minute, so allow a generous gap before deciding the tab is gone.
IDLE_TIMEOUT = 150
BYE_GRACE = 8          # seconds to wait after the tab closes, in case it was a reload
activity = {"last": time.time(), "bye": None}


def choose_file():
    """Show the macOS file picker and return the chosen PDF path, or None."""
    script = ('POSIX path of (choose file with prompt "Choose a PDF to edit" '
              'of type {"com.adobe.pdf"})')
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return result.stdout.strip() or None


def choose_save_path():
    """Show the macOS save dialog and return the chosen path, or None."""
    current = state["path"]
    name, _ = os.path.splitext(os.path.basename(current))
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    script = (f'POSIX path of (choose file name with prompt "Save PDF as" '
              f'default name "{esc(name)} copy.pdf" '
              f'default location (POSIX file "{esc(os.path.dirname(current))}"))')
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    path = result.stdout.strip()
    if not path:
        return None
    if not path.lower().endswith(".pdf"):
        path += ".pdf"
    return path


def write_pdf(target, data):
    # Write to a temp file next to the target, then swap it in, so a
    # failed save never leaves a half-written file behind.
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(target), suffix=".pdf.tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if os.path.exists(target):
            shutil.copymode(target, tmp)
        else:
            # New file: use normal permissions instead of the temp file's owner-only ones.
            umask = os.umask(0)
            os.umask(umask)
            os.chmod(tmp, 0o666 & ~umask)
        os.replace(tmp, target)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def info():
    path = state["path"]
    return {"path": path, "name": os.path.basename(path) if path else None}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        # The page sends this header; other websites can't, so they can't touch your files.
        if self.headers.get("X-Token") == TOKEN:
            activity["last"] = time.time()
            return True
        self.send(403, {"error": "forbidden"})
        return False

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/":
            with open(os.path.join(HERE, "pdf_editor.html"), encoding="utf-8") as f:
                html = f.read().replace("__TOKEN__", TOKEN)
            return self.send(200, html, "text/html; charset=utf-8")
        if route.startswith("/vendor/"):
            name = os.path.basename(route)
            file = os.path.join(HERE, "vendor", name)
            if name.endswith(".js") and os.path.isfile(file):
                with open(file, "rb") as f:
                    return self.send(200, f.read(), "text/javascript")
            return self.send(404, {"error": "not found"})
        if not self.authorized():
            return
        if route == "/api/info":
            return self.send(200, info())
        if route == "/api/file":
            if not state["path"]:
                return self.send(404, {"error": "no file open"})
            with open(state["path"], "rb") as f:
                return self.send(200, f.read(), "application/pdf")
        self.send(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        route = url.path
        if route == "/api/bye":
            # Sent by the page as it closes; a beacon can't set headers, so the token is in the URL.
            if parse_qs(url.query).get("token") == [TOKEN]:
                activity["bye"] = time.time()
            return self.send(204, b"")
        if not self.authorized():
            return
        if route == "/api/ping":
            return self.send(200, {"ok": True})
        if route == "/api/open":
            path = choose_file()
            if path:
                state["path"] = path
            return self.send(200, info())
        if route in ("/api/save", "/api/saveas"):
            if not state["path"]:
                return self.send(400, {"error": "no file open"})
            data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if not data.startswith(b"%PDF"):
                return self.send(400, {"error": "not a PDF"})
            target = state["path"]
            if route == "/api/saveas":
                target = choose_save_path()
                if not target:
                    return self.send(200, {"ok": False, "cancelled": True, **info()})
            try:
                write_pdf(target, data)
            except Exception as e:
                return self.send(500, {"error": str(e)})
            # After Save As, keep working on the new file.
            state["path"] = target
            return self.send(200, {"ok": True, **info()})
        self.send(404, {"error": "not found"})


def watch_for_exit(server):
    """Shut the server down once the editor tab has been closed."""
    while True:
        time.sleep(2)
        now = time.time()
        bye = activity["bye"]
        if bye and now - bye > BYE_GRACE and activity["last"] < bye:
            break
        if now - activity["last"] > IDLE_TIMEOUT:
            break
    server.shutdown()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        path = os.path.abspath(os.path.expanduser(args[0]))
        if not os.path.isfile(path):
            sys.exit(f"File not found: {path}")
        state["path"] = path

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Just Plain PDF running at {url}")
    print("Keep this window open while you work. It closes when you close the editor tab.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    threading.Thread(target=watch_for_exit, args=(server,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    print("\nJust Plain PDF closed.")


if __name__ == "__main__":
    main()
