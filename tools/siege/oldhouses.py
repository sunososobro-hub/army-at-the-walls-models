#!/usr/bin/env python3
"""The house itself (roof, side walls, back wall) of the pastry, tea, cloth and brush shops of taiwan/lowpoly.  python3 tools/siege/oldhouses.py <folder with the versions before #261> [output folder]
The goods in front come from teashop.py and clothshop.py and stay as they are: everything here is added to the finished files, so run it after those two.
Low-poly on purpose, no new pictures. Tile rows go into body_3 (they use its tile picture), everything else into body_1 (vertex colour on a clean spot of the plaster picture).
A wall is drawn flat, x to the right, y up, z out of the wall, and turned into place by on()."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul, CT
from clothshop import pieces, ring, CLEAN, WOOD, OAK, RED, CREAM, BAMBOO, INDIGO, GOLD, WHITE

STEEL, BRICK, GREY, GLASS, GAP, RUST, LIME = lin('a9b0b4'), lin('a8563a'), lin('8b8478'), lin('4a6268'), lin('17120e'), lin('7d4a30'), lin('cfc7b2')
XY = ((1, 0, 0), (0, 1, 0))

def on(m, t, turn, at):
    """add the flat drawing t to m, turned by quarter turns around the y axis: 1 = right side wall, 2 = back, 3 = left"""
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][turn]; r = lambda x, y, z: (c * x + s * z, y, c * z - s * x); n = len(m.V)
    for v in t.V: p = r(*v[:3]); m.V.append((p[0] + at[0], p[1] + at[1], p[2] + at[2], *r(*v[3:6]), *v[6:]))
    m.I += [i + n for i in t.I]

def shape(src):
    """measures of one shop: half width, wall bottom, wall top, back and front wall, and the roof's two lines"""
    j, B = load(src); got = {}
    for nd in j['nodes']:
        if nd.get('name') not in ('body_1', 'body_2', 'body_3'): continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; X = raw(j, B, p['attributes']['POSITION']); F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); r = pieces(X, F)
        for c in set(r):
            q = X[F[r == c].ravel()]; lo, hi = q.min(0), q.max(0)
            if hi[0] - lo[0] < 3.7: continue
            if nd['name'] == 'body_3' and lo[2] > -1: got['roof'] = q
            if nd['name'] == 'body_2' and hi[1] < 1: got['foot'] = (lo, hi)
            if nd['name'] == 'body_2' and lo[1] > 4: got['ridge'] = (lo, hi)
    q = got['roof']; lo, hi = got['foot']; top = q[q[:, 2] > q[:, 2].max() - .06]; g = {'y': lo[1], 'foot': hi[1], 'w': hi[0] - .01, 'zb': lo[2] + .01, 'zf': hi[2] - .01, 'rx': q[:, 0].max(), 'ridge': got['ridge']}
    g['zm'] = (got['ridge'][0][2] + got['ridge'][1][2]) / 2; g['ye'], g['ze'] = top[:, 1].max(), top[:, 2].max()          # upper edge of the front eave
    up = q[q[:, 1] > q[:, 1].max() - .01]; g['yr'], g['zr'] = up[0][1], up[:, 2].max(); return g

def roof_line(g, d):
    """height of the roof's upper skin at distance d from the ridge"""
    k = (g['yr'] - g['ye']) / (g['ze'] - g['zr']); return g['yr'] - k * (d - (g['zr'] - g['zm']))

