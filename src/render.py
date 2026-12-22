"""Точка входа:
  blender -b -noaudio -P src/render.py -- --shot S1 --out out/S1.png --samples 96
  blender -b -noaudio -P src/render.py -- --motion M1 --frames 0-11 --res 540x960 --samples 24 --out out
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import common  # noqa: E402
import shots  # noqa: E402


def arg(name, default=None):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if name in argv:
        return argv[argv.index(name) + 1]
    return default


def flag(name):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return name in argv


def build(ship, opts):
    scn = common.reset()
    if ship == "modern":
        import ship_modern
        w = dict(sun_elev=13, sun_rot=205, sun_int=0.3, dust=4.0)
        w.update(opts.get("world", {}))
        common.world(scn, **w)
        info = ship_modern.build(scn, opts)
    else:
        import ship_old
        w = dict(sun_elev=11, sun_rot=160, sun_int=0.45, dust=2.5)
        w.update(opts.get("world", {}))
        common.world(scn, **w)
        info = ship_old.build(scn, opts)
    if opts.get("key"):
        common.key_sun(**opts["key"])
    for i, f in enumerate(opts.get("fill") or []):
        common.fill_light(name=f"Fill{i}", **f)
    if opts.get("post"):
        common.cinematic_post(scn, **(opts["post"] if isinstance(opts["post"], dict) else {}))
    return scn, info


def render_still(name, out, samples, res):
    sh = shots.STILLS[name]
    opts = dict(sh.get("opts", {}))
    opts.setdefault("ocean", True)
    scn, _ = build(sh["ship"], opts)
    loc, tgt, focal = sh["cam"]
    common.camera(scn, loc, tgt, focal, dof=sh.get("dof"))
    common.setup_render(scn, res[0], res[1], samples)
    scn.view_settings.exposure = opts.get("exposure", 0.25)
    scn.render.filepath = out
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER %s %.1fs -> %s" % (name, time.time() - t0, out), flush=True)


def render_motion(name, frames, out_dir, samples, res):
    mo = shots.MOTION[name]
    fps = mo["fps"]
    os.makedirs(out_dir, exist_ok=True)
    for f in frames:
        t = f / fps
        st = mo["fn"](t)
        opts = dict(st.get("opts", {}))
        opts.setdefault("ocean", True)
        scn, _ = build(mo["ship"], opts)
        loc, tgt, focal = st["cam"]
        common.camera(scn, loc, tgt, focal, dof=st.get("dof"))
        common.setup_render(scn, res[0], res[1], samples, fps=fps)
        scn.view_settings.exposure = opts.get("exposure", 0.25)
        path = os.path.join(out_dir, "%s_%04d.png" % (name, f))
        scn.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print("RENDER %s f%04d t=%.2f %.1fs -> %s" % (name, f, t, time.time() - t0, path), flush=True)


def render_film(shot_name, frames, out_dir, samples, res, fps):
    """Кадры одной сцены монтажного листа; локальное время tl = f/fps."""
    import film
    sh = film.by_name(shot_name)
    d = sh["t1"] - sh["t0"]
    os.makedirs(out_dir, exist_ok=True)
    for f in frames:
        tl = f / fps
        opts = dict(sh["opts"](tl, d))
        opts.setdefault("ocean", True)
        scn, _ = build(sh["ship"], opts)
        loc, tgt, focal, dof = sh["cam"](min(tl, d), d)
        common.camera(scn, loc, tgt, focal, dof=dof)
        common.setup_render(scn, res[0], res[1], samples, fps=fps)
        scn.view_settings.exposure = opts.get("exposure", 0.25)
        path = os.path.join(out_dir, "%s_%04d.png" % (shot_name, f))
        scn.render.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print("RENDER %s f%04d tl=%.2f %.1fs -> %s" % (shot_name, f, tl, time.time() - t0, path), flush=True)


def main():
    res = tuple(int(v) for v in arg("--res", "1080x1920").split("x"))
    samples = int(arg("--samples", "96"))
    if arg("--shot"):
        render_still(arg("--shot"), arg("--out", "out/still.png"), samples, res)
    elif arg("--film"):
        a, b = arg("--frames", "0-11").split("-")
        render_film(arg("--film"), range(int(a), int(b) + 1), arg("--out", "out"), samples, res, int(arg("--fps", "12")))
    elif arg("--motion"):
        a, b = arg("--frames", "0-11").split("-")
        render_motion(arg("--motion"), range(int(a), int(b) + 1), arg("--out", "out"), samples, res)
    else:
        sys.exit("нужно --shot или --motion")


if __name__ == "__main__":
    main()
