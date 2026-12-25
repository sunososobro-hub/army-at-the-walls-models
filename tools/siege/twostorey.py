#!/usr/bin/env python3
"""The house itself (roof, upstairs front, side walls, back wall) of the two-floor tea shop and both flower shops of taiwan/lowpoly.  python3 tools/siege/twostorey.py <folder with the versions before #264> [output folder]
The goods in front come from teashop.py and oldstreet.py and stay as they are; run this after those two and oldhouse.py.
Low-poly on purpose, no new pictures. Tile rows use the old tile picture; everything else is vertex colour (body_3 in the brick tea shop, body_1 in the plastered flower shops).
Walls are drawn flat like in oldhouses.py (x to the right, y up, z out of the wall) and turned into place by on()."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import tube, lin, mul
from clothshop import ring, flower, plant, DARK, WOOD, OAK, RED, CREAM, BAMBOO, GOLD, WHITE, PINK, ROSE, TEAL, GREEN
from oldhouses import on, shape, tiles, ridge, gable, roof_line, window, door, pipe, bare, vat, crate, gas, frame, save, STEEL, GREY, LIME, RUST, XY
import shopfronts as SF

FLAT = ((1, 0, 0), (0, 0, 1)); LEAF, DEEP, CLAY = lin('5f9c42'), lin('24502a'), lin('b0603c'); BLUE, SAGE = lin('3f7590'), lin('5f8f78')

def aircon(t, x, Y):
    """outdoor unit on two brackets"""
    t.box((x - .36, Y, .06), (x + .36, Y + .5, .32), CREAM, 'xXyYZ', mul(CREAM, .7)); c = (x - .08, Y + .25); t.poly(ring((*c, .323), .2, 8, XY, math.pi / 8), mul(GREY, .35), (0, 0, 1))
    for a in range(3): f = math.pi / 3 * a; u, v = np.array([math.cos(f), math.sin(f), 0]) * .2, np.array([-math.sin(f), math.cos(f), 0]) * .008; o = np.array([*c, .327]); t.poly([o - u - v, o + u - v, o + u + v, o - u + v], mul(CREAM, .85), (0, 0, 1))
    for s in (-1, 1): X = x + s * .26; t.box((X - .02, Y - .04, 0), (X + .02, Y, .34), RUST, 'xXyZ')

def light(t, x, y, w, h, col, kind):
    """window() of oldhouses.py at half its triangles: the brick shop has little to spare"""
    x0, x1, y0, y1 = x - w / 2, x + w / 2, y, y + h; I = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; O = [(x0 - .05, y0 - .05), (x1 + .05, y0 - .05), (x1 + .05, y1 + .05), (x0 - .05, y1 + .05)]; q = lambda a, b, c, d, z, k: t.poly([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], k, (0, 0, 1)); G = lin('4a6268')
    q(x0, x1, y0, y1, .006, [mul(G, .35), mul(G, .35), G, mul(G, 1.5)])
    for i, n in enumerate(((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))): k = (i + 1) % 4; t.poly([(*O[i], .05), (*O[k], .05), (*I[k], .03), (*I[i], .03)], mul(col, (.8, .95, 1.1, .95)[i]), (0, 0, 1)); t.poly([(*O[i], 0), (*O[k], 0), (*O[k], .05), (*O[i], .05)], mul(col, .7), n)
    q(x - .02, x + .02, y0, y1, .03, col); q(x0, x1, y + h * .55, y + h * .55 + .035, .028, col); t.box((x0 - .1, y0 - .1, 0), (x1 + .1, y0 - .05, .1), LIME, 'xXYZ', mul(LIME, .6))
    if kind == 'bars':
        for i in range(4): X = x0 + w * (i + .5) / 4; q(X - .011, X + .011, y0 - .02, y1 + .02, .075, RUST)
        q(x0 - .03, x1 + .03, y0 + h * .3, y0 + h * .3 + .02, .07, RUST)
    if kind == 'shut':
        for s in (-1, 1):
            a = x + s * (w / 2 + .05); b = a + s * w * .5; c, d = min(a, b), max(a, b); t.box((c, y0 - .03, .02), (d, y1 + .03, .055), col, 'xXYZ', mul(col, .75))
            for Y in (y0 + h * .15, y0 + h * .78): q(c + .02, d - .02, Y, Y + .05, .06, mul(col, .65))

def creeper(t, stems, n, seed, bloom=None, share=.3, size=.085):
    """climbing plant: thin stems (lists of (x, y)) and pointed leaves around them, denser and larger low down; bloom: colour of the flowers' three papery leaves"""
    R = np.random.default_rng(seed); T = []
    for S in stems:
        for (a, b), (c, d) in zip(S, S[1:]): v = np.array((d - b, a - c)) / math.hypot(d - b, a - c) * .012; t.poly([(a - v[0], b - v[1], .015), (a + v[0], b + v[1], .015), (c + v[0], d + v[1], .015), (c - v[0], d - v[1], .015)], lin('5a4028'), (0, 0, 1))
        L = [math.dist(p, q) for p, q in zip(S, S[1:])]; T.append((S, L, sum(L)))
    total = sum(l for *_, l in T)
    for i in range(n):
        u = (i + R.random()) / n * total
        for S, L, l in T:
            if u <= l: break
            u -= l
        f = min(u / l, 1); k = 0
        while k < len(L) - 1 and u > L[k]: u -= L[k]; k += 1
        p = np.array(S[k]) + (np.array(S[k + 1]) - S[k]) * min(1, u / L[k]); wide = .26 * (1 - .6 * f); p = p + R.normal(0, wide * .5, 2); p[1] = max(p[1], S[0][1] + .1); z = .02 + .09 * R.random(); z0 = z
        if bloom is not None and R.random() < share:            # three papery leaves around a pale middle
            a0 = R.uniform(0, 6.3); c = mul(bloom, R.uniform(.75, 1.25)); o = np.array((*p, z + .05))
            for q in range(3): a = a0 + q * 2.094; e = lambda a, r, h: o + (r * math.cos(a), r * math.sin(a), h); t.poly([o, e(a - .5, size * .75, .03), e(a, size * 1.1, .015), e(a + .5, size * .75, .03)], [mul(c, .6), c, mul(c, 1.2), c], (0, 0, 1), [(math.cos(a) * .4, math.sin(a) * .4, 1)] * 4)
            continue
        a = R.normal(-1.57, .7); s = size * R.uniform(.8, 1.35) * (1.15 - .35 * f); d, w = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0)); o = np.array((*p, z)); g = mul(LEAF, R.uniform(.6, 1.2)); N = (R.normal(0, .35), .45 + R.normal(0, .25), 1)
        for q in (-1, 1): t.poly([o - d * s * .5, o + w * q * s * .62 - d * s * .1 + (0, 0, .012), o + d * s + (0, 0, .025)], [mul(DEEP, 1.1), g, mul(g, 1.25)], (0, 0, 1), [np.array(N) + w * q * .35] * 3)

