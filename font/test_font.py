import json
import random
import re
import unittest
from string import ascii_letters, punctuation
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build import BOOK, KITTEN, LONGEST, MARKS, PURR, QUIET, SOURCE, VERSION, Sound, answers, fitting
from symbols import CHARS
from say import FONTS, load, say, shape
from triggers import OUT as TRIGGERS, triggers

STATIC, VARIABLE = "GeistMeow-Regular.ttf", "GeistMeow-Variable.ttf"
SOUNDS = [Sound(i, p) for i, p in enumerate(BOOK["sounds"])]
ALL_KNOWN = {" ".join("".join("'" if k == "apos" else k for k in word) for word in keys): text for keys, text in answers().items()}
KNOWN = {word: text for word, text in ALL_KNOWN.items() if " " not in word}
LONGER = {phrase: text for phrase, text in ALL_KNOWN.items() if " " in phrase}
PHRASES = {p.lower() for deck in [*BOOK["pounce"].values(), *map(BOOK.get, ["answers", *QUIET])] for p in deck}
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


class Size(unittest.TestCase):
    def test_a_reply_is_at_most_one_character_longer(self):
        listed = [w for w in (FONTS.parents[2] / "font/words.txt").read_text().split() if w.isalpha() and w.isascii()]
        for word in WORDS + listed:
            if word.lower() in KNOWN:
                continue
            for end in " ?!":
                drawn = say(word + end)[:-1]
                self.assertLessEqual(len(drawn), len(word) + 1, word + end)
                self.assertGreaterEqual(len(drawn), min(len(word), LONGEST) - 3, word + end)

    def test_every_card_can_be_dealt(self):
        for name, cards in BOOK["pounce"].items():
            deck = name if name in MARKS.values() else "any"
            self.assertFalse(set(cards) - {p for size in range(1, LONGEST + 1) for p in fitting(deck, size)}, name)


class Knowing(unittest.TestCase):
    def test_known_words_get_their_answer_before_anything(self):
        for word, text in KNOWN.items():
            for end in (" ", ".", ",", "?", "!", "-", "…"):
                self.assertEqual(say(word + end), text + say(end), word)

    def test_known_words_keep_capitals(self):
        for word, text in KNOWN.items():
            self.assertEqual(say(word.upper() + " "), text.upper() + " ")
            self.assertEqual(say(re.sub(r"'\w", lambda m: m[0].lower(), word.title()) + " "), text[0].upper() + text[1:] + " ")

    def test_only_the_whole_word_counts(self):
        dealt = {p for deck in BOOK["pounce"].values() for p in deck}
        for word, text in KNOWN.items():
            self.assertEqual(say(word), meow(word))
            if text in dealt:
                continue  # A longer word can be dealt the same phrase.
            for longer in (f"x{word}", f"{word}x", f"x'{word}"):
                self.assertNotEqual(say(longer + " "), text + " ", longer)

    def test_marks_have_their_own_answers(self):
        for word in WORDS:
            if word.lower() in KNOWN:
                continue
            for mark, deck in MARKS.items():
                drawn = say(word + mark)
                self.assertIn(drawn[:-1].lower(), {p.lower() for p in BOOK["pounce"][deck]}, word)
                for close in "\"'’”)":
                    self.assertEqual(say(word + close + mark), drawn[:-1] + close + mark, word)
            self.assertEqual(say(word + "!?"), say(word + "?")[:-1] + "!?")
            self.assertEqual(say(word + "?!"), say(word + "?") + "!")

    def test_stretched_words(self):
        for word in ("noo", "noooo", "nooooooooo", "pleaseee", "whyyy"):
            self.assertEqual(say(word + " "), KNOWN[word] + " ")


