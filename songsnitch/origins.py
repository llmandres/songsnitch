"""Finds the film, show or game a song is known from, using iTunes release titles."""
import json
import re
import urllib.parse
from collections import defaultdict

from songsnitch.web import fetch

SEARCH_URL = "https://itunes.apple.com/search?"
QUOTED_WORK = re.compile(r"\bfrom\b[^\"“‘']{0,15}[\"“‘'](.+?)[\"”’'](?=\W|$)", re.I)
SOUNDTRACK = re.compile(
    r"(.+?)[\s:,\-–(\[]+(?:the )?"
    r"(?:(?:original|official|music|motion|picture|film|movie|game|video|tv|television|series|anime|netflix)\s+)*"
    r"(?:soundtrack|score)\b",
    re.I,
)
COMPILATION = re.compile(r"\b(my|best|greatest|hits|various|songs)\b", re.I)


def normalise(text):
    return re.sub(r"\W+", "", text).casefold()


def base_title(title):
    return normalise(re.split(r"[(\[]| - ", title)[0])


def main_artist(artist):
    return re.split(r"[,&]| feat", artist)[0].strip()


def work_in_title(text):
    quoted = QUOTED_WORK.search(text)
    if quoted:
        return quoted[1].strip()
    soundtrack = SOUNDTRACK.match(text)
    if soundtrack and not COMPILATION.search(soundtrack[1]):
        return soundtrack[1].strip()
    return ""


def search_releases(song):
    title = re.split(r"[(\[]", song["title"])[0]
    query = {"term": f"{title} {main_artist(song['artist'])}", "entity": "song", "limit": 50}
    try:
        return json.loads(fetch(SEARCH_URL + urllib.parse.urlencode(query)))["results"]
    except (OSError, ValueError, KeyError):
        return []


def works_from_releases(song, releases):
    """Trust the artist's own releases; cover versions need a second artist to agree."""
    artist = main_artist(song["artist"]).casefold()
    names = {}
    sources = defaultdict(set)
    for release in releases:
        track = release.get("trackName", "")
        if base_title(track) != base_title(song["title"]):
            continue
        work = work_in_title(track) or work_in_title(release.get("collectionName", ""))
        if not work:
            continue
        key = normalise(work)
        names.setdefault(key, work)
        performer = release.get("artistName", "").casefold()
        sources[key].add(performer)
        if artist in performer:
            sources[key].add("original")

    def support(key):
        related = (sources[other] for other in sources if key in other or other in key)
        return len(set().union(*related))

    ranked = sorted(sources, key=lambda key: -len(sources[key]))
    return [names[key] for key in ranked if support(key) >= 2]


def find_origins(song, limit=2):
    if not song["title"]:
        return []
    candidates = [work_in_title(song["title"]), work_in_title(song["album"])]
    candidates += works_from_releases(song, search_releases(song))

    origins = []
    for work in filter(None, candidates):
        name = work.casefold()
        if not any(name in known.casefold() or known.casefold() in name for known in origins):
            origins.append(work)
    return origins[:limit]
