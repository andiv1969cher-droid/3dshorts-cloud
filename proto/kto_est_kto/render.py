"""«КТО ЕСТЬ КТО» — динамичная карточка-досье (1920×1080, 25 к/с), numpy + PIL, считается в облаке.
Вход — spec.json: заголовок, подзаголовок, эмблема (опц.), 2–5 персон (фото из досье или null → плитка «?»),
точки на карте (кольца) и маршрут, подсвеченные области, плашка, подпись канала, длительность.
Запуск: python3 render.py --spec spec.json --out frames [--geojson ukr_adm1.geojson]"""
import argparse, glob, json, math, os
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--spec", default="spec.json"); ap.add_argument("--out", default="frames"); ap.add_argument("--geojson", default="")
A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(A.spec)) or "."
SPEC = json.load(open(A.spec, encoding="utf-8"))

FPS = 25
DUR = float(SPEC.get("dur", 12.0))
W, H = 1920, 1080
Z = 1.2                       # холст крупнее кадра — запас под наезд камеры
BW, BH = int(W * Z), int(H * Z)
S = BW / 1280.0               # масштаб раскладки (координаты раскладки заданы в сетке 1280 по ширине)
N = int(FPS * DUR)
RED, RED_SOFT, INK = (214, 40, 48), (190, 36, 44), (236, 232, 226)


def font(size, bold=True):
    for c in (["Roboto-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["Roboto-Regular.ttf", "DejaVuSans.ttf"]):
        hits = glob.glob("/usr/share/fonts/**/" + c, recursive=True)
        if hits:
            return ImageFont.truetype(hits[0], max(1, int(size)))
    return ImageFont.load_default()


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def bounce(t):
    t = max(0.0, min(1.0, t)); return 1.0 if t >= 1 else 1 - abs(math.sin(t * math.pi * 1.5)) * (1 - t) ** 2 * 0.6


def cover(path, size, top_bias=0.35):
    """Фото под размер плитки без искажения: обрезка по большей стороне, лицо обычно выше центра."""
    im = Image.open(os.path.join(HERE, path)).convert("RGB")
    w, h = size; k = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * k + 0.5)), max(h, int(im.height * k + 0.5))), Image.LANCZOS)
    x0 = (im.width - w) // 2; y0 = int((im.height - h) * top_bias)
    return im.crop((x0, y0, x0 + w, y0 + h))


PERSONS = SPEC["persons"][:5]
PINS = SPEC.get("pins", [])
REGIONS = SPEC.get("regions", [])
EMBLEM = None
if SPEC.get("emblem"):
    EMBLEM = cover(SPEC["emblem"], (int(190 * S), int(224 * S)), 0.5) if not SPEC.get("emblem_fit") else \
        Image.open(os.path.join(HERE, SPEC["emblem"])).convert("RGBA")
    if EMBLEM.mode == "RGBA":
        k = min(190 * S / EMBLEM.width, 224 * S / EMBLEM.height)
        EMBLEM = EMBLEM.resize((int(EMBLEM.width * k), int(EMBLEM.height * k)), Image.LANCZOS)

# раскладка ряда плиток: первая — крупная, остальные меньше; всё в сетке 1280
n = len(PERSONS)
if n <= 4:
    small_w, small_h, gap = 160, 155, 45
else:
    small_w, small_h, gap = 140, 135, 32
x = 335
TILES = []
for i, p in enumerate(PERSONS):
    if i == 0:
        TILES.append((x, 212, 220, 200)); x += 220 + gap + 10
    else:
        TILES.append((x, 247, small_w, small_h)); x += small_w + gap
T_TILE = [2.3 + 0.4 * i for i in range(n)]

# карта: долгота/широта → холст. Точки встают в правый нижний квадрант под рядом плиток
LON0, LAT0 = float(SPEC.get("lon0", 22.0)), float(SPEC.get("lat0", 44.3))
KX = float(SPEC.get("map_scale", 53)) * S
KY = KX / 0.64
MX0, MY1 = int(SPEC.get("map_x0", 495) * S), int(SPEC.get("map_y1", 1145) * S)


