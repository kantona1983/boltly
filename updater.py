"""Boltly updates itself from GitHub Releases.

A release must contain the installer for each system and a SHA256SUMS.txt file:
    Boltly-Setup-<ver>.exe, Boltly-<ver>-mac-arm64.dmg, Boltly-<ver>-mac-x86_64.dmg, SHA256SUMS.txt
(.github/workflows/build.yml publishes exactly that when you push a tag like v1.4.0).
The repository is set in version.py (UPDATE_REPO = "owner/name"); empty = updates off.
"""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

import plat
from engine import APP_DIR
from version import UPDATE_REPO, VERSION

DIR = os.path.join(APP_DIR, "updates")
META = os.path.join(DIR, "info.json")
CHECK_EVERY = 20 * 3600
_HDR = {"User-Agent": "Boltly-updater", "Accept": "application/vnd.github+json"}


def api_url():
    return os.environ.get("FLASHDM_UPDATE_API") or (
        f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest" if UPDATE_REPO else "")


def _ver(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or "")) or (0,)


def _meta():
    try:
        with open(META, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_meta(**kw):
    m = _meta()
    m.update(kw)
    os.makedirs(DIR, exist_ok=True)
    with open(META, "w", encoding="utf-8") as f:
        json.dump(m, f)


def _get(url, timeout=30):
    with urllib.request.urlopen(urllib.request.Request(url, headers=_HDR), timeout=timeout) as r:
        return r.read()


def asset_name(version):
    if plat.IS_MAC:
        arch = "arm64" if platform.machine() in ("arm64", "aarch64") else "x86_64"
        return f"Boltly-{version}-mac-{arch}.dmg"
    return f"Boltly-Setup-{version}.exe"


def ready():
    """A downloaded, checked update waiting to be installed: {"version", "path", "notes"} or None."""
    m = _meta()
    p = m.get("path")
    if p and os.path.exists(p) and _ver(m.get("version")) > _ver(VERSION):
        return {"version": m["version"], "path": p, "notes": m.get("notes", "")}
    return None


def check_and_download(force=False):
    """Returns (status, version, message). status: off | skipped | uptodate | ready | error."""
    url = api_url()
    if not url:
        return "off", VERSION, ""
    if not force and time.time() - _meta().get("checked", 0) < CHECK_EVERY:
        r = ready()
        return ("ready", r["version"], "") if r else ("skipped", VERSION, "")
    tmp = None
    try:
        rel = json.loads(_get(url))
        latest = (rel.get("tag_name") or "").lstrip("vV")
        if _ver(latest) <= _ver(VERSION):
            _save_meta(checked=time.time())
            return "uptodate", VERSION, ""
        r = ready()
        if r and r["version"] == latest:
            return "ready", latest, ""
        assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
        name = asset_name(latest)
        sums_name = next((n for n in assets if n.upper().startswith("SHA256SUMS")), None)
        if name not in assets or not sums_name:
            raise IOError(f"{name} or SHA256SUMS.txt is missing from the release")
        sums = _get(assets[sums_name]).decode("utf-8", "replace")
        want = next((ln.split()[0].lower() for ln in sums.splitlines()
                     if ln.split() and ln.split()[-1].lstrip("*") == name), None)
        if not want:
            raise IOError("no checksum published for " + name)
        os.makedirs(DIR, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=DIR, suffix=".part")
        h = hashlib.sha256()
        with os.fdopen(fd, "wb") as f, urllib.request.urlopen(
                urllib.request.Request(assets[name], headers=_HDR), timeout=60) as resp:
            while True:
                b = resp.read(1 << 20)
                if not b:
                    break
                h.update(b)
                f.write(b)
        if h.hexdigest() != want:
            raise IOError("the download did not match the published checksum")
        final = os.path.join(DIR, name)
        os.replace(tmp, final)
        tmp = None
        for fn in os.listdir(DIR):                       # keep only the newest installer
            if fn != name and fn.endswith((".exe", ".dmg")):
                try:
                    os.remove(os.path.join(DIR, fn))
                except OSError:
                    pass
        _save_meta(version=latest, path=final, notes=(rel.get("body") or "")[:4000], checked=time.time())
        return "ready", latest, ""
    except Exception as e:  # noqa: BLE001
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return "error", VERSION, str(e)[:200]


def install(update):
    """Start the installer. Windows: the installer closes Boltly, updates it and reopens it.
    macOS: a helper script waits for Boltly to quit, swaps the app and reopens it."""
    path = update["path"]
    if plat.IS_WIN:
        subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], close_fds=True)
        return True
    app_path = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
    if not app_path.endswith(".app"):
        subprocess.Popen(["open", path])                 # running from source: just open the dmg
        return True
    script = f"""#!/bin/sh
while kill -0 {os.getpid()} 2>/dev/null; do sleep 0.5; done
MNT=$(mktemp -d)
hdiutil attach -nobrowse -quiet -mountpoint "$MNT" "{path}" || exit 1
rm -rf "{app_path}.old"; mv "{app_path}" "{app_path}.old"
ditto "$MNT/Boltly.app" "{app_path}" && rm -rf "{app_path}.old" || mv "{app_path}.old" "{app_path}"
hdiutil detach -quiet "$MNT"
open "{app_path}"
"""
    sp = os.path.join(DIR, "install-update.sh")
    with open(sp, "w") as f:
        f.write(script)
    os.chmod(sp, 0o755)
    subprocess.Popen(["/bin/sh", sp], start_new_session=True)
    return True
