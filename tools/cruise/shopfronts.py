"""The four lit shop windows of the liner's street and the cream wall panels (#155). python3 tools/cruise/shopfronts.py [tex] [name ...]
A window is a real cabinet: painted back, shelves, and every bottle, bust, bag and suit is a rounded shell wearing its own piece of the reference photo
docs/refs/cruise/shop_windows.jpg. `tex` redraws shop_front_<k>_c.jpg first (shop_window_<k>_c.jpg is the flat photo, the ad board still wears it): photo left, painted back (shelves and goods gone) right, gilt sign below.
Item rows are read off the photo in its own pixels, 0..308 across and 0..716 down (see CROPS)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import *; import kit
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '../../styles/modern/realistic'); sn, cs, pi, lin = np.sin, np.cos, np.pi, np.linspace
MATS['CreamPanel'] = dict(c='cream_panel_c', r=.55, m=1.6); MATS['GreenMarble'] = dict(c='green_marble_c', r=.25, m=1.2)
# the game shares materials by name, and Window<k> belongs to the ad board and the bar shelf, so these need a name of their own
for i in range(4): MATS[f'ShopFront{i}'] = dict(c=f'shop_front_{i}_c', r=.35, em=(.55, .55, .55), et=f'shop_front_{i}_c')
W, HT = 1.6, 3.4
CROPS = [(16, 324), (362, 648), (690, 1000), (1022, 1330)]; NAMES = ['jewels', 'bar', 'clothes', 'perfume']; SIGNS = ['JEWELLER', 'WINES & SPIRITS', 'GOWNS & TAILORING', 'PARFUMERIE']
TW, TH, PW, BX, FH = 512, 1024, 320, 328, 896          # sheet; photo width, x of the painted back, height of both
B0 = 30                                                # the painted back: 0..30 is the side cheek, 30..240 the back wall

# ---------- textures
def draw_textures():
    import cv2
    from PIL import Image, ImageDraw, ImageFont
    ref = cv2.imread(os.path.join(HERE, '../../docs/refs/cruise/shop_windows.jpg'))[..., ::-1].astype(np.float32); ss = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    def noise(seed, fx, fy, w=240, h=716, o=4):
        r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); k = 1.
        for i in range(o): a += k * cv2.resize(r.standard_normal((int(fy * 2 ** i) + 2, int(fx * 2 ** i) + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); k *= .55
        return a / a.std()
    Y, X = np.mgrid[0:716, 0:240].astype(np.float32); C = lambda *c: np.array(c, np.float32); bx = lambda n: (X - B0) / (240 - B0) * n   # photo column shown at each back column
    def cols(P, y0, y1):                               # stretch a clean band of the photo down the whole height, mirrored so that it has no seam
        n = y1 - y0; q = (Y / 1.0) % (2 * n); q = np.where(q < n, q, 2 * n - 1 - q) + y0; return cv2.remap(P, bx(P.shape[1] - 1).astype(np.float32), q.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for k, (a, b) in enumerate(CROPS):
        P = ref[22:738, a:b]; n = P.shape[1]; side = X < B0
        if k == 0:
            fold = .5 + .5 * sn(X / 7.5 + .8 * noise(1, 2, 2)); lamp = sum(np.exp(-((bx(1) - c) / .13) ** 2) for c in (.24, .5, .76)); sh = .55 + .5 * lamp * np.exp(-(((Y + 32) % 160) - 80) ** 2 / 3500) + .12 * noise(2, 6, 9)
            B = C(84, 10, 20) * (sh * (.72 + .28 * fold))[..., None]; g = np.repeat(cv2.remap(P[62:78].mean(0, keepdims=True), bx(307).astype(np.float32)[:1], np.zeros((1, 240), np.float32), cv2.INTER_LINEAR), 716, 0) * (.7 + .3 * lamp)[..., None]
            for c in (22, 288): B = np.where((np.abs(bx(308) - c) < 8)[..., None], g * .9, B)
            for c in (85, 227): B = np.where((np.abs(bx(308) - c) < 2.2)[..., None], C(104, 70, 44) * (.65 + .35 * (Y % 9 < 5))[..., None], B)
        elif k == 1:                                    # a dim mirror that gives back the bottles, amber light down both sides
            B = cv2.GaussianBlur(cv2.remap(P[:, ::-1], bx(n - 1).astype(np.float32), Y, cv2.INTER_LINEAR), (0, 0), 5) * .5 + C(16, 11, 8); u = np.minimum(bx(1), 1 - bx(1)); B *= .8; g = ss(.10, .02, u); B = B * (1 - g[..., None]) + C(255, 214, 138) * g[..., None]; B += C(110, 68, 24) * (np.exp(-((Y % 119) - 8) ** 2 / 260) * .7)[..., None]
        elif k == 2:
            m1, m2, m3 = (P[a:b].mean(0) for a, b in ((190, 204), (128, 162), (196, 214))); xx = np.arange(n)[:, None]; row = np.where((xx < 58) , m1, np.where(xx < 262, m2, m3)); row = row + .5 * (row - cv2.GaussianBlur(row[None], (0, 0), 3)[0]); B = cv2.remap(row[None].astype(np.float32), bx(n - 1).astype(np.float32), Y * 0, cv2.INTER_LINEAR) * (1 + .06 * noise(5, 12, 2))[..., None]; w2 = cv2.remap(P, (108 + (bx(310) - 88) * .68).astype(np.float32), (172 + np.abs((Y % 60) - 30)).astype(np.float32), cv2.INTER_LINEAR); B = np.where((np.abs(bx(310) - 150) < 62)[..., None], w2, B)
            for y0 in (330, 420, 470, 560, 590): B = np.where(((np.abs(bx(310) - 150) < 62) & (np.abs(Y - y0) < 2.5))[..., None], C(190, 120, 84), B); B = np.where(((np.abs(bx(310) - 150) < 62) & (np.abs(Y - y0 - 5) < 2.5))[..., None], B * .45, B)
            B = B * (.86 - .42 * Y / 716)[..., None]
        else:
            B = cols(P, 78, 132); f = (Y < 78)[..., None]; top = cv2.remap(P, bx(n - 1).astype(np.float32), Y, cv2.INTER_LINEAR); B = np.where(f, top, B)
            for y0 in (203, 353, 516): B = B * (1 - .32 * np.exp(-np.maximum(Y - y0, 0) / 26) * (Y > y0))[..., None]
        if k == 3: B = B * C(.86, .80, .72)
        ch = [C(70, 30, 22), C(236, 184, 112), C(66, 28, 15), C(168, 130, 82)][k]; B = np.where(side[..., None], ch * (.8 + .35 * sn(np.clip(X / B0, 0, 1) * pi) + .05 * noise(9, 6, 2))[..., None], B)
        S = np.zeros((TH, TW, 3), np.float32); up = cv2.resize(P, (PW, FH), interpolation=cv2.INTER_CUBIC); up = up + .55 * (up - cv2.GaussianBlur(up, (0, 0), 1.4)); S[:FH, :PW] = up; S[:FH, PW:BX] = up[:, -1:]
        b2 = cv2.resize(B, (TW - BX, FH), interpolation=cv2.INTER_CUBIC); S[:FH, BX:] = b2; S[:FH, BX - 4:BX] = b2[:, :1]
        # gilt letters on dark glass
        q = 4; hh = TH - FH - 8; im = Image.new('L', (TW * q, hh * q), 0); d = ImageDraw.Draw(im); t = SIGNS[k]; size = 74 * q
        while True:
            f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf', size); gap = size * .07; ws = [d.textlength(c, font=f) for c in t]; tw = sum(ws) + gap * (len(t) - 1)
            if tw < (TW - 72) * q: break
            size -= q
        x = (TW * q - tw) / 2
        for c, w in zip(t, ws): d.text((x, hh * q * .5), c, 255, font=f, anchor='lm'); x += w + gap
        L = np.array(im.resize((TW, hh), Image.LANCZOS), np.float32) / 255; yy, xx = np.mgrid[0:hh, 0:TW].astype(np.float32); e = np.minimum(np.minimum(xx, TW - 1 - xx) , np.minimum(yy, hh - 1 - yy)); line = ss(1.2, .4, np.abs(e - 9)) + .7 * ss(.9, .2, np.abs(e - 14))
        gold = C(236, 186, 92) * (1.12 - .5 * np.abs(yy / hh - .42))[..., None] + C(60, 52, 40) * ss(.05, 0, np.abs(yy / hh - .40))[..., None]; bg = [C(52, 8, 14), C(16, 34, 27), C(18, 22, 40), C(44, 26, 16)][k] * (1 + .35 * (1 - yy / hh))[..., None]
        shd = np.roll(L, (2, 2), (0, 1)); g = bg * (1 - .75 * shd[..., None]); m = np.clip(L + line, 0, 1)[..., None]; S[FH + 8:] = g * (1 - m) + gold * m; S[FH:FH + 8] = S[FH + 8:FH + 9]
        cv2.imwrite(os.path.join(ROOT, f'tex/shop_front_{k}_c.jpg'), np.clip(S, 0, 255).astype(np.uint8)[..., ::-1], [1, 86]); print('texture', k, os.path.getsize(os.path.join(ROOT, f'tex/shop_front_{k}_c.jpg')))

# ---------- mouldings: only the faces one can see
def mould(m, mat, x0, y0, x1, y1, prof, ang=40):
    """a mitred frame; prof = [(inset, z) ...] from the outside in"""
    k = MATS[mat].get('m', 1); R = [[(x0 + i, y0 + i, z), (x1 - i, y0 + i, z), (x1 - i, y1 - i, z), (x0 + i, y1 - i, z)] for i, z in prof]; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(prof), axis=0), axis=1))] / k; Q, U = [], []
    for s in range(4):
        a, b = s, (s + 1) % 4; ax = 0 if s % 2 == 0 else 1; o = m.rng.random(2)
        for i in range(len(R) - 1): P = [R[i][a], R[i][b], R[i + 1][b], R[i + 1][a]]; Q.append(P); U.append([(o[0] + c[j], o[1] + p[ax] / k) for p, j in zip(P, (i, i, i + 1, i + 1))])
    m.quads(mat, Q, U, ang)
def face(m, mat, x0, y0, x1, y1, z, k=None, along=None):
    k = k or MATS[mat].get('m', 1); o = m.rng.random(2); f = lambda x, y: (o[0] + (y if along == 'x' else x) / k, o[1] + (x if along == 'x' else y) / k); q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; m.quads(mat, [[(x, y, z) for x, y in q]], [[f(x, y) for x, y in q]])
def block(m, mat, x0, y0, x1, y1, z0, z1, c=.006): mould(m, mat, x0, y0, x1, y1, [(0, z0), (0, z1 - c), (c, z1)], 50); face(m, mat, x0 + c, y0 + c, x1 - c, y1 - c, z1, along='x' if x1 - x0 > y1 - y0 else 'y')
def run(m, mat, prof, x0=-W / 2, x1=W / 2, ang=40, ends=False):
    """a profile [(y, z) ...] from bottom to top, drawn along x"""
    k = MATS[mat].get('m', 1); p = np.array(prof, float); c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] / k + m.rng.random(); o = m.rng.random(); m.grid(mat, [[(x0, y, z), (x1, y, z)] for y, z in prof], uv=np.array([[(q, o + x0 / k), (q, o + x1 / k)] for q in c]), ang=ang)

# ---------- goods
class Case:
    def __init__(s, m, k): s.m, s.k, s.mat, s.n = m, k, f'ShopFront{k}', CROPS[k][1] - CROPS[k][0]
    def ph(s, x, y): return np.stack([np.asarray(x, float) / s.n * PW / TW, 1 - np.asarray(y, float) / 716 * FH / TH], -1)       # photo pixel -> uv (v up, kit turns it over)
    def bk(s, x, y): return np.stack([(BX + np.asarray(x, float) / 240 * (TW - BX)) / TW, 1 - np.asarray(y, float) / 716 * FH / TH], -1)
    def quad(s, P, uv): s.m.quads(s.mat, [P], [uv])
    def item(s, rows, x, y, sc, z, D=.05, flat=False, cx=None, seg=4, cap=False, ang=70):
        """a shell: rows [(photo y, left, right) ...] from the top down; stands with its foot at (x, y), rounded towards the viewer from z to z + D"""
        r = np.array(rows, float); yb = r[-1, 0]; cx = (r[:, 1].min() + r[:, 2].max()) / 2 if cx is None else cx; r = r[::-1]; P, U = [], []
        if flat: u, d = np.array([-1, -1, -.9, .9, 1, 1]), np.array([0, .75, 1, 1, .75, 0])
        else: t = lin(-pi / 2, pi / 2, seg + 1); u, d = sn(t), cs(t)
        L = [(q, D * min(1, (q[2] - q[1]) / max((r[:, 2] - r[:, 1]).max(), 1e-6) * 1.15) if not flat else D) for q in r]
        if cap: q = L[-1][0]; L.append((np.array([q[0], (q[1] + q[2]) / 2 - .5, (q[1] + q[2]) / 2 + .5]), .0))
        for q, dd in L: c, h = (q[1] + q[2]) / 2, (q[2] - q[1]) / 2; px = c + u * h * .97; P.append(np.stack([x + (c + u * h - cx) * sc, np.full(len(u), y + (yb - q[0]) * sc), z + dd * d], 1)); U.append(s.ph(px, np.full(len(u), q[0])))
        s.m.grid(s.mat, P, uv=np.array(U), ang=ang)
    def bottle(s, b, x, y, sc, z, D=.04, cap=False): cx, w, nw, yt, yn, ys, yb = b; s.item([(yt, cx - nw, cx + nw), (yn, cx - nw, cx + nw), (ys, cx - w, cx + w), (yb, cx - w, cx + w)], x, y, sc, z, D, cx=cx, cap=cap)
    def sym(s, cx, rows, x, y, sc, z, D=.04, **kw): s.item([(a, cx - w, cx + w) for a, w in rows], x, y, sc, z, D, cx=cx, **kw)
    def handle(s, x0, x1, top, base, t, x, y, sc, z, cx, yb, seg=7):
        """a flat bow between two feet"""
        a = lin(pi, 0, seg); c, h = (x0 + x1) / 2, (x1 - x0) / 2; P, U = [], []
        for k in (0, t): px, py = c + cs(a) * (h - k), base - sn(a) * (base - top - k); P.append(np.stack([x + (px - cx) * sc, y + (yb - py) * sc, np.full(seg, z)], 1)); U.append(s.ph(px, py))
        s.m.grid(s.mat, P[::-1], uv=np.array(U[::-1]))
    def cabinet(s, ox, y0, y1, z0, z1, soffit, floor, bx=.03):
        """back wall, two cheeks, soffit with its lamps and the floor. soffit, floor = photo rows (front, back)"""
        ix = ox - bx; yt, yb = y1 - .07, y0; f, b = soffit; n = s.n
        s.quad([(-ix, yb, z0), (ix, yb, z0), (ix, yt, z0), (-ix, yt, z0)], [s.bk(B0 + 1, 712), s.bk(239, 712), s.bk(239, 55), s.bk(B0 + 1, 55)])
        s.quad([(-ox, y1, z1), (-ix, yt, z0), (ix, yt, z0), (ox, y1, z1)], [s.ph(3, f), s.ph(20, b), s.ph(n - 20, b), s.ph(n - 3, f)])
        s.quad([(-ox, y0, z1), (ox, y0, z1), (ix, y0, z0), (-ix, y0, z0)], [s.ph(3, floor[0]), s.ph(n - 3, floor[0]), s.ph(n - 22, floor[1]), s.ph(22, floor[1])])
        for g in (-1, 1): q = [(g * ox, y0, z1), (g * ix, y0, z0), (g * ix, yt, z0), (g * ox, y1, z1)]; uv = [s.bk(3, 710), s.bk(B0 - 3, 710), s.bk(B0 - 3, 60), s.bk(3, 60)]; s.quad(q if g < 0 else q[::-1], uv if g < 0 else uv[::-1])
    def shelf(s, y, ox, z0, z1, t, top, edge):
        """a slab; top and edge = photo row bands"""
        n = s.n; a, b = top; P = lambda yy, flip: [(-ox, yy, z1), (ox, yy, z1), (ox, yy, z0), (-ox, yy, z0)]; uv = [s.ph(8, a), s.ph(n - 8, a), s.ph(n - 14, b), s.ph(14, b)]
        if y < 2.0: s.quad(P(y, 0), uv)
        if y > 1.0: s.quad(P(y - t, 0)[::-1], uv[::-1])
        s.quad([(-ox, y - t, z1), (ox, y - t, z1), (ox, y, z1), (-ox, y, z1)], [s.ph(8, edge[1]), s.ph(n - 8, edge[1]), s.ph(n - 8, edge[0]), s.ph(8, edge[0])])

def jewels(c):
    Z0, Z1 = .02, .165; c.cabinet(.605, .655, 2.85, Z0, Z1, (2, 52), (706, 660)); K = .0037; Y = [2.27, 1.76, 1.235, .665]; X = lambda px: (px - 154) * .00385
    for y in Y[:3]: c.shelf(y, .59, Z0, .15, .012, (206, 221), (201.5, 204))
    B = [[(126, 31, 52), (132, 30, 54), (137, 20, 58), (143, 23, 66), (165, 31, 67), (200, 40, 64)], [(113, 238, 265), (120, 236, 268), (131, 224, 283), (137, 219, 284), (152, 217, 277), (175, 223, 266), (195, 238, 248)],
         [(250, 53, 78), (258, 50, 80), (271, 31, 90), (281, 36, 98), (300, 43, 98), (325, 53, 90), (338, 65, 80)], [(247, 144, 167), (256, 140, 170), (268, 122, 186), (276, 119, 191), (295, 122, 187), (320, 133, 176), (337, 146, 165)], [(250, 234, 258), (259, 229, 262), (271, 215, 280), (282, 213, 275), (305, 217, 266), (328, 226, 255), (339, 234, 246)],
         [(392, 46, 76), (401, 42, 80), (413, 26, 90), (425, 33, 95), (450, 43, 95), (470, 51, 88), (486, 62, 78)], [(391, 238, 264), (401, 234, 268), (413, 220, 284), (425, 217, 278), (450, 219, 270), (472, 227, 258), (485, 234, 247)],
         [(550, 52, 78), (564, 48, 82), (574, 30, 93), (590, 36, 97), (615, 45, 95), (635, 55, 86), (646, 66, 80)], [(550, 237, 262), (564, 232, 268), (574, 218, 282), (590, 215, 276), (615, 219, 266), (635, 227, 254), (645, 234, 246)]]
    for i, px, r in ((0, 45, 0), (1, 254, 0), (2, 65, 1), (3, 155, 1), (4, 246, 1), (5, 63, 2), (6, 250, 2), (7, 66, 3), (8, 246, 3)): c.item(B[i], X(px), Y[r], K, .035, .07)
    def it(rows, r, z=.075, D=.035, lift=0, x=None, **kw): q = np.array(rows, float); c.item(rows, X((q[:, 1].min() + q[:, 2].max()) / 2 if x is None else x), Y[r] + lift, K, z, D, **kw)
    it([(127, 146, 163), (140, 150, 159), (146, 140, 169), (161, 136, 173), (177, 141, 168), (187, 150, 159), (196, 142, 168), (202, 133, 176)], 0); it([(157, 80, 90), (167, 78, 92), (173, 72, 99), (184, 71, 101), (194, 76, 98), (199, 82, 93)], 0, D=.02); it([(162, 199, 206), (168, 197, 208), (180, 192, 213), (191, 198, 207)], 0, D=.02)
    it([(304, 196, 206), (313, 193, 206), (326, 188, 211), (337, 192, 208), (345, 196, 204), (353, 189, 212)], 1); it([(307, 20, 41), (325, 21, 46), (341, 21, 46), (353, 28, 54)], 1, flat=True); it([(310, 100, 120), (330, 100, 120), (346, 106, 114), (353, 101, 119)], 1, D=.015); it([(317, 264, 287), (340, 262, 287), (353, 258, 288)], 1, flat=True)
    it([(459, 105, 208), (482, 102, 210), (513, 99, 212)], 2, .045, .06, flat=True); it([(482, 101, 209), (500, 97, 212), (513, 97, 212)], 2, .10, .045, flat=True); it([(394, 148, 164), (404, 143, 168), (412, 139, 173), (426, 137, 176), (442, 142, 172), (451, 135, 177), (461, 133, 178)], 2, .05, .045, .2)
    for a in ([(418, 108, 129), (440, 108, 129), (452, 114, 123), (461, 111, 126)], [(430, 184, 201), (445, 184, 201), (461, 184, 200)]): it(a, 2, .06, .015, .2)
    it([(460, 15, 45), (488, 16, 46), (500, 18, 56), (510, 20, 57)], 2, .085, .05, flat=True); it([(460, 264, 293), (490, 264, 292), (500, 253, 293), (510, 253, 290)], 2, .085, .05, flat=True); it([(499, 64, 90), (514, 64, 90)], 2, .10, .03); it([(499, 220, 246), (514, 220, 246)], 2, .10, .03)
    it([(608, 108, 204), (650, 102, 208), (662, 102, 208)], 3, .045, .06, flat=True); it([(661, 100, 210), (688, 99, 210), (701, 100, 210)], 3, .10, .05, flat=True); it([(536, 152, 160), (550, 146, 166), (556, 134, 178), (570, 132, 179), (595, 136, 176), (603, 132, 179), (615, 130, 180)], 3, .05, .045, .19)
    it([(632, 18, 52), (668, 20, 52), (683, 22, 69), (696, 34, 64)], 3, .085, .06, flat=True); it([(630, 259, 294), (665, 259, 292), (683, 244, 292), (695, 262, 288)], 3, .085, .06, flat=True)

def bar(c):
    Z0, Z1 = .02, .165; c.cabinet(.605, .655, 2.85, Z0, Z1, (18, 54), (688, 696)); K = .0037; Y = [2.475, 2.115, 1.755, 1.395, 1.035, .67]; X = lambda px: (px - 143) * .00415
    for y in Y[:5]: c.shelf(y, .59, Z0, .15, .02, (143, 156), (135, 141.5))
    R = [([(26, 11, 4.5, 60, 80, 94), (53, 11, 4.5, 64, 84, 98), (79.5, 11, 4.5, 61, 82, 95), (106, 12, 4.5, 69, 90, 101), (177, 12, 4.5, 68, 90, 102), (204, 12, 4.5, 70, 90, 102), (230, 11, 4.5, 64, 85, 97), (258, 11, 4.5, 60, 82, 95)], 134, [(68, 4), (75, 9), (81, 5), (87, 9), (92, 5), (100, 13), (118, 18), (134, 19)]),
         ([(23, 12, 4.5, 167, 186, 200), (52, 12, 4.5, 169, 188, 202), (78, 12, 5, 175, 194, 206), (106, 14, 5, 176, 196, 207), (177, 13, 5, 174, 190, 204), (205, 13, 4.5, 179, 194, 206), (232, 12, 5, 169, 188, 203), (259, 12, 4.5, 165, 186, 202)], 245, [(168, 5), (176, 8), (183, 5), (188, 8), (194, 6), (201, 14), (224, 19), (245, 19)]),
         ([(23, 12, 4.5, 275, 291, 306), (52, 12.5, 5, 278, 296, 312), (78, 13, 4.5, 277, 296, 314), (106, 14, 8, 289, 298, 310), (177, 13, 5, 280, 296, 312), (205, 13, 4.5, 272, 294, 308), (230, 13, 5, 280, 296, 310), (258, 14, 5, 283, 296, 312)], 355, [(286, 7), (294, 8), (300, 5), (304, 8), (311, 14), (332, 18), (355, 19)]),
         ([(24, 14, 4.5, 386, 400, 426), (54, 13, 5, 389, 404, 424), (81, 13, 5, 380, 398, 414), (108, 12, 6, 392, 404, 414), (175, 12, 4.5, 386, 402, 416), (201, 12, 6, 384, 402, 414), (229, 12, 4.5, 386, 402, 418), (260, 14, 7, 396, 405, 420)], 467, [(380, 5), (388, 8), (396, 4), (401, 8), (408, 6), (419, 14), (440, 16), (467, 17)]), None,
         ([(22, 12, 5, 602, 622, 634), (51, 11, 5, 602, 620, 634), (80, 12, 5, 598, 618, 632), (108, 13, 4.5, 607, 626, 640), (174, 13, 5, 601, 618, 636), (203, 12, 5, 594, 616, 634), (232, 12, 4.5, 599, 618, 634), (260, 13, 5, 604, 620, 636)], 690, [(600, 7), (612, 6), (622, 9), (640, 15), (662, 18), (690, 17)])]
    for i, r in enumerate(R):
        if r is None: continue
        for j, b in enumerate(r[0]): c.bottle((*b, r[1]), X(b[0]), Y[i], K, .055 + .02 * ((i + j) % 2), .045, cap=i > 3)
        c.sym(142, r[2], X(142), Y[i], K, .06, .06, cap=i > 3)
    for cx, w, nw, yt, yn, ys, yb, j in ((112, 13, 4.5, 488, 508, 532, 572, 0), (142, 14, 5, 488, 508, 530, 575, 1), (175, 13, 5, 505, 516, 534, 575, 0)): c.bottle((cx, w, nw, yt, yn, ys, yb), X(cx), Y[4], K, .055 + .02 * j, .045, cap=True)
    for cx, g in ((27, [(507, 11), (510, 2.5), (526, 3), (541, 12), (577, 15)]), (55, [(518, 13), (521, 2.5), (530, 5), (543, 13), (577, 13)]), (206, [(528, 11), (531, 2.5), (539, 4), (548, 12), (577, 13)]), (233, [(524, 11), (527, 2.5), (539, 5), (551, 13), (577, 13)]), (259, [(517, 11), (520, 2.5), (535, 5), (551, 11), (577, 9)])): c.sym(cx, g, X(cx), Y[4], K, .07, .05, seg=4)
    c.sym(83, [(526, 11), (577, 14)], X(83), Y[4], K, .07, .05)
    for y in Y: rod(c.m, 'Brass', -.595, .595, y + .062, .153, .0045)
def rod(m, mat, x0, x1, y, z, r):
    a = np.array([-.5, .5, 1.5]) * pi / 2; m.grid(mat, [[(x0, y + r * sn(t), z + r * cs(t)), (x1, y + r * sn(t), z + r * cs(t))] for t in lin(-pi / 2, pi / 2, 4)], ang=80)

def clothes(c):
    Z0, Z1 = .02, .165; c.cabinet(.605, .655, 2.85, Z0, Z1, (2, 48), (706, 662)); K = .0036; Y0 = .662; X = lambda px: (px - 153) * .0037
    def it(rows, z, D, yb=None, **kw): q = np.array(rows, float); cx = (q[:, 1].min() + q[:, 2].max()) / 2; c.item(rows, X(cx), Y0 + (704 - q[-1, 0]) * K, K, z, D, cx=cx, **kw)
    for g in (-1, 1):                                  # side curtains in deep folds, held back towards the wall below
        n = 13; u = lin(0, 1, n); P, U = [], []
        for y, w in ((.66, .22), (1.45, .24), (2.2, .29), (2.80, .33)):
            P.append(np.stack([g * (.585 - u * w), np.full(n, y), .034 + .017 * cs(np.arange(n) * pi)], 1)[::-g]); U.append(c.bk(B0 + (207 - u * 57 if g > 0 else 3 + u * 57), np.full(n, 712 - (y - .66) / 2.19 * 655))[::-g])
        c.m.grid(c.mat, P, uv=np.array(U), ang=70)
    P, U = [], []                                      # the swag over the top
    for v in (1, .84, .66, .5, .33, .16, 0):
        px = lin(22, 280, 11); lo = 126 - ((px - 151) / 129) ** 2 * 66; py = 50 + (lo - 50) * v; P.append(np.stack([(px - 151) * .0043, 2.835 - (py - 50) * .0043, .05 + (.03 + .02 * (np.round(v * 6) % 2)) * np.sqrt(np.clip(1 - ((px - 151) / 135) ** 2, 0, 1)) * (.35 + .65 * sn(pi * min(v * .85 + .12, 1)))], 1)); U.append(c.ph(px, py))
    c.m.grid(c.mat, P, uv=np.array(U), ang=70)
    it([(622, 60, 120), (630, 40, 138), (637, 31, 148), (655, 30, 149), (673, 34, 146)], .045, .10, cap=True, seg=8); it([(620, 175, 245), (627, 163, 257), (633, 158, 262), (655, 158, 262), (671, 163, 258)], .045, .10, cap=True, seg=8)
    it([(168, 91, 100), (178, 89, 101), (193, 87, 100)], .07, .03)                                                          # suit
    it([(198, 78, 104), (208, 73, 108), (217, 58, 112), (227, 30, 139), (241, 21, 146), (285, 16, 153), (335, 15, 158), (365, 17, 159), (398, 23, 157)], .05, .085, seg=8)
    it([(396, 43, 140), (430, 45, 135), (490, 47, 129), (560, 49, 122), (606, 52, 117)], .05, .055, seg=6); it([(600, 53, 79), (620, 54, 80), (637, 55, 81), (649, 60, 78)], .07, .06); it([(600, 91, 118), (614, 93, 124), (626, 104, 137), (636, 121, 141)], .07, .055)
    it([(178, 205, 214), (190, 206, 214), (200, 206, 213)], .07, .03); it([(202, 199, 222), (212, 198, 226), (227, 195, 231), (238, 168, 262), (255, 163, 269), (274, 161, 273)], .05, .07, seg=6)   # gown
    it([(256, 170, 251), (283, 169, 251), (306, 177, 247), (326, 179, 243), (352, 171, 249), (392, 166, 257), (440, 166, 260), (500, 163, 266), (560, 159, 276), (597, 157, 280), (622, 159, 282)], .05, .085, seg=8)
    m = c.m
    for px, x0, x1 in ((40.5, 0, 90), (263.5, 208, 305)):                                                                   # two brass stands
        xx = X(px) + (.05 if px < 99 else 0); y = Y0 + (704 - 518) * K; m.lathe('Brass', [(.09, 0), (.085, .012), (.03, .035), (.012, .07), (.009, .1), (.009, y - Y0 - .03), (.02, y - Y0 - .012), (.095, y - Y0 - .010), (.095, y - Y0), (0, y - Y0)], 8, xx, Y0, .12, sz=.45)
    s = Y0 + (704 - 518) * K; c.item([(405, 243, 291), (413, 243, 291), (437, 243, 290)], X(267), s + .292, K, .085, .06, cx=267, seg=6, cap=True); c.item([(434, 238, 293), (441, 231, 300), (447, 232, 299), (455, 245, 275)], X(267), s + .227, K, .085, .075, cx=267, seg=6); m.cyl('Brass', X(265), s + .115, .11, .006, .23, 6)
    c.item([(500, 262, 288), (511, 232, 295), (520, 217, 293), (530, 213, 250), (540, 218, 240)], X(262), s - .079, K, .11, .055, cx=262, seg=4)
    xx = X(40.5) + .05; c.item([(476, 17, 24), (488, 6, 36), (498, 4, 42), (506, 9, 36)], xx - .045, s + .055, K, .10, .02, cx=23); c.item([(505, 10, 47), (522, 9, 46)], xx - .035, s, K, .09, .05, cx=28, flat=True); c.item([(484, 50, 75), (509, 50, 75), (519, 52, 82)], xx + .055, s, K, .09, .05, cx=66, flat=True)

def perfume(c):
    Z0, Z1 = .02, .165; c.cabinet(.605, .655, 2.85, Z0, Z1, (2, 52), (706, 690)); K = .0037; Y = [2.27, 1.76, 1.225, .665]; X = lambda px: (px - 152) * .00395
    for y in Y[:3]: c.shelf(y, .59, Z0, .15, .012, (207, 221), (201.5, 206))
    def s(cx, r, rows, lift=0, z=.06, D=.05, **kw): c.sym(cx, rows, X(cx), Y[r] + lift, K, z, D, cap=r > 1, **kw)
    def it(rows, r, z, D, lift=0, **kw): q = np.array(rows, float); cx = (q[:, 1].min() + q[:, 2].max()) / 2; c.item(rows, X(cx), Y[r] + lift, K, z, D, cx=cx, **kw); return X(cx), cx, q[-1, 0]
    def bag(rows, r, z, D, h, lift=0):
        x, cx, yb = it(rows, r, z, D, lift, flat=True); c.handle(*h, x, Y[r] + lift, K, z + D * .6, cx, yb)
    s(53.5, 0, [(139, 6), (148, 7), (155, 6), (163, 4), (173, 13), (186, 15.5), (201, 15)]); s(87, 0, [(140, 6), (150, 7), (160, 6), (166, 5), (175, 12), (201, 12)]); s(117, 0, [(144, 5), (151, 7), (159, 5), (167, 6), (172, 11), (182, 12.5), (199, 11)]); s(152, 0, [(145, 6), (153, 6), (163, 7), (167, 13), (200, 13)], D=.045)
    s(187, 0, [(148, 8), (154, 5), (161, 6), (169, 7), (173, 12), (200, 12)]); s(219.5, 0, [(140, 4), (150, 7), (158, 5), (165, 5), (176, 12), (186, 16), (200, 14)]); s(254.5, 0, [(138, 7), (147, 8), (155, 6), (162, 7), (166, 14), (200, 14)])
    s(48, 1, [(276, 8), (288, 7), (297, 3.5), (309, 10), (326, 15), (352, 13)]); s(75, 1, [(298, 6), (305, 4), (318, 5), (326, 9), (336, 16), (352, 12)], z=.09); s(97, 1, [(275, 6), (287, 6), (297, 5), (306, 8), (311, 14), (335, 13)], .055, z=.04); it([(336, 87, 109), (352, 87, 109)], 1, .035, .055, flat=True)
    s(127, 1, [(300, 5), (309, 7), (316, 6), (323, 11), (352, 12)]); s(152, 1, [(272, 7), (282, 7), (290, 7), (301, 7), (311, 13), (332, 15), (352, 12)]); s(180, 1, [(301, 7), (310, 5), (320, 7), (325, 12), (346, 12), (352, 9)], z=.09)
    bag([(278, 185, 258), (286, 184, 261), (320, 184, 261), (342, 192, 261)], 1, .04, .055, (203, 243, 246, 280, 4.5)); it([(315, 222, 281), (322, 221, 282), (353, 221, 282)], 1, .105, .04, flat=True)
    bag([(431, 43, 110), (440, 43, 111), (486, 42, 112)], 2, .035, .06, (57, 95, 411, 432, 3)); s(46, 2, [(470, 3), (479, 6), (490, 13), (504, 12), (513, 7)], z=.09, D=.045); it([(466, 24, 38), (473, 22, 41), (480, 26, 38)], 2, .10, .03, .125); it([(462, 57, 69), (470, 51, 71), (478, 50, 62)], 2, .10, .03, .13); it([(478, 23, 27), (495, 21, 32), (512, 20, 40)], 2, .10, .02); it([(476, 66, 75), (498, 67, 74), (512, 67, 91)], 2, .10, .02)
    for a, r in ((127, [(443, 5), (452, 6), (461, 5), (469, 11), (494, 12)]), (151, [(424, 5), (432, 7), (446, 5), (453, 8), (456, 12), (492, 12)]), (179, [(445, 5), (453, 6), (463, 6), (471, 12), (494, 12)])): s(a, 2, r, .035, z=.065)
    it([(491, 104, 199), (499, 103, 203), (504, 112, 196)], 2, .07, .07, seg=6, cap=True); bag([(419, 193, 260), (430, 192, 261), (484, 190, 262)], 2, .035, .06, (208, 248, 393, 420, 3)); it([(466, 228, 262), (471, 224, 278), (479, 223, 280), (502, 224, 279), (509, 238, 276)], 2, .10, .04, flat=True)
    bag([(562, 50, 113), (576, 50, 115), (612, 48, 114), (618, 51, 110)], 3, .035, .06, (62, 100, 545, 563, 3), .16); it([(617, 42, 116), (626, 41, 116)], 3, .035, .075, .135, flat=True)
    for x in (-.42, -.18): c.m.cyl('Brass', x, .73, .08, .007, .135, 5)
    for a, r in ((128, [(592, 5), (600, 5), (608, 7), (615, 11), (643, 11)]), (151, [(568, 6), (577, 6), (589, 5), (598, 11), (634, 11)]), (176, [(596, 6), (604, 5), (612, 7), (618, 12), (632, 12), (644, 8)])): s(a, 3, r, .19, z=.06)
    it([(645, 107, 199), (655, 107, 199), (662, 112, 196), (697, 112, 196)], 3, .05, .07, .0, flat=True); bag([(574, 178, 250), (582, 174, 262), (604, 171, 271), (640, 186, 273), (659, 200, 270)], 3, .035, .06, (197, 242, 538, 576, 4.5)); it([(633, 220, 262), (640, 218, 279), (680, 217, 277), (689, 246, 274)], 3, .105, .045, flat=True)
    s(43, 3, [(655, 4), (665, 11), (677, 14.5), (694, 11)], z=.09, D=.05); s(78, 3, [(636, 3), (650, 6), (662, 14), (675, 16), (691, 15)], z=.09, D=.05); it([(633, 54, 70), (639, 50, 74), (646, 50, 62)], 3, .11, .025, .17)

def front(m, k):
    c = Case(m, k); [jewels, bar, clothes, perfume][k](c)
    for g in (-1, 1):                                  # pilasters: green marble plinth, sunk panel, brass capital
        x0, x1 = sorted((g * .605, g * .8)); mould(m, 'Mahogany', x0, .2, x1, 2.86, [(0, 0), (0, .182), (.008, .19), (.034, .19), (.044, .178)], 40); face(m, 'Mahogany', x0 + .044, .244, x1 - .044, 2.816, .178); mould(m, 'Brass', x0 + .04, .24, x1 - .04, 2.82, [(0, .178), (.004, .186), (.009, .178)])
        a, b = sorted((g * .588, g * .81)); block(m, 'GreenMarble', a, 0, b, .22, 0, .23, .012); run(m, 'Brass', [(.22, .19), (.22, .212), (.235, .212), (.245, .19)], x0, x1)
        a, b = sorted((g * .59, g * .815)); run(m, 'Brass', [(2.78, .19), (2.785, .2), (2.80, .2), (2.806, .192), (2.822, .194), (2.845, .222), (2.865, .222)], a, b)
        x = g * .702; m.lathe('Brass', [(0, 0), (.022, .004), (.045, .03), (.02, .055), (.03, .07), (0, .07)], 8, x, 1.95, .24); m.lathe('Lamp', [(.03, 0), (.042, .05), (.056, .12), (.07, .155), (0, .15)], 8, x, 2.02, .24); m.lathe('Brass', [(.034, 0), (.03, .008), (0, .012)], 8, x, 1.96, .19, rot('x', 90), sz=1.8); m.box('Brass', x, 1.965, .21, .016, .016, .05, .002)
    # sill, raised and fielded panel under it, marble skirting
    run(m, 'GreenMarble', [(0, .2), (.165, .2), (.18, .19), (.18, .1)], -.605, .605); face(m, 'Mahogany', -.605, .18, .605, .62, .165, along='x')
    mould(m, 'Mahogany', -.55, .215, .55, .585, [(0, .165), (.004, .18), (.014, .184), (.026, .172), (.03, .166)]); mould(m, 'Brass', -.522, .243, .522, .557, [(0, .165), (.004, .172), (.009, .165)]); mould(m, 'Mahogany', -.485, .28, .485, .52, [(0, .165), (.045, .182)]); face(m, 'Mahogany', -.44, .325, .44, .475, .182, along='x')
    run(m, 'Mahogany', [(.595, .165), (.6, .2), (.615, .222), (.64, .226), (.655, .218), (.657, .16)], -.605, .605); mould(m, 'Brass', -.607, .655, .607, 2.865, [(0, .165), (0, .19), (.006, .196), (.013, .19), (.018, .165)])
    # frieze with the sign, cornice
    run(m, 'Brass', [(2.86, .165), (2.86, .224), (2.866, .232), (2.878, .232), (2.886, .205)]); face(m, 'Mahogany', -W / 2, 2.88, W / 2, 3.24, .2, along='x')
    x, y0, y1 = .64, 2.915, 3.215; q = c.mat; uv = lambda a, b: (a, 1 - b); t = (FH + 9) / TH; m.quads(q, [[(-x, y0, .206), (x, y0, .206), (x, y1, .206), (-x, y1, .206)]], [[uv(.002, .999), uv(.998, .999), uv(.998, t), uv(.002, t)]]); mould(m, 'Brass', -x - .02, y0 - .018, x + .02, y1 + .018, [(0, .2), (.002, .216), (.01, .222), (.018, .214), (.024, .204)])
    run(m, 'Mahogany', [(3.235, .2), (3.24, .212), (3.252, .216), (3.262, .23), (3.285, .234), (3.29, .262), (3.31, .272), (3.335, .278), (3.36, .295), (3.385, .3), (3.4, .296), (3.4, .0)], ang=35)
    E = [(2.86, .2), (3.235, .2), (3.262, .23), (3.285, .234), (3.29, .262), (3.335, .278), (3.36, .295), (3.4, .296)]        # the ends, seen where a row of shops stops
    for g in (-1, 1): q = [[(g * W / 2, y, 0), (g * W / 2, y, z)] for y, z in E]; m.grid('Mahogany', q if g < 0 else [a[::-1] for a in q], ang=30)
def window(k):
    def f(m): front(m, k)
    return f

# ---------- cream wall
def garland(m, mat, pts, r, seg=4):
    """a hanging bunch of husks: a half tube that swells and nips in"""
    p = np.array(pts, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(V(0, 0, 1), t); a = lin(0, pi, seg); rr = np.asarray(r); m.grid(mat, [p[i] + rr[i] * (np.cos(a)[:, None] * u[i] + .75 * np.sin(a)[:, None] * V(0, 0, 1)) for i in range(len(p))], ang=65)
def cream(m, rail=False):
    C = 'CreamPanel'; Z = .02; face(m, C, -W / 2, 0, W / 2, HT, Z, k=6)
    run(m, 'Mahogany', [(0, .056), (.115, .056), (.13, .05), (.14, .038), (.155, .036), (.17, .03), (.178, Z)])
    run(m, C, [(.925, Z), (.935, .03), (.95, .032), (.962, .046), (.975, .056), (.995, .058), (1.006, .05), (1.012, Z)])
    run(m, C, [(3.17, 0), (3.17, .03), (3.195, .036), (3.205, .044), (3.215, .05), (3.255, .052), (3.262, .066), (3.29, .078), (3.325, .102), (3.35, .108), (3.36, .119), (3.4, .12)], ang=35)
    for i in range(14): m.quads(C, *dent(-W / 2 + (i + .5) * W / 14))
    P = [(0, Z), (.004, .034), (.013, .042), (.024, .040), (.032, .031), (.046, .022)]
    for y0, y1 in ((1.15, 3.03), (.29, .845)): mould(m, C, -.69, y0, .69, y1, P, 45); i = .075; mould(m, C, -.69 + i, y0 + i, .69 - i, y1 - i, [(0, Z), (.002, .024), (.03, .035)], 25); face(m, C, -.69 + i + .03, y0 + i + .03, .69 - i - .03, y1 - i - .03, .035, k=6)
    y = 2.80; z = .036
    for g in (-1, 1):
        n = 17; t = lin(0, 1, n); pts = np.stack([g * .43 * (1 - t), y - .115 * np.sin(t * pi) ** .8 - .0 * t, np.full(n, z)], 1); sw = .010 + .017 * np.sin(t * pi) ** .7; r = sw * np.where(np.arange(n) % 2, 1.15, .72); pts = pts if g < 0 else pts[::-1]; garland(m, C, pts, r if g < 0 else r[::-1])
        q = lin(0, 1, 9); garland(m, C, np.stack([np.full(9, g * .43), y - .30 * (1 - q), np.full(9, z)], 1), (.008 + .015 * q) * np.where(np.arange(9) % 2, 1.15, .6))
    for x in (-.43, 0, .43): m.lathe(C, [(.036, 0), (.03, .014), (.018, .008), (0, .022)], 6, x, y, z - .002, rot('x', 90))
    if rail:
        m.tube('Brass', [(-W / 2, .9, .11), (W / 2, .9, .11)], .02, 8)
        for x in (-.4, .4): m.tube('Brass', [(x, .872, .03), (x, .868, .085), (x, .885, .11)], .010, 6); m.lathe('Brass', [(.03, 0), (.026, .008), (0, .012)], 8, x, .872, .02, rot('x', 90))
def dent(x):
    a, b, y0, y1, z0, z1 = x - .032, x + .032, 3.216, 3.254, .05, .068; k = 6.; Q = [[(a, y0, z1), (b, y0, z1), (b, y1, z1), (a, y1, z1)], [(a, y0, z0), (a, y0, z1), (a, y1, z1), (a, y1, z0)], [(b, y0, z1), (b, y0, z0), (b, y1, z0), (b, y1, z1)], [(a, y0, z0), (b, y0, z0), (b, y0, z1), (a, y0, z1)]]; return Q, [[(p[0] / k + p[2] / k, p[1] / k) for p in q] for q in Q]
S = {f'shop_window_{n}': window(i) for i, n in enumerate(NAMES)}; S['wall_cream'] = cream; S['wall_cream_rail'] = lambda m: cream(m, True)

if __name__ == '__main__':
    arg = sys.argv[1:]
    if 'tex' in arg: arg.remove('tex'); draw_textures()
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); its = I['categories']['interiors/walls']['items']
    for n in arg or list(S):
        f = os.path.join(ROOT, 'interiors/walls', n + '.glb'); m = Model(n); S[n](m); tri, size = m.save(f, '../../tex/', floor=False); its[n].update(tris=tri, size=size); print(n, tri, size, os.path.getsize(f) // 1024, 'KB')
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
