#!/usr/bin/env python3
"""Cloth shop (shop_generic, its sign says 布莊) and brush-and-ink shop (shop_bimo) of taiwan/lowpoly.  python3 tools/siege/clothshop.py <folder with the first versions> [output folder]
Low-poly on purpose, no new pictures. Walls, roof, posts, sign and lanterns are taken over; the flat brown board behind the counter becomes a real room and the coloured cubes become the goods the sign promises.
New things go into body_1: its material is a near-white plaster picture times vertex colour, so one clean spot of the picture gives plain colour and no node is added."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul, CT

CLEAN = (176.5 / 256, 194.5 / 512)                            # a plain, nearly white spot of the plaster picture
old_goods = lambda lo, hi, uv: not (lo[1] > 2.4 or hi[1] - lo[1] > 2.2 or hi[1] < .09)   # pieces of body_2 that go: all but ridge, sign frame, lintel, posts and sill

def pieces(P, I):
    """which connected piece (corners welded by position) each triangle belongs to"""
    k = np.unique(P.round(3), axis=0, return_inverse=True)[1].ravel(); up = list(range(k.max() + 1))
    def root(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for a, b, c in k[I]: up[root(b)] = root(a); up[root(c)] = root(a)
    return np.array([root(k[t[0]]) for t in I])

def save(src, dst, drop, add, move={}):
    """drop: {node: test(low corner, high corner, uv)} pieces that go; add: {node: Part}. Part colours are (r, g, b), (r, g, b, u, v) or, on nodes without vertex colour, (u, v). move: {node: new corner positions from the old}"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(A, ct=None, ty=None, tgt=None, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if ct is None: return len(views) - 1
        acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); X = old['POSITION'][0]
        if nd['name'] in drop:
            r = pieces(X, F); keep = np.ones(len(F), bool)
            for c in set(r):
                q = F[r == c].ravel(); uv = old['TEXCOORD_0'][0][q[0]] if 'TEXCOORD_0' in old else (0, 0)
                if drop[nd['name']](X[q].min(0), X[q].max(0), uv): keep[r == c] = False
            F = F[keep]
        if nd['name'] == 'body_1': N = old['NORMAL'][0][F[:, 0]]; F = F[(N[:, 2] < .9) & (abs(N[:, 1]) < .9)]          # the front wall comes back with an opening in room(); floor and loft were never seen
        u, F = np.unique(F, return_inverse=True); F = F.reshape(-1); old = {k: (A[u], a) for k, (A, a) in old.items()}; q = add.get(nd['name'])
        if nd['name'] in move: A, a = old['POSITION']; old['POSITION'] = (np.array([move[nd['name']](*p) for p in A], np.float32), a)
        if q:
            n0 = len(old['POSITION'][0]); V = [v[:6] for v in q.V]; C = [v[6:] for v in q.V]; new = {'POSITION': np.array(V)[:, :3], 'NORMAL': np.array(V)[:, 3:]}
            if 'COLOR_0' in old: new['COLOR_0'] = np.array([(*c[:3], 1) for c in C]); new['TEXCOORD_0'] = np.array([c[3:] if len(c) == 5 else CLEAN for c in C])
            elif 'TEXCOORD_0' in old: new['TEXCOORD_0'] = np.array([c[:2] for c in C])
            for k, (A, a) in old.items(): W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; old[k] = (np.vstack([A, W.astype(CT[a['componentType']])]), a)
            F = np.concatenate([F, np.array(q.I) + n0])
        for k, (A, a) in old.items(): at[k] = put(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        X = old['POSITION'][0]; lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = put(F.astype(np.uint16), 5123, 'SCALAR', 34963); tris += len(F) // 3
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

def surface(src, node, front=False):
    """corner lookup on a flat upright rectangle: (x, y) -> its other values there (colour and uv, or uv)"""
    j, B = load(src); nd = next(n for n in j['nodes'] if n['name'] == node); at = j['meshes'][nd['mesh']]['primitives'][0]['attributes']; G = {k: raw(j, B, i).astype(float) for k, i in at.items()}; P = G['POSITION']
    s = (G['NORMAL'][:, 2] > .9) & (P[:, 2] > P[:, 2].max() - .01); P = P[s]; val = np.hstack([G['COLOR_0'][s][:, :3] / 65535, G['TEXCOORD_0'][s]]) if 'COLOR_0' in G else G['TEXCOORD_0'][s]
    M = lambda x, y: np.array([np.ones_like(x), x, y, x * y]).T; K = np.linalg.lstsq(M(P[:, 0], P[:, 1]), val, rcond=None)[0]
    return (lambda x, y: tuple((M(np.array([x], float), np.array([y], float)) @ K)[0])), P.min(0), P.max(0)

DARK, WOOD, OAK, RED, CREAM, BLACK, BAMBOO, INDIGO = lin('3a2414'), lin('7a5032'), lin('a87848'), lin('c23a2a'), lin('efe6d0'), lin('26242a'), lin('c8a86a'), lin('24406e')
PINK, GOLD, GREEN, TEAL, PLUM, WHITE, SKY, ROSE = lin('f090b0'), lin('e0b43c'), lin('4c8a3c'), lin('2c7c78'), lin('7a3a68'), lin('f4f2ea'), lin('6a9cc8'), lin('d85a72')
ring = lambda c, r, n, ax=((1, 0, 0), (0, 1, 0)), t=0: [tuple(np.array(c, float) + r * (math.cos(t + 2 * math.pi * k / n) * np.array(ax[0], float) + math.sin(t + 2 * math.pi * k / n) * np.array(ax[1], float))) for k in range(n)]

def room(m, frame, src, hx, y1, zf, depth):
    """cut the front wall open and build the inside: floor, ceiling, side walls (dark towards the back), and the outer stone foot without its middle. Returns the z of the back wall, the foot and the back wall (the old brown board, moved in)"""
    at, lo, hi = surface(src, 'body_1'); zb = zf - depth; f = lambda x0, x1, a, b: m.poly([(x, y, hi[2]) for x, y in ((x0, a), (x1, a), (x1, b), (x0, b))], [at(x, y) for x, y in ((x0, a), (x1, a), (x1, b), (x0, b))], (0, 0, 1))
    f(lo[0], -hx, lo[1], hi[1]); f(hx, hi[0], lo[1], hi[1]); f(-hx, hx, y1, hi[1]); y0 = .06; W, S = lin('b08a5c'), lin('6a4a30')
    for s in (-1, 1): m.poly([(s * hx, y0, zf), (s * hx, y0, zb), (s * hx, y1, zb), (s * hx, y1, zf)], [mul(W, .7), mul(W, .4), mul(W, .3), mul(W, .6)], (-s, 0, 0))
    m.poly([(-hx, y0, zf), (hx, y0, zf), (hx, y0, zb), (-hx, y0, zb)], [S, S, mul(S, .45), mul(S, .45)], (0, 1, 0)); m.poly([(-hx, y1, zf), (hx, y1, zf), (hx, y1, zb), (-hx, y1, zb)], [mul(S, .6)] * 2 + [mul(S, .3)] * 2, (0, -1, 0))
    back = Part(); back.poly([(-hx, y0, zb), (hx, y0, zb), (hx, y1, zb), (-hx, y1, zb)], (0, 0), (0, 0, 1))
    g = (.375, .375); X, z0, z1, b, t = hi[0] + .01, frame[0], frame[1], lo[1], frame[2]; p = Part()
    for a, c in ((-X, -hx), (hx, X)): p.box((a, b, z1 - .02), (c, t, z1), g, 'YZ')
    for s in (-1, 1): p.poly([(s * X, b, z0), (s * X, b, z1), (s * X, t, z1), (s * X, t, z0)], g, (s, 0, 0)); p.poly([(s * X, t, z0), (s * X, t, z1), (s * (X - .02), t, z1), (s * (X - .02), t, z0)], g, (0, 1, 0))
    p.box((-X, b, z0), (X, t, z0 + .01), g, 'zY'); return zb, p, back

def shelf(m, y, hx, zb, d=.42, posts=()):
    m.box((-hx, y - .035, zb), (hx, y, zb + d), mul(WOOD, .9), 'YZ', mul(WOOD, .6)); m.poly([(-hx, y - .035, zb), (hx, y - .035, zb), (hx, y - .035, zb + d), (-hx, y - .035, zb + d)], mul(DARK, .5), (0, -1, 0))
def flower(m, c, r, col, eye, n=(0, 0, 1), t=0, k=5):
    """small open flower: a pentagon with a pale rim and an eye"""
    n = np.array(n, float); n /= np.linalg.norm(n); u = np.cross((0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0), n); u /= np.linalg.norm(u); v = np.cross(n, u); c = np.array(c, float)
    m.poly(ring(c, r, k, (u, v), t), [col] * k, n); m.poly(ring(c + n * .004, r * .42, 3, (u, v), t), eye, n)

def plant(m, c, y0, pot_r, pot_h, r, h, seed, cols, pot, leaves=34):
    """pot, dark inside mass and many pointed leaves lying on it, light at the tip"""
    R = np.random.default_rng(seed); x, z = c; tube(m, [(x, y0, z), (x, y0 + pot_h * .8, z), (x, y0 + pot_h * .8, z), (x, y0 + pot_h, z)], [pot_r * .68, pot_r * .92, pot_r * 1.06, pot_r * 1.06], [mul(pot, .55), pot, mul(pot, 1.15), mul(pot, 1.15)], 7)
    m.poly(ring((x, y0 + pot_h - .015, z), pot_r * 1.05, 7, ((1, 0, 0), (0, 0, 1))), lin('3a2a1c'), (0, 1, 0)); G, D = lin('5f9c42'), lin('1f4a22'); cy = y0 + pot_h + h * .45
    tube(m, [(x, y0 + pot_h - .02, z), (x, cy - h * .1, z), (x, cy + h * .3, z)], [r * .35, r * .72, 0], [mul(D, .5), D, D], 6)
    for i in range(leaves):
        t = (i + .5) / leaves; el = 1.45 - 1.9 * t; a = i * 2.39996 + R.uniform(-.2, .2); d = np.array((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el))); L = R.uniform(.8, 1.15); side = np.cross((0, 1, 0), d); side /= np.linalg.norm(side); w = r * .26
        A = np.array((x, cy, z)) + d * (r * .55, h * .3, r * .55); T = np.array((x, cy, z)) + d * (r * L, h * .55 * L, r * L) + (0, -.02 * (1 + t), 0); M = (A + T) / 2 + (0, .035, 0); g = mul(G, R.uniform(.75, 1.2)); n = d + (0, .55, 0)
        for s in (-1, 1): m.poly([A, M + side * w * s, T], [mul(D, 1.1), g, mul(g, 1.3)], n, [n - side * s * .1, n + side * s * .5, n])
    for i in range(6): a = i * 2.4 + 1; el = .35 + .16 * (i % 4); d = np.array((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el))); flower(m, np.array((x, cy, z)) + d * (r * 1.02, h * .57, r * 1.02), .045, cols[i % len(cols)], GOLD, d, i)

