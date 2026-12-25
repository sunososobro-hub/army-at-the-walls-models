"""Round tree and cherry tree of the Taiwan low-poly shelf: python3 tools/nature/crowns.py <folder with the old files> [name]
Nodes, materials and vertex fields are read from the old file and kept; only the shapes are new. _mid and _far use the same clumps as the near file, so the crown does not jump."""
import json, math, os, random, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coast import A, OUT, Part, UP, around, unit

def frame(d):
    d = unit(d); u = unit(np.cross(d, A(0, 0, 1) if abs(d[2]) < .9 else A(1, 0, 0))); return u, d, np.cross(u, d)

def limb(part, pts, rad, n, wob=None):
    """smooth bent limb through pts"""
    pts = [A(*p) for p in pts]; R = []; ref = A(.3, 0, 1)
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = unit(np.cross(d, ref)); v = np.cross(u, d)
        R.append([p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * rad[i] * (wob(i, k) if wob else 1) for k in range(n)])
    g = part.group()
    for i in range(len(R) - 1):
        for k in range(n): o = (k + 1) % n; part.quad(R[i][o], R[i][k], R[i + 1][k], R[i + 1][o], g)

def leafy(part, c, r, axis, n, rows, rnd, tip=.14, inside=None, low=None):
    """a clump of leaves: a dome of overlapping zigzag skirts around `axis`, points hanging away from its top.
    rows: [(angle where a skirt starts, angle where its points end)] in degrees from the axis; the last one goes into the darker part `low`"""
    u, d, w = frame(A(*axis)); c, r = A(*c), A(*r)
    def at(th, a, k): return c + (u * math.cos(a) * math.sin(th) + w * math.sin(a) * math.sin(th) + d * math.cos(th)) * r * k
    spin = rnd.uniform(0, 6.28)
    for i, (t0, t1) in enumerate(rows):
        m = n if i else max(4, n - 2); t0, t1 = math.radians(t0), math.radians(t1); into = low if low and i == len(rows) - 1 else part; g = into.group(); s = spin + i * math.pi / m; T, N, B = [], [], []
        for k in range(m):
            a = s + 2 * math.pi * k / m + rnd.uniform(-.12, .12); b = s + 2 * math.pi * (k + .5) / m
            T.append(at(t1 * rnd.uniform(.93, 1.05), a, 1 + tip * rnd.uniform(.5, 1.2))); N.append(at(t0 + (t1 - t0) * rnd.uniform(.66, .76), b, 1.0)); B.append(at(t0, a, 1.0 - .03 * i))
        top = at(0, 0, 1.03)
        for k in range(m):
            o = (k + 1) % m; F = [(B[k], T[k], N[k]), (B[k], N[k], B[o]), (B[o], N[k], T[o])] if t0 > .01 else [(top, T[k], N[k]), (top, N[k], T[o])]
            for f in F:
                if inside and all(inside(p, c) for p in f): continue
                into.tri(*f, g, out=np.mean(f, 0) - c)

def ball(part, c, r, n, m, rnd, jit=.06, inside=None):
    """plain closed lump"""
    c, r = A(*c), A(*r); R = [[c + A(math.sin(t) * math.sin(a), math.cos(t), math.sin(t) * math.cos(a)) * r * rnd.uniform(1 - jit, 1 + jit) for a in [2 * math.pi * (k + i % 2 / 2) / n for k in range(n)]] for i, t in enumerate(math.pi * q / m for q in range(1, m))]; g = part.group()
    for i in range(len(R) - 1):
        for k in range(n):
            o = (k + 1) % n; X, Y = R[i], R[i + 1]
            for f in ((X[k], Y[k], X[o]), (X[o], Y[k], Y[o])) if i % 2 == 0 else ((X[k], Y[k], Y[o]), (X[k], Y[o], X[o])):
                if not (inside and all(inside(p, c) for p in f)): part.tri(*f, g, out=np.mean(f, 0) - c)
    for e, y in ((0, 1), (-1, -1)):
        for k in range(n): part.tri(R[e][k], R[e][(k + 1) % n], c + UP * r * y, g, out=UP * y)

def hides(L, shrink=.86):
    """is p buried in a clump other than the one centred on c?"""
    return lambda p, c: any(np.linalg.norm(A(*C) - c) > 1e-6 and np.linalg.norm((p - A(*C)) / A(*R)) < shrink for C, R in L)

