// The tower, always in the evening, and the storeys that light up under the pointer.
import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from 'react';
import { media } from '../config';
import { bandOf, FIRST_VILLA, floorById, floorOfLevel, LAST_VILLA, levelAt, MEZZANINE, outlineOf, sideOf, tagOf, TOWER, type Band, type FloorId } from '../data/floors';
import { app, isDark, useApp, usePick } from '../store';
import { calm, choose, enter, fetchFirst, further, hurry, intro, parts, prepare, raise, refit, towerCam } from '../stage/director';
import { EVENING, LAYER, towerEnd, towerPoint, towerRest, type Viewport } from '../stage/fit';
import { rehearsed } from '../stage/Rehearsal';
import { Icon } from '../ui/icons';
import type { Living } from './living';

// a browser that is here for the first time still prepares its drawing (Rehearsal.tsx): the cover goes once four pictures in
// a row have come in time (after a second and a half in any case)
async function steady() {
  let a = performance.now(); const end = a + 1500;
  for (let n = 0; n < 4 && a < end;) { const t = await new Promise<number>((r) => requestAnimationFrame(r)); n = t - a < 30 ? n + 1 : 0; a = t; }
}

// A floor left by day: its film ends on the tower by day. That picture is put up under the film, and dusk falls over it once
// the tower is back (`noon` goes, .tower-dusk comes up). It is fetched when the slider first rests on such an hour, so that
// unpacking it holds up nothing one can see
function useNoon(img: React.RefObject<HTMLImageElement | null>) {
  const leaving = useApp((s) => s.scene === 'plan' && s.moving === 'leave' && !isDark(s.hour)), [day, setDay] = useState(false), [noon, setNoon] = useState(false);
  useEffect(() => {
    if (day) return; let t = 0;
    const look = () => { clearTimeout(t); const s = app(); if (s.scene === 'plan' && !isDark(s.hour)) t = window.setTimeout(() => setDay(true), s.moving === 'leave' ? 0 : 1200); }, off = useApp.subscribe(look);
    look(); return () => { off(); clearTimeout(t); };
  }, [day]);
  useEffect(() => { let on = day && leaving; if (!on) { setNoon(false); return; } img.current!.decode().then(() => { if (on) setNoon(true); }, () => {}); return () => { on = false; }; }, [day, leaving, img]);
  return { day, noon };
}

