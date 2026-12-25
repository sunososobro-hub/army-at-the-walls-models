"""The rescue rope of 路燈 as a real tow strap: flat 6 cm webbing, sewn splice, the eye pressed shut around an orange bow shackle.
It must never read as a hanging noose (#113): no open eye, no plumb line, and a steel fitting at the end that is plain even as a black shape.
  python3 tools/drowned/rope.py        writes styles/modern/realistic/props/rescue_rope.glb (needs numpy, scipy, pillow)
build.mjs still holds the first, round rope: after running that script, run this one again.
The game looks along +z and puts the model 0.8 to 1.25 m away, so the strap is turned EYE_TURN from that: you see the flat of the webbing and the U of the shackle, with a little depth.
Everything is built hanging straight, then swept() leans it: the current carries the tail towards +x (the left of the picture)."""
import io, json, math, struct
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter

OUT = Path(__file__).resolve().parents[2] / 'styles/modern/realistic/props/rescue_rope.glb'
WIDE, THICK, EYE_TURN = .060, .0052, math.radians(66)
TOP, CROTCH, SPLICE = 5.461, .026, .191                       # rope end, top of the eye, end of the sewn part (all heights)
W, H, MM = 512, 1024, 256 / 60                                # picture size, pixels per millimetre; left half = webbing (repeats every 24 cm), right half = splice and sleeve
SEW = .70                                                     # splice uses v 0...SEW of the right half, the sleeve the rest
rng = np.random.default_rng(98)

# ---------- pictures
def webp(a, q):
    b = io.BytesIO(); Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(b, 'WEBP', quality=q, method=6); return b.getvalue()
def noise(h, w, s, wrap=True):
    n = gaussian_filter(rng.standard_normal((h, w)), s, mode='wrap' if wrap else 'reflect'); return (n - n.mean()) / n.std()
def weave(h, w=256, warp=10.6667, pick=8):
    """webbing: warp ribs along the length, crossing in a herringbone; returns height 0...1. pick = pixels per crossing"""
    y, x = np.mgrid[0:h, 0:w]; col = np.floor(x / warp); fx = (x / warp) % 1; step = np.where(x < w / 2, col, w / warp - 1 - col)
    rib = np.sin(math.pi * fx) ** .7; bump = .5 + .5 * np.cos(2 * math.pi * (y / (h / round(h / (pick * 2))) + step * .25))
    return rib * (.45 + .55 * bump)
def stitch(Hm, C, line, colour, r=2.6, long=19, gap=6):
    """a row of thread along a line of pixel points: raised, dark, sunk where the needle went in"""
    line = np.array(line, float); seg = np.linalg.norm(np.diff(line, axis=0), axis=1); at = np.r_[0, np.cumsum(seg)]; n = max(1, round(at[-1] / (long + gap))); unit = at[-1] / n
    yy, xx = np.mgrid[0:Hm.shape[0], 0:Hm.shape[1]]; P = lambda d: np.array([np.interp(d, at, line[:, 0]), np.interp(d, at, line[:, 1])])
    for k in range(n):
        a, b = P(k * unit + gap / 2), P((k + 1) * unit - gap / 2); d = b - a; L = max(np.linalg.norm(d), 1e-6)
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L ** 2, 0, 1); q = np.hypot(xx - a[0] - t * d[0], yy - a[1] - t * d[1])
        halo = np.clip(1 - q / (r * 2.6), 0, 1); Hm -= halo * .55; C *= (1 - .38 * halo)[..., None]
        m = np.clip(r + .5 - q, 0, 1); Hm[:] = Hm * (1 - m) + m * (1.15 + .5 * np.sqrt(np.clip(1 - (q / r) ** 2, 0, 1)) * np.sin(math.pi * np.clip(t, .1, .9)))
        C[:] = C * (1 - m[..., None]) + m[..., None] * np.array(colour) * (.8 + .4 * rng.random())
