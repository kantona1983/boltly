"""Boltly - a fast download manager: resume, YouTube & playlists, browser integration, tray.

The window is an HTML/CSS interface (ui/) shown in WebView2 (Windows) or WKWebView (macOS);
this file is the Python side that the interface calls through `window.pywebview.api`.
Everything that differs between Windows and macOS lives in plat.py.
"""
import ctypes
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.parse

_T0 = time.time()


def _trace(label):
    """FLASHDM_TRACE=<file>: append startup timings (ms since the process started)."""
    path = os.environ.get("FLASHDM_TRACE")
    if not path:
        return
    start = _T0
    if sys.platform == "win32":
        k32 = ctypes.windll.kernel32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        k32.GetProcessTimes.argtypes = [ctypes.c_void_p] + [ctypes.c_void_p] * 4
        ft = (ctypes.c_ulonglong * 4)()
        k32.GetProcessTimes(k32.GetCurrentProcess(), *(ctypes.addressof(ft) + 8 * i for i in range(4)))
        start = ft[0] / 1e7 - 11644473600   # FILETIME -> unix time
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"{(time.time() - start) * 1000:8.0f} ms  {label}\n")


_trace("python started")
for _s in ("stdout", "stderr"):  # windowed app has no console
    if getattr(sys, _s) is None:
        setattr(sys, _s, open(os.devnull, "w", encoding="utf-8"))

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
    RES = getattr(sys, "_MEIPASS", BASE)
else:
    BASE = RES = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, BASE)

import plat  # noqa: E402

plat.setup_ssl()      # macOS: trusted certificates for HTTPS (before anything opens a connection)

import ytupdate  # noqa: E402

ytupdate.activate()   # use a newer downloaded yt-dlp if there is one (before anything imports it)

import i18n  # noqa: E402
import logs  # noqa: E402
import server  # noqa: E402
import stats as statsmod  # noqa: E402
import updater  # noqa: E402
import settings as st  # noqa: E402
import tools  # noqa: E402
import ytdl  # noqa: E402
from categories import category  # noqa: E402
import engine  # noqa: E402
from engine import (APP_DIR, DONE, ERROR, LIMITER, PAUSED, QUEUED, RUNNING, Manager,  # noqa: E402
                    fmt_size, is_youtube)
from version import VERSION  # noqa: E402

_trace("modules imported")

UI_INDEX = os.path.join(RES, "ui", "index.html")
UI_ASK = os.path.join(RES, "ui", "ask.html")
UI_CARD = os.path.join(RES, "ui", "card.html")
ICON_PNG = os.path.join(RES, "assets", "icon.png")
ICON_ICO = os.path.join(RES, "assets", "icon.ico")
# Windows: the installer puts the extension next to Boltly.exe.
# macOS: it's bundled inside Boltly.app (plat.extension_dir copies it somewhere reachable).
EXT_DIR = os.path.join(RES if plat.IS_MAC else BASE, "extension")

# Windows title-bar colours matching the sidebar (COLORREF = 0x00BBGGRR)
TITLEBAR = {"dark": (0x1B1310, 0xF4EEEC), "light": (0xFDFBFB, 0x241814)}


def is_dark(theme):
    return plat.system_dark() if theme == "System" else theme != "Light"


def style_titlebar(hwnd, dark):
    """Windows: dark/light title bar coloured like the sidebar, so the window looks seamless."""
    from ctypes import wintypes
    dwm = ctypes.windll.dwmapi
    caption, text = TITLEBAR["dark" if dark else "light"]
    for attr, val in ((20, int(dark)), (35, caption), (34, caption), (36, text)):
        v = ctypes.c_int(val)
        dwm.DwmSetWindowAttribute(wintypes.HWND(hwnd), attr, ctypes.byref(v), 4)


