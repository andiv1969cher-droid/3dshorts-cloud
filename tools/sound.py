#!/usr/bin/env python3
"""Звук ролика целиком кодом (numpy): море и ветер, удары волн, скрип каната и дерева,
ход плиты, низкий аккорд на «пути нагрузки», короткие свисты на склейках, щелчок
«трос замер», финальный удар. Пишет stereo WAV 48 кГц.

    sound.py out/fx.wav --cuts 3.45,5.10,...   (времена склеек встык)
"""
import math
import sys
import wave

import numpy as np

SR = 48000
DUR = 51.6
rng = np.random.default_rng(7)
T = np.arange(int(DUR * SR)) / SR
L = np.zeros_like(T)
R = np.zeros_like(T)


def db(x):
    return 10 ** (x / 20)


def lowpass(x, cutoff):
    # однополюсный фильтр, достаточно для шумов
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a * acc + (1 - a) * x[i]
        y[i] = acc
    return y


def lowpass_fast(x, cutoff):
    # через БПФ — быстрее для длинных массивов
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def bandpass_fast(x, lo, hi):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-6)) ** 4) / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def env(t0, attack, hold, release):
    e = np.zeros_like(T)
    i0 = int(t0 * SR)
    a = int(attack * SR)
    h = int(hold * SR)
    r = int(release * SR)
    seg = np.concatenate([np.linspace(0, 1, max(a, 1)), np.ones(h), np.linspace(1, 0, max(r, 1)) ** 2])
    i1 = min(len(T), i0 + len(seg))
    e[i0:i1] = seg[: i1 - i0]
    return e


def add(sig, gain_db, pan=0.0):
    g = db(gain_db)
    global L, R
    L += sig * g * math.sqrt(0.5 * (1 - pan))
    R += sig * g * math.sqrt(0.5 * (1 + pan))


# ── море и ветер (фон на весь ролик, тише под голосом) ─────────────────────
noise = rng.standard_normal(len(T))
sea = lowpass_fast(noise, 320) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.09 * T + 1.0)) * (0.7 + 0.3 * np.sin(2 * math.pi * 0.023 * T))
wind = bandpass_fast(rng.standard_normal(len(T)), 400, 1800) * (0.5 + 0.5 * np.sin(2 * math.pi * 0.05 * T) ** 2) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.17 * T + 2))
add(sea, -27, -0.2)
add(wind, -34, 0.3)
# на паруснике (5–20 с) ветер в снастях — свист повыше
whistle = bandpass_fast(rng.standard_normal(len(T)), 1200, 3200) * (0.5 + 0.5 * np.sin(2 * math.pi * 0.31 * T)) ** 3
add(whistle * env(5.0, 1.5, 12.5, 2.0), -36, -0.3)

# ── удары волны о борт ────────────────────────────────────────────────────
for t0, g in ((1.9, -20), (9.6, -24), (18.3, -21), (33.9, -26), (46.9, -23)):
    burst = lowpass_fast(rng.standard_normal(len(T)), 260) * env(t0, 0.03, 0.05, 1.1)
    foam = bandpass_fast(rng.standard_normal(len(T)), 900, 4000) * env(t0 + 0.08, 0.05, 0.3, 1.4)
    add(burst, g, -0.4)
    add(foam, g - 9, -0.1)

# ── скрип каната: прилипание-срыв на низкой частоте ───────────────────────
def creak(t0, dur, f0=85.0, g=-22, pan=0.2):
    e = env(t0, 0.04, dur * 0.6, dur * 0.4)
    ph = 2 * math.pi * f0 * T * (1 + 0.08 * np.sin(2 * math.pi * 7.0 * T))
    saw = 2 * ((ph / (2 * math.pi)) % 1.0) - 1
    stick = (np.sin(2 * math.pi * 23 * T) > 0.2).astype(float)
    sig = lowpass_fast(saw * stick, 900)
    add(sig * e, g, pan)


for t0, dur in ((0.35, 0.8), (3.5, 0.5), (25.9, 0.6), (34.8, 0.7), (35.6, 0.6)):
    creak(t0, dur)
