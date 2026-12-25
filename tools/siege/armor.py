"""Near Wei sword-and-shield soldier (issue #31): new helmet, lamellar armour and belt for wei_sword.glb, with painted textures.
  python3 tools/siege/armor.py <folder that holds the OLD wei_sword.glb and tex/> <output folder>
<<<<<<< HEAD
Old files: git show 9798e52:styles/three-kingdoms-realistic/... (the armour must still be the strip version; faces, beards, sword and shield may differ).
=======
Old files: git show e8d7ef2:styles/three-kingdoms-realistic/... (the armour must still be the strip version; faces, beards, sword and shield may differ).
>>>>>>> origin/main
The old armour rows give the shape, the shading and the bone weights; every row is rebuilt as separate overlapping plates. Everything else in the file is copied as it is.
Everything here is painted by this file (CC0). Plate size, cord colour, brow band, belt hook place and shoulder straps are guesses (推測)."""
import json, os, struct, sys, numpy as np, cv2
from scipy.ndimage import gaussian_filter as gf
from scipy.spatial import cKDTree
SRC, OUT = sys.argv[1:3]; rng = np.random.default_rng(31)
PITCH, PITCH_NECK = .034, .024                  # width of one plate (m)
LAP, LIFT, THICK = .13, .0030, .0022            # share hidden under the next plate, height of the raised side, plate thickness (m)

# ---------------------------------------------------------------- painting (left half of the sheet; y down, pixels of the final 2048 x 1024 sheet)
CELL = dict(plate=(0, 0, 510, 510), dome=(512, 0, 512, 144), band=(512, 144, 512, 48), belt=(512, 192, 512, 48), tape=(512, 240, 512, 30), petal=(0, 768, 128, 128), strap=(0, 896, 512, 44), bronze=(128, 768, 128, 128), hair=(256, 768, 128, 128)); SS = 3
def noise(h, w, s): n = gf(rng.standard_normal((h, w)), s, mode='wrap'); return n / (n.std() + 1e-9)
def fbm(h, w, s, o=4): return sum(noise(h, w, np.asarray(s) / 2 ** i) * .5 ** i for i in range(o)) / 1.6
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
rgb = lambda s: np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])
mix = lambda a, b, t: a + (b - a) * t[..., None]
def nrm(H, px): gx = np.gradient(H, axis=1) / px; gy = np.gradient(H, axis=0) / px; N = np.stack([-gx, gy, np.ones_like(H)], -1); return N / np.linalg.norm(N, axis=-1, keepdims=True)   # H in mm, px = mm per pixel
def scratches(h, w, n, L, ang, spread):
    s = np.zeros((h, w), np.float32)
    for _ in range(n): x, y, a, l = rng.uniform(0, w), rng.uniform(0, h), rng.normal(ang, spread), rng.uniform(.2, 1) * L; cv2.line(s, (int(x), int(y)), (int(x + l * np.cos(a)), int(y + l * np.sin(a))), float(rng.uniform(.2, .9)), 1, cv2.LINE_AA)
    return s
IRON, IRON2, SHINE, RUST, RUST2, SOOT = map(rgb, ('#596067', '#757c83', '#c4c8c8', '#7d4a2c', '#4a2c1e', '#1c1a1a'))
CORD, CORD2, LEATHER, LEATHER2, GOLD, GOLD2 = map(rgb, ('#9a3224', '#451411', '#6b3f24', '#38200f', '#c79a4a', '#6e4d1e'))
def iron(h, w, edge, near, tone, px):
    """forged iron: edge = mm from the rim, near = 0..1 dirt around holes and cords"""
    A = mix(np.broadcast_to(IRON, (h, w, 3)), IRON2, np.clip(.35 + .5 * tone + .16 * fbm(h, w, 9 / px) + .05 * noise(h, w, .8 / px), 0, 1))
    rust = step(.95, 2.1, fbm(h, w, 6 / px) + .9 * np.exp(-np.maximum(edge, 0) / 1.4) + .9 * near - .3 * tone); A = mix(A, mix(np.broadcast_to(RUST, (h, w, 3)), RUST2, np.clip(.5 + .4 * noise(h, w, 1.5 / px), 0, 1)), .75 * rust)
    grime = np.clip(.75 * near + .10 * step(.2, 1.6, fbm(h, w, 12 / px)), 0, 1); A = mix(A, SOOT, .75 * grime)
    wear = np.exp(-((edge - .9) / .55) ** 2) * step(-1.1, .6, noise(h, w, 3 / px)); A = mix(A, SHINE, .75 * wear * (1 - .7 * rust)); sc = scratches(h, w, int(h * w * px * px / 90), 14 / px, 1.2, .8); A = mix(A, SHINE, .30 * sc)
    return A, np.clip(.41 + .38 * rust + .30 * grime - .12 * wear + .04 * noise(h, w, 3 / px), .2, .95), np.clip(.50 * (1 - rust) * (1 - .8 * grime), 0, 1), .10 * fbm(h, w, 5 / px) + .025 * noise(h, w, 1. / px) - .05 * sc
def cord(X, Y, x0, y0, x1, y1, r):
    """height 0..1 and twist of a cord drawn from one point to another (mm)"""
    d = np.array([x1 - x0, y1 - y0]); L = np.hypot(*d); d = d / L; s = (X - x0) * d[0] + (Y - y0) * d[1]; t = (X - x0) * -d[1] + (Y - y0) * d[0]; q = np.clip(s, 0, L); D = np.hypot(s - q, t); return np.sqrt(np.clip(1 - (D / r) ** 2, 0, 1)), np.sin((s + np.abs(t) * 1.0) * 3.6)
