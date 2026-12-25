#!/usr/bin/env python3
"""Snow cabin, tin-roof house and small hut of taiwan/lowpoly.  python3 tools/siege/houses.py [folder]
Low-poly on purpose, form and colour only, no textures. Second round (#334): at most 1.5x the first round (639, 654), the hut at most 400.
Nodes, materials and vertex attributes are taken over from the file that is being replaced; cabin_snowy's light_1 (window glow, light string) is copied untouched because the game drives it."""
import json, os, struct, sys
import numpy as np

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/buildings')
CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

class Part:
    """flat polygons with one colour per corner; `out` is a rough outward direction, so winding can not go wrong"""
    def __init__(self): self.V, self.I, self.at = [], [], {}
    def poly(self, pts, col=(1, 1, 1), out=None, nrm=None):
        P = [np.array(p, float) for p in pts]; C = [col] * len(P) if np.isscalar(col[0]) else list(col); N = list(nrm) if nrm else None
        f = sum((np.cross(P[i] - P[0], P[i + 1] - P[0]) for i in range(1, len(P) - 1)), np.zeros(3))
        if out is not None and f @ np.array(out, float) < 0: P, C, f = P[::-1], C[::-1], -f; N = N[::-1] if N else None
        f = f / np.linalg.norm(f); ix = []
        for i, p in enumerate(P):
            n = np.array(N[i], float) if N else f; n = n / np.linalg.norm(n); k = (*p.round(4), *n.round(3), *np.round(C[i], 3))
            if k not in self.at: self.at[k] = len(self.V); self.V.append((*p, *n, *C[i]))
            ix.append(self.at[k])
        for i in range(1, len(ix) - 1): self.I += [ix[0], ix[i], ix[i + 1]]
    def box(self, a, b, col=(1, 1, 1), faces='xXyYzZ', low=None):
        """axis-aligned box, only the named faces (capital = plus side); low: colour at the bottom edge"""
        (x0, y0, z0), (x1, y1, z1) = a, b; low = low or col; s = [low, low, col, col]
        F = {'x': ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], s, (-1, 0, 0)), 'X': ([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], s, (1, 0, 0)),
             'y': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], low, (0, -1, 0)), 'Y': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], col, (0, 1, 0)),
             'z': ([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], s, (0, 0, -1)), 'Z': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], s, (0, 0, 1))}
        for f in faces: self.poly(*F[f])

def load(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]
def raw(j, B, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; return np.frombuffer(B, CT[a['componentType']], a['count'] * NC[a['type']], v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, NC[a['type']])

def save(src, dst, parts):
    """parts: {node name: Part}; nodes that are not named keep their mesh"""
    j, B = load(src); out, views, acc, tris = b'', [], [], 0; lo, hi = [], []
    def put(A, ct, ty, tgt, **k):
        nonlocal out; d = A.tobytes(); views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d), 'target': tgt}); out += d + b'\0' * (-len(d) % 4)
        acc.append({'type': ty, 'componentType': ct, 'count': len(A), 'bufferView': len(views) - 1, **k}); return len(acc) - 1
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        p = j['meshes'][nd['mesh']]['primitives'][0]; at = p['attributes']; q = parts.get(nd['name'])
        if q:
            V = np.array(q.V, np.float32); P, N, I = V[:, :3], V[:, 3:6], np.array(q.I, np.uint16); C = (np.c_[V[:, 6:], np.ones(len(V))] * 65535).round().astype(np.uint16) if 'COLOR_0' in at else None
        else: P, N, I = raw(j, B, at['POSITION']), raw(j, B, at['NORMAL']), raw(j, B, p['indices']).ravel().astype(np.uint16); C = raw(j, B, at['COLOR_0']) if 'COLOR_0' in at else None
        at['POSITION'] = put(P, 5126, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist()); at['NORMAL'] = put(N, 5126, 'VEC3', 34962)
        if C is not None: at['COLOR_0'] = put(C, 5123, 'VEC4', 34962, normalized=True)
        p['indices'] = put(I, 5123, 'SCALAR', 34963); tris += len(I) // 3; lo.append(P.min(0)); hi.append(P.max(0))
    j['accessors'], j['bufferViews'], j['buffers'] = acc, views, [{'byteLength': len(out)}]; j['asset']['generator'] = 'meshmoor tools/siege/houses.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(out)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(f'{os.path.basename(dst)}: {tris} triangles, {os.path.getsize(dst)} bytes, box {np.min(lo, 0).round(3)} {np.max(hi, 0).round(3)}')

mul = lambda c, k: tuple(min(1, v * k) for v in c)

