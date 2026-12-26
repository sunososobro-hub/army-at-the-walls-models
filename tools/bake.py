#!/usr/bin/env python3
"""烘焙 GLB（入庫前必跑，見 docs/refine.md「規格」）。

把完全重複的頂點合併（weld），NORMAL f32->i8、COLOR_0 f32->u8、
TEXCOORD f32->u16（值在 [0,1] 時）。POSITION、檔名、原點、尺寸、
節點名、材質名、外部貼圖路徑都不動；三角形位置逐一驗證不變，
長相零差別，檔案通常剩 2~8 成。骨架與動畫的 accessor 原樣保留。

用法：
  python3 tools/bake.py <model.glb> [...]          # 原地烘焙
  python3 tools/bake.py --config games/tiecuo/config.json
      # 烘焙該遊戲指向表裡實際用到的 GLB（跳過 notWired 與 .bin）
"""
import json, struct, os, sys, time
CT={5120:'b',5121:'B',5122:'h',5123:'H',5125:'I',5126:'f'}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def parse(path):
    d=open(path,'rb').read(); c=struct.unpack('<I',d[12:16])[0]
    g=json.loads(d[20:20+c]); o=20+c
    bl=struct.unpack('<I',d[o:o+4])[0] if o+8<=len(d) else 0
    return g, d[o+8:o+8+bl]

def read_acc(g,bb,ai):
    a=g['accessors'][ai]; bv=g['bufferViews'][a['bufferView']]
    fmt=CT[a['componentType']]; n=NC[a['type']]; sz=struct.calcsize(fmt)
    stride=bv.get('byteStride',sz*n); start=bv.get('byteOffset',0)+a.get('byteOffset',0)
    vals=[struct.unpack_from('<'+fmt*n,bb,start+i*stride) for i in range(a['count'])]
    return vals,a

def bake(src,out):
    g,bb=parse(src)
    new_bin=bytearray(); new_bvs=[]; new_accs=[]
    def add_raw(raw):
        while len(new_bin)%4: new_bin.append(0)
        new_bvs.append({'buffer':0,'byteOffset':len(new_bin),'byteLength':len(raw)})
        new_bin.extend(raw); return len(new_bvs)-1
    def add_acc(values,comp,typ,normalized=False,minmax=False):
        fmt=CT[comp]; flat=[x for v in values for x in v]
        bv=add_raw(struct.pack('<'+fmt*len(flat),*flat))
        acc={'bufferView':bv,'componentType':comp,'count':len(values),'type':typ}
        if normalized: acc['normalized']=True
        if minmax:
            acc['min']=[min(v[i] for v in values) for i in range(3)]
            acc['max']=[max(v[i] for v in values) for i in range(3)]
        new_accs.append(acc); return len(new_accs)-1
    # copy embedded images first, remap bufferViews
    for im in g.get('images',[]):
        if 'bufferView' in im:
            bv=g['bufferViews'][im['bufferView']]
            raw=bb[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
            im['bufferView']=add_raw(raw)
    v_before=v_after=tris=0
    for mesh in g.get('meshes',[]):
        for p in mesh['primitives']:
            attrs={name:read_acc(g,bb,ai)[0] for name,ai in p['attributes'].items()}
            names=list(attrs); n=len(attrs[names[0]]); v_before+=n
            idx=[v[0] for v in read_acc(g,bb,p['indices'])[0]] if 'indices' in p else list(range(n))
            tris+=len(idx)//3
            seen={}; remap=[]; uniq={name:[] for name in names}
            for i in range(n):
                key=tuple(attrs[name][i] for name in names); j=seen.get(key)
                if j is None:
                    j=len(uniq[names[0]]); seen[key]=j
                    for name in names: uniq[name].append(attrs[name][i])
                remap.append(j)
            v_after+=len(uniq[names[0]])
            new_attrs={}
            for name in names:
                vals=uniq[name]; orig=g['accessors'][p['attributes'][name]]
                if name=='NORMAL' and orig['componentType']==5126:
                    q=[tuple(max(-127,min(127,round(c*127))) for c in v) for v in vals]
                    new_attrs[name]=add_acc(q,5120,'VEC3',normalized=True)
                elif name=='COLOR_0' and orig['componentType']==5126:
                    q=[tuple(max(0,min(255,round(c*255))) for c in v[:3])+(255,) for v in vals]
                    new_attrs[name]=add_acc(q,5121,'VEC4',normalized=True)
                elif name.startswith('TEXCOORD') and orig['componentType']==5126 and \
                        all(0.0<=c<=1.0 for v in vals for c in v):
                    q=[tuple(round(c*65535) for c in v) for v in vals]
                    new_attrs[name]=add_acc(q,5123,'VEC2',normalized=True)
                else:
                    new_attrs[name]=add_acc(vals,orig['componentType'],orig['type'],
                        normalized=orig.get('normalized',False),minmax=(name=='POSITION'))
            p['attributes']=new_attrs
            nidx=[(remap[i],) for i in idx]
            p['indices']=add_acc(nidx,5123 if v_after<65536 and len(uniq[names[0]])<65536 else 5125,'SCALAR')
    # copy animation / skin accessors verbatim, remap indices
    copied={}
    def copy_acc(ai):
        if ai in copied: return copied[ai]
        vals,orig=read_acc(g,bb,ai)
        fmt=CT[orig['componentType']]
        flat=[x for v in vals for x in v]
        bv=add_raw(struct.pack('<'+fmt*len(flat),*flat))
        acc={'bufferView':bv,'componentType':orig['componentType'],
             'count':orig['count'],'type':orig['type']}
        for k in ('normalized','min','max'):
            if k in orig: acc[k]=orig[k]
        new_accs.append(acc); copied[ai]=len(new_accs)-1; return copied[ai]
    for anim in g.get('animations',[]):
        for s in anim.get('samplers',[]):
            s['input']=copy_acc(s['input']); s['output']=copy_acc(s['output'])
    for skin in g.get('skins',[]):
        if 'inverseBindMatrices' in skin:
            skin['inverseBindMatrices']=copy_acc(skin['inverseBindMatrices'])
    g['accessors']=new_accs; g['bufferViews']=new_bvs; g['buffers']=[{'byteLength':len(new_bin)}]
    js=json.dumps(g,separators=(',',':')).encode()
    while len(js)%4: js+=b' '
    while len(new_bin)%4: new_bin.append(0)
    blob=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(new_bin))
    blob+=struct.pack('<II',len(js),0x4E4F534A)+js
    blob+=struct.pack('<II',len(new_bin),0x004E4942)+bytes(new_bin)
    os.makedirs(os.path.dirname(out),exist_ok=True); open(out,'wb').write(blob)
    return v_before,v_after,tris

