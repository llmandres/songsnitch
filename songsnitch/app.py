import logging
import multiprocessing
import os
import threading
import zlib

import pystray
from PIL import Image

from songsnitch import window
from songsnitch.engine import Engine
from songsnitch.history import DATA_DIR
from songsnitch.instance import SingleInstance
from songsnitch.limits import apply_limits

WINDOW_COMMANDS = {"poll", "details", "listen", "set_auto", "toggle_playback", "show", "forget", "open"}
TRAY_HINT = DATA_DIR / "tray-hint-shown"

MESSAGES = {
    "silent": "Nothing is playing on this PC right now.",
    "nomatch": "No match. Try again at a part with less talking over the music.",
    "busy": "Shazam is busy. Wait a minute, then try again.",
    "offline": "Can't reach Shazam. Check your internet connection.",
}


class App:
    def __init__(self, instance):
        self._instance = instance
        self._engine = Engine(on_result=self._on_result)
        self._process = None
        self._connection = None
        self._focus = False
        self._quitting = False
        self._lock = threading.Lock()
        self._icon = pystray.Icon(
            "SongSnitch",
            Image.open(window.UI_DIR / "icon.ico"),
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
        threading.Thread(target=self._watch_launches, daemon=True).start()
        self.open_window()
        self._icon.run()
        self._engine.close()
        # The engine's worker blocks on an event and would keep the interpreter alive
        os._exit(0)

    def open_window(self):
        with self._lock:
            if self._process:
                self._focus = True
                return
            self._connection, child = multiprocessing.Pipe()
            self._process = multiprocessing.Process(target=window.run, args=(child,))
            self._process.start()
            child.close()
            self._engine.set_window_open(True)
            threading.Thread(target=self._serve_window, daemon=True).start()

    def quit(self):
        self._quitting = True
        process = self._process
        if process:
            process.join(4)
            if process.is_alive():
                process.terminate()
        self._icon.stop()

    def _watch_launches(self):
        while True:
            self._instance.wait()
            self.open_window()

    def _serve_window(self):
        try:
            while True:
                name, args = self._connection.recv()
                if self._quitting:
                    self._connection.close()
                    return
                if name not in WINDOW_COMMANDS:
                    raise ValueError(f"Unknown command: {name}")
                result = getattr(self._engine, name)(*args)
                if name == "poll":
                    result["focus"], self._focus = self._focus, False
                self._connection.send(result)
                if name == "set_auto":
                    self._icon.update_menu()
        except (EOFError, OSError):
            pass
        if self._quitting:
            return
        self._process.join()
        failed = self._process.exitcode != 0
        with self._lock:
            self._process = None
            self._engine.set_window_open(False)
        self._icon.update_menu()
        if failed:
            self._icon.notify("The window couldn't open. See songsnitch.log in your .songsnitch folder.", "SongSnitch")
        else:
            self._show_tray_hint()

    def _show_tray_hint(self):
        if not TRAY_HINT.exists():
            TRAY_HINT.touch()
            self._icon.notify("Still running down here. Right-click the icon to quit.", "SongSnitch")

    def _on_result(self, status, song):
        if self._process:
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
    App(instance).run()
