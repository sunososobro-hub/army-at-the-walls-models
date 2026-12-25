#!/usr/bin/env python3
"""Snow cabin, tin-roof house and small hut of taiwan/lowpoly.  python3 tools/siege/houses.py [folder]
Low-poly on purpose: at most 1.5x the triangles of the first versions, form and colour only, no textures.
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
        n = 6 if s > 0 else 3; xs = np.linspace(-3.725, 3.725, n + 1); xs[1:-1] += [.18 * (-1) ** i for i in range(n - 1)]
        lip = [(3.99, 4.18), (3.94, 4.22), (4.02, 4.17), (3.95, 4.24), (4.03, 4.18), (3.94, 4.22), (3.99, 4.18)]
        for i in range(n):
            (a, a2), (b, b2) = lip[i], lip[i + 1]; u, v = xs[i], xs[i + 1]; d = lambda k: 3.075 if k % 2 == 0 else 3.02
            m.poly([(u, a, zz(d(i))), (v, b, zz(d(i + 1))), (v, b2, zz(2.93)), (u, a2, zz(2.93))], [SHADE] * 2 + [SNOW] * 2, (0, 0, s), [(0, .1, s)] * 2 + [(0, .75, s * .6)] * 2)
            m.poly([(u, a2, zz(2.93)), (v, b2, zz(2.93)), (v, 5.75, C), (u, 5.75, C)], SNOW, (0, 1, 0), [(0, .75, s * .6)] * 2 + [(0, 1, s * .4)] * 2)
        for e in (-1, 1):
            m.poly([(e * 3.725, 3.99, zz(3.075)), (e * 3.725, 4.18, zz(2.93)), (e * 3.725, 5.75, C), (e * 3.725, 5.49, C)], [SHADE, SNOW, SNOW, SHADE], (e, 0, 0)); m.poly([(e * L, 3.78, zz(3)), (e * L, 4.0, zz(3)), (e * L, 5.52, C), (e * L, 5.33, C)], RED, (e, 0, 0))
    for e in (-1, 1):                                                                                    # gable boards and a small loft window
        m.poly([(e * 3.2, 5.36, C), (e * 3.2, 4.02, C - 2.6), (e * 3.2, 3.78, C - 2.6), (e * 3.2, 3.78, C + 2.6), (e * 3.2, 4.02, C + 2.6)], [mul(LOG, .9)] + [mul(LOG, .55)] * 4, (e, 0, 0)); m.poly([(e * 3.22, 4.08, C - .36), (e * 3.22, 4.08, C + .36), (e * 3.22, 4.78, C + .36), (e * 3.22, 4.78, C - .36)], TRIM, (e, 0, 0)); m.poly([(e * 3.235, 4.16, C - .27), (e * 3.235, 4.16, C + .27), (e * 3.235, 4.7, C + .27), (e * 3.235, 4.7, C - .27)], (.75, .46, .16), (e, 0, 0))
    m.box((1.783, 4.15, -1.787), (2.483, 5.85, -1.088), STONE, 'xXzZ', mul(STONE, .7)); m.box((1.708, 5.8, -1.863), (2.558, 5.99, -1.012), SNOW, 'xXYzZ', SHADE)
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
    # screen door: aluminium frame, dark mesh above, kick plate below
    steel.box((-.52, .42, z1), (.52, 2.5, z1 + .06), faces='xXZ'); dark.box((-.42, 1.15, z1), (.42, 2.4, z1 + .066), faces='Z'); white.box((-.42, .5, z1), (.42, 1.05, z1 + .066), faces='Z'); grey.box((-.7, 0, 1.9), (.7, .3, 2.3), faces='xXYZ')
    white.box((-.42, 1.72, z1), (.42, 1.78, z1 + .072), faces='Z'); grey.box((.3, 1.3, z1), (.37, 1.5, z1 + .1), faces='xYZ')
    # side windows and back door-less wall: louvres
    for s in (-1, 1):
        f = 'X' if s > 0 else 'x'; e = lambda d: sorted((s * 2.5, s * (2.5 + d)))
        a, b = e(.04); white.box((a, 1.55, -.75), (b, 2.45, .55), faces=f + 'yYzZ'); a, b = e(.045); dark.box((a, 1.62, -.68), (b, 2.38, -.13), faces=f); dark.box((a, 1.62, -.07), (b, 2.38, .48), faces=f)
    white.box((-.6, 1.75, z0 - .04), (.6, 2.45, z0), faces='xXyYz'); dark.box((-.53, 1.82, z0 - .045), (.53, 2.38, z0), faces='z')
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
    m = Part(); STONE, WALL, LOW, TILE, WOOD, DOOR, GLASS = (.275, .246, .202), (1, 1, 1), (.62, .62, .62), (.33, .085, .045), (.16, .078, .036), (.075, .036, .016), (.045, .068, .084)
    dk = mul(STONE, .55); X, Z, x, z = 1.88, 1.68, 1.84, 1.64
    for a, b, a2, b2, o, cut in (((-X, 0, Z), (X, 0, Z), (-x, 1.6, z), (x, 1.6, z), (0, 0, 1), (0, .3, .62, 1)), ((-X, 0, -Z), (X, 0, -Z), (-x, 1.6, -z), (x, 1.6, -z), (0, 0, -1), (0, 1)), ((X, 0, -Z), (X, 0, Z), (x, 1.6, -z), (x, 1.6, z), (1, 0, 0), (0, .38, .72, 1)), ((-X, 0, -Z), (-X, 0, Z), (-x, 1.6, -z), (-x, 1.6, z), (-1, 0, 0), (0, .28, .62, 1))):
        a, b, a2, b2 = map(np.array, (a, b, a2, b2))                                                      # big foot stones of three greys
        for i, (t, u) in enumerate(zip(cut, cut[1:])): k = (1, .8, 1.14)[i]; m.poly([a + (b - a) * t, a + (b - a) * u, a2 + (b2 - a2) * u, a2 + (b2 - a2) * t], [mul(dk, k)] * 2 + [mul(STONE, k)] * 2, o)
    m.poly([(-x, 1.6, z), (x, 1.6, z), (x, 1.6, -z), (-x, 1.6, -z)], mul(STONE, 1.25), (0, 1, 0))
    for s in (-1, 1):
        m.poly([(-1.8, 1.6, s * 1.6), (1.8, 1.6, s * 1.6), (1.8, 4.16, s * 1.6), (-1.8, 4.16, s * 1.6)], [LOW, LOW, WALL, WALL], (0, 0, s)); m.poly([(s * 1.8, 1.6, 1.6), (s * 1.8, 1.6, -1.6), (s * 1.8, 4.16, -1.6), (s * 1.8, 4.16, 1.6)], [LOW, LOW, WALL, WALL], (s, 0, 0)); m.poly([(s * 1.8, 4.16, -1.6), (s * 1.8, 5.2, 0), (s * 1.8, 4.16, 1.6)], WALL, (s, 0, 0))
    # tiles in three stepped courses, darker where the next course covers them
    top = lambda d: 5.25 - (5.25 - 4.0) * d / 1.927
    for s in (-1, 1):
        D = [1.927, 1.3, .66, 0]
        for i in range(3):
            a, b = D[i], D[i + 1]; c = mul(TILE, (1, 1.18, .95)[i]); ya, yb = top(a) + .05, top(b)
            m.poly([(-2.1, ya, s * a), (2.1, ya, s * a), (2.1, yb, s * b), (-2.1, yb, s * b)], [c, c, mul(c, .6), mul(c, .6)], (0, 1, 0)); m.poly([(-2.1, ya, s * a), (2.1, ya, s * a), (2.1, ya - (.09 if i == 0 else .05), s * a), (-2.1, ya - (.09 if i == 0 else .05), s * a)], mul(c, .45), (0, 0, s))
        m.poly([(-2.1, 3.958, s * 1.927), (2.1, 3.958, s * 1.927), (2.1, 5.15, 0), (-2.1, 5.15, 0)], mul(WOOD, .6), (0, -1, 0))
        for e in (-1, 1): m.poly([(e * 2.1, 3.958, s * 1.927), (e * 2.1, 4.07, s * 1.927), (e * 2.1, 5.29, 0), (e * 2.1, 5.13, 0)], WOOD, (e, 0, 0))
    r = mul(TILE, .7)
    for s in (-1, 1): m.poly([(-2.1, 5.21, s * .15), (2.1, 5.21, s * .15), (2.1, 5.34, 0), (-2.1, 5.34, 0)], [r, r, mul(TILE, 1.3), mul(TILE, 1.3)], (0, 1, s)); m.poly([(s * 2.1, 5.13, -.15), (s * 2.1, 5.13, .15), (s * 2.1, 5.34, 0)], r, (s, 0, 0))
    # door and windows: frames stand proud, leaves sit on them
    m.box((-.55, 1.6, 1.6), (.55, 3.6, 1.66), WOOD, 'xXYZ'); m.poly([(-.43, 1.62, 1.67), (.43, 1.62, 1.67), (.43, 3.48, 1.67), (-.43, 3.48, 1.67)], [mul(DOOR, .8)] * 2 + [mul(DOOR, 2.2)] * 2, (0, 0, 1))
    m.poly([(.28, 2.45, 1.685), (.36, 2.45, 1.685), (.36, 2.65, 1.685), (.28, 2.65, 1.685)], (.5, .36, .14), (0, 0, 1))
    m.box((.68, 2.68, 1.6), (1.48, 3.44, 1.65), WOOD, 'xXYZ')
    for a in (.76, 1.11): m.poly([(a, 2.76, 1.66), (a + .29, 2.76, 1.66), (a + .29, 3.36, 1.66), (a, 3.36, 1.66)], [mul(GLASS, .8)] * 2 + [mul(GLASS, 2.6)] * 2, (0, 0, 1))
    for s in (-1, 1):
        for k, c, o in ((.36, WOOD, 1.812), (.28, mul(GLASS, 1.6), 1.822)): m.poly([(s * o, 3.05 - k, -k), (s * o, 3.05 - k, k), (s * o, 3.05 + k, k), (s * o, 3.05 + k, -k)], c, (s, 0, 0))
    return {'body_1': m}

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else DIR
    for name, f in (('cabin_snowy', cabin), ('house_tin', tin), ('hut', hut)): save(os.path.join(DIR, name + '.glb'), os.path.join(d, name + '.glb'), f())
