"""Find words that set off each phrase, for the site's phrasebook page.

Every word in words.txt is drawn with the built font, so the page can only show
what really happens. build.py runs this after the fonts.
"""

import json
from collections import defaultdict
from pathlib import Path

from build import BOOK, MARKS, QUIET, stretch
from say import say

ROOT = Path(__file__).parent
OUT = ROOT.parent / "site" / "src" / "assets" / "triggers.json"
SHOWN = 6


def triggers():
    """The phrases of every deck, each with a few words that become it. Answers list the words they are for."""
    words = [w for line in (ROOT / "words.txt").read_text().splitlines() if not line.startswith("#") for w in line.split()]
    found = defaultdict(list)
    for word in words:
        # One or two letters always draw from the tiny deck, and only they do.
        found[say(word + " ")[:-1], "tiny" if len(word) < 3 else "dealt"].append(word)
        for mark, deck in MARKS.items():
            found[say(word + mark)[:-1], deck].append(word + mark)
    dealt = {
        deck: [{"text": p, "words": found[p, deck if deck in ("tiny", *MARKS.values()) else "dealt"][:SHOWN]} for p in phrases]
        for deck, phrases in BOOK["pounce"].items()
    }
    known = [{"text": p, "words": [stretch(w)[0].replace("_", " ") for w in words.split()]} for p, words in BOOK["answers"].items()]
    # The page shows what the cat says to rude and serious words, but never the words.
    quiet = {deck: [{"text": p, "words": []} for p in BOOK[deck]] for deck in QUIET}
    return {"answers": known, **quiet, **dealt}


if __name__ == "__main__":
    book = triggers()
    OUT.write_text(json.dumps(book, ensure_ascii=False, indent=1) + "\n")
    missing = [p["text"] for name, deck in book.items() if name not in QUIET for p in deck if not p["words"]]
    print(f"{OUT.name}: {sum(map(len, book.values()))} phrases" + (f", no words for {missing}: add some to words.txt" if missing else ""))