def pots(t, x, y, n, r, col):
    """stack of empty clay pots, upside down one in the other"""
    for i in range(n): Y = y + i * r * .55; h = r * 1.5 if i == n - 1 else r * .62; c = mul(col, (1, .85, 1.12)[i % 3]); tube(t, [(x, Y, r + .06), (x, Y + r * .35, r + .06), (x, Y + r * .35, r + .06), (x, Y + h, r + .06)], [r, r, r * .88, r * .7], [mul(c, .6), c, mul(c, .7), mul(c, 1.1)], 8, (False, i == n - 1))
def sack(t, x, y, w, h, d, col, mark):
    """filled bag lying on its side"""
    a, b = x - w / 2, x + w / 2; i = .05; M = [(a + i, y, d), (b - i, y, d), (b, y + h * .5, d + .04), (b - i, y + h, d - .04), (a + i, y + h, d - .04), (a, y + h * .5, d + .04)]
    t.poly(M, [mul(col, .6), mul(col, .6), col, mul(col, 1.1), mul(col, 1.1), col], (0, 0, 1)); t.poly([(a + i, y + h, d - .04), (b - i, y + h, d - .04), (b - i, y + h, .05), (a + i, y + h, .05)], mul(col, 1.15), (0, 1, 0))
    for s, X in ((-1, a), (1, b)): t.poly([(X - s * i, y, d), (X, y + h * .5, d + .04), (X - s * i, y + h, d - .04), (X - s * i, y + h, .05), (X - s * i, y, .05)], mul(col, .7), (s, 0, 0))
    t.poly([(x - w * .2, y + h * .25, d + .046), (x + w * .2, y + h * .25, d + .046), (x + w * .2, y + h * .72, d + .032), (x - w * .2, y + h * .72, d + .032)], mark, (0, 0, 1))
def tap(t, x, y):
    """tap on the wall, zinc tub under it"""
    tube(t, [(x, y + .85, 0), (x, y + .85, .16), (x, y + .78, .18)], [.02] * 3, [GOLD] * 3, 5, (False, True)); tube(t, [(x, y, .3), (x, y + .32, .3), (x, y + .34, .3)], [.2, .25, .265], [mul(STEEL, .5), STEEL, mul(STEEL, 1.2)], 9); t.poly(ring((x, y + .27, .3), .24, 9, FLAT), lin('5f8894'), (0, 1, 0))
