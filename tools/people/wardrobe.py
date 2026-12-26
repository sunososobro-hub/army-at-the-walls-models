"""What people wear. Cut from the shell of the body, dropped on it (cloth.py), then hems, collars and shoes are built onto what came to rest.
A piece: dict(name, V0 [points as cut, finest], V [as hung, finest], F [quads per level], U [corner values in metres per level], n [points per level], W, chart)."""
import numpy as np, bpy, body as b, cloth as c
from scipy.spatial import ConvexHull
S = b.smooth
LV = 2                                          # how often the coarse cut is split for the simulation

class Fit:
    """one body, and the shell (MakeHuman's tights) every piece is cut from"""
    def __init__(s, X, J, rest=None):
        """X, J: the body as it stands while it is dressed, arms well away from the sides so that no cloth is trapped there; rest: joints of the pose the model is kept in"""
        s.X, s.J, s.W, s.rest = X, J, b.weights(), rest; s.T = b.quads('helper-tights')[0]; s.arm = {k: s.W[:, [b.BI[p + k] for p in ('UpperArm.', 'Forearm.', 'Grip.')]].sum(1) for k in 'LR'}; s.arms = s.arm['L'] + s.arm['R']; s.neck = J[2][1]; s.hip = J[3][1]; s.k = s.neck / 1.515
        s.N = c.normals(X, s.T); F, i, V = c.compact(s.T, X); s.solid = (V, F); s.hits = [s.solid]
    def settle(s, P, W):
        """dressed pose -> the pose the model is kept in"""
        if s.rest is None: return P
        out = P * (1 - W[:, 6:9].sum(1) - W[:, 12:15].sum(1))[:, None]
        for k in 'LR':
            q = [b.BI[n + k] for n in ('UpperArm.', 'Forearm.', 'Grip.')]; A, Z = s.J[q], s.rest[q]; R = b.between(A[1] - A[0], Z[1] - Z[0]); R2 = b.between(A[2] - A[1], Z[2] - Z[1])
            for i, r in ((0, R), (1, R2), (2, R2)): out += W[:, q[i]][:, None] * ((P - A[i]) @ r.T + Z[i])
        return out
    def beside_arms(s, P, W):
        """what flares out over the hips while the arms are away has to stay inside them when they hang"""
        J = s.rest if s.rest is not None else s.J; y = P[:, 1]; x = np.abs(P[:, 0]); q = [b.BI[n + 'R'] for n in ('Grip.', 'Forearm.', 'UpperArm.')]; most = np.interp(y, [J[i][1] for i in q], [J[i][0] for i in q]) - .060 * s.k; a = .165 * s.k; most = np.maximum(most, a + .02); f = S(1.13 * s.k, 1.0 * s.k, y) * (W[:, 6:9].sum(1) + W[:, 12:15].sum(1) < .5) * S(.60 * s.k, .72 * s.k, y); n = np.where(x > a, a + (most - a) * np.tanh((x - a) / (most - a)), x); P = P.copy(); P[:, 0] = np.sign(P[:, 0]) * (x + f * (n - x)); return P
    def along(s, P, k):
        """0 at the shoulder, 1 at the elbow, 2 at the wrist"""
        a, e, h = (s.J[b.BI[n + k]] for n in ('UpperArm.', 'Forearm.', 'Grip.')); u = ((P - a) @ (e - a)) / ((e - a) @ (e - a)); w = 1 + ((P - e) @ (h - e)) / ((h - e) @ (h - e)); return np.where(w > 1, w, np.minimum(u, 1))
    def cut(s, keep, snap):
        T = s.T; k = neat(T, keep(s.X[T].mean(1), np.stack([s.arm['L'][T].mean(1), s.arm['R'][T].mean(1)], 1))); F, i, V = c.compact(T[k], s.X); r = np.unique(c.rim(F)); V = V.copy(); V[r] = snap(V[r], i[r]); return V, F, i
    def round_waist(s, V, arm, y0):
        """no cloth goes in between or under the buttocks: sideways the body is stretched to its outline"""
        P = s.X[np.unique(s.T)]; P = P[(s.arms[np.unique(s.T)] < .4)]; out = V.copy()
        for q in np.where((V[:, 1] < y0 + .1) & (arm < .5))[0]:
            y = max(V[q, 1], s.hip - .06 * s.k); L = P[np.abs(P[:, 1] - y) < .025][:, [0, 2]]; h = ConvexHull(L); ctr = L.mean(0); d = V[q, [0, 2]] - ctr; r = np.linalg.norm(d) + 1e-9; d /= r; g = h.equations @ np.r_[ctr, 1]; t = h.equations[:, :2] @ d; R = np.min(np.where(t > 1e-9, -g / np.maximum(t, 1e-9), 9)); f = S(y0 + .1, y0, V[q, 1]); out[q, [0, 2]] = ctr + d * (r + f * (max(R, r) - r))
        return out

