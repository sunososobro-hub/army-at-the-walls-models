#!/usr/bin/env python3
"""Flower shops, noodle shops (one and two floors each) and the joss-paper shop of taiwan/lowpoly.  python3 tools/siege/oldstreet.py <folder with the first versions> [output folder]
Low-poly on purpose, no new pictures. Walls, roof, posts, sign, lanterns and cloth awnings are taken over; the flat brown board becomes a real room and the coloured cubes become goods.
Everything is drawn with the middle of the front wall on the ground as origin (z towards the street) and moved into place by shift().
Colours sit on one node per shop (PAINT). In the brick shops that is the palette node: it gets a COLOR_0 (old corners white) and new corners point at the palette's off-white cell."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul, CT
from clothshop import (pieces, surface, ring, shelf, plant, roll, jar, CLEAN, DARK, WOOD, OAK, RED, CREAM, BLACK, BAMBOO, INDIGO, PINK, GOLD, GREEN, TEAL, PLUM, WHITE, SKY, ROSE)

PAPER = (.125, .625)                                          # the palette's off-white cell
STEEL, CLAY, STONE = lin('a9b0b4'), lin('b0603c'), lin('8b8478')
FLAT = ((1, 0, 0), (0, 0, 1))
def shift(m, y, z): m.V = [(v[0], v[1] + y, v[2] + z, *v[3:]) for v in m.V]; return m
def disc(m, c, r, n, col, up=(0, 1, 0), t=0): m.poly(ring(c, r, n, FLAT if up[1] else ((1, 0, 0), (0, 1, 0)), t), col, up)

def save(src, dst, paint, drop, add, move={}):
    """like clothshop.save, for any shop. drop: {node: test(low, high, uv)} pieces that go; add: {node: Part}, corner values (r, g, b), (u, v) or (r, g, b, u, v); paint: the node that carries vertex colour"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(A, ct=None, ty=None, tgt=None, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if ct is None: return len(views) - 1
        acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        name = nd['name']; p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); X = old['POSITION'][0]
        spot = CLEAN if 'COLOR_0' in old else PAPER
        if name == paint and 'COLOR_0' not in old: old['COLOR_0'] = (np.full((len(X), 4), 65535, np.uint16), {'componentType': 5123, 'type': 'VEC4', 'normalized': True})
        if name in drop:
            r = pieces(X, F); keep = np.ones(len(F), bool)
            for c in set(r):
                q = F[r == c].ravel(); uv = tuple(old['TEXCOORD_0'][0][q[0]].round(3)) if 'TEXCOORD_0' in old else (0, 0)
                if drop[name](X[q].min(0), X[q].max(0), uv): keep[r == c] = False
            F = F[keep]
        if name == 'body_1': N = old['NORMAL'][0][F[:, 0]]; F = F[(N[:, 2] < .9) & (abs(N[:, 1]) < .9)]    # the front wall comes back with an opening in room(); floor and loft were never seen
        u, F = np.unique(F, return_inverse=True); F = F.reshape(-1); old = {k: (A[u], a) for k, (A, a) in old.items()}; q = add.get(name)
        if name in move: A, a = old['POSITION']; old['POSITION'] = (np.array([move[name](*v) for v in A], np.float32), a)
        if q and q.V:
            n0 = len(old['POSITION'][0]); C = [v[6:] for v in q.V]; new = {'POSITION': np.array([v[:3] for v in q.V]), 'NORMAL': np.array([v[3:6] for v in q.V])}
            new['TEXCOORD_0'] = np.array([c if len(c) == 2 else c[3:] if len(c) == 5 else spot for c in C]); new['COLOR_0'] = np.array([(1, 1, 1, 1) if len(c) == 2 else (*c[:3], 1) for c in C])
            for k, (A, a) in old.items(): W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; old[k] = (np.vstack([A, W.astype(CT[a['componentType']])]), a)
            F = np.concatenate([F, np.array(q.I) + n0])
        for k, (A, a) in old.items(): at[k] = put(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        X = old['POSITION'][0]; lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = put(F.astype(np.uint16), 5123, 'SCALAR', 34963); tris += len(F) // 3
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

def room(m, src, hx, y1, foot=None, depth=.62):
    """the front wall with an opening (for body_1, already in place) and the inside of the shop (into m, local). foot: (height, Part) puts the outer stone foot back, without its middle"""
    at, lo, hi = surface(src, 'body_1'); w = Part(); yo, zf, X = lo[1], hi[2], hi[0]; zb = -depth; W, S = lin('b08a5c'), lin('6a4a30')
    for a, b, c, d in ((lo[0], -hx, lo[1], hi[1]), (hx, X, lo[1], hi[1]), (-hx, hx, y1 + yo, hi[1])): q = ((a, c), (b, c), (b, d), (a, d)); w.poly([(x, y, zf) for x, y in q], [at(x, y) for x, y in q], (0, 0, 1))
    for s in (-1, 1): m.poly([(s * hx, .06, 0), (s * hx, .06, zb), (s * hx, y1, zb), (s * hx, y1, 0)], [mul(W, .7), mul(W, .4), mul(W, .3), mul(W, .6)], (-s, 0, 0))
    m.poly([(-hx, .06, 0), (hx, .06, 0), (hx, .06, zb), (-hx, .06, zb)], [S, S, mul(S, .45), mul(S, .45)], (0, 1, 0)); m.poly([(-hx, y1, 0), (hx, y1, 0), (hx, y1, zb), (-hx, y1, zb)], [mul(S, .6)] * 2 + [mul(S, .3)] * 2, (0, -1, 0))
    back = Part(); back.poly([(-hx, .06, zb), (hx, .06, zb), (hx, y1, zb), (-hx, y1, zb)], (0, 0), (0, 0, 1)); shift(back, yo, zf)
    if foot:
        t, p = foot; g = (.375, .375); X += .01; z0 = -3.61
        for a, c in ((-X, -hx), (hx, X)): p.box((a, 0, -.01), (c, t, .01), g, 'YZ')
        for s in (-1, 1): p.poly([(s * X, 0, z0), (s * X, 0, .01), (s * X, t, .01), (s * X, t, z0)], g, (s, 0, 0)); p.poly([(s * X, t, z0), (s * X, t, .01), (s * (X - .02), t, .01), (s * (X - .02), t, z0)], g, (0, 1, 0))
        p.box((-X, 0, z0), (X, t, z0 + .01), g, 'zY')
    return w, back, yo, zf

def tag(s, src, x, y, z, r, u, v=(.13, .87)):
    """one character cut out of the shop's own sign picture, standing at (x, y, z); u: the part of the sign's width it fills"""
    at, lo, hi = surface(src, 'sign_1'); X = lambda f: lo[0] + (hi[0] - lo[0]) * f; Y = lambda f: lo[1] + (hi[1] - lo[1]) * f
    s.poly([(x - r, y - r, z), (x + r, y - r, z), (x + r, y + r, z), (x - r, y + r, z)], [at(X(a), Y(b)) for a, b in ((u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1]))], (0, 0, 1))
