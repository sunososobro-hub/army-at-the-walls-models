"""Clothes that hang and crease by themselves: a piece is cut out of the tight-fitting shell of the body, made wider, and dropped on the body with
Blender's cloth (pip install bpy). Meshes are split level by level, so the points of the coarse mesh are the first points of the fine one: the
coarse one is what the game draws, the fine one is where the creases in its normal picture come from."""
import os, pickle, hashlib, functools, numpy as np, bpy

def split(F, *C):
    """one level finer: F quads; C lists of corner values (n,4,k). -> weights of new points (a,b,c,d), new quads, new corner values"""
    n = F.max() + 1; E = np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]); key = np.sort(E, 1); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.reshape(4, -1).T; m = len(F); mid = n + inv; cen = n + len(u) + np.arange(m)
    G = np.concatenate([np.stack([F[:, k], mid[:, k], cen, mid[:, k - 1]], 1) for k in range(4)]); out = []
    for c in C: e = [(c[:, k] + c[:, (k + 1) % 4]) / 2 for k in range(4)]; o = c.mean(1); out.append(np.concatenate([np.stack([c[:, k], e[k], o, e[k - 1]], 1) for k in range(4)]))
    grow = lambda V: np.concatenate([V, (V[u[:, 0]] + V[u[:, 1]]) / 2, V[F].mean(1)]); return grow, G, out
def edges_of(F): E = np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]); E = E[E[:, 0] != E[:, 1]]; return np.sort(E, 1)
def rim(F):
    u, c = np.unique(edges_of(F), axis=0, return_counts=True); return u[c == 1]
def relax(V, F, times, k=.5, hold=None):
    """evens the points out; borders only along themselves"""
    E = np.unique(edges_of(F), axis=0); B = rim(F); isb = np.zeros(len(V), bool); isb[B] = True; keep = np.ones(len(V)) if hold is None else 1 - hold; e = E[~(isb[E[:, 0]] | isb[E[:, 1]]) | ~(isb[E[:, 0]] & isb[E[:, 1]])]
    for _ in range(times):
        S, n = np.zeros_like(V, float), np.zeros(len(V))
        for a, b in ((0, 1), (1, 0)): np.add.at(S, e[:, a], V[e[:, b]]); np.add.at(n, e[:, a], 1)
        S[isb] = 0; n[isb] = 0
        for a, b in ((0, 1), (1, 0)): np.add.at(S, B[:, a], V[B[:, b]]); np.add.at(n, B[:, a], 1)
        V = V + (S / np.maximum(n, 1)[:, None] - V) * (k * keep * (n > 0))[:, None]
    return V
def normals(V, F):
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F; n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, T[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def compact(F, *V): i, inv = np.unique(F, return_inverse=True); return (inv.reshape(F.shape), i) + tuple(v[i] for v in V)

def kept(f):
    """with PEOPLE_CACHE=<folder> the same cloth is not dropped twice"""
    @functools.wraps(f)
    def g(*a, **k):
        d = os.environ.get('PEOPLE_CACHE')
        if not d: return f(*a, **k)
        p = os.path.join(d, hashlib.sha1(pickle.dumps((a, sorted(k.items())))).hexdigest() + '.npy')
        if not os.path.exists(p): os.makedirs(d, exist_ok=True); np.save(p, f(*a, **k))
        return np.load(p)
    return g
@kept
def drop(V, F, solids, frames=40, pin=None, grow=.05, stiff=12., bend=.6, mass=.25, gap=.004, quality=7, pressure=0., self_hit=False, rest=None, gravity=1., friction=12):
    """V, F: the cloth; solids: [(V, F)] it may not go through; pin 0..1 per point; grow: how much wider than cut. -> the points where it came to rest"""
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; col = S.collection
    def put(name, V, F):
        F = [list(dict.fromkeys(f)) for f in F.tolist()]; me = bpy.data.meshes.new(name); me.from_pydata((V * [1, 1, 1])[:, [0, 2, 1]].tolist() and np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], F); ob = bpy.data.objects.new(name, me); col.objects.link(ob); return ob
    for i, (v, f) in enumerate(solids):
        o = put(f'solid{i}', v, f); c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = gap; o.collision.thickness_inner = .02; o.collision.cloth_friction = friction; o.collision.damping = .2
    o = put('cloth', V, F)
    if pin is not None:
        g = o.vertex_groups.new(name='pin')
        for w in np.unique(np.round(pin, 2)):
            if w > 0: g.add(np.where(np.round(pin, 2) == w)[0].tolist(), float(w), 'REPLACE')
    if rest is not None:
        o.shape_key_add(name='Basis'); k = o.shape_key_add(name='rest'); k.data.foreach_set('co', np.stack([rest[:, 0], -rest[:, 2], rest[:, 1]], 1).reshape(-1)); k.value = 0
    m = o.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = quality; c.mass = mass; c.tension_stiffness = c.compression_stiffness = stiff; c.shear_stiffness = stiff * .4; c.bending_stiffness = bend; c.tension_damping = c.compression_damping = 6; c.shear_damping = 6; c.bending_damping = .5; c.air_damping = 2; c.shrink_min = -grow; c.effector_weights.gravity = gravity
    if rest is not None: c.rest_shape_key = o.data.shape_keys.key_blocks['rest']
    if pin is not None: c.vertex_group_mass = 'pin'; c.pin_stiffness = 2
    if pressure: c.use_pressure = True; c.uniform_pressure_force = pressure
    h = m.collision_settings; h.collision_quality = 4; h.distance_min = gap; h.use_self_collision = self_hit; h.self_distance_min = gap * .7
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; S.frame_start = 1; S.frame_end = frames
    for f in range(1, frames + 1): S.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.zeros(len(e.vertices) * 3); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3); return np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1)
