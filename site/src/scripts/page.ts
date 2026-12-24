import '@ui-sdk/web/button';
import '@ui-sdk/web/slider';
import '@ui-sdk/web/switch';
import '@ui-sdk/web/toggle';
import * as cat from './cat';
import { line } from './lines';
import * as sound from './sound';

const $ = <K extends keyof HTMLElementTagNameMap>(s: string) => document.querySelector<HTMLElementTagNameMap[K]>(s)!;
const pad = $<'textarea'>('[data-pad]');
const shoo = $<'ui-button'>('[data-shoo]');
const laser = $<'ui-toggle'>('[data-laser]');
const kitten = $<'ui-switch'>('[data-kitten-toggle]');
const weight = $<'ui-slider'>('[data-weight]');
const board = $<'div'>('.keyboard');
const verdict = $<'p'>('[data-verdict]');
const sounds: Record<string, string> = JSON.parse($<'main'>('[data-sounds]').dataset.sounds!);

const away = () => pad.hasAttribute('data-shooed');

/** Make one of the 16 sounds. The bubble shows the sound, or a line to go with it. */
function speak(id: string, letters = 4, text?: string) {
  sound.speak(id, letters);
  if (text) return say(text);
  cat.say(id.replace(/\((\w+)\)/, (_, loop: string) => loop.repeat(Math.min(4, Math.max(1, Math.round(letters / 3))))));
}

let asleep = false, thought = 0;
function say(text: string) {
  cat.say(text, 2800);
  think();
}
/** With nothing going on, a thought every so often. */
function think() {
  clearTimeout(thought);
  thought = window.setTimeout(() => {
    if (!asleep) cat.wander();
    say(line(away() ? 'away' : asleep ? 'sleep' : 'idle'));
  }, 9000 + Math.random() * 7000);
}
think();

function dropLaser() {
  if (!laser.pressed) return;
  laser.pressed = false; // Fires no event.
  cat.hunt(false);
}

function setAway(value: boolean) {
  if (value === away()) return;
  if (value) dropLaser();
  // Plain Geist takes fewer lines. Keep the height, or the button jumps from under the pointer.
  pad.style.minHeight = value ? `${pad.getBoundingClientRect().height}px` : '';
  pad.toggleAttribute('data-shooed', value);
  board.toggleAttribute('data-away', value);
  shoo.toggleAttribute('data-away', value);
  if (value) cat.leave();
  else cat.home();
}
shoo.addEventListener('action', () => {
  setAway(!away());
  if (away()) speak('hs(s)s', 5, line('shoo'));
  else speak('mr(r)p', 5, line('back'));
});

// Typing.

