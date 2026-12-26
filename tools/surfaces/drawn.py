"""Flat surface textures drawn by code, plus tinted meshmoor materials: facades, roofs, roads, courts, fences, fields, data noise, the night sky.
Writes base/textures/{roof,facade,road,fence,field,data,sky}/ (names.py). Fixed seed, so a rerun gives the same pictures.
  python3 tools/surfaces/drawn.py      needs pillow and numpy
Masks: R = roughness, G = metalness, B = how much a tint colour applies (walls and roofs)."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from names import path
M = T = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'base/textures'); T += '/'
S = 'surfaces/'; RO = 'buildings/roofs/'; F = 'buildings/facades/'; N = 512
rng = np.random.default_rng(1989)

def save(a, name):
    a = np.clip(a, 0, 255).astype(np.uint8); im = Image.fromarray(a)
    kw = dict(lossless=True) if name.startswith('data/') else dict(quality=90 if 'normal' in name else 86)
    out = T + path(name); os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, method=4, exact=True, **kw)
def noise(n=N, cells=8):                       # tileable value noise, 0..1
    g = rng.random((cells, cells)); g = np.pad(g, 2, mode='wrap')
    im = Image.fromarray(g.astype(np.float32), 'F').resize(((cells + 4) * n // cells,) * 2, Image.BICUBIC)
    o = 2 * n // cells; return np.clip(np.asarray(im)[o:o + n, o:o + n], 0, 1)
def fbm(n=N, base=4): return sum(noise(n, base << i) / 2 ** i for i in range(5)) / 1.94
def flat(c, n=N, grain=8, cloud=14):
    v = (fbm(n) - .5) * cloud * 2 + (rng.random((n, n)) - .5) * grain
    return np.array(c, np.float32) + v[..., None]
def normal(h, k=2.0):                          # OpenGL, +Y up
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    v = np.stack([-dx, dy, np.ones_like(h)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True); return v * 127.5 + 127.5
def mask(r, g=0, b=0, n=N): return np.stack([np.full((n, n), v, np.float32) if np.isscalar(v) else v for v in (r, g, b)], 2)
def src(name, size=N, tile=1):
    for e in ('webp', 'jpg'):
        p = f'{M}/{name}.{e}'
        if os.path.exists(p):
            a = np.asarray(Image.open(p).convert('RGB').resize((size // tile,) * 2, Image.LANCZOS), np.float32); return np.tile(a, (tile, tile, 1))
def rough(name, tile=1):
    a = src(name + '_r', tile=tile); return a[..., 0] if a is not None else src(name + '_orm', tile=tile)[..., 1]
def tone(a, mean, colour=.5, contrast=1.0):
    g = a.mean(2, keepdims=True); a = g + (a - g) * colour; m = a.mean((0, 1))
    return np.array(mean, np.float32) + (a - m) * contrast
def yy_xx(n=N): return np.mgrid[0:n, 0:n].astype(np.float32) / n
Y, X = yy_xx()
def bricks(cols, rows, gap, offset=.5):        # 1 on the brick, 0 in the joint; also one random shade per brick
    row = np.floor(Y * rows).astype(int); x = X * cols + (row % 2) * offset; col = np.floor(x).astype(int) % cols
    on = ((x % 1) > gap * cols / N) & (((Y * rows) % 1) > gap * rows / N)
    return on.astype(np.float32), rng.random((rows, cols))[row % rows, col]

# ---- shared maps
save(mask(230), S + 'common_mask'); save(mask(230), RO + 'common_mask'); save(normal(np.zeros((N, N))), S + 'common_normal')
save(np.zeros((N, N, 3)), F + 'no_glow')

# ---- roofs (light grey where the map tints them)
for i, (mean, cells) in enumerate([(105, 24), (135, 6), (156, 48), (125, 3)], 1):
    on, shade = bricks(cells, cells, 3, .5 if i != 2 else 0); h = fbm(base=16) * .6 + on * (.8 if i != 3 else .2)
    save(flat((mean,) * 3, grain=20 if i == 3 else 8, cloud=12) + ((shade - .5) * 14 + (on - 1) * 22)[..., None], RO + f'generic{i}_diffuse'); save(normal(h, 1.4), RO + f'generic{i}_normal')
# tiles: half-round ridges running down the slope
ridge = np.abs(np.sin(X * np.pi * 14)); course = (Y * 8) % 1; h = ridge * 2.2 + course * 1.6
save(flat((232,) * 3, grain=6, cloud=8) + ((ridge - .7) * 24 - (course < .06) * 40)[..., None], RO + 'tiles_diffuse'); save(normal(h, 2.2), RO + 'tiles_normal'); save(mask(154, 0, 254), RO + 'tiles_mask')
# metal: Taiwan's corrugated sheet
wave = np.sin(X * np.pi * 2 * 24); seam = ((Y * 3) % 1) < .012
save(flat((220,) * 3, grain=4, cloud=10) + (wave * 16 - seam * 45)[..., None], RO + 'metal_diffuse'); save(normal(wave * 3 + seam * 2, 1.6), RO + 'metal_normal'); save(mask(85, 0, 253), RO + 'metal_mask')
def material(name, out, mean, colour=.4, contrast=1.0, b=0, r=None, tile=1):
    save(tone(src(name + ('_1024' if src(name + '_1024_c') is not None else '') + '_c', tile=tile), mean, colour, contrast), out + '_diffuse')
    key = name + ('_1024' if src(name + '_1024_c') is not None else '')
    save(src(key + '_n', tile=tile), out + '_normal'); save(mask(rough(key, tile) if r is None else r, 0, b), out + '_mask')
material('surface/concrete', RO + 'concrete', (191,) * 3, 0, .8, 254)
material('ground/dry_grass', RO + 'thatch', (99, 89, 74), .8)
material('ground/grass_hi', RO + 'grass', (83, 95, 30), .9)
# eternit: grey fibre-cement waves
wave = np.sin(X * np.pi * 2 * 12); lap = ((Y * 4) % 1) < .02
save(flat((108, 105, 101), grain=10, cloud=22) + (wave * 11 - lap * 30)[..., None], RO + 'eternit_diffuse'); save(normal(wave * 3 + lap * 2, 1.4), RO + 'eternit_normal'); save(mask(188), RO + 'eternit_mask')
material('paving/asphalt', RO + 'tar', (60,) * 3, 0, .7, r=198)

# ---- walls: one tile = one window bay
def walls():
    on, shade = bricks(14, 32, 4); yield 'brick', flat((214,) * 3, grain=8, cloud=8) + ((shade - .5) * 22 - (1 - on) * 62)[..., None], on * 2, 206, on * 0 + 254
    # trowelled cement: plaster grain with the clouds of bare concrete over it
    p = tone(src('surface/plaster_1024_c'), (232,) * 3, 0, .6) + tone(src('surface/concrete_c'), (0,) * 3, 0, .8); yield 'plaster', p, tone(src('surface/plaster_1024_c'), (0,) * 3, 0, .03)[..., 0], 190, np.full((N, N), 254.)
    plank = ((Y * 12) % 1); w = tone(src('surface/wood_raw_1024_c'), (200, 196, 188), .25, .5); yield 'wood', w - (plank < .07)[..., None] * 60, plank * 3, 218, np.full((N, N), 254.)
    on, shade = bricks(3, 8, 5); yield 'block', flat((168, 165, 160), grain=22, cloud=12) + ((shade - .5) * 16 - (1 - on) * 45)[..., None], on * 2 + fbm(base=32), 156, on * 0 + 236
    # Taiwan: small ceramic tiles and washed pebbles, from the same meshmoor materials as the /street/ houses. No random numbers here, so the textures below stay the same
    p = src('surface/wall_tile_1024_c', tile=4); p = np.concatenate([np.roll(b, k * 32, 1) for b, k in zip(np.split(p, 4), (0, 2, 3, 1))])       # each metre starts at another tile, so darker ones do not line up
    yield 'tile', tone(p, (226,) * 3, .6, .9), np.clip((p.mean(2) - 172) / 24, 0, 1) * 2, 120, np.full((N, N), 254.)
    p = src('surface/concrete_pebble_1024_c', tile=2); yield 'pebble', tone(p, (222, 219, 212), .5, 1.2), tone(p, (0,) * 3, 0, .03)[..., 0], 210, np.full((N, N), 254.)
def window(d, h, m, box, panes):
    x0, y0, x1, y1 = box; frame = 7; cols, rows = panes
    d[y0 - frame - 8:y0 - frame, x0 - 14:x1 + 14] = 70; d[y1 + frame:y1 + frame + 12, x0 - 16:x1 + 16] = 190          # hood and sill
    d[y0 - frame:y1 + frame, x0 - frame:x1 + frame] = 38; h[y0 - frame:y1 + frame, x0 - frame:x1 + frame] = 4
    m[y0 - frame:y1 + frame, x0 - frame:x1 + frame] = (110, 20, 0)
    glow = np.zeros((N, N, 3)); w, t = (x1 - x0) / cols, (y1 - y0) / rows
    for i in range(cols):
        for j in range(rows):
            a, b, c, e = int(x0 + i * w) + 3, int(y0 + j * t) + 3, int(x0 + (i + 1) * w) - 3, int(y0 + (j + 1) * t) - 3
            d[b:e, a:c] = 112 - 30 * np.linspace(0, 1, e - b)[:, None, None]; h[b:e, a:c] = 1
            m[b:e, a:c] = (20, 200, 0); glow[b:e, a:c] = 255
    for k in range(1, 6):                       # iron grille, as on Taiwanese windows
        x = int(x0 + (x1 - x0) * k / 6); d[y0:y1, x - 1:x + 2] = 150
    d[y1 - (y1 - y0) // 4:y1 - (y1 - y0) // 4 + 3, x0:x1] = 150
    return glow
W0, W1 = (156, 120, 356, 390), (132, 140, 380, 372)
for name, d, h, ro, tint in walls():
    nrm = normal(h, 1.2); m = mask(ro, 0, tint); save(d, F + name + '_wall_diffuse'); save(nrm, F + name + '_wall_normal'); save(m, F + name + '_wall_mask')
    d, h, m = d.copy(), h.copy(), m.copy()
    box, panes, g = (W0, (1, 2), 'window0') if name in ('brick', 'wood') else (W1, (2, 1), 'window1')
    glow = window(d, h, m, box, panes); save(glow * .9, F + g + '_glow')
    save(d, F + name + '_window_diffuse'); save(normal(h, 1.2), F + name + '_window_normal'); save(m, F + name + '_window_mask')
# curtain wall
d = np.full((N, N, 3), 26.); m = mask(110, 20, 0); h = np.ones((N, N)) * 3; glow = np.zeros((N, N, 3))
for x0, x1 in ((10, 246), (266, 502)):
    for y0, y1 in ((10, 200), (214, 404), (424, 502)):
        d[y0:y1, x0:x1] = 150 - 55 * np.linspace(0, 1, y1 - y0)[:, None, None]; m[y0:y1, x0:x1] = (20, 220, 0); h[y0:y1, x0:x1] = 1; glow[y0:y1, x0:x1] = 235
save(d, F + 'glass_diffuse'); save(normal(h, 1), F + 'glass_normal'); save(m, F + 'glass_mask'); save(glow, F + 'glass_glow')
save(d, RO + 'glass_diffuse'); save(normal(h, 1), RO + 'glass_normal'); save(m, RO + 'glass_mask')

# ---- paving, roads
def asphalt(mean=42): return tone(src('paving/asphalt_1024_c'), (mean,) * 3, 0, .55)
save(asphalt(), S + 'asphalt_diffuse'); save(src('paving/asphalt_1024_n'), S + 'asphalt_normal')
save(asphalt(), S + 'asphalt_unmarked_road_diffuse')
d = asphalt(45); d[:, 250:254] = d[:, 260:264] = (205, 165, 40)                      # double yellow centre line
for k in (0, 1, 2, 3, 5, 6, 7, 8): x = min(k * 64, 509); d[196:324, x:x + 3] = 200
save(d, S + 'asphalt_road_diffuse')
cr = tone(src('surface/concrete_c'), (144,) * 3, 0, .35)
for n in ('concrete_unmarked_road', 'concrete_intersection'): save(cr, S + n + '_diffuse')
d = cr.copy(); d[:, 254:258] = 215; d[0:3] = 100; save(d, S + 'concrete_road_diffuse')
save(tone(src('paving/brick_pavers_1024_c'), (128, 126, 124), .2, .7), S + 'pavement_diffuse')
save(tone(src('paving/brick_pavers_1024_c'), (84, 59, 54), .2, .4), S + 'cycleway_diffuse')
save(tone(src('paving/dark_tiles_1024_c'), (82, 80, 77), .5), S + 'cobblestone_diffuse'); save(src('paving/dark_tiles_1024_n'), S + 'cobblestone_normal')
material('surface/wood_planks', S + 'wood_road', (145, 132, 108), .7) if src('surface/wood_planks_n') is not None else (
    save(tone(src('surface/wood_raw_1024_c'), (145, 132, 108), .7) - (((X * 8) % 1) < .04)[..., None] * 50, S + 'wood_road_diffuse'),
    save(src('surface/wood_raw_1024_n'), S + 'wood_road_normal'), save(mask(132), S + 'wood_road_mask'))

# ---- courts (drawn 4x, then scaled down)
def court(base, lines, out, bands=None, k=4):
    im = Image.fromarray(np.clip(flat(base, grain=10, cloud=8), 0, 255).astype(np.uint8)).resize((N * k,) * 2)
    g = ImageDraw.Draw(im)
    if bands: bands(g, k)
    lines(g, lambda *v: [int(x * N * k) for x in v]); save(np.asarray(im.resize((N, N), Image.LANCZOS)), out)
w = dict(fill=(210, 214, 205), width=8); o = dict(outline=(210, 214, 205), width=8)
def football(g, p):
    g.rectangle(p(.015, .015, .985, .985), **o); g.line(p(.015, .5, .985, .5), **w); g.ellipse(p(.36, .41, .64, .59), **o)
    for a, b, c in ((.015, .175, .07), (.825, .985, .93)): g.rectangle(p(.2, a, .8, b), **o); g.rectangle(p(.36, min(a, c) if a < .5 else c, .64, max(a, c) if a < .5 else b), **o)
court((68, 76, 24), football, S + 'football_pitch_diffuse', lambda g, k: [g.rectangle([0, i * 128 * k // 2, N * k, (i * 128 + 64) * k // 2], fill=(60, 68, 20)) for i in range(8)])
def basket(g, p):
    g.rectangle(p(.066, .033, .934, .967), fill=(120, 76, 66), **o); g.line(p(.066, .5, .934, .5), **w); g.ellipse(p(.39, .435, .61, .565), **o)
    for y0, y1, a0, a1 in ((.033, .22, -.19, .22), (.967, .78, .78, 1.19)):
        g.rectangle(p(.34, min(y0, y1), .66, max(y0, y1)), fill=(72, 98, 122), **o); g.ellipse(p(.39, y1 - .065, .61, y1 + .065), **o)
        g.arc(p(.14, a0, .86, a1), 0 if y0 < .5 else 180, 180 if y0 < .5 else 360, **w)
court((74, 96, 120), basket, S + 'basketball_pitch_diffuse'); save(normal(fbm(base=64), 1), S + 'basketball_pitch_normal')
def tennis(g, p):
    g.rectangle(p(.006, .006, .994, .994), **o)
    for x in (.125, .875): g.line(p(x, 0, x, 1), **w)
    for y in (.23, .77): g.line(p(.125, y, .875, y), **w)
    g.line(p(.5, .23, .5, .77), **w)
court((78, 100, 134), tennis, S + 'tennis_pitch_diffuse'); save(normal(fbm(base=64), 1), S + 'tennis_pitch_normal')
def rgba(rgb, a): return np.dstack([np.clip(rgb, 0, 255), a])
im = Image.new('RGBA', (N * 4,) * 2, (221, 192, 129, 0)); g = ImageDraw.Draw(im); y = (228, 190, 80, 255); white = (222, 222, 222, 255)
g.ellipse([8, 8, N * 4 - 8, N * 4 - 8], outline=y, width=44)
for b in ([640, 640, 784, 1408], [1264, 640, 1408, 1408], [784, 952, 1264, 1096]): g.rectangle(b, fill=white)
save(np.asarray(im.resize((N, N), Image.LANCZOS)), S + 'helipad_diffuse'); normal(fbm(base=64), 1)      # not saved, but it draws random numbers that what follows depends on

# ---- railway: sleepers across, rails along v
ballast = tone(src('ground/gravel_1024_c'), (124, 118, 106), .3, 1.1)
sleep = (((Y * 10) % 1) > .34) & (((Y * 10) % 1) < .66) & (X > .09) & (X < .91)
rail = (np.abs(X - .26) < .019) | (np.abs(X - .74) < .019)
steel = flat((96, 86, 78), grain=8, cloud=8) + (((np.abs(X - .26) < .006) | (np.abs(X - .74) < .006)) * 55)[..., None]
wood = flat((98, 86, 72), grain=18, cloud=16)
d = np.where(rail[..., None], steel, np.where(sleep[..., None], wood, ballast))
save(d, S + 'railway_diffuse'); save(normal(rail * 6 + sleep * 3 + fbm(base=64) * 2, 1), S + 'railway_normal'); save(mask(213), S + 'railway_mask')
save(rgba(d, (rail | sleep) * 255), S + 'railway_top_diffuse'); save(rgba(steel, rail * 255), S + 'rail_diffuse')

# ---- hedges, fences, walls
save(tone(src('surface/foliage_c'), (84, 92, 56), .9), S + 'hedge_diffuse'); save(normal(tone(src('surface/foliage_c'), (0,) * 3, 0, .05)[..., 0], 1), S + 'hedge_normal'); save(mask(227), S + 'hedge_mask')
def fence(name, d, a, ro, metal=0):
    save(rgba(d, a * 255.), S + name + '_diffuse'); save(normal(a * 3., 1), S + name + '_normal'); save(mask(ro, metal, 0), S + name + '_mask')
plank = (((X * 8) % 1) < .86) & (Y > .06)
fence('wood_fence', tone(src('surface/wood_raw_1024_c'), (104, 78, 46), .8) - (~plank)[..., None] * 40, plank | (np.abs(Y - .25) < .04) | (np.abs(Y - .75) < .04), 118)
panel = tone(src('surface/concrete_c'), (158, 156, 150), .3, .7) - ((((Y * 4) % 1) < .015) * 45)[..., None] - ((np.abs(np.abs(X - .5) - .035) < .006) * 55)[..., None]
panel[:, 238:274] += 14; fence('concrete_fence', panel, np.ones((N, N)), 237)
dia = (np.abs(((X + Y) * 18) % 1 - .5) < .07) | (np.abs(((X - Y) * 18) % 1 - .5) < .07)
post = (X < .02) | (X > .98)
fence('chainlink_fence', flat((150, 152, 152), grain=10, cloud=8), dia | post, 108, 254)
bars = (((X * 14) % 1) < .2) | (np.abs(Y - .12) < .018) | (np.abs(Y - .9) < .018)
fence('metal_fence', flat((24, 26, 28), grain=8, cloud=5), bars, 157)
on, shade = bricks(5, 9, 7); d = tone(src('ground/rock_layered_1024_c'), (100, 92, 83), .6) + ((shade - .5) * 34 - (1 - on) * 45)[..., None]
save(d, S + 'stone_wall_diffuse'); save(normal(on * 4 + fbm(base=16) * 4, 1), S + 'stone_wall_normal'); save(mask(246), S + 'stone_wall_mask')
material('surface/concrete', S + 'concrete_wall', (153, 152, 145), .3, 1.2)

# ---- drain covers: slots across a steel grating in a concrete rim, one meter per repeat; a round manhole lid
rim = (X < .1) | (X > .9); slot = (((Y * 10) % 1) < .45) & (X > .18) & (X < .82); joint = (Y < .02) & ~rim
d = flat((84, 82, 78), grain=12, cloud=16); d[rim] = (134, 132, 126); d[slot] = (20, 19, 18); d[joint] = (40, 39, 36)
save(d, S + 'drain_grate_diffuse')
rad = np.hypot(X - .5, Y - .5); d = flat((74, 70, 66), grain=14, cloud=16)
d += ((((X * 9 + Y * 9) % 1 < .25) | ((X * 9 - Y * 9) % 1 < .25)) & (rad < .36))[..., None] * 24
d[(rad > .38) & (rad < .41)] = (28, 27, 25); d[rad >= .43] = (120, 117, 110)
save(rgba(d, (rad < .48) * 255.), S + 'manhole_diffuse')

# ---- fields: paddy rows, ploughed soil, vegetable beds
soil = src('ground/dirt_hi_1024_c')
for i, (mean, green, rows) in enumerate([((88, 83, 58), (92, 118, 48), 28), ((88, 70, 56), None, 20), ((100, 90, 60), (86, 106, 44), 10)]):
    wave = np.sin(X * np.pi * 2 * rows); d = tone(soil, mean, .5) + (wave * 14)[..., None]
    if green: plant = ((wave > .45) & (noise(cells=64) > .35))[..., None]; d = np.where(plant, flat(green, grain=30, cloud=20), d)
    save(d, S + f'farmland{i}_diffuse'); save(normal(wave * 3 + fbm(base=32) * 2, 1), S + f'farmland{i}_normal')
save(mask(227), S + 'farmland_mask')
h = fbm(base=4); save(normal(h, 6), S + 'water_normal') if False else save(normal(fbm(256, 8), 5), S + 'water_normal')

# ---- data maps and the night sky
save(np.repeat((rng.random((256, 256)) * 255)[..., None], 3, 2), 'data/noise')
def blue(n=64):                                  # repeatedly push values apart from their neighbours
    a = rng.random((n, n))
    for _ in range(30):
        f = np.fft.fft2(a); fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing='ij')
        a = np.real(np.fft.ifft2(f * (1 - np.exp(-(fx ** 2 + fy ** 2) * 40))))
        a = (a.ravel().argsort().argsort().reshape(n, n) + .5) / (n * n)
    return a * 255
save(np.dstack([blue() for _ in range(4)]), 'data/blue_noise_rgba')
lat = np.linspace(0, 1, 256)
bands = np.array([np.interp(lat, [0, .12, .3, .38, .5, .62, .7, .88, 1], c) for c in ([225, 105, 115, 165, 75, 165, 115, 105, 225], [228, 115, 135, 145, 115, 145, 135, 115, 228], [232, 100, 90, 105, 65, 105, 90, 100, 232])])
save(np.repeat(bands.T[:, None, :], 256, 1) + ((fbm(256) - .5) * 40)[..., None], 'data/biomes_blurred')
for face in ('px', 'nx', 'py', 'ny', 'pz', 'nz'):
    n = 2048; a = np.zeros((n, n, 3)) + 4 + (fbm(n, 4) ** 3 * 14)[..., None]
    k = 5000; ys, xs = rng.integers(1, n - 1, (2, k)); b = 30 + 225 * rng.random(k) ** 6; tint = 1 - rng.random((k, 3)) * .18
    for dy, dx, f in ((0, 0, 1), (0, 1, .45), (1, 0, .45), (0, -1, .25), (-1, 0, .25)):
        np.maximum.at(a, (ys + dy, xs + dx), b[:, None] * tint * f)
    save(a, 'starmap/' + face)

print('done')
