"""MakeHuman CC0 基礎網格 → 變形 → 擺成遊戲 15 骨的 rest pose（手臂下垂）→ 權重併成 15 骨。
只用 numpy；座標＝glTF（Y 上、臉朝 +Z、公尺）。遊戲骨名 .L 在 -X、.R 在 +X（沿用遊戲現況，與解剖左右相反）。"""
import json,os,numpy as np
MH=os.environ.get('MH_DATA','makehuman/makehuman/data') # MakeHuman repo 的 data 資料夾（CC0），commit 見 game/assets/people/mh/SOURCES.json
BONES=['Root','Chest','Head','Thigh.L','Shin.L','Foot.L','UpperArm.L','Forearm.L','Grip.L','Thigh.R','Shin.R','Foot.R','UpperArm.R','Forearm.R','Grip.R']
PARENT=[-1,0,1,0,3,4,1,6,7,0,9,10,1,12,13]
GRIP_R_X=np.radians(86.5) # 遊戲 Idle 片 Grip.R 的旋轉（握兵器直立）；拿來當 Grip.R 的 rest 旋轉，網格手腕才不會被折 90 度
ARM_OUT=np.radians(12)     # rest 時手臂外張（甲比較寬）
def rot(axis,a):
    axis=np.asarray(axis,float);axis=axis/np.linalg.norm(axis);x,y,z=axis;c,s=np.cos(a),np.sin(a)
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)*c+s*K+(1-c)*np.outer(axis,axis)
def between(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);c=np.cross(a,b);n=np.linalg.norm(c)
    return np.eye(3) if n<1e-9 else rot(c,np.arctan2(n,a@b))
_c={}
def base():
    if 'b' in _c:return _c['b']
    V=[];VT=[];F=[];G={};g=None
    for l in open(MH+'/3dobjs/base.obj'):
        p=l.split()
        if not p:continue
        if p[0]=='v':V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt':VT.append([float(x) for x in p[1:3]])
        elif p[0]=='g':g=p[1]
        elif p[0]=='f':
            c=[[int(y) if y else 0 for y in x.split('/')[:2]] for x in p[1:]];G.setdefault(g,[]).append(len(F));F.append(([x[0]-1 for x in c],[x[1]-1 for x in c]))
    _c['b']=(np.array(V),np.array(VT),F,G);return _c['b']
def target(name):
    if name not in _c:
        p=f'{MH}/targets/{name}.target';I=[];D=[]
        for l in open(p):
            if l[0]=='#' or not l.strip():continue
            a=l.split();I.append(int(a[0]));D.append([float(x) for x in a[1:4]])
        _c[name]=(np.array(I,int),np.array(D).reshape(-1,3))
    return _c[name]
def macro(muscle,weight,age,sex='male'):
    """muscle/weight 0..1（.5＝平均），age 0＝25 歲 1＝老年；回傳 {target:權重}（同 MakeHuman 的線性分配）"""
    def tri(v,n):return {f'min{n}':max(0,1-2*v),f'average{n}':1-abs(2*v-1),f'max{n}':max(0,2*v-1)}
    T={}
    for a,wa in(('young',1-age),('old',age)):
        if wa<=0:continue
        T[f'macrodetails/asian-{sex}-{a}']=wa
        for m,wm in tri(muscle,'muscle').items():
            for w,ww in tri(weight,'weight').items():
                if wa*wm*ww>1e-4:T[f'macrodetails/universal-{sex}-{a}-{m}-{w}']=wa*wm*ww
    return T
def both(d):
    """'eyes/*-eye-x' → 左右兩側"""
    o={}
    for k,v in d.items():
        for s in('l','r') if '*' in k else('',):o[k.replace('*',s)]=v
    return o
def morph(P):
    """P: dict(muscle,weight,age,height_m,face{target:w})，回傳未擺姿勢頂點（公尺，腳底 y=0）"""
    V=base()[0].copy();T=macro(P['muscle'],P['weight'],P['age'],P.get('sex','male'));T.update(both(P.get('face',{})))
    for n,w in T.items():
        i,d=target(n);V[i]+=w*d
    B=base();b=np.unique(np.concatenate([B[2][f][0] for f in B[3]['body']]))
    y0,y1=V[b,1].min(),V[b,1].max();s=P['height_m']/(y1-y0);V=(V-[0,y0,0])*s
    return V
def mhrig():
    if 'r' not in _c:
        r=json.load(open(MH+'/rigs/default.mhskel'));w=json.load(open(MH+'/rigs/default_weights.mhw'))['weights'];_c['r']=(r,w)
    return _c['r']
def heads(V):
    r,_=mhrig();J={k:V[v].mean(0) for k,v in r['joints'].items()}
    return {n:J[b['head']] for n,b in r['bones'].items()},{n:J[b['tail']] for n,b in r['bones'].items()}
def game_bone(n):
    s=n[-2:] if n[-2:] in('.L','.R') else '';g={'.L':'.R','.R':'.L','':''}[s] # MakeHuman .L＝角色左＝+X＝遊戲 .R
    b=n[:-2] if s else n
    if b.startswith(('root','pelvis','spine05')):return 'Root'
    if b.startswith(('spine','breast','clavicle')):return 'Chest'
    if b.startswith('upperleg'):return 'Thigh'+g
    if b.startswith('lowerleg'):return 'Shin'+g
    if b.startswith(('foot','toe')):return 'Foot'+g
    if b.startswith(('shoulder','upperarm')):return 'UpperArm'+g
    if b.startswith('lowerarm'):return 'Forearm'+g
    if b.startswith(('wrist','finger','metacarpal')):return 'Grip'+g
    return 'Head' # neck／head／臉部骨
