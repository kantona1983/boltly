; Boltly installer (Inno Setup 6). Built by build.ps1.
; Same AppId as the old "LiteDM" and "Flash DM" builds, so installing Boltly upgrades them in place.
#define AppVersion GetEnv("LITEDM_VERSION")
#if AppVersion == ""
  #define AppVersion "1.5.0"
#endif

[Setup]
AppId={{7C1B5E1E-4D7B-4E43-9E7B-1D2A6F0C5A11}
AppName=Boltly
AppVersion={#AppVersion}
AppVerName=Boltly {#AppVersion}
AppPublisher=Boltly
DefaultDirName={localappdata}\Programs\Boltly
; older names lived in ...\Programs\LiteDM and ...\Programs\Flash DM: move to the new folder
UsePreviousAppDir=no
DefaultGroupName=Boltly
UsePreviousGroup=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Boltly-Setup-{#AppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\Boltly.exe
UninstallDisplayName=Boltly
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; a running copy is asked to quit by [Code] below (it hides to the tray on a normal close,
; so Windows' "close applications" can't stop it)
CloseApplications=no
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "autostart"; Description: "Start Boltly with Windows (resumes downloads automatically)"; GroupDescription: "Startup:"

[Files]
Source: "dist\Boltly\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "extension\chromium\*"; DestDir: "{app}\extension\chromium"; Flags: ignoreversion recursesubdirs
Source: "extension\firefox\*"; DestDir: "{app}\extension\firefox"; Flags: ignoreversion recursesubdirs

[InstallDelete]
; shortcuts from the LiteDM and Flash DM days
Type: files; Name: "{userdesktop}\LiteDM.lnk"
Type: filesandordirs; Name: "{userprograms}\LiteDM"
Type: files; Name: "{userdesktop}\Flash DM.lnk"
Type: filesandordirs; Name: "{userprograms}\Flash DM"

[Icons]
Name: "{group}\Boltly"; Filename: "{app}\Boltly.exe"
Name: "{group}\Uninstall Boltly"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Boltly"; Filename: "{app}\Boltly.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Boltly"; ValueData: """{app}\Boltly.exe"" --tray"; Tasks: autostart; Flags: uninsdeletevalue

[Run]
Filename: "{app}\Boltly.exe"; Parameters: "--browser-setup"; Description: "Launch Boltly and set up the browser extension"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{7C1B5E1E-4D7B-4E43-9E7B-1D2A6F0C5A11}_is1';
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  Mutexes = 'BoltlyMutex,FlashDMMutex,LiteDMMutex';
var
  WasRunning: Boolean;
  OldDir: String;

{ Ask a running copy (Boltly, Flash DM or LiteDM) to save its downloads and exit. }
function QuitApp(Dir: String): Boolean;
var
  Code, I: Integer;
begin
  Dir := AddBackslash(Dir);
  if CheckForMutexes(Mutexes) then
  begin
    if FileExists(Dir + 'Boltly.exe') then
      Exec(Dir + 'Boltly.exe', '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code)
    else if FileExists(Dir + 'FlashDM.exe') then
      Exec(Dir + 'FlashDM.exe', '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code)
    else if FileExists(Dir + 'LiteDM.exe') then
      Exec(Dir + 'LiteDM.exe', '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code);
  end;
  for I := 1 to 40 do
  begin
    if not CheckForMutexes(Mutexes) then
      Break;
    Sleep(250);
  end;
  Result := not CheckForMutexes(Mutexes);
end;

function InitializeSetup(): Boolean;
begin
  Result := True;
  if not RegQueryStringValue(HKCU, UninstKey, 'InstallLocation', OldDir) then
    OldDir := '';
  WasRunning := CheckForMutexes(Mutexes);
  if WasRunning and not QuitApp(OldDir) then
  begin
    SuppressibleMsgBox('Boltly is still running. Right-click its icon next to the clock, ' +
      'choose Quit, then run Setup again.', mbError, MB_OK, IDOK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  NewDir: String;
begin
  if CurStep = ssInstall then
  begin
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'LiteDM');
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'FlashDM');
    { remove the old LiteDM / Flash DM program folder, but only if it really is one }
    NewDir := AddBackslash(ExpandConstant('{app}'));
    OldDir := AddBackslash(OldDir);
    if (OldDir <> '\') and (CompareText(OldDir, NewDir) <> 0) and
       (FileExists(OldDir + 'LiteDM.exe') or FileExists(OldDir + 'FlashDM.exe')) and
       FileExists(OldDir + 'unins000.exe') then
      DelTree(OldDir, True, True, True);
  end;
  { it was running before the update: start it again in the tray so downloads continue }
  if (CurStep = ssPostInstall) and WasRunning then
    Exec(ExpandConstant('{app}\Boltly.exe'), '--tray', '', SW_SHOWNORMAL, ewNoWait, Code);
end;

function InitializeUninstall(): Boolean;
begin
  Result := QuitApp(ExpandConstant('{app}'));
  if not Result then
    MsgBox('Please quit Boltly (right-click its icon next to the clock) and try again.',
      mbError, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { the app's own "Start with Windows" switch may have written these values }
  if CurUninstallStep = usPostUninstall then
  begin
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'Boltly');
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'FlashDM');
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'LiteDM');
  end;
end;
