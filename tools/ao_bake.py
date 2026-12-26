#!/usr/bin/env python3
"""Bake simple AO into GLB vertex colors (COLOR_0). tin-apocalypse #310.

Usage:
  python3 tools/ao_bake.py                 # batch 1 defaults
  python3 tools/ao_bake.py path/to/a.glb … # specific files

AO = hemisphere visibility (ray vs own triangles, small models only)
     blended with a height gradient (bottom darker).
Original color is multiplied, never replaced. No textures added.
Re-runnable: already-baked files are detected via extras.aoBaked and skipped
unless --force.
"""
import json, math, struct, sys
from pathlib import Path

BATCH1 = [
    "styles/taiwan/lowpoly/street/bench_park.glb",
    "styles/taiwan/lowpoly/street/hydrant.glb",
    "styles/taiwan/lowpoly/street/utility_pole.glb",
    "styles/taiwan/lowpoly/street/shrub_cluster.glb",
    "styles/taiwan/lowpoly/doors/door_wood_narrow.glb",
    "styles/taiwan/lowpoly/doors/door_wood_wide.glb",
    "styles/taiwan/lowpoly/house_parts/windows/door_balcony.glb",
    "styles/taiwan/lowpoly/house_parts/windows/window_bath.glb",
    "styles/taiwan/lowpoly/house_parts/windows/window_half.glb",
    "styles/taiwan/lowpoly/house_parts/windows/window_wide.glb",
]

CT = {5120:("b",1),5121:("B",1),5122:("h",2),5123:("H",2),5125:("I",4),5126:("f",4)}
NC = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}

def read_glb(p):
    d = Path(p).read_bytes()
    assert d[:4] == b"glTF", p
    ln = struct.unpack_from("<I", d, 12)[0]
    gltf = json.loads(d[20:20+ln])
    off = 20 + ln
    bln = struct.unpack_from("<I", d, off)[0]
    return gltf, bytearray(d[off+8:off+8+bln])

def write_glb(p, gltf, bin_):
    js = json.dumps(gltf, separators=(",",":")).encode()
    js += b" " * (-len(js) % 4)
    bin_ += b"\x00" * (-len(bin_) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12+8+len(js)+8+len(bin_))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js
    out += struct.pack("<II", len(bin_), 0x004E4942) + bytes(bin_)
    Path(p).write_bytes(out)

def accessor(gltf, bin_, idx):
    a = gltf["accessors"][idx]; bv = gltf["bufferViews"][a["bufferView"]]
    fmt, sz = CT[a["componentType"]]; n = NC[a["type"]]
    stride = bv.get("byteStride", sz*n)
    base = bv.get("byteOffset",0) + a.get("byteOffset",0)
    return [struct.unpack_from("<"+fmt*n, bin_, base+i*stride) for i in range(a["count"])]

def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def cross(a,b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def norm(a):
    l = math.sqrt(dot(a,a)) or 1.0; return (a[0]/l,a[1]/l,a[2]/l)

def ray_hit(o, d, tri):
    e1, e2 = sub(tri[1],tri[0]), sub(tri[2],tri[0])
    pv = cross(d,e2); det = dot(e1,pv)
    if abs(det) < 1e-9: return False
    inv = 1.0/det; tv = sub(o,tri[0])
    u = dot(tv,pv)*inv
    if u < 0 or u > 1: return False
    q = cross(tv,e1); v = dot(d,q)*inv
    return v >= 0 and u+v <= 1 and dot(e2,q)*inv > 1e-4

# 16 hemisphere dirs (fibonacci, z-up local frame built per vertex)
DIRS = []
for i in range(16):
    t = (i+0.5)/16; phi = i*2.399963
    r = math.sqrt(max(0.0,1-t*t))
    DIRS.append((r*math.cos(phi), r*math.sin(phi), t))

def bake(path, force=False):
    gltf, bin_ = read_glb(path)
    if gltf.get("extras",{}).get("aoBaked") and not force:
        print("skip (already baked)", path); return
    for mesh in gltf.get("meshes",[]):
        for prim in mesh["primitives"]:
            pos = accessor(gltf, bin_, prim["attributes"]["POSITION"])
            idx = [t[0] for t in accessor(gltf, bin_, prim["indices"])] if "indices" in prim else list(range(len(pos)))
            tris = [(pos[idx[i]],pos[idx[i+1]],pos[idx[i+2]]) for i in range(0,len(idx)-2,3)]
            nrm = accessor(gltf, bin_, prim["attributes"]["NORMAL"]) if "NORMAL" in prim["attributes"] else [(0,1,0)]*len(pos)
            ys = [p[1] for p in pos]; y0,y1 = min(ys),max(ys); span = (y1-y0) or 1.0
            if "COLOR_0" in prim["attributes"]:
                col = [list(c)+[1.0]*(4-len(c)) for c in accessor(gltf, bin_, prim["attributes"]["COLOR_0"])]
                # normalise integer colors
                ct = gltf["accessors"][prim["attributes"]["COLOR_0"]]["componentType"]
                if ct in (5121,5123):
                    mx = 255 if ct==5121 else 65535
                    col = [[v/mx for v in c] for c in col]
            else:
                col = [[1.0,1.0,1.0,1.0] for _ in pos]
            for vi,(p,n) in enumerate(zip(pos,nrm)):
                n = norm(n)
                up = (0,1,0) if abs(n[1])<0.9 else (1,0,0)
                t1 = norm(cross(up,n)); t2 = cross(n,t1)
                o = (p[0]+n[0]*1e-3, p[1]+n[1]*1e-3, p[2]+n[2]*1e-3)
                vis = 0
                for d in DIRS:
                    w = norm((t1[0]*d[0]+t2[0]*d[1]+n[0]*d[2],
                              t1[1]*d[0]+t2[1]*d[1]+n[1]*d[2],
                              t1[2]*d[0]+t2[2]*d[1]+n[2]*d[2]))
                    if not any(ray_hit(o,w,t) for t in tris): vis += 1
                ao = 0.45 + 0.55*(vis/len(DIRS))
                grad = 0.82 + 0.18*((p[1]-y0)/span)
                f = ao*grad
                col[vi] = [col[vi][0]*f, col[vi][1]*f, col[vi][2]*f, col[vi][3]]
            # append new COLOR_0 (float VEC4), repoint attribute
            data = b"".join(struct.pack("<4f",*c) for c in col)
            while len(bin_)%4: bin_.append(0)
            bv = len(gltf["bufferViews"])
            gltf["bufferViews"].append({"buffer":0,"byteOffset":len(bin_),"byteLength":len(data)})
            bin_ += data
            acc = len(gltf["accessors"])
            gltf["accessors"].append({"bufferView":bv,"componentType":5126,"count":len(col),"type":"VEC4"})
            prim["attributes"]["COLOR_0"] = acc
    gltf.setdefault("extras",{})["aoBaked"] = True
    gltf["buffers"][0]["byteLength"] = len(bin_)
    write_glb(path, gltf, bin_)
    print("baked", path)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--force"]
    for p in (args or BATCH1):
        bake(p, force="--force" in sys.argv)
