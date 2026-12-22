// The tower: its picture by day and at dusk, and the storeys that light up under the pointer.
import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from 'react';
import { MEDIA } from '../config';
import { bandOf, dotOf, FIRST_VILLA, floorById, floorOfLevel, LAST_VILLA, levelAt, outlineOf, sideOf, SIGNATURE, TOWER, type Band, type FloorId } from '../data/floors';
import { app, eveningOf, useApp, usePick } from '../store';
import { calm, enter, fetchFirst, further, hurry, intro, parts, prepare, raise, refit, towerCam } from '../stage/director';
import { EVENING, LAYER, towerArrival, towerPoint, towerRest, type Viewport } from '../stage/fit';
import { rehearsed } from '../stage/Rehearsal';
import { Icon } from '../ui/icons';
import type { Living } from './living';

// a browser that is here for the first time still prepares its drawing (Rehearsal.tsx): the cover goes once four pictures in
// a row have come in time (after a second and a half in any case)
async function steady() {
  let a = performance.now(); const end = a + 1500;
  for (let n = 0; n < 4 && a < end;) { const t = await new Promise<number>((r) => requestAnimationFrame(r)); n = t - a < 30 ? n + 1 : 0; a = t; }
}

// how far the evening has come up on the picture. While a floor is open and its slider moves the tower is out of sight: it
// takes the new hour when the slider rests, or as soon as something moves
function useEvening() {
  const [e, set] = useState(() => eveningOf(app().hour));
  useEffect(() => {
    let t = 0; const now = () => { clearTimeout(t); set(eveningOf(app().hour)); };
    const off = useApp.subscribe((s, p) => {
      if (s.moving && !p.moving) now();
      else if (s.hour !== p.hour) { clearTimeout(t); if (s.scene === 'plan' && !s.moving) t = window.setTimeout(now, 300); else now(); }
    });
    return () => { clearTimeout(t); off(); };
  }, []);
  return e;
}

