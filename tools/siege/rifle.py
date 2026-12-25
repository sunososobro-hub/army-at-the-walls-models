"""1895 single-shot rifle, realistic (#245): rifle_single_shot. python3 tools/siege/rifle.py
The outside is a guess from pictures of the period (推測), a prop for looking at, not one exact model. File axes: muzzle to -Z (the `root` node turns it round), right hand side +X.
Bagua Hill slides `bolt` back 0.085 and turns `lever` up: nodes, pivots and materials are taken over from the file being replaced. The aiming line (notch and blade) has not moved.
The stock is unwrapped once, u along the gun and v round it, so its picture (drawn here) has no seam and carries the dark edges next to the metal."""
import io, json, math, os, struct
import numpy as np
from PIL import Image
from guns import Kit, DIR, turn_x, turn_y
S, C = 10, .036                       # built ten times too big (glbkit joins points closer than 0.1 mm); height of the barrel's middle
Z0, Z1 = -.88, .41                    # the stretch of the stock that u covers

# z, half width, bottom, top, squareness of the top, squareness of the bottom, height of the widest place
STOCK = np.array([(-.875, .0095, .0125, .0290, 2.4, 2.2, .55), (-.869, .0132, .0088, .0332, 3, 2.2, .57), (-.855, .0147, .0073, .0345, 4.5, 2.2, .6), (-.62, .0175, .0015, .0345, 5, 2.2, .6), (-.30, .0215, -.0085, .0338, 5, 2.2, .6),
    (-.17, .0235, -.0155, .0325, 5, 2.3, .6), (-.09, .0230, -.0180, .0300, 4.5, 2.3, .6), (-.035, .0212, -.0205, .0262, 3.6, 2.3, .56), (.012, .0190, -.0270, .0200, 2.7, 2.2, .52), (.05, .0180, -.0385, .0105, 2.2, 2.2, .5), (.09, .0180, -.0560, .0000, 2.1, 2.2, .5),
    (.14, .0190, -.0790, -.0075, 2.1, 2.3, .5), (.21, .0202, -.1050, -.0150, 2.2, 2.5, .5), (.30, .0210, -.1330, -.0240, 2.3, 2.6, .5), (.375, .0212, -.1570, -.0322, 2.4, 2.7, .5), (.4, .0210, -.1609, -.0352, 2.4, 2.7, .5)])
def stock_at(z):
    K, X = STOCK, STOCK[:, 0]; i = int(np.clip(np.searchsorted(X, z) - 1, 0, len(X) - 2)); h = X[i + 1] - X[i]; t = (z - X[i]) / h
    s = [(K[k + 1] - K[k]) / (X[k + 1] - X[k]) for k in range(len(X) - 1)]
    def slope(k):
        if k in (0, len(X) - 1): return s[min(k, len(s) - 1)]
        a, b = s[k - 1], s[k]; return np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
    return ((2*t**3 - 3*t*t + 1) * K[i] + (t**3 - 2*t*t + t) * h * slope(i) + (3*t*t - 2*t**3) * K[i + 1] + (t**3 - t*t) * h * slope(i + 1))[1:]
def section(z, A, grow=0):
    """points of the stock's outline at angles A (0 = right, 90 degrees = top)"""
    w, y0, y1, nt, nb, k = stock_at(z); cy = y0 + (y1 - y0) * k; out = []
    for a in A:
        c, s = math.cos(a), math.sin(a); n = nt if s > 0 else nb; p = lambda v: math.copysign(abs(v) ** (2 / n), v)
        out.append((p(c) * (w + grow), cy + p(s) * ((y1 - cy if s > 0 else cy - y0) + grow), z))
    return out

