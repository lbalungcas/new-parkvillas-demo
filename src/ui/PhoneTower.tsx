// The tower page on a phone: the floors one above the other beside the tower, as in a lift, and a card for the one chosen: its
// picture, what is there, a stepper for the villa's level, and the button that opens it. (Its sizes: phone.css, and PHONE in fit.ts)
import { media } from '../config';
import { FIRST_VILLA, floorById, FLOORS, floorOfLevel, LAST_VILLA, levelOfFloor, tagOf, type FloorId } from '../data/floors';
import { enter, prepare } from '../stage/director';
import { useApp, usePick } from '../store';
import { Icon } from './icons';

const OPEN: Record<Exclude<FloorId, 'villa'>, string> = { ground: 'Open the lobby', lounge: 'Open the lounge', rooms: 'Open the rooms', spa: 'Open the spa', deck: 'Open the deck' };
export function PhoneTower() {
  const s = usePick('hover', 'level'), at = s.hover ?? s.level, on = floorOfLevel(at) ?? 'villa', f = floorById(on);
  const set = (n: number) => { useApp.setState(n >= FIRST_VILLA ? { hover: n, level: n } : { hover: n }); prepare(floorOfLevel(n)!, n); };
  return (
    <>
      <div className="lift" role="group" aria-label="Floors">
        {[...FLOORS].reverse().map((x) => <button key={x.id} data-to={x.id} className={x.id === on ? 'on' : ''} aria-pressed={x.id === on} onClick={() => set(levelOfFloor(x.id, s.level))}><i>{x.key}</i><b>{x.id === 'villa' ? 'Sky villas' : x.name}</b></button>)}
      </div>
      <section className="phone-tower">
        <div className="phone-floor"><img src={media(`plan/${on}/mini.webp`)} alt="" /><span><small>{tagOf(f, at)}</small><b>{f.card}</b></span></div>
        <div className="phone-open">
          {on === 'villa' ? <span className="stepper"><button aria-label="One level down" disabled={at <= FIRST_VILLA} onClick={() => set(at - 1)}><Icon name="minus" size={16} strokeWidth={2.2} /></button><b>{at}</b><button aria-label="One level up" disabled={at >= LAST_VILLA} onClick={() => set(at + 1)}><Icon name="plus" size={16} strokeWidth={2.2} /></button></span> : <span className="phone-line">{f.line}</span>}
          <button className="cream" onClick={() => enter(on, at)}>{on === 'villa' ? `Open level ${at}` : OPEN[on]}<Icon name="arrow" size={16} /></button>
        </div>
      </section>
    </>
  );
}
