"""Общие помощники: сцена, рендер, примитивы из чистой геометрии (без операторов)."""
import math

import bmesh
import bpy
from mathutils import Vector


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return tuple(lerp(a[i], b[i], t) for i in range(3))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.unit_settings.system = "METRIC"
    return scn


def setup_render(scn, w, h, samples, fps=30):
    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    scn.cycles.use_adaptive_sampling = True
    scn.cycles.adaptive_threshold = 0.02
    scn.cycles.use_denoising = True
    scn.cycles.denoiser = "OPENIMAGEDENOISE"
    scn.cycles.denoising_use_gpu = False
    scn.cycles.max_bounces = 6
    scn.cycles.diffuse_bounces = 2
    scn.cycles.glossy_bounces = 3
    scn.cycles.transmission_bounces = 4
    scn.cycles.transparent_max_bounces = 8
    scn.cycles.volume_bounces = 0
    scn.cycles.volume_max_steps = 48
    scn.cycles.volume_step_rate = 4.0
    scn.cycles.sample_clamp_indirect = 8.0
    scn.cycles.blur_glossy = 1.0
    scn.render.resolution_x = w
    scn.render.resolution_y = h
    scn.render.resolution_percentage = 100
    scn.render.fps = fps
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGB"
    scn.render.film_transparent = False
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Medium High Contrast"
    scn.view_settings.exposure = 0.25


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def empty(name, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.location = loc
    return link(ob)


def _finish(me, weld=True):
    bm = bmesh.new()
    bm.from_mesh(me)
    if weld:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()


def mesh(name, verts, faces, mat=None, smooth_shade=False, parent=None, weld=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    _finish(me, weld)
    if smooth_shade:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    link(ob)
    if mat is not None:
        me.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    return ob


def box(name, center, size, mat, parent=None, rot=(0, 0, 0)):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    verts = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                verts.append((dx * sx, dy * sy, dz * sz))

    def i(a, b, c):
        return a * 4 + b * 2 + c

    faces = [
        (i(0, 0, 0), i(0, 1, 0), i(0, 1, 1), i(0, 0, 1)),
        (i(1, 0, 0), i(1, 0, 1), i(1, 1, 1), i(1, 1, 0)),
        (i(0, 0, 0), i(0, 0, 1), i(1, 0, 1), i(1, 0, 0)),
        (i(0, 1, 0), i(1, 1, 0), i(1, 1, 1), i(0, 1, 1)),
        (i(0, 0, 0), i(1, 0, 0), i(1, 1, 0), i(0, 1, 0)),
        (i(0, 0, 1), i(0, 1, 1), i(1, 1, 1), i(1, 0, 1)),
    ]
    ob = mesh(name, verts, faces, mat, parent=parent, weld=False)
    ob.location = center
    ob.rotation_euler = rot
    return ob


def cylinder(name, center, r, h, mat, n=48, parent=None, rot=(0, 0, 0), r_top=None):
    r2 = r if r_top is None else r_top
    verts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        verts.append((r * math.cos(a), r * math.sin(a), -h / 2))
    for k in range(n):
        a = 2 * math.pi * k / n
        verts.append((r2 * math.cos(a), r2 * math.sin(a), h / 2))
    faces = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(n, 2 * n)))
    ob = mesh(name, verts, faces, mat, smooth_shade=True, parent=parent, weld=False)
    me = ob.data
    me.polygons[-1].use_smooth = False
    me.polygons[-2].use_smooth = False
    ob.location = center
    ob.rotation_euler = rot
    return ob


def torus(name, center, R, r, mat, parent=None, rot=(0, 0, 0), n=40, m=14):
    verts = []
    for a in range(n):
        ta = 2 * math.pi * a / n
        for b in range(m):
            tb = 2 * math.pi * b / m
            verts.append(((R + r * math.cos(tb)) * math.cos(ta), (R + r * math.cos(tb)) * math.sin(ta), r * math.sin(tb)))
    faces = []
    for a in range(n):
        for b in range(m):
            faces.append((a * m + b, a * m + (b + 1) % m, ((a + 1) % n) * m + (b + 1) % m, ((a + 1) % n) * m + b))
    ob = mesh(name, verts, faces, mat, smooth_shade=True, parent=parent, weld=False)
    ob.location = center
    ob.rotation_euler = rot
    return ob