export const TowerScene = memo(function TowerScene({ v }: { v: Viewport }) {
  // (gliding: at the opening, and when it draws back after a floor was left. A click counts all the while; what names the storeys waits)
  const { scene, hover, moving, intro: opening, back } = usePick('scene', 'hover', 'moving', 'intro', 'back'), gliding = opening || back, open = scene === 'tower' && !moving;
  const layer = useRef<HTMLDivElement>(null), seen = useApp((s) => s.seen), first = useRef<HTMLImageElement>(null), midday = useRef<HTMLImageElement>(null);
  const [large, setLarge] = useState({ day: false, dusk: false }), { day, noon } = useNoon(midday);
  // the evening picture first; the opening waits for it (ten seconds at most)
  useLayoutEffect(() => {
    parts.tower = layer.current; let on = true;
    (async () => {
      await Promise.race([first.current!.decode().catch(() => {}), new Promise((r) => setTimeout(r, 10000))]); if (!on) return;
      // behind the cover: a storey is lit once
      raise(); useApp.setState({ hover: app().level }); await new Promise((r) => setTimeout(r, 120)); if (!on) return; useApp.setState({ hover: null });
      await Promise.race([rehearsed, new Promise((r) => setTimeout(r, 900))]); await steady(); if (!on) return; useApp.setState({ seen: true }); intro();
    })();
    return () => { on = false; parts.tower = null; };
  }, []);
  // then its sharp copy and the floor most often opened first
  useEffect(() => {
    if (!large.dusk || !open) return;
    // (the storey that is lit by then, if one is: this must not take the place of what the pointer has just asked for)
    const likely = () => { const n = app().hover; prepare(n === null ? 'villa' : floorOfLevel(n)!, n ?? undefined); };
    const t = setTimeout(opening ? fetchFirst : likely, 400), u = opening ? 0 : setTimeout(() => further('tower'), 1500);
    return () => { clearTimeout(t); clearTimeout(u); };
  }, [large.dusk, open, opening]);
  useLayoutEffect(refit, [v, scene]);

  // (unpacked first, off to the side: put up at once, it would hold up the page while it is)
  const put = (e: React.SyntheticEvent<HTMLImageElement>, k: 'day' | 'dusk') => { e.currentTarget.decode().catch(() => {}).then(() => setLarge((l) => ({ ...l, [k]: true }))); };

  const clear = useRef(0), stays = useRef(0), point = useRef<{ clientX: number; clientY: number } | null>(null);
  const pick = useCallback((e: { clientX: number; clientY: number }) => {
    const s = app(); if (s.scene !== 'tower' || s.moving) return null;
    const c = towerCam(); return levelAt(c.x + (e.clientX - v.w / 2) / c.s, c.y + (e.clientY - v.h / 2) / c.s, Math.min(130, 90 / c.s));
  }, [v]);
  const over = (e: React.PointerEvent) => {
    if (e.pointerType === 'touch' || v.phone) return;
    const n = pick(e); clearTimeout(clear.current);
    if (app().intro || app().back) { point.current = { clientX: e.clientX, clientY: e.clientY }; if (n !== null && !stays.current) stays.current = window.setTimeout(() => { stays.current = 0; if (point.current && pick(point.current) !== null) hurry(); }, 160); return; }          // (lit once the tower stands still; a pointer that only passes over it changes nothing)
    if (n !== null) { if (n !== app().hover) { useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); } }
    else if (app().hover !== null) clear.current = window.setTimeout(() => useApp.setState({ hover: null }), 260);
  };
  useEffect(() => { if (gliding || !point.current) return; const n = pick(point.current); point.current = null; if (n !== null) { useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); } }, [gliding, pick]);
  const away = () => { if (v.phone) return; point.current = null; clearTimeout(clear.current); if (app().hover !== null) clear.current = window.setTimeout(() => useApp.setState({ hover: null }), 260); };
  // (a phone's storeys are finer than a finger: there a tap chooses one, and the card opens it)
  const click = (e: React.MouseEvent) => { const n = pick(e); if (n === null) return; if (v.phone) choose(n); else enter(floorOfLevel(n)!, n); };
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const s = app(); if (s.scene !== 'tower' || s.moving || s.booking || s.room) return;
      const all = TOWER.floors.map((f) => f.n).filter((n) => floorOfLevel(n)).sort((a, b) => a - b);
      if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
        hurry(); const i = s.hover === null ? all.indexOf(s.level) : all.indexOf(s.hover) + (e.key === 'ArrowUp' ? 1 : -1), n = all[Math.max(0, Math.min(all.length - 1, i))];
        useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); e.preventDefault();
      }
      if (e.key === 'Enter' && s.hover !== null && (document.activeElement === document.body || !document.activeElement)) enter(floorOfLevel(s.hover)!, s.hover);
      if (e.key === 'Escape') useApp.setState({ hover: null });
    };
    window.addEventListener('keydown', key); return () => window.removeEventListener('keydown', key);
  }, []);

  const lit = scene === 'tower' ? hover : null, band = lit !== null ? bandOf(lit) : null, end = towerEnd(v);
  return (
    <div className={'tower-scene' + (open ? ' live' : '') + (lit !== null ? ' choosing' : '')} onPointerMove={over} onPointerDown={() => hurry()} onPointerLeave={away} onClick={click}>
      <div className="tower-layer" ref={layer} style={{ width: TOWER.w * LAYER, height: TOWER.h * LAYER, '--layer': LAYER } as CSSProperties}>
        <img ref={midday} src={day ? media('tower/day-s.webp') : undefined} alt="" decoding="async" draggable={false} />
        <img className={large.day ? 'in' : 'late'} src={day ? media('tower/day-l.webp') : undefined} decoding="async" onLoad={(e) => put(e, 'day')} alt="" draggable={false} />
        <div className={'tower-dusk' + (noon ? ' noon' : '')}>
          <img ref={first} src={media('tower/dusk-s.webp')} fetchPriority="high" alt="Park Villas from above, Makati" draggable={false} />
          <img className={large.dusk ? 'in' : 'late'} src={seen ? media(`tower/dusk-${EVENING}.webp`) : undefined} decoding="async" onLoad={(e) => put(e, 'dusk')} alt="" draggable={false} />
        </div>
        {!calm && <Alive v={v} ready={large.dusk} />}
        <svg className="tower-bands" viewBox={`0 0 ${TOWER.w} ${TOWER.h}`} aria-hidden="true">
          <defs><filter id="glow" x="-40%" y="-300%" width="180%" height="700%" colorInterpolationFilters="sRGB"><feGaussianBlur stdDeviation="10" /></filter></defs>
          {/* the rest of the picture steps back while a storey is lit */}
          <path className="shade" d={`M0 0H${TOWER.w}V${TOWER.h}H0Z` + (band ? line(outlineOf(band)) + 'Z' : '')} fillRule="evenodd" />
          {band && <Lit key={band.n >= FIRST_VILLA ? 'v' : band.n} band={band} />}
        </svg>
      </div>
      {end !== null && <i className="tower-end" style={v.upright ? { left: 0, right: 0, top: end - 130, bottom: 0 } : { top: 0, bottom: 0, left: end - 150, right: 0 }} />}
      {open && !v.phone && <Zones v={v} dim={lit !== null} wait={gliding} keep={() => clearTimeout(clear.current)} />}
      {lit !== null && !moving && !gliding && !v.phone && <FloorCard v={v} n={lit} keep={() => clearTimeout(clear.current)} />}
    </div>
  );
});

