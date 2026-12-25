import unittest

from songsnitch.media import Session, app_name, describe_source, find_source, song_title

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

    def test_packaged_app_names(self):
        self.assertEqual(app_name("BytedancePte.Ltd.TikTok_6yccndn6064se!App"), "TikTok")
        self.assertEqual(app_name("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"), "Spotify")
        self.assertEqual(app_name("Player.exe"), "Player")

    def test_slogans_are_not_titles(self):
        self.assertEqual(song_title("TikTok", "TikTok - Make Your Day"), "")
        self.assertEqual(song_title("Chrome", "Gurenge"), "Gurenge")


if __name__ == "__main__":
    unittest.main()
