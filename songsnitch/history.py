import json
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("SONGSNITCH_HOME") or Path.home() / ".songsnitch")
MAX_SONGS = 500


def is_same(first, second):
    names = [(song["title"].casefold(), song["artist"].casefold()) for song in (first, second)]
    return first["key"] == second["key"] or names[0] == names[1]


class History:
    def __init__(self, path=DATA_DIR / "history.json"):
        self.path = path
        try:
            self.songs = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            self.songs = []

    def find(self, key):
        return next((song for song in self.songs if song["key"] == key), None)

    def add(self, song):
        entry = {name: value for name, value in song.items() if name != "art"}
        others = [saved for saved in self.songs if not is_same(saved, song)]
        self.songs = [entry, *others][:MAX_SONGS]
        self._save()

    def remove(self, key):
        self.songs = [song for song in self.songs if song["key"] != key]
        self._save()

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.songs, ensure_ascii=False, indent=1), "utf-8")
        temporary.replace(self.path)
