"""Bake the five street vehicles. Run from repo root with full history.
python3 -m pip install numpy scipy pillow embreex meshoptimizer==0.2.30a0
python3 tools/cars/traffic.py [sedan_body sedan_wrecked scooter_commuter scooter_fallen scooter_burnt]
Sources are the unmodified CC0 assets, so reruns never re-bake baked lighting.
"""
import io
import json
import struct
import subprocess
import tempfile
import sys
from pathlib import Path

import meshoptimizer
import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
SHELF = ROOT / 'styles/modern/realistic'
SOURCE = '44b606b71bfafd950b9e2861e55c512dc73ea4a7'
LEVELS = ('', '_mid', '_far')


def unit(n):
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-10)


def saturate(x):
    return np.clip(x, 0, 1)


def grain(rng, shape, radius):
    x = gaussian_filter(rng.standard_normal(shape).astype('f'), radius, mode='wrap')
    return x / max(x.std(), 1e-7)


def maps(color, height, rough, metal, ao):
    # +Y tangent points up in the image. Displacement and cavities are light-independent.
    dy, dx = np.gradient(height)
    normal = unit(np.stack([-dx, dy, np.ones_like(height)], -1))
    orm = np.stack(np.broadcast_arrays(ao, rough, metal), -1)
    return [Image.fromarray(np.uint8(saturate(a) * 255 + .5))
            for a in (color, normal * .5 + .5, orm)]


def material(name, start, **kwargs):
    return dict(name=name, doubleSided=True, normalTexture=dict(index=start+1),
                occlusionTexture=dict(index=start+2),
                pbrMetallicRoughness=dict(baseColorTexture=dict(index=start),
                                          metallicRoughnessTexture=dict(index=start+2), **kwargs))


def occlusion(triangles, p, n, reach):
    """Short hemispherical rays against this object only, without ground or sun."""
    scene = EmbreeScene()
    mesh = TriangleMesh(scene, np.ascontiguousarray(triangles, 'f'))
    tangent = unit(np.cross(n, np.eye(3)[np.argmin(abs(n), axis=1)]))
    bitangent = np.cross(n, tangent)
    origins = (p + n * .003).astype('f')
    occ = 0
    for i in range(40):
        r = np.sqrt((i + .5) / 40)
        a = i * 2.39996323
        d = n * np.sqrt(1-r*r) + r * (np.cos(a)*tangent + np.sin(a)*bitangent)
        dist = scene.run(origins, d.astype('f'), query='DISTANCE')
        occ += saturate(1 - dist / reach)
    return (1 - .78*occ/40)[:, None]


def simplify(p, faces, ratio):
    if ratio == 1 or len(faces) <= 6:
        return faces
    ix = np.ascontiguousarray(faces.ravel(), np.uint32)
    out = np.empty_like(ix)
    count = meshoptimizer.simplify(out, ix, np.ascontiguousarray(p, 'f'),
                                   target_index_count=max(12, int(len(faces)*ratio)*3),
                                   target_error=.12)
    return out[:count].reshape(-1, 3) if count else faces


class Model:
    def __init__(self, name, nodes, materials):
        self.data = dict(asset=dict(version='2.0', generator='meshmoor tools/cars/traffic.py'),
                         scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes,
                         materials=materials, meshes=[], accessors=[], bufferViews=[],
                         images=[], textures=[], samplers=[dict(magFilter=9729, minFilter=9987)])
        self.blob = bytearray()
        self.tris = 0
        self.positions = []

    def view(self, data, **kw):
        views = self.data['bufferViews']
        views.append(dict(buffer=0, byteOffset=len(self.blob), byteLength=len(data), **kw))
        self.blob.extend(data)
        self.blob.extend(bytes(-len(self.blob) % 4))
        return len(views)-1

    def images(self, images, maximum, quality=85):
        for i, im in enumerate(images):
            im = im.copy()
            im.thumbnail((maximum, maximum), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, 'JPEG', quality=quality, subsampling=0, optimize=True)
            self.data['textures'].append(dict(source=len(self.data['images']), sampler=0))
            self.data['images'].append(dict(bufferView=self.view(buf.getvalue()), mimeType='image/jpeg'))

    def put(self, a, tp, ct, **kw):
        acc = self.data['accessors']
        v = self.view(a.tobytes(), target=34963 if tp == 'SCALAR' else 34962)
        acc.append(dict(bufferView=v, componentType=ct, count=len(a), type=tp, **kw))
        return len(acc)-1

    def add(self, node, mat, p, normal, uv, colors, faces):
        used, ix = np.unique(faces, return_inverse=True)
        p = p[used].astype('<f4')
        normal = unit(normal[used])
        uv = uv[used]
        assert len(used) <= 65535 and np.isfinite(p).all() and np.isfinite(uv).all()
        assert np.all(np.linalg.norm(normal, axis=1) > .99)
        attrs = dict(POSITION=self.put(p, 'VEC3', 5126, min=p.min(0).tolist(), max=p.max(0).tolist()),
                     NORMAL=self.put(normal.astype('<f4'), 'VEC3', 5126))
        if uv.min() >= 0 and uv.max() <= 1:
            attrs['TEXCOORD_0'] = self.put(np.rint(uv*65535).astype('<u2'), 'VEC2', 5123, normalized=True)
        else:
            attrs['TEXCOORD_0'] = self.put(uv.astype('<f4'), 'VEC2', 5126)
        if colors is not None:
            rgba = np.column_stack([saturate(colors[used]), np.ones(len(p))])
            attrs['COLOR_0'] = self.put(np.rint(rgba*255).astype('u1'), 'VEC4', 5121, normalized=True)
        if node['mesh'] == len(self.data['meshes']):
            self.data['meshes'].append(dict(name=node['name'], primitives=[]))
        prims = self.data['meshes'][node['mesh']]['primitives']
        prims.append(dict(attributes=attrs, indices=self.put(ix.ravel().astype('<u2'), 'SCALAR', 5123), material=mat))
        self.tris += faces.size//3
        self.positions.append(p+np.array(node.get('translation', [0,0,0])))

    def save(self, file):
        self.data['buffers'] = [dict(byteLength=len(self.blob))]
        j = json.dumps(self.data, separators=(',', ':'), allow_nan=False).encode()
        j += b' ' * (-len(j) % 4)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(struct.pack('<4sIII4s', b'glTF', 2, 28+len(j)+len(self.blob), len(j), b'JSON')
                         + j + struct.pack('<I4s', len(self.blob), b'BIN\0') + self.blob)
        pos = np.vstack(self.positions)
        size = np.ptp(pos, axis=0).round(2).tolist()
        print(file.name, self.tris, file.stat().st_size, size, 'base', round(pos[:,1].min(), 4))
        return size


