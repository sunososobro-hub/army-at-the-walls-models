"""Pictures for the salon set (#281), drawn by code (CC0): French polished mahogany, plush, pebbled hide, honey coloured wood, embroidered silk, sheet music, luggage labels, ticking.
python3 tools/cruise/salon_tex.py styles/modern/realistic/tex"""
import sys, os, tempfile
OUT = sys.argv[1]; sys.argv[1] = tempfile.mkdtemp()                                              # textures.py draws all its own pictures on import: let it do that elsewhere
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, textures as t
H, fbm, ramp, mix, ss = t.H, t.fbm, t.ramp, t.mix, t.ss; pi = np.pi; N = 512; y, x = np.mgrid[0:N, 0:N] / N
def save(name, im, q=84): cv2.imwrite(f'{OUT}/{name}.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, q])
def orm(name, r, m): save(name, np.dstack([np.full_like(r, 255), r * 255, m * 255]), 80)
def normal(name, h, k, q=82): dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, n * 127.5 + 127.5, q)
def small(a, w, h): return cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)

# French polished mahogany, grain along V: fine lines, broad soft ribbons, no black streaks; the polish is even
fine = fbm(201, 96, 2, 2); band = fbm(202, 9, 1, 2); rib = fbm(203, 5, 7, 2); pore = ss(.66, .84, fbm(204, 170, 9, 2))
save('french_c', ramp(.5 + .55 * (band - .5) + .38 * (fine - .5) + .22 * (rib - .5), '3d150c', '59210f', '743018', '8b4122') * (1 - .20 * pore[..., None]), 82)
orm('french_orm', .20 + .07 * fine + .09 * fbm(205, 4, 4, 4), np.zeros((N, N), np.float32))
# honey coloured straight wood: slats, sound board; grain along V
save('honey_c', small(ramp(.5 + .5 * (fbm(211, 14, 1, 2) - .5) + .5 * (fbm(212, 90, 2, 2) - .5), '8a5a2c', 'a8743c', 'be8b4d', 'cf9f60') * (1 - .16 * ss(.66, .85, fbm(213, 150, 8, 2))[..., None]), 256, 256), 84)
# plush: one even crimson, the pile only shows as a fine tooth and very faint strokes
nap = np.random.default_rng(221).random((N, N)).astype(np.float32); nap = cv2.GaussianBlur(nap, (0, 0), .8); nap = (nap - nap.mean()) / nap.std()
save('plush_c', small(ramp(.5 + .10 * nap + .16 * (fbm(222, 5, 3, 3) - .5), '5e0a14', '7d101d', '981828'), 256, 256), 80)
# hide: pebbles from a jittered cell pattern, darker in the creases
r = np.random.default_rng(231); n = 60; P = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + r.random((n * n, 2)) * .85; gx, gy = x * n, y * n; d1 = np.full((N, N), 9.); d2 = d1.copy()
for ox in (-1, 0, 1):
    for oy in (-1, 0, 1):
        c = np.floor(np.stack([gx, gy], -1)).astype(int) + [ox, oy]; w = np.mod(c, n); q = P.reshape(n, n, 2)[w[..., 1], w[..., 0]] - w + c; d = np.hypot(q[..., 0] - gx, q[..., 1] - gy); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
peb = ss(.02, .34, d2 - d1).astype(np.float32); tone = fbm(232, 3, 3, 4)
save('hide_c', ramp(.34 + .34 * peb + .42 * (tone - .5), '5a2b15', '73391b', '8c4a24', 'a25d32'), 74); normal('hide_n', small(peb + .25 * fbm(233, 40, 40, 2), 256, 256), .8, 80)
# ticking: cream cotton with thin stripes, for linings
s = 256; yy, xx = np.mgrid[0:s, 0:s] / s; st = np.zeros((s, s)); [np.maximum(st, ss(w, w * .5, np.abs((xx * 4 % 1) - c)) * a, out=st) for c, w, a in ((.5, .06, 1), (.36, .018, .8), (.64, .018, .8))]
save('ticking_c', mix(ramp(.5 + .5 * (small(fbm(241, 4, 4, 3), s, s) - .5) + .10 * np.sin(yy * s * pi / 2), 'c3b18c', 'd3c3a0', 'dfd2b3'), H('7c2a26'), st * .8), 82)

