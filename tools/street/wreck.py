"""The wrecked saloon: our own sedan_body_mid with four wheel_cap_mid, crumpled, rusted, glass broken -> vehicles/wrecks/sedan_wrecked.glb
  python3 tools/street/wreck.py      needs numpy, scipy"""
import json, math, os, struct, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitbash import REAL, lin
from apocalypse import register

# traffic.py can supply a staging folder with the chosen source LODs.
staging = sys.argv[2] if len(sys.argv) == 3 and sys.argv[1] == '--stage' else None
CARS = staging or os.path.join(REAL, 'vehicles/cars')
SIZE = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = WIDE[a['type']]; t = np.dtype(SIZE[a['componentType']]); off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', 0)
        if st and st != w * t.itemsize: return np.array([np.frombuffer(bin_, t, w, off + k * st) for k in range(a['count'])])
        out = np.frombuffer(bin_, t, a['count'] * w, off).reshape(a['count'], w)
        return out / np.iinfo(t).max if a.get('normalized') else out
    return j, bin_, acc

body, bb, A = load(os.path.join(CARS, 'sedan_body_mid.glb')); wheel, wb, W = load(os.path.join(CARS, 'car_wheel_cap_mid.glb'))
rng = np.random.default_rng(5); blob = b''; views = []; accs = []; meshes = []; nodes = []

def put(a, typ, ct, target=None, **kw):
    global blob
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, **({'target': target} if target else {})}); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4)
    accs.append({'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': typ, **kw}); return len(accs) - 1

def vnoise(p, f, seed):
    q = p * f + seed * 7.13
    return (np.sin(q[:, 0] * 1.9 + np.sin(q[:, 2] * 2.7)) * np.sin(q[:, 1] * 2.3 + q[:, 0] * .7) + np.sin(q[:, 2] * 3.1 + q[:, 1] * 1.3) * np.sin(q[:, 0] * 1.1 - q[:, 2]))

def crumple(p):
    p = p.copy(); x, y, z = p[:, 0].copy(), p[:, 1].copy(), p[:, 2].copy()
    f = np.clip((z - 1.25) / .95, 0, 1); side = .55 + .45 * np.clip(x / .8 + .3, 0, 1)          # the left front took the hit
    p[:, 2] -= .34 * f ** 1.5 * side + .04 * f * vnoise(p, 9, 2)
    top = np.clip((y - .62) / .3, 0, 1) * np.clip((z - .95) / .35, 0, 1) * np.clip((2.35 - z) / .25, 0, 1)
    p[:, 1] += top * (.15 * np.maximum(0, 1 - np.abs(z - 1.55 + .25 * x) / .28) - .08 * np.maximum(0, 1 - np.abs(z - 2.0) / .25) + .035 * vnoise(p, 7, 1))
    p[:, 0] += f * .035 * vnoise(p, 6, 4)
    dent = np.exp(-(((z + .2) / .45) ** 2 + ((y - .65) / .25) ** 2)) * (x < -.6); p[:, 0] += .09 * dent
    p[:, 1] -= .045 * np.clip((z + .3) / 2, 0, 1) * np.clip(-x / .8 + .5, 0, 1) * (y > .25)      # sits low on the flat tyre
    return p

mats = json.loads(json.dumps(body['materials']))
for m in mats:
    pm = m['pbrMetallicRoughness']
    if m['name'] == 'Paint': pm['baseColorFactor'] = [1, 1, 1, 1]; pm.pop('metallicRoughnessTexture', None); pm.update(metallicFactor=.15, roughnessFactor=.72)
    if m['name'] == 'Trim': pm['roughnessFactor'] = 1
    if m['name'] == 'Plate': pm['baseColorFactor'] = [.35, .34, .3, 1]

