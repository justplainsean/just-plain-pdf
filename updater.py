"""Checks GitHub for a newer release of Just Plain PDF and installs it.

The app asks GitHub for the latest published release (the repo must be public
for this to work without signing in). If its version is newer than
version.py, the app offers to update:

- Windows: the new .exe is downloaded next to the running one, the running
  .exe is renamed out of the way (Windows allows renaming a running program),
  the new one takes its place and is started.
- Mac: the new app (Apple Silicon or Intel, whichever suits this Mac) is downloaded and unzipped, and a small script waits for
  this app to quit, swaps the new app into place and reopens it.

When the app can't replace itself (running from source, a release without a
file for this computer, or a folder it can't write to), it offers the download page instead.
"""
import json
import os
import platform
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO = "justplainsean/just-plain-pdf"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
# Betas also look at pre-releases (newer betas). "latest" never includes them.
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
# Where the Windows installer (installer/just_plain_pdf.iss, same AppId) records the install.
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{671B3E5D-8927-45F3-8760-66625DD53BE7}_is1"
# The beta installer (installer/just_plain_pdf_beta.iss) has its own AppId.
BETA_UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{32FD64ED-500E-4800-82FB-F8F8F3D279AB}_is1"
FROZEN = getattr(sys, "frozen", False)  # True in the built .exe / .app


def is_beta(version):
    """A beta's version has a letter in it, like 0.15a.1."""
    return any(ch.isalpha() for ch in str(version).lstrip("vV"))


def parse_version(text):
    """A version as a tuple that sorts correctly, betas included.

    '0.14.1' -> (0, 14, 1, 0). A beta 'X.Ya.N' (the N-th beta of X.Y) -> (X, Y, -1, N),
    which comes after every X.(Y-1).z and before X.Y.0: '0.15a.1' -> (0, 15, -1, 1).
    Anything unreadable counts as (0,).
    """
    try:
        parts = text.strip().lstrip("vV").split(".")
        digits = lambda p: int("".join(ch for ch in p if ch.isdigit()) or "x")
        for k, part in enumerate(parts):
            if any(ch.isalpha() for ch in part):  # the beta marker
                before = [int(p) for p in parts[:k]] + [digits(part)]
                after = [int(p) for p in parts[k + 1:]] or [0]
                return tuple(before) + (-1,) + tuple(after)
        numbers = [int(p) for p in parts] + [0] * (3 - len(parts))
        return tuple(numbers) + (0,)
    except (ValueError, AttributeError):
        return (0,)


def _ssl_context():
    # The packaged Mac app can't always find the system's certificates, so use
    # certifi's bundle when it's there.
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _open(url, timeout):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Just-Plain-PDF-updater",
    })
    return urllib.request.urlopen(req, timeout=timeout, context=_ssl_context())


def _apple_silicon():
    """True on an Apple Silicon Mac, even when this copy is the Intel build running under Rosetta."""
    if platform.machine() == "arm64":
        return True
    try:
        out = subprocess.run(["sysctl", "-n", "sysctl.proc_translated"],
                             capture_output=True, text=True, timeout=5).stdout
        return out.strip() == "1"
    except (OSError, subprocess.SubprocessError):
        return False


def _asset_suffixes():
    """Endings of the downloads in a release that suit this computer, best first."""
    if sys.platform == "win32":
        return ["-Windows.exe"]
    if sys.platform == "darwin":
        if _apple_silicon():
            # The Intel build also runs on Apple Silicon (through Rosetta), so it's the fallback.
            return ["-Mac.zip", "-Mac-Intel.zip"]
        return ["-Mac-Intel.zip"]
    return []


def _can_write(folder):
    """True if a file can actually be created in folder.

    os.access() isn't enough on Windows: it ignores folder permissions, so it
    says yes for admin-only folders like Program Files.
    """
    try:
        fd, probe = tempfile.mkstemp(dir=folder, prefix=".jpp-write-test-")
    except OSError:
        return False
    os.close(fd)
    try:
        os.unlink(probe)
    except OSError:
        pass
    return True


def _install_target():
    """What gets replaced: the .exe on Windows, the .app on a Mac. None if it can't be."""
    if not FROZEN:
        return None
    exe = Path(sys.executable).resolve()
    if sys.platform == "win32":
        target = exe
    elif sys.platform == "darwin":
        target = exe.parents[2]  # .../Just Plain PDF.app/Contents/MacOS/Just Plain PDF
        if target.suffix != ".app":
            return None
    else:
        return None
    return target if _can_write(target.parent) else None


