import { animate } from 'animejs';
import { createOneko, type OnekoOptions } from 'oneko/vanilla';

// The cat is oneko (https://oneko.dhrv.pw), and the keyboard is its whole world.
// Oneko lives in the viewport by default. Here it moves into a stage on top of
// .keyboard, which contains fixed positioning, so every point below is measured
// from the board's top left. Oneko does the walking, resting and talking. Where
// to go, how fast, the fish and the laser are decided here: its own fish and
// laser are made for a whole page.

type Point = { x: number; y: number };

const still = matchMedia('(prefers-reduced-motion: reduce)');
const board = document.querySelector<HTMLElement>('.keyboard')!;
const stage = document.createElement('div');
stage.className = 'stage';
board.append(stage);

// Oneko follows a route on a grid, and at a run it misses the turns and doubles back.
// With everything blocked it finds no route, and then it runs straight there. Oneko
// ignores whatever is in the body or within its edges (see the zone in Page.astro), so
// these go outside it and stick out.
for (const side of ['left', 'right']) {
  const wall = document.createElement('div');
  wall.setAttribute('data-oneko-obstacle', '');
  wall.style.cssText = `position:fixed;top:0;${side}:-20px;width:60%;height:100%;visibility:hidden;pointer-events:none`;
  document.documentElement.append(wall);
}

let heft = 1; // From the weight and kitten settings.
let away = false, hunting = false;
let pause = 0;

const RUN = 1.9, LEAP = 2.8;
/** How far it walks per tick, a tenth of a second. Light cats are quicker. */
const stride = () => Math.max(7, Math.min(20, board.clientWidth / 52));
/** Room to brake at the edges. */
const margin = () => stride() * 1.5;
const apart = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);

/** Screen pixels per pixel of a regular cat. */
const pixel = () => Math.max(2.75, Math.min(6, board.clientWidth / 173));
function scale() {
  // Even the heaviest cat has to fit on the board.
  return Math.min(Math.round(pixel() * heft * 4) / 4, (board.clientHeight - margin() * 2) / 32);
}

/** The nearest point where the whole cat is on the board. */
function fit({ x, y }: Point): Point {
  const half = 16 * scale() + margin();
  return {
    x: Math.max(half, Math.min(board.clientWidth - half, x)),
    y: Math.max(half, Math.min(board.clientHeight - half, y)),
  };
}
/** Where to stand to have a point between the front paws. */
const paws = ({ x, y }: Point) => fit({ x, y: y - 12 * scale() });
/** The bottom right corner, where it covers the fewest letters. */
const bed = () => fit({ x: board.clientWidth, y: board.clientHeight });
/** Behind the bottom edge, with the ears and eyes above it, or all of it out of sight. */
function below(x: number, hidden = false): Point {
  const edge = board.clientHeight - parseFloat(getComputedStyle(stage).getPropertyValue('--lip')) / 100 * board.clientHeight;
  return { x: fit({ x, y: 0 }).x, y: edge + scale() * (hidden ? 18 : -2) };
}

const oneko = createOneko({
  // The page already holds the ginger coat; naming it as `skin` would download all 24.
  spriteSrc: board.querySelector('.sitting image')!.getAttribute('href')!,
  scale: scale(),
  initialPos: bed(),
  persistPosition: false,
  speed: stride(),
  rotationAmount: 0,
  freerunChance: 0,
  zoneAttractionChance: 0,
  bubbleEnabled: false, // Its own thoughts are about cats in general; ours come from say().
  bubbleScale: 0.5,
  pettable: true,
  zIndex: 1,
});

/** Bring a new cat onto the board. Oneko makes one when reduced motion is turned off. */
function adopt() {
  const cat = document.querySelector<HTMLElement>('body > [data-oneko-cat]');
  if (!cat) return;
  const bubble = cat.nextElementSibling!;
  bubble.setAttribute('data-bubble', '');
  cat.addEventListener('click', () => oneko.pet());
  stage.append(cat);
  board.append(bubble); // Not clipped with the cat.
}

function where(): Point {
  const cat = stage.querySelector<HTMLElement>('[data-oneko-cat]');
  return cat ? { x: parseFloat(cat.style.left) + 16, y: parseFloat(cat.style.top) + 16 } : bed();
}

// Getting around.

type Goal = Point & { gait: number; stuck: number; done: boolean; then?: () => void };
let goal: Goal | undefined;
let was: Point = { x: 0, y: 0 };

/** Send it to a point. Replaces wherever it was going, whose `then` never runs. */
function go(point: Point, gait = 1, then?: () => void) {
  goal = { ...point, gait, stuck: 0, done: false, then };
  void oneko.goTo(point);
  return goal;
}

