"""Christmas boat, cable car cabin, hang glider, helicopter on its pad, parachute (#194), low-poly. python3 tools/siege/flyers.py [name ...]
Colour per vertex (linear), same nodes and materials as the file on the shelf. A node that is not rebuilt here (the boat's `light_1`, which the temple draws itself) is copied byte for byte. Front is +z."""
import json, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from festival import V, cos, mix, pi, rad, sin, step, unit
from rides import Ride
DIR = os.path.join(os.path.dirname(__file__), '../../styles/taiwan/lowpoly/vehicles')
# linear colours of the old files, 0..65535
RAW = dict(brown=(9635, 4488, 1651), cream=(58737, 56567, 51858), red=(34544, 2681, 1583), cabin=(21177, 9445, 3157), roof=(31412, 2773, 2773), pane=(46423, 52369, 58737), snow=(58737, 60955, 63221), deck=(17500, 9200, 3900), green=(2250, 21000, 6547),
           gold=(50000, 30000, 5200), cred=(45002, 3788, 2773), cdark=(1583, 1863, 2333), post=(56032, 53921, 48850), arm=(1863, 2250, 2773), seat=(6200, 8200, 10800), wine=(28000, 2300, 1700),
           sred=(45002, 3360, 1651), syel=(58190, 38278, 4488), black=(1517, 1517, 1790), steel=(31794, 32957, 34544),
           pad=(10417, 9258, 7014), white=(59287, 56567, 50844), navy=(2866, 4488, 6700), sky=(22407, 38278, 52884), orange=(52884, 8004, 1517), rope=(47871, 45947, 41337))
FMT = {5126: np.float32, 5123: np.uint16}

