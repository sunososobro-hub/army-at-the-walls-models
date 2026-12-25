#!/usr/bin/env python3
"""The houses around the goods: noodle shops (one and two floors) and the joss-paper shop of taiwan/lowpoly.  python3 tools/siege/shopfronts.py <folder with the files oldstreet.py made> [output folder]
Tile rows and round eave tiles in relief, a ridge with raised ends, a back wall with door, window and pipes, gable vents; the big noodle bowl gets a stand; on the two-floor shop the sign moves up in front of the porch roof, where nothing covers it.
No new pictures. The tile rows lie exactly on every second row of the old tile picture, so their texture still fits."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul, CT
from clothshop import pieces, ring, DARK, WOOD, OAK, RED, CREAM, BLACK, BAMBOO, INDIGO, GOLD, GREEN, WHITE, SKY
from oldstreet import PAPER, STEEL, CLAY, STONE, disc

def edit(src, dst, add, drop=(), move=()):
    """add: {node: Part}, corner values (r, g, b) on the node with vertex colour, (u, v) on the others. drop: [(node, test(low, high))], move: [(node, test(low, high), new place(x, y, z))]; both work on whole connected pieces"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(A, ct=None, ty=None, tgt=None, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if ct is None: return len(views) - 1
        acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
    hit = {id(t): 0 for t in (*drop, *move)}
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        name = nd['name']; p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int)
        X = old['POSITION'][0]; Y = X.copy(); r = pieces(X, F); keep = np.ones(len(F), bool)
        for c in set(r):
            v = np.unique(F[r == c]); a, b = X[v].min(0), X[v].max(0)
            for t in drop:
                if t[0] == name and t[1](a, b): keep[r == c] = False; hit[id(t)] += 1
            for t in move:
                if t[0] == name and t[1](a, b): Y[v] = [t[2](*q) for q in X[v]]; hit[id(t)] += 1; break
        old['POSITION'] = (Y, old['POSITION'][1]); F = F[keep]; u, F = np.unique(F, return_inverse=True); F = F.reshape(-1); old = {k: (A[u], a) for k, (A, a) in old.items()}; q = add.get(name)
        if q and q.V:
            n0 = len(u); C = [v[6:] for v in q.V]; new = {'POSITION': np.array([v[:3] for v in q.V]), 'NORMAL': np.array([v[3:6] for v in q.V]), 'TEXCOORD_0': np.array([c if len(c) == 2 else PAPER for c in C]), 'COLOR_0': np.array([(1, 1, 1, 1) if len(c) == 2 else (*c, 1) for c in C])}
            for k, (A, a) in old.items(): W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; old[k] = (np.vstack([A, W.astype(CT[a['componentType']])]), a)
            F = np.concatenate([F, np.array(q.I) + n0])
        for k, (A, a) in old.items(): at[k] = put(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        X = old['POSITION'][0]; lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = put(F.astype(np.uint16), 5123, 'SCALAR', 34963); tris += len(F) // 3
    assert all(hit.values()), 'a drop or move found nothing'
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

# ---------------------------------------------------------------- roof
def rows(t, m, hw, n, eave, top, tone, front=True, ends=6):
    """raised tile rows on one slope: a rounded row on every second row of the picture (n rows in all), closed at the eave by a round tile and, in front, a pointed drip tile between. t: textured node, m: painted node. eave, top: (y, z) of the slope's upper face"""
    (y0, z0), (y1, z1) = eave, top; L = math.hypot(y1 - y0, z1 - z0); up = np.array((0, abs(z1 - z0), math.copysign(y1 - y0, z0 - z1))) / L; out = np.array((0, 0, math.copysign(1, z0 - z1))); w = 2 * hw / n; h = .5 * w
    for k in range(1, n, 2):
        a, b = -hw + k * w, -hw + (k + 1) * w; c = (a + b) / 2; u = (k / n, (k + .5) / n, (k + 1) / n); C = lambda x, y, z: np.array((x, y, z)) + up * h
        for x, s, ux in ((a, -1, u[0]), (b, 1, u[2])):
            N = up * .55 + (s * .85, 0, 0); t.poly([(x, y0, z0), C(c, y0, z0), C(c, y1, z1), (x, y1, z1)], [(ux, 0), (u[1], 0), (u[1], 1), (ux, 1)], up + (s, 0, 0), [N, up, up, N])
        o = np.array((c, y0, z0)) + out * .012
        if front:
            m.poly(ring(o + (0, .004, 0), w * .56, ends), [mul(tone, 1 + .3 * math.sin(2 * math.pi * i / ends)) for i in range(ends)], out)
            if k + 2 < n: d = np.array((c + w, y0 - .01, z0)) + out * .008; m.poly([d + (-w * .55, .01, 0), d + (w * .55, .01, 0), d + (0, -w * .85, 0)], [mul(tone, .95)] * 2 + [mul(tone, .6)], out)
        else: m.poly([(a, y0 - .02, o[2]), (b, y0 - .02, o[2]), C(c, y0, o[2])], [mul(tone, .7), mul(tone, .7), tone], out)

def ridge(m, hw, y, z, col, band, lift=.1):
    """ridge in three courses, a band of mortar in the middle, both ends sweeping up"""
    X = [-hw, -.86 * hw, -.66 * hw, .66 * hw, .86 * hw, hw]; e = lambda x: lift * max(0, (abs(x) / hw - .6) / .4) ** 2
    P = [(.1, -.1, mul(col, .6)), (.1, -.02, col), (.062, -.02, mul(band, .7)), (.062, .045, band), (.088, .045, mul(col, .8)), (.06, .095, col), (0, .115, mul(col, 1.3))]
    for a, b in zip(X, X[1:]):
        for s in (-1, 1):
            for i in (0, 2, 4, 5):
                (r, h, c), (q, g, d) = P[i], P[i + 1]; n = {0: (0, 0, s), 2: (0, 0, s), 4: (0, .6, s), 5: (0, 1, s * .5)}[i]
                l = e if i else lambda x: 0; m.poly([(a, y + h + l(a), z + s * r), (b, y + h + l(b), z + s * r), (b, y + g + e(b), z + s * q), (a, y + g + e(a), z + s * q)], [c, c, d, d], n)
    for s in (-1, 1):
        x = s * hw; q = y + e(x)
        for i in (0, 2): b = P[i][1] + (q if i else y); m.poly([(x, b, z - P[i][0]), (x, b, z + P[i][0]), (x, q + P[i + 1][1], z + P[i][0]), (x, q + P[i + 1][1], z - P[i][0])], P[i][2], (s, 0, 0))
        m.poly([(x, q + h, z + r) for r, h in ((-.088, .045), (.088, .045), (.06, .095), (0, .115), (-.06, .095))], mul(col, .9), (s, 0, 0))

def close(m, hw, yt, zf, zb, ye, ez, s, col):
    """boards between wall top (yt) and roof, where the sky used to show through; ye, ez: upper edge of the eave, s: slope of the roof"""
    mid = (zf + zb) / 2; u = lambda z: ye + .02 - .1 + (ez - abs(z - mid) - mid) * s; d = mul(col, .6)
    for z, o in ((zf, 1), (zb, -1)):
        m.poly([(-hw, yt - .07, z + o * .012), (hw, yt - .07, z + o * .012), (hw, u(z), z + o * .012), (-hw, u(z), z + o * .012)], [col, col, d, d], (0, 0, o))
        for x in (-1, 1): X = x * (hw + .012); m.poly([(X, yt - .07, z + o * .012), (X, u(z), z + o * .012), (X, u(mid), mid), (X, u(mid) - .24, mid)], [col, d, d, col], (x, 0, 0))

# ---------------------------------------------------------------- walls
def vent(m, x, y, z, r=.2):
    """round gable vent: plaster ring, dark hole, two slats"""
    s = math.copysign(1, x); ax = ((0, 1, 0), (0, 0, 1)); A, C = ring((x + s * .03, y, z), r, 8, ax, .39), ring((x + s * .03, y, z), r * .74, 8, ax, .39); K = lin('cfc6b0')
    for i in range(8): k = (i + 1) % 8; m.poly([A[i], A[k], C[k], C[i]], mul(K, .75 + .25 * (A[i][1] + A[k][1] > 2 * y)), (s, 0, 0))
    m.poly(ring((x + s * .008, y, z), r, 8, ax, .39), mul(DARK, .45), (s, 0, 0))
    for d in (-.07, .05): m.poly([(x + s * .03, y + d, z - r * .7), (x + s * .03, y + d, z + r * .7), (x + s * .012, y + d + .05, z + r * .7), (x + s * .012, y + d + .05, z - r * .7)], mul(K, .6), (s, .5, 0))

def frame(m, x0, x1, y0, y1, z, s, col, w=.06, d=.05):
    """picture-frame moulding on a wall facing s (z), with the reveal inside it"""
    O = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; I = [(x0 + w, y0 + w), (x1 - w, y0 + w), (x1 - w, y1 - w), (x0 + w, y1 - w)]; f = z + s * d
    for i in range(4):
        k = (i + 1) % 4; a, b, c, e = O[i], O[k], I[k], I[i]; n = ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))[i]; q = (.75, .92, 1.1, .92)[i]
        m.poly([(*a, f), (*b, f), (*c, f), (*e, f)], mul(col, q), (0, 0, s)); m.poly([(*a, z), (*b, z), (*b, f), (*a, f)], mul(col, q * .7), n); m.poly([(*e, z), (*c, z), (*c, f), (*e, f)], mul(col, .45), tuple(-v for v in n))
    return x0 + w, x1 - w, y0 + w, y1 - w

