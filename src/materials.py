"""Материалы — всё процедурно, без текстур-файлов. У «призрачных» материалов есть
узел Value с именем ghost (0 — обычный, 1 — прозрачный каркас)."""
import bpy


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    return m, nt, bsdf, out


def _rgb(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # sRGB -> linear
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)


def _ramp(nt, stops):
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], stops[0][1]
    els[1].position, els[1].color = stops[1][0], stops[1][1]
    for pos, col in stops[2:]:
        e = els.new(pos)
        e.color = col
    return cr


def _noise(nt, scale, detail=3.0, rough=0.5, coords=None, out="Fac"):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    if coords is not None:
        nt.links.new(coords, n.inputs["Vector"])
    return n.outputs[out]


def _mix_color(nt, fac, a, b):
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    nt.links.new(fac, mx.inputs[0])
    if isinstance(a, tuple):
        mx.inputs[6].default_value = a
    else:
        nt.links.new(a, mx.inputs[6])
    if isinstance(b, tuple):
        mx.inputs[7].default_value = b
    else:
        nt.links.new(b, mx.inputs[7])
    return mx.outputs[2]


def _math(nt, op, a, b=None, c=None):
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    if isinstance(a, (int, float)):
        m.inputs[0].default_value = a
    else:
        nt.links.new(a, m.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            m.inputs[1].default_value = b
        else:
            nt.links.new(b, m.inputs[1])
    if c is not None:
        if isinstance(c, (int, float)):
            m.inputs[2].default_value = c
        else:
            nt.links.new(c, m.inputs[2])
    return m.outputs[0]


def _bump(nt, height, strength=0.3, distance=0.02):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height, b.inputs["Height"])
    return b.outputs["Normal"]


def _ghostify(m, nt, shader, out, edge=(0.55, 0.8, 1.0, 1)):
    """Подмешивает прозрачность с подсветкой граней; управляется узлом ghost.
    `shader` — выходной сокет обычного шейдера поверхности."""
    g = nt.nodes.new("ShaderNodeValue")
    g.name = "ghost"
    g.outputs[0].default_value = 0.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = edge
    em.inputs["Strength"].default_value = 1.6
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    edge_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], edge_mix.inputs[0])
    nt.links.new(tr.outputs[0], edge_mix.inputs[1])
    nt.links.new(em.outputs[0], edge_mix.inputs[2])
    # ещё одна прозрачность поверх, чтобы призрак был лёгким
    thin = nt.nodes.new("ShaderNodeMixShader")
    thin.inputs[0].default_value = 0.3
    nt.links.new(tr.outputs[0], thin.inputs[1])
    nt.links.new(edge_mix.outputs[0], thin.inputs[2])
    final = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.outputs[0], final.inputs[0])
    nt.links.new(shader, final.inputs[1])
    nt.links.new(thin.outputs[0], final.inputs[2])
    nt.links.new(final.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "DITHERED"
    except Exception:
        pass
    return m


def set_ghost(mats, value):
    for m in mats:
        n = m.node_tree.nodes.get("ghost")
        if n is not None:
            n.outputs[0].default_value = value


# ─── сталь / краска ────────────────────────────────────────────────────────

def deck_paint(name="DeckPaint", base="#2f4a44", worn="#56655f", puddles=True):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wear = _noise(nt, 0.35, 4, 0.55, tc.outputs["Object"])
    wear_r = _ramp(nt, [(0.42, (0, 0, 0, 1)), (0.62, (1, 1, 1, 1))])
    nt.links.new(wear, wear_r.inputs[0])
    col = _mix_color(nt, wear_r.outputs[0], _rgb(base), _rgb(worn))
    grain = _noise(nt, 40, 6, 0.7, tc.outputs["Object"])
    rough = _ramp(nt, [(0.3, (0.55, 0.55, 0.55, 1)), (0.7, (0.3, 0.3, 0.3, 1))])
    nt.links.new(grain, rough.inputs[0])
    rough_out = rough.outputs[0]
    if puddles:
        pud = _noise(nt, 0.22, 2, 0.4, tc.outputs["Object"])
        pud_r = _ramp(nt, [(0.56, (1, 1, 1, 1)), (0.6, (0, 0, 0, 1))])
        nt.links.new(pud, pud_r.inputs[0])
        # в лужах: гладко и темнее
        rough_out = _mix_color(nt, pud_r.outputs[0], rough_out, (0.04, 0.04, 0.04, 1))
        col = _mix_color(nt, pud_r.outputs[0], col, _mix_color(nt, pud_r.outputs[0], col, (0.02, 0.03, 0.03, 1)))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough_out, bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, grain, 0.08, 0.01), bsdf.inputs["Normal"])
    return _ghostify(m, nt, bsdf.outputs[0], out)


