"""Звук прототипа кодом: дрон, пульсы колец, удары плиток, тики строк, финальный удар."""
import sys, numpy as np, wave
SR, DUR = 48000, 12.0
n = int(SR * DUR)
t = np.arange(n) / SR
rng = np.random.default_rng(3)
out = np.zeros(n)
out += 0.08 * np.sin(2 * np.pi * 55 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t))
noise = rng.normal(0, 1, n)
k = np.exp(-np.arange(2000) / 600.0); noise = np.convolve(noise, k / k.sum(), "same")
out += 0.05 * noise


def add(sig, t0):
    i0 = int(t0 * SR); m = min(len(sig), n - i0)
    if m > 0:
        out[i0:i0 + m] += sig[:m]


def thump(f=70, d=0.5, a=0.5):
    tt = np.arange(int(SR * d)) / SR
    return a * np.sin(2 * np.pi * f * tt * np.exp(-tt * 2)) * np.exp(-tt * 7)


def hit(d=0.25, a=0.35):
    tt = np.arange(int(SR * d)) / SR
    return a * rng.normal(0, 1, len(tt)) * np.exp(-tt * 28)


def tick(a=0.12):
    tt = np.arange(int(SR * 0.03)) / SR
    return a * np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 150)


def whoosh(d=0.5, a=0.25):
    tt = np.arange(int(SR * d)) / SR
    return a * rng.normal(0, 1, len(tt)) * np.sin(np.pi * tt / d) ** 2


add(whoosh(1.0, 0.2), 0.0)
for i in range(3):
    add(thump(90, 0.6, 0.45), 0.5 + i * 0.45)
for i in range(5):
    add(tick(0.1), 0.35 + i * 0.22)
add(hit(0.3, 0.4), 1.0); add(thump(60, 0.5, 0.5), 1.02)
for i in range(6):
    add(tick(0.07), 2.2 + i * 0.22)
for t0 in (2.3, 2.7, 3.1, 3.5):
    add(whoosh(0.35, 0.22), t0 - 0.2); add(hit(0.25, 0.4), t0 + 0.1); add(thump(75, 0.45, 0.4), t0 + 0.1)
for i in range(5):
    add(tick(0.09), 3.9 + i * 0.4)
tt = np.arange(int(SR * 1.4)) / SR
add(0.12 * np.sin(2 * np.pi * (300 + 200 * tt) * tt) * np.sin(np.pi * tt / 1.4), 1.3)
add(hit(0.3, 0.45), 2.7); add(thump(55, 0.8, 0.6), 2.72)
add(thump(45, 1.6, 0.7), 10.2); add(whoosh(1.6, 0.18), 10.2)
out = np.tanh(out * 1.6) * 0.8
st = np.stack([out, out], 1)
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