def roll(m, a, b, r, col, n=8, turn=0, both=False, band=None):
    """a bolt of cloth rolled on a paper tube: ring of cloth, pale tube, dark hole at end b"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); A = ring(b, r, n, (u, w), turn)
    for f, g, c0, c1 in (((0, .45, col, col), (.45, .6, band, band), (.6, 1, col, col)) if band else ((0, 1, mul(col, .8), col),)): tube(m, [a + d * L * f, a + d * L * g], [r] * 2, [c0, c1], n, turn=turn)
    m.poly(A, [mul(col, .62 if k % 2 else .9) for k in range(n)], d); q = ring(b + d * .004, r * .4, 5, (u, w)); m.poly(q, lin('d8c4a0'), d); m.poly(ring(b + d * .007, r * .22, 4, (u, w), .4), mul(DARK, .5), d)
    if both: m.poly(ring(a, r, n, (u, w), turn), mul(col, .7), -d)

def fold(m, x, y, z, w, h, d, col, stripe=None):
    """one folded length of cloth: rounded front edge, the light catches its upper half"""
    P = [(z - d, y), (z - .02, y), (z, y + h * .5), (z - .02, y + h), (z - d, y + h)]; C = [mul(col, .35), mul(col, .45), col, mul(col, 1.15), mul(col, .8)]
    xs = [(x, x + w, 0)] if not stripe else [(x, x + w * .38, 0), (x + w * .38, x + w * .62, 1), (x + w * .62, x + w, 0)]
    for i in (1, 2, 3):
        (za, ya), (zb, yb) = P[i], P[i + 1]
        for a, b, s in xs: k = mul(stripe, C[i][0] / max(col[0], 1e-3)) if s else None; m.poly([(a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb)], [stripe if s else C[i]] * 2 + [stripe if s else C[i + 1]] * 2, (0, (-1, 1, 3)[i - 1], 1))
    for s, X in ((-1, x), (1, x + w)): m.poly([(X, a, b) for b, a in P], C, (s, 0, 0))

def drape(m, x0, x1, ytop, ybot, z, pat, seed=0, back=.5):
    """cloth thrown over a pole: folds run down and open towards the hem. pat(i, k) gives the colour of column i, row k"""
    n = 7; rows = 3; R = np.random.default_rng(seed); ph = R.uniform(0, 6)
    X = lambda i, k: (x0 + x1) / 2 + ((i / n) - .5) * (x1 - x0) * (1 - .05 * math.sin(k * 1.4)); Z = lambda i, k: .012 + .026 * (.35 + k / rows) * (1 + math.cos(math.pi * i + 0)) * (1 + .3 * math.sin(i + ph)); Y = lambda k: ytop + (ybot - ytop) * k / rows
    for sgn, last in ((1, rows), (-1, 1)):
        y = (lambda k: Y(k)) if sgn > 0 else (lambda k: ytop - k * (ytop - ybot) * back)
        for i in range(n):
            for k in range(last): q = [(i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k)]; m.poly([(X(a, b), y(b), z + sgn * (.02 + (Z(a, b) if b else 0))) for a, b in q], [mul(pat(i, b), (.72, 1.12)[int(a % 2 == 0)] * (1 if sgn > 0 else .6)) for a, b in q], (0, 0, sgn))
    m.poly([(x0, ytop, z + .02), (x1, ytop, z + .02), (x1, ytop, z - .02), (x0, ytop, z - .02)], mul(pat(0, 0), 1.1), (0, 1, 0)); return z + .1

def peonies(m, x0, x1, y0, y1, z, n, seed):
    """the big flowers of Taiwan's red bed-sheet cloth"""
    R = np.random.default_rng(seed); w = x1 - x0
    for i in range(n):
        x = x0 + w * (.33 if i % 2 else .67) + R.uniform(-.02, .02); y = y1 - (y1 - y0) * (i + .5) / n; r = .085 + .015 * (i % 2); c = (PINK, WHITE, ROSE, PINK, GOLD)[i % 5]
        for s in (-1, 1): m.poly([(x + s * r * .5, y - r * .6, z - .004), (x + s * r * 1.45, y - r * 1.05, z - .004), (x + s * r * .98, y + r * .1, z - .004)], [GREEN, lin('8fc060'), GREEN], (0, 0, 1))
        m.poly(ring((x, y, z), r, 7, t=i), [c if k % 2 else mul(c, .82) for k in range(7)], (0, 0, 1)); m.poly(ring((x, y, z + .004), r * .52, 5, t=i), mul(c, 1.25) if c != WHITE else PINK, (0, 0, 1)); m.poly(ring((x, y, z + .008), r * .22, 3), GOLD, (0, 0, 1))

