"""1895 guns, realistic (#198): mountain_gun and fort_gun_12cm. python3 tools/siege/guns.py [name ...]
Shapes are a guess from pictures of the period (推測), not one exact model. Everything here is in the files' own axes: muzzle to -Z (the `root` node turns it round).
Bagua Hill moves `turn` (left and right), `slide` (recoil) and `tube` (up and down): nodes, pivots, materials and textures are taken over from the file being replaced."""
import json, math, os, struct, sys
import numpy as np
from glbkit import Mesh
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/realistic/weapons'); pi = math.pi

def ears(P):
    """triangles of a simple polygon given counter-clockwise"""
    ix, out = list(range(len(P))), []; cr = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0])
    while len(ix) > 3:
        for k in range(len(ix)):
            a, b, c = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]
            if cr(a, b, c) > 1e-12 and not any(cr(a, b, q) >= 0 and cr(b, c, q) >= 0 and cr(c, a, q) >= 0 for q in ix if q not in (a, b, c)): break
        else: raise ValueError('polygon crosses itself')
        out.append((a, b, c)); ix.pop(k)
    return out + [tuple(ix)]

class Kit(Mesh):
    def add(self, m, R=np.eye(3), t=(0, 0, 0)):
        R = np.array(R, float); s = 1 if np.linalg.det(R) > 0 else -1
        for p, uv, c, n in m.tris: self.tris.append(([tuple(R @ np.array(q) + np.array(t)) for q in p][::s], uv[::s], c, n))
    def both(self, m):
        """a part and its mirror on the other side"""
        self.add(m); self.add(m, np.diag([-1, 1, 1]))
    def plate(self, O, x0, x1, crease=20, back=True, edge=True):
        """flat plate: outline [(z, y)] between x0 < x1; without back the x0 face is left out"""
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(O, O[1:] + O[:1])) < 0: O = O[::-1]
        for a, b, c in ears(O):
            if back: self.poly([(x0, O[k][1], O[k][0]) for k in (a, b, c)], None, crease)
            self.poly([(x1, O[k][1], O[k][0]) for k in (c, b, a)], None, crease)
        for a, b in zip(O, O[1:] + O[:1]):
            if edge: self.poly([(x0, a[1], a[0]), (x1, a[1], a[0]), (x1, b[1], b[0]), (x0, b[1], b[0])], None, crease)
    def strip(self, L, w, x0, x1, closed=False):
        """flat bar that follows the line [(z, y)], w wide to its left"""
        L = [np.array(p, float) for p in L]; n = len(L); In = []
        for k in range(n):
            d = [L[(k + 1) % n] - L[k] if closed or k < n - 1 else L[k] - L[k - 1], L[k] - L[k - 1] if closed or k else L[1] - L[0]]; d = [q / np.linalg.norm(q) for q in d]; m = d[0] + d[1]; m /= np.linalg.norm(m)
            nn = np.array([-m[1], m[0]]); In.append(L[k] + nn * w / max(.4, nn @ np.array([-d[0][1], d[0][0]])))
        for k in range(n if closed else n - 1):
            q = (k + 1) % n; self.plate([tuple(L[k]), tuple(L[q]), tuple(In[q]), tuple(In[k])], x0, x1, back=False)
    def stud(self, c, r, h, ax=0, s=1, n=5):
        """rivet or bolt head standing on a face whose normal is axis ax, sign s"""
        m = Mesh(); m.lathe([(r, 0), (0, h)] if n < 5 else [(r, 0), (r * .62, h)], n, 'xyz'[ax], 50); m.tris = [t for t in m.tris if any(abs(p[ax]) > 1e-9 for p in t[0])]; self.add(m, np.diag([-1 if k == ax else 1 for k in range(3)]) if s < 0 else np.eye(3), c)

def turned(*a, **k): m = Kit(); m.lathe(*a, **k); return m
def turn_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def turn_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

def ring(m, O, n, crease=30, axis='x'):
    """closed outline [(radius, along the axis)] turned round the axis; the outline goes +axis on the outside"""
    m.lathe(O + O[:1], n, axis, crease, caps=False)

