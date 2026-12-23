"""meshkit: shared generator for every style. Runs inside Blender (bpy).

Coordinates in this file are glTF ones (x, y up, z front); G()/B() convert to and from Blender.
body(build)  -> dense, weighted, unclothed body. Everything else is cut from it.
shell(...)   -> garment: a region of the body, pushed outward. Keeps the body's bone weights,
                so any style's clothes follow the shared rig without extra work.
"""
import bpy, bmesh, json, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, '..', 'spec.json'), encoding='utf-8'))
J = {n: Vector(p) for n, _, p in SPEC['bones']}
HIP_X, HIP_Y, KNEE_Y, ANKLE_Y = J['thR'].x, J['thR'].y, J['knR'].y, J['ftR'].y
SH_X, SH_Y, EL_Y, WR_Y = J['shR'].x, J['shR'].y, J['elR'].y, J['handR'].y
ARM_GAP_X = .232                 # below the armpit: |x| beyond this is arm, inside is torso


def G(x, y, z): return Vector((x, -z, y))          # glTF -> Blender
def B(v): return Vector((v.x, v.z, -v.y))          # Blender -> glTF
def sm(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)


def prof(keys, y):
    if y <= keys[0][0]: return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if y <= b[0]:
            t = sm((y - a[0]) / (b[0] - a[0])); return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]
    return keys[-1][1:]


def material(name, hexcol, rough=.7):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = False
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*lin, 1); p.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*lin, 1); return m


def base_mat(name): return material(name, SPEC['materials'][name])


# ---------- primitives (into a bmesh) ----------
def loft(bm, rings, axis='y', n=28):
    """rings: [(cx,cy,cz,a,b,exp)]; superellipse sections across `axis`, closed at both ends."""
    prev = first = None
    for cx, cy, cz, a, b, e in rings:
        cur = []
        for j in range(n):
            th = j / n * math.tau; cs, sn = math.cos(th), math.sin(th)
            u = math.copysign(abs(cs) ** (2 / e), cs) * a; v = math.copysign(abs(sn) ** (2 / e), sn) * b
            cur.append(bm.verts.new(G(cx + u, cy, cz + v) if axis == 'y' else G(cx + u, cy + v, cz)))
        if prev:
            for j in range(n): bm.faces.new((prev[j], prev[(j + 1) % n], cur[(j + 1) % n], cur[j]))
        else: first = cur
        prev = cur
    bm.faces.new(first[::-1]); bm.faces.new(prev)


def ball(bm, c, r, sub=3):
    vs = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)['verts']
    for v in vs: p = B(v.co); v.co = G(c[0] + p.x * r[0], c[1] + p.y * r[1], c[2] + p.z * r[2])
    return vs


def chain(bm, pts, radii, step=.35):
    """Round limb through points (fingers, thumbs): overlapping balls, fused later by remesh()."""
    for (p, q), (r, s) in zip(zip(pts, pts[1:]), zip(radii, radii[1:])):
        p, q = Vector(p), Vector(q); k = max(2, int((q - p).length / (min(r, s) * step)))
        for i in range(k + 1):
            t = i / k; ball(bm, p.lerp(q, t), [r + (s - r) * t] * 3, 2)


def to_object(bm, name, mat=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob


def modify(ob, kind, **kw):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    m = ob.modifiers.new('m', kind)
    for k, v in kw.items(): setattr(m, k, v)
    bpy.ops.object.modifier_apply(modifier=m.name); return ob


def remesh(ob, voxel, smooth=6):
    modify(ob, 'REMESH', mode='VOXEL', voxel_size=voxel); return modify(ob, 'SMOOTH', factor=.5, iterations=smooth)


def union(ob):
    """Drop everything inside. Sheets hidden just under the skin would otherwise dent the voxel remesh."""
    c = bpy.data.objects.new('empty', bpy.data.meshes.new('empty')); bpy.context.collection.objects.link(c)
    modify(ob, 'BOOLEAN', operation='UNION', solver='EXACT', use_self=True, object=c); bpy.data.objects.remove(c); return ob


def relax(ob, amount, times):
    """Smooth only where amount(x, y, z) > 0: blends the joins between primitives."""
    bm = bmesh.new(); bm.from_mesh(ob.data); part = [(v, amount(*B(v.co))) for v in bm.verts]; part = [(v, k) for v, k in part if k > 0]
    for _ in range(times):
        new = [v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), .5 * k) for v, k in part]
        for (v, _k), co in zip(part, new): v.co = co
    bm.to_mesh(ob.data); bm.free(); return ob


def tris(ob): return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def reduce_to(ob, target):
    n = tris(ob)
    if n > target: modify(ob, 'DECIMATE', ratio=target / n)
    return ob