class Gun(Kit):
    def face(self, P, want, crease=30):
        n = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0])); self.poly(P if n @ np.array(want) > 0 else P[::-1], None, crease)
    def turnz(self, prof, n, crease=35, c=(0, C), caps=False, a0=0):
        """profile [(radius, z)]: outside surfaces run towards +z"""
        P = [[(r * math.cos(a0 + 2 * math.pi * k / n) + c[0], r * math.sin(a0 + 2 * math.pi * k / n) + c[1], z) for k in range(n + 1)] for r, z in prof]; self.grid(P, None, crease, True)
        if caps: self.face(P[0][:n], (0, 0, -1)); self.face(P[-1][:n], (0, 0, 1))
    def arc(self, O, a0, a1, n, crease=35):
        """closed outline [(radius, z)] swept from angle a0 to a1 (degrees) round the barrel's line, ends shut; outside runs towards +z"""
        A = np.radians(np.linspace(a0, a1, n + 1)); at = lambda r, z, a: (r * math.cos(a), r * math.sin(a) + C, z); Q = O + O[:1]
        self.grid([[at(r, z, a) for a in A] for r, z in Q], None, crease, True)
        for a, s in ((A[0], -1), (A[-1], 1)): self.face([at(r, z, a) for r, z in O], (-s * math.sin(a), s * math.cos(a), 0))
    def bar(self, L, W, T, crease=50, round_=.5, ends=True):
        """bar along the line [(z, y)] in the middle plane; half widths W (along x), half thicknesses T, corners cut off by round_"""
        L = [np.array(p, float) for p in L]; n = len(L); W = W if hasattr(W, '__len__') else [W] * n; T = T if hasattr(T, '__len__') else [T] * n; P = []
        for i in range(n):
            d = L[min(i + 1, n - 1)] - L[max(i - 1, 0)]; d /= np.linalg.norm(d); m = np.array([-d[1], d[0]]); w, t = W[i], T[i]; q = min(w, t) * round_
            P.append([(x, L[i][1] + m[1] * u, L[i][0] + m[0] * u) for x, u in ((w, -t), (w, t), (-w, t), (-w, -t), (w, -t))] if not round_ else [(x, L[i][1] + m[1] * u, L[i][0] + m[0] * u) for x, u in ((w, -t + q), (w, t - q), (w - q, t), (-w + q, t), (-w, t - q), (-w, -t + q), (-w + q, -t), (w - q, -t), (w, -t + q))])
        self.grid(P, None, crease, True)
        if ends:
            for R, o in ((P[0], L[0] - L[1]), (P[-1], L[-1] - L[-2])): self.face(R[:-1], (0, o[1], o[0]))
    def screw(self, c, r, ax, s, n=6):
        """screw head standing a little proud"""
        a, b = [k for k in range(3) if k != ax]; h = r * .35
        def at(q, u, v): p = [0, 0, 0]; p[ax] = c[ax] + s * u; p[a] = c[a] + q * math.cos(v); p[b] = c[b] + q * math.sin(v); return tuple(p)
        V = [2 * math.pi * k / n for k in range(n)]; w = [0, 0, 0]; w[ax] = s
        for k in range(n):
            u, v = V[k], V[(k + 1) % n]; self.face([at(r, -h, u), at(r, -h, v), at(r * .85, h, v), at(r * .85, h, u)], np.subtract(at(1, 0, (u + (v if k < n - 1 else 2 * math.pi)) / 2), c), 60)
        self.face([at(r * .85, h, v) for v in V], w)
    def loop(self, z, y, w, h, r):
        """sling loop hanging below (z, y)"""
        L = [(-w * .55, 0), (-w, -h * .3), (-w, -h * .8), (-w * .8, -h), (w * .8, -h), (w, -h * .8), (w, -h * .3), (w * .55, 0)]
        P = [np.array((x, y + v, z)) for x, v in L]; R = []
        for i, p in enumerate(P):
            d = P[min(i + 1, 7)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1)); R.append([tuple(p + r * (math.cos(a) * u + math.sin(a) * np.array((0, 0, 1)))) for a in np.linspace(0, 2 * math.pi, 5)])
        self.grid(R, None, 80, True)

