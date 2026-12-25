"""Small mesh kit for the cruise-ship set: chamfered boxes, lathes, tubes, cloth grids -> textured .glb with baked vertex AO.
Metres, y up, front faces +z, base at y = 0. Needs numpy and bpy (only for its ray caster)."""
import json, struct, numpy as np
from contextlib import contextmanager
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
V = lambda *a: np.array(a, np.float64)
def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]
# name: colour map, normal map, orm map, uv metres per tile, extra
MATS = {
 'Mahogany': dict(c='mahogany_c', n='mahogany_n', orm='mahogany_orm', m=.7), 'Brass': dict(c='brass_c', orm='brass_orm', m=.5), 'Steel': dict(c='steel_c', orm='steel_orm', m=.9),
 'Cream': dict(c='cream_c', orm='cream_orm', m=.9), 'Locker': dict(c='locker_c', orm='locker_orm', m=.9), 'RedEnamel': dict(c='enamel_red_c', orm='enamel_red_orm', m=.45),
 'Velvet': dict(c='velvet_c', r=.92, m=.6, two=1), 'Linen': dict(c='linen_c', r=.95, m=.6, two=1), 'Canvas': dict(c='canvas_c', r=.97, m=.5, two=1), 'Damask': dict(c='damask_red_c', r=.85, m=.55, two=1),
 'Gold': dict(c='canvas_c', r=.8, m=.3, col=(.78, .5, .2), two=1), 'Trunk': dict(c='trunk_c', r=.62, m=.7), 'Dark': dict(c='dark_c', r=.6, m=.5), 'Iron': dict(c='dark_c', r=.5, metal=.7, m=.5, col=(2.4, 2.2, 2.0)),
 'Tile': dict(c='tile_c', n='tile_n', orm='tile_orm', m=.6), 'Leaf': dict(c='foliage_c', r=.6, m=.4, two=1), 'Glass': dict(col=(.72, .85, .86), a=.28, r=.08), 'Lamp': dict(col=(1, .93, .78), r=.35, em=(1, .8, .5)),
 'Porcelain': dict(col=(.86, .83, .76), r=.2), 'Water': dict(col=(.93, .96, .95), a=.35, r=.05), 'Black': dict(col=(.018, .017, .016), r=.3), 'Rope': dict(c='canvas_c', r=.9, m=.12, col=(.8, .62, .4)),
 'Seascape': dict(c='seascape_c', r=.9, two=1), 'Felt': dict(c='roulette_felt_c', r=.97), 'Wheel': dict(c='roulette_wheel_c', r=.3), 'Reels': dict(c='reels_c', r=.4), 'Wood': dict(c='trunk_c', r=.8, m=.7, col=(1.25, 1.2, 1.1)),
 'Food': dict(col=(.62, .33, .12), r=.7), 'Greens': dict(col=(.2, .35, .08), r=.7), 'Wax': dict(col=(.9, .85, .7), r=.6),
}
for i, c in enumerate([(.42, .12, .13), (.80, .72, .55), (.16, .19, .24), (.62, .45, .18), (.28, .14, .25), (.45, .36, .28), (.14, .25, .22)]): MATS[f'Costume{i}'] = dict(c='linen_c', r=.93, m=.4, col=c, two=1)

# where a model is filed when its kind has sub-folders (docs/tree-rules.md: more than 20 parts in one folder = split)
PLACE = {n: d for d, names in {
 "furniture/cabin": "double_bed bed_skirt wardrobe wardrobe_clothes shower_stall bookcase",
 "furniture/dining": "buffet_table round_table kitchen_counter kitchen_cupboard bar_counter bar_shelf",
 "furniture/leisure": "folding_screen roulette_table slot_machine theatre_seat stage_curtain stage_flat costume_rack prop_trunk display_case sun_lounger lounger_towel roulette_skirt grand_piano beach_cabin ad_board",
 "furniture/service": "staff_locker laundry_cart roll_cage cargo_crates towel_cart trash_cart luggage_pile air_duct",
 "interiors/walls": "wall_cream wall_cream_rail wall_mahogany wall_crew wall_tile wall_deck shop_window_jewels shop_window_bar shop_window_clothes shop_window_perfume",
 "interiors/structure": "gallery_edge skylight pipe_rack grand_stair service_stair column",
 "interiors/deck": "swimming_pool hot_tub funnel water_slide helipad"
}.items() for n in names.split()}
PLACE_ZH = {"furniture/cabin": "家具・客房", "furniture/dining": "家具・餐廳吧台", "furniture/leisure": "家具・娛樂", "furniture/service": "家具・員工", "interiors/walls": "船艙・牆", "interiors/structure": "船艙・結構", "interiors/deck": "船艙・頂樓設備"}

