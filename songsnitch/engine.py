import asyncio
import logging
import threading
import time

from songsnitch import shazam
from songsnitch.audio import Listener
from songsnitch.catalog import find_song
from songsnitch.covers import add_cover
from songsnitch.history import History, is_same
from songsnitch.links import open_song
from songsnitch.media import MediaSessions, describe_source, find_source, is_music_player
from songsnitch.origins import find_origins

# Shazam answers about three lookups a minute, then refuses until the minute is over
MAX_ATTEMPTS = 2
ATTEMPT_INTERVAL = 7
RETRY_INTERVAL = 12
CLIP_SECONDS = 5
MAX_WAIT = 90
AUTO_INTERVAL = 30
MAX_BACKOFF = 600

log = logging.getLogger("songsnitch")


class Restarted(Exception):
    """The user asked for a new song while the last one was still waiting."""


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
        if song:
            open_song(song, service)

    @property
    def auto(self):
        return self._state["auto"]

    @property
    def _looking_up(self):
        return self._state["status"] in ("listening", "waiting")

    def set_window_open(self, is_open):
        self._window_open = is_open
        self._refresh_listener()

    def close(self):
        """Block further changes once any history write has finished."""
        self._lock.acquire()

    def _refresh_listener(self):
        busy = self._requested or self._looking_up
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
                        song = await self._identify_from_player()
                        if not song:
                            song = await shazam.identify(client, self._listener.wav(10), max_skew=1e-3)
                        if song:
                            await self._show_match(song)
                        delay, backoff = AUTO_INTERVAL, 30
                except Restarted:
                    self._wake.set()
                except shazam.RateLimited:
                    if self._looking_up:
                        self._finish("busy", await self._session_note())
                    if self._state["auto"]:
                        delay, backoff = backoff, min(backoff * 2, MAX_BACKOFF)
                except Exception:
                    log.exception("Lookup failed")
                    if self._looking_up:
                        self._finish("offline")
                    delay = 45 if self._state["auto"] else 0
                self._refresh_listener()

    async def _identify_now(self, client):
        song = await self._identify_from_player()
        if song:
            await self._show_match(song)
            return

        started = time.monotonic()
        attempts = 0
        while attempts < MAX_ATTEMPTS:
            # Anything from before the request may belong to another song
            waited = time.monotonic() - started
            heard = min(self._listener.heard_seconds(), waited)
            if heard < CLIP_SECONDS:
                if waited > 9 and heard < 0.5:
                    self._finish("silent")
                    return
                if waited > 30:
                    break
                await asyncio.sleep(0.25)
                continue

            recorded = time.monotonic()
            song = await self._identify_clip(client, self._listener.wav(heard))
            if song:
                age = round(time.monotonic() - recorded)
                note = f"This was playing {age} seconds ago, when you pressed the button." if age > 10 else ""
                await self._show_match(song, note)
                return
            attempts += 1
            if attempts < MAX_ATTEMPTS:
                self._update(status="listening")
                await asyncio.sleep(ATTEMPT_INTERVAL)

        self._finish("nomatch", await self._session_note())

    async def _identify_clip(self, client, wav):
        """Keep the clip until Shazam accepts it, so it doesn't matter if the song ends."""
        started = time.monotonic()
        while True:
            try:
                return await shazam.identify(client, wav)
            except shazam.RateLimited:
                if time.monotonic() - started > MAX_WAIT:
                    raise
            self._update(status="waiting")
            await asyncio.to_thread(self._wake.wait, RETRY_INTERVAL)
            self._wake.clear()
            if self._requested:
                raise Restarted

    async def _identify_from_player(self):
        """Music apps name their song, so there's no need to ask Shazam."""
        sessions = await self._media.playing()
        if len(sessions) != 1 or not is_music_player(sessions[0]):
            return None
        return await asyncio.to_thread(find_song, sessions[0])

    async def _session_note(self):
        sessions = [
            f"{session.app} says: {session.title}" + (f", {session.artist}" if session.artist else "")
            for session in await self._media.playing()
            if session.title
        ]
        return " · ".join(sessions[:2])

    async def _show_match(self, song, note=""):
        current = self._state["song"]
        if current and is_same(current, song) and self._state["status"] == "found":
            return
        source = find_source(song, await self._media.playing())
        song["heard_in"] = describe_source(song, source)
        song["at"] = time.time()
        await asyncio.to_thread(add_cover, song)
        self._source = source
        self._update(song=song, status="found", note=note)
        self._remember(song)

        origins = await asyncio.to_thread(find_origins, song)
        if origins:
            song = {**song, "from": origins}
            if self._state["song"]["key"] == song["key"]:
                self._update(song=song)
            self._remember(song)
        self._on_result("found", song)
