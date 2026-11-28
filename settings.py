"""User settings + 'start at login' (Windows registry / macOS LaunchAgent, see plat.py)."""
import json
import os

import plat
from engine import APP_DIR, DEFAULT_DIR, OLD_DEFAULT_DIRS

SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")

DEFAULTS = {
    "download_dir": DEFAULT_DIR,
    "max_parallel": 3,
    "connections": 8,
    "quality": "Best",
    "close_to_tray": True,
    "notifications": True,
    "clipboard": False,
    "theme": "Dark",          # Dark / Light / System
    "language": "auto",       # auto (follow the system) / en / ar
    "speed_limit": 0,         # bytes per second for all downloads together, 0 = no limit
    "ytdlp_auto_update": True,
    # schedule: the "scheduled" queue only runs between these times
    "schedule_on": False, "schedule_start": "02:00", "schedule_end": "08:00",
    "when_done": "nothing",   # nothing / sleep / shutdown (once, after everything finishes)
    # a different speed limit during part of the day
    "limit_rule_on": False, "limit_rule_start": "08:00", "limit_rule_end": "23:00",
    "limit_rule_rate": 1024 * 1024,
    "default_queue": "main",  # new downloads start now (main) or wait for the schedule
    "sort_folders": False,    # Videos / Music / Programs ... folders by file type
    "embed_meta": True,       # cover picture + title/channel inside videos and MP3s
    "subs_lang": "",          # default subtitles language for videos ("" = none)
    "subs_embed": True,
    "proxy_mode": "system",   # system / none / custom
    "proxy_url": "",
    "ask_browser": True,      # small window to confirm name/folder for downloads from the browser
    "app_auto_update": True,  # check for new Boltly versions once a day
    "welcomed": False,        # welcome screen shown
}


class Settings(dict):
    def __init__(self):
        super().__init__(DEFAULTS)
        self.existed = False      # settings file was there before (not a first start)
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                self.update(json.load(f))
                self.existed = True
        except (OSError, ValueError):
            pass
        if os.path.normcase(self["download_dir"]) in [os.path.normcase(d) for d in OLD_DEFAULT_DIRS]:
            self["download_dir"] = DEFAULT_DIR   # old default folder -> new default folder

    def save(self):
        os.makedirs(APP_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(dict(self), f, ensure_ascii=False, indent=1)


get_autostart = plat.get_autostart
set_autostart = plat.set_autostart