class Model:
    def __init__(s, name): s.name = name; s.parts = {}; s.M = [(np.eye(3), np.zeros(3))]; s.node = 'body'; s.pivot = {'body': np.zeros(3)}; s.rng = np.random.default_rng(sum(map(ord, name)))
    @contextmanager
    def at(s, x=0, y=0, z=0, r=None):
        R, t = s.M[-1]; s.M.append((R @ (np.eye(3) if r is None else r), t + R @ V(x, y, z)))
        try: yield
        finally: s.M.pop()
    @contextmanager
    def part(s, name, pivot):
        """a separate node the game can move; its origin is `pivot`"""
        o = s.node; s.node = name; s.pivot[name] = V(*pivot)
        try: yield
        finally: s.node = o
    def tris(s, mat, P, UV, ang=40):
        R, t = s.M[-1]; s.parts.setdefault(s.node, {}).setdefault(mat, []).append((np.asarray(P, float) @ R.T + t, np.asarray(UV, float), ang))
    def quads(s, mat, P, UV, ang=40): P, UV = np.asarray(P, float), np.asarray(UV, float); s.tris(mat, np.concatenate([P[:, [0, 1, 2]], P[:, [0, 2, 3]]]), np.concatenate([UV[:, [0, 1, 2]], UV[:, [0, 2, 3]]]), ang)
    def box(s, mat, x, y, z, w, h, d, ch=.006, grain=None):
        """centre and size; edges chamfered; wood grain runs along the longest side unless told otherwise"""
        S = V(w, h, d) / 2; ch = min(ch, min(S) * .45); I = S - ch; g = int(np.argmax(S)) if grain is None else 'xyz'.index(grain); m = MATS[mat].get('m', 1); off = s.rng.random(2); Q, U, T, UT = [], [], [], []
        def uv(p, ax): p = np.array(p); a = [k for k in range(3) if k != ax]; v = g if g != ax else a[1]; u = [k for k in a if k != v][0]; return np.stack([p[:, u] / m + off[0], p[:, v] / m + off[1]], 1)
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for sg in (1, -1):
                p = []
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): v = np.zeros(3); v[a] = sg * S[a]; v[b] = i * I[b]; v[c] = j * I[c]; p.append(v)
                if sg < 0: p.reverse()
                Q.append(p); U.append(uv(p, a))
                for sb in (1, -1):   # edges shared by a and b
                    p = []
                    for k, (ea, j) in enumerate(((0, -1), (1, -1), (1, 1), (0, 1))): v = np.zeros(3); v[a] = sg * (S[a] if ea == 0 else I[a]); v[b] = sb * (I[b] if ea == 0 else S[b]); v[c] = j * I[c]; p.append(v)
                    if sg * sb < 0: p.reverse()
                    Q.append(p); U.append(uv(p, a))
        for i in (1, -1):
            for j in (1, -1):
                for k in (1, -1): p = [V(i * S[0], j * I[1], k * I[2]), V(i * I[0], j * S[1], k * I[2]), V(i * I[0], j * I[1], k * S[2])]; p = p if i * j * k > 0 else p[::-1]; T.append(p); UT.append(uv(p, 2))
        with s.at(x, y, z): s.quads(mat, Q, U, 50); s.tris(mat, T, UT, 50)
    def grid(s, mat, P, close=False, uv=None, ang=60, flip=False):
        """P[row][col] surface; faces the side where rows go up and columns go right"""
        P = np.asarray(P, float)
        if close: P = np.concatenate([P, P[:, :1]], 1)
        if uv is None: m = MATS[mat].get('m', 1); du = np.linalg.norm(np.diff(P, axis=1), axis=2).max(0); dv = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1); u = np.r_[0, np.cumsum(du)] / m; v = np.r_[0, np.cumsum(dv)] / m; uv = np.dstack(np.meshgrid(u, v))
        f = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, A.shape[2]); a, b = f(P), f(uv)
        if flip: a, b = a[:, ::-1], b[:, ::-1]
        s.quads(mat, a, b, ang)
    def lathe(s, mat, prof, seg=24, x=0, y=0, z=0, r=None, ang=40, sx=1, sz=1):
        """profile [(radius, height)...] from bottom to top, turned round y"""
        a = np.arange(seg) / seg * 2 * np.pi; prof = np.array(prof, float); P = np.stack([np.stack([q[0] * np.sin(a) * sx, np.full(seg, q[1]), q[0] * np.cos(a) * sz], 1) for q in prof])
        with s.at(x, y, z, r): s.grid(mat, P, True, ang=ang)
    def cyl(s, mat, x, y, z, r, h, seg=16, axis='y', ch=.003):
        R = {'y': None, 'x': rot('z', -90), 'z': rot('x', 90)}[axis]; ch = min(ch, r * .3, h * .3); s.lathe(mat, [(0, -h / 2), (r - ch, -h / 2), (r, -h / 2 + ch), (r, h / 2 - ch), (r - ch, h / 2), (0, h / 2)], seg, x, y, z, R)
    def ball(s, mat, x, y, z, r, seg=14, sy=1): t = np.linspace(-np.pi / 2, np.pi / 2, seg // 2 + 1); s.lathe(mat, [(r * max(np.cos(q), 0), r * np.sin(q) * sy) for q in t], seg, x, y, z, ang=80)
    def tube(s, mat, pts, r, seg=8, closed=False):
        p = np.array(pts, float); n = len(p); t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t[0], V(0, 1, 0) if abs(t[0][1]) < .9 else V(1, 0, 0)); u /= np.linalg.norm(u); a = np.arange(seg) / seg * 2 * np.pi; rows = []; rr = np.broadcast_to(r, n)
        for i in range(n): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); rows.append(p[i] + rr[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        if closed: rows.append(rows[0])
        else: rows = [np.repeat(p[:1], seg, 0)] + rows + [np.repeat(p[-1:], seg, 0)]
        s.grid(mat, rows, True, ang=50)
    def torus(s, mat, x, y, z, R, r, seg=32, k=10, axis='z'): a = np.arange(seg) / seg * 2 * np.pi; c, q = R * np.cos(a), R * np.sin(a); o = np.zeros(seg); s.tube(mat, np.stack({'z': [c + x, q + y, o + z], 'y': [c + x, o + y, q + z], 'x': [o + x, c + y, q + z]}[axis], 1), r, k, True)
    def panel(s, mat, x, y, z, w, h, d=.012, rail=.02, inset=None, face=1):
        """raised frame moulding around a flat field, facing +z (face=1) or -z"""
        if inset: s.box(inset, x, y, z - face * .001, w - rail, h - rail, .004, .001, 'y')
        for sx in (-1, 1): s.box(mat, x + sx * (w - rail) / 2, y, z, rail, h, d, .005)
        for sy in (-1, 1): s.box(mat, x, y + sy * (h - rail) / 2, z, w - rail * 2 + .004, rail, d, .005)

    def bake(s, rays=40, reach=.7, floor=True, strength=.8):
        allP = np.concatenate([p for n in s.parts.values() for L in n.values() for p, _, _ in L]); vs = allP.reshape(-1, 3); fs = np.arange(len(vs)).reshape(-1, 3)
        if floor: e = 6; vs = np.concatenate([vs, [[-e, -.002, -e], [-e, -.002, e], [e, -.002, e], [e, -.002, -e]]]); fs = np.concatenate([fs, [[len(vs) - 4, len(vs) - 3, len(vs) - 2], [len(vs) - 4, len(vs) - 2, len(vs) - 1]]])
        bvh = BVHTree.FromPolygons(vs.tolist(), fs.tolist()); i = np.arange(rays) + .5; ph = np.pi * (1 + 5 ** .5) * i; z = np.sqrt(1 - i / rays); r = np.sqrt(i / rays); D = np.stack([r * np.cos(ph), r * np.sin(ph), z], 1); out = {}
        for nn, mats in s.parts.items():
            for mat, L in mats.items():
                P = np.concatenate([a for a, _, _ in L]); UV = np.concatenate([b for _, b, _ in L]); ang = np.concatenate([np.full(len(a), g) for a, _, g in L]); fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-10; P, UV, fn, ar, ang = P[ok], UV[ok], fn[ok], ar[ok], ang[ok]; un = fn / ar[:, None]
                key = np.unique(np.round(P.reshape(-1, 3), 5), axis=0, return_inverse=True)[1].ravel(); order = np.argsort(key, kind='stable'); cuts = np.flatnonzero(np.diff(key[order])) + 1; N = np.zeros((len(P) * 3, 3)); cosA = np.cos(np.radians(ang))
                for grp in np.split(order, cuts):
                    f = grp // 3; d = un[f] @ un[f].T; w = (d >= cosA[f][:, None]) * ar[f][None]; q = w @ un[f]; N[grp] = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
                C = np.concatenate([P.reshape(-1, 3), N, UV.reshape(-1, 2)], 1).astype(np.float32); U, idx = np.unique(np.round(C, 5), axis=0, return_inverse=True); ao = np.ones(len(U)); ix = idx.ravel(); ctr = np.repeat(P.mean(1), 3, 0); acc = np.zeros((len(U), 3)); np.add.at(acc, ix, ctr); acc /= np.bincount(ix, minlength=len(U))[:, None]   # sample a little inside the face: a corner by a moulding must not darken a whole panel
                if not (MATS[mat].get('a') or MATS[mat].get('em')):
                    for k, (p, n) in enumerate(zip(U[:, :3], U[:, 3:6])):
                        a = np.cross(n, V(0, 1, 0) if abs(n[1]) < .9 else V(1, 0, 0)); a /= np.linalg.norm(a) + 1e-9; dirs = D @ np.stack([a, np.cross(n, a), n]); q = acc[k] - p; q -= n * (q @ n); l = np.linalg.norm(q); o = Vector((p + n * .004 + q * min(.45, .09 / max(l, 1e-6))).tolist()); h = 0
                        for dd in dirs:
                            t = bvh.ray_cast(o, Vector(dd.tolist()), reach)[3]
                            if t is not None: h += (1 - t / reach) ** .6
                        ao[k] = 1 - strength * h / rays
                out.setdefault(nn, {})[mat] = (U, idx.ravel(), np.clip(ao, .12, 1) ** 1.25)
        return out
    def save(s, path, tex='../tex/', **kw):
        B = bytearray(); J = dict(asset=dict(version='2.0', generator='meshmoor tools/cruise'), scene=0, scenes=[dict(name=s.name, nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[]); ti, mi = {}, {}
        def acc(a, ct, ty, target, norm=False, mm=False):
            while len(B) % 4: B.append(0)
            J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=target)); B.extend(a.tobytes()); q = dict(bufferView=len(J['bufferViews']) - 1, componentType=ct, count=len(a), type=ty)
            if norm: q['normalized'] = True
            if mm: q['min'], q['max'] = a.min(0).tolist(), a.max(0).tolist()
            J['accessors'].append(q); return len(J['accessors']) - 1
        def T(n):
            if n not in ti: J.setdefault('images', []).append(dict(uri=f'{tex}{n}.jpg')); J.setdefault('textures', []).append(dict(source=len(J['images']) - 1, sampler=0)); J['samplers'] = [dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]; ti[n] = len(J['textures']) - 1
            return dict(index=ti[n])
        def mat(n):
            if n not in mi:
                d = MATS[n]; col = np.array(d.get('col', (1, 1, 1)), float); p = dict(baseColorFactor=[*np.clip(col, 0, 1).tolist(), d.get('a', 1)], metallicFactor=d.get('metal', 0) if 'orm' not in d else 1, roughnessFactor=d.get('r', 1)); q = dict(name=n, pbrMetallicRoughness=p)
                if 'c' in d: p['baseColorTexture'] = T(d['c'])
                if 'orm' in d: p['metallicRoughnessTexture'] = T(d['orm'])
                if 'n' in d: q['normalTexture'] = T(d['n'])
                if 'a' in d: q['alphaMode'] = 'BLEND'; q['doubleSided'] = True
                if 'em' in d: q['emissiveFactor'] = list(d['em'])
                if 'et' in d: q['emissiveTexture'] = T(d['et'])
                if d.get('two'): q['doubleSided'] = True
                J['materials'].append(q); mi[n] = len(J['materials']) - 1
            return mi[n]
        tri = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
        for nn, mats in s.bake(**kw).items():
            prim = []; o = s.pivot[nn]
            for m, (U, idx, ao) in mats.items():
                lo, hi = np.minimum(lo, U[:, :3].min(0)), np.maximum(hi, U[:, :3].max(0)); tri += len(idx) // 3; c = np.repeat((ao * 255).astype(np.uint8)[:, None], 4, 1); c[:, 3] = 255
                prim.append(dict(attributes=dict(POSITION=acc((U[:, :3] - o).astype(np.float32), 5126, 'VEC3', 34962, mm=True), NORMAL=acc(U[:, 3:6].astype(np.float32), 5126, 'VEC3', 34962), TEXCOORD_0=acc(np.stack([U[:, 6], 1 - U[:, 7]], 1).astype(np.float32), 5126, 'VEC2', 34962), COLOR_0=acc(c, 5121, 'VEC4', 34962, True)), indices=acc(idx.astype(np.uint16) if len(U) < 65535 else idx.astype(np.uint32), 5123 if len(U) < 65535 else 5125, 'SCALAR', 34963), material=mat(m)))
            J['meshes'].append(dict(name=nn, primitives=prim)); J['scenes'][0]['nodes'].append(len(J['nodes'])); J['nodes'].append(dict(name=nn, mesh=len(J['meshes']) - 1, translation=o.tolist()))
        while len(B) % 4: B.append(0)
        J['buffers'] = [dict(byteLength=len(B))]; j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
        open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B)); return tri, np.round(hi - lo, 2).tolist()