def neat(F, k):
    """a cut without teeth: faces with most neighbours on the other side of it change sides"""
    own = {}
    for f, t in enumerate(F):
        for j in range(4): own.setdefault(tuple(sorted((t[j], t[(j + 1) % 4]))), []).append(f)
    E = np.array([q for q in own.values() if len(q) == 2]); k = k.copy()
    for _ in range(4):
        n = np.zeros(len(F)); m = np.zeros(len(F))
        for a, z in (E.T, E.T[::-1]): np.add.at(n, a, k[z]); np.add.at(m, a, 1)
        k = np.where(m - n >= 3, False, np.where(n >= 3, True, k))
    return k
def even(P, ctr, n=3):
    """an even, symmetric line through a ragged ring of points round ctr"""
    d = P - ctr; a = np.arctan2(d[:, 0], d[:, 2]); r = np.hypot(d[:, 0], d[:, 2]); M = np.stack([np.cos(k * a) for k in range(n + 1)], 1); fit = lambda y: M @ np.linalg.lstsq(M, y, rcond=None)[0]; r, y = fit(r), fit(P[:, 1]); return np.stack([ctr[0] + r * np.sin(a), y, ctr[2] + r * np.cos(a)], 1)
def unwrap(V, F, chart):
    """flat pattern of a piece in metres, upright: seams run between faces of different charts. Low distortion, done by Blender"""
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name='uv'); ob = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    own = {}
    for f, t in enumerate(F):
        for k in range(4): own.setdefault(tuple(sorted((t[k], t[(k + 1) % 4]))), []).append(chart[f])
    for e in me.edges: q = own[tuple(sorted(e.vertices))]; e.use_seam = len(set(q)) > 1
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0); bpy.ops.object.mode_set(mode='OBJECT')
    U = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 4, 2) * [1, -1]
    for q in np.unique(chart):
        k = chart == q; u, p = U[k], V[F[k]]; du, dp = np.roll(u, -1, 1) - u, np.roll(p, -1, 1) - p; s = np.linalg.norm(dp, axis=2).sum() / np.linalg.norm(du, axis=2).sum(); g = np.linalg.lstsq(np.c_[u.reshape(-1, 2), np.repeat(np.eye(1), len(u) * 4, 0)], p[..., 1].reshape(-1), rcond=None)[0][:2]; a = np.arctan2(g[0], -g[1]); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]).T
        u = (u @ R.T) * s; e = u[..., 1].reshape(-1); y = p[..., 1].reshape(-1); u = -u if np.corrcoef(e, y)[0, 1] > 0 else u
        U[k] = u - u.reshape(-1, 2).min(0)
    return U
