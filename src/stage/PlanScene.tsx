// A floor seen from straight above with its storeys lifted away: the picture for the hour on the slider, and a
// numbered dot where each 360 was taken.
import { memo, useEffect, useLayoutEffect, useMemo, useRef } from 'react';
import { media } from '../config';
import { floorById, PLAN_H, PLAN_W, type Floor, type Place } from '../data/floors';
import { TOUCH } from '../pano/device';
import { app, isDark, useApp, usePick } from '../store';
import { Icon } from '../ui/icons';
import { parts, settleIn } from './director';
import { apart, asideOf, clear, floats, labels, onScreen, planBox, type Box, type Viewport } from './fit';
import { PlanPainter } from './frames';
import { AROUND } from './soft';

export const PlanScene = memo(function PlanScene({ v }: { v: Viewport }) {
  const { floor, scene, moving, menu, shift, level } = usePick('floor', 'scene', 'moving', 'menu', 'shift', 'level'), dark = useApp((s) => isDark(s.hour));
  const f = floorById(floor), box = useMemo(() => planBox(f, v), [f, v]);
  const layer = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null), painter = useRef<PlanPainter | null>(null);
  useLayoutEffect(() => { const p = new PlanPainter(canvas.current!); painter.current = p; parts.painter = p; parts.plan = layer.current; return () => { p.dispose(); parts.painter = null; parts.plan = null; }; }, []);
  useLayoutEffect(() => { painter.current?.size(PLAN_W * box.s); }, [box]);
  // the hour goes straight from the slider to the picture, past React
  useEffect(() => {
    const draw = () => { const s = app(); if (s.scene === 'plan' && !s.moving) painter.current?.draw(s.floor, s.hour); };
    draw(); return useApp.subscribe((s, p) => { if (s.hour !== p.hour) draw(); });
  }, [floor, scene]);

  const on = scene === 'plan' && !moving;
  useEffect(() => { if (!on) return; const t = setTimeout(() => settleIn(floor), 450); return () => clearTimeout(t); }, [on, floor, level, dark, box.turned]);
  useEffect(() => { if (on) useApp.setState({ shift: menu ? asideOf(f, v) : 0 }); }, [on, menu, f, v]);   // (while a film plays the director sees to it)
  const loose = floats(box, v) || shift > 0, aside = { transform: `translate3d(${-shift}px, 0, 0)`, transition: on ? undefined : 'none' };
  // turned a quarter, the picture's right side goes to the top
  const css = box.turned ? `translate3d(${box.x}px, ${box.y + PLAN_W * box.s}px, 0) rotate(-90deg)` : `translate3d(${box.x}px, ${box.y}px, 0)`;
  return (
    <>
      <div className="plan-layer" ref={layer} style={{ opacity: 0 }}>
        <div className="plan-shift" style={aside}>{loose && (scene === 'plan' || moving) && <Beyond width={PLAN_W * box.s} css={css} />}<canvas ref={canvas} className={loose ? 'loose' : ''} style={{ width: PLAN_W * box.s, height: PLAN_H * box.s, transform: css }} aria-label={`${f.name}, seen from above`} role="img" /></div>
      </div>
      {on && <div className="plan-shift" style={{ ...aside, pointerEvents: 'none', zIndex: 1 }}><Dots key={floor} floor={f} box={box} v={v} /></div>}
    </>
  );
});
// what the picture does not cover, on a small canvas the painter keeps to the hour (soft.ts)
function Beyond({ width: w, css }: { width: number; css: string }) {
  const canvas = useRef<HTMLCanvasElement>(null), h = (w * PLAN_H) / PLAN_W;
  useLayoutEffect(() => { const p = parts.painter; if (p) p.around = canvas.current; return () => { if (p) p.around = null; }; }, []);
  return <canvas className="beyond" ref={canvas} width={AROUND.w} height={AROUND.h} aria-hidden="true" style={{ width: 3 * w, height: 3 * h, transform: `${css} translate(${-w}px, ${-h}px)` }} />;
}

const DOT = 34;
const Dots = memo(function Dots({ floor, box, v }: { floor: Floor; box: Box; v: Viewport }) {
  const dot = useApp((s) => s.dot), at = useMemo(() => apart(floor.places.map((p) => clear(onScreen(box, p.at), v)), v.phone ? 31 : 38), [floor, box, v]);
  const names = useMemo(() => (v.phone ? [] : labels(floor.named.map((r) => r.name), floor.named.map((r) => onScreen(box, r.at)), at)), [floor, box, v, at]);
  const open = (p: Place) => useApp.setState({ room: { floor: floor.id, id: p.id, view: 0 }, dot: null });
  const over = floor.places.findIndex((p) => p.id === dot);
  return (
    <div className="dots">
      {names.map((r) => <span key={r.name} className="room-name" style={{ left: r.at[0], top: r.at[1] }}>{r.name}</span>)}
      {floor.places.map((p, i) => (
        <button key={p.id} className={'dot' + (dot === p.id ? ' on' : '')} style={{ left: at[i][0], top: at[i][1], animationDelay: `${60 + i * 22}ms` }} aria-label={`${p.no} ${p.name}: open the 360 view`}
          onPointerEnter={(e) => { if (e.pointerType !== 'touch') useApp.setState({ dot: p.id }); }} onPointerLeave={() => { if (app().dot === p.id) useApp.setState({ dot: null }); }}
          onFocus={(e) => { if (e.currentTarget.matches(':focus-visible')) useApp.setState({ dot: p.id }); }} onBlur={() => { if (app().dot === p.id) useApp.setState({ dot: null }); }} onClick={() => open(p)}><span>{p.no}</span></button>
      ))}
      {over >= 0 && !TOUCH && !v.phone && <DotCard p={floor.places[over]} at={at[over]} v={v} />}
    </div>
  );
});

// what a dot opens: its picture, its name and what it is
function DotCard({ p, at, v }: { p: Place; at: [number, number]; v: Viewport }) {
  const W = 250, H = 232, right = at[0] + DOT / 2 + 14 + W < v.w - 16, left = right ? at[0] + DOT / 2 + 14 : at[0] - DOT / 2 - 14 - W, top = Math.max(78, Math.min(v.h - H - 20, at[1] - H / 2));
  return (
    <div className={'dot-card' + (right ? '' : ' flip')} style={{ left, top, width: W, height: H }}>
      <img src={media(`thumbs/${p.thumb}`)} alt="" />
      <b><i>{p.no}</i>{p.name}</b><span>{p.sub}</span>
      <small><Icon name="full" size={11} strokeWidth={2} />360° · Click to step inside</small>
    </div>
  );
}
