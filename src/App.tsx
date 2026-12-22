// The page: the tower, a floor opened from above, and the arrival, one stage with the bars and panels over it.
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import { PANOS } from './config';
import { FIRST_VILLA, floorById, LAST_VILLA, placeOf, SIGNATURE, type FloorId } from './data/floors';
import { ahead } from './pano/pano';
import { enter, leave, parts } from './stage/director';
import { arrivalFoot, useViewport } from './stage/fit';
import { PlanScene } from './stage/PlanScene';
import { Rehearsal } from './stage/Rehearsal';
import { app, useApp, usePick } from './store';
import { TowerScene } from './tower/TowerScene';
import { Arrival } from './ui/Arrival';
import { Booking } from './ui/Booking';
import { DayNight } from './ui/DayNight';
import { FloorPicker } from './ui/FloorPicker';
import { PhoneTower } from './ui/PhoneTower';
import { RoomWindow } from './ui/RoomWindow';
import { Nav, TopBar } from './ui/TopBar';

export function AppView() {
  const v = useViewport(), s = usePick('scene', 'moving', 'intro', 'seen', 'room', 'booking'), film = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => { parts.film = film.current; return () => { parts.film = null; }; }, []);
  useAddress(); useEager();
  // on a phone the villa's storey is lit from the start; with a pointer, nothing is until it is pointed at
  const none = useApp((q) => v.phone && q.scene === 'tower' && !q.intro && !q.moving && q.hover === null);
  useEffect(() => { if (none) useApp.setState({ hover: app().level }); }, [none]);
  const [boot, setBoot] = useState(true);
  useEffect(() => { if (!s.seen || s.intro) return; const t = setTimeout(() => setBoot(false), 700); return () => clearTimeout(t); }, [s.seen, s.intro]);
  const tower = s.scene === 'tower' && !s.moving, covered = !!s.room || s.booking;
  return (
    <div className={['app', v.phone ? 'phone' : '', v.upright ? 'upright' : 'sideways', 'at-' + s.scene, s.moving ? 'moving move-' + s.moving : ''].join(' ')}>
      <main className="stage" inert={covered}>
        <TowerScene v={v} />
        <PlanScene v={v} />
        <div className="film-layer" ref={film} />
        <div className="shade-top" /><div className="shade-bottom" /><div className="shade-arrival" style={{ '--foot': arrivalFoot(v) + 'px' } as CSSProperties} />
      </main>
      <div className="chrome" inert={covered}>
        <TopBar v={v} />
        <FloorPicker v={v} />
        {(s.scene === 'plan' || s.moving === 'enter') && <DayNight />}
        {s.scene === 'arrival' && !s.moving && <Arrival />}
        {v.phone && tower && !s.intro && <PhoneTower />}
        {v.phone && <Nav icons />}
      </div>
      {s.room && <RoomWindow v={v} />}
      {s.booking && <Booking />}
      {!s.seen && <Rehearsal v={v} />}
      {boot && <div className={'boot' + (s.seen ? ' off' : '')} aria-hidden={s.seen}>Park Villas<i /></div>}
    </div>
  );
}

// A room pointed at for a moment (its dot, its line in the list, its card): the 360 is fetched before it is asked for
function useEager() {
  useEffect(() => {
    let t = 0;
    const off = useApp.subscribe((s, p) => {
      if (s.dot === p.dot) return; clearTimeout(t); if (!s.dot) return;
      const f = s.scene === 'arrival' ? SIGNATURE.find((g) => g.place === s.dot)?.floor : s.floor, w = f && placeOf(f, s.dot)?.views[0];
      if (w) t = window.setTimeout(() => ahead(PANOS + w.pano), 120);
    });
    return () => { off(); clearTimeout(t); };
  }, []);
}

// The address says what is open (#villa-38, #villa-38/living, #deck, #ground/arrival, #arrival), so a view can be sent
// to somebody and the browser's Back closes a room or goes back to the tower.
function useAddress() {
  useEffect(() => {
    let last = 0, reading = false;
    // what the address asks for, once a move still running is over; only the newest of several counts
    const read = async () => {
      const my = ++last, old = () => my !== last; reading = true;
      while (app().moving || !app().seen) { await new Promise((r) => setTimeout(r, 50)); if (old()) return; }
      const m = /^#(villa|deck|ground|arrival)(?:-(\d+))?(?:\/([\w-]+))?$/.exec(location.hash), s = app(), f = m && m[1] !== 'arrival' ? m[1] as FloorId : null;
      const n = m?.[2] ? Math.max(FIRST_VILLA, Math.min(LAST_VILLA, +m[2])) : s.level, room = f && placeOf(f, m![3] ?? null);
      if (!f) { useApp.setState({ room: null }); await leave(m ? 'arrival' : 'tower'); }
      else if (s.scene === 'plan' && s.floor === f) useApp.setState({ level: n });
      else { useApp.setState({ room: null }); await enter(f, f === 'villa' ? n : undefined); }
      if (old()) return;
      if (f && (s.room?.floor !== f || s.room.id !== room?.id)) useApp.setState({ room: room ? { floor: f, id: room.id, view: 0 } : null });
      reading = false;
    };
    const start = location.hash.length > 1 ? setTimeout(read, 60) : 0;
    const write = useApp.subscribe((s, p) => {
      if (s.moving || reading || (s.scene === p.scene && s.floor === p.floor && s.level === p.level && s.room?.id === p.room?.id && !p.moving)) return;
      const f = s.room?.floor ?? s.floor, h = s.scene === 'plan' ? `#${f}${f === 'villa' ? '-' + s.level : ''}${s.room ? '/' + s.room.id : ''}` : s.scene === 'arrival' ? '#arrival' : '';
      if (h !== location.hash) history[p.scene === s.scene && s.level !== p.level ? 'replaceState' : 'pushState'](null, '', h || location.pathname + location.search);
    });
    window.addEventListener('popstate', read);
    return () => { last++; clearTimeout(start); write(); window.removeEventListener('popstate', read); };
  }, []);
  const s = usePick('room', 'scene', 'floor'), room = s.room && placeOf(s.room.floor, s.room.id);
  useEffect(() => { document.title = (room ? room.name + ' | ' : s.scene === 'plan' ? floorById(s.floor).name + ' | ' : s.scene === 'arrival' ? 'Arrival | ' : '') + 'Park Villas'; }, [room, s.scene, s.floor]);
}
