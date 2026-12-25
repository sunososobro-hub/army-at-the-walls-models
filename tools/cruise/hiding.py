"""Roulette table and its cloth, lounger towel: pieces of the liner people hide under.
python3 tools/cruise/hiding.py [name ...]   (needs numpy and bpy, see kit.py). The game bends the node `cloth` upwards from its top edge, so that node is always a flat run of cloth facing +z;
every cloth here is one surface cut into two nodes along shared points, so no corner can open."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import ship
from shapes import ROOT
from leisure import bx, face, mitre
sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace; X = (1, 0, 0)

# ---------- helpers
class Lite(Model):
    """the light copy (_mid): same parts and materials, about half the sides on every round thing and fewer rows of cloth"""
    lite = True; few = staticmethod(lambda n: max(4, n // 2))
    def lathe(s, mat, prof, seg=24, *a, **k): super().lathe(mat, prof, s.few(seg), *a, **k)
    def tube(s, mat, pts, r, seg=8, closed=False): super().tube(mat, pts, r, s.few(seg), closed)
    def box(s, mat, x, y, z, w, h, d, ch=0, grain=None): bx(s, mat, x - w / 2, y - h / 2, z - d / 2, x + w / 2, y + h / 2, z + d / 2)
    def cyl(s, mat, x, y, z, r, h, seg=16, axis='y', ch=0): s.lathe(mat, [(0, -h / 2), (r, -h / 2), (r, h / 2), (0, h / 2)], seg, x, y, z, {'y': None, 'x': rot('z', -90), 'z': rot('x', 90)}[axis])
    def ball(s, mat, x, y, z, r, seg=14, sy=1): s.lathe(mat, [(0, -r), (r * .8, -r * .6), (r * .8, r * .6), (0, r)], seg, x, y, z, ang=80)
Model.lite = False
def path(P, n):
    """n + 1 points at equal steps along a polyline, with the outward normal (the line runs counter-clockwise seen from above) and the arc length"""
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = lin(0, d[-1], n + 1) if np.isscalar(n) else np.asarray(n, float); Q = np.stack([np.interp(s, d, P[:, i]) for i in (0, 1)], 1)
    f = lambda u: np.stack([np.interp(u, d, P[:, i]) for i in (0, 1)], 1); T = f(np.minimum(s + .012, d[-1])) - f(np.maximum(s - .012, 0)); T /= np.linalg.norm(T, axis=1, keepdims=True); return Q, np.stack([-T[:, 1], T[:, 0]], 1), s
def rrect(a, b, r, k=4):
    """rounded rectangle from the front left corner (-a+r, b) to the right, round the back and home again; returns the points"""
    P = [(-a + r, b), (a - r, b)]
    for cx, cz, t0 in ((a - r, b - r, 0), (a - r, -b + r, pi / 2), (-a + r, -b + r, pi), (-a + r, b - r, 3 * pi / 2)): P += [(cx + r * sn(t0 + t), cz + r * cs(t0 + t)) for t in lin(0, pi / 2, k)]
    return P
def pleats(s, w, seed):
    """fold height -1..1 along the cloth: uneven widths, round outside and tight inside"""
    r = np.random.default_rng(seed); n = int(s[-1] / w) + 2; ph = np.interp(s, np.arange(n) * w, np.arange(n) + .28 * (r.random(n) - .5)); a = np.interp(s, np.arange(n) * w, .7 + .5 * r.random(n)); c = cs(2 * pi * ph); return a * (1.15 * np.abs((1 + c) / 2) ** .75 * 2 - 1.15)
def curtain(m, P, y0, y1, w=.115, amp=.017, flare=.018, per=6, rows=7, hem=.045, mat='Velvet', trim='Gold', cut=None, seed=3, top=.35):
    """pleated cloth hanging from the line P; the first `cut` metres of it are the node `cloth`, the rest is `body`"""
    L = np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum(); n1 = max(4, round(cut / w * per)); n2 = max(4, round((L - cut) / w * per)); s = np.r_[lin(0, cut, n1 + 1), lin(cut, L, n2 + 1)[1:]]; Q, N, s = path(P, s); closed = np.allclose(P[0], P[-1], atol=1e-3); f = pleats(s, w, seed)
    if closed: e = np.clip((s - (L - w)) / w, 0, 1); f = f * (1 - e) + f[0] * e; N[-1] = N[0]
    V_ = np.r_[lin(y1, y0 + hem, rows), y0]; G = []
    for y in V_: v = (y1 - y) / (y1 - y0); q = Q + N * (amp * f * (top + (1 - top) * v ** .8) + flare * v ** .8)[:, None]; G.append(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    G = np.array(G); u = s / .30; uv = np.array([np.stack([u, np.full(len(u), y / 2.6)], 1) for y in V_]); ut = np.array([np.stack([s / .3, np.full(len(u), y / .3)], 1) for y in V_[-2:]])
    for nn, i in (('cloth', slice(0, n1 + 1)), ('body', slice(n1, None))):
        with m.part(nn, (0, 0, 0)): m.grid(mat, G[:-1, i][::-1], uv=uv[:-1, i][::-1], ang=80); m.grid(trim, G[-2:, i][::-1], uv=ut[:, i][::-1], ang=80)
    return Q, N, s, n1
def swags(m, P, cut, y, w=.29, drop=(.075, .15), out=.034, per=8, rows=4, fringe=.022, tassel=True, mat='Velvet', trim='Gold'):
    """a valance of hanging scallops over the curtain, cut at the same place"""
    L = np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum()
    for nn, a, b in (('cloth', 0, cut), ('body', cut, L)):
        k = max(1, round((b - a) / w)); s = lin(a, b, k * per + 1); Q, N, s = path(P, s); t = (s - a) / (b - a) * k % 1; t[-1] = 0; h = drop[0] + (drop[1] - drop[0]) * sn(pi * t) ** .8; G = []
        for v in lin(0, 1, rows): o = out * (.55 + .45 * sn(pi * min(v * .75 + .1, 1))) + .010 * sn(v * 3.2 * pi) * sn(pi * t) - .010 * (1 - sn(pi * t)) * v; q = Q + N * o[:, None]; G.append(np.stack([q[:, 0], y - h * v, q[:, 1]], 1))
        G = np.array(G); f = G[-1] - [0, fringe, 0]; U = np.stack([np.repeat(s[None], rows, 0) / .5, (y - G[..., 1]) / .5], 2)
        with m.part(nn, (0, 0, 0)):
            m.grid(mat, G[::-1], uv=U[::-1], ang=80); m.grid(trim, np.array([f, G[-1]]), ang=80)
            if tassel:
                for i in range(per, k * per if nn == 'cloth' else k * per + 1, per): p = G[-1][i] + np.r_[N[i][0], 0, N[i][1]] * .004; m.lathe(trim, [(0, -.062), (.011, -.058), (.007, -.022), (.010, -.012), (0, .0)], 5, *p, ang=80)
def strip(m, mat, a, b, w, up=(0, 1, 0)):
    """flat ribbon, two triangles: a string"""
    a, b = V(*a), V(*b); d = np.cross(b - a, up); d = d / np.linalg.norm(d) * w / 2; m.quads(mat, [[a - d, a + d, b + d, b - d]], [[(0, 0), (.01, 0), (.01, 1), (0, 1)]])
def slabxz(m, mat, O, y0, y1, ch=.004, bottom=True, uvk=None):
    """flat board with outline O (x, z counter-clockwise seen from above) and eased edges"""
    O = np.asarray(O, float); n = len(O); T = np.roll(O, -1, 0) - np.roll(O, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True); I = O - np.stack([-T[:, 1], T[:, 0]], 1) * ch; r = lambda A, y: np.stack([A[:, 0], np.full(n, y), A[:, 1]], 1)
    m.grid(mat, [r(I, y0), r(O, y0 + ch), r(O, y1 - ch), r(I, y1)], True, ang=50); cap(m, mat, I, y1); bottom and cap(m, mat, I, y0, -1)
def cap(m, mat, O, y, sg=1):
    """fill an outline that is star-shaped seen from its middle"""
    O = np.asarray(O, float); n = len(O); c = O.mean(0); k = MATS[mat].get('m', 1); T = [[c, O[i], O[(i + 1) % n]][::sg] if sg > 0 else [c, O[(i + 1) % n], O[i]] for i in range(n)]; T = np.array(T); m.tris(mat, np.stack([T[..., 0], np.full(T.shape[:2], y), T[..., 1]], 2), T / k, 30)

# ---------- grand piano
def bez(a, b, c, d, n): t = lin(0, 1, n)[:, None]; return (1 - t) ** 3 * V(*a) + 3 * t * (1 - t) ** 2 * V(*b) + 3 * t * t * (1 - t) * V(*c) + t ** 3 * V(*d)
def inset(O, d): T = np.roll(O, -1, 0) - np.roll(O, 1, 0); T = T / np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); N[0], N[1] = (-1, 1), (1, 1); return O - N * d
# grand_piano is made by salon.py

# ---------- cloth round the roulette table
def roulette_skirt(m):
    P = rrect(.735, .462, .035); P[-1] = P[0]; c = 1.40; P = np.array(P); q = m.lite
    curtain(m, P, .012, .74, w=.17 if q else .125, per=4 if q else 6, rows=3 if q else 5, cut=c, seed=6); swags(m, P, c, .74, w=.35 if q else .28, per=4 if q else 8, rows=2 if q else 4, tassel=not q)

# ---------- bath towel over the foot of the sun lounger
def lounger_towel(m):
    q = m.lite; a, zb, zf, r = .425, -.42, .921, .06; P = np.array([(-a + r, zf), (a - r, zf)] + [(a - r + r * sn(t), zf - r + r * cs(t)) for t in lin(0, pi / 2, 4)] + [(a, zb)]); half = P[2:]
    front = path([(-a + r, zf), (a - r, zf)], 8 if q else 22); zs = lambda k: lin(zf - r, zb, k)
    # stripes across: columns are placed so that a stripe starts and ends on one
    band = [(.70, .64), (.60, .57), (.02, -.04), (-.08, -.11)]; cuts = [zf - r]
    for u, v in band: cuts += [u, v]
    cuts += [zb]; step = .11 if q else .036; Z_ = [cuts[0]]
    for u, v in zip(cuts, cuts[1:]): k = max(1, round((u - v) / step)); Z_ += list(lin(u, v, k + 1)[1:])
    Z_ = np.array(Z_); corner = [(a - r + r * sn(t), zf - r + r * cs(t)) for t in lin(0, pi / 2, 3 if q else 6)]; side = corner + [(a, z) for z in Z_[1:]]; nc = len(corner) - 1; S_ = np.array(side)
    def pile(x, z): f = lambda d: np.clip(d, 0, 1) ** 2 * (3 - 2 * np.clip(d, 0, 1)); return .049 * f((.33 - np.abs(x - .05)) / .07) * f((.27 - np.abs(z - .5)) / .06)
    top = lambda x, z: .4585 + pile(x, z) + .0022 * sn(x * 11 + z * 7) * (pile(x, z) < .01)
    ss = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S_, axis=0), axis=1))]; N = np.array([(sn(t), cs(t)) for t in lin(0, pi / 2, nc + 1)] + [(1, 0)] * (len(S_) - nc - 1)); y0, H = .0265, .455
    def fall(Q, N, f, cf, rows):
        G = []
        for y in rows: v = (H - y) / (H - y0); G.append(np.stack([(Q[:, 0] + N[:, 0] * (f * v ** .8 + cf * v)), np.full(len(Q), y), Q[:, 1] + N[:, 1] * (f * v ** .8 + cf * v)], 1))
        return np.array(G)
    R_ = np.r_[lin(H, .115, 3 if q else 6), .085, .055, y0] if not q else np.r_[H, .25, .085, y0]; fr = np.array([.0, .40, .62, .78, .92, .985]) if not q else np.array([0, .42, .72, .95])
    def put(G, kind, nn, U, cols):
        """rows of G from the bottom up; stripe columns and the hem stripe take the second colour"""
        with m.part(nn, (0, 0, 0)):
            for j in range(G.shape[1] - 1):
                stripe = cols is not None and cols[j]
                for lo, hi in kind: m.grid('Costume6' if stripe or lo == 'h' else 'Linen', G[hi[0]:hi[1] + 1, j:j + 2], uv=U[hi[0]:hi[1] + 1, j:j + 2], ang=80)
    stripes = [any(v - 1e-6 <= (S_[j, 1] + S_[j + 1, 1]) / 2 <= u + 1e-6 for u, v in band) and j >= nc for j in range(len(S_) - 1)]; k = len(R_)
    for sg in (1, -1):
        Q = S_ * [sg, 1]; Nn = N * [sg, 1]; f = .013 * pleats(ss, .16, 5 + sg); f[-1] *= .5; f = f + .012; f[0] = .012; cf = np.r_[.035 * sn(lin(0, pi, nc + 1)), np.zeros(len(S_) - nc - 1)]; F = fall(Q, Nn, f, cf, R_)
        C = np.stack([0 * S_[:, 0], np.minimum(S_[:, 1], zf - .10)], 1); I = []
        for t in fr: xz = C * (1 - t) + Q * t; I.append(np.stack([xz[:, 0], top(xz[:, 0], xz[:, 1]) - .001 * (t > .95), xz[:, 1]], 1))
        G = np.concatenate([np.array(I), F])[::-1]; U = np.dstack([np.repeat(ss[None], len(G), 0) / .5, np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[:, -1], axis=0), axis=1))][:, None], G.shape[1], 1) / .5])
        if sg < 0: G, U = G[:, ::-1], U[:, ::-1]
        put(G, [('h', (1, 2) if not q else (0, 1)), *([('l', (0, 1))] if not q else []), ('l', (2 if not q else 1, len(G) - 1))], 'body', U, stripes[::sg])
    Q, Nn, s = front; Nn[:] = (0, 1); f = .013 * pleats(s, .15, 9); f = f * np.minimum(1, np.minimum(s, s[-1] - s) / .04) + .012; F = fall(Q, Nn, f, 0 * s, R_)[::-1]; U = np.dstack([np.repeat(s[None], k, 0) / .5, np.repeat(F[:, :1, 1], len(s), 1) / .5]); put(F, [('h', (1, 2) if not q else (0, 1)), *([('l', (0, 1))] if not q else []), ('l', (2 if not q else 1, k - 1))], 'cloth', U, None)
    I = []
    for t in fr: z = (zf - .10) * (1 - t) + zf * t; x = Q[:, 0] * t; I.append(np.stack([x, top(x, 0 * x + z) - .001 * (t > .95), 0 * x + z], 1))
    G = np.concatenate([np.array(I), F[-1:]])[::-1]; m.grid('Linen', G, uv=G[..., [0, 2]] / .5 * [1, -1], ang=80)

# ---------- prop trunk (trunk_c.jpg has its grain along u)
W, D, HY = 1.25, .74, .6
def dome(z, y0=.762, y1=.826): return y0 + (y1 - y0) * np.sqrt(np.clip(1 - (z / (D / 2)) ** 2 * .96, 0, 1))
# prop_trunk is made by salon.py

# ---------- roulette table
def roulette_table(m):
    L, D, H = 1.6, 1.04, .86; hx, hz = L / 2, D / 2; out = [(x * (hx - .1) + .1 * sn(a + b), z * (hz - .1) + .1 * cs(a + b)) for x, z, b in ((1, 1, 0), (1, -1, pi / 2), (-1, -1, pi), (-1, 1, 3 * pi / 2)) for a in lin(0, pi / 2, 6)]; ring = lambda k, y: [(x * (1 - k / hx), y, z * (1 - k / hz)) for x, z in out]
    R_ = [(.05, H - .13), (.028, H - .128), (.022, H - .115), (.03, H - .105), (.004, H - .098), (-.012, H - .070), (-.012, H - .040), (.0, H - .012), (.016, H + .008), (.034, H + .013), (.052, H + .008), (.062, H - .004), (.066, H - .02)]; P = np.array([ring(*r) for r in R_]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(out + out[:1]), axis=0), axis=1))]; h = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(R_), axis=0), axis=1))]
    m.grid('Mahogany', P, True, ang=42, uv=np.dstack(np.meshgrid(h / .7, s / s[-1] * round(s[-1] / .7), indexing='ij'))); m.grid('Mahogany', [[(0, H - .13, 0)] * 24, ring(.05, H - .13)], True); m.grid('Brass', [ring(.066, H - .021), ring(.066, H - .012), ring(.076, H - .012), ring(.076, H - .021)], True)
    f = np.array(ring(.066, H - .02)); c = np.repeat([[0, H - .02, 0]], len(f), 0); uv = lambda q: np.stack([q[:, 0] / (L - .13) + .5, .5 - q[:, 2] / (D - .13)], 1); T = [[c[i], f[i], f[(i + 1) % len(f)]] for i in range(len(f))]; m.tris('Felt', T, [uv(np.array(t)) for t in T], 30)
    # legs: four turned columns on two sledge feet, and an apron rail each side; the middle stays free for whoever hides there
    col = [(.036, .125), (.044, .135), (.044, .150), (.030, .160), (.026, .180), (.040, .235), (.047, .290), (.042, .345), (.027, .430), (.024, .520), (.032, .535), (.024, .550), (.034, .575), (.044, .590), (.044, .612)]
    for x in (-.54, .54):
        F = [(-.425, 0), (-.33, 0), (-.15, .022), (.15, .022), (.33, 0), (.425, 0), (.44, .016), (.436, .046), (.40, .068), (.35, .084), (.29, .128), (-.29, .128), (-.35, .084), (-.40, .068), (-.436, .046), (-.44, .016)]
        for q in (-1, 1): xx = x + q * .042; C = (xx, .06, 0); m.tris('Mahogany', [[C, (xx, F[i][1], F[i][0]), (xx, F[(i + 1) % 16][1], F[(i + 1) % 16][0])][::-q] for i in range(16)], np.array([[(C[1] / .7, 0), (F[i][1] / .7, F[i][0] / .7), (F[(i + 1) % 16][1] / .7, F[(i + 1) % 16][0] / .7)][::-q] for i in range(16)]), 20)
        Fz = np.array(F + F[:1]); m.grid('Mahogany', [[(x + q * .042, y, z) for q in (-1, 1)] for z, y in Fz], ang=30, uv=np.array([[(q * .1, z / .7) for q in (0, 1)] for z, y in Fz]))
        for z in (-.24, .24): m.lathe('Mahogany', col, 12, x, 0, z, ang=32); m.box('Mahogany', x, .636, z, .092, .05, .092, .006); m.torus('Brass', x, .143, z, .045, .004, 12, 4, 'y')
        m.box('Mahogany', x, .695, 0, .10, .07, .84, .012)
    for z in (-.24, .24): m.box('Mahogany', 0, .700, z, 1.0, .055, .035, .008)
    # bowl: turned rim, ball track, eight brass canoes
    wx = -.47; b = H - .02; m.lathe('Mahogany', [(.306, 0), (.316, .006), (.316, .014), (.322, .022), (.326, .036), (.322, .052), (.310, .062), (.300, .063), (.294, .057), (.290, .048), (.277, .043), (.250, .023)], 40, wx, b, 0, ang=38); m.lathe('Brass', [(.252, .024), (.250, .029), (.244, .030), (.242, .018)], 40, wx, b, 0)
    for k in range(8):
        t = pi / 8 + k * pi / 4; A = lambda r, w, y: (wx + r * sn(t) + w * cs(t), b + y, r * cs(t) - w * sn(t)); q = (.017, .005) if k % 2 else (.005, .017); a0, a1, w0, w1, tp = A(.264 - q[1] * .7, 0, .032), A(.264 + q[1] * .7, 0, .040), A(.264, -q[0], .035), A(.264, q[0], .035), A(.264, 0, .043); m.tris('Brass', [[tp, w1, a0], [tp, a1, w1], [tp, w0, a1], [tp, a0, w0]], np.full((4, 3, 2), .3), 20)
    with m.part('wheel', (wx, b, 0)):
        n = 37; t = pi / 2 - np.arange(n + 1) * 2 * pi / n; t = t[::-1]; pr = [(.242, .020), (.222, .0195), (.181, .0165), (.179, .0065), (.146, .0065), (.1435, .0185)]; uv = lambda r, t: (.5 + r / .242 * .47 * sn(t), .5 - r / .242 * .47 * cs(t))
        m.grid('Wheel', [[(wx + r * sn(q), b + y, r * cs(q)) for q in t] for r, y in pr], uv=np.array([[uv(np.clip(r, .147, .218) if r < .23 else r, q) for q in t] for r, y in pr]), ang=35)
        cone = [(.1435, .0185), (.137, .0205), (.080, .030), (.050, .036)]; m.grid('Wheel', [[(wx + r * sn(q), b + y, r * cs(q)) for q in lin(0, 2 * pi, 25)] for r, y in cone], uv=np.array([[uv(min(r, .135), q) for q in lin(0, 2 * pi, 25)] for r, y in cone]), ang=35)
        for q in t[:-1]: e = np.array([cs(q), 0, -sn(q)]) * .0011; o = lambda r, y: np.array([wx + r * sn(q), b + y, r * cs(q)]); m.quads('Brass', [[o(.180, .0065) + e, o(.144, .0065) + e, o(.144, .0172) + e, o(.180, .0172) + e], [o(.144, .0065) - e, o(.180, .0065) - e, o(.180, .0172) - e, o(.144, .0172) - e], [o(.180, .0172) + e, o(.144, .0172) + e, o(.144, .0172) - e, o(.180, .0172) - e]], np.full((3, 4, 2), .55), 20)      # frets between the pockets
        m.lathe('Brass', [(.052, .034), (.050, .042), (.034, .047), (.020, .054), (.014, .078), (.018, .084), (.027, .097), (.018, .110), (.013, .118), (.020, .130), (.012, .141), (0, .145)], 16, wx, b, 0, ang=50)
        for q in (0, pi / 2, pi, 3 * pi / 2): m.tube('Brass', [(wx, b + .080, 0), (wx + .085 * sn(q), b + .073, .085 * cs(q))], [.0065, .0045], 6); m.ball('Brass', wx + .09 * sn(q), b + .073, .09 * cs(q), .0115, 8)
        q = t[9] / 2 + t[10] / 2; m.ball('Porcelain', wx + .163 * sn(q), b + .0155, .163 * cs(q), .0095, 10)
    # chips: a bank in front of the dealer, some bets on the layout; rolls have milled edges in two colours
    r = np.random.default_rng(2); CH = ['Velvet', 'Porcelain', 'Dark', 'Greens']; k_ = 12; a = lin(0, 2 * pi, k_ + 1); hc = .0055
    def stack(x, z, n, c, two=False):
        y = b + .0008; d = r.random(2) * .003 * (n < 9)
        for g in range(0, n, 1 if n < 9 else 2):
            hh = hc * (1 if n < 9 else min(2, n - g)); d = r.random(2) * .0035; mt = c if not two or g // 2 % 2 == 0 else 'Porcelain'; P = [[(x + d[0] + .021 * sn(q), y + v, z + d[1] + .021 * cs(q)) for q in a] for v in (.0004, hh - .0004)]; m.grid(mt, P, ang=50); y += hh
        for rr, yy, mt in ((.021, 0, c), (.0135, .0006, 'Porcelain' if c != 'Porcelain' else 'Velvet')): m.tris(mt, [[(x + d[0], y + yy, z + d[1]), (x + d[0] + rr * sn(p), y + yy, z + d[1] + rr * cs(p)), (x + d[0] + rr * sn(q), y + yy, z + d[1] + rr * cs(q))] for p, q in zip(a, a[1:])], np.full((k_, 3, 2), .2), 20)
    for i in range(6): stack(-.10 + i * .048, -.400, 12 - 2 * ((i * 5) % 3), CH[i % 4], True)
    for x, z, n, c in ((.32, -.08, 3, 0), (.45, .05, 5, 2), (.05, .1, 2, 2), (.18, -.02, 4, 3), (.60, -.09, 2, 1)): stack(x, z, n, CH[c])

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); F = 'furniture/leisure'
    for n in sys.argv[1:] or ['roulette_table', 'roulette_skirt', 'lounger_towel']:
        if n in ('roulette_skirt', 'lounger_towel'): m = Lite(n); globals()[n](m); f = os.path.join(ROOT, F, n + '_mid.glb'); print(n + '_mid', *m.save(f, '../../tex/'), os.path.getsize(f))
        m = Model(n); globals()[n](m); f = os.path.join(ROOT, F, n + '.glb'); tri, size = m.save(f, '../../tex/'); I['categories'][F]['items'][n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(f), {k: {a: sum(len(p) for p, _, _ in L) for a, L in v.items()} for k, v in m.parts.items()})
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
