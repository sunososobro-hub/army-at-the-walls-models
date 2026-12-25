"""Shared kit for tools/offroad: shapes in Blender, procedural surfaces baked to one atlas per file, one glb out.
Needs `pip install bpy opencv-python-headless`. Build space: metres, z up, front = -y (glTF: +y up, front +z), left side = +x."""
import bpy, bmesh, math, json, struct, os, sys
import numpy as np
from mathutils import Vector, Matrix
W = os.environ.get('WORK', '/tmp/offroad'); os.makedirs(W, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False; MATS.clear(); PARTS.clear()
MATS, PARTS = {}, []

# ---------- surfaces ----------
class G:
    """tiny node-graph writer"""
    def __init__(s, m): s.T = m.node_tree; s.N = s.T.nodes; s.L = s.T.links
    def n(s, t, **k):
        x = s.N.new(t)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def put(s, sock, v):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, tuple): sock.default_value = v if len(v) == len(sock.default_value) else (*v, 1)
        else: s.L.new(v, sock)
    def m(s, op, a, b=0., c=0., clamp=False):
        x = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(x.inputs[i], v)
        return x.outputs[0]
    def step(s, v, lo, hi):
        x = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.put(x.inputs[0], v); s.put(x.inputs[1], lo); s.put(x.inputs[2], hi); return x.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('ShaderNodeMixRGB', blend_type=mode); s.put(x.inputs[0], f); s.put(x.inputs[1], a); s.put(x.inputs[2], b); return x.outputs[0]
    def noise(s, scale, detail=5., rough=.6, vec=None, stretch=None):
        x = s.n('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        v = vec or s.pos
        if stretch: mp = s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; s.L.new(v, mp.inputs[0]); v = mp.outputs[0]
        s.L.new(v, x.inputs['Vector']); return x.outputs[0]

def surface(name, color, rough=.6, metal=0., slot='Trim', chips=0., rust=(.105, .040, .016), mud=0., mudz=(.35, 1.0), grain=0., grain_scale=300., vary=.12, weave=0., wet=0., fn=None):
    """a baked material. chips: how much paint has gone; mud: strength of dried river silt, thick below mudz[0], gone above mudz[1]"""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; g = G(m); g.N.clear(); geo = g.n('ShaderNodeNewGeometry'); g.pos = geo.outputs['Position']; g.nrm = geo.outputs['Normal']
    big, fine = g.noise(3.1, 6), g.noise(21, 6, .65); h = g.noise(grain_scale, 2) if grain else 0.
    c = g.mix(1., color, g.mix(g.step(big, .3, .7), (1 - vary,) * 3, (1 + vary * .5,) * 3), 'MULTIPLY'); r = g.m('ADD', rough, g.m('MULTIPLY', g.m('SUBTRACT', fine, .5), .22)); me = metal; bump = g.m('MULTIPLY', h, grain) if grain else 0.
    bv = g.n('ShaderNodeBevel', samples=4); bv.inputs[0].default_value = .012; d = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.L.new(bv.outputs[0], d.inputs[0]); g.L.new(g.nrm, d.inputs[1]); edge = g.step(d.outputs['Value'], .995, .88)
    if chips:
        k = g.m('ADD', g.m('ADD', g.noise(5.3, 9, .68), g.m('MULTIPLY', edge, .16)), g.m('MULTIPLY', g.m('SUBTRACT', big, .5), .35))
        halo = g.step(k, .70 - chips * .2, .74 - chips * .2); core = g.step(k, .735 - chips * .2, .755 - chips * .2)
        rc = g.mix(g.noise(34, 6, .7), tuple(v * .55 for v in rust), tuple(min(1, v * 1.9) for v in rust)); c = g.mix(g.m('MULTIPLY', halo, .45), c, tuple(min(1, v * 2.4) for v in rust)); c = g.mix(core, c, rc)
        streak = g.m('MULTIPLY', g.step(g.noise(9, 4, .6, stretch=(1, 1, .07)), .56, .72), .30); c = g.mix(streak, c, tuple(v * 1.6 for v in rust)); r = g.m('ADD', r, g.m('MULTIPLY', core, .35), clamp=True); bump = g.m('SUBTRACT', bump, g.m('MULTIPLY', core, .0009))
    elif metal or name.startswith('steel'): c = g.mix(g.m('MULTIPLY', edge, .45), c, tuple(min(1, v * 2.5 + .05) for v in color))
    if weave:
        for sc in ((1, 0, 1), (0, 1, 1)):
            w = g.n('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 90; mp = g.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc; g.L.new(g.pos, mp.inputs[0]); g.L.new(mp.outputs[0], w.inputs[0]); bump = g.m('ADD', bump, g.m('MULTIPLY', w.outputs['Fac'], weave))
        bump = g.m('ADD', bump, g.m('MULTIPLY', g.noise(14, 3), .012))
    if fn: c, r, me, bump = fn(g, c, r, me, bump)
    if mud:
        sx = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.pos, sx.inputs[0]); zz = g.m('SUBTRACT', 1., g.step(sx.outputs[2], *mudz)); f = g.step(g.m('ADD', g.m('MULTIPLY', zz, .9), g.m('MULTIPLY', g.m('SUBTRACT', g.noise(8, 8, .7), .5), 1.1)), .32, .85); f = g.m('MULTIPLY', f, mud)
        c = g.mix(f, c, g.mix(fine, (.17, .145, .11), (.30, .265, .21))); r = g.m('ADD', g.m('MULTIPLY', r, g.m('SUBTRACT', 1., f)), g.m('MULTIPLY', f, .78)); me = g.m('MULTIPLY', me, g.m('SUBTRACT', 1., f)); bump = g.m('ADD', bump, g.m('MULTIPLY', f, .0012))
    if wet: r = g.m('MULTIPLY', r, 1 - wet)
    out = g.n('ShaderNodeOutputMaterial'); em = [g.n('ShaderNodeEmission') for _ in 'cr']; g.put(em[0].inputs[0], c); cb = g.n('ShaderNodeCombineXYZ'); g.put(cb.inputs[1], r); g.put(cb.inputs[2], me); g.L.new(cb.outputs[0], em[1].inputs[0])
    bs = g.n('ShaderNodeBsdfPrincipled'); g.put(bs.inputs['Base Color'], c); g.put(bs.inputs['Roughness'], r); g.put(bs.inputs['Metallic'], me)
    if not isinstance(bump, float): bp = g.n('ShaderNodeBump'); bp.inputs['Distance'].default_value = 1.; g.L.new(bump, bp.inputs['Height']); g.L.new(bp.outputs[0], bs.inputs['Normal'])
    ti = g.n('ShaderNodeTexImage'); g.N.active = ti; m['slot'] = slot
    MATS[name] = dict(m=m, out=out.inputs[0], c=em[0].outputs[0], r=em[1].outputs[0], full=bs.outputs[0], img=ti, slot=slot, g=g); g.L.new(bs.outputs[0], out.inputs[0]); return MATS[name]

def plain(name, color, rough, metal=0., alpha=1., emit=0.):
    """not baked: glass and lamps, the game may switch them"""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha
    if alpha < 1: m.surface_render_method = 'BLENDED'
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    MATS[name] = dict(m=m, slot=None); return MATS[name]

# ---------- shapes ----------
def add(me, mat, node='body', bev=0., seg=2, smooth=True, angle=35):
    o = bpy.data.objects.new(node, me); bpy.context.scene.collection.objects.link(o); me.materials.clear(); me.materials.append(mat['m'])
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(30); b.harden_normals = False
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    if bev: bpy.ops.object.modifier_apply(modifier='b')
    if smooth: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle if not bev else 50))
    if bev:
        w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; bpy.ops.object.modifier_apply(modifier='w')
    PARTS.append(o); return o