// the clouds, the cars and the lamps of the picture (living.ts), while the tower is what one looks at
function Alive({ v, ready }: { v: Viewport; ready: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null), [it, setIt] = useState<Living | null>(null);
  // (made ready while the page opens; its pictures are fetched and put up once the tower stands still)
  const on = useApp((s) => s.scene === 'tower' && !s.moving && !s.intro && !s.back) && ready, hold = useApp((s) => s.booking);
  useEffect(() => {
    let l: Living | null = null, gone = false;
    import('./living').then((m) => m.living(canvas.current!, EVENING)).then((q) => { if (gone) q?.stop(); else { l = q; setIt(q); } }, () => {});
    return () => { gone = true; l?.stop(); setIt(null); };
  }, []);
  useEffect(() => { it?.size(TOWER.w * towerRest(v).s * window.devicePixelRatio); }, [it, v]);
  useEffect(() => { it?.set(on, hold); }, [it, on, hold]);
  return <canvas className="tower-living" ref={canvas} aria-hidden="true" />;
}

const line = (p: [number, number][]) => 'M' + p.map((q) => `${+q[0].toFixed(1)} ${+q[1].toFixed(1)}`).join('L');

// a storey lit warm, along its own edges; a villa's with a bracket at either end
function Lit({ band: b }: { band: Band }) {
  const p = outlineOf(b), d = line(p) + 'Z', m = p.length / 2, g = 9;
  const ends = b.shape ? '' : [[p[0], p[p.length - 1], -1], [p[m - 1], p[m], 1]].map(([a, c, s]) => { const [ax, ay] = a as number[], [cx, cy] = c as number[], k = s as number; return `M${ax + k * 2} ${ay}L${ax + k * g} ${ay}L${cx + k * g} ${cy}L${cx + k * 2} ${cy}`; }).join('');
  return <g className="lit"><path className="spill" d={d} filter="url(#glow)" /><path className="fill" d={d} /><path className="corners" d={ends} /></g>;
}

