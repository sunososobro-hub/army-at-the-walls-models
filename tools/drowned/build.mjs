// The drowned (nine people with spiral faces), a truck driver and a rescue rope. All shapes are made here, from the body in athletes/athlete_normal.glb.
//   npm i three@0.128 @gltf-transform/core @gltf-transform/functions meshoptimizer ; NODE_DIR=<node_modules> node tools/drowned/build.mjs
// Change a person in PEOPLE (size, build, clothes, hair, stance) and run it again; it also refreshes their lines in index.json.
import path from 'node:path'; import fs from 'node:fs'; import zlib from 'node:zlib'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
const N = path.resolve(process.env.NODE_DIR), im = p => import(pathToFileURL(path.join(N, p)).href), SHELF = path.join(path.dirname(fileURLToPath(import.meta.url)), '../../styles/modern/realistic');
const T = createRequire(import.meta.url)(path.join(N, 'three/build/three.js')), { NodeIO, Document } = await im('@gltf-transform/core/dist/index.js'), { weld, simplify, prune, unpartition } = await im('@gltf-transform/functions/dist/index.js'), { MeshoptSimplifier } = await im('meshoptimizer/index.js'); await MeshoptSimplifier.ready;
const io = new NodeIO(), BODY_TRIS = 7000, TAU = Math.PI * 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, t) => a + (b - a) * t, smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const hash = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); return ((h ^ h >>> 16) >>> 0) / 4294967296; };
const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = smooth(0, 1, x - i), v = smooth(0, 1, y - j); return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v) * 2 - 1; };
const linear = h => new T.Color(h).convertSRGBToLinear().toArray();

// ---------- the body it all starts from
const source = path.join(SHELF, 'athletes/athlete_normal.glb'), body = await io.read(source), skin = body.getRoot().listSkins()[0], joints = skin.listJoints(), prims = body.getRoot().listMeshes()[0].listPrimitives();
const partOf = n => prims.find(p => p.getMaterial().getName() === n), POS = prims[0].getAttribute('POSITION'), JOINTS = prims[0].getAttribute('JOINTS_0'), WEIGHTS = prims[0].getAttribute('WEIGHTS_0');
function bones(pose) {                                              // the model's bones rest without rotation: x tips forward, y turns, z swings sideways
  const obj = new Map(), root = new T.Object3D(), add = (n, up) => { const o = new T.Object3D(); o.name = n.getName(); o.position.fromArray(n.getTranslation()); if (pose[o.name]) o.rotation.set(...pose[o.name]); up.add(o); obj.set(n, o); n.listChildren().forEach(c => add(c, o)); };
  body.getRoot().listScenes()[0].listChildren().forEach(n => add(n, root)); root.updateMatrixWorld(true);
  const ibm = skin.getInverseBindMatrices(), m = joints.map((j, i) => new T.Matrix4().multiplyMatrices(obj.get(j).matrixWorld, new T.Matrix4().fromArray(ibm.getElement(i, [])))), j4 = [], w4 = [], p3 = [], a = new T.Vector3(), b = new T.Vector3();
  return { of: n => obj.get(joints.find(j => j.getName() === n)).matrixWorld, point(i, out) { POS.getElement(i, p3); JOINTS.getElement(i, j4); WEIGHTS.getElement(i, w4); out.set(0, 0, 0); let sum = 0; for (let k = 0; k < 4; k++) if (w4[k]) { sum += w4[k]; out.addScaledVector(b.copy(a.fromArray(p3)).applyMatrix4(m[j4[k]]), w4[k]); } return out.multiplyScalar(1 / (sum || 1)); } };
}