def window(m, x0, x1, y0, y1, z, s, col, cloth=None, bars=0):
    a, b, c, d = frame(m, x0, x1, y0, y1, z, s, col); G, H = lin('1c2c34'), lin('5c7f8c'); q = z + s * .008; R = lambda u, v, e, f, t, k: m.poly([(u, e, t), (v, e, t), (v, f, t), (u, f, t)], k, (0, 0, s))
    R(a, b, c, d, q, [G, G, H, mul(H, .7)]); g = z + s * .035; M = (a + b) / 2
    if cloth:                                                 # curtains drawn to the sides, a fold each
        for e, f in ((a, a + (b - a) * .2), (b, b - (b - a) * .24)): h = (e + f) / 2; R(min(e, h), max(e, h), c, d, q + s * .005, [mul(cloth, .55), mul(cloth, .8), cloth, mul(cloth, .7)]); R(min(f, h), max(f, h), c + .03, d, q + s * .005, [mul(cloth, .8), mul(cloth, .5), mul(cloth, .65), cloth])
    R(M - .022, M + .022, c, d, g, col); y = c + (d - c) * .66; R(a, b, y - .016, y + .016, g - s * .004, mul(col, .85))
    for i in range(bars): x = a + (b - a) * (i + .5) / bars; m.box((x - .012, y0 + .03, min(z + s * .06, z + s * .08)), (x + .012, y1 - .03, max(z + s * .06, z + s * .08)), mul(STEEL, .55), 'xX' + ('Z' if s > 0 else 'z'))
    lo, hi = sorted((z, z + s * .13)); m.box((x0 - .06, y0 - .06, lo), (x1 + .06, y0, hi), lin('c9c0aa'), 'xXYy' + ('Z' if s > 0 else 'z'), lin('8a8270'))

