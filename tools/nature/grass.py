# Run inside a scratch folder: needs numpy, opencv; ./src holds the ambientCG scans named below, ./out and ./nature get the results.
"""Dry grass clumps: every blade is real geometry. Y up, base at y=0, metres.
attributes: POSITION, NORMAL, TEXCOORD_0 = (side 0/1, height along the blade 0..1), TEXCOORD_1 = (half width in metres, a random number per blade), COLOR_0 linear"""
import numpy as np, json, struct, os
OUT='nature'; os.makedirs(OUT,exist_ok=True)
def glb(path,name,P,N,UV,UV2,C,I,mat):
    b=b'';views=[];acc=[]
    def add(a,ct,ty,tgt,mm=False,norm=False):
        nonlocal b
        d=a.tobytes(); d+=b'\0'*(-len(d)%4); views.append(dict(buffer=0,byteOffset=len(b),byteLength=len(a.tobytes()),target=tgt)); b+=d
        x=dict(bufferView=len(views)-1,componentType=ct,count=len(a) if ty!='SCALAR' else a.size,type=ty)
        if mm: x['min']=a.min(0).tolist();x['max']=a.max(0).tolist()
        acc.append(x); return len(acc)-1
    f=lambda x:np.asarray(x,'<f4')
    at=dict(POSITION=add(f(P),5126,'VEC3',34962,True),NORMAL=add(f(N),5126,'VEC3',34962),TEXCOORD_0=add(f(UV),5126,'VEC2',34962),TEXCOORD_1=add(f(UV2),5126,'VEC2',34962),COLOR_0=add(f(C),5126,'VEC3',34962))
    i=add(np.asarray(I,'<u2').ravel(),5123,'SCALAR',34963)
    j=dict(asset=dict(version='2.0',generator='meshmoor grass'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0)],meshes=[dict(name=name,primitives=[dict(attributes=at,indices=i,material=0)])],materials=[mat],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(b))])
    t=json.dumps(j,separators=(',',':')).encode(); t+=b' '*(-len(t)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(t)+len(b))+struct.pack('<II',len(t),0x4E4F534A)+t+struct.pack('<II',len(b),0x004E4942)+b)
MAT=dict(name='DryGrass',doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],metallicFactor=0,roughnessFactor=.9))
STRAW=np.array([[.36,.285,.165],[.30,.235,.13],[.42,.355,.24],[.24,.165,.085],[.20,.20,.095]])
def blade(M,x,z,az,h,w,lean,curl,seg,col,rnd,taper=1.,head=0.,face=None,kink=None):
    """a ribbon. face: which way it is turned about its own axis"""
    P,N,U,V,C,I=M; t=np.linspace(0,1,seg+1); a=lean+curl*t**1.4
    if kink: a=a+np.where(t>kink[0],kink[1],0)
    a=np.minimum(a,2.6); st=h/seg; r=np.concatenate([[0],np.cumsum(np.sin((a[1:]+a[:-1])/2)*st)]); y=np.concatenate([[0],np.cumsum(np.cos((a[1:]+a[:-1])/2)*st)]); y=np.maximum(y,.004+.01*rnd)*np.where(t==0,0,1)
    d=np.array([np.cos(az),0,np.sin(az)]); s=np.array([-np.sin(az),0,np.cos(az)]); f=az*0+(face or 0); 
    side=s*np.cos(f)+d*np.sin(f); b=len(P); m_=seg//2; tm=d*np.sin(a[m_])+np.array([0,np.cos(a[m_]),0]); sg=1 if np.cross(tm,side)@(np.array([x,0,z])*8+d*.6+np.array([0,.8,0]))>=0 else -1
    for i in range(seg+1):
        W=w*(1-taper*t[i]**1.7); 
        if head: W=w*.32+ (head*np.exp(-((t[i]-.88)/.075)**2))
        c=np.array([x+d[0]*r[i],y[i],z+d[2]*r[i]]); tan=d*np.sin(a[i])+np.array([0,np.cos(a[i]),0]); n=np.cross(tan,side); n/=np.linalg.norm(n); n=n*sg
        k=(.42+.58*min(1,t[i]/.45))*(1.12 if head and t[i]>.78 else 1); cc=np.clip(col*k,0,1)
        last=i==seg and not head
        for q in ((.5,) if last else (0,1)):
            P.append(c+side*W*(q*2-1)); N.append(n);U.append((q,t[i]));V.append((w,rnd));C.append(cc)
        if i<seg:
            o=b+i*2
            if i==seg-1 and not head: I.append((o,o+2,o+1) if sg>0 else (o,o+1,o+2))
            else: I+= [(o,o+2,o+1),(o+1,o+2,o+3)] if sg>0 else [(o,o+1,o+2),(o+1,o+3,o+2)]