def ellipsoid(name, center, radii, mat, parent=None, n=40, m=24):
    verts = []
    for a in range(n):
        ta = 2 * math.pi * a / n
        for b in range(1, m):
            tb = math.pi * b / m
            verts.append((radii[0] * math.sin(tb) * math.cos(ta), radii[1] * math.sin(tb) * math.sin(ta), radii[2] * math.cos(tb)))
    top = len(verts)
    verts.append((0, 0, radii[2]))
    bot = len(verts)
    verts.append((0, 0, -radii[2]))
    rows = m - 1
    faces = []
    for a in range(n):
        a2 = (a + 1) % n
        faces.append((top, a2 * rows, a * rows))
        for b in range(rows - 1):
            faces.append((a * rows + b, a2 * rows + b, a2 * rows + b + 1, a * rows + b + 1))
        faces.append((a * rows + rows - 1, a2 * rows + rows - 1, bot))
    ob = mesh(name, verts, faces, mat, smooth_shade=True, parent=parent, weld=False)
    ob.location = center
    return ob


def strip(name, line_a, line_b, mat, parent=None, smooth_shade=False):
    """Лента квадов между двумя ломаными одинаковой длины."""
    n = len(line_a)
    verts = list(line_a) + list(line_b)
    faces = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
    return mesh(name, verts, faces, mat, smooth_shade=smooth_shade, parent=parent)


def loft(name, rings, mat, parent=None, cap_start=True, smooth_shade=True):
    """Обшивка по шпангоутам: кольца — открытые ломаные одной длины."""
    n = len(rings[0])
    verts = []
    for r in rings:
        verts.extend(r)
    faces = []
    for i in range(len(rings) - 1):
        for k in range(n - 1):
            faces.append((i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k))
    if cap_start:
        faces.append(tuple(range(n)))
    return mesh(name, verts, faces, mat, smooth_shade=smooth_shade, parent=parent)


def tube(name, points, radius, mat, parent=None, res=6, smooth=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("NURBS" if smooth else "POLY")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (co[0], co[1], co[2], 1.0)
    if smooth:
        sp.order_u = 3
        sp.use_endpoint_u = True
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.resolution_u = 8
    cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    cu.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    return ob


def polyline_length(points):
    return sum((Vector(points[i + 1]) - Vector(points[i])).length for i in range(len(points) - 1))


def camera(scn, loc, target, focal=35.0, dof=None, sensor=36.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = focal
    cd.sensor_width = sensor
    cd.sensor_fit = "AUTO"
    cd.clip_end = 5000
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dof[0]
        cd.dof.aperture_fstop = dof[1]
    cam = bpy.data.objects.new("Cam", cd)
    link(cam)
    aim(cam, loc, target)
    scn.camera = cam
    return cam


def aim(cam, loc, target):
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def point_light(name, loc, energy, color=(1, 1, 1), size=0.3):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    return link(ob)


def world(scn, sun_elev=13.0, sun_rot=205.0, sun_int=0.3, dust=4.0, sun_disc=True, fog=0.0, fog_color=None):
    w = bpy.data.worlds.new("World")
    scn.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = sun_disc
    sky.sun_size = math.radians(1.2)
    sky.sun_intensity = sun_int
    sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot)
    sky.altitude = 0
    sky.air_density = 1.6
    sky.dust_density = dust
    sky.ozone_density = 1.0
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    return w


def haze(center, size, height, density=0.0010, color=(0.72, 0.76, 0.8), anisotropy=0.4):
    """Дымка — ограниченный объём (коробка), а не объём мира: объём мира в Cycles
    съедает всё небо, потому что фон лежит на бесконечности."""
    m = bpy.data.materials.new("Haze")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    vol.inputs["Anisotropy"].default_value = anisotropy
    vol.inputs["Color"].default_value = (*color, 1)
    nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    ob = box("Haze", (center[0], center[1], center[2] + height / 2 - 40), (size, size, height), m)
    ob.visible_shadow = False
    return ob


def ocean(mat, center, t=3.0, size=120.0, repeat=8, res=7, scale=1.0, chop=1.3, wind=16.0, seabed_mat=None):
    me = bpy.data.meshes.new("OceanBase")
    me.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
    me.update()
    ob = bpy.data.objects.new("Ocean", me)
    link(ob)
    ob.location = center
    mod = ob.modifiers.new("Ocean", "OCEAN")
    mod.geometry_mode = "GENERATE"
    mod.resolution = res
    mod.viewport_resolution = 4
    mod.spatial_size = int(size)
    mod.repeat_x = int(repeat)
    mod.repeat_y = int(repeat)
    mod.wave_scale = scale
    mod.choppiness = chop
    mod.wind_velocity = wind
    mod.wave_alignment = 0.6
    mod.use_normals = True
    mod.use_foam = True
    mod.foam_coverage = 0.08
    mod.foam_layer_name = "foam"
    mod.time = t
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    if seabed_mat is not None:
        bed = box("Seabed", (center[0], center[1], -28), (4000, 4000, 1), seabed_mat)
    return ob


def key_sun(azimuth_deg, elevation_deg, strength=3.0, color=(1.0, 0.78, 0.55), angle_deg=1.0):
    """Ключевой солнечный свет: азимут — откуда светит (в плоскости xy), высота над горизонтом."""
    ld = bpy.data.lights.new("KeySun", "SUN")
    ld.energy = strength
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new("KeySun", ld)
    link(ob)
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    d = Vector((-math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), -math.sin(el)))
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def fill_light(loc, energy=120.0, color=(1.0, 0.8, 0.6), radius=1.2, name="Fill"):
    """Мягкий заполняющий свет с теневой стороны (точечный с большим радиусом)."""
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.visible_glossy = False   # не рисовать «блин» отражения на мокрой палубе
    link(ob)
    return ob


