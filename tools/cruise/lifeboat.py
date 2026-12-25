"""The lifeboat on its davits (#202). python3 tools/cruise/lifeboat.py
A double-ended glass-fibre boat: fixed canopies fore and aft, and between the davits a lid (node `cover`, hinge on the +x side) that swings clear of them.
Same origin, outer size, nodes, pivot and material names as the first one in ship.py. No real boat is copied; how the davits are built is a guess."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *; import service
DIR = 'vehicles'; L = 2.3; LID = .625; WALL = .63; FLOOR = 1.2
class Boat(Svc):
    def tris(s, mat, P, UV, ang=40):                                              # plain colours need no uv: corners can be shared
        super().tris(mat, P, UV if 'c' in MATS[mat] else np.zeros_like(A(UV)), ang)
    def bake(s, **kw):                                                            # lid and boat apart, or the inside stays black when the lid is up
        P, out, rgb = s.parts, {}, []
        for n in list(P):
            s.parts = {n: P[n]}; by = {}
            for k, (U, i, ao) in Model.bake(s, **kw)[n].items():
                b, _, c = k.partition('|'); c = A([float(v) for v in c.split(',')]) if c else np.ones(3); y = U[:, 1]
                if k == 'Orange': ao = np.interp(y, [1.0, 1.25, 1.7, 1.9], [.55, .72, .95, 1])     # big smooth sheets: few corners, so a rope in front of one would leave a stain
                elif k == 'White' and n == 'cover': ao = np.interp(y, [1.86, 2.0], [.8, 1])
                else: ao = np.clip(ao * (1 + np.where(U[:, 4] < 0, .25, .05) * U[:, 4]), .1, 1)
                by.setdefault(b, []).append((U, i, ao[:, None] * c))
            out[n] = {}
            for b, Q in by.items():
                at = np.cumsum([0] + [len(U) for U, _, _ in Q]); col = np.concatenate([c for _, _, c in Q]); rgb.append(np.clip(col, 0, 1)); out[n][b] = (np.concatenate([U for U, _, _ in Q]), np.concatenate([i + a for (_, i, _), a in zip(Q, at)]), col.mean(1))
        s.parts, s.rgb = P, rgb; return out
    def save(s, path, **kw):                                                      # Svc.save writes for a folder one level deeper
        r = Model.save(s, path, '../tex/', **kw); b = bytearray(open(path, 'rb').read()); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); q = iter(s.rgb)
        for h in j['meshes']:
            for p in h['primitives']: a = j['accessors'][p['attributes']['COLOR_0']]; c = next(q); assert a['count'] == len(c); o = 28 + n + j['bufferViews'][a['bufferView']]['byteOffset']; b[o:o + 4 * len(c)] = np.c_[(c * 255).astype(np.uint8), np.full(len(c), 255, np.uint8)].tobytes()
        open(path, 'wb').write(b); return r

beam = lambda t: .72 * max(1 - abs(t) ** 2.7, 0) ** .62 + .02
sheer = lambda t: 1.85 + .22 * t * t
keel = lambda t: 1.0 + .13 * abs(t) ** 4
def hull(t, u, h, k=1.):
    """station t (-1..1), share of the beam u, height h (0 keel, 1 rail); the ends rake in towards the keel"""
    return (beam(t) * u * k, keel(t) + (sheer(t) - keel(t)) * h, L * t * (1 - .15 * (1 - h) ** 1.4 * abs(t) ** 3))
SIDE = [(0, 0), (.50, .07), (.80, .30), (.872, .315), (.932, .62), (.985, .64), (1, 1)]          # two moulded strakes, each a small step
def side_at(h): return float(np.interp(h, [q[1] for q in SIDE], [q[0] for q in SIDE]))
inner = lambda t, y: hull(t, side_at((y - keel(t)) / (sheer(t) - keel(t))), .5)[0] - .035                 # half width inside at height y
high = lambda t: .62 * (1 - abs(t) ** 3.2) + .035
def roof(t, a, k=1.):
    """canopy: a = 0 the -x edge, pi the +x edge"""
    c, s = cs(a), sn(a); return (-beam(t) * .975 * k * np.sign(c) * abs(c) ** .62, sheer(t) + .015 + high(t) * abs(s) ** .8 * k, L * t * (1 - .03 * s * abs(t) ** 6))
ARC = [0, .16, .42, .72, 1.1, pi / 2]; ARC += [pi - a for a in ARC[-2::-1]]

def window(m, t, a, w, h, rows=((1.12, 1), (1.0, 1.024), (.84, 1.006)), inside=None):
    """rounded pane in a raised frame; centre t, a; half sizes w (stations) and h (angle)"""
    ring = lambda q, k: [roof(t + w * x * q, a + h * y * (q if q <= 1 else 1.18), k) for x, y in ((-1, -.55), (-.72, -1), (.72, -1), (1, -.55), (1, .55), (.72, 1), (-.72, 1), (-1, .55))]
    o = A((-1 if a < pi / 2 else 1, .4, 0)); loft(m, 'White|.96,.96,.96', [ring(*r) for r in rows], (0, 0), out=o, ang=30); pane(m, ring(*rows[-1]), o)
    if inside: pane(m, ring(1, inside), -o, 'White|.16,.19,.22')                          # dull from inside: glossy black mirrored the deck lamps
def pane(m, P, out, mat='Black'):
    P = A(P); n = len(P); T = A([(P[0], P[i], P[i + 1]) for i in range(1, n - 1)]); T = T if (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) @ out).sum() > 0 else T[:, ::-1]; m.tris(mat, T, np.zeros((len(T), 3, 2)), 60)

def lifeboat(m):
    T = np.sign(lin(-1, 1, 13)) * np.abs(lin(-1, 1, 13)) ** .82
    # shell, keel and stems
    for s in (-1, 1):
        loft(m, 'Orange', [[(s * x, y, z) for x, y, z in (hull(t, u, h) for u, h in SIDE)] for t in T], (0, 0), close=False, out=(s, -.2, 0), ang=32)
        for t0, t1 in ((-.82, -.70), (-.36, -.22), (.22, .36), (.70, .82)):                    # reflective tape
            q = lambda t, h: (s * (hull(t, side_at(h), h)[0] + .008), *hull(t, 1, h)[1:]); loft(m, 'White', [[q(t, .80), q(t, .88)] for t in (t0, (t0 + t1) / 2, t1)], (0, 0), close=False, out=(s, 0, 0))
        t = lin(-.88, .88, 21); r = [hull(v, 1, .74 - (0, .07, .095, .07)[i % 4]) for i, v in enumerate(t)]; rod(m, 'White|.95,.95,.95', [(s * (x * .99 + .022), y, z) for x, y, z in r], .012, 3, (0, 0), up=(1, 0, 0))     # grab line in loops
    e = [hull(1, 0, h) for h in (1, .6, .25, .07)] + [hull(t, 0, 0) for t in (.8, .5)]; e = e + [(x, y, -z) for x, y, z in e[::-1]]
    rod(m, 'Orange|.72,.72,.72', [(0, y - .012, z) for _, y, z in e], .045, 4, (1, 1), turn=pi / 4)
    # rail with its rubber fender, one ring round the whole boat
    n = 11; t = np.sin(lin(-1, 1, n) * pi / 2) ; E = [(-1, v) for v in t] + [(1, v) for v in t[::-1]]
    F = [(.0, -.045), (.042, -.028), (.042, .028), (.0, .045)]; loop = [[(s * (beam(v) + o), sheer(v) + h, L * v + np.sign(v) * o * .55 * abs(v) ** 8) for s, v in E] for o, h in F]; loft(m, 'Black', loop, (0, 0), ang=50)
    # fixed canopies, orange band, side light, bulkhead with a hatch
    for s in (-1, 1):
        V_ = [.60, .78, .92, 1.0]; loft(m, 'White', [[roof(s * v, a, .965) for a in ARC] for v in V_], (0, 0), close=False, out=(0, 1, 0), ang=60)
        loft(m, 'Orange', [[roof(s * v, a, .98) for a in ARC] for v in (.80, .865)], (0, 0), close=False, out=(0, 1, 0), ang=60)
        w = s * WALL; P = [roof(w, a, .95) for a in ARC]; b = beam(w); g, f = inner(w, 1.6), inner(w, FLOOR); base = [(g, 1.6, L * w), (f, FLOOR, L * w), (-f, FLOOR, L * w), (-g, 1.6, L * w)]; P = [(x, y, L * w) for x, y, _ in P] + base
        loft(m, 'White|.88,.88,.88', [P, [(0, 1.75, L * w)] * len(P)], (0, 0), out=(0, 0, -s), ang=20)
        with m.at(0, 1.98, L * w - s * .003, rot('y', 180 if s > 0 else 0)): frame(m, 'Orange', 0, 0, 0, .44, .40, ((0, 0), (.0, .022), (.03, .022)), 'Orange|.8,.8,.8'); bx(m, 'Iron', .13, 0, .03, .03, .13, .025, 'z')
    # inside: lining, capping, floor boards, thwarts, oars, ration box
    t = lin(-WALL, WALL, 7)
    for s in (-1, 1):
        I = lambda v, k, y: (s * beam(v) * k, y, L * v); loft(m, 'White|.92,.92,.92', [[(s * inner(v, y), y, L * v) for y in (FLOOR, 1.6)] + [I(v, .955, sheer(v) + .02)] for v in t], (0, 0), close=False, out=(-s, 0, 0), ang=60)
        loft(m, 'White', [[I(v, .955, sheer(v) + .02), I(v, 1.0, sheer(v) + .02)] for v in t], (0, 0), close=False, out=(0, 1, 0))
    k = lin(-1.03, 1.03, 5)
    for i, (a, b) in enumerate(zip(k[:-1], k[1:])): loft(m, 'Teak|' + ('.8,.8,.8', '.62,.62,.62')[i % 2], [[(inner(v, FLOOR) * a, FLOOR, L * v), (inner(v, FLOOR) * b, FLOOR, L * v)] for v in lin(-WALL, WALL, 5)], (0, 0), close=False, out=(0, 1, 0), grain='z')
    for z in (-1.14, 1.14):
        b = inner(z / L, 1.56); [bx(m, 'Teak', 0, 1.56, z + q, 2 * b, .035, .125, 'xX') for q in (-.07, .07)]; bx(m, 'White|.8,.8,.8', 0, 1.37, z, .05, .34, .2, 'yY')
    for i, (y, d) in enumerate(((1.70, 1), (1.60, -1))):
        x = lambda z: inner(z / L, 1.62) - .03
        rod(m, 'Teak', [(x(1.0), y, -1.0 * d), (x(.2), y, 0), (x(.75), y, .75 * d)], .018, 5, (1, 0), up=(0, 1, 0), grain='z'); bx(m, 'Teak', x(.98) + .01, y, .98 * d, .016, .10, .48, grain='z')
    for z in (-.35, .55): bx(m, 'Black', inner(z / L, 1.65) - .02, 1.65, z, .05, .22, .035, 'X')
    bx(m, 'Orange', -.1, 1.67, 1.17, .42, .18, .22, 'y'); bx(m, 'White', -.1, 1.67, 1.055, .12, .06, .012, 'Z')
    # rudder and propeller under the stern
    loft(m, 'Black', [[(x, y, z) for x, z in ((-.018, -1.80), (.018, -1.80), (.008, -2.02), (-.008, -2.02))] for y in (1.0, 1.36)], (1, 1))
    for a in (0, 120, 240):
        with m.at(0, 1.12, -1.74, rot('z', a)): loft(m, 'Iron', [[(-.035, .02, .02), (.035, .02, -.02)], [(-.06, .11, .03), (.06, .11, -.03)]], (0, 0), close=False, out=(0, 0, -1)); loft(m, 'Iron', [[(-.035, .02, .02), (.035, .02, -.02)], [(-.06, .11, .03), (.06, .11, -.03)]], (0, 0), close=False, out=(0, 0, 1))
    rod(m, 'Iron', [(0, 1.12, -1.60), (0, 1.12, -1.79)], .024, 5, (0, 1), up=(1, 0, 0))
    # davits: tapered box arm, foot with gussets, winch, sheave, wire, block and hook on a lifting eye
    for z in (-1.7, 1.7):
        path = [(.78, 0, .068), (.78, 1.2, .068), (.78, 2.25, .064), (.75, 2.55, .060), (.65, 2.79, .056), (.48, 2.95, .052), (.28, 3.0, .046), (.02, 3.0, .040)]; R = []
        p = A([q[:2] for q in path]); g = np.gradient(p, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
        for (x, y, r), (dx, dy) in zip(path, g): nx, ny = dy * r, -dx * r; R.append([(x + nx, y + ny, z - .055), (x + nx, y + ny, z + .055), (x - nx, y - ny, z + .055), (x - nx, y - ny, z - .055)])
        loft(m, 'White', R, (0, 1), ang=30); bx(m, 'Iron', .74, .012, z, .22, .024, .34, 'y')
        for d in (-1, 1): loft(m, 'White|.9,.9,.9', [[(.775, .3, z), (.775, .3, z)], [(.775, .024, z - .16), (.775, .024, z + .16)]], (0, 0), close=False, out=(d, 0, 0))                # gusset
        bx(m, 'White|.85,.85,.85', .69, .95, z, .06, .30, .20, 'X'); a = np.arange(8) / 8 * 2 * pi; loft(m, 'Iron', [[(x, .95 + r * sn(q), z + r * cs(q)) for q in a] for x, r in ((.665, .085), (.62, .085))], (0, 1), ang=40)
        loft(m, 'Iron', [[(.06 + .062 * cs(q), 2.965 + .062 * sn(q), z + d) for q in a] for d in (-.06, .06)], (1, 1), ang=40)                                          # sheave
        rod(m, 'Black', [(.64, 1.03, z), (.70, 2.24, z), (.60, 2.70, z), (.46, 2.87, z), (.10, 2.90, z)], .008, 3, (0, 0), up=(0, 0, 1))
        top = roof(z / L, pi / 2, .965)[1]
        for q in (-.03, .03): rod(m, 'Black', [(.0, 2.93, z + q), (0, top + .20, z + q)], .007, 3, (0, 0), up=(1, 0, 0))
        bx(m, 'Orange', 0, top + .165, z, .07, .11, .10); rod(m, 'Iron', [(0, top + .12, z), (0, top + .075, z + .045), (0, top + .03, z + .025), (0, top + .02, z - .03)], .013, 4, (0, 1), up=(1, 0, 0)); bx(m, 'Iron', 0, top + .02, z, .12, .06, .03, 'y')
    # the lid
    with m.part('cover', (.7, 1.9, 0)):
        V_ = lin(-LID, LID, 5); out, inn = [[[roof(v, a, k) for a in ARC] for v in V_] for k in (1.0, .955)]
        loft(m, 'White', out, (0, 0), close=False, out=(0, 1, 0), ang=60); loft(m, 'White|.9,.9,.9', inn, (0, 0), close=False, out=(0, -1, 0), ang=60)
        for i, d in ((0, -1), (-1, 1)): loft(m, 'Black', [out[i], inn[i]], (0, 0), close=False, out=(0, 0, d))
        for j, d in ((0, 1), (-1, 1)): loft(m, 'White', [[o[j] for o in out], [o[j] for o in inn]], (0, 0), close=False, out=(0, -1, 0))
        for v in (-.21, .21):                                                                  # stiffening ribs
            loft(m, 'White|.8,.8,.8', [[roof(v + d, a, k) for a in ARC[1:-1]] for d, k in ((-.028, .957), (-.018, .915), (.018, .915), (.028, .957))], (0, 0), close=False, out=(0, -1, 0), ang=30)
        for a in (.40, pi - .40):
            for v in (-.42, 0, .42): window(m, v, a, .115, .20, inside=.95)
        for z in (-.75, .75): bx(m, 'Iron', -.725, 1.93, z, .03, .11, .06, 'X'); bx(m, 'Iron', .72, 1.93, z, .04, .07, .16, 'x')
        rod(m, 'Iron', [roof(v, .98, k) for v, k in ((-.5, 1.0), (-.48, 1.05), (.48, 1.05), (.5, 1.0))], .014, 4, (0, 0), up=(1, 0, 0))

if __name__ == '__main__':
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8')); m = Boat('lifeboat'); lifeboat(m); p = os.path.join(ROOT, DIR, 'lifeboat.glb')
    tri, size = m.save(p, reach=.45, floor=False, strength=.85)
    print(tri, 'tris', os.path.getsize(p) // 1024, 'KB', size, {k: sum(len(q[0]) for q in v) for n in m.parts.values() for k, v in n.items()})
    I['categories'][DIR]['items']['lifeboat'].update(tris=tri, size=size); json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
