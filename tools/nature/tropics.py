"""Taiwan countryside plants and river stones, vertex colours only: python3 tools/nature/tropics.py
betel_palm, banana, giant_taro, rice_patch, acacia, river_rocks, each with _mid and _far; also writes their entries in index.json."""
import json, math, os, random, struct
import numpy as np
from coast import A, OUT, Part, UP, around, unit

C = lambda r, g, b: A(r, g, b)
def leaf2(p, a, b, c, col, g=None):
    """a triangle seen from both sides"""
    p.tri(a, b, c, None, col); p.tri(c, b, a, None, col[::-1])

def stem(p, pts, rad, n, cols):
    R = []
    for i, q in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = unit(np.cross(d, A(.31, 0, 1))); v = np.cross(u, d)
        R.append([q + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * rad[i] for k in range(n)])
    g = p.group()
    for i in range(len(R) - 1):
        for k in range(n): o = (k + 1) % n; p.quad(R[i][o], R[i][k], R[i + 1][k], R[i + 1][o], g, [cols[i], cols[i], cols[i + 1], cols[i + 1]])

def arch(base, a, length, rise, droop, n):
    """points along a leaf rib that rises then bends down"""
    d = around(a)
    return [base + d * length * t + UP * (rise * math.sin(t * math.pi * .6) - droop * t * t) for t in (i / n for i in range(n + 1))]

def blade(p, rib, width, col, shape, fold=.25, torn=0, rnd=None):
    """a broad leaf: two half blades folded along the rib"""
    n = len(rib) - 1; side = unit(np.cross(rib[-1] - rib[0], UP))
    for s in (1, -1):
        E = [q + side * s * width * shape(i / n) + UP * width * shape(i / n) * fold for i, q in enumerate(rib)]
        for i in range(n):
            e0, e1 = E[i], E[i + 1]
            if torn and rnd.random() < torn: e1 = e1 + (rib[i + 1] - e1) * .45
            c = col * (1.0 if s > 0 else .82)
            leaf2(p, rib[i], e0, e1, [col * 1.35, c, c]); leaf2(p, rib[i], e1, rib[i + 1], [col * 1.35, c, col * 1.35])

def frond(p, rib, width, col, leaflets, rnd):
    """a feather leaf: a thin rib with narrow leaflets on both sides"""
    stem(p, rib, [.035 * (1 - .8 * i / (len(rib) - 1)) for i in range(len(rib))], 3, [col * .9] * len(rib))
    n = len(rib) - 1
    for k in range(leaflets):
        t = (k + .6) / leaflets * n; i = min(int(t), n - 1); f = t - i; q = rib[i] * (1 - f) + rib[i + 1] * f
        d = unit(rib[i + 1] - rib[i]); side = unit(np.cross(d, UP)); l = width * (math.sin((k + 1) / (leaflets + 1) * math.pi) * .8 + .3)
        for s in (1, -1):
            tip = q + (side * s * .8 + d * .55) * l + UP * rnd.uniform(-.55, -.2) * l; c = col * rnd.uniform(.82, 1.18)
            leaf2(p, q - d * .09, tip, q + d * .11, [c, c * 1.3, c])

def betel_palm(q):
    rnd, p = random.Random(3), Part(); H = 7.4; n = (8, 6, 4)[q]
    ys = np.linspace(0, H, (13, 7, 3)[q]); pts = [A(.05 * math.sin(y * .5), y, 0) for y in ys]
    stem(p, pts, [.13 - .045 * y / H for y in ys], n, [C(.22, .21, .15) * (1.0 if i % 2 else .66) for i in range(len(ys))])
    top = pts[-1]; shaft = [top, top + A(0, .55, 0), top + A(0, 1.15, 0)]
    stem(p, shaft, [.115, .105, .05], n, [C(.10, .24, .05)] * 3)
    for k in range((9, 8, 6)[q]):
        a = k * 2.4 + .3; up = k % 3; rib = arch(shaft[-1] - A(0, .12, 0), a, 2.1 - .2 * up, .7 + .45 * up, 1.25 - .45 * up, (6, 4, 2)[q])
        frond(p, rib, (.6, .7, .85)[q], C(.035, .13, .025) * (1 + .18 * up), (13, 7, 3)[q], rnd)
    for k in range((26, 9, 3)[q]):
        a = rnd.uniform(0, 6.28); c = top + around(a) * rnd.uniform(.12, .26) + A(0, rnd.uniform(-.32, .02), 0); s = (.055, .09, .15)[q]
        col = C(.55, .22, .02) if k % 3 else C(.18, .30, .04)
        for t in ((A(s, 0, 0), A(0, s * 1.4, 0), A(0, 0, s)), (A(0, 0, s), A(0, s * 1.4, 0), A(-s, 0, 0)), (A(-s, 0, 0), A(0, s * 1.4, 0), A(0, 0, -s)), (A(0, 0, -s), A(0, s * 1.4, 0), A(s, 0, 0))):
            leaf2(p, c + t[0], c + t[1], c + t[2], [col] * 3)
    return p

