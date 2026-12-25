#!/usr/bin/env python3
"""Old tea house of the old street (near, mid, far) and the flower shops' awnings, taiwan/lowpoly.  python3 tools/siege/oldhouse.py <folder with the first versions> [output folder]
No new pictures. Walls, timber, windows, crates, pots and lanterns are taken over. New: half-round tile rows with end discs, bricks that lie flat, tea goods behind the glass,
hanging cloth with folds, leafy pots, a back door and a back window. Every coloured cube of the first version is now a thing of the same colour in the same node.
What the shop sells is a guess (推測): the first version only had plain cubes. Small many-coloured things sit in the white node MIX, which gets a COLOR_0; so do the leaves, for shade."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul, CT
from clothshop import pieces, ring, DARK, WOOD, OAK, RED, CREAM, BLACK, INDIGO, GOLD, GREEN, TEAL, PLUM, WHITE, SKY

MIX = 'Mesh_82'; FLOOR = ((1, 0, 0), (0, 0, 1))

def save(src, dst, new={}, add={}, uv={}, move={}):
    """new / add: {node: Part} replace or extend a mesh; corner values are (r, g, b), (u, v) or plain. uv: {node: f(point, normal)}. move: {node: f(low, high) -> shift of that connected piece}"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(A, a=None, tgt=None, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if a: acc.append({'type': a[1], 'componentType': a[0], 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
        return len(views) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        n = nd['name']; p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; info = {k: j['accessors'][i] for k, i in at.items()}; old = {k: raw(j, B, i) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); q = new.get(n) or add.get(n)
        if q and q.V:
            C = [v[6:] for v in q.V]; W = {'POSITION': [v[:3] for v in q.V], 'NORMAL': [v[3:6] for v in q.V]}
            if 'TEXCOORD_0' in old: W['TEXCOORD_0'] = C
            if n in new and 'TEXCOORD_0' not in old and any(c != (1, 1, 1) for c in C): W['COLOR_0'] = [(*np.clip(c, 0, 1), 1) for c in C]; info['COLOR_0'] = {'componentType': 5123, 'type': 'VEC4', 'normalized': True}
            W = {k: (np.round(np.array(v) * 65535) if k == 'COLOR_0' else np.array(v)).astype(CT[info[k]['componentType']]) for k, v in W.items()}; I = np.array(q.I).reshape(-1, 3)
            if n in new: old, F = W, I
            else: F = np.vstack([F, I + len(old['POSITION'])]); old = {k: np.vstack([old[k], W[k]]) for k in old}
        X = old['POSITION']
        if n in uv: old['TEXCOORD_0'] = np.array([uv[n](x, m) for x, m in zip(X, old['NORMAL'])], np.float32)
        if n in move:
            r = pieces(X, F); X = X.copy()
            for c in set(r): k = np.unique(F[r == c]); X[k] += np.array(move[n](X[k].min(0), X[k].max(0)), X.dtype)
            old['POSITION'] = X
        for k, A in old.items():
            a = info[k]; at[k] = put(A, (a['componentType'], a['type']), 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = put(F.astype(np.uint16).reshape(-1, 1), (5123, 'SCALAR'), 34963); tris += len(F)
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

# ---------------------------------------------------------------- roof and bricks
def roof(q):
    """q 0: half-round rolls with end discs, 1: three-sided rolls, 2: smooth, the rows come from the picture"""
    m = Part(); Z, Y, XX, mid = (2.8, 1.31, -.175), (4.03, 4.80, 5.69), 3.3, -.175; N = 24; w = 2 * XX / N; L = [0, 1.68, 3.41]; r = .066
    U = lambda x: (x / w / 8 + .5 / 16) / 8.5; V = lambda l: l / 1.5 / 4
    for s in (1, -1):
        z = lambda i: mid + s * (Z[i] - mid)
        for i in ((0, 1) if q < 2 else (0,)):
            k = i + 1 if q < 2 else 2; n = np.array((0, Z[i] - Z[k], s * (Y[k] - Y[i]))); n = n / np.linalg.norm(n)
            m.poly([(-XX, Y[i], z(i)), (XX, Y[i], z(i)), (XX, Y[k], z(k)), (-XX, Y[k], z(k))], [(U(-XX), V(L[i])), (U(XX), V(L[i])), (U(XX), V(L[k])), (U(-XX), V(L[k]))], n)
            m.poly([(-XX, Y[i] - .07, z(i)), (XX, Y[i] - .07, z(i)), (XX, Y[k] - .07, z(k)), (-XX, Y[k] - .07, z(k))], (.0, .0), -n)
            for e in (-1, 1): m.poly([(e * XX, Y[i] - .07, z(i)), (e * XX, Y[i], z(i)), (e * XX, Y[k], z(k)), (e * XX, Y[k] - .07, z(k))], (.0, .0), (e, 0, 0))
            if q == 2: continue
            A = [math.pi * a / (4 if q == 0 else 3) for a in range((5 if q == 0 else 4))]; u = np.array((1., 0, 0))
            for c in range(N):
                x = -XX + w * (c + .5)
                pt = lambda a, l: np.array((x, Y[l], z(l))) + (u * math.cos(a) + n * math.sin(a)) * r; nn = lambda a: u * math.cos(a) + n * math.sin(a)
                for a, b in zip(A, A[1:]): m.poly([pt(a, i), pt(b, i), pt(b, k), pt(a, k)], [(U(w * .1), V(L[i])), (U(w * .1), V(L[i])), (U(w * .1), V(L[k])), (U(w * .1), V(L[k]))], nn((a + b) / 2), [nn(a), nn(b), nn(b), nn(a)])
                if i == 0: m.poly(ring((x, Y[0] - .003, z(0) + s * .004), r * 1.02, 8 if q == 0 else 6, ((1, 0, 0), (0, 1, 0)), math.pi / 8), (U(w * .1), 0), (0, 0, s))
        m.poly([(-XX, Y[0] - .07, z(0)), (XX, Y[0] - .07, z(0)), (XX, Y[0], z(0)), (-XX, Y[0], z(0))], (.0, .0), (0, 0, s))
    return m

def brick(x, n):
    """bricks 24 x 8 cm lying flat; the picture is 8 bricks wide and 16 courses high, and its material stretches it 2.5 x .5"""
    a = x[0] if abs(n[2]) > abs(n[0]) else x[2]; return (a / 1.92 / 2.5, (x[1] + (x[2] if abs(n[1]) > .8 else 0)) / 1.28 / .5)

def ridge(q):
    m = Part()
    for i in range(13 if q == 0 else 0): x = -3 + i * .5; m.box((x - .03, 5.63, -.345), (x + .03, 5.862, -.012), faces='xXYzZ')       # joints between the cap tiles
    return m

# ---------------------------------------------------------------- behind the glass
SHELF = (1.01, 1.47, 1.91); Z0 = 2.495
def tin(m, x, y, r, h, n, z=Z0):
    """round tea tin with a shoulder and a lid"""
    tube(m, [(x, y, z), (x, y + h * .76, z), (x, y + h * .84, z), (x, y + h * .84, z), (x, y + h, z)], [r, r, r * .72, r * .8, r * .8], [(1, 1, 1)] * 5, n); m.poly(ring((x, y + h, z), r * .8, n, FLOOR), (1, 1, 1), (0, 1, 0))
def label(m, x, y, z, w, h, col=None):
    m.poly([(x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z)], CREAM, (0, 0, 1)); m.poly([(x - w * .6, y - h * .7, z + .002), (x + w * .6, y - h * .7, z + .002), (x + w * .6, y + h * .7, z + .002), (x - w * .6, y + h * .7, z + .002)], col or RED, (0, 0, 1))
def packet(m, x, y, w, h, d, col, z=Z0):
    """tea wrapped in paper: folded top, red slip, string"""
    m.box((x - w, y, z - d), (x + w, y + h, z + d), col, 'xXYZ', mul(col, .7)); m.box((x - w * .34, y, z + d), (x + w * .34, y + h + .003, z + d + .003), RED, 'YZ'); m.box((x - w - .002, y + h * .46, z - d), (x + w + .002, y + h * .54, z + d + .005), mul(OAK, .7), 'Z')
def pot(m, x, y, r, col, z=Z0):
    """small clay teapot, spout to the right"""
    tube(m, [(x, y, z), (x, y + r * .7, z), (x, y + r * 1.35, z), (x, y + r * 1.5, z)], [r * .62, r, r * .6, 0], [mul(col, .5), col, mul(col, 1.25), mul(col, 1.3)], 7)
    tube(m, [(x + r * .8, y + r * .5, z), (x + r * 1.65, y + r * 1.25, z)], [r * .26, r * .12], [mul(col, .7), col], 4); m.box((x - r * .1, y + r * 1.4, z - r * .1), (x + r * .1, y + r * 1.75, z + r * .1), mul(col, 1.2), 'xXYZ')
    P = [(x - r * .8, y + r * 1.05, z), (x - r * 1.45, y + r * 1.1, z), (x - r * 1.4, y + r * .55, z), (x - r * .85, y + r * .4, z)]
    for a, b in zip(P, P[1:]): tube(m, [a, b], [r * .11] * 2, [col] * 2, 3)
def cup(m, x, y, r, col, z=Z0): tube(m, [(x, y, z), (x, y + r * 1.3, z)], [r * .55, r], [mul(col, .75), col], 6); m.poly(ring((x, y + r * 1.15, z), r * .93, 6, FLOOR), lin('8a4a1c'), (0, 1, 0))
def plate(m, x, y, r, z=2.44):
    c = (x, y + r, z); m.poly(ring(c, r, 10), WHITE, (0, 0, 1)); m.poly(ring((x, y + r, z + .003), r * .8, 10), INDIGO, (0, 0, 1)); m.poly(ring((x, y + r, z + .005), r * .68, 10), WHITE, (0, 0, 1)); m.poly(ring((x, y + r, z + .007), r * .3, 5), INDIGO, (0, 0, 1))

def goods(q):
    N = 8 if q == 0 else 6 if q == 1 else 5; out, m = {}, Part()
    def T(node, x, y, r=.062, h=.23, pair=False):
        p = out.setdefault(node, Part())
        for d in ((-.07, .07) if pair else (0,)):
            tin(p, x + d, y, r, h, N)
            if q < 2: label(m, x + d, y + h * .38, Z0 + r + .002, r * .5, h * .2, INDIGO if node in ('Mesh_68', 'Mesh_74', 'Mesh_79') else None)
    a, b, c = SHELF
    # a floor for the window, with three big square chests on it
    m.box((-2.44, .645, 2.41), (-.32, .665, 2.58), WOOD, 'YZ')
    for node, x in (('Mesh_12', -2.1), ('Mesh_13', -1.62), ('Mesh_14', -1.1)):
        p = out[node] = Part(); p.box((x - .11, .665, 2.42), (x + .11, .87, 2.565), faces='xXYZ'); p.box((x - .118, .87, 2.415), (x + .118, .915, 2.572), faces='xXyYZ'); label(m, x, .77, 2.568, .062, .07)
    for i in range(3 if q < 2 else 1): packet(m, -.7, .665 + i * .085, .1, .08, .055, mul(CREAM, (.85, 1, .92)[i]))
    if q < 2:
        pot(m, -.46, .665, .062, lin('8a3f28'))
        for i in range(2): cup(m, -2.33 + i * .07, .665, .028, SKY, 2.5 + .03 * i)
    # eye level: tins in pairs, a teapot with cups, wrapped tea
    T('Mesh_67', -2.29, a, pair=True); T('Mesh_68', -2.06, a); T('Mesh_69', -1.7, a, h=.2, pair=True); T('Mesh_70', -1.22, a, pair=True); T('Mesh_71', -.7, a, h=.21)
    if q < 2:
        plate(m, -1.49, a, .075); pot(m, -1.0, a, .062, lin('5a3428')); cup(m, -.905 + .02, a, .024, WHITE, 2.53)
        for i in range(3): cup(m, -.58 + i * .062, a, .026, (WHITE, SKY, WHITE)[i], 2.52)
        for i in range(2): packet(m, -.42, a + .075 * i, .07, .07, .05, mul(CREAM, 1 - .1 * i), 2.48)
    # third shelf: half hidden by the cloth
    T('Mesh_73', -2.26, b, h=.26, pair=True); T('Mesh_74', -2.02, b, h=.2); T('Mesh_75', -1.68, b, h=.2, pair=True); T('Mesh_76', -1.24, b, h=.2, pair=True); T('Mesh_77', -.92, b, .055, .15)
    if q < 2:
        for x in (-1.49, -.68, -.44): packet(m, x, b, .075, .13, .05, mul(CREAM, .95))
    # top shelf: only seen from below
    T('Mesh_79', -2.27, c); T('Mesh_80', -1.88, c, h=.25); T('Mesh_81', -1.63, c); T('Mesh_83', -.67, c, h=.2)
    out[MIX] = m; return out

def cloth(q):
    """two hanging cloths with soft folds and a plum-blossom crest"""
    out, n = {}, (12, 8, 4)[q]; H = (2.4, 2.02, 1.6)
    def wave(x, y): t = (2.4 - y) / .8; return 2.703 + .026 * t * math.sin(x * 17 + .6) + .012 * t * math.sin(x * 7), 17 * .026 * t * math.cos(x * 17 + .6)
    for node, crest, x0, x1 in (('Mesh_84', 'Mesh_87', -2.45, -1.4), ('Mesh_85', 'Mesh_88', -1.35, -.3)):
        m = out[node] = Part(); X = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
        for a, b in zip(X, X[1:]):
            for u, l in zip(H, H[1:]):
                P = [(a, l), (b, l), (b, u), (a, u)]; m.poly([(x, y - (.012 * math.sin(x * 9) if y == H[-1] else 0), wave(x, y)[0]) for x, y in P], out=(0, 0, 1), nrm=[(-wave(x, y)[1], .05, 1) for x, y in P])
        k = out[crest] = Part(); cx, cy = (x0 + x1) / 2, 1.98; z = lambda x, y: 2.703 + .044
        for i in range(5):
            t = math.pi / 2 + i * 2 * math.pi / 5; ex, ey = cx + .088 * math.cos(t), cy + .088 * math.sin(t); k.poly([(x, y, z(cx, cy)) for x, y, _ in ring((ex, ey, 0), .056, 8 if q == 0 else 6, t=t)], out=(0, 0, 1))
        k.poly([(x, y, z(cx, cy)) for x, y, _ in ring((cx, cy, 0), .026, 6)], out=(0, 0, 1))
    return out

# ---------------------------------------------------------------- pots
def garden(q):
    out = {}
    for s, (p, x, z, y, R, seed, H) in enumerate((('pa', -.705, 2.79, .29, .20, 1, .34), ('pb', -.425, 2.90, .26, .175, 2, .30), ('pc', .85, 2.82, .27, .185, 3, .33), ('pd', 2.28, 2.87, .345, .235, 4, .38))):
        g = np.random.default_rng(seed); leaf, stem, eye = Part(), Part(), Part(); bloom = {'pink': Part(), 'white': Part()}; c = np.array((x, y, z))
        tube(leaf, [(x, y - .02, z), (x, y + H * .3, z), (x, y + H * .62, z)], [R * .6, R * .72, 0], [(.12,) * 3, (.3,) * 3, (.45,) * 3], 6)
        n = (34, 22, 12)[q]
        for i in range(n):                                    # pointed leaves in a dome, darker inside and low down
            t = (i + .5) / n; el = 1.35 - 1.65 * t; a = i * 2.39996 + g.uniform(-.2, .2); d = np.array((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el))); side = np.cross((0, 1, 0), d); side /= np.linalg.norm(side); w = R * (.25, .3, .42)[q]; l = g.uniform(.85, 1.12)
            o = c + (0, H * .32, 0); A = o + d * (R * .4, H * .25, R * .4); T = o + d * (R * 1.12 * l, H * .6 * l, R * 1.12 * l) - (0, .03 * t, 0); M = (A + T) / 2 + (0, .03, 0); k = g.uniform(.72, 1); f = d + (0, .55, 0)
            for e in (-1, 1): leaf.poly([A, M + side * w * e, T], [(.3 * k,) * 3, (.75 * k,) * 3, (k,) * 3], f, [f - side * e * .1, f + side * e * .5, f])
        F = (7, 6, 4)[q]
        for i in range(F):                                    # open flowers on short stems above the leaves
            a = i * 2.4 + seed; r = R * (.18 + .62 * (i / F) ** .6); b = c + (0, H * .45, 0); h = c + np.array((math.cos(a) * r, H * (1.0 - .32 * (r / R) ** 2) + .02, math.sin(a) * r)); d = np.array((math.cos(a) * r / R, 1.1, math.sin(a) * r / R + .5)); d /= np.linalg.norm(d)
            tube(stem, [b + (h - b) * (.3, 0, .3), h], [.006] * 2, [(1, 1, 1)] * 2, 3); u = np.cross(d, (0, 0, 1)); u /= np.linalg.norm(u); v = np.cross(d, u); m = bloom['pink' if i % 5 in (0, 2, 3) else 'white']; S = .058
            for j in range(5):
                t = j * 2 * math.pi / 5 + i; e = u * math.cos(t) + v * math.sin(t); s2 = v * math.cos(t) - u * math.sin(t); P = [h, h + e * S * .7 - s2 * S * .38 + d * .010, h + e * S + d * .012, h + e * S * .7 + s2 * S * .38 + d * .010]; m.poly(P, out=d)
                if q == 0: m.poly(P, out=-d)
            eye.poly(ring(h + d * .013, S * .28, 5, (u, v)), out=d)
        out.update({f'{p}_leaf': leaf, f'{p}_stem': stem, f'{p}_center': eye, **{f'{p}_{k}': v for k, v in bloom.items()}})
    return out