def hood(m, x0, x1, y, z, s, col, d=.34, n=6):
    """small corrugated canopy on two brackets"""
    for i in range(n):
        a, b = (x0 + (x1 - x0) * (i + e) / n for e in (0, 1)); g = lambda k: .014 if k % 2 else -.014; Q = [(a, y - .13 + g(i), z + s * d), (b, y - .13 + g(i + 1), z + s * d), (b, y + g(i + 1), z), (a, y + g(i), z)]; c = [mul(col, 1.1 if (i + e) % 2 else .7) for e in (0, 1, 1, 0)]
        m.poly(Q, c, (0, 1, 0)); m.poly([(p, q - .005, r) for p, q, r in Q], mul(col, .35), (0, -1, 0))
    for x in (x0 + .06, x1 - .06): m.poly([(x, y - .02, z), (x, y - .3, z), (x, y - .13, z + s * d * .85)], mul(DARK, .8), (1, 0, 0)); m.poly([(x, y - .02, z), (x, y - .3, z), (x, y - .13, z + s * d * .85)], mul(DARK, .8), (-1, 0, 0))

def back_wall(m, y0, z, x_door, x_win, x_pipe, eave, col, win, n=6):
    """what a shop has at the back: plank door with step and canopy, barred window, downpipe under the eave. z: wall, faces -z"""
    a, b, c, d = frame(m, x_door - .47, x_door + .47, y0, y0 + 2.05, z, -1, mul(col, .75)); q = z - .012; n = 5
    for i in range(n): u, v = (a + (b - a) * (i + e) / n for e in (.03, .97)); k = mul(col, (1, .82, 1.1, .9, 1.02)[i]); m.poly([(u, c, q), (v, c, q), (v, d, q), (u, d, q)], [mul(k, .55)] * 2 + [k] * 2, (0, 0, -1))
    m.poly([(a, c, z - .006), (b, c, z - .006), (b, d, z - .006), (a, d, z - .006)], mul(DARK, .5), (0, 0, -1))
    for y in (c + .3, d - .3): m.box((a, y, q - .02), (b, y + .09, q), mul(col, .7), 'Yyz')
    m.box((b - .12, y0 + .95, q - .05), (b - .08, y0 + 1.09, q), STEEL, 'xXYz'); m.box((x_door - .55, y0 - .02, z - .3), (x_door + .55, y0 + .08, z), STONE, 'xXYz', mul(STONE, .55)); hood(m, x_door - .6, x_door + .6, y0 + 2.36, z, -1, STEEL, n=n)
    window(m, x_win - .5, x_win + .5, y0 + 1.15, y0 + 2.0, z, -1, win, bars=5 - (n < 6)); P = lin('b9b4a4')
    tube(m, [(x_pipe, y0 + .12, z - .16), (x_pipe, y0 + .2, z - .07), (x_pipe, eave - .12, z - .07), (x_pipe, eave + .02, z - .3)], [.05] * 4, [mul(P, .6), mul(P, .8), P, P], 6)
    for y in (y0 + .9, (y0 + eave) / 2 + .5): m.box((x_pipe - .07, y, z - .135), (x_pipe + .07, y + .05, z), mul(STEEL, .6), 'xXYyz')

