#!/usr/bin/env python3
"""Сборка ролика из кадров сцен: сегменты → склейки встык и наплывы → звук → mp4.

    assemble.py --frames all --fps 12 --voice audio/knecht.mp3 --out pack/preview.mp4

Монтажный лист берётся из src/film.py (без Blender: читаем только имена, t0, t1, xfade).
"""
import ast
import glob
import json
import os
import re
import subprocess
import sys


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def read_shots(path):
    """Достаём из film.py список кадров без импорта (там bpy)."""
    src = open(path, encoding="utf-8").read()
    shots = []
    for m in re.finditer(r'dict\(name="([A-Z0-9]+)",\s*t0=([\d.]+),\s*t1=([\d.]+),\s*ship="(\w+)",\s*cam=\w+,\s*xfade=([\d.]+)', src):
        shots.append(dict(name=m.group(1), t0=float(m.group(2)), t1=float(m.group(3)), ship=m.group(4), xfade=float(m.group(5))))
    return shots


def main():
    frames = arg("--frames", "all")
    fps = int(arg("--fps", "12"))
    voice = arg("--voice", "audio/knecht.mp3")
    out = arg("--out", "pack/preview.mp4")
    here = os.path.dirname(os.path.abspath(__file__))
    shots = read_shots(os.path.join(here, "..", "src", "film.py"))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    work = os.path.join(os.path.dirname(out) or ".", "work")
    os.makedirs(work, exist_ok=True)

    segs = []
    report = []
    for sh in shots:
        files = sorted(glob.glob(os.path.join(frames, "%s_*.png" % sh["name"])))
        need = int(round((sh["t1"] - sh["t0"] + sh["xfade"]) * fps))
        if not files:
            report.append("%s: НЕТ КАДРОВ (нужно %d)" % (sh["name"], need))
            continue
        if len(files) < need:
            report.append("%s: %d из %d кадров — хвост добит последним кадром" % (sh["name"], len(files), need))
            files = files + [files[-1]] * (need - len(files))
        lst = os.path.join(work, "%s.txt" % sh["name"])
        with open(lst, "w") as f:
            for p in files[:need]:
                f.write("file '%s'\nduration %.6f\n" % (os.path.abspath(p), 1.0 / fps))
            f.write("file '%s'\n" % os.path.abspath(files[need - 1]))
        seg = os.path.join(work, "seg_%s.mp4" % sh["name"])
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
             "-vf", "fps=%d,format=yuv420p" % fps, "-c:v", "libx264", "-crf", "16", "-preset", "fast", seg])
        segs.append((sh, seg, need / fps))

    # склейка: наплывы через xfade, остальное встык
    cur, cur_dur = None, 0.0
    cuts = []
    for sh, seg, dur in segs:
        if cur is None:
            cur, cur_dur = seg, dur
            prev = sh
            continue
        nxt = os.path.join(work, "acc_%s.mp4" % sh["name"])
        xf = prev["xfade"]
        if xf > 0:
            off = cur_dur - xf
            run(["ffmpeg", "-loglevel", "error", "-y", "-i", cur, "-i", seg,
                 "-filter_complex", "[0:v][1:v]xfade=transition=fade:duration=%.3f:offset=%.3f,format=yuv420p" % (xf, off),
                 "-c:v", "libx264", "-crf", "16", "-preset", "fast", nxt])
            cur_dur = cur_dur + dur - xf
        else:
            cuts.append(cur_dur)
            lst = os.path.join(work, "cat_%s.txt" % sh["name"])
            with open(lst, "w") as f:
                f.write("file '%s'\nfile '%s'\n" % (os.path.abspath(cur), os.path.abspath(seg)))
            run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", nxt])
            cur_dur = cur_dur + dur
        cur = nxt
        prev = sh

    # звук: эффекты кодом + голос
    fx = os.path.join(work, "fx.wav")
    run([sys.executable, os.path.join(here, "sound.py"), fx, "--cuts", ",".join("%.3f" % c for c in cuts)])
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", cur, "-i", voice, "-i", fx,
         "-filter_complex",
         "[1:a]aformat=channel_layouts=stereo,volume=1.0[v];[2:a]volume=0.9[f];[v][f]amix=inputs=2:duration=longest:normalize=0,"
         "loudnorm=I=-14:TP=-1.5:LRA=11[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    with open(os.path.splitext(out)[0] + "_report.txt", "w", encoding="utf-8") as f:
        f.write("длительность видео: %.2f с\n" % cur_dur)
        f.write("склейки встык: %s\n" % ", ".join("%.2f" % c for c in cuts))
        for r in report:
            f.write(r + "\n")
    print("\n".join(report) or "все сцены на месте", flush=True)
    print("ok", out, "%.2fs" % cur_dur)


if __name__ == "__main__":
    main()
