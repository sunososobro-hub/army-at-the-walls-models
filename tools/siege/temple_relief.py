#!/usr/bin/env python3
"""Height map of the carved slab on the temple steps (御路石): a dragon seen from the front, coiled over waves, clouds around it, a key-pattern border.
Drawn with a few carving strokes (blob, tube) on a sheet measured in metres; temple.py turns it into the slab's shape and pictures."""
import math
import numpy as np

W, L = .8, .8745                                               # half width and half length of the slab's face
class Relief:
    def __init__(self, n=1024):
        self.n, self.m = n, int(round(n * L / W)); self.px = 2 * W / n
        self.Y, self.X = np.mgrid[0:self.m, 0:self.n]; self.X = (self.X + .5) * self.px - W; self.Y = L - (self.Y + .5) * self.px; self.H = np.zeros((self.m, self.n)); self.dark = np.zeros_like(self.H)
    def win(self, x0, y0, x1, y1):
        c = lambda v, hi: int(min(max(v, 0), hi)); return slice(c((L - y1) / self.px, self.m), c((L - y0) / self.px + 1, self.m)), slice(c((x0 + W) / self.px, self.n), c((x1 + W) / self.px + 1, self.n))
    def put(self, w, inside, h, gap, dist):
        """lay a shape on the sheet: h where inside; a narrow groove all round lifts it off what lies below. dist: metres outside its edge"""
        H = self.H[w]; g = np.clip(dist / gap, 0, 1) if gap else 1; H *= np.where(inside, 1, .25 + .75 * g); H[inside] = np.maximum(h[inside], H[inside] * .0 + h[inside])
    def blob(self, x, y, rx, ry, h, base=0, turn=0, p=2., gap=.012, both=False, flat=.5):
        for s in ((1, -1) if both else (1,)):
            R = max(rx, ry) + .03; w = self.win(s * x - R, y - R, s * x + R, y + R); X, Y = self.X[w] - s * x, self.Y[w] - y; a = math.radians(turn * s); c, d = math.cos(a), math.sin(a)
            u, v = (X * c + Y * d) / rx, (-X * d + Y * c) / ry; r = (np.abs(u) ** p + np.abs(v) ** p) ** (1 / p); self.put(w, r < 1, base + h * np.clip(1 - r * r, 0, 1) ** flat, gap, np.clip(r - 1, 0, 9) * min(rx, ry))
    def dent(self, x, y, rx, ry, d, both=False, turn=0, dark=0):
        for s in ((1, -1) if both else (1,)):
            R = max(rx, ry) * 1.5; w = self.win(s * x - R, y - R, s * x + R, y + R); X, Y = self.X[w] - s * x, self.Y[w] - y; a = math.radians(turn * s); c, q = math.cos(a), math.sin(a)
            r = ((X * c + Y * q) / rx) ** 2 + ((-X * q + Y * c) / ry) ** 2; k = np.exp(-r ** 2); self.H[w] -= d * k; self.dark[w] = np.maximum(self.dark[w], dark * k)
    def tube(self, pts, rad, h, base=0, gap=.012, both=False, skin=None, flat=.5, n=60, smooth=True):
        """round strand along points; rad and h: numbers or lists along the way; skin(s, d, r) -> extra height, s metres along, d -1..1 across"""
        for sg in ((1, -1) if both else (1,)):
            P = np.array([(sg * x, y) for x, y in pts], float); Q = spline(P, n) if smooth and len(P) > 2 else np.array([P[0] + (P[-1] - P[0]) * t for t in np.linspace(0, 1, 12)]) if len(P) == 2 else P
            S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; T = S / S[-1]; f = lambda v: np.interp(T, np.linspace(0, 1, len(v)), v) if np.ndim(v) else np.full(len(T), float(v))
            R, K, BB = f(rad), f(h), f(base); m = R.max() + .03; w = self.win(Q[:, 0].min() - m, Q[:, 1].min() - m, Q[:, 0].max() + m, Q[:, 1].max() + m); X, Y = self.X[w], self.Y[w]
            best = np.full(X.shape, 1e9); s = np.zeros_like(best); d = np.zeros_like(best); r = np.full_like(best, 1e-3); k = np.zeros_like(best); b = np.zeros_like(best)
            for i in range(len(Q) - 1):
                e = Q[i + 1] - Q[i]; l = np.linalg.norm(e)
                if l < 1e-9: continue
                e /= l; dx, dy = X - Q[i, 0], Y - Q[i, 1]; t = np.clip(dx * e[0] + dy * e[1], 0, l); q = np.hypot(dx - t * e[0], dy - t * e[1]); rr = R[i] + (R[i + 1] - R[i]) * t / l; z = q / np.maximum(rr, 1e-4); a = z < best
                best[a] = z[a]; s[a] = (S[i] + t)[a]; d[a] = (np.sign(e[0] * dy - e[1] * dx) * z)[a] * sg; r[a] = rr[a]; k[a] = (K[i] + (K[i + 1] - K[i]) * t / l)[a]; b[a] = (BB[i] + (BB[i + 1] - BB[i]) * t / l)[a]
            H = b + k * np.clip(1 - best ** 2, 0, 1) ** flat + (skin(s, d, r) if skin else 0); ins = best < 1
            self.put(w, ins, H, gap, np.clip(best - 1, 0, 9) * r)