# ---------------------------------------------------------------- mountain gun
def mountain_gun():
    brass, wood, iron = Kit(), Kit(), Kit()
    # barrel: along Z first, then tipped and put on its trunnions
    b = Kit(); b.lathe([(0, -.90), (.036, -.90), (.036, -.955), (.054, -.955), (.071, -.935), (.059, -.88), (.066, -.42), (.075, -.412), (.075, -.385), (.069, -.38), (.079, -.13), (.092, -.12), (.092, .06), (.099, .07), (.099, .235), (.075, .255), (.072, .315), (.03, .325), (0, .355)], 14, 'z', 35, caps=False)
    b.lathe([(.036, -.165), (.036, .165)], 8, 'x', 50)
    b.box((0, .073, -.925), (.01, .03, .012)); TIP, AT = turn_x(.098), (0, .813, -.02)                             # front sight
    brass.add(b, TIP, AT)
    i = Kit(); i.lathe([(.047, -.158), (.047, -.128)], 8, 'x', 50); i.lathe([(.047, .128), (.047, .158)], 8, 'x', 50)
    i.box((.0, .112, .2), (.014, .05, .02)); i.box((0, .14, .2), (.05, .01, .012))                                 # rear sight
    i.rod((.0, 0, .315), (.085, .055, .325), .010, .008, 5); i.rod((.085, .055, .3), (.085, .055, .357), .013, .013, 6)   # breech handle
    iron.add(i, TIP, AT)
    # trail: two cheeks that run back and close on each other, foot on the ground
    top = [(-.21, .60), (-.17, .77), (-.06, .815), (.07, .79), (.20, .66), (.62, .475), (1.50, .115)]; bot = [(1.47, .0), (1.36, .01), (.62, .30), (.16, .43), (-.10, .43)]
    c = Kit(); c.plate(top + bot, .112, .150); X = lambda z: 1 - .40 * min(1, max(0, (z - .25) / 1.2))
    c.tris = [([(p[0] * X(p[2]), p[1], p[2]) for p in t[0]], *t[1:]) for t in c.tris]; wood.both(c)
    for z, y in ((.36, .50), (.82, .305)): wood.box((0, y, z), (.24 * X(z), .055, .07), turn_x(.4))
    wood.box((0, .075, 1.41), (.18, .075, .13), turn_x(.39))
    s = Kit(); s.strip(top[:5], .012, .106, .156)                                                                    # iron edge of the cheeks
    for z, y in ((-.13, .55), (.13, .55), (.45, .44)): s.stud((.150 * X(z), y, z), .016, .012, n=4)
    iron.both(s)
    iron.plate([(1.40, .035), (1.51, .125), (1.53, .115), (1.46, -.018), (1.43, -.018)], -.10, .10)                # spade
    o = Kit(); ring(o, [(.024, -.011), (.046, -.011), (.046, .011), (.024, .011)], 6, 60); iron.add(o, np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1]]), (0, .118, 1.52))   # towing eye
    iron.rod((.0, .60, .20), (.0, .705, .20), .016, .016, 6); iron.box((0, .60, .20), (.23, .03, .05)); iron.rod((.15, .60, .20), (.235, .60, .20), .012, .012, 6)   # elevating screw
    h = Kit(); ring(h, [(.040, -.007), (.052, -.007), (.052, .007), (.040, .007)], 7, 60); h.box((0, 0, 0), (.012, .012, .09)); iron.add(h, t=(.232, .60, .20))
    wood.box((0, .52, 0), (.50, .085, .095)); iron.add(turned([(.030, -.375), (.030, .375)], 6, 'x', 70, caps=False), t=(0, .52, 0))   # axle: iron in a wooden bed
    # wheels
    N = 22; w, t = Kit(), Kit()
    ring(t, [(.524, -.026), (.540, -.024), (.540, .024), (.524, .026)], N, 25); t.tris = [q for q in t.tris if np.mean([math.hypot(p[1], p[2]) for p in q[0]]) > .5245]
    ring(w, [(.462, -.024), (.525, -.026), (.525, .026), (.462, .024)], N, 25); w.tris = [q for q in w.tris if np.mean([math.hypot(p[1], p[2]) for p in q[0]]) < .524]
    for k in range(12):
        a = 2 * pi * (k + .5) / 12; d = np.array([0, math.cos(a), math.sin(a)]); w.rod(tuple(d * .05 + np.array([.012, 0, 0])), tuple(d * .468), .021, .015, 4); w.tris = w.tris[:-2]
    w.lathe([(.040, -.062), (.062, -.030), (.064, .030), (.046, .036)], 8, 'x', 35, caps=False)
    t.lathe([(.054, .026), (.050, .036), (0, .036)], 8, 'x', 35, caps=False)
    for m, W in ((wood, w), (iron, t)): k = Kit(); k.add(W, t=(.419, .52, 0)); m.both(k)
    return {'root_mat0': brass, 'root_mat1': wood, 'root_mat2': iron}