def fan(m, x, y, z):
    """kitchen fan with its hood and the grease that runs down the bricks under it"""
    m.poly([(x - .2, y - .2, z - .006), (x + .2, y - .2, z - .006), (x + .1, y - .95, z - .006), (x - .13, y - .8, z - .006)], [lin('2c1c14')] * 2 + [lin('5a3226')] * 2, (0, 0, -1)); a, b, c, d = frame(m, x - .26, x + .26, y - .26, y + .26, z, -1, STEEL, .05, .12)
    m.poly([(a, c, z - .02), (b, c, z - .02), (b, d, z - .02), (a, d, z - .02)], mul(BLACK, .5), (0, 0, -1))
    for i in range(4): t = i * math.pi / 2 + .3; e = np.array((math.cos(t), math.sin(t), 0)); f = np.array((-e[1], e[0], 0)); o = np.array((x, y, z - .05)); m.poly([o + e * .03, o + e * .19 - f * .02, o + e * .17 + f * .1], [mul(STEEL, .5), STEEL, mul(STEEL, .8)], (0, 0, -1))

def gas(m, x, y, z, n=8):
    g = lin('7f9a90'); tube(m, [(x, y, z), (x, y + .06, z), (x, y + .5, z), (x, y + .62, z), (x, y + .7, z)], [.13, .15, .15, .07, .07], [mul(g, .4), mul(g, .8), g, mul(g, 1.2), DARK], n, (False, True))
def crate(m, x, y, z, w, h, d, col):
    m.box((x - w / 2, y, z - d / 2), (x + w / 2, y + h, z + d / 2), col, 'xXYz', mul(col, .6))
    for k in (.3, .65): m.box((x - w / 2 + .03, y + h * k, z - d / 2 - .004), (x + w / 2 - .03, y + h * k + .035, z - d / 2 - .004), mul(col, .35), 'z')