def cans(t, x, y, n):
    """steel tea drums waiting for the cart"""
    for i in range(n): X = x + i * .36; c = mul(STEEL, (1, .85, 1.1)[i % 3]); tube(t, [(X, y, .24), (X, y + .5, .24), (X, y + .56, .24)], [.16, .16, .1], [mul(c, .5), c, mul(c, 1.2)], 6, (False, True)); t.box((X - .04, y + .56, .22), (X + .04, y + .61, .26), DARK, 'Z')

def trellis(t, x, y, w, h):
    """bamboo lattice leaning on the wall"""
    for i in range(5): X = x - w / 2 + w * i / 4; t.box((X - .014, y, .012), (X + .014, y + h + .06 * (i % 2), .035), BAMBOO, 'xXZ', mul(BAMBOO, .6))
    for i in range(6): Y = y + h * (i + .5) / 6; t.box((x - w / 2 - .06, Y - .012, .035), (x + w / 2 + .06, Y + .012, .05), mul(BAMBOO, .85), 'yYZ')

def flowerbox(m, x, y, z, w, seed, cols):
    """window box full of flowers that hang over the edge; the wall is behind it"""
    R = np.random.default_rng(seed); m.box((x - w / 2, y, z), (x + w / 2, y + .17, z + .2), CLAY, 'xXyZ', mul(CLAY, .6)); m.box((x - w / 2 - .02, y + .15, z), (x + w / 2 + .02, y + .185, z + .22), mul(CLAY, 1.15), 'xXYyZ')
    for s in (-1, 1): m.box((x + s * w * .36 - .015, y - .1, z), (x + s * w * .36 + .015, y, z + .16), mul(DARK, .8), 'xXyZ')
    n = 30
    for i in range(n):
        a = x - w / 2 + w * (i + .5) / n; out = i % 3; b = np.array((a, y + .18, z + .1)); tip = b + (R.normal(0, .05), (.2, .12, -.06)[out] + R.uniform(-.03, .04), (.0, .1, .17)[out]); M = (b + tip) / 2 + (0, .05, .02); g = mul(LEAF, R.uniform(.6, 1.15)); N = np.array((0, .7, .8))
        for s in (-1, 1): m.poly([b, M + (s * .035, 0, 0), tip], [mul(DEEP, .9), g, mul(g, 1.25)], (0, .5, 1), [N + (s * .4, 0, 0)] * 3)
    for i in range(11): a = x - w / 2 + w * (i + .5) / 11; q = i % 3; flower(m, (a, y + (.36, .28, .12)[q] + R.uniform(-.02, .02), z + (.13, .21, .27)[q]), .055, cols[i % len(cols)], GOLD, (0, .35, 1), i)

# ---------------------------------------------------------------- back and side walls
def back_tea(t, y, W, top):
    door(t, .95, y, BLUE, lin('6f9a8c')); light(t, -.55, y + 1.3, .8, .75, WOOD, 'bars'); pipe(t, 1.8, y, top, lin('b9b4a4')); aircon(t, .55, y + 3.35); light(t, -.75, y + 4.1, .8, .95, BLUE, 'shut')
    cans(t, -1.5, y, 2); crate(t, -.25, y, .46, .25, .3, lin('b8452f')); crate(t, -.22, y + .26, .46, .25, .3, lin('2f6f9f'))
def back_flower(t, y, W, top):
    door(t, .85, y, SAGE, STEEL); window(t, -.2, y + 1.35, .7, .75, WOOD, 'panes'); pipe(t, 1.8, y, top, lin('9fb0b0')); tap(t, -.25, y)
    trellis(t, -1.32, y, .95, 2.5); creeper(t, [[(-1.45, y), (-1.5, y + .8), (-1.2, y + 1.6), (-1.35, y + 2.5)], [(-1.45, y + .1), (-1.1, y + .7), (-1.55, y + 1.5), (-1.6, y + 2.35)], [(-1.3, y + 1.2), (-1.0, y + 1.9), (-.95, y + 2.6), (-.3, y + 2.62)]], 230, 3, lin('d0357e'), .38, .095)
    pots(t, .22, y, 4, .13, CLAY); pots(t, 1.5, y, 3, .15, mul(CLAY, .85))
