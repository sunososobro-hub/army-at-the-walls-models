"""Tetrapod and street flower pot (#271), low-poly: python3 tools/nature/roadside.py <folder with the old files> [name]
The pot keeps nodes, materials and vertex fields of the old file (see flowerpots.py); near, middle and far are drawn from the same random plant."""
import json, math, os, random, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flowerpots import A, UP, OUT, Part, around, fit, flower, ground, oldbox, save, stem, unit

cos, sin, pi = math.cos, math.sin, math.pi

# ---- tetrapod: four legs that share their border points, so there is no seam and no hidden face ----
def noise(p, f, seed=0):
    """smooth, about -1 .. 1"""
    x, y, z = np.asarray(p) * f + seed; return (sin(x + 1.7 * sin(y * .9)) + sin(y * 1.3 + 1.1 * sin(z)) + sin(z * 1.1 + 1.9 * sin(x * .8))) / 3

def tetrapod():
    H, n = .7188, 12; C = UP * H; rt, rb = .236, .302; reach = (H - rt * math.sqrt(2 / 3)) * math.sqrt(3)
    D = [unit(A(*d)) for d in ((1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1))]; V, key, F = [], {}, []
    def vert(p):
        k = tuple(np.round(p, 4))
        if k not in key: key[k] = len(V); V.append(p)
        return key[k]
    for i, d in enumerate(D):
        o = [D[k] for k in range(4) if k != i]
        if np.cross(o[0] - d, o[1] - d) @ d < 0: o[1], o[2] = o[2], o[1]
        corner = [unit(d + o[k] + o[(k + 1) % 3]) for k in range(3)]; rim, turn = [], []
        for k in range(3):                                       # the border of this leg's third of the ball: corner to corner through the saddle between two legs
            a, b = corner[k], corner[(k + 1) % 3]
            for t in range(4):
                q = unit(a * (1 - t / 4) + b * t / 4); s = abs(t - 2) / 2; rim.append(C + q * (.398 - .050 * s)); turn.append(unit(q - d * (q @ d)))
        rows = [(.50, rb), (reach, rt - .012)] if d[1] < 0 else [(.50, rb), (reach - .045, rt + .008), (reach, rt - .034)]; R = [[vert(p) for p in rim]]      # the feet on the ground go without the bevel
        for t, r in rows:
            ring = []
            for k, e in enumerate(turn):
                p = C + d * t + e * r
                if t > reach - .1 and noise(p, 9, i * 3.1) > .52: p = p - e * .034 - d * .022          # a knocked-off corner
                ring.append(vert(p))
            R.append(ring)
        for a, b in zip(R, R[1:]):
            for k in range(n):
                l = (k + 1) % n; q = (a[k], a[l], b[l], b[k]); F += [(q[0], q[1], q[2]), (q[0], q[2], q[3])] if np.linalg.norm(V[q[0]] - V[q[2]]) < np.linalg.norm(V[q[1]] - V[q[3]]) else [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
        F += [(R[-1][0], R[-1][k], R[-1][k + 1]) for k in range(1, n - 1)]
    W = np.array(V); F = [f if np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]]) @ outward(W, f, C, D) > 0 else f[::-1] for f in F]
    side = [tide(p) for p in V]; side = [.02 if abs(s) < .02 else s for s in side]; G, wet, cut = [], [], {}                    # cut along the high-water line, so that it stays crisp
    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in cut: a, b = k; t = side[a] / (side[a] - side[b]); cut[k] = len(V); V.append(V[a] * (1 - t) + V[b] * t)
        return cut[k]
    for f in F:
        up = [side[v] > 0 for v in f]
        if len(set(up)) == 1: G.append(f); wet.append(not up[0]); continue
        k = next(i for i in range(3) if up.count(up[i]) == 1); a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; p, q = mid(a, b), mid(a, c)
        G += [(a, p, q), (p, b, c), (p, c, q)]; wet += [not up[k], up[k], up[k]]
    return np.array(V), G, wet

def tide(p): return p[1] - .37 - .06 * noise(p, 5, 4)

def outward(V, f, C, D):
    m = V[list(f)].mean(0) - C; d = max(D, key=lambda d: m @ d); t = min(m @ d, .66); return m - d * t * .92

def concrete(p, n, wet):
    """linear colour: sun-bleached top with run-off streaks; under the high-water line green, darker towards the foot, with paler barnacle patches"""
    step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a)))); crook = 1 - .30 * step(.52, .36, np.linalg.norm(p - UP * .7188))
    if wet:
        c = A(.175, .19, .11); c = c + (A(.085, .10, .07) - c) * step(.42, .10, p[1]); return (c + (A(.34, .335, .27) - c) * .6 * step(.25, .6, noise(p, 17, 1))) * crook
    c = A(.47, .445, .39) * (.95 + .08 * max(0, n[1]) + .10 * noise(p, 6, 2)); return c * (1 - .22 * step(.1, .8, noise(p * A(1, .12, 1), 15, 5)) * (1 - max(0, n[1]))) * crook

