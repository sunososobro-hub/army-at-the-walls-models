#!/usr/bin/env python3
"""#318 CC0 footstep + ambience SFX, synthesized (no samples, public domain).

Generates into base/sfx/:
  steps/step_{road,tile,soil}_{1..4}.wav   single footsteps, 4 variants each
  ambience/street_loop.wav                 loopable street rumble
  ambience/birds_insects_loop.wav          loopable birds + insects

Run from repo root:  python3 tools/sfx_steps.py
Deterministic (fixed seeds); stdlib only.
"""
import math, os, random, struct, wave

SR = 44100
ROOT = os.path.join(os.path.dirname(__file__), "..", "base", "sfx")


def write_wav(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    gain = 0.89 / peak
    frames = b"".join(struct.pack("<h", int(max(-1, min(1, s * gain)) * 32767))
                       for s in samples)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(frames)
    print(path, len(samples) // SR, "s" if len(samples) >= SR else
          f"{len(samples)/SR:.2f}s")


def lowpass(xs, a):
    out, y = [], 0.0
    for x in xs:
        y += a * (x - y); out.append(y)
    return out


def footstep(surface, variant):
    rng = random.Random(hash((surface, variant)) & 0xffff)
    dur = {"road": 0.16, "tile": 0.13, "soil": 0.22}[surface]
    n = int(SR * dur)
    noise = [rng.uniform(-1, 1) for _ in range(n)]
    # surface brightness: tile bright click, road mid grit, soil dull thud
    a = {"road": 0.35, "tile": 0.75, "soil": 0.12}[surface]
    body = lowpass(noise, a)
    if surface == "soil":  # extra crunch grains
        for _ in range(14):
            i = rng.randrange(n // 2)
            for j in range(min(300, n - i)):
                body[i + j] += rng.uniform(-0.5, 0.5) * (1 - j / 300)
    f0 = {"road": 85, "tile": 140, "soil": 60}[surface] * rng.uniform(0.9, 1.1)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * (28 if surface != "soil" else 16))
        thump = math.sin(2 * math.pi * f0 * t) * math.exp(-t * 30)
        click = body[i] * env
        out.append(click * 0.8 + thump * (0.5 if surface != "tile" else 0.25))
    return out


def loopify(xs, fade_s=0.5):
    """Crossfade tail into head so the loop point is seamless."""
    f = int(SR * fade_s)
    out = xs[:-f]
    for i in range(f):
        w = i / f
        out[i] = out[i] * w + xs[len(xs) - f + i] * (1 - w)
    return out


def street_loop(seconds=12):
    rng = random.Random(3181)
    n = SR * seconds
    rumble = lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.02)
    hiss = lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.25)
    out = []
    for i in range(n):
        t = i / SR
        swell = 0.7 + 0.3 * math.sin(2 * math.pi * t / seconds)  # passing traffic
        out.append((rumble[i] * 2.2 + hiss[i] * 0.25) * swell)
    return loopify(out)


def birds_insects_loop(seconds=12):
    rng = random.Random(3182)
    n = SR * seconds
    out = [0.0] * n
    # insect bed: pulsing high sine clusters
    for base_f in (4200, 5100, 6300):
        ph = rng.uniform(0, 6.28)
        for i in range(n):
            t = i / SR
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 13 * t + ph)
            out[i] += 0.05 * pulse * math.sin(2 * math.pi * base_f * t)
    # bird chirps: descending FM sweeps at random times
    for _ in range(16):
        start = rng.randrange(n - SR)
        f_start = rng.uniform(2400, 4200)
        length = int(SR * rng.uniform(0.08, 0.22))
        for j in range(length):
            t = j / SR
            f = f_start * (1 - 0.35 * j / length) + 300 * math.sin(2 * math.pi * 30 * t)
            env = math.sin(math.pi * j / length)
            out[start + j] += 0.22 * env * math.sin(2 * math.pi * f * t)
    bed = lowpass([rng.uniform(-1, 1) for _ in range(n)], 0.05)
    return loopify([o + b * 0.3 for o, b in zip(out, bed)])


if __name__ == "__main__":
    for surface in ("road", "tile", "soil"):
        for v in range(1, 5):
            write_wav(os.path.join(ROOT, "steps", f"step_{surface}_{v}.wav"),
                      footstep(surface, v))
    write_wav(os.path.join(ROOT, "ambience", "street_loop.wav"), street_loop())
    write_wav(os.path.join(ROOT, "ambience", "birds_insects_loop.wav"),
              birds_insects_loop())
    print("done: 12 footsteps + 2 ambience loops (CC0, synthesized)")
