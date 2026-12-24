import { createScope, createTimeline, onScroll, stagger, steps, svg, type Timeline } from 'animejs';

// The page's CSS shows how every sequence ends. That is what stays on screen
// without script and with reduced motion, so nothing is only told by moving.

const $ = <T extends Element = HTMLElement>(s: string, root: ParentNode = document) => root.querySelector<T>(s)!;

/** Run a figure's sequence when it scrolls into view, and let its button pause or replay it. */
function stage(selector: string, build: () => Timeline) {
  const button = $<HTMLButtonElement>('.replay', $(selector));
  const name = $('[data-label]', button);
  let timeline: Timeline | undefined;

  const playing = () => !!timeline && timeline.began && !timeline.paused && !timeline.completed;
  const label = () => (name.textContent = playing() ? 'Pause' : timeline?.completed ? 'Replay' : 'Play');

  const scope = createScope({ mediaQueries: { still: '(prefers-reduced-motion: reduce)' } }).add((self) => {
    timeline = self!.matches.still ? undefined : build();
    button.hidden = !timeline;
    if (timeline) timeline.onBegin = timeline.onPause = timeline.onComplete = label;
    label();
  });

  button.addEventListener('click', () => {
    if (playing()) timeline!.pause();
    else if (timeline!.completed) timeline!.restart();
    else timeline!.play();
    label();
  });

  /** Build the sequence again after its figure changed, and play it. */
  return () => {
    scope.refresh();
    timeline?.restart();
    label();
  };
}

// The word being typed.

const input = $<HTMLInputElement>('#word');
const output = $('output');
const show = () => (output.textContent = input.value || 'nothing');
input.addEventListener('input', show);
show(); // Browsers can restore an old value on reload.

// Copy the cat's words, paste your own.

stage('.paste', () => {
  const paste = createTimeline({
    id: 'Copy and paste',
    autoplay: onScroll({ target: '.paste', enter: '65% start', leave: 'start end', sync: 'play none', repeat: false }),
  });
  paste.set('.pasted', { id: 'Pasted word hides', opacity: 0 }, 0);
  paste.add('.slab', { id: 'Select', clipPath: { from: 'inset(0 100% 0 0)', to: 'inset(0 0% 0 0)' }, duration: 700, ease: 'inOut(3)' }, 400);
  paste.add('.copy-key', { id: 'Copy key press', y: [{ to: 5, duration: 90 }, { to: 0, duration: 160 }], ease: 'out(2)' }, 1250);
  paste.add('.slab', { id: 'Carry down', y: { from: '0%', to: '100%' }, duration: 800, ease: 'inOut(4)' }, 1600);
  paste.add('.paste-key', { id: 'Paste key press', y: [{ to: 5, duration: 90 }, { to: 0, duration: 160 }], ease: 'out(2)' }, 2400);
  paste.set('.pasted', { id: 'Pasted word shows', opacity: 1 }, 2450);
  paste.add('.slab', { id: 'Uncover', clipPath: { from: 'inset(0 0% 0 0)', to: 'inset(0 100% 0 0)' }, duration: 600, ease: 'inOut(3)' }, 2650);
  return paste.init();
});

// Each letter is one step along the sound.

