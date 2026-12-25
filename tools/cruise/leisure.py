"""Four leisure pieces of the liner: glass display case, pool changing cabin, swinging ad board, costume rack.
python3 tools/cruise/leisure.py [name ...]   (needs numpy and bpy, see kit.py). Mouldings are mitred profiles and planks are real planks, so the triangles go where the eye does."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import ship
from shapes import ROOT
sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace; X, Y, Z = np.eye(3)
JOINT = [493, 80, 67, 64, 262, 444, 423, 87]                     # teak_c.jpg is eight planks side by side; the row of the one joint in each

# ---------- flat pieces with the grain along `g`
def lay(m, mat, P, g, off):
    """texture coordinates of coplanar points: v runs along the grain"""
    P = np.asarray(P, float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n) + 1e-12; g = np.asarray(g, float) - n * (n @ g)
    if np.linalg.norm(g) < .1: g = np.cross(n, X if abs(n[0]) < .9 else Y)
    g /= np.linalg.norm(g); u, v = P @ np.cross(g, n), P @ g; k = MATS[mat].get('m', 1)
    if mat == 'Teak': j = int(off[0] * 8); w = max(np.ptp(u), 1e-6); s = min(w / 1.2, .105); return np.stack([(j + .5) / 8 + ((u - u.min()) / w - .5) * s, 1 - (JOINT[j] / 512 + .03) - (v - v.min()) / 1.25 - off[1] * .1], 1)   # one board of the picture per piece
    if mat.startswith('Costume'): return np.stack([u / k * 1.6 + off[0], v / k * .09 + off[1]], 1)     # paint drawn out along the board
    return np.stack([u / k + off[0], v / k + off[1]], 1)
def face(m, mat, P, g=Y, off=None, ang=40):
    P = np.asarray(P, float); off = m.rng.random(2) if off is None else off; U = lay(m, mat, P, g, off); i = np.arange(1, len(P) - 1); m.tris(mat, np.stack([P[i * 0], P[i], P[i + 1]], 1), np.stack([U[i * 0], U[i], U[i + 1]], 1), ang)
def bx(m, mat, x0, y0, z0, x1, y1, z1, g=Y, skip=''):
    """plain box; skip: faces nobody sees, of xXyYzZ (capital = the far side)"""
    c = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k]); off = m.rng.random(2)
    for n, q in dict(x=((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), X=((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), y=((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), Y=((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), z=((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)), Z=((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))).items():
        if n not in skip: face(m, mat, [c(*i) for i in q], g, off)
def mitre(m, mat, a, b, prof, up='z', ang=30):
    """moulding round a 2a x 2b rectangle, corners mitred. prof: (out, along the axis `up`), from the foot outside, over the top, to the inside"""
    for (p, q), g in zip((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))), (0, 1, 0, 1)):
        off = m.rng.random(2); at = lambda c, o, h: (c[0] * (a + o), c[1] * (b + o), h) if up == 'z' else (c[1] * (b + o), h, c[0] * (a + o)); d = (X, Y)[g] if up == 'z' else (Z, X)[g]
        for (o0, h0), (o1, h1) in zip(prof, prof[1:]): face(m, mat, [at(p, o0, h0), at(q, o0, h0), at(q, o1, h1), at(p, o1, h1)], d, off, ang)
def fielded(m, x, y, z, w, h, mat='Mahogany', bead='Brass', ry=0, d=.012, g=Y, edge=.045):
    """raised panel in a brass bead, on a wall whose surface is z"""
    with m.at(x, y, z, rot('y', ry)):
        mitre(m, bead, w / 2, h / 2, [(0, 0), (-.003, .009), (-.011, .009), (-.014, 0)]); a, b = w / 2 - edge, h / 2 - edge; mitre(m, mat, a, b, [(edge - .02, 0), (0, d)]); face(m, mat, [(-a, -b, d), (a, -b, d), (a, b, d), (-a, b, d)], g)
def plank(m, mat, x0, x1, y0, top, z0, z1, ends=''):
    """upright board with its outer (+z) edges eased; top(x) gives the cut"""
    e = .006; off = m.rng.random(2); q = lambda xa, za, xb, zb: face(m, mat, [(xa, y0, za), (xb, y0, zb), (xb, top(xb), zb), (xa, top(xa), za)], Y, off, 20)
    q(x0, z1 - e, x0 + e, z1); q(x0 + e, z1, x1 - e, z1); q(x1 - e, z1, x1, z1 - e); q(x1, z0, x0, z0)
    if 'y' in ends: face(m, mat, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], X, off)
    if 'x' in ends: face(m, mat, [(x0, y0, z0), (x0, y0, z1 - e), (x0, top(x0), z1 - e), (x0, top(x0), z0)], Y, off); face(m, mat, [(x1, y0, z1 - e), (x1, y0, z0), (x1, top(x1), z0), (x1, top(x1), z1 - e)], Y, off)
    if 'Y' in ends: face(m, mat, [(x0, top(x0), z1), (x1, top(x1), z1), (x1, top(x1), z0), (x0, top(x0), z0)], X, off)

def tbox(m, x, y, z, w, h, d, ch):
    """chamfered teak box cut from one board of the picture, grain along its longest side"""
    m.box('Teak', x, y, z, w, h, d, ch); L = m.parts[m.node]['Teak']; S = V(w, h, d); g = int(np.argmax(S)); G = m.M[-1][0][:, g]; j = int(m.rng.integers(8)); s = min(np.sort(S)[1] / 1.2, .105)
    for i in (-2, -1): P, _, a = L[i]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; t = np.cross(G, n); u = np.einsum('tkc,tc->tk', P - m.M[-1][0] @ V(x, y, z) - m.M[-1][1], t); v = P @ G; L[i] = (P, np.stack([(j + .5) / 8 + u / np.sort(S)[1] * s, 1 - (JOINT[j] / 512 + .03) - (v - (m.M[-1][0] @ V(x, y, z) + m.M[-1][1]) @ G + S[g] / 2) / max(1.25, S[g] * 1.05)], 2), a)

# ---------- glass display case
def display_case(m):
    a, b = .65, .33; mitre(m, 'Brass', b, a, [(-.022, 0), (-.022, .075), (-.03, .075)], 'y'); mitre(m, 'Mahogany', b, a, [(-.03, .07), (0, .07), (0, .115), (-.012, .135), (-.022, .14), (-.022, .655), (-.012, .665), (-.012, .68), (0, .7), (0, .728), (-.004, .733), (-.03, .733)], 'y')
    f = b - .022; [fielded(m, x, .398, f, w, .42) for x, w in ((-.415, .3), (0, .4), (.415, .3))]; [fielded(m, x, .398, -f, .56, .42, ry=180) for x in (-.305, .305)]; [fielded(m, s * (a - .022), .398, 0, .43, .42, ry=90 * s) for s in (-1, 1)]
    for x in (-.232, .232, -.594, .594): bx(m, 'Mahogany', x - .02, .14, f, x + .02, .655, f + .01, Y, 'zyY'); bx(m, 'Brass', x - .024, .625, f, x + .024, .64, f + .015, X, 'z'); bx(m, 'Brass', x - .024, .15, f, x + .024, .165, f + .015, X, 'z')
    bx(m, 'Brass', -.05, .37, -f - .02, -.04, .43, -f, Y, 'Z'); bx(m, 'Brass', .04, .37, -f - .02, .05, .43, -f, Y, 'Z')        # finger pulls of the clerk's doors
    c, d = .62, .3; mitre(m, 'Brass', d, c, [(.008, .73), (.008, .75), (-.012, .75), (-.012, .735)], 'y'); mitre(m, 'Brass', d, c, [(.01, 1.05), (.01, 1.07), (-.01, 1.07), (-.01, 1.05), (.01, 1.05)], 'y'); [bx(m, 'Brass', x * c - .01, .75, z * d - .01, x * c + .01, 1.05, z * d + .01, Y, 'yY') for x in (-1, 1) for z in (-1, 1)]
    for P in ([(-c, .75, d), (c, .75, d), (c, 1.05, d), (-c, 1.05, d)], [(c, .75, d), (c, .75, -d), (c, 1.05, -d), (c, 1.05, d)], [(c, .75, -d), (-c, .75, -d), (-c, 1.05, -d), (c, 1.05, -d)], [(-c, .75, -d), (-c, .75, d), (-c, 1.05, d), (-c, 1.05, -d)], [(-c, 1.063, d), (c, 1.063, d), (c, 1.063, -d), (-c, 1.063, -d)]): face(m, 'Glass', P)
    c, d = .608, .288; [face(m, 'Velvet', [(s * c, y, z) for y, z in q][::-s]) for s in (-1, 1) for q in (((.735, d), (.752, d - .012), (.752, .05), (.735, .05)), ((.735, .05), (.752, .05), (.79, .035), (.8, .02), (.8, -d), (.735, -d)))]; face(m, 'Velvet', [(c, .735, -d), (-c, .735, -d), (-c, .8, -d), (c, .8, -d)]); m.grid('Velvet', [[(x, y, z) for x in (-c, -.2, .2, c)] for y, z in ((.74, d), (.752, d - .012), (.752, .05), (.79, .035), (.8, .02), (.8, -d))], ang=50)       # cloth over a low step
    for x, h in ((-.4, 1), (0, 1.14), (.4, 1)):                                   # neck stands: shoulders, throat, cut top
        P = [(.062, 0), (.066, .02), (.074, .07), (.07, .098), (.034, .125), (.027, .15), (.03, .172), (.0, .176)]; m.lathe('Velvet', [(r * h, y * h) for r, y in P], 10, x, .8, -.13, ang=70, sz=.62)
        t = lin(0, 2 * pi, 16, endpoint=False); k = (1 + cs(t)) / 2; r = np.interp(k, [0, .5, 1], [.034, .052, .058]) * h; dy = .8 + h * np.interp(k, [0, .45, 1], [.14, .113, .058]); m.tube('Brass', np.stack([x + r * sn(t), dy, -.13 + .003 + np.interp(k, [0, .5, 1], [-.026, .024, .052]) * h], 1), .0042, 4, True)
        m.ball('Brass', x, .8 + .045 * h, -.13 + .052 * h, .0125, 6, 1.5)
    for x in (-.4, .4):                                                           # ring rolls
        m.grid('Velvet', [[(x + q, .752 + .024 * sn(t), .175 + .03 * cs(t)) for q in (-.13, .13)] for t in lin(0, pi, 6)], ang=80); [m.torus('Brass', x + q, .772, .172, .0125, .003, 8, 3, 'x') for q in (-.09, -.03, .03, .09)]
    m.lathe('Velvet', [(.06, 0), (.055, .018), (0, .024)], 10, 0, .752, .17, ang=80)                                        # bangles on a round cushion
    for dx, dz, R in ((-.012, .004, .036), (.02, -.006, .028)):
        with m.at(dx, .783, .17 + dz, rot('x', 12 + dx * 500)): m.torus('Brass', 0, 0, 0, R, .0045, 14, 4, 'y')

# ---------- pool changing cabin
def beach_cabin(m):
    W, D = 1.4, 1.3; z = D / 2; pk, k = 2.512, .5095; two = lambda i: 'White' if i % 2 else 'Costume6'; roof = lambda x: pk - k * abs(x)      # roof(x): underside of the roof
    for i in range(8): x0 = -W / 2 + i * W / 8; e = x0 + W / 8; plank(m, two(i), x0, e, 2.13, roof, z - .03, z + .005, 'y')
    with m.at(0, 0, 0, rot('y', 180)): [plank(m, two(i), -W / 2 + i * W / 8, -W / 2 + (i + 1) * W / 8, .04, roof, z - .02, z + .012) for i in range(8)]
    for s in (-1, 1):
        with m.at(0, 0, 0, rot('y', 90 * s)): [plank(m, two(i), -z + i * D / 7, -z + (i + 1) * D / 7, .04, lambda x: roof(W / 2), W / 2 - .02, W / 2 + .012) for i in range(7)]
        tbox(m, s * (W / 2 - .02), 1.09, z, .09, 2.18, .09, .009); bx(m, 'Teak', s * W / 2 - .03, 0, -z - .025, s * W / 2 + .03, 2.17, -z + .035, Y, 'yY'); bx(m, 'Teak', s * W / 2 - .02, 0, -z, s * W / 2 + .022, .09, z, Z, 'y')
    bx(m, 'Teak', -W / 2, 0, -z - .022, W / 2, .09, -z + .02, X, 'y'); [bx(m, 'Teak', -W / 2, .02, -z + i * D / 6, W / 2, .06, -z + (i + 1) * D / 6, X, 'xXyzZ' if i < 5 else 'xXyz') for i in range(6)]; tbox(m, 0, 2.125, z, W - .13, .1, .07, .009); tbox(m, 0, .045, z + .02, W - .13, .09, .06, .009)
    # roof: lapped boards on each side, ridge cap, cut bargeboards
    L, zz, n = np.hypot(.733, .733 * k), .75, 6; A = np.degrees(np.arctan(k))
    for s in (-1, 1):
        R = rot('z', -A) if s > 0 else rot('y', 180) @ rot('z', -A)
        with m.at(0, pk, 0, R):                                                   # x runs down the slope, y out of it
            face(m, 'Teak', [(0, 0, -zz), (L, 0, -zz), (L, 0, zz), (0, 0, zz)], Z)
            for i in range(n):
                x0, x1 = L * i / n - .012, L * (i + 1) / n; x0 = max(x0, 0); lo, hi = .012, .034; off = m.rng.random(2)
                for P, g in (([(x0, lo, zz), (x1, hi, zz), (x1, hi, -zz), (x0, lo, -zz)], Z), ([(x1, 0, zz), (x1, 0, -zz), (x1, hi, -zz), (x1, hi, zz)], Z), ([(x0, 0, zz), (x1, 0, zz), (x1, hi, zz), (x0, lo, zz)], X), ([(x1, 0, -zz), (x0, 0, -zz), (x0, lo, -zz), (x1, hi, -zz)], X)): face(m, 'Teak', P, g, off, 20)
            for e, cut in ((1, 1), (-1, 0)):
                f = 1 if s * e > 0 else -1; zc = f * (zz - .006)                  # front edge gets a scalloped white board, the back a plain one
                N, seg = 7, 5; X0, X1 = 0, L - .006; q = lin(0, 1, N * seg + 1) if cut else np.array([0, 1.]); low = -.05 - (.03 * np.abs(sn(q * N * pi)) if cut else 0 * q); xs = X0 + (X1 - X0) * q; xs = np.where(xs < .06, np.maximum(xs, -low * k - .004), xs) if cut else np.array([.026, X1])
                top = np.stack([np.where(q == 0, 0, xs), 0 * q + .008, 0 * q], 1); bot = np.stack([xs, low, 0 * q], 1); mt = 'White' if cut else 'Teak'
                for t, sg in ((zc + f * .012, f), (zc - f * .012, -f)):
                    if cut or sg == f: m.grid(mt, [bot + [0, 0, t], top + [0, 0, t]], flip=sg < 0)
                m.grid(mt, [bot + [0, 0, zc - .012], bot + [0, 0, zc + .012]], ang=60)
    for s in (-1, 1): face(m, 'Teak', [(0, pk + .052, zz + .004), (s * .085, pk + .052 - .085 * k, zz + .004), (s * .085, pk + .052 - .085 * k, -zz - .004), (0, pk + .052, -zz - .004)][::s], Z); face(m, 'Teak', [(s * .085, pk + .052 - .085 * k, zz + .004), (s * .085, pk + .025 - .085 * k, zz + .004), (s * .085, pk + .025 - .085 * k, -zz - .004), (s * .085, pk + .052 - .085 * k, -zz - .004)][::s], Z)
    for f in (-1, 1): face(m, 'Teak', [(-.085, pk + .052 - .085 * k, f * (zz + .004)), (-.085, pk + .025 - .085 * k, f * (zz + .004)), (0, pk + .012, f * (zz + .004)), (.085, pk + .025 - .085 * k, f * (zz + .004)), (.085, pk + .052 - .085 * k, f * (zz + .004)), (0, pk + .052, f * (zz + .004))][::f], X)
    # round vent in the gable
    m.torus('Brass', 0, 2.29, z + .012, .082, .011, 20, 6); m.lathe('Teak', [(.082, 0), (0, .001)], 16, 0, 2.29, z + .007, rot('x', 90))
    for y in (-.045, 0, .045):
        with m.at(0, 2.29 + y, z + .016, rot('x', 35)): bx(m, 'Teak', -(.078 ** 2 - y * y) ** .5, -.02, -.003, (.078 ** 2 - y * y) ** .5, .02, .003, X, 'z')
    # inside: rail with hooks
    tbox(m, 0, 1.7, -z + .035, W - .1, .07, .025, .004); [m.tube('Brass', [(x, 1.7, -z + .045), (x, 1.68, -z + .105), (x, 1.72, -z + .12)], .008, 6) for x in (-.4, 0, .4)]
    for s, nme in ((-1, 'door_L'), (1, 'door_R')):
        w = W / 2 - .07
        with m.part(nme, (s * w, 0, z)):
            t = lambda q: 2.07; e = lambda i: (s * (i * (w - .003) / 4 + .0015), s * ((i + 1) * (w - .003) / 4 + .0015)); f = z + .0125
            for i in range(4): a, b = sorted(e(i)); plank(m, two(i + (s > 0)), a, b, .11, t, z - .0125, f, 'yY' + ('xX' if i in (0, 3) else ''))
            a, b = sorted((s * .012, s * (w - .01))); c = (a + b) / 2; [tbox(m, c, y, f + .009, b - a, h, .02, .005) for y, h in ((.15, .08), (1.02, .09), (1.5, .07), (2.03, .08))]
            [tbox(m, q, 1.762, f + .009, .06, .455, .02, .005) for q in (a + .03, b - .03)]                                                   # shutter with slanting slats
            for i in range(7):
                with m.at(c, 1.57 + i * .063, f + .005, rot('x', 38)): bx(m, 'Teak', -(b - a) / 2 + .055, -.035, -.004, (b - a) / 2 - .055, .035, .004, X, 'zxX')
            p, q = V(s * (w - .045), .2), V(s * .05, .97); d = q - p; l = np.linalg.norm(d); g = np.degrees(np.arctan2(d[1], d[0]))                    # brace rises from the hinge side
            with m.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, f + .007, rot('z', g)): tbox(m, 0, 0, 0, l + .05, .075, .015, .004)
            for y in (.15, 2.03):                                                  # strap hinges
                xs = (s * (w - .004), s * (w - .2), s * (w - .24)); hh = (.017, .012, 0); P = [(xs[0], y - hh[0]), (xs[1], y - hh[1]), (xs[2], y), (xs[1], y + hh[1]), (xs[0], y + hh[0])]; P = P if s < 0 else P[::-1]; face(m, 'Brass', [(q, r, f + .0225) for q, r in P], X); [face(m, 'Brass', [(*P[i], f + .0185), (*P[(i + 1) % 5], f + .0185), (*P[(i + 1) % 5], f + .0225), (*P[i], f + .0225)], X) for i in range(5)]; m.cyl('Brass', s * (w - .004), y, f + .02, .009, .06, 8)
            bx(m, 'Brass', s * .06 - .02, .99, f + .018, s * .06 + .02, 1.13, f + .023, Y, 'z'); m.ball('Brass', s * .06, 1.08, z + .055, .021, 10); m.tube('Brass', [(s * .06, 1.08, f + .02), (s * .06, 1.08, z + .05)], .009, 6)

# ---------- ad board on a stand
def ad_board(m):
    for x in (-.66, .5):                                                          # cast feet, one under the pole, one under the free end
        S = [(-.3, 0, .016), (-.3, .022, .014), (-.2, .034, .016), (-.045, .075, .026), (.045, .075, .026), (.2, .034, .016), (.3, .022, .014), (.3, 0, .016)]
        for (z0, y0, a), (z1, y1, b) in zip(S, S[1:]): face(m, 'Brass', [(x - a, y0, z0), (x - b, y1, z1), (x + b, y1, z1), (x + a, y0, z0)], Z, ang=30); face(m, 'Brass', [(x + a, 0, z0), (x + a, y0, z0), (x + b, y1, z1), (x + b, 0, z1)], Z); face(m, 'Brass', [(x - b, 0, z1), (x - b, y1, z1), (x - a, y0, z0), (x - a, 0, z0)], Z)
    m.tube('Brass', [(-.66, .055, 0), (.5, .055, 0)], .018, 8); m.box('Brass', .5, .1, .07, .05, .07, .12, .006); m.box('Brass', -.66, .075, .07, .06, .05, .14, .006)       # the free end rests on a small shoe
    m.lathe('Brass', [(.038, .08), (.038, .1), (.025, .115), (.025, 2.05), (.034, 2.06), (.034, 2.075), (.018, 2.09), (.04, 2.125), (.034, 2.15), (0, 2.175)], 12, -.66, 0, .1); [m.lathe('Brass', [(.025, -.05), (.033, -.045), (.033, .045), (.025, .05)], 12, -.66, y, .1) for y in (.42, 1.74)]
    with m.part('board', (-.66, 0, .1)):
        F, B = .125, .075; bx(m, 'Mahogany', -.63, .15, B, .63, 2.04, F, Y, 'Y')
        with m.at(0, 0, .1): mitre(m, 'Mahogany', .025, .63, [(0, 2.015), (.012, 2.03), (.012, 2.045), (.0, 2.06), (-.025, 2.06)], 'y'); mitre(m, 'Mahogany', .025, .63, [(0, .15), (.012, .15), (.012, .175), (0, .19)], 'y')
        a = [(-.4 + .8 * q, 2.06 + .085 * sn(pi * q)) for q in lin(0, 1, 9)]; face(m, 'Mahogany', [(p, q, .112) for p, q in a[::-1]], X); face(m, 'Mahogany', [(p, q, .088) for p, q in a], X)       # low arched crest with a brass rim
        m.grid('Brass', [[(p, q, .116) for p, q in a], [(p, q, .084) for p, q in a]], ang=60); m.grid('Brass', [[(p, q - .01, .116) for p, q in a], [(p, q, .116) for p, q in a]])
        pic(m, 'Window3', -.55, .5, .55, 1.86, .1265)
        with m.at(0, 1.18, F): mitre(m, 'Brass', .59, .72, [(0, 0), (0, .012), (-.008, .02), (-.026, .02), (-.034, .008), (-.045, .001)])
        with m.at(0, .325, F): mitre(m, 'Brass', .59, .115, [(0, 0), (-.003, .012), (-.014, .012), (-.018, .002)]); m.grid('Damask', [[(x * .573, y * .098, .001 + .014 * (1 - x ** 4) * (1 - y ** 4)) for x in lin(-1, 1, 7)] for y in lin(-1, 1, 4)], uv=np.array([[(x * .573 / .55 + .25, y * .098 / .55 + .25) for x in lin(-1, 1, 7)] for y in lin(-1, 1, 4)]), ang=80)
        with m.at(0, 1.957, F): mitre(m, 'Brass', .45, .036, [(0, 0), (-.003, .01), (-.01, .01), (-.014, .005)]); face(m, 'Brass', [(-.436, -.022, .005), (.436, -.022, .005), (.436, .022, .005), (-.436, .022, .005)], X); [face(m, 'Mahogany', [(x - r, 0, .007), (x, -r * .6, .007), (x + r, 0, .007), (x, r * .6, .007)], X) for x, r in ((0, .025), (-.13, .015), (.13, .015), (-.24, .01), (.24, .01))]
        for x in (-.32, .32): m.tube('Brass', [(x, 2.03, F), (x, 2.075, .17), (x, 2.075, .235), (x, 2.05, .262)], .008, 6)                         # picture light: one long trough, bulbs behind its lip
        t = lin(-.35 * pi, .75 * pi, 7); tr = [(2.022 + .034 * sn(q), .262 + .034 * cs(q)) for q in t]; m.grid('Brass', [[(-.45, y, z), (.45, y, z)] for y, z in tr], ang=80); m.grid('Brass', [[(-.45, 2.022 + (y - 2.022) * .92, .262 + (z - .262) * .92), (.45, 2.022 + (y - 2.022) * .92, .262 + (z - .262) * .92)] for y, z in tr[::-1]], ang=80)
        for s in (-1, 1): face(m, 'Brass', [(s * .45, y, z) for y, z in tr][::-s], Z)
        for x in (-.28, 0, .28): m.tube('Lamp', [(x - .1, 2.016, .258), (x + .1, 2.016, .258)], .015, 6)
        for y, h in ((.62, .74), (1.52, .86)): fielded(m, 0, y, B, 1.06, h, ry=180, bead='Mahogany', d=.01)
        m.tube('Brass', [(.585, 1.0, B), (.585, 1.0, B - .035), (.585, 1.18, B - .035), (.585, 1.18, B)], .008, 6)

# ---------- costume rack
class Lite(Model):
    """the light copy (_mid): same parts and materials, about half the sides on every round thing and fewer rows of cloth"""
    lite = True; few = staticmethod(lambda n: max(4, n // 2))
    def lathe(s, mat, prof, seg=24, *a, **k): super().lathe(mat, prof, s.few(seg), *a, **k)
    def tube(s, mat, pts, r, seg=8, closed=False): super().tube(mat, pts, r, s.few(seg), closed)
    def box(s, mat, x, y, z, w, h, d, ch=0, grain=None): bx(s, mat, x - w / 2, y - h / 2, z - d / 2, x + w / 2, y + h / 2, z + d / 2)
    def cyl(s, mat, x, y, z, r, h, seg=16, axis='y', ch=0): s.lathe(mat, [(0, -h / 2), (r, -h / 2), (r, h / 2), (0, h / 2)], seg, x, y, z, {'y': None, 'x': rot('z', -90), 'z': rot('x', 90)}[axis])
    def ball(s, mat, x, y, z, r, seg=14, sy=1): s.lathe(mat, [(0, -r), (r * .8, -r * .6), (r * .8, r * .6), (0, r)], seg, x, y, z, ang=80)
Model.lite = False
class Cloth:
    """One hanging garment, thin along x, front towards +x. Rows are (depth below the hanger, half width, half thickness, fold height)."""
    def __init__(s, r, folds, neck): s.r, s.folds, s.neck = r, folds, neck; s.ph = r.random(4) * 6
    def at(s, a, d, w, t, f, grow=0):
        c, q = cs(a), sn(a); u = .55 * c + .45 * (1 - 2 / pi * np.arccos(np.clip(c, -1, 1))); z = (w + grow * .6) * u; x = np.sign(q) * ((t + grow) * np.abs(q) ** .7); front = q > 0
        dip = np.where(front, s.neck, .025) * np.clip(1 - (z / .07) ** 2, 0, 1); top = -.38 * np.maximum(np.abs(z) - .06, 0) - dip; y = -d + top * max(0, 1 - d / .34)
        k = s.folds * u * pi + s.ph[0] + np.where(front, 0, 1.7); wave = np.abs(sn(k)) ** .8 * 2 - 1 + .35 * sn(2.3 * k + s.ph[1]); x = x + np.sign(q) * f * wave * np.abs(q) ** .4 + .010 * sn(3 * d + s.ph[2]); z = z + .5 * f * sn(1.9 * k + s.ph[3]) * np.abs(u)
        return np.stack([x, y, z], 1)
def hanger(m): m.tube('Steel', [(0, -.075, -.16), (0, -.012, -.03), (0, .0, 0), (0, -.012, .03), (0, -.075, .16)], .005, 4); m.tube('Steel', [(0, .0, 0), (0, .055, 0)] + [(0, .087 + .022 * sn(t), .022 * cs(t)) for t in lin(-1.2, 3.2, 7)], .0032, 4)
def ring(m, mat, c, a, rows, grow=0, close=True, ang=70): m.grid(mat, [c.at(a, *q, grow=grow) for q in rows][::-1], close, ang=ang)
def sleeve(m, mat, pts, rad, seg=9): m.tube(mat, pts, rad, seg); L = m.parts[m.node][mat]; L[-1] = (*L[-1][:2], 88)
def gown(m, mat, trim, L, seed):
    r = np.random.default_rng(seed); c = Cloth(r, 4 + seed % 2, .13); n = 14 if m.lite else 32; a = np.arange(n) / n * 2 * pi; hanger(m); W = L - .37
    R = [(0, .165, .012, 0), (.04, .178, .03, 0), (.1, .176, .042, .001), (.18, .162, .044, .002), (.27, .14, .036, .003), (.36, .122, .03, .003)] + [(.37 + W * v, .125 + .135 * v ** .75, .034 + .012 * v, .004 + .013 * v ** .7) for v in (.05, .22, .45, .7, 1)]; ring(m, mat, c, a, [R[i] for i in (0, 1, 3, 5, 9, 10)] if m.lite else R)
    ring(m, trim, c, a, [(.335, .127, .034, .003), (.352, .127, .036, .003), (.385, .127, .036, .003)], .005); m.grid(trim, [[(.047 + .004 * j, -.37 - .30 * j / 3, q + .012 * j / 3 + .006 * sn(j * 2 + q * 60)) for q in (.02, .055)][::-1] for j in range(4)][::-1])       # sash and its hanging end
    h = R[-1]; h2 = [np.interp(L - .11, [q[0] for q in R], [q[i] for q in R]) for i in range(1, 4)]; b = a if m.lite else np.arange(48) / 48 * 2 * pi
    for d0, w, q in ((L - .10, h2, .10), (L - .012, h[1:], .055)):                # two gathered frills
        g = .004 if q < .06 else .014; P = [c.at(b, d0, *w, grow=g), c.at(b, d0 + q, *w, grow=g + .01)]; o = P[1] - P[1].mean(0); P[1] += np.stack([np.sign(o[:, 0]) * .006 * sn(b * 16), .006 * sn(b * 16 + 1), 0 * b], 1); m.grid('Linen' if q < .06 else mat, P[::-1], True, ang=80)
    f = c.at(a, *R[0]); g = c.at(a, *R[1], grow=.004); e = f + [0, .006, 0]; m.grid('Linen', [.72 * f + .28 * g + np.stack([np.sign(sn(a)) * .006, 0 * a, 0 * a], 1), e], True, ang=80)                                # neck edging
    n = 6 if m.lite else 12
    for s in (-1, 1):
        sleeve(m, mat, [(0, -.06, s * .145), (0, -.075, s * .18), (.004, -.12, s * .212), (.006, -.18, s * .222), (.006, -.215, s * .216)], [.022, .043, .054, .045, .026]); t = np.arange(n) / n * 2 * pi; m.grid('Linen', [[(.006 + q * sn(x) * (1 + .12 * sn(5 * x)), y, s * z + q * cs(x)) for x in t] for q, y, z in ((.047, -.272, .216), (.028, -.21, .216))], True, ang=80)
def coat(m, mat, trim, L, seed):
    r = np.random.default_rng(seed); c = Cloth(r, 2 + seed % 2, .15); gap = .16; a = lin(pi / 2 + gap, pi / 2 + 2 * pi - gap, 13 if m.lite else 27); hanger(m)
    R = [(0, .165, .012, 0), (.04, .182, .03, 0), (.1, .184, .044, 0), (.2, .175, .046, .001), (.32, .156, .04, .002), (.42, .15, .037, .002), (.55, .165, .038, .005), (.72, .178, .038, .008), (L, .19, .038, .011)]; ring(m, mat, c, a, [R[i] for i in (0, 1, 3, 5, 8)] if m.lite else R, close=False); n = 5 if m.lite else 10
    inn = lin(pi / 2 - .5, pi / 2 + .5, 6); ring(m, 'Linen', c, inn, [(q[0], q[1] * .97, q[2] * .8, q[3]) for q in R[1:6]], -.004, False)                    # shirt in the opening
    for s in (-1, 1):                                                             # collar and lapel laid back on the chest
        out = lambda d, w: c.at(np.array([pi / 2 + s * w]), *[np.interp(d, [q[0] for q in R], [q[i] for q in R]) for i in range(4)], grow=.008 + .006 * (.2 < w < .6))[0]; I = [out(d, .21) for d in (.0, .07, .16, .25, .36)]; O = [out(d, w) for d, w in ((.0, .42), (.05, .62), (.13, .58), (.2, .42), (.36, .17))]; m.grid(trim, [[p, q] if s > 0 else [q, p] for p, q in zip(I, O)][::-1], ang=60)
        for j in range(0 if m.lite else 4):
            p = out(.2 + .075 * j, .5 - .05 * j) + [.001, 0, 0]; t = np.arange(6) / 6 * 2 * pi; m.grid('Gold', [[p + [0, .0085 * cs(x), .0085 * sn(x) * -1] for x in t], [p + [.007, 0, 0]] * 6], True, ang=80)
        P = [(0, -.055, s * .14), (0, -.08, s * .182), (.004, -.17, s * .212), (.0, -.3, s * .222), (.004, -.33, s * .223), (.012, -.45, s * .222), (.022, -.62, s * .212)]; sleeve(m, mat, P, [.024, .042, .043, .036, .039, .035, .034])
        t = np.arange(n) / n * 2 * pi; m.grid(trim, [[(.021 + q * sn(x), y, s * .2125 + q * cs(x)) for x in t] for q, y in ((.034, -.628), (.040 + .008 * m.lite, -.62), (.041 + .01 * m.lite, -.545), (.034, -.54))], True, ang=50)
        m.grid('Gold', [[(x, y0 + .006, s * z0) for x, z0, y0 in ((-.034, .1, -.028), (-.034, .2, -.075))][::s], [(0, y0 + .02, s * z0) for z0, y0 in ((.1, -.022), (.2, -.07))][::s], [(x, y0 + .006, s * z0) for x, z0, y0 in ((.034, .1, -.028), (.034, .2, -.075))][::s]][::1], ang=60)                              # shoulder boards
        ring(m, trim, c, (pi / 2 + s * lin(.45, .95, 4))[::s], [(.47, .156, .037, .003), (.505, .16, .037, .003)], .007, False)                                       # pocket flaps
def costume_rack(m):
    W, H = 1.45, 1.85
    for s in (-1, 1):
        x = s * W / 2; m.cyl('Iron', x, H / 2 + .08, 0, .017, H - .16, 12); m.tube('Iron', [(x, .32, 0), (x, .13, .24)], .012); m.tube('Iron', [(x, .32, 0), (x, .13, -.24)], .012); m.cyl('Iron', x, .12, 0, .017, .56, 12, 'z'); m.cyl('Brass', x, 1.2, 0, .024, .05, 12); m.ball('Iron', x, H + .01, 0, .026, 12)
        for z in (-1, 1): m.cyl('Iron', x, .095, z * .26, .012, .05, 8); m.cyl('Black', x, .045, z * .26, .045, .026, 16, 'x', .008); [m.box('Iron', x + q * .018, .06, z * .26, .004, .06, .03, .001) for q in (-1, 1)]
    m.cyl('Iron', 0, H - .02, 0, .017, W, 12, 'x'); m.cyl('Iron', 0, .16, 0, .014, W, 12, 'x')
    long = 'G..G.G.GG.G.'
    with m.part('costumes', (0, H - .02, 0)):
        for i in range(12):
            n = (i * 3) % 7; g = long[i] == 'G'
            with m.at(-.6 + i * .11, H - .108, 0, rot('y', (180 if i < 6 else 0) + [-3, 4, 0, -5, 3][i % 5])): (gown if g else coat)(m, f'Costume{n}', 'Gold' if n != 3 else 'Costume4', (1.27, 1.33, 1.18)[i % 3] if g else (.86, .94, .8)[i % 3], i + 3)
    for s, mt, bd in ((-1, 'Costume5', 'Dark'), (1, 'Dark', 'Brass')):            # hats on the post tops: rolled brim, band, pinched crown
        with m.at(s * (W / 2 + .05), H - .06, .03, rot('z', -s * 58)):
            n = 11 if m.lite else 22; t = np.arange(n) / n * 2 * pi; P = [(.088, -.004, 0), (.15, .012, .012), (.156, .02, .012), (.15, .021, .012), (.09, .008, 0), (.086, .06, 0), (.08, .1, .0), (.062, .118, -.014), (0, .098, -.004)]; m.grid(mt, [[(q * sn(x) * .94, y + k * cs(2 * x), q * cs(x) * 1.03) for x in t] for q, y, k in P], True, ang=60); m.grid(bd, [[(q * sn(x) * .94, y, q * cs(x) * 1.03) for x in t] for q, y in ((.0925, .009), (.0905, .034))], True)

pic = ship.pic
if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); L = 'furniture/leisure'
    for n in sys.argv[1:] or ['display_case', 'beach_cabin', 'ad_board', 'costume_rack']:
        if n == 'costume_rack': m = Lite(n); costume_rack(m); f = os.path.join(ROOT, L, n + '_mid.glb'); print(n + '_mid', *m.save(f, '../../tex/'), os.path.getsize(f))
        m = Model(n); globals()[n](m); f = os.path.join(ROOT, L, n + '.glb'); tri, size = m.save(f, '../../tex/'); I['categories'][L]['items'][n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(f))
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
