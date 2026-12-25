"""Painted textures for the shield and ring-pommel sword. One 2048 sheet per side (wei, shu): base colour, normal, occlusion/roughness/metal."""
import math, sys, numpy as np, cv2, cairocffi as cairo
from scipy.ndimage import gaussian_filter as gf
S = 2048; W, H = .46, .74                       # metres covered by the front / back panels
FW, FH = 960, 1544                              # panel size in pixels
R = dict(front=(0, 0, FW, FH), back=(FW + 16, 0, FW, FH), boss=(0, 1560, 480, 480), leather=(496, 1560, 760, 120), blade=(496, 1696, 1536, 160), grip=(496, 1872, 512, 160), ring=(1024, 1872, 256, 160), wood=(1296, 1872, 736, 160), iron=(1272, 1560, 760, 120))
rng = np.random.default_rng(5)
def noise(h, w, s): n = gf(rng.standard_normal((h, w)), s, mode='wrap'); return n / (n.std() + 1e-9)
def fbm(h, w, s, o=4): return sum(noise(h, w, tuple(np.atleast_1d(np.array(s, float)) / 2 ** i) if np.ndim(s) else s / 2 ** i) * .5 ** i for i in range(o)) / 1.6
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
mix = lambda a, b, t: a + (b - a) * t[..., None]

# ---- outline of the shield: half width as a function of height (metres, grip at 0; the board spans y -.30 .. +.42) ----
def bez(p, n=40): t = np.linspace(0, 1, n)[:, None]; a, b, c, d = map(np.array, p); return a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t ** 3
SIDE = np.concatenate([bez([(0, -.36), (.08, -.362), (.13, -.36), (.180, -.355)]), bez([(.180, -.355), (.200, -.353), (.212, -.343), (.213, -.325)])[1:], bez([(.213, -.325), (.200, -.12), (.205, .02), (.222, .150)])[1:],
                       bez([(.222, .150), (.226, .235), (.150, .195), (.136, .262)])[1:], bez([(.136, .262), (.122, .330), (.070, .362), (0, .362)])[1:]]) + [0, .06]
def half(y): i = np.argsort(SIDE[:, 1]); return np.interp(y, SIDE[i, 1], SIDE[i, 0])

def pen(w, h, fn):
    s = cairo.ImageSurface(cairo.FORMAT_A8, w, h); c = cairo.Context(s); fn(c); s.flush()
    return np.ndarray((h, s.get_stride()), np.uint8, buffer=bytes(s.get_data()))[:, :w].astype(np.float32) / 255
X0, Y1 = -W / 2, .06 + H / 2                    # panel corner in metres
def metres(c): c.scale(FW / W, FH / H); c.translate(-X0, Y1); c.scale(1, -1)
def outline(c, k=1.):                           # k: metres to pull in
    P = SIDE; d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; P = P + n * k; P[:, 0] = np.maximum(P[:, 0], 0)
    c.move_to(*P[0])
    for p in P[1:]: c.line_to(*p)
    for p in P[::-1]: c.line_to(-p[0], p[1])
    c.close_path()

def curl(c, p, a, L, turn, w0, w1, n=90, bud=True):
    """one cloud-scroll stroke: a brush line that tightens into a spiral and ends in a round bud"""
    x, y = p; pts = []; ang = a
    for i in range(n):
        t = i / (n - 1); pts.append((x, y, ang, w0 + (w1 - w0) * t ** .8 + .35 * w0 * math.sin(math.pi * t))); ds = L / n; ang += turn * (0.25 + 2.6 * t ** 2.2) * ds / L; x += math.cos(ang) * ds; y += math.sin(ang) * ds
    for mir in (1, -1):
        l = [(px - math.sin(g) * w / 2, py + math.cos(g) * w / 2) for px, py, g, w in pts]; r = [(px + math.sin(g) * w / 2, py - math.cos(g) * w / 2) for px, py, g, w in pts]
        c.move_to(mir * l[0][0], l[0][1])
        for q in l[1:] + r[::-1]: c.line_to(mir * q[0], q[1])
        c.close_path(); c.fill()
        if bud: c.arc(mir * x, y, w1 * 1.25, 0, 7); c.fill()
    return [(q[0], q[1], q[2]) for q in pts]