# ---------------------------------------------------------------- the shops
GREY, DEEP, MORTAR, BRICK = lin('77756f'), lin('35343a'), lin('d8d0bc'), lin('8a4632')
JADE = lin('4f8a74')
def stand(m, x, y0, z0, s=.5727):
    """steel stand between the tiles and the big bowl; y0, z0: the eave, from which the roof rises by s"""
    F = lin('8c2f26'); y, z = y0 + .39, z0 - .425
    for a in (-.24, .2):
        m.box((x + a, y - .04, z - .27), (x + a + .04, y, z + .27), F, 'xXYyZz', mul(F, .7))
        for q in (-.26, .22): foot = y0 + (z0 - z - q) * s; m.box((x + a, foot - .05, z + q), (x + a + .04, y - .04, z + q + .04), F, 'xXZz', mul(F, .5))
    for q in (-.2, .16): m.box((x - .3, y - .08, z + q), (x + .3, y - .04, z + q + .04), F, 'YyZz', mul(F, .6))
    m.box((x - .24, y0 + .16, z + .23), (x + .24, y0 + .19, z + .25), F, 'YZ')

def tee(m, x, y, z, w, h, col, trim):
    """T-shirt on the pole; both sides"""
    q = w / 2; B = [(x - q * .6, y - h), (x + q * .55, y - h + .02), (x + q * .5, y), (x - q * .5, y)]; S = [[(x + s * q * .5, y), (x + s * q, y - h * .3), (x + s * q * .78, y - h * .44), (x + s * q * .54, y - h * .3)] for s in (-1, 1)]; N = [(x - .05, y), (x + .05, y), (x, y - .06)]
    for o in (-1, 1):
        t = z + .006 * o; m.poly([(*p, t + .03 * (p[1] < y - .1)) for p in B], [mul(col, .7), mul(col, .95), col, mul(col, .9)], (0, 0, o))
        for p in S: m.poly([(*v, t) for v in p], [col, mul(col, .85), mul(col, .7), mul(col, .8)], (0, 0, o))
        if o > 0: m.poly([(*v, t + .006) for v in N], mul(col, .45), (0, 0, o)); m.poly([(x - q * .57, y - h * .62, t + .034), (x + q * .53, y - h * .6, t + .034), (x + q * .52, y - h * .45, t + .03), (x - q * .55, y - h * .47, t + .03)], trim, (0, 0, o))
def trousers(m, x, y, z, w, h, col):
    for o in (-1, 1):
        for s in (-1, 1): k = .02 * s; m.poly([(x + s * w * .5, y, z + .006 * o), (x, y, z + .006 * o), (x + s * w * .08, y - h + k, z + .006 * o + .02), (x + s * w * .52, y - h + k, z + .006 * o + .02)], [col, mul(col, 1.15), mul(col, .7), mul(col, .85)], (0, 0, o))
def towel(m, x, y, z, w, h, col, stripe):
    for o in (-1, 1):
        t = z + .015 * o; Y = [y + .01, y - h * .7, y - h * .82, y - h]; C = [col, stripe, col]
        for i in range(3): m.poly([(x - w / 2, Y[i + 1], t), (x + w / 2, Y[i + 1] + .01, t), (x + w / 2, Y[i], t), (x - w / 2, Y[i], t)], [mul(C[i], .8), C[i], C[i], mul(C[i], .85)], (0, 0, o))
def lantern(m, x, y, z, r=.16):
    tube(m, [(x, y + r, z), (x, y + r + .25, z)], [.006] * 2, [DARK] * 2, 3); tube(m, [(x, y - r * 1.05, z), (x, y - r * .8, z), (x, y, z), (x, y + r * .8, z), (x, y + r * 1.05, z)], [r * .4, r * .72, r, r * .72, r * .4], [GOLD, mul(RED, .6), RED, mul(RED, 1.2), GOLD], 6, (True, True))

