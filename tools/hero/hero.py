"""The protagonist: a young Taiwanese man in an open work jacket, T-shirt, jeans, sneakers and a backpack. Made of parts already in this library:
body and clothes of modern/realistic/characters/guest_5 (recoloured), head of three-kingdoms/realistic/characters/army_cloth (East Asian face),
plus short hair, backpack and straps made here. One mesh, one picture, the 15 bones of people_clips, so games pose it like every other person here.
  python3 tools/hero/hero.py          needs numpy scipy opencv; writes styles/taiwan/realistic/characters/people/survivor_man.glb
Change a colour in LOOK or a shape below and run it again."""
import json, struct, os, numpy as np, cv2, argparse
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
MODERN = LIB + '/styles/modern/realistic/'; ARMY = LIB + '/styles/three-kingdoms/realistic/characters/'
OUT_DEFAULT = LIB + '/styles/taiwan/realistic/characters/people/survivor_man.glb'
HEIGHT = 1.75

def get_args():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=7)
    parser.add_argument('--lod', type=int, default=0, help='0: high (54k tris), 1: mid (13k tris, no subdivision)')
    parser.add_argument('--out', type=str, default=OUT_DEFAULT)
    return parser.parse_args()

args = get_args()
rng = np.random.RandomState(args.seed)

# colours in RGB
LOOK = dict(jacket=(84, 92, 66), shirt=(168, 168, 164), jeans=(52, 68, 96), shoe=(62, 62, 66), sole=(208, 204, 196), pack=(52, 50, 48), strap=(34, 33, 32), hair=(26, 21, 18))
if args.seed != 7:
    # Randomize some colours if seed is different
    LOOK['jacket'] = tuple(rng.randint(40, 120, 3))
    LOOK['shirt'] = tuple(rng.randint(150, 220, 3))
    LOOK['jeans'] = tuple(rng.randint(30, 80, 3))

SIZE = 2048
BROW = [(56, 182), (78, 170), (108, 166), (146, 181)]   # from the middle of the doubled face picture to the end of an eyebrow

