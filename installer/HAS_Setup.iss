[Setup]
AppName=HAS Automation Suite
AppVersion=1.0.0
DefaultDirName={autopf}\HAS Suite
DefaultGroupName=HAS Automation Suite
OutputDir=installer_output
OutputBaseFilename=HAS_Setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\HAS-Admin.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\HAS-User.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "numbers"; DestDir: "{app}"; Flags: ignoreversion skipifsdoesntexist

[Icons]
Name: "{group}\HAS Admin"; Filename: "{app}\HAS-Admin.exe"
Name: "{group}\HAS User"; Filename: "{app}\HAS-User.exe"
Name: "{autodesktop}\HAS Admin"; Filename: "{app}\HAS-Admin.exe"; Tasks: desktopicon
Name: "{autodesktop}\HAS User"; Filename: "{app}\HAS-User.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create Desktop shortcuts for Admin and User apps"; GroupDescription: "Additional icons:"
