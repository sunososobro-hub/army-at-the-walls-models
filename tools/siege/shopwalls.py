#!/usr/bin/env python3
"""Side walls of the pastry, tea, cloth and brush shops of taiwan/lowpoly, second round (#332).  python3 tools/siege/shopwalls.py <folder with the versions of #261 and later> [output folder]
Runs on the finished files, after oldhouses.py: takes the star-shaped plaster patches out of body_1 and puts in plaster that comes off the way it does (damp from the foot up, at the corners), cracks,
and one thing of its own on each wall. Needs shapely and mapbox_earcut. Drawn flat like in oldhouses.py: x to the right, y up, z out of the wall; on() turns it into place."""
import math, os, sys
import numpy as np, mapbox_earcut
from shapely.geometry import Polygon, box as rect
from shapely.affinity import translate
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from houses import Part, load, DIR
from stall import raw, tube, lin, mul
from clothshop import pieces, ring, WOOD, OAK, RED, CREAM, BAMBOO
from oldhouses import on, save, STEEL, BRICK, GREY, LIME, RUST, XY

BED, EDGE, DARK = lin('9c8a72'), lin('d9cfb8'), lin('3a2a20')
LEAF = [lin('4f7a34'), lin('5f8d3c'), lin('6f9c46'), lin('41682f')]
OUT = (0, 0, 1)

def walls(src):
    """bottom of the wall, top of the cement band, half width, back and front"""
    j, B = load(src)
    for nd in j['nodes']:
        if nd.get('name') != 'body_2': continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; X = raw(j, B, p['attributes']['POSITION']); F = raw(j, B, p['indices']).reshape(-1, 3).astype(int); r = pieces(X, F)
        for c in set(r):
            q = X[F[r == c].ravel()]; lo, hi = q.min(0), q.max(0)
            if hi[0] - lo[0] > 3.7 and hi[1] < 1: return dict(y=lo[1], foot=hi[1], w=hi[0] - .01, zb=lo[2] + .01, zf=hi[2] - .01)

def fill(t, g, z, col):
    """any flat shape, cut into triangles"""
    for q in getattr(g, 'geoms', [g]):
        if q.geom_type != 'Polygon' or q.area < 2e-4: continue
        P = np.array(q.simplify(.004).exterior.coords)[:-1]
        for a, b, c in mapbox_earcut.triangulate_float64(P, np.array([len(P)], np.uint32)).reshape(-1, 3): t.poly([(*P[k], z) for k in (a, b, c)], col, OUT)

def hill(r, x0, x1, y, tops, open0=False, open1=False):
    """outline of a patch that stands on the line y: heights `tops`, spread over x0..x1, roughened; an open side runs straight up (wall corner)"""
    n = len(tops); P = []
    for i, h in enumerate(tops):
        f = i / (n - 1); jog = 0 if i in (0, n - 1) else (r.random() - .5) * (x1 - x0) / n * .7; P.append((x0 + (x1 - x0) * f + jog, y + h))
    return Polygon([(x0, y)] + P + [(x1, y)]).buffer(0)

def patch(t, S, r, lip=lambda a, b: True, flip=1):
    """bricks showing inside the outline S, in their mortar, with the plaster's broken edge around them; lip says which edges have one"""
    fill(t, S, .003, BED); bh, bw = .098, .25; x0, y0, x1, y1 = S.bounds; k = math.floor(y0 / bh)
    shade = S.difference(translate(S, .012, -.03))
    while k * bh < y1:
        X = math.floor(x0 / bw) * bw + (k % 2) * bw / 2 - bw
        while X < x1:
            b = rect(X, k * bh, X + bw - .016, (k + 1) * bh - .016); q = b.intersection(S)
            if q.area > .15 * b.area: v = r.random(); c = mul(BRICK, .72 + .55 * v); fill(t, q, .006, lin('8c5a44') if v > .9 else c)
            X += bw
        k += 1
    fill(t, shade, .0075, lin('54301f'))
    P = np.array(Polygon(S.exterior).exterior.coords)[:-1]; n = len(P); s = 1 if Polygon(P).exterior.is_ccw else -1; N = []
    for i in range(n):
        d = P[(i + 1) % n] - P[i - 1]; d = d / np.linalg.norm(d); N.append(np.array([d[1], -d[0]]) * s)
    W = [.03 + .035 * r.random() for _ in P]
    for i in range(n):
        j = (i + 1) % n; a, b = P[i], P[j]
        if not lip(a, b): continue
        o = lambda q, i: q + N[i] * W[i]; m = (N[i] + N[j]); up = .5 + .5 * m[1] / max(np.linalg.norm(m), 1e-6)
        t.poly([(*a, .02), (*b, .02), (*o(b, j), .001), (*o(a, i), .001)], mul(EDGE, .74 + .1 * (1 - up)), OUT); t.poly([(*a, .003), (*b, .003), (*b, .02), (*a, .02)], mul(EDGE, .5 + .45 * (1 - up)), (*(-m), .2))

