"""Local API on 127.0.0.1 used by the browser extension (and by a second app instance).

Only browser *extensions* may call it: requests from normal web pages are refused
(their Origin is http/https, and the required X-LiteDM header forces a CORS preflight
that we never approve), so a website can't push downloads into the app.
"""
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from version import VERSION

PORT = 47321
EXT_ORIGINS = ("chrome-extension://", "moz-extension://", "extension://")


class _Handler(BaseHTTPRequestHandler):
    server_version = "Boltly"

    def log_message(self, *a):
        pass

    def _allowed(self):
        origin = self.headers.get("Origin")
        if origin and not origin.startswith(EXT_ORIGINS):
            return False
        return self.headers.get("X-LiteDM") == "1"

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):  # never approve CORS preflights from web pages
        self.send_response(403)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if not self._allowed():
            return self._send(403, {"error": "forbidden"})
        if self.path == "/ping":
            if (self.headers.get("Origin") or "").startswith(EXT_ORIGINS):
                self.server.callback("ping", {})
            return self._send(200, {"app": "Boltly", "version": VERSION})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._allowed():
            return self._send(403, {"error": "forbidden"})
        try:
            n = min(int(self.headers.get("Content-Length") or 0), 1_000_000)
            data = json.loads(self.rfile.read(n) or b"{}")
        except (ValueError, OSError):
            return self._send(400, {"error": "bad json"})
        if self.path == "/add":
            url = str(data.get("url", ""))
            if not url.startswith(("http://", "https://")):
                return self._send(400, {"error": "bad url"})
            self.server.callback("add", data)
            return self._send(200, {"ok": True})
        if self.path == "/add_batch":       # "download all links on this page"
            items = [i for i in (data.get("items") or []) if str(i.get("url", "")).startswith(("http://", "https://"))]
            if not items:
                return self._send(400, {"error": "no links"})
            self.server.callback("add_batch", dict(data, items=items[:2000]))
            return self._send(200, {"ok": True, "n": len(items[:2000])})
        if self.path == "/prefetch":        # the mouse is on a Download button: start reading the video
            url = str(data.get("url", ""))
            if url.startswith(("http://", "https://")):
                self.server.callback("prefetch", data)
            return self._send(200, {"ok": True})
        if self.path == "/show":
            self.server.callback("show", data)
            return self._send(200, {"ok": True})
        if self.path == "/quit":
            # only local programs (the installer via "Boltly.exe --quit"), never a browser
            if self.headers.get("Origin"):
                return self._send(403, {"error": "forbidden"})
            self.server.callback("quit", data)
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})


def start(callback):
    """Start the API in a background thread. Returns the server or None if the port is busy."""
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), _Handler)
    except OSError:
        return None
    srv.daemon_threads = True
    srv.callback = callback
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def call(path, data=None, timeout=1.5):
    """Talk to an already running instance. Returns parsed JSON or None."""
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}",
                                 data=None if data is None else json.dumps(data).encode(),
                                 headers={"X-LiteDM": "1", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except (OSError, ValueError):
        return None
