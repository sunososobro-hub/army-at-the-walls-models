"""The same person some days dead: only the colour picture is painted anew, so the body, its clothes and its other pictures stay as they are."""
import numpy as np, cv2
from ink import *
import ink
BLOOD, OLD = col(70, 10, 8), col(38, 14, 10)
def stains(h, w, k, amount, seed_):
    """wet blotches with drops around them: 0..1"""
    ink.seed(seed_); b = sm(1.9 - amount, 2.5 - amount, fbm(h, w, 34 * k) + .35 * fbm(h, w, 8 * k)); r = np.random.default_rng(seed_); d = np.zeros((h, w), np.float32)
    for _ in range(int(14 * amount)):                                                 # splashes: a few drops thrown the same way
        X, Y, a = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 6.3)
        for t in r.random(int(r.integers(3, 14))) ** 1.5: x, y = X + np.cos(a) * t * 90 * k + r.normal(0, 9 * k), Y + np.sin(a) * t * 90 * k + r.normal(0, 9 * k); q = (.5 + 3.2 * r.random() ** 3) * k; cv2.ellipse(d, (int(x), int(y)), (max(1, int(q * 1.5)), max(1, int(q))), np.degrees(a), 0, 360, 1., -1, cv2.LINE_AA)
    return np.clip(b + d, 0, 1)
def veins(h, w, k): return np.exp(-(fbm(h, w, 30 * k) / .045) ** 2) * sm(-.3, 1., fbm(h, w, 60 * k)) + .6 * np.exp(-(fbm(h, w, 14 * k) / .05) ** 2) * sm(.2, 1.2, fbm(h, w, 50 * k))
def paint(CO, reg, S, mouth, eyes, uv, seed_=1):
    """mouth, eyes: points on the head; uv(points) -> 0..1 on the head's picture"""
    A = CO.copy(); k = S / 2048; ink.seed(seed_)
    for q, (x, y, w, h) in reg.items():
        s = np.s_[y:y + h, x:x + w]; a = A[s]
        if q in ('head', 'arm', 'hand'):
            lum = a.mean(-1, keepdims=True); pale = lum * col(236, 246, 214) * 1.12; b = mix(a, pale, np.full((h, w), .78)); v = veins(h, w, k * (2 if q == 'head' else 1.4)); b = mix(b, b * col(118, 120, 138), .55 * np.clip(v, 0, 1)); rot = sm(.7, 1.9, fbm(h, w, 26 * k * 2)); b = mix(b, b * col(150, 120, 110), .75 * rot); b = mix(b, b * col(120, 126, 96), .5 * sm(.6, 1.7, fbm(h, w, 44 * k * 2)))
            if q == 'head':
                Y, X = np.mgrid[0:h, 0:w]; at = lambda p: uv(np.asarray(p)[None])[0] * [w, h]
                for e in eyes: c = at(e); r = np.hypot((X - c[0]) / (.052 * w), (Y - c[1]) / (.040 * h)); b = mix(b, b * col(92, 70, 74), .85 * sm(1.25, .35, r))
                c = at(mouth); r = np.hypot((X - c[0]) / (.085 * w), (Y - c[1] - .012 * h) / (.040 * h)); drip = np.zeros((h, w), np.float32); rr = np.random.default_rng(seed_)
                for _ in range(16): u = c[0] + rr.normal(0, .035) * w; cv2.line(drip, (int(u), int(c[1])), (int(u + rr.normal(0, 4 * k)), int(c[1] + rr.uniform(.04, .20) * h)), 1., max(1, int(rr.uniform(3, 9) * k)), cv2.LINE_AA)
                m = np.clip(sm(1.3, .5, r + .35 * fbm(h, w, 9 * k)) + gf(drip, 1.2 * k), 0, 1); b = mix(b, mix(np.broadcast_to(OLD, (h, w, 3)), BLOOD, np.clip(.5 + .4 * fbm(h, w, 8 * k), 0, 1)), .88 * m); t = stains(h, w, k * 1.4, .30, seed_ + 5); b = mix(b, OLD, .7 * t)
            else: b = mix(b, mix(np.broadcast_to(OLD, (h, w, 3)), BLOOD, np.clip(.5 + .4 * fbm(h, w, 8 * k), 0, 1)), .85 * stains(h, w, k, 1.0, seed_ + 6))
            A[s] = b
        elif q == 'eye': Y, X = (np.mgrid[0:h, 0:w] + .5) / h * 2 - 1; r = np.hypot(X, Y); b = mix(a, col(186, 190, 176), .62 * sm(.62, .40, r)); b = mix(b, col(176, 120, 104), .5 * sm(.5, 1., r)); A[s] = b
        elif q == 'hair': A[s] = mix(a, a.mean(-1, keepdims=True) * col(200, 186, 160) + .02, np.full((h, w), .5))
        elif q in ('lash',): pass
        else:
            dirt = np.clip(.45 + .4 * fbm(h, w, 50 * k) + .25 * fbm(h, w, 9 * k), 0, 1); b = mix(a, a * col(150, 128, 100), .75 * dirt); t = stains(h, w, k * 1.6, .75 if not q.startswith('jeans') else .45, seed_ + sum(map(ord, q))); wet = np.clip(.5 + .4 * fbm(h, w, 12 * k), 0, 1); b = mix(b, mix(np.broadcast_to(OLD, (h, w, 3)), BLOOD, wet) * 1.15, .86 * t); A[s] = b
    return np.clip(A, 0, 1)
