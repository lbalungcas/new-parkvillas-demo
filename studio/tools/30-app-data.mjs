// The app's places: every numbered dot, its 360s and where it lies on the plan pictures.
// Read from the showcase's own data (camera positions and headings found from the exact 360s) and, for the podium's three floors and
// the juice bar, from podium-cams.json; written to src/data/places.json. Run again after changing names here:  npm run data
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, '../..');
const SHOW = process.env.PV_SHOWCASE ?? path.join(ROOT, '../parkvillas-showcase/src');
const read = (f) => JSON.parse(fs.readFileSync(path.join(SHOW, 'data', f), 'utf8'));
const panoNav = read('panoNav.json'), gfNav = read('gfNav.json'), gfPlan = read('gfPlan.json'), deckNav = read('deckNav.json');
const podium = JSON.parse(fs.readFileSync(path.join(HERE, 'podium-cams.json'), 'utf8'));

// The camera each plan picture was rendered with (the 'view' notes of the Blender scenes): metres above the floor,
// pixels per metre at the floor for a picture 1920 wide, and the point straight below it.
const PODIUM = { height: 62, ppm: 28, cx: -15, cy: 0.3 };
const VIEW = {
  ground: { height: 62, ppm: 30, cx: -6.4, cy: 0.2 },
  lounge: PODIUM, rooms: PODIUM, spa: PODIUM,
  deck: { height: 62, ppm: 1920 / 77.5, cx: 6.2, cy: 0.5 },
  villa: { height: 62, ppm: 35, cx: 0, cy: 0 }
};
// metres on the floor (x right, y up the plan) to a point of the 1920 x 1080 picture; dots float a metre up
const at = (floor, x, y, z = 1) => {
  const v = VIEW[floor], k = v.ppm * v.height / (v.height - z);
  return [Math.round((960 + (x - v.cx) * k) * 10) / 10, Math.round((540 - (y - v.cy) * k) * 10) / 10];
};

// Each floor's own coordinates to metres round the tower's middle (the three plans lie exactly over one another)
const villaCam = (n) => { const c = panoNav[n]; return { x: (c.x - 1178) / 58, y: (678 - c.y) / 58, h: c.h, look: [c.look ?? 180, -6] }; };
const groundCam = (n) => { const c = gfPlan.cams[n]; return { x: (c.mx * 3.17 - 3054) / 101.2, y: (1805 - c.my * 3.17) / 101.2, h: c.mh, look: LOOK_GROUND[n] ?? gfNav.stops.find((s) => s.id === n).look }; };
const podiumCam = (floor) => (n) => { const c = podium[floor].find((q) => q.n === n), l = LOOK_PODIUM[floor][n]; return { x: c.x, y: c.y, up: c.up, tall: c.h, look: l, fov: l[2] }; };
const deckCam = (n) => { if (n > 26) return podiumCam('juice')(n - 26); const c = deckNav.stops.find((s) => s.id === n); return { x: (c.mx - 1066) / 35.2, y: (648 - c.my) / 35.2, h: c.h, look: LOOK_DECK[n] ?? c.look, fov: c.fov }; };

// Where the views rest: degrees into the picture from its left edge, up or down, and how wide. Mostly the showcase's
// framed views (src/showcase/tour.ts); the terraces, whose first look there is the open view, show themselves here
// as well: the planters, the table, the armchairs, the daybed. After a change: npm run data, then 31-card-pictures.py
const LOOK = {
  2: [180, -3], 3: [180, -4], 4: [178, -9, 88], 5: [196, -12, 88], 7: [180, -10], 16: [200, -6], 25: [150, -10], 29: [236, -12, 88], 24: [180, -4], 34: [172, -8],
  40: [178, -6], 22: [182, -4], 20: [165, -4], 23: [175, -4], 31: [180, -4], 33: [165, -4], 36: [160, -6], 39: [172, -4], 42: [110, -6],
  13: [232, -9], 9: [252, -12], 15: [262, -12], 27: [260, -11], 38: [85, -11], 41: [214, -9], 18: [122, -9], 19: [285, -16, 92], 37: [108, -8]
};
const LOOK_GROUND = { 9: [95, -6], 12: [268, -6] };   // the desk and its lit shelves; down the lobby, lifts on either side
const LOOK_DECK = { 4: [164, -10], 12: [136, -9] };   // the daybed; the loungers in the water
const LOOK_PODIUM = {
  lounge: { 1: [215, -5, 92], 2: [185, -8], 3: [165, -8], 4: [165, -4], 5: [215, -8], 6: [118, -7], 7: [318, -7], 8: [106, -8, 100], 9: [75, -8], 10: [335, -8] },
  rooms: { 1: [172, -5], 2: [165, -8, 90], 3: [205, -7, 90], 4: [178, -8], 5: [160, -9, 92], 6: [176, -8], 7: [170, -6] },
  spa: { 1: [165, -5], 2: [325, -4, 92], 3: [185, -8, 92], 4: [165, -4], 5: [172, -6], 6: [235, -10, 104], 7: [215, -12, 90], 8: [140, -12, 90], 9: [185, -9], 10: [180, -8] },
  juice: { 1: [192, -6], 2: [120, -7], 3: [165, -12, 96] }
};

