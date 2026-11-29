"""Everything that differs between Windows and macOS, in one place."""
import os
import shutil
import subprocess
import sys

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
NO_WINDOW = 0x08000000 if IS_WIN else 0   # CREATE_NO_WINDOW


def app_data_dir():
    if IS_MAC:
        return os.path.expanduser("~/Library/Application Support/Boltly")
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Boltly")


def setup_ssl():
    """Give HTTPS a list of trusted certificates.

    macOS: the bundled Python looks for an OpenSSL folder that doesn't exist on the user's Mac,
    so every HTTPS download failed with CERTIFICATE_VERIFY_FAILED. Windows: Python only sees the
    root certificates Windows has already cached, so some sites failed the same way.
    SSL_CERT_FILE adds certifi's list; on Windows the Windows store is still loaded as well
    (ssl.create_default_context loads both), so company / antivirus certificates keep working."""
    if os.environ.get("SSL_CERT_FILE") or os.environ.get("BOLTLY_NO_SSL_FIX"):
        return
    try:
        import certifi
        path = certifi.where()
    except Exception:  # noqa: BLE001
        return
    if os.path.isfile(path):
        os.environ["SSL_CERT_FILE"] = path
        os.environ.setdefault("REQUESTS_CA_BUNDLE", path)
        os.environ.setdefault("CURL_CA_BUNDLE", path)


def bring_to_front(hwnd):
    """Windows: put our window in front even when the request came from another app (the
    browser's Download button). Windows only lets the app the user is typing in do that, so we
    briefly join that app's input queue. (No fake key presses: a lone Alt tap puts the window in
    menu mode and it ignores everything until the next click.)"""
    if not IS_WIN or not hwnd:
        return
    import ctypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    fg = u.GetForegroundWindow()
    if fg == hwnd:
        return
    fg_thread = u.GetWindowThreadProcessId(fg, None) if fg else 0
    our_thread = u.GetWindowThreadProcessId(hwnd, None)
    joined = bool(fg_thread and fg_thread != our_thread and u.AttachThreadInput(fg_thread, our_thread, True))
    try:
        u.BringWindowToTop(hwnd)
        u.SetForegroundWindow(hwnd)
        u.SetFocus(hwnd) if joined else None
    finally:
        if joined:
            u.AttachThreadInput(fg_thread, our_thread, False)
    del k


def mac_main(fn):
    """macOS: run fn on the main thread (AppKit — menu-bar icon, Dock — only works there)."""
    try:
        from PyObjCTools import AppHelper
        AppHelper.callAfter(fn)
    except Exception:  # noqa: BLE001
        pass


def mac_dock(show):
    """macOS: show the Dock icon while the window is open, hide it while Boltly only lives in
    the menu bar (like other menu-bar apps)."""
    if not IS_MAC:
        return

    def do():
        import AppKit
        app = AppKit.NSApplication.sharedApplication()
        app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyRegular if show
                                 else AppKit.NSApplicationActivationPolicyAccessory)
        if show:
            app.activateIgnoringOtherApps_(True)
    mac_main(do)


def old_app_data_dirs():
    """Where earlier versions kept their data (newest first): Flash DM, then LiteDM."""
    if IS_MAC:
        return [os.path.expanduser("~/Library/Application Support/FlashDM")]
    base = os.environ.get("APPDATA", os.path.expanduser("~"))
    return [os.path.join(base, "FlashDM"), os.path.join(base, "LiteDM")]


# ------------------------------------------------------------------ files & folders
def open_file(path):
    if IS_WIN:
        os.startfile(path)
    else:
        subprocess.Popen(["open", path])


def open_folder(path):
    os.makedirs(path, exist_ok=True)
    open_file(path)


def reveal(path):
    """Show a file selected in Explorer / Finder."""
    if IS_WIN:
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    else:
        subprocess.Popen(["open", "-R", path])


# ------------------------------------------------------------------ clipboard
def clipboard_get():
    if IS_MAC:
        try:
            return subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=2).stdout
        except (OSError, subprocess.TimeoutExpired):
            return None
    import ctypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    u.GetClipboardData.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not u.OpenClipboard(None):
        return None
    try:
        h = u.GetClipboardData(13)  # CF_UNICODETEXT
        if not h:
            return ""
        p = k.GlobalLock(h)
        try:
            return ctypes.wstring_at(p) if p else ""
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def clipboard_set(text):
    if IS_MAC:
        try:
            subprocess.run(["pbcopy"], input=text, text=True, timeout=2)
            return True
        except (OSError, subprocess.TimeoutExpired):
            return False
    import ctypes
    u, k = ctypes.windll.user32, ctypes.windll.kernel32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    data = (text + "\0").encode("utf-16-le")
    if not u.OpenClipboard(None):
        return False
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0002, len(data))
        ctypes.memmove(k.GlobalLock(h), data, len(data))
        k.GlobalUnlock(h)
        return bool(u.SetClipboardData(13, h))
    finally:
        u.CloseClipboard()