def crack(t, pts, w=.016):
    """a thin zigzag line that runs out to nothing"""
    n = len(pts)
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]; L = math.hypot(x1 - x0, y1 - y0); u, v = -(y1 - y0) / L, (x1 - x0) / L; a, b = w * (1 - i / (n - 1)) / 2, w * (1 - (i + 1) / (n - 1)) / 2
        q = [(x0 - u * a, y0 - v * a, .004), (x1 - u * b, y1 - v * b, .004), (x1 + u * b, y1 + v * b, .004), (x0 + u * a, y0 + v * a, .004)]; t.poly(q if b > 0 else q[:2] + q[3:], mul(DARK, 1.1), OUT)

def meter(t, x, y, top):
    """electric meter on a board, with its pipes up to the roof and down to the ground"""
    t.box((x - .2, y, 0), (x + .2, y + .56, .035), OAK, 'xXyYZ', mul(OAK, .6)); t.box((x - .14, y + .2, .035), (x + .14, y + .5, .15), mul(STEEL, 1.05), 'xXyYZ', mul(STEEL, .7))
    t.poly(ring((x, y + .37, .155), .1, 8, XY, math.pi / 8), mul(DARK, 1.2), OUT); t.poly(ring((x, y + .37, .158), .082, 8, XY, math.pi / 8), CREAM, OUT); t.box((x - .055, y + .375, .158), (x + .055, y + .405, .162), DARK, 'Z'); t.box((x - .05, y + .335, .158), (x + .05, y + .345, .162), RED, 'Z')
    t.box((x - .07, y + .05, .035), (x + .07, y + .16, .09), mul(DARK, 1.6), 'xXyYZ'); t.box((x - .015, y + .08, .09), (x + .015, y + .14, .115), CREAM, 'xXyYZ')
    c = lin('9aa3a3'); tube(t, [(x + .08, y + .5, .05), (x + .08, top, .05)], [.02] * 2, [mul(c, .85), c], 4); tube(t, [(x - .08, y + .5, .05), (x - .08, y + 1.0, .05), (x - .5, y + 1.0, .05)], [.017] * 3, [mul(c, .8)] * 3, 4); t.box((x - .6, y + .93, 0), (x - .46, y + 1.07, .075), mul(c, 1.05), 'xXyYZ', mul(c, .7))
    for Y in (y + .75, (y + top) / 2 + .35, top - .12): t.box((x + .04, Y, 0), (x + .12, Y + .025, .078), RUST, 'xXyYZ')

def notices(t, x, y, r):
    """paper bills pasted on over each other, corners torn or curling"""
    for i, (dx, dy, w, h, c, a) in enumerate(((0, 0, .34, .48, RED, -.05), (.36, .1, .3, .4, lin('e9d9a0'), .06), (.1, -.42, .4, .32, lin('dfe3df'), .03), (.44, -.36, .24, .34, lin('e3a93f'), -.08))):
        co, si = math.cos(a), math.sin(a); q = lambda u, v, z=0: (x + dx + u * co - v * si, y + dy + u * si + v * co, .005 + .0012 * i + z)
        lo = mul(c, .82); t.poly([q(0, .05), q(.05, 0), q(w, 0), q(w, h - .07), q(0, h - .07)], [lo, lo, lo, c, c], OUT); t.poly([q(0, h - .07), q(w - .09, h - .07), q(w - .09, h), q(0, h)], c, OUT); t.poly([q(w - .09, h - .07), q(w, h - .07), q(w - .06, h - .02, .035), q(w - .09, h)], mul(c, 1.15), (.4, .4, 1))
        ink = CREAM if i in (0, 3) else DARK
        if i == 0:                                           # 春-like diamond on red paper
            m = (w / 2, h * .5); t.poly([q(m[0], m[1] - .13, .001), q(m[0] + .12, m[1], .001), q(m[0], m[1] + .13, .001), q(m[0] - .12, m[1], .001)], lin('e0b04a'), OUT); t.poly([q(m[0], m[1] - .09, .002), q(m[0] + .08, m[1], .002), q(m[0], m[1] + .09, .002), q(m[0] - .08, m[1], .002)], RED, OUT)
        else:
            for k in range(3): v = h * (.72 - .2 * k); e = w * (.88 - .16 * (k == 2) - .1 * r.random()); b = .045 if k == 0 else .02; t.poly([q(w * .12, v, .001), q(e, v, .001), q(e, v + b, .001), q(w * .12, v + b, .001)], RED if k == 0 and i == 1 else ink, OUT)

