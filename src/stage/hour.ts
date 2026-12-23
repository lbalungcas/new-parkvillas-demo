// The slider's hour while it goes somewhere by itself: to the sun or the moon, a step further with a key, or to the nearest
// of the 24 steps once it is let go.
import { app, useApp } from '../store';
import { hourOf, stepOf } from './frames';

let raf = 0, goal: number | null = null;
export function stopHour() { cancelAnimationFrame(raf); goal = null; }
export function glideHour(to: number, ms = 260) {
  stopHour(); goal = to; const a = app().hour, t0 = performance.now();
  const step = () => { const k = Math.min(1, (performance.now() - t0) / ms), e = 1 - Math.pow(1 - k, 3); if (k >= 1) goal = null; useApp.setState({ hour: k < 1 ? a + (to - a) * e : to }); if (k < 1) raf = requestAnimationFrame(step); };
  step();
}
// Before a move begins (a film and the picture it ends on are told for one hour): the hour is where it was going, and on a step
export function settleHour() {
  const h = hourOf(Math.round(stepOf(goal ?? app().hour))); stopHour(); if (h !== app().hour) useApp.setState({ hour: h });
}