def snow_roof(m, s, C, SNOW, SHADE):
    """one slope of deep snow: soft humps, rounded at the gables, rolled over the eave, with icicles"""
    xs = [-3.725, -3.4, -2.1, -.75, .7, 2.05, 3.4, 3.725] if s > 0 else [-3.725, -3.4, -1.3, 1.1, 3.4, 3.725]; D = [0, 1.0, 2.1, 2.84, 3.05, 3.06]; n = len(xs)
    def at(i, r):
        x, d = xs[i], D[r]; edge = i in (0, n - 1); y = 5.75 - .536 * min(d, 2.93)
        if 0 < r < 4: y += .075 * np.sin(1.7 * x + 2.3 * d + s) + .03 * (r == 3)
        if r == 0: y += (.0, .03, -.045, .02, -.03, .035, .02, 0)[i % 8] if s > 0 else np.interp(x, [-3.725, -3.4, -2.1, -.75, .7, 2.05, 3.4, 3.725], (.0, .03, -.045, .02, -.03, .035, .02, 0))
        if r == 4: y -= .06 + .03 * np.sin(2.3 * x)
        if r == 5: y = 3.975 + .02 * np.sin(3.1 * x + s)
        return np.array([x, y - .1 * edge * (r < 4), C + s * (d + (.015 * np.sin(2.9 * x) if r > 3 else 0))])
    P = [[at(i, r) for i in range(n)] for r in range(6)]; N = [[np.zeros(3) for _ in xs] for _ in D]
    for r in range(5):
        for i in range(n - 1):
            f = np.cross(P[r + 1][i] - P[r][i], P[r][i + 1] - P[r][i]) * s; f = f if f @ (0, 1, s * .5) > 0 else -f
            for a, b in ((r, i), (r + 1, i), (r + 1, i + 1), (r, i + 1)): N[a][b] = N[a][b] + f / np.linalg.norm(f)
    for i in range(n): N[0][i] = N[0][i] * (1, 1, .35)                                                     # the two slopes meet softly
    for r in range(6): N[r][0], N[r][-1] = N[r][0] + (-1.2, 0, 0), N[r][-1] + (1.2, 0, 0)
    col = lambda r, i: SHADE if r == 5 else tuple(np.array(SNOW) * (1 - k) + np.array(SHADE) * k) if (k := max(0, -.38 * np.sin(1.7 * xs[i] + 2.3 * D[r] + s)) * (0 < r < 4)) else SNOW
    for r in range(5):
        for i in range(n - 1): Q = ((r, i), (r + 1, i), (r + 1, i + 1), (r, i + 1)); m.poly([P[a][b] for a, b in Q], [col(a, b) for a, b in Q], (0, .5, s), [N[a][b] for a, b in Q])
    low = lambda p: (p[0], 5.49 - .5 * abs(p[2] - C), p[2])
    for i, e in ((0, -1), (n - 1, 1)):
        for a, b in ((0, 2), (2, 4)): m.poly([P[a][i], P[b][i], low(P[b][i]), low(P[a][i])], [SNOW, SNOW, SHADE, SHADE], (e, 0, 0))
    ice, tip = (.62, .78, .92), (.9, .97, 1)
    for x, h in ((-3.0, .3), (-1.55, .24), (-.95, .38), (1.6, .34), (3.25, .3)) if s > 0 else ((-3.2, .42), (-2.5, .22), (.5, .3), (1.7, .44)):
        z, q = C + s * 3.03, .05; K = [(x - q, 4.0, z - s * q * .4), (x + q, 4.0, z - s * q * .4), (x, 4.0, z + s * q)]; T = (x, 4.0 - h, z)
        for a, b, o in ((0, 2, (-1, 0, s)), (2, 1, (1, 0, s))): m.poly([K[a], K[b], T], [ice, ice, tip], o)

