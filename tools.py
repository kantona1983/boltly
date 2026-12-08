"""Helper programs for videos: ffmpeg (join picture + sound, MP3, covers) and a JavaScript
runtime (Deno, needed by YouTube).

Boltly keeps its own copies in TOOLS_DIR. If a copy is already on the computer (PATH, winget,
Homebrew) that one is used and nothing is downloaded. Missing ones are downloaded from the
official builds, checked against their published SHA-256, and unpacked with the system `tar`
(bsdtar: zip and 7z, on Windows 10+ and macOS). The Windows installer does the same during
setup (installer.iss); the app does it on first start (macOS) or when something is missing,
and checks Boltly's own copies for new versions once a week.
"""
import glob
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import time
import urllib.request

from plat import IS_MAC, IS_WIN, NO_WINDOW, app_data_dir

EXE = ".exe" if IS_WIN else ""
_LOCAL = os.environ.get("LOCALAPPDATA", "")
_WINGET_LINKS = os.path.join(_LOCAL, "Microsoft", "WinGet", "Links")
_WINGET_PKGS = os.path.join(_LOCAL, "Microsoft", "WinGet", "Packages")
# Apps started from the Dock/Finder get a minimal PATH without Homebrew, so look there too.
_MAC_DIRS = ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.deno/bin"),
             os.path.expanduser("~/.bun/bin")]

if os.environ.get("BOLTLY_TOOLS_DIR"):
    TOOLS_DIR = os.environ["BOLTLY_TOOLS_DIR"]
elif IS_WIN:      # not in Roaming: these are big and belong to this PC
    TOOLS_DIR = os.path.join(_LOCAL or os.path.expanduser("~"), "Boltly", "tools")
else:
    TOOLS_DIR = os.path.join(app_data_dir(), "tools")
STATE = os.path.join(TOOLS_DIR, "tools.json")
UPDATE_EVERY = 7 * 24 * 3600
TOOLS = ("ffmpeg", "deno")
UA = {"User-Agent": "Boltly"}


# ---------------------------------------------------------------- finding them
def _own(tool, exe):
    """Boltly's own copy (unpacked archives keep their folders, so search inside)."""
    hits = [p for p in glob.glob(os.path.join(TOOLS_DIR, tool, "**", exe + EXE), recursive=True)
            if os.path.isfile(p)]
    return hits[0] if hits else None


def _which(exe, package_globs=()):
    p = shutil.which(exe)
    if p:
        return p
    if IS_MAC:
        for d in _MAC_DIRS:
            cand = os.path.join(d, exe)
            if os.access(cand, os.X_OK):
                return cand
        return None
    cand = os.path.join(_WINGET_LINKS, exe + EXE)
    if os.path.exists(cand):
        return cand
    for g in package_globs:  # installed this session -> PATH of this process not updated yet
        hits = glob.glob(os.path.join(_WINGET_PKGS, g), recursive=True)
        if hits:
            return hits[0]
    return None


def find_ffmpeg():
    return _own("ffmpeg", "ffmpeg") or _which("ffmpeg", ("Gyan.FFmpeg*/**/bin/ffmpeg.exe",))


def find_js_runtimes():
    found = {}
    deno = _own("deno", "deno") or _which("deno", ("DenoLand.Deno*/**/deno.exe",))
    if deno:
        found["deno"] = {"path": deno}
    for name in ("node", "bun"):
        p = _which(name)
        if p:
            found[name] = {"path": p}
    return found


def missing():
    """Tools that are nowhere on this computer (so videos can't be fully handled)."""
    out = []
    if not find_ffmpeg():
        out.append("ffmpeg")
    if not find_js_runtimes():
        out.append("deno")
    return out


def own_tools():
    """Tools Boltly downloaded itself (only those are updated by Boltly)."""
    return [t for t in TOOLS if _own(t, t)]


# ---------------------------------------------------------------- where they come from
def _arch():
    m = platform.machine().lower()
    return "arm64" if m in ("arm64", "aarch64") else "x86_64"


def _mac_ffmpeg_build(arch):
    """Newest release build id on ffmpeg.martin-riedl.de, e.g. '1795207104_9.1'."""
    page = _get(f"https://ffmpeg.martin-riedl.de/info/history/macos/{arch}/release").decode("utf-8", "replace")
    m = re.search(rf"/info/detail/macos/{arch}/(\d+_[\w.]+)", page)
    if not m:
        raise RuntimeError("ffmpeg build list not readable")
    return m.group(1)


