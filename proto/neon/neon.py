"""Прототип P10 «НЕОН» — двенадцать приёмов из образца «Astra», всё кодом (numpy + PIL), считается в облаке.
Сцены — наши, нарисованные: порт (контейнеры, краны, судно), карта, глобус. Чужих кадров нет.
python3 neon.py --out out --effects 1,2,... [--fps 25 --dur 4 --geojson countries.geojson]"""
import argparse, glob, json, math, os, random
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="out"); ap.add_argument("--effects", default="1,2,3,4,5,6,7,8,10,11,12,13")
ap.add_argument("--fps", type=int, default=25); ap.add_argument("--dur", type=float, default=4.0)
ap.add_argument("--geojson", default=""); ap.add_argument("--scale", type=float, default=1.0)
A = ap.parse_args()
FPS, DUR = A.fps, A.dur
W, H = int(1920 * A.scale), int(1080 * A.scale)
S = W / 1920.0
NEON = (60, 190, 255); NEON2 = (120, 220, 255); ORANGE = (255, 150, 60); INK = (236, 236, 240)
random.seed(5)


def font(size, bold=True, mono=False):
    names = ["RobotoMono-Bold.ttf", "DejaVuSansMono-Bold.ttf"] if mono else (["Roboto-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["Roboto-Regular.ttf", "DejaVuSans.ttf"])
    for c in names:
        h = glob.glob("/usr/share/fonts/**/" + c, recursive=True)
        if h:
            return ImageFont.truetype(h[0], max(1, int(size * S)))
    return ImageFont.load_default()


F_T, F_M, F_S, F_XS = font(54), font(30), font(22), font(16)


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def glow(layer, radius=10, gain=1.0):
    """Свечение: размытая копия слоя складывается с оригиналом."""
    g = layer.filter(ImageFilter.GaussianBlur(radius * S))
    if gain != 1.0:
        g = Image.fromarray(np.clip(np.asarray(g).astype(np.float32) * gain, 0, 255).astype(np.uint8))
    return ImageChops.add(g, layer)


def dark_bg(seed=1, vign=True):
    r = np.random.default_rng(seed)
    a = np.full((H, W, 3), (8, 11, 16), np.float32)
    n = r.normal(0, 1, (H // 4 + 1, W // 4 + 1)).astype(np.float32)
    a += np.kron(n, np.ones((4, 4), np.float32))[:H, :W][..., None] * 3
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a[..., 2] += 18 * np.exp(-(((xx - W * 0.5) / (W * 0.6)) ** 2 + ((yy - H * 0.9) / (H * 0.5)) ** 2))
    if vign:
        a *= (1 - 0.4 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.3)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def finish(img, i, grain=2.0):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    a += np.random.default_rng(i).normal(0, grain, (H, W, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ── простая 3D-сцена порта ──────────────────────────────────────────────────
def box(cx, cy, cz, sx, sy, sz, color):
    x0, x1, y0, y1, z0, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz, cz + sz
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [([0, 1, 2, 3], (0, 0, -1)), ([4, 5, 6, 7], (0, 0, 1)), ([0, 1, 5, 4], (0, -1, 0)), ([2, 3, 7, 6], (0, 1, 0)), ([1, 2, 6, 5], (1, 0, 0)), ([3, 0, 4, 7], (-1, 0, 0))]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    return dict(v=v, faces=faces, edges=edges, color=color)


def port_scene():
    objs = [box(0, 0, -0.3, 60, 22, 0.3, (70, 72, 70))]
    cols = [(200, 60, 50), (40, 90, 160), (60, 140, 80), (200, 150, 40), (120, 120, 125)]
    for r in range(4):
        for c in range(9):
            h = random.choice([1, 2, 3, 3, 4])
            for k in range(h):
                objs.append(box(-22 + c * 4.6, -6 + r * 3.2, k * 2.6, 4.2, 2.4, 2.5, random.choice(cols)))
    for x in (-14, 2, 18):
        for dy in (-9.5, -12.5):
            objs.append(box(x - 3, dy, 0, 0.8, 0.8, 22, (190, 60, 50))); objs.append(box(x + 3, dy, 0, 0.8, 0.8, 22, (190, 60, 50)))
        objs.append(box(x, -11, 22, 8, 4, 1.2, (190, 60, 50)))
        objs.append(box(x, -22, 23.2, 2.4, 26, 1.0, (200, 70, 55)))
    objs.append(box(0, -20, -2.5, 44, 9, 4.5, (40, 50, 70)))
    objs.append(box(14, -20, 2, 8, 8, 6, (220, 220, 225)))
    for c in range(6):
        objs.append(box(-18 + c * 5, -20, 2, 4.6, 7, 2.6, cols[c % 5]))
    return objs


def project(p, cam, look, f=1.1):
    cx, cy, cz = cam; lx, ly, lz = look
    fw = np.array([lx - cx, ly - cy, lz - cz], float); fw /= np.linalg.norm(fw)
    rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
    d = np.array(p, float) - [cx, cy, cz]
    x, y, z = d @ rt, d @ up, d @ fw
    if z < 0.5:
        z = 0.5
    return (W / 2 + x / z * f * W / 2, H / 2 - y / z * f * W / 2, z)


def render_port(cam, look, mode="shaded", objs=None, wire_color=NEON, alpha=255):
    """mode: shaded — «фото» (заливка со светотенью); wire — неоновый каркас."""
    objs = objs or PORT
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sun = np.array([0.5, -0.6, 0.65]); sun /= np.linalg.norm(sun)
    items = []
    for o in objs:
        pv = [project(v, cam, look) for v in o["v"]]
        items.append((sum(p[2] for p in pv) / 8, o, pv))
    items.sort(key=lambda t: -t[0])
    for zc, o, pv in items:
        if mode == "shaded":
            for idx, nrm in o["faces"]:
                sh = 0.55 + 0.45 * max(0.0, float(np.dot(nrm, sun)))
                col = tuple(int(c * sh) for c in o["color"])
                d.polygon([(pv[i][0], pv[i][1]) for i in idx], fill=(*col, alpha))
        else:
            for a, b in o["edges"]:
                d.line([(pv[a][0], pv[a][1]), (pv[b][0], pv[b][1])], fill=(*wire_color, alpha), width=max(1, int(1.6 * S)))
    return lay


PORT = port_scene()
CAM0 = ((-30, 45, 22), (0, -4, 4))


def cam_at(t, base=CAM0, drift=(6, -4, 1)):
    (cx, cy, cz), look = base
    k = t / DUR
    return ((cx + drift[0] * k, cy + drift[1] * k, cz + drift[2] * k), look)


def water_photo(seed=3):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.zeros((H, W, 3), np.float32)
    a[..., 0] = 90 + 60 * (yy / H); a[..., 1] = 120 + 60 * (yy / H); a[..., 2] = 150 + 50 * (yy / H)
    a += (r.normal(0, 1, (H // 8 + 1, W // 8 + 1)).repeat(8, 0).repeat(8, 1)[:H, :W] * 6)[..., None]
    a += 40 * np.exp(-(((xx - W * 0.75) / (W * 0.25)) ** 2 + ((yy - H * 0.15) / (H * 0.3)) ** 2))[..., None]
    sky = (yy < H * 0.42)
    g = 1 - yy / (H * 0.42)
    a[sky] = np.stack([205 + 30 * g, 190 + 20 * g, 170 + 10 * g], -1)[sky]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


# ── эффекты ─────────────────────────────────────────────────────────────────
def bezier(p0, p1, p2, p3, u):
    return ((1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u ** 2 * p2[0] + u ** 3 * p3[0],
            (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u ** 2 * p2[1] + u ** 3 * p3[1])


CURVES = [((0.05, 0.85), (0.3, 0.4), (0.5, 0.95), (0.95, 0.55)), ((0.1, 0.6), (0.4, 0.75), (0.6, 0.35), (0.92, 0.3)),
          ((0.2, 0.95), (0.35, 0.55), (0.7, 0.7), (0.85, 0.2)), ((0.02, 0.4), (0.3, 0.3), (0.55, 0.6), (0.8, 0.85)),
          ((0.15, 0.25), (0.45, 0.5), (0.65, 0.2), (0.98, 0.72))]


def neon_lines(lay, t, curves=CURVES, dots=3, color=NEON, speed=0.22):
    d = ImageDraw.Draw(lay)
    for ci, cv in enumerate(curves):
        pts = [bezier(*[(x * W, y * H) for x, y in cv], u / 120) for u in range(121)]
        k = ease((t - ci * 0.15) / 1.2)
        n = int(len(pts) * k)
        if n > 1:
            d.line(pts[:n], fill=(*color, 150), width=max(1, int(2 * S)))
        for j in range(dots):
            u = ((t * speed + j / dots + ci * 0.13) % 1.0)
            if u > k:
                continue
            for q in range(10):
                uu = u - q * 0.012
                if uu < 0:
                    break
                x, y = pts[int(uu * 120)]
                r = (6 - q * 0.5) * S
                d.ellipse((x - r, y - r, x + r, y + r), fill=(*NEON2, int(230 * (1 - q / 10))))
        x, y = pts[-1]
        if k >= 1:
            p = (math.sin(t * 6 + ci) + 1) / 2
            d.ellipse((x - 10 * S - 8 * S * p, y - 10 * S - 8 * S * p, x + 10 * S + 8 * S * p, y + 10 * S + 8 * S * p), outline=(*color, int(200 * (1 - p))), width=int(2 * S))
            d.ellipse((x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S), fill=(*NEON2, 255))


def e1(i, t):
    """Реальный кадр → неоновый каркас, волна перехода от центра."""
    cam, look = cam_at(t)
    photo = water_photo(); photo.alpha_composite(render_port(cam, look, "shaded"))
    dark = dark_bg(2)
    dark.alpha_composite(glow(render_port(cam, look, "wire"), 8, 1.4))
    k = ease((t - 0.6) / 1.6)
    R = k * math.hypot(W, H) * 0.7
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((W / 2 - R, H / 2 - R, W / 2 + R, H / 2 + R), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(30 * S))
    out = Image.composite(dark, photo, mask)
    if 0 < k < 1:
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((W / 2 - R, H / 2 - R, W / 2 + R, H / 2 + R), outline=(*NEON2, 230), width=int(6 * S))
        out.alpha_composite(glow(ring, 14, 1.5))
    if k > 0.5:
        ImageDraw.Draw(out).text((W * 0.05, H * 0.08), "ПОРТ НОВОРОССИЙСК · СХЕМА", font=F_M, fill=(*INK, int(255 * ease((k - 0.5) / 0.3))))
    return out


def e2(i, t):
    """Бегущие неоновые линии маршрутов."""
    out = dark_bg(3)
    out.alpha_composite(render_port(cam_at(t)[0], CAM0[1], "wire", wire_color=(40, 90, 130), alpha=120))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    neon_lines(lay, t)
    out.alpha_composite(glow(lay, 10, 1.3))
    d = ImageDraw.Draw(out)
    for ci, cv in enumerate(CURVES[:3]):
        x, y = cv[3][0] * W, cv[3][1] * H
        if ease((t - ci * 0.15) / 1.2) >= 1:
            d.text((x + 14 * S, y - 12 * S), ["СТАМБУЛ", "СУЭЦ", "ПИРЕЙ"][ci], font=F_XS, fill=(*INK, 220))
    d.text((W * 0.05, H * 0.08), "МАРШРУТЫ ПОСТАВОК", font=F_M, fill=(*INK, 255))
    return out


def chart_layer(t, w, h, title="ЦЕНА ТОПЛИВА, +5 %", val="18,6 %", seed=4, color=NEON, glow_r=8):
    r = np.random.default_rng(seed)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
    n = 40
    ys = np.cumsum(r.normal(0.3, 1.0, n)); ys = (ys - ys.min()) / (ys.max() - ys.min() + 1e-6)
    pts = [(int(w * 0.05 + j * w * 0.9 / (n - 1)), int(h * 0.75 - ys[j] * h * 0.5)) for j in range(n)]
    k = ease((t - 0.3) / 1.8); m = max(2, int(n * k))
    for j in range(m):
        x, y = pts[j]
        d.rectangle((x - 3 * S, y + 10 * S, x + 3 * S, h * 0.9), fill=(*color, 40))
    d.line(pts[:m], fill=(*color, 240), width=int(3 * S))
    x, y = pts[m - 1]
    d.ellipse((x - 6 * S, y - 6 * S, x + 6 * S, y + 6 * S), fill=(*NEON2, 255))
    td.text((w * 0.05, h * 0.05), title, font=F_S, fill=(*INK, 230))
    if k >= 1:
        tw = td.textlength(val, font=F_M)
        vx = x + 14 * S if x + 14 * S + tw < w * 0.98 else x - tw - 14 * S
        td.text((vx, y - 34 * S), val, font=F_M, fill=(*ORANGE, 255))
    d.line([(w * 0.05, h * 0.9), (w * 0.95, h * 0.9)], fill=(*INK, 90), width=int(1 * S))
    out = glow(lay, glow_r, 1.2) if glow_r else lay
    out.alpha_composite(txt)
    return out


def tilt(lay, dst_w, dst_h, skew=0.12):
    """Перспективный наклон слоя."""
    w, h = lay.size
    return lay.transform((dst_w, dst_h), Image.QUAD, (0, int(h * skew), 0, h, w, h - int(h * skew * 0.4), w, int(h * skew * 0.5)), Image.BICUBIC)


def e3(i, t):
    """График-линия в неоне над сценой."""
    out = dark_bg(4)
    out.alpha_composite(render_port(cam_at(t)[0], CAM0[1], "wire", wire_color=(40, 90, 130), alpha=110))
    ch = chart_layer(t, int(W * 0.5), int(H * 0.45))
    ch = tilt(ch, ch.width, ch.height, 0.10 + 0.02 * math.sin(t))
    out.alpha_composite(ch, (int(W * 0.3), int(H * 0.22 + 6 * S * math.sin(t * 1.3))))
    return out


NODES = [(0.2, 0.55), (0.33, 0.35), (0.45, 0.6), (0.58, 0.3), (0.7, 0.55), (0.82, 0.38), (0.6, 0.78), (0.35, 0.8)]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6), (6, 7), (7, 0), (1, 3), (4, 6)]
NODE_NAMES = ["ТЕРМИНАЛ 1", "СКЛАД", "ПРИЧАЛ 3", "ЗАДЕРЖКА", "ТАМОЖНЯ", "ДОК", "СБОЙ", "ВЪЕЗД"]


def e4(i, t):
    """Сеть узлов с пульсом по дугам."""
    out = dark_bg(5)
    out.alpha_composite(render_port(cam_at(t)[0], CAM0[1], "wire", wire_color=(40, 90, 130), alpha=120))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    P = [(x * W, y * H) for x, y in NODES]
    for ei, (a, b) in enumerate(EDGES):
        k = ease((t - 0.2 - ei * 0.08) / 0.6)
        if k <= 0:
            continue
        mx, my = (P[a][0] + P[b][0]) / 2, (P[a][1] + P[b][1]) / 2 - 60 * S
        pts = [bezier(P[a], (mx, my), (mx, my), P[b], u / 40) for u in range(41)]
        d.line(pts[:max(2, int(41 * k))], fill=(*NEON, 150), width=int(2 * S))
        if k >= 1:
            u = (t * 0.5 + ei * 0.17) % 1.0
            x, y = pts[int(u * 40)]
            d.ellipse((x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S), fill=(*NEON2, 255))
    for ni, (x, y) in enumerate(P):
        k = ease((t - ni * 0.12) / 0.4)
        if k <= 0:
            continue
        alarm = ni in (3, 6) and t > 1.8
        col = ORANGE if alarm else NEON
        r = 9 * S * k * (1.3 if alarm and int(t * 4) % 2 == 0 else 1)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(*col, 255))
        d.ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), outline=(*col, 120), width=int(2 * S))
        d.text((x + 16 * S, y - 10 * S), NODE_NAMES[ni], font=F_XS, fill=(*INK, int(230 * k)))
    out.alpha_composite(glow(lay, 10, 1.3))
    ImageDraw.Draw(out).text((W * 0.05, H * 0.08), "УЗЛЫ ПОРТА · ТРЕВОГА", font=F_M, fill=(*INK, 255))
    return out


def e5(i, t):
    """Вихри-спирали из частиц поверх карты."""
    out = dark_bg(6)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for ci, (cx, cy, rot, sz) in enumerate([(0.32, 0.5, 1.0, 1.0), (0.68, 0.62, -0.8, 0.75), (0.8, 0.22, 1.2, 0.5)]):
        k = ease((t - ci * 0.3) / 1.0)
        for arm in range(4):
            for j in range(160):
                a = j * 0.075 + arm * 1.571 + t * rot * 1.5
                r = (10 + j * 3.2) * S * sz * k
                x, y = cx * W + r * math.cos(a), cy * H + r * math.sin(a) * 0.72
                rr = (1.4 + (1 - j / 160) * 2.6) * S
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(*NEON2, int(240 * (1 - j / 160) ** 0.7 * k)))
    out.alpha_composite(glow(lay, 10, 1.5))
    ImageDraw.Draw(out).text((W * 0.05, H * 0.08), "ШТОРМ · ЧЁРНОЕ МОРЕ", font=F_M, fill=(*INK, 255))
    return out


def load_countries():
    p = A.geojson
    if not p or not os.path.exists(p):
        return []
    try:
        g = json.load(open(p))
    except Exception:
        return []
    rings = []
    for f in g["features"]:
        geom = f["geometry"]
        if not geom:
            continue
        rs = geom["coordinates"] if geom["type"] == "Polygon" else [r for pg in geom["coordinates"] for r in pg]
        for r in rs:
            if len(r) > 12:
                rings.append([(float(x), float(y)) for x, y in r[::2]])
    return rings


COUNTRIES = load_countries()


def sphere_pt(lon, lat, R, cx, cy, rot):
    la, lo = math.radians(lat), math.radians(lon + rot)
    x, y, z = math.cos(la) * math.cos(lo), math.sin(la), math.cos(la) * math.sin(lo)
    tl = math.radians(18)
    y, z = y * math.cos(tl) - z * math.sin(tl), y * math.sin(tl) + z * math.cos(tl)
    return cx + x * R, cy - y * R, z


def draw_globe(lay, t, cx, cy, R, mesh=True, cont=True, lights=False, rot_speed=12, dim=False):
    d = ImageDraw.Draw(lay); rot = t * rot_speed
    cont_col = (70, 90, 120) if dim else NEON2
    if mesh:
        for lat in range(-75, 90, 15):
            pts = [sphere_pt(lon, lat, R, cx, cy, rot) for lon in range(0, 361, 6)]
            for a, b in zip(pts, pts[1:]):
                if a[2] > 0 and b[2] > 0:
                    d.line([a[:2], b[:2]], fill=(*NEON, 90), width=max(1, int(1 * S)))
        for lon in range(0, 360, 15):
            pts = [sphere_pt(lon, lat, R, cx, cy, rot) for lat in range(-90, 91, 6)]
            for a, b in zip(pts, pts[1:]):
                if a[2] > 0 and b[2] > 0:
                    d.line([a[:2], b[:2]], fill=(*NEON, 90), width=max(1, int(1 * S)))
    if cont:
        for ring in COUNTRIES:
            pts = [sphere_pt(lo, la, R, cx, cy, rot) for lo, la in ring]
            for a, b in zip(pts, pts[1:]):
                if a[2] > 0.02 and b[2] > 0.02:
                    d.line([a[:2], b[:2]], fill=(*cont_col, int(60 + 190 * min(a[2], 1))), width=max(1, int(1.6 * S)))
    if lights:
        r = np.random.default_rng(11)
        for ring in COUNTRIES:
            if len(ring) < 20:
                continue
            xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
            for _ in range(len(ring)):
                lo, la = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys))
                x, y, z = sphere_pt(lo, la, R, cx, cy, rot)
                if z > 0.05:
                    rr = (0.8 + r.random() * 1.6) * S
                    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 215, 150, int(240 * z)))


def e6(i, t):
    """Каркасный глобус с текстом внутри."""
    out = dark_bg(7)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_globe(lay, t, W / 2, H / 2, H * 0.4)
    out.alpha_composite(glow(lay, 6, 1.0))
    k = ease((t - 0.8) / 0.6)
    if k > 0:
        d = ImageDraw.Draw(out)
        d.text((W / 2, H / 2 - 20 * S), "ВСЁ, ЧТО ВЫ ВИДИТЕ,", font=F_M, fill=(*INK, int(255 * k)), anchor="mm")
        d.text((W / 2, H / 2 + 24 * S), "НАРИСОВАНО КОДОМ", font=F_M, fill=(*INK, int(255 * k)), anchor="mm")
    return out


def e7(i, t):
    """Парящие карточки документов с подсветкой строки."""
    out = dark_bg(8)
    out.alpha_composite(render_port(cam_at(t)[0], CAM0[1], "wire", wire_color=(40, 90, 130), alpha=80))
    for ci, (x0, title, hl, line) in enumerate([(0.18, "УКАЗ № 1142", 3, "СРОК ОПЛАТЫ: 30 ДНЕЙ"), (0.56, "ДОГОВОР ПОСТАВКИ", 5, "ШТРАФ: 2 % В ДЕНЬ")]):
        k = ease((t - 0.3 - ci * 0.4) / 0.6)
        if k <= 0:
            continue
        w, h = int(W * 0.26), int(H * 0.62)
        card = Image.new("RGBA", (w, h), (14, 18, 28, int(235 * k))); cd = ImageDraw.Draw(card)
        cd.rectangle((0, 0, w - 1, h - 1), outline=(*NEON, int(160 * k)), width=int(2 * S))
        cd.text((w * 0.08, h * 0.06), title, font=F_S, fill=(*INK, int(255 * k)))
        for ln in range(9):
            y = h * 0.2 + ln * h * 0.08
            if ln == hl and t > 1.2 + ci * 0.4:
                kk = ease((t - 1.2 - ci * 0.4) / 0.3)
                cd.rectangle((w * 0.06, y - 4 * S, w * 0.06 + (w * 0.88) * kk, y + 22 * S), fill=(*ORANGE, 200))
                cd.text((w * 0.08, y), line, font=F_XS, fill=(20, 20, 24, 255))
            else:
                cd.line([(w * 0.08, y + 9 * S), (w * (0.4 + 0.5 * ((ln * 7) % 5) / 5), y + 9 * S)], fill=(*INK, int(70 * k)), width=int(5 * S))
        card = tilt(card, w, h, 0.07 if ci == 0 else -0.05)
        out.alpha_composite(card, (int(x0 * W), int(H * 0.2 + 8 * S * math.sin(t * 1.5 + ci) + (1 - k) * 60 * S)))
    ImageDraw.Draw(out).text((W * 0.05, H * 0.08), "ДОКУМЕНТЫ · ЧТО ВАЖНО", font=F_M, fill=(*INK, 255))
    return out


def query_bar(out, t, text, t0=0.2, y=0.06):
    d = ImageDraw.Draw(out)
    w, h = int(W * 0.46), int(60 * S)
    x0, y0 = int(W * 0.27), int(H * y)
    k = ease((t - t0) / 0.3)
    if k <= 0:
        return 0
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=int(h / 2), fill=(250, 250, 250, int(245 * k)))
    n = int(len(text) * max(0.0, min(1.0, (t - t0 - 0.3) / 1.2)))
    d.text((x0 + 26 * S, y0 + 16 * S), text[:n] + ("|" if int(t * 3) % 2 == 0 and n < len(text) else ""), font=F_S, fill=(30, 30, 36, 255))
    d.ellipse((x0 + w - 48 * S, y0 + 12 * S, x0 + w - 12 * S, y0 + 48 * S), fill=(*NEON, 255) if n >= len(text) else (200, 200, 205, 255))
    return 1 if n >= len(text) else 0


