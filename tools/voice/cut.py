"""Cut lines out of clips into base/voice/<speaker>/<line>.mp3 and add them to base/voice/index.json.
usage: python3 tools/voice/cut.py spec.json
spec: {"<speaker>": {"clip": "x.mp4", "name": "年輕弩手", "lines": {"<file>": ["放箭", [[0.51, 0.98]]]}}}
Times come from listen.py. Several [start, end] pairs are joined and a long pause between them is shortened."""
import json, os, subprocess, sys
import numpy as np
from listen import RATE, load, words
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../base/voice')
LEAD, TAIL, FADE_IN, FADE_OUT, GAP = .05, .14, .015, .08, .12  # seconds
PEAK_DB, KBPS = -2.5, '96k'

def piece(x, a, b):
    y = x[int(max(0, a - LEAD) * RATE):int((b + TAIL) * RATE)].copy(); y -= y.mean()
    i, o = int(FADE_IN * RATE), int(FADE_OUT * RATE)
    y[:i] *= np.linspace(0, 1, i); y[-o:] *= np.linspace(1, 0, o)
    return y

spec = json.load(open(sys.argv[1])); idx = json.load(open(OUT + '/index.json'))
for who, S in spec.items():
    x = load(S['clip']); os.makedirs(f'{OUT}/{who}', exist_ok=True); I = idx.setdefault(who, {'name': S['name'], 'lines': {}})
    for f, (text, spans) in S['lines'].items():
        parts = []
        for j, (a, b) in enumerate(spans):
            parts.append(piece(x, a, b))
            if j < len(spans) - 1: parts.append(np.zeros(int(min(GAP, max(0, spans[j + 1][0] - b - LEAD - TAIL)) * RATE), np.float32))
        y = np.concatenate(parts); y *= 10 ** (PEAK_DB / 20) / np.abs(y).max(); p = f'{OUT}/{who}/{f}.mp3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', '-', '-c:a', 'libmp3lame', '-b:a', KBPS, '-map_metadata', '-1', p], input=y.astype(np.float32).tobytes(), check=True)
        I['lines'][f] = text; print(who, f, text, '| heard:', words(load(p)))
json.dump(idx, open(OUT + '/index.json', 'w'), ensure_ascii=False, indent=1)