SPLIT={'spine05':{'Root':1},'spine04':{'Root':.6,'Chest':.4},'spine03':{'Chest':1},'shoulder01':{'Chest':.45,'UpperArm':.55},'upperleg01':{'Root':.35,'Thigh':.65},'neck01':{'Chest':.65,'Head':.35},'neck02':{'Chest':.25,'Head':.75},'clavicle':{'Chest':1}}
def weights15(n):
    _,w=mhrig();W=np.zeros((n,15))
    for b,L in w.items():
        g=game_bone(b);s=g[-2:] if g[-2:] in('.L','.R') else '';core=b[:-2] if b[-2:] in('.L','.R') else b
        side={'.L':'.R','.R':'.L'}.get(b[-2:],'')
        L=np.array(L);i=L[:,0].astype(int)
        for k,f in SPLIT.get(core,{(g[:-2] if s else g):1}).items():
            name=k if k in('Root','Chest','Head') else k+side
            W[i,BONES.index(name)]+=f*L[:,1]
    t=W.sum(1);W[t>0]/=t[t>0,None];return W
def pose(V,fist=1.0,relax=.62):
    """MakeHuman A-pose → 手臂下垂；+X 手握拳（握柄）、-X 手放鬆。用 MakeHuman 原本 160 多根骨做 LBS。"""
    r,w=mhrig();H,T=heads(V);B=r['bones'];R={};P={}
    kids={}
    for n,b in B.items():kids.setdefault(b['parent'],[]).append(n)
    L={n:np.eye(3) for n in B}
    for s,sx in(('.L',1),('.R',-1)):
        d=T['upperarm02'+s]-H['upperarm01'+s];tgt=np.array([sx*np.sin(ARM_OUT),-np.cos(ARM_OUT),-.02])
        full=between(d,tgt);ax=np.array([0,0,1.]);ang=np.arccos(np.clip((np.trace(full)-1)/2,-1,1));w_=np.array([full[2,1]-full[1,2],full[0,2]-full[2,0],full[1,0]-full[0,1]]);ax=w_/np.linalg.norm(w_)
        L['clavicle'+s]=rot(ax,ang*.10);L['shoulder01'+s]=rot(ax,ang*.28);L['upperarm01'+s]=rot(ax,ang*.62)
        # 腿收直到髖正下方（遊戲步行片假設大腿垂直），腳掌轉回水平
        hd=H['foot'+s]-H['upperleg01'+s];lt=np.array([sx*LEG_OUT,-1,hd[2]/-hd[1]]);Lr=between(hd,lt);L['upperleg01'+s]=Lr;L['foot'+s]=Lr.T
        # 前臂轉成同樣下垂（留一點自然彎曲）
        fd=full@(T['lowerarm02'+s]-H['lowerarm01'+s]);ft=np.array([sx*np.sin(ARM_OUT*.8),-np.cos(ARM_OUT*.8),.06]);L['_f'+s]=between(fd,ft)
    order=[]
    def walk(n):
        order.append(n)
        for k in kids.get(n,[]):walk(k)
    for n in kids[None]:walk(n)
    for n in order:
        p=B[n]['parent'];Rp=R[p] if p else np.eye(3);l=L[n]
        s=n[-2:];
        if n.startswith('lowerarm01'): R[n]=L['_f'+s]@Rp
        elif n.startswith('finger') and s in('.L','.R'):
            f,k=int(n[6]),int(n[8]);cur=fist if s=='.L' else relax
            # 彎曲軸：手指方向 × 手背法線（用原始姿勢的掌骨面求）
            wr=H['wrist'+s];a=H['finger2-1'+s]-wr;b=H['finger5-1'+s]-wr;nrm=np.cross(a,b);nrm/=np.linalg.norm(nrm);nrm*=1 if s=='.L' else -1 # 指向手背或掌心，下面用符號校正
            d=T[n]-H[n];d/=np.linalg.norm(d)
            if f==1:
                axis=np.cross(d,nrm)*PALM; ang=[.15,.55,.75][k-1]*cur; acc=rot(axis,ang)
                if k==1:acc=rot(d,(.5 if s=='.L' else -.5)*cur*THUMB)@acc
            else:
                axis=np.cross(d,nrm)*PALM;ang=np.radians([68,88,52][k-1])*cur*(1+.04*(f-2));acc=rot(axis,ang)
            R[n]=Rp@acc
        else:R[n]=Rp@l
        P[n]=H[n] if not p else P[p]+R[p]@(H[n]-H[p])
    X=np.zeros_like(V);S=np.zeros(len(V))
    for n,Lw in w.items():
        Lw=np.array(Lw);i=Lw[:,0].astype(int);X[i]+=Lw[:,1:2]*((V[i]-H[n])@R[n].T+P[n]);S[i]+=Lw[:,1]
    ok=S>0;X[ok]/=S[ok,None];X[~ok]=V[~ok]
    return X,P,R
PALM=-1;THUMB=1;LEG_OUT=.035
def joints15(P):
    J={'Root':np.zeros(3),'Chest':P['spine03'],'Head':P['neck02']}
    for m,g in(('.L','.R'),('.R','.L')):
        J.update({'Thigh'+g:P['upperleg01'+m],'Shin'+g:P['lowerleg01'+m],'Foot'+g:P['foot'+m],'UpperArm'+g:P['upperarm01'+m],'Forearm'+g:P['lowerarm01'+m],'Grip'+g:P['wrist'+m]})
    return np.array([J[b] for b in BONES])
