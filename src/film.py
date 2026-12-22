"""Монтажный лист ролика «Кнехт» — 51,45 с под озвучку ПЛАНЕТЫ (тайминги из audio/knecht.srt).
Каждый кадр: имя, t0, t1, судно, cam(tl, dur) -> (loc, target, focal, dof), opts(tl, dur) -> dict.
xfade — длительность наплыва В СЛЕДУЮЩИЙ кадр (секунды), 0 — склейка встык."""
import math

import ship_modern as SM
import ship_old as SO
from common import smooth, vlerp, lerp

ZFC = SM.top_z(SM.KN_S) - SM.DRAFT
KX, KY = SM.KN_X, SM.KN_Y
ZD = SO.deck_z(SO.BX_S) - SO.DRAFT
BX = SO.BX
PANEL = (0.5, 5.8)

KEY_M = dict(azimuth_deg=150.0, elevation_deg=7.0, strength=5.0, color=(1.0, 0.72, 0.45))
WORLD_M = dict(sun_elev=6.0, sun_rot=205, sun_int=0.3, dust=4.0, sun_disc=False)
KEY_O = dict(azimuth_deg=200.0, elevation_deg=6.0, strength=4.5, color=(1.0, 0.7, 0.42))
WORLD_O = dict(sun_elev=5.0, sun_rot=160, sun_int=0.3, dust=3.5, sun_disc=False)
POST = dict(glare=0.4, vignette=0.5, grain=0.07, warm=0.05)


def _fill(cx, cy, cz, key_az, dist=3.0, dz=1.8, energy=140.0):
    """Заполняющий свет с теневой стороны тумбы: напротив ключевого солнца (этап 4, п.3)."""
    a = math.radians(key_az + 180.0)
    return dict(loc=(cx + dist * math.cos(a), cy + dist * math.sin(a), cz + dz), energy=energy,
                color=(1.0, 0.8, 0.62), radius=1.4)


FILL_M = [_fill(KX, KY, ZFC, KEY_M["azimuth_deg"], energy=320.0)]
FILL_O = [_fill(BX, 0.0, ZD, KEY_O["azimuth_deg"], dist=2.2, dz=2.0, energy=360.0)]
# сцена D (облёт битенга снизу, камера с борта −y): сильный мягкий источник со стороны камеры
FILL_D = FILL_O + [dict(loc=(BX - 1.2, -1.7, ZD + 1.5), energy=1100.0, color=(1.0, 0.82, 0.64), radius=1.0)]


def _bez(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t ** 2 * p2[i] for i in range(3))


def base_m(**kw):
    o = dict(hero=True, world=WORLD_M, key=KEY_M, fill=FILL_M, post=POST, exposure=0.1, haze=0.0022)
    o.update(kw)
    return o


def base_o(**kw):
    o = dict(hero=True, world=WORLD_O, key=KEY_O, fill=FILL_O, post=POST, exposure=0.1, haze=0.0026)
    o.update(kw)
    return o


# ── камеры ─────────────────────────────────────────────────────────────────

def cam_A(tl, d):
    """Канат крупно → через фальшборт → нос громады."""
    p = smooth(tl / d) ** 1.3
    loc = _bez((KX + 1.55, KY - 0.45, ZFC + 1.1), (KX + 9.0, KY + 9.0, ZFC + 7.5), (236, 50, 4.0), p)
    tgt = vlerp((KX + 0.6, KY + 0.35, ZFC + 0.75), (160, -4, 11), p)
    return loc, tgt, lerp(50, 34, p), (lerp(1.2, 70, p), lerp(2.8, 8, p))


def cam_B(tl, d):
    """Матрос держит трос: низкий четвертьоблёт."""
    p = smooth(tl / d)
    a0, a1 = math.radians(-60), math.radians(-25)
    a = lerp(a0, a1, p)
    r = 4.2
    loc = (KX - 1.2 + r * math.cos(a), KY - 1.0 + r * math.sin(a), ZFC + 1.25)
    return loc, (KX - 1.4, KY - 0.7, ZFC + 0.9), 35, (4.0, 2.2)