/** The word that was finished by the last character before the caret. */
function finished() {
  const before = pad.value.slice(0, pad.selectionEnd).normalize('NFD').replace(/\p{M}/gu, '');
  return before.match(/([a-z][a-z'’]*)[^a-z'’]$/i)?.[1];
}

let words = 0, erased = 0;
pad.addEventListener('input', (e) => {
  setAway(false);
  const { inputType, data } = e as InputEvent;
  const code = inputType.startsWith('delete') ? 'Backspace' : inputType === 'insertLineBreak' ? 'Enter' : data?.slice(-1).toLowerCase();
  if (code && !laser.pressed) cat.visit(`[data-key="${CSS.escape(code)}"]`);
  sound.key(data === ' ' || inputType.startsWith('delete') || inputType === 'insertLineBreak');
  const word = inputType.startsWith('insert') && finished();
  if (word) speak(sounds[word[0]!.toLowerCase()] ?? 'me(o)w', word.length, ++words % 4 ? undefined : line('typed'));
  if (code === 'Enter') say(line('newline'));
  if (code === 'Backspace' && ++erased % 6 === 0) say(line('deleted'));
});

const keysFor = (e: KeyboardEvent) => document.querySelectorAll(`[data-key="${CSS.escape(e.key.length === 1 ? e.key.toLowerCase() : e.key)}"]`);
const lift = () => document.querySelectorAll('[data-down]').forEach((k) => k.removeAttribute('data-down'));
pad.addEventListener('keydown', (e) => keysFor(e).forEach((k) => k.setAttribute('data-down', '')));
pad.addEventListener('keyup', (e) => (e.metaKey || e.key === 'Meta' ? lift() : keysFor(e).forEach((k) => k.removeAttribute('data-down'))));
pad.addEventListener('blur', lift);

// The drawn keyboard types too.
pad.setSelectionRange(pad.value.length, pad.value.length);
const edits: Record<string, string> = { Backspace: 'deleteContentBackward', Enter: 'insertLineBreak' };
board.addEventListener('click', (e) => {
  const key = (e.target as Element).closest<SVGGElement>('[data-key]');
  if (!key || laser.pressed) return; // Those taps aim the laser.
  key.setAttribute('data-down', '');
  setTimeout(() => key.removeAttribute('data-down'), 140);
  const code = key.dataset.key!;
  if (code.length > 1 && !edits[code]) return sound.key(true);
  const erase = code === 'Backspace';
  const text = erase ? '' : code === 'Enter' ? '\n' : code;
  const { selectionStart: from, selectionEnd: to } = pad;
  pad.setRangeText(text, erase && from === to ? Math.max(0, from - 1) : from, to, 'end');
  pad.dispatchEvent(new InputEvent('input', { bubbles: true, inputType: edits[code] ?? 'insertText', data: text || null }));
});

// Petting, treats and the laser.

let petted = 0, catches = 0;
cat.on({
  onPet() {
    sound.startPurr();
    clearTimeout(petted);
    petted = window.setTimeout(sound.stopPurr, 1600);
    say(line(away() ? 'back' : 'pet'));
    setAway(false); // Petting the ears brings out the rest.
  },
  // Playing by itself it only shows a line now and then, or it would never stop talking.
  onCatch: (held) => { if (held || ++catches % 4 === 1) speak('ek(ek)k', 5, line('caught')); },
  onStateChange: (state) => (asleep = state === 'sleeping'),
  onSleep: () => say(line('sleep')),
  onBite: sound.eat,
  onTreat() {
    judge();
    say(line('treat'));
  },
});

const verdicts = [
  'Accepted.', 'And the other one.', 'That one was smaller.', 'The cat has no memory of any treats.',
  'Do not tell the vet.', 'This changes nothing between us.', 'Breakfast is still at six.', 'The bowl is half empty.',
];
let treats = 0;
function judge() {
  verdict.textContent = `Treats: ${treats + 1}. ${verdicts[treats++ % verdicts.length]}`;
}
$<'ui-button'>('[data-treat]').addEventListener('action', () => {
  setAway(false);
  if (cat.feed()) return;
  sound.eat();
  judge();
});

laser.addEventListener('pressedchange', (e) => {
  const on = e.detail.value === true;
  if (on) {
    setAway(false);
    speak('ek(ek)k', 8, line('laser'));
  }
  cat.hunt(on);
});

// Settings.

const soundSwitch = $<'ui-switch'>('[data-sound]');
soundSwitch.checked = sound.isOn();
soundSwitch.addEventListener('checkedchange', (e) => {
  sound.setOn(e.detail.value);
  if (e.detail.value) speak('me(o)w');
  else say(line('muted'));
});

let heft = 500;
function tune() {
  sound.cat.pitch = (kitten.checked ? 1.4 : 1) * (1.2 - (heft - 100) / 2000);
  cat.size((kitten.checked ? 0.65 : 1) * (0.75 + (heft - 100) / 1600));
}
kitten.addEventListener('checkedchange', (e) => {
  pad.toggleAttribute('data-kitten', e.detail.value);
  queueMicrotask(() => { tune(); cat.zoom(); speak('me(e)w', 4, line(e.detail.value ? 'kitten' : 'grown')); });
});
weight.addEventListener('valuechange', (e) => {
  heft = Number(e.detail.value);
  pad.style.fontWeight = String(heft);
  tune();
});
weight.addEventListener('valuecommit', () => speak('me(o)w', 4, line(heft >= 700 ? 'heavy' : heft <= 300 ? 'light' : 'regular')));

document.querySelectorAll('[data-say]').forEach((el) => {
  const button = el.querySelector('button')!;
  el.addEventListener('action', () => {
    speak((el as HTMLElement).dataset.say!, 5);
    button.setAttribute('data-playing', '');
    setTimeout(() => button.removeAttribute('data-playing'), 420);
  });
});

const copy = $<'ui-button'>('[data-copy]');
copy.addEventListener('action', async () => {
  const label = copy.querySelector('button')!;
  try {
    await navigator.clipboard.writeText($<'pre'>('[data-css]').textContent!);
    label.textContent = 'Copied';
    say(line('copied'));
  } catch {
    label.textContent = 'Copy failed';
  }
  setTimeout(() => (label.textContent = 'Copy CSS'), 1600);
});