def backside(q):
    """the blank back wall gets a beam, a plank door and a barred window"""
    t, w, d = Part(), Part(), Part(); Z = -2.67; F = 'xXyYz'
    t.box((-2.9, 3.06, Z - .05), (2.9, 3.19, Z), faces=F)
    for a, b in ((-1.75, -1.64), (-.66, -.55)): t.box((a, 0, Z - .11), (b, 2.2, Z), faces=F)
    t.box((-1.81, 2.12, Z - .12), (-.49, 2.24, Z), faces=F)
    n = 5 if q < 2 else 1
    for i in range(n): a = -1.64 + .98 * i / n; w.box((a + .006, .03, Z - .078 - .008 * (i % 2)), (a + .98 / n - .006, 2.12, Z), faces='xXz')
    for y in (.45, 1.6): t.box((-1.62, y, Z - .1), (-.68, y + .1, Z - .07), faces=F)
    d.box((.95, 1.35, Z - .02), (2.05, 2.45, Z), faces='z')
    for a, b in (((.88, 2.42), (2.12, 2.52)), ((.88, 1.35), (.97, 2.42)), ((2.03, 1.35), (2.12, 2.42))): t.box((*a, Z - .08), (*b, Z), faces=F)
    w.box((.82, 1.26, Z - .15), (2.18, 1.35, Z), faces=F)
    for i in range(5 if q < 2 else 3): x = 1.5 + (i - (2 if q < 2 else 1)) * (.19 if q < 2 else .3); w.box((x - .018, 1.35, Z - .06), (x + .018, 2.42, Z - .025), faces='xXz')
    w.box((.97, 1.87, Z - .065), (2.03, 1.91, Z - .03), faces='yYz')
    return {'timber': t, 'wood': w, 'dark': d}

