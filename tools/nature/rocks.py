# Run inside a scratch folder: needs numpy, opencv; ./src holds the ambientCG scans named below, ./out and ./nature get the results.
import bpy, bmesh, numpy as np, json, struct, os, sys, cv2
from mathutils import noise as MN, Vector
W='./'; os.makedirs(W+'nature/tex',exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24
KIND={'rock_boulder':dict(seed=3,r=(.62,.50,.46),cuts=11,zh='大石塊',near=900),'rock_slab':dict(seed=8,r=(.42,.31,.15),cuts=9,zh='扁石',near=500),'rock_chunk':dict(seed=21,r=(.17,.14,.12),cuts=8,zh='碎石塊',near=260)}
def shape(k,sub):
    g=KIND[k]; rng=np.random.default_rng(g['seed']); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); me=bpy.data.meshes.new(k); bm.to_mesh(me); bm.free()
    P=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',P); P=P.reshape(-1,3); r=np.ones(len(P))*1.
    off=Vector(rng.uniform(-50,50,3)); r*=1+np.array([.20*MN.noise(Vector(p)*1.1+off) for p in P])
    for _ in range(g['cuts']):             # flat faces, as where a rock has split
        n=rng.standard_normal(3); n/=np.linalg.norm(n); d=rng.uniform(.62,.90); q=P@n; r=np.where(q>1e-3,np.minimum(r,d/np.maximum(q,1e-3)),r)
    f=np.array([MN.fractal(Vector(p)*3.2+off,.9,2.1,5) for p in P]); s=np.array([MN.ridged_multi_fractal(Vector((p[0]*2.0,p[1]*2.0,p[2]*5.))+off,1.,2.1,4,1.,2.) for p in P]); r+=f*.045+(s-s.mean())*.012
    if sub>=6: r+=np.array([MN.fractal(Vector(p)*22+off,1.,2.,3) for p in P])*.006
    P=P*r[:,None]*np.array(g['r']); lo=P[:,2].min(); P[:,2]-=lo+(P[:,2].max()-lo)*.10; P[:,2]=np.maximum(P[:,2],0) if sub<6 else P[:,2]   # a tenth sits in the earth: base at 0
    me.vertices.foreach_set('co',P.ravel()); me.update(); return me
def obj(n,me,x=0):
    o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.location.x=x; return o
def act(*o):
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in o]; bpy.context.view_layer.objects.active=o[-1]
tx=lambda f,c=True:(lambda i:(setattr(i.colorspace_settings,'name','sRGB' if c else 'Non-Color'),i)[1])(bpy.data.images.load(f))
m=bpy.data.materials.new('hi'); m.use_nodes=True; T=m.node_tree; N=T.nodes; L=T.links; N.clear(); out=N.new('ShaderNodeOutputMaterial'); em=N.new('ShaderNodeEmission'); L.new(em.outputs[0],out.inputs[0])
tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1.5,1.5,1.5); L.new(tc.outputs['Object'],mp.inputs[0]); im=N.new('ShaderNodeTexImage'); im.image=tx(W+'out/cliff_rock_1024_c.webp'); im.projection='BOX'; im.projection_blend=.25; L.new(mp.outputs[0],im.inputs[0])
nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3.; nz.inputs['Detail'].default_value=6; L.new(tc.outputs['Object'],nz.inputs['Vector']); mx=N.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; rp=N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].color=(.62,.56,.47,1); rp.color_ramp.elements[1].color=(1.05,.98,.86,1); rp.color_ramp.elements[0].position=.35; rp.color_ramp.elements[1].position=.66
L.new(nz.outputs[0],rp.inputs[0]); L.new(im.outputs[0],mx.inputs[1]); L.new(rp.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],em.inputs[0])
lows=[];his=[]
for i,(k,g) in enumerate(KIND.items()):
    x=i*3.; h=obj(k+'_hi',shape(k,6),x); h.data.materials.append(m); his.append(h); lo=obj(k,shape(k,5),x); d=lo.modifiers.new('d','DECIMATE'); d.ratio=g['near']/len(lo.data.polygons); act(lo); bpy.ops.object.modifier_apply(modifier='d')
    a=lo.data.attributes.new('id','INT','FACE'); a.data.foreach_set('value',[i]*len(lo.data.polygons)); lows.append(lo)