def cam_C(tl, d):
    """Парусник: матрос у битенга, медленный наезд."""
    p = smooth(tl / d)
    loc = vlerp((BX - 6.5, -3.6, ZD + 1.9), (BX - 5.2, -2.9, ZD + 1.7), p)
    return loc, (BX - 1.0, 1.0, ZD + 0.9), 35, (5.5, 2.5)


def cam_D(tl, d):
    """Облёт битенга снизу вверх."""
    p = smooth(tl / d)
    a = lerp(math.radians(-150), math.radians(-40), p)
    r = lerp(3.2, 2.6, p)
    loc = (BX + r * math.cos(a), r * math.sin(a), ZD + lerp(0.7, 2.4, p))
    return loc, (BX, 0, ZD + lerp(0.9, 0.3, p)), 32, (r, 2.8)


def cam_E(tl, d):
    """Нырок сквозь призрачную палубу вдоль столба к степс-бимсу."""
    p = smooth(tl / d)
    loc = vlerp((BX - 2.2, -2.6, ZD + 2.2), (BX - 1.6, -1.9, ZD - 2.4), p)
    tgt = vlerp((BX, 0.4, ZD + 0.6), (BX, 0.6, ZD - 3.0), p)
    return loc, tgt, 28, None


def cam_F(tl, d):
    """Из трюма назад вдоль рёбер — и сквозь призрачный борт наружу."""
    p = smooth(tl / d) ** 0.85
    loc = _bez((BX - 1.6, -1.9, ZD - 2.4), (BX - 6.0, -9.0, ZD - 1.5), (BX - 16.0, -26.0, 6.0), p)
    tgt = vlerp((BX, 0.6, ZD - 3.0), (BX - 4.0, 0.0, ZD - 1.0), p)
    return loc, tgt, lerp(28, 34, p), None


def cam_G(tl, d):
    """Парусник целиком, медленный подъём."""
    p = smooth(tl / d)
    loc = vlerp((BX - 16.0, -26.0, 6.0), (BX - 12.0, -30.0, 9.5), p)
    return loc, (BX - 6.0, 0.0, ZD + 3.0), 34, None


def cam_H(tl, d):
    """Кнехт — «слуга». Геройский ракурс, медленный наезд."""
    p = smooth(tl / d)
    loc = vlerp((KX + 3.3, KY - 2.4, ZFC + 1.35), (KX + 2.6, KY - 1.9, ZFC + 1.15), p)
    return loc, (KX - 0.6, KY - 0.2, ZFC + 0.8), 32, (4.3, 2.0)


def cam_I(tl, d):
    """От рук матроса вдоль троса к тумбам."""
    p = smooth(tl / d)
    loc = vlerp((KX - 4.0, KY - 3.4, ZFC + 1.5), (KX - 1.5, KY - 2.7, ZFC + 1.15), p)
    tgt = vlerp((KX - 2.3, KY - 1.1, ZFC + 1.03), (KX + 0.2, KY, ZFC + 0.6), p)
    return loc, tgt, lerp(40, 45, p), (lerp(2.6, 3.0, p), 2.2)


def cam_J(tl, d):
    """Сверху спиралью над восьмёркой."""
    p = smooth(tl / d)
    a = lerp(math.radians(200), math.radians(320), p)
    r = lerp(1.6, 0.6, p)
    loc = (KX + r * math.cos(a), KY + r * math.sin(a), ZFC + lerp(5.4, 4.4, p))
    return loc, (KX, KY, ZFC + 0.7), 35, (lerp(4.7, 3.8, p), 4.0)


