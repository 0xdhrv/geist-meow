// The cat's voice, synthesized: a buzzing source through three moving formants,
// the way a real meow is a mouth opening and closing. No recordings.
// Everything takes a BaseAudioContext, so it can also be rendered offline.

/** [time 0-1, value] pairs. */
type Curve = [number, number][];
interface Meow {
  seconds: number; // Length for a four letter word.
  stretch: number; // Extra seconds for each letter after that.
  hz: Curve; // Pitch.
  mouth: Curve; // 0 closed, 1 wide open.
  level?: number;
  trill?: number; // Rolls per second: the "rr" in mrrp.
  trillFor?: number; // Share of the sound that is rolled.
  breath?: number; // Air mixed into the voice.
  smile?: number; // Above 1 for "ee", below 1 for "ow".
}

const MEOWS: Record<string, Meow> = {
  'me(o)w': { seconds: 0.52, stretch: 0.07, hz: [[0, 430], [0.28, 760], [0.6, 660], [1, 390]], mouth: [[0, 0.05], [0.3, 0.9], [0.65, 1], [1, 0.1]] },
  'me(e)w': { seconds: 0.36, stretch: 0.05, hz: [[0, 760], [0.35, 1080], [1, 820]], mouth: [[0, 0.05], [0.3, 0.6], [1, 0.1]], smile: 1.3 },
  'mre(o)w': { seconds: 0.62, stretch: 0.07, hz: [[0, 330], [0.3, 420], [0.52, 800], [1, 400]], mouth: [[0, 0.02], [0.3, 0.15], [0.6, 1], [1, 0.1]], trill: 27, trillFor: 0.36, level: 1.35 },
  'mr(r)p': { seconds: 0.25, stretch: 0.035, hz: [[0, 380], [0.6, 560], [1, 900]], mouth: [[0, 0.02], [0.8, 0.3], [1, 0.05]], trill: 30, trillFor: 0.85, level: 2.6 },
  'nya(a)n': { seconds: 0.55, stretch: 0.08, hz: [[0, 620], [0.2, 900], [0.7, 880], [1, 700]], mouth: [[0, 0.1], [0.2, 0.95], [0.75, 0.9], [1, 0.05]], smile: 1.2, level: 1.6 },
  'me(i)w': { seconds: 0.42, stretch: 0.06, hz: [[0, 560], [0.4, 980], [1, 560]], mouth: [[0, 0.05], [0.4, 0.5], [1, 0.1]], smile: 1.45, level: 1.1 },
  'mrro(o)w': { seconds: 0.7, stretch: 0.08, hz: [[0, 250], [0.35, 330], [0.6, 560], [1, 270]], mouth: [[0, 0.02], [0.4, 0.3], [0.65, 0.9], [1, 0.1]], trill: 24, trillFor: 0.45, smile: 0.8, breath: 0.1, level: 1.35 },
  'pr(r)t': { seconds: 0.2, stretch: 0.03, hz: [[0, 480], [0.7, 780], [1, 700]], mouth: [[0, 0.1], [0.6, 0.4], [1, 0.02]], trill: 34, trillFor: 1, level: 3 },
  'mia(o)w': { seconds: 0.68, stretch: 0.08, hz: [[0, 480], [0.22, 960], [0.5, 760], [0.7, 700], [1, 360]], mouth: [[0, 0.05], [0.25, 0.5], [0.55, 1], [1, 0.08]], smile: 1.15 },
  'yo(w)l': { seconds: 1.1, stretch: 0.12, hz: [[0, 330], [0.3, 600], [0.45, 540], [0.7, 680], [1, 280]], mouth: [[0, 0.2], [0.3, 1], [0.75, 0.8], [1, 0.1]], smile: 0.75, breath: 0.12 },
};

const noises = new WeakMap<BaseAudioContext, AudioBuffer>();
function noise(ctx: BaseAudioContext) {
  let buffer = noises.get(ctx);
  if (!buffer) {
    buffer = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    noises.set(ctx, buffer);
  }
  const source = ctx.createBufferSource();
  source.buffer = buffer;
  source.loop = true;
  return source;
}

function gain(ctx: BaseAudioContext, value: number, to: AudioNode | AudioParam) {
  const node = ctx.createGain();
  node.gain.value = value;
  if (to instanceof AudioParam) node.connect(to);
  else node.connect(to);
  return node;
}

