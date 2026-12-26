"""Facades seen from close by: glass curtain wall, stone cladding, ceramic tile. 1024 px, same window bays as the 512 px ones of drawn.py.
Built from CC0 scans already in this library (surface/veined_stone, wall_tile, metal_smooth). Fixed seed.
  python3 tools/surfaces/near.py      needs pillow and numpy
Writes base/textures/facade/<name>_1024_{c,n,mask}.webp, and the 512 px far ones of the stone walls. Masks: R = roughness, G = metalness, B = how much a tint colour applies."""
import os
import numpy as np
from PIL import Image
T = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'base/textures')
N = 1024
rng = np.random.default_rng(407)

def src(name, size=N):
    for e in ('webp', 'jpg'):
        p = f'{T}/surface/{name}.{e}'
        if os.path.exists(p):
            return np.asarray(Image.open(p).convert('RGB').resize((size, size), Image.LANCZOS), np.float32)
def save(a, name, q=86):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{T}/facade/{name}.webp', quality=q, method=4)
def noise(cells):
    g = np.pad(rng.random((cells, cells)), 2, mode='wrap')
    o = 2 * N // cells
    return np.asarray(Image.fromarray(g.astype(np.float32), 'F').resize(((cells + 4) * N // cells,) * 2, Image.BICUBIC))[o:o + N, o:o + N]
def normal(h, k):                              # OpenGL, +Y up
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    return np.stack([-dx, dy, np.ones_like(h)], 2)
def mix_normals(height, detail=0, strength=0.0):
    v = height / np.linalg.norm(height, axis=2, keepdims=True)
    if strength: v[..., :2] += (detail[..., :2] / 127.5 - 1) * strength
    return v / np.linalg.norm(v, axis=2, keepdims=True) * 127.5 + 127.5
def grey(a, mean, contrast):
    g = a.mean(2)
    return (g - g.mean()) * contrast + mean
def write(name, c, n, m):
    if name.startswith('stone'):              # the only one without a far picture from drawn.py
        for a, end in ((c, 'c'), (n, 'n'), (m, 'mask')):
            save(np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)), f'{name}_{end}', 88)
    save(c, name + '_1024_c'); save(n, name + '_1024_n', 90); save(m, name + '_1024_mask')
def streaks(x0, x1, y0, length):
    """Water and rust running down from under a sill"""
    a = np.zeros((N, N), np.float32)
    for x in rng.integers(x0, x1, 26):
        w, l = int(rng.integers(2, 9)), int(rng.integers(length // 3, length))
        a[y0:y0 + l, x:x + w] += (np.linspace(1, 0, l)[:, None] * rng.uniform(.3, 1))[:min(l, N - y0)]
    return np.clip(a, 0, 1)

# ---- glass curtain wall: the panes of drawn.py, twice as sharp
metal = grey(src('metal_smooth_1024_c'), 0, 1)
c = np.zeros((N, N, 3)) + (64, 66, 70) + metal[..., None] * .6
h = np.full((N, N), 6.0); m = np.zeros((N, N, 3)) + (90, 180, 0); tilt = np.zeros((N, N, 2))
haze = noise(5); fine = noise(96)
for x0, x1 in ((20, 492), (532, 1004)):
    for y0, y1, spandrel in ((20, 400, False), (428, 808, False), (848, 1004, True)):
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        c[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = 28; h[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = 3          # gasket
        base = np.array((74, 88, 98) if spandrel else (112, 130, 142), np.float32)
        c[y0:y1, x0:x1] = base * (1.18 - .42 * t) + ((haze[y0:y1, x0:x1] - .5) * 18)[..., None]
        m[y0:y1, x0:x1] = (60 if spandrel else 14, 225, 0)
        h[y0:y1, x0:x1] = 1
        # panes never sit quite flat: each one mirrors a slightly different piece of sky
        yy, xx = np.mgrid[-1:1:(y1 - y0) * 1j, -1:1:(x1 - x0) * 1j]
        tilt[y0:y1, x0:x1, 0] = rng.uniform(-.03, .03) + xx * .025 * (1 - yy * yy)
        tilt[y0:y1, x0:x1, 1] = rng.uniform(-.03, .03) + yy * .025 * (1 - xx * xx)
        m[y1 - 40:y1, x0:x1, 0] += (fine[y1 - 40:y1, x0:x1] * np.linspace(0, 1, 40)[:, None]) * 60   # dirt on the lower edge
for x in (0, 512): c[:, x:x + 3] += 70; c[:, (x - 3) % N:(x - 3) % N + 3] += 45
n = normal(h, 1.0); n[..., :2] += tilt
write('glass', c, mix_normals(n), m)

# ---- stone cladding: granite slabs, 1 x 0.75 m, each cut from another place of the slab
scan = src('veined_stone_1024_c'); scan_n = src('veined_stone_1024_n')
stone = np.zeros((N, N, 3)); stone_n = np.zeros((N, N, 3)); h = np.full((N, N), 4.0)
for row in range(4):
    for col in range(4):
        y, x = row * 256, (col * 256 + row % 2 * 128) % N
        ys = (np.arange(256) + rng.integers(N)) % N; xs = (np.arange(256) + rng.integers(N)) % N
        yd = np.arange(y, y + 256); xd = np.arange(x, x + 256) % N
        stone[np.ix_(yd, xd)] = grey(scan[np.ix_(ys, xs)], 214 + rng.uniform(-9, 9), .28)[..., None]
        stone_n[np.ix_(yd, xd)] = scan_n[np.ix_(ys, xs)]
        h[np.ix_(yd[:4], xd)] = 0; h[np.ix_(yd, xd[:4])] = 0
speck = (noise(512) - .5) * 26
stone = stone * np.array((1.0, .975, .94)) + speck[..., None] - (h < 1)[..., None] * 80
m = np.zeros((N, N, 3)) + (0, 0, 254); m[..., 0] = 85 + noise(12) * 50 + (h < 1) * 120
stone_normal = mix_normals(normal(h, .9), stone_n, .25)
write('stone_wall', stone, stone_normal, m)

# ---- ceramic tile: the layout of the 512 px wall, with each tile's own relief and shine
tile = np.tile(src('wall_tile_1024_c', 256), (4, 4, 1)); tile_n = np.tile(src('wall_tile_1024_n', 256), (4, 4, 1))
shift = lambda a: np.concatenate([np.roll(b, k * 64, 1) for b, k in zip(np.split(a, 4), (0, 2, 3, 1))])
tile, tile_n = shift(tile), shift(tile_n)
face = np.clip((tile.mean(2) - 172) / 24, 0, 1)
tile = grey(tile, 222, .9)[..., None] + (tile - tile.mean(2, keepdims=True)) * .6 + ((noise(48) - .5) * 14 + (noise(3) - .5) * 14)[..., None]
m = np.zeros((N, N, 3)) + (0, 0, 254); m[..., 0] = 190 - face * 110 + noise(24) * 30
tile_normal = mix_normals(normal(face, 1.1), tile_n, .5)
write('tile_wall', tile, tile_normal, m)

# ---- the same two walls with a window
def window(name, wall, wall_n, wall_m, dirt):
    c, m = wall.copy(), wall_m.copy(); h = np.zeros((N, N))
    x0, x1, y0, y1 = 264, 760, 280, 744
    c -= (streaks(x0, x1, y1 + 26, 230) * dirt)[..., None] * np.array((.8, 1.0, 1.2))
    c[y0 - 30:y0 - 14, x0 - 28:x1 + 28] = 78; h[y0 - 30:y0 - 14, x0 - 28:x1 + 28] = 9                # hood
    c[y1 + 14:y1 + 40, x0 - 32:x1 + 32] = 188; h[y1 + 14:y1 + 40, x0 - 32:x1 + 32] = 8              # sill
    c[y1 + 40:y1 + 54, x0 - 32:x1 + 32] *= .62; c[y0 - 14:y0, x0 - 14:x1 + 14] *= .6                 # their shadows
    c[y0 - 14:y1 + 14, x0 - 14:x1 + 14] = 44; h[y0 - 14:y1 + 14, x0 - 14:x1 + 14] = 4
    m[y0 - 30:y1 + 40, x0 - 14:x1 + 14] = (105, 30, 0)
    for a, b in ((x0 + 6, (x0 + x1) // 2 - 6), ((x0 + x1) // 2 + 6, x1 - 6)):
        t = np.linspace(0, 1, y1 - y0 - 12)[:, None]
        c[y0 + 6:y1 - 6, a:b] = 128 - 56 * t[..., None] + ((noise(6)[y0 + 6:y1 - 6, a:b] - .5) * 24)[..., None]
        m[y0 + 6:y1 - 6, a:b] = (18, 205, 0); h[y0 + 6:y1 - 6, a:b] = 0
    for k in range(1, 6):                       # iron grille
        x = x0 + (x1 - x0) * k // 6; c[y0:y1, x - 3:x + 4] = 150; c[y0:y1, x + 4:x + 8] *= .6; h[y0:y1, x - 3:x + 4] = 3
    bar = y1 - (y1 - y0) // 4; c[bar:bar + 7, x0:x1] = 150; h[bar:bar + 7, x0:x1] = 3
    framed = m[..., 2] == 0
    n = wall_n.copy(); n[framed] = mix_normals(normal(h, .8))[framed]
    write(name, c, n, m)
window('stone_window', stone, stone_normal, m * 0 + np.stack([85 + noise(12) * 50, 0 * face, 0 * face + 254], 2), 34)
window('tile_window', tile, tile_normal, m, 55)
