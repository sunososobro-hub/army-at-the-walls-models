"""Betel palm, giant taro, rice and river stones, second round (ticket 329). Replaces the four shapes of the same name in tropics.py.
  python3 tools/nature/countryside.py <folder with the old files> [name]      needs numpy
Vertex colours only. Every shape is stretched to the outer box of the old file; _mid and _far come from the same plan as the near one."""
import json, math, os, random, sys
import numpy as np
from coast import A, OUT, Part, UP, around, unit
from tropics import C, arch, save, stem

def two(p, pts, col, under=1.0):
    """a flat piece (fan of corners) seen from both sides; under: brightness of the lower face"""
    f, b = p.group(), p.group()
    for i in range(1, len(pts) - 1):
        k = (0, i, i + 1); p.tri(*[pts[a] for a in k], f, [col[a] for a in k]); p.tri(*[pts[a] for a in k[::-1]], b, [col[a] * under for a in k[::-1]])

# ---------- betel palm ----------
def betel_palm(q):
    rnd, p = random.Random(3), Part(); H = 7.35; n = (7, 5, 4)[q]; bend = lambda y: A(.07 * math.sin(y * .45), y, .04 * math.sin(y * .7)); rad = lambda y: .085 + .03 * (1 - y / H) + .05 * math.exp(-y * 3.2)
    pale, scar = C(.33, .32, .27), C(.13, .12, .09)
    if q == 2: stem(p, [bend(0), bend(H * .5), bend(H)], [rad(.4), rad(H * .5), rad(H)], n, [C(.2, .19, .15), C(.27, .26, .21), C(.22, .25, .14)])
    else:                                               # each internode ends in a thin dark leaf scar
        ys = [0, .12]; m = (12, 7)[q]
        for i in range(1, m + 1): ys += [H * (i / m) ** .93 - (.055, .09)[q], H * (i / m) ** .93]
        tone = lambda y: pale * (.62 + .38 * min(1, y / 1.6)) * (1 - .25 * y / H) + C(0, .03, 0) * (y / H) ** 3
        pts = [bend(y) for y in ys]; g = p.group(); R = [[c + around(2 * math.pi * k / n) * rad(y) * (1.05 if i % 2 and i > 1 else 1) for k in range(n)] for i, (c, y) in enumerate(zip(pts, ys))]
        for i in range(len(R) - 1):
            for k in range(n): o = (k + 1) % n; a, b = (scar, scar) if i % 2 == 0 and i else (tone(ys[i]) * (.8 if i else .55), tone(ys[i + 1])); p.quad(R[i][k], R[i][o], R[i + 1][o], R[i + 1][k], g, [a, a, b, b])
    top = bend(H); G0, G1 = C(.10, .25, .06), C(.17, .33, .07)
    if q == 2: stem(p, [top, top + A(0, 1.2, 0)], [.13, .05], n, [G0, G1])
    else: stem(p, [top - A(0, .02, 0), top + A(0, .14, 0), top + A(.01, .65, 0), top + A(.02, 1.25, 0)], [.098, .145, .125, .05], n, [G0 * .7, G0, G1, G1 * .8])
    heart = top + A(.02, 1.16, 0)
    for k in range((10, 10, 8)[q]):                       # feather leaves: the young ones stand, the old ones hang
        a = k * 2.4 + .3; age = (k % 5) / 4; L = 2.05 - .1 * age; col = C(.035, .135, .022) * (1.3 - .35 * age); m = (5, 3, 5)[q]
        rib = arch(heart - A(0, .1 * age, 0), a, L, 1.45 - .95 * age, .55 + 1.15 * age, m); d = around(a); side = unit(np.cross(d, UP))
        stem(p, rib, [.04 * (1 - .85 * i / m) for i in range(m + 1)], 3, [C(.16, .27, .06), *[col * 1.5] * m]) if q < 2 else None
        N = (12, 8, 1)[q]
        if q == 2:                                       # far: five broad teeth a side
            for i in range(m):
                for e in (1, -1): two(p, [rib[i], (rib[i] + rib[i + 1]) / 2 + (side * e * .85 + d * .5) * .62 * (1.08 - i / m * .6) - UP * .3, rib[i + 1]], [col, col * 1.15, col * 1.35], .8)
            continue
        for j in range(N):
            t = .16 + .84 * (j + .5) / N; x = t * m; i = min(int(x), m - 1); r = rib[i] + (rib[i + 1] - rib[i]) * (x - i); f = unit(rib[i + 1] - rib[i])
            l = .72 * (math.sin(min(1, .22 + t * .95) * math.pi * .93) * .8 + .28); w = (.062, .1)[q]
            for s in (1, -1):
                c = col * rnd.uniform(.82, 1.2); e = r + (side * s * .86 + f * .5) * l * .55 + UP * (.05 - .06 * age) * l; tip = r + (side * s * .95 + f * .8) * l + UP * rnd.uniform(-.62, -.4) * l
                P = [e + f * w * .75, r - f * w * .45, e - f * w * .75, tip]
                if q: P = [r - f * w * .6, tip + UP * .12 * l, r + f * w * 1.1]
                two(p, P, [c * 1.1, c * .75, c, c * 1.45] if not q else [c * .8, c * 1.45, c], .8)
    # bunches under the green sheath: branching stalks with nuts, orange below, green above
    for b in range((3, 3, 2)[q]):
        a = b * 2.1 + .5; d = around(a); root = top + d * .09 + A(0, .05, 0)
        if q < 2: stem(p, [root, root + d * .2 + A(0, -.02, 0), root + d * .3 + A(0, -.24, 0)], [.022, .018, .008], 3, [C(.3, .33, .08)] * 3)
        for k in range((8, 4, 1)[q]):
            h = k / (8, 4, 1)[q]; s = (.055, .075, .13)[q]; c = root + d * (.27 + .02 * math.sin(k)) + around(k * 2.4) * (.085 * (1 - .5 * h) if q < 2 else 0) + A(0, -.06 - .36 * h if q < 2 else -.2, 0)
            col = C(.62, .20, .015) if (k + b) % 4 or q == 2 else C(.22, .33, .04); g = p.group(); ring = [c + around(a + 2 * math.pi * i / 3) * s for i in range(3)]
            for i in range(3): p.tri(c + UP * s * 1.3, ring[i], ring[(i + 1) % 3], g, [col * 1.3, col, col]); p.tri(c - UP * s * 1.3, ring[(i + 1) % 3], ring[i], g, [col * .55, col, col])
    return p

