"""What covers a bank beside a road: long grass that lies over the kerb, and stones half in the earth. Made to be drawn by the thousand.
  python3 tools/nature/bank.py          writes styles/modern/realistic/nature/bank/
grass   bent blades without a picture, coloured by their corners: dark at the root, here and there a dry one. Near 2 faces a blade, `_mid` fewer and
        wider ones, `_far` fewer still. NORMAL points mostly up, so a slope of grass takes the light of the slope. TEXCOORD_0.y = TEXCOORD_1.x = how much it
        moves in the wind, TEXCOORD_1.y = a number per blade
stones  the slate of ../slate_* (tools/nature/rocks.py and riverside.py), three sizes with their three levels on one picture, so all stones are one draw call"""
import io, json, math, os, struct
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); NAT = os.path.join(HERE, '../../styles/modern/realistic/nature'); OUT = os.path.join(NAT, 'bank'); os.makedirs(OUT + '/tex', exist_ok=True)
V = lambda *a: np.array(a, float)

def write(path, at, I, picture=None):
    """at = {name: (array, normalised bytes?)}"""
    b = b''; vw, ac = [], []
    def put(a, ct, ty, tg, mm=False, norm=False):
        nonlocal b; d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        if norm: x['normalized'] = True
        ac.append(x); return len(ac) - 1
    A = {k: put(np.round(np.c_[v, np.ones(len(v))].clip(0, 1) * 255).astype('u1'), 5121, 'VEC4', 34962, norm=True) if k == 'COLOR_0' else put(v.astype('<f4'), 5126, f'VEC{v.shape[1]}', 34962, k == 'POSITION') for k, v in at.items()}
    name = os.path.basename(path)[:-4]; mat = dict(name='Bank', doubleSided=picture is None, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.9)); j = dict(asset=dict(version='2.0', generator='meshmoor bank'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)])
    if picture: mat['pbrMetallicRoughness']['baseColorTexture'] = dict(index=0); j.update(images=[dict(uri=picture)], textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=0)))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], extensionsUsed=['EXT_texture_webp'], extensionsRequired=['EXT_texture_webp'])
    j.update(meshes=[dict(name=name, primitives=[dict(attributes=A, indices=put(np.asarray(I).ravel().astype('<u2'), 5123, 'SCALAR', 34963), material=0)])], materials=[mat], accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b); print(name, len(np.asarray(I).ravel()) // 3, 'triangles,', len(b) // 1024, 'KB')

# ---------- grass ----------
ROOT, LEAF, DRY = V(.030, .040, .012), V(.150, .205, .048), V(.330, .270, .110)
class Tuft:
    def __init__(s): s.P, s.N, s.C, s.W, s.I = [], [], [], [], []
    def blade(s, x, z, turn, L, lean, droop, w, cuts, tip, phase, root=ROOT, light=1., base=0.):
        """from x, z towards `turn`: leans by `lean` radians at the root and `droop` more at the tip. cuts = where it is cut across, from 0 to 1, the last one is a point"""
        d = V(math.cos(turn), 0, math.sin(turn)); side = V(-d[2], 0, d[0]); first = len(s.P); n = 12; p = V(x, base, z); line = [p]
        for i in range(n): a = lean + droop * ((i + .5) / n) ** 1.3; p = p + (d * math.sin(a) + V(0, 1, 0) * math.cos(a)) * L / n; line.append(p)
        for i, t in enumerate(cuts):
            c = line[round(t * n)]; half = w / 2 * (1 - .25 * t); k = 0 if i == len(cuts) - 1 else 1
            for q in ((-1, 1) if k else (0,)):
                s.P.append(c + side * half * q); m = V(0, 1, 0) + d * .38 + side * q * .22; s.N.append(m / np.linalg.norm(m)); s.C.append((root + (tip - root) * min(1, t * 1.25) ** .8) * light); s.W.append((2.2 * t * t, phase))
        for i in range(len(cuts) - 1):
            a = first + i * 2
            s.I += [(a, a + 2, a + 1)] if i == len(cuts) - 2 else [(a, a + 2, a + 3), (a, a + 3, a + 1)]
    def save(s, name): W = np.array(s.W); write(f'{OUT}/{name}.glb', dict(POSITION=np.array(s.P), NORMAL=np.array(s.N), TEXCOORD_0=np.c_[np.zeros(len(W)), W[:, 0]], TEXCOORD_1=W, COLOR_0=np.array(s.C)), s.I)

def grass(name, seed, radius, tall, lean, droop, dry, blades, width, cuts=((0, .5, 1), (0, .55, 1), (0, .6, 1)), stalks=(0, 0, 0)):
    """blades and width for the three levels. The far one is drawn 1.2 times as light as the others, see forest of partmoor"""
    for level, end in enumerate(('', '_mid', '_far')):
        r = np.random.default_rng(seed); t = Tuft(); k = 1 / 1.2 if level == 2 else 1.
        for i in range(blades[level]):
            a, q = i * 2.39996 + r.uniform(-.5, .5), math.sqrt((i + .5) / blades[level]) * radius; turn = a + r.normal(0, .8); L = r.uniform(*tall) * (1.12 - .35 * (q / radius) ** 2); d = r.random() < dry
            tip = (DRY if d else LEAF * r.uniform(.75, 1.3) * V(r.uniform(.85, 1.25), 1, r.uniform(.7, 1.1))); t.blade(q * math.cos(a), q * math.sin(a), turn, L, lean * r.uniform(.3, 1.5) * (.35 + .65 * q / radius), droop * r.uniform(.6, 1.35), width[level] * r.uniform(.8, 1.25), cuts[level], tip, r.random(), light=k * r.uniform(.85, 1.1), base=-.04)
        for i in range(stalks[level]):      # stems with a plume of seeds
            a, q = r.uniform(0, 6.28), radius * .5 * r.random(); L = r.uniform(1.05, 1.3) * tall[1]; turn, ln, w, ph = a + r.normal(0, .5), r.uniform(.08, .28), (.009, .015, .026)[level], r.random(); x, z = q * math.cos(a), q * math.sin(a); d = V(math.cos(turn), 0, math.sin(turn))
            t.blade(x, z, turn, L, ln, .25, w, (0, 1), DRY * .75, ph, light=k); top = V(x, 0, z) + (d * math.sin(ln + .1) + V(0, 1, 0) * math.cos(ln + .1)) * L * .78
            for s in range(2 if level == 0 else 1): t.blade(top[0], top[2], turn + s * 1.6, L * .24, ln + .1, .7, w * (2.6 if level == 0 else 2.4), (0, .45, 1), V(.33, .275, .155), ph, root=DRY * .9, light=k, base=top[1])
        t.save(name + end)
grass('bank_grass_a', 11, .42, (.48, .86), .55, .95, .10, (48, 16, 13), (.022, .055, .10))                       # knee high, the most of it
grass('bank_grass_b', 12, .50, (.24, .46), .75, .90, .14, (48, 16, 13), (.020, .056, .11))                       # low, lies over the edge of a road
grass('bank_grass_c', 13, .34, (.70, 1.05), .32, .85, .22, (38, 13, 11), (.017, .045, .085), stalks=(5, 2, 1))   # high, with seeds
grass('bank_sweep', 14, 1.35, (.45, .95), .45, .90, .14, (48, 32, 26), (.055, .15, .30), ((0, .5, 1), (0, 1), (0, 1)))   # a patch 2.7 m wide, for where single tufts are too many

# ---------- stones ----------
CELLS = {('boulder', ''): (0, 0, 512), ('slab', ''): (512, 0, 512), ('shard', ''): (0, 512, 512), ('boulder', '_mid'): (512, 512, 256), ('slab', '_mid'): (768, 512, 256), ('shard', '_mid'): (512, 768, 256), ('boulder', '_far'): (768, 768, 128), ('slab', '_far'): (896, 768, 128), ('shard', '_far'): (768, 896, 128)}
def fill(im):
    """colour for the empty parts of a picture, from what is beside them: no black edges on small copies"""
    a = np.asarray(im, float); ok = a.sum(2) > 24; a = a * ok[..., None]; w = ok.astype(float)
    for _ in range(40):
        s, n = np.zeros_like(a), np.zeros_like(w)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): s += np.roll(a * w[..., None], d, (0, 1)); n += np.roll(w, d, (0, 1))
        new = (w == 0) & (n > 0); a[new] = s[new] / n[new][:, None]; w[new] = 1
    a[w == 0] = a[ok].mean(0); return Image.fromarray(a.clip(0, 255).astype('u1'))