def mesh(V, F):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def rot(axis, deg): return Matrix.Rotation(math.radians(deg), 4, axis)
def box(c, s, mat, node='body', bev=.006, r=None, taper=(1, 1), seg=2):
    V = [Vector((x * s[0] / 2 * (taper[0] if z > 0 else 1), y * s[1] / 2 * (taper[1] if z > 0 else 1), z * s[2] / 2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    if r: V = [r @ v for v in V]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return add(mesh([v + Vector(c) for v in V], F), mat, node, min(bev, min(s) * .45), seg)
def prism(poly, axis, a, b, mat, node='body', bev=.006, seg=2):
    """polygon in the other two axes (in x,y,z order), pushed from a to b along axis"""
    at = lambda p, d: {'x': (d, *p), 'y': (p[0], d, p[1]), 'z': (*p, d)}[axis]; n = len(poly)
    return add(mesh([at(p, a) for p in poly] + [at(p, b) for p in poly], [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), mat, node, bev, seg)
def strip(path, t):
    """open 2D path -> closed band of thickness t"""
    P = [Vector(p) for p in path]; out = []
    for i, p in enumerate(P):
        d = ((P[min(i + 1, len(P) - 1)] - p).normalized() if i < len(P) - 1 else Vector((0, 0))) + ((p - P[i - 1]).normalized() if i else Vector((0, 0))); d.normalize(); e = (P[i + 1] - p if i < len(P) - 1 else p - P[i - 1]).normalized(); n = Vector((-d.y, d.x)); out.append(p + n * t / max(.5, abs(n.dot(Vector((-e.y, e.x))))))
    return [tuple(p) for p in P] + [tuple(p) for p in reversed(out)]
def fillet(P, r, n=4, closed=False):
    P = [Vector(p) for p in P]; out = []; N = len(P)
    for i, p in enumerate(P):
        if not closed and i in (0, N - 1): out.append(p); continue
        a, b = P[i - 1] - p, P[(i + 1) % N] - p; k = min(r, a.length * .49, b.length * .49); a, b = p + a.normalized() * k, p + b.normalized() * k
        out += [a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t for t in [j / n for j in range(n + 1)]]
    return out
def tube(P, r, mat, node='body', fil=.05, seg=10, closed=False, n=4, cap=True):
    P = fillet(P, fil, n, closed) if fil and len(P) > 2 else [Vector(p) for p in P]; N = len(P); V = []; F = []; up = None
    for i, p in enumerate(P):
        d = (P[(i + 1) % N] - P[i - 1]) if closed or 0 < i < N - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2]); d.normalize()
        up = (up - d * up.dot(d)).normalized() if up is not None else d.orthogonal().normalized(); s = d.cross(up); rr = r(i / (N - 1)) if callable(r) else r
        V += [p + (up * math.cos(a) + s * math.sin(a)) * rr for a in [2 * math.pi * k / seg for k in range(seg)]]
    for i in range(N if closed else N - 1): F += [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) % N * seg + (k + 1) % seg, (i + 1) % N * seg + k) for k in range(seg)]
    if not closed and cap: F += [tuple(range(seg)), tuple(range((N - 1) * seg, N * seg))]
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return add(me, mat, node, 0, angle=50)
def lathe(prof, c, axis, mat, node='body', seg=24, bev=0., closed=False, angle=35):
    """prof: (distance along axis, radius)"""
    V = []; F = []; n = len(prof); A = {'x': lambda d, a, b: (d, a, b), 'y': lambda d, a, b: (a, d, b), 'z': lambda d, a, b: (a, b, d)}[axis]
    for k in range(seg): t = 2 * math.pi * k / seg; V += [Vector(A(d, r * math.cos(t), r * math.sin(t))) + Vector(c) for d, r in prof]
    for k in range(seg):
        for i in range(n if closed else n - 1): F.append((k * n + i, k * n + (i + 1) % n, (k + 1) % seg * n + (i + 1) % n, (k + 1) % seg * n + i))
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return add(me, mat, node, bev, angle=angle)
def cyl(c, r, d, axis, mat, node='body', seg=16, bev=.003):
    b = min(bev, r * .4, d * .4); return lathe([(-d / 2, 0), (-d / 2, r - b), (-d / 2 + b, r), (d / 2 - b, r), (d / 2, r - b), (d / 2, 0)], c, axis, mat, node, seg)