def save_tetrapod(src):
    b = open(f'{src}/tetrapod.glb', 'rb').read(); m = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + m]); V, F, wet = tetrapod()
    FN = [np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) for f in F]; at = {}
    for i, f in enumerate(F):
        for v in f: at.setdefault(v, []).append(i)
    out, P, I = {}, [], []
    for i, f in enumerate(F):
        for v in f:
            u = unit(FN[i]); nn = unit(sum(FN[k] for k in at[v] if unit(FN[k]) @ u > cos(math.radians(44)))); k = (v, wet[i], tuple(np.round(nn, 1)))
            if k not in out: out[k] = len(P); P.append((V[v], nn, np.r_[concrete(V[v], nn, wet[i]).clip(0, 1), 1]))
            I.append(out[k])
    X, N, K = (np.array([p[i] for p in P]) for i in range(3)); X = X.astype('<f4'); raw = [X.tobytes(), N.astype('<f4').tobytes(), (K * 65535).round().astype('<u2').tobytes(), np.array(I, '<u2').tobytes()]; views, blob = [], b''
    for i, r in enumerate(raw): views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(r), 'target': 34963 if i == 3 else 34962}); blob += r + b'\0' * (-len(r) % 4)
    ac = lambda v, c, t, k, **e: {'bufferView': v, 'componentType': c, 'count': k, 'type': t, **e}
    j.update(accessors=[ac(0, 5126, 'VEC3', len(X), min=X.min(0).tolist(), max=X.max(0).tolist()), ac(1, 5126, 'VEC3', len(X)), ac(2, 5123, 'VEC4', len(X), normalized=True), ac(3, 5123, 'SCALAR', len(I))], bufferViews=views, buffers=[{'byteLength': len(blob)}])
    j['meshes'][0]['primitives'][0].update(attributes={'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2}, indices=3); j['asset']['generator'] = 'meshmoor tools/nature/roadside.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); d = struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob
    open(f'{OUT}/tetrapod.glb', 'wb').write(d); E = {}
    for f in F:
        for k in range(3): e = tuple(sorted((f[k], f[(k + 1) % 3]))); E[e] = E.get(e, 0) + 1
    print(f'tetrapod: {len(F)} triangles, {len(d)} bytes (was {len(b)}), box {X.min(0).round(3)} {X.max(0).round(3)}, open edges {sum(v != 2 for v in E.values())}')

# ---- street pot ----
def street(q):
    """a full clump of arching strap leaves, nine double flowers and buds, white blossoms painted round the old pot"""
    P = {k: Part() for k in 'pot_center pot_leaf pot_pink pot_pot pot_soil pot_stem pot_trim pot_white'.split()}; rnd = random.Random(21); n = (18, 12, 9)[q]; near = q == 0
    P['pot_trim'].lathe([(.155, 0, 0), (.17, .004, 0), (.172, .026, 0), (.16, .036, 0)] if near else [(.155, 0, 0), (.172, .022, 0), (.16, .036, 0)], n)
    P['pot_pot'].lathe([(.16, .034, 0), (.192, .1, 0), (.212, .17, 0), (.216, .228, 0)] if near else [(.16, .034, 0), (.216, .228, 0)], n)
    P['pot_trim'].lathe([(.214, .226, 0), (.236, .234, 0), (.24, .262, 0), (.238, .292, 0), (.226, .306, 0), (.208, .303, 0)] if near else [(.214, .226, 0), (.24, .24, 0), (.236, .304, 0), (.208, .304, 0)], n)
    P['pot_trim'].lathe([(.208, .303, 0), (.198, .262, 0)], n, True); ground(P['pot_soil'], .2, .266, n, rnd, True)
    L = []                                                       # azimuth, root radius, length, width, start angle, end angle
    for k in range(13): L.append((k * 2 * pi / 13 + rnd.uniform(-.1, .1), .12, rnd.uniform(.27, .33), .07, rnd.uniform(1.0, 1.2), rnd.uniform(-1.25, -.95)))
    for k in range(12): L.append((k * 2 * pi / 12 + .2 + rnd.uniform(-.1, .1), .075, rnd.uniform(.34, .40), .066, rnd.uniform(1.3, 1.42), rnd.uniform(-1.0, -.55)))
    for k in range(8): L.append((k * 2 * pi / 8 + .5 + rnd.uniform(-.15, .15), .03, rnd.uniform(.29, .35), .058, 1.5, rnd.uniform(.25, .75)))
    for i, (a, r, l, w, e0, e1) in enumerate(L):
        if (q == 1 and i % 5 == 4) or (q == 2 and i % 3 == 2): continue
        P['pot_leaf'].leaf(around(a) * r + UP * .27, a, l, w * (1, 1.2, 1.6)[q], e0, e1, (4, 2, 1)[q], .42, .3, (.5, .5), .5, .35 * sin(i * 5))
    for k in range((12, 8, 0)[q]): P['pot_leaf'].leaf(around(k * 2 * pi / (12, 8, 1)[q] + .1) * .10 + UP * .272, k * 2 * pi / (12, 8, 1)[q] + .1, .125, .075, .75, -.1, (2, 1, 1)[q], .55, .25, (.5, .5), .3, 0, False)      # young leaves over the soil
    F = [(.3, .02, .715, .068, 0), (1.5, .12, .665, .063, 1), (2.75, .13, .625, .066, 0), (4.0, .13, .66, .062, 1), (5.2, .125, .615, .066, 0), (.75, .19, .565, .060, 0), (2.1, .195, .535, .058, 0), (3.4, .20, .55, .058, 1), (6.0, .19, .53, .060, 1)]
    for i, (a, r, y, s, white) in enumerate(F):
        if q == 2 and i > 6: continue
        c = around(a) * r + UP * y; d = unit(UP + around(a) * (r * 5 + .1) + A(0, 0, .2)); p = P['pot_white' if white else 'pot_pink']; shape = 'round' if near else 'long'
        flower(p, None if q < 2 else P['pot_center'], c, d, s, (5, 5, 5)[q], .22, shape, q, rnd, .3, spin=i)
        if q < 2: flower(p, P['pot_center'], c + d * s * .1, d, s * .66, 5 if near else 4, .6, shape, max(q, 1) if not near else 0, rnd, .38, spin=i + .6)
        stem(P['pot_stem'], around(a) * r * .4 + UP * .27, c, d, .005 if q < 2 else .0065, q)
    for i, (a, r, y, white) in enumerate(((.95, .07, .70, 1), (3.3, .06, .715, 0), (4.6, .15, .60, 0))[:(3, 2, 0)[q]]):          # buds: a green cup and a closed tip
        c = around(a) * r + UP * y; d = unit(UP + around(a) * r * 3); u = unit(np.cross(d, A(.3, .1, 1))); v = np.cross(d, u); ring = [c + (u * cos(k * pi / 2) + v * sin(k * pi / 2)) * .013 for k in range(4)]
        for k in range(4):
            g, h = ring[k], ring[(k + 1) % 4]; no = lambda *Q: [unit(z - c + d * .003) for z in Q]; t, f = c + d * .034, c - d * .014
            P['pot_white' if white else 'pot_pink'].tri((g, h, t), [unit(g - c), unit(h - c), d]); P['pot_stem'].tri((h, g, f), [unit(h - c), unit(g - c), -d])
        stem(P['pot_stem'], around(a) * r * .4 + UP * .27, f, d, .0045, q)
    return P

def blossoms(P, q):
    """painted flowers lying on the pot's wall; added after the plant has been stretched"""
    near, n = q == 0, (18, 12, 9)[q]
    if q == 2:                                                   # far away: one spot each
        for k in range(8):
            a = 2 * pi * k / 8 + .2; b, c, d, e = (around(a + x / .19) * (.16 + .056 * (y - .034) / .194 + .004) + UP * y for x, y in ((0, .115), (.024, .142), (0, .169), (-.024, .142))); P['pot_white'].tri((b, c, d)); P['pot_white'].tri((b, d, e))
    else:
        rr = lambda y: float(np.interp(y, [.034, .1, .17, .228], [.16, .192, .212, .216])) if near else .16 + .056 * (y - .034) / .194
        for k in range(8):
            a = 2 * pi * k / 8 + .2; y = .142; on = lambda x, z: (lambda t: around(t) * ((rr(z + y) + .004) / (1 if near else cos(pi / n) ** .5)) + UP * (y + z))(a + x / rr(y)); N = [unit(around(a) + UP * -.25)] * 3
            for p in range(5):
                t = 2 * pi * p / 5 + pi / 2; g = lambda r, s: on(r * cos(t + s), r * sin(t + s)); o, x, y1, z = g(.005, 0), g(.024, -.5), g(.036, 0), g(.024, .5)
                P['pot_white'].tri((o, x, y1), N); P['pot_white'].tri((o, y1, z), N)
    return P

def rest(P):
    """leaf points beyond the rim's inner edge lie on the rim instead of passing through it"""
    for T, *_ in P['pot_leaf'].t:
        for v in T:
            d = math.hypot(v[0], v[2]); v[1] = max(v[1], .312 if d > .2 else .30 if d > .185 else 0)
    return P

if __name__ == '__main__':
    src, want = sys.argv[1], sys.argv[2:]
    if not want or 'tetrapod' in want: save_tetrapod(src)
    if not want or 'flower_pot_street' in want:
        box = oldbox(f'{src}/flower_pot_street.glb')
        for q, tail in enumerate(('', '_mid', '_far')): save('flower_pot_street' + tail, src, blossoms(rest(fit(street(q), *box, .28)), q), box)
