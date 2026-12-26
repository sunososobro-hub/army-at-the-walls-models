"""Original CC0 Taiwanese street props. Blender 4.3: blender -b -t 7 -P tools/street/realistic_d.py
Builds three independently usable LODs, UV-baked base color, tangent normal and ORM (AO/R/M).
Blender Z-up is exported as glTF Y-up; local -Y faces glTF +Z.
"""
import bpy, math, os, json, random, struct
from pathlib import Path
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'styles/taiwan/realistic/street'
OUT.mkdir(parents=True,exist_ok=True)
random.seed(42)
SPECS={
 'concrete':((.34,.34,.32),(.56,.55,.51),.88,0,85,.08,.007),
 'zinc':((.31,.34,.35),(.58,.60,.60),.43,.83,68,.14,.002),
 'rust':((.18,.072,.024),(.36,.19,.09),.82,.22,82,.15,.003),
 'black':((.025,.027,.025),(.07,.075,.07),.78,0,120,.1,.002),
 'yellow':((.55,.34,.025),(.95,.71,.07),.61,0,65,.15,.002),
 'ceramic':((.24,.14,.085),(.43,.29,.19),.32,0,95,.08,.001),
 'green':((.20,.28,.22),(.39,.47,.36),.58,.36,85,.1,.002),
 'orange':((.69,.08,.015),(.96,.27,.038),.57,0,100,.08,.001),
 'white':((.52,.52,.47),(.86,.86,.80),.48,0,115,.07,.001),
 'glass':((.42,.45,.43),(.65,.68,.64),.24,.08,150,.07,.001),
 'red':((.12,.006,.005),(.24,.025,.015),.22,0,200,.06,.001),
 'amber':((.18,.09,.004),(.35,.20,.022),.22,0,200,.06,.001),
 'signal_green':((.008,.08,.038),(.025,.19,.10),.22,0,200,.06,.001)
}
M={}
def materials():
 for name,(a,b,r,metal,scale,strength,dist) in SPECS.items():
  m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*b,1)
  n=m.node_tree.nodes; l=m.node_tree.links
  p=n.get('Principled BSDF'); p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=r
  tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=3.0
  # object coordinates in metres, not normalized bounding-box space
  uv=n.new('ShaderNodeTexCoord');l.new(uv.outputs['Object'],tex.inputs['Vector'])
  ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(*a,1);ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(*b,1)
  # Weathering at two scales: streaks along vertical metal/concrete surfaces.
  stretch=n.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY';stretch.inputs[1].default_value=(8,8,.9) if name in ('concrete','zinc','green') else (4,4,4);l.new(uv.outputs['Object'],stretch.inputs[0])
  macro=n.new('ShaderNodeTexNoise');macro.inputs['Scale'].default_value=3;macro.inputs['Detail'].default_value=2;l.new(stretch.outputs[0],macro.inputs['Vector'])
  mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=.46;l.new(tex.outputs['Fac'],mix.inputs[1]);l.new(macro.outputs['Fac'],mix.inputs[2]);l.new(mix.outputs[0],ramp.inputs[0]);l.new(ramp.outputs['Color'],p.inputs['Base Color'])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=dist;l.new(tex.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],p.inputs['Normal'])
  M[name]=m
def finish(o,mat,bevel=0,smooth=False):
 o.data.materials.append(M[mat])
 if bevel and (min(o.dimensions) > .04 or bevel >= .009):
  mod=o.modifiers.new('manufactured edges','BEVEL');mod.width=bevel;mod.segments=2 if L==0 else 1
  bpy.ops.object.modifier_apply(modifier=mod.name)
 if smooth:
  for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
 return o
def box(loc,dim,mat,bev=0,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rot));o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(o,mat,bev if L<2 else 0)
def cone(a,b,r1,r2,mat,n=None):
 a,b=Vector(a),Vector(b);d=b-a
 bpy.ops.mesh.primitive_cone_add(vertices=n or (20,12,6 if CURRENT=='utility_pole' else 8)[L],radius1=r1,radius2=r2,depth=d.length,location=(a+b)/2)
 o=bpy.context.object;o.rotation_mode='QUATERNION';o.rotation_quaternion=d.to_track_quat('Z','Y');return finish(o,mat,0,True)
def cylinder(a,b,r,mat,n=None):return cone(a,b,r,r,mat,n)
def pipe(points,r,mat,n=None):
 for i in range(len(points)-1):cylinder(points[i],points[i+1],r,mat,n)
