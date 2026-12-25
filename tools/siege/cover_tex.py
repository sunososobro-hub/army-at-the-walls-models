<<<<<<< HEAD
"""Textures for the ditch bridge and the two arrow covers.  python3 tools/siege/cover_tex.py   writes into games/army-at-the-walls/mods/tex/
=======
"""Textures for the ditch bridge and the two arrow covers.  python3 tools/siege/cover_tex.py   writes into styles/three-kingdoms/lowpoly/tex/
>>>>>>> origin/main
bridge_kit.webp  1024 x 1024, read through TEXCOORD_1 of bridge_deck_23, bridge_rail_23 and screen, multiplied by the vertex colours: 7 whole planks (3.6 m each), rope, iron, end grain, mud, two hides
mantlet.webp     1024 x 1024, read through TEXCOORD_0 of mantlet, final colour (no vertex colours): front | back of the board wall, below them pole wood, rope, iron
v runs DOWN in both (flipY = false). The rectangles are in cover.py (KIT, SHIELD). Wood grain comes from base/textures/surface/wood_planks_c.jpg (the owner's, CC0); everything else is painted here."""
import os
<<<<<<< HEAD
=======
import where
>>>>>>> origin/main
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates
from cover import KIT, SHIELD, BOARDS, BOARD_HOLES, HIDE_HOLES
<<<<<<< HEAD
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'games/army-at-the-walls/mods/tex')
=======
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../..'); OUT = where.TEX
>>>>>>> origin/main
rng = np.random.default_rng(37); N = 1024
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (np.asarray(b) - a) * t[..., None]
def field(h, w, fy, fx):
    """smooth noise 0..1, about fy x fx blobs"""
    g = rng.random((int(fy) + 4, int(fx) + 4)); y, x = np.mgrid[0:h, 0:w]; return np.clip(map_coordinates(g, [y / h * fy + 1, x / w * fx + 1], order=3, mode='nearest'), 0, 1)
