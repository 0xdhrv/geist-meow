"""Print what the font draws: .venv/bin/python say.py "hello there, how are you?" """

import sys
from functools import cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from symbols import SYMBOLS

FONTS = Path(__file__).parent.parent / "site" / "public" / "fonts"


@cache
def load(name):
    path = FONTS / name
    font = TTFont(path)
    names = {g: chr(u) for u, g in sorted(font.getBestCmap().items(), reverse=True)}
    # A symbol can stand for several emoji. Read it back as the first.
    names |= {font.getBestCmap()[ord(chars[0])]: chars[0] for chars, *_ in SYMBOLS.values()}
    chars = [names.get(g, f"<{g}>") for g in font.getGlyphOrder()]
    return hb.Font(hb.Face(hb.Blob.from_file_path(str(path)))), chars


def shape(text, font="GeistMeow-Regular.ttf", **features):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    face, _ = load(font)
    hb.shape(face, buf, {"liga": False, **features})
    return [(i.codepoint, p.x_advance, i.cluster) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def say(text, font="GeistMeow-Regular.ttf", **features):
    """The drawn text. Zero-width working glyphs are dropped."""
    chars = load(font)[1]
    return "".join(chars[g] for g, advance, _ in shape(text, font, **features) if advance)


if __name__ == "__main__":
    for line in sys.argv[1:] or sys.stdin.read().splitlines():
        print(say(line))
