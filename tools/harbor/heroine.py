"""Achao, harbour signaller and lead of the air-raid escape: original design (long side braid, yam-dyed red-brown coat, two signal flags, hand lamp).
Clothes, hair and gear are made here; head and hands are the MakeHuman (CC0) ones of styles/three-kingdoms-realistic/civ_woman; clips are our `woman` set.
python3 tools/harbor/heroine.py -> styles/taiwan-realistic/people/harbor_signaller.glb (self-contained)"""
import json, math, os, random, sys
import bpy  # noqa: F401  (makes mathutils importable)
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import people as p
from kit import Writer, lin
from people import Person, body, ell, leg, only, ramp
ROOT = os.path.join(HERE, '../..'); OUT = os.path.join(ROOT, 'styles/taiwan-realistic'); FILE = 'people/harbor_signaller.glb'
SLIM = {'UpperArm': .80, 'Thigh': .84}                      # narrower shoulders and hips than the shared rig, x only
SX = .221 * SLIM['UpperArm']; TX = .115 * SLIM['Thigh']; SCALE = np.array([.84, .947, .92])       # the rig's Root scale

m=Person(9); C=80
def H(x,y,z): return (x/.84,(1.437+y)/.947,z/.92)          # metres from the head joint
YEL,YED,TEAL,NAVY,BOOT,LEA='#7c3a24','#46221a','#35605f','#222a36','#1c1f22','#4d3220'
# legs, boots
for sd,s in (('L',-1),('R',1)):
    x=s*TX; m.wear('leg'+sd,leg(sd)); N=lin(NAVY)
    m.tube([(x,.30,0),(x,.40,.0),(x,.47,.008),(x,.60,0),(x,.74,0),(x*.95,.86,0),(x*.8,.95,0)],[.074,.082,.083,.088,.096,.10,.085],16,NAVY,crease=C,caps=False)
    m.wear('boot'+sd,leg(sd)); m.tube([(x,.055,-.004),(x,.13,-.004),(x,.22,-.004),(x,.32,0),(x,.365,0),(x,.367,0)],[.056,.054,.062,.078,.084,.078],16,BOOT,crease=C,caps=False); m.tube([(x,.345,0),(x,.367,0)],[.087,.088],16,'#3a3f45',crease=C,caps=False)
    m.wear('foot'+sd,only('Foot.'+sd)); m.blob((x,.058,.05),.1,BOOT,2,0,(.60,.56,1.34),C,flat=.012); m.box((x,.012,.05),(.088,.022,.215),'#15171a',bev=.006)
# shirt
m.wear('shirt',body); ell(m,[(.84,.158,.125,TEAL),(.93,.150,.118,TEAL),(1.03,.140,.108,TEAL),(1.14,.152,.120,TEAL),(1.25,.168,.135,TEAL,.006),(1.34,.170,.122,TEAL,.002),(1.42,.135,.098,TEAL),(1.47,.080,.074,TEAL),(1.515,.066,.066,TEAL),(1.516,.058,.058,'#24484b')],26,crease=C)
for y in (1.02,1.10,1.18,1.26,1.34,1.41): m.blob((0,y,.134+(.012 if 1.15<y<1.3 else 0)-max(0,y-1.33)*.36-(.018 if y<1.12 else 0)),.010,'#d8cda8',1,0,(1,1,.5),C)
m.wear('belt',body); ell(m,[(.93,.158,.126,LEA),(.975,.155,.122,LEA)],26,crease=C); m.box((0,.952,.128),(.052,.05,.012),'#a88f50',bev=.004); m.box((-.12,.92,.098),(.075,.10,.045),LEA,(0,-38,0),bev=.012); m.box((.125,.915,.092),(.055,.12,.04),'#6b4a30',(0,42,0),bev=.012)
# coat, open in front, folds widening to the hem
def cw(q):
    s='L' if q[0]<0 else 'R'; k=(1-ramp(q[1],.55,.95))*ramp(abs(q[0]),.0,.12)*.55; t=ramp(q[1],.9,1.06); return {'Chest':t,'Root':(1-t)*(1-k),'Thigh.'+s:(1-t)*k}
