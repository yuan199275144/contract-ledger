#define ProductName "合同台账"

[Setup]
AppId=ContractLedger.Desktop
AppName={#ProductName}
AppVersion={#ProductVersion}
AppVerName={#ProductName} {#ProductVersion}
DefaultDirName={localappdata}\Programs\ContractLedger
DefaultGroupName={#ProductName}
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=ContractLedger-Setup-{#ProductVersion}-x64
UninstallDisplayIcon={app}\ContractLedger.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
RestartApplications=no
VersionInfoVersion={#ProductVersion}
VersionInfoDescription={#ProductName}安装程序

[Languages]
Name: "zhcn"; MessagesFile: "{#ChineseMessages}"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Remove only program files shipped by the older installer.
#define RetiredFiles FileOpen(SourcePath + "retired-program-files.txt")
#sub RemoveRetired
  #define public RetiredPath FileRead(RetiredFiles)
  #if RetiredPath != ""
Type: files; Name: "{app}\{#RetiredPath}"
  #endif
#endsub
#for {0; !FileEof(RetiredFiles); 0} RemoveRetired
#expr FileClose(RetiredFiles)

[Icons]
Name: "{userprograms}\{#ProductName}"; Filename: "{app}\ContractLedger.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\{#ProductName}"; Filename: "{app}\ContractLedger.exe"; WorkingDir: "{app}"; Tasks: desktopicon
