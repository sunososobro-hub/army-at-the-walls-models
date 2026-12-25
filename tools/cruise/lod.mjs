// Light copies (<name>_mid.glb) of the cruise models for games with hundreds of them on screen.
//   npm i @gltf-transform/core @gltf-transform/functions meshoptimizer ; NODE_DIR=<node_modules> node tools/cruise/lod.mjs <target triangles> <category/name> ...
import path from 'node:path'; import fs from 'node:fs'; import { fileURLToPath, pathToFileURL } from 'node:url';
<<<<<<< HEAD
const N = process.env.NODE_DIR, im = p => import(pathToFileURL(path.join(N, p)).href), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../styles/modern-realistic');
=======
const N = process.env.NODE_DIR, im = p => import(pathToFileURL(path.join(N, p)).href), ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../styles/modern/realistic');
>>>>>>> origin/main
const { NodeIO } = await im('@gltf-transform/core/dist/index.js'), { weld, simplify, prune } = await im('@gltf-transform/functions/dist/index.js'), { MeshoptSimplifier } = await im('meshoptimizer/index.js'); await MeshoptSimplifier.ready;
const [want, ...names] = process.argv.slice(2), io = new NodeIO(); const tris = d => d.getRoot().listMeshes().flatMap(m => m.listPrimitives()).reduce((a, p) => a + p.getIndices().getCount() / 3, 0);
for (const n of names) {
  const src = path.join(ROOT, n + '.glb'), dir = path.dirname(src), raw = fs.readFileSync(src), jl = raw.readUInt32LE(12), J = JSON.parse(raw.subarray(20, 20 + jl)), uris = (J.images || []).map(i => i.uri);
  const doc = await io.read(src), a = tris(doc); let r = Math.min(1, want / a);
  for (const e of [.004, .012, .03, .06]) { const k = tris(doc); if (k <= want * 1.15) break; await doc.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: want / k, error: e, lockBorder: false })) }
  const b = await io.writeJSON(doc, {}); const g = b.json, bin = Object.values(b.resources).find((_, i) => Object.keys(b.resources)[i].endsWith('.bin'));
  g.images = (g.images || []).map((im, i) => { const t = doc.getRoot().listTextures()[i]; return { uri: t.getURI() } }); g.buffers = [{ byteLength: bin.length }]; g.asset.generator = 'meshmoor tools/cruise/lod.mjs';
  let j = Buffer.from(JSON.stringify(g)); j = Buffer.concat([j, Buffer.alloc((4 - j.length % 4) % 4, 32)]); let B = Buffer.from(bin); B = Buffer.concat([B, Buffer.alloc((4 - B.length % 4) % 4)]);
  const h = Buffer.alloc(20); h.write('glTF', 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + j.length + B.length, 8); h.writeUInt32LE(j.length, 12); h.write('JSON', 16); const c = Buffer.alloc(8); c.writeUInt32LE(B.length, 0); c.write('BIN\0', 4);
  fs.writeFileSync(path.join(dir, path.basename(n) + '_mid.glb'), Buffer.concat([h, j, c, B])); console.log(n, a, '->', tris(doc), (g.images[0] || {}).uri);
}
