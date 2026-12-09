; Inno Setup 6 Script untuk Private Dictation (Males Ngetik)
; Output: installer_output\PrivateDictation-Setup.exe
; Sudah mencakup: PrivateDictation.exe + Python runtime + VC++ DLL + 16 CUDA/cuDNN DLL

#define MyAppName "Private Dictation"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Males Ngetik"
#define MyAppURL "https://github.com/eskrimpanila/Males-ngetik"
#define MyAppExeName "PrivateDictation.exe"
#define MyDistDir "dist\PrivateDictation"

[Setup]
AppId={{8E9D5C4A-3B72-4F18-9A61-2C4E7F1B8D03}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
; Install per-user ke %LOCALAPPDATA%\PrivateDictation agar config.json & dictation.log
; selalu bisa ditulis tanpa butuh Run as Administrator / UAC.
PrivilegesRequired=lowest
DefaultDirName={localappdata}\PrivateDictation
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer_output
OutputBaseFilename=PrivateDictation-Setup
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
WizardStyle=modern
Compression=lzma2/fast
LZMANumBlockThreads=4
SolidCompression=no
CloseApplications=yes
CloseApplicationsFilter=PrivateDictation.exe,llama-server.exe
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat shortcut di Desktop"; GroupDescription: "Opsi Tambahan:"
Name: "startupicon"; Description: "Jalankan otomatis saat Windows menyala"; GroupDescription: "Opsi Tambahan:"; Flags: unchecked

[Dirs]
Name: "{app}\llama_bin"
Name: "{app}\models"

[Files]
; Sertakan semua hasil build (EXE, _internal runtime, cuda_dlls) kecuali config/log/model pribadi
Source: "{#MyDistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "config.json,*.log,__pycache__\*,models\*,*.gguf"

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autoprograms}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PrivateDictation"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan {#MyAppName} sekarang (model Whisper otomatis diunduh saat pertama dibuka)"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\dictation.log"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: dirifempty; Name: "{app}\llama_bin"
Type: dirifempty; Name: "{app}\models"
Type: dirifempty; Name: "{app}"

[Code]
procedure StopRunningApp();
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im PrivateDictation.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im llama-server.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(300);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunningApp();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    StopRunningApp();
end;
