"""Современный сухогруз (вымышленный): корпус по шпангоутам, бак с кнехтом,
восьмёрка швартова, под палубой бака — набор (бимсы, карлингс, кницы,
шпангоуты). Координаты корпуса: киль z=0, ватерлиния z=DRAFT."""
import math

import materials as M
import ropes
from common import (box, cylinder, ellipsoid, empty, loft, mesh, point_light, smooth, strip, torus, tube)

L, B, H = 180.0, 28.0, 16.0
FC = 3.4           # высота бака над главной палубой
FC_S = 0.86        # начало бака (доля длины)
DRAFT = 9.0
NST, NZ, NY = 70, 16, 10
KN_S = 63 / 69.0   # станция кнехта
KN_X = KN_S * L
KN_Y = 4.2
POST = 0.6         # полурасстояние между тумбами
POST_R = 0.3
ROPE_R = 0.045


def deck_z(s):
    bow = smooth((s - 0.66) / 0.34) if s > 0.66 else 0.0
    stern = smooth(1 - s / 0.2) if s < 0.2 else 0.0
    return H + 1.8 * bow * bow + 0.5 * stern


def top_z(s):
    return deck_z(s) + (FC if s >= FC_S - 1e-9 else 0.0)


def halfwidth(s, z):
    top = top_z(s)
    v = max(0.0, min(1.0, z / top))
    if s < 0.2:
        bf = 0.6 + 0.4 * smooth(s / 0.2)
    elif s < 0.66:
        bf = 1.0
    else:
        u = (s - 0.66) / 0.34
        bf = max(0.0, 1.0 - u ** 1.7)
    bow = smooth((s - 0.66) / 0.34) if s > 0.66 else 0.0
    stern = smooth(1 - s / 0.2) if s < 0.2 else 0.0
    mid = 1.0 - bow - stern
    rb = 3.5
    wm = math.sqrt(max(0.0, 1 - ((rb - z) / rb) ** 2)) if z < rb else 1.0
    wv = v ** 1.9
    flare = 1.0 + 0.35 * bow * max(0.0, v - 0.55) / 0.45
    ws = 0.3 + 0.7 * v ** 0.7
    return B / 2 * bf * (mid * wm + bow * (0.15 * wm + 0.85 * wv) * flare + stern * ws)


def stem_x(s, z):
    """Наклон форштевня: низ носа уходит назад, палуба остаётся на s*L."""
    top = top_z(s)
    v = max(0.0, min(1.0, z / top))
    bow = smooth((s - 0.66) / 0.34) if s > 0.66 else 0.0
    return s * L - 7.0 * bow ** 3 * (1.0 - v)


def stations():
    s = sorted(set([i / (NST - 1) for i in range(NST)] + [FC_S - 1e-6, FC_S]))
    return s


def ring(s):
    top = top_z(s)
    pts = []
    for j in range(NZ, -1, -1):
        z = top * j / NZ
        pts.append((stem_x(s, z), halfwidth(s, z), z))
    for j in range(0, NZ + 1):
        z = top * j / NZ
        pts.append((stem_x(s, z), -halfwidth(s, z), z))
    return pts


