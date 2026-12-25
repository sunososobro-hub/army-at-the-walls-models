"""Dropped luggage: a leather suitcase left standing and one that burst open (#187). python3 tools/cruise/luggage.py [output.glb]
Same origin, outer size, node name and materials (Trunk, Dark, Brass) as the first set in ship.py; the clothes add the ready-made `Linen`.
About 34 stand on the ship at once, so everything stays under 804 triangles. Colours are vertex colours over the shared pictures."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from doors import *
# material#name = the same material with its own colour (linear, times the picture)
TINT = {'Trunk#tan': (1, .86, .72), 'Trunk#cap': (.40, .30, .25), 'Trunk#ox': (.62, .36, .30), 'Trunk#edge': (.34, .22, .18), 'Dark#strap': (1, .85, .75), 'Dark#grip': (.9, .7, .6),
        'Linen#lining': (.72, .55, .36), 'Linen#pocket': (.60, .43, .27), 'Linen#shirt': (.86, .84, .80), 'Linen#green': (.06, .11, .08), 'Linen#wine': (.30, .03, .04), 'Linen#cuff': (.19, .015, .02)}
for k in TINT: MATS[k] = MATS[k.split('#')[0]]
FLOOR = {'Trunk#tan': .72, 'Trunk#cap': .6, 'Trunk#ox': .55, 'Linen#lining': .5, 'Linen#shirt': .6, 'Linen#green': .5, 'Linen#wine': .6}                # least light: few corners on a big face would smear a shadow right across it
SMOOTH = 3.2                                                                             # metres per tile on the leather: this far in, the grain of the trunk picture reads as worn hide, not as planks

class Tinted(Model):
    def bake(s, **kw):
        out = super().bake(**kw); s.col = {}; res = {}
        for n, mats in out.items():
            for k, (U, i, ao) in mats.items():
                ao = np.maximum(ao, FLOOR.get(k, 0)); b = k.split('#')[0]; c = np.tile(A(TINT.get(k, (1, 1, 1))), (len(U), 1)); q = res.setdefault(n, {})
                if b in q: V2, j, a = q[b]; q[b] = (np.concatenate([V2, U]), np.concatenate([j, i + len(V2)]), np.concatenate([a, ao])); s.col[b] = np.concatenate([s.col[b], c])
                else: q[b] = (U, i, ao); s.col[b] = c
        return res
    def save(s, path, **kw):
        out = super().save(path, **kw); b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:])
        for p in J['meshes'][0]['primitives']:
            a = J['accessors'][p['attributes']['COLOR_0']]; o = J['bufferViews'][a['bufferView']]['byteOffset']; c = np.frombuffer(bytes(B), np.uint8, a['count'] * 4, o).reshape(-1, 4).copy(); c[:, :3] = np.round(c[:, :3] * s.col[J['materials'][p['material']]['name']]); B[o:o + c.size] = c.tobytes()
        open(path, 'wb').write(b[:28 + n] + bytes(B)); return out

def skin(m, mat, G, out=None, ang=40, k=None, flip=False):
    """open sheet of points G[row][col], turned towards `out`"""
    G = A(G); Q = np.stack([G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]], 2).reshape(-1, 4, 3); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1])
    if out is not None: flip = (n @ A(out)).sum() < 0
    put(m, mat, Q[:, ::-1] if flip else Q, 'x', k, ang)
def inside(m, mat, P, Q):
    """wall between two loops, facing the middle"""
    c = A(P).mean(0); F = A([[P[i - 1], P[i], Q[i], Q[i - 1]] for i in range(len(P))]); n = np.cross(F[:, 2] - F[:, 0], F[:, 3] - F[:, 1]); w = (n * (c - F.mean(1))).sum(1) < 0; F[w] = F[w][:, ::-1]; put(m, mat, F, 'x', None, 30)
def strap(m, x, w, t, path, mat='Dark#strap'):
    """belt with two edges lying on a path [(y, z, ny, nz) ...]; n = away from the case"""
    G = [[(x + a, y + ny * h, z + nz * h) for a, h in ((-w / 2, 0), (-w / 2, t), (w / 2, t), (w / 2, 0))] for y, z, ny, nz in path]; c = np.mean([p[:2] for p in path], 0)
    G = A(G); Q = np.stack([G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]], 2).reshape(-1, 4, 3); n = np.cross(Q[:, 2] - Q[:, 0], Q[:, 3] - Q[:, 1]); d = np.repeat(A([[0, p[2], p[3]] for p in path[:-1]]) + A([[0, p[2], p[3]] for p in path[1:]]), 3, 0); s = (n[1::3] * d[1::3]).sum()
    put(m, mat, Q if s > 0 else Q[:, ::-1], 'y', None, 25)
def tab(m, mat, x, y, z, w, h, d, b=.003):
    """small plate with sloping sides facing +z"""
    L = lambda i, q: [(x + a * (w / 2 - i), y + c * (h / 2 - i), z + q) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; r = L(b, d); loft(m, mat, [L(0, 0), r], (0, 0), out=(0, 0, 1), ang=20, k=1.5); put(m, mat, [r], k=1.5)
def grip(m, w, rise, r):
    """leather handle standing up from y = 0, thicker in the middle, in two brass seats"""
    rod(m, 'Dark#grip', [(-w, 0, 0), (-w * .86, rise * .75, 0), (-w * .45, rise, 0), (w * .45, rise, 0), (w * .86, rise * .75, 0), (w, 0, 0)], [r * .7, r * .85, r * 1.1, r * 1.1, r * .85, r * .7], 5, (0, 0), up=(0, 0, 1), sq=(1, 1.25))
    for s in (-1, 1):
        with m.at(s * w, 0, 0, rot('x', -90)): tab(m, 'Brass', 0, 0, -.001, .040, .036, .009)

def standing(m, w=.62, h=.42, d=.20):
    a, b, c = w / 2, h / 2, d / 2; R = .045; ch = .010; seam = -.012; st = .003
    ring = lambda i, z: [(x, y, z) for x, y in rloop(a - i, b - i, R - min(i, .01), 3)]
    L = [ring(ch + st, -c), ring(st, -c + ch), ring(st, seam), ring(0, seam), ring(0, c - ch), ring(ch, c)]; loft(m, 'Trunk#tan', L, (1, 1), ang=30, k=SMOOTH)      # the lid laps over the body: a real line all round
    e = .003; F = .088                                                                      # sewn corner pieces, wrapped from the front over the edge to the back
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = lin(0, pi / 2, 3); out = [(a + .001, b - F)] + [(a - R + (R + e) * cs(q), b - R + (R + e) * sn(q)) for q in t] + [(a - F, b + .001)]
            inn = [(a - .012, b - F), (a - .030, b - F * .80), (a - F * .62, b - F * .62), (a - F * .80, b - .030), (a - F, b - .012)]
            G = [[(sx * x, sy * y, z) for x, y in P] for P, z in ((inn, c + .0045), (out, c), (out, -c), (inn, -c - .0045))]
            skin(m, 'Trunk#cap', G, out=None, ang=50, k=SMOOTH, flip=sx * sy > 0)
    r = .7071; T = .007
    for s in (-1, 1):
        strap(m, s * .195, .034, T, [(-b + .002, c, 0, 1), (b, c, r * 1.41, r * 1.41), (b, -c, r * 1.41, -r * 1.41), (-b + .002, -c, 0, -1)])
        tab(m, 'Brass', s * .195, .085, c + T - .002, .052, .044, .008, .006); tab(m, 'Dark#strap', s * .195, .085, c + T + .005, .022, .020, .0025, .001)
        with m.at(s * .118, b, .0, rot('x', -90)): tab(m, 'Brass', 0, 0, -.001, .034, .066, .010, .004)
    with m.at(0, b, .022): grip(m, .068, .046, .0105)

def burst(m, w=.525, d=.325):
    a, c = w / 2, d / 2; H = .10; R = .035; N = 2; ring = lambda i, y: [(x, y, z) for x, z in rloop(a - i, c - i, R - i, N)]
    loft(m, 'Trunk#ox', [ring(.004, 0), ring(0, H)], (0, 0), ang=30, k=SMOOTH); loft(m, 'Trunk#edge', [ring(0, H), ring(.012, H)], (0, 0), out=(0, 1, 0), k=SMOOTH); inside(m, 'Linen#lining', ring(.012, H), ring(.014, .035))
    # lid: hangs open on the back edge, leaning away
    D = .068
    with m.at(0, H, -c, rot('x', -99)):                                                    # in here +z runs from the hinge to the front edge of the lid, +y is its outside
        lr = lambda i, y: [(x, y, z + c) for x, z in rloop(a - i, c - i, R - i, N)]
        loft(m, 'Trunk#ox', [lr(0, 0), lr(0, D - .010), lr(.010, D)], (0, 1), ang=30, k=SMOOTH); loft(m, 'Trunk#edge', [lr(0, 0), lr(.012, 0)], (0, 0), out=(0, -1, 0), k=SMOOTH)
        P = lr(.014, D - .014); inside(m, 'Linen#lining', lr(.012, 0), P); n = len(P)
        put(m, 'Linen#lining', [[P[7], P[4], P[3], P[0]], [P[7], P[6], P[5], P[4]], [P[0], P[3], P[2], P[1]]])
        g = lin(-a + .02, a - .02, 8); y0 = D - .016; skin(m, 'Linen#pocket', [[(x, y0, .045) for x in g], [(x, y0 - .024 - .008 * (i % 2), .10) for i, x in enumerate(g)], [(x, y0 - .012 - .010 * (i % 2), .172) for i, x in enumerate(g)]], out=(0, -1, 0), ang=70)      # gathered pocket
        for s in (-1, 1): strap(m, s * .17, .030, .005, [(D * .2, 2 * c, 0, 1), (D, 2 * c, .8, .8), (D, .0, .8, -.8)])
    for s in (-1, 1): strap(m, s * .17, .030, .005, [(H, c, 0, 1), (0, c, 0, 1)]); tab(m, 'Brass', s * .105, H - .022, c - .001, .032, .040, .009, .004)
    with m.at(0, .046, c, rot('x', 90)): grip(m, .060, .040, .0100)
    # clothes
    r = np.random.default_rng(5)
    def heap(mat, x0, x1, top, nx, nz, seed, tilt=0):
        r = np.random.default_rng(seed); G = []
        for j, z in enumerate(lin(-c + .016, c - .016, nz)):
            row = []
            for i, x in enumerate(lin(x0, x1, nx)):
                e = (i in (0, nx - 1)) + (j in (0, nz - 1)); y = top + tilt * (x - x0) + r.uniform(-.016, .016) + .016 * sn(j * 2.1 + i); y = y if e == 0 else H - .022 - .02 * (e > 1); row.append((x + (0 if e else r.uniform(-.012, .012)) - np.sign(x) * .022 * (e > 1 and abs(x) > .1), y, z - np.sign(z) * .010 * (e > 1)))
            G.append(row)
        skin(m, mat, G, out=(0, 1, 0), ang=50, k=.5)
    heap('Linen#shirt', -a + .016, .06, H + .032, 5, 5, 3); heap('Linen#green', -.01, a - .016, H + .040, 5, 5, 11)
    # a wine-red scarf thrown over the front edge
    path = [(-.02, H + .052, -.07, .055), (-.055, H + .058, .03, .052), (-.085, H + .040, .115, .050), (-.100, H + .018, c + .010, .048), (-.108, .060, c + .040, .046), (-.114, .030, c + .062, .044), (-.150, .026, c + .105, .040)]
    G = []
    for i, (x, y, z, q) in enumerate(path):
        p = A(path)[:, :3]; t = np.gradient(p, axis=0)[i]; t /= np.linalg.norm(t); u = np.cross(t, V(0, 1, 0) if i < 4 else V(0, .5, 1)); u /= np.linalg.norm(u); nrm = np.cross(u, t); th = .016
        G.append([V(x, y, z) + u * q * k + nrm * h * th for k, h in ((-1, -.7), (-.62, .75), (0, .35 + .5 * (i % 2)), (.62, .8), (1, -.7))])
    skin(m, 'Linen#wine', G[:6], out=(0, 1, .4), ang=60, k=.4); skin(m, 'Linen#cuff', G[5:], out=(0, 1, 0), ang=60, k=.4)

def dropped_luggage(m):
    with m.at(-.25, .21, 0, rot('y', 20)): standing(m)
    with m.at(*BURST, rot('y', -35)): burst(m)
BURST = (.352, .002, .145)

if __name__ == '__main__':
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'props/dropped_luggage.glb'); m = Tinted('dropped_luggage'); dropped_luggage(m); tri, size = m.save(p); print(tri, size, os.path.getsize(p))
    if len(sys.argv) == 1:
        idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); I['categories']['props']['items']['dropped_luggage'].update(tris=tri, size=size, note='兩個皮箱：一個立著，一個摔開、衣服掉出來'); json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
