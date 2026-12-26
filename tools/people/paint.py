"""Cloth, leather, hair and eyes, painted. A cloth painter gets `look`: P (h,w,3) where each pixel is on the body, edge (mm to the seam), mm (per pixel),
cav (-1 in a fold .. 1 on a ridge), ao, chart, fit; gives colour (light, the point colour dyes it), height in mm, roughness."""
import numpy as np, cv2, body as b
from ink import *
import ink
G = lambda v: np.repeat(np.asarray(v)[..., None], 3, -1)
def weave(h, w, mm, thread, twill=0.):
    """threads as far as the picture can show them, noise of the yarn below that"""
    Y, X = np.mgrid[0:h, 0:w] * mm; t = max(thread, 2.6 * mm); a = np.sin(2 * np.pi * (X + Y * twill) / t); c = np.sin(2 * np.pi * Y / t) if not twill else 1.; s = min(1, thread / t) ** 3; return a * c * s, .5 * noise(h, w, (.6, 5)) + .5 * noise(h, w, (5, .6))
def stitches(d, along, at, mm, pitch=3.2):
    """a sewn line where d (mm) is `at`: dashes along `along` (mm)"""
    wd = max(.55, .7 * mm); return np.exp(-((d - at) / wd) ** 2) * sm(-.5, .3, np.cos(2 * np.pi * along / max(pitch, 3.2 * mm)))
def seam(d, at, w=1.4): return np.exp(-((d - at) / w) ** 2)
def hem_of(L, hem, sleeve):
    """mm up from the end of the cloth, and mm along it"""
    P, f = L['P'], L['fit']
    if L['chart'] in (0, 1, 4): return (P[..., 1] - hem) * 1000, P[..., 0] * 1000 + P[..., 2] * 700
    k = 'L' if L['chart'] in (2, 6) else 'R'; q = P.reshape(-1, 3); e, w_ = f.J[b.BI['Forearm.' + k]], f.J[b.BI['Grip.' + k]]; u = f.along(q, k); ln = np.linalg.norm(w_ - e) if sleeve > 1 else np.linalg.norm(e - f.J[b.BI['UpperArm.' + k]]); return ((sleeve - u) * ln * 1000).reshape(P.shape[:2]), (q[:, 0] + q[:, 2]).reshape(P.shape[:2]) * 1000
def base(L, shade, thread, twill, slub, seed_):
    h, w = L['P'].shape[:2]; ink.seed(seed_ + L['chart']); t, y = weave(h, w, L['mm'], thread, twill); k = 1 / L['mm']; v = shade * (1 + .05 * t + slub * .05 * y + .03 * fbm(h, w, 40 * k) + .02 * noise(h, w, .8)); H = .10 * t + .05 * y; return h, w, k, v, H
def tee(hem, sleeve, stripes=None, band=None, print_=None):
    def f(L):
        h, w, k, v, H = base(L, .86, .9, 0, .3, 11); d, al = hem_of(L, hem, sleeve); v *= 1 - .10 * seam(d, 18, 1.0) - .05 * sm(3, 0, L['edge']); st = stitches(d, al, 18, L['mm']) + stitches(d, al, 14, L['mm']); H += -.45 * seam(d, 19.5, 1.6) + .25 * st + .25 * sm(20, 17, d); v += .05 * st; H -= .5 * seam(L['edge'], 0, 2.2); A = G(v)
        y = L['P'][..., 1]
        if stripes: on = sm(-.15, .15, np.sin(2 * np.pi * y / stripes[0]) - stripes[1]); A = mix(A, A * hexc(stripes[2]) / .86, on)
        if band and L['chart'] in (0, 1): A = mix(A, A * hexc(band[2]) / .86, sm(band[0], band[0] + .002, y) * sm(band[1], band[1] - .002, y))
        if print_ and L['chart'] == 0: A = print_(A, L)
        return np.clip(A, 0, 1), H, .86 + .04 * noise(h, w, 3 * k)
    return f
