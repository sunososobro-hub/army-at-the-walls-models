"""blender -b --factory-startup -P base/tools/build_base.py [-- --build power --out <dir>]"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshkit import *

ap = argparse.ArgumentParser(); ap.add_argument('--build', default='normal'); ap.add_argument('--out', default=os.path.join(HERE, '..'))
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
start(); src = body(a.build); arm = rig(); skin_mat = base_mat('Skin'); front = surface(src)


def face():
    """Ears, eyes and brows: rigid on the neck bone."""
    out = []
    def add(name, mat, items, sub=2):
        bm = bmesh.new()
        for c, r in items: ball(bm, c, r, sub)
        out.append(skin(to_object(bm, name, base_mat(mat)), 'neck'))
    S = (-1, 1); ey, ex = 1.758, .034; ez = front(ex, ey)
    add('ears', 'Skin', [((s * .087, 1.75, -.006), (.011, .029, .018)) for s in S])
    add('eyes', 'EyeWhite', [((s * ex, ey, ez - .004), (.0145, .0078, .008)) for s in S])
    add('iris', 'Iris', [((s * ex, ey, ez + .0015), (.0068, .0072, .0036)) for s in S], 1)
    add('brows', 'Hair', [((s * (ex + .002), ey + .021, front(ex, ey + .021)), (.02, .0038, .005)) for s in S], 1)
    return out


def part(name, keep, planes, target, extra=()):
    ob = shell(src, name, skin_mat, planes, keep, target=target, hem=0)
    if extra: ob = join(name, [ob, *extra])
    export(ob, os.path.join(a.out, 'parts', name + '.glb'), arm)


export(None, os.path.join(a.out, 'rig.glb'), arm)
part('body', lambda x, y, z: True, [], 6000, face())
part('head', lambda x, y, z: y > 1.47 and abs(x) < .12, [((0, 1.47, 0), (0, 1, 0)), ((.12, 0, 0), (1, 0, 0)), ((-.12, 0, 0), (1, 0, 0))], 1500, face())
part('arms', lambda x, y, z: abs(x) > ARM_GAP_X and y < 1.38, [((0, 1.38, 0), (0, 1, 0))], 1250)
hair = shell(src, 'hair_short', base_mat('Hair'), [((0, 1.755, 0), (0, 1, -.55))], lambda x, y, z: y > 1.755 + .55 * z, .007, 4, 380, .008)
export(hair, os.path.join(a.out, 'parts', 'hair_short.glb'), arm)
