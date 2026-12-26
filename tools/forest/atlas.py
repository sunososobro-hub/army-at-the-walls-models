"""One picture for a whole wood: bark strips and sprays of leaves, drawn here from nothing.  python3 tools/forest/atlas.py [folder]
Writes tex/forest_c.webp (colour, clear where there is no leaf) and tex/forest_n.webp (which way every leaf faces).
One picture means one material, so a game can draw every tree, fern and shrub of a kind in one go. `CELL` and `BARK` say where things are."""
import math, os, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../styles/modern/realistic/nature/forest')
S, C, K = 2048, 512, 3                                # picture, cell, how much larger a cell is drawn before it is made smaller
# strips of bark (x0, x1 in pixels; they repeat up and down), then twelve cells: column 1..3, row 0..3
BARK = {'broad': (4, 236), 'cedar': (244, 396), 'bamboo': (404, 508)}
CELL = {'broad_a': (1, 0), 'broad_b': (2, 0), 'narrow_a': (3, 0), 'narrow_b': (1, 1), 'small': (2, 1), 'cedar_a': (3, 1), 'cedar_b': (1, 2), 'weed': (2, 2), 'fern': (3, 2), 'taro': (1, 3), 'shrub': (2, 3), 'bamboo': (3, 3)}
def uv(cell, u, v):
    """(0..1, 0..1 from the foot of the spray up) inside a cell -> place in the picture, glTF way up"""
    c, r = CELL[cell]; e = 3 / C; return (c + e + (1 - 2 * e) * u) * C / S, (r + 1 - e - (1 - 2 * e) * v) * C / S

class Page:
    """a drawing of one cell: leaves are laid on one another, the later ones in front"""
    def __init__(s, seed): s.n = C * K; s.c = np.zeros((s.n, s.n, 3), np.float32); s.a = np.zeros((s.n, s.n), np.float32); s.nm = np.zeros((s.n, s.n, 3), np.float32); s.nm[..., 2] = 1; s.r = np.random.default_rng(seed)
    def poly(s, P, col, nor):
        P = np.asarray(P, float); q = np.round(np.c_[P[:, 0], 1 - P[:, 1]] * s.n * 16).astype(np.int32); x0, y0 = np.maximum(q.min(0) // 16 - 2, 0); x1, y1 = np.minimum(q.max(0) // 16 + 3, s.n)
        if x1 <= x0 or y1 <= y0: return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [(q - [x0 * 16, y0 * 16]).astype(np.int32)], 1, shift=4); m = m > 0
        s.c[y0:y1, x0:x1][m] = col; s.a[y0:y1, x0:x1][m] = 1; n = np.array(nor, float); s.nm[y0:y1, x0:x1][m] = n / np.linalg.norm(n)
    def stick(s, P, w0, w1, col):
        P = np.asarray(P, float); n = len(P)
        for i in range(n - 1):
            d = P[i + 1] - P[i]; l = np.linalg.norm(d) + 1e-9; q = np.array([-d[1], d[0]]) / l; a, b = (w0 + (w1 - w0) * i / (n - 1)), (w0 + (w1 - w0) * (i + 1) / (n - 1)); k = np.array(col, float)
            s.poly([P[i] - q * a, P[i + 1] - q * b, P[i + 1], P[i]], k * 1.12, (-q[0], -q[1], .8)); s.poly([P[i] + q * a, P[i + 1] + q * b, P[i + 1], P[i]], k * .8, (q[0], q[1], .8))
    def leaf(s, p, ang, L, W, col, shape=.8, bend=0., fold=None):
        """a leaf from p towards ang; its two halves face different ways, which is what makes it read as a leaf and not as a spot"""
        r = s.r; f = r.uniform(.25, 1.) if fold is None else fold; tilt = r.uniform(-.45, .45); T = np.linspace(0, 1, 9); mid = []; a = ang; q = np.array(p, float)
        for t in T: mid.append(q.copy()); q = q + np.array([math.sin(a), math.cos(a)]) * L / 8; a += bend / 8
        mid = np.array(mid); sd = np.array([math.cos(ang + bend / 2), -math.sin(ang + bend / 2)]); w = W * np.sin(np.pi * T ** shape) ** .85; w[0] = w[-1] = 0; up = np.array([math.sin(ang), math.cos(ang)])
        col = np.array(col, float) * r.uniform(.82, 1.16)
        for sg in (-1, 1):
            ww = w * (f if sg * tilt > 0 else 1.); e = mid + sd * sg * ww[:, None]; k = 1. + sg * .16 + .10 * tilt * sg; n = (sd[0] * sg * .55 + up[0] * tilt, sd[1] * sg * .55 + up[1] * tilt, 1.); s.poly(np.r_[mid, e[::-1]], col * k, n)
        if L > .06: s.stick(mid[:7], W * .055, W * .02, col * 1.45)
    def done(s):
        a = cv2.resize(s.a, (C, C), interpolation=cv2.INTER_AREA); out = []
        for x in (s.c, s.nm):
            v = cv2.resize(x * s.a[..., None], (C, C), interpolation=cv2.INTER_AREA); w = a.copy(); 
            for _ in range(9):                         # spread the colour under the edge, or a small copy of the picture gets a dark rim
                f = w < .02
                if not f.any(): break
                v2, w2 = cv2.blur(v, (7, 7)), cv2.blur(w, (7, 7)); v = np.where(f[..., None], v2, v); w = np.where(f, w2, w)
            m = (x * s.a[..., None]).sum((0, 1)) / s.a.sum(); out.append(np.where(w[..., None] > 1e-3, v / np.maximum(w, 1e-3)[..., None], m))
        return out[0], a, out[1]

