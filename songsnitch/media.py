from typing import NamedTuple

from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)

from songsnitch.origins import base_title, normalise

APP_NAMES = {
    "msedge": "Microsoft Edge",
    "chrome": "Chrome",
    "firefox": "Firefox",
    "308046b0af4a39cb": "Firefox",
    "brave": "Brave",
    "opera": "Opera",
    "spotify": "Spotify",
    "applemusic": "Apple Music",
    "zunemusic": "Media Player",
    "vlc": "VLC",
    "discord": "Discord",
}


def app_name(app_id):
    for fragment, name in APP_NAMES.items():
        if fragment in app_id.lower():
            return name
    package, _, entry = app_id.partition("!")
    if entry:
        return package.split("_")[0].split(".")[-1]
    return app_id.removesuffix(".exe")


def song_title(app, title):
    """Some apps give their own name or slogan instead of a title."""
    return "" if title.casefold().startswith(app.casefold()) else title


MUSIC_PLAYERS = {"Spotify", "Apple Music"}


class Session(NamedTuple):
    app: str
    title: str
    artist: str
    handle: object = None


class MediaSessions:
    """Reads and controls what other apps are playing."""

    def __init__(self):
        self._manager = None

    async def playing(self):
        sessions = []
        try:
            self._manager = self._manager or await SessionManager.request_async()
            for session in self._manager.get_sessions():
                if session.get_playback_info().playback_status != PlaybackStatus.PLAYING:
                    continue
                info = await session.try_get_media_properties_async()
                app = app_name(session.source_app_user_model_id)
                sessions.append(Session(app, song_title(app, info.title or ""), info.artist or "", session))
        except OSError:
            pass
        return sessions

    def playback(self, source):
        """Return "playing", "paused", or "" when the source can't be controlled."""
        try:
            info = self._playback_info(source)
        except OSError:
            return ""
        if not info:
            return ""
        if info.playback_status == PlaybackStatus.PLAYING and info.controls.is_pause_enabled:
            return "playing"
        if info.playback_status == PlaybackStatus.PAUSED and info.controls.is_play_enabled:
            return "paused"
        return ""

    def toggle(self, source):
        playback = self.playback(source)
        if playback == "playing":
            source.handle.try_pause_async()
        elif playback == "paused":
            source.handle.try_play_async()

    def _playback_info(self, source):
        return source.handle.get_playback_info() if source and source.handle else None


def is_music_player(session):
    return session.app in MUSIC_PLAYERS and bool(session.title and session.artist)


def has_title(session, song):
    title = base_title(song["title"])
    return bool(title) and title in normalise(session.title)


def find_source(song, sessions):
    """Pick the session a song came from: one naming it, or the only one playing."""
    for session in sessions:
        if has_title(session, song):
            return session
    return sessions[0] if len(sessions) == 1 else None


def describe_source(song, session):
    if not session:
        return ""
    if has_title(session, song) or not session.title:
        return session.app
    return f"{session.app}, “{session.title}”"