def tiles(g, t, m, cap):
    """rows of round tiles on both slopes (t: position, normal, picture place), and an end disc on each at the eave (m)"""
    D = g['ze'] - g['zm']; cols, wide = 52, 2 * g['rx'] / 52; h, n, step = .05, 17, 3
    for s in (-1, 1):
        k = (g['yr'] - g['ye']) / (g['ze'] - g['zr']); nx = np.array([0, 1, s * k]) / math.hypot(1, k); d0, d1 = .1, D + .012; k6 = 6 if s > 0 else 5
        for i in range(n):
            c = i * step + 2; x = -g['rx'] + (c + .5) * wide; w = wide * .62; e = lambda dx, up, d: tuple(np.array([x + dx, roof_line(g, d) - .004, g['zm'] + s * d]) + nx * up); U = lambda f: ((c + f) / cols)
            prof = [(-w, 0, .02), (-w * .45, h, .4), (w * .45, h, .6), (w, 0, .98)]
            for (a, ha, ua), (b, hb, ub) in zip(prof, prof[1:]):
                o = nx * 1.0 + np.array([(a + b) * 9, 0, 0]); t.poly([e(a, ha, d0), e(b, hb, d0), e(b, hb, d1), e(a, ha, d1)], [(U(ua), 0), (U(ub), 0), (U(ub), 1), (U(ua), 1)], o)
            y, z = roof_line(g, d1), g['zm'] + s * (d1 + .004); m.poly([(x + .058 * math.cos(a), y - .004 + .058 * math.sin(a), z) for a in (math.pi / 2 + 2 * math.pi / k6 * q for q in range(k6))], mul(cap, (1, .86, 1.12)[i % 3]), (0, 0, s))
            x2 = x + wide * step / 2
            if s > 0 and i < n - 1: m.poly([(x2 - .066, y - .03, z), (x2 + .066, y - .03, z), (x2, y - .1, z)], mul(cap, .72), (0, 0, s))
    return D

def ridge(g, m, col, line):
    """stepped ridge with a pale line and both ends turned up, inside the old outer box"""
    lo, hi = g['ridge']; X, y, z = hi[0], g['yr'] - .06, g['zm']; xs = [-X, -X + .16, -X + .42, X - .42, X - .16, X]; up = [.13, .05, 0, 0, .05, .13]
    for y0, y1, w, c in ((0, .075, .13, col), (.075, .125, .085, line), (.125, .2, .11, col)):
        for i in range(5):
            a, b, p, q = xs[i], xs[i + 1], up[i], up[i + 1]
            for s in (-1, 1): m.poly([(a, y + y0 + p * (y0 > 0), z + s * w), (b, y + y0 + q * (y0 > 0), z + s * w), (b, y + y1 + q, z + s * w), (a, y + y1 + p, z + s * w)], [mul(c, .7)] * 2 + [c] * 2, (0, 0, s))
            if y0 > .1: m.poly([(a, y + y1 + p, z - w), (b, y + y1 + q, z - w), (b, y + y1 + q, z + w), (a, y + y1 + p, z + w)], mul(c, 1.25), (0, 1, 0))
            if y0 > .1 and i in (0, 4): m.poly([(a, y + y0 + p, z - w), (b, y + y0 + q, z - w), (b, y + y0 + q, z + w), (a, y + y0 + p, z + w)], mul(c, .5), (0, -1, 0))
        for s in (-1, 1): m.poly([(s * X, y + y0 + .13 * (y0 > 0), z - w), (s * X, y + y0 + .13 * (y0 > 0), z + w), (s * X, y + y1 + .13, z + w), (s * X, y + y1 + .13, z - w)], c, (s, 0, 0))

def gable(g, m, col):
    """boards under the roof's side edges, and the pale band along the wall"""
    D = g['ze'] - g['zm'] - .03; W = g['w']
    for sx in (-1, 1):
        for s in (-1, 1):
            q = lambda X, d, dy: (sx * X, roof_line(g, d) - dy, g['zm'] + s * d); a, b = g['rx'] - .012, g['rx'] - .05
            m.poly([q(a, 0, .07), q(a, D, .07), q(a, D, .21), q(a, 0, .23)], [col, col, mul(col, .7), mul(col, .7)], (sx, 0, 0)); m.poly([q(b, 0, .07), q(b, D, .07), q(b, D, .21), q(b, 0, .23)], mul(col, .4), (-sx, 0, 0)); m.poly([q(a, 0, .23), q(a, D, .21), q(b, D, .21), q(b, 0, .23)], mul(col, .5), (0, -1, 0))
            m.poly([q(a, D, .07), q(a, D, .21), q(b, D, .21), q(b, D, .07)], col, (0, 0, s))
        x0, x1 = sorted((sx * W, sx * (W + .035))); y = roof_line(g, g['zf'] - g['zm']) - .24; m.box((x0, y - .07, g['zb'] - .035), (x1, y, g['zf']), LIME, ('X' if sx > 0 else 'x') + 'yY', mul(LIME, .6))
        t = Part(); vent(t, 0, 0, .21); on(m, t, 1 if sx > 0 else 3, (sx * W, g['yr'] - .78, g['zm']))
    y = roof_line(g, g['zf'] - g['zm']) - .24; m.box((-W, y - .07, g['zb'] - .035), (W, y, g['zb']), LIME, 'zyY', mul(LIME, .6))

