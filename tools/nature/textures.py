# Run inside a scratch folder: needs numpy, opencv; ./src holds the ambientCG scans named below, ./out and ./nature get the results.
import numpy as np, cv2
from numpy.fft import fft2, ifft2, fftfreq
S='./src/'; H=S+'godot_hterrain_demo/addons/zylann.hterrain_demo/textures/ground/src/'
N=4096                                  # drawn at 4096, saved at 2048 and 1024
rd=lambda p,n=N: cv2.resize(cv2.imread(p),(n,n),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
lin=lambda c:np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4).astype(np.float32)
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055).astype(np.float32)
bgr=lambda *c:np.array(c[::-1],np.float32)
def noise(rng,lo,hi,p=1.,n=1024):       # tileable noise, wavelengths between 1/hi and 1/lo of a tile, 0..1
    f=np.hypot(*np.meshgrid(fftfreq(n)*n,fftfreq(n)*n)); a=np.where((f>=lo)&(f<=hi),1/np.maximum(f,1)**p,0)
    x=np.real(ifft2(fft2(rng.standard_normal((n,n)))*a)); x=np.clip((x-x.mean())/x.std()*.22+.5,0,1).astype(np.float32)
    w=np.pad(x,8,mode='wrap'); k=N//n; return cv2.resize(w,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)[8*k:-8*k,8*k:-8*k]
def blur(x,s): 
    p=int(s*3)+2; return cv2.GaussianBlur(cv2.copyMakeBorder(x,p,p,p,p,cv2.BORDER_WRAP),(0,0),s)[p:-p,p:-p]
