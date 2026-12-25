"""Scooter, bicycle, small ferry, tetrapod (#108), low-poly. python3 tools/siege/rides.py [name ...]
One mesh, one material, colour per vertex (linear), same nodes and material as the file on the shelf. Front is +z."""
import json, math, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import Kit, V, cos, mix, pi, rad, read, sin, unit

DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly')

class Ride(Kit):
    def __call__(self, col, _=None): return super().__call__('body', col)
    def face(self, key, P, out, crease=30): super().face(key, [V(*p) for p in P], out, crease)
    def loft(self, col, R, caps=(1, 1), crease=40):
        """closed rings of points, one after the other"""
        R = [[V(*p) for p in r] for r in R]; C = [sum(r) / len(r) for r in R]
        self.sheet((col,), [r + [r[0]] for r in R], [(C[i] + C[i + 1]) / 2 for i in range(len(R) - 1)] + [C[-1]], crease)
        if caps[0]: self.face((col,), R[0], C[0] - C[1])
        if caps[1]: self.face((col,), R[-1], C[-1] - C[-2])
    def cube(self, col, lo, hi, skip=''):
        """box from corner to corner without the sides named in skip (x X y Y z Z, capital = the high side)"""
        c = (V(*lo) + V(*hi)) / 2; h = (V(*hi) - V(*lo)) / 2
        for ax in range(3):
            for s in (-1, 1):
                if ('xyz' if s < 0 else 'XYZ')[ax] in skip: continue
                n = V(0, 0, 0); n[ax] = s; u, v = V(0, 0, 0), V(0, 0, 0); u[(ax + 1) % 3] = 1; v[(ax + 2) % 3] = 1
                self.face((col,), [c + h * (n + u * a + v * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], n)
    def slat(self, col, a, b, side, wa, wb=None):
        """flat strip seen from both sides (4 triangles)"""
        a, b, s = V(*a), V(*b), V(*side); wb = wa if wb is None else wb; q = [a - s * wa, a + s * wa, b + s * wb, b - s * wb]; n = np.cross(q[1] - q[0], q[2] - q[0])
        self.face((col,), q, n); self.face((col,), q, -n)
    def save(self, path, shade=lambda p, n, c: 1):
        path = f'{DIR}/{path}.glb'; old = read(path); P, N, C, I = [], [], [], []; off = 0
        for (_, col), m in self.m.items():
            v, i = m.build(); c = lin(COL[col])
            for q in v: C.append([*(c * np.array(shade(q[:3], q[3:6], col))), 1])
            P.append(v[:, :3]); N.append(v[:, 3:6]); I.append(i.astype(np.uint16) + off); off += len(v)
        P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I).astype(np.uint16); C = (np.clip(np.array(C), 0, 1) * 65535).round().astype(np.uint16); bufs, views, o = [], [], 0
        for a, t in ((I, 34963), (P, 34962), (N, 34962), (C, 34962)):
            d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': o, 'byteLength': len(d), 'target': t}); d += b'\0' * (-len(d) % 4); bufs.append(d); o += len(d)
        a0 = old['accessors']; box0 = np.array([a0[1]['min'], a0[1]['max']]); box = np.array([P.min(0), P.max(0)])
        acc = lambda v, t, n, ty, **k: {'bufferView': v, 'componentType': t, 'count': n, 'type': ty, **k}
        old.update(accessors=[acc(0, 5123, len(I), 'SCALAR'), acc(1, 5126, len(P), 'VEC3', min=box[0].tolist(), max=box[1].tolist()), acc(2, 5126, len(P), 'VEC3'), acc(3, 5123, len(P), 'VEC4', normalized=True)], bufferViews=views, buffers=[{'byteLength': o}])
        old['asset']['generator'] = 'meshmoor tools/siege/rides.py'; js = json.dumps(old, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + o) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', o, b'BIN\0') + b''.join(bufs))
        size, size0 = box[1] - box[0], box0[1] - box0[0]
        print(f'{os.path.basename(path)}: {len(I) // 3} tris, {os.path.getsize(path) / 1024:.1f} KB, box {box.round(2).tolist()}, size off by {((size / size0 - 1) * 100).round(1)} %, edges moved {(np.abs(box - box0) / size0 * 100).max():.1f} %', {k[1]: len(m.tris) for k, m in self.m.items()})