# ---------- giant taro ----------
HALF = [[(-.34, .20), (-.20, .42), (.06, .50), (.30, .46), (.56, .33), (.80, .16), (1, 0)], [(-.32, .22), (-.12, .46), (.22, .48), (.60, .30), (1, 0)], [(-.30, .24), (.10, .50), (.55, .32), (1, 0)]]

def taro_leaf(p, j, d, l, tilt, droop, col, q, rnd, vein=True):
    """arrow-shaped blade hung at j; its tip leans along d and sinks, two lobes reach back past the stalk"""
    side = unit(np.cross(d, UP)); ph = rnd.uniform(0, 6)
    def at(u, w, s):
        a = tilt - droop * max(u, 0); up = math.sin(tilt) * u * l - droop * .62 * max(u, 0) ** 2 * l if u > 0 else -.32 * u * l
        return j + d * u * l * (math.cos(a) * .25 + .75) + side * s * w * l + UP * (up + l * (.34 * w - .62 * w * w) + (l * .035 * math.sin(u * 13 + ph + s) if w > .3 and q == 0 else 0))
    H = HALF[q]
    for s in (1, -1):
        E = [at(u, w, s) for u, w in H]; I = [at(max(0, u - .06) if u < 1 else 1, 0, s) for u, _ in H]; g, b = p.group(), p.group()
        M = [at((u + max(0, u - .06)) / 2 + .02, w * .52, s) for u, w in H] if q == 0 else None
        ce = [col * (.72 if i % 2 else 1.22) for i in range(len(H))]; ci = [col * 1.55] * len(H); cm = [col * (.85 if i % 2 else 1.5) for i in range(len(H))]; back = col * .55 + C(.02, .05, .02)
        for i in range(len(H) - 1):
            for X, Y, x, y in (((I, M, ci, cm), (M, E, cm, ce)) if q == 0 else ((I, E, ci, ce),)):
                Q, K = [X[i], Y[i], Y[i + 1], X[i + 1]], [x[i], y[i], y[i + 1], x[i + 1]]; Q, K = (Q[::-1], K[::-1]) if s < 0 else (Q, K)
                p.quad(*Q, g, K); p.quad(Q[0], *Q[:0:-1], b, [back * (1.5 if k is ci[0] else 1.1) for k in (K[0], *K[:0:-1])])   # same diagonal as the front, or the two faces cut through each other
    if vein and q == 0:                                  # the pale midrib, standing just proud of the blade
        P = [at(u, 0, 1) + UP * .008 for u in (0, .24, .5, .74, 1)]; W = [.015, .013, .010, .006, 0]; k = col * .8 + C(.16, .26, .10); g = p.group()
        for i in range(4): p.quad(P[i] + side * W[i], P[i + 1] + side * W[i + 1], P[i + 1] - side * W[i + 1], P[i] - side * W[i], g, [k] * 4, UP)