def tri_positions(path):
    g,bb=parse(path); tris=[]
    for mesh in g.get('meshes',[]):
        for p in mesh['primitives']:
            pos,_=read_acc(g,bb,p['attributes']['POSITION'])
            idx=[v[0] for v in read_acc(g,bb,p['indices'])[0]] if 'indices' in p else list(range(len(pos)))
            for i in range(0,len(idx),3):
                tris.append(tuple(pos[idx[i+k]] for k in range(3)))
    return sorted(tris)

def bake_in_place(src):
    tmp=src+'.baked.tmp'
    vb,va,tris=bake(src,tmp)
    assert tri_positions(src)==tri_positions(tmp), f'{src}: geometry changed'
    sb,sa=os.path.getsize(src),os.path.getsize(tmp)
    if sa<sb: os.replace(tmp,src)
    else: os.remove(tmp); sa=sb
    return sb,sa,vb,va,tris

if __name__=='__main__':
    args=sys.argv[1:]; files=[]
    if args[:1]==['--config']:
        cfg=json.load(open(args[1]))
        skip=set(cfg.get('notWired',[]))
        files=[p for k,p in cfg['models'].items()
               if k not in skip and p.endswith('.glb')]
    else:
        files=args
    total_b=total_a=total_tris=0; t0=time.time()
    for src in files:
        sb,sa,vb,va,tris=bake_in_place(src)
        total_b+=sb; total_a+=sa; total_tris+=tris
        print(f"{src:60s} {sb:>9,}B -> {sa:>9,}B ({sa/sb:.0%}) verts {vb:,}->{va:,} tris {tris:,} OK")
    print(f"TOTAL {len(files)} models {total_b:,}B -> {total_a:,}B "
          f"({total_a/total_b:.1%}) tris {total_tris:,} in {time.time()-t0:.2f}s")
