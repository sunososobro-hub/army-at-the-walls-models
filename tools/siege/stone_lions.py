"""The two temple stone lions (#312), low-poly, each near, _mid and _far (level q = 0, 1, 2). python3 tools/siege/stone_lions.py
The lion is carved as a distance field (round shapes melted together), turned into a mesh and thinned out; curls, teeth, bell and plinth are built by hand.
Vertex colours are the old greys, darker where the field says a spot is hollow. Units are those of the large lion, y = 0 is the top of the plinth.
Needs numpy, scikit-image, fast-simplification."""
import json, math, os, struct, sys
import numpy as np
from skimage.measure import marching_cubes
from fast_simplification import simplify
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/temple')
A = lambda *v: np.array(v, float)
LIGHT, MID, DARK, INK, RED = A(30301, 27527, 23245), A(20876, 19378, 16577), A(13428, 12275, 10150), A(2833, 2833, 2379), A(8600, 3700, 2700)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ---- distance field
def ell(p, c, r, yaw=0, pitch=0):
    q = p - A(*c); r = A(*r)
    if yaw: s, k = math.sin(yaw), math.cos(yaw); q = np.stack([q[..., 0] * k - q[..., 2] * s, q[..., 1], q[..., 0] * s + q[..., 2] * k], -1)
    if pitch: s, k = math.sin(pitch), math.cos(pitch); q = np.stack([q[..., 0], q[..., 1] * k - q[..., 2] * s, q[..., 1] * s + q[..., 2] * k], -1)
    k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r ** 2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def cap(p, a, b, r0, r1):
    a, b = A(*a), A(*b); t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (r0 + (r1 - r0) * t)
def rbox(p, c, h, r):
    q = np.abs(p - A(*c)) - (A(*h) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def join(k, *d):
    o = d[0]
    for e in d[1:]: h = np.maximum(k - np.abs(o - e), 0) / k; o = np.minimum(o, e) - h * h * k / 4
    return o
def cut(k, a, b): return -join(k, -a, b)
def mir(p): return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)

BALL, BR = A(-.2, .165, .47), .172
def paw(p, x, y, z, s=1.0, tilt=0):
    d = ell(p, (x, y + .055 * s, z), (.105 * s, .07 * s, .13 * s), 0, tilt)
    for i in (-1.5, -.5, .5, 1.5): d = join(.018, d, ell(p, (x + i * .052 * s, y + (.042 - .012 * abs(i)) * s - math.sin(tilt) * .1, z + (.115 - .02 * abs(i)) * s), (.031 * s, .045 * s, .055 * s), 0, tilt))
    return d
def body(p):
    m = mir(p)
    d = join(.16, ell(p, (0, .30, -.20), (.27, .30, .27)), ell(p, (0, .66, .06), (.255, .30, .235)), cap(p, (0, .75, .08), (0, 1.05, .12), .22, .21))
    d = join(.05, d, ell(m, (.265, .21, -.08), (.135, .215, .25), 0, .25))                                # haunch
    d = join(.05, d, ell(m, (.215, .70, .13), (.105, .17, .14), 0, .2))                                   # shoulder
    d = join(.05, d, cap(p, (.205, .66, .19), (.205, .34, .235), .098, .074)); d = join(.03, d, cap(p, (.205, .34, .235), (.205, .07, .30), .074, .076)); d = join(.02, d, paw(p, .205, 0, .36))
    d = join(.05, d, cap(p, (-.205, .66, .19), (-.215, .47, .30), .098, .08)); d = join(.03, d, cap(p, (-.215, .47, .30), (-.2, .39, .42), .08, .07)); d = join(.02, d, paw(p, -.2, .295, .47, .92, .3))
    d = join(.03, d, np.minimum(paw(p, .30, 0, .17, .95), paw(p, -.30, 0, .13, .95)))
    return d
def tail(p):
    """flames that rise from the rump and lean on the back"""
    m = mir(p); d = cap(p, (0, .08, -.42), (0, .40, -.44), .08, .10)
    for x, y, z, w, h, a in ((0, .60, -.375, .125, .235, 0), (.13, .47, -.38, .092, .17, .55), (.185, .27, -.40, .08, .13, 1.0)):
        q = m - A(x, y, z); s, k = math.sin(a), math.cos(a); X, Y = q[..., 0] * k - q[..., 1] * s, q[..., 0] * s + q[..., 1] * k
        Z = q[..., 2] - .16 * Y; w_ = w * np.clip(1 - .45 * Y / h, .5, 1.3)                            # fat below, thin above, leaning forward
        d = join(.015, d, (np.sqrt((X / w_) ** 2 + (Y / h) ** 2 + (Z / (w_ * .75)) ** 2) - 1) * w * .5)
    return d