m.wear('coat',cw); n=44; rows=[(.44,.262,.232,.60,1),(.445,.268,.238,.60,1),(.58,.246,.212,.52,.8),(.74,.222,.182,.44,.55),(.90,.198,.156,.38,.3),(1.02,.182,.142,.36,.14),(1.14,.184,.146,.36,.05),(1.25,.196,.156,.36,.03),(1.34,.196,.146,.40,.02),(1.41,.156,.118,.46,0),(1.46,.110,.096,.56,0)]
def ring(y,rx,rz,g,f,k): return [((rx*math.sin(a))*k*(1+.075*f*math.sin(9*a+.6)+.03*f*math.sin(17*a)),y,(rz*math.cos(a))*k*(1+.075*f*math.sin(9*a+.6))-.004) for a in [g+(6.2832-2*g)*i/n for i in range(n+1)]]
A=[ring(*r,1) for r in rows]; B=[ring(*r,.965) for r in rows]
for i in range(len(rows)-1):
    for q in range(n):
        m.poly([A[i][q],A[i][q+1],A[i+1][q+1],A[i+1][q]],YEL,C); m.poly([B[i][q+1],B[i][q],B[i+1][q],B[i+1][q+1]],YED,C)
    m.poly([B[i][0],A[i][0],A[i+1][0],B[i+1][0]],YED); m.poly([A[i][-1],B[i][-1],B[i+1][-1],A[i+1][-1]],YED)
for q in range(n): m.poly([B[0][q],B[0][q+1],A[0][q+1],A[0][q]],YED)
for e in (0,-1): m.tube([tuple(np.array(r[e])*(1.004,1,1.004)) for r in A[1:]],.0065,5,YED,crease=C)
for s in (0,-1):
    for i in (4,6,8): c=np.array(A[i][s]); c2=np.array(A[i][3 if s==0 else -4]); d=(c*.55+c2*.45); m.blob(d*(1.02,1,1.03),.013,'#3a2c1c',1,0,(1,1,.6),C)
# pockets with flaps
for s in (-1,1):
    a=s*.95; c=np.array([.232*math.sin(a),.72,.192*math.cos(a)]); m.box(c,(.115,.12,.014),YEL,(0,math.degrees(a),0),bev=.004); m.box(c*(1.02,1,1.02)+(0,.062,0),(.125,.04,.018),YED,(0,math.degrees(a),0),bev=.004)
# collar and hood lying on the back
m.wear('collar',only('Chest'))
for s in (-1,1): m.tube([(s*.005,1.475,-.098),(s*.07,1.487,-.075),(s*.108,1.478,-.01),(s*.098,1.435,.062),(s*.068,1.37,.118)],[.03,.032,.032,.03,.012],8,YEL,crease=C,sq=.42)
m.blob((0,1.40,-.135),.115,YEL,3,.03,(1.05,.85,.55),C); m.blob((0,1.462,-.118),.072,YED,2,.02,(1.25,.35,.6),C)
# sleeves, cuffs rolled back
for sd,s in (('L',-1),('R',1)):
    def aw(q,sd=sd): t=ramp(q[1],1.1,1.22); r=ramp(q[1],1.33,1.44)*ramp(-abs(q[0]),-SX-.03,-SX+.05); return {'Forearm.'+sd:1-t,'UpperArm.'+sd:t*(1-r),'Chest':t*r}
    m.wear('arm'+sd,aw); X=lambda d:s*(SX+d)
    m.tube([(X(-.085),1.440,0),(X(-.052),1.438,0),(X(-.026),1.424,0),(X(-.006),1.398,0),(X(.006),1.36,0),(X(.012),1.30,0),(X(.024),1.20,0),(X(.028),1.15,.0),(X(.030),1.10,.0),(X(.030),1.01,.004)],[.036,.047,.058,.066,.070,.070,.066,.067,.064,.064],14,YEL,crease=C); m.tube([(X(.030),1.055,.004),(X(.030),1.0,.004),(X(.030),.998,.004)],[.070,.072,.060],14,YED,crease=C)
    m.wear('fore'+sd,only('Forearm.'+sd)); m.tube([(X(.030),1.03,.004),(X(.030),.955,.004)],[.050,.042],12,TEAL,crease=C)
