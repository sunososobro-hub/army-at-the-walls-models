#!/usr/bin/env python3
"""The two ridge dragons of taiwan/realistic (near and mid), made from scratch: scaled body with belly plates, carved head (distance shapes -> mesh -> baked pictures), horns, flame mane, crest, claws, flame tail.
python3 tools/temple/ridge.py [output folder]      needs: pip install scikit-image xatlas bpy
Written for the dragon on the right (x > 0, looking to -x); the left one is its mirror image and shares the pictures. body_1 = everything with scales, body_2 = head, fins, horns, claws."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from throne import DIR, Mesh, write, blur, noise, jpg, normal, sm

V = lambda *a: np.array(a, float)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def lin(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
RED, ORANGE, YELLOW, GOLD, CREAM, WINE = map(lin, ('#d22c1c', '#f0641e', '#ffbe3c', '#f2b32e', '#fff3d2', '#8e1414'))

def spline(P, n):
    """n points evenly along a smooth curve through P (any number of columns, distance by the first three)"""
    P = np.asarray(P, float); A = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(A) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False): a, b, c, d = A[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.array(o + [P[-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o[:, :3], axis=0), axis=1))]; t = np.linspace(0, s[-1], n) if np.isscalar(n) else np.asarray(n) * s[-1]
    return np.stack([np.interp(t, s, o[:, i]) for i in range(o.shape[1])], 1), s[-1]
def ramp(cols, t): x = np.linspace(0, 1, len(cols)); return np.stack([np.interp(t, x, [c[i] for c in cols]) for i in range(3)], -1)

FLAME, METAL = (.70, 0, .99, .60), (.70, .64, .99, .99)        # places on the sheet of body_2; the head fills the rest
def lock(m, pts, wide, thick, side, cols, n=4, sides=4, reg=FLAME, tip=True):
    """a flame, hair lock, horn or claw: a strand with a flat (4 sides) or round section; side: direction of its width; cols: colours from foot to tip"""
    C, L = spline(pts, n + 1); t = np.linspace(0, 1, n + 1); w = np.interp(t, np.linspace(0, 1, len(wide)), wide); h = np.interp(t, np.linspace(0, 1, len(thick)), thick); T = unit(np.gradient(C, axis=0)); s = unit(np.asarray(side, float) - T * (T @ np.asarray(side, float))[:, None]); b = np.cross(T, s)
    if tip: w[-1] = h[-1] = 0
    a = np.linspace(0, 2 * math.pi, sides + 1); P = C[:, None] + s[:, None] * (np.cos(a)[None, :, None] * w[:, None, None]) + b[:, None] * (np.sin(a)[None, :, None] * h[:, None, None])
    x0, y0, x1, y1 = reg; u = x0 + (x1 - x0) * (.5 + .46 * np.cos(a)); U = np.stack(np.broadcast_arrays(u[None], (y1 - (y1 - y0) * (.02 + .96 * t))[:, None]), -1); K = ramp(cols, t)
    if sides == 4 and reg == FLAME: m.grid(P[:, :3], U[:, :3], K); m.grid(P[:, 2:], U[:, 2:], K)        # two faces meeting at a sharp edge
    else: m.grid(P, U, K)

# ---- body and legs: one picture of scales that repeats along the way, back in the middle, belly plates at both edges ----
def scale_sheet(n=1024, rows=8, cols=12):
    rng = np.random.default_rng(4); y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n, (y + .5) / n; a, b = v * rows, u * cols; H = np.zeros((n, n)); R = np.ones((n, n)); G = np.zeros((n, n))      # R: 0 middle .. 1 rim of the scale, G: from root to tip
    for j in (0, 1):                                           # scales lie like roof tiles, tips towards the tail (down the picture)
        k = np.floor(a) - j; off = np.mod(k, 2) * .5; d = b - np.round(b - off) - off; q = a - k; tip = 1.0 + .5 * np.sqrt(np.clip(1 - (d * 2) ** 2, 0, 1)); ok = q < tip; e = np.clip((tip - q) * (1.15 - 1.3 * np.abs(d)) / .5, 0, 1); H = np.where(ok, 6 + 16 * q / 1.45 * np.sqrt(np.clip(e * 3, 0, 1)) + 5 * np.exp(-(d / .06) ** 2) * sm(1.2, .5, q), H); R = np.where(ok, 1 - e, R); G = np.where(ok, q / 1.45, G)
    var = noise(n, n, 60, rng)
    dark, mid, light, rim = map(lin, ('#04382a', '#086b40', '#1c9a5c', '#e2bf5e')); g = G[..., None]; C = dark * (1 - sm(0, .55, g)) + mid * sm(0, .55, g); C = C + (light - C) * sm(.45, .95, g) * .75; C = C * (1 + .5 * var[..., None]); w = (sm(.68, .80, R) * sm(1.0, .97, R))[..., None]; C = C * (1 - .85 * w) + rim * .85 * w
    e = np.minimum(u, 1 - u); p = np.mod(a, 1); belly = sm(.135, .125, e); bh = 20 * np.sin(np.clip(p, 0, 1) * math.pi) ** .45; bc = lin('#f3d27a') * (.35 + .65 * np.sin(p * math.pi) ** .5)[..., None] * (1 + .3 * var[..., None]); H = H * (1 - belly) + belly * bh
    edge = np.exp(-((e - .14) / .011) ** 2); H += edge * 16; C = C * (1 - belly[..., None]) + bc * belly[..., None]; C = C * (1 - edge[..., None]) + lin('#e9a32c') * edge[..., None]
    H2 = np.vstack([H[-32:], H, H[:32]]); N = normal(blur(H2, 1), .55)[32:-32]; return C, N
srgb = lambda C: 255 * np.where(np.clip(C, 0, 1) <= .0031308, np.clip(C, 0, 1) * 12.92, 1.055 * np.clip(C, 1e-6, 1) ** (1 / 2.4) - .055)

SPINE = [(1.86, 1.36, 0, .17, .19), (2.02, 1.20, .02, .20, .22), (2.28, 1.09, .05, .255, .27), (2.62, 1.21, .06, .30, .32), (3.02, 1.335, .02, .32, .345), (3.45, 1.23, -.05, .325, .34), (3.90, .97, -.11, .315, .325), (4.40, .66, -.14, .295, .30), (4.90, .43, -.11, .27, .27), (5.40, .325, -.03, .245, .245), (5.90, .37, .06, .21, .21), (6.40, .57, .09, .17, .17), (6.85, .80, .05, .13, .13), (7.18, .965, 0, .085, .09)]      # x, y, z, half width, half height
def tube(m, pts, n, sides, up, vk=1.0, twist=0, shade=(1, 1), under=.62):
    """scaled strand: pts (x, y, z, half width, half height); up: which way its back faces"""
    C, L = spline(pts, n); P, w, h = C[:, :3], C[:, 3], C[:, 4]; T = unit(np.gradient(P, axis=0)); up = np.broadcast_to(np.asarray(up, float), T.shape); s = unit(np.cross(T, up)); b = np.cross(s, T); a = np.linspace(-math.pi, math.pi, sides + 1)
    sy = np.where(np.cos(a) < 0, .9, 1); Q = P[:, None] + s[:, None] * (np.sin(a)[None, :, None] * w[:, None, None]) + b[:, None] * ((np.cos(a) * sy)[None, :, None] * h[:, None, None])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) / (.5 * (w[1:] + w[:-1] + h[1:] + h[:-1]) / 2))]; v = d * vk / 4.2; U = np.stack(np.broadcast_arrays((a / (2 * math.pi) + .5)[None], v[:, None]), -1); sh = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(shade)), shade)
    K = sh[:, None] * (under + (1 - under) * (.5 + .5 * np.cos(a)) ** .8)[None]; m.grid(Q, U, K[..., None] * np.ones(3)); return P, T, b, s, h, w

def leg(m1, m2, root, z, k, mid, reach=0):
    """bent leg with thigh, elbow flame and four clawed toes; k: size; reach: the paw is lifted forward"""
    X = lambda x, y, zz=0: V(root[0] + x * k, root[1] + y * k, z * (1 + zz)); H = root[1] / k                     # the ground is at y -H
    if reach: J = [(.06, .10, -.12, .13, .20), (.10, -.10, .08, .145, .21), (.12, -.34, .12, .105, .145), (.02, -.50, .10, .075, .09), (-.20, -.44, .10, .070, .08), (-.42, -.36, .10, .066, .068), (-.50, -.35, .10, .030, .022)]
    else: J = [(.00, .10, -.12, .13, .22), (.04, -.12, .08, .15, .23), (.14, -.38, .12, .11, .155), (.20, -.56 * H / 1.0, .10, .078, .095), (.10, -.76 * H, .10, .066, .075), (.02, -.90 * H, .10, .066, .070), (-.05, -.955 * H, .10, .035, .022)]
    pts = [(*X(x, y, zz), w * k, h * k) for x, y, zz, w, h in J]; up = V(1, .0, 0) if not reach else V(.35, 1, 0) * 1.0
    up = np.array([V(.5, .1, 0)] * 99)[:(5 if mid else 8)] if not reach else np.stack([ramp([V(1, .1, 0), V(1, -.2, 0), V(.3, -1, 0), V(.1, -1, 0)], t) for t in np.linspace(0, 1, 5 if mid else 8)]); P, T, *_ = tube(m1, pts, 5 if mid else 8, 5 if mid else 7, up, 1.0, shade=(.75, 1, 1, .9), under=.8)
    e = X(*J[3][:3]) + V(.05 * k, 0, 0); lock(m2, [e, e + V(.16, .05, 0) * k, e + V(.30, .22, .02) * k], (.085 * k, .07 * k, .02), (.03 * k, .025 * k, .01), (.3, 1, 0), (RED, ORANGE, YELLOW), 2 if mid else 3)
    c = X(*J[-1][:3]); n = 3
    for i, a in enumerate((-32, 0, 32) if mid else (-42, -14, 14, 42)):   # toes: green root, gold talon curving to the ground
        a = math.radians(a); d = V(-math.cos(a), 0, math.sin(a)); r = k
        if reach: Q = [c - d * .05 * r, c + d * .13 * r + V(0, .055, 0) * r, c + d * .24 * r + V(0, .01, 0) * r, c + d * .30 * r + V(0, -.10, 0) * r]
        else: Q = [c - d * .05 * r + V(0, .01, 0) * r, c + d * .13 * r + V(0, .055, 0) * r, c + d * .24 * r + V(0, .03, 0) * r, c + d * .31 * r]; Q[-1][1] = .0
        lock(m2, Q, (.042 * r, .040 * r, .030 * r, .01), (.045 * r, .042 * r, .032 * r, .01), (d[2], 0, -d[0]), (lin('#0f8a50'), lin('#35a060'), GOLD, YELLOW), n, 4, METAL)
    b = c + V(.05, .02, 0) * k; Q = [b, b + V(.10, .05, 0) * k, b + V(.19, -.03 if not reach else -.05, 0) * k]; Q[-1][1] = max(Q[-1][1], .0); lock(m2, Q, (.035 * k, .03 * k, .01), (.035 * k, .03 * k, .01), (0, 0, 1), (lin('#0f8a50'), GOLD, YELLOW), 2, 4, METAL)

# ---- head: distance shapes; f forward, u up, s to the side (symmetric), 1 = .86 m ----
def ell(p, c, r): q = p - V(*c); r = V(*r); a = np.linalg.norm(q / r, axis=-1); b = np.linalg.norm(q / r ** 2, axis=-1); return a * (a - 1) / np.maximum(b, 1e-9)
def cap(p, a, b, ra, rb): a, b = V(*a), V(*b); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def strand(p, P, R): return np.min([cap(p, P[i], P[i + 1], R[i], R[i + 1]) for i in range(len(P) - 1)], 0)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def parts(p):
    p = p * V(1, 1, 1); p = np.stack([p[..., 0], p[..., 1], np.abs(p[..., 2])], -1); q = p * V(1, 1.12, .95); D = {}
    skin = smin(ell(p, (0, .05, 0), (.26, .22, .20)), cap(q, (.10, .085, 0), (.58, .075, 0), .165, .125), .10); skin = smin(skin, cap(p, (0, .0, 0), (-.32, -.06, 0), .20, .20), .08); skin = smin(skin, strand(p, [(.08, .22, 0), (.30, .20, 0), (.54, .17, 0)], (.05, .045, .035)), .05)
    skin = smin(skin, ell(p, (-.03, -.06, .14), (.16, .16, .10)), .06)
    jaw = smin(cap(p * V(1, 1.2, 1), (-.02, -.19, 0), (.47, -.38, 0), .115, .085), ell(p, (.50, -.31, 0), (.085, .065, .095)), .06)
    mouth = np.maximum(ell(p, (.44, -.125, 0), (.42, .085, .30)), -(p[..., 0] + .0)); c = math.cos(.18), math.sin(.18); r = p - V(.40, -.115, 0); r = np.stack([r[..., 0] * c[0] - r[..., 1] * c[1], r[..., 0] * c[1] + r[..., 1] * c[0], r[..., 2]], -1); mouth = ell(r, (0, 0, 0), (.42, .080, .40))
    skin = smin(skin, jaw, .05); D['mouth'] = -mouth; skin = -smin(-skin, mouth, .02)
    D['nose'] = -smin(-ell(p, (.635, .125, .055), (.090, .080, .075)), ell(p, (.715, .125, .080), (.035, .026, .026)), .02)
    D['lip'] = strand(p, [(.02, -.07, .185), (.22, -.035, .185), (.45, -.005, .150), (.64, .045, .075), (.68, .06, 0)], (.022, .034, .034, .034, .034))
    D['lip2'] = strand(p, [(.02, -.12, .165), (.24, -.215, .13), (.47, -.265, .088), (.565, -.275, 0)], (.022, .028, .028, .028))
    skin = -smin(-skin, ell(p, (.235, .16, .195), (.085, .062, .05)), .04)
    D['brow'] = strand(p, [(.37, .185, .085), (.27, .245, .145), (.13, .285, .185), (-.06, .37, .245)], (.030, .046, .038, .010)); D['lid'] = strand(p, [(.32, .11, .150), (.24, .088, .178), (.15, .11, .185)], (.018, .024, .016)); D['eye'] = ell(p, (.235, .158, .140), (.066, .060, .066)); D['skin'] = skin; return D
def sdf(p, D=None): D = D or parts(p); d = D['skin']; [d := smin(d, D[k], w) for k, w in (('nose', .03), ('lip', .02), ('lip2', .02), ('brow', .015), ('lid', .012), ('eye', .004))]; return d
def fine(p):
    """small carving that only shows in the pictures: folds over the snout, scales on the cheek, strokes in the brow"""
    f, u, s = p[..., 0], p[..., 1], np.abs(p[..., 2]); D = parts(p); on = lambda d: sm(.012, .0, d); h = .0035 * np.cos((f * 1.0 + .35 * s) * 95) * sm(.30, .36, f) * sm(.62, .56, f) * sm(.09, .13, u)
    a, b = f * 21, np.arctan2(u + .02, s + .02) * 5.2; k = np.floor(a); d = b - np.round(b - np.mod(k, 2) * .5) - np.mod(k, 2) * .5; q = 1 - (a - k); h = h + (.007 * (1 - np.hypot(d * 1.5, q - .25)).clip(0, 1)) * sm(.13, .06, f) * sm(.02, .04, D['brow']); h = h * sm(.0, .012, D['eye']) * sm(.0, .008, np.minimum(D['lip'], D['lip2']))
    return h + .0014 * np.sin((u * 1.4 + s - f * .5) * 95) * on(D['brow'])
def grad(fn, p, e=.0025): return unit(np.stack([fn(p + d) - fn(p - d) for d in np.eye(3) * e], -1))
def skin_colour(p):
    D = parts(p); f, u, s = p[..., 0], p[..., 1], np.abs(p[..., 2]); C = lin('#118a50') * np.ones(p.shape); k = lambda w: np.clip(w, 0, 1)[..., None]; mix = lambda C, c, w: C * (1 - k(w)) + c * k(w)
    C = mix(C, lin('#3cc67c'), sm(.05, .28, u) * .55 + sm(.35, .6, f) * .35); C = mix(C, lin('#f0cf7c'), sm(-.19, -.25, u) * sm(-.02, .06, f)); C = mix(C, WINE, sm(.016, .004, np.abs(D['mouth'] + 0)) + (D['mouth'] > 0) * 1.0); C = mix(C, lin('#63d796'), sm(.012, 0, D['nose']) * .8); C = mix(C, lin('#071a10'), sm(.036, .026, np.linalg.norm((p - V(.718, .125, 0)) * V(1, 1.3, 1) - np.stack([s * 0, s * 0, np.sign(p[..., 2] + 1e-9) * .080], -1), axis=-1)))
    C = mix(C, lin('#e8482a'), sm(.006, 0, np.minimum(D['lip'], D['lip2']))); C = mix(C, lin('#ffd772'), sm(.006, 0, D['brow'])); C = mix(C, lin('#f2a52c'), sm(.006, 0, D['lid'])); eye = sm(.005, 0, D['eye']); C = mix(C, lin('#fff8e6'), eye)
    d = np.linalg.norm(p - V(.262, .163, 0) - np.stack([s * 0, s * 0, np.sign(p[..., 2] + 1e-9) * .200], -1), axis=-1); C = mix(C, lin('#e08a10'), eye * sm(.044, .039, d)); return mix(C, lin('#080403'), eye * sm(.028, .023, d))

def head_mesh(tris):
    """half a head (s >= 0): points, triangles, picture coordinates"""
    import bpy, xatlas; from skimage.measure import marching_cubes
    st = .011; F, U, S = np.arange(-.30, .80, st), np.arange(-.46, .44, st), np.arange(0, .34, st); A = sdf(np.stack(np.meshgrid(F, U, S, indexing='ij'), -1)); X, T, *_ = marching_cubes(A, 0, spacing=(st,) * 3); X = X + V(F[0], U[0], 0)
    me = bpy.data.meshes.new('h'); me.from_pydata(X.tolist(), [], T.tolist()); o = bpy.data.objects.new('h', me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = tris / len(T); md.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); X = np.array([v.co[:] for v in e.vertices]); T = np.array([p.vertices[:] for p in e.polygons]); X[X[:, 2] < st * .8, 2] = 0; bpy.data.objects.remove(o)
    fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); g = grad(sdf, X[T].mean(1)); w = (fn * g).sum(1) < 0; T[w] = T[w][:, ::-1]
    at = xatlas.Atlas(); at.add_mesh(X.astype(np.float32), T.astype(np.uint32)); po = xatlas.PackOptions(); po.padding = 6; po.resolution = 512; at.generate(xatlas.ChartOptions(), po); vm, T2, uv = at[0]; print('head', len(T2), 'x 2 triangles, atlas', at.width, at.height); s = max(at.width, at.height); return X[vm], T2.astype(int), uv * np.array([at.width, at.height]) / s
def bake(X, T, UV, n):
    """colour and normal sheet, n x n; UV already on the sheet"""
    N0 = grad(sdf, X); C = np.zeros((n, n, 3)); N = np.zeros((n, n, 3)); N[..., 2] = 1; got = np.zeros((n, n), bool)
    for t in T:
        a, b, c = UV[t] * n; lo = np.maximum(np.floor(np.min([a, b, c], 0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(np.max([a, b, c], 0)).astype(int) + 1, n); y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; q = np.stack([x + .5, y + .5], -1); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        l1 = ((q[..., 0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (q[..., 1] - a[1])) / d; l2 = ((b[0] - a[0]) * (q[..., 1] - a[1]) - (q[..., 0] - a[0]) * (b[1] - a[1])) / d; L = np.stack([1 - l1 - l2, l1, l2], -1); ok = L.min(-1) > -.02
        if not ok.any(): continue
        L = L[ok]; P = L @ X[t]; M = unit(L @ N0[t]); 
        for _ in range(3): P = P - np.clip(sdf(P), -.02, .02)[:, None] * grad(sdf, P)
        G = grad(lambda p: sdf(p) - fine(p), P, .0018); e1, e2 = X[t[1]] - X[t[0]], X[t[2]] - X[t[0]]; du1, dv1 = (b - a) / n; du2, dv2 = (c - a) / n; det = du1 * dv2 - du2 * dv1; tu, tv = unit((e1 * dv2 - e2 * dv1) / det), unit((e2 * du1 - e1 * du2) / det)
        k = np.stack([G @ tu, -(G @ tv), (G * M).sum(1)], -1); k[:, 2] = np.maximum(k[:, 2], .25); ao = np.clip(1 - 2.6 * sum((h - sdf(P + G * h)) * w for h, w in ((.03, 2.2), (.07, 1.2), (.14, .5))), .25, 1); fl = np.clip(fine(P) / .006, -1, 1)
        yy, xx = y[ok], x[ok]; C[yy, xx] = skin_colour(P) * ao[:, None] * (1 + .35 * fl[:, None]); N[yy, xx] = unit(k); got[yy, xx] = True
    for _ in range(8):                                         # let the colours run over the seams
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)): g2 = np.roll(got, sh, ax) & ~got; C[g2] = np.roll(C, sh, ax)[g2]; N[g2] = np.roll(N, sh, ax)[g2]; got |= g2
    # flames and horns: light strokes, coloured by the corners
    y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n, (y + .5) / n
    for (x0, y0, x1, y1), amp, q, w in ((FLAME, 5, 26, 2.2), (METAL, 2, 0, 26)):
        r = (u > x0 - .008) & (v > y0 - .008) & (u < x1 + .008) & (v < y1 + .008); a, b = (u - x0) / (x1 - x0), (y1 - v) / (y1 - y0); h = np.cos((a - .5) * q * (1 - .35 * b)) if q else np.cos(b * w * 6.28) * sm(1, .5, b); H = h * amp * n / 1024; nn = normal(np.where(r, H, 0), 1.0); C[r] = (.86 + .14 * h)[r][:, None] * V(1, 1, 1); N[r] = nn[r]
    return C, N

HEAD = .665                                                    # share of the sheet's width the head's pieces take
def dragon(mid, half):
    a, b = Mesh(), Mesh(); n = 22 if mid else 32; P, T, up, s, h, w = tube(a, SPINE, n, 7 if mid else 11, (0, 1, 0), 1.0)
    # crest of flames from the neck to the tail
    Q, L = spline(SPINE, 400); t0 = unit(np.gradient(Q[:, :3], axis=0)); k = 15 if mid else 22
    for i in range(k):
        t = .075 + .895 * (i / (k - 1)) ** .92; j = int(t * 399); c, d = Q[j, :3], t0[j]; e = unit(V(0, 1, 0) - d * d[1]); r = Q[j, 4]; H = (.15 + .72 * r) * (1 if i % 2 else 1.18) * (.75 if i == 0 else 1); W = (.105 + .20 * r) * (1.35 if mid else 1); o = c + e * r * .74
        top = min(H, (2.075 - o[1] - .02) / max(e[1], .3)); lock(b, [o - d * .02, o + e * top * .5 + d * W * .35, o + e * top + d * W * 1.55], (W, W * .72, .01), (.045 * (r + .1) / .3, .03 * (r + .1) / .3, .005), d, (RED * .75, RED, ORANGE, YELLOW), 2 if mid else 3)
    # tail: a fan of flames
    c, d = Q[-1, :3], t0[-1]; u = unit(V(0, 1, 0) - d * d[1])
    for x, y, l, wd in ((1, .0, .56, .085), (.86, .50, .47, .07), (.86, -.50, .42, .065)) + (() if mid else ((.60, .85, .34, .05), (.60, -.85, .30, .05))): f = d * x + u * y; lock(b, [c - d * .06, c + f * l * .45 + d * .02, c + f * l * .8 + u * .06, c + f * l + u * .16 * l / .5], (.035, wd, wd * .7, .01), (.035, .03, .02, .005), u * x - d * y, (RED, RED, ORANGE, YELLOW), 3)
    # legs: near one in front reaches for the pearl, three stand on the ridge
    leg(a, b, (2.36, 1.02), .24, .80, mid, 1); leg(a, b, (2.52, 1.02), -.21, .92, mid); leg(a, b, (3.98, .84), .20, .84, mid); leg(a, b, (4.10, .78), -.27, .80, mid)
    # head
    O, S, tilt = V(1.80, 1.39, 0), .86, math.radians(-6); c, q = math.cos(tilt), math.sin(tilt)
    def at(p): p = np.asarray(p, float); f, u = p[..., 0] * c - p[..., 1] * q, p[..., 0] * q + p[..., 1] * c; return O + S * np.stack([-f, u, p[..., 2]], -1)
    dr = lambda n: at(n) - at(np.zeros(3)); X, F, UV = half; N = grad(sdf, X)
    for z in (1, -1): Y, M = X * V(1, 1, z), N * V(1, 1, z); b.add(at(Y), dr(M), UV, V(1, 1, 1), F[:, ::-1] if z > 0 else F)
    m = mid
    for z in (1, -1):
        g = lambda pts: [at((f, u, s * z)) for f, u, s in pts]; side = lambda v: dr(V(v[0], v[1], v[2] * z))
        lock(b, g([(.03, .24, .10), (-.10, .40, .14), (-.28, .50, .17), (-.46, .60, .16)]), (.050 * S, .040 * S, .028 * S, .01), (.050 * S, .040 * S, .028 * S, .01), side((0, 0, 1)), (GOLD * .7, GOLD, YELLOW, CREAM), 3 if m else 5, 4 if m else 5, METAL)
        lock(b, g([(-.17, .44, .15), (-.20, .56, .19), (-.27, .66, .21)]), (.028 * S, .022 * S, .01), (.028 * S, .022 * S, .01), side((0, 0, 1)), (GOLD, YELLOW, CREAM), 2 if m else 3, 4, METAL)
        lock(b, g([(-.06, .16, .19), (-.16, .22, .29), (-.30, .27, .36)]), (.05 * S, .065 * S, .01), (.02 * S, .02 * S, .005), side((0, 1, 0)), (lin('#118a50'), lin('#3cc67c'), lin('#9fe6b8')), 2 if m else 3, 4)
        # mane: flames thrown back from cheek, ear and crown
        M = [(.27, .13, -.52, .50, .20, .085), (.13, .20, -.60, .28, .33, .10), (-.02, .22, -.58, .07, .40, .10), (-.15, .20, -.50, -.13, .37, .095), (-.24, .13, -.36, -.33, .27, .08)] + ([] if m else [(.20, .15, -.44, .40, .27, .06), (.05, .20, -.48, .17, .42, .06), (-.10, .20, -.42, -.03, .42, .06)])
        for i, (u0, s0, f1, u1, s1, wd) in enumerate(M): A, B = V(-.05, u0, s0), V(f1, u1, s1); mm = (A + B) / 2 + V(.02, -.05 if u1 > 0 else .02, .05); lock(b, g([A, mm, B * .4 + mm * .6 + V(-.05, .0, 0), B + V(0, .06, 0)]), (.05 * S, wd * S, wd * .8 * S, .01), (.03 * S, .035 * S, .025 * S, .005), side(np.cross(B - A, V(0, .25, 1))), (WINE, RED, ORANGE, YELLOW) if i < 5 else (RED, ORANGE, YELLOW, YELLOW), 3)
        lock(b, g([(.62, .06, .115), (.70, -.02, .20), (.64, -.14, .27), (.66, -.25, .31)]), (.014 * S, .012 * S, .010 * S, .003), (.014 * S, .012 * S, .010 * S, .003), side((0, 0, 1)), (GOLD, YELLOW, YELLOW, CREAM), 2 if m else 4, 3, METAL)
        for f, u, s, l in ((.585, .01, .085, -.125), (.42, -.02, .140, -.075), (.485, -.255, .075, .115)) + (() if m else ((.29, -.045, .160, -.06), (.36, -.225, .105, .06))): lock(b, g([(f, u, s), (f + .012, u + l * .6, s + .004), (f - .012, u + l, s)]), (.020 * S, .015 * S, 0), (.020 * S, .015 * S, 0), side((1, 0, 0)), (CREAM, CREAM, CREAM), 1 if m else 2, 3 if m else 4, METAL)
        lock(b, g([(.36, -.33, .05), (.30, -.46, .08), (.18, -.56, .09)]), (.03 * S, .045 * S, .01), (.02 * S, .02 * S, .005), side((1, 0, 0)), (RED, ORANGE, YELLOW), 2 if m else 3)
    g = lambda pts: [at(p) for p in pts]; lock(b, g([(.48, -.35, 0), (.45, -.48, 0), (.36, -.60, 0)]), (.04 * S, .05 * S, .01), (.025 * S, .025 * S, .005), dr(V(1, 0, 0)), (RED, ORANGE, YELLOW), 2 if m else 3)
    lock(b, g([(.12, -.17, 0), (.34, -.19, 0), (.52, -.15, 0), (.64, -.18, 0)]), (.06 * S, .065 * S, .05 * S, .01), (.02 * S, .02 * S, .015 * S, .005), dr(V(0, 0, 1)), (WINE, lin('#d8323c'), lin('#f0606a')), 2 if m else 4, 4, METAL)
    return a, b
def both(m):
    """the dragon and its mirror image"""
    v, i = m.done(); w = v.copy(); w[:, [0, 3]] *= -1; o = Mesh(); [o.add(x[:, :3], x[:, 3:6], x[:, 6:8], x[:, 8:], t) for x, t in ((v, i), (w, i[:, ::-1]))]; return o

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else DIR; SC, SN = scale_sheet()
    for name, mid, tris, px, q in (('ridge_dragons', 0, 350, 512, (74, 76)), ('ridge_dragons_mid', 1, 140, 256, (72, 72))):
        X, F, UV = head_mesh(tris); k = HEAD / max(UV[:, 0].max(), 1e-6); k = min(k, .99 / UV[:, 1].max()); UV = UV * k + .003; a, b = dragon(mid, (X, F, UV)); C, N = bake(X, F, UV, 1024); s = f'{DIR}/{name}.glb'; j = lambda N: N * 127.5 + 127.5
        print('one dragon: scales', sum(map(len, a.I)), 'rest', sum(map(len, b.I))); write(s, f'{out}/{name}.glb', {'body_1': both(a), 'body_2': both(b)}, {1: jpg(srgb(SC), px // 2, q[0]), 2: jpg(j(SN), px // 2, q[1]), 3: jpg(srgb(C), px, q[0]), 4: jpg(j(N), px, q[1])})
if __name__ == '__main__': main()