export const TowerScene = memo(function TowerScene({ v }: { v: Viewport }) {
  const { scene, hover, moving, intro: opening } = usePick('scene', 'hover', 'moving', 'intro'), dot = useApp((s) => (s.scene === 'arrival' ? s.dot : null));
  const layer = useRef<HTMLDivElement>(null);
  const seen = useApp((s) => s.seen), first = useRef<HTMLImageElement>(null), [large, setLarge] = useState({ day: false, dusk: false }), [later, setLater] = useState(false);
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
  // then its sharp copy and the floor most often opened first; the tower by day while a floor is open and nothing moves
  // (that floor's slider is what leads to it), so that unpacking it holds up nothing one can see
  useEffect(() => { if (later || scene !== 'plan' || moving) return; const t = setTimeout(() => setLater(true), 2200); return () => clearTimeout(t); }, [later, scene, moving]);
  useEffect(() => {
    if (!large.dusk || scene !== 'tower' || moving) return;
    const t = setTimeout(opening ? fetchFirst : () => prepare('villa'), 400), u = opening ? 0 : setTimeout(() => further('tower'), 1500);
    return () => { clearTimeout(t); clearTimeout(u); };
  }, [large.dusk, scene, moving, opening]);
  useLayoutEffect(refit, [v, scene]);
  // the evening comes up over the day as the slider moves
  const light = useApp((s) => s.light), own = useEvening(), day = own < 0.98 || later;

  // (unpacked first, off to the side: put up at once, it would hold up the page while it is)
  const put = (e: React.SyntheticEvent<HTMLImageElement>, k: 'day' | 'dusk') => { e.currentTarget.decode().catch(() => {}).then(() => setLarge((l) => ({ ...l, [k]: true }))); };

  const clear = useRef(0), stays = useRef(0), point = useRef<{ clientX: number; clientY: number } | null>(null);
  const pick = useCallback((e: { clientX: number; clientY: number }) => {
    const s = app(); if (s.scene !== 'tower' || s.moving || v.phone) return null;
    const c = towerCam(); return levelAt(c.x + (e.clientX - v.w / 2) / c.s, c.y + (e.clientY - v.h / 2) / c.s);
  }, [v]);
  const over = (e: React.PointerEvent) => {
    if (e.pointerType === 'touch') return;
    const n = pick(e); clearTimeout(clear.current);
    if (app().intro) { point.current = { clientX: e.clientX, clientY: e.clientY }; if (n !== null && !stays.current) stays.current = window.setTimeout(() => { stays.current = 0; if (point.current && pick(point.current) !== null) hurry(); }, 160); return; }          // (lit once the tower stands still; a pointer that only passes over it changes nothing)
    if (n !== null) { if (n !== app().hover) { useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); } }
    else if (app().hover !== null) clear.current = window.setTimeout(() => useApp.setState({ hover: null }), 260);
  };
  useEffect(() => { if (opening || !point.current) return; const n = pick(point.current); point.current = null; if (n !== null) { useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); } }, [opening, pick]);
  const away = () => { point.current = null; clearTimeout(clear.current); if (app().hover !== null) clear.current = window.setTimeout(() => useApp.setState({ hover: null }), 260); };
  const click = (e: React.MouseEvent) => { const n = pick(e); if (n !== null) enter(floorOfLevel(n)!, n); };
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const s = app(); if (s.scene !== 'tower' || s.moving || s.booking || s.room) return;
      const open = TOWER.floors.map((f) => f.n).filter((n) => floorOfLevel(n)).sort((a, b) => a - b);
      if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
        hurry(); const i = s.hover === null ? open.indexOf(s.level) : open.indexOf(s.hover) + (e.key === 'ArrowUp' ? 1 : -1), n = open[Math.max(0, Math.min(open.length - 1, i))];
        useApp.setState({ hover: n }); prepare(floorOfLevel(n)!, n); e.preventDefault();
      }
      if (e.key === 'Enter' && s.hover !== null && (document.activeElement === document.body || !document.activeElement)) enter(floorOfLevel(s.hover)!, s.hover);
      if (e.key === 'Escape') useApp.setState({ hover: null });
    };
    window.addEventListener('keydown', key); return () => window.removeEventListener('keydown', key);
  }, []);

  const lit = scene === 'tower' ? hover : null, band = lit !== null ? bandOf(lit) : null;
  return (
    <div className={'tower-scene' + (scene === 'tower' && !moving ? ' live' : '') + (lit !== null ? ' choosing' : '')} onPointerMove={over} onPointerDown={() => hurry()} onPointerLeave={away} onClick={click}>
      <div className="tower-layer" ref={layer} style={{ width: TOWER.w * LAYER, height: TOWER.h * LAYER, '--layer': LAYER } as CSSProperties}>
        <img src={day ? MEDIA + 'tower/day-s.webp' : undefined} alt="" decoding="async" draggable={false} />
        <img className={large.day ? 'in' : 'late'} src={day ? MEDIA + 'tower/day-l.webp' : undefined} decoding="async" onLoad={(e) => put(e, 'day')} alt="" draggable={false} />
        <div className="tower-dusk" style={{ opacity: light ?? own }}>
          <img ref={first} src={MEDIA + 'tower/dusk-s.webp'} fetchPriority="high" alt="Park Villas from above, Makati" draggable={false} />
          <img className={large.dusk ? 'in' : 'late'} src={seen ? `${MEDIA}tower/dusk-${EVENING}.webp` : undefined} decoding="async" onLoad={(e) => put(e, 'dusk')} alt="" draggable={false} />
        </div>
        {!calm && <Alive v={v} ready={large.dusk} evening={light ?? own} />}
        <svg className="tower-bands" viewBox={`0 0 ${TOWER.w} ${TOWER.h}`} aria-hidden="true">
          <defs><filter id="glow" x="-40%" y="-300%" width="180%" height="700%" colorInterpolationFilters="sRGB"><feGaussianBlur stdDeviation="10" /></filter></defs>
          {/* the rest of the picture steps back while a storey is lit */}
          <path className="shade" d={`M0 0H${TOWER.w}V${TOWER.h}H0Z` + (band ? line(outlineOf(band)) + 'Z' : '')} fillRule="evenodd" />
          {band && <Lit key={band.n >= FIRST_VILLA ? 'v' : band.n} band={band} />}
        </svg>
      </div>
      {scene === 'tower' && !moving && !v.phone && <Zones v={v} dim={lit !== null} keep={() => clearTimeout(clear.current)} />}
      {lit !== null && !moving && !opening && !v.phone && <FloorCard v={v} n={lit} keep={() => clearTimeout(clear.current)} />}
      {scene === 'arrival' && !moving && SIGNATURE.map((s, i) => {
        const c = towerArrival(v), n = s.floor === 'villa' ? app().level : s.floor === 'deck' ? 5 : 1, [x, y] = towerPoint(c, v, dotOf(bandOf(n)));
        return <button key={s.place} className={'dot' + (dot === s.place ? ' on' : '')} style={{ left: x, top: y, animationDelay: `${i * 70}ms` }} aria-label={s.name}
          onPointerEnter={() => useApp.setState({ dot: s.place })} onPointerLeave={() => useApp.setState({ dot: null })} onFocus={() => useApp.setState({ dot: s.place })} onBlur={() => useApp.setState({ dot: null })}
          onClick={(e) => { e.stopPropagation(); useApp.setState({ room: { floor: s.floor, id: s.place, view: 0 }, dot: null }); }}><span>{String(i + 1).padStart(2, '0')}</span></button>;
      })}
    </div>
  );
});