// id, name, what it is (from rooms.json: areas and features), its 360s with the main one first, its thumbnail
const VILLA = [
  ['lobby', 'Private lift lobby', '34 m² · Two private lifts', [2, 1]],
  ['living', 'Grand Living', '60 m² · 3.4 m ceiling', [4, 3, 12]],
  ['living-terrace', 'Living terrace', '23 m² · Frameless glass rail', [13]],
  ['dining', 'Formal dining', '29 m² · Seats twelve', [5, 11, 8]],
  ['kitchen', 'Show kitchen', '21 m² · Quartzite island', [7, 6]],
  ['dining-terrace', 'Dining terrace', '17 m² · Table for six', [9]],
  ['service-kitchen', 'Service kitchen', '19 m² · Own service lift', [10]],
  ['salon', 'Salon', '46 m² · Curved sofa, bar console', [16, 17, 14]],
  ['salon-terrace', 'Salon terrace', '15 m² · Outdoor lounge for six', [15]],
  ['flex', 'Flex lounge', '20 m² · Reading corner', [18, 19]],
  ['gallery', 'Gallery', '30 m² · To the bedroom wing', [22, 20]],
  ['bed4', 'Bedroom four', '15 m² · Shower room ensuite', [21]],
  ['primary', 'Primary bedroom', '32 m² · King bed and lounge', [25, 26, 28, 23]],
  ['primary-bath', 'Primary ensuite', '17 m² · Freestanding bath', [29, 30]],
  ['primary-closet', 'Dressing room', '12 m² · Glass wardrobes', [24]],
  ['primary-terrace', 'Primary terrace', '22 m² · Daybed and lounge', [27]],
  ['bed2', 'Bedroom two', '27 m² · Desk and chaise', [34, 35, 36, 33, 32]],
  ['bed2-bath', 'Bedroom two ensuite', '8 m² · Walk-in shower', [37]],
  ['bed2-terrace', 'Bedroom two terrace', '22 m² · Outdoor seating', [38]],
  ['bed3', 'Bedroom three', '16 m² · Own terrace', [40, 42, 39, 31]],
  ['bed3-terrace', 'Bedroom three terrace', '5 m² · Planted, city view', [41]]
];
const GROUND = [
  ['porte', 'The porte cochere', 'Covered arrival court', [1]],
  ['water', 'The water garden', 'Rocks in still water', [2]],
  ['court', 'The drive-in court', 'Stone paving, tropical beds', [3]],
  ['entrance', 'The entrance', 'Bronze doors to the lobby', [5, 4]],
  ['arrival', 'The arrival lobby', 'Straight in from the drive', [6]],
  ['lounge', 'The arrival lounge', 'Curved sofa, raised floor', [7, 8]],
  ['reception', 'The reception desk', 'Dark stone, lit shelves', [9]],
  ['lifts', 'The lift corridor', 'Curved oak walls', [11, 10]],
  ['lift-lobby', 'The lift lobby', 'Lifts to the residences', [12]]
];
const DECK = [
  ['terrace', 'The pool terrace', 'Green stone, low sofas', [1]],
  ['lounge', 'The terrace lounge', 'Sofas by the planters', [2]],
  ['cabana', 'The cabana', 'Daybed under a curved roof', [4, 3]],
  ['ramp', 'The poolside ramp', 'Down to the lower deck', [5]],
  ['sun-deck', 'The lower sun deck', 'Below the infinity edge', [7, 6, 8]],
  ['pool-head', 'The head of the pool', 'The whole length of water', [9]],
  ['pavilion', 'The garden pavilion', 'Four chairs in the shade', [10]],
  ['north-terrace', 'The north terrace', 'Between garden and pool', [11]],
  ['ledge', 'The pool ledge', 'Loungers in the water', [12]],
  ['north-walk', 'The north garden walk', 'Along the green wall', [14, 13, 15]],
  ['pet-park', 'The pet park', 'Lawn, play ramp, lookout', [18, 16, 17, 19]],
  ['steps', 'The lawn steps', 'Curved stone seats', [20]],
  ['seating', 'The garden seating', 'Under the trees', [21, 22]],
  ['south-walk', 'The south garden walk', 'Past the south entrance', [24, 23]],
  ['flowers', 'The flower garden', 'Hanging blooms', [25, 26]],
  ['juice-bar', 'The juice bar', 'Marble counter, green sofas', [27, 29, 28]]      // (its three 360s are numbered on after the deck's 26)
];
// the podium's floors, named as on their shot lists
const LOUNGE = [
  ['arrival', 'The arrival', 'Art wall, two armchairs', [1]],
  ['lounge', 'The lounge', 'Curved sofas, lit ceiling', [2, 7, 3]],
  ['bar', 'The bar', 'Stone counter, tub chairs', [5, 6]],
  ['terrace', 'The terrace', 'Planters, stone tables', [8, 4]],
  ['dining', 'The dining room', 'One large timber table', [9]],
  ['kitchen', 'The show kitchen', 'Dark stone island', [10]]
];
const ROOMS = [
  ['lobby-lounge', 'The lobby lounge', 'Sofas behind a timber arch', [1, 2]],
  ['meeting', 'The meeting room', 'Long table, wide windows', [4, 3]],
  ['working', 'The working area', 'Six desks, whiteboards', [7, 5, 6]]
];
const SPA = [
  ['lift-lobby', 'The lift lobby', 'Timber walls, slate floor', [1]],
  ['reception', 'The spa reception', 'Beside the curved stair', [2]],
  ['hallway', 'The wet spa hallway', 'Curved walls, lit from below', [4, 5]],
  ['pool', 'The thermal pool', 'With a cold plunge pool', [6]],
  ['steam', 'The steam room', 'Dark mosaic benches', [7]],
  ['sauna', 'The sauna', 'Curved benches, a window', [8]],
  ['lounge', 'The spa lounge', 'Daybeds along the window', [3]],
  ['treatment', 'The double treatment room', 'Two beds, own bathroom', [9, 10]]
];