# ---------------------------------------------------------------- 12 cm fort gun
RT = lambda z: .759 - .0699 * (z + 1.686)                      # top of the slide rails; the sleigh runs back along this slope
RB = lambda z: .500 - .0245 * (z + 1.705)
def fort_gun_12cm():
    tm0, tm1, sm0, sm1, um0, um1, rm0, rm1 = [Kit() for _ in range(8)]
    # tube: bore, swell, taper and three shrunk-on hoops
    tm0.lathe([(0, -2.75), (.062, -2.75), (.064, -3.23), (.122, -3.25), (.145, -3.225), (.147, -3.14), (.122, -3.05), (.121, -2.99), (.130, -2.98), (.130, -2.94), (.121, -2.93), (.155, -1.44), (.200, -1.40), (.206, -1.28), (.199, -1.27), (.213, -.81), (.268, -.765), (.275, -.65), (.268, -.64), (.270, -.13), (.310, -.09), (.310, .70), (.290, .75), (.290, 1.115), (.270, 1.14), (.215, 1.14), (.215, 1.115), (.198, 1.115)], 18, 'z', 32, caps=False)
    t = turned([(.165, .27), (.165, .36), (.150, .372), (.108, .372), (.108, .495), (.095, .51), (0, .51)], 12, 'x', 35, caps=False); k = Kit(); k.add(t, t=(0, 0, .10)); tm0.both(k)
    # breech screw, its carrier hinge and handles
    tm0.lathe([(.196, 1.115), (.196, 1.165), (.180, 1.178), (.085, 1.178), (.085, 1.21), (.070, 1.222), (0, 1.222)], 18, 'z', 35, caps=False)
    tm1.box((0, 0, 1.196), (.34, .046, .034)); tm1.box((0, 0, 1.196), (.046, .34, .034))
    for s in (-1, 1): tm1.rod((s * .15, 0, 1.20), (s * .15, 0, 1.25), .020, .016, 6)
    tm1.box((.262, 0, 1.155), (.12, .10, .035)); tm1.add(turned([(.026, -.085), (.026, .085)], 8, 'y', 40), t=(.315, 0, 1.125))
    tm1.rod((.25, .10, 1.10), (.25, .40, 1.00), .017, .013, 6); tm1.add(turned([(0, .39), (.026, .403), (.026, .425), (0, .44)], 6, 'y', 60, caps=False), t=(.25, 0, 1.0))   # breech lever
    tm1.plate([(-3.125, .135), (-3.075, .125), (-3.092, .21), (-3.106, .21)], -.007, .007); tm1.box((0, .300, .90), (.07, .03, .06)); tm1.box((0, .335, .90), (.016, .05, .014)); tm1.box((0, .36, .90), (.06, .012, .012))   # sights
    # toothed elevating arc on each side
    e = Kit(); A = [pi * (.06 + .36 * i / 8) for i in range(9)]; P = lambda r, a: (r * math.sin(a), -r * math.cos(a)); O = [P(.70, a) for a in A] + [P(.60, a) for a in A[::-1]]
    e.plate(O, .335, .365)
    for i in range(12): a = pi * (.075 + .030 * i); e.plate([P(.70, a - .032), P(.727, a - .014), P(.727, a + .014), P(.70, a + .032)], .335, .365, back=False)
    e.plate([P(.62, A[1]), P(.62, A[2]), P(.18, A[2] + .1), P(.18, A[1] - .1)], .285, .350, back=False); e.plate([P(.62, A[-3]), P(.62, A[-2]), P(.2, A[-2] + .12), P(.2, A[-3] - .1)], .285, .350, back=False); tm1.both(e)
    # sleigh: two cheeks with a rim, ribs, rivets and trunnion caps
    F = lambda z: RT(z) + .002
    O = [(-.95, F(-.95) + .045), (1.10, F(1.1) + .045), (1.07, .88), (.36, 1.44), (.27, 1.50), (-.07, 1.50), (-.22, 1.47), (-.87, .93)]
    c = Kit(); c.plate(O, .402, .432, edge=False); c.strip(O, .045, .385, .455, True)
    for (z0, y0), (z1, y1) in (((-.02, 1.44), (-.42, .74)), ((.22, 1.44), (.10, .70)),): d = np.array([z1 - z0, y1 - y0]); n = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .018; c.plate([(z0 - n[0], y0 - n[1]), (z1 - n[0], y1 - n[1]), (z1 + n[0], y1 + n[1]), (z0 + n[0], y0 + n[1])], .43, .450, back=False)
    c.plate([(-.98, F(-.98)), (1.13, F(1.13)), (1.13, F(1.13) + .05), (-.98, F(-.98) + .05)], .365, .475)          # shoe on the rail
    cap = [(.10 + .165 * math.cos(a), 1.50 + .12 * math.sin(a)) for a in np.linspace(0, pi, 9)]; c.plate(cap, .380, .460); sm0.both(c)
    sm0.box((0, .80, -.80), (.80, .16, .035)); sm0.box((0, .68, .98), (.80, .12, .035))
    r = Kit()
    for a, b, n in ((O[7], O[6], 6), (O[2], O[3], 6), (O[0], O[1], 9), (O[7], O[0], 3), (O[1], O[2], 3)):
        d = np.array([b[0] - a[0], b[1] - a[1]]); q = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .0225
        if q @ (np.array([.1, 1.0]) - np.array(a)) < 0: q = -q
        for i in range(n): z, y = np.array(a) + d * (i + .75) / (n + .5) + q; r.stud((.455, y, z), .014, .010, n=4)
    for z in (-.09, .29): r.stud((.42, 1.523, z), .022, .022, 1, 1, 6); r.box((.42, 1.512, z), (.076, .022, .075))
    # hand wheel for the elevation, with a pinion under the arc
    w = Kit(); C = (0, .92, .50); ring(w, [(.236, -.013), (.246, -.017), (.262, 0), (.246, .017), (.236, .013)], 18, 60)
    for k in range(6): a = 2 * pi * (k + .5) / 6; w.rod((0, .04 * math.cos(a), .04 * math.sin(a)), (0, .24 * math.cos(a), .24 * math.sin(a)), .015, .011, 4); w.tris = w.tris[:-2]
    w.lathe([(.05, -.028), (.05, .016), (.035, .022)], 8, 'x', 50); h = Kit(); h.add(w, t=(.552, *C[1:])); h.rod((.33, .92, .50), (.54, .92, .50), .026, .026, 6); h.add(turned([(.065, .455), (.065, .475), (.05, .487)], 10, 'x', 35, caps=False), t=(0, .92, .5))
    r.add(h); sm1.both(r)
    # slide: two I-beams, thinner to the back, on four rollers that run round the pivot
    b = Kit(); Z = (-1.70, 2.0); xi, xo = .35, .49
    b.plate([(Z[0], RB(Z[0]) + .02), (Z[1], RB(Z[1]) + .02), (Z[1], RT(Z[1]) - .02), (Z[0], RT(Z[0]) - .02)], .405, .435, edge=False)
    b.plate([(Z[0], RT(Z[0]) - .028), (Z[1], RT(Z[1]) - .028), (Z[1], RT(Z[1])), (Z[0], RT(Z[0]))], xi, xo); b.plate([(Z[0], RB(Z[0])), (Z[1], RB(Z[1])), (Z[1], RB(Z[1]) + .024), (Z[0], RB(Z[0]) + .024)], xi, xo)
    for z in (Z[0] + .012, -.75, .2, 1.15, Z[1] - .012): b.plate([(z - .012, RB(z) + .01), (z + .012, RB(z) + .01), (z + .012, RT(z) - .01), (z - .012, RT(z) - .01)], xi + .012, xo - .012)
    um1.both(b)
    for z in (-1.5, .2, 1.9): um1.box((0, (RT(z) + RB(z)) / 2, z), (.82, (RT(z) - RB(z)) * .62, .06), turn_x(.05))
    for z in (-1.60, 1.93): um1.box((0, RT(z) + .045, z), (.96, .09, .05))                                          # stops at both ends
    u = Kit()
    for z, x in ((-1.45, .40), (1.75, .40)):
        R0 = math.hypot(z, x); a = math.atan2(x, z); w = Kit(); w.lathe([(0, -.040), (.150, -.05), (.205, -.05), (.205, -.036), (.190, -.030), (.190, .045), (.150, .045), (0, .034)], 14, 'z', 35, caps=False)
        M = turn_y(a); u.add(w, M, (x, .197, z)); T = RB(z) - .197 + .012
        g = Kit(); q = Kit(); q.plate([(-.055, -.05), (.055, -.05), (.10, T), (-.10, T)], -.012, .012); q.stud((.012, 0, 0), .034, .022, 0, 1, 6); Y = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
        g.add(q, Y, (0, 0, .089)); g.add(q, np.diag([1, 1, -1]) @ Y, (0, 0, -.089)); um1.add(g, M, (x, .197, z)); um1.add(g, np.diag([-1, 1, 1]) @ M, (-x, .197, z))
    # two recoil cylinders between the beams
    for x in (-.17, .17):
        k = Kit(); k.lathe([(.045, -1.46), (.045, -1.18), (.092, -1.18), (.092, .39)], 10, 'z', 35); um0.add(k, turn_x(.06), (x, .545, 0))
    um0.both(u)
    # base: rammed-earth drum, slabs round the edge, iron racers
    S = 1.7; N = 40; an = lambda k, n=N: 2 * pi * k / n; at = lambda r, y, a: (r * math.sin(a), y, r * math.cos(a)); rng = np.random.default_rng(12)
    wob = 1 + rng.uniform(-.006, .002, N); wob = np.append(wob, wob[0])
    rows = [(2.385, -.09, 0), (2.36, .05, .14), (2.32, .22, .31), (2.10, .22, .43)]
    rm0.grid([[at(r * wob[k], y, an(k)) for k in range(N + 1)] for r, y, _ in rows], [[(k * round(2 * pi * 2.35 / S) / N, v / S * 1.0) for k in range(N + 1)] for *_, v in rows], 40, True)
    top = [(2.13, .20), (2.12, .288), (.0, .30)]
    P = [[at(r, y, an(k, 26)) for k in range(27)] for r, y in top]; rm0.grid(P, [[(p[0] / S, p[2] / S + (.3 - p[1])) for p in q] for q in P], 40, True)
    n = 22
    for k in range(n):
        a0, a1 = an(k + .035 + rng.uniform(0, .03), n), an(k + .965 - rng.uniform(0, .03), n); am = (a0 + a1) / 2; ro, ri, y = 2.385 + rng.uniform(-.02, .015), 2.10, .322 + rng.uniform(-.012, .008); b = .022; ou, ov = rng.uniform(0, 1, 2)
        c = lambda r, y, a, i=0: at(r, y, a); da = b / 2.2
        lo = [at(r, .215, a) for a in (a0, am, a1) for r in (ri, ro)]; mi = [at(r, y - b, a) for a in (a0, am, a1) for r in (ri, ro)]; hi = [at(r, y, a) for a in (a0 + da, am, a1 - da) for r in (ri + b, ro - b)]
        L = [1, 3, 5, 4, 2, 0]                                                                                       # round the slab, seen from above
        uvw = lambda p: (ou + (p[0] * math.cos(am) - p[2] * math.sin(am)) / S, ov + (p[0] * math.sin(am) + p[2] * math.cos(am)) / S); side = lambda i, y: (ou + i * .21, ov + y / S)
        for i in range(6):
            p, q = L[i], L[(i + 1) % 6]
            if {p, q} not in ({0, 2}, {2, 4}): rm0.poly([lo[p], lo[q], mi[q], mi[p]], [side(i, 0), side(i + 1, 0), side(i + 1, .09), side(i, .09)], 25)
            rm0.poly([mi[p], mi[q], hi[q], hi[p]], [uvw(mi[p]), uvw(mi[q]), uvw(hi[q]), uvw(hi[p])], 25)
        for i in (0, 2): Q = [hi[i], hi[i + 1], hi[i + 3], hi[i + 2]]; rm0.poly(Q, [uvw(p) for p in Q], 25)
    for R0 in (math.hypot(1.45, .40), math.hypot(1.75, .40)):
        q = Kit(); q.lathe([(R0 - .055, .285), (R0 - .045, .343), (R0 + .035, .343), (R0 + .045, .285)][::-1], 40, 'y', 30, caps=False); rm1.add(q)
        for k in range(12):
            a = an(k + .5, 12); g = Kit(); g.box((0, .305, R0), (.09, .022, .20)); g.tris = [t for t in g.tris if not all(abs(p[1] - .294) < 1e-6 for p in t[0])]
            rm1.add(g, turn_y(a))
    rm1.lathe([(.36, .285), (.36, .318), (.34, .328), (.16, .334), (.14, .44)], 16, 'y', 35)             # pivot plate
    for k in range(8): rm1.stud(at(.27, .329, an(k, 8)), .024, .018, 1, 1, 4)
    um1.box((0, .26, .01), (.20, .33, .22)); um1.box((0, .425, .10), (.80, .05, .22))
    return {'tube_mat0': tm0, 'tube_mat1': tm1, 'slide_mat0': sm0, 'slide_mat1': sm1, 'turn_mat1': um1, 'turn_mat0': um0, 'root_mat0': rm0, 'root_mat1': rm1}

