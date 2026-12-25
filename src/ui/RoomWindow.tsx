// A room's 360 in a window over the plan: the exact panoramas, looked round by dragging, with the floor's plan in the
// corner. Rooms taken from more than one spot have their views as numbers; the villa's rooms can be seen furnished or bare.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { media, pano } from '../config';
import { floorById, metre, placeOf, titleOf, type FloorId, type RoomView } from '../data/floors';
import { away, FOV, glass, PanoEngine, type Move, type View } from '../pano/pano';
import { TOUCH } from '../pano/device';
import { roomy } from '../pano/net';
import { stillBehind } from '../stage/director';
import type { Viewport } from '../stage/fit';
import { BEHIND, paintFirst } from '../stage/soft';
import { app, useApp } from '../store';
import { useReturnFocus } from './focus';
import { Icon } from './icons';
import { beam, isTurned, PlanMap } from './PlanMap';

const wrap = (a: number) => ((a % 360) + 360) % 360;
// how high the lens of a picture stood (metres)
const lens = (w: RoomView) => w.tall ?? 1.42;

// a view at rest: as wide as the room was framed, no taller than looks natural on a tall window
function rest(w: RoomView, el: HTMLElement): View {
  const a = el.clientWidth / Math.max(1, el.clientHeight), t = Math.tan(w.fov * Math.PI / 360) * 1.3, tall = Math.tan(84 * Math.PI / 360) * a;
  return { yaw: w.look[0], pitch: w.look[1], fov: Math.max(40, 2 * Math.atan(Math.min(t, Math.max(tall, 0.42))) * 180 / Math.PI), arch: a > 1 ? 1 : 0 };
}
// the straight way between two views of one room, as the viewer walks it
function way(a: RoomView, b: RoomView, f: FloorId): Move | undefined {
  const m = metre(f), dx = (b.at[0] - a.at[0]) / m, dy = -(b.at[1] - a.at[1]) / m, d = (2 * Math.hypot(dx, dy)) / (lens(a) + lens(b)), ha = 90 - a.up, hb = 90 - b.up;
  return d < 0.3 || d > 7 ? undefined : { yaw: wrap(ha - Math.atan2(dy, dx) * 180 / Math.PI), d, turn: hb - ha };
}

// the page behind the window: a picture of it as it is now, soft and dark
function Behind({ v }: { v: Viewport }) {
  const canvas = useRef<HTMLCanvasElement>(null), again = useRef(false);
  useLayoutEffect(() => {
    const c = canvas.current!, paint = () => { stillBehind(c, v); c.style.width = c.width * BEHIND.k + 'px'; c.style.height = c.height * BEHIND.k + 'px'; };
    paint(); if (!again.current) { again.current = true; return; }
    const t = setTimeout(paint, 400); return () => clearTimeout(t);          // (the window changed shape: once the floor is drawn anew)
  }, [v]);
  return <canvas className="room-behind" ref={canvas} style={{ left: BEHIND.left, top: BEHIND.top }} aria-hidden="true" />;
}
// the room's small picture, out of focus, until its 360 has come
function First({ src, gone }: { src: string; gone: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const i = new Image(), paint = () => { if (canvas.current && i.naturalWidth) paintFirst(canvas.current, i); };
    i.src = src; if (i.complete) paint(); else i.onload = paint; return () => { i.onload = null; };
  }, [src]);
  return <canvas className={'room-first' + (gone ? ' gone' : '')} ref={canvas} width={160} height={90} aria-hidden="true" />;
}