// ---------- shapes
function strip(P, I, U) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); if (U) g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); return g; }
function faceDome(rx = .088, ry = .125, out = .098) {               // over the face, sucked in towards the middle
  const R = 18, A = 48, P = [], U = [], I = []; for (let i = 0; i <= R; i++) for (let j = 0; j <= A; j++) { const r = i / R, a = j / A * TAU; P.push(Math.cos(a) * r * rx, Math.sin(a) * r * ry, Math.sqrt(Math.max(0, 1 - r * r * .97)) * out - Math.exp(-r * r * 9) * .05); U.push(.5 + Math.cos(a) * r * .5, .5 + Math.sin(a) * r * .5); }
  for (let i = 0; i < R; i++) for (let j = 0; j < A; j++) { const k = i * (A + 1) + j; I.push(k, k + A + 1, k + 1, k + 1, k + A + 1, k + A + 2); } return strip(P, I, U);
}
function hairShape(seed, { cut = 1, loose = 0, fringe = .5 }) {     // wet strands from the parting; cut = share of the full length, loose = how far they stand off
  const P = [], I = [], R = n => hash(n, seed), S = 9;
  for (let n = 0; n < 200; n++) {
    let a = -Math.PI / 2 + (R(n * 5) - .5) * TAU * .86; const front = Math.sin(a) > .45, len = .34 + R(n * 5 + 1) * .30, wide = .010 + R(n * 5 + 2) * .012, sway = (R(n * 5 + 3) - .5) * (.05 + loose * .5), base = P.length / 3, end = cut * (.8 + R(n * 7) * .3); if (front && R(n * 5 + 4) > fringe) a = a > Math.PI / 2 ? 2.75 : .4;
    for (let i = 0; i <= S; i++) {
      const t = i / S * end, over = Math.min(1, t * 3.2), rad = .012 + Math.sin(over * Math.PI / 2) * (.098 + (n % 5) * (.004 + loose * .03)) + Math.max(0, t - .35) * .05, y = .205 + loose * .03 - (1 - Math.cos(over * Math.PI / 2)) * .13 - Math.max(0, t - .31) * len * 1.25, aa = a + sway * t * 6, x = Math.cos(aa) * rad * .92, z = Math.sin(aa) * rad * 1.08 - .015, w = wide * (1 - i / S * .75), tx = -Math.sin(aa), tz = Math.cos(aa);
      P.push(x + tx * w, y, z + tz * w, x - tx * w, y, z - tz * w); if (i) { const k = base + i * 2; I.push(k - 2, k, k - 1, k - 1, k, k + 1); }
    }
  } return strip(P, I);
}
function clothTube(rows, seed) {                                    // skirt, dress or coat. rows = [height, half width, half depth], top to hem
  const A = 40, P = [], I = []; rows.forEach(([y, w, d], i) => { for (let j = 0; j <= A; j++) { const a = j / A * TAU, k = i / rows.length, f = 1 + Math.sin(a * 7 + seed) * .05 * k + noise(Math.cos(a) * 3 + seed, Math.sin(a) * 3 + i) * .07 * k; P.push(Math.cos(a) * w * f, y + noise(Math.cos(a) * 4, Math.sin(a) * 4 + seed) * (i === rows.length - 1 ? .05 : 0), Math.sin(a) * d * f - .01); } });
  for (let i = 0; i < rows.length - 1; i++) for (let j = 0; j < A; j++) { const k = i * (A + 1) + j; I.push(k, k + 1, k + A + 1, k + 1, k + A + 2, k + A + 1); } return strip(P, I);
}
function spiralPng(turns, tight, S = 128) {                         // pale skin dragged round and round into a dark hole
  const raw = Buffer.alloc((S * 3 + 1) * S); for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const u = (x + .5) / S * 2 - 1, v = (y + .5) / S * 2 - 1, r = Math.hypot(u, v), a = Math.atan2(v, u), l = Math.log(r + .035), fold = Math.pow(.5 + .5 * Math.sin(a * turns + l * tight), 1.7), smear = noise(Math.cos(a + l * 3.75) * 5 + 9, Math.sin(a + l * 3.75) * 5) * .16, hole = smooth(.04, .30, r), s = (.24 + .60 * fold + smear * 1.3) * hole * (1 - smooth(.86, 1, r) * .35), k = y * (S * 3 + 1) + 1 + x * 3;
    [s * .80 + (1 - fold) * .13 * hole, s * .84, s * .78].forEach((c, i) => { raw[k + i] = clamp(c * 255, 0, 255); }); }
  const crc = b => { let c = ~0; for (const v of b) { c ^= v; for (let k = 0; k < 8; k++) c = c >>> 1 ^ (c & 1 ? 0xedb88320 : 0); } return ~c >>> 0; }, chunk = (t, d) => { const h = Buffer.alloc(4), q = Buffer.concat([Buffer.from(t), d]), e = Buffer.alloc(4); h.writeUInt32BE(d.length); e.writeUInt32BE(crc(q)); return Buffer.concat([h, q, e]); }, head = Buffer.alloc(13); head.writeUInt32BE(S, 0); head.writeUInt32BE(S, 4); head[8] = 8; head[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

// ---------- writing glb files
function material(doc, name, color, { rough = .5, both = false, glow = null } = {}) { const m = doc.createMaterial(name).setBaseColorFactor([...color, 1]).setRoughnessFactor(rough).setMetallicFactor(0).setDoubleSided(both); if (glow) m.setEmissiveFactor(glow); return m; }
function mesh(doc, buffer, name, geometry, mat, matrix) {
  const g = geometry.index ? geometry.clone() : geometry; if (matrix) g.applyMatrix4(matrix); const p = doc.createPrimitive().setMaterial(mat), put = (k, n, type) => { const a = g.attributes[n]; if (a) p.setAttribute(k, doc.createAccessor().setType(type).setArray(new Float32Array(a.array)).setBuffer(buffer)); };
  put('POSITION', 'position', 'VEC3'); put('NORMAL', 'normal', 'VEC3'); put('TEXCOORD_0', 'uv', 'VEC2'); put('COLOR_0', 'color', 'VEC3'); if (mat.getBaseColorTexture() === null) p.setAttribute('TEXCOORD_0', null);
  const n = g.attributes.position.count; p.setIndices(doc.createAccessor().setType('SCALAR').setArray(n < 65536 ? new Uint16Array(g.index.array) : new Uint32Array(g.index.array)).setBuffer(buffer)); return doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p));
}
async function save(doc, file, keepUri) {                           // keepUri: pictures stay outside, as in the file it came from
  const uris = doc.getRoot().listTextures().map(t => t.getURI()); await doc.transform(unpartition()); doc.getRoot().getAsset().generator = 'meshmoor tools/drowned/build.mjs';
  fs.mkdirSync(path.dirname(file), { recursive: true }); if (!keepUri) { fs.writeFileSync(file, await io.writeBinary(doc)); return; }
  const { json: g, resources } = await io.writeJSON(doc, {}), bin = Buffer.from(resources[Object.keys(resources).find(k => k.endsWith('.bin'))]); g.images = uris.map(uri => ({ uri })); g.buffers = [{ byteLength: bin.length }];
  const pad = (b, c) => Buffer.concat([b, Buffer.alloc((4 - b.length % 4) % 4, c)]), j = pad(Buffer.from(JSON.stringify(g)), 32), B = pad(bin, 0), h = Buffer.alloc(20), c = Buffer.alloc(8); h.write('glTF', 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + j.length + B.length, 8); h.writeUInt32LE(j.length, 12); h.write('JSON', 16); c.writeUInt32LE(B.length, 0); c.write('BIN\0', 4); fs.writeFileSync(file, Buffer.concat([h, j, c, B]));
}
const trisOf = doc => doc.getRoot().listMeshes().flatMap(m => m.listPrimitives()).reduce((a, p) => a + p.getIndices().getCount() / 3, 0);
const lines = {}, note = (group, name, zh, doc, box, parts, text) => { (lines[group] ||= {})[name] = { zh, file: `${group}/${name}.glb`, tris: trisOf(doc), size: box.getSize(new T.Vector3()).toArray().map(v => +v.toFixed(2)), parts, note: text }; console.log(name, trisOf(doc)); };

