"""Find helper programs (ffmpeg, a JavaScript runtime) and install them
(winget on Windows, Homebrew on macOS)."""
import glob
import os
import shutil
import subprocess

from plat import IS_MAC, IS_WIN, NO_WINDOW

_LOCAL = os.environ.get("LOCALAPPDATA", "")
_WINGET_LINKS = os.path.join(_LOCAL, "Microsoft", "WinGet", "Links")
_WINGET_PKGS = os.path.join(_LOCAL, "Microsoft", "WinGet", "Packages")
# Apps started from the Dock/Finder get a minimal PATH without Homebrew, so look there too.
_MAC_DIRS = ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.deno/bin"),
             os.path.expanduser("~/.bun/bin")]
EXE = ".exe" if IS_WIN else ""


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
    return _which("ffmpeg", ("Gyan.FFmpeg*/**/bin/ffmpeg.exe",))


def find_js_runtimes():
    found = {}
    deno = _which("deno", ("DenoLand.Deno*/**/deno.exe",))
    if deno:
        found["deno"] = {"path": deno}
    for name in ("node", "bun"):
        p = _which(name)
        if p:
            found[name] = {"path": p}
    return found


WINGET_IDS = {"ffmpeg": "Gyan.FFmpeg.Essentials", "deno": "DenoLand.Deno"}
BREW_NAMES = {"ffmpeg": "ffmpeg", "deno": "deno"}


def _last_line(r):
    out = (r.stdout or r.stderr or "").strip().splitlines()
    return out[-1] if out else ""


def install(tool):
    """Blocking. Returns (ok, message)."""
    if IS_MAC:
        brew = _which("brew")
        if not brew:
            return False, "Homebrew is needed: see https://brew.sh, then try again."
        try:
            r = subprocess.run([brew, "install", BREW_NAMES[tool]], capture_output=True,
                               text=True, timeout=1800)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, str(e)
        return r.returncode == 0, _last_line(r)
    if not shutil.which("winget"):
        return False, "winget is not available on this PC."
    cmd = ["winget", "install", "--id", WINGET_IDS[tool], "-e", "--scope", "user",
           "--silent", "--accept-source-agreements", "--accept-package-agreements"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=900,
                           creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    ok = r.returncode == 0 or "already installed" in (r.stdout or "").lower()
    return ok, _last_line(r)


winget_install = install  # old name
