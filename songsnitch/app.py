import asyncio
import ctypes
import logging
import os
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

import webview

from songsnitch import shazam
from songsnitch.audio import Listener
from songsnitch.covers import add_cover
from songsnitch.history import History
from songsnitch.limits import apply_limits
from songsnitch.media import heard_in, now_playing
from songsnitch.origins import find_origins

UI_DIR = Path(__file__).parent / "ui"
MAX_ATTEMPTS = 4
MAX_RATE_LIMITS = 3
AUTO_INTERVAL = 25
MAX_BACKOFF = 600

log = logging.getLogger("songsnitch")


class Api:
    """Methods without a leading underscore are callable from the window."""

    def __init__(self):
        self._listener = Listener()
        self._history = History()
        self._lock = threading.Lock()
        self._state = {"status": "idle", "song": None, "auto": False, "note": "", "revision": 0}
        self._wake = threading.Event()
        self._requested = False
        threading.Thread(target=lambda: asyncio.run(self._run()), daemon=True).start()

    def poll(self):
        with self._lock:
            state = {name: value for name, value in self._state.items() if name != "song"}
        return {**state, "levels": self._listener.levels(), "error": self._listener.error}

    def details(self):
        with self._lock:
            return {"song": self._state["song"], "history": self._history.songs[:60]}

    def listen(self):
        self._requested = True
        self._wake.set()

    def set_auto(self, enabled):
        self._update(auto=bool(enabled))
        self._wake.set()

    def show(self, key):
        saved = self._history.find(key)
        if saved:
            song = dict(saved)
            add_cover(song)
            self._update(song=song, status="found", note="")

    def forget(self, key):
        with self._lock:
            self._history.remove(key)
            self._state["revision"] += 1

    def open(self, service):
        song = self._state["song"]
        if not song:
            return
        query = urllib.parse.quote(f"{song['title']} {song['artist']}")
        if service == "spotify":
            try:
                os.startfile(f"spotify:search:{query}")
            except OSError:
                webbrowser.open(f"https://open.spotify.com/search/{query}")
        elif service == "youtube":
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
        elif service == "shazam" and song["url"].startswith("https://"):
            webbrowser.open(song["url"])

    def _update(self, **changes):
        with self._lock:
            self._state.update(changes)
            self._state["revision"] += 1

    def _remember(self, song):
        with self._lock:
            self._history.add(song)
            self._state["revision"] += 1

    async def _run(self):
        delay = 0
        backoff = 30
        async with shazam.create_client() as client:
            while True:
                timeout = delay or (4 if self._state["auto"] else None)
                await asyncio.to_thread(self._wake.wait, timeout)
                self._wake.clear()
                delay = 0
                try:
                    if self._requested:
                        self._requested = False
                        await self._identify_now(client)
                    elif self._state["auto"] and self._listener.heard_seconds() >= 8:
                        song = await shazam.identify(client, self._listener.wav(10), max_skew=1e-3)
                        if song:
                            await self._show_match(song)
                        delay, backoff = AUTO_INTERVAL, 30
                except shazam.RateLimited:
                    delay, backoff = backoff, min(backoff * 2, MAX_BACKOFF)
                except Exception:
                    log.exception("Lookup failed")
                    if self._state["status"] == "listening":
                        self._update(status="offline")
                    delay = 45 if self._state["auto"] else 0

    async def _identify_now(self, client):
        self._update(status="listening", note="")
        started = time.monotonic()
        attempts = rate_limits = 0
        while attempts < MAX_ATTEMPTS:
            heard = self._listener.heard_seconds()
            if heard < 4:
                waited = time.monotonic() - started
                if waited > 9 and heard < 0.5:
                    self._update(status="silent")
                    return
                if waited > 30:
                    break
                await asyncio.sleep(0.25)
                continue

            try:
                song = await shazam.identify(client, self._listener.wav(heard))
            except shazam.RateLimited:
                rate_limits += 1
                if rate_limits > MAX_RATE_LIMITS:
                    self._update(status="busy")
                    return
                self._update(note="Shazam is busy. Trying again in a few seconds.")
                await asyncio.sleep(3 * rate_limits)
                continue

            if song:
                await self._show_match(song)
                return
            attempts += 1
            if attempts < MAX_ATTEMPTS:
                await asyncio.sleep(4)

        sessions = [
            f"{app} says: {title}" + (f", {artist}" if artist else "")
            for app, title, artist in await now_playing()
            if title
        ]
        self._update(status="nomatch", note=" · ".join(sessions[:2]))

    async def _show_match(self, song):
        current = self._state["song"]
        if current and current["key"] == song["key"] and self._state["status"] == "found":
            return
        song["heard_in"] = heard_in(song, await now_playing())
        song["at"] = time.time()
        await asyncio.to_thread(add_cover, song)
        self._update(song=song, status="found", note="")
        self._remember(song)

        origins = await asyncio.to_thread(find_origins, song)
        if origins:
            song = {**song, "from": origins}
            if self._state["song"]["key"] == song["key"]:
                self._update(song=song)
            self._remember(song)


def main():
    logging.basicConfig(level=logging.WARNING)
    apply_limits()
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SongSnitch")

    api = Api()
    webview.create_window(
        "SongSnitch",
        str(UI_DIR / "index.html"),
        js_api=api,
        width=430,
        height=780,
        min_size=(380, 600),
        background_color="#dde5dc",
        text_select=True,
    )
    webview.start(icon=str(UI_DIR / "icon.ico"))

    # The worker blocks on an event, so a normal interpreter exit would hang.
    # Taking the lock first lets a history write finish.
    with api._lock:
        os._exit(0)
