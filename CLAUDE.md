# CLAUDE.md — Boltly

Notes for Claude Code. The user speaks Egyptian Arabic; answer in Arabic.

## What this is
Boltly (was "LiteDM" before 1.1): a light download manager for Windows and macOS.
- Multi-connection HTTP downloads with resume (survives closing the app / reboot).
- YouTube videos, MP3 and whole playlists via yt-dlp (needs ffmpeg + Deno/Node).
- Browser extension (Chrome, Edge, Firefox) talks to the app on `127.0.0.1:47321`.
- Lives in the tray (Windows) / menu bar (macOS), optional start at login.
- UI is HTML/CSS/JS in `ui/`, shown with pywebview (WebView2 on Windows, WKWebView on macOS).

## Layout
- `app.py` — entry point, window, tray, JS API (`Api` class) used by `ui/app.js`.
- `plat.py` — EVERYTHING that differs between Windows and macOS (clipboard, open/reveal,
  single instance, autostart, notifications, browsers, data dir). Keep platform code here.
- `engine.py` (downloads/queue/state), `ytdl.py` (yt-dlp), `server.py` (extension API),
  `settings.py`, `tools.py` (ffmpeg/Deno, see v1.7), `categories.py`.
- `ytupdate.py` — downloads newer yt-dlp zipapp (SHA-256 checked) into APP_DIR/ytdlp and loads
  `yt_dlp` from it via a meta_path finder (must run before anything imports yt_dlp).
- `i18n.py` + `ui/i18n.json` — en/ar strings shared by Python (tray, notifications) and the UI.
  UI is RTL in Arabic: use logical CSS (inset-inline-*, margin-inline-*), wrap numbers+units
  with `iso()` in app.js. Python toasts are sent as [kind, key, params], translated in JS.
- `engine.py` has `LIMITER` (global speed limit) and dynamic segment splitting in `_segmented`.
- Queues: Task.queue "main"/"scheduled"; Manager.hold_scheduled (schedule window closed) and
  t.requeue (stopped by the schedule -> back to queued). App._schedule_loop applies the schedule,
  the time-based speed limit and the once-only sleep/shutdown (plat.power) with POWER_DELAY warning.
- Every add goes through Boltly.request_add (duplicate check -> dups dialog in the UI).
- Expired links: engine raises LinkExpired on 401/403/404/410 -> error_code "expired";
  Manager.refresh_link swaps the URL if the size matches; browser downloads are matched to
  waiting tasks by file name (Boltly._match_refresh).
- ytdl.video_info feeds the "Choose quality" dialog; build_format picks MP4 (H.264 first)/WebM/MP3/M4A.
- extension/src/social.js: button on videos on Facebook/Instagram/TikTok/X (sends the post link).
- v1.4: `logs.py` (log + report zip, scrubs cookies/query strings), `updater.py` (self-update from
  GitHub Releases; UPDATE_REPO in version.py, FLASHDM_UPDATE_API overrides for tests), `stats.py`,
  plat.TaskbarProgress (ITaskbarList3 via ctypes / Dock badge), export/import in Api,
  ui/ask.html + ask.js (second pywebview window for browser downloads, cfg ask_browser),
  extension links.html/links.js + /add_batch, extension/safari + build_safari.sh, welcome sheet.
- Engine reserves file names under _NAME_LOCK (two downloads with the same name at once).
- `extension/src/` → `build_extension.py` → `extension/chromium`, `extension/firefox`.
- `assets/make_icons.py` makes icon.png/.ico/.icns + `ui/logo.png`.

## Commands
- Run from source: `python app.py` (add `--tray` to start hidden).
- Windows build + installer: `./build.ps1` → `dist/Boltly-Setup-<ver>.exe` (Inno Setup 6).
- macOS build: `./build_mac.sh` → `dist/Boltly.app` + `dist/Boltly-<ver>-mac-<arch>.dmg`.
- Smoke test a build: `python ci_smoke.py "<path to built executable>"`
  (macOS: `"dist/Boltly.app/Contents/MacOS/Boltly"`).
- Test with throw-away data: set `LITEDM_HOME=<folder>`; startup timings: `FLASHDM_TRACE=<file>`.
- CI: `.github/workflows/build.yml` builds + smoke-tests mac (arm64, intel) and Windows.