def plates():
    nx, ny = 6, 3; w, h = CELL['plate'][2] * SS // nx, CELL['plate'][3] * SS // ny; mw, mh = PITCH * 1e3 * (1 + LAP), 64.; Bo, No, Oo = [np.zeros((h * ny, w * nx, 3)) for _ in range(3)]; px = mw / w; Y, X = np.mgrid[0:h, 0:w] * [[[mh / h]], [[mw / w]]]
    for k in range(nx * ny):
        cu, cv = .18 * mw, .10 * mh; dx = np.minimum(X, mw - X); db = mh - Y; e = np.minimum(np.minimum(dx, db), (dx * cv + db * cu - cu * cv) / np.hypot(cu, cv)); e = e + .12 * noise(h, w, 4 / px)
        holes = np.zeros((h, w)); co = np.zeros((h, w)); tw = np.zeros((h, w)); j = lambda: rng.normal(0, .35)
        def tie(xa, ya, xb, yb, r):
            nonlocal holes, co, tw; c, t = cord(X, Y, xa + j(), ya, xb + j(), yb, r); tw = np.where(c > co, t, tw); co = np.maximum(co, c)
            for x, y in ((xa, ya), (xb, yb)): holes = np.maximum(holes, 1 - step(1.0, 1.7, np.hypot(X - x, Y - y)))
        for cx in (.32, .68): tie(cx * mw, 19, cx * mw, 32, 1.55)                       # hanging cords, the row above ends at about 13 mm
        tie(.50 * mw, 48, .50 * mw, 57, 1.45)
        tie(-1, 41, .12 * mw, 42, 1.15)                          # side ties to the neighbour
        near = np.clip(1.5 * gf(np.maximum(co > .05, holes).astype(float), 1.3 / px), 0, 1); A, ro, me, bump = iron(h, w, e, near * .75, np.full((h, w), rng.normal(0, .55)), px)
        Hh = 1.0 * step(-.2, 1.7, e) + .9 * np.sin(np.pi * np.clip(X / mw, 0, 1)) + bump - 1.0 * holes; Hh = np.where(co > .05, Hh * .25 + .75 * gf(Hh, 2 / px) + 1.35 * co + .16 * tw * co, Hh)
        c = np.clip(co * 4, 0, 1); A = A * (1 - .8 * holes)[..., None]; A = mix(A, mix(np.broadcast_to(CORD2, (h, w, 3)), CORD, np.clip(.25 + .75 * co * (.65 + .35 * tw) + .1 * noise(h, w, 1 / px), 0, 1)), c); ro = ro + (.9 - ro) * c; me = me * (1 - c) * (1 - holes)
        ao = np.clip(1 - .55 * near * (1 - c) - .45 * np.exp(-np.maximum(Y - 11, 0) / 3.) - .22 * np.exp(-np.maximum(mw - X - LAP * mw * .8, 0) / 2.), .25, 1); A = A * (.45 + .55 * ao)[..., None]
        s = np.s_[k // nx * h:(k // nx + 1) * h, k % nx * w:(k % nx + 1) * w]; Bo[s], No[s], Oo[s] = A, nrm(Hh, px), np.dstack([ao, ro, me])
    return Bo, No, Oo
def dome():
    """4 long helmet plates; the picture keeps the plate's width everywhere, the mesh narrows it to the top"""
    w, h = 128 * SS, 144 * SS; px = 112 / h; T = []; Y, X = np.mgrid[0:h, 0:w].astype(float); Y *= px; u = X / w
    for k in range(4):
        e = np.minimum(u, 1 - u) * 46; riv = np.zeros((h, w)); 
        for y in (14, 38, 62, 86): riv = np.maximum(riv, np.sqrt(np.clip(1 - (((u - .115) * 46) ** 2 + (Y - y) ** 2) / 2.3 ** 2, 0, 1)))
        near = np.clip(1.3 * gf((riv > 0).astype(float), 1.6 / px) * (riv == 0), 0, 1); A, ro, me, bump = iron(h, w, e, near * .7, np.full((h, w), rng.normal(.15, .35)), px); ridge = np.exp(-((u - .55) / .035) ** 2)
        A = mix(A, SHINE, .35 * ridge * step(-1, 1, noise(h, w, 3 / px))); A = mix(A, IRON2 * 1.1, .6 * (riv > 0)); Hh = 1.2 * step(-.2, 1.8, e) + bump + 1.7 * riv + 1.5 * ridge + .35 * noise(h, w, 7 / px) * .5
        ao = np.clip(1 - .5 * near - .35 * np.exp(-(1 - u) * 46 / 2.5) - .45 * np.exp(-(112 - Y) / 5.), .3, 1); T.append((A * (.5 + .5 * ao)[..., None], nrm(Hh, px), np.dstack([ao, ro - .04, me])))
    return [np.concatenate(x, 1) for x in zip(*T)]
def gilt(h, w, px, relief, tone=0.):
    """bronze with gold left on the high parts; relief 0..1"""
    A = mix(np.broadcast_to(GOLD2, (h, w, 3)), GOLD, np.clip(.25 + .75 * relief + .14 * fbm(h, w, 6 / px) + tone, 0, 1)); g = step(.8, 2., fbm(h, w, 5 / px) - 1.2 * relief + .6); A = mix(A, rgb('#46604e'), .45 * g); A = mix(A, rgb('#f0d08a'), .35 * step(.7, 1, relief) * step(-.6, .8, noise(h, w, 2 / px)))
    return A, np.clip(.38 + .35 * g + .15 * (1 - relief), .2, .9), .5 * (1 - g), g
def stroke(M, P, t, h, w): cv2.polylines(M, [np.round(np.array(P) * 16).astype(np.int32)], False, 1., t, cv2.LINE_AA, 4)
def band():
    """iron brow band, gilt edges, gilt cloud scroll (Han lacquer pattern) between; repeats left to right"""
    h, w = 48 * SS, 512 * SS; px = 34 / h; Y, X = np.mgrid[0:h, 0:w] * px; M = np.zeros((h, w), np.float32); n = 6; q = w / n
    for i in range(-1, n + 1):
        s = 1 if i % 2 else -1; x0 = i * q; t = np.linspace(0, 1, 40); stroke(M, np.stack([x0 + q * t * 1.0, h / 2 + s * h * .17 * np.sin(np.pi * (2 * t - 1) * .5) * -1], 1), 4 * SS, h, w)
        for sx, c in ((1, .30), (-1, .72)):
            a = np.linspace(0, 1, 60); r = h * .165 * (1 - .78 * a); th = (a * 8.2) * sx * s + (np.pi / 2 * s); stroke(M, np.stack([x0 + q * c + r * np.cos(th), h / 2 - s * sx * h * .10 + r * np.sin(th)], 1), 3 * SS, h, w)
    M = gf(np.clip(M, 0, 1), .6); e = np.minimum(Y, 34 - Y); rim = step(5.6, 5.0, e); bead = rim * (.55 + .45 * np.sin(X * 2 * np.pi / (px * w / 72))) * step(.4, 1.4, e); G = np.maximum(M, rim); R = np.maximum(M, .35 * rim + .65 * bead)
    near = np.clip(gf(G, 1. / px) * (1 - G) * 1.2, 0, 1); A, ro, me, bump = iron(h, w, np.full((h, w), 9.), near * .5, np.full((h, w), -.5), px); A = A * .62; B, r2, m2, g = gilt(h, w, px, R); lost = step(1.2, 1.7, fbm(h, w, 3 / px)) * (1 - rim) * .8; G = G * (1 - lost)
    ao = np.clip(1 - .5 * near, .3, 1); return mix(A, B, G) * (.6 + .4 * ao)[..., None], nrm(bump + 1.0 * R + .5 * rim, px), np.dstack([ao, ro + (r2 - ro) * G, me + (m2 - me) * G])
def leather(h, w, px, edge):
    A = mix(np.broadcast_to(LEATHER, (h, w, 3)), LEATHER2, np.clip(.35 + .28 * fbm(h, w, 10 / px) + .10 * noise(h, w, .6 / px), 0, 1)); cr = np.abs(noise(h, w, (1.2 / px, .5 / px))); cr = step(.10, 0, cr) * step(0, 1, fbm(h, w, 8 / px)); wear = np.exp(-np.maximum(edge, 0) / 1.6) * step(-.6, .8, noise(h, w, 3 / px)); A = mix(A, rgb('#a87a50'), .55 * wear); A = A * (1 - .45 * cr)[..., None]; return A, .62 + .15 * cr - .12 * wear, .9 * step(-.2, 2.4, edge) + .10 * noise(h, w, .7 / px) - .35 * cr
def strap(): return belt(False)
def belt(studs=True):
    h, w = (48 if studs else 44) * SS, 512 * SS; mh, mw = (50., 262.) if studs else (35., 400.); Y, X = np.mgrid[0:h, 0:w] * [[[mh / h]], [[mw / w]]]; px = mw / w; e = np.minimum(Y, mh - Y); A, ro, H = leather(h, w, px, e); d = np.abs(e - (5. if studs else 4.)); p = mw / round(mw / 6.55); sx = (X % p) / p; st = np.sqrt(np.clip(1 - (d / .8) ** 2, 0, 1)) * step(.10, .2, sx) * step(.80, .7, sx)
    groove = np.exp(-(d / 1.2) ** 2); A = A * (1 - .45 * groove)[..., None]; A = mix(A, rgb('#c8a878'), np.clip(st * 1.5, 0, 1)); H = H - .6 * groove + 1.1 * st; c = (X % 65.5) - 32.75; r = np.hypot(c, Y - 25); R = np.zeros((h, w)); G = step(9.6, 9.0, r) * studs; R = np.where(r < 9.6, np.maximum(np.sqrt(np.clip(1 - (r / 5.) ** 2, 0, 1)), step(1.3, .5, np.abs(r - 8))), 0)
    B, r2, m2, _ = gilt(h, w, px, R); near = np.clip(gf(G, 1.4 / px) * (1 - G) * 1.5, 0, 1); ao = 1 - .5 * near; A = mix(A, B, G) * ao[..., None]; return A, nrm(H * (1 - G) + G * (1.3 + 1.3 * R), px), np.dstack([ao, ro + (r2 - ro) * G, m2 * G])
def tape():
    """woven silk edging: red ground, small ochre lozenges"""
    h, w = 30 * SS, 512 * SS; px = 18 / h; Y, X = np.mgrid[0:h, 0:w] * px; c = (X % (px * w / 24)) - px * w / 48; z = np.abs(c) / 5.4 + np.abs(Y - 9) / 5.6; P = np.maximum(step(1.0, .9, z) * step(.62, .72, z), step(.34, .26, z)); P = np.maximum(P, step(.7, .5, np.abs(np.minimum(Y, 18 - Y) - 1.9)))
    wv = np.sin(X * 2 * np.pi / 1.1) * np.sin(Y * 2 * np.pi / 1.1); A = mix(np.broadcast_to(rgb('#8c3024'), (h, w, 3)), rgb('#c39a58'), P); A = A * (.86 + .09 * wv + .09 * fbm(h, w, 6 / px))[..., None]; return A, nrm(.14 * wv + .12 * P, px), np.dstack([np.ones((h, w)), np.full((h, w), .88), np.zeros((h, w))])
def petal():
    """one quarter of the four-petal (柿蒂) mount round the helmet top: x = round, y = from the top down"""
    h = w = 128 * SS; px = 46 / h; Y, X = np.mgrid[0:h, 0:w].astype(float) / h; x = np.abs(X - .5) * 2; ed = np.interp(Y, [0, .30, .42, .62, .80, .93, 1], [1.1, 1.05, .42, .80, .66, .22, -.1]); d = ed - x; R = step(0, .12, d) * (1 - .55 * step(.10, .2, d) * step(.36, .28, d)); R = np.maximum(R, step(.10, .04, x) * step(.9, .8, Y) * .9); A, ro, me, _ = gilt(h, w, px, R); out = step(.02, -.02, d); I, r2, m2, b2 = iron(h, w, np.full((h, w), 9.), np.exp(-np.abs(d) / .06) * .6, np.zeros((h, w)), px); ao = 1 - .45 * np.exp(-np.maximum(-d, 0) / .06) * out
    return mix(A, I * .8, out) * ao[..., None], nrm(1.4 * step(-.03, .05, d) + .7 * R + b2 * out, px), np.dstack([ao, ro + (r2 - ro) * out, me + (m2 - me) * out])
def bronze(): h = w = 128 * SS; px = 60 / h; Y = np.mgrid[0:h, 0:w][0] / h; R = .72 + .28 * np.sin(Y * 2 * np.pi * 9); A, ro, me, _ = gilt(h, w, px, R * .8); return A, nrm(.35 * R + .05 * noise(h, w, 2), px), np.dstack([np.ones((h, w)), ro, me])
def hair():
    h = w = 128 * SS; s = noise(h, w, (60, 1.3)) * .6 + noise(h, w, (90, 4)) * .7; Y = np.mgrid[0:h, 0:w][0] / h; A = mix(np.broadcast_to(rgb('#5a1410'), (h, w, 3)), rgb('#c03a26'), np.clip(.5 + .33 * s, 0, 1)); A = A * (.72 + .28 * step(0, .4, Y))[..., None]; return A, nrm(s * .8, .4), np.dstack([np.ones((h, w)), np.full((h, w), .62), np.zeros((h, w))])
def sheet():
    I = {k: cv2.imread(f'{SRC}/tex/wei_sword_{k}.jpg') for k in ('base', 'normal', 'orm')}; assert I['base'].shape == (1024, 2048, 3)
    for n, (x, y, w, h) in CELL.items():
        B, N, O = globals()[{'plate': 'plates'}.get(n, n)](); f = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); N = f(N); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        for k, a in (('base', f(B)), ('normal', N * .5 + .5), ('orm', f(O))): I[k][y:y + h, x:x + w] = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1]
    for k, q in (('base', 91), ('normal', 90), ('orm', 86)): cv2.imwrite(f'{OUT}/tex/wei_sword_{k}.jpg', I[k], [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
def uv(n, u, v, cell=(0, 0, 1, 1)): x, y, w, h = CELL[n]; a, b, c, d = cell; u, v = np.asarray(u, float), np.asarray(v, float); return np.stack([(x + 1 + (a + u * c) * (w - 2)) / 2048, (y + 1 + (b + v * d) * (h - 2)) / 1024], -1)

# ---------------------------------------------------------------- the old file
d = open(f'{SRC}/wei_sword.glb', 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); BIN = d[28 + n:]
def acc(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; return np.frombuffer(BIN, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
PR = next(m for m in J['meshes'] if m['name'] == 'Soldier')['primitives'][0]; OLD = {k: acc(i) for k, i in PR['attributes'].items()}; IDX = acc(PR['indices']).reshape(-1); WP = J['scenes'][0]['extras']['weapons']; S0 = min(w['start'] for w in WP); BODY = IDX[:S0].reshape(-1, 3); ARMS = IDX[S0:]
P, C, UV = OLD['POSITION'].astype(float), OLD['COLOR_0'][:, :3] / 65535, OLD['TEXCOORD_0'] / 65535 * [4096, 2048]   # UV in pixels of the old 2048 gear sheet
W = np.zeros((len(P), 15)); np.add.at(W, (np.arange(len(P))[:, None], OLD['JOINTS_0']), OLD['WEIGHTS_0'] / 255.)
fu = UV[BODY].mean(1); fp = P[BODY].mean(1); inr = lambda x, y, w, h: (fu[:, 0] >= x) & (fu[:, 0] < x + w) & (fu[:, 1] >= y) & (fu[:, 1] < y + h)
LAM = inr(1024, 0, 1024, 320); HELM = inr(1024, 320, 1024, 224); IRO = inr(1792, 1280, 256, 256); PLUME = inr(1024, 1728, 256, 128); LEA = inr(1024, 1280, 512, 256); CHIN = LEA & (fp[:, 1] > 1.48) & (fp[:, 1] < 1.60); CLOTH = inr(1024, 896, 1024, 128)
assert LAM.sum() > 2000 and HELM.sum() > 300, 'this file already has the new armour'
KEEP = ~(LAM | HELM | IRO | PLUME | (LEA & ~CHIN)); av = np.unique(BODY[LAM]); vv = (UV[:, 1] % 160) / 160
near = cKDTree(P[av])
def carry(Q, tree=near, ids=av):                # bone weights and shading from the old armour
    D, i = tree.query(Q, 5); k = 1 / (D + .003) ** 2; k /= k.sum(1, keepdims=True); return (W[ids][i] * k[..., None]).sum(1), (C[ids][i].mean(-1) * k).sum(1)

# ---------------------------------------------------------------- mesh pieces
PARTS = []
def put(V, N, U, F, col, w=None):
    """N picks the visible side; col = brightness (linear) per vertex or rgb"""
    V, N, U, F = np.asarray(V, float), np.asarray(N, float), np.asarray(U, float), np.asarray(F, int); N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); f = (g * N[F].sum(1)).sum(1) < 0; F[f] = F[f][:, ::-1]; F = F[np.linalg.norm(g, axis=1) > 1e-10]
    if w is None: w = np.zeros((len(V), 15)); w[:, HEAD] = 1
    col = np.asarray(col, float); col = np.broadcast_to(col, (len(V),)) if col.ndim < 1 else col; col = np.repeat(col[:, None], 3, 1) if col.ndim == 1 else col; PARTS.append((V, N, U, F, np.clip(col, 0, 1), w))
def grid(P_, U, out, col, w=None):              # P_ rows x cols x 3; out = a point inside, or a function giving the outside direction
    r, c = P_.shape[:2]; i = np.arange(r * c).reshape(r, c); a, b, e, f = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); F = np.concatenate([np.stack([a, e, f], 1), np.stack([a, f, b], 1)])
    du = np.gradient(P_, axis=1); dv = np.gradient(P_, axis=0); shut = np.linalg.norm(P_[:, 0] - P_[:, -1], axis=1).max() < 1e-6
    if shut: du[:, 0] = du[:, -1] = (P_[:, 1] - P_[:, -2]) / 2
    N = np.cross(dv, du).reshape(-1, 3); V = P_.reshape(-1, 3); o = out(V) if callable(out) else V - out; N *= np.sign((N * o).sum(1, keepdims=True)) + 1e-9; put(V, N, U.reshape(-1, 2), F, col, w)
HEAD = [i for i, x in enumerate(J['skins'][0]['joints']) if J['nodes'][x]['name'] == 'Head'][0]

def curve(ids, c, ax=None):
    """old vertices of one edge -> points ordered round c; ax = the two axes of the plane; returns (points, closed)"""
    Q = np.unique(P[ids].round(4), axis=0); a = np.arctan2((Q - c) @ ax[0], (Q - c) @ ax[1]); o = np.argsort(a); Q, a = Q[o], a[o]; g = np.diff(np.r_[a, a[0] + 2 * np.pi]); k = int(np.argmax(g))
    if g[k] > .75: return np.roll(Q, -k - 1, 0), False
    return np.concatenate([Q, Q[:1]]), True
def even(Q, m=161): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, s[-1], m); return np.stack([np.interp(t, s, Q[:, k]) for k in range(3)], 1), s[-1]
def smooth(Q, shut):
    for _ in range(6): R = Q.copy(); R[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4; R[0] = R[-1] = (Q[1] + 2 * Q[0] + Q[-2]) / 4 if shut else Q[0]; R[-1] = R[0] if shut else Q[-1]; Q = R
    return Q
FU, FV = np.array([0, .5, 1, 1, .82, .18, 0]), np.array([0, 0, 0, .90, 1, 1, .90]); FF = np.array([[0, 6, 1], [1, 6, 5], [1, 5, 4], [1, 4, 3], [1, 3, 2]])
NP = [0]; EDGE = {}
def row(name, sel, c, ax, pitch=PITCH, flip=False, lift=1., gain=1.):
    ids = np.unique(BODY[sel]); top, sh = curve(ids[vv[ids] < .1], c, ax); bot, sh2 = curve(ids[vv[ids] > .9], c, ax); top, _ = even(top); bot, L = even(bot)
    if sh: k = np.argmin(np.linalg.norm(bot[:-1, [0, 2]] - top[0, [0, 2]], axis=1)); bot = np.concatenate([np.roll(bot[:-1], -k, 0), bot[k:k + 1]])
    top, bot = smooth(top, sh), smooth(bot, sh); EDGE[name] = (top, bot); n = max(2, round(L / pitch)); s = np.linspace(0, 1, len(top)); mid = (top.mean(0) + bot.mean(0)) / 2; ctr = c if ax is not None else mid
    at = lambda Q, u: np.stack([np.interp(u % 1 if sh else np.clip(u, 0, 1), s, Q[:, k]) for k in range(3)], 1)
    for i in range(n):
        a, e = i / n, (i + 1 + LAP) / n; e = e if sh else min(e, 1.); f = FU if not flip else 1 - FU; u = a + (e - a) * f if not flip else a - (0 if i == 0 and not sh else LAP / n) + ((i + 1) / n - a + (0 if i == 0 and not sh else LAP / n)) * f
        fv = FV * (1 + rng.normal(0, .010)); T, B = at(top, u), at(bot, u); V = T + (B - T) * fv[:, None]; t = at(bot, u + .004) - at(bot, u - .004); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12; w = B - T; w /= np.linalg.norm(w, axis=1, keepdims=True); nn = np.cross(t, w); o = V - ctr; o -= np.outer(o @ np.cross(*ax), np.cross(*ax)); nn *= np.sign((nn * o).sum(1, keepdims=True)); tt = t if not flip else -t
        V = V + nn * (lift * (LIFT * (1 - FU) + .0016 * (FU == .5) + rng.normal(0, .0004)) + .0012 - .0055 * (1 - FV))[:, None]; tilt = rng.normal(0, .045, 2); N = nn + tt * ((FU - .5) * .42 + tilt[0])[:, None] + w * (tilt[1] + .10 * (FV > .95))[:, None]; N /= np.linalg.norm(N, axis=1, keepdims=True)
        k = int(rng.integers(0, 18)); cell = (k % 6 / 6 + .004, k // 6 / 3 + .003, 1 / 6 - .008, 1 / 3 - .006); wt, sh_ = carry(V); col = np.clip(sh_ / .74, 0, 1) ** .8 * gain * np.clip(rng.normal(1, .11), .72, 1.25)
        U = uv('plate', FU, FV, cell); lipb = [5, 4]; lips = [0, 6]
        Vs = [V, V[lipb], V[lipb] - nn[lipb] * THICK, V[lips], V[lips] - nn[lips] * THICK]; Ns = [N, w[lipb] + nn[lipb] * .5, w[lipb], nn[lips] * .5 - tt[lips], -tt[lips]]; Us = [U, U[lipb], U[lipb], U[lips], U[lips]]
        put(np.concatenate(Vs), np.concatenate(Ns), np.concatenate(Us), np.concatenate([FF, [[7, 9, 10], [7, 10, 8], [11, 13, 14], [11, 14, 12]]]), np.r_[col, col[lipb] * 1.15, col[lipb] * .5, col[lips] * 1.15, col[lips] * .5], np.concatenate([wt, wt[lipb], wt[lipb], wt[lips], wt[lips]])); NP[0] += 1
XZ = np.array([[1., 0, 0], [0, 0, 1.]]); C0 = np.array([0, 1.15, -.005])
def armour():
    c = np.zeros(len(P), int); from_ = [(i, f) for i, f in enumerate(BODY)]
    # strips are separate pieces of mesh: give every face the lowest y of its piece
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    lab = connected_components(coo_matrix((np.ones(len(BODY) * 2), (np.r_[BODY[:, 0], BODY[:, 1]], np.r_[BODY[:, 1], BODY[:, 2]])), (len(P), len(P))), False)[1][BODY[:, 0]]; lo = np.zeros(len(BODY)); xc = np.zeros(len(BODY)); arm = np.zeros(len(BODY), bool); hd = np.zeros(len(BODY), bool); zc = np.zeros(len(BODY)); thigh = np.zeros(len(BODY), bool)
    nm = [J['nodes'][x]['name'] for x in J['skins'][0]['joints']]; ua = [i for i, x in enumerate(nm) if x.startswith('UpperArm')]; th = [i for i, x in enumerate(nm) if x.startswith('Thigh')]
    for l in np.unique(lab[LAM]):
        k = lab == l; v = np.unique(BODY[k]); lo[k] = P[v, 1].min(); xc[k] = P[v, 0].mean(); zc[k] = P[v, 2].mean(); arm[k] = W[v][:, ua].sum() > .5; hd[k] = W[v][:, HEAD].mean() > .2; thigh[k] = lo[k].max() < 1.0
    tor = LAM & ~arm & ~hd & ~thigh; Y = lambda a, b: (lo > a) & (lo < b)
    for i, (a, b) in enumerate(((1.0, 1.03), (1.05, 1.075), (1.10, 1.13), (1.155, 1.18), (1.20, 1.225))): row(f'cui{i}', tor & Y(a, b), C0, XZ)
    row('fr0', tor & Y(1.25, 1.29) & (zc > 0), C0, XZ); row('fr1', tor & Y(1.305, 1.33) & (zc > 0), C0, XZ)
    for i, (a, b) in enumerate(((1.25, 1.29), (1.30, 1.33), (1.35, 1.38))): row(f'bk{i}', tor & Y(a, b) & (zc < 0), C0, XZ)
    for s in (1, -1):
        for i, (a, b) in enumerate(((.95, .98), (.90, .93), (.845, .88), (.79, .82), (.73, .765))): row(f'tas{s}{i}', LAM & thigh & (xc * s > 0) & Y(a, b), C0, XZ, flip=s < 0)
        for i, (a, b) in enumerate(((1.30, 1.33), (1.255, 1.28), (1.20, 1.23), (1.14, 1.17))):
            k = LAM & arm & (xc * s > 0) & Y(a, b); Q = P[np.unique(BODY[k])]; q = Q - Q.mean(0); down = np.array([s * .28, -.96, 0]); down /= np.linalg.norm(down); x = np.array([0, 0, 1.]); z = np.cross(x, down); row(f'sh{s}{i}', k, Q.mean(0) - np.array([s * .022, 0, 0]), np.array([x, z]), flip=s < 0)
    for i, (a, b) in enumerate(((1.615, 1.64), (1.575, 1.60), (1.54, 1.57), (1.505, 1.53))): row(f'neck{i}', LAM & hd & Y(a, b), np.array([0, 1.6, .02]), XZ, PITCH_NECK, lift=.6)

def tube(ring_, prof, name, rep, col, w=None, c=None, cell=(0, 0, 1, 1), n=None):
    """sweep a profile [(up, out, v)...] along a closed level ring given as f(angle) -> point, outside direction"""
    n = n or 36; per = n // rep; a = np.linspace(0, 2 * np.pi, n + 1)
    for r in range(rep):
        k = a[r * per:(r + 1) * per + 1]; q, o = ring_(k); V = np.stack([q + o * f + np.array([0, u, 0]) for u, f, _ in prof]); U = uv(name, np.broadcast_to(np.linspace(0, 1, per + 1), (len(prof), per + 1)), np.array([v for *_, v in prof])[:, None] * np.ones(per + 1), cell)
        m = np.array([0, q[:, 1].mean(), CZ]) if w is None else np.array([0, q[:, 1].mean(), 0]); grid(V, U, m, col, None if w is None else w(V.reshape(-1, 3)))
CZ, RX, RZ, Y0, H0 = .0425, .0975, .1195, 1.655, .108       # helmet: centre, half width, half depth, rim height, dome height (the old one's box)
def shell(a, t, off=0.):
    """a = angle, t = 0 rim .. 1 top; slightly pointed dome"""
    r = np.cos(t * np.pi / 2) ** 1.04; y = Y0 + H0 * np.sin(t * np.pi / 2); p = np.stack([RX * r * np.sin(a), y, CZ + RZ * r * np.cos(a)], -1); o = np.stack([np.sin(a) * r / RX, (y - Y0) / H0 ** 2 + 0 * a, np.cos(a) * r / RZ], -1); o /= np.linalg.norm(o, axis=-1, keepdims=True); return p + o * np.asarray(off)[..., None], o
def helmet():
    n = 14; T = np.array([.10, .30, .52, .80]); vt = 1 - (T - T[0]) / (T[-1] - T[0]) 
    for i in range(n):                          # long plates, each over its right neighbour
        a0 = (i - .5) / n * 2 * np.pi; da = 2 * np.pi / n * 1.10; fu = np.array([0, .55, 1]); A, TT = np.meshgrid(a0 + da * fu, T); off = np.array([.0030, .0042, .0004])[None] * np.array([1, 1, 1, .8])[:, None]; V, O = shell(A, TT, off); U = uv('dome', np.broadcast_to(fu, A.shape), vt[:, None] * np.ones(3), (i % 4 / 4 + .004, 0, .242, 1)); g = np.clip(rng.normal(.95, .07), .8, 1.05)
        side = np.stack([np.cos(A), 0 * A, -np.sin(A)], -1); N = O + side * ((fu - .55) * .5)[None, :, None]; j = np.arange(12).reshape(4, 3); q = [(j[r, c], j[r + 1, c], j[r + 1, c + 1], j[r, c + 1]) for r in range(3) for c in range(2)]; put(V.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), [f for a, b, c, e in q for f in ((a, b, c), (a, c, e))], g)
        L = np.concatenate([V[:, 0], V[:, 0] - O[:, 0] * .0032]); put(L, np.concatenate([O[:, 0] * .5 - side[:, 0], -side[:, 0]]), np.concatenate([U[:, 0], U[:, 0]]), [f for r in range(3) for f in ((r, r + 1, r + 5), (r, r + 5, r + 4))], np.r_[np.full(4, 1.), np.full(4, .5)])
    el = lambda g: lambda k: (np.stack([(RX + g) * np.sin(k), np.full(len(k), Y0), CZ + (RZ + g) * np.cos(k)], 1), np.stack([np.sin(k), 0 * k, np.cos(k)], 1))
    tube(el(.0), [(.0265, -.0045, 0), (.0275, .0035, .03), (.012, .0062, .5), (-.0045, .0070, .97), (-.0055, .001, 1)], 'band', 4, .95, n=40)
    tube(el(.0), [(-.0035, .0068, .1), (-.0050, .0094, .35), (-.0095, .0088, .65), (-.0105, .001, .95)], 'tape', 4, .85, n=40)
    # gilt four-petal mount, socket and hair
    ap = np.array([0, Y0 + H0, CZ])
    for q in range(4):
        a = np.linspace(q, q + 1, 5) * np.pi / 2 + np.pi / 4; t = np.array([.985, .90, .80, .70]); A, T_ = np.meshgrid(a, t); V, _ = shell(A, T_, np.array([.006, .0060, .0052, .0046])[:, None] * np.ones(5)); grid(V, uv('petal', np.linspace(0, 1, 5)[None] * np.ones((4, 1)), np.array([.05, .38, .70, .99])[:, None] * np.ones(5)), np.array([0, Y0, CZ]), 1.)
    prof = np.array([(.003, .0165), (.008, .0150), (.012, .0085), (.017, .0075), (.0195, .0115), (.0225, .0115), (.025, .0070)]); a = np.linspace(0, 2 * np.pi, 11); V = ap + np.stack([prof[:, 1:] * np.sin(a), prof[:, :1] * np.ones(11), prof[:, 1:] * np.cos(a)], -1); grid(V, uv('bronze', np.linspace(0, 1, 11)[None] * np.ones((7, 1)), np.linspace(0, .8, 7)[:, None] * np.ones(11)), ap + [0, .012, 0], 1.)
    base = ap + [0, .021, 0]; top = 1.883 - base[1]
    a = np.linspace(0, 2 * np.pi, 12); prof = np.array([(0, .0045), (.012, .0075), (.034, .0165), (.056, .0190), (.078, .0125), (.092, .003)]); wob = 1 + .16 * np.sin(a * 5) * np.array([0, .3, .8, 1, 1, .5])[:, None]
    V = base + np.stack([prof[:, 1:] * wob * np.sin(a), prof[:, :1] * np.ones(12), prof[:, 1:] * wob * np.cos(a)], -1); grid(V, uv('hair', np.linspace(0, 1, 12)[None] * np.ones((6, 1)), np.linspace(0, .9, 6)[:, None] * np.ones(12)), base + [0, .05, 0], np.repeat([.25, .35, .5, .6, .6, .6], 12))   # horse hair: a core ...
    for r in range(24):                         # ... and locks that rise, spread and fall
        a = r * 2.39996; k = ((r + .5) / 24) ** .8; h = top * (1 - .30 * k) * rng.uniform(.95, 1.); s = np.array([0, .35, .62, .85, 1.]); R = .004 + (.005 + .027 * k) * s ** 1.5 * rng.uniform(.9, 1.1); y = h * np.interp(s, [0, .35, .62, .85, 1], [0, .55, .93, 1 - .10 * k, .97 - .42 * k]); q = a + rng.normal(0, .25) * s
        dr = np.stack([np.sin(q), 0 * q, np.cos(q)], 1); sd = np.stack([np.cos(q), 0 * q, -np.sin(q)], 1); wd = np.array([.0025, .0058, .0062, .0045, .0003]); V = base + np.stack([dr * R[:, None] + np.outer(y, [0, 1, 0]) + sd * (wd * e)[:, None] for e in (-1, 1)], 1); u0 = rng.uniform(0, .8); N = np.stack([dr + sd * .7 * e + [0, .15, 0] for e in (-1, 1)], 1)
        put(V.reshape(-1, 3), N.reshape(-1, 3), uv('hair', np.tile([u0, u0 + .18], 5), np.repeat(s, 2)), [f for i in range(4) for f in ((2 * i, 2 * i + 2, 2 * i + 3), (2 * i, 2 * i + 3, 2 * i + 1))], np.repeat([.3, .5, .7, .75, .8], 2) * rng.uniform(.8, 1.1))
def disc(c, n, r, w, name='bronze', k=8, hgt=.003):
    x = np.cross([0, 1., 0], n); x /= np.linalg.norm(x); y = np.cross(n, x); a = np.linspace(0, 2 * np.pi, k, endpoint=False); d_ = np.outer(np.cos(a), x) + np.outer(np.sin(a), y); V = np.concatenate([[c + n * hgt], c + d_ * r * .7 + n * hgt * .8, c + d_ * r]); N = np.concatenate([[n], n + d_ * .4, n * .2 + d_]); U = uv(name, np.r_[.5, .5 + .3 * np.cos(a), .5 + .45 * np.cos(a)], np.r_[.5, .5 + .3 * np.sin(a), .5 + .45 * np.sin(a)]); j = np.arange(k); q = (j + 1) % k
    put(V, N, U, np.concatenate([np.stack([0 * j, 1 + j, 1 + q], 1), np.stack([1 + j, 1 + k + j, 1 + k + q], 1), np.stack([1 + j, 1 + k + q, 1 + q], 1)]), 1., w(V))
def trimmings():
    bi = np.unique(BODY[LEA & (fp[:, 1] < 1.2)]); Q = P[bi]; a = np.arctan2(Q[:, 0], Q[:, 2] + .005); r = np.hypot(Q[:, 0], Q[:, 2] + .005); G = np.linspace(-np.pi, np.pi, 73); rr = np.array([r[np.abs((a - g + np.pi) % (2 * np.pi) - np.pi) < .11].max() for g in G]); rr[-1] = rr[0]; rr = gf(rr[:-1], 1.2, mode='wrap'); rr = np.r_[rr, rr[:1]]; tb = cKDTree(Q); y0, y1 = Q[:, 1].min(), Q[:, 1].max()
    def ring(k): g = (k + np.pi) % (2 * np.pi) - np.pi; o = np.stack([np.sin(k), 0 * k, np.cos(k)], 1); return o * np.interp(g, G, rr)[:, None] + [0, (y0 + y1) / 2, -.005], o
    wb = lambda V: carry(V, tb, bi)[0]; h = (y1 - y0) / 2; tube(ring, [(h, -.007, 0), (h - .001, .0005, .04), (0, .0016, .5), (-h + .001, .0005, .96), (-h, -.007, 1)], 'belt', 4, .92, wb, n=48)
    c, o = ring(np.linspace(-.17, .15, 9)); s = np.linspace(0, 1, 9); wd = np.interp(s, [0, .12, .5, .85, 1], [.004, .0115, .0085, .0045, .0035]); th = np.interp(s, [0, .3, .6, .85, 1], [.004, .009, .010, .007, .012]); K = np.linspace(-np.pi / 2, np.pi / 2, 5); V = np.stack([c + o * (.001 + th * np.cos(k))[:, None] + np.array([0, 1, 0]) * (wd * np.sin(k))[:, None] for k in K]); grid(V, uv('bronze', s[None] * np.ones((5, 1)), np.linspace(.1, .5, 5)[:, None] * np.ones(9)), c.mean(0) - [0, 0, .03], 1., wb(V.reshape(-1, 3)))   # belt hook (帶鉤)
    # shoulder straps over the robe, front to back, and silk edging on the chest and back
    ci = np.unique(BODY[CLOTH & (fp[:, 1] > 1.15) & (np.abs(fp[:, 0]) < .24)]); cf = BODY[CLOTH & (fp[:, 1] > 1.15)]; A_, B_, C_ = P[cf].transpose(1, 0, 2)
    def height(x, z):
        d1, d2 = B_ - A_, C_ - A_; D = d1[:, 0] * d2[:, 2] - d2[:, 0] * d1[:, 2]; D = np.where(np.abs(D) < 1e-12, 1e-12, D); u = ((x - A_[:, 0]) * d2[:, 2] - d2[:, 0] * (z - A_[:, 2])) / D; v = (d1[:, 0] * (z - A_[:, 2]) - (x - A_[:, 0]) * d1[:, 2]) / D; k = (u >= -.01) & (v >= -.01) & (u + v <= 1.01); return (A_[:, 1] + u * d1[:, 1] + v * d2[:, 1])[k].max() if k.any() else -9
    tc = cKDTree(P[ci]); ft, bt = EDGE['fr1'][0], EDGE['bk2'][0]
    for s in (1, -1):
        x = s * .104; near_ = lambda E: E[np.argmin(np.abs(E[:, 0] - x))]; f, b = near_(ft), near_(bt); Z = np.linspace(f[2] - .012, b[2] + .010, 11); yy = np.array([max(height(x + d, z) for d in (-.016, 0, .016)) for z in Z]); ok = yy > 0; yy = np.interp(np.arange(11), np.arange(11)[ok], yy[ok]); yy = np.maximum(gf(yy, .8, mode='nearest'), yy - .002) + .006
        M = np.concatenate([[f + [0, -.030, .0075]], [f + [0, .002, .006]], np.stack([np.full(11, x), yy, Z], 1), [b + [0, .002, -.006]], [b + [0, -.030, -.0085]]]); M[:, 0] = x; M[2:-2] = gf(M, (.9, 0), mode='nearest')[2:-2]; n = len(M); T_ = np.gradient(M, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); O = np.cross(T_, [1., 0, 0]); O *= np.sign((O * (M - [x, 1.25, 0])).sum(1, keepdims=True)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=1))] ; L = L / L[-1] * .98
        V = np.stack([M + np.array([e, 0, 0]) + O * q for e, q in ((-.0175, -.003), (-.0165, .0008), (.0165, .0008), (.0175, -.003))]); w1, w2 = carry(V.reshape(-1, 3), tc, ci)[0], carry(V.reshape(-1, 3))[0]; k = np.tile(np.clip((np.abs(np.arange(n) - (n - 1) / 2) - (n / 2 - 3)), 0, 1), 4)[:, None]
        U = uv('strap', L[None] * np.ones((4, 1)), np.array([.0, .03, .97, 1])[:, None] * np.ones(n)); m = np.array([x, 1.2, 0]); grid(V, U, m, .85, w1 * (1 - k) + w2 * k)
        for e, i in ((f, 0), (b, -1)): c = M[i] + O[i] * .001 + [0, .010, 0]; disc(c, O[i], .0105, lambda V: carry(V)[0])
    for nme in ('fr1', 'bk2'):
        E, _ = even(EDGE[nme][0], 11); o = E - [0, 0, -.005]; o[:, 1] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); V = np.stack([E + o * a + [0, y, 0] for a, y in ((-.003, -.010), (-.002, .0035), (.0048, .0035), (.0068, -.0125))]); L = np.linspace(0, 1, 11) * .98; grid(V, uv('tape', L[None] * np.ones((4, 1)), np.array([.0, .1, .25, 1])[:, None] * np.ones(11)), lambda V: (V - [0, 1.3, -.005]) * [1, .3, 1], .9, carry(V.reshape(-1, 3))[0])