// ---------- the drowned
const HANG = { shL: [.22, 0, .60], shR: [.22, 0, -.60], elL: [.8, 0, .2], elR: [.8, 0, -.2], thL: [0, 0, .07], thR: [0, 0, -.07] }, STOOP = { spine: [.28, 0, 0], chest: [.18, 0, 0], neck: [-.05, 0, 0] };
const SKIRT = [[1.06, .155, .125], [.94, .205, .165], [.75, .225, .185], [.52, .245, .20]], DRESS = [[1.40, .165, .11], [1.24, .185, .14], [1.08, .165, .13], [.92, .215, .175], [.6, .235, .19], [.22, .275, .23]], COAT = [[1.46, .15, .10], [1.38, .235, .14], [1.1, .235, .165], [.8, .25, .19], [.42, .275, .21]];
// size, build = shoulders / waist / hips (1 = the model's own), belly in metres, clothes, hair, stance
const PEOPLE = [
  { zh: '長髮白洋裝的女人', size: .86, build: [.80, .84, 1.06], belly: 0, top: '#8d958c', legs: '#59625c', tube: DRESS, dye: '#8f978f', hair: { cut: 1 }, pose: { head: [.12, 0, .06] } },
  { zh: '短髮的男人', size: .98, build: [1.08, 1.04, 1], belly: 0, top: '#4a5358', legs: '#2f3638', hair: { cut: .30 }, pose: { head: [.05, 0, -.10] } },
  { zh: '紅上衣短裙的女人', size: .85, build: [.80, .84, 1.08], belly: 0, top: '#6e4a44', legs: '#6d7a74', tube: SKIRT, dye: '#2d3436', hair: { cut: .52 }, pose: { head: [0, 0, .20], neck: [0, 0, .12] } },
  { zh: '禿頭駝背的老人', size: .88, build: [.86, .92, .92], belly: .02, top: '#77756a', legs: '#4c4a42', hair: null, pose: { ...STOOP, head: [.15, 0, 0] } },
  { zh: '胖的男人', size: .95, build: [1.10, 1.30, 1.18], belly: .11, top: '#858d88', legs: '#3b4240', hair: { cut: .26 }, pose: { shL: [.1, 0, .42], shR: [.1, 0, -.42] } },
  { zh: '長大衣盤髮的女人', size: .87, build: [.82, .86, 1.04], belly: 0, top: '#3e4744', legs: '#2a2f2f', tube: COAT, dye: '#4b4438', hair: { cut: .40 }, bun: true, pose: { head: [.02, 0, 0] } },
  { zh: '伸手的年輕男人', size: .97, build: [.96, .92, .92], belly: 0, top: '#39465a', legs: '#4a5257', hair: { cut: .42, loose: .5 }, pose: { shR: [-.85, 0, -.45], elR: [.2, 0, -.1], head: [.1, 0, -.16] } },
  { zh: '白短髮的老太太', size: .80, build: [.84, 1.06, 1.14], belly: .05, top: '#6b5a6a', legs: '#4d5650', hair: { cut: .34, loose: 1 }, grey: true, pose: { ...STOOP, head: [.05, 0, .10] } },
  { zh: '黃雨衣的男人', size: .94, build: [1.02, 1, 1], belly: .01, top: '#6f6b3c', legs: '#30383a', tube: COAT, dye: '#77723f', hood: true, hair: { cut: .28 }, pose: { head: [.2, 0, 0] } },
];
const SPIRALS = [[2, 7.5], [-1, 9], [3, 6]], BALD = '#6f7f78', ball = (a, b, ...r) => new T.SphereGeometry(1, a, b, ...r), at = (m, p, s, r = [0, 0, 0]) => new T.Matrix4().multiplyMatrices(m, new T.Matrix4().compose(new T.Vector3(...p), new T.Quaternion().setFromEuler(new T.Euler(...r)), new T.Vector3(...s)));
for (const [n, who] of PEOPLE.entries()) {
  const rig = bones({ ...HANG, ...who.pose }), size = new T.Matrix4().makeScale(who.size, who.size, who.size), v = new T.Vector3(), P = [], C = [], I = [], doc = new Document(), buffer = doc.createBuffer(), box = new T.Box3();
  const wide = y => y > 1.56 ? 1 : y > 1.38 ? who.build[0] : y > 1.10 ? mix(who.build[1], who.build[0], smooth(1.12, 1.38, y)) : y > .92 ? mix(who.build[2], who.build[1], smooth(.94, 1.10, y)) : mix(1, who.build[2], smooth(.45, .9, y));
  for (const part of ['Shirt', 'Pants', 'Skin', 'Leather', 'Socks']) {
    const idx = partOf(part).getIndices().getArray(), seen = new Map(), color = linear(part === 'Skin' ? BALD : part === 'Shirt' ? who.top : part === 'Pants' ? who.legs : '#23292a');
    for (const i of idx) {
      if (!seen.has(i)) { rig.point(i, v); const w = wide(v.y); v.x *= w; if (Math.abs(v.x) < .22) { v.z = (v.z + .02) * mix(1, w, .6) - .02; if (v.z > .02) v.z += who.belly * Math.max(0, 1 - ((v.y - 1.08) / .22) ** 2); }
        const dirt = .62 + noise(v.x * 9 + n * 7, v.y * 5 + v.z * 6) * .30 + noise(v.x * 31, v.y * 17) * .14, k = part === 'Skin' ? .8 : dirt * mix(.42, 1, smooth(.1, 1.35, v.y)); seen.set(i, P.length / 3); P.push(v.x, v.y, v.z); C.push(...color.map(c => Math.max(0, c * k))); }
      I.push(seen.get(i));
    }
  }
  const g = strip(P, I); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); const scene = doc.createScene(`drowned_${n + 1}`), bodyNode = mesh(doc, buffer, 'body', g, material(doc, 'Cloth', [1, 1, 1]), size);
  for (const e of [.002, .006, .015]) { const k = I.length / 3, now = bodyNode.getMesh().listPrimitives()[0].getIndices().getCount() / 3; if (now < BODY_TRIS * 1.1) break; await doc.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: BODY_TRIS / now, error: e })); }
  const add = (name, geo, mat, m) => scene.addChild(mesh(doc, buffer, name, geo, mat, new T.Matrix4().multiplyMatrices(size, m))), head = rig.of('head'), hair = who.grey ? material(doc, 'Hair', [.349, .376, .361], { rough: .4, both: true }) : material(doc, 'Hair', [.0196, .0275, .0275], { rough: .3, both: true }); scene.addChild(bodyNode);
  const png = doc.createTexture('spiral').setImage(spiralPng(...SPIRALS[n % 3])).setMimeType('image/png'), face = material(doc, 'SpiralFace', [1, 1, 1], { glow: [.05, .05, .05] }).setBaseColorTexture(png).setEmissiveTexture(png);
  add('face', faceDome(), face, at(head, [0, .055, .045], [1, 1, 1])); add('skull', ball(24, 16), who.hair ? hair : material(doc, 'Bald', linear(BALD)), at(head, [0, .095, -.03], [.092, .112, .108])); if (who.hair) add('hair', hairShape(n + 3, who.hair), hair, head);
  if (who.bun) add('bun', ball(16, 12), hair, at(head, [0, .19, -.10], [.05, .048, .05])); const dyed = who.dye && material(doc, 'Dyed', linear(who.dye), { both: true }); if (who.tube) add('garment', clothTube(who.tube, n), dyed, new T.Matrix4()); if (who.hood) add('hood', ball(24, 18, 0, TAU, 0, 1.9), dyed, at(head, [0, .09, -.035], [.125, .16, .15], [-.75, 0, 0]));
  await doc.transform(prune()); for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) { const a = p.getAttribute('POSITION'); box.expandByPoint(v.fromArray(a.getMin([]))).expandByPoint(v.fromArray(a.getMax([]))); }
  await save(doc, path.join(SHELF, `apparitions/drowned_${n + 1}.glb`)); note('apparitions', `drowned_${n + 1}`, `溺水的人：${who.zh}`, doc, box, ['face'], '站著不動的整件。臉是漩渦：轉材質 SpiralFace 的貼圖就會轉。要在濁水裡隔 3.5 m 以上看');
}