def ladder(t, x0, x1, y):
    """bamboo ladder hung flat on two iron hooks"""
    for k, Y in enumerate((y, y + .34)): tube(t, [(x0, Y + .01, .1), ((x0 + x1) / 2, Y - .005, .1), (x1, Y + .02, .1)], [.032, .029, .025], [mul(BAMBOO, .8), BAMBOO, mul(BAMBOO, .9)], 5)
    n = 7
    for i in range(n): X = x0 + .14 + (x1 - x0 - .28) * i / (n - 1); tube(t, [(X, y, .1), (X, y + .34, .1)], [.017] * 2, [mul(BAMBOO, .72), mul(BAMBOO, .85)], 4); [t.box((X - .02, Y - .036, .064), (X + .02, Y + .036, .137), mul(OAK, .55), 'yYZ') for Y in (y, y + .34)]
    for X in (x0 + .45, x1 - .45): t.box((X - .015, y + .24, 0), (X + .015, y + .3, .17), RUST, 'xXyYZ'); t.box((X - .015, y + .3, .145), (X + .015, y + .4, .17), RUST, 'xXYzZ')

def tap(t, x, y):
    """outdoor tap with a pipe, a wet stain and a tin bucket under it"""
    c = lin('9aa3a3'); tube(t, [(x, y, .04), (x, y + .78, .04)], [.02] * 2, [mul(c, .7), c], 4); tube(t, [(x, y + .76, .03), (x, y + .76, .15), (x, y + .69, .165)], [.022, .022, .018], [lin('b58a3a')] * 3, 5, (False, True)); t.box((x - .045, y + .8, .1), (x + .045, y + .815, .12), lin('b58a3a'), 'xXyYzZ'); t.box((x - .01, y + .77, .1), (x + .01, y + .8, .12), lin('b58a3a'), 'xXZ')
    a = [(x, y, .17), (x, y + .3, .17)]; tube(t, a, [.095, .13], [mul(STEEL, .6), STEEL], 8); t.poly(ring((x, y + .26, .17), .122, 8, ((1, 0, 0), (0, 0, 1))), lin('5d7f86'), (0, 1, 0)); tube(t, [(x, y + .29, .17), (x, y + .315, .17)], [.138] * 2, [mul(STEEL, 1.2)] * 2, 8)

def creeper(t, x, y, r, limit):
    """creeping fig: stems that fork up from the ground, small leaves pressed to the plaster, thick at the bottom"""
    tips = [(x + d, y, a, 0) for d, a in ((-.3, 1.9), (-.08, 1.65), (.1, 1.4), (.34, 1.05))]; pts = []
    while tips:
        X, Y, a, g = tips.pop()
        for s in range(10 - 3 * g):
            L = .19; a += (r.random() - .5) * .5 + (1.5 - a) * .08; X2, Y2 = X + L * math.cos(a), Y + L * math.sin(a)
            if not limit(X2, Y2): break
            u, v = -math.sin(a) * .008, math.cos(a) * .008; t.poly([(X - u, Y - v, .008), (X2 - u, Y2 - v, .008), (X2 + u, Y2 + v, .008), (X + u, Y + v, .008)], mul(OAK, .5), OUT); pts.append((X2, Y2, g, a)); X, Y = X2, Y2
            if g < 2 and s in (2, 5): tips.append((X, Y, a + (.75 if r.random() < .5 else -.75), g + 1))
    for X, Y, g, a in pts:
        low = max(0, 1 - (Y - y) / 1.2)
        for k in range(1 + int(1.5 * low + .8 * r.random())):
            q = a + (1 if k % 2 else -1) * (.7 + .7 * r.random()); R = (.125 + .05 * r.random()) * (1 - .12 * g) * (1 + .25 * low); cx, cy = X + (r.random() - .5) * .13, Y + (r.random() - .5) * .13
            d, e = np.array([math.cos(q), math.sin(q)]), np.array([-math.sin(q), math.cos(q)]); z = .012 + .02 * r.random(); A = (cx, cy, z); B = (*(np.array([cx, cy]) + d * R * 1.35), z + .012); M = (*(np.array([cx, cy]) + d * R * .5), z + .03)
            c = mul(LEAF[r.integers(4)], .8 + .35 * r.random())
            for s, f in ((1, 1.0), (-1, .8)): C = (*(np.array([cx, cy]) + d * R * .45 + e * s * R * .62), z + .006); t.poly([A, C, B], [mul(c, .7 * f), mul(c, f), mul(c, 1.12 * f)], OUT, [(*(e * s * .45), 1)] * 3)

