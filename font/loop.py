"""Draw docs/loop.svg, the README picture: .venv/bin/python loop.py

GitHub shows it as an image, so it has no script, no font and no outside files.
The words are shaped by the built font and drawn as outlines.
"""

import json
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

from say import FONTS

ROOT = Path(__file__).parent.parent
SHEET = json.loads((ROOT / "site/src/assets/oneko-ginger.json").read_text())
OUT = ROOT / "docs" / "loop.svg"

TEXT = "hello chair "
WIDTH, HEIGHT = 672, 372
# One tick is 100 ms, the speed oneko runs at.
FIRST, KEY, PAUSE, TICKS = 8, 3, 6, 92
EDGE = 36

data = BytesIO()
instantiateVariableFont(TTFont(FONTS / "GeistMeow-Variable.ttf"), {"wght": 500}).save(data)
font = TTFont(BytesIO(data.getvalue()))
face = hb.Font(hb.Face(data.getvalue()))
outlines, names = font.getGlyphSet(), font.getGlyphOrder()
used, styles = {}, []


def text(string, x, y, size, cat=False, anchor=0):
    """Outlines of the drawn text, and where it ends."""
    buf = hb.Buffer()
    buf.add_str(string)
    buf.guess_segment_properties()
    hb.shape(face, buf, {"calt": cat, "liga": False})
    scale = size / font["head"].unitsPerEm
    glyphs, pen = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        path = SVGPathPen(outlines, ntos=lambda v: f"{v:g}")
        outlines[names[info.codepoint]].draw(path)
        if path.getCommands():
            key = used.setdefault(path.getCommands(), f"g{len(used)}")
            glyphs.append(f'<use href="#{key}" x="{pen + pos.x_offset}"/>')
        pen += pos.x_advance
    left = x - pen * scale * anchor
    return f'<g transform="translate({left:.1f} {y}) scale({scale:g} -{scale:g})">{"".join(glyphs)}</g>', left + pen * scale


def steps(name, frames):
    """Keyframes that jump: (tick, css) pairs, each held until the next."""
    body = "".join(f"{tick / TICKS * 100:.2f}%{{{css}}}" for tick, css in frames)
    styles.append(f"@keyframes {name}{{{body}}}.{name}{{animation:{name} {TICKS / 10}s step-end infinite}}")
    return name


# When each key goes down.
presses, tick = [], FIRST
for char in TEXT:
    presses.append(tick)
    tick += KEY + (PAUSE if char == " " else 0)
end = TICKS - 6

# The words: what is typed, and what the cat makes of it.
words = [text("you type", EDGE, 42, 14)[0], text("the cat edits", EDGE, 88, 14)[0]]
words = [f'<g class="quiet">{"".join(words)}</g>']
for i, start in enumerate(presses):
    stop = presses[i + 1] if i + 1 < len(presses) else end
    typed, plain_end = text(TEXT[: i + 1], EDGE + 104, 42, 18)
    drawn, cat_end = text(TEXT[: i + 1], EDGE + 102, 90, 38, cat=True)
    name = steps(f"w{i}", [(0, "opacity:0"), (start, "opacity:1"), (stop, "opacity:0"), (TICKS, "opacity:0")])
    last = i + 1 == len(presses)
    words.append(
        f'<g class="{name}"{"" if last else " opacity=\"0\""}><g class="quiet">{typed}</g>{drawn}'
        f'<rect class="fur" x="{cat_end + 3:.1f}" y="58" width="3" height="40" rx="1.5"/></g>'
    )