TWIG = (92, 78, 58)
def way(p, a, L, n, r, turn=.06, pull=0.):
    """a twig: points from p, first towards a (0 = up), wandering; pull bends it up (+) or down (-)"""
    P = [np.array(p, float)]
    for _ in range(n): a += r.normal(0, turn) - pull * math.sin(a) / n; P.append(P[-1] + np.array([math.sin(a), math.cos(a)]) * L / n)
    return np.array(P), a
def tone(r, base, spread=.16, fresh=.12, old=.04):
    k = r.random(); c = np.array(base, float)
    if k < fresh: c = c * .6 + np.array([128, 150, 62]) * .55
    elif k < fresh + old: c = np.array([118, 98, 52.])
    return c * r.uniform(1 - spread, 1 + spread)

def spray(seed, base, L, W, twigs, wide, reach, gap, shape=.8, droop=0., layers=3, fresh=.12, stem=.0055):
    """a branch end: a stem, twigs on both sides, leaves along all of them; the layer behind is darker"""
    g = Page(seed); r = g.r; lo = L * 1.05
    for z in range(layers):
        dark = .50 + .50 * (z + 1) / layers; main, _ = way((.5 + r.uniform(-.02, .02), .0), r.uniform(-.10, .10), .80 + .06 * z, 10, r, .05); T = [(main, 1.)]
        for i in range(twigs):
            t = .10 + .84 * (i + r.uniform(.1, .9)) / twigs; k = min(9, int(t * 10)); p = main[k] + (main[k + 1] - main[k]) * (t * 10 - k); sg = 1 if (i + z) % 2 else -1
            l = reach * math.sin(math.pi * min(1, .22 + .72 * t)) ** .8 * r.uniform(.72, 1.08); q, _ = way(p, sg * wide * r.uniform(.7, 1.15) * (1.15 - .55 * t), l, 6, r, .09, .5 - droop); T.append((q, .75))
            for j in (2, 4):                          # side twigs, so the outline is ragged and the sky shows through
                if r.random() < .8: q2, _ = way(q[j], sg * r.uniform(-.1, 1.6), l * r.uniform(.30, .55), 4, r, .1, .4 - droop); T.append((q2, .5))
        for q, w in T:
            g.stick(q, stem * w, stem * .35 * w, np.array(TWIG) * dark); D = np.linalg.norm(np.diff(q, axis=0), axis=1); tot = D.sum(); n = max(2, int(tot / gap)); order = np.arange(n + 1); 
            for i in order:
                t = i / n; k = min(len(q) - 2, int(t * (len(q) - 1))); p = q[k] + (q[k + 1] - q[k]) * (t * (len(q) - 1) - k); d = q[k + 1] - q[k]; a = math.atan2(d[0], d[1])
                if (w == 1. and t < .12) or r.random() < .10: continue
                for sg in ((-1, 1) if i < n else (0,)):
                    aa = a + sg * r.uniform(.55, 1.15) + droop * r.uniform(.2, .9) * (1 if math.sin(a) > 0 else -1); l = L * r.uniform(.72, 1.12)
                    e = p + np.array([math.sin(aa), math.cos(aa)]) * l
                    if not (.015 < e[0] < .985 and .015 < e[1] < .985): continue
                    g.leaf(p, aa, l, W * l / L, tone(r, base, fresh=fresh) * dark, shape, r.uniform(-.35, .35))
    return g.done()

