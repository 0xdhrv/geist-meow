import { createScope } from 'animejs';

// Motion that follows the scroll position. The page's CSS shows how it ends, so
// without script or with reduced motion everything is simply there.
// Each observer watches an element that its own animation doesn't move.

/** Create scroll animations, unless the visitor prefers less motion. The scope it returns can revert them. */
export const onceMoving = (build: () => void) =>
  createScope({ mediaQueries: { still: '(prefers-reduced-motion: reduce)' } }).add((self) => {
    if (!self!.matches.still) build();
  });
