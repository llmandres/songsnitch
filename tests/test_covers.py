import unittest

from PIL import Image

from songsnitch.covers import contrast, palette


def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


class PaletteTest(unittest.TestCase):
    def test_text_stays_readable(self):
        for colour in ((0, 0, 0), (255, 255, 255), (128, 128, 128), (220, 40, 40), (30, 90, 200)):
            with self.subTest(colour=colour):
                colours = palette(Image.new("RGB", (64, 64), colour))
                self.assertGreaterEqual(contrast(rgb(colours["ink"]), rgb(colours["bg"])), 7)
                self.assertGreaterEqual(contrast(rgb(colours["on"]), rgb(colours["accent"])), 4.5)


if __name__ == "__main__":
    unittest.main()
