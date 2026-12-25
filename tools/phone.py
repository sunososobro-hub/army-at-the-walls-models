"""Small copies of big files for phones, in phone/ (same path). A game on a phone asks the list for '<path>@phone' first, then '<path>'.
  python3 tools/phone.py            make the missing and outdated copies
  python3 tools/phone.py --check    only say what is outdated
Changed a source file? Run this again. If you forget, nothing breaks: tools/r2/upload.py leaves an outdated copy out and phones get the full file.
Pictures are halved and saved as webp; a glb keeps everything but its built-in pictures, which are halved. Needs Pillow."""
import io, json, os, struct, subprocess, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MADE = os.path.join(ROOT, 'phone/made.json')
QUALITY, QUALITY_NORMAL, MIN_PX = 80, 90, 1024
C, G = 'styles/three-kingdoms/realistic/characters/', 'base/textures/ground/'
FILES = [C + 'wei_spear.glb'] + [f'{C}tex/{n}_{k}.jpg' for n in ('army_kit', 'army_rags', 'wei_sword') for k in ('base', 'normal', 'orm')] \
      + [f'styles/three-kingdoms/realistic/nature/tex/rocks_{k}.jpg' for k in 'cn'] + [f'{G}{n}_1024_{k}.webp' for n in ('mud', 'dry_grass', 'gravel') for k in 'chn']

sha = lambda p: subprocess.run(['git', '-C', ROOT, 'hash-object', p], capture_output=True, text=True, check=True).stdout.strip()
bump = lambda name: name.lower().endswith(('_n', '_normal', '_nrm'))
def halve(data, normal, fmt='WEBP'):
    im = Image.open(io.BytesIO(data)); im = im.convert('RGBA' if 'A' in im.getbands() else 'RGB'); out = io.BytesIO()
    if max(im.size) >= MIN_PX: im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    im.save(out, fmt, quality=QUALITY_NORMAL if normal else QUALITY, **({'method': 6} if fmt == 'WEBP' else {})); return out.getvalue()

def small_glb(b):
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); body = b[28 + n:]; pic = {i['bufferView']: i for i in j.get('images', []) if 'bufferView' in i}
    normal = {j['textures'][m['normalTexture']['index']]['source'] for m in j['materials'] if 'normalTexture' in m}; out = bytearray()
    for k, v in enumerate(j['bufferViews']):
        d = body[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if k in pic and pic[k]['mimeType'] == 'image/jpeg': s = halve(d, j['images'].index(pic[k]) in normal, 'JPEG'); d = s if len(s) < len(d) else d
        out += bytes(-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    out += bytes(-len(out) % 4); j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
    return struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)

made = json.load(open(MADE)) if os.path.exists(MADE) else {}; stale = 0
for f in FILES:
    now, stem = sha(f), os.path.splitext(f)[0]; to = 'phone/' + (f if f.endswith('.glb') else stem + '.webp')
    if made.get(f, {}).get('from') == now and os.path.exists(os.path.join(ROOT, to)): continue
    stale += 1
    if '--check' in sys.argv: print('outdated:', f); continue
    b = open(os.path.join(ROOT, f), 'rb').read(); s = small_glb(b) if f.endswith('.glb') else halve(b, bump(stem))
    os.makedirs(os.path.dirname(os.path.join(ROOT, to)), exist_ok=True); open(os.path.join(ROOT, to), 'wb').write(s); made[f] = {'from': now, 'file': to}
    print(f'{len(b) // 1024:5}K -> {len(s) // 1024:4}K {f}')
if '--check' not in sys.argv: json.dump({f: made[f] for f in FILES}, open(MADE, 'w'), indent=1)
print('ok' if not stale else f'{stale} ' + ('outdated' if '--check' in sys.argv else 'made'))