def spline(P, n):
    A = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []; k = max(3, n // (len(P) - 1))
    for i in range(1, len(A) - 2):
        for t in np.linspace(0, 1, k, endpoint=False): a, b, c, d = A[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])

def scales(ls, side=1):
    """overlapping scales on the back, ribs on the belly"""
    def f(s, d, r):
        D = d * side; a = s / ls; b = np.arcsin(np.clip(D, -1, 1)) / 1.571 * np.max(r) / ls * 1.15; more = np.zeros_like(s)
        for j in (0, 1):
            k = np.floor(a) - j; off = np.mod(k, 2) * .5; v = b - np.round(b - off) - off; u = a - k; ok = (u < 2) & (np.abs(v) <= .5) & (u / 1.65 < 1 - (np.abs(v) * 2) ** 2.4 * .45); more = np.where(ok, .0015 + .0052 * u / 1.65, more)
        rib = np.mod(s / (ls * .8), 1); belly = D < -.52; more = np.where(belly, .001 + .0045 * np.sin(np.pi * rib) ** .5 - .003, more)
        return more
    return f

def body(R, pts, rad, h, side, ls=.030, fins=(.02, .98), **o):
    """a length of dragon: fins along the spine, scales, belly ribs"""
    P = np.array(pts, float); Q = spline(P, 400); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; at = lambda s: np.array([np.interp(s, S, Q[:, i]) for i in (0, 1)]); rr = lambda s: np.interp(s / S[-1], np.linspace(0, 1, len(rad)), rad)
    s = S[-1] * fins[0]
    while s < S[-1] * fins[1]:
        r = rr(s); d = at(min(s + .01, S[-1])) - at(max(s - .01, 0)); d /= np.linalg.norm(d); e = np.array([-d[1], d[0]]) * side; c = at(s); k = r * .42 + .008
        R.tube([c + e * r * .8 - d * k * .3, c + e * (r + k * .45), c + e * (r + k) + d * k * .85], [k * .52, k * .40, .001], .012, base=.004, gap=.006, n=16); s += k * 1.15
    R.tube(pts, rad, h, skin=scales(ls, side), base=.006, gap=.016, n=400, flat=.55)

def spiral(x, y, r, turns=1.6, start=0, hand=1, n=26): return [(x + hand * r * (1 - .86 * t) * math.cos(start + 2 * math.pi * turns * t), y + r * (1 - .86 * t) * math.sin(start + 2 * math.pi * turns * t)) for t in np.linspace(0, 1, n)]

def cloud(R, x, y, k, hand=1, tail=.16):
    """auspicious cloud: three curls and a trailing wisp"""
    q = dict(base=.004, gap=.007)
    R.tube([(x, y - .02 * k), (x - hand * tail * .5 * k, y - .055 * k), (x - hand * tail * k, y - .035 * k), (x - hand * tail * 1.5 * k, y - .06 * k)], [.024 * k, .02 * k, .012 * k, .002], .010, **q)
    for dx, dy, r, a in ((.055, -.012, .042, 3.3), (-.045, -.002, .045, .2), (.004, .034, .052, 4.4)):
        cx, cy = x + hand * dx * k, y + dy * k; R.blob(cx, cy, r * k, r * k, .010, base=.004, gap=.008, flat=.35); R.tube(spiral(cx, cy, r * k * .8, 1.35, a, hand), [.009 * k, .006 * k], .006, base=.013, gap=.004, n=52)