def cedar(seed, sag):
    """a bough of awl-shaped needles, foxtail after foxtail, the ends a little rusty"""
    g = Page(seed); r = g.r; base = np.array([66, 92, 50.])
    def tail(P, w, dark, tip):
        n = max(4, int(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / .0085)); g.stick(P, w * .16, w * .06, np.array([96, 74, 46]) * dark)
        for i in range(n):
            t = i / n; k = min(len(P) - 2, int(t * (len(P) - 1))); p = P[k] + (P[k + 1] - P[k]) * (t * (len(P) - 1) - k); d = P[k + 1] - P[k]; a = math.atan2(d[0], d[1]); c = base * (1 - .35 * t * tip) + np.array([126, 122, 62]) * .35 * t * tip
            for sg in (-1, 1, 0): ww = w * (1.05 - .45 * t); g.leaf(p, a + sg * r.uniform(.45, .85), ww * r.uniform(.85, 1.2), ww * .13, c * dark * r.uniform(.8, 1.2) * (1.12 if sg == 0 else 1), .7, -sg * .35)
    for z in range(3):
        dark = (.48, .72, 1.)[z]; main, _ = way((.5, .0), r.uniform(-.08, .08), .84, 12, r, .035)
        for i in range(17):
            t = .06 + .90 * (i + r.random() * .8) / 17; k = min(11, int(t * 12)); p = main[k]; sg = 1 if (i + z) % 2 else -1; l = .40 * math.sin(math.pi * min(1, .28 + .66 * t)) ** .8 * r.uniform(.75, 1.05); q, _ = way(p, sg * r.uniform(.75, 1.05), l, 7, r, .06, .9 - sag); tail(q, .030, dark, 1.)
            for j in (2, 3, 4, 5):
                if r.random() < .75: q2, _ = way(q[j], sg * r.uniform(.1, 1.5), l * r.uniform(.22, .36), 4, r, .07, .7 - sag); tail(q2, .025, dark, 1.)
        tail(main[2:], .034, dark, 1.)
    return g.done()

def fern():
    """two fronds side by side, each half a cell wide: a rib, leaflets, and their teeth"""
    g = Page(41); r = g.r
    for z, cx in enumerate((.25, .75)):
        rib = np.array([[cx + .02 * math.sin(t * 2.2 + z), .01 + .97 * t] for t in np.linspace(0, 1, 40)]); g.stick(rib, .006, .0015, (104, 92, 50)); n = 30
        for i in range(n):
            t = .14 + .86 * i / n; k = min(38, int(t * 39)); p = rib[k] + (rib[k + 1] - rib[k]) * (t * 39 - k); l = .235 * math.sin(math.pi * min(1, .10 + .90 * t)) ** .75 * (1.02 - .25 * t) + .008
            for sg in (-1, 1):
                a = sg * (1.42 - .55 * t) + r.normal(0, .05); c = np.array([74, 108, 44.]) * r.uniform(.82, 1.18) * (1.06 if sg > 0 else .92); q, _ = way(p, a, l, 8, r, .02, .25); g.stick(q, .0016, .0008, c * 1.2)
                m = max(3, int(l / .013))
                for j in range(m):
                    u = (j + .4) / m; kk = min(7, int(u * 8)); b = q[kk] + (q[kk + 1] - q[kk]) * (u * 8 - kk); ll = .030 * (1 - .72 * u) * (.55 + .45 * l / .235)
                    for s2 in (-1, 1): g.leaf(b, a + s2 * 1.12, ll, ll * .27, c * (1.05 if s2 > 0 else .9), .62, 0, 1.)
    return g.done()