SIDES = 14
RING = [math.pi / 2 - 2 * math.pi * k / SIDES for k in range(SIDES + 1)]      # from the top round the right side
BANDS = (-.42, -.66, -.84)
def barrel_r(z): return float(np.interp(z, [-1.02, -.80, -.40, -.262, -.246, -.17], [.0088, .0099, .0118, .0131, .0160, .0168]))

def wood():
    m = Gun(); ZZ = [-.875, -.870, -.855, -.62, -.30, -.17, -.09, -.035, .0, .025, .045, .07, .10, .14, .19, .25, .32, .4]; P, UV = [], []
    for z in ZZ:
        q = section(z, RING); d = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(q, q[1:])])]
        if -.2 < z < .01: q[0] = q[-1] = (0, .0115, z)                       # hollow under the receiver, or the wood shows through its floor
        P.append(q); UV.append([((z - Z0) / (Z1 - Z0), float(v)) for v in d / d[-1]])
    m.grid(P, UV, 60); m.poly(P[0][:SIDES][::-1] if np.cross(np.subtract(P[0][1], P[0][0]), np.subtract(P[0][2], P[0][0]))[2] > 0 else P[0][:SIDES], UV[0][:SIDES], 30)
    return m

def dark():
    """blued parts: barrel, receiver, sights, trigger, butt plate"""
    m = Gun(); r = barrel_r
    m.turnz([(0, -1.0), (.0055, -1.0), (.0055, -1.0200), (.0066, -1.0214), (.0080, -1.0214), (.0088, -1.0200), (r(-.40), -.40), (r(-.262), -.262), (.0160, -.246), (.0168, -.176)], 14, 40)
    # receiver: ring, open trough with a high left wall, bridge with a slot for the lever
    m.turnz([(.0160, -.178), (.0182, -.174), (.0182, -.141), (.0174, -.138), (.0065, -.1385), (.0055, -.155), (0, -.155)], 14, 35)
    m.arc([(.0126, -.139), (.0174, -.139), (.0174, -.021), (.0126, -.021)], 128, 352, 8)
    m.arc([(.0124, -.022), (.0182, -.022), (.0182, .025), (.0168, .029), (.0124, .029)], 112, 412, 12)
    zz = [.022, .045, .066, .084]; m.bar([(z, stock_at(z)[2] + .0002) for z in zz], [.0078, .0072, .0062, .0040], .0012, round_=0); m.screw((0, stock_at(.074)[2] + .0018, .074), .0034, 1, 1)
    # rear sight: bed with two stepped cheeks, leaf with a V notch (bottom .0685, top .0775 as before)
    m.box((0, .0520, -.290), (.0150, .0100, .070)); m.box((0, .0500, -.290), (.0110, .0080, .082))
    for s in (-1, 1): m.plate([(-.3245, .0570), (-.2660, .0570), (-.2660, .0612), (-.2790, .0612), (-.2790, .0600), (-.2920, .0600), (-.2920, .0588), (-.3080, .0588), (-.3080, .0577), (-.3245, .0577)], *sorted((s * .0075, s * .0052)))
    leaf = [(-.0075, .0565), (.0075, .0565), (.0075, .0752), (.0062, .0775), (.0030, .0775), (.0006, .0687), (-.0006, .0687), (-.0030, .0775), (-.0062, .0775), (-.0075, .0752)]
    from guns import ears
    for a, b, c in ears(leaf):
        for z, s in ((-.2632, -1), (-.2608, 1)): m.face([(*leaf[k], z) for k in (a, b, c)], (0, 0, s))
    for a, b in zip(leaf, leaf[1:] + leaf[:1]): m.poly([(*a, -.2632), (*b, -.2632), (*b, -.2608), (*a, -.2608)], None, 20)
    # front sight: dovetail block and a blade that leans back
    m.box((0, .0455, -.995), (.0100, .0060, .018)); m.plate([(-1.0025, .0480), (-.9880, .0480), (-.9915, .0755), (-.9950, .0755)], -.0012, .0012)
    # trigger, butt plate
    m.bar([(-.0400, -.0200), (-.0380, -.0300), (-.0375, -.0370), (-.0410, -.0425)], [.0026, .0026, .0024, .0020], [.0028, .0024, .0018, .0014], round_=0)
    A = RING[:SIDES]; P = [[(p[0], p[1], z) for p in section(.4, RING, g)] for z, g in ((.3985, .0002), (.4040, .0002), (.4060, -.0022))]; m.grid(P, None, 40); m.face(P[-1][:SIDES], (0, 0, 1))
    for y in (-.062, -.132): m.screw((0, y, .4058), .0040, 2, 1)
    return m