def vent(t, x, y, r):
    """round air hole of the gable with a plum-blossom grille"""
    a, b, c = ring((x, y, .002), r * 1.25, 8, XY, math.pi / 8), ring((x, y, .03), r, 8, XY, math.pi / 8), ring((x, y, .004), r, 8, XY, math.pi / 8); t.poly(c, GAP, (0, 0, 1))
    for i in range(8):
        k = (i + 1) % 8; up = LIME if 0 < a[i][1] + a[k][1] - 2 * y else mul(LIME, .85); t.poly([a[i], a[k], b[k], b[i]], up, (0, 0, 1))
    for i in range(4): f = math.pi / 4 * i; u, v = np.array([math.cos(f), math.sin(f), 0]), np.array([-math.sin(f), math.cos(f), 0]) * .014; o = np.array([x, y, .016]); t.poly([o - u * r - v, o + u * r - v, o + u * r + v, o - u * r + v], mul(LIME, .75), (0, 0, 1))
    t.poly(ring((x, y, .02), r * .36, 6, XY), LIME, (0, 0, 1))

def frame(t, x0, x1, y0, y1, w, d, col):
    for a, b, c, e, f in ((x0 - w, x0, y0 - w, y1 + w, 'xXZ'), (x1, x1 + w, y0 - w, y1 + w, 'xXZ'), (x0, x1, y1, y1 + w, 'yYZ'), (x0, x1, y0 - w, y0, 'yYZ')): t.box((a, c, 0), (b, e, d), col, f, mul(col, .75))

def window(t, x, y, w, h, col, kind):
    """kind: bars (iron bars), panes (four panes), shut (two plank shutters thrown open)"""
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y, y + h; t.poly([(x0, y0, .006), (x1, y0, .006), (x1, y1, .006), (x0, y1, .006)], [mul(GLASS, .35), mul(GLASS, .35), GLASS, mul(GLASS, 1.5)], (0, 0, 1)); frame(t, x0, x1, y0, y1, .05, .05, col); t.box((x0 - .1, y0 - .1, 0), (x1 + .1, y0 - .05, .1), LIME, 'xXyYZ', mul(LIME, .6))
    t.box((x - .018, y0, .006), (x + .018, y1, .035), col, 'xXZ')
    if kind != 'bars': t.box((x0, y + h * .55, .006), (x1, y + h * .55 + .03, .032), col, 'yYZ')
    if kind == 'bars':
        for i in range(5): X = x0 + w * (i + .5) / 5; t.box((X - .009, y0 - .02, .07), (X + .009, y1 + .02, .085), RUST, 'xZ')
        for Y in (y0 + h * .2, y0 + h * .8): t.box((x0 - .03, Y - .01, .055), (x1 + .03, Y + .01, .07), RUST, 'YZ')
    if kind == 'shut':
        for s in (-1, 1):
            a = x0 - .05 if s < 0 else x1 + .05; b = a + s * w * .5; p, q = min(a, b), max(a, b); t.box((p, y0 - .03, .02), (q, y1 + .03, .055), col, 'xXyYZ', mul(col, .75))
            for Y in (y0 + h * .15, y0 + h * .78): t.box((p + .02, Y, .055), (q - .02, Y + .045, .075), mul(col, .7), 'yYZ')

