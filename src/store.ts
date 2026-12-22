// What the page shows: the scene, the floor, the time of day, the room opened. The moves between scenes are run by
// director.ts, which sets `moving` while one is under way (the dots and panels wait for it).
import { create } from 'zustand';
import { useShallow } from 'zustand/react/shallow';
import { HOURS } from './config';
import type { FloorId } from './data/floors';

export type Scene = 'tower' | 'plan' | 'arrival';
export interface App {
  scene: Scene;
  floor: FloorId;
  level: number;              // the villa's storey, 6 to 50
  hour: number;               // the time on the slider
  hover: number | null;       // the storey under the pointer on the tower
  dot: string | null;         // the place under the pointer (its dot, or its line in the list)
  room: { floor: FloorId; id: string; view: number } | null;
  menu: boolean;              // "Choose a floor" is open
  booking: boolean;
  moving: null | 'enter' | 'leave' | 'change';
  going: null | FloorId | 'tower' | 'arrival';   // where a move is heading
  shift: number;              // how far the open floor has stepped aside for the list (pixels to the left)
  light: number | null;       // the tower's light while it meets a film: 0 by day, 1 in the evening (null: as the slider says)
  seen: boolean;              // the tower's picture has come
  intro: boolean;             // the opening glide is still running
  set: (p: Partial<App>) => void;
}
export const useApp = create<App>((set) => ({
  scene: 'tower', floor: 'villa', level: 38, hour: HOURS.to, hover: null, dot: null, room: null,
  menu: false, booking: false, moving: null, going: null, shift: 0, light: null, seen: false, intro: true,
  set: (p) => set(p)
}));
export const app = () => useApp.getState();
// some of its values, as one object: what uses it is drawn again only when one of them changes (not at every step of the slider)
export const usePick = <K extends keyof App>(...keys: K[]) => useApp(useShallow((s) => Object.fromEntries(keys.map((k) => [k, s[k]])) as Pick<App, K>));

// the time as the slider says it: 6:45 PM
export function clock(hour: number) {
  const m = Math.round(hour * 60 / 5) * 5, h = Math.floor(m / 60);
  return `${((h + 11) % 12) + 1}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}
export const isDark = (hour: number) => hour > 17.6;
// how far the tower's evening picture has come up over the one by day (0 to 1)
export const eveningOf = (hour: number) => { const t = Math.max(0, Math.min(1, (hour - 16.4) / 1.9)); return t * t * (3 - 2 * t); };
