"""Faces and hands, painted on the shape of the body: pores, lips, brows hair by hair, stubble, bags under the eyes, wrinkles. No photographs."""
import numpy as np, cv2, body as b
from ink import *
import ink
def head_uv(X, y0, y1):
    """round the head like a label, the face larger than the back"""
    th = np.arctan2(X[..., 0], X[..., 2]); return np.stack([.5 + .5 * np.sign(th) * (np.abs(th) / np.pi) ** .72, 1 - (X[..., 1] - y0) / (y1 - y0)], -1)
def hairline(P, ey, sex, recede=0.):
    """metres above (+) or below (-) the line where hair starts"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; th = np.abs(np.arctan2(x, z - .045)); r = np.array([.012, .024, .02, 0, 0, 0, 0, 0, 0, 0]) * recede
    return y - (ey + np.interp(th, [0, .55, .85, 1.02, 1.12, 1.22, 1.42, 1.75, 2.2, np.pi], np.array([.066, .064, .056, .034, .008, -.020, -.022, -.026, -.055, -.062]) + r))
def face(X, F, uv, eyes, ao, size, sex='male', old=0., stubble=.6, brow=1., tone=0., weather=.4, hair=(26, 21, 20), grey=0., recede=0., makeup=0., seed=5):
    """X all points of the body, F, uv (t,3,2 in 0..1) of the head. -> colour, normal, roughness, all size x size"""
    female = sex == 'female'; n = len(X); w = h = size; k = size / 1024; ink.seed(seed); w1, w2 = b.touched('mouth/mouth-lowerlip-volume-incr', n), b.touched('mouth/mouth-upperlip-volume-incr', n)
    A = np.concatenate([X, w1[:, None], w2[:, None], ao[:, None], b.touched('ears/*-ear-scale-incr', n)[:, None], b.touched('eyes/*-eye-bag-incr', n)[:, None]], 1); M, ok, _ = raster(uv * [w, h], A[F], w, h, np.hypot(X[:, 0], X[:, 2])[F]); M = fill(M, ok); P = M[..., :3]; x, y, z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x)
    ex, ey, ez, er = abs(eyes[0][0]), eyes[0][1], eyes[0][2], eyes[2]; lips = np.clip(np.maximum(M[..., 3], M[..., 4]), 0, 1); mc = X[np.maximum(w1, w2) > .6].mean(0); used = X[np.unique(F)]
    front = used[(np.abs(used[:, 0]) < .004) & (used[:, 1] > mc[1] + .012) & (used[:, 1] < ey)]; nt = front[front[:, 2].argmax()]
    D = lambda c, s: np.exp(-(((x - c[0]) / s[0]) ** 2 + ((y - c[1]) / s[1]) ** 2 + ((z - c[2]) / s[2]) ** 2)); D2 = lambda c, s: D(c, s) + D([-c[0], c[1], c[2]], s)
    # skin: even, a little blotchy; red where blood is close, yellower on the forehead
    A_ = mix(np.broadcast_to(col(206, 162, 132), (h, w, 3)), col(188, 141, 112), np.clip(.5 + .22 * fbm(h, w, 60 * k) + .10 * fbm(h, w, 9 * k), 0, 1))
    if female: A_ = mix(A_, col(216, 174, 146), np.full((h, w), .5))
    if tone > 0: A_ = mix(A_, col(158, 112, 84), np.full((h, w), tone))
    if tone < 0: A_ = mix(A_, col(226, 186, 160), np.full((h, w), -tone))
    red = .8 * D(nt, (.016, .014, .03)) + .5 * D2([.042, nt[1] + .004, nt[2] - .03], (.022, .020, .04)) + .6 * M[..., 6] + .25 * D([0, mc[1] - .03, mc[2]], (.02, .014, .04)); A_ = mix(A_, A_ * col(248, 190, 172), np.clip(red * (.55 + .14 * fbm(h, w, 8 * k)), 0, .8))
    A_ = mix(A_, A_ * col(255, 246, 222), .5 * sm(ey + .030, ey + .055, y))
    sock = D2([ex * .95, ey + .002, ez + .012], (.021, .011, .03)); A_ = mix(A_, A_ * col(205, 160, 148), .45 * np.clip(sock, 0, 1)); A_ = mix(A_, A_ * col(188, 150, 146), (.4 + .4 * old) * np.clip(M[..., 7], 0, 1) * sm(ey + .004, ey - .006, y))
    freck = (noise(h, w, 1.6 * k) > 2.7) * sm(.4, 1.4, fbm(h, w, 50 * k)) + (noise(h, w, 2.6 * k) > 3.05); A_ = mix(A_, A_ * col(170, 130, 112), .5 * gf(freck.astype(float), .8 * k))   # a few moles and spots
    tha = np.abs(np.arctan2(x, z)); top = np.interp(tha, [0, .22, .45, .75, 1.05, 1.25, 1.5, 3.2], [nt[1] - .009, nt[1] - .010, mc[1] - .002, mc[1] + .004, mc[1] + .030, ey - .012, ey - .03, mc[1] - .05]) + .0022 * noise(h, w, 5 * k)
    if not female and stubble:
        bd = sm(.003, -.009, y - top) * sm(ey - .185, ey - .125, y) * sm(1.62, 1.25, tha) * (1 - sm(.15, .5, lips)) * np.interp(tha, [0, .5, .9, 1.3], [1, .8, .5, .6]); bd = np.clip(bd, 0, 1) * stubble; A_ = mix(A_, A_ * col(172, 168, 172), .5 * bd * np.clip(.75 + .25 * fbm(h, w, 12 * k), 0, 1)); dots = (ink.rng.random((h, w)) < .10) * bd; A_ = mix(A_, mix(col(44, 36, 34), col(160, 155, 150), np.array(grey)), .5 * gf(dots.astype(float), .6 * k) * 1.7)
    lp = sm(.30, .62, lips); lipc = mix(np.broadcast_to(col(176, 104, 92), (h, w, 3)), col(148, 82, 74), np.clip(.5 + .4 * noise(h, w, (6 * k, 1.2 * k)), 0, 1))
    if female: lipc = mix(lipc, col(182, 74, 76), np.full((h, w), .25 + .45 * makeup))
    A_ = mix(A_, lipc, (.72 if not female else .82) * lp); A_ = mix(A_, col(92, 44, 40), .5 * np.exp(-((y - mc[1] - .0003) / .0009) ** 2) * sm(.026, .018, ax) * (z > mc[2] - .02))
    H = .030 * noise(h, w, 1.1 * k) + .016 * fbm(h, w, 3 * k) + .05 * lp * noise(h, w, (7 * k, .9 * k))
    pore = sm(.3, 1.6, fbm(h, w, 2.2 * k)) * (D2([.03, nt[1] + .006, nt[2] - .02], (.03, .03, .05)) + D(nt, (.02, .02, .03))); H -= .05 * pore
    deep = .45 * old + .08 * sm(.3, 1., weather)
    if deep > .02:
        cr = 0.
        for i, yy in enumerate((ey + .046, ey + .056, ey + .066)): cr = cr + bump(y, yy + .0015 * np.sin(x * 90 + i) - .8 * x * x, .0011) * sm(.048, .02, ax)
        for sx in (1, -1):
            dx = (x - sx * (ex + .02)) * sx
            for i in (-1, 0, 1): cr = cr + np.exp(-((y - ey - .001 - i * .0045 - i * .45 * dx) / .0009) ** 2) * sm(-.001, .002, dx) * sm(.020, .006, dx)
            t = np.clip((nt[1] + .004 - y) / .045, 0, 1); cr = cr + 1.2 * np.exp(-((x - sx * (.017 + .016 * t)) / .0018) ** 2) * ((y < nt[1] + .004) & (y > nt[1] - .04)) * (z > mc[2] - .035); cr = cr + .7 * np.exp(-((y - (ey - .015 - 5 * (x - sx * ex) ** 2)) / .0010) ** 2) * sm(.018, .008, np.abs(x - sx * ex))
        cr = np.clip(gf(cr, .6 * k), 0, 1) * deep; A_ = mix(A_, A_ * col(170, 122, 104), np.clip(1.1 * cr, 0, 1)); H -= .45 * cr
        if old: A_ = mix(A_, A_ * col(196, 160, 136), .5 * old * sm(.6, 1.8, fbm(h, w, 7 * k)))
    # rims of the eyes, lashes' shadow
    eyed = np.minimum(np.linalg.norm(P - eyes[0], axis=-1), np.linalg.norm(P - eyes[1], axis=-1)); up = sm(ey - .0035, ey + .0005, y); A_ = mix(A_, col(48, 30, 26), (.9 if not female else 1.) * sm(er + .0015, er + .0003, eyed) * up); A_ = mix(A_, col(196, 124, 112), .55 * sm(er + .0018, er + .0004, eyed) * (1 - up)); fold = bump(eyed, er + .0052, .0011) * sm(ey + .001, ey + .005, y); A_ = mix(A_, A_ * col(150, 108, 94), .5 * fold); H -= .12 * fold
    if makeup: A_ = mix(A_, col(120, 74, 66), .25 * makeup * sm(er + .006, er + .001, eyed) * up)
    Uv = lambda q: head_uv(np.asarray(q)[None], face.y0, face.y1)[0] * [w, h]; ha = np.zeros((h * 2, w * 2), np.float32); r = np.random.default_rng(seed); zf = lambda X_, Y_: used[np.argmin((used[:, 0] - X_) ** 2 + (used[:, 1] - Y_) ** 2 + 1e3 * (used[:, 2] < .0))][2]
    for sx in (1, -1):
        for _ in range(int((420 if female else 760) * brow)):
            t = r.random() ** .85; bx = .0125 + .0425 * t; by = ey + .0185 + .0052 * np.sin(np.pi * min(t, 1) * .62) - .0045 * max(t - .7, 0) / .3; th = (.0020 if female else .0038) * (1 - .70 * t) * (.55 + .45 * min(t * 6, 1)); o = r.uniform(-1, 1); by += o * th; a = np.radians(58 * (1 - t) ** 2.2 - 6 - o * 20); L = r.uniform(.0045, .0085); q0 = np.array([sx * bx, by, 0]); q1 = q0 + [sx * np.cos(a) * L, np.sin(a) * L * .8, 0]
            for q in (q0, q1): q[2] = zf(q[0], q[1])
            p0, p1 = Uv(q0) * 2, Uv(q1) * 2; cv2.line(ha, tuple(int(v * 16) for v in p0), tuple(int(v * 16) for v in p1), float(r.uniform(.35, .8)), 2 if r.random() < .5 * k + .1 else 1, cv2.LINE_AA, 4)
    ha = cv2.resize(ha, (w, h), interpolation=cv2.INTER_AREA); hc = mix(col(*hair), col(176, 170, 162), np.array(grey)); A_ = A_ + (mix(hc, col(62, 44, 36), np.array(.12 * (1 - grey))) - A_) * np.clip(ha * 1.1, 0, .9)[..., None]; A_ = mix(A_, A_ * col(150, 122, 108), .4 * np.clip(gf(ha, 4 * k) * 1.6, 0, 1))
    line = hairline(P, ey, sex, recede); s = sm(-.004, .007, line + .0035 * noise(h, w, (7 * k, 2 * k))) * (1 - np.clip(gf(b.on_ear(X, P).astype(float), 3 * k), 0, 1)); st = noise(h, w, (14 * k, .8 * k)); hb = mix(np.broadcast_to(hc, (h, w, 3)), hc * (1.7 - .6 * grey) + .02 * (1 - grey), np.clip(.4 + .35 * st, 0, 1)); A_ = mix(A_, hb, .92 * s); H += s * .22 * st
    if weather: dirt = sm(.2, 2., fbm(h, w, 46 * k) + .25 * fbm(h, w, 8 * k)); A_ = mix(A_, A_ * col(190, 164, 140), .5 * weather * dirt * (1 - s))
    A_ *= (.70 + .30 * np.clip(M[..., 5], 0, 1))[..., None]
    ro = np.clip(.58 + .06 * fbm(h, w, 20 * k) - .13 * D(nt, (.02, .03, .03)) - .10 * sm(ey + .03, ey + .05, y) * (1 - s) + .1 * s - .20 * lp - .08 * np.clip(sock, 0, 1), .30, .9); return np.clip(A_, 0, 1), nrm(H, .33 / k), ro, np.clip(M[..., 5], 0, 1), P
def limb(P, ao, tips, knuckles, mm, tone=0., sex='male', old=0., weather=.3):
    """arms and hands: P where every pixel is on the body; tips [(point, along the finger, out of the nail)], knuckles [points]"""
    h, w = P.shape[:2]; k = .5 / mm; A = mix(np.broadcast_to(col(200, 154, 124), (h, w, 3)), col(182, 134, 106), np.clip(.5 + .24 * fbm(h, w, 24 * k) + .12 * fbm(h, w, 5 * k), 0, 1))
    if sex == 'female': A = mix(A, col(214, 172, 144), np.full((h, w), .5))
    if tone: A = mix(A, col(158, 112, 84) if tone > 0 else col(226, 186, 160), np.full((h, w), abs(tone)))
    H = .05 * noise(h, w, 1.1 * k) + .07 * fbm(h, w, (2 * k, 5 * k)); ro = .6 + .05 * fbm(h, w, 12 * k)
    for q in knuckles:
        d = np.linalg.norm(P - q[0], axis=-1); on = ((P - q[0]) @ q[1] > 0); t = np.exp(-(d / q[2]) ** 2) * on; A = mix(A, A * col(238, 182, 166), .55 * t); s = (P - q[0]) @ q[3]; H -= .22 * t * np.abs(np.sin(s * 1500)) ** 3
    if len(knuckles): v = sm(1.1, 1.9, np.abs(fbm(h, w, (30 * k, 9 * k)))); A = mix(A, A * col(214, 214, 218), .25 * v); H += .12 * v
    for p, along, out, wide in tips:
        q = P - p; a = q @ along; o = q @ out; s = q @ np.cross(along, out); on = (o > 0) * sm(1.05, .92, np.sqrt((s / (wide * .78)) ** 2 + (np.minimum(a + wide * .25, 0) / (wide * 1.0)) ** 2)) * (a < wide * 1.15); A = mix(A, col(222, 176, 158), .85 * on); A = mix(A, col(238, 226, 212), .8 * on * sm(wide * .55, wide * .8, a)); A = mix(A, A * .72, np.clip(gf(on, 1.6 * k) - on, 0, 1)); ro = np.where(on > .5, .32, ro); H += .35 * gf(on.astype(float), .8 * k)
    if weather: A = mix(A, A * col(186, 158, 134), .5 * weather * sm(.1, 1.8, fbm(h, w, 20 * k)))
    if old: A = mix(A, A * col(196, 160, 136), .5 * old * sm(.8, 1.8, fbm(h, w, 5 * k)))
    A = A * (.7 + .3 * ao[..., None]); return np.clip(A, 0, 1), nrm(H, mm), np.clip(ro, .25, .9)
