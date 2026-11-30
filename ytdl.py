"""YouTube (and other video sites) through yt-dlp: videos, playlists, channels.

Per download you can pick the quality, the file type (MP4/WebM video, MP3/M4A audio) and
subtitles; the cover picture and title/channel are written into the file.
"""
import os
import re
import urllib.parse

from engine import DONE, Stopped, safe_name
from tools import find_ffmpeg, find_js_runtimes

# Quick choices in the link box (the "Choose…" dialog offers every height the video has)
QUALITIES = {
    "Best": None, "1080p": 1080, "720p": 720, "480p": 480, "360p": 360,
    "Audio (MP3)": "mp3", "Audio (M4A)": "m4a",
}
AUDIO = {"Audio (MP3)": "mp3", "Audio (M4A)": "m4a"}
EMBED_META = {"on": True}      # cover picture + title/channel inside the file (setting)


class _Quiet:
    def debug(self, msg):
        pass

    def info(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


def site_supported(url):
    """True if yt-dlp has an extractor made for this site (not just its generic page reader).
    yt-dlp knows 1800+ sites: LinkedIn, Vimeo, Facebook, Dailymotion, Twitch, Reddit..."""
    try:
        from yt_dlp.extractor import gen_extractor_classes
        return any(ie.ie_key() != "Generic" and ie.suitable(url) for ie in gen_extractor_classes())
    except Exception:  # noqa: BLE001
        return False


def _site_headers(headers):
    """The browser's cookies for this site, its name and the page (from the extension). With them
    yt-dlp sees the page the way you do, including videos that need you signed in."""
    out = {}
    for k in ("Cookie", "User-Agent", "Referer"):
        if (headers or {}).get(k):
            out[k] = headers[k]
    return out


def _base_opts(headers=None):
    from engine import proxy_for_ytdlp
    runtimes = find_js_runtimes()
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logger": _Quiet(),
        "retries": 20,
        "fragment_retries": 20,
        "continuedl": True,
        "socket_timeout": 30,
        "windowsfilenames": True,
    }
    if runtimes:
        opts["js_runtimes"] = runtimes
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    proxy = proxy_for_ytdlp()
    if proxy is not None:
        opts["proxy"] = proxy
    h = _site_headers(headers)
    if h:
        # yt-dlp keeps a Cookie header to the site of the link (not sent to other sites)
        opts["http_headers"] = h
    return opts


def friendly_error(e):
    """(error_code, message) for the usual yt-dlp failures on non-YouTube sites."""
    s = str(e)
    # yt-dlp's own advice ("please report this issue on github...", "yt-dlp -U") means nothing here
    s = re.sub(r";?\s*please report this issue.*$", "", s, flags=re.I | re.S)
    s = re.sub(r"^ERROR:\s*", "", s).strip()
    if re.search(r"Unsupported URL|No video formats found|no video|There's no video", s, re.I):
        return "novideo", s
    if re.search(r"log ?in|logged[- ]?in|sign ?in|cookies|authenticat|private|members only|registered users", s, re.I):
        return "login", s
    return "", s


def preload():
    """Import yt-dlp in the background so the first video starts without delay."""
    import yt_dlp  # noqa: F401