def loft(S, mat, node='body', bev=0., cap=False, closed=False, angle=35):
    n = len(S[0]); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(S) - 1) for j in range(n if closed else n - 1)]
    if cap: F += [tuple(range(n)), tuple(range((len(S) - 1) * n, len(S) * n))]
    return add(mesh([p for s in S for p in s], F), mat, node, bev, angle=angle)
def mirror(f):
    for s in (-1, 1): f(s)

# ---------- bake and write ----------
def bake(objs, stem, size, ao_dist=.35, margin=6, uv=True, samples=28, quality=88):
    """join, unwrap, bake colour / normal / occlusion-roughness-metal into W/<stem>_{c,n,orm}.jpg, return the joined object"""
    import cv2
    s = bpy.context.scene; names = sorted({o.name.split('.')[0] for o in objs})
    for o in objs:
        me = o.data; a = me.attributes.new('nid', 'INT', 'FACE'); a.data.foreach_set('value', [names.index(o.name.split('.')[0])] * len(me.polygons))
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); J = bpy.context.object
    if uv:
        while J.data.uv_layers: J.data.uv_layers.remove(J.data.uv_layers[0])
        J.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=3. / size, rotate=True, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    used = {J.data.materials[p.material_index].name for p in J.data.polygons}; B = [MATS[n] for n in used if MATS[n]['slot']]; res = {}
    dummy = bpy.data.images.new('dummy', 4, 4)
    for n in used:
        if not MATS[n]['slot']: t = MATS[n]['m'].node_tree.nodes; x = t.new('ShaderNodeTexImage'); x.name = 'dummy'; x.image = dummy; t.active = x
    s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = ao_dist
    for k, src, kind, sp in (('c', 'c', 'EMIT', 3), ('r', 'r', 'EMIT', 2), ('n', 'full', 'NORMAL', 4), ('ao', 'full', 'AO', samples)):
        I = bpy.data.images.new(k, size, size, float_buffer=True); I.colorspace_settings.name = 'Non-Color'; s.cycles.samples = sp
        for b in B: b['g'].L.new(b[src], b['out']); b['img'].image = I
        bpy.ops.object.bake(type=kind, margin=margin, use_clear=True); A = np.empty(size * size * 4, np.float32); I.pixels.foreach_get(A); res[k] = A.reshape(size, size, 4)[::-1, :, :3].copy(); bpy.data.images.remove(I)
    for n in used:
        if not MATS[n]['slot']: t = MATS[n]['m'].node_tree.nodes; t.remove(t['dummy'])
    ao = res['ao'].mean(2); c = np.clip(res['c'], 0, 1) * (.72 + .28 * ao[..., None]); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); orm = np.dstack([ao, np.clip(res['r'][..., 1], .04, 1), np.clip(res['r'][..., 2], 0, 1)])
    for t, a, q in (('c', c, quality), ('n', res['n'], quality + 2), ('orm', orm, quality - 4)): cv2.imwrite(f'{W}/{stem}_{t}.jpg', np.clip(a[..., ::-1] * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])
    J['names'] = json.dumps(names); return J

