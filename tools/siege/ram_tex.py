"""Full texture for the battering ram and the small cart wheel: timber, raw hide, iron, end grain, rope. Same cells as ram.py uses.
<<<<<<< HEAD
  python3 tools/siege/ram_tex.py      writes games/army-at-the-walls/mods/tex/siege_kit.webp (colour) and siege_kit_n.webp (relief), 1024 x 1024
It is multiplied by the vertex colours, so it is pale and nearly neutral. Timber starts from base/textures/surface/wood_planks_c.jpg (the owner's, CC0); the rest is painted here."""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates, zoom
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'games/army-at-the-walls/mods/tex')
=======
  python3 tools/siege/ram_tex.py      writes styles/three-kingdoms/lowpoly/tex/siege_kit.webp (colour) and siege_kit_n.webp (relief), 1024 x 1024
It is multiplied by the vertex colours, so it is pale and nearly neutral. Timber starts from base/textures/surface/wood_planks_c.jpg (the owner's, CC0); the rest is painted here."""
import os
import where
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates, zoom
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = where.TEX
>>>>>>> origin/main
N = 1024; rng = np.random.default_rng(35)                    # one cell, painted at twice the final size
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def field(h, w, fy, fx):
    """smooth noise 0..1 with about fy x fx blobs"""
    g = rng.random((int(fy) + 4, int(fx) + 4)); y, x = np.mgrid[0:h, 0:w]; r = map_coordinates(g, [y / h * fy + 1, x / w * fx + 1], order=3, mode='nearest'); return np.clip(r, 0, 1)
fbm = lambda h, w, fy, fx, n=4: sum(field(h, w, fy * 2 ** i, fx * 2 ** i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def line(img, pts, w, k):
    """darken img along a polyline; w: half width in pixels at the middle, tapering to both ends"""
    h, W = img.shape
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; t0, t1 = i / (len(pts) - 1), (i + 1) / (len(pts) - 1); y0, y1 = int(max(0, min(a[1], b[1]) - 6)), int(min(h, max(a[1], b[1]) + 7)); x0, x1 = int(max(0, min(a[0], b[0]) - 6)), int(min(W, max(a[0], b[0]) + 7))
        if y1 <= y0 or x1 <= x0: continue
        y, x = np.mgrid[y0:y1, x0:x1]; d = np.array([b[0] - a[0], b[1] - a[1]]); q = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1); r = np.hypot(x - a[0] - q * d[0], y - a[1] - q * d[1]); t = t0 + (t1 - t0) * q
        img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], k * np.clip(1.2 - r / (w * np.sqrt(np.clip(4 * t * (1 - t), .02, 1))), 0, 1))

def wood():
    p = np.asarray(Image.open(os.path.join(ROOT, 'base/textures/surface/wood_planks_c.jpg')).convert('RGB').resize((N, N), Image.LANCZOS), float) / 255; L = p @ (.299, .587, .114); lo = blur(L, 40)
    H = 1 + (L - lo) / lo * 1.35; crack = np.zeros((N, N)); B = N / 10
    for b in range(10):                                      # drying cracks run with the grain
        for _ in range(4):
            y = rng.uniform(0, N * .8); l = rng.uniform(.12, .42) * N; x = (b + rng.uniform(.2, .8)) * B; n = 9; q = [(x + 1.5 * np.sin(i * 1.3 + b) + rng.normal(0, 1.2), y + l * i / n) for i in range(n + 1)]; line(crack, q, rng.uniform(1.4, 3.2), .9)
    x = np.arange(N) / B % 1; seam = 1 - .35 * step(.42, .5, abs(x - .5))[None]; grey = step(.4, .75, fbm(N, N, 3, 12)); worn = step(.62, .8, fbm(N, N, 10, 60, 3))
    c = (.74 * H + .1 * worn) * seam * (.86 + .28 * fbm(N, N, 5, 5)) * (1 - .82 * crack); tint = np.array([1.05, .985, .90]) * (1 - grey[..., None] * .8) + np.array([.985, 1, 1.0]) * grey[..., None] * .8
    return c[..., None] * tint, H * .9 - crack * 1.6

