"""Five pieces of the liner people hide in or under: grand piano, roulette table and its cloth, lounger towel, prop trunk.
python3 tools/cruise/hiding.py [name ...]   (needs numpy and bpy, see kit.py). The game bends the node `cloth` upwards from its top edge, so that node is always a flat run of cloth facing +z;
every cloth here is one surface cut into two nodes along shared points, so no corner can open."""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import ship
from shapes import ROOT
from leisure import Lite, bx, face, mitre
sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace; X = (1, 0, 0)

# ---------- helpers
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
def pianoline(k=1):
    """the case seen from above, counter-clockwise from the front left: straight bass side at -x, S-shaped bent side at +x"""
    A = bez((.74, .24), (.74, -.22), (.20, -.05), (.115, -.42), 11 if k else 8); B = bez((.115, -.42), (.06, -.66), (-.10, -.70), (-.32, -.70), 6); C = bez((-.32, -.70), (-.60, -.70), (-.74, -.62), (-.74, -.42), 6); return np.array([(-.74, .62), (.74, .62), *A, *B[1:], *C[1:]])
def inset(O, d): T = np.roll(O, -1, 0) - np.roll(O, 1, 0); T = T / np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); N[0], N[1] = (-1, 1), (1, 1); return O - N * d
def grand_piano(m):
    O = pianoline(); n = len(O); r = lambda d, y: (lambda I: np.stack([I[:, 0], np.full(n, y), I[:, 1]], 1))(inset(O, d))
    m.grid('Black', [r(.03, .63), r(.004, .636), r(.004, .655), r(.014, .662), r(.0, .672), r(.0, .945), r(.006, .953), r(.036, .953), r(.040, .947), r(.040, .862)], True, ang=38); cap(m, 'Black', inset(O, .03), .63, -1)
    cap(m, 'Gold', inset(O, .04), .864)                                                       # sound board
    # cast plate: a band that follows the rim, the pin block in front, five struts
    m.grid('Brass', [r(.041, .864), r(.043, .886), r(.10, .886), r(.108, .864)], True, ang=30); bx(m, 'Brass', -.66, .864, .355, .66, .889, .52, X, 'yzxX'); rim = inset(O, .10)
    def back(x):                                                                              # where a line running back at x meets the plate
        E = rim[1:]; k = [(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])) for p, q in zip(E, E[1:]) if (p[0] - x) * (q[0] - x) <= 0 and p[0] != q[0]]; return min(k)
    for x, w in ((-.47, -.03), (-.23, -.03), (.02, -.02), (.27, -.01), (.49, 0)): z = back(x + w); m.tube('Brass', [(x, .906, .37), (x + w, .906, z)], .009, 4)
    for i in range(34):                                                                       # treble and tenor strings, then the bass laid across them
        x = -.36 + i * .0295; strip(m, 'Brass', (x, .893, .43), (x - .02, .893, back(x - .02)), .0028)
    for i in range(12): x = -.64 + i * .021; x1 = -.60 + i * .040; strip(m, 'Brass', (x, .900, .43), (x1, .900, back(x1)), .0048)
    for i in range(46): x = -.64 + i * .0282; m.quads('Brass', [[(x - .003, .889, .46 + .02 * (i % 3)), (x + .003, .889, .46 + .02 * (i % 3)), (x + .003, .907, .457 + .02 * (i % 3)), (x - .003, .907, .457 + .02 * (i % 3))]], [[(0, 0), (.02, 0), (.02, .05), (0, .05)]])   # tuning pins
    m.box('Velvet', -.02, .909, .325, 1.22, .010, .035, .002); m.box('Black', -.02, .922, .325, 1.23, .018, .022, .004)                                                                 # dampers on their felt
    # keyboard: 52 white keys and the black ones in twos and threes
    bx(m, 'Black', -.74, .69, .60, .74, .735, .812, X); m.box('Black', 0, .728, .819, 1.48, .056, .022, .008); m.box('Black', 0, .862, .632, 1.40, .150, .018, .006); m.box('Brass', 0, .800, .6425, 1.22, .004, .003, .001); m.box('Velvet', 0, .779, .645, 1.222, .008, .010, .002)
    p = 1.222 / 52
    for i in range(52):
        a, b = -.611 + i * p + .0007, -.611 + (i + 1) * p - .0007; m.quads('Porcelain', [[(a, .7765, .801), (b, .7765, .801), (b, .7765, .645), (a, .7765, .645)], [(a, .745, .803), (b, .745, .803), (b, .7765, .801), (a, .7765, .801)]], [[(0, 0)] * 4] * 2, 30)
        if i < 51 and (i + 5) % 7 not in (2, 6): x = b + .0007; t = .7885; m.quads('Black', [[(x - .0050, t, .737), (x + .0050, t, .737), (x + .0050, t, .646), (x - .0050, t, .646)], [(x - .0062, .776, .744), (x + .0062, .776, .744), (x + .0050, t, .737), (x - .0050, t, .737)], [(x + .0062, .776, .744), (x + .0062, .776, .646), (x + .0050, t, .646), (x + .0050, t, .737)], [(x - .0062, .776, .646), (x - .0062, .776, .744), (x - .0050, t, .737), (x - .0050, t, .646)]], [[(0, 0)] * 4] * 4, 20)
    for s in (-1, 1): m.box('Black', s * .6775, .777, .722, .125, .062, .19, .012); m.grid('Black', [[(s * .74 + s * o, y, z) for y, z in ((.70, .62), (.70, .80), (.74, .826), (.80, .826), (.845, .77), (.875, .70), (.935, .62))] for o in ((0, -.03) if s > 0 else (-.03, 0))], ang=35); [m.tris('Black', [[(xx, .70, .62), (xx, y0, z0), (xx, y1, z1)][::(1 if (xx > 0) == (o == 0) else -1) * -1] for (y0, z0), (y1, z1) in zip(Y_, Y_[1:])], np.zeros((5, 3, 2)), 20) for Y_ in [((.70, .80), (.74, .826), (.80, .826), (.845, .77), (.875, .70), (.935, .62))] for o in (0, .03) for xx in (s * (.74 - o),)]
    # music desk with an open score
    with m.at(0, .952, .475, rot('x', -16)):
        m.box('Black', 0, .105, 0, .66, .21, .012, .005); m.box('Black', 0, .006, .022, .60, .012, .045, .004); m.panel('Black', 0, .108, .007, .60, .165, .006, .014)
        for s in (-1, 1):
            u = lin(0, 1, 5); X0 = s * .148 * u; Z0 = .016 + .010 * sn(pi * u ** .6); q = [[(x, y, z) for x, z in zip(X0, Z0)][::s] for y in (.014, .206)]; m.grid('Porcelain', q, ang=60)
            for j in range(5): y = .190 - j * .036; a = s * .022, s * .132; a = sorted(a); zz = lambda x: .0175 + .010 * sn(pi * (abs(x) / .148) ** .6); M_ = (a[0] + a[1]) / 2; m.quads('Black', [[(p_, y - .007, zz(p_)), (q_, y - .007, zz(q_)), (q_, y - (.003 if j % 2 else .001), zz(q_)), (p_, y - (.001 if j % 2 else .003), zz(p_))] for p_, q_ in ((a[0], M_ - .002), (M_ + .002, a[1]))], [[(0, 0)] * 4] * 2)
    # lid: a real board, the front flap folded back on top of it
    c, s_ = cs(np.radians(38)), sn(np.radians(38))
    with m.at(-.74, .957, 0, rot('z', 38)):
        L_ = O.copy(); L_[0, 1] = L_[1, 1] = .335; L_ = np.array([(x + .74 + .006, z) for x, z in L_ if z <= .336]); slabxz(m, 'Black', L_ * [.985, 1], .004, .024, .005); m.box('Black', .74, .035, .205, 1.45, .018, .25, .005); [m.cyl('Brass', x, .026, .339, .006, .06, 6, 'x', .001) for x in (.25, .74, 1.23)]
        bx(m, 'Black', .05, -.012, .245, 1.38, .004, .265, X, 'Y')
    for z in (.22, -.12, -.42): m.cyl('Brass', -.742, .957, z, .008, .07, 6, 'z', .001)
    m.tube('Black', [(.665, .885, .10), (-.74 + 1.13 * c, .957 + 1.13 * s_, .10)], [.013, .010], 6); m.box('Brass', .665, .892, .10, .035, .014, .035, .003)
    # three legs, mostly behind the cloth
    for x, z in ((-.55, .4), (.55, .4), (-.3, -.42)): m.lathe('Black', [(.022, .03), (.030, .08), (.026, .12), (.052, .50), (.058, .54), (.044, .55), (.060, .57), (.060, .63)], 8, x, 0, z); m.lathe('Brass', [(0, 0), (.026, .004), (.026, .03), (.018, .035)], 8, x, 0, z)
    K = inset(O, .035); K = np.array([(-.705, .55), (.705, .55)] + [(.72 - .012 * (1 - t), .55 - .03 * t) for t in (.5, 1)] + [(x, z) for x, z in K if z < .5] + [(-.72, .50), (-.705, .55)]); curtain(m, K, .012, .64, cut=1.41, per=6, rows=6, w=.12, seed=4, flare=.010, amp=.015)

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
def board(m, x0, x1, y0, y1, z, ry=0, th=.012, e=.005):
    """one plank of a wall facing +z before turning: face and four eased edges, grain along its length"""
    L = m.rng.random(2); f = lambda P: np.array([[(p[0] / .9 + L[0], p[1] / .55 + L[1]) for p in q] for q in P])
    with m.at(0, 0, 0, rot('y', ry)):
        a, b, c, d = (x0 + e, y0 + e, z), (x1 - e, y0 + e, z), (x1 - e, y1 - e, z), (x0 + e, y1 - e, z); A, B, C, D = (x0, y0, z - th), (x1, y0, z - th), (x1, y1, z - th), (x0, y1, z - th); P = [[a, b, c, d], [A, B, b, a], [B, C, c, b], [C, D, d, c], [D, A, a, d]]; m.quads('Trunk', P, f(P), 25)
