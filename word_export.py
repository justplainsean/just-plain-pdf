"""Export to Word (Windows only, beta): converts a PDF to .docx with the user's own Microsoft Word.

Word does the conversion; this only drives it, through word_export.ps1 run as a
separate, hidden PowerShell process, so the app stays responsive. Nothing leaves
the computer.

One WordExport runs per window:
- Word writes to a temporary "...converting....docx" next to the chosen file, which
  replaces the chosen file only once Word has finished. A failed or cancelled export
  leaves no half-written file, and an existing file of that name is untouched.
- Cancel, a 5-minute timeout or a failure ends the hidden Word that was started for it.
- A temporary PDF (the open PDF with unsaved added text drawn in) is always deleted.
"""
import os
import subprocess
import time
import sys
import tempfile
import threading
import uuid

from applog import log

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(HERE, "word_export.ps1")
TIMEOUT = 300  # seconds
WINDOWS = sys.platform == "win32"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if WINDOWS else 0


def available():
    """True if Microsoft Word is installed: its COM class Word.Application is registered."""
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"Word.Application\CLSID") as key:
            clsid = winreg.QueryValue(key, None)
        log.info("To Word: Microsoft Word found (Word.Application %s)", clsid)
        return True
    except OSError:
        log.warning("To Word: Microsoft Word isn't installed (no Word.Application)")
        return False


def command(src, out):
    """The command line that converts src (a PDF) to out (a .docx)."""
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
            "-File", SCRIPT, "-In", src, "-Out", out]


# Word asks "Word will now convert your PDF to an editable Word document..." before
# opening a PDF, even when hidden, and would wait forever for an answer. This setting
# turns that notice off; it's set only while converting and put back afterwards.
NOTICE_VALUE = "DisableConvertPdfWarning"
WORD_VERSIONS = ("16.0", "15.0")  # Word 2016 and later (including Microsoft 365), Word 2013


def suppress_pdf_notice():
    """Turns the notice off. Returns what to pass to restore_pdf_notice()."""
    if not WINDOWS:
        return []
    import winreg
    saved = []
    for version in WORD_VERSIONS:
        try:
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Office\{version}\Word").Close()
        except OSError:
            continue  # this version of Word isn't installed
        path = rf"Software\Microsoft\Office\{version}\Word\Options"
        try:
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0,
                                    winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
                try:
                    old = winreg.QueryValueEx(key, NOTICE_VALUE)
                except OSError:
                    old = None
                winreg.SetValueEx(key, NOTICE_VALUE, 0, winreg.REG_DWORD, 1)
                saved.append((path, old))
                log.info("To Word: PDF notice turned off for Word %s (was %s)", version, old[0] if old else "not set")
        except OSError as e:
            log.warning("To Word: couldn't turn off the PDF notice for Word %s: %s", version, e)
    if not saved:
        log.warning("To Word: no Word 2013 or later settings found, so Word's PDF notice may appear")
    return saved


def restore_pdf_notice(saved):
    if not saved:
        return
    import winreg
    for path, old in saved:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE) as key:
                if old is None:
                    winreg.DeleteValue(key, NOTICE_VALUE)
                else:
                    winreg.SetValueEx(key, NOTICE_VALUE, 0, old[1], old[0])
        except OSError as e:
            log.warning("To Word: couldn't put back the PDF notice setting in %s: %s", path, e)


def end_process(pid):
    """Ends a process (and anything it started) by id. Quiet if it's already gone."""
    if not pid:
        return
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, creationflags=NO_WINDOW)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def end_word(pid):
    """Ends the hidden Word by process id, but only if that id is still a Word process."""
    if not pid:
        return
    if WINDOWS:
        r = subprocess.run(["taskkill", "/F", "/PID", str(pid), "/FI", "IMAGENAME eq WINWORD.EXE"],
                           capture_output=True, text=True, errors="replace", creationflags=NO_WINDOW)
        log.debug("To Word: taskkill Word %s -> %s %s", pid, r.returncode, (r.stdout + r.stderr).strip())
    else:
        end_process(pid)


def remove(path):
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