def e8(i, t):
    """Строка вопроса сверху → ответ в сцене."""
    out = dark_bg(9)
    out.alpha_composite(render_port(cam_at(t)[0], CAM0[1], "wire", wire_color=(40, 90, 130), alpha=110))
    if query_bar(out, t, "Как рост цены топлива на 5 % ударит по марже?"):
        ch = chart_layer(t - 1.9, int(W * 0.5), int(H * 0.45))
        ch = tilt(ch, ch.width, ch.height, 0.1)
        out.alpha_composite(ch, (int(W * 0.3), int(H * 0.3)))
    return out


def e10(i, t):
    """Планета ночью: огни городов, ободок атмосферы, блик, титр."""
    out = Image.new("RGBA", (W, H), (2, 3, 6, 255))
    d = ImageDraw.Draw(out)
    r = np.random.default_rng(12)
    for _ in range(400):
        x, y = r.uniform(0, W), r.uniform(0, H * 0.6); s = r.uniform(0.4, 1.4) * S
        d.ellipse((x - s, y - s, x + s, y + s), fill=(220, 225, 240, int(r.uniform(60, 200))))
    R = H * 0.98; cx, cy = W * 0.5, H * 1.08 - 8 * S * t
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(6, 8, 12, 255))
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(rim).ellipse((cx - R, cy - R, cx + R, cy + R), outline=(90, 160, 255, 230), width=int(5 * S))
    out.alpha_composite(glow(rim, 18, 1.6))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_globe(lay, t * 0.2, cx, cy, R, mesh=False, cont=True, lights=True, rot_speed=4, dim=True)
    out.alpha_composite(glow(lay, 4, 0.9))
    fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = ease((t - 0.5) / 1.5)
    fx, fy = cx + R * math.cos(math.radians(-50)), cy + R * math.sin(math.radians(-50))
    rr = 26 * S * k
    ImageDraw.Draw(fl).ellipse((fx - rr, fy - rr, fx + rr, fy + rr), fill=(255, 240, 210, int(255 * k)))
    out.alpha_composite(glow(fl, 90, 2.2))
    kk = ease((t - 1.0) / 0.8)
    if kk > 0:
        ImageDraw.Draw(out).text((W / 2, H * 0.5), "МАТРИЦА ВЛАСТИ · ВЫПУСК", font=F_T, fill=(*INK, int(255 * kk)), anchor="mm")
    return out