def door(t, x, y, col, awn):
    """plank back door with step, handle and a small tin roof on two struts"""
    w, h = .8, 1.95; x0, x1 = x - w / 2, x + w / 2; frame(t, x0, x1, y + .12, y + h, .07, .06, mul(col, .6)); t.box((x0 - .15, y, 0), (x1 + .15, y + .12, .3), GREY, 'xXYZ', mul(GREY, .6))
    for i in range(5): a = x0 + w * i / 5; c = mul(col, (1, .84, 1.1, .92, 1.04)[i]); t.poly([(a, y + .12, .02), (a + w / 5 - .012, y + .12, .02), (a + w / 5 - .012, y + h, .02), (a, y + h, .02)], [mul(c, .55)] * 2 + [c] * 2, (0, 0, 1))
    t.poly([(x0, y + .12, .01), (x1, y + .12, .01), (x1, y + h, .01), (x0, y + h, .01)], GAP, (0, 0, 1))
    for Y in (y + .5, y + 1.55): t.box((x0 + .02, Y, .02), (x1 - .02, Y + .09, .045), mul(col, .75), 'YZ')
    t.box((x1 - .13, y + 1.0, .02), (x1 - .09, y + 1.14, .07), STEEL, 'xXyYZ')
    n, A, Z = 8, x0 - .2, .4; W = w + .4; P = [(A + W * i / n, .022 * (i % 2)) for i in range(n + 1)]; Y = y + h + .3
    for (a, p), (b, q) in zip(P, P[1:]):
        for up in (1, -1): c = mul(awn, (1 if q > p else .78) * (1 if up > 0 else .45)); t.poly([(a, Y + p, .0), (b, Y + q, .0), (b, Y - .16 + q, Z), (a, Y - .16 + p, Z)], [mul(c, .8)] * 2 + [c] * 2, (0, up, .2))
    for s in (-1, 1): X = x + s * (w / 2 + .1); t.box((X - .012, Y - .17, 0), (X + .012, Y - .15, Z - .03), RUST, 'xXy'); tube(t, [(X, Y - .42, .01), (X, Y - .165, Z - .06)], [.011] * 2, [RUST] * 2, 3)

def pipe(t, x, y0, y1, col):
    tube(t, [(x, y0 + .1, .06), (x, y1, .06)], [.035] * 2, [mul(col, .75), col], 5); tube(t, [(x, y0 + .12, .06), (x, y0 + .03, .16)], [.036] * 2, [mul(col, .75)] * 2, 5, (False, True))
    for Y in (y0 + .7, (y0 + y1) / 2 + .2, y1 - .35): t.box((x - .055, Y, 0), (x + .055, Y + .035, .1), mul(RUST, .9), 'xXZ')

def bare(t, x, y, w, h, seed):
    """plaster that has come off: a ragged patch with the bricks showing"""
    r = np.random.default_rng(seed); n = 14; A = [2 * math.pi * (k + .5 * r.random()) / n for k in range(n)]; R = [(.72 if k % 2 else 1.02) + .22 * r.random() for k in range(n)]; P = [(x + w / 2 * q * math.cos(a), y + h / 2 * q * math.sin(a), .003) for a, q in zip(A, R)]
    for k in range(n): p, q = P[k], P[(k + 1) % n]; o = lambda v: (x + (v[0] - x) * 1.09, y + (v[1] - y) * 1.09, .002); t.poly([p, q, o(q), o(p)], mul(LIME, .95 if p[1] < y else .62), (0, 0, 1)); t.poly([(x, y, .003), p, q], mul(BRICK, .42), (0, 0, 1))
    def half(Y):
        xs = [a[0] + (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1]) for a, b in zip(P, P[1:] + P[:1]) if (a[1] - Y) * (b[1] - Y) < 0]; return (min(xs), max(xs)) if len(xs) > 1 else (0, 0)
    bh, bw = .092, .24; k = 0; Y = min(p[1] for p in P) + .02
    while Y + bh < max(p[1] for p in P):
        lo = max(half(Y + .001)[0], half(Y + bh - .012)[0]); hi = min(half(Y + .001)[1], half(Y + bh - .012)[1]); X = x - 1.5 + (k % 2) * bw / 2
        while X < hi:
            a, b = max(X, lo), min(X + bw - .014, hi)
            if b - a > .06: t.poly([(a, Y, .006), (b, Y, .006), (b, Y + bh - .013, .006), (a, Y + bh - .013, .006)], mul(BRICK, .75 + .5 * r.random()), (0, 0, 1))
            X += bw
        Y += bh; k += 1

def gas(t, x, y, col):
    """gas cylinder"""
    tube(t, [(x, y, .2), (x, y + .05, .2), (x, y + .5, .2), (x, y + .6, .2)], [.12, .14, .14, .07], [mul(col, .5), mul(col, .7), col, mul(col, 1.1)], 6, (False, True)); tube(t, [(x, y + .6, .2), (x, y + .68, .2)], [.075, .075], [mul(col, .8)] * 2, 6, (False, True))