class WordExport:
    """One conversion, run on a background thread. Poll status(); cancel() stops it."""

    def __init__(self, src, target, temp_pdf=None):
        self.src = src                # the PDF Word opens
        self.target = target          # the .docx the user chose
        self.temp_pdf = temp_pdf      # deleted afterwards, if given
        folder, name = os.path.split(target)
        self.partial = os.path.join(folder, f"~{os.path.splitext(name)[0]} converting {uuid.uuid4().hex[:6]}.docx")
        self.state = "running"        # running, done, error or cancelled
        self.message = self.details = ""
        self.word_pid = None
        self.proc = None
        self._cancelled = threading.Event()
        self._lock = threading.Lock()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        log.info("To Word: converting %s -> %s%s", self.src, self.target,
                 " (a temporary copy with the unsaved text)" if self.temp_pdf else "")
        self.thread.start()
        return self

    def status(self):
        return {"state": self.state, "message": self.message, "details": self.details,
                "path": self.target, "name": os.path.basename(self.target)}

    def cancel(self):
        if self.state == "running":
            log.info("To Word: cancelling")
        self._cancelled.set()
        self._stop()

    def _stop(self):
        with self._lock:
            if self.proc and self.proc.poll() is None:
                end_process(self.proc.pid)
            end_word(self.word_pid)

    def _read_output(self, out_lines):
        for line in self.proc.stdout:
            line = line.strip()
            out_lines.append(line)
            log.info("To Word: Word says: %s", line)
            if line.startswith("PID "):
                try:
                    self.word_pid = int(line[4:]) or None
                except ValueError:
                    pass
                if not self.word_pid:
                    log.warning("To Word: couldn't tell which process is the hidden Word")
                if self._cancelled.is_set():
                    self._stop()  # cancelled before Word's process was known

    def _run(self):
        saved = suppress_pdf_notice()
        out_lines, err = [], []
        started = time.monotonic()
        try:
            with self._lock:
                if self._cancelled.is_set():
                    raise _Cancelled
                self.proc = subprocess.Popen(
                    command(self.src, self.partial), stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
            reader = threading.Thread(target=self._read_output, args=(out_lines,), daemon=True)
            err_reader = threading.Thread(target=lambda: err.append(self.proc.stderr.read()), daemon=True)
            reader.start()
            err_reader.start()
            try:
                code = self.proc.wait(timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                log.error("To Word: no answer after %d s, stopping Word", TIMEOUT)
                self._stop()
                self.proc.wait()
                self._fail("Word took longer than 5 minutes, so the conversion was stopped.",
                           "Timed out after 5 minutes.")
                return
            reader.join(5)
            err_reader.join(5)
            log.info("To Word: PowerShell finished with exit code %s after %.1f s", code, time.monotonic() - started)
            if "".join(err).strip():
                log.warning("To Word: error output: %s", "".join(err).strip())
            if self._cancelled.is_set():
                raise _Cancelled
            if code == 0 and os.path.exists(self.partial):
                os.replace(self.partial, self.target)
                self.state = "done"
                log.info("To Word: saved %s (%d KB)", self.target, os.path.getsize(self.target) // 1024)
            else:
                detail = "".join(err).strip() or "\n".join(out_lines) or f"Exit code {code}."
                self._fail("Word couldn't convert this PDF.", detail)
        except _Cancelled:
            self.state = "cancelled"
        except Exception as e:  # e.g. PowerShell missing, or the file couldn't be moved into place
            log.exception("To Word: failed")
            self._fail("Word couldn't convert this PDF.", f"{type(e).__name__}: {e}")
        finally:
            self._stop()  # make sure no hidden Word is left running
            restore_pdf_notice(saved)
            remove(self.partial)
            remove(self.temp_pdf)
            if self._cancelled.is_set() and self.state != "done":
                self.state = "cancelled"
            log.info("To Word: %s after %.1f s%s", self.state, time.monotonic() - started,
                     f" ({self.message})" if self.state == "error" else "")

    def _fail(self, message, details):
        self.message, self.details = message, details
        self.state = "error"


class _Cancelled(Exception):
    pass


def temp_pdf(data):
    """Writes PDF bytes to a new file in the system's temp folder and returns its path."""
    fd, path = tempfile.mkstemp(prefix="Just Plain PDF export ", suffix=".pdf")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path