def bolt(x,y,z,r=.021):cylinder((x,y,z),(x,y,z+.025),r,'zinc',6)
def pole():
 cone((0,0,-.86),(0,0,10.3),.18,.09,'concrete',(28,14,8)[L])
 # Black / yellow painted warning stripes, no cast shadows.
 for i in range(10 if L<2 else 4):
  h=1.30/(10 if L<2 else 4);z=.16+i*h;r=.18-.09*(z+.86)/11.16+.004
  cone((0,0,z),(0,0,z+h),r,r-.09*h/11.16,'yellow' if i%2==0 else 'black')
 for z in (9.15,9.82):
  box((0,0,z),(2.35,.12,.12),'zinc',.008)
  if L<2:
   for x in (-.86,.86):cylinder((x,0,z-.035),(0,0,z-.65),.023,'zinc',8)
  for x in (-.99,0,.99):
   cylinder((x,0,z),(x,0,z+.18),.035,'zinc',8)
   for j in range((4,3,1)[L]):
    a=z+.11+j*.065;cone((x,0,a),(x,0,a+.045),.095,.052,'ceramic', (14,9,5)[L])
 # Two pole-mounted distribution cans, metal covers, and mounting bracket.
 box((0,0,7.68),(1.33,.105,.105),'zinc',.008)
 for x in (-.43,.43):
  cylinder((x,-.14,6.73),(x,-.14,7.56),.143,'zinc',(20,12,8)[L])
  cylinder((x,-.14,7.56),(x,-.14,7.62),.157,'zinc',(20,12,8)[L])
  cylinder((x,-.14,7.62),(x,-.14,7.76),.035,'ceramic',8)
  if L<2:
   cylinder((x,-.14,6.79),(x,-.14,6.83),.151,'zinc',12)
   pipe([(x,-.14,7.76),(x,-.14,8.04),(x,.015,8.40)],.012,'black',6)
 if L<2:
  for z in (2.2,4.8,7.7):cylinder((0,0,z),(0,0,z+.035),.165-.075*z/10.3+.01,'zinc',12)
  pipe([(0,.14,0),(0,.14,8.65),(.13,.14,9.1)],.018,'black',8)
  for z in (3.4,5.8,8.2):box((0,-.15,z),(.085,.045,.14),'zinc',.006)
def lamp():
 box((0,0,-.23),(.52,.52,.54),'concrete',.025)
 box((0,0,.105),(.32,.32,.035),'zinc',.012)
 if L==0:
  for x in (-.12,.12):
   for y in (-.12,.12):bolt(x,y,.125)
 cone((0,0,.12),(0,0,7.15),.098,.053,'zinc',(28,14,8)[L])
 pts=[(0,0,7.12),(0,-.08,7.52),(0,-.33,7.83),(0,-.68,8.00),(0,-1.02,8.06),(0,-1.52,8.07)]
 for i in range(len(pts)-1):cone(pts[i],pts[i+1],.053-i*.004,.049-i*.004,'zinc')
 box((0,-1.76,8.07),(.30,.69,.13),'zinc',.045)
 box((0,-1.79,7.995),(.237,.49,.025),'glass',.018)
 if L<2:
  for i in range(3 if L==1 else 8):box((0,-1.54-i*.05,8.142),(.22,.016,.016),'zinc',.004)
  box((0,-.094,.82),(.085,.021,.3),'zinc',.008)
  bolt(.02,-.105,.85,.008)
