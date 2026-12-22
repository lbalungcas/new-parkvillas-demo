// The furnished villa of the 3D map project as a model file for Blender (nothing in that project is changed).
//   1. in parkvillas-3d-v0.4-project/app:  npx vite --port 5191 --host 127.0.0.1
//   2. node 01-export-villa.cjs <folder with puppeteer-core> <out folder>
// Every mesh is named  <piece>|<material>, walls at full height, both finishes in one file (loose pieces start with "d:").
const path = require('path'), fs = require('fs');
const P = require(path.join(process.argv[2], 'node_modules', 'puppeteer-core'));
const OUT = process.argv[3];
const Z = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await P.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, protocolTimeout: 170000, args: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const p = await b.newPage(); await p.setViewport({ width: 900, height: 600 });
  p.on('pageerror', (e) => console.log('ERR', e.message.slice(0, 200)));
  await p.goto('http://127.0.0.1:5191/?debug#villa-38', { waitUntil: 'domcontentloaded' });
  await Z(14000);
  const info = await p.evaluate(async () => {
    const THREE = window.__THREE;
    const { GLTFExporter } = await import('/node_modules/three/examples/jsm/exporters/GLTFExporter.js');
    const lib = await import('/src/three/matlib.ts');
    const { useStore } = await import('/src/store.ts');
    const { ITEMS } = await import('/src/data/furniture.ts');
    useStore.setState({ walls: 'full', finish: 'dressed', showPins: false });
    await new Promise((r) => setTimeout(r, 2500));
    for (const id of ['wallCap', 'slabEdge', 'slabUnder', 'mullion', 'bronzeFrame', 'facadeGlass', 'railGlass', 'showerGlass', 'skirting', 'mirror', 'sheer', 'liftDoor']) lib.archMat(id).name = 'arch-' + id;
    const loose = new Set(ITEMS.filter((i) => i.finish !== 'both').map((i) => i.id)), known = new Set(ITEMS.map((i) => i.id));
    const root = window.__three.scene || window.__three.get().scene;
    root.updateMatrixWorld(true);
    const out = new THREE.Scene(); const names = [];
    root.traverse((o) => {
      if (!o.isMesh || !o.geometry.getAttribute('position') || !o.geometry.getAttribute('position').count) return;
      let q = o, vis = true, item = ''; while (q) { if (!q.visible) vis = false; if (!item && known.has(q.name)) item = q.name; q = q.parent; }
      if (!vis) return;
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      if (mats.some((m) => m.isShaderMaterial || m.colorWrite === false || (m.transparent && m.opacity < 0.03) || m.isShadowMaterial || m.isMeshBasicMaterial)) return;
      const g = o.geometry.clone();
      for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
      const m = new THREE.Mesh(g, o.material); m.applyMatrix4(o.matrixWorld);
      m.name = (item ? (loose.has(item) ? 'd:' : 'f:') + item : 'a:' + (o.name || 'part')) + '|' + mats.map((x) => x.name || '?').join('+');
      out.add(m); names.push(m.name);
    });
    const buf = await new Promise((ok, no) => new GLTFExporter().parse(out, ok, no, { binary: true, onlyVisible: true, maxTextureSize: 2048 }));
    window.__glb = new Uint8Array(buf);
    return { bytes: window.__glb.length, meshes: names.length, names: names.slice(0, 40) };
  });
  console.log(info.bytes, info.meshes, info.names.join('  '));
  const f = fs.openSync(path.join(OUT, 'villa.glb'), 'w'); const N = 6e6;
  for (let i = 0; i < info.bytes; i += N) {
    const s = await p.evaluate((i, N) => { const a = window.__glb.subarray(i, i + N); let t = ''; for (let k = 0; k < a.length; k += 32768) t += String.fromCharCode.apply(null, a.subarray(k, k + 32768)); return btoa(t); }, i, N);
    fs.writeSync(f, Buffer.from(s, 'base64'));
  }
  fs.closeSync(f); await b.close();
})().catch((e) => { console.log('FAILED', e.message); process.exit(1); });