def giant_taro(q):
    rnd, p = random.Random(5), Part(); n = (10, 9, 6)[q]; stalk = [C(.09, .12, .04), C(.14, .25, .06), C(.20, .34, .09)]
    plan = [(k * 2.4, .36 + .108 * k, .50 - .036 * k) for k in ((0, 1, 2, 3, 4, 5, 6, 7, 8, 9), (0, 1, 2, 3, 4, 5, 6, 7, 9), (1, 2, 4, 6, 8, 9))[q]]   # a spiral, each leaf above the last
    for k, (a, h, out) in enumerate(plan[:n]):
        d = around(a); root = d * .07; j = d * out + UP * h; old = k == 0 and q < 2
        if old: j = d * .5 + UP * .30
        m = root * .5 + j * .5 + UP * h * .10 - d * out * .13
        stem(p, [root, m, j], [.05, .032, .016], (5, 3, 3)[q], stalk if not old else [C(.12, .12, .04), C(.28, .26, .06), C(.36, .30, .07)])
        col = C(.028, .155, .034) * (.8 + .42 * h / 1.3) * rnd.uniform(.92, 1.1)
        taro_leaf(p, j, d, .54 + .2 * h, .12, .95 if h > .6 else .6, C(.33, .27, .035) if old else col, q, rnd, not old)
    if q < 2:                                            # a new leaf still rolled up, and the pale hooded flower
        r = (5, 4)[q]; stem(p, [A(0, 0, 0), A(.03, .85, -.02), A(.05, 1.12, -.03), A(.10, 1.52, -.05)], [.03, .018, .045, .002], r, [stalk[0], stalk[2], C(.11, .36, .06), C(.2, .5, .1)])
        f = A(.20, .62, .30); d = unit(A(.55, 0, .8)); s = unit(np.cross(d, UP)); stem(p, [A(.05, 0, .06), f], [.022, .018], r, [stalk[0], stalk[2]])
        hood = [f, f + s * .06 - d * .03 + UP * .10, f + s * .085 - d * .05 + UP * .26, f + UP * .46 - d * .0, f - s * .085 - d * .05 + UP * .26, f - s * .06 - d * .03 + UP * .10]
        two(p, hood, [C(.2, .34, .1), C(.45, .55, .25), C(.78, .82, .5), C(.8, .8, .45), C(.78, .82, .5), C(.45, .55, .25)], .8)
        stem(p, [f + UP * .03 + d * .02, f + UP * .2 + d * .02, f + UP * .33 + d * .015], [.02, .024, .004], (5, 3)[q], [C(.6, .5, .2)] * 3)
    return p