def raw_steel(name="RawSteel", base="#6c6e70", rust="#5b3a24"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = _noise(nt, 0.6, 5, 0.6, tc.outputs["Object"])
    r1 = _ramp(nt, [(0.5, (0, 0, 0, 1)), (0.68, (1, 1, 1, 1))])
    nt.links.new(n1, r1.inputs[0])
    col = _mix_color(nt, r1.outputs[0], _rgb(base), _rgb(rust))
    grain = _noise(nt, 25, 6, 0.75, tc.outputs["Object"])
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Metallic"].default_value = 0.35
    nt.links.new(_bump(nt, grain, 0.15, 0.01), bsdf.inputs["Normal"])
    return m


def bitt_paint(name="BittPaint"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = _noise(nt, 6, 5, 0.6, tc.outputs["Object"])
    r = _ramp(nt, [(0.45, _rgb("#17191b")), (0.75, _rgb("#3a3c3e"))])
    nt.links.new(n, r.inputs[0])
    nt.links.new(r.outputs[0], bsdf.inputs["Base Color"])
    rr = _ramp(nt, [(0.3, (0.25, 0.25, 0.25, 1)), (0.8, (0.5, 0.5, 0.5, 1))])
    nt.links.new(n, rr.inputs[0])
    nt.links.new(rr.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.2
    nt.links.new(_bump(nt, _noise(nt, 60, 4, 0.7, tc.outputs["Object"]), 0.06, 0.005), bsdf.inputs["Normal"])
    return m


def hull_paint(name="HullPaint", top="#101d33", boot="#d8d4c8", bottom="#7a2b22", wl=0.0):
    """Цвет по мировой высоте: ниже ватерлинии — сурик, полоса, выше — тёмно-синий."""
    m, nt, bsdf, out = _new(name)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    z = sep.outputs["Z"]
    below = _math(nt, "LESS_THAN", z, wl + 0.6)
    band = _math(nt, "LESS_THAN", z, wl + 1.6)
    col = _mix_color(nt, band, _rgb(top), _rgb(boot))
    col = _mix_color(nt, below, col, _rgb(bottom))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # потёки ржавчины — вытянуты по вертикали, едва заметны
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (6.0, 6.0, 0.35)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    streak = _noise(nt, 0.8, 4, 0.55, mp.outputs[0])
    sr = _ramp(nt, [(0.6, (0, 0, 0, 1)), (0.8, (0.45, 0.45, 0.45, 1))])
    nt.links.new(streak, sr.inputs[0])
    col = _mix_color(nt, sr.outputs[0], col, _rgb("#5a4536"))
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.5
    nt.links.new(_bump(nt, _noise(nt, 12, 4, 0.6, tc.outputs["Object"]), 0.05, 0.01), bsdf.inputs["Normal"])
    # изнутри борт — голый грунтованный металл, не наружная окраска
    inner = nt.nodes.new("ShaderNodeBsdfPrincipled")
    inner.inputs["Base Color"].default_value = _rgb("#5f6265")
    inner.inputs["Roughness"].default_value = 0.62
    inner.inputs["Metallic"].default_value = 0.3
    nt.links.new(_bump(nt, _noise(nt, 20, 5, 0.7, tc.outputs["Object"]), 0.12, 0.01), inner.inputs["Normal"])
    side = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], side.inputs[0])
    nt.links.new(bsdf.outputs[0], side.inputs[1])
    nt.links.new(inner.outputs[0], side.inputs[2])
    return _ghostify(m, nt, side.outputs[0], out)


def white_paint(name="WhitePaint"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grime = _noise(nt, 0.5, 5, 0.6, tc.outputs["Object"])
    r = _ramp(nt, [(0.4, _rgb("#e9e6dd")), (0.8, _rgb("#9c9a92"))])
    nt.links.new(grime, r.inputs[0])
    nt.links.new(r.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.4
    return _ghostify(m, nt, bsdf.outputs[0], out)


def dark_glass(name="DarkGlass"):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = _rgb("#0b141b")
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["Specular IOR Level"].default_value = 0.8
    return m


def oilskin(name="Oilskin"):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = _rgb("#1a1d20")
    bsdf.inputs["Roughness"].default_value = 0.72   # матовая ткань, не пластик (этап 4)
    bsdf.inputs["Coat Weight"].default_value = 0.0
    return m


def lamp_glass(name="LampGlass", color=(1.0, 0.72, 0.45)):
    m, nt, bsdf, out = _new(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = 25
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def glow(name="Glow", color=(1.0, 0.45, 0.1), strength=40.0):
    m, nt, bsdf, out = _new(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


# ─── канат ────────────────────────────────────────────────────────────────

def rope(name, length_m, color="#cfc8b4", dark="#7d7461", pitch=0.11, wet=True):
    """Витой канат: пряди идут по спирали. UV: x — вдоль, y — по окружности."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    sl = nt.nodes.new("ShaderNodeValue")
    sl.name = "slide"
    sl.outputs[0].default_value = 0.0
    along = _math(nt, "MULTIPLY_ADD", sep.outputs["X"], length_m / pitch, _math(nt, "MULTIPLY", sl.outputs[0], length_m / pitch))
    phase = _math(nt, "ADD", along, sep.outputs["Y"])
    frac = _math(nt, "FRACT", _math(nt, "MULTIPLY", phase, 3.0))
    # профиль пряди: 0..1..0
    prof = _math(nt, "MULTIPLY", _math(nt, "SINE", _math(nt, "MULTIPLY", frac, 3.14159)), 1.0)
    fiber = _noise(nt, 90, 4, 0.7, tc.outputs["Object"])
    fine = _math(nt, "MULTIPLY_ADD", fiber, 0.15, prof)
    cr = _ramp(nt, [(0.15, _rgb(dark)), (0.9, _rgb(color))])
    nt.links.new(fine, cr.inputs[0])
    nt.links.new(cr.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55 if wet else 0.8
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    nt.links.new(_bump(nt, fine, 0.6, 0.01), bsdf.inputs["Normal"])
    g = nt.nodes.new("ShaderNodeValue")
    g.name = "glow"
    g.outputs[0].default_value = 0.0
    emc = _math(nt, "MULTIPLY", g.outputs[0], 6.0)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.15, 1)
    nt.links.new(emc, bsdf.inputs["Emission Strength"])
    return m


def set_glow(mats, value):
    for m in mats:
        n = m.node_tree.nodes.get("glow")
        if n is not None:
            n.outputs[0].default_value = value


def set_slide(mats, value):
    """Сдвиг прядей вдоль каната (в долях длины) — канат «ползёт»."""
    for m in mats:
        n = m.node_tree.nodes.get("slide")
        if n is not None:
            n.outputs[0].default_value = value


# ─── дерево ───────────────────────────────────────────────────────────────

def _wood_base(nt, bsdf, coords, light, dark, scale=1.0, rough=0.62):
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coords, sep.inputs[0])
    # волокна тянутся вдоль x: сжимаем x
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs["X"], 0.08 * scale), comb.inputs[0])
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs["Y"], 2.5 * scale), comb.inputs[1])
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs["Z"], 2.5 * scale), comb.inputs[2])
    grain = _noise(nt, 6, 5, 0.7, comb.outputs[0])
    cr = _ramp(nt, [(0.35, _rgb(dark)), (0.7, _rgb(light))])
    nt.links.new(grain, cr.inputs[0])
    nt.links.new(cr.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(_bump(nt, grain, 0.2, 0.01), bsdf.inputs["Normal"])
    return cr.outputs[0]


def deck_planks(name="DeckPlanks", light="#9a8564", dark="#5e4a30", plank_len=4.0, plank_w=0.24):
    """Палубные доски вдоль x: кирпичная сетка швов поверх древесины."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    col = _wood_base(nt, bsdf, tc.outputs["Object"], light, dark)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = plank_len
    br.inputs["Row Height"].default_value = plank_w
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (0.9, 0.9, 0.9, 1)
    br.inputs["Mortar"].default_value = (0.05, 0.04, 0.03, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    mixed = nt.nodes.new("ShaderNodeMix")
    mixed.data_type = "RGBA"
    mixed.blend_type = "MULTIPLY"
    mixed.inputs[0].default_value = 1.0
    nt.links.new(col, mixed.inputs[6])
    nt.links.new(br.outputs["Color"], mixed.inputs[7])
    nt.links.new(mixed.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, br.outputs["Fac"], 0.5, 0.01), bsdf.inputs["Normal"])
    return _ghostify(m, nt, bsdf.outputs[0], out, edge=(1.0, 0.8, 0.5, 1))


def hull_wood(name="HullWood", light="#3b2a1a", dark="#1d140c"):
    """Тёмная просмолённая обшивка: доски вдоль x, ряды по z."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    col = _wood_base(nt, bsdf, tc.outputs["Object"], light, dark, rough=0.5)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(sep.outputs["X"], comb.inputs[0])
    nt.links.new(sep.outputs["Z"], comb.inputs[1])
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.015
    br.inputs["Brick Width"].default_value = 5.0
    br.inputs["Row Height"].default_value = 0.3
    br.inputs["Color1"].default_value = (1, 1, 1, 1)
    br.inputs["Color2"].default_value = (0.85, 0.85, 0.85, 1)
    br.inputs["Mortar"].default_value = (0.1, 0.08, 0.06, 1)
    nt.links.new(comb.outputs[0], br.inputs["Vector"])
    mixed = nt.nodes.new("ShaderNodeMix")
    mixed.data_type = "RGBA"
    mixed.blend_type = "MULTIPLY"
    mixed.inputs[0].default_value = 1.0
    nt.links.new(col, mixed.inputs[6])
    nt.links.new(br.outputs["Color"], mixed.inputs[7])
    nt.links.new(mixed.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, br.outputs["Fac"], 0.6, 0.015), bsdf.inputs["Normal"])
    return _ghostify(m, nt, bsdf.outputs[0], out, edge=(1.0, 0.8, 0.5, 1))


def oak(name="Oak", light="#6b4f31", dark="#3a2715"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    _wood_base(nt, bsdf, tc.outputs["Object"], light, dark, scale=1.5, rough=0.6)
    return m


def tar_rope(name, length_m):
    return rope(name, length_m, color="#8a7046", dark="#3e2e18", pitch=0.2, wet=False)


# ─── вода ─────────────────────────────────────────────────────────────────

def water(name="Water", deep="#0a2a31"):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = _rgb(deep)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Transmission Weight"].default_value = 0.85
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "foam"
    foam = _math(nt, "MULTIPLY", attr.outputs["Fac"], 1.4)
    col = _mix_color(nt, foam, _rgb(deep), (0.9, 0.92, 0.9, 1))
    nt.links.new(col, bsdf.inputs["Base Color"])
    rough = _mix_color(nt, foam, (0.04, 0.04, 0.04, 1), (0.7, 0.7, 0.7, 1))
    nt.links.new(rough, bsdf.inputs["Roughness"])
    trans = _math(nt, "SUBTRACT", 0.85, foam)
    nt.links.new(trans, bsdf.inputs["Transmission Weight"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ripple = _noise(nt, 1.8, 6, 0.65, tc.outputs["Object"])
    nt.links.new(_bump(nt, ripple, 0.25, 0.05), bsdf.inputs["Normal"])
    return m


def seabed(name="Seabed"):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = _rgb("#04161a")
    bsdf.inputs["Roughness"].default_value = 1.0
    return m


# ─── «геройские» версии материалов: износ по кромкам, ржавчина, рифление ───

def _pointiness_mask(nt, lo=0.5, hi=0.58):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    cr = _ramp(nt, [(lo, (0, 0, 0, 1)), (hi, (1, 1, 1, 1))])
    nt.links.new(geo.outputs["Pointiness"], cr.inputs[0])
    return cr.outputs[0]


def bitt_paint_hero(name="BittPaintHero"):
    """Чёрная краска, облупленная по кромкам до металла; ржавые потёки снизу;
    отполированный пояс там, где трётся трос."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    z = sep.outputs["Z"]
    paint_n = _noise(nt, 7, 5, 0.6, tc.outputs["Object"])
    paint = _ramp(nt, [(0.4, _rgb("#141617")), (0.8, _rgb("#30322f"))])
    nt.links.new(paint_n, paint.inputs[0])
    # сколы: у верхней кромки и у основания (локальная z тумбы -0.575..0.575), по шуму
    rim = _math(nt, "MAXIMUM", _math(nt, "GREATER_THAN", z, 0.47), _math(nt, "LESS_THAN", z, -0.5))
    chip_n = _noise(nt, 22, 4, 0.7, tc.outputs["Object"])
    chip = _math(nt, "MULTIPLY", rim, _math(nt, "GREATER_THAN", chip_n, 0.52))
    chip = _math(nt, "MAXIMUM", chip, _math(nt, "GREATER_THAN", _noise(nt, 9, 3, 0.6, tc.outputs["Object"]), 0.72))
    # пояс износа по высоте тумбы (локальная z цилиндра: -h/2..h/2)
    band = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", z, -0.55), _math(nt, "LESS_THAN", z, -0.12))
    band = _math(nt, "MULTIPLY", band, _math(nt, "GREATER_THAN", _noise(nt, 9, 3, 0.5, tc.outputs["Object"]), 0.35))
    bare = _math(nt, "MAXIMUM", chip, _math(nt, "MULTIPLY", band, 0.8))
    # ржавчина снизу: потёки
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (5.0, 5.0, 0.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    rust_n = _noise(nt, 2.5, 4, 0.6, mp.outputs[0])
    low = _ramp(nt, [(0.12, (1, 1, 1, 1)), (0.55, (0, 0, 0, 1))])
    nt.links.new(_math(nt, "ADD", z, 0.6), low.inputs[0])
    rust = _math(nt, "MULTIPLY", low.outputs[0], _math(nt, "GREATER_THAN", rust_n, 0.5))
    col = _mix_color(nt, bare, paint.outputs[0], _rgb("#8a8d8f"))
    col = _mix_color(nt, rust, col, _rgb("#6b3a1e"))
    nt.links.new(col, bsdf.inputs["Base Color"])
    metal = _math(nt, "MULTIPLY", bare, 0.9)
    nt.links.new(metal, bsdf.inputs["Metallic"])
    rough = _mix_color(nt, bare, (0.42, 0.42, 0.42, 1), (0.22, 0.22, 0.22, 1))
    rough = _mix_color(nt, rust, rough, (0.85, 0.85, 0.85, 1))
    nt.links.new(rough, bsdf.inputs["Roughness"])
    h = _math(nt, "ADD", _math(nt, "MULTIPLY", chip, -1.0), _math(nt, "MULTIPLY", _noise(nt, 70, 4, 0.7, tc.outputs["Object"]), 0.25))
    nt.links.new(_bump(nt, h, 0.5, 0.004), bsdf.inputs["Normal"])
    bsdf.inputs["Coat Weight"].default_value = 0.25
    bsdf.inputs["Coat Roughness"].default_value = 0.15
    return m


def deck_paint_hero(name="DeckPaintHero", base="#2f4a44", worn="#56655f"):
    """Мокрая палуба: рифление против скольжения, швы листов с ржавой обводкой, лужи."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wear = _noise(nt, 0.35, 4, 0.55, tc.outputs["Object"])
    wear_r = _ramp(nt, [(0.42, (0, 0, 0, 1)), (0.62, (1, 1, 1, 1))])
    nt.links.new(wear, wear_r.inputs[0])
    col = _mix_color(nt, wear_r.outputs[0], _rgb(base), _rgb(worn))
    # швы листов
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.02
    br.inputs["Brick Width"].default_value = 6.0
    br.inputs["Row Height"].default_value = 2.4
    br.inputs["Color1"].default_value = (0, 0, 0, 1)
    br.inputs["Color2"].default_value = (0, 0, 0, 1)
    br.inputs["Mortar"].default_value = (1, 1, 1, 1)
    nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
    seam = br.outputs["Fac"]
    rust_n = _noise(nt, 14, 4, 0.65, tc.outputs["Object"])
    seam_rust = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", _noise(nt, 2.0, 3, 0.5, tc.outputs["Object"]), 0.45),
                      _math(nt, "GREATER_THAN", rust_n, 0.35))
    # ржавая обводка чуть шире шва
    br2 = nt.nodes.new("ShaderNodeTexBrick")
    br2.offset = 0.5
    br2.inputs["Scale"].default_value = 1.0
    br2.inputs["Mortar Size"].default_value = 0.09
    br2.inputs["Brick Width"].default_value = 6.0
    br2.inputs["Row Height"].default_value = 2.4
    br2.inputs["Color1"].default_value = (0, 0, 0, 1)
    br2.inputs["Color2"].default_value = (0, 0, 0, 1)
    br2.inputs["Mortar"].default_value = (1, 1, 1, 1)
    nt.links.new(tc.outputs["Object"], br2.inputs["Vector"])
    rust = _math(nt, "MULTIPLY", br2.outputs["Fac"], seam_rust)
    col = _mix_color(nt, rust, col, _rgb("#5e3a22"))
    col = _mix_color(nt, seam, col, _rgb("#1a2321"))
    # рифление: точки
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 28.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    dots = _ramp(nt, [(0.18, (1, 1, 1, 1)), (0.26, (0, 0, 0, 1))])
    nt.links.new(vor.outputs["Distance"], dots.inputs[0])
    grain = _noise(nt, 40, 6, 0.7, tc.outputs["Object"])
    # лужи
    pud = _noise(nt, 0.22, 2, 0.4, tc.outputs["Object"])
    pud_r = _ramp(nt, [(0.56, (1, 1, 1, 1)), (0.6, (0, 0, 0, 1))])
    nt.links.new(pud, pud_r.inputs[0])
    rough = _ramp(nt, [(0.3, (0.6, 0.6, 0.6, 1)), (0.7, (0.35, 0.35, 0.35, 1))])
    nt.links.new(grain, rough.inputs[0])
    rough_out = _mix_color(nt, rust, rough.outputs[0], (0.9, 0.9, 0.9, 1))
    rough_out = _mix_color(nt, pud_r.outputs[0], rough_out, (0.03, 0.03, 0.03, 1))
    col = _mix_color(nt, pud_r.outputs[0], col, _mix_color(nt, 0.5 if False else pud_r.outputs[0], col, (0.02, 0.03, 0.03, 1)))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough_out, bsdf.inputs["Roughness"])
    # рельеф: точки вверх, швы вниз, в лужах рельефа нет
    h = _math(nt, "ADD", _math(nt, "MULTIPLY", dots.outputs[0], 0.6), _math(nt, "MULTIPLY", seam, -1.0))
    h = _math(nt, "ADD", h, _math(nt, "MULTIPLY", grain, 0.12))
    h = _math(nt, "MULTIPLY", h, _math(nt, "SUBTRACT", 1.0, pud_r.outputs[0]))
    nt.links.new(_bump(nt, h, 0.35, 0.006), bsdf.inputs["Normal"])
    return _ghostify(m, nt, bsdf.outputs[0], out)


def rope_hero(name, length_m, color="#d2cbb6", dark="#6f6652", pitch=0.11):
    """Канат с ворсом: пряди, волокна поперёк пряди, влажные блики."""
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs[0])
    sl = nt.nodes.new("ShaderNodeValue")
    sl.name = "slide"
    sl.outputs[0].default_value = 0.0
    along = _math(nt, "MULTIPLY_ADD", sep.outputs["X"], length_m / pitch, _math(nt, "MULTIPLY", sl.outputs[0], length_m / pitch))
    phase = _math(nt, "ADD", along, sep.outputs["Y"])
    frac = _math(nt, "FRACT", _math(nt, "MULTIPLY", phase, 3.0))
    prof = _math(nt, "SINE", _math(nt, "MULTIPLY", frac, 3.14159))
    # волокна внутри пряди: идут под углом к пряди
    fib_phase = _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", sep.outputs["Y"], 18.0), _math(nt, "MULTIPLY", along, 0.5))
    fib = _math(nt, "ABSOLUTE", _math(nt, "SINE", _math(nt, "MULTIPLY", fib_phase, 3.14159)))
    fuzz = _noise(nt, 160, 5, 0.75, tc.outputs["Object"])
    h = _math(nt, "ADD", prof, _math(nt, "MULTIPLY", fib, 0.18))
    h = _math(nt, "ADD", h, _math(nt, "MULTIPLY", fuzz, 0.22))
    cr = _ramp(nt, [(0.2, _rgb(dark)), (0.95, _rgb(color))])
    nt.links.new(h, cr.inputs[0])
    dirt = _noise(nt, 1.5, 3, 0.5, tc.outputs["Object"])
    dirt_r = _ramp(nt, [(0.45, (1, 1, 1, 1)), (0.7, (0.55, 0.5, 0.42, 1))])
    nt.links.new(dirt, dirt_r.inputs[0])
    mixed = nt.nodes.new("ShaderNodeMix")
    mixed.data_type = "RGBA"
    mixed.blend_type = "MULTIPLY"
    mixed.inputs[0].default_value = 1.0
    nt.links.new(cr.outputs[0], mixed.inputs[6])
    nt.links.new(dirt_r.outputs[0], mixed.inputs[7])
    nt.links.new(mixed.outputs[2], bsdf.inputs["Base Color"])
    wet = _noise(nt, 6, 3, 0.5, tc.outputs["Object"])
    rough = _ramp(nt, [(0.35, (0.75, 0.75, 0.75, 1)), (0.7, (0.4, 0.4, 0.4, 1))])
    nt.links.new(wet, rough.inputs[0])
    nt.links.new(rough.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Sheen Weight"].default_value = 0.8
    bsdf.inputs["Sheen Roughness"].default_value = 0.6
    nt.links.new(_bump(nt, h, 0.9, 0.012), bsdf.inputs["Normal"])
    g = nt.nodes.new("ShaderNodeValue")
    g.name = "glow"
    g.outputs[0].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.55, 0.15, 1)
    nt.links.new(_math(nt, "MULTIPLY", g.outputs[0], 6.0), bsdf.inputs["Emission Strength"])
    return m


def orange_paint(name="OrangePaint"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = _noise(nt, 8, 4, 0.6, tc.outputs["Object"])
    r = _ramp(nt, [(0.4, _rgb("#d85a1a")), (0.8, _rgb("#f0803a"))])
    nt.links.new(n, r.inputs[0])
    nt.links.new(r.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    return m


def chain_steel(name="ChainSteel"):
    m, nt, bsdf, out = _new(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = _noise(nt, 12, 5, 0.65, tc.outputs["Object"])
    r = _ramp(nt, [(0.35, _rgb("#2a2c2e")), (0.75, _rgb("#6b4a33"))])
    nt.links.new(n, r.inputs[0])
    nt.links.new(r.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.7
    bsdf.inputs["Roughness"].default_value = 0.55
    nt.links.new(_bump(nt, _noise(nt, 60, 4, 0.7, tc.outputs["Object"]), 0.3, 0.005), bsdf.inputs["Normal"])
    return m
