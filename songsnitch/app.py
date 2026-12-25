import ctypes
import logging
import os
import threading
import zlib

import pystray
from PIL import Image

from songsnitch.engine import Engine
from songsnitch.history import DATA_DIR
from songsnitch.instance import SingleInstance
from songsnitch.limits import apply_limits
from songsnitch.window import UI_DIR, Window

TRAY_HINT = DATA_DIR / "tray-hint-shown"

MESSAGES = {
    "silent": "Nothing is playing on this PC right now.",
    "nomatch": "No match. Try again at a part with less talking over the music.",
    "busy": "Shazam isn't answering. Give it a few minutes, then try again.",
    "offline": "Can't reach Shazam. Check your internet connection.",
}


class App:
    def __init__(self, instance):
        self._instance = instance
        self._engine = Engine(on_result=self._on_result)
        self._window = Window(self._engine)
        self._open_requested = threading.Event()
        self._quitting = False
        self._icon = pystray.Icon(
            "SongSnitch",
            Image.open(UI_DIR / "icon.ico"),
            "SongSnitch",
            pystray.Menu(
                pystray.MenuItem("Open SongSnitch", self.open_window, default=True),
                pystray.MenuItem("Name this song", self._engine.listen),
                pystray.MenuItem(
                    "Keep naming songs",
                    lambda: self._engine.set_auto(not self._engine.auto),
                    checked=lambda item: self._engine.auto,
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Quit", self.quit),
            ),
        )

    def run(self):
        """The window needs the main thread, so the tray icon runs on its own."""
        threading.Thread(target=self._icon.run, daemon=True).start()
        threading.Thread(target=self._watch_launches, daemon=True).start()
        self._open_requested.set()
        while True:
            self._open_requested.wait()
            self._open_requested.clear()
            if self._quitting:
                break
            self._show_window()
        self._icon.stop()
        self._engine.close()
        # The engine's worker blocks on an event and would keep the interpreter alive
        os._exit(0)

    def open_window(self):
        if self._window.is_open:
            self._window.focus()
        else:
            self._open_requested.set()

    def quit(self):
        self._quitting = True
        self._open_requested.set()
        self._window.close()

    def _show_window(self):
        try:
            self._window.run()
        except Exception:
            logging.exception("The window failed to open")
            self._icon.notify("The window couldn't open. See songsnitch.log in your .songsnitch folder.", "SongSnitch")
            return
        if not self._quitting:
            self._icon.update_menu()
            self._show_tray_hint()

    def _watch_launches(self):
        while True:
            self._instance.wait()
            self.open_window()

    def _show_tray_hint(self):
        if not TRAY_HINT.exists():
            TRAY_HINT.touch()
            self._icon.notify("Still running down here. Right-click the icon to quit.", "SongSnitch")

    def _on_result(self, status, song):
        if self._window.is_open:
            return
        if song:
            origin = f"\nFrom {', '.join(song['from'])}" if song["from"] else ""
            self._icon.notify(f"{song['artist']}{origin}", song["title"])
        else:
            self._icon.notify(MESSAGES[status], "SongSnitch")


def main():
    instance = SingleInstance(f"SongSnitch-{zlib.crc32(str(DATA_DIR).encode()):08x}")
    if instance.already_running:
        instance.signal()
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=DATA_DIR / "songsnitch.log", level=logging.WARNING)
    apply_limits()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SongSnitch")
    App(instance).run()