def key(R, half=.052):
    """key-pattern border: one square spiral after another between two plain bands"""
    x0, y0 = W - .118, L - .118; X, Y = R.X, R.Y; ax, ay = np.abs(X), np.abs(Y)
    out = np.minimum(W - ax, L - ay); band = lambda a, b, h: np.where((out > a) & (out < b), h, 0); R.H += band(.0, .030, .020) + band(.198, .222, .024)
    c = .112; step = lambda span: 2 * span / round(2 * span / .165)
    def unit(cx, cy, f):
        q = np.array([(-1, -1), (-1, 1), (1, 1), (1, -.45), (-.35, -.45), (-.35, .38), (.38, .38)]) * half
        for a, b in zip(q[:-1], q[1:]):
            a, b = (a * (f, 1), b * (f, 1)); lo, hi = np.minimum(a, b) - .0095, np.maximum(a, b) + .0095; w = R.win(cx + lo[0], cy + lo[1], cx + hi[0], cy + hi[1]); R.H[w] = .016
    sx, sy = step(W - c), step(L - c)
    for i in range(round(2 * (W - c) / sx) + 1): [unit(-W + c + i * sx, s * (L - c), 1 if i % 2 else -1) for s in (1, -1)]
    for i in range(1, round(2 * (L - c) / sy)): [unit(s * (W - c), -L + c + i * sy, 1 if i % 2 else -1) for s in (1, -1)]

def dragon(R):
    key(R); I = (np.abs(R.X) < W - .222) & (np.abs(R.Y) < L - .222); B = R.H.copy(); R.H[I] = 0
    # waves at the foot
    for row, (y, r) in enumerate(((-.50, .075), (-.555, .075), (-.61, .075))):
        for i in range(-6, 7):
            x = (i + .5 * (row % 2)) * .13
            for k, h in ((1, .006), (.74, .009), (.48, .012), (.22, .015)): R.blob(x, y - .02, r * k, r * k, .003, base=h, gap=.004, flat=.3)
    for s in (-1, 1):
        for q in (.50, .16): R.tube([(s * (q + .10), -.505), (s * (q + .03), -.455), (s * (q - .05), -.425), (s * (q - .10), -.45), (s * (q - .09), -.485), (s * (q - .06), -.475)], [.004, .020, .024, .017, .010, .004], .014, base=.006, gap=.008)
    for x, y, k, h in ((-.41, .55, 1.0, 1), (.41, .55, 1.0, -1), (-.47, -.27, .8, 1), (.49, .02, .75, -1), (-.50, .17, .62, 1), (.12, -.34, .62, 1)): cloud(R, x, y, k, h)
    # the half of the coil that runs behind, then the tail, then the front half from the right shoulder down to the tail
    body(R, [(-.05, .13), (-.24, .10), (-.36, .0), (-.35, -.13), (-.24, -.20), (-.10, -.20)], [.09, .090, .088, .086, .084, .082], .028, -1)
    for a, b in (((.46, -.26), (.51, -.15)), ((.46, -.27), (.555, -.205)), ((.46, -.28), (.565, -.285)), ((.46, -.29), (.53, -.37))): R.tube([a, ((a[0] + b[0]) / 2 + .012, (a[1] + b[1]) / 2), b], [.017, .017, .002], .012, base=.008, gap=.006)
    body(R, [(.12, .10), (.30, .10), (.41, -.01), (.38, -.15), (.24, -.20), (.06, -.17), (-.10, -.19), (-.21, -.28), (-.14, -.38), (.02, -.39), (.20, -.355), (.34, -.31), (.47, -.27)], [.088, .096, .098, .096, .094, .092, .088, .083, .076, .064, .048, .032, .014], [.026, .034, .036, .034, .030, .026, .02], 1)
    # legs with claws
    def leg(p, toes, r=.047):
        R.tube(p, [r, r * .95, r * .62, r * .7], [.026, .032, .026, .024], base=.012, gap=.016, skin=scales(.024), n=60)
        x, y = p[-1]; R.blob(x, y, r * .95, r * .85, .022, base=.018)
        for a in toes: c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); q = lambda t, b=0: (x + (c * t - s * b) * r, y + (s * t + c * b) * r); R.tube([q(.5), q(1.35, .22), q(1.95, .05)], [r * .34, r * .33, r * .26], .016, base=.020, gap=.007); R.tube([q(1.9, .05), q(2.4, -.12), q(2.75, -.55)], [r * .22, r * .15, .001], .014, base=.018, gap=.004)
        for k in (-1, 0, 1): R.tube([(p[1][0] - .01, p[1][1] + k * .022), (p[1][0] + math.copysign(.075, p[1][0]), p[1][1] + .035 + k * .03), (p[1][0] + math.copysign(.125, p[1][0]), p[1][1] + .02 + k * .045)], [.012, .010, .001], .008, base=.016, gap=.005)
    leg([(.24, .18), (.37, .20), (.45, .29), (.44, .37)], (150, 100, 50, 0)); leg([(-.24, .16), (-.38, .14), (-.47, .02), (-.46, -.06)], (-170, -120, -70, -15))
    leg([(.20, -.20), (.16, -.30), (.24, -.42), (.30, -.43)], (60, 10, -40, -95), .040); leg([(-.20, -.27), (-.34, -.25), (-.37, -.35), (-.36, -.40)], (-160, -115, -65, -15), .040)
    head(R, 0, .27, 1.16)
    # flaming pearl over the chest
    x, y = -.02, -.045
    for a in range(0, 360, 45): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); R.tube([(x + c * .04, y + s * .04), (x + c * .068 - s * .012, y + s * .068 + c * .012), (x + c * .088 + s * .006, y + s * .088 - c * .006)], [.014, .010, .001], .010, base=.034, gap=.005)
    R.blob(x, y, .047, .047, .022, base=.036, gap=.006); R.tube(spiral(x, y, .026, 1.1, 1), .004, .004, base=.052, gap=.003)
    R.H[~I] = B[~I]; return R

