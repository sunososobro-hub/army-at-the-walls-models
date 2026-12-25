"""Turn cloudball's packed player bodies into plain .glb files (one per build). Needs numpy.
Usage: python3 base/tools/pack_to_glb.py <folder> styles/modern/realistic/characters
<folder> holds players.b64.txt copied from cloudball assets/ and skin_uv.b64.txt rebuilt from it with cloudball's
assets/tools/skin_uv.py (needs MakeHuman base.obj). The skin_uv.b64.txt committed in cloudball may be older than the body file.
Input: players.b64.txt (format in cloudball assets/tools/pack_players.py) and skin_uv.b64.txt (assets/tools/skin_uv.py); both CC0,
derived from MakeHuman. Skin texture is referenced from base/textures/skin/, not embedded, so it can be swapped."""
import base64, json, struct, sys, os
import numpy as np

SRC, OUT = sys.argv[1:3]
SKIN_TEX = '../../../../base/textures/skin/skin_light.jpg'
# cloudball group -> (material name, base colour sRGB, roughness)
MATS = {'jersey': ('Shirt', 0xb9bcc0, .9), 'pants': ('Pants', 0x5a6068, .9), 'skin': ('Skin', None, .6), 'dark': ('Leather', 0x2a2522, .6),
        'sock': ('Socks', 0x8a8d92, .95), 'hair': ('Hair', 0x1c1613, .8), 'eyeWhite': ('EyeWhite', 0xf2f0ea, .3), 'iris': ('Iris', 0x2c1a10, .2)}

def unpack(name, magic):
    raw = base64.b64decode(open(os.path.join(SRC, name)).read()); assert raw[:4] == magic, name
    hl = struct.unpack('<I', raw[4:8])[0]; return raw, json.loads(raw[8:8 + hl]), 8 + hl

raw, H, o = unpack('players.b64.txt', b'YDPL'); n = H['n']
def take(dt, count):
    global o
    a = np.frombuffer(raw, dt, count, o); o += a.nbytes; return a
P0 = np.array(H['lo']) + take(np.uint16, n * 3).reshape(n, 3) * np.array(H['ps'])
offs = {k: take(np.int16, n * 3).reshape(n, 3) * H['ds'] for k in H['kinds'][1:]}
JI, WQ, IX = take(np.uint8, n * 4).reshape(n, 4), take(np.uint8, n * 4).reshape(n, 4), take(np.uint16, H['ni']).astype(np.int64); assert o == len(raw)

ur, U, u0 = unpack('skin_uv.b64.txt', b'YDUV'); assert (U['n'], U['ni']) == (n, H['ni'])
uv = np.frombuffer(ur, np.uint16, n * 2, u0).reshape(n, 2); ex = np.frombuffer(ur, np.uint16, U['nExtra'] * 3, u0 + n * 4).reshape(-1, 3)
fo = u0 + n * 4 + ex.nbytes; fix = np.frombuffer(ur, np.uint32, U['nFix'] * 2, fo + -fo % 4).reshape(-1, 2)
assert (IX[fix[:, 0]] == ex[fix[:, 1], 0]).all(), 'skin_uv.b64.txt is older than players.b64.txt: rebuild it'
src = np.concatenate([np.arange(n), ex[:, 0]])                    # output vertex -> packed vertex (seam vertices are copied)
UV = np.concatenate([uv, ex[:, 1:]]) / U['q']; UV[:, 1] = 1 - UV[:, 1]   # glTF: v runs down
IX2 = IX.copy(); IX2[fix[:, 0]] = n + fix[:, 1]

lin = lambda h: [round((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4), 4) for c in ((h >> s & 255) / 255 for s in (16, 8, 0))] + [1]
for kind in H['kinds']:
    P = P0 + offs[kind] if kind in offs else P0
    t = IX.reshape(-1, 3); fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); N = np.zeros_like(P)
    for c in range(3): np.add.at(N, t[:, c], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    blob, views, accs = bytearray(), [], []
    def acc(a, typ, ct, target=None, norm=False, box=False):
        while len(blob) % 4: blob.append(0)
        v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes}
        if target: v['target'] = target
        views.append(v); blob.extend(a.tobytes()); d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ}
        if norm: d['normalized'] = True
        if box: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        accs.append(d); return len(accs) - 1
    attr = {'POSITION': acc(P[src].astype('<f4'), 'VEC3', 5126, 34962, box=True), 'NORMAL': acc(N[src].astype('<f4'), 'VEC3', 5126, 34962),
            'TEXCOORD_0': acc(UV.astype('<f4'), 'VEC2', 5126, 34962), 'JOINTS_0': acc(JI[src], 'VEC4', 5121, 34962), 'WEIGHTS_0': acc(WQ[src], 'VEC4', 5121, 34962, True)}
    prims, mats = [], []
    for s, c, g in H['groups']:
        name, col, rough = MATS[g]; pbr = {'metallicFactor': 0, 'roughnessFactor': rough}
        pbr.update({'baseColorTexture': {'index': 0}} if col is None else {'baseColorFactor': lin(col)})
        mats.append({'name': name, 'pbrMetallicRoughness': pbr})
        prims.append({'attributes': attr, 'indices': acc(IX2[s:s + c].astype('<u2'), 'SCALAR', 5123, 34963), 'material': len(mats) - 1})
    bones, par, J = H['bones'], H['parent'], H['joints']; pos = np.array([J.get(b, [0, 0, 0]) for b in bones], float)
    par = [bones.index(p) if isinstance(p, str) else (-1 if p is None else p) for p in par]
    nodes = [{'name': b, 'translation': (pos[i] - (pos[par[i]] if par[i] >= 0 else 0)).round(6).tolist()} for i, b in enumerate(bones)]
    for i, p in enumerate(par):
        if p >= 0: nodes[p].setdefault('children', []).append(i)
    ibm = np.tile(np.eye(4), (len(bones), 1, 1)); ibm[:, 3, :3] = -pos      # column-major: translation in the last row
    skin = {'inverseBindMatrices': acc(ibm.reshape(-1, 16).astype('<f4'), 'MAT4', 5126), 'joints': list(range(len(bones))), 'skeleton': par.index(-1)}
    nodes.append({'name': 'Body', 'mesh': 0, 'skin': 0})
    while len(blob) % 4: blob.append(0)
    g = {'asset': {'version': '2.0', 'generator': 'base/tools/pack_to_glb.py', 'copyright': 'CC0 1.0. Derived from MakeHuman assets (CC0) via cloudball.'},
         'scene': 0, 'scenes': [{'nodes': [par.index(-1), len(nodes) - 1]}], 'nodes': nodes, 'skins': [skin], 'meshes': [{'name': 'Body', 'primitives': prims}],
         'materials': mats, 'textures': [{'source': 0, 'sampler': 0}], 'samplers': [{}], 'images': [{'uri': SKIN_TEX}],
         'buffers': [{'byteLength': len(blob)}], 'bufferViews': views, 'accessors': accs}
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(os.path.join(OUT, f'athlete_{kind}.glb'), 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(kind, len(src), 'verts', len(IX) // 3, 'tris', len(blob) // 1024, 'KB', 'height', round(float(P[:, 1].max()), 3), {b: J.get(b) for b in bones if b not in J})