def tree_round(q):
    P = {k: Part() for k in ('canopy', 'top', 'trunk')}; mid = A(0, 2.45, 0)
    limb(P['trunk'], [(0, 0, 0), (0, .10, 0), (.02, .38, 0), (.05, .9, .02), (.0, 1.7, 0)][::(1, 2, 4)[q]], [.42, .30, .21, .175, .15][::(1, 2, 4)[q]], (10, 5, 4)[q], lambda i, k: 1 + (.22 if i < 2 else .05) * math.cos(k * 2 * math.pi / (2 if q else 5) * (1 if q else 1)) if q == 0 else 1)
    B = [((.03, .85, 0), (.30, 1.18, .28), (.72, 1.55, .46)), ((.03, .95, 0), (-.34, 1.30, .16), (-.72, 1.62, .27)), ((.03, .9, 0), (.05, 1.3, -.38), (.12, 1.6, -.76))]
    for b in B[:3 if q < 2 else 0]: limb(P['trunk'], b, (.105, .08, .05), (6, 4)[q])
    L = [((math.sin(a) * .98, y, math.cos(a) * 1.16), (.80, .72, .84)) for a, y in ((.35, 1.80), (1.6, 2.1), (2.75, 1.85), (3.95, 2.15), (5.2, 1.95))]
    L += [((math.sin(a) * .82, y, math.cos(a) * .92), (.84, .76, .90)) for a, y in ((.75, 2.85), (2.3, 3.0), (3.75, 2.8), (5.35, 2.95))]
    L += [((.08, 3.42, -.05), (1.0, .80, 1.05))]
    core = [((0, 2.45, 0), (1.12, 1.0, 1.28))]; bury = hides(L + core, (.86, .99, .9)[q])
    ball(P['top'], *core[0], (10, 6, 5)[q], (6, 4, 3)[q], random.Random(2), .06, hides(L))
    rows = [[(0, 42), (25, 71), (50, 99), (80, 136)], [(0, 50), (31, 86), (65, 126)], []][q]; n = (9, 7, 5)[q]
    for i, (c, r) in enumerate(L):
        rnd = random.Random(40 + i)
        if q == 2: ball(P['canopy'], c, r, 5, 3, rnd, .1, bury)
        else: leafy(P['canopy'], c, r, (A(*c) - mid) * (1, .6, 1) + UP * .85, n, rows, rnd, .14, bury, P['top'])
    return P

def flower(part, p, d, r, rnd):
    """one open blossom: five petals around a sunken middle"""
    u, d, w = frame(d); s = rnd.uniform(0, 6.28); g = part.group(); R = [p + (u * math.cos(s + k * math.pi / 5) + w * math.sin(s + k * math.pi / 5)) * r * (1 if k % 2 else .50) + d * r * (.30 if k % 2 else .08) for k in range(10)]
    for k in range(0, 10, 2): part.tri(p, R[k], R[(k + 1) % 10], g, out=d); part.tri(p, R[(k + 1) % 10], R[(k + 2) % 10], g, out=d)

