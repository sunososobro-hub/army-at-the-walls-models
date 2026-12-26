import bpy, os, math
from pathlib import Path
from mathutils import Vector
root=Path.cwd(); out=Path('/tmp/dviews');out.mkdir(exist_ok=True)
names=['utility_pole','street_lamp','transformer_box','traffic_light','traffic_cone']
def clear():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for m in list(bpy.data.materials):bpy.data.materials.remove(m)
 for im in list(bpy.data.images):bpy.data.images.remove(im)
def load(p):
 bpy.ops.import_scene.gltf(filepath=str(p)); objs=[o for o in bpy.context.selected_objects if o.type=='MESH']; bounds=[o.matrix_world@Vector(v) for o in objs for v in o.bound_box];return bounds
def bounds(bb):
 lo=Vector(tuple(min(v[i] for v in bb) for i in range(3)));hi=Vector(tuple(max(v[i] for v in bb) for i in range(3)));return (lo+hi)/2,(hi-lo)
def setup(center,size,view):
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 world=scene.world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.34,.39,.44,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65
 scale=max(size);d=Vector(view).normalized();bpy.ops.object.camera_add(location=center+d*scale*2.2);cam=bpy.context.object;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale*1.15;scene.camera=cam
 for loc,power,sz in [((3,-5,5),650,4),((-4,-1,2),350,3),((1,4,5),800,4)]:
  pos=center+Vector(loc)*scale*.35;bpy.ops.object.light_add(type='AREA',location=pos);o=bpy.context.object;o.rotation_euler=(center-pos).to_track_quat('-Z','Y').to_euler();o.data.energy=power*(scale/3)**2;o.data.shape='DISK';o.data.size=sz*scale/3
 scene.view_settings.view_transform='AgX';scene.render.film_transparent=False
 return scene
for name in names:
 old=root/'styles/taiwan/lowpoly/street'/f'{name}.glb';new=root/'styles/taiwan/realistic/street'/f'{name}.glb'
 clear();b1=load(old);clear();b2=load(new);center,size=bounds(b1+b2)
 for p,key,view in [(old,'old',(0.65,-1,.30)),(new,'new',(0.65,-1,.30)),(new,'front',(0,-1,.05)),(new,'side',(1,0,.15)),(new.with_name(name+'_mid.glb'),'mid',(.65,-1,.30)),(new.with_name(name+'_far.glb'),'far',(.65,-1,.30))]:
  clear();load(p);sc=setup(center,size,view);sc.render.filepath=str(out/f'{name}_{key}.png');bpy.ops.render.render(write_still=True)
