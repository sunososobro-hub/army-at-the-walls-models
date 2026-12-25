"""The valley plants, second make (#102): two broadleaf trees in tiers with real limbs, a shrub, silvergrass whose plumes sit on their stems.
Replaces what plants.py makes for these names (its glb writer and buffers are reused).  python3 tools/offroad/valley_plants.py <out folder> [notex]
Every size of one plant grows from the same skeleton, so changing from _mid to _far does not move the crown."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plants import *
import plants
# outer box of the first make, [min, max] in metres; the new plant is fitted into it because games place and scale by it
BOX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'valley_box.json')))

# ---------- pictures ----------
def leaf_picture():
    """2 x 2 sprays, each root at the bottom middle: many small glossy leaves on forked twigs, darker towards the back"""
    reset(); s = bpy.context.scene; s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; rng = np.random.default_rng(102)
    def lm(i):
        m = bpy.data.materials.new(f'leaf{i}'); m.use_nodes = True; g = G(m); g.N.clear(); o = g.n('ShaderNodeOutputMaterial'); e = g.n('ShaderNodeEmission'); x = g.n('ShaderNodeSeparateXYZ'); g.L.new(g.n('ShaderNodeUVMap').outputs[0], x.inputs[0]); a = g.m('ABSOLUTE', g.m('SUBTRACT', x.outputs[0], .5))
        rib = g.step(a, .07, .0); vein = g.step(g.m('SINE', g.m('MULTIPLY', g.m('ADD', x.outputs[1], g.m('MULTIPLY', a, -.7)), 55.)), .7, 1.)
        c0 = np.array([(.072, .118, .026), (.095, .140, .032), (.055, .095, .024), (.120, .155, .040), (.080, .125, .034), (.165, .150, .046)][i % 6]) * (.7 + .6 * rng.random())
        c = g.mix(g.m('MULTIPLY', g.m('ADD', rib, g.m('MULTIPLY', vein, .3)), .4), tuple(c0), tuple(c0 * 1.9)); geo = g.n('ShaderNodeNewGeometry')
        def dot(v): d = g.n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); g.L.new(geo.outputs['Normal'], d.inputs[0]); d.inputs[1].default_value = v; return d.outputs['Value']
        c = g.mix(1., c, g.mix(g.step(dot((-.35, -.5, .8)), -.5, .9), (.50,) * 3, (1.30,) * 3), 'MULTIPLY')
        sheen = g.m('POWER', g.m('MAXIMUM', dot((-.30, -.80, .52)), 0.), 22.); c = g.mix(g.m('MULTIPLY', sheen, .30), c, (.34, .42, .40))  # wet film mirrors a grey sky
        d = g.n('ShaderNodeSeparateXYZ'); g.L.new(geo.outputs['Position'], d.inputs[0]); c = g.mix(1., c, g.mix(g.step(d.outputs[1], .11, -.11), (.30,) * 3, (1.12,) * 3), 'MULTIPLY'); g.L.new(c, e.inputs[0]); g.L.new(e.outputs[0], o.inputs[0]); return m
    M = [lm(i) for i in range(18)]; tw = bpy.data.materials.new('tw'); tw.use_nodes = True; g = G(tw); g.N.clear(); o = g.n('ShaderNodeOutputMaterial'); e = g.n('ShaderNodeEmission'); e.inputs[0].default_value = (.050, .042, .026, 1); g.L.new(e.outputs[0], o.inputs[0]); MATS['tw'] = dict(m=tw); VV, FF, UU, MM = [], [], [], []
    def leaf(p, d, L, w, roll, m):
        d = d.normalized(); sd = d.cross(Vector((0, -1, 0))).normalized(); up = sd.cross(d); sd = sd * math.cos(roll) + up * math.sin(roll); up = sd.cross(d); b = len(VV)
        for i in range(8):
            t = i / 7; ww = w * math.sin(math.pi * t ** .75) ** .8 * (1 - .2 * t) if 0 < i < 7 else .0006; c = p + d * L * t - up * L * .22 * t * t
            for k in (-1, 0, 1): VV.append(tuple(c + sd * ww * k + up * abs(k) * ww * .30)); UU.append((.5 + .5 * k, t))
        for i in range(7): a = b + i * 3; FF.extend([(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]); MM.extend([m, m])
    for q in range(4):
        cx, cz = (-.5 if q % 2 == 0 else .5), (.5 if q < 2 else -.5); root = Vector((cx, 0, cz - .485)); nt = (11, 13, 9, 11)[q]
        ok = lambda v, r: abs(v.x - cx) < .485 - r and abs(v.z - cz) < .485 - r
        def twig(p, d, L, n, r, dep):
            P = [p]
            for i in range(n):
                d = (d + Vector((rng.normal(0, .10), 0, .02))).normalized(); e_ = P[-1] + d * L / n
                if not ok(e_, .05): break
                P.append(e_)
            if len(P) < 3: return
            tube(P, lambda t: r * (1 - .7 * t), dict(m=tw), 'tw', 0, 4)
            for i in range(1, len(P)):
                dd = (P[i] - P[i - 1]).normalized(); sd = Vector((dd.z, 0, -dd.x))
                for sg in (-1, 1, 0) if i == len(P) - 1 else (-1, 1):
                    if rng.random() < .07: continue
                    l2 = rng.uniform(.062, .098) * (1, .85, 1.12, .95)[q]; dl = dd * rng.uniform(.6, 1.) + sd * sg * rng.uniform(.6, 1.2) + Vector((0, rng.uniform(-.7, .3), -.12)); o_ = P[i] + Vector((0, dep + rng.uniform(-.03, .03), 0))
                    if ok(P[i] + dl.normalized() * l2, .004): leaf(o_, dl, l2, l2 * (.23, .17, .26, .20)[q], rng.uniform(-.8, .8), int(rng.integers(18)))
        for b in range(nt):
            a = (b / (nt - 1) - .5) * 2.7; L = .90 * (1 - .22 * abs(a)) * rng.uniform(.80, 1.06); d = Vector((math.sin(a), 0, math.cos(a) + .1)).normalized(); dep = rng.uniform(-.08, .08); twig(root + Vector((0, dep, 0)), d, L, 11, .0055, dep)
            for f in (.35, .62): sg = rng.choice((-1, 1)); a2 = a + sg * rng.uniform(.5, .8); twig(root + d * L * f + Vector((0, dep, 0)), Vector((math.sin(a2), 0, math.cos(a2))), L * .36, 6, .003, dep + .03)
    me = bpy.data.meshes.new('l'); me.from_pydata(VV, [], FF); uv = me.uv_layers.new(); [me.materials.append(m) for m in M]
    for l in me.loops: uv.data[l.index].uv = UU[l.vertex_index]
    for f, m in zip(me.polygons, MM): f.material_index = m
    me.shade_smooth(); s.collection.objects.link(bpy.data.objects.new('l', me))
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2; o = bpy.data.objects.new('c', c); o.location = (0, -3, 0); o.rotation_euler = (math.pi / 2, 0, 0); s.collection.objects.link(o); s.camera = o; s.render.resolution_x = s.render.resolution_y = 1024; s.cycles.samples = 32; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.filepath = W + '/leaves2.png'; bpy.ops.render.render(write_still=True)
    I = cv2.imread(W + '/leaves2.png', cv2.IMREAD_UNCHANGED).astype(np.float32); a = I[..., 3:] / 255; c = I[..., :3].copy(); n = a.copy(); x = c * a; n = np.where(a > .6, a, 0); x = c * n
    for _ in range(9): x2, n2 = cv2.blur(x, (9, 9)), cv2.blur(n, (9, 9))[..., None]; f = n < .02; x = np.where(f, x2, x); n = np.where(f, n2, n)
    c = np.where(n > .001, x / np.maximum(n, 1e-4), (30, 58, 42)); cv2.imwrite(OUT + '/tex/leaves_c.webp', np.dstack([c, I[..., 3] ** 1.]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 88]); w_ = a[..., 0] > .5; print('leaves cover', round(float(a.mean()), 2), 'mean rgb', c[w_].mean(0)[::-1].round())
def bark_picture():
    """512 px, seamless: plates split by upright cracks, grey lichen spots, a little moss in the cracks. Dark because it is wet"""
    r = np.random.default_rng(5); N = 512; y, x = np.mgrid[0:N, 0:N] / N
    def f(ny, nx):  # seamless value noise
        g_ = r.random((ny, nx)).astype(np.float32); g_ = np.pad(g_, 3, mode='wrap'); k = cv2.resize(g_, None, fx=N / nx, fy=N / ny, interpolation=cv2.INTER_CUBIC); ay, ax = 3 * N // ny, 3 * N // nx; return k[ay:ay + N, ax:ax + N]
    n = lambda a, b, o=4: sum(f(min(256, a * 2 ** i), min(256, b * 2 ** i)) / 2 ** i for i in range(o)) / sum(.5 ** i for i in range(o))
    wx = x + .055 * (n(4, 4) - .5) * 2; best = np.full((N, N), 9.); sec = best.copy(); idn = np.zeros((N, N)); cols, rows = 9, 5; J = r.random((rows, cols, 3))
    for i in range(-1, rows + 1):
        for j in range(-1, cols + 1):
            a = J[i % rows, j % cols]; d = np.hypot((wx - (j + .15 + .7 * a[0]) / cols) * cols * 1.05, (y - (i + a[1]) / rows) * rows * .85); m = d < best; sec = np.where(m, best, np.minimum(sec, d)); idn = np.where(m, a[2], idn); best = np.where(m, d, best)
    edge = np.clip((sec - best) * 3.2, 0, 1) ** .7; grain = n(6, 64, 3); h = edge * .62 + grain * .38 + (idn - .5) * .16; hx = np.clip(h, 0, 1)[..., None]
    lit = np.clip(.5 + (h - np.roll(h, 3, 0)) * 1.2 + (h - np.roll(h, 3, 1)) * .8, .25, .9)[..., None]
    c = (np.array([.12, .14, .15]) * (1 - hx) + np.array([.34, .40, .43]) * hx) * (.55 + .75 * lit); L = np.clip((n(7, 7, 4) - .57) * 9, 0, 1)[..., None] * hx; c = c * (1 - .55 * L) + np.array([.42, .50, .47]) * .55 * L * (.7 + .5 * lit); ms = np.clip((n(4, 5, 4) - .52) * 6, 0, 1)[..., None] * (1 - hx * .5); c = c * (1 - .45 * ms) + np.array([.16, .36, .30]) * .45 * ms
    cv2.imwrite(OUT + '/tex/bark_c.webp', (c.clip(0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 84])

# ---------- shapes ----------
MOSS = np.array([.66, .92, .42])
def wood(B, P, R, seg, vs=.8, moss=0., flare=0., turns=None, seed=0, shade=1.):
    """a limb along P with radius R[i]; flare: root ribs at the foot; moss: green on upward faces (limbs) or low down (trunk)"""
    V, N, U, C, I = [], [], [], [], []; L = 0; f = None; ph = seed * 1.7; turns = turns or max(1, round(R[0] * 7)); P = np.asarray(P)
    for i, p in enumerate(P):
        d = nz(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); f = nz(np.cross(d, [.3, .1, 1.]) if f is None else f - d * (f @ d)); s = np.cross(d, f); L += np.linalg.norm(p - P[i - 1]) if i else 0; fl = flare * math.exp(-max(p[1], 0) / .30)
        for k in range(seg + 1):
            a = 2 * math.pi * k / seg; n = f * math.cos(a) + s * math.sin(a); rib = 1 + fl * (.75 + .75 * math.cos(5 * a + ph) * (seg > 6) + .35 * math.cos(2 * a + ph)); q = p + n * R[i] * max(rib, .8); V.append(q); N.append(nz(n + UP * fl * .5)); U.append((turns * k / seg, L * vs))
            g = moss * (np.clip(n[1] + .25, 0, 1) if not flare else np.clip(1.1 - p[1] / 2.6, 0, 1) * (.55 + .45 * math.cos(a - 1.))); C.append((np.ones(3) * (1 - g) + MOSS * g) * shade * (1 - .45 * (flare > 0) * math.exp(-max(p[1], 0) / .15)))
    w = seg + 1
    for i in range(len(P) - 1):
        for k in range(seg): a = i * w + k; I += [(a, a + 1, a + w), (a + 1, a + w + 1, a + w)]
    B.add(V, N, U, C, I)
def spray(B, p, d, n, size, rng, out, shade, droop=.22, flat=False):
    """one card of twigs lying on the skin of a clump: root p, grows along d, faces n. The front looks outwards, so light from the sky rolls over the clump instead of showing black backs"""
    d = nz(d); s = nz(np.cross(d, n)); n = np.cross(s, d); q = rng.integers(4); u0, v0 = .5 * (q % 2), .5 * (q // 2); fl = rng.random() < .5; V, N, U, C = [], [], [], []; us = (0, 1) if flat else (0, .5, 1)
    for v in (0, 1):
        for u in us:
            o = p + d * size * v + s * size * (u - .5) - n * size * ((0 if flat else .13 * (u != .5)) + droop * v * v); V.append(o); N.append(nz(n * .45 + out * .60 + UP * .18 + s * (u - .5) * .5 + d * .25 * v)); U.append((u0 + .5 * (1 - u if fl else u), v0 + .5 * (1 - v))); k = shade * (.70 + .30 * v); C.append((k * .96, k, k * .92))
    B.add(V, N, U, C, [(0, 1, 2), (1, 3, 2)] if flat else [(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4)])
def clump(B, c, rad, m, size, seed, up, shade, flat=False, scale=1.):
    """a pad of sprays: most on the domed top and the rim, few underneath. The k-th spray is the same in every size of the plant"""
    for z in range(m):
        r = np.random.default_rng(seed * 991 + z); a = z * 2.39996 + r.uniform(-.4, .4); h = (.95, .50, .10, .72, -.15, .35, .85, -.40)[z % 8] + r.uniform(-.12, .12); h = min(h, .98); q = math.sqrt(1 - h * h); o = np.array([math.cos(a) * q, h, math.sin(a) * q]); n = nz(o * [1, 1.6, 1] + r.normal(0, .34, 3)); hd = np.array([math.cos(a), .10 - .35 * (h < .4), math.sin(a)]) + r.normal(0, .3, 3); hd = nz(hd - n * (hd @ n) * .85); sz = size * r.uniform(.8, 1.18) * scale
        spray(B, c + o * rad * r.uniform(.68, .98) - hd * sz * .52, hd, n, sz, r, nz(o + up * .3), shade * r.uniform(.86, 1.08) * (.58 + .42 * np.clip(h * 1.1 + .45, 0, 1)), flat=flat)
def fit(bufs, name, again=3):
    """stretch to the first make's outer box, gently: nothing near the stem moves"""
    lo, hi = map(np.array, BOX[name]); P = np.concatenate([np.concatenate(B.P) for B in bufs.values()]); a, b = P.min(0), P.max(0); k = {i: (lo[i] / a[i], hi[i] / b[i]) for i in (0, 2)}; k[1] = (1, hi[1] / b[1]); again == 3 and print('  fit', name, {i: tuple(round(float(q), 2) for q in v) for i, v in k.items()})
    for B in bufs.values():
        for p in B.P:
            for i in (0, 1, 2): p[:, i] *= np.where(p[:, i] < 0, k[i][0], k[i][1]) if i == 1 else 1 + (np.where(p[:, i] < 0, k[i][0], k[i][1]) - 1) * np.clip(np.hypot(p[:, 0], p[:, 2]) / 1.2, 0, 1)
    if again: fit(bufs, name, again - 1)
