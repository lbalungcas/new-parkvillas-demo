// The helper thread of unpack.ts: unpacks a picture and hands it over as it is, without a copy.
// ready: drawn once here, on a canvas of its own, which puts it on the graphics card; the page then only has to show it.
// (Chrome and its relatives, where it takes half the work off the page while the slider moves. Elsewhere the picture goes over as it is)
const CARD = /Chrome\//.test(navigator.userAgent);
interface Ask { id: number; blob: Blob; how?: ImageBitmapOptions; cut?: [number, number, number, number]; ready?: boolean }
const page = self as unknown as { onmessage: (e: MessageEvent<Ask>) => void; postMessage: (m: unknown, t?: Transferable[]) => void };
const onCard = (i: ImageBitmap) => {
  try {
    const c = new OffscreenCanvas(i.width, i.height); c.getContext('2d', { alpha: false })!.drawImage(i, 0, 0);
    const o = c.transferToImageBitmap(); i.close(); return o;
  } catch { return i; }
};
page.onmessage = async ({ data: { id, blob, how, cut, ready } }) => {
  try {
    let img = await (cut ? createImageBitmap(blob, ...cut, how) : createImageBitmap(blob, how)); if (ready && CARD) img = onCard(img);
    page.postMessage({ id, img }, [img]);
  } catch { page.postMessage({ id }); }      // (the page then tries for itself)
};
export {};