// Quiet names beside the tower for what can be opened. The storeys below the villas lie closer to one another than names can: those
// stand in a column of their own, each joined to its storey by a fine line
const BELOW = [5, 4, 3, 2, MEZZANINE.n, 1], APART = 33;
function Zones({ v, dim, wait, keep }: { v: Viewport; dim: boolean; wait: boolean; keep: () => void }) {
  const c = towerRest(v), top = outlineOf(bandOf(LAST_VILLA))[0][1], bot = outlineOf(bandOf(FIRST_VILLA)).at(-1)![1], x = TOWER.x0 - 26;
  const [bx, y0] = towerPoint(c, v, [x, top]), [, y1] = towerPoint(c, v, [x, bot]);
  const ends = BELOW.map((n) => { const [x, y] = sideOf(bandOf(n), 'left'); return towerPoint(c, v, [x - 9, y]); });
  // (as high up as their storeys; on a very wide screen the tower's foot is below the edge: there they wait above it)
  const last = Math.min(v.h - 27, (ends[0][1] + ends[5][1] + APART * 5) / 2), at = (i: number) => last - APART * (5 - i), edge = Math.min(...ends.map((e) => e[0])) - 46;
  // (the pointer on a name is not on the tower: its storey is lit from here, and stays so while it is there)
  const go = (n: number, f: FloorId) => ({ 'data-to': f, onPointerMove: (e: React.PointerEvent) => { e.stopPropagation(); if (e.pointerType === 'touch') return; keep(); if (app().hover !== n) { useApp.setState({ hover: n }); prepare(f, n); } }, onClick: (e: React.MouseEvent) => { e.stopPropagation(); enter(f, n); } });
  return (
    <div className={'zones' + (dim ? ' dim' : '') + (wait ? ' wait' : '')}>
      <i className="reach" style={{ left: bx, top: y0, height: y1 - y0 }} />
      <button style={{ left: bx, top: (y0 + y1) / 2 }} {...go(app().level, 'villa')}><b>Sky villas</b><small>Levels {FIRST_VILLA}–{LAST_VILLA}</small></button>
      <svg className="ways" width={v.w} height={v.h} aria-hidden="true"><path d={ends.map(([x, y], i) => `M${edge} ${at(i)}h9L${x - 7} ${y}H${x}`).join('')} /></svg>
      {BELOW.map((n, i) => {
        const id = floorOfLevel(n), f = id && floorById(id), style = { left: edge, top: at(i) };
        return f ? <button key={n} className="low" style={style} {...go(n, f.id)}><b>{f.name}</b>{f.level && <small>{f.level}</small>}</button> : <span key={n} className="low" style={style}>{MEZZANINE.name}</span>;
      })}
    </div>
  );
}

// the card beside a lit storey, joined to it by a fine line
function FloorCard({ v, n, keep }: { v: Viewport; n: number; keep: () => void }) {
  const f = floorById(floorOfLevel(n)!), b = bandOf(n), c = towerCam();
  const W = 268, H = 236, [ex, ey] = sideOf(b, 'right'), p = towerPoint(c, v, [ex + (b.shape ? 6 : 16), ey]);
  const left = Math.min(v.w - W - 24, p[0] + 92), top = Math.max(96, Math.min(v.h - H - 28, p[1] - H * 0.62)), ay = Math.max(top + 24, Math.min(top + H - 24, p[1])), mx = p[0] + 44;
  const line = useMemo(() => { const d = ay - p[1], r = Math.min(9, Math.abs(d) / 2), s = Math.sign(d); return Math.abs(d) < 1 ? `M${p[0]} ${p[1]}H${left}` : `M${p[0]} ${p[1]}H${mx - r}q${r} 0 ${r} ${r * s}V${ay - r * s}q0 ${r * s} ${r} ${r * s}H${left}`; }, [p[0], p[1], ay, left, mx]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <svg className="leader" width={v.w} height={v.h} aria-hidden="true"><path d={line} /><circle cx={p[0]} cy={p[1]} r={4} /></svg>
      <button className="floor-card" key={f.id} style={{ left, top, width: W, height: H }} onPointerMove={(e) => { e.stopPropagation(); keep(); }} onClick={(e) => { e.stopPropagation(); enter(f.id, n); }}>
        <img src={media(`plan/${f.id}/mini.webp`)} alt="" draggable={false} />
        <span className="floor-card-text"><small>{tagOf(f, n)}</small><b>{f.card}</b><em>{f.line}</em></span>
        <span className="round"><Icon name="arrow" size={16} /></span>
      </button>
    </>
  );
}