def head(p):
    m = mir(p)
    d = join(.08, rbox(p, (0, 1.21, .22), (.25, .19, .20), .12), ell(p, (0, 1.16, .06), (.30, .31, .27)))
    d = join(.05, d, rbox(p, (0, 1.145, .43), (.195, .075, .125), .06))                                    # upper jaw
    d = join(.05, d, ell(m, (.13, 1.125, .485), (.085, .062, .08)))                                       # lips
    d = join(.04, d, ell(m, (.205, 1.12, .33), (.07, .10, .10)))                                          # cheek
    d = join(.05, d, rbox(p, (0, .945, .385), (.155, .05, .125), .045))                                   # lower jaw
    d = cut(.02, d, rbox(p, (0, 1.035, .50), (.142, .048, .17), .03))                                     # open mouth
    d = join(.02, d, ell(p, (0, 1.0, .43), (.085, .028, .12)))                                            # tongue
    d = join(.03, d, cap(p, (0, 1.36, .39), (0, 1.235, .52), .045, .05))                                  # bridge of the nose
    d = join(.022, d, ell(p, (0, 1.215, .555), (.062, .048, .05)), ell(m, (.068, 1.20, .535), (.048, .040, .045)))
    d = cut(.015, d, ell(m, (.135, 1.27, .455), (.085, .065, .055)))                                      # eye socket
    d = join(.008, d, ell(m, (.132, 1.268, .425), (.066, .058, .058)))
    d = join(.02, d, cap(m, (.055, 1.335, .465), (.145, 1.372, .445), .034, .04), cap(m, (.145, 1.372, .445), (.235, 1.335, .37), .04, .026))  # brow
    d = join(.02, d, cap(m, (.27, 1.33, .22), (.345, 1.40, .20), .06, .02))                               # ear
    return d
whole = lambda p: np.minimum(np.minimum(np.minimum(body(p), head(p)), np.minimum(tail(p), np.linalg.norm(p - BALL, axis=-1) - BR)), p[..., 1])
def grad(f, p, e=.004): return unit(np.stack([f(p + e * A(*a)) - f(p - e * A(*a)) for a in np.eye(3)], -1))
def shade(p, n):
    """0 deep .. 1 open"""
    o = sum(w * np.clip(whole(p + n * h) / h, -.2, 1) for h, w in ((.03, .4), (.07, .35), (.15, .25))); return np.clip(o, 0, 1)
def grey(t):
    t = np.clip(np.asarray(t, float), 0, 1)[..., None]; return np.where(t < .5, DARK * .6 + (MID - DARK * .6) * t * 2, MID + (LIGHT - MID) * (t - .5) * 2)

# ---- mesh collection: smooth inside a piece up to `crease`, colours belong to the corners
class Model:
    def __init__(self): self.T, self.C, self.K = [], [], []
    def add(self, V, F, C, crease=45): V, C = np.asarray(V, float), np.asarray(C, float); self.T.append(V[F]); self.C.append(C[F] if len(C) == len(V) else np.repeat(C[:, None], 3, 1)); self.K.append(np.full(len(F), crease))
    def poly(self, P, C, out=None, crease=30):
        P = np.array(P, float); C = np.array(C, float); C = np.tile(C, (len(P), 1)) if C.ndim == 1 else C; n = sum(np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1))
        if out is not None and n @ A(*out) < 0: P, C = P[::-1], C[::-1]
        self.add(P, np.array([[0, i, i + 1] for i in range(1, len(P) - 1)]), C, crease)
def carve(M, f, lo, hi, n, paint, drop=None, step=.0125, crease=50):
    ax = [np.arange(a, b, step) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); v, t, *_ = marching_cubes(f(G), 0, spacing=(step,) * 3); v = v + A(*lo)
    if drop is not None: t = t[~drop(v)[t].all(1)]
    v, t = v.astype(np.float32), t.astype(np.int32); at = {}                                            # weld, then thin out in a few passes
    q = np.unique(np.round(v * 1e5).astype(int), axis=0, return_inverse=True)[1].ravel(); w = np.zeros((q.max() + 1, 3), np.float32); w[q] = v; v, t = w, q[t].astype(np.int32); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    for k in (12, 5, 2.4, 1.4, 1, 1, 1, 1):
        if len(t) > n * k: v, t = simplify(v, t.astype(np.int32), target_count=int(n * k), agg=(4 if k > 1 else 7))
    v = v.astype(float)
    c = v[t].mean(1); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    if (np.einsum('ij,ij->i', fn, grad(f, c)) > 0).mean() < .5: t = t[:, ::-1]
    M.add(v, t, paint(v, grad(f, v)), crease); print(f'  {f.__name__}: {len(t)}')