def hide(h, w):
    """one ox hide: blotches, creases, water runs and tide marks, scraped patches, frayed dark rim"""
    big = fbm(h, w, 2.5, 4); mid = fbm(h, w, 9, 15); fine = fbm(h, w, 70, 110, 2); y, x = np.mgrid[0:h, 0:w]; u, v = x / w, y / h; c = .80 + .30 * (big - .5) + .20 * (mid - .5) + .12 * (fine - .5); cr = np.zeros((h, w))
    for _ in range(26):                                      # creases
        a = rng.uniform(0, 3.14); l = rng.uniform(.06, .3) * w; p = np.array([rng.uniform(0, w), rng.uniform(0, h)]); q = [p]
        for i in range(8): a += rng.normal(0, .28); q.append(q[-1] + l / 8 * np.array([np.cos(a), np.sin(a)]))
        line(cr, q, rng.uniform(1, 2), rng.uniform(.3, .8))
    c -= .16 * cr; wet = fbm(h, w, 2, 5, 5); tide = step(.49, .56, wet); c -= .09 * tide; c -= .07 * np.exp(-((wet - .515) / .012) ** 2)          # stain with a darker line where it dried
    run = step(.55, .8, fbm(h, w, 1.2, 26, 3)); c -= .10 * run * step(.0, .5, field(h, w, 2, 4)); scr = step(.60, .74, fbm(h, w, 5, 40, 3)) * step(.45, .7, field(h, w, 3, 4)); c += .10 * scr
    e = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) + 16 * (fbm(h, w, 14, 22, 3) - .5) * 2; rim = 1 - step(2, 26, e); c *= 1 - .42 * rim; c += .10 * np.exp(-((e - 26) / 7) ** 2)
    for _ in range(2):                                       # small old punctures, stretched by the weather
        px, py, r = rng.uniform(.1, .9) * w, rng.uniform(.1, .9) * h, rng.uniform(2.5, 5); d = np.hypot((x - px) / 1.3, y - py) / r; c = c * (1 - .85 * (1 - step(.8, 1.3, d))) + .12 * np.exp(-((d - 1.8) / .5) ** 2)
    warm = (fbm(h, w, 4, 6) - .5)[..., None]; col = np.array([1.045, .985, .885]) + warm * np.array([.10, 0, -.16]) - tide[..., None] * np.array([0, .02, .05])
    return c[..., None] * col, big * 1.5 + mid * .8 + fine * .15 - cr * .5

