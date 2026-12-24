"""Find words that set off each phrase, for the site's phrasebook page.

Every word in words.txt is drawn with the built font, so the page can only show
what really happens. build.py runs this after the fonts.
"""

import json
from collections import defaultdict
from pathlib import Path

from build import BOOK
from say import say

ROOT = Path(__file__).parent
OUT = ROOT.parent / "site" / "src" / "assets" / "triggers.json"
SHOWN = 6


def triggers():
    """The phrases of every deck, each with a few words that become it."""
    words = [w for line in (ROOT / "words.txt").read_text().splitlines() if not line.startswith("#") for w in line.split()]
    found = defaultdict(list)
    for word in words:
        # One or two letters always draw from the tiny deck, and only they do.
        found[say(word + " ")[:-1], len(word) < 3].append(word)
    return {
        deck: [{"text": p, "words": found[p, deck == "tiny"][:SHOWN]} for p in phrases]
        for deck, phrases in BOOK["pounce"].items()
    }


if __name__ == "__main__":
    book = triggers()
    OUT.write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n")
    missing = [p["text"] for deck in book.values() for p in deck if not p["words"]]
    print(f"{OUT.name}: {sum(map(len, book.values()))} phrases" + (f", no words for {missing}: add some to words.txt" if missing else ""))
