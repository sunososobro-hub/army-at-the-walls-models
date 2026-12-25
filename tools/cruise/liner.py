"""The whole liner seen from outside (#207). python3 tools/cruise/liner.py
Balconies are real recesses: the upper half of each cabin sits 1.7 m back, the lower half (glass and chairs) is on the front plane, both cut from balcony_wall_c.
Same origin, outer size, node and material names as the first one in ship.py. After docs/refs/cruise/liner_exterior.jpg; no real ship is copied, how the davits and masts are built is a guess."""
import os, sys, json, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ship import *; import kit
from kit import Model, MATS
A = np.array; NAME = 'ocean_liner'; BAND = (.42, .34, .24); FACADE = (.8, .8, .8)                    # emission: the game multiplies it by 9, full strength burnt the bow white
def tint(mat, *c):
    k = mat + '|' + ','.join(f'{v:.2f}' for v in (c if len(c) == 3 else c * 3)); MATS.setdefault(k, MATS[mat]); return k
class Ship(Model):
    def tris(s, mat, P, UV, ang=40): super().tris(mat, P, UV if 'c' in MATS[mat] else np.zeros_like(A(UV, float)), ang)      # plain colours need no uv: corners can be shared
    def quad(s, mat, a, b, c, d, out, uv=None, ang=40):
        """one flat quad turned to face `out`"""
        P = A([a, b, c, d], float); U = A(uv or [(0, 0)] * 4, float)
        if np.cross(P[1] - P[0], P[2] - P[0]) @ A(out, float) < 0: P, U = P[::-1], U[::-1]
        s.quads(mat, [P], [U], ang)
    def bx(s, mat, x, y, z, w, h, d, skip=''):
        """plain box, 12 triangles; skip: faces nobody sees, e.g. 'y-'"""
        for a in range(3):
            for g in (-1, 1):
                if 'xyz'[a] + ('-' if g < 0 else '+') in skip.split(): continue
                e = A((w, h, d)) / 2; o = np.zeros(3); o[a] = g; b, c = (a + 1) % 3, (a + 2) % 3; P = []
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v = o * e; v[b] = i * e[b]; v[c] = j * e[c]; P.append(v + (x, y, z))
                k = MATS[mat].get('m', 1); s.quad(mat, *P, o, [(q[b] / k, q[c] / k) for q in P], 30)
    def bake(s, **kw):
        out, rgb = {}, []
        for nn, mats in super().bake(**kw).items():
            by = {}
            for k, (U, i, ao) in mats.items():
                b, _, c = k.partition('|'); c = A([float(v) for v in c.split(',')]) if c else np.ones(3); x, y, z, ny = U[:, 0], U[:, 1], U[:, 2], U[:, 4]
                if b in ('Hull', 'Boot'): ao = np.interp(y, [-9, -2, 0, 12.5], [.55, .85, .8, 1]) * (1 + .12 * np.minimum(ny, 0))     # big smooth sheets: a few corners would leave stains
                elif k.endswith('|1.00,1.00,1.00'): ao = np.ones(len(U))                         # funnel sides: only corners by the brass rings
                elif b not in ('Facade', 'Band', 'Lamp', 'Pool', 'Alarm'): ao = np.clip(ao * (1 + np.where(ny < 0, .3, .05) * ny), .12, 1)
                by.setdefault(b, []).append((U, i, ao[:, None] * c))
            out[nn] = {}
            for b, Q in by.items():
                at = np.cumsum([0] + [len(U) for U, _, _ in Q]); col = np.concatenate([c for _, _, c in Q]); rgb.append(np.clip(col, 0, 1)); out[nn][b] = (np.concatenate([U for U, _, _ in Q]), np.concatenate([i + a for (_, i, _), a in zip(Q, at)]), col.mean(1))
        s.rgb = rgb; return out
    def save(s, path, tex, **kw):
        r = super().save(path, tex, **kw); b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:]); q = iter(s.rgb)
        for p in j['meshes'][0]['primitives']: a = j['accessors'][p['attributes']['COLOR_0']]; c = next(q); assert a['count'] == len(c); o = j['bufferViews'][a['bufferView']]['byteOffset']; B[o:o + 4 * len(c)] = np.c_[(c * 255).astype(np.uint8), np.full(len(c), 255, np.uint8)].tobytes()
        for m in j['materials']:
            if m['name'] in ('Band', 'Facade'): m['emissiveFactor'] = list(BAND if m['name'] == 'Band' else FACADE)
        B = pack(j, B); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(B)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B)); return r

def pack(j, B):
    """texture coordinates inside 0..1 fit in two bytes each (plain glTF, no extension)"""
    uv = {p['attributes']['TEXCOORD_0'] for h in j['meshes'] for p in h['primitives']}; out = bytearray(); at = {a['bufferView']: k for k, a in enumerate(j['accessors'])}
    for i, v in enumerate(j['bufferViews']):
        d = bytes(B[v['byteOffset']:v['byteOffset'] + v['byteLength']]); a = j['accessors'][at[i]]
        if at[i] in uv:
            u = np.frombuffer(d, np.float32)
            if u.min() >= 0 and u.max() <= 1: d = np.round(u * 65535).astype(np.uint16).tobytes(); a.update(componentType=5123, normalized=True)
        out += b'\0' * (-len(out) % 4); v.update(byteOffset=len(out), byteLength=len(d)); out += d
    out += b'\0' * (-len(out) % 4); j['buffers'] = [dict(byteLength=len(out))]; return out

W, FL, N, Y0 = 20.6, 3.0, 12, 15.; YT = Y0 + N * FL; SLOT = (-6, 18); CANYON = (-34, 60); BM = 21.
RNG = np.random.default_rng(207)
# ---------- cabins and windows
LIT = [(1, 0), (4, 0), (6, 0), (0, 1), (3, 1), (6, 1), (1, 2), (5, 2), (7, 2), (0, 3), (2, 3), (4, 3), (6, 3), (0, 4), (2, 4), (5, 4), (7, 4)]; DARK = [(i, j) for i in range(8) for j in range(5) if (i, j) not in LIT]
def cabin_uv():
    i, j = (LIT if RNG.random() < .36 else DARK)[RNG.integers(17)]; u0, u1 = (i + .035) / 8, (i + .965) / 8; f = lambda y: 1 - (j * 146.5 + y) / 732
    return u0, u1, f(4), f(62), f(121)
