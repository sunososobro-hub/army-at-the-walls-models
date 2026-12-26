"""The roll-up shutter in two pieces, so that a game can roll it up: shutter_curtain (slats, bottom bar, handles, stickers) and shutter_frame (box, rails, switch).
  python3 tools/house/shutter_split.py        needs numpy
Both are cut out of house_parts/ground_floor/shutter.glb and keep its origin, so together they are that file. The curtain has a back too: from inside the house one sees it.
Move shutter_curtain straight up to open it: 2.35 m is all the way. It goes into the wall above; nothing in the files hides it."""
import json, os, struct, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, 'styles/taiwan/lowpoly'); D = 'house_parts/ground_floor/'
TYPE = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}; WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def read(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
    def get(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = WIDTH[a['type']]; t = TYPE[a['componentType']]; size = np.dtype(t).itemsize * w
        assert v.get('byteStride', size) == size, 'interleaved'
        return np.frombuffer(data, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    out = []
    for node in j['nodes']:
        assert not {'translation', 'rotation', 'scale', 'matrix'} & set(node); p, = j['meshes'][node['mesh']]['primitives']
        out.append((node['name'], j['materials'][p['material']], {k: get(i) for k, i in p['attributes'].items()}, get(p['indices']).reshape(-1, 3).astype(int)))
    return out

def pieces(P, I):
    """triangles that hang together"""
    key = {}; at = [key.setdefault(tuple(np.round(p, 3)), len(key)) for p in P]; up = list(range(len(key)))
    def top(x):
        while up[x] != x: x = up[x]
        return x
    for a, b, c in I: up[top(at[a])] = top(at[b]); up[top(at[b])] = top(at[c])
    groups = {}
    for t in I: groups.setdefault(top(at[t[0]]), []).append(t)
    return [np.array(g) for g in groups.values()]

def is_frame(name, lo, hi): return lo[1] > 2.44 or lo[0] > 1.84 or (name.startswith('metal') and hi[1] - lo[1] > 2)

def save(name, parts):
    views, acc, nodes, meshes, mats, buf = [], [], [], [], [], b''
    def put(a, kind, target, ends=False):
        nonlocal buf
        a = np.ascontiguousarray(a); views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, 'target': target}); buf += a.tobytes(); buf += b'\0' * (-len(buf) % 4)
        code = {np.dtype(t): c for c, t in TYPE.items()}[a.dtype]; e = {'bufferView': len(views) - 1, 'componentType': code, 'count': len(a), 'type': kind}
        if ends: e.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(e); return len(acc) - 1
    tris, lo, hi = 0, [], []
    for n, mat, at, I in parts:
        used, ix = np.unique(I, return_inverse=True); ix = ix.reshape(-1, 1).astype('<u2'); tris += len(ix) // 3; P = at['POSITION'][used]; lo.append(P.min(0)); hi.append(P.max(0))
        a = {k: put(v[used], {2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[v.shape[1]], 34962, k == 'POSITION') for k, v in at.items()}
        mats.append(mat); meshes.append({'name': n, 'primitives': [{'attributes': a, 'indices': put(ix, 'SCALAR', 34963), 'material': len(mats) - 1}]}); nodes.append({'name': n, 'mesh': len(meshes) - 1})
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/house/shutter_split.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': mats, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}]}
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(os.path.join(OUT, D, name + '.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(buf)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(buf), 0x4E4942) + buf)
    return {'file': f'{D}{name}.glb', 'tris': tris, 'size': [round(float(v), 2) for v in np.max(hi, 0) - np.min(lo, 0)]}

if __name__ == '__main__':
    curtain, frame, total = [], [], 0
    for name, mat, at, I in read(os.path.join(OUT, D, 'shutter.glb')):
        total += len(I); G = pieces(at['POSITION'], I); ends = [(at['POSITION'][g.ravel()].min(0), at['POSITION'][g.ravel()].max(0)) for g in G]
        for into, want in ((frame, True), (curtain, False)):
            mine = [g for g, (lo, hi) in zip(G, ends) if is_frame(name, lo, hi) == want]
            if not mine: continue
            T = np.concatenate(mine); A = at
            if not want and not name.startswith('body'):                    # the back: the same slats and bar, turned round
                n = len(at['POSITION']); A = {k: np.concatenate([v, -v if k == 'NORMAL' else v]) for k, v in at.items()}; T = np.concatenate([T, T[:, ::-1] + n])
            into.append((name, mat, A, T))
    F = os.path.join(OUT, 'index.json'); raw = open(F, encoding='utf8').read(); ix = json.loads(raw); items = ix['categories']['house_parts']['items']
    for name, zh, parts in (('shutter_curtain', '鐵捲門的門片（往上推就開）', curtain), ('shutter_frame', '鐵捲門的捲箱和軌道', frame)):
        items[name] = {'zh': zh, **save(name, parts)}; print(name, items[name]['tris'], items[name]['size'])
    open(F, 'w', encoding='utf8').write(json.dumps(ix, ensure_ascii=False, indent=1 if '\n ' in raw else None) + ('\n' if raw.endswith('\n') else '')); print('of', total)
