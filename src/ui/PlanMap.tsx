// The floor's plan in the corner of a 360: where one stands and which way one looks (the beam turns along with the view),
// and the other places of the floor, each a click away. A click on the plan itself makes it large, and small again.
import { memo, useEffect, useMemo, useState, type CSSProperties, type RefObject } from 'react';
import { media } from '../config';
import type { Floor, Place, RoomView } from '../data/floors';
import { TOUCH } from '../pano/device';
import { apart, planBox, type Viewport } from '../stage/fit';
import { useApp } from '../store';
import { Icon } from './icons';

// the beam: as wide as the view, on a square of 100 by 100 round the place one stands at
export function beam(fov: number) {
  const half = Math.min(80, fov / 2) * Math.PI / 180, x = 49 * Math.sin(half), y = -49 * Math.cos(half);
  return `M0 0L${(-x).toFixed(2)} ${y.toFixed(2)}A49 49 0 0 1 ${x.toFixed(2)} ${y.toFixed(2)}Z`;
}
// on a phone held upright the plan stands a quarter turned, as it does on the page: its right side up
export const isTurned = (floor: Floor, v: Viewport) => planBox(floor, v).turned;

interface Props { floor: Floor; place: Place; view: RoomView; v: Viewport; room: { w: number; h: number }; large: boolean; setLarge: (on: boolean) => void; cone: RefObject<SVGGElement | null> }
export const PlanMap = memo(function PlanMap({ floor, place, view, v, room, large, setLarge, cone }: Props) {
  const [x0, y0, x1, y1] = floor.safe, turned = isTurned(floor, v), pw = x1 - x0, ph = y1 - y0, shape = turned ? ph / pw : pw / ph;
  // (on a computer it grows with the window: a low one keeps most of its view, a large screen can read it)
  const flat = v.phone && !v.upright, long = turned ? room.h : room.w, side = Math.max(Math.min(268, Math.max(170, long * 0.24)), long * 0.16);
  const [mw, mh] = large ? (v.phone ? (v.upright ? [room.w - 24, room.h - 84] : [room.w - 160, room.h - 24]) : [Math.min(Math.max(860, room.w * 0.42), room.w * 0.64), room.h - 100]) : flat ? [176, 100] : v.phone ? [150, 150] : turned ? [side * 0.627, side] : [side, Math.sqrt((side * side * 0.627) / shape)];   // (a floor that is less wide gets a taller map)
  const w = Math.round(Math.min(mw, mh * shape)), h = Math.round(w / shape);
  // (its large picture is fetched once the pointer is on it, or it is made large)
  const [near, setNear] = useState(false), [sharp, setSharp] = useState(''), [over, setOver] = useState<string | null>(null), want = near || large;
  useEffect(() => {
    if (!want) return; let on = true; const src = media(`plan/${floor.id}/map.webp`), i = new Image(); i.src = src;
    i.decode().then(() => { if (on) setSharp(src); }, () => {}); return () => { on = false; };
  }, [want, floor]);
  useEffect(() => setOver(null), [view]);
  // (on the large plan the dots are as large as on the page: those of neighbouring rooms step apart here as well)
  const places = useMemo(() => { const k = w / (turned ? ph : pw), p = floor.places.map((q) => q.at); return large ? apart(p.map(([x, y]) => [x * k, y * k]), 28).map(([x, y]) => [x / k, y / k] as [number, number]) : p; }, [floor, large, w, turned, ph, pw]);
  const at = ([x, y]: [number, number]): CSSProperties => (turned ? { left: `${100 * (y - y0) / ph}%`, top: `${100 * (x1 - x) / pw}%` } : { left: `${100 * (x - x0) / pw}%`, top: `${100 * (y - y0) / ph}%` });
  // the small one on a touch screen is only looked at: its dots are too close to one another for a finger
  const live = large || !(TOUCH || v.phone), picture = turned ? { width: h, height: w } : { width: w, height: h }, marks = large || v.phone ? {} : { '--beam': `${Math.round(side * 0.36)}px`, '--spot': `${Math.max(6, Math.round(side * 0.03))}px` };
  const spot = (p: Place, i: number, main: boolean, where = p.views[i].at) => {
    const name = main ? p.name : `${p.name}, view ${i + 1}`, go = () => { useApp.setState({ room: { floor: floor.id, id: p.id, view: i } }); if (v.phone) setLarge(false); };
    return (
      <button key={p.id + i} className={'spot' + (main ? '' : ' part')} style={at(where)} tabIndex={live ? 0 : -1} aria-label={`${p.no} ${name}: open the 360 view`} onClick={go}
        onPointerEnter={() => setOver(name)} onPointerLeave={() => setOver(null)} onFocus={(e) => { if (e.currentTarget.matches(':focus-visible')) setOver(name); }} onBlur={() => setOver(null)}><span>{main && large ? p.no : ''}</span></button>
    );
  };
  return (
    <div className={'map' + (large ? ' large' : '') + (live ? '' : ' still') + (turned ? ' turned' : '')} style={{ width: w, height: h, left: large && v.phone ? Math.round((room.w - w) / 2) : undefined, ...marks } as CSSProperties} onPointerEnter={(e) => { if (e.pointerType !== 'touch') setNear(true); }}>
      <button className="map-plan" aria-expanded={large} aria-label={large ? `Plan of the ${floor.name.toLowerCase()}: make it small` : `Plan of the ${floor.name.toLowerCase()}: make it large`} onClick={() => setLarge(!large)}>
        <img src={media(`plan/${floor.id}/map-s.webp`)} style={picture} alt="" draggable={false} />
        {sharp && <img className="sharp" src={sharp} style={picture} alt="" draggable={false} />}
      </button>
      <span className="map-over">
        <svg className="beam" viewBox="-50 -50 100 100" style={at(view.at)} aria-hidden="true">
          <defs><radialGradient id="beam" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="49"><stop offset="0" stopColor="#ff9628" /><stop offset="0.35" stopColor="#ff9628" stopOpacity="0.82" /><stop offset="1" stopColor="#ff9628" stopOpacity="0" /></radialGradient></defs>
          <g ref={cone}><path fill="url(#beam)" /></g>
        </svg>
      </span>
      {floor.places.map((p, k) => (p === place ? p.views.map((w, i) => (w === view ? null : spot(p, i, false))) : spot(p, 0, true, places[k])))}
      <i className="here" style={at(view.at)} />
      {over && <span className="map-name">{over}</span>}
      {/* (the sign reaches out over the plan's corner: a click on it counts as one on the plan) */}
      <span className="map-size" aria-hidden="true" onClick={() => setLarge(!large)}><Icon name={large ? 'shrink' : 'full'} size={13} strokeWidth={2.1} /></span>
    </div>
  );
});