FIN = [(.02, 1 - 131 / 732), (.98, 1 - 131 / 732), (.98, 1 - 139 / 732), (.02, 1 - 139 / 732)]           # the white slab in the same picture: Facade is two-sided
def cabins(m, P, Nn, y, depth=1.7, open_top=False):
    """P: cell corners along the facade (x, z), Nn: outward normals. Slab edges are made by slab()"""
    lo, mid, hi = y + .06, y + 1.2, y + FL - .5; depth = np.broadcast_to(depth, len(P)); q = lambda i, h, d: (P[i][0] - Nn[i][0] * (d if np.ndim(d) == 0 else d[i]), h, P[i][1] - Nn[i][1] * (d if np.ndim(d) == 0 else d[i]))
    for i in range(len(P) - 1):
        o = (Nn[i][0] + Nn[i + 1][0], 0, Nn[i][1] + Nn[i + 1][1]); u0, u1, a, b, c = cabin_uv()
        m.quad(tint('Facade', .80, .78, .76), q(i, y, depth), q(i + 1, y, depth), q(i + 1, hi, depth), q(i, hi, depth), o, [(u0, c), (u1, c), (u1, a), (u0, a)])
        if not open_top: m.quad('Facade', q(i, lo, .05), q(i + 1, lo, .05), q(i + 1, mid, .05), q(i, mid, .05), o, [(u0, c), (u1, c), (u1, b), (u0, b)])
    for i in range(len(P)):                                                          # partitions
        t = A((-Nn[i][1], Nn[i][0])) * .13; c = lambda s, h, d: tuple(A(q(i, h, d)) + (s * t[0], 0, s * t[1])); n = (Nn[i][0], 0, Nn[i][1])
        if open_top: m.quad(tint('Facade', .9), c(0, mid - .3, .2), c(0, mid - .3, depth), c(0, hi, depth), c(0, hi, depth * .7), (t[0], 0, t[1]), FIN); continue
        m.quad('White', c(-1, lo, -.08), c(1, lo, -.08), c(1, hi, -.08), c(-1, hi, -.08), n); m.quad(tint('Facade', .8), c(0, mid, -.05), c(0, mid, depth), c(0, hi, depth), c(0, hi, -.05), (t[0], 0, t[1]), FIN)
def band_uv(lit): k = [0, 3, 5, 6, 7, 13, 14, 15][RNG.integers(8)] if RNG.random() < lit else [8, 9, 10, 11, 12, 1, 2, 4][RNG.integers(8)]; return (k + .02) / 16, (k + .98) / 16
def windows(m, P, Nn, y0, y1, lit=.2, lean=0., mat='Band'):
    for i in range(len(P) - 1):
        u0, u1 = band_uv(lit); o = (Nn[i][0] + Nn[i + 1][0], 0, Nn[i][1] + Nn[i + 1][1]); f = lambda j, h, d: (P[j][0] + Nn[j][0] * d, h, P[j][1] + Nn[j][1] * d)
        m.quad(mat, f(i, y0, 0), f(i + 1, y0, 0), f(i + 1, y1, lean), f(i, y1, lean), o, [(u0, .47), (u1, .47), (u1, .53), (u0, .53)])
def normals(P, closed=False):
    P = A(P, float); t = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def even(P, step=None, n=None):
    P = A(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = n or max(int(round(d[-1] / step)), 1); s = lin(0, d[-1], n + 1); return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1)
def ribbon(m, rows, out=None, ang=35):
    """rows: [(material, [points])...]; strip k joins row k and k+1 with material k, faces `out(k)`"""
    for (mat, a), (_, b), o in zip(rows[:-1], rows[1:], out):
        a, b = A(a), A(b); Q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1); c = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); w = np.where(((c * o).sum(1) < 0)[:, None, None], Q[:, ::-1], Q); k = MATS[mat].get('m', 1); m.quads(mat, w, w[:, :, [0, 2]] / 9 if 'c' in MATS[mat] else np.zeros((len(w), 4, 2)), ang)
def slab(m, P, Nn, y, deep, rail=1.1, teak=True, edge=.5):
    """deck edge along P: soffit, fascia, solid parapet, deck strip"""
    f = lambda d, h: [(p[0] - n[0] * d, h, p[1] - n[1] * d) for p, n in zip(P, Nn)]; dd = [k if np.ndim(deep) else deep for k in (deep if np.ndim(deep) else [deep] * len(P))]
    g = lambda h: [(p[0] - n[0] * d, h, p[1] - n[1] * d) for p, n, d in zip(P, Nn, dd)]; sd = [(n[0], 0, n[1]) for n in Nn]; mid = A([(A(a) + b) / 2 for a, b in zip(sd[:-1], sd[1:])]); up = A((0, 1, 0)); dn = -up
    rows = [(tint('White', .7), g(y - edge)), ('White', f(-.12, y - edge)), ('White', f(-.12, y + rail)), (tint('White', .9), f(.14, y + rail)), ('Teak' if teak else 'White', f(.14, y)), ('', g(y))]
    if not rail: rows = [rows[0], rows[1], ('Teak', f(-.12, y)), ('', g(y))]; ribbon(m, rows, [dn, mid, up]); return
    ribbon(m, rows, [dn, mid, up, -mid, up])

# ---------- outline of the decks
R = 26
def front(i, off=0):
    """right half of the bow end of deck i, from the straight side to the centre line"""
    zf = 112 - i * 3.3 + off; a = lin(0, pi / 2, 40); return np.stack([(W + off * sn(a) ** 2) * cs(a) ** .8, zf - R + R * sn(a)], 1)
def back(i, off=0):
    zb = -148 + i * 3.4 - off; a = lin(0, pi / 2, 14); return np.concatenate([np.stack([W * (.62 + .38 * cs(a)), zb + 8 - 8 * sn(a)], 1), [(0, zb)]])
def both(half): return np.concatenate([half, (half * (-1, 1))[::-1][1:]])
ends = lambda i: (112 - i * 3.3 - R, -140 + i * 3.4)

