"""Download engine: queue, persistence, multi-connection HTTP downloads with resume."""
import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from email.message import Message

import plat

APP_DIR = os.environ.get("LITEDM_HOME") or plat.app_data_dir()
# Older names kept their data elsewhere: LiteDM (before 1.1), Flash DM (1.1 - 1.4).
# Move it over the first time Boltly starts (downloads list, settings, statistics).
def _migrate_old_data():
    import shutil
    for old in plat.old_app_data_dirs():
        if os.environ.get("LITEDM_HOME") or os.path.exists(os.path.join(APP_DIR, "state.json")):
            return
        if not os.path.isdir(old):
            continue
        if not os.path.exists(APP_DIR):
            for _ in range(10):                     # a file may still be open for a moment (old app quitting)
                try:
                    os.rename(old, APP_DIR)
                    return
                except OSError:
                    time.sleep(0.3)
        # could not move it (or the new folder exists already): copy what matters, skip the browser cache
        try:
            shutil.copytree(old, APP_DIR, dirs_exist_ok=True,
                            ignore=lambda d, names: [n for n in names if n == "webview"])
        except (OSError, shutil.Error):
            pass
        return


_migrate_old_data()
STATE_FILE = os.path.join(APP_DIR, "state.json")
DEFAULT_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "Boltly")
OLD_DEFAULT_DIRS = [os.path.join(os.path.expanduser("~"), "Downloads", n) for n in ("LiteDM", "Flash DM")]
OLD_DEFAULT_DIR = OLD_DEFAULT_DIRS[0]

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36") if plat.IS_MAC else (
      "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
CHUNK = 256 * 1024
MIN_SPLIT = 2 * 1024 * 1024  # don't split files smaller than this
SPEED_WINDOW = 4.0           # seconds of history behind the speed shown
YT_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com")

# statuses
QUEUED, RUNNING, PAUSED, DONE, ERROR = "queued", "downloading", "paused", "done", "error"


class Stopped(Exception):
    pass


class LinkExpired(Exception):
    """The server refused the link (401/403/404/410): it needs a fresh link from the site."""


# ---------------- network (proxy) ----------------
_opener = urllib.request.build_opener()          # system proxy settings by default
PROXY = {"mode": "system", "url": ""}


def set_proxy(mode="system", url=""):
    """mode: system (Windows/macOS proxy settings) | none | custom (http://host:port)."""
    global _opener
    PROXY.update(mode=mode, url=url.strip())
    if mode == "none":
        _opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    elif mode == "custom" and PROXY["url"]:
        u = PROXY["url"] if "://" in PROXY["url"] else "http://" + PROXY["url"]
        _opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": u, "https": u}))
    else:
        _opener = urllib.request.build_opener()


def proxy_for_ytdlp():
    if PROXY["mode"] == "none":
        return ""                      # yt-dlp: empty string = no proxy
    if PROXY["mode"] == "custom" and PROXY["url"]:
        return PROXY["url"] if "://" in PROXY["url"] else "http://" + PROXY["url"]
    return None                        # use the system settings


# ---------------- sorting into folders ----------------
FOLDERS = {"video": "Videos", "music": "Music", "document": "Documents", "archive": "Compressed",
           "program": "Programs", "image": "Images", "other": "Other"}


def folder_for(category):
    return FOLDERS.get(category, "Other")


# ---------------- checksums ----------------
def file_hash(path, algo="sha256", stop=None):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while True:
            if stop is not None and stop.is_set():
                return ""
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def guess_algo(expected):
    return {32: "md5", 40: "sha1", 64: "sha256", 128: "sha512"}.get(len(expected.strip()), "")


