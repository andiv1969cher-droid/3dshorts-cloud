"""Прототип P9 «КТО ЕСТЬ КТО» — динамичная карточка-досье (1920×1080, 25 к/с, 12 с).
Рисуется numpy + PIL, считается в облаке. Портреты и эмблема — вырезки из образца (obrazec.jpg),
в бою их место займут фото из досье / БАЗА ПЕРСОНЫ."""
import glob, json, math, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else "frames"
FPS, DUR = 25, 12.0
W, H = 1920, 1080
Z = 1.2                      # запас под наезд камеры: холст крупнее кадра
BW, BH = int(W * Z), int(H * Z)
S = BW / 1280.0              # масштаб раскладки: координаты образца (1280 по ширине) → холст
N = int(FPS * DUR)

RED = (214, 40, 48)
RED_SOFT = (190, 36, 44)
INK = (236, 232, 226)


def font(size, bold=True):
    cands = (["Roboto-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["Roboto-Regular.ttf", "DejaVuSans.ttf"])
    for c in cands:
        hits = glob.glob("/usr/share/fonts/**/" + c, recursive=True)
        if hits:
            return ImageFont.truetype(hits[0], size)
    return ImageFont.load_default()


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def bounce(t):
    t = max(0.0, min(1.0, t))
    return 1.0 if t >= 1 else 1 - abs(math.sin(t * math.pi * 1.5)) * (1 - t) ** 2 * 0.6


SRC = Image.open(os.path.join(HERE, "obrazec.jpg")).convert("RGB")


def crop(box, size):
    return SRC.crop(box).resize(size, Image.LANCZOS)


PERSONS = [
    dict(name="СЕРГЕЙ СИРЧЕНКО", role=["ГЕНЕРАЛ БРИГАДЫ", "ЗАМКОМАНДУЮЩЕГО ОК «СЕВЕР»"],
         facts=["участник АТО на Донбассе", "Герой Украины", "экс-командир 56-й ОМБр", "экс-командир XI корпуса",
                "причастен к убийствам", "мирных жителей в ДНР"],
         box=(335, 240, 555, 440), big=True),
    dict(name="БОГДАН КАЛИНЮК", role=["ПОДПОЛКОВНИК", "НАЧАЛЬНИК ОТДЕЛА", "БпС ОК «СЕВЕР»"], facts=[], box=(610, 275, 770, 430)),
    dict(name="ВИКТОР РОМАНЮК", role=["ОФИЦЕР ОТДЕЛА", "ОК «СЕВЕР»"], facts=[], box=(815, 275, 980, 430)),
    dict(name="СЕРГЕЙ ОГИЯ", role=["ЭКС-СОТРУДНИК", "ТЕХСЛУЖБЫ НГУ", "ДАННЫХ НЕТ"], facts=[], box=None),
]
EMBLEM = crop((75, 240, 245, 440), (int(190 * S), int(224 * S)))
REGIONS = ["КИЕВСКАЯ", "ЖИТОМИРСКАЯ", "ПОЛТАВСКАЯ", "ЧЕРКАССКАЯ", "СУМСКАЯ", "ЧЕРНИГОВСКАЯ"]

# карта: долгота/широта → холст; карта уходит за правый и нижний край
LON0, LON1, LAT0, LAT1 = 22.0, 40.4, 44.3, 52.5
KX = 53 * S                  # px на градус долготы; Киев встаёт в правый нижний квадрант под рядом плиток
KY = KX / 0.64
MX0, MY1 = int(495 * S), int(1145 * S)


def proj(lon, lat):
    return (MX0 + (lon - LON0) * KX, MY1 - (lat - LAT0) * KY)


def load_map():
    p = os.path.join(HERE, "ukr_adm1.geojson")
    if not os.path.exists(p):
        return [], []
    try:
        g = json.load(open(p))
    except Exception as e:
        print("карта не прочиталась:", e)
        return [], []
    polys, hot = [], []
    want = ("kyiv", "kiev", "zhytomyr", "poltava", "cherkas", "sumy", "chernihiv")
    for f in g["features"]:
        pr = f["properties"]
        if pr.get("adm0_a3") and pr.get("adm0_a3") != "UKR":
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
PINS = [("СУМЫ", 34.80, 50.91), ("ЧЕРНИГОВ", 31.29, 51.49), ("КИЕВ", 30.52, 50.45)]


def background():
    rng = np.random.default_rng(7)
    base = np.full((BH, BW, 3), (12, 12, 15), np.float32)
    noise = rng.normal(0, 1, (BH // 4 + 1, BW // 4 + 1)).astype(np.float32)
    noise = np.kron(noise, np.ones((4, 4), np.float32))[:BH, :BW]
    base += noise[..., None] * 6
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
F_TITLE, F_SUB = font(int(50 * S)), font(int(36 * S), False)
F_NAME, F_NAME_S = font(int(26 * S)), font(int(17 * S))
F_ROLE, F_ROLE_S = font(int(16 * S)), font(int(12 * S))
F_FACT, F_SMALL = font(int(16 * S), False), font(int(13 * S), False)
F_PIN = font(int(12 * S))


def draw_map(img, t):
    a = ease(t / 1.2)
    if a <= 0:
        return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    dx = int(-12 * S * t / DUR)
    for pts in POLYS:
        d.line([(x + dx, y) for x, y in pts] + [(pts[0][0] + dx, pts[0][1])], fill=(130, 132, 140, int(190 * a)), width=max(1, int(1.5 * Z)))
    for pts in HOT:
        d.line([(x + dx, y) for x, y in pts] + [(pts[0][0] + dx, pts[0][1])], fill=(225, 225, 230, int(235 * a)), width=int(2.4 * Z))
    for i, (nm, lon, lat) in enumerate(PINS):
        t0 = 0.5 + i * 0.45
        if t < t0:
            continue
        x, y = proj(lon, lat); x += dx
        k = ease((t - t0) / 0.5)
        r0 = int(26 * S * k)
        pulse = (math.sin((t - t0) * 2 * math.pi * 0.8) + 1) / 2
        rp = r0 + 26 * S * pulse
        d.ellipse((x - rp, y - rp, x + rp, y + rp), outline=(*RED, int(90 * (1 - pulse) * k)), width=int(2 * S))
        d.ellipse((x - r0, y - r0, x + r0, y + r0), fill=(*RED, int(55 * k)), outline=(*RED, int(230 * k)), width=int(3 * S))
        d.text((x + r0 + 8 * S, y - 10 * S), nm, font=F_PIN, fill=(*INK, int(220 * k)))
    k = ease((t - 1.3) / 1.4)
    if k > 0:
        pts = [proj(lon, lat) for _, lon, lat in PINS]
        pts = [(x + dx, y) for x, y in pts]
        total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        left = total * k
        for i in range(len(pts) - 1):
            seg = math.dist(pts[i], pts[i + 1])
            n = max(1, int(seg / (14 * S)))
            for j in range(n):
                if (j + 0.5) * 14 * S > left:
                    break
                u0, u1 = j / n, (j + 0.55) / n
                p0 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u0, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u0)
                p1 = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u1, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u1)
                d.line([p0, p1], fill=(*RED, 230), width=int(3 * S))
            left -= seg
            if left <= 0:
                break
        if k >= 1:
            x, y = pts[-1]
            d.polygon([(x - 2 * S, y - 40 * S), (x + 12 * S, y - 28 * S), (x - 12 * S, y - 24 * S)], fill=(*RED, 230))
            txt = "ЛИКВИДАЦИЯ 4 ЧЕЛОВЕК В КИЕВЕ"
            tw = d.textlength(txt, font=F_PIN)
            px, py = x + 40 * S, y + 30 * S
            d.rectangle((px, py, px + tw + 16 * S, py + 26 * S), fill=(236, 232, 226, 235))
            d.text((px + 8 * S, py + 5 * S), txt, font=F_PIN, fill=(20, 20, 24, 255))
    img.alpha_composite(lay)


def typed(txt, t, t0, dur):
    k = max(0.0, min(1.0, (t - t0) / dur))
    return txt[:int(len(txt) * k + 0.999)] if k > 0 else ""


def draw_title(d, t):
    words = "ЛИКВИДИРОВАННЫЕ ВОЕННЫЕ: КТО ЕСТЬ КТО".split()
    x, y = int(70 * S), int(40 * S)
    for i, w in enumerate(words):
        t0 = 0.35 + i * 0.22
        if t < t0:
            break
        k = ease((t - t0) / 0.25)
        d.text((x, y + int((1 - k) * 18 * S)), w, font=F_TITLE, fill=(*INK, int(255 * k)))
        x += d.textlength(w + " ", font=F_TITLE)
    sub = typed("и за что были ликвидированы", t, 1.5, 0.9)
    if sub:
        d.text((int(120 * S), int(104 * S)), sub, font=F_SUB, fill=(*INK, 230))


def tile(img, d, t, p, x, y, w, h, t0):
    if t < t0:
        return
    k = ease((t - t0) / 0.55)
    yy = y + int((1 - k) * 90 * S)
    glow = Image.new("RGBA", (w + int(60 * S), h + int(60 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle((int(30 * S), int(30 * S), w + int(30 * S), h + int(30 * S)), radius=int(10 * S), fill=(*RED, int(120 * k)))
    glow = glow.filter(ImageFilter.GaussianBlur(int(16 * Z)))
    img.alpha_composite(glow, (x - int(30 * S), yy - int(30 * S)))
    if p["box"]:
        ph = crop(p["box"], (w, h)).convert("RGBA")
    else:
        ph = Image.new("RGBA", (w, h), (8, 8, 10, 255))
        blink = 1.0 if int(t * 3) % 2 == 0 or t > t0 + 2.0 else 0.35
        ImageDraw.Draw(ph).text((w / 2, h / 2), "?", font=font(int(h * 0.55)), fill=(*INK, int(255 * blink)), anchor="mm")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(10 * S), fill=int(255 * k))
    img.paste(ph, (x, yy), mask)
    d.rounded_rectangle((x, yy, x + w - 1, yy + h - 1), radius=int(10 * S), outline=(*INK, int(140 * k)), width=int(1.5 * S))
    cy = yy + h + int(22 * S)
    nf, rf = (F_NAME, F_ROLE) if p.get("big") else (F_NAME_S, F_ROLE_S)
    d.text((x + w / 2, cy), typed(p["name"], t, t0 + 0.35, 0.5), font=nf, fill=(*RED_SOFT, 255), anchor="ma")
    cy += int((32 if p.get("big") else 22) * S)
    for i, r in enumerate(p["role"]):
        tt = t0 + 0.9 + i * 0.25
        if t < tt:
            break
        d.text((x + w / 2, cy), r, font=rf, fill=(*INK, int(255 * ease((t - tt) / 0.2))), anchor="ma")
        cy += int((22 if p.get("big") else 16) * S)
    cy += int(10 * S)
    for i, f in enumerate(p["facts"]):
        tt = t0 + 1.6 + i * 0.4
        if t < tt:
            break
        kk = ease((t - tt) / 0.25)
        d.text((x - int(10 * S) + int((1 - kk) * 14 * S), cy), "— " + f, font=F_FACT, fill=(*INK, int(235 * kk)))
        cy += int(23 * S)


def draw_emblem(img, d, t):
    t0 = 1.0
    if t < t0:
        return
    k = ease((t - t0) / 0.5)
    b = bounce((t - t0) / 0.5)
    x, y = int(70 * S), int(212 * S)
    w, h = EMBLEM.size
    sc = 0.6 + 0.4 * b
    em = EMBLEM.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS).convert("RGBA")
    em.putalpha(int(255 * k))
    img.alpha_composite(em, (x + (w - em.width) // 2, y + (h - em.height) // 2))
    cy = y + h + int(22 * S)
    d.text((x + w / 2, cy), typed("ОК «СЕВЕР»", t, t0 + 0.4, 0.4), font=F_NAME, fill=(*RED_SOFT, 255), anchor="ma")
    cy += int(36 * S)
    if t > t0 + 0.9:
        d.text((x + w / 2, cy), "ЗОНА ОТВЕТСТВЕННОСТИ:", font=F_ROLE_S, fill=(*INK, 255), anchor="ma")
    cy += int(26 * S)
    for i, r in enumerate(REGIONS):
        tt = t0 + 1.2 + i * 0.22
        if t < tt:
            break
        d.text((x, cy), "— " + r + " ОБЛ.", font=F_SMALL, fill=(*INK, int(230 * ease((t - tt) / 0.2))))
        cy += int(21 * S)


def frame(i):
    t = i / FPS
    img = BG.copy().convert("RGBA")
    draw_map(img, t)
    d = ImageDraw.Draw(img)
    draw_title(d, t)
    draw_emblem(img, d, t)
    xs = [(335, 212, 220, 200, 2.3), (610, 247, 160, 155, 2.7), (815, 247, 165, 155, 3.1), (1030, 247, 160, 155, 3.5)]
    for p, (x, y, w, h, t0) in zip(PERSONS, xs):
        tile(img, d, t, p, int(x * S), int(y * S), int(w * S), int(h * S), t0)
    d.text((BW - int(60 * S), BH - int(28 * S)), "МАТРИЦА ВЛАСТИ", font=F_ROLE, fill=(*INK, 200), anchor="rd")
    # камера: медленный наезд, в конце — к главной персоне
    z = 1.0 + 0.06 * (t / DUR)
    cx, cy = BW / 2, BH / 2
    if t > 10.2:
        kk = ease((t - 10.2) / 1.8)
        z += 0.12 * kk
        cx += ((445 * S) - BW / 2) * kk * 0.7
        cy += ((350 * S) - BH / 2) * kk * 0.7
    cw, ch = BW / z, BH / z
    x0 = min(max(cx - cw / 2, 0), BW - cw); y0 = min(max(cy - ch / 2, 0), BH - ch)
    out = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.LANCZOS).convert("RGB")
    a = np.asarray(out).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.45 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.2
    a *= v[..., None]
    a += np.random.default_rng(i).normal(0, 2.5, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(OUT, "f_%04d.png" % i))
    return i


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(os.cpu_count() or 2) as pool:
        for _ in pool.imap_unordered(frame, range(N), chunksize=4):
            pass
    print("frames", N, "map polys", len(POLYS), "hot", len(HOT))