# ---------------------------------------------------------------- API used by the interface
class Api:
    """Every public method here can be called from JavaScript (returns a Promise there)."""

    def __init__(self, app):
        self._app = app

    def boot(self):
        a = self._app
        ext = plat.extension_dir(EXT_DIR)
        return {"version": VERSION, "qualities": list(ytdl.QUALITIES),
                "platform": "mac" if plat.IS_MAC else "win", "lang": i18n.current,
                "chromium": os.path.join(ext, "chromium"),
                "firefox": os.path.join(ext, "firefox"),
                "open": "browser" if "--browser-setup" in sys.argv and not a.boot_used else "",
                "welcome": not a.cfg["welcomed"], "update_repo": bool(updater.api_url()),
                # settings without the (slower) tool checks; those load when Settings opens
                "settings": dict(a.cfg), "state": self.state()}

    def window_ready(self):
        self._app.on_ui_ready()
        return True

    def state(self):
        a = self._app
        out = []
        speed = 0.0
        for t in list(a.mgr.tasks):
            status = {RUNNING: "downloading", QUEUED: "queued", PAUSED: "paused",
                      DONE: "done", ERROR: "error"}.get(t.status, t.status)
            if t.status == RUNNING:
                speed += t.speed
            out.append({"id": t.id, "title": t.title or os.path.basename(t.filename) or t.url,
                        "url": t.url, "kind": t.kind, "quality": t.quality, "status": status,
                        "size": t.size, "downloaded": t.downloaded,
                        "speed": t.speed if t.status == RUNNING else 0,
                        "error": t.error, "thumb": t.thumb, "resumable": t.resumable,
                        "finished": t.finished, "cat": category(t), "queue": t.queue,
                        "code": t.error_code, "hash_ok": t.hash_ok, "container": t.container,
                        "kind_http": t.kind == "http", "start_at": t.start_at,
                        "phase": t.phase if t.status == RUNNING else ""})
        toasts, a.toasts = a.toasts, []
        clip, a.pending_clip = a.pending_clip, ""
        opened, a.pending_open = a.pending_open, ""
        choose, a.pending_choose = a.pending_choose, ""
        power = None
        if a.power_at:
            power = {"action": a.power_action, "left": max(0, int(a.power_at - time.time()))}
        return {"tasks": out, "speed": speed, "ext": time.time() - a.last_ext_ping < 150,
                "toasts": toasts, "clip": clip, "open": opened,
                # what the card can show at once, before yt-dlp has read the sizes
                "choose": {"url": choose, "title": (a.choose_info.get(choose) or {}).get("title", ""),
                           "thumb": (a.choose_info.get(choose) or {}).get("poster") or engine.youtube_thumb(choose)}
                if choose else "",
                "dups": [dict(token=k, **v["show"]) for k, v in a.dups.items()],
                "power": power, "hold": a.mgr.hold_scheduled, "limit": LIMITER.rate,
                "when_done": a.cfg["when_done"], "update": updater.ready(), "disk": self._disk_free(),
                "tools": a.tools_job}

    _disk = (0.0, None)

    def _disk_free(self):
        """Free space where downloads go (checked every 5 s at most; the UI polls twice a second)."""
        at, free = self._disk
        if time.time() - at > 5:
            free = None
            d = self._app.cfg["download_dir"]
            while d and not os.path.isdir(d):          # folder not made yet: use the nearest parent
                parent = os.path.dirname(d)
                d = "" if parent == d else parent
            try:
                free = shutil.disk_usage(d).free if d else None
            except OSError:
                pass
            self._disk = (time.time(), free)
        return free

    def paste(self):
        return (plat.clipboard_get() or "").strip()

    def get_settings(self):
        a = self._app
        js = tools.find_js_runtimes()
        return dict(a.cfg, autostart=st.get_autostart(), ytdlp=ytupdate.active_version(),
                    tools={"ffmpeg": bool(tools.find_ffmpeg()), "js": ", ".join(js) if js else ""})

    def set_setting(self, key, value):
        a = self._app
        if key == "autostart":
            try:
                st.set_autostart(bool(value))
            except OSError as e:
                a.toast("toast.autostart.err", "err", e=e)
            return True
        if key not in st.DEFAULTS:
            return False
        a.cfg[key] = value
        a.cfg.save()
        if key in ("max_parallel", "connections"):
            a.mgr.max_parallel, a.mgr.connections = a.cfg["max_parallel"], a.cfg["connections"]
        if key == "theme":
            a.apply_titlebar()
        if key.startswith(("speed_limit", "schedule_", "limit_rule_")):
            a.apply_schedule()
        if key in ("proxy_mode", "proxy_url"):
            engine.set_proxy(a.cfg["proxy_mode"], a.cfg["proxy_url"])
        if key == "embed_meta":
            ytdl.EMBED_META["on"] = bool(value)
        if key == "sort_folders":
            a.mgr.sort_folders = bool(value)
        if key == "language":
            i18n.set_language(value)
            a.refresh_tray_menu()
            return i18n.current
        return True

    def update_ytdlp(self):
        status, version, msg = ytupdate.check_and_update(force=True)
        return {"status": status, "version": version, "msg": msg}

    def add(self, url, quality=None, playlist=True, opts=None):
        o = dict(opts or {})
        if "container" in o:                      # from the "Choose quality" card: it's a video
            info = self._app.choose_info.pop(url, None) or {}
            if info.get("direct"):                # yt-dlp couldn't read it: save the page's file
                name = engine.safe_name(info.get("title") or "video")
                return self._app.request_add({"url": info["src"], "kind": "http", "headers": info["src_headers"],
                                              "name_hint": name if name.lower().endswith(".mp4") else name + ".mp4",
                                              "title": info.get("title") or "", "queue": o.get("queue"),
                                              "start_at": o.get("start_at") or 0})
            o["kind"] = "yt"
            o["headers"] = info.get("headers") or {}
            if info.get("stream"):                # the page's stream: download that, named after the page
                return self._app.request_add({"url": info["stream"], "quality": quality, "playlist": False,
                                              **o, "headers": info["stream_headers"],
                                              "title": info.get("title") or "", "force": True})
        return self._app.request_add({"url": url, "quality": quality, "playlist": bool(playlist), **o})

    def video_info(self, url):
        return self._app.video_info(url)

    # the "choose videos" box for a playlist link (whole playlist switched off)
    def playlist_items(self, url):
        try:
            return {"ok": True, **ytdl.playlist_items(url)}
        except Exception as e:  # noqa: BLE001
            code, msg = ytdl.friendly_error(e)
            return {"ok": False, "code": code, "msg": msg[:300]}

    def add_picked(self, items, quality, playlist_title="", opts=None):
        """The videos ticked in the box, into one folder named after the playlist."""
        a = self._app
        o = dict(opts or {})
        audio = (quality or "") in ytdl.AUDIO
        folder = os.path.join(a._dest("music" if audio else "video"), engine.safe_name(playlist_title)) \
            if playlist_title else None
        n = 0
        for it in items or []:
            url = str(it.get("url") or "")
            if not url.startswith(("http://", "https://")):
                continue
            a.request_add({"url": url, "quality": quality, "playlist": False, "kind": "yt",
                           "title": str(it.get("title") or "")[:300], "dest_dir": folder,
                           "queue": o.get("queue"), "skip_dups": True})
            n += 1
        a.toast("toast.picked", "ok", n=n, title=playlist_title or "")
        return n

    # the small "Choose quality" window
    def card_next(self):
        return self._app.card_req

    def card_download(self, url, quality, opts=None):
        r = self.add(url, quality, False, opts)
        self._app.card_close(delay=1.2)          # shows "Added to Boltly" for a moment
        return r

    def card_close(self):
        self._app.card_close()
        return True

    def prefetch(self, url):
        """A link pasted in the box with "Choose quality" selected: start reading it now."""
        if url.startswith(("http://", "https://")):
            self._app.prefetch(url, (self._app.choose_info.get(url) or {}).get("headers"))
        return True

    def resolve_dup(self, token, choice):
        """Duplicate dialog: 'again' downloads it anyway, 'open' shows the old one."""
        a = self._app
        req = a.dups.pop(token, None)
        if not req:
            return False
        if choice == "again":
            a.request_add(dict(req["req"], force=True))
        elif choice == "open":
            t = a.task(req["show"]["existing"])
            if t:
                self.action(t.id, "open" if t.status == DONE else "folder")
        return True

    def reorder(self, ids):
        self._app.mgr.reorder(ids)
        return True

    def move(self, ids, where):
        m = self._app.mgr
        order = [t.id for t in m.tasks]
        rest = [i for i in order if i not in ids]
        m.reorder(list(ids) + rest if where == "top" else rest + list(ids))
        return True

    def set_queue(self, ids, queue):
        a = self._app
        for t in [x for x in (a.task(i) for i in ids) if x]:
            a.mgr.set_queue(t, queue)
        a.mgr.save()
        return True

    def refresh_link(self, task_id, url):
        a = self._app
        t = a.task(task_id)
        if not t:
            return "gone"
        url = (url or "").strip()
        if not url.startswith(("http://", "https://")):
            return "url"
        return a.mgr.refresh_link(t, url)

    def open_source(self, task_id):
        """Open the page the download came from, and wait for the browser to send it again."""
        a = self._app
        t = a.task(task_id)
        if not t:
            return False
        page = (t.headers or {}).get("Referer") or t.url
        t.awaiting_link = time.time()
        import webbrowser
        webbrowser.open(page)
        return bool(page)

    def hashes(self, task_id):
        """MD5 / SHA-1 / SHA-256 of a finished file, in one pass."""
        import hashlib
        t = self._app.task(task_id)
        if not t or not t.filename or not os.path.exists(t.filename):
            return None
        hs = {n: hashlib.new(n) for n in ("md5", "sha1", "sha256")}
        with open(t.filename, "rb") as f:
            while True:
                b = f.read(4 * 1024 * 1024)
                if not b:
                    break
                for h in hs.values():
                    h.update(b)
        return {n: h.hexdigest() for n, h in hs.items()}

    def set_expected_hash(self, task_id, value):
        t = self._app.task(task_id)
        if t:
            t.expected_hash = (value or "").strip().lower()
            t.hash_ok = None
            self._app.mgr.save()
            # already finished (a small file can finish before the checksum is typed in): check it now
            if t.status == DONE and t.expected_hash and t.filename and os.path.exists(t.filename):
                algo = engine.guess_algo(t.expected_hash)
                if algo:
                    def check(want=t.expected_hash):
                        ok = engine.file_hash(t.filename, algo) == want
                        if t.expected_hash == want:            # not changed again meanwhile
                            t.hash_ok = ok
                            self._app.mgr.save()
                    threading.Thread(target=check, daemon=True).start()
        return True

    def cancel_power(self):
        self._app.cancel_power()
        return True

    # ----- statistics
    def stats(self):
        return self._app.stats.summary()

    # ----- errors log / report a problem
    def log_js(self, msg):
        logs.error("UI: %s", str(msg)[:2000])
        return True

    def log_tail(self):
        return logs.tail(150)

    def make_report(self, description):
        a = self._app
        where = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(where):
            where = a.cfg["download_dir"]
        path = logs.make_report(where, VERSION, description, a.cfg, list(a.mgr.tasks))
        plat.reveal(path)
        return path

    def open_issue(self, description):
        """Open a new GitHub issue page (the user attaches the report zip and sends it)."""
        from version import UPDATE_REPO
        if not UPDATE_REPO:
            return False
        import urllib.parse
        import webbrowser
        body = f"{description}\n\n---\nBoltly {VERSION} · {sys.platform}\n(Please attach the Boltly-report zip.)"
        webbrowser.open(f"https://github.com/{UPDATE_REPO}/issues/new?" +
                        urllib.parse.urlencode({"title": description[:80] or "Problem report", "body": body}))
        return True

    # ----- updates of Boltly itself
    def app_update_check(self):
        status, version, msg = updater.check_and_download(force=True)
        return {"status": status, "version": version, "msg": msg, "current": VERSION}

    def app_update_install(self):
        u = updater.ready()
        if not u:
            return False
        logs.info("Installing update %s", u["version"])
        a = self._app
        a.mgr.shutdown()                 # save the list first; the installer closes the app
        updater.install(u)
        if plat.IS_MAC:
            threading.Timer(1.0, a.quit).start()
        return True

    # ----- export / import
    def export_data(self):
        import webview
        a = self._app
        name = time.strftime("Boltly-backup-%Y-%m-%d.json")
        r = a.window.create_file_dialog(webview.FileDialog.SAVE, directory=os.path.expanduser("~"),
                                        save_filename=name, file_types=("Boltly backup (*.json)",))
        if not r:
            return None
        path = r[0] if isinstance(r, (list, tuple)) else r
        tasks = []
        for t in list(a.mgr.tasks):
            d = t.to_dict()
            d["headers"] = {}            # never export cookies
            tasks.append(d)
        data = {"app": "Boltly", "version": VERSION, "exported": time.time(),
                "settings": {k: v for k, v in a.cfg.items() if k != "welcomed"},
                "tasks": tasks, "stats": a.stats.export()}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        return path

    def import_data(self):
        import webview
        a = self._app
        r = a.window.create_file_dialog(webview.FileDialog.OPEN, directory=os.path.expanduser("~"),
                                        file_types=("Boltly backup (*.json)", "All files (*.*)"))
        if not r:
            return None
        path = r[0] if isinstance(r, (list, tuple)) else r
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if data.get("app") != "Boltly":
                return {"ok": False, "msg": "not a Boltly backup"}
        except (OSError, ValueError) as e:
            return {"ok": False, "msg": str(e)[:200]}
        return {"ok": True, **a.import_backup(data)}

    # ----- welcome screen
    def welcome_done(self):
        a = self._app
        a.cfg["welcomed"] = True
        a.cfg.save()
        return True

    # ----- the small "download this file?" window
    def ask_next(self):
        return self._app.ask_next()

    def ask_answer(self, token, action, name="", folder=""):
        return self._app.ask_answer(token, action, name, folder)

    def ask_pick_folder(self, current):
        import webview
        w = self._app.ask_win or self._app.window
        r = w.create_file_dialog(webview.FileDialog.FOLDER, directory=current or self._app.cfg["download_dir"])
        if not r:
            return None
        return os.path.normpath(r[0] if isinstance(r, (list, tuple)) else r)

    def action(self, task_id, action):
        a = self._app
        t = a.task(task_id)
        if not t:
            return False
        if action == "pause":
            a.mgr.pause(t)
        elif action == "resume":
            a.mgr.resume(t)
        elif action == "open":
            if t.filename and os.path.exists(t.filename):
                plat.open_file(t.filename)
            else:
                a.show_in_folder(t)
        elif action == "folder":
            a.show_in_folder(t)
        return True

    def bulk(self, ids, action):
        a = self._app
        ts = list(a.mgr.tasks) if ids is None else [x for x in (a.task(i) for i in ids) if x]
        for t in ts:
            if action == "pause":
                a.mgr.pause(t)
            elif action == "resume":
                a.mgr.resume(t)
            elif action == "clear" and t.status == DONE:
                a.mgr.remove(t)
        return True

    def remove(self, ids, delete_files=False):
        a = self._app
        for t in [x for x in (a.task(i) for i in ids) if x]:
            threading.Thread(target=a.mgr.remove, args=(t, bool(delete_files)), daemon=True).start()
        return True

    def pick_folder(self):
        import webview
        r = self._app.window.create_file_dialog(webview.FileDialog.FOLDER,
                                                directory=self._app.cfg["download_dir"])
        if not r:
            return None
        return os.path.normpath(r[0] if isinstance(r, (list, tuple)) else r)

    def open_path(self, path):
        if os.path.isdir(path):
            plat.open_folder(path)
        return True

    def open_browser(self, name):
        url = plat.open_browser(name)
        if plat.IS_MAC and name != "firefox":
            plat.clipboard_set(url)
            self._app.toast("toast.pasteurl", "info", url=url)
        return True

    def install_tool(self, tool):
        ok, msg = self._app.install_tool(tool)
        return [ok, msg]

    def copy(self, text):
        return plat.clipboard_set(str(text))