class Phrases(unittest.TestCase):
    def test_several_words_get_one_answer(self):
        for phrase, text in LONGER.items():
            for end in (" ", ".", "?", "!"):
                self.assertEqual(say(phrase + end), text + say(end), phrase)
            self.assertEqual(say(phrase.replace(" ", "\u00a0") + " "), text + " ", phrase)
            self.assertEqual(say(phrase.upper() + " ").lower(), text.lower() + " ", phrase)

    def test_only_whole_phrases_count(self):
        for phrase, text in LONGER.items():
            # "how are you doingx" is still "how are you", and "you suckx" is not "you suck".
            shorter = {ALL_KNOWN.get(phrase[:i]) for i, c in enumerate(phrase) if c == " "}
            if text not in shorter:
                self.assertFalse(say(f"{phrase}x ").startswith(text + " "), phrase)

    def test_each_letter_typed_is_still_there(self):
        for phrase in LONGER:
            self.assertEqual({c for *_, c in shape(phrase + " ")}, set(range(len(phrase) + 1)), phrase)

    def test_kitten_mode_ignores_them(self):
        for phrase in LONGER:
            self.assertEqual(say(phrase + " ", **{KITTEN: True}), " ".join(map(meow, phrase.split())) + " ")


class Kindness(unittest.TestCase):
    CARE = {word for word, text in ALL_KNOWN.items() if text in BOOK["care"]}
    GENTLE = {t.lower() for t in [PURR, *BOOK["care"], *BOOK["pounce"]["tiny"]]}

    def test_serious_phrases_need_no_full_stop(self):
        for phrase in self.CARE & LONGER.keys():
            self.assertEqual(say(phrase), LONGER[phrase], phrase)
        self.assertNotIn("matter", say("I want to diet "))

    def test_no_jokes_near_a_serious_word(self):
        rng = random.Random(2)
        others = [w for w in [*KNOWN, *WORDS] if w.lower() not in self.CARE and len(w) < 14]
        for word in sorted(self.CARE):
            before, after = rng.choice(others), rng.choice(others)
            for text in (f"{before} {word} ", f"{word} {after} ", f"{word}! {after}? "):
                drawn = say(text)
                other = before if text.startswith(before) else after
                rest = drawn.replace(ALL_KNOWN[word], "", 1).strip(" !?").lower()
                self.assertIn(rest, self.GENTLE | {meow(other).lower()}, text)

    def test_other_words_do_not_go_quiet(self):
        self.assertEqual(say("dog " + "x " * 40 + "funeral ")[:7], "I bite ")

    def test_rude_words_are_never_answered_with_a_taunt(self):
        kind = {t for name in QUIET for t in BOOK[name]}
        self.assertFalse(kind & {t for deck in BOOK["pounce"].values() for t in deck})


class Symbols(unittest.TestCase):
    def test_every_symbol_can_be_typed(self):
        for font in (STATIC, VARIABLE):
            glyf, cmap = TTFont(FONTS / font)["glyf"], TTFont(FONTS / font).getBestCmap()
            for char in map(chr, CHARS):
                (glyph, advance, _), = shape(char, font)
                self.assertGreater(advance, 0, char)
                self.assertGreater(glyf[cmap[ord(char)]].numberOfContours, 0, char)
                self.assertEqual(shape(char, font, calt=False)[0][:2], (glyph, advance))

    def test_a_symbol_ends_a_word(self):
        self.assertEqual(say("vet🐟")[:-1], say("vet ")[:-1])


class Modes(unittest.TestCase):
    def test_kitten_mode_keeps_every_length(self):
        for word in WORDS:
            self.assertEqual(say(word + " ", **{KITTEN: True}), meow(word) + " ", word)
        for word in KNOWN:
            self.assertEqual(say(word + "? ", **{KITTEN: True}), meow(word) + "? ", word)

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
        for name, deck in triggers().items():
            for phrase in deck:
                self.assertEqual(bool(phrase["words"]), name not in QUIET, phrase["text"])

    def test_the_page_never_lists_quiet_words(self):
        shown = {w for deck in triggers().values() for p in deck for w in p["words"]}
        quiet = {text for name in QUIET for text in BOOK[name]}
        self.assertFalse(shown & {word for word, text in ALL_KNOWN.items() if text in quiet})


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
                self.assertEqual(font["name"].getDebugName(5), f"Version {VERSION}")
                self.assertAlmostEqual(font["head"].fontRevision, float(VERSION), 3)

    def test_the_zip_has_the_built_fonts(self):
        with ZipFile(FONTS / "GeistMeow.zip") as archive:
            self.assertEqual(set(archive.namelist()), {"OFL.txt", *(p.name for p in FONTS.glob("GeistMeow-*"))})
            for name in archive.namelist():
                self.assertEqual(archive.read(name), (FONTS / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
