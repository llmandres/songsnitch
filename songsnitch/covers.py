import base64
import io

from PIL import Image

from songsnitch.web import fetch

DARK = (16, 18, 20)
LIGHT = (250, 250, 247)


def luminance(colour):
    channels = []
    for value in colour:
        value /= 255
        channels.append(value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(first, second):
    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


def saturation(colour):
    return max(colour) - min(colour)


def readable_on(colour):
    return max((DARK, LIGHT), key=lambda ink: contrast(ink, colour))


def to_hex(colour):
    return "#%02x%02x%02x" % colour


def palette(image):
    """Pick window colours from a cover, keeping text contrast at 7:1 or better."""
    reduced = image.convert("RGB").resize((80, 80)).quantize(8)
    values = reduced.getpalette()
    colours = [(count, tuple(values[i * 3:i * 3 + 3])) for count, i in reduced.getcolors()]

    background = max(colours, key=lambda c: c[0] * (0.25 + saturation(c[1]) / 255))[1]
    ink = readable_on(background)
    target = 255 if ink == DARK else 0
    while contrast(ink, background) < 7:
        background = tuple(round(value + (target - value) * 0.08) for value in background)

    visible = [colour for _, colour in colours if contrast(colour, background) >= 3]
    accent = max(visible, key=saturation) if visible else ink
    return {
        "bg": to_hex(background),
        "ink": to_hex(ink),
        "accent": to_hex(accent),
        "on": to_hex(readable_on(accent)),
    }


def add_cover(song):
    try:
        data = fetch(song["cover"])
        song["colours"] = palette(Image.open(io.BytesIO(data)))
        song["art"] = "data:image/jpeg;base64," + base64.b64encode(data).decode()
    except (OSError, ValueError):
        pass