def banner(m, s, src, x, y0, y1, z, us, w=.28):
    m.box((x - w / 2 - .03, y1, z - .015), (x + w / 2 + .03, y1 + .03, z + .02), DARK, 'xXyYZ'); m.poly([(x - w / 2, y0, z), (x + w / 2, y0, z), (x + w / 2, y1, z), (x - w / 2, y1, z)], [mul(RED, .8)] * 2 + [RED] * 2, (0, 0, 1))
    for i, u in enumerate(us): tag(s, src, x, y1 - (y1 - y0) * (i + .5) / len(us), z + .004, w * .46, u)

# ---------------------------------------------------------------- flowers
def frame(d): d = np.array(d, float); d /= np.linalg.norm(d); u = np.cross((0, 1, 0) if abs(d[1]) < .95 else (1, 0, 0), d); u /= np.linalg.norm(u); return d, u, np.cross(d, u)
def petals(m, c, d, r, n, col, tip, wide=.34, cup=.25, deep=0, back=False, t=0):
    """ring of pointed petals; cup: how far the tips rise, deep: how far the throat sinks"""
    d, u, v = frame(d); c = np.array(c, float)
    for k in range(n):
        a = t + 2 * math.pi * k / n; e = u * math.cos(a) + v * math.sin(a); s = v * math.cos(a) - u * math.sin(a); q = [c - d * r * deep, c + e * r * .6 - s * r * wide + d * r * cup * .6, c + e * r + d * r * cup, c + e * r * .6 + s * r * wide + d * r * cup * .6]
        m.poly(q, [mul(col, .6), col, tip, col], d - e * cup, None)
        if back: m.poly(q, [mul(col, .5), mul(col, .75), mul(tip, .8), mul(col, .75)], e - d * .6)
def eye(m, c, d, r, n, col): d, u, v = frame(d); m.poly(ring(np.array(c, float) + d * r * .35, r, n, (u, v)), col, d)
def rose(m, c, d, r, col, i):
    d, u, v = frame(d); c = np.array(c, float); tube(m, [c - d * r * .7, c + d * r * .1, c + d * r * .8], [r * .3, r, r * .82], [mul(col, .45), mul(col, .8), mul(col, 1.15)], 5, turn=i); m.poly(ring(c + d * r * .8, r * .82, 5, (u, v), i), mul(col, .55), d)
    m.poly(ring(c + d * r * .92, r * .42, 4, (u, v), i + .5), [col, mul(col, .7)] * 2, d)
def daisy(m, c, d, r, col, i): petals(m, c, d, r, 7, col, mul(col, 1.1), .3, .12, t=i); eye(m, c, d, r * .32, 5, GOLD if col != GOLD else lin('a8702c'))
def sunflower(m, c, d, r, col, i): petals(m, c, d, r, 9, col, lin('f7c93a'), .26, .1, t=i); eye(m, c, d, r * .45, 7, lin('4a2c18')); eye(m, np.array(c) + frame(d)[0] * .004, d, r * .24, 5, lin('7a4a22'))
def lily(m, c, d, r, col, i): petals(m, c, d, r, 5, col, mul(col, 1.1), .3, .1, .55, True, i); d, u, v = frame(d); c = np.array(c, float); m.poly([c - d * r * .4 - u * r * .08, c + d * r * .35, c - d * r * .4 + u * r * .08], lin('c87820'), v); m.poly([c - d * r * .4 - u * r * .08, c + d * r * .35, c - d * r * .4 + u * r * .08], lin('c87820'), -v)
def tulip(m, c, d, r, col, i): d = frame(d)[0]; c = np.array(c, float); tube(m, [c - d * r, c - d * r * .2, c + d * r * 1.1], [r * .35, r * .85, r * .5], [mul(col, .6), col, mul(col, 1.3)], 5, (False, True), i)
def pompon(m, c, d, r, col, i): d = frame(d)[0]; c = np.array(c, float); tube(m, [c - d * r * .7, c - d * r * .05, c + d * r * .55, c + d * r * .9], [r * .4, r, r * .8, 0], [mul(col, .5), mul(col, .85), mul(col, 1.1), mul(col, 1.25)], 5, turn=i)
def ball(m, c, r, col, i=0): x, y, z = c; tube(m, [(x, y - r * .6, z), (x, y + r * .2, z), (x, y + r * .95, z)], [r * .75, r, 0], [mul(col, .6), col, mul(col, 1.35)], 5, turn=i)
def spike(m, c, d, r, col, i):
    d = frame(d)[0]; c = np.array(c, float); tube(m, [c + d * r * k for k in (-2.2, -.9, -.8, .5, .6, 2.6)], [r * k for k in (.5, .9, .5, .75, .45, 0)], [mul(col, k) for k in (.55, 1.1, .55, 1.15, .6, 1.3)], 4, turn=i)
KINDS = {'rose': (rose, 7, .046), 'daisy': (daisy, 9, .068), 'sun': (sunflower, 5, .105), 'lily': (lily, 5, .1), 'tulip': (tulip, 8, .042), 'pompon': (pompon, 7, .055), 'spike': (spike, 6, .045)}

def bucket(m, c, col, r=.11, h=.22):
    x, y, z = c; tube(m, [(x, y, z), (x, y + h * .86, z), (x, y + h * .86, z), (x, y + h, z)], [r * .72, r * .95, r * 1.06, r * 1.06], [mul(col, .5), col, mul(col, 1.2), mul(col, 1.2)], 7); disc(m, (x, y + h - .015, z), r * 1.03, 7, mul(DARK, .6))
