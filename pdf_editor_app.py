#!/usr/bin/env python3
"""Just Plain PDF in its own window, no web browser. The Windows .exe and the Mac app are built from this.

Usage:
    python pdf_editor_app.py [file.pdf]

Needs: pip install -r requirements.txt
Uses the same screen (pdf_editor.html) as the browser version, shown in a native window.
"""
import base64
import os
import subprocess
import sys
import threading
import webbrowser

import webview

import applog
import updater
import word_export
from applog import log

from pdf_editor import suggested_name, write_pdf
from version import __version__

# When packaged into an .exe, the bundled files are unpacked to a temp folder.
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
PDF_TYPES = ("PDF files (*.pdf)",)
BETA = any(c.isalpha() for c in __version__)  # e.g. 0.15a.0
APP_TITLE = f"Just Plain PDF {__version__}" + (" beta" if BETA else "")


class Api:
    """Called from the page as window.pywebview.api.<method>.

    Attributes start with an underscore so pywebview doesn't expose them to the page.
    """

    def __init__(self, path):
        self._path = path
        self._dirty = False
        self._has_text = False  # added text boxes that haven't been saved
        self._loaded = False
        self._window = None
        self._export = None  # the Word export running in this window, if any

    def info(self):
        path = self._path
        return {"path": path, "name": os.path.basename(path) if path else None, "platform": sys.platform,
                "beta": BETA}

    def read_file(self):
        with open(self._path, "rb") as f:
            data = f.read()
        log.info("Opened %s (%d KB)", self._path, len(data) // 1024)
        self._window.set_title(f"{os.path.basename(self._path)} — {APP_TITLE}")
        return base64.b64encode(data).decode()

    def open_file(self):
        result = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=PDF_TYPES)
        if result:
            self._path = result[0]
        log.info("Open…: %s", result[0] if result else "cancelled")
        return self.info()

    def save(self, b64, as_new=False, edited=False):
        data = base64.b64decode(b64)
        if not data.startswith(b"%PDF"):
            log.error("Save refused: the page sent something that isn't a PDF")
            return {"error": "not a PDF"}
        target = self._path
        if as_new:
            name = suggested_name(target, edited)
            result = self._window.create_file_dialog(
                webview.FileDialog.SAVE, directory=os.path.dirname(target),
                save_filename=name, file_types=PDF_TYPES)
            if not result:
                log.info("Save As: cancelled")
                return {"ok": False, "cancelled": True, **self.info()}
            target = result if isinstance(result, str) else result[0]
            if not target.lower().endswith(".pdf"):
                target += ".pdf"
        try:
            write_pdf(target, data)
        except Exception as e:
            log.error("%s failed for %s: %s", "Save As" if as_new else "Save", target, e)
            return {"error": str(e)}
        log.info("%s: wrote %s (%d KB, added text: %s)", "Save As" if as_new else "Save",
                 target, len(data) // 1024, bool(edited))
        # After Save As, keep working on the new file.
        self._path = target
        return {"ok": True, **self.info()}

    def set_dirty(self, dirty, has_text=False):
        self._dirty = bool(dirty)
        self._has_text = bool(has_text)

    def close_window(self):
        """Closes this window without asking again (the page has already asked)."""
        log.info("Closing %s after the unsaved-text question", self._path)
        self._dirty = self._has_text = False
        self._window.destroy()

    # --- Export to Word (Windows only, beta) ---------------------------------

    def word_available(self):
        return word_export.available()

    def word_export_start(self, b64=None):
        """Asks where to save the .docx, then starts converting in the background.

        b64 is the open PDF with unsaved added text drawn in; without it, the file
        on disk is converted. Returns {"cancelled"}, {"error": "folder", "folder"},
        {"error": message} or {"started", "name"}; then poll word_export_status().
        """
        if self._export and self._export.state == "running":
            return {"error": "An export is already running in this window."}
        stem = os.path.splitext(os.path.basename(self._path))[0]
        result = self._window.create_file_dialog(
            webview.FileDialog.SAVE, directory=os.path.dirname(self._path),
            save_filename=stem + ".docx", file_types=("Word documents (*.docx)",))
        if not result:
            log.info("To Word: Save dialog cancelled")
            return {"cancelled": True}
        target = result if isinstance(result, str) else result[0]
        if not target.lower().endswith(".docx"):
            target += ".docx"
        folder = os.path.dirname(target)
        if not updater._can_write(folder):
            log.warning("To Word: can't write in %s", folder)
            return {"error": "folder", "folder": folder}
        temp = word_export.temp_pdf(base64.b64decode(b64)) if b64 else None
        self._export = word_export.WordExport(temp or self._path, target, temp).start()
        return {"started": True, "name": os.path.basename(target)}

    def word_export_status(self):
        return self._export.status() if self._export else {"state": "none"}

    def word_export_cancel(self):
        log.info("To Word: Cancel clicked")
        if self._export:
            self._export.cancel()

    def open_path(self, path):
        """Opens a file in its usual app (a .docx in Word)."""
        log.info("Open in Word: %s", path)
        os.startfile(path)

    def show_in_folder(self, path):
        reveal(path)

    # --- Log (beta) ---------------------------------------------------------

    def log(self, level, message):
        """Lets the page write to the log: its errors and what it's doing."""
        log.log({"error": 40, "warning": 30, "info": 20}.get(level, 10), "[page] %s", str(message)[:4000])

    def show_log(self):
        """Shows the log file in Explorer / Finder, so it can be sent."""
        path = applog.path()
        log.info("β: showing the log file")
        if path and os.path.exists(path):
            reveal(path)
            return {"ok": True, "path": path}
        return {"error": "There's no log file yet."}

    # --- Updates -----------------------------------------------------------

    def check_update(self, manual=False):
        """Asks GitHub whether there's a newer version.

        The automatic check at startup is done once per run and shared by all
        windows, and stays quiet after "Later". Clicking "Check for updates"
        (manual=True) always asks GitHub again.
        """
        with update_lock:
            if manual or update_state["result"] is None:
                try:
                    update_state["result"] = updater.check(__version__)
                    r = update_state["result"]
                    log.info("Update check%s: newest is %s, %s (can install: %s)", " (button)" if manual else "",
                             r["version"], "newer" if r["available"] else "not newer", r["can_install"])
                except Exception as e:
                    log.warning("Update check failed: %s", e)
                    return {"error": f"Couldn't check for updates ({e})."}
            result = dict(update_state["result"], current=__version__)
            if not manual and update_state["dismissed"]:
                result["available"] = False
            return result

    def dismiss_update(self):
        update_state["dismissed"] = True

    def install_update(self):
        info = update_state["result"]
        if not (info and info.get("available")):
            return {"error": "There's no update to install."}
        if any(a._dirty for a in apis):
            return {"error": "Save or undo your changes first, then click Update again."}
        log.info("Installing update %s from %s", info.get("version"), info.get("download_url"))
        try:
            updater.install(info, reopen=[a._path for a in apis])
        except PermissionError:
            log.exception("Update failed: no permission")
            return {"error": "Couldn't install the update: the app's folder can't be changed without "
                             "administrator permission. Click Download to get it from the release page."}
        except Exception as e:
            log.exception("Update failed")
            return {"error": f"Couldn't install the update ({e})."}
        # Quit so the new version can take over. Give the page a moment to get this reply first.
        threading.Timer(0.5, quit_app).start()
        return {"ok": True}

    def open_update_page(self):
        info = update_state["result"] or {}
        webbrowser.open(info.get("page") or updater.RELEASES_PAGE)


def reveal(path):
    """Opens the file's folder with the file selected."""
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path])
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path)])


