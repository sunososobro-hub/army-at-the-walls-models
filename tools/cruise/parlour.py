"""Slot machine, stage curtain, painted flat, sun lounger, theatre seat (#151): the near model and its light copy (`_mid`) are both built here, never thinned by a machine.
python3 tools/cruise/parlour.py [name ...]      python3 tools/cruise/parlour.py textures   (repaints seascape_c and reels_c)
Same origin, outer size, node names and materials as the first set in shapes.py / ship.py. The lounger has no light copy, so it is a light model itself."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import ship
import json, time; from ship import ROOT, sn, cs, pi, lin
LEI = 'furniture/leisure'; S = {}
def shape(mid=True):
    def d(f): S[f.__name__] = (f, mid); return f
    return d
A = lambda p: np.asarray(p, float)

# ---------- helpers: uv by the main direction of each face, wood grain along `grain`, `k` = metres per tile
def put(m, mat, Q, grain='y', k=None, ang=45, ax=None):
    Q = A(Q); k = k or MATS[mat].get('m', 1); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); ax = np.abs(n).argmax(1) if ax is None else np.full(len(Q), ax); g = 'xyz'.find(grain); U = np.zeros((*Q.shape[:2], 2))
    if grain == 'long':                                                          # wood runs along each face, as a joiner cuts it
        e = Q.max(1) - Q.min(1)
        for i, G in enumerate('xyz'): w = e.argmax(1) == i; put(m, mat, Q[w], G, k, ang) if w.any() else None
        return
    for a in range(3):
        o = [i for i in range(3) if i != a]; v = g if g != a else o[1]; u = [i for i in o if i != v][0]; w = ax == a; U[w] = np.stack([Q[w][..., u], Q[w][..., v]], -1) / k
    m.quads(mat, Q, U + m.rng.random(2), ang)
def loft(m, mat, R, caps=(1, 1), close=True, grain=None, k=None, ang=45, out=None, ax=None):
    """skin over rings of points; turned so that it faces outwards (or towards `out`, a direction)"""
    R = A(R); C = np.concatenate([R, R[:, :1]], 1) if close else R; Q = np.stack([C[:-1, :-1], C[:-1, 1:], C[1:, 1:], C[1:, :-1]], 2).reshape(-1, 4, 3)
    nq = len(Q)
    for on, r, rev in ((caps[0], C[0], 1), (caps[1], C[-1], 0)):
        if on:
            c = r[:-1].mean(0) if on == 1 else A(on); q = []; n = len(r) - 1       # two edges of the rim per face
            for i in range(0, n - n % 2, 2): q.append([r[i], r[i + 1], r[i + 2], c])
            if n % 2: q.append([r[n - 1], r[n], c, c])
            q = A(q); Q = np.concatenate([Q, q[:, ::-1] if rev else q])
    n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); s = (n @ A(out)).sum() if out is not None else (n * (Q.mean(1) - R.reshape(-1, 3).mean(0))).sum()
    Q = Q if s > 0 else Q[:, ::-1]; put(m, mat, Q[:nq], grain or ('long' if mat in ('Mahogany', 'Wood', 'Teak') else 'y'), k, ang, ax); put(m, mat, Q[nq:], grain or 'y', k, ang) if len(Q) > nq else None
def bx(m, mat, x, y, z, w, h, d, skip='', grain=None, k=None):
    """plain box; `skip` names faces nobody sees: x X y Y z Z (small = minus side)"""
    s = A([w, h, d]) / 2; Q = []; grain = grain or 'xyz'[int(np.argmax(s))]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for sg, nm in ((-1, 'xyz'[a]), (1, 'XYZ'[a])):
            if nm in skip: continue
            q = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v = np.zeros(3); v[a] = sg * s[a]; v[b] = i * s[b]; v[c] = j * s[c]; q.append(v + [x, y, z])
            Q.append(q if sg > 0 else q[::-1])
    put(m, mat, Q, grain, k)
def rloop(w, d, r, n):
    """rounded rectangle, half sizes w and d, n points per corner"""
    return [(sx * (w - r) + r * sn(a + b), sz * (d - r) + r * cs(a + b)) for sx, sz, b in ((1, 1, 0), (1, -1, pi / 2), (-1, -1, pi), (-1, 1, 3 * pi / 2)) for a in (lin(0, pi / 2, n) if n > 1 else [pi / 4])]
def tower(m, mat, prof, r=.012, n=2, x=0, z=0, caps=(0, 1), **kw): loft(m, mat, [[(x + a, y, z + b) for a, b in rloop(w, d, r, n)] for w, d, y in prof], caps, **kw)
def frame(m, mat, x, y, z, w, h, steps, cap=None, ck=None, **kw):
    """picture-frame moulding facing +z: steps (inset, dz) from the outside in; `cap` = material of the field inside"""
    L = lambda i, dz: [(x + a * (w / 2 - i), y + b * (h / 2 - i), z + dz) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; R = [L(*q) for q in steps]; loft(m, mat, R, (0, 0), out=(0, 0, 1), ang=30, **kw) if len(R) > 1 else None
    if cap: put(m, cap, [R[-1]], k=ck)
def dome(m, mat, x, y, z, r, h, seg=8, sz=(1, 1), rows=((1, 0), (.75, .66), (0, 1)), ang=80, k=None):
    """a stud or button facing +z"""
    a = np.arange(seg) / seg * 2 * pi; loft(m, mat, [np.stack([x + r * q * cs(a) * sz[0], y + r * q * sn(a) * sz[1], np.full(seg, z + h * t)], 1) for q, t in rows[:-1]], (0, (x, y, z + h * rows[-1][1])), out=(0, 0, 1), ang=ang, k=k)
def rod(m, mat, pts, r, seg=6, caps=(1, 1), sq=(1, 1), up=(1, 0, 0), k=None, grain=None, ang=60, turn=0):
    """bar along a path with an oval or (seg=4) square section; r may change along it"""
    p = A(pts); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t, A(up)); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u); r = np.broadcast_to(r, len(p)); a = np.arange(seg) / seg * 2 * pi + turn
    loft(m, mat, [p[i] + r[i] * (np.outer(cs(a), u[i]) * sq[0] + np.outer(sn(a), w[i]) * sq[1]) for i in range(len(p))], caps, ang=ang, k=k, grain=grain)

# ---------- theatre seat
def seat_back(k, n):
    """outline of the back, `k` inside the rim: up the left side, over the arch, down the right"""
    a = lin(0, pi, n); return [(-(.268 - k), k - .02), (-(.282 - k), .2)] + [(-(.288 - k) * cs(t), .40 + (.185 - k) * sn(t) ** .8) for t in a] + [(.282 - k, .2), (.268 - k, k - .02)]
@shape()
def theatre_seat(m, lite):
    n = 11 if lite else 21
    for s in (-1, 1):
        x = s * .3; e = [(.10, .185), (.165, .25), (.2, .36), (.232, .50), (.228, .56), (-.2, .56), (-.205, .44), (-.19, .30), (-.14, .185)]; c = A(e).mean(0)
        ring = lambda q, dx: [(x + s * dx, c[1] + (y - c[1]) * q, c[0] + (z - c[0]) * q) for z, y in e]
        loft(m, 'Mahogany', [ring(1, -.018), ring(1, .012), ring(.96, .018), ring(.84, .018), ring(.80, .011)], (1, 1), ang=30)
        with m.at(s * .311, .37, .015, rot('y', 90 * s)): dome(m, 'Brass', 0, 0, 0, .03, .013, 8 if lite else 14, rows=((1, 0), (.95, .5), (.55, .55), (0, 1)), k=2)
        # cast iron: two spread feet joined by an arch
        P = [(.205, .02), (.165, .055), (.125, .125), (.06, .182), (-.05, .182), (-.13, .125), (-.185, .055), (-.235, .02)]; P = P if lite else [tuple(q) for q in np.stack([np.interp(lin(0, 7, 15), range(8), A(P)[:, i]) for i in (0, 1)], 1)]
        rod(m, 'Iron', [(x, y, z) for z, y in P], .024, 4, sq=(.8, 1.1), turn=pi / 4, ang=40)
        for z in (.195, -.21): m.box('Iron', x, .012, z, .06, .024, .085, .006) if not lite else bx(m, 'Iron', x, .012, z, .06, .024, .085, 'y')
        # arm: a rounded rail that rolls down at the front, with a velvet pad
        q = [(-.215, .578, .8), (-.12, .588, 1), (.08, .592, 1.08), (.18, .588, 1.1), (.235, .572, 1.02), (.258, .545, .7)]; rod(m, 'Mahogany', [(x - s * .002, y, z) for z, y, _ in q], [.0275 * w for *_, w in q], 8 if lite else 12, sq=(.85, 1), grain='z')
        q = [(-.16, .606, .55), (-.13, .61, .9), (0, .614, 1), (.13, .612, .95), (.175, .604, .5)]; rod(m, 'Velvet', [(x - s * .002, y, z) for z, y, _ in q], [.022 * w for *_, w in q], 6 if lite else 10, sq=(.8, 1), k=1.2, ang=85)
    with m.at(0, .42, -.2, rot('x', -13)):
        ring = lambda k, z: [(a, b, z) for a, b in seat_back(k, n)]
        loft(m, 'Mahogany', [ring(.05, -.022), ring(.006, -.026), ring(0, -.018), ring(0, .02), ring(.01, .034), ring(.034, .036), ring(.046, .02)], (0, 0), out=None, ang=38)
        put(m, 'Mahogany', [[(-.24, .02, -.021), (-.24, .47, -.021), (.24, .47, -.021), (.24, .02, -.021)]]); loft(m, 'Mahogany', [ring(.045, -.0205)], (0, (0, .3, -.034)), out=(0, 0, -1), ang=80)
        # buttoned velvet: a button on every second crossing of the lattice, the cloth swells between them
        st = 2 if lite else 4; NX, NY = 6, 7; a, b = lin(0, NX, NX * st + 1), lin(0, NY, NY * st + 1); G = []
        for q in b:
            v = q / NY; row = []
            for p in a:
                u = 2 * p / NX - 1; top = .40 + .162 * max(1 - abs(u) ** 2.6, 0) ** .5; edge = max((1 - abs(u) ** 5) * (1 - abs(2 * v - 1) ** 7), 0) ** .6; puff = abs(sn(pi * (p + q) / 2) * sn(pi * (p - q) / 2)) ** .6
                row.append((u * .262, .012 + v * (top - .012), .010 + edge * (.032 + (.038 if lite else .032) * puff)))
            G.append(row)
        loft(m, 'Velvet', G, (0, 0), False, ax=2, k=1.2, ang=85, out=(0, 0, 1))
        for i in range(1, NX):
            for j in range(1, NY):
                if (i + j) % 2 == 0: g = G[j * st][i * st]; dome(m, 'Velvet', g[0], g[1], g[2] - .002, .013 if lite else .0095, .009, 5 if lite else 7, k=1.2, rows=((1, 0), (0, 1)) if lite else ((1, 0), (.75, .66), (0, 1)))
        # carved shell on the crown
        k = 11 if lite else 21; t = lin(-.12, pi + .12, k); w = np.where(np.arange(k) % 2, 1, .84); R = lambda f, z, h: [(f * .062 * cs(q) * g, .575 + f * .07 * sn(q) * g, z + h * (g > .9)) for q, g in zip(t, w)]
        for sg in (1, -1): loft(m, 'Mahogany', [R(1, 0, 0), R(.94, sg * .016, sg * .008), R(.3, sg * .026, 0), R(.02, sg * .034, 0)], (0, 0), False, out=(0, 0, sg), ang=35)
        for s in (-1, 1): rod(m, 'Mahogany', [(s * .05, .588, .02), (s * .1, .583, .026), (s * .15, .555, .028), (s * .185, .52, .028)], [.012, .012, .009, .004], 5 if lite else 8, up=(0, 0, 1), caps=(0, 1))
    with m.part('seat', (0, .4, -.14)):
        m.box('Mahogany', 0, .385, .04, .55, .035, .42, .012); c = 3 if lite else 6; loop = lambda i, y: [(a, y, b + .045) for a, b in rloop(.2725 - i, .205 - i, .045 - min(i, .02), c)]
        loft(m, 'Velvet', [loop(.012, .40), loop(0, .415), loop(0, .455), loop(.012, .474), loop(.05, .486), loop(.12, .492)], (0, (0, .494, .045)), k=1.2, ang=80)
        L = loop(-.001, .455); L = L[-c:] + L[:c] if False else [q for q in L if q[2] > .05]; L = sorted(L, key=lambda q: q[0]); rod(m, 'Gold', L, .005, 4, up=(0, 1, 0), caps=(0, 0))
        tuft = [(-.13, .06), (0, .06), (.13, .06)]; [dome_up(m, 'Velvet', a, .4905, b, .011, .006, 5 if lite else 8) for a, b in tuft]
def dome_up(m, mat, x, y, z, r, h, seg):
    with m.at(x, y, z, rot('x', -90)): dome(m, mat, 0, 0, 0, r, h, seg, k=1.2)

# ---------- slot machine
def arch(k, n, y0, cy, hw=.232, h=.205): return [(-(hw - k), y0 + k)] + [(-(hw - k) * cs(t), cy + (h - k) * sn(t)) for t in lin(0, pi, n)] + [(hw - k, y0 + k)]
@shape()
def slot_machine(m, lite):
    c = 2 if lite else 4; B = 2.2                                                                      # B: spread the brass map wide, small it looks like rust
    tower(m, 'Mahogany', [(.33, .28, 0), (.33, .28, .045), (.315, .265, .055), (.302, .252, .075), (.29, .24, .085), (.29, .24, .748), (.302, .252, .765), (.32, .27, .778), (.325, .275, .79), (.325, .275, .812), (.312, .262, .825)], .012, c, ang=35)
    frame(m, 'Mahogany', 0, .42, .24, .5, .6, [(0, 0), (.006, .012), (.03, .014), (.045, .002), (.05, .001)]); frame(m, 'Mahogany', 0, .42, .241, .4, .5, [(.022, 0), (.05, .012)], 'Mahogany')
    frame(m, 'Brass', 0, .42, .2415, .4, .5, [(0, 0), (.003, .004), (.011, .004), (.014, 0)], k=B)
    with m.at(0, .42, .253): put(m, 'Brass', [[(-.05, 0, 0), (0, -.075, 0), (0, 0, .012), (0, 0, .012)], [(0, -.075, 0), (.05, 0, 0), (0, 0, .012), (0, 0, .012)], [(.05, 0, 0), (0, .075, 0), (0, 0, .012), (0, 0, .012)], [(0, .075, 0), (-.05, 0, 0), (0, 0, .012), (0, 0, .012)]], k=B, ang=10)
    for s in (-1, 1):
        with m.at(s * .29, .42, 0, rot('y', 90 * s)): frame(m, 'Mahogany', 0, 0, 0, .4, .6, [(0, 0), (.006, .012), (.03, .014), (.045, .002)]); frame(m, 'Mahogany', 0, 0, .001, .31, .51, [(.02, 0), (.045, .01)], 'Mahogany')
    with m.at(0, .42, -.24, rot('y', 180)):                                                              # service door with louvres
        frame(m, 'Mahogany', 0, 0, 0, .46, .6, [(0, 0), (.004, .012), (.03, .012), (.036, .002)]); dome(m, 'Brass', -.19, 0, .012, .014, .008, 6, k=B)
        for i in range(5): y = .07 + i * .036; put(m, 'Mahogany', [[(-.15, y, .018), (.15, y, .018), (.15, y + .03, .002), (-.15, y + .03, .002)], [(-.15, y, .001), (.15, y, .001), (.15, y, .018), (-.15, y, .018)]], 'x')
    # cast case: lower box
    tower(m, 'Brass', [(.262, .222, .822), (.262, .222, .842), (.25, .21, .852), (.24, .2, .866), (.24, .2, 1.185), (.25, .21, 1.197), (.26, .22, 1.205), (.26, .22, 1.222), (.24, .2, 1.234)], .03, 3 if lite else 5, k=B, ang=40)
    E = [(0, 0), (.004, .01), (.014, .01), (.02, .003)]
    frame(m, 'Brass', 0, 1.026, .2, .42, .3, E, 'RedEnamel', 1.6, k=B)
    for s in (-1, 1):
        with m.at(s * .24, 1.026, 0, rot('y', 90 * s)): frame(m, 'Brass', 0, 0, 0, .32, .3, E, 'RedEnamel', 1.6, k=B)
    with m.at(0, 1.02, -.2, rot('y', 180)): frame(m, 'Brass', 0, 0, 0, .38, .28, [(0, 0), (.004, .006), (.012, .006), (.016, .001)], k=B); [dome(m, 'Steel', x, y, .003, .009, .005, 6) for x in (-.165, .165) for y in (-.115, .115)]
    # star in a ring, coin plate, payout mouth, cup
    q = 14 if lite else 24; a = np.arange(q) / q * 2 * pi; R = lambda r, z: np.stack([r * cs(a), 1.075 + r * sn(a), np.full(q, .2 + z)], 1); loft(m, 'Brass', [R(.078, .002), R(.074, .014), R(.064, .014), R(.06, .004)], (0, 0), out=(0, 0, 1), k=B, ang=40)
    a = np.arange(10) / 10 * 2 * pi; r = np.where(np.arange(10) % 2, .024, .056); P = np.stack([r * sn(a), 1.075 + r * cs(a), np.full(10, .204)], 1); T = A([(0, 1.075, .224)]); put(m, 'Brass', [[P[i], T[0], T[0], P[(i + 1) % 10]] for i in range(10)], k=B, ang=8)
    for s in (-1, 1): frame(m, 'Brass', s * .145, 1.1, .203, .062, .1, [(0, 0), (.004, .009)], 'Brass', B, k=B); dome(m, 'Steel', s * .145, 1.066, .212, .008, .005, 6)
    bx(m, 'Black', .145, 1.105, .2115, .007, .038, .003, 'z'); dome(m, 'RedEnamel', -.145, 1.108, .212, .014, .012, 8 if lite else 12, k=1.6)
    frame(m, 'Brass', 0, .925, .203, .2, .086, [(0, 0), (.004, .012), (.014, .012), (.018, .002)], 'Black', k=B)
    q = 9 if lite else 17; a = lin(-pi / 2, pi / 2, q); loft(m, 'Brass', [[(r * sn(t), y, .2 + r * .68 * cs(t)) for t in a] for r, y in ((.06, .852), (.11, .858), (.134, .885), (.14, .908), (.134, .913), (.122, .9), (.09, .876), (.0, .872))], (0, 0), False, k=B, ang=50)
    # head: arched case
    n = 13 if lite else 25; y0, cy = 1.232, 1.64; ring = lambda k, z: [(a, b, z) for a, b in arch(k, n, y0, cy)]
    loft(m, 'Brass', [ring(.012, -.2), ring(0, -.188), ring(0, -.12), ring(-.008, -.114), ring(-.008, -.098), ring(0, -.092), ring(0, .04), ring(-.008, .046), ring(-.008, .062), ring(0, .068), ring(0, .128), ring(.006, .138), ring(.022, .138), ring(.03, .12)], ((0, 1.5, -.2), (0, 1.5, .12)), k=B, ang=40)
    with m.at(0, 1.45, -.2, rot('y', 180)): frame(m, 'Brass', 0, 0, 0, .34, .34, [(0, 0), (.004, .006), (.012, .006), (.016, .001)], k=B)
    # sunburst
    k = 7 if lite else 11; t = lin(0, pi, 2 * k + 1); pt = lambda r, f, z: ((.198 * f) * -cs(r), 1.628 + .168 * f * sn(r), z)
    for i in range(2 * k):
        a, b = t[i], t[i + 1]; h = (a + b) / 2
        if i % 2: put(m, 'RedEnamel', [[pt(b, .28, .124), pt(b, 1, .124), pt(a, 1, .124), pt(a, .28, .124)]], k=1.6)
        else: put(m, 'Brass', [[pt(h, .28, .15), pt(h, 1, .134), pt(a, 1, .122), pt(a, .28, .122)], [pt(b, .28, .122), pt(b, 1, .122), pt(h, 1, .134), pt(h, .28, .15)]], k=B, ang=8)
    a = lin(0, pi, 9 if lite else 15); loft(m, 'Brass', [[(-r * cs(t), 1.628 + r * .9 * sn(t), z) for t in a] for r, z in ((.062, .12), (.058, .146), (.03, .158), (0, .162))], (0, 0), False, out=(0, 0, 1), k=B, ang=50)
    rod(m, 'Brass', [(-.206, 1.618, .128), (.206, 1.618, .128)], .015, 6 if lite else 10, up=(0, 1, 0), caps=(1, 1), k=B)
    m.lathe('Brass', [(.05, 1.838), (.046, 1.85), (.022, 1.858), (.018, 1.868), (.034, 1.884), (.036, 1.9), (.024, 1.92), (0, 1.93)], 8 if lite else 14, 0, 0, -.03)
    # reels: three drums behind glass
    put(m, 'Black', [[(-.175, 1.35, .1215), (.175, 1.35, .1215), (.175, 1.55, .1215), (-.175, 1.55, .1215)]]); rr = 6 if lite else 12; b = lin(-1, 1, rr + 1)
    for i in range(3): x0 = -.165 + i * .111; U = lambda q: (i + q) / 3; m.grid('Reels', [[(x, 1.45 + .088 * v, .122 + .034 * (1 - v * v) ** .7) for x in (x0, x0 + .108)] for v in b], uv=A([[(U(.03), .5 + .5 * v), (U(.99), .5 + .5 * v)] for v in b]), ang=80)
    frame(m, 'Brass', 0, 1.45, .12, .4, .256, [(0, 0), (.004, .034), (.012, .042), (.024, .042), (.032, .034), (.036, .012)], k=B); m.quads('Glass', [[(-.165, 1.358, .157), (.165, 1.358, .157), (.165, 1.542, .157), (-.165, 1.542, .157)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    put(m, 'Brass', [[(x - .004, 1.36, .1555), (x + .004, 1.36, .1555), (x + .004, 1.54, .1555), (x - .004, 1.54, .1555)] for x in (-.0555, .0555)], k=B)
    bx(m, 'Brass', 0, 1.276, .126, .40, .05, .02, 'zy', k=B)
    for i in range(5): dome(m, 'RedEnamel', -.14 + i * .07, 1.277, .136, .015, .012, 6 if lite else 10, k=1.6)
    m.cyl('Brass', .262, 1.16, -.02, .05, .05, 10 if lite else 18, 'x')
    with m.part('lever', (.31, 1.16, -.02)):
        m.cyl('Brass', .3, 1.16, -.02, .03, .032, 8 if lite else 14, 'x'); rod(m, 'Steel', [(.318, 1.16, -.02), (.322, 1.26, -.02), (.33, 1.4, -.02), (.335, 1.56, -.02)], [.015, .012, .011, .010], 6 if lite else 10, k=2)
        m.ball('Black', .335, 1.59, -.02, .034, 10 if lite else 16); m.lathe('Brass', [(.012, 0), (.017, .004), (.017, .012), (.012, .016)], 6 if lite else 12, .334, 1.545, -.02)

# ---------- sun lounger
def cushion(m, mat, L, w, th, segs, per=3, k=1.1, gap=.35):
    """long pad along z from 0 to L, top at y = 0; sewn across so that it swells between the seams"""
    z, h = [], []
    for i in range(segs):
        for j in range(per + (i == segs - 1)): t = j / per; z.append((i + t) * L / segs); h.append(t)
    R = []; N = len(z)
    for i, (q, t) in enumerate(zip(z, h)):
        end = i in (0, N - 1); s = 1 - gap * (1 - sn(pi * (t if not end else 0)) ** .5) * (1.0 if not end else 1.25); a = w / 2 - .012 * (1 - s) / gap; y1 = -.03 * (1 - s) / gap; y0 = -th + .006 * (1 - s) / gap
        R.append([(-a + .035, y0, q), (a - .035, y0, q), (a, y0 + th * .28, q), (a, y1 - th * .24, q), (a - .03, y1 - th * .04, q), (a * .5, y1, q), (-a * .5, y1, q), (-a + .03, y1 - th * .04, q), (-a, y1 - th * .24, q), (-a, y0 + th * .28, q)])
    loft(m, mat, R, (1, 1), k=k, ang=70, grain='z')
@shape(mid=False)
def sun_lounger(m, lite):
    for s in (-1, 1):
        x = s * .33; m.box('Teak', x, .3, .15, .055, .075, 1.5, .01)
        rod(m, 'Teak', [(x, .27, -.5), (x, 0, -.545)], [.036, .03], 4, turn=pi / 4, caps=(0, 1), ang=20); rod(m, 'Teak', [(x, .27, .8), (x, .05, .8)], [.036, .03], 4, turn=pi / 4, caps=(0, 1), ang=20)
        # wheel: teak disc, rubber tyre, brass-less hub
        with m.at(s * .392, .09, .8, rot('z', -90)): m.lathe('Black', [(.066, -.02), (.084, -.022), (.09, -.012), (.09, .012), (.084, .022), (.066, .02)], 16, ang=45); m.lathe('Teak', [(0, -.012), (.067, -.012)][::1] if s < 0 else [(.067, .012), (0, .012)], 16); m.lathe('Black', [(.02, .012), (.018, .028), (0, .03)] if s > 0 else [(0, -.03), (.018, -.028), (.02, -.012)], 8)
        with m.at(0, .35, -.52, rot('x', 38)): m.box('Teak', s * .3, -.002, -.4, .045, .05, .85, .008)
        rod(m, 'Teak', [(s * .27, .3, -.62), (s * .27, .62, -.86)], .016, 4, turn=pi / 4, caps=(0, 0), ang=20)
    rod(m, 'Black', [(-.38, .09, .8), (.38, .09, .8)], .01, 6, up=(0, 1, 0), caps=(0, 0)); bx(m, 'Teak', 0, .2, -.51, .6, .05, .025, '')
    for i in range(10): bx(m, 'Teak', 0, .343, -.43 + i * .144, .7, .02, .098, '' if i in (0, 9) else 'y')
    with m.at(0, .35, -.52, rot('x', 38)):
        [bx(m, 'Teak', 0, .02, -.07 - i * .148, .645, .02, .1) for i in range(6)]
        with m.at(0, .115, -.81): cushion(m, 'Canvas', .80, .63, .083, 4)
        # head pillow held by two straps over the top of the back
        P = [(z, w, h) for z, w, h in ((-.77, .19, .012), (-.755, .215, .05), (-.70, .23, .084), (-.62, .232, .088), (-.55, .22, .056), (-.53, .195, .014))]
        loft(m, 'Linen', [[(x * w, .1 + h * (.95 if abs(x) < .7 else .55 if abs(x) < .95 else .2), z) for x in (-1, -.9, -.45, .45, .9, 1)] + [(w, .098, z), (-w, .098, z)] for z, w, h in P], (1, 1), k=1.1, ang=75)
        for s in (-1, 1): put(m, 'Canvas', [[(s * .13 - .016, y1, z1), (s * .13 + .016, y1, z1), (s * .13 + .016, y2, z2), (s * .13 - .016, y2, z2)] for (y1, z1), (y2, z2) in (((.118, -.77), (.1, -.832)), ((.1, -.832), (.0, -.835)), ((.0, -.835), (-.01, -.7)))], ang=20)
    with m.at(0, .445, -.49): cushion(m, 'Canvas', 1.35, .63, .088, 6)
    # bath towel folded in two thick soft leaves
    for y, h, q in ((.432, .026, 0), (.456, .028, .006)):
        R = []
        for z, i, f in ((.312, .035, .35), (.322, .012, .8), (.36, 0, 1), (.5, 0, 1.08), (.64, 0, 1), (.678, .012, .8), (.688, .035, .35)): a = .25 - i - q; c = y + h * .5; R.append([(.05 + dx * a, c + dy * h * .5 * f, z + (q if z < .5 else -q)) for dx, dy in ((-.96, -.9), (-1, 0), (-.95, .8), (0, 1.1), (.95, .8), (1, 0), (.96, -.9))])
        loft(m, 'Linen', R, (1, 1), ang=75)

# ---------- stage curtain
def folds(u, n, seed):
    """round uneven pleats: sideways and forward shift for u in 0..1"""
    r = np.random.default_rng(seed); w = .8 + .4 * r.random(n); w = np.r_[0, np.cumsum(w / w.sum())]; h = .8 + .35 * r.random(n); p = np.interp(u, w, np.arange(n + 1)); i = np.minimum(p.astype(int), n - 1); return sn(2 * pi * p), h[i], w
def cols(n, per, seed): w = folds(A([0.]), n, seed)[2]; return np.interp(lin(0, n, n * per + 1), np.arange(n + 1), w)
def cloth(m, x0, x1, z, y0, y1, n, per, rows, amp, seed, hem=.13):
    u = cols(n, per, seed); s, h, _ = folds(u, n, seed); G = []; bul = sn(4 * pi * np.interp(u, folds(A([0.]), n, seed)[2], np.arange(n + 1)))
    for y in rows: v = (y1 - y) / (y1 - y0); f = .55 + .45 * v; G.append(np.stack([x0 + (x1 - x0) * u - bul * .012 * f * (u > 0) * (u < 1), np.full(len(u), y), z + s * amp * h * f * (1 + .12 * sn(7 * u + 3 * v))], 1))
    G = A(G); loft(m, 'Velvet', G, (0, 0), False, k=1.4, ang=85, out=(0, 0, 1)); q = hem / (G[1, 0, 1] - G[0, 0, 1]); H = np.stack([G[0], G[0] + (G[1] - G[0]) * q]); return H
def fringe(m, H, sides=(1, -1), d=.004):
    for s in sides: loft(m, 'Gold', H + [0, 0, s * d], (0, 0), False, k=.12, ang=85, out=(0, 0, s))
@shape()
def stage_curtain(m, lite):
    # box pelmet with a cornice
    P = [(.040, 2.862), (.052, 2.87), (.052, 2.89), (.042, 2.898), (.042, 2.955), (.05, 2.968), (.064, 2.978), (.07, 2.99), (.07, 3.005)]; loft(m, 'Brass', [[(sx * (.73 + d), y, sz * d) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))] for d, y in P], (1, 1), k=2.2, ang=30)
    if not lite: [dome(m, 'Brass', x, 2.927, .042, .02, .01, 10, k=2.2) for x in lin(-.66, .66, 9)]
    per = 5 if lite else 10
    with m.part('drape', (0, 0, 0)): H = cloth(m, -.75, .75, -.021, .015, 2.88, 11, per, [.015, 1.3, 2.88] if lite else lin(.015, 2.88, 9), .046, 3); fringe(m, H, (1,) if lite else (1, -1))
    # left curtain drawn back to a cord
    tie = 1.12; n = 7; u = cols(n, per, 8); s, h, _ = folds(u, n, 8); G = []; Y = [.015, .145, .55, .9, 1.06, 1.12, 1.18, 1.4, 1.8, 2.3, 2.88] if lite else np.r_[.015, .145, lin(.3, .95, 5), lin(1.02, 1.22, 5), lin(1.32, 2.88, 14)]
    for y in Y:
        t = (y - tie) / (2.88 - tie) if y > tie else (tie - y) / tie; right = -.50 + .93 * t ** 1.6 if y > tie else -.50 + .24 * t ** .6; sag = .0 if y > tie else .02 * sn(pi * min(t * 2, 1)); amp = .034 * (.45 + .55 * min(t * 3, 1)); mid = .098 + .012 * (1 - min(t * 3, 1)) - .012 * (y < .2)
        G.append(np.stack([-.75 + (right + .75) * u, y + .16 * (t if y > tie else 0) * (1 - t) * (u - .5) * 0, mid + sag + s * h * amp], 1))
    G = A(G); loft(m, 'Velvet', G, (0, 0), False, k=1.4, ang=85, out=(0, 0, 1)); fringe(m, G[:2], (1,) if lite else (1, -1))
    e = G[:, -1]; loft(m, 'Gold', np.stack([e + [-.018, 0, .012], e + [.03, 0, .004]], 1), (0, 0), False, k=.3, ang=85, out=(0, 0, 1))
    r = 5 if lite else 8; rod(m, 'Gold', [(-.768, 1.2, .02), (-.755, 1.16, .125), (-.70, 1.115, .152), (-.60, 1.10, .155), (-.52, 1.12, .145), (-.485, 1.16, .10), (-.48, 1.18, .05)], .014, r, up=(0, 1, 0), k=.2)
    for dx, L in ((0, .30), (.045, .22)): x = -.60 + dx; rod(m, 'Gold', [(x, 1.1, .165), (x + dx * .3, 1.1 - L, .165)], .007, 4 if lite else 6, caps=(0, 0), k=.2); m.lathe('Gold', [(0, 0), (.034, .0), (.026, .09), (.016, .115), (.024, .135), (.014, .155), (0, .162)], 7 if lite else 14, x + dx * .3, 1.1 - L - .14, .150, ang=60)
    # scalloped valance under the pelmet, gathered, fringed
    N = 4; per2 = 6 if lite else 16; q = lin(0, N, N * per2 + 1); x = -.775 + 1.55 * q / N; t = q % 1; low = 2.70 - .13 * np.abs(sn(pi * q)) ** .8; bow = .026 * np.abs(sn(pi * q)) ** .7
    R = [np.stack([x, y0 + (low - y0) * v, .147 - .030 * (1 - v) + bow * (.3 + .7 * v)], 1) for y0, v in ((2.875, 1), (2.875, .55), (2.875, 0))]; loft(m, 'Velvet', R, (0, 0), False, k=1.4, ang=60, out=(0, 0, 1))
    F = np.stack([R[0] + [0, -.045, .002], R[0] + [0, .022, .003]]); loft(m, 'Gold', F, (0, 0), False, k=.12, ang=60, out=(0, 0, 1))
    for i in range(1, N): m.lathe('Gold', [(0, 0), (.026, 0), (.018, .07), (.012, .085), (.02, .1), (0, .12)], 6 if lite else 12, -.775 + 1.55 * i / N, 2.575, .15, ang=60)

# ---------- painted flat
def sandbag(m, x, y, z, w, l, h, lite, seed):
    """filled canvas sack lying along z, neck tied at the far end"""
    r = np.random.default_rng(seed); n = 8 if lite else 14; a = np.arange(n) / n * 2 * pi; K = [(-.5, .55), (-.46, .82), (-.25, 1), (.05, 1.03), (.27, .9), (.36, .5), (.39, .2), (.43, .22), (.5, .42)]; R = []
    for t, q in K:
        q1 = q * (1 + .05 * r.standard_normal()); c, s = cs(a), sn(a); Y = np.where(s < 0, s * .7, s) * h * .55 * q1; Y = np.maximum(Y, -h * .42); R.append(np.stack([x + w / 2 * q1 * np.sign(c) * np.abs(c) ** .8, y + h * .42 + Y + (.0 if t < .3 else .012), np.full(n, z - l * t)], 1))
    loft(m, 'Canvas', R, (1, 1), k=.6, ang=80, grain='z'); a = np.arange(6) / 6 * 2 * pi; p = [np.stack([x + (w * .11 + g) * cs(a), y + h * .42 + .012 + (h * .12 + g) * sn(a), np.full(6, z - l * (.39 + d))], 1) for d, g in ((-.02, .002), (0, .008), (.02, .002))]; loft(m, 'Rope', p, (0, 0), ang=80)
@shape()
def stage_flat(m, lite):
    W, H = 1.5, 2.6; K = 'z' if lite else ''; b = (lambda *q, **k: bx(m, *q, **k)) if lite else (lambda *q, skip='', **k: m.box(*q, ch=.006, **k))
    for s in (-1, 1): b('Wood', s * .72, 1.31, 0, .06, 2.58, .05); m.box('Wood', s * .72, .025, -.2, .07, .05, .85, .012)
    for y, d in ((2.57, .05), (.1, .05), (1.3, .03)): b('Wood', 0, y, -.01 if d < .05 else 0, 1.38, .06, d, skip='xX')
    for sx in (-1, 1):                                                              # plywood corner plates on the back
        for sy, y in ((1, 2.585), (-1, .085)): x = sx * .735; put(m, 'Wood', [[(x, y, -.029), (x, y - sy * .24, -.029), (x - sx * .24, y, -.029), (x - sx * .24, y, -.029)][::1 if sx * sy < 0 else -1]], 'x', .5)
    n, k = (8, 10) if lite else (20, 28); u, v = lin(0, 1, n + 1), lin(0, 1, k + 1); w, h = 1.35, 2.38
    P = lambda dz: A([[(-w / 2 + w * p, .15 + h * q, .031 + dz + .005 * sn(p * 9 + q * 4) + .006 * sn(p * 2 * pi * 2 + q * 5) * (1 - q)) for p in u] for q in v])
    m.grid('Seascape', P(0), uv=np.dstack(np.meshgrid(u, v)), ang=80); G = P(-.006); loft(m, 'Canvas', G[::k // 5 or 1, ::n // 4], (0, 0), False, k=1.2, ang=80, out=(0, 0, -1))
    # lacing: one cord zigzags between canvas and frame
    c = 3 if lite else 5
    for s in (-1, 1): N = 13; rod(m, 'Rope', [(s * (.655 if i % 2 else .715), .2 + i * 2.28 / (N * 2 - 1), .036 if i % 2 else .031) for i in range(N * 2)], .0045, c, up=(0, 0, 1), caps=(0, 0), ang=80)
    for y, s in ((2.51, 1), (.17, -1)): N = 8; rod(m, 'Rope', [(-.64 + i * 1.28 / (N * 2 - 1), y + (s * .055 if i % 2 else 0), .031 if i % 2 else .036) for i in range(N * 2)], .0045, c, up=(0, 0, 1), caps=(0, 0), ang=80)
    # two cut-out rows of waves in front, painted like the sea on the canvas; each is a board with an edge
    for z, y1, amp, N, ph, vv in ((.095, .30, .055, 5, .2, .30), (.165, .19, .05, 4, .7, .16)):
        q = lin(0, N, N * (6 if lite else 14) + 1); t = (q + ph) % 1; top = y1 + amp * (1 - np.abs(2 * t ** .62 - 1) ** 1.5); x = -.72 + 1.44 * q / N; x = x + .035 * np.where(t > 0, sn(pi * t) ** 2, 0) * (q > 0) * (q < N)
        F = np.stack([np.stack([x, np.full(len(x), .05), np.full(len(x), z)], 1), np.stack([x, top, np.full(len(x), z)], 1)]); uv = np.dstack([(x / 1.44 + .5)[None].repeat(2, 0), np.stack([np.full(len(x), vv - .12), vv + (top - y1) * .9])]); m.grid('Seascape', F, uv=uv, ang=20)
        loft(m, 'Wood', [F[1], F[1] - [0, 0, .016]], (0, 0), False, out=(0, 1, 0), ang=60); loft(m, 'Wood', F - [0, 0, .016], (0, 0), False, out=(0, 0, -1), grain='x')
        put(m, 'Wood', [[(sx * .72, .05, z), (sx * .72, float(top[i]), z), (sx * .72, float(top[i]), z - .016), (sx * .72, .05, z - .016)][::sx * -1 or 1] for sx, i in ((-1, 0), (1, -1))])
    for s in (-1, 1):
        a, e = V(s * .72, 1.75, -.02), V(s * .72, .05, -.55); rod(m, 'Wood', [a, e], .032, 4, sq=(.75, .9), turn=pi / 4, ang=20, caps=(1, 1)); m.box('Iron' if False else 'Wood', s * .72, 1.72, -.03, .06, .1, .035, .006)
        sandbag(m, s * .655, .052, -.42, .2, .36, .13, lite, 3 + s); s < 0 and sandbag(m, s * .65, .148, -.40, .19, .33, .12, lite, 9)

# ---------- pictures
def textures():
    import cv2; tx = os.path.join(ROOT, 'tex'); hx = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)); r = np.random.default_rng(11)
    def noise(w, h, fx, fy, o=4):
        a = np.zeros((h, w), np.float32); g = 1.
        for i in range(o): a += g * cv2.resize(r.random((fy << i, fx << i)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); g *= .5
        return (a - a.mean()) / a.std()
    W, H = 1024, 1536; im = np.zeros((H, W, 3), np.float32); hor = 800; y = np.arange(H); S0 = [hx(q) for q in ('2f6f8e', '5b9fae', 'a9cdbf', 'f1dcab', 'f6c98c')]
    for c in range(3): im[:, :, c] = np.interp(y / hor, lin(0, 1, 5), [q[c] for q in S0])[:, None]
    im = np.ascontiguousarray(im); poly = lambda p, c: cv2.fillPoly(im, [np.round(A(p) * 16).astype(np.int32)], c, cv2.LINE_AA, 4); disc = lambda x, y, q, c: cv2.circle(im, (int(x * 16), int(y * 16)), int(q * 16), c, -1, cv2.LINE_AA, 4)
    sx, sy = 360, 690; ov = im.copy()                                                              # sun with painted rays
    for i in range(28):
        a = i / 28 * 2 * pi; poly_ = [(sx, sy), (sx + 1500 * cs(a), sy + 1500 * sn(a)), (sx + 1500 * cs(a + .11), sy + 1500 * sn(a + .11))]; cv2.fillPoly(ov, [np.round(A(poly_)).astype(np.int32)], hx('ffe9b8'), cv2.LINE_AA)
    im[:] = im * .78 + ov * .22; disc(sx, sy, 118, hx('fbdc9a')); disc(sx, sy, 92, hx('fff0c4'))
    def cloud(cx, cy, s, seed):
        q = np.random.default_rng(seed); B = [(cx + (i - 4) * 46 * s, cy - (62 * s * (1 - ((i - 4) / 4.6) ** 2)) * (.7 + .5 * q.random()), (44 + 26 * q.random()) * s * (1.15 - abs(i - 4) * .12)) for i in range(9)]; base = cy + 26 * s; lay = im.copy(); mask = np.zeros((H, W), np.uint8)
        for a, b, c in B: cv2.circle(mask, (int(a), int(b)), int(c), 255, -1, cv2.LINE_AA)
        cv2.rectangle(mask, (int(cx - 190 * s), int(cy - 20 * s)), (int(cx + 190 * s), int(base)), 255, -1); mask[int(base):] = 0; mask = cv2.GaussianBlur(mask, (0, 0), 1.6)
        for c, dx, dy, k in ((hx('9fb7b4'), 0, 0, 1), (hx('dcd9c3'), -7, -12, .93), (hx('fbf3dc'), -15, -26, .80)):
            m2 = np.zeros((H, W), np.uint8); [cv2.circle(m2, (int(a + dx * s), int(b + dy * s)), int(e * k), 255, -1, cv2.LINE_AA) for a, b, e in B]; f = (cv2.GaussianBlur(m2, (0, 0), 2.2) / 255. * mask / 255. if k < 1 else mask / 255.)[..., None]; im[:] = im * (1 - f) + A(c).astype(np.float32) * f
    cloud(760, 300, 1.35, 4); cloud(250, 190, .95, 5); cloud(890, 560, .72, 6); cloud(110, 480, .7, 7)
    x = np.arange(0, W + 8, 8)                                                                       # far hills
    for c, b, a, p in (('8fb0ae', 96, 58, .4), ('5f8f90', 52, 42, 2.1)): h = b + a * (sn(x / 150 + p) * .6 + sn(x / 63 + p * 3) * .28); h = h * np.clip((x - 430) / 260, 0, 1); poly([*zip(x, hor - h), (W, hor + 4), (0, hor + 4)], hx(c))
    sea = ['3f8f97', '35828d', '2b7482', '226676', '1b5a6b', '174f60']; top = hor                       # sea in overlapping bands, crests in paler paint
    cv2.rectangle(im, (0, hor), (W, H), hx(sea[0]), -1)
    for i in range(1, 13):
        yy = hor + 8 + 3.6 * i ** 2.02; am = 1.2 + 2.6 * i; wl = 46 + 21 * i; p = r.random() * 6; X = np.arange(0, W + 4, 4); t = (X / wl + p) % 1; e = yy - am * (1 - np.abs(2 * t ** .62 - 1) ** 1.4); c = A(hx(sea[min(5, i // 2)])); poly([*zip(X, e), (W, H), (0, H)], tuple(c)); wd = 1.4 + .75 * i
        poly([*zip(X, e - .5), *zip(X[::-1], (e + wd * (.5 + .9 * sn(pi * t) ** 2))[::-1])], hx('e9efdc' if i > 3 else 'a9d0c6')); poly([*zip(X, e + wd * 2.6), *zip(X[::-1], (e + wd * (2.6 + 1.2 * sn(pi * t) ** 2))[::-1])], tuple(c * .55 + A(hx('7fc0b8')) * .45))
    for i in range(90): d = r.random() ** 1.6; yy = hor + 6 + d * 330; q = (10 + 46 * d) * (.5 + r.random()); xx = sx + r.normal() * (34 + 70 * d); cv2.ellipse(im, (int(xx), int(yy)), (int(q), int(1.5 + 3.5 * d)), 0, 0, 360, hx('ffe2a4'), -1, cv2.LINE_AA)
    # steamer
    X0, Y0 = 690, hor + 14; dk = hx('2b2f3a'); poly([(X0 - 150, Y0 - 44), (X0 + 172, Y0 - 50), (X0 + 140, Y0), (X0 - 126, Y0)], dk); poly([(X0 - 132, Y0 - 9), (X0 + 146, Y0 - 9), (X0 + 140, Y0), (X0 - 126, Y0)], hx('a63a2c')); poly([(X0 - 148, Y0 - 44), (X0 + 170, Y0 - 50), (X0 + 169, Y0 - 45), (X0 - 146, Y0 - 39)], hx('f3e6c4'))
    poly([(X0 - 104, Y0 - 68), (X0 + 96, Y0 - 68), (X0 + 106, Y0 - 47), (X0 - 108, Y0 - 45)], hx('f3e6c4')); poly([(X0 - 78, Y0 - 86), (X0 + 66, Y0 - 86), (X0 + 72, Y0 - 68), (X0 - 82, Y0 - 68)], hx('e4d2a8')); [disc(X0 - 92 + i * 15.5, Y0 - 57, 3, dk) for i in range(13)]
    sm = np.zeros((H, W), np.float32); [cv2.circle(sm, (int(X0 - 40 - i * 17), int(Y0 - 176 - 34 * np.log1p(i * .5) - 5 * sn(i * 1.3))), int(11 + 2.7 * i), float(.8 - i * .04), -1) for i in range(16)]; sm = cv2.GaussianBlur(sm, (0, 0), 6)[..., None]; im[:] = im * (1 - sm) + A(hx('efe4cd')).astype(np.float32) * sm
    for q in (-46, -2, 42): poly([(X0 + q - 12, Y0 - 150), (X0 + q + 12, Y0 - 150), (X0 + q + 14, Y0 - 86), (X0 + q - 10, Y0 - 86)], hx('b8412f')); poly([(X0 + q - 12, Y0 - 150), (X0 + q + 12, Y0 - 150), (X0 + q + 12.5, Y0 - 134), (X0 + q - 11.6, Y0 - 134)], dk)
    [cv2.line(im, (X0 + a, Y0 - 50), (X0 + a, Y0 - 190), dk, 3, cv2.LINE_AA) for a in (-118, 128)]
    # beach and a palm at the side
    X = np.arange(0, W + 8, 8); e = 1388 - 70 * np.clip(1 - X / 620, 0, 1) ** 1.3 + 9 * sn(X / 52); poly([*zip(X, e - 20), (W, H), (0, H)], hx('eef0de')); poly([*zip(X, e), (W, H), (0, H)], hx('c79f66')); poly([*zip(X, e + 18 + 6 * sn(X / 90)), (W, H), (0, H)], hx('e6c78e'))
    trunk = A([(70, 1420), (96, 1180), (130, 960), (185, 760), (262, 590)]); q = lin(0, 4, 40); T = np.stack([np.interp(q, range(5), cv2.GaussianBlur(trunk.astype(np.float32), (1, 1), 0)[:, i]) for i in (0, 1)], 1); T = np.stack([np.polyval(np.polyfit(q, T[:, i], 3), q) for i in (0, 1)], 1); w = np.interp(q, [0, .4, 4], [34, 22, 12]); poly([*zip(T[:, 0] - w, T[:, 1]), *zip((T[:, 0] + w)[::-1], T[::-1, 1])], hx('6d4a30')); poly([*zip(T[:, 0] + w * .2, T[:, 1]), *zip((T[:, 0] + w)[::-1], T[::-1, 1])], hx('9a6b41'))
    for i in range(1, 39): cv2.line(im, (int(T[i, 0] - w[i]), int(T[i, 1] + 4)), (int(T[i, 0] + w[i]), int(T[i, 1] - 3)), hx('54371f'), 3, cv2.LINE_AA)
    cx, cy = T[-1]
    for a, L, c in ((200, 330, '1f4a35'), (340, 340, '1f4a35'), (235, 300, '28593b'), (305, 320, '28593b'), (178, 270, '28593b'), (8, 290, '28593b'), (270, 230, '356b42'), (152, 230, '356b42'), (30, 230, '356b42'), (218, 300, '4a8450'), (325, 310, '4a8450')):
        t = lin(0, 1, 26); a = np.radians(a); mx = cx + L * t * cs(a); my = cy + L * t * sn(a) + 230 * t ** 2.2 * (.6 + .4 * abs(cs(a))); d = np.gradient(np.stack([mx, my], 1), axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nn = np.stack([-d[:, 1], d[:, 0]], 1)
        for i in range(2, 26):
            for s in (-1, 1): l = 74 * sn(pi * min(t[i] * .86 + .14, 1)) ** .7 + 8; b0 = A([mx[i], my[i]]); tip = b0 + (nn[i] * s * .75 + d[i] * .75 + A([0, .25])) * l; poly([b0 - d[i] * 7, tip, b0 + d[i] * 7], hx(c))
        cv2.polylines(im, [np.stack([mx, my], 1).astype(np.int32)], False, hx('8aa860'), 3, cv2.LINE_AA)
    [disc(cx + a, cy + b, 17, hx(c)) for a, b, c in ((-16, 14, '5b3a22'), (14, 20, '6d4a30'), (0, 4, '7f5a38'))]
    im = cv2.resize(im, (512, 768), interpolation=cv2.INTER_AREA); br = noise(512, 768, 60, 8, 3) * .5 + noise(512, 768, 8, 50, 3) * .5; ag = noise(512, 768, 2, 3, 5); im = im * (1 + .032 * br[..., None]) * (1 - .05 * np.clip(ag, 0, 2)[..., None]); im = im * .95 + A(hx('b59a6a')) * .05
    cv2.imwrite(f'{tx}/seascape_c.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, 88])
    # reel strips: cherry, bell, plum, lemon, star, bar - our own drawings
    k = 4; W, H = 384 * k, 192 * k; im = np.full((H, W, 3), hx('efe5cb'), np.float32); C = lambda p, q, c: cv2.circle(im, (int(p[0]), int(p[1])), int(q), hx(c), -1, cv2.LINE_AA); E = lambda p, a, t, c: cv2.ellipse(im, (int(p[0]), int(p[1])), (int(a[0]), int(a[1])), t, 0, 360, hx(c), -1, cv2.LINE_AA); F = lambda p, c: cv2.fillPoly(im, [np.round(A(p)).astype(np.int32)], hx(c), cv2.LINE_AA)
    def cherry(x, y): [cv2.line(im, (int(x + a), int(y + 40)), (int(x + 20), int(y - 100)), hx('4a6b2a'), 9, cv2.LINE_AA) for a in (-50, 52)]; E((x + 62, y - 92), (46, 20), -14, '4f8a35'); [(C((x + a, y + b), 54, '8c1420'), C((x + a - 4, y + b - 4), 48, 'c4202c'), C((x + a - 18, y + b - 18), 12, 'f3b0a4')) for a, b in ((-52, 42), (54, 56))]
    def bell(x, y): t = lin(0, 1, 24); q = 30 + 62 * t ** 2.2 + 16 * sn(pi * t); yy = y - 92 + 150 * t; F([*zip(x - q, yy), *zip((x + q)[::-1], yy[::-1])], 'a86a12'); F([*zip(x - q + 9, yy), *zip((x + q - 16)[::-1], yy[::-1])], 'e2a62c'); F([*zip(x - q * .62, yy + 4), *zip((x - q * .3)[::-1], yy[::-1] + 4)], 'f7dc84'); E((x, y + 62), (104, 17), 0, 'c58420'); C((x, y + 86), 20, '7a4a10'); C((x, y - 100), 17, 'a86a12')
    def lemon(x, y): E((x, y), (102, 68), -18, 'b98a12'); E((x - 3, y - 4), (94, 60), -18, 'f0c62a'); E((x - 30, y - 24), (30, 13), -28, 'fbecA0'); E((x + 92, y - 30), (20, 14), -18, 'd6a81c'); E((x - 70, y - 62), (42, 17), 28, '4f8a35')
    def star(x, y): F([(x + (100 if i % 2 == 0 else 42) * sn(i * pi / 5), y + 8 - (100 if i % 2 == 0 else 42) * cs(i * pi / 5)) for i in range(10)], '153f66'); F([(x + (80 if i % 2 == 0 else 34) * sn(i * pi / 5), y + 8 - (80 if i % 2 == 0 else 34) * cs(i * pi / 5)) for i in range(10)], '2f74a8')
    def bar(x, y): F([(x - 128, y - 52), (x + 128, y - 52), (x + 128, y + 52), (x - 128, y + 52)], '1c1715'); F([(x - 118, y - 42), (x + 118, y - 42), (x + 118, y + 42), (x - 118, y + 42)], 'b3231d'); [F([(x + a - 34, y), (x + a, y - 28), (x + a + 34, y), (x + a, y + 28)], 'f1dfae') for a in (-72, 0, 72)]
    strip = [(lemon, cherry, bar), (star, bell, cherry), (bar, lemon, star)]; cw = W // 3
    for i, q in enumerate(strip): [f(cw * i + cw // 2, H * (.5 + (j - 1) * .43)) for j, f in enumerate(q)]
    im = cv2.resize(im, (384, 192), interpolation=cv2.INTER_AREA); im = im * (1 - .55 * np.abs(lin(-1, 1, 192)) ** 3)[:, None, None]; cv2.imwrite(f'{tx}/reels_c.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, 90])

if __name__ == '__main__':
    if sys.argv[1:] == ['textures']: sys.exit(textures())
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        f, mid = S[n]
        for lite in ((0, 1) if mid else (0,)):
            t = time.time(); m = Model(n); f(m, lite); p = os.path.join(ROOT, LEI, n + '_mid' * lite + '.glb'); tri, size = m.save(p, '../../tex/'); print(f'{n + "_mid" * lite:20s}{tri:6d} tris {os.path.getsize(p) // 1024:4d} KB {size} {time.time() - t:.0f}s', flush=True)
            if not lite: I['categories'][LEI]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
