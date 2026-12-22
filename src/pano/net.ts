// How fast this connection brings the showcase's files, measured from the pictures and films it has already
// fetched (the browser's own timings of them: no extra downloads). Over a slow connection the showcase asks for less
// at once, so the view on screen is never held up by files fetched ahead:
//   fast   as built: the next views' 4096 copies fetched ahead, the films out of a view loaded ahead and waited for
//   slow   (under FAST Mbit/s) the next views' small copies only; a film plays when it is already loaded, else the
//          walk goes at once; only the tour's next film is loaded ahead
//   crawl  (under CRAWL Mbit/s) as slow, and no film is loaded ahead at all
// ?net=fast, ?net=slow or ?net=crawl in the address sets it, to try.
const FAST = 6, CRAWL = 1.5;
export type Net = 'fast' | 'slow' | 'crawl';
const forced = /[?&]net=(fast|slow|crawl)/.exec(location.search)?.[1] as Net | undefined;
// the browser keeps 250 timings by default: room for a long visit, cleared when full (newer ones then count)
if (typeof performance !== 'undefined') {
  performance.setResourceTimingBufferSize?.(1500);
  performance.addEventListener?.('resourcetimingbufferfull', () => performance.clearResourceTimings());
}

// pictures timed by the viewer itself (bytes, ms from first byte to last): when the pictures come from another host
// (GitHub), the browser's timings of them carry no sizes
const own: { at: number; rate: number }[] = [];
// (only big ones: a small one is over in a few milliseconds, which read as hundreds of Mbit/s; and none that came in
// no time at all: the browser had kept it)
function timed(bytes: number, ms: number) {
  if (bytes < 400000 || ms < 60) return;
  own.push({ at: performance.now(), rate: (bytes * 8) / ms / 1000 });
  if (own.length > 20) own.shift();
}

// A picture or a film from the web, timed on its way. When the line fails for a moment it is asked for again, after half
// a second and then after two more; not when the host says that there is no such file.
// (low: fetched ahead, behind whatever else is on its way)
export async function grab(url: string, kind: 'image' | 'video', low = false): Promise<Blob> {
  for (let i = 1; ; i++) {
    let gone = false;
    try {
      const r = await fetch(url, low ? { priority: 'low' } : undefined), right = (r.headers.get('content-type') || '').startsWith(kind);
      if (!r.ok || !right) { gone = r.ok || (r.status < 500 && r.status !== 429); throw new Error(url); }
      const t0 = performance.now(), b = await r.blob(); timed(b.size, performance.now() - t0);
      return b;
    } catch (e) { if (gone || i === 3) throw e; await new Promise((q) => setTimeout(q, 500 * i * i)); }
  }
}

// Mbit/s over the files measured: each from its first byte to its last (so the wait before it starts does not count),
// the middle of the last few; undefined until one big enough to tell has come
export function mbps(): number | undefined {
  const all: { at: number; rate: number }[] = [...own];
  for (const e of performance.getEntriesByType('resource') as PerformanceResourceTiming[]) {
    if (!/\.(jpe?g|webp|mp4)(\?|$)/.test(e.name) || e.transferSize < 40000) continue;
    const ms = e.responseEnd - e.responseStart;
    if (ms > 0) all.push({ at: e.responseEnd, rate: (e.transferSize * 8) / ms / 1000 });
  }
  const rates = all.sort((a, b) => a.at - b.at).map((x) => x.rate);
  if (!rates.length) return undefined;
  const last = rates.slice(-5).sort((a, b) => a - b);
  return last[Math.floor(last.length / 2)];
}
// with ?debug, what it measures (window.__net())
if (typeof window !== 'undefined' && /[?&]debug/.test(location.search)) (window as unknown as { __net: () => unknown }).__net = () => ({ mbps: mbps(), net: net() });
// room to fetch what may only be asked for later: a good line, and a visitor who has not asked for less
export const roomy = () => net() === 'fast' && (mbps() ?? 0) > 15 && !(navigator as { connection?: { saveData?: boolean } }).connection?.saveData;
export function net(): Net {
  if (forced) return forced;
  const m = mbps();
  if (m === undefined) return 'fast';
  return m < CRAWL ? 'crawl' : m < FAST ? 'slow' : 'fast';
}