def original_bytes(path):
    b = subprocess.check_output(['git', 'show', f'{SOURCE}:styles/modern/realistic/vehicles/{path}.glb'], cwd=ROOT)
    return b


def wreck_bytes(level):
    if not level:
        return original_bytes('wrecks/sedan_wrecked')
    # Use complete coarser panels and wheels, never collapse separate panel seams.
    with tempfile.TemporaryDirectory() as tmp:
        for part in ('sedan_body','car_wheel_cap'):
            lod = '_mid' if level==1 and part=='sedan_body' else '_far'
            (Path(tmp)/(part+'_mid.glb')).write_bytes(original_bytes('cars/'+part+lod))
        subprocess.run([sys.executable, str(ROOT/'tools/street/wreck.py'), '--stage', tmp], check=True)
        return (Path(tmp)/'sedan_wrecked.glb').read_bytes()


def unpack(b):
    n, = struct.unpack_from('<I', b, 12)
    j = json.loads(b[20:20+n])
    def view(i):
        v = j['bufferViews'][i]
        start = 28+n+v.get('byteOffset', 0)
        return b[start:start+v['byteLength']]
    def read(i):
        a = j['accessors'][i]
        t = {5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]
        return np.frombuffer(view(a['bufferView']), t).reshape(a['count'], -1)
    images = [Image.open(io.BytesIO(view(im['bufferView']))) for im in j['images']]
    return j, read, images


def paint(wreck):
    """Four charts: roof/bonnet, mirrored flanks, front and rear aprons."""
    n = 1024
    rng = np.random.default_rng(531)
    v,u = (np.indices((n,n), dtype='f')+.5)/n
    side = (v >= .375) & (v < .69)
    end = v >= .69
    z = (u-.5)*5
    y = np.where(end, 1-v, .69-v)*5.8-.09
    fine, flecks, knots, cloud, washed = [grain(rng, v.shape, r) for r in
                                           (0, 1.2, 4, 14, (13,1.1))]
    arch = np.minimum(abs(z+1.30), abs(z-1.4))
    lip = np.exp(-((np.hypot(arch,np.maximum(0,y-.32))-.37)/.052)**2)*side
    foot = saturate((.6-y)*2.7)*(side|end)
    spray = saturate((.75-y+.06*cloud)*1.8)*(side|end)*saturate(.38+.22*flecks+.26*fine)
    if wreck:
        strike = np.where(end, u < .5, (z > 1.05)*(.85+.25*cloud))
        patches = .5*cloud+.38*knots+.24*flecks+.15*fine+.16*washed
        corrosion = patches+.94*foot+.84*lip+.66*strike
        rust = saturate((corrosion-.92)*5)
        blister = saturate((corrosion-.71)*6) - rust
        oxide = saturate(.52+.25*knots+.16*fine+.1*cloud)
        bare = np.array([.17,.077,.052])+oxide[...,None]*[.36,.205,.09]
        color = np.array([.32,.42,.46])+(.034*cloud+.012*washed+.016*fine)[...,None]
        color = color*(1-rust[...,None])+bare*rust[...,None]+blister[...,None]*[.046,-.012,-.045]
        color += (.11*spray-.05*foot)[...,None]*[1,.7,.39]
        rough = .52 + .26*rust + .12*spray + .035*washed + .05*flecks
        height = (.016+.16*rust)*fine - .48*rust + .22*blister + .07*flecks
        metal = .24*(1-rust)
    else:
        color = np.ones((n,n,3),'f')*(.98+.005*cloud+.009*fine)[...,None]
        color -= (.22*spray+.052*foot+.035*lip)[...,None]*[.72,.87,1]
        rough = .226+.025*cloud+.01*fine+.32*spray+.12*foot
        height = .009*fine + .015*flecks + .07*spray
        metal = .46-.22*spray
    ao = 1 - .16*lip - .09*foot - saturate(-height)*.30
    return maps(color, height, rough, metal, ao)