# rolled signal flags across the back
m.wear('flags',only('Chest'))
for dx,c1,c2 in ((0,'#e8e2d0','#2f5f9a'),(.045,'#2f5f9a','#e8e2d0')):
    a,b=np.array([.20+dx*.3,.86,-.165]),np.array([-.20+dx,1.62,-.20]); m.tube([a,b],.0095,7,'#7a5a38',crease=C); L=lambda t:a+(b-a)*t; m.tube([L(.50),L(.54),L(.66),L(.78),L(.90),L(.95)],[.012,.026,.032,.030,.026,.012],10,[c1,c1,c1,c2,c2,c2],crease=C)
# signal lamp hanging from the right hand
m.wear('lamp',only('Grip.R')); gx,gy=SX+.029,.91*1.0
m.tube([(gx,gy,-.05),(gx,gy+.012,-.02),(gx,gy+.012,.03),(gx,gy,.06)],.008,6,'#2b2d2f',crease=C); [m.tube([(gx,gy,z),(gx,gy-.06,z*.9)],.006,5,'#2b2d2f',crease=C) for z in (-.05,.06)]
m.lathe([(.045,-.075),(.062,-.06),(.066,.0),(.066,.055),(.074,.062),(.074,.085),(.060,.085)],20,'#4d5a52',(gx,gy-.12,0),'z',crease=40); m.lathe([(.0605,.089),(.03,.097),(0,.099)],20,'#fffdf4',(gx,gy-.12,0),'z',crease=C); m.box((gx,gy-.195,0),(.05,.02,.09),'#39443e',bev=.004)
# hair: strands from a side parting to the nape, then a braid over the left shoulder
HC=['#0f0b0a','#18110f','#231813','#0b0807']; cen=np.array([0,.104,.016]); rad=np.array([.0855,.108,.112])
def S(d,k=1.): d=np.array(d,float); d/=np.linalg.norm(d); return cen+rad*k*d
m.wear('hair',only('Head'))
for i in range(12):
    for q in range(26):
        def D(i,q):
            a=6.2832*q/26; e=-.55+i/12*(1.5708+.55); return np.array([math.cos(e)*math.sin(a),math.sin(e),math.cos(e)*math.cos(a)])
        ds=[D(i,q),D(i,q+1),D(i+1,q+1),D(i+1,q)]
        if all(d[2]<.30 and (d[1]>-.02 or d[2]<-.25) or d[1]>.62 for d in ds): m.poly([H(*S(d,1.0)) for d in ds],HC[3],C)
G=np.array([0,-.32,-.95])
for sd in (-1,1):
    for i in range(44):
        s=i/43; st=np.array([.26*(1-s*.6),.66+.5*math.sin(s*2.2),.80-1.75*s]); st/=np.linalg.norm(st); mid=np.array([sd*1.05,.40-.52*s,.52-.98*s]); mid/=np.linalg.norm(mid); P=[];R=[]
        for t in np.linspace(0,1,13):
            d=(1-t)**2*st+2*t*(1-t)*mid*1.25+t*t*G; P.append(H(*S(d,1.018+.03*math.sin(t*3.14)+.016*math.sin(i*2.3)*math.sin(t*3.14)))); R.append(.0118*(.55+.6*math.sin(min(1,t*1.25+.12)*3.1416*.8)))
        m.tube(P,R,6,m.vary(HC[i%3],.35),crease=60,sq=.6)
