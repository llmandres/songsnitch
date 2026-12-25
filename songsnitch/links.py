import os
import urllib.parse
import webbrowser

SEARCH_URLS = {
    "spotify": "https://open.spotify.com/search/{}",
    "youtube": "https://www.youtube.com/results?search_query={}",
    "youtube_music": "https://music.youtube.com/search?q={}",
    "apple_music": "https://music.apple.com/search?term={}",
    "soundcloud": "https://soundcloud.com/search?q={}",
    "deezer": "https://www.deezer.com/search/{}",
    "shazam": "",
}


def link_for(song, service):
    """Prefer the exact page when it's known, otherwise search for the song."""
    direct = {"shazam": "url", "apple_music": "apple_music"}.get(service)
    if direct and song.get(direct, "").startswith("https://"):
        return song[direct]
    query = urllib.parse.quote(f"{song['title']} {song['artist']}", safe="")
    return SEARCH_URLS[service].format(query)


def open_song(song, service):
    url = link_for(song, service)
    if service == "spotify":
        try:
            os.startfile("spotify:search:" + url.rsplit("/", 1)[1])
            return
        except OSError:
            pass
    if url:
        webbrowser.open(url)
