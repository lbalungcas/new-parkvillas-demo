// The arrival: the tower again, with one place on each floor to step into.
import { MEDIA } from '../config';
import { placeOf, SIGNATURE } from '../data/floors';
import { useApp } from '../store';
export function Arrival() {
  const dot = useApp((s) => s.dot);
  return (
    <section className="arrival">
      <small>Arrival</small><h1>Explore Park Villas <em>Makati</em></h1>
      <div className="arrival-cards">
        {SIGNATURE.map((s, i) => (
          <button key={s.place} className={dot === s.place ? 'on' : ''} onPointerEnter={(e) => { if (e.pointerType !== 'touch') useApp.setState({ dot: s.place }); }} onPointerLeave={() => useApp.setState({ dot: null })} onFocus={() => useApp.setState({ dot: s.place })} onBlur={() => useApp.setState({ dot: null })}
            onClick={() => useApp.setState({ room: { floor: s.floor, id: s.place, view: 0 }, dot: null })}>
            <img src={`${MEDIA}thumbs/${placeOf(s.floor, s.place)!.thumb}`} alt="" /><span><i>{String(i + 1).padStart(2, '0')}</i><b>{s.name}</b><small>{s.sub}</small></span>
          </button>
        ))}
      </div>
    </section>
  );
}