def cam_K(tl, d):
    """Низкий проезд вдоль витков."""
    p = smooth(tl / d)
    loc = vlerp((KX + 2.2, KY - 1.6, ZFC + 0.55), (KX - 1.4, KY - 1.7, ZFC + 0.75), p)
    tgt = vlerp((KX + 0.6, KY, ZFC + 0.45), (KX - 0.6, KY, ZFC + 0.5), p)
    return loc, tgt, 45, (1.9, 2.0)


def cam_L(tl, d):
    """Тумбы с борта, статично, лёгкий наезд."""
    p = smooth(tl / d)
    loc = vlerp((KX + 2.9, KY - 1.1, ZFC + 1.1), (KX + 2.6, KY - 1.0, ZFC + 1.05), p)
    return loc, (KX - 0.1, KY + 0.1, ZFC + 0.6), 40, (3.0, 2.2)


def cam_M(tl, d):
    """Раскрытие: сверху-изнутри, плита уходит за борт."""
    p = smooth(tl / d)
    loc = vlerp((KX - 7.0, KY - 6.2, ZFC + 5.0), (KX - 5.2, KY - 4.6, ZFC + 3.8), p)
    return loc, (KX + 0.3, KY, ZFC - 0.5), 30, None


def cam_N(tl, d):
    """Спуск в проём и проезд вдоль бимса к борту."""
    p = smooth(tl / d)
    loc = _bez((KX - 3.5, KY - 3.2, ZFC + 2.4), (KX - 0.5, KY - 3.4, ZFC - 1.2), (KX + 1.2, KY - 3.0, ZFC - 1.5), p)
    tgt = vlerp((KX, KY, ZFC - 0.6), (KX + 0.9, KY + 2.4, ZFC - 2.0), p)
    return loc, tgt, lerp(30, 24, p), None


def cam_O1(tl, d):
    p = smooth(tl / d)
    loc = vlerp((BX - 4.3, -4.2, ZD + 2.0), (BX - 3.9, -3.9, ZD + 1.8), p)
    return loc, (BX, 0, ZD - 1.8), 28, None


def cam_O2(tl, d):
    p = smooth(tl / d)
    loc = vlerp((205, 44, 6.0), (200, 42, 6.5), p)
    return loc, (150, -2, 9), 40, None


def cam_P(tl, d):
    """Финал: тот же кадр, что в начале, — канат на кнехте, медленный отъезд."""
    p = smooth(tl / d)
    loc = vlerp((KX + 1.55, KY - 0.45, ZFC + 1.1), (KX + 2.0, KY - 0.7, ZFC + 1.2), p)
    return loc, (KX + 0.6, KY + 0.35, ZFC + 0.75), 50, (1.3, 2.8)


# ── настройки сцены по времени ─────────────────────────────────────────────

def pulse(tl, centers, width=0.5):
    v = 0.0
    for c in centers:
        v = max(v, math.exp(-((tl - c) / width) ** 2 * 4))
    return v


