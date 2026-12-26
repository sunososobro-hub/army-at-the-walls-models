"""One person -> one GLB: three meshes (near, middle, far), 15 bones, one set of pictures (colour with holes for hair, normals, occlusion/roughness).
  MH_DATA=<makehuman/data> python3 person.py <name in people.py | all> <out folder> [size of the pictures]
Needs numpy scipy opencv numba trimesh embreex bpy pillow. Takes two to six minutes a person."""
import sys, os, json, struct, io, numpy as np, trimesh, cv2
from PIL import Image
from scipy.spatial import cKDTree
import body as b, cloth as c, wardrobe as w, skin, hair, paint, ink
from ink import lin, hexc
TRI = lambda F: (lambda T: T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])])(np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]))
def tri(F, *C):
    """quads and their corner values as triangles"""
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); return (T[k],) + tuple(np.concatenate([x[:, [0, 1, 2]], x[:, [0, 2, 3]]])[k] for x in C)

def pack(boxes, S, blocked):
    """skyline: boxes [(w,h)] tallest first -> places, or None when they do not fit"""
    sky = [[0, 0, S]]
    for (x0, y0, x1, y1) in blocked:
        new = []
        for x, y, n in sky:
            if x < x0: new.append([x, y, min(x + n, x0) - x])
            if min(x + n, x1) > max(x, x0): new.append([max(x, x0), max(y, y1), min(x + n, x1) - max(x, x0)])
            if x + n > x1: new.append([max(x, x1), y, x + n - max(x, x1)])
        sky = new
    out = {}
    for i in sorted(range(len(boxes)), key=lambda i: -boxes[i][1]):
        bw, bh = boxes[i]; best = None
        for k, (x, _, _) in enumerate(sky):
            if x + bw > S: break
            y = max(q[1] for q in sky if q[0] < x + bw and q[0] + q[2] > x)
            if y + bh <= S and (best is None or y < best[1]): best = (x, y)
        if best is None: return None
        x, y = best; out[i] = best; new = []
        for a in sky:
            if a[0] < x: new.append([a[0], a[1], min(a[2], x - a[0])])
            if a[0] + a[2] > x + bw: s = max(a[0], x + bw); new.append([s, a[1], a[0] + a[2] - s])
        new.append([x, y + bh, bw]); sky = sorted(new)
    return out

class Rays:
    def __init__(s, V, T): s.m = trimesh.Trimesh(V, T, process=False); s.r = trimesh.ray.ray_pyembree.RayMeshIntersector(s.m)
    def first(s, O, D):
        i = s.r.intersects_first(O, D); t = np.full(len(O), np.inf); k = i >= 0; n = s.m.face_normals[i[k]]; p = s.m.triangles[i[k], 0]; t[k] = ((p - O[k]) * n).sum(1) / ((D[k] * n).sum(1) + 1e-12); return np.abs(t)
def around(N, dirs): a = np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]); T = np.cross(a, N); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; B = np.cross(N, T); return T[:, None] * dirs[None, :, 0:1] + B[:, None] * dirs[None, :, 1:2] + N[:, None] * dirs[None, :, 2:3]
def dome(n, seed=1): r = np.random.default_rng(seed); a = np.arange(n) * 2.39996; z = np.sqrt(1 - (np.arange(n) + .5) / n); q = np.sqrt(1 - z * z); return np.stack([q * np.cos(a), q * np.sin(a), z], 1)
def occlusion(rays, P, N, far=.22, n=48, off=.0015):
    D = around(N, dome(n)); out = np.zeros(len(P))
    for i in range(0, len(P), 20000): d = D[i:i + 20000]; m = len(d); t = rays.first(np.repeat(P[i:i + m] + N[i:i + m] * off, n, 0), d.reshape(-1, 3)).reshape(m, n); out[i:i + m] = np.minimum(t / far, 1).mean(1)
    return out