def e11(i, t):
    """Макет дашборда с нашими данными, поворот в перспективе."""
    out = dark_bg(10)
    w, h = int(W * 0.7), int(H * 0.7)
    pan = Image.new("RGBA", (w, h), (12, 16, 24, 240)); d = ImageDraw.Draw(pan)
    d.rectangle((0, 0, w - 1, h - 1), outline=(*NEON, 140), width=int(2 * S))
    d.text((w * 0.04, h * 0.05), "СВОДКА ДНЯ · ПОСТАВКИ", font=F_M, fill=(*INK, 255))
    k = ease((t - 0.4) / 1.5)
    for ci, (lab, val) in enumerate([("СУДОВ В ПУТИ", 248), ("КОНТЕЙНЕРОВ", 18420), ("ВОВРЕМЯ, %", 96.8)]):
        x = w * 0.04; y = h * 0.22 + ci * h * 0.2
        d.text((x, y), lab, font=F_XS, fill=(*INK, 170))
        v = val * k
        d.text((x, y + 22 * S), (("%.1f" % v) if isinstance(val, float) else ("%d" % v)).replace(".", ","), font=F_T, fill=(*NEON2, 255))
    gl = Image.new("RGBA", (int(w * 0.36), int(w * 0.36)), (0, 0, 0, 0))
    draw_globe(gl, t, gl.width / 2, gl.height / 2, gl.width * 0.42)
    pan.alpha_composite(glow(gl, 5), (int(w * 0.32), int(h * 0.2)))
    ch = chart_layer(t, int(w * 0.3), int(h * 0.4), "ЗАДЕРЖКИ, Ч", "+23", seed=8)
    pan.alpha_composite(ch, (int(w * 0.68), int(h * 0.2)))
    pan = pan.transform((w, h), Image.QUAD, (0, int(h * 0.06 * math.sin(t * 0.6)), 0, h, w, h - int(h * 0.05), w, int(h * 0.04)), Image.BICUBIC)
    out.alpha_composite(pan, (int(W * 0.15), int(H * 0.15)))
    return out