def noodle_shop(src, dst, two):
    t, m = Part(), Part(); up, zf, zb, x = (2.8, .9435, -2.6565, -1.4) if two else (0, .7805, -2.8195, 1.4); ez, bz = zf + .4245, zb - .4245; y0, y1 = 3.463 + up, 4.723 + up; mid = (zf + zb) / 2
    rows(t, m, 2.25, 52, (y0, ez), (y1, mid + .0245), GREY); rows(t, m, 2.25, 52, (y0, bz), (y1, mid - .0245), GREY, False); ridge(m, 2.3, y1, mid, DEEP, MORTAR)
    for s in (-1, 1): vent(m, s * 2.0, y1 - .72, mid)
    stand(m, x, y0, ez); D = ('body_3', lambda a, b: abs(a[1] - 4.62 - up) < .01 and b[0] > 2.2); near = lambda a, b: a[1] > 3.6 + up and a[0] > x - .5 and b[0] < x + .5 and b[2] < zf + .25 and a[2] > zf - .7
    drop, move = [D], [('body_3', near, lambda a, b, c: (a, b + .16, c + .2))]
    back_wall(m, .02, zb, .95, -.75, -1.75, y0 - .1, lin('5a7a6a') if not two else WOOD, JADE, 6 - 2 * two); close(m, 2.0, 3.42 + up, zf, zb, y0, ez, .5727, mul(WOOD, .8))
    if not two: fan(m, .02, 2.75, zb); gas(m, -1.3, 0.02, zb - .18); gas(m, -.96, 0.02, zb - .18); crate(m, -.45, .02, zb - .2, .5, .3, .34, lin('c23a2a')); crate(m, -.43, .32, zb - .2, .5, .3, .34, lin('3a6ea8'))
    else:
        rows(t, m, 2.125, 52, (3.366, 1.733), (3.65, .879), GREY, ends=5)
        # the sign stands on the porch roof, a little smaller, tied back to the wall; behind it was only brick: lattice and lanterns now
        up_sign = lambda a, b, c: (a * .86, (b - 2.58) * .86 + 3.52, c + .52); move += [('body_3', lambda a, b: abs(a[1] - 2.58) < .01 and abs(b[1] - 3.42) < .01, up_sign), ('sign_1', lambda a, b: a[1] > 2.6, up_sign)]
        for s in (-1, 1): m.box((s * .85 - .025, 3.38, 1.47), (s * .85 + .025, 4.1, 1.51), mul(DARK, .9), 'xXz'); tube(m, [(s * .85, 4.05, 1.49), (s * .85, 4.2, zf)], [.018] * 2, [DARK] * 2, 3); lantern(m, s * 1.62, 3.0, 1.42)
        m.poly([(-1.05, 2.82, zf + .01), (1.05, 2.82, zf + .01), (1.05, 3.24, zf + .01), (-1.05, 3.24, zf + .01)], mul(DARK, .5), (0, 0, 1))
        for i in range(9): q = -1.05 + i * .2625; m.poly([(q - .03, 2.8, zf + .03), (q + .03, 2.8, zf + .03), (q + .03, 3.26, zf + .03), (q - .03, 3.26, zf + .03)], [mul(WOOD, .7)] * 2 + [WOOD] * 2, (0, 0, 1))
        for y in (2.8, 3.02, 3.22): m.poly([(-1.08, y, zf + .035), (1.08, y, zf + .035), (1.08, y + .05, zf + .035), (-1.08, y + .05, zf + .035)], mul(WOOD, .8), (0, 0, 1))
        a, b, c, d = frame(m, -.55, .55, 4.5, 5.4, zb, -1, JADE); q = zb - .025                  # shutters, closed, at the back
        for u, v, k in ((a, 0, 1), (0, b, .8)): m.poly([(u, c, q), (v, c, q), (v, d, q), (u, d, q)], [mul(JADE, k * .6)] * 2 + [mul(JADE, k)] * 2, (0, 0, -1))
        m.box((-.62, 4.44, zb - .13), (.62, 4.5, zb), lin('c9c0aa'), 'xXYyz', lin('8a8270'))
        # upstairs: framed windows with curtains, washing between them
        drop += [('body_3', lambda a, b: a[1] > 4.2 and b[1] < 5.23 and b[2] < 1.03), ('body_3', lambda a, b: a[1] > 4.9 and b[1] < 5.495 and a[2] > 1.3)]; move += [('body_3', lambda a, b: a[1] > 5.49 and b[1] < 5.55, lambda a, b, c: (a, b + .27, c))]
        for q, c in ((-1.0, CREAM), (1.0, lin('d8a05c'))): window(m, q - .47, q + .47, 4.55, 5.5, zf, 1, JADE, c)
        for s in (-1, 1): tube(m, [(s * 1.6, 5.79, 1.34), (s * 1.6, 5.6, zf)], [.016] * 2, [WOOD] * 2, 3)
        Y, Z = 5.79, 1.34; tee(m, -.3, Y, Z, .52, .56, WHITE, INDIGO); trousers(m, .2, Y, Z, .3, .72, lin('3f6896')); towel(m, -1.72, Y, Z, .26, .52, lin('f0c8c8'), RED); tee(m, 1.66, Y, Z, .42, .46, lin('d8553c'), GOLD)
    edit(src, dst, {'body_2': t, 'body_3': m}, drop, move)