class Craft(Ride):
    """several nodes: self.part names the one being built"""
    part = 'body_1'
    def __call__(self, col, _=None): return self.m.setdefault((self.part, col), super(Ride, self).__call__(self.part, col))
    def skin(self, R, C, col, crease=40, shut=True):
        """rings of points; col(i, j) gives the colour of the patch between ring i, i+1 and point j, j+1"""
        R = [[V(*p) for p in r] for r in R]; n = len(R[0])
        for i in range(len(R) - 1):
            c = (V(*C[i]) + V(*C[i + 1])) / 2
            for j in range(n if shut else n - 1):
                q = [R[i][j], R[i][(j + 1) % n], R[i + 1][(j + 1) % n], R[i + 1][j]]; k = col(i, j)
                if k: self.face((k,), q, np.cross(q[2] - q[0], q[3] - q[1]) * (1 if np.cross(q[2] - q[0], q[3] - q[1]) @ (sum(q) / 4 - c) > 0 else -1), crease)
    def save(self, name, shade=lambda p, n, c: 1):
        path = f'{DIR}/{name}.glb'; b = open(path, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; old = json.loads(b[20:20 + L]); B = b[28 + L:]; blob, views, acc, total, note = b'', [], [], 0, []; b0, b1 = [], []
        def put(a, tgt, ty, **k):
            nonlocal blob; d = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': tgt}); blob += d + b'\0' * (-len(d) % 4)
            acc.append({'bufferView': len(views) - 1, 'componentType': 5126 if a.dtype == np.float32 else 5123, 'count': len(a), 'type': ty, **k}); return len(acc) - 1
        def raw(i):
            a = old['accessors'][i]; v = old['bufferViews'][a['bufferView']]; w = int(a['type'][-1]) if a['type'] != 'SCALAR' else 1; t = np.dtype(FMT[a['componentType']]); st = v.get('byteStride') or w * t.itemsize; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
            x = np.array([np.frombuffer(B, t, w, o + k * st) for k in range(a['count'])]); return x[:, 0] if w == 1 else x
        for n in [n for n in old['nodes'] if 'mesh' in n]:
            p = old['meshes'][n['mesh']]['primitives'][0]; at = p['attributes']; b0.append((old['accessors'][at['POSITION']]['min'], old['accessors'][at['POSITION']]['max'])); mine = {k[1]: m for k, m in self.m.items() if k[0] == n['name']}
            if mine:
                P, N, C, I, off = [], [], [], [], 0
                for col, m in mine.items():
                    v, i = m.build(); c = V(*RAW.get(col, (0, 0, 0))) / 65535; P.append(v[:, :3]); N.append(v[:, 3:6]); I.append(i.astype(np.uint16) + off); off += len(v); C += [[*(c * shade(q[:3], q[3:6], col)), 1] for q in v]
                P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I).astype(np.uint16); C = (np.clip(np.array(C), 0, 1) * 65535).round().astype(np.uint16)
            else: P, N, I = raw(at['POSITION']), raw(at['NORMAL']), raw(p['indices']); C = raw(at['COLOR_0'])
            b1.append((P.min(0), P.max(0))); total += len(I) // 3; note.append(f"{n['name']} {len(I) // 3}{'' if mine else ' (kept)'}"); new = {'POSITION': put(P, 34962, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), 'NORMAL': put(N, 34962, 'VEC3')}
            if 'COLOR_0' in at: new['COLOR_0'] = put(C, 34962, 'VEC4', normalized=True)
            p['attributes'] = new; p['indices'] = put(I, 34963, 'SCALAR')
        old.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); old['asset']['generator'] = 'meshmoor tools/siege/flyers.py'; js = json.dumps(old, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
        box = lambda b: np.array([np.min([q[0] for q in b], 0), np.max([q[1] for q in b], 0)]); o, w = box(b0), box(b1); print(f'{name}: {total} tris ({", ".join(note)}), {os.path.getsize(path) / 1024:.1f} KB, box {w.round(2).tolist()}, edges moved {(np.abs(w - o) / (o[1] - o[0]) * 100).max():.1f} %')

def boat_festive():
    K = Craft(); Z = [-3.05, -1.9, 1.0, 1.75, 2.35, 2.78, 3.05]; W = [.86, .90, .90, .86, .64, .34, .03]; G = [1.0, .98, .98, 1.0, 1.08, 1.17, 1.26]; Y = [.14, 0, 0, .05, .22, .47, .86]
    def sec(i):
        w, g, y, z = W[i], G[i], Y[i], Z[i]; a, b = mix(y, g, .40), mix(y, g, .30); h = [(w, g, z), (w * .985, a, z), (w * .965, b, z), (w * .74, mix(y, g, .07), z)]; return h + [(0, y, z)] + [(-x, q, r) for x, q, r in h[::-1]]
    S = [sec(i) for i in range(7)]; K.skin(S, [(0, .75, z) for z in Z], lambda i, j: ('cream', 'red', 'brown', 'brown')[min(j, 7 - j)], 45, False)
    a = S[0]; K.face(('cream',), [a[0], a[1], a[7], a[8]], (0, 0, -1)); K.face(('red',), [a[1], a[2], a[6], a[7]], (0, 0, -1)); K.face(('brown',), a[2:7], (0, 0, -1))
    D, T = .36, .07
    for i in range(3):                                                                                       # inside walls and a planked deck
        for s in (-1, 1): K.face(('cream',), [V(s * (W[i] - T), G[i], Z[i]), V(s * (W[i + 1] - T), G[i + 1], Z[i + 1]), V(s * (W[i + 1] - T - .02), D, Z[i + 1]), V(s * (W[i] - T - .02), D, Z[i])], (-s, 0, 0))
    for k in range(6): a, b = (-1 + k / 3) * .81, (-1 + (k + 1) / 3) * .81; K.face(('deck' if k % 2 else 'cabin',), [V(a, D, Z[0]), V(b, D, Z[0]), V(b, D, Z[3]), V(a, D, Z[3])], (0, 1, 0))
    K.face(('cream',), [V(-.8, D, -2.98), V(.8, D, -2.98), V(.8, .98, -2.98), V(-.8, .98, -2.98)], (0, 0, 1))
    F = [[(-W[i] + .03, G[i] - .02, Z[i]), (W[i] - .03, G[i] - .02, Z[i])] for i in (3, 4, 5)]; K.face(('cabin',), [*F[0], (.79, D, Z[3]), (-.79, D, Z[3])], (0, 0, -1))
    for a, b, c in ((F[0], F[1], 'deck'), (F[1], F[2], 'cabin')): K.face((c,), [*a, *b[::-1]], (0, 1, 0))
    K.face(('deck',), [*F[2], (0, G[6] - .02, Z[6])], (0, 1, 0))
    for s in (-1, 1): K.skin([[(s * max(w - .09, 0), g - .03, z), (s * max(w - .09, 0), g + .04, z), (s * (w + .05), g + .04, z), (s * (w + .05), g - .05, z)] for w, g, z in zip(W, G, Z)], [(s * (w - .02), g - .07, z) for w, g, z in zip(W, G, Z)], lambda i, j: 'brown', 30, False)
    K.cube('brown', (-.9, .95, -3.06), (.9, 1.04, -2.96), 'xX')
    # cabin: windows on three sides, a door towards the stern, snow on the arched roof
    K.cube('cabin', (-.58, D, -2.04), (.58, 1.56, -.54), 'yY')
    pane = lambda P, n: (K.face(('cream',), P, n), K.face(('pane',), [sum(map(lambda q: V(*q), P)) / 4 * .16 + V(*q) * .84 + V(*n) * .006 for q in P], n))
    for s in (-1, 1):
        for z in (-1.66, -.92): x = s * .586; pane([(x, .98, z - .27), (x, .98, z + .27), (x, 1.40, z + .27), (x, 1.40, z - .27)], (s, 0, 0))
    pane([(-.42, .98, -.534), (.42, .98, -.534), (.42, 1.40, -.534), (-.42, 1.40, -.534)], (0, 0, 1)); K.face(('brown',), [(-.24, D, -2.046), (.24, D, -2.046), (.24, 1.36, -2.046), (-.24, 1.36, -2.046)], (0, 0, -1)); pane([(-.15, .98, -2.05), (.15, .98, -2.05), (.15, 1.27, -2.05), (-.15, 1.27, -2.05)], (0, 0, -1))
    X = [-.75, -.40, 0, .40, .75]; y = lambda x: 1.76 - .20 * (x / .75) ** 2; z0, z1 = -2.22, -.36
    K.skin([[(x, y(x), z) for x in X] for z in (z0, z1)], [(0, -3, z0), (0, -3, z1)], lambda i, j: 'roof', 40, False); K.face(('wine',), [(-.75, 1.50, z0), (.75, 1.50, z0), (.75, 1.50, z1), (-.75, 1.50, z1)], (0, -1, 0))
    for z, s in ((z0, -1), (z1, 1)): K.face(('roof',), [(x, y(x), z) for x in X] + [(.75, 1.50, z), (-.75, 1.50, z)], (0, 0, s))
    for s in (-1, 1): K.face(('roof',), [(s * .75, y(.75), z0), (s * .75, y(.75), z1), (s * .75, 1.50, z1), (s * .75, 1.50, z0)], (s, 0, 0))
    e = [(-2.17, .52), (-1.75, .68), (-1.3, .50), (-.85, .66), (-.41, .54)]; h = lambda x: y(.4) + (y(.75) - y(.4)) * (x - .4) / .35       # snow: thick on the ridge, ragged at the eaves; it follows the bend of the roof
    for s in (-1, 1): K.skin([[(0, 1.80, z), (s * .40, y(.4) + .035, z), (s * x, h(x) + .008, z)] for z, x in e], [(0, 0, z) for z, _ in e], lambda i, j: 'snow', 60, False)
    for z, s, x in ((-2.17, -1, .52), (-.41, 1, .54)): K.face(('snow',), [(-x, h(x), z), (-.4, y(.4) + .035, z), (0, 1.80, z), (.4, y(.4) + .035, z), (x, h(x), z)], (0, 0, s))
    # mast under the star, flag, a line of pennants down to the bow
    M = .56; K.tube(('brown',), [(0, D, M), (0, 2.72, M)], [.055, .03], 5, cap=False)
    f = [(M, 0), (.26, .07), (-.02, -.05), (-.34, .03)]
    for (a, p), (b, q) in zip(f, f[1:]):
        for o in (1, -1): K.face(('red',), [(p, 2.62, a), (q, 2.62, b), (q * 1.3, 2.14, b), (p * 1.3, 2.14, a)], (o, 0, 0), 60)
    L = lambda t: V(0, mix(2.56, 1.34, t) - .55 * t * (1 - t), mix(M, 3.0, t))
    for k in range(7):
        a, b = L((k + .08) / 7), L((k + .92) / 7)
        for o in (1, -1): K.face((('green', 'red', 'cream')[k % 3],), [a, b, (a + b) / 2 - V(0, .27, 0)], (o, 0, 0))
    for k in range(3): K.slat('brown', L(k / 3), L((k + 1) / 3), (0, 1, 0), .012)
    return K, lambda p, n, c: .72 + .28 * step(.1, .7, p[1]) if c in ('brown', 'cream') and abs(p[1]) < .9 else 1

def cablecar_cabin():
    K = Craft(); O = lambda k, y, c=.24: [(x * k * 1.04, y, z * k * 1.14) for x, z in ((1, 1 - c), (1 - c, 1), (-(1 - c), 1), (-1, 1 - c), (-1, -(1 - c)), (-(1 - c), -1), (1 - c, -1), (1, -(1 - c)))]
    # eight-sided shell: sides 0 2 4 6 are the cream corners... rings from the floor up
    R = [O(.82, 0), O(.97, .16), O(1.0, .84), O(.975, .92)]; corner = lambda j: j % 2 == 0
    K.skin(R, [(0, r[0][1], 0) for r in R], lambda i, j: 'cdark' if i == 0 else 'post' if corner(j) or i == 2 else 'cred', 30); K.face(('cdark',), R[0], (0, -1, 0)); K.face(('seat',), O(.95, .165), (0, 1, 0))
    U = [O(.975, .92), O(.945, 2.14)]; K.skin(U, [(0, 1, 0)] * 2, lambda i, j: 'post' if corner(j) else None, 30)
    P = [O(.945, 2.10), O(1.0, 2.14), O(1.026, 2.22), O(.86, 2.37), O(.42, 2.45)]; K.skin(P, [(0, 2.2, 0)] * 2 + [(0, 1.6, 0)] * 3, lambda i, j: 'post' if i == 1 else 'cred', 35); K.face(('cred',), P[-1], (0, 1, 0))
    # glass, one pane a side, in dark frames
    a, b = U
    for j in range(1, 8, 2):
        q = [V(*a[j]), V(*a[(j + 1) % 8]), V(*b[(j + 1) % 8]), V(*b[j])]; m = sum(q) / 4; n = unit(m * (1, 0, 1)); s = unit(q[1] - q[0]); w0, w1 = np.linalg.norm(q[1] - q[0]) / 2, np.linalg.norm(q[2] - q[3]) / 2; at = lambda u, t, o=0: mix((q[0] + q[1]) / 2 + s * u * w0, (q[3] + q[2]) / 2 + s * u * w1, t) + n * o
        K.part = 'glass_1'; K.face(('glass',), [at(-1, 0), at(1, 0), at(1, 1), at(-1, 1)], n); K.part = 'body_1'
        bar = lambda u, t, v, r, o=.006: K.face(('arm',), [at(u, t, o), at(v, t, o), at(v, r, o), at(u, r, o)], n)
        bar(-1, 0, 1, .04); bar(-1, .955, 1, 1); bar(-1, .04, -.955, .955); bar(.955, .04, 1, .955)
        if abs(n[0]) > .5:                                                                                   # double doors on the platform sides
            bar(-.03, .04, .03, .955); bar(-.62, .04, -.57, .955); bar(.57, .04, .62, .955); f = n * 1.047
            for u in (-.595, 0, .595): K.face(('wine',), [f + V(0, y, 0) + s * (u * w0 + d) for y, d in ((.18, -.016), (.18, .016), (.84, .016), (.84, -.016))], n)
            for u in (-.11, .11): K.face(('post',), [at(u - .025, .06, .02), at(u + .025, .06, .02), at(u + .025, .34, .02), at(u - .025, .34, .02)], n)
        else: K.face(('post',), [n * 1.147 + V(x, y, 0) for x, y in ((-.55, .53), (.55, .53), (.55, .60), (-.55, .60))], n)        # cream line on both ends
    for s in (-1, 1): K.cube('seat', (-.78, .13, min(s * .55, s * .98)), (.78, .52, max(s * .55, s * .98)), 'yxX'); K.face(('seat',), [V(x, y, s * z) for x, y, z in ((-.78, .52, .93), (.78, .52, .93), (.78, 1.0, .985), (-.78, 1.0, .985))], (0, 0, -s))
    # hanger: roof bracket, bent arm, grip with two wheels on the rope
    K.cube('arm', (-.16, 2.42, -.26), (.16, 2.52, .26), 'y')
    K.tube(('arm',), [(0, 2.48, 0), (.05, 2.62, 0), (.30, 2.80, 0), (.32, 3.10, 0), (.14, 3.26, 0)], [.085, .07, .065, .065, .07], 4, 60, False)
    K.cube('arm', (.03, 3.16, -.35), (.15, 3.34, .35))
    for z in (-.21, .21):
        c = lambda x, r: [(x, 3.38 + r * cos(2 * pi * k / 6), z + r * sin(2 * pi * k / 6)) for k in range(6)]; K.loft('post', [c(-.07, .12), c(.02, .12)], crease=30)
    return K, lambda p, n, c: 1

def hang_glider():
    K = Craft(); N = 6
    def sail(s, t):
        """s: 0 at the keel, 1 at the wing tip; t: 0 front edge, 1 back edge"""
        a = V(5.2 * s, mix(1.76, 2.03, s), mix(1.95, -1.50, s ** 1.08)); b = V(5.2 * s, mix(1.74, 2.0, s), mix(-.85, -1.95, s ** .75) - .0); p = mix(a, b, t); p[1] += .30 * 4 * t * (1 - t) * (.35 + .65 * (1 - s)) * .28 * (0 if s == 0 else 1); return p
    T = [0, .22, .6, 1]; K.part = 'body_1'
    for side in (1, -1):
        m = V(side, 1, 1)
        for i in range(N):
            for j in range(3):
                q = [sail(i / N, T[j]), sail((i + 1) / N, T[j]), sail((i + 1) / N, T[j + 1]), sail(i / N, T[j + 1])]; K.face(('syel' if j == 0 or i >= N - 1 else 'sred' if i < 4 or j == 1 else 'sred',), [p * m for p in q], (0, 1, 0), 40)
    K.part = 'body_2'; K.tube(('black',), [(0, 1.70, 1.93), (0, 1.69, -1.25)], .035, 4)
    for side in (1, -1):
        m = V(side, 1, 1); K.tube(('black',), [(sail(s, 0) - V(0, .015, 0)) * m for s in (0, .5, .985)], [.045, .04, .025], 4, 60, False)
        K.tube(('black',), [V(0, 1.69, .35), (sail(.62, .02) - V(0, .05, 0)) * m], .032, 4, cap=False)
        for s in (1, 2, 3, 4, 5):                                                                            # battens in the sail
            P = [(sail(s / N, t) + V(0, .014, 0)) * m for t in (.02, .4, 1.0)]
            for a, b in zip(P, P[1:]): K.face(('black',), [a - V(.018, 0, 0), a + V(.018, 0, 0), b + V(.018, 0, 0), b - V(.018, 0, 0)], (0, 1, 0))
        K.tube(('steel',), [(side * .06, 1.69, .22), (side * .62, .04, .12)], .024, 4, cap=False)
        c = V(side * .62, .05, .12)
        for e in (V(0, 1.69, 1.85), V(0, 1.68, -1.2), (sail(.62, .02) - V(0, .06, 0)) * m): K.tube(('steel',), [c, e], .009, 3, cap=False)
    K.tube(('steel',), [(-.66, .03, .12), (.66, .03, .12)], .03, 4)
    return K, lambda p, n, c: 1

def helicopter_on_pad():
    K = Craft(); n = 28; ring = lambda r, y: [(r * sin(2 * pi * k / n), y, r * cos(2 * pi * k / n)) for k in range(n)]
    R = [ring(5.5, 0), ring(5.5, .12), ring(5.36, .185), ring(5.12, .185), ring(4.72, .185)]
    K.skin(R[:3], [(0, 0, 0)] * 3, lambda i, j: 'pad', 25); [K.face(('white' if a == 3 else 'pad',), [R[a][k], R[a][(k + 1) % n], R[a + 1][(k + 1) % n], R[a + 1][k]], (0, 1, 0)) for a in (2, 3) for k in range(n)]; K.face(('pad',), R[4], (0, 1, 0))
    for x0, x1, z0, z1 in ((-2.35, -1.7, -2.9, 2.9), (1.7, 2.35, -2.9, 2.9), (-1.7, 1.7, -.33, .33)): K.face(('white',), [(x0, .20, z0), (x1, .20, z0), (x1, .20, z1), (x0, .20, z1)], (0, 1, 0))
    # one skin from the nose to the end of the tail boom: z, middle height, half width, half height up and down
    Q = [(2.52, 1.52, .10, .08, .08), (2.36, 1.56, .52, .36, .34), (1.85, 1.66, .84, .74, .60), (1.05, 1.74, 1.0, .90, .76), (-.30, 1.76, 1.0, .90, .78), (-1.15, 1.84, .86, .78, .70), (-1.95, 2.05, .42, .40, .38), (-2.6, 2.13, .22, .22, .22), (-5.0, 2.30, .12, .13, .13)]
    A = [rad(a) for a in (90, 52, 22, -8, -34, -66, -114, -146, -172, 158, 128)]                                                                          # starts at the top
    S = [[(w * np.sign(cos(a)) * abs(cos(a)) ** .85, y + (u if sin(a) > 0 else d) * np.sign(sin(a)) * abs(sin(a)) ** .85, z) for a in A] for z, y, w, u, d in Q]
    def col(i, j):
        j = min(j, 10 - j)                                                                                                                                  # both sides alike: 0 top .. 5 belly
        if i <= 2 and j <= 2: return 'sky'
        if i == 3 and j == 1: return 'sky'
        if i in (2, 3, 4, 5, 6, 7) and j == 3: return 'white'
        return 'navy'
    K.skin(S, [(0, q[1], q[0]) for q in Q], col, 45); K.face(('navy',), S[0], (0, 0, 1)); K.face(('navy',), S[-1], (0, 0, -1))
    def bar(P, w):                                                                                                                                          # frame lying on the skin, along points of it
        P = [p + unit(p - V(0, 1.72, p[2] - .001)) * .014 for p in P]
        for a, b in zip(P, P[1:]): K.face(('navy',), [a - V(*w), a + V(*w), b + V(*w), b - V(*w)], (a + b) / 2 - V(0, 1.72, (a + b)[2] / 2), 60)
    for s in (1, -1):
        f = lambda i, js: [V(*S[i][j]) * (s, 1, 1) for j in js]; bar(f(2, (0, 1, 2, 3)), (0, 0, .035)); bar(f(3, (0, 1, 2, 3)), (0, 0, .045))
        K.face(('steel',), [V(s * 1.012, 1.78, z) + V(0, y, 0) for y, z in ((0, .5), (0, .74), (.05, .74), (.05, .5))], (s, 0, 0))
    bar([V(*S[i][0]) for i in (1, 2, 3)], (.035, 0, 0))
    # engine cowl, exhaust, mast
    E = lambda z, w, y: [(-w, y, z), (-w * .7, y + (w * .55), z), (w * .7, y + w * .55, z), (w, y, z)]
    K.skin([E(.75, .22, 2.58), E(.35, .48, 2.60), E(-.85, .46, 2.58), E(-1.75, .20, 2.36)], [(0, 2.2, 0)] * 4, lambda i, j: 'navy', 40, False)
    K.face(('black',), E(.76, .20, 2.60), (0, 0, 1)); K.face(('black',), E(-1.75, .20, 2.36), (0, 0, -1)); K.tube(('black',), [(0, 2.75, 0), (0, 3.09, 0)], [.11, .07], 6, cap=False)
    # tail: swept fin, stabiliser on top, tail rotor on the right
    def slab(col, P, t, ax):
        """thin plate: outline P, half thickness t along ax"""
        d = V(*ax) * t; m = sum(V(*p) for p in P) / len(P); K.face((col,), [V(*p) + d for p in P], d); K.face((col,), [V(*p) - d for p in P], -d)
        for i in range(len(P)): a, b = V(*P[i]), V(*P[(i + 1) % len(P)]); K.face((col,), [a + d, b + d, b - d, a - d], np.cross(b - a, ax) * (1 if np.cross(b - a, ax) @ ((a + b) / 2 - m) > 0 else -1))
    slab('navy', [(0, 2.38, -4.10), (0, 2.92, -4.62), (0, 2.92, -5.05), (0, 2.20, -4.98), (0, 1.75, -5.05), (0, 1.80, -4.85)], .045, (1, 0, 0)); slab('white', [(.70, 2.92, -4.72), (.70, 2.92, -5.05), (-.70, 2.92, -5.05), (-.70, 2.92, -4.72), (0, 2.92, -4.52)], .035, (0, 1, 0))
    K.tube(('steel',), [(.04, 2.32, -4.80), (.20, 2.32, -4.80)], .05, 5)
    for a in (35, 125): u, v = V(0, sin(rad(a)), cos(rad(a))), V(0, cos(rad(a)), -sin(rad(a))); K.slat('black', V(.18, 2.32, -4.80) - u * .5, V(.18, 2.32, -4.80) + u * .5, v, .05)
    # skids with turned-up toes on two arched legs
    for s in (-1, 1):
        K.tube(('steel',), [(s * 1.05, .27, -1.75), (s * 1.05, .27, 1.45), (s * 1.05, .36, 1.85), (s * 1.05, .56, 2.08)], .055, 5, 60)
        for z in (.95, -.95): K.tube(('steel',), [(s * .55, 1.12, z), (s * .92, .88, z), (s * 1.05, .28, z)], .045, 4, 60, False)
    K.part = 'rotor_1'
    for k in range(4):
        a = pi / 2 * k; u, v = V(sin(a), 0, cos(a)), V(cos(a), 0, -sin(a)); at = lambda r, w, y: u * r + v * w + V(0, y, 0)
        for y, o in ((3.118, 1), (3.085, -1)):
            K.face(('black',), [at(.1, -.05, y), at(.1, .05, y), at(.75, .06, y), at(.75, -.06, y)], (0, o, 0)); K.face(('black',), [at(.75, -.10, y), at(.75, .14, y), at(3.8, .14, y), at(3.8, -.10, y)], (0, o, 0)); K.face(('white',), [at(3.8, -.10, y), at(3.8, .14, y), at(4.2, .10, y), at(4.2, -.10, y)], (0, o, 0))
    K('steel').lathe([(.16, 3.07), (.18, 3.10), (.08, 3.135)], 6)
    return K, lambda p, n, c: 1

def paraglider_canopy():
    K = Craft(); G = 12; X, Z = 3.41, 2.6; prof = [(1.0, 2.2), (.955, 2.72), (.74, 3.26), (.42, 3.59), (.10, 3.70)]                                          # gores: seams at the ropes, cloth puffed out between them
    def at(i, k):
        r, y = prof[i]; a = 2 * pi * k / (2 * G); odd = k % 2; f = (.965, 1.05, 1.035, 1.02, 1.0)[i] if odd else 1; h = (.16, .05, .035, .02, 0)[i] if odd else 0; return (X * r * f * cos(a) * cos(0), y + h, Z * r * f * sin(a))
    for i in range(4):
        for k in range(2 * G): K.face(('orange' if ((k // 2) % 2) else 'white',), [at(i, k), at(i, (k + 1) % 24), at(i + 1, (k + 1) % 24), at(i + 1, k)], V(*at(i, k)) + V(*at(i + 1, (k + 1) % 24)) - V(0, 3.4, 0), 40)
    K.part = 'body_2'
    for s in (-1, 1): K.slat('rope', (s * .02, 0, 0), (s * .16, .42, 0), (1, 0, 0), .022)
    for k in range(G):
        p = V(*at(0, 2 * k)); s = 1 if p[0] > 1e-6 or (abs(p[0]) < 1e-6 and p[2] > 0) else -1; a = V(s * .16, .42, 0); t = unit(np.cross(p - a, (0, 1, 0))) * .011; K.face(('rope',), [a - t, a + t, p + t, p - t], (0, 1, 0))
    return K, lambda p, n, c: 1

ALL = dict(boat_festive=boat_festive, cablecar_cabin=cablecar_cabin, hang_glider=hang_glider, helicopter_on_pad=helicopter_on_pad, paraglider_canopy=paraglider_canopy)
if __name__ == '__main__':
    for name in sys.argv[1:] or ALL: K, shade = ALL[name](); K.save(name, shade)
