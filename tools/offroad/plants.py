"""Subtropical valley plants: two broadleaf trees, a shrub, silvergrass.  python3 tools/offroad/plants.py <out folder>
Leaves are cards cut from one picture (nature/tex/leaves_c.webp) that this file draws itself; silvergrass is real blades, no picture."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import cv2
OUT = sys.argv[1] + '/nature'; os.makedirs(OUT + '/tex', exist_ok=True)

def leaves():
    """2 x 2 sprays of leaves on clear ground, seen from the front; rendered at 1024 with the colour bled under the edges"""
    reset(); s = bpy.context.scene; s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; rng = np.random.default_rng(2)
    def lm(i):
        m = bpy.data.materials.new(f'leaf{i}'); m.use_nodes = True; g = G(m); g.N.clear(); o = g.n('ShaderNodeOutputMaterial'); e = g.n('ShaderNodeEmission'); uv = g.n('ShaderNodeUVMap').outputs[0]; x = g.n('ShaderNodeSeparateXYZ'); g.L.new(uv, x.inputs[0]); a = g.m('ABSOLUTE', g.m('SUBTRACT', x.outputs[0], .5)); rib = g.step(a, .05, .0); vein = g.step(g.m('SINE', g.m('MULTIPLY', g.m('ADD', x.outputs[1], g.m('MULTIPLY', a, -.7)), 70.)), .75, 1.)
        k = .55 + .75 * rng.random(); c0 = np.array([(.070, .125, .026), (.105, .155, .036), (.050, .098, .024), (.150, .165, .050)][i % 4]) * k; c = g.mix(g.m('MULTIPLY', g.m('ADD', rib, g.m('MULTIPLY', vein, .35)), .4), tuple(c0), tuple(c0 * 1.9)); geo = g.n('ShaderNodeNewGeometry'); sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(geo.outputs['Normal'], sx.inputs[0]); c = g.mix(1., c, g.mix(g.step(sx.outputs[0], -.6, .6), (.62,) * 3, (1.25,) * 3), 'MULTIPLY'); d = g.n('ShaderNodeSeparateXYZ'); g.L.new(geo.outputs['Position'], d.inputs[0]); c = g.mix(g.step(d.outputs[1], .06, -.10), (.30,) * 3, (1.,) * 3) if 0 else g.mix(1., c, g.mix(g.step(d.outputs[1], .09, -.09), (.38,) * 3, (1.1,) * 3), 'MULTIPLY'); g.L.new(c, e.inputs[0]); g.L.new(e.outputs[0], o.inputs[0]); return m
    M = [lm(i) for i in range(12)]; tw = bpy.data.materials.new('tw'); tw.use_nodes = True; g = G(tw); g.N.clear(); o = g.n('ShaderNodeOutputMaterial'); e = g.n('ShaderNodeEmission'); e.inputs[0].default_value = (.075, .058, .036, 1); g.L.new(e.outputs[0], o.inputs[0]); MATS['tw'] = dict(m=tw)
    def leaf(p, d, L, w, roll, m):
        d = d.normalized(); sd = d.cross(Vector((0, -1, 0))).normalized(); up = sd.cross(d); sd = (sd * math.cos(roll) + up * math.sin(roll)); up = sd.cross(d); V = []; U = []; F = []
        for i in range(9):
            t = i / 8; ww = w * math.sin(math.pi * min(1, t ** .8)) ** .8 * (1 - .25 * t) if 0 < i < 8 else .001; c = p + d * L * t - up * L * .16 * t * t
            for k in (-1, 0, 1): V.append(c + sd * ww * k + up * abs(k) * ww * .35); U.append((.5 + .5 * k, t))
        for i in range(8): a = i * 3; F += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
        me = bpy.data.meshes.new('l'); me.from_pydata([tuple(v) for v in V], [], F); uv = me.uv_layers.new(); 
        for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
        me.materials.append(m); me.shade_smooth(); s.collection.objects.link(bpy.data.objects.new('l', me))
    for q in range(4):
        cx, cz = (-.5 if q % 2 == 0 else .5), (.5 if q < 2 else -.5); root = Vector((cx, 0, cz - .46)); tips = []
        for b in range(9 if q < 3 else 7):
            a = (b / (8 if q < 3 else 6) - .5) * 2.5; L = .74 * (1 - .28 * abs(a)) * rng.uniform(.85, 1.05); P = [root + Vector((0, rng.uniform(-.05, .05), .10 * abs(b % 3)))]; d = Vector((math.sin(a), rng.uniform(-.12, .12), math.cos(a)))
            for i in range(7): d = (d + Vector((rng.normal(0, .08), 0, .03))).normalized(); P.append(P[-1] + d * L / 7)
            tube(P, lambda t: .0055 - .004 * t, dict(m=tw), 'tw', 0, 5)
            for i in range(1, 8):
                for sg in (-1, 1, 0) if i == 7 else (-1, 1):
                    dd = (P[i] - P[i - 1]).normalized(); sd = Vector((dd.z, 0, -dd.x)); L2 = rng.uniform(.095, .15) * (1.15 if q == 1 else 1); e_ = P[i] + (dd + sd * sg) * L2
                    if abs(e_.x - cx) > .475 or abs(e_.z - cz) > .475: L2 *= .55
                    leaf(P[i] + Vector((0, rng.uniform(-.06, .06), 0)), dd * .8 + sd * sg * rng.uniform(.7, 1.2) + Vector((0, rng.uniform(-.5, .3), 0)), L2, L2 * (.21 if q != 1 else .16), rng.uniform(-.7, .7), M[rng.integers(12)])
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2; o = bpy.data.objects.new('c', c); o.location = (0, -3, 0); o.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(o); s.camera = o; s.render.resolution_x = s.render.resolution_y = 1024; s.cycles.samples = 32; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = W + '/leaves.png'; bpy.ops.render.render(write_still=True)
    I = cv2.imread(W + '/leaves.png', cv2.IMREAD_UNCHANGED).astype(np.float32); a = I[..., 3:] / 255; c = I[..., :3].copy(); n = a.copy(); x = c * a
    for _ in range(7): x2, n2 = cv2.blur(x, (9, 9)), cv2.blur(n, (9, 9))[..., None]; f = n < .02; x = np.where(f, x2, x); n = np.where(f, n2, n) 
    c = x / np.maximum(n, 1e-4); c = np.where(n > .001, c, (40, 70, 55)); c = 255 * (c / 255) ** .80 * np.array([.92, 1.0, 1.04]); cv2.imwrite(OUT + '/tex/leaves_c.webp', np.dstack([c, I[..., 3]]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); print('leaves cover', round(float(a.mean()), 2))
def bark():
    r = np.random.default_rng(1); f = lambda a, b: cv2.resize(np.pad(r.random((a, b)), 0).astype(np.float32), (256, 256), interpolation=cv2.INTER_CUBIC); h = .45 * f(6, 40) + .3 * f(16, 90) + .25 * f(100, 128); w = np.linspace(0, 1, 256)[None]; h = h * w + np.roll(h, 128, 1) * (1 - w) if 0 else h; h = (h - h.min()) / np.ptp(h); c = np.array([.40, .48, .52]) * (.35 + .75 * h[..., None]); l = np.clip((f(5, 5) - .55) * 3, 0, 1)[..., None] * .5; c = c * (1 - l) + np.array([.52, .60, .58]) * l * (.6 + .5 * h[..., None])
    k = np.concatenate([c, c[:, ::-1]], 1); k = np.concatenate([k, k[::-1]], 0); cv2.imwrite(OUT + '/tex/bark_c.webp', (k.clip(0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 85])

class Buf:
    def __init__(s): s.P, s.N, s.U, s.C, s.I, s.n, s.U2 = [], [], [], [], [], 0, []
    def add(s, P, N, U, C, I, U2=None): s.P.append(np.asarray(P, float)); s.N.append(np.asarray(N, float)); s.U.append(np.asarray(U, float)); s.C.append(np.asarray(C, float)); s.I.append(np.asarray(I) + s.n); s.n += len(P); s.U2.append(np.asarray(U2 if U2 is not None else np.zeros((len(P), 2)), float))
def glb(path, name, bufs, tex, uv2=False):
    """bufs {material: Buf}, already +y up"""
    b = b''; vw = []; ac = []; pr = []; mats = []; imgs = []; allP = np.concatenate([np.concatenate(B.P) for B in bufs.values()]); tr = 0
    def put(a, ct, ty, tg, mm=False):
        nonlocal b; d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        ac.append(x); return len(ac) - 1
    for m, B in bufs.items():
        N = np.concatenate(B.N); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6); I = np.concatenate(B.I).ravel(); tr += len(I) // 3; C = np.concatenate(B.C).clip(0, 1)
        at = dict(POSITION=put(np.concatenate(B.P).astype('<f4'), 5126, 'VEC3', 34962, True), NORMAL=put(N.astype('<f4'), 5126, 'VEC3', 34962), TEXCOORD_0=put(np.concatenate(B.U).astype('<f4'), 5126, 'VEC2', 34962), COLOR_0=put(C.astype('<f4'), 5126, 'VEC3', 34962))
        if uv2: at['TEXCOORD_1'] = put(np.concatenate(B.U2).astype('<f4'), 5126, 'VEC2', 34962)
        d = dict(name=m, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.85 if m == 'Leaves' else .9), extensions=dict(KHR_materials_specular=dict(specularFactor=.35)))
        if m in tex: imgs.append(dict(uri='tex/' + tex[m], mimeType='image/webp')); d['pbrMetallicRoughness']['baseColorTexture'] = dict(index=len(imgs) - 1)
        if m != 'Bark': d['doubleSided'] = True
        if m == 'Leaves': d.update(alphaMode='MASK', alphaCutoff=.42)
        mats.append(d); pr.append(dict(attributes=at, indices=put(I.astype('<u2' if B.n < 65535 else '<u4'), 5123 if B.n < 65535 else 5125, 'SCALAR', 34963), material=len(mats) - 1))
    j = dict(asset=dict(version='2.0', generator='meshmoor offroad plants'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=pr)], materials=mats, accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))])
    if imgs: [i.pop('mimeType') for i in imgs]; j.update(images=imgs, textures=[dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i))) for i in range(len(imgs))], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], extensionsRequired=['EXT_texture_webp'])
    j['extensionsUsed'] = ['KHR_materials_specular'] + ['EXT_texture_webp'] * bool(imgs)
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b); sz = [round(float(v), 2) for v in np.ptp(allP, 0)]; print(os.path.basename(path), 'tris', tr, 'size', sz, 'min y', round(float(allP[:, 1].min()), 3)); return tr, sz
UP = np.array([0, 1., 0]); nz = lambda v: v / max(np.linalg.norm(v), 1e-9)
def limb(B, P, r0, r1, seg, col=1.):
    V, N, U, C, I = [], [], [], [], []; L = 0; f = None
    for i, p in enumerate(P):
        d = nz(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); f = nz(np.cross(d, [.3, .1, 1.]) if f is None else f - d * (f @ d)); s = np.cross(d, f); t = i / (len(P) - 1); r = r0 + (r1 - r0) * t; L += np.linalg.norm(p - P[i - 1]) if i else 0
        for k in range(seg + 1): a = 2 * math.pi * k / seg; n = f * math.cos(a) + s * math.sin(a); V.append(p + n * r); N.append(n); U.append((round(max(1, r0 * 9)) * k / seg, L * .8)); C.append((col,) * 3)
    q = seg + 1
    for i in range(len(P) - 1):
        for k in range(seg): a = i * q + k; I += [(a, a + 1, a + q), (a + 1, a + q + 1, a + q)]
    B.add(V, N, U, C, I)
def card(B, p, d, size, rng, cen, rad, shade):
    """a bent card of leaves growing from p along d; normals point away from the middle of the crown so light rolls over it"""
    s = nz(np.cross(d, nz(rng.normal(0, 1, 3)))); up = np.cross(s, d); q = rng.integers(4); u0, v0 = .5 * (q % 2), .5 * (q // 2); fl = rng.random() < .5; V, N, U, C = [], [], [], []
    for v in (0, 1):
        for u in (0, .5, 1):
            o = p + d * size * (v * .92 - .08) + s * size * (u - .5) * .95 - up * size * (.16 * (u != .5) + .10 * v); V.append(o); N.append(nz(nz((o - cen) / rad) * .85 + up * .15 * np.sign(up @ (o - cen)) + UP * .25)); uu = 1 - u if fl else u; U.append((u0 + .5 * uu, v0 + .5 * (1 - v))); e = np.linalg.norm((o - cen) / rad); k = shade * np.clip(.42 + .62 * e ** 2, .38, 1.) * (.80 + .20 * np.clip((o[1] - cen[1]) / rad[1] + .4, 0, 1)); C.append((k, k, k * .95))
    B.add(V, N, U, C, [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])
def tree(name, zh, H, R, seed, n, lean, spread, size, bare=.36, trunk=.17):
    out = {}
    for suf, keep, sc, sg in (('', 1., 1., 9), ('_mid', .42, 1.42, 5), ('_far', .15, 2.05, 4)):
        rng = np.random.default_rng(seed); B, L = Buf(), Buf(); P = [np.array([0, -.25, 0.])]; d = nz(np.array([lean[0], 1, lean[1]])); k = 9; top = H * .72
        for i in range(k): d = nz(d + rng.normal(0, .075, 3) * [1, .2, 1]); P.append(P[-1] + d * (top + .25) / k)
        P = np.array(P); limb(B, P, trunk, trunk * .30, sg + 2); c = np.array([P[-3][0], H * .64, P[-3][2]]); tips = []; rad = np.array([R, H * .40, R])
        for b in range(11):
            t = bare + (1 - bare) * (b + .5) / 11; i = min(k - 1, int(t * k)); p0 = P[i] + (P[i + 1] - P[i]) * (t * k - i); a = b * 2.4 + rng.uniform(-.4, .4); d = nz(np.array([math.cos(a), rng.uniform(.25, .75) + t * .4, math.sin(a)])); L0 = R * spread * (1.15 - .55 * t) * rng.uniform(.8, 1.1); Q = [p0]
            for _ in range(5): d = nz(d + rng.normal(0, .16, 3) + UP * .05); Q.append(Q[-1] + d * L0 / 5)
            if suf != '_far': limb(B, np.array(Q), trunk * (.42 - .18 * t), .018, sg - 3 if suf == '' else 3, .9)
            tips += Q[2:]
            for j in (2, 3, 4):
                d2 = nz(d + rng.normal(0, .8, 3) + UP * .2); q2 = [Q[j], Q[j] + d2 * L0 * .22, Q[j] + d2 * L0 * .42 + UP * .04]
                if suf == '': limb(B, np.array(q2), .022, .007, 4, .85)
                tips += q2[1:]
        tips = np.array(tips); m = n; pick = rng.random(m)
        for z in range(m):
            p = tips[rng.integers(len(tips))] + rng.normal(0, .20 * R / 2.4, 3); q = (p - c) / rad; e = np.linalg.norm(q)
            if e > 1.05: p = c + q / e * 1.05 * rad
            d = nz(nz((p - c) / rad) * .9 + rng.normal(0, .55, 3) + UP * .12); s_ = size * rng.uniform(.75, 1.2); sh = rng.uniform(.78, 1.08); r2 = np.random.default_rng(seed * 1000 + z)
            if pick[z] < keep: card(L, p - d * s_ * .35, d, s_ * sc, r2, c, rad, sh)
        out[suf] = glb(f'{OUT}/{name}{suf}.glb', name + suf, dict(Bark=B, Leaves=L), dict(Bark='bark_c.webp', Leaves='leaves_c.webp'))
    INFO[name] = dict(zh=zh, tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
def shrub():
    out = {}
    for suf, keep, sc in (('', 1., 1.), ('_mid', .42, 1.4), ('_far', .17, 1.9)):
        rng = np.random.default_rng(12); B, L = Buf(), Buf(); c = np.array([0, .45, 0]); rad = np.array([1.05, .85, .95])
        for b in range(9): a = b * .7; d = nz(np.array([math.cos(a) * .8, 1, math.sin(a) * .8])); limb(B, np.array([[0, -.1, 0], d * .4, d * .85 + rng.normal(0, .08, 3)]), .022, .008, 4)
        for z in range(170):
            v = nz(rng.normal(0, 1, 3)); v[1] = abs(v[1]) * 1.1 - .12; p = c + v * rad * rng.uniform(.45, .85); p[1] = max(p[1], .08); d = nz(v + rng.normal(0, .45, 3) + UP * .35); r2 = np.random.default_rng(500 + z); s_ = .58 * rng.uniform(.75, 1.2)
            if rng.random() < keep: card(L, p - d * s_ * .3, d, s_ * sc, r2, c, rad, rng.uniform(.75, 1.05))
        out[suf] = glb(f'{OUT}/shrub_broadleaf{suf}.glb', 'shrub_broadleaf' + suf, dict(Bark=B, Leaves=L), dict(Bark='bark_c.webp', Leaves='leaves_c.webp'))
    INFO['shrub_broadleaf'] = dict(zh='闊葉灌木', tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
def silvergrass():
    out = {}
    for suf, nb, npl, sg, wd in (('', 150, 9, 6, 1.), ('_mid', 48, 6, 3, 2.1), ('_far', 14, 3, 1, 4.6)):
        rng = np.random.default_rng(31); G_ = Buf()
        def blade(p, d, L, w, droop, c0, c1, seg):
            sd = nz(np.cross(d, UP) + 1e-6); V, N, U, C, U2, I = [], [], [], [], [], []; q = p.copy(); dd = d.copy(); rd = rng.random()
            for i in range(seg + 1):
                t = i / seg; ww = w * (1 - t ** 1.6) * (.65 + .35 * min(1, t * 5)) + .0004; k = (.42 + .58 * min(1, t * 2.2)); col = (np.array(c0) * (1 - t) + np.array(c1) * t) * k; nn = nz(np.cross(sd, dd) + UP * .5)
                for s in (-1, 1): V.append(q + sd * ww * s); N.append(nn); U.append(((s + 1) / 2, t)); U2.append((ww, rd)); C.append(col)
                dd = nz(dd - UP * droop / seg * (1 + 2.2 * t)); q = q + dd * L / seg
            for i in range(seg): a = 2 * i; I += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
            G_.add(V, N, U, C, I, U2); return q, dd
        for _ in range(nb): a = rng.uniform(0, 6.283); r = .17 * rng.random() ** .5; o = np.array([math.cos(a), 0, math.sin(a)]); y = rng.random(); g0, g1 = ((.070, .105, .028), (.150, .175, .060)) if y < .62 else ((.12, .115, .045), (.36, .30, .14)); blade(o * r, nz(o * rng.uniform(.10, .75) + UP), rng.uniform(.85, 1.65), .0095 * wd * rng.uniform(.8, 1.3), rng.uniform(.5, 1.5), g0, g1, sg)
        for _ in range(npl):
            a = rng.uniform(0, 6.283); o = np.array([math.cos(a), 0, math.sin(a)]); q, d = blade(o * .08, nz(o * rng.uniform(.05, .28) + UP), rng.uniform(1.5, 1.95), .0035 * wd, .22, (.14, .13, .05), (.34, .27, .14), max(2, sg - 1))
            for h in range(34 if suf == '' else 9 if suf == '_mid' else 3): t = rng.random(); z = rng.normal(0, 1, 3); blade(q - d * .26 * t, nz(d * .9 + nz(z) * .45), .20 * rng.uniform(.6, 1.1), .0035 * wd * (1 if suf == '' else 1.7), 1.1, (.50, .40, .27), (.72, .62, .47), 2 if suf == '' else 1)
        P = np.concatenate(G_.P); G_.P = [np.maximum(P, [-9, 0, -9])]; out[suf] = glb(f'{OUT}/silvergrass{suf}.glb', 'silvergrass' + suf, dict(Grass=G_), {}, True)
    INFO['silvergrass'] = dict(zh='芒草', tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
INFO = {}
if __name__ == '__main__':
    leaves(); bark(); tree('tree_broadleaf_tall', '闊葉樹（高）', 10.5, 2.9, 3, 620, (.05, .02), .95, 1.25); tree('tree_broadleaf_wide', '闊葉樹（矮寬、斜）', 7.0, 3.5, 7, 620, (.30, .06), 1.05, 1.20, .28, .19); shrub(); silvergrass(); json.dump(INFO, open(f'{W}/info_plants.json', 'w'))