def colours(P, name):
    n = len(P); C = np.ones((n, 3))
    if name == 'Paint':
        base = lin('#4f626b'); rust = lin('#74442a'); dirt = lin('#6b6253')
        C[:] = base * (1 + .12 * vnoise(P, 4, 3))[:, None]
        r = np.clip((vnoise(P, 5.5, 8) + .6 * vnoise(P, 14, 9) - .55) * 1.6 + .5 * np.clip((P[:, 2] - 1.6) * 1.5, 0, 1) * (vnoise(P, 8, 11) > 0), 0, 1)[:, None]
        C = C * (1 - r) + rust * r
        d = (.75 * np.clip(1 - (P[:, 1] - .2) / .55, 0, 1))[:, None]; C = C * (1 - d) + dirt * d
    elif name in ('Trim', 'Rim'):
        C *= (.72 + .18 * np.clip(vnoise(P, 6, 5), -1, 1))[:, None]
        if name == 'Rim': C = C * np.where((vnoise(P, 11, 6) > -.1)[:, None], np.array([.85, .5, .3]), 1.)
    elif name == 'Plate': C *= .7
    return np.clip(C, 0, 1).astype('<f4')

def emit(P, N, UV, I, mat, name):
    at = {'POSITION': put(np.ascontiguousarray(P.astype('<f4')), 'VEC3', 5126, 34962, min=P.astype('<f4').min(0).tolist(), max=P.astype('<f4').max(0).tolist()), 'NORMAL': put(np.ascontiguousarray(N.astype('<f4')), 'VEC3', 5126, 34962),
          'TEXCOORD_0': put(np.ascontiguousarray(UV.astype('<f4')), 'VEC2', 5126, 34962), 'COLOR_0': put(colours(P, name), 'VEC3', 5126, 34962)}
    ix = np.ascontiguousarray(I.astype('<u4')); return {'attributes': at, 'indices': put(ix, 'SCALAR', 5125, 34963), 'material': mat}

def renormal(P0, P1, N, I):
    """turn each old normal by as much as its surface turned"""
    def vn(P):
        key = np.round(P * 1000).astype(np.int64); _, back = np.unique(key, axis=0, return_inverse=True); back = back.ravel()
        T = I.reshape(-1, 3); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); acc = np.zeros((back.max() + 1, 3))
        for k in range(3): np.add.at(acc, back[T[:, k]], f)
        return acc[back] / (np.linalg.norm(acc[back], axis=1)[:, None] + 1e-12)
    out = N + vn(P1) - vn(P0); return out / (np.linalg.norm(out, axis=1)[:, None] + 1e-12)

flat_y = lambda P: np.where(P[:, 1:2] < .03, P[:, 1:2], P[:, 1:2])
tris = 0
for nd in body['nodes']:
    if 'mesh' not in nd or nd['name'] in ('headlight_r',): continue
    t = np.array(nd.get('translation', [0, 0, 0])); prims = []
    for pr in body['meshes'][nd['mesh']]['primitives']:
        P0 = A(pr['attributes']['POSITION']) + t; N = A(pr['attributes']['NORMAL']).astype(float); UV = A(pr['attributes']['TEXCOORD_0']); I = A(pr['indices']).ravel().astype(np.int64)
        mat = body['materials'][pr['material']]['name']; T = I.reshape(-1, 3); c = P0[T].mean(1)
        if mat == 'Glass' or mat == 'LampGlass':           # side windows gone in part, holes in the screens
            hole = np.zeros(len(T), bool)
            if nd['name'] in ('door_fl', 'door_rr'): hole = vnoise(c, 2, 1) > -2 if nd['name'] == 'door_fl' else vnoise(c, 6, 2) > -.2
            elif nd['name'] == 'windshield': hole = np.linalg.norm(c[:, :2] - [.32, 1.22], axis=1) < .27
            elif nd['name'] == 'glass_rear': hole = c[:, 0] < -.05
            elif nd['name'] == 'headlight_l': hole = np.ones(len(T), bool)
            T = T[~hole]
            if not len(T): continue
            I = T.ravel()
        P = crumple(P0)
        if nd['name'] == 'door_fr':                        # hangs a little open
            hinge = np.array([-.86, 0, .8]); a = math.radians(14); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); P = (P - hinge) @ R.T + hinge; N = N @ R.T
        prims.append(emit(P, renormal(P0, P, N, I), UV, I, pr['material'], mat)); tris += len(I) // 3
    meshes.append({'name': nd['name'], 'primitives': prims}); nodes.append({'name': nd['name'], 'mesh': len(meshes) - 1})

