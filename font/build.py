"""Build Geist Meow: Geist, with a cat on the keyboard.

All of it is OpenType substitution. There is no script and no randomness, so
"random" is a hash: a state machine walks each word letter by letter. The state it
ends in and its length pick what the cat says, so a reply is about as long as the
word. The text underneath never changes.

    letters   h     e     l     l     o     (space)
    hash      h.12  h.40  h.7   h.51  h.33
    meowing   m     r     r     o     w              no pounce: draw the sound
    pounce    dead  dead  dead  dead  token          state 33 + "o", 5 letters: a phrase
    drawn     not me

Before the hash gets to pick, the cat checks two things: whether it knows the
word or the whole phrase, and whether a "?" or "!" comes next.
"""

import codecs
import random
import re
import shutil
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path
from string import ascii_lowercase
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.varLib.instancer import instantiateVariableFont

from symbols import CHARS, SYMBOLS, draw

ROOT = Path(__file__).parent
SOURCE = ROOT / "source" / "Geist-Variable.ttf"
OUT = ROOT.parent / "site" / "public" / "fonts"
BOOK = tomllib.loads((ROOT / "phrasebook.toml").read_text())
# Written into the fonts. A release is tagged with it: v1.000.
VERSION = "1.000"
KITTEN = "ss20"

# SEED lays out the states: the site draws some of its paths. Change DEAL to deal every
# phrase to different words. This one leaves "the" and "and" meowing.
SEED, DEAL = 9, 574
# Hash states by word length: 1 letter, 2 letters, 3 letters, 4 or more.
BUCKETS = [8, 8, 16, 32]
STATES = sum(BUCKETS)
KEYS = [*ascii_lowercase, "apos"]
# Finished words get one of these slots, and are dealt a phrase by slot and length.
# Words this long or longer share a deck.
SLOTS, LONGEST = 48, 13
# The deck for a word right before each mark.
MARKS = {"?": "ask", "!": "shout"}
# Answers whose words the phrasebook page keeps to itself. The slurs come last: they are in rot13.
QUIET = ["manners", "care", "slurs"]
# Near a serious word the cat only purrs: this many characters before and after it.
NEARBY, PURR = 32, "prr"
# How many spellings "noo+" stands for.
STRETCH = 8
FOLD = {"ß": "s", "æ": "a", "œ": "o", "ø": "o", "đ": "d", "ł": "l", "ı": "i", "þ": "t", "ð": "d", "ŋ": "n", "ħ": "h", "ə": "e"}


def fold(char):
    """The a-z letter a Latin character counts as, or None."""
    if not unicodedata.name(char, "").startswith("LATIN "):
        return None
    base = unicodedata.normalize("NFD", char)[0].lower()
    base = FOLD.get(base, base)
    return base if base in ascii_lowercase else None


def bucket(state):
    for i in range(len(BUCKETS)):
        if state < sum(BUCKETS[: i + 1]):
            return i


def states(i):
    return range(sum(BUCKETS[:i]), sum(BUCKETS[: i + 1]))


