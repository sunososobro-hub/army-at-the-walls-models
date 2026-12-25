"""Banyan, broadleaf and cedar for the Taiwan low-poly shelf: python3 tools/nature/trees.py <folder with the old files> [name]
Nodes, materials and vertex fields are read from the old file and kept; only the shapes are new. Leaves are flat-shaded lumps, and every triangle hidden inside another lump is dropped."""
import json, math, os, random, struct, sys
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/nature')
G = (1 + 5 ** .5) / 2
ICO = np.array([(-1, G, 0), (1, G, 0), (-1, -G, 0), (1, -G, 0), (0, -1, G), (0, 1, G), (0, -1, -G), (0, 1, -G), (G, 0, -1), (G, 0, 1), (-G, 0, -1), (-G, 0, 1)]) / math.sqrt(1 + G * G)
ICF = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
unit = lambda v: v / (np.linalg.norm(v) or 1)

class Part:
    """triangles of one material: corners, corner normals, corner colours"""
    def __init__(self): self.t = []
    def tri(self, P, N=None, C=None):
        P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) > 1e-9: self.t.append((P, np.array(N, float) if N is not None else np.array([unit(n)] * 3), np.array(C if C is not None else [(1, 1, 1)] * 3, float)))
    def tube(self, pts, rad, n, col=None, lobes=None, spin=0, end=False):
        """smooth-shaded limb through pts; lobes(i, angle) scales the radius; end closes the last ring with a point"""
        pts = np.array(pts, float); R = []; ref = np.array([0, 0, 1.])
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = unit(np.cross(ref if abs(d @ ref) < .95 else np.array([1., 0, 0]), d)); w = np.cross(d, u); ang = [2 * math.pi * k / n + spin * i for k in range(n)]
            R.append([p + rad[i] * (lobes(i, a) if lobes else 1) * (math.cos(a) * u + math.sin(a) * w) for a in ang])
        c = lambda i: col[i] if col is not None else (1, 1, 1); F = []
        for i in range(len(pts) - 1):
            for k in range(n): q = (k + 1) % n; F += [((i, k), (i, q), (i + 1, q)), ((i, k), (i + 1, q), (i + 1, k))]
        N = {}
        for f in F:
            P = [R[a][b] for a, b in f]; m = np.cross(P[1] - P[0], P[2] - P[0])
            for v in f: N[v] = N.get(v, 0) + m
        for f in F: self.tri([R[a][b] for a, b in f], [unit(N[v]) for v in f], [c(a) for a, _ in f])
        if end:
            tip = pts[-1] + unit(pts[-1] - pts[-2]) * rad[-1]
            for k in range(n): self.tri([R[-1][k], R[-1][(k + 1) % n], tip], None, [c(-1)] * 3)

def lump(rnd, c, r, jit=.13, low=.62):
    """one clump of leaves: a crooked 20-sided ball, flatter below; returns its 20 triangles"""
    a, b = rnd.uniform(0, 6.28), rnd.uniform(-.5, .5); ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b); M = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]])
    V = [M @ v * rnd.uniform(1 - jit, 1 + jit) for v in ICO]; V = [np.array(c) + np.array(r) * (v if v[1] > 0 else v * (1, low, 1)) for v in V]
    return np.array([[V[i] for i in f] for f in ICF])

def leaves(rnd, tris, balls, count, size, lift=.30, droop=1.0):
    """leaf points lying over the clumps like shingles, one triangle each: spread evenly (the farthest of a few tries), tip down the slope and off the surface, so the outline gets teeth.
    Returns (clump, corners, soft normals)"""
    area = np.cumsum([np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) for _, t in tris]); at, out = [], []
    while len(out) < count:
        best = None
        for _ in range(14):
            i, t = tris[int(np.searchsorted(area, rnd.random() * area[-1]))]; a, b = sorted((rnd.random(), rnd.random())); p = t[0] * a + t[1] * (b - a) + t[2] * (1 - b); d = min((np.linalg.norm(p - q) for q in at), default=9e9) * (1 if p[1] > balls[i][0][1] - .45 * balls[i][1][1] else .45)      # few on the undersides
            if best is None or d > best[0]: best = d, i, t, p
        _, i, t, p = best; at.append(p); c, r = map(np.array, balls[i]); n = unit(unit(np.cross(t[1] - t[0], t[2] - t[0])) + unit((p - c) / r)); fall = np.array((rnd.gauss(0, .45), -droop, rnd.gauss(0, .45))) + n * (1, 0, 1) * .4
        d = unit(fall - n * (fall @ n)); w = np.cross(n, d); z = size * rnd.uniform(.8, 1.25); q = p - d * z * .5 - n * z * .03; P = np.array([q - w * z * .52, q + w * z * .52, p + d * z * .62 + n * z * lift * (1 - .6 * max(0, n[1]))]); m = np.cross(P[1] - P[0], P[2] - P[0])
        if m @ n < 0: P = P[[1, 0, 2]]; m = -m
        g = unit(unit(m) + n * .8); out.append((i, P, np.array([unit(g + (0, -.35, 0))] * 2 + [unit(g + (0, .35, 0))])))
    return out

