#!/usr/bin/env python3
"""What to refine when no ticket is open: prints one kind and 3-5 of its parts. Needs `gh`.
Tickets titled 精修 are the memory (open or closed): a part named in one counts as done or taken. Parts never named come first, then those whose ticket is oldest.
The shelf with the smallest share done (in tenths) goes first, so every game gets its turn; ties go to the older, plainer shelves in FIRST."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tree

REPO, N_MAX = 'sunososobro-hub/meshmoor', 5
FIRST = ['taiwan-lowpoly', 'three-kingdoms-lowpoly', 'modern-lowpoly', 'taiwan-realistic', 'three-kingdoms-realistic', 'modern-realistic']
SKIP = tree.EXTRA | {'crowd'}                 # motions, assembled figures and far soldiers follow the near ones

def tickets():
    r = subprocess.run(['gh', 'api', '--paginate', f'repos/{REPO}/issues?state=all&per_page=100', '--jq', '.[]|select(.pull_request|not)|select(.title|startswith("精修"))|{n:.number,o:(.state=="open"),b:(.title+" "+(.body//""))}|@json'], capture_output=True, text=True)
    if r.returncode: sys.exit('gh: ' + r.stderr[:200])
    return [json.loads(l) for l in r.stdout.splitlines()]

def choose(shelves, T):
    """shelves: {shelf: {folder: [file, ...]}} -> (shelf, folder, files) or None"""
    last, taken = {}, set()
    for t in T:
        for w in set(re.findall(r'[A-Za-z0-9_]{3,}', t['b'])):
            last[w] = max(last.get(w, 0), t['n'])
            if t['o']: taken.add(w)
    name = lambda f: os.path.basename(f)[:-4]; best = []
    for rank, (s, F) in enumerate(shelves.items()):
        every = [f for fs in F.values() for f in fs]; share = sum(name(f) in last for f in every) / max(1, len(every))
        for d, fs in F.items():
            free = sorted((f for f in fs if name(f) not in taken), key=lambda f: (last.get(name(f), 0), f))
            if free: best.append((int(share * 10), rank, last.get(name(free[0]), 0), -len(free), s, d, free[:N_MAX]))
    return min(best)[4:] if best else None

def main():
    S = {}
    for i, a, b in sorted(tree.SHELVES, key=lambda x: FIRST.index(x[0])):
        F = S[f'{a}・{b}'] = {}
        for _, its, _ in tree.kinds(i):
            for _, f in its:
                d = os.path.dirname(f)
                if os.path.basename(d) not in SKIP and not f.endswith(('_clips.glb', 'rig.glb')): F.setdefault(d, []).append(f)
    p = choose(S, tickets())
    if not p: return
    print('shelf', p[0]); print('folder', p[1]); print('parts', ' '.join(os.path.basename(f)[:-4] for f in p[2]))

if __name__ == '__main__': main()