def bunch(m, c, kind, col, seed, H=.3, R=.13):
    """stems spreading from one point, a leafy collar, flowers turned outwards on a dome. c: rim of the bucket"""
    f, n, r = KINDS[kind]; g = np.random.default_rng(seed); c = np.array(c, float); G = lin('4c8a3c')
    for i in range(n):
        a = i * 2.39996 + seed; q = math.sqrt((i + .2) / n); e = np.array((math.cos(a) * q, 0, math.sin(a) * q)); p = c + e * R + (0, H * (1.05 - .3 * q * q) + g.uniform(-.015, .015), .015); d = e * 1.1 + (0, .75, .55); k = frame(d)[0]
        tube(m, [c + e * .05 - (0, .02, 0), p - k * r * .5], [.006] * 2, [mul(G, .5), G], 3); f(m, p, d, r * g.uniform(.92, 1.1), mul(col, g.uniform(.88, 1.1)), i + seed)
    for i in range(5):                                        # leaves between the stems
        a = i * 1.257 + seed; e = np.array((math.cos(a), 0, math.sin(a))); s = np.array((-e[2], 0, e[0])); b = c + e * .04; t = c + e * (R + .035) + (0, H * g.uniform(.45, .8), 0); mid = (b + t) / 2 + e * .01 + (0, .025, 0); L = mul(G, g.uniform(.7, 1.25))
        for o in (1, -1): m.poly([b, mid - s * .032, t, mid + s * .032], [mul(L, .4), L, mul(L, 1.35), L], e * o + (0, .4 * o, 0))
def snakeplant(m, c, y, h, pot, seed):
    """upright sword leaves with a yellow edge in a glazed pot"""
    x, z = c; g = np.random.default_rng(seed); jar(m, (x, y, z), [(.09, 0), (.15, .12), (.14, .22), (.155, .25)], [mul(pot, .5), pot, mul(pot, .9), mul(pot, 1.2)], 8, mul(DARK, .6)); E = lin('c8c860')
    for i in range(9):
        a = i * 2.4; e = np.array((math.cos(a), 0, math.sin(a))); b = np.array((x, y + .22, z)) + e * .05 * (i % 3); t = b + e * .06 * (1 + i % 3) + (0, h * g.uniform(.65, 1), 0); s = np.array((math.cos(a * 1.7), 0, math.sin(a * 1.7))) * .035; f = np.cross(s, (0, 1, 0)); mid = b * .4 + t * .6; D = lin('2f6a3a')
        for o in (1, -1): m.poly([b - s * .7, b + s * .7, mid + s, t, mid - s], [mul(D, .5), mul(D, .5), E, D, mul(D, 1.5)], f * o)
def ivy(m, c, ytop, seed):
    """hanging basket with trailing shoots"""
    x, y, z = c; g = np.random.default_rng(seed); tube(m, [(x, y, z), (x, y + .1, z), (x, y + .17, z)], [.07, .16, .18], [mul(BAMBOO, .4), mul(BAMBOO, .8), BAMBOO], 7); L = lin('5f9c42')
    for i in range(3): a = i * 2.1 + .5; tube(m, [(x + .17 * math.cos(a), y + .17, z + .17 * math.sin(a)), (x, ytop, z)], [.004] * 2, [DARK] * 2, 3)
    tube(m, [(x, y + .12, z), (x, y + .22, z), (x, y + .32, z)], [.17, .16, 0], [mul(L, .3), mul(L, .5), mul(L, .8)], 6)
    for i in range(28):
        a = i * 2.4; k = (i % 5) / 4; e = np.array((math.cos(a), 0, math.sin(a))); s = np.array((-e[2], 0, e[0])); p = np.array((x, y + .24 - .36 * k * g.uniform(.6, 1.1), z)) + e * (.12 + .1 * min(1, k * 2)); w = .05; n = e + (0, .5, 0); C = mul(L, g.uniform(.65, 1.3)); m.poly([p + (0, .035, 0) - e * .01, p - s * w + (0, .01, 0), p + e * .035 - (0, .06, 0), p + s * w + (0, .01, 0)], [mul(C, .7), C, mul(C, 1.3), C], n)
def bouquet(m, c, col, paper, seed):
    """wrapped bunch lying upright on a shelf: paper cone, ribbon, five roses"""
    x, y, z = c; tube(m, [(x, y, z), (x, y + .13, z), (x, y + .3, z + .03)], [.05, .035, .13], [mul(paper, .7), mul(paper, .8), mul(paper, 1.1)], 7, turn=seed); tube(m, [(x, y + .11, z), (x, y + .15, z)], [.044] * 2, [RED] * 2, 5); disc(m, (x, y + .285, z + .03), .12, 7, lin('2f5a2a'))
    for i in range(5): a = i * 1.2566; ball(m, (x + .07 * math.cos(a) * (i > 0), y + .33, z + .035 + .07 * math.sin(a) * (i > 0)), .05, col, i)