# ---------- rice ----------
def rice_patch(q):
    """2 x 2 m of rows, tiles edge to edge; ripe: green leaves, ears hanging with their weight"""
    rnd, p = random.Random(12), Part(); low, leaf, gold = C(.05, .13, .02), C(.10, .28, .03), C(.62, .42, .07)
    if q == 2:                                           # far: a flared tuft for every clump, gold ears on half of them
        for i in range(6):
            for j in range(6):
                c = A(-1 + (i + .5) / 3, 0, -1 + (j + .5) / 3) + A(rnd.uniform(-.06, .06), 0, rnd.uniform(-.06, .06)); s = around((i * 2 + j) * 1.05 + rnd.uniform(-.3, .3)) * .17; h = rnd.uniform(.5, .62); t = leaf * rnd.uniform(.6, .95) + gold * .12
                two(p, [c, c + s + UP * h * rnd.uniform(.72, 1), c - s + UP * h], [low * .8, t, t * 1.25])
                if (i + j) % 2 == 0: d = around(i * 1.7 + j); u = unit(np.cross(d, UP)); e = c + UP * h * .97; two(p, [e, e + d * .2 + u * .09 - UP * .2, e + d * .17 - u * .09 - UP * .17], [gold * .55, gold * .8, gold * .7])
        return p
    m = (6, 4)[q]; B = (7, 4)[q]; w = (.0165, .042)[q]
    for i in range(m):
        for j in range(m):
            c = A(-1 + (i + .5) * 2 / m + rnd.uniform(-.05, .05), 0, -1 + (j + .5) * 2 / m + rnd.uniform(-.05, .05)); a0 = rnd.uniform(0, 6.28)
            for k in range(B):                           # leaf: narrow foot, widest where it bends over
                a = a0 + k * 2 * math.pi / B + rnd.uniform(-.3, .3); d = around(a); s = unit(np.cross(d, UP)) * w * rnd.uniform(.85, 1.15); h = rnd.uniform(.40, .60); lean = rnd.uniform(.14, .26)
                t = leaf * rnd.uniform(.75, 1.35); t = t * .55 + gold * .28 if k == 3 else t; mid = c + d * h * lean + UP * h
                two(p, [mid - s, c + d * .02, mid + s, c + d * h * (lean + .42) + UP * h * rnd.uniform(.62, .95)], [t, low, t, t * 1.6], .85)
            for k in range(2):                           # ear: grains in turn left and right down a bowed stalk
                a = a0 + 1.1 + k * 3.0 + rnd.uniform(-.4, .4); d = around(a); s = unit(np.cross(d, UP)); h = rnd.uniform(.50, .58); g = gold * rnd.uniform(.8, 1.15); top = c + d * .10 + UP * h
                bow = lambda t: top + d * (.20 * t) + UP * (.10 * t - .24 * t * t)
                if q: x, y, z = bow(0), bow(.62), bow(1.12); two(p, [y - s * .04, x, y + s * .04, z], [g, leaf, g, g * 1.25], .8); continue
                for u in range(5):
                    t = .16 + u * .135; e = 1 if u % 2 else -1; x, z = bow(t), bow(t + .34); two(p, [x - s * e * .014, (x + z) / 2 + s * e * .034, z], [g * .75, g, g * 1.3], .75)
    return p

# ---------- river stones ----------
SPOTS = [(0, 0, .75, 0), (1.15, .35, .45, 1), (-1.0, .55, .55, 2), (.45, -1.0, .5, 0), (-.7, -.8, .34, 1), (.9, 1.05, .28, 2), (-.15, 1.15, .36, 0), (1.5, -.55, .22, 1), (-1.6, -.15, .24, 2), (.2, .85, .16, 1), (-1.25, 1.2, .18, 0), (1.3, -1.2, .15, 2)]
STONE = [C(.25, .25, .235), C(.30, .265, .21), C(.14, .155, .165)]
WATER = .085

def pebble(p, x, z, r, kind, seg, rows, seed, vein=False, band=True):
    """a water-worn stone cut off flat at the ground: smooth, dark and damp up to one level line, sun-bleached above it"""
    rnd = random.Random(seed); yaw = rnd.uniform(0, 3.1); sx, sz, sy = rnd.uniform(1.0, 1.22), rnd.uniform(.78, .95), rnd.uniform(.86, 1.0); ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    col = STONE[kind] * rnd.uniform(.92, 1.1); H = r * 1.1 * sy; lean, la = rnd.uniform(.05, .16), rnd.uniform(0, 6.28); g = p.group()
    ang = [2 * math.pi * k / seg for k in range(seg)]
    if vein: i = seg // 5; ang = ang[:i + 1] + [ang[i] + .16] + ang[i + 1:]; o = i + 1 + seg // 2; ang = ang[:o + 1] + [ang[o] + .13] + ang[o + 1:]; V = {i, o}
    def at(t, a):                                        # t: 0 top .. 1 ground
        th = t * 2.28; k = 1 + .07 * math.sin(2 * a + ph[0]) * math.sin(th) + .045 * math.sin(3 * a + ph[1] + th) + .03 * math.sin(5 * a + ph[3])
        c, s = math.cos(th), math.sin(th); X, Z = r * sx * s * k * (1 + .10 * c) * math.sin(a), r * sz * s * k * math.cos(a); y = H * (c + .651) / 1.651 * (1 + lean * s * math.sin(a + la) * (c > -.3) * min(1, (c + .3) * 2))
        return A(x + X * math.cos(yaw) + Z * math.sin(yaw), max(0, y), z - X * math.sin(yaw) + Z * math.cos(yaw))
    wl = min(WATER, H * .4); T = [(i / rows) ** .85 for i in range(1, rows)]
    def level(a):
        lo, hi = 0, 1
        for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if at(m, a)[1] > wl * (1 + .10 * math.sin(3 * a + ph[1])) else (lo, m)
        return lo
    rim = [level(a) for a in ang]; top = at(0, 0); R = [[at(t * l, a + (.10 * math.sin(4 * t + ph[2]) if vein else 0)) for a, l in zip(ang, rim)] for t in T] + ([[at(l, a) for a, l in zip(ang, rim)]] if band else []) + [[at(1, a) for a in ang]]
    n = len(ang); shade = lambda i, k: col * (1.42 - .5 * i / rows) * (1 + .09 * math.sin(k * 2.7 + ph[0] + i * 1.9))
    white = C(.62, .60, .54); wet, foot = col * C(.42, .44, .42), col * .22
    for k in range(n):
        o = (k + 1) % n; v = vein and k in V; c0, c1 = (white, white) if v else (None, None)
        p.tri(top, R[0][k], R[0][o], g, [white if v else shade(0, 0), white if v else shade(1, k), white if v else shade(1, o)])
        for i in range(len(R) - 2):
            K = [shade(i + 1, k), shade(i + 2, k), shade(i + 2, o), shade(i + 1, o)] if not v else [white * (1 - .08 * i)] * 4
            p.quad(R[i][k], R[i + 1][k], R[i + 1][o], R[i][o], g, K)
        w = [white * .5] * 2 if v else [wet] * 2 if band else [shade(rows - 1, k), shade(rows - 1, o)]; p.quad(R[-2][k], R[-1][k], R[-1][o], R[-2][o], g, [w[0], foot, foot, w[1]])
    b = p.group(); [p.tri(R[-1][0], R[-1][k + 1], R[-1][k], b, [foot] * 3) for k in range(1, n - 1)] if seg > 13 else None

