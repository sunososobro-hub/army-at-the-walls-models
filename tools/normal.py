#!/usr/bin/env python3
"""Add a normal map derived from the base colour texture (cloth/skin relief) to a GLB."""
import json, struct, sys
from PIL import Image, ImageFilter
import numpy as np, io
for src in sys.argv[1:]:
    d = open(src,'rb').read(); ln = struct.unpack('<I', d[12:16])[0]; g = json.loads(d[20:20+ln])
    o = 20+ln; bl = struct.unpack('<I', d[o:o+4])[0]; bb = bytearray(d[o+8:o+8+bl])
    if any(i.get('name')=='normal' for i in g.get('images',[])): print(src,'already'); continue
    img0 = g['images'][0]; bv = g['bufferViews'][img0['bufferView']]
    tex = Image.open(io.BytesIO(bytes(bb[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('L')
    h = np.asarray(tex.filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)/255
    gy, gx = np.gradient(h); s = 2.2
    n = np.dstack((-gx*s, -gy*s, np.ones_like(h))); n /= np.linalg.norm(n, axis=2, keepdims=True)
    buf = io.BytesIO(); Image.fromarray(((n*0.5+0.5)*255).astype('uint8')).save(buf,'JPEG',quality=88)
    normal = buf.getvalue(); off = len(bb); bb += normal
    while len(bb) % 4: bb.append(0)
    g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(normal)})
    g['images'].append({'bufferView':len(g['bufferViews'])-1,'mimeType':'image/jpeg','name':'normal'})
    g['textures'].append({'source':len(g['images'])-1})
    m = g['materials'][0]; m['normalTexture'] = {'index':len(g['textures'])-1,'scale':0.7}
    m['pbrMetallicRoughness']['metallicFactor'] = 0.0
    m['pbrMetallicRoughness']['roughnessFactor'] = 0.82
    g['buffers'][0]['byteLength'] = len(bb)
    js = json.dumps(g,separators=(',',':')).encode(); js += b' '*((4-len(js)%4)%4)
    open(src,'wb').write(b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(bb))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(bb))+b'BIN\x00'+bytes(bb))
    print(src,'normal added',len(normal))