def bright():
    """bare steel: bands, cleaning rod, sling loops, side screws"""
    m = Gun()
    for i, z in enumerate(BANDS):
        rb = barrel_r(z) + .0013; w = .0085 if i else .0095; w = w * (1.25 if i == 2 else 1); Q = []
        for dz, g in ((-w, -.0006), (-w * .92, .0016), (w * .92, .0016), (w, -.0006)):
            low = section(z + dz, [math.radians(a) for a in range(15, -196, -30)], g); up = [(math.cos(math.radians(a)) * (rb + g - .0012), C + math.sin(math.radians(a)) * (rb + g - .0012), z + dz) for a in (140, 107, 73, 40)]
            Q.append(low + up + low[:1])
        m.grid(Q, None, 35)
        s = section(z, [0], .0014)[0]; m.screw((s[0], s[1], z), .0032, 0, 1)
    y = stock_at(-.66)[1]; m.box((0, y - .003, -.66), (.0060, .0060, .0080)); m.loop(-.66, y - .0045, .0170, .0190, .0014)
    y = stock_at(.268)[1]; m.bar([(.248, stock_at(.248)[1] - .0004), (.268, y - .0004), (.288, stock_at(.288)[1] - .0004)], [.0040, .0062, .0040], .0013, round_=0); m.box((0, y - .0035, .268), (.0060, .0070, .0070)); m.loop(.268, y - .0055, .0170, .0200, .0014)
    m.turnz([(0, -.970), (.0034, -.970), (.0036, -.956), (.0024, -.951), (.0024, -.870)], 7, 40, (0, .012))
    for z in (-.150, -.052):
        for s in (-1, 1): p = section(z, [0])[0]; m.screw((s * p[0], p[1] - .004, z), .0040, 0, s)
    return m

def brass():
    """guard: a plate let into the wood and the bow under it"""
    m = Gun(); zz = [-.118, -.092, -.045, -.005, .030, .054]; m.bar([(z, stock_at(z)[1] - .0004) for z in zz], [.0040, .0064, .0070, .0066, .0056, .0036], .0012, round_=0)
    y = lambda z: stock_at(z)[1]
    m.bar([(-.0800, y(-.080) - .0002), (-.0772, -.0255), (-.0738, -.0345), (-.0665, -.0440), (-.0560, -.0492), (-.0450, -.0500), (-.0330, -.0490), (-.0225, -.0445), (-.0160, -.0370), (-.0125, -.0290), (-.0085, y(-.0085) - .0002)], [.0062, .0052, .0046, .0048, .0052, .0054, .0052, .0048, .0046, .0050, .0060], .0011, 60, 0)
    for z in (-.102, .040): m.screw((0, stock_at(z)[1] - .0016, z), .0030, 1, -1)
    return m

