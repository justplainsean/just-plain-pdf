# PyInstaller recipe for the Mac app (the windowed editor). Run by build_mac_app.sh.

a = Analysis(
    ["pdf_editor_app.py"],
    datas=[("pdf_editor.html", "."), ("vendor", "vendor")],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="PDF Editor", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="PDF Editor")
app = BUNDLE(
    coll,
    name="PDF Editor.app",
    # Same ID as before, so macOS keeps it as your default PDF app.
    bundle_identifier="com.justplainsean.pdfeditor",
    info_plist={
        "CFBundleName": "PDF Editor",
        "CFBundleDisplayName": "PDF Editor",
        "NSHighResolutionCapable": True,
        # Tells macOS this app opens PDFs, so it shows up under "Open With".
        "CFBundleDocumentTypes": [{
            "CFBundleTypeName": "PDF Document",
            "CFBundleTypeRole": "Editor",
            "LSHandlerRank": "Default",
            "LSItemContentTypes": ["com.adobe.pdf"],
        }],
    },
)