lin = lambda h: np.array([((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[x:x + 2], 16) / 255 for x in (0, 2, 4))])
COL = dict(red='c8372e', dark='29292c', black='1c1c1f', steel='b9bcc0', cream='fff2c4', tail='8e1512', amber='e8912a', plate='eef0ea', grey='55575c', mat='3a3b40',
           blue='2f6fb0', tan='6b4630', hull='4a3423', wood='7a5a3c', plank='8e6c49', canopy='b8322b', trim='d9b25a', rubber='232326', water='2f2a22', stone='a8a49b')

def scooter():
    K = Ride(); R0, WZ, HY = .24, .62, .24
    def ring(y, w, front, back, z=0, bow=0):
        """outline of the leg shield at one height: rounded in front, hollow behind"""
        return [(x * w, y, front - f * bow) for x, f in ((-1, 1), (-.62, .3), (0, 0), (.62, .3), (1, 1))] + [(x * w, y, back) for x in (.7, -.7)]
    for z in (WZ, -WZ):
        for m, prof, n in (('black', [(.155, -.05), (.222, -.055), (.24, 0), (.222, .055), (.155, .05)], 12),):
            P = [[(x, HY + r * cos(2 * pi * i / n), z + r * sin(2 * pi * i / n)) for i in range(n + 1)] for r, x in prof]
            # the tyre is an open tube around the axle: every quad faces away from the middle of the rubber
            for a in range(len(P) - 1):
                for i in range(n):
                    q = [V(*P[a][i]), V(*P[a][i + 1]), V(*P[a + 1][i + 1]), V(*P[a + 1][i])]; t = 2 * pi * (i + .5) / n; mid = V(0, HY + .19 * cos(t), z + .19 * sin(t)); K.face((m,), q, sum(q) / 4 - mid, 50)
        for s in (-1, 1): K.sheet(('steel',), [[(s * .046, HY + .156 * cos(2 * pi * i / 12), z + .156 * sin(2 * pi * i / 12)) for i in range(13)], [(s * (.03 if z > 0 else .06), HY, z)] * 13], (0, HY, z), 20)
        for s, k in ((s, k) for s in (-1, 1) for k in range(5)):                                                                      # five openings in the wheel
            w = .03 if z > 0 else .06; at = lambda r, a: V(s * (w + (.046 - w) * r / .156 + .002), HY + r * cos(a), z + r * sin(a)); a = 2 * pi * k / 5
            K.face(('dark',), [at(.07, a - .28), at(.07, a + .28), at(.125, a + .36), at(.125, a - .36)], (s, 0, 0))
    # front mudguard: two-sided roof over the wheel
    A = [rad(a) for a in (-62, -30, 2, 34, 64)]; g = lambda k, o: [[(x * o, HY + (.262 + d) * k * cos(a), WZ + (.262 + d) * k * sin(a)) for x, d in ((-.075, -.05), (-.05, .012), (.05, .012), (.075, -.05))] for a in A]
    c = [V(0, HY + .15 * cos(a), WZ + .15 * sin(a)) for a in A]; K.sheet(('red',), g(1, 1), c, 60); P = [[r[0], r[-1]] for r in g(1, 1)]
    for i in range(4): K.face(('mat',), [V(*P[i][0]), V(*P[i][1]), V(*P[i + 1][1]), V(*P[i + 1][0])], c[i] - V(*P[i][0]))
    for s in (-1, 1): K.tube(('steel',), [(s * .072, HY, WZ), (s * .072, .50, .53)], .017, 4, cap=False)
    # leg shield, narrow neck, wide knees
    K.loft('red', [ring(.29, .15, .43, .36, bow=.03), ring(.40, .195, .47, .385, bow=.07), ring(.62, .20, .50, .43, bow=.10), ring(.80, .165, .50, .44, bow=.09), ring(.90, .085, .485, .42, bow=.05)], (1, 1), 45)
    K.face(('mat',), [V(-.13, .42, .383), V(.13, .42, .383), V(.12, .78, .431), V(-.12, .78, .431)], (0, 0, -1))
    for s in (-1, 1): K.face(('amber',), [V(s * .155, .70, .482), V(s * .10, .715, .505), V(s * .10, .755, .505), V(s * .150, .745, .482)], (s * .3, 0, 1))
    # handlebar cowl and lamp
    o8 = lambda z, y, w, h: [(w * x, y + h * v, z) for x, v in ((-.6, -1), (.6, -1), (1, -.3), (.85, .6), (.4, 1), (-.4, 1), (-.85, .6), (-1, -.3))]
    K.loft('red', [o8(.40, .925, .07, .045), o8(.47, .935, .115, .07), o8(.565, .925, .095, .066)], (1, 1), 50)
    K.loft('cream', [o8(.560, .925, .078, .052), o8(.592, .922, .058, .040)], (0, 1), 50)
    for s in (-1, 1):
        K.tube(('steel',), [(s * .09, .94, .455), (s * .19, .95, .44)], .014, 4, cap=False); K.tube(('dark',), [(s * .18, .95, .442), (s * .31, .945, .405)], .022, 5, cap=False); K.face(('dark',), [V(s * .31, .945 + .022 * cos(2 * pi * i / 5), .405 + .022 * sin(2 * pi * i / 5)) for i in range(5)], (s, 0, 0))
        K.slat('steel', (s * .15, .945, .49), (s * .29, .94, .455), (0, 1, 0), .009)
        K.slat('dark', (s * .17, .95, .445), (s * .235, 1.0, .44), (.6, -.8 * s, 0), .008)
        m = [(s * .235 + .052 * cos(a), 1.022 + .034 * sin(a)) for a in [2 * pi * i / 6 for i in range(6)]]; K.loft('dark', [[(x, y, .462) for x, y in m], [(x, y, .436) for x, y in m]], (1, 0), 30); K.face(('steel',), [V(x, y, .436) for x, y in m], (0, 0, -1))
    # floor board
    f = lambda z, w, y0, y1: [(-w, y1, z), (w, y1, z), (w * .92, y0, z), (-w * .92, y0, z)]
    K.loft('red', [f(.40, .15, .27, .335), f(.18, .175, .25, .33), f(-.12, .185, .25, .33)], (1, 1), 40)
    K.face(('mat',), [V(-.13, .337, .37), V(.13, .337, .37), V(.15, .333, .05), V(-.15, .333, .05)], (0, 1, 0))
    # body behind the feet: swells over the engine, tail kicks up
    b = lambda z, w, y0, y1, t=.8: [(-w * t, y1, z), (w * t, y1, z), (w, mix(y0, y1, .62), z), (w * .82, y0, z), (-w * .82, y0, z), (-w, mix(y0, y1, .62), z)]
    K.loft('red', [b(.03, .125, .30, .62), b(-.06, .165, .30, .665), b(-.32, .205, .37, .68), b(-.56, .175, .47, .70), b(-.75, .095, .575, .715)], (1, 1), 42)
    # seat: driver low, passenger a step up
    q = lambda z, w, y, h: [(-w, y, z), (w, y, z), (w * .97, y + h * .7, z), (w * .6, y + h, z), (-w * .6, y + h, z), (-w * .97, y + h * .7, z)]
    K.loft('black', [q(.055, .085, .635, .045), q(-.03, .135, .655, .085), q(-.27, .16, .675, .075), q(-.33, .155, .675, .12), q(-.60, .115, .695, .105)], (1, 1), 45)
    K.tube(('steel',), [(-.115, .70, -.50), (-.095, .75, -.72), (.095, .75, -.72), (.115, .70, -.50)], .013, 3, cap=False)
    K.cube('tail', (-.075, .60, -.79), (.075, .675, -.74), 'Z')
    for s in (-1, 1): K.face(('amber',), [V(s * .082, .61, -.788), V(s * .13, .625, -.735), V(s * .13, .665, -.735), V(s * .082, .665, -.788)], (s * .5, 0, -1))
    K.face(('dark',), [V(-.06, .59, -.735), V(.06, .59, -.735), V(.075, .37, -.845), V(-.075, .37, -.845)], (0, .4, -1)); K.face(('dark',), [V(-.06, .59, -.735), V(.06, .59, -.735), V(.075, .37, -.845), V(-.075, .37, -.845)], (0, -.4, 1))
    K.face(('plate',), [V(-.085, .555, -.765), V(.085, .555, -.765), V(.085, .455, -.815), V(-.085, .455, -.815)], (0, .4, -1)); K.face(('grey',), [V(-.085, .555, -.765), V(.085, .555, -.765), V(.085, .455, -.815), V(-.085, .455, -.815)], (0, -.4, 1))
    # engine on the left, silencer on the right, stand
    K.loft('grey', [[(.065, y, z), (.125, y, z)][::1] + [(.125, y + h, z), (.065, y + h, z)] for z, y, h in ((-.10, .20, .16), (-.40, .16, .18), (-.70, .19, .10))], (1, 1), 30)
    K.tube(('steel',), [(-.12, .20, -.22), (-.125, .23, -.42)], .02, 4, cap=False); K.tube(('grey',), [(-.125, .225, -.40), (-.13, .27, -.76)], [.042, .05], 6)
    return K, 'vehicles/scooter', lambda p, n, c: (.72 + .28 * min(1, max(0, (p[1] - .22) / .35))) * (1.12 if n[1] > .7 and c == 'red' else 1) if c == 'red' else 1

