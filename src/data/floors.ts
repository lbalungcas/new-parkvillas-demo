// The floors that open, from the street up, and the tower picture they are picked on.
// places.json is made by studio/tools/30-app-data.mjs from the exact camera positions of the 360s.
import data from './places.json';
import towerJson from './tower.json';

export type FloorId = 'ground' | 'lounge' | 'rooms' | 'spa' | 'deck' | 'villa';

// one 360: its picture, where it was taken on the plan picture (1920 x 1080), and which way it rests.
// up: the plan direction (degrees clockwise from the top of the plan) that the picture's left edge looks in; tall: the lens's height, if not 1.42 m
export interface RoomView { cam: number; pano: string; bare?: string; at: [number, number]; up: number; tall?: number; look: [number, number]; fov: number }
export interface Place { no: string; id: string; name: string; sub: string; at: [number, number]; thumb: string; views: RoomView[] }

export interface Floor {
  id: FloorId;
  n: number;        // its number on the tower picture (tower.json); a villa's is its level
  key: string;      // the letter or number in the floor list
  name: string;
  short: string;    // where there is little room
  level: string;    // the level it is on, and which floor of the building that is
  storey: string;
  card: string;     // on the card beside the tower
  line: string;     // under it
  places: Place[];
  named: { name: string; at: [number, number] }[];   // rooms without a 360, only named on the plan
  // the part of the plan picture that has to stay in sight: left, top, right, bottom
  safe: [number, number, number, number];
}

const D = data as unknown as Record<FloorId, Place[]> & {
  views: Record<FloorId, { height: number; ppm: number; cx: number; cy: number }>;
  named: Partial<Record<FloorId, Floor['named']>>;
};

export const PLAN_W = 1920, PLAN_H = 1080;
// (33-map-pictures.py reads their `safe` from here, a floor to a line)
const ALL: Omit<Floor, 'places' | 'named'>[] = [
  { id: 'ground', n: 1, key: 'G', name: 'Ground floor', short: 'Ground', level: '', storey: '', card: 'Lobby & lounge', line: 'Porte cochere, reception, lifts', safe: [330, 112, 1480, 996] },
  { id: 'lounge', n: 2, key: 'L1', name: 'Lounge & Dining', short: 'Lounge', level: 'Level 1', storey: '3rd floor', card: 'Lounge & Dining', line: 'Bar, show kitchen, terrace', safe: [505, 92, 1664, 980] },
  { id: 'rooms', n: 3, key: 'L2', name: 'Function Rooms', short: 'Rooms', level: 'Level 2', storey: '4th floor', card: 'Function Rooms', line: 'Meeting room, lobby lounge', safe: [505, 92, 1664, 980] },
  { id: 'spa', n: 4, key: 'L3', name: 'Interior Amenities', short: 'Spa', level: 'Level 3', storey: '5th floor', card: 'Interior Amenities', line: 'Spa, thermal pool, sauna', safe: [505, 92, 1664, 1030] },
  { id: 'deck', n: 5, key: 'L4', name: 'Main Amenity Deck', short: 'Deck', level: 'Level 4', storey: '6th floor', card: 'Main Amenity Deck', line: 'Infinity pool, gardens, juice bar', safe: [66, 78, 1866, 1000] },
  { id: 'villa', n: 0, key: '6–50', name: 'Sky villa', short: 'Villa', level: 'Level', storey: '', card: 'Full-floor sky villa', line: '610 m² · Four bedrooms', safe: [245, 128, 1675, 952] }
];
export const FLOORS: Floor[] = ALL.map((f) => ({ ...f, places: D[f.id], named: D.named[f.id] ?? [] }));
// the second floor is a mezzanine: shown, so that nobody misses it, but it does not open
export const MEZZANINE = { n: 0, name: 'Mezzanine', storey: '2nd floor' };
// "Level 4", "Level 38", nothing for the ground floor
export const levelName = (f: Floor, villa: number) => (f.id === 'villa' ? `${f.level} ${villa}` : f.level);
const joined = (...words: string[]) => words.filter(Boolean).join(' · ');
export const tagOf = (f: Floor, villa: number) => (f.id === 'ground' ? f.name : joined(levelName(f, villa), f.storey));      // "Level 4 · 6th floor"
export const titleOf = (f: Floor, villa: number) => joined(f.name, levelName(f, villa));                                   // "Main Amenity Deck · Level 4"
// the pixels of the plan picture to a metre, at the height of the dots
export const metre = (id: FloorId) => { const v = D.views[id]; return (v.ppm * v.height) / (v.height - 1); };
export const floorById = (id: FloorId) => FLOORS.find((f) => f.id === id)!;
export const placeOf = (floor: FloorId, id: string | null) => (id ? floorById(floor).places.find((p) => p.id === id) ?? null : null);