def flowers(A, L, tint, seed_=3, size=.022):
    """small printed flowers, the same size all over"""
    r = np.random.default_rng(seed_ + L['chart']); h, w = A.shape[:2]; k = 1000 / L['mm']; n = int(h * w / (size * k * 1.5) ** 2); s = cv2.UMat(np.zeros((h, w), np.uint8)).get(); c_ = s.copy(); lf = s.copy()
    for _ in range(n):
        x, y, a, q = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 6.3), size * k * r.uniform(.28, .5)
        for j in range(5): cv2.circle(s, (int(x + np.cos(a + j * 1.257) * q * .55), int(y + np.sin(a + j * 1.257) * q * .55)), max(1, int(q * .42)), 255, -1, cv2.LINE_AA)
        cv2.circle(c_, (int(x), int(y)), max(1, int(q * .24)), 255, -1, cv2.LINE_AA); cv2.ellipse(lf, (int(x + np.cos(a + .6) * q * 1.25), int(y + np.sin(a + .6) * q * 1.25)), (max(1, int(q * .5)), max(1, int(q * .2))), np.degrees(a + .6), 0, 360, 255, -1, cv2.LINE_AA)
    A = mix(A, A * hexc(tint[1]) / .86, lf / 255.); A = mix(A, A * hexc(tint[0]) / .86, s / 255.); return mix(A, col(236, 214, 150), c_ / 255.)
def shirt(hem, sleeve, check=None, print_=None):
    """buttoned shirt or blouse"""
    def f(L):
        h, w, k, v, H = base(L, .86, .7, 0, .8, 17); d, al = hem_of(L, hem, sleeve); P = L['P']; st = stitches(d, al, 8, L['mm']); H += .3 * sm(10, 8, d) - .4 * seam(d, 10, 1.2) - .5 * seam(L['edge'], 0, 2.); A = G(v)
        if check:
            u = P[..., 0] + P[..., 2] * .6 if L['chart'] > 1 else P[..., 0]
            for c_, wd, q in check: A = mix(A, A * hexc(c_) / .86, .5 * sm(.0, .1, np.cos(2 * np.pi * u / q) - wd)); A = mix(A, A * hexc(c_) / .86, .5 * sm(.0, .1, np.cos(2 * np.pi * P[..., 1] / q) - wd))
        if print_: A = print_(A, L)
        if L['chart'] in (0, 4) and L['front']:
            x = P[..., 0] * 1000; H += .5 * sm(17, 16, np.abs(x)); st = st + stitches(np.abs(x), P[..., 1] * 1000, 14, L['mm']); A = A * (1 - .10 * seam(np.abs(x), 17, 1.))[..., None]
            for i in range(8):
                r = np.hypot(x, (P[..., 1] - L['fit'].neck + .10 + i * .082) * 1000); A = mix(A, col(226, 222, 212), sm(5.6, 5, r)); H += 1.2 * sm(5.6, 4.8, r) - .5 * sm(1.6, 1, r); A = A * (1 - .35 * seam(r, 6.2, .8))[..., None]
        A = A + (.05 * st)[..., None]; return np.clip(A, 0, 1), H + .2 * st, .82 + .04 * noise(h, w, 3 * k)
    return f
def pocket(P, x, y, wd, ht, tip=.010):
    """signed mm inside a pocket with its middle at x and its top at y"""
    a = np.abs(P[..., 0] - x); low = y - ht - tip * (1 - np.clip(a / (wd / 2), 0, 1)); return np.minimum(np.minimum(wd / 2 - a, y - P[..., 1]), P[..., 1] - low) * 1000