def vat(t, x, y, r, h, col, lid):
    tube(t, [(x, y, r + .05), (x, y + h * .55, r + .05), (x, y + h, r + .05)], [r * .68, r, r * .82], [mul(col, .5), col, mul(col, 1.1)], 6); t.poly(ring((x, y + h, r + .05), r * .95, 6, ((1, 0, 0), (0, 0, 1))), lid, (0, 1, 0)); t.box((x - .03, y + h, r + .02), (x + .03, y + h + .05, r + .08), mul(lid, .7), 'xXYzZ')
def crate(t, x, y, w, h, d, col):
    t.box((x - w / 2, y, .04), (x + w / 2, y + h, .04 + d), col, 'xXYZ', mul(col, .7))
    for i in (1, 2): t.poly([(x - w * .4, y + h * i / 3 - .02, .042 + d), (x + w * .4, y + h * i / 3 - .02, .042 + d), (x + w * .4, y + h * i / 3 + .02, .042 + d), (x - w * .4, y + h * i / 3 + .02, .042 + d)], mul(col, .35), (0, 0, 1))

def back_sweet(t, y, W, top):
    door(t, .55, y, lin('5f7a6a'), STEEL); window(t, -.75, y + 1.25, .8, .75, WOOD, 'bars')
    tube(t, [(-1.55, y + 1.5, .0), (-1.55, y + 1.5, .17), (-1.55, y + 1.62, .2)], [.075] * 3, [mul(STEEL, .5), mul(STEEL, .6), mul(STEEL, .7)], 6); tube(t, [(-1.55, y + 1.55, .19), (-1.55, top - .1, .19)], [.08] * 2, [mul(STEEL, .7), STEEL], 6); tube(t, [(-1.55, top - .1, .19), (-1.55, top - .02, .19)], [.13, .03], [mul(STEEL, .7), STEEL], 6, (True, False))
    gas(t, -1.1, y, lin('8fa0a8')); gas(t, -.78, y, lin('8fa0a8'))
    for i, (x, Y) in enumerate(((1.45, 0), (1.42, .17), (1.47, .34))): t.box((x - .24, y + Y, .05), (x + .24, y + Y + .16, .33), mul(CREAM, 1 - .08 * i), 'xXYZ', mul(CREAM, .6)); t.poly([(x - .1, y + Y + .04, .333), (x + .1, y + Y + .04, .333), (x + .1, y + Y + .12, .333), (x - .1, y + Y + .12, .333)], RED, (0, 0, 1))
def back_tea(t, y, W, top):
    door(t, -.6, y, lin('4f7f86'), lin('6f9a8c')); window(t, .75, y + 1.35, .8, .7, WOOD, 'bars'); pipe(t, -1.8, y, top, lin('9fb0b0'))
    x, Y = .8, y + .55; t.box((x - .36, Y, .06), (x + .36, Y + .5, .32), CREAM, 'xXyYZ', mul(CREAM, .7)); t.poly(ring((x - .08, Y + .25, .323), .2, 8, XY, math.pi / 8), mul(GREY, .35), (0, 0, 1))
    for a in range(3): f = math.pi / 3 * a; u, v = np.array([math.cos(f), math.sin(f), 0]) * .2, np.array([-math.sin(f), math.cos(f), 0]) * .008; o = np.array([x - .08, Y + .25, .327]); t.poly([o - u - v, o + u - v, o + u + v, o - u + v], mul(CREAM, .85), (0, 0, 1))
    for s in (-1, 1): X = x + s * .26; t.box((X - .02, Y - .04, 0), (X + .02, Y, .34), RUST, 'xXyZ')
    tube(t, [(x + .33, Y + .1, .1), (x + .52, Y + .16, .04), (x + .52, y + 1.15, .03)], [.014] * 3, [CREAM] * 3, 4)
    for i, c in enumerate((lin('2f6f9f'), lin('b8452f'), lin('2f6f9f'))): crate(t, 1.6, y + .24 * i, .42, .23, .28, c)
