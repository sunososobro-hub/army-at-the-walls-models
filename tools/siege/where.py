"""Where a siege part lives in the tree, by its name, so the rebuild tools need no folder names. New part: add its file (or folder) first."""
import glob, os
LOW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../styles/three-kingdoms/lowpoly'); TEX = os.path.join(LOW, 'tex')

def put(name, out=None):
    """path of <name>.glb: in the folder `out` if given, else its place in the tree"""
    if out: os.makedirs(out, exist_ok=True); return os.path.join(out, name + '.glb')
    hit = [f for f in glob.glob(LOW + '/**/' + name + '.glb', recursive=True) if '/headwear/' not in f]
    if len(hit) != 1: raise SystemExit(f'{name}.glb: {len(hit)} places in {LOW}, wanted 1')
    return hit[0]