stage('.count', () => {
  const count = createTimeline({
    id: 'Counting letters',
    autoplay: onScroll({ target: '.count', enter: '60% start', leave: 'start end', sync: 'play none', repeat: false }),
  });
  count.set('.count .sit', { id: 'Sit hides', opacity: 0 }, 0);
  count.set('.count .run', { id: 'Run shows', opacity: 1 }, 0);
  count.add('.count .legs', { id: 'Legs', y: { from: 0, to: -64 }, duration: 200, ease: steps(2), loop: 16 }, 0);
  count.add('.count .cat', {
    id: 'Cat along the keys',
    x: ['0%', '100%', '200%', '300%', '400%', '500%', '600%', '700%', '800%'],
    duration: 3040,
    ease: 'inOut(3)',
  }, 300);
  count.add('.count .hop', { id: 'Hop', y: [{ to: -16, ease: 'out(2)' }, { to: 0, ease: 'in(2)' }], duration: 380, loop: 7 }, 300);
  count.add('.count .cap', { id: 'Key press', y: [{ to: 5, duration: 90 }, { to: 0, duration: 200 }], ease: 'out(2)', delay: stagger(380) }, 260);
  count.add('.count .lit', { id: 'Key lights', opacity: { from: 0, to: 1 }, duration: 90, ease: 'linear', delay: stagger(380) }, 260);
  count.add('.count .grow span', { id: 'Meow grows', opacity: { from: 0, to: 1 }, duration: 40, ease: 'linear', delay: stagger(380) }, 260);
  count.add('.count .grow span:not(:last-child)', { id: 'Shorter meow leaves', opacity: { from: 1, to: 0 }, duration: 40, ease: 'linear', delay: stagger(380) }, 640);
  count.add('.count .once', { id: 'Once label', opacity: { from: 0, to: 1 }, duration: 300, ease: 'out(2)' }, 1400);
  count.add('.count .again', { id: 'Repeat label', opacity: { from: 0, to: 1 }, duration: 300, ease: 'out(2)' }, 2200);
  count.set('.count .run', { id: 'Run hides', opacity: 0 }, 3400);
  count.set('.count .sit', { id: 'Sit shows', opacity: 1 }, 3400);
  return count.init();
});

// The map of 64 states. Every word on offer has five letters, so one set of timings fits all.

interface Walk { word: string; path: number[]; answer: string }
const map = $('.map');
const walks: Walk[] = JSON.parse(map.dataset.walks!);
const column = (state: number) => Math.floor(state / 8);
const row = (state: number) => state % 8;
let walk = walks[0]!;

function place({ word, path, answer }: Walk) {
  const lights = map.querySelectorAll<HTMLElement>('.light');
  const legs = map.querySelectorAll('.leg');
  const chips = map.querySelectorAll('.chips li');
  const drawn = map.querySelectorAll('.grow span');
  path.forEach((state, i) => {
    lights[i]!.style.left = `${column(state) * 12.5}%`;
    lights[i]!.style.top = `${row(state) * 12.5}%`;
    $('.lit', lights[i]).textContent = String(state);
    $('b', chips[i]).textContent = word[i]!;
    $('span', chips[i]).textContent = String(state);
    drawn[i]!.textContent = word.slice(0, i + 1);
    const next = path[i + 1];
    if (next !== undefined) legs[i]!.setAttribute('d', `M${column(state) * 100 + 50} ${row(state) * 50 + 25}L${column(next) * 100 + 50} ${row(next) * 50 + 25}`);
  });
  drawn[path.length]!.textContent = `${word} `;
  const walker = $('.walker', map);
  walker.style.setProperty('--column', `${column(path.at(-1)!) * 100}%`);
  walker.style.setProperty('--row', `${row(path.at(-1)!) * 100}%`);
  $('.board', map).setAttribute('aria-label', `The word ${word} passes through states ${path.join(', ')}. Then the font draws: ${answer}.`);
}