def house(src, dst, q):
    add = backside(q)
    if q == 0: add['ridge'] = ridge(q)
    save(src, dst, {'tile': roof(q), **goods(q), **cloth(q), **garden(q)}, add, {'found': brick})

def main():
    old = sys.argv[1]; new = sys.argv[2] if len(sys.argv) > 2 else DIR; f = lambda d, n: os.path.join(d, n + '.glb')
    for q, s in enumerate(('', '_mid', '_far')): house(f(old, 'house_brick_old' + s), f(new, 'house_brick_old' + s), q)
    # awnings used to cover the lower or upper edge of the sign; the hanging basket goes down with the one it hangs from
    ivy = lambda x, dy: lambda a, b: (0, dy if a[0] > x - .3 and b[0] < x + .3 and a[1] > 1.75 and b[1] < 2.46 and a[2] > 1.85 else 0, 0)
    save(f(old, 'shop_flower'), f(new, 'shop_flower'), move={'body_3': lambda a, b: (0, -.21 if b[1] < 3 else 0, 0), 'body_1': ivy(-1.2, -.22)})
    save(f(old, 'shop_flower_2f'), f(new, 'shop_flower_2f'), move={'body_3': lambda a, b: (0, .32 if b[1] < 4 else 0, 0), 'body_6': lambda a, b: (0, -.1, 0), 'body_1': ivy(.54, -.12)})

if __name__ == '__main__': main()
