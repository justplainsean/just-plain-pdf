; Inno Setup script for the Windows installer, "Just-Plain-PDF-<version>-Windows-Setup.exe".
; Built by the "Build apps" workflow:  ISCC /DAppVersion=0.13.0 installer\just_plain_pdf.iss
; It expects the built app at dist\Just Plain PDF.exe.
;
; What it does, all without admin rights (only for the person installing):
;  - puts "Just Plain PDF.exe" in %LOCALAPPDATA%\Programs\Just Plain PDF, a folder the
;    in-app updater can write to,
;  - adds a Start menu entry (and a desktop shortcut if ticked),
;  - lists the app under Settings -> Apps with an uninstaller,
;  - registers it as a PDF app, so it appears in "Open with" and in Default apps.
; Windows doesn't let a program make itself the default PDF app; the last page offers
; to open the Default apps settings where the person confirms it.
;
; Keep AppId the same forever: it's how a new installer finds and upgrades the old install,
; and updater.py uses it to keep the version shown in Settings -> Apps current.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "Just Plain PDF"
#define AppExe "Just Plain PDF.exe"
#define ProgId "JustPlainPDF.pdf"

[Setup]
AppId={{671B3E5D-8927-45F3-8760-66625DD53BE7}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Just Plain PDF
AppPublisherURL=https://github.com/justplainsean/just-plain-pdf
VersionInfoVersion={#AppVersion}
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
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; The file type the app opens PDFs as.
Root: HKCU; Subkey: "Software\Classes\{#ProgId}"; ValueType: string; ValueName: ""; ValueData: "PDF Document"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\{#ProgId}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"",0"
Root: HKCU; Subkey: "Software\Classes\{#ProgId}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""
; Listed under "Open with" for .pdf files.
Root: HKCU; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "{#ProgId}"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "{#AppName}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\SupportedTypes"; ValueType: string; ValueName: ".pdf"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"",0"
Root: HKCU; Subkey: "Software\Classes\Applications\{#AppExe}\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExe}"" ""%1"""
; Listed in Settings -> Default apps.
Root: HKCU; Subkey: "Software\JustPlainPDF"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\JustPlainPDF\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "{#AppName}"
Root: HKCU; Subkey: "Software\JustPlainPDF\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "A simple PDF viewer and editor: rotate, zoom, fill in forms, print."
Root: HKCU; Subkey: "Software\JustPlainPDF\Capabilities"; ValueType: string; ValueName: "ApplicationIcon"; ValueData: """{app}\{#AppExe}"",0"
Root: HKCU; Subkey: "Software\JustPlainPDF\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "{#ProgId}"
Root: HKCU; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "{#AppName}"; ValueData: "Software\JustPlainPDF\Capabilities"; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "Open {#AppName} now"; Flags: nowait postinstall skipifsilent
; Opens Settings -> Default apps at this app's page (Windows 11; Windows 10 opens the Default apps list).
Filename: "ms-settings:defaultapps?registeredAppUser=Just%20Plain%20PDF"; Description: "Make {#AppName} the default PDF app (opens Settings)"; Flags: shellexec nowait postinstall skipifsilent

[UninstallDelete]
; Left behind by an in-app update that hasn't been cleaned up yet.
Type: files; Name: "{app}\Just Plain PDF.old.exe"
Type: files; Name: "{app}\Just Plain PDF.new.exe"