def taro():
    """one big arrow-shaped leaf, stalk at the notch, veins light"""
    g = Page(51); r = g.r; base = np.array([70, 108, 48.]); O = [(0, .27), (.06, .13), (.15, .035), (.26, .05), (.36, .14), (.42, .27), (.43, .41), (.39, .56), (.31, .70), (.20, .83), (.09, .93), (0, .985)]
    from scipy.interpolate import PchipInterpolator as Pc
    t = np.arange(len(O)); T = np.linspace(0, len(O) - 1, 90); X, Y = Pc(t, [o[0] for o in O])(T), Pc(t, [o[1] for o in O])(T); X = X * (1 + .02 * np.sin(T * 9))
    for sg in (-1, 1):
        E = np.c_[.5 + sg * X, Y]; hub = np.array([.5, .30])
        for i in range(len(E) - 1):                   # gores from the hub out: each a little different, so the leaf is not flat
            u = i / len(E); w = math.sin(i * .62) * .5 + .5; k = (.80 + .22 * w) * (1.05 if sg > 0 else .93); mid = np.array([.5, max(hub[1], min(.97, E[i][1] * .9))]); m2 = np.array([.5, max(hub[1], min(.97, E[i + 1][1] * .9))]); g.poly([mid, E[i], E[i + 1], m2], base * k, (sg * .35, .35 * (w - .5), 1))
        for i in range(7): e = E[[14, 26, 38, 48, 57, 66, 74][i]]; b = np.array([.5, .30 + .075 * i * (i > 1) + .0]); m = (b + e) / 2 + [0, .02]; g.stick([b, m, b + (e - b) * .96], .0042, .0012, base * 1.55)
    g.stick([(.5, .30), (.5, .6), (.5, .97)], .009, .002, base * 1.7); return g.done()

def weed():
    """roadside weeds: thin stems, toothed leaves, small white flowers with a yellow eye"""
    g = Page(61); r = g.r; F = []
    for z in range(3):
        dark = (.55, .78, 1.)[z]
        for i in range(6):
            q, _ = way((.5 + r.uniform(-.16, .16), 0), r.uniform(-.55, .55), r.uniform(.55, .92), 10, r, .07, .45); q = np.clip(q, .03, .95); g.stick(q, .0045, .002, np.array([98, 112, 58]) * dark)
            for j in range(1, 10):
                for sg in (-1, 1):
                    a = sg * r.uniform(.7, 1.3); l = .125 * (1.15 - .07 * j) * r.uniform(.8, 1.1); e = q[j] + np.array([math.sin(a), math.cos(a)]) * l
                    if .02 < e[0] < .98 and e[1] < .98: g.leaf(q[j], a, l, l * .24, tone(r, (84, 116, 50), fresh=.2) * dark, .7, sg * .5)
            if z and r.random() < .8: F.append(q[-1])
    for p in F:
        s = .021 * r.uniform(.85, 1.15); a0 = r.uniform(0, 1)
        for i in range(5): g.leaf(p, a0 + i * 2 * math.pi / 5, s * 1.3, s * .5, (222, 222, 212), .95, 0, 1.)
        g.poly([p + s * .42 * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 6.28, 10)], (206, 164, 40), (0, .3, 1))
    return g.done()

def wave(h, w, f, seed, lo, hi=1e9):
    """noise that repeats at all four edges; f = stretch along the trunk"""
    r = np.random.default_rng(seed); z = np.fft.fft2(r.normal(size=(h, w))); y, x = np.meshgrid(np.fft.fftfreq(h) * h * f, np.fft.fftfreq(w) * w, indexing='ij'); k = np.hypot(x, y); z *= np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** 1.25, 0); v = np.real(np.fft.ifft2(z)); return np.clip(v / v.std() * .28 + .5, 0, 1)
