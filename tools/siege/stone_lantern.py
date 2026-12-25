"""The slim stone lantern (#277), near and _mid: python3 tools/siege/stone_lantern.py
Eight-sided, flats to the front. The game gives it one stone colour and one light, so recesses are darkened by turning their normals down (`shade`).
Nodes, materials and vertex fields are read from the file on the shelf and kept."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from festival import Kit, V, cos, mix, pi, read, sin, unit

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/taiwan/lowpoly/lighting')
S, LIGHT = ('Mesh_0', 0), ('Mesh_1', 1); C8 = cos(pi / 8); DOWN = (0, -1, 0)
pol = lambda r, a, y=0: V(r * sin(a), y, r * cos(a))

def save(K, name):
    path = f'{DIR}/{name}.glb'; old = read(path); blob, views, acc, meshes, P = b'', [], [], [], []
    def put(a, t, tgt, **k):
        nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
        acc.append({'bufferView': len(views) - 1, 'componentType': 5123 if a.dtype == np.uint16 else 5126, 'count': a.size if t == 'SCALAR' else len(a), 'type': t, **k}); return len(acc) - 1
    for n in old['nodes']:
        m = old['meshes'][n['mesh']]['primitives'][0]['material']; v, i = K.m[(n['name'], m)].build(); p = v[:, :3]; P.append(p)
        meshes.append({'primitives': [{'attributes': {'POSITION': put(p, 'VEC3', 34962, min=p.min(0).tolist(), max=p.max(0).tolist()), 'NORMAL': put(v[:, 3:6], 'VEC3', 34962)}, 'indices': put(i, 'SCALAR', 34963), 'material': m}]})
    j = {'asset': {**old['asset'], 'generator': 'meshmoor tools/siege/stone_lantern.py'}, 'scene': 0, 'scenes': old['scenes'], 'nodes': old['nodes'], 'materials': old['materials'], 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    P = np.concatenate(P); print(f'{name}: {sum(a["count"] for a in acc if a["type"] == "SCALAR") // 3} tris, {os.path.getsize(path) / 1024:.1f} KB, {P.min(0).round(3)} {P.max(0).round(3)}')

def lantern(q):
    K = Kit(); near = q == 0
    def shade(P, n=DOWN): K(*S).poly([tuple(p) for p in P], None, 20, tuple(n))
    def octo(prof, crease=42):
        """profile (half width across the flats, height), bottom to top"""
        K(*S).grid([[tuple(pol(r / C8, pi / 8 + pi / 4 * k, y)) for k in range(9)] for r, y in prof], None, crease, True)
    def petals(r0, y0, r1, y1, bulge, w=.5):
        """eight broad petals from the ring (r0, y0) to their tips at (r1, y1), arched off the stone behind them"""
        o = unit((abs(y1 - y0), 0, 0)); s = np.sign(y1 - y0)
        for k in range(8):
            a = k * pi / 4
            def at(t, x, h): r = mix(r0, r1, t) + bulge * h; return pol(r, a + x * w * pi / 4, mix(y0, y1, t))
            c = pol(min(r0, r1) * .3, a, (y0 + y1) / 2)
            rows = [(0, .8, .05, .5), (.5, .93, .1, 1), (.84, .6, .35, .85)] if near else [(0, .95, .1, .6)]
            for (t, x, e, m), (T, X, E, M) in zip(rows, rows[1:]):
                for g in (-1, 1): P = [at(t, 0, m), at(t, g * x, e), at(T, g * X, E), at(T, 0, M)]; K.face(S, P, sum(P) / 4 - c, 38)
            t, x, e, m = rows[-1]; tip = at(1, 0, .4)
            for g in (-1, 1):
                if near: P = [at(t, 0, m), at(t, g * x, e), tip]
                else: P = [at(0, 0, .6), at(0, g * x, .1), at(.62, g * .95, .5), tip]
                K.face(S, P, sum(P) / len(P) - c, 38)

    # ---- foot: a plinth with sunk panels, a step, a turned-down lotus
    if near:
        W, H, D = .38, .125, .004; half = W * np.tan(pi / 8)
        for k in range(8):
            a = k * pi / 4; o, t = pol(1, a), V(cos(a), 0, -sin(a)); P = lambda x, y, z=0: o * (W + z) + t * x + V(0, y, 0); w = half - .036
            O, I = [(-half, 0), (half, 0), (half, H), (-half, H)], [(-w, .034), (w, .034), (w, H - .026), (-w, H - .026)]
            for i in range(4): j = (i + 1) % 4; K.face(S, [P(*O[i]), P(*O[j]), P(*I[j]), P(*I[i])], o, 20)
            w = (W - D) * np.tan(pi / 8); shade([P(-w, .02, -D), P(w, .02, -D), P(w, H, -D), P(-w, H, -D)], unit(o + V(0, -.55, 0)))            # the sunk panel runs on behind the frame
        octo([(.38, .125), (.35, .143), (.33, .143), (.33, .176), (.12, .186)])
        octo([(.292, .18), (.145, .345)])
    else: octo([(.38, 0), (.38, .125), (.115, .345)])
    petals(.15, .352, .318, .19, .046) if near else petals(.11, .355, .30, .19, .034)
    # ---- shaft: rings at the foot, the waist and the neck
    if near: octo([(.168, .345), (.168, .378), (.13, .40), (.118, .79), (.156, .805), (.156, .845), (.118, .86), (.122, 1.225), (.152, 1.243), (.152, 1.27)])
    else: octo([(.13, .34), (.118, .79), (.158, .825), (.118, .86), (.122, 1.24)])
    # ---- turned-up lotus under the tray of the light box
    octo([(.122, 1.25), (.235, 1.42)]); petals(.135, 1.262, .262, 1.412, .046 if near else .034)
    octo([(.235, 1.415), (.295, 1.43), (.295, 1.482), (.21, 1.524)] if near else [(.235, 1.415), (.295, 1.485), (.20, 1.524)])
    # ---- light box: a square with broad cut corners; four windows, a small diamond on each corner
    for k in range(4):
        a = k * pi / 2
        for face in (0, 1):
            b = a + face * pi / 4; o, t = pol(1, b), V(cos(b), 0, -sin(b)); X, half = ((.23, .13), (.25456, .0707))[face]; y0, y1 = 1.50, 1.925
            P = lambda x, y, z=0: o * (X + z) + t * x + V(0, y, 0)
            if face == 0:
                w, B, U, c = .095, 1.572, 1.882, .04
                I, O = ([(-w, B), (w, B), (w, U - c), (w - c, U), (c - w, U), (-w, U - c)], [(-half, y0), (half, y0), (half, U - c), (half, y1), (-half, y1), (-half, U - c)]) if near else ([(-w, B), (w, B), (w, U), (-w, U)], [(-half, y0), (half, y0), (half, y1), (-half, y1)])
                m = len(I)
                for i in range(m):
                    j = (i + 1) % m; K.face(S, [P(*O[i]), P(*O[j]), P(*I[j]), P(*I[i])], o, 20); Q = [P(*I[i]), P(*I[j]), P(*I[j], -.056), P(*I[i], -.056)]
                    if i == 0: K.face(S, Q, (0, 1, 0), 20)
                    elif near: shade(Q)
                bars = [(0, B, 0, U), (-w, 1.665, w, 1.665), (-w, 1.775, w, 1.775)] if near else [(0, B, 0, U)]
                for x0, y, x1, yy in bars:
                    e = .009; Z = -.03; K.face(S, [P(x0 - e, y, Z), P(x0 + e, y, Z), P(x0 + e, yy, Z), P(x0 - e, yy, Z)] if x0 == x1 else [P(x0, y - e, Z), P(x1, y - e, Z), P(x1, y + e, Z), P(x0, y + e, Z)], o, 20)
            elif near:                                                                               # a diamond cut through: the corner of the light shows behind it
                h, v, m = .036, .085, (y0 + y1) / 2; O = [(-half, y0), (half, y0), (half, y1), (-half, y1)]; I = [(0, m - v), (h, m), (0, m + v), (-h, m)]
                for i in range(4): j = (i + 1) % 4; K.face(S, [P(*O[i]), P(*O[j]), P(*I[i])], o, 20); K.face(S, [P(*O[j]), P(*I[j]), P(*I[i])], o, 20)
            else: K.face(S, [P(-half, y0), P(half, y0), P(half, y1), P(-half, y1)], o, 20)
    L = .17; y0, y1 = 1.58, 1.90
    K(*LIGHT).box((0, (y0 + y1) / 2, 0), (2 * L, y1 - y0, 2 * L))
    octo([(.225, 1.912), (.33, 1.965)] if near else [(.215, 1.915), (.33, 1.975)])
    # ---- roof: sagging slopes, eight ridges that curl up at the corners
    E, T = .672, .09; nu, nv = (2, 3) if near else (2, 2); y = lambda v: 1.998 + .215 * v ** 1.5; lift = lambda x, v: .058 * abs(x) ** 2 * (1 - v) ** 2
    for k in range(8):
        a = k * pi / 4; A, B = (pol(1 / C8, a + g * pi / 8) for g in (-1, 1)); o = pol(1, a)
        def roof(x, v): r = mix(E, T, v) * (1 - .03 * (1 - x * x) * (1 - v)); return (mix(A, B, (x + 1) / 2)) * r + V(0, y(v) + lift(x, v), 0)
        G = [[roof(-1 + 2 * i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]; th = V(0, .042, 0); inner = [C * .325 + V(0, 1.972, 0) for C in (A, B)]
        if near: K.sheet(S, G, (0, 1.2, 0), 32)
        else:
            a0, m0, b0 = G[0]; a1, b1, a2, b2 = G[1][0], G[1][2], G[2][0], G[2][2]
            for P in ((a0, m0, a1), (m0, b0, b1), (m0, b1, a1), (a1, b1, b2, a2)): K.face(S, P, o + V(0, 2, 0), 32)
        for i in range(nu): K.face(S, [G[0][i], G[0][i + 1], G[0][i + 1] - th, G[0][i] - th], o, 32)
        shade([inner[0], inner[1], G[0][2] - th, G[0][1] - th]); shade([inner[0], G[0][1] - th, G[0][0] - th])
        if near:                                                                                     # rafters under the eave
            for x in (-.5, .5):
                t = unit(B - A); p0, p1 = roof(x, 0) - th - o * .035, mix(A, B, x * .75 / 2 + .5) * .325 + V(0, 1.972, 0); dn = V(0, -.03, 0); w = t * .024
                for g in (-1, 1): K.face(S, [p0 + g * w, p1 + g * w, p1 + dn, p0 + dn], g * t + V(0, -.4, 0), 20)
        rp = lambda v, up=.0: B * mix(E, T, v) + V(0, y(v) + lift(1, v) + up, 0); d = unit(pol(1, a + pi / 8)); c = rp(0)
        if near: K.tube(S, [c - d * .004 + V(0, .074, 0), c + d * .010 + V(0, .036, 0), c - d * .03 + V(0, .012, 0), rp(.4, .006), rp(1, .006)], [.003, .024, .034, .028, .022], 3, 130, False)
        else:
            p = [c + d * .006 + V(0, .07, 0), c - d * .03, rp(.45), rp(1)]; t = np.cross(d, (0, 1, 0)); w, h = (.004, .034, .028, .02), (.001, .036, .034, .026)
            for g in (-1, 1): K.sheet(S, [[p[i] + V(0, h[i], 0), p[i] + t * g * w[i]] for i in range(len(p))][1:], V(*c) * .5 - t * g + V(0, -1, 0), 40); K.face(S, [p[0], p[1] + V(0, h[1], 0), p[1] + t * g * w[1]], t * g, 40)
    # ---- jewel on a small lotus
    if near: octo([(.105, 2.20), (.078, 2.238), (.142, 2.272), (.142, 2.285), (.07, 2.292)]); octo([(.066, 2.285), (.09, 2.318), (.062, 2.353), (0, 2.382)], 70)
    else: K(*S).lathe([(.10, 2.20), (.142, 2.28), (.075, 2.29)], 5, crease=40, caps=False); K(*S).lathe([(.066, 2.285), (.088, 2.325), (0, 2.382)], 5, crease=70, caps=False)
    return K

if __name__ == '__main__':
    for q, s in enumerate(('', '_mid')): save(lantern(q), 'stone_lantern' + s)