def bigblur(x,s): 
    q=cv2.resize(x,(N//8,N//8),interpolation=cv2.INTER_AREA); p=int(s*3/8)+4
    q=cv2.GaussianBlur(cv2.copyMakeBorder(q,p,p,p,p,cv2.BORDER_WRAP),(0,0),s/8); return cv2.resize(q,None,fx=8,fy=8,interpolation=cv2.INTER_LINEAR)[p*8:-p*8,p*8:-p*8]
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def save(name,col,h,rough,tile,ao_k=1.,ao_r=(10,36,120)):
    """col linear BGR, h height in metres, tile = metres a tile covers"""
    px=tile/N; ao=np.ones_like(h)
    for r in ao_r: ao*=1-np.clip((bigblur(h,r) if r>=32 else blur(h,r))-h,0,None)/(r*px)*.55*ao_k
    ao=np.clip(ao,.15,1)
    hs=cv2.resize(h,(2048,2048),interpolation=cv2.INTER_AREA); px2=tile/2048
    dx=(np.roll(hs,-1,1)-np.roll(hs,1,1))/(2*px2); dy=(np.roll(hs,-1,0)-np.roll(hs,1,0))/(2*px2)
    n=np.dstack([-dx,dy,np.ones_like(dx)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    hh=(h-np.percentile(h,.3))/(np.percentile(h,99.7)-np.percentile(h,.3))
    c=col*(.55+.45*ao[...,None])        # small cavities stay dark without an AO pass as well
    for s in (2048,1024):
        R=lambda x:cv2.resize(x,(s,s),interpolation=cv2.INTER_AREA)
        nn=cv2.resize(n,(s,s),interpolation=cv2.INTER_AREA); nn/=np.linalg.norm(nn,axis=2,keepdims=True)
        W=lambda k,im,q:cv2.imwrite(f'out/{name}_{s}_{k}.webp',np.clip(im*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q])
        W('c',srgb(R(c)),86); W('n',(nn*.5+.5)[...,::-1],76 if s==2048 else 86)
        W('orm',np.dstack([np.zeros((s,s),np.float32),R(rough),R(ao)]),82)
        if s==1024: W('h',R(np.clip(hh,0,1)),88)
    m=srgb(R(c)).mean((0,1))[::-1]; print(name,'mean sRGB',np.round(m*255),'normal z',nn[...,2].mean().round(3))

def ground(rng,tint,k=.8):              # bare loess: scanned sand and dirt, recoloured. returns colour and fine height
    a=lin(rd(H+'sand/sand_albedo.png')); b=lin(rd('../../base/textures/ground/dirt_c.jpg'))
    la,lb=a.mean(2),b.mean(2); l=.45*la/la.mean()+.55*np.roll(lb/lb.mean(),(911,377),(0,1)); l=np.clip(l,.25,2.2)
    fine=l-bigblur(l,60); return (tint*(1+(l-1)*k)[...,None]).astype(np.float32),fine

def strands(rng,col,h,n,L,w,cols,dirs=None,lift=.004,mask=None,flat=.35):
    """lying stalks and leaves, drawn one over the other. L length px, w width px"""
    ov=blur(h,14)
    for i in range(n):
        x,y=rng.random(2)*N
        if mask is not None and rng.random()>mask[int(y),int(x)]: continue
        l=L[0]+(L[1]-L[0])*rng.random()**1.6; a=rng.random()*6.283 if dirs is None else dirs[int(y),int(x)]+rng.normal(0,.55)
        k=rng.normal(0,.9); m=max(4,int(l/26)); t=np.linspace(0,1,m); an=a+k*t+.25*np.sin(t*5+i); st=l/(m-1)
        P=np.stack([x+np.cumsum(np.cos(an))*st,y+np.cumsum(np.sin(an))*st],1); W=w[0]+(w[1]-w[0])*rng.random()**2
        c=cols[rng.integers(len(cols))]*rng.uniform(.62,1.25); lo,hi=P.min(0)-W-3,P.max(0)+W+3
        z=ov[int(P[m//2,1])%N,int(P[m//2,0])%N]+lift*rng.uniform(.3,1.6)+i/n*lift*flat
        for ox in (0,N,-N):
            if hi[0]+ox<0 or lo[0]+ox>N: continue
            for oy in (0,N,-N):
                if hi[1]+oy<0 or lo[1]+oy>N: continue
                Q=np.round((P+[ox,oy])*16).astype(np.int32).reshape(-1,1,2)
                for f,sh,dz in ((1.,.60,-.0011),(.68,1.,-.0003),(.26,1.16,0)):   # rounded: dark sides, light back
                    q=max(1,int(round(W*f))); cv2.polylines(col,[Q],False,tuple(float(v) for v in c*sh),q,cv2.LINE_8,4); cv2.polylines(h,[Q],False,float(z+dz),q,cv2.LINE_8,4)

def mud():
    rng=np.random.default_rng(11); T=2.5; px=T/N
    col,fine=ground(rng,bgr(.150,.108,.066),.75)
    big=noise(rng,2,9,1.); mid=noise(rng,9,60,1.1); lum=noise(rng,60,400,1.)
    h=big*.026+mid*.013+lum*.0035
    yy,xx=np.mgrid[-190:190,-190:190].astype(np.float32); wet=np.zeros((N,N),np.float32)
    for i in range(420):                 # soles, bare heels and a few hooves, trodden over each other
        a=rng.random()*6.283; u=(xx*np.cos(a)+yy*np.sin(a))*px; v=(-xx*np.sin(a)+yy*np.cos(a))*px
        if rng.random()<.80:             # a cloth shoe: 25 cm, narrower at the waist
            s=rng.uniform(.88,1.06); wd=(.043+.012*np.tanh(u/s*28)-.013*np.exp(-((u/s+.028)/.035)**2))*s; d=np.maximum(np.abs(u)/(.124*s)*1.,0); r=np.sqrt(np.clip(d,0,3)**6+np.clip(np.abs(v)/wd,0,4)**2.2)**.6
            dep=rng.uniform(.008,.022)*(1+.35*np.sign(u)*np.clip(np.abs(u)/.12,0,1))
        else: r=np.hypot(u,v)/.060; r=np.where((u<-.02)&(np.abs(v)<.02),r+.5,r); dep=rng.uniform(.015,.028)
        r=r+(cv2.resize(rng.random((9,9)).astype(np.float32),(380,380),interpolation=cv2.INTER_CUBIC)-.5)*.26
        age=(i/420)**1.5; dep=dep*(.18+.62*age); e_=.62-.30*(1-age); pr=1-sm(e_,1.16,r); rim=np.exp(-((r-1.26)/.20)**2)*.34
        cx,cy=rng.integers(0,N,2); ix=(np.arange(-190,190)+cx)%N; iy=(np.arange(-190,190)+cy)%N; g=np.ix_(iy,ix); f=h[g]; base=float(np.median(f))
        h[g]=f*(1-pr*(.25+.4*age))+pr*(.25+.4*age)*base-pr*dep+rim*dep; wet[g]=np.maximum(wet[g]*(1-.3*pr),pr*age*rng.uniform(.2,1))
    lm=h-bigblur(h,150); lowm=sm(.004,-.013,lm); w=np.clip(.75*lowm+.35*wet*lowm+.35*sm(.52,.75,big)*sm(.004,-.006,lm),0,1)
    crumb=sm(.60,.80,lum)*(1-w); h+=crumb*.005+fine*.0022*(1-.8*w)
    col*=(1-.52*w)[...,None]; col*=(.86+.30*mid)[...,None]; dry=sm(.004,.016,lm)*(1-w); col=col*(1-dry[...,None]*.55)+bgr(.235,.178,.112)*(.8+.4*lum[...,None])*dry[...,None]*.55
    col=np.ascontiguousarray(col.astype(np.float32)); h=np.ascontiguousarray(h.astype(np.float32))
    strands(rng,col,h,900,(60,330),(5,11),[bgr(.30,.235,.135),bgr(.22,.165,.095),bgr(.13,.10,.065)],lift=.002)
    ro=np.clip(.92-.50*w+.06*(lum-.5),.3,1); save('mud',col,h,ro.astype(np.float32),T,1.1)

def dry_grass():
    rng=np.random.default_rng(23); T=2.
    col,fine=ground(rng,bgr(.165,.118,.072),.8); n1=noise(rng,3,9,.5); n2=noise(rng,8,40,1.)
    h=np.ascontiguousarray((n1*.008+n2*.012+fine*.003).astype(np.float32)); col=np.ascontiguousarray((col*.85).astype(np.float32))
    dirs=noise(rng,2,6,.6)*8; cov=np.clip(.45+1.3*(sm(.28,.66,n1*.2+n2*.8)),0,1); bare=cov
    old=[bgr(.17,.130,.082),bgr(.125,.098,.066),bgr(.205,.165,.112)]; new=[bgr(.40,.325,.195),bgr(.34,.27,.155),bgr(.46,.40,.285),bgr(.30,.215,.115),bgr(.25,.235,.12)]
    strands(rng,col,h,15000,(120,520),(5,13),old,dirs,.0025,bare); strands(rng,col,h,15000,(140,640),(4,12),old+new,dirs,.0035,bare); strands(rng,col,h,7000,(160,760),(4,11),new,dirs,.005,bare)
    col*=(.88+.24*noise(rng,4,16,.5))[...,None]; ro=np.full((N,N),.90,np.float32); save('dry_grass',col,h,ro,T,.55,(8,32,90))

def gravel():
    rng=np.random.default_rng(5); T=1.5; px=T/N
    col,fine=ground(rng,bgr(.205,.158,.105),.8); n1=noise(rng,2,8,.9); h=(n1*.010+noise(rng,20,200,1.)*.004+fine*.002).astype(np.float32)
    R=lin(rd(S+'Terrain3D/project/demo/assets/textures/rock023_alb_ht.png',2048)).mean(2); R=R/R.mean(); R2=lin(rd(H+'rocks07/Rocks07_col.png',2048)).mean(2); R2/=R2.mean()
    base=blur(h,20).copy(); cl=noise(rng,2,10,.7); ro=np.full((N,N),.93,np.float32)
    tints=[bgr(.27,.245,.21),bgr(.21,.20,.185),bgr(.32,.285,.23),bgr(.24,.195,.145),bgr(.155,.15,.145),bgr(.36,.34,.305)]
    sz=np.sort(np.concatenate([.0025+.004*rng.random(12000),.006+.010*rng.random(5600)**1.4,.016+.017*rng.random(520)**1.8]))
    for s in sz:                         # small ones first, large ones lie on top
        cx,cy=rng.integers(0,N,2)
        if rng.random()>.30+1.1*sm(.25,.65,cl[cy,cx]): continue
        r=s/px; p=int(r*1.35)+2; yy,xx=np.mgrid[-p:p+1,-p:p+1].astype(np.float32); a=rng.random()*6.283; e=rng.uniform(.62,1.); u=(xx*np.cos(a)+yy*np.sin(a))/r; v=(-xx*np.sin(a)+yy*np.cos(a))/(r*e)
        q=u*u+v*v; z=np.sqrt(np.clip(1.06-q,0,None))*.80                # a rounded body cut by a few planes
        for _ in range(rng.integers(4,9)):
            b=rng.random()*6.283; t=rng.uniform(.15,1.1); z=np.minimum(z,(rng.uniform(.62,.95)-(u*np.cos(b)+v*np.sin(b))*np.sin(t))/max(np.cos(t),.25)*.72)
        z=np.minimum(z,rng.uniform(.45,.8)); ox,oy=rng.integers(0,2048-2*p-1,2); tx=(R if rng.random()<.6 else R2)[oy:oy+2*p+1,ox:ox+2*p+1]; z=z+(tx-1)*.045
        ix=(np.arange(-p,p+1)+cx)%N; iy=(np.arange(-p,p+1)+cy)%N; g=np.ix_(iy,ix); zz=base[cy,cx]+(z-.26)*s*e*.95; m=(z>.02)&(zz>h[g])
        c=(tints[rng.integers(6)]*rng.uniform(.7,1.2)*np.clip(1+(tx-1)*.75,.4,1.7)[...,None]); dust=sm(.34,.10,z)*.55; c=c*(1-dust[...,None])+bgr(.20,.155,.105)*dust[...,None]
        hh=h[g]; hh[m]=zz[m]; h[g]=hh; cc=col[g]; cc[m]=c[m]; col[g]=cc; rr=ro[g]; rr[m]=.80; ro[g]=rr
    save('gravel',col.astype(np.float32),h,ro,T,1.)

def cliff():                             # ambientCG Rock023: the scan itself, only packed our way and turned to loess-grey
    d=S+'Terrain3D/project/demo/assets/textures/rock023_'; a=cv2.imread(d+'alb_ht.png',-1).astype(np.float32)/255; b=cv2.imread(d+'nrm_rgh.png',-1).astype(np.float32)/255
    n=b[...,:3]*2-1; n/=np.linalg.norm(n,axis=2,keepdims=True); ht=a[...,3]; c=a[...,:3]; g=blur1=cv2.GaussianBlur(cv2.copyMakeBorder(ht,64,64,64,64,cv2.BORDER_WRAP),(0,0),14)[64:-64,64:-64]; ao=np.clip(1-np.clip(g-ht,0,None)*3.2,.25,1)
    W=lambda k,im,q:cv2.imwrite(f'out/cliff_rock_1024_{k}.webp',np.clip(im*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,q])
    W('c',c,88);W('n',n*.5+.5,90);W('orm',np.dstack([ao*0,b[...,3],ao]),84);W('h',ht,88); print('cliff normal mean BGR',(n*.5+.5).mean((0,1)),'rough',b[...,3].mean(),'ht',ht.min(),ht.max())
import sys
for f in sys.argv[1:]: globals()[f]()
