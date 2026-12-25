# Park Villas, interactive 3D floors

Choose a floor on the tower, watch the storeys above lift away, look into the open floor from above, move from midday to
evening, and step into every room in 360.

Online: https://parkvillas-demo.netlify.app

![The tower in the evening, with the names of its floors](docs/tower.jpg)

| | |
|---|---|
| ![The sky villa in the evening](docs/villa-evening.jpg) | ![The Main Amenity Deck by day](docs/deck-day.jpg) |
| ![Interior Amenities, the spa, in the evening](docs/spa-evening.jpg) | ![Lounge & Dining in the evening](docs/lounge-evening.jpg) |
| ![A 360 with the floor's plan in its corner](docs/room.jpg) | ![The ground floor in the evening](docs/ground-evening.jpg) |

| Floor | | 360 places |
|---|---|---|
| Levels 6 to 50 | Sky villas, one to a floor | 21 |
| Level 4, the 6th floor | Main Amenity Deck | 16 |
| Level 3, the 5th floor | Interior Amenities (spa) | 8 |
| Level 2, the 4th floor | Function Rooms | 3 |
| Level 1, the 3rd floor | Lounge & Dining | 6 |
| 2nd floor | Mezzanine: named, does not open | |
| Ground floor | Porte cochere, lobby | 9 |

## Run it

Node.js 22 is what it was made with; 20.19 or newer works too.

```
npm install
npm run build
npm run preview        then open the address it shows, usually http://localhost:4173
```

On Windows a double-click on `Open Park Villas.cmd` does all three, and builds the site anew when something was changed. To see it on a phone in the same Wi-Fi: `npm run preview -- --host`.
To work on it: `npm run dev`.

## What it does

- **The tower.** The opening draws back from the lit storeys until the whole building stands over the city at dusk. Clouds drift behind it, cars go along the
  avenue. Point at any of the 45 villa floors, at the pool deck or at a level below it: it lights up along its real edges, and a card says what is there.
  The names beside the tower do the same. Here it is always evening; whoever left a floor by day sees dusk fall on the way back.
- **Lift-off.** A click, and the building above lifts away while the camera rises over the open floor; the same backwards on the way out.
  From one floor to another, the next one is lowered into place. A click made meanwhile is not lost: it is carried out right after.
- **The open floor.** 63 numbered places on six floors, a list with every one of them, and a stepper for the villa's level.
- **Midday to evening.** A slider from 12:20 PM to 6:45 PM, with the real path of the sun over Makati, the lamps coming on after five.
- **360 views.** Every room from where its panorama was taken, several views to a room, furnished or bare, full screen. In the corner lies the floor's plan: it
  marks where one stands, a beam turns along with the view, and every other place is a click away. A click on the plan makes it large.
- **Phones** have a layout of their own, upright and sideways, with the floors beside the tower as in a lift. The arrow keys, Enter and Escape work too.
- **Every view has its own address** (`#villa-38`, `#villa-38/living`, `#deck`, `#spa/pool`, `#rooms`, `#lounge`, `#ground/arrival`), so any of them can be sent to somebody.

## Built to run smoothly

- The films run at 60 pictures a second and keep step with the screen: each of their pictures is shown once.
- What a visitor is about to ask for is fetched and unpacked before it is asked for, with an eye on how fast the line is. Should a film still come late, the
  zoom slows and waits for it, and without one there is a plain zoom and fade.
- Blurred backgrounds are painted once on a small canvas instead of being blurred anew sixty times a second.
- The graphics card builds its drawing programs while the page opens, not at the first click (`src/stage/Rehearsal.tsx`).
- A helper thread unpacks the pictures and, for the open floors, puts them on the graphics card as well; the 360s go there in strips. So nothing on the screen stands still for them.
- A browser keeps the pictures and films for good, and fetches a floor or the films anew at once when they were changed: their addresses carry the version of their folder.
- When a browser drops what lay on the graphics card, as phones do while a page is out of sight, the floor is drawn anew on coming back.
- Where there is no graphics card to draw with (a remote desktop, a browser with it switched off), the site draws less: the clouds stand still, the floor plan has fewer pixels.

`node studio/tests/smooth.mjs` goes through a whole visit in a real browser window and tells how many pictures came late, step by step; it can also play
a phone, a slower processor, a slower line or a screen with more pixels (see its first lines).

## Put it online

`npm run build` writes plain files to `dist`; any web host can serve that folder, at any address. For Netlify, `netlify.toml` has the settings.
There, whatever is merged to `main` goes online by itself within a few minutes. If a merge does not show up in the site's list of deploys (GitHub's notice of it
can get lost), "Trigger deploy" above that list builds it.
With `PV_SITE=https://the-address` in the environment (Netlify gives it by itself), the link shows a picture when it is sent in a chat.
The pictures and films (`public/media`) are most of its size. To serve them from another host, build with its address:

```
PV_MEDIA=https://example.com/park-villas-media/ npm run build
```

`dist` then holds only the page and its code, about 0.5 MB. The panoramas of the ground floor, the deck and the villa come from GitHub Pages
(`lbalungcas.github.io/parkvillas`; `PV_PANOS` points elsewhere), those of the levels 1 to 3 and of the juice bar are in `public/media/pano`.

## Set the booking contact

`src/config.ts`, at the top: fill in `url` (a booking page), `email` or `phone`. Until then "Book a viewing" opens a small panel that says what the
visitor is asking about and lets them copy it.

## Where the pictures come from

- **Panoramas:** the project's own 360 renders, as they are (8192 x 4096).
- **Tower:** the official "View from Ayala Triangle". By day it is that picture; the evening is the same picture relit.
- **Open floors:** rendered in Blender from the floor plans, the official plan renders and the 360s. The amenity deck is built on its detailed floor plan: every wall,
  bed, tree and chair stands where the plan has it, on the plan's own surfaces with the daylight taken out of them, so that they can be lit for any hour. Heights come from the 360s.
  The levels 1 to 3 follow the plans of their 360s' shot lists, with what the 360s show in their colours and materials. Where a camera stood was worked out from the 360 itself.
- **Films:** rendered from the same 3D floors, so each one starts on exactly the tower picture and ends on exactly the plan that takes over from it.

## Folders

```
src/stage     the open floor: pictures by the hour, films, how they fit the screen, the moves between views (director.ts)
src/tower     the tower, what moves around it, and picking a floor on it
src/ui        bars, floor list, slider, 360 window and the plan in it, booking
src/pano      the 360 viewer
src/data      floors, places, tower storeys, list of films
public/media  the pictures and films the site shows
studio/tools  the scripts that made them (Blender 5.2, Python 3.10, ffmpeg)
studio/tests  visits by script: computer, phone, tablet, keyboard, the opening, the ways back to the tower, every way between two floors, the plan in the 360s, coming back from another tab, Safari's engine, every 360, cut-off words and signs at ten sizes of screen, smoothness (node studio/tests/all.mjs)
studio/source the tower picture in the evening, two versions
```

### Making the pictures again

The scripts expect the source material beside this folder (see `studio/tools/pvpaths.py`); their working files go to `studio/work`, some 20 GB.

1. `01` to `16` build the villa, the deck, the ground floor and the city in Blender and set the evening light. For the deck, `14-deck-surfaces.py` first takes the surfaces and outlines out
   of its floor plan and `14-deck-pieces.py` cuts them into levels. `17-podium-plans.py` reads the plans of the levels 1 to 3, the three `18` scripts build them (`lounge` first, the others take over its terrace).
2. `20-render-all.sh` renders the light of sun, sky and lamps separately; `21-plan-pictures.py` mixes them into the 24 hours of each floor.
3. `48-tower-picture.py` prepares the opening picture; `47-tower-camera.py` works out where it was taken from and where each floor lies on it; `49-sky.py`
   makes the small files its moving sky needs.
4. `40-film-parts.py` prepares the tower's storeys, `43-films.sh` makes all films (about eight hours on an RTX 2060; it keeps what is there, so it can be stopped and
   started again); `46-film-list.py` puts them where the app finds them.
5. `30-app-data.mjs` (`npm run data`) writes the places the app reads and the direction each 360 opens in; `31-card-pictures.py`, `32-small-pictures.py`
   and `33-map-pictures.py` make the small pictures, `34-panoramas.py` the three sizes of the 360s in `public/media/pano`.

A film that is missing from `src/data/films.json` is replaced by a plain zoom and fade, so the site works at every stage.