def side(t, name, right, g):
    """what one wall gets; L: half its length, x runs to the back on the right wall and to the front on the left one"""
    L, F, y, top = (g['zf'] - g['zb']) / 2, g['foot'], g['y'], g['top']; r = np.random.default_rng(sum(map(ord, name)) + right)
    foot = lambda a, b: not (abs(a[1] - F) < 1e-3 and abs(b[1] - F) < 1e-3) and not (abs(abs(a[0]) - L) < 1e-3 and abs(abs(b[0]) - L) < 1e-3)
    damp = lambda x0, x1, *tops: patch(t, hill(r, x0, x1, F, tops), r, foot)
    corner = lambda s, y0, y1, *w: patch(t, Polygon([(s * L, y0)] + [(s * (L - v), y0 + (y1 - y0) * (i + .5) / len(w) + (r.random() - .5) * .08) for i, v in enumerate(w)] + [(s * L, y1)]).buffer(0), r, foot)
    if name == 'shop_sweet' and right:
        damp(-1.5, .25, .1, .34, .3, .62, .78, .7, .42, .46, .2, .06); crack(t, [(-.72, F + .76), (-.6, F + 1.0), (-.68, F + 1.18), (-.5, F + 1.42), (-.52, F + 1.6)]); crack(t, [(1.1, y + 1.4), (1.2, y + 1.22), (1.16, y + 1.08), (1.3, y + .9)], .012)
    elif name == 'shop_sweet':
        meter(t, .55, y + 1.15, top); corner(-1, F, F + 1.25, .5, .62, .44, .36, .2, .12); crack(t, [(-L + .3, F + 1.05), (-L + .42, F + 1.3), (-L + .36, F + 1.5), (-L + .52, F + 1.72)])
    elif name == 'shop_tea' and right:
        tap(t, 1.0, y); damp(.35, 1.5, .08, .3, .42, .66, .6, .34, .12); crack(t, [(.93, F + .66), (1.02, F + .86), (.95, F + 1.05), (1.1, F + 1.3)])
    elif name == 'shop_tea':
        notices(t, -1.15, y + 1.55, r); damp(-.5, 1.2, .06, .22, .3, .52, .4, .44, .18, .05); crack(t, [(.98, y + 1.55), (1.1, y + 1.38), (1.06, y + 1.2), (1.18, y + 1.0)], .012)
    elif name == 'shop_generic' and right:
        ladder(t, -1.35, .75, y + 1.0); corner(1, F, F + 1.0, .62, .7, .42, .3, .14); crack(t, [(L - .26, F + .85), (L - .4, F + 1.08), (L - .34, F + 1.26), (L - .5, F + 1.5)])
    elif name == 'shop_generic':
        damp(-.1, 1.45, .08, .36, .5, .82, .66, .7, .36, .3, .08); crack(t, [(.5, F + .82), (.62, F + 1.05), (.52, F + 1.22), (.7, F + 1.5), (.66, F + 1.7)])
    elif name == 'shop_bimo' and right:
        creeper(t, .75, y, r, lambda X, Y: X < L - .08 and Y < y + 2.75 and not (X < .02 and Y > y + 1.5)); damp(-1.35, -.35, .06, .28, .24, .46, .3, .08)
    else:
        corner(-1, F, F + 1.1, .75, .6, .66, .4, .16); crack(t, [(-L + .4, F + .95), (-L + .55, F + 1.2), (-L + .46, F + 1.38), (-L + .62, F + 1.62)]); damp(.35, 1.25, .05, .2, .34, .26, .06)

OLD = {0: (-.84, .5, 1.0, .75), 1: (1.125, 2.3, .9, .7), 2: (-1.085, .35, .75, .95), 3: (.825, 1.95, 1.05, .6)}   # where oldhouses.py put its patches (x, y, width, height); 0 and 2 count from the cement band
KIND = {'shop_sweet': (0, 3), 'shop_tea': (1, 2), 'shop_generic': (2, 1), 'shop_bimo': (3, 0)}

def build(name, src, dst):
    g = walls(src); g['top'] = g['y'] + 3.36; zm = (g['zb'] + g['zf']) / 2; m = Part()
    for turn, right in ((1, True), (3, False)): t = Part(); side(t, name, right, g); on(m, t, turn, ((1 if right else -1) * g['w'], 0, zm))
    def old(lo, hi):
        if hi[0] - lo[0] > .002: return False                 # patches are flat on the wall
        x = lo[0]; s = 1 if x > 0 else -1; k = KIND[name][0 if s > 0 else 1]; cx, cy, w, h = OLD[k]; cy += g['foot'] if k in (0, 2) else g['y']; cz = zm - s * cx
        return -.001 < abs(x) - g['w'] < .0065 and lo[2] > cz - w * .72 and hi[2] < cz + w * .72 and lo[1] > cy - h * .72 and hi[1] < cy + h * .72
    save(src, dst, {'body_1': m}, {'body_1': old}, {}); print('  added', len(m.I) // 3)

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DIR
    for n in KIND: build(n, os.path.join(src, n + '.glb'), os.path.join(out, n + '.glb'))
