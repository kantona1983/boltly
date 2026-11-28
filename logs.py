"""Error log (APP_DIR/logs/boltly.log) and "Report a problem" bundles.

Nothing private goes in: cookies and other request headers are never logged, and links are
written without their query string (which can contain tokens).
"""
import json
import logging
import logging.handlers
import os
import platform
import re
import sys
import threading
import time
import traceback
import urllib.parse
import zipfile

from engine import APP_DIR

LOG_DIR = os.path.join(APP_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "boltly.log")
log = logging.getLogger("boltly")


def safe_url(url):
    """Link without ?query and #fragment (they may hold tokens or session ids)."""
    try:
        p = urllib.parse.urlsplit(url or "")
        return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", "")) or "?"
    except ValueError:
        return "?"


_SECRET = re.compile(r"(?i)(cookie|authorization|token|password|sig|signature|key)=([^&\s;]+)")


def scrub(text):
    return _SECRET.sub(lambda m: m.group(1) + "=***", str(text))


def setup(version):
    os.makedirs(LOG_DIR, exist_ok=True)
    h = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(threadName)s: %(message)s"))
    log.handlers[:] = [h]
    log.setLevel(logging.INFO)
    log.propagate = False
    log.info("Boltly %s started (%s, Python %s)", version, platform.platform(), platform.python_version())

    def hook(exc_type, exc, tb):
        log.error("Uncaught error:\n%s", scrub("".join(traceback.format_exception(exc_type, exc, tb))))
    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback)


def error(msg, *args):
    log.error(scrub(msg % args if args else msg))


def info(msg, *args):
    log.info(scrub(msg % args if args else msg))


def tail(lines=200):
    try:
        with open(LOG_FILE, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-lines:])
    except OSError:
        return ""


def make_report(dest_dir, version, description, settings, tasks):
    """Zip with the log, system info, settings and a summary of the list (no cookies)."""
    os.makedirs(dest_dir, exist_ok=True)
    name = time.strftime("Boltly-report-%Y%m%d-%H%M%S.zip")
    path = os.path.join(dest_dir, name)
    cfg = {k: v for k, v in dict(settings).items() if k not in ("proxy_url",)}
    summary = [{"kind": t.kind, "status": t.status, "error": scrub(t.error), "code": t.error_code,
                "site": urllib.parse.urlsplit(t.url).netloc, "size": t.size, "done": t.downloaded,
                "quality": t.quality, "container": t.container} for t in tasks]
    system = {"app": version, "os": platform.platform(), "python": platform.python_version(),
              "machine": platform.machine(), "frozen": bool(getattr(sys, "frozen", False))}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("description.txt", description or "")
        z.writestr("system.json", json.dumps(system, indent=1))
        z.writestr("settings.json", json.dumps(cfg, indent=1, ensure_ascii=False))
        z.writestr("downloads-summary.json", json.dumps(summary, indent=1, ensure_ascii=False))
        for fn in sorted(os.listdir(LOG_DIR)) if os.path.isdir(LOG_DIR) else []:
            if fn.startswith("boltly.log"):
                z.write(os.path.join(LOG_DIR, fn), "logs/" + fn)
    return path
