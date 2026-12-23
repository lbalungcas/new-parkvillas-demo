// What the page shows: the scene, the floor, the time of day, the room opened. The moves between scenes are run by
// director.ts, which sets `moving` while one is under way (the dots and panels wait for it).
import { create } from 'zustand';
import { useShallow } from 'zustand/react/shallow';
import { HOURS } from './config';
import type { FloorId } from './data/floors';

export type Scene = 'tower' | 'plan';
export interface App {
  scene: Scene;
  floor: FloorId;
  level: number;              // the villa's storey, 6 to 50
  hour: number;               // the time on the slider (at the tower it is always evening)
  hover: number | null;       // the storey under the pointer on the tower
  dot: string | null;         // the place under the pointer (its dot, or its line in the list)
  room: { floor: FloorId; id: string; view: number } | null;
  menu: boolean;              // "Choose a floor" is open
  booking: boolean;
  moving: null | 'enter' | 'leave' | 'change';
  going: null | FloorId | 'tower';   // where a move is heading
  next: null | FloorId | 'tower';    // what was asked for while it runs: that comes right after it
  shift: number;              // how far the open floor has stepped aside for the list (pixels to the left)
  seen: boolean;              // the tower's picture has come
  intro: boolean;             // the opening glide is still running
  back: boolean;              // the tower still draws back after a floor was left (a floor can be picked on it all the while)
  set: (p: Partial<App>) => void;
}
export const useApp = create<App>((set) => ({
  scene: 'tower', floor: 'villa', level: 38, hour: HOURS.to, hover: null, dot: null, room: null,
  menu: false, booking: false, moving: null, going: null, next: null, shift: 0, seen: false, intro: true, back: false,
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
