#!/bin/bash
# Builds "PDF Editor.app", a Mac app that opens PDFs in the editor.
# Run it again after changing pdf_editor.py or pdf_editor.html.
set -euo pipefail
cd "$(dirname "$0")"

APP="PDF Editor.app"
PLIST="$APP/Contents/Info.plist"
PB=/usr/libexec/PlistBuddy

rm -rf "$APP"

# A small AppleScript app: macOS hands it the PDFs you open, and it starts the
# editor (bundled inside the app) for each one.
osacompile -o "$APP" <<'EOF'
on run
	launchEditor("")
end run

on open theFiles
	repeat with f in theFiles
		launchEditor(POSIX path of f)
	end repeat
end open

on launchEditor(pdfPath)
	set editorPath to POSIX path of (path to resource "pdf_editor.py")
	set cmd to "/usr/bin/python3 " & quoted form of editorPath
	if pdfPath is not "" then set cmd to cmd & " " & quoted form of pdfPath
	do shell script cmd & " > /dev/null 2>&1 &"
end launchEditor
EOF

cp -R pdf_editor.py pdf_editor.html vendor "$APP/Contents/Resources/"

# Tell macOS this app opens PDFs, so it shows up under "Open With".
$PB -c "Set :CFBundleIdentifier com.justplainsean.pdfeditor" "$PLIST" 2>/dev/null \
  || $PB -c "Add :CFBundleIdentifier string com.justplainsean.pdfeditor" "$PLIST"
$PB -c "Set :CFBundleName PDF Editor" "$PLIST"
$PB -c "Delete :CFBundleDocumentTypes" "$PLIST" 2>/dev/null || true
$PB -c "Add :CFBundleDocumentTypes array" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0 dict" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:CFBundleTypeName string PDF Document" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:CFBundleTypeRole string Editor" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSHandlerRank string Default" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes array" "$PLIST"
$PB -c "Add :CFBundleDocumentTypes:0:LSItemContentTypes:0 string com.adobe.pdf" "$PLIST"

# Editing the app invalidated its signature; re-sign it locally so macOS will run it.
codesign --force --deep --sign - "$APP"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$APP"

echo "Built $APP"