# ---------------------------------------------------------------- file: scene, materials and pictures come from the one being replaced
def write(name, parts):
    path = f'{DIR}/{name}.glb'; b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); old = b[28 + n:]
    if name == 'mountain_gun' and len(j['materials']) == 2:
        j['materials'].append({'name': 'mat2', 'pbrMetallicRoughness': {'baseColorFactor': [.052, .050, .050, 1], 'metallicFactor': .6, 'roughnessFactor': .6}})
        j['nodes'].append({'name': 'root_mat2', 'mesh': 2}); j['meshes'].append({'primitives': [{'material': 2}]}); next(o for o in j['nodes'] if o['name'] == 'root')['children'].append(len(j['nodes']) - 1)
    blob, views, acc, tris = b'', [], [], 0
    def put(d, **k):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), **k}); blob += d + b'\0' * (-len(d) % 4); return len(views) - 1
    node = lambda o: next(p for p in j['nodes'] if p.get('mesh') == o)['name']
    for i, m in enumerate(j['meshes']):
        V, I = parts[node(i)].build(); tris += len(I) // 3; at = {}
        for k, a, b0, w in (('POSITION', 0, 3, 'VEC3'), ('NORMAL', 3, 6, 'VEC3'), ('TEXCOORD_0', 6, 8, 'VEC2')):
            q = V[:, a:b0]; at[k] = len(acc); acc.append({'bufferView': put(q.tobytes(), target=34962), 'componentType': 5126, 'count': len(q), 'type': w, **({'min': q.min(0).tolist(), 'max': q.max(0).tolist()} if a == 0 else {})})
        acc.append({'bufferView': put(I.tobytes(), target=34963), 'componentType': 5123 if I.dtype == np.uint16 else 5125, 'count': len(I), 'type': 'SCALAR'}); m['primitives'][0].update(attributes=at, indices=len(acc) - 1, mode=4)
        print('  ', node(i), len(I) // 3, V[:, :3].min(0).round(3), V[:, :3].max(0).round(3))
    for im in j.get('images', []): v = j['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); im['bufferView'] = put(old[o:o + v['byteLength']])
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/siege/guns.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {tris} triangles, {os.path.getsize(path) / 1024:.0f} KB')

if __name__ == '__main__':
    for k in sys.argv[1:] or ('mountain_gun', 'fort_gun_12cm'): write(k, globals()[k]())