act(*his); bpy.ops.object.transform_apply(location=False); 
act(*lows[1:],lows[0]); bpy.ops.object.join(); low=bpy.context.object; bpy.ops.object.shade_smooth()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.25,island_margin=.006); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
ml=bpy.data.materials.new('lo'); ml.use_nodes=True; low.data.materials.clear(); low.data.materials.append(ml); ti=ml.node_tree.nodes.new('ShaderNodeTexImage'); ml.node_tree.nodes.active=ti
S=1024; res={}
for t,kw in (('c',dict(type='EMIT')),('n',dict(type='NORMAL')),('ao',dict(type='AO'))):
    I=bpy.data.images.new(t,S,S,float_buffer=True); I.colorspace_settings.name='Non-Color'; ti.image=I; sc.cycles.samples=1 if t=='c' else 8 if t=='n' else 48
    act(*his,low); bpy.ops.object.bake(use_selected_to_active=True,cage_extrusion=.05,max_ray_distance=.12,margin=10,**kw); A=np.empty(S*S*4,np.float32); I.pixels.foreach_get(A); res[t]=A.reshape(S,S,4)[::-1,:,:3]
c=np.clip(res['c'],0,1); ao=res['ao'].mean(2); c=c*(.6+.4*ao[...,None])*.92; c=np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
w=lambda n,a,q:cv2.imwrite(W+f'nature/tex/{n}.jpg',np.clip(a[...,::-1]*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,q])
w('rocks_c',c,88); w('rocks_n',res['n'],90); w('rocks_orm',np.dstack([ao,np.full((S,S),.84,np.float32),ao*0]),85); print('mean',c.mean((0,1)),res['n'].mean((0,1)))
def write(path,name,me):
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); uv=me.uv_layers[0].data; V={};P=[];Nn=[];U=[];I=[]; cn=me.corner_normals
    for p in me.polygons:
        for li in p.loop_indices:
            v=me.vertices[me.loops[li].vertex_index]; n=cn[li].vector; u=uv[li].uv; key=(v.index,round(u[0],5),round(u[1],5))
            if key not in V: V[key]=len(P); P.append((v.co[0],v.co[2],-v.co[1])); Nn.append((n[0],n[2],-n[1])); U.append((u[0],1-u[1]))
            I.append(V[key])
    b=b'';vw=[];ac=[]
    for a,ct,ty,tg in ((np.array(P,'<f4'),5126,'VEC3',34962),(np.array(Nn,'<f4'),5126,'VEC3',34962),(np.array(U,'<f4'),5126,'VEC2',34962),(np.array(I,'<u2'),5123,'SCALAR',34963)):
        d=a.tobytes(); vw.append(dict(buffer=0,byteOffset=len(b),byteLength=len(d),target=tg)); b+=d+b'\0'*(-len(d)%4); x=dict(bufferView=len(vw)-1,componentType=ct,count=len(a),type=ty)
        if len(ac)==0: x['min']=a.min(0).tolist();x['max']=a.max(0).tolist()
        ac.append(x)
    j=dict(asset=dict(version='2.0',generator='meshmoor rocks'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0)],meshes=[dict(name=name,primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],
      materials=[dict(name='Rock',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2)),normalTexture=dict(index=1),occlusionTexture=dict(index=2))],textures=[dict(source=i,sampler=0) for i in range(3)],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],images=[dict(uri=f'tex/rocks_{q}.jpg') for q in ('c','n','orm')],accessors=ac,bufferViews=vw,buffers=[dict(byteLength=len(b))])
    t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4); open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(t)+len(b))+struct.pack('<II',len(t),0x4E4F534A)+t+struct.pack('<II',len(b),0x004E4942)+b); return len(I)//3,np.round(np.ptp(np.array(P),0),2).tolist(),float(np.array(P)[:,1].min())
rows={}
for i,(k,g) in enumerate(KIND.items()):
    for suf,r in (('',1),('_mid',.22),('_far',.055 if i<2 else .11)):
        me=low.data.copy(); bm=bmesh.new(); bm.from_mesh(me); idl=bm.faces.layers.int['id']; bmesh.ops.delete(bm,geom=[f for f in bm.faces if f[idl]!=i],context='FACES'); bmesh.ops.translate(bm,verts=bm.verts,vec=(low.location.x-i*3.,0,0)); bm.to_mesh(me); bm.free(); o=obj('t',me)
        if r<1: d=o.modifiers.new('d','DECIMATE'); d.ratio=r; act(o); bpy.ops.object.modifier_apply(modifier='d')
        t,s,y=write(W+f'nature/{k}{suf}.glb',k+suf,o.data); rows.setdefault(k,dict(zh=g['zh'],size=s,tris=[]))['tris'].append(t); print(k+suf,t,s,round(y,4)); bpy.data.objects.remove(o)
json.dump(rows,open(W+'rocks.json','w'),ensure_ascii=False)