# ---------- bone weights ----------
def weights(x, y, z):
    """Bone weights of a body point, as a dict."""
    ax, sd = abs(x), 'L' if x < 0 else 'R'
    if y < 1.05 and ax < ARM_GAP_X:                                         # hips and legs
        leg = sm((.95 - y) / .19)
        s = sm((x + .03) / .06) if y > .74 else float(x > 0)                # share of the R leg
        up = sm((y - .96) / .22); w = {'pelvis': (1 - leg) * (1 - up), 'spine': (1 - leg) * up}
        for side, k in (('L', 1 - s), ('R', s)):
            kn = 1 - sm((y - KNEE_Y + .06) / .12); ft = 1 - sm((y - ANKLE_Y + .015) / .04)
            w['th' + side] = leg * k * (1 - kn); w['kn' + side] = leg * k * kn * (1 - ft); w['ft' + side] = leg * k * kn * ft
        return w
    m = sm((y - 1.34) / .1); lo, hi = ARM_GAP_X - .004 - .062 * m, ARM_GAP_X + .004 + .05 * m
    arm = sm((ax - lo) / (hi - lo)); up = sm((y - .96) / .22); nk = sm((y - 1.57) / .1)
    el = 1 - sm((y - EL_Y + .05) / .1); hd = 1 - sm((y - WR_Y + .02) / .04)
    return {'pelvis': (1 - arm) * (1 - up), 'spine': (1 - arm) * up * (1 - nk), 'neck': (1 - arm) * up * nk,
            'sh' + sd: arm * (1 - el), 'el' + sd: arm * el * (1 - hd), 'hand' + sd: arm * el * hd}


def skin(ob, fn=weights):
    """fn: weight function of (x,y,z), or a bone name for a rigid part."""
    ob.vertex_groups.clear(); g = {n: ob.vertex_groups.new(name=n) for n in J}
    for v in ob.data.vertices:
        w = {fn: 1.} if isinstance(fn, str) else fn(*B(v.co))
        top = sorted(((k, b) for b, k in w.items() if k > 1e-3), reverse=True)[:4]; s = sum(k for k, _ in top)
        for k, b in top: g[b].add([v.index], k / s, 'REPLACE')
    return ob


# ---------- the shared body ----------
TORSO = [[.9, .165, .118], [1., .165, .118], [1.12, .172, .122], [1.3, .195, .134], [1.4, .208, .135], [1.46, .2, .12],
         [1.5, .165, .098], [1.53, .115, .078], [1.56, .072, .064], [1.59, .052, .054]]
PELVIS = [[.77, .03, .03], [.8, .1, .065], [.84, .165, .105], [.9, .185, .122], [1., .168, .118], [1.04, .16, .112]]
LEG = [[.06, .036, .042], [.12, .037, .043], [.2, .046, .052], [.32, .058, .066], [.4, .052, .058], [.47, .058, .062],
       [.62, .077, .082], [.8, .088, .093], [.88, .08, .088], [.98, .045, .05]]
ARM = [[.96, .024, .028], [1., .027, .03], [1.13, .041, .042], [1.2, .04, .04], [1.24, .038, .039], [1.36, .05, .052],
       [1.47, .057, .06], [1.52, .042, .045], [1.545, .02, .02]]
HEAD = [[1.632, .022, .02, .055], [1.645, .042, .042, .042], [1.67, .062, .07, .022], [1.7, .075, .09, .008], [1.75, .084, .104, 0],
        [1.79, .087, .108, -.005], [1.83, .078, .097, -.009], [1.853, .058, .072, -.011], [1.868, .025, .03, -.012]]


def frange(a, b, n): return [a + (b - a) * i / n for i in range(n + 1)]