def ship_scene(t):
    """Наша сцена с судном для накладок 12 и 13."""
    photo = water_photo(5)
    objs = [box(0, 0, -1.5, 40, 9, 4.0, (45, 55, 75)), box(12, 0, 2.5, 8, 7, 6, (225, 225, 230))] + \
           [box(-16 + c * 5, 0, 2.5, 4.6, 7, 2.6, [(200, 60, 50), (40, 90, 160), (60, 140, 80)][c % 3]) for c in range(5)]
    pos, look = (-10 + 4 * t, 60, 14), (0, 0, 2)
    photo.alpha_composite(render_port(pos, look, "shaded", objs))
    pv = [project(v, pos, look) for v in objs[0]["v"]] + [project(v, pos, look) for v in objs[1]["v"]]
    xs = [p[0] for p in pv]; ys = [p[1] for p in pv]
    return photo, (min(xs), min(ys), max(xs), max(ys)), objs, (pos, look)


def osc(lay, x, y, w, h, t, seed, label):
    d = ImageDraw.Draw(lay)
    d.rectangle((x, y, x + w, y + h), fill=(8, 10, 16, 170), outline=(*NEON, 120), width=int(1 * S))
    d.text((x + 8 * S, y + 4 * S), label, font=F_XS, fill=(*INK, 200))
    r = np.random.default_rng(seed)
    amp = 0.5 + 0.5 * r.random(61)
    pts = [(x + 8 * S + j * (w - 16 * S) / 60, y + h * 0.65 - h * 0.3 * math.sin(j * 0.4 + t * 5 + seed) * amp[j]) for j in range(61)]
    d.line(pts, fill=(*NEON2, 230), width=int(2 * S))


