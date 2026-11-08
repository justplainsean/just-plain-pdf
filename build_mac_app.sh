#!/bin/bash
# Builds "Just Plain PDF.app" (the editor in its own window) and installs it in Applications.
# Run it again after changing pdf_editor_app.py, pdf_editor.py or pdf_editor.html.
set -euo pipefail
cd "$(dirname "$0")"

# Build tools and temporary files live outside OneDrive so they don't get synced.
WORK="$HOME/Library/Caches/pdf-editor-build"
APP="/Applications/Just Plain PDF.app"
OLD_APP="/Applications/PDF Editor.app"  # the app's earlier name
LSREGISTER=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister

if [ ! -x "$WORK/venv/bin/python" ]; then
  python3 -m venv "$WORK/venv"
  "$WORK/venv/bin/pip" install -q --upgrade pip
fi
"$WORK/venv/bin/pip" install -q -r requirements.txt

"$WORK/venv/bin/pyinstaller" --noconfirm --log-level WARN \
  --distpath "$WORK/dist" --workpath "$WORK/build" pdf_editor_mac.spec

# Remove the copy installed under the old name. The new one keeps the same
# bundle ID, so macOS keeps it as the default PDF app.
if [ -d "$OLD_APP" ]; then
  "$LSREGISTER" -u "$OLD_APP" || true
  rm -rf "$OLD_APP"
fi

rm -rf "$APP"
ditto "$WORK/dist/Just Plain PDF.app" "$APP"
"$LSREGISTER" -f "$APP"

echo "Installed $APP"
