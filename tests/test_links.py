import unittest

from songsnitch.links import SEARCH_URLS, link_for

SONG = {"title": "AC/DC & Friends", "artist": "Someone", "url": "", "apple_music": "https://music.apple.com/x?i=1"}


class LinksTest(unittest.TestCase):
    def test_exact_page_is_preferred(self):
        self.assertEqual(link_for(SONG, "apple_music"), "https://music.apple.com/x?i=1")

    def test_search_is_escaped(self):
        for service in SEARCH_URLS.keys() - {"shazam", "apple_music"}:
            self.assertTrue(link_for(SONG, service).endswith("AC%2FDC%20%26%20Friends%20Someone"), service)

    def test_songs_saved_by_older_versions(self):
        old = {"title": "Gurenge", "artist": "LiSA", "url": "https://www.shazam.com/track/1"}
        self.assertEqual(link_for(old, "shazam"), "https://www.shazam.com/track/1")
        self.assertIn("music.apple.com/search", link_for(old, "apple_music"))


if __name__ == "__main__":
    unittest.main()