def deck_cells(s_list, zfun, mat, name, parent, select=None):
    """Палуба квадами; select(cx, cy) -> True отправляет ячейку во второй объект."""
    verts_a, faces_a, verts_b, faces_b = [], [], [], []
    for i in range(len(s_list) - 1):
        s0, s1 = s_list[i], s_list[i + 1]
        if s1 - s0 < 1e-5:
            continue
        z0, z1 = zfun(s0), zfun(s1)
        w0, w1 = halfwidth(s0, z0), halfwidth(s1, z1)
        x0, x1 = s0 * L, s1 * L
        for j in range(NY):
            ya0, ya1 = -w0 + 2 * w0 * j / NY, -w0 + 2 * w0 * (j + 1) / NY
            yb0, yb1 = -w1 + 2 * w1 * j / NY, -w1 + 2 * w1 * (j + 1) / NY
            quad = [(x0, ya0, z0), (x0, ya1, z0), (x1, yb1, z1), (x1, yb0, z1)]
            cx, cy = (x0 + x1) / 2, (ya0 + ya1 + yb0 + yb1) / 4
            if select is not None and select(cx, cy):
                n = len(verts_b)
                verts_b.extend(quad)
                faces_b.append((n, n + 1, n + 2, n + 3))
            else:
                n = len(verts_a)
                verts_a.extend(quad)
                faces_a.append((n, n + 1, n + 2, n + 3))
    a = mesh(name, verts_a, faces_a, mat, parent=parent)
    b = mesh(name + "Panel", verts_b, faces_b, mat, parent=parent) if verts_b else None
    return a, b


def plate(name, poly, thickness, mat, parent, normal):
    """Тонкая пластина по многоугольнику (кница)."""
    nx, ny, nz = normal
    h = thickness / 2
    a = [(x + nx * h, y + ny * h, z + nz * h) for x, y, z in poly]
    b = [(x - nx * h, y - ny * h, z - nz * h) for x, y, z in poly]
    n = len(poly)
    verts = a + b
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    for k in range(n):
        faces.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    return mesh(name, verts, faces, mat, parent=parent, weld=False)