def check(current_version, timeout=10):
    """Returns what the latest release offers compared with current_version.

    A beta (see is_beta) also considers pre-releases, so new betas reach beta testers.

    {"available": bool, "version": "0.10.0", "notes": "...", "page": url,
     "can_install": bool, "download_url": url or None,
     "blocked_folder": folder path if the app could update but its folder is read-only, else None}
    Raises on network or GitHub errors.
    """
    if is_beta(current_version):
        # A beta is offered the newest release of all, beta or normal.
        with _open(RELEASES_API, timeout) as resp:
            releases = [r for r in json.load(resp) if not r.get("draft")]
        release = max(releases, key=lambda r: parse_version(r.get("tag_name", "")), default={})
    else:
        # Everyone else only gets normal releases.
        with _open(LATEST_API, timeout) as resp:
            release = json.load(resp)
    latest = release.get("tag_name", "").lstrip("vV")
    assets = release.get("assets", [])
    asset = next((a for suffix in _asset_suffixes() for a in assets
                  if a.get("name", "").endswith(suffix)), None)
    download_url = asset["browser_download_url"] if asset else None
    return {
        "available": parse_version(latest) > parse_version(current_version),
        "version": latest,
        "notes": release.get("body") or "",
        "page": release.get("html_url") or RELEASES_PAGE,
        "download_url": download_url,
        "can_install": bool(download_url and _install_target()),
        "blocked_folder": _blocked_folder() if download_url else None,
    }


def _blocked_folder():
    """The app's folder, when it's a packaged app that can't update only because it can't write there."""
    if not FROZEN or _install_target():
        return None
    exe = Path(sys.executable).resolve()
    folder = exe.parent if sys.platform == "win32" else exe.parents[3]
    return str(folder)


def _download(url, dest, timeout=60):
    with _open(url, timeout) as resp, open(dest, "wb") as f:
        shutil.copyfileobj(resp, f, 1 << 20)


def install(info, reopen=()):
    """Downloads the update and starts the new version, which reopens `reopen` (PDF paths).

    The caller must quit the app straight after this returns.
    """
    target = _install_target()
    if not (target and info.get("download_url")):
        raise RuntimeError("This copy of the app can't update itself.")
    reopen = [p for p in reopen if p]
    if sys.platform == "win32":
        _install_windows(target, info["download_url"], reopen)
    else:
        _install_mac(target, info["download_url"], reopen)


def _install_windows(exe, url, reopen):
    new = exe.with_name(exe.stem + ".new.exe")
    old = exe.with_name(exe.stem + ".old.exe")
    _download(url, new)
    if old.exists():
        old.unlink()
    os.replace(exe, old)  # a running .exe can be renamed, just not overwritten
    try:
        os.replace(new, exe)
    except OSError:
        os.replace(old, exe)  # put the original back
        raise
    env = dict(os.environ)
    # Tell the new .exe it's a fresh start, not a child of this one.
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen([str(exe), *reopen], env=env, close_fds=True,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)


def _install_mac(app, url, reopen):
    work = Path(tempfile.mkdtemp(prefix="just-plain-pdf-update-"))
    archive = work / "update.zip"
    _download(url, archive)
    subprocess.run(["ditto", "-x", "-k", str(archive), str(work / "new")], check=True)
    new_app = next((work / "new").glob("*.app"), None)
    if not new_app:
        raise RuntimeError("The download didn't contain the app.")
    # Wait for this app to quit, swap the new one in (putting the old one back
    # if that fails), then reopen it with the same PDFs.
    script = """
        while kill -0 "$1" 2>/dev/null; do sleep 0.2; done
        app="$2"; new="$3"; work="$4"; shift 4
        xattr -dr com.apple.quarantine "$new" 2>/dev/null
        mv "$app" "$work/old.app" || exit 1
        if mv "$new" "$app"; then rm -rf "$work/old.app"; else mv "$work/old.app" "$app"; fi
        touch "$app"  # so Finder and the Dock pick up a changed icon
        if [ $# -gt 0 ]; then open -a "$app" "$@"; else open "$app"; fi
        rm -rf "$work"
    """
    subprocess.Popen(["/bin/sh", "-c", script, "sh", str(os.getpid()), str(app),
                      str(new_app), str(work), *reopen],
                     start_new_session=True, close_fds=True)


def remove_leftovers():
    """Deletes the previous .exe that a Windows update left behind. Safe to call any time."""
    if FROZEN and sys.platform == "win32":
        exe = Path(sys.executable).resolve()
        for leftover in (exe.with_name(exe.stem + ".old.exe"), exe.with_name(exe.stem + ".new.exe")):
            try:
                leftover.unlink()
            except OSError:
                pass  # missing, or the old version hasn't quite exited yet


def note_installed_version(version):
    """Keeps the version shown in Settings -> Apps current after an in-app update.

    Only for a copy put in place by the Windows installer; does nothing otherwise.
    """
    if not (FROZEN and sys.platform == "win32"):
        return
    import winreg
    try:
        access = winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE
        uninstall_key = BETA_UNINSTALL_KEY if is_beta(version) else UNINSTALL_KEY
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, uninstall_key, 0, access) as key:
            folder = winreg.QueryValueEx(key, "InstallLocation")[0]
            if Path(folder).resolve() != Path(sys.executable).resolve().parent:
                return  # this copy isn't the installed one
            if winreg.QueryValueEx(key, "DisplayVersion")[0] != version:
                winreg.SetValueEx(key, "DisplayVersion", 0, winreg.REG_SZ, version)
    except OSError:
        pass  # not installed with the installer