def back_flower2(t, y, W, top):
    door(t, -.8, y, lin('8a5a44'), lin('6f9a8c')); window(t, .55, y + 1.4, .8, .7, WOOD, 'bars'); pipe(t, -1.8, y, top, lin('9fb0b0')); window(t, .55, y + 4.2, .85, .9, SAGE, 'shut'); window(t, -.95, y + 4.55, .5, .5, WOOD, 'bars')
    for i, (x, q) in enumerate(((1.35, 0), (1.32, .2), (1.38, .4))): sack(t, x, y + q, .72, .2, .42, mul(lin('c9b48a'), 1 - .08 * i), GREEN)
    pots(t, .15, y, 5, .13, CLAY); pots(t, .5, y, 3, .13, mul(CLAY, .85))
    bare(t, -.1, y + 3.1, 1.1, .6, 4)

def side_tea(t, y, foot, near):
    """bricks: a window on each floor, shutters towards the street"""
    if near: light(t, .55, y + 4.2, .75, .9, BLUE, 'shut'); light(t, -.6, y + 1.7, .6, .55, WOOD, 'bars')
    else: light(t, -.5, y + 4.25, .7, .8, WOOD, 'panes'); light(t, .6, y + 1.7, .6, .55, WOOD, 'bars')
def side_flower(t, y, foot, near):
    if near:                                                    # ivy from the back corner up to the gable
        window(t, .65, y + 1.4, .75, .8, SAGE, 'shut'); creeper(t, [[(-1.45, y), (-1.4, y + 1.1), (-1.5, y + 2.2), (-1.1, y + 3.0)], [(-1.42, y + .5), (-.85, y + 1.2), (-.8, y + 2.1), (-.45, y + 2.75)], [(-1.4, y + 1.4), (-1.1, y + 2.0), (-1.2, y + 2.7)], [(-.8, y + 1.9), (-.3, y + 2.5), (.35, y + 2.65)]], 330, 11, None, 0, .1)
    else: window(t, -.6, y + 1.5, .7, .75, WOOD, 'panes'); bare(t, .75, y + 1.0, .95, .8, 6); bare(t, .6, y + 2.6, .8, .55, 9)
def side_flower2(t, y, foot, near):
    if near: window(t, .6, y + 4.25, .7, .85, SAGE, 'shut'); window(t, .6, y + 1.7, .6, .55, WOOD, 'bars'); bare(t, -.85, y + 1.15, 1.0, .85, 5)
    else:
        window(t, .55, y + 4.3, .7, .8, WOOD, 'panes'); creeper(t, [[(1.4, y), (1.45, y + 1.4), (1.3, y + 2.8), (1.45, y + 4.0), (1.2, y + 5.2)], [(1.42, y + .8), (.85, y + 1.7), (.7, y + 2.8), (.1, y + 3.6)], [(1.35, y + 2.2), (1.0, y + 3.2), (1.15, y + 4.1)], [(.75, y + 2.4), (.2, y + 2.7), (-.45, y + 2.75)]], 400, 21, None, 0, .105)
        window(t, -.6, y + 1.5, .6, .6, WOOD, 'bars')

# ---------------------------------------------------------------- the shops
def walls(m, g, back, side):
    top = g['wall'] - .28; w = Part(); back(w, g['y'], g['w'], top); on(m, w, 2, (0, 0, g['zb']))
    for turn, sgn in ((1, 1), (3, -1)):
        w = Part(); side(w, g['y'], g['foot'], turn == 1)
        on(m, w, turn, (sgn * g['w'], 0, (g['zb'] + g['zf']) / 2))

