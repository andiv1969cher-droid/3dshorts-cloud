"""Деревянный трёхмачтовый парусник (вымышленный): обшивка по шпангоутам,
палуба досками, битенг сквозь палубу на степс-бимс, набор под палубой.
Координаты корпуса: киль z=0, ватерлиния z=DRAFT."""
import math

import materials as M
import ropes
from common import (box, cylinder, empty, loft, mesh, smooth, strip, tube)

L, B, H = 46.0, 11.5, 7.0
DRAFT = 3.6
NST, NZ, NY = 50, 14, 8
BX_S = 0.8
BX = BX_S * L
POST_HALF = 0.8      # полурасстояние между столбами (по y)
POST_W = 0.4
CABLE_R = 0.085


def deck_z(s):
    bow = smooth((s - 0.6) / 0.4) if s > 0.6 else 0.0
    stern = smooth(1 - s / 0.3) if s < 0.3 else 0.0
    return H + 1.0 * bow * bow + 1.6 * stern ** 1.5


def halfwidth(s, z):
    top = deck_z(s)
    v = max(0.0, min(1.0, z / top))
    if s < 0.3:
        bf = 0.5 + 0.5 * smooth(s / 0.3)
    elif s < 0.62:
        bf = 1.0
    else:
        u = (s - 0.62) / 0.38
        bf = max(0.0, 1.0 - u ** 3)
    bow = smooth((s - 0.6) / 0.4) if s > 0.6 else 0.0
    stern = smooth(1 - s / 0.3) if s < 0.3 else 0.0
    mid = max(0.0, 1.0 - bow - stern)
    th = 1.0 - 0.1 * ((v - 0.72) / 0.28) ** 2 if v > 0.72 else 1.0
    rb = 2.5
    wm = math.sqrt(max(0.0, 1 - ((rb - z) / rb) ** 2)) if z < rb else 1.0
    wv = v ** 1.1
    ws = 0.25 + 0.75 * v ** 0.6
    return B / 2 * bf * th * (mid * wm + bow * (0.5 * wm + 0.5 * wv) + stern * ws)


def ring(s):
    top = deck_z(s)
    pts = []
    for j in range(NZ, -1, -1):
        z = top * j / NZ
        pts.append((s * L, halfwidth(s, z), z))
    for j in range(0, NZ + 1):
        z = top * j / NZ
        pts.append((s * L, -halfwidth(s, z), z))
    return pts


def deck_cells(s_list, zfun, mat, name, parent, inset=0.0):
    verts, faces = [], []
    for i in range(len(s_list) - 1):
        s0, s1 = s_list[i], s_list[i + 1]
        z0, z1 = zfun(s0), zfun(s1)
        w0, w1 = halfwidth(s0, z0) - inset, halfwidth(s1, z1) - inset
        if w0 <= 0.05 or w1 <= 0.05:
            continue
        x0, x1 = s0 * L, s1 * L
        for j in range(NY):
            ya0, ya1 = -w0 + 2 * w0 * j / NY, -w0 + 2 * w0 * (j + 1) / NY
            yb0, yb1 = -w1 + 2 * w1 * j / NY, -w1 + 2 * w1 * (j + 1) / NY
            n = len(verts)
            verts.extend([(x0, ya0, z0), (x0, ya1, z0), (x1, yb1, z1), (x1, yb0, z1)])
            faces.append((n, n + 1, n + 2, n + 3))
    return mesh(name, verts, faces, mat, parent=parent)