KIND={ # blades, radius, height, half width mm, lean, curl, seed stalks, colours, kinked share
 'dry_grass_tall':  dict(n=52,R=.19,h=(.34,.80),w=(1.9,3.8),lean=.20,curl=1.25,heads=7,pal=[0,1,2,2,3],kink=.10,zh='高的帶穗枯草'),
 'dry_grass_tuft':  dict(n=66,R=.19,h=(.18,.50),w=(1.8,3.6),lean=.34,curl=1.55,heads=2,pal=[0,0,1,2,3],kink=.12,zh='一般枯草叢'),
 'dry_grass_short': dict(n=84,R=.24,h=(.07,.24),w=(1.6,3.2),lean=.50,curl=1.3,heads=0,pal=[0,1,3,4,4],kink=.05,zh='矮草'),
 'dry_grass_bent':  dict(n=56,R=.22,h=(.22,.58),w=(1.8,3.6),lean=.95,curl=.95,heads=2,pal=[0,1,2,3,3],kink=.45,zh='倒伏、折斷的枯草'),
 'dry_grass_stalks':dict(n=16,R=.13,h=(.35,.95),w=(1.3,2.2),lean=.12,curl=.35,heads=11,pal=[1,3,3,2],kink=.18,zh='稀疏的枯莖')}
rows={}
for si,(k,g) in enumerate(KIND.items()):
    rng=np.random.default_rng(100+si); B=[]
    for i in range(g['n']+g['heads']):
        hd=i>=g['n']; rr=g['R']*np.sqrt(rng.random())*(.7 if hd else 1); th=rng.random()*6.283; x,z=rr*np.cos(th),rr*np.sin(th); az=th+rng.normal(0,.8 if k!='dry_grass_bent' else 1.6); u=rng.random()
        h=g['h'][0]+(g['h'][1]-g['h'][0])*u**.8; h=h*1.12 if hd else h; w=rng.uniform(*g['w'])/1000; pal=STRAW[g['pal'][rng.integers(len(g['pal']))]]*rng.uniform(.72,1.22)
        B.append(dict(x=x,z=z,az=az,h=h,w=w*(1 if not hd else 1),lean=abs(rng.normal(g['lean'],g['lean']*.5))*(.5 if hd else 1),curl=rng.uniform(.3,1)*g['curl']*(.5 if hd else 1),col=pal,rnd=rng.random(),head=rng.uniform(.0045,.0085) if hd else 0,face=rng.normal(0,.6),kink=(rng.uniform(.25,.7),rng.uniform(.7,1.7)) if (rng.random()<g['kink'] and not hd) else None))
    # mid and far keep a few blades, wider, so a clump covers as much of the picture as before
    order=sorted(range(len(B)),key=lambda i:-B[i]['h']*(1+.5*B[i]['rnd'])); area=lambda S,m=1:sum(b['h']*b['w']*m for b in S)
    for suf,cnt,seg,hs in (('',None,3 if k!='dry_grass_short' else 2,6),('_mid',24,2,2),('_far',6,1,1)):
        M=[[],[],[],[],[],[]]; S=B if cnt is None else [B[i] for i in order[::max(1,len(B)//cnt)]][:cnt]; m=1 if cnt is None else min(area(B)/area(S)*(.8 if suf=='_mid' else .75),7)
        for b in S:
            c=dict(b); c['w']=b['w']*m; 
            if suf: c['head']=0; c['col']=b['col']*.75+np.mean([q['col'] for q in B],0)*.25; c['lean']=min(b['lean']+b['curl']*.3,.75) if suf=='_far' else b['lean']; c['curl']=0 if suf=='_far' else b['curl']; c['kink']=None
            if suf=='_far': c['face']=0
            blade(M,seg=(hs if b['head'] and not suf else 4 if b['kink'] and not suf else seg),**c)
        P=np.array(M[0]); P[:,1]-=min(P[:,1].min(),0); glb(f'{OUT}/{k}{suf}.glb',k+suf,P,M[1],M[2],M[3],M[4],M[5],MAT); rows.setdefault(k,dict(zh=g['zh'],size=np.round(np.ptp(P,0),2).tolist(),tris=[]))['tris'].append(len(M[5]))
print(rows); json.dump(rows,open('grass.json','w'),ensure_ascii=False)
