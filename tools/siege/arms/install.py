"""Put the new shield and sword into army_armor.glb (Shu) and wei_sword.glb (Wei). Names, bones, clips and grip points stay. Writes into meshmoor."""
import json, struct, numpy as np, cv2, os, sys
from fit import *
D = np.load('shape.npz'); OUT = '/home/claude/meshmoor/styles/three-kingdoms/realistic/characters/'; TEX = 1024
def frames(V, Sw):
    e, R, t, mx = icp(SH, V, starts); assert mx < 1e-3, ('shield', e, mx)
    a, s = sword_frame(Sw); a = -a if abs(s.min()) > abs(s.max()) else a; c = Sw.mean(0); s = (Sw - c) @ a; top = s.max(); o = top - .875; per = Sw - c - np.outer(s, a); gm = per[(s > o - .11) & (s < o + .073)].mean(0); sp = per[s > top - 1e-3].mean(0) - gm
    z = -(sp - a * (sp @ a)); z /= np.linalg.norm(z); return (R, t), (np.stack([np.cross(a, z), a, z], 1), c + a * o + gm)
class Glb:
    def __init__(s, p): s.j, b = load(p); s.b = bytearray(b[:s.j['buffers'][0]['byteLength']])
    def add(s, A, ct, ty, target, norm=False, mm=False):
        A = np.ascontiguousarray(A); s.b += b'\0' * (-len(s.b) % 4); s.j['bufferViews'].append({'buffer': 0, 'byteOffset': len(s.b), 'byteLength': A.nbytes, 'target': target}); s.b += A.tobytes(); a = {'bufferView': len(s.j['bufferViews']) - 1, 'componentType': ct, 'count': len(A) if A.ndim > 1 else A.size, 'type': ty}
        if norm: a['normalized'] = True
        if mm: a['min'], a['max'] = A.min(0).tolist(), A.max(0).tolist()
        s.j['accessors'].append(a); return len(s.j['accessors']) - 1
    def attrs(s, V, N, U, C, J, W): return {'POSITION': s.add(V.astype('<f4'), 5126, 'VEC3', 34962, mm=True), 'NORMAL': s.add(N.astype('<f4'), 5126, 'VEC3', 34962), 'TEXCOORD_0': s.add((np.clip(U, 0, 1) * 65535 + .5).astype('<u2'), 5123, 'VEC2', 34962, True), 'COLOR_0': s.add(C.astype('<u2'), 5123, 'VEC4', 34962, True), 'JOINTS_0': s.add(J.astype('u1'), 5121, 'VEC4', 34962), 'WEIGHTS_0': s.add(W.astype('u1'), 5121, 'VEC4', 34962, True)}
    def gc(s):                                          # drop data nobody uses any more
        used = set()
        def walk(o, k=None):
            if isinstance(o, dict):
                for q, v in o.items():
                    if q in ('attributes',): used.update(v.values())
                    elif q in ('indices', 'inverseBindMatrices', 'input', 'output') and isinstance(v, int): used.add(v)
                    elif q == 'targets': [used.update(t.values()) for t in v]
                    else: walk(v, q)
            elif isinstance(o, list): [walk(v, k) for v in o]
        for k in ('meshes', 'skins', 'animations'): walk(s.j.get(k, []))
        ren = {a: i for i, a in enumerate(sorted(used))}; old = s.j['accessors']; views = s.j['bufferViews']; keepv = {}; nb = bytearray(); nv = []
        def view(i):
            if i not in keepv: v = dict(views[i]); nb.extend(b'\0' * (-len(nb) % 4)); o = v.get('byteOffset', 0); d = s.b[o:o + v['byteLength']]; v['byteOffset'] = len(nb); nb.extend(d); keepv[i] = len(nv); nv.append(v)
            return keepv[i]
        acs = []
        for a in sorted(used):
            q = json.loads(json.dumps(old[a]))
            if 'bufferView' in q: q['bufferView'] = view(q['bufferView'])
            if 'sparse' in q: [q['sparse'][k].__setitem__('bufferView', view(q['sparse'][k]['bufferView'])) for k in ('indices', 'values')]
            acs.append(q)
        assert not any('bufferView' in i for i in s.j.get('images', []))
        def fix(o):
            if isinstance(o, dict):
                for q, v in o.items():
                    if q == 'attributes': o[q] = {k: ren[x] for k, x in v.items()}
                    elif q == 'targets': o[q] = [{k: ren[x] for k, x in t.items()} for t in v]
                    elif q in ('indices', 'inverseBindMatrices', 'input', 'output') and isinstance(v, int): o[q] = ren[v]
                    else: fix(v)
            elif isinstance(o, list): [fix(v) for v in o]
        for k in ('meshes', 'skins', 'animations'): fix(s.j.get(k, []))
        s.j['accessors'], s.j['bufferViews'], s.b = acs, nv, nb
    def save(s, p):
        s.gc(); s.b += b'\0' * (-len(s.b) % 4); s.j['buffers'] = [{'byteLength': len(s.b)}]; js = json.dumps(s.j, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
        open(p, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(s.b)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(s.b), b'BIN\0') + bytes(s.b)); print(os.path.basename(p), os.path.getsize(p) // 1024, 'KB')
    def material(s, name, uris):
        s.j['images'] = s.j.get('images', []); ix = []
        for u in uris: s.j['images'].append({'uri': u}); s.j['textures'].append({'source': len(s.j['images']) - 1, 'sampler': 0} if s.j.get('samplers') else {'source': len(s.j['images']) - 1}); ix.append(len(s.j['textures']) - 1)
        return {'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': ix[0]}, 'metallicRoughnessTexture': {'index': ix[2]}}, 'normalTexture': {'index': ix[1]}, 'occlusionTexture': {'index': ix[2]}}
