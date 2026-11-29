; Inno Setup script — builds InboxSweep-Setup-<version>.exe
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{8C6B2E4A-3F1D-4B8E-9C2A-7E5D1A0F4B21}
AppName=Inbox Sweep
AppVersion={#AppVersion}
AppVerName=Inbox Sweep {#AppVersion}
AppPublisher=Emara Tech
AppPublisherURL=https://github.com/Emara-Tech/gmail-cleaner
DefaultDirName={autopf}\Inbox Sweep
DefaultGroupName=Inbox Sweep
UninstallDisplayIcon={app}\InboxSweep.exe
SetupIconFile=assets\icon.ico
OutputDir=dist
OutputBaseFilename=InboxSweep-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\InboxSweep.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "docs\PRIVACY.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "docs\TERMS.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Inbox Sweep"; Filename: "{app}\InboxSweep.exe"
Name: "{autodesktop}\Inbox Sweep"; Filename: "{app}\InboxSweep.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\InboxSweep.exe"; Description: "{cm:LaunchProgram,Inbox Sweep}"; Flags: nowait postinstall skipifsilent