# ---------------------------------------------------------------- write
def save():
    ub, inv = np.unique(BODY[KEEP], return_inverse=True); A = {k: [v[ub]] for k, v in OLD.items()}; F = [inv.reshape(-1)]; n = len(ub)
    for V, N, U, f, c, w in PARTS:
        o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q = np.round(q / q.sum(1, keepdims=True) * 255).astype(int); q[:, 0] += 255 - q.sum(1); o = np.where(q > 0, o, 0)
        for k, v in (('POSITION', V.astype('<f4')), ('NORMAL', N.astype('<f4')), ('TEXCOORD_0', (np.clip(U, 0, 1) * 65535 + .5).astype('<u2')), ('COLOR_0', (np.c_[c, np.ones(len(c))] * 65535 + .5).astype('<u2')), ('JOINTS_0', o.astype('u1')), ('WEIGHTS_0', q.astype('u1'))): A[k].append(v)
        F.append(f.reshape(-1) + n); n += len(V)
    ua, ia = np.unique(ARMS, return_inverse=True); [A[k].append(v[ua]) for k, v in OLD.items()]; s0 = sum(map(len, F)); F.append(ia.reshape(-1) + n); n += len(ua); assert n < 65535
    for w in WP: w['start'] += s0 - S0
    used, buf, av_, ab, seen = {}, bytearray(), [], [], {}; new = {}
    def view(data, target=None):
        buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(data)}; v.update({'target': target} if target else {}); buf.extend(data); ab.append(v); return len(ab) - 1
    def old(i):
        if i in used: return used[i]
        a = json.loads(json.dumps(J['accessors'][i]))
        def mv(o):
            if 'bufferView' in o:
                b = o['bufferView']
                if b not in seen: v = J['bufferViews'][b]; assert 'byteStride' not in v; seen[b] = view(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v.get('target'))
                o['bufferView'] = seen[b]
        mv(a); [mv(a['sparse'][k]) for k in ('indices', 'values') if 'sparse' in a]; av_.append(a); used[i] = len(av_) - 1; return used[i]
    def fresh(X, ct, ty, tg, norm=False, mm=False): a = {'bufferView': view(np.ascontiguousarray(X).tobytes(), tg), 'componentType': ct, 'count': len(X), 'type': ty}; a.update({'normalized': True} if norm else {}); a.update({'min': X.min(0).tolist(), 'max': X.max(0).tolist()} if mm else {}); av_.append(a); return len(av_) - 1
    spec = dict(POSITION=(5126, 'VEC3', False, True), NORMAL=(5126, 'VEC3', False, False), TEXCOORD_0=(5123, 'VEC2', True, False), COLOR_0=(5123, 'VEC4', True, False), JOINTS_0=(5121, 'VEC4', False, False), WEIGHTS_0=(5121, 'VEC4', True, False))
    for m in J['meshes']:
        for p in m['primitives']:
            if p is PR: p['attributes'] = {k: fresh(np.concatenate(A[k]), spec[k][0], spec[k][1], 34962, spec[k][2], spec[k][3]) for k in A}; p['indices'] = fresh(np.concatenate(F).astype('<u2'), 5123, 'SCALAR', 34963); continue
            p['attributes'] = {k: old(i) for k, i in p['attributes'].items()}; p['indices'] = old(p['indices'])
            if 'targets' in p: p['targets'] = [{k: old(i) for k, i in t.items()} for t in p['targets']]
    for s in J['skins']: s['inverseBindMatrices'] = old(s['inverseBindMatrices'])
    for a in J.get('animations', []):
        for s in a['samplers']: s['input'], s['output'] = old(s['input']), old(s['output'])
    buf.extend(b'\0' * (-len(buf) % 4)); J['accessors'], J['bufferViews'], J['buffers'] = av_, ab, [{'byteLength': len(buf)}]; js = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); js += b' ' * (-len(js) % 4)
    open(f'{OUT}/wei_sword.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf))
    tri = sum(J['accessors'][p['indices']]['count'] // 3 for m in J['meshes'] for p in m['primitives']); print('plates', NP[0], 'triangles', tri, 'vertices', n, 'KB', os.path.getsize(f'{OUT}/wei_sword.glb') // 1024)
if __name__ == '__main__':
    os.makedirs(f'{OUT}/tex', exist_ok=True); armour(); helmet(); trimmings(); save(); sheet()
