"""What lies on somebody's skin, drawn by code: a bite, a cut, a scratch and a bandage, in one picture -> base/textures/skin/wounds.webp
  python3 tools/surfaces/wounds.py      needs pillow and numpy
1024 x 1024, four tiles of 512, see-through where there is only skin. Down the picture is down the arm (elbow at the top, hand at the bottom).
  top left   bite      10 x 10 cm: two rows of teeth, blood that ran towards the hand
  top right  cut       10 x 10 cm: one long slit, from sheet metal
  low left   scratch   10 x 10 cm: four lines, from claws or thorns
  low right  bandage   goes once round the arm: the left and the right edge meet at the back, 12 cm long; a stain in the middle
Fixed seed, so a rerun gives the same picture."""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../base/textures/skin/wounds.webp')
N = 512; rng = np.random.default_rng(286)
V, U = np.mgrid[0:N, 0:N].astype(np.float32) / N + .5 / N
X, Y = (U - .5) * 10, (V - .5) * 10            # centimetres from the middle of a tile


def noise(cells, seam=False, n=N):
    g = rng.random((cells + 4, cells + 4)).astype(np.float32)
    if seam: g[:, -4:] = g[:, :4]
    im = Image.fromarray(g, 'F').resize(((cells + 4) * n // cells,) * 2, Image.BICUBIC); o = 2 * n // cells
    a = np.asarray(im); return a[o:o + n, o:o + n] if not seam else a[o:o + n, :n]


def fbm(base): return sum(noise(base << i) / 2 ** i for i in range(4)) / 1.875
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Tile:
    """layers of colour over nothing; the colour goes on under the see-through part, so that no light rim shows"""
    def __init__(self, under): self.c = np.full((N, N, 3), under, np.float32); self.a = np.zeros((N, N), np.float32)
    def lay(self, colour, share):
        share = np.clip(share, 0, 1); a = share + self.a * (1 - share); colour = np.asarray(colour, np.float32)
        k = np.where(a > 1e-4, share / np.maximum(a, 1e-4), 0)[..., None]; self.c = self.c * (1 - k) + colour * k; self.a = a
    def shade(self, f): self.c = self.c * f[..., None]
    def done(self): return np.clip(np.dstack([self.c, self.a * 255]), 0, 255)


SORE, BRUISE, RAW, DEEP, BLOOD, SHINE = (168, 58, 48), (112, 48, 74), (128, 18, 14), (52, 6, 6), (104, 10, 8), (206, 96, 84)
ROUGH, FINE = fbm(6) - .5, fbm(24) - .5


def drip(t, x0, y0, length, width, bend):
    """a run of blood towards the hand, thicker at its end"""
    along = (Y - y0) / length; x = x0 + bend * np.sin(along * 3) + ROUGH * .35
    w = width * (.75 + .5 * step(.75, 1, along)) * (1 + FINE * .8); inside = step(w, w * .55, np.abs(X - x)) * step(-.02, .02, along) * step(1.03, .97, along)
    t.lay(BLOOD, inside * .94); t.lay(SHINE, inside * step(w * .4, 0, np.abs(X - x + w * .35)) * .28)


def bite():
    t = Tile(SORE); r = np.hypot(X / 2.15, Y / 2.6); wob = ROUGH * .5
    t.lay(SORE, step(1.75, .7, r + wob) * .72); t.lay(BRUISE, step(.45, .1, np.abs(r - .72 + wob * .5)) * step(-.25, .3, FINE + ROUGH + .1) * .55)
    # upper and lower teeth: wide ones in front, pointed ones at the sides
    for jaw in (-1, 1):
        for k in range(7):
            a = (k - 3) * .33; cx, cy = np.sin(a) * 1.95 + rng.normal(0, .05), jaw * (np.cos(a) * 1.95 + .42) + rng.normal(0, .06)
            dx, dy = X - cx, Y - cy; turn = -a * jaw; u, v = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
            size = 1.35 if abs(k - 3) == 2 else 1; q = np.hypot(u / (.25 * (.8 if size > 1 else 1)), v / (.15 * size * 1.25)) + FINE * .9
            t.lay(RAW, step(2.0, 1.05, q) * .95); t.lay(DEEP, step(1.15, .55, q) * .97); t.lay(SHINE, step(.5, .1, np.hypot((u + .1) / .25, (v + .2) / .12)) * .35)
    # a piece torn loose on one side
    q = np.hypot((X - .95) / .85, (Y - 1.55) / .5) + ROUGH * 1.1 + FINE * .6
    t.lay(RAW, step(1.2, .85, q) * .97); t.lay(DEEP, step(.75, .35, q) * .9); t.lay(SHINE, step(.22, .05, np.abs(q - .98)) * .4 * step(.1, -.1, Y - 1.5))
    drip(t, .9, 1.8, 2.7, .17, .25); drip(t, 1.45, 1.6, 1.5, .11, -.12); drip(t, -.55, 2.4, 1.5, .12, .15); drip(t, -1.5, -.9, 1.1, .08, .08)
    t.lay(BLOOD, step(.16, .24, FINE) * step(1.5, .6, r) * .5); return t


def line(points, width, wobble=.12):
    """distance to a hand-drawn line, 1 = its edge; and how far along it is"""
    P = np.array(points, np.float32); best, where = np.full((N, N), 1e9, np.float32), np.zeros((N, N), np.float32); m = len(P) - 1
    x, y = X + ROUGH * wobble * 4, Y + ROUGH * wobble * 2
    for i in range(m):
        a, d = P[i], P[i + 1] - P[i]; u = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(x - a[0] - d[0] * u, y - a[1] - d[1] * u)
        where = np.where(q < best, (i + u) / m, where); best = np.minimum(best, q)
    return best / (width * np.maximum(.08, np.sin(np.pi * np.clip(where, .02, .98)) ** .6)), where


def cut():
    t = Tile(SORE); q, w = line([(-1.5, -3.1), (-.7, -1.5), (.15, .2), (.75, 1.7), (1.55, 3.0)], .2, .1)
    t.lay(SORE, step(6.5, 1, q) * .62); t.lay(SHINE, step(2.5, 1.3, q) * .55); t.lay(RAW, step(1.45, .95, q + FINE * .6) * .97); t.lay(DEEP, step(.85, .3, q + FINE * .5) * .95)
    drip(t, .3, .5, 2.6, .15, -.2); drip(t, 1.1, 2.2, 1.4, .1, .1); t.lay(BLOOD, step(.2, .27, FINE + ROUGH * .3) * step(5, 2, q) * .6); return t


def scratch():
    t = Tile(SORE)
    for k, (x, long, wide) in enumerate([(-1.45, 2.3, .095), (-.5, 3.1, .13), (.48, 2.9, .12), (1.35, 2.0, .085)]):
        up = rng.normal(0, .3); q, w = line([(x - .55, -long + up), (x - .1, -.2 + up), (x + .5, long + up)], wide, .07)
        t.lay(SORE, step(8, 1, q) * .6); t.lay(SHINE, step(2.8, 1.4, q) * .4); broken = step(-.2, -.02, FINE + ROUGH * .4 + .1)
        t.lay(RAW, step(1.5, .8, q + FINE * .7) * (.45 + .5 * broken)); t.lay(DEEP, step(.7, .2, q) * broken * .8)
    return t


def bandage():
    """gauze wound round and round: slanting edges, a weave, dirt, and what has come through"""
    t = Tile((196, 187, 166)); ragged = (noise(12, True) - .5) * .012; inside = step(.012, .02, V + ragged) * step(.988, .98, V + ragged)
    t.lay((214, 206, 186), inside); turns = 7; s = V * turns - U; k = s % 1                       # one step down per round, so the ends meet
    s2 = V * 5 + U; k2 = s2 % 1; over = noise(5, True) > .52                                        # some rounds go the other way
    k = np.where(over, k2, k); edge = step(.09, 0, k) * .34 + step(.85, 1, k) * .1; light = step(.3, .1, np.abs(k - .2)) * .05
    weave = .5 + .5 * np.sin(U * np.pi * 2 * 110) * np.sin(V * np.pi * 2 * 58); folds = noise(18, True) - .5
    t.shade(1 - edge + light - weave * .075 + folds * .13 + (rng.random((N, N)) - .5) * .05)
    t.lay((150, 132, 104), inside * step(.5, .85, noise(7, True) * .7 + noise(22, True) * .3) * .4)
    q = np.hypot((U - .5) / .085, (V - .46) / .17) + (fbm(8) - .5) * 1.0; spread = step(1.35, .7, q)
    t.lay((142, 62, 42), inside * spread * .6); t.lay((106, 18, 14), inside * step(.95, .35, q) * .82); t.lay((150, 92, 64), inside * step(.16, .04, np.abs(q - 1.22)) * .4)
    return t


def main():
    a = np.zeros((2 * N, 2 * N, 4), np.uint8)
    for (r, c), make in {(0, 0): bite, (0, 1): cut, (1, 0): scratch, (1, 1): bandage}.items():
        tile = make().done()
        if make is not bandage: tile[..., 3] *= step(5, 4.6, np.maximum(np.abs(X), np.abs(Y)))    # nothing reaches the next tile
        a[r * N:(r + 1) * N, c * N:(c + 1) * N] = tile
    Image.fromarray(a, 'RGBA').save(OUT, quality=88, method=6, exact=True, alpha_quality=95); print(os.path.getsize(OUT) // 1024, 'KB')


if __name__ == '__main__': main()