def walk_paths():
    """The state each first letter starts in, and the state every later letter leads to."""
    rng = random.Random(SEED)
    paths = {}
    for s in range(STATES):
        after = states(min(bucket(s) + 1, len(BUCKETS) - 1))
        # Shuffled runs, so the letters after a state spread over all of its exits.
        exits = [t for _ in range(len(KEYS) // len(after) + 1) for t in rng.sample(after, len(after))]
        paths.update({(s, k): t for k, t in zip(KEYS, exits)})
    return {k: i % BUCKETS[0] for i, k in enumerate(KEYS)}, paths


def fitting(name, size):
    """The phrases of a deck for a word this long: about its length, and at most one more."""
    pounce = BOOK["pounce"]
    if name in MARKS.values():
        cards = pounce[name]
    else:
        cards = pounce["tiny"] if size < 3 else pounce["words"] + pounce["taunts"] + pounce["mash"]
    low = 1 if size < 3 else size - 3 if size == LONGEST else size - 2
    found = [p for p in cards if low <= len(p) <= size + 1]
    return found or sys.exit(f"[pounce] {name} has nothing for words of {size} letters.")


def deal(rng):
    """Give every final state a slot, and every slot a phrase per length. Some states stay plain sounds."""
    pairs = [(state, key) for state in range(STATES) for key in KEYS]
    slots = {pair: i % SLOTS for i, pair in enumerate(rng.sample(pairs, len(pairs)))}
    # Short words always pounce, and so does any word right before a mark.
    plain = {p for p in pairs if bucket(p[0]) > 1 and rng.randrange(100) < BOOK["mix"]["sound"]}
    decks = {}
    for name in ("any", *MARKS.values()):
        for size in range(1, LONGEST + 1):
            cards = fitting(name, size)
            # Go through the whole deck before repeating a phrase.
            decks[name, size] = [c for _ in range(SLOTS // len(cards) + 1) for c in rng.sample(cards, len(cards))][:SLOTS]
    return slots, plain, decks


def stretch(word):
    """Every spelling of a word, shortest first: "noo+" is noo, nooo, noooo..."""
    if "+" not in word:
        return [word]
    start, end = word.split("+")
    return [start + start[-1] * n + end for n in range(STRETCH)]


def answers():
    """Everything the cat knows, with its answer: a word is one tuple of keys, "shut_up" is two."""
    known = {}
    slurs = {text: codecs.decode(words, "rot13") for text, words in BOOK["slurs"].items()}
    for text, entries in [pair for deck in (BOOK["answers"], *(BOOK[d] for d in QUIET[:-1]), slurs) for pair in deck.items()]:
        for entry in entries.split():
            for spelling in stretch(entry):
                keys = tuple(tuple("apos" if c in "'’" else fold(c) for c in word) for word in spelling.split("_"))
                if any(not w or None in w or "apos" in (w[0], w[-1]) for w in keys) or len(keys) == len(keys[0]) == 1:
                    sys.exit(f"{spelling!r}: use letters only, and more than one.")
                if known.get(keys, text) != text or keys in known:
                    sys.exit(f"{spelling!r} has two answers: {known[keys]!r} and {text!r}.")
                known[keys] = text
    return known


class Sound:
    """One sound as a chain of positions: prefix, then a loop."""

    def __init__(self, index, pattern):
        self.index = index
        self.prefix, self.loop, self.end = re.fullmatch(r"(\w+)\((\w+)\)(\w)", pattern).groups()
        self.letters = self.prefix + self.loop

    def next(self, i):
        return i + 1 if i + 1 < len(self.letters) else len(self.prefix)

    def last(self, i):
        """The letter drawn here when the word stops."""
        return self.end if i >= len(self.prefix) else self.letters[i]


def features(cmap, order, slots, plain, decks, known, sounds, first, tokens):
    """The feature code. Lookups run in the order they are written."""
    latin = {g: (key, chr(u).isupper()) for u, g in cmap.items() if (key := fold(chr(u)))}
    cases = [(k, up) for k in KEYS for up in (False, True) if not (k == "apos" and up)]
    norm = {c: f"n.{c[0]}{'.up' * c[1]}" for c in cases}
    hashed = {(s, *c): f"h{s}.{c[0]}{'.up' * c[1]}" for s in range(STATES) for c in cases}
    live = {
        (s.index, i, up): f"live{s.index}.{i}{'.up' * up}"
        for s in sounds for i in range(len(s.letters)) for up in (False, True)
    }
    slotted = {(i, form): f"slot{i}.{form}" for i in range(SLOTS) for form in ("lower", "cap", "upper")}
    internal = [*norm.values(), *hashed.values(), *live.values(), *slotted.values(), "dead", "dead.cap", *tokens]
    cls = lambda items: "[" + " ".join(items) + "]"
    quotes = [cmap[ord(c)] for c in "'’"]
    outside = [g for g in order if g not in latin and g != ".notdef"]
    out = []
    add = out.append

    add(f"@latin = {cls(latin)};")
    add(f"@outside = {cls(outside)};")
    add(f"@norm = {cls(norm.values())};")
    add(f"@hashed = {cls(hashed.values())};")

    def lookup(name, *rules):
        add(f"lookup {name} {{")
        out.extend(f"  {r};" for r in rules)
        add(f"}} {name};")

    def swap(pairs):
        """One rule that maps each glyph to its partner."""
        pairs = list(pairs)
        return f"sub {cls(a for a, _ in pairs)} by {cls(b for _, b in pairs)}"

    # 1. Fold every Latin letter to 26, keeping its case. "don't" is one word.
    lookup("Apostrophe", f"sub @latin {cls(quotes)}' @latin by {norm['apos', False]}")
    lookup("Fold", swap((g, norm[c]) for g, c in latin.items()))

    # 2. Hash. Each letter becomes a state chosen by the state before it.
    # The backtrack sees glyphs this same pass has already replaced.
    for s in range(STATES):
        lookup(f"To{s}", swap((norm[c], hashed[(s, *c)]) for c in cases))
    for s in range(STATES):
        add(f"@h{s} = {cls(hashed[(s, *c)] for c in cases)};")
    for k in KEYS:
        add(f"@n_{k} = {cls(norm[c] for c in cases if c[0] == k)};")
    begin, paths = walk_paths()
    # By letter, not by state: the compiler merges neighbours that share a state, and merged
    # rules can't go into one compact table. Known words are sorted for the same reason.
    step = [f"sub @h{s} @n_{k}' lookup To{paths[s, k]}" for k in KEYS for s in range(STATES)]
    start = [f"sub @n_{k}' lookup To{s}" for k, s in begin.items()]
    lookup("Hash", *step, *start)

    # 3. Kitten mode forgets the hash here, so nothing can pounce.
    forget = swap((g, norm[k, up]) for (_, k, up), g in hashed.items())
    lookup("Kitten", forget)

    # 4. Pounce on finished words: something other than a letter must follow.
    name = {(text, form): token for token, (text, form) in tokens.items()}

    # A last capital means shouting, unless it is the only letter.
    form = lambda s, up: "lower" if not up else "cap" if bucket(s) == 0 else "upper"
    lookup("Slot", swap((g, slotted[slots[s, k], form(s, up)]) for (s, k, up), g in hashed.items()))

    def pounce(deck, hits, *after):
        """One rule per length, longest first. The letters before the last one do the counting."""
        found = []
        for size in range(LONGEST, 0, -1):
            title = f"{deck.title()}{size}"
            lookup(title, swap((g, name[decks[deck, size][i], f]) for (i, f), g in slotted.items()))
            found += [f"sub{' @hashed' * (size - 1)} {hits}' lookup Slot lookup {title} {ahead}" for ahead in after]
        return found

    # The first rule that fits wins: a word it knows, then a mark, then the hash.
    rules = []
    gaps = cls(cmap[u] for u in (0x20, 0xA0))
    lookup("Hush", f"sub {cls([*hashed.values(), *dict.fromkeys(cmap[u] for u in (0x20, 0xA0))])} by dead")
    lookups = {text: f"Answer{i}" for i, text in enumerate(dict.fromkeys(known.values()))}
    replies = {text: {} for text in lookups}
    def spell_out(keys):
        # Only a first letter has one of the first states, so this can't start mid-word.
        path = [begin[keys[0]]]
        for k in keys[1:]:
            path.append(paths[path[-1], k])
        return [[hashed[s, k, up] for up in (False, True) if (k, up) in norm] for s, k in zip(path, keys)]

    # Longest first, so "kill myself" is not taken for "kill". The first word turns into
    # the answer to all of them, and the others go quiet with the spaces between.
    for (head, *others), text in sorted(known.items(), key=lambda item: (-len(item[0]), item[0][0][-1])):
        spelled = spell_out(head)
        replies[text].update(zip(spelled[-1], (name[text, "lower"], name[text, "upper" if len(head) > 1 else "cap"])))
        quiet = "".join(f" {g}' lookup Hush" for word in others for g in (gaps, *map(cls, spell_out(word))))
        start = f"sub {' '.join(map(cls, spelled[:-1]))} {cls(spelled[-1])}'"
        rules.append(f"{start} lookup {lookups[text]}{quiet} @outside")
        if others and text in BOOK["care"]:
            # Many people never type the last full stop, so these count at the very end of
            # the text too. Only a longer word stops them: "want to diet" is about food.
            rules.append(f"ignore {start}{quiet.replace(' lookup Hush', '')} @hashed")
            rules.append(f"{start} lookup {lookups[text]}{quiet}")
    # On its own, this part compiles to one compact table of classes.
    rules.append("subtable")
    for text, pairs in replies.items():
        lookup(lookups[text], swap(pairs.items()))
    # The mark may sit behind a closing quote or bracket. "!?" is a question.
    closing = cls(cmap[ord(c)] for c in "'\"’”»)]")
    ask, shout = (cmap[ord(c)] for c in MARKS)
    after = {"?": [ask, f"{closing} {ask}", f"{shout} {ask}"], "!": [shout, f"{closing} {shout}"]}
    for mark, deck in MARKS.items():
        rules += pounce(deck, "@hashed", *after[mark])
    add(f"@pouncing = {cls(g for (s, k, _), g in hashed.items() if (s, k) not in plain)};")
    lookup("Pounce", *rules, *pounce("any", "@pouncing", "@outside"))

    # 5. Clear the rest of the word, right to left, then carry a capital across.
    rest = " ".join(hashed.values())
    gone = " ".join("dead.cap" if up else "dead" for (_, _, up) in hashed)
    lookup("Clear", f"rsub [{rest}]' [{' '.join(tokens)} dead dead.cap] by [{gone}]")
    lower = [t for t, (_, form) in tokens.items() if form == "lower"]
    caps = [name[tokens[t][0], "cap"] for t in lower]
    lookup("Capital", "sub dead.cap dead' by dead.cap", f"sub dead.cap {cls(lower)}' by {cls(caps)}")

    # Then no jokes near a serious word. Quiet letters keep their place, so this counts what was typed.
    serious = cls(t for t, (text, _) in tokens.items() if text in BOOK["care"])
    jokes = {t: name[PURR, form] for t, (text, form) in tokens.items() if text not in BOOK["care"] and text not in BOOK["pounce"]["tiny"]}
    lookup("Purr", swap(jokes.items()))
    add(f"@any = {cls([*order, *internal])};")
    gaps = [" @any" * n for n in range(NEARBY)]
    lookup("Gentle", *(f"sub {serious}{gap} {cls(jokes)}' lookup Purr" for gap in gaps), *(f"sub {cls(jokes)}' lookup Purr{gap} {serious}" for gap in gaps))

    # 6. Whatever is left meows, one letter for each letter typed.
    lookup("Forget", forget)
    walk, entry = [], []
    for s in sounds:
        keys = [k for k in KEYS if first.get(k, sounds[0]) is s]
        entry += [f"sub @n_{k}' lookup Live{s.index}_0" for k in keys]
        for i in range(len(s.letters)):
            lookup(f"Live{s.index}_{i}", swap((g, live[s.index, i, up]) for (_, up), g in norm.items()))
            here = cls(live[s.index, i, up] for up in (False, True))
            walk.append(f"sub {here} @norm' lookup Live{s.index}_{s.next(i)}")
    lookup("Meow", *walk, *entry)

    letter = lambda char, up: cmap[ord(char.upper() if up else char)]
    every = " ".join(live.values())
    ends = " ".join(letter(sounds[s].last(i), up) for s, i, up in live)
    lookup("Tail", f"ignore sub [{every}]' [{every}]", f"sub [{every}]' by [{ends}]")
    lookup("Draw", swap((g, letter(sounds[s].letters[i], up)) for (s, i, up), g in live.items()))

    # 7. Spell the phrases, and let an ellipsis be paw prints.
    spell = lambda text: " ".join(cmap[ord(c)] for c in text)
    lookup("Spell", *(f"sub {t} by {spell(cased(*v))}" for t, v in tokens.items()))
    dot = cmap[ord(".")]
    lookup("Paws", f"sub {dot} {dot} {dot} by paws")
    lookup("Walk", f"sub paws by paw paw paw", f"sub {cmap[0x2026]} by paw paw paw")

    main = "Apostrophe Fold Hash Pounce Clear Capital Gentle Forget Meow Tail Draw Spell Paws Walk".split()
    add("feature calt {" + " ".join(f"lookup {n};" for n in main) + "} calt;")
    add(f"feature {KITTEN} {{ lookup Kitten; }} {KITTEN};")
    return "\n".join(out), internal


def cased(text, form):
    if form == "upper":
        return text.upper()
    return text[0].upper() + text[1:] if form == "cap" else text


def paw():
    """A paw print, in font units, sitting on the baseline."""
    pen = TTGlyphPen(None)
    for cx, cy, rx, ry in [(330, 170, 170, 140), (115, 370, 72, 95), (250, 510, 75, 100), (412, 510, 75, 100), (545, 370, 72, 95)]:
        # Eight off-curve points: TrueType rounds the corners between them.
        a, b = rx * 0.4142, ry * 0.4142
        pen.qCurveTo(
            (cx + rx, cy - b), (cx + a, cy - ry), (cx - a, cy - ry), (cx - rx, cy - b),
            (cx - rx, cy + b), (cx - a, cy + ry), (cx + a, cy + ry), (cx + rx, cy + b), None,
        )
        pen.closePath()
    return pen.glyph(), 660


def add_glyphs(font, names):
    symbols = {n: draw(n) for n in SYMBOLS} | {"paw": paw()}
    working = {n: (Glyph(), 0) for n in [*names, "paws"]}
    # The paw stays last, right after the working glyphs: the tests count on it.
    new = {n: symbols[n] for n in SYMBOLS} | working | {"paw": symbols["paw"]}
    known = len(font.getGlyphOrder())
    for name, (shape, advance) in new.items():
        font["glyf"][name] = shape
        font["hmtx"][name] = (advance, 0)
        if "gvar" in font:
            font["gvar"].variations[name] = []
    font.setGlyphOrder(font.getGlyphOrder())  # Drops the stale name-to-id map.
    for name, (glyph, width) in symbols.items():
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][name] = (width, glyph.xMin)
    # Emoji need the longer kind of character map, which Geist doesn't have.
    cmap = font.getBestCmap() | CHARS
    for table in font["cmap"].tables:
        table.cmap.update({u: g for u, g in CHARS.items() if u <= 0xFFFF})
    for platform, encoding in ((0, 4), (3, 10)):
        table = CmapSubtable.newSubtable(12)
        table.platformID, table.platEncID, table.language, table.cmap = platform, encoding, 0, dict(cmap)
        font["cmap"].tables.append(table)
    # The new glyphs keep one width at every weight: give them a row with no deltas.
    if "HVAR" not in font:
        return
    hvar = font["HVAR"].table
    order = font.getGlyphOrder()
    if hvar.AdvWidthMap is None:
        hvar.AdvWidthMap = ot.VarIdxMap()
        hvar.AdvWidthMap.mapping = {g: i for i, g in enumerate(order[:known])}
    for metrics in (hvar.AdvWidthMap, hvar.LsbMap, hvar.RsbMap):
        if metrics:
            metrics.mapping.update(dict.fromkeys(new, ot.NO_VARIATION_INDEX))


def shift(node, offset):
    """Renumber every nested lookup reference."""
    if isinstance(node, (ot.SubstLookupRecord,)):
        node.LookupListIndex += offset
    for child in node.iterSubTables():
        shift(child.value, offset)


def splice(font, code):
    """Compile the code and run it before all of Geist's own substitutions."""
    temp = TTFont()
    temp.setGlyphOrder(font.getGlyphOrder())
    addOpenTypeFeaturesFromString(temp, code)
    ours, base = temp["GSUB"].table, font["GSUB"].table
    count = len(ours.LookupList.Lookup)
    shift(base.LookupList, count)
    base.LookupList.Lookup[:0] = ours.LookupList.Lookup
    base.LookupList.LookupCount = len(base.LookupList.Lookup)
    records = base.FeatureList.FeatureRecord
    for r in records:
        r.Feature.LookupListIndex = [i + count for i in r.Feature.LookupListIndex]
    # Append, so existing feature indices hold; compile order is by tag, below.
    for ours_record in ours.FeatureList.FeatureRecord:
        added = ours_record.Feature.LookupListIndex
        same = [r for r in records if r.FeatureTag == ours_record.FeatureTag]
        for r in same:
            r.Feature.LookupListIndex = sorted({*added, *r.Feature.LookupListIndex})
            r.Feature.LookupCount = len(r.Feature.LookupListIndex)
        records.append(ours_record)
        for script in base.ScriptList.ScriptRecord:
            langs = [script.Script.DefaultLangSys, *(l.LangSys for l in script.Script.LangSysRecord)]
            for lang in filter(None, langs):
                if not any(records[i] in same for i in lang.FeatureIndex):
                    lang.FeatureIndex.append(len(records) - 1)
    ranked = sorted(range(len(records)), key=lambda i: records[i].FeatureTag)
    place = {old: new for new, old in enumerate(ranked)}
    base.FeatureList.FeatureRecord = [records[i] for i in ranked]
    base.FeatureList.FeatureCount = len(records)
    for script in base.ScriptList.ScriptRecord:
        for lang in filter(None, [script.Script.DefaultLangSys, *(l.LangSys for l in script.Script.LangSysRecord)]):
            lang.FeatureIndex = sorted(place[i] for i in lang.FeatureIndex)
            lang.FeatureCount = len(lang.FeatureIndex)
            if lang.ReqFeatureIndex != 0xFFFF:
                lang.ReqFeatureIndex = place[lang.ReqFeatureIndex]


def rename(font, style=None):
    names = font["name"]
    for i in (7, 16, 17, 21, 22, 25):
        names.removeNames(nameID=i)
    ps = "GeistMeow-Regular" if style else "GeistMeow"
    for i, text in {
        1: "Geist Meow", 2: "Regular", 3: f"{VERSION};{ps}", 4: "Geist Meow" + (f" {style}" if style else ""),
        5: f"Version {VERSION}", 6: ps, **({} if style else {25: "GeistMeow"}),
    }.items():
        names.removeNames(nameID=i)
        names.setName(text, i, 3, 1, 0x409)
    font["head"].fontRevision = float(VERSION)
    font["post"].formatType = 3.0


def make(name, style=None):
    """Build one font. Style names a fixed weight; without it the font stays variable."""
    font = TTFont(SOURCE, recalcTimestamp=False)
    if style:
        font = instantiateVariableFont(font, {"wght": 400})
    # Tables must be read before the glyph count changes.
    font.ensureDecompiled()
    (slots, plain, decks), known = deal(random.Random(DEAL)), answers()
    sounds = [Sound(i, p) for i, p in enumerate(BOOK["sounds"])]
    first = {k: s for s, keys in zip(sounds, BOOK["sounds"].values()) for k in keys}
    phrases = sorted({PURR} | {t for deck in (*decks.values(), known.values()) for t in deck})
    tokens = {f"say{i}.{form}": (t, form) for i, t in enumerate(phrases) for form in ("lower", "cap", "upper")}
    code, internal = features(font.getBestCmap() | CHARS, [*font.getGlyphOrder(), *SYMBOLS, "paw"], slots, plain, decks, known, sounds, first, tokens)
    add_glyphs(font, internal)
    splice(font, code)
    rename(font, style)
    ttf = OUT / f"{name}.ttf"
    font.save(ttf)
    # Lazy, so the web font reuses the compiled tables instead of compiling again.
    with TTFont(ttf, lazy=True, recalcTimestamp=False) as web:
        web.flavor = "woff2"
        web.save(ttf.with_suffix(".woff2"))
    print(f"{name}: {len(phrases)} phrases, {len(known)} known words and phrases, {len(sounds)} sounds, {STATES} states, {len(internal)} working glyphs")


FONTS = {"GeistMeow-Variable": None, "GeistMeow-Regular": "Regular"}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    # One process per font: they share nothing and each takes several seconds.
    jobs = [subprocess.Popen([sys.executable, __file__, name]) for name in FONTS]
    if any([job.wait() for job in jobs]):
        sys.exit("A font failed to build.")
    shutil.copy(ROOT / "source" / "OFL.txt", OUT / "OFL.txt")
    with ZipFile(OUT / "GeistMeow.zip", "w", ZIP_DEFLATED) as archive:
        for path in [OUT / f"{name}{ext}" for name in FONTS for ext in (".ttf", ".woff2")]:
            archive.write(path, path.name)
            print(f"{path.stat().st_size / 1024:7.0f} KB  {path.name}")
        archive.write(ROOT / "source" / "OFL.txt", "OFL.txt")
    subprocess.run([sys.executable, ROOT / "triggers.py"], check=True)


if __name__ == "__main__":
    make(sys.argv[1], FONTS[sys.argv[1]]) if sys.argv[1:] else build()