def proj(lon, lat):
    return (MX0 + (lon - LON0) * KX, MY1 - (lat - LAT0) * KY)


def load_map():
    p = A.geojson or os.path.join(HERE, "ukr_adm1.geojson")
    try:
        g = json.load(open(p))
    except Exception as e:
        print("карта не прочиталась:", e); return [], []
    polys, hot = [], []
    want = tuple(w.lower() for w in SPEC.get("hot", []))
    cc = SPEC.get("country", "UKR")
    for f in g["features"]:
        pr = f["properties"]
        if pr.get("adm0_a3") and pr.get("adm0_a3") != cc:
            continue
        nm = (pr.get("shapeName") or pr.get("name_en") or pr.get("name") or "").lower()
        geom = f["geometry"]
        if not geom:
            continue
        rings = geom["coordinates"] if geom["type"] == "Polygon" else [r for pg in geom["coordinates"] for r in pg]
        for r in rings:
            pts = [proj(x, y) for x, y in r[::2]]
            (hot if any(w in nm for w in want) else polys).append(pts)
    return polys, hot


POLYS, HOT = load_map()


def background():
    rng = np.random.default_rng(7)
    base = np.full((BH, BW, 3), (12, 12, 15), np.float32)
    noise = rng.normal(0, 1, (BH // 4 + 1, BW // 4 + 1)).astype(np.float32)
    base += np.kron(noise, np.ones((4, 4), np.float32))[:BH, :BW][..., None] * 6
    yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
    red = np.exp(-(((xx - BW * 1.02) / (BW * 0.33)) ** 2 + ((yy - BH * 0.1) / (BH * 0.6)) ** 2))
    red2 = np.exp(-(((xx - BW * 0.05) / (BW * 0.25)) ** 2 + ((yy - BH * 1.0) / (BH * 0.35)) ** 2))
    base[..., 0] += (red + red2) * 70; base[..., 1] += (red + red2) * 8; base[..., 2] += (red + red2) * 10
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x in range(0, BW, int(48 * S)):
        for y in range(0, BH, int(48 * S)):
            d.point((x, y), fill=(40, 40, 46))
    return img


BG = background()
F_TITLE, F_SUB = font(50 * S), font(36 * S, False)
F_NAME, F_NAME_S = font(26 * S), font((17 if n <= 4 else 15) * S)
F_ROLE, F_ROLE_S = font(16 * S), font((12 if n <= 4 else 11) * S)
F_FACT, F_SMALL, F_PIN = font(16 * S, False), font(13 * S, False), font(12 * S)


def typed(txt, t, t0, dur):
    k = max(0.0, min(1.0, (t - t0) / dur))
    return txt[:int(len(txt) * k + 0.999)] if k > 0 else ""


def draw_map(img, t):
    a = ease(t / 1.2)
    if a <= 0 or (not POLYS and not PINS):
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    dx = int(-12 * S * t / DUR)
    for pts in POLYS:
        d.line([(x + dx, y) for x, y in pts] + [(pts[0][0] + dx, pts[0][1])], fill=(130, 132, 140, int(190 * a)), width=max(1, int(1.5 * Z)))
    for pts in HOT:
        d.line([(x + dx, y) for x, y in pts] + [(pts[0][0] + dx, pts[0][1])], fill=(225, 225, 230, int(235 * a)), width=int(2.4 * Z))
    for i, pin in enumerate(PINS):
        t0 = 0.5 + i * 0.45
        if t < t0:
            continue
        x, y = proj(pin["lon"], pin["lat"]); x += dx
        k = ease((t - t0) / 0.5); r0 = int(26 * S * k)
        pulse = (math.sin((t - t0) * 2 * math.pi * 0.8) + 1) / 2; rp = r0 + 26 * S * pulse
        d.ellipse((x - rp, y - rp, x + rp, y + rp), outline=(*RED, int(90 * (1 - pulse) * k)), width=int(2 * S))
        d.ellipse((x - r0, y - r0, x + r0, y + r0), fill=(*RED, int(55 * k)), outline=(*RED, int(230 * k)), width=int(3 * S))
        d.text((x + r0 + 8 * S, y - 10 * S), pin["name"], font=F_PIN, fill=(*INK, int(220 * k)))
    if SPEC.get("route", True) and len(PINS) >= 2:
        k = ease((t - 1.3) / 1.4)
        if k > 0:
            pts = [(proj(p["lon"], p["lat"])[0] + dx, proj(p["lon"], p["lat"])[1]) for p in PINS]
            total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)); left = total * k
            for i in range(len(pts) - 1):
                seg = math.dist(pts[i], pts[i + 1]); m = max(1, int(seg / (14 * S)))
                for j in range(m):
                    if (j + 0.5) * 14 * S > left:
                        break
                    u0, u1 = j / m, (j + 0.55) / m
                    p0 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u0, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u0)
                    p1 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u1, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u1)
                    d.line([p0, p1], fill=(*RED, 230), width=int(3 * S))
                left -= seg
                if left <= 0:
                    break
            if k >= 1:
                x, y = pts[-1]
                d.polygon([(x - 2 * S, y - 40 * S), (x + 12 * S, y - 28 * S), (x - 12 * S, y - 24 * S)], fill=(*RED, 230))
                if SPEC.get("plate"):
                    txt = SPEC["plate"]; tw = d.textlength(txt, font=F_PIN)
                    px, py = x + 40 * S, y + 30 * S
                    d.rectangle((px, py, px + tw + 16 * S, py + 26 * S), fill=(236, 232, 226, 235))
                    d.text((px + 8 * S, py + 5 * S), txt, font=F_PIN, fill=(20, 20, 24, 255))
    img.alpha_composite(lay)