function filter(ctx: BaseAudioContext, type: BiquadFilterType, hz: number, q: number, to: AudioNode) {
  const node = ctx.createBiquadFilter();
  node.type = type;
  node.frequency.value = hz;
  node.Q.value = q;
  node.connect(to);
  return node;
}

/** A soft swell that always starts and ends in silence, so nothing clicks. */
function swell(param: AudioParam, at: number, length: number, peak: number, attack = 0.03, release = length * 0.45) {
  param.setValueAtTime(0, at);
  param.linearRampToValueAtTime(peak, at + attack);
  param.setValueAtTime(peak, Math.max(at + attack, at + length - release));
  param.linearRampToValueAtTime(0, at + length);
}

function trace(param: AudioParam, curve: Curve, at: number, length: number, map = (v: number) => v) {
  curve.forEach(([t, v], i) => {
    if (i) param.linearRampToValueAtTime(map(v), at + t * length);
    else param.setValueAtTime(map(v), at);
  });
}

function meow(ctx: BaseAudioContext, out: AudioNode, at: number, m: Meow, letters: number, pitch: number) {
  const length = m.seconds + m.stretch * Math.max(0, Math.min(letters, 14) - 4);
  const smile = m.smile ?? 1;
  const body = gain(ctx, 0, out);
  swell(body.gain, at, length, (m.level ?? 1) * 1.5);
  const rolled = gain(ctx, 1, body);

  const mouth = gain(ctx, 1, rolled);
  // Closed lips let only the hum through; opening them lifts each formant.
  const formants: [number, number, number, number][] = [[620, 1350, 4, 1], [1500 * smile, 2500 * smile, 6, 0.55], [3300, 4300, 7, 0.22]];
  const throat = ctx.createGain();
  throat.connect(filter(ctx, 'lowpass', 700, 0.5, gain(ctx, 0.35, mouth)));
  for (const [closed, open, q, level] of formants) {
    const loud = gain(ctx, 0, mouth);
    const band = filter(ctx, 'bandpass', closed, q, loud);
    trace(band.frequency, m.mouth, at, length, (v) => closed + (open - closed) * v);
    trace(loud.gain, m.mouth, at, length, (v) => level * (0.1 + 1.5 * v));
    throat.connect(band);
  }

  const buzz = ctx.createOscillator();
  buzz.type = 'sawtooth';
  trace(buzz.frequency, m.hz, at, length, (hz) => hz * pitch);
  buzz.connect(gain(ctx, 0.5, throat));

  // No throat is steady: a slow wobble, deeper towards the end.
  const wobble = ctx.createOscillator();
  wobble.frequency.value = 6.5;
  const depth = gain(ctx, 0, buzz.detune);
  depth.gain.setValueAtTime(4, at);
  depth.gain.linearRampToValueAtTime(32, at + length);
  wobble.connect(depth);

  const air = noise(ctx);
  air.connect(gain(ctx, m.breath ?? 0.05, throat));

  const sources: AudioScheduledSourceNode[] = [buzz, wobble, air];
  if (m.trill) {
    const roll = ctx.createOscillator();
    roll.frequency.value = m.trill;
    const amount = gain(ctx, 0.48, rolled.gain);
    rolled.gain.setValueAtTime(0.52, at);
    const end = at + length * (m.trillFor ?? 1);
    amount.gain.setValueAtTime(0.48, end - 0.04);
    amount.gain.linearRampToValueAtTime(0, end);
    rolled.gain.setValueAtTime(0.52, end - 0.04);
    rolled.gain.linearRampToValueAtTime(1, end);
    roll.connect(amount);
    sources.push(roll);
  }
  for (const s of sources) { s.start(at); s.stop(at + length + 0.02); }
  return length;
}

/** A shaped puff of air. */
function puff(ctx: BaseAudioContext, out: AudioNode, at: number, length: number, type: BiquadFilterType, from: number, to: number, q: number, level: number, attack = 0.01) {
  const loud = gain(ctx, 0, out);
  swell(loud.gain, at, length, level, attack, length - attack);
  const shape = filter(ctx, type, from, q, loud);
  shape.frequency.setValueAtTime(from, at);
  shape.frequency.linearRampToValueAtTime(to, at + length);
  const air = noise(ctx);
  air.connect(shape);
  air.start(at, Math.random());
  air.stop(at + length + 0.02);
}