def body(build='normal', voxel=.0065):
    k = SPEC['builds'][build]; L = k['limb']; bm = bmesh.new()
    def torso(y):
        rx, rz = prof(TORSO, y); m = sm((y - 1.2) / .25); f = k['belly'] + (k['chest'] - k['belly']) * m
        return (0, y, (1 - m) * (k['belly'] - 1) * .045, rx * f, rz * f, 2.3)
    loft(bm, [torso(y) for y in frange(.9, 1.59, 24)])
    loft(bm, [(0, y, 0, *[r * k['hip'] for r in prof(PELVIS, y)], 2.2) for y in frange(.77, 1.04, 14)])
    loft(bm, [(0, y, -.008 + .1 * (y - 1.54) * .4, .054 * k['neck'], .054 * k['neck'], 2) for y in frange(1.48, 1.73, 8)])
    loft(bm, [(0, y, prof(HEAD, y)[2], prof(HEAD, y)[0], prof(HEAD, y)[1], 2.15) for y in frange(1.632, 1.868, 26)], n=40)
    chain(bm, [(0, 1.757, .1), (0, 1.727, .113)], [.007, .0125])                       # nose
    ball(bm, (0, 1.692, .092), (.021, .009, .01))                                      # lips
    ball(bm, (0, 1.782, .092), (.052, .009, .014))                                     # brow ridge
    for s in (-1, 1):
        ball(bm, (s * .085, 1.395, .078 * k['chest']), (.088 * k['chest'], .07, .062))  # chest
        ball(bm, (s * .085 * k['hip'], .875, -.065 * k['hip']), (.085, .085, .075))    # glutes
        chain(bm, [(s * .04, 1.532, -.014), (s * .16, 1.492, -.008), (s * (SH_X - .02), 1.478, 0)], [.044, .052, .062])   # trapezius to shoulder
        chain(bm, [(s * .14, 1.44, 0), (s * (SH_X - .02), 1.452, 0)], [.07, .056])      # armpit
        ball(bm, (s * (SH_X - .008), 1.475, 0), (.066 * L, .076, .066 * L))            # shoulder cap
        loft(bm, [(s * SH_X, y, 0, *[r * L for r in prof(ARM, y)], 2) for y in frange(.955, 1.545, 24)])
        loft(bm, [(s * HIP_X * (.9 + .1 * sm((y - .4) / .4)), y, -.004 * sm((.5 - y) / .2), *[r * L for r in prof(LEG, y)], 2)
                  for y in frange(.05, .97, 32)])
        FX = s * HIP_X * .9
        foot = [[-.066, .02, .018], [-.05, .032, .034], [0, .036, .042], [.06, .042, .033], [.12, .046, .023], [.165, .04, .016], [.185, .02, .009]]
        loft(bm, [(FX + s * .006 * sm(z / .15), .012 + prof(foot, z)[1], z, *prof(foot, z), 2.4) for z in frange(-.066, .185, 18)], 'z')
        X = s * SH_X; i = -s                                                           # hand: palm faces the body
        ball(bm, (X, .922, .002), (.017, .05, .037))
        for f, (z, r, ln) in enumerate([(.029, .0095, .078), (.0095, .01, .086), (-.010, .0095, .08), (-.028, .0082, .064)]):
            y = .888; chain(bm, [(X, y, z), (X + i * .006, y - ln * .5, z * 1.05), (X + i * .024, y - ln * .93, z * 1.05)], [r, r * .95, r * .8])
        chain(bm, [(X + i * .004, .95, .024), (X + i * .012, .915, .049), (X + i * .018, .885, .056)], [.014, .0115, .0095])
    ob = remesh(union(to_object(bm, 'body', base_mat('Skin'))), voxel, 5)
    relax(ob, lambda x, y, z: sm((y - .66) / .08) * sm((1.6 - y) / .05) * (1 if abs(x) < ARM_GAP_X else sm((y - 1.33) / .08)), 24)
    return skin(ob)


# ---------- cutting parts and garments out of the body ----------
def shell(src, name, mat, planes=(), keep=lambda x, y, z: True, offset=0, smooth=0, target=3000, hem=.01, floor=None):
    """planes: [(point, normal)] add clean edges at cuts; keep(x,y,z) picks faces; offset: metres or fn(x,y,z)."""
    bm = bmesh.new(); bm.from_mesh(src.data); bm.normal_update()
    for p, nrm in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=G(*p), plane_no=G(*nrm))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(*B(f.calc_center_median()))], context='FACES')
    bm.normal_update()
    nr = {v: v.normal.copy() for v in bm.verts}
    for v in bm.verts:
        v.co += nr[v] * (offset(*B(v.co)) if callable(offset) else offset)
        if floor is not None: v.co.z = max(v.co.z, floor)
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=inner, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for g in src.vertex_groups: ob.vertex_groups.new(name=g.name)
    reduce_to(ob, target)
    if hem:                                                                 # fold the open edge inward so it has thickness
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update()
        nr = {v: v.normal.copy() for v in bm.verts}; edge = [e for e in bm.edges if e.is_boundary]
        src_of = {}
        for e in edge:
            for v in e.verts: src_of[v] = nr[v]
        new = bmesh.ops.extrude_edge_only(bm, edges=edge)['geom']
        old = list(src_of)
        for v in new:
            if isinstance(v, bmesh.types.BMVert):
                o = min(old, key=lambda q: (q.co - v.co).length_squared); v.co -= src_of[o] * hem
        bm.to_mesh(ob.data); bm.free()
    return ob


def surface(src):
    """front(x, y) -> z of the front surface at that point."""
    bm = bmesh.new(); bm.from_mesh(src.data); t = BVHTree.FromBMesh(bm); bm.free()
    return lambda x, y: B(t.ray_cast(G(x, y, 1), G(0, 0, -1))[0]).z


def join(name, obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = name; obs[0].data.name = name; return obs[0]


# ---------- rig and export ----------
def rig():
    arm = bpy.data.armatures.new('Rig'); ob = bpy.data.objects.new('Rig', arm); bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, parent, p in SPEC['bones']:                                      # all bones point up: identity rest rotation in glTF
        b = arm.edit_bones.new(n); b.head = G(*p); b.tail = b.head + Vector((0, 0, .08)); b.roll = 0
        if parent: b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob


def export(ob, path, arm):
    """One part = one .glb holding the mesh and the full rig. ob=None writes the rig alone."""
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    if ob:
        for p in ob.data.polygons: p.use_smooth = True
        ob.parent = arm; m = ob.modifiers.new('Rig', 'ARMATURE'); m.object = arm; ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_texcoords=False)
    print('PART', os.path.basename(path), tris(ob) if ob else 0, 'tris', os.path.getsize(path), 'bytes')


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