def banana(q):
    rnd, p = random.Random(8), Part(); n = (7, 5, 3)[q]
    for x, z, h, leaves in ((0, 0, 2.2, 8), (.55, .3, 1.35, 5), (-.35, .45, .7, 3))[:(3, 3, 2)[q]]:
        base = A(x, 0, z); top = base + A(0, h, 0)
        stem(p, [base, base + A(0, h * .5, 0), top], [.13 * h / 2.2 + .03, .10 * h / 2.2 + .02, .05], n, [C(.11, .09, .03), C(.14, .22, .05), C(.12, .27, .05)])
        for k in range(leaves):
            a = k * 2.4 + x * 3; u = k / leaves; rib = arch(top - A(0, .15, 0), a, (1.0 + .5 * rnd.random()) * (h / 2.2 + .35), .5 + 1.0 * u, .9 - .5 * u, (8, 5, 3)[q])
            col = C(.06, .22, .03) * rnd.uniform(.85, 1.3) if k or h < 2 else C(.20, .16, .05)
            blade(p, rib, .34 * (h / 2.2 + .35), col, lambda t: 0 if t < .08 else math.sin((t - .08) / .92 * math.pi) ** .55, .22, .22 if q == 0 else 0, rnd)
    if True:   # one hanging bunch with the purple bud under it
        s = [A(.02, 2.05, 0), A(.36, 2.05, .1), A(.48, 1.55, .13)]
        stem(p, s, [.035, .03, .025], (5, 4, 3)[q], [C(.12, .18, .04)] * 3)
        for k in range((24, 10, 4)[q]):
            a = k * 2.4; c = A(.45, 1.92 - (k % 8) * .045, .12) + around(a) * .09
            stem(p, [c, c + around(a) * .09 + A(0, -.02, 0), c + around(a) * .11 + A(0, .09, 0)], [.026, .027, .006], 3, [C(.30, .33, .03)] * 3)
        stem(p, [s[-1], s[-1] + A(.01, -.16, 0), s[-1] + A(.02, -.34, 0)], [.02, .09, .004], (6, 4, 3)[q], [C(.16, .01, .05)] * 3)
    return p

def giant_taro(q):
    rnd, p = random.Random(5), Part()
    for k in range((11, 9, 6)[q]):
        a = k * 2.4; h = .55 + .85 * (k % 4) / 3 + rnd.uniform(-.1, .1); out = .2 + .28 * rnd.random()
        a0 = around(a) * .08; j = around(a) * out + A(0, h, 0)
        stem(p, [a0, a0 * .4 + j * .6 + A(0, h * .12, 0), j], [.045, .03, .018], (5, 3, 3)[q], [C(.10, .17, .04), C(.13, .26, .05), C(.13, .26, .05)])
        m = (7, 4, 3)[q]; l = .5 + .35 * h; d = around(a)
        rib = [j + d * (l * t) + A(0, .22 * l * math.sin(t * math.pi) - .3 * l * t * t, 0) for t in (i / m for i in range(m + 1))]
        rib = [rib[0] - d * l * .18] + rib
        blade(p, rib, l * .46, C(.035, .19, .045) * rnd.uniform(.85, 1.4), lambda t: [.55, 1][t > 0] if t < .15 else max(0, math.cos((t - .15) / .85 * math.pi / 2)) ** .7, .2)
    return p

