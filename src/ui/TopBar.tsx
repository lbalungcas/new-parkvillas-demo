// The bar at the top: the name, the way between the views, and booking.
import { memo } from 'react';
import { FLOORS } from '../data/floors';
import { enter, leave, prepare } from '../stage/director';
import { besideCrown, type Viewport } from '../stage/fit';
import { useApp, usePick, type App } from '../store';
import { Icon, type IconName } from './icons';

// what is open, or about to be
const whereTo = (s: Pick<App, 'going' | 'scene' | 'floor'>) => s.going ?? (s.scene === 'plan' ? s.floor : s.scene);
export const NAV_ICONS: Record<string, IconName> = { tower: 'tower', ground: 'door', deck: 'pool', villa: 'bed', arrival: 'layers' };
export const TopBar = memo(function TopBar({ v }: { v: Viewport }) {
  const s = usePick('scene', 'moving', 'going', 'floor', 'level'), choosing = s.scene === 'tower' && s.moving === null, aside = besideCrown(v);
  const at = whereTo(s), line = at === 'arrival' ? 'Makati · Arrival' : at === 'tower' ? 'Makati · 45 sky villas' : at === 'villa' ? `Sky villa · Floor ${s.level}` : at === 'deck' ? 'Amenity deck · Level 5' : 'Ground floor · Arrival';
  return (
    <header className="top">
      <button className="brand" onClick={() => leave('tower')} aria-label="Park Villas: back to the tower"><b>Park Villas</b><small>{line}</small></button>
      {!v.phone && (choosing ? <div className="pill ask" key="ask" style={aside ? { transform: `translateX(calc(50% + ${aside}px))` } : undefined}>Select a floor on the tower</div> : <Nav />)}
      <button className="cream" onClick={() => useApp.setState({ booking: true })}>{v.phone ? 'Book' : 'Book a viewing'}</button>
    </header>
  );
});
export const Nav = memo(function Nav({ icons }: { icons?: boolean }) {
  const s = usePick('scene', 'moving', 'going', 'floor'), at = whereTo(s);
  const item = (id: string, label: string, go: () => void, near?: () => void) => (
    <button key={id} className={at === id ? 'on' : ''} aria-current={at === id ? 'page' : undefined} onClick={go} onPointerEnter={near} onPointerDown={near}>{icons && <Icon name={NAV_ICONS[id]} size={19} />}<span>{label}</span></button>
  );
  return (
    <nav className="pill nav" key="nav" aria-label="Views">
      {item('tower', 'Tower', () => leave('tower'))}
      {FLOORS.map((f) => item(f.id, icons ? f.nav.replace('Amenity deck', 'Deck').replace('Sky villa', 'Villa') : f.nav, () => enter(f.id), () => { if (!s.moving && at !== f.id) prepare(f.id); }))}
      {item('arrival', 'Arrival', () => leave('arrival'))}
    </nav>
  );
});
