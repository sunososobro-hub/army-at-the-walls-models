#!/usr/bin/env python3
"""Gate: wired GLBs must be baked (no float COLOR_0/NORMAL). Usage: tools/check.py --config games/tiecuo/config.json"""
import argparse, json, os, struct, sys
ap=argparse.ArgumentParser(); ap.add_argument('--config',required=True); a=ap.parse_args()
cfg=json.load(open(a.config)); bad=[]
for key,path in cfg['models'].items():
    if not path.endswith('.glb') or not os.path.exists(path): continue
    d=open(path,'rb').read(20)
    ln=struct.unpack('<I',d[12:16])[0]
    g=json.loads(open(path,'rb').read()[20:20+ln])
    for mesh in g.get('meshes',[]):
        for p in mesh['primitives']:
            for attr in ('COLOR_0','NORMAL'):
                if attr in p['attributes']:
                    ct=g['accessors'][p['attributes'][attr]]['componentType']
                    if ct==5126: bad.append(f'{key} {attr} float')
print('\n'.join(bad) if bad else 'all baked')
sys.exit(1 if bad else 0)
