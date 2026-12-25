"""Trim sheet for the scaling ladder and its cart (ladders.py lays TEXCOORD_1 on it).  python3 tools/siege/ladders_paint.py
<<<<<<< HEAD
Writes mods/tex/ladder.webp (colour) and ladder_n.webp (normals), 1024 x 1024, all made here. Colours are drawn to be multiplied by the vertex colours and the game's brown tint,
so everything is pale with an average close to the game's own picture. Rows run along u and repeat in u (wrapS = repeat); flipY off. ROWS is the layout, in pixels from the top."""
import os
=======
Writes lowpoly/tex/ladder.webp (colour) and ladder_n.webp (normals), 1024 x 1024, all made here. Colours are drawn to be multiplied by the vertex colours and the game's brown tint,
so everything is pale with an average close to the game's own picture. Rows run along u and repeat in u (wrapS = repeat); flipY off. ROWS is the layout, in pixels from the top."""
import os
import where
>>>>>>> origin/main
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
N, G = 1024, 3                                             # G: guard pixels above and below every row
ROWS = {}; _y = 0
for n, h in [*((f'wood{i}', 77) for i in range(6)), ('rung0', 92), ('rung1', 92), ('rope', 66), ('iron', 50), ('hook', 66), ('end', 122)]: ROWS[n] = (_y + G, h); _y += h + 2 * G
assert _y <= N, _y
WARM = np.array([1.11, .985, .83])                         # the game's wood picture is this orange; ours matches, so one set of vertex colours suits both
ENDS = 8                                                   # end-grain squares side by side in the last row
<<<<<<< HEAD
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../games/army-at-the-walls/mods/tex')
=======
OUT = where.TEX
>>>>>>> origin/main
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def noise(rng, h, su, sv, w=N):
    """soft noise, mean 0 spread 1, repeating in u; su, sv: blob size in pixels along and across"""
    a = gaussian_filter(rng.normal(size=(h + 80, w)), (sv, su), mode='wrap')[40:40 + h]; return (a - a.mean()) / (a.std() + 1e-9)

def crack(rng, h, y0, x0, L, w):
    """one drying split that follows the grain: 0..1 depth"""
    x = np.arange(N); t = ((x - x0) % N) / L; y = y0 + 5 * noise(rng, 1, 60, .1)[0] * .5 + 1.2 * noise(rng, 1, 8, .1)[0] * .5
    k = np.where(t < 1, np.clip(np.sin(np.pi * np.clip(t, 0, 1)), 0, 1) ** .6, 0) * w; d = abs(np.arange(h)[:, None] - y); return np.clip(1 - d / (k + 1e-6), 0, 1) * (k > .15)