export function RoomWindow({ v }: { v: Viewport }) {
  const room = useApp((s) => s.room)!, level = useApp((s) => s.level), covered = useApp((s) => s.booking);
  useReturnFocus();
  const floor = floorById(room.floor), place = placeOf(room.floor, room.id)!, view = place.views[Math.min(room.view, place.views.length - 1)], no = floor.places.indexOf(place);
  const canvas = useRef<HTMLDivElement>(null), eng = useRef<PanoEngine | null>(null), last = useRef<{ view: RoomView; id: string; bare: boolean } | null>(null);
  const [ready, setReady] = useState(false), [failed, setFailed] = useState(false), [hint, setHint] = useState(true), [bare, setBare] = useState(false), [wide, setWide] = useState(false), [out, setOut] = useState(false), [life, setLife] = useState(0);
  const cone = useRef<SVGGElement>(null), box = useRef<HTMLDivElement>(null), [large, setLarge] = useState(false);
  const src = useCallback((w: RoomView, b: boolean) => pano(b && w.bare ? w.bare : w.pano), []);
  // the way the pictures lie on the plan, by their address: while one walks from one to the next, what counts is the one still seen
  const north = useMemo(() => new Map(floor.places.flatMap((p) => p.views.flatMap((w) => [[src(w, false), w], [src(w, true), w]] as const))), [floor, src]), turned = useRef({ north, by: 0 });
  turned.current = { north, by: isTurned(floor, v) ? 90 : 0 };

  // the viewer (made again on the same view if the graphics card lets go of it)
  useLayoutEffect(() => {
    const c = glass(); let e: PanoEngine; canvas.current!.append(c);
    try { e = new PanoEngine(c); } catch { away(c); setFailed(true); return; }
    eng.current = e; last.current = null; e.onFail = () => { setReady(true); setFailed(true); }; if (/[?&]debug/.test(location.search)) (window as unknown as { __pano: PanoEngine }).__pano = e;
    const lost = (x: Event) => x.preventDefault(), back = () => setLife((n) => n + 1);
    c.addEventListener('webglcontextlost', lost); c.addEventListener('webglcontextrestored', back);
    let raf = 0, told = '', shown = NaN, swing = 0, before = NaN;
    const tell = () => {
      raf = requestAnimationFrame(tell); const g = cone.current, t = turned.current, w = (e.cur.tex && t.north.get(e.cur.url)) || last.current?.view; if (!w || !g) return;
      // (until its picture has come, the way it is going to look)
      const u = e.cur.tex ? e.cur.v : rest(w, canvas.current!), to = wrap(w.up + u.yaw - t.by), off = (a: number, b: number) => wrap(a - b + 180) - 180;
      // it turns along with the view; from one place to the next, where the view jumps, it swings round
      if (Math.abs(off(to, before)) > 14) swing = 1; before = to;
      if (swing > 0) { swing = Math.max(0, swing - 0.035); shown = wrap(shown + off(to, shown) * (1 - swing) ** 2); } else shown = to;
      const now = `rotate(${shown.toFixed(1)})`, wide = u.fov.toFixed(1); if (now + wide === told) return; told = now + wide;
      g.setAttribute('transform', now); g.firstElementChild!.setAttribute('d', beam(u.fov));
    };
    tell();
    return () => {
      cancelAnimationFrame(raf); c.removeEventListener('webglcontextlost', lost); c.removeEventListener('webglcontextrestored', back); e.dispose(); eng.current = null; away(c);
    };
  }, [life]);

  // the room asked for: shown at once the first time, walked or faded to after that
  useEffect(() => {
    const e = eng.current, was = last.current; if (!e) return;
    const base = src(view, bare), r = rest(view, canvas.current!); let gone = false; setFailed(false);
    last.current = { view, id: place.id, bare };
    if (!was) {
      setReady(false);
      e.show(base, { ...r, fov: Math.min(FOV.max, r.fov * 1.18) }).then(() => {
        if (gone) return; setReady(true); const f0 = e.cur.v.fov; e.drift = true; e.tween(1100, (t) => { if (!e.free) e.cur.v.fov = f0 + (r.fov - f0) * (1 - Math.pow(1 - t, 3)); });
      }).catch(() => { if (!gone) { setReady(true); setFailed(true); } });
    } else if (was.view === view && was.bare !== bare) { e.swap(base).catch(() => {}); }
    else {
      const m = was.id === place.id ? way(was.view, view, room.floor) : undefined;
      (async () => { while (e.moving && !gone) await new Promise((q) => setTimeout(q, 60)); if (!gone) await e.walk(base, { yaw: m?.yaw ?? e.cur.v.yaw, pitch: m ? -4 : e.cur.v.pitch }, r, { move: m }); })().catch(() => { if (!gone) setFailed(true); });
    }
    for (const w of place.views) if (w !== view) e.preload(src(w, bare));
    // and once this one is up, the rooms next door, a click away
    const beside = setTimeout(() => { if (roomy()) for (const d of [1, -1]) e.preload(src(floor.places[(no + d + floor.places.length) % floor.places.length].views[0], bare), true); }, 2500);
    return () => { gone = true; clearTimeout(beside); };
  }, [view, bare, life]); // eslint-disable-line react-hooks/exhaustive-deps

  const big = useRef(large); big.current = large;
  const close = useCallback(() => { setOut(true); setTimeout(() => useApp.setState({ room: null }), 240); }, []);
  const step = useCallback((d: number) => { const n = floor.places.length, p = floor.places[(no + d + n) % n]; useApp.setState({ room: { floor: floor.id, id: p.id, view: 0 } }); }, [floor, no]);
  useEffect(() => {
    box.current?.focus({ preventScroll: true });
    const key = (e: KeyboardEvent) => {
      if (app().booking) return; const g = eng.current;
      if (e.key === 'Escape') { if (big.current) setLarge(false); else close(); }
      else if (e.key === 'ArrowLeft') g?.nudge(-1.6, 0); else if (e.key === 'ArrowRight') g?.nudge(1.6, 0); else if (e.key === 'ArrowUp') g?.nudge(0, 1.2); else if (e.key === 'ArrowDown') g?.nudge(0, -1.2);
      else if (e.key === '+' || e.key === '=') g?.zoom(-260); else if (e.key === '-') g?.zoom(260);
      else return; e.preventDefault(); setHint(false); if (g) g.drift = false;
    };
    window.addEventListener('keydown', key); return () => window.removeEventListener('keydown', key);
  }, [close]);

  // looking round: one finger or the mouse turns, two fingers or the wheel zoom
  const fingers = useRef(new Map<number, { x: number; y: number }>());
  const gap = () => { const [a, b] = [...fingers.current.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const down = (e: React.PointerEvent) => { e.currentTarget.setPointerCapture(e.pointerId); fingers.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); const g = eng.current; if (!g) return; g.drift = false; setHint(false); if (fingers.current.size === 2) g.pinchStart(gap()); else g.pointerDown(e.clientX, e.clientY); };
  const move = (e: React.PointerEvent) => { if (!fingers.current.has(e.pointerId)) return; fingers.current.set(e.pointerId, { x: e.clientX, y: e.clientY }); const g = eng.current; if (fingers.current.size === 2) g?.pinchMove(gap()); else g?.pointerMove(e.clientX, e.clientY); };
  const up = (e: React.PointerEvent) => { fingers.current.delete(e.pointerId); const g = eng.current; if (fingers.current.size < 2) g?.pinchEnd(); if (!fingers.current.size) g?.pointerUp(); };
  useEffect(() => { const c = canvas.current!, wheel = (e: WheelEvent) => { e.preventDefault(); eng.current?.zoom(e.deltaY); }; c.addEventListener('wheel', wheel, { passive: false }); return () => c.removeEventListener('wheel', wheel); }, []);

  // (a tablet held upright has a window as tall as it is wide, and a little more)
  const full = v.phone || wide, W = Math.round(v.upright ? Math.min(v.w * 0.86, (v.h - 240) / 1.15) : Math.min(Math.max(1240, v.h * 1.15), v.w * 0.74, (v.h - 214) * 16 / 9)), H = Math.round(W * (v.upright ? 1.15 : 9 / 16));
  // (where it fills the screen, the bar under it takes what the name needs: so the view is measured)
  const [seen, setSeen] = useState<{ w: number; h: number } | null>(null), size = useMemo(() => (full ? seen ?? { w: v.w, h: v.h - 170 } : { w: W - 18, h: H }), [full, seen, v, W, H]);
  useLayoutEffect(() => {
    if (!full) return; const c = canvas.current!, o = new ResizeObserver(() => setSeen((s) => (s && s.w === c.clientWidth && s.h === c.clientHeight ? s : { w: c.clientWidth, h: c.clientHeight })));
    o.observe(c); return () => { o.disconnect(); setSeen(null); };
  }, [full]);
  return (
    <div className={'room' + (full ? ' full' : '') + (out ? ' out' : '')} inert={covered} onPointerDown={(e) => { if (e.target === e.currentTarget) close(); }}>
      {!full && <Behind v={v} />}
      <div className="room-box" role="dialog" aria-modal="true" aria-label={`${place.name}, 360 view`} tabIndex={-1} ref={box} style={full ? undefined : { width: W }}>
        <div className="room-view" style={full ? undefined : { height: H }}>
          <First src={media(`thumbs/${place.thumb}`)} gone={ready} key={place.id} />
          <div ref={canvas} className={ready && !failed ? 'view in' : 'view'} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onDoubleClick={() => { const g = eng.current; if (g) g.zoomTo(g.cur.v.fov < 62 ? rest(view, canvas.current!).fov : 50); }} />
          <PlanMap floor={floor} place={place} view={view} v={v} room={size} large={large} setLarge={setLarge} cone={cone} />
          <div className="room-tools">
            {!v.phone && <button className="round dark" aria-label={wide ? 'Smaller window' : 'Fill the screen'} onClick={() => setWide(!wide)}><Icon name={wide ? 'shrink' : 'full'} size={16} /></button>}
            <button className="round dark" aria-label="Close" onClick={close}><Icon name="close" size={17} strokeWidth={2} /></button>
          </div>
          <div className="room-foot">
            {place.views.length > 1 && <div className="views" role="group" aria-label="Views of this room">{place.views.map((w, i) => <button key={w.cam} className={w === view ? 'on' : ''} aria-label={`View ${i + 1}`} aria-pressed={w === view} onClick={() => useApp.setState({ room: { ...room, view: i } })}>{i + 1}</button>)}</div>}
            {view.bare && <div className="views text" role="group" aria-label="Furniture"><button className={bare ? '' : 'on'} aria-pressed={!bare} onClick={() => setBare(false)}>Furnished</button><button className={bare ? 'on' : ''} aria-pressed={bare} onClick={() => setBare(true)}>Bare</button></div>}
          </div>
          {ready && hint && !failed && <div className="room-hint">{TOUCH ? 'Swipe to look around' : 'Drag to look around'}</div>}
          {!ready && <i className="spin" />}
          {failed && <div className="room-hint">This view could not be loaded. Check the connection and open it again.</div>}
        </div>
        <footer>
          <div><small>{titleOf(floor, level)} · {place.no}</small><h2>{place.name}<em>{place.sub}</em></h2></div>
          <span className="steps"><button className="round line" aria-label="Previous room" onClick={() => step(-1)}><Icon name="left" size={17} /></button><button className="round line" aria-label="Next room" onClick={() => step(1)}><Icon name="right" size={17} /></button></span>
          <button className="cream" onClick={() => useApp.setState({ booking: true })}>Book a viewing</button>
        </footer>
      </div>
    </div>
  );
}