def back_generic(t, y, W, top):
    door(t, -.75, y, WOOD, lin('8a5a44')); window(t, .75, y + 1.3, .7, .75, lin('4a6f8a'), 'shut'); pipe(t, 1.85, y, top, lin('9fb0b0'))
    tube(t, [(-.1, y + 1.12, .3), (1.7, y + 1.12, .3)], [.016] * 2, [BAMBOO] * 2, 4)
    for x in (-.02, 1.62): tube(t, [(x, y, .34), (x, y + 1.2, .27)], [.018] * 2, [mul(BAMBOO, .6), BAMBOO], 4)
    for x, w, h, c in ((.22, .3, .8, INDIGO), (.62, .38, .72, RED), (1.03, .32, .85, lin('d8b54a')), (1.38, .26, .7, lin('2c7c78'))):
        xs = [x - w / 2, x, x + w / 2]; zs = [.318, .345, .318]
        for a, b, za, zb, k in ((xs[0], xs[1], zs[0], zs[1], .85), (xs[1], xs[2], zs[1], zs[2], 1)):
            t.poly([(a, y + 1.14 - h, za), (b, y + 1.14 - h, zb), (b, y + 1.14, .318), (a, y + 1.14, .318)], mul(c, k), (0, 0, 1)); t.poly([(a, y + 1.14 - h, za), (b, y + 1.14 - h, zb), (b, y + 1.18 - h, zb + .001), (a, y + 1.18 - h, za + .001)], WHITE, (0, 0, 1))
    vat(t, -1.55, y, .22, .55, lin('6a4632'), OAK)
def back_bimo(t, y, W, top):
    door(t, .65, y, lin('6d3b2a'), STEEL); window(t, -.7, y + 1.25, .8, .8, WOOD, 'panes'); pipe(t, 1.72, y, top, lin('9fb0b0'))
    t.box((-1.15, y + .5, 0), (-.4, y + .72, .34), mul(LIME, .95), 'xXyYZ', mul(LIME, .6)); t.poly([(-1.1, y + .723, .04), (-.45, y + .723, .04), (-.45, y + .723, .3), (-1.1, y + .723, .3)], mul(GLASS, .5), (0, 1, 0))
    for x in (-1.08, -.47): t.box((x - .05, y, .05), (x + .05, y + .5, .3), BRICK, 'xXZ', mul(BRICK, .6))
    tube(t, [(-.8, y + .98, 0), (-.8, y + .98, .13), (-.8, y + .92, .14)], [.018] * 3, [GOLD] * 3, 5, (False, True)); vat(t, -1.52, y, .2, .5, lin('6a4632'), OAK)
    for i, x in enumerate((.02, .09, .15)): tube(t, [(x, y, .26 - .03 * i), (x - .05 + .04 * i, y + 1.75 - .2 * i, .03)], [.022, .017], [mul(BAMBOO, .7), mul(BAMBOO, (1, .85, 1.1)[i])], 5, (False, True))

def side(t, y, foot, kind, seed):
    """half-timber free side wall, x runs from back (-) or front to the other end; kind picks what stands where"""
    x = -.75 if kind % 2 else .7
    if kind < 2: window(t, x, y + 1.45, .75, .8, (WOOD, lin('4a6f8a'))[kind], ('panes', 'shut')[kind])
    else: window(t, x, y + 1.7, .6, .55, WOOD, 'bars')
    bare(t, *((-x * 1.2, y + foot + .5, 1.0, .75), (-x * 1.5, y + 2.3, .9, .7), (-x * 1.55, y + foot + .35, .75, .95), (-x * 1.1, y + 1.95, 1.05, .6))[kind], seed)

SHOPS = {'shop_sweet': (back_sweet, lin('4a4b4d'), lin('8c8b85'), lin('5a3524'), (0, 3)), 'shop_tea': (back_tea, lin('4a4b4d'), lin('8c8b85'), lin('5a3524'), (1, 2)), 'shop_generic': (back_generic, lin('4a4b4d'), lin('8c8b85'), lin('5a3524'), (2, 1)), 'shop_bimo': (back_bimo, lin('b8392c'), lin('9a4a34'), lin('5a2a1c'), (3, 0))}