def banner(m, sgn, sign, src, x, y0, y1, z, fx, w=.3, edge=RED):
    """hanging cloth with characters cut out of the shop's own sign picture, top to bottom. fx: for each, the part of the sign's width it fills, 0..1"""
    at, lo, hi = surface(src, sign); h = y1 - y0; m.box((x - w / 2 - .03, y1, z - .015), (x + w / 2 + .03, y1 + .03, z + .02), DARK, 'xXyYZ'); m.poly([(x - w / 2, y0, z), (x + w / 2, y0, z), (x + w / 2, y1, z), (x - w / 2, y1, z)], [mul(edge, .8)] * 2 + [edge] * 2, (0, 0, 1))
    c, d = lo[1] + (hi[1] - lo[1]) * .13, lo[1] + (hi[1] - lo[1]) * .87; q = w * .47
    for i, g in enumerate(fx): a, b = (lo[0] + (hi[0] - lo[0]) * f for f in g); cy = y1 - h * (i + .5) / len(fx); sgn.poly([(x - q, cy - q, z + .004), (x + q, cy - q, z + .004), (x + q, cy + q, z + .004), (x - q, cy + q, z + .004)], [at(a, c), at(b, c), at(b, d), at(a, d)], (0, 0, 1))

def cloth_shop(src, dst):
    m = Part(); s = Part(); zb, foot, back = room(m, (-2.1826, 1.4374, .57), src, 1.58, 2.42, 1.4274, .62); zs = zb + .42
    for y in (.5, .98, 1.68): shelf(m, y, 1.58, zb)
    for x in (-.53, .53): m.box((x - .02, .06, zb), (x + .02, 2.42, zs + .01), mul(WOOD, .75), 'xXZ', mul(WOOD, .5))
    # top: folded lengths in piles
    PAL = [RED, INDIGO, GOLD, TEAL, ROSE, CREAM, PLUM, SKY, GREEN, lin('d87838')]; k = 0
    for i, (x, n) in enumerate(((-1.5, 5), (-1.03, 4), (-.46, 5), (.04, 3), (.6, 5), (1.09, 4))):
        for r in range(n): fold(m, x + .012 * ((r * 7 + i) % 3), 1.68 + r * .098, zs - .03 - .012 * ((r + i) % 3), .41, .094, .3, PAL[(k * 3 + i) % 10], (WHITE if k % 8 else GOLD) if k % 4 == 1 else None); k += 1
    # middle: rolls, ends to the street
    k = 0
    for x0, rows in ((-.42, (4, 3)), (.62, (4, 3)), (-1.0, (2,))):
        r = .1
        for q, n in enumerate(rows):
            for i in range(n): k += 1; X = x0 + .1 + q * .105 + i * .213; Y = .98 + r + q * .178; roll(m, (X, Y, zb + .08), (X, Y, zs - .02 + .03 * (k % 3)), r, PAL[(k * 7 + q) % 10], 7, k * .4)
    for i, x in enumerate((-.4, .0)): fold(m, x, .5, zs - .03, .36, .13, .3, PAL[(i * 3 + 2) % 10]); fold(m, x + .02, .63, zs - .04, .34, .11, .3, PAL[(i * 5 + 4) % 10])
    for i in range(3): fold(m, .62 + i * .3, .5, zs - .03, .27, .12 + .03 * (i % 2), .3, PAL[(i * 3 + 7) % 10])
    # bamboo pole over the front, lengths of cloth hanging from it
    zp, yp = 1.8, 2.33; tube(m, [(-1.32, yp, zp), (1.32, yp, zp)], [.018] * 2, [BAMBOO] * 2, 5, (True, True))
    for x in (-1.25, 1.25): m.box((x - .012, yp, 1.56), (x + .012, yp + .025, zp + .02), DARK, 'xXYyZ')
    z = drape(m, -1.24, -.72, yp + .02, .98, zp, lambda i, k: RED, 1); peonies(m, -1.24, -.72, 1.02, 2.27, z, 5, 3)
    drape(m, -.64, -.4, yp + .02, 1.72, zp, lambda i, k: WHITE if i % 3 == 1 else INDIGO, 2)
    drape(m, .42, .68, yp + .02, 1.6, zp, lambda i, k: (TEAL, GOLD, TEAL, CREAM)[k], 5)
    z = drape(m, .76, 1.22, yp + .02, 1.3, zp, lambda i, k: lin('3f6fae'), 4); peonies(m, .76, 1.22, 1.33, 2.27, z, 4, 8)
    # cutting table: cloth being measured off a bolt, ruler, scissors
    tx0, tx1, tz0, tz1, ty = -1.86, -.62, 1.93, 2.5, .74; m.box((tx0, ty - .05, tz0), (tx1, ty, tz1), OAK, 'xXYZz', mul(OAK, .6))
    for x in (tx0 + .04, tx1 - .1):
        for zz in (tz0 + .04, tz1 - .1): m.box((x, .0, zz), (x + .06, ty - .05, zz + .06), mul(WOOD, .8), 'xXZz', mul(WOOD, .5))
    m.box((tx0 + .06, .17, tz0 + .06), (tx1 - .06, .2, tz1 - .06), mul(WOOD, .8), 'YZxX')
    for i, x in enumerate((tx0 + .12, tx0 + .52)): fold(m, x, .2, tz1 - .08, .36, .12, .36, PAL[(3 * i + 4) % 10]); fold(m, x + .02, .32, tz1 - .1, .34, .1, .34, PAL[(3 * i + 6) % 10])
    c = lin('e8a0b4'); xa, xb = tx0 + .2, tx0 + .68; e = .006; Q = [(ty + .02, tz0 + .1), (ty + e, tz0 + .2), (ty + e, tz1 + .012), (ty - .3, tz1 + .035)]
    for (ya, za), (yb, zz) in zip(Q, Q[1:]):
        for i in range(4): u, v = xa + (xb - xa) * i / 4, xa + (xb - xa) * (i + 1) / 4; t = (c, WHITE)[i % 2]; m.poly([(u, ya, za), (v, ya, za), (v, yb, zz), (u, yb, zz)], [t, t, mul(t, .9), mul(t, .9)], (0, 1, 1))
    roll(m, (xa - .04, ty + .075, tz0 + .1), (xb + .04, ty + .075, tz0 + .1), .075, c, 8, both=True)
    m.box((xb + .03, ty, tz1 - .1), (tx1 - .03, ty + .008, tz1 - .06), GOLD, 'YZxX')
    for sg in (-1, 1):                                        # scissors
        o = np.array((xb + .22, ty + .012, tz0 + .24)); d = np.array((.13, 0, sg * .035)); n = np.array((-.012 * sg, 0, .02)); m.poly([o - d * .15 - n, o + d, o - d * .15 + n], lin('c8ccd0'), (0, 1, 0)); m.poly(ring(o - d * (.7, 1, 1.3), .034, 5, ((1, 0, 0), (0, 0, 1))), BLACK, (0, 1, 0))
    # bolts standing in a basket by the right post
    bx, bz = 1.12, 2.0; tube(m, [(bx, .0, bz), (bx, .2, bz), (bx, .38, bz), (bx, .38, bz), (bx, .42, bz)], [.2, .245, .26, .28, .28], [mul(BAMBOO, .45), BAMBOO, mul(BAMBOO, .6), BAMBOO, BAMBOO], 8); m.poly(ring((bx, .34, bz), .26, 8, ((1, 0, 0), (0, 0, 1))), mul(DARK, .4), (0, 1, 0))
    for i, (dx, dz, h, lx, lz) in enumerate(((-.12, -.08, 1.12, -.05, -.04), (.05, -.12, 1.25, .02, -.05), (.14, .02, 1.02, .08, 0), (-.02, .1, .92, -.02, .06), (-.15, .08, .8, -.09, .04))): roll(m, (bx + dx, .3, bz + dz), (bx + dx + lx, h, bz + dz + lz), .066, (RED, TEAL, GOLD, PLUM, SKY)[i], 7, i, band=(GOLD, None, None, WHITE, None)[i])
    # low stool with two folded lengths
    x, z0 = .3, 2.42; m.box((x - .22, .27, z0 - .16), (x + .22, .31, z0 + .16), OAK, 'xXYZz', mul(OAK, .6))
    for a in (-.2, .16):
        for b in (-.14, .1): m.box((x + a, 0, z0 + b), (x + a + .04, .27, z0 + b + .04), mul(WOOD, .8), 'xXZz', mul(WOOD, .5))
    fold(m, x - .17, .31, z0 + .12, .34, .08, .25, INDIGO, WHITE); fold(m, x - .16, .39, z0 + .11, .32, .075, .24, RED)
    plant(m, (1.72, 2.1), .0, .17, .27, .27, .46, 5, (PINK, WHITE, ROSE), lin('b0603c'), 27); banner(m, s, 'body_6', src, 1.74, 1.05, 1.62, 1.585, [(.14, .5)], .28)
    save(src, dst, {'body_2': old_goods, 'body_4': lambda *a: True, 'body_5': lambda lo, hi, uv: hi[1] < 1, 'clutter_2': lambda lo, hi, uv: hi[1] < 1.5}, {'body_1': m, 'body_2': foot, 'body_4': back, 'body_6': s})