def river_rocks(q):
    p = Part()
    for i, (x, z, r, kind) in enumerate(SPOTS[:(12, 9, 5)[q]]):
        big = r > .4; seg, rows = (((14, 5) if r > .5 else (12, 4)) if big else (9, 3), (9, 3) if r > .4 else (7, 2), (6, 3))[q]; pebble(p, x, z, r, kind, seg, rows, 40 + i, q < 2 and i in ((2, 4, 7), (2,), ())[q], q == 0 or q == 1 and r > .4)
    if q == 0:                                           # gravel washed into the gaps
        for i, (x, z, r) in enumerate([(.62, .62, .10), (.55, 1.32, .08), (-.55, .98, .09), (-.95, -.2, .10), (-.35, -1.12, .09), (.98, -.45, .11), (1.02, -.95, .07), (-1.45, .85, .08), (.5, -.55, .08), (-.98, -1.12, .07), (1.55, .0, .08), (-.55, 1.35, .06), (1.35, .85, .07), (.05, -1.35, .07)]): pebble(p, x, z, r, i % 3, 5, 2, 70 + i, band=False)
    return p

# ---------- write ----------
def box(path):
    d = open(path, 'rb').read(); a = json.loads(d[20:20 + int.from_bytes(d[12:16], 'little')])['accessors']; b = next(x for x in a if 'min' in x); return A(*b['min']), A(*b['max'])

def fit(p, lo, hi, centred):
    """stretch to the old outer box; plants keep their foot on the origin, patches are moved too"""
    X = np.array([v for P, _, _ in p.t for v in P]); a, b = X.min(0), X.max(0); s = (hi - lo) / (b - a); off = A(0, 0, 0) if centred else lo - a * s
    p.t = [([v * s + off for v in P], g, c) for P, g, c in p.t]; return s

if __name__ == '__main__':
    old, only = sys.argv[1], sys.argv[2:]; path = os.path.join(OUT, '../index.json'); text = open(path).read(); items = (index := json.loads(text))['categories']['nature']['items']
    for f in (betel_palm, giant_taro, rice_patch, river_rocks):
        name = f.__name__
        if only and name not in only: continue
        for q, tail in enumerate(('', '_mid', '_far')):
            lo, hi = box(f'{old}/{name}{tail}.glb'); p = f(q); s = fit(p, lo, hi, f in (betel_palm, giant_taro)); print('stretch', s.round(2), end=' '); tris, size = save(name + tail, p)
            if q == 0: items[name].update(tris=tris, size=size)
    open(path, 'w').write(json.dumps(index, ensure_ascii=False, indent=1) + ('\n' if text.endswith('\n') else ''))