def curl(M, c, n, r, turn=1, sides=6, spin=0, high=.8, q=0):
    """one snail of hair: the lip winds inwards, so that there is a step where it closes; further away a cup (10 triangles), then a cone (5)"""
    if q: sides = 5
    n = unit(A(*n)); u = unit(np.cross(n, A(.13, 1, .2))); v = np.cross(n, u); c = A(*c)
    P = lambda q, h, k: c + n * h * r + (u * math.cos(turn * 2 * math.pi * k / sides + spin) + v * math.sin(turn * 2 * math.pi * k / sides + spin)) * q * r
    lip = lambda k: P(.92 - .40 * k / sides, .40 + .24 * k / sides, k); inn = lambda k: P(.60 - .32 * k / sides, .30 + .22 * k / sides, k); tip = P(.10, high, sides - .5)
    for k in range(sides):
        o = P(1, 0, k + .5) - c
        if q == 2: M.poly([P(1.05, -.2, k), P(1.05, -.2, k + 1), P(0, .75, 0)], [DARK * .7, DARK * .7, LIGHT], o, 50); continue
        if q == 1: a, b = P(.72, .5, k), P(.72, .5, k + 1); M.poly([P(1.02, -.2, k), P(1.02, -.2, k + 1), b, a], [DARK * .7, DARK * .7, LIGHT * 1.05, LIGHT * 1.05], o, 60); M.poly([a, b, P(0, .3, 0)], [LIGHT * 1.05, LIGHT * 1.05, DARK * .6], n, 60); continue
        M.poly([P(1.02, -.25, k), P(1.02, -.25, k + 1), lip(k + 1), lip(k)], [DARK * .7, DARK * .7, LIGHT * 1.05, LIGHT * 1.05], o, 60)
        M.poly([lip(k), lip(k + 1), inn(k + 1), inn(k)], [LIGHT * 1.1, LIGHT * 1.1, DARK * .55, DARK * .55], n, 65)
        M.poly([inn(k), inn(k + 1), tip], [DARK * .55, DARK * .55, LIGHT * 1.1], n, 70)

def surface(f, o, d, far=.7):
    """last point of the ray that is still inside f"""
    t = np.linspace(0, far, 500); p = A(*o) + unit(A(*d)) * t[:, None]; i = np.nonzero(f(p) < 0)[0]; return p[i[-1]] if len(i) else None

