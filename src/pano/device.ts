// A phone or another small device: it gets the 4096 pictures and the smaller films. ?device=small or ?device=large
// in the address sets it, to try.
const ASKED = /[?&]device=(small|large)/.exec(location.search)?.[1];
export const SMALL_DEVICE: boolean = ASKED ? ASKED === 'small'
  : Math.min(screen.width, screen.height) < 700 || /Mobi|Android/i.test(navigator.userAgent)
    || ((navigator as { deviceMemory?: number }).deviceMemory ?? 8) < 4;
export const TOUCH: boolean = matchMedia('(hover: none) and (pointer: coarse)').matches;