def sources(tool):
    """[(archive url, sha256 url)] for this computer."""
    if tool == "deno":
        if IS_WIN:
            name = "deno-x86_64-pc-windows-msvc.zip"
        else:
            name = f"deno-{'aarch64' if _arch() == 'arm64' else 'x86_64'}-apple-darwin.zip"
        url = "https://github.com/denoland/deno/releases/latest/download/" + name
        return [(url, url + ".sha256sum")]
    if IS_WIN:
        url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.7z"
        return [(url, url + ".sha256")]
    arch = "arm64" if _arch() == "arm64" else "amd64"
    base = f"https://ffmpeg.martin-riedl.de/download/macos/{arch}/{_mac_ffmpeg_build(arch)}/"
    return [(base + f, base + f + ".sha256") for f in ("ffmpeg.zip", "ffprobe.zip")]


# ---------------------------------------------------------------- downloading
def _get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def _sha_of(text):
    m = re.search(r"\b[0-9a-fA-F]{64}\b", text.decode("utf-8", "replace") if isinstance(text, bytes) else text)
    if not m:
        raise RuntimeError("no checksum published")
    return m.group(0).lower()


def _download(url, dest, progress, done, total_hint):
    h = hashlib.sha256()
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        size = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            got += len(chunk)
            if progress and size:
                progress(min(0.99, (done + got / size) / total_hint))
    return h.hexdigest()


def _tar():
    if IS_WIN:   # Windows' own bsdtar (Git's GNU tar can't open 7z)
        p = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe")
        if os.path.exists(p):
            return p
    return shutil.which("tar") or "tar"


def _load_state():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(s):
    os.makedirs(TOOLS_DIR, exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE)


def install(tool, progress=None):
    """Download, check and unpack one tool into TOOLS_DIR/<tool>. Blocking.
    progress(fraction 0..1) is called while downloading. Returns (ok, message)."""
    if tool not in TOOLS:
        return False, f"unknown tool {tool}"
    work = os.path.join(TOOLS_DIR, f".{tool}.work")
    new = os.path.join(TOOLS_DIR, f".{tool}.new")
    try:
        parts = sources(tool)
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(new, ignore_errors=True)
        os.makedirs(work)
        os.makedirs(new)
        shas = []
        for i, (url, sha_url) in enumerate(parts):
            want = _sha_of(_get(sha_url))
            arc = os.path.join(work, f"{i}-" + url.rsplit("/", 1)[-1])
            got = _download(url, arc, progress, i, len(parts))
            if got != want:
                raise RuntimeError(f"checksum mismatch for {url.rsplit('/', 1)[-1]}")
            r = subprocess.run([_tar(), "-xf", arc, "-C", new], capture_output=True, text=True,
                               timeout=600, creationflags=NO_WINDOW)
            if r.returncode != 0:
                raise RuntimeError("unpack failed: " + (r.stderr or r.stdout).strip()[-200:])
            shas.append(want)
        exe = glob.glob(os.path.join(new, "**", tool + EXE), recursive=True)
        if not exe:
            raise RuntimeError(f"{tool}{EXE} not found in the download")
        if not IS_WIN:
            for p in glob.glob(os.path.join(new, "**", "*"), recursive=True):
                if os.path.isfile(p) and "." not in os.path.basename(p):
                    os.chmod(p, 0o755)
        with open(os.path.join(new, ".sha"), "w") as f:   # which build this is (the installer writes it too)
            f.write(",".join(shas))
        old = os.path.join(TOOLS_DIR, tool)
        shutil.rmtree(old, ignore_errors=True)
        os.replace(new, old)
        s = _load_state()
        s[tool] = {"checked": time.time()}
        _save_state(s)
        if progress:
            progress(1.0)
        return True, ""
    except Exception as e:  # noqa: BLE001
        return False, str(e)
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(new, ignore_errors=True)


def update_due(tool, now=None):
    s = _load_state().get(tool) or {}
    return (now or time.time()) - s.get("checked", 0) >= UPDATE_EVERY


def has_update(tool):
    """True when the published build differs from Boltly's copy (only for Boltly's own copies).
    Records the check time either way."""
    shafile = os.path.join(TOOLS_DIR, tool, ".sha")
    try:
        cur = open(shafile).read().strip().lower()
    except OSError:
        cur = ""
    latest = ",".join(_sha_of(_get(sha_url)) for _, sha_url in sources(tool))
    s = _load_state()
    s[tool] = {"checked": time.time()}
    _save_state(s)
    if not cur:                 # copy of unknown age: take it as current, compare from now on
        try:
            with open(shafile, "w") as f:
                f.write(latest)
        except OSError:
            pass
    return bool(cur) and latest != cur


winget_install = install  # old name