def cabin():
    m = Part(); STONE, LOG, GAP, END, DOOR, RED, TRIM = (.254, .231, .191), (.37, .165, .056), (.105, .045, .016), (.62, .36, .16), (.17, .028, .013), (.479, .042, .042), (.147, .068, .025); SNOW, SHADE = (.93, .955, .985), (.56, .68, .84)
    # stone foot: blocks of different greys, wider at the ground
    X, x, Z0, z0, Z1, z1 = 3.35, 3.27, -2.838, -2.76, 2.463, 2.39; tone = [1, .72, 1.22, .86, 1.1, .78]
    def foot(a, b, a2, b2, n, out, k):
        a, b, a2, b2 = map(np.array, (a, b, a2, b2)); cut = [0] + [(i + (.12 if i % 2 else -.1)) / n for i in range(1, n)] + [1]
        for i in range(n): c = mul(STONE, tone[(i + k) % 6]); m.poly([a + (b - a) * cut[i], a + (b - a) * cut[i + 1], a2 + (b2 - a2) * cut[i + 1], a2 + (b2 - a2) * cut[i]], [mul(c, .6)] * 2 + [c] * 2, out)
    foot((-X, 0, Z1), (X, 0, Z1), (-x, .9, z1), (x, .9, z1), 5, (0, 0, 1), 0); foot((-X, 0, Z0), (X, 0, Z0), (-x, .9, z0), (x, .9, z0), 2, (0, 0, -1), 1)
    for s in (-1, 1): foot((s * X, 0, Z0), (s * X, 0, Z1), (s * x, .9, z0), (s * x, .9, z1), 3, (s, 0, 0), 2)
    m.poly([(-x, .9, z1), (x, .9, z1), (x, .9, z0), (-x, .9, z0)], SNOW, (0, 1, 0))                      # snow lying on the foot
    # five round logs a side: two facets each, normals bent so they read as round; front and back logs run past the corners
    H, wx, wf, wb, R, E = .58, 3.14, 2.27, -2.645, .085, 3.42
    for i in range(5):
        y0 = .9 + i * H; ym, y1 = y0 + H / 2, y0 + H; c = mul(LOG, (1, .86, 1.1, .92, 1.05)[i])
        for w, s in ((wf, 1), (wb, -1)):
            for ya, yb, na, nb, ca, cb in ((y0, ym, -.95, 0, GAP, c), (ym, y1, 0, .95, c, mul(c, .5))):
                za, zb = (w, w + s * R) if ya == y0 else (w + s * R, w); m.poly([(-E, ya, za), (E, ya, za), (E, yb, zb), (-E, yb, zb)], [ca, ca, cb, cb], (0, 0, s), [(0, na, s)] * 2 + [(0, nb, s)] * 2)
            for e in (-1, 1): m.poly([(e * E, y0, w - s * .14), (e * E, ym, w + s * R), (e * E, y1, w - s * .14)], END, (e, 0, 0))
            for e in (-1, 1): m.poly([(e * E, y0, w - s * .14), (e * E, y1, w - s * .14), (e * wx, y1, w - s * .14), (e * wx, y0, w - s * .14)], [mul(c, .4), c, c, mul(c, .4)], (0, 0, -s))
        for s in (-1, 1):
            for ya, yb, na, nb, ca, cb in ((y0, ym, -.95, 0, GAP, c), (ym, y1, 0, .95, c, mul(c, .5))):
                xa, xb = (wx, wx + R) if ya == y0 else (wx + R, wx); m.poly([(s * xa, ya, wb), (s * xa, ya, wf), (s * xb, yb, wf), (s * xb, yb, wb)], [ca, ca, cb, cb], (s, 0, 0), [(s, na, 0)] * 2 + [(s, nb, 0)] * 2)
    # roof: red boards below, thick snow above that sags over the eaves
    C, L = -.188, 3.65
    for s in (-1, 1):
        zz = lambda d: C + s * d
        m.poly([(-L, 3.78, zz(3)), (L, 3.78, zz(3)), (L, 5.33, C), (-L, 5.33, C)], mul(RED, .45), (0, -1, 0)); m.poly([(-L, 3.78, zz(3)), (L, 3.78, zz(3)), (L, 4.0, zz(3)), (-L, 4.0, zz(3))], RED, (0, 0, s))
        snow_roof(m, s, C, SNOW, SHADE)
        for e in (-1, 1):
            m.poly([(e * L, 3.78, zz(3)), (e * L, 4.0, zz(3)), (e * L, 5.52, C), (e * L, 5.33, C)], RED, (e, 0, 0))
    for e in (-1, 1):                                                                                    # gable boards and a small loft window
        m.poly([(e * 3.2, 5.36, C), (e * 3.2, 4.02, C - 2.6), (e * 3.2, 3.78, C - 2.6), (e * 3.2, 3.78, C + 2.6), (e * 3.2, 4.02, C + 2.6)], [mul(LOG, .9)] + [mul(LOG, .55)] * 4, (e, 0, 0)); m.poly([(e * 3.22, 4.08, C - .36), (e * 3.22, 4.08, C + .36), (e * 3.22, 4.78, C + .36), (e * 3.22, 4.78, C - .36)], TRIM, (e, 0, 0)); m.poly([(e * 3.235, 4.16, C - .27), (e * 3.235, 4.16, C + .27), (e * 3.235, 4.7, C + .27), (e * 3.235, 4.7, C - .27)], (.75, .46, .16), (e, 0, 0))
    for i, (y0, y1) in enumerate(((4.4, 5.2), (5.2, 5.62))):                               # chimney in courses of rough stone, a collar, snow on top
        for f, k in zip('xXzZ', (1, .8, 1.25, .95)): g = .02 * (i % 2); m.box((1.783 + g, y0, -1.787 + g), (2.483 - g, y1, -1.088 - g), mul(STONE, k * (1.1, .85)[i]), f, mul(STONE, .6 * k))
    m.box((1.73, 5.62, -1.84), (2.536, 5.8, -1.035), mul(STONE, 1.2), 'xXyzZ', mul(STONE, .8)); a = [(1.72, -1.85), (2.546, -1.85), (2.546, -1.025), (1.72, -1.025)]; b = [(1.86, -1.7), (2.42, -1.7), (2.42, -1.16), (1.86, -1.16)]
    for (p, q), (u, v) in zip(zip(a, a[1:] + a[:1]), zip(b, b[1:] + b[:1])): o = np.array([p[0] + q[0] - 4.266, 0, p[1] + q[1] + 2.875]); m.poly([(p[0], 5.8, p[1]), (q[0], 5.8, q[1]), (v[0], 5.99, v[1]), (u[0], 5.99, u[1])], [SHADE, SHADE, SNOW, SNOW], o + (0, .5, 0))
    m.poly([(x, 5.99, z) for x, z in b], SNOW, (0, 1, 0))
    # back window, firewood stacked under the east eave, snow blown up against the foot
    zb = -2.73; m.box((-1.9, 2.02, zb - .06), (-.7, 3.1, zb), TRIM, 'xXYz'); m.box((-1.96, 1.96, zb - .2), (-.64, 2.1, zb), SNOW, 'Yz', SHADE)
    for a in (-1.8, -1.27): m.poly([(a, 2.1, zb - .07), (a + .47, 2.1, zb - .07), (a + .47, 3.0, zb - .07), (a, 3.0, zb - .07)], [(.5, .27, .08)] * 2 + [(.78, .5, .2)] * 2, (0, 0, -1))
    X1 = 3.68; m.poly([(X1 - .04, .02, -1.95), (X1 - .04, .02, .55), (X1 - .04, .8, .55), (X1 - .04, .8, -1.95)], GAP, (1, 0, 0))
    for r, (y, zs) in enumerate(((.2, (-1.74, -1.36, -.95, -.55, -.16, .27)), (.54, (-1.6, -1.18, -.77, -.36, .08)))):
        for i, z in enumerate(zs): R1 = (.185, .165, .195)[(i + r) % 3]; k = (1, .72, 1.2, .86)[(i * 3 + r) % 4]; m.poly([(X1 + .012 * ((i + r) % 3), y + R1 * np.sin(q), z + 1.05 * R1 * np.cos(q)) for q in np.arange(5) * 2 * np.pi / 5 + i], [mul(END, k)] * 3 + [mul(END, k * .6)] * 2, (1, 0, 0))
    for z, o in ((-1.95, -1), (.55, 1)): m.poly([(3.3, .02, z), (X1, .02, z), (X1, .85, z), (3.27, .85, z)], [mul(LOG, .4)] * 2 + [LOG] * 2, (0, 0, o))
    m.poly([(3.2, 1.1, -1.9), (3.2, 1.12, .5), (3.725, .84, .62), (3.725, .86, -2.02)], SNOW, (0, 1, 0)); m.poly([(3.725, .84, .62), (3.725, .86, -2.02), (3.68, .74, -1.98), (3.68, .72, .58)], SHADE, (1, 0, 0))
    def bank(P, Q, o):
        for (p, q), (u, v) in zip(zip(P, P[1:]), zip(Q, Q[1:])): m.poly([p, q, v, u], [mul(SHADE, 1.1)] * 2 + [SNOW] * 2, o, [np.array(o) + (0, .9, 0)] * 4)
    def drift(*K):
        for (o, i), (p, j) in zip(K, K[1:]): bank([(o[0], 0, o[1]), (p[0], 0, p[1])], [(i[0], i[1], i[2]), (j[0], j[1], j[2])], (o[0] + p[0], 0, 1.3 * (o[1] + p[1])))
    drift(((.8, 2.62), (.8, .1, 2.45)), ((2.2, 2.95), (2.1, .3, 2.42)), ((3.5, 2.7), (3.32, .42, 2.43)), ((3.45, 1.1), (3.33, .05, 1.1)))
    drift(((-.8, 2.7), (-.8, .16, 2.44)), ((-2.3, 2.92), (-2.2, .4, 2.42)), ((-3.55, 2.72), (-3.32, .24, 2.43)), ((-3.7, .2), (-3.27, .55, 0)), ((-3.58, -3.0), (-3.31, .35, -2.8)), ((-1.5, -3.2), (-1.5, .55, -2.79)), ((1, -3.02), (1, .22, -2.82)), ((3.5, -3.08), (3.3, .45, -2.79)), ((3.45, -2.1), (3.33, .1, -2.1)))
    # door with frame, planks and wreath; step with snow
    m.box((-.68, .9, 2.3), (.68, 3.06, 2.4), TRIM, 'xXYZ'); m.poly([(-.53, .95, 2.41), (.53, .95, 2.41), (.53, 2.92, 2.41), (-.53, 2.92, 2.41)], [mul(DOOR, .8)] * 2 + [mul(DOOR, 1.7)] * 2, (0, 0, 1))
    r = lambda a, k: (k * np.cos(a), 2.25 + k * np.sin(a), 2.44); A = np.arange(6) * np.pi / 3
    m.poly([r(a, .27) for a in A], (.03, .15, .05), (0, 0, 1)); m.poly([(0, 1.93, 2.46), (.13, 2.06, 2.46), (0, 2.13, 2.46), (-.13, 2.06, 2.46)], (.6, .03, .03), (0, 0, 1))
    m.box((-.8, .55, 2.36), (.8, .949, 3.25), STONE, 'xXZ', mul(STONE, .6)); m.box((-.8, .87, 2.36), (.8, .95, 3.262), SNOW, 'YZ', SHADE)
    for c in (-2, 2):
        m.box((c - .625, 2.075, 2.3), (c + .625, 3.125, 2.385), TRIM, 'xXZ'); m.box((c - .68, 2.02, 2.3), (c + .68, 2.16, 2.52), SNOW, 'YZ', SHADE)
        m.box((c - .03, 2.19, 2.4), (c + .03, 3.01, 2.435), TRIM, 'Z'); m.box((c - .5, 2.57, 2.4), (c + .5, 2.63, 2.435), TRIM, 'Z')
    return {'body_1': m}

