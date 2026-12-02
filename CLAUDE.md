# Just Plain PDF

**Just Plain PDF** (called "PDF Editor" until November 2026) is a simple desktop PDF editor for Mac and Windows: **rotate** (one page or all), **zoom**, **fill in forms**, **print**, **Save** (overwrite the original) and **Save As…** (write a copy, then keep editing the copy). The goal is for it to be the default PDF reader on both platforms.

## How it's built

| File | What it is |
|---|---|
| `pdf_editor.html` | The whole user interface. Renders pages with pdf.js, shows fillable form fields as inputs (pdf.js `AnnotationLayer`), and applies rotations with pdf-lib. |
| `vendor/` | Bundled copies of `pdf.min.js`, `pdf.worker.min.js` and `pdf-lib.min.js`, so the app works offline. |
| `pdf_editor_app.py` | **Main app.** Shows `pdf_editor.html` in a native window using pywebview. Handles opening files, Save, Save As (native file dialogs) and the unsaved-changes prompt on close. Both the Mac app and the Windows `.exe` are built from this. |
| `pdf_editor.py` | The original browser version: a small local web server that opens the editor in a browser tab and quits once the tab is closed. `pdf_editor_app.py` imports `write_pdf` from it. It needs no extra Python packages. |
| `Open Just Plain PDF.command` | Double-click launcher for the browser version (Mac). |
| `pdf_editor_mac.spec` | PyInstaller spec for `Just Plain PDF.app` (registers it as a PDF handler). |
| `build_mac_app.sh` | Builds the Mac app and installs it in `/Applications`. Build files go in `~/Library/Caches/pdf-editor-build` so they stay out of OneDrive. |
| `.github/workflows/build-windows.yml` | "Build apps" workflow: builds `Just Plain PDF.exe` (one file, no console window) and the Mac app twice, for Apple Silicon and for Intel (zipped). On a `v*` tag, or a manual run with **Publish** ticked, it publishes a GitHub Release with all three attached. |
| `updater.py` | In-app updater: checks the latest GitHub Release, downloads this platform's file and swaps it in (see Updates below). |
| `icons/` | App icons from the user: `JustPlainPDF.ico` (Windows, 16–256 px, embedded in the `.exe` with `--icon`; pywebview uses the `.exe`'s icon for the window and taskbar) and `JustPlainPDF.icns` (Mac, 32–1024 px, `icon=` in `pdf_editor_mac.spec`). |
| `version.py` | The version number (currently **0.12.3**), the one place it's set. Shown in the window title; used for the Mac app's version and GitHub Releases. |
| `CHANGELOG.md` | Plain-English list of what changed in each version. |
| `release_notes.py` | Pulls one version's section out of `CHANGELOG.md` for the release notes. |
| `requirements.txt` | `pywebview==6.2.1`, `pyinstaller>=6.10,<7`, `certifi` (HTTPS certificates for the updater in the packaged app). |

### Building
- **Mac:** run `./build_mac_app.sh` on the Mac again after any change to `pdf_editor_app.py`, `pdf_editor.py` or `pdf_editor.html`.
- **Windows:** push to `main` (or run the workflow manually from the Actions tab). Download `Just-Plain-PDF-<version>-Windows` from the run's Artifacts. The build takes about a minute.
- **Run from source:** `pip install -r requirements.txt` then `python pdf_editor_app.py file.pdf`.

## Versioning

- The version lives in `version.py` and uses three numbers. A bug fix goes 0.9.0 → 0.9.1, a new feature 0.9.0 → 0.10.0, and a big overhaul goes to the next major number (e.g. 1.0.0).
- **Only publish when the user says so.** Between releases, add each change to `CHANGELOG.md` under the current version's section, marked *not yet published*. After a version has been published, the first new change bumps `version.py` and starts a new *not yet published* section.
- **To publish** (only on the user's say-so): make sure everything is merged into `main`. Replace "not yet published" in the CHANGELOG heading with the date, commit, then publish one of two ways. Either run the "Build apps" workflow on `main` with **Publish** ticked (from the Actions tab, or via the GitHub `actions_run_trigger` tool with input `publish: true`; this is the only way from a cloud session, which can't push tags), or tag `main` with `v<version>` (`git tag v0.9.0 origin/main && git push origin v0.9.0`). The workflow checks that the tag matches `version.py`, builds both apps, and creates a GitHub Release named "Just Plain PDF <version>" with `Just-Plain-PDF-<version>-Windows.exe`, `Just-Plain-PDF-<version>-Mac.zip` (Apple Silicon), `Just-Plain-PDF-<version>-Mac-Intel.zip` and that version's changelog notes.
- 0.9.0 was published on 2026-11-28 (Windows `.exe` only).
- A manual run has an **Include the Mac app** checkbox. Untick it to publish Windows only. 0.10.0 (2026-12-02) was published that way because GitHub's Apple Silicon build machines were busy ("job was not acquired by Runner"). Since 0.10.1, a Mac build that fails is left out with a warning and the release still goes out; only a failed Windows build stops it. If a Mac build is missing from a release, it can be built on a Mac of the same kind (`build_mac_app.sh`, then `ditto -c -k --keepParent "/Applications/Just Plain PDF.app" Just-Plain-PDF-<version>-Mac-Intel.zip`, or `-Mac.zip` on Apple Silicon) and attached to the release by hand.

## Updates

- The app checks `https://api.github.com/repos/justplainsean/just-plain-pdf/releases/latest` 1.5 s after a window opens (once per run, shared by all windows), and again when the ⤓ button is clicked. If the release is newer than `version.py`, a bar offers **What's new / Later / Update**. "Later" hides it until the next launch.
- **This needs the repo to be public.** GitHub hides a private repo's releases from anyone not signed in, so the check fails quietly.
- **Update** is refused while there are unsaved changes. On Windows, the new `.exe` is downloaded next to the running one, the running one is renamed `… .old.exe`, the new one takes its place and is started with the open PDFs (`PYINSTALLER_RESET_ENVIRONMENT=1`), and `.old.exe` is deleted on the next launch. On a Mac, the new `.app` is downloaded and unzipped, and a detached shell script waits for the app to quit, swaps the bundle in `/Applications` (restoring the old one if the move fails) and reopens it with the same PDFs.
- When the app can't replace itself (running from source, a release with no file for this computer, or a folder it can't write to), the button says **Download** and opens the release page instead. For a read-only folder the bar also names it (`blocked_folder`).
- **Folder check:** `_can_write()` actually creates and deletes a temp file. `os.access(W_OK)` is useless on Windows (it ignores folder ACLs), which made 0.10.0–0.12.0 offer Update from `C:\Program Files` and fail with `[Errno 13] Permission denied` (user report, 2026-12-02). Updating there would need a UAC-elevated helper; not built. Recommended Windows location: `%LOCALAPPDATA%\Programs\Just Plain PDF\Just Plain PDF.exe` (no admin needed, standard for per-user apps). The user moved their copy out of Program Files into their user folder, renamed it `Just Plain PDF.exe` and deleted the old copy (2026-12-02).
- The updater finds the downloads by their name endings; keep those names in the workflow. Windows takes `-Windows.exe`. An Intel Mac takes `-Mac-Intel.zip`. An Apple Silicon Mac takes `-Mac.zip`, falling back to `-Mac-Intel.zip` (it runs through Rosetta). It counts as Apple Silicon even when the Intel build is running under Rosetta (`sysctl.proc_translated`), so it moves to the native build when one exists.
- 0.10.0's updater only knew `-Mac.zip` and only on Apple Silicon, so Intel Macs on 0.10.0 get **Download** instead of **Update**. Install the first release that has a `-Mac-Intel.zip` by hand once on an Intel Mac.
- 0.10.1 (Windows only, at the user's request) was the first real test of in-app updating: the user confirmed Windows 0.10.0 → 0.10.1 worked (2026-12-02). **Mac updating is confirmed too:** the user's Intel Mac updated through the app to 0.12.1 "as it should" (2026-12-02).

## Current status (2026-12-02)

- **Latest published version: 0.12.2** (0.12.3 ready, not yet published; it fixes a file-damaging bug, so publish it soon) (Windows, Apple Silicon Mac, Intel Mac). In-app updating works on both platforms.
- **Mac (Intel) — working and in daily use.** `/Applications/Just Plain PDF.app` is the default PDF reader (set via Finder → Get Info → Open with → Change All), installed from the GitHub release and kept current by the in-app updater. Closing the last window quits the app completely (user, 2026-12-02).
- **Windows — in daily use.** The user runs the released `.exe` from their user folder (moved out of Program Files so it can update itself) and has made it the default PDF app. The real Open and Save As dialogs and printing work (user, 2026-12-02); print sharpness still being checked (see What's left). Earlier, tested from source on a real PC: Opening, rotating (one page and all), zoom, Save, Save As, Open… and the unsaved-changes prompt all work. Testing found Print stuck in an endless loop; that was fixed in PR #1 (on Mac too). The native open/save dialogs were stubbed out, and nothing was sent to a printer. `Just Plain PDF.exe` builds on GitHub Actions for every push to `main`.
- **Repo:** public (needed by the updater), `justplainsean/just-plain-pdf` (renamed from `pdf-editor`; GitHub redirects the old name). The working copy is in OneDrive: `~/Library/CloudStorage/OneDrive-Personal/PDF Editor` on the Mac, synced to `C:\Users\seven\OneDrive\PDF Editor` on the Windows PC, `.git` folder included.

## What's left to do

1. **Print quality on Windows:** printing works (2026-12-02: the dialog appears, every page prints on its own sheet the right way up, rotated pages and filled-in form values print correctly), but the user found the printout "a bit fuzzy" and isn't sure whether it's their printer. They'll try another printer. 0.12.2 raised print resolution from 300 to 600 dpi, and the user says it **still looks fuzzy** on the same printer (2026-12-02), so resolution probably isn't the cause. Next: the other printer, and printing the same PDF from Microsoft Edge on the same printer (Edge prints text as text, not as an image). If Edge is clearly sharper, switch to vector printing: hand the finished PDF (rotations and form values included) to the webview's own PDF viewer (WebView2/PDFium on Windows, PDFKit on the Mac) and print from there, instead of printing page images. Going past 600 dpi isn't worth it.
2. *Optional:* a Windows installer that puts the app in `%LOCALAPPDATA%\Programs` and registers it as the default PDF handler (or updates in Program Files via a UAC prompt).
3. *Optional:* code-sign the `.exe` to remove the SmartScreen "Windows protected your PC" warning. This needs a paid certificate.

## Decisions made

- **Python + one HTML front end** shared by every version, so a change to the user interface reaches the Mac, Windows and browser versions together.
- **pywebview native window instead of a browser tab.** The user didn't want PDFs opening in the browser. The browser version (`pdf_editor.py`) is kept as a fallback and for `write_pdf`.
- **Bundle JS libraries in `vendor/`** instead of loading them from a CDN, so the app works offline.
- **Save overwrites the original. Save As writes a copy and switches editing to the copy;** the original is left untouched.
- **Build Windows on GitHub Actions** because the user has no Windows build machine. It builds a single `--onefile --windowed` exe.
- **The Mac app is unsigned too** (no $99/year Apple Developer account). A Mac download opened by hand is blocked with "Apple could not verify … is free of malware"; the fix is System Settings → Privacy & Security → **Open Anyway** (or `xattr -dr com.apple.quarantine "/Applications/Just Plain PDF.app"`). Right-click → Open no longer works on current macOS. In-app updates don't hit this: `updater.py` downloads with urllib, which adds no quarantine flag, and also strips it. The user hit this on the Intel Mac with 0.11.0 (2026-12-02).
- **The `.exe` is unsigned for now.** A certificate costs money, and the SmartScreen warning can be bypassed with More info → Run anyway.
- **Mac build files live outside OneDrive** so they don't sync.
- **App icons (0.12.0, 2026-12-02):** the user supplied the icon files; separate designs per platform (a flat document for Windows, a rounded-square tile for the Mac).
- **Renamed to "Just Plain PDF"** for everything people see: window titles, the Mac app, the `.exe` and the download. The repo was renamed too, to `just-plain-pdf`. The OneDrive folder, the `.py`/`.html` file names and the Mac bundle ID (`com.justplainsean.pdfeditor`) keep the old name, so the default-app setting and existing links keep working. `build_mac_app.sh` removes the old `/Applications/PDF Editor.app`.
- **Versioning (2026-11-25):** Mac and Windows share one version number, starting at **0.9.0** (1.0.0 once Windows is fully tested). Releases are published **only when the user says so**, not on every change.
- **Form filling (2026-12-02):** fields in fillable PDFs are filled in directly on the page (no separate "fill mode"); a toast says when a PDF has fields, and fillable fields are highlighted light blue on screen (0.11.0, user's request). Creating new fields isn't supported.
- **In-app updater (2026-12-02):** the app gets updates from the GitHub Releases of a **public** repo (the user chose to make it public instead of a separate downloads repo or putting a key in the app). It checks at startup, shows an Update bar and installs with one click; there's also a ⤓ "Check for updates" button. Mac releases are built on GitHub for both Apple Silicon and Intel (2026-12-02: the user has an Intel Mac and wants both to work), as two separate downloads rather than one universal app, because the GitHub-built Python isn't reliably universal.

## Notes for future work

- After changing the user interface or the Python code, rebuild the Mac app (`build_mac_app.sh`) *and* push to `main` for a new Windows build.
- The Windows workflow runs only on pushes to `main`. Pushes to other branches need a manual run (workflow_dispatch) or a merge into `main`.
- **Rendering sharpness:** each page box is a whole number of CSS pixels and its canvas is exactly box × `devicePixelRatio`, drawn with a pdf.js `transform`; any mismatch makes the browser resample and blur the page. Printing rasterizes at `PRINT_DPI` (600 since 0.12.2, was 300) into PNG images, capped at `MAX_PRINT_PIXELS` (50 million) per page so large pages (A3 ≈ 500 dpi, posters less) stay within canvas limits. A letter page at 600 dpi is 5100×6600 and takes well under a second to prepare.
- **Fillable forms (0.10.1):** form fields are pdf.js widget annotations (`subtype === "Widget"`; this pdf.js build doesn't export `AnnotationType`). Pages with fields are drawn with `AnnotationMode.ENABLE_FORMS` and an `AnnotationLayer` of inputs on top, sized with the `--scale-factor` CSS variable and rotated with `data-main-rotation`. Values live in `pdf.annotationStorage`; editing one sets `formDirty`. Save runs `pdf.saveDocument()` (writes the values) before pdf-lib applies rotations. Print uses `AnnotationMode.ENABLE_STORAGE`. Fields are highlighted light blue (`--field-fill`) with `!important`, because pdf.js sets each field's background inline from the form (usually white); checkboxes and radios use `appearance: none` and are drawn with CSS so the highlight shows; read-only (disabled) fields aren't highlighted. Links in the layer are ignored (`noLinks`) so clicks can't navigate the app window away. The R/Shift+R shortcuts don't fire while typing in a field.
- **Non-PDF files:** `notPdfCheck()` looks for `%PDF-` in the first 1 KB before pdf.js parses the file and names the likely real type (HTML page, empty, ZIP/Office, image). A user's Namecheap order "PDF" was really a saved HTML page (2026-12-02). When loading fails, the window goes back to the empty screen (`showEmpty()`, which also clears form state), so Save can't write the previous PDF over the file that failed. `RenderingCancelledException` from renders cut short by a reload is expected and swallowed.
- **Protected PDFs (0.12.3):** pdf-lib can't decrypt, and with `ignoreEncryption` it wrote a broken file when rotating an owner-password ("restricted") PDF; the reload then failed with "No password given" after the original was already overwritten (found while testing, 2026-12-02). `buildPdf()` now only runs pdf-lib when there are rotations, refuses if `doc.isEncrypted`, and every save goes through `checkBuiltPdf()` (the output must open in pdf.js with the same page count, or nothing is written). Form filling in restricted PDFs works, because `pdf.saveDocument()` handles their encryption. User-password PDFs can't be opened (no password prompt yet).
- Don't name a function in `pdf_editor.html` after a built-in browser global (`print`, `open`, `close`, `find`…). A top-level function replaces `window.<name>`; that's what caused the Print loop.
- The repo, `.git` included, syncs through OneDrive between the Mac and the PC. Don't run git on both machines at the same time; let OneDrive finish syncing first.
- On Windows, git shows `Open Just Plain PDF.command`, `build_mac_app.sh` and `pdf_editor.py` as modified because Windows drops the executable flag. Don't commit that. `git config core.fileMode false` on the PC hides it.
- Keep `CHANGELOG.md` and this file updated with changes, status and any new decisions.
