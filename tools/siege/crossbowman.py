"""Near Wei crossbowman (issue #146): new lamellar armour, shoulder guards, helmet, belt and cloth for `Soldier` and `Cloth` of hero_xbow.glb, in the look of army_armor.glb (issue #57).
  python3 tools/siege/crossbowman.py <folder with the OLD hero_xbow.glb and tex/hero_*.jpg> <folder with the OLD army_armor.glb and tex/gear_*.jpg> <output folder>
Old files: git show f3177ba:styles/three-kingdoms/realistic/characters/hero_xbow.glb (and tex/), git show 5c946e3:.../army_armor.glb (and tex/).
Both men have the same body, so the strips of the old army_armor give the rows; army_kit.py does the painting and the pieces. Only here: rounder plates with more faces, shoulder guards (rows taken from the crossbowman's own old plates), the finer cloth of the old file.
The look is painted in tex/army_kit_*.jpg, which the game already loads for army_armor. tex/hero_{base,normal,orm}.jpg now holds only the crossbow's corner of the old sheet.
Skin, brows, beards, crossbow shape, bones and clips are copied as they are. Shoulder guards, edging and plate size are guesses (推測)."""
import json, os, struct, sys, numpy as np, cv2
HERO, ARMY, OUT = sys.argv[1:4]; ME = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ME); sys.argv = [sys.argv[0], ARMY, OUT]
import army_kit as K
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
rng = K.rng = np.random.default_rng(146); BULGE, ROLL = .0020, .0012

