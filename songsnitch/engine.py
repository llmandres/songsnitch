import asyncio
import logging
import os
import threading
import time
import urllib.parse
import webbrowser

from songsnitch import shazam
from songsnitch.audio import Listener
from songsnitch.covers import add_cover
from songsnitch.history import History
from songsnitch.media import MediaSessions, describe_source, find_source
from songsnitch.origins import find_origins

MAX_ATTEMPTS = 4
MAX_RATE_LIMITS = 3
AUTO_INTERVAL = 25
MAX_BACKOFF = 600

log = logging.getLogger("songsnitch")


class Engine:
    """Listens, identifies songs and keeps the state shown in the window."""

    def __init__(self, on_result):
        self._on_result = on_result
        self._listener = Listener()
        self._history = History()
        self._media = MediaSessions()
        self._source = None
        self._lock = threading.Lock()
        self._state = {"status": "idle", "song": None, "auto": False, "note": "", "revision": 0}
        self._wake = threading.Event()
        self._requested = False
        self._window_open = False
        threading.Thread(target=lambda: asyncio.run(self._run()), daemon=True).start()

    def poll(self):
        with self._lock:
            state = {name: value for name, value in self._state.items() if name != "song"}
        return {
            **state,
            "levels": self._listener.levels(),
            "error": self._listener.error,
            "playback": self._media.playback(self._source),
        }

    def details(self):
        with self._lock:
            return {"song": self._state["song"], "history": self._history.songs[:60]}

    def listen(self):
        self._requested = True
        self._refresh_listener()
        self._wake.set()

    def set_auto(self, enabled):
        self._update(auto=bool(enabled))
        self._refresh_listener()
        self._wake.set()

    def toggle_playback(self):
        self._media.toggle(self._source)

    def show(self, key):
        saved = self._history.find(key)
        if saved:
            song = dict(saved)
            add_cover(song)
            self._source = None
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

    @property
    def auto(self):
        return self._state["auto"]

    def set_window_open(self, is_open):
        self._window_open = is_open
        self._refresh_listener()

    def close(self):
        """Block further changes once any history write has finished."""
        self._lock.acquire()

    def _refresh_listener(self):
        busy = self._requested or self._state["status"] == "listening"
        self._listener.set_active(self._window_open or self._state["auto"] or busy)

    def _finish(self, status, note=""):
        self._update(status=status, note=note)
        self._on_result(status, None)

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
                        self._update(status="listening", note="")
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
                        self._finish("offline")
                    delay = 45 if self._state["auto"] else 0
                self._refresh_listener()

    async def _identify_now(self, client):
        started = time.monotonic()
        attempts = rate_limits = 0
        while attempts < MAX_ATTEMPTS:
            heard = self._listener.heard_seconds()
            if heard < 4:
                waited = time.monotonic() - started
                if waited > 9 and heard < 0.5:
                    self._finish("silent")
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
                    self._finish("busy")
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
            f"{session.app} says: {session.title}" + (f", {session.artist}" if session.artist else "")
            for session in await self._media.playing()
            if session.title
        ]
        self._finish("nomatch", " · ".join(sessions[:2]))

    async def _show_match(self, song):
        current = self._state["song"]
        if current and current["key"] == song["key"] and self._state["status"] == "found":
            return
        source = find_source(song, await self._media.playing())
        song["heard_in"] = describe_source(song, source)
        song["at"] = time.time()
        await asyncio.to_thread(add_cover, song)
        self._source = source
        self._update(song=song, status="found", note="")
        self._remember(song)

        origins = await asyncio.to_thread(find_origins, song)
        if origins:
            song = {**song, "from": origins}
            if self._state["song"]["key"] == song["key"]:
                self._update(song=song)
            self._remember(song)
        self._on_result("found", song)
