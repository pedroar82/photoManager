"""Photos as a regular Windows program: its own window and icon, no console.

    pythonw -m app.desktop

The web server runs inside this process; closing the window quits the app.
Starting it again while it's open just brings the existing window to the front."""
import ctypes
import json
import os
import socket
import sys
import threading
import time
import urllib.request

from . import db

APP_ID = "PhotosForWindows.Photos"
DEFAULT_PORT = 8765
ICON = os.path.join(os.path.dirname(__file__), "photos.ico")
GEOMETRY_FILE = db.DATA_DIR / "window.json"


def _redirect_output():
    """pythonw has no console: send prints/errors to a log file instead of nowhere."""
    db.DATA_DIR.mkdir(exist_ok=True)
    if sys.stdout is None or sys.stderr is None or "pythonw" in os.path.basename(sys.executable).lower():
        log = open(db.DATA_DIR / "photos.log", "a", buffering=1, encoding="utf-8")
        sys.stdout = sys.stderr = log
        print(f"\n--- started {time.strftime('%Y-%m-%d %H:%M:%S')} ---")


def _our_server_on(port) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=1.5) as r:
            return r.status == 200 and b'"indexer"' in r.read()
    except Exception:
        return False


def _port_free(port) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def _work_area():
    """Usable screen area (excluding the taskbar) in logical pixels, as pywebview expects."""
    import ctypes.wintypes as wt
    r = wt.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    try:
        scale = ctypes.windll.user32.GetDpiForSystem() / 96
    except Exception:
        scale = 1.0
    return r.left / scale, r.top / scale, (r.right - r.left) / scale, (r.bottom - r.top) / scale


def _load_geometry():
    left, top, aw, ah = _work_area()
    try:
        g = json.loads(GEOMETRY_FILE.read_text())
    except Exception:
        g = {}
    w = int(min(g.get("width") or 1400, aw))
    h = int(min(g.get("height") or 900, ah))
    if not g.get("width"):  # first run: 90% of the screen, centered
        w, h = int(min(1500, aw * 0.9)), int(min(1000, ah * 0.9))
    x, y = g.get("x"), g.get("y")
    # ignore positions that would put the window off-screen (e.g. a disconnected monitor)
    if x is None or y is None or not (left - 20 <= x <= left + aw - 200 and top - 20 <= y <= top + ah - 150):
        x, y = int(left + (aw - w) / 2), int(top + (ah - h) / 2)
    return {"width": w, "height": h, "x": x, "y": y}


def main():
    _redirect_output()
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)  # own taskbar icon
    except Exception:
        pass

    port = DEFAULT_PORT
    if _our_server_on(port):
        # Already running: bring that window to the front instead of opening a second app
        try:
            urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/focus", method="POST"), timeout=3)
        except Exception:
            pass
        return
    if not _port_free(port):
        with socket.socket() as s:  # something else uses 8765: pick any free port
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]

    import uvicorn
    import webview
    from . import main as web

    server = uvicorn.Server(uvicorn.Config(web.app, host="127.0.0.1", port=port, log_level="warning"))
    server_thread = threading.Thread(target=server.run, daemon=True, name="server")
    server_thread.start()
    for _ in range(300):
        if server.started or not server_thread.is_alive():
            break
        time.sleep(0.1)
    if not server.started:
        # Lost a race with another launch that grabbed the port: hand over to it
        if _our_server_on(port):
            try:
                urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/focus", method="POST"), timeout=3)
            except Exception:
                pass
            return
        ctypes.windll.user32.MessageBoxW(0, "Photos could not start its local server. See data\\photos.log for details.",
                                         "Photos", 0x10)
        return

    geo = _load_geometry()
    window = webview.create_window(
        "Photos", f"http://127.0.0.1:{port}/", min_size=(900, 600), text_select=False,
        width=geo["width"], height=geo["height"], x=geo["x"], y=geo["y"])
    web.DESKTOP["window"] = window

    def save_geometry():
        try:
            GEOMETRY_FILE.write_text(json.dumps({"width": window.width, "height": window.height,
                                                 "x": window.x, "y": window.y}))
        except Exception:
            pass

    window.events.closing += save_geometry
    webview.settings["ALLOW_DOWNLOADS"] = True
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.start(icon=ICON, private_mode=False, storage_path=str(db.DATA_DIR / "webview"))
    server.should_exit = True


if __name__ == "__main__":
    main()
