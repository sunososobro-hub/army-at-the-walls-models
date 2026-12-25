"""The envoys' horse, front and back legs apart: horse_leg_front.glb and horse_leg_back.glb. Run: python3 tools/siege/horse_legs.py [out folder]
Same rules as horse_leg.glb (horse.py): origin = the pivot the game swings (y .82, x +-.17, z +-.58), +z forward, sole at y -.80, one file for left and right.
Front: straight column, flat square knee, bone behind it. Back: gaskin runs backwards, hock with its point and the big tendon, upright cannon under the buttock.
Needs what horse.py needs."""
import os
<<<<<<< HEAD
=======
import where
>>>>>>> origin/main
import numpy as np
from horse import *

def hoof(p, z0, wide, toe):
    """hoof whose coronet starts z0 forward of the pivot; the toe slopes about 50 degrees, the heel follows it"""
    y = p[..., 1]; t = np.clip((-.728 - y) / .071, 0, 1); hx = (.038 + .017 * t) * wide; a, b = z0 - .040 - .002 * t, z0 + .040 + toe * t
    r = np.sqrt((p[..., 0] / hx) ** 2 + ((p[..., 2] - (a + b) / 2) / ((b - a) / 2)) ** 2); d = np.maximum((r - 1) * hx * .9, np.maximum(-.7989 - y, y + .725))
    return smax(d, -ell(p, (0, -.80, z0 - .046), (.010, .040, .020)), .006)                                       # cleft between the heels
def foot(d, p, z, zh, slim):
    """fetlock, feather, sloping pastern and hoof, below a cannon that ends at z"""
    for f, k in [(ell(p, (0, -.628, z + .002), (.034 * slim, .034, .037)), .016), (ell(p, (0, -.640, z - .030), (.019, .026, .020)), .016), (cone(p, (0, -.645, z - .034), .015, (0, -.678, z - .036), .008), .018),
                 (cone(p, (0, -.640, z + .006), .028 * slim, (0, -.728, zh), .034 * slim), .016), (cone(p, (0, -.655, z - .012), .020, (0, -.722, zh - .026), .017), .014)]: d = smin(d, f, k)
    return smin(d, hoof(p, zh, slim, .036), .005)

def front(p):
    q = p; X = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = cone(q, (0, .040, 0), .055, (0, -.13, .004), .049, .95)
    for f, k in [(cone(q, (0, -.12, .004), .050, (0, -.325, .012), .031, .95), .02), (cone(q, (0, .02, .026), .036, (0, -.20, .024), .020), .015),                   # forearm, extensor in front
                 (cone(q, (0, .01, -.028), .038, (0, -.22, -.012), .017), .015), (cone(X, (.026, -.02, .006), .030, (.018, -.24, .010), .013), .012),              # flexors behind, side muscles
                 (ell(q, (0, -.368, .012), (.043, .048, .036)), .014), (ell(X, (.022, -.350, .026), (.021, .025, .018)), .010), (ell(X, (.020, -.388, .024), (.019, .022, .017)), .010), # knee: two rows of bones, flat in front
                 (ell(q, (0, -.350, -.027), (.015, .034, .021)), .022),                                                                                            # bone behind the knee
                 (cone(q, (0, -.40, .010), .029, (0, -.605, .008), .0235, .92), .016), (cone(q, (0, -.385, -.026), .0125, (0, -.62, -.026), .0125), .005)]: d = smin(d, f, k) # cannon, tendon
    d = smax(d, -ell(X, (.040, -.50, -.0125), (.018, .100, .0075)), .008); d = smax(d, -cone(X, (.052, -.03, -.020), .010, (.040, -.24, -.004), .006), .016)           # grooves: bone/tendon, forearm muscles
    return smax(foot(d, q, .006, .034, 1.0), -.7989 - q[..., 1], .001)