def joss_shop(src, dst):
    t, m = Part(), Part(); zf, zb = 1.1974, -2.0026; mid = (zf + zb) / 2; T = lin('6a3a28'); y0, y1 = 3.443, 4.589
    rows(t, m, 2.05, 44, (y0, 1.6223), (y1, mid + .0245), T); rows(t, m, 2.05, 44, (y0, -2.4274), (y1, mid - .0245), T, False); ridge(m, 2.1, y1, mid, lin('c8382c'), GOLD, .08)
    for s in (-1, 1): vent(m, s * 1.8, y1 - .72, mid)
    back_wall(m, 0, zb, -.8, .75, 1.6, y0 - .1, lin('8a3a2c'), WOOD); close(m, 1.8, 3.4, zf, zb, y0, 1.6223, .5593, mul(WOOD, .7))
    # behind the house: the iron drum in which joss paper is burnt, ash and a last sheet on top, and flattened boxes
    x, z = .62, zb - .24; R = lin('8a5a40'); tube(m, [(x, .04, z), (x, .3, z), (x, .32, z), (x, .62, z), (x, .64, z)], [.18, .18, .19, .18, .19], [mul(R, .35), mul(R, .7), mul(R, 1.1), mul(R, .8), mul(R, 1.2)], 9); disc(m, (x, .58, z), .18, 9, lin('3a3634'))
    for a, r, c in ((.4, .3, GOLD), (2.6, .5, lin('e2bc58')), (4.4, .2, lin('b8b0a4'))): e = np.array((x + .07 * math.cos(a), .6, z + .07 * math.sin(a))); m.poly([e + (-.06, r * .1, -.05), e + (.06, 0, -.04), e + (.05, .04, .05), e + (-.05, .03, .06)], c, (0, 1, 0))
    crate(m, 1.2, 0, zb - .18, .5, .34, .3, lin('b08a58')); crate(m, 1.17, .34, zb - .17, .44, .28, .28, lin('c09a66'))
    post = ('body_3', lambda a, b: abs(abs(a[0] + b[0]) / 2 - 1.55) < .02 and b[1] > 2.39 and a[1] < .01 and a[2] > 2.3, lambda x, y, z: (x + math.copysign(.17, x), y, z))
    light = ('body_3', lambda a, b: abs(abs(a[0] + b[0]) / 2 - 1.6) < .02 and b[1] < 1.01 and a[2] > 2.05, lambda x, y, z: (x - math.copysign(.22, x), y, z + .02))
    edit(src, dst, {'body_2': t, 'body_3': m}, [('body_3', lambda a, b: abs(a[1] - 4.49) < .01 and b[0] > 2)], [post, light])

def main():
    src, dst = sys.argv[1], (sys.argv[2:] or [DIR])[0]; os.makedirs(dst, exist_ok=True); P = lambda n: (os.path.join(src, n + '.glb'), os.path.join(dst, n + '.glb'))
    noodle_shop(*P('shop_noodle'), 0); noodle_shop(*P('shop_noodle_2f'), 1); joss_shop(*P('shop_jinzhi'))
if __name__ == '__main__': main()
