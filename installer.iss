; Boltly installer (Inno Setup 6.7+). Built by build.ps1.
; Same AppId as the old "LiteDM" and "Flash DM" builds, so installing Boltly upgrades them in place.
; Looks: Windows 11 style that follows the system's light / dark mode, Boltly's own pictures
; (assets/installer, made by assets/make_installer_images.py), English or Arabic picked from
; the Windows language.
#define AppVersion GetEnv("LITEDM_VERSION")
#if AppVersion == ""
  #define AppVersion "1.6.2"
#endif
#define AppURL "https://github.com/kantona1983/boltly"

[Setup]
AppId={{7C1B5E1E-4D7B-4E43-9E7B-1D2A6F0C5A11}
AppName=Boltly
AppVersion={#AppVersion}
AppVerName=Boltly {#AppVersion}
AppPublisher=Boltly
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases/latest
AppCopyright=© 2026 Boltly
AppComments=Fast download manager: files, YouTube and 1800+ video sites
; the details shown in the file's Properties and in Windows "Installed apps"
VersionInfoVersion={#AppVersion}
VersionInfoProductName=Boltly
VersionInfoProductVersion={#AppVersion}
VersionInfoDescription=Boltly Setup
VersionInfoCompany=Boltly
VersionInfoCopyright=© 2026 Boltly
DefaultDirName={localappdata}\Programs\Boltly
; older names lived in ...\Programs\LiteDM and ...\Programs\Flash DM: move to the new folder
UsePreviousAppDir=no
; updating over the old version is the normal case: don't ask "the folder exists, install anyway?"
DirExistsWarning=no
DefaultGroupName=Boltly
UsePreviousGroup=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Boltly-Setup-{#AppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\Boltly.exe
UninstallDisplayName=Boltly
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern dynamic windows11
WizardImageFile=assets\installer\side-100.png,assets\installer\side-125.png,assets\installer\side-150.png,assets\installer\side-175.png,assets\installer\side-200.png,assets\installer\side-250.png
WizardSmallImageFile=assets\installer\small-100.png,assets\installer\small-125.png,assets\installer\small-150.png,assets\installer\small-175.png,assets\installer\small-200.png,assets\installer\small-250.png
; English or Arabic, from the Windows display language, without asking
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
; a running copy is asked to quit by [Code] below (it hides to the tray on a normal close,
; so Windows' "close applications" can't stop it)
CloseApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; ffmpeg comes as .7z, Deno as .zip (downloaded during setup only if they're missing)
ArchiveExtraction=full

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ar"; MessagesFile: "compiler:Languages\Arabic.isl"

[CustomMessages]
en.Shortcuts=Shortcuts:
ar.Shortcuts=الاختصارات:
en.Startup=Startup:
ar.Startup=التشغيل:
en.DesktopIcon=Create a desktop shortcut
ar.DesktopIcon=عمل اختصار على سطح المكتب
en.AutoStart=Start Boltly with Windows (resumes downloads automatically)
ar.AutoStart=تشغيل Boltly مع ويندوز (يكمّل التحميلات لوحده)
en.LaunchApp=Open Boltly and set up the browser extension
ar.LaunchApp=افتح Boltly وجهّز إضافة المتصفح
en.UninstallApp=Uninstall Boltly
ar.UninstallApp=إزالة Boltly
en.StillRunning=Boltly is still running. Right-click its icon next to the clock, choose Quit, then run Setup again.
ar.StillRunning=Boltly لسه شغال. دوس كليك يمين على أيقونته جنب الساعة واختار خروج، وبعدين شغّل التسطيب تاني.
en.QuitFirst=Please quit Boltly (right-click its icon next to the clock) and try again.
ar.QuitFirst=من فضلك اقفل Boltly (كليك يمين على أيقونته جنب الساعة) وحاول تاني.
en.DeleteData=Also delete your Boltly settings and download list?%n%nYour downloaded files are not touched either way.
ar.DeleteData=تمسح كمان إعدادات Boltly وقائمة التحميلات؟%n%nالملفات اللي نزّلتها مش هتتمسح في الحالتين.
en.ToolsTitle=Getting the video tools
ar.ToolsTitle=تحميل أدوات الفيديو
en.ToolsDesc=Boltly needs ffmpeg and Deno for videos and MP3. They are downloaded from their official sites and checked.
ar.ToolsDesc=Boltly محتاج ffmpeg و Deno للفيديوهات والـ MP3. بيتحمّلوا من مواقعهم الرسمية ويتأكّد إنهم سليمين.
en.ToolsFailed=The video tools couldn't be downloaded now (%1).%n%nBoltly will be installed anyway and will download them by itself the next time it starts with internet.
ar.ToolsFailed=معرفناش ننزّل أدوات الفيديو دلوقتي (%1).%n%nBoltly هيتسطّب عادي، وهينزّلهم لوحده أول ما يفتح والنت شغال.

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:Shortcuts}"
Name: "autostart"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:Startup}"

[Files]
Source: "dist\Boltly\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "extension\chromium\*"; DestDir: "{app}\extension\chromium"; Flags: ignoreversion recursesubdirs
Source: "extension\firefox\*"; DestDir: "{app}\extension\firefox"; Flags: ignoreversion recursesubdirs
; ffmpeg and Deno, downloaded by [Code] below only if this PC doesn't have them yet; Boltly keeps
; them up to date afterwards (tools.py uses the same folder)
Source: "{tmp}\ffmpeg.7z"; DestDir: "{localappdata}\Boltly\tools\ffmpeg"; Check: GotTool('ffmpeg'); \
  Flags: external extractarchive recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
Source: "{tmp}\deno.zip"; DestDir: "{localappdata}\Boltly\tools\deno"; Check: GotTool('deno'); \
  Flags: external extractarchive recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist

[UninstallDelete]
; Boltly's own copies of ffmpeg / Deno (not ones installed some other way)
Type: filesandordirs; Name: "{localappdata}\Boltly\tools"
Type: dirifempty; Name: "{localappdata}\Boltly"

[InstallDelete]
; shortcuts from the LiteDM and Flash DM days
Type: files; Name: "{userdesktop}\LiteDM.lnk"
Type: filesandordirs; Name: "{userprograms}\LiteDM"
Type: files; Name: "{userdesktop}\Flash DM.lnk"
Type: filesandordirs; Name: "{userprograms}\Flash DM"

[Icons]
Name: "{group}\Boltly"; Filename: "{app}\Boltly.exe"; Comment: "Fast download manager"
Name: "{group}\{cm:UninstallApp}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Boltly"; Filename: "{app}\Boltly.exe"; Comment: "Fast download manager"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Boltly"; ValueData: """{app}\Boltly.exe"" --tray"; Tasks: autostart; Flags: uninsdeletevalue

[Run]
Filename: "{app}\Boltly.exe"; Parameters: "--browser-setup"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[Code]
const
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{7C1B5E1E-4D7B-4E43-9E7B-1D2A6F0C5A11}_is1';
  RunKey = 'Software\Microsoft\Windows\CurrentVersion\Run';
  Mutexes = 'BoltlyMutex,FlashDMMutex,LiteDMMutex';
  FfmpegUrl = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.7z';
  DenoUrl = 'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip';
var
  WasRunning: Boolean;
  OldDir: String;
  DownloadPage: TDownloadWizardPage;
  NeedFfmpeg, NeedDeno, HaveFfmpeg, HaveDeno: Boolean;
  FfmpegSha, DenoSha: String;

function ToolsDir(): String;
begin
  Result := ExpandConstant('{localappdata}\Boltly\tools');
end;

{ already on this PC? (PATH, winget's links, or Boltly's own copy) }
function OnPC(Exe, Tool: String): Boolean;
begin
  Result := (FileSearch(Exe, GetEnv('PATH')) <> '') or
            FileExists(ExpandConstant('{localappdata}\Microsoft\WinGet\Links\') + Exe) or
            FileExists(ToolsDir() + '\' + Tool + '\.sha');
end;

{ the first 64-character hex run in a .sha256 file (formats differ between sites) }
function ShaIn(FileName: String): String;
var
  S: AnsiString;
  Run: String;
  I: Integer;
  C: Char;
begin
  Result := '';
  if not LoadStringFromFile(FileName, S) then
    Exit;
  Run := '';
  for I := 1 to Length(S) do
  begin
    C := Chr(Ord(S[I]));
    if ((C >= '0') and (C <= '9')) or ((C >= 'a') and (C <= 'f')) or ((C >= 'A') and (C <= 'F')) then
    begin
      Run := Run + C;
      if Length(Run) = 64 then
      begin
        Result := Lowercase(Run);
        Exit;
      end;
    end
    else
      Run := '';
  end;
end;

function PublishedSha(Url, Name: String): String;
begin
  DownloadTemporaryFile(Url, Name, '', nil);
  Result := ShaIn(ExpandConstant('{tmp}\') + Name);
  if Result = '' then
    RaiseException('no checksum for ' + Name);
end;

function GotTool(Tool: String): Boolean;
begin
  if Tool = 'ffmpeg' then
    Result := HaveFfmpeg
  else
    Result := HaveDeno;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(CustomMessage('ToolsTitle'), CustomMessage('ToolsDesc'), nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID <> wpReady then
    Exit;
  { /forcetools=1 (tests): download them even if the PC has them }
  NeedFfmpeg := not OnPC('ffmpeg.exe', 'ffmpeg') or (ExpandConstant('{param:forcetools|0}') = '1');
  NeedDeno := not (OnPC('deno.exe', 'deno') or (FileSearch('node.exe', GetEnv('PATH')) <> '')) or
              (ExpandConstant('{param:forcetools|0}') = '1');
  HaveFfmpeg := False;
  HaveDeno := False;
  if not (NeedFfmpeg or NeedDeno) then
    Exit;
  DownloadPage.Clear;
  DownloadPage.Show;
  try
    try
      if NeedFfmpeg then
      begin
        FfmpegSha := PublishedSha(FfmpegUrl + '.sha256', 'ffmpeg.sha256');
        DownloadPage.Add(FfmpegUrl, 'ffmpeg.7z', FfmpegSha);
      end;
      if NeedDeno then
      begin
        DenoSha := PublishedSha(DenoUrl + '.sha256sum', 'deno.sha256');
        DownloadPage.Add(DenoUrl, 'deno.zip', DenoSha);
      end;
      DownloadPage.Download;
      HaveFfmpeg := NeedFfmpeg;
      HaveDeno := NeedDeno;
    except
      { no internet, a site down, the user pressed Cancel: install Boltly anyway, it gets the
        tools by itself when it starts }
      if not DownloadPage.AbortedByUser then
        SuppressibleMsgBox(FmtMessage(CustomMessage('ToolsFailed'), [GetExceptionMessage]),
                           mbInformation, MB_OK, IDOK);
    end;
  finally
    DownloadPage.Hide;
  end;
end;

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
    SuppressibleMsgBox(CustomMessage('StillRunning'), mbError, MB_OK, IDOK);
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
  { which build of each tool this is, so Boltly's weekly check knows when there's a newer one }
  if CurStep = ssPostInstall then
  begin
    if HaveFfmpeg then
      SaveStringToFile(ToolsDir() + '\ffmpeg\.sha', FfmpegSha, False);
    if HaveDeno then
      SaveStringToFile(ToolsDir() + '\deno\.sha', DenoSha, False);
  end;
  { it was running before the update: start it again in the tray so downloads continue }
  if (CurStep = ssPostInstall) and WasRunning then
    Exec(ExpandConstant('{app}\Boltly.exe'), '--tray', '', SW_SHOWNORMAL, ewNoWait, Code);
end;

function InitializeUninstall(): Boolean;
begin
  Result := QuitApp(ExpandConstant('{app}'));
  if not Result then
    MsgBox(CustomMessage('QuitFirst'), mbError, MB_OK);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { the app's own "Start with Windows" switch may have written these values }
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'Boltly');
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'FlashDM');
    RegDeleteValue(HKEY_CURRENT_USER, RunKey, 'LiteDM');
    { settings, download list, statistics, browser cache: keep them unless asked (an
      uninstall before reinstalling shouldn't lose them). Never in a silent uninstall. }
    DataDir := ExpandConstant('{userappdata}\Boltly');
    if DirExists(DataDir) and not UninstallSilent() then
      if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);
  end;
end;
