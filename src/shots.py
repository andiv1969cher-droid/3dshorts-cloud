"""Кадры и движения камеры. Мировые координаты: ватерлиния z=0.
Кнехт — на правом борту (+y); камера держится этой же стороны и над фальшбортом."""
import math

import ship_modern as SM
import ship_old as SO
from common import smooth, vlerp, lerp

ZFC = SM.top_z(SM.KN_S) - SM.DRAFT          # палуба бака у кнехта, мир
KX, KY = SM.KN_X, SM.KN_Y
ZD = SO.deck_z(SO.BX_S) - SO.DRAFT          # палуба парусника у битенга, мир
BX = SO.BX
PANEL = (0.5, 5.8)                          # плита: чуть вверх и за борт, как ящик

STILLS = {
    "S1": dict(ship="modern", cam=((238, 52, 3.5), (160, -4, 11), 34), dof=None,
               opts=dict(ocean=True), note="экстерьер: нос сухогруза в дымке"),
    "S2": dict(ship="modern", cam=((KX + 3.2, KY - 3.3, ZFC + 1.45), (KX, KY, ZFC + 0.75), 40), dof=(4.6, 2.8),
               opts=dict(figure=True), note="кнехт крупно, восьмёрка, матрос"),
    "S3": dict(ship="modern", cam=((KX + 0.3, KY - 0.3, ZFC + 4.9), (KX, KY, ZFC + 0.7), 35), dof=(4.2, 4.0),
               opts=dict(rope_glow=1.0), note="сверху: восьмёрка подсвечена"),
    "S4": dict(ship="modern", cam=((KX - 6.2, KY - 5.2, ZFC + 4.6), (KX + 0.3, KY, ZFC - 0.6), 30), dof=None,
               opts=dict(panel=PANEL), note="разрез: плита палубы снята"),
    "S5": dict(ship="modern", cam=((KX + 1.2, KY - 3.6, ZFC - 1.4), (KX + 0.9, KY + 2.0, ZFC - 2.0), 24), dof=None,
               opts=dict(panel=PANEL, ocean=False), note="под палубой: бимсы, кницы, борт"),
    "S6": dict(ship="modern", cam=((205, 44, 6.0), (150, -2, 9), 40), dof=None,
               opts=dict(ghost=1.0, path=True, exposure=-0.7), note="призрачный корпус, путь нагрузки"),
    # геройский кадр-образец: потолок конвейера
    "H2": dict(ship="modern", cam=((KX + 3.0, KY - 2.2, ZFC + 1.3), (KX - 0.6, KY - 0.2, ZFC + 0.8), 32), dof=(4.3, 2.0),
               opts=dict(figure=True, hero=True, exposure=-0.15,
                         world=dict(sun_elev=4.0, sun_rot=205, sun_int=0.12, dust=6.0, sun_disc=False),
                         key=dict(azimuth_deg=150.0, elevation_deg=7.0, strength=4.5, color=(1.0, 0.72, 0.45)),
                         post=dict(glare=0.4, vignette=0.5, grain=0.07, warm=0.05),
                         haze=0.0035),
               note="образец: контровой золотой свет, износ, оснастка, пост"),
    "S7": dict(ship="old", cam=((BX - 8.8, -3.4, ZD + 2.1), (BX, 0.3, ZD + 1.0), 30), dof=(9.5, 5.6),
               opts=dict(), note="парусник: битенг и канат на палубе"),
    "S8": dict(ship="old", cam=((BX - 4.3, -4.2, ZD + 2.0), (BX, 0, ZD - 1.8), 28), dof=None,
               opts=dict(ghost=1.0, path=True), note="призрачная палуба: столб уходит к набору"),
}


def _bezier(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * p0[i] + 2 * (1 - t) * t * p1[i] + t ** 2 * p2[i] for i in range(3))


def m1(t):
    """0–4 с: от каната у кнехта — отъезд вверх, через фальшборт и назад до вида на нос."""
    p = smooth(t / 4.0) ** 1.3
    start = (KX + 1.55, KY - 0.45, ZFC + 1.1)
    over = (KX + 9.0, KY + 9.0, ZFC + 7.5)      # над фальшбортом, снаружи
    end = (236, 50, 4.0)
    loc = _bezier(start, over, end, p)
    tgt = vlerp((KX + 0.6, KY + 0.35, ZFC + 0.75), (160, -4, 11), p)
    focal = lerp(50, 34, p)
    dof = (lerp(1.2, 70, p), lerp(2.8, 8, p))
    return dict(cam=(loc, tgt, focal), dof=dof, opts=dict(figure=True, t=3.0 + t))


def m2(t):
    """0–3 с: плита палубы поднимается и уходит за борт, камера подходит."""
    dz = PANEL[0] * smooth(t / 0.8)
    dy = PANEL[1] * smooth((t - 0.3) / 2.4)
    p = smooth(t / 3.0)
    loc = vlerp((KX - 7.0, KY - 6.2, ZFC + 5.0), (KX - 5.2, KY - 4.6, ZFC + 3.8), p)
    tgt = (KX + 0.3, KY, ZFC - 0.5)
    return dict(cam=(loc, tgt, 30), dof=None, opts=dict(panel=(dz, dy), t=3.0 + t))


MOTION = {
    "M1": dict(ship="modern", fps=12, seconds=4.0, fn=m1),
    "M2": dict(ship="modern", fps=12, seconds=3.0, fn=m2),
}