# ------------------------------------------------------------------ theme
def system_dark():
    if IS_MAC:
        try:
            r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                               capture_output=True, text=True, timeout=2)
            return "dark" in r.stdout.lower()
        except (OSError, subprocess.TimeoutExpired):
            return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return True


def system_language():
    """Two-letter code of the user's display language, e.g. 'ar' or 'en'."""
    if IS_MAC:
        try:
            r = subprocess.run(["defaults", "read", "-g", "AppleLanguages"],
                               capture_output=True, text=True, timeout=2)
            import re
            m = re.search(r'"?([a-zA-Z]{2})', r.stdout)
            return m.group(1).lower() if m else "en"
        except (OSError, subprocess.TimeoutExpired):
            return "en"
    try:
        import ctypes
        import locale
        lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return (locale.windows_locale.get(lcid, "en") or "en")[:2].lower()
    except Exception:  # noqa: BLE001
        return "en"


# ------------------------------------------------------------------ one copy at a time
_lock_handle = None


def first_instance():
    """True if no other Boltly is running. Keeps a lock for the life of the process."""
    global _lock_handle
    if IS_WIN:
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.c_void_p
        _lock_handle = k32.CreateMutexW(None, False, "BoltlyMutex")   # installer checks it too
        return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
    import fcntl
    os.makedirs(app_data_dir(), exist_ok=True)
    _lock_handle = open(os.path.join(app_data_dir(), "boltly.lock"), "w")
    try:
        fcntl.flock(_lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


# ------------------------------------------------------------------ start at login
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME, OLD_RUN_NAMES = "Boltly", ("LiteDM", "FlashDM")
LAUNCH_AGENT = os.path.expanduser("~/Library/LaunchAgents/app.boltly.plist")
OLD_LAUNCH_AGENT = os.path.expanduser("~/Library/LaunchAgents/app.flashdm.plist")


def launch_args(tray=True):
    if getattr(sys, "frozen", False):
        args = [sys.executable]
    else:
        py = sys.executable
        if IS_WIN:
            py = os.path.join(os.path.dirname(py), "pythonw.exe")
        args = [py, os.path.abspath(os.path.join(os.path.dirname(__file__), "app.py"))]
    return args + (["--tray"] if tray else [])


def get_autostart():
    if IS_MAC:
        return os.path.exists(LAUNCH_AGENT)
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled):
    if IS_MAC:
        if os.path.exists(OLD_LAUNCH_AGENT):
            os.remove(OLD_LAUNCH_AGENT)
        if not enabled:
            if os.path.exists(LAUNCH_AGENT):
                os.remove(LAUNCH_AGENT)
            return
        import plistlib
        os.makedirs(os.path.dirname(LAUNCH_AGENT), exist_ok=True)
        with open(LAUNCH_AGENT, "wb") as f:
            plistlib.dump({"Label": "app.boltly", "ProgramArguments": launch_args(tray=True),
                           "RunAtLoad": True, "ProcessType": "Interactive"}, f)
        return
    import winreg
    cmd = " ".join(f'"{a}"' if " " in a or a.endswith(".exe") else a for a in launch_args(tray=True))
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        for old in OLD_RUN_NAMES:                # left over from LiteDM / Flash DM
            try:
                winreg.DeleteValue(k, old)
            except OSError:
                pass
        if enabled:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except OSError:
                pass


# ------------------------------------------------------------------ notifications (macOS)
def mac_notify(title, message):
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')
    try:
        subprocess.Popen(["osascript", "-e",
                          f'display notification "{esc(message)}" with title "{esc(title)}"'])
    except OSError:
        pass