def wood(rng, h, knots, cracks, hewn=1):
    """old hewn timber: height and grey value"""
    Y, X = np.mgrid[0:h, 0:N].astype(float); dy = np.zeros((h, N)); kn = np.zeros((h, N)); ring = np.zeros((h, N))
    for _ in range(knots):
        kx, ky, r = rng.uniform(0, N), rng.uniform(.25, .75) * h, rng.uniform(5, 10); dx = (X - kx + N / 2) % N - N / 2; q = Y - ky; d = np.hypot(dx / 1.5, q)
        dy -= np.sign(q) * np.exp(-(dx / (r * 5)) ** 2) * r * 1.1 * np.exp(-abs(q) / (r * 2.2)); kn = np.maximum(kn, 1 - step(r * .55, r, d)); ring += np.exp(-((d - r) / 2) ** 2) + .4 * np.sin(d * 1.6) * (d < r)
    f = lambda su, sv: map_coordinates(noise(rng, h + 40, su, sv), [Y + 20 + dy + 4 * noise(rng, h, 160, 30), X], order=1, mode='grid-wrap')
    coarse, mid, fine = f(170, 2.6), f(90, 1.1), f(26, .55); rib = np.maximum(0, mid) ** 1.5
    C = np.zeros((h, N))
    for _ in range(cracks): C = np.maximum(C, crack(rng, h, rng.uniform(.12, .88) * h, rng.uniform(0, N), rng.uniform(130, 520), rng.uniform(1.2, 2.6)))
    adze = np.zeros((h, N)); x = 0.                         # shallow scoops the adze left
    while x < N: w = rng.uniform(28, 60); t = ((X - x + 9 * np.sin(Y / h * 2 + x)) % N) / w; adze += np.where(t < 1, (t - .5) ** 2 * 4 - .4, 0) * rng.uniform(.3, 1); x += w
    edge = np.minimum(Y, h - 1 - Y) / h; arris = np.exp(-(edge / .045) ** 2) * (.6 + .5 * noise(rng, h, 22, 4))
    H = .30 * coarse + .34 * mid + .16 * fine - 5.5 * C + .9 * adze * hewn - 1.4 * kn + .6 * ring - 2.2 * np.exp(-(edge / .03) ** 2)
    grime = step(.3, 1.6, noise(rng, h, 70, 16)); pale = step(.4, 1.7, noise(rng, h, 55, 9))
    L = .775 + .050 * coarse + .062 * mid + .062 * fine - .05 * rib - .50 * C - .27 * kn - .10 * np.clip(ring, 0, 1) + .035 * adze * hewn - .14 * grime + .10 * pale + .17 * np.clip(arris, 0, 1.2)
    warm = .5 + .35 * noise(rng, h, 120, 14) / 2 + .5 * kn - .5 * pale           # bare weathered wood is greyer, knots redder
    return H, L, np.stack([1 + .05 * (warm - .4), np.ones_like(L), 1 - .10 * (warm - .4)], -1) * WARM