CT = {5121: 'u1', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def load(f):
    raw = open(f, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n]); B = raw[28 + n:]
    def get(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = NC[a['type']]; d = np.dtype(CT[a['componentType']])
        x = np.ndarray((a['count'], c), d, B, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', d.itemsize * c), d.itemsize)).copy()
        return x.astype('f4') / np.iinfo(d).max if a.get('normalized') else x
    meshes = {m.get('name'): {k: get(v) for k, v in m['primitives'][0]['attributes'].items()} | {'F': get(m['primitives'][0]['indices']).reshape(-1, 3).astype(int)} for m in J['meshes']}
    names = [J['nodes'][i]['name'] for i in J['skins'][0]['joints']]; at, up = {}, {}
    def walk(i, o, parent):
        nd = J['nodes'][i]; p = o + np.array(nd.get('translation', [0, 0, 0])); at[nd.get('name')] = p; up[nd.get('name')] = parent
        for c in nd.get('children', []): walk(c, p, nd.get('name'))
    for r in J['scenes'][0]['nodes']: walk(r, np.zeros(3), None)
    return meshes, names, at, up

def bgr(c): return np.array(c[::-1], np.float32)
def normals(P, F):
    N = np.zeros_like(P); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3): np.add.at(N, F[:, i], f)
    # points doubled along a seam share their normal
    _, inv = np.unique(np.round(P * 5000).astype(int), axis=0, return_inverse=True); S = np.zeros((inv.max() + 1, 3)); np.add.at(S, inv, N); N = S[inv]
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def noise(h, w, cell, seed):
    a = np.random.RandomState(seed).rand(h // cell + 2, w // cell + 2).astype(np.float32)
    return cv2.resize(a, ((w // cell + 2) * cell, (h // cell + 2) * cell), interpolation=cv2.INTER_CUBIC)[:h, :w] - .5

parts = []   # (positions, normals, uv in atlas pixels, joints, weights, triangles)
def add(P, N, uv, J, W, F):
    u, inv = np.unique(F, return_inverse=True)
    parts.append((P[u], N[u], uv[u], J[u], W[u], inv.reshape(-1, 3)))
atlas = np.zeros((SIZE, SIZE, 3), np.float32) + 40

guest, NAMES, AT, UP = load(MODERN + 'characters/guest_5.glb'); G = list(guest.values())[0]
army, ANAMES, AAT, _ = load(ARMY + 'army_cloth.glb'); S = army['Skin']
assert NAMES == ANAMES
HEAD, CHEST = NAMES.index('Head'), NAMES.index('Chest')

def spread(img, uv, tris, value):
    """Write a value given at every corner of the triangles into the picture, blended across each one"""
    h, w = img.shape[:2]
    for t in tris:
        a, b, c = q = uv[t]; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        lo = np.clip(np.floor(q.min(0)).astype(int) - 1, 0, [w - 1, h - 1]); hi = np.clip(np.ceil(q.max(0)).astype(int) + 2, 1, [w, h])
        if abs(d) < 1e-9 or (hi <= lo).any(): continue
        gy, gx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + .5
        w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / d; w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / d; w2 = 1 - w0 - w1
        inside = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        img[lo[1]:hi[1], lo[0]:hi[0]][inside] = (w0[..., None] * value[t[0]] + w1[..., None] * value[t[1]] + w2[..., None] * value[t[2]])[inside]

# ---------- the guest, in its pieces: each closed piece is one thing (jacket, shirt, a shoe, a button ...)
P, F = G['POSITION'].astype(float), G['F']; guv = G['TEXCOORD_0'] * [1152, 768]
_, inv = np.unique(np.round(P * 2000).astype(int), axis=0, return_inverse=True); E = inv[F]
lab = connected_components(coo_matrix((np.ones(E.size), (E.ravel(), E[:, [1, 2, 0]].ravel())), shape=(inv.max() + 1,) * 2), directed=False)[1][E[:, 0]]
kind = {}
for l in np.unique(lab):
    t = F[lab == l]; v = np.unique(t); lo, hi = P[v].min(0), P[v].max(0); u0 = guv[v].min(0)
    if len(t) > 1000: k = 'jacket' if hi[1] < 1.53 and lo[1] > .7 else 'jeans' if lo[1] < .2 else 'drop'   # the biggest of the rest is the head
    elif len(t) > 600: k = 'hand'
    elif hi[1] < .1: k = 'shoe'
    elif hi[1] < .95 and abs(lo[0]) > .2: k = 'cuff' if len(t) > 20 else 'drop'
    elif hi[1] < 1.05 and lo[1] > .9: k = 'jacket'                                                           # pocket flaps
    elif len(t) == 304: k = 'lapel'
    elif len(t) == 192: k = 'collar'
    else: k = 'drop'                                                                                          # bow tie, eyes, buttons
    kind[l] = k
K = np.array([kind[l] for l in lab])
tex = cv2.imread(MODERN + 'tex/guest_5_c.jpg').astype(np.float32); H, Wd = tex.shape[:2]
def mask(tris, grow=4):
    m = np.zeros((H, Wd), np.uint8)
    for t in tris: cv2.fillConvexPoly(m, np.round(guv[t]).astype(np.int32), 1); cv2.polylines(m, [np.round(guv[t]).astype(np.int32)], True, 1, 1)
    return cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=grow) > 0
lum = tex @ [.114, .587, .299]
def dye(m, colour, contrast, grain, core):
    mid = np.median(lum[core & m]) if (core & m).any() else 128
    shade = np.clip(1 + (lum - mid) / max(mid, 40) * contrast, .35, 1.55) + noise(H, Wd, 2, 3) * grain + noise(H, Wd, 9, 4) * grain * .8
    tex[m] = np.clip(bgr(colour) * shade[m][:, None], 0, 255)
core = {k: mask(F[K == k], 0) for k in set(K)}
skin_old = tex[core['hand']].mean(0)
m = mask(F[K == 'jeans']); dye(m, LOOK['jeans'], .9, .22, core['jeans'])
yy, xx = np.mgrid[0:H, 0:Wd]; tex[m] *= (1 + .07 * np.sin((xx + yy) * 1.9))[m][:, None]                       # twill
m = mask(F[(K == 'jacket') | (K == 'cuff')]); dye(m, LOOK['jacket'], .95, .14, core['jacket'])
dye(mask(F[K == 'lapel'], 1), tuple(int(c * .82) for c in LOOK['jacket']), .5, .14, core['lapel'])
where = np.zeros((H, Wd, 3), np.float32) - 9
front = F[(K == 'jacket') & (P[F][:, :, 2].mean(1) > .02)]
spread(where, guv, front, P)
# the T-shirt: the evening shirt's studs and pleats are blurred away
x, y, z = where[..., 0], where[..., 1], where[..., 2]
vee = (z > .02) & (y > 1.13) & (y < 1.56) & (np.abs(x) < .012 + .085 * np.clip((y - 1.13) / .34, 0, 1))
soft = cv2.GaussianBlur(lum, (0, 0), 9); m = vee
# what is sewn on: drawn by where each dot of the picture sits on the body (metres, before the model is scaled)
body = np.zeros((H, Wd, 3), np.float32) - 9
spread(body, guv, F[(K == 'jacket') | (K == 'jeans') | (K == 'lapel')], P)
bx, by, bz = body[..., 0], body[..., 1], body[..., 2]; ax = np.abs(bx)
coat = mask(F[K == 'jacket'], 2) & ~vee & (by > -1); legs = mask(F[K == 'jeans'], 2) & (by > -1)
def stroke(where, d, width=.0028, shade=.55):
    k = where & (np.abs(d) < width); tex[k] *= shade
    k = where & (np.abs(d - width * 2) < width * .7); tex[k] = np.clip(tex[k] * 1.28, 0, 255)      # the lit side of the seam
front = coat & (bz > .02)
chest = front & (ax > .055) & (ax < .150) & (by > 1.215) & (by < 1.335)
for d in (by - 1.335, by - 1.300 + .25 * np.abs(ax - .102) * .4, by - 1.215): stroke(chest, d)
for d in (ax - .055, ax - .150): stroke(chest, d)
tex[chest & (by > 1.300)] *= .90
tex[chest & (np.hypot(ax - .102, by - 1.303) < .0075)] = (38, 40, 40)                             # snaps
stroke(front & (by < 1.13), bx - .004, .0035, .35); stroke(front & (by < 1.13), bx + .012, .002, .7)   # zipper and its cover
teeth = front & (by < 1.13) & (ax < .004) & (np.mod(by, .012) < .006); tex[teeth] = (120, 126, 128)
for d in (by - 1.40 + ax * .15,): stroke(coat & (ax < .17), d)                                     # yoke
stroke(coat & (bz < 0), bx, .0025, .7)
hem = coat & (by < .875) & (ax < .2); tex[hem] *= (.78 + .10 * np.sin(np.arctan2(bx, bz) * 150))[hem][:, None]; stroke(coat & (ax < .2), by - .875)
cuff = coat & (ax > .25) & (by < .945); tex[cuff] *= (.75 + .10 * np.sin(bz * 900 + bx * 900))[cuff][:, None]
# folds where cloth bunches: elbows, waist, knees, ankles
def folds(where, y, spread_, depth):
    k = where & (np.abs(by - y) < spread_)
    w = np.sin((by - y) * 190 + bx * 55 + noise(H, Wd, 23, 31) * 7) * depth * (1 - np.abs(by - y) / spread_)
    tex[k] = np.clip(tex[k] * (1 + w)[k][:, None], 0, 255)
folds(coat & (ax > .22), 1.14, .07, .17); folds(coat & (ax < .2), .99, .09, .09); folds(legs, .52, .09, .12); folds(legs, .14, .08, .16)
stitch = (70, 130, 190)                                                                           # orange thread, BGR
for k, d in ((legs & (bz > .02) & (by > .80), np.hypot((ax - .155) * 1.0, by - .935) - .075), (legs & (bz < -.02) & (by > .76) & (by < .90), np.abs(ax - .085) - .048),
             (legs & (bz < -.02) & (ax > .037) & (ax < .133), by - .775 - .25 * np.abs(ax - .085)), ):
    on = k & (np.abs(d) < .0022); tex[on] = tex[on] * .35 + np.float32(stitch) * .65
    on = k & (np.abs(d - .005) < .002); tex[on] *= .7
worn = legs & (bz > 0); w = np.exp(-((by - .66) / .11) ** 2) * .35 + np.exp(-((by - .50) / .05) ** 2) * .25
tex[worn] = np.clip(tex[worn] * (1 + w[worn])[:, None], 0, 255)
tex[m] = np.clip(bgr(LOOK['shirt']) * (np.clip(soft / 190, .75, 1.08) + noise(H, Wd, 2, 5) * .16)[m][:, None], 0, 255)
shoes = F[K == 'shoe']; dye(mask(shoes), LOOK['shoe'], .6, .12, core['shoe'])
sole = mask(shoes[P[shoes][:, :, 1].max(1) < .035], 1); tex[sole] = bgr(LOOK['sole']) * (1 + noise(H, Wd, 3, 6) * .1)[sole][:, None]

# ---------- the head and neck, from the soldier; put where the guest's head bone is
AP, AF = S['POSITION'].astype(float), S['F']; auv = S['TEXCOORD_0'] * 1024
keep = AF[(AP[AF][:, :, 1].max(1) > 1.36) & (np.abs(AP[AF][:, :, 0]).max(1) < .13)]
low = np.clip((1.535 - AP[:, 1]) / .06, 0, 1)                                                                # the neck narrows as it goes under the collar
AP[:, 0] *= 1 - .4 * low; AP[:, 2] = AT['Head'][2] + (AP[:, 2] - AT['Head'][2]) * (1 - .3 * low); AP[:, 1] = np.maximum(AP[:, 1], 1.45)
AP = AP + (AT['Head'] - AAT['Head'])
face = cv2.imread(ARMY + 'tex/army_face_base.jpg').astype(np.float32)
# the baked tint of the soldier's skin (linear light), painted into the picture
# a day's stubble, taken from the soldier next to him on the sheet: without it he looks like a boy
jaw = np.clip((np.arange(420) - 215) / 60, 0, 1)[:, None, None] * .45
face[:420, :512] = face[:420, :512] * (1 - jaw) + face[:420, 512:1024] * jaw
tint = np.ones((1024, 1024, 3), np.float32)
C = S['COLOR_0'][:, :3][:, ::-1]
spread(tint, auv, keep, C)
tint = cv2.GaussianBlur(tint, (0, 0), 2)
face = np.clip((face / 255) ** 2.2 * np.clip(tint * 1.08, 0, 1), 0, 1) ** (1 / 2.2) * 255
FACE_AT = (0, 1200); EYE_AT = (1040, 1200)
crop = cv2.resize(face[0:420, 0:512], (1024, 840), interpolation=cv2.INTER_LANCZOS4)
brow = np.zeros((840, 1024), np.float32)
for side in (-1, 1):
    pts = np.array([[512 + side * x, y] for x, y in BROW], np.int32); cv2.polylines(brow, [pts], False, 1, 9, cv2.LINE_AA)
brow = cv2.GaussianBlur(brow, (0, 0), 2.5) * (.55 + noise(840, 1024, 3, 41) * .9)
crop = crop * (1 - np.clip(brow, 0, .8)[..., None]) + bgr((34, 24, 20)) * np.clip(brow, 0, .8)[..., None]
crop = np.clip(crop + (crop - cv2.GaussianBlur(crop, (0, 0), 2.2)) * .8, 0, 255)                            # clearer brows, lids, lips
atlas[FACE_AT[1]:FACE_AT[1] + 840, :1024] = crop[:SIZE - FACE_AT[1]]
atlas[EYE_AT[1]:EYE_AT[1] + 200, EYE_AT[0]:EYE_AT[0] + 200] = cv2.imread(ARMY + 'tex/army_face_base.jpg')[824:1024, 200:400]
eye = auv[:, 1] > 700
huv = np.where(eye[:, None], auv - [200, 824] + EYE_AT, auv * 2 + FACE_AT)
AJ, AW = S['JOINTS_0'].astype(int), S['WEIGHTS_0'].astype(float)
thick = np.clip(1 - np.abs(AP[:, 1] - 1.545) / .06, 0, 1) * (AP[:, 1] < 1.575)
AP[:, 0] *= 1 + .16 * thick; AP[:, 2] = AT['Head'][2] + (AP[:, 2] - AT['Head'][2]) * (1 + .10 * thick)
jawline = np.exp(-((AP[:, 1] - (AT['Head'][1] + .045)) / .035) ** 2) * (AP[:, 2] > AT['Head'][2])
AP[:, 0] *= 1 + .04 * jawline
grow = 1 + .05 * np.clip((AP[:, 1] - 1.50) / .08, 0, 1)                                                      # an adult's head on these shoulders
AP = AT['Head'] + (AP - AT['Head']) * grow[:, None]
AN = normals(AP, AF)
add(AP, AN, huv, AJ, AW, keep)
cheek = (face[215:250, 165:205].reshape(-1, 3).mean(0) + face[215:250, 305:345].reshape(-1, 3).mean(0)) / 2
# the guest's hands get the same skin
m = mask(F[K == 'hand'], 3); wrist = mask(F[(K == 'hand') & (P[F][:, :, 1].min(1) > .875)], 3); white = wrist & (tex.min(2) > 140) & (tex.max(2) - tex.min(2) < 45)
tex[white] = bgr(LOOK['jacket']) * (lum[white] / 200)[:, None]; m &= ~white; tex[m] = np.clip(tex[m] * (cheek / skin_old), 0, 255)

atlas[:1152, :1728] = np.clip(cv2.resize(tex, (1728, 1152), interpolation=cv2.INTER_LANCZOS4), 0, 255)
for k in ('jacket', 'jeans', 'shoe', 'hand', 'cuff', 'lapel'):
    add(P, G['NORMAL'].astype(float), guv * 1.5, G['JOINTS_0'].astype(int), G['WEIGHTS_0'].astype(float), F[K == k])

# ---------- short hair: the scalp the picture paints dark, lifted off the head
hy, hz = AT['Head'][1], AT['Head'][2]
turn = np.abs(np.arctan2(AP[:, 0], AP[:, 2] - hz))                                                            # 0 at the face, pi at the nape
line = hy + np.interp(turn, [0, .55, 1.0, 1.30, 1.45, 1.75, 2.2, np.pi], [.192, .190, .162, .100, .152, .142, .078, .062])
line += .007 * np.sin(np.arctan2(AP[:, 0], AP[:, 2] - hz) * 23) * np.exp(-turn) + .003 * np.sin(turn * 41)
above = AP[:, 1] - line
hair = keep[(above[keep].max(1) > 0) & (above[keep].min(1) > -.035) & ~eye[keep].any(1)]
taper = np.clip(above / .025, 0, 1)
top = np.clip((AP[:, 1] - hy - .17) / .05, 0, 1); quiff = top * np.clip((AP[:, 2] - hz) / .08, 0, 1)
lift = .0018 + taper * (.0045 + .016 * top + .016 * quiff)
HQ = AP.copy(); HQ[:, 1] = np.maximum(AP[:, 1], line)
HP = HQ + AN * (lift * (1 + np.random.RandomState(9).rand(len(AP)) * .35 * taper))[:, None]
HAIR_AT = np.array([1280, 1200])
th = np.arctan2(HP[:, 0], HP[:, 2] - AT['Head'][2]); huv2 = HAIR_AT + np.stack([(th / (2 * np.pi) + .5) * 511, np.clip((hy + .26 - HP[:, 1]) / .24, 0, 1) * 255], 1)
strands = 1 + noise(256, 512, 2, 11) * .5 + cv2.resize(noise(32, 256, 1, 12), (512, 256)) * 1.1
atlas[1200:1456, 1280:1792] = np.clip(bgr(LOOK['hair']) * strands[..., None] * 1.15, 0, 255)
add(HP, normals(HP, hair), huv2, AJ, AW, hair)

# ---------- backpack and its straps, all carried by the chest
def patch(x, y, w, h, colour, seed):
    atlas[y:y + h, x:x + w] = np.clip(bgr(colour) * (1 + noise(h, w, 2, seed) * .28 + noise(h, w, 17, seed + 1) * .25)[..., None], 0, 255)
patch(1280, 1500, 512, 512, LOOK['pack'], 13); patch(1800, 1200, 240, 800, LOOK['strap'], 15)
for y in (1640, 1900): atlas[y:y + 5, 1290:1780] = bgr((20, 20, 20)); atlas[y + 2:y + 3, 1290:1780] = bgr((110, 108, 100))   # zippers
def rigid(Q, F, uv):
    Q = np.array(Q, float); n = len(Q); J = np.zeros((n, 4), int); J[:, 0] = CHEST; W = np.zeros((n, 4)); W[:, 0] = 1
    F = np.array(F); add(Q, normals(Q, F), np.array(uv, float), J, W, F)
def lump(centre, half, round_, top, uv_box):
    """A rounded box: a superellipsoid, narrower at the top"""
    A, B = 28, 18; Q, U, T = [], [], []
    pw = lambda c: np.sign(c) * np.abs(c) ** round_
    for i in range(B + 1):
        v = -np.pi / 2 + i / B * np.pi
        for j in range(A + 1):
            u = j / A * 2 * np.pi; x, y, z = pw(np.cos(v)) * pw(np.cos(u)), pw(np.sin(v)), pw(np.cos(v)) * pw(np.sin(u))
            Q.append([centre[0] + x * half[0] * (1 - top * max(y, 0)), centre[1] + y * half[1], centre[2] + z * half[2]])
            U.append([uv_box[0] + j / A * uv_box[2], uv_box[1] + (1 - i / B) * uv_box[3]])
    for i in range(B):
        for j in range(A):
            k = i * (A + 1) + j; T += [[k, k + A + 1, k + 1], [k + 1, k + A + 1, k + A + 2]]
    rigid(Q, T, U)
jk = np.unique(F[K == 'jacket']); JP = P[jk]
back = JP[(np.abs(JP[:, 0]) < .1) & (JP[:, 1] > 1.1) & (JP[:, 1] < 1.38), 2].min()
lump((0, 1.245, back - .070), (.150, .200, .078), .45, .18, (1282, 1502, 508, 508))
lump((0, 1.170, back - .148), (.105, .095, .030), .50, .10, (1282, 1750, 508, 250))
# the ribbed neck band of the T-shirt
ny = 1.515; band = AP[np.unique(keep)]; band = band[np.abs(band[:, 1] - ny) < .022]; band = band[np.abs(band[:, 0]) < .085]
cz = (band[:, 2].min() + band[:, 2].max()) / 2; rx = np.percentile(np.abs(band[:, 0]), 92) + .006; rz = (band[:, 2].max() - band[:, 2].min()) / 2 + .006
Q, U, T = [], [], []
for i, (grow, up) in enumerate(((1.45, -.040), (1.16, -.006), (1.04, .012), (.92, .004))):
    for j in range(33):
        a = j / 32 * 2 * np.pi; front = max(np.cos(a), 0)                                                     # dips at the throat
        Q.append([np.sin(a) * rx * grow, ny + up - .022 * front, cz + np.cos(a) * rz * grow]); U.append([2000 - 8 * j % 32, 40 + i * 30])
for i in range(3):
    for j in range(32):
        k = i * 33 + j; T += [[k, k + 1, k + 33], [k + 1, k + 34, k + 33]]
atlas[0:180, 1728:2048] = np.clip(bgr(LOOK['shirt']) * (1 + noise(180, 320, 2, 21) * .12 + .06 * np.sin(np.arange(320) * 1.6))[..., None], 0, 255)
U = [[1760 + (j % 33) * 7, 40 + (j // 33) * 30] for j in range(len(Q))]
rigid(Q, T, U)
def surface(x, y, front):
    near = JP[(np.abs(JP[:, 0] - x) < .03) & (np.abs(JP[:, 1] - y) < .03), 2]
    return (near.max() if front else near.min()) if len(near) else (.1 if front else back)
for side in (-1, 1):
    top = JP[(np.abs(JP[:, 0] - side * .11) < .025), 1].max()
    path = [(side * .100, 1.36, back - .02)] + [(side * .108, top + .012, z) for z in (-.045, 0, .035)]
    path += [(side * x, y, surface(side * x, y, True) + .011) for x, y in ((.108, 1.43), (.110, 1.37), (.115, 1.31), (.128, 1.25), (.146, 1.19))]
    path += [(side * .168, 1.15, .05), (side * .175, 1.14, -.05), (side * .120, 1.11, back - .04)]
    path = np.array(path, float)
    path = np.array([np.interp(np.linspace(0, len(path) - 1, 48), np.arange(len(path)), path[:, i]) for i in range(3)]).T
    for _ in range(3): path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
    Q, U, T = [], [], []
    for i, p in enumerate(path):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; d /= np.linalg.norm(d)
        across = np.array([1., 0, 0]) - d * d[0]; across /= np.linalg.norm(across); out = np.cross(d, across)
        if out @ (p - [p[0], 1.28, 0]) < 0: out = -out
        for j, (a, o) in enumerate(((-.024, 0), (-.016, .010), (.016, .010), (.024, 0))):
            Q.append(p + across * a + out * o); U.append([1806 + j * 70, 1206 + i / 47 * 780])
    for i in range(len(path) - 1):
        for j in range(3):
            k = i * 4 + j; t = [[k, k + 4, k + 1], [k + 1, k + 4, k + 5]]
            T += t
    T = np.array(T); Q = np.array(Q)
    n = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); c = Q[T].mean(1) - [0, 1.28, 0]; c[:, 0] = 0
    if np.einsum('ij,ij->', n, c) < 0: T = T[:, ::-1]
    rigid(Q, T, U)

# ---------- one mesh, one picture, one file
off = np.cumsum([0] + [len(p[0]) for p in parts])
P, N, UV, J, W = [np.concatenate([p[i] for p in parts]) for i in range(5)]; F = np.concatenate([p[5] + off[i] for i, p in enumerate(parts)])
scale = HEIGHT / (P[:, 1].max() - P[:, 1].min()); floor = P[:, 1].min(); P = (P - [0, floor, 0]) * scale
AT = {n: (p - [0, floor, 0]) * scale if UP.get(n) is not None else p for n, p in AT.items()}
UV = np.clip(UV / SIZE, .0005, .9995)

# every triangle into four, the new points bulged along the normals (PN triangles), so heads, shoulders and legs are round
if args.lod == 0:
    dense = np.zeros((len(P), len(NAMES))); np.add.at(dense, (np.arange(len(P))[:, None], J), W)
    edges, faces = np.unique(np.sort(F[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1), axis=0, return_inverse=True)
    a, b = edges[:, 0], edges[:, 1]; d = P[b] - P[a]
    bend = lambda i, v: (v * N[i]).sum(1)[:, None] * N[i]
    mid = (P[a] + P[b]) / 2 - .125 * (bend(a, d) + bend(b, -d))
    mn = N[a] + N[b]; mn /= np.linalg.norm(mn, axis=1, keepdims=True) + 1e-12
    m = len(P) + faces.reshape(-1, 3); x, y, z = F.T; p, q, r = m.T
    F = np.concatenate([np.stack(t, 1) for t in ((x, p, r), (p, y, q), (r, q, z), (p, q, r))])
    P = np.concatenate([P, mid]); N = np.concatenate([N, mn]); UV = np.concatenate([UV, (UV[a] + UV[b]) / 2]); dense = np.concatenate([dense, (dense[a] + dense[b]) / 2])
    J = np.argsort(-dense, axis=1)[:, :4]; W = np.take_along_axis(dense, J, 1); J = np.where(W > 0, J, 0)
    W = W / W.sum(1, keepdims=True); W8 = np.round(W * 255).astype(int); W8[np.arange(len(W8)), W8.argmax(1)] += 255 - W8.sum(1)
else:
    W8 = np.round(W * 255).astype(int); W8[np.arange(len(W8)), W8.argmax(1)] += 255 - W8.sum(1)

assert len(P) < 65536
ok, jpg = cv2.imencode('.jpg', atlas.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])
blob, views, accs = bytearray(), [], []
def view(data):
    while len(blob) % 4: blob.append(0)
    views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data))); blob.extend(data); return len(views) - 1
def acc(a, ct, typ, **more):
    accs.append(dict(bufferView=view(np.ascontiguousarray(a, CT[ct]).tobytes()), componentType=ct, count=len(a), type=typ, **more)); return len(accs) - 1
attr = dict(POSITION=acc(P, 5126, 'VEC3', min=P.astype('f4').min(0).tolist(), max=P.astype('f4').max(0).tolist()), NORMAL=acc(N, 5126, 'VEC3'), TEXCOORD_0=acc(UV, 5126, 'VEC2'),
            JOINTS_0=acc(J, 5121, 'VEC4'), WEIGHTS_0=acc(W8, 5121, 'VEC4', normalized=True))
idx = acc(F.reshape(-1, 1), 5123, 'SCALAR')
ibm = np.stack([np.eye(4) for _ in NAMES])
for i, n in enumerate(NAMES): ibm[i, 3, :3] = -AT[n]
skin_ibm = acc(ibm.reshape(-1, 16), 5126, 'MAT4')
nodes = [dict(name=n) for n in NAMES]
for i, n in enumerate(NAMES):
    par = UP[n] if UP[n] in NAMES else None
    nodes[i]['translation'] = [round(float(x), 5) for x in AT[n] - (AT[par] if par else 0)]
    kids = [j for j, c in enumerate(NAMES) if UP[c] == n]
    if kids: nodes[i]['children'] = kids
nodes.append(dict(name='person', mesh=0, skin=0))
doc = dict(asset=dict(version='2.0', generator='meshmoor tools/hero/hero.py'), scene=0, scenes=[dict(nodes=[NAMES.index('Root'), len(NAMES)])], nodes=nodes,
           meshes=[dict(name='person', primitives=[dict(attributes=attr, indices=idx, material=0)])], skins=[dict(joints=list(range(len(NAMES))), inverseBindMatrices=skin_ibm)],
           materials=[dict(name='Person', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=.85))],
           textures=[dict(source=0, sampler=0)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], images=[dict(bufferView=view(jpg.tobytes()), mimeType='image/jpeg')],
           accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(blob))])
while len(blob) % 4: blob.append(0)
doc['buffers'][0]['byteLength'] = len(blob)
j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
open(args.out, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
print(args.out, len(F), 'tris', len(P), 'points', os.path.getsize(args.out) // 1024, 'KB', {k: int((K == k).sum()) for k in set(K)})
