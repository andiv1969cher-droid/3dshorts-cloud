"""Печатает JSON-список задач матрицы для film.yml.
Запуск: blender -b --python-exit-code 1 -P tools/plan_film.py -- --fps 12 --chunk 24"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import film  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
fps = int(argv[argv.index("--fps") + 1]) if "--fps" in argv else 12
chunk = int(argv[argv.index("--chunk") + 1]) if "--chunk" in argv else 24
jobs = film.plan(fps, chunk)
print("PLAN " + json.dumps(jobs), flush=True)