def sheet():
    A = np.full((N, N, 3), .75); H = np.zeros((N, N))
    def put(name, h, L, tone=None):
        y, n = ROWS[name]; C = L[..., None] * (tone if tone is not None else 1); yy = np.clip(np.arange(-G, n + G), 0, n - 1); A[y - G:y + n + G] = C[yy]; H[y - G:y + n + G] = h[yy]
    for i in range(6): r = np.random.default_rng(300 + i); put(f'wood{i}', *wood(r, 77, [2, 0, 1, 3, 1, 0][i], [3, 5, 2, 4, 6, 3][i]))
    for i in range(2):                                      # rung: a peeled pole; bark-dark ends, the tread in the middle rubbed smooth and light, mud from boots beside it
        r = np.random.default_rng(400 + i); h, L, t = wood(r, 92, 3, 3, .15); x = np.arange(N) / N; m = np.exp(-(abs(x - (.5 + .02 * i)) / .27) ** 4) * (1 + .12 * noise(r, 92, 40, 12)); side = np.exp(-((abs(x - .5) - .33) / .07) ** 2)
        mud = step(.1, 1.3, noise(r, 92, 24, 8) + side * 1.1 - .6); put(f'rung{i}', h * (1 - .72 * np.clip(m, 0, 1)), (L * (1 - .55 * m) + (.86 + .02 * noise(r, 92, 200, 3)) * .55 * m) * (1 - .20 * mud) * (.86 + .14 * step(0, .14, np.minimum(x, 1 - x))), t)
    r = np.random.default_rng(500); n = 66; Y, X = np.mgrid[0:n, 0:N].astype(float); s = Y / 22 % 1 * 2 - 1; k = (Y // 22).astype(int)     # hemp: three turns side by side, two-ply twist
    arc = np.sqrt(np.clip(1 - s * s, 0, 1)); ph = np.array([0, .37, .71])[k]; tw = (X * 48 / N + s * .55 * arc + ph) % 1; ply = np.sqrt(np.clip(1 - (tw * 2 - 1) ** 2, 0, 1)); fib = np.sin((X * 48 / N * 5 + s * 3.4) * 2 * np.pi) * .5 + .5; fz = noise(r, n, 3, .8)
    put('rope', 7 * arc + 3.2 * ply + .5 * fib + .25 * fz, (.30 + .34 * arc ** .7 + .30 * ply + .07 * fib) * (1 + .05 * fz) * (1 - .15 * step(.4, 1.8, noise(r, n, 40, 9))), WARM * [.97, 1, 1.06])
    def iron(rng, n, nails):
        Y, X = np.mgrid[0:n, 0:N].astype(float); dent = -np.abs(noise(rng, n, 9, 7)); e = np.minimum(Y, n - 1 - Y); rust = step(.1, 2.1, noise(rng, n, 17, 7) + .7 * noise(rng, n, 3, 2.5)); pit = step(1.1, 2.2, noise(rng, n, 1.6, 1.6)) * rust; bright = step(.7, 1.9, noise(rng, n, 26, 3)) * (1 - rust)
        h = 1.6 * dent - 1.5 * pit + .5 * rust - (2.5 * np.exp(-e / 2.2) if nails else 0); L = .70 + .06 * dent + .20 * bright - .10 * rust - .20 * pit + (.24 * np.exp(-((e - 2.5) / 1.8) ** 2) * (1 - .6 * rust) if nails else 0)
        for i in range(nails): d = np.hypot((X - (i + .5) * N / nails + 512) % N - 512, Y - n / 2 - 5 * (-1) ** i); h += 5 * np.sqrt(np.clip(1 - (d / 7) ** 2, 0, 1)); L += .16 * (d < 5) - .28 * np.exp(-((d - 8) / 1.8) ** 2)
        return h, L, np.stack([1 + .42 * rust, 1 + .02 * rust, 1 - .30 * rust], -1)
    put('iron', *iron(np.random.default_rng(600), 50, 10)); put('hook', *iron(np.random.default_rng(601), 66, 0))
    r = np.random.default_rng(700); n = 122; w = N // ENDS; Y, X = np.mgrid[0:n, 0:N].astype(float); h = np.zeros((n, N)); L = np.zeros((n, N))        # sawn ends: rings off centre, splits from the heart, grey rim
    for i in range(ENDS):
        c = slice(i * w, i * w + w); q = np.arange(w); dx, dy = q[None] - w * r.uniform(.3, .7), np.arange(n)[:, None] - n * r.uniform(.3, .7); d = np.hypot(dx, dy) + 2.5 * noise(r, n, 14, 14, w); a = np.arctan2(dy, dx); g = np.sin(d * r.uniform(.75, 1.0)); sp = np.zeros((n, w))
        for _ in range(4): b, l = r.uniform(-np.pi, np.pi), r.uniform(30, 70); t = abs((a - b + np.pi) % (2 * np.pi) - np.pi) * d; sp = np.maximum(sp, np.clip(1 - t / (2.4 * (1 - d / l) + .01), 0, 1) * (d < l))
        e = np.minimum(np.minimum(q[None], w - 1 - q[None]), np.minimum(np.arange(n), n - 1 - np.arange(n))[:, None]); h[:, c] = .7 * g - 5 * sp; L[:, c] = .76 + .07 * g + .05 * noise(r, n, 1.2, 1.2, w) - .45 * sp - .12 * np.exp(-e / 9) + .05 * noise(r, n, 20, 20, w)
    put('end', h, L)
    gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2, np.gradient(H, axis=0); k = .42; nm = np.stack([-gx * k, gy * k, np.ones_like(H)], -1); nm /= np.linalg.norm(nm, axis=2)[..., None]
    return np.clip(A, 0, 1), nm * .5 + .5

if __name__ == '__main__':
    from PIL import Image
    os.makedirs(OUT, exist_ok=True); A, M = sheet()
    for a, n, q in ((A, 'ladder', 84), (M, 'ladder_n', 80)): p = f'{OUT}/{n}.webp'; Image.fromarray((a * 255 + .5).astype(np.uint8)).save(p, quality=q, method=6); print(n, os.path.getsize(p) // 1024, 'KB', a.mean((0, 1)).round(3))
