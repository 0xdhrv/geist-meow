// Draws public/og.png, the share image, from the built page: the same cat,
// colours and font. Run `npm run build` first, then `npm run og`.
// Needs Chrome; set CHROME to its path if it is not in the usual place.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, readdir, readFile, rm, stat, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const site = fileURLToPath(new URL('..', import.meta.url));
const chrome = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const width = 1200, height = 630, scale = 2;
const letter = 'Dear hiring manager, I am very detail oriented and work well under pressure.';

if (!existsSync(join(site, 'dist/index.html'))) throw new Error('Run `npm run build` first.');
const page = await readFile(join(site, 'dist/index.html'), 'utf8');
const scene = page.match(/<svg class="scene"[\s\S]*?<\/svg>/)?.[0];
if (!scene) throw new Error('No cat in dist/index.html.');

const inline = [...page.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]);
const sheets = await Promise.all(
  [...page.matchAll(/<link rel="stylesheet" href="([^"]+)"/g)].map((m) => readFile(join(site, 'dist', m[1]), 'utf8')),
);
const font = (await readFile(join(site, 'public/fonts/GeistMeow-Variable.woff2'))).toString('base64');

const html = `<!doctype html><meta charset="utf-8">
<style>${[...sheets, ...inline].join('\n')}</style>
<style>
  @font-face { font-family: "OG Meow"; src: url("data:font/woff2;base64,${font}") format("woff2"); font-weight: 100 900; }
  :root { color-scheme: light; }
  body { width: ${width}px; height: ${height}px; overflow: hidden; position: relative; font-family: "OG Meow"; }
  .letter { position: absolute; left: 56px; right: 56px; top: 48px; font-size: 48px; font-weight: 500; line-height: 1.12; }
  .art { position: absolute; left: 150px; width: 900px; top: 300px; }
</style>
<p class="letter meow">${letter}</p>
<div class="art">${scene}</div>`;

const temp = await mkdtemp(join(tmpdir(), 'geist-meow-og-'));
const out = join(site, 'public/og.png');
try {
  const source = join(temp, 'og.html');
  const shot = join(temp, 'og.png');
  await writeFile(source, html);
  const browser = spawn(chrome, [
    '--headless=new', '--hide-scrollbars', '--no-first-run', '--disable-background-networking',
    `--user-data-dir=${join(temp, 'profile')}`, `--window-size=${width},${height}`,
    `--force-device-scale-factor=${scale}`, '--virtual-time-budget=2000', `--screenshot=${shot}`,
    pathToFileURL(source).href,
  ], { stdio: ['ignore', 'ignore', 'pipe'], timeout: 30_000 });
  let log = '';
  browser.stderr.on('data', (data) => (log += data));
  await new Promise((resolve, reject) => browser.on('error', reject).on('close', resolve));
  if (!(await readdir(temp)).includes('og.png')) throw new Error(`Chrome drew nothing.\n${log}`);
  const png = await readFile(shot);
  const size = [png.readUInt32BE(16), png.readUInt32BE(20)];
  if (size[0] !== width * scale || size[1] !== height * scale) throw new Error(`Wrong size: ${size.join('x')}`);
  await writeFile(out, png);
  console.log(`og.png: ${size.join('x')}, ${Math.round((await stat(out)).size / 1024)} KB`);
} finally {
  await rm(temp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
