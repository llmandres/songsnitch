import asyncio

from aiohttp_retry import ExponentialRetry
from shazamio import Shazam
from shazamio.client import HTTPClient

TIMEOUT_SECONDS = 20
ALTERED_SKEW = 0.005


class RateLimited(Exception):
    pass


class SingleRequestClient(HTTPClient):
    """The default client retries a 429 several times in a row, which extends the limit."""

    def __init__(self):
        super().__init__(ExponentialRetry(attempts=1))

    async def request(self, method, url, **kwargs):
        async with self._ensure_client().request(method, url, **kwargs) as response:
            if response.status == 429:
                raise RateLimited
            response.raise_for_status()
            return await response.json(content_type=None)


def create_client():
    return Shazam(http_client=SingleRequestClient())


async def identify(client, wav, max_skew=None):
    answer = await asyncio.wait_for(client.recognize(wav, max_skew=max_skew), TIMEOUT_SECONDS)
    return parse_answer(answer)


def apple_music_link(track):
    for option in (track.get("hub") or {}).get("options") or []:
        for action in option.get("actions") or []:
            uri = action.get("uri", "")
            if uri.startswith("https://music.apple.com/"):
                return uri.split("&")[0]
    return ""


def parse_answer(answer):
    track = answer.get("track")
    if not track:
        return None

    metadata = {}
    for section in track.get("sections", []):
        for item in section.get("metadata") or []:
            metadata[item.get("title", "").lower()] = item.get("text", "")

    images = track.get("images") or {}
    match = (answer.get("matches") or [{}])[0]
    skew = max(abs(match.get("timeskew") or 0), abs(match.get("frequencyskew") or 0))
    return {
        "key": str(track.get("key", "")),
        "title": track.get("title", ""),
        "artist": track.get("subtitle", ""),
        "album": metadata.get("album", ""),
        "year": metadata.get("released", ""),
        "label": metadata.get("label", ""),
        "genre": (track.get("genres") or {}).get("primary", ""),
        "cover": images.get("coverarthq") or images.get("coverart") or "",
        "url": track.get("url", ""),
        "apple_music": apple_music_link(track),
        "altered": skew > ALTERED_SKEW,
        "from": [],
        "heard_in": "",
    }
