import unittest

from songsnitch.shazam import parse_answer


class ParseAnswerTest(unittest.TestCase):
    def test_no_match(self):
        self.assertIsNone(parse_answer({"matches": []}))

    def test_match(self):
        song = parse_answer({
            "matches": [{"timeskew": 0.0001, "frequencyskew": 0}],
            "track": {
                "key": 1,
                "title": "Gurenge",
                "subtitle": "LiSA",
                "genres": {"primary": "J-Pop"},
                "sections": [{"metadata": [{"title": "Album", "text": "LEO-NiNE"}]}, {}],
            },
        })
        self.assertEqual((song["key"], song["title"], song["artist"]), ("1", "Gurenge", "LiSA"))
        self.assertEqual((song["album"], song["genre"], song["year"]), ("LEO-NiNE", "J-Pop", ""))
        self.assertFalse(song["altered"])

    def test_sped_up_version(self):
        song = parse_answer({"matches": [{"timeskew": 0.02}], "track": {"title": "Song"}})
        self.assertTrue(song["altered"])


if __name__ == "__main__":
    unittest.main()