# ---------------------------------------------------------------- one plate, finer than in army_kit
# columns across, rows down; the last row is cut in at both lower corners
GU, GV = np.array([0, .22, .5, .78, 1]), np.array([0, .90, 1]); LU = np.array([.17, .30, .5, .70, .83])
def plates(name, top, bot, shut, c, ax, pitch, flip, lift, carry, gain=1.):
    s = np.linspace(0, 1, len(top)); n = max(2, round(K.even(bot)[1] / pitch)); axis = np.cross(*ax); at = lambda Q, u: np.stack([np.interp(u % 1 if shut else np.clip(u, 0, 1), s, Q[:, k]) for k in range(3)], 1)
    fu = np.concatenate([GU, GU, LU]); fv = np.repeat(GV, 5); r = np.arange(15).reshape(3, 5); F = [f for i in range(2) for j in range(4) for f in ((r[i, j], r[i + 1, j], r[i + 1, j + 1]), (r[i, j], r[i + 1, j + 1], r[i, j + 1]))]
    rim = np.array([0, 5, 10, 11, 13, 14]) if not name.startswith('neck') else np.array([5, 10, 14]); m = len(rim); lap = K.LAP / n
    for i in range(n):
        a, e = i / n, (i + 1) / n; e, a = (e + lap if shut or i < n - 1 else 1., a) if not flip else (e, a - lap if shut or i else 0.); f = 1 - fu if flip else fu; u = a + (e - a) * f
        T, B = at(top, u), at(bot, u); V = T + (B - T) * (fv * (1 + rng.normal(0, .010)))[:, None]; t = at(bot, u + .004) - at(bot, u - .004); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; w = B - T; w /= np.linalg.norm(w, axis=1, keepdims=True); nn = np.cross(t, w); nn /= np.linalg.norm(nn, axis=1, keepdims=True); o = V - c; o -= np.outer(o @ axis, axis); nn *= np.sign((nn * o).sum(1, keepdims=True)); tt = -t if flip else t
        q = 2 * fu - 1; V = V + nn * (lift * (K.LIFT * (1 - fu) + BULGE * (1 - q ** 2) - ROLL * (fv > .95) + rng.normal(0, .0004)) + .0012 - .0055 * (1 - fv))[:, None]; tilt = rng.normal(0, .045, 2)
        N = nn + tt * (q * .24 + tilt[0])[:, None] + w * (tilt[1] + .28 * (fv > .95))[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True); k = int(rng.integers(0, 18)); cell = (k % 6 / 6 + .004, k // 6 / 3 + .003, 1 / 6 - .008, 1 / 3 - .006)
        wt, sh = carry(V); col = np.clip(sh / .74, 0, 1) ** .8 * gain * np.clip(rng.normal(.98, .10), .74, 1.22); U = K.uv('plate', fu, fv, cell)
        out = tt[rim] * q[rim][:, None] + w[rim] * (fv[rim] > .95)[:, None]; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9; j = np.arange(m - 1); a0, b0 = 15 + j, 15 + m + j
        K.put(np.concatenate([V, V[rim], V[rim] - nn[rim] * K.THICK]), np.concatenate([N, out + nn[rim] * .5, out]), np.concatenate([U, U[rim], U[rim]]), np.concatenate([F, np.stack([a0, b0, b0 + 1], 1), np.stack([a0, b0 + 1, a0 + 1], 1)]), np.r_[col, col[rim] * 1.15, col[rim] * .5], np.concatenate([wt, wt[rim], wt[rim]])); K.NP[0] += 1
def row(name, sel, c, ax, pitch=K.PITCH, flip=False, lift=1., gain=1.):      # takes the place of army_kit.row: same edges, finer plates
    ids = np.unique(K.BODY[sel]); top, shut = K.curve(ids[K.vv[ids] < .1], c, ax); bot, _ = K.curve(ids[K.vv[ids] > .9], c, ax); top, bot = K.even(top)[0], K.even(bot)[0]
    if shut: k = np.argmin(np.linalg.norm(bot[:-1, [0, 2]] - top[0, [0, 2]], axis=1)); bot = np.concatenate([np.roll(bot[:-1], -k, 0), bot[k:k + 1]])
    top, bot = K.smooth(top, shut), K.smooth(bot, shut); K.EDGE[name] = (top, bot); plates(name, top, bot, shut, c, ax, pitch, flip, lift, K.carry, gain)
K.row = row

# ---------------------------------------------------------------- the crossbowman's old file
d = open(f'{HERO}/hero_xbow.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; return np.frombuffer(BIN, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
assert len(J['materials']) == 4, 'this file already has the new armour'
PRS = {m['name']: m['primitives'][0] for m in J['meshes']}; two = [{k: acc(i) for k, i in PRS[n]['attributes'].items()} for n in ('Cloth', 'Soldier')]; H = {k: np.concatenate([t[k] for t in two]) for k in two[0]}
FACE = np.concatenate([acc(PRS['Cloth']['indices']).reshape(-1, 3).astype(int), acc(PRS['Soldier']['indices']).reshape(-1, 3).astype(int) + len(two[0]['POSITION'])])
HP, HC, HU = H['POSITION'].astype(float), H['COLOR_0'][:, :3] / 65535, H['TEXCOORD_0'] / 65535 * 2048; HW = np.zeros((len(HP), 15)); np.add.at(HW, (np.arange(len(HP))[:, None], H['JOINTS_0']), H['WEIGHTS_0'] / 255.)

def shoulders():
    """every old plate is its own piece: 8 face points (3 at the top), then rims. Its top and foot points give the edges of the row"""
    fu = HU[FACE].mean(1); f = FACE[(fu[:, 0] > 1024) & (fu[:, 1] < 320)]; key = np.unique(HP.round(5), axis=0, return_inverse=True)[1].reshape(-1); g = key[f]; m = key.max() + 1
    lab = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (m, m)), False)[1][key]; ids = np.unique(f); names = [J['nodes'][x]['name'] for x in J['skins'][0]['joints']]; ua = [i for i, x in enumerate(names) if x.startswith('UpperArm')]
    P = []
    for l in np.unique(lab[ids]):
        v = ids[lab[ids] == l]
        if HW[v][:, ua].sum(1).mean() < .35 or HP[v, 1].mean() < 1.05: continue
        P.append(v)
    allv = np.concatenate(P); tree = cKDTree(HP[allv])
    def carry(Q): D, i = tree.query(Q, 8); k = 1 / (D + .004) ** 2; k /= k.sum(1, keepdims=True); return (HW[allv][i] * k[..., None]).sum(1), np.clip(.40 + .60 * (HC[allv][i].mean(-1) * k).sum(1), .5, .74)
    for s in (1, -1):
        side = [v for v in P if HP[v, 0].mean() * s > 0]; vf = lambda v: HU[v, 1] / 320; tops = np.array([HP[v[vf(v) < .1]].mean(0) for v in side]); down = np.array([HP[v[vf(v) > .9]].mean(0) - HP[v[vf(v) < .1]].mean(0) for v in side]).mean(0); down /= np.linalg.norm(down)
        h = tops @ down; o = np.argsort(h); cut = np.flatnonzero(np.diff(h[o]) > .018) + 1; rows = [r for r in np.split(o, cut) if len(r) > 3]; print('shoulder', s, 'rows', [len(r) for r in rows])
        x = np.array([0, 0, 1.]) - down * down[2]; x /= np.linalg.norm(x); z = np.cross(x, down)
        for i, r in enumerate(rows):
            vs = np.concatenate([side[j] for j in r]); q = vf(vs); c = HP[vs].mean(0) - np.array([s * .030, 0, 0]); ang = lambda Q: np.arctan2((Q - c) @ (z * np.sign(z[0]) * s), (Q - c) @ x)
            def edge(sel):                       # smooth line through the points of one edge, by angle round the arm
                Q = HP[vs[sel]]; a = ang(Q); a = (a + np.pi / 2) % (2 * np.pi) - np.pi / 2; G = np.linspace(a.min(), a.max(), 41); M = np.stack([np.poly1d(np.polyfit(a, Q[:, k], 5))(G) for k in range(3)], 1); return K.even(M)[0]
            top, bot = edge(q < .1), edge(q > .94); plates('sh', top, bot, False, c, np.array([x, z]), K.PITCH, s < 0, 1., carry, .95)
            if i == 0:                          # silk edging that closes the gap to the sleeve
                E = K.even(top, 13)[0]; o_ = E - c; o_ -= np.outer(o_ @ down, down); o_ /= np.linalg.norm(o_, axis=1, keepdims=True); V = np.stack([E + o_ * a - down * y for a, y in ((-.016, .006), (-.003, .0065), (.0045, .0030), (.0058, -.013))]); K.grid(V, K.uv('tape', np.linspace(0, .7, 13)[None] * np.ones((4, 1)), np.array([0, .1, .25, 1])[:, None] * np.ones(13)), lambda V: V - (c + down * .05), .9, carry(V.reshape(-1, 3))[0])