// the clouds, the cars and the lamps of the picture (living.ts), while the tower is what one looks at
function Alive({ v, ready, evening }: { v: Viewport; ready: boolean; evening: number }) {
  const canvas = useRef<HTMLCanvasElement>(null), [it, setIt] = useState<Living | null>(null);
  // (made ready while the page opens; its pictures are fetched and put up once the opening is over)
  const on = useApp((s) => !s.intro && s.scene !== 'plan' && s.moving !== 'enter' && s.moving !== 'change') && ready, hold = useApp((s) => !!s.room || s.booking);
  useEffect(() => {
    let l: Living | null = null, gone = false;
    import('./living').then((m) => m.living(canvas.current!, EVENING)).then((q) => { if (gone) q?.stop(); else { l = q; setIt(q); } }, () => {});
    return () => { gone = true; l?.stop(); setIt(null); };
  }, []);
  useEffect(() => { it?.size(TOWER.w * towerRest(v).s * window.devicePixelRatio); }, [it, v]);
  useEffect(() => { it?.set(on, evening, hold); }, [it, on, evening, hold]);
  return <canvas className="tower-living" ref={canvas} aria-hidden="true" />;
}

const line = (p: [number, number][]) => 'M' + p.map((q) => `${+q[0].toFixed(1)} ${+q[1].toFixed(1)}`).join('L');

// a storey lit warm, along its own edges; a villa's with a bracket at either end
function Lit({ band: b }: { band: Band }) {
  const p = outlineOf(b), d = line(p) + 'Z', m = p.length / 2, g = 9;
  const ends = b.shape ? '' : [[p[0], p[p.length - 1], -1], [p[m - 1], p[m], 1]].map(([a, c, s]) => { const [ax, ay] = a as number[], [cx, cy] = c as number[], k = s as number; return `M${ax + k * 2} ${ay}L${ax + k * g} ${ay}L${cx + k * g} ${cy}L${cx + k * 2} ${cy}`; }).join('');
  return <g className="lit"><path className="spill" d={d} filter="url(#glow)" /><path className="fill" d={d} /><path className="corners" d={ends} /></g>;
}

// quiet names beside the tower for what can be opened
function Zones({ v, dim, keep }: { v: Viewport; dim: boolean; keep: () => void }) {
  const c = towerRest(v), opening = useApp((s) => s.intro), top = outlineOf(bandOf(LAST_VILLA))[0][1], bot = outlineOf(bandOf(FIRST_VILLA)).at(-1)![1], x = TOWER.x0 - 26;
  const [bx, y0] = towerPoint(c, v, [x, top]), [, y1] = towerPoint(c, v, [x, bot]);
  // (on a very wide screen the tower's foot is below the edge: the two names wait there)
  const at = (n: number, low: number) => { const [x, y] = sideOf(bandOf(n), 'left'), [px, py] = towerPoint(c, v, [x - 10, y]); return [px, Math.min(py, v.h - low)]; };
  // (the pointer on a name is not on the tower: its storey is lit from here, and stays so while it is there)
  const go = (n: number, f: FloorId) => ({ onPointerMove: (e: React.PointerEvent) => { e.stopPropagation(); if (e.pointerType === 'touch') return; keep(); if (app().hover !== n) { useApp.setState({ hover: n }); prepare(f, n); } }, onClick: (e: React.MouseEvent) => { e.stopPropagation(); enter(f, n); } });
  const [dx, dy] = at(5, 66), [gx, gy] = at(1, 26);
  return (
    <div className={'zones' + (dim ? ' dim' : '') + (opening ? ' wait' : '')}>
      <i className="reach" style={{ left: bx, top: y0, height: y1 - y0 }} />
      <button style={{ left: bx, top: (y0 + y1) / 2 }} {...go(app().level, 'villa')}><b>Sky villas</b><small>{FIRST_VILLA}–{LAST_VILLA}</small></button>
      <button className="tick" style={{ left: dx, top: dy }} {...go(5, 'deck')}><b>Amenity deck</b><small>5</small></button>
      <button className="tick" style={{ left: gx, top: gy }} {...go(1, 'ground')}><b>Arrival lobby</b><small>G</small></button>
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
        <img src={`${MEDIA}plan/${f.id}/mini.webp`} alt="" draggable={false} />
        <span className="floor-card-text"><small>{f.id === 'villa' ? `Floor ${n}` : f.id === 'deck' ? 'Level 5' : 'Ground floor'}</small><b>{f.card}</b><em>{f.line}</em></span>
        <span className="round"><Icon name="arrow" size={16} /></span>
      </button>
    </>
  );
}