def flower_shop(src, dst, two):
    m, s, foot = Part(), Part(), Part(); wall, back, yo, zf = room(m, src, 1.58, 2.42, (.55, foot)); zb = -.62; zs = zb + .42
    for y in (1.02, 1.6): shelf(m, y, 1.58, zb)
    # on the shelves: vases, wrapped bunches, rolls of wrapping paper
    V = [(WHITE, INDIGO), (TEAL, TEAL), (lin('c8d4dc'), SKY), (CLAY, CLAY), (PLUM, PLUM)]
    for i, x in enumerate((-1.42, -1.17, -.93, .5, .74, .97)): c, b = V[(i + two) % 5]; k = (1, .8, 1.15)[i % 3]; jar(m, (x, 1.6, zs - .15), [(.05 * k, 0), (.1 * k, .1 * k), (.085 * k, .19 * k), (.04 * k, .26 * k), (.06 * k, .31 * k)], [mul(b, .7), c, b, c, mul(c, 1.1)], 7, mul(DARK, .5))
    for i in range(5): roll(m, (-.62 + i * .135, 1.665 + .115 * 0, zb + .08), (-.62 + i * .135, 1.665, zs - .03 + .02 * (i % 2)), .064, (ROSE, GOLD, SKY, CREAM, PLUM, GREEN, RED)[(i + 3 * two) % 7], 7, i)
    for i in range(4): roll(m, (-.55 + i * .135, 1.775, zb + .08), (-.55 + i * .135, 1.775, zs - .04), .064, (CREAM, RED, TEAL, PINK, INDIGO, GOLD)[(i + two) % 6], 7, i)
    for i, x in enumerate((-1.36, -.98, -.18, .22, .6)): bouquet(m, (x, 1.02, zs - .16), (PINK, WHITE, RED, GOLD, ROSE, WHITE)[(i + 2 * two) % 6], (CREAM, SKY, lin('d8b080'), PINK, CREAM, lin('d8b080'))[i], i)
    # three steps of buckets
    A = [('lily', WHITE), ('rose', RED), ('tulip', GOLD), ('spike', lin('8a6ac8')), ('pompon', PINK), ('sun', GOLD), ('rose', PINK), ('sun', GOLD), ('daisy', WHITE), ('pompon', RED), ('lily', PINK), ('spike', ROSE), ('daisy', lin('f0a0c0')), ('tulip', RED), ('rose', WHITE), ('daisy', GOLD), ('tulip', lin('c878c0')), ('rose', lin('f08848'))]
    if two: A = A[9:] + A[:9]
    for r, (y, z) in enumerate(((.88, .354), (.58, .654), (.28, .954))):
        for i in range(6): k, c = A[r * 6 + i]; x = -1 + i * .4; bucket(m, (x, y, z), (STEEL, lin('3f78a8'), STEEL, lin('5a9a88'))[(i * 3 + r) % 4]); bunch(m, (x, y + .2, z), k, c, r * 6 + i + 20 * two, .3 if r else .34)
    # pots along the street
    P = [((-1.62, .36), .34, .15, .22, .24, .4, (PINK, GOLD, WHITE)), ((-1.5, .78), 0, .14, .22, .22, .36, (WHITE,)), ((-.71, 1.47), 0, .14, .22, .23, .36, (ROSE, PINK)), ((.86, 1.41), 0, .17, .26, .26, .46, (RED, ROSE)), ((1.72, .6), 0, .16, .25, .25, .44, (GOLD, WHITE))]; S = (1.36, 1.5)
    if two: P = [((-1.57, .66), 0, .15, .23, .24, .4, (WHITE, PINK)), ((-1.22, 1.3), 0, .19, .3, .28, .5, (PINK, ROSE)), ((.89, 1.46), 0, .17, .28, .26, .46, (GOLD, WHITE)), ((1.62, .36), .34, .15, .22, .24, .4, (RED, WHITE)), ((1.5, .82), 0, .13, .22, .21, .36, (RED, GOLD))]; S = (.11, 1.36)
    for i, (c, y, pr, ph, r, h, cols) in enumerate(P): plant(m, c, y, pr, ph, r, h, i + 3 + 9 * two, cols, (CLAY, lin('9a958a'), CLAY, lin('5a8a94'), CLAY)[(i + two) % 5], 28)
    snakeplant(m, S, 0, .62, lin('e0dccc') if two else lin('3f78a8'), 4); ivy(m, (.54 if two else -1.2, 1.88, .98), 2.42, 2 + two)
    if not two: banner(m, s, src, 1.74, 1.2, 1.78, .155, [(.105, .295)])
    for p in (m, s, foot): shift(p, yo, zf)
    keep = lambda lo, hi, uv: hi[1] > 2.6 or hi[1] - lo[1] > 2.2 or hi[1] < .09 or (uv == (.125, .875) and abs(lo[0]) > 1.1 and hi[0] - lo[0] < .06)
    drop = {'body_2': lambda *a: not keep(*a), 'body_4': lambda *a: True, 'clutter_2': lambda lo, hi, uv: uv != (.375, .625)}; can = Part()
    if not two:                                               # a watering can takes over the node of the old pots
        drop['clutter_1'] = lambda *a: True; b, g = (.125, .125), (.875, .125); x, z = .2, 1.38; tube(can, [(x, 0, z), (x, .2, z), (x, .24, z)], [.12, .11, .07], [b] * 3, 8); disc(can, (x, .235, z), .07, 8, (.375, .625)); tube(can, [(x + .1, .06, z), (x + .3, .27, z + .04)], [.025, .016], [g, g], 5); tube(can, [(x + .3, .27, z + .04), (x + .33, .3, z + .046)], [.02, .045], [g, g], 6, (False, True))
        q = [(x - .1, .08, z), (x - .2, .12, z), (x - .19, .24, z), (x - .06, .3, z), (x + .05, .235, z)]; [tube(can, [a, e], [.012] * 2, [g, g], 4) for a, e in zip(q, q[1:])]; shift(can, yo, zf)
    save(src, dst, 'body_1', drop, {'body_1': join(wall, m), 'body_2': foot, 'body_4': back, 'sign_1': s, 'clutter_1': can})
def join(a, b): n = len(a.V); a.V = a.V + b.V; a.I = a.I + [i + n for i in b.I]; return a

# ---------------------------------------------------------------- tin awning, shared by noodles and joss paper
def awning(m, W, za, ze, ya, ye, n):
    T, rs = lin('a4abb0'), lin('a06a48'); xs = np.linspace(-W, W, 2 * n + 1); g = lambda k: .018 if k % 2 else -.018; sl = np.array((0, ze - za, ya - ye))
    for k in range(2 * n):
        a, b = xs[k], xs[k + 1]; c = [mul(T, (.66, 1.08)[q % 2]) for q in (k, k + 1)]; e = [tuple(np.array(v) * .55 + np.array(rs) * .45) if (k * 7 % 11) < 4 else v for v in c]; Q = [(a, ye + g(k), ze), (b, ye + g(k + 1), ze), (b, ya + g(k + 1), za), (a, ya + g(k), za)]
        m.poly(Q, [e[0], e[1], c[1], c[0]], sl); m.poly([(x, y - .006, z) for x, y, z in Q], mul(T, .4), -sl)
    for z in (za + .3, ze - .06): y = ya + (ye - ya) * (z - za) / (ze - za) - .045; m.box((-W + .04, y - .02, z - .02), (W - .04, y + .02, z + .02), mul(T, .7), 'xXyZz', mul(T, .45))
def stains(W, za, ze, ya, ye, x0, x1, yo, zf):
    """the old rust picture, laid flat on the new awning"""
    def f(x, y, z): t = min(max((z - zf - za) / (ze - za), .03), .97); return (-W + .03) + (x - x0) / (x1 - x0) * 2 * (W - .03), yo + ya + (ye - ya) * t + .021, zf + za + (ze - za) * t
    return f