def bolt_bright():
    m = Gun(); c = (0, .037)
    m.turnz([(.0080, -.137), (.0098, -.134), (.0098, -.121), (.0088, -.119), (.0116, -.117), (.0118, .043)], 12, 35, c)
    m.bar([(-.133, .0472), (-.128, .0486), (-.075, .0490), (-.070, .0482)], [.0022, .0026, .0026, .0018], .0011, round_=0)      # extractor
    m.turnz([(.0117, -.045), (.0128, -.0435), (.0128, -.0265), (.0117, -.025)], 12, 35, c)                              # collar the lever grows out of
    return m
def bolt_dark():
    m = Gun(); c = (0, .037); O = [(.0117, .0405), (.0125, .0415), (.0125, .0475)]
    for z in (.0490, .0550): O += [(.0112, z), (.0125, z + .0020)]
    m.turnz(O + [(.0125, .0640), (.0104, .0680), (.0060, .0690), (0, .0690)], 12, 30, c)
    m.bar([(-.018, .0480), (-.012, .0506), (.050, .0506), (.058, .0482)], [.0030, .0034, .0034, .0030], .0034, 40, .4)      # rib that runs in the slot
    return m
def lever():
    m = Gun(); L = [np.array(p) for p in ((.0095, .0004, 0), (.0150, .0002, 0), (.0280, -.0008, 0), (.0420, -.0034, 0), (.0535, -.0066, 0))]; R = [.0064, .0052, .0044, .0042, .0050]; P = []
    for i, (p, r) in enumerate(zip(L, R)):
        d = L[min(i + 1, 4)] - L[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross((0, 0, 1), d); P.append([tuple(p + r * (math.cos(a) * u + math.sin(a) * np.array((0, 0, 1)))) for a in np.linspace(0, 2 * math.pi, 9)])
    m.grid(P, None, 70, True)
    c, r = np.array((.0600, -.0084, 0)), .0111; d = np.array((.96, -.27, 0)); d /= np.linalg.norm(d); u = np.cross((0, 0, 1), d)
    m.grid([[tuple(c + r * (-math.cos(t) * d + math.sin(t) * (math.cos(a) * u + math.sin(a) * np.array((0, 0, 1))))) for a in np.linspace(0, 2 * math.pi, 11)] for t in np.linspace(.0, math.pi, 7)], None, 80, True)
    return m

# ---------------------------------------------------------------- the picture: oiled walnut, u along the gun, v once round it (0 = top)
def noise(rng, H, W, fy, fx, p=1):
    """soft noise that joins up at every edge; fy, fx: how many waves across the picture"""
    y, x = np.fft.fftfreq(H, 1 / H)[:, None] / fy, np.fft.rfftfreq(W, 1 / W)[None] / fx; n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((H, W))) * np.exp(-(x * x + y * y) ** p), s=(H, W)); return n / n.std()