def tea(src, dst):
    t, m = Part(), Part(); up, zf, zb = 2.78, 1.607, -1.993; ez, bz = zf + .4245, zb - .4245; y0, y1 = 3.463 + up, 4.723 + up; mid = (zf + zb) / 2; T = lin('77756f')
    SF.rows(t, m, 2.25, 52, (y0, ez), (y1, mid + .0245), T, ends=5); SF.rows(t, m, 2.25, 52, (y0, bz), (y1, mid - .0245), T, False); SF.rows(t, m, 2.125, 52, (3.346, zf + .7895), (3.63, zf - .0645), T, False)
    SF.ridge(m, 2.3, y1, mid, lin('35343a'), lin('d8d0bc')); SF.close(m, 2.0, 3.42 + up, zf, zb, y0, ez, .5727, mul(WOOD, .8))
    for s in (-1, 1): SF.vent(m, s * 2.0, y1 - .72, mid)
    walls(m, {'wall': 3.42 + up, 'y': 0, 'foot': 0, 'w': 2.0, 'zf': zf, 'zb': zb}, back_tea, side_tea)
    # the sign goes up in front of the porch roof, tied back to the wall; a lattice fills the place it leaves
    lift = lambda a, b, c: (a * .86, (b - 2.557) * .86 + 3.5, c + .52); move = [('body_3', lambda a, b: abs(a[1] - 2.557) < .01 and abs(b[1] - 3.403) < .01, lift), ('sign_1', lambda a, b: True, lift)]
    for s in (-1, 1): m.box((s * .85 - .025, 3.36, zf + .53), (s * .85 + .025, 4.08, zf + .57), mul(DARK, .9), 'xXz'); tube(m, [(s * .85, 4.03, zf + .55), (s * .85, 4.18, zf)], [.018] * 2, [DARK] * 2, 3)
    SF.lantern(m, 1.62, 2.98, zf + .48); m.poly([(-1.05, 2.8, zf + .01), (1.05, 2.8, zf + .01), (1.05, 3.22, zf + .01), (-1.05, 3.22, zf + .01)], mul(DARK, .5), (0, 0, 1))
    for i in range(9): q = -1.05 + i * .2625; m.poly([(q - .03, 2.78, zf + .03), (q + .03, 2.78, zf + .03), (q + .03, 3.24, zf + .03), (q - .03, 3.24, zf + .03)], [mul(WOOD, .7)] * 2 + [WOOD] * 2, (0, 0, 1))
    for y in (2.78, 3.0, 3.2): m.poly([(-1.08, y, zf + .035), (1.08, y, zf + .035), (1.08, y + .05, zf + .035), (-1.08, y + .05, zf + .035)], mul(WOOD, .8), (0, 0, 1))
    # upstairs: blue shutters; the washing hangs a little higher so the glass shows
    drop = [('body_3', lambda a, b: a[1] > 7.39 and b[0] > 2), ('body_3', lambda a, b: a[1] > 4.19 and b[1] < 5.21 and b[2] < 1.7)]; move.append(('body_3', lambda a, b: a[1] > 4.9 and b[1] < 5.53 and a[2] > 1.9, lambda a, b, c: (a, b + .3, c)))
    f = Part(); [light(f, x, 4.3, .8, .9, BLUE, 'shut') for x in (-1, 1)]; on(m, f, 0, (0, 0, zf))
    for s in (-1, 1): tube(m, [(s * 1.6, 5.8, 2.007), (s * 1.6, 5.6, zf)], [.016] * 2, [WOOD] * 2, 3)
    SF.edit(src, dst, {'body_2': t, 'body_3': m}, drop, move)

def lifted(g):
    def f(A):                                                   # the wall's upper corners go up to the roof
        q = (abs(A[:, 1] - g['corner']) < .003) & (abs(A[:, 0]) <= g['w'] + .1) & ((abs(A[:, 2] - g['zb']) < .02) | (abs(A[:, 2] - g['zf']) < .02)); assert q.sum() > 6, q.sum(); A[q, 1] = g['wall']; return A
    return f

def blooms(src, dst, two):
    g = shape(src); m, t = Part(), Part(); T = lin('8c8b85')
    if two: g['ye'], g['ze'], g['yr'], g['zr'] = 6.2634, 1.5709, 7.523, -.6291               # shape() finds the porch here
    g['corner'] = g['y'] + (6.2 if two else 3.4); g['wall'] = roof_line(g, g['zf'] - g['zm']) - .075
    tiles(g, t, m, T); ridge(g, m, lin('4a4b4d'), LIME); gable(g, m, lin('5a3524')); walls(m, g, (back_flower, back_flower2)[two], (side_flower, side_flower2)[two])

    if two: SF.rows(t, m, 2.125, 52, (3.686, 1.936), (3.97, 1.082), T, ends=6)
    else: SF.rows(t, m, 2.1, 52, (2.278, 2.338), (2.618, 1.239), T, ends=6)
    drop = {'body_2': lambda a, b: a[1] > 4.1 and b[1] < 5.3 or a[1] > 4.1 and b[0] - a[0] > 4}
    if two:
        f = Part(); [window(f, x, 4.35, .8, .9, SAGE, 'shut') for x in (-1, 1)]; on(m, f, 0, (0, 0, g['zf']))
        for x, s in ((-1, 5), (1, 8)): flowerbox(m, x, 4.05, g['zf'], .95, s, (PINK, WHITE, ROSE) if x < 0 else (ROSE, GOLD, WHITE))
    save(src, dst, {'body_1': m, 'body_3': t}, drop, {'body_1': lifted(g)})

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DIR; P = lambda n: (os.path.join(src, n + '.glb'), os.path.join(out, n + '.glb'))
    tea(*P('shop_tea_2f')); blooms(*P('shop_flower'), 0); blooms(*P('shop_flower_2f'), 1)