def lion(M, lv=0):
    stone = lambda v, n: grey(1.55 * shade(v, n) - .52 + .12 * n[:, 1])
    def face(v, n):
        c = stone(v, n); x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
        mouth = (y > .985) & (y < 1.09) & (x < .150) & (z < .545) & (z > .30); c[mouth] = INK * 1.4; tongue = (y > .985) & (y < 1.045) & (x < .09) & (z > .33) & (n[:, 1] > .3); c[tongue] = RED
        return c
    carve(M, head, (-.42, .82, -.24), (.42, 1.56, .66), (800, 345, 240)[lv], face, lambda v: body(v) < -.01)
    carve(M, body, (-.46, -.03, -.55), (.46, 1.1, .66), (730, 270, 215)[lv], stone, lambda v: (head(v) < -.01) | (v[:, 1] < .003))
    carve(M, tail, (-.3, .0, -.62), (.3, 1.0, -.3), (130, 60, 40)[lv], stone, lambda v: body(v) < -.01)
    PN = (7, 5, 4)[lv]
    for s in (-1, 1):
        o = A(s * .132, 1.268, .425); d = unit(A(s * .10, -.04, 1)); u = unit(np.cross(A(0, 1, 0), d)); w = np.cross(d, u); c = o + d * .064
        M.poly([c + (u * math.cos(2 * math.pi * k / PN) + w * math.sin(2 * math.pi * k / PN)) * .029 for k in range(PN)], INK, d)
    # teeth: four fangs and a row above
    for s in (-1, 1) if lv < 2 else ():
        for x, y0, y1, r in ((.118, 1.09, 1.012, .024), (.110, .985, 1.045, .02), ):
            z = .535 if x > .1 else .555
            if y1 > y0: z = .485
            c = A(s * x, y0, z); q = [c + A(a, 0, b) for a, b in ((-r, -r), (r, -r), (r, r), (-r, r))]; t = A(s * x, y1, z + .004)
            for k in range(1, 4): M.poly([q[k], q[(k + 1) % 4], t], LIGHT * 1.25, (q[k] + q[(k + 1) % 4]) / 2 - c, 20)
    if lv: M.poly([(-.09, 1.10, .552), (.09, 1.10, .552), (.09, 1.062, .552), (-.09, 1.062, .552)], LIGHT * 1.25, (0, 0, 1))
    for x in (-.069, -.023, .023, .069) if lv == 0 else ():                                                                 # flat front teeth
        z = .552; P = lambda a, y, d=0: A(x + a, y, z + d); M.poly([P(-.020, 1.10), P(.020, 1.10), P(.018, 1.062), P(-.018, 1.062)], LIGHT * 1.25, (0, 0, 1)); M.poly([P(-.018, 1.062), P(.018, 1.062), P(.018, 1.07, -.03), P(-.018, 1.07, -.03)], MID, (0, -1, 0))
    # mane
    o = A(0, 1.17, .10); rows = ((.60, 9, .097, 0, 134), (.02, 8, .108, 1, 130), (-.62, 6, .115, 0, 112))
    hull = lambda p: np.minimum(head(p), body(p))
    for fwd, n, r, _, reach in rows:
        for k in range(n):
            a = math.radians(-reach + 2 * reach * k / (n - 1)); d = (math.sin(a) * 1.0, math.cos(a), fwd); p = surface(hull, o, d)
            curl(M, p - unit(A(*d)) * .012, unit(unit(A(*d)) + grad(hull, p) * .6), r, 1 if a >= 0 else -1, 6, .6 * k, q=lv)
    for y, x, r in ((1.41, 0, .10), (1.26, 0, .11), (1.08, .105, .108), (1.08, -.105, .108), (.90, 0, .105), (.72, 0, .085)):
        p = surface(hull, (x, y, .05), (x * .6, 0, -1)); curl(M, p + A(0, 0, .01), grad(hull, p), r, 1 if x >= 0 else -1, 6, q=lv)
    for s in (-1, 1): p = surface(body, (0, .27, -.13), (s, 0, 0)); curl(M, p - A(s * .012, 0, 0), (s, .05, 0), .088, s, 7, high=.6, q=lv)              # swirl on the haunch
    curl(M, surface(tail, (0, .30, -.3), (0, 0, -1)) + A(0, 0, .012), (0, .1, -1), .10, 1, 7, high=.6, q=lv)
    # collar and bell
    c, up = A(0, .86, .10), unit(A(0, 1, .42)); u = A(1, 0, 0); w = np.cross(up, u); N = (10, 6, 4)[lv]; w = -w if w[2] > 0 else w; ring = []
    for k in range(-1, N + 2):
        a = math.pi * (k / N * 1.24 - .12); d = u * math.cos(a) - w * math.sin(a) ; p = surface(body, c, d); ring.append((p - d * .05, p + d * .034))
    for (a, b), (e, f) in zip(ring, ring[1:]):
        h = up * .032; m = (b + f) / 2 - c; M.poly([a + h, b + h * .6, f + h * .6, e + h], MID, up, 40) if lv < 2 else None; M.poly([b + h * .6, b - h * .6, f - h * .6, f + h * .6], LIGHT, m, 40); pass
    p = surface(body, c, -w) if (-w)[2] > 0 else surface(body, c, w); b = p + A(0, -.055, .055)
    globe(M, b, .066, *((7, 5), (5, 3), (4, 2))[lv], lambda v, i: LIGHT if i != 3 else DARK); globe(M, BALL, BR, *((10, 7), (7, 4), (5, 4))[lv], lambda v, i: grey(.35 + .45 * (v[1] - BALL[1]) / BR))
    for i in range(3) if lv == 0 else ():                                                                                       # ribbons round the ball
        ax = [unit(A(1, .25, 0)), unit(A(-.35, 1, .5)), unit(A(-.3, -.45, 1))][i]; u = unit(np.cross(ax, A(.3, .2, 1))); w = np.cross(ax, u); n = 14
        P = lambda k, h: BALL + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * (BR + .008 - abs(h) * .1) + ax * h
        if i < 2:
            for k in range(n):
                q = P(k + .5, 0)
                if q[1] > .03 and body(q[None])[0] > .0: M.poly([P(k, -.017), P(k + 1, -.017), P(k + 1, .017), P(k, .017)], LIGHT, q - BALL, 40)