def stones():
    sheet = Image.new('RGB', (1024, 1024), (72, 70, 67)); T = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1', 5122: '<i2', 5120: 'i1'}
    for (kind, end), (x, y, s) in CELLS.items():
        b = open(f'{NAT}/slate_{kind}{end}.glb', 'rb').read(); l = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + l]); at = 28 + l
        def read(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = np.dtype(T[a['componentType']]); o = at + v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride', t.itemsize * n); return np.ndarray((a['count'], n), t, b, o, (st, t.itemsize)).astype(float)
        p = j['meshes'][0]['primitives'][0]; P, N, U, I = (read(q) for q in (p['attributes']['POSITION'], p['attributes']['NORMAL'], p['attributes']['TEXCOORD_0'], p['indices']))
        v = j['bufferViews'][j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['bufferView']]; o = at + v.get('byteOffset', 0); sheet.paste(fill(Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB').resize((s, s), 3)), (x, y))
        # weathered: light on top, darker towards the earth it stands in
        up, h = N[:, 1:2], (P[:, 1:2] / P[:, 1].max()).clip(0, 1); C = np.repeat((.62 + .38 * h) * (.88 + .12 * up), 3, 1)
        write(f'{OUT}/bank_{kind}{end}.glb', dict(POSITION=P, NORMAL=N, TEXCOORD_0=(U.clip(0, 1) * (s - 2) + 1 + V(x, y)) / 1024, TEXCOORD_1=np.zeros((len(P), 2)), COLOR_0=C), I.astype(int), 'tex/bank_stone_c.webp')
    a = np.asarray(sheet, float) / 255; a = a.clip(0, 1) ** .62; sheet = Image.fromarray((a * V(1.02, 1., .93) * 255).clip(0, 255).astype('u1'))     # lying in the open they are bleached and dusty, not wet
    sheet.save(OUT + '/tex/bank_stone_c.webp', quality=88, method=6)
stones()