def hides():
    C, H = np.zeros((N, N, 3)), np.zeros((N, N)); rows = [(0, .29), (.29, .67), (.67, 1)]      # v from the bottom; the cuts lie between the bands of ram.hide_uv
    for a, b in rows:
        y0, y1 = round(N * (1 - b)), round(N * (1 - a))
        for k in (0, 1): c, h = hide(y1 - y0, N // 2); C[y0:y1, k * N // 2:(k + 1) * N // 2] = c; H[y0:y1, k * N // 2:(k + 1) * N // 2] = h
    return C, H

def iron():
    w = round(N * .73); C, H = np.zeros((N, N, 3)), np.zeros((N, N)); y, x = np.mgrid[0:N, 0:w]; ham = np.full((N, w), 9.)
    for _ in range(420):                                     # shallow hammer marks
        px, py, r = rng.uniform(0, w), rng.uniform(0, N), rng.uniform(16, 40); a, b, c, d = [int(q) for q in (max(0, py - r), min(N, py + r), max(0, px - r), min(w, px + r))]; ham[a:b, c:d] = np.minimum(ham[a:b, c:d], np.hypot(x[a:b, c:d] - px, y[a:b, c:d] - py) / r)
    ham = 1 - np.clip(ham, 0, 1) ** 2; c = .78 - .07 * ham + .16 * (fbm(N, w, 40, 30) - .5); c += .13 * step(.7, .95, blur(ham, 1) * (ham < .3)); pit = step(.70, .92, fbm(N, w, 150, 110, 3)); c -= .20 * pit; c += .10 * (fbm(N, w, 9, 7, 5) - .5); r = .85 * step(.50, .70, .7 * fbm(N, w, 5, 4, 5) + .3 * fbm(N, w, 60, 44, 2))[..., None]
    scr = np.zeros((N, w))
    for _ in range(60): a = rng.uniform(0, 6.3); l = rng.uniform(12, 70); px, py = rng.uniform(0, w), rng.uniform(0, N); line(scr, [(px, py), (px + l * np.cos(a), py + l * np.sin(a))], 1.1, .7)
    base = (c + .22 * scr)[..., None] * np.array([.99, 1, 1.02]); C[:, :w] = base * (1 - r) + r * ((c - .02 + .1 * fbm(N, w, 50, 36, 2))[..., None] * np.array([1.22, .92, .70])); H[:, :w] = -ham * .9 - pit * .5 + r[..., 0] * .5 * fbm(N, w, 90, 60, 2) - scr * .3
    x0 = w; e = N - w; h1 = round(N * .315); y, x = np.mgrid[0:h1, 0:e]; cx, cy = e * .54, h1 * .5; d = np.hypot(x - cx, y - cy) + 7 * fbm(h1, e, 3, 3); a = np.arctan2(y - cy, x - cx)      # end grain: rings and star cracks
    ring = .5 + .5 * np.sin(d / 2.4); g = .80 + .13 * ring - .10 * fbm(h1, e, 12, 12); s = np.zeros((h1, e))
    for k in range(9): q = k * .7 + rng.normal(0, .15); l = rng.uniform(.3, .85) * e * .5; line(s, [(cx + np.cos(q) * t * l + rng.normal(0, 1), cy + np.sin(q) * t * l + rng.normal(0, 1)) for t in np.linspace(.05, 1, 6)], 2.4, .85)
    C[:h1, x0:] = (g * (1 - .8 * s))[..., None] * np.array([1.05, .98, .87]); H[:h1, x0:] = ring * .3 - s * 1.5
    h2 = N - h1; y, x = np.mgrid[0:h2, 0:e]; ph = (x / (e * .915) * 2 + y / (h2 * .955) * 6) % 1; r = np.sin(ph * np.pi) ** .6; f = .5 + .5 * np.sin((x / e * 40 - y / h2 * 50) + 3 * fbm(h2, e, 12, 6)); g = .44 + .46 * r + .10 * f * r + .10 * (fbm(h2, e, 40, 20, 2) - .5)      # three-strand rope, repeats up and round
    C[h1:, x0:] = g[..., None] * np.array([1.04, .99, .88]); H[h1:, x0:] = r * 2.2 + f * .25; return C, H

def main():
    C = np.full((2 * N, 2 * N, 3), .75); H = np.zeros((2 * N, 2 * N)); E = np.zeros((2 * N, 2 * N, 2)); n = np.zeros((2 * N, 2 * N, 3)); n[..., 2] = 1
    for (y, x), (c, h) in (((0, 0), wood()), ((0, N), hides()), ((N, N), iron())):
        i = round(N * .04); m = N - 2 * i; Z = lambda q: np.pad(zoom(q, (m / N, m / N) + (1,) * (q.ndim - 2), order=1), [(i, i), (i, i)] + [(0, 0)] * (q.ndim - 2), mode='edge')      # ram.py keeps 4% clear on every side of a cell
        C[y:y + N, x:x + N] = Z(c); h = blur(Z(h), 1.2); gy, gx = np.gradient(h); q = np.stack([-gx * 5, gy * 5, np.ones_like(h)], -1); n[y:y + N, x:x + N] = q / np.linalg.norm(q, axis=-1, keepdims=True)
    os.makedirs(OUT, exist_ok=True)
    for name, a, q in (('siege_kit', C, 86), ('siege_kit_n', n * .5 + .5, 88)):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((N, N), Image.LANCZOS); f = os.path.join(OUT, name + '.webp'); im.save(f, quality=q, method=6); print(name, im.size, os.path.getsize(f) // 1024, 'KB')

if __name__ == '__main__': main()