def placed(n, fr): R, t = fr; return D[n + 'V'] @ R.T + t, D[n + 'N'] @ R.T, D[n + 'U'], D[n + 'F']
def jpg(p, A, q): cv2.imwrite(p, A, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); print(os.path.basename(p), A.shape[:2], os.path.getsize(p) // 1024, 'KB')
sm = lambda f: cv2.resize(cv2.imread(f, 1), (TEX, TEX), interpolation=cv2.INTER_AREA)

def shu():
    g = Glb(P0 + 'army_armor.glb'); j = g.j; a = mesh(j, bytes(g.b), 'w_shield'); b = mesh(j, bytes(g.b), 'w_sword'); fr = frames(a['POSITION'], b['POSITION'])
    for k, q in (('base', 90), ('normal', 88), ('orm', 86)): jpg(OUT + f'tex/arms_shu_{k}.jpg', sm(f'shu_{k}.png'), q)
    j['materials'].append(g.material('Arms', [f'tex/arms_shu_{k}.jpg' for k in ('base', 'normal', 'orm')])); mi = len(j['materials']) - 1
    for n, nm, o, f in (('shield', 'w_shield', a, fr[0]), ('sword', 'w_sword', b, fr[1])):
        V, N, U, F = placed(n, f); k = len(V); m = next(m for m in j['meshes'] if m['name'] == nm)['primitives'][0]; m['attributes'] = g.attrs(V, N, U, np.full((k, 4), 65535), np.repeat(o['JOINTS_0'][:1], k, 0), np.repeat(o['WEIGHTS_0'][:1], k, 0)); m['indices'] = g.add(F.astype('<u2').reshape(-1), 5123, 'SCALAR', 34963); m['material'] = mi
    g.save(OUT + 'army_armor.glb')
def wei():
    """body, sword and shield are one mesh here (the game drops the weapons by index range), so the body's texture and the weapons' go side by side on one sheet"""
    g = Glb(P0 + 'wei_sword.glb'); j = g.j; X = mesh(j, bytes(g.b), 'Soldier'); I = X['F'].reshape(-1); ws = {w['bone']: w for w in j['scenes'][0]['extras']['weapons']}; ids = {k: np.unique(I[w['start']:w['start'] + w['count']]) for k, w in ws.items()}
    fr = frames(X['POSITION'][ids['GripL']], X['POSITION'][ids['GripR']]); s0 = min(w['start'] for w in ws.values()); body = I[:s0]; ub, inv = np.unique(body, return_inverse=True)
    for k, q in (('base', 90), ('normal', 88), ('orm', 86)): a = cv2.imread(P0 + f'tex/gear_{k}.jpg', 1); a = cv2.resize(a, (TEX, TEX), interpolation=cv2.INTER_AREA) if a.shape[0] != TEX else a; jpg(OUT + f'tex/wei_sword_{k}.jpg', np.concatenate([a, sm(f'wei_{k}.png')], 1), q)
    A = {k: [X[k][ub]] for k in ('POSITION', 'NORMAL', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0')}; U = [X['TEXCOORD_0'][ub] / 65535 * [.5, 1]]; F = [inv]; n = len(ub); st = s0
    for bone, nm, f in (('GripR', 'sword', fr[1]), ('GripL', 'shield', fr[0])):
        V, N, u, fc = placed(nm, f); k = len(V); i0 = ids[bone][:1]
        for q, v in (('POSITION', V), ('NORMAL', N), ('COLOR_0', np.full((k, 4), 65535)), ('JOINTS_0', np.repeat(X['JOINTS_0'][i0], k, 0)), ('WEIGHTS_0', np.repeat(X['WEIGHTS_0'][i0], k, 0))): A[q].append(v)
        U.append(u * [.5, 1] + [.5, 0]); F.append(fc.reshape(-1) + n); ws[bone]['start'], ws[bone]['count'] = st, fc.size; st += fc.size; n += k
    assert n < 65535; m = next(m for m in j['meshes'] if m['name'] == 'Soldier')['primitives'][0]; assert 'targets' not in m
    m['attributes'] = g.attrs(*(np.concatenate(x) for x in (A['POSITION'], A['NORMAL'], U, A['COLOR_0'], A['JOINTS_0'], A['WEIGHTS_0']))); m['indices'] = g.add(np.concatenate(F).astype('<u2'), 5123, 'SCALAR', 34963)
    nw = g.material('Soldier', [f'tex/wei_sword_{k}.jpg' for k in ('base', 'normal', 'orm')]); j['materials'].append(nw); m['material'] = len(j['materials']) - 1; g.save(OUT + 'wei_sword.glb')
shu(); wei()