def pictures():
    x = np.arange(256); Y, B, MUD, THREAD = np.array([244, 194, 40.]), np.array([52, 44, 38.]), np.array([112, 92, 62.]), (44, 36, 32)
    def dye(h, hm, lines):
        c = np.ones((h, 256, 3)) * Y
        if lines:
            for a in (21, 224): c[:, a:a + 11] = B                    # one dark warp rib along each edge
        c *= (.74 + .34 * hm)[..., None] * (1 + .035 * noise(h, 256, (9, 1.2)))[..., None]
        worn = np.clip(noise(h, 256, (26, 5)) * .5 + (hm - .5) * .9 - .25, 0, 1)[..., None]; c = c * (1 - worn * .55) + np.array([232, 208, 138.]) * worn * .55      # fluffed, bleached yarn
        dirt = np.clip(noise(h, 256, (34, 20)) * .16 + .06 + (1 - hm) * .22 + .22 * (np.abs(x - 127.5) / 127.5) ** 6, 0, .8)[..., None]
        return c * (1 - dirt) + MUD * dirt
    hs = weave(H); cs = dye(H, hs, True)
    n = round(H * SEW); hw = weave(n); cw = dye(n, hw, True); mm = lambda v: v * MM
    for k in (0, 1):                                                  # two zigzags that cross: the classic W of a tow strap
        pts = [(256 * (.17 if (i + k) % 2 else .83), mm(17) + i * (n - mm(34)) / 6) for i in range(7)]; stitch(hw, cw, pts, THREAD)
    for u in (.17, .83): stitch(hw, cw, [(256 * u, mm(15)), (256 * u, n - mm(15))], THREAD)
    for y0 in (6, 9.5, 13): 
        for y in (mm(y0), n - mm(y0)): stitch(hw, cw, [(256 * .13, y), (256 * .87, y)], THREAD, long=15, gap=4)
    m = H - n; yy, xx = np.mgrid[0:m, 0:256]                          # sleeve: coarse canvas, hem at its first centimetre
    hc = (.5 + .5 * np.sin(xx * math.pi / 5) * np.sin(yy * math.pi / 5.12)) * .75; cc = np.ones((m, 256, 3)) * [158, 122, 62]; cc *= (.55 + .75 * hc)[..., None] * (1 + .05 * noise(m, 256, 3))[..., None]
    d = np.clip(noise(m, 256, 18) * .22 + .24 + (1 - hc) * .2, 0, .75)[..., None]; cc = cc * (1 - d) + MUD * .85 * d
    for y in (mm(5), mm(9)): stitch(hc, cc, [(6, y), (250, y)], (226, 196, 120), long=15, gap=5)
    hc[:int(mm(2))] *= .6; col = np.concatenate([cs, np.concatenate([cw, cc])], 1); hh = np.concatenate([hs, np.concatenate([hw, hc])], 1)
    hh = gaussian_filter(hh, .8); gy, gx = np.gradient(hh * 3.4); gx[:, 254:258] = 0; k = np.dstack([-gx, gy, np.ones_like(hh)]); k /= np.linalg.norm(k, axis=2, keepdims=True)    # picture row 0 is v = 0, so green (up in v) looks down the picture
    return webp(col, 50), webp((k * .5 + .5) * 255, 28)

