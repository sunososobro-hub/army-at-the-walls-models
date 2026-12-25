"""Pictures for the dining set (#279), drawn by code (CC0): satin sheet steel, table linen with ironing creases, red and gold jacquard.
python3 tools/cruise/dining_tex.py styles/modern/realistic/tex"""
import sys, os, tempfile
OUT = sys.argv[1]; sys.argv[1] = tempfile.mkdtemp()                                              # textures.py draws all its own pictures on import: let it do that elsewhere
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, cv2, textures as t; t.OUT = OUT
H, fbm, ramp, mix, ss = t.H, t.fbm, t.ramp, t.mix, t.ss; pi = np.pi
def save(name, im, q=84): cv2.imwrite(f'{OUT}/{name}.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, q])
def orm(name, r, m): save(name, np.dstack([np.full_like(r, 255), r * 255, m * 255]), 82)

# satin stainless sheet: hair lines along U so fine that they read as a sheen, never as wood grain; the wear is in the gloss, not in the colour
N = 512; hair = fbm(101, 2, 256, 1); s = fbm(102, 3, 3, 5); wipe = fbm(103, 3, 9, 3); y, x = np.mgrid[0:N, 0:N] / N
save('sheet_steel_c', ramp(.5 + .22 * (hair - .5) + .30 * (s - .5), 'aeb2b3', 'c6c9c9', 'd8dad9')); orm('sheet_steel_orm', .27 + .05 * hair + .10 * s + .07 * wipe, np.full((N, N), .80, np.float32))

# table linen: white on white leaves, plain weave, one ironing crease
def leafy(u, v, k):
    """rosette of k leaves, 1 inside"""
    d = np.hypot(u, v); a = np.arctan2(v, u); return ss(0, .012, .155 * np.abs(np.cos(a * k / 2)) ** .6 - np.abs(d - .02)) * ss(.012, .03, d)
fx, fy = x * 4 % 1, y * 4 % 1; odd = ((x * 4).astype(int) + (y * 4).astype(int)) % 2
pat = np.where(odd == 0, leafy(fx - .5, fy - .5, 8), ss(.10, .07, np.abs(fx - .5) + np.abs(fy - .5)) * .8)       # small sprigs and lozenges
weave = .5 + .25 * np.sin(x * N * pi / 2) + .25 * np.sin(y * N * pi / 2); cr = lambda q, w: np.exp(-((q - .5) / w) ** 2); crease = cr(x, .007); soft = cr(x, .05); tone = fbm(104, 3, 3, 4)
save('napery_c', ramp(.30 + .20 * (tone - .5) + .42 * pat + .10 * (weave - .5) - .40 * crease + .10 * soft, 'cfc6b3', 'e2dccd', 'f3eee2'), 82)
h = .5 * soft + .9 * crease + .10 * pat + .10 * weave + .8 * fbm(105, 5, 5, 3); k = 1.5; dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save('napery_n', n * 127.5 + 127.5, 82)

# jacquard: pointed ovals in half drop, 3 x 2 to a picture, a palm leaf in each; shiny crimson on matt wine red, gold thread for the outlines
M = 1536; y, x = np.mgrid[0:M, 0:M] / M; U, W = x * 3, y * 2; shine = np.zeros((M, M)); gold = np.zeros((M, M))
def petal(u, v, a, l, w, r0=0):
    """leaf shaped blob pointing along a; > 0 inside, about the distance to the edge"""
    p = u * np.sin(a) + v * np.cos(a) - r0; q = u * np.cos(a) - v * np.sin(a); s = np.clip(p / l, 0, 1); return np.where((p > 0) & (p < l), w * np.sin(pi * s ** .8) - np.abs(q), -1)
for ox, oy in ((0, 0), (.5, .5)):
    u = (U - ox + .5) % 1 - .5; v = ((W - oy + .5) % 1 - .5) * 1.5                                # v up to +-.75 in units of the width
    edge = .5 * (.5 + .5 * np.cos(2 * pi * v / 1.5)); g = np.abs(np.gradient(edge, axis=0)[:, :1]) * M / 3; d = (np.abs(u) - edge) / np.sqrt(1 + g * g)
    gold = np.maximum(gold, ss(.013, .008, np.abs(d + .050))); shine = np.maximum(shine, ss(.028, .022, np.abs(d)))
    fan = [(a, .31 - .10 * abs(a) / 1.9, .052) for a in np.linspace(-1.9, 1.9, 7)]
    for a, l, w in fan: p = petal(u, -(v - .05), a, l, w, .035); shine = np.maximum(shine, ss(0, .006, p)); gold = np.maximum(gold, ss(.007, .003, np.abs(p - .004)) * (p > -.5)); gold = np.maximum(gold, ss(.0, .003, petal(u, -(v - .05), a, l * .55, .007, .06)))
    for a in (-.55, 0, .55): shine = np.maximum(shine, ss(0, .006, petal(u, v - .09, a, .26 - .1 * abs(a), .040, .02)))
    gold = np.maximum(gold, ss(.034, .028, np.hypot(u, v - .05)))
small = lambda a: cv2.resize(a.astype(np.float32), (768, 768), interpolation=cv2.INTER_AREA); shine, gold = small(shine), small(gold); tn = cv2.resize(fbm(106, 3, 3, 4), (768, 768)); yy, xx = np.mgrid[0:768, 0:768]; tw = .5 + .5 * np.sin((xx + yy) * pi / 2)
c = ramp(.5 + .5 * (tn - .5) + .12 * (tw - .5), '4a0810', '610d17', '74131e'); c = mix(c, ramp(.5 + .4 * (tn - .5), '6a0e19', '7a1520', '891c27'), shine); c = mix(c, H('ad8040'), gold * .75); save('jacquard_c', c, 84)
half = lambda a: cv2.resize(a, (384, 384), interpolation=cv2.INTER_AREA); orm('jacquard_orm', half(.86 - .36 * shine - .35 * gold), half(.55 * gold))