## v1.5 (Boltly): rename + redesign
- Renamed Flash DM -> Boltly (1.5.0). Old data dirs (%APPDATA%\FlashDM, \LiteDM) are moved by
  engine.py via plat.old_app_data_dirs(); old Run values, LaunchAgent, default folder migrated.
  Installer keeps the same AppId, checks BoltlyMutex/FlashDMMutex/LiteDMMutex, deletes the old
  program folder. `app.FlashDM` is kept as an alias of `app.Boltly` (test scripts use it).
- UI: list has column header (.list-head) and row cells .c-size/.c-prog(.bar+.pct)/.c-speed;
  below 1180px the speed moves into .meta .m-speed. Status bar (speed, spark, active, free disk
  from Api.state()["disk"], ext-card). Settings sheet has side tabs (#set-nav, .set-tab, setTab()).
  Paste button calls Api.paste().

## Status (2026-11-28, v1.5.3)
- Public repo: github.com/kantona1983/boltly (UPDATE_REPO set). Releasing = bump `version.py`,
  add a `## x.y.z` section to CHANGELOG.md (it becomes the release notes), commit, `git tag vX.Y.Z`,
  push main + tag. CI builds Windows + both Macs, smoke-tests them and publishes the release.
  `git push` needs the user's browser sign-in: run it with run_in_terminal (visible terminal),
  not the Bash/PowerShell tools (no prompt there).
- Windows: built, installed on the user's PC, all tests pass.
- macOS: confirmed on the user's real Mac (1.5.3): opens, menu-bar icon shows, TikTok downloads.
  Fixed on the way: no CA certificates in the bundle (plat.setup_ssl -> certifi via SSL_CERT_FILE;
  GitHub's Mac runners have them anyway, so CI can't catch that), TikTok needs curl_cffi
  (requirements: yt-dlp[default,curl-cffi]), pystray showed the menu-bar icon off the main
  thread (now visible=True on the main thread; AppKit calls go through plat.mac_main), Dock icon
  hidden while the window is hidden (plat.mac_dock).
- ci_smoke.py also runs `Boltly --selftest-https` (urllib, yt-dlp, yt-dlp impersonate) and on
  macOS fails if the trace lacks "menu-bar icon shown".
- Not tried yet on the Mac: Start at login, Install buttons (Homebrew), ⌘Q from the menu,
  Safari extension.
- App is ad-hoc signed only: first launch needs System Settings → Privacy & Security → Open Anyway,
  or `xattr -dr com.apple.quarantine "/Applications/Boltly.app"`. Windows shows SmartScreen
  ("More info → Run anyway"). Real fix = paid code-signing (Apple Developer ID + notarization).

## v1.7: ffmpeg / Deno without asking the user
- tools.py keeps Boltly's own copies in TOOLS_DIR (%LOCALAPPDATA%\Boltly\tools, macOS
  ~/Library/Application Support/Boltly/tools; BOLTLY_TOOLS_DIR overrides for tests), one folder per
  tool with a `.sha` file naming the build. Own copies are found first, then PATH/winget/Homebrew.
- Sources: Windows ffmpeg = gyan.dev essentials .7z, macOS ffmpeg + ffprobe = ffmpeg.martin-riedl.de
  (newest release id read from /info/history/macos/<arch>/release), Deno = GitHub latest release zip.
  Every download is checked against the published SHA-256 and unpacked with the system bsdtar
  (Windows: System32\tar.exe, which reads 7z; Git's tar can't).
- installer.iss downloads missing ones on wpReady (CreateDownloadPage, ArchiveExtraction=full,
  [Files] external+extractarchive with Check: GotTool) and writes the .sha files; `/forcetools=1`
  forces it (tests). A failed download never stops the install.
- app._tools_loop: 3 s after start downloads missing tools (macOS first run, Windows without
  internet), then weekly checks own copies (tools.has_update) and updates quietly. Progress in
  state()["tools"] -> status bar #sb-tools. BOLTLY_NO_TOOLS=1 turns the loop off.
- CI (mac jobs) runs tools.install for both tools for real.

## Gotchas learned the hard way
- Hidden WebView pages throttle timers and paint no frames: don't wait on
  setTimeout/requestAnimationFrame before telling Python the UI is ready.
- pywebview with a persistent profile uses fixed port 42001 → we pass a free port.
- On Windows a refused localhost connection takes ~1.5 s: detect a running copy with the
  mutex/lock (`plat.first_instance`), not by pinging the port.
- YouTube progress: total = video + audio sizes known up front; never let it shrink.
- Keep the `X-LiteDM` header and port 47321: older extensions depend on them.
