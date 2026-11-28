"""Download statistics: bytes per day (also for unfinished files), finished files,
top speed, by file type and by site. Stored in APP_DIR/stats.json."""
import json
import os
import threading
import time
import urllib.parse

from engine import APP_DIR

FILE = os.path.join(APP_DIR, "stats.json")


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.data = {"days": {}, "cats": {}, "sites": {}, "since": time.time()}
        try:
            with open(FILE, encoding="utf-8") as f:
                self.data.update(json.load(f))
        except (OSError, ValueError):
            pass
        self.last = {}            # task id -> bytes downloaded at the last sample
        self.baseline = False     # first sample done (downloads from before don't count again)
        self.dirty = False

    @staticmethod
    def _day(ts=None):
        return time.strftime("%Y-%m-%d", time.localtime(ts))

    def _today(self):
        return self.data["days"].setdefault(self._day(), {"bytes": 0, "files": 0, "peak": 0})

    def sample(self, tasks, speed):
        """Called every few seconds: add what was downloaded since the last call."""
        with self.lock:
            add = 0
            seen = set()
            for t in tasks:
                seen.add(t.id)
                cur = t.downloaded or 0
                prev = self.last.get(t.id)
                if prev is None and self.baseline:
                    prev = 0              # new since the last sample: count it from zero
                if prev is not None and cur > prev:
                    add += cur - prev
                self.last[t.id] = cur
            for k in list(self.last):
                if k not in seen:
                    del self.last[k]
            self.baseline = True
            day = self._today()
            if add:
                day["bytes"] += add
                self.dirty = True
            if speed > day.get("peak", 0):
                day["peak"] = int(speed)
                self.dirty = True

    def finished(self, t, category):
        with self.lock:
            self._today()["files"] += 1
            c = self.data["cats"].setdefault(category, {"files": 0, "bytes": 0})
            c["files"] += 1
            c["bytes"] += t.size or t.downloaded or 0
            host = urllib.parse.urlsplit(t.url).netloc.lower()
            host = host[4:] if host.startswith("www.") else host
            s = self.data["sites"].setdefault(host or "?", {"files": 0, "bytes": 0})
            s["files"] += 1
            s["bytes"] += t.size or t.downloaded or 0
            self.dirty = True

    def save(self):
        with self.lock:
            if not self.dirty:
                return
            self.dirty = False
            tmp = FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f)
            os.replace(tmp, FILE)

    def summary(self):
        """What the statistics page shows."""
        with self.lock:
            days = self.data["days"]
            now = time.time()

            def total(n_days):
                keys = {self._day(now - i * 86400) for i in range(n_days)}
                b = sum(v["bytes"] for k, v in days.items() if k in keys)
                f = sum(v["files"] for k, v in days.items() if k in keys)
                return {"bytes": b, "files": f}
            last30 = [{"day": self._day(now - i * 86400), **days.get(self._day(now - i * 86400),
                                                                     {"bytes": 0, "files": 0, "peak": 0})}
                      for i in range(29, -1, -1)]
            all_b = sum(v["bytes"] for v in days.values())
            all_f = sum(v["files"] for v in days.values())
            peak = max((v.get("peak", 0) for v in days.values()), default=0)
            sites = sorted(self.data["sites"].items(), key=lambda kv: -kv[1]["bytes"])[:6]
            return {"today": total(1), "week": total(7), "month": total(30),
                    "all": {"bytes": all_b, "files": all_f}, "peak": peak, "since": self.data["since"],
                    "days": last30, "cats": self.data["cats"],
                    "sites": [{"site": k, **v} for k, v in sites]}

    def export(self):
        with self.lock:
            return json.loads(json.dumps(self.data))

    def merge(self, other):
        with self.lock:
            for k, v in (other.get("days") or {}).items():
                d = self.data["days"].setdefault(k, {"bytes": 0, "files": 0, "peak": 0})
                d["bytes"] = max(d["bytes"], v.get("bytes", 0))
                d["files"] = max(d["files"], v.get("files", 0))
                d["peak"] = max(d.get("peak", 0), v.get("peak", 0))
            for key in ("cats", "sites"):
                for k, v in (other.get(key) or {}).items():
                    d = self.data[key].setdefault(k, {"files": 0, "bytes": 0})
                    d["files"] = max(d["files"], v.get("files", 0))
                    d["bytes"] = max(d["bytes"], v.get("bytes", 0))
            self.dirty = True