# ---------------------------------------------------------------- noodles
BROTH, NOODLE, GREENS, EGG = lin('a8682c'), lin('f0d890'), lin('6aa84a'), lin('c88a50')
def bowl(m, c, k, r=.1):
    """bowl of noodle soup: broth, a nest of noodles, half an egg or meat, spring onion"""
    x, y, z = c; tube(m, [(x, y, z), (x, y + r * .8, z)], [r * .45, r], [lin('a83028'), WHITE], 8); q = y + r * .66; disc(m, (x, q, z), r * .9, 8, BROTH if k % 3 else lin('d8b060')); tube(m, [(x, q, z), (x, q + r * .24, z)], [r * .66, r * .3], [mul(NOODLE, .75), NOODLE], 6, (False, True), k)
    disc(m, (x + r * .38, q + r * .2, z + r * .3), r * .27, 6, WHITE); disc(m, (x + r * .38, q + r * .22, z + r * .3), r * .14, 5, lin('e89a28')); a = k * 1.3 + 2.4
    for i in range(2): e = np.array((math.cos(a + i * .9), 0, math.sin(a + i * .9))) * r * .5; m.poly([(x + e[0] - .03, q + .025, z + e[2] - .012), (x + e[0] + .03, q + .03, z + e[2] - .018), (x + e[0] + .02, q + .028, z + e[2] + .022)], (GREENS, lin('8a4a2c'))[i], (0, 1, 0))
def sticks(m, x, y, z):
    tube(m, [(x, y, z), (x, y + .13, z)], [.035, .04], [mul(BAMBOO, .5), BAMBOO], 6); disc(m, (x, y + .12, z), .038, 6, DARK)
    for i in range(5): a = i * 1.3; tube(m, [(x + .015 * math.cos(a), y + .1, z + .015 * math.sin(a)), (x + .035 * math.cos(a), y + .23 + .01 * (i % 2), z + .035 * math.sin(a))], [.005] * 2, [mul(RED, .5), RED], 3)
def stool(m, x, z, col):
    """the plastic stool of every Taiwanese food stall: round seat with a rim, four splayed legs, a brace"""
    h = .42; r = .15; tube(m, [(x, h - .05, z), (x, h, z)], [r * 1.04, r * .97], [mul(col, .75), mul(col, 1.15)], 8, turn=.39); disc(m, (x, h, z), r * .97, 8, col, t=.39); disc(m, (x, h + .003, z), .03, 4, mul(col, .35))
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2; e = np.array((math.cos(a), 0, math.sin(a))); s = np.array((-e[2], 0, e[0])); c = np.array((x, 0, z)); t = c + e * r * .92 + (0, h - .05, 0); b = c + e * r * 1.22; w = .062
        m.poly([b - s * w * .6, b + s * w * .6, t + s * w, t - s * w], [mul(col, .6)] * 2 + [col] * 2, e); m.poly([b - s * w * .6, b + s * w * .6, t + s * w, t - s * w], mul(col, .4), -e)