TEX = dict(Bark='bark_c.webp', Leaves='leaves_c.webp')
def tree(name, zh, H, R, seed, lean, trunk, limbs, first, pad, size, rise):
    rng = np.random.default_rng(seed); k = 10; d = nz(np.array([lean[0], 1, lean[1]])); P = [np.array([0, -.25, 0.]), np.array([0, .02, 0.]), np.array([0, .32, 0.]) + d * [.25, 0, .25]]; top = H * .80; bend = rng.uniform(0, 6.28)
    for i in range(k): d = nz(d + np.array([math.cos(bend + i * 1.3), 0, math.sin(bend + i * 1.3)]) * .10 + rng.normal(0, .05, 3) * [1, 0, 1]); P.append(P[-1] + d * (top - .32) / k)
    P = np.array(P); Rt = np.array([trunk * 1.02, trunk, trunk * .92] + [trunk * (.88 - .68 * (i + 1) / k) for i in range(k)]); at = lambda t: (lambda i, f: (P[i] + (P[i + 1] - P[i]) * f, Rt[i] * (1 - f) + Rt[i + 1] * f))(min(k + 1, int(2 + t * k)), 2 + t * k - min(k + 1, int(2 + t * k)))
    L_, K = [], []  # limbs: (points, r0, r1, order); clumps: (centre, radii)
    for b in range(limbs):
        t = first + (.93 - first) * (b / (limbs - 1)) ** .92; p0, r0 = at(t); a = b * 2.4 + rng.uniform(-.25, .25) + seed; L0 = R * (1.02 - .55 * max(0, (t - .45) / .5) ** 1.3) * rng.uniform(.82, 1.04); d = nz(np.array([math.cos(a), rise + .5 * t + rng.uniform(-.1, .1), math.sin(a)])); Q = [p0]
        for i in range(5): d = nz(d + rng.normal(0, .13, 3) + np.array([math.cos(a), .02, math.sin(a)]) * .16); Q.append(Q[-1] + d * L0 * .84 / 5)
        Q = np.array(Q); L_.append((Q, r0 * .62, .022, 1)); s_ = 1.05 - .28 * t; K.append((Q[-1] + UP * .10, np.array([pad, pad * .58, pad]) * s_ * rng.uniform(.9, 1.1)))
        for j, sg in ((3, 1), (2, -1)):
            if j == 2 and L0 < R * .62: continue
            d2 = nz(np.array([math.cos(a + sg * .95), .42, math.sin(a + sg * .95)]) + rng.normal(0, .12, 3)); q2 = np.array([Q[j], Q[j] + d2 * L0 * .20, Q[j] + d2 * L0 * .38 + UP * .06]); L_.append((q2, r0 * .27, .014, 2)); K.append((q2[-1] + UP * .10, np.array([pad, pad * .55, pad]) * s_ * rng.uniform(.72, .92)))
    e = P[-1]; K.append((e + UP * pad * .25, np.array([pad, pad * .72, pad]) * .85)); L_.append((np.array([e, e + UP * pad * .35]), Rt[-1], .012, 2)); lo, hi = min(c[1] for c, _ in K), max(c[1] for c, _ in K); out = {}
    P0, L0_, K0 = P, L_, K
    for suf, sg, budget, sc in (('', (12, 6, 4), 4600, .88), ('_mid', (8, 4, 3), 2290, 1.10), ('_far', (5, 3, 0), 795, 1.55)):
        bl, bh = map(np.array, BOX[name + suf]); pw = size * sc * .42; a = np.min([c - r for c, r in K0], 0) - pw; b = np.max([c + r for c, r in K0], 0) + pw * np.array([1, .6, 1])  # move the limbs, not the leaves, so that no leaf gets stretched
        def warp(v): v = np.array(v, float); h = np.clip((v[..., 1] - .5) / (H * .35), 0, 1); q = v.copy(); [q.__setitem__((..., i), np.where(h > 0, v[..., i] * (1 - h) + h * (bl[i] + (v[..., i] - a[i]) * (bh[i] - bl[i]) / (b[i] - a[i])), v[..., i])) for i in (0, 2)]; q[..., 1] = np.where(v[..., 1] > 0, v[..., 1] * bh[1] / b[1], v[..., 1]); return q
        P = warp(P0); L_ = [(warp(q), *x) for q, *x in L0_]; K = [(warp(c), r) for c, r in K0]
        B, F = Buf(), Buf(); I = range(len(P)) if suf != '_far' else (0, 2, 5, 8, 12); wood(B, P[list(I)], Rt[list(I)], sg[0], moss=.85, flare=.85 if suf != '_far' else .35, turns=2, seed=seed)
        for Q, r0, r1, o in L_:
            if not sg[o]: continue
            Q2 = Q if suf == '' or o == 2 else Q[[0, 1, 3, 5]] if suf == '_mid' else Q[[0, 2, 5]]; wood(B, Q2, np.linspace(r0, r1, len(Q2)), sg[o], moss=.7, turns=1, seed=o, shade=.86)
        left = (budget - sum(map(len, B.I))) // 4; w = np.array([r[0] ** 1.6 for _, r in K]); m = np.floor(w / w.sum() * left).astype(int)
        for z, (c, r) in enumerate(K): clump(F, c, r, max(2, m[z]), size, seed * 100 + z, nz(c - np.array([P[6][0], (lo + hi) / 2 - 1, P[6][2]])), .72 + .28 * (c[1] - lo) / (hi - lo), scale=sc)
        bufs = dict(Bark=B, Leaves=F); fit(bufs, name + suf); out[suf] = glb(f'{OUT}/{name}{suf}.glb', name + suf, bufs, TEX)
    INFO[name] = dict(zh=zh, tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
def shrub():
    rng = np.random.default_rng(12); S, K = [], []
    for b in range(9):
        a = b * 2.4 + rng.uniform(-.3, .3); f = (b % 3) / 2; d = nz(np.array([math.cos(a) * (.35 + .75 * f), 1 - .35 * f, math.sin(a) * (.35 + .75 * f)])); L = rng.uniform(.62, .84) * (1.08 - .1 * f); q = np.array([[math.cos(a) * .04, -.1, math.sin(a) * .04], d * L * .5 + rng.normal(0, .04, 3), d * L + rng.normal(0, .05, 3) - UP * .03]); S.append(q); K.append((q[-1], np.array([.42, .28, .42]) * rng.uniform(.85, 1.1)))
        if b % 3 == 2: K.append((q[1] * [1.15, .75, 1.15], np.array([.34, .20, .34])))
    out = {}
    for suf, budget, sc in (('', 1010, 1.), ('_mid', 638, 1.14), ('_far', 190, 1.75)):
        B, F = Buf(), Buf()
        for q in S if suf != '_far' else S[::3]: wood(B, q, [.022, .015, .006], 3, moss=.5, turns=1)
        left = (budget - sum(map(len, B.I))) // 4; m = left // len(K); ex = left - m * len(K)
        for z, (c, r) in enumerate(K): clump(F, c, r, m + (z < ex), .50, 7000 + z, nz(c - [0, -.1, 0]), .66 + .34 * np.clip(c[1] / .8, 0, 1), scale=sc)
        for p in F.P: p[:, 1] = np.maximum(p[:, 1], .03)
        bufs = dict(Bark=B, Leaves=F); fit(bufs, 'shrub_broadleaf' + suf); out[suf] = glb(f'{OUT}/shrub_broadleaf{suf}.glb', 'shrub_broadleaf' + suf, bufs, TEX)
    INFO['shrub_broadleaf'] = dict(zh='闊葉灌木', tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
def silvergrass():
    """TEXCOORD_1 = (half width of the ribbon, a random number per ribbon), as before: games may use it for wind and for keeping thin blades visible"""
    out = {}
    for suf, nb, npl, sg, wd, hairs, hs, hw in (('', 170, 9, 6, 1., 46, 3, .0050), ('_mid', 45, 6, 4, 1.75, 28, 1, .0165), ('_far', 10, 4, 2, 4.2, 6, 1, .045)):
        G_ = Buf()
        def ribbon(p, d, L, w, droop, c0, c1, seg, rd, side=None, root=.42, prof=None):
            """a blade that ends in one point: 2 seg - 1 triangles"""
            sd = nz(np.cross(d, UP) + 1e-6) if side is None else side; V, N, U, C, U2, I = [], [], [], [], [], []; q = p.copy(); dd = d.copy(); T = np.linspace(0, 1, seg + 1); T = T ** .85
            for i, t in enumerate(T):
                ww = w * (prof(t) if prof else (1 - t ** 1.8) * (.6 + .4 * min(1, t * 4))); col = (np.array(c0) * (1 - t) + np.array(c1) * t) * (root + (1 - root) * min(1, t * 2.2)); nn = nz(np.cross(sd, dd) * (1 if np.cross(sd, dd)[1] >= 0 else -1) + UP * .2)
                for s in (-1, 1) if i < seg else (0,): V.append(q + sd * ww * s); N.append(nz(nn + sd * s * .35)); U.append(((s + 1) / 2, t)); U2.append((max(ww, .0004), rd)); C.append(col)
                if i < seg: h = T[i + 1] - t; dd = nz(dd - UP * droop * h * (.5 + 2.4 * t)); q = q + dd * L * h
            for i in range(seg - 1): a = 2 * i; I += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
            I.append((2 * seg - 2, 2 * seg - 1, 2 * seg)); G_.add(V, N, U, C, I, U2); return q, dd
        for z in range(nb):
            r = np.random.default_rng(3100 + z); a = z * 2.39996 + r.uniform(-.5, .5); rr = .16 * r.random() ** .5; o = np.array([math.cos(a), 0, math.sin(a)]); y = r.random(); young = (z % 5) / 4; g0, g1 = ((.060, .100, .028), (.135, .175, .062)) if y < .72 else ((.105, .105, .042), (.31, .27, .13)); ribbon(o * rr, nz(o * (.16 + .62 * young + r.uniform(-.05, .08)) + UP), r.uniform(1.05, 1.70) * (1.05 - .18 * young), .0095 * wd * r.uniform(.85, 1.25), r.uniform(.8, 1.7), g0, g1, sg, r.random())
        for z in range(npl):
            r = np.random.default_rng(5200 + z); a = z * 2.39996 + 1.; o = np.array([math.cos(a), 0, math.sin(a)]); L = r.uniform(1.55, 1.98) * (1.0 if z else 1.06); d = nz(o * r.uniform(.06, .26) + UP); rd = r.random(); n = 7 if suf == '' else 3 if suf == '_mid' else 2; Q = [o * .06]; hw_ = .0042 * (1 if suf == '' else 1.75 if suf == '_mid' else 2.2); dd = d
            for i in range(n): dd = nz(dd + o * .20 / n * (i / n + .3) - UP * .06 * (i / n) ** 3); Q.append(Q[-1] + dd * L / n)
            Q = np.array(Q); S = 3 if suf != '_far' else 2; f = nz(np.cross(dd, [.2, 0, 1.])); g_ = np.cross(dd, f); V, N, U, C, U2, I = [], [], [], [], [], []
            for i, q in enumerate(Q):  # the stem: three-sided, so it is seen from every side, right up into the plume
                t = i / n; w = hw_ * (1.1 - .55 * t)
                for k_ in range(S): b = 2 * math.pi * k_ / S; m_ = f * math.cos(b) + g_ * math.sin(b); V.append(q + m_ * w); N.append(nz(m_ + UP * .3) if S == 3 else g_); U.append((k_ / S, t)); U2.append((w, rd)); C.append((np.array((.13, .13, .05)) * (1 - t) + np.array((.36, .28, .15)) * t) * (.45 + .55 * min(1, t * 2)))
            for i in range(n):
                for k_ in range(S if S == 3 else 1): a0, a1 = i * S + k_, i * S + (k_ + 1) % S; I += [(a0, a1, a0 + S), (a1, a1 + S, a0 + S)]
            G_.add(V, N, U, C, I, U2); tip = Q[-1]; ax = nz(Q[-1] - Q[-2]); lean = nz(o + r.normal(0, .3, 3) * [1, 0, 1]); H_ = .34
            for h in range(hairs):  # the plume: strands leave the stem along its last part, close in, then hang over to the lee side
                t = (h + .5) / hairs; b = h * 2.4 + r.uniform(-.3, .3); s_ = f * math.cos(b) + g_ * math.sin(b); p = tip - ax * H_ * (1 - t) * .95; seglen = np.linalg.norm(Q[-1] - Q[-2]); k_ = min(1, H_ * (1 - t) * .95 / seglen); p = Q[-1] + (Q[-2] - Q[-1]) * k_; lit = r.uniform(.8, 1.08)
                ribbon(p, nz(ax * 1.25 + s_ * .36 + lean * .36 - UP * .12 * (1 - t) * (hs == 1)), (.17 + .10 * math.sin(math.pi * min(1, t + .15))) * r.uniform(.85, 1.1), hw * r.uniform(.85, 1.15), 1.0, np.array((.40, .32, .22)) * lit, np.array((.66, .58, .46)) * lit, hs, rd, nz(np.cross(ax, s_)), .9, prof=lambda t: (.45 + 1.1 * t) * (t < 1))
        P = np.concatenate(G_.P); G_.P = [np.maximum(P, [-9, 0, -9])]; bufs = dict(Grass=G_); fit(bufs, 'silvergrass' + suf); out[suf] = glb(f'{OUT}/silvergrass{suf}.glb', 'silvergrass' + suf, bufs, {}, True)
    INFO['silvergrass'] = dict(zh='芒草', tris=out[''][0], tris_mid=out['_mid'][0], tris_far=out['_far'][0], size=out[''][1])
if __name__ == '__main__':
    if 'notex' not in sys.argv: leaf_picture(); bark_picture()
    tree('tree_broadleaf_tall', '闊葉樹（高）', 10.5, 2.9, 3, (.10, -.05), .19, 11, .32, 1.10, 1.05, .30)
    tree('tree_broadleaf_wide', '闊葉樹（矮寬、斜）', 7.0, 3.5, 7, (.22, .03), .21, 9, .30, 1.12, 1.08, .28); shrub(); silvergrass(); json.dump(INFO, open(f'{W}/info_valley.json', 'w'))
