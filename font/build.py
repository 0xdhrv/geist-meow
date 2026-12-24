"""Build Geist Meow: Geist, with a cat on the keyboard.

All of it is OpenType substitution. There is no script and no randomness, so
"random" is a hash: a state machine walks each word letter by letter, and the
state it ends in picks what the cat says. The text underneath never changes.

    letters   h     e     l     l     o     (space)
    hash      h.12  h.40  h.7   h.51  h.33
    meowing   m     r     r     o     w              no pounce: draw the sound
    pounce    dead  dead  dead  dead  token          state 33 + "o" is a phrase
    drawn     feed me, human
"""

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
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).parent
SOURCE = ROOT / "source" / "Geist-Variable.ttf"
OUT = ROOT.parent / "site" / "public" / "fonts"
BOOK = tomllib.loads((ROOT / "phrasebook.toml").read_text())
VERSION = "1.000"
KITTEN = "ss20"

# Reseed to deal every phrase to different words.
SEED = 9
# Hash states by word length: 1 letter, 2 letters, 3 letters, 4 or more.
BUCKETS = [8, 8, 16, 32]
STATES = sum(BUCKETS)
KEYS = [*ascii_lowercase, "apos"]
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


def deal(rng):
    """Choose the phrase, or None for the plain sound, of every final state."""
    pounce, mix = BOOK["pounce"], BOOK["mix"]
    short = [p for p in pounce["words"] + pounce["taunts"] if len(p) <= 6]
    decks = {}

    def draw(name, cards):
        # Deal through the whole deck before repeating a phrase.
        if not decks.get(name):
            decks[name] = rng.sample(cards, len(cards))
        return decks[name].pop()

    table = {}
    for state in range(STATES):
        for key in KEYS:
            size = bucket(state)
            if size < 2:
                table[state, key] = draw("tiny", pounce["tiny"])
                continue
            kind = rng.choices(list(mix), mix.values())[0]
            if kind == "sound":
                table[state, key] = None
            elif size == 2:
                table[state, key] = draw("short", short)
            else:
                table[state, key] = draw(kind, pounce[kind])
    return table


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


def features(cmap, order, table, sounds, first, tokens):
    """The feature code. Lookups run in the order they are written."""
    latin = {g: (key, chr(u).isupper()) for u, g in cmap.items() if (key := fold(chr(u)))}
    cases = [(k, up) for k in KEYS for up in (False, True) if not (k == "apos" and up)]
    norm = {c: f"n.{c[0]}{'.up' * c[1]}" for c in cases}
    hashed = {(s, *c): f"h{s}.{c[0]}{'.up' * c[1]}" for s in range(STATES) for c in cases}
    live = {
        (s.index, i, up): f"live{s.index}.{i}{'.up' * up}"
        for s in sounds for i in range(len(s.letters)) for up in (False, True)
    }
    internal = [*norm.values(), *hashed.values(), *live.values(), "dead", "dead.cap", *tokens]
    cls = lambda items: "[" + " ".join(items) + "]"
    quotes = [cmap[ord(c)] for c in "'’"]
    outside = [g for g in order if g not in latin and g != ".notdef"]
    out = []
    add = out.append

    add(f"@latin = {cls(latin)};")
    add(f"@outside = {cls(outside)};")
    add(f"@norm = {cls(norm.values())};")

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
    rng = random.Random(SEED)
    step = []
    for s in range(STATES):
        after = states(min(bucket(s) + 1, len(BUCKETS) - 1))
        # Shuffled runs, so the letters after a state spread over all of its exits.
        exits = [t for _ in range(len(KEYS) // len(after) + 1) for t in rng.sample(after, len(after))]
        step += [f"sub @h{s} @n_{k}' lookup To{t}" for k, t in zip(KEYS, exits)]
    start = [f"sub @n_{k}' lookup To{i % BUCKETS[0]}" for i, k in enumerate(KEYS)]
    lookup("Hash", *step, *start)

    # 3. Kitten mode forgets the hash here, so nothing can pounce.
    forget = swap((g, norm[k, up]) for (_, k, up), g in hashed.items())
    lookup("Kitten", forget)

    # 4. Pounce on finished words: something other than a letter must follow.
    name = {(text, form): token for token, (text, form) in tokens.items()}
    hits = {}
    for (s, k, up), g in hashed.items():
        if text := table[s, k]:
            # A last capital means shouting, unless it is the only letter.
            form = "lower" if not up else "cap" if bucket(s) == 0 else "upper"
            hits[g] = name[text, form]
    lookup("Phrase", swap(hits.items()))
    lookup("Pounce", f"sub {cls(hits)}' lookup Phrase @outside")

    # 5. Clear the rest of the word, right to left, then carry a capital across.
    rest = " ".join(hashed.values())
    gone = " ".join("dead.cap" if up else "dead" for (_, _, up) in hashed)
    lookup("Clear", f"rsub [{rest}]' [{' '.join(tokens)} dead dead.cap] by [{gone}]")
    lower = [t for t, (_, form) in tokens.items() if form == "lower"]
    caps = [name[tokens[t][0], "cap"] for t in lower]
    lookup("Capital", "sub dead.cap dead' by dead.cap", f"sub dead.cap {cls(lower)}' by {cls(caps)}")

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

    main = "Apostrophe Fold Hash Pounce Clear Capital Forget Meow Tail Draw Spell Paws Walk".split()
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
    glyph, width = paw()
    new = {**{n: (Glyph(), 0) for n in names}, "paws": (Glyph(), 0), "paw": (glyph, width)}
    known = len(font.getGlyphOrder())
    for name, (shape, advance) in new.items():
        font["glyf"][name] = shape
        font["hmtx"][name] = (advance, 0)
        if "gvar" in font:
            font["gvar"].variations[name] = []
    font.setGlyphOrder(font.getGlyphOrder())  # Drops the stale name-to-id map.
    glyph.recalcBounds(font["glyf"])
    font["hmtx"]["paw"] = (width, glyph.xMin)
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
    table = deal(random.Random(SEED))
    sounds = [Sound(i, p) for i, p in enumerate(BOOK["sounds"])]
    first = {k: s for s, keys in zip(sounds, BOOK["sounds"].values()) for k in keys}
    phrases = sorted({t for t in table.values() if t})
    tokens = {f"say{i}.{form}": (t, form) for i, t in enumerate(phrases) for form in ("lower", "cap", "upper")}
    code, internal = features(font.getBestCmap(), font.getGlyphOrder().copy(), table, sounds, first, tokens)
    add_glyphs(font, internal)
    splice(font, code)
    rename(font, style)
    ttf = OUT / f"{name}.ttf"
    font.save(ttf)
    # Lazy, so the web font reuses the compiled tables instead of compiling again.
    with TTFont(ttf, lazy=True, recalcTimestamp=False) as web:
        web.flavor = "woff2"
        web.save(ttf.with_suffix(".woff2"))
    print(f"{name}: {len(phrases)} phrases, {len(sounds)} sounds, {STATES} states, {len(internal)} working glyphs")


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