# три витка — трос замер: щелчок-упор
click = bandpass_fast(rng.standard_normal(len(T)), 700, 5000) * env(37.0, 0.003, 0.02, 0.12)
thump = np.sin(2 * math.pi * 110 * T) * env(37.0, 0.004, 0.03, 0.25)
add(click, -16, 0.1)
add(thump, -18, 0.1)

# ── дерево парусника: скрип корпуса ───────────────────────────────────────
for t0, dur, f in ((7.6, 0.5, 320), (9.1, 0.4, 410), (11.8, 0.7, 260), (13.3, 0.5, 360), (15.4, 0.6, 290), (18.9, 0.4, 380)):
    e = env(t0, 0.08, dur * 0.5, dur * 0.5)
    sig = bandpass_fast(rng.standard_normal(len(T)), f, f * 2.4) * (0.6 + 0.4 * np.sin(2 * math.pi * 14 * T))
    add(sig * e, -27, -0.35)
# гул трюма при нырке (11.4–17.5)
hold = lowpass_fast(rng.standard_normal(len(T)), 120) * env(11.4, 1.0, 4.6, 1.5)
add(hold, -24, 0.0)

# ── низкий аккорд на «пути нагрузки» ──────────────────────────────────────
def drone(t0, dur, g=-27):
    e = env(t0, 0.9, max(0.0, dur - 1.8), 0.9)
    sig = (np.sin(2 * math.pi * 55 * T) + 0.6 * np.sin(2 * math.pi * 82.4 * T) + 0.35 * np.sin(2 * math.pi * 110 * T + 0.5)
           + 0.25 * np.sin(2 * math.pi * 164.8 * T) * np.sin(2 * math.pi * 0.7 * T))
    add(sig * e, g, 0.0)


drone(13.5, 4.2)
drone(27.4, 1.4, -31)
drone(44.3, 2.6)
drone(48.0, 1.0, -30)

# ── ход плиты палубы (40.75–42.4): мотор + металл ─────────────────────────
e = env(40.75, 0.35, 1.0, 0.45)
motor = (np.sin(2 * math.pi * 48 * T) + 0.5 * np.sin(2 * math.pi * 96 * T) + 0.3 * np.sin(2 * math.pi * 144 * T)) * (0.8 + 0.2 * np.sin(2 * math.pi * 11 * T))
metal = bandpass_fast(rng.standard_normal(len(T)), 1500, 6000) * (0.5 + 0.5 * np.sin(2 * math.pi * 6 * T) ** 2)
add(motor * e, -23, 0.3)
add(metal * e, -33, 0.3)
stop = np.sin(2 * math.pi * 70 * T) * env(42.4, 0.004, 0.05, 0.4)
add(stop, -22, 0.3)

# ── свисты на склейках ────────────────────────────────────────────────────
cuts = []
if "--cuts" in sys.argv:
    cuts = [float(v) for v in sys.argv[sys.argv.index("--cuts") + 1].split(",") if v.strip()]
for t0 in cuts:
    sw = bandpass_fast(rng.standard_normal(len(T)), 600, 5000) * env(t0 - 0.18, 0.12, 0.02, 0.2)
    add(sw, -30, 0.0)

# ── финал: трос ударяет о тумбу, всё стихает ─────────────────────────────
fin = np.sin(2 * math.pi * 62 * T) * env(50.75, 0.004, 0.04, 0.6) + bandpass_fast(rng.standard_normal(len(T)), 300, 2000) * env(50.75, 0.003, 0.03, 0.25)
add(fin, -17, 0.15)
# затухание фона в последние 0.8 с
fade = np.clip((DUR - T) / 0.8, 0, 1)
L *= fade
R *= fade

# ── нормализация и запись ─────────────────────────────────────────────────
peak = max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-9)
k = db(-3.0) / peak if peak > db(-3.0) else 1.0
data = np.stack([L * k, R * k], axis=1)
pcm = (np.clip(data, -1, 1) * 32767).astype("<i2")
out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "fx.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("ok", out, "%.1fs peak %.1f dB" % (DUR, 20 * math.log10(peak * k)))