// ---------------- the tower picture ----------------
// where its storeys lie on it (2731 x 1536), traced by studio/tools/47-tower-camera.py. edges: the white edges of its slabs from the crown
// down, each from its left end to its right (villa n lies between the edges 52-n and 53-n). What is below the villas has an outline of its
// own: the ground floor 1, the mezzanine 0, the levels 1 to 4 as 2 to 5. top, bot: at the tower's middle (mid)
type Spot = [number, number];
export interface Band { n: number; top: number; bot: number; left?: Spot; right?: Spot; shape?: Spot[] }
export interface Edge { x0: number; x1: number; y: number[] }
export const TOWER = towerJson as unknown as { w: number; h: number; x0: number; x1: number; crown: number; foot: number; mid: number; floors: Band[]; edges: Edge[] };
export const FIRST_VILLA = 6, LAST_VILLA = 50;
export const bandOf = (n: number) => TOWER.floors.find((f) => f.n === n)!;
export const floorOfLevel = (n: number): FloorId | null => (n >= FIRST_VILLA && n <= LAST_VILLA ? 'villa' : ALL.find((f) => f.n === n && f.n > 0)?.id ?? null);
export const levelOfFloor = (f: FloorId, villa: number) => floorById(f).n || villa;
const along = (e: Edge): Spot[] => e.y.map((y, i) => [e.x0 + (e.x1 - e.x0) * i / (e.y.length - 1), y]);
const yOn = (e: Edge, x: number) => { const l = e.y.length - 1, u = Math.max(0, Math.min(1, (x - e.x0) / (e.x1 - e.x0))) * l, i = Math.min(l - 1, Math.floor(u)); return e.y[i] + (e.y[i + 1] - e.y[i]) * (u - i); };
// a storey's outline on the picture: a villa's from its upper left corner along the upper edge and back along the lower one
export const outlineOf = (b: Band): Spot[] => b.shape ?? [...along(TOWER.edges[52 - b.n]), ...along(TOWER.edges[53 - b.n]).reverse()];
// where a name to its left points to, and where the line to a card on its right begins
export function sideOf(b: Band, side: 'left' | 'right'): Spot {
  if (b[side]) return b[side]!;
  const e = [TOWER.edges[52 - b.n], TOWER.edges[53 - b.n]], i = side === 'left' ? 0 : e[0].y.length - 1, k = side === 'left' ? 'x0' : 'x1';
  return [(e[0][k] + e[1][k]) / 2, (e[0].y[i] + e[1].y[i]) / 2];
}
const within = ([x, y]: Spot, p: Spot[]) => { let o = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) o = !o; return o; };
// from which row to which an outline reaches at x (beside it: as at its end)
function rows(p: Spot[], x: number): Spot {
  const xs = p.map((q) => q[0]), u = Math.max(Math.min(...xs) + 2, Math.min(Math.max(...xs) - 2, x)), y: number[] = [];
  p.forEach((a, i) => { const b = p[(i + 1) % p.length]; if (a[0] > u !== b[0] > u) y.push(a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])); });
  return [Math.min(...y), Math.max(...y)];
}
// the storey at a point of the picture, or null. A little way beside the tower still counts (so many pixels of the picture)
export function levelAt(x: number, y: number, beside: number): number | null {
  if (within([x, y], bandOf(5).shape!)) return 5;
  if (x < TOWER.x0 - beside || x > TOWER.x1 + beside || y < yOn(TOWER.edges[52 - LAST_VILLA], x)) return null;
  for (let n = LAST_VILLA; n >= FIRST_VILLA; n--) if (y < yOn(TOWER.edges[53 - n], x)) return n;
  // the storeys below the deck, which bend down to the middle of the front
  let n = 5; for (const k of [4, 3, 2, MEZZANINE.n, 1]) if (y >= rows(bandOf(k).shape!, x)[0]) n = k;
  return n === MEZZANINE.n || (n === 1 && y > rows(bandOf(1).shape!, x)[1] + 10) ? null : n;
}