def bicycle():
    K = Ride(); R, HY, WZ = .315, .315, .515; BB = V(0, .27, -.06); n = 14
    for z in (WZ, -WZ):
        C = [V(0, HY + cos(2 * pi * i / n), z + sin(2 * pi * i / n)) for i in range(n + 1)]; at = lambda i, r, x: V(x, HY + r * (C[i][1] - HY), z + r * (C[i][2] - z))
        for i in range(n):
            mid = (at(i, .295, 0) + at(i + 1, .295, 0)) / 2
            for col, (r0, x0), (r1, x1) in (('black', (R, 0), (.292, .02)), ('black', (R, 0), (.292, -.02)), ('steel', (.292, .02), (.268, 0)), ('steel', (.292, -.02), (.268, 0))):
                q = [at(i, r0, x0), at(i + 1, r0, x0), at(i + 1, r1, x1), at(i, r1, x1)]; K.face((col,), q, sum(q) / 4 - mid, 50)
        for k in range(9):
            a = 2 * pi * k / 9; d = V(0, cos(a), sin(a)); K.slat('steel', V(0, HY, z) + d * .02, V(0, HY, z) + d * .272, (0, -sin(a), cos(a)), .0045)
        K.tube(('steel',), [(-.05, HY, z), (.05, HY, z)], .026, 5)
        A = [rad(a) for a in ((-75, -40, -5, 32) if z > 0 else (-95, -55, -15, 30))]; P = [[(x, HY + r * cos(a), z + r * sin(a)) for x, r in ((-.032, .335), (0, .348), (.032, .335))] for a in A]; c = [V(0, HY, z)] * 4
        K.sheet(('blue',), P, c, 60)
        for i in range(3): K.face(('blue',), [V(*P[i][0]), V(*P[i][2]), V(*P[i + 1][2]), V(*P[i + 1][0])], V(0, HY, z) - V(*P[i][1]))
    # frame: head tube, step-through pair, seat tube, stays, fork
    H0, H1, S1 = V(0, .60, .375), V(0, .80, .315), V(0, .70, -.21); t = lambda a, b, r=.017, m=5, col='blue': K.tube((col,), [a, b], r, m, cap=False)
    t(V(0, .56, .388), V(0, .83, .305), .024); K.tube(('blue',), [H0, (0, .33, .15), BB], .021, 5, cap=False); K.tube(('blue',), [mix(H0, H1, .75), (0, .55, .10), mix(BB, S1, .62)], .017, 5, cap=False); t(BB - V(0, .02, 0), S1, .019)
    for s in (-1, 1):
        t(BB + V(s * .025, 0, 0), V(s * .045, HY, -WZ), .010, 3); t(mix(BB, S1, .85) + V(s * .015, 0, 0), V(s * .045, HY, -WZ), .009, 3); K.tube(('blue',), [(s * .03, .58, .385), (s * .045, .50, .42), (s * .045, HY, WZ)], .013, 4, cap=False)
    # crank, chain case, pedals (one up front, one behind)
    g = [(.40, -.10), (.41, -.02), (.33, .055), (.22, .045), (.155, -.045), (.235, -.50), (.29, -.565), (.36, -.55)]; g = [(y + .0, z) for y, z in g]
    K.loft('steel', [[(-.05, y, z) for y, z in g], [(-.066, y, z) for y, z in g]], (1, 1), 30)
    for s in (-1, 1):
        e = BB + V(s * .085, s * .05, s * .15); K.tube(('steel',), [BB + V(s * .07, 0, 0), e], .012, 3); K.cube('black', e - V(.045 if s < 0 else .0, .012, .035), e + V(.045 if s > 0 else 0, .012, .035))
    # saddle, bars, basket, stand
    t(S1, (0, .82, -.25), .013, 4, 'steel')
    q = lambda z, w, y, h: [(-w, y, z), (0, y - h * .1, z), (w, y, z), (w * .7, y + h, z), (-w * .7, y + h, z)]
    K.loft('dark', [q(-.10, .018, .815, .03), q(-.24, .045, .815, .04), q(-.32, .085, .82, .05), q(-.40, .07, .83, .045)], (1, 1), 50)
    t(V(0, .82, .308), V(0, .90, .285), .014, 4, 'steel')
    K.tube(('steel',), [(-.17, .95, .20), (-.11, .945, .30), (0, .90, .29), (.11, .945, .30), (.17, .95, .20)], .012, 4, cap=False)
    for s in (-1, 1): K.tube(('black',), [(s * .165, .95, .21), (s * .245, .945, .09)], .020, 5)
    top, bot = [(-.16, .80, .40), (.16, .80, .40), (.16, .80, .68), (-.16, .80, .68)], [(-.115, .60, .43), (.115, .60, .43), (.115, .60, .62), (-.115, .60, .62)]
    for i in range(4):
        a, b, c, d = (V(*v) for v in (top[i], top[(i + 1) % 4], bot[(i + 1) % 4], bot[i]))
        for k, w in ((0, .013), (.5, .007), (1, .010)): K.slat('steel', mix(a, d, k), mix(b, c, k), (0, 1, 0), w)
        u = unit(b - a)
        for k in ((.0, .33, .67) if i % 2 == 0 else (0, .5)): K.slat('steel', mix(a, b, k), mix(d, c, k), u, .006)
    q = [V(*p) for p in bot]; K.face(('steel',), q, (0, 1, 0)); K.face(('steel',), q, (0, -1, 0))
    K.tube(('steel',), [(.05, .29, -.42), (.13, .0, -.47)], .010, 3)
    K.face(('tail',), [V(-.028, .47, -.835), V(.028, .47, -.835), V(.028, .52, -.822), V(-.028, .52, -.822)], (0, 0, -1))
    return K, 'vehicles/bicycle', lambda p, n, c: 1.12 if c == 'blue' and n[1] > .6 else 1

