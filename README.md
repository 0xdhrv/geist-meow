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
    <a href="./site/public/fonts/GeistMeow.zip">Download</a>
  </p>
  <br />
</div>

Geist Meow is a real, installable font. Everything you write in it is drawn as meows, taunts and cat
philosophy, and the text underneath never changes: copy it, and you get back what you typed.

- **Sixteen sounds:** the first letter of a word picks one, and longer words get longer meows.
- **It pounces:** about half of finished words turn into something else. `chair` becomes "your chair
  is mine". The same word always gets the same answer.
- **No script:** all of it is OpenType substitution, so it works wherever contextual alternates do.
- **Knows its limits:** numbers, symbols and other alphabets are left alone. Three dots become paw
  prints.
- **Every weight:** a variable font from 100 to 900, plus a static Regular.
- **Kitten mode:** stylistic set 20 only meows, and never pounces.

Don't use it for passwords.

## Use it

[Download the zip](./site/public/fonts/GeistMeow.zip) and install the TTF, or use the web font:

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
the state before it, and when the word ends, the last state and the last letter pick the answer.

| You type | State  | It draws           |
| -------- | ------ | ------------------ |
| `c`      | 2      | m                  |
| `h`      | 11     | mi                 |
| `a`      | 30     | mia                |
| `i`      | 42     | miaw               |
| `r`      | 61     | miaow              |
| space    | 61 + r | your chair is mine |

The states are drawn with no width, so you never see them. The long version is in
[`font/build.py`](./font/build.py).

## Teach the cat new words

Everything it says is in [`font/phrasebook.toml`](./font/phrasebook.toml), along with how often it
says it. Edit that, then rebuild. You need [Python](https://www.python.org) 3.11 or newer.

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

New phrases move the old ones to different words. To deal them again, change `SEED` in `build.py`. The
build also looks up words that set off each phrase, for the site's phrasebook page. If it can't find one,
add more to [`font/words.txt`](./font/words.txt).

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
font/             The font: build script, phrasebook, tests
site/             The website
site/public/fonts The built fonts
docs/loop.svg     The picture at the top
```

## Credits

Made by [Dhruv Suthar](https://dhrv.pw) from [Geist](https://github.com/vercel/geist-font) by Vercel and
Basement.studio. Inspired by [Geist Auto](https://github.com/samschooler/geist-auto), which is helpful
instead.

The font is under the [SIL Open Font License 1.1](./font/source/OFL.txt), like Geist.
