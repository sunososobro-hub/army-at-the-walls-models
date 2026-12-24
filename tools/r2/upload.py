"""Copy the library to R2 (run by .github/workflows/r2.yml on every push to main; plan: docs/r2-plan.md).
  python3 tools/r2/upload.py --dry-run     what would be stored, no network
Bucket layout:
  o/<git blob sha>.<ext>   one file. Same content = same name, so an unchanged file is stored once however many commits use it
  r/<commit>.json          {"ref": commit, "files": {path: "<git blob sha>.<ext>"}}, written last, so a list never names a missing file
Every commit of main gets a list; the ones already in the bucket are skipped."""
import hashlib, json, os, subprocess, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URL = os.environ.get('UPLOAD_URL', 'https://meshmoor-upload.sunososobro.workers.dev')
SKIP = ('docs/', 'tools/', '.github/')          # not game files; files in the repository root are skipped too
TRIES, TOKEN_S, JOBS = 4, 240, 8                # GitHub tokens live 5 minutes
git = lambda *a: subprocess.run(['git', '-C', ROOT, *a], capture_output=True, check=True).stdout

def files_of(commit):
    out = {}
    for row in git('ls-tree', '-r', '-z', commit).decode().split('\0'):
        if not row: continue
        meta, path = row.split('\t', 1); mode, kind, sha = meta.split()
        if kind != 'blob' or mode == '120000' or '/' not in path or path.startswith(SKIP): continue
        ext = os.path.splitext(path)[1].lower()
        out[path] = sha + (ext if ext[1:].isalnum() and len(ext) <= 9 else '')
    return out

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
    dry = '--dry-run' in sys.argv; have = set() if dry else set(call('GET', 'have')['have'])
    commits = [c for c in git('rev-list', '--reverse', 'HEAD').decode().split() if f'r/{c}.json' not in have]
    lists = {c: files_of(c) for c in commits}
    names = sorted({f for l in lists.values() for f in l.values()} - {k[2:] for k in have if k.startswith('o/')})
    print(f'{len(commits)} commits and {len(names)} files to store')
    if dry: return
    with ThreadPoolExecutor(JOBS) as pool:
        list(pool.map(lambda n: call('PUT', 'o/' + n, git('cat-file', 'blob', n.split('.')[0])), names))
        list(pool.map(lambda c: call('PUT', f'r/{c}.json', json.dumps({'ref': c, 'files': lists[c]}, separators=(',', ':')).encode()), commits))
    print('done')

if __name__ == '__main__': main()
