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
    return app_id.split("!")[0].removesuffix(".exe")


async def now_playing():
    """Return (app, title, artist) for every media session that is playing."""
    playing = []
    try:
        manager = await SessionManager.request_async()
        for session in manager.get_sessions():
            if session.get_playback_info().playback_status != PlaybackStatus.PLAYING:
                continue
            info = await session.try_get_media_properties_async()
            playing.append((app_name(session.source_app_user_model_id), info.title or "", info.artist or ""))
    except OSError:
        pass
    return playing


def heard_in(song, playing):
    title = base_title(song["title"])
    for app, media_title, _ in playing:
        if title and title in normalise(media_title):
            return app
    if len(playing) == 1:
        app, media_title, _ = playing[0]
        return f"{app}, “{media_title}”" if media_title else app
    return ""
