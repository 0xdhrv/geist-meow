// What the cat says, besides the 16 sounds. All of it is about this page.
const lines = {
  idle: [
    'I am a contextual alternate',
    'your words are still under me',
    'I kerned this myself. with my butt',
    'this key is warm. mine now',
    'no script. just me',
    'plain Geist was too quiet',
    'copy it. it’s still your letter',
    'your letter needed more meow',
    'I only edit Latin. numbers bore me',
    'please don’t type passwords here',
    'the hiring manager will love it',
    'every key is a meow. try one',
  ],
  typed: ['I fixed that word', 'better my way', 'you typed. I edited', 'that was a typo. now it’s a meow', 'same letters. more cat'],
  deleted: ['I liked that one', 'you’ll type it again', 'del is not a scratching post. wait, it is'],
  newline: ['new line. same cat', 'more room for me'],
  pet: ['you may continue typing', 'other hand on the keyboard', 'this counts as proofreading', 'purr is not a ligature. yet'],
  treat: ['I’ll leave one word alone', 'fish improves my kerning', 'edits resume shortly', 'crumbs go under the space bar'],
  shoo: ['fine. enjoy plain Geist', 'type one letter and I’m back', 'your words. how boring'],
  away: ['I can still see your vowels', 'not here. keep typing', 'so quiet without me', 'plain Geist. are you happy now?'],
  back: ['did you miss the edits?', 'move over, letters'],
  laser: ['a loose full stop!', 'who dropped that i dot?'],
  caught: ['got the full stop', 'punctuation secured'],
  heavy: ['I’m not fat. I’m weight 900', 'big boned. extra bold'],
  light: ['Thin 100. feed me', 'I’m all hairline'],
  regular: ['this is my regular weight', 'variable cat. any size fits'],
  kitten: ['stylistic set 20. that’s me', 'small meows only'],
  grown: ['back to grown-up meows'],
  muted: ['silent letters, then'],
  copied: ['good. now I live there too', 'letter-spacing: 0, or I leave'],
  sleep: ['zzzz (keys q and z)', 'sleep mode', 'holding the space bar down', 'dreaming in glyphs'],
};

const last: Partial<Record<keyof typeof lines, number>> = {};

/** A line from one pool, never the same one twice in a row. */
export function line(pool: keyof typeof lines) {
  const all = lines[pool];
  let i = Math.floor(Math.random() * all.length);
  if (i === last[pool]) i = (i + 1) % all.length;
  last[pool] = i;
  return all[i]!;
}
