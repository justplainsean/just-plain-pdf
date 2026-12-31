; Inno Setup script for the *beta* installer, "Just-Plain-PDF-<version>-Windows-Setup.exe"
; built from a beta/... branch (a version with a letter, like 0.15a.1). Built by the
; "Build apps" workflow:
;   ISCC /DAppVersion=0.15a.1 /DFileVersion=0.15.0.1 installer\just_plain_pdf_beta.iss
; It expects the built app at dist\Just Plain PDF.exe.
;
; "Just Plain PDF Beta" installs *next to* the normal Just Plain PDF, never over it:
;  - its own AppId, folder (%LOCALAPPDATA%\Programs\Just Plain PDF Beta), Start menu
;    entry and uninstaller in Settings -> Apps,
;  - its own program name, "Just Plain PDF Beta.exe", and file type, so it's listed
;    separately under "Open with",
;  - it doesn't add itself to Default apps or offer to become the default PDF app.
; No admin rights needed. The beta's in-app updater keeps it up to date in that folder.
;
; Keep AppId the same forever: upgrades depend on it, and so does updater.py
; (BETA_UNINSTALL_KEY), which keeps the version shown in Settings -> Apps current.

#ifndef AppVersion
  #define AppVersion "0.0a.0"
#endif
#ifndef FileVersion
  #define FileVersion "0.0.0.0"
#endif
#define AppName "Just Plain PDF Beta"
#define AppExe "Just Plain PDF Beta.exe"
#define ProgId "JustPlainPDFBeta.pdf"

[Setup]
AppId={{32FD64ED-500E-4800-82FB-F8F8F3D279AB}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Just Plain PDF
AppPublisherURL=https://github.com/justplainsean/just-plain-pdf
; Windows wants numbers only here, so a beta's version is written as e.g. 0.15.0.1.
VersionInfoVersion={#FileVersion}
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
DefaultGroupName={#AppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes
CloseApplications=yes
RestartApplications=no
SetupIconFile=..\icons\JustPlainPDF.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardStyle=modern
OutputDir=..\dist
OutputBaseFilename=Just-Plain-PDF-{#AppVersion}-Windows-Setup

[Tasks]
Name: desktopicon; Description: "Put a shortcut on the desktop"; Flags: unchecked

[Files]
Source: "..\dist\Just Plain PDF.exe"; DestDir: "{app}"; DestName: "{#AppExe}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; Listed under "Open with" for .pdf files, as "Just Plain PDF Beta". Not in Default apps.
Root: HKCU; Subkey: "Software\Classes\{#ProgId}"; ValueType: string; ValueName: ""; ValueData: "PDF Document"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\{#ProgId}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"",0"
Root: HKCU; Subkey: "Software\Classes\{#ProgId}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "{#AppName}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"",0"
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""

[Run]
Filename: "{app}\{#AppExe}"; Description: "Open {#AppName} now"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Left behind by an in-app update that hasn't been cleaned up yet.
Type: files; Name: "{app}\Just Plain PDF Beta.old.exe"
Type: files; Name: "{app}\Just Plain PDF Beta.new.exe"
