"""Grey slate river: loose stones, a stony bank, a cliff and a far wooded hillside.  python3 tools/offroad/river.py <out folder> [name] [--look]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
from mathutils import noise as MN
OUT = sys.argv[1]; ONLY = next((a for a in sys.argv[2:] if not a.startswith('-')), None); LOOK = '--look' in sys.argv

def slate(name='slate', scale=1., silt=(-9., -8.), silt_k=0., wet=.45, tilt=(.35, .2, 1.), moss=0., dip=0., light=1.):
    def fn(g, c, r, me, b):
        vr = g.n('ShaderNodeVectorRotate', rotation_type='Y_AXIS'); g.L.new(g.pos, vr.inputs['Vector']); vr.inputs['Angle'].default_value = math.radians(dip); n = lambda s, d=6, ro=.62, st=None: g.noise(s * scale, d, ro, vec=vr.outputs[0], stretch=st); lay = n(3.2, 9, .7, (tilt[0], tilt[1], 7.)); fine = n(17, 8, .72, (1, 1, 4)); patch = n(1.3, 5)
        L = lambda *v: tuple(x * light for x in v); c = g.mix(g.step(lay, .36, .66), L(.055, .060, .064), L(.195, .200, .198)); c = g.mix(g.m('MULTIPLY', g.step(fine, .52, .72), .45), c, L(.31, .31, .295)); c = g.mix(g.m('MULTIPLY', g.step(patch, .52, .68), .35), c, (.16, .135, .105))
        v = g.m('ABSOLUTE', g.m('SUBTRACT', n(1.9, 4, .55, (1, 1, 1.7)), .5)); vein = g.m('MULTIPLY', g.step(v, .0075, .002), g.step(n(2.3, 3), .52, .62)); c = g.mix(g.m('MULTIPLY', vein, .75), c, (.52, .52, .50))
        b = g.m('ADD', g.m('MULTIPLY', lay, .050 / scale), g.m('MULTIPLY', fine, .010 / scale)); b = g.m('ADD', b, g.m('MULTIPLY', n(60, 5, .7), .0025 / scale)); r = g.m('ADD', .62 - wet * .45, g.m('MULTIPLY', fine, .35), clamp=True)
        if moss: up = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.nrm, up.inputs[0]); f = g.m('MULTIPLY', g.step(g.m('ADD', up.outputs[2], g.m('MULTIPLY', g.m('SUBTRACT', n(2.1, 8, .7), .5), 1.8)), .45, .85), moss); c = g.mix(f, c, g.mix(n(40, 3), (.035, .050, .012), (.17, .16, .055))); r = g.m('ADD', r, g.m('MULTIPLY', f, .4), clamp=True); b = g.m('ADD', b, g.m('MULTIPLY', g.m('MULTIPLY', f, n(30, 4)), .05))
        return c, r, 0., b
    return surface(name, (.15, .16, .17), .5, 0., fn=fn, mud=silt_k, mudz=silt)

def stone(rad, seed, cuts, sub, tris, flat=0.):
    rng = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); off = Vector(rng.uniform(-50, 50, 3)); r = 1 + np.array([.24 * MN.noise(Vector(p) * 1.2 + off) for p in P])
    for _ in range(cuts): n = rng.standard_normal(3); n /= np.linalg.norm(n); d = rng.uniform(.55, .88); q = P @ n; r = np.where(q > 1e-3, np.minimum(r, d / np.maximum(q, 1e-3)), r)
    r += np.array([MN.fractal(Vector(p) * 3 + off, .9, 2.1, 4) for p in P]) * .035; P = P * r[:, None] * np.array(rad); lo = P[:, 2].min(); P[:, 2] = np.maximum(P[:, 2] - lo - np.ptp(P[:, 2]) * .12, 0 if not flat else -.02)
    me.vertices.foreach_set('co', P.ravel()); me.update(); o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris / len(me.polygons)); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); me = o.data; bpy.data.objects.remove(o); return me

def slate_boulder(): add(stone((.95, .72, .62), 5, 15, 5, 1100), slate(moss=.0, silt=(.05, .40), silt_k=.6), 'slate_boulder', angle=42); return 1024, .4
def slate_slab(): add(stone((.72, .50, .19), 11, 12, 5, 700), slate(silt=(.0, .18), silt_k=.5), 'slate_slab', angle=42); return 1024, .3
def slate_shard(): add(stone((.27, .17, .085), 23, 11, 4, 260), slate(scale=2.2, silt=(.0, .08), silt_k=.4), 'slate_shard', angle=42); return 512, .1
def slate_bank():
    """6 x 4 m of stony shore, 8 % of the stones big enough to notice; edges run below y = 0 so patches overlap"""
    rng = np.random.default_rng(3); nx, ny = 49, 33; H = lambda x, y: -.10 + .22 * max(0, 1 - (abs(x) / 3.) ** 4) * max(0, 1 - (abs(y) / 2.) ** 4) + .10 * MN.fractal(Vector((x * .8, y * .8, 3)), 1, 2, 4)
    V = [(x, y, H(x, y)) for y in np.linspace(-2, 2, ny) for x in np.linspace(-3, 3, nx)]
    grav = surface('gravel', (.115, .112, .105), .7, 0., fn=lambda g, c, r, me, b: ((lambda k, e: (g.mix(g.step(e, .0, .30), (.045, .046, .045), g.mix(k, (.070, .073, .074), (.155, .153, .147))), g.m('ADD', .45, g.m('MULTIPLY', k, .25)), 0., g.m('MULTIPLY', g.step(e, .0, .35), .022)))(*vor(g, 27.)))); add(mesh(V, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]), grav, 'slate_bank', angle=180); s = slate(scale=1.6, light=1.35, wet=.25)
    base = [stone((1, .70, .33), 40 + k, 11, 4, 110, 1) for k in range(6)] + [stone((1, .72, .36), 60 + k, 9, 3, 26, 1) for k in range(6)]
    for i in range(760):
        x, y = rng.uniform(-2.85, 2.85), rng.uniform(-1.85, 1.85); r = .055 + .10 * rng.random() ** 2 + (.17 * rng.random() if i < 20 else 0); r = r if i < 90 else .030 + .055 * rng.random() ** 1.5; me = base[rng.integers(6) + 6 * (i >= 90)].copy(); M = Matrix.Translation((x, y, H(x, y) - r * .10)) @ rot('Z', rng.uniform(0, 360)) @ rot('X', rng.normal(0, 13)) @ rot('Y', rng.normal(0, 13)) @ Matrix.Diagonal((r, r, r * rng.uniform(.7, 1.4), 1)); me.transform(M); add(me, s, 'slate_bank', angle=42)
    return 2048, .25
def vor(g, s):
    a = g.n('ShaderNodeTexVoronoi'); a.inputs['Scale'].default_value = s; g.L.new(g.pos, a.inputs['Vector']); b = g.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); b.inputs['Scale'].default_value = s; g.L.new(g.pos, b.inputs['Vector']); x = g.n('ShaderNodeSeparateColor'); g.L.new(a.outputs['Color'], x.inputs[0]); return x.outputs[0], b.outputs['Distance']
tooth = lambda t: (lambda k: k * k * (3 - 2 * k))(t / .72 if t < .72 else (1 - t) / .28)
def slate_cliff():
    """14 m wide, 9 m high, faces front; the ends and the top turn back into the hill, no back side"""
    nx, nz = 141, 92; V = []; O = Vector((7, 3, 11))
    for k in range(nz):
        for i in range(nx):
            u, v = -1 + 2 * i / (nx - 1), k / (nz - 1); x, z = u * 7, v * 9 - .6; back = 3.2 * max(0, abs(u) - .72) ** 1.5 / .148 + 2.6 * max(0, v - .80) ** 1.4 / .105 + 1.5 * v; q = Vector((x, 0, z)); bed = (z - x) * .707 + .45 * MN.noise(q * .30 + O)
            big = 1.5 * MN.noise(q * .22 + O) + .8 * MN.noise(q * .55 + O * 2); st = sum(a * tooth((bed * f + MN.noise(q * .7 + O * f) * .45) % 1) * (1 + .8 * MN.noise(q * .9 + O * 3)) for a, f in ((.62, .40), (.26, 1.05), (.08, 2.3))); crack = -.40 * max(0, 1 - abs(MN.noise(Vector(((x + z) * .30, (z - x) * .09, 5)))) * 12); f_ = .13 * MN.fractal(q * 1.7 + O, 1, 2, 4)
            V.append((x, back - 1.3 - (big + st + crack + f_), z - .5 * max(0, v - .85)))
    add(mesh(V, [(k * nx + i, k * nx + i + 1, (k + 1) * nx + i + 1, (k + 1) * nx + i) for k in range(nz - 1) for i in range(nx - 1)]), slate(scale=.42, moss=.55, silt=(-.1, .7), silt_k=.6, wet=.45, dip=45, light=1.15), 'slate_cliff', angle=38); return 2048, 1.2
def driftwood():
    """a bleached trunk left by the last flood, 2.9 m"""
    def fn(g, c, r, me, b): a = g.noise(26, 7, .7, stretch=(.10, 1, 1)); k = g.noise(3, 5); c = g.mix(g.step(a, .34, .64), (.075, .055, .038), (.36, .31, .245)); c = g.mix(g.m('MULTIPLY', g.step(k, .5, .7), .5), c, (.21, .20, .185)); return c, .85, 0., g.m('MULTIPLY', a, .030)
    m = surface('drift', (.3, .26, .2), .85, fn=fn); R = np.random.default_rng(6); n = 'driftwood'
    def limb(p, d, L, r0, r1, seg, depth, bend):
        P = [p]; k = max(5, int(L / .13))
        for i in range(k): d = (d + Vector(R.normal(0, bend, 3)) + Vector((0, 0, -.02 * depth))).normalized(); q = P[-1] + d * L / k; q.z = max(q.z, r1 + .01); P.append(q)
        tube(P, lambda t: (r0 + (r1 - r0) * t) * (1 + .10 * math.sin(t * 17 + r0 * 90)), m, n, 0, seg); return P
    T = limb(Vector((-1.35, 0, .13)), Vector((1, .08, .02)), 2.7, .145, .055, 12, 0, .055)
    for i, a, L in ((6, .9, .95), (10, -1.1, .8), (13, .7, 1.05), (16, -.7, .6), (18, .5, .7)): d = Vector((.75, math.sin(a), .55 + .3 * R.random())).normalized(); Q = limb(T[i], d, L, .050, .012, 7, 1, .13); limb(Q[len(Q) // 2], (d + Vector((.2, -.8 * a, .3))).normalized(), L * .5, .018, .005, 5, 1, .16)
    for i in range(7): a = i * 2 * math.pi / 7 + .3; limb(T[0] + Vector((.08, 0, 0)), Vector((-.75, math.cos(a), math.sin(a) * .8 + .2)).normalized(), .34 + .22 * R.random(), .062, .010, 6, 0, .18)
    return 1024, .25
def forest_slope():
    """a hillside of tree crowns, 90 m wide and 62 m high, seen from 40 m or more"""
    rng = np.random.default_rng(8); nx, nz = 160, 110; X, T = np.meshgrid(np.linspace(-45, 45, nx), np.linspace(0, 1, nz)); K = 900; C = np.stack([rng.uniform(-47, 47, K), rng.uniform(-3, 75, K)], 1); R = rng.uniform(1.7, 3.7, K); hue = rng.random((K, 2)); L = T * 74
    d = np.sqrt((X[..., None] - C[:, 0]) ** 2 + (L[..., None] - C[:, 1]) ** 2) / R; hgt = np.sqrt(np.clip(1 - d ** 2, 0, 1)) * R * 1.15; w = hgt.argmax(-1); h = np.take_along_axis(hgt, w[..., None], -1)[..., 0]
    n = np.array([[MN.fractal(Vector((x * .035, l * .035, 4)), 1, 2, 4) for x, l in zip(a, b)] for a, b in zip(X, L)]); n2 = np.array([[MN.fractal(Vector((x * .42, l * .42, 9)), .8, 2, 3) for x, l in zip(a, b)] for a, b in zip(X, L)]); gully = -7 * np.exp(-((X - 9 + 6 * T) / 7) ** 2) + -5 * np.exp(-((X + 27 - 8 * T) / 6) ** 2); a = math.radians(50) ; prof = T ** 1.12
    y0 = prof * 74 * math.cos(a); z0 = T * 74 * math.sin(a) * (1.06 - .06 * T) - 1.5 + n * 6 * T; k = h + n * 4 + n2 * 1.0 + gully * (.3 + T); edge = np.clip((np.abs(X) - 36) / 9, 0, 1) ** 2; Y = y0 - k * math.sin(a) + edge * 16; Z = z0 + k * math.cos(a) - edge * 13 * T
    me = bpy.data.meshes.new('m'); me.from_pydata([(float(x), float(y), float(z)) for x, y, z in zip(X.ravel(), Y.ravel(), Z.ravel())], [], [(k_ * nx + i, k_ * nx + i + 1, (k_ + 1) * nx + i + 1, (k_ + 1) * nx + i) for k_ in range(nz - 1) for i in range(nx - 1)])
    at = me.attributes.new('crown', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.stack([np.clip(h / 2.8, 0, 1), hue[w, 0], hue[w, 1], np.ones_like(h)], -1).astype(np.float32).ravel())
    def fn(g, c, r, me_, b):
        x = g.n('ShaderNodeAttribute', attribute_name='crown'); s = g.n('ShaderNodeSeparateColor'); g.L.new(x.outputs['Color'], s.inputs[0]); leaf = g.noise(2.1, 7, .82); clump = g.noise(.8, 6, .7); c = g.mix(s.outputs[1], (.030, .056, .017), (.088, .115, .036)); c = g.mix(g.m('MULTIPLY', g.step(s.outputs[2], .84, .92), .6), c, (.17, .16, .065)); c = g.mix(1., c, g.mix(g.step(leaf, .40, .62), (.16,) * 3, (1.9,) * 3), 'MULTIPLY'); c = g.mix(1., c, g.mix(g.step(clump, .3, .7), (.6,) * 3, (1.25,) * 3), 'MULTIPLY'); c = g.mix(g.step(s.outputs[0], .42, .0), c, (.006, .010, .005)); return c, .82, 0., g.m('ADD', g.m('MULTIPLY', leaf, 1.1), g.m('MULTIPLY', clump, 1.4))
    add(me, surface('forest', (.05, .08, .03), .85, fn=fn), 'forest_slope', angle=180); return 2048, 4.
ALL = dict(slate_boulder=((2, -3, 1.8), .4), slate_slab=((1.4, -2, 1.3), .1), slate_shard=((.5, -.8, .5), .05), slate_bank=((3, -5.5, 3.4), 0), slate_cliff=((3, -17, 4), 4), driftwood=((1.6, -3, 1.7), .3), forest_slope=((25, -85, 18), 26))
if __name__ == '__main__':
    info = {}
    for nm, (e, z) in ALL.items():
        if ONLY and nm != ONLY: continue
        reset(); size, ao = globals()[nm]()
        if LOOK: look(f'{W}/look_{nm}.jpg', e, (0, 20 if nm == 'forest_slope' else 0, z), fov=52 if size == 2048 else 36, size=(800, 540)); print(nm, sum(tri(o.data) for o in PARTS)); continue
        J = bake(list(PARTS), nm, size, ao_dist=ao, samples=32, quality=85); P = f'{OUT}/nature/{nm}'; info[nm] = write(P + '.glb', J, nm); info[nm]['tris_mid'] = write(P + '_mid.glb', J, nm, decimate=.25)['tris']; info[nm]['tris_far'] = write(P + '_far.glb', J, nm, decimate=.07)['tris']; json.dump(info, open(f'{W}/info_river.json', 'w'))