// ---------- the driver: seated, head turns
{
  const doc = body, root = doc.getRoot(), scene = root.listScenes()[0], buffer = root.listBuffers()[0], pose = { thL: [-1.45, 0, 0], thR: [-1.45, 0, 0], knL: [.55, 0, 0], knR: [.55, 0, 0], spine: [.10, 0, 0], shL: [-.75, 0, .35], shR: [-.75, 0, -.35], elL: [-.35, 0, 0], elR: [-.35, 0, 0] }, dye = { Shirt: '#39423a', Pants: '#23282c', Socks: '#23282c', Leather: '#23282c', Skin: '#c9b3a6', Hair: '#0d0b0a' };
  const rig = bones(pose), box = new T.Box3(), v = new T.Vector3(); for (let i = 0; i < POS.getCount(); i++) box.expandByPoint(rig.point(i, v));
  for (const m of root.listMaterials()) if (dye[m.getName()]) m.setBaseColorFactor([...linear(dye[m.getName()]), 1]).setRoughnessFactor(.55);
  for (const j of joints) if (pose[j.getName()]) j.setRotation(new T.Quaternion().setFromEuler(new T.Euler(...pose[j.getName()])).toArray());
  const eyes = new T.Box3(), e3 = []; for (const i of partOf('Iris').getIndices().getArray()) eyes.expandByPoint(v.fromArray(POS.getElement(i, e3))); const eyeY = (eyes.min.y + eyes.max.y) / 2, eyeX = (eyes.max.x - eyes.min.x) / 2 - .006, front = eyes.max.z, C = new Float32Array(POS.getCount() * 3);
  for (let i = 0; i < POS.getCount(); i++) { v.fromArray(POS.getElement(i, e3)); const x = Math.abs(v.x), on = smooth(front - .11, front - .06, v.z) * smooth(eyeY - .20, eyeY - .13, v.y); const brow = on * (1 - smooth(.004, .010, Math.abs(v.y - eyeY - .021 + Math.max(0, x - eyeX) * .35))) * smooth(.008, .014, x) * (1 - smooth(eyeX + .020, eyeX + .030, x)), jaw = on * (1 - smooth(eyeY - .058, eyeY - .042, v.y + (x > .035 ? (x - .035) * -.9 : 0))) * (.8 + noise(v.x * 260, v.y * 260) * .25); C.fill(1 - Math.min(.9, Math.max(brow * .85, jaw * .80)), i * 3, i * 3 + 3); }
  partOf('Skin').setAttribute('COLOR_0', doc.createAccessor().setType('VEC3').setArray(C).setBuffer(buffer));
  const headNode = joints.find(j => j.getName() === 'head'), rest = new T.Vector3().setFromMatrixPosition(bones({}).of('head')), hair = root.listMaterials().find(m => m.getName() === 'Hair'), cap = material(doc, 'Cap', linear('#1f2a2e'), { rough: .85, both: true }), I4 = new T.Matrix4(), add = (n, g, m, p, s, r) => headNode.addChild(mesh(doc, buffer, n, g, m, at(I4, p, s, r)));
  add('cap', ball(26, 14, 0, TAU, 0, Math.PI / 2), cap, [0, .098, .004], [.094, .108, .122], [-.05, 0, 0]); add('brim', ball(22, 6, 0, Math.PI, 0, Math.PI / 2), cap, [0, .096, .075], [.078, .016, .125], [.16, 0, 0]); add('hair_top', ball(22, 16), hair, [0, .115, -.035], [.092, .085, .115]); add('hair_back', ball(24, 18), hair, [0, .072, -.034], [.0885, .105, .108]);
  for (const side of [-1, 1]) add(side < 0 ? 'brow_r' : 'brow_l', new T.TubeGeometry(new T.CatmullRomCurve3([[.010, .017, .008], [.024, .024, .006], [.042, .015, -.010]].map(([x, y, z]) => new T.Vector3(side * (eyeX - .024 + x), eyeY + y - rest.y, front + z - rest.z))), 10, .0042, 6), hair, [0, 0, 0], [1, 1, 1]);
  const K = [.88 * 1.07, .88, .88], top = doc.createNode('driver_man').setScale(K); for (const c of scene.listChildren()) { scene.removeChild(c); top.addChild(c); } scene.addChild(top); box.min.multiply(v.fromArray(K)); box.max.multiply(v.fromArray(K));
  await save(doc, path.join(SHELF, 'characters/driver_man.glb'), true); note('characters', 'driver_man', '坐著開車的男人', doc, box, ['head'], '坐姿，手往前握方向盤；骨架跟 athletes 同一副。轉骨頭 head 就會轉頭。放進車裡：臀部在 y 約 0.87 m');
}

