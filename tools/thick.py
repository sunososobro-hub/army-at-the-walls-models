#!/usr/bin/env python3
"""Thicken a person GLB below the neck (torso/legs wider, GTA-like build)."""
import json, struct, sys
for src in sys.argv[1:]:
    d=open(src,'rb').read(); ln=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+ln])
    o=20+ln; bl=struct.unpack('<I',d[o:o+4])[0]; bb=bytearray(d[o+8:o+8+bl])
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            a=g['accessors'][p['attributes']['POSITION']]; bv=g['bufferViews'][a['bufferView']]
            start=bv.get('byteOffset',0)+a.get('byteOffset',0); stride=bv.get('byteStride',12)
            for i in range(a['count']):
                x,y,z=struct.unpack_from('<fff',bb,start+i*stride)
                f=1.16 if y<1.45 else 1.08 if y<1.62 else 1.0
                struct.pack_into('<fff',bb,start+i*stride,x*f,y,z*(1+(f-1)*1.4))
            if 'min' in a: a['min']=[a['min'][0]*1.16,a['min'][1],a['min'][2]*1.224]
            if 'max' in a: a['max']=[a['max'][0]*1.16,a['max'][1],a['max'][2]*1.224]
    js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
    open(src,'wb').write(b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(bb))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(bb))+b'BIN\x00'+bytes(bb))
    print(src,'thickened')