let speed = 0;
function step() {
  if (document.hidden || still.matches) return;
  if (hunting) chase();
  if (!goal || goal.done) return;
  const at = where();
  const left = apart(at, goal);
  // Slow down to stop on the spot, rather than run past it and turn around.
  const next = Math.round(Math.max(7, Math.min((stride() * goal.gait) / Math.sqrt(heft), left / 3)));
  if (next !== speed) oneko.update({ speed: speed = next });
  goal.stuck = apart(at, was) < 1 ? goal.stuck + 1 : 0;
  was = at;
  if (left > 14 && goal.stuck < 5) return;
  goal.done = true;
  goal.then?.();
}
setInterval(step, 100);

/** Wait, then carry on, unless something else came up. */
function after(ms: number, then: () => void) {
  const mine = goal;
  clearTimeout(pause);
  pause = window.setTimeout(() => goal === mine && then(), ms);
}

/** Whatever matters most right now: hiding, then fish, then the laser, then bed. */
function next() {
  clearTimeout(pause);
  if (away) return void go(below(where().x), RUN);
  const at = where();
  const fish = floor.toSorted((a, b) => apart(at, a) - apart(at, b))[0];
  if (fish) return void go(paws(fish), RUN, () => eat(fish));
  if (hunting) return aim();
  go(bed());
}

// Small moves on top of oneko's own. It writes `transform`, so these go through variables.

function hop() {
  animate(stage, {
    id: 'Cat hop',
    '--hop': [{ to: '-26px', duration: 130, ease: 'out(3)' }, { to: '0px', duration: 170, ease: 'in(2)' }],
  });
}
function wiggle() {
  animate(stage, {
    id: 'Cat wiggle before a pounce',
    '--sway': [{ to: '4px' }, { to: '-4px' }, { to: '4px' }, { to: '-4px' }, { to: '0px' }],
    duration: 420,
    ease: 'inOut(2)',
  });
}
function chew() {
  animate(stage, {
    id: 'Cat chew',
    '--squash': [{ to: 0.94, duration: 90, ease: 'out(2)' }, { to: 1, duration: 150, ease: 'out(3)' }],
  });
}

// Coming, going and typing.

export function home() {
  away = false;
  oneko.update({ sleepEnabled: true });
  hop();
  next();
}

/** Duck behind the keyboard, and keep an eye on things. */
export function leave() {
  away = true;
  oneko.update({ sleepEnabled: false }); // Lying down, it would be out of sight.
  hop();
  next();
}

const keys = (selector = '[data-key]') =>
  // There are two drawings of the keyboard, and only one is on show.
  [...board.querySelectorAll(selector)].filter((k) => k.getBoundingClientRect().width);
function middle(key: Element): Point {
  const box = board.getBoundingClientRect(), k = key.getBoundingClientRect();
  return { x: k.left + k.width / 2 - box.left, y: k.top + k.height / 2 - box.top };
}
const anyKey = () => { const all = keys(); return all[Math.floor(Math.random() * all.length)]!; };

/** Step over to a key, stay while there is typing, then go home. */
export function visit(selector: string) {
  const key = keys(selector)[0];
  if (key && !away && !hunting && !floor.length) stepOn(key, RUN);
}
function stepOn(key: Element, gait: number) {
  clearTimeout(pause);
  go(paws(middle(key)), gait, () => after(1800, next));
}

/** Nothing going on: a walk to some key and back, or a look from another gap when hiding. */
export function wander() {
  if (still.matches || hunting || floor.length || !goal?.done) return;
  if (!away) return stepOn(anyKey(), 1);
  const x = Math.random() * board.clientWidth;
  go(below(where().x, true), 1, () => go(below(x, true), RUN, () => go(below(x), 1)));
}

/** A lap of the keyboard at full speed. */
export function zoom() {
  if (still.matches || away || hunting || floor.length) return next();
  clearTimeout(pause);
  const { clientWidth: x, clientHeight: y } = board;
  const lap = [{ x: 0, y }, { x: 0, y: 0 }, { x, y: 0 }].map(fit);
  const run = () => { const to = lap.shift(); if (to) go(to, LEAP, run); else next(); };
  hop();
  run();
}

// Fish.

type Fish = Point & { el: HTMLElement; bites: number };
const floor: Fish[] = [];
const FISH = ['.OO...O', 'OOOO.OO', 'OBOOOOO', 'OOOO.OO', '.OO...O'];
const drawing = FISH.flatMap((row, y) => [...row].map((c, x) =>
  c === '.' ? '' : `<rect x="${x}" y="${y}" width="1" height="1" fill="${c === 'B' ? '#1b1b1b' : '#7cc4e8'}"/>`)).join('');

