// Pictures of the near plants for their far copies: three sides and one from above each, all in one file, tex/forest_far_c.webp.
//   THREE_DIR=<three@0.128> PLAYWRIGHT=<playwright> node tools/forest/bake.mjs      after tools/forest/trees.py, which leaves the sizes in /tmp/forest_far.json
// Drawn without a sun: colour times how much light gets in there, the same two numbers the near plant carries, so near and far match under any light.
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), DIR = 'styles/modern/realistic/nature/forest', { chromium } = require(process.env.PLAYWRIGHT || 'playwright'), KINDS = JSON.parse(fs.readFileSync('/tmp/forest_far.json'));
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end('<!doctype html>') } fs.readFile(u.startsWith('/three/') ? path.join(process.env.THREE_DIR, u.slice(7)) : path.join(ROOT, u), (e, b) => { r.writeHead(e ? 404 : 200); r.end(b) }) }); await new Promise(y => srv.listen(0, '127.0.0.1', y));
const b = await chromium.launch({ executablePath: process.env.CHROME || undefined, args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage(); p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(`http://127.0.0.1:${srv.address().port}/`); for (const f of ['build/three.min.js', 'examples/js/loaders/GLTFLoader.js']) await p.addScriptTag({ url: '/three/' + f });
const out = await p.evaluate(async ({ KINDS, DIR }) => {
  const N = 256, K = 4, S = 2048, R = new THREE.WebGLRenderer({ alpha: true, antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: false }); R.setSize(N * K, N * K); R.outputEncoding = THREE.sRGBEncoding; R.setClearColor(0, 0);
  const col = new Float32Array(S * S * 4), c = document.createElement('canvas'), g = c.getContext('2d', { willReadFrequently: true }); c.width = c.height = N * K; let sum = {};
  for (const [name, o] of Object.entries(KINDS)) {
    const m = (await new Promise((ok, no) => new THREE.GLTFLoader().load(`/${DIR}/${name}.glb`, ok, undefined, no))).scene, s = new THREE.Scene(); s.add(m); m.traverse(q => { if (q.isMesh) { q.frustumCulled = false; const t = q.material.map; t.anisotropy = 8; q.material = new THREE.MeshBasicMaterial({ map: t, vertexColors: true, alphaTest: .4, side: THREE.DoubleSide }) } });
    for (let k = 0; k < 4; k++) {
      if (!o.tree && k === 2) continue; const cam = new THREE.OrthographicCamera(-o.R, o.R, k < 3 ? o.H : o.R, k < 3 ? 0 : -o.R, .01, 200);
      if (k < 3) { const a = Math.PI * k / (o.tree ? 3 : 2); cam.position.set(o.x + Math.sin(a) * 90, 0, o.z + Math.cos(a) * 90); cam.lookAt(o.x, 0, o.z) } else { cam.up.set(0, 0, -1); cam.position.set(o.x, 90, o.z); cam.lookAt(o.x, 0, o.z) }
      R.clear(); R.render(s, cam); g.clearRect(0, 0, N * K, N * K); g.drawImage(R.domElement, 0, 0); const D = g.getImageData(0, 0, N * K, N * K).data, F = new Float32Array(N * N * 4); let cover = 0;
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let a = 0, q = [0, 0, 0]; for (let j = 0; j < K; j++) for (let i = 0; i < K; i++) { const t = ((y * K + j) * N * K + x * K + i) * 4; if (D[t + 3] > 127) { a++; for (let e = 0; e < 3; e++) q[e] += (D[t + e] / 255) ** 2.2 } } const t = (y * N + x) * 4; if (a) for (let e = 0; e < 3; e++) F[t + e] = q[e] / a; F[t + 3] = a / K / K; cover += a / K / K }
      // spread the colour outwards under the edge, for the small copies
      let on = new Uint8Array(N * N); for (let i = 0; i < N * N; i++) on[i] = F[i * 4 + 3] > 0; const mean = [0, 0, 0]; let n = 0; for (let i = 0; i < N * N; i++) if (on[i]) { n++; for (let e = 0; e < 3; e++) mean[e] += F[i * 4 + e] }
      for (let z = 0; z < 20; z++) { const nx = on.slice(); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * N + x; if (on[i]) continue; let w = 0, q = [0, 0, 0]; for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = x + u, Y = y + v, j = Y * N + X; if (X >= 0 && Y >= 0 && X < N && Y < N && on[j]) { w++; for (let e = 0; e < 3; e++) q[e] += F[j * 4 + e] } } if (w) { nx[i] = 1; for (let e = 0; e < 3; e++) F[i * 4 + e] = q[e] / w } } on = nx }
      for (let i = 0; i < N * N; i++) if (!on[i]) for (let e = 0; e < 3; e++) F[i * 4 + e] = mean[e] / n;
      const [cx, cy] = o.cells[k]; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let e = 0; e < 4; e++) col[((cy * N + y) * S + cx * N + x) * 4 + e] = F[(y * N + x) * 4 + e]; (sum[name] ||= []).push(+(cover / N / N).toFixed(2));
    }
  }
  const I = new Uint8Array(S * S * 4); for (let i = 0; i < S * S; i++) { for (let e = 0; e < 3; e++) I[i * 4 + e] = Math.round(255 * col[i * 4 + e] ** (1 / 2.2)); I[i * 4 + 3] = Math.round(255 * col[i * 4 + 3]) }
  let t = ''; for (let i = 0; i < I.length; i += 8192) t += String.fromCharCode(...I.subarray(i, i + 8192)); return { sum, b: btoa(t) };
}, { KINDS, DIR });
await b.close(); srv.close(); console.log('covers', JSON.stringify(out.sum)); fs.writeFileSync('/tmp/forest_far.rgba', Buffer.from(out.b, 'base64'));
execFileSync('python3', ['-c', `import sys\nfrom PIL import Image\nim=Image.frombytes('RGBA',(2048,2048),open('/tmp/forest_far.rgba','rb').read());im.save(sys.argv[1],quality=88,method=6,exact=True)`, path.join(ROOT, DIR, 'tex/forest_far_c.webp')]);