def ferry_small():
    K = Ride(); Z = [-2.42, -1.9, -1.1, -.2, .7, 1.35, 1.9, 2.25, 2.425]
    W = [.68, .79, .86, .88, .83, .70, .47, .22, .03]; G = [1.24, 1.18, 1.14, 1.12, 1.14, 1.20, 1.30, 1.39, 1.44]; Y0 = [.22, .08, 0, 0, .02, .10, .30, .60, .92]
    def sec(i, d=0):
        w, g, y = W[i], G[i], Y0[i]; m = mix(y, g, .66); c = mix(y, g, .28); return [(-w * 1.0, g, Z[i]), (-w * .97, m, Z[i]), (-w * .76, c, Z[i]), (0, y, Z[i]), (w * .76, c, Z[i]), (w * .97, m, Z[i]), (w * 1.0, g, Z[i])]
    S = [sec(i) for i in range(9)]; C = [V(0, .9, z) for z in Z]; mid = [(C[i] + C[i + 1]) / 2 for i in range(8)] + [C[-1]]
    K.sheet(('hull',), [s[1:6] for s in S], mid, 50)
    for a in ((0, 2), (5, 7)): K.sheet(('wood',), [s[a[0]:a[1]] for s in S], mid, 50)
    K.face(('hull',), S[0], (0, 0, -1)); K.face(('plank',), [V(-.30, 1.02, -2.424), V(.30, 1.02, -2.424), V(.30, .90, -2.424), V(-.30, .90, -2.424)], (0, 0, -1))
    # inside: walls, and a deck of long planks at the old height
    D, T = .92, .06
    for i in range(6):
        for s in (-1, 1):
            q = [V(s * (W[i] - T), G[i], Z[i]), V(s * (W[i + 1] - T), G[i + 1], Z[i + 1]), V(s * (W[i + 1] - T - .03), D, Z[i + 1]), V(s * (W[i] - T - .03), D, Z[i])]; K.face(('hull',), q, (-s, 0, 0), 50)
    e = [(W[i] - T - .02) for i in range(7)]
    for i in range(6):
        for k in range(4):
            a, b = -1 + k * .5, -.5 + k * .5; K.face(('plank' if k % 2 else 'wood',), [V(a * e[i], D, Z[i]), V(b * e[i], D, Z[i]), V(b * e[i + 1], D, Z[i + 1]), V(a * e[i + 1], D, Z[i + 1])], (0, 1, 0), 10)
    K.face(('hull',), [V(-W[0] + T, G[0], Z[0] + .02), V(W[0] - T, G[0], Z[0] + .02), V(W[0] - T, D, Z[0] + .02), V(-W[0] + T, D, Z[0] + .02)], (0, 0, 1))
    # fore deck closes the bow; bulkhead under its edge
    F = lambda i, y=.0: [V(-W[i] + .02, G[i] - .03 + y, Z[i]), V(W[i] - .02, G[i] - .03 + y, Z[i])]
    K.face(('hull',), [F(6)[0], F(6)[1], V(e[6], D, Z[6]), V(-e[6], D, Z[6])], (0, 0, -1)); K.face(('plank',), [*F(6), *F(7)[::-1]], (0, 1, 0)); K.face(('plank',), [*F(7), V(0, G[8] - .03, Z[8])], (0, 1, 0))
    # gunwale: a fat rail along both sides, proud of the hull
    for s in (-1, 1):
        r = [[(s * (w - T - .01), g - .02, z), (s * (w - T), g + .045, z), (s * (w + .035), g + .045, z), (s * (w + .035), g - .045, z)] for w, g, z in zip(W[:8], G, Z)] + [[(s * -.0, G[8] - .02, Z[8] - .01), (s * -.0, G[8] + .045, Z[8] - .01), (s * .03, G[8] + .045, Z[8]), (s * .03, G[8] - .045, Z[8])]]
        K.sheet(('plank',), r, [(V(s * (W[i] - .02), G[i] - .06, Z[i]) + V(s * (W[i + 1] - .02), G[i + 1] - .06, Z[i + 1])) / 2 for i in range(8)] + [V(0, 1.4, 2.4)], 35)
    K.cube('plank', (-.70, G[0] - .045, -2.425), (.70, G[0] + .05, -2.34), 'xX')
    K.tube(('trim',), [(0, .90, 2.43), (0, 1.52, 2.43)], [.026, .042], 5)
    # benches: same seats, now with legs
    for z0, z1 in ((.03, .52), (-1.68, -1.17)):
        K.cube('plank', (-.69, 1.07, z0), (.69, 1.13, z1), 'xX')
        for x in (-.42, .42): K.cube('wood', (x - .04, D, z0 + .07), (x + .04, 1.07, z1 - .07), 'yY')
    # canopy: four posts, beams, arched red cloth with a scalloped edge
    for x in (-.65, .65):
        for z in (.075, -1.825): K.tube(('wood',), [(x, D, z), (x, 2.36, z)], [.042, .034], 5, cap=False)
        K.cube('wood', (x - .03, 2.32, -2.0), (x + .03, 2.375, .25), 'Y')
    X = [-.95, -.62, -.22, .22, .62, .95]; y = lambda x: 2.335 + .175 * (1 - (x / .95) ** 2); Z2 = [-2.08, -.875, .33]
    K.sheet(('canopy',), [[(x, y(x), z) for x in X] for z in Z2], (0, 1, -.9), 50); K.sheet(('tail',), [[(x, y(x) - .02, z) for x in X] for z in (Z2[0], Z2[-1])], (0, 9, -.9), 50)
    for z, s in ((Z2[0], -1), (Z2[2], 1)):
        for i in range(5): K.face(('trim',), [V(X[i], y(X[i]) + .004, z + s * .004), V(X[i + 1], y(X[i + 1]) + .004, z + s * .004), V(X[i + 1], y(X[i + 1]) - .06, z + s * .004), V(X[i], y(X[i]) - .06, z + s * .004)], (0, 0, s), 5); K.face(('tail',), [V(X[i], y(X[i]), z), V(X[i + 1], y(X[i + 1]), z), V(X[i + 1], y(X[i + 1]) - .06, z), V(X[i], y(X[i]) - .06, z)], (0, 0, -s), 5)
    for s in (-1, 1):
        for i in range(8):
            a, b = mix(-2.08, .33, i / 8), mix(-2.08, .33, (i + 1) / 8); q = [V(s * .95, 2.337, a), V(s * .95, 2.337, b), V(s * .95, 2.27, mix(a, b, .82)), V(s * .95, 2.27, mix(a, b, .18))]
            for o in (1, -1): K.face(('canopy' if i % 2 else 'trim',), q, (o, 0, 0), 5)
    # tyres hung on the sides, rudder and tiller at the stern
    for s in (-1, 1):
        for z in (-1.35, .35):
            w = np.interp(z, Z, W); K.ring(('rubber',), (s * (w + .035), .80, z), (1, 0, 0), .15, .05, 8, 3)
    K.cube('wood', (-.03, .30, -2.57), (.03, 1.33, -2.42), 'Z'); K.tube(('plank',), [(0, 1.31, -2.52), (0, 1.42, -1.86)], .026, 4)
    return K, 'vehicles/ferry_small', lambda p, n, c: (.55 + .45 * min(1, max(0, (p[1] - .15) / .6))) if c == 'hull' else 1

def tetrapod():
    K = Ride(); H = .7188; C = V(0, H, 0); n = 10; r1 = .245; tip = (H - r1 * math.sqrt(2 / 3)) * math.sqrt(3)
    old = read(f'{DIR}/nature/tetrapod.glb')
    for d in ((1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)):                                  # feet point at four corners of the old box
        d = unit(d); K.tube(('stone',), [C + d * t for t in (.10, tip - .05, tip)], [.375, .268, .23], n, 60, cap=False)
        u = unit(np.cross(d, (0, 1, 0))); w = np.cross(d, u); K.face(('stone',), [C + d * tip + .23 * (cos(2 * pi * k / n) * u + sin(2 * pi * k / n) * w) for k in range(n)], d)
    def shade(p, nrm, c):
        t = min(1, max(0, (p[1] - .02) / .8)); return V(.62, .68, .60) * (1 - t) + V(1.02, 1.0, .98) * t
    return K, 'nature/tetrapod', shade

ALL = dict(scooter=scooter, bicycle=bicycle, ferry_small=ferry_small, tetrapod=tetrapod)
if __name__ == '__main__':
    for name in sys.argv[1:] or ALL: K, path, shade = ALL[name](); K.save(path, shade)