def hull(m):
    stem = lambda y: 160 + 10.6 * np.clip(y / 18, 0, 1) ** 1.25; yb = lambda z: -9 + 8.6 * np.clip((-98 - z) / 62, 0, 1) ** 1.35
    S = np.r_[lin(-160, -146, 6), lin(-138, -98, 5), lin(-60, 45, 4)]; T = 1 - (1 - lin(0, 1, 17)[1:]) ** 1.25
    def pt(z, t, y, k, rise=0):
        """z behind the bow, or t = 0..1 from z 45 to the stem"""
        z = z if t is None else 45 + t * (stem(y) - 45); q = max((z - 45) / (stem(y) - 45), 0); fl = np.clip((y + 9) / 27, 0, 1); b = BM * (1 - q ** (1.75 + 1.5 * fl))
        st = np.clip((-105 - z) / 55, 0, 1); u = np.clip((-146 - z) / 14, 0, 1); b *= (1 - .10 * st ** 2) * (1 - .42 * u ** 2.6); up = np.clip((-98 - z) / 62, 0, 1) * np.clip((3 - y) / 11, 0, 1); return max(b * k * (1 - .5 * up), .06 if k else 0), y, z
    Q = [(z, None) for z in S] + [(None, t) for t in T]; zz = lambda z, t: z if t is None else 45 + t * 115
    top = lambda z: 15 + 3.2 * np.clip((z - 90) / 80, 0, 1) ** 2
    row = lambda f, k=1.: [pt(z, t, f(zz(z, t)) if callable(f) else f, k) for z, t in Q]
    def skin(mat, rows, ang=60): m.grid(mat, rows, flip=True, ang=ang); m.grid(mat, [[(-x, y, z) for x, y, z in r] for r in rows], ang=ang)
    low = lambda f: (lambda z: yb(z) * (1 - f)); skin('Boot', [row(low(f), k) for f, k in ((0, 0), (0, .62), (.09, .86), (.3, .97), (.65, 1), (1, 1))])
    skin('White', [row(0., 1.003), row(.55, 1.003)]); blue = lambda f: (lambda z: .55 + f * (top(z) - 2.9)); skin('Hull', [row(blue(f)) for f in (0, .25, .5, .75, 1)])
    skin('Brass', [row(lambda z: blue(1)(z) - .28, 1.004), row(lambda z: blue(1)(z) + .05, 1.004)]); skin('White', [row(blue(1)), row(top), row(lambda z: top(z) + 1.1)]); skin('White', [[(x - .3 if x > .4 else .03, y, z - (.4 if z > 165 else 0)) for x, y, z in row(f)] for f in (lambda z: top(z) + 1.1, top)])
    skin('White', [row(lambda z: top(z) + 1.1), [(x - .3 if x > .4 else .03, y, z - (.4 if z > 165 else 0)) for x, y, z in row(lambda z: top(z) + 1.1)]])
    # transom
    lv = [(-.4, 'Boot'), (0, 'White')] + [(.55 + 12.1 * f, 'Hull') for f in (0, .25, .5, .75)] + [(12.65, 'White'), (15, 'White'), (16.1, '')]; X = [1, .5, 0, -.5, -1]
    for (a, k), (b, _) in zip(lv[:-1], lv[1:]): m.grid(k, [[(e * pt(-160, None, y, 1)[0], y, -160 - 0 * e) for e in X] for y in (a, b)])
    for x in (-7, -3.5, 0, 3.5, 7): m.quad('Black', (x - 1.2, 9, -160.04), (x + 1.2, 9, -160.04), (x + 1.2, 10.4, -160.04), (x - 1.2, 10.4, -160.04), (0, 0, -1))
    # round portholes in a pale rim
    def side(z, y):
        t = None if z < 45 else (z - 45) / (stem(y) - 45); return pt(z, t, y, 1)[0]
    a = np.arange(6) / 6 * 2 * pi + pi / 6
    for y, z0, z1, dz, r in ((4.6, -128, 118, 4.1, .42), (8.6, -134, 128, 4.1, .55)):
        for k, z in enumerate(np.arange(z0, z1, dz)):
            if k % 9 == 8: continue
            for s in (-1, 1):
                w = 'Lamp' if RNG.random() < .4 else 'Black'; x = s * (side(z, y) + .07); e = side(z + 1, y) - side(z - 1, y); H6 = [(x + s * .5 * e * r * cs(b), y + r * sn(b), z + r * cs(b)) for b in a][::-s]
                m.tris(w, [[H6[0], H6[i], H6[i + 1]] for i in range(1, 5)], np.zeros((4, 3, 2)))
    line = lambda mat, s, y0, y1, za, zb: m.quad(mat, *[(s * (side(z, y) + .05), y, z) for z, y in ((za, y0), (zb, y0), (zb, y1), (za, y1))], (s, 0, 0))
    for s in (-1, 1):
        for z, w, y0, y1 in ((66, 5, 1.6, 6.9), (24, 4, 1.6, 5.9), (-31, 6, 1.6, 6.9), (-83, 5, 1.6, 6.9)):                               # shell doors: a thin seam
            for a0, a1, b0, b1 in ((z, z + .16, y0, y1), (z + w, z + w + .16, y0, y1), (z, z + w, y0, y0 + .16), (z, z + w, y1, y1 + .16)): line('Black', s, b0, b1, a0, a1)
        line('Dark', s, 6.6, 10.6, 142.6, 146); line(tint('White', .5), s, 7.2, 10.2, 144.05, 144.55); line(tint('White', .5), s, 7.2, 7.75, 143.0, 145.6)      # anchor in its pocket
        for z in (128, 133, 138): b = np.arange(10) / 10 * 2 * pi; C = [(s * (side(z + 1.3 * cs(q), -5) * (.985) + .12), -5 + 1.3 * sn(q), z + 1.3 * cs(q)) for q in b][::-s]; m.tris('Dark', [[C[0], C[i], C[i + 1]] for i in range(1, 9)], np.zeros((8, 3, 2)))
        # shaft, propeller and rudder
        x = s * 7.5; m.tube('Boot', [(x, -4.6, -112), (x, -5.3, -145)], [.9, .8], 7); m.lathe('Brass', [(0, -1.4), (.5, -1), (.8, 0), (.7, .6)], 7, x, -5.3, -146, rot('x', 90))
        for k in range(4): c = rot('z', 90 * k + 20); m.quads('Brass', [[tuple(c @ A(p) + (x, -5.3, -145.8)) for p in q] for q in (((-.3, .4, -.3), (.3, .4, .3), (1.0, 2.4, .6), (-.7, 2.6, -.5)), ((-.7, 2.6, -.5), (1.0, 2.4, .6), (.3, .4, .3), (-.3, .4, -.3)))], np.zeros((2, 4, 2)))
        m.box('Boot', x, -4.4, -151, .7, 7, 4.4, .25)
    m.lathe('Boot', [(0, -9.5), (1.6, -9), (2.75, -5), (2.9, 0), (2.5, 4), (1.4, 6.2), (0, 7)], 12, 0, -5.6, 166.5, rot('x', 90), ang=80)
    zs = np.r_[lin(82, 150, 9), lin(156, 169.4, 6)]; e = [side(z, min(top(z), 15 + 3.2 * ((z - 90) / 80) ** 2 if z > 90 else 15)) - .3 for z in zs]                         # foredeck
    m.grid('Teak', [[(-max(x, .05), top(z) + .02, z) for x, z in zip(e, zs)], [(max(x, .05), top(z) + .02, z) for x, z in zip(e, zs)]], uv=np.dstack(np.meshgrid(zs / 9, [-2.3, 2.3])).astype(float))
    zs = [-159.7, -156, -150, -140, -128]; e = [side(z, 15) - .3 for z in zs]; m.grid('Teak', [[(-x, 15.02, z) for x, z in zip(e, zs)], [(x, 15.02, z) for x, z in zip(e, zs)]], uv=np.dstack(np.meshgrid(A(zs) / 9, [-2.3, 2.3])).astype(float))
    # helipad follows the sheer
    ring = lambda r, n=32: [(r * sn(t), top(138 + r * cs(t)) + .12, 138 + r * cs(t)) for t in np.arange(n) / n * 2 * pi]; m.grid('Yellow', [ring(8.8), ring(9.6)], True, flip=True); m.grid('White', [ring(6.3), ring(6.6)], True, flip=True)
    for x, z, w, d in ((-1.9, 0, .9, 6), (1.9, 0, .9, 6), (0, 0, 2.9, .9)): h = lambda q: top(q) + .13; m.quad('White', (x - w / 2, h(138 + z - d / 2), 138 + z - d / 2), (x + w / 2, h(138 + z - d / 2), 138 + z - d / 2), (x + w / 2, h(138 + z + d / 2), 138 + z + d / 2), (x - w / 2, h(138 + z + d / 2), 138 + z + d / 2), (0, 1, 0))
    m.box('White', 0, top(158) + .9, 158, 3.4, 1.8, 2.4, .2); [m.cyl('Dark', x, top(154) + .6, 154, .8, 1.6, 8, 'x') for x in (-2.6, 2.6)]; m.tube('White', [(0, top(166), 166), (0, 25.2, 167.6)], [.28, .12], 5)
    return top