def cinematic_post(scn, glare=0.35, vignette=0.45, grain=0.06, warm=0.04):
    """Композитинг: блум на бликах, виньетка, зерно, тёплые света / холодные тени."""
    scn.use_nodes = True
    nt = scn.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    gl = nt.nodes.new("CompositorNodeGlare")
    gl.glare_type = "FOG_GLOW"
    gl.quality = "MEDIUM"
    gl.threshold = 1.0
    gl.size = 7
    gl.mix = -1.0 + 2.0 * glare
    nt.links.new(rl.outputs["Image"], gl.inputs["Image"])
    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = (1.0 - warm * 0.5, 1.0, 1.0 + warm * 0.8)
    cb.gamma = (1.0, 1.0, 1.0)
    cb.gain = (1.0 + warm, 1.0 + warm * 0.3, 1.0 - warm)
    nt.links.new(gl.outputs["Image"], cb.inputs["Image"])
    # виньетка
    mask = nt.nodes.new("CompositorNodeEllipseMask")
    mask.width = 1.15
    mask.height = 1.15
    blur = nt.nodes.new("CompositorNodeBlur")
    blur.filter_type = "FAST_GAUSS"
    blur.size_x = 420
    blur.size_y = 420
    blur.use_relative = False
    nt.links.new(mask.outputs["Mask"], blur.inputs["Image"])
    vig = nt.nodes.new("CompositorNodeMixRGB")
    vig.blend_type = "MULTIPLY"
    vig.inputs[0].default_value = vignette
    nt.links.new(cb.outputs["Image"], vig.inputs[1])
    nt.links.new(blur.outputs["Image"], vig.inputs[2])
    # зерно
    tex = bpy.data.textures.new("Grain", "NOISE")
    tn = nt.nodes.new("CompositorNodeTexture")
    tn.texture = tex
    gr = nt.nodes.new("CompositorNodeMixRGB")
    gr.blend_type = "OVERLAY"
    gr.inputs[0].default_value = grain
    nt.links.new(vig.outputs["Image"], gr.inputs[1])
    nt.links.new(tn.outputs["Color"], gr.inputs[2])
    disp = nt.nodes.new("CompositorNodeLensdist")
    disp.inputs["Dispersion"].default_value = 0.012
    nt.links.new(gr.outputs["Image"], disp.inputs["Image"])
    nt.links.new(disp.outputs["Image"], comp.inputs["Image"])
