// "Book a viewing". Where it goes is set in src/config.ts; until then it says what is being asked for, to copy.
import { useEffect, useRef, useState } from 'react';
import { BOOKING } from '../config';
import { floorById, placeOf } from '../data/floors';
import { useApp, usePick } from '../store';
import { useReturnFocus } from './focus';
import { Icon } from './icons';

// (a page opened from a plain http address, like this computer's on the home network, has no clipboard: there the old way)
async function copy(text: string, near: HTMLElement) {
  try { await navigator.clipboard.writeText(text); return true; } catch {
    const t = document.createElement('textarea'); t.value = text; t.readOnly = true; t.style.cssText = 'position:fixed;opacity:0;pointer-events:none'; near.append(t); t.select();
    try { return document.execCommand('copy'); } catch { return false; } finally { t.remove(); near.focus(); }
  }
}

export function Booking() {
  const s = usePick('room', 'floor', 'scene', 'level'), first = useRef<HTMLButtonElement>(null), [copied, setCopied] = useState(false);
  const f = floorById(s.room?.floor ?? s.floor), place = s.room && placeOf(s.room.floor, s.room.id), inside = s.scene === 'plan' || s.room;
  const what = [inside ? (f.id === 'villa' ? `Sky villa, floor ${s.level}` : f.name) : 'Park Villas, Makati', place?.name].filter(Boolean).join(' · ');
  const text = `Viewing request: Park Villas, Makati${inside ? ` (${what})` : ''}`, set = BOOKING.url || BOOKING.email || BOOKING.phone;
  const close = () => useApp.setState({ booking: false });
  useReturnFocus();
  useEffect(() => { first.current?.focus(); const k = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }; window.addEventListener('keydown', k, true); return () => window.removeEventListener('keydown', k, true); }, []);
  return (
    <div className="booking" onPointerDown={(e) => { if (e.target === e.currentTarget) close(); }}>
      <div role="dialog" aria-modal="true" aria-label="Book a viewing">
        <button className="round dark" aria-label="Close" ref={first} onClick={close}><Icon name="close" size={16} strokeWidth={2} /></button>
        <small>Book a viewing</small><h2>{what}</h2>
        <p>{set ? 'Tell the sales team which floor you would like to see. They will arrange a time with you.' : 'Copy these details and send them to your Park Villas property specialist to arrange a time.'}</p>
        <div className="booking-ways">
          {BOOKING.url && <a className="cream" href={BOOKING.url} target="_blank" rel="noreferrer">Choose a time</a>}
          {BOOKING.email && <a className="cream" href={`mailto:${BOOKING.email}?subject=${encodeURIComponent(text)}`}>Send an email</a>}
          {BOOKING.phone && <a className="cream" href={`tel:${BOOKING.phone.replace(/[^+\d]/g, '')}`}>Call {BOOKING.phone}</a>}
          <button className={set ? 'plain' : 'cream'} onClick={async (e) => { if (await copy(text, e.currentTarget)) { setCopied(true); setTimeout(() => setCopied(false), 2400); } }}><Icon name={copied ? 'check' : 'copy'} size={15} />{copied ? 'Copied' : 'Copy details'}</button>
        </div>
      </div>
    </div>
  );
}