def is_playlist_url(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    return "list" in q or "/playlist" in url


def is_channel_url(url):
    p = urllib.parse.urlparse(url)
    if "youtube.com" not in p.netloc.lower():
        return False
    return bool(re.match(r"^/(@[^/]+|channel/[^/]+|c/[^/]+|user/[^/]+)(/(videos|shorts|streams|featured)?)?/?$",
                         p.path))


def _channel_videos_url(url):
    p = urllib.parse.urlparse(url)
    path = p.path.rstrip("/")
    if not re.search(r"/(videos|shorts|streams)$", path):
        path = re.sub(r"/featured$", "", path) + "/videos"
    return urllib.parse.urlunparse(p._replace(path=path))


def playlist_items(url, limit=0):
    """Every video of a playlist for the "choose videos" box:
    {"title", "items": [{"url", "id", "title", "duration", "thumb"}, ...]}."""
    opts = _base_opts()
    opts.update({"extract_flat": "in_playlist", "noplaylist": False})
    if limit:
        opts["playlistend"] = int(limit)
    if is_channel_url(url):
        url = _channel_videos_url(url)
    import yt_dlp
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    items = []
    for e in info.get("entries") or []:
        if not e:
            continue
        vid = e.get("id") or ""
        vurl = e.get("url") or e.get("webpage_url") or ""
        if vurl and not vurl.startswith("http"):
            vurl = f"https://www.youtube.com/watch?v={vid}"
        if not vurl:
            continue
        thumbs = e.get("thumbnails") or []
        thumb = (min(thumbs, key=lambda x: abs((x.get("width") or 320) - 320)).get("url") if thumbs else "") \
            or (f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg" if vid and "youtube" in vurl else "")
        items.append({"url": vurl, "id": vid, "title": e.get("title") or vurl,
                      "duration": e.get("duration") or 0, "thumb": thumb})
    title = info.get("title") or info.get("channel") or info.get("uploader") or "Playlist"
    return {"title": re.sub(r"\s*-\s*Videos$", "", title), "items": items}


def expand_playlist(url, limit=0):
    """Return (title, [(video_url, title), ...]) for a playlist or a channel (newest first).
    limit: only the first N videos (0 = all)."""
    opts = _base_opts()
    opts.update({"extract_flat": "in_playlist", "noplaylist": False})
    if limit:
        opts["playlistend"] = int(limit)
    if is_channel_url(url):
        url = _channel_videos_url(url)
    import yt_dlp  # heavy (~0.8 s): loaded on first use, not at startup
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = []
    for e in info.get("entries") or []:
        if not e:
            continue
        vurl = e.get("url") or e.get("webpage_url")
        if vurl and not vurl.startswith("http"):
            vurl = f"https://www.youtube.com/watch?v={e.get('id')}"
        if vurl:
            entries.append((vurl, e.get("title") or vurl))
    title = info.get("title") or info.get("channel") or info.get("uploader") or "Playlist"
    title = re.sub(r"\s*-\s*Videos$", "", title)
    return safe_name(title), entries


# ---------------------------------------------------------------- choosing formats
def _height(quality):
    if quality in (None, "", "Best"):
        return None
    m = re.match(r"(\d{3,4})p", str(quality))
    return int(m.group(1)) if m else None


def build_format(quality, container, has_ffmpeg):
    """yt-dlp format string + whether it's audio-only."""
    audio = AUDIO.get(quality) or (container if container in ("mp3", "m4a") else "")
    if audio:
        if audio == "m4a":
            return "bestaudio[ext=m4a]/bestaudio/best", "m4a"
        return ("bestaudio/best" if has_ffmpeg else "bestaudio[ext=m4a]/bestaudio/best"), "mp3"
    h = _height(quality)
    hf = f"[height<={h}]" if h else ""
    if not has_ffmpeg:          # can't merge separate video+audio: one file with both
        return f"best{hf}/best", ""
    if container == "webm":
        return f"bv*{hf}[ext=webm]+ba[ext=webm]/bv*{hf}+ba/b{hf}/b", ""
    if container == "mp4":
        # H.264 first: it plays everywhere (AV1/VP9 only where H.264 doesn't exist, 2K/4K)
        return (f"bv*{hf}[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/bv*{hf}[ext=mp4]+ba[ext=m4a]/"
                f"bv*{hf}+ba/b{hf}/b"), ""
    return f"bv*{hf}+ba/b{hf}/b", ""


def _size(f, duration):
    s = f.get("filesize") or f.get("filesize_approx")
    if s:
        return int(s)
    tbr = f.get("tbr") or ((f.get("vbr") or 0) + (f.get("abr") or 0))
    return int(tbr * 1000 / 8 * duration) if tbr and duration else 0


def video_info(url, headers=None):
    """Everything the "Choose quality" dialog shows: sizes per quality/type and subtitles."""
    opts = _base_opts(headers)
    opts.update({"noplaylist": True, "skip_download": True})
    import yt_dlp
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    duration = info.get("duration") or 0
    fmts = info.get("formats") or []
    vids = [f for f in fmts if f.get("vcodec") not in (None, "none") and f.get("height")]
    auds = [f for f in fmts if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")]

    def best(lst, **cond):
        c = [f for f in lst if all(f.get(k) == v for k, v in cond.items())]
        return max(c, key=lambda f: (f.get("tbr") or 0, _size(f, duration)), default=None)

    a_m4a = best(auds, ext="m4a") or best(auds)
    a_webm = best(auds, ext="webm") or best(auds)
    a_any = best(auds)
    options = {"mp4": [], "webm": []}
    for h in sorted({f["height"] for f in vids}, reverse=True):
        for cont, aud in (("mp4", a_m4a), ("webm", a_webm)):
            at_h = [f for f in vids if f["height"] == h]
            v = (best([f for f in at_h if str(f.get("vcodec", "")).startswith("avc1")], ext="mp4")
                 if cont == "mp4" else None) or best(at_h, ext=cont) or (best(at_h) if cont == "mp4" else None)
            if not v:
                continue
            size = _size(v, duration)
            if v.get("acodec") in (None, "none") and aud:
                size += _size(aud, duration)
            options[cont].append({"q": f"{h}p", "h": h, "size": size, "fps": v.get("fps") or 0})
    if not options["mp4"] and not options["webm"]:   # sites that don't say the resolution
        top = max(fmts, key=lambda f: (f.get("height") or 0, f.get("tbr") or 0), default=None)
        options["mp4"].append({"q": "Best", "h": (top or {}).get("height") or 0,
                               "size": _size(top, duration) if top else 0})
    subs = []
    for code, lst in sorted((info.get("subtitles") or {}).items()):
        if code == "live_chat":
            continue
        subs.append({"code": code, "name": (lst[0].get("name") if lst else "") or code, "auto": False})
    have = {s["code"] for s in subs}
    for code, lst in sorted((info.get("automatic_captions") or {}).items()):
        if code.endswith("-orig") or code in ("ar", "en"):
            if code not in have:
                subs.append({"code": code, "name": (lst[0].get("name") if lst else "") or code, "auto": True})
    return {
        "title": info.get("title") or "", "channel": info.get("channel") or info.get("uploader") or "",
        "duration": duration, "thumb": info.get("thumbnail") or "",
        "options": options,
        "audio": {"mp3": _size(a_any, duration) if a_any else 0,
                  "m4a": _size(a_m4a, duration) if a_m4a else 0},
        "subs": subs, "ffmpeg": bool(find_ffmpeg()),
    }


# ---------------------------------------------------------------- downloading
def download_video(mgr, t):
    os.makedirs(t.dest_dir, exist_ok=True)
    # Progress must only go forward. A video usually comes as two files (video, then audio),
    # so the total is the size of BOTH, known before the download starts ("expected").
    # The total only ever grows (if the real size turns out bigger than the estimate).
    state = {"done": 0, "seen": set(), "expected": 0, "size": 0}

    def hook(d):
        if t.stop_event.is_set():
            raise Stopped()
        fn = d.get("filename")
        if not t.thumb:  # non-YouTube sites: take the picture yt-dlp found
            t.thumb = (d.get("info_dict") or {}).get("thumbnail") or ""
        if d["status"] == "downloading":
            t.phase = ""             # bytes are coming in: it's downloading (show the percentage)
            cur = d.get("downloaded_bytes") or 0
            got = state["done"] + cur
            if state["expected"]:
                size = max(state["expected"], got)
            elif d.get("total_bytes"):   # exact size of this file (not a guess)
                size = max(state["done"] + d["total_bytes"], got)
            else:
                # Only a guess from the first chunks (it starts tiny and keeps growing):
                # show no percentage rather than one that jumps around.
                size = 0
            if not size:
                t.size, t.downloaded = 0, got
                return               # (the speed is measured by the engine from t.downloaded)
            state["size"] = max(state["size"], size)
            t.size = state["size"]
            t.downloaded = min(max(t.downloaded, got), t.size)
        elif d["status"] == "finished" and fn not in state["seen"]:
            if fn and re.search(r"\.(vtt|srt|ass|ttml|srv\d|json3|jpg|jpeg|png|webp)$", fn, re.I):
                return               # subtitles / cover picture: not part of the progress
            state["seen"].add(fn)
            state["done"] += d.get("total_bytes") or d.get("downloaded_bytes") or 0
            state["size"] = max(state["size"], state["done"])
            t.downloaded, t.size = state["done"], state["size"]
            # every expected part is here: what's left is putting them together. (Not when the
            # total isn't known up front: then the next part may still be on its way.)
            if state["expected"] and t.downloaded >= state["expected"]:
                t.phase = "finish"

    # After the last byte, ffmpeg still has work (joining video + audio, MP3, cover, subtitles):
    # say so, instead of a download that sits at 100 %.
    # only the steps that run after the whole download (yt-dlp also runs small "fixup" and
    # "move files" steps between the parts: those must not hide the percentage)
    PHASES = {"Merger": "merge", "FFmpegMerger": "merge", "ExtractAudio": "audio", "FFmpegExtractAudio": "audio",
              "EmbedThumbnail": "cover", "FFmpegEmbedSubtitle": "subs", "EmbedSubtitle": "subs",
              "FFmpegMetadata": "meta", "Metadata": "meta"}

    def pp_hook(d):
        if d.get("status") == "started" and (d.get("postprocessor") or "") in PHASES:
            t.phase = PHASES[d["postprocessor"]]

    opts = _base_opts(t.headers)
    has_ffmpeg = "ffmpeg_location" in opts
    fmt, audio = build_format(t.quality, t.container, has_ffmpeg)
    from engine import LIMITER, RUNNING
    if LIMITER.rate:   # yt-dlp has its own limiter: give this video its share of the budget
        running = sum(1 for x in mgr.tasks if x.status == RUNNING) or 1
        opts["ratelimit"] = max(16 * 1024, LIMITER.rate // running)
    # a bare stream (.m3u8/.mpd from a page) has no title of its own ("master"): use the page's
    stream = re.search(r"\.(m3u8|mpd)(\?|$)", urllib.parse.urlparse(t.url).path + "?", re.I)
    name = (safe_name(t.title)[:150] + ".%(ext)s") if stream and t.title and t.title != t.url else "%(title).150B.%(ext)s"
    opts.update({
        "format": fmt,
        "outtmpl": os.path.join(t.dest_dir, name),
        "noplaylist": True,
        "progress_hooks": [hook],
        "postprocessor_hooks": [pp_hook],
    })
    t.phase = ""
    base = dict(opts)
    want_subs = bool(t.subs_lang) and not audio
    opts = _with_post(base, t, audio, has_ffmpeg, subs=want_subs)
    import yt_dlp  # heavy (~0.8 s): loaded on first use, not at startup
    try:
        info = _run(yt_dlp, opts, t, state)
    except yt_dlp.utils.DownloadError as e:
        # YouTube often refuses subtitles (HTTP 429 for auto-translated ones). That must not
        # cost you the video: download it without them, then try the subtitles once more.
        if not (want_subs and "subtitle" in str(e).lower()) or t.stop_event.is_set():
            code, _ = friendly_error(e)
            if code:
                t.error_code = code      # "novideo" / "login": the list explains what to do
            raise
        info = _run(yt_dlp, _with_post(base, t, audio, has_ffmpeg, subs=False), t, state)
        if t.stop_event.is_set():
            raise Stopped()
        if not _subs_later(yt_dlp, base, t, info, has_ffmpeg):
            t.error_code = "nosubs"
    if t.stop_event.is_set():
        raise Stopped()
    if info:
        t.title = info.get("title") or t.title
        reqs = info.get("requested_downloads") or []
        if reqs and reqs[0].get("filepath"):
            t.filename = reqs[0]["filepath"]
    if not t.size:
        t.size = t.downloaded
    t.downloaded = t.size
    t.status = DONE


def _with_post(base, t, audio, has_ffmpeg, subs):
    """yt-dlp options with the post-processing steps (audio, subtitles, cover, info)."""
    opts = dict(base)
    pps = []
    meta = EMBED_META["on"] and has_ffmpeg
    if subs:
        # WebM only holds WebVTT subtitles; MP4 takes SRT (stored as mov_text)
        opts.update({"writesubtitles": True, "writeautomaticsub": True, "subtitleslangs": [t.subs_lang],
                     "subtitlesformat": "vtt/best" if t.container == "webm" else "srt/vtt/best",
                     "sleep_interval_subtitles": 1})
        if t.subs_embed and has_ffmpeg:
            pps.append({"key": "FFmpegEmbedSubtitle", "already_have_subtitle": False})
        elif has_ffmpeg:
            pps.append({"key": "FFmpegSubtitlesConvertor", "format": "srt", "when": "before_dl"})
    if audio and has_ffmpeg:
        codec = "mp3" if audio == "mp3" else "m4a"
        pps.insert(0, {"key": "FFmpegExtractAudio", "preferredcodec": codec, "preferredquality": "192"})
    elif has_ffmpeg:
        opts["merge_output_format"] = "webm" if t.container == "webm" else "mp4"
    if meta:
        pps.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": not audio})
        if audio or t.container != "webm":     # WebM can't hold a cover picture
            opts["writethumbnail"] = True
            pps.insert(0, {"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})
            pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
    if pps:
        opts["postprocessors"] = pps
    return opts


def _run(yt_dlp, opts, t, state):
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(t.url, download=False)       # pick formats, learn sizes
        if t.stop_event.is_set():
            raise Stopped()
        parts = (info or {}).get("requested_formats") or [info or {}]
        duration = (info or {}).get("duration") or 0
        sizes = [_size(p, duration) for p in parts]
        if sizes and all(sizes) and not state["expected"]:
            state["expected"] = state["size"] = sum(sizes)
            t.size = state["size"]
            t.downloaded = min(t.downloaded, t.size)
        t.title = (info or {}).get("title") or t.title
        return ydl.process_ie_result(info, download=True)


def _subs_later(yt_dlp, base, t, info, has_ffmpeg):
    """Second try for subtitles after the video is saved; embeds them if asked. True if done."""
    import glob
    import subprocess
    reqs = (info or {}).get("requested_downloads") or []
    video = reqs[0].get("filepath") if reqs else ""
    if not video or not os.path.exists(video):
        return False
    stem = os.path.splitext(video)[0]
    webm = video.lower().endswith(".webm")
    opts = dict(base, skip_download=True, writesubtitles=True, writeautomaticsub=True,
                subtitleslangs=[t.subs_lang], subtitlesformat="vtt/best" if webm else "srt/vtt/best",
                outtmpl=stem + ".%(ext)s", progress_hooks=[], postprocessors=[])
    opts.pop("format", None)
    for wait in (3, 10):                       # YouTube's limit usually clears after a few seconds
        if t.stop_event.wait(wait):
            return False
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([t.url])
        except yt_dlp.utils.DownloadError:
            continue
        found = [f for f in glob.glob(glob.escape(stem) + ".*") if f.lower().endswith((".srt", ".vtt"))]
        if not found:
            continue
        sub = found[0]
        if not (t.subs_embed and has_ffmpeg):
            return True                        # kept as a file next to the video
        out = stem + ".subs" + os.path.splitext(video)[1]
        cmd = [base["ffmpeg_location"], "-y", "-loglevel", "error", "-i", video, "-i", sub,
               "-map", "0", "-map", "1", "-c", "copy", "-c:s", "webvtt" if webm else "mov_text", out]
        r = subprocess.run(cmd, capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
        if r.returncode == 0 and os.path.exists(out):
            os.replace(out, video)
            try:
                os.remove(sub)
            except OSError:
                pass
            return True
        return True                            # embedding failed: the subtitle file is still there
    return False