SHOTS = [
    dict(name="A", t0=0.00, t1=3.45, ship="modern", cam=cam_A, xfade=0.0,
         opts=lambda tl, d: base_m(figure=True, t=3 + tl)),
    dict(name="B", t0=3.45, t1=5.10, ship="modern", cam=cam_B, xfade=0.7,
         opts=lambda tl, d: base_m(figure=True, ocean=True, t=6.5 + tl)),
    dict(name="C", t0=5.10, t1=7.25, ship="old", cam=cam_C, xfade=0.0,
         opts=lambda tl, d: base_o(figure=True, t=3 + tl)),
    dict(name="D", t0=7.25, t1=11.35, ship="old", cam=cam_D, xfade=0.0,
         opts=lambda tl, d: base_o(figure=True, fill=FILL_D, exposure=0.35, t=5 + tl)),
    dict(name="E", t0=11.35, t1=14.65, ship="old", cam=cam_E, xfade=0.0,
         opts=lambda tl, d: base_o(ghost=smooth(tl / 1.0), path=tl > 2.2, ocean=False, t=9 + tl)),
    dict(name="F", t0=14.65, t1=17.55, ship="old", cam=cam_F, xfade=0.0,
         opts=lambda tl, d: base_o(ghost=1.0, path=True, t=12 + tl)),
    dict(name="G", t0=17.55, t1=20.65, ship="old", cam=cam_G, xfade=0.8,
         opts=lambda tl, d: base_o(ghost=1.0 - smooth(tl / 1.0), path=tl < 0.6, t=15 + tl)),
    dict(name="H", t0=20.65, t1=23.50, ship="modern", cam=cam_H, xfade=0.0,
         opts=lambda tl, d: base_m(figure=True, t=20 + tl)),
    dict(name="I", t0=23.50, t1=26.40, ship="modern", cam=cam_I, xfade=0.0,
         opts=lambda tl, d: base_m(figure=True, t=23 + tl)),
    dict(name="J", t0=26.40, t1=30.85, ship="modern", cam=cam_J, xfade=0.0,
         opts=lambda tl, d: base_m(rope_glow=0.9 * pulse(tl, [1.2], 0.9) + 0.25 * smooth((tl - 1.2) / 1.0), ocean=False, t=26 + tl)),
    dict(name="K", t0=30.85, t1=34.60, ship="modern", cam=cam_K, xfade=0.0,
         opts=lambda tl, d: base_m(rope_glow=0.3 + 0.7 * pulse(tl, [0.35, 1.75, 2.95], 0.45), ocean=False, t=30 + tl)),
    dict(name="L1", t0=34.60, t1=36.80, ship="modern", cam=cam_L, xfade=0.0,
         opts=lambda tl, d: base_m(wraps=0, slide=tl * 1.6, figure=True, t=34 + tl)),
    dict(name="L2", t0=36.80, t1=39.55, ship="modern", cam=cam_L, xfade=0.0,
         opts=lambda tl, d: base_m(wraps=3, slide=0.35 * (1 - smooth(tl / 0.3)), figure=True, t=36 + tl)),
    dict(name="M", t0=39.55, t1=42.85, ship="modern", cam=cam_M, xfade=0.0,
         opts=lambda tl, d: base_m(panel=(PANEL[0] * smooth((tl - 1.2) / 0.8), PANEL[1] * smooth((tl - 1.5) / 1.6)), t=39 + tl)),
    dict(name="N", t0=42.85, t1=46.85, ship="modern", cam=cam_N, xfade=0.0,
         opts=lambda tl, d: base_m(panel=PANEL, path=tl > 1.5, ocean=False, t=42 + tl)),
    dict(name="O1", t0=46.85, t1=48.05, ship="old", cam=cam_O1, xfade=0.0,
         opts=lambda tl, d: base_o(ghost=1.0, path=True, t=46 + tl)),
    dict(name="O2", t0=48.05, t1=48.90, ship="modern", cam=cam_O2, xfade=0.0,
         opts=lambda tl, d: base_m(ghost=1.0, path=True, exposure=-0.5, t=48 + tl)),
    dict(name="P", t0=48.90, t1=51.45, ship="modern", cam=cam_P, xfade=0.0,
         opts=lambda tl, d: base_m(figure=True, t=49 + tl)),
]


def shot_frames(shot, fps):
    """Кадры сцены с учётом наплыва в следующую: сцена тянется на xfade дольше."""
    d = shot["t1"] - shot["t0"] + shot.get("xfade", 0.0)
    return int(round(d * fps))


def plan(fps, chunk):
    """Список задач матрицы: имя сцены + диапазон кадров."""
    jobs = []
    for sh in SHOTS:
        n = shot_frames(sh, fps)
        for a in range(0, n, chunk):
            b = min(n - 1, a + chunk - 1)
            jobs.append("%s:%d-%d" % (sh["name"], a, b))
    return jobs


def by_name(name):
    for sh in SHOTS:
        if sh["name"] == name:
            return sh
    raise KeyError(name)
