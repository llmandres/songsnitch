import gc
import logging
from pathlib import Path

from songsnitch.history import DATA_DIR

UI_DIR = Path(__file__).parent / "ui"

log = logging.getLogger("songsnitch")


class Bridge:
    """The part of the engine that the page can call."""

    def __init__(self, engine):
        self._engine = engine

    def poll(self):
        return self._engine.poll()

    def details(self):
        return self._engine.details()

    def listen(self):
        self._engine.listen()

    def set_auto(self, enabled):
        self._engine.set_auto(enabled)

    def toggle_playback(self):
        self._engine.toggle_playback()

    def show(self, key):
        self._engine.show(key)

    def forget(self, key):
        self._engine.forget(key)

    def open(self, service):
        self._engine.open(service)


class Window:
    def __init__(self, engine):
        self._engine = engine
        self._window = None

    @property
    def is_open(self):
        return self._window is not None

    def run(self):
        """Show the window until it's closed. Must be called from the main thread."""
        import webview

        self._window = webview.create_window(
            "SongSnitch",
            str(UI_DIR / "index.html"),
            js_api=Bridge(self._engine),
            width=430,
            height=780,
            min_size=(380, 600),
            background_color="#dde5dc",
            text_select=True,
        )
        self._engine.set_window_open(True)
        try:
            webview.start(
                icon=str(UI_DIR / "icon.ico"),
                private_mode=False,
                storage_path=str(DATA_DIR / "webview"),
            )
        finally:
            self._window = None
            self._engine.set_window_open(False)
            gc.collect()

    def focus(self):
        window = self._window
        if window:
            window.restore()
            window.on_top = True
            window.on_top = False

    def close(self):
        window = self._window
        if window:
            window.destroy()
