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
  `settings.py`, `tools.py` (ffmpeg/Deno: winget or Homebrew), `categories.py`.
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

## Status (2026-11-28, v1.5.0)
- Windows: built, installed on the user's PC, all tests pass.
- macOS: code ported but NEVER built or run yet. First job on a Mac:
  1. `./build_mac.sh`, then `python ci_smoke.py "dist/Boltly.app/Contents/MacOS/Boltly"`.
  2. Open the app by hand and check: window looks right, menu-bar icon + its menu,
     closing the window hides it, clicking the Dock icon reopens it, ⌘Q quits,
     Settings → Start at login, Install buttons (Homebrew), ⌘F / ⌘L shortcuts.
  3. Untested macOS-only code: `Boltly._install_mac_handlers` (Dock reopen / ⌘Q via
     pyobjc on pywebview's AppDelegate), `tray.run_detached()` on the main thread,
     `plat.extension_dir` (copies the extension to ~/Library/Application Support/Boltly).
- App is ad-hoc signed only: first launch needs right-click → Open (or
  `xattr -dr com.apple.quarantine "/Applications/Boltly.app"`).

## Gotchas learned the hard way
- Hidden WebView pages throttle timers and paint no frames: don't wait on
  setTimeout/requestAnimationFrame before telling Python the UI is ready.
- pywebview with a persistent profile uses fixed port 42001 → we pass a free port.
- On Windows a refused localhost connection takes ~1.5 s: detect a running copy with the
  mutex/lock (`plat.first_instance`), not by pinging the port.
- YouTube progress: total = video + audio sizes known up front; never let it shrink.
- Keep the `X-LiteDM` header and port 47321: older extensions depend on them.