def bark(kind):
    x0, x1 = BARK[kind]; w = x1 - x0 + 8; h = S
    if kind == 'broad':
        a, b, c = wave(h, w, .30, 1, 2, 40), wave(h, w, 1.2, 2, 6), wave(h, w, .18, 3, 1, 9); hgt = .55 * a + .45 * b; col = np.array([112, 104, 92.]) * (.55 + .75 * hgt[..., None]); l = np.clip((c - .60) * 5, 0, 1)[..., None]; col = col * (1 - l * .55) + np.array([150, 156, 142]) * l * .55 * (.7 + .5 * hgt[..., None]); m = np.clip((wave(h, w, .12, 4, 1, 6) - .66) * 6, 0, 1)[..., None]; col = col * (1 - m * .5) + np.array([84, 98, 52]) * m * .5; hgt = hgt * .8
    elif kind == 'cedar':
        a, b = wave(h, w, 1.1, 5, 2, 60), wave(h, w, .5, 6, 5); hgt = np.clip(.75 * a + .35 * b - .05, 0, 1) ** 1.2; col = np.array([116, 90, 70.]) * (.38 + .95 * hgt[..., None]); l = np.clip((wave(h, w, .1, 7, 1, 6) - .62) * 5, 0, 1)[..., None]; col = col * (1 - .4 * l) + np.array([128, 122, 106]) * .4 * l
    else:
        y = (np.arange(h) / h * 8) % 1; ring = np.exp(-((y - .5) / .012) ** 2) - .8 * np.exp(-((y - .47) / .016) ** 2); a, b = wave(h, w, 1.2, 8, 1, 30), wave(h, w, .3, 9, 1, 8); hgt = .5 + .15 * (a - .5) + .5 * ring[:, None]; col = np.array([100, 114, 66.]) * (.82 + .30 * a[..., None]) * (1 + .30 * ring[:, None, None]); l = np.clip((b - .55) * 3, 0, 1)[..., None]; col = col * (1 - .35 * l) + np.array([140, 138, 84]) * .35 * l; dust = np.exp(-((y - .44) / .05) ** 2)[:, None, None]; col = col * (1 - .3 * dust) + np.array([176, 184, 160]) * .3 * dust
    gx, gy = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 6, (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 6; n = np.dstack([-gx, gy, np.ones_like(gx)]); return x0 - 4, col, n / np.linalg.norm(n, axis=2, keepdims=True)

def main(out):
    c = np.zeros((S, S, 3), np.float32); c[:] = (72, 88, 48); a = np.zeros((S, S), np.float32); n = np.zeros((S, S, 3), np.float32); n[..., 2] = 1
    for k in BARK: x, col, nor = bark(k); c[:, x:x + col.shape[1]] = col; n[:, x:x + col.shape[1]] = nor
    a[:, :C] = 1
    G = (70, 91, 45)
    P = {'broad_a': spray(11, G, .064, .0165, 9, 1.0, .50, .034, .8, .1), 'broad_b': spray(12, (76, 95, 44), .056, .0165, 10, 1.15, .50, .031, .75, .2), 'narrow_a': spray(13, (82, 100, 50), .105, .0080, 8, .8, .46, .034, .85, .7, 3, .16), 'narrow_b': spray(14, (78, 96, 52), .098, .0076, 9, .95, .48, .034, .85, .9, 3, .10), 'small': spray(15, (66, 88, 42), .042, .0128, 11, 1.05, .50, .023, .8, .1), 'shrub': spray(16, (88, 108, 52), .092, .026, 7, .9, .46, .052, .72, 0, 3, .20), 'bamboo': spray(17, (98, 116, 58), .125, .0095, 7, .95, .46, .048, .55, 1.0, 3, .18, .004), 'cedar_a': cedar(21, .2), 'cedar_b': cedar(22, .6), 'weed': weed(), 'fern': fern(), 'taro': taro()}
    for k, (col, al, nor) in P.items(): x, y = CELL[k][0] * C, CELL[k][1] * C; al[:2] = al[-2:] = 0; al[:, :2] = al[:, -2:] = 0; c[y:y + C, x:x + C], a[y:y + C, x:x + C], n[y:y + C, x:x + C] = col, al, nor; print(k, 'covers', round(float(al.mean()), 2))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); os.makedirs(out + '/tex', exist_ok=True)
    cv2.imwrite(out + '/tex/forest_c.webp', np.dstack([c[..., ::-1], a * 255]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); cv2.imwrite(out + '/tex/forest_n.webp', ((n * .5 + .5) * 255)[..., ::-1].clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else OUT)
