// Photograph every model: docs/shots/<shelf>.webp, shown on the front page. Run after adding models:
//   python3 -c "import sys,json;sys.path.insert(0,'tools');import tree;json.dump(tree.shelves(),open('/tmp/shelves.json','w'))" && node tools/shots.mjs /tmp/shelves.json [shelf id]
// Needs playwright, sharp or Chrome's own webp, and three@0.128 (THREE_DIR=<folder of the npm package>).
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), THREE_DIR = process.env.THREE_DIR, [LIST, ONLY] = process.argv.slice(2), COLS = 8, CELL = 150;
const { chromium } = (() => { for (const p of [process.env.PLAYWRIGHT, 'playwright', '/opt/npm-tools/node_modules/playwright'].filter(Boolean)) try { return require(p) } catch (e) { } throw new Error('playwright not found') })();
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/three/') ? path.join(THREE_DIR, u.slice(7)) : path.join(ROOT, u); if (u === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end('<!doctype html><meta charset=utf-8><body>') } fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200); r.end(b) }) }); await new Promise(y => srv.listen(0, '127.0.0.1', y));
const b = await chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
fs.mkdirSync(path.join(ROOT, 'docs/shots'), { recursive: true });
for (const S of JSON.parse(fs.readFileSync(LIST)).filter(s => !ONLY || s.id === ONLY)) {
  const p = await b.newPage(); await p.goto(`http://127.0.0.1:${srv.address().port}/`); for (const f of ['build/three.min.js', 'examples/js/loaders/GLTFLoader.js']) await p.addScriptTag({ url: '/three/' + f });
  const res = await p.evaluate(async ({ S, COLS, CELL }) => {
    const K = 2, N = CELL * K, R = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); R.setSize(N, N); R.outputEncoding = THREE.sRGBEncoding; const L = new THREE.GLTFLoader(), bad = [];
    const si = new THREE.Vector4(), sw = new THREE.Vector4(), out = new THREE.Vector3(), t = new THREE.Vector3(), M = new THREE.Matrix4(), SCALE = { Int8Array: 127, Uint8Array: 255, Int16Array: 32767, Uint16Array: 65535 };
    const at = (A, j, v, raw) => { v.fromBufferAttribute(A, j); const n = A.normalized !== undefined ? A.normalized : A.data && A.data.normalized, k = SCALE[(A.array || A.data.array).constructor.name]; if (n && k && !raw) v.multiplyScalar(1 / k); return v };
    const HEAD = 40, LAB = 26, rows = S.kinds.map(k => Math.ceil(k[1].length / COLS)), H = rows.reduce((a, n) => a + HEAD + n * (CELL + LAB), 12), c = document.createElement('canvas'), g = c.getContext('2d'); c.width = COLS * CELL * K; c.height = H * K; g.scale(K, K); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); let y = 0;
    for (const [i, [kind, items]] of S.kinds.entries()) {
      g.fillStyle = '#0b7a4b'; g.fillRect(0, y + 8, COLS * CELL, 28); g.fillStyle = '#fff'; g.font = '800 17px "Noto Sans CJK TC","Noto Sans TC",sans-serif'; g.textAlign = 'left'; g.fillText(`${kind}　${items.length}`, 10, y + 28); y += HEAD;
      for (const [n, [name, file]] of items.entries()) { const x = n % COLS * CELL, yy = y + Math.floor(n / COLS) * (CELL + LAB);
        g.fillStyle = '#e9ece8'; g.fillRect(x + 3, yy + 3, CELL - 6, CELL - 6);
        try { const m = (await new Promise((ok, no) => L.load('/' + file, ok, undefined, no))).scene, s = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, .001, 1e4); s.add(m, new THREE.HemisphereLight(0xffffff, 0x8a8070, .72)); const sun = new THREE.DirectionalLight(0xffffff, .75); sun.position.set(2, 3, 4); s.add(sun);
          m.updateMatrixWorld(true); const box = new THREE.Box3(), v = new THREE.Vector3(); m.traverse(o => { if (!o.isMesh) return; o.frustumCulled = false; o.material.side = THREE.DoubleSide; const P = o.geometry.attributes.position; for (let j = 0; j < P.count; j++) { at(P, j, v); if (o.isSkinnedMesh) { at(o.geometry.attributes.skinIndex, j, si, 1); at(o.geometry.attributes.skinWeight, j, sw); v.applyMatrix4(o.bindMatrix); out.set(0, 0, 0); for (let k = 0; k < 4; k++) { const w = sw.getComponent(k); if (w) out.addScaledVector(t.copy(v).applyMatrix4(M.multiplyMatrices(o.skeleton.bones[si.getComponent(k)].matrixWorld, o.skeleton.boneInverses[si.getComponent(k)])), w) } v.copy(out).applyMatrix4(o.bindMatrixInverse) } box.expandByPoint(v.applyMatrix4(o.matrixWorld)) } });
          if (box.isEmpty()) throw new Error('no mesh'); const o = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2, d = r / Math.sin(14 * Math.PI / 180) * 1.02, dir = new THREE.Vector3(.55, .35, 1).normalize(); cam.near = d / 100; cam.far = d * 10; cam.updateProjectionMatrix(); cam.position.copy(o).addScaledVector(dir, d); cam.lookAt(o);
          R.render(s, cam); g.drawImage(R.domElement, x + 3, yy + 3, CELL - 6, CELL - 6); m.traverse(q => { if (q.isMesh) q.geometry.dispose() }) } catch (e) { bad.push(file + ': ' + (e.message || e)) }
        g.fillStyle = '#12231c'; g.font = '500 13px "Noto Sans CJK TC","Noto Sans TC",sans-serif'; g.textAlign = 'center'; g.fillText(name, x + CELL / 2, yy + CELL + 14, CELL - 6) }
      y += rows[i] * (CELL + LAB) }
    return { bad, url: c.toDataURL('image/webp', .82) } }, { S, COLS, CELL });
  fs.writeFileSync(path.join(ROOT, `docs/shots/${S.id}.webp`), Buffer.from(res.url.split(',')[1], 'base64')); console.log(S.id, S.kinds.reduce((a, k) => a + k[1].length, 0), 'models,', res.bad.length, 'failed', res.bad.slice(0, 5)); await p.close();
}
await b.close(); srv.close();
