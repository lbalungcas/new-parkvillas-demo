// "Choose a floor": the floors, the open one with its rooms by number.
import { Fragment, memo, useEffect, useRef } from 'react';
import { FIRST_VILLA, floorById, FLOORS, LAST_VILLA, levelName, MEZZANINE, type FloorId } from '../data/floors';
import { enter, prepare } from '../stage/director';
import type { Viewport } from '../stage/fit';
import { app, useApp, usePick } from '../store';
import { Icon } from './icons';

export const FloorPicker = memo(function FloorPicker({ v }: { v: Viewport }) {
  const s = usePick('scene', 'moving', 'going', 'floor', 'level', 'menu'), over = useApp((q) => (q.menu ? q.dot : null)), to = s.moving === 'change' ? (s.going as FloorId) : s.floor, f = floorById(to), box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!s.menu) return;
    const away = (e: PointerEvent) => { if (!box.current?.contains(e.target as Node)) useApp.setState({ menu: false }); };
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape' && !app().room) useApp.setState({ menu: false }); };
    window.addEventListener('pointerdown', away); window.addEventListener('keydown', esc);
    return () => { window.removeEventListener('pointerdown', away); window.removeEventListener('keydown', esc); };
  }, [s.menu]);
  const near = (id: FloorId, now = false) => { if (id !== s.floor && !s.moving) prepare(id, undefined, now); };
  if (s.scene !== 'plan' && s.moving !== 'change') return null;
  return (
    <div className={'picker' + (s.menu ? ' open' : '')} ref={box}>
      <button className="picker-head" aria-expanded={s.menu} onClick={() => useApp.setState({ menu: !s.menu, dot: null })}><b>Choose a floor</b>{to !== 'villa' && <i>{f.key}</i>}<span>{to === 'villa' ? levelName(f, s.level) : f.short}</span><Icon name="down" size={14} strokeWidth={2.2} /></button>
      {s.menu && (
        <div className="picker-body">
          {FLOORS.map((g) => (
            <Fragment key={g.id}>
            <section className={g.id === to ? 'on' : ''}>
              <button className="floor-row" data-to={g.id} onClick={() => { if (g.id !== s.floor) enter(g.id); }} onPointerEnter={() => near(g.id)} onPointerDown={() => near(g.id, true)}><i>{g.key}</i><b>{g.name}</b><small>{g.storey}</small><Icon name={g.id === to ? 'minus' : 'plus'} size={14} strokeWidth={2} /></button>
              {g.id === to && !s.moving && (
                <div className="rooms">
                  {g.id === 'villa' && (
                    <div className="storey"><span>Every villa takes a whole floor</span><button aria-label="One level down" disabled={s.level <= FIRST_VILLA} onClick={() => useApp.setState({ level: s.level - 1 })}><Icon name="minus" size={13} strokeWidth={2.2} /></button><b>{s.level}</b><button aria-label="One level up" disabled={s.level >= LAST_VILLA} onClick={() => useApp.setState({ level: s.level + 1 })}><Icon name="plus" size={13} strokeWidth={2.2} /></button></div>
                  )}
                  {g.places.map((p) => (
                    <button key={p.id} className={over === p.id ? 'over' : ''} onPointerEnter={(e) => { if (e.pointerType !== 'touch') useApp.setState({ dot: p.id }); }} onPointerLeave={() => useApp.setState({ dot: null })}
                      onClick={() => useApp.setState({ room: { floor: g.id, id: p.id, view: 0 }, dot: null, menu: !v.phone })}><i>{p.no}</i>{p.name}</button>
                  ))}
                  {g.id === 'deck' && <p>Also inside: yoga, pilates and the fitness gym. Their 360° views are still to come.</p>}
                </div>
              )}
            </section>
            {g.id === 'ground' && <div className="floor-row quiet"><i /><b>{MEZZANINE.name}</b><small>{MEZZANINE.storey}</small></div>}
            </Fragment>
          ))}
        </div>
      )}
    </div>
  );
});