def transformer():
 box((0,0,-.08),(1.74,.98,.44),'concrete',.025)
 box((0,0,.78),(1.60,.84,1.28),'green',.025)
 box((0,0,1.45),(1.68,.91,.095),'green',.032)
 for i in range(4):
  x=-.59+i*.393
  for y in (-.43,.43):
   box((x,y,.80),(.375,.035,1.17),'green',.009)
   if L<2:
    for z in (.36,1.13):
     for j in range(4 if L==0 else 2):
      yy=y+math.copysign(.023,y)
      box((x,yy,z+j*.035),(.245,.026,.017),'black',.003)
      box((x,yy+math.copysign(.005,y),z+j*.035+.01),(.25,.025,.012),'green',.003)
    box((x+.12,y+math.copysign(.035,y),.76),(.022,.035,.1),'black',.004)
    for z in (.32,1.27):box((x-.17,y+math.copysign(.018,y),z),(.026,.035,.058),'zinc',.006)
 box((.23,-.455,1.03),(.20,.009,.13),'yellow',.005)
 if L==0:
  # generic warning triangle (not a trademark)
  # Non-branded electrical lightning pictogram, flush with yellow plate.
  v=[(.239,-.462,1.075),(.202,-.462,1.026),(.229,-.462,1.026),(.218,-.462,.994),(.263,-.462,1.044),(.234,-.462,1.044)]
  mesh=bpy.data.meshes.new('warning_bolt');mesh.from_pydata(v,[],[(0,1,2,3,4,5)]);mesh.update();o=bpy.data.objects.new('warning_bolt',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(M['black'])
  for x in (-.68,.68):
   for y in (-.35,.35):bolt(x,y,.15)
def traffic():
 box((0,0,-.2325),(.64,.64,.535),'concrete',.025);box((0,0,.105),(.38,.38,.03),'zinc',.01)
 cone((0,0,.12),(0,0,6.29),.118,.076,'zinc',(24,14,8)[L])
 for i in range(6):
  z=.35+i*.17;r=.118-.042*z/6.29+.003
  cone((0,0,z),(0,0,z+.17),r,r-.001,'yellow' if i%2==0 else 'black')
 cone((-.04,0,5.62),(-4.72,0,5.98),.072,.045,'zinc')
 cylinder((-.04,0,6.19),(-2.42,0,5.82),.016,'zinc',8)
 for x,mat in zip((-4.42,-3.98,-3.54),('red','amber','signal_green')):
  box((x,0,5.48),(.42,.22,.40),'black',.032)
  cylinder((x,-.115,5.48),(x,-.17,5.48),.149,mat,(24,14,8)[L])
  # open-bottom sun visor using shell strip
  n=(16,9,5)[L];v=[];f=[]
  for j in range(n+1):
   a=-.25*math.pi+1.5*math.pi*j/n
   for y in (-.115,-.32-.095*max(0,math.sin(a))):v.append((x+.17*math.cos(a),y,5.48+.17*math.sin(a)))
  for j in range(n):f.append((2*j,2*j+1,2*j+3,2*j+2))
  mesh=bpy.data.meshes.new('hood');mesh.from_pydata(v,[],f);mesh.update();o=bpy.data.objects.new('hood',mesh);bpy.context.collection.objects.link(o);o.data.materials.append(M['black'])
 for z,mat in ((3.04,'red'),(2.71,'signal_green')):
  box((0,-.19,z),(.32,.16,.32),'black',.02)
  box((0,-.278,z),(.19,.015,.19),mat,.012)
  box((0,-.33,z+.145),(.31,.15,.025),'black',.004)
 box((0,.24,1.84),(.41,.24,.60),'zinc',.02)
 if L==0:
  for x in (-.13,.13):
   for y in (-.13,.13):bolt(x,y,.12)
def traffic_cone():
 box((0,0,.025),(.38,.38,.05),'black',.015)
 for z0,z1,mat in ((.05,.26,'orange'),(.26,.37,'white'),(.37,.48,'orange'),(.48,.57,'white'),(.57,.70,'orange')):
  r=lambda z:.133-(z-.05)*.168
  cone((0,0,z0),(0,0,z1),r(z0),r(z1),mat,(24,14,8)[L])
 if L==0:
  cylinder((0,0,.699),(0,0,.701),.018,'black',16)
BUILD={'utility_pole':pole,'street_lamp':lamp,'transformer_box':transformer,'traffic_light':traffic,'traffic_cone':traffic_cone}
def reset():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 for m in list(bpy.data.materials):bpy.data.materials.remove(m)
 for i in list(bpy.data.images):bpy.data.images.remove(i)
 M.clear();materials()
def image(name,dim,space='Non-Color'):
 im=bpy.data.images.new(name,width=dim,height=dim,alpha=False);im.colorspace_settings.name=space;return im
def save_pack(im,loc):
 im.filepath_raw=str(loc);im.file_format='PNG';im.save();im.pack();loc.unlink()
def bake(o,dim):
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=8 if L==0 else 4;scene.render.bake.margin=4 if L==0 else 2
 mats=list(o.data.materials)
 base=image('BaseColor',dim,'sRGB');normal=image('Normal',dim);ao=image('AO',dim);rm=image('RM',dim)
 def bake_type(im,typ):
  for m in mats:
   n=m.node_tree.nodes;n.active=n.get('BakeTarget');n.active.image=im
  bpy.ops.object.bake(type=typ)
 for m in mats:
  n=m.node_tree.nodes;t=n.new('ShaderNodeTexImage');t.name='BakeTarget'
  e=n.new('ShaderNodeEmission');e.name='BakeEmission';m.node_tree.links.new(n.get('Color Ramp').outputs[0],e.inputs[0]);m.node_tree.links.new(e.outputs[0],n.get('Material Output').inputs[0])
 bake_type(base,'EMIT')
 for m in mats:
  n=m.node_tree.nodes;e=n.get('BakeEmission');l=m.node_tree.links
  for k in list(e.inputs[0].links):l.remove(k)
  spec=SPECS[m.name];c=n.new('ShaderNodeCombineColor');c.inputs['Blue'].default_value=spec[3]
  rough=n.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=max(0,spec[2]-.10);rough.inputs['To Max'].default_value=min(1,spec[2]+.10);l.new(n.get('Noise Texture').outputs['Fac'],rough.inputs['Value']);l.new(rough.outputs[0],c.inputs['Green']);l.new(c.outputs[0],e.inputs[0])
 bake_type(rm,'EMIT')
 for m in mats:
  n=m.node_tree.nodes;m.node_tree.links.new(n.get('Principled BSDF').outputs[0],n.get('Material Output').inputs[0])
 bake_type(normal,'NORMAL')
 bake_type(ao,'AO')
 arr=np.empty(dim*dim*4,dtype=np.float32);aa=arr.copy();rm.pixels.foreach_get(arr);ao.pixels.foreach_get(aa);arr[0::4]=aa[0::4];arr[3::4]=1;rm.pixels.foreach_set(arr);rm.update();rm.name='ORM'
 for im in (base,normal,rm):save_pack(im,OUT/('_'+im.name+'.png'))
 # unify all slots to one material, using glTF ORM convention
 m=bpy.data.materials.new('street_pbr');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;p=n.get('Principled BSDF')
 def node(im):t=n.new('ShaderNodeTexImage');t.image=im;return t
 l.new(node(base).outputs['Color'],p.inputs['Base Color'])
 norm=n.new('ShaderNodeNormalMap');l.new(node(normal).outputs['Color'],norm.inputs['Color']);l.new(norm.outputs[0],p.inputs['Normal'])
 orm=node(rm);sep=n.new('ShaderNodeSeparateColor');l.new(orm.outputs['Color'],sep.inputs[0]);l.new(sep.outputs['Green'],p.inputs['Roughness']);l.new(sep.outputs['Blue'],p.inputs['Metallic'])
 grp=bpy.data.node_groups.get('glTF Material Output')
 if not grp:
  grp=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');grp.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 g=n.new('ShaderNodeGroup');g.node_tree=grp;l.new(sep.outputs['Red'],g.inputs['Occlusion'])
 o.data.materials.clear();o.data.materials.append(m)
 for poly in o.data.polygons:poly.material_index=0
def make(name,lod):
 global L,CURRENT;CURRENT=name;L=lod;reset();BUILD[name]()
 bpy.ops.object.select_all(action='SELECT');bpy.context.view_layer.objects.active=bpy.context.selected_objects[0];bpy.ops.object.join();o=bpy.context.object;o.name=name
 if name=='utility_pole':
  for v in o.data.vertices:
   # fit visible pole height to the established 9.5m above-ground convention
   w=o.matrix_world@v.co;w.z*=9.5/10.3;v.co=o.matrix_world.inverted()@w
 bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR');bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.012 if L==0 else .018);bpy.ops.object.mode_set(mode='OBJECT')
 bake(o,(512,256,128)[L])
 path=OUT/(name+('', '_mid','_far')[L]+'.glb');bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_apply=True,export_image_format='AUTO')
 o.data.calc_loop_triangles();return {'tris':len(o.data.loop_triangles),'bytes':path.stat().st_size,'size':[round(o.dimensions.x,3),round(o.dimensions.z,3),round(o.dimensions.y,3)]}
if __name__=='__main__':
 import sys
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(BUILD)
 report=json.loads((OUT/'metrics.json').read_text()) if (OUT/'metrics.json').exists() else {}
 for name in args:
  report[name]=[make(name,i) for i in range(3)]
  (OUT/'metrics.json').write_text(json.dumps(report,indent=2))
