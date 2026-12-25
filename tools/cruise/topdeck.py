"""Swimming pool, hot tub, water slide, helipad and funnel of the top deck (#230).
python3 tools/cruise/topdeck.py [name ...]      python3 tools/cruise/topdeck.py textures   (repaints pool_c, water_n and helipad_paint)
Same origin, outer size, node name and old material names as the first set in ship.py; `Name|r,g,b` paints with vertex colour, see service.py.
The basins are really hollow now: a tiled floor that glows (Pool), and a clear, rippled sheet of water above it (PoolWater)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from service import *
import service, zlib
S.clear(); DIR = 'interiors/deck'; TEX = os.path.join(ROOT, 'tex')
MATS['Pool'] = dict(c='pool_c', et='pool_c', r=.35, m=2.4, col=(.30, .75, .80), em=(.10, .42, .47))
MATS['PoolWater'] = dict(n='water_n', col=(.10, .42, .46), a=.26, r=.04, m=2.2)
MATS['HelipadPaint'] = dict(c='helipad_paint', r=.75, m=9.0, a=1)
ring = lambda r, y, n, a0=0: [(r * sn(t), y, r * cs(t)) for t in a0 + np.arange(n) / n * 2 * pi]

class Deck(Svc):
    def bake(s, **kw):
        out = super().bake(**kw); q = iter(s.rgb); k = {'funnel': .12}.get(s.name, 1); L = []
        for mats in out.values():
            for b in mats: c = next(q); hi = c.max(1, keepdims=True); L.append(c * (k + (1 - k) / np.maximum(hi, .05) * np.minimum(1, .55 + hi * .5)) if b == 'White' else c)                 # painted plate has few corners: the shade of a strap must not smudge a whole sheet
        s.rgb = [np.clip(c, 0, 1) for c in L]; return out
    def save(s, path, **kw):
        """the paint of the helipad is a png with holes"""
        r = super().save(path, **kw); b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n])
        if not any('helipad_paint' in i['uri'] for i in j.get('images', [])): return r
        for i in j['images']: i['uri'] = i['uri'].replace('helipad_paint.jpg', 'helipad_paint.png')
        js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); rest = b[20 + n:]
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(js) + len(rest)) + struct.pack('<I4s', len(js), b'JSON') + js + rest); return r

def band(m, mat, rows, close=True, out=(0, 1, 0), ang=40, u=None, k=None):
    """skin over loops of equal length with the uv running along the loop; `u` = one uv value per row across it"""
    R = A(rows); k = k or MATS[mat].get('m', 1); C = np.concatenate([R, R[:, :1]], 1) if close else R
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C.mean(0), axis=0), axis=1))] / k; w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=2).mean(1))] / k if u is None else A(u)
    uv = np.stack([np.stack([np.full(len(s), q), s], 1) for q in w]); q = np.stack([C[:-1, :-1], C[:-1, 1:], C[1:, 1:], C[1:, :-1]], 2).reshape(-1, 4, 3); t = np.stack([uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1]], 2).reshape(-1, 4, 2)
    n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); o = A(out) if not callable(out) else np.stack([out(p) for p in q.mean(1)]); bad = (n * o).sum(1) < 0; q[bad], t[bad] = q[bad][:, ::-1], t[bad][:, ::-1]; m.quads(mat, q, t, ang)
away = lambda p: A([p[0], 0, p[2]]); inward = lambda p: -A([p[0], 0, p[2]])
def sheet_(m, mat, loop, y, c=None):
    """flat floor facing up, uv = metres"""
    k = MATS[mat].get('m', 1); P = [(x, y, z) for x, z in loop]; n = len(P); T = []
    for i in range(n):
        t = [(0, y, 0), P[i], P[(i + 1) % n]]; T.append(t if np.cross(A(t[1]) - A(t[0]), A(t[2]) - A(t[0]))[1] > 0 else [t[0], t[2], t[1]])
    m.tris(mat, T, [[(p[0] / k, p[2] / k) for p in t] for t in T], 60)
def lampglass(m, x, y, z, a, r, rim='Steel'):
    """round lamp in a wall, facing the direction a (degrees round y)"""
    with turn(m, x, y, z, a): dome(m, rim, 0, 0, 0, r, .012, 8, rows=((1, 0), (0, 1)), ang=30); dome(m, 'Lamp', 0, 0, .013, r * .78, .008, 8, rows=((1, 0), (0, 1)), ang=80)

# ---------- pool
@shape(reach=1.2)
def swimming_pool(m, lite=0):
    w = 5.55; n = 5; L = lambda k, y, r: [(x, y, z) for x, z in rloop(k, k, r, n)]; R = .9
    # carcase: three boards one above the other, a shadow gap and the strip of light under them
    band(m, 'Teak|.30,.28,.26', [L(w - .05, 0, R - .05), L(w - .05, .12, R - .05)], out=away); band(m, 'Lamp', [L(w - .03, .035, R), L(w + .012, .05, R), L(w + .012, .095, R), L(w - .03, .11, R)], out=away)
    for i, (a, b, t) in enumerate(((.115, .235, '.86,.82,.80'), (.245, .355, '1,1,1'), (.365, .455, '.90,.87,.84'))): band(m, 'Teak|' + t, [L(w - .012, a - .006, R), L(w, a, R), L(w, b, R), L(w - .012, b + .006, R)], out=away, u=[.01 + .25 * i, .02 + .25 * i, .115 + .25 * i, .12 + .25 * i], k=1.8)
    # deck round the basin: seven margin planks that follow the corner, black caulking between them
    O, I_ = w, 4.80; band(m, 'Teak|.10,.09,.09', [L(O - .03, .487, R), L(I_, .487, .45)])
    e = lin(O + .0, I_ + .01, 7)
    for i in range(6):
        a, b = e[i] - .006, e[i + 1] + .006; r = lambda q: .45 + (R - .45) * (q - I_) / (O - I_); u = (PL[i][0] + .004, PL[i][1] - .004); tone = (1, .90, .97, .86, .95, .92)[i]; t = f'Teak|{tone},{tone * .98},{tone * .96}'
        rows = [L(a, .497, r(a)), L(b, .497, r(b))]
        if i == 0: rows = [L(O + .012, .455, R), L(O + .016, .480, R), L(O, .497, R)] + rows[1:]; band(m, t, rows, out=lambda p: away(p) + A([0, 12, 0]), u=[u[0], u[0] + .01, u[0] + .02, u[1]], k=1.9 + .1 * i, ang=50)
        else: band(m, t, rows, u=u, k=1.9 + .13 * i)
    # stone coping with a round nose, tiled wall with the blue water line
    c = [(I_ + .002, .470), (I_, .500), (4.64, .503), (4.575, .494), (4.555, .470), (4.565, .445), (4.595, .432)]
    band(m, 'White|1,1,1', [L(k, y, .45) for k, y in c], out=lambda p: inward(p) * .4 + A([0, 1 if p[1] > .47 else -.2, 0]) * 3, ang=60)
    W = 4.597; band(m, 'Tile|.10,.24,.42', [L(W, .30, .42), L(W, .436, .42)], out=inward); band(m, 'Tile|1,1,1', [L(W - .002, .268, .42), L(W - .002, .30, .42)], out=inward); band(m, 'Pool', [L(W, .03, .42), L(W, .27, .42)], out=inward)
    sheet_(m, 'Pool', rloop(W, W, .42, n), .03)
    # mosaic: a compass rose in the middle, a double line round it
    y = .042; N_ = 'Tile|.07,.17,.34'; G = 'Tile|.95,.70,.25'; H_ = 'Tile|1,1,1'
    for r0, r1, q in ((1.98, 2.12, N_), (1.86, 1.92, G)): band(m, q, [ring(r0, y, 32), ring(r1, y, 32)])
    for j, (l, s_, off) in enumerate(((1.05, .20, pi / 4), (1.70, .30, 0))):
        for i in range(4):
            a = i * pi / 2 + off; tip = (l * sn(a), y + .006 * j, l * cs(a)); 
            for sg in (-1, 1): b = a + sg * pi / 4; side = (s_ * sn(b), y + .006 * j, s_ * cs(b)); t = [(0, y + .006 * j, 0), tip, side]; t = t if sg > 0 else [t[0], t[2], t[1]]; m.tris(N_ if sg > 0 else (H_ if j else G), [t], [[(p[0] / .6, p[2] / .6) for p in t]], 10)
    for k in (3.55, 3.75): band(m, N_, [[(x, y, z) for x, z in rloop(k, k, .3, 3)], [(x, y, z) for x, z in rloop(k + .09, k + .09, .33, 3)]])
    # lamps under water
    for a in range(4):
        for x in (-2.6, 0, 2.6): lampglass(m, *((rot('y', 90 * a) @ V(x, .165, -W + .002))), 90 * a, .085)
    sheet_(m, 'PoolWater', rloop(W, W, .42, n), .375)
    # ladders
    for x, s in ((-3, 1), (3, -1)):
        z = lambda q: s * (w - .5 - q)
        for q in (-.28, .28):
            rod(m, 'Steel', [(x + q, .497, z(.0)), (x + q, 1.12, z(.03)), (x + q, 1.29, z(.10)), (x + q, 1.355, z(.24)), (x + q, 1.30, z(.39)), (x + q, 1.14, z(.47)), (x + q, .50, z(.505)), (x + q, .09, z(.53))], .023, 7, (0, 1), up=(1, 0, 0)); m.lathe('Steel', [(.060, .497), (.055, .512), (.026, .518)], 9, x + q, 0, z(0), ang=40)
        for y_, o in ((.46, .51), (.27, .52), (.12, .528)): bx(m, 'Steel', x, y_, z(o + .012), .56, .022, .085, 'xX', 'x')

# ---------- hot tub
@shape(reach=1.)
def hot_tub(m, lite=0):
    n = 30; g = .011; P = []
    for i in range(n): a = 2 * pi * i / n; d = 2 * pi / n; P += [(1.462, a), (1.492, a + g), (1.492, a + d - g)]
    prof = [(0, -.012), (.10, .002), (.34, .008), (.60, .002), (.66, 0)]; 
    for i in range(n):                                                                                       # staves, each cut from its own plank
        q = P[3 * i:3 * i + 3] + [P[(3 * i + 3) % (3 * n)]]; q[3] = (q[3][0], 2 * pi * (i + 1) / n); u0, u1 = PL[(i * 5 + i // 6) % 6]; t = 1 - .26 * ((i * 7) % 5) / 4; v = (i * 37 % 11) / 11
        R = [[((r + o) * sn(a), y, (r + o) * cs(a)) for r, a in q] for y, o in prof[::2] if 1]; U = [[(u0 + (u1 - u0) * f, v + y / 1.4) for f in (0, .06, .94, 1)] for y, o in prof[::2]]; m.grid(f'Teak|{t:.2f},{t * .97:.2f},{t * .94:.2f}', R, uv=A(U), ang=25)
    for y in (.080, .36, .565): m.lathe('Brass', [(1.496, y - .026), (1.514, y - .022), (1.514, y + .022), (1.496, y + .026)], 30, ang=30)
    for y in (.080, .36, .565):
        with turn(m, 0, 0, 0, 24): bx(m, 'Brass', 0, y, 1.514, .10, .034, .012, 'z'); [bolt(m, 'Brass', x, y, 1.520, .010, .008, 5) for x in (-.03, .03)]
    # rim: sixteen boards with open joints
    k = 16; d = 2 * pi / k
    m.lathe('Teak|.10,.09,.08', [(1.49, .662), (1.17, .662)], 32)
    for i in range(k):
        T = lin(i * d + .0045, (i + 1) * d - .0045, 3); pr = [(1.468, .655), (1.500, .662), (1.505, .686), (1.488, .700), (1.170, .700), (1.146, .690), (1.142, .660)]; u0, u1 = PL[(i * 5) % 6]; t = 1 - .20 * (i * 3 % 4) / 3
        U = [u1, u1 - .01, u1 - .02, u1 - .03, u0 + .02, u0 + .01, u0]; m.grid(f'Teak|{t:.2f},{t * .97:.2f},{t * .94:.2f}', [[(r * sn(a), y, r * cs(a)) for a in T] for r, y in pr], uv=A([[(q, i * .31 + a) for a in T] for q in U]), ang=35)
    # inside: tiled wall with a blue line, a bench all round, the well for the feet
    q = 24; m.lathe('Tile|.10,.24,.42', [(1.155, .665), (1.155, .585)], q); m.lathe('Pool', [(1.155, .585), (1.155, .33)], q)
    m.lathe('Pool', [(1.155, .33), (.70, .315), (.67, .295)], q, ang=50); m.lathe('Pool', [(.67, .295), (.66, .05)], q); sheet_(m, 'Pool', [(x, z) for x, _, z in ring(.665, 0, 14)], .05)
    m.lathe('Tile|.10,.24,.42', [(.735, .3205), (.695, .3195)], q)
    for i in range(8):                                                                                       # jets in the back rest, lamps in the riser
        a = 45 * i + 22.5; r = 1.150 * cs(pi / q) - .002; p = rot('y', a) @ V(0, .455, -r); 
        with turn(m, *p, a): dome(m, 'Brass', 0, 0, 0, .042, .014, 9, rows=((1, 0), (.8, 1), (.45, .2)), ang=40); dome(m, 'Black', 0, 0, .001, .020, .002, 6, rows=((1, 0), (0, 1)))
        if i % 2: p = rot('y', a) @ V(0, .19, -.655); lampglass(m, *p, a, .055, 'Brass')
    m.lathe('PoolWater', [(1.153, .575), (0, .578)], 20)
    r = np.random.default_rng(4)                                                                             # froth where the jets come up
    for i in range(8):
        a = np.radians(45 * i + 22.5)
        for j in range(7): f = r.normal(0, .15); d_ = 1.02 - abs(r.normal(0, .17)); b = a + f; s = r.uniform(.012, .034); e = np.arange(5) / 5 * 2 * pi + r.uniform(0, 6); C = A([d_ * sn(b), .578, d_ * cs(b)]); rim = [C + (s * cs(t), 0, s * sn(t)) for t in e]; m.tris('Foam', [(rim[(z + 1) % 5], rim[z], C + (0, s * .32, 0)) for z in range(5)], np.zeros((5, 3, 2)), 100)
    # two steps between stringers
    for i in range(2):
        y, z = .24 + .2 * i, 1.75 - .25 * i
        for j in (-1, 1): bx(m, f'Teak|{(1, .9)[i]},{(.98, .87)[i]},{(.95, .84)[i]}', 0, y - .018, z + j * .0755, .96, .036, .143, 'z' if j < 0 and i else '', 'x')
        bx(m, 'Teak|.72,.68,.64', 0, y - .125, z + .120, .92, .165, .02, 'yYxXz', 'x'); [bx(m, 'Brass', x, y + .0012, z + .118, .40, .005, .022, 'y', 'x') for x in (-.22, .22)]
    for s in (-1, 1): bx(m, 'Teak|.84,.80,.76', s * .480, .102, 1.745, .040, .204, .290, 'yY', 'y'); bx(m, 'Teak|.84,.80,.76', s * .480, .202, 1.50, .040, .404, .280, 'yYz', 'y')

# ---------- water slide
@shape(reach=2.)
def water_slide(m, lite=0):
    T2 = 2 * pi; pitch = 3.12; r = .62; C = 'White'
    def mid(t):
        """centre line; t = turns from the top, below zero = entry from the platform"""
        if t < 0: f = 1 + t / .20; f = np.clip(f, 0, 1); q = f * f * (3 - 2 * f); R = 1.52 + .98 * q; y = 9.62 - .62 * f ** 1.6
        else: R = 2.5; y = 9 - pitch * t
        if t > 2.0: f = (t - 2.0) / .62; y = 9 - pitch * 2.0 - (9 - pitch * 2.0 - .86) * (1 - (1 - min(f, 1)) ** 1.55) if f < 1 else .86
        return A([R * cs(t * T2), y, R * sn(t * T2)])
    def basis(t): d = mid(t + .004) - mid(t - .004); d /= np.linalg.norm(d); o = np.cross(d, V(0, 1, 0)); o /= np.linalg.norm(o); return mid(t), d, o, np.cross(o, d)       # o = away from the column or towards it, u = up
    def sect(t, a, q=r): p, _, o, u = basis(t); return p + q * (np.outer(cs(a), o) + np.outer(sn(a), u))
    al = np.arange(14) / 14 * T2; ts = np.r_[lin(-.20, 0, 8)[:-1], lin(0, 1.96, 52)]
    m.grid('Slide', [sect(t, al) for t in ts], True, ang=80, flip=True)
    # the last part is an open channel that runs out flat, with water in it and a closed end
    tail = lin(1.96, 2.68, 20); a = lin(pi * .98, T2 + .02 * pi, 9); lip = lambda t, s: sect(t, A([pi if s < 0 else 0]), r)[0]
    m.grid('Slide', [sect(t, a) for t in tail], ang=80, flip=True)
    for s in (-1, 1): rod(m, 'Slide|.85,.95,.95', [lip(t, s) for t in tail], .040, 5, (1, 1), up=(0, 1, 0))
    wy = -.40; ww = np.sqrt(r * r - wy * wy) - .004; F = []
    for t in tail: p, d, o, u = basis(t); F.append([p + o * x + u * wy for x in (-ww, 0, ww)])
    band(m, 'PoolWater', np.array(F).transpose(1, 0, 2), close=False)
    p, d, o, u = basis(tail[-1]); rim = sect(tail[-1], a); m.tris('Slide', [(rim[i], rim[i + 1], p + .02 * d) for i in range(8)], np.zeros((8, 3, 2)), 60)
    # flanges
    def flange(t, w=.060, q=.034, bolts=0):
        p, d, o, u = basis(t); L = lambda rr, z: [p + d * z + rr * (cs(b) * o + sn(b) * u) for b in al]; R = [L(r, -q), L(r + w, -q), L(r + w, q), L(r, q)]; m.grid(C, R, True, ang=30, flip=True)
        for i in range(bolts): b = T2 * i / bolts; c = p + (r + w * .5) * (cs(b) * o + sn(b) * u); rod(m, 'Brass', [c - d * (q + .018), c + d * (q + .018)], .013, 4, up=u)
    J = [.20, .53, .86, 1.19, 1.52, 1.85]; [flange(t) for t in J]; flange(-.198, .075, .030); flange(1.96, .070, .040)
    # column: base plate with ribs, collars, a brass ball on top
    m.lathe(C, [(.62, 0), (.62, .035), (.58, .05), (.30, .05), (.28, .09), (.28, 9.95), (.24, 10.0), (0, 10.0)], 14, ang=35); m.lathe('Brass', [(.06, 9.99), (.05, 10.03), (.075, 10.07), (.06, 10.12), (0, 10.14)], 8, ang=70)
    for i in range(6):
        b = T2 * i / 6; q = lambda x, y, z: (x * cs(b) - z * sn(b), y, x * sn(b) + z * cs(b)); [m.tris(C, [[q(.27, .05, z), q(.56, .05, z), q(.27, .46, z)][::s]], np.zeros((1, 3, 2)), 10) for z, s in ((.012, 1), (-.012, -1))]; m.quads(C, [[q(.56, .05, -.012), q(.56, .05, .012), q(.27, .46, .012), q(.27, .46, -.012)][::-1]], np.zeros((1, 4, 2)), 10)
        c = q(.50, 0, .16); m.lathe('Brass', [(.03, .05), (.03, .08), (0, .085)], 5, c[0], 0, c[2], ang=30)
    # brackets: an arm under every joint, a strut below it, a saddle
    for t in J + [2.18, 2.42, 2.66]:
        p, d, o, u = basis(t); e = V(cs(t * T2), 0, sn(t * T2)); low = p[1] - r - .05
        if t < 2.2:
            rod(m, C, [e * .27 + V(0, low, 0), e * 2.62 + V(0, low, 0)], .055, 6, (0, 1), up=(0, 1, 0)); rod(m, C, [e * .27 + V(0, low - .75, 0), e * 1.55 + V(0, low - .03, 0)], .036, 5, (0, 0), up=(0, 1, 0)); m.lathe(C, [(.281, low - .09), (.325, low - .08), (.325, low + .08), (.281, low + .09)], 12, ang=30)
        else:                                                                                                # the run-out stands on its own legs
            for x in (-.42, .42): q = e * (2.5 + x); top = p[1] - np.sqrt(r * r - x * x) - .01; rod(m, C, [q + V(0, .0, 0), q + V(0, top, 0)], .042, 6, (0, 0), up=(1, 0, .3)); m.lathe(C, [(.10, 0), (.10, .02), (.045, .03)], 7, q[0], 0, q[2], ang=30)
        S_ = [sect(t, lin(pi * 1.22, pi * 1.78, 5), r + z) for z in (.004, .035)]; b = [S_[1] - d * .07, S_[1] + d * .07]; m.grid(C, b, ang=60, flip=np.cross(b[0][1] - b[0][0], b[1][0] - b[0][0]) @ -u < 0)
    # winding stair inside the coil, same pitch, so every arm passes under a tread
    n = 14; tot = int(round(9.12 / (pitch / n))); h = 9.12 / tot; st = lambda i: (-.045 + i / n) * T2; rr = 1.20
    for i in range(1, tot):
        y = 9.12 - i * h; a0, a1 = st(i) - .02, st(i + 1) + .05; f = lambda q, b, yy: (q * cs(b), yy, q * sn(b)); G = [(.27, a0), (rr, a0), (rr, a1), (.27, a1)]
        top = [f(q, b, y) for q, b in G]; bot = [f(q, b, y - .035) for q, b in G]; m.quads(C + '|.92,.95,.95', [top[::-1], bot] + [[top[k], top[(k + 1) % 4], bot[(k + 1) % 4], bot[k]] for k in (0, 1, 2)], np.zeros((5, 4, 2)), 10)
        if i % 2: b = (a0 + a1) / 2; rod(m, 'Brass', [f(rr - .03, b, y), f(rr - .03, b, y + .92)], .013, 4, (0, 0), up=(1, 0, .2))
    H_ = [((rr - .03) * cs(st(i + .5)), 9.12 - i * h + .93, (rr - .03) * sn(st(i + .5))) for i in lin(.2, tot - .7, 48)]; rod(m, 'Brass', H_, .024, 5, up=(0, 1, 0))
    # platform: a sector of a ring beside the mouth of the slide, deck edge in white, brass rail
    def sector(a0, a1, R0, R1, k):
        t = lin(a0, a1, k); f = lambda q, y: [(q * cs(b), y, q * sn(b)) for b in t]; band(m, C + '|.92,.95,.95', [f(R0, 9.12), f(R1, 9.12)], close=False); band(m, C, [f(R0, 9.03), f(R1, 9.03)], close=False, out=(0, -1, 0)); band(m, C, [f(R1, 9.03), f(R1 + .02, 9.06), f(R1 + .02, 9.12), f(R1, 9.135)], close=False, out=away)
        for b, sg in ((a0, 1), (a1, -1)): e = V(cs(b), 0, sn(b)); w_ = V(sn(b), 0, -cs(b)) * sg; Q = [e * R0 + V(0, 9.03, 0), e * R1 + V(0, 9.03, 0), e * R1 + V(0, 9.12, 0), e * R0 + V(0, 9.12, 0)]; Q = Q if np.cross(Q[1] - Q[0], Q[2] - Q[0]) @ w_ > 0 else Q[::-1]; m.quads(C, [Q], np.zeros((1, 4, 2)), 10)
    a0, a1, a2 = -.47 * T2, -.195 * T2, -.045 * T2; R1 = 1.95; sector(a0, a1, .27, R1, 9); sector(a1, a2, .27, 1.0, 5)
    for b in lin(a0 + .05, a1 - .30, 5): rod(m, C, [(.27 * cs(b), 8.35, .27 * sn(b)), (1.7 * cs(b), 9.03, 1.7 * sn(b))], .035, 5, (0, 0), up=(0, 1, 0)) if b in lin(a0 + .05, a1 - .30, 5)[::2] else None
    pol = lambda q, b, y: (q * cs(b), y, q * sn(b)); E = R1 - .05
    path = [pol(q, a0 + .04, 0) for q in (.32, 1.1)] + [pol(E, b, 0) for b in lin(a0 + .04, a1 - .02, 8)]
    for y in (.52, .97): rod(m, 'Brass', [(p[0], 9.12 + y, p[2]) for p in path], .022 if y > .9 else .014, 5, up=(0, 1, 0))
    for p in path[1:]: rod(m, 'Brass', [(p[0], 9.12, p[2]), (p[0], 10.09, p[2])], .017, 5, (0, 0), up=(1, 0, .2))
    lo = [pol(.97, b, 0) for b in lin(a1 + .10, a2, 4)]; rod(m, 'Brass', [(p[0], 10.05, p[2]) for p in lo], .022, 5, up=(0, 1, 0)); [rod(m, 'Brass', [(p[0], 9.12, p[2]), (p[0], 10.05, p[2])], .016, 5, (0, 0), up=(1, 0, .2)) for p in lo]

# ---------- helipad
@shape(floor=False)
def helipad(m, lite=0):
    w = 4.5; m.quads('HelipadPaint', [[(-w, .012, w), (w, .012, w), (w, .012, -w), (-w, .012, -w)]], [[(0, 1), (1, 1), (1, 0), (0, 0)]], 10)                         # v is turned over on saving
    for i in range(16):
        a = 2 * pi * i / 16; x, z = 4.47 * cs(a), 4.47 * sn(a); m.lathe('White', [(.088, -.03), (.082, .030)], 7, x, 0, z, ang=40); m.lathe('Yellow', [(.082, .030), (.044, .046)], 7, x, 0, z, ang=40); m.lathe('Lamp', [(.046, .044), (.038, .092), (0, .110)], 7, x, 0, z, ang=80)

# ---------- funnel
@shape(reach=3.)
def funnel(m, lite=0):
    n = 28; f = lambda y: -.16 * y; al = np.arange(n) / n * 2 * pi; at = lambda k, y, a, o=0: np.stack([(3.0 * k + o) * sn(a), np.full_like(a, y), (4.2 * k + o) * cs(a) + f(y)], 1); L = lambda k, y, o=0: at(k, y, al, o)
    K = lambda y: float(np.interp(y, [0, .5, 1, 6, 9.6, 12.6], [1, .998, .970, .930, .900, .880]))
    g = lambda mat, rows, **kw: m.grid(mat, rows, True, **kw)
    g('White', [L(1, 0), L(1, .22), L(K(.32), .32), L(K(2.4), 2.4), L(K(4.85), 4.85)], ang=35)
    g('Navy', [L(K(4.95) + .003, 4.95), L(K(6.4) + .003, 6.4)]); g('White', [L(K(6.5), 6.5), L(K(9.55), 9.55)]); g('White|.93,.92,.90', [L(K(10.3), 10.3), L(K(11.6), 11.6)]); g('White|.62,.59,.56', [L(K(11.6), 11.6), L(K(12.55), 12.55)])
    for y in (4.90, 6.45): g('Brass', [L(K(y), y - .08), L(K(y), y, .06), L(K(y), y + .08)], ang=70)
    g('Brass', [L(.900, 9.52), L(.945, 9.74), L(.950, 10.10), L(.895, 10.32)], ang=60); g('Brass', [L(.878, 12.5), L(.925, 12.74), L(.92, 13.0), L(.85, 13.0)], ang=40); g('Dark|.55,.53,.50', [L(.85, 13.0), L(.80, 12.25)]); c = V(0, 12.25, f(12.25)); r_ = L(.80, 12.25); m.tris('Dark|.35,.33,.32', [(c, r_[i], r_[(i + 1) % n]) for i in range(n)], np.random.default_rng(1).random((n, 3, 2)) * .5, 60)
    # plating: butt straps, staggered from course to course, and two lap seams
    sh = 'White|.80,.79,.77'
    def strap(a, y0, y1, w=.055, o=.016):
        q = [[at(K(y), y, A([a + d]), z)[0] for d, z in ((-w / 3.4, 0), (0, o), (w / 3.4, 0))] for y in (y0, y1)]; m.grid(sh, q, ang=20)
    for y0, y1, off, k in ((.34, 2.4, 0, 8), (2.46, 4.83, .5, 8), (6.52, 9.5, .25, 8)): [strap((i + off + .001) * 2 * pi / k + .2, y0, y1) for i in range(k)]
    g(sh, [L(K(2.38), 2.38), L(K(2.43), 2.43, .025), L(K(2.48), 2.48)], ang=20)
    # louvred air intakes near the foot, on both sides, and a door aft
    def patch(a, y, z=0): return at(K(y), y, A([a]), z)[0]
    for s in (-1, 1):
        for a in (.36, -.36):
            b = s * pi / 2 + a; w, y0, y1 = .19, .75, 1.95; q = lambda e, y, z=0: patch(b + e, y, z); m.quads('Dark|.45,.45,.45', [[q(-w, y0, .012), q(w, y0, .012), q(w, y1, .012), q(-w, y1, .012)]], [[(0, 0), (1, 0), (1, 1), (0, 1)]], 10)
            for i in range(5): y = y0 + (i + .5) * (y1 - y0) / 5; m.grid('White', [[q(e, y - .10, .10) for e in (-w, w)], [q(e, y + .06, .014) for e in (-w, w)]], ang=10)
            R = [[q(e * (1 + o), y, z) for e, y in ((-w, y0 - o * .5), (w, y0 - o * .5), (w, y1 + o * .5), (-w, y1 + o * .5))] for o, z in ((.16, 0), (.15, .11), (.0, .11), (0, .012))]; R = [[tuple(p) for p in x] for x in R]; m.grid('White', R, True, ang=20)
    # badge of the line on the blue band: a brass oyster shell with its pearl, both sides
    for s in (-1, 1):
        fl = lambda e, y, z: tuple(patch(s * pi / 2 + e / 3.9, 5.67 + y, .012 + z)); k = 7; top = []
        for i in range(2 * k + 1): t = pi * (i / (2 * k)) * 1.10 - .05 * pi; rr = .52 * (1 if i % 2 else .925); top.append(fl(-rr * 1.05 * cs(t), rr * sn(t) - .10, .02 if i % 2 else .005))
        hinge = fl(0, -.40, .05); mid_ = []
        for i in range(2 * k): m.tris('Brass', [(hinge, top[i + 1], top[i])], [[(.1, .1), (.3, .3), (.35, .3)]], 5)
        H_ = [fl(x, y, z) for x, y, z in ((-.20, -.47, .01), (.20, -.47, .01), (.13, -.30, .05), (-.13, -.30, .05))]; m.quads('Brass', [H_], np.full((1, 4, 2), .2) + A([[(0, 0), (.1, 0), (.1, .1), (0, .1)]]), 5)
        c = patch(s * pi / 2, 5.62, .10); m.ball('White', *c, .10, 6)
    # forward side: ladder up to the whistle platform
    zf = lambda y, o=0: 4.2 * K(y) + f(y) + o; Yp = 10.42; run = [.30, 2.4, 4.85, 7.5, Yp + .95]
    for x in (-.21, .21): rod(m, 'White', [(x, y, zf(y, .16)) for y in run], .026, 4, (0, 1), up=(1, 0, 0), turn=pi / 4); [bx(m, 'White', x, y, zf(y, .08), .03, .05, .16, 'zZ') for y in (1.3, 3.6, 8.2)]
    for y in np.arange(.55, Yp - .1, .385): m.quads('White', [[(-.21, y - .018, zf(y, .175)), (.21, y - .018, zf(y, .175)), (.21, y + .018, zf(y, .175)), (-.21, y + .018, zf(y, .175))]], np.zeros((1, 4, 2)), 10)
    X = lin(-1.15, 1.15, 5); inn = [(x, 4.2 * K(Yp) * np.sqrt(1 - (x / 2.68) ** 2) + f(Yp) - .02) for x in X]; out = [(x, z + (.86 if abs(x) > .3 else .86)) for x, z in inn]; lv = lambda P, y: [(x, y, z) for x, z in P]
    band(m, 'White|.80,.80,.80', [lv(inn, Yp), lv(out, Yp)], close=False); band(m, 'White|.6,.6,.6', [lv(inn, Yp - .07), lv(out, Yp - .07)], close=False, out=(0, -1, 0)); edge = [inn[0]] + out + [inn[-1]]; band(m, 'White', [lv(edge, Yp - .07), lv(edge, Yp + .04)], close=False, out=lambda p: (p[0] * .6, 0, 1))
    for y in (.50, .98): rod(m, 'White', lv(edge, Yp + y), .020, 4, up=(0, 1, 0))
    for x, z in edge[1:-1:2] + [edge[-2]]: rod(m, 'White', [(x, Yp, z), (x, Yp + .98, z)], .018, 4, (0, 0), up=(1, 0, .2))
    for x in (-.95, .95): i = 0 if x < 0 else -1; rod(m, 'White', [(x, Yp - .95, zf(Yp - .95) * 1 - .28), (x, Yp - .07, out[i][1] - .14)], .035, 4, (0, 0), up=(1, 0, 0))
    for x, h, r in ((-.66, 1.25, .105), (0, 1.55, .13), (.66, 1.25, .105)):                                    # three steam whistles on one pipe
        z = float(np.interp(x, X, [q for _, q in inn])) + .34; m.lathe('Brass', [(.035, .0), (.035, .34), (r, .44), (r * .5, .56), (r, .62), (r, h - .10), (0, h + .02)], 6, x, Yp, z, ang=35); 
    z = inn[2][1] + .30; rod(m, 'Brass', [(-.66, Yp + .12, z - .06), (.66, Yp + .12, z - .06)], .04, 5, up=(0, 1, 0))
    # five uptakes with a rolled rim, burnt at the top
    for x, z, r in ((-.95, -1.55, .55), (.95, -1.55, .55), (0, .40, .62), (-.95, 2.15, .55), (.95, 2.15, .55)):
        y1 = 13.78 if r < .6 else 13.80; z += f(13); m.lathe('Dark|1,.95,.9', [(r, 12.3), (r, y1 - .22), (r + .05, y1 - .16), (r + .05, y1), (r - .06, y1)], 9, x, 0, z, ang=30); m.lathe('Dark|.12,.11,.11', [(r - .06, y1), (r - .10, 12.9), (0, 12.9)], 9, x, 0, z, ang=30)

MATS['Foam'] = dict(col=(.80, .90, .90), r=.6, em=(.03, .10, .11))

# ---------- textures
def textures():
    import cv2; N = 512; Y, X = np.mgrid[0:N, 0:N].astype(np.float32) / N; rg = np.random.default_rng(230)
    def cells(n, seed):
        """distance to the nearest and second nearest of n points, wrapping round"""
        P = np.random.default_rng(seed).random((n, 2)); D = np.stack([np.hypot((X - p[0] + dx + .5) % 1 - .5, (Y - p[1] + dy + .5) % 1 - .5) for p in P for dx, dy in ((0, 0),)]); D.sort(0); return D[0], D[1]
    wx = .022 * np.sin(2 * pi * (2 * Y + X)) + .012 * np.sin(2 * pi * (3 * X - 4 * Y)); wy = .022 * np.sin(2 * pi * (2 * X - Y)) + .012 * np.sin(2 * pi * (5 * Y + 2 * X))
    def warp(a): return cv2.remap(np.pad(a, 64, mode='wrap').astype(np.float32), ((X + wx) * N + 64).astype(np.float32), ((Y + wy) * N + 64).astype(np.float32), cv2.INTER_LINEAR)
    ca = 0
    for n, s, w in ((26, 5, 1.), (60, 9, .55)): a, b = cells(n, s); ca = ca + w * np.exp(-warp(b - a) / (.020 if n < 40 else .012))
    ca = np.clip(ca, 0, 1.3); q = 16; u, v = (X * q) % 1, (Y * q) % 1; e = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); grout = 1 - np.clip((e - .035) / .03, 0, 1); tone = rg.random((q, q)).repeat(N // q, 0).repeat(N // q, 1)
    base = A([150, 205, 212]) * (.80 + .16 * tone[..., None]); img = base * (1 - .30 * grout[..., None]) + np.clip(ca, 0, 1)[..., None] * A([105, 60, 48]) - 14; cv2.imwrite(f'{TEX}/pool_c.jpg', np.clip(img, 0, 255).astype(np.uint8)[..., ::-1], [1, 84])
    h = np.zeros((256, 256), np.float32); y, x = np.mgrid[0:256, 0:256] / 256
    for _ in range(46): a, b = rg.integers(-9, 10, 2); k = np.hypot(a, b); h += 0 if k < 2 else np.sin(2 * pi * (a * x + b * y) + rg.uniform(0, 6.3)) / k ** 1.15
    h /= h.std(); dx, dy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); no = np.dstack([-dx * 1.1, dy * 1.1, np.ones_like(h)]); no /= np.linalg.norm(no, axis=2, keepdims=True); cv2.imwrite(f'{TEX}/water_n.jpg', (no * 127.5 + 127.5).astype(np.uint8)[..., ::-1], [1, 86])
    paint()
def paint():
    """markings of the helipad, 9 m square: worn paint with the deck showing through; png with an alpha channel, few colours so that it packs well"""
    from PIL import Image; import cv2; N = 1024; K = 2; n = N * K; y, x = np.mgrid[0:n, 0:n].astype(np.float32); x = (x + .5) / n * 9 - 4.5; y = (y + .5) / n * 9 - 4.5; r = np.hypot(x, y); a = np.arctan2(y, x)
    def noise(f, seed): g = np.random.default_rng(seed).random((f, f)).astype(np.float32); return cv2.resize(g, (n, n), interpolation=cv2.INTER_CUBIC)
    def streak(seed): g = np.random.default_rng(seed).random((14, 160)).astype(np.float32); return cv2.resize(g, (n, n), interpolation=cv2.INTER_CUBIC)
    white = (np.abs(r - 2.80) < .10) | ((np.abs(np.abs(x) - .80) < .20) & (np.abs(y) < 1.30)) | ((np.abs(x) < .8) & (np.abs(y) < .20))
    q = (a + pi / 8) % (pi / 4) - pi / 8; white |= (r > 3.05) & (r < 3.75) & (np.abs(q) * r < .045); white |= (np.abs(r - 3.86) < .022)
    yellow = np.abs(r - 4.175) < .175; navy = (np.abs(r - 2.80) < .165) & ~white; e = .055
    H_ = lambda d: ((np.abs(np.abs(x) - .80) < .20 + d) & (np.abs(y) < 1.30 + d)) | ((np.abs(x) < .8) & (np.abs(y) < .20 + d)); navy |= H_(e) & ~white
    chev = yellow & (((a / (2 * pi) * 72) % 1) < .5) & (np.abs(((a + pi / 4) % (pi / 2)) - pi / 4) < .20)
    C = np.zeros((n, n, 3), np.float32); C[white] = (222, 216, 200); C[yellow] = (226, 168, 34); C[navy | chev] = (28, 40, 58); al = (white | yellow | navy).astype(np.float32)
    wear = .5 * noise(9, 1) + .3 * noise(40, 2) + .2 * noise(260, 3); C *= (1 - .22 * np.clip((noise(24, 6) - .45) * 2, 0, 1))[..., None]
    plank = np.abs(((x + 4.5) / .15) % 1 - .5) > .47; chip = wear > .635; al[chip & (noise(420, 4) > .30)] = 0; al[plank & (noise(70, 5) > .35)] *= .25
    tyre = np.zeros((n, n), np.float32)                                                                       # where the skids and wheels come down
    for cx, w, l, t in ((-1.25, .085, 1.5, .05), (1.22, .085, 1.5, -.04), (.15, .06, .9, .3), (-1.05, .07, 1.0, -.16), (1.5, .07, 1.1, .12)): u = (x - cx) * np.cos(t) + y * np.sin(t); v = -(x - cx) * np.sin(t) + y * np.cos(t); tyre = np.maximum(tyre, np.clip(1.4 - np.abs(u) / w, 0, 1) * np.clip((l - np.abs(v)) * 2, 0, 1) * np.clip(streak(int(cx * 100) % 97) * 1.5 - .15, 0, 1))
    C = C * (1 - .62 * tyre[..., None]) + 16 * tyre[..., None]; al = np.maximum(al, .55 * tyre)
    P = np.dstack([C * al[..., None], al * 255]); P = cv2.resize(P, (N, N), interpolation=cv2.INTER_AREA); A_ = P[..., 3:] / 255; rgb = np.where(A_ > .02, P[..., :3] / np.maximum(A_, .02), 0)
    near = cv2.blur(P, (15, 15)); fill = near[..., :3] / np.maximum(near[..., 3:] / 255, .01); rgb = np.where(A_ > .02, rgb, np.clip(fill, 0, 255) * (near[..., 3:] > 2))   # colour bleeds into the clear part, or the edges turn black when seen from afar
    Image.fromarray(np.clip(np.dstack([rgb, P[..., 3]]), 0, 255).astype(np.uint8), 'RGBA').quantize(64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(f'{TEX}/helipad_paint.png', optimize=True)

if __name__ == '__main__':
    if sys.argv[1:] == ['textures']: textures(); sys.exit()
    idx = os.path.join(ROOT, 'index.json'); I = json.load(open(idx, encoding='utf8'))
    for n in sys.argv[1:] or list(S):
        fn, _, kw = S[n]; m = Deck(n); fn(m); p = os.path.join(ROOT, DIR, n + '.glb'); tri, size = m.save(p, **kw); print(f'{n:16s}{tri:6d} tris {os.path.getsize(p) / 1000:4.0f} KB {size}', flush=True); I['categories'][DIR]['items'][n].update(tris=tri, size=size)
    json.dump(I, open(idx, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