def scrolls(c, w=.0074):
    """Han cloud pattern above and below the boss, mirrored left to right: fat brush stems, hooked tails, small filler dots"""
    for sgn, y0, k in ((1, .176, 1.), (-1, -.056, 1.05)):
        A = lambda d: math.radians(d) * sgn
        m = curl(c, (.008, y0), A(58), .245 * k, -4.7 * sgn, w * .9, w * .5)
        for n_, da, L, t in ((18, 34, .085, 5.4), (34, 46, .100, 5.0), (52, 60, .070, 5.8)): b = m[n_]; curl(c, b[:2], b[2] + A(da), L * k, t * sgn, w * .85, w * .42)
        b = m[62]; curl(c, b[:2], b[2] - A(70), .050 * k, -5.2 * sgn, w * .7, w * .38)
        curl(c, (.016, y0 - sgn * .010), A(4), .150 * k, 4.6 * sgn, w * .95, w * .45)
        top = y0 + sgn * (.142 if sgn > 0 else .172); curl(c, (.006, top), A(80), .075, -5.6 * sgn, w * .8, w * .4); curl(c, (.010, top - sgn * .012), A(20), .062, 5.2 * sgn, w * .7, w * .36)
        for px, py in ((.0, .090), (.0, .104), (.0, .116)): c.arc(px, y0 + sgn * py, .0040, 0, 7); c.fill()
        if sgn < 0: curl(c, (.180, -.262), math.radians(150), .110, -5., w * .85, w * .42); curl(c, (.182, -.245), math.radians(118), .080, 5.2, w * .75, w * .4)
    for yy, L, a, t in ((.098, .072, 24, 5.0), (.022, .072, -24, -5.0)): curl(c, (.103, yy), math.radians(a), L, t, w * .85, w * .42)
    for yy in (.076, .06, .044): c.arc(.128, yy, .0038, 0, 7); c.fill(); c.arc(-.128, yy, .0038, 0, 7); c.fill()

