// The time of day: drag from the sun to the moon. It rests on one of the 24 steps the plans were rendered in.
import { useCallback, useEffect, useRef, useState } from 'react';
import { HOURS } from '../config';
import { hourOf, stepOf } from '../stage/frames';
import { app, clock, useApp } from '../store';
import { Icon } from './icons';

export function DayNight() {
  const hour = useApp((s) => s.hour), menu = useApp((s) => s.menu), moving = useApp((s) => s.moving);
  const track = useRef<HTMLDivElement>(null), [held, setHeld] = useState(false), glide = useRef(0);
  const t = (hour - HOURS.from) / (HOURS.to - HOURS.from);
  const to = useCallback((h: number, ms = 260) => {
    cancelAnimationFrame(glide.current); const a = app().hour, t0 = performance.now();
    const step = () => { const k = Math.min(1, (performance.now() - t0) / ms), e = 1 - Math.pow(1 - k, 3); useApp.setState({ hour: k < 1 ? a + (h - a) * e : h }); if (k < 1) glide.current = requestAnimationFrame(step); };
    step();
  }, []);
  useEffect(() => () => cancelAnimationFrame(glide.current), []);
  useEffect(() => { if (moving) { cancelAnimationFrame(glide.current); setHeld(false); } }, [moving]);   // (a film is told for one hour)
  const at = (x: number) => { const r = track.current!.getBoundingClientRect(); return HOURS.from + (HOURS.to - HOURS.from) * Math.max(0, Math.min(1, (x - r.left) / r.width)); };
  const near = (h: number) => hourOf(Math.round(stepOf(h)));
  const down = (e: React.PointerEvent) => { if (e.button) return; e.currentTarget.setPointerCapture(e.pointerId); setHeld(true); to(at(e.clientX), 180); };
  const move = (e: React.PointerEvent) => { if (!held) return; cancelAnimationFrame(glide.current); useApp.setState({ hour: at(e.clientX) }); };
  const up = (e: React.PointerEvent) => { if (!held) return; setHeld(false); to(near(at(e.clientX)), 160); };
  const key = (e: React.KeyboardEvent) => {
    const d = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 4, PageDown: -4 }[e.key];
    if (d) { to(hourOf(Math.max(0, Math.min(HOURS.steps - 1, Math.round(stepOf(app().hour)) + d)))); e.preventDefault(); e.stopPropagation(); }
    if (e.key === 'Home') to(HOURS.from); if (e.key === 'End') to(HOURS.to);
  };
  const off = menu || moving !== null;
  return (
    <div className={'daynight' + (off ? ' off' : '') + (held ? ' held' : '')} aria-hidden={off}>
      <b className="time" aria-hidden="true">{clock(hour)}</b>
      <button className="end" tabIndex={off ? -1 : 0} aria-label="Afternoon" onClick={() => to(HOURS.from, 1600)}><Icon name="sun" size={17} /></button>
      <div className="track" ref={track} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
        <i /><div className="thumb" role="slider" tabIndex={off ? -1 : 0} aria-label="Time of day" aria-valuemin={0} aria-valuemax={HOURS.steps - 1} aria-valuenow={Math.round(stepOf(hour))} aria-valuetext={clock(hour)} onKeyDown={key} style={{ left: `${t * 100}%` }}><span>{clock(hour)}</span></div>
      </div>
      <button className="end" tabIndex={off ? -1 : 0} aria-label="Evening" onClick={() => to(HOURS.to, 1600)}><Icon name="moon" size={16} /></button>
    </div>
  );
}
