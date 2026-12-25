import unittest

from songsnitch.catalog import pick_release
from songsnitch.media import Session, is_music_player

SESSION = Session("Spotify", "Gurenge", "LiSA")


def release(track, artist):
    return {"trackName": track, "artistName": artist}


class PickReleaseTest(unittest.TestCase):
    def test_exact_title_is_preferred(self):
        live, original = release("Gurenge (Live)", "LiSA"), release("Gurenge", "LiSA")
        self.assertIs(pick_release(SESSION, [live, original]), original)

    def test_other_artists_are_rejected(self):
        self.assertIsNone(pick_release(SESSION, [release("Gurenge", "Akano")]))

    def test_only_named_songs_in_music_players(self):
        self.assertTrue(is_music_player(SESSION))
        self.assertFalse(is_music_player(Session("Spotify", "Advertisement", "")))
        self.assertFalse(is_music_player(Session("Chrome", "Gurenge", "LiSA")))


if __name__ == "__main__":
    unittest.main()
