"""The app's log file, for beta feedback.

Written to a file on this computer only; nothing is sent anywhere. A beta tester
can find it with the β button (it shows the file in Explorer or Finder) and send it.

- Windows: %LOCALAPPDATA%\\Just Plain PDF Beta\\Logs\\Just Plain PDF.log
  (or "Just Plain PDF" for a normal version)
- Mac:     ~/Library/Logs/Just Plain PDF Beta/Just Plain PDF.log

It keeps about 1 MB, plus two older files (.log.1, .log.2). It records what the
app does and any errors, with the names and folders of the PDFs opened and saved,
but never what's in them.
"""
import logging
import logging.handlers
import os
import platform
import sys
import threading

log = logging.getLogger("jpp")
_path = None


def folder(beta):
    name = "Just Plain PDF Beta" if beta else "Just Plain PDF"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
        return os.path.join(base, name, "Logs")
    if sys.platform == "darwin":
        return os.path.expanduser(f"~/Library/Logs/{name}")
    return os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), name)


def setup(version, beta):
    """Starts logging to the file. Never stops the app from starting if it can't."""
    global _path
    try:
        d = folder(beta)
        os.makedirs(d, exist_ok=True)
        _path = os.path.join(d, "Just Plain PDF.log")
        handler = logging.handlers.RotatingFileHandler(_path, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    except OSError:
        _path = None
        handler = logging.NullHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s [%(threadName)s] %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.DEBUG)
    log.propagate = False

    # Crashes anywhere end up in the log too.
    def on_error(kind, value, tb):
        log.critical("Unexpected error", exc_info=(kind, value, tb))
        sys.__excepthook__(kind, value, tb)
    sys.excepthook = on_error
    threading.excepthook = lambda a: log.critical(
        "Unexpected error in a background task", exc_info=(a.exc_type, a.exc_value, a.exc_traceback))

    try:
        from importlib.metadata import version as package_version
        webview_version = package_version("pywebview")
    except Exception:  # the packaged app may not carry package details
        webview_version = "?"
    log.info("=" * 60)
    log.info("Just Plain PDF %s%s starting", version, " beta" if beta else "")
    log.info("System: %s (%s), Python %s, pywebview %s", platform.platform(), platform.machine(),
             platform.python_version(), webview_version)
    log.info("Program: %s%s", sys.executable, " (packaged)" if getattr(sys, "frozen", False) else " (from source)")
    return _path


def path():
    return _path