def brush(m, x, y, z, L, tip, k, wood):
    """a brush hanging head down from its loop of string: shaft, horn collar, full belly, fine tip"""
    m.poly([(x - .003, y, z), (x + .003, y, z), (x + .003, y + .07, z), (x - .003, y + .07, z)], RED, (0, 0, 1)); q = y - L
    tube(m, [(x, y, z), (x, q, z)], [.012 * k, .014 * k], [mul(wood, 1.2), wood], 4); tube(m, [(x, q, z), (x, q - .035 * k, z), (x, q - .1 * k, z), (x, q - .19 * k, z)], [.021 * k, .023 * k, .032 * k, 0], [BLACK, BLACK, tip, mul(tip, .25)], 5)

def books(m, x, y, z, w, d, n, cols):
    """thread-bound books lying in a pile: dark blue covers, pale page edges, a paper label on top"""
    for i in range(n):
        o = .012 * ((i * 5) % 3 - 1); h = .042; Y = y + i * (h + .012); c = cols[i % len(cols)]; m.box((x + o + .008, Y, z - d + .01), (x + w + o - .008, Y + h, z - .008), mul(CREAM, .95), 'xXZ', mul(CREAM, .6)); m.box((x + o, Y + h, z - d), (x + w + o, Y + h + .012, z), c, 'xXYZ')
    Y += h + .0125; m.poly([(x + o + w * .1, Y, z - .03), (x + o + w * .28, Y, z - .03), (x + o + w * .28, Y, z - d * .75), (x + o + w * .1, Y, z - d * .75)], WHITE, (0, 1, 0))