def whole(F, chart):
    """every chart in one piece: loose bits go to the chart next to them"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    own = {}
    for f, t in enumerate(F):
        for k in range(4): own.setdefault(tuple(sorted((t[k], t[(k + 1) % 4]))), []).append(f)
    E = np.array([q for q in own.values() if len(q) == 2]); chart = chart.copy()
    for _ in range(6):
        e = E[chart[E[:, 0]] == chart[E[:, 1]]]; lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(F), len(F))), False)[1]; n = np.bincount(lab); big = {q: n[np.unique(lab[chart == q])].max() for q in np.unique(chart)}; loose = np.array([n[l] < big[q] for l, q in zip(lab, chart)])
        if not loose.any(): break
        for a, z in np.concatenate([E, E[:, ::-1]]):
            if loose[a] and not loose[z]: chart[a] = chart[z]
    return chart
def piece(name, V, F, W, chart, hang, tint, neck=None, pin=None):
    """neck: which points are the neck line; it keeps its place while the rest hangs"""
    chart = whole(F, chart); U = unwrap(V, F, chart); FF, UU, n, ch = [F], [U], [len(V)], [chart]; m = np.zeros(len(V)) if neck is None else neck.astype(float)
    for _ in range(LV): g, F, (U,) = c.split(F, U); V = g(V); W = g(W); m = g(m); FF.append(F); UU.append(U); n.append(len(V)); ch.append(np.tile(ch[-1], 4))
    return dict(name=name, V0=V, V=hang(V, F, m), neck=m, F=FF, U=UU, n=n, W=W, chart=ch, tint=tint)

def top(fit, name, tint, hem, sleeve, wide=.014, loose=.022, neck=0., opening=None, hug=0., stiff=8, bend=.25, mass=.18, grow=.04, frames=40, chest=0., puff=.4):
    """T-shirt, shirt or jacket. hem: metres; sleeve on the 0..2 scale of Fit.along; neck: how much lower the neck hole is; opening(y): half the gap in front, for what is open"""
    J, k_, ny = fit.J, fit.k, fit.neck; mid = fit.X[np.unique(fit.T)]; crotch = mid[(np.abs(mid[:, 0]) < .006) & (mid[:, 1] < fit.hip + .06)][:, 1].min(); line = max(fit.hip - .05 * k_, crotch + .022)      # the shell is cut here, above where the legs part, and pulled down to the hem
    def keep(m, a):
        ok = (m[:, 1] > line) | (a.max(1) > .5)
        for q, k in enumerate('LR'): ok &= ~((a[:, q] > .5) & (fit.along(m, k) > sleeve))
        return ok & ((m[:, 1] < ny - .022 * k_ - (neck + .026) * S(-.03, .06, m[:, 2] - J[2][2])) | (np.abs(m[:, 0]) > .1 * k_))
    def snap(P, i):
        P = P.copy(); q = (P[:, 1] < line + .05) & (fit.arms[i] < .5); P[q, 1] = line
        for k in 'LR':
            q = (fit.arm[k][i] > .5) & (fit.along(P, k) > sleeve - .4); a, e = (J[b.BI['UpperArm.' + k]], J[b.BI['Forearm.' + k]]) if sleeve <= 1 else (J[b.BI['Forearm.' + k]], J[b.BI['Grip.' + k]]); t = ((P[q] - a) @ (e - a)) / ((e - a) @ (e - a)); P[q] += (sleeve - (sleeve > 1) - t)[:, None] * (e - a)
        return P
    V, F, i = fit.cut(keep, snap); arm = S(.25, .75, fit.arms[i]); V = fit.round_waist(V, arm, 1.2 * k_); r = c.rim(F); ring = np.unique(r); ring = ring[(V[ring, 1] > ny - .16 * k_) & (np.abs(V[ring, 0]) < .12 * k_)]
    V[ring] = even(V[ring], np.array([0, 0, J[2][2] - .015])); V = c.relax(V, F, 6, .4, np.isin(np.arange(len(V)), ring))
    N = c.normals(V, F); y = V[:, 1]; low = S(1.22 * k_, line, y) * (1 - arm); V = V + N * (wide + loose * np.maximum(low, arm * puff) + chest * S(1.1 * k_, 1.25 * k_, y) * (1 - arm) * S(.0, .06, V[:, 2]) - hug * S(1.0 * k_, line, y) * (1 - arm))[:, None]
    V[ring] = even(V[ring], np.array([0, 0, J[2][2] - .015])); q = (arm < .5) & (y < 1.02 * k_); V[q, 1] = np.interp(V[q, 1], [line, 1.02 * k_], [hem, 1.02 * k_])
    W = fit.W[i].copy(); W[:, 0] += W[:, [3, 9]].sum(1) * .08; W[:, [3, 9]] *= .92
    zc = J[0 + 1][2]; back = c.normals(V, F)[F].mean(1)[:, 2] < 0; al = fit.arms[i][F].mean(1); chart = np.where(al > .55, np.where(V[F].mean(1)[:, 0] < 0, 2, 3), back.astype(int))
    if opening is not None:
        mid = (np.abs(V[:, 0]) < 2e-3) & (V[:, 2] > zc + .02); copy = np.where(mid)[0]; new = np.arange(len(V)); new[copy] = len(V) + np.arange(len(copy)); right = V[F].mean(1)[:, 0] > 0; F = F.copy(); F[right] = new[F[right]]; V = np.concatenate([V, V[copy]]); W = np.concatenate([W, W[copy]]); side = np.where(V[:, 0] > 0, 1., -1.); side[:len(new)][copy] = -1; side[len(new):] = 1
        x = np.abs(V[:, 0]); g = opening(V[:, 1]); f = (V[:, 2] > zc) & (x < .13); V[f, 0] = (side * (g + x * (1 - g / .13)))[f]; chart = np.where((chart == 0) & (V[F].mean(1)[:, 0] > 0), 4, chart)
    for k, q in (('L', 2), ('R', 3)):                                                  # sleeves open along the inside: two charts, front and back of the arm
        chart = np.where((chart == q) & back, q + 4, chart)
    mark = np.isin(np.arange(len(V)), ring)
    if opening is not None: mark = np.concatenate([mark[:len(new)], mark[copy]])
    p = piece(name, V, F, W, chart, lambda P, G, m: c.drop(P, G, fit.hits, frames, S(.1, .9, m), grow, stiff=stiff, bend=bend, mass=mass), tint, mark); clean_hem(p); lie_on(p, fit); fit.hits.append((p['V'][:p['n'][0]], p['F'][0])); return p

def trousers(fit, name, tint, waist, end, wide=.010, leg=.080, grow=.05, stiff=15, bend=2., mass=.35, frames=40):
    """waist, end: metres above the ground; leg: radius of a straight leg"""
    J, k_ = fit.J, fit.k; line = max(end, .10 * k_)
    def keep(m, a): return (m[:, 1] < waist) & (m[:, 1] > line) & (a.max(1) < .5)
    def snap(P, i): P = P.copy(); P[:, 1] = np.where(P[:, 1] > .7 * k_, waist, line); return P
    V, F, i = fit.cut(keep, snap); V = c.relax(V, F, 8, .5); V[:, 1] = np.clip(V[:, 1], line, waist); V = V + c.normals(V, F) * wide * [1, 0, 1]
    for k, sx in (('L', -1), ('R', 1)):
        q = V[:, 0] * sx > 0; h, n, f = (J[b.BI[p + k]] for p in ('Thigh.', 'Shin.', 'Foot.')); p = V[q]; t = np.clip((h[1] - p[:, 1]) / (h[1] - f[1]), 0, 1.1); x = np.interp(t, [0, .5, 1], [h[0], n[0], f[0]]); z = np.interp(t, [0, .5, 1], [h[2] + .02, n[2] - .015, f[2] - .005]); d = np.stack([p[:, 0] - x, p[:, 2] - z], 1); r = np.linalg.norm(d, axis=1) + 1e-9
        d *= (1 + (np.maximum(r, leg) / r - 1) * S(.18, .5, t))[:, None]; p[:, 0] = x + d[:, 0]; p[:, 2] = z + d[:, 1]; p[:, 0] = np.where(p[:, 0] * sx < .004, sx * .004, p[:, 0]); V[q] = p
    y = V[:, 1]; q = y < .4 * k_; V[q, 1] = np.interp(y[q], [line, .4 * k_], [end, .4 * k_])
    W = fit.W[i]; N = c.normals(V, F)[F].mean(1); m = V[F].mean(1); chart = (N[:, 2] < 0) * 1 + (m[:, 0] > 0) * 2; pin = lambda P: S(waist - .045, waist - .015, P[:, 1])
    p = piece(name, V, F, W, chart, lambda P, G, m: c.drop(P, G, fit.hits, frames, pin(P), grow, stiff=stiff, bend=bend, mass=mass), tint); fit.under = p; fit.hits.append((p['V'][:p['n'][0]], p['F'][0])); return p

def clean_hem(p):
    """no tatters: what hangs out of the line of the lower edge goes back to it"""
    from scipy.spatial import cKDTree
    V, F, V0 = p['V'], p['F'][-1], p['V0']
    for L in loops(F):                                                                 # sleeves
        if np.ptp(V0[L][:, 0]) < .2 and p['neck'][L].mean() < .3: L = np.array(L); T = tidy(V[L], True, 30); off = np.linalg.norm(V[L] - T, axis=1) > .004; V[L[off]] = T[off]; V[L] = tidy(V[L], True, 2)
    L = np.array(min(loops(F), key=lambda L: V0[L][:, 1].mean() + (np.ptp(V0[L][:, 0]) < .15))); low = V0[L][:, 1] < V0[L][:, 1].min() + .012; whole_ = low.all()
    if not whole_:
        starts = np.where(low & ~np.roll(low, 1))[0]; runs = [int(np.argmin(np.r_[np.roll(low, -k), False])) for k in starts]; k, n = max(zip(starts, runs), key=lambda q: q[1]); L = np.roll(L, -k)[:n]                       # open in front: from one corner to the other
    T = tidy(V[L], whole_, 60); off = np.linalg.norm(V[L] - T, axis=1) > .005; V[L[off]] = T[off]; V[L] = tidy(V[L], whole_, 2); t = cKDTree(V[L][:, [0, 2]]); q = np.where(V[:, 1] < V[L][:, 1].max() + .02)[0]; d, i = t.query(V[q][:, [0, 2]]); low = V[q, 1] < V[L][i, 1] - .003; V[q[low], 1] = V[L][i[low], 1]
def lie_on(p, fit):
    """over the hips a shirt moves with the trousers under it, or they would come through at every step"""
    from scipy.spatial import cKDTree
    if not getattr(fit, 'under', None): return
    u = fit.under; d, i = cKDTree(u['V']).query(p['V'], 12); w = 1 / (d + .004); w /= w.sum(1, keepdims=True); W = (u['W'][i] * w[..., None]).sum(1); t = S(.10, .04, d[:, 0]) * S(fit.hip + .16, fit.hip + .04, p['V'][:, 1]); W = p['W'] * (1 - t)[:, None] + W * t[:, None]; X = c.relax(np.c_[W], p['F'][-1], 14); q = (t > 0)[:, None]; W = np.where(q, X, W); p['W'] = W / W.sum(1, keepdims=True)
def loops(F):
    """the borders of a mesh, each as a list of points in order"""
    D = {}; E = {tuple(e) for e in np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]).tolist()}
    for a, z in E:
        if (z, a) not in E: D[a] = z
    out = []
    while D:
        s = next(iter(D)); L = [s]; n = D.pop(s)
        while n != s and n in D: L.append(n); n = D.pop(n)
        out.append(L)
    return out
def strip(name, rows, W, tint, closed, chart_name, sharp=None):
    """a band of cloth: rows (r,c,3) from one edge to the other; W (c,15). Values in metres"""
    r, n = rows.shape[:2]
    if closed: rows = np.concatenate([rows, rows[:, :1]], 1); W = np.concatenate([W, W[:1]]); n += 1
    mid = rows[0]; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=2).mean(1))]; g = np.arange(r * n).reshape(r, n); F = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack(np.broadcast_arrays(u[None], v[:, None]), -1).reshape(-1, 2)
    return dict(name=name, V=rows.reshape(-1, 3), F=F, U=uv[F], W=np.tile(W, (r, 1)), tint=tint, chart=chart_name)
def facing(q, row, out):
    """turns the band round when the outside of its row `row` looks inwards; out: outwards, for every point of a row"""
    n = c.normals(q['V'], q['F']).reshape(-1, len(out), 3)[row]
    if (n * out).sum() < 0: q['F'] = q['F'][:, ::-1]; q['U'] = q['U'][:, ::-1]
    return q
def tidy(P, closed, times):
    for _ in range(times): Q = np.roll(P, 1, 0) + np.roll(P, -1, 0); Q = Q / 2 if closed else np.concatenate([P[:1], Q[1:-1] / 2, P[-1:]]); P = P * .5 + Q * .5
    return P
def neck_loop(p, level):
    """points of the neck line in order; closed or not"""
    m = p['neck'][:p['n'][level]]; L = np.array(max(loops(p['F'][level]), key=lambda L: m[L].sum())); q = m[L] > .99; k = np.where(np.diff(np.r_[q[-1], q].astype(int)) == 1)[0]
    if len(k): L = np.roll(L, -k[0]); q = np.roll(q, -k[0]); L = L[:np.argmin(q)] if not q.all() else L
    return L
def lips(p, level, depth=.012, thick=.0022):
    """the turned-in edge of cloth at hems and cuffs, so that it is not as thin as paper"""
    V, F, W = p['V'], p['F'][level], p['W']; N = c.normals(V[:p['n'][level]], F); out = []
    E = {}
    for t in F:
        for k in range(4): E.setdefault(t[k], set()).update((t[k - 1], t[(k + 1) % 4]))
    for L in loops(F):
        if p.get('trim') and p['neck'][L].mean() > .3 and 'crew' in p['trim']: continue                 # the ribbed neck is there
        s = set(L); P = V[L]; n = N[L]; inn = np.array([np.mean([V[j] - V[i] for j in E[i] if j not in s] or [[0, 0, 0]], 0) for i in L]); inn /= np.linalg.norm(inn, axis=1, keepdims=True) + 1e-9; out.append(strip(p['name'] + '_lip', np.stack([P, P - n * thick + -inn * .001, P - n * thick * 1.6 + inn * depth]), W[L], p['tint'], True, 'lip'))
    return out
def crew(p, level, fit, tint, high=.020):
    """ribbed neck of a T-shirt"""
    L = neck_loop(p, level); P = tidy(p['V'][L], True, 2 * level); ctr = np.array([0, 0, fit.J[2][2] - .012]); d = (P - ctr) * [1, 0, 1]; d /= np.linalg.norm(d, axis=1, keepdims=True); up = np.array([0, .72, 0]) - d * .62; up /= np.linalg.norm(up, axis=1, keepdims=True); n = np.cross(np.roll(P, -1, 0) - np.roll(P, 1, 0), up); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.sign((n * d).sum(1).mean())
    rows = [P - up * .004 + n * .0005, P + n * .0022, P + up * high * .5 + n * .0024, P + up * high + n * .0012, P + up * (high - .001) - n * .0016, P + up * high * .3 - n * .002]; return facing(strip('crew', np.array(rows if level else [rows[0], rows[2], rows[3], rows[5]]), p['W'][L], tint, True, 'crew'), 1, np.concatenate([d, d[:1]]))
def collar(p, level, fit, tint, stand=.028, fall=.052, spread=.9):
    """fold-over collar of a jacket or shirt, open in front"""
    L = neck_loop(p, level); V = p['V']
    if p['neck'][L].min() > .99 and L[0] in p['F'][level] and np.linalg.norm(V[L[0]] - V[L[-1]]) < .03: k = np.argmax(V[L][:, 2] - np.abs(V[L][:, 0]) * 3); L = np.r_[L[k:], L[:k + 1]]      # closed: it opens in front
    P = tidy(V[L], False, 3 * level); n = len(P); t = np.linspace(-1, 1, n)
    ctr = np.array([0, 0, fit.J[2][2] - .015]); d = (P - ctr) * [1, 0, 1]; d /= np.linalg.norm(d, axis=1, keepdims=True); f = (np.abs(t) ** 3)[:, None]; up = np.array([0, 1., 0]) - d * .22 * (1 - f); top = P + up * stand * (1 - .35 * f); fwd = np.array([0, 0, .012]) * f; out = d * (.030 + .010 * f) - np.array([0, 1., 0]) * fall * (.86 + .25 * f) + fwd + np.sign(t)[:, None] * [.012, 0, 0] * f * np.sign(P[-1, 0])
    rows = [P - up * .004, P + up * stand * .5 - d * .001, top, top + d * .006 + up * .002, top + d * .012 - up * .008, top + out * .62, top + out, top + out * .97 - d * .004, top + out * .5 - d * .003 + d * .0]; rows = rows if level else [rows[i] for i in (0, 2, 4, 6)]
    return facing(strip('collar', np.array(rows), p['W'][L], tint, False, 'collar'), 6 if level else 3, d)

def shoe(fit, side, tint, sole=.030, detail=1.):
    """a plain trainer round the foot. Values: along the foot, round it"""
    J = fit.J; X = fit.X; B = np.unique(b.quads('body')[0]); P = X[B][(fit.W[B][:, b.BI['Foot.' + side]] > .5) & (X[B][:, 1] < .075)]; toe, heel = P[P[:, 2].argmax()], P[P[:, 2].argmin()]; z0, z1 = heel[2] - .010, P[:, 2].max() + .014; n, m = (16, 15) if detail > .5 else (9, 9); t = .5 - .5 * np.cos(np.linspace(0, np.pi, n)) * (1 - 0) ; z = z0 + (z1 - z0) * t
    cx = np.array([np.interp(q, [0, .3, .7, 1], [P[(P[:, 2] - z0) / (z1 - z0) < .25][:, 0].mean(), P[np.abs((P[:, 2] - z0) / (z1 - z0) - .3) < .12][:, 0].mean(), P[np.abs((P[:, 2] - z0) / (z1 - z0) - .7) < .1][:, 0].mean(), P[(P[:, 2] - z0) / (z1 - z0) > .9][:, 0].mean()]) for q in t]); L = z1 - z0; w = np.interp(t, [0, .12, .35, .55, .72, .88, 1], np.array([.022, .032, .033, .040, .046, .040, .024]) * L / .285) * np.sqrt(np.clip(np.minimum(t / .06, (1 - t) / .07), .03, 1)); top = np.interp(t, [0, .08, .3, .45, .6, .8, .95, 1], [.075, .098, .105, .088, .068, .052, .040, .028]); lift = .010 * np.clip((t - .8) / .2, 0, 1) ** 2
    a = np.linspace(0, np.pi, m); ca, sa = np.cos(a), np.sin(a); up = np.array([np.stack([x + ww * np.sign(ca) * np.abs(ca) ** .75, sole - .004 + l + (h - sole) * sa ** .78, np.full(m, q)], 1) for x, ww, h, q, l in zip(cx, w, top, z, lift)]); s = -1 if side == 'L' else 1; up = up[:, ::-1] if side == 'L' else up
    # the sole goes all the way round
    k = np.r_[np.arange(n), np.arange(n)[::-1]]; edge = np.stack([np.r_[cx + w, (cx - w)[::-1]], np.zeros(2 * n), z[k]], 1); ctr = np.array([cx.mean(), 0, z.mean()]); d = edge - ctr; d /= np.linalg.norm(d, axis=1, keepdims=True); l2 = lift[k][:, None] * [0, 1, 0]; ring = lambda o, y: edge + d * o + [0, y, 0] + l2
    W = np.zeros((1, 15)); W[0, b.BI['Foot.' + side]] = 1; rows = np.array([ring(.001, sole + .001), ring(.0055, sole - .004), ring(.0060, .008), ring(.002, .0), ring(-.012, .0)]); bottom = np.stack([edge[:n] + l2[:n] - d[:n] * .012, edge[::-1][:n] + l2[::-1][:n] - d[::-1][:n] * .012])
    A = strip('shoe', up.transpose(1, 0, 2), np.repeat(W, n, 0), tint, False, 'shoe'); C = strip('sole', rows, np.repeat(W, 2 * n, 0), '#ffffff', True, 'sole'); D = strip('sole', bottom, np.repeat(W, n, 0), '#8a8a8a', False, 'lip')
    for q in (A, C, D):                                                               # outside out
        v = q['V'][q['F']]; nn = np.cross(v[:, 2] - v[:, 0], v[:, 3] - v[:, 1]); o = v.mean(1) - [cx.mean(), .03, z.mean()]
        if (nn * o).sum() < 0: q['F'] = q['F'][:, ::-1]; q['U'] = q['U'][:, ::-1]
    return [A, C, D]
