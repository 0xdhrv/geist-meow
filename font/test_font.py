import json
import random
import re
import unittest
from string import ascii_letters, punctuation

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build import BOOK, KITTEN, SOURCE, Sound
from say import FONTS, load, say, shape
from triggers import OUT as TRIGGERS, triggers

STATIC, VARIABLE = "GeistMeow-Regular.ttf", "GeistMeow-Variable.ttf"
SOUNDS = [Sound(i, p) for i, p in enumerate(BOOK["sounds"])]
PHRASES = {p.lower() for deck in BOOK["pounce"].values() for p in deck}
RNG = random.Random(1)
WORDS = ["".join(RNG.choices(ascii_letters, k=RNG.randint(1, 14))) for _ in range(1500)]


def meow(word):
    """What the live sound should be, worked out without the font."""
    first = word[0].lower()
    sound = next(s for s, keys in zip(SOUNDS, BOOK["sounds"].values()) if first in keys)
    i, out = 0, ""
    for n, char in enumerate(word):
        drawn = sound.last(i) if n == len(word) - 1 else sound.letters[i]
        out += drawn.upper() if char.isupper() else drawn
        i = sound.next(i)
    return out


class Meowing(unittest.TestCase):
    def test_every_first_letter_has_one_sound(self):
        self.assertEqual(sorted("".join(BOOK["sounds"].values())), sorted("abcdefghijklmnopqrstuvwxyz"))

    def test_unfinished_words_meow_letter_for_letter(self):
        for word in WORDS:
            self.assertEqual(say(word), meow(word), word)

    def test_finished_words_keep_the_sound_or_become_a_phrase(self):
        kept = pounced = 0
        for word in WORDS:
            drawn = say(word + " ")[:-1]
            if drawn == meow(word) and len(word) > 2:
                kept += 1
            else:
                self.assertIn(drawn.lower(), PHRASES, word)
                pounced += 1
        self.assertGreater(kept, 300)
        self.assertGreater(pounced, 300)

    def test_a_word_reads_the_same_anywhere(self):
        for word in WORDS[:300]:
            drawn = say(word + " ")
            self.assertEqual(say(f"cats {word} 12"), f"{say('cats ')}{drawn}12", word)

    def test_capitals(self):
        for word in ("hello", "please", "meeting", "keyboard", "font", "thursday"):
            low = say(word + " ")
            self.assertEqual(say(word.upper() + " "), low.upper())
            self.assertEqual(say(word.title() + " "), low[0].upper() + low[1:])

    def test_apostrophes_join_and_accents_fold(self):
        for mark in "'’":
            self.assertEqual(len(say(f"don{mark}t")), 5)
        self.assertEqual(say("résumé "), say("resume "))

    def test_only_letters_change(self):
        for text in ("12:30", "3.14 + 2 = 5.14", "Привет", punctuation, "$1,200.00", "2026-12-24"):
            self.assertEqual(say(text), text)
        self.assertEqual(say("..."), "🐾🐾🐾")
        self.assertEqual(say("…"), "🐾🐾🐾")


class Modes(unittest.TestCase):
    def test_kitten_mode_keeps_every_length(self):
        for word in WORDS:
            self.assertEqual(say(word + " ", **{KITTEN: True}), meow(word) + " ", word)

    def test_off_is_plain_geist(self):
        geist = hb.Font(hb.Face(hb.Blob.from_file_path(str(SOURCE))))
        text = "Office waffles, “fjord” 12:30 AVATAR To Résumé... "
        for features in ({}, {"tnum": True}, {"ss01": True, "ss05": True}, {"frac": True}):
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(geist, buf, features)
            plain = [(i.codepoint, p.x_advance, i.cluster) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]
            for font in (STATIC, VARIABLE):
                self.assertEqual(shape(text, font, calt=False, liga=True, **features), plain)


class Phrasebook(unittest.TestCase):
    def test_the_page_matches_the_font(self):
        self.assertEqual(json.loads(TRIGGERS.read_text()), triggers())

    def test_every_phrase_has_a_word(self):
        for deck in triggers().values():
            for phrase in deck:
                self.assertTrue(phrase["words"], phrase["text"])


class Files(unittest.TestCase):
    def test_no_working_glyph_is_ever_drawn(self):
        for font in (STATIC, VARIABLE):
            chars = load(font)[1]
            for word in WORDS:
                for g, advance, _ in shape(f"{word}, {word.lower()}! ", font):
                    self.assertTrue(advance or chars[g].startswith("<"), word)
                    self.assertFalse(advance and re.match(r"<.+>", chars[g]), (word, chars[g]))

    def test_both_fonts_say_the_same(self):
        text = " ".join(WORDS)
        self.assertEqual(say(text, STATIC), say(text, VARIABLE))

    def test_weights_change_widths_but_not_working_glyphs(self):
        blob = hb.Blob.from_file_path(str(FONTS / VARIABLE))
        font = hb.Font(hb.Face(blob))
        order = TTFont(FONTS / VARIABLE).getGlyphOrder()
        for weight in (100, 900):
            font.set_variations({"wght": weight})
            # The last glyph is the paw. The zero-width ones sit just before it.
            self.assertEqual({font.get_glyph_h_advance(i) for i in range(len(order) - 3000, len(order) - 1)}, {0})
            self.assertEqual(font.get_glyph_h_advance(len(order) - 1), 660)

    def test_names(self):
        for path in sorted(FONTS.glob("GeistMeow-*")):
            with TTFont(path) as font:
                self.assertEqual(font["name"].getBestFamilyName(), "Geist Meow")
                self.assertIn("Geist Project Authors", font["name"].getDebugName(0))


if __name__ == "__main__":
    unittest.main()