def scroll(m, x, y, z0, z1, r, k):
    """rolled painting: paper, brocade ends, wooden knob towards the street"""
    tube(m, [(x, y, z0), (x, y, z1)], [r] * 2, [mul(CREAM, .7), CREAM], 6, turn=k); m.poly(ring((x, y, z1), r, 6, t=k), [mul(CREAM, .75), CREAM] * 3, (0, 0, 1)); tube(m, [(x, y, z1), (x, y, z1 + .04)], [r * .42] * 2, [(DARK, RED, INDIGO)[k % 3]] * 2, 4, (False, True), k)

def jar(m, c, prof, cols, n=7, inside=None):
    x, y, z = c; tube(m, [(x, y + h, z) for r, h in prof], [r for r, h in prof], cols, n)
    if inside: m.poly(ring((x, y + prof[-1][1] - .012, z), prof[-1][0] * .96, n, ((1, 0, 0), (0, 0, 1))), inside, (0, 1, 0))

def brush_shop(src, dst):
    m, s = Part(), Part(); zb, foot, back = room(m, (-2.1126, 1.3074, .55), src, 1.48, 2.4, 1.2974, .62); zs = zb + .42
    for y in (.86, 1.24, 1.68): shelf(m, y, 1.48, zb)
    for x in (-.49, .49): m.box((x - .02, .86, zb), (x + .02, 2.4, zs + .01), mul(WOOD, .75), 'xXZ', mul(WOOD, .5))
    # paper chest under the shelves: eight wide drawers with a brass ring
    m.box((-1.48, .06, zb), (1.48, .825, zs - .01), mul(DARK, .8), 'Z')
    for i in range(4):
        for k in range(2): x0, y0 = -1.45 + i * .735, .09 + k * .365; c = mul(WOOD, (1, .88, 1.08)[(i + k) % 3]); m.poly([(x0, y0, zs), (x0 + .695, y0, zs), (x0 + .695, y0 + .335, zs), (x0, y0 + .335, zs)], [mul(c, .6)] * 2 + [c] * 2, (0, 0, 1)); m.poly(ring((x0 + .3475, y0 + .17, zs + .005), .035, 4), GOLD, (0, 0, 1))
    # top: books and scrolls
    for x, n, c in ((-1.36, 5, (INDIGO, lin('2f5080'))), (-.94, 3, (lin('5a2a24'), INDIGO)), (.62, 4, (INDIGO, TEAL)), (1.06, 6, (lin('2f5080'), INDIGO, INDIGO))): books(m, x, 1.68, zs - .03, .33, .3, n, c)
    for r, n in enumerate((5, 4, 3)):
        for i in range(n): scroll(m, -.34 + r * .083 + i * .166, 1.68 + .08 + r * .142, zb + .1, zs - .03 + .02 * ((i + r) % 2), .078, i + r)
    # middle: ink sticks in open brocade boxes, porcelain, brush pots
    for i, (x, c) in enumerate(((-1.38, RED), (-1.0, INDIGO), (.98, GOLD), (.58, RED))):
        w, y = .32, 1.24; m.poly([(x, y + .03, zs - .02), (x + w, y + .03, zs - .02), (x + w, y + .2, zs - .24), (x, y + .2, zs - .24)], c, (0, 1, 1)); m.poly([(x, y, zs - .02), (x + w, y, zs - .02), (x + w, y + .03, zs - .02), (x, y + .03, zs - .02)], mul(c, .5), (0, 0, 1))
        for e in (0, 1): m.poly([(x + w * e, y, zs - .02), (x + w * e, y, zs - .24), (x + w * e, y + .2, zs - .24), (x + w * e, y + .03, zs - .02)], mul(c, .6), (2 * e - 1, 0, 0))
        for q in range(3):
            a = x + .04 + q * .09; P = lambda t, o: (y + .03 + .17 * t + o, zs - .02 - .22 * t + o); (y0, z0), (y1, z1) = P(.12, .014), P(.88, .014); m.poly([(a, y0, z0), (a + .06, y0, z0), (a + .06, y1, z1), (a, y1, z1)], [BLACK] * 2 + [mul(BLACK, 1.8)] * 2, (0, 1, 1)); (y0, z0), (y1, z1) = P(.4, .017), P(.75, .017); m.poly([(a + .02, y0, z0), (a + .04, y0, z0), (a + .04, y1, z1), (a + .02, y1, z1)], GOLD, (0, 1, 1))
    BLUE = lin('2f5fa0')
    for x, c, p in ((-.3, WHITE, 1), (.02, lin('8ab0a0'), .85), (.3, WHITE, 1.05)): jar(m, (x, 1.24, zs - .14), [(.05 * p, 0), (.095 * p, .09 * p), (.085 * p, .15 * p), (.04 * p, .21 * p), (.055 * p, .25 * p)], [BLUE if c == WHITE else mul(c, .6), c, BLUE if c == WHITE else c, c, mul(c, .9)], 7, DARK)
    # counter top row: stacks of paper and brush pots
    for x, w in ((-1.4, .4), (-.94, .36), (.1, .3), (1.0, .4)): m.box((x, .86, zb + .1), (x + w, .95, zs - .03), WHITE, 'xXYZ', mul(CREAM, .7)); m.box((x + w * .4, .86, zb + .1), (x + w * .58, .953, zs - .026), RED, 'YZ')
    for x, c in ((-.34, BAMBOO), (.66, lin('5a8a78'))):
        jar(m, (x, .86, zs - .13), [(.07, 0), (.075, .15)], [mul(c, .6), c], 6, BLACK)
        for i in range(4): a = i * 1.7; tube(m, [(x + .03 * math.cos(a), .98, zs - .13 + .03 * math.sin(a)), (x + .075 * math.cos(a), 1.12, zs - .13 + .06 * math.sin(a))], [.007, .009], [OAK, OAK], 3); tube(m, [(x + .075 * math.cos(a), 1.12, zs - .13 + .06 * math.sin(a)), (x + .1 * math.cos(a), 1.2, zs - .13 + .08 * math.sin(a))], [.018, 0], [CREAM, BLACK], 4)
    # rack of hanging brushes in front
    zr = 2.08
    for x in (-1.14, 1.14): m.box((x - .025, 0, zr - .025), (x + .025, 1.99, zr + .025), WOOD, 'xXYZz', mul(WOOD, .5)); m.box((x - .04, 0, zr - .16), (x + .04, .05, zr + .16), mul(WOOD, .7), 'xXYZz', mul(WOOD, .4))
    m.box((-1.24, 1.92, zr - .025), (1.24, 1.965, zr + .025), WOOD, 'xXyYZz', mul(WOOD, .6))
    for i in range(10): brush(m, -.945 + i * .21, 1.87, zr, (.26, .34, .22, .38, .3, .24, .36, .28, .4, .25)[i], (CREAM, lin('c89a60'), BLACK, CREAM, lin('8a5a34'))[i % 5], (1.1, 1.35, .95, 1.6, 1.15, 1, 1.3, 1.9, 1.2, 1.05)[i], (BAMBOO, lin('8a3a24'), OAK, BAMBOO, lin('4a2c1c'))[i % 5])
    # writing table: felt, a sheet with a big character, ink stone, stick, weights, brush on its rest, water pot
    t = .77; zz = lambda a, b, z0, z1, y, c: m.poly([(a, y, z1), (b, y, z1), (b, y, z0), (a, y, z0)], c, (0, 1, 0)); zz(-.5, .5, 1.5, 1.95, t + .004, lin('3c5a50')); zz(-.36, .12, 1.52, 1.999, t + .008, WHITE); m.poly([(-.36, t + .008, 1.999), (.12, t + .008, 1.999), (.12, t - .1, 2.012), (-.36, t - .1, 2.012)], mul(WHITE, .9), (0, 0, 1))
    at, lo, hi = surface(src, 'sign_1'); X = lambda u: lo[0] + (hi[0] - lo[0]) * u; Y = lambda v: lo[1] + (hi[1] - lo[1]) * v; s.poly([(-.29, t + .012, 1.9), (.05, t + .012, 1.9), (.05, t + .012, 1.56), (-.29, t + .012, 1.56)], [at(X(a), Y(b)) for a, b in ((.38, .15), (.62, .15), (.62, .85), (.38, .85))], (0, 1, 0))
    for z in (1.535, 1.93): m.box((-.34, t + .008, z - .012), (.1, t + .03, z + .012), DARK, 'xXYZz')
    m.box((.2, t, 1.6), (.44, t + .045, 1.88), mul(BLACK, 1.5), 'xXYZz', BLACK); m.poly(ring((.32, t + .048, 1.76), .09, 7, ((1, 0, 0), (0, 0, 1))), mul(BLACK, .35), (0, 1, 0)); m.box((.3, t + .045, 1.62), (.35, t + .12, 1.66), BLACK, 'xXYZz'); m.poly([(.312, t + .06, 1.6605), (.338, t + .06, 1.6605), (.338, t + .11, 1.6605), (.312, t + .11, 1.6605)], GOLD, (0, 0, 1))
    jar(m, (.62, t, 1.62), [(.05, 0), (.08, .06), (.05, .1)], [BLUE, WHITE, BLUE], 7, lin('5a90b0')); m.box((.55, t, 1.8), (.59, t + .05, 1.86), lin('5a8a78'), 'xXYZz'); tube(m, [(.86, t + .058, 1.83), (.58, t + .058, 1.83)], [.012, .013], [OAK, OAK], 4, (True, False)); tube(m, [(.58, t + .058, 1.83), (.53, t + .05, 1.83), (.45, t + .03, 1.83)], [.018, .026, 0], [CREAM, CREAM, BLACK], 5)
    books(m, .62, t, 1.98, .26, .1, 2, (INDIGO,))
    # painting jar with scrolls, on the old stool's spot
    cx, cz = 1.36, 2.24; jar(m, (cx, 0, cz), [(.13, 0), (.19, .12), (.19, .3), (.15, .4), (.18, .45)], [BLUE, WHITE, WHITE, BLUE, WHITE], 9, mul(DARK, .5))
    for i, (dx, dz, h) in enumerate(((-.07, -.05, .95), (.06, -.07, 1.08), (.08, .05, .86), (-.05, .07, .78))): a, b = np.array((cx + dx * .6, .4, cz + dz * .6)), np.array((cx + dx * 1.5, h, cz + dz * 1.5)); d = (b - a) / np.linalg.norm(b - a); c = (CREAM, lin('d8c090'), WHITE, CREAM)[i]; tube(m, [a, b], [.042] * 2, [mul(c, .6), c], 6, (False, True)); tube(m, [b, b + d * .05], [.018] * 2, [(DARK, RED, INDIGO, DARK)[i]] * 2, 4, (False, True))
    # tin awning in one piece, really corrugated; it now starts under the sign instead of across it
    za, ze, ya, ye, W = 1.415, 2.522, 2.66, 2.42, 1.79; n = 23; T = lin('a4abb0')
    xs = np.linspace(-W, W, 2 * n + 1); g = lambda k: .016 if k % 2 else -.016; sl = np.array((0, ze - za, ya - ye)) / math.hypot(ze - za, ya - ye); L = 1.5; rs = lin('a06a48')
    for k in range(2 * n):
        a, b = xs[k], xs[k + 1]; c = [mul(T, (.68, 1.08)[q % 2]) for q in (k, k + 1)]; e = [tuple(np.array(v) * .55 + np.array(rs) * .45) if (k * 7 % 11) < 4 else v for v in c]
        m.poly([(a, ye + g(k), ze), (b, ye + g(k + 1), ze), (b, ya + g(k + 1), za), (a, ya + g(k), za)], [e[0], e[1], c[1], c[0]], sl); m.poly([(a, ye + g(k) - .006, ze), (b, ye + g(k + 1) - .006, ze), (b, ya + g(k + 1) - .006, za), (a, ya + g(k) - .006, za)], mul(T, .4), -sl)
    for z in (1.75, 2.47): y = ya + (ye - ya) * (z - za) / (ze - za) - .05; m.box((-W + .04, y - .02, z - .02), (W - .04, y + .02, z + .02), mul(T, .7), 'xXyZz', mul(T, .45))
    plant(m, (-1.52, 2.02), 0, .17, .27, .27, .46, 5, (ROSE, WHITE, PINK), lin('b0603c'), 30); plant(m, (-1.76, 1.62), 0, .13, .22, .2, .36, 9, (GOLD, WHITE), lin('8c867a'), 22)
    banner(m, s, 'sign_1', src, 1.64, 1.1, 1.9, 1.437, [(.11, .38), (.375, .635)], .28)
    goods = lambda lo, hi, uv: old_goods(lo, hi, uv) or (uv[0] == .875 and uv[1] == .125 and hi[1] - lo[1] < 1)
    save(src, dst, {'body_2': goods, 'body_4': lambda *a: True, 'clutter_2': lambda lo, hi, uv: hi[1] < 1.5 and not (uv[0] == .125 and uv[1] == .875)}, {'body_1': m, 'body_2': foot, 'body_4': back, 'sign_1': s}, {'body_6': lambda x, y, z: (x, ya + (ye - ya) * (min(max(z, 1.45), 2.45) - za) / (ze - za) + .019, min(max(z, 1.45), 2.45))})

def main():
    src, dst = sys.argv[1], (sys.argv[2:] or [DIR])[0]; os.makedirs(dst, exist_ok=True)
    for n, f in (('shop_generic', cloth_shop), ('shop_bimo', brush_shop)): f(os.path.join(src, n + '.glb'), os.path.join(dst, n + '.glb'))

if __name__ == '__main__': main()
