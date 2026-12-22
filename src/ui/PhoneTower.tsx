// The tower page on a phone: the three floors as large buttons under the picture, a stepper for the villa's storey.
import { MEDIA } from '../config';
import { FIRST_VILLA, FLOORS, floorOfLevel, LAST_VILLA, levelOfFloor } from '../data/floors';
import { enter, prepare } from '../stage/director';
import { useApp, usePick } from '../store';
import { Icon } from './icons';
export function PhoneTower() {
  const s = usePick('hover', 'level'), at = s.hover ?? s.level, on = floorOfLevel(at) ?? 'villa', f = FLOORS.find((x) => x.id === on)!;
  const set = (n: number) => { useApp.setState(n >= FIRST_VILLA ? { hover: n, level: n } : { hover: n }); prepare(floorOfLevel(n)!, n); };
  return (
    <section className="phone-tower">
      <div className="phone-floors">{[...FLOORS].reverse().map((x) => <button key={x.id} className={x.id === on ? 'on' : ''} onClick={() => set(levelOfFloor(x.id, s.level))}><img src={`${MEDIA}plan/${x.id}/mini.webp`} alt="" /><b>{x.nav}</b></button>)}</div>
      <div className="phone-open">
        {on === 'villa' ? <span className="stepper"><button aria-label="One floor down" disabled={at <= FIRST_VILLA} onClick={() => set(at - 1)}><Icon name="minus" size={16} strokeWidth={2.2} /></button><b>{at}</b><button aria-label="One floor up" disabled={at >= LAST_VILLA} onClick={() => set(at + 1)}><Icon name="plus" size={16} strokeWidth={2.2} /></button></span> : <span className="phone-line">{f.line}</span>}
        <button className="cream" onClick={() => enter(on, at)}>{on === 'villa' ? `Open floor ${at}` : on === 'deck' ? 'Open the deck' : 'Open the lobby'}<Icon name="arrow" size={16} /></button>
      </div>
    </section>
  );
}
