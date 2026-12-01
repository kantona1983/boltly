"""Smoke test for a built Boltly (Windows exe or macOS .app), used by CI.

    python ci_smoke.py "dist/Boltly.app/Contents/MacOS/Boltly"
    python ci_smoke.py dist\\Boltly\\Boltly.exe

Starts the app with a throw-away data folder, waits for its window/interface, adds a download
through the same local API the browser extension uses, checks the file, then quits the app.
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

APP = sys.argv[1]
WORK = tempfile.mkdtemp(prefix="boltly-smoke-")
HOME, DL, TRACE = (os.path.join(WORK, n) for n in ("home", "downloads", "trace.txt"))
os.makedirs(HOME)
# no welcome screen and no "download this file?" window: this test checks the download path
json.dump({"download_dir": DL, "ask_browser": False, "welcomed": True}, open(os.path.join(HOME, "settings.json"), "w"))
DATA = os.urandom(6 * 1024 * 1024)
API = "http://127.0.0.1:47321"
EXT = {"X-LiteDM": "1", "Origin": "chrome-extension://smoketest", "Content-Type": "application/json"}


class FileServer(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        rng = self.headers.get("Range")
        start, end = 0, len(DATA) - 1
        if rng:
            a, _, b = rng.split("=")[1].partition("-")
            start, end = int(a), int(b or end)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{len(DATA)}")
        else:
            self.send_response(200)
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        self.wfile.write(DATA[start:end + 1])


def call(path, body=None, headers=EXT, timeout=3):
    req = urllib.request.Request(API + path, headers=headers, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:  # noqa: BLE001
        return None


def wait(cond, secs, what):
    end = time.time() + secs
    while time.time() < end:
        v = cond()
        if v:
            return v
        time.sleep(0.5)
    raise SystemExit(f"FAIL: timed out waiting for {what}")


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8799), FileServer)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    env = dict(os.environ, LITEDM_HOME=HOME, FLASHDM_TRACE=TRACE)
    # HTTPS from inside the built app (on macOS it has to bring its own certificate list)
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, "https.txt")
    # for the record: what happens without Boltly's certificate fix (doesn't fail the test)
    subprocess.run([APP, "--selftest-https"], env=dict(env, BOLTLY_SELFTEST_OUT=out, BOLTLY_NO_SSL_FIX="1"), timeout=120)
    print("without the certificate fix:\n" + (open(out, encoding="utf-8").read() if os.path.exists(out) else "?"))
    code = subprocess.run([APP, "--selftest-https"], env=dict(env, BOLTLY_SELFTEST_OUT=out), timeout=120).returncode
    print(open(out, encoding="utf-8").read() if os.path.exists(out) else "(no self-test output)")
    if code != 0:
        raise SystemExit("FAIL: the app can't open HTTPS links")
    print("https ok")
    t0 = time.time()
    proc = subprocess.Popen([APP], env=env)
    ok = False
    try:
        print("ping:", wait(lambda: call("/ping"), 60, "the local API"))
        try:
            wait(lambda: os.path.exists(TRACE) and "interface ready" in open(TRACE).read(), 60,
                 "the interface to load")
        except SystemExit:
            print("trace so far:\n" + (open(TRACE).read().strip() if os.path.exists(TRACE) else "(no trace file)"))
            raise
        print(f"interface ready after {time.time() - t0:.1f}s")
        print(open(TRACE).read().strip())
        if sys.platform == "darwin" and "menu-bar icon shown" not in open(TRACE).read():
            raise SystemExit("FAIL: no icon in the macOS menu bar")
        assert call("/add", {"url": "http://127.0.0.1:8799/files/smoke.bin", "kind": "file"})
        state = os.path.join(HOME, "state.json")

        def finished():
            try:
                tasks = json.load(open(state, encoding="utf-8"))["tasks"]
            except (OSError, ValueError, KeyError):
                return None
            return tasks if tasks and tasks[0]["status"] in ("done", "error") else None
        task = wait(finished, 60, "the download")[0]
        assert task["status"] == "done", task
        assert open(task["filename"], "rb").read() == DATA, "file content differs"
        print("download ok:", task["filename"])
        rejected = call("/add", {"url": "http://x/y"},
                        headers={"X-LiteDM": "1", "Origin": "https://evil.example",
                                 "Content-Type": "application/json"})
        assert rejected is None, "a web page was allowed to add a download"
        print("web pages are blocked: ok")
        call("/quit", {}, headers={"X-LiteDM": "1", "Content-Type": "application/json"})
        proc.wait(timeout=30)
        print("quit ok, exit code", proc.returncode)
        ok = True
    finally:
        if proc.poll() is None:
            proc.kill()
        srv.shutdown()
        shutil.rmtree(WORK, ignore_errors=True)
    print("SMOKE TEST PASSED" if ok else "SMOKE TEST FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
