import { animate, onScroll, stagger } from 'animejs';
import { onceMoving } from './scroll';

// The first deck rises in with the page. The rest follow the scroll. A search
// reverts the scope, so its results are never waiting to be scrolled in.

export const scrolling = onceMoving(() => {
  animate('[data-deck="manners"] > *', {
    id: 'When someone is rude', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="manners"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="care"] > *', {
    id: 'When it is serious', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="care"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="asks"] > *', {
    id: 'When you ask', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="asks"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="shouts"] > *', {
    id: 'When you shout', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="shouts"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="taunts"] > *', {
    id: 'Taunts', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="taunts"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="things"] > *', {
    id: 'Things cats think about', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="things"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="mash"] > *', {
    id: 'The whole cat lies down', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="mash"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('[data-deck="tiny"] > *', {
    id: 'Tiny words', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '[data-deck="tiny"]', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('.symbol-deck > :not(dl)', {
    id: 'Symbols text', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.symbol-deck', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  animate('.symbols dt', {
    id: 'Symbols pop', opacity: { from: 0, to: 1 }, scale: { from: 0.5, to: 1 }, rotate: { from: -20, to: 0 }, duration: 400, ease: 'out(3)', delay: stagger(80),
    autoplay: onScroll({ target: '.symbols', enter: '95% start', leave: '75% end', sync: 0.9 }),
  });
  animate('.sound-deck > *', {
    id: 'Sounds', opacity: { from: 0, to: 1 }, y: { from: 48, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.sound-deck', enter: '88% start', leave: '50% start', sync: 0.9 }),
  });
  // Ends when the section's bottom shows, which every window can scroll to.
  animate('.why > *', {
    id: 'Why the same answer', opacity: { from: 0, to: 1 }, y: { from: 32, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.why', enter: 'end start', leave: 'end end', sync: 0.9 }),
  });
});
