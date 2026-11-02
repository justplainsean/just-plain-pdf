#!/usr/bin/env python3
"""PDF Editor in its own window, no web browser. This is what the Windows .exe is built from.

Usage:
    python pdf_editor_app.py [file.pdf]

Needs: pip install -r requirements.txt
Uses the same screen (pdf_editor.html) as the browser version, shown in a native window.
"""
import base64
import os
import sys

import webview

from pdf_editor import write_pdf

# When packaged into an .exe, the bundled files are unpacked to a temp folder.
HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
PDF_TYPES = ("PDF files (*.pdf)",)


class Api:
    """Called from the page as window.pywebview.api.<method>.

    Attributes start with an underscore so pywebview doesn't expose them to the page.
    """

    def __init__(self, path):
        self._path = path
        self._dirty = False
        self._window = None

    def info(self):
        path = self._path
        return {"path": path, "name": os.path.basename(path) if path else None}

    def read_file(self):
        with open(self._path, "rb") as f:
            data = f.read()
        self._window.set_title(f"{os.path.basename(self._path)} — PDF Editor")
        return base64.b64encode(data).decode()

    def open_file(self):
        result = self._window.create_file_dialog(webview.FileDialog.OPEN, file_types=PDF_TYPES)
        if result:
            self._path = result[0]
        return self.info()

    def save(self, b64, as_new=False):
        data = base64.b64decode(b64)
        if not data.startswith(b"%PDF"):
            return {"error": "not a PDF"}
        target = self._path
        if as_new:
            name = os.path.splitext(os.path.basename(target))[0] + " copy.pdf"
            result = self._window.create_file_dialog(
                webview.FileDialog.SAVE, directory=os.path.dirname(target),
                save_filename=name, file_types=PDF_TYPES)
            if not result:
                return {"ok": False, "cancelled": True, **self.info()}
            target = result if isinstance(result, str) else result[0]
            if not target.lower().endswith(".pdf"):
                target += ".pdf"
        try:
            write_pdf(target, data)
        except Exception as e:
            return {"error": str(e)}
        # After Save As, keep working on the new file.
        self._path = target
        return {"ok": True, **self.info()}

    def set_dirty(self, dirty):
        self._dirty = bool(dirty)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    path = os.path.abspath(args[0]) if args and os.path.isfile(args[0]) else None

    api = Api(path)
    window = webview.create_window(
        "PDF Editor", os.path.join(HERE, "pdf_editor.html"), js_api=api,
        width=1100, height=850, min_size=(640, 420))
    api._window = window

    def on_closing():
        if api._dirty:
            # Returning False keeps the window open.
            return window.create_confirmation_dialog(
                "Unsaved changes", "Close without saving your changes?")
        return True

    window.events.closing += on_closing
    # The built-in HTTP server lets the page load its bundled scripts and PDF worker.
    webview.start(http_server=True)


if __name__ == "__main__":
    main()
