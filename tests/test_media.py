import unittest

from songsnitch.media import Session, describe_source, find_source

SONG = {"title": "Gurenge (TV Version)"}
SPOTIFY = Session("Spotify", "Gurenge", "LiSA")
VIDEO = Session("Microsoft Edge", "Top 10 openings", "Someone")


class SourceTest(unittest.TestCase):
    def test_matching_title_wins(self):
        self.assertIs(find_source(SONG, [VIDEO, SPOTIFY]), SPOTIFY)

    def test_only_session_is_used(self):
        self.assertIs(find_source(SONG, [VIDEO]), VIDEO)

    def test_ambiguous_sessions_are_not_guessed(self):
        self.assertIsNone(find_source(SONG, [VIDEO, VIDEO]))

    def test_description(self):
        self.assertEqual(describe_source(SONG, SPOTIFY), "Spotify")
        self.assertEqual(describe_source(SONG, VIDEO), "Microsoft Edge, “Top 10 openings”")
        self.assertEqual(describe_source(SONG, None), "")


if __name__ == "__main__":
    unittest.main()