def is_youtube(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    return any(host == h or host.endswith("." + h) for h in YT_HOSTS)


def youtube_id(url):
    """Video id from watch?v=, youtu.be/, /shorts/, /embed/ and /live/ links."""
    p = urllib.parse.urlparse(url)
    if not is_youtube(url):
        return None
    if p.netloc.lower().endswith("youtu.be"):
        vid = p.path.strip("/").split("/")[0]
    else:
        vid = urllib.parse.parse_qs(p.query).get("v", [""])[0]
        if not vid:
            m = re.match(r"/(?:shorts|embed|live)/([\w-]{11})", p.path)
            vid = m.group(1) if m else ""
    return vid if re.fullmatch(r"[\w-]{11}", vid or "") else None


def youtube_thumb(url):
    vid = youtube_id(url)
    return f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg" if vid else ""


def safe_name(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return name[:200] or "download"


_NAME_LOCK = threading.Lock()


def unique_path(path):
    if not os.path.exists(path) and not os.path.exists(path + ".part"):
        return path
    base, ext = os.path.splitext(path)
    i = 1
    while os.path.exists(f"{base} ({i}){ext}") or os.path.exists(f"{base} ({i}){ext}.part"):
        i += 1
    return f"{base} ({i}){ext}"


def fmt_size(n):
    if not n:
        return "-"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.2f} TB"


class Task:
    FIELDS = ("id", "kind", "url", "title", "dest_dir", "filename", "status", "size",
              "downloaded", "segments", "resumable", "error", "quality", "added",
              "headers", "name_hint", "finished", "thumb", "queue", "container",
              "subs_lang", "subs_embed", "expected_hash", "hash_ok", "sort", "error_code", "limit",
              "start_at")

    def __init__(self, **kw):
        self.id = kw.get("id") or uuid.uuid4().hex[:12]
        self.kind = kw.get("kind", "http")          # "http" or "yt"
        self.url = kw["url"]
        self.title = kw.get("title") or ""
        self.dest_dir = kw.get("dest_dir") or DEFAULT_DIR
        self.filename = kw.get("filename") or ""    # final file path (http)
        self.status = kw.get("status", QUEUED)
        self.size = kw.get("size", 0)
        self.downloaded = kw.get("downloaded", 0)
        self.segments = kw.get("segments", [])      # [[start, end, done], ...]
        self.resumable = kw.get("resumable", True)
        self.error = kw.get("error", "")
        self.quality = kw.get("quality", "Best")
        self.added = kw.get("added", time.time())
        self.headers = kw.get("headers") or {}      # Cookie/Referer from the browser
        self.name_hint = kw.get("name_hint", "")
        self.finished = kw.get("finished", 0)
        self.thumb = kw.get("thumb") or youtube_thumb(self.url)   # picture shown in the list
        self.queue = kw.get("queue", "main")          # "main" (starts now) or "scheduled"
        self.start_at = kw.get("start_at", 0) or 0    # its own start time (unix time), 0 = whenever
        self.container = kw.get("container", "")      # video: mp4/webm, audio: mp3/m4a
        self.subs_lang = kw.get("subs_lang", "")      # subtitles language code, "" = none
        self.subs_embed = kw.get("subs_embed", True)
        self.expected_hash = kw.get("expected_hash", "")
        self.hash_ok = kw.get("hash_ok")              # None = not checked
        self.sort = kw.get("sort", False)             # put into a folder by file type
        self.error_code = kw.get("error_code", "")    # "expired" when the link needs refreshing
        self.limit = kw.get("limit", 0)               # channel: only the latest N videos
        # runtime only
        self.speed = 0.0
        self.phase = ""                               # after the download: "merge", "cover"... (videos)
        self.requeue = False                          # stopped by the schedule, not by the user
        self.stop_event = threading.Event()
        self.lock = threading.Lock()

    def to_dict(self):
        with self.lock:
            return {f: getattr(self, f) for f in self.FIELDS}

    @property
    def progress(self):
        return (self.downloaded / self.size * 100) if self.size else 0.0


class Manager:
    def __init__(self, max_parallel=3, connections=8):
        self.max_parallel = max_parallel
        self.connections = connections
        self.tasks = []
        self.lock = threading.RLock()
        self.save_lock = threading.Lock()
        self.workers = {}
        self.on_event = None          # callback(event, task) for "done" / "error"
        self.closing = False
        self.hold_scheduled = False   # True outside the schedule window
        self.sort_folders = False
        os.makedirs(APP_DIR, exist_ok=True)
        self.load()
        threading.Thread(target=self._loop, daemon=True).start()

    # ---------- persistence ----------
    def load(self):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        self.max_parallel = data.get("max_parallel", self.max_parallel)
        self.connections = data.get("connections", self.connections)
        for d in data.get("tasks", []):
            t = Task(**d)
            if t.status == RUNNING:       # was running when the app closed -> auto resume
                t.status = QUEUED
            self.tasks.append(t)

    def save(self):
        with self.lock:
            data = {"max_parallel": self.max_parallel, "connections": self.connections,
                    "tasks": [t.to_dict() for t in self.tasks]}
        with self.save_lock:
            tmp = STATE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            for _ in range(5):  # antivirus/indexer can briefly lock the file on Windows
                try:
                    os.replace(tmp, STATE_FILE)
                    break
                except PermissionError:
                    time.sleep(0.1)

    # ---------- public API ----------
    def add(self, url, dest_dir=None, quality="Best", title="", kind=None, headers=None,
            name_hint="", **extra):
        # "auto": a link typed or pasted in Boltly. When it starts, a page of a site yt-dlp knows
        # (LinkedIn, Vimeo...) becomes a video; anything else is downloaded as a file.
        kind = kind or ("yt" if is_youtube(url) else "auto")
        t = Task(url=url, dest_dir=dest_dir or DEFAULT_DIR, quality=quality,
                 title=title or name_hint or url, kind=kind, headers=headers or {},
                 name_hint=name_hint, **extra)
        with self.lock:
            self.tasks.append(t)
        self.save()
        return t

    def find_duplicate(self, url, kind=None, quality=None, container=None):
        """An existing download of the same thing: same YouTube video (or same link) AND the same
        kind of file. The same video as MP3 next to an MP4, or in another quality, is a different
        file, not a repeat. quality/container None = don't compare them (any copy counts)."""
        vid = youtube_id(url)
        key = url.split("#")[0]

        def form(q, c):
            audio = (q or "").startswith("Audio") or (c or "") in ("mp3", "m4a")
            if audio:
                return ("audio", c or ("m4a" if "M4A" in (q or "") else "mp3"))
            return ("video", c or "mp4", q or "Best")
        want = form(quality, container) if quality is not None or container is not None else None
        for t in self.tasks:
            same = (vid and youtube_id(t.url) == vid) or (not vid and t.url.split("#")[0] == key)
            if not same:
                continue
            if want is None or t.kind != "yt" or form(t.quality, t.container) == want:
                return t
        return None

    def reorder(self, ids):
        """New order for the queue (top first). Tasks not listed keep their place after."""
        with self.lock:
            by = {t.id: t for t in self.tasks}
            first = [by[i] for i in ids if i in by]
            rest = [t for t in self.tasks if t.id not in set(ids)]
            self.tasks = first + rest
        self.save()

    def set_queue(self, t, queue):
        t.queue = "scheduled" if queue == "scheduled" else "main"
        if t.queue == "scheduled" and self.hold_scheduled and t.status == RUNNING:
            t.requeue = True
            t.stop_event.set()

    def apply_hold(self, hold):
        """Schedule window closed: stop scheduled downloads (they wait as 'queued')."""
        self.hold_scheduled = hold
        if hold:
            for t in self.tasks:
                if t.queue == "scheduled" and t.status == RUNNING:
                    t.requeue = True
                    t.stop_event.set()

    def refresh_link(self, t, url, headers=None):
        """Give a download a new link and continue where it stopped.
        Returns "" or a reason it can't be used."""
        if t.kind != "http":
            t.url = url
        else:
            probe = Task(url=url, headers=headers if headers is not None else t.headers)
            try:
                size, resumable, _, ctype = _probe(probe)
            except Exception as e:  # noqa: BLE001
                return str(e)[:200]
            if "text/html" in ctype and size < 1024 * 1024:
                return "html"
            if t.size and size and size != t.size:
                return "size"
            t.url = url
            if headers is not None:
                t.headers = headers
        t.error_code, t.error = "", ""
        if t.status in (ERROR, PAUSED):
            t.status = QUEUED
        self.save()
        return ""

    def pause(self, t):
        if t.status in (RUNNING, QUEUED):
            t.stop_event.set()
            if t.status == QUEUED:
                t.status = PAUSED

    def resume(self, t):
        if t.status == QUEUED and t.start_at:          # waiting for its time: start it now
            t.start_at = 0
            self.save()
            return
        if t.status in (PAUSED, ERROR):
            t.start_at = 0                               # started by hand: no more waiting
            t.error = ""
            if t.error_code in ("novideo", "login"):
                t.error_code = ""
            t.status = QUEUED

    def remove(self, t, delete_file=False):
        t.stop_event.set()
        w = self.workers.get(t.id)
        if w:
            w.join(timeout=5)
        with self.lock:
            if t in self.tasks:
                self.tasks.remove(t)
        if delete_file and t.filename:
            for p in (t.filename, t.filename + ".part"):
                try:
                    os.remove(p)
                except OSError:
                    pass
        self.save()

    def shutdown(self):
        """Stop everything but mark running tasks so they resume on next start."""
        self.closing = True
        running = [t for t in self.tasks if t.status == RUNNING]
        for t in running:
            t.stop_event.set()
        for t in running:
            w = self.workers.get(t.id)
            if w:
                w.join(timeout=5)
            t.status = QUEUED
        self.save()

    # ---------- scheduler ----------
    def _loop(self):
        last_save = 0
        last = {}
        while not self.closing:
            with self.lock:
                active = [t for t in self.tasks if t.status == RUNNING]
                for t in self.tasks:
                    if len(active) >= self.max_parallel:
                        break
                    if t.status == QUEUED and t.id not in self.workers and \
                            not (t.queue == "scheduled" and self.hold_scheduled) and \
                            not (t.start_at and t.start_at > time.time()):     # waits for its time
                        self._start(t)
                        active.append(t)
            now = time.time()
            for t in list(self.tasks):
                # Speed = bytes over the last ~4 s, for files and videos alike. (yt-dlp's own
                # number restarts with every piece of a video, so it jumped between 0 and peaks.)
                if t.status != RUNNING:
                    t.speed = 0
                    last.pop(t.id, None)
                    continue
                hist = last.setdefault(t.id, [])
                if hist and t.downloaded < hist[-1][1]:
                    hist.clear()                      # restarted from the beginning
                hist.append((now, t.downloaded))
                while len(hist) > 2 and now - hist[0][0] > SPEED_WINDOW:
                    hist.pop(0)
                if len(hist) >= 2 and hist[-1][0] > hist[0][0]:
                    inst = (hist[-1][1] - hist[0][1]) / (hist[-1][0] - hist[0][0])
                    t.speed = inst if not t.speed else t.speed * 0.5 + inst * 0.5
            if now - last_save > 2:
                last_save = now
                try:
                    self.save()
                except OSError:
                    pass
            time.sleep(0.5)

    def _start(self, t):
        t.stop_event = threading.Event()
        t.status = RUNNING
        target = _run_yt if t.kind == "yt" else _run_http
        th = threading.Thread(target=self._wrap, args=(target, t), daemon=True)
        self.workers[t.id] = th
        th.start()

    def _wrap(self, fn, t):
        try:
            fn(self, t)
            if t.stop_event.is_set() and t.status == RUNNING:
                t.status = PAUSED
        except Stopped:
            t.status = PAUSED
        except LinkExpired as e:
            t.status = ERROR
            t.error_code = "expired"
            t.error = str(e)[:300]
        except Exception as e:  # noqa: BLE001
            if t.stop_event.is_set():
                t.status = PAUSED
            else:
                t.status = ERROR
                t.error = str(e)[:300]
        finally:
            t.speed = 0
            t.phase = ""
            if t.requeue and t.status in (PAUSED, RUNNING):
                t.status = QUEUED              # the schedule stopped it, it will continue later
            t.requeue = False
            self.workers.pop(t.id, None)
            if t.status == DONE and t.expected_hash and t.filename and os.path.exists(t.filename):
                algo = guess_algo(t.expected_hash)
                if algo:
                    t.hash_ok = file_hash(t.filename, algo) == t.expected_hash.strip().lower()
            if t.status == DONE:
                t.headers = {}
                t.finished = time.time()
            if self.on_event and t.status in (DONE, ERROR) and not self.closing:
                try:
                    self.on_event(t.status, t)
                except Exception:  # noqa: BLE001
                    pass
            if not self.closing:
                try:
                    self.save()
                except OSError:
                    pass


# ---------------- speed limit ----------------

class RateLimiter:
    """One shared budget (bytes/second) for every connection of every download."""

    def __init__(self):
        self.rate = 0           # 0 = unlimited
        self.tokens = 0.0
        self.stamp = time.monotonic()
        self.lock = threading.Lock()

    def set_rate(self, bytes_per_sec):
        with self.lock:
            self.rate = max(0, int(bytes_per_sec or 0))
            self.tokens = 0.0
            self.stamp = time.monotonic()

    def chunk(self):
        """Read size: smaller pieces when limited, so the speed stays smooth."""
        r = self.rate
        return CHUNK if not r else max(4096, min(CHUNK, r // 10))

    def take(self, n, stop_event=None):
        while True:
            with self.lock:
                r = self.rate
                if not r:
                    return
                now = time.monotonic()
                cap = max(r * 0.3, n)                  # allow a short burst, not more
                self.tokens = min(cap, self.tokens + (now - self.stamp) * r)
                self.stamp = now
                if self.tokens >= n:
                    self.tokens -= n
                    return
                wait = (n - self.tokens) / r
            if stop_event is not None and stop_event.wait(min(wait, 0.25)):
                return
            if stop_event is None:
                time.sleep(min(wait, 0.25))


LIMITER = RateLimiter()
STEAL_MIN = 256 * 1024    # only split parts that still have > 512 KB left


# ---------------- HTTP downloads ----------------

def _open(url, start=None, end=None, timeout=30, headers=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    if start is not None:
        req.add_header("Range", f"bytes={start}-{'' if end is None else end}")
    try:
        return _opener.open(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404, 410):
            raise LinkExpired(f"HTTP {e.code}: the link has expired or needs a new one") from e
        raise


def _name_from_response(resp, url):
    cd = resp.headers.get("Content-Disposition")
    if cd:
        m = Message()
        m["content-disposition"] = cd
        name = m.get_filename()
        if name:
            return safe_name(name)
    path = urllib.parse.unquote(urllib.parse.urlparse(resp.geturl() or url).path)
    return safe_name(os.path.basename(path) or "download")


def _probe(t):
    resp = _open(t.url, 0, 0, headers=t.headers)
    try:
        ctype = resp.headers.get("Content-Type", "")
        name = safe_name(t.name_hint) if t.name_hint else _name_from_response(resp, t.url)
        if resp.status == 206:
            m = re.search(r"/(\d+)", resp.headers.get("Content-Range", ""))
            size = int(m.group(1)) if m else 0
            return size, size > 0, name, ctype
        return int(resp.headers.get("Content-Length") or 0), False, name, ctype
    finally:
        resp.close()


def _run_http(mgr, t):
    os.makedirs(t.dest_dir, exist_ok=True)
    if t.kind == "auto":
        # A link to a file (…/setup.exe, …/movie.mp4): download it at once. Only pages are
        # checked against yt-dlp's list of video sites (loading that list takes a second).
        ext = os.path.splitext(urllib.parse.urlparse(t.url).path)[1].lower().lstrip(".")
        page = not ext or ext in ("html", "htm", "php", "asp", "aspx", "jsp", "cfm")
        if page:
            from ytdl import site_supported
            t.kind = "yt" if site_supported(t.url) else "http"
        else:
            t.kind = "http"
        if t.kind == "yt":
            return _run_yt(mgr, t)
    if not t.filename:
        try:
            size, resumable, name, ctype = _probe(t)
        except (urllib.error.HTTPError, LinkExpired) as e:
            # Some sites refuse anything that isn't a browser (LinkedIn answers 999, others 403).
            # If the link is a page rather than a file, yt-dlp may still find the video on it.
            code = getattr(e, "code", None) or getattr(e.__cause__, "code", None)
            page = not os.path.splitext(urllib.parse.urlparse(t.url).path)[1]
            if code in (403, 999) and page and not t.headers.get("Cookie"):
                t.kind = "yt"
                return _run_yt(mgr, t)
            raise
        if "text/html" in ctype and not os.path.splitext(name)[1]:
            # Looks like a web page, not a file: let yt-dlp try (Facebook, Vimeo, ...)
            t.kind = "yt"
            return _run_yt(mgr, t)
        t.size, t.resumable = size, resumable
        if t.sort:                             # Videos / Music / Programs ... by file type
            from categories import EXT_CATEGORY
            ext = os.path.splitext(name)[1].lower().lstrip(".")
            t.dest_dir = os.path.join(t.dest_dir, folder_for(EXT_CATEGORY.get(ext, "other")))
            os.makedirs(t.dest_dir, exist_ok=True)
        with _NAME_LOCK:
            # pick a free name AND create its .part file at once, so two downloads with the
            # same name starting together can't both choose "name.zip"
            t.filename = unique_path(os.path.join(t.dest_dir, name))
            with open(t.filename + ".part", "wb") as f:
                if resumable:
                    f.truncate(size)
        t.title = os.path.basename(t.filename)
        if resumable:
            n = mgr.connections if size >= MIN_SPLIT else 1
            step = size // n
            t.segments = [[i * step, (size - 1 if i == n - 1 else (i + 1) * step - 1), 0]
                          for i in range(n)]
        mgr.save()

    part = t.filename + ".part"
    if not t.resumable:
        t.downloaded = 0
        _single_stream(t, part)
    else:
        if not os.path.exists(part):
            for s in t.segments:
                s[2] = 0
            with open(part, "wb") as f:
                f.truncate(t.size)
        t.downloaded = sum(s[2] for s in t.segments)
        _segmented(t, part, mgr.connections if t.size >= MIN_SPLIT else 1)

    if t.stop_event.is_set():
        raise Stopped()
    os.replace(part, t.filename)
    t.downloaded = t.size or t.downloaded
    t.status = DONE


def _single_stream(t, part):
    resp = _open(t.url, headers=t.headers)
    with resp, open(part, "wb") as f:
        while True:
            if t.stop_event.is_set():
                raise Stopped()
            buf = resp.read(LIMITER.chunk())
            if not buf:
                break
            f.write(buf)
            t.downloaded += len(buf)
            LIMITER.take(len(buf), t.stop_event)
    if not t.size:
        t.size = t.downloaded


def _left(seg):
    return seg[1] - (seg[0] + seg[2]) + 1


def _segmented(t, part, connections=8):
    """Download t.segments with `connections` parallel connections.

    Like IDM: when a connection runs out of work it takes over the second half of the
    biggest part still downloading, so no connection sits idle while one slow part holds
    the file back. Segments are [start, end, done] and are saved, so resume still works.
    """
    errors = []
    busy = set()   # indexes of segments a connection is working on

    def claim():
        with t.lock:
            for i, s in enumerate(t.segments):
                if i not in busy and _left(s) > 0:
                    busy.add(i)
                    return i
            # nothing free: split the biggest part another connection is still on
            cands = [i for i in busy if _left(t.segments[i]) > 2 * STEAL_MIN]
            if not cands:
                return None
            s = t.segments[max(cands, key=lambda i: _left(t.segments[i]))]
            mid = s[0] + s[2] + _left(s) // 2
            t.segments.append([mid, s[1], 0])
            s[1] = mid - 1               # the other connection stops when it reaches this
            busy.add(len(t.segments) - 1)
            return len(t.segments) - 1

    def fetch(f, i):
        retries = 0
        seg = t.segments[i]
        while _left(seg) > 0:
            if t.stop_event.is_set():
                return
            try:
                resp = _open(t.url, seg[0] + seg[2], seg[1], headers=t.headers)
                if resp.status != 206:
                    raise IOError("server stopped accepting ranges")
                with resp:
                    while True:
                        if t.stop_event.is_set():
                            return
                        with t.lock:
                            want = min(LIMITER.chunk(), _left(seg))
                        if want <= 0:
                            break        # done, or the end moved because the part was split
                        buf = resp.read(want)
                        if not buf:
                            break
                        with t.lock:     # the end may have moved while reading
                            n = min(len(buf), _left(seg))
                            pos = seg[0] + seg[2]
                        if n <= 0:
                            break
                        f.seek(pos)
                        f.write(buf[:n])
                        with t.lock:
                            seg[2] += n
                            t.downloaded += n
                        LIMITER.take(n, t.stop_event)
                retries = 0
            except LinkExpired as e:
                errors.append(e)
                return
            except Exception as e:  # noqa: BLE001  network hiccup -> retry with backoff
                retries += 1
                if retries > 30:
                    errors.append(e)
                    return
                if t.stop_event.wait(min(2 * retries, 20)):
                    return

    def worker():
        with open(part, "r+b") as f:
            while not t.stop_event.is_set() and not errors:
                i = claim()
                if i is None:
                    break
                fetch(f, i)
            f.flush()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, connections))]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    if errors and not t.stop_event.is_set():
        raise errors[0]
    if not t.stop_event.is_set() and any(_left(s) > 0 for s in t.segments):
        raise IOError("download stopped before the file was complete")


def _run_yt(mgr, t):
    from ytdl import download_video
    download_video(mgr, t)