# ---------------------------------------------------------------- the app
class Boltly:
    POWER_DELAY = 60   # seconds of warning before sleep/shutdown (you can cancel)

    def __init__(self, start_hidden=False):
        self.cfg = st.Settings()
        i18n.set_language(self.cfg["language"])
        engine.set_proxy(self.cfg["proxy_mode"], self.cfg["proxy_url"])
        ytdl.EMBED_META["on"] = bool(self.cfg["embed_meta"])
        self.start_hidden = start_hidden
        self.mgr = Manager(self.cfg["max_parallel"], self.cfg["connections"])
        self.mgr.on_event = self.on_task_event
        self.mgr.sort_folders = bool(self.cfg["sort_folders"])
        self.dups = {}                 # token -> {"req": add request, "show": what the dialog shows}
        self.stats = statsmod.Stats()
        self.taskbar = plat.TaskbarProgress()
        self.asks = {}                 # token -> browser download waiting for the small window
        self.ask_win = None
        if not self.cfg["welcomed"] and self.cfg.existed and self.mgr.tasks:
            self.cfg["welcomed"] = True   # not a new user: no welcome screen
            self.cfg.save()
        self.power_at = 0              # when the "downloads finished" sleep/shutdown happens
        self.power_action = ""
        self.power_armed = False
        self.apply_schedule()
        self.toasts = []
        self.pending_clip = ""
        self.pending_open = ""
        self.pending_choose = ""       # video link to open in the "Choose quality" card
        self.choose_info = {}          # that link -> its site's cookies, browser name, the page's file
        self.card_win = None           # the small "Choose quality" window
        self.tools_job = None          # {"tool", "pct"} while ffmpeg / Deno download
        self._tools_lock = threading.Lock()
        self.card_req = None           # the video it shows
        self.vinfo = {}                # link -> video info being read / read (the card opens faster)
        self.vinfo_lock = threading.Lock()
        self.boot_used = False
        self.last_ext_ping = 0
        self.visible = False
        self.quitting = False
        self.tray = None
        self.tray_hint_shown = False
        self.window = None
        self.server = server.start(self.on_api)

    # ----- helpers
    def task(self, task_id):
        return next((t for t in self.mgr.tasks if t.id == task_id), None)

    def toast(self, key, kind="info", heading=None, **params):
        """In-app message when the window is open, system notification otherwise."""
        params = {k: str(v) for k, v in params.items()}
        if self.visible:
            self.toasts.append([kind, key, params])
        elif self.cfg["notifications"] and self.tray:
            self.toast_system(i18n.t(key, **params), i18n.t(heading) if heading else "Boltly")

    def show_in_folder(self, t):
        if t.filename and os.path.exists(t.filename):
            plat.reveal(t.filename)
        else:
            plat.open_folder(t.dest_dir)

    # ----- adding
    def request_add(self, req):
        """Every new download goes through here (link box, browser, YouTube button).
        req: url, quality, playlist, kind, headers, name_hint, title, container, subs_lang,
        subs_embed, queue, limit (channel), force (skip the duplicate check)."""
        url = req["url"]
        many = is_youtube(url) and (ytdl.is_channel_url(url) or
                                    (req.get("playlist") and ytdl.is_playlist_url(url)))
        if not req.get("force") and not many:
            # a video counts as a repeat only in the same form (MP3 of an MP4 isn't one)
            video = is_youtube(url) or req.get("kind") == "yt"
            old = self.mgr.find_duplicate(url, quality=(req.get("quality") or self.cfg["quality"]) if video else None,
                                          container=req.get("container") if video else None)
            if old and req.get("skip_dups"):
                return {"skipped": True}
            if old:
                import uuid
                token = uuid.uuid4().hex[:10]
                self.dups[token] = {"req": req, "show": {
                    "title": old.title, "status": old.status, "existing": old.id,
                    "exists": bool(old.filename and os.path.exists(old.filename))}}
                if not self.visible:
                    self.show()
                return {"dup": token}
        self.add(**{k: v for k, v in req.items() if k not in ("force", "skip_dups")})
        logs.info("Added %s (%s)", logs.safe_url(url), req.get("kind") or "auto")
        return {"ok": True}

    # ----- "Choose quality": read the video early, keep the answer for a few minutes
    VINFO_KEEP = 300

    def prefetch(self, url, headers=None):
        """Start reading a video's qualities/sizes in the background (mouse on a Download button,
        a link pasted in the box). video_info() then waits for this instead of starting over."""
        with self.vinfo_lock:
            e = self.vinfo.get(url)
            if e and (not e["done"].is_set() or (time.time() - e["at"] < self.VINFO_KEEP and e["result"]["ok"])):
                return e
            e = {"at": time.time(), "done": threading.Event(), "result": None}
            self.vinfo[url] = e
            for old in sorted(self.vinfo, key=lambda k: self.vinfo[k]["at"])[:-12]:
                if self.vinfo[old]["done"].is_set():
                    del self.vinfo[old]

        def work():
            try:
                e["result"] = {"ok": True, **ytdl.video_info(url, headers)}
            except Exception as ex:  # noqa: BLE001
                code, msg = ytdl.friendly_error(ex)
                e["result"] = {"ok": False, "code": code, "msg": msg[:300]}
            e["at"] = time.time()
            e["done"].set()
        threading.Thread(target=work, daemon=True).start()
        return e

    def video_info(self, url):
        info = self.choose_info.get(url) or {}
        e = self.prefetch(url, info.get("headers"))
        if not e["done"].wait(180):
            return {"ok": False, "code": "", "msg": "timed out"}
        r = e["result"]
        if r["ok"] or not info:
            return r
        # yt-dlp can't read the page itself (LinkedIn, sites it doesn't know):
        # 1) a video stream the page played (.m3u8 / .mpd) -> yt-dlp reads that, with all qualities
        for s in info.get("streams") or []:
            try:
                d = ytdl.video_info(s, info["stream_headers"])
            except Exception:  # noqa: BLE001
                continue
            # only a real video: it has a picture size or a length (a slides document doesn't)
            real = d.get("duration") or any(o.get("h") for o in d["options"]["mp4"] + d["options"]["webm"])
            if real:
                info["stream"] = s
                return {"ok": True, **d, "title": info.get("title") or d.get("title") or "",
                        "thumb": info.get("poster") or d.get("thumb") or "",
                        "channel": urllib.parse.urlparse(url).netloc}
        # 2) a normal video file the page plays -> save it as it is
        if info.get("src"):
            d = self._direct_info(info)
            if d:
                info["direct"] = True
                return d
        # nothing found: most players only load the video once it plays
        return dict(r, code="playfirst" if r.get("code") in ("", "novideo") else r.get("code"))

    def _direct_info(self, info):
        try:
            resp = engine._open(info["src"], 0, 0, headers=info["src_headers"], timeout=20)
            try:
                m = re.search(r"/(\d+)", resp.headers.get("Content-Range", ""))
                size = int(m.group(1)) if m else int(resp.headers.get("Content-Length") or 0)
                ctype = resp.headers.get("Content-Type", "")
            finally:
                resp.close()
        except Exception:  # noqa: BLE001
            return None
        if ctype and not ctype.startswith(("video/", "application/octet-stream", "binary/")):
            return None
        return {"ok": True, "direct": True, "title": info.get("title") or "", "channel":
                urllib.parse.urlparse(info["src"]).netloc, "duration": 0, "thumb": info.get("poster") or "",
                "options": {"mp4": [{"q": "Best", "h": 0, "size": size}], "webm": []},
                "audio": {"mp3": 0, "m4a": 0}, "subs": [], "ffmpeg": bool(tools.find_ffmpeg())}

    def _dest(self, kind):
        dest = self.cfg["download_dir"]
        if self.cfg["sort_folders"] and kind:
            dest = os.path.join(dest, engine.folder_for(kind))
        return dest

    def add(self, url, quality=None, playlist=True, kind=None, headers=None, name_hint="", title="",
            container="", subs_lang=None, subs_embed=None, queue=None, limit=None, dest_dir=None,
            start_at=0):
        quality = quality or self.cfg["quality"]
        audio = quality in ytdl.AUDIO or container in ("mp3", "m4a")
        extra = {"container": container or "",
                 "subs_lang": self.cfg["subs_lang"] if subs_lang is None else subs_lang,
                 "subs_embed": self.cfg["subs_embed"] if subs_embed is None else bool(subs_embed),
                 "queue": queue or self.cfg["default_queue"]}
        try:                                      # its own start time (the card's clock)
            start_at = float(start_at or 0)
        except (TypeError, ValueError):
            start_at = 0
        if start_at > time.time():
            extra["start_at"] = start_at
            extra["queue"] = "main"               # waits for its own time, not the schedule
        if extra["queue"] == "scheduled":
            self._ensure_schedule()               # before adding, so it can't start right away
        yt = kind == "yt" or (kind != "http" and is_youtube(url))
        if yt and (ytdl.is_channel_url(url) or (playlist and ytdl.is_playlist_url(url))):
            self.toast("toast.playlist")
            dest = self._dest("music" if audio else "video")
            n = 50 if limit is None else int(limit)
            threading.Thread(target=self._add_playlist, args=(url, dest, quality, extra, n),
                             daemon=True).start()
            return
        if yt or kind == "yt":
            dest = dest_dir or self._dest("music" if audio else "video")
        else:
            dest = dest_dir or self.cfg["download_dir"]
            extra["sort"] = bool(self.cfg["sort_folders"]) and not dest_dir
        t = self.mgr.add(url, dest, quality, title=title, kind=kind, headers=headers,
                         name_hint=name_hint, **extra)
        shown = t.title if t.title != url else url[:90]
        if t.start_at:
            self.toast("toast.added.at", "info", title=shown, t=time.strftime("%H:%M", time.localtime(t.start_at)))
        elif t.queue == "scheduled" and self.mgr.hold_scheduled:
            self.toast("toast.added.sched", "info", title=shown, t=self.cfg["schedule_start"])
        else:
            self.toast("toast.added", title=shown)

    def _ensure_schedule(self):
        """Something was added "On schedule" while the schedule is off: such downloads would
        start at once (the schedule only holds them while it's on). Turn it on with its hours
        and say so."""
        if self.cfg["schedule_on"]:
            return
        self.cfg["schedule_on"] = True
        self.cfg.save()
        self.apply_schedule()
        self.toast("toast.sched.on", "info", a=self.cfg["schedule_start"], b=self.cfg["schedule_end"])

    def _add_playlist(self, url, dest, quality, extra, limit=0):
        try:
            title, entries = ytdl.expand_playlist(url, limit=limit)
        except Exception as e:  # noqa: BLE001
            self.toast("toast.playlist.err", "err", e=e)
            return
        folder = os.path.join(dest, title)
        for vurl, vtitle in entries:
            self.mgr.add(vurl, folder, quality, title=vtitle, kind="yt", **extra)
        self.toast("toast.playlist.ok", "ok", n=len(entries), title=title)

    def _match_refresh(self, url, headers, filename):
        """The browser sent a download: is it the new link for one that expired?"""
        name = os.path.basename(filename or "").lower()
        waiting = [t for t in self.mgr.tasks if t.kind == "http" and t.status in (ERROR, PAUSED)
                   and (getattr(t, "awaiting_link", 0) > time.time() - 900 or t.error_code == "expired")]
        for t in waiting:
            tname = os.path.basename(t.filename or t.name_hint or "").lower()
            if name and tname and (name == tname or os.path.splitext(name)[0] in tname):
                if self.mgr.refresh_link(t, url, headers) == "":
                    t.awaiting_link = 0
                    self.toast("toast.relinked", "ok", title=t.title)
                    return True
        return False

    # ----- the small "Choose quality" window (Download button on a video in the browser)
    def open_card(self, url):
        """Show the quality card in its own small window on top of the browser; the main window
        stays where it is (hidden next to the clock, or behind)."""
        import uuid
        import webview
        info = self.choose_info.get(url) or {}
        self.card_req = {"token": uuid.uuid4().hex[:10], "url": url, "title": info.get("title", ""),
                         "thumb": info.get("poster") or engine.youtube_thumb(url),
                         "site": urllib.parse.urlparse(url).netloc.removeprefix("www."),
                         "lang": i18n.current, "theme": "light" if not is_dark(self.cfg["theme"]) else "dark",
                         "queue": self.cfg["default_queue"], "subs_lang": self.cfg["subs_lang"],
                         # the card says when "On schedule" downloads start
                         "sched": {"on": bool(self.cfg["schedule_on"]), "a": self.cfg["schedule_start"],
                                   "b": self.cfg["schedule_end"],
                                   "now": self._in_window(self.cfg["schedule_start"], self.cfg["schedule_end"])}}
        if self.card_win is not None:             # already open: switch it to this video now
            w = self.card_win

            def switch():
                try:
                    w.evaluate_js("window.__next && window.__next()")
                except Exception:  # noqa: BLE001
                    pass
            threading.Thread(target=switch, daemon=True).start()
            self._card_front()
            return
        try:
            self.card_win = webview.create_window(
                "Boltly", url=UI_CARD, js_api=Api(self), width=640, height=640, min_size=(560, 480),
                on_top=True, background_color="#0c0e14" if is_dark(self.cfg["theme"]) else "#f4f5f9")
            self.card_win.events.closed += self._card_closed
            self.card_win.events.loaded += self._card_front
        except Exception as e:  # noqa: BLE001  no second window: use the card in the main window
            logs.error("card window: %s", e)
            self.card_win = None
            self.pending_choose = url
            self.show()

    def _card_front(self):
        w = self.card_win
        if not w:
            return
        try:
            w.show()
            w.restore()
            if plat.IS_WIN:
                plat.bring_to_front(int(w.native.Handle.ToInt64()))
                style_titlebar(int(w.native.Handle.ToInt64()), is_dark(self.cfg["theme"]))
                self._set_win_icon(w)
        except Exception:  # noqa: BLE001
            pass

    def _card_closed(self):
        self.card_win = None
        self.card_req = None

    def card_close(self, delay=0.0):
        w, self.card_win = self.card_win, None
        self.card_req = None
        if w:
            threading.Timer(delay, w.destroy).start()

    # ----- the small "download this file?" window (like IDM)
    def ask(self, req):
        import uuid
        token = uuid.uuid4().hex[:10]
        name = req.get("name_hint") or os.path.basename(req["url"].split("?")[0]) or "download"
        info = {"req": req, "token": token, "name": name, "size": None, "folder": self.cfg["download_dir"],
                "cat": "", "probing": True, "added": time.time()}
        self.asks[token] = info
        threading.Thread(target=self._probe_ask, args=(info,), daemon=True).start()
        self._open_ask_window()

    def _probe_ask(self, info):
        try:
            size, resumable, name, _ = engine._probe(engine.Task(url=info["req"]["url"], headers=info["req"]["headers"],
                                                                 name_hint=info["req"].get("name_hint", "")))
            info.update(size=size, resumable=resumable)
            if not info["req"].get("name_hint"):
                info["name"] = name
        except Exception as e:  # noqa: BLE001
            info["probe_error"] = str(e)[:150]
        from categories import EXT_CATEGORY
        ext = os.path.splitext(info["name"])[1].lower().lstrip(".")
        info["cat"] = EXT_CATEGORY.get(ext, "other")
        if self.cfg["sort_folders"]:
            info["folder"] = os.path.join(self.cfg["download_dir"], engine.folder_for(info["cat"]))
        info["probing"] = False

    def _open_ask_window(self):
        import webview
        if self.ask_win is not None:
            return
        try:
            self.ask_win = webview.create_window(
                "Boltly", url=UI_ASK, js_api=Api(self), width=520, height=380, resizable=False,
                on_top=True, background_color="#0c0e14" if is_dark(self.cfg["theme"]) else "#f4f5f9")
            self.ask_win.events.closed += self._ask_closed
        except Exception as e:  # noqa: BLE001  window can't be made: just add the download
            logs.error("ask window: %s", e)
            self.ask_win = None
            for info in list(self.asks.values()):
                self.asks.pop(info["token"], None)
                self.request_add(info["req"])

    def _ask_closed(self):
        self.ask_win = None
        # closed with the X: the shown download is cancelled, later ones open a new window
        if self.asks:
            threading.Timer(0.3, self._open_ask_window).start()

    def ask_next(self):
        if not self.asks:
            return None
        info = min(self.asks.values(), key=lambda i: i["added"])
        shown = {k: info[k] for k in ("token", "name", "size", "folder", "cat", "probing")}
        shown.update(url=logs.safe_url(info["req"]["url"]), error=info.get("probe_error", ""),
                     lang=i18n.current, theme="light" if not is_dark(self.cfg["theme"]) else "dark",
                     left=len(self.asks) - 1, platform="mac" if plat.IS_MAC else "win")
        return shown

    def ask_answer(self, token, action, name, folder):
        info = self.asks.pop(token, None)
        if info and action in ("start", "later"):
            req = dict(info["req"])
            if name:
                req["name_hint"] = engine.safe_name(name)
            if folder and os.path.normpath(folder) != os.path.normpath(self.cfg["download_dir"]):
                req["dest_dir"] = folder
            if action == "later":
                req["queue"] = "scheduled"
            req["force"] = False
            self.request_add(req)
        if action == "never":
            self.cfg["ask_browser"] = False
            self.cfg.save()
            if info:
                self.request_add(info["req"])
        if not self.asks and self.ask_win:
            w, self.ask_win = self.ask_win, None
            threading.Thread(target=w.destroy, daemon=True).start()
        return self.ask_next()

    # ----- import a backup
    def import_backup(self, data):
        keep = ("welcomed",)
        for k, v in (data.get("settings") or {}).items():
            if k in st.DEFAULTS and k not in keep:
                self.cfg[k] = v
        self.cfg.save()
        i18n.set_language(self.cfg["language"])
        engine.set_proxy(self.cfg["proxy_mode"], self.cfg["proxy_url"])
        ytdl.EMBED_META["on"] = bool(self.cfg["embed_meta"])
        self.mgr.max_parallel, self.mgr.connections = self.cfg["max_parallel"], self.cfg["connections"]
        self.mgr.sort_folders = bool(self.cfg["sort_folders"])
        self.apply_schedule()
        added = skipped = 0
        have = {t.id for t in self.mgr.tasks}
        for d in data.get("tasks") or []:
            if not isinstance(d, dict) or "url" not in d:
                continue
            if d.get("id") in have or self.mgr.find_duplicate(d["url"]):
                skipped += 1
                continue
            d = dict(d)
            d["headers"] = {}
            if d.get("status") == RUNNING:
                d["status"] = QUEUED
            if d.get("status") in (QUEUED, RUNNING):
                d["status"] = PAUSED          # imported downloads wait until you resume them
            with self.mgr.lock:
                self.mgr.tasks.append(engine.Task(**{k: v for k, v in d.items() if k in engine.Task.FIELDS}))
            added += 1
        self.mgr.save()
        if data.get("stats"):
            self.stats.merge(data["stats"])
            self.stats.save()
        self.refresh_tray_menu()
        return {"added": added, "skipped": skipped, "lang": i18n.current}

    def _progress_loop(self):
        """Taskbar/Dock progress and statistics, every second."""
        n = 0
        while not self.quitting:
            time.sleep(1)
            n += 1
            try:
                tasks = list(self.mgr.tasks)
                running = [t for t in tasks if t.status == RUNNING]
                self.stats.sample(tasks, sum(t.speed for t in running))
                if n % 30 == 0:
                    self.stats.save()
                active = [t for t in tasks if t.status in (RUNNING, QUEUED) and t.size]
                hwnd = self.hwnd() if plat.IS_WIN else 1
                if running and active:
                    frac = sum(t.downloaded for t in active) / max(1, sum(t.size for t in active))
                    self.taskbar.set(hwnd, min(1.0, frac), self.taskbar.NORMAL)
                elif running:
                    self.taskbar.set(hwnd, None, self.taskbar.INDETERMINATE)
                else:
                    self.taskbar.set(hwnd, None, self.taskbar.NONE)
            except Exception as e:  # noqa: BLE001
                logs.error("progress loop: %s", e)

    def _app_update_loop(self):
        time.sleep(90)
        while not self.quitting:
            if self.cfg["app_auto_update"] and updater.api_url():
                status, version, msg = updater.check_and_download()
                if status == "ready":
                    self.toast("toast.update", "ok", "n.update", v=version)
                elif status == "error":
                    logs.error("update check: %s", msg)
            for _ in range(6 * 3600):
                if self.quitting:
                    return
                time.sleep(1)

    # ----- schedule, time-based speed limit, sleep/shutdown when finished
    @staticmethod
    def _in_window(start, end, now=None):
        def mins(x):
            h, m = (x or "0:0").split(":")[:2]
            return int(h) * 60 + int(m)
        lt = time.localtime(now)
        cur = lt.tm_hour * 60 + lt.tm_min
        a, b = mins(start), mins(end)
        return a <= cur < b if a <= b else (cur >= a or cur < b)   # may cross midnight

    def apply_schedule(self):
        c = self.cfg
        hold = bool(c["schedule_on"]) and not self._in_window(c["schedule_start"], c["schedule_end"])
        if hold != self.mgr.hold_scheduled:
            self.mgr.apply_hold(hold)
        rate = c["speed_limit"]
        if c["limit_rule_on"] and self._in_window(c["limit_rule_start"], c["limit_rule_end"]):
            rate = c["limit_rule_rate"]
        if rate != LIMITER.rate:
            LIMITER.set_rate(rate)

    def _schedule_loop(self):
        while not self.quitting:
            try:
                self.apply_schedule()
                self._check_power()
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2)

    def _check_power(self):
        action = self.cfg["when_done"]
        if action not in ("sleep", "shutdown"):
            self.power_armed, self.power_at = False, 0
            return
        busy = [t for t in self.mgr.tasks if t.status == RUNNING or
                (t.status == QUEUED and not (t.queue == "scheduled" and self.mgr.hold_scheduled))]
        if busy:
            self.power_armed, self.power_at = True, 0      # wait until everything finishes
            return
        if self.power_armed and not self.power_at:
            self.power_action, self.power_at = action, time.time() + self.POWER_DELAY
            self.toast("toast.power", "info", "n.power",
                       action=i18n.t("power." + action), s=self.POWER_DELAY)
            if not self.visible:
                self.show()
        if self.power_at and time.time() >= self.power_at:
            self.power_at, self.power_armed = 0, False
            self.cfg["when_done"] = "nothing"              # only once
            self.cfg.save()
            self.mgr.save()
            plat.power(action)

    def cancel_power(self):
        self.power_at, self.power_armed = 0, False
        self.cfg["when_done"] = "nothing"
        self.cfg.save()

    # ----- events
    def on_task_event(self, ev, t):
        if ev == DONE:
            self.stats.finished(t, category(t))
        else:
            logs.error("Download failed: %s — %s (%s)", logs.safe_url(t.url), t.error, t.error_code or "-")
        if self.cfg["when_done"] in ("sleep", "shutdown"):
            self.power_armed = True        # even a download too quick for the 2 s check counts
        if ev == DONE and t.error_code == "nosubs":
            self.toast("toast.nosubs", "info", "n.done", title=t.title)
        elif ev == DONE:
            self.toast("toast.done", "ok", "n.done", title=t.title)
        else:
            self.toast("toast.failed", "err", "n.failed", title=t.title)

    def on_api(self, kind, data):
        """Requests from the browser extension / installer (server thread)."""
        if kind == "ping":
            self.last_ext_ping = time.time()
        elif kind == "show":
            self.show()
        elif kind == "prefetch":
            self.last_ext_ping = time.time()
            headers = {h: data[k2] for h, k2 in (("Cookie", "cookies"), ("Referer", "referrer"),
                                                 ("User-Agent", "user_agent")) if data.get(k2)}
            self.prefetch(data["url"], headers)
        elif kind == "quit":
            threading.Thread(target=self.quit, daemon=True).start()
        elif kind == "add":
            self.last_ext_ping = time.time()
            url, k = data["url"], data.get("kind", "auto")
            # the browser's cookies for that site (only that site), its name and the page:
            # lets yt-dlp see videos that need you signed in (LinkedIn, Facebook...)
            headers = {h: data[k2] for h, k2 in (("Cookie", "cookies"), ("Referer", "referrer"),
                                                 ("User-Agent", "user_agent")) if data.get(k2)}
            if k == "video" and data.get("choose"):
                # Download button on a video: open the "Choose quality" card instead of downloading.
                # Kept in memory only, for the card on screen.
                src = str(data.get("src") or "")
                self.choose_info = {url: {
                    "headers": headers,
                    # the file the page plays (used if yt-dlp can't read the post)
                    "src": src if src.startswith(("http://", "https://")) else "",
                    "src_headers": {h: v for h, v in (("Cookie", data.get("src_cookies")), ("Referer", url),
                                                      ("User-Agent", data.get("user_agent"))) if v},
                    "title": str(data.get("page_title") or "")[:200], "poster": str(data.get("poster") or ""),
                    # video streams (.m3u8 / .mpd) the tab played: for sites yt-dlp can't read
                    "streams": [s for s in (data.get("streams") or [])[:4]
                                if isinstance(s, str) and s.startswith(("http://", "https://"))],
                    "stream_headers": {h: v for h, v in (("Referer", url), ("User-Agent", data.get("user_agent")))
                                       if v}}}
                self.prefetch(url, headers)
                self.open_card(url)
            elif k == "video" or (k == "auto" and is_youtube(url)):
                self.request_add({"url": url, "quality": data.get("quality") or None,
                                  "playlist": bool(data.get("playlist")), "kind": "yt",
                                  "title": data.get("title", ""), "headers": headers})
            else:
                name = os.path.basename(data.get("filename") or "").strip()
                if self._match_refresh(url, headers, name):
                    return
                req = {"url": url, "kind": "http", "headers": headers, "name_hint": name}
                if self.cfg["ask_browser"]:
                    self.ask(req)
                else:
                    self.request_add(req)
        elif kind == "add_batch":
            self.last_ext_ping = time.time()
            cookies = data.get("cookies") or {}
            n = 0
            for item in data["items"]:
                u = item["url"]
                host = u.split("/")[2] if u.count("/") >= 2 else ""
                headers = {h: v for h, v in (("Cookie", cookies.get(host, "")), ("Referer", data.get("referrer", "")),
                                             ("User-Agent", data.get("user_agent", ""))) if v}
                r = self.request_add({"url": u, "kind": "http", "headers": headers,
                                      "name_hint": os.path.basename(item.get("filename") or "").strip(),
                                      "queue": data.get("queue") or None, "skip_dups": True})
                n += 1 if r.get("ok") else 0
            self.toast("toast.batch", "ok", n=n)

    def _clipboard_loop(self):
        last = None
        while not self.quitting:
            time.sleep(1)
            if not self.cfg["clipboard"]:
                last = None
                continue
            try:
                clip = (plat.clipboard_get() or "").strip()
            except Exception:  # noqa: BLE001
                continue
            if last is None:
                last = clip
            elif clip != last:
                last = clip
                if clip.startswith(("http://", "https://")) and "\n" not in clip and \
                        not any(t.url == clip for t in self.mgr.tasks):
                    self.pending_clip = clip
                    if not self.visible:
                        self.show()

    # ----- window
    def hwnd(self):
        if not plat.IS_WIN:
            return None
        try:
            return int(self.window.native.Handle.ToInt64())
        except Exception:  # noqa: BLE001
            return None

    def apply_titlebar(self):
        h = self.hwnd()
        if h:
            style_titlebar(h, is_dark(self.cfg["theme"]))

    def on_ui_ready(self):
        _trace("interface ready -> show window")
        self.apply_titlebar()
        if plat.IS_WIN:
            self._set_win_icon()
        if not self.start_hidden:
            self.show()
        self.boot_used = True

    def _set_win_icon(self, window=None):
        try:
            import clr
            clr.AddReference("System.Drawing")
            from System import Action
            from System.Drawing import Icon
            form = (window or self.window).native
            form.Invoke(Action(lambda: setattr(form, "Icon", Icon(ICON_ICO))))
        except Exception:  # noqa: BLE001
            pass

    def show(self):
        if not self.window:
            return
        self.visible = True
        plat.mac_dock(True)           # macOS: Dock icon back while the window is open

        def poke():
            # the hidden page's timers were slowed down: look for news (the quality card) now
            try:
                self.window.evaluate_js("window.__pollNow && window.__pollNow()")
            except Exception:  # noqa: BLE001
                pass
        threading.Thread(target=poke, daemon=True).start()
        self.window.show()
        self.window.restore()
        h = self.hwnd()
        if h:
            u = ctypes.windll.user32
            u.ShowWindow(h, 9)          # SW_RESTORE
            plat.bring_to_front(h)

    def on_closing(self):
        if self.quitting:
            return True   # real quit (tray "Quit", installer, Cmd+Q): let the window close
        if not (self.cfg["close_to_tray"] and self.tray):
            threading.Thread(target=self.quit, daemon=True).start()
            return False
        self.visible = False
        self.window.hide()
        plat.mac_dock(False)          # macOS: only the menu-bar icon while the window is hidden
        if not self.tray_hint_shown:
            self.tray_hint_shown = True
            self.toast_system(i18n.t("n.tray.mac" if plat.IS_MAC else "n.tray"), i18n.t("n.running"))
        return False  # cancel the real close

    def toast_system(self, msg, title):
        try:
            self.tray.notify(msg, title)
        except Exception:  # noqa: BLE001
            if plat.IS_MAC:
                plat.mac_notify(title, msg)

    def quit(self):
        if self.quitting:
            return
        self.quitting = True
        self.mgr.shutdown()
        # safety net: if the window / menu-bar loop doesn't end (seen now and then on macOS),
        # leave anyway — the download list is already saved by shutdown() above
        t = threading.Timer(6, lambda: os._exit(0))
        t.daemon = True
        t.start()
        if self.tray:
            try:
                self.tray.stop()
            except Exception:  # noqa: BLE001
                pass
        if self.server:
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        # the small windows too, or they keep Boltly running after Quit
        for w in (self.card_win, self.ask_win):
            if w:
                try:
                    w.destroy()
                except Exception:  # noqa: BLE001
                    pass
        self.card_win = self.ask_win = None
        try:
            self.window.destroy()
        except Exception:  # noqa: BLE001
            os._exit(0)

    def _start_tray(self):
        import pystray
        from PIL import Image
        menu = self._tray_menu()
        img = Image.open(ICON_PNG)
        if plat.IS_MAC:
            img = img.resize((44, 44))   # menu-bar size (22 pt @2x)
        self.tray = pystray.Icon("Boltly", img, "Boltly", menu)
        if plat.IS_MAC:
            # macOS: the menu-bar icon must live on the main thread and share pywebview's
            # event loop, so it is attached here and run by webview.start(). pystray's default
            # setup shows the icon from a background thread, where AppKit ignores it (no icon
            # in the menu bar): show it here instead, on the main thread.
            self.tray.run_detached(setup=lambda icon: None)
            self.tray.visible = True
            try:
                btn = self.tray._status_item.button()
                _trace("menu-bar icon " + ("hidden" if btn.isHidden() or btn.image() is None else "shown"))
            except Exception as e:  # noqa: BLE001
                _trace(f"menu-bar icon unknown ({e!r})")
        else:
            threading.Thread(target=self.tray.run, daemon=True).start()

    def _tray_menu(self):
        import pystray
        bg = lambda fn: (lambda icon, item: threading.Thread(target=fn, daemon=True).start())
        return pystray.Menu(
            pystray.MenuItem(i18n.t("tray.open"), bg(self.show), default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(i18n.t("tray.resume"), bg(lambda: [self.mgr.resume(t) for t in self.mgr.tasks])),
            pystray.MenuItem(i18n.t("tray.pause"), bg(lambda: [self.mgr.pause(t) for t in self.mgr.tasks])),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(i18n.t("tray.quit"), bg(self.quit)),
        )

    def refresh_tray_menu(self):
        if not self.tray:
            return

        def do():
            try:
                self.tray.menu = self._tray_menu()
                self.tray.update_menu()
            except Exception:  # noqa: BLE001
                pass
        plat.mac_main(do) if plat.IS_MAC else do()

    def _ytdlp_update_loop(self):
        """Check for a newer yt-dlp a minute after start, then every few hours."""
        time.sleep(60)
        while not self.quitting:
            if self.cfg["ytdlp_auto_update"]:
                status, version, _ = ytupdate.check_and_update()
                if status == "updated":
                    self.toast("toast.ytdlp.updated", "ok", v=version)
            for _ in range(6 * 3600):
                if self.quitting:
                    return
                time.sleep(1)

    # ---------------------------------------------------------------- ffmpeg / Deno
    def install_tool(self, tool, quiet=False):
        """Download one helper program into Boltly's tools folder (one at a time).
        The status bar shows the progress through state()["tools"]."""
        with self._tools_lock:
            self.tools_job = {"tool": tool, "pct": 0}

            def prog(f):
                self.tools_job = {"tool": tool, "pct": round(f * 100)}
            try:
                ok, msg = tools.install(tool, prog)
            finally:
                self.tools_job = None
        (logs.info if ok else logs.error)("tool %s: %s", tool, "installed" if ok else "failed: " + msg)
        if ok and not quiet:
            self.toast("toast.tools.ok", "ok", tool=tool)
        elif not ok:
            self.toast("toast.tools.err", "err", tool=tool, msg=msg)
        return ok, msg

    def _tools_loop(self):
        """Missing ffmpeg / Deno are downloaded a few seconds after start (macOS has no
        installer to do it; on Windows it repairs a setup done without internet). Boltly's
        own copies are checked for new versions once a week."""
        time.sleep(3)
        for tool in tools.missing():
            if self.quitting:
                return
            self.install_tool(tool)
        while not self.quitting:
            for tool in tools.own_tools():
                if self.quitting or not tools.update_due(tool):
                    continue
                try:
                    newer = tools.has_update(tool)
                except Exception as e:  # noqa: BLE001  (offline: try again next round)
                    logs.info("tool %s: update check failed: %s", tool, e)
                    continue
                if newer:
                    self.install_tool(tool, quiet=True)
            for _ in range(6 * 3600):
                if self.quitting:
                    return
                time.sleep(1)

    def _install_mac_handlers(self):
        """macOS: clicking the Dock icon reopens the window; Cmd+Q really quits."""
        try:
            import objc
            from Foundation import YES
            from webview.platforms import cocoa
            app = self

            def reopen(_self, _sender, _has_visible):
                threading.Thread(target=app.show, daemon=True).start()
                return YES

            def should_terminate(_self, _sender):
                if not app.quitting:
                    app.quitting = True
                    app.mgr.shutdown()
                return YES

            objc.classAddMethods(cocoa.BrowserView.AppDelegate, [
                objc.selector(reopen, selector=b"applicationShouldHandleReopen:hasVisibleWindows:",
                              signature=b"Z@:@Z"),
                objc.selector(should_terminate, selector=b"applicationShouldTerminate:",
                              signature=b"Q@:@"),
            ])
        except Exception:  # noqa: BLE001  older/newer pywebview: keep the defaults
            pass

    def _tray_title_loop(self):
        while not self.quitting:
            time.sleep(1)
            if not self.tray:
                continue
            running = [t for t in self.mgr.tasks if t.status == RUNNING]
            speed = sum(t.speed for t in running)
            title = i18n.t("tray.tip", n=len(running), speed=fmt_size(speed)) if running else "Boltly"
            if title == self.tray.title:
                continue

            def set_title(title=title):
                try:
                    self.tray.title = title
                except Exception:  # noqa: BLE001
                    pass
            plat.mac_main(set_title) if plat.IS_MAC else set_title()

    def run(self):
        import webview
        _trace("webview imported")
        dark = is_dark(self.cfg["theme"])
        self.window = webview.create_window(
            "Boltly", url=UI_INDEX, js_api=Api(self), width=1200, height=740, min_size=(940, 600),
            hidden=True, background_color="#0c0e14" if dark else "#f4f5f9", text_select=False)
        self.window.events.closing += self.on_closing
        if plat.IS_MAC:
            self._install_mac_handlers()
            if self.start_hidden:
                plat.mac_dock(False)  # started at login: menu-bar icon only
        self._start_tray()
        threading.Thread(target=self._clipboard_loop, daemon=True).start()
        threading.Thread(target=self._tray_title_loop, daemon=True).start()
        threading.Thread(target=self._ytdlp_update_loop, daemon=True).start()
        if not os.environ.get("BOLTLY_NO_TOOLS"):
            threading.Thread(target=self._tools_loop, daemon=True).start()
        threading.Thread(target=self._schedule_loop, daemon=True).start()
        threading.Thread(target=self._progress_loop, daemon=True).start()
        threading.Thread(target=self._app_update_loop, daemon=True).start()
        # warm up the YouTube library after the window is up
        warm = threading.Timer(3, ytdl.preload)
        warm.daemon = True
        warm.start()
        if not self.server:
            self.toasts.append(["err", "toast.port", {"port": str(server.PORT)}])
        self.window.events.before_show += lambda: _trace("native window created")
        self.window.events.loaded += lambda: _trace("page loaded")
        storage = os.path.join(APP_DIR, "webview")
        # A persistent profile starts ~2 s faster than private_mode (which makes a new one each
        # run). With it, pywebview would serve ui/ on the fixed port 42001, which any other
        # pywebview program (or another copy) may already hold -> it could show *their* pages.
        # So ask the OS for a free port every time.
        webview.start(gui="edgechromium" if plat.IS_WIN else None, private_mode=False,
                      storage_path=storage, http_port=_free_port())
        self.quitting = True
        try:
            self.stats.save()
        except OSError:
            pass
        if not self.mgr.closing:
            self.mgr.shutdown()


FlashDM = Boltly   # old name (Flash DM)


def _free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------------------------------------------------------------- single instance / entry
def quit_running():
    """`Boltly.exe --quit`: ask a running Boltly to save and exit; wait until it's gone."""
    if server.call("/quit", {}) is None:
        return
    for _ in range(60):
        if server.call("/ping", timeout=0.5) is None:
            return
        time.sleep(0.25)


def selftest_https():
    """`Boltly --selftest-https`: can the built app open HTTPS links (its own downloads and
    yt-dlp's)? Used by ci_smoke.py; exit code 0 = yes. Writes details to $BOLTLY_SELFTEST_OUT."""
    import urllib.request
    lines, ok = [], True
    def impersonated(u):
        # TikTok and some other sites need yt-dlp's browser impersonation (curl_cffi)
        import yt_dlp
        from yt_dlp.networking import Request
        from yt_dlp.networking.impersonate import ImpersonateTarget
        ydl = yt_dlp.YoutubeDL({"quiet": True})
        return ydl.urlopen(Request(u, extensions={"impersonate": ImpersonateTarget("chrome")})).status

    for name, fn in (("urllib", lambda u: urllib.request.urlopen(u, timeout=20).status),
                     ("yt-dlp", lambda u: __import__("yt_dlp").YoutubeDL({"quiet": True}).urlopen(u).status),
                     ("yt-dlp impersonate", impersonated)):
        try:
            lines.append(f"{name}: {fn('https://example.com/')}")
        except Exception as e:  # noqa: BLE001
            ok = False
            lines.append(f"{name}: FAILED {e!r}")
    lines.append("SSL_CERT_FILE=" + os.environ.get("SSL_CERT_FILE", "(not set)"))
    out = os.environ.get("BOLTLY_SELFTEST_OUT")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    sys.exit(0 if ok else 1)


def main():
    if "--quit" in sys.argv:
        quit_running()
        return
    if "--selftest-https" in sys.argv:
        selftest_https()
    # Lock/mutex tells us instantly whether it's already running. (Don't probe the port
    # instead: on Windows a refused localhost connection takes ~1.5 s.)
    if not plat.first_instance():
        server.call("/show", {})
        return
    if plat.IS_WIN:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Boltly.App")
        except Exception:  # noqa: BLE001
            pass
    logs.setup(VERSION)
    Boltly(start_hidden="--tray" in sys.argv).run()


if __name__ == "__main__":
    main()