def border(c):                                  # lozenges running round the edge band
    P = SIDE; d = np.gradient(P, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; Q = P + n * .029; keep = Q[:, 0] > .004; Q, N = Q[keep], n[keep]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; m = int(s[-1] / .0215)
    for k in range(m + 1):
        t = s[-1] * k / m; q = np.array([np.interp(t, s, Q[:, i]) for i in (0, 1)]); a = np.array([np.interp(t, s, N[:, i]) for i in (0, 1)]); a /= np.linalg.norm(a); u = np.array([a[1], -a[0]])
        for mir in (1, -1):
            e = [q + u * .0085, q + a * .0062, q - u * .0085, q - a * .0062]; c.move_to(mir * e[0][0], e[0][1])
            for z in e[1:]: c.line_to(mir * z[0], z[1])
            c.close_path(); c.fill()

def woodgrain(h, w, planks=0, vertical=True):
    if not vertical: a, b = woodgrain(w, h, planks); return a.transpose(1, 0, 2)[:, ::-1], b.T[:, ::-1]
    warp = fbm(h, w, (160, 60)) * 9; X = np.arange(w)[None] + warp; tone = np.zeros((h, w)); ph = np.zeros((h, w)); seam = np.zeros((h, w))
    if planks:
        k = np.minimum((np.arange(w) * planks // w), planks - 1); r = np.random.default_rng(3); tone += r.normal(0, .09, planks)[k][None]; X = X + (r.uniform(0, 900, planks)[k])[None]
        for i in range(1, planks): seam = np.maximum(seam, np.exp(-((np.arange(w) - i * w / planks) / 2.6) ** 2)[None])
    g = np.sin(X * .19 + fbm(h, w, (220, 14)) * 1.6) * .5 + np.sin(X * .61) * .2; fib = noise(h, w, (26, .8)) * .5 + noise(h, w, (60, 1.6)) * .5
    v = .5 + .16 * g + .10 * fib + tone; C = mix(np.broadcast_to(rgb('#4a3220'), (h, w, 3)), np.broadcast_to(rgb('#a37a4e'), (h, w, 3)), np.clip(v, 0, 1)); C = C * (1 - .75 * seam[..., None]); return C, .35 * g + .5 * fib - 9 * seam
def nrm(Hh, k): gx = np.gradient(Hh, axis=1) * k; gy = np.gradient(Hh, axis=0) * k; N = np.stack([-gx, gy, np.ones_like(Hh)], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)

SIDES = dict(wei=dict(field='#1d3a5c', edge='#15100e', line='#d9b878', accent='#a8321f', loz='#b23a22'), shu=dict(field='#8c2415', edge='#17100d', line='#e0bd7c', accent='#1b1210', loz='#d9b070'))
METAL = .12        # the games light with a sun and sky only, no reflections: true metal would turn black
def sheet(side):
    global rng; rng = np.random.default_rng(5); K = SIDES[side]; C = np.full((S, S, 3), .3); Hm = np.zeros((S, S)); O = np.ones((S, S)); Ro = np.full((S, S), .7); Me = np.zeros((S, S)); G = np.ones((S, S))
    def put(n, c, h, r, m=0., o=1., k=1.): x, y, w, hh = R[n]; q = np.s_[y:y + hh, x:x + w]; C[q] = c; Hm[q] = h; Ro[q] = r; Me[q] = m; O[q] = o; G[q] = k
    # front
    h, w = FH, FW; path = lambda k: pen(w, h, lambda c: (metres(c), outline(c, k), c.fill()))
    inside, band_i = path(.0), path(.0435); l1 = path(.0165) - path(.0185); l2 = path(.0395) - path(.0435)
    sc = pen(w, h, lambda c: (metres(c), scrolls(c))); sh = np.roll(np.roll(sc, 7, 0), 5, 1) * (1 - sc); loz = pen(w, h, lambda c: (metres(c), border(c)))
    ringm = lambda r0, r1: pen(w, h, lambda c: (metres(c), c.set_line_width(r1 - r0), c.arc(0, .06, (r0 + r1) / 2, 0, 7), c.stroke())); r_a, r_b = ringm(.080, .0835), ringm(.0865, .094)
    teeth = pen(w, h, lambda c: (metres(c), [(c.move_to(.094 * math.cos(a), .06 + .094 * math.sin(a)), c.line_to(.103 * math.cos(a + .065), .06 + .103 * math.sin(a + .065)), c.line_to(.094 * math.cos(a + .13), .06 + .094 * math.sin(a + .13)), c.close_path(), c.fill()) for a in np.arange(48) * math.pi / 24]))
    tone = fbm(h, w, (70, 45)) * .05 + noise(h, w, (90, 1.4)) * .02; base = mix(np.broadcast_to(rgb(K['edge']), (h, w, 3)), np.broadcast_to(rgb(K['field']), (h, w, 3)), band_i) * (1 + tone[..., None])
    c = mix(base, np.broadcast_to(rgb(K['accent']), (h, w, 3)), sh * .85 * band_i); brush = 1 + .10 * noise(h, w, (3, 9))
    for m_, col in ((loz, K['loz']), (l1, K['line']), (l2, K['line']), (sc * band_i, K['line']), (r_b, K['accent'] if side == 'wei' else K['edge']), (teeth, K['line']), (r_a, K['line'])): c = mix(c, rgb(col) * brush[..., None], m_ * .95)
    paint = np.clip(sc * band_i + loz + l1 + l2 + r_a + r_b + teeth + .6 * sh * band_i, 0, 1); wd, wh = woodgrain(h, w, 5)
    # wear: chips along the edge and where the boss rubs, a few cuts; small, so the painting stays readable
    edge = 1 - gf(path(.012), 16); chipn = fbm(h, w, 15) + .7 * edge * 2.2; chip = step(2.25, 2.5, chipn + .35 * noise(h, w, 3)) * inside; cuts = np.zeros((h, w), np.uint8); r = np.random.default_rng(11)
    for _ in range(16):
        p = r.uniform((120, 200), (w - 120, h - 200)); a = r.uniform(-1.2, -.3) if r.random() < .7 else r.uniform(.4, 1.3); L = r.uniform(40, 210); q = p + L * np.array([math.cos(a), math.sin(a)]); cv2.line(cuts, tuple(map(int, p)), tuple(map(int, q)), 255, int(r.integers(1, 4)), cv2.LINE_AA)
    cut = gf(cuts / 255., .7); under = np.clip(gf(chip, 5) * 1.7, 0, 1) * (1 - chip); c = mix(c, rgb('#4d1b12') * np.ones((h, w, 1)), under * .75); c = mix(c, wd * .9, np.clip(chip + cut * .9, 0, 1))
    fine = step(1.5, 2.6, noise(h, w, (1.1, 14)) + .5 * fbm(h, w, 60)); c = c * (1 + .16 * fine[..., None]); low = np.linspace(0, 1, h)[:, None]; dust = np.clip(step(.72, 1.05, low + .10 * fbm(h, w, 40)) * .13 + .05 * edge, 0, .25); c = mix(c, rgb('#8d7a5c') * np.ones((h, w, 1)), dust)
    put('front', c, 1.5 * paint + .12 * fbm(h, w, 5) - 3.2 * gf(chip, 1) - 4 * cut + .5 * wh * chip, np.clip(.30 + .10 * fbm(h, w, 24) * .5 + .34 * chip + .55 * dust + .08 * fine + .06 * paint, .16, .92), 0, 1 - .25 * edge, .16)
    # back: planks, two battens are geometry
    wd, wh = woodgrain(h, w, 5); e2 = 1 - gf(path(.02), 26); put('back', wd * (1 - .4 * e2[..., None]) * .92, wh, np.clip(.72 + .06 * noise(h, w, 4), 0, 1), 0, 1 - .4 * e2, .22)
    # iron boss, seen from the front: hammered, rivets on the flange, rust in the angle
    h = w = 480; Y, X = np.mgrid[0:h, 0:w]; rr = np.hypot(X - 240, Y - 240) / 240; ham = sum(np.roll(noise(h, w, 9), i * 17, 0) for i in range(2)); riv = np.zeros((h, w))
    for i in range(8): a = math.pi * (i + .5) / 4; d = np.hypot(X - 240 - 199 * math.cos(a), Y - 240 - 199 * math.sin(a)); riv = np.maximum(riv, np.sqrt(np.clip(1 - (d / 15) ** 2, 0, 1)))
    def iron(h, w, rust): n = fbm(h, w, 14); f = noise(h, w, (1, 7)); ru = np.clip(step(.5, 1.7, n + rust), 0, 1); c = np.ones((h, w, 3)) * rgb('#8b8c8e') * (1 + .07 * n + .05 * f)[..., None]; return mix(c, rgb('#5e3c28') * (1 + .15 * f)[..., None], ru * .8), ru, .35 * f + .8 * ru * noise(h, w, 1.5)
    crease = np.exp(-((rr - .70) / .05) ** 2); c, ru, hh = iron(h, w, 1.3 * crease - .1); put('boss', c * (1 - .35 * crease[..., None]), hh + 2.2 * ham + 16 * riv, np.clip(.40 + .35 * ru + .05 * ham, 0, 1), 1 - .85 * ru, 1 - .5 * crease, .13)
    x, y, w, h = R['iron']; c, ru, hh = iron(h, w, 0); put('iron', c, hh, .45 + .35 * ru, 1 - .85 * ru, 1, .15)
    # leather edge with stitches
    x, y, w, h = R['leather']; n = fbm(h, w, 7); poc = noise(h, w, 2.2); st = np.zeros((h, w)); Y, X = np.mgrid[0:h, 0:w]
    for i in range(19): d = np.maximum(np.abs(X - 20 - i * 40) - 11, 0) + np.abs(Y - 26) * 1.; st = np.maximum(st, np.clip(1 - d / 5, 0, 1))
    c = mix(np.ones((h, w, 3)) * rgb('#4b2c1b') * (1 + .13 * n + .06 * poc)[..., None], np.ones((h, w, 3)) * rgb('#c7ab78'), np.clip(st * 1.6, 0, 1)); worn = np.exp(-((Y - 66) / 22.) ** 2) * np.clip(.5 + .5 * n, 0, 1); c = mix(c, np.ones((h, w, 3)) * rgb('#94683f'), worn * .5); put('leather', c, 1.4 * poc + 5 * st - 2 * np.exp(-((Y - 26) / 9.) ** 2), .62 - .12 * worn, 0, 1, .2)
    # blade: v 0 back .. 1 edge; layered steel, polished edge line, small nicks
    x, y, w, h = R['blade']; Y, X = np.mgrid[0:h, 0:w]; v = Y / h; hada = np.sin((Y + 7 * fbm(h, w, (14, 170))) * .55) * .5 + noise(h, w, (1, 40)) * .5; ed = step(.70, .78, v + .012 * fbm(h, w, (4, 50))); c = np.ones((h, w, 3)) * rgb('#8f9499') * (1 + .045 * hada)[..., None]; c = mix(c, np.ones((h, w, 3)) * rgb('#d3d7d9') * (1 + .02 * hada)[..., None], ed); st_ = step(1.35, 2.2, fbm(h, w, (12, 30))) * (1 - ed); c = mix(c, np.ones((h, w, 3)) * rgb('#5b5048'), st_ * .5); put('blade', c, .25 * hada, np.clip(.30 - .10 * ed + .3 * st_ + .03 * hada, .12, 1), 1 - .4 * st_, 1, .10)
    # grip: flat silk cord, criss-cross, dark skin below
    x, y, w, h = R['grip']; Y, X = np.mgrid[0:h, 0:w]; p = 64.; a = ((X + Y * .8) % p) / p; b = ((X - Y * .8) % p) / p; sa, sb = (np.clip(1 - np.abs(q - .5) / .27, 0, 1) ** .4 for q in (a, b)); over = (np.floor((X + Y * .8) / p) + np.floor((X - Y * .8) / p)) % 2; hh = np.maximum(sa * (1 + .35 * over), sb * (1.35 - .35 * over)); th = np.sin((X + Y * .8 * np.where(sa * (1 + .35 * over) >= sb * (1.35 - .35 * over), 1, -1)) * 1.1) ; cordc = rgb('#3d2a22') if side == 'wei' else rgb('#5a1d14'); c = mix(np.ones((h, w, 3)) * rgb('#120d0a'), np.ones((h, w, 3)) * cordc * (1 + .13 * th + .1 * fbm(h, w, 12))[..., None], step(.05, .5, hh)); put('grip', c, 7 * hh + .5 * th, .78, 0, .55 + .45 * step(0, .9, hh), .2)
    # ring: gilt bronze, engraved
    x, y, w, h = R['ring']; Y, X = np.mgrid[0:h, 0:w]; n = fbm(h, w, 9); eng = np.maximum(np.cos(X * 2 * math.pi / 32 + 2.2 * np.sin(Y * .09)), 0) ** 8; c = np.ones((h, w, 3)) * rgb('#b48a45') * (1 + .10 * n)[..., None]; c = mix(c, np.ones((h, w, 3)) * rgb('#3f4a35'), np.clip(.55 * eng + step(1, 2, n) * .4, 0, 1)); put('ring', c, -3 * eng, .38 + .1 * eng, 1 - .4 * eng, 1 - .3 * eng, .2)
    x, y, w, h = R['wood']; wd, wh = woodgrain(h, w, 0, False); put('wood', wd * .72, wh, .7, 0, 1, .2)
    N = np.zeros((S, S, 3)); N[..., 2] = 1
    for x, y, w, h in R.values(): q = np.s_[y:y + h, x:x + w]; N[q] = nrm(Hm[q], float(G[y, x]))
    pad = lambda A: A
    out = {'base': np.clip(C, 0, 1), 'normal': N * .5 + .5, 'orm': np.stack([O, np.clip(Ro, .05, 1), np.clip(Me, 0, 1) * METAL], -1)}
    for k, A in out.items(): cv2.imwrite(f'{side}_{k}.png', cv2.cvtColor((np.clip(A, 0, 1) * 255 + .5).astype(np.uint8), cv2.COLOR_RGB2BGR))
if __name__ == '__main__':
    for s in SIDES: sheet(s)
