// The first time a browser meets a new kind of drawing, the graphics card has to build a program for it, and everything
// stands still for a twentieth or a tenth of a second. So whatever a visit is going to show (cards, dots, the list, the
// 360 window as it opens, stands and closes, the soft pictures behind it) is drawn once while the page opens, under its
// cover, which lets no more than a trace of it through. What is here only looks like the real thing: the same class
// names, no work behind them. (A browser leaves out what lies hidden under something else: so nothing here covers the rest.)
import { memo, useLayoutEffect, useRef, type CSSProperties } from 'react';
import { floorById } from '../data/floors';
import { glass } from '../pano/pano';
import { Icon } from '../ui/icons';
import { planBox, type Viewport } from './fit';
import { tryOut } from './films';
import { AROUND, paintAround, paintBehind, paintFirst } from './soft';

const DOT = 'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAAAAAAALAAAAAABAAEAAAICRAEAOw==';
const PICTURE = new URL('./stand-in.webp', import.meta.url).href;   // (the site's own pictures are of this kind, which takes other programs)
// What the cover waits for (TowerScene.tsx). A browser keeps its programs for the next visit: from then on there is nothing to wait for
const KEY = 'park-villas-rehearsed', known = () => { try { return localStorage.getItem(KEY) === navigator.userAgent; } catch { return false; } };
let over = () => {}; export const rehearsed = known() ? Promise.resolve() : new Promise<void>((r) => { over = () => { r(); try { localStorage.setItem(KEY, navigator.userAgent); } catch { /* next time again */ } }; });
// two moments of the plan mixed, small and large, as the painter of the plans does it (frames.ts)
function mix(c: HTMLCanvasElement, p: ImageBitmap) {
  const x = c.getContext('2d', { alpha: false })!;
  for (const q of ['medium', 'high'] as const) for (const a of [1, 0.5]) { x.imageSmoothingQuality = q; x.globalAlpha = a; x.drawImage(p, 0, 0, c.width, c.height); }
}

// The window of a 360: standing, half open, half closed. (Whether a part has a layer of its own, and whether it lies on
// whole pixels, decides which programs it takes: the odd numbers here and below are on purpose)
function Room({ going }: { going?: 'in' | 'out' }) {
  const half = { opacity: 0.5, willChange: 'opacity' }, small = { transform: 'scale(0.97)' };
  return (
    <div className="room" style={going ? half : undefined}>
      <canvas className="room-behind" style={{ left: '50%', top: '50%', width: '50%', height: '50%' }} />
      <div className="room-box" style={{ width: '60%', ...(going === 'in' ? { ...half, ...small, willChange: 'opacity, transform' } : going === 'out' ? small : {}) }}>
        <div className="room-view" style={{ height: 320 }}>
          <canvas className="room-first" width={160} height={90} />
          <div className="view in" style={going === 'in' ? half : undefined}><canvas width={320} height={180} style={{ willChange: 'transform' }} /></div>
          <div className="map" style={{ width: 200, height: 110 }}>
            <button className="map-plan"><img src={PICTURE} style={{ width: 200, height: 110 }} alt="" /></button>
            <span className="map-over"><svg className="beam" viewBox="-50 -50 100 100" style={{ left: 90, top: 50 }}><defs><radialGradient id="beam-0" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="49"><stop offset="0" stopColor="#ff9628" /><stop offset="1" stopColor="#ff9628" stopOpacity="0" /></radialGradient></defs><g transform="rotate(20)"><path fill="url(#beam-0)" d="M0 0L-32 -37A49 49 0 0 1 32 -37Z" /></g></svg></span>
            <button className="spot" style={{ left: 30, top: 30 }}><span /></button><i className="here" style={{ left: 90, top: 50 }} /><span className="map-name">Room</span><span className="map-size"><Icon name="full" size={13} strokeWidth={2.1} /></span>
          </div>
          <div className="room-tools"><button className="round dark"><Icon name="close" size={17} strokeWidth={2} /></button></div>
          <div className="room-foot"><div className="views"><button className="on">1</button><button>2</button></div></div>
          <div className="room-hint">Drag to look around</div><i className="spin" />
        </div>
        <footer><div><small>Floor</small><h2>Room<em>60 m²</em></h2></div><span className="steps"><button className="round line"><Icon name="left" size={17} /></button></span><button className="cream">Book a viewing</button></footer>
      </div>
    </div>
  );
}