# ---------- shape
class Part:
    def __init__(self): self.P, self.N, self.U, self.C, self.I = [], [], [], [], []
    def strap(self, C, Wd, v, u0, tint, wide=WIDE, thick=THICK, ends=(False, False), cup=None, fine=False):
        """sweeps the webbing's cross-section along centre points C; Wd = direction of its width at each point; wide = one number or one per point"""
        wide = np.broadcast_to(wide, len(C))
        C, Wd = np.array(C, float), np.array(Wd, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        Wd -= (Wd * T).sum(1)[:, None] * T; Wd /= np.linalg.norm(Wd, axis=1)[:, None]; Nn = np.cross(T, Wd); t = thick / 2; e = .0022
        section = lambda a: [(-a, 0, -1, 0, 0), (-a + e, t, -.35, .94, .035), (0, t * 1.12, 0, 1, .5), (a - e, t, .35, .94, .965), (a, 0, 1, 0, 1), (a - e, -t, .35, -.94, .965), (0, -t * 1.12, 0, -1, .5), (-a + e, -t, -.35, -.94, .035), (-a, 0, -1, 0, 0)]
        if fine:                                                      # more points across, for webbing that is cupped around a bar
            flat = section; mix = lambda p, q, f: tuple(np.array(p) * (1 - f) + np.array(q) * f); section = lambda a: (lambda z: z[:2] + [mix(z[1], z[2], .5), z[2], mix(z[2], z[3], .5)] + z[3:6] + [mix(z[5], z[6], .5), z[6], mix(z[6], z[7], .5)] + z[7:])(flat(a))
        base = len(self.P); m = 13 if fine else 9; cup = np.zeros(len(C)) if cup is None else cup
        for i in range(len(C)):
            a = wide[i] / 2
            for w, h, nw, nh, u in section(a):
                bow = cup[i] * (w / a) ** 2; sl = 2 * cup[i] * w / a ** 2; n = Nn[i] * nh + Wd[i] * (nw - sl * nh)
                self.P.append(C[i] + Wd[i] * w + Nn[i] * (h + bow)); self.N.append(n / np.linalg.norm(n)); self.U.append((u0 + .004 + u * .492, v[i])); self.C.append(tint[i])
        for i in range(len(C) - 1):
            for j in range(m - 1): p = base + i * m + j; q = p + m; self.I += [p, q + 1, p + 1, p, q, q + 1]
        for on, i, s in ((ends[0], 0, -1), (ends[1], len(C) - 1, 1)):
            if not on: continue
            b = len(self.P); r = base + i * m
            for j in range(m - 1): self.P.append(self.P[r + j]); self.N.append(T[i] * s); self.U.append(self.U[r + j]); self.C.append(np.array(tint[i]) * .7)
            for j in range(1, m - 2): self.I += [b, b + j + 1, b + j] if s > 0 else [b, b + j, b + j + 1]
    def thread(self, p, d, side, long, tint):
        """a loose yarn at a cut end: a bent sliver, two quads"""
        d, side = np.array(d, float), np.array(side, float); mid = p + d * long * .55; tip = p + d * long + np.array([0, -.3, 0]) * long; b = len(self.P); n = np.cross(d, side); n /= np.linalg.norm(n)
        for q, w in ((p, .0007), (mid, .0006), (tip, .0002)):
            for s in (-1, 1): self.P.append(q + side * w * s); self.N.append(n); self.U.append((.2, .1)); self.C.append(tint)
        for k in (0, 2): self.I += [b + k, b + k + 1, b + k + 3, b + k, b + k + 3, b + k + 2]; self.I += [b + k, b + k + 3, b + k + 1, b + k, b + k + 2, b + k + 3]

def wet(y, k=0):
    """dye left at this height: soaked and muddy at the eye, cleaner higher up, with blotches"""
    y = np.asarray(y, float); g = .90 + .10 * np.clip(y / 1.6, 0, 1); b = .5 + .5 * np.sin(y * 7.3 + 1 + k) * np.sin(y * 2.9 + .4); m = np.clip(b - .55, 0, 1) * .7
    c = np.array([1, .97, .93]) * g[:, None]; return c * (1 - m[:, None]) + np.array([.52, .47, .42]) * m[:, None]

O = np.array([math.cos(EYE_TURN), 0, math.sin(EYE_TURN)]); ACROSS = np.array([-math.sin(EYE_TURN), 0, math.cos(EYE_TURN)]); UP = np.array([0, 1., 0])

BAR, BOW, GAP, PIN, SLEEVE = .0138, .0445, .0355, .041, THICK + .0052        # shackle: bar radius, radius of the bow, half the distance between the ears, bow centre down to the pin; thickness of the sleeve
FOLD = BAR + SLEEVE / 2 + .0004                                               # the webbing turns around the bar at this radius

def eye(bar):
    """the eye pressed shut: down, around the shackle's bar (its centre at height bar) and up again. Returns points, width directions, length so far, width, cup"""
    lay, out = .0028, .0055; hug = math.radians(28); q = []
    for y in np.linspace(CROTCH, bar + .088, 8): q.append((-(lay + (out - lay) * np.clip((CROTCH - y) / .12, 0, 1)), y))
    for a in np.linspace(math.pi - hug, 1.5 * math.pi, 7): q.append((FOLD * math.cos(a), bar + FOLD * math.sin(a)))
    q = np.array(q); q = np.concatenate([q, (q * [-1, 1])[-2::-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    f = CubicSpline(s, q, bc_type=((1, (0, -1)), (1, (0, 1)))); mid = s[-1] / 2; t = mid + mid * np.sign(np.linspace(-1, 1, 35)) * np.abs(np.linspace(-1, 1, 35)) ** 1.25; q = f(t)
    near = np.exp(-((t - mid) / .042) ** 4); wide = WIDE - .021 * near; cup = .0138 * np.exp(-((t - mid) / .034) ** 4)
    sway = .0035 * np.sin(np.clip((CROTCH - q[:, 1]) / (CROTCH - bar - .05), 0, 1) * math.pi)          # both layers bow out together, a hanging strap is never a ruler
    C = (q[:, :1] + sway[:, None]) * O + q[:, 1:] * UP; return C, np.array([ACROSS] * len(t)), t, wide, cup, mid

class Steel(Part):
    """round things of the shackle, in its own frame: x = along the pin, y = up, z = through the bow; origin = centre of the bow"""
    def put(self, P, N, U, C, I):
        b = len(self.P); self.P += list(P); self.N += list(N); self.U += list(U); self.C += list(C); self.I += [b + i for i in I]
    def bar(self, path, r, sides=12, u=(.02, .46)):
        path = np.array(path); T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Z = np.array([0, 0, 1.]); P, N, U, C, I = [], [], [], [], []; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        for i, (c, d) in enumerate(zip(path, T)):
            S = np.cross(d, Z)
            for k in range(sides + 1):
                a = 2 * math.pi * k / sides; n = S * math.cos(a) + Z * math.sin(a); P.append(c + n * r[i]); N.append(n); U.append((u[0] + (u[1] - u[0]) * k / sides, .02 + .96 * L[i] / L[-1])); C.append(self.dirt(P[-1], n))
        m = sides + 1
        for i in range(len(path) - 1):
            for k in range(sides): p = i * m + k; q = p + m; I += [p, q + 1, p + 1, p, q, q + 1]
        self.put(P, N, U, C, I)
    def turned(self, c, prof, sides, u, squash=None):
        """a lathe around x: prof = (x, radius) from -x to +x, every ring pair is its own band so the bevels stay crisp"""
        c = np.array(c)
        for (x0, r0), (x1, r1) in zip(prof, prof[1:]):
            nx, nr = r0 - r1, x1 - x0; l = math.hypot(nx, nr); nx, nr = nx / l, nr / l; P, N, U, C, I = [], [], [], [], []; cap0, cap1 = r0 < 1e-6, r1 < 1e-6
            for k in range(sides + 1):
                a = 2 * math.pi * k / sides; d = np.array([0, math.cos(a), math.sin(a)]); n = np.array([nx, 0, 0]) + d * nr
                for x, r in ((x0, r0), (x1, r1)): P.append(c + np.array([x, 0, 0]) + d * r); N.append(n); C.append(self.dirt(P[-1], n)); U.append((u[0] + (u[1] - u[0]) * (.5 + .5 * d[1] * r / .024), .5 + .45 * (d[2] * r / .024 if abs(nx) > .8 else x / .07)))
            if cap0 or cap1:                                                                                  # a flat end: one point in the middle, a ring around it
                j = 1 if cap0 else 0; ring = [2 * k + j for k in range(sides + 1)]; at = [1 - j] + ring; P, N, U, C = ([q[i] for i in at] for q in (P, N, U, C)); U[0] = ((u[0] + u[1]) / 2, .5)
                self.put(P, N, U, C, [i for k in range(sides) for i in ((0, k + 2, k + 1) if cap0 else (0, k + 1, k + 2))]); continue
            for k in range(sides):
                p = 2 * k; I += [p, p + 3, p + 1, p, p + 2, p + 3]
            self.put(P, N, U, C, I)
    def dirt(self, p, n):
        inside = np.clip(1 - math.hypot(p[0], max(p[1], 0)) / BOW, 0, 1); v = 1 - .55 * inside - .16 * np.clip(-n[1], 0, 1); return np.array([v, v * .98, v * .95])

def shackle():
    s = Steel(); arc = [(BOW * math.cos(a), BOW * math.sin(a), 0) for a in np.linspace(math.radians(-14), math.radians(194), 17)]
    leg = lambda g: [(g * GAP, -PIN + .004, 0), (g * (GAP + .0012), -.034, 0), (g * (GAP + .0052), -.0235, 0)]
    path = leg(1) + arc + leg(-1)[::-1]; r = np.full(len(path), BAR); s.bar(path, r)
    ear = [(-.0125, 0), (-.0125, .0195), (-.0098, .0225), (.0098, .0225), (.0125, .0195), (.0125, 0)]
    for g in (-1, 1): s.turned((g * GAP, -PIN, 0), ear, 18, (.02, .46))
    steel = (.54, .96); s.turned((0, -PIN, 0), [(-.0245, .0105), (.0245, .0105)], 12, steel)                      # the pin between the ears
    s.turned((0, -PIN, 0), [(-.0560, 0), (-.0560, .0085), (-.0540, .0105), (-.0480, .0105)], 12, steel)           # its threaded end comes out a little
    s.turned((0, -PIN, 0), [(.0480, .0165), (.0535, .0165), (.0555, .0145), (.0555, 0)], 12, steel)               # collar
    s.turned((0, -PIN, 0), [(.0555, .0082), (.0600, .0082)], 10, steel)
    tab = Steel(); tab.turned((0, 0, 0), [(-.0042, 0), (-.0042, .0135), (-.0030, .0150), (.0030, .0150), (.0042, .0135), (.0042, 0)], 14, steel)      # flat grip to turn it with, standing in the plane of the pin
    P = np.array(tab.P)[:, [1, 2, 0]] * [1, 1, 1]; N = np.array(tab.N)[:, [1, 2, 0]]; s.put(P + [.0715, -PIN, 0], N, tab.U, tab.C, tab.I); return s

def lean(h):
    """angle of the strap from plumb at height h: the current takes the tail furthest"""
    return np.radians(np.interp(h, [-.36, -.15, .05, .45, 1.2, 2.6, 5.5], [33, 27, 21, 15.5, 12, 9, 7]))
_h = np.linspace(-.6, 5.6, 6201); _l = gaussian_filter(lean(_h), 60, mode='nearest'); _x, _y = (np.r_[0, np.cumsum((g[1:] + g[:-1]) / 2 * .001)] for g in (-np.sin(_l), np.cos(_l)))
_x, _y = _x - np.interp(0, _h, _x), _y - np.interp(0, _h, _y)
def swept(part):
    """leans a straight-hanging part: height becomes length along the swept line; the origin stays where it is"""
    P, N = np.array(part.P), np.array(part.N); h = P[:, 1]; a = np.interp(h, _h, _l); c, s = np.cos(a), np.sin(a); part.P = np.stack([np.interp(h, _h, _x) + P[:, 0] * c, np.interp(h, _h, _y) + P[:, 0] * s, P[:, 2]], 1)
    part.N = np.stack([N[:, 0] * c - N[:, 1] * s, N[:, 0] * s + N[:, 1] * c, N[:, 2]], 1); return part
def hung(s, bar):
    """the shackle stays rigid: heavy steel, so it hangs closer to plumb than the strap that holds it. It slides around the centre of its bow, so it stays seated"""
    at = Part(); at.P, at.N = [UP * (bar - BOW)], [UP]; at = swept(at); tilt = float(np.interp(bar, _h, _l)); give = -math.radians(16)
    F = np.stack([ACROSS, UP, -O], 1); P, N = np.array(s.P), np.array(s.N); k = np.array([[math.cos(give), math.sin(give), 0], [-math.sin(give), math.cos(give), 0], [0, 0, 1]])
    Rz = np.array([[math.cos(tilt), -math.sin(tilt), 0], [math.sin(tilt), math.cos(tilt), 0], [0, 0, 1]]); M = Rz @ F @ k; s.P, s.N = P @ M.T + at.P[0], N @ M.T; return s

def build():
    rope, loop = Part(), Part()
    bar = -.30
    for _ in range(4): iron = hung(shackle(), bar); bar -= iron.P[:, 1].min() + .3445                                   # the lowest point of the loop stays where the game expects it
    C, Wd, t, wide, cup, mid = eye(bar); iron = hung(shackle(), bar); dye = wet(C[:, 1], 2) * .94
    on = np.abs(t - mid) < .098
    for leg in (t < mid - .078, t > mid + .078): loop.strap(C[leg], Wd[leg], .1 + t[leg] / .24, 0, dye[leg], wide[leg], cup=cup[leg])       # inside the sleeve there is nothing to see
    m = on.sum(); sv = np.interp(np.linspace(0, 1, m), [0, .25, .5, .75, 1], [SEW + .006, .995, SEW + .055, .995, SEW + .006])
    loop.strap(C[on], Wd[on], sv, .5, np.ones((m, 3)) * .96, wide[on] + .006, SLEEVE, (True, True), cup[on], True)
    # above the eye: two layers sewn together, then one strap up to the shore
    y = np.linspace(CROTCH, SPLICE, 12); ripple = .0011 * np.sin((y - CROTCH) / (SPLICE - CROTCH) * math.pi * 6)
    tail = [O * (-.0028 - (.007 * max(0, (h - .176) / .015) ** 2)) + UP * h + O * r for h, r in zip(y, ripple)]; v = .003 + (y - CROTCH) / (SPLICE - CROTCH) * (SEW - .006); own = [ACROSS] * len(y)
    rope.strap(tail, [-a for a in own], v, .5, wet(y) * .97, ends=(False, True))
    rope.strap([O * (.0028 + r) + UP * h for h, r in zip(y, ripple)], own, v, .5, wet(y, 1) * .97)
    h = np.r_[np.linspace(SPLICE, 2.2, 44), np.linspace(2.2, TOP, 24)[1:]]; g = h - SPLICE; ease = 1 - np.exp(-(g / .5) ** 2)
    turn = EYE_TURN + math.pi / 2 + np.interp(g, [0, .15, .9, 1.7, 3.0, 5.3], [0, .06, .95, 1.7, 3.6, 5.2]); turn = CubicSpline(h[::6], turn[::6])(h)
    turn += (EYE_TURN + math.pi / 2 - turn[0]) * np.exp(-(g / .1) ** 2)
    C = np.stack([(.052 * np.sin(h * 1.31) - .013) * ease, h, (.05 * np.cos(h * .95) - .02) * ease], 1) + O * (.0028 * np.exp(-(g / .04) ** 2))[:, None]
    rope.strap(C, np.stack([np.cos(turn), 0 * h, np.sin(turn)], 1), .37 + g / .24, 0, wet(h), ends=(False, True), cup=.0022 * np.sin(h * 3.1) * ease)
    a = tail[-1]                                                                                                                      # the cut end of the tail has frayed
    for k in range(26):
        w = (rng.random() - .5) * WIDE * .94; d = UP + O * -rng.uniform(.1, .9) + ACROSS * rng.uniform(-.5, .5); rope.thread(a + ACROSS * w + O * rng.uniform(-.002, .002), d / np.linalg.norm(d), ACROSS, rng.uniform(.006, .020), np.array([1, .92, .75]) * rng.uniform(.6, 1))
    return swept(rope), swept(loop), iron

def paint():
    """the shackle's own small picture: left half orange-red paint with chips and mud, right half zinc-plated steel with rust in it"""
    r2 = np.random.default_rng(113); h, w = 256, 128
    def nz(s): n = gaussian_filter(r2.standard_normal((h, w)), s, mode='wrap'); return (n / n.std())[..., None]
    chip = np.clip(nz(3) * .8 + nz(1) * .5 - 1.75, 0, 1) ** .5; mud = np.clip(nz((22, 10)) * .22 + .12, 0, .6); a = np.array([232, 62, 14.]) * (1 + .05 * nz(1.2)); a = a * (1 - chip * .8) + np.array([92, 66, 54.]) * chip * .8; a = a * (1 - mud) + np.array([112, 80, 52.]) * mud
    rust = np.clip(nz(7) * .3 - .1, 0, .7); b = np.array([158, 160, 156.]) * (1 + .07 * nz((.6, 5))); b = b * (1 - rust) + np.array([120, 78, 48.]) * rust; return webp(np.concatenate([a, b], 1), 72)

def save(parts, pics):
    blob, views, acc = b'', [], []
    def view(b, target=None):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': target} if target else {})}); blob += b + b'\0' * (-len(b) % 4); return len(views) - 1
    def add(a, ct, kind, **k): acc.append({'bufferView': view(a.tobytes(), k.pop('target', 34962)), 'componentType': ct, 'count': len(a), 'type': kind, **k}); return len(acc) - 1
    meshes = []
    for k, (name, p) in enumerate(parts):
        P, N, U = (np.array(a, np.float32) for a in (p.P, p.N, p.U)); c = np.c_[np.clip(np.array(p.C), 0, 1) * 255, np.full(len(P), 255)].round().astype(np.uint8); n = np.c_[N * 127, np.zeros(len(N))].round().astype(np.int8)
        att = {'POSITION': add(P, 5126, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': add(N, 5126, 'VEC3'), 'TEXCOORD_0': add(U, 5126, 'VEC2'), 'COLOR_0': add(c, 5121, 'VEC4', normalized=True)}
        meshes.append({'name': name, 'primitives': [{'attributes': att, 'indices': add(np.array(p.I, np.uint16), 5123, 'SCALAR', target=34963), 'material': int(k == 2), 'mode': 4}]})
        print(f'{name}: {len(p.I) // 3} triangles, box {P.min(0).round(3)} {P.max(0).round(3)}')
    im = [{'bufferView': view(b), 'mimeType': 'image/webp', 'name': n} for n, b in zip(('strap_c', 'strap_n', 'shackle_c'), pics)]
    j = {'asset': {'version': '2.0', 'generator': 'meshmoor tools/drowned/rope.py'}, 'scene': 0, 'scenes': [{'name': 'rescue_rope', 'nodes': [0, 1]}], 'nodes': [{'name': n, 'mesh': i, **({'children': [2]} if n == 'loop' else {})} for i, (n, _) in enumerate(parts)], 'meshes': meshes,
         'materials': [{'name': 'Rope', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .72}, 'normalTexture': {'index': 1, 'scale': 1}, 'emissiveTexture': {'index': 0}, 'emissiveFactor': [.55, .49, .28]},
                       {'name': 'Shackle', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 2}, 'metallicFactor': .1, 'roughnessFactor': .46}, 'emissiveTexture': {'index': 2}, 'emissiveFactor': [.62, .5, .4]}],
         'images': im, 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'textures': [{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in range(3)], 'extensionsUsed': ['EXT_texture_webp'], 'extensionsRequired': ['EXT_texture_webp'], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    OUT.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print('pictures', [len(b) // 1024 for b in pics], 'KB, file', OUT.stat().st_size // 1024, 'KB')

if __name__ == '__main__':
    pics = [*pictures(), paint()]; rope, loop, iron = build(); save([('rope', rope), ('loop', loop), ('shackle', iron)], pics)