def e12(i, t):
    """HUD-слежение: рамка на объекте, выноска со скоростью, мини-графики."""
    out, bb, _, _ = ship_scene(t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    k = ease((t - 0.3) / 0.5)
    x0, y0, x1, y1 = bb; pad = 18 * S
    x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    L = 40 * S * k
    for (ax, ay, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(ax, ay), (ax + sx * L, ay)], fill=(*NEON2, 255), width=int(3 * S)); d.line([(ax, ay), (ax, ay + sy * L)], fill=(*NEON2, 255), width=int(3 * S))
    if k >= 1:
        kk = ease((t - 0.8) / 0.4)
        lx, ly = x1, y0 + (y1 - y0) * 0.3
        d.line([(lx, ly), (lx + 120 * S * kk, ly - 70 * S * kk)], fill=(*NEON2, 230), width=int(2 * S))
        if kk >= 1:
            v = 3.48 + 0.1 * math.sin(t * 2)
            d.text((lx + 128 * S, ly - 100 * S), ("%.2f м/с" % v).replace(".", ","), font=F_M, fill=(*INK, 255))
            d.text((lx + 128 * S, ly - 64 * S), "СУХОГРУЗ · КУРС 94°", font=F_XS, fill=(*NEON2, 230))
    osc(lay, int(W * 0.04), int(H * 0.72), int(W * 0.22), int(H * 0.2), t, 1, "ЗВУК · Гц")
    osc(lay, int(W * 0.28), int(H * 0.72), int(W * 0.22), int(H * 0.2), t, 2, "ДВИЖЕНИЕ · м/с")
    out.alpha_composite(glow(lay, 6, 1.0))
    return out