def jacket(hem, sleeve, opening, rib=True):
    """cotton twill: rib at hem and cuffs, flap pockets, zip"""
    def f(L):
        h, w, k, v, H = base(L, .74, 1.1, .8, .45, 23); d, al = hem_of(L, hem, sleeve); P = L['P']; k_ = L['k']; Y, X = np.mgrid[0:h, 0:w] * L['mm']; A = G(v); st = 0.
        if rib: r = sm(56, 53, d); p = max(4.2, 3.4 * L['mm']); rb = np.sin(2 * np.pi * X / p); A = A * (1 - r * (.22 - .10 * rb))[..., None]; H = H * (1 - r) + r * .9 * rb + .9 * r; H -= .9 * seam(d, 57, 2.); st = stitches(d, al, 61, L['mm'])
        else: st = stitches(d, al, 22, L['mm']) + stitches(d, al, 28, L['mm'])
        e = L['edge']; H += .5 * sm(7, 5, e) * sm(1, 2, e) - .8 * seam(e, 0, 1.6); st = st + stitches(e, Y, 7, L['mm']); worn = sm(4, 0, np.abs(e - 5)); A = A * (1 + .07 * worn)[..., None]
        if L['chart'] in (0, 4):
            x = np.abs(P[..., 0]); g = opening(P[..., 1]); z = (x - g) * 1000; tape = sm(13, 12, z); A = mix(A, col(60, 60, 58) * G(np.ones((h, w))), tape); teeth = sm(5, 4, z) * (np.sin(2 * np.pi * P[..., 1] * 1000 / max(4, 3 * L['mm'])) > -.2); A = mix(A, col(176, 170, 150), .9 * teeth); H += tape * -.3 + 1. * teeth; st = st + stitches(z, P[..., 1] * 1000, 17, L['mm']); H += .6 * sm(14, 16, z) * sm(40, 20, z)
            Q = np.stack([x, P[..., 1]], -1); q = pocket(Q, .098 * k_, 1.235 * k_, .092, .115); fl = pocket(Q, .098 * k_, 1.243 * k_, .098, .038, .012)
            for s_, hi in ((q, .9), (fl, 1.5)): H += hi * sm(0, 1.5, s_); A = A * (1 - .34 * np.exp(-np.maximum(-s_, 0) / 2.2) * (s_ < 0))[..., None]; st = st + stitches(s_, (x + P[..., 1]) * 1000, 3.5, L['mm']) * (s_ > 0)
            b_ = np.hypot((x - .098 * k_) * 1000, (P[..., 1] - 1.213 * k_) * 1000); A = mix(A, col(74, 70, 60), sm(6.5, 5.6, b_)); H += 1.4 * sm(6.5, 5, b_)
            t = (P[..., 1] - 1.02 * k_) * 1000 + (x - .13 * k_) * 1000 * 1.1; wl = np.minimum(10 - np.abs(t * .67), 72 - np.abs((x - .125 * k_) * 1000 * .74 - (P[..., 1] - 1.02 * k_) * 670)); H += 1.1 * sm(0, 1.5, wl); A = A * (1 - .4 * np.exp(-np.maximum(-wl, 0) / 2.5) * (wl < 0))[..., None]; st = st + stitches(wl, P[..., 1] * 1400, 3, L['mm']) * (wl > 0)
        if L['chart'] == 1: y = (P[..., 1] - 1.33 * k_) * 1000 + 40 * P[..., 0] ** 2 * 10; H += .7 * sm(0, 2, y); st = st + stitches(y, P[..., 0] * 1000, 5, L['mm']); A = A * (1 - .25 * seam(y, -1, 1.6))[..., None]
        A = A * (1 + .10 * L['cav'] - .06 * sm(.2, 1.6, fbm(h, w, 60 * k)))[..., None] + (.09 * st)[..., None]; return np.clip(A, 0, 1), H + .28 * st, np.clip(.80 + .05 * noise(h, w, 3 * k), .5, 1)
    return f