def picture(W=2048, H=512):
    rng = np.random.default_rng(245); z = Z0 + (np.arange(W) + .5) / W * (Z1 - Z0); v = (np.arange(H) + .5) / H; top = np.minimum(v, 1 - v)[:, None]; bot = np.abs(v - .5)[:, None]; g = lambda d, w: np.exp(-(d / w) ** 2)
    warp = noise(rng, H, W, 2, 5) * 16 + noise(rng, H, W, 4, 14) * 5; yy, xx = np.mgrid[0:H, 0:W]; pull = lambda n: n[(yy + warp).astype(int) % H, xx]       # bends the grain
    fig = pull(noise(rng, H, W, 9, 3)); fine = pull(noise(rng, H, W, 60, 12)); hair = pull(noise(rng, H, W, 190, 40)); pore = np.clip(pull(noise(rng, H, W, 230, 55)) - 1.5, 0, 2)
    t = np.clip(.47 + .095 * fig + .085 * fine + .075 * hair, 0, 1)[..., None]; a, b, c = (np.array(q, float) for q in ((66, 40, 26), (124, 82, 54), (166, 120, 82)))
    rgb = np.where(t < .5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1)); k = 1 - .30 * pore
    k *= 1 + .05 * noise(rng, H, W, 5, 12) ; k *= 1 - .10 * np.clip(noise(rng, H, W, 12, 40) - .8, 0, 2)                                                       # handling, stains
    fore = 1 / (1 + np.exp((z - .0) / .012)); k *= 1 - .62 * g(np.maximum(top - .085, 0), .022) * fore                                                           # next to the barrel and receiver
    for b0, w in [(q, .0125) for q in BANDS] + [(.4, .007), (-.875, .006)]: k *= 1 - .50 * g(np.maximum(abs(z - b0) - w * .7, 0), .005)
    k *= 1 - .55 * g(np.maximum(bot - .055, 0), .016) * (g(np.maximum(abs(z + .032) - .084, 0), .006)); k *= 1 - .5 * g(np.maximum(top - .06, 0), .02) * g(np.maximum(abs(z - .05) - .034, 0), .006); k *= 1 - .4 * g(np.maximum(bot - .02, 0), .012) * g(np.maximum(abs(z - .268) - .02, 0), .005)
    wear = g(z - .06, .05) * g(np.abs(top - .25), .12) * .10 + g(z + .33, .10) * g(bot, .16) * .10 + g(top, .07) * g(z - .24, .10) * .10; rgb = rgb * k[..., None] * (1 + wear[..., None])
    for _ in range(26):                                                                                                                                          # small dents and scratches
        x, y, L, s = rng.integers(200, W), rng.integers(H), rng.integers(8, 60), rng.normal(0, .5); q = np.arange(L); X, Y = (x + q) % W, (y + q * s).astype(int) % H; f = np.sin(np.pi * (q + .5) / L)[:, None] * rng.uniform(.10, .28); rgb[Y, X] *= 1 - f; rgb[(Y + 1) % H, X] *= 1 + f * .5
    f = io.BytesIO(); Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(f, 'JPEG', quality=88, subsampling=0, optimize=True); return f.getvalue()

def write():
    path = f'{DIR}/rifle_single_shot.glb'; b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); blob, views, acc, tris = b'', [], [], 0
    parts = [lever(), bolt_bright(), bolt_dark(), wood(), dark(), bright(), brass()]                # in the order of the file's meshes
    def put(d, **k):
        nonlocal blob; views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), **k}); blob += d + b'\0' * (-len(d) % 4); return len(views) - 1
    for i, (m, part) in enumerate(zip(j['meshes'], parts)):
        part.tris = [([tuple(S * float(c) for c in p) for p in P], *r) for P, *r in part.tris]; V, I = part.build(); V[:, :3] /= S; tris += len(I) // 3; at = {}
        for k, a, b0, w in (('POSITION', 0, 3, 'VEC3'), ('NORMAL', 3, 6, 'VEC3'), ('TEXCOORD_0', 6, 8, 'VEC2')):
            q = V[:, a:b0]; at[k] = len(acc); acc.append({'bufferView': put(q.tobytes(), target=34962), 'componentType': 5126, 'count': len(q), 'type': w, **({'min': q.min(0).tolist(), 'max': q.max(0).tolist()} if a == 0 else {})})
        acc.append({'bufferView': put(I.tobytes(), target=34963), 'componentType': 5123, 'count': len(I), 'type': 'SCALAR'}); m['primitives'][0].update(attributes=at, indices=len(acc) - 1, mode=4)
        print('  ', i, len(I) // 3, V[:, :3].min(0).round(4), V[:, :3].max(0).round(4))
    j['images'] = [{'mimeType': 'image/jpeg', 'bufferView': put(picture())}]
    j.update(accessors=acc, bufferViews=views, buffers=[{'byteLength': len(blob)}]); j['asset']['generator'] = 'meshmoor tools/siege/rifle.py'
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
    print(f'rifle_single_shot: {tris} triangles, {os.path.getsize(path) / 1024:.0f} KB')

if __name__ == '__main__': write()
