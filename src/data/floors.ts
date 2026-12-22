// The three floors that open, and the tower picture they are picked on.
// places.json is made by studio/tools/30-app-data.mjs from the exact camera positions of the 360s.
import data from './places.json';
import towerJson from './tower.json';

export type FloorId = 'ground' | 'deck' | 'villa';

// one 360: its picture, where it was taken on the plan picture (1920 x 1080), and which way it rests.
// up: the plan direction (degrees clockwise from the top of the plan) that the picture's left edge looks in
export interface RoomView { cam: number; pano: string; bare?: string; at: [number, number]; up: number; look: [number, number]; fov: number }
export interface Place { no: string; id: string; name: string; sub: string; at: [number, number]; thumb: string; views: RoomView[] }

export interface Floor {
  id: FloorId;
  key: string;      // the letter or number in the floor list
  nav: string;      // in the bar at the top
  name: string;     // in the floor list
  card: string;     // on the card beside the tower
  line: string;     // under it
  places: Place[];
  // the part of the plan picture that has to stay in sight: left, top, right, bottom
  safe: [number, number, number, number];
}

const D = data as unknown as {
  north: number;
  views: Record<FloorId, { height: number; ppm: number; cx: number; cy: number }>;
  ground: Place[]; deck: Place[]; villa: Place[];
  deckRooms: { name: string; at: [number, number] }[];
};

export const NORTH = D.north;           // the top of the plans, clockwise from true north
export const DECK_ROOMS = D.deckRooms;  // rooms inside the amenity deck, their 360s still to come

export const PLAN_W = 1920, PLAN_H = 1080;
export const FLOORS: Floor[] = [
  { id: 'ground', key: 'G', nav: 'Ground', name: 'Ground floor', card: 'Arrival & lobby', line: 'Porte cochere, lounge, lifts', places: D.ground, safe: [330, 112, 1480, 996] },
  { id: 'deck', key: '05', nav: 'Amenity deck', name: 'Amenity deck', card: 'Pool & gardens', line: 'Infinity pool, terrace, pet park', places: D.deck, safe: [60, 88, 1850, 962] },
  { id: 'villa', key: '06–50', nav: 'Sky villa', name: 'Sky villa', card: 'Full-floor sky villa', line: '610 m² · Four bedrooms', places: D.villa, safe: [245, 128, 1675, 952] }
];
export const floorById = (id: FloorId) => FLOORS.find((f) => f.id === id)!;
export const placeOf = (floor: FloorId, id: string | null) => (id ? floorById(floor).places.find((p) => p.id === id) ?? null : null);

// ---------------- the tower picture ----------------
// where its storeys lie on it (2731 x 1536), traced by studio/tools/47-tower-camera.py. edges: the white edges of its slabs from the crown
// down, each from its left end to its right (villa n lies between the edges 52-n and 53-n). The deck and the ground floor have an outline
// of their own. top, bot: at the tower's middle (mid)
type Spot = [number, number];
export interface Band { n: number; top: number; bot: number; left?: Spot; right?: Spot; dot?: Spot; low?: number; shape?: Spot[] }
export interface Edge { x0: number; x1: number; y: number[] }
export const TOWER = towerJson as unknown as { w: number; h: number; x0: number; x1: number; crown: number; foot: number; mid: number; floors: Band[]; edges: Edge[] };
export const FIRST_VILLA = 6, LAST_VILLA = 50;
export const bandOf = (n: number) => TOWER.floors.find((f) => f.n === n)!;
export const floorOfLevel = (n: number): FloorId | null => (n === 1 ? 'ground' : n === 5 ? 'deck' : n >= FIRST_VILLA && n <= LAST_VILLA ? 'villa' : null);
export const levelOfFloor = (f: FloorId, villa: number) => (f === 'ground' ? 1 : f === 'deck' ? 5 : villa);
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
// where its dot stands on the arrival page
export const dotOf = (b: Band): Spot => b.dot ?? [(TOWER.x0 + TOWER.x1) / 2, (yOn(TOWER.edges[52 - b.n], TOWER.mid) + yOn(TOWER.edges[53 - b.n], TOWER.mid)) / 2];
const within = ([x, y]: Spot, p: Spot[]) => { let o = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0]) o = !o; return o; };
// the storey at a point of the picture, or null. A little way beside the tower still counts; of the podium the upper half means the deck, the lower the ground floor
const REACH = 130;
export function levelAt(x: number, y: number): number | null {
  const deck = bandOf(5), ground = bandOf(1); if (within([x, y], deck.shape!)) return 5;
  if (x < TOWER.x0 - REACH || x > TOWER.x1 + REACH || y < yOn(TOWER.edges[52 - LAST_VILLA], x)) return null;
  for (let n = LAST_VILLA; n >= FIRST_VILLA; n--) if (y < yOn(TOWER.edges[53 - n], x)) return n;
  return y < deck.low! ? 5 : y < ground.low! + 8 ? 1 : null;
}

// the three places shown on the tower on the Arrival page: one on each floor, with where it is on the picture
export const SIGNATURE: { floor: FloorId; place: string; name: string; sub: string }[] = ([
  { floor: 'villa', place: 'living', sub: 'Full-floor sky villa' },
  { floor: 'deck', place: 'ledge', sub: 'Infinity pool, level 5' },
  { floor: 'ground', place: 'arrival', sub: 'Ground floor' }
] as const).map((q) => ({ ...q, name: placeOf(q.floor, q.place)!.name }));