def boat(m, s, z):
    x, y = s * 19.5, 16.75; n = 6; T = lin(-1, 1, n); b = np.maximum(1 - np.abs(T) ** 2.8, 0) ** .6 * 1.55 + .06; L = 4.5
    prof = [('Orange', 0, .05), ('Orange', .82, .55), (tint('White', .95), 1, 1.35), ('Black', .94, 1.72), ('White', .82, 2.2), ('White', .5, 2.62), ('', 0, 2.75)]
    for d in (1, -1):
        for k, ((mat, w, h), (_, w1, h1)) in enumerate(zip(prof[:-1], prof[1:])):
            if d != s and k < 4: continue
            row = lambda w, h: [(x + d * b[i] * w, y + h * (1 if h > 1.3 else 1 - .0 * T[i]) + (.3 * T[i] ** 4 if h < 1 else 0), z + T[i] * L * (1 if h > .5 else .9)) for i in range(n)]; m.grid(mat, [row(w, h), row(w1, h1)], flip=d > 0, ang=50)
    for q in (-3.1, 3.1): m.tube(tint('White', .97), [(s * 17.7, 16.2, z + q), (s * 17.9, 20.2, z + q), (s * 20.3, 20.5, z + q)], .27, 3); m.quad('Black', (s * 19.5, 19.4, z + q - .07), (s * 19.5, 19.4, z + q + .07), (s * 19.5, 20.4, z + q + .07), (s * 19.5, 20.4, z + q - .07), (s, 0, 0))

