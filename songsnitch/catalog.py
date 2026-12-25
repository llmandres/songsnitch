"""Looks up a song by name when the app playing it already says what it is."""
from songsnitch.origins import base_title, main_artist, normalise, search_releases


def pick_release(session, releases):
    title = base_title(session.title)
    artist = normalise(main_artist(session.artist))
    matches = [
        release for release in releases
        if base_title(release.get("trackName", "")) == title
        and artist and artist in normalise(release.get("artistName", ""))
    ]
    exact = [release for release in matches if normalise(release["trackName"]) == normalise(session.title)]
    return next(iter(exact or matches), None)


def find_song(session):
    release = pick_release(session, search_releases({"title": session.title, "artist": session.artist}))
    if not release:
        return None
    return {
        "key": f"itunes-{release['trackId']}",
        "title": session.title,
        "artist": session.artist,
        "album": release.get("collectionName", ""),
        "year": release.get("releaseDate", "")[:4],
        "label": "",
        "genre": release.get("primaryGenreName", ""),
        "cover": release.get("artworkUrl100", "").replace("100x100", "400x400"),
        "url": "",
        "apple_music": release.get("trackViewUrl", ""),
        "altered": False,
        "from": [],
        "heard_in": "",
    }