def tin():
    wall, roof, dark, white, ac, steel, grey = (Part() for _ in range(7))
    under = lambda z: 3.084 + .094 * (2.284 - z); x, z0, z1 = 2.5, -2.112, 1.888
    for z, s in ((z0, -1), (z1, 1)): wall.poly([(-x, .4, z), (x, .4, z), (x, under(z) + .03, z), (-x, under(z) + .03, z)], out=(0, 0, s))
    for s in (-1, 1): wall.poly([(s * x, .4, z0), (s * x, .4, z1), (s * x, under(z1) + .03, z1), (s * x, under(z0) + .03, z0)], out=(s, 0, 0))
    grey.box((-2.54, 0, -2.152), (2.54, .42, 1.928), faces='xXYzZ')                                     # cement foot
    # corrugated sheet: eleven ribs, open wave at both eaves
    n, W, zb, zf = 11, 5.5, -2.308, 2.284; w = W / n; crest, vale = .1, .03
    for i in range(n):
        a = -W / 2 + i * w; P = [(a, vale), (a + w * .3, vale), (a + w * .42, crest), (a + w * .88, crest), (a + w, vale)]
        for (u, h), (v, k) in zip(P, P[1:]): roof.poly([(u, under(zb) + h, zb), (v, under(zb) + k, zb), (v, under(zf) + k, zf), (u, under(zf) + h, zf)], out=(0, 1, 0))
        for z, s in ((zb, -1), (zf, 1)): roof.poly([(u, under(z) + h, z) for u, h in P[1:]], out=(0, 0, s))
    roof.poly([(-W / 2, under(zb), zb), (W / 2, under(zb), zb), (W / 2, under(zf), zf), (-W / 2, under(zf), zf)], out=(0, -1, 0))
    for z, s in ((zb, -1), (zf, 1)): roof.poly([(-W / 2, under(z), z), (W / 2, under(z), z), (W / 2, under(z) + vale, z), (-W / 2, under(z) + vale, z)], out=(0, 0, s))
    for s in (-1, 1): roof.poly([(s * W / 2, under(zb), zb), (s * W / 2, under(zf), zf), (s * W / 2, under(zf) + vale, zf), (s * W / 2, under(zb) + vale, zb)], out=(s, 0, 0))
    # one awning over door and windows
    A, B = (2.72, 1.888), (2.5, 2.27)
    roof.poly([(-2.2, A[0], A[1]), (2.2, A[0], A[1]), (2.2, B[0], B[1]), (-2.2, B[0], B[1])], out=(0, 1, 1)); roof.poly([(-2.2, A[0] - .04, A[1]), (2.2, A[0] - .04, A[1]), (2.2, B[0] - .04, B[1]), (-2.2, B[0] - .04, B[1])], out=(0, -1, -1)); roof.poly([(-2.2, B[0] - .04, B[1]), (2.2, B[0] - .04, B[1]), (2.2, B[0], B[1]), (-2.2, B[0], B[1])], out=(0, 0, 1))
    for s in (-1, 1): roof.poly([(s * 2.2, A[0], A[1]), (s * 2.2, B[0], B[1]), (s * 2.2, B[0] - .04, B[1]), (s * 2.2, A[0] - .04, A[1])], out=(s, 0, 0))
    def win(cx, y0, y1, hw, bars):
        white.box((cx - hw - .07, y0 - .07, z1), (cx + hw + .07, y1 + .07, z1 + .05), faces='xXyYZ'); dark.box((cx - hw, y0, z1), (cx + hw, y1, z1 + .055), faces='Z')
        for b in bars: white.box((cx + b - .02, y0, z1), (cx + b + .02, y1, z1 + .1), faces='xXZ')
        white.box((cx - hw, (y0 + y1) / 2 - .02, z1), (cx + hw, (y0 + y1) / 2 + .02, z1 + .08), faces='YZ')
    for c in (-1.6, 1.6): win(c, 1.484, 2.42, .45, (-.27, 0, .27))
    def hood(q, o):
        """bent sheet: q = two points on the wall, two at the lip"""
        q = [np.array(p) for p in q]; up = np.array((0, 1, 0)); d = np.array((0, .05, 0)); roof.poly(q, out=up); roof.poly([p - d for p in q], out=-up); roof.poly([q[2], q[3], q[3] - d, q[2] - d], out=o)
        for a, b, e in ((q[0], q[3], q[0] - q[1]), (q[1], q[2], q[1] - q[0])): roof.poly([a, b, b - d, a - d * 3], out=e)
    # screen door: aluminium frame, dark mesh above, kick plate below
    steel.box((-.52, .42, z1), (.52, 2.5, z1 + .06), faces='xXZ'); dark.box((-.42, 1.15, z1), (.42, 2.4, z1 + .066), faces='Z'); white.box((-.42, .5, z1), (.42, 1.05, z1 + .066), faces='Z'); grey.box((-.7, 0, 1.9), (.7, .3, 2.3), faces='xXYZ')
    white.box((-.42, 1.72, z1), (.42, 1.78, z1 + .072), faces='Z'); grey.box((.3, 1.3, z1), (.37, 1.5, z1 + .1), faces='xYZ')
    # side windows and back door-less wall: louvres
    for s in (-1, 1):
        f = 'X' if s > 0 else 'x'; e = lambda d: sorted((s * 2.5, s * (2.5 + d)))
        a, b = e(.04); white.box((a, 1.55, -.75), (b, 2.45, .55), faces=f + 'yYzZ'); a, b = e(.045); dark.box((a, 1.62, -.68), (b, 2.38, -.13), faces=f); dark.box((a, 1.62, -.07), (b, 2.38, .48), faces=f)
    white.box((-.6, 1.75, z0 - .04), (.6, 2.45, z0), faces='xXyYz'); dark.box((-.53, 1.82, z0 - .045), (.53, 2.38, z0), faces='z')
    # burglar cages and sheet hoods on the side windows
    for s in (-1, 1):
        f = 'X' if s > 0 else 'x'; X = lambda a, b: sorted((s * a, s * b)); z2, z3 = -.8, .6
        for y in (1.52, 2.0, 2.44): a, b = X(2.5, 2.68); white.box((a, y, z2), (b, y + .035, z3), faces=f + 'Y' * (y != 2.0))
        for z in np.linspace(z2, z3 - .035, 6): a, b = X(2.64, 2.69); white.box((a, 1.52, z), (b, 2.475, z + .035), faces=f + 'Z')
        hood([(s * 2.5, 2.74, z2 - .12), (s * 2.5, 2.74, z3 + .12), (s * 2.75, 2.56, z3 + .12), (s * 2.75, 2.56, z2 - .12)], (s, 0, 0))
    # the back: kitchen door under its own hood, two gas bottles with a pipe to the wall, meter, water pipe down from the tank
    w = z0; steel.box((.98, .42, w - .05), (1.86, 2.4, w), faces='xXYz'); dark.box((1.07, 1.35, w - .056), (1.77, 2.3, w), faces='z'); white.box((1.07, .5, w - .056), (1.77, 1.25, w), faces='z'); grey.box((1.12, 1.24, w - .1), (1.19, 1.44, w), faces='xYz'); grey.box((.85, 0, w - .36), (1.99, .24, w - .04), faces='xXYz')
    hood([(-.8, 2.7, w), (2.04, 2.7, w), (2.04, 2.53, w - .32), (-.8, 2.53, w - .32)], (0, 0, -1))
    for gx, g in ((-1.5, steel), (-1.14, steel)):
        c = np.array([gx, 0, w - .2]); k = 6; T = [np.array([np.sin(a), 0, np.cos(a)]) for a in np.arange(k) * 2 * np.pi / k]; q = lambda t, r, y: c + t * r + (0, y, 0); up = np.array([0, .8, 0])
        for i in range(k): a, b = T[i], T[(i + 1) % k]; g.poly([q(a, .155, .02), q(b, .155, .02), q(b, .155, .82), q(a, .155, .82)], out=a + b, nrm=[a, b, b, a]); g.poly([q(a, .155, .82), q(b, .155, .82), q(b, .05, .95), q(a, .05, .95)], out=(0, 1, 0), nrm=[a + up, b + up, up, up])
        dark.box((gx - .07, .93, w - .25), (gx + .07, 1.04, w - .15), faces='xYz')
    grey.box((-1.5, 1.1, w - .1), (-1.14, 1.13, w - .06), faces='z'); grey.box((-1.34, 1.1, w - .08), (-1.3, 1.9, w), faces='xz')
    steel.box((-.09, 2.8, w - .06), (-.03, under(w) - .02, w), faces='xXz'); steel.box((-2.1, 2.8, w - .06), (-.03, 2.86, w), faces='Yz'); steel.box((-2.1, .42, w - .06), (-2.04, 2.86, w), faces='xXz')
    ac.box((-2.0, 1.45, w - .13), (-1.68, 1.88, w), faces='xXYz'); dark.box((-1.94, 1.64, w - .135), (-1.74, 1.8, w), faces='z')
    # air conditioner: grille disc, wall brackets
    ac.box((1.25, 1.0, 1.9), (2.05, 1.38, 2.308), faces='xXyYZ'); R = np.arange(8) * np.pi / 4 + np.pi / 8; dark.poly([(1.5 + .155 * np.cos(t), 1.19 + .155 * np.sin(t), 2.315) for t in R], out=(0, 0, 1)); grey.box((1.75, 1.08, 2.0), (1.98, 1.3, 2.313), faces='Z')
    # downpipe on the front corner, gutter side
    white.box((2.36, .1, z1), (2.44, 3.1, z1 + .08), faces='xXZ')
    # steel water tank: rounded shoulders, on an angle-iron stand
    cx, cz, r, k = -.068, -1.309, .45, 12; T = [np.array([np.sin(a), 0, np.cos(a)]) for a in np.arange(k) * 2 * np.pi / k]; O = np.array([cx, 0, cz]); Q = lambda t, q, y: O + t * q + np.array([0, y, 0])
    for i in range(k):
        a, b = T[i], T[(i + 1) % k]; steel.poly([Q(a, r, 3.75), Q(b, r, 3.75), Q(b, r, 4.36), Q(a, r, 4.36)], out=a + b, nrm=[a, b, b, a])
        up = np.array([0, .9, 0]); steel.poly([Q(a, r, 4.36), Q(b, r, 4.36), Q(b, .16, 4.5), Q(a, .16, 4.5)], out=(0, 1, 0), nrm=[a * .5 + up, b * .5 + up, b * .15 + up, a * .15 + up])
    steel.poly([Q(T[i], .16, 4.55) for i in range(0, k, 2)], out=(0, 1, 0))
    for i in range(0, k, 2): steel.poly([Q(T[i], .16, 4.49), Q(T[(i + 2) % k], .16, 4.49), Q(T[(i + 2) % k], .16, 4.55), Q(T[i], .16, 4.55)], out=T[(i + 1) % k])
    grey.box((cx - .42, 3.7, cz - .42), (cx + .42, 3.76, cz + .42), faces='xXyYzZ')
    for sx in (-1, 1):
        for sz in (-1, 1): X, Z = cx + sx * .38, cz + sz * .38; grey.box((X - .035, 3.3, Z - .035), (X + .035, 3.7, Z + .035), faces='xXzZ')
    return dict(zip(('m0_c_d0b8a0', 'm1_c_4a7aa8', 'm2_c_2a3238', 'm3_c_e8e8e0', 'm4_c_e8e8e4', 'm5_c_c8ccd0', 'm6_c_6a6a6a'), (wall, roof, dark, white, ac, steel, grey)))