def save(src, dst, add, drop, move):
    """add: {node: Part} appended to the node; drop: {node: test(low, high)} pieces that go; move: {node: new positions from the old}. All else is copied"""
    j, B = load(src); out, views, acc, tris, lo, hi = b'', [], [], 0, [], []
    def put(A, ct=None, ty=None, tgt=None, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), **({'target': tgt} if tgt else {})}); out += d + b'\0' * (-len(d) % 4)
        if ct is None: return len(views) - 1
        acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        name = nd['name']; p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; old = {k: (raw(j, B, i), j['accessors'][i]) for k, i in at.items()}; F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); X = old['POSITION'][0]
        if name in drop:
            r = pieces(X, F); F = F[np.isin(r, [c for c in set(r) if not drop[name](X[F[r == c].ravel()].min(0), X[F[r == c].ravel()].max(0))])]
            u, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); old = {k: (A[u], a) for k, (A, a) in old.items()}
        if name in move: A, a = old['POSITION']; old['POSITION'] = (move[name](A.copy()).astype(np.float32), a)
        q = add.get(name)
        if q:
            n0 = len(old['POSITION'][0]); V = np.array([v[:6] for v in q.V]); C = [v[6:] for v in q.V]; new = {'POSITION': V[:, :3], 'NORMAL': V[:, 3:], 'TEXCOORD_0': np.array([c if len(c) == 2 else CLEAN for c in C]), 'COLOR_0': np.array([(1, 1, 1, 1) if len(c) == 2 else (*c, 1) for c in C])}
            for k, (A, a) in old.items(): W = np.round(np.clip(new[k], 0, 1) * 65535) if a['componentType'] == 5123 else new[k]; old[k] = (np.vstack([A, W.astype(CT[a['componentType']])]), a)
            F = np.concatenate([F, np.array(q.I).reshape(-1, 3) + n0])
        for k, (A, a) in old.items(): at[k] = put(A, a['componentType'], a['type'], 34962, **({'normalized': True} if a.get('normalized') else {}), **({'min': A.min(0).tolist(), 'max': A.max(0).tolist()} if k == 'POSITION' else {}))
        X = old['POSITION'][0]; lo.append(X.min(0)); hi.append(X.max(0)); assert len(X) < 65536; p['indices'] = put(F.astype(np.uint16).reshape(-1, 1), 5123, 'SCALAR', 34963); tris += len(F)
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; im['bufferView'] = put(np.frombuffer(B, np.uint8, v['byteLength'], v.get('byteOffset', 0)))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(os.path.basename(dst), tris, 'triangles', os.path.getsize(dst), 'bytes, box', np.min(lo, 0).round(3), np.max(hi, 0).round(3))

def build(name, src, dst):
    back, rc, cap, board, sides = SHOPS[name]; g = shape(src); m, t = Part(), Part(); parts = {}
    tiles(g, t, m, cap); parts['tiles'] = len(m.I) + len(t.I); ridge(g, m, rc, LIME); parts['ridge'] = len(m.I); gable(g, m, board); parts['gable'] = len(m.I)
    top = roof_line(g, g['zf'] - g['zm']) - .32; w = Part(); back(w, g['y'], g['w'], top); on(m, w, 2, (0, 0, g['zb'])); parts['back'] = len(m.I)
    for s, k in zip((1, 3), sides): w = Part(); side(w, g['y'], g['foot'], k, 7 + k); on(m, w, s, ((1 if s == 1 else -1) * g['w'], 0, (g['zb'] + g['zf']) / 2))
    parts['all'] = len(m.I); print({k: v // 3 for k, v in parts.items()})
    wall = roof_line(g, g['zf'] - g['zm']) - .075
    def lift(A):                                             # the wall's upper corners go up to the roof
        q = (abs(A[:, 1] - A[(abs(A[:, 0]) > g['w'] - .02) & (A[:, 2] < g['zb'] + .02), 1].max()) < .003) & (abs(A[:, 0]) <= g['w'] + .1) & ((abs(A[:, 2] - g['zb']) < .02) | (abs(A[:, 2] - g['zf']) < .02)); assert q.sum() > 6, q.sum(); A[q, 1] = wall; return A
    save(src, dst, {'body_1': m, 'body_3': t}, {'body_2': lambda lo, hi: lo[1] > 4 and hi[0] - lo[0] > 4}, {'body_1': lift})

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DIR
    for n in SHOPS: build(n, os.path.join(src, n + '.glb'), os.path.join(out, n + '.glb'))