const again = stage('.map', () => {
  const states = createTimeline({
    id: 'State walk',
    autoplay: onScroll({ target: '.map .board', enter: '60% start', leave: 'start end', sync: 'play none', repeat: false }),
  });
  states.set('.map .sit', { id: 'Sit hides', opacity: 0 }, 0);
  states.set('.map .run', { id: 'Run shows', opacity: 1 }, 0);
  states.add('.map .legs', { id: 'Legs', y: { from: 0, to: -64 }, duration: 200, ease: steps(2), loop: 14 }, 0);
  states.add('.map .cat', {
    id: 'Cat along the route',
    x: walk.path.map((state) => `${column(state) * 100}%`),
    y: walk.path.map((state) => `${row(state) * 100}%`),
    duration: 2400,
    ease: 'inOut(3)',
  }, 500);
  states.add('.map .hop', { id: 'Hop', y: [{ to: -26, ease: 'out(2)' }, { to: 0, ease: 'in(2)' }], duration: 600, loop: 3 }, 500);
  states.add(svg.createDrawable('.map .leg'), { id: 'Route', draw: ['0 0', '0 1'], duration: 600, ease: 'inOut(3)', delay: stagger(600) }, 500);
  states.add('.map .lit', { id: 'State lights', opacity: { from: 0, to: 1 }, y: [{ to: 4, duration: 90 }, { to: 0, duration: 220 }], duration: 90, ease: 'out(2)', delay: stagger(600) }, 420);
  states.add('.map .chips li', { id: 'Readout', opacity: { from: 0.25, to: 1 }, duration: 160, ease: 'out(2)', delay: stagger(600) }, 420);
  states.add('.map .grow span', { id: 'Meow grows', opacity: { from: 0, to: 1 }, duration: 40, ease: 'linear', delay: stagger(600) }, 420);
  states.add('.map .grow span:not(:last-child)', { id: 'Shorter meow leaves', opacity: { from: 1, to: 0 }, duration: 40, ease: 'linear', delay: stagger(600) }, 1020);
  // The space bar: a crouch, a leap, and the answer lands with the cat.
  states.set('.map .run', { id: 'Run hides', opacity: 0 }, 3000);
  states.set('.map .sit', { id: 'Sit shows', opacity: 1 }, 3000);
  states.add('.map .sprite', { id: 'Crouch', scaleY: [{ to: 0.75, duration: 180 }, { to: 1, duration: 120 }], ease: 'out(2)' }, 3060);
  states.add('.map .hop', { id: 'Pounce', y: [{ to: -44, duration: 180, ease: 'out(3)' }, { to: 0, duration: 160, ease: 'in(3)' }] }, 3260);
  states.add('.map .grow span:last-child', { id: 'Answer lands', scale: { from: 1.12, to: 1 }, duration: 320, ease: 'out(4)' }, 3420);
  return states.init();
});

map.querySelectorAll<HTMLButtonElement>('[data-word]').forEach((button, i, all) => {
  button.addEventListener('click', () => {
    walk = walks[i]!;
    all.forEach((other) => other.setAttribute('aria-pressed', String(other === button)));
    place(walk);
    again();
  });
});

// A hundred cards, dealt in the font's proportions.

stage('.odds', () => {
  const deal = createTimeline({
    id: 'Deal the odds',
    autoplay: onScroll({ target: '.odds', enter: '65% start', leave: 'start end', sync: 'play none', repeat: false }),
  });
  deal.add('.odds .card', {
    id: 'Cards',
    opacity: { from: 0, to: 1, duration: 80, ease: 'linear' },
    y: { from: -36, to: 0 },
    rotate: { from: -24, to: 0 },
    duration: 320,
    ease: 'out(3)',
    delay: stagger(22),
  }, 200);
  return deal.init();
});

// Straight past numbers and other alphabets, right through the rest.

stage('.leaves', () => {
  const leaves = createTimeline({
    id: 'What it leaves alone',
    autoplay: onScroll({ target: '.leaves', enter: '65% start', leave: 'start end', sync: 'play none', repeat: false }),
  });
  leaves.set('.leaves .sit', { id: 'Sit hides', opacity: 0 }, 0);
  leaves.set('.leaves .run', { id: 'Run shows', opacity: 1 }, 0);
  leaves.add('.leaves .legs', { id: 'Legs', y: { from: 0, to: -64 }, duration: 200, ease: steps(2), loop: 13 }, 0);
  leaves.add('.leaves .cat', { id: 'Cat along the line', x: { from: '0%', to: '100%' }, duration: 2400, ease: 'linear' }, 400);
  leaves.add('.leaves .hop', { id: 'Over the numbers', y: [{ to: '-150%', duration: 280, ease: 'out(2)' }, { to: 0, duration: 280, ease: 'in(2)' }] }, 400);
  leaves.add('.leaves .hop', { id: 'Over the Cyrillic', y: [{ to: '-150%', duration: 300, ease: 'out(2)' }, { to: 0, duration: 300, ease: 'in(2)' }] }, 980);
  leaves.add('.leaves .before', { id: 'Typed text leaves', opacity: { from: 1, to: 0 }, duration: 40, ease: 'linear', delay: stagger(620) }, 1980);
  leaves.add('.leaves .after', { id: 'Cat text arrives', opacity: { from: 0, to: 1 }, duration: 40, ease: 'linear', delay: stagger(620) }, 1980);
  leaves.set('.leaves .run', { id: 'Run hides', opacity: 0 }, 2800);
  leaves.set('.leaves .sit', { id: 'Sit shows', opacity: 1 }, 2800);
  return leaves.init();
});
