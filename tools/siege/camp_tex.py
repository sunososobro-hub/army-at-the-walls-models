"""Pictures for the camp things: tent, war drum, millstone, and one repeating roof tile sheet. All painted here (CC0); the roof sheet starts
<<<<<<< HEAD
from the owner's styles/three-kingdoms-realistic/tex/roof_tile_base.jpg (CC0).
  python3 tools/siege/camp_tex.py [tent war_drum millstone roof_tile]      writes games/army-at-the-walls/mods/tex/<name>.webp, 1024 x 1024
v = 0 is the top row (glTF, flipY = false). tools/siege/camp.py holds the matching layouts."""
import math, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'games/army-at-the-walls/mods/tex')
=======
from the owner's styles/three-kingdoms/realistic/characters/tex/roof_tile_base.jpg (CC0).
  python3 tools/siege/camp_tex.py [tent war_drum millstone roof_tile]      writes styles/three-kingdoms/lowpoly/tex/<name>.webp, 1024 x 1024
v = 0 is the top row (glTF, flipY = false). tools/siege/camp.py holds the matching layouts."""
import math, os, sys
import where
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = where.TEX
>>>>>>> origin/main
N = 1024
hexc = lambda c: np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def field(rng, h, w, fy, fx, wrap=False):
    """smooth noise 0..1 with about fy x fx blobs; wrap: the left edge meets the right (and top the bottom when wrap is 2)"""
    fy, fx = max(1, int(round(fy))), max(1, int(round(fx))); g = rng.random((fy + 1, fx + 1))
    if wrap: g[:, -1] = g[:, 0]
    if wrap == 2: g[-1] = g[0]
    y, x = np.mgrid[0:h, 0:w]; y = y / h * fy; x = x / w * fx; i, j = y.astype(int), x.astype(int); s = lambda t: t * t * (3 - 2 * t); a, b = s(y - i), s(x - j)
    return (g[i, j] * (1 - b) + g[i, j + 1] * b) * (1 - a) + (g[i + 1, j] * (1 - b) + g[i + 1, j + 1] * b) * a
def fbm(rng, h, w, fy, fx, n=4, wrap=False): return sum(field(rng, h, w, fy * 2 ** i, fx * 2 ** i, wrap) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def tint(img, mask, colour, k=1.0): m = np.clip(mask * k, 0, 1)[..., None]; img[:] = img * (1 - m) + hexc(colour) * m
def light(img, H, k):
    """bake the relief of height map H (pixels) as if lit from the upper left"""
    gy, gx = np.gradient(H); img *= np.clip(1 + k * (-gy * .8 - gx * .5) * -1, .35, 1.6)[..., None]
def save(img, name):
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, name + '.webp'); Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).save(p, quality=86, method=6); print(name, os.path.getsize(p) // 1024, 'KB')

# ---- tent: rows (top..bottom) roof 0-560, valance 568-640, wall 648-960, swatches 968-1024. Across: four of the eight panels
def cloth(rng, h, w, base):
    y, x = np.mgrid[0:h, 0:w]; img = np.ones((h, w, 3)) * hexc(base)
    img *= (.93 + .14 * fbm(rng, h, w, h / 90, w / 90, 4, True))[..., None]
    weave = (rng.random((h, w)) - .5) * .5 + (field(rng, h, w, h / 2, w / 60, True) - .5) * .55 + (field(rng, h, w, h / 60, w / 2, True) - .5) * .55; return img * (1 + .13 * weave)[..., None]
def tent():
    rng = np.random.default_rng(38); img = np.ones((N, N, 3)) * hexc('#8d8067')
    def panels(y0, y1, base, per, roof):
        h = y1 - y0; A = cloth(rng, h, N, base); H = np.zeros((h, N)); y, x = np.mgrid[0:h, 0:N]; w = N // (4 * per)
        for k in range(4 * per):                              # each width of cloth was woven and bleached on its own
            A[:, k * w:(k + 1) * w] *= 1 + rng.uniform(-.075, .06); A[:, k * w:(k + 1) * w] *= 1 + np.array([1, 0, -1.2]) * rng.uniform(-.018, .035)
        for k in range(4 * per + 1):                          # seams: a lapped fold, its shadow, and stitches
            major = k % per == 0; c = k * w + (2.5 * np.sin(y[:, 0] / h * 7 + k) if not major else 0 * y[:, 0]); d = ((x - c[:, None] + N / 2) % N) - N / 2; b = 5.5 if major else 3.2
            H += (step(-b - 1.5, -b, d) - step(b, b + 1.5, d)) * (1.6 if major else 1.0); A *= (1 - (.34 if major else .27) * np.exp(-((d - b - 2) / 2.0) ** 2))[..., None]
            for off in ((-b + 1.8, b - 1.8) if major else (0,)): A *= (1 - .42 * (np.abs(d - off) < .9) * ((y + 3 * k) % 9 < 5))[..., None]
        tension = np.zeros((h, N))                            # folds that run out from the poles
        for k in range(5):
            d = ((x - k * N / 4 + N / 2) % N) - N / 2; q = h - y if roof else y; r = np.hypot(d, q + 1); th = np.arctan2(d, q + 1); tension += np.sin(th * 17 + k * 2 + 1.5 * np.sin(r / 60)) * np.exp(-r / 105) * step(3, 30, r)
        H += tension * 2.6 + 5 * fbm(rng, h, N, h / 120, 9, 2, True); return A, H
    def stains(A, y0, streak, soot, mud):
        h = A.shape[0]; y, x = np.mgrid[0:h, 0:N]
        for _ in range(streak):                               # rain runs
            cx, t0, L, w = rng.uniform(0, N), rng.uniform(0, h * .55), rng.uniform(.25, .8) * h, rng.uniform(4, 17); d = ((x - cx - 5 * np.sin(y / 60 + cx) + N / 2) % N) - N / 2; m = np.exp(-(d / w) ** 2) * step(t0, t0 + 25, y) * (1 - step(t0 + L * .5, t0 + L, y)); tint(A, m, '#6f5f46', rng.uniform(.10, .30))
        for _ in range(9):                                    # dried water marks: a darker rim round a pale middle
            cx, cy, r = rng.uniform(0, N), rng.uniform(.1 * h, h), rng.uniform(22, 70); d = np.hypot(((x - cx + N / 2) % N) - N / 2, (y - cy) * 1.2) + 26 * (fbm(rng, h, N, 14, 24, 3, True) - .5); tint(A, np.exp(-((d - r) / 3.2) ** 2), '#6b5638', .30); tint(A, 1 - step(r - 8, r, d), '#8f7a57', .13)
        if soot: tint(A, step(.62, 0, y / h + .30 * (fbm(rng, h, N, 5, 18, 4, True) - .5)) ** 1.6, '#2f2a24', .72)
        if mud: s = y / h + .42 * (fbm(rng, h, N, 7, 34, 4, True) - .5); tint(A, step(.52, .98, s), '#7a5c3a', .74); tint(A, (field(rng, h, N, h / 5, N / 5, True) > .86) * step(.35, .8, y / h), '#6e5234', .6)
    def patch(A, H, cx, cy, w, h2, a, c):
        h = A.shape[0]; y, x = np.mgrid[0:h, 0:N]; ca, sa = math.cos(a), math.sin(a); X, Y = (x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca; d = np.maximum(np.abs(X) - w, np.abs(Y) - h2); m = d < 0; k = A.mean(-1, keepdims=True) / .7
        A[m] = (hexc(c) * k)[m]; A *= (1 - .45 * np.exp(-((d - 1.5) / 2) ** 2))[..., None]; st = (np.abs(d + 5) < 1.2) & (((X + Y) % 11) < 6); A[st] *= .5; H += 1.4 * m
    A, H = panels(0, 560, '#c4b592', 3, True); patch(A, H, 330, 395, 34, 26, .12, '#a8926a'); patch(A, H, 842, 300, 24, 32, -.2, '#b9ae98'); patch(A, H, 610, 480, 28, 20, .05, '#9c8a69'); stains(A, 0, 46, True, False); light(A, H, .10); img[0:560] = A
    y = np.arange(560)[:, None]; img[0:560] *= (1 - .20 * step(500, 560, y))[..., None]
    A, H = panels(568, 640, '#b5a27a', 3, False); yy, xx = np.mgrid[0:72, 0:N]; tint(A, (np.abs(yy - 12) < 4) | (np.abs(yy - 60) < 5), '#5e2c20', .75); stains(A, 0, 26, False, False); light(A, H, .08); img[568:640] = A
    A, H = panels(648, 960, '#bbaa85', 3, False); patch(A, H, 455, 150, 26, 34, -.08, '#94825f'); patch(A, H, 890, 190, 36, 24, .1, '#ad9c7e'); stains(A, 0, 34, False, True); light(A, H, .10); y = np.arange(312)[:, None]; A *= (1 - .42 * (1 - step(0, 60, y)))[..., None]; img[648:960] = A
    y, x = np.mgrid[0:56, 0:N]; S = np.ones((56, N, 3)); S[:, :340] = hexc('#c9b88f') * (.72 + .5 * (((x[:, :340] + y[:, :340] * 1.0) % 14) / 14))[..., None]      # rope
    S[:, 340:680] = hexc('#5f4a34') * (.75 + .5 * fbm(rng, 56, 340, 22, 5, 3))[..., None]; S[:, 680:] = hexc('#1d1813'); img[968:1024] = S; save(img, 'tent')

# ---- war drum: staves 0-430 (whole way round), hide turned over the edge 436-506, two skins (circles, centre 256/768,768 radius 246), iron and brass between them
def war_drum():
    rng = np.random.default_rng(12); img = np.ones((N, N, 3)) * hexc('#3a2a20'); h = 430; y, x = np.mgrid[0:h, 0:N]
    A = np.ones((h, N, 3)) * hexc('#6b2116'); H = np.zeros((h, N)); w = N / 14; v = y / h
    grain = fbm(rng, h, N, 4, 150, 3, True); A *= (.80 + .42 * grain)[..., None]
    for k in range(14): s = (x >= k * w) & (x < (k + 1) * w); A[s] *= 1 + rng.uniform(-.13, .10)
    band = (np.abs(v - .17) < .055) | (np.abs(v - .83) < .055); tint(A, band, '#17110e', .94)                       # black lacquer bands
    for c in (.17, .83): tint(A, np.abs(np.abs(v - c) - .047) < .0065, '#b78a3c', .9)
    P = N / 28; u = ((x % P) / P - .5); 
    for c in (.17, .83): q = (v - c) / .036; tint(A, (np.abs(np.abs(u * 2) + np.abs(q) - .78) < .17) & (np.abs(q) < 1), '#b0532a', .95); tint(A, (np.abs(u * 2) + np.abs(q)) < .24, '#c39a4a', .95)
    Pc = N / 7; X = ((x % Pc) / Pc - .5) * 2; Y = (v - .5) / .20                                                    # cloud scrolls on the belly
    for s in (-1, 1):
        dx, dy = X * s - .42, Y * s + .10; r = np.hypot(dx, dy * .8); th = np.arctan2(dy * .8, dx); sp = np.abs(((r - .062 * (th + math.pi) / 1.0 + .39 / 2) % .39) - .39 / 2); tint(A, (sp < .058) & (r < .56), '#1b120d', .9)
        tint(A, np.abs(Y * s - .98 * np.sin((X * .5 + .5) * math.pi) * .75) < .085, '#1b120d', .9)
    for k in range(14): d = np.abs(((x - k * w + N / 2) % N) - N / 2); A *= (1 - .72 * np.exp(-(d / 1.8) ** 2))[..., None]; H -= 2 * np.exp(-(d / 4) ** 2)
    bare = fbm(rng, h, N, 9, 54, 5, True); near = np.exp(-(((x + w / 2) % w - w / 2) / 7) ** 2); m = step(.66, .72, bare + .13 * near + .10 * np.exp(-((v - .5) / .22) ** 2)); tint(A, m, '#8a6742', .85); A *= (1 - .25 * m * (1 - grain))[..., None]; H -= 1.5 * m      # lacquer worn to the wood
    for _ in range(70): cx, cy, L, a = rng.uniform(0, N), rng.uniform(0, h), rng.uniform(8, 44), rng.normal(0, .5); d = np.abs((y - cy) - math.tan(a) * (x - cx)); tint(A, (d < .9) & (np.abs(x - cx) < L), '#a78a64', .5)
    tint(A, fbm(rng, h, N, 6, 14, 4, True), '#6d5a45', .28); light(A, H, .16); A *= (1 - .45 * step(.90, 1, np.abs(v - .5) * 2))[..., None]; img[:h] = A
    y, x = np.mgrid[0:70, 0:N]; A = np.ones((70, N, 3)) * hexc('#a58b63'); A *= (.72 + .5 * fbm(rng, 70, N, 3, 60, 4, True))[..., None]; tint(A, step(40, 70, y), '#4a3826', .55); img[436:506] = A
    for cx, seed in ((256, 1), (768, 2)):                     # the skins: beaten pale in the middle, greasy ring, hide veins, hair left near the edge
        r2 = np.random.default_rng(seed); s = 512; y, x = np.mgrid[0:s, 0:s]; dx, dy = x - 256, y - 256; r = np.hypot(dx, dy) / 246; A = np.ones((s, s, 3)) * hexc('#b99c6c'); n1 = fbm(r2, s, s, 5, 5, 5); A *= (.76 + .46 * n1)[..., None]
        ox, oy = r2.uniform(-22, 22, 2); q = np.hypot(dx - ox, dy - oy) / 246 + .22 * (fbm(r2, s, s, 6, 6, 4) - .5); tint(A, step(.52, .10, q), '#dcc9a0', .62); tint(A, np.exp(-((q - .50) / .13) ** 2), '#6f4e2c', .42)
        vein = np.abs(fbm(r2, s, s, 7, 7, 3) - .5); tint(A, (vein < .008) * step(.2, .6, r), '#7d5c38', .55)
        th = np.arctan2(dy, dx); hair = field(r2, s, s, 170, 170); tint(A, step(.76, .98, r + .13 * (fbm(r2, s, s, 9, 9, 3) - .5)) * (.45 + .55 * hair), '#453020', .85)
        for _ in range(26): a0, rr = r2.uniform(0, 6.28), r2.uniform(.05, .42); px, py = 256 + math.cos(a0) * rr * 246, 256 + math.sin(a0) * rr * 246; d = np.hypot(x - px, (y - py)); tint(A, np.exp(-(d / r2.uniform(5, 12)) ** 2), '#8a6840', .28)   # stick marks
        tint(A, np.abs(r - .70) < .006, '#5a2015', .7); tint(A, np.abs(r - .735) < .012, '#5a2015', .75); m = r < 1.03; T = img[512:1024, cx - 256:cx + 256]; T[m] = A[m]
    y, x = np.mgrid[0:60, 0:60]; q = np.hypot(x - 30, y - 30) / 30; img[512:572, 482:542] = hexc('#8a6a34') * np.clip(1.35 - .9 * np.hypot(x - 24, y - 22)[..., None] / 30, .3, 1.4)     # one brass nail head
    I = np.ones((60, 60, 3)) * hexc('#4a4642'); tint(I, fbm(rng, 60, 60, 6, 6, 3) > .52, '#6b3f24', .7); img[964:1024, 482:542] = I; save(img, 'war_drum')

# ---- millstone: two faces (centres 256/768,256 radius 246), rim 520-900 (a quarter of the way round, meets itself), hole 908-1024
def stone(rng, h, w, wrap=False):
    A = np.ones((h, w, 3)) * hexc('#8b857a'); A *= (.80 + .40 * fbm(rng, h, w, h / 110, w / 110, 5, wrap))[..., None]; g = rng.random((h, w)); g = gaussian_filter(g, .7); g = (g - g.mean()) / g.std()
    tint(A, g > 1.25, '#3f3b37', .55); tint(A, g < -1.35, '#c9c3b6', .55); tint(A, field(rng, h, w, h / 7, w / 7, wrap) > .87, '#a2745a', .22); return A
def strokes(rng, H, A, pts, ang, L, k=2.6):
    """short pick marks: a dark pit with a pale bruised lip"""
    h, w = H.shape
    for (cx, cy), a in zip(pts, ang):
        l = rng.uniform(.6, 1.2) * L; x0, x1, y0, y1 = int(max(0, cx - l - 4)), int(min(w, cx + l + 5)), int(max(0, cy - l - 4)), int(min(h, cy + l + 5))
        if x1 <= x0 or y1 <= y0: continue
        y, x = np.mgrid[y0:y1, x0:x1]; X, Y = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a); e = step(l, l * .55, np.abs(X)); m = np.exp(-(Y / 1.5) ** 2) * e; H[y0:y1, x0:x1] -= k * m; A[y0:y1, x0:x1] *= (1 - .38 * m)[..., None]; q = np.exp(-((Y - 2.8) / 1.2) ** 2) * e; A[y0:y1, x0:x1] *= (1 + .22 * q)[..., None]
def millstone():
    rng = np.random.default_rng(7); img = np.ones((N, N, 3)) * hexc('#8b857a')
    for cx in (256, 768):
        s = 512; A = stone(rng, s, s); H = 3 * fbm(rng, s, s, 12, 12, 4); y, x = np.mgrid[0:s, 0:s]; dx, dy = x - 256., y - 256.; r = np.hypot(dx, dy) / 246; th = np.arctan2(dx, dy)
        pts, ang = [], []                                     # dressing between the grooves: rows of pick marks at a slant to the radius
        for sec in range(10):
            for ring in np.arange(.36, .88, .052):
                n = max(2, int(ring * 9)); 
                for j in range(n): t = (sec + (j + .7) / (n + .4)) * 2 * math.pi / 10; q = ring + rng.normal(0, .008); pts.append((256 + math.sin(t) * q * 246, 256 + math.cos(t) * q * 246)); ang.append(math.pi / 2 - (sec + .5) * 2 * math.pi / 10 + .5 + rng.normal(0, .09))
        strokes(rng, H, A, pts, ang, 9)
        d = np.abs(((th / (2 * math.pi) * 10 + .5) % 1) - .5) / 10 * 2 * math.pi * r * 246; g = step(9, 3, d) * (r > .32) * (r < .95); tint(A, g, '#4b4032', .62)      # chaff and dirt in the grooves
        tint(A, np.exp(-((r - .335) / .035) ** 2), '#4b4032', .5); tint(A, step(.86, .98, r + .1 * (fbm(rng, s, s, 14, 14, 3) - .5)), '#b9b2a3', .5); tint(A, step(.20, .12, r), '#3a332a', .8); tint(A, fbm(rng, s, s, 4, 4, 4) > .57, '#6f6350', .28); light(A, H, .30); m = r < 1.03; img[0:512, cx - 256:cx + 256][m] = A[m]
    h = 380; A = stone(rng, h, N, True); H = 5 * fbm(rng, h, N, 9, 24, 4, True); pts = [(rng.uniform(0, N), rng.uniform(26, h - 26)) for _ in range(430)]; strokes(rng, H, A, pts, [1.05 + .5 * math.sin(p[0] / N * 2 * math.pi) + rng.normal(0, .22) for p in pts], 13, 2.6)
    y, x = np.mgrid[0:h, 0:N]; tint(A, step(.72, 1, np.abs(y / h - .5) * 2 + .3 * (fbm(rng, h, N, 5, 40, 3, True) - .5)), '#bdb6a7', .55); tint(A, step(.55, .70, fbm(rng, h, N, 3, 8, 4, True)), '#5f5747', .42); tint(A, np.exp(-((y - h / 2) / 44) ** 2) * (.5 + .5 * fbm(rng, h, N, 3, 14, 3, True)), '#5d4f3b', .5)      # dark belt where the hanging rope rubs
    light(A, H, .22); img[520:900] = A; img[900:1024] = hexc('#2a251f'); save(img, 'millstone')

# ---- roof tiles: same 12 x 12 rows as the owner's sheet, so it drops in at the same repeat; every tile gets its own tone, some are mossy, some newer
def roof_tile():
<<<<<<< HEAD
    rng = np.random.default_rng(5); im = np.asarray(Image.open(os.path.join(ROOT, 'styles/three-kingdoms-realistic/tex/roof_tile_base.jpg')).convert('RGB').resize((N, N))) / 255.; A = im.copy(); y, x = np.mgrid[0:N, 0:N]; P = N / 12
=======
    rng = np.random.default_rng(5); im = np.asarray(Image.open(os.path.join(ROOT, 'styles/three-kingdoms/realistic/characters/tex/roof_tile_base.jpg')).convert('RGB').resize((N, N))) / 255.; A = im.copy(); y, x = np.mgrid[0:N, 0:N]; P = N / 12
>>>>>>> origin/main
    rib = np.abs(((x / P + .5) % 1) - .5) < .245; cx = np.where(rib, np.floor(x / P + .5) % 12, np.floor(x / P)).astype(int)
    row = np.where(rib, np.floor(y / P) % 12, 12 + np.floor(y / P * 2) % 24).astype(int); T = rng.normal(1, .11, (12, 36)); W = rng.normal(0, .018, (12, 36)); new = rng.random((12, 36)) < .06; T[new] *= 1.18; old = rng.random((12, 36)) < .10; T[old] *= .74
    t, w = np.clip(T, .5, 1.6)[cx, row], W[cx, row]; A *= t[..., None]; A *= 1 + w[..., None] * np.array([1, .1, -1.1])
    lum = im.mean(-1); n = fbm(rng, N, N, 11, 11, 4, 2); fine = field(rng, N, N, 200, 200, 2); pan = np.where(rib, .0, .10); m = step(.63, .76, n + pan + .10 * (fine - .5) - .12 * (lum - .33)); g = hexc('#4a4d33') * (.55 + .9 * lum[..., None] / .33 * .5 + .25 * (fine[..., None] - .5)); A = A * (1 - .7 * m[..., None]) + g * .7 * m[..., None]
    lich = (fbm(rng, N, N, 26, 26, 3, 2) > .74) & rib; tint(A, gaussian_filter(lich.astype(float), 1, mode='wrap'), '#8f8f7c', .4); save(np.clip(A * 1.22, 0, 1), 'roof_tile')

if __name__ == '__main__':
    for n in sys.argv[1:] or ['tent', 'war_drum', 'millstone', 'roof_tile']: globals()[n]()