def build(scn, opts):
    """opts: panel=(dz, dy)|None, ghost=0..1, path=bool, figure=bool, rope_glow=0..1, ocean=bool, t=float"""
    root = empty("ShipModern", (0, 0, -DRAFT))
    mats = {}
    mats["hull"] = M.hull_paint(wl=0.0)
    hero = bool(opts.get("hero", False))
    mats["deck"] = M.deck_paint_hero() if hero else M.deck_paint()
    mats["white"] = M.white_paint()
    mats["steel"] = M.raw_steel()
    mats["bitt"] = M.bitt_paint_hero() if hero else M.bitt_paint()
    mats["glass"] = M.dark_glass()
    mats["hatch"] = M.deck_paint("HatchPaint", base="#5a2f24", worn="#7f5340", puddles=False)
    ghost_mats = [mats["hull"], mats["deck"], mats["white"], mats["hatch"]]

    s_list = stations()
    rings = [ring(s) for s in s_list]
    loft("Hull", rings, mats["hull"], parent=root)
    ellipsoid("Bulb", (L - 4.0, 0, 4.2), (6.5, 3.0, 3.4), mats["hull"], parent=root)

    # палубы
    uniq = [s for s in s_list if abs(s - (FC_S - 1e-6)) > 1e-7]
    deck_cells(uniq, deck_z, mats["deck"], "MainDeck", root)
    fc_s = [s for s in uniq if s >= FC_S - 1e-9]
    panel_sel = lambda cx, cy: 158.5 < cx < 170.5 and 1.0 < cy < 7.3
    fc_deck, panel = deck_cells(fc_s, top_z, mats["deck"], "FcDeck", root, select=panel_sel)

    # переборка бака
    s0 = FC_S
    zl, zh = deck_z(s0), top_z(s0)
    wl, wh = halfwidth(s0, zl), halfwidth(s0, zh)
    a = [(s0 * L, -wl + 2 * wl * j / NY, zl) for j in range(NY + 1)]
    b = [(s0 * L, -wh + 2 * wh * j / NY, zh) for j in range(NY + 1)]
    strip("FcBulkhead", a, b, mats["white"], parent=root)

    # фальшборт
    for side in (1, -1):
        top = [(s * L, side * halfwidth(s, top_z(s)), top_z(s)) for s in s_list]
        up = [(x, y, z + 1.05) for x, y, z in top]
        strip("Bulwark%+d" % side, top, up, mats["white"], parent=root)

    # надстройка
    dz0 = deck_z(29 / L)
    box("Block1", (29, 0, dz0 + 5), (26, 22, 10), mats["white"], parent=root)
    box("Block2", (30, 0, dz0 + 13.5), (20, 18, 7), mats["white"], parent=root)
    box("Bridge", (31, 0, dz0 + 19.2), (16, 26, 4.4), mats["white"], parent=root)
    cylinder("Funnel", (20, 0, dz0 + 21.5), 2.2, 9, mats["white"], parent=root)
    cylinder("FunnelTop", (20, 0, dz0 + 26.3), 2.25, 0.8, mats["bitt"], parent=root)
    cylinder("Mast", (33, 0, dz0 + 26.4), 0.22, 10, mats["white"], parent=root)
    box("Radar", (33, 0, dz0 + 31.6), (3.0, 0.3, 0.4), mats["white"], parent=root)
    k = 0
    for y in (-12.0 + 2.0 * i for i in range(13)):
        box("Win%d" % k, (39.05, y, dz0 + 19.6), (0.12, 1.5, 1.4), mats["glass"], parent=root)
        k += 1
    for (yc, hz, x0, x1) in ((11.05, dz0 + 3.0, 18, 40), (11.05, dz0 + 7.2, 18, 40), (9.05, dz0 + 13.5, 21, 39)):
        for side in (1, -1):
            x = x0 + 1.5
            while x < x1 - 1:
                box("Win%d" % k, (x, side * yc, hz), (1.2, 0.12, 1.1), mats["glass"], parent=root)
                k += 1
                x += 2.6

    # люки и краны
    for i, xc in enumerate((55, 77, 99, 121, 143)):
        z = deck_z(xc / L)
        box("Hatch%d" % i, (xc, 0, z + 0.85), (18, 19, 1.7), mats["hatch"], parent=root)
    for i, xc in enumerate((66, 88, 110)):
        z = deck_z(xc / L)
        cylinder("CranePed%d" % i, (xc, -8.5, z + 3.0), 1.3, 6.0, mats["white"], parent=root)
        box("CraneCab%d" % i, (xc, -8.5, z + 7.3), (3.2, 3.2, 2.6), mats["white"], parent=root)
        ang = math.radians(38)
        box("CraneJib%d" % i, (xc + 8.5 * math.cos(ang), -8.5, z + 7.6 + 8.5 * math.sin(ang)),
            (17, 0.9, 0.9), mats["white"], parent=root, rot=(0, -ang, 0))

    # кнехты на баке
    zfc = top_z(KN_S)
    for side in (1, -1):
        y = side * KN_Y
        box("BittBase%+d" % side, (KN_X, y, zfc + 0.05), (2.4, 1.2, 0.1), mats["bitt"], parent=root)
        for dx in (-POST, POST):
            cylinder("Post%+d%+.0f" % (side, dx), (KN_X + dx, y, zfc + 0.1 + 0.575), POST_R, 1.15, mats["bitt"], parent=root)
            cylinder("Cap%+d%+.0f" % (side, dx), (KN_X + dx, y, zfc + 0.1 + 1.15 + 0.05), POST_R + 0.06, 0.1, mats["bitt"], parent=root)
    # клюз в фальшборте
    s_fl = 171.3 / L
    y_fl = halfwidth(s_fl, top_z(s_fl)) - 0.02
    torus("Fairlead", (171.3, y_fl, zfc + 0.55), 0.42, 0.075, mats["bitt"], parent=root, rot=(math.radians(90), 0, 0))

    # швартов
    cA = (KN_X - POST, KN_Y)
    cB = (KN_X + POST, KN_Y)
    R = POST_R + ROPE_R
    z0 = zfc + 0.1 + ROPE_R
    pB, pA = ropes.entry_point(cA, cB, R)
    lead = [(178.0, 7.6, zfc - 0.9), (174.2, 5.4, zfc + 0.42), (171.3, y_fl, zfc + 0.55), (pB[0] + 1.2, pB[1] + 0.02, z0 + 0.03), (pB[0], pB[1], z0)]
    layer = 2 * ROPE_R * 1.08
    wraps = opts.get("wraps", 3)
    eight = ropes.figure_eight(cA, cB, R, z0 + layer, layer, wraps, final_arc=90)
    zt = eight[-1][2]
    hands = (KN_X - 2.28, KN_Y - 1.11, zfc + 1.03)
    tail = [(KN_X - 1.3, KN_Y - 0.5, zt + 0.1), (KN_X - 1.75, KN_Y - 0.8, zfc + 0.98), hands,
            (KN_X - 2.9, KN_Y - 1.7, zfc + 0.5), (KN_X - 3.4, KN_Y - 2.4, zfc + ROPE_R + 0.01)]
    coil = ropes.flemish_coil((KN_X - 3.75, KN_Y - 2.95), zfc + ROPE_R, 0.55, 2 * ROPE_R * 1.05, 2.6, start_angle=60)
    path = ropes.resample(lead + eight + tail + coil, 0.05)
    mats["rope"] = M.rope_hero("Mooring", ropes.length(path)) if hero else M.rope("Mooring", ropes.length(path))
    tube("Mooring", path, ROPE_R, mats["rope"], parent=root, res=7)
    M.set_glow([mats["rope"]], opts.get("rope_glow", 0.0))
    M.set_slide([mats["rope"]], opts.get("slide", 0.0))

    # набор под палубой бака
    fc_stations = [s for s in uniq if FC_S - 1e-9 <= s <= 0.985]
    for s in fc_stations:
        x = s * L
        zt_ = top_z(s)
        w = halfwidth(s, zt_ - 0.3) - 0.25
        box("Beam%.3f" % s, (x, 0, zt_ - 0.26), (0.08, 2 * w, 0.42), mats["steel"], parent=root)
        box("BeamFl%.3f" % s, (x, 0, zt_ - 0.495), (0.2, 2 * w, 0.05), mats["steel"], parent=root)
        zm = deck_z(s)
        for side in (1, -1):
            outer, inner = [], []
            for j in range(9):
                z = zm + 0.05 + (zt_ - 0.05 - zm - 0.05) * j / 8
                hw = halfwidth(s, z)
                outer.append((stem_x(s, z), side * (hw - 0.03), z))
                inner.append((stem_x(s, z), side * (hw - 0.33), z))
            strip("Frame%+d%.3f" % (side, s), outer, inner, mats["steel"], parent=root)
            fl_a = [(px - 0.1, py, pz) for px, py, pz in inner]
            fl_b = [(px + 0.1, py, pz) for px, py, pz in inner]
            strip("FrameFl%+d%.3f" % (side, s), fl_a, fl_b, mats["steel"], parent=root)
    gx0, gx1 = FC_S * L, 170.0
    for y in (KN_Y, -KN_Y):
        box("Girder%+.0f" % y, ((gx0 + gx1) / 2, y, zfc - 0.36), (gx1 - gx0, 0.08, 0.6), mats["steel"], parent=root)
        box("GirderFl%+.0f" % y, ((gx0 + gx1) / 2, y, zfc - 0.69), (gx1 - gx0, 0.24, 0.06), mats["steel"], parent=root)
    for y in (-2.8, -1.4, 0.0, 1.4, 2.8):
        box("Long%+.1f" % y, ((gx0 + gx1) / 2, y, zfc - 0.19), (gx1 - gx0, 0.05, 0.26), mats["steel"], parent=root)
    # кницы под кнехтом
    for dx in (-POST, POST):
        x = KN_X + dx
        plate("Knee%+.1f" % dx, [(x, KN_Y - 0.58, zfc - 0.06), (x, KN_Y + 0.58, zfc - 0.06), (x, KN_Y + 0.06, zfc - 1.05), (x, KN_Y - 0.06, zfc - 1.05)],
              0.03, mats["steel"], root, (1, 0, 0))
    for dy in (-0.36, 0.36):
        y = KN_Y + dy
        plate("KneeL%+.2f" % dy, [(KN_X - 1.15, y, zfc - 0.06), (KN_X + 1.15, y, zfc - 0.06), (KN_X + 0.2, y, zfc - 1.05), (KN_X - 0.2, y, zfc - 1.05)],
              0.03, mats["steel"], root, (0, 1, 0))

    # светильники в отсеке
    lamp_mat = M.lamp_glass()
    for i, (lx, ly) in enumerate(((158.5, 2.4), (KN_X, 1.2), (169.0, 0.6))):
        lz = top_z(lx / L) - 0.75
        cylinder("LampGlass%d" % i, (lx, ly, lz), 0.11, 0.12, lamp_mat, parent=root, n=20)
        cylinder("LampCage%d" % i, (lx, ly, lz + 0.09), 0.13, 0.06, mats["bitt"], parent=root, n=20)
        point_light("Lamp%d" % i, (lx, ly, lz - DRAFT - 0.1), 450, (1.0, 0.74, 0.5), 0.12)

    # путь нагрузки (светится только по запросу)
    glow = M.glow()
    path_objs = []
    pts = [(KN_X, KN_Y, zfc + 0.3), (KN_X, KN_Y, zfc - 0.65), (KN_X, halfwidth(KN_S, zfc - 0.65) - 0.4, zfc - 0.65)]
    for j in range(0, 13):
        z = zfc - 0.65 - (zfc - 0.65 - 1.0) * j / 12
        pts.append((KN_X, halfwidth(KN_S, z) - 0.25, z))
    path_objs.append(tube("LoadPath", pts, 0.12, glow, parent=root, res=5))
    path_objs.append(tube("LoadPathG", [(KN_X - 7, KN_Y, zfc - 0.35), (KN_X + 5, KN_Y, zfc - 0.35)], 0.1, glow, parent=root, res=5))
    for s in fc_stations[1:-1:2]:
        x = s * L
        pts2 = [(x, KN_Y, zfc - 0.35)]
        for j in range(0, 9):
            z = top_z(s) - 0.5 - (top_z(s) - 0.5 - 2.0) * j / 8
            pts2.append((x, halfwidth(s, z) - 0.25, z))
        path_objs.append(tube("LoadPathF%.2f" % s, pts2, 0.07, glow, parent=root, res=4))
    for o in path_objs:
        o.hide_render = not opts.get("path", False)
        o.hide_viewport = o.hide_render

    # оснастка бака: брашпиль, якорная цепь, трубопровод, рымы, спасательный круг
    if hero:
        chain = M.chain_steel()
        wl_x = KN_X - 6.0
        box("WindlassBase", (wl_x, 0, zfc + 0.3), (2.6, 3.6, 0.6), mats["bitt"], parent=root)
        box("WindlassMotor", (wl_x - 0.3, 0, zfc + 1.25), (1.6, 1.4, 1.3), mats["bitt"], parent=root)
        for side in (1, -1):
            cylinder("Gypsy%+d" % side, (wl_x, side * 1.25, zfc + 1.15), 0.55, 0.5, mats["steel"], parent=root, rot=(math.radians(90), 0, 0))
            # цепь от брашпиля к клюзу у форштевня
            x0, y0 = wl_x + 0.6, side * 1.25
            x1, y1 = 175.5, side * 0.9
            n = 36
            for k in range(n):
                t = k / (n - 1)
                cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                rot = (0, 0, 0) if k % 2 == 0 else (math.radians(90), 0, 0)
                torus("Chain%+d%02d" % (side, k), (cx, cy, zfc + 0.11), 0.15, 0.032, chain, parent=root,
                      rot=(rot[0], 0, math.atan2(y1 - y0, x1 - x0)) if k % 2 else (0, 0, math.atan2(y1 - y0, x1 - x0)), n=20, m=10)
        # трубопровод вдоль фальшборта правого борта
        for xs in (156.0, 160.0, 164.0, 168.0):
            w = halfwidth(xs / L, zfc + 0.5) - 0.35
            box("PipeBr%.0f" % xs, (xs, w + 0.1, zfc + 0.5), (0.12, 0.3, 0.08), mats["bitt"], parent=root)
        pts = [(155.5, halfwidth(155.5 / L, zfc + 0.5) - 0.35, zfc + 0.5), (169.5, halfwidth(169.5 / L, zfc + 0.5) - 0.35, zfc + 0.5)]
        tube("Pipe", pts, 0.09, mats["white"], parent=root, res=6)
        # рымы на палубе
        for (rx, ry) in ((KN_X + 2.6, KN_Y - 1.4), (KN_X - 1.2, KN_Y + 1.9), (KN_X + 1.0, KN_Y - 3.0)):
            box("PadBase%.1f" % rx, (rx, ry, zfc + 0.03), (0.3, 0.3, 0.06), mats["bitt"], parent=root)
            torus("PadEye%.1f" % rx, (rx, ry, zfc + 0.16), 0.11, 0.025, mats["steel"], parent=root, rot=(math.radians(90), 0, 0))
        # спасательный круг на фальшборте
        wr = halfwidth(167.5 / L, zfc + 0.7) - 0.09
        torus("LifeRing", (167.5, wr, zfc + 0.72), 0.36, 0.085, M.orange_paint(), parent=root, rot=(math.radians(90), 0, 0))
        # шпигат
        box("Scupper", (KN_X + 3.5, halfwidth((KN_X + 3.5) / L, zfc) - 0.4, zfc + 0.02), (0.5, 0.25, 0.04), mats["bitt"], parent=root)

    # человек
    if opts.get("figure", False):
        import figure
        yaw = math.degrees(math.atan2(0.29, 0.62))
        figure.mannequin("Sailor", (KN_X - 2.9, KN_Y - 1.4, zfc - DRAFT), yaw, M.oilskin())

    # шпангоуты по всему корпусу — скелет для «призрачного» кадра
    for k, s in enumerate(uniq[2:-3]):
        if k % 2 or FC_S - 1e-9 <= s <= 0.985:
            continue
        x = s * L
        zd_ = deck_z(s)
        for side in (1, -1):
            outer, inner = [], []
            for j in range(13):
                z = 0.4 + (zd_ - 0.4 - 0.4) * j / 12
                hw = halfwidth(s, z)
                outer.append((stem_x(s, z), side * (hw - 0.03), z))
                inner.append((stem_x(s, z), side * (hw - 0.4), z))
            strip("HullFrame%+d%.3f" % (side, s), outer, inner, mats["steel"], parent=root)

    # разрез: плита уходит вверх и за борт (от камеры), с наклоном
    if panel is not None and opts.get("panel"):
        dz, dy = opts["panel"]
        panel.location = (0, dy, dz)
        panel.rotation_euler = (math.radians(5) * (dy / 5.8), 0, 0)

    M.set_ghost(ghost_mats, opts.get("ghost", 0.0))

    if opts.get("ocean", True):
        from common import haze, ocean
        ocean(M.water(), (90, 0, 0), t=opts.get("t", 3.0), seabed_mat=M.seabed())
        if hero:
            haze((165, 0, 0), 900, 300, density=opts.get("haze", 0.0022), color=(0.9, 0.78, 0.62))
        else:
            haze((90, 0, 0), 2600, 420, density=opts.get("haze", 0.0011))

    return {"root": root, "panel": panel, "ghost_mats": ghost_mats, "rope_mat": mats["rope"], "zfc": zfc - DRAFT}