/** Drop a fish on the keys, away from the cat. False when there is no live cat to eat it. */
export function feed() {
  if (still.matches) return false;
  if (floor.length >= 5) return true;
  const { clientWidth: width, clientHeight: height } = board;
  const from = where().x;
  let spot: Point;
  do spot = fit({ x: Math.random() * width, y: Math.random() * height });
  while (Math.abs(spot.x - from) < width / 5);
  const el = document.createElement('div');
  el.className = 'fish';
  el.innerHTML = `<svg viewBox="0 0 7 5" width="${7 * pixel()}" shape-rendering="crispEdges">${drawing}</svg>`;
  const fish: Fish = { x: spot.x, y: spot.y + 12 * scale(), el, bites: 0 };
  el.style.left = `${fish.x}px`;
  el.style.top = `${fish.y}px`;
  stage.append(el);
  animate(el, {
    id: 'Fish drop',
    y: { from: -height * 0.6, to: 0 },
    rotate: { from: -50, to: 0 },
    opacity: { from: 0, to: 1, duration: 120 },
    duration: 520,
    ease: 'outBounce',
  });
  floor.push(fish);
  // One fish at a time. It gets to this one after the one it is on.
  if (floor.length === 1) next();
  return true;
}

function eat(fish: Fish) {
  const bite = () => {
    chew();
    if (!fish.bites) heard.onBite();
    if (++fish.bites < 4) {
      fish.el.style.clipPath = `inset(0 0 0 ${fish.bites * 25}%)`;
      return after(230, bite);
    }
    fish.el.remove();
    floor.splice(floor.indexOf(fish), 1);
    heard.onTreat();
    after(floor.length ? 300 : 1400, next);
  };
  after(200, bite);
}

// The laser. The pointer holds it while it is over the keys; otherwise it plays by itself.

const light = document.createElement('div');
light.className = 'laser';
stage.append(light);
let dot: Point = { x: 0, y: 0 };
let stray = 0, held = false;
let quiet = 0; // Ticks since the dot last moved.
let prey = false, crouched = false;

function shine(to: Point, jump = false) {
  dot = to;
  light.toggleAttribute('data-jump', jump);
  light.style.transform = `translate(${to.x}px, ${to.y}px)`;
}
function loose(wait = 0) {
  held = false;
  clearTimeout(stray);
  stray = window.setTimeout(() => {
    let to = middle(anyKey());
    for (let i = 0; i < 8 && apart(to, dot) < board.clientWidth / 4; i++) to = middle(anyKey());
    shine(to, true);
    loose(5000);
  }, wait);
}
function point(e: PointerEvent) {
  const box = board.getBoundingClientRect();
  const to = { x: e.clientX - box.left, y: e.clientY - box.top };
  const over = to.x > 0 && to.y > 0 && to.x < box.width && to.y < box.height;
  if (!over) return held ? loose(900) : undefined;
  held = true;
  clearTimeout(stray);
  shine(to);
  if (e.pointerType === 'touch') stray = window.setTimeout(loose, 2500);
}

/** Run at the dot. */
function aim() {
  const to = paws(dot);
  quiet = 0;
  crouched = false;
  prey ||= apart(where(), to) > 20 * scale();
  go(to, RUN, pounced);
}
function pounced() {
  if (!prey) return;
  prey = false;
  hop();
  heard.onCatch(held);
  if (!held) loose(700); // It slips out again.
}
function chase() {
  if (away || floor.length || !goal) return;
  const to = paws(dot);
  if (crouched ? apart(to, crouch) > 8 : apart(to, goal) > 8) return aim();
  // A dot that holds still gets a proper pounce.
  const left = apart(where(), to) / scale();
  if (crouched || !prey || ++quiet < 3 || left < 12 || left > 40) return;
  crouched = true;
  crouch = to;
  go(where());
  wiggle();
  after(440, () => go(to, LEAP, pounced));
}
let crouch: Point = dot;

export function hunt(on: boolean) {
  hunting = on;
  prey = false;
  clearTimeout(stray);
  board.toggleAttribute('data-hunting', on);
  const listen = on ? addEventListener : removeEventListener;
  listen('pointermove', point as EventListener, { passive: true });
  listen('pointerdown', point as EventListener, { passive: true });
  if (on) {
    shine({ x: board.clientWidth / 2, y: board.clientHeight / 2 });
    loose(900);
  }
  next();
}

// The rest.

export function say(text: string, ms = 1400) {
  if (!still.matches) oneko.say(text, { duration: ms });
}

function resize() {
  const size = scale();
  // Bubbles grow with the cat. Undo that, so the text keeps one readable size.
  board.style.setProperty('--bubble', String(1 / (size * 0.5)));
  oneko.update({ scale: size, bubblePlacement: board.clientWidth < 600 ? 'above' : 'auto' });
}
export function size(value: number) {
  heft = value;
  resize();
  next();
}

type Heard = { onBite(): void; onTreat(): void; onCatch(held: boolean): void };
let heard: Heard = { onBite() {}, onTreat() {}, onCatch() {} };
export function on({ onBite, onTreat, onCatch, ...events }: Heard & Pick<OnekoOptions, 'onPet' | 'onSleep' | 'onStateChange'>) {
  heard = { onBite, onTreat, onCatch };
  oneko.update(events);
}

function settle() {
  adopt();
  board.toggleAttribute('data-live', !still.matches);
  resize();
  next();
}
still.addEventListener('change', () => setTimeout(settle));
new ResizeObserver(() => { resize(); next(); }).observe(board);
settle();
