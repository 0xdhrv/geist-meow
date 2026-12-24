import { animate, onScroll, stagger } from 'animejs';
import { onceMoving } from './scroll';

onceMoving(() => {
  // Ends with the page: any later and the last scroll position would leave it half faded.
  animate('body > footer > *', {
    id: 'Footer rise', opacity: { from: 0, to: 1 }, y: { from: 32, to: 0 }, duration: 600, ease: 'out(2)', delay: stagger(120),
    autoplay: onScroll({ target: 'body > footer', enter: 'end start', leave: 'end end', sync: 0.9 }),
  });
});