# wheels, with their own pictures
off_i, off_t = 3, len(body['textures']); images = body['images']; wm = json.loads(json.dumps(wheel['materials'][0])); wm['name'] = 'Wheel'
def shift(o):
    for k, v in o.items():
        if isinstance(v, dict): shift(v) if 'index' not in v else v.__setitem__('index', v['index'] + off_t)
shift(wm); mats.append(wm); wheel_mat = len(mats) - 1
for nd in body['nodes']:
    if not nd['name'].startswith('wheel_'): continue
    t = np.array(nd['translation'], float); right = t[0] < 0; flat = nd['name'] == 'wheel_fr'; prims = []
    for pr in wheel['meshes'][0]['primitives']:
        P = W(pr['attributes']['POSITION']).astype(float); N = W(pr['attributes']['NORMAL']).astype(float); UV = W(pr['attributes']['TEXCOORD_0']); I = W(pr['indices']).ravel()
        if right: P = P * [-1, 1, -1]; N = N * [-1, 1, -1]
        rim = np.hypot(P[:, 1], P[:, 2]) < .22; P = P + t
        low = .09 if flat else .018; sq = P[:, 1] < low; P[sq, 0] += np.sign(t[0]) * (.02 if flat else .008) * (~rim[sq]); P[sq, 1] = low
        P[:, 1] -= low
        P = crumple(P) if nd['name'] != 'wheel_fl' else P - [0, 0, .12]
        if flat: P[:, 1] = np.maximum(P[:, 1], 0)
        # one material, rim vertices rusted through the colour
        col = colours(P, 'Trim'); col[rim] = np.clip(col[rim] * [.8, .45, .28], 0, 1)
        at = {'POSITION': put(np.ascontiguousarray(P.astype('<f4')), 'VEC3', 5126, 34962, min=P.astype('<f4').min(0).tolist(), max=P.astype('<f4').max(0).tolist()), 'NORMAL': put(np.ascontiguousarray(N.astype('<f4')), 'VEC3', 5126, 34962),
              'TEXCOORD_0': put(np.ascontiguousarray(UV.astype('<f4')), 'VEC2', 5126, 34962), 'COLOR_0': put(col.astype('<f4'), 'VEC3', 5126, 34962)}
        prims.append({'attributes': at, 'indices': put(np.ascontiguousarray(I.astype('<u4')), 'SCALAR', 5125, 34963), 'material': wheel_mat}); tris += len(I) // 3
    meshes.append({'name': nd['name'], 'primitives': prims}); nodes.append({'name': nd['name'], 'mesh': len(meshes) - 1})

textures = list(body['textures']); imgs = []
for j, b in ((body, bb), (wheel, wb)):
    for im in j['images']:
        v = j['bufferViews'][im['bufferView']]; raw = np.frombuffer(b, 'u1', v['byteLength'], v.get('byteOffset', 0))
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw)}); blob += raw.tobytes(); blob += b'\0' * (-len(blob) % 4); imgs.append({'bufferView': len(views) - 1, 'mimeType': im['mimeType']})
textures += [{**t, 'source': t['source'] + len(body['images']), 'sampler': 0} for t in wheel['textures']]

lo = np.min([a['min'] for a in accs if 'min' in a], axis=0); hi = np.max([a['max'] for a in accs if 'max' in a], axis=0)
j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/street/wreck.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': mats, 'textures': textures, 'samplers': body['samplers'], 'images': imgs, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
for k in ('extensionsUsed',):
    if k in body: j[k] = body[k]
s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4); path = os.path.join(staging or os.path.join(REAL, 'vehicles/wrecks'), 'sedan_wrecked.glb')
open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(blob)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
info = {'file': 'vehicles/wrecks/sedan_wrecked.glb', 'tris': tris, 'size': [round(float(v), 2) for v in hi - lo]}; print(info, 'low', lo[1], os.path.getsize(path) // 1024, 'KB')
if not staging:
    register('sedan_wrecked', 'vehicles/wrecks', '撞毀轎車', info, '由 sedan_body_mid 改：車頭撞凹、玻璃破、鏽斑、右前輪沒氣')
