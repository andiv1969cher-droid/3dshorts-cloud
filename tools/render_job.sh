#!/usr/bin/env bash
# Одна задача матрицы: стилл (S1..S8) или кусок движения (M1a..M1d, M2a..M2c).
set -euo pipefail
JOB="$1"; OUT="${2:-out}"
SAMPLES="${SAMPLES:-96}"; MSAMPLES="${MSAMPLES:-24}"
RES="${RES:-1080x1920}"; MRES="${MRES:-540x960}"
BLENDER="${BLENDER:-$HOME/blender/blender}"
mkdir -p "$OUT"
case "$JOB" in
  *:*-*) NAME="${JOB%%:*}"; RANGE="${JOB#*:}"
       "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --film "$NAME" --frames "$RANGE" --fps "${FPS:-12}" --out "$OUT" --samples "$SAMPLES" --res "$RES" ;;
  S*|H*) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --shot "$JOB" --out "$OUT/$JOB.png" --samples "$SAMPLES" --res "$RES" ;;
  M1a) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M1 --frames 0-11  --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M1b) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M1 --frames 12-23 --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M1c) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M1 --frames 24-35 --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M1d) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M1 --frames 36-47 --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M2a) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M2 --frames 0-11  --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M2b) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M2 --frames 12-23 --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  M2c) "$BLENDER" -b -noaudio --python-exit-code 1 -P src/render.py -- --motion M2 --frames 24-35 --out "$OUT" --samples "$MSAMPLES" --res "$MRES" ;;
  *) echo "неизвестная задача $JOB" >&2; exit 1 ;;
esac
ls -la "$OUT"