def fbm(h, w, fy, fx, n=4): return sum(field(h, w, fy * 2 ** i, fx * 2 ** i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def stroke(h, w, pts, r):
    """0..1 mask of a line that tapers at both ends; pts in (x, y) pixels"""
    y, x = np.mgrid[0:h, 0:w]; m = np.zeros((h, w)); n = len(pts) - 1
    for i in range(n):
        a, b = np.array(pts[i], float), np.array(pts[i + 1], float); d = b - a; q = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1); t = (i + q) / n
        m = np.maximum(m, np.clip(1.3 - np.hypot(x - a[0] - q * d[0], y - a[1] - q * d[1]) / (r * np.sqrt(np.clip(4 * t * (1 - t), .03, 1))), 0, 1))
    return m
PHOTO = np.asarray(Image.open(os.path.join(ROOT, 'base/textures/surface/wood_planks_c.jpg')).convert('RGB'), float) / 255
def board(k, L, W, contrast=1.45, flip=False):
    """photo plank k, grain along the first axis, L x W pixels, mean 1"""
    s = N / 10; p = PHOTO[:, round(k * s) + 5:round((k + 1) * s) - 4]
    if flip: p = p[::-1, ::-1]
    p = np.asarray(Image.fromarray((p * 255).astype(np.uint8)).resize((W, L), Image.LANCZOS), float) / 255; p = p / p.mean((0, 1)); lo = blur(p, (L / 10, W / 2, 0)); return np.clip(lo ** .8 * (1 + (p / lo - 1) * contrast), .15, 1.9)
def crack(c, n, r=(1, 2.2), reach=(.12, .5)):
    h, w = c.shape[:2]
    for _ in range(n):
        l = rng.uniform(*reach) * h; y = rng.choice([0, h - l, rng.uniform(0, h - l)]); x = rng.uniform(.15, .85) * w; q = [(x + rng.normal(0, w * .018) + w * .03 * np.sin(i * .9), y + l * i / 7) for i in range(8)]; m = stroke(h, w, q, rng.uniform(*r)); lit = np.roll(m, 2, 1); c = c * (1 + .28 * lit * (1 - m))[..., None] * (1 - .82 * m)[..., None]
    return c
def hole(c, x, y, r, stub=False, tall=2.2):
    """arrow hole in wood: dark pit, split along the grain (down the picture), pale torn rim; stub: the broken shaft is still in it"""
    h, w = c.shape[:2]; Y, X = np.mgrid[0:h, 0:w]; d = np.hypot(X - x, (Y - y) / 1.35) / r; s = stroke(h, w, [(x + .3 * r, y - r * tall * 1.6), (x, y), (x - .2 * r, y + r * tall * 1.9)], r * .32); rim = np.exp(-((d - 1.55) / .45) ** 2) * (.6 + .4 * np.sin(np.arctan2(Y - y, X - x) * 7))
    c = c * (1 + .55 * np.clip(rim, 0, 1))[..., None]; c = c * (1 - .9 * np.maximum(1 - step(.75, 1.15, d), .85 * s))[..., None]
    if stub: e = 1 - step(.5, .75, np.hypot(X - x, Y - y) / r); c = lerp(c, np.array([.62, .50, .34]) * (.8 + .4 * field(h, w, h / 3, w / 3))[..., None], e)
    return c

def bridge():
    C = np.full((N, N, 3), .75); H = 80
    for k in range(7):                                       # planks; x = across the bridge, -1.8 .. 1.8 m
        c = crack(board([0, 5, 2, 7, 3, 8, 4][k], N, H, flip=k % 2), 3).transpose(1, 0, 2) * .76; u = np.abs(np.linspace(-1.8, 1.8, N))[None] * np.ones((H, 1)); y = np.mgrid[0:H, 0:N][0]; e = np.minimum(y, H - 1 - y)
        n = fbm(H, N, 3, 40); fine = fbm(H, N, 14, 170, 3); tread = np.exp(-(u / .62) ** 2); c *= (1 + .16 * tread * (n - .2))[..., None]                                    # feet polish the middle
        rut = np.exp(-((u - .80) / .19) ** 2); mud = step(.40, .80, .60 * n + .34 * fine + .34 * rut + .10 * tread - .10)                                                       # wheel ruts and dried loess
        c = lerp(c, np.array([1.02, .90, .70]) * (.72 + .42 * fine)[..., None], .72 * mud); c *= (1 - .22 * (mud * (1 - mud) * 4))[..., None]                                    # darker line where the mud dried
        wet = step(.60, .74, fbm(H, N, 1.5, 9)); c *= (1 - .26 * wet)[..., None]; c *= (1 - .45 * (1 - step(0, 7, e + 5 * (fine - .5))))[..., None]; c *= (1 + .16 * np.exp(-((e - 9) / 3) ** 2))[..., None]
        c = c.transpose(1, 0, 2)
        for _ in range((1, 2, 0, 1, 2, 1, 0)[k]): c = hole(c, rng.uniform(.25, .75) * H, rng.uniform(.08, .92) * N, rng.uniform(3, 4.5), rng.random() < .4)
        x0, y0, x1, y1 = KIT['plank%d' % k]; C[y0:y1, x0:x1] = c.transpose(1, 0, 2)
    small(C, KIT); 
    for i, key in enumerate(('hide0', 'hide1')): x0, y0, x1, y1 = KIT[key]; C[y0:y1, x0:x1] = hide(y1 - y0, x1 - x0, i)
    return C
def small(C, R, tint=None):
    """rope, iron, end grain and mud strips"""
    t = tint or {k: (1, 1, 1) for k in ('rope', 'iron', 'end', 'mud')}; box = lambda k: (R[k][3] - R[k][1], R[k][2] - R[k][0])
    def put(k, v): x0, y0, x1, y1 = R[k]; C[y0:y1, x0:x1] = v * np.array(t[k])
    h, w = box('rope'); y, x = np.mgrid[0:h, 0:w]; r = np.sin(((x / 21 + y / h * 1.6) % 1) * np.pi) ** .6; put('rope', (.38 + .52 * r + .16 * (fbm(h, w, 8, 200, 2) - .5))[..., None] * (1.05, .99, .86))
    h, w = box('iron'); f = fbm(h, w, 5, 70); rust = step(.48, .68, fbm(h, w, 3, 36)); put('iron', lerp((.66 + .5 * (f - .5))[..., None] * np.array([.98, 1, 1.03]), (.62 + .5 * (f - .5))[..., None] * np.array([1.28, .95, .72]), .75 * rust))
    if 'end' in R:
        h, w = box('end'); y, x = np.mgrid[0:h, 0:w]; d = np.hypot(x - w / 2, (y + h * .8) * 2.2) + 5 * fbm(h, w, 2, 8); put('end', (.66 + .16 * np.sin(d / 2.6) - .3 * step(.7, .85, fbm(h, w, 2, 60, 2)))[..., None] * (1.06, .98, .84))
        h, w = box('mud'); put('mud', (.70 + .32 * fbm(h, w, 5, 40))[..., None] * (1.02, .97, .86))

def hide(h, w, k):
    """a raw ox hide, 2 m wide: 0 = hair left on, 1 = scraped; creases, water marks, darker backbone, arrow holes, frayed lower rim"""
    big, mid, fine = fbm(h, w, 2.5, 3), fbm(h, w, 9, 12), fbm(h, w, 90, 90, 2); y, x = np.mgrid[0:h, 0:w]; v = y / h; c = .78 + .34 * (big - .5) + .26 * (mid - .5)
    if k == 0: hair = field(h, w, 34, 230); c += .34 * (hair - .5) * (.6 + .8 * mid) - .16 * np.exp(-((x / w - .52 - .03 * np.sin(v * 5)) / .09) ** 2)
    else: c += .10 * (fine - .5) + .13 * step(.56, .72, fbm(h, w, 4, 46, 3)) * mid
    for _ in range(22):                                      # creases, mostly hanging down
        a = rng.normal(1.57, .55); p = np.array([rng.uniform(0, w), rng.uniform(0, h * .9)]); q = [p]; l = rng.uniform(.08, .35) * h
        for i in range(6): a += rng.normal(0, .22); q.append(q[-1] + l / 6 * np.array([np.cos(a), np.sin(a)]))
        m = stroke(h, w, q, rng.uniform(1, 2.2)); c = c * (1 - .30 * m) + .10 * np.roll(m, 2, 1) * (1 - m)
    wet = fbm(h, w, 2, 4, 5); tide = step(.50, .56, wet); run = step(.54, .74, fbm(h, w, 1.3, 40, 3)) * step(.0, .4, v); c = c * (1 - .13 * tide - .16 * run) - .10 * np.exp(-((wet - .52) / .012) ** 2)
    C = c[..., None] * (np.array([1.05, .98, .86]) if k else np.array([1.06, .97, .88])); mud = step(.52, .85, v + .45 * (fbm(h, w, 6, 14) - .5)); C = lerp(C, np.array([.86, .76, .58]) * (.7 + .5 * mid)[..., None], .6 * mud)
    for u0, v0, r in HIDE_HOLES[k]:
        d = np.hypot((x - u0 * w) / 1.1, y - v0 * h) / (r * 258); ray = .5 + .5 * np.sin(np.arctan2(y - v0 * h, x - u0 * w) * 5); C = C * (1 + .3 * np.exp(-((d - 1.7) / .4) ** 2) * ray)[..., None] * (1 - .92 * (1 - step(.8, 1.15, d)))[..., None]
    return C

def shield():
    """front (enemy side) weathered grey, shot at, muddy; back warm, dry, polished by hands"""
    C = np.zeros((N, N, 3)); Wd = {'front': (.36, .295, .225), 'back': (.445, .345, .235)}
    for side in ('front', 'back'):
        x0, y0, x1, y1 = SHIELD[side]; h, w = y1 - y0, x1 - x0; P = np.zeros((h, w, 3)); px = lambda x: int(round((x + .625) / 1.25 * w)); py = lambda y: (.96 - y) / 1.91 * h; y, x = np.mgrid[0:h, 0:w]; yy, xx = .96 - y / h * 1.91, x / w * 1.25 - .625
        for i in range(6):
            a, b = px(BOARDS[i]) if i else 0, px(BOARDS[i + 1]) if i < 5 else w; c = crack(board([1, 8, 5, 0, 9, 3][i], h, b - a, 1.55 if side == 'front' else 1.3, side == 'back'), 2); tone = ((1.02, .80, 1.22, .92, .74, 1.10) if side == 'front' else (.92, 1.08, .86, 1.10, .95, 1.02))[i]
            gx = np.arange(b - a); e = np.minimum(gx, b - a - 1 - gx)[None] + 4 * (fbm(h, b - a, 60, 3, 2) - .5); c = c * tone * (1 - .62 * (1 - step(0, 5, e)))[..., None] * (1 + .22 * np.exp(-((e - 7) / 2.5) ** 2))[..., None]; hue = (.03, -.04, .01, .04, -.05, 0)[i]; P[:, a:b] = c * np.array(Wd[side]) * np.array([1 + hue, 1, 1 - hue])
        n, fine = fbm(h, w, 8, 6), fbm(h, w, 70, 46, 3)
        for by, bw in (((.60, .0425), (-.02, .0375), (-.66, .045)) if side == 'front' else ((.62, .045), (-.62, .045))): P *= (1 - .55 * step(-.05, 0, yy - by + bw) * (yy < by) - .25 * step(-.03, 0, -(yy - by - bw)) * (yy > by))[..., None]     # shade and dirt round the battens
        if side == 'front':
            P = lerp(P, np.array([.44, .42, .39]) * (P.mean(-1) / P.mean())[..., None], .5 * step(.42, .68, n) * step(-.7, .3, yy))                                              # silvered by weather
            for i in range(6):                               # rust runs under the nails
                for by in (.56, -.05, -.70):
                    q = BOARDS[i] + (BOARDS[i + 1] - BOARDS[i]) * (.3 + .4 * (i % 2)); l = rng.uniform(.06, .22); P = lerp(P, np.array([.20, .105, .055]), .62 * np.exp(-((xx - q - .004 * np.sin(yy * 40)) / .007) ** 2) * step(by - l, by, yy) * (yy < by))
            for _ in range(7): a = rng.uniform(-.5, .5); q = (rng.uniform(.1, .9) * w, rng.uniform(.1, .75) * h); l = rng.uniform(18, 60); m = stroke(h, w, [q, (q[0] + l * np.cos(a), q[1] + l * np.sin(a))], 1.8); P = lerp(P, np.array([.52, .42, .30]), .75 * m)       # glancing cuts, fresh wood
        else:
            for gy in (.24, -.12): P *= (1 + .20 * np.exp(-((yy - gy) / .09) ** 2) * np.exp(-(xx / .30) ** 2))[..., None]
            for s in (-1, 1): P *= (1 - .42 * np.exp(-((np.abs(xx - s * .36) - .037) / .018) ** 2) * (np.abs(xx - s * .36) > .03))[..., None]
        for q, r, z, stub in BOARD_HOLES:
            if side == 'front': P = hole(P, (q + .625) / 1.25 * w, py(z), r * 410, stub)
            elif r > .0125: P = hole(P, (q + .625) / 1.25 * w, py(z), r * 230, False, 1.6)
        g = step(-.40, -.93, yy + .30 * (n - .5) + .16 * (fine - .5)); P = lerp(P, np.array([.47, .375, .255]) * (.72 + .5 * fine)[..., None], (.80 if side == 'front' else .55) * g); sp = step(.66, .74, fbm(h, w, 60, 40, 2)) * step(.35, -.7, yy); P = lerp(P, np.array([.44, .355, .245]) * (.75 + .5 * fine)[..., None], .6 * sp)
        C[y0:y1, x0:x1] = P * (1 - .5 * step(.90, .96, yy) * .5)[..., None]
    for k in range(4): x0, y0, x1, y1 = SHIELD['plank%d' % k]; h = y1 - y0; c = crack(board([2, 6, 4, 7][k], N, h, 1.4), 2).transpose(1, 0, 2); y = np.mgrid[0:h, 0:N][0]; e = np.minimum(y, h - 1 - y); C[y0:y1, x0:x1] = c * np.array([(.33, .265, .20), (.44, .325, .215), (.40, .29, .185), (.36, .27, .18)][k]) * (.7 + .3 * step(0, 6, e) + .25 * np.exp(-((e - 6) / 3) ** 2))[..., None]
    small(C, SHIELD, {'rope': (.70, .56, .38), 'iron': (.36, .35, .35)}); return C

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name, f in (('bridge_kit', bridge), ('mantlet', shield)): p = os.path.join(OUT, name + '.webp'); a = f(); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p, quality=86, method=6); print(name, os.path.getsize(p) // 1024, 'KB', 'mean', a.mean((0, 1)).round(2))