def build(o, out, S=2048):
    """o: the description, see people.py"""
    log = lambda *a: print(o['name'], *a, flush=True); sex = o['sex']; k_ = o['height'] / 1.75
    B = b.shape(sex, o['height'], o.get('muscle', .5), o.get('weight', .5), o.get('age', 0.), o.get('face', {})); X, J = b.stand(B); Xd, Jd = b.stand(B, arm_out=np.radians(34)); fit = w.Fit(Xd, Jd, J); W = b.weights(); w.LV = o.get('split', 2)
    # ---- clothes
    P = {}
    o['wear_tints'] = {}
    for name, make in o['wear'].items(): P[name] = make(fit, name); o['wear_tints'][name] = P[name]['tint']; P[name]['V'] = fit.beside_arms(fit.settle(P[name]['V'], P[name]['W']), P[name]['W']); P[name]['V0s'] = fit.settle(P[name]['V0'], P[name]['W']); log(name)
    fit2 = w.Fit(X, J); shoes = {k: [w.shoe(fit2, k, '#ffffff', detail=d) for d in (1, .3)] for k in 'LR'}
    # ---- parts for each of the two finest levels: dict(V, T, U corner values in chart units, chart, W, tint, N)
    lv = w.LV; FL = [lv - 1, max(0, lv - 2)]; parts = [[], []]; charts = {}
    def put(l, name, V, F, U, chart, Wv, tint, N=None, shade=None, keep=False):
        T, Uc = tri(F, U); N = c.normals(V, T) if N is None else N; parts[l].append(dict(name=name, V=V, T=T, U=Uc, chart=chart, W=Wv, tint=np.broadcast_to(lin(hexc(tint)), (len(V), 3)) * (np.ones(len(V)) if shade is None else shade)[:, None], N=N, keep=keep))
        if chart not in charts: charts[chart] = [0, 0]
        charts[chart] = np.maximum(charts[chart], Uc.reshape(-1, 2).max(0)).tolist()
    ey_ = [X[np.unique(b.quads(f'helper-{s}-eye')[0])] for s in 'lr']; EC = [e.mean(0) for e in ey_]; ER = np.linalg.norm(ey_[0] - EC[0], axis=1).max(); ey = EC[0][1]; ny = J[2][1]; BT, BU = b.quads('body'); VT = b.base()[1]
    # head: everything above the collar, without the inside of the mouth
    mouth = (X[BT][:, :, 1].min(1) > ny - .05) & (VT[BU][:, :, 0].min(1) > .755) & (VT[BU][:, :, 1].max(1) < .14); arm = W[:, 6:9].sum(1) + W[:, 12:15].sum(1); hd = (X[BT][:, :, 1].min(1) > ny - .175 * k_) & (arm[BT].max(1) < .3) & (np.abs(X[BT][:, :, 0]).max(1) < .135 * k_) & ~mouth; HF, hi, HV = c.compact(BT[hd], X); y0, y1 = ny - .18 * k_, HV[:, 1].max() + .004; skin.face.y0, skin.face.y1 = y0, y1; hu = skin.head_uv(HV, y0, y1)[HF]; u = hu[..., 0]; far = np.ptp(u, axis=1) > .5; u[far] = np.where(u[far] < .5, u[far] + 1, u[far]); hu[..., 0] = np.clip(u, 0, 1)
    HN = c.normals(X, np.concatenate([BT[~mouth][:, [0, 1, 2]], BT[~mouth][:, [0, 2, 3]]])); put(0, 'head', HV, HF, hu, 'head', W[hi], '#ffffff', HN[hi], keep=True); charts['head'] = [1, 1]; HL, eyes = (hi, HF), (EC[0], EC[1], ER)
    for s, e in zip('lr', EC):
        F, i, V = c.compact(b.quads(f'helper-{s}-eye')[0], X); F = F[V[F][:, :, 2].min(1) > e[2] + ER * .1]; n = V - (e - [0, 0, .004]); n /= np.linalg.norm(n, axis=1, keepdims=True); put(0, 'eye', V, F, (.5 + (V - e)[:, :2] * [1, -1] / (ER * 2.05))[F], 'eye', W[i] * 0 + np.eye(15)[2], '#ffffff', n, np.clip(1.02 - .5 * ink.sm(e[1] + ER * .10, e[1] + ER * .55, V[:, 1]), 0, 1), keep=True)
    charts['eye'] = [1, 1]; ladies = sex == 'female'
    for s in 'lr':
        for q in ('2',) if ladies else ():
            F, i, V = c.compact(b.quads(f'helper-{s}-eyelashes-{q}')[0], X); d = np.linalg.norm(V - EC['lr'.index(s)], axis=1); t = np.clip((d - d.min()) / np.ptp(d), 0, 1); a = np.arctan2(V[:, 0] - EC['lr'.index(s)][0], V[:, 2] - EC['lr'.index(s)][2]); n = V - EC['lr'.index(s)]; n /= np.linalg.norm(n, axis=1, keepdims=True); V = V - n * (.35 if not ladies else .1) * (t * .006)[:, None]; put(0, 'lash', V, F, np.stack([np.clip((a - a.min()) / np.ptp(a), 0, 1), t], 1)[F], 'lash', W[i] * 0 + np.eye(15)[2], '#ffffff', n, keep=True)
    charts['lash'] = [1, 1]
    # arms and hands
    sleeve = o['sleeve']; limb = (arm[BT].min(1) > .5) & (np.maximum(fit2.along(X[BT].mean(1), 'L'), fit2.along(X[BT].mean(1), 'R')) > sleeve - .22); VTq = VT[BU].copy()
    is_hand = VTq[..., 1].max(1) < .22
    for l_, (tag, sel) in enumerate((('hand', limb & is_hand), ('arm', limb & ~is_hand))):
        if not sel.any(): continue
        q = sel & (X[BT][:, :, 0].mean(1) < 0); U = VTq[q].copy(); U[..., 1] = -U[..., 1]; lo = U.reshape(-1, 2).min(0); e = np.linalg.norm(np.roll(X[BT[q]], -1, 1) - X[BT[q]], axis=2).sum() / np.linalg.norm(np.roll(U, -1, 1) - U, axis=2).sum(); U = (U - lo) * e
        for f_, u_ in ((BT[q], U), (b.mirror()[BT[q]][:, ::-1], U[:, ::-1])): F, i, V = c.compact(f_, X); put(0, tag, V, F, u_, tag, W[i], '#ffffff', HN[i], keep=True)      # one picture serves both sides
    # clothes and what is built onto them
    for name, p in P.items():
        for l, f in enumerate(FL):
            n = p['n'][f]; V = p['V'][:n]; NN = c.normals(p['V'], p['F'][-1])[:n] if f == lv - 1 else c.normals(V, p['F'][f])
            for q in np.unique(p['chart'][f]): m = p['chart'][f] == q; F, i, V_, N_, W_ = c.compact(p['F'][f][m], V, NN, p['W'][:n]); put(l, name, V_, F, p['U'][f][m], f'{name}{q}', W_, p['tint'], N_)
            if l == 0 or o.get('lips1'):
                for s in w.lips(p, f): put(l, name + '_lip', s['V'], s['F'], s['U'], 'lip', s['W'], p['tint'], shade=np.full(len(s['V']), .8))
            for kind, args in p.get('trim', {}).items(): s = getattr(w, kind)(p, f, fit2, p['tint'], **args) if kind != 'crew' else w.crew(p, f, fit2, p['tint'], **args); put(l, name + '_' + kind, s['V'], s['F'], s['U'], s['chart'], s['W'], p['tint'])
    for k in 'LR':
        for l in (0, 1):
            for s in shoes[k][l]: put(l, s['name'], s['V'], s['F'], s['U'], s['chart'], s['W'], o['shoes'] if s['name'] == 'shoe' else '#ffffff' if s['chart'] == 'sole' else '#777777')
    # worn by some, some of the time: meshes of their own
    extra = []
    if o.get('extras'):
        mc = X[np.maximum(b.touched('mouth/mouth-lowerlip-volume-incr', len(X)), b.touched('mouth/mouth-upperlip-volume-incr', len(X))) > .6].mean(0); HR = Rays(HV, tri(HF)[0]); nu, nv = 15, 9; low, lid = mc[1] - .046 * k_, ey - .021 * k_; ax = mc[2] - .085 * k_; th = np.linspace(-1.12, 1.12, nu); G = np.zeros((nv, nu)); Yv = np.array([[(lid - .018 * k_ * min(abs(a) / .5, 1) ** 1.5) * (1 - t) + (low + .030 * k_ * (abs(a) / 1.12) ** 1.6) * t for a in th] for t in np.linspace(0, 1, nv)])
        for j_, a in enumerate(th): d = np.array([np.sin(a), 0, np.cos(a)]); G[:, j_] = .5 - HR.first(np.stack([0 * Yv[:, j_] + d[0] * .5, Yv[:, j_], ax + 0 * Yv[:, j_] + d[2] * .5], 1), np.tile(-d, (nv, 1)))
        from scipy.ndimage import maximum_filter, gaussian_filter
        G = np.where(np.isfinite(G), G, np.nanmedian(np.where(np.isfinite(G), G, np.nan))); E_ = np.maximum(gaussian_filter(maximum_filter(G, 3), (1.2, .9), mode='nearest'), G) + .0045; V = np.stack([np.sin(th) * E_, Yv, ax + np.cos(th) * E_], -1); s_ = w.strip('mask', V, np.tile(np.eye(15)[2], (nu, 1)), '#ffffff', False, 'mask'); s_ = w.facing(s_, 4, np.stack([np.sin(th), 0 * th, np.cos(th)], 1)); extra.append(0); put(0, 'mask', s_['V'], s_['F'], s_['U'], 'mask', s_['W'], '#ffffff', keep=True); V = V.reshape(-1, 3)
        for sx in (-1, 1):                                                           # loops round the ears
            e = X[b.ears()]; e = e[e[:, 0] * sx > 0]; m_ = V.reshape(nv, nu, 3)[1, -1 if sx > 0 else 0]; back = np.array([sx * (np.abs(e[:, 0]).min() + .004), e[:, 1].max() - .006, e[:, 2].min() + .006]); t = np.linspace(0, 1, 9)[:, None]; P1 = m_ * (1 - t) + back * t + [sx * .006, 0, 0] * np.sin(np.pi * t); rows = np.stack([P1, P1 - [0, .0028, 0]]); s_ = w.strip('mask', rows, np.tile(np.eye(15)[2], (9, 1)), '#ffffff', False, 'mask'); put(0, 'mask', s_['V'], s_['F'], s_['U'] * .2 + [.01, .001], 'mask', s_['W'], '#ffffff', keep=True)
        if sleeve < 1.2:                                                               # long sleeves under the short ones
            q = (arm[BT].min(1) > .5) & (np.minimum(fit2.along(X[BT].mean(1), 'L'), 9) > sleeve - .35) & (X[BT][:, :, 0].mean(1) < 0) & (fit2.along(X[BT].mean(1), 'L') < 1.97); F, i, V = c.compact(BT[q], X); V = c.relax(V, F, 6, .5); n = c.normals(V, F); al = fit2.along(V, 'L'); r = np.random.default_rng(o.get('seed', 1)); crease = sum(np.sin(al * q_ + V[:, 2] * 40 * r.normal() + r.uniform(0, 6)) for q_ in (17, 29, 43)) / 3; V = V + n * (.010 + .0035 * crease * ink.sm(sleeve - .3, 1., al) - .003 * ink.sm(1.75, 1.95, al))[:, None]; a = np.arctan2(V[:, 2] - np.interp(al, [0, 1, 2], [J[6][2], J[7][2], J[8][2]]), -(V[:, 0] - np.interp(al, [0, 1, 2], [J[6][0], J[7][0], J[8][0]]))); u = np.stack([(a + np.pi) * .045, al * .26], 1)[F]; wrap = np.ptp(u[..., 0], axis=1) > .14; u[wrap, :, 0] = np.where(u[wrap, :, 0] < .14, u[wrap, :, 0] + .2827, u[wrap, :, 0]); u -= [0, u[..., 1].min()]
            for f_, sx in ((F, 1), (F[:, ::-1], -1)): put(0, 'sleeves', V * [sx, 1, 1], f_, u if sx > 0 else u[:, ::-1], 'sleeves', W[i] if sx > 0 else W[b.mirror()[i]], o['wear_tints'].get('tee', '#cccccc'), keep=True)
    # hair
    st = dict(hair.STYLES[o['hair']]); st.update(o.get('hair_', {})); shoulders = []
    if 'cap' in st and P:
        q = list(P.values())[-1]; f = q['F'][0]; n_ = q['V'][:q['n'][0]]; f = f[n_[f][:, :, 1].min(1) > ny - .38 * k_]; F, i, V = c.compact(f, n_); shoulders.append((V, np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])))
        for r_ in [p for p in parts[1] if p['name'].endswith('_collar') or p['name'].endswith('_crew')]: shoulders.append((r_['V'], r_['T']))
    locks = [hair.comb(X, BT[hd | (X[BT][:, :, 1].min(1) > ny)], ey, st, sex, o.get('recede', 0), o.get('seed', 1), over=shoulders)]
    if o['hair'] == 'tied': locks.append(hair.tail(HV))
    for V, F, U, N, sh in locks:
        Wh = np.tile(np.eye(15)[2], (len(V), 1)); t = ink.sm(ny + .0, ny - .10 * k_, V[:, 1]); Wh[:, 2] = 1 - t * .7; Wh[:, 1] = t * .7; put(0, 'hair', V, F, U, 'hair', Wh, '#ffffff', N, sh, keep=True)
    charts['hair'] = [1, 1]; log('parts', sum(len(p['T']) for p in parts[0]))
    # ---- what nobody can see goes: rays from every face, and a margin round what they reach
    solid = lambda l: [p for p in parts[l] if p['name'] not in ('hair', 'lash', 'mask', 'sleeves')]
    def scene(ps): o_ = np.cumsum([0] + [len(p['V']) for p in ps]); return np.concatenate([p['V'] for p in ps]), np.concatenate([p['T'] + k for p, k in zip(ps, o_)])
    R0 = Rays(*scene(solid(0)))
    for l in (0, 1):
        for p in parts[l]:
            if p['name'] in ('hair', 'lash', 'eye', 'mask', 'sleeves'): continue
            m = p['V'][p['T']].mean(1); n = np.cross(p['V'][p['T'][:, 1]] - p['V'][p['T'][:, 0]], p['V'][p['T'][:, 2]] - p['V'][p['T'][:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; D = around(n, dome(40)); t = R0.first(np.repeat(m + n * .003, 40, 0), D.reshape(-1, 3)).reshape(-1, 40); seen = (t > .5).sum(1) >= 1
            if 'lip' in p['name']: seen |= (R0.first(np.repeat(m - n * .003, 40, 0), -D.reshape(-1, 3)).reshape(-1, 40) > .5).any(1)
            near = cKDTree(m[seen]).query(m, distance_upper_bound=.10 if p['name'] == 'tee' else .032 if p['name'] == 'jeans' else .05 if 'lip' not in p['name'] else .01)[0] if seen.any() else np.full(len(m), np.inf); k = np.isfinite(near)
            if p['name'] == 'head': k = m[:, 1] > -9 if o.get('open_neck') else k | (m[:, 1] > ny)
            p['T'], p['U'] = p['T'][k], p['U'][k]
        parts[l] = [p for p in parts[l] if len(p['T'])]
    log('seen', sum(len(p['T']) for p in parts[0]))
    # ---- places in the picture
    fixed = {'head': (0, 0, S // 2, S // 2), 'hair': (S // 2, 0, S // 4, S // 4), 'eye': (S // 2 + S // 4, 0, S // 8, S // 8), 'lash': (S // 2 + S // 4, S // 8, S // 8, S // 32)}; blocked = [(0, 0, S, S // 4), (0, S // 4, S // 2, S // 2)]; blocked = [(0, 0, S // 2, S // 2), (S // 2, 0, S // 2 + S // 4, S // 4), (S // 2 + S // 4, 0, S // 2 + S // 4 + S // 8, S // 8 + S // 32)]
    dens = {'mask': 1., 'sleeves': .7, 'hand': 1.5, 'arm': 1.05, 'shoe': 1.25, 'sole': .7, 'lip': .35, 'crew': 1.2, 'collar': 1.1}; used = [q for q in charts if q not in fixed and any(p['chart'] == q for p in parts[0])]
    lo, hi_ = 100., 3000.
    for _ in range(22):
        px = (lo + hi_) / 2; bx = [(int(np.ceil(charts[q][0] * px * dens.get(q, o.get('dens', {}).get(q.rstrip('0123456789'), 1)))) + 24, int(np.ceil(charts[q][1] * px * dens.get(q, o.get('dens', {}).get(q.rstrip('0123456789'), 1)))) + 24) for q in used]; r = pack(bx, S, blocked)
        if r is None: hi_ = px
        else: lo = px; place = r; best = px, bx
    px, bx = best; reg = dict(fixed); reg.update({q: (place[i][0] + 12, place[i][1] + 12, bx[i][0] - 24, bx[i][1] - 24) for i, q in enumerate(used)}); log('pixels a metre', round(px))
    def place_uv(p): x, y, ww, hh = reg[p['chart']]; e = np.array(charts[p['chart']]); pad = 1.5 if p['chart'] in fixed else 0; return (np.array([x, y]) + pad + np.minimum(p['U'] / e, 1) * [ww - 2 * pad, hh - 2 * pad]) / S
    for l in (0, 1):
        for p in parts[l]: p['A'] = place_uv(p) if p['chart'] in reg else None
        parts[l] = [p for p in parts[l] if p['A'] is not None]
    # ---- pictures
    CO, NO, OR = np.ones((S, S, 3)) * .5, np.zeros((S, S, 3)), np.ones((S, S, 3)); NO[..., 2] = 1; OR[..., 1] = .8; OR[..., 2] = 0; AL = np.ones((S, S)); done = np.zeros((S, S), bool)
    def lay(q, co, n, ro, ao=1., al=None):
        x, y, ww, hh = reg[q]; s = np.s_[y:y + hh, x:x + ww]; CO[s] = co; NO[s] = n; OR[s][..., 0] = ao; OR[s][..., 1] = ro; done[s] = True
        if al is not None: AL[s] = al
    ps0 = solid(0); RA = Rays(*scene(ps0)); sk = o.get('skin', {}); hi, HF = HL
    ao = np.ones(len(X)); ao[hi] = occlusion(RA, X[hi], HN[hi], .10); A_, N_, ro, a_, _ = skin.face(X, tri(hi[HF], hu)[0], tri(hi[HF], hu)[1], eyes, ao, S // 2, sex, **sk); lay('head', A_, N_, ro, .35 + .65 * a_)
    lay('eye', *paint.eye(S // 8, b.MH, o.get('iris', (58, 36, 24))), .9)
    cc, nn, rr, al = paint.locks(S // 4, sk.get('hair', (26, 21, 20)), sk.get('grey', 0.)); lay('hair', cc, nn, rr, 1., al); cc, al = paint.lashes(S // 8, S // 32); lay('lash', cc, [0, 0, 1.], .8, 1., al)
    for tag in ('arm', 'hand'):
        if tag not in reg: continue
        p = next(q for q in parts[0] if q['name'] == tag and q['V'][:, 0].mean() < 0); x, y, ww, hh = reg[tag]; a = occlusion(RA, p['V'], p['N'], .08); M, ok, _ = ink.raster((p['A'] * S - [x, y])[:], np.concatenate([p['V'], a[:, None]], 1)[p['T']], ww, hh); M = ink.fill(M, ok); tips, kn = paint.fingers(X, HN, J) if tag == 'hand' else ([], []); A_, N_, ro = skin.limb(M[..., :3], M[..., 3], tips, kn, 1000 / (px * dens[tag]), sk.get('tone', 0.), sex, sk.get('old', 0.), sk.get('weather', .3)); lay(tag, A_, N_, ro, .4 + .6 * M[..., 3])
    for name, p in P.items():                                                        # clothes: creases of the finest level, seen from the level the game draws
        F = p['F'][-1]; NF = c.normals(p['V'], F); a = occlusion(RA, p['V'], NF, .16, 32, .008); a = c.relax(np.repeat(a[:, None], 3, 1), F, 20)[:, 0]
        cav = p['V'] - c.relax(p['V'], F, 10); cav = c.relax(np.repeat((cav * NF).sum(1)[:, None], 3, 1), F, 4)[:, 0]; cav = np.clip(cav / .0022, -1, 1)
        for q in np.unique(p['chart'][-1]):
            tag = f'{name}{q}'
            if tag not in reg: continue
            m = p['chart'][-1] == q; x, y, ww, hh = reg[tag]; sc = np.array([ww, hh]) / charts[tag]; T, U = tri(F[m], p['U'][-1][m] * sc); M, ok, _ = ink.raster(U, np.concatenate([p['V0s'], NF, a[:, None], cav[:, None]], 1)[T], ww, hh)
            f = lv - 1; m = p['chart'][f] == q; Fl = p['F'][f][m]; Vl = p['V'][:p['n'][f]]; Nl = NF[:p['n'][f]]; T, U = tri(Fl, p['U'][f][m] * sc); e1, e2 = Vl[T[:, 1]] - Vl[T[:, 0]], Vl[T[:, 2]] - Vl[T[:, 0]]; d1, d2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)[:, None]; tu = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det; tv = (e2 * d1[:, :1] - e1 * d2[:, :1]) / det
            L, ok2, _ = ink.raster(U, np.concatenate([Nl[T], np.repeat(tu[:, None], 3, 1), np.repeat(-tv[:, None], 3, 1)], 2), ww, hh); inside = ok & ok2; M, L = ink.fill(M, inside), ink.fill(L, inside); unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); nl = unit(L[..., :3]); tt = unit(L[..., 3:6] - nl * (L[..., 3:6] * nl).sum(-1, keepdims=True)); bb = unit(L[..., 6:] - nl * (L[..., 6:] * nl).sum(-1, keepdims=True)); nh = unit(M[..., 3:6]); n_ = np.stack([(nh * tt).sum(-1), (nh * bb).sum(-1), np.maximum((nh * nl).sum(-1), .2)], -1); n_ = unit(n_)
            edge = ink.edt(np.pad(inside, 1))[1:-1, 1:-1] / sc.mean() * 1000; look = dict(P=M[..., :3], edge=edge, mm=1000 / sc.mean(), cav=M[..., 7], ao=M[..., 6], chart=int(q), fit=fit2, k=k_, front=int(q) in (0, 4) or None); co, h_, ro = p['paint'](look); lay(tag, co * (.78 + .22 * M[..., 6:7]) * (1 + .05 * M[..., 7:8]), ink.add_n(n_, ink.nrm(h_, look['mm'])), ro, .3 + .7 * M[..., 6])
    for q in ('crew', 'collar', 'shoe', 'sole', 'lip', 'mask', 'sleeves'):
        if q in reg: x, y, ww, hh = reg[q]; e = charts[q]; co, h_, ro = getattr(paint, q)(ww, hh, e, 1000 * e[0] / ww, o); lay(q, co, ink.nrm(h_, 1000 * e[0] / ww), ro)
    j = ink.edt(~done, return_distances=False, return_indices=True); CO = CO[j[0], j[1]]; NO = NO[j[0], j[1]]; OR = OR[j[0], j[1]]
    # ---- occlusion on the points of what has no picture of its own for it
    for l in (0, 1):
        for p in parts[l]:
            if p['name'] in ('shoe', 'sole') or p['name'].split('_')[-1] in ('lip', 'crew', 'collar'): p['tint'] = p['tint'] * (.45 + .55 * occlusion(RA, p['V'], p['N'], .12, 32))[:, None]
    more = {n: join([p for p in parts[0] if p['name'] == n], S) for n in ('mask', 'sleeves') if any(p['name'] == n for p in parts[0])}; parts[0] = [p for p in parts[0] if p['name'] not in more]
    levels = [join(parts[0], S), None, None]; cut = o.get('cuts', (.30, .075)); body_parts = [p for p in parts[0] if p['keep']]; rest1 = [p for p in parts[1] if not p['keep']]
    m1 = [thin(p, {'hair': .42, 'lash': 0, 'eye': .5, 'head': .34, 'hand': .30, 'arm': .35}[p['name']]) for p in body_parts]; levels[1] = join([p for p in m1 if p] + rest1, S)
    m2 = [thin(p, {'hair': .16, 'lash': 0, 'eye': 0, 'head': .10, 'hand': .06, 'arm': .12}[p['name']]) for p in body_parts] + [thin(p, .30) for p in rest1 if 'lip' not in p['name']]; levels[2] = join([p for p in m2 if p], S)
    log('triangles', [len(x['T']) for x in levels]); pics = [np.dstack([CO, AL]), NO * .5 + .5, OR]; os.makedirs(out, exist_ok=True)
    if o.get('dead'): import undead; mth = X[np.maximum(b.touched('mouth/mouth-lowerlip-volume-incr', len(X)), b.touched('mouth/mouth-upperlip-volume-incr', len(X))) > .6].mean(0); dd = undead.paint(CO, reg, S, mth, EC, lambda p_: skin.head_uv(p_, y0, y1), o.get('seed', 1))[j[0], j[1]]; open(os.path.join(out, o['name'] + '_dead.webp'), 'wb').write(webp(np.dstack([dd, AL]), 86, o.get('size', S)))
    save(os.path.join(out, o['name'] + '.glb'), levels, J, pics, o.get('size', S), o, more); return levels, pics

def thin(p, f):
    """fewer triangles, same picture (Blender). Locks of hair: fewer locks, wider ones"""
    if f == 0: return None
    if p['name'] == 'hair':
        n = p['T'].max() + 1; T = p['T']; lab = np.zeros(n, int); parent = np.arange(n)
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), False); r = np.random.default_rng(4); keep = r.random(lab.max() + 1) < f; q = keep[lab[T[:, 0]]]; V = p['V'].copy(); c0 = np.zeros((lab.max() + 1, 3)); V2 = V.reshape(-1, 2, 3); mid = V2.mean(1, keepdims=True); V = (mid + (V2 - mid) * min(1.9, f ** -.55)).reshape(-1, 3); return dict(p, V=V, T=T[q], A=p['A'][q])
    import bpy; ids, inv = np.unique(np.round(p['V'] * 1e5).astype(int), axis=0, return_inverse=True); _, first = np.unique(inv, return_index=True); T2 = inv.reshape(-1)[p['T']]; ok = (T2[:, 0] != T2[:, 1]) & (T2[:, 1] != T2[:, 2]) & (T2[:, 0] != T2[:, 2]); T2, A = T2[ok], p['A'][ok]; _, fu = np.unique(np.sort(T2, 1), axis=0, return_index=True); T2, A = T2[fu], A[fu]
    bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('h'); me.from_pydata(p['V'][first].tolist(), [], T2.tolist()); ul = me.uv_layers.new(); ul.data.foreach_set('uv', A.reshape(-1).astype('f4')); ob = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(ob); d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = f; d.use_collapse_triangulate = True; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    V = np.array([v.co for v in e.vertices]); L = np.array([t.loops[:] for t in e.loop_triangles]); lv = np.array([l.vertex_index for l in e.loops]); uv = np.array([x.uv[:] for x in e.uv_layers[0].data]); j = cKDTree(p['V']).query(V)[1]; return dict(p, V=V, T=lv[L], A=uv[L], N=p['N'][j], W=p['W'][j], tint=p['tint'][j])
def join(ps, S):
    """parts -> one mesh; remembers which points belong to what, so a game can dye clothes"""
    out = {k: [] for k in ('V', 'N', 'A', 'W', 'C', 'T')}; o = 0; spans = {}
    for p in sorted(ps, key=lambda p: (p['name'] == 'hair', p['name'].split('_')[0])):
        key = np.concatenate([p['T'].reshape(-1, 1), np.round(p['A'].reshape(-1, 2) * S * 8)], 1).astype(int); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = p['T'].reshape(-1)[i]
        for k, x in (('V', p['V'][v]), ('N', p['N'][v]), ('A', p['A'].reshape(-1, 2)[i]), ('W', p['W'][v]), ('C', p['tint'][v]), ('T', inv.reshape(-1, 3) + o)): out[k].append(x)
        n = p['name'].split('_')[0]; s = spans.setdefault(n, [o, o]); s[1] = o + len(v); o += len(v)
    return {**{k: np.concatenate(v) for k, v in out.items()}, 'spans': spans}
def webp(I, q, size):
    I = np.clip(I, 0, 1).astype(np.float32); S = I.shape[0]
    if size != S: I = cv2.resize(I, (size, size), interpolation=cv2.INTER_AREA)
    f = io.BytesIO(); Image.fromarray((I * 255 + .5).astype(np.uint8)).save(f, 'WEBP', quality=q, method=6, exact=True); return f.getvalue()
def save(path, levels, J, pics, size, o, more={}):
    buf = bytearray(); bv, ac = [], []
    def view(x, t=None):
        while len(buf) % 4: buf.append(0)
        bv.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': len(x), **({'target': t} if t else {})}); buf.extend(x); return len(bv) - 1
    def acc(a, ct, ty, t=None, norm=False, mm=False):
        d = {'bufferView': view(a.tobytes(), t), 'componentType': ct, 'count': len(a), 'type': ty}
        if norm: d['normalized'] = True
        if mm: d['min'] = np.atleast_1d(a.min(0)).tolist(); d['max'] = np.atleast_1d(a.max(0)).tolist()
        ac.append(d); return len(ac) - 1
    meshes, nodes = [], []
    for k, (name, m) in enumerate([*zip(('near', 'middle', 'far'), levels), *more.items()]):
        ix = np.argsort(-m['W'], 1)[:, :4]; wv = np.take_along_axis(m['W'], ix, 1); wv /= wv.sum(1, keepdims=True); q = np.round(wv * 255).astype(int); q[:, 0] += 255 - q.sum(1); ix = np.where(q > 0, ix, 0); N = m['N'] / (np.linalg.norm(m['N'], axis=1, keepdims=True) + 1e-12); C = np.clip(np.c_[m['C'], np.ones(len(ix))], 0, 1)
        meshes.append({'name': name, 'extras': {'parts': m['spans']}, 'primitives': [{'attributes': {'POSITION': acc(m['V'].astype('<f4'), 5126, 'VEC3', 34962, mm=True), 'NORMAL': acc(np.c_[np.round(N * 127), np.zeros(len(N))].astype('i1'), 5120, 'VEC3', 34962, True), 'TEXCOORD_0': acc(np.round(np.clip(m['A'], 0, 1) * 65535).astype('<u2'), 5123, 'VEC2', 34962, True), 'COLOR_0': acc(np.round(C * 65535).astype('<u2'), 5123, 'VEC4', 34962, True), 'JOINTS_0': acc(ix.astype('u1'), 5121, 'VEC4', 34962), 'WEIGHTS_0': acc(q.astype('u1'), 5121, 'VEC4', 34962, True)}, 'indices': acc(m['T'].reshape(-1).astype('<u2' if len(ix) < 65536 else '<u4'), 5123 if len(ix) < 65536 else 5125, 'SCALAR', 34963), 'material': 0}]}); bv[ac[-6]['bufferView']]['byteStride'] = 4
        nodes.append({'name': name, 'mesh': k, 'skin': 0})
    z = len(nodes); ibm = np.tile(np.eye(4, dtype='<f4'), (15, 1, 1))
    for i, n in enumerate(b.BONES): nodes.append({'name': n, 'translation': [float(x) for x in J[i] - (J[b.PARENT[i]] if i else 0)], **({'children': ch} if (ch := [z + j for j in range(15) if b.PARENT[j] == i]) else {})}); ibm[i, 3, :3] = -J[i]
    im = [webp(pics[0], 88, size), webp(pics[1], 84, size), webp(pics[2], 80, size // 2)]; ims = [{'bufferView': view(x), 'mimeType': 'image/webp', 'name': n} for x, n in zip(im, ('colour', 'normal', 'orm')) ]; tex = [{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': i}}} for i in range(3)]
    js = {'asset': {'version': '2.0', 'generator': 'tools/people/person.py', 'copyright': 'CC0 1.0. Body: MakeHuman base mesh (CC0). Clothes, hair, pictures: made by this library.'}, 'extensionsUsed': ['EXT_texture_webp', 'KHR_mesh_quantization'], 'extensionsRequired': ['EXT_texture_webp', 'KHR_mesh_quantization'], 'scene': 0, 'scenes': [{'nodes': [0, z]}], 'nodes': nodes, 'meshes': meshes, 'skins': [{'joints': list(range(z, z + 15)), 'skeleton': z, 'inverseBindMatrices': acc(ibm.reshape(15, 16), 5126, 'MAT4')}], 'materials': [{'name': 'person', 'doubleSided': True, 'alphaMode': 'MASK', 'alphaCutoff': .4, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 2}, 'metallicFactor': 0}, 'normalTexture': {'index': 1}, 'occlusionTexture': {'index': 2}}], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'textures': tex, 'images': ims, 'extras': {'sex': o['sex'], 'height': o['height'], 'age': o.get('band', 'young'), 'dyes': {k: [[round(float(x), 3) for x in lin(hexc(c_)) / lin(hexc(o['wear_tints'][k]))] for c_ in v] for k, v in o.get('dyes', {}).items()}}}
    while len(buf) % 4: buf.append(0)
    js.update(accessors=ac, bufferViews=bv, buffers=[{'byteLength': len(buf)}]); t = json.dumps(js, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(buf)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf)); print(path, round((28 + len(t) + len(buf)) / 1e6, 2), 'MB', [len(x) // 1000 for x in im])

def sources(out):
    """which files of MakeHuman went into what is in this folder"""
    import hashlib, subprocess
    p = os.path.join(out, 'SOURCES_people.json'); old = json.load(open(p))['files'] if os.path.exists(p) else []; new = {f['file']: f for f in old}
    for f in sorted(b.read): x = open(os.path.join(b.MH, f), 'rb').read(); new[f] = dict(file=f, bytes=len(x), sha256=hashlib.sha256(x).hexdigest())
    ref = subprocess.run(['git', '-C', b.MH, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(); json.dump(dict(repo='https://github.com/makehumancommunity/makehuman', commit=ref, folder='makehuman/data', license='CC0 1.0 (LICENSE.md section C)', note='Base mesh, rig, weights and sliders only. Clothes, hair, shoes and every picture are made by tools/people.', files=[new[k] for k in sorted(new)]), open(p, 'w'), indent=1)

if __name__ == '__main__':
    import people
    for n in people.PEOPLE if sys.argv[1] == 'all' else sys.argv[1].split(','): build(people.describe(n), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2048)
    sources(sys.argv[2])