def rivet(m, x, y, z, ry=0, r=.0075):
    with m.at(0, 0, 0, rot('y', ry)): a = lin(0, 2 * pi, 6)[:-1]; R = [(x + r * cs(t), y + r * sn(t), z) for t in a]; c = (x, y, z + r * .62); m.tris('Brass', [[c, R[i], R[(i + 1) % 5]] for i in range(5)], np.full((5, 3, 2), .4) + m.rng.random(2), 80)
def iron(m, x0, y0, x1, y1, z, ry=0, t=.006):
    with m.at(0, 0, 0, rot('y', ry)): bx(m, 'Iron', x0, y0, z, x1, y1, z + t, (0, 1, 0), 'z')
W, D, HY = 1.25, .74, .6
def dome(z, y0=.762, y1=.826): return y0 + (y1 - y0) * np.sqrt(np.clip(1 - (z / (D / 2)) ** 2 * .96, 0, 1))
def prop_trunk(m):
    q = m.lite; a, b = W / 2, D / 2; ST = (-a + .025, -.235, .235, a - .025); w = .014                       # w: how far the boards stay behind the iron
    def walls(y0, y1, n):
        h = (y1 - y0) / n
        for i in range(n):
            for ry, half, zz in ((0, a, b), (180, a, b), (90, b, a), (-90, b, a)): board(m, -half + .008, half - .008, y0 + i * h, y0 + (i + 1) * h, zz - w, ry, .010, .005)
        for ry, half, zz, X_ in ((0, a, b, ST), (180, a, b, ST), (90, b, a, (-b + .025, b - .025)), (-90, b, a, (-b + .025, b - .025))):
            for x in X_:
                iron(m, x - .025, y0, x + .025, y1, zz - w, ry, w - .001 if abs(x) > .3 else .007)
                if not q or ry == 0: [rivet(m, x + s, y, zz - (.001 if abs(x) > .3 else .007), ry) for s in (-.013, .013) for y in lin(y0 + .055, y1 - .055, 3 if y1 - y0 > .3 else 1 if y1 - y0 < .1 else 2)]
            for y in ((y0, y0 + .034), (y1 - .034, y1)): iron(m, -half, y[0], half, y[1], zz - w, ry, w)
    walls(.022, HY - .003, 4)
    for x in (-1, 1):
        for z in (-1, 1): m.box('Iron', x * (a - .05), .012, z * (b - .05), .1, .024, .1, .006)
    # brass corners, wrapped round
    def corner(y0, y1):
        for x in (-1, 1):
            for z in (-1, 1): bx(m, 'Brass', *sorted((x * (a - .085), x * (a + .003)))[:1], y0, *sorted((z * b, z * (b + .003)))[:1], sorted((x * (a - .085), x * (a + .003)))[1], y1, sorted((z * b, z * (b + .003)))[1], (0, 1, 0)); bx(m, 'Brass', *sorted((x * a, x * (a + .003)))[:1], y0, *sorted((z * (b - .085), z * (b + .003)))[:1], sorted((x * a, x * (a + .003)))[1], y1, sorted((z * (b - .085), z * (b + .003)))[1], (0, 1, 0))
    corner(.024, .105)
    # hardwood rails, let in between the straps
    for s, ry in ((1, 0), (-1, 180)):
        for x0, x1 in zip(ST, ST[1:]):
            with m.at(0, 0, 0, rot('y', ry)): m.box('Trunk', (x0 + x1) / 2, .30, b - .008, x1 - x0 - .052, .048, .022, .007); uvx(m)
    # lining: canvas over the boards, iron floor strips; somebody hides in here
    i, j = a - .034, b - .034; F = [[(-i, .045, j), (i, .045, j), (i, .045, -j), (-i, .045, -j)], [(i, .045, j), (-i, .045, j), (-i, HY - .006, j), (i, HY - .006, j)], [(-i, .045, -j), (i, .045, -j), (i, HY - .006, -j), (-i, HY - .006, -j)], [(-i, .045, j), (-i, .045, -j), (-i, HY - .006, -j), (-i, HY - .006, j)], [(i, .045, -j), (i, .045, j), (i, HY - .006, j), (i, HY - .006, -j)]]
    for n_, f in enumerate(F): f = np.array(f); g = [np.array([f[0] + (f[1] - f[0]) * u + (f[3] - f[0]) * v for u in lin(0, 1, 5)]) for v in lin(0, 1, 4)]; e = [np.linalg.norm(f[1] - f[0]) / .5, np.linalg.norm(f[3] - f[0]) / .5]; m.grid('Dark' if n_ == 0 else 'Rope' , g, uv=np.dstack(np.meshgrid(lin(0, e[0], 5), lin(0, e[1], 4))), ang=20)
    y = HY - .006; [bx(m, 'Trunk', *c, (1, 0, 0), 'y') for c in ((-a + .01, y - .012, j, a - .01, y + .002, b - .012), (-a + .01, y - .012, -b + .012, a - .01, y + .002, -j), (-a + .012, y - .012, -j, -i, y + .002, j), (i, y - .012, -j, a - .012, y + .002, j))]
    # rope handles through brass eyes, lock plate, side catches
    for s in (-1, 1):
        with m.at(s * (a + .001), 0, 0, rot('y', 90 * s)):
            bx(m, 'Brass', -.185, .385, -.004, .185, .455, .004, (1, 0, 0), 'z'); [m.lathe('Brass', [(.028, 0), (.026, .012), (.017, .014)], 6 if q else 10, x, .42, .003, rot('x', 90)) for x in (-.135, .135)]; m.tube('Rope', [(-.135, .42, .0), (-.135, .418, .022), (-.122, .39, .036), (-.085, .350, .043), (0, .333, .046), (.085, .350, .043), (.122, .39, .036), (.135, .418, .022), (.135, .42, 0)], .0145, 8); [m.ball('Rope', x, .419, .018, .021, 8, .9) for x in (-.135, .135)]
    m.box('Brass', 0, .505, b + .003, .135, .135, .010, .004); [rivet(m, x, y, b + .008, 0, .006) for x in (-.054, .054) for y in (.452, .558)]; m.box('Brass', 0, .485, b + .010, .044, .062, .006, .002); m.box('Black', 0, .488, b + .0135, .008, .024, .001, .0003); m.box('Black', 0, .478, b + .0135, .014, .010, .001, .0003)
    for x in (-.43, .43): m.box('Brass', x, .535, b + .003, .062, .085, .008, .003)
    with m.part('lid', (0, HY, -b)):
        y0 = HY + .003; ye = .752; walls(y0, ye, 1); n = 6 if q else 10; Z = lin(-b, b, n + 1); Y_ = dome(Z, ye - .004, .826); Y_[0] = Y_[-1] = ye - .002
        for i_ in range(0, n, 2):                                                            # two facets to a board
            o = m.rng.random(2); e = .004
            for u in (0, 1): z0, z1, ya, yb = Z[i_ + u], Z[i_ + u + 1], Y_[i_ + u], Y_[i_ + u + 1]; m.quads('Trunk', [[(-a + .006, yb - w * .4, z1), (a - .006, yb - w * .4, z1), (a - .006, ya - w * .4, z0), (-a + .006, ya - w * .4, z0)]], [[(o[0], o[1] + z1 / .55), (o[0] + W / .9, o[1] + z1 / .55), (o[0] + W / .9, o[1] + z0 / .55), (o[0], o[1] + z0 / .55)]], 40)
            if 0 < i_: z0, ya = Z[i_], Y_[i_] - w * .4; bx(m, 'Black', -a + .02, ya - .002, z0 - .0022, a - .02, ya + .0012, z0 + .0022, (1, 0, 0), 'yxX')
        def arch(x0, x1, up, mat):                                                           # strap over the dome
            T = [(Z[t], Y_[t] + up) for t in range(n + 1)]; m.grid(mat, [[(x0, y, z), (x1, y, z)] for z, y in T][::-1], ang=60); [m.quads(mat, [[(x, y1_, z1), (x, y1_ - up - .010, z1), (x, y0_ - up - .010, z0), (x, y0_, z0)][::s]], [[(0, 0), (.02, 0), (.02, .1), (0, .1)]]) for (z0, y0_), (z1, y1_) in zip(T, T[1:]) for x, s in ((x1, 1), (x0, -1))]
        for x in ST: arch(x - .025, x + .025, .004, 'Iron')
        for x in ST:
            for t in range(1, n, 2 if not q else 3):
                for s in (-.013, .013):
                    with m.at(x + s, Y_[t] + .0035, Z[t], rot('x', -90 + np.degrees(np.arctan2(-(Y_[min(t + 1, n)] - Y_[t - 1]), Z[min(t + 1, n)] - Z[t - 1])))): rivet(m, 0, 0, 0)
        for s in (-1, 1): E = [(s * (a - .004), Y_[t] - w * .4, Z[t]) for t in range(n + 1)]; c = (s * (a - .004), ye - .01, 0); m.tris('Trunk', [[c, E[t], E[t + 1]][::s] for t in range(n)], np.array([[(c[2] / .9, c[1] / .55), (E[t][2] / .9, E[t][1] / .55), (E[t + 1][2] / .9, E[t + 1][1] / .55)][::s] for t in range(n)]), 20)
        for x0, x1 in zip(ST, ST[1:]):
            for z in (-.19, .19):
                yy = np.interp(z, Z, Y_); an = np.degrees(np.arctan2(-(np.interp(z + .03, Z, Y_) - np.interp(z - .03, Z, Y_)), .06))
                with m.at((x0 + x1) / 2, yy, z, rot('x', an)): m.box('Trunk', 0, .002, 0, x1 - x0 - .052, .018, .05, .006); uvx(m)
        corner(ye - .062, ye + .004)
        # underside: rim, canvas and two straps
        for c_ in ((-a + .01, y0, j, a - .01, y0 + .03, b - .012), (-a + .01, y0, -b + .012, a - .01, y0 + .03, -j), (-a + .012, y0, -j, -i, y0 + .03, j), (i, y0, -j, a - .012, y0 + .03, j)): bx(m, 'Trunk', *c_, (1, 0, 0), 'Y')
        nx, nz = (5, 4) if q else (9, 6); m.grid('Rope', [[(x, y0 + .028 + .055 * (1 - (x / i) ** 4) * (1 - (z / j) ** 4), z) for x in lin(-i, i, nx)] for z in lin(-j, j, nz)], uv=np.dstack(np.meshgrid(lin(0, 2.2, nx), lin(0, 1.3, nz))), ang=70)
        for x in (-.3, .3): bx(m, 'Dark', x - .02, y0 + .012, -j, x + .02, y0 + .02, j, (0, 0, 1))
        m.box('Brass', 0, HY + .045, b + .004, .062, .118, .010, .003); m.box('Brass', 0, HY - .012, b + .012, .044, .030, .008, .002); m.ball('Brass', 0, HY + .055, b + .010, .015, 8)
        for x in (-.43, .43): m.box('Brass', x, HY + .038, b + .003, .062, .070, .008, .003); m.box('Brass', x, HY - .004, b + .010, .030, .105, .007, .002); m.box('Brass', x, HY - .050, b + .012, .044, .016, .010, .003)
        for x in (-.42, 0, .42): m.cyl('Iron', x, HY, -b - .004, .008, .10, 6, 'x', .001)
def uvx(m):
    """the last box: grain (u of the picture) along x"""
    L = m.parts[m.node]['Trunk']; R, t = m.M[-1]; o = m.rng.random(2)
    for i in range(-2, 0): P, _, a = L[i]; p = (P - t) @ R; L[i] = (P, np.stack([p[..., 0] / .9 + o[0], (p[..., 1] + p[..., 2]) / .55 + o[1]], 2), a)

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
    for n in sys.argv[1:] or ['grand_piano', 'roulette_table', 'roulette_skirt', 'lounger_towel', 'prop_trunk']:
        if n in ('roulette_skirt', 'lounger_towel', 'prop_trunk'): m = Lite(n); globals()[n](m); f = os.path.join(ROOT, F, n + '_mid.glb'); print(n + '_mid', *m.save(f, '../../tex/'), os.path.getsize(f))
        m = Model(n); globals()[n](m); f = os.path.join(ROOT, F, n + '.glb'); tri, size = m.save(f, '../../tex/'); I['categories'][F]['items'][n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(f), {k: {a: sum(len(p) for p, _, _ in L) for a, L in v.items()} for k, v in m.parts.items()})
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
