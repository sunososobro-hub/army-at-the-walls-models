"""The three field stones (#226): rock_boulder, rock_slab, rock_chunk, each near / _mid / _far, and their shared textures tex/rocks_{c,n,orm}.jpg.
  python3 tools/nature/rocks.py <out folder>      about 3 minutes; needs bpy, numpy, scipy, scikit-image, opencv
Each stone is a solid field (distance to a set of split faces, minus chips and cracks) turned into a fine mesh; the game mesh is a reduction of it and everything finer is baked.
Colour is painted per texel from the baked position, normal and curvature, so the beds run one way through the whole stone. Grain: base/textures/ground/cliff_rock_1024 (ambientCG Rock023, CC0)."""
import bpy, bmesh, cv2, json, math, os, struct, sys
import numpy as np
from scipy import ndimage as nd
from skimage import measure
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = sys.argv[1]; os.makedirs(OUT + '/tex', exist_ok=True); S = 1024
KEEP = sys.argv[2] if len(sys.argv) > 2 else None                                                       # a .npz: the bakes are kept there, and a second run only repaints
# box: x0 x1 height z0 z1 of the file (three.js axes), fixed: the game places and sinks the stones by it. tris: near, mid, far
KIND = {'rock_boulder': dict(box=(-.5908, .6172, .6975, -.4959, .4971), tris=(900, 198, 48), step=.0062),
        'rock_slab': dict(box=(-.3898, .4244, .2623, -.3347, .2609), tris=(500, 110, 26), step=.0037),
        'rock_chunk': dict(box=(-.1677, .1465, .2130, -.1549, .1358), tris=(260, 56, 28), step=.0018)}

_L = np.random.default_rng(5).uniform(-1, 1, (48, 48, 48)).astype(np.float32)
def noise(x, y, z, f, seed=0, octaves=1, gain=.5):
    """smooth noise about -1..1 at f waves per metre"""
    t, a, w = 0, 1, 0
    for o in range(octaves):
        k = f * 2.03 ** o; c = [np.asarray(v, np.float32) * k + (seed * 7.31 + o * 11.7) * q for v, q in ((x, 1), (y, 1.7), (z, 2.3))]
        c = [np.floor(v) + (v - np.floor(v)) ** 2 * (3 - 2 * (v - np.floor(v))) for v in c]
        t = t + a * nd.map_coordinates(_L, c, order=1, mode='grid-wrap'); w += a; a *= gain
    return t / w * 1.6
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def smax(a, b, k): h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
def smin(a, b, k): return -smax(-a, -b, k)

def split(X, Y, Z, faces, seed, rough, k):
    """a block between split faces (azimuth, tilt up from level, distance); each face has its own unevenness"""
    d = np.full(X.shape, -9., np.float32)
    for i, (az, up, r) in enumerate(faces):
        a, u = math.radians(az), math.radians(up); n = (math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u))
        d = smax(d, X * n[0] + Y * n[1] + Z * n[2] - r + rough * noise(X, Y, Z, .22 / rough / 2.2, seed + i, 3), k)
    return d
