#define AppName "AnyDownload"
#define AppVersion "5.0"
#define AppExeName "AnyDownload.exe"

[Setup]
AppId={{3D8F2C78-6816-4AAC-9682-2C9FEF0BC3E7}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=AnyDownload
AppPublisherURL=https://github.com/AmirhoseiNx4/AnyDownload
AppSupportURL=https://github.com/AmirhoseiNx4/AnyDownload/issues
AppUpdatesURL=https://github.com/AmirhoseiNx4/AnyDownload/releases/latest
DefaultDirName={localappdata}\Programs\AnyDownload
DefaultGroupName=AnyDownload
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
Uninstallable=yes
UninstallDisplayName=AnyDownload
UninstallDisplayIcon={app}\{#AppExeName}
CloseApplications=yes
CloseApplicationsFilter=AnyDownload.exe
RestartApplications=no
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes
SetupIconFile=..\AnyDownload.ico
OutputDir=..\dist
OutputBaseFilename=AnyDownload-Setup
VersionInfoVersion=5.0.0.0
VersionInfoProductVersion=5.0
VersionInfoCompany=AnyDownload
VersionInfoDescription=AnyDownload Setup
VersionInfoProductName=AnyDownload
VersionInfoOriginalFileName=AnyDownload-Setup.exe
SetupLogging=yes

[Dirs]
Name: "{code:GetUserAppDataDir}\AnyDownload"; Flags: uninsneveruninstall
Name: "{code:GetLocalDownloadsDir}\AnyDownload"; Flags: uninsneveruninstall

[Files]
Source: "..\dist\AnyDownload-Portable.exe"; DestDir: "{app}"; DestName: "{#AppExeName}"; Flags: ignoreversion
Source: "default-settings.json"; DestDir: "{code:GetUserAppDataDir}\AnyDownload"; DestName: "settings.json"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{userprograms}\AnyDownload"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"
Name: "{userdesktop}\AnyDownload"; Filename: "{app}\{#AppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\{#AppExeName}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "Any Download"; Flags: deletevalue
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "AnyDownload"; ValueType: string; ValueData: """{app}\{#AppExeName}"" --tray"; Flags: uninsdeletevalue; Check: ShouldInstallStartup

[Code]
var
  FreshInstall: Boolean;

function GetUserAppDataDir(Param: String): String;
begin
  Result := GetEnv('APPDATA');
  if Result = '' then
    Result := ExpandConstant('{userappdata}');
  if GetEnv('PROCESSOR_ARCHITEW6432') <> '' then
    StringChangeEx(Result, '\system32\', '\Sysnative\', True);
end;
function InitializeSetup(): Boolean;
begin
  FreshInstall := not FileExists(AddBackslash(GetUserAppDataDir('')) + 'AnyDownload\settings.json');
  Result := True;
end;

function ShouldInstallStartup: Boolean;
begin
  Result := FreshInstall;
end;

function GetLocalDownloadsDir(Param: String): String;
begin
  Result := AddBackslash(GetEnv('USERPROFILE')) + 'Downloads';
end;