# ---------- single pictures, drawn large and shrunk
def canvas(w, h, bg): im = np.zeros((h, w, 3), np.float32); im[:] = H(bg); return im
def pl(im, pts, col, th=1, closed=False): cv2.polylines(im, [np.round(np.array(pts) * 16).astype(np.int32)], closed, tuple(float(v) for v in H(col)), th, cv2.LINE_AA, 4)
def fp(im, pts, col): cv2.fillPoly(im, [np.round(np.array(pts) * 16).astype(np.int32)], tuple(float(v) for v in H(col)), cv2.LINE_AA, 4)
def dot(im, p, r, col, th=-1): cv2.circle(im, tuple(int(round(v)) for v in p), int(round(r)), tuple(float(v) for v in H(col)), th, cv2.LINE_AA)
def silk():
    """a tall fountain of gold thread on ivory silk, 1 : 3.5"""
    w, h = 768, 2688; im = canvas(w, h, 'e9dfc6'); cx = w / 2; g, g2, wine = 'a9772a', 'c79a4a', '7d1a24'
    for q in (40, 58): pl(im, [(cx + s_ * (cx - q) * 1.0 if 0 else cx + (cx - q) * np.sin(a), (cx if k else h - cx) - (cx - q) * np.cos(a) * (1 if k else 1)) for k, rng in ((1, np.linspace(-pi / 2, pi / 2, 60)), (0, np.linspace(pi / 2, 3 * pi / 2, 60))) for a in rng], g, 9 if q == 40 else 4, True)
    base = h - 330
    for k in range(6):                                                                      # jets: up from the stem, over, and down to a drop
        top = 330 + k * 300; rx = 92 + 32 * k if k < 5 else 236; fall = 420 + 60 * k; y0 = min(top + 900, base)
        for s_ in (-1, 1):
            for j in range(3):
                R = rx - j * 26; T = top + j * 46; p = [(cx + s_ * (10 + (R - 10) * np.sin(a / 2) ** 1.4), T + (fall - j * 70) * (np.sin(a / 2 - pi / 4) - 0) ** 2 * (1 if a > pi / 2 else .55)) for a in np.linspace(.0, pi, 50)]; pl(im, p, (g, g2, g)[j], (13, 7, 9)[j]); e = p[-1]; dot(im, (e[0], e[1] + 14), 15 - 3 * j, wine if j == 0 else g)
    pl(im, [(cx, 190), (cx, base)], g, 16); fp(im, [(cx, 110), (cx + 34, 210), (cx, 310), (cx - 34, 210)], wine); pl(im, [(cx, 110), (cx + 34, 210), (cx, 310), (cx - 34, 210)], g, 7, True)
    for i in range(4): a = np.linspace(0, pi, 40); R = 230 - i * 48; c = [(cx + R * np.cos(q), base + 60 - .55 * R * np.sin(q)) for q in a]; fp(im, c, ('8d2430', 'e9dfc6', 'c79a4a', '8d2430')[i]); pl(im, c, g, 8, True)
    for i in range(3): pl(im, [(cx - 200 + i * 30, base + 84 + i * 26), (cx + 200 - i * 30, base + 84 + i * 26)], g, 9)
    im = small(im, 256, 896); yy, xx = np.mgrid[0:896, 0:256]; return im * (1 + .035 * np.sin(yy * pi / 1.5) + .05 * (cv2.resize(fbm(251, 3, 40, 2), (256, 896)) - .5))[..., None]
save('silk_deco_c', silk(), 86)
def score():
    """two pages of made-up music"""
    w, h = 1536, 1088; im = canvas(w, h, 'efe6cf'); ink = '2a2320'; r = np.random.default_rng(261)
    for pg in (0, 1):
        x0, x1 = pg * w // 2 + 70, (pg + 1) * w // 2 - 70
        if pg == 0: [pl(im, [(x0 + 190 + k, 62 + j * 18), (x1 - 190 - k, 62 + j * 18)], ink, 9 if j == 0 else 4) for j, k in ((0, 0), (1, 70))]
        for sy in range(5):
            top = 140 + sy * 178
            for b in (0, 78):
                for l in range(5): pl(im, [(x0, top + b + l * 11), (x1, top + b + l * 11)], '5a4f45', 2)
                pl(im, [(x0 + 22 + 9 * np.sin(q * 5) * (1 - q / 3), top + b - 8 + q * 22) for q in np.linspace(0, 2.8, 30)], ink, 4); xs = np.linspace(x0 + 70, x1 - 22, 14); q = 4 + np.cumsum(r.integers(-2, 3, 14)); q = np.clip(q, 0, 9)
                for i in range(0, 14, 2):
                    ys = [top + b + 44 - q[i + k] * 5.5 for k in (0, 1)]; up = -34 if np.mean(q[i:i + 2]) < 5 else 34; tip = (min if up < 0 else max)(ys) + up
                    for k in (0, 1): cv2.ellipse(im, (int(xs[i + k]), int(ys[k])), (8, 6), -20, 0, 360, tuple(float(v) for v in H(ink)), -1, cv2.LINE_AA); e = xs[i + k] + (7 if up < 0 else -7); pl(im, [(e, ys[k]), (e, tip)], ink, 3)
                    if r.random() < .6: d = 7 if up < 0 else -7; pl(im, [(xs[i] + d, tip), (xs[i + 1] + d, tip)], ink, 8)
            [pl(im, [(q, top), (q, top + 122)], ink, 3) for q in np.linspace(x0, x1, 5)]
    im = small(im, 768, 544); xx = np.linspace(0, 1, 768)[None, :, None]; return im * (1 - .22 * np.exp(-((xx - .5) / .025) ** 2)) * (.97 + .06 * cv2.resize(fbm(262, 3, 3, 3), (768, 544)))[..., None]