def chips(d, X, Y, Z, at, seed):
    """shell-shaped flakes knocked off the edges: (x, y, z, radius)"""
    for i, (x, y, z, r) in enumerate(at):
        q = np.sqrt((X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2) - r + r * .05 * noise(X, Y, Z, 4 / r / 2, seed + i, 2); d = smax(d, -q, r * .02)
    return d
def crack(d, X, Y, Z, n, off, wide, deep, seed, wob):
    n = np.array(n, float); n /= np.linalg.norm(n); q = np.abs(X * n[0] + Y * n[1] + Z * n[2] - off + wob * noise(X, Y, Z, .5 / wob / 6, seed, 3))
    w = wide * (.65 + .5 * noise(X, Y, Z, .1 / wide / 5, seed + 9)); return np.maximum(d, np.minimum(w - q * 1., d + deep) * 1.)
def beds(X, Y, Z, dip, f, seed):
    """-1..1, constant along one bed, jumping from bed to bed"""
    h = (Z + dip[0] * X + dip[1] * Y) * f + .22 * noise(X, Y, Z, f * .12, seed); i = np.floor(h); t = h - i
    R = np.random.default_rng(seed).uniform(-1, 1, 512); a, b = R[i.astype(int) % 512], R[(i.astype(int) + 1) % 512]; return a + (b - a) * ss(.82, 1, t)

def boulder(X, Y, Z, fine=True):
    w = .025; x, y, z = X + w * noise(X, Y, Z, 2, 1), Y + w * noise(X, Y, Z, 2, 2), Z + w * noise(X, Y, Z, 2, 3)
    F = [(-82, 8, .43), (-28, 14, .52), (22, 4, .57), (68, 16, .47), (118, 5, .47), (172, 20, .50), (-142, 6, .52), (-60, 52, .66), (20, 78, .675), (150, 58, .62), (80, 47, .66)]
    d = split(x, y, z, F, 10, .016, .02)
    ledge = np.maximum.reduce([.475 - z + .10 * x + .012 * noise(x, y, z, 6, 33, 2), y + .06 + .22 * x + .02 * noise(x, y, z, 5, 34, 2), -(x + .75)]); d = smax(d, -ledge, .012)      # a slab gone from the front of the top: a ledge
    d = chips(d, X, Y, Z, [(.55, -.38, .50, .17), (-.56, -.40, .30, .16), (.10, -.52, .47, .10), (.62, .22, .47, .15), (-.48, .30, .60, .16), (-.22, -.55, .12, .10), (.30, .05, .80, .15)], 40)
    if not fine: return d
    d = d - .0065 * beds(x, y, z, (.10, .06), 17, 4) - .003 * beds(x, y, z, (.10, .06), 47, 5)
    d = crack(d, X, Y, Z, (.80, .25, -.35), .055, .0085, .075, 50, .035); d = crack(d, X, Y, Z, (.15, .1, 1), .235, .006, .045, 51, .02); d = crack(d, X, Y, Z, (-.6, .8, .25), .16, .005, .04, 52, .03)
    return d + .006 * noise(X, Y, Z, 14, 60, 4, .6)
def slab(X, Y, Z, fine=True):
    w = .012; x, y, z = X + w * noise(X, Y, Z, 4, 1), Y + w * noise(X, Y, Z, 4, 2), Z + .008 * noise(X, Y, Z, 3, 3)
    d = np.full(X.shape, 9., np.float32); h = z + .07 * x - .05 * y                                    # flagstone: one outline for every bed; each upper bed is broken off along a line of its own
    r = np.random.default_rng(72); az = np.radians(np.arange(7) * 360 / 7 + r.uniform(-17, 17, 7) + 12); R = np.sqrt((.40 * np.cos(az)) ** 2 + (.30 * np.sin(az)) ** 2) * r.uniform(.86, 1.05, 7); lean = r.uniform(-.1, .45, 7); broken = -9.
    for i, (lo, hi, s, line) in enumerate([(-.12, .098, 1, None), (.070, .160, .985, (-.93, -.36, .20)), (.130, .206, .96, (-.60, .80, .085)), (.176, .245, .93, (-.95, .30, -.045))]):
        c = np.zeros(X.shape, np.float32) - 9
        for j in range(7): c = smax(c, x * math.cos(az[j]) + y * math.sin(az[j]) - s * R[j] + .007 * noise(x, y, z * .5, 11, 80 + 9 * i + j, 3) + lean[j] * z, .006)
        if line: broken = np.maximum(broken + .006, x * line[0] + y * line[1] - line[2] + .022 * noise(x, y, z * .3, 7, 88 + i, 4, .6)); c = smax(c, broken, .004)      # never past the bed below: no overhang
        t = np.maximum(lo - h, h - hi + .003 * noise(x, y, z, 12, 90 + i, 3)); d = smin(d, smax(c, t, .004), .002)
    d = chips(d, X, Y, Z, [(.44, -.27, .16, .14), (-.42, -.24, .15, .13), (.02, -.43, .16, .14), (.42, .28, .20, .14)], 95)
    if not fine: return d
    d = crack(d, X, Y, Z, (.75, .55, .1), -.07, .0035, .03, 97, .018); d = crack(d, X, Y, Z, (-.3, .9, .15), -.05, .003, .025, 98, .015)
    return d - .0014 * beds(x, y, h, (0, 0), 130, 6) + .0022 * noise(X, Y, Z, 34, 99, 4, .6)
def chunk(X, Y, Z, fine=True):
    w = .005; x, y, z = X + w * noise(X, Y, Z, 8, 1), Y + w * noise(X, Y, Z, 8, 2), Z + w * noise(X, Y, Z, 8, 3)
    F = [(-75, 4, .122), (-22, 17, .148), (35, -7, .128), (92, 12, .132), (150, -4, .135), (-145, 14, .140), (-90, 52, .172), (35, 62, .186), (160, 74, .188)]
    d = split(x, y, z, F, 110, .0035, .0035)
    d = chips(d, X, Y, Z, [(.205, -.175, .14, .125), (-.215, -.145, .10, .10), (-.05, -.205, .22, .12), (.19, .16, .20, .115), (-.155, .20, .16, .105), (.03, -.225, .01, .10)], 120)
    if not fine: return d
    d = d - .0014 * beds(x, y, z, (.35, -.2), 75, 7); d = crack(d, X, Y, Z, (.5, .3, .8), .105, .0017, .014, 130, .008)
    return d + .0013 * noise(X, Y, Z, 70, 131, 4, .6)
FIT = {}; FIELD = dict(rock_boulder=boulder, rock_slab=slab, rock_chunk=chunk)

def solid(k, fine):
    """mesh of the field fitted to the box: points (Blender axes), triangles, curvature at two sizes (+ on edges, - in hollows)"""
    g = KIND[k]; x0, x1, h, z0, z1 = g['box']; st = g['step'] * (1 if fine else 1.8); m = .06 * (x1 - x0) + 4 * st
    ax = [np.arange(a - m, b + m, st, np.float32) for a, b in ((x0, x1), (-z1, -z0), (0, h))]; ax[2] = np.arange(-4 * st, h * 1.15, st, np.float32)
    X, Y, Z = np.meshgrid(*ax, indexing='ij', copy=False); d = FIELD[k](X, Y, Z, fine).astype(np.float32); d = np.maximum(d, -Z)
    lab, n = nd.label(d < 0); 
    if n > 1: big = 1 + np.argmax(nd.sum_labels(np.ones_like(d), lab, range(1, n + 1))); d[(lab != big) & (lab > 0)] = st
    lab, n = nd.label(d >= 0)                                                                          # hollows inside: closed
    if n > 1: d[(lab != lab[0, 0, -1]) & (lab > 0)] = -st
    P, F, _, _ = measure.marching_cubes(np.pad(d, 1, constant_values=st), 0); P -= 1; cv = [nd.map_coordinates(nd.gaussian_filter(d, s) - d, P.T, order=1) / (s * st) for s in (2., 7.)]
    P = P * st + [a[0] for a in ax]; lo, hi = P.min(0), P.max(0); fit = FIT.setdefault(k, (lo, hi)); lo, hi = fit; print(k, 'field box', lo.round(3), hi.round(3), len(P))
    P = (P - lo) / (hi - lo) * [x1 - x0, z1 - z0, h] + [x0, -z1, 0]; return P, F[:, ::-1] if np.sum(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) * (P[F[:, 0]] - P.mean(0))) < 0 else F, cv

