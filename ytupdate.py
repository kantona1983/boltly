"""Keep yt-dlp up to date without reinstalling Boltly.

YouTube changes often and old yt-dlp versions stop working. The official release ships
"yt-dlp" as a Python zip archive; we download it (checked against the published SHA-256),
keep it in the app's data folder, and load `yt_dlp` from it instead of the bundled copy.
The new version is used from the next start (yt-dlp may already be loaded in this one).
"""
import hashlib
import importlib.abc
import importlib.metadata
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
import zipfile
import zipimport

from engine import APP_DIR

DIR = os.path.join(APP_DIR, "ytdlp")
ZIP = os.path.join(DIR, "yt-dlp.zip")
META = os.path.join(DIR, "info.json")
RELEASE_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
ASSET, SUMS = "yt-dlp", "SHA2-256SUMS"
CHECK_EVERY = 20 * 3600
_HDR = {"User-Agent": "Boltly-updater", "Accept": "application/vnd.github+json"}

_active = None   # version in use this run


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


def bundled_version():
    try:
        return importlib.metadata.version("yt-dlp")
    except importlib.metadata.PackageNotFoundError:
        return "0"


def downloaded_version():
    return _meta().get("version") if os.path.exists(ZIP) else None


class _ZipFirst(importlib.abc.MetaPathFinder):
    """Load the given top-level packages from the downloaded zip, ahead of the bundled copy
    (PyInstaller's own importer would otherwise always win)."""

    def __init__(self, archive, tops):
        self.archive, self.tops = archive, set(tops)

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] not in self.tops:
            return None
        parent = os.path.join(self.archive, *name.split(".")[:-1])
        try:
            return zipimport.zipimporter(parent).find_spec(name)
        except zipimport.ZipImportError:
            return None


def activate():
    """Call once at startup, before anything imports yt_dlp. Returns the version in use."""
    global _active
    bundled, newer = bundled_version(), downloaded_version()
    _active = bundled
    if newer and _ver(newer) > _ver(bundled) and "yt_dlp" not in sys.modules:
        try:
            with zipfile.ZipFile(ZIP) as z:
                names = z.namelist()
            tops = [t for t in ("yt_dlp", "yt_dlp_ejs") if f"{t}/__init__.py" in names]
            if "yt_dlp" in tops:
                sys.meta_path.insert(0, _ZipFirst(ZIP, tops))
                _active = newer
        except (OSError, zipfile.BadZipFile):
            pass
    return _active


def active_version():
    return _active or bundled_version()


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers=_HDR)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def check_and_update(force=False):
    """Returns (status, version, message). status: 'uptodate' | 'updated' | 'skipped' | 'error'."""
    m = _meta()
    if not force and time.time() - m.get("checked", 0) < CHECK_EVERY:
        return "skipped", active_version(), ""
    try:
        rel = json.loads(_get(RELEASE_API))
        latest = rel.get("tag_name", "")
        have = max(active_version(), downloaded_version() or "0", key=_ver)
        if _ver(latest) <= _ver(have):
            _save_meta(checked=time.time())
            return "uptodate", have, ""
        assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
        if ASSET not in assets or SUMS not in assets:
            raise IOError("release files not found")
        sums = _get(assets[SUMS]).decode("utf-8", "replace")
        want = next((ln.split()[0].lower() for ln in sums.splitlines()
                     if ln.split() and ln.split()[-1].lstrip("*") == ASSET), None)
        if not want:
            raise IOError("no checksum published for yt-dlp")
        data = _get(assets[ASSET], timeout=120)
        if hashlib.sha256(data).hexdigest() != want:
            raise IOError("download did not match the published checksum")
        os.makedirs(DIR, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=DIR, suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        with zipfile.ZipFile(tmp) as z:          # make sure it really is yt-dlp
            if "yt_dlp/__init__.py" not in z.namelist():
                raise IOError("unexpected file contents")
        os.replace(tmp, ZIP)
        _save_meta(version=latest, checked=time.time())
        return "updated", latest, ""
    except Exception as e:  # noqa: BLE001
        try:
            os.remove(tmp)  # noqa: F821
        except Exception:  # noqa: BLE001
            pass
        return "error", active_version(), str(e)[:200]