def globe(M, c, r, n, m, col):
    P = lambda i, k: A(*c) + r * A(math.sin(math.pi * i / m) * math.sin(2 * math.pi * k / n), math.cos(math.pi * i / m), math.sin(math.pi * i / m) * math.cos(2 * math.pi * k / n))
    for i in range(m):
        for k in range(n):
            q = [P(i, k), P(i + 1, k), P(i + 1, k + 1), P(i, k + 1)]; q = q[:3] if i == 0 else [q[0], q[1], q[3]] if i == m - 1 else q; mid = sum(q) / len(q)
            M.poly(q, [col(v, i) for v in q], mid - A(*c), 70)

def plinth(M, prof, z0, panel, lv=0):
    """stacked rectangles [(half x, half z, height, colour)]; panel = (y0, y1): a carved field on every side of the waist"""
    ring = lambda x, z, y, b: [A(sx * (x - (b if e else 0)), y, z0 + sz * (z - (0 if e else b))) for sx, sz, o in ((1, 1, 0), (1, -1, 1), (-1, -1, 0), (-1, 1, 1)) for e in ((1, 0) if o == 0 else (0, 1))]
    if lv: box = lambda x, z, y, b: [A(sx * x, y, z0 + sz * z) for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]; ring = box; prof = prof if lv == 1 else [prof[i] for i in (0, 2, 4, 7, 8, 10)]
    m = 4 if lv else 8; b = prof[0][0] * .035; R = [ring(x, z, y, b) for x, z, y, _ in prof]; mid = A(0, 0, z0)
    for i in range(len(prof) - 1):
        for k in range(m): l = (k + 1) % m; F = [R[i][k], R[i][l], R[i + 1][l], R[i + 1][k]]; f = sum(F) / 4 - mid; f[1] = (prof[i][0] - prof[i + 1][0]) * 20; M.poly(F, [prof[i][3], prof[i][3], prof[i + 1][3], prof[i + 1][3]], f, 25)
    M.poly(R[-1], MID, (0, 1, 0))
    y0, y1, hx, hz = panel; h = y1 - y0; g = h * .13; t = hx * .035
    for ax in range(4):
        wide = (hx, hz)[ax % 2]; far = (hz, hx)[ax % 2]; s = 1 if ax < 2 else -1
        P = lambda a, y, o: A(s * a, y, z0 + s * (far + o)) if ax % 2 == 0 else A(s * (far + o), y, z0 - s * a)
        w = wide * .80; out = P(0, 0, 1) - P(0, 0, 0); c = h * .16; Y0, Y1 = y0 + h * .10, y1 - h * .10
        oct_ = lambda i, o: [P(a, y, o) for a, y in ((-w + i + c, Y0 + i), (w - i - c, Y0 + i), (w - i, Y0 + i + c), (w - i, Y1 - i - c), (w - i - c, Y1 - i), (-w + i + c, Y1 - i), (-w + i, Y1 - i - c), (-w + i, Y0 + i + c))]
        a, b_, d = oct_(0, .001), oct_(g * .45, t), oct_(g, .002)
        if lv: M.poly([P(-w, Y0, .003), P(w, Y0, .003), P(w, Y1, .003), P(-w, Y1, .003)], DARK * 1.2, out); continue
        for k in range(8): l = (k + 1) % 8; M.poly([a[k], a[l], b_[l], b_[k]], [MID, MID, LIGHT, LIGHT], out, 20); M.poly([b_[k], b_[l], d[l], d[k]], [LIGHT, LIGHT, DARK, DARK], out, 20)
        M.poly(d, DARK * 1.12, out); ym = (Y0 + Y1) / 2; hh = (Y1 - Y0) / 2 - g * 1.5                      # a flower between two leaves of cloud
        for k in range(8):
            f = lambda q, e: P(math.cos(math.pi * e / 8) * hh * q, ym + math.sin(math.pi * e / 8) * hh * q, 0)
            M.poly([f(.18, 2 * k) + out * t * .9, f(.62, 2 * k - 1) + out * t * .5, f(1, 2 * k) + out * .002, f(.62, 2 * k + 1) + out * t * .5], [LIGHT, MID, MID, MID], out, 20) if k % 1 == 0 else None
        for e in (-1, 1):
            x0, x1 = e * hh * 1.25, e * (w - g * 1.9)
            for up in (-1, 1): m = (x0 + x1) / 2; M.poly([P(x0, ym, .002), P(m, ym + up * hh * .62, .002), P(x1, ym, .002), P(m, ym, t)], [MID, MID, MID, LIGHT], out, 20)