def rice_patch(q):
    """2 x 2 m of rows, tiles edge to edge"""
    rnd, p = random.Random(12), Part(); m = (6, 4, 3)[q]; blades = (7, 4, 2)[q]
    for i in range(m):
        for j in range(m):
            c = A(-1 + (i + .5) * 2 / m + rnd.uniform(-.04, .04), 0, -1 + (j + .5) * 2 / m + rnd.uniform(-.04, .04))
            for k in range(blades):
                a = rnd.uniform(0, 6.28); h = rnd.uniform(.42, .62); d = around(a); side = unit(np.cross(d, UP)) * (.014, .03, .075)[q]
                mid = c + d * h * .2 + A(0, h, 0); tip = c + d * h * .48 + A(0, h * .72, 0); col = C(.08, .27, .025) * rnd.uniform(.8, 1.35)
                leaf2(p, c - side, mid, c + side, [col * .55, col, col * .55]); leaf2(p, mid - side * .5, tip, mid + side * .5, [col, col * 1.4, col])
                if q == 0 and k < 2:
                    e = tip + d * .05 + A(0, -.09, 0); ear = C(.55, .40, .06)
                    leaf2(p, mid + A(0, .03, 0), e, tip + side, [ear * .7, ear, ear])
    return p

def lump(p, c, r, rnd, seg, rows, col, jit=.16, dark=.5):
    c, r = np.asarray(c, float), np.asarray(r, float); g = p.group()
    R = [[c + A(math.sin(t) * math.sin(a), math.cos(t), math.sin(t) * math.cos(a)) * r * rnd.uniform(1 - jit, 1 + jit) for a in (2 * math.pi * (k + i * .5) / seg for k in range(seg))] for i, t in ((i, math.pi * i / rows) for i in range(1, rows))]
    top, bot = c + A(0, r[1], 0), c - A(0, r[1] * .8, 0); K = lambda i: col * (dark + (1.25 - dark) * (1 - i / rows))
    for k in range(seg):
        o = (k + 1) % seg
        p.tri(top, R[0][k], R[0][o], g, [K(0), K(1), K(1)], out=A(0, 1, 0)); p.tri(bot, R[-1][o], R[-1][k], g, [K(rows), K(rows - 1), K(rows - 1)], out=A(0, -1, 0))
        for i in range(len(R) - 1):
            mid = (R[i][k] + R[i + 1][o]) / 2 - c
            p.tri(R[i][k], R[i + 1][k], R[i + 1][o], g, [K(i + 1), K(i + 2), K(i + 2)], out=mid); p.tri(R[i][k], R[i + 1][o], R[i][o], g, [K(i + 1), K(i + 2), K(i + 1)], out=mid)

def acacia(q):
    rnd, p = random.Random(21), Part(); n = (7, 5, 3)[q]; wood = [C(.07, .045, .03), C(.11, .07, .045), C(.09, .06, .04)]
    trunk = [A(0, 0, 0), A(.18, 1.7, .05), A(-.05, 3.3, 0)]
    stem(p, trunk, [.24, .17, .13], n, wood)
    crown = [(-1.6, 4.9, .3), (1.5, 5.1, -.4), (.2, 6.1, .2), (-.6, 5.5, -1.4), (.5, 5.0, 1.5), (-1.0, 6.2, .6), (1.1, 6.0, .8), (.6, 6.5, -.7)]
    for x, y, z in crown[:5]:
        e = A(x, y, z); stem(p, [trunk[-1], (trunk[-1] + e) / 2 + A(0, .4, 0), e], [.10, .06, .02], (5, 3, 3)[q], wood)
    for i, (x, y, z) in enumerate(crown):
        col = C(.035, .115, .03) * rnd.uniform(.85, 1.3)
        if q == 2: lump(p, (x, y, z), (1.15, .62, 1.15), rnd, 5, 3, col); continue
        lump(p, (x, y, z), (.82, .45, .82), rnd, (8, 6)[q], (4, 3)[q], col * .75)
        for _ in range((100, 40)[q]):   # thin sickle leaves break up the outline
            a, b = rnd.uniform(0, 6.28), rnd.uniform(-.6, 1.4); d = around(a) * math.cos(b) + UP * math.sin(b)
            c = A(x, y, z) + d * A(1.05, .62, 1.05) * rnd.uniform(.85, 1.15); t = unit(np.cross(d, UP) + A(0, rnd.uniform(-.7, .2), 0)) * (.17, .28)[q]
            w = unit(np.cross(t, d)) * (.04, .075)[q]; k = col * rnd.uniform(.9, 1.7)
            leaf2(p, c - t, c + w, c + t, [k * .8, k, k * 1.2])
    return p