update_state = {"result": None, "dismissed": False}
update_lock = threading.Lock()


def quit_app():
    for api in list(apis):
        api._dirty = False
        api._window.destroy()


apis = []  # one per open window


def open_window(path=None):
    log.info("New window for %s", path or "no PDF")
    api = Api(path)
    window = webview.create_window(
        APP_TITLE, os.path.join(HERE, "pdf_editor.html"), js_api=api,
        width=1100, height=850, min_size=(640, 420))
    api._window = window
    apis.append(api)
    window.events.loaded += lambda: setattr(api, "_loaded", True)
    window.events.closing += lambda: on_closing(api)
    window.events.closed += lambda: window_closed(api)
    return api


def window_closed(api):
    log.info("Window closed (%s)", api._path or "no PDF")
    if api._export:
        api._export.cancel()  # don't leave a hidden Word running
    apis.remove(api)


def on_closing(api):
    """Ask before closing a window with unsaved changes. Returning False keeps it open."""
    if not api._dirty:
        return True
    log.info("Closing a window with unsaved changes (added text: %s): asking first", api._has_text)

    if api._has_text:
        # Added text gets the page's own Save… / Don't save / Cancel prompt,
        # which calls close_window() once it's settled. Ask from another
        # thread: waiting on the page from here would deadlock.
        threading.Thread(target=lambda: api._window.evaluate_js("window.askBeforeClose && askBeforeClose()"),
                         daemon=True).start()
        return False

    # This runs on the window's UI thread, and a dialog shown from here would
    # deadlock, so cancel the close and ask from another thread instead.
    def ask():
        if api._window.create_confirmation_dialog(
                "Unsaved changes", "Close without saving your changes?"):
            api._dirty = False
            api._window.destroy()

    threading.Thread(target=ask, daemon=True).start()
    return False


def open_paths(paths):
    """Open PDFs handed over by the system: reuse an empty window, otherwise open a new one."""
    for path in paths:
        if any(a._path == path for a in apis):
            continue
        blank = next((a for a in apis if a._path is None and not a._dirty), None)
        if blank:
            blank._path = path
            # If the page hasn't started yet, it picks up the new path by itself.
            if blank._loaded:
                blank._window.evaluate_js("window.reloadFile && reloadFile()")
        else:
            open_window(path)


def install_mac_open_handler():
    """On a Mac, Finder sends opened files to the running app instead of the command line."""
    from webview.platforms.cocoa import BrowserView

    class PDFEditorAppDelegate(BrowserView.AppDelegate):
        def application_openFiles_(self, app, filenames):
            paths = [str(f) for f in filenames]
            # Opening windows waits on the UI thread, so don't do it from here.
            threading.Thread(target=open_paths, args=(paths,), daemon=True).start()
            app.replyToOpenOrPrint_(0)  # NSApplicationDelegateReplySuccess

        def applicationShouldTerminate_(self, app):
            # pywebview stops at the first window that keeps itself open, so the
            # others never get to ask about their unsaved changes. Ask every window.
            keep_open = [not BrowserView.should_close(i.pywebview_window)
                         for i in list(BrowserView.instances.values())]
            return not any(keep_open)  # True lets the app quit

    BrowserView.AppDelegate = PDFEditorAppDelegate


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    path = os.path.abspath(args[0]) if args and os.path.isfile(args[0]) else None

    applog.setup(__version__, BETA)
    log.info("Started with %s", sys.argv[1:] or "no arguments")
    updater.remove_leftovers()
    updater.note_installed_version(__version__)
    if sys.platform == "darwin":
        install_mac_open_handler()
    open_window(path)
    # The built-in HTTP server lets the page load its bundled scripts and PDF worker.
    webview.start(http_server=True)
    log.info("Quit")


if __name__ == "__main__":
    main()