def cloth():
    """army_kit.body() on the finer cloth of the old crossbowman"""
    K.OLD, K.BODY, K.P, K.C, K.UV, K.W = H, FACE, HP, HC, HU, HW; K.fu, K.fp = HU[FACE].mean(1), HP[FACE].mean(1); K.LEA = K.inr(1024, 1280, 512, 256); K.CHIN = K.LEA & (HW[FACE][..., K.HEAD].min(1) > .5); K.CLOTH = K.inr(1024, 896, 1024, 128); K.body()

# ---------------------------------------------------------------- write
BOX = (1024, 1280, 1024, 512)                   # the crossbow's part of the old 2048 sheet
def crop():
    for k in ('base', 'normal', 'orm'):
        I = cv2.imread(f'{HERO}/tex/hero_{k}.jpg'); assert I.shape[:2] == (2048, 2048); x, y, w, h = BOX; cv2.imwrite(f'{OUT}/tex/hero_{k}.jpg', I[y:y + h, x:x + w], [cv2.IMWRITE_JPEG_QUALITY, 93])
def save():
    n = len(J['images']); J['images'] += [{'uri': f'tex/army_kit_{k}.jpg'} for k in ('base', 'normal', 'orm')]; t = len(J['textures']); J['textures'] += [{'source': n + i, 'sampler': 0, 'name': f'tex/army_kit_{k}.jpg'} for i, k in enumerate(('base', 'normal', 'orm'))]
    def dress(m): m['pbrMetallicRoughness']['baseColorTexture']['index'] = t; m['normalTexture']['index'] = t + 1; m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'] = m['occlusionTexture']['index'] = t + 2; return m
    M = J['materials']; dress(M[PRS['Cloth']['material']]); M.append(dress(json.loads(json.dumps(M[PRS['Soldier']['material']])))); PRS['Soldier']['material'] = len(M) - 1       # the old `Soldier` material stays for the crossbow
    buf, av, bv, used, seen = bytearray(), [], [], {}, {}
    def view(data, target=None): buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}; v.update({'target': target} if target else {}); buf.extend(data); bv.append(v); return len(bv) - 1
    def old(i):
        if i in used: return used[i]
        a = json.loads(json.dumps(J['accessors'][i]))
        for o in [a] + [a['sparse'][k] for k in ('indices', 'values') if 'sparse' in a]:
            if 'bufferView' not in o: continue
            b = o['bufferView']; v = J['bufferViews'][b]; assert 'byteStride' not in v
            if b not in seen: seen[b] = view(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v.get('target'))
            o['bufferView'] = seen[b]
        av.append(a); used[i] = len(av) - 1; return used[i]
    def fresh(X, ct, ty, tg, norm=False, mm=False): a = {'bufferView': view(np.ascontiguousarray(X).tobytes(), tg), 'componentType': ct, 'count': len(X), 'type': ty}; a.update({'normalized': True} if norm else {}); a.update({'min': X.min(0).tolist(), 'max': X.max(0).tolist()} if mm else {}); av.append(a); return len(av) - 1
    spec = dict(POSITION=(5126, 'VEC3', False, True), NORMAL=(5126, 'VEC3', False, False), TEXCOORD_0=(5123, 'VEC2', True, False), COLOR_0=(5123, 'VEC4', True, False), JOINTS_0=(5121, 'VEC4', False, False), WEIGHTS_0=(5121, 'VEC4', True, False)); xy = np.array(BOX[:2]) / 2048; wh = np.array(BOX[2:]) / 2048
    for name, p in PRS.items():
        if name in ('Cloth', 'Soldier'): A, F = K.joined(name); p['attributes'] = {k: fresh(A[k], *spec[k][:2], 34962, *spec[k][2:]) for k in A}; p['indices'] = fresh(F.astype('<u2'), 5123, 'SCALAR', 34963); continue
        at = p['attributes']; U = (acc(at['TEXCOORD_0']) / 65535 - xy) / wh if name == 'w_xbow' else None
        if U is not None: assert U.min() >= 0 and U.max() <= 1
        p['attributes'] = {k: fresh((U * 65535 + .5).astype('<u2'), *spec[k][:2], 34962, *spec[k][2:]) if k == 'TEXCOORD_0' and U is not None else old(i) for k, i in at.items()}; p['indices'] = old(p['indices'])
        if 'targets' in p: p['targets'] = [{k: old(i) for k, i in t_.items()} for t_ in p['targets']]
    for s in J['skins']: s['inverseBindMatrices'] = old(s['inverseBindMatrices'])
    for a in J['animations']:
        for s in a['samplers']: s['input'], s['output'] = old(s['input']), old(s['output'])
    buf.extend(b'\0' * (-len(buf) % 4)); J['accessors'], J['bufferViews'], J['buffers'] = av, bv, [{'byteLength': len(buf)}]; js = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
    f = f'{OUT}/hero_xbow.glb'; open(f, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
    print('plates', K.NP[0], 'triangles', sum(av[p['indices']]['count'] // 3 for p in PRS.values()), 'KB', os.path.getsize(f) // 1024)
if __name__ == '__main__':
    os.makedirs(f'{OUT}/tex', exist_ok=True); K.armour(); shoulders(); K.helmet(); n = len(K.PARTS); K.trimmings()
    x, y, w, h = K.CELL['tape']; X, Y, W_, H_ = K.CELL['strap']
    for i, p in enumerate(K.PARTS[n:], n):      # 28 points = the arm-hole edging: plain dark leather here, bright silk would stick out under the shoulder guards
        if len(p[0]) == 28: K.PARTS[i] = (*p[:2], (p[2] * [K.SW, K.SH] - [x, y]) / [w, h] * [W_, H_] / [K.SW, K.SH] + [X / K.SW, Y / K.SH], p[3], p[4] * .6, *p[5:])
    cloth(); save(); crop()
