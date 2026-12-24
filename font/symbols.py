"""The cat's things, drawn for the font. Geist has none of them.

Each is an SVG path in font units, with y going up and the baseline at 0. Fills
are solid and cuts are holes in them. Cuts must not overlap each other.
"""

from fontTools.pens.areaPen import AreaPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path


def oval(cx, cy, rx, ry=None):
    ry = ry or rx
    return f"M{cx - rx} {cy}A{rx} {ry} 0 0 1 {cx + rx} {cy}A{rx} {ry} 0 0 1 {cx - rx} {cy}Z"


# Name: the characters it draws, its width, fills, cuts.
SYMBOLS = {
    "fish": ("🐟", 860, [
        "M50 320C170 540 390 580 580 390L745 545C785 580 815 555 800 510Q750 320 800 130C815 85 785 60 745 95L580 250C390 60 170 100 50 320Z",
    ], [oval(225, 365, 36), "M355 455Q425 320 355 185L395 175Q475 320 395 465Z"]),
    "yarn": ("🧶", 800, [
        oval(350, 340, 300),
        "M330 40Q480 90 560 50T750 60Q775 75 765 45Q755 15 720 5Q640 -20 550 5T350 40Z",
    ], [
        "M100 400Q260 580 470 575L510 540Q280 540 105 345Z",
        "M95 275Q270 480 570 470L590 425Q290 430 115 220Z",
        "M150 165Q330 360 610 345L608 300Q350 310 185 130Z",
    ]),
    "ball": ("🎾", 720, [
        "M190 577A300 300 0 0 0 530 577Q390 330 530 83A300 300 0 0 0 190 83Q330 330 190 577Z",
        "M150 545Q265 330 150 115A300 300 0 0 0 150 545Z",
        "M570 545A300 300 0 0 0 570 115Q455 330 570 545Z",
    ], []),
    "mouse": ("🐁 🐭", 900, [
        "M40 60C30 150 160 350 390 350C560 350 660 230 660 80Q660 0 580 0L110 0Q45 0 40 60Z",
        oval(300, 405, 105),
        "M560 50L720 50C880 50 890 250 780 300Q745 315 765 345Q780 365 810 350C960 270 930 0 720 0L560 0Z",
    ], [oval(300, 412, 52), oval(165, 150, 28)]),
    "bird": ("🐦", 800, [
        "M150 430C160 610 400 640 440 440C520 400 620 380 755 400C780 405 785 380 765 365C690 310 680 90 400 80C220 75 140 220 150 430Z",
        "M200 520L40 455Q20 440 45 430L165 400Z",
        "M330 100L330 0L375 0L375 100Z", "M440 100L440 0L485 0L485 100Z",
    ], [oval(270, 480, 30), "M330 330Q480 330 590 300Q520 170 400 175Q320 200 330 330Z"]),
    "cat": ("🐱 🐈", 740, [
        "M60 330L60 620C60 670 95 680 125 650L225 550Q370 590 515 550L615 650C645 680 680 670 680 620L680 330C680 130 550 30 370 30C190 30 60 130 60 330Z",
    ], [oval(240, 340, 38, 52), oval(500, 340, 38, 52), "M320 235Q370 255 420 235Q405 180 370 170Q335 180 320 235Z"]),
    "box": ("📦", 800, [
        "M130 0L670 0Q700 0 700 30L700 400L100 400L100 30Q100 0 130 0Z",
        "M100 430L385 430L300 590Q290 610 265 605L40 550Q10 540 25 515Z",
        "M700 430L415 430L500 590Q510 610 535 605L760 550Q790 540 775 515Z",
    ], ["M300 90L500 90L500 135L300 135Z"]),
    "bowl": ("🥣", 800, [
        "M70 320L730 320Q765 320 755 285L690 40Q680 0 640 0L160 0Q120 0 110 40L45 285Q35 320 70 320Z",
        "M130 355Q150 450 240 440Q290 550 400 540Q510 550 560 440Q650 450 670 355Z",
    ], [oval(375, 145, 95, 60), "M480 145L560 205L560 85Z"]),
    "heart": ("❤ ♥", 720, [
        "M360 30Q330 30 300 60L110 250C-20 380 50 610 220 610Q310 610 360 530Q410 610 500 610C670 610 740 380 610 250L420 60Q390 30 360 30Z",
    ], []),
}
# The paw is built in build.py, but it can be typed like the rest.
CHARS = {ord(c): name for name, (chars, *_) in SYMBOLS.items() for c in chars.split()} | {ord("🐾"): "paw"}


def draw(name):
    """The glyph and its width."""
    _, width, fills, cuts = SYMBOLS[name]
    out = TTGlyphPen(None)
    for path, solid in [*((p, True) for p in fills), *((p, False) for p in cuts)]:
        shape, area = RecordingPen(), AreaPen()
        parse_path(path, shape)
        shape.replay(area)
        # TrueType fills clockwise contours, which have a negative area.
        shape.replay(Cu2QuPen(out, 1, reverse_direction=(area.value < 0) != solid))
    return out.glyph(), width
