import { animate, onScroll, stagger } from 'animejs';
import { onceMoving } from './scroll';

// Everything below the hero.

onceMoving(() => {
  animate('.keys-text > *', {
    id: 'Every key text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.keys-text', enter: 'end start', leave: '65% start', sync: 0.9 }),
  });
  // Typed by scrolling. The negative insets keep tails and overhangs from being cut.
  animate('.growth dd', {
    id: 'Meow grows with scroll', clipPath: { from: 'inset(-20% 100% -20% -5%)', to: 'inset(-20% -5% -20% -5%)' }, duration: 600, ease: 'inOut(2)', delay: stagger(200),
    autoplay: onScroll({ target: '.growth', enter: '95% start', leave: '75% end', sync: 0.9 }),
  });

  animate('.board > h2, .board > .lead', {
    id: 'Sounds text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.board', enter: '80% start', leave: '45% start', sync: 0.9 }),
  });
  // ui-button has no box of its own, so what moves is the button in it.
  animate('.pads .pad', {
    id: 'Sound keys rise', opacity: { from: 0, to: 1 }, y: { from: 56, to: 0 }, duration: 300, ease: 'out(3)', delay: stagger(40),
    autoplay: onScroll({ target: '.pads', enter: 'end start', leave: '80% end', sync: 0.9 }),
  });

  animate('.pounce-text > *', {
    id: 'Pounce text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.pounce-text', enter: 'end start', leave: '65% start', sync: 0.9 }),
  });
  animate('.words dd', {
    id: 'Answers land', opacity: { from: 0, to: 1 }, y: { from: -28, to: 0 }, rotate: { from: -4, to: 0 }, duration: 400, ease: 'out(3)', delay: stagger(140),
    autoplay: onScroll({ target: '.words', enter: '95% start', leave: '75% end', sync: 0.9 }),
  });

  animate('.mail > h2, .mail > .lead', {
    id: 'Mail text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.mail', enter: '80% start', leave: '45% start', sync: 0.9 }),
  });
  animate('.letters > :first-child', {
    id: 'Sent letter', opacity: { from: 0, to: 1 }, x: { from: -64, to: 0 }, rotate: { from: -3, to: 0 }, duration: 600, ease: 'out(2)',
    autoplay: onScroll({ target: '.letters', enter: 'end start', leave: '60% start', sync: 0.9 }),
  });
  // From the middle: when the letters are stacked, that is where the second one starts.
  animate('.letters > :last-child', {
    id: 'Received letter', opacity: { from: 0, to: 1 }, x: { from: 64, to: 0 }, rotate: { from: 3, to: 0 }, duration: 600, ease: 'out(2)',
    autoplay: onScroll({ target: '.letters', enter: 'end center', leave: '60% center', sync: 0.9 }),
  });

  animate('.install-text > *', {
    id: 'Install text', opacity: { from: 0, to: 1 }, y: { from: 40, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.install-text', enter: 'end start', leave: '60% start', sync: 0.9 }),
  });
  animate('.code > pre, .code .button', {
    id: 'Install code', opacity: { from: 0, to: 1 }, y: { from: 72, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: '.code', enter: 'end start', leave: '65% start', sync: 0.9 }),
  });
});
