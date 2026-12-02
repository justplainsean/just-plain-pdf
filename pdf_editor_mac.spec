# PyInstaller recipe for the Mac app (the windowed editor). Run by build_mac_app.sh.

VERSION = {}
exec(open("version.py").read(), VERSION)
VERSION = VERSION["__version__"]

a = Analysis(
    ["pdf_editor_app.py"],
    datas=[("pdf_editor.html", "."), ("vendor", "vendor")],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Just Plain PDF", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Just Plain PDF")
app = BUNDLE(
    coll,
    name="Just Plain PDF.app",
    icon="icons/JustPlainPDF.icns",
    # Same ID as before (from when the app was called PDF Editor), so macOS keeps it as your default PDF app.
    bundle_identifier="com.justplainsean.pdfeditor",
    version=VERSION,
    info_plist={
        "CFBundleName": "Just Plain PDF",
        "CFBundleDisplayName": "Just Plain PDF",
        "NSHighResolutionCapable": True,
        # Shown in Finder's Get Info and the About box.
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": VERSION,
        # Tells macOS this app opens PDFs, so it shows up under "Open With".
        "CFBundleDocumentTypes": [{
            "CFBundleTypeName": "PDF Document",
            "CFBundleTypeRole": "Editor",
            "LSHandlerRank": "Default",
            "LSItemContentTypes": ["com.adobe.pdf"],
        }],
    },
)