# ------------------------------------------------------------------ progress on the taskbar / Dock
class TaskbarProgress:
    """Windows: green progress in the taskbar button (ITaskbarList3).
    macOS: percentage badge on the Dock icon. Call set() from any thread."""
    NONE, INDETERMINATE, NORMAL, ERROR, PAUSED = 0, 1, 2, 4, 8

    def __init__(self):
        import queue
        import threading
        self.q = queue.Queue()
        self.ok = None
        self.last = None
        if IS_WIN:
            threading.Thread(target=self._win_worker, daemon=True, name="taskbar").start()

    def set(self, hwnd, fraction, state):
        key = (hwnd, None if fraction is None else round(fraction, 3), state)
        if key == self.last:
            return
        self.last = key
        if IS_WIN:
            self.q.put(key)
        elif IS_MAC:
            self._mac_badge(fraction, state)

    def _win_worker(self):
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]

        def guid(s):
            g = GUID()
            ctypes.oledll.ole32.CLSIDFromString(ctypes.c_wchar_p(s), ctypes.byref(g))
            return g
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 2)            # apartment-threaded
            ptr = ctypes.c_void_p()
            ctypes.oledll.ole32.CoCreateInstance(
                ctypes.byref(guid("{56FDF344-FD6D-11d0-958A-006097C9A090}")), None, 1,
                ctypes.byref(guid("{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}")), ctypes.byref(ptr))
            vtbl = ctypes.cast(ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            HR = ctypes.HRESULT
            hr_init = ctypes.WINFUNCTYPE(HR, ctypes.c_void_p)(vtbl[3])
            set_value = ctypes.WINFUNCTYPE(HR, ctypes.c_void_p, wintypes.HWND, ctypes.c_ulonglong,
                                           ctypes.c_ulonglong)(vtbl[9])
            set_state = ctypes.WINFUNCTYPE(HR, ctypes.c_void_p, wintypes.HWND, ctypes.c_int)(vtbl[10])
            hr_init(ptr)
            self.ok = True
        except Exception:  # noqa: BLE001
            self.ok = False
            return
        while True:
            hwnd, frac, state = self.q.get()
            if not hwnd:
                continue
            try:
                set_state(ptr, hwnd, state)
                if state in (self.NORMAL, self.PAUSED, self.ERROR) and frac is not None:
                    set_value(ptr, hwnd, int(frac * 1000), 1000)
                self.calls = getattr(self, "calls", 0) + 1
            except Exception as e:  # noqa: BLE001
                self.err = e

    @staticmethod
    def _mac_badge(fraction, state):
        try:
            from AppKit import NSApp
            from PyObjCTools import AppHelper
            label = "" if state == TaskbarProgress.NONE or fraction is None else f"{int(fraction * 100)}%"
            AppHelper.callAfter(lambda: NSApp.dockTile().setBadgeLabel_(label))
        except Exception:  # noqa: BLE001
            pass


# ------------------------------------------------------------------ sleep / shut down
def power(action):
    """'sleep' or 'shutdown' the computer (used when downloads finish)."""
    if IS_MAC:
        if action == "sleep":
            subprocess.Popen(["pmset", "sleepnow"])
        elif action == "shutdown":
            subprocess.Popen(["osascript", "-e", 'tell application "System Events" to shut down'])
        return
    if action == "sleep":
        subprocess.Popen(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
                         creationflags=NO_WINDOW)
    elif action == "shutdown":
        subprocess.Popen(["shutdown", "/s", "/t", "5", "/c", "Boltly: downloads finished"],
                         creationflags=NO_WINDOW)


# ------------------------------------------------------------------ browsers
BROWSERS = {
    # name: (Windows exe, macOS app, extensions page)
    "chrome": ("chrome", "Google Chrome", "chrome://extensions"),
    "edge": ("msedge", "Microsoft Edge", "edge://extensions"),
    "firefox": ("firefox", "Firefox", "about:debugging#/runtime/this-firefox"),
}


def open_browser(name):
    """Open the browser's extensions page. Returns the page address (also for the clipboard)."""
    exe, mac_app, url = BROWSERS[name]
    if IS_WIN:
        subprocess.Popen(f'start "" {exe} "{url}"', shell=True)
    else:
        # Chrome/Edge ignore chrome:// links passed by `open`, so start the browser and let
        # the user paste the address (we copy it to the clipboard).
        subprocess.Popen(["open", "-a", mac_app] + ([url] if name == "firefox" else []))
    return url


def extension_dir(bundled):
    """Where the user should load the extension from.

    On macOS the copy inside Boltly.app is hard to reach in the browser's folder picker
    (an .app is a package), so it's copied to ~/Library/Application Support/Boltly.
    """
    if not IS_MAC or not os.path.isdir(bundled):
        return bundled
    dest = os.path.join(app_data_dir(), "extension")
    src_stamp = os.path.join(bundled, "chromium", "manifest.json")
    dst_stamp = os.path.join(dest, "chromium", "manifest.json")
    try:
        same = open(src_stamp, "rb").read() == open(dst_stamp, "rb").read()
    except OSError:
        same = False
    if not same:
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(bundled, dest)
    return dest
