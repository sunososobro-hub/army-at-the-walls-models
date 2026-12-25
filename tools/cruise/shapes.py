"""The 26 cruise-ship furniture and fitting models. python3 tools/cruise/shapes.py [name ...]   (reference sheets: docs in the README of styles/modern/realistic)"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from kit import *
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'styles', 'modern', 'realistic'); S = {}
def shape(cat, zh, note='', **kw):
    def d(f): S[f.__name__] = (cat, zh, note, f, kw); return f
    return d
sn, cs, pi = np.sin, np.cos, np.pi; lin = np.linspace

def drape(m, mat, loop, y0, y1, amp=.03, n=22, rows=9, flare=.03, hem=None, seed=1, close=True):
    """cloth hanging from a closed outline (list of x,z), folds grow downwards"""
    L = np.array(loop, float); C = np.concatenate([L, L[:1]]) if close else L; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; k = n * 6; t = lin(0, d[-1], k, endpoint=not close); P = np.stack([np.interp(t, d, C[:, i]) for i in (0, 1)], 1)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if close else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); r = np.random.default_rng(seed); ph = t / d[-1] * 2 * pi * n + 1.1 * sn(t / d[-1] * 2 * pi * 3 + seed); a = .75 + .5 * np.interp(t, lin(0, d[-1], n + 1), np.r_[r.random(n), 0])
    G = []
    for v in lin(0, 1, rows): q = P + N * ((sn(ph) * a * amp + flare) * v ** .7)[:, None]; G.append(np.stack([q[:, 0], np.full(k, y1 + (y0 - y1) * v), q[:, 1]], 1))
    G = np.array(G)[::-1]; m.grid(mat, G, close, ang=75)
    if hem: h = G[:2].copy(); h[1] = h[0] + (h[1] - h[0]) * hem[1] / max(abs(h[1, 0, 1] - h[0, 0, 1]), 1e-6); h[..., 0] += .0; c = N * .004; h[..., 0] += c[:, 0]; h[..., 2] += c[:, 1]; m.grid(hem[0], h, close, ang=75)
    return G
rect = lambda w, d, r=.03: [(x * (w / 2 - r) + r * sn(a + b), z * (d / 2 - r) + r * cs(a + b)) for x, z, b in ((1, 1, 0), (1, -1, pi / 2), (-1, -1, pi), (-1, 1, 3 * pi / 2)) for a in lin(0, pi / 2, 4)]
def sheet(m, mat, w, d, y, thick, bump, x=0, z=0, seed=0, nx=26, nz=26, over=.0):
    """soft slab: pillow, mattress top, folded cloth"""
    r = np.random.default_rng(seed); f = r.random((5, 3)); a = lin(-1, 1, nx); b = lin(-1, 1, nz); X, Z = np.meshgrid(a, b); e = (1 - np.abs(X) ** bump) * (1 - np.abs(Z) ** bump); wr = sum(sn(X * (2 + 7 * q[0]) + Z * (6 * q[1] - 3) + q[2] * 6) for q in f) / 5; h = np.maximum(e, 0) ** .45
    top = np.dstack([X * w / 2, y + thick * h * (1 + .1 * wr), Z * d / 2]); top[..., 0] += x; top[..., 2] += z; m.grid(mat, top[::-1], ang=80); lo = top.copy(); lo[..., 1] = y - thick * .35 * h; m.grid(mat, lo, ang=80)

# ---------- cabin
@shape('furniture', '雙人床', '床底淨高 0.34 m，躲得下人')
def double_bed(m):
    W, L = 1.56, 2.12
    for x in (-1, 1):
        for z, h in ((-1, 1.12), (1, .62)): m.box('Mahogany', x * (W / 2 - .045), h / 2, z * (L / 2 - .045), .09, h, .09, .01); m.box('Mahogany', x * (W / 2 - .045), h + .02, z * (L / 2 - .045), .115, .04, .115, .01); m.box('Brass', x * (W / 2 - .045), .02, z * (L / 2 - .045), .096, .04, .096, .004)
        m.box('Mahogany', x * (W / 2 - .03), .43, 0, .04, .18, L - .16, .006); m.box('Mahogany', x * (W / 2 - .02), .5, 0, .05, .03, L - .16, .01)
    z = -L / 2 + .045; m.box('Mahogany', 0, .72, z, W - .14, .72, .035); m.box('Mahogany', 0, 1.1, z, W - .1, .07, .07, .012); m.box('Mahogany', 0, .74, z + .02, .08, .66, .03)
    for x in (-1, 1): m.panel('Mahogany', x * .37, .76, z + .024, .64, .54, .016, .03)
    z = L / 2 - .045; m.box('Mahogany', 0, .45, z, W - .14, .24, .035); m.box('Mahogany', 0, .585, z, W - .1, .045, .06, .012); m.panel('Mahogany', 0, .45, z + .02, W - .24, .16, .014, .02)
    m.box('Linen', 0, .5, 0, W - .13, .19, L - .16, .05)
    for i in range(7): m.box('Wood', 0, .385, -.85 + i * .28, W - .1, .02, .09)
    sheet(m, 'Linen', W - .12, 1.55, .575, .07, 12, 0, .17, 3)
    for x in (-1, 1): sheet(m, 'Linen', .66, .44, .66, .13, 3, x * .36, -.74, 5 + x, 18, 14)
    n = 50; a = lin(-1, 1, n); prof = [(np.clip(q, -.0, 0), 0) for q in a]; G = []   # red throw laid across the foot, hanging over both sides
    for v in lin(0, 1, 10):
        row = []
        for q in a: s = q * 1.12; hw = W / 2 + .012; dn = max(0, abs(s) - hw) ; row.append((np.sign(s) * min(abs(s), hw) + np.sign(s) * .012 * sn(v * 14 + 2) * (dn > 0), .676 + .006 * sn(q * 9 + v * 5) - dn - .015 * (abs(q) > .6), .28 + v * .52 + .015 * sn(q * 6)))
        G.append(row)
    m.grid('Velvet', G[::-1], ang=70)
@shape('furniture', '衣櫃', '兩片門是獨立零件 door_L、door_R，軸心在外側')
def wardrobe(m):
    W, H, D = 1.5, 2.2, .72; z = D / 2
    for x in (-1, 1):
        m.box('Mahogany', x * (W / 2 - .05), H / 2 - .02, 0, .04, H - .22, D - .1); m.box('Mahogany', x * (W / 2 - .065), H / 2 - .02, z - .07, .07, H - .22, .06, .01)
        with m.at(x * (W / 2 - .03), 0, 0, rot('y', 90 * x)): m.panel('Mahogany', 0, .6, .004, D - .2, .78, .016, .04); m.panel('Mahogany', 0, 1.55, .004, D - .2, .9, .016, .04)
        for zz in (-1, 1): m.box('Mahogany', x * (W / 2 - .09), .045, zz * (z - .09), .14, .09, .12, .012)
        m.cyl('Mahogany', x * (W / 2 - .065), 1.13, z - .036, .018, 1.8, 10)
    m.box('Mahogany', 0, .12, 0, W - .04, .1, D - .04, .012); m.box('Mahogany', 0, H - .1, 0, W - .04, .09, D - .04, .01); m.box('Mahogany', 0, H - .045, 0, W + .04, .045, D + .03, .018); m.box('Mahogany', 0, H - .01, 0, W + .1, .035, D + .08, .012)
    m.box('Dark', 0, 1.1, -z + .07, W - .12, 1.9, .02); m.cyl('Brass', 0, 1.95, 0, .012, W - .12, 10, 'x')
    for x in (-1, 1):
        w = W / 2 - .105; cx = x * (w / 2 + .002); zf = z - .035
        with m.part('door_L' if x < 0 else 'door_R', (x * (w + .002), 0, zf)):
            m.box('Mahogany', cx, 1.13, zf, w - .004, 1.86, .035)
            for y, h in ((1.36, 1.24), (.44, .42)): m.box('Cream', cx, y, zf + .017, w - .17, h, .012, .003, 'y'); m.panel('Mahogany', cx, y, zf + .022, w - .13, h + .05, .02, .028); m.panel('Brass', cx, y, zf + .026, w - .2, h - .05, .005, .006)
            m.box('Dark', cx, 1.86, zf + .024, .24, .12, .006); [m.box('Brass', cx, 1.815 + i * .0175, zf + .03, .24, .009, .012, .002) for i in range(6)]; m.panel('Brass', cx, 1.86, zf + .03, .27, .15, .012, .014)
            hx = x * .045; m.tube('Brass', [(hx, 1.02 + .16 * t, zf + .02 + .035 * sn(pi * t) ** .5) for t in lin(0, 1, 9)], .008); [m.ball('Brass', hx, y, zf + .022, .014, 10) for y in (1.02, 1.18)]
            [m.cyl('Brass', x * (w - .002), y, zf + .016, .009, .08, 10) for y in (.4, 1.13, 1.9)]
@shape('furniture', '床裙', '掛在雙人床底下，把床底遮起來；跟 double_bed 同原點、同方向直接疊上去。兩側是獨立零件 cloth_L（-x）、cloth_R（+x），從 y=0.35 垂到地')
def bed_skirt(m):
    x, y1, z0, z1 = .742, .35, -.98, .98
    for s, n in ((-1, 'cloth_L'), (1, 'cloth_R')):
        with m.part(n, (0, 0, 0)): drape(m, 'Linen', [(s * x, z) for z in (lin(z0, z1, 9) if s < 0 else lin(z1, z0, 9))], .012, y1, .016, 13, 8, .02, seed=5 + s, close=False, hem=('Damask', .05))
    drape(m, 'Linen', [(q, z1 + .01) for q in lin(-x + .03, x - .03, 7)], .012, y1, .014, 9, 5, .015, seed=9, close=False, hem=('Damask', .05))
@shape('furniture', '淋浴間', '浴簾是獨立零件 curtain')
def shower_stall(m):
    W, H = 1.3, 2.25; h = W / 2; m.box('Cream', 0, .05, 0, W, .1, W, .015); m.box('Cream', 0, .12, h - .05, W, .08, .1, .015); m.box('Cream', h - .05, .12, 0, .1, .08, W, .015)
    m.box('Tile', 0, .105, 0, W - .12, .012, W - .12, .001); m.box('Tile', -h + .03, H / 2 + .05, 0, .06, H - .1, W, .004); m.box('Tile', 0, H / 2 + .05, -h + .03, W, H - .1, .06, .004)
    m.box('Cream', -h + .03, H + .01, 0, .075, .04, W + .01); m.box('Cream', 0, H + .01, -h + .03, W, .04, .075); m.cyl('Brass', .1, .113, .1, .05, .006, 20)
    r = .28; y = 2.08; path = [(-h + .06, y, h - .05), (h - r - .05, y, h - .05)] + [(h - r - .05 + r * sn(a), y, h - r - .05 + r * cs(a)) for a in lin(.2, pi / 2, 7)] + [(h - .05, y, -h + .06)]; m.tube('Brass', path, .013)
    zb = -h + .075; m.tube('Brass', [(0, .95, zb), (0, 1.85, zb)] + [(0, 1.85 + .1 * sn(a), zb + .1 - .1 * cs(a)) for a in lin(.3, pi / 2, 5)] + [(0, 1.95, zb + .24), (0, 1.9, zb + .28)], .011); m.lathe('Brass', [(0, 0), (.085, 0), (.09, .012), (.05, .035), (.014, .05)], 20, 0, 1.85, zb + .285)
    m.cyl('Brass', 0, 1.02, zb, .035, .05, 16, 'z'); m.box('Brass', 0, 1.02, zb + .02, .2, .03, .03, .012)
    for x in (-1, 1): m.cyl('Brass', x * .12, 1.02, zb + .035, .03, .03, 12, 'z'); [m.box('Brass', x * .12, 1.02, zb + .055, *s, .004) for s in ((.075, .014, .014), (.014, .075, .014))]
    with m.part('curtain', (0, 2.08, h - .05)):
        def cur(P, y0, seed, n): drape(m, 'Canvas', P, y0, 2.05, .035, n, 8, 0, seed=seed, close=False)
        cur([(-h + .09, h - .05), (.12, h - .05)], .17, 1, 9); cur([(h - .05, h - .4), (h - .05, h - .72)], .17, 4, 4)
        for i in range(10): m.torus('Brass', -h + .13 + i * .065, 2.068, h - .05, .02, .003, 12, 5, 'x')
@shape('furniture', '員工置物櫃', '三片門是獨立零件 door_0 到 door_2')
def staff_locker(m):
    W, H, D = 1.35, 2.05, .52; z = D / 2
    m.box('Locker', 0, H / 2 + .06, -z + .01, W, H - .12, .02, .003); m.box('Locker', 0, H - .01, 0, W, .025, D, .004); m.box('Locker', 0, .13, 0, W, .03, D, .004)
    for i in range(4): x = -W / 2 + .012 + i * (W - .024) / 3; m.box('Locker', x, H / 2 + .06, 0, .022, H - .13, D, .003)
    for x in (-1, 1):
        for q in (-1, 1): m.box('Locker', x * (W / 2 - .04), .06, q * (z - .04), .05, .12, .05, .005)
    w = (W - .024) / 3
    for i in range(3):
        cx = -W / 2 + .012 + w * (i + .5); zf = z - .008
        with m.part(f'door_{i}', (cx + w / 2 - .015, 0, zf)):
            m.box('Locker', cx, H / 2 + .065, zf, w - .028, H - .2, .018, .004); m.panel('Locker', cx, H / 2 + .065, zf + .01, w - .05, H - .23, .008, .012)
            for y0 in (1.72, .3):
                for k in range(5):
                    with m.at(cx, y0 + k * .032, zf + .012, rot('x', 32)): m.box('Locker', 0, 0, 0, w - .17, .024, .004, .001)
                    m.box('Black', cx, y0 + k * .032 - .012, zf + .0095, w - .17, .009, .002, .0005)
            m.box('Brass', cx, 1.93, zf + .012, .1, .045, .005, .002); m.box('Cream', cx, 1.93, zf + .0145, .082, .028, .002, .0005)
            m.box('Brass', cx - w / 2 + .085, 1.17, zf + .013, .055, .13, .01, .004); m.box('Black', cx - w / 2 + .085, 1.175, zf + .018, .032, .075, .004, .002); m.box('Brass', cx - w / 2 + .085, 1.155, zf + .026, .016, .06, .012, .004)
            [m.cyl('Locker', cx + w / 2 - .016, y, zf + .01, .007, .07, 8) for y in (.35, 1.1, 1.85)]
@shape('furniture', '洗衣推車', '床單是獨立零件 sheets')
def laundry_cart(m):
    W, D, y0, y1 = 1.12, .72, .2, .86; tp = rect(W, D, .06); bt = rect(W * .9, D * .86, .06)
    for (o, y) in ((tp, y1), (bt, y0), ([(a[0] * .5 + b[0] * .5, a[1] * .5 + b[1] * .5) for a, b in zip(tp, bt)], (y0 + y1) / 2)): m.tube('Steel', [(x * 1.02, y, z * 1.02) for x, z in o], .011, 8, True)
    G = []
    for v in lin(0, 1, 7): bul = .015 * sn(pi * v); G.append([((a[0] * (1 - v) + b[0] * v) * (.985 + bul), y0 + (y1 - y0) * v, (a[1] * (1 - v) + b[1] * v) * (.985 + bul)) for a, b in zip(bt, tp)])
    fine = np.array(G); q = np.concatenate([fine, fine[:, :1]], 1); d = lin(0, len(tp), 97); q = np.stack([np.stack([np.interp(d, np.arange(len(tp) + 1), r[:, k]) for k in range(3)], 1) for r in q]); w = .008 * sn(d * 5)[None, :, None] * sn(lin(0, pi, 7))[:, None, None]; q = q * np.array([1, 1, 1]) + q * [1, 0, 1] * w; m.grid('Canvas', q, ang=80); m.box('Canvas', 0, y0 + .02, 0, W * .86, .012, D * .82)
    for x in lin(-1, 1, 6): [m.tube('Steel', [(x * W * .44, y0, s * D * .44), (x * W * .49, y1, s * D * .51)], .006, 6) for s in (-1, 1)]
    for z in lin(-1, 1, 4): [m.tube('Steel', [(s * W * .46, y0, z * D * .4), (s * W * .51, y1, z * D * .46)], .006, 6) for s in (-1, 1)]
    for s in (-1, 1): X = s * (W / 2 + .012); m.tube('Steel', [(X, y1 - .12, -.22), (X + s * .02, y1 + .1, -.22), (X + s * .025, y1 + .14, -.17), (X + s * .025, y1 + .14, .17), (X + s * .02, y1 + .1, .22), (X, y1 - .12, .22)], .014)
    for x in (-1, 1):
        for z in (-1, 1): X, Z = x * W * .4, z * D * .36; m.cyl('Steel', X, .17, Z, .022, .06, 12); m.cyl('Black', X, .07, Z, .07, .035, 20, 'x', .01); m.cyl('Steel', X, .07, Z, .025, .046, 10, 'x'); [m.box('Steel', X + q * .027, .11, Z, .005, .1, .04, .002) for q in (-1, 1)]
    with m.part('sheets', (0, y1, 0)):
        r = np.random.default_rng(4); a = lin(-1, 1, 44); X, Z = np.meshgrid(a, a); h = np.zeros_like(X)
        for i in range(60): c, ph, f = r.random(2) * 2 - 1, r.random() * 6, 5 + 11 * r.random(); g = np.exp(-((X - c[0]) ** 2 + (Z - c[1]) ** 2) / .12); h += g * (np.abs(sn((X * cs(ph) + Z * sn(ph)) * f)) - .4) * .032
        P = np.dstack([X * W * .485, y1 - .03 + .13 * (1 - X ** 4) * (1 - Z ** 4) + h, Z * D * .47]); m.grid('Linen', P[::-1], ang=60)
        for x0, ln, s, wd in ((-.28, .4, 1, .3), (.25, .28, 1, .22), (.1, .32, -1, .34)):
            G = []
            for v in lin(0, 1, 12): z = D / 2 + .022 + .01 * sn(v * 5); G.append([(x0 + u * wd / 2 * (1 - .25 * v), y1 + .05 * cs(min(v * 5, pi / 2)) - max(0, v - .12) * ln, s * (z - .16 * max(0, .15 - v) / .15 + .014 * sn(u * 6 + v * 2))) for u in lin(-1, 1, 14)])
            m.grid('Linen', G[::-1], ang=70, flip=s < 0)

# ---------- restaurant, kitchen
def plate(m, x, y, z, r=.12): m.lathe('Porcelain', [(0, 0), (r * .6, 0), (r, .014), (r * .98, .018), (r * .62, .007), (0, .007)], 20, x, y, z, ang=60)
def glass(m, x, y, z, s=1): m.lathe('Water', [(0, 0), (.03 * s, .002), (.004, .01), (.004, .07 * s), (.03 * s, .1 * s), (.034 * s, .15 * s)], 12, x, y, z, ang=80)
@shape('furniture', '自助餐台', '寬 1.6 m，可以左右一直接下去；桌巾垂到地，正面（+z）那片是獨立零件 cloth', )
def buffet_table(m):
    W, D, H = 1.6, 1.0, .9; m.box('Damask', 0, H - .012, 0, W, .03, D, .012, 'x')
    for s in (-1, 1):
        with m.part('cloth' if s > 0 else 'body', (0, 0, 0)): drape(m, 'Damask', [(-s * W / 2, s * D / 2), (s * W / 2, s * D / 2)], .012, H - .01, .028, 14, 9, .035, ('Gold', .07), 2 + s, False)
        m.box('Gold', 0, H - .035, s * (D / 2 + .012), W, .035, .012, .004)
    for s in (-1, 1): G = [[(s * (W / 2 - .001), y, s * -z) for z in lin(-D / 2 - .03, D / 2 + .03, 6)] for y in lin(.012, H - .02, 4)]; m.grid('Damask', G)
    with m.at(-.48, H, .05):   # roll-top chafing dish
        for x in (-1, 1): [m.tube('Brass', [(x * .2, .0, z * .12), (x * .17, .06, z * .11), (x * .2, .12, z * .13)], .009) for z in (-1, 1)]
        m.box('Brass', 0, .13, 0, .48, .06, .32, .02); m.box('Brass', 0, .165, 0, .51, .016, .35, .008); a = lin(0, pi, 15); m.grid('Brass', [[(x, .172 + .135 * sn(t), .16 * cs(t)) for x in (-.24, -.232, 0, .232, .24)] for t in a], ang=50, flip=False)
        for s in (-1, 1): m.tris('Brass', [[(s * .24, .172, 0), (s * .24, .172 + .135 * sn(a[i + (s > 0)]), .16 * cs(a[i + (s > 0)])), (s * .24, .172 + .135 * sn(a[i + (s < 0)]), .16 * cs(a[i + (s < 0)]))] for i in range(14)], np.zeros((14, 3, 2)), 40)
        m.tube('Brass', [(-.09, .3, .05), (-.08, .335, .06), (.08, .335, .06), (.09, .3, .05)], .008)
    with m.at(.0, H, -.22):    # three-tier stand
        m.cyl('Brass', 0, .24, 0, .008, .48, 10); m.torus('Brass', 0, .5, 0, .028, .006, 16, 6)
        for y, r in ((.05, .17), (.21, .135), (.36, .1)): m.lathe('Brass', [(0, 0), (r * .8, 0), (r, .016), (r * .97, .02), (r * .78, .008), (0, .008)], 24, 0, y, 0); n = int(r * 70); [m.ball(['Food', 'Greens', 'Porcelain'][k % 3], r * .62 * sn(k * 2 * pi / n), y + .024, r * .62 * cs(k * 2 * pi / n), .024, 8, .8) for k in range(n)]
    for x, z, r, f in ((-.1, .28, .15, 'Food'), (.2, .22, .13, 'Greens'), (.52, .27, .16, 'Food')): plate(m, x, H + .004, z, r); rr = np.random.default_rng(int(r * 100)); [m.ball(f, x + (rr.random() - .5) * r, H + .025, z + (rr.random() - .5) * r, .026 + .014 * rr.random(), 8, .7) for _ in range(9)]
    for x in (.42, .64):       # drink urns
        with m.at(x, H, -.2): m.lathe('Brass', [(0, 0), (.085, 0), (.08, .02), (.03, .035), (.03, .06), (.085, .085), (.085, .1), (0, .1)], 20); m.lathe('Water', [(.075, .1), (.078, .32)], 20); m.lathe('Porcelain', [(0, .101), (.07, .101), (.07, .22), (0, .22)], 16); m.lathe('Brass', [(.084, .32), (.084, .335), (.05, .36), (.012, .375), (.014, .4), (0, .41)], 20); m.cyl('Brass', 0, .13, .095, .009, .05, 8, 'z'); m.box('Brass', 0, .145, .115, .008, .03, .012, .003)
@shape('furniture', '圓餐桌', '桌巾垂到地，桌底躲得下人；桌巾垂下來的部分是獨立零件 cloth，掀開看得到四支桌腳')
def round_table(m):
    r, H = .72, .78; c = [(r * sn(a), r * cs(a)) for a in np.arange(48) / 48 * 2 * pi]; m.lathe('Linen', [(r, H - .012), (r, H - .004), (r - .012, H), (0, H)], 48)
    n = 96; a = np.arange(n) / n * 2 * pi; G = []       # square over-cloth: four points hang down, wine-red border
    drop = lambda t: .13 + .2 * np.abs(cs(2 * t)) ** 1.6
    def ov(v0, v1, out): return [[((r + out + .035 * v * drop(t) / .33 + .012 * sn(t * 15) * v) * sn(t), H - .006 - v * drop(t), (r + out + .035 * v * drop(t) / .33 + .012 * sn(t * 15) * v) * cs(t)) for t in a] for v in lin(v1, v0, 5)]
    with m.part('cloth', (0, 0, 0)): drape(m, 'Linen', c, .01, H - .01, .045, 15, 9, .05, seed=3); m.grid('Linen', ov(0, 1, .022), True, ang=80); m.grid('Damask', ov(.68, .9, .026), True, ang=80)
    m.lathe('Linen', [(r + .022, H - .008), (r + .014, H + .003), (0, H + .004)], 48, ang=70)
    m.lathe('Mahogany', [(0, H - .05), (r - .03, H - .05), (r - .02, H - .02)], 32); m.lathe('Mahogany', [(r - .11, H - .05), (r - .11, H - .12), (r - .08, H - .12), (r - .08, H - .05)], 32)
    for i in range(4): t = i * pi / 2 + pi / 4; m.lathe('Mahogany', [(0, 0), (.02, 0), (.026, .05), (.02, .1), (.03, H - .2), (.036, H - .12), (.036, H - .05)], 10, .56 * sn(t), 0, .56 * cs(t))
    y = H + .005
    for i in range(4):
        t = i * pi / 2 + pi / 4; x, z = .46 * sn(t), .46 * cs(t); plate(m, x, y, z, .13); plate(m, x, y + .014, z, .085); glass(m, .4 * sn(t + .42), y, .4 * cs(t + .42)); sheet(m, 'Linen', .07, .1, y + .035, .03, 2, x, z, i, 8, 8)
        for s in (-1, 1): 
            with m.at(x, y + .004, z, rot('y', np.degrees(t))): m.box('Steel', s * .165, 0, 0, .012, .003, .17, .001); m.box('Steel', s * .165, 0, -.1, .022, .003, .05, .001)
    m.lathe('Brass', [(0, 0), (.08, 0), (.085, .012), (.035, .03), (.014, .05), (.022, .09), (.011, .12), (.011, .24), (.024, .26), (.0, .28)], 20, 0, y, 0)
    for x in (-1, 0, 1):
        if x: m.tube('Brass', [(0, y + .19, 0)] + [(x * (.02 + .11 * t), y + .19 - .035 * sn(pi * t) + .05 * t, 0) for t in lin(.1, 1, 8)], .007)
        yy = y + (.24 if x else .275); m.lathe('Brass', [(0, 0), (.012, .0), (.03, .014), (.03, .018), (.013, .02), (.013, .04), (0, .04)], 14, x * .13, yy, 0); m.cyl('Wax', x * .13, yy + .1, 0, .009, .14, 10)
@shape('furniture', '料理台', '寬 1.6 m，可以左右接')
def kitchen_counter(m):
    W, D, H = 1.6, .8, .9; m.box('Steel', 0, H - .02, 0, W, .04, D, .006); m.box('Steel', 0, H + .07, -D / 2 + .012, W, .14, .024, .005)
    for x in (-1, 1):
        for z in (-1, 1): m.box('Steel', x * (W / 2 - .035), H / 2, z * (D / 2 - .05), .045, H - .04, .045, .004); m.cyl('Steel', x * (W / 2 - .035), .03, z * (D / 2 - .05), .028, .06, 12)
    m.box('Steel', 0, .16, 0, W - .06, .025, D - .1, .004); m.box('Steel', -.24, .46, 0, 1.04, .02, D - .12, .004); m.box('Steel', 0, .5, -D / 2 + .06, W - .08, .78, .012, .002)
    for x in (-.77, .28, .77): m.box('Steel', x, .47, 0, .014, .72, D - .11, .002)
    zf = D / 2 - .035
    for x in (-.505, .02): m.box('Steel', x, .775, zf, .5, .14, .02, .005); m.panel('Steel', x, .775, zf + .011, .46, .1, .006, .008); m.tube('Steel', [(x - .07, .77, zf + .01), (x - .065, .77, zf + .04), (x + .065, .77, zf + .04), (x + .07, .77, zf + .01)], .006)
    m.box('Steel', .53, .5, zf, .47, .68, .02, .005); m.panel('Steel', .53, .5, zf + .011, .42, .62, .006, .01); m.box('Steel', .335, .55, zf + .03, .06, .03, .04, .008); [m.cyl('Steel', .765, y, zf + .012, .008, .07, 8) for y in (.27, .75)]
    m.box('Black', .5, H + .002, .02, .44, .004, .42, .001); m.panel('Steel', .5, H + .004, .02, .48, .46, .012, .03); m.lathe('Steel', [(0, 0), (.024, 0), (.024, .05), (.011, .06), (.011, .1)], 14, .5, H, -.29); m.tube('Steel', [(.5, H + .08, -.29), (.5, H + .24, -.29)] + [(.5, H + .24 + .07 * sn(a), -.22 - .07 * cs(a)) for a in lin(.4, pi, 8)] + [(.5, H + .2, -.15)], .011); [m.box('Steel', .5 + s * .06, H + .055, -.29, .07, .014, .014, .005) for s in (-1, 1)]
    m.box('Wood', -.5, H + .014, .1, .4, .026, .26, .008, 'x'); m.box('Wood', -.02, H + .014, .16, .32, .026, .24, .008, 'x'); [m.ball('Greens', -.55 + i * .05, H + .042, .1 + .03 * (-1) ** i, .02, 8) for i in range(5)]; m.box('Steel', -.4, H + .031, .15, .2, .003, .035, .001); m.box('Dark', -.26, H + .034, .15, .1, .016, .022, .005)
    for x, z, r in ((-.2, -.14, .11), (.06, -.13, .14)): m.lathe('Steel', [(0, .0), (r * .5, 0), (r * .85, r * .35), (r, r * .73), (r * 1.05, r * .74), (r * 1.05, r * .77), (r * .98, r * .76), (r * .8, r * .36), (r * .45, .008), (0, .008)], 24, x, H, z, ang=60)
    m.lathe('Steel', [(0, .001), (.12, .001), (.125, .012), (.0, .008)], 20, -.72, H, -.2)
@shape('furniture', '高櫥櫃', '下櫃兩片拉門是獨立零件 door_0、door_1')
def kitchen_cupboard(m):
    W, D, H = 1.35, .66, 2.2; z = D / 2
    for x in (-1, 1):
        m.box('Steel', x * (W / 2 - .012), 1.13, -.06, .024, H - .16, D - .12, .003)
        for q in (-1, 1): m.box('Steel', x * (W / 2 - .04), .06, q * (z - .05), .05, .12, .05, .006)
    m.box('Steel', 0, 1.13, -z + .02, W, H - .16, .02, .002); m.box('Steel', 0, H - .02, -.05, W + .03, .04, D - .08, .008)
    for y, d in ((.14, D), (.95, D + .02), (1.24, D - .16), (1.6, D - .12)): m.box('Steel', 0, y, 0 if d > .6 else -.06, W + (.03 if y == .95 else 0), .035, d, .005)
    m.box('Steel', 0, .54, z - .05, .03, .8, .03, .003)
    for i in range(16): m.box('Steel', -.6 + i * .08, 1.3, -.06, .012, .09, D - .2, .003); 
    for i in range(12): 
        with m.at(-.56 + i * .08, 1.36, -.08, rot('y', 90)): m.lathe('Porcelain', [(0, 0), (.08, .0), (.13, .012), (.08, .008), (0, .008)], 18, 0, .06, 0, rot('x', 90))
    for i in range(2): 
        x = (-.33, .33)[i]; m.box('Steel', x, 1.88, z - .115, W / 2 - .03, .5, .02, .005); m.panel('Steel', x, 1.88, z - .104, W / 2 - .09, .44, .006, .012); m.tube('Steel', [(x * .15, 1.76, z - .11), (x * .15, 1.77, z - .07), (x * .15, 1.88, z - .07), (x * .15, 1.89, z - .11)], .007); [m.box('Steel', x * 1.95, y, z - .1, .05, .035, .012, .004) for y in (1.7, 2.06)]
        with m.part(f'door_{i}', (0, 0, 0)): zz = z - .02 - i * .022; m.box('Steel', x, .55, zz, W / 2 - .01, .74, .016, .003); m.panel('Steel', x, .55, zz + .008, W / 2 - .08, .66, .005, .012); m.box('Black', x * 1.72, .6, zz + .008, .03, .16, .003, .001); m.panel('Steel', x * 1.72, .6, zz + .011, .045, .175, .006, .008)

# ---------- casino
@shape('furniture', '輪盤賭桌', '輪盤是獨立零件 wheel，繞 y 軸轉')
def roulette_table(m):
    L, D, H = 1.6, 1.04, .86; hx, hz = L / 2, D / 2
    out = [(x * (hx - .1) + .1 * sn(a + b), z * (hz - .1) + .1 * cs(a + b)) for x, z, b in ((1, 1, 0), (1, -1, pi / 2), (-1, -1, pi), (-1, 1, 3 * pi / 2)) for a in lin(0, pi / 2, 6)]; ring = lambda k, y: [(x * (1 - k / hx), y, z * (1 - k / hz)) for x, z in out]
    m.grid('Mahogany', [ring(.05, H - .13), ring(.0, H - .1), ring(-.012, H - .05), ring(.0, H - .005), ring(.02, H + .012), ring(.05, H + .01), ring(.065, H - .02)], True, ang=55, uv=np.dstack(np.meshgrid(lin(0, 7, 25), lin(0, .35, 7)))[..., ::-1]); m.grid('Mahogany', [[(0, H - .13, 0)] * 24, ring(.05, H - .13)], True); m.grid('Brass', [ring(.066, H - .021), ring(.066, H - .012), ring(.076, H - .012), ring(.076, H - .021)], True)
    f = np.array(ring(.066, H - .02)); c = np.repeat([[0, H - .02, 0]], len(f), 0); uv = lambda q: np.stack([q[:, 0] / (L - .13) + .5, .5 - q[:, 2] / (D - .13)], 1); T = [[c[i], f[i], f[(i + 1) % len(f)]] for i in range(len(f))]; m.tris('Felt', T, [uv(np.array(t)) for t in T], 30)
    for x in (-.52, .52): 
        m.box('Mahogany', x, .05, 0, .12, .1, D - .16, .02); m.box('Mahogany', x, H - .16, 0, .12, .08, D - .2, .015); m.box('Mahogany', x, .4, 0, .1, .66, .26, .012); m.box('Mahogany', x, .4, 0, .12, .5, .16, .01)
        for z in (-1, 1): m.box('Mahogany', x, .13, z * .2, .09, .08, .2, .02); m.box('Mahogany', x, H - .24, z * .18, .09, .1, .14, .02); m.cyl('Brass', x, .008, z * (D / 2 - .13), .03, .016, 12)
    m.box('Mahogany', 0, .36, 0, .95, .11, .05, .012); [m.box('Mahogany', s * .59, .36, 0, .03, .06, .07, .008) for s in (-1, 1)]
    wx = -.47; m.lathe('Mahogany', [(.315, 0), (.325, .02), (.325, .05), (.3, .062), (.27, .05), (.245, .022)], 40, wx, H - .02, 0, ang=50); m.lathe('Brass', [(.247, .02), (.25, .028), (.243, .03), (.238, .02)], 40, wx, H - .02, 0)
    with m.part('wheel', (wx, H - .02, 0)):
        a = np.arange(40) / 40 * 2 * pi; R = [(.242, .02), (.2, .012), (.14, .016), (.1, .026), (0, .034)]; P = np.array([[(wx + r * sn(t), H - .02 + y, r * cs(t)) for t in np.r_[a, 0]] for r, y in R]); U = np.array([[(.5 + r / .242 * .47 * sn(t), .5 - r / .242 * .47 * cs(t)) for t in np.r_[a, 0]] for r, y in R]); m.grid('Wheel', P, uv=U)
        m.lathe('Brass', [(.05, .028), (.045, .04), (.018, .05), (.014, .085), (.026, .1), (.016, .12), (.02, .13), (0, .145)], 20, wx, H - .02, 0); [m.tube('Brass', [(wx, H + .06, 0), (wx + .085 * sn(t), H + .055, .085 * cs(t))], .006, 6) or m.ball('Brass', wx + .09 * sn(t), H + .055, .09 * cs(t), .012, 10) for t in (0, pi / 2, pi, 3 * pi / 2)]; m.ball('Porcelain', wx + .17, H + .008, .06, .011, 10)
    r = np.random.default_rng(2)
    for x, z, n in ((-.1, -.36, 7), (-.02, -.37, 4), (.32, -.08, 3), (.45, .05, 5), (.05, .1, 2)): 
        for k in range(n): m.cyl(['Velvet', 'Porcelain', 'Dark', 'Greens'][(n + k // 3) % 4], x + .003 * r.random(), H - .017 + .0055 * k + .003, z + .003 * r.random(), .021, .005, 14, ch=.001)
@shape('furniture', '吃角子老虎機', '拉桿是獨立零件 lever，轉軸在底部')
def slot_machine(m):
    m.box('Mahogany', 0, .03, 0, .66, .06, .56, .015); m.box('Mahogany', 0, .42, 0, .58, .74, .48, .01); m.box('Mahogany', 0, .8, 0, .64, .05, .54, .015)
    m.panel('Mahogany', 0, .42, .245, .5, .64, .022, .06); m.panel('Brass', 0, .42, .25, .36, .5, .008, .01)
    for s in (-1, 1):
        with m.at(s * .29, .42, 0, rot('y', 90 * s)): m.panel('Mahogany', 0, 0, .004, .42, .64, .02, .05)
    m.box('Brass', 0, 1.02, 0, .48, .38, .4, .02); m.box('Brass', 0, 1.42, -.03, .46, .42, .34, .02); m.box('Brass', 0, .845, 0, .52, .04, .44, .012); m.box('Brass', 0, 1.215, .01, .52, .035, .42, .012); m.box('Brass', 0, 1.64, -.02, .5, .035, .38, .012)
    a = lin(0, pi, 21); f = [(.23 * cs(t), 1.655 + .2 * sn(t) ** .8) for t in a]            # crown
    for z, fl in ((.12, 0), (-.16, 1)): m.tris('Brass', [[(0, 1.655, z), (*f[i + fl], z), (*f[i + 1 - fl], z)] for i in range(20)], np.array([[(0, 0), f[i + fl], f[i + 1 - fl]] for i in range(20)]) * 2, 30)
    m.grid('Brass', [[(*p, .12) for p in f], [(*p, -.16) for p in f]][::-1], ang=50); m.tube('Brass', [(*p, .125) for p in f], .016); m.tube('Brass', [(p[0] * .7, 1.66 + (p[1] - 1.655) * .68, .125) for p in f], .007); m.ball('Brass', 0, 1.89, 0, .04, 14); m.lathe('Brass', [(.05, 0), (.03, .02), (.02, .04)], 14, 0, 1.85, 0)
    for i in range(7): t = pi * (i + .5) / 7; m.tube('Brass', [(.05 * cs(t), 1.665 + .05 * sn(t), .125), (.13 * cs(t), 1.665 + .115 * sn(t), .13)], [.012, .006], 6)
    b = lin(-1, 1, 9); m.grid('Reels', [[(x, 1.45 + .085 * v, .12 + .035 * (1 - v * v)) for x in (-.165, .165)] for v in b], uv=np.array([[(u, .5 + .5 * v) for u in (0, 1)] for v in b])); m.panel('Brass', 0, 1.45, .155, .4, .24, .035, .035); [m.box('Brass', x, 1.45, .16, .008, .17, .012, .003) for x in (-.055, .055)]; m.grid('Glass', [[(x, y, .172) for x in (-.165, .165)] for y in (1.365, 1.535)])
    m.panel('Brass', 0, 1.03, .205, .4, .3, .02, .03); m.box('Black', 0, 1.0, .2, .17, .1, .012, .004); m.panel('Brass', 0, 1.0, .212, .2, .13, .02, .02); m.torus('Brass', 0, 1.13, .205, .035, .008, 20, 6); m.box('Black', 0, 1.13, .205, .008, .04, .01, .002)
    m.box('Brass', 0, .865, .245, .34, .02, .1, .006); m.box('Brass', 0, .885, .29, .34, .035, .012, .005); m.box('Brass', .2, 1.45, .15, .05, .2, .02, .008); [m.ball('RedEnamel', .2, 1.39 + i * .06, .162, .014, 10) for i in range(3)]
    for s in (-1, 1):
        for k in range(5): m.torus('Brass', s * .175, .93 + k * .05, .215, .017, .005, 14, 5)
        m.cyl('Brass', s * .235, 1.42, .14, .016, .4, 10); m.cyl('Brass', s * .235, 1.02, .2, .016, .36, 10)
    m.cyl('Brass', .27, 1.16, -.02, .045, .06, 18, 'x')
    with m.part('lever', (.31, 1.16, -.02)): m.cyl('Brass', .315, 1.16, -.02, .03, .04, 16, 'x'); m.tube('Steel', [(.32, 1.16, -.02), (.335, 1.35, -.02), (.335, 1.56, -.02)], [.014, .011, .009]); m.ball('Black', .335, 1.59, -.02, .034, 16)
@shape('furniture', '黃銅屏風', '四片摺屏，展開約 1.6 m')
def folding_screen(m):
    w, H = .43, 1.95; x = -.79; z = .06
    for i in range(4):
        a = 22 * (-1) ** i; cx, cz = x + w / 2 * cs(np.radians(a)), z - w / 2 * sn(np.radians(a))
        with m.at(cx, 0, cz, rot('y', a)):
            for s in (-1, 1): m.box('Mahogany', s * (w / 2 - .016), H / 2 - .03, 0, .03, H - .14, .035, .005); m.box('Brass', s * (w / 2 - .016), .025, 0, .036, .05, .04, .006)
            for y in (.12, .62, 1.42): m.box('Mahogany', 0, y, 0, w - .05, .028, .03, .005)
            t = lin(0, pi, 13); m.tube('Mahogany', [((w / 2 - .016) * cs(q), H - .11 + .1 * sn(q), 0) for q in t], .018, 7)
            m.lathe('Linen', [(.0, -.3), (.055, -.27), (.068, -.2), (.068, .2), (.055, .27), (0, .3)], 20, 0, 1.02, 0, sz=.12); o = [(.07 * sn(q), 1.02 + (.23 if cs(q) > 0 else -.23) + .075 * cs(q), 0) for q in lin(0, 2 * pi, 28, endpoint=False)]; m.tube('Brass', o, .008, 4, True)
            for s in (-1, 1):
                m.box('Brass', s * .125, 1.02, 0, .008, .78, .01, .002); [m.box('Brass', s * .1, y, 0, .06, .008, .01, .002) for y in (.78, .9, 1.02, 1.14, 1.26)]
                for y0, y1 in ((.135, .605), (1.435, 1.86)):
                    c = (y0 + y1) / 2; h = (y1 - y0) / 2; m.box('Brass', s * .06, c, 0, .007, h * 2 - .03, .01, .002); m.tube('Brass', [(s * .06 + s * .065 * sn(q), c + h * .9 * cs(q), 0) for q in lin(0, pi, 14)], .0055, 4); m.tube('Brass', [(s * .06 * sn(q), c + h * .55 * cs(q), 0) for q in lin(0, pi, 12)], .0055, 4)
                    for d in (-1, 1): m.tube('Brass', [(s * .19, c + d * h * .92, 0), (s * .1, c + d * h * .3, 0), (s * .06, c, 0)], .005, 4); m.tube('Brass', [(s * (.105 + .032 * cs(q)), c + d * h * .55 + .032 * sn(q), 0) for q in lin(0, 2 * pi, 14, endpoint=False)], .005, 4, True)
        x += w * cs(np.radians(a)); z -= w * sn(np.radians(a))
        if i < 3: [m.cyl('Brass', x, y, z, .011, .07, 10) for y in (.35, 1.0, 1.65)]
@shape('nature', '大型盆栽')
def potted_palm(m):
    m.box('Mahogany', 0, .04, 0, .42, .08, .42, .015); m.lathe('Brass', [(0, .08), (.15, .08), (.155, .1), (.08, .13), (.06, .17), (.08, .19), (.15, .22), (.235, .31), (.262, .41), (.255, .5), (.225, .55), (.235, .57), (.285, .59), (.285, .605), (.235, .6), (.215, .56), (0, .555)], 36, ang=50)
    m.lathe('Dark', [(.222, .565), (0, .585)], 20); [m.tube('Brass', [((.15 + .1 * v) * sn(t), .215 + .16 * v ** 1.5, (.15 + .1 * v) * cs(t)) for v in lin(0, 1, 5)], [.004, .012, .015, .012, .003], 6) for t in np.arange(18) / 18 * 2 * pi]
    for s in (-1, 1): m.torus('Brass', s * .285, .44, 0, .04, .008, 18, 6, 'x'); m.ball('Brass', s * .262, .485, 0, .026, 12)
    r = np.random.default_rng(8); P, U = [], []
    def frond(az, el, L, y0, droop):
        d = V(sn(az), 0, cs(az)); sd = V(cs(az), 0, -sn(az)); t = lin(0, 1, 9); e = el - droop * t ** 1.4; st = L / 8; q = np.cumsum(np.r_[[[0, 0, 0]], [st * (d * cs(k) + V(0, sn(k), 0)) for k in e[:-1]]], 0) + V(0, y0, 0) + d * .03; m.tube('Leaf', q, .009 * (1 - .8 * t) + .001, 5); n = 19
        for i in range(n):
            u = .2 + .8 * i / (n - 1); c = np.array([np.interp(u, t, q[:, k]) for k in range(3)]); k = np.interp(u, t, e); fw = d * cs(k) + V(0, sn(k), 0); up = np.cross(fw, sd); up = up if up[1] > 0 else -up; ln = L * .36 * sn(pi * min(u * .85 + .14, 1)) + .05
            for s in (-1, 1):
                di = fw * (.55 + .5 * u) + sd * s * (1.05 - .6 * u) + up * .28; di /= np.linalg.norm(di); a = c; b = c + di * ln * .5; e2 = c + di * ln - V(0, .28 * ln, 0); wv = np.cross(di, up); wv /= np.linalg.norm(wv); wv *= .017 * (1 + r.random() * .4); P.extend([[a, b - wv, b + wv], [b - wv, e2, b + wv]]); U.extend([[(.5, 0), (.4, .5), (.6, .5)], [(.4, .5), (.5, 1), (.6, .5)]])
    for i in range(15): frond(i * 2.4 + r.random() * .4, 1.5 - .055 * i + .08 * r.random(), 1.0 + .3 * r.random(), .57, .6 + .05 * i)
    m.tris('Leaf', P, U, 20)
    P, U = [], []
    for i in range(26):
        az = i * 2.4; d = V(sn(az), 0, cs(az)); s = V(cs(az), 0, -sn(az)); R = .1 + .13 * r.random(); h = .14 + .16 * r.random(); a = d * .05 + V(0, .57, 0); b = d * R + V(0, .57 + h, 0); c = d * (R + .15) + V(0, .55 + h * .75, 0); w = s * .042; P += [[a, b + w, b], [a, b, b - w], [b, b + w, c], [b - w, b, c]]; U += [[(.5, 0), (.7, .5), (.5, .5)], [(.5, 0), (.5, .5), (.3, .5)], [(.5, .5), (.7, .5), (.5, 1)], [(.3, .5), (.5, .5), (.5, 1)]]
    m.tris('Leaf', P, U, 25)

# ---------- theatre
@shape('furniture', '劇院座椅', '椅墊是獨立零件 seat，可以翻起來')
def theatre_seat(m):
    W = .66
    for s in (-1, 1):
        x = s * (W / 2 - .03); m.box('Mahogany', x, .36, -.02, .035, .36, .3, .012); m.box('Mahogany', x, .53, .02, .04, .1, .44, .015)
        m.box('Iron', x, .02, .16, .045, .04, .1, .01); m.box('Iron', x, .02, -.19, .045, .04, .1, .01); m.tube('Iron', [(x, .04, .17), (x, .14, .12), (x, .2, .1)], .018); m.tube('Iron', [(x, .04, -.2), (x, .14, -.13), (x, .2, -.1)], .018); m.box('Iron', x, .2, 0, .03, .03, .26, .006)
        G = [(x, .6, -.2), (x, .625, -.1), (x, .63, .1), (x, .62, .2), (x, .58, .245), (x, .55, .225)]; m.tube('Mahogany', G, [.018, .026, .028, .028, .024, .014], 10); sheet(m, 'Velvet', .058, .27, .642, .024, 6, x, .02, 1, 6, 12); m.cyl('Brass', s * (W / 2 - .008), .36, .04, .022, .012, 14, 'x')
    with m.at(0, .42, -.2, rot('x', -13)):
        out = lambda k: [(x, y) for x, y in [(-(W / 2 - .06 - k), -.02 + k)] + [(-(W / 2 - .05 - k), .42)] + [((W / 2 - .05 - k) * -cs(t), .42 + (.17 - k) * sn(t)) for t in lin(.15, pi - .15, 13)] + [((W / 2 - .05 - k), .42), ((W / 2 - .06 - k), -.02 + k)]]
        o = out(0); m.tube('Mahogany', [(x, y, 0) for x, y in o], .027, 10); m.box('Mahogany', 0, -.01, 0, W - .13, .05, .045, .012); m.ball('Mahogany', 0, .615, .005, .035, 12, .8); [m.tube('Mahogany', [(s * .03, .61, .01), (s * .1, .595, .012), (s * .16, .56, .01)], [.018, .014, .006], 8) for s in (-1, 1)]
        i = np.array(out(.03)); c = i.mean(0)
        for z, sg, mt in ((.0, 1, 'Velvet'), (-.0, -1, 'Mahogany')): m.grid(mt, [[(c[0] + (p[0] - c[0]) * r, c[1] + (p[1] - c[1]) * r, z + sg * (.065 if sg > 0 else .015) * (1 - r ** 5)) for p in i] for r in lin(1, 0, 9)], True, ang=80, flip=sg > 0)
        [m.ball('Velvet', x, y, .062, .012, 8) for x, y in ((-.12, .2), (.12, .2), (0, .32), (-.12, .43), (.12, .43))]
    with m.part('seat', (0, .4, -.14)):
        m.box('Mahogany', 0, .385, .04, W - .11, .035, .42, .012); sheet(m, 'Velvet', W - .115, .43, .41, .085, 9, 0, .045, 2, 22, 18); m.tube('Gold', [(x, .408, z) for x, z in [(-.27, .262), (.27, .262)]], .006)
@shape('furniture', '舞台布幕', '寬 1.5 m，高 3 m；沒有扶手架，掛在 y=3 的橫桿上；後面那片是獨立零件 drape')
def stage_curtain(m):
    W, H = 1.5, 3.0; m.box('Brass', 0, H - .06, 0, W + .06, .12, .1, .01); m.box('Brass', 0, H - .005, 0, W + .1, .02, .14, .006); m.box('Brass', 0, H - .125, 0, W + .08, .018, .12, .006)
    with m.part('drape', (0, 0, 0)): drape(m, 'Velvet', [(-W / 2, -.02), (W / 2, -.02)], .015, H - .12, .05, 15, 12, .0, ('Gold', .13), 3, False)
    G = []; tie = 1.12; n = 90      # left half drawn back to a tasselled cord
    for y in lin(.015, H - .12, 34):
        v = (y - tie) / (H - .12 - tie) if y > tie else (tie - y) / tie; right = -.52 + (W / 2 + .5) * v ** 1.7 * .75 if y > tie else -.52 + .3 * v ** .7; left = -W / 2; w = right - left; amp = .075 if v > .12 else .06
        G.append([(left + w * u, y, .06 + amp * (.55 + .45 * sn(u * 2 * pi * 8 + 1.2 * sn(u * 9))) * (.5 + .5 * v if y > tie else .7 + .3 * v)) for u in lin(0, 1, n)])
    m.grid('Velvet', G, ang=75); e = np.array([r[-1] for r in G]); E = np.stack([e + [-.012, 0, .012], e + [.05, 0, .006]], 1); m.grid('Gold', E, ang=80); h = np.array(G[0:2]); h[1] = h[0] + [0, .13, 0]; h[..., 2] += .008; m.grid('Gold', h, ang=80)
    m.tube('Gold', [(-W / 2 - .02, tie + .1, 0), (-W / 2 + .0, tie + .05, .12), (-.63, tie - .01, .15), (-.52, tie, .12), (-.47, tie + .03, .03)], .014); m.tube('Gold', [(-.53, tie, .13), (-.52, tie - .18, .15), (-.52, tie - .3, .15)], .009); m.lathe('Gold', [(0, 0), (.036, .0), (.03, .1), (.016, .13), (.026, .155), (.016, .18), (0, .19)], 14, -.52, tie - .5, .15)
def garment(m, x, y, z, mat, kind, seed, L):
    """costume on a hanger, seen edge-on: thin along x"""
    r = np.random.default_rng(seed); a = np.arange(22) / 22 * 2 * pi; G = []; q = r.random() * 6
    for v in lin(0, 1, 10):
        w = np.interp(v, [0, .06, .14, .42, 1], [.05, .17, .2, .15 if kind else .19, .24 if kind else .2]); t = np.interp(v, [0, .1, .45, 1], [.025, .04, .035, .055]); f = 1 + (.22 if kind else .06) * v * sn(a * 6 + q); G.append(np.stack([x + t * sn(a) * f + .012 * sn(v * 3 + q), np.full(22, y - v * L), z + w * cs(a) * f], 1))
    m.grid(mat, G[::-1], True, ang=75)
    for s in (-1, 1):
        sl = .22 if kind else .58; m.tube(mat, [(x, y - .05, z + s * .15), (x, y - .1, z + s * .2), (x + .01, y - .1 - sl * .5, z + s * .225), (x + .015, y - .1 - sl, z + s * .22)], [.03, .042, .036, .04], 10)
        if not kind: m.torus('Gold', x + .015, y - .06 - sl, z + s * .22, .038, .006, 12, 5, 'y')
    if kind: g = G[-1]; m.grid('Linen', [np.stack([x + (p[:, 0] - x) * 1.1, p[:, 1] + d, z + (p[:, 2] - z) * 1.05], 1) for p, d in ((g, -.035), (g, .03))], True, ang=75)
    m.tube('Steel', [(x, y - .035, z - .17), (x, y + .03, z), (x, y - .035, z + .17)], .005, 6); m.tube('Steel', [(x, y + .03, z)] + [(x, y + .07 + .022 * sn(t), z + .022 * cs(t)) for t in lin(-1.2, 3.2, 9)], .003, 5)
@shape('furniture', '戲服架', '衣服是獨立零件 costumes')
def costume_rack(m):
    W, H = 1.45, 1.85
    for s in (-1, 1):
        x = s * W / 2; m.cyl('Iron', x, H / 2 + .08, 0, .017, H - .16, 12); m.tube('Iron', [(x, .32, 0), (x, .13, .24)], .012); m.tube('Iron', [(x, .32, 0), (x, .13, -.24)], .012); m.cyl('Iron', x, .12, 0, .017, .56, 12, 'z'); m.cyl('Brass', x, 1.2, 0, .024, .05, 12); m.ball('Iron', x, H + .01, 0, .026, 12)
        for z in (-1, 1): m.cyl('Iron', x, .095, z * .26, .012, .05, 8); m.cyl('Black', x, .045, z * .26, .045, .026, 16, 'x', .008); [m.box('Iron', x + q * .018, .06, z * .26, .004, .06, .03, .001) for q in (-1, 1)]
    m.cyl('Iron', 0, H - .02, 0, .017, W, 12, 'x'); m.cyl('Iron', 0, .16, 0, .014, W, 12, 'x')
    with m.part('costumes', (0, H - .02, 0)): [garment(m, -.6 + i * .11, H - .105, 0, f'Costume{(i * 3) % 7}', i % 5 in (0, 1, 3), i, (1.22, 1.3, .92, 1.16, .84)[i % 5]) for i in range(12)]
    for s, mt in ((-1, 'Costume5'), (1, 'Dark')): m.lathe(mt, [(0, .002), (.15, .0), (.155, .005), (.09, .012), (.085, .09), (.06, .115), (0, .11)], 24, s * (W / 2 + .05), H - .06, .03, rot('z', -s * 58), ang=60)
@shape('furniture', '衣櫃裡的衣服', '掛進 wardrobe 裡（同原點、同方向），中間空出一個人的位置')
def wardrobe_clothes(m):
    for i, (x, l) in enumerate(((-.58, 1.16), (-.50, .95), (-.42, 1.24), (-.33, 1.02), (.36, 1.2), (.45, .9), (.54, 1.1))): garment(m, x, 1.86, 0, f'Costume{(i * 3 + 1) % 7}', i % 3 == 0, i + 20, l)
    for x, z in ((-.47, .02), (.47, .04)): m.box('Trunk', x, .25, z, .3, .16, .4, .02); m.box('Brass', x, .25, z + .2, .05, .05, .01, .003)
@shape('furniture', '道具箱', '蓋子是獨立零件 lid，軸心在後緣；裡面是空的')
def prop_trunk(m):
    W, D, H = 1.25, .74, .82; hy = .6
    def bands(y0, y1, lid):
        h = y1 - y0; c = (y0 + y1) / 2; n = 2 if lid else 5
        for i in range(n):
            ph = h / n; y = y0 + ph * (i + .5)
            if lid: m.box('Trunk', 0, y, 0, W - .02, ph - .004, D - .02, .006, 'x')
            else: [m.box('Trunk', 0, y, q * (D / 2 - .025), W - .02, ph - .004, .03, .006, 'x') or m.box('Trunk', q * (W / 2 - .025), y, 0, .03, ph - .004, D - .08, .006, 'z') for q in (-1, 1)]   # hollow: somebody hides in here
        if not lid: m.box('Dark', 0, y0 + .02, 0, W - .06, .02, D - .06, .002)
        for s in (-1, 1):
            for x in (-W / 2 + .02, -.24, .24, W / 2 - .02): m.box('Iron', x, c, s * (D / 2 - .008), .05, h, .012, .003); [m.ball('Brass', x + q, y0 + h * k, s * (D / 2), .006, 6) for q in (-.014, .014) for k in (.15, .5, .85)]
            for z in (-D / 2 + .02, 0, D / 2 - .02): m.box('Iron', s * (W / 2 - .008), c, z, .012, h, .05, .003)
        for y in ((y0 + .018, y1 - .018) if not lid else (y0 + .018,)):
            for s in (-1, 1): m.box('Iron', 0, y, s * (D / 2 - .005), W, .032, .014, .003); m.box('Iron', s * (W / 2 - .005), y, 0, .014, .032, D, .003)
    bands(.02, hy, 0); [m.box('Iron', x * (W / 2 - .04), .012, z * (D / 2 - .04), .09, .024, .09, .006) for x in (-1, 1) for z in (-1, 1)]
    for s in (-1, 1): m.box('Trunk', 0, .32, s * (D / 2 + .004), W - .1, .05, .014, .005, 'x'); m.box('Brass', s * (W / 2 + .004), .42, 0, .012, .06, .3, .004); m.tube('Rope', [(s * (W / 2 + .01), .43, -.13), (s * (W / 2 + .035), .4, -.12), (s * (W / 2 + .045), .34, -.06), (s * (W / 2 + .045), .325, 0), (s * (W / 2 + .045), .34, .06), (s * (W / 2 + .035), .4, .12), (s * (W / 2 + .01), .43, .13)], .015, 8)
    m.box('Brass', 0, .52, D / 2 + .006, .15, .13, .012, .006); m.box('Black', 0, .5, D / 2 + .013, .01, .03, .003, .001); [m.box('Brass', x, .53, D / 2 + .008, .05, .1, .016, .006) for x in (-.42, .42)]
    with m.part('lid', (0, hy, -D / 2)):
        bands(hy + .006, H, 1); [m.box('Iron', x, H + .002, 0, .05, .012, D, .003) for x in (-W / 2 + .02, -.24, .24, W / 2 - .02)]; [m.box('Trunk', 0, H + .004, z, W, .02, .05, .006, 'x') for z in (-.2, .2)]; [m.box('Iron', 0, H - .004, s * (D / 2 - .012), W, .03, .03, .004) for s in (-1, 1)]
        m.box('Brass', 0, hy + .06, D / 2 + .012, .075, .12, .012, .005); m.ball('Brass', 0, hy + .04, D / 2 + .018, .018, 10); [m.box('Brass', x, hy + .045, D / 2 + .012, .04, .08, .012, .005) for x in (-.42, .42)]
@shape('furniture', '舞台佈景板', '畫布正面朝 +z，背面有斜撐和沙包')
def stage_flat(m):
    W, H = 1.5, 2.6
    for s in (-1, 1): m.box('Wood', s * (W / 2 - .03), H / 2 + .02, 0, .06, H - .04, .05, .006); m.box('Wood', s * (W / 2 - .03), .025, -.2, .07, .05, .85, .008)
    for y in (H - .03, .1, H / 2): m.box('Wood', 0, y, 0 if y != H / 2 else -.01, W - .1, .06, .05 if y != H / 2 else .03, .006)
    n = 24; k = 30; u, v = lin(0, 1, n), lin(0, 1, k); w, h = W - .15, H - .22; P = np.array([[(-w / 2 + w * a, .15 + h * b, .03 + .006 * sn(a * 9 + b * 4) + .008 * max(0, .15 - min(b, 1 - b)) * sn(a * 40) * 6) for a in u] for b in v]); m.grid('Seascape', P, uv=np.dstack(np.meshgrid(u, v)))
    for i in range(9): x = -w / 2 + .04 + i * (w - .08) / 8; [m.tube('Rope', [(x, y, .034), (x, y + s * .05, .034), (x, y + s * .065, 0)], .004, 5) for y, s in ((.17 + h - .03, 1), (.18, -1))]
    for i in range(12): y = .22 + i * (h - .12) / 11; [m.tube('Rope', [(s * (w / 2 - .02), y, .034), (s * (w / 2 + .03), y, .034), (s * (w / 2 + .045), y, 0)], .004, 5) for s in (-1, 1)]
    for s in (-1, 1):
        a, b = V(s * (W / 2 - .03), 1.75, -.02), V(s * (W / 2 - .03), .05, -.55); d = b - a; L = np.linalg.norm(d)
        with m.at(*((a + b) / 2), rot('x', np.degrees(np.arctan2(.53, 1.7)))): m.box('Wood', 0, 0, 0, .045, L, .035, .005)
        sheet(m, 'Canvas', .22, .36, .08, .1, 3, s * (W / 2 - .1), -.42, 3 + s, 14, 14); sheet(m, 'Canvas', .2, .3, .17, .09, 3, s * (W / 2 - .11), -.4, 6 + s, 14, 14) if s < 0 else None

# ---------- ship fittings
def door_frame(m, w, H=2.4):
    for s in (-1, 1): x = s * (w / 2 + .055); m.box('Mahogany', x, H / 2, 0, .11, H, .2, .008); [m.box('Mahogany', x + s * .01, H / 2, q * .105, .09, H, .02, .008) or m.box('Mahogany', x, .11, q * .115, .13, .22, .03, .008) for q in (-1, 1)]
    m.box('Mahogany', 0, H - .06, 0, w + .02, .12, .2, .008); [m.box('Mahogany', 0, H - .05, q * .105, w + .22, .1, .024, .008) or m.box('Mahogany', 0, H + .01, q * .11, w + .28, .035, .05, .01) for q in (-1, 1)]; m.box('Brass', 0, .008, 0, w, .016, .2, .004)
def handle(m, x, y):
    for q in (-1, 1): m.box('Brass', x, y, q * .028, .045, .2, .008, .003); m.cyl('Brass', x, y + .03, q * .045, .012, .035, 12, 'z'); m.tube('Brass', [(x, y + .03, q * .06), (x + .03, y + .03, q * .064), (x + .12, y + .024, q * .062)], [.011, .01, .008]); m.box('Black', x, y - .05, q * .0325, .006, .022, .002, .0005)
@shape('fittings', '客房艙門', '門片是獨立零件 leaf，軸心在 +x 側；門洞寬 0.92 m、高 2.28 m')
def cabin_door(m):
    w, h = .92, 2.28; door_frame(m, w)
    with m.part('leaf', (w / 2, 0, 0)):
        m.box('Mahogany', 0, h / 2 + .01, 0, w - .008, h - .02, .042, .004)
        for q in (-1, 1): [m.panel('Mahogany', 0, y, q * .024, w - .2, hh, .022, .035, face=q) or m.box('Mahogany', 0, y, q * .023, w - .33, hh - .13, .014, .006) for y, hh in ((1.52, 1.16), (.58, .5))]; m.box('Brass', 0, .13, q * .0225, w - .06, .2, .004, .001)
        handle(m, -w / 2 + .075, 1.02); [m.cyl('Brass', w / 2, y, .022, .009, .1, 10) for y in (.3, 1.15, 2.0)]
@shape('fittings', '陽台玻璃門', '門片是獨立零件 leaf，軸心在 +x 側；門洞尺寸跟客房艙門一樣')
def balcony_door(m):
    w, h = .92, 2.28; door_frame(m, w)
    with m.part('leaf', (w / 2, 0, 0)):
        for s in (-1, 1): m.box('Mahogany', s * (w / 2 - .064), h / 2 + .01, 0, .12, h - .02, .042, .004)
        for y, hh in ((h - .075, .13), (.12, .22), (1.13, .13)): m.box('Mahogany', 0, y, 0, w - .24, hh, .042, .004)
        for y0, y1 in ((.23, 1.065), (1.195, 2.14)):
            c, hh = (y0 + y1) / 2, y1 - y0; m.box('Glass', 0, c, 0, w - .24, hh, .008, .001); m.box('Mahogany', 0, c, 0, .024, hh, .034, .005); m.box('Mahogany', 0, c, 0, w - .24, .024, .034, .005); [m.panel('Brass', 0, c, q * .021, w - .21, hh + .03, .008, .016, face=q) for q in (-1, 1)]
        for q in (-1, 1): [m.box('Brass', s * (w / 2 - .06), y, q * .0225, .1, .1, .004, .001) for s in (-1, 1) for y in (.08, h - .06)]
        handle(m, -w / 2 + .062, 1.13); [m.cyl('Brass', w / 2, y, .022, .009, .1, 10) for y in (.3, 1.15, 2.0)]
@shape('fittings', '求救電話', '掛牆用，背面在 z=0，原點在機身中心；聽筒是獨立零件 handset', floor=False)
def emergency_phone(m):
    m.box('Cream', 0, 0, .008, .56, .6, .016, .005); m.box('RedEnamel', .04, .02, .075, .27, .42, .12, .025); m.box('RedEnamel', .04, .02, .13, .285, .435, .03, .014); [m.cyl('RedEnamel', .04 + x, y, .03, .022, .03, 12, 'z') for x in (-.09, .09) for y in (.25, -.21)]
    m.panel('Brass', .04, .13, .148, .13, .06, .008, .008); m.box('Cream', .04, .13, .146, .11, .045, .004, .001); m.box('Brass', .05, -.1, .148, .09, .055, .006, .002); [m.ball('Brass', .05 + x, -.1, .152, .004, 6) for x in (-.036, .036)]; m.box('Brass', -.05, .01, .15, .11, .045, .016, .005); m.cyl('Brass', -.02, .01, .162, .02, .016, 14, 'z'); [m.box('Brass', .185, y, .12, .03, .05, .04, .006) for y in (.15, -.1)]
    m.cyl('Brass', .2, .0, .075, .014, .05, 12, 'x'); m.tube('Steel', [(.22, 0, .075), (.232, 0, .075), (.24, -.05, .085), (.245, -.09, .09)], .007); m.cyl('Black', .27, -.09, .09, .013, .05, 12, 'x')
    for y in (.09, -.05): m.box('Brass', -.13, y, .075, .1, .016, .02, .004); m.box('Brass', -.175, y, .1, .014, .03, .05, .004)
    with m.part('handset', (-.18, .02, .1)):
        x = -.18; m.tube('Black', [(x, .15, .105), (x - .012, .1, .115), (x - .018, .02, .12), (x - .012, -.06, .115), (x, -.11, .105)], [.02, .017, .015, .017, .02], 12)
        for y, t in ((.165, 14), (-.125, -14)): m.lathe('Black', [(0, 0), (.03, .0), (.037, .012), (.036, .03), (.022, .05), (0, .055)], 18, x + .03, y, .1, rot('z', 90 - t))
        t = lin(0, 1, 170); a = t * 2 * pi * 17; bx = x + .03 + .13 * t; by = -.17 - .19 * sn(pi * t) ** .8 + .06 * t; m.tube('Black', np.stack([bx + .012 * cs(a), by, .09 + .012 * sn(a)], 1), .0035, 5)
@shape('fittings', '黃銅舷窗', '掛牆用，背面在 z=0，原點在圓心，外徑 0.9 m', floor=False)
def porthole(m):
    R = rot('x', 90); m.lathe('Brass', [(.45, 0), (.45, .022), (.44, .03), (.385, .032), (.38, .05), (.365, .058), (.345, .055), (.335, .03), (.335, 0)], 48, 0, 0, 0, R, ang=45); m.torus('Brass', 0, 0, .05, .355, .016, 48, 8); m.lathe('Glass', [(.338, .012), (.2, .02), (0, .024)], 36, 0, 0, 0, R, ang=80)
    [m.lathe('Brass', [(.0, 0), (.016, .0), (.014, .012), (0, .015)][::1], 8, .417 * cs(t), .417 * sn(t), .03, R) for t in np.arange(12) / 12 * 2 * pi + .13]
    for t in np.radians([40, 140, 220, 320]):
        with m.at(.4 * cs(t), .4 * sn(t), .04, rot('z', np.degrees(t))): m.box('Brass', 0, 0, .008, .09, .036, .02, .006); m.cyl('Brass', .012, 0, .04, .012, .07, 12, 'z'); m.box('Brass', .012, 0, .075, .02, .09, .012, .005); [m.ball('Brass', .012, s * .045, .078, .013, 8) for s in (-1, 1)]
    for y in (-.05, .05): m.box('Brass', -.41, y, .045, .07, .04, .035, .008)
    m.cyl('Brass', -.425, 0, .055, .013, .2, 12)
@shape('lighting', '圓形吸頂燈', '掛天花板用，頂面在 y=0，燈往下；燈罩材質叫 Lamp，會自發光', floor=False)
def ceiling_lamp(m):
    m.lathe('Brass', [(.225, -.075), (.245, -.07), (.25, -.05), (.265, -.03), (.265, 0), (0, 0)][::1], 40, ang=45); n = 120; a = np.arange(n) / n * 2 * pi; k = 1 + .02 * np.where(np.arange(n) % 2, 1, -1); G = []
    for t in lin(0, pi / 2, 9): r = .228 * sn(t); G.append(np.stack([r * k * sn(a), np.full(n, -.07 - .075 * cs(t)), r * k * cs(a)], 1))
    m.grid('Lamp', G, True, ang=25); m.torus('Brass', 0, -.075, 0, .235, .012, 40, 8, 'y'); m.lathe('Brass', [(0, -.175), (.012, -.168), (.02, -.155), (.012, -.145), (0, -.145)], 14); [m.box('Brass', s * .25, -.06, 0, .035, .05, .05, .008) for s in (-1, 1)]
@shape('fittings', '陽台欄杆', '寬 1.6 m，可以左右一直接')
def balcony_railing(m):
    W, H = 1.6, 1.1; m.lathe('Mahogany', [(.0, -W / 2), (.04, -W / 2), (.04, W / 2), (0, W / 2)], 18, 0, H - .035, 0, rot('z', 90), sz=1.05); m.box('Wood', 0, .025, 0, W, .05, .16, .008, 'x')
    for y in (.17, .92): m.cyl('Brass', 0, y, 0, .017, W, 12, 'x', .001)
    for x in (-W / 2 + .06, 0, W / 2 - .06): m.lathe('Brass', [(0, .05), (.055, .05), (.055, .062), (.03, .075), (.024, .1), (.024, .14), (.037, .155), (.037, .185), (.024, .2), (.024, .89), (.037, .905), (.037, .935), (.024, .95), (.024, 1.0), (.035, 1.015), (.035, 1.035), (0, 1.035)], 18, x, 0, 0)
    b = [(.0085, .17), (.015, .2), (.008, .225), (.0085, .4), (.014, .53), (.0085, .66), (.008, .865), (.015, .89), (.0085, .92)]
    for x in np.r_[lin(-.64, -.1, 5), lin(.1, .64, 5)]: m.lathe('Brass', b, 10, x, 0, 0, ang=60)
@shape('fittings', '陽台隔板', '寬 1.5 m、高 1.85 m，擋住視線')
def balcony_divider(m):
    W, H = 1.5, 1.85
    for s in (-1, 1): x = s * (W / 2 - .05); m.box('Cream', x, H / 2 - .01, 0, .1, H - .06, .1, .012, 'y'); m.box('Mahogany', x, H - .02, 0, .14, .05, .14, .012); m.box('Mahogany', x, H - .055, 0, .115, .025, .115, .008); m.box('Brass', x, .01, 0, .18, .02, .16, .004); [m.box('Brass', x, .1, q * .053, .07, .16, .006, .003) for q in (-1, 1)]
    m.box('Mahogany', 0, H - .09, 0, W - .18, .07, .09, .015); m.box('Cream', 0, .13, 0, W - .18, .12, .06, .008, 'x'); m.box('Cream', 0, H - .19, 0, W - .18, .13, .06, .008, 'x'); m.box('Cream', 0, .9, 0, .11, H - .5, .06, .006, 'y'); [m.box('Cream', s * (W / 2 - .15), .9, 0, .1, H - .5, .06, .006, 'y') for s in (-1, 1)]
    for s in (-1, 1): [m.box('Cream', s * (.055 + .0475 + i * .097), .92, 0, .094, H - .54, .03, .006, 'y') for i in range(6)]
    for q in (-1, 1):
        for sx in (-1, 1):
            for y, sy in ((.13, 1), (H - .19, -1)): m.box('Brass', sx * (W / 2 - .16), y, q * .032, .13, .035, .005, .002); m.box('Brass', sx * (W / 2 - .115), y + sy * .06, q * .032, .035, .15, .005, .002)
@shape('props', '老式滅火器', '壓把是獨立零件 lever')
def fire_extinguisher(m):
    r = .078; p = [(0, 0), (r + .003, 0), (r + .003, .015), (r, .02)]; [p.extend([(r, y), (r + .004, y + .006), (r, y + .012)]) for y in (.045, .065, .085)]; p += [(r, .34)]; [p.extend([(r, y), (r + .004, y + .006), (r, y + .012)]) for y in (.35, .37, .39)]; p += [(r, .42), (r * .96, .445), (r * .8, .468), (r * .5, .485), (.028, .49), (0, .49)]
    m.lathe('RedEnamel', p, 32, ang=45); m.lathe('Brass', [(.03, .485), (.036, .49), (.036, .505), (.026, .51), (.026, .52), (.018, .525), (.018, .55), (.024, .555), (.024, .575), (0, .58)], 18); m.box('Brass', 0, .565, 0, .03, .035, .075, .008)
    P = [[(.0785 * sn(a) * 1.01, y, .0785 * cs(a) * 1.01) for a in lin(-.42, .42, 9)] for y in (.235, .295)]; m.grid('Brass', P); m.cyl('Brass', .035, .545, 0, .008, .04, 10, 'x'); m.lathe('Brass', [(0, 0), (.017, 0), (.017, .012), (0, .012)], 14, .055, .545, 0, rot('z', -90)); m.torus('Brass', .07, .47, .01, .016, .003, 14, 5)
    m.tube('Brass', [(0, .575, -.02), (.0, .585, .02), (0, .578, .07), (0, .572, .1)], [.008, .008, .007, .006]); m.tube('Black', [(-.02, .54, 0), (-.06, .545, .01), (-.1, .52, .015), (-.115, .45, .015), (-.11, .3, .012), (-.1, .19, .01), (-.092, .13, .008)], .0085, 10); m.lathe('Brass', [(0, 0), (.009, 0), (.012, .03), (.01, .06), (0, .06)], 12, -.092, .075, .008); m.box('RedEnamel', -.085, .12, .008, .02, .022, .03, .004)
    with m.part('lever', (0, .585, -.02)): m.tube('Brass', [(0, .588, -.03), (0, .6, .01), (0, .622, .06), (0, .64, .115)], [.009, .009, .008, .006]); m.cyl('Brass', 0, .588, -.02, .008, .035, 10, 'x')

if __name__ == '__main__':
    pick = sys.argv[1:] or list(S); idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')) if os.path.exists(idx) else dict(units='metres', front='+z', categories={}); ZH = dict(furniture='家具', fittings='門窗設備', lighting='燈', nature='植物', props='手持物')
    for n in pick:
        cat, zh, note, f, kw = S[n]; cat = PLACE.get(n, cat); t = time.time(); m = Model(n); f(m); os.makedirs(os.path.join(ROOT, cat), exist_ok=True); tri, size = m.save(os.path.join(ROOT, cat, n + '.glb'), '../' * (cat.count('/') + 1) + 'tex/', **kw)
        it = dict(zh=zh, file=f'{cat}/{n}.glb', tris=tri, size=size, parts=[p for p in m.parts if p != 'body']); it.update(note=note) if note else 0; I['categories'].setdefault(cat, dict(zh=PLACE_ZH.get(cat) or ZH[cat], items={}))['items'][n] = it; print(f'{n:20s}{tri:7d} tris {size} {time.time() - t:.0f}s', flush=True)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