/** A short tone that slides. */
function blip(ctx: BaseAudioContext, out: AudioNode, at: number, length: number, from: number, to: number, level: number, type: OscillatorType = 'sine') {
  const loud = gain(ctx, 0, out);
  swell(loud.gain, at, length, level, 0.004, length * 0.8);
  const tone = ctx.createOscillator();
  tone.type = type;
  tone.frequency.setValueAtTime(from, at);
  tone.frequency.exponentialRampToValueAtTime(to, at + length);
  tone.connect(loud);
  tone.start(at);
  tone.stop(at + length + 0.02);
}

/** Purring is about 26 small thumps a second, louder breathing out than in. */
export function purr(ctx: BaseAudioContext, out: AudioNode, at: number, length: number, level = 1) {
  const body = gain(ctx, 0, out);
  swell(body.gain, at, length, level, Math.min(0.12, length / 4), Math.min(0.3, length / 3));
  const chest = filter(ctx, 'lowpass', 520, 0.8, body);
  let t = at, i = 0;
  while (t < at + length) {
    const breathingOut = ((t - at) % 1.7) < 0.95;
    const strength = (breathingOut ? 1 : 0.55) * (0.85 + 0.15 * Math.sin(i * 2.4));
    blip(ctx, chest, t, 0.034, breathingOut ? 190 : 230, 85, 0.75 * strength, 'triangle');
    puff(ctx, chest, t, 0.03, 'bandpass', 420, 260, 1.2, 0.8 * strength, 0.004);
    t += 1 / (breathingOut ? 26 : 23.5);
    i++;
  }
  return length;
}

/** Say one of the font's sounds, like "me(o)w". Returns its length in seconds. */
export function say(ctx: BaseAudioContext, out: AudioNode, sound: string, letters = 4, pitch = 1, at = ctx.currentTime) {
  const extra = Math.max(0, Math.min(letters, 14) - 4);
  switch (sound) {
    case 'pu(r)r':
      return purr(ctx, out, at, 0.7 + extra * 0.12, 0.8);
    case 'bl(e)p':
      blip(ctx, out, at, 0.09, 260 * pitch, 720 * pitch, 0.35);
      puff(ctx, out, at + 0.05, 0.05, 'bandpass', 1400, 900, 2, 0.35);
      return 0.12;
    case 'ml(e)m':
      for (const t of [0, 0.17]) {
        puff(ctx, out, at + t, 0.1, 'bandpass', 700, 1900, 2.5, 0.5, 0.03);
        blip(ctx, out, at + t + 0.07, 0.05, 420 * pitch, 240 * pitch, 0.25);
      }
      return 0.3;
    case 'hs(s)s': {
      const length = 0.45 + extra * 0.07;
      puff(ctx, out, at, length, 'highpass', 3200, 2400, 0.7, 0.22, 0.02);
      puff(ctx, out, at, length, 'bandpass', 5200, 3600, 1.5, 0.3, 0.02);
      return length;
    }
    case 'ek(ek)k': {
      const chirps = 4 + Math.ceil(extra / 2);
      for (let i = 0; i < chirps; i++) {
        blip(ctx, out, at + i * 0.075, 0.045, 1250 * pitch, 850 * pitch, 0.3, 'square');
        puff(ctx, out, at + i * 0.075, 0.025, 'bandpass', 2600, 2000, 3, 0.4, 0.002);
      }
      return chirps * 0.075;
    }
    case 'zz(z)z':
      puff(ctx, out, at, 0.55, 'bandpass', 260, 420, 2, 0.8, 0.3);
      purr(ctx, out, at + 0.05, 0.5, 0.3);
      puff(ctx, out, at + 0.7, 0.5, 'bandpass', 1500, 700, 2.5, 0.22, 0.12);
      return 1.2;
    default:
      return meow(ctx, out, at, MEOWS[sound] ?? MEOWS['me(o)w']!, letters, pitch);
  }
}

/** A soft key landing. */
export function thock(ctx: BaseAudioContext, out: AudioNode, wide = false, at = ctx.currentTime) {
  const pitch = 0.92 + Math.random() * 0.16;
  puff(ctx, out, at, 0.018, 'bandpass', 2600 * pitch, 1800, 1.2, 0.16, 0.001);
  blip(ctx, out, at, 0.06, (wide ? 150 : 210) * pitch, wide ? 75 : 110, 0.3);
}

export function crunch(ctx: BaseAudioContext, out: AudioNode, at = ctx.currentTime) {
  for (const t of [0, 0.13, 0.27]) puff(ctx, out, at + t, 0.07, 'bandpass', 1900 + Math.random() * 900, 900, 1.6, 0.5, 0.002);
}
