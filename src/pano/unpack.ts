// Pictures unpacked by a helper thread. The browser does the unpacking off to the side anyway, but then hands a large one
// over with work of its own on the page's thread: a fiftieth of a second for an 8192 picture, a tenth on a slow computer,
// in which nothing moves. Where there is no helper, or it does not answer, the page does it itself.
type Cut = [x: number, y: number, w: number, h: number];
const here = (blob: Blob, how?: ImageBitmapOptions, cut?: Cut) => (cut ? createImageBitmap(blob, ...cut, how) : createImageBitmap(blob, how));
const LONG = 15000;

let helper: Worker | null | undefined, last = 0;
const asked = new Map<number, { done: (i: ImageBitmap) => void; self: () => void }>();
function thread(): Worker | null {
  if (helper !== undefined) return helper;
  try {
    helper = new Worker(new URL('./unpacker.ts', import.meta.url), { type: 'module' });
    helper.onmessage = ({ data }: MessageEvent<{ id: number; img?: ImageBitmap }>) => {
      const a = asked.get(data.id); asked.delete(data.id);
      if (!a) data.img?.close(); else if (data.img) a.done(data.img); else a.self();
    };
    helper.onerror = () => { helper = null; const all = [...asked.values()]; asked.clear(); for (const a of all) a.self(); };
  } catch { helper = null; }
  return helper;
}

// cut: only this part of the picture; ready: put on the graphics card there as well, for a picture without see-through parts that a canvas is going to show
export function unpack(blob: Blob, { how, cut, ready }: { how?: ImageBitmapOptions; cut?: Cut; ready?: boolean } = {}): Promise<ImageBitmap> {
  const t = thread(); if (!t) return here(blob, how, cut);
  return new Promise((ok, no) => {
    const id = ++last, self = () => { clearTimeout(late); here(blob, how, cut).then(ok, no); };
    const late = setTimeout(() => { if (asked.delete(id)) self(); }, LONG);
    asked.set(id, { done: (i) => { clearTimeout(late); ok(i); }, self });
    t.postMessage({ id, blob, how, cut, ready });
  });
}
