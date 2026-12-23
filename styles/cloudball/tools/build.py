"""blender -b --factory-startup -P styles/cloudball/tools/build.py [-- --build power --out <dir>]
Garments only: body, rig and weights come from base/tools/meshkit.py."""
import sys, os, argparse
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, '..', '..', 'base', 'tools'))
from meshkit import *

ap = argparse.ArgumentParser(); ap.add_argument('--build', default='normal'); ap.add_argument('--out', default=ROOT)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
start(); src = body(a.build); arm = rig()
JERSEY, PANTS = material('Jersey', '#2f5d8c', .75), material('Pants', '#e9e7e1', .8)
TRIM, DARK = material('Trim', '#f1efe9', .7), material('Dark', '#1c1c21', .5)
SOCK, LEATHER, LACE = material('Sock', '#2f5d8c', .8), material('Leather', '#8a5a2b', .6), material('Lace', '#5a3a1c', .7)
UP = (0, 1, 0); at = lambda y: ((0, y, 0), UP)
is_arm = lambda x, y: abs(x) > ARM_GAP_X and y < 1.4
save = lambda ob: export(ob, os.path.join(a.out, 'parts', 'player', ob.name + '.glb'), arm)

# ---- jersey: tucked at the waist, short sleeves, button placket ----
CUFF, HEM, NECK = 1.255, .985, (0, 1.572, 0)
collar = lambda y, z: y + .45 * z
def loose(x, y, z):
    if is_arm(x, y): return .013 + .006 * sm((1.36 - y) / .1)
    o = .013 + .012 * sm((y - 1.) / .05) * sm((1.2 - y) / .12)
    return .008 + (o - .008) * (1 - sm((abs(x) - .15) / .04) * sm((y - 1.2) / .06) * sm((1.46 - y) / .05))   # room under the arm
def jersey_keep(x, y, z): return collar(y, z) < NECK[1] and (y > CUFF if is_arm(x, y) else y > HEM)
NP = (NECK, (0, 1, .45)); more = lambda d: lambda x, y, z: loose(x, y, z) + d
top = shell(src, 'jersey', JERSEY, [at(CUFF), at(HEM), NP], jersey_keep, loose, 6, 1350, 0)   # no hem: trim covers every edge
cuffs = shell(src, 'cuffs', TRIM, [at(CUFF), at(CUFF + .014)], lambda x, y, z: is_arm(x, y) and CUFF < y < CUFF + .014, more(.0025), 0, 180, .014)
neck = shell(src, 'neckband', TRIM, [NP, ((0, NECK[1] - .014, 0), (0, 1, .45))], lambda x, y, z: NECK[1] - .014 < collar(y, z) < NECK[1] and abs(x) < .2,
             more(.005), 0, 300, .017)
W = .0035
placket = shell(src, 'placket', TRIM, [((-W, 0, 0), (1, 0, 0)), ((W, 0, 0), (1, 0, 0)), NP, at(HEM)],
                lambda x, y, z: abs(x) < W and z > 0 and y > HEM and collar(y, z) < NECK[1], more(.0025), 6, 100, .006)
front = surface(top); bm = bmesh.new()
for y in frange(1.08, 1.44, 4): ball(bm, (0, y, front(0, y) + .003), (.0065, .0065, .003), 1)
buttons = skin(to_object(bm, 'buttons', DARK))
save(join('jersey', [top, cuffs, neck, placket, buttons]))

# ---- pants: to mid-calf, belt ----
KNEE, WAIST = .27, 1.02
def baggy(x, y, z): return .013 + .009 * sm((.75 - y) / .3) * sm((y - KNEE) / .08)
legs = lambda x, y: not is_arm(x, y)
pants = shell(src, 'pants', PANTS, [at(KNEE), at(WAIST)], lambda x, y, z: KNEE < y < WAIST and legs(x, y), baggy, 14, 1150)
belt = shell(src, 'belt', DARK, [at(.985), at(1.018)], lambda x, y, z: .985 < y < 1.018 and legs(x, y), .021, 0, 300, .012)
bm = bmesh.new(); bz = surface(belt)(0, 1.0); loft(bm, [(0, y, bz, .02, .005, 6) for y in (.984, 1.019)], n=16)
buckle = skin(to_object(bm, 'buckle', material('Metal', '#b9bcc2', .35)))
save(join('pants', [pants, belt, buckle]))