def tri(me):
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
def write(path, name, me, box):
    tri(me); uv = me.uv_layers[0].data; V, P, Nn, U, I = {}, [], [], [], []; cn = me.corner_normals
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]; q, t = cn[li].vector, uv[li].uv; key = (v.index, round(t[0], 5), round(t[1], 5))
            if key not in V: V[key] = len(P); P.append((v.co[0], v.co[2], -v.co[1])); Nn.append((q[0], q[2], -q[1])); U.append((t[0], 1 - t[1]))
            I.append(V[key])
    P = np.array(P); x0, x1, h, z0, z1 = box; lo, hi = P.min(0), P.max(0); P = (P - lo) / (hi - lo) * [x1 - x0, h, z1 - z0] + [x0, 0, z0]        # reducing eats the corners; back to the box
    b, vw, ac = b'', [], []
    for a, ct, ty, tg in ((np.array(P, '<f4'), 5126, 'VEC3', 34962), (np.array(Nn, '<f4'), 5126, 'VEC3', 34962), (np.array(U, '<f4'), 5126, 'VEC2', 34962), (np.array(I, '<u2'), 5123, 'SCALAR', 34963)):
        d = a.tobytes(); vw.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), target=tg)); b += d + b'\0' * (-len(d) % 4); ac.append(dict(bufferView=len(vw) - 1, componentType=ct, count=len(a), type=ty))
        if len(ac) == 1: ac[0].update(min=a.min(0).tolist(), max=a.max(0).tolist())
    j = dict(asset=dict(version='2.0', generator='meshmoor rocks'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])],
             materials=[dict(name='Rock', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2))],
             textures=[dict(source=i, sampler=0) for i in range(3)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], images=[dict(uri=f'tex/rocks_{q}.jpg') for q in ('c', 'n', 'orm')], accessors=ac, bufferViews=vw, buffers=[dict(byteLength=len(b))])
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(b), 0x004E4942) + b); print(name, len(I) // 3, 'triangles', len(P), 'vertices')

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    def obj(n, me, x=0): o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.location.x = x; return o
    def act(*o): bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active = o[-1]
    def reduce(o, n):
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, (n + .5) / sum(len(p.vertices) - 2 for p in o.data.polygons)); act(o); bpy.ops.object.modifier_apply(modifier='d')

    lows, his = [], []
    for i, k in enumerate(KIND):
        P, F, cv = solid(k, True); me = bpy.data.meshes.new(k); me.from_pydata(P.tolist(), [], F.tolist()); me.update(); me.shade_smooth()
        for n, A in (('pos', P), ('curv', np.stack([*cv, cv[0] * 0], 1))): a = me.attributes.new(n, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', A.astype(np.float32).ravel())
        his.append(obj(k + '_hi', me, i * 3.)); P, F, _ = solid(k, False); me = bpy.data.meshes.new(k + '_lo'); me.from_pydata(P.tolist(), [], F.tolist()); me.update(); lo = obj(k, me, i * 3.)      # the game mesh comes from the plain field: cracks and beds are only baked
        reduce(lo, 6000); s = lo.modifiers.new('s', 'SMOOTH'); s.iterations = 1; s.factor = .3; bpy.ops.object.modifier_apply(modifier='s'); reduce(lo, KIND[k]['tris'][0]); tri(lo.data)
        a = lo.data.attributes.new('id', 'INT', 'FACE'); a.data.foreach_set('value', [i] * len(lo.data.polygons)); lows.append(lo)
    act(*lows[1:], lows[0]); bpy.ops.object.join(); low = bpy.context.object; low.data.shade_smooth()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.004); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    # the small stone is seen closest for its size, the underside never: more and fewer texels
    uv = low.data.uv_layers[0].data; idl = [a.value for a in low.data.attributes['id'].data]; W0 = np.array([p.normal.z < -.8 for p in low.data.polygons])
    for p in low.data.polygons:
        q = (1., 1.45, 2.3)[idl[p.index]] * (.3 if W0[p.index] else 1)
        for li in p.loop_indices: uv[li].uv = uv[li].uv * q
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.004, rotate=True); bpy.ops.object.mode_set(mode='OBJECT')

    m = bpy.data.materials.new('hi'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); at = N.new('ShaderNodeAttribute'); L.new(at.outputs['Vector'], em.inputs[0])
    bs = N.new('ShaderNodeBsdfDiffuse'); tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 75; nz.inputs['Detail'].default_value = 5; nz.inputs['Roughness'].default_value = .65; L.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .004; L.new(nz.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal'])
    for h in his: h.data.materials.append(m)
    ml = bpy.data.materials.new('lo'); ml.use_nodes = True; low.data.materials.clear(); low.data.materials.append(ml); ti = ml.node_tree.nodes.new('ShaderNodeTexImage'); ml.node_tree.nodes.active = ti; res = {}
    sc.world = bpy.data.worlds.new('w')
    for t, kind, spp in (('pos', 'EMIT', 4), ('curv', 'EMIT', 4), ('n', 'NORMAL', 16), ('on', 'NORMAL', 4), ('ao', 'AO', 64)):
        I = bpy.data.images.new(t, S, S, float_buffer=True, alpha=True); I.colorspace_settings.name = 'Non-Color'; ti.image = I; sc.cycles.samples = spp; at.attribute_name = t if kind == 'EMIT' else ''
        L.new((em if kind == 'EMIT' else bs).outputs[0], out.inputs[0]); act(*his, low)
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.05, max_ray_distance=.13, margin=0, normal_space='OBJECT' if t == 'on' else 'TANGENT'); A = np.empty(S * S * 4, np.float32); I.pixels.foreach_get(A); res[t] = A.reshape(S, S, 4)[::-1]
    hit = (res['pos'][..., 3] > .5) & (np.abs(res['n'][..., :3] - .5).sum(2) > .05); near = nd.distance_transform_edt(~hit, return_distances=False, return_indices=True); fill = lambda a: a[near[0], near[1]]   # texels outside spread the nearest colour: no dark seams far away
    pos, curv, n, on, ao = (fill(res[q][..., :3]) for q in ('pos', 'curv', 'n', 'on', 'ao')); on = on * 2 - 1; ao = ao.mean(2)
    uv = low.data.uv_layers[0].data; which = np.zeros((S, S), np.int32)                                                                    # stone each texel belongs to
    for p in low.data.polygons: cv2.fillPoly(which, [np.array([[uv[l].uv[0] * S, (1 - uv[l].uv[1]) * S] for l in p.loop_indices]).round().astype(np.int32)], idl[p.index])
    which = fill(which)
    for i, (k, g) in enumerate(KIND.items()):
        for suf, t in zip(('', '_mid', '_far'), g['tris']):
            me = low.data.copy(); bm = bmesh.new(); bm.from_mesh(me); il = bm.faces.layers.int['id']; bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[il] != i], context='FACES'); bmesh.ops.translate(bm, verts=bm.verts, vec=(low.location.x - i * 3., 0, 0)); bm.to_mesh(me); bm.free(); o = obj('t', me)
            if suf: reduce(o, t)
            write(f'{OUT}/{k}{suf}.glb', k + suf, o.data, g['box']); bpy.data.objects.remove(o)
    return dict(pos=pos, curv=curv, n=n, on=on, ao=ao, which=which, hit=hit)