// ---------- the rope
{
  const doc = new Document(), buffer = doc.createBuffer(), m = material(doc, 'Rope', [.851, .647, .078], { rough: .8, glow: [.176, .129, .008] }), pts = Array.from({ length: 14 }, (_, i) => new T.Vector3(Math.sin(i * .55) * .05, i * .42, Math.cos(i * .4) * .05)), I4 = new T.Matrix4(), s = doc.createScene('rescue_rope');
  s.addChild(mesh(doc, buffer, 'rope', new T.TubeGeometry(new T.CatmullRomCurve3(pts), 60, .017, 7), m)); s.addChild(mesh(doc, buffer, 'loop', new T.TorusGeometry(.12, .018, 10, 36), m, at(I4, [0, -.16, 0], [1, 1.35, 1])));
  await save(doc, path.join(SHELF, 'props/rescue_rope.glb')); note('props', 'rescue_rope', '垂下來的救命繩', doc, new T.Box3(new T.Vector3(-.14, -.35, -.05), new T.Vector3(.14, 5.46, .05)), ['loop'], '原點在繩圈上緣，繩子往上 5.5 m；微微自發光，水裡看得到');
}
const file = path.join(SHELF, 'index.json'), index = JSON.parse(fs.readFileSync(file, 'utf8')); index.categories.apparitions ||= { zh: '靈異', items: {} }; for (const g in lines) Object.assign(index.categories[g].items, lines[g]); fs.writeFileSync(file, JSON.stringify(index, null, 1) + '\n');