rr=random.Random(4)
for sd in (-1,1):
    for q in range(7):
        a=[np.array(v) for v in ((sd*.030,.192,.106),(sd*(.058+rr.uniform(0,.006)),.172,.110),(sd*(.082+rr.uniform(-.002,.006)),.130,.090+rr.uniform(-.006,.01)),(sd*(.083+rr.uniform(-.004,.006)),.085,.074+rr.uniform(-.01,.012)),(sd*(.076+rr.uniform(-.006,.008)),.030+rr.uniform(0,.035),.070+rr.uniform(-.012,.016)))]
        P=[]
        for t in np.linspace(0,3.999,17): k=int(t); f=t-k; A0,B0,C0,D0=a[max(0,k-1)],a[k],a[min(4,k+1)],a[min(4,k+2)]; P.append(H(*(.5*((2*B0)+(C0-A0)*f+(2*A0-5*B0+4*C0-D0)*f*f+(3*B0-A0-3*C0+D0)*f**3))))
        m.tube(P,[.0026*(1-k/17)**.6+.0002 for k in range(17)],4,HC[q%3],crease=C)
bp=[np.array(q) for q in ((0,.052,-.108),(-.045,.012,-.108),(-.098,-.035,-.066),(-.125,-.062,.012),(-.118,-.100,.092),(-.100,-.180,.142),(-.094,-.270,.150),(-.092,-.345,.142))]
def bz(t): t*=len(bp)-1; i=min(int(t),len(bp)-2); f=t-i; a,b,c,d=bp[max(0,i-1)],bp[i],bp[i+1],bp[min(len(bp)-1,i+2)]; return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
m.wear('braid',lambda q:{'Head':(k:=ramp(q[1],1.44,1.55)*ramp(-q[2],.02,.1)),'Chest':1-k})
for k in range(3):
    P=[];R=[]
    for t in np.linspace(0,1,58):
        c=bz(t); T=bz(min(1,t+.01))-bz(max(0,t-.01)); T/=np.linalg.norm(T); u=np.cross(T,[0,0,1] if abs(T[2])<.8 else [1,0,0]); u/=np.linalg.norm(u); v=np.cross(T,u); w=t*38+k*2.094; g=1-.28*t; P.append(H(*(c+u*.0185*g*math.sin(w)+v*.010*g*math.sin(2*w)))); R.append(.0165*g)
    m.tube(P,R,7,HC[k],crease=C)
e=bz(1.); m.tube([H(*(e+(0,.004,0))),H(*(e-(0,.022,0)))],.018,9,TEAL,crease=C); m.tube([H(*(e-(0,.02,0))),H(*(e-(0,.05,-.004))),H(*(e-(.004,.095,-.006)))],[.013,.018,.002],8,HC[1],crease=C)

# ---- materials: by drawn part; box-projected cloth weave
MATERIAL = {'shirt': 'Cloth', 'coat': 'Cloth', 'collar': 'Cloth', 'arm': 'Cloth', 'fore': 'Cloth', 'leg': 'Cloth', 'flags': 'Cloth', 'boot': 'Rubber', 'foot': 'Rubber', 'belt': 'Leather', 'lamp': 'Metal', 'hair': 'Hair', 'braid': 'Hair'}
LOOK = {'Cloth': (.93, 0), 'Rubber': (.48, 0), 'Leather': (.7, 0), 'Metal': (.5, .4), 'Hair': (.55, 0), 'Lamp': (.4, 0)}
WEAVE = 5.                                                   # repeats per metre
def part(node): return next(k for k in sorted(MATERIAL, key=len, reverse=True) if node.startswith(k))
def noise(q, s): q = q * s; return (math.sin(q[0] * 1.7 + 2 * math.sin(q[1] * 1.3)) + math.sin(q[1] * 2.1 + 1.7 * math.sin(q[2] * 1.9 + 1)) + math.sin(q[2] * 2.3 + 1.9 * math.sin(q[0] * 1.1 + 2))) / 3