def project(p, n, faces, offset):
    # Split only at chart boundaries. Doors still rotate in their own local space.
    axis = np.argmax(abs(n[faces].mean(1)),axis=1)
    chart = np.where((axis==2) & (p[faces][...,2].mean(1)<0), 3, axis)
    rows, ix = np.unique(np.stack([faces.ravel(),np.repeat(chart,3)],1),axis=0,return_inverse=True)
    src,k = rows.T
    x,y,z = (p[src]+offset).T
    uv = np.stack([np.where(k<2,.5+z/5,.25+x/5+(k==3)*.5),
                   np.where(k==1,.1875-x/6.6,np.where(k==0,.69,1)-(y+.09)/5.8)],1)
    return src, uv, ix.reshape(-1,3)


def car(name, level, skin):
    wreck = name=='sedan_wrecked'
    j, read, images = unpack(wreck_bytes(level) if wreck else original_bytes('cars/sedan_body'+LEVELS[level]))
    materials = j['materials']
    car = Model(name, j['nodes'], materials)
    size = (1024,512,256)[level]
    car.images(images, (768,384,192)[level], 82)
    car.images(skin[:1], size if wreck else size//2, 81)
    car.images(skin[1:], size//2, 83)
    for i,m in enumerate(materials):
        if m['name']=='Paint':
            color = [1,1,1,1] if wreck else [.059,.123,.179,1]
            materials[i] = material('Paint', len(images), baseColorFactor=color)
        if m['name']=='Glass':
            m['pbrMetallicRoughness'].update(baseColorFactor=[.038,.069,.078,.61 if wreck else .56],
                                             roughnessFactor=.29 if wreck else .086)
    entries = []
    for node in j['nodes']:
        if 'mesh' not in node:
            continue
        offset = np.array(node.get('translation',[0,0,0]))
        for prim in j['meshes'][node['mesh']]['primitives']:
            a = {k:read(i) for k,i in prim['attributes'].items()}
            p,n,uv = a['POSITION'],a['NORMAL'],a['TEXCOORD_0']
            idx = prim['material']
            typ = materials[idx]['name']
            f = read(prim['indices']).reshape(-1,3)
            c = a.get('COLOR_0')
            if typ=='Paint':
                src,uv,f = project(p,n,f,offset)
                p,n = p[src],n[src]
                c = np.ones_like(p)
            entries.append((node,idx,p,n,uv,c,f,offset))
    # The short reach keeps door edges readable when a door or bonnet is opened.
    tris = np.vstack([(p+o)[f] for _,_,p,n,uv,c,f,o in entries])
    points = np.vstack([p+o for _,_,p,n,uv,c,f,o in entries])
    normals = np.vstack([n for _,_,p,n,uv,c,f,o in entries])
    shade = occlusion(tris,points,unit(normals),.17 if wreck else .092)
    start = 0
    for node,idx,p,n,uv,c,f,o in entries:
        light = shade[start:start+len(p)]
        start += len(p)
        if materials[idx]['name'] in ('Paint','Trim','Wheel'):
            c = (1 if c is None else c) * (.21+.79*light) * np.ones_like(p)
        car.add(node,idx,p,n,uv,c,f)
    return car


def main(names):
    index = SHELF / 'index.json'
    raw = index.read_text()
    data = json.loads(raw)
    cats = data['categories']
    for name in names:
        scooter = name.startswith('scooter')
        if scooter:
            from commuter import build
        else:
            skin = paint(name=='sedan_wrecked')
        if name=='scooter_commuter':
            folder = 'vehicles/cars'
            group = 'vehicles/cars'
            entry = cats[group]['items'].setdefault(name,dict(zh='通勤速克達',parts=[],note='直立靜態整車，含輪組，無品牌'))
        else:
            group = 'vehicles/cars' if name=='sedan_body' else 'wrecks'
            entry = cats[group]['items'][name]
            folder = str(Path(entry['file']).parent)
        for level,suffix in enumerate(LEVELS):
            model = build(name,level) if scooter else car(name,level,skin)
            rel = f'{folder}/{name}{suffix}.glb'
            size = model.save(SHELF/rel)
            entry[('file','mid','far')[level]] = rel
            entry['tris'+suffix] = model.tris
            if not level:
                entry['size'] = size
    index.write_text(json.dumps(data,ensure_ascii=False,indent=1)+('\n' if raw.endswith('\n') else ''))


if __name__=='__main__':
    sys.modules['traffic'] = sys.modules[__name__]
    main(sys.argv[1:] or ['sedan_body','sedan_wrecked','scooter_commuter','scooter_fallen','scooter_burnt'])
