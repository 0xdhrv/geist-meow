import { crunch, purr, say, thock } from './voice';

let ctx: AudioContext | undefined;
let out: GainNode | undefined;
let on = localStorage.getItem('cat-sound') !== 'off';
let speaking: GainNode | undefined;
let purring: { gain: GainNode; timer: number } | undefined;

/** Pitch of the voice: heavier cats are deeper, kittens are higher. */
export const cat = { pitch: 1 };

/** Call from a tap or key press: browsers keep audio silent until one. */
function ready() {
  if (!on || navigator.userActivation?.hasBeenActive === false) return;
  if (!ctx) {
    ctx = new AudioContext({ latencyHint: 'interactive' });
    const limit = new DynamicsCompressorNode(ctx, { threshold: -12, ratio: 8, attack: 0.003, release: 0.12 });
    out = new GainNode(ctx, { gain: 0.6 });
    out.connect(limit).connect(ctx.destination);
  }
  if (ctx.state !== 'running') void ctx.resume();
  return { ctx, out: out! };
}

function hush(node: GainNode, seconds: number) {
  const now = node.context.currentTime;
  node.gain.cancelScheduledValues(now);
  node.gain.setTargetAtTime(0, now, seconds / 4);
  setTimeout(() => node.disconnect(), seconds * 2000);
}

export const isOn = () => on;
export function setOn(value: boolean) {
  on = value;
  localStorage.setItem('cat-sound', on ? 'on' : 'off');
  if (on) return;
  stopPurr();
  void ctx?.suspend();
}

/** One cat, one voice: a new sound cuts off the last. */
export function speak(sound: string, letters?: number) {
  const audio = ready();
  if (!audio) return;
  if (speaking) hush(speaking, 0.05);
  speaking = new GainNode(audio.ctx, { gain: 1 });
  speaking.connect(audio.out);
  say(audio.ctx, speaking, sound, letters, cat.pitch * (0.95 + Math.random() * 0.1));
}

export function key(wide = false) {
  const audio = ready();
  if (audio) thock(audio.ctx, audio.out, wide);
}

export function eat() {
  const audio = ready();
  if (audio) crunch(audio.ctx, audio.out);
}

/** Purr until stopPurr(), one breath at a time. */
export function startPurr() {
  if (purring) return;
  const audio = ready();
  if (!audio) return;
  const gain = new GainNode(audio.ctx, { gain: 1 });
  gain.connect(audio.out);
  const breath = () => purr(audio.ctx, gain, audio.ctx.currentTime + 0.02, 3.4, 1);
  breath();
  purring = { gain, timer: window.setInterval(breath, 3150) };
}

export function stopPurr() {
  if (!purring) return;
  clearInterval(purring.timer);
  hush(purring.gain, 0.5);
  purring = undefined;
}
