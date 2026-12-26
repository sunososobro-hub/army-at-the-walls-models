#!/usr/bin/env python3
"""Merge primitives within each mesh into one, via texture atlas.
Node structure/names/transforms preserved (moving parts stay separate).
COLOR_0 multiplied by material baseColorFactor; atlas holds baseColorTextures.
Skips skinned/animated/external-texture/transparent models."""
import json, struct, os, sys, io, math
from PIL import Image
CT={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def parse(p):
    d=open(p,'rb').read(); c=struct.unpack('<I',d[12:16])[0]
    g=json.loads(d[20:20+c]); o=20+c
    bl=struct.unpack('<I',d[o:o+4])[0] if o+8<=len(d) else 0
    return g,d[o+8:o+8+bl]
def read_acc(g,bb,ai):
    a=g['accessors'][ai]; bv=g['bufferViews'][a['bufferView']]
    fmt=CT[a['componentType']]; n=NC[a['type']]; sz=struct.calcsize(fmt)
    stride=bv.get('byteStride',sz*n); start=bv.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+fmt*n,bb,start+i*stride) for i in range(a['count'])],a

def merge(src,out):
    g,bb=parse(src)
    if g.get('skins') or g.get('animations'): return 'skip skin/anim'
    if any(m.get('alphaMode') not in (None,'OPAQUE') for m in g.get('materials',[])): return 'skip alpha'
    # collect textures used
    tex_imgs={}
    for mi,mesh in enumerate(g['meshes']):
        for p in mesh['primitives']:
            m=g['materials'][p['material']] if 'material' in p else {}
            t=m.get('pbrMetallicRoughness',{}).get('baseColorTexture')
            if t: tex_imgs[t['index']]=g['textures'][t['index']]['source']
            t2=m.get('pbrMetallicRoughness',{}).get('metallicRoughnessTexture')
            if t2: tex_imgs[('orm',t2['index'])]=g['textures'][t2['index']]['source']
    # load images, shelf-pack atlas
    imgs={}
    for ti,ii in tex_imgs.items():
        im=g['images'][ii]
        if 'uri' in im:
            raw=open(os.path.normpath(os.path.join(os.path.dirname(src),im['uri'])),'rb').read()
        else:
            bv=g['bufferViews'][im['bufferView']]
            raw=bb[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
        imgs[ti]=Image.open(io.BytesIO(raw)).convert('RGB')
    PAD=4; items=sorted(imgs.items(),key=lambda kv:-kv[1].height)
    W=1024; x=y=0; shelf=0; rects={}
    for ti,im in items:
        w,h=im.size
        if x+w+PAD>W: x=0; y+=shelf+PAD; shelf=0
        rects[ti]=(x,y,w,h); x+=w+PAD; shelf=max(shelf,h)
    H=y+shelf
    atlas=Image.new('RGB',(W,max(H,1)),(255,255,255))
    for ti,im in imgs.items():
        rx,ry,w,h=rects[ti]; atlas.paste(im,(rx,ry))
        # edge-extend padding to avoid bleeding
        atlas.paste(im.crop((0,0,1,h)).resize((PAD,h)),(max(rx-PAD,0),ry))
        atlas.paste(im.crop((w-1,0,w,h)).resize((PAD,h)),(rx+w,ry))
    buf=io.BytesIO(); atlas.save(buf,'WEBP',quality=90); atlas_bytes=buf.getvalue()
    orm_atlas=Image.new('RGB',(W,max(H,1)),(0,217,0))
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            m=g['materials'][p['material']] if 'material' in p else {}
            pbr=m.get('pbrMetallicRoughness',{})
            t=pbr.get('baseColorTexture'); t2=pbr.get('metallicRoughnessTexture')
            if t and t2 and ('orm',t2['index']) in imgs:
                rx,ry,w,h=rects[t['index']]
                orm_atlas.paste(imgs[('orm',t2['index'])].resize((w,h)),(rx,ry))
    buf=io.BytesIO(); orm_atlas.save(buf,'WEBP',quality=90); orm_bytes=buf.getvalue()
    # build merged prims per mesh
    new_bin=bytearray(); new_bvs=[]; new_accs=[]
    def add_raw(raw):
        while len(new_bin)%4: new_bin.append(0)
        new_bvs.append({'buffer':0,'byteOffset':len(new_bin),'byteLength':len(raw)})
        new_bin.extend(raw); return len(new_bvs)-1
    def add_acc(vals,comp,typ,norm=False,minmax=False):
        fmt=CT[comp]; flat=[c for v in vals for c in v]
        acc={'bufferView':add_raw(struct.pack('<'+fmt*len(flat),*flat)),'componentType':comp,'count':len(vals),'type':typ}
        if norm: acc['normalized']=True
        if minmax:
            acc['min']=[min(v[i] for v in vals) for i in range(3)]
            acc['max']=[max(v[i] for v in vals) for i in range(3)]
        new_accs.append(acc); return len(new_accs)-1
    atlas_bv=add_raw(atlas_bytes); orm_bv=add_raw(orm_bytes)
    prims_before=prims_after=tris=0
    for mesh in g['meshes']:
        POS=[];NOR=[];COL=[];UV=[];IDX=[]
        for p in mesh['primitives']:
            prims_before+=1
            pos,_=read_acc(g,bb,p['attributes']['POSITION'])
            nor,_=read_acc(g,bb,p['attributes']['NORMAL']) if 'NORMAL' in p['attributes'] else [(0,1,0)]*len(pos)
            col,ca=read_acc(g,bb,p['attributes']['COLOR_0']) if 'COLOR_0' in p['attributes'] else [(1,1,1,1)]*len(pos)
            if ca.get('normalized') and ca['componentType']==5121: col=[tuple(c/255 for c in v) for v in col]
            uv,ua=read_acc(g,bb,p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else [(0,0)]*len(pos)
            if ua.get('normalized'): uv=[tuple(c/65535 for c in v) for v in uv]
            m=g['materials'][p['material']] if 'material' in p else {}
            pbr=m.get('pbrMetallicRoughness',{}); factor=pbr.get('baseColorFactor',[1,1,1,1])
            t=pbr.get('baseColorTexture')
            off=len(POS)
            for i in range(len(pos)):
                POS.append(pos[i]); NOR.append(nor[i])
                c=col[i]; COL.append(tuple(max(0,min(255,round(c[j]*factor[j]*255))) for j in range(3))+(255,))
                u,v=uv[i]
                if t:
                    rx,ry,w,h=rects[t['index']]
                    u=(rx+(u%1.0)*w)/W; v=(ry+(v%1.0)*h)/H
                else: u,v=0.001,0.001
                UV.append((round(u*65535),round(v*65535)))
            idx=[v[0] for v in read_acc(g,bb,p['indices'])[0]] if 'indices' in p else list(range(len(pos)))
            IDX.extend(off+i for i in idx); tris+=len(idx)//3
        mesh['primitives']=[{'attributes':{
            'POSITION':add_acc(POS,5126,'VEC3',minmax=True),
            'NORMAL':add_acc([tuple(max(-127,min(127,round(c*127))) for c in v) for v in NOR],5120,'VEC3',norm=True),
            'COLOR_0':add_acc(COL,5121,'VEC4',norm=True),
            'TEXCOORD_0':add_acc(UV,5123,'VEC2',norm=True)},
            'indices':add_acc([(i,) for i in IDX],5123 if len(POS)<65536 else 5125,'SCALAR'),
            'material':0}]
        prims_after+=1
    g['materials']=[{'name':'merged','pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicRoughnessTexture':{'index':1},'metallicFactor':1,'roughnessFactor':1}}]
    g['textures']=[{'source':0,'sampler':0},{'source':1,'sampler':0}]
    g['images']=[{'bufferView':atlas_bv,'mimeType':'image/webp','name':'atlas'},{'bufferView':orm_bv,'mimeType':'image/webp','name':'atlas_orm'}]
    g['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]
    g['bufferViews']=new_bvs; g['accessors']=new_accs
    g['buffers']=[{'byteLength':len(new_bin)}]
    js=json.dumps(g,separators=(',',':')).encode()
    while len(js)%4: js+=b' '
    while len(new_bin)%4: new_bin.append(0)
    total=12+8+len(js)+8+len(new_bin)
    with open(out,'wb') as f:
        f.write(struct.pack('<III',0x46546C67,2,total))
        f.write(struct.pack('<II',len(js),0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II',len(new_bin),0x004E4942)); f.write(new_bin)
    return f"{prims_before}->{prims_after} prims tris {tris} atlas {W}x{H} {os.path.getsize(src)}->{os.path.getsize(out)}B"

if __name__=='__main__':
    if sys.argv[1]=='--config':
        cfg=json.load(open(sys.argv[2])); done=0
        for key,path in cfg['models'].items():
            if not path.endswith('.glb') or not os.path.exists(path): continue
            g,_=parse(path)
            prims=sum(len(m['primitives']) for m in g.get('meshes',[]))
            if prims<4 or prims<=len(g.get('meshes',[])): continue
            r=merge(path,path+'.tmp'); print(key,r)
            if os.path.exists(path+'.tmp'): os.replace(path+'.tmp',path); done+=1
        print('merged',done,'models')
    else:
        print(merge(sys.argv[1],sys.argv[2]))
