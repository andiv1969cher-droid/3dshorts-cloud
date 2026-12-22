"""Траектории канатов: восьмёрка на двух тумбах, бухта на палубе, равномерная пересэмплировка."""
import math

from mathutils import Vector


def figure_eight(cA, cB, R, z0, dz_loop, loops, final_arc=90, n_arc=24, n_diag=12, bump=0.055):
    """Восьмёрка: вход касательно к тумбе A со стороны +v (идя в -u), обход A по
    дальней стороне, диагональ к B, обход B, диагональ назад. После `loops`
    полных восьмёрок — ещё дуга вокруг A на final_arc градусов. Возвращает
    список точек (x, y, z); витки поднимаются на dz_loop за одну восьмёрку."""
    ax, ay = cA
    bx, by = cB
    ux, uy = bx - ax, by - ay
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    vx, vy = -uy, ux

    def P(c, th):
        t = math.radians(th)
        return (c[0] + R * (math.cos(t) * ux + math.sin(t) * vx),
                c[1] + R * (math.cos(t) * uy + math.sin(t) * vy))

    pts = []  # (x, y, bump)

    def arc(c, th0, th1, n):
        for i in range(n + 1):
            if i == 0 and pts:
                continue
            th = th0 + (th1 - th0) * i / n
            pts.append((*P(c, th), 0.0))

    def diag(p, q, n, b):
        for i in range(1, n + 1):
            t = i / n
            pts.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, b * math.sin(math.pi * t)))

    for _ in range(loops):
        arc(cA, 90, 270, n_arc)
        diag(P(cA, 270), P(cB, 90), n_diag, 0.0)
        arc(cB, 90, -90, n_arc)
        diag(P(cB, -90), P(cA, 90), n_diag, bump)
    if final_arc > 0:
        arc(cA, 90, 90 + final_arc, max(4, int(n_arc * final_arc / 180)))

    diag_len = math.hypot(P(cA, 270)[0] - P(cB, 90)[0], P(cA, 270)[1] - P(cB, 90)[1])
    loop_len = 2 * math.pi * R + 2 * diag_len
    out = []
    cum = 0.0
    for i, (x, y, b) in enumerate(pts):
        if i > 0:
            cum += math.hypot(x - pts[i - 1][0], y - pts[i - 1][1])
        out.append((x, y, z0 + dz_loop * cum / loop_len + b))
    return out


def entry_point(cA, cB, R):
    """Точка, где канат касается тумбы B перед входом в восьмёрку (сторона +v)."""
    ax, ay = cA
    bx, by = cB
    ux, uy = bx - ax, by - ay
    L = math.hypot(ux, uy)
    ux, uy = ux / L, uy / L
    vx, vy = -uy, ux
    return (bx + R * vx, by + R * vy), (ax + R * vx, ay + R * vy)


def flemish_coil(center, z, r0, r_step, turns, start_angle=0.0, step_deg=10):
    """Плоская бухта: снаружи внутрь."""
    pts = []
    n = int(turns * 360 / step_deg)
    for i in range(n + 1):
        a = math.radians(start_angle - i * step_deg)
        r = r0 - r_step * (i * step_deg / 360.0)
        pts.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a), z))
    return pts


def resample(points, step):
    """Равномерный шаг по длине — чтобы пряди каната шли ровно."""
    pts = [Vector(p) for p in points]
    out = [pts[0]]
    acc = 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = (b - a).length
        if seg < 1e-9:
            continue
        pos = 0.0
        while acc + (seg - pos) >= step:
            pos += step - acc
            out.append(a + (b - a) * (pos / seg))
            acc = 0.0
        acc += seg - pos
    if (out[-1] - pts[-1]).length > step * 0.3:
        out.append(pts[-1])
    return [tuple(p) for p in out]


def length(points):
    return sum((Vector(points[i + 1]) - Vector(points[i])).length for i in range(len(points) - 1))