def head(R, x, y, k):
    P = lambda *q: [(x + a * k, y + b * k) for a, b in q]; b = lambda cx, cy, rx, ry, h, base, **o: R.blob(x + cx * k, y + cy * k, rx * k, ry * k, h, base=base, **o); t = lambda q, r, h, base, **o: R.tube(P(*q), [v * k for v in r], h, base=base, both=True, **o); D = lambda cx, cy, rx, ry, d, **o: R.dent(x + cx * k, y + cy * k, rx * k, ry * k, d, **o)
    # mane: flame locks behind the cheeks
    for a in (178, 160, 200, 142, 220, 124, 238): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); q = lambda r, e: (-(c * r - s * e), s * r + c * e); t((q(.09, 0), q(.17, .02), q(.225, -.01), q(.275, .035)), (.034, .030, .018, .001), .016, .020, gap=.008)
    # antlers and ears
    t(((.055, .10), (.085, .17), (.075, .235), (.115, .305)), (.024, .021, .017, .007), .020, .026); t(((.082, .19), (.13, .215), (.165, .262)), (.016, .013, .003), .016, .030, gap=.004)
    t(((.115, .055), (.165, .085), (.205, .080)), (.026, .024, .002), .016, .030); 
    # skull, cheeks, jaw
    b(0, .035, .135, .125, .030, .024, p=2.3); b(0, -.135, .078, .055, .016, .024); D(0, -.112, .068, .028, .034, dark=.9)
    for i in range(-3, 4): R.blob(x + i * .017 * k, y - .098 * k, .0085 * k, .015 * k, .008, base=.030, gap=.002)
    for s in (-1, 1): R.tube(P((s * .062, -.090), (s * .064, -.120), (s * .056, -.143)), [.011 * k, .008 * k, .001], .012, base=.036, gap=.003)
    b(0, -.128, .026, .018, .010, .026, gap=.003)                                                                            # tongue
    for q in (0, .03, .06): t(((q, -.165), (q * 1.25, -.20), (q * 1.1 + .012, -.235)), (.016, .013, .001), .014, .022, gap=.004)   # beard
    b(.098, -.035, .052, .060, .022, .034, both=True, turn=-20)
    # snout: broad upper lip with curled ends, nose, nostrils
    b(0, -.052, .104, .045, .026, .044, p=2.6); b(0, -.028, .058, .036, .022, .056, p=2.4); b(.042, -.040, .022, .019, .016, .058, both=True, gap=.004); D(.040, -.049, .009, .007, .016, both=True, dark=.8)
    for s in (-1, 1): R.tube(spiral(x + s * .112 * k, y - .070 * k, .034 * k, 1.2, 2.2, s), [.013 * k, .008 * k], .014, base=.046, gap=.005)
    b(0, .035, .024, .062, .018, .052, gap=.006)
    for i in range(3): D(0, .012 + i * .022, .030, .004, .008)
    # eyes under heavy brows
    b(.056, .032, .036, .030, .004, .036, both=True); b(.056, .030, .026, .025, .026, .044, both=True, gap=.007); D(.053, .026, .008, .009, .016, both=True, dark=.9)
    t(((.018, .052), (.050, .074), (.096, .070), (.145, .100)), (.015, .021, .017, .002), .020, .052, gap=.007); t(((.030, .085), (.06, .108), (.115, .112), (.150, .145)), (.010, .014, .011, .001), .014, .044, gap=.005)
    b(0, .108, .030, .034, .018, .046, gap=.007); 
    # whiskers
    t(((.090, -.050), (.17, -.075), (.235, -.03), (.30, -.055), (.36, -.005)), (.011, .010, .009, .007, .002), .012, .050, gap=.007)

def shade(H, px):
    gy, gx = np.gradient(H, px); n = np.dstack([-gx, gy, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return n

if __name__ == '__main__':
    import sys; from PIL import Image
    R = dragon(Relief(1024)); n = shade(R.H, R.px); l = np.clip(n @ (np.array([-.5, .6, .62])), 0, 1); Image.fromarray((l * 255).astype(np.uint8)).save(sys.argv[1])