const round = (v, n = 1) => Math.round(v * 10 ** n) / 10 ** n;
function places(floor, list, cam, file, thumb, bare) {
  return list.map(([id, name, sub, cams], i) => {
    const m = cam(cams[0]), p = at(floor, m.x, m.y);
    return {
      no: String(i + 1).padStart(2, '0'), id, name, sub, at: p, thumb: thumb(id, cams[0]),
      views: cams.map((n) => {
        const c = cam(n), l = (floor === 'villa' && LOOK[n]) || c.look;
        // up: the plan direction (clockwise from the top of the plan) that the picture's left edge looks in; tall: how high the lens stood, where not at 1.42 m
        return { cam: n, pano: file(n), ...(bare?.(n) ? { bare: bare(n) } : {}), at: at(floor, c.x, c.y), up: round(c.up ?? ((90 - c.h) % 360 + 360) % 360), ...(c.tall ? { tall: c.tall } : {}), look: [round(l[0]), round(l[1])], fov: l[2] ?? c.fov ?? 84 };
      })
    };
  });
}
const two = (n) => String(n).padStart(2, '0'), own = (floor, list, k) => places(floor, list, podiumCam(floor), (n) => `l${k}-${two(n)}`, (id) => `l${k}-${id}.jpg`);
const out = {
  views: VIEW,
  ground: places('ground', GROUND, groundCam, (n) => `gf${n}-d`, (_, n) => `gf${n}.jpg`),
  lounge: own('lounge', LOUNGE, 1), rooms: own('rooms', ROOMS, 2), spa: own('spa', SPA, 3),
  deck: places('deck', DECK, deckCam, (n) => (n > 26 ? `l4-${two(n - 26)}` : `dk${n}-d`), (id, n) => (n > 26 ? `l4-${id}.jpg` : `dk${n}.jpg`)),
  villa: places('villa', VILLA, villaCam, (n) => `c${n}-d`, (id) => `${id}.jpg`, (n) => (n === 1 ? '' : `c${n}-b`)),
  // rooms without a 360 of their own: only named on the plan (the deck's by their places on its drawing, the others' on the plan picture)
  named: {
    deck: [['Yoga', 290, 150], ['Pilates', 660, 215], ['Changing rooms', 1160, 190], ['Fitness gym', 250, 960], ['Lifts', 1145, 618], ['Administration', 1160, 990], ['Feature stair', 262, 425]]
      .map(([name, u, v]) => { const px = 440 + u / 1.4484, py = 210 + v / 1.4484; return { name, at: at('deck', (px - 1066) / 35.2, (648 - py) / 35.2) }; }),
    lounge: [{ name: 'Service kitchen', at: [752, 218] }, { name: 'Lifts', at: [1470, 537] }],
    rooms: [{ name: 'GM\u2019s office', at: [752, 640] }, { name: 'Pantry', at: [712, 736] }, { name: 'Lifts', at: [1470, 537] }],
    spa: [{ name: 'Sauna', at: [722, 246] }, { name: 'Steam', at: [722, 330] }, { name: 'Thermal pool', at: [908, 322] }, { name: 'Single treatment', at: [1125, 975] }]
  }
};
fs.writeFileSync(path.join(ROOT, 'src/data/places.json'), JSON.stringify(out, null, 1));
for (const f of ['ground', 'lounge', 'rooms', 'spa', 'deck', 'villa']) console.log(f, out[f].length, 'places,', out[f].reduce((n, p) => n + p.views.length, 0), 'views:', out[f].map((p) => `${p.no} ${p.at.map(Math.round)}`).join(' | '));
