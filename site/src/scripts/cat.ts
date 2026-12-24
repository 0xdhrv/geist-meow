import { createOneko, type OnekoOptions } from 'oneko/vanilla';

// The cat is oneko (https://oneko.dhrv.pw), and the keyboard is its whole world.
// Oneko lives in the viewport by default. Here its elements move into .keyboard,
// which contains fixed positioning, so every point below is measured from the
// board's top left and the cat scrolls with it. It is only ever sent to points
// on the board: follow() would send it after the pointer, anywhere on the page.

type Point = { x: number; y: number };

const still = matchMedia('(prefers-reduced-motion: reduce)');
const board = document.querySelector<HTMLElement>('.keyboard')!;

let heft = 1; // From the weight and kitten settings.
let away = false, hunting = false, fed = 0;
let back = 0;

/** How far it runs per tick. */
const stride = () => Math.max(7, Math.min(20, board.clientWidth / 52));
/** Oneko can overshoot by up to 1.5 strides when it brakes, so it stays that far from the edge. */
const margin = () => stride() * 1.5;

function scale() {
  const { width, height } = board.getBoundingClientRect();
  const full = Math.max(2.75, Math.min(6, width / 173));
  // Even the heaviest cat has to fit on the board.
  return Math.min(Math.round(full * heft * 4) / 4, (height - margin() * 2) / 32);
}

/** The nearest point where the whole cat is on the board. */
function fit({ x, y }: Point): Point {
  const { width, height } = board.getBoundingClientRect();
  const half = 16 * scale() + margin();
  return { x: Math.max(half, Math.min(width - half, x)), y: Math.max(half, Math.min(height - half, y)) };
}

const go = (point: Point) => oneko.goTo(fit(point));

/** The bottom right corner, where it covers the fewest letters. It sulks in the other one. */
function rest(): Point {
  const { width, height } = board.getBoundingClientRect();
  return { x: away ? 0 : width, y: height };
}

const hungry = () => !!board.querySelector('[data-oneko-treat]');
/** To its spot, or to a fish still lying there: oneko looks for one once let go. */
function settleDown() {
  if (hungry() && !away) oneko.follow();
  else void go(rest());
}

const oneko = createOneko({
  // The page already holds the ginger coat; naming it as `skin` would download all 24.
  spriteSrc: board.querySelector('.sitting image')!.getAttribute('href')!,
  scale: scale(),
  initialPos: fit(rest()),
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

/** Move the cat, its bubble and any fish onto the board. */
function adopt() {
  const cat = document.querySelector<HTMLElement>('body > [data-oneko-cat]');
  if (cat) {
    const bubble = cat.nextElementSibling!;
    bubble.setAttribute('data-bubble', '');
    cat.addEventListener('click', () => oneko.pet());
    board.append(cat, bubble);
  }
  board.append(...document.querySelectorAll('body > [data-oneko-treat]'));
}

/** Some options, the laser among them, make oneko build a new cat outside the board. */
function update(options: OnekoOptions) {
  oneko.update(options);
  adopt();
}

function settle() {
  adopt();
  board.toggleAttribute('data-live', !still.matches);
  resize();
  if (!hunting) settleDown();
}
still.addEventListener('change', () => setTimeout(settle));

function resize() {
  const size = scale();
  // Bubbles grow with the cat. Undo that, so the text keeps one readable size.
  board.style.setProperty('--bubble', String(1 / (size * 0.5)));
  update({ scale: size, speed: stride(), bubblePlacement: board.clientWidth < 600 ? 'above' : 'auto' });
}
new ResizeObserver(() => {
  resize();
  if (!hunting) settleDown();
}).observe(board);

/** Back to its corner. */
export function home() {
  away = false;
  clearTimeout(back);
  settleDown();
}

/** Off to sulk in the far corner. */
export function leave() {
  away = true;
  clearTimeout(back);
  settleDown();
}

/** Step over to a key, then go home. */
export function visit(key: string) {
  // There are two drawings of the keyboard, and only one is on show.
  const target = [...board.querySelectorAll(key)].map((k) => k.getBoundingClientRect()).find((k) => k.width);
  if (!target || away || hunting || hungry()) return;
  const box = board.getBoundingClientRect();
  clearTimeout(back);
  const spot = { x: target.left + target.width / 2 - box.left, y: target.top + target.height / 2 - box.top };
  void go(spot).then((arrived) => {
    // False when another key, a fish or the laser called it away first.
    if (arrived && !away && !hunting) back = window.setTimeout(home, 900);
  });
}

let caught = () => {};
let chasing = false;
function chase(e: PointerEvent) {
  if (away) return;
  const box = board.getBoundingClientRect();
  const dot = { x: e.clientX - box.left, y: e.clientY - box.top };
  const onBoard = dot.x > 0 && dot.y > 0 && dot.x < box.width && dot.y < box.height;
  const far = Math.hypot(e.movementX, e.movementY) > 3;
  chasing ||= onBoard && far;
  void go(dot).then((arrived) => {
    if (!arrived || !chasing) return;
    chasing = false;
    caught();
  });
}

export function hunt(on: boolean) {
  hunting = on;
  chasing = false;
  update({ laserPointer: on });
  if (on) {
    clearTimeout(back);
    void go(rest());
    addEventListener('pointermove', chase, { passive: true });
    addEventListener('pointerdown', chase, { passive: true });
  } else {
    removeEventListener('pointermove', chase);
    removeEventListener('pointerdown', chase);
    settleDown();
  }
}

/** Drop a fish on the keys. False when there is no live cat to eat it. */
export function feed() {
  if (still.matches) return false;
  clearTimeout(back);
  const { width, height } = board.getBoundingClientRect();
  const { x, y } = fit({ x: width * (fed++ % 2 ? 0.5 : 0.2), y: height });
  oneko.dropTreat(x, y);
  adopt();
  if (!hunting) settleDown();
  return true;
}

export function say(text: string, ms = 1400) {
  if (!still.matches) oneko.say(text, { duration: ms });
}

export function size(value: number) {
  heft = value;
  resize();
  if (!hunting) settleDown();
}

export function on({ onCatch, onTreat, ...events }: Pick<OnekoOptions, 'onPet' | 'onSleep' | 'onStateChange' | 'onTreat'> & { onCatch(): void }) {
  caught = onCatch;
  update({
    ...events,
    onTreat(detail) {
      onTreat?.(detail);
      // Oneko clears the errand after this call, and would head for the pointer next.
      setTimeout(settleDown);
    },
  });
}

settle();
