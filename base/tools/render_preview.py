"""blender -b --factory-startup -P base/tools/render_preview.py -- <manifest.json | part.glb> <out-prefix> [front,side,twist]
Loads the exported .glb files (not the generator's meshes), so it also checks the export."""
import bpy, sys, os, json, math
from mathutils import Euler, Quaternion, Vector
src, out, views = (sys.argv[sys.argv.index('--') + 1:] + ['front,side,twist'])[:3]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
root = os.path.dirname(os.path.abspath(src))
files = [src] if src.endswith('.glb') else [os.path.join(root, p) for p in json.load(open(src))['characters']['player'].values()]
for f in files: bpy.ops.import_scene.gltf(filepath=os.path.abspath(f), bone_heuristic='BLENDER')
rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
for r in rigs:
    r.hide_render = True
    for b in r.data.bones:                                       # contract: identity rest rotation
        assert b.matrix_local.to_quaternion().rotation_difference(rigs[0].data.bones['root'].matrix_local.to_quaternion()).angle < 1e-3, b.name
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
# degrees, (yaw y, pitch x, roll z) in the bone's own glTF axes
SWING = {'pelvis': (45, 0, 0), 'spine': (75, 8, 0), 'neck': (-60, 0, 0), 'shL': (38, -78, 0), 'elL': (0, -25, 0), 'shR': (-22, -62, 0), 'elR': (0, -62, 0),
         'thL': (25, -14, -16), 'knL': (0, 24, 0), 'ftL': (0, -8, 8), 'thR': (20, 4, 16), 'knR': (0, 28, 0), 'ftR': (0, 5, -8)}
def pose(p):
    for r in rigs:
        for b in r.pose.bones:
            y, x, z = (math.radians(v) for v in p.get(b.name, (0, 0, 0))); b.rotation_mode = 'QUATERNION'
            b.rotation_quaternion = Quaternion((0, 1, 0), y) @ Quaternion((0, 0, 1), z) @ Quaternion((1, 0, 0), x)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.5, .49, .45, 1); bg.inputs[1].default_value = .75
for rot, e in (((50, 0, 35), 2.6), ((60, 0, -60), .8)):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = .15; o = bpy.data.objects.new('s', l); o.rotation_euler = [math.radians(v) for v in rot]; sc.collection.objects.link(o)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.05
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 640, 1000
for v in views.split(','):
    pose(SWING if v == 'twist' else {}); a = math.radians({'front': 0, 'side': 90, 'back': 180, 'twist': 20}[v])
    d = Vector((math.sin(a), -math.cos(a), .0)); cam.location = d * 5 + Vector((0, 0, .95)); cam.rotation_euler = Euler((math.pi / 2, 0, a))
    sc.render.filepath = os.path.abspath(f'{out}-{v}.png'); bpy.ops.render.render(write_still=True)
