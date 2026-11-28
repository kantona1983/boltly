# Builds dist\Boltly\Boltly.exe and the installer dist\Boltly-Setup-<version>.exe
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$version = (python -c "from version import VERSION; print(VERSION)").Trim()
$env:LITEDM_VERSION = $version
Write-Host "Building Boltly $version" -ForegroundColor Cyan

python -m pip install -q -r requirements.txt pyinstaller
python assets\make_icons.py
python build_extension.py

python -m PyInstaller --noconfirm --clean --windowed --name Boltly `
  --icon assets\icon.ico `
  --add-data "assets\icon.png;assets" --add-data "assets\icon.ico;assets" --add-data "ui;ui" `
  --collect-all yt_dlp_ejs --copy-metadata yt-dlp --collect-data certifi --hidden-import certifi `
  --exclude-module numpy --exclude-module matplotlib --exclude-module tkinter --exclude-module customtkinter `
  app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
          "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found. Install it: winget install JRSoftware.InnoSetup" }
& $iscc /Q installer.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Write-Host "Done: dist\Boltly-Setup-$version.exe" -ForegroundColor Green