def noodle_shop(src, dst, two):
    m, s = Part(), Part(); wall, back, yo, zf = room(m, src, 1.58, 2.42); zb = -.62; T1, T2 = lin('dfe8e4'), lin('9cc4bc'); t = .73
    def tiles(x0, x1, z, y0, y1, n, k, out=(0, 0, 1)):
        for i in range(n):
            for j in range(k): a, b = (x0 + (x1 - x0) * (i + e) / n for e in (0, 1)); c, d = (y0 + (y1 - y0) * (j + e) / k for e in (0, 1)); q = (T1, T2)[(i + j) % 2]; q = mul(q, .7 + .3 * (j + 1) / k); m.poly([(a, c, z), (b, c, z), (b, d, z), (a, d, z)] if out[2] else [(z, c, a), (z, c, b), (z, d, b), (z, d, a)], q, out)
    # the stove: tiled block, soup pot with two noodle strainers, small pot of braising sauce
    x0, x1, z0, z1 = -1.85, -1.0, .2, .78; tiles(x0, x1, z1, .06, .8, 4, 3); tiles(z0, z1, x1, .06, .8, 2, 2, (1, 0, 0)); tiles(z0, z1, x0, .06, .8, 2, 2, (-1, 0, 0)); m.box((x0 - .02, .8, z0), (x1 + .02, .85, z1 + .02), STEEL, 'xXYZ', mul(STEEL, .6)); m.box((x0 + .02, 0, z0), (x1 - .02, .06, z1 - .02), DARK, 'xXZ')
    px, pz = -1.58, .48; jar(m, (px, .85, pz), [(.22, 0), (.225, .27), (.245, .28), (.245, .3)], [mul(STEEL, .45), mul(STEEL, 1.05), STEEL, mul(STEEL, 1.3)], 10); disc(m, (px, 1.12, pz), .235, 10, lin('d8c088'))
    for i, (dx, dz) in enumerate(((.08, .06), (-.09, .02))[two:]): x, z = px + dx, pz + dz; tube(m, [(x, 1.1, z), (x, 1.2, z)], [.06, .085], [mul(BAMBOO, .5), BAMBOO], 6); disc(m, (x, 1.17, z), .08, 6, NOODLE); tube(m, [(x + .02, 1.18, z + .07), (x + .06 * (1 - 2 * i), 1.3, z + .3)], [.01] * 2, [WOOD, OAK], 4, (False, True))
    qx, qz = -1.17, .52; jar(m, (qx, .85, qz), [(.13, 0), (.135, .15), (.15, .16)], [mul(STEEL, .4), STEEL, mul(STEEL, 1.2)], 8); disc(m, (qx, .985, qz), .135, 8, lin('5a2c14')); tube(m, [(qx + .03, .98, qz), (qx + .12, 1.2, qz + .1)], [.012] * 2, [STEEL] * 2, 4)
    for i in range(3): a = i * 2.1; ball(m, (qx + .06 * math.cos(a), .99, qz + .06 * math.sin(a)), .036, EGG, i)
    # counter in the opening with the glass cabinet of side dishes (no glass: only frame and shelves), a tray of fresh noodles
    a, b, cz = -.72, 1.02, .05; tiles(a, b, cz, .12, .82, 7, 3); m.box((a - .02, .82, -.34), (b + .02, .86, cz + .03), STEEL, 'xXYZ', mul(STEEL, .6)); c0, c1, h0, h1 = -.66, .2, .86, 1.36; F = mul(lin('4f8a7a'), 1)
    for x in (c0, c1 - .03):
        for z in (-.27, .02): m.box((x, h0, z), (x + .03, h1, z + .03), F, 'xXZ', mul(F, .7))
    m.box((c0 - .02, h1, -.29), (c1 + .02, h1 + .035, .07), F, 'xXYZy', mul(F, .7)); m.box((c0, 1.09, -.26), (c1, 1.105, .04), mul(STEEL, 1.1), 'YZ')
    for r, y in enumerate((h0 + .002, 1.107)):
        for i in range(3):
            x = c0 + .165 + i * .265; m.box((x - .12, y, -.2), (x + .12, y + .022, .02), WHITE, 'xXYZ', mul(WHITE, .7)); k = r * 3 + i; q = y + .022
            if k in (0, 4): [ball(m, (x - .07 + .07 * (e % 3), q + .022, -.03 - .08 * (e // 3)), .036, (EGG, lin('8a4a28'))[k // 4], e) for e in range(5)]                      # braised eggs, meatballs
            elif k in (1, 5): [m.box((x - .1 + .072 * (e % 3), q, -.17 + .085 * (e // 3)), (x - .04 + .072 * (e % 3), q + .045, -.1 + .085 * (e // 3)), (lin('b87838'), lin('e8d8b0'))[k // 5], 'XYZ', lin('7a4a20')) for e in range(6)]     # dried tofu, fish cake
            else: tube(m, [(x, q, -.08), (x, q + .05, -.08), (x, q + .075, -.08)], [.1, .08, 0], [mul(c, .6) if (c := (lin('3a5a2c'), GREENS)[k // 3]) else c, c, mul(c, 1.4)], 7, turn=k)          # seaweed, greens
    m.box((.32, .86, -.26), (.94, .9, .0), WOOD, 'xXYZ', mul(WOOD, .6))
    for i in range(6 - 3 * two): x, z = .42 + .2 * (i % 3), -.065 - .125 * (i // 3); tube(m, [(x, .9, z), (x, .945, z), (x, .965, z)], [.085, .065, .0], [mul(NOODLE, .55), NOODLE, mul(NOODLE, .8)], 6, turn=i)
    # back wall: bowls on a shelf, sauce bottles, the menu on paper strips
    shelf(m, 1.34, 1.58, zb, .3)
    for i, (x, n) in enumerate(((-1.1, 4), (-.85, 3), (.02, 3), (.95, 4))[two:]):
        for k in range(n): y = 1.34 + k * .038; tube(m, [(x, y, zb + .17), (x, y + .06, zb + .17)], [.06, .1], [INDIGO if i % 2 else RED, WHITE], 7)
    for i, x in enumerate((-.6, -.46, .5, .64)[:4 - two]): c = (lin('4a2418'), RED, lin('c8a040'))[i % 3]; tube(m, [(x, 1.34, zb + .18), (x, 1.47, zb + .18), (x, 1.52, zb + .18), (x, 1.58, zb + .18)], [.042, .042, .016, .016], [mul(c, .6), c, c, (RED, WHITE, BLACK)[i % 3]], 5, (False, True)); m.poly([(x - .025, 1.39, zb + .224), (x + .025, 1.39, zb + .224), (x + .025, 1.44, zb + .224), (x - .025, 1.44, zb + .224)], CREAM, (0, 0, 1))
    for i in range(8 - 2 * two):
        x = -1.2 + i * .3 + .3 * two; q = zb + .006; c = (CREAM, lin('e8b0a0'))[i % 3 == 1]; m.poly([(x - .07, 1.64, q), (x + .07, 1.64, q), (x + .07, 1.97, q), (x - .07, 1.97, q)], c, (0, 0, 1))
        for k in range(3 + i % 2 * (not two)): y = 1.93 - k * .062; m.poly([(x - .032, y - .04, q + .003), (x + .03, y - .045, q + .003), (x + .034, y, q + .003), (x - .028, y - .004, q + .003)], BLACK, (0, 0, 1))
        m.poly([(x - .035, 1.655, q + .003), (x + .035, 1.655, q + .003), (x + .03, 1.69, q + .003), (x - .03, 1.69, q + .003)], RED, (0, 0, 1))
    # tables, stools, gas bottle, plant
    B, S, C = (((-.945, 1.5), (-.62, 1.78), (.6, 1.6), (.95, 1.9)), ((-1.4, 1.65, 0), (-.92, 1.14, 0), (-.3, 1.7, 0), (1.34, 1.79, 0), (.24, 1.78, 1), (.79, 1.25, 1), (.82, 2.29, 1)), ((-.875, 1.68), (.8, 1.78))) if not two else (((-1.08, 1.7), (-.7, 1.9), (1.08, 1.56)), ((-1.45, 1.87, 0), (-.96, 1.36, 1), (-.36, 1.88, 1), (.39, 1.67, 1), (.92, 1.2, 1), (1.51, 1.68, 1)), ((-.92, 1.83), (.925, 1.69)))
    for i, (x, z) in enumerate(B): bowl(m, (x, t, z), i)
    for x, z in C: sticks(m, x, t, z); tube(m, [(x + .13, t, z + .04), (x + .13, t + .07, z + .04), (x + .13, t + .11, z + .04)], [.03, .03, .012], [mul(RED, .6), RED, WHITE], 5, (False, True))
    for x, z, k in S: stool(m, x, z, (lin('2f6fb0'), lin('d0342c'))[k])
    g = lin('7f9a90'); tube(m, [(-2.03, 0, .42), (-2.03, .06, .42), (-2.03, .5, .42), (-2.03, .6, .42), (-2.03, .66, .42)], [.13, .15, .15, .06, .06], [mul(g, .4), mul(g, .8), g, mul(g, 1.2), DARK], 8 - 2 * two, (False, True))
    plant(m, (1.62, .5) if not two else (1.62, .38), 0 if not two else .69, .16, .25 if not two else .2, .26, .44, 5, (GOLD, ROSE), CLAY if two else STONE, 26 - 6 * two)
    # the big bowl on the roof, the shop's mark: noodles heaped up, an egg and greens; the old chopsticks stay
    x, y, z = (-1.4, 6.7, -.2035) if two else (1.4, 3.9, -.2005); tube(m, [(x, y + h, z) for h in (-.22, -.13, 0, 0, .05, .05, .085)], [.17, .33, .418, .43, .432, .42, .425], [mul(WHITE, .6), mul(WHITE, .85), WHITE, INDIGO, INDIGO, WHITE, WHITE], 10)
    tube(m, [(x, y + .07, z), (x, y + .17, z), (x, y + .225, z)], [.4, .25, 0], [mul(NOODLE, .7), NOODLE, mul(NOODLE, 1.1)], 9); d = (.0, .8, .75); o = np.array((x - .1, y + .175, z + .245)); eye(m, o, d, .1, 7, WHITE); eye(m, o + np.array(d) * .008, d, .055, 6, lin('e89a28'))
    # door curtain: shorter, one character of the shop's name on each piece
    for i in range(4): tag(s, src, -1.125 + i * .75, 2.17, .21, .13, ((.075, .235), (.247, .407), (.417, .573), (.577, .737))[i], (.12, .88))
    y0 = 1.72; up = lambda y: 1.88 + yo if abs(y - 1.72) < .02 else y; mv = {}
    if two: mv['body_6'] = lambda x, y, z: (x, up(y), z)
    else:
        W, za, ze, ya, ye = 2.0, .15, 1.24, 2.63, 2.41; awning(m, W, za, ze, ya, ye, 20); mv['body_5'] = lambda x, y, z: (x + .42, y, z + .1); mv['body_7'] = lambda x, y, z: (x, up(y), z); mv['body_6'] = stains(W, za, ze, ya, ye, -1.8492, 2.2505, yo, zf)
    for p in (m, s): shift(p, yo, zf)
    def keep(lo, hi, uv): return not (uv == (.875, .125) and hi[2] - lo[2] > 1 or lo[1] > 3 and .8 < hi[0] - lo[0] < .9 and hi[2] - lo[2] > .8) and (hi[1] > 2.6 or hi[1] - lo[1] > 2.2 or hi[1] < .09)
    save(src, dst, 'body_3', {'body_3': lambda *a: not keep(*a), 'body_4': lambda *a: True, 'clutter_2': lambda lo, hi, uv: not (uv == (.125, .875) and hi[1] - lo[1] > .65), 'body_5': lambda lo, hi, uv: hi[1] < .4 and lo[0] < 0}, {'body_1': wall, 'body_3': m, 'body_4': back, 'sign_1': s}, mv)

# ---------------------------------------------------------------- joss paper
LEAF, FOIL, STRAW, INCENSE = lin('e2bc58'), lin('f4cc3c'), lin('d8b070'), lin('9a7440')
def bundle(m, x, y, z, w, h, d, k, top=False):
    """one tied stack of joss paper: loose paper edges in two tones, red string, and on the uppermost the gold leaf with its red stamp. x, z: middle"""
    a, b, f, g = x - w / 2, x + w / 2, z + d / 2, z - d / 2; c = mul(LEAF, (1, .9, 1.08)[k % 3]); e = .006 * ((k * 5) % 3 - 1)
    for i in range(2): y0, y1 = y + h * i / 2, y + h * (i + 1) / 2; o = e if i else 0; q = mul(c, .62), mul(c, 1.02); m.poly([(a + o, y0, f), (b + o, y0, f), (b + o, y1, f), (a + o, y1, f)], [q[0]] * 2 + [q[1]] * 2, (0, 0, 1))
    for s, X in ((-1, a), (1, b)): m.poly([(X, y, g), (X, y, f), (X, y + h, f), (X, y + h, g)], [mul(c, .5)] * 2 + [mul(c, .85)] * 2, (s, 0, 0))
    m.poly([(a, y + h, f), (b, y + h, f), (b, y + h, g), (a, y + h, g)], mul(c, 1.15), (0, 1, 0)); r = .011; m.poly([(x - r, y, f + .008), (x + r, y, f + .008), (x + r, y + h, f + .008), (x - r, y + h, f + .008)], RED, (0, 0, 1))
    if top:
        q = lambda u, v, t, col: m.poly([(x - u, y + h + t, z + v), (x + u, y + h + t, z + v), (x + u, y + h + t, z - v), (x - u, y + h + t, z - v)], col, (0, 1, 0)); q(w * .33, d * .33, .003, [FOIL, mul(FOIL, 1.3)] * 2); q(w * .12, d * .14, .006, RED); q(r, d / 2 + .008, .008, RED)
def incense(m, a, b, r, k, lab=None):
    """incense: a bundle in coloured paper with the brown ends showing (lab), or loose sticks with red feet"""
    a, b = np.array(a, float), np.array(b, float); p = lambda t: a + (b - a) * t; 
    if lab: tube(m, [a, b], [r] * 2, [mul(lab, .7), lab], 6, turn=k); d = (b - a) / np.linalg.norm(b - a); disc(m, b + d * .002, r, 6, [INCENSE, mul(INCENSE, .7)] * 3, (0, 0, 1), k)
    else: tube(m, [a, p(.38), p(.38), b], [r * .8, r * .8, r, r], [mul(RED, .6), RED, mul(INCENSE, .7), INCENSE], 4, (False, True), k)
def coil(m, c, r, h, rings=4):
    """hanging incense coil: a cone of thin rings under a red string"""
    x, y, z = c; tube(m, [(x, y, z), (x, y + .2, z)], [.004] * 2, [RED] * 2, 3)
    for i in range(rings):
        t = (i + 1) / rings; R, Y = r * t, y - h * t; w = .022; C = mul(lin('a8702e'), (.85, 1.1)[i % 2]); n = 8; P = [[(x + (R + o) * math.sin(2 * math.pi * q / n), Y + v, z + (R + o) * math.cos(2 * math.pi * q / n)) for q in range(n + 1)] for o, v in ((0, 0), (-w, .02))]
        for q in range(n): e = np.array((math.sin(2 * math.pi * (q + .5) / n), 0, math.cos(2 * math.pi * (q + .5) / n))); a, b, c0, d = P[0][q], P[0][q + 1], P[1][q + 1], P[1][q]; m.poly([a, b, c0, d], [mul(C, .8), mul(C, .8), mul(C, 1.3), mul(C, 1.3)], e + (0, .5, 0)); m.poly([a, b, c0, d], mul(C, .5), -e - (0, .5, 0))
def candle(m, x, y, z, r, h, n=8):
    """red candle with a gold band and a flame"""
    tube(m, [(x, y, z), (x, y + h, z)], [r * .9, r * 1.08], [mul(RED, .65), mul(RED, 1.1)], n, (False, True)); tube(m, [(x, y + h * .35, z), (x, y + h * .65, z)], [r * 1.06, r * 1.1], [mul(FOIL, .8), FOIL], n); f = r * .42; tube(m, [(x, y + h, z), (x, y + h + f * 1.4, z), (x, y + h + f * 4, z)], [f * .4, f, 0], [lin('f08020'), lin('ffd040'), lin('fff0a0')], 5)
def lotus(m, x, y, z, r):
    """folded paper lotus, yellow and red"""
    petals(m, (x, y + r * .15, z), (0, 1, .5), r, 7, RED, ROSE, .36, .45); petals(m, (x, y + r * .3, z), (0, 1, .5), r * .68, 6, FOIL, lin('fff0a0'), .36, .8, t=.4)

def joss_shop(src, dst):
    m, s = Part(), Part(); hx = 1.38; wall, back, yo, zf = room(m, src, hx, 2.4); zb = -.62; zs = zb + .4
    for y in (.95, 1.42, 1.86): shelf(m, y, hx, zb, .4)
    # shelves, bottom to top: boxed incense and bundles, candles in pairs, lotus and stacks of paper
    for i in range(6): incense(m, (-.8 + i * .11, 1.0, zb + .06), (-.8 + i * .11, 1.0, zs - .02 + .02 * (i % 2)), .048, i, (RED, WHITE)[i % 2])
    for i in range(5): incense(m, (-.745 + i * .11, 1.085, zb + .06), (-.745 + i * .11, 1.085, zs - .03), .048, i, (GOLD, RED)[i % 2])
    for i in range(4): x = .02 + i * .33; c = (RED, GOLD, lin('b83a6a'), RED)[i]; [m.box((x + e * .014, .95 + e * .085, zb + .1), (x + .27 + e * .014, 1.03 + e * .085, zs - .03 + e * .008), mul(c, 1 - .15 * e), 'xXYZ', mul(c, .6)) for e in range(3)]; m.poly([(x + .09, .965, zs - .013 - .012), (x + .19, .965, zs - .025), (x + .19, 1.02, zs - .025), (x + .09, 1.02, zs - .025)], CREAM, (0, 0, 1))
    for i, x in enumerate((-.78, -.62, -.4, -.24, .5, .66, .9, 1.06)): candle(m, x, 1.42, zs - .12, .045, .2 + .05 * (i // 2 % 2), 5)
    for i, x in enumerate((-.02, .24)): lotus(m, x, 1.45, zs - .13, .13)
    for i, x in enumerate((-.75, -.3, .15, .6, 1.05)):
        for k in range(2): bundle(m, x, 1.86 + k * .095, zb + .24, .34, .092, .26, i + k)
    # the table: tied stacks of gold paper, a tray of paper ingots
    t = .63
    for i, (x, n) in enumerate(((-.77, 5), (-.36, 4), (.05, 3))):
        for k in range(n): bundle(m, x + .008 * ((k * 7 + i) % 3), t + k * .105, .49 + .008 * (k % 2), .37, .1, .3, i + k, k == n - 1)
    jar(m, (.62, t, .5), [(.13, 0), (.24, .1), (.25, .12)], [mul(BAMBOO, .5), BAMBOO, mul(BAMBOO, 1.2)], 9, mul(FOIL, .5))
    for i in range(7): a = i * 2.4; q = .17 * math.sqrt(i / 7); x, z = .62 + q * math.cos(a), .5 + q * math.sin(a); y = t + .2 - q * .5; d = np.array((math.cos(i * 1.9), 0, math.sin(i * 1.9))) * .075; o = np.array((-d[2], 0, d[0])) * .5; p = np.array((x, y, z)); up = np.array((0, .05, 0)); m.poly([p - d + up, p - o - up * .6, p + d + up], [FOIL, mul(FOIL, .5), FOIL], -o + up); m.poly([p - d + up, p + o - up * .6, p + d + up], [FOIL, mul(FOIL, .5), FOIL], o + up); ball(m, p + up * .4, .035, FOIL, i)
    # incense jar in front, big candles on their stones, paper stacked on the ground, coils under the awning
    jar(m, (-.16, 0, 1.0), [(.11, 0), (.17, .1), (.17, .24), (.13, .32), (.16, .36)], [mul(TEAL, .5), TEAL, mul(TEAL, 1.2), TEAL, mul(TEAL, 1.3)], 9, mul(DARK, .5))
    for i in range(13): a = i * 2.4; q = .13 * math.sqrt((i + .3) / 13); incense(m, (-.16 + q * .7 * math.cos(a), .3, 1.0 + q * .7 * math.sin(a)), (-.16 + q * 1.35 * math.cos(a), .84 + .035 * (i * 5 % 4), 1.0 + q * 1.35 * math.sin(a)), .011, i)
    for x in (-1.6, 1.6): candle(m, x, .3, 1.053, .075, .56); tube(m, [(x, .3, 1.053), (x, .33, 1.053)], [.11, .09], [mul(FOIL, .6), FOIL], 8, (False, True))
    for i, (x, z, n) in enumerate(((1.4, .35, 5), (1.38, .68, 3))):
        for k in range(n): bundle(m, x + .008 * (k % 3), k * .115, z, .38, .11, .29, i + k + 1, k == n - 1)
    coil(m, (-.55, 2.14, .75), .2, .26); coil(m, (.55, 2.14, .75), .2, .26); banner(m, s, src, 1.54, 1.12, 1.88, .15, [(.09, .295), (.295, .5)], .26)
    W, za, ze, ya, ye = 1.8, .15, 1.24, 2.63, 2.41; awning(m, W, za, ze, ya, ye, 15)
    for p in (m, s): shift(p, yo, zf)
    def keep(lo, hi, uv): return not (uv == (.875, .125) and hi[2] - lo[2] > 1) and (hi[1] > 2.6 or hi[1] - lo[1] > 2.2 or (hi[1] < .09 and uv == (.125, .875)) or uv == (.375, .375))
    save(src, dst, 'body_3', {'body_3': lambda *a: not keep(*a), 'body_4': lambda *a: True, 'clutter_2': lambda lo, hi, uv: uv not in ((.375, .625), (.125, .875))}, {'body_1': wall, 'body_3': m, 'body_4': back, 'sign_1': s}, {'body_6': stains(W, za, ze, ya, ye, -1.6492, 1.8492, yo, zf)})

def main():
    src, dst = sys.argv[1], (sys.argv[2:] or [DIR])[0]; os.makedirs(dst, exist_ok=True); P = lambda n: (os.path.join(src, n + '.glb'), os.path.join(dst, n + '.glb'))
    flower_shop(*P('shop_flower'), 0); flower_shop(*P('shop_flower_2f'), 1); noodle_shop(*P('shop_noodle'), 0); noodle_shop(*P('shop_noodle_2f'), 1); joss_shop(*P('shop_jinzhi'))

if __name__ == '__main__': main()