# ---- socks and shoes ----
sock = shell(src, 'sock', SOCK, [at(.07), at(.32)], lambda x, y, z: .07 < y < .32, .005, 2, 300)
shoe = shell(src, 'shoe', DARK, [at(.098)], lambda x, y, z: y < .098, .011, 3, 500, .01, floor=.006)
sole = shell(src, 'sole', TRIM, [at(.024)], lambda x, y, z: y < .024, .015, 0, 180, .01, floor=0)
save(join('shoes', [sock, shoe, sole]))

# ---- cap: fitted to the shared head ----
TILT = .15; BAND = 1.79
crown = lambda x, y, z: .013 + .012 * sm((y - 1.8) / .06)
cap = shell(src, 'cap', JERSEY, [((0, BAND, 0), (0, 1, -TILT))], lambda x, y, z: y > BAND + TILT * z, crown, 8, 420, .01)
co = [B(v.co) for v in cap.data.vertices]; low = [p for p in co if p.y < BAND + TILT * p.z + .012]
RX, RZ = max(p.x for p in low) - .003, max(p.z for p in low) - .004; topv = max(co, key=lambda p: p.y)
bm = bmesh.new(); NA, NR = 14, 3; grid = {}
for side, dy in ((0, .0), (1, -.005)):
    for i in range(NA + 1):
        u = i / NA * 2 - 1; th = u * 1.12; x0, z0 = RX * math.sin(th), RZ * math.cos(th)
        for r in range(NR + 1):
            t = r / NR; d = .078 * t * math.sqrt(max(0, 1 - abs(u) ** 2.6)); x = x0 * (1 + .04 * t); z = z0 + d
            grid[side, i, r] = bm.verts.new(G(x, BAND + TILT * z0 + .006 - .22 * d - 2.2 * x * x * (.35 + .65 * t) + dy, z))
for i in range(NA):
    for r in range(NR):
        for s in (0, 1): bm.faces.new([grid[s, i, r], grid[s, i + 1, r], grid[s, i + 1, r + 1], grid[s, i, r + 1]])
    bm.faces.new([grid[0, i, NR], grid[0, i + 1, NR], grid[1, i + 1, NR], grid[1, i, NR]])
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
brim = skin(to_object(bm, 'brim', TRIM), 'neck')
bm = bmesh.new(); ball(bm, (topv.x * 0, topv.y, topv.z), (.009, .005, .009), 2); knob = skin(to_object(bm, 'knob', TRIM), 'neck')
save(join('cap', [skin(cap, 'neck'), brim, knob]))

# ---- glove: rigid on handL (the -X hand), palm toward the body ----
X, i = -SH_X, 1; bm = bmesh.new()
ball(bm, (X - .004, .905, .01), (.034, .062, .062))
for z0, z1, ln in ((.045, .062, .125), (.018, .024, .14), (-.01, -.014, .135), (-.036, -.05, .115)):
    chain(bm, [(X - .012, .9, z0), (X - .012, .9 - ln * .55, z1), (X + .016, .9 - ln, z1 * 1.05)], [.021, .02, .0165])
chain(bm, [(X + .004, .93, .05), (X + .012, .885, .092), (X + .026, .835, .108)], [.022, .021, .017])
glove = reduce_to(remesh(to_object(bm, 'glove', LEATHER), .0045, 4), 680)
bm = bmesh.new()                                                            # laced web between thumb and first finger
for y, z0, z1 in ((.862, .066, .096), (.842, .066, .1), (.822, .066, .104), (.802, .066, .104)): chain(bm, [(X + .002, y, z0), (X + .016, y + .004, z1)], [.0062, .0062])
for z in (.076, .09): chain(bm, [(X + .008, .872, z), (X + .01, .792, z)], [.0055, .0055])
web = reduce_to(remesh(to_object(bm, 'web', LACE), .003, 2), 280)
bm = bmesh.new(); loft(bm, [(X, y, .004, .036, .042, 2.2) for y in (.95, .966)], n=24); cuff = to_object(bm, 'strap', LACE)
save(skin(join('glove', [glove, web, cuff]), 'handL'))