def jeans(end, waist, wash=.5):
    def f(L):
        h, w, k, v, H = base(L, .60, 1.0, 1., .9, 31); P = L['P']; k_ = L['k']; ink.seed(5); y = P[..., 1]; x = np.abs(P[..., 0]); J = L['fit'].J; cx = np.interp(y, [J[5][1], J[4][1], J[3][1]], [-J[5][0], -J[4][0], -J[3][0]]); fr = L['chart'] in (0, 2); A = G(v); d = (y - end) * 1000; st = stitches(d, x * 1000 + P[..., 2] * 900, 13, L['mm'], 4)
        fade = np.exp(-((x - cx) / .045) ** 2) * (sm(.30, .55, y / k_) * sm(.86, .72, y / k_) if fr else .7 * sm(.5, .7, y / k_) * sm(.9, .8, y / k_)); knee = np.exp(-((x - cx) / .05) ** 2 - ((y - J[4][1] - .01) / .07) ** 2) if fr else 0; fade = np.clip(fade + .7 * knee, 0, 1) * wash
        for i, yy in enumerate((.80, .775, .748, .72)):
            if fr: fade = fade + wash * .45 * np.exp(-((y / k_ - yy - .22 * (x - .05) + .006 * np.sin(x * 60 + i)) / .004) ** 2) * sm(.02, .05, x) * sm(.17, .11, x)
        A = mix(A, col(214, 220, 224) * G(.62 + .38 * v), .55 * np.clip(fade * (1 + .25 * fbm(h, w, 9 * k)), 0, 1)); A = A * (1 + .20 * L['cav'])[..., None]; e = L['edge']; H += .8 * sm(9, 7, e) * sm(.5, 1.5, e) - 1. * seam(e, 0, 1.6); st = st + stitches(e, y * 1000, 7, L['mm'], 4) * (1 if not fr else .5); A = A * (1 + .16 * seam(e, 4, 2.) * (noise(h, w, (2.5 * k, 1)) > 0) + .22 * sm(3, 0, d) * wash)[..., None]; H += .8 * sm(15, 12, d)
        wb = (waist - .040 - y) * 1000; H += .9 * sm(0, -1.5, wb); st = st + stitches(wb, x * 1000, -3, L['mm'], 4)
        if fr:
            q = (x - .075 * k_) * 1000 - 34 * np.sqrt(np.clip((waist - .04 - y) / .075, 0, 1)); po = np.where((y < waist - .04) & (y > waist - .118), q, -99); st = st + stitches(po, y * 1400, 3, L['mm'], 4) + stitches(po, y * 1400, 9, L['mm'], 4); H += -.7 * seam(po, 0, 1.4); fly = np.where((y < waist - .04) & (y > waist - .16), x * 1000, 99); st = st + stitches(fly + 30 * sm(waist - .12, waist - .16, y), y * 1000, 32, L['mm'], 4) * (P[..., 0] < 0); H += .6 * seam(x * 1000, 2, 2.)
        else: q = pocket(np.stack([x, y], -1), .083 * k_, waist - .095 * k_, .135, .13, .022); H += 1.3 * sm(0, 2, q); A = A * (1 - .30 * np.exp(-np.maximum(-q, 0) / 2.5) * (q < 0))[..., None]; st = st + (stitches(q, (x + y) * 1000, 3, L['mm'], 4) + stitches(q, (x + y) * 1000, 9, L['mm'], 4)) * (q > 0)
        A = mix(A, col(236, 190, 120), .7 * np.clip(st, 0, 1)); return np.clip(A, 0, 1), H + .3 * st, np.clip(.86 + .04 * noise(h, w, 2 * k), .6, 1)
    return f
def slacks(end, waist, crease=True):
    """plain trousers"""
    def f(L):
        h, w, k, v, H = base(L, .80, .8, .7, .7, 37); P = L['P']; y = P[..., 1]; x = np.abs(P[..., 0]); J = L['fit'].J; cx = np.interp(y, [J[5][1], J[4][1], J[3][1]], [-J[5][0], -J[4][0], -J[3][0]]); H += -.8 * seam(L['edge'], 0, 1.6) + .4 * sm(26, 23, (y - end) * 1000)
        if crease: r = seam((x - cx) * 1000, 0, 3.); H += .9 * r; v = v * (1 + .06 * r)
        v = v * (1 + .10 * L['cav']); wb = (waist - .040 - y) * 1000; H += .8 * sm(0, -1.5, wb); A = G(v); return np.clip(A, 0, 1), H, .80 + .04 * noise(h, w, 3 * k)
    return f
def crew(w, h, e, mm, o): Y, X = np.mgrid[0:h, 0:w] * mm; r = np.sin(2 * np.pi * X / max(2.6, 3 * mm)); v = .84 + .05 * r; v = v * (1 - .2 * sm(2.5, 0, Y)); return G(v), .5 * r, .88
def collar(w, h, e, mm, o): ink.seed(3); t, y = weave(h, w, mm, 1.1, .8); Y, X = np.mgrid[0:h, 0:w] * mm; d = np.minimum(np.minimum(X, w * mm - X), np.abs(Y - .82 * h * mm)); s = stitches(d, X + Y, 6, mm); return G(np.clip(.74 * (1 + .05 * t + .04 * y) + .08 * s, 0, 1)), .1 * t + .3 * s + .5 * sm(7, 5, d), .82
def mask(w, h, e, mm, o):
    """a surgical mask: pleats across, a white edge"""
    ink.seed(12); Y, X = np.mgrid[0:h, 0:w] * mm; t = (Y / (h * mm)); pl = sum(sm(at, at + .012, t) * sm(at + .16, at + .02, t) for at in (.28, .45, .62)); A = np.broadcast_to(col(150, 190, 206), (h, w, 3)) * (.98 + .02 * noise(h, w, 1.5))[..., None]; A = mix(A, A * .80, sum(np.exp(-((t - at) / .012) ** 2) for at in (.28, .45, .62))); A = mix(A, col(226, 230, 230), np.clip(sm(.06, .05, t) + sm(.95, .96, t), 0, 1)); return A, 1.1 * pl + .04 * noise(h, w, 1), .85