def save(M, old, path, name, scale, ink=True):
    T, C, K = np.concatenate(M.T), np.concatenate(M.C), np.concatenate(M.K); fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ok = np.linalg.norm(fn, axis=1) > 1e-9; T, C, K, fn = T[ok], C[ok], K[ok], fn[ok]
    u = unit(fn); key = [[tuple(np.round(p * 2e3 / scale).astype(int)) for p in t] for t in T]; at = {}
    for i, t in enumerate(key):
        for p in t: at.setdefault(p, []).append(i)
    ix, V, I = {}, [], []
    for i in range(len(T)):
        c = math.cos(math.radians(K[i]))
        for a in range(3):
            n = unit(sum(fn[j] for j in set(at[key[i][a]]) if u[i] @ u[j] >= c and K[j] == K[i])); col = np.clip(np.round(C[i][a] / 1800) * 1800, 0, 65535)
            L = ix.setdefault((key[i][a], tuple(col)), []); k = next((o for o in L if V[o][1] @ n > .90), None)
            if k is None: k = len(V); V.append((T[i][a], n, C[i][a])); L.append(k)
            I.append(k)
    b = open(old, 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); P, N, Q = (np.array([v[k] for v in V]) for k in range(3))
    P, N = P.astype(np.float32), N.astype(np.float32); Q = np.c_[np.clip(Q, 0, 65535), np.full(len(Q), 65535)].astype(np.uint16); I = np.array(I, np.uint16); blob = b''; views = []
    for a, t in ((I, 34963), (P, 34962), (N, 34962), (Q, 34962)): d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': t}); blob += d + b'\0' * (-len(d) % 4)
    f = [float(x) for x in P.min(0)], [float(x) for x in P.max(0)]
    j['asset']['generator'] = 'meshmoor tools/siege/stone_lions.py'; j['bufferViews'] = views; j['buffers'] = [{'byteLength': len(blob)}]
    j['accessors'] = [{'bufferView': 0, 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}, {'bufferView': 1, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': f[0], 'max': f[1]}, {'bufferView': 2, 'componentType': 5126, 'count': len(P), 'type': 'VEC3'}, {'bufferView': 3, 'componentType': 5123, 'normalized': True, 'count': len(P), 'type': 'VEC4'}]
    js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as o: o.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'{name}: {len(I) // 3} tris, {len(P)} verts, {os.path.getsize(path)} B, {P.min(0).round(3)} {P.max(0).round(3)}')

L, D_ = LIGHT, DARK
LARGE = [(.525, .70, 0, D_), (.56, .735, .04, MID), (.56, .735, .12, MID), (.525, .70, .16, L), (.47, .65, .20, D_), (.48, .66, .25, MID), (.48, .66, .55, MID), (.47, .65, .60, D_), (.55, .725, .67, L), (.55, .725, .71, L), (.515, .69, .75, L)]
SMALL = [(.275, .335, 0, D_), (.29, .35, .015, MID), (.29, .35, .04, MID), (.275, .335, .06, L), (.262, .322, .08, D_), (.286, .346, .10, MID), (.286, .346, .28, MID), (.262, .322, .33, D_), (.33, .38, .40, L), (.33, .38, .42, L), (.31, .36, .44, L)]
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DIR
    for q, e in enumerate(('', '_mid', '_far')):
        K = Model(); lion(K, q); print('lion', sum(map(len, K.T)))
        for name, prof, z0, panel, s, y in (('stone_lion_large', LARGE, 0, (.25, .55, .48, .66), 1, .75), ('stone_lion_small', SMALL, -.02, (.10, .28, .286, .346), .6, .44)):
            M = Model(); plinth(M, prof, z0, panel, q); M.T += [t * s + A(0, y, 0) for t in K.T]; M.C += K.C; M.K += K.K; save(M, f'{DIR}/{name}{e}.glb', f'{out}/{name}{e}.glb', name + e, s)
if __name__ == '__main__': main()
