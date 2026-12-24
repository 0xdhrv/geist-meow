import { animate, onScroll, stagger } from 'animejs';
import { onceMoving } from './scroll';

// The text around the figures. The figures play their own sequences: see how-it-works.ts.

onceMoving(() => {
  animate('.counts .lead > *', {
    id: 'Counting text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.counts .lead', enter: 'end start', leave: '65% start', sync: 0.9 }),
  });
  animate('.judges .lead > *', {
    id: 'Judging text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.judges .lead', enter: 'end start', leave: '65% start', sync: 0.9 }),
  });
  animate('.judges > p', {
    id: 'Judging conclusion', opacity: { from: 0, to: 1 }, y: { from: 32, to: 0 }, duration: 600, ease: 'out(2)',
    autoplay: onScroll({ target: '.map', enter: 'end end', leave: '75% end', sync: 0.9 }),
  });
  animate('.odds-text > *', {
    id: 'Odds text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.odds-text', enter: 'end start', leave: '55% start', sync: 0.9 }),
  });
  animate('.alone > h2', {
    id: 'Leaves alone heading', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)',
    autoplay: onScroll({ target: '.alone', enter: '80% start', leave: '45% start', sync: 0.9 }),
  });
  animate('.alone li', {
    id: 'Leaves alone list', opacity: { from: 0, to: 1 }, x: { from: -32, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(160),
    autoplay: onScroll({ target: '.alone > ul', enter: 'end start', leave: '75% end', sync: 0.9 }),
  });
  animate('.trouble > h2', {
    id: 'Trouble heading', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)',
    autoplay: onScroll({ target: '.trouble', enter: '80% start', leave: '45% start', sync: 0.9 }),
  });
  animate('.trouble li', {
    id: 'Trouble list', opacity: { from: 0, to: 1 }, x: { from: -32, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(160),
    autoplay: onScroll({ target: '.trouble > ul', enter: 'end start', leave: '75% end', sync: 0.9 }),
  });
  // Ends when the section's bottom shows, which every window can scroll to.
  animate('.trouble > ul ~ *', {
    id: 'Trouble ending', opacity: { from: 0, to: 1 }, y: { from: 32, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.trouble', enter: 'end 60%', leave: 'end end', sync: 0.9 }),
  });
});
