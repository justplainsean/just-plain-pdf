# Changelog

What changed in each version of Just Plain PDF. The newest version is at the top.
Changes waiting to be published go under the version in `version.py`, marked *not yet published*.

## 0.15a.3 beta — not yet published

- **A log file for beta feedback.** The beta writes what it does, and any errors, to a log file on your PC: each step of an export to Word (including Word's own error messages), opening and saving, update checks, and crashes. Nothing is sent anywhere; it stays on your PC until you choose to send it. The log lists the names and folders of the PDFs you open and save, never what's in them.
  - The new **β** button at the right of the toolbar opens the folder with the log file selected, ready to attach to an email. A failed export to Word also has a **Show log file** button.
  - Windows: `%LOCALAPPDATA%\Just Plain PDF Beta\Logs\Just Plain PDF.log`. The file stays small: about 1 MB, plus two older ones.
- To keep the toolbar on one row with the new button, the page counter is now "1 / 3" (hover over it for "Page 1 of 3") and the Word button is labelled **Word…**.

## 0.15a.2 beta — 2026-12-31

- **A beta installer**, `Just-Plain-PDF-0.15a.2-Windows-Setup.exe`, installs **Just Plain PDF Beta** next to the normal Just Plain PDF, never over it: its own folder (`%LOCALAPPDATA%\Programs\Just Plain PDF Beta`), Start menu entry and uninstaller, and its own entry under **Open with**. It doesn't make itself the default PDF app, and it needs no admin rights. The single `.exe` is still there for anyone who prefers it.

## 0.15a.1 beta — 2026-12-31

- **New betas now arrive through the app.** A beta's **Update** button offers the newest version, beta or normal: the next beta, and later 0.15.0. Normal versions still never see betas. 0.15a.0 can't do this yet, so install this one by hand once.

## 0.15a.0 beta — 2026-12-31

A beta for testing, Windows only. It's built from the `beta/word-export` branch and published as a GitHub pre-release, separate from the normal versions. Everything in 0.14.1 is included.

- **Export to Word (Windows only):** the **To Word…** button turns the open PDF into an editable Word document (.docx), using the copy of Microsoft Word on your PC. Word does the conversion, hidden in the background, so nothing leaves your computer and no Word windows appear. Your own open Word documents aren't touched.
  - Choose where to save (it suggests the PDF's name and folder). A progress box with **Cancel** shows while Word works, and the app stays usable. When it's done: **Open in Word**, **Show in folder** or **Close**.
  - Text you've added but not saved is included in the Word file, without saving or changing the PDF.
  - Scanned PDFs get a warning first (the Word file may contain pictures instead of text). Protected PDFs can't be converted. If Word isn't installed, or can't convert a file, the app says so; for a failed conversion, **Details** shows Word's own error, which helps with beta feedback.
  - If Word takes more than 5 minutes, the conversion is stopped. Cancelling or a failure ends the hidden Word and leaves no half-written file.
- The toolbar fits on one row in a normal-size window: a long file name is shortened with "…", and "Fit width" is now "Fit".
- A beta doesn't offer to "update" back to an older normal version; it will offer 0.15.0 when that's published.

## 0.14.1 — not yet published

- **Add fill-in fields for someone else to fill out.** Click **▭ Field** (or press F), then click on a page for a one-line field, or drag to draw one of any size. A field taller than two lines of text takes several lines. Fields can be moved, resized and deleted like text boxes, undo and redo work, and you can pick the text size the other person will type in.
- When you save, the fields become real form fields: empty, with a thin grey border and a see-through background so lines on the form still show. Anyone can fill them in with this app, Adobe Reader, Preview, Edge or Chrome. They're named "Field 1", "Field 2" and so on.
- Fields and text boxes can be added to the same PDF: text is drawn into the page for good, while fields stay fillable.
- The unsaved-changes marker next to the file name is now just an orange dot (hover over it for "Unsaved changes"). The longer "● unsaved" made the toolbar wrap onto two rows, and the pages jump down, as soon as you changed something.

## 0.14.0 — 2026-12-16

- **Add text anywhere on a page**, for example to fill in a form that has no fillable fields. Click **T Text** (or press T), then click on the page and type, or drag to make a box of a set width. Text wraps inside the box, which grows to fit.
  - Click a box to select it: drag to move it, drag its handles to resize it, press Delete to remove it. Double-click to change the text.
  - Font (Helvetica, Times or Courier), size (6–72 pt), colour (black, blue, red or any other) and an optional white background, to cover up what's underneath. New boxes use the last font, size and colour you picked.
  - Undo and redo (⌘Z / Ctrl+Z, ⇧⌘Z / Ctrl+Y) for adding, typing, moving, resizing, restyling and deleting text.
  - Text stays in place when you zoom, and turns with the page if you rotate it.
  - Added text is printed.
- **Saving added text makes it part of the page**, so it can't be edited afterwards. That's why **Save** first asks: **Save as new file…** (the default, suggesting "name (edited).pdf") or **Overwrite original**. **Save As…** goes straight to the Save dialog. Saving without added text works as before, with no question.
- Closing a window, opening another PDF or quitting with unsaved text asks **Save… / Don't save / Cancel**. On a Mac, quitting asks in every window with unsaved changes, not just the first.
- If the original can't be overwritten (read-only, or open in another app), the app says so and offers to save a new file instead. The original is never touched by a failed save.
- Limits: added text can't be saved into protected PDFs (it can still be printed), and the standard fonts only cover Western European characters, so symbols like ✓ or non-Latin scripts can't be saved.

## 0.13.0 — 2026-12-03

- **Windows installer:** `Just-Plain-PDF-0.13.0-Windows-Setup.exe`. It needs no admin rights. It installs the app in `%LOCALAPPDATA%\Programs\Just Plain PDF`, where one-click updates work, and adds a Start menu entry (and a desktop shortcut if you tick it). The app gets an uninstaller in Settings → Apps and is listed as a PDF app in **Open with** and **Default apps**. On its last page, the installer offers to open Settings so you can make it the default PDF app; Windows requires you to confirm that yourself. The plain `.exe` is still published as well.
- After an in-app update, Settings → Apps shows the new version number for a copy that was installed with the installer.

## 0.12.3 — 2026-12-02

- **Fixed: saving a rotation in a protected PDF damaged the file.** "Protected" here means the kind that opens without a password but restricts editing, common for statements and official forms. The app showed "Save failed", but the broken version had already replaced the original. Rotations in protected PDFs are now refused with an explanation, and the file is left alone. Filling in forms in them still works.
- New safety check: before saving, the app makes sure the new version opens correctly and has every page. If not, nothing is written and the original stays as it was.
- Password-locked PDFs now say they need a password, instead of "No password given". Opening them isn't supported yet.

## 0.12.2 — 2026-12-02

- Files that only have a .pdf name but aren't PDFs now get a clear message instead of "Invalid PDF structure". For a web page saved as .pdf (some order or receipt pages download this way), it explains how to make a real PDF.
- Sharper printing: pages now print at 600 dpi instead of 300. Very large pages, like posters and drawings, print at the highest resolution that fits, about 500 dpi for A3.
- Fixed: if **Open…** failed on such a file while another PDF was showing, the old PDF stayed on screen and **Save** would have written it over the file that failed. The window now clears instead.

## 0.12.1 — 2026-12-02

- Fixed: on Windows, a copy of the app in an admin-only folder like `C:\Program Files` offered **Update** and then failed with "Permission denied". It now offers **Download** and explains why. For one-click updates, keep the app in a folder of your own, such as `%LOCALAPPDATA%\Programs\Just Plain PDF`.

## 0.12.0 — 2026-12-02

- The app has its own icon on Windows (the `.exe`, the window's title bar and the taskbar) and on the Mac (Finder, the Dock and Launchpad).
- After an update on the Mac, Finder and the Dock show the new icon straight away.

## 0.11.0 — 2026-12-02

- Fillable fields are highlighted in light blue, so it's easy to see what can be filled in. This includes checkboxes and radio buttons, and fields whose form sets them to white. Read-only fields aren't highlighted. The highlight is only on screen; it isn't printed or saved.
- First release for both kinds of Mac: Apple Silicon (`-Mac.zip`) and Intel (`-Mac-Intel.zip`). On a Mac, install 0.11.0 by hand once; later versions arrive through the app.

## 0.10.1 — 2026-12-02

- **Fill in PDF forms.** Text boxes, checkboxes, dropdowns and radio buttons in fillable PDFs can now be filled in. Save or Save As keeps what you typed, and Print prints it.
- The app is now ready to publish separate Mac downloads for Apple Silicon and Intel Macs, and picks the right one when updating. This release is Windows only.
- A release no longer waits on GitHub's Mac build machines: if a Mac build can't run, the release goes out without it.

## 0.10.0 — 2026-12-02

- Updates from inside the app: it checks for a new version when it starts and shows a bar with an **Update** button. One click downloads the new version, closes the app and reopens it with the same PDFs. The ⤓ button checks on demand.
- Releases can include a Mac download alongside Windows. This one is Windows only: GitHub had no Mac build machine free. Mac users keep building with `build_mac_app.sh` for now; the app's update bar offers a **Download** button when there's no Mac file.
- 0.9.0 has no updater, so install 0.10.0 by hand once; later versions arrive through the app.

## 0.9.0 — 2026-11-28

First numbered version, for Mac and Windows.

- Opens PDFs in its own window (not a web browser) and can be your default PDF app.
- Rotate one page or all pages, left or right.
- Zoom in and out, and fit to window width.
- Print.
- Save over the original, or Save As… a copy and keep editing the copy.
- Asks before closing a window with unsaved changes.
- Works offline.
- Fixed: Print got stuck in an endless loop.
- Sharper pages on screen: pages are drawn at the exact size they're shown, so they're no longer slightly blurred (most noticeable on Windows with display scaling at 125% or 150%).
- Pages are redrawn sharply when the window moves between a Retina screen and an external monitor.
- Sharper printing: pages are printed at 300 dpi instead of 150 dpi.
