// The page: the tower and a floor opened from above, one stage with the bars and panels over it.
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { pano } from './config';
import { FIRST_VILLA, floorById, FLOORS, LAST_VILLA, placeOf, type FloorId } from './data/floors';
import { ahead } from './pano/pano';
import { enter, leave, parts } from './stage/director';
import { useViewport } from './stage/fit';
import { PlanScene } from './stage/PlanScene';
import { Rehearsal } from './stage/Rehearsal';
import { app, useApp, usePick, type App } from './store';
import { TowerScene } from './tower/TowerScene';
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
        <div className="shade-top" />
      </main>
      <div className="chrome" inert={covered}>
        <TopBar v={v} />
        <FloorPicker v={v} />
        {(s.scene === 'plan' || s.moving === 'enter') && <DayNight />}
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

// A room pointed at for a moment (its dot, its line in the list): the 360 is fetched before it is asked for
function useEager() {
  useEffect(() => {
    let t = 0;
    const off = useApp.subscribe((s, p) => {
      if (s.dot === p.dot) return; clearTimeout(t); if (!s.dot) return;
      const w = placeOf(s.floor, s.dot)?.views[0];
      if (w) t = window.setTimeout(() => ahead(pano(w.pano)), 120);
    });
    return () => { off(); clearTimeout(t); };
  }, []);
}

// The address says what is open (#villa-38, #villa-38/living, #deck, #spa/sauna), so a view can be sent to somebody and
// the browser's Back closes a room or goes back to the tower.
const address = (s: App) => { const f = s.room?.floor ?? s.floor; return s.scene === 'plan' ? `#${f}${f === 'villa' ? '-' + s.level : ''}${s.room ? '/' + s.room.id : ''}` : ''; };
const ADDRESS = new RegExp(`^#(${FLOORS.map((f) => f.id).join('|')})(?:-(\\d+))?(?:/([\\w-]+))?$`);
const put = (how: 'pushState' | 'replaceState', h: string) => { if (h !== location.hash) history[how](null, '', h || location.pathname + location.search); };
function useAddress() {
  useEffect(() => {
    let last = 0, reading = false;
    // what the address asks for; only the newest of several counts, and a click made meanwhile more than it
    const read = async () => {
      const my = ++last, old = () => my !== last; reading = true;
      while (!app().seen) { await new Promise((r) => setTimeout(r, 50)); if (old()) return; }
      const m = ADDRESS.exec(location.hash), f = (m?.[1] ?? null) as FloorId | null, room = f && placeOf(f, m![3] ?? null);
      const n = f === 'villa' && m![2] ? Math.max(FIRST_VILLA, Math.min(LAST_VILLA, +m![2])) : undefined, was = app().room;
      if (was && (was.floor !== f || was.id !== room?.id)) useApp.setState({ room: null });
      await (f ? enter(f, n) : leave()); if (old()) return;
      const s = app(); reading = false; if (s.moving) return;
      if (room && s.scene === 'plan' && s.floor === f && !s.room) useApp.setState({ room: { floor: f!, id: room.id, view: 0 } });
      put('replaceState', address(app()));      // (an old or a wrong address becomes that of what is shown)
    };
    const start = location.hash.length > 1 ? setTimeout(read, 60) : 0;
    const write = useApp.subscribe((s, p) => {
      if (s.moving || s.next || reading || (s.scene === p.scene && s.floor === p.floor && s.level === p.level && s.room?.id === p.room?.id && !p.moving && !p.next)) return;
      put(p.scene === s.scene && s.level !== p.level ? 'replaceState' : 'pushState', address(s));
    });
    window.addEventListener('popstate', read);
    return () => { last++; clearTimeout(start); write(); window.removeEventListener('popstate', read); };
  }, []);
  const s = usePick('room', 'scene', 'floor'), room = s.room && placeOf(s.room.floor, s.room.id);
  useEffect(() => { document.title = (room ? room.name + ' | ' : s.scene === 'plan' ? floorById(s.floor).name + ' | ' : '') + 'Park Villas'; }, [room, s.scene, s.floor]);
}