def soft(t, ball):
    """round normals of a clump: calm ground for the leaf points, and neighbours share their corners"""
    c, r = map(np.array, ball); return [unit((p - c) / r) for p in t]

def leafed(rnd, L, count, size, lo, hi):
    """clumps and their leaf points, stretched together to the old outer box: [(clump, corners, normals)] twice"""
    T = list(visible([lump(rnd, c, r) for c, r in L])); V = leaves(rnd, T, L, count, size); F = fit([(i, t) for i, t in T] + [(i, t) for i, t, _ in V], lo, hi); n = len(T)
    return [(i, q, soft(t, L[i])) for (i, q), (_, t) in zip(F, T)], [(i, q, N) for (i, q), (_, _, N) in zip(F[n:], V)]

def part_box(c, s):
    """a small eight-sided knot"""
    p = Part(); X, Y, Z = np.eye(3) * s; c = np.array(c)
    for i in (1, -1):
        for j in (1, -1):
            for k in (1, -1): T = (c + X * i, c + Y * j, c + Z * k); p.tri(T if i * j * k > 0 else T[::-1])
    return p.t

def inside(p, T, d=np.array([.3713, .5571, .7429])):
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); a = np.where(abs(a) < 1e-12, 1e-12, a); s = p - T[:, 0]; u = (s * h).sum(1) / a; q = np.cross(s, e1); v = (q @ d) / a; t = (e2 * q).sum(1) / a
    return ((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).sum() % 2 == 1

def visible(lumps):
    """(lump index, triangle) for every triangle not buried in the other lumps"""
    S = [(i / 5, j / 5, 1 - (i + j) / 5) for i in range(6) for j in range(6 - i)]
    for i, L in enumerate(lumps):
        for T in L:
            if not all(any(inside(np.dot(s, T), o) for k, o in enumerate(lumps) if k != i) for s in S): yield i, T

def fit(tris, lo, hi):
    """stretch the leaves to the old outer box"""
    P = np.concatenate([t for _, t in tris]); a, b = P.min(0), P.max(0); lo, hi = [np.where(np.isnan(np.array(w, float)), v, np.array(w, float)) for w, v in ((lo, a), (hi, b))]
    return [(i, lo + (t - a) / (b - a) * (hi - lo)) for i, t in tris]

def save(name, src, parts):
    b = open(f'{src}/{name}.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); acc, views, blob, tris = [], [], b'', 0
    def add(a, kind, comp, target, **k):
        nonlocal blob
        raw = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': target}); blob += raw + b'\0' * (-len(raw) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': a.size if kind == 'SCALAR' else len(a), 'type': kind, **k}); return len(acc) - 1
    for m, part in zip(j['meshes'], parts):
        pr = m['primitives'][0]; seen, V, I = {}, [], []; col = 'COLOR_0' in pr['attributes']
        for P, N, C in part.t:
            for v in zip(P, N, C):
                k = tuple(np.round(np.concatenate(v), 4))
                if k not in seen: seen[k] = len(V); V.append(np.concatenate(v))
                I.append(seen[k])
        V = np.array(V); P = V[:, :3].astype('<f4'); tris += len(I) // 3
        pr['indices'] = add(np.array(I, '<u2'), 'SCALAR', 5123, 34963)
        at = {'POSITION': add(P, 'VEC3', 5126, 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': add(V[:, 3:6].astype('<f4'), 'VEC3', 5126, 34962)}
        if col: at['COLOR_0'] = add((np.c_[V[:, 6:9], np.ones(len(V))].clip(0, 1) * 65535).round().astype('<u2'), 'VEC4', 5123, 34962, normalized=True)
        pr['attributes'] = at
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/nature/trees.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/{name}.glb', 'wb').write(d); print(f'{name}: {tris} triangles, {len(d)} bytes (was {len(b)})')

def broadleaf(src):
    rnd = random.Random(7); p = Part(); wood = np.array((.102, .051, .030)); W = lambda *k: [wood * q for q in k]
    p.tube([(0, 0, 0), (.004, .07, 0), (-.012, .3, .008), (.008, .53, 0)], [.088, .060, .049, .043], 5, W(.72, .95, 1.1, .7), lambda i, a: 1 + ((.12 * math.cos(2 * a)) if i == 0 else 0))
    for a, b in (((-.005, .36, 0), (-.17, .58, .07)), ((0, .40, 0), (.15, .60, -.11))): p.tube([a, b], [.034, .019], 3, W(1, .7))
    L = [((0, .73, 0), (.2, .18, .22))]
    for k in range(6): a = k * math.pi / 3 + .35; r = .15 + .02 * (k % 2); L.append(((math.sin(a) * r, .645 + .05 * (k % 2), math.cos(a) * r * 1.25), [(.15, .15, .15), (.125, .13, .125)][k % 2]))
    for k in range(3): a = k * 2.094 + 1.2; L.append(((math.sin(a) * .115, .84, math.cos(a) * .14), (.155, .13, .16)))
    L.append(((-.02, .91, .02), (.13, .1, .13)))
    T, V = leafed(rnd, L, 120, .094, (-.329, .47, -.396), (.329, 1.021, .396)); tone = [rnd.uniform(.86, 1.14) for _ in L]
    dark, mid, light = np.array((.016, .066, .018)), np.array((.040, .135, .028)), np.array((.085, .225, .040)); shade = lambda h: dark + (mid - dark) * min(1, max(0, h) * 2) + (light - mid) * min(1.2, max(0, h * 2 - 1))
    for i, t, N in T: p.tri(t, N, [shade(.5 * (v[1] - .49) / .53 + .25 * (n[1] + 1) - .16) * tone[i] for v, n in zip(t, N)])
    for i, t, N in V:           # leaf points: dark at the root, light at the tip
        h = .5 * (t[:, 1].mean() - .49) / .53 + .25 * (N[0][1] + 1); f = tone[i] * rnd.uniform(.9, 1.12); p.tri(t, N, [shade(h + e) * f for e in (-.12, -.12, .20)])
    save('broadleaf', src, [p])

def cedar(src):
    rnd = random.Random(4); p = Part(); wood = np.array((.105, .047, .023))
    p.tube([(0, 0, 0), (.02, .8, 0), (0, 7.4, 0)], [.42, .29, .2], 5, [wood * .7, wood, wood * .55]); trunk, p.t = p.t, []
    n, tiers = 6, 7; lo, hi = np.array((.007, .028, .014)), np.array((.030, .100, .036))
    for k in range(tiers):
        f = k / (tiers - 1); R = 2.42 * (1 - f) ** .7 + .52; y = 6.55 + 6.6 * f ** .95; h = 2.75 - .75 * f; off = np.array((rnd.uniform(-.1, .1), 0, rnd.uniform(-.1, .1))) * (1 - f); top = np.array((0, 15.12 if k == tiers - 1 else y + h, 0)) + off
        rim = []
        for q in range(2 * n):
            a = math.pi * q / n + k * .9 + rnd.uniform(-.1, .1); long = q % 2 == 0; r = R * (rnd.uniform(.86, 1.04) if long else rnd.uniform(.56, .66)); rim.append(np.array((math.sin(a) * r, y - (rnd.uniform(.3, .62) if long else -.12) * (.45 + .55 * R / 2.9), math.cos(a) * r)) + off)
        t = rnd.uniform(.88, 1.12)
        for q in range(0, 2 * n, 2):                       # one bough: two triangles bent along the middle, light at the tip
            a, b, c = rim[q - 1], rim[q], rim[(q + 1) % (2 * n)]; s = t * rnd.uniform(.85, 1.15)
            for P, C in (((top, a, b), (lo, (lo + hi) / 2.4, hi)), ((top, b, c), (lo, hi, (lo + hi) / 2.4))): p.tri(P, None, [x * s for x in C])
        eye = np.array((0, y + .55, 0)) + off
        for q in range(2 * n): p.tri((eye, rim[(q + 1) % (2 * n)], rim[q]), [(0, -1, 0)] * 3, [lo * .45, lo, lo])
    T = fit([(0, t[0]) for t in p.t], (-2.165, math.nan, -2.5), (2.165, math.nan, 2.5)); q = Part()
    for (_, P), (_, N, C) in zip(T, p.t): q.tri(P, N if N[0][1] == -1 else None, C)
    q.t += trunk; save('cedar', src, [q])

def banyan(src):
    rnd = random.Random(11); wood, hang, red, leaf = Part(), Part(), Part(), [Part(), Part(), Part()]
    # the trunk: one fluted core with roots crawling out, and stems that came down as air roots and grew into it
    wood.tube([(0, 0, 0), (0, .55, 0), (.05, 1.9, 0), (-.05, 4.6, .05), (.1, 9.6, 0)], [1.32, 1.12, .98, .86, .5], 10, None, lambda i, a: 1 + [.24, .15, .11, .12, .1][i] * math.cos(5 * a + .3), .16)
    for a, r in ((.5, .30), (2.3, .34), (4.1, .28)): s, c = math.sin(a), math.cos(a); wood.tube([(s * 1.6, 0, c * 1.6), (s * 1.1, 1.4, c * 1.1), (s * 1.0, 4.4, c * 1.0), (s * 2.1, 8.4, c * 2.1)], [r * 1.25, r * .8, r * .8, r], 5)
    for a in (1.35, 3.2, 5.2): s, c = math.sin(a), math.cos(a); wood.tube([(s * .85, .75, c * .85), (s * 1.55, .2, c * 1.55), (s * 2.05, -.0, c * 2.05)], [.34, .2, .05], 4)
    for a, l, y in ((.1, 3.3, 9.3), (1.5, 3.5, 9.0), (2.9, 3.3, 9.4), (4.7, 3.5, 9.1)): s, c = math.sin(a), math.cos(a); wood.tube([(s * .35, 6.3, c * .35), (s * 1.7, 8.1, c * 1.7), (s * l, y, c * l)], [.62, .42, .2], 5)
    L = [((0, 11, 0), (3.6, 2.6, 3.6))]
    for k in range(8): a = k * math.pi / 4 + .2; z = k % 2; r = 3.75 - .2 * z; L.append(((math.sin(a) * r, 9.6 + 1.0 * z, math.cos(a) * r), (2.05, 1.5 + .35 * z, 2.05)))
    for k in range(5): a = k * 1.2566 + .6; L.append(((math.sin(a) * 2.6, 12.15 + .25 * (k % 2), math.cos(a) * 2.6), (2.1, 1.45, 2.1)))
    L += [((.5, 12.95, -.3), (2.3, 1.25, 2.2))]
    T, V = leafed(rnd, L, 380, .98, (-5.27, 7.1, -5.31), (5.27, 14.93, 5.31))
    for i, t, N in T: h = np.mean(N, 0)[1] + (t[:, 1].mean() - 11) * .1; leaf[0 if h > .25 else 1].tri(t, N)      # three greens: light on top, dark below
    for i, t, N in V: h = N[2][1] + (t[:, 1].mean() - 11) * .1 + rnd.uniform(-.3, .3); leaf[2 if h > .42 else 0 if h > -.15 else 1].tri(t, N)
    for k in range(7):                                     # beards of air roots under the boughs, all ending above head height
        a = k * .8976 + .45; r = rnd.uniform(2.3, 3.5)
        for q in range(3): x, z = math.sin(a) * r + rnd.uniform(-.4, .4), math.cos(a) * r + rnd.uniform(-.4, .4); y = rnd.uniform(3.6, 5.6); hang.tube([(x, 9.1, z), (x + rnd.uniform(-.12, .12), y, z + rnd.uniform(-.12, .12))], [.075, .022], 3)
    # the red cloth of a sacred tree: a flat band that follows the trunk, with two tails
    way = [2 * math.pi * k / 90 for k in range(90)]; pull = [max(1.17, *(1.1 * math.cos(d - q) + r for q, r in ((.5, .36), (2.3, .45), (4.1, .34)))) for d in way]      # cloth pulled tight around the core and the three stems
    tight = lambda a: min(h / math.cos(a - d) for h, d in zip(pull, way) if math.cos(a - d) > .3)
    ring = lambda y, o: [np.array((math.sin(a) * (tight(a) + o), y + .07 * math.cos(a), math.cos(a) * (tight(a) + o))) for a in [2 * math.pi * k / 12 for k in range(12)]]
    A, B, D = ring(1.2, .1), ring(1.55, .06), ring(1.57, -.3)
    for k in range(12):
        q = (k + 1) % 12
        for a, b in ((A, B), (B, D)): red.tri((a[k], a[q], b[q])); red.tri((a[k], b[q], b[k]))
    K = np.array((.2, 1.44, tight(.14) + .1)); red.t += [t for t in part_box(K, (.17, .15, .1))]
    for x, l in ((-.17, .72), (.15, .58)): P = [K + v for v in ((x * .2 - .07, 0, .07), (x - .12, -l, .16), (x + .12, -l - .08, .16), (x * .2 + .07, 0, .07))]; red.tri(P[:3]); red.tri((P[0], P[2], P[3])); red.tri((P[2], P[1], P[0])); red.tri((P[3], P[2], P[0]))
    return save('banyan', src, [wood, *leaf, hang, red])

if __name__ == '__main__':
    for f in (banyan, broadleaf, cedar):
        if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]: f(sys.argv[1])