B = dict(np.load(KEEP)) if KEEP and os.path.exists(KEEP) else build()
if KEEP: np.savez(KEEP, **B)
pos, curv, n, on, ao, which, hit = (B[q] for q in ('pos', 'curv', 'n', 'on', 'ao', 'which', 'hit'))
def paint():
    lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); scan = lin(cv2.imread(ROOT + '/base/textures/ground/cliff_rock_1024_c.webp')[..., ::-1].astype(np.float32) / 255); lum = scan.mean(2); lum = lum / nd.gaussian_filter(lum, 60, mode='wrap')
    x, y, z = pos[..., 0] + which * 5., pos[..., 1], pos[..., 2]; u = np.array([.75, 1.6, 2.6])[which]; f = np.array([1., 1.6, 3.4])[which]; H = np.array([KIND[k]['box'][2] for k in KIND])[which]
    dip = np.array([(.10, .06), (.07, -.05), (.35, -.2)])[which]; h = z + dip[..., 0] * pos[..., 0] + dip[..., 1] * pos[..., 1]
    side = lambda a: nd.map_coordinates(lum, [(-h * u * S) % S, (a * u * S) % S], order=1, mode='grid-wrap'); wx = on[..., 0] ** 2; wy = on[..., 1] ** 2; beds_ = (side(y) * wx + side(x + .37) * wy) / np.maximum(wx + wy, 1e-4)
    up = ss(.55, .9, on[..., 2]); grain = 1 + .16 * noise(x * f, y * f, z * f, 60, 3, 4, .7); g = (1 + (beds_ - 1) * .55) * (1 - up) * (.5 + .5 * grain) + grain * up; g = g * (1 + .07 * noise(x * f, y * f, z * f, 120, 5, 2))
    base = np.array([(.255, .232, .196), (.225, .215, .195), (.275, .243, .198)])[which]; c = base * np.clip(g, .35, 1.6)[..., None]
    b = (.5 * noise(x * f * .15, y * f * .15, h * f, 13, 8, 3) * (1 - .6 * up))[..., None]; c = c * (1 + .20 * b) * (1 + b * np.array([.07, 0, -.08]))      # beds a little lighter or browner
    rust = ss(.25, .9, noise(x * f, y * f, z * f, 3.2, 12, 4))[..., None]; c = c * (1 - rust * .55) + c * np.array([1.18, .95, .68]) * rust * .55
    fine, wide = curv[..., 0], curv[..., 1]; edge = ss(.05, .34, wide + .5 * fine)[..., None]; c = c * (1 + .50 * edge) + .018 * edge                       # worn edges pale, hollows dark
    hole = ss(.03, .30, -(wide + .6 * fine))[..., None]; c = c * (1 - .50 * hole)
    p = noise(x * f, y * f, z * f, 9, 21, 4, .62) + .55 * noise(x * f, y * f, z * f, 2.4, 22, 2); li = (ss(.52, .62, p) * ss(-.1, .5, on[..., 2]) * ss(.2, .5, z / H) * (1 - hole[..., 0]))[..., None]      # lichen, crusts with a hard rim, on what faces the sky
    c = c * (1 - .72 * li) + np.array([.335, .345, .270]) * (.75 + .35 * grain[..., None] - .1) * .72 * li
    q = noise(x * f, y * f, z * f, 7, 31, 4, .62) + .4 * noise(x * f, y * f, z * f, 3, 32, 2); lo = (ss(.66, .72, q) * ss(.0, .4, on[..., 2]) * (1 - li[..., 0]) * .55)[..., None]; c = c * (1 - lo) + np.array([.075, .072, .066]) * lo       # and the dark kind
    dust = (ss(.36, .05, z / H + .10 * noise(x * f, y * f, z * f, 5, 41, 3)) * .62 + .22 * up * ss(.0, .8, noise(x * f, y * f, z * f, 4, 42, 3)))[..., None]; c = c * (1 - dust) + np.array([.285, .215, .135]) * (.55 + .45 * np.clip(g, .4, 1.4))[..., None] * dust   # loess from the ground
    return np.clip(c * (.42 + .58 * ao[..., None]) * .56, 0, 1)
c = paint(); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
w = lambda f, a, q: cv2.imwrite(f'{OUT}/tex/{f}.jpg', np.clip(a[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
w('rocks_c', c, 84); w('rocks_n', n, 84); w('rocks_orm', np.dstack([ao, np.clip(.86 - .08 * ss(.05, .3, curv[..., 1]), 0, 1), ao * 0]), 80); print('mean', c[hit].mean(0), n[hit].mean(0), 'used', hit.mean())