# The site's keyboard, at half its size.
rows = [
    ["tab", *"qwertyuiop", "del"],
    [("caps", 1.5), *"asdfghjkl", ("return", 1.5)],
    [("shift", 2), *"zxcvbnm", ".", ("shift", 2)],
    [("ctrl", 1.5), ("alt", 1.5), (" ", 6), ("alt", 1.5), ("ctrl", 1.5)],
]
keys, middle = [], {}
for r, row in enumerate(rows):
    x = 24
    for key in row:
        label, units = key if isinstance(key, tuple) else (key, 1)
        w, y = units * 96 - 8, r * 92
        middle[label] = x + units * 48
        downs = [t for t, char in zip(presses, TEXT) if char == label]
        cap = f'<rect class="top" x="{x + 4}" y="{y}" width="{w}" height="84" rx="11"/>'
        cap += "" if label == " " else f'<g class="quiet">{text(label, x + 18, y + 32, 23 if len(label) == 1 else 17)[0]}</g>'
        if downs:
            up, down = "transform:none;--key:var(--cap);--quiet:var(--soft)", "transform:translateY(5px);--key:var(--ink);--quiet:var(--bg)"
            frames = [(0, up), *(f for t in downs for f in ((t, down), (t + 1.6, up))), (TICKS, up)]
            cap = f'<g class="{steps(f"k{len(keys)}", frames)}">{cap}</g>'
        keys.append(f'<rect class="edge" x="{x + 4}" y="{y + 5}" width="{w}" height="84" rx="11"/>{cap}')
        x += units * 96

# The cat sits in its corner, runs over for the second word, and goes home.
SIT, WEST, EAST = (96, 96), [(128, 64), (128, 96)], [(96, 0), (96, 32)]
home, spot, stride = 944, middle["c"] - 111, 44
x, cat = home, [(0, home, SIT)]
for start, goal, run in ((presses[6] - 2, spot, WEST), (presses[-1] + 22, home, EAST)):
    t = start
    while x != goal:
        x = max(goal, x - stride) if goal < x else min(goal, x + stride)
        cat.append((t, x, run[t % 2]))
        t += 1
    cat.append((t, x, SIT))
assert t < TICKS, "The cat is not home in time."
move = steps("cat", [*((t, f"transform:translateX({x - home}px)") for t, x, _ in cat), (TICKS, "transform:none")])
pose = steps("pose", [*((t, f"transform:translate({-a}px,{-b}px)") for t, _, (a, b) in cat), (TICKS, "transform:translate(-96px,-96px)")])

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="Someone types hello chair. Geist Meow draws mrrow, your chair is mine, while an orange pixel cat runs across the keyboard.">
<style>
svg{{--bg:#fff;--ink:#0a0a0a;--soft:#5c5c5c;--quiet:var(--soft);--cap:#fff;--key:var(--cap);--edge:#d2d2d2;--board:#ececec;--line:#e6e6e6}}
@media (prefers-color-scheme:dark){{svg{{--bg:#0a0a0a;--ink:#ededed;--soft:#a0a0a0;--cap:#1b1b1b;--edge:#000;--board:#141414;--line:#262626}}}}
.card{{fill:var(--bg);stroke:var(--line)}}.words{{fill:var(--ink)}}.quiet{{fill:var(--quiet)}}.fur{{fill:#f08a24}}
.case{{fill:var(--board)}}.edge{{fill:var(--edge)}}.top{{fill:var(--key);stroke:var(--edge);stroke-width:1.5}}
image{{image-rendering:pixelated;transform:translate(-96px,-96px)}}
{"".join(styles)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>{"".join(f'<path id="{key}" d="{path}"/>' for path, key in used.items())}</defs>
<rect class="card" x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="16"/>
<g class="words">{"".join(words)}</g>
<g transform="translate({EDGE} 140) scale(.5)">
<rect class="case" x="8" y="-18" width="1184" height="398" rx="26"/>
{"".join(keys)}
<g class="{move}"><svg x="{home}" y="135" width="222" height="222" viewBox=".1 .1 31.8 31.8"><image class="{pose}" width="256" height="128" href="{SHEET}"/></svg></g>
</g>
</svg>
"""
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(svg)
print(f"{OUT.relative_to(ROOT)}: {len(svg) / 1024:.0f} KB, {TICKS / 10:g} s")
