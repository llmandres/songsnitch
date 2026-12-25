import unittest

from songsnitch.origins import base_title, work_in_title, works_from_releases


def release(track, artist, album=""):
    return {"trackName": track, "artistName": artist, "collectionName": album}


class WorkInTitleTest(unittest.TestCase):
    def test_quoted_work(self):
        self.assertEqual(work_in_title('Gurenge (From "Demon Slayer")'), "Demon Slayer")

    def test_soundtrack_album(self):
        self.assertEqual(work_in_title("Daybreakers (Original Motion Picture Soundtrack)"), "Daybreakers")

    def test_compilation_is_ignored(self):
        self.assertEqual(work_in_title("Alive - My Soundtrack"), "")

    def test_plain_album(self):
        self.assertEqual(work_in_title("After Hours"), "")


class ReleasesTest(unittest.TestCase):
    song = {"title": "Shallow", "artist": "Lady Gaga & Bradley Cooper"}

    def test_original_artist_is_enough(self):
        releases = [release("Shallow", "Lady Gaga & Bradley Cooper", "A Star Is Born Soundtrack")]
        self.assertEqual(works_from_releases(self.song, releases), ["A Star Is Born"])

    def test_single_cover_is_not_enough(self):
        releases = [release('Shallow (From "Another Film")', "Someone Else")]
        self.assertEqual(works_from_releases(self.song, releases), [])

    def test_other_songs_are_skipped(self):
        releases = [release("Always Remember Us This Way", "Lady Gaga", "A Star Is Born Soundtrack")]
        self.assertEqual(works_from_releases(self.song, releases), [])

    def test_base_title_drops_version(self):
        self.assertEqual(base_title("Gurenge (TV Version)"), base_title("Gurenge - Live"))


if __name__ == "__main__":
    unittest.main()