def sleeves(w, h, e, mm, o): ink.seed(13); t, y = weave(h, w, mm, .9); Y = np.mgrid[0:h, 0:w][0] * mm; f = fbm(h, w, (14 / mm, 50 / mm)); d = h * mm - Y; return G(np.clip(.84 * (1 + .03 * y + .05 * f) * (1 - .12 * seam(d, 28, 1.5)), 0, 1)), 1.6 * f + .5 * sm(30, 27, d) + .05 * y, .86
def lip(w, h, e, mm, o): ink.seed(4); return G(.62 + .03 * noise(h, w, 2)), 0 * noise(h, w, 2), .9
def shoe(w, h, e, mm, o):
    """u along the foot, v over it: toe cap, laces, heel piece"""
    ink.seed(6); t, y = weave(h, w, mm, 1.2); u = (np.arange(w) + .5) / w * np.ones((h, 1)); v = np.abs((np.arange(h)[:, None] + .5) / h * np.ones((1, w)) - .5) * 2; X = u * e[0] * 1000; V = v * e[1] * 500; A = G(.80 * (1 + .04 * t + .03 * y)); H = .12 * t; s = 0.
    for d, hi, c_ in (((u - .80) * e[0] * 1000 + 14 * v ** 2, .9, 1.04), ((.17 - u) * e[0] * 1000 + 12 * (1 - v), .9, .92), (V - 58 * sm(.2, .5, u) + 0 * X, .6, .97)): on = sm(0, 1.4, d); H = H + hi * on; A = A * (1 + (c_ - 1) * on)[..., None] * (1 - .32 * np.exp(-np.maximum(-d, 0) / 2.) * (d < 0))[..., None]; s = s + stitches(d, X + V, 3.5, mm)
    tongue = sm(15, 13, V) * sm(.40, .42, u) * sm(.77, .75, u); A = A * (1 - .25 * tongue)[..., None]
    for i in range(6): q = .43 + i * .055; ln = np.exp(-((u - q + .012 * v) * e[0] * 1000 / 3.2) ** 4) * sm(27, 24, V); A = mix(A, col(236, 234, 228), ln); H = H + 1.8 * ln; r = np.hypot((u - q + .008) * e[0] * 1000, V - 27); A = mix(A, col(120, 118, 114), sm(3.4, 2.6, r))
    dirt = np.clip(.5 * sm(.72, 1, v) + .3 * sm(.4, 1.6, fbm(h, w, 14 / mm)), 0, 1); A = mix(A, A * col(196, 176, 150), .6 * dirt); return np.clip(A + .07 * G(s), 0, 1), H + .3 * s, .72
def sole(w, h, e, mm, o): ink.seed(7); Y, X = np.mgrid[0:h, 0:w] * mm; A = G(.84 + .03 * noise(h, w, 3)); A = mix(A, col(150, 128, 102), .55 * np.clip(sm(8, 26, Y) + .4 * sm(.3, 1.6, fbm(h, w, 9 / mm)), 0, 1)); ln = seam(Y, 6, 1.2); return A * (1 - .3 * ln)[..., None], -.8 * ln + .4 * (np.sin(X * 2.2) > 0) * sm(14, 18, Y), .7
def eye(s, MH, iris):
    """the ball from straight ahead; the edge of the picture is the edge of the ball"""
    yy, xx = (np.mgrid[0:s, 0:s] + .5) / s * 2 - 1; r = np.hypot(xx, yy); a = np.arctan2(yy, xx); ink.seed(8); R = .50; q = np.random.default_rng(3); rays = sum(np.cos(a * n + q.uniform(0, 6.3) + 1.5 * np.sin(r * 9 + n)) * q.uniform(.3, 1) for n in (23, 37, 52, 71, 90)) / 3; c = col(*iris) * .8; I = c * (1.0 + .45 * rays * sm(.12, .3, r) + .55 * sm(.42, .2, r))[..., None]; I = I * (1 - .75 * sm(R - .10, R, r))[..., None]; I = mix(I, col(8, 6, 6), sm(.205, .175, r)); W = mix(np.broadcast_to(col(226, 220, 212), (s, s, 3)), col(196, 140, 128), .55 * sm(.62, 1., np.abs(xx)) * (1 + .3 * noise(s, s, (1.5, 8)))); return np.clip(mix(I, W, sm(R - .015, R + .02, r)), 0, 1), np.array([0, 0, 1.]), .06
