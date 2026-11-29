"""Assemble extension/chromium (Chrome, Edge) and extension/firefox from extension/src."""
import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from version import VERSION  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "extension", "src")
OUT = os.path.join(HERE, "extension")

YOUTUBE = ["*://*.youtube.com/*", "*://youtu.be/*"]

BASE = {
    "manifest_version": 3,
    "name": "Boltly",
    "version": VERSION,
    "description": "Send downloads and videos from YouTube and other sites to Boltly.",
    "permissions": ["downloads", "contextMenus", "cookies", "storage", "notifications",
                    "alarms", "tabs", "scripting", "webRequest"],
    "host_permissions": ["<all_urls>"],
    "action": {"default_popup": "popup.html", "default_title": "Boltly",
               "default_icon": {str(n): f"icons/icon{n}.png" for n in (16, 32, 48)}},
    "icons": {str(n): f"icons/icon{n}.png" for n in (16, 32, 48, 128)},
    "content_scripts": [
        {"matches": ["*://*.youtube.com/*"], "js": ["youtube.js"], "run_at": "document_idle"},
        # the video button on every other site, also inside embedded players (Vimeo, ...)
        {"matches": ["http://*/*", "https://*/*"], "exclude_matches": YOUTUBE, "js": ["social.js"],
         "run_at": "document_idle", "all_frames": True},
    ],
}


def build(name, extra):
    dest = os.path.join(OUT, name)
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(SRC, dest)
    manifest = dict(BASE, **extra)
    with open(os.path.join(dest, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return dest


def main():
    build("chromium", {"background": {"service_worker": "background.js"}})
    ff = build("firefox", {
        "background": {"scripts": ["background.js"]},
        "browser_specific_settings": {"gecko": {"id": "boltly@boltly.app",
                                                "strict_min_version": "121.0"}},
    })
    # Safari (macOS): no downloads API there, so no download catching; the buttons on YouTube /
    # social sites, the right-click menu and "links on this page" all work.
    perms = [x for x in BASE["permissions"] if x != "downloads"]
    build("safari", {"permissions": perms, "background": {"scripts": ["background.js"], "persistent": False}})
    os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
    xpi = os.path.join(HERE, "dist", f"boltly-firefox-{VERSION}.xpi")
    with zipfile.ZipFile(xpi, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(ff):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.relpath(p, ff))
    # Chrome / Edge / Brave: a zip with one "boltly-extension" folder inside. Unzip it, then
    # chrome://extensions -> Developer mode -> Load unpacked -> that folder.
    cr = os.path.join(OUT, "chromium")
    czip = os.path.join(HERE, "dist", f"boltly-chrome-extension-{VERSION}.zip")
    with zipfile.ZipFile(czip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(cr):
            for fn in files:
                p = os.path.join(root, fn)
                z.write(p, os.path.join("boltly-extension", os.path.relpath(p, cr)))
    print("extension built:", cr, ff, xpi, czip)


if __name__ == "__main__":
    main()