def decks(m):
    for i in range(N):
        y = Y0 + i * FL; za, zb = ends(i)
        # bow: curved terraces, window wall set back under the next one
        P = both(even(np.r_[[(W, za - .1)], front(i, 1.5)], n=14)); Nn = -normals(P); Nn[0], Nn[-1] = (1, 0), (-1, 0); Nn *= np.sign((Nn * (P - (0, za))).sum(1))[:, None]; dp = 1.7 + 1.75 * Nn[:, 1] ** 2
        if i: slab(m, P, Nn, y, dp + .3)
        Q = P - Nn * dp[:, None]; Q2 = even(Q, 3.); n2 = normals(Q2); n2 *= np.sign((n2 * (Q2 - (0, za - 9))).sum(1))[:, None]; windows(m, Q2, n2, y, y + FL, .24)
        # stern: cabins in steps
        if i >= 1:
            K = both(even(np.r_[[(W, zb + .1)], back(i, 1.4)], n=7)); Kn = normals(K); Kn *= np.sign((Kn * (K - (0, zb + 6))).sum(1))[:, None]; Kn[0], Kn[-1] = (1, 0), (-1, 0); dk = 1.7 + 1.8 * Kn[:, 1] ** 2; slab(m, K, Kn, y, dk + .3); cabins(m, K, Kn, y, dk, True)
        else: K = both(even(back(0), n=10)) * (.95, 1); Kn = normals(K); Kn *= np.sign((Kn * (K - (0, zb + 6))).sum(1))[:, None]; windows(m, even(K, 3.), normals(even(K, 3.)) * -1 if (normals(even(K, 3.)) * (even(K, 3.) - (0, zb + 6))).sum() < 0 else normals(even(K, 3.)), y, y + FL, .3)
        if i < 2: continue
        # sides: straight rows of balconies, with the garden opening
        for s in (-1, 1): [m.bx('White', s * (W - .8), y + FL / 2, z, 1.9, FL, .3, 'y+ y- x' + '+-'[s > 0]) for z in (za, zb)]      # piers where the rows meet the rounded ends
        for a, b in ((za, SLOT[1]), (SLOT[0], zb)) if i <= 8 else ((za, zb),):
            n = int(round((a - b) / 3.75)); Z = lin(a, b, n + 1)
            for s in (-1, 1):
                P = [(s * W, z) for z in Z]; Nn = [(s, 0)] * len(Z); cabins(m, P, Nn, y); k = [0, n // 2, n]; slab(m, [P[j] for j in k], [Nn[j] for j in k], y, 1.8, 0)
    # top edge of the block, and the ceiling of the opening
    for s in (-1, 1):
        a, b = ends(N - 1); k = lin(a, b, 6); slab(m, [(s * W, z) for z in k], [(s, 0)] * 6, YT, 1.0, 0, edge=.75)
        yo, yc = Y0 + 2 * FL, Y0 + 9 * FL
        for z, d in ((SLOT[1], -1), (SLOT[0], 1)):                                             # cheeks: white piers and glass lounges
            m.quad(tint('White', .86), (s * (W + .1), yo, z), (s * 7, yo, z), (s * 7, yc, z), (s * (W + .1), yc, z), (0, 0, d))
            for f in range(7):
                for x0 in (8.2, 12.2, 16.2): u0, u1 = band_uv(.5); q = [(s * x, yo + f * FL + h, z + d * .06) for x, h in ((x0, .5), (x0 + 3.2, .5), (x0 + 3.2, 2.6), (x0, 2.6))]; m.quad('Band', *q, (0, 0, d), [(u0, .47), (u1, .47), (u1, .53), (u0, .53)])
        for z in lin(SLOT[0], SLOT[1], 4)[1:-1]: m.bx('White', s * (W - .5), (yo + yc) / 2, z, .5, yc - yo, .5, 'y+ y-')
        for h in (yo + 7, yo + 14): m.bx('White', s * (W - .5), h, 6, .35, .5, 24, 'z- z+')
        for a, b, h0, h1 in ((60, SLOT[1], yo, yo + 15), (60, SLOT[1], yo + 15, YT), (SLOT[0], -34, yo, yo + 15), (SLOT[0], -34, yo + 15, YT), (*SLOT, yc, YT)):
            u = min(abs(a - b) / 29, 1); m.quad('Facade', (s * 7, h0, a), (s * 7, h0, b), (s * 7, h1, b), (s * 7, h1, a), (-s, 0, 0), [(0, 1 - (h1 - h0) / 15), (u, 1 - (h1 - h0) / 15), (u, 1), (0, 1)])
        m.quad(tint('White', .7), (s * (W + .1), yc - .5, SLOT[0]), (s * (W + .1), yc - .5, SLOT[1]), (s * 7, yc - .5, SLOT[1]), (s * 7, yc - .5, SLOT[0]), (0, -1, 0)); [m.quad('Lamp', (s * x, yc - .55, z), (s * x + .6, yc - .55, z), (s * x + .6, yc - .55, z + .6), (s * x, yc - .55, z + .6), (0, -1, 0)) for x in (10, 14, 18) for z in (-3, 5.7, 14)]
        # boat deck: two decks high, set back
        r0, r1 = ends(1)[0], ends(1)[1]; xi = s * 17.55
        for f in range(2):
            Z = lin(r0, r1, 74); windows(m, [(xi, z) for z in Z], [(s, 0)] * 74, Y0 + f * FL + .55, Y0 + f * FL + 2.45, .42); [m.quad('White', (xi, Y0 + f * FL + a, r0), (xi, Y0 + f * FL + a, r1), (xi, Y0 + f * FL + b, r1), (xi, Y0 + f * FL + b, r0), (s, 0, 0)) for a, b in ((0, .55), (2.45, 3))]
        m.quad(tint('Teak', .8), (xi, Y0 + .03, r0), (s * 20, Y0 + .03, r0), (s * 20, Y0 + .03, r1), (xi, Y0 + .03, r1), (0, 1, 0), [(0, r0 / 9), (.4, r0 / 9), (.4, r1 / 9), (0, r1 / 9)]); m.quad('White', (s * 18.9, Y0, ends(0)[0]), (s * 18.9, Y0, r0), (s * 18.9, Y0 + FL, r0), (s * 18.9, Y0 + FL, ends(0)[0]), (s, 0, 0)); [m.quad('White', (xi, Y0, z), (s * 20, Y0, z), (s * 20, Y0 + 6, z), (xi, Y0 + 6, z), (0, 0, d)) for z, d in ((r0, -1), (r1, 1))]
        fz = lin(ends(2)[0] + 4, r1, 6); slab(m, [(s * W, z) for z in fz], [(s, 0)] * 6, Y0 + 2 * FL, 3.2, 0)
        for z in [76 - 11 * k for k in range(5)] + [-42 - 11 * k for k in range(6)]: boat(m, s, z)
        for z in [81.5 - 11 * k for k in range(6)] + [18, 10, 2, -6, -14, -22, -30] + [-36.5 - 11 * k for k in range(7)] + [-109, -117, -125, -132]:
            m.bx('White', s * (W - .3), Y0 + 3, z, .45, 5.6, .55, 'y+ y-')
        for z in np.arange(-130, 80, 7.3): m.quad('Lamp', (s * 18.6, 20.42, z), (s * 19.1, 20.42, z), (s * 19.1, 20.42, z + .5), (s * 18.6, 20.42, z + .5), (0, -1, 0))
    # garden
    y = Y0 + 2 * FL + .05; [m.quad('Greens', (x, y, a), (x, y, b), (-x, y, b), (-x, y, a), (0, 1, 0)) for x, a, b in ((7, 60, SLOT[1]), (W, *SLOT[::-1]), (7, SLOT[0], -34))]; P = [(1.6 * sn(z / 7), z) for z in lin(-33, 59, 16)]; m.grid('Marble', [[(x - 1.3, y + .06, z) for x, z in P], [(x + 1.3, y + .06, z) for x, z in P]], flip=True); m.quad('Marble', (-W, y + .05, 4.4), (-W, y + .05, 7.6), (W, y + .05, 7.6), (W, y + .05, 4.4), (0, 1, 0), [(0, 0), (1, 0), (1, 9), (0, 9)])
    for z, d in ((60, -1), (-34, 1)): [m.quad('Facade', (-7, h, z), (7, h, z), (7, h + 15, z), (-7, h + 15, z), (0, 0, d), [(0, 0), (.48, 0), (.48, 1), (0, 1)]) for h in (YT - 30, YT - 15)]
    spots = [(s * x, z) for s in (-1, 1) for x, z in ((18.6, -3.5), (18.2, 1.6), (18.8, 10.4), (18.3, 15.3), (12.5, 0), (12, 12), (8.5, 16), (5, 24), (4.6, 33), (5.1, 43), (4.6, 52), (4.8, -12), (4.7, -21), (5, -29))]
    for x, z in spots: tree(m, x, y, z, RNG.uniform(3.4, 6.2) if abs(x) > 8 else RNG.uniform(3, 5))
def tree(m, x, y, z, h):
    m.tube(tint('Dark', 1., .75, .5), [(x, y, z), (x + .2, y + h * .7, z)], [.22, .12], 3)
    for k in range(2):
        a = RNG.uniform(0, 6.3); r = h * RNG.uniform(.27, .37); c = A((x + .6 * r * cs(a), y + h * (.62 + .22 * k), z + .6 * r * sn(a))); t = np.arange(5) / 5 * 2 * pi + k; j = RNG.uniform(.8, 1.2, (2, 5)); rows = [[tuple(c + (0, -.8 * r, 0))] * 5] + [[tuple(c + (r * w * q * sn(b), hh * r, r * w * q * cs(b))) for b, q in zip(t, J)] for w, hh, J in ((1, -.25, j[0]), (.78, .45, j[1]))] + [[tuple(c + (0, .9 * r, 0))] * 5]; m.grid(tint('Leaf', *(A((.82, .95, .75)) * (.78 + .17 * k))), rows, True, ang=80)

def plan(cx, cz, hw, hl, n=24, p=3.2, z0=1., z1=1.):
    """superellipse, port to starboard round; z0, z1 stretch the two ends"""
    t = np.arange(n + 1) / n * 2 * pi; c, s = sn(t), cs(t); return np.stack([cx + hw * np.sign(c) * np.abs(c) ** (2 / p), cz + hl * np.sign(s) * np.abs(s) ** (2 / p) * np.where(s > 0, z1, z0)], 1)
def house(m, P, y, h, sill=.7, head=.5, lit=.3, eave=.5, roof='White', cell=2.6, lean=0.):
    """a deckhouse on plan P (closed): plinth, window band, overhanging roof"""
    n = normals(P); n[0] = n[-1] = (n[0] + n[-1]) / 2; c = P[:-1].mean(0); n *= np.sign((n * (P - c)).sum(1))[:, None]; f = lambda d, hh: [(p[0] + q[0] * d, y + hh, p[1] + q[1] * d) for p, q in zip(P, n)]; o = [(a[0] + b[0], 0, a[1] + b[1]) for a, b in zip(n[:-1], n[1:])]; up = (0, 1, 0)
    ribbon(m, [('White', f(.06, 0)), ('White', f(.06, sill)), ('', f(-.05, sill))], [o, up]); W2 = even(P, cell); w2 = normals(W2); w2[0] = w2[-1] = (w2[0] + w2[-1]) / 2; w2 *= np.sign((w2 * (W2 - c)).sum(1))[:, None]; windows(m, W2, w2, y + sill, y + h - head, lit, lean)
    ribbon(m, [(tint('White', .75), f(lean - .05, h - head)), ('White', f(eave, h - head)), ('White', f(eave, h)), ('', f(eave - .5, h + .16))], [(0, -1, 0), o, up])
    R1 = f(eave - .5, h + .16); m.tris(roof, [[(c[0], y + h + .3, c[1]), R1[i], R1[i + 1]] if np.cross(A(R1[i]) - (c[0], y + h, c[1]), A(R1[i + 1]) - (c[0], y + h, c[1]))[1] > 0 else [(c[0], y + h + .3, c[1]), R1[i + 1], R1[i]] for i in range(len(R1) - 1)], [[(q[0] / 9, q[2] / 9) for q in ((c[0], 0, c[1]), R1[i], R1[i + 1])] for i in range(len(R1) - 1)])

def funnel_top(m, z):
    y = YT + 6.5; a = np.arange(20) / 20 * 2 * pi; ring = lambda k, h: [(4.1 * k * sn(t), y + h, z - h * .27 + 6.2 * k * cs(t)) for t in a]
    m.grid('White', [ring(1.12, -.4), ring(1.02, .5), ring(1, 1.2), ring(.985, 5)], True); m.grid(tint('Navy', 1), [ring(.99, 5.6), ring(.975, 7.6)], True); m.grid(tint('White', 1), [ring(.985, 5), ring(.98, 5.6)], True); m.grid(tint('White', 1), [ring(.97, 7.6), ring(.95, 11.5)], True); m.grid('Dark', [ring(.95, 11.5), ring(.97, 12.6), ring(.86, 12.8), ring(.8, 11.2), ring(.02, 11.2)], True)
    for h, k in ((5.3, 1.0), (7.5, .985), (11.3, .965)): m.grid('Brass', [ring(k + .012, h), ring(k + .012, h + .4), ring(k - .02, h + .42)], True)
    for x, dz, r in ((-1.7, -2.6, .75), (1.7, -2.6, .75), (0, .2, .9), (-1.7, 2.9, .7), (1.7, 2.9, .7)): c = z - 12 * .27 + dz; m.tube('Dark', [(x, y + 11.2, c + .2), (x, y + 13.35, c - .3), (x, y + 13.5, c - .34)], [r, r, r * .7], 6)
    for s in (-1, 1): [m.quad('Black', *[(s * (4.1 * .99 * np.sqrt(1 - (dz / 6.2) ** 2) + .1), y + h, z - h * .27 + dz) for dz, h in ((-1.6, hh), (1.6, hh), (1.6, hh + .3), (-1.6, hh + .3))], (s, 0, 0)) for hh in (1.6, 2.2, 2.8, 3.4)]

def bridge(m):
    y = YT - 5.; half = [(25, 74.6), (25, 79.4), (21, 80.6), (15, 82.8), (8, 84.4), (0, 85)]; F = both(A(half[1:], float)); f = lambda d, h: [(np.clip(x * (1 + .0 * d), -25, 25), y + h, z + d) for x, z in F]; fw = (0, 0, 1); up = (0, 1, 0)
    ribbon(m, [(tint('White', .75), [(x, y, 74.6) for x, z in F]), ('White', f(-1.2, 0)), ('White', f(0, 1.1))], [(0, -1, 0), fw]); W2 = even(A([(x, z) for x, _, z in f(0, 0)]), 2.1); windows(m, W2, [(0, 1)] * len(W2), y + 1.1, y + 2.75, .0, .75, 'Band')
    ribbon(m, [(tint('White', .7), f(.6, 2.75)), ('White', f(1.3, 2.75)), ('White', f(1.3, 3.35)), ('White', f(.8, 3.5)), ('', [(x, y + 3.6, 74.6) for x, z in F])], [(0, -1, 0), fw, up, up])
    for s in (-1, 1): m.quad('White', (s * 24.9, y, 74.6), (s * 24.9, y, 78.2), (s * 24.9, y + 3.5, 80.2), (s * 24.9, y + 3.5, 74.6), (s, 0, 0)); u = band_uv(0); m.quad('Band', (s * 25.0, y + 1.1, 75.4), (s * 25.0, y + 1.1, 78.4), (s * 25.0, y + 2.7, 79), (s * 25.0, y + 2.7, 75.4), (s, 0, 0), [(u[0], .47), (u[1], .47), (u[1], .53), (u[0], .53)]); m.tube('White', [(s * 23.5, y + .2, 77), (s * 19.8, y - 4.6, 77)], [.5, .8], 4)
    m.quad('White', (-25, y, 74.6), (25, y, 74.6), (25, y + 3.55, 74.6), (-25, y + 3.55, 74.6), (0, 0, -1))

def roofdeck(m):
    # teak, with the garden shaft left open
    P = both(even(front(N, 1.5), n=14)); K = both(even(back(N, 1.4), n=7)); xs = lambda z: W if ends(N)[1] < z < ends(N)[0] else float(np.interp(z, *zip(*sorted((q, abs(x)) for x, q in (P if z > 0 else K)[:len(P if z > 0 else K) // 2 + 1]))))
    zs = sorted(set([p[1] for p in K[:8]] + [p[1] for p in P[:15]] + list(CANYON) + [-60., -90., 13.]))
    for a, b in zip(zs[:-1], zs[1:]):
        inn = CANYON[0] - .1 < (a + b) / 2 < CANYON[1]; e = lambda z, s: s * (xs(z) - .02)
        for l, r in (((-1, -7), (7, 1)) if inn else ((-1, 1),)):
            x = lambda q, z: e(z, q) if abs(q) == 1 else q; Q = [(x(l, a), YT + .03, a), (x(r, a), YT + .03, a), (x(r, b), YT + .03, b), (x(l, b), YT + .03, b)]; m.quad('Teak', *Q, (0, 1, 0), [(q[0] / 9, q[2] / 9) for q in Q])
    for Q in (P, K): q = normals(Q); q *= np.sign((q * (Q - (0, 0))).sum(1))[:, None]; ribbon(m, [('White', [(a[0] + n[0] * .1, YT - .6, a[1] + n[1] * .1) for a, n in zip(Q, q)]), ('White', [(a[0] + n[0] * .1, YT + 1.15, a[1] + n[1] * .1) for a, n in zip(Q, q)]), (tint('White', .9), [(a[0] - n[0] * .15, YT + 1.15, a[1] - n[1] * .15) for a, n in zip(Q, q)]), ('', [(a[0] - n[0] * .15, YT, a[1] - n[1] * .15) for a, n in zip(Q, q)])], [[(n[0], 0, n[1]) for n in q[:-1]], (0, 1, 0), [(-n[0], 0, -n[1]) for n in q[:-1]]])
    for s in (-1, 1):                                                                          # wind screens and lamps along both sides
        a, b = ends(N); Z = lin(a, b, 26)
        for z0, z1 in zip(Z[:-1], Z[1:]): u = band_uv(0); m.quad('Band', (s * (W - .1), YT + .15, z0), (s * (W - .1), YT + .15, z1), (s * (W - .1), YT + 1.75, z1), (s * (W - .1), YT + 1.75, z0), (s, 0, 0), [(u[0], .47), (u[1], .47), (u[1], .53), (u[0], .53)]); m.quad(tint('White', .8), (s * (W - .2), YT + .1, z0), (s * (W - .2), YT + .1, z1), (s * (W - .2), YT + 1.9, z1), (s * (W - .2), YT + 1.9, z0), (-s, 0, 0))
        m.bx('White', s * (W - .15), YT + 1.85, (a + b) / 2, .25, .2, a - b); [m.bx('White', s * (W - .1), YT + 2.0, z, .2, 4, .2, 'y+ y-') for z in Z[1::3]]; [octa(m, A((s * (W - .1), YT + 4.1, z)), .38) for z in Z[1::3]]
        m.bx('White', s * 7.1, YT + .55, 13, .25, 1.1, 94, 'y-')                                   # rail of the shaft
        for z in (39, 6): P = plan(s * 14, z, 3.2, 6 if z > 20 else 7, 16, 4); pool(m, P)
        for x in (10, 17.8):
            for z in list(np.arange(18, 32, 2.1)) + list(np.arange(-31, -4, 2.1)): m.quad('Canvas', (s * x - 1, YT + .55, z), (s * x + 1, YT + .55, z), (s * x + 1, YT + .55, z + .85), (s * x - 1, YT + .55, z + .85), (0, 1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    pool(m, plan(0, -100.5, 5, 3.6, 18, 3)); m.quad(tint('Greens', .9), (-6, YT + .06, -36), (6, YT + .06, -36), (6, YT + .06, -36.5), (-6, YT + .06, -36.5), (0, 1, 0))
    # forward: lounge, radar house, mast
    house(m, plan(0, 65, 12.5, 7, 24, 3), YT, 3.5, lit=.45); house(m, plan(0, 65, 8.5, 5, 20, 3), YT + 3.6, 2.9, .8, lit=.3)
    y = YT + 6.6; m.grid('White', [[(x * w + 0, y + h, 65 - h * .16 + z * w * 1.4) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h, w in ((0, 1.9), (6.5, 1.0), (12, .45))][::1], True, flip=True, ang=30); m.box('White', 0, y + 4.4, 65.5, 6.2, .3, 3.6, .1); m.box('White', 0, y + 8.6, 65, 4.6, .3, 2.6, .1); m.box('White', 0, y + 11.2, 63.2, 7.5, .22, .3, .04)
    m.box(tint('White', .95), 0, y + 5.4, 66.6, 5.2, .45, .5, .1); m.box(tint('White', .95), .3, y + 9.5, 66, 3.6, .4, .45, .1); [m.cyl('White', 0, y + h, z, .25, 1, 6) for h, z in ((4.8, 66.6), (9, 66))]; [m.tube('White', [(x, y + 11.2, 63.2), (x, y + h, 63.2)], .07, 3) for x, h in ((-3.4, 13), (3.4, 13), (-1.8, 12.6), (1.8, 12.6))]; m.ball('Alarm', 0, y + 12.4, 63, .5, 8)
    for x, z, r in ((-6, 62.5, 1.7), (6, 62.5, 1.7)): m.cyl('White', x, YT + 4.2, z, .7, 1.4, 8); m.ball('White', x, YT + 5.9, z, r, 10)
    # aft: funnel house
    house(m, plan(0, -66, 15.5, 27, 30, 4), YT, 3.6, lit=.4); house(m, plan(0, -66, 10.5, 21, 26, 4), YT + 3.7, 2.9, .9, lit=.25); [funnel_top(m, z) for z in (-54, -78)]
    m.ball('White', 0, YT + 8.2, -89, 1.6, 10); m.cyl('White', 0, YT + 6.8, -89, .7, 1, 8); [m.bx(tint('White', .85), s * 8, YT + 7.1, z, 2.6, 1, 3.4, 'y-') for s in (-1, 1) for z in (-50, -66, -80)]; [m.bx(tint('White', .8), s * 13, YT + 4.1, z, 2, .9, 4, 'y-') for s in (-1, 1) for z in (-46, -58, -70, -82)]
    # two flumes twisting round each other on each side
    for s in (-1, 1):
        for q, mat in ((0, 'Slide'), (1, 'Yellow')):
            t = lin(0, 1, 22); a = (t * (1.9 - .3 * q) + q * .5) * 2 * pi; r = 1.6 + 3.2 * t ** .6 + q * .3; x = s * 13.4 + s * r * cs(a); z = 52 + r * 1.35 * sn(a); h = YT + 10.9 - 10 * t; m.tube(mat, np.stack([x, h, z], 1), .74, 6)
        c = s * 13.4; m.cyl('White', c, YT + 5.8, 52, .45, 11.6, 8); m.lathe('White', [(0, 11.3), (2.2, 11.3), (2.2, 11.6), (0, 11.6)], 12, c, YT, 52); m.torus('White', c, YT + 12.5, 52, 2.1, .1, 10, 3, 'y'); [m.bx('White', c + 2.1 * cs(a), YT + 12, 52 + 2.1 * sn(a), .14, 1, .14, 'y+ y-') for a in np.arange(6) * pi / 3]; m.lathe('Orange', [(2.6, 14.0), (0, 15.4)], 10, c, YT, 52); m.cyl('White', c, YT + 13, 52, .12, 3, 5); [m.tube('White', [(c, YT + h, 52), (c + 3.4 * cs(a), YT + h - .9, 52 + 3.4 * sn(a))], .13, 3) for h, a in ((9, .5), (7.4, 2.4), (6, 4.4), (4.4, .2), (3.2, 3))]

def pool(m, P):
    c = P[:-1].mean(0); k = lambda f, h: [(c[0] + (p[0] - c[0]) * f, YT + h, c[1] + (p[1] - c[1]) * f) for p in P]; o = [(*(((A(a) + b) / 2 - (c[0], 0, c[1])) * (1, 0, 1)),) for a, b in zip(k(1, 0)[:-1], k(1, 0)[1:])]; o = [tuple(q) for q in o]
    ribbon(m, [('White', k(1.18, 0)), ('White', k(1.16, .5)), ('White', k(1, .55)), ('', k(.99, .3))], [o, (0, 1, 0), [tuple(-A(q)) for q in o]]); L = k(1, .42); m.tris('Pool', [[(c[0], YT + .42, c[1]), L[i], L[i + 1]][::1 if np.cross(A(L[i]) - (c[0], YT + .42, c[1]), A(L[i + 1]) - (c[0], YT + .42, c[1]))[1] > 0 else -1] for i in range(len(L) - 1)], np.zeros((len(L) - 1, 3, 2)))

def rigging(m, top):
    M = (0, YT + 18.4, 63.2); F = (0, YT + 19.4, -58); G = (0, YT + 19.4, -82)
    for a, b, sag, n in (((0, 25, 167.6), M, 5, 21), (M, F, 5, 20), (G, (0, 22, -157), 4, 14)):
        t = lin(0, 1, n * 1 + 1); P = A(a) * (1 - t[:, None]) + A(b) * t[:, None]; P[:, 1] -= sag * 4 * t * (1 - t); m.tube('Black', P[::3] if n % 3 == 0 else np.r_[P[:-1:3], P[-1:]], .07, 3); [octa(m, p - (0, .35, 0), .3) for p in P[1:-1]]
def octa(m, c, r): v = [A(p) * r + c for p in ((1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 0, 1))]; T = [[v[i], v[(i + 1) % 4], c + (0, r, 0)] for i in range(4)] + [[v[(i + 1) % 4], v[i], c - (0, r, 0)] for i in range(4)]; m.tris('Lamp', T, np.zeros((8, 3, 2)))

def build(path=None):
    m = Ship(NAME); top = hull(m); decks(m); bridge(m); roofdeck(m); rigging(m, top); cnt = {}
    for k, L in m.parts['body'].items(): cnt[k] = sum(len(p) for p, _, _ in L)
    print(sorted(cnt.items(), key=lambda x: -x[1])[:14]); tri, size = m.save(path or os.path.join(ROOT, f'vehicles/{NAME}.glb'), '../tex/', floor=False, reach=5., rays=24, strength=.75); print(NAME, tri, size); return tri, size
if __name__ == '__main__':
    tri, size = build(sys.argv[1] if len(sys.argv) > 1 else None)
    if len(sys.argv) < 2: p = os.path.join(ROOT, 'index.json'); I = json.load(open(p, encoding='utf8')); I['categories']['vehicles']['items'][NAME].update(tris=tri, size=size); json.dump(I, open(p, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