def tri(me):
    me.calc_loop_triangles(); return len(me.loop_triangles)
def write(path, J, stem=None, pivots={}, parents={}, tints={}, decimate=1., tex=None, double=(), blend_keep=True, root=None, extra=None):
    """J (joined, with nid) -> glb. Nodes come back apart, each at its own pivot. tex: texture uri pattern with {} when the images stay outside the file"""
    import cv2
    names = json.loads(J['names']); me = J.data
    if decimate < 1:
        o = J.copy(); o.data = me.copy(); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = decimate; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); me = o.data
    me = me.copy(); bm = bmesh.new(); bm.from_mesh(me); 
    me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', T); pi = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('polygon_index', pi)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); nr = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', nr); nr = nr.reshape(-1, 3); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    nid = np.empty(len(me.polygons), int); me.attributes['nid'].data.foreach_get('value', nid); mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi); bm.free()
    col = None
    if 'Col' in me.attributes: col = np.empty(len(me.loops) * 4, np.float32); me.attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)
    yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); blob = b''; views = []; acc = []; mats = []; midx = {}; meshes = []; nodes = []
    def put(a, ct, ty, tg, mm=False):
        nonlocal blob; d = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(d), target=tg)); blob += d + b'\0' * (-len(d) % 4); x = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty)
        if mm: x['min'] = a.min(0).tolist(); x['max'] = a.max(0).tolist()
        acc.append(x); return len(acc) - 1
    def mat(n):
        b = MATS[n]; key = b['slot'] or n
        if key in midx: return midx[key]
        if b['slot']: d = dict(name=key, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1), occlusionTexture=dict(index=2)); 
        else:
            q = next(x for x in b['m'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs; a = q['Alpha'].default_value; d = dict(name=n, pbrMetallicRoughness=dict(baseColorFactor=[*[round(v, 4) for v in q['Base Color'].default_value[:3]], round(a, 3)], roughnessFactor=round(q['Roughness'].default_value, 3), metallicFactor=round(q['Metallic'].default_value, 3)))
            if a < 1: d.update(alphaMode='BLEND', doubleSided=True)
            if q['Emission Strength'].default_value: d['emissiveFactor'] = [round(min(1, v), 3) for v in q['Emission Color'].default_value[:3]]
        if key in tints: d['pbrMetallicRoughness']['baseColorFactor'] = [*tints[key], 1]
        if key in double: d['doubleSided'] = True
        mats.append(d); midx[key] = len(mats) - 1; return midx[key]
    slots = [m.name for m in me.materials]; tris = 0
    for k, nm in enumerate(names):
        piv = np.array(pivots.get(nm, (0, 0, 0)), np.float32); prims = []; groups = {}
        for s_ in np.unique(mi[nid == k]): groups.setdefault(mat(slots[s_]), []).append(s_)
        for gm, ss in groups.items():
            sel = (nid[pi] == k) & np.isin(mi[pi], ss); L = T.reshape(-1, 3)[sel].ravel()
            if not len(L): continue
            rows = np.concatenate([yup(co[vi[L]] - piv), yup(nr[L]), np.stack([uv[L, 0], 1 - uv[L, 1]], 1)] + ([col[L]] if col is not None else []), 1).astype(np.float32); u, inv = np.unique(np.round(rows, 5), axis=0, return_inverse=True); inv = inv.ravel(); tris += len(L) // 3
            at = dict(POSITION=put(u[:, :3].astype('<f4'), 5126, 'VEC3', 34962, True), NORMAL=put(u[:, 3:6].astype('<f4'), 5126, 'VEC3', 34962), TEXCOORD_0=put(u[:, 6:8].astype('<f4'), 5126, 'VEC2', 34962))
            if col is not None: at['COLOR_0'] = put(u[:, 8:12].astype('<f4'), 5126, 'VEC4', 34962)
            prims.append(dict(attributes=at, indices=put(inv.astype('<u2') if len(u) < 65535 else inv.astype('<u4'), 5123 if len(u) < 65535 else 5125, 'SCALAR', 34963), material=gm))
        meshes.append(dict(name=nm, primitives=prims)); nodes.append(dict(name=nm, mesh=len(meshes) - 1, translation=[float(piv[0]), float(piv[2]), float(-piv[1])]) if nm in pivots else dict(name=nm, mesh=len(meshes) - 1))
    j = dict(asset=dict(version='2.0', generator='meshmoor offroad'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc)
    if any('baseColorTexture' in m['pbrMetallicRoughness'] for m in mats):
        j.update(textures=[dict(source=i, sampler=0) for i in range(3)], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], images=[])
        for t in ('c', 'n', 'orm'):
            if tex: j['images'].append(dict(uri=tex.format(t)))
            else:
                f = f'{W}/{stem}_{t}.jpg'; d = open(f, 'rb').read()
                if decimate < 1: im = cv2.imread(f); d = cv2.imencode('.jpg', cv2.resize(im, None, fx=.25 if decimate < .12 else .5, fy=.25 if decimate < .12 else .5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tobytes()
                views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(d))); blob += d + b'\0' * (-len(d) % 4); j['images'].append(dict(bufferView=len(views) - 1, mimeType='image/jpeg'))
    j.update(bufferViews=views, buffers=[dict(byteLength=len(blob))]); t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob)
    a = yup(co); size = np.ptp(a, 0); print(os.path.basename(path), 'tris', tris, 'size', size.round(2).tolist(), 'min y', round(float(a[:, 1].min()), 3), f'{os.path.getsize(path) / 1e6:.2f} MB', flush=True)
    return dict(tris=int(tris), size=[round(float(v), 2) for v in size])

def look(path, eye, at, size=(900, 640), fov=40, samples=24, light=None):
    """quick Cycles picture of everything in the scene"""
    s = bpy.context.scene; w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.75, .82, .9, 1); bg.inputs[1].default_value = .9
    if 'sun' not in bpy.data.objects: l = bpy.data.lights.new('sun', 'SUN'); l.energy = 2.2; l.angle = .3; o = bpy.data.objects.new('sun', l); o.rotation_euler = (.7, .3, .8); s.collection.objects.link(o); c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c
    c = bpy.data.objects['cam']; c.location = eye; c.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler(); c.data.angle = math.radians(fov); c.data.clip_start = .01
    s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; s.cycles.use_denoising = True; s.view_settings.view_transform = 'Standard'; s.render.filepath = path; s.render.image_settings.file_format = 'JPEG'; bpy.ops.render.render(write_still=True); s.cycles.use_denoising = False
