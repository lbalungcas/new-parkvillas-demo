// The bar at the top: the name, the way between the views, and booking.
import { memo } from 'react';
import { floorById, FLOORS, titleOf } from '../data/floors';
import { enter, leave, prepare } from '../stage/director';
import { besideCrown, type Viewport } from '../stage/fit';
import { useApp, usePick, type App } from '../store';
import { Icon, type IconName } from './icons';

// what is open, or about to be, or asked for while another view opens
const whereTo = (s: Pick<App, 'next' | 'going' | 'scene' | 'floor'>) => s.next ?? s.going ?? (s.scene === 'plan' ? s.floor : 'tower');
const ICONS: Record<string, IconName> = { tower: 'tower', ground: 'door', lounge: 'sofa', rooms: 'table', spa: 'drop', deck: 'pool', villa: 'bed' };
// the floors' whole names stand in the bar where there is room for them between the name and the button at its sides
const ROOM = 1300;
export const TopBar = memo(function TopBar({ v }: { v: Viewport }) {
  const s = usePick('scene', 'moving', 'going', 'next', 'floor', 'level'), choosing = s.scene === 'tower' && s.moving === null, aside = besideCrown(v);
  const at = whereTo(s), line = at === 'tower' ? 'Makati · 45 sky villas' : at === 'ground' ? 'Ground floor · Lobby' : titleOf(floorById(at), s.level);
  return (
    <header className="top">
      <button className="brand" onClick={() => leave()} aria-label="Park Villas: back to the tower"><b>Park Villas</b><small>{line}</small></button>
      {!v.phone && (choosing ? <div className="pill ask" key="ask" style={aside ? { transform: `translateX(calc(50% + ${aside}px))` } : undefined}>Select a floor on the tower</div> : <Nav whole={v.w >= ROOM} />)}
      <button className="cream" onClick={() => useApp.setState({ booking: true })}>{v.phone ? 'Book' : 'Book a viewing'}</button>
    </header>
  );
});
export const Nav = memo(function Nav({ icons, whole }: { icons?: boolean; whole?: boolean }) {
  const s = usePick('scene', 'moving', 'going', 'next', 'floor'), at = whereTo(s);
  const item = (id: string, label: string, name: string, go: () => void, near?: (now: boolean) => void) => (
    <button key={id} data-to={id} className={at === id ? 'on' : ''} aria-current={at === id ? 'page' : undefined} aria-label={label === name ? undefined : name} onClick={go} onPointerEnter={() => near?.(false)} onPointerDown={() => near?.(true)}>{icons && <Icon name={ICONS[id]} size={19} />}<span>{label}</span></button>
  );
  return (
    <nav className={'pill nav' + (whole ? ' whole' : '')} key="nav" aria-label="Views">
      {item('tower', 'Tower', 'Tower', () => leave())}
      {FLOORS.map((f) => item(f.id, whole ? f.name : f.short, f.name, () => enter(f.id), (now) => { if (!s.moving && at !== f.id) prepare(f.id, undefined, now); }))}
    </nav>
  );
});
