"""Find each spoken line in a clip and write down what is heard, to check the words before cutting.
usage: python3 tools/voice/listen.py clip.mp4 ...    prints: start end text
needs: ffmpeg, pip install sherpa-onnx numpy, and the model folder in $VOICE_MODEL:
  https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17.tar.bz2"""
import os, subprocess, sys
import numpy as np
RATE, HOP = 48000, 480          # HOP = 10 ms
JOIN, SHORTEST = 35, 8          # hops: shorter pauses stay in one line, shorter sounds are dropped
OVER_FLOOR, UNDER_PEAK = 12, 26 # dB: a line is louder than both of these
_rec = None

def load(path):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()

def words(y):
    global _rec
    if _rec is None:
        import sherpa_onnx
        m = os.environ['VOICE_MODEL']
        _rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=m + '/model.int8.onnx', tokens=m + '/tokens.txt', language='zh')
    y = np.interp(np.arange(0, len(y), 3), np.arange(len(y)), np.convolve(y, np.ones(3) / 3, 'same')).astype(np.float32)
    pad, s = np.zeros(4800, np.float32), _rec.create_stream()
    s.accept_waveform(RATE // 3, np.concatenate([pad, y, pad])); _rec.decode_stream(s)
    return s.result.text

def lines(x):
    e = np.array([10 * np.log10((x[i:i + HOP] ** 2).mean() + 1e-9) for i in range(0, len(x) - HOP, HOP)])
    out = []
    for i in np.where(e > max(np.percentile(e, 20) + OVER_FLOOR, e.max() - UNDER_PEAK))[0]:
        if out and i - out[-1][1] < JOIN: out[-1][1] = i
        else: out.append([i, i])
    return [(a / 100, b / 100) for a, b in out if b - a >= SHORTEST]

if __name__ == '__main__':
    for p in sys.argv[1:]:
        x = load(p); print('##', os.path.basename(p))
        for a, b in lines(x): print(f'  {a:.2f} {b:.2f} {words(x[int(max(0, a - .06) * RATE):int((b + .16) * RATE)])}')