def river_rocks(q):
    rnd, p = random.Random(30), Part()
    spots = [(0, 0, .75), (1.15, .35, .45), (-1.0, .55, .55), (.45, -1.0, .5), (-.7, -.8, .34), (.9, 1.05, .28), (-.15, 1.15, .36), (1.5, -.55, .22), (-1.6, -.15, .24), (.2, .85, .16), (-1.25, 1.2, .18), (1.3, -1.2, .15)]
    for i, (x, z, r) in enumerate(spots[:(12, 9, 5)[q]]):
        col = [C(.23, .23, .22), C(.30, .27, .22), C(.16, .17, .18)][i % 3] * rnd.uniform(.9, 1.15)
        sx, sz = rnd.uniform(.85, 1.3), rnd.uniform(.75, 1.1)
        lump(p, (x, r * .38, z), (r * sx, r * .62, r * sz), rnd, (10, 7, 5)[q], (6, 4, 3)[q], col, .09, .6)
    return p

def save(name, part):
    V, I = part.build(); X = V[:, :3].astype('<f4'); X[:, 1] -= X[:, 1].min() if name.startswith('river') else 0
    arrays = [(np.array(I, '<u4' if len(X) > 65535 else '<u2'), 'SCALAR', 5125 if len(X) > 65535 else 5123, 34963), (X, 'VEC3', 5126, 34962),
              (V[:, 3:6].astype('<f4'), 'VEC3', 5126, 34962), ((np.c_[V[:, 6:9], np.ones(len(V))].clip(0, 1) * 65535).round().astype('<u2'), 'VEC4', 5123, 34962)]
    acc, views, blob = [], [], b''
    for i, (a, kind, comp, target) in enumerate(arrays):
        raw = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': target}); blob += raw + b'\0' * (-len(raw) % 4)
        acc.append({'bufferView': i, 'componentType': comp, 'count': len(a), 'type': kind})
    acc[1].update(min=X.min(0).tolist(), max=X.max(0).tolist()); acc[3]['normalized'] = True
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/nature/tropics.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
         'meshes': [{'primitives': [{'attributes': {'POSITION': 1, 'NORMAL': 2, 'COLOR_0': 3}, 'indices': 0, 'material': 0}]}],
         'materials': [{'name': 'vertex', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}],
         'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/{name}.glb', 'wb').write(d)
    size = [round(float(v), 2) for v in X.max(0) - X.min(0)]; print(name, len(I) // 3, 'tris', len(d), 'bytes', size)
    return len(I) // 3, size

if __name__ == '__main__':
    path = os.path.join(OUT, '../index.json'); text = open(path).read(); index = json.loads(text); items = index['categories']['nature']['items']
    for f, zh in ((betel_palm, '檳榔樹'), (banana, '香蕉'), (giant_taro, '姑婆芋'), (rice_patch, '水稻田塊'), (acacia, '相思樹'), (river_rocks, '河床卵石')):
        name = f.__name__; tris, size = save(name, f(0)); save(name + '_mid', f(1)); save(name + '_far', f(2))
        items[name] = {'zh': zh, 'file': f'nature/{name}.glb', 'tris': tris, 'size': size, 'mid': f'nature/{name}_mid.glb', 'far': f'nature/{name}_far.glb'}
    json.dump(index, open(path, 'w'), ensure_ascii=False, indent=1)
    if text.endswith('\n'): open(path, 'a').write('\n')