HZ = -.135                                                                                                      # how far behind the pivot the hind cannon stands
def back(p):
    q = p; X = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    d = cone(q, (0, .035, .004), .067, (0, -.105, -.040), .054, .92)
    for f, k in [(cone(q, (0, -.09, -.038), .052, (0, -.255, HZ + .024), .030, .90), .02), (cone(q, (0, .0, .034), .038, (0, -.21, HZ + .050), .016), .02),        # gaskin, muscle in front
                 (cone(X, (.028, -.01, -.012), .030, (.014, -.18, -.088), .016), .014), (cone(q, (0, -.01, -.046), .040, (0, -.14, -.106), .018), .02),             # side, calf
                 (cone(q, (0, -.12, -.106), .0135, (0, -.232, HZ - .046), .0125), .008),                                                                            # big tendon to the point of the hock
                 (ell(q, (0, -.240, HZ - .043), (.0165, .024, .018)), .010), (cone(q, (0, -.245, HZ - .040), .016, (0, -.345, HZ - .024), .015), .010),              # point of the hock
                 (ell(q, (0, -.292, HZ + .010), (.037, .050, .036)), .016), (ell(X, (.026, -.275, HZ + .008), (.016, .026, .024)), .010),                           # hock joint
                 (cone(q, (0, -.32, HZ + .004), .032, (0, -.605, HZ + .012), .0245, .88), .018), (cone(q, (0, -.35, HZ - .026), .013, (0, -.62, HZ - .022), .013), .005)]: d = smin(d, f, k)
    web = np.maximum(np.abs(p[..., 0]) - .0075, np.maximum(cone(q, (0, -.13, -.085), .034, (0, -.24, HZ - .020), .034), -.30 - p[..., 1]))
    d = smin(d, web, .010)                                                                                          # thin skin between tendon and gaskin: a hollow, not a hole
    d = smax(d, -ell(X, (.038, -.47, HZ - .010), (.017, .120, .0075)), .008)
    return smax(foot(d, q, HZ + .010, HZ + .038, .95), -.7989 - q[..., 1], .001)

def colour(f, v, n, knee, inner):
    """bay coat, black points that climb higher in front, joints a little lighter, dust from the road on the lower leg, horn with growth rings"""
    x, y, z = v.T; w = np.sin(x * 90 + y * 41) * np.sin(z * 83 - y * 57); mix = lambda c, k, a: c * (1 - a[:, None]) + k * a[:, None]
    c = mix(np.tile(COAT, (len(v), 1)) * (1 + .10 * w)[:, None], COAT * .62, .5 * ss(.2, .9, n[:, 2]) * ss(.0, -.2, y)); c = mix(c, TAN, .45 * ss(-.2, -.9, n[:, 2]) * ss(knee + .02, knee + .16, y))
    c = mix(c, BLACK * 1.15, ss(knee + .12, knee - .05, y + .05 * n[:, 2] + .02 * w)); c = mix(c, BLACK * 2.1, .45 * ss(.055, .0, np.abs(y - knee)) * ss(.2, .8, n[:, 2]))
    c = mix(c, lin('#8a7355'), np.clip(.26 * ss(-.56, -.72, y) * (.6 + .9 * w), 0, 1)); c *= shade(f, v, n, (.010, .025, .05), .72)[:, None]
    horn = lin('#54473a') * (1 + .16 * np.sin((y + .8) * 330))[:, None] * (.75 + .35 * ss(-.80, -.735, y))[:, None]; h = ss(-.722, -.730, y); c = mix(c, horn, h); c = mix(c, lin('#8d775a'), .35 * ss(-.77, -.80, y))
    return np.where((n[:, 1] < -.9)[:, None] & (y < -.79)[:, None], horn * .45, c)

def make(name, f, lo, hi, knee, tris=985):
    v, t, n = carve(f, lo, hi, .003, tris); M = Parts(); M.add(v, n, colour(f, v, n, knee, 0), t); V = v
<<<<<<< HEAD
    M.save(os.path.join(OUT, name + '.glb'), name, (V.min(0), V.max(0)), lambda V: np.stack([.56 + (V[:, 2] + .21) * 1.05, .68 + (V[:, 1] + .8) / .9 * .118], -1))
=======
    M.save(where.put(name, OUT), name, (V.min(0), V.max(0)), lambda V: np.stack([.56 + (V[:, 2] + .21) * 1.05, .68 + (V[:, 1] + .8) / .9 * .118], -1))
>>>>>>> origin/main

if __name__ == '__main__':
    make('horse_leg_front', front, (-.075, -.81, -.09), (.075, .11, .12), -.36)
    make('horse_leg_back', back, (-.075, -.81, -.22), (.075, .12, .11), -.28)