save('score_c', score(), 68)
def labels():
    """four luggage labels of places that do not exist: sun and palm, steamer, mountains, moon over a harbour; one in each quarter"""
    q = 768; A = [canvas(q, q, 'e6d9b8') for _ in range(4)]; bg = ('d9772f', '1f5f68', '2f5a7a', '1d2747'); a = np.linspace(0, 2 * pi, 80, endpoint=False)
    for im, b in zip(A, bg): fp(im, [(34, 34), (q - 34, 34), (q - 34, q - 34), (34, q - 34)], b)
    im = A[0]; [fp(im, [(384, 470), (384 + 900 * np.cos(k), 470 - 900 * np.sin(k)), (384 + 900 * np.cos(k + .12), 470 - 900 * np.sin(k + .12))], 'e9a04a') for k in np.arange(0, pi, .24)]; dot(im, (384, 470), 150, 'f3dc9a'); fp(im, [(34, 470), (734, 470), (734, 734), (34, 734)], '1f6a6a'); [pl(im, [(60 + 40 * i, 520 + 46 * i), (700 - 50 * i, 520 + 46 * i)], '7fb8a6', 12) for i in range(4)]
    pl(im, [(230 + 50 * np.sin(v * 1.6), 660 - 470 * v) for v in np.linspace(0, 1, 20)], '3a1d12', 30)
    for k in (-2.9, -2.3, -1.5, -.8, -.2, .4): fp(im, [(280 + 200 * v * np.cos(k), 190 + 170 * v * np.sin(k) + 130 * v * v + s_ * 24 * np.sin(pi * v)) for s_ in (1, -1) for v in (np.linspace(0, 1, 14) if s_ > 0 else np.linspace(1, 0, 14))], '17382a')
    im = A[1]; fp(im, [(34, 34), (734, 34), (734, 500), (34, 500)], 'e8c98a'); fp(im, [(110, 400), (680, 340), (610, 540), (170, 540)], '3a1418'); fp(im, [(200, 330), (560, 292), (560, 350), (200, 388)], 'f2ead6')
    for i in range(3): fp(im, [(260 + i * 100, 170 - 8 * i), (320 + i * 100, 164 - 8 * i), (312 + i * 100, 312 - 8 * i), (262 + i * 100, 318 - 8 * i)], 'b23a2a'); fp(im, [(260 + i * 100, 170 - 8 * i), (320 + i * 100, 164 - 8 * i), (318 + i * 100, 196 - 8 * i), (261 + i * 100, 202 - 8 * i)], '2a1a1a')
    [dot(im, (225 + i * 40, 420 - i * 4), 9, 'f3dc9a') for i in range(9)]; [pl(im, [(v, 560 + i * 48 + 10 * np.sin(v / 40 + i)) for v in range(50, 730, 12)], 'a9d0c4', 13) for i in range(4)]
    im = A[2]; dot(im, (550, 190), 70, 'f3dc9a'); fp(im, [(34, 600), (270, 190), (430, 480), (520, 330), (734, 600), (734, 734), (34, 734)], '20384e'); fp(im, [(270, 190), (345, 330), (290, 310), (250, 350), (190, 330)], 'f4efe0'); fp(im, [(520, 330), (580, 405), (520, 395), (480, 400)], 'f4efe0'); fp(im, [(34, 600), (734, 560), (734, 734), (34, 734)], '6d8a3e'); [fp(im, [(90 + i * 92, 660), (124 + i * 92, 540), (158 + i * 92, 660)], '26462c') for i in range(7)]
    im = A[3]; dot(im, (270, 240), 110, 'f3e6b8'); dot(im, (315, 215), 95, '1d2747'); [dot(im, p, 7, 'f3e6b8') for p in ((520, 130), (610, 250), (450, 260), (120, 120), (640, 110))]
    for i, (w_, h_) in enumerate(((90, 150), (70, 230), (100, 120), (80, 190), (110, 140), (90, 210), (80, 120))): X0 = 40 + i * 98; fp(im, [(X0, 560 - h_), (X0 + w_, 560 - h_), (X0 + w_, 560), (X0, 560)], '34508a'); [dot(im, (X0 + 26 + 34 * u, 590 - h_ + 40 * v), 7, 'f0b85a') for u in (0, 1) for v in range(2)]
    fp(im, [(34, 560), (734, 560), (734, 734), (34, 734)], '122040'); [pl(im, [(190 + 20 * i, 590 + 34 * i), (350 - 20 * i, 590 + 34 * i)], 'f3e6b8', 9) for i in range(4)]
    m_ = np.ones((q, q), bool); m_[34:q - 34, 34:q - 34] = False
    for i, im in enumerate(A): im[m_] = H('e6d9b8'); c = ('7d1a24', 'c79a4a', 'a5381f', 'c79a4a')[i]; pl(im, [(34, 34), (q - 34, 34), (q - 34, q - 34), (34, q - 34)], c, 14, True)
    im = np.concatenate([np.concatenate(A[:2], 1), np.concatenate(A[2:], 1)]); im = small(im, 512, 512); w = ss(.70, .78, fbm(271, 26, 26, 3)); return mix(im, H('c9b489'), w * .6) * (.9 + .2 * fbm(272, 4, 4, 4))[..., None]
save('labels_c', labels(), 82)