def draw_title(d, t):
    x, y = int(70 * S), int(40 * S)
    for i, w in enumerate(SPEC["title"].split()):
        t0 = 0.35 + i * 0.22
        if t < t0:
            break
        k = ease((t - t0) / 0.25)
        d.text((x, y + int((1 - k) * 18 * S)), w, font=F_TITLE, fill=(*INK, int(255 * k)))
        x += d.textlength(w + " ", font=F_TITLE)
    sub = typed(SPEC.get("subtitle", ""), t, 1.5, 0.9)
    if sub:
        d.text((int(120 * S), int(104 * S)), sub, font=F_SUB, fill=(*INK, 230))


def tile(img, d, t, p, box, t0):
    if t < t0:
        return
    x, y, w, h = (int(v * S) for v in box)
    big = p is PERSONS[0]
    k = ease((t - t0) / 0.55); yy = y + int((1 - k) * 90 * S)
    glow = Image.new("RGBA", (w + int(60 * S), h + int(60 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((int(30 * S), int(30 * S), w + int(30 * S), h + int(30 * S)), radius=int(10 * S), fill=(*RED, int(120 * k)))
    glow = glow.filter(ImageFilter.GaussianBlur(int(16 * Z)))
    img.alpha_composite(glow, (x - int(30 * S), yy - int(30 * S)))
    if p.get("photo"):
        ph = cover(p["photo"], (w, h)).convert("RGBA")
    else:
        ph = Image.new("RGBA", (w, h), (8, 8, 10, 255))
        blink = 1.0 if int(t * 3) % 2 == 0 or t > t0 + 2.0 else 0.35
        ImageDraw.Draw(ph).text((w / 2, h / 2), "?", font=font(h * 0.55), fill=(*INK, int(255 * blink)), anchor="mm")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(10 * S), fill=int(255 * k))
    img.paste(ph, (x, yy), mask)
    d.rounded_rectangle((x, yy, x + w - 1, yy + h - 1), radius=int(10 * S), outline=(*INK, int(140 * k)), width=int(1.5 * S))
    cy = yy + h + int(22 * S)
    nf, rf = (F_NAME, F_ROLE) if big else (F_NAME_S, F_ROLE_S)
    d.text((x + w / 2, cy), typed(p["name"], t, t0 + 0.35, 0.5), font=nf, fill=(*RED_SOFT, 255), anchor="ma")
    cy += int((32 if big else 22) * S)
    for i, r in enumerate(p.get("role", [])):
        tt = t0 + 0.9 + i * 0.25
        if t < tt:
            break
        d.text((x + w / 2, cy), r, font=rf, fill=(*INK, int(255 * ease((t - tt) / 0.2))), anchor="ma")
        cy += int((22 if big else 16) * S)
    cy += int(10 * S)
    for i, f in enumerate(p.get("facts", [])):
        tt = t0 + 1.6 + i * 0.4
        if t < tt:
            break
        kk = ease((t - tt) / 0.25)
        d.text((x - int(10 * S) + int((1 - kk) * 14 * S), cy), "— " + f, font=F_FACT if big else F_SMALL, fill=(*INK, int(235 * kk)))
        cy += int((23 if big else 18) * S)


def draw_emblem(img, d, t):
    t0 = 1.0
    if t < t0 or not (EMBLEM or SPEC.get("org")):
        return
    k = ease((t - t0) / 0.5); b = bounce((t - t0) / 0.5)
    x, y = int(70 * S), int(212 * S)
    w, h = (EMBLEM.size if EMBLEM else (int(190 * S), int(60 * S)))
    if EMBLEM:
        sc = 0.6 + 0.4 * b
        em = EMBLEM.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS).convert("RGBA")
        em.putalpha(int(255 * k))
        img.alpha_composite(em, (x + (w - em.width) // 2, y + (h - em.height) // 2))
    cy = y + h + int(22 * S)
    d.text((x + w / 2, cy), typed(SPEC.get("org", ""), t, t0 + 0.4, 0.4), font=F_NAME, fill=(*RED_SOFT, 255), anchor="ma")
    cy += int(36 * S)
    if REGIONS and t > t0 + 0.9:
        d.text((x + w / 2, cy), SPEC.get("regions_title", "ЗОНА ОТВЕТСТВЕННОСТИ:"), font=F_ROLE_S, fill=(*INK, 255), anchor="ma")
    cy += int(26 * S)
    for i, r in enumerate(REGIONS):
        tt = t0 + 1.2 + i * 0.22
        if t < tt:
            break
        d.text((x, cy), "— " + r, font=F_SMALL, fill=(*INK, int(230 * ease((t - tt) / 0.2))))
        cy += int(21 * S)


def frame(i):
    t = i / FPS
    img = BG.copy().convert("RGBA")
    draw_map(img, t)
    d = ImageDraw.Draw(img)
    draw_title(d, t)
    draw_emblem(img, d, t)
    for p, box, t0 in zip(PERSONS, TILES, T_TILE):
        tile(img, d, t, p, box, t0)
    if SPEC.get("channel"):
        d.text((BW - int(60 * S), BH - int(28 * S)), SPEC["channel"], font=F_ROLE, fill=(*INK, 200), anchor="rd")
    z = 1.0 + 0.06 * (t / DUR); cx, cy = BW / 2, BH / 2
    tpush = DUR - 1.8
    if t > tpush:
        kk = ease((t - tpush) / 1.8); z += 0.12 * kk
        bx, by, bw, bh = TILES[0]
        cx += ((bx + bw / 2) * S - BW / 2) * kk * 0.7; cy += ((by + bh / 2 + 40) * S - BH / 2) * kk * 0.7
    cw, ch = BW / z, BH / z
    x0 = min(max(cx - cw / 2, 0), BW - cw); y0 = min(max(cy - ch / 2, 0), BH - ch)
    out = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS).convert("RGB")
    a = np.asarray(out).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a *= (1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.2)[..., None]
    a += np.random.default_rng(i).normal(0, 2.5, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(A.out, "f_%04d.png" % i))
    return i


if __name__ == "__main__":
    os.makedirs(A.out, exist_ok=True)
    with Pool(os.cpu_count() or 2) as pool:
        for _ in pool.imap_unordered(frame, range(N), chunksize=4):
            pass
    print("frames", N, "persons", n, "map polys", len(POLYS), "hot", len(HOT))