def build(scn, opts):
    root = empty("ShipOld", (0, 0, -DRAFT))
    mats = {
        "hull": M.hull_wood(),
        "deck": M.deck_planks(),
        "lower": M.deck_planks("LowerPlanks", light="#7a6a4e", dark="#4a3a26"),
        "oak": M.oak(),
        "dark": M.oak("DarkOak", light="#4a3521", dark="#241709"),
    }
    ghost_mats = [mats["hull"], mats["deck"]]

    s_list = [i / (NST - 1) for i in range(NST)]
    loft("HullOld", [ring(s) for s in s_list], mats["hull"], parent=root)
    deck_cells(s_list, deck_z, mats["deck"], "DeckOld", root)
    low = [s for s in s_list if 0.08 <= s <= 0.93]
    deck_cells(low, lambda s: deck_z(s) - 3.4, mats["lower"], "LowerDeck", root, inset=0.45)

    for side in (1, -1):
        top = [(s * L, side * halfwidth(s, deck_z(s)), deck_z(s)) for s in s_list]
        up = [(x, y, z + 1.0) for x, y, z in top]
        strip("BulwarkOld%+d" % side, top, up, mats["hull"], parent=root)
        rail_in = [(x, y - side * 0.18, z + 1.0) for x, y, z in top]
        rail_up = [(x, y, z + 1.08) for x, y, z in top]
        strip("Rail%+d" % side, rail_in, rail_up, mats["oak"], parent=root)

    # набор: бимсы, шпангоуты, кильсон
    for k, s in enumerate(s_list[2:-2]):
        if k % 2:
            continue
        x = s * L
        zd = deck_z(s)
        w = halfwidth(s, zd - 0.3) - 0.2
        box("BeamOld%.2f" % s, (x, 0, zd - 0.36), (0.28, 2 * w, 0.32), mats["oak"], parent=root)
        zl = zd - 3.4
        wl = halfwidth(s, zl - 0.3) - 0.2
        box("BeamLow%.2f" % s, (x, 0, zl - 0.3), (0.26, 2 * wl, 0.3), mats["oak"], parent=root)
        for side in (1, -1):
            outer, inner = [], []
            for j in range(11):
                z = 0.35 + (zd - 0.5 - 0.35) * j / 10
                hw = halfwidth(s, z)
                outer.append((x, side * (hw - 0.04), z))
                inner.append((x, side * (hw - 0.36), z))
            strip("Rib%+d%.2f" % (side, s), outer, inner, mats["dark"], parent=root)
            fa = [(px - 0.12, py, pz) for px, py, pz in inner]
            fb = [(px + 0.12, py, pz) for px, py, pz in inner]
            strip("RibIn%+d%.2f" % (side, s), fa, fb, mats["dark"], parent=root)
    box("Keelson", (0.5 * L, 0, 0.5), (0.84 * L, 0.5, 0.5), mats["dark"], parent=root)

    # битенг
    zd = deck_z(BX_S)
    zl = zd - 3.4
    box("StepBeam", (BX, 0, zl + 0.25), (0.7, 4.2, 0.5), mats["dark"], parent=root)
    for side in (1, -1):
        y = side * POST_HALF
        box("BittPost%+d" % side, (BX, y, (zl + 0.5 + zd + 1.3) / 2), (POST_W, POST_W, zd + 1.3 - zl - 0.5), mats["oak"], parent=root)
        box("BittKnee%+d" % side, (BX, y + side * 0.5, zl + 0.5 + 0.22), (0.5, 0.6, 0.44), mats["dark"], parent=root)
        box("BittKneeX%+d" % side, (BX + 0.5, y, zl + 0.5 + 0.22), (0.6, 0.36, 0.44), mats["dark"], parent=root)
    box("CrossPiece", (BX, 0, zd + 0.85), (0.3, 2.6, 0.3), mats["oak"], parent=root)

    # якорный канат: из клюза у форштевня, вдоль палубы, восьмёркой на битенг, в бухту
    cA = (BX, POST_HALF)
    cB = (BX, -POST_HALF)
    R = POST_W / 2 * math.sqrt(2) + CABLE_R
    z0 = zd + CABLE_R + 0.01
    pB, pA = ropes.entry_point(cA, cB, R)
    zbow = deck_z(0.985)
    lead = [(L - 0.6, -1.5, zbow + 0.45), (L - 2.4, -1.45, zbow + 0.3), (BX + 3.0, -1.35, z0 + 0.15), (BX + 0.95, -1.22, z0 + 0.03), (pB[0], pB[1], z0)]
    layer = 2 * CABLE_R * 1.08
    eight = ropes.figure_eight(cA, cB, R, z0 + layer, layer, 2, final_arc=90, bump=0.11)
    zt = eight[-1][2]
    hands = (BX - 2.15, 2.25, zd + 1.0)
    tail = [(BX - 1.2, 1.5, zt + 0.1), (BX - 1.7, 1.95, zd + 0.9), hands, (BX - 2.9, 2.4, zd + 0.5), (BX - 3.3, 2.1, z0)]
    coil = ropes.flemish_coil((BX - 4.1, 1.75), z0, 0.95, layer, 2.4, start_angle=35)
    if opts.get("figure", False):
        import figure
        yaw = math.degrees(math.atan2(2.25 - 2.75, (BX - 2.15) - (BX - 2.8)))
        figure.mannequin("SailorOld", (BX - 2.8, 2.75, zd - DRAFT), yaw, M.oilskin("Wool"), hands_fwd=0.72)
    path = ropes.resample(lead + eight + tail + coil, 0.06)
    mats["cable"] = M.tar_rope("Cable", ropes.length(path))
    tube("Cable", path, CABLE_R, mats["cable"], parent=root, res=7)

    # рангоут и такелаж
    rig = M.tar_rope("Rigging", 30.0)
    bowsprit_len = 9.0
    bs0 = (L - 1.2, 0, deck_z(0.99) + 1.3)
    ang = math.radians(14)
    cylinder("Bowsprit", (bs0[0] + bowsprit_len / 2 * math.cos(ang), 0, bs0[2] + bowsprit_len / 2 * math.sin(ang)),
             0.26, bowsprit_len, mats["oak"], parent=root, rot=(0, math.radians(90) - ang, 0), r_top=0.16)
    bs_tip = (bs0[0] + bowsprit_len * math.cos(ang), 0, bs0[2] + bowsprit_len * math.sin(ang))
    tops = []
    for s, hgt in ((0.28, 22.0), (0.52, 26.0), (0.76, 20.0)):
        x = s * L
        zd_ = deck_z(s)
        cylinder("Mast%.2f" % s, (x, 0, zd_ + hgt / 2), 0.42, hgt, mats["oak"], parent=root, r_top=0.2)
        for frac, ln in ((0.42, 0.75), (0.68, 0.52)):
            cylinder("Yard%.2f%.2f" % (s, frac), (x + 0.45, 0, zd_ + hgt * frac), 0.17, hgt * ln, mats["dark"],
                     parent=root, rot=(math.radians(90), 0, 0), r_top=0.09)
        box("Top%.2f" % s, (x, 0, zd_ + hgt * 0.6), (1.8, 1.8, 0.2), mats["dark"], parent=root)
        tops.append((x, 0, zd_ + hgt))
        wdeck = halfwidth(s, zd_)
        for i in range(5):
            dx = (i - 2) * 0.9
            for side in (1, -1):
                tube("Shroud%.2f%d%+d" % (s, i, side),
                     [(x, side * 0.3, zd_ + hgt * 0.6), (x + dx, side * (wdeck - 0.25), zd_ + 1.0)],
                     0.028, rig, parent=root, res=3)
    tube("ForeStay", [tops[2], bs_tip], 0.035, rig, parent=root, res=3)
    tube("MainStay", [tops[1], (tops[2][0], 0, tops[2][2] * 0.72 + deck_z(0.76) * 0.28)], 0.035, rig, parent=root, res=3)
    tube("MizzenStay", [tops[0], (tops[1][0], 0, tops[1][2] * 0.72 + deck_z(0.52) * 0.28)], 0.035, rig, parent=root, res=3)

    # путь нагрузки
    glow = M.glow(color=(1.0, 0.6, 0.2))
    path_objs = []
    for side in (1, -1):
        y = side * POST_HALF
        pts = [(BX, y, zd + 0.6), (BX, y, zl + 0.55), (BX, side * 1.9, zl + 0.55)]
        for j in range(0, 9):
            z = zl + 0.3 - (zl + 0.3 - 0.7) * j / 8
            pts.append((BX, side * (halfwidth(BX_S, z) - 0.3), z))
        path_objs.append(tube("LoadOld%+d" % side, pts, 0.1, glow, parent=root, res=5))
    path_objs.append(tube("LoadKeel", [(BX - 7, 0, 0.8), (BX + 4, 0, 0.8)], 0.09, glow, parent=root, res=5))
    for o in path_objs:
        o.hide_render = not opts.get("path", False)
        o.hide_viewport = o.hide_render

    M.set_ghost(ghost_mats, opts.get("ghost", 0.0))

    if opts.get("ocean", True):
        from common import haze, ocean
        ocean(M.water("WaterCalm", deep="#0d2c2e"), (23, 0, 0), t=opts.get("t", 3.0), size=80, repeat=8,
              scale=0.4, chop=0.8, wind=7.0, seabed_mat=M.seabed())
        if opts.get("hero", False):
            haze((30, 0, 0), 800, 260, density=opts.get("haze", 0.0026), color=(0.9, 0.78, 0.6))
        else:
            haze((23, 0, 0), 1600, 300, density=0.0014, color=(0.8, 0.78, 0.72))

    return {"root": root, "ghost_mats": ghost_mats, "zd": zd - DRAFT}
