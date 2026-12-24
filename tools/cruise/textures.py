"""Tileable textures for the cruise-ship set, drawn by code (CC0). python3 tools/cruise/textures.py <out dir>"""
import sys, os, numpy as np, cv2
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); N = 512
def fbm(seed, fx=4, fy=4, oct=5, n=N, m=N):
    r = np.random.default_rng(seed); a = np.zeros((m, n), np.float32); w = 1; t = 0
    for o in range(oct):
        x, y = min(fx << o, n), min(fy << o, m); g = r.random((y, x), np.float32); g = np.pad(g, 2, mode='wrap')
        sx, sy = n / x, m / y; X, Y = np.meshgrid((np.arange(n) + .5) / sx + 1.5, (np.arange(m) + .5) / sy + 1.5)
        a += w * cv2.remap(g, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC); t += w; w *= .55
    a /= t; return np.clip((a - a.mean()) / (a.std() * 5) + .5, 0, 1)
H = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
def ramp(v, *cs):
    c = np.stack([H(s) for s in cs]); p = np.clip(v, 0, 1) * (len(cs) - 1); i = np.minimum(p.astype(int), len(cs) - 2); f = (p - i)[..., None]; return c[i] * (1 - f) + c[i + 1] * f
mix = lambda a, b, m: a * (1 - m[..., None]) + b * m[..., None]
def save(name, img): cv2.imwrite(f'{OUT}/{name}.jpg', np.clip(img, 0, 255).astype(np.uint8)[..., ::-1], [1, 88])
def normal(name, h, k=3.):
    dx = (np.roll(h, 1, 1) - np.roll(h, -1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; n = np.dstack([dx, dy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); save(name, n * 127.5 + 127.5)
def orm(name, rough, metal): save(name, np.dstack([np.full_like(rough, 255), rough * 255, np.broadcast_to(metal, rough.shape) * 255]))
Y, X = np.mgrid[0:N, 0:N].astype(np.float32) / N; ss = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
# mahogany, grain along V
g = .6 * fbm(1, 24, 2, 4) + .4 * fbm(2, 4, 1, 3); pores = ss(.62, .8, fbm(3, 128, 6, 2)); wood = ramp(ss(.1, .9, g), '431b10', '5c2816', '6f331c', '7f4025')
wear = ss(.66, .85, fbm(4, 3, 3)); save('mahogany_c', mix(wood * (1 - .35 * pores[..., None]), H('9a6a45'), wear * .18)); normal('mahogany_n', -pores * .5 + g * .3, 1.6); orm('mahogany_orm', .38 + .25 * fbm(5, 4, 4) + .15 * wear, 0)
# aged brass
p = fbm(6, 4, 4, 6); save('brass_c', mix(ramp(p, '7d5c2b', '977239', 'a98343', 'b99350'), H('3d3320'), ss(.65, .95, fbm(7, 5, 5)) * .4)); orm('brass_orm', .28 + .4 * fbm(8, 5, 5), .5)
# steel, brushed across U
b = fbm(9, 3, 160, 2); s = fbm(10, 3, 3, 6); save('steel_c', ramp(.5 * b + .5 * s, '7b7f80', '9a9e9e', 'b1b4b3')); orm('steel_orm', .3 + .35 * s + .1 * b, .35)
def painted(name, base, dark, under, seed, chips=.8, rough=.5):
    a = fbm(seed, 3, 3, 5); d = fbm(seed + 1, 6, 6, 6); ch = ss(chips, chips + .03, d); c = mix(ramp(a, dark, base, base), H(under), ch); save(name + '_c', c); orm(name + '_orm', rough + .2 * a + .25 * ch, 0)
painted('cream', 'e2d7bd', 'c3b491', '8a7a5c', 20, .93, .55); painted('locker', '7d857a', '656d63', '6b3e22', 24, .87, .5); painted('enamel_red', 'b3231d', '8c1712', '3a211b', 28, .9, .35)
# cloth
t = fbm(30, 6, 6, 5); weave = (np.sin(X * N * np.pi / 2) * .5 + np.sin(Y * N * np.pi / 2) * .5)
save('velvet_c', ramp(t, '4c0810', '760f1b', '8e1a26')); save('linen_c', ramp(t, 'cfc4ad', 'e3dac7', 'eee8da') + 5 * weave[..., None]); save('canvas_c', ramp(t, 'a59a80', 'bfb398', 'cfc5ac') + 9 * weave[..., None])
# red damask for table skirts: mirrored leaves
def damask(name, a, b):
    r = np.zeros((N, N), np.float32)
    for cx, cy in ((.25, .25), (.75, .75)):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                u, v = np.abs(X - cx - dx), Y - cy - dy; th = np.arctan2(v, u); d = np.hypot(u, v); r = np.maximum(r, ss(.012, 0, np.abs(d - .13 - .06 * np.cos(th * 6)))); r = np.maximum(r, ss(.0, -.01, d - .05 - .035 * np.cos(th * 8))); r = np.maximum(r, ss(.01, 0, np.abs(d - .225 - .02 * np.cos(th * 10))))
    save(name, mix(ramp(t, a, a) * (.85 + .3 * t[..., None]) + 3 * weave[..., None], H(b), r * .75))
damask('damask_red_c', '6a101a', 'a5642f'); damask('carpet_red_c', '701019', 'b06a3a')
# white tile, one image = 4 x 4 tiles
q = np.minimum(np.abs((X * 4) % 1 - .5), 9); w = np.minimum(np.abs((Y * 4) % 1 - .5), 9); e = np.maximum(q, w); gr = ss(.47, .485, e); per = np.random.default_rng(3).random((4, 4))[(Y * 4).astype(int) % 4, (X * 4).astype(int) % 4]
save('tile_c', mix(ramp(.6 * per + .4 * s, 'd3c9b0', 'e2dac6', 'ece6d6'), H('8d8064'), gr)); normal('tile_n', -gr, 2); orm('tile_orm', .2 + .5 * gr, 0)
# trunk leather and battens
save('trunk_c', ramp(.5 * fbm(40, 4, 4, 6) + .5 * fbm(41, 2, 30, 3), '3e2213', '6b3d20', '87522c')); save('foliage_c', ramp(.6 * fbm(42, 40, 2, 2) + .4 * t, '1f3a16', '375a24', '557a35')); save('dark_c', ramp(t, '16120f', '241c17', '332a22'))
# single pictures (not tiled)
def picture(name, w, h, f): im = np.zeros((h, w, 3), np.uint8); im[:] = 0; im = f(im, w, h); cv2.imwrite(f'{OUT}/{name}.jpg', np.clip(im, 0, 255).astype(np.uint8)[..., ::-1], [1, 90])
def seascape(im, w, h):
    y = np.linspace(0, 1, h)[:, None] * np.ones((1, w)); x = np.linspace(0, 1, w)[None] * np.ones((h, 1)); hor = .52
    cl = cv2.resize(fbm(50, 3, 5, 6), (w, h)); sky = ramp(np.clip(y / hor, 0, 1), '4f8196', '8fb4b8', 'd9cfae', 'e6d3a4'); sky = mix(sky, H('f3ead2'), ss(.5, .72, cl) * ss(.5, .1, np.abs(y - .22)) * .95)
    d = np.clip((y - hor) / (1 - hor), 1e-3, 1); wav = np.sin((1 / (d + .09)) * 9 + 5 * cv2.resize(fbm(51, 4, 4, 4), (w, h)) * (1 + 3 * d) + x * 4); sea = ramp(d, '3c7480', '2c6e78', '1f5b66', '4a8f8b'); sea = mix(sea, H('e9ecdc'), ss(.86, 1, wav) * ss(.02, .5, d) * .75); sea = mix(sea, H('cbb383'), ss(.86, .93, y + .06 * (x - .5) + .012 * np.sin(x * 20)))
    im = np.where((y < hor)[..., None], sky, sea).astype(np.float32); hy = int(h * hor)   # a plain little steamer
    c = (int(w * .62), hy); cv2.fillPoly(im, [np.array([(c[0] - 46, hy - 9), (c[0] + 50, hy - 9), (c[0] + 40, hy + 6), (c[0] - 38, hy + 6)])], (58, 46, 42)); cv2.rectangle(im, (c[0] - 26, hy - 18), (c[0] + 26, hy - 9), (222, 208, 176), -1); [cv2.rectangle(im, (c[0] + k, hy - 34), (c[0] + k + 7, hy - 18), (138, 58, 40), -1) for k in (-14, 6)]; sm = np.zeros((h, w), np.float32); [cv2.circle(sm, (c[0] - 10 - i * 7, hy - 38 - i * 3), 5 + i, .5 - i * .045, -1) for i in range(10)]; im = mix(im, H('8f8a80'), cv2.GaussianBlur(sm, (0, 0), 6))
    st = cv2.resize(fbm(52, 90, 60, 2), (w, h)); a = cv2.resize(fbm(53, 3, 3, 5), (w, h)); im = im * (.86 + .28 * st[..., None]); return mix(im, H('7c6a48'), ss(.6, .95, a) * .4)
picture('seascape_c', 512, 768, seascape)
def layout(im, w, h):     # original betting layout: colour cells and pips, no numerals
    im = ramp(cv2.resize(t, (w, h)), '0e4a34', '14593f', '1c6749').astype(np.float32); L = (226, 208, 160); x0, y0, cw, ch = 300, 92, 52, 70
    for i in range(12):
        for j in range(3):
            a = (x0 + i * cw, y0 + j * ch); cv2.ellipse(im, (a[0] + cw // 2, a[1] + ch // 2), (17, 25), 0, 0, 360, (150, 28, 30) if (i * 3 + j * 5 + i // 4) % 2 else (24, 22, 22), -1, cv2.LINE_AA); cv2.rectangle(im, a, (a[0] + cw, a[1] + ch), L, 2)
    for i in range(3): cv2.rectangle(im, (x0 + i * 4 * cw, y0 + 3 * ch), (x0 + (i + 1) * 4 * cw, y0 + 3 * ch + 44), L, 2); [cv2.circle(im, (int(x0 + i * 4 * cw + 104 + (k - i / 2) * 24), y0 + 3 * ch + 22), 6, L, -1, cv2.LINE_AA) for k in range(i + 1)]
    for i in range(6):
        a = (x0 + i * 2 * cw, y0 + 3 * ch + 44); cv2.rectangle(im, a, (a[0] + 2 * cw, a[1] + 48), L, 2); m = (a[0] + cw, a[1] + 24)
        if i in (2, 3): cv2.fillPoly(im, [np.array([(m[0] - 26, m[1]), (m[0], m[1] - 14), (m[0] + 26, m[1]), (m[0], m[1] + 14)])], (150, 28, 30) if i == 2 else (24, 22, 22), cv2.LINE_AA)
    cv2.rectangle(im, (14, 14), (w - 14, h - 14), L, 2); return im
picture('roulette_felt_c', 1024, 512, layout)
def reels(im, w, h):
    im = np.full((h, w, 3), (236, 226, 200), np.float32); cw = w // 3
    def star(c, r, col): cv2.fillPoly(im, [np.array([(c[0] + (r if k % 2 == 0 else r * .45) * np.sin(k * np.pi / 5), c[1] - (r if k % 2 == 0 else r * .45) * np.cos(k * np.pi / 5)) for k in range(10)]).astype(int)], col, cv2.LINE_AA)
    for i in range(3):
        for j in range(3):
            c = (cw * i + cw // 2, int(h * (.5 + (j - 1) * .52))); k = (i + j * 2) % 3
            if k == 0: star(c, 30, (178, 36, 32))
            elif k == 1: cv2.circle(im, c, 25, (214, 150, 40), -1, cv2.LINE_AA); cv2.circle(im, c, 14, (240, 200, 90), -1, cv2.LINE_AA)
            else: cv2.fillPoly(im, [np.array([(c[0] - 30, c[1]), (c[0], c[1] - 26), (c[0] + 30, c[1]), (c[0], c[1] + 26)])], (30, 92, 74), cv2.LINE_AA)
        cv2.rectangle(im, (cw * i, 0), (cw * i + 5, h), (30, 24, 20), -1)
    return im * (1 - .55 * np.abs(np.linspace(-1, 1, h)) ** 2.5)[:, None, None]
picture('reels_c', 384, 192, reels)
def wheel(im, w, h):
    y, x = np.mgrid[0:h, 0:w]; dx, dy = (x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1; r = np.hypot(dx, dy); a = (np.arctan2(dy, dx) / (2 * np.pi) % 1) * 37; k = a.astype(int); c = ramp(cv2.resize(g, (w, h)), '4a1f10', '7a3a20', '94502c')
    pk = (r > .56) & (r < .86); c[pk] = np.where((k[pk] % 2 == 0)[:, None], (146, 26, 28), (22, 20, 20)); c[pk & (k == 0)] = (22, 96, 62); line = pk & (np.minimum(a % 1, 1 - a % 1) * r < .035); c[line] = (196, 160, 90)
    for q in (.56, .7, .86): c[np.abs(r - q) < .012] = (196, 160, 90)
    return c.astype(np.float32)
picture('roulette_wheel_c', 512, 512, wheel)
print(sorted(os.listdir(OUT)))
