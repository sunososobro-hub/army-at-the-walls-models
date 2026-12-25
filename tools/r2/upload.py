"""Copy the library to R2 (run by .github/workflows/r2.yml on every push to main; plan: docs/r2-plan.md).
  python3 tools/r2/upload.py --dry-run     what would be stored, no network
Bucket layout:
  o/<git blob sha>.<ext>   one file. Same content = same name, so an unchanged file is stored once however many commits use it
  r/<commit>.json          {"ref": commit, "files": {path: "<git blob sha>.<ext>"}}, written after its files, so a list never names a missing file
  v/<game>/version.json    copy of games/<game>/version.json: the commit the live game uses. Same for config.json. Replaced on every push
  v/main.json              the list of the newest commit, for test sites
A big file with a small copy for phones also has the entry '<path>@phone' (tools/phone.py).
Every commit of main gets a list; the ones already in the bucket are skipped.
  python3 tools/r2/upload.py --list <commit>   print that commit's list {path: name}, old places included (for the games' test tools)
A moved folder or file gets a row in moved.json: lists then name it at the old place too, so games keep working and need no new release."""
import hashlib, json, os, subprocess, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = os.environ.get('UPLOAD_URL', 'https://meshmoor-upload.sunososobro.workers.dev')
SKIP = ('docs/', 'tools/', '.github/', 'phone/')          # not game files; files in the repository root are skipped too
MOVED = json.load(open(os.path.join(ROOT, 'tools/r2/moved.json')))      # [[new, old], ...]: a folder (ends in /) or one file; lists name the files at the old place too
PHONE = '@phone'                                 # list entry of a small copy: '<path>@phone' (made by tools/phone.py)
LIVE = ('version.json', 'config.json')
TRIES, TOKEN_S, JOBS = 4, 240, 8                # GitHub tokens live 5 minutes
git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, check=True).stdout

def phone_of(commit, files):
    """small copies for phones. A copy made from an older version of its source is left out, so phones then get the full file"""
    try: made = json.loads(git('show', f'{commit}:phone/made.json'))
    except subprocess.CalledProcessError: return {}
    have = {r.split('\t', 1)[1]: r.split()[2] for r in git('ls-tree', '-r', '-z', commit, 'phone/').decode().split('\0') if r}
    return {src + PHONE: have[m['file']] + os.path.splitext(m['file'])[1] for src, m in made.items() if files.get(src, '').split('.')[0] == m['from'] and m['file'] in have}

def files_of(commit):
    out = {}
    for row in git('ls-tree', '-r', '-z', commit).decode().split('\0'):
        if not row: continue
        meta, path = row.split('\t', 1); mode, kind, sha = meta.split()
        if kind != 'blob' or mode == '120000' or '/' not in path or path.startswith(SKIP): continue
        ext = os.path.splitext(path)[1].lower()
        out[path] = sha + (ext if ext[1:].isalnum() and len(ext) <= 9 else '')
    out.update(phone_of(commit, out))
    here = list(out)
    for new, old in MOVED:
        for path in here:
            if path.startswith(new) if new.endswith('/') else path.split(PHONE)[0] == new: out.setdefault(old + path[len(new):], out[path])
    return out

def live_files():
    """the pointers in v/, checked: a broken version file must not reach players"""
    head = git('rev-parse', 'HEAD').decode().strip(); out = {'v/main.json': pack({'ref': head, 'files': files_of(head)})}
    for path in git('ls-tree', '-r', '--name-only', 'HEAD', 'games/').decode().split('\n'):
        p = path.split('/')
        if len(p) != 3 or p[2] not in LIVE: continue
        body = git('show', 'HEAD:' + path); v = json.loads(body)
        if p[2] == 'version.json': subprocess.run(['git', '-C', ROOT, 'merge-base', '--is-ancestor', v['ref'], 'HEAD'], check=True)      # only commits of main have a list
        out[f'v/{p[1]}/{p[2]}'] = body
    return out

pack = lambda o: json.dumps(o, separators=(',', ':')).encode()

_token = ['', 0.0]
def token():
    if time.time() - _token[1] > TOKEN_S:
        r = urllib.request.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] + '&audience=meshmoor-upload', headers={'Authorization': 'Bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
        _token[:] = [json.load(urllib.request.urlopen(r, timeout=30))['value'], time.time()]
    return _token[0]

def call(method, key, body=None):
    for n in range(TRIES):
        h = {'Authorization': 'Bearer ' + token(), 'User-Agent': 'meshmoor-upload'}
        if body is not None: h.update({'x-sha256': hashlib.sha256(body).hexdigest(), 'Content-Type': 'application/octet-stream'})
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f'{URL}/{key}', data=body, method=method, headers=h), timeout=120))
        except (urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, 'code', 0)
            if n == TRIES - 1 or 400 <= code < 500 and code != 429: sys.exit(f'FAIL {method} {key}: {e}')
            time.sleep(2 ** n)

def main():
    live = live_files(); dry = '--dry-run' in sys.argv; have = set() if dry else set(call('GET', 'have')['have'])
    commits = [c for c in git('rev-list', '--reverse', 'HEAD').decode().split() if f'r/{c}.json' not in have]
    lists = {c: files_of(c) for c in commits}
    names = sorted({f for l in lists.values() for f in l.values()} - {k[2:] for k in have if k.startswith('o/')})
    print(f'{len(commits)} commits and {len(names)} files to store; live: {", ".join(sorted(live))}')
    if dry: return
    with ThreadPoolExecutor(JOBS) as pool:
        list(pool.map(lambda n: call('PUT', 'o/' + n, git('cat-file', 'blob', n.split('.')[0])), names))
        list(pool.map(lambda c: call('PUT', f'r/{c}.json', pack({'ref': c, 'files': lists[c]})), commits))
    for k, body in live.items(): call('PUT', k, body)
    print('done')

if __name__ == '__main__':
    if '--list' in sys.argv: print(json.dumps(files_of(sys.argv[sys.argv.index('--list') + 1])))
    else: main()