def e13(i, t):
    """Режим «чертёж»: синий монохром, линии обтекания, размерные стрелки, мини-график."""
    photo, bb, objs, cam = ship_scene(t)
    k = ease((t - 0.3) / 0.7)
    a = np.asarray(photo.convert("RGB")).astype(np.float32)
    lum = a.mean(-1, keepdims=True) / 255
    blue = np.concatenate([lum * 40 + 10, lum * 90 + 30, lum * 200 + 70], -1)
    out = Image.fromarray(np.clip(a * (1 - k) + blue * k, 0, 255).astype(np.uint8)).convert("RGBA")
    out.alpha_composite(glow(render_port(cam[0], cam[1], "wire", objs, wire_color=(160, 210, 255), alpha=int(220 * k)), 5, 0.8))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = bb
    if k >= 1:
        for ln in range(8):
            yy = y0 + (y1 - y0) * (0.1 + ln * 0.11)
            pts = []
            for j in range(80):
                u = j / 79
                x = x0 - 200 * S + (x1 - x0 + 400 * S) * u
                bump = math.exp(-((u - 0.5) / 0.25) ** 2) * (1 - ln / 8) * 40 * S
                pts.append((x, yy - bump + 4 * S * math.sin(u * 20 + t * 3)))
            n0 = int(((t * 0.6 + ln * 0.1) % 1.0) * 80); seg = pts[n0:n0 + 18]
            d.line(pts, fill=(*NEON, 70), width=int(1 * S))
            if len(seg) > 1:
                d.line(seg, fill=(*NEON2, 230), width=int(2 * S))
        kk = ease((t - 1.6) / 0.5)
        if kk > 0:
            yy = y1 + 40 * S
            d.line([(x0, yy), (x0 + (x1 - x0) * kk, yy)], fill=(*INK, 230), width=int(2 * S))
            d.line([(x0, yy - 10 * S), (x0, yy + 10 * S)], fill=(*INK, 230), width=int(2 * S)); d.line([(x1, yy - 10 * S), (x1, yy + 10 * S)], fill=(*INK, int(230 * kk)), width=int(2 * S))
            d.text(((x0 + x1) / 2, yy + 14 * S), "ДЛИНА 294 М", font=F_XS, fill=(*INK, int(255 * kk)), anchor="ma")
            xx = x1 + 40 * S
            d.line([(xx, y0), (xx, y0 + (y1 - y0) * kk)], fill=(*INK, 230), width=int(2 * S))
            d.text((xx + 10 * S, (y0 + y1) / 2), "ОСАДКА 14 М", font=F_XS, fill=(*INK, int(255 * kk)))
    out.alpha_composite(glow(lay, 6, 1.0))
    if k >= 1:
        out.alpha_composite(chart_layer(t - 1.2, int(W * 0.24), int(H * 0.26), "СОПРОТИВЛЕНИЕ", "0,82", seed=9, color=NEON2, glow_r=5), (int(W * 0.72), int(H * 0.66)))
    ImageDraw.Draw(out).text((W * 0.04, H * 0.06), "РЕЖИМ ЧЕРТЕЖА", font=F_M, fill=(*INK, int(255 * k)))
    return out


