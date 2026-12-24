import { defineConfig } from 'astro/config';
import editor from '@animatorkit/editor/vite';

/** The Anime.js editor, in `astro dev` only. The Vite plugin saves edits, but
    Astro skips the HTML hook it loads the editor with, so load it here. It has
    to run before any animation is created; page scripts in the head do. */
const animeEditor = {
  name: 'anime-editor',
  hooks: {
    /** @param {any} options */
    'astro:config:setup': ({ command, injectScript, updateConfig }) => {
      if (command !== 'dev') return;
      injectScript('page', `import '@animatorkit/editor';`);
      updateConfig({ vite: { plugins: [editor()] } });
    },
  },
};

export default defineConfig({
  // The public address: canonical link, share image, sitemap and robots.txt use it.
  // It has to be connected to the `geist-meow` Worker as a custom domain.
  site: 'https://geist-meow.dhrv.pw',
  integrations: [animeEditor],
});
