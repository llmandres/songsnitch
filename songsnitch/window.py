"""The window runs in its own process, so closing it frees everything it used."""
import ctypes
import logging
import threading
from pathlib import Path

from songsnitch.history import DATA_DIR
from songsnitch.limits import apply_limits

UI_DIR = Path(__file__).parent / "ui"
APP_ID = "SongSnitch"


class Bridge:
    """Forwards calls from the page to the engine in the tray process."""

    def __init__(self, connection):
        self._connection = connection
        self._lock = threading.Lock()
        self._window = None

    def _call(self, name, *args):
        try:
            with self._lock:
                self._connection.send((name, args))
                return self._connection.recv()
        except (EOFError, OSError):
            self._window.destroy()

    def poll(self):
        state = self._call("poll")
        if state and state.pop("focus"):
            self._window.restore()
            self._window.on_top = True
            self._window.on_top = False
        return state

    def details(self):
        return self._call("details")

    def listen(self):
        self._call("listen")

    def set_auto(self, enabled):
        self._call("set_auto", enabled)

    def toggle_playback(self):
        self._call("toggle_playback")

    def show(self, key):
        self._call("show", key)

    def forget(self, key):
        self._call("forget", key)

    def open(self, service):
        self._call("open", service)


def run(connection):
    logging.basicConfig(filename=DATA_DIR / "songsnitch.log", level=logging.WARNING)
    try:
        open_window(connection)
    except Exception:
        logging.exception("The window failed to open")
        raise SystemExit(1)


def open_window(connection):
    import webview

    apply_limits()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    bridge = Bridge(connection)
    bridge._window = webview.create_window(
        "SongSnitch",
        str(UI_DIR / "index.html"),
        js_api=bridge,
        width=430,
        height=780,
        min_size=(380, 600),
        background_color="#dde5dc",
        text_select=True,
    )
    webview.start(
        icon=str(UI_DIR / "icon.ico"),
        private_mode=False,
        storage_path=str(DATA_DIR / "webview"),
    )