def hut():
    m = Part(); STONE, WALL, LOW, TILE, WOOD, DOOR, GLASS, MOSS = (.275, .246, .202), (1, 1, 1), (.6, .58, .52), (.36, .085, .042), (.16, .078, .036), (.075, .036, .016), (.045, .068, .084), (.13, .16, .07)
    X, Z, x, z = 1.88, 1.68, 1.84, 1.64
    def foot(a, b, a2, b2, o, rows, k):
        """rubble wall: courses of stones of uneven length, damp and green at the ground"""
        a, b, a2, b2 = map(np.array, (a, b, a2, b2)); h = (0, .62, 1.14, 1.6)
        for r, cut in enumerate(rows):
            p = lambda t, y: (a + (b - a) * t) * (1 - y / 1.6) + (a2 + (b2 - a2) * t) * (y / 1.6)
            for i, (t, u) in enumerate(zip(cut, cut[1:])): c = mul(STONE, (1, .7, 1.22, .84, 1.08)[(i * 2 + r + k) % 5]); m.poly([p(t, h[r]), p(u, h[r]), p(u, h[r + 1]), p(t, h[r + 1])], [mul(MOSS if r == 0 else c, .7)] * 2 + [c] * 2, o)
    foot((-X, 0, Z), (X, 0, Z), (-x, 1.6, z), (x, 1.6, z), (0, 0, 1), ((0, .52, .8, 1), (0, .6, .78, 1), (0, .68, 1)), 0)
    foot((-X, 0, -Z), (X, 0, -Z), (-x, 1.6, -z), (x, 1.6, -z), (0, 0, -1), ((0, .5, .78, 1), (0, .24, .6, 1), (0, .4, .74, 1)), 1)
    for s in (-1, 1): foot((s * X, 0, -Z), (s * X, 0, Z), (s * x, 1.6, -z), (s * x, 1.6, z), (s, 0, 0), ((0, .3, .68, 1), (0, .46, .8, 1), (0, .26, .62, 1)), 2)
    m.poly([(-x, 1.6, z), (x, 1.6, z), (x, 1.6, -z), (-x, 1.6, -z)], mul(STONE, 1.25), (0, 1, 0))
    for s in (-1, 1):
        m.poly([(-1.8, 1.6, s * 1.6), (1.8, 1.6, s * 1.6), (1.8, 4.16, s * 1.6), (-1.8, 4.16, s * 1.6)], [LOW, LOW, WALL, WALL], (0, 0, s)); m.poly([(s * 1.8, 1.6, 1.6), (s * 1.8, 1.6, -1.6), (s * 1.8, 4.16, -1.6), (s * 1.8, 5.2, 0), (s * 1.8, 4.16, 1.6)], [LOW, LOW, WALL, WALL, WALL], (s, 0, 0))
    # stone stair along the front up to the door, inside the outline of the eaves
    n, zf, h = 6, 2.07, 1.6; xs = np.linspace(-1.86, -.62, n)
    for i in range(n):
        a, b, y, y0 = xs[i], xs[i + 1] if i < n - 1 else .62, h * (i + 1) / n - .01 * (i == n - 1), h * i / n; c = mul(STONE, (1.15, .9, 1.05)[i % 3])
        m.poly([(a, y, zf), (b, y, zf), (b, y, z), (a, y, z)], mul(c, 1.5), (0, 1, 0)); m.poly([(a, y0, zf), (a, y, zf), (a, y, z), (a, y0, z)], [mul(c, .6), c, c, mul(c, .6)], (-1, 0, 0)); m.poly([(a, 0, zf), (b, 0, zf), (b, y, zf), (a, y, zf)], [mul(MOSS, .8)] * 2 + [c] * 2, (0, 0, 1))
    m.poly([(.62, 0, zf), (.62, 0, z), (.62, 1.59, z), (.62, 1.59, zf)], [mul(MOSS, .8)] * 2 + [STONE] * 2, (1, 0, 0))
    # roof: rows of round tiles over a dark bed, two courses, mortared ridge
    top = lambda d: 5.25 - (5.25 - 4.0) * d / 1.927
    for s in (-1, 1):
        k = 8; W = 4.2 / k
        for a, b, g in ((1.927, .98, 1), (.98, 0, .92)):
            y = lambda d: top(d) + (.03 if a > 1 else .06)
            m.poly([(-2.1, y(a), s * a), (2.1, y(a), s * a), (2.1, y(b), s * b), (-2.1, y(b), s * b)], [mul(TILE, .5 * g)] * 2 + [mul(TILE, .3)] * 2, (0, 1, 0))
            if a < 1: m.poly([(-2.1, y(a), s * a), (2.1, y(a), s * a), (2.1, y(a) - .05, s * a), (-2.1, y(a) - .05, s * a)], mul(TILE, .3), (0, 0, s))
            for i in range(k):
                c = -2.1 + W * (i + .5); t = mul(TILE, g * (1.05, .86, 1.2, .95, 1.1)[(i * 2 + (a > 1) + (s > 0)) % 5]); r = W * .4; up = lambda d, e: (c + e * r, y(d) + (.1 if e == 0 else 0), s * d); N = {e: (e * .9, 1, s * .6) for e in (-1, 0, 1)}
                for e in (-1, 1): m.poly([up(a, 0), up(a, e), up(b, e), up(b, 0)], [t, mul(t, .7), mul(t, .45), mul(t, .6)], (0, 1, 0), [N[0], N[e], N[e], N[0]])
                m.poly([up(a, -1), up(a, 0), up(a, 1)], mul(t, .45), (0, 0, s))
        m.poly([(-2.1, 3.958, s * 1.927), (2.1, 3.958, s * 1.927), (2.1, 4.03, s * 1.927), (-2.1, 4.03, s * 1.927)], mul(WOOD, .8), (0, 0, s)); m.poly([(-2.1, 3.958, s * 1.927), (2.1, 3.958, s * 1.927), (2.1, 5.15, 0), (-2.1, 5.15, 0)], mul(WOOD, .6), (0, -1, 0))
        for e in (-1, 1): m.poly([(e * 2.1, 3.958, s * 1.927), (e * 2.1, 4.07, s * 1.927), (e * 2.1, 5.31, 0), (e * 2.1, 5.13, 0)], WOOD, (e, 0, 0))
        m.poly([(-2.1, 5.2, s * .17), (2.1, 5.2, s * .17), (2.1, 5.42, s * .06), (-2.1, 5.42, s * .06)], [mul(WALL, .5)] * 2 + [mul(WALL, .8)] * 2, (0, 0, s))
    m.poly([(-2.1, 5.42, -.06), (2.1, 5.42, -.06), (2.1, 5.42, .06), (-2.1, 5.42, .06)], mul(TILE, 1.2), (0, 1, 0))
    for e in (-1, 1): m.poly([(e * 2.1, 5.2, -.17), (e * 2.1, 5.2, .17), (e * 2.1, 5.42, .06), (e * 2.1, 5.42, -.06)], mul(WALL, .6), (e, 0, 0))
    # door of three planks, windows with frames
    m.box((-.55, 1.6, 1.6), (.55, 3.6, 1.66), WOOD, 'xXYZ')
    for a, k in ((-.43, 1), (-.14, 1.35), (.15, .85)): m.poly([(a, 1.62, 1.67), (a + .27, 1.62, 1.67), (a + .27, 3.48, 1.67), (a, 3.48, 1.67)], [mul(DOOR, k)] * 2 + [mul(DOOR, 2.3 * k)] * 2, (0, 0, 1))
    m.poly([(.28, 2.45, 1.685), (.36, 2.45, 1.685), (.36, 2.65, 1.685), (.28, 2.65, 1.685)], (.5, .36, .14), (0, 0, 1))
    m.box((.68, 2.68, 1.6), (1.48, 3.44, 1.65), WOOD, 'xXYZ')
    for a in (.76, 1.11): m.poly([(a, 2.76, 1.66), (a + .29, 2.76, 1.66), (a + .29, 3.36, 1.66), (a, 3.36, 1.66)], [mul(GLASS, .8)] * 2 + [mul(GLASS, 2.6)] * 2, (0, 0, 1))
    for s in (-1, 1):
        for k, c, o in ((.36, WOOD, 1.812), (.28, mul(GLASS, 1.6), 1.822)): m.poly([(s * o, 3.05 - k, -k), (s * o, 3.05 - k, k), (s * o, 3.05 + k, k), (s * o, 3.05 + k, -k)], c, (s, 0, 0))
    # back: window with open shutters, firewood under the eave
    q = lambda a, b, c, d, w, col: m.poly([(a, c, w), (b, c, w), (b, d, w), (a, d, w)], col, (0, 0, -1))
    q(-.5, .5, 2.6, 3.5, -1.612, WOOD); q(-.42, .42, 2.68, 3.42, -1.622, [mul(GLASS, .8)] * 2 + [mul(GLASS, 2.6)] * 2)
    for s in (-1, 1): q(s * .5, s * .94, 2.58, 3.52, -1.63, [mul((.05, .13, .12), 1)] * 2 + [mul((.05, .13, .12), 1.9)] * 2)
    zb = -1.97; q(-1.7, .1, 0, .66, zb + .02, (.05, .025, .012)); m.poly([(-1.7, .66, zb), (.1, .66, zb), (.1, .74, -1.6), (-1.7, .74, -1.6)], mul(WOOD, 1.3), (0, 1, 0))
    for s, c in ((-1, -1.7), (1, .1)): m.poly([(c, 0, zb), (c, 0, -1.6), (c, .74, -1.6), (c, .66, zb)], WOOD, (s, 0, 0))
    for r, (y, L) in enumerate(((.2, (-1.5, -1.14, -.79, -.42, -.08)), (.5, (-1.34, -.97, -.6, -.25)))):
        for i, c in enumerate(L): R = .17 + .015 * (i % 2); m.poly([(c + R * np.cos(a), y + R * np.sin(a), zb) for a in np.arange(5) * 2 * np.pi / 5 + i], mul((.5, .3, .14), (1, .7, 1.2)[(i + r) % 3]), (0, 0, -1))
    return {'body_1': m}

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else DIR
    for name, f in (('cabin_snowy', cabin), ('house_tin', tin), ('hut', hut)): save(os.path.join(DIR, name + '.glb'), os.path.join(d, name + '.glb'), f())