def write(path):
    m.ao(.35, power=.8); near, FN = {}, []; key = lambda q: tuple(np.round(q * 5e3).astype(int))
    for i, t in enumerate(m.tris): FN.append(np.cross(t[2][1] - t[2][0], t[2][2] - t[2][0])); [near.setdefault((t[0], key(q)), []).append(i) for q in t[2]]
    rig, _ = p.load('rig.glb'); an, get = p.load('anims/woman.glb'); bones = [n['name'] for n in rig['nodes'][1:]]; bi = {b: i for i, b in enumerate(bones)}
    for n in rig['nodes']:
        for k, f in SLIM.items():
            if n['name'].startswith(k): n['translation'][0] *= f
    G = {}
    for i, (node, _, P, C, cr) in enumerate(m.tris):
        mat = MATERIAL[part(node)]
        if mat == 'Metal' and min(c[0] for c in C) > .5: mat = 'Lamp'
        V, X, seen = G.setdefault(mat, ([], [], {})); fi = FN[i] / np.linalg.norm(FN[i]); ax = int(abs(fi).argmax()); uvw = [(2, 1), (0, 2), (0, 1)][ax]
        for q, c in zip(P, C):
            n = fi if not cr else sum(FN[k] for k in set(near[(node, key(q))]) if fi @ FN[k] / np.linalg.norm(FN[k]) >= math.cos(math.radians(cr))); n = n / np.linalg.norm(n); w = sorted(((v, bi[b]) for b, v in m.w[node](q).items() if v > .01), reverse=True)[:4]; s = sum(v for v, _ in w); w = [(v / s, b) for v, b in w] + [(0, 0)] * (4 - len(w))
            c = np.array(c[:3]) * ((1 + .10 * noise(q, 9) + .05 * noise(q, 31)) if mat == 'Cloth' else 1); uv = [q[uvw[0]] * WEAVE, q[uvw[1]] * WEAVE]; k = (*np.round(q, 5), *np.round(n, 2), *np.round(c, 3), ax)
            if k not in seen: seen[k] = len(V); V.append((*q, *n, *np.clip(c, 0, 1), 1, *uv, *[b for _, b in w], *[v for v, _ in w]))
            X.append(seen[k])
    W = Writer(); img = lambda f: {'bufferView': W.raw(open(os.path.join(ROOT, f), 'rb').read(), None), 'mimeType': 'image/jpeg'}
    images = [img('styles/three-kingdoms-realistic/tex/skin_base.jpg'), img('styles/three-kingdoms-realistic/tex/skin_normal.jpg'), img('base/textures/surface/fabric_n.jpg')]; mats, prims = [], []
    for mat, (V, X, _) in G.items():
        V = np.array(V); r, me = LOOK[mat]; prims.append({'attributes': {'POSITION': W.add(V[:, :3], 'VEC3', box=True), 'NORMAL': W.add(V[:, 3:6], 'VEC3'), 'COLOR_0': W.add(V[:, 6:10], 'VEC4', 'u16n'), 'TEXCOORD_0': W.add(V[:, 10:12], 'VEC2'), 'JOINTS_0': W.add(V[:, 12:16], 'VEC4', 'u8'), 'WEIGHTS_0': W.add(V[:, 16:20], 'VEC4')}, 'indices': W.index(X), 'material': len(mats)})
        mats.append({'name': mat, 'pbrMetallicRoughness': {'metallicFactor': me, 'roughnessFactor': r}, **({'normalTexture': {'index': 2, 'scale': .8}} if mat == 'Cloth' else {}), **({'emissiveFactor': [1, .86, .6]} if mat == 'Lamp' else {})})
    world = {}
    def walk(i, o): q = o + np.array(rig['nodes'][i].get('translation', (0, 0, 0))); world[i] = q; [walk(c, q) for c in rig['nodes'][i].get('children', [])]
    walk(1, np.zeros(3)); inv = []
    for i in range(1, len(rig['nodes'])): M = np.eye(4); M[:3, 3] = -world[i]; inv.append(M.T.ravel())
    # head and hands: same bone names, own bind pose; undo the Root scale so the face keeps its proportions
    src = p.SRC; p.SRC = os.path.join(ROOT, 'styles/three-kingdoms-realistic'); wj, wg = p.load('civ_woman.glb'); p.SRC = src
    a = next(q for q in wj['meshes'] if q['name'] == 'Skin')['primitives'][0]; A = a['attributes']; sk = wj['skins'][0]; names = [wj['nodes'][i]['name'] for i in sk['joints']]; un = np.diag([*(1 / SCALE), 1.])
    joints = [bi[n] + 1 for n in names]; inv2 = [(un @ M.reshape(4, 4).T).T.ravel() for M in wg(sk['inverseBindMatrices']).astype(float)]; uv = wg(A['TEXCOORD_0']) / 65535.; wt = wg(A['WEIGHTS_0']) / 255.; I = wg(a['indices']).ravel()
    skin = {'attributes': {'POSITION': W.add(wg(A['POSITION']), 'VEC3', box=True), 'NORMAL': W.add(wg(A['NORMAL']), 'VEC3'), 'TEXCOORD_0': W.add(uv, 'VEC2'), 'JOINTS_0': W.add(wg(A['JOINTS_0']), 'VEC4', 'u8'), 'WEIGHTS_0': W.add(wt / wt.sum(1, keepdims=True), 'VEC4')}, 'indices': W.index(I.tolist()), 'material': len(mats)}
    mats.append({'name': 'Skin', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0, 'roughnessFactor': .55}, 'normalTexture': {'index': 1}})
    N = len(rig['nodes']); nodes = [{**n} for n in rig['nodes']]; nodes[0] = {'name': 'harbor_signaller', 'children': [1]}; nodes += [{'name': 'outfit', 'mesh': 0, 'skin': 0}, {'name': 'skin', 'mesh': 1, 'skin': 1}]; ix = {n['name']: i for i, n in enumerate(nodes)}; clips = []
    for q in an['animations']:
        S = []
        for s in q['samplers']: o = get(s['output']); S.append({'input': W.add(get(s['input']), 'SCALAR', box=True, target=None), 'output': W.add(o, 'VEC4' if o.shape[1] == 4 else 'VEC3', target=None), 'interpolation': s.get('interpolation', 'LINEAR')})
        clips.append({'name': q['name'], 'samplers': S, 'channels': [{'sampler': c['sampler'], 'target': {'node': ix[an['nodes'][c['target']['node']]['name']], 'path': c['target']['path']}} for c in q['channels'] if an['nodes'][c['target']['node']]['name'] in ix]})
    ib = lambda L: W.add(np.array(L), 'MAT4', target=None)
    W.write(path, dict(scenes=[{'nodes': [0, N, N + 1]}], nodes=nodes, skins=[{'joints': list(range(1, N)), 'skeleton': 1, 'inverseBindMatrices': ib(inv)}, {'joints': joints, 'skeleton': 1, 'inverseBindMatrices': ib(inv2)}], materials=mats, animations=clips,
                       images=images, samplers=[{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}], textures=[{'source': i, 'sampler': 0} for i in range(3)], meshes=[{'name': 'outfit', 'primitives': prims}, {'name': 'skin', 'primitives': [skin]}]))
    P = np.array([q for t in m.tris for q in t[2]]) * SCALE; return len(m.tris) + len(I) // 3, P.max(0) - P.min(0), [c['name'] for c in clips]

if __name__ == '__main__':
    os.makedirs(os.path.join(OUT, 'people'), exist_ok=True); f = os.path.join(OUT, FILE); n, size, clips = write(f)
    x = os.path.join(OUT, 'index.json'); d = json.load(open(x, encoding='utf8')); d['categories'].setdefault('people', {'zh': '人物', 'items': {}})['items']['harbor_signaller'] = {'zh': '港口信號員阿潮', 'file': FILE, 'tris': n, 'size': [round(float(v), 2) for v in size], 'clips': clips}
    open(x, 'w', encoding='utf8').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n'); print(FILE, n, 'tris', os.path.getsize(f) // 1024, 'KB', clips)