def locks(s, dye, grey):
    """six locks side by side, roots at the top"""
    K = 2; w = h = s * K; al, tone = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32); r = np.random.default_rng(9); c = w / 6
    for q in range(6):
        n = [120, 104, 92, 80, 70, 110][q]
        for i in range(n):
            x0 = q * c + c * (.10 + .80 * r.random()); L = h * (.45 + .55 * r.random() ** .7); mid = q * c + c / 2; bend = r.normal(0, .06) * c + (mid - x0) * r.uniform(.1, .75); t = np.linspace(0, 1, 9); x = x0 + bend * t ** 1.7 + 1.5 * K * np.sin(t * 5 + i); pts = [np.round(np.stack([np.clip(x, q * c + 3, q * c + c - 3), t * L], 1) * 16).astype(np.int32)]; wd = max(1, int(r.choice([1, 2, 2, 3]) * s / 512 * K / 2 + .5)); cv2.polylines(tone, pts, False, float(r.uniform(.3, 1)), wd, cv2.LINE_AA, 4); cv2.polylines(al, pts, False, 1., wd, cv2.LINE_AA, 4)
        al[:int(h * .05), int(q * c + c * .15):int(q * c + c * .85)] = 1
    al = cv2.resize(al, (s, s), interpolation=cv2.INTER_AREA); t = cv2.resize(tone, (s, s), interpolation=cv2.INTER_AREA); t = np.where(al > .05, t / np.maximum(al, .05), .5); t = fill(t, al > .3) if (al > .3).any() else t; A = mix(col(*dye) * (.45 + .95 * t)[..., None], col(188, 184, 178) * (.6 + .5 * t)[..., None], np.clip(grey * 1.15 + (noise(s, s, (30, 1.)) * .25 if grey > 0 else 0), 0, 1)); H = .5 * gf(t, .6); return np.clip(A, 0, 1), nrm(H, .35), np.clip(.78 - .14 * t, .3, .9), np.clip(al * 1.15, 0, 1)
def lashes(w, h):
    K = 4; al = np.zeros((h * K, w * K), np.float32); r = np.random.default_rng(2)
    for i in range(90): x = r.uniform(.02, .98) * w * K; L = h * K * r.uniform(.45, .95); p = np.array([[x + (x / (w * K) - .5) * t ** 1.5 * w * K * .10 + r.normal(0, 2) * t, t * L] for t in np.linspace(0, 1, 6)]); cv2.polylines(al, [np.round(p * 16).astype(np.int32)], False, 1., 3, cv2.LINE_AA, 4)
    al[:int(h * K * .12)] = 1; return np.broadcast_to(col(22, 17, 16), (h, w, 3)), np.clip(cv2.resize(al, (w, h), interpolation=cv2.INTER_AREA) * 1.6, 0, 1)
def fingers(X, N, J):
    """nails and knuckles of the hand on -X"""
    W = b.weights(); T = b.quads('body')[0]; ids = np.unique(T); r, w_ = b.rig(); P = X[ids]; tips, kn = [], []
    for f in range(1, 6):
        i = np.array([q for q, v in w_[f'finger{f}-3.R'] if v > .5], int); j = np.array([q for q, v in w_[f'finger{f}-2.R'] if v > .5], int); a = X[i].mean(0) - X[j].mean(0); a /= np.linalg.norm(a); t = (X[i] @ a); tip = X[i][t > t.max() - .014]
        # the back of the finger: where the nail is, the shape is flat; away from the palm
        palm = np.array([q for q, v in w_['metacarpal2.R'] if v > .3], int) if 'metacarpal2.R' in w_ else i; hand = X[W[:, 8] > .9]; c = hand.mean(0); out = np.array([-1., .0, 0]) if f > 1 else np.array([-.45, 0, .9]); out = out - a * (out @ a); out /= np.linalg.norm(out); s = np.cross(a, out); wd = np.ptp((X[i] - tip.mean(0)) @ s) / 2; m = X[i].mean(0); e = m + a * ((t.max() - m @ a) - .0075); tips.append((e, a, out, max(wd, .006)))
        for seg in ((1, 2), (2, 3)) if f > 1 else ((2, 3),): A_ = np.array([q for q, v in w_[f'finger{f}-{seg[0]}.R'] if v > .5], int); B_ = np.array([q for q, v in w_[f'finger{f}-{seg[1]}.R'] if v > .5], int); kn.append(((X[A_].mean(0) + X[B_].mean(0)) / 2, out, .009, a))
    return tips, kn
