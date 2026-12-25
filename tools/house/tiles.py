"""Wall tile texture for the townhouse walls (二丁掛): base/textures/surface/wall_tile_1024_{c,n}.webp. Drawn here, no photo. One repeat = 0.96 x 0.96 m; nearly white, the game tints it.
  python3 tools/house/tiles.py        needs numpy, pillow"""
import os
import numpy as np
from PIL import Image
N, C, R, G = 1024, 4, 16, 5             # pixels, tiles across, rows, grout in pixels
r = np.random.default_rng(11); y, x = np.mgrid[0:N, 0:N]; h = N // R; w = N // C; row = y // h; u = (x + (row % 2) * w // 2) % N; col = u // w
d = np.minimum(np.minimum(u % w, w - 1 - u % w), np.minimum(y % h, h - 1 - y % h)).astype(float)       # distance to the tile edge
tile = np.clip((d - G / 2) / 2, 0, 1); height = np.clip((d - G / 2) / 5, 0, 1) ** .5
tilt = r.normal(0, .012, (2, R, C)); tone = r.normal(0, .035, (R, C)) - .11 * (r.random((R, C)) < .07); f = np.fft.fftfreq(N)
cloud = np.fft.ifft2(np.fft.fft2(r.normal(size=(N, N))) * np.exp(-(f[:, None] ** 2 + f ** 2) * 9000)).real; cloud /= cloud.std()
face = .93 + tone[row, col] + cloud * .012; hue = r.normal(0, .008, (R, C, 3))[row, col]
c = face[..., None] * tile[..., None] + hue * tile[..., None] + np.array([.72, .705, .67]) * (1 + cloud[..., None] * .05) * (1 - tile[..., None])
save = lambda a, n, q: Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../base/textures/surface', n), quality=q, method=6)
save(c, 'wall_tile_1024_c.webp', 86); H = height * 3.; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 + tilt[0][row, col] * tile; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 + tilt[1][row, col] * tile
n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2)[..., None]; save(n * .5 + .5, 'wall_tile_1024_n.webp', 88)