EFFECTS = {1: e1, 2: e2, 3: e3, 4: e4, 5: e5, 6: e6, 7: e7, 8: e8, 10: e10, 11: e11, 12: e12, 13: e13}
NAMES = {1: "foto_karkas", 2: "linii_begut", 3: "grafik_neon", 4: "set_uzlov", 5: "vihri", 6: "globus", 7: "kartochki_dok",
         8: "stroka_zaprosa", 10: "planeta_noch", 11: "dashboard", 12: "hud_slezhenie", 13: "chertezh"}


def job(args):
    n, i = args
    img = finish(EFFECTS[n](i, i / FPS), i)
    img.save(os.path.join(A.out, "E%02d_%s" % (n, NAMES[n]), "f_%04d.png" % i))
    return n, i


if __name__ == "__main__":
    todo = [int(x) for x in A.effects.split(",") if x.strip()]
    N = int(FPS * DUR)
    for n in todo:
        os.makedirs(os.path.join(A.out, "E%02d_%s" % (n, NAMES[n])), exist_ok=True)
    jobs = [(n, i) for n in todo for i in range(N)]
    with Pool(os.cpu_count() or 2) as pool:
        for _ in pool.imap_unordered(job, jobs, chunksize=4):
            pass
    print("done", len(jobs), "frames; countries", len(COUNTRIES))