// the list of floors: closed, open, and on its way (so many pixels before its place)
function Picker({ at, open, plain }: { at?: CSSProperties; open?: number; plain?: boolean }) {
  return (
    <div className={'picker' + (open === undefined ? '' : ' open')} style={at}>
      <button className="picker-head"><b>Choose a floor</b><i>G</i><span>Ground</span><Icon name="down" size={14} strokeWidth={2.2} /></button>
      {open !== undefined && <div className="picker-body" style={open ? { opacity: 0.5, transform: `translateY(${-open}px)`, willChange: 'opacity, transform' } : undefined}>
        {!plain && <section className="on"><button className="floor-row"><i>G</i><b>Ground</b><Icon name="minus" size={14} strokeWidth={2} /></button><div className="rooms"><button className="over"><i>01</i>Room</button><button><i>02</i>Room</button></div></section>}
        {[5, 6].map((n) => <section key={n}><button className="floor-row"><i>{n}</i><b>Floor</b><Icon name="plus" size={14} strokeWidth={2} /></button></section>)}
      </div>}
    </div>
  );
}
// the slider: held, and on its way
const Slider = ({ held }: { held?: boolean }) => (
  <div className={'daynight' + (held ? ' held' : '')} style={held ? undefined : { bottom: 120, opacity: 0.5, transform: 'translate(-50%, 3.6px)' }}><b className="time">6:45 PM</b><button className="end"><Icon name="sun" size={17} /></button><div className="track"><i /><div className="thumb" style={{ left: '50%' }}><span>6:45 PM</span></div></div><button className="end"><Icon name="moon" size={16} /></button></div>
);

export const Rehearsal = memo(function Rehearsal({ v }: { v: Viewport }) {
  const host = useRef<HTMLDivElement>(null), at = (n: number, top: number) => (v.h < 640 ? { right: 14 + n * 150 } : { top });   // (all of them in sight: what lies outside the window is not drawn)
  useLayoutEffect(() => {
    let gone = false; const all = (q: string) => [...host.current!.querySelectorAll<HTMLCanvasElement>(q)], [around, plan] = all('canvas');
    try { glass(); } catch { /* the window says so when it is opened */ }
    tryOut(host.current!.querySelector<HTMLElement>('.film-layer')!).then(over);
    const d = new ImageData(640, 360); d.data.fill(90);
    createImageBitmap(d).then((p) => {
      if (gone) return; mix(plan, p); paintAround(around, [[p, 1], [p, 0.5]]); for (const c of all('.room-first, .view canvas, .film')) paintFirst(c, p);
      for (const c of all('.room-behind')) paintBehind(c, v, { plan, around, box: planBox(floorById('villa'), v), shift: 0 });
    }).catch(() => {});
    return () => { gone = true; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="rehearsal" aria-hidden="true" inert ref={host}>
      <div className="plan-layer"><div className="plan-shift" style={{ transform: 'translate3d(-60px, 0, 0)' }}>
        <canvas className="beyond" width={AROUND.w} height={AROUND.h} style={{ width: '100%', height: '100%', transform: 'translate3d(0, 0, 0)' }} />
        <canvas className="loose" width={960} height={540} style={{ width: '90%', height: '90%', transform: 'translate3d(20px, 20px, 0)' }} />
      </div></div>
      <Room /><Room going="in" /><Room going="out" />
      <div className="dots"><button className="dot on" style={{ left: 300, top: 300 }}><span>01</span></button><button className="dot" style={{ left: 360, top: 300 }}><span>02</span></button><span className="room-name" style={{ left: 460, top: 300 }}>Lifts</span></div>
      <div className="dot-card" style={{ left: 40, top: 100, width: 250, height: 232 }}><img src={PICTURE} alt="" /><img src={DOT} alt="" /><b><i>01</i>Room</b><span>What it is</span><small><Icon name="full" size={11} strokeWidth={2} />360°</small></div>
      <div className="floor-card" style={{ left: 320, top: 100, width: 268, height: 236 }}><img src={PICTURE} alt="" /><img src={DOT} alt="" /><span className="floor-card-text"><small>Floor</small><b>Villa</b><em>Four bedrooms</em></span><span className="round"><Icon name="arrow" size={16} /></span></div>
      <Picker /><Picker at={at(1, 150)} open={0} /><Picker at={at(2, 340)} open={3} /><Picker at={at(3, 560)} open={3.6} plain />
      <Slider held /><Slider />
      <div className="tower-layer" style={{ opacity: 1, width: 640, height: 360, transform: 'translate3d(3.3px, 4.7px, 0) scale(0.13)', '--layer': 1 } as CSSProperties}><img src={PICTURE} alt="" /><img src={PICTURE} alt="" /><img src={PICTURE} style={{ opacity: 0.5, willChange: 'opacity' }} alt="" /></div>
      <i style={{ position: 'absolute', left: 20, top: 520, width: 60, height: 60, background: '#120e0d', willChange: 'transform', transform: 'translate3d(0.5px, 0.5px, 0)' }} />
      <canvas className="film" width={64} height={36} style={{ position: 'absolute', width: '100%', height: '100%', opacity: 0.5, willChange: 'opacity' }} />
      <div className="film-layer" style={{ width: 96, height: 54 }} />
    </div>
  );
});
