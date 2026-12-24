"""Keep catalog.json (the map: style -> repository, folder, version) right.
  python3 tools/catalog.py            check: every ref and folder exists, sizes are current, shelves are not too full
  python3 tools/catalog.py --update   point changed shelves of this repository at the last pushed commit (origin/main), refresh sizes
Shelves in other repositories are listed but not measured here: edit their ref and size_mb by hand when they change."""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = os.path.join(ROOT, 'catalog.json')
HERE = 'sunososobro-hub/meshmoor'
WARN_MB, MAX_MB, MB = 40, 50, 1048576       # stop adding at WARN_MB; jsDelivr documents MAX_MB per repository
git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True)

def folder(ref, path):
    """(tree id, size in MB, models) of a folder in a commit, or None"""
    t = git('rev-parse', f'{ref}:{path}')
    if t.returncode: return None
    rows = [l.split(None, 4) for l in git('ls-tree', '-r', '-l', t.stdout.strip()).stdout.splitlines()]
    return t.stdout.strip(), round(sum(int(r[3]) for r in rows) / MB, 1), sum(r[4].endswith('.glb') for r in rows)

cat = json.load(open(FILE, encoding='utf8')); update = '--update' in sys.argv; bad = []; warn = []
head = git('rev-parse', 'origin/main').stdout.strip()
for name, s in cat['shelves'].items():
    if not re.fullmatch('[0-9a-f]{40}', s.get('ref', '')): bad.append(f'{name}: ref is not a full commit'); continue
    if s['repo'] != HERE:
        if s.get('size_mb', 0) > WARN_MB: warn.append(f'{name}: {s["size_mb"]} MB, open the next shelf')
        continue
    new, old = folder(head, s['path']), folder(s['ref'], s['path'])
    if update and new and (not old or old[0] != new[0]): s['ref'], old = head, new
    if not old: bad.append(f'{name}: {s["path"]} is not in commit {s["ref"][:7]}'); continue
    if update: s['size_mb'], s['models'] = old[1:]
    elif (s.get('size_mb'), s.get('models')) != old[1:]: bad.append(f'{name}: size or model count is stale, run --update')
    if new and new[0] != old[0]: warn.append(f'{name}: main has newer files than the map')
total = sum(int(l.split(None, 4)[3]) for l in git('ls-tree', '-r', '-l', head).stdout.splitlines()) / MB
if total > WARN_MB: warn.append(f'{HERE}: {total:.0f} MB in one repository (limit {MAX_MB}), move the largest style out: docs/split-plan.md')
if update: open(FILE, 'w', encoding='utf8').write(json.dumps(cat, ensure_ascii=False, indent=1) + '\n')
for w in warn: print('warning:', w)
if bad: sys.exit('FAIL\n- ' + '\n- '.join(bad))
print('ok:', len(cat['shelves']), 'shelves')