def cherry_tree(q):
    """wide crown: long bare boughs, a flat cloud of blossom at the end of each"""
    P = {k: Part() for k in ('c1', 'c2', 'c3', 'c4', 'wood')}; W = P['wood']; n = (9, 6, 4)[q]; pick = (1, 1, 2)[q]
    limb(W, [(0, 0, 0), (0, .12, 0), (.03, .45, .02), (.14, 1.15, .02), (.05, 1.9, -.03), (-.03, 2.45, 0)][::pick], [.46, .33, .25, .20, .19, .17][::pick], n, (lambda i, k: 1 + (.22 if i < 2 else .06) * math.cos(k * 2 * math.pi / 3)) if q == 0 else None)
    L = []                                                 # (centre, radius, tier)
    for i, (a, l, y, r) in enumerate(((.25, 1.70, 3.75, .98), (1.30, 1.85, 4.05, .95), (2.35, 1.62, 3.62, .92), (3.45, 1.75, 4.05, .98), (4.45, 1.80, 3.70, 1.0), (5.45, 1.85, 4.10, .92))):
        d = around(a); y0 = 1.75 + .12 * (i % 3); e = d * l * .92 + UP * (y - .25)
        limb(W, [d * .04 + UP * y0 + A(.04, 0, 0), d * l * .38 + UP * (y0 + (y - y0) * .38), e] if q < 2 else [d * .04 + UP * y0, e], [.125, .085, .04] if q < 2 else [.12, .05], (5, 4, 3)[q])
        if q == 0: s = around(a + (.55 if i % 2 else -.55)); m = d * l * .38 + UP * (y0 + (y - y0) * .38); limb(W, [m, m + s * .75 + UP * .85], [.06, .03], 4)
        L.append((d * l + UP * y, A(r, r * .62, r), 0))
    for a, l, y, r in ((.8, .95, 4.70, 1.0), (2.5, .90, 4.60, .98), (4.0, 1.0, 4.72, 1.0), (5.4, .80, 4.85, .92)): L.append((around(a) * l + UP * y, A(r, r * .66, r), 1))
    L.append((A(.05, 5.15, 0), A(.95, .60, .95), 2)); C = [(c, r) for c, r, _ in L]; core = (A(0, 4.25, 0), A(1.35, .60, 1.35)); bury = hides(C + [core], (.9, .93, .82)[q])
    ball(P['c2'], *core, (9, 7, 6)[q], (5, 4, 3)[q], random.Random(5), .05, hides(C))
    for i, (c, r, t) in enumerate(L):
        rnd = random.Random(90 + i); up = P[('c1', 'c4', 'c4')[t] if i % 3 else ('c4', 'c1', 'c4')[t]]
        if q == 2: up = P['c3'] if i in (2, 7) else up; ball(up, c, r, 5, 3, rnd, .1, bury); continue
        leafy(up, c, r, c * A(.35, 0, .35) + UP * 1.6, (9, 6)[q], [[(0, 40), (24, 68), (50, 97), (79, 140)], [(0, 50), (31, 86), (65, 132)]][q], rnd, .10, bury, P['c3'] if t else P['c2'])
        for k in range((6, 0)[q]):                         # open blossoms on the outside of the cloud
            d = unit(c * A(.5, 0, .5) + A(rnd.gauss(0, 1), rnd.uniform(-.1, 1.4), rnd.gauss(0, 1))); p = c + d * r * 1.02
            if not hides(C, 1.08)(p, c): flower(P['c4' if up is P['c1'] else 'c1'] if k % 3 else P['c3'], p, d / r, (.17, .2)[q] * rnd.uniform(.85, 1.15), rnd)
    return P

def save(name, P, lo, hi):
    """stretch each side to the old outer box (the origin stays), keep everything else of the old file"""
    src = f'{sys.argv[1]}/{name}.glb'; b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); acc, views, blob, tris = [], [], b'', 0
    M = {k: p.build() for k, p in P.items()}; allv = np.concatenate([v[:, :3] for v, _ in M.values()]); a, z = allv.min(0), allv.max(0); up, dn = A(*hi) / z, A(lo[0] / a[0], 1, lo[2] / a[2]); print(name, 'stretch', up.round(3), dn.round(3), end=' ')
    def add(x, kind, comp, target, **more):
        nonlocal blob
        raw = x.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(raw), 'target': target}); blob += raw + b'\0' * (-len(raw) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': comp, 'count': x.size if kind == 'SCALAR' else len(x), 'type': kind, **more}); return len(acc) - 1
    for node in j['nodes']:
        V, I = M[node['name']]; k = np.where(V[:, :3] > 0, up, dn); p = (V[:, :3] * k).astype('<f4'); p[:, 1] = p[:, 1].clip(0); N = V[:, 3:6] / k; N /= np.linalg.norm(N, axis=1)[:, None]; tris += len(I) // 3
        pr = j['meshes'][node['mesh']]['primitives'][0]; assert set(pr['attributes']) == {'POSITION', 'NORMAL'}
        pr['indices'] = add(np.array(I, '<u2'), 'SCALAR', 5123, 34963); pr['attributes'] = {'POSITION': add(p, 'VEC3', 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': add(N.astype('<f4'), 'VEC3', 5126, 34962)}
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/nature/crowns.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/{name}.glb', 'wb').write(d); print(f'{tris} triangles, {len(d)} bytes (was {len(b)})')

BOX = {'tree_round': ((-1.62, 0, -1.9), (1.62, 4.22, 1.9)), 'cherry_tree': ((-2.75, 0, -2.53), (2.75, 5.76, 2.53))}
if __name__ == '__main__':
    for f in (tree_round, cherry_tree):
        if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]:
            for q, s in enumerate(('', '_mid', '_far')): save(f.__name__ + s, f(q), *BOX[f.__name__])
