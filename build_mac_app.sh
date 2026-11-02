#!/bin/bash
# Builds "PDF Editor.app" (the editor in its own window) and installs it in Applications.
# Run it again after changing pdf_editor_app.py, pdf_editor.py or pdf_editor.html.
set -euo pipefail
cd "$(dirname "$0")"

# Build tools and temporary files live outside OneDrive so they don't get synced.
WORK="$HOME/Library/Caches/pdf-editor-build"
APP="/Applications/PDF Editor.app"

if [ ! -x "$WORK/venv/bin/python" ]; then
  python3 -m venv "$WORK/venv"
  "$WORK/venv/bin/pip" install -q --upgrade pip
fi
"$WORK/venv/bin/pip" install -q -r requirements.txt

"$WORK/venv/bin/pyinstaller" --noconfirm --log-level WARN \
  --distpath "$WORK/dist" --workpath "$WORK/build" pdf_editor_mac.spec

rm -rf "$APP"
ditto "$WORK/dist/PDF Editor.app" "$APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"

echo "Installed $APP"
