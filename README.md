<div align="center">
  <br />
    <img src="./docs/loop.svg" alt="Someone types “hello chair”. Geist Meow draws “mrrow your chair is mine” while an orange pixel cat runs across the keyboard" width="672" />
  <h1>Geist Meow</h1>
  <p>Geist, with a cat on the keyboard. You type. The cat edits.</p>
  <p>
    <a href="https://geist-meow.dhrv.pw">Try it</a>
    ·
    <a href="https://geist-meow.dhrv.pw/translate/">Translate</a>
    ·
    <a href="https://geist-meow.dhrv.pw/how-it-works/">How it works</a>
    ·
    <a href="https://geist-meow.dhrv.pw/phrasebook/">Phrasebook</a>
    ·
    <a href="https://github.com/0xdhrv/geist-meow/releases/latest/download/GeistMeow.zip">Download</a>
  </p>
  <p>
    <a href="https://github.com/0xdhrv/geist-meow/releases"><img src="https://shieldcn.dev/github/release/0xdhrv/geist-meow.svg?variant=secondary" alt="Latest release" /></a>
    <a href="https://github.com/0xdhrv/geist-meow/stargazers"><img src="https://shieldcn.dev/github/stars/0xdhrv/geist-meow.svg?variant=secondary" alt="GitHub stars" /></a>
    <a href="https://github.com/0xdhrv/geist-meow/blob/main/font/source/OFL.txt"><img src="https://shieldcn.dev/badge/license-OFL--1.1.svg?variant=secondary" alt="License: OFL-1.1" /></a>
    <a href="https://github.com/0xdhrv/geist-meow/commits"><img src="https://shieldcn.dev/github/commits/0xdhrv/geist-meow.svg?variant=secondary" alt="Last commit" /></a>
    <a href="https://buymeacoffee.com/0xdhrv"><img alt="Buy Me a Coffee" src="https://shieldcn.dev/badge/buymecoffee-FFDD04.svg?size=default&amp;theme=neutral&amp;logo=buymeacoffee" /></a>
  </p>
  <br />
</div>

Geist Meow is a real, installable font. Everything you write in it is drawn as meows, taunts and cat
philosophy, and the text underneath never changes: copy it, and you get back what you typed.

- **Sixteen sounds:** the first letter of a word picks one, and longer words get longer meows.
- **It pounces:** about half of finished words turn into something else, about as long as the word:
  `honey` becomes "I bite". Nothing is random: the same text always gets the same answer.
- **It knows over 1,500 words and phrases:** `chair` becomes "your chair is mine", `noooo` becomes "no is a
  suggestion", and `good night` becomes "sleep. I'll guard".
- **It has manners:** swearing, insults and slurs get a cat's answer instead. Near words about grief,
  illness, abuse or self-harm, it stops joking and only purrs. It goes by a word list, so it can miss
  things: it is not a moderation tool.
- **It listens:** a word right before `?` or `!` gets a reply to being asked or shouted at.
- **No script:** all of it is OpenType substitution, so it works wherever contextual alternates do.
- **Knows its limits:** numbers, symbols and other alphabets are left alone. Three dots become paw
  prints.
- **It brings its things:** a paw, fish, yarn, ball, mouse, bird, cat, box, bowl and heart are drawn into
  the font. Type the emoji, or let the cat use them. Browsers may show their own unless you set
  `font-variant-emoji: text`.
- **Every weight:** a variable font from 100 to 900, plus a static Regular.
- **Kitten mode:** stylistic set 20 only meows, and never pounces.

Don't use it for passwords.

## Use it

[Download the zip](https://github.com/0xdhrv/geist-meow/releases/latest/download/GeistMeow.zip) and install the TTF, or use the web font:

```css
@font-face {
  font-family: "Geist Meow";
  src: url("/fonts/GeistMeow-Variable.woff2") format("woff2");
  font-weight: 100 900;
}

/* Letter-spacing turns contextual alternates off. */
.cat-on-keyboard { font-family: "Geist Meow"; letter-spacing: 0; }
.kitten { font-feature-settings: "ss20"; }
.cat-shooed { font-variant-ligatures: no-contextual; }
```

## How it works

A state machine made of glyph substitutions walks each word. Every letter picks one of 64 states from
the state before it, and when the word ends, the last state, the last letter and the length of the word pick the answer.

| You type | State  | It draws           |
| -------- | ------ | ------------------ |
| `h`      | 7      | m                  |
| `o`      | 10     | mr                 |
| `n`      | 24     | mrr                |
| `e`      | 40     | mrro               |
| `y`      | 43     | mrrow              |
| space    | 43 + y | I bite             |

The states are drawn with no width, so you never see them. The long version is in
[`font/build.py`](./font/build.py).

Before that, the font checks for whole words and phrases it knows, then for a `?` or `!` after the word.

## Teach the cat new words

Everything it says is in [`font/phrasebook.toml`](./font/phrasebook.toml), along with how often it
says it. To give a word its own answer, add it under `[answers]`, with `_` between the words of a phrase. Rude
words go under `[manners]`, serious ones under `[care]`, and slurs under `[slurs]` in rot13. The site never lists
those three. Then rebuild. You need [Python](https://www.python.org) 3.11 or newer.

```bash
cd font
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py
```

| In `font/`                                | What it does                                      |
| ----------------------------------------- | ------------------------------------------------- |
| `.venv/bin/python build.py`               | Build the fonts and the zip into the site         |
| `.venv/bin/python say.py "hello there"`   | Print what the font draws                         |
| `.venv/bin/python -m unittest`            | Test the built fonts                              |
| `.venv/bin/python loop.py`                | Redraw `docs/loop.svg`, the picture at the top    |

New phrases under `[pounce]` move the old ones to different words; `[answers]` move nothing. To deal them again, change `DEAL` in `build.py`. A phrase there goes to words of about its own length, so keep it to 14 characters. The
build also looks up words that set off each phrase, for the site's phrasebook page. If it can't find one,
add more to [`font/words.txt`](./font/words.txt).

## Release the font

1. Set `VERSION` in [`font/build.py`](./font/build.py) and rebuild. It's written into the fonts.
2. Give that version a dated entry in [`CHANGELOG.md`](./CHANGELOG.md), and push.
3. Publish a GitHub release tagged with it, such as `v1.000`.

The release workflow checks that the tag, the changelog and the fonts agree, runs the tests, then
attaches the zip and its checksum. The download links here and on the site always point to the newest
release.

## Run the site

Needs [Node](https://nodejs.org) 24.

```bash
cd site
npm install
npm run dev
```

| In `site/`       | What it does                                                    |
| ---------------- | --------------------------------------------------------------- |
| `npm run check`  | Type-check                                                      |
| `npm run build`  | Build to `dist/`                                                |
| `npm run og`     | Redraw the share images from the build (needs Google Chrome)    |
| `npm run deploy` | Build, then publish to Cloudflare                               |

It's [Astro](https://astro.build), with controls from [ui-sdk](https://ui-sdk.dev), sounds made live
with the Web Audio API, translator links packed by [pako](https://github.com/nodeca/pako), and [oneko](https://oneko.dhrv.pw) as the cat.

```
font/             The font: build script, phrasebook, symbols, tests
site/             The website
site/public/fonts The built fonts
docs/loop.svg     The picture at the top
```

## Credits

Made by [Dhruv Suthar](https://dhrv.pw) from [Geist](https://github.com/vercel/geist-font) by Vercel and
Basement.studio. Inspired by [Geist Auto](https://github.com/samschooler/geist-auto), which is helpful
instead.

The font is under the [SIL Open Font License 1.1](./font/source/OFL.txt), like Geist.
