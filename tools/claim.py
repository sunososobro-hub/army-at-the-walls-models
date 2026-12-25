#!/usr/bin/env python3
"""Take a 精修 ticket so that nobody else can. Run inside a clone of meshmoor. Needs `gh`.
  python3 tools/claim.py        take the oldest free ticket (titles with 優先 go first)
  python3 tools/claim.py 106    take this one
Prints `GOT <n>` (exit 0), `TAKEN <n> <why>` or `NONE` (exit 1: do not touch that ticket).
The lock is the branch claim/<n>-<k>: GitHub accepts one push that creates it, every other push is refused. A ticket is free again when its worker
has given no sign of life (lock, comment, commit on refine/<n>) for IDLE hours, or when the newest comment says 交班; the next worker then takes k+1."""
import json, os, re, subprocess, sys, time, uuid
from datetime import datetime

REPO, IDLE = 'sunososobro-hub/meshmoor', 2

def run(*a):
    return subprocess.run(a, capture_output=True, text=True)

def gh(path, *more):
    r = run('gh', 'api', f'repos/{REPO}/{path}', *more)
    if r.returncode: sys.exit('gh: ' + r.stderr[:200])
    return r.stdout

def rows(path, jq):
    return [json.loads(l) for l in gh(path, '--paginate', '--jq', jq + '|@json').splitlines()]

def stamp(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()

def tickets():
    q = '.[]|select(.pull_request|not)|select(.title|startswith("精修"))|{n:.number,h:.title,b:(.body//""),l:[.labels[].name]}'
    return sorted((t for t in rows('issues?state=open&per_page=100', q) if 'needs-owner' not in t['l']), key=lambda t: ('優先' not in t['h'], t['n']))

def parts(t):
    m = re.search(r'^parts:(.*)$', t['b'], re.M)
    return set(re.findall(r'\w+', m[1])) if m else set()

def folders(t):
    return {f.rstrip('/') for f in re.findall(r'styles/[\w/]+', t['b'])}

def overlap(t, T):
    """an older open ticket that names the same part in the same folder; the older one wins"""
    for o in T:
        same = parts(t) & parts(o)
        if o['n'] < t['n'] and same and (not folders(t) or not folders(o) or folders(t) & folders(o)):
            return f"#{o['n']} already has {' '.join(sorted(same))}"

def busy(comments, locks, commit, now):
    """seconds since the last sign of life if somebody is on it, else None"""
    if comments and '交班' in comments[-1]['b']: comments, locks, commit = [], [], 0
    if not locks and not any('開工' in c['b'] for c in comments): return None
    last = max([stamp(c['t']) for c in comments] + locks + [commit])
    return now - last if now - last < IDLE * 3600 else None

def lock(n, k, remote='origin'):
    sha = run('git', '-c', 'user.name=claim', '-c', 'user.email=claim@users.noreply.github.com', 'commit-tree', 'HEAD^{tree}', '-m', f'claim #{n} {uuid.uuid4()}').stdout.strip()
    ref = f'refs/heads/claim/{n}-{k}'
    return bool(sha) and run('git', 'push', f'--force-with-lease={ref}:', remote, f'{sha}:{ref}').returncode == 0

def take(t, T):
    n = t['n']; why = overlap(t, T)
    if why: return why
    names = [b for b in rows(f'git/matching-refs/heads/claim/{n}-', '.[]|{r:.ref,s:.object.sha}')]
    locks = [stamp(json.loads(gh(f"git/commits/{b['s']}"))['committer']['date']) for b in names]
    C = rows(f'issues/{n}/comments?per_page=100', '.[]|{t:.created_at,b:.body}')
    head = rows(f'git/matching-refs/heads/refine/{n}', f'.[]|select(.ref=="refs/heads/refine/{n}")|{{s:.object.sha}}')
    commit = stamp(json.loads(gh(f"git/commits/{head[0]['s']}"))['committer']['date']) if head else 0
    idle = busy(C, locks, commit, time.time())
    if idle is not None: return f'somebody is on it, last sign {int(idle / 60)} min ago'
    k = 1 + max([int(b['r'].rsplit('-', 1)[1]) for b in names], default=0)
    if not lock(n, k): return 'somebody was faster (or the push failed)'
    gh(f'issues/{n}/comments', '-f', f"body=開工 {time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime())}（鎖 claim/{n}-{k}）")

def main():
    T = tickets(); want = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if want and want not in [t['n'] for t in T]: sys.exit(f'TAKEN {want} not an open 精修 ticket')
    for t in T:
        if want and t['n'] != want: continue
        why = take(t, T)
        if not why: return print('GOT', t['n'])
        print('TAKEN', t['n'], why)
    if not want: print('NONE')
    sys.exit(1)

if __name__ == '__main__': main()
