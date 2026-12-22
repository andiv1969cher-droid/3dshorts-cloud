"""Кадры и движения камеры. Мировые координаты: ватерлиния z=0."""
import math

import ship_modern as SM
import ship_old as SO
from common import smooth, vlerp, lerp

ZFC = SM.top_z(SM.KN_S) - SM.DRAFT          # палуба бака у кнехта, мир
KX, KY = SM.KN_X, SM.KN_Y
ZD = SO.deck_z(SO.BX_S) - SO.DRAFT          # палуба парусника у битенга, мир
BX = SO.BX

STILLS = {
    "S1": dict(ship="modern", cam=((214, -58, 3.0), (150, 3, 12), 32), dof=None,
               opts=dict(ocean=True), note="экстерьер: нос сухогруза в дымке"),
    "S2": dict(ship="modern", cam=((KX + 3.2, KY - 3.3, ZFC + 1.45), (KX, KY, ZFC + 0.75), 40), dof=(4.6, 2.8),
               opts=dict(figure=True), note="кнехт крупно, восьмёрка, матрос"),
    "S3": dict(ship="modern", cam=((KX + 0.3, KY - 0.3, ZFC + 4.9), (KX, KY, ZFC + 0.7), 35), dof=(4.2, 4.0),
               opts=dict(rope_glow=1.0), note="сверху: восьмёрка подсвечена"),
    "S4": dict(ship="modern", cam=((KX - 5.8, KY - 5.7, ZFC + 4.1), (KX, KY - 0.2, ZFC - 0.5), 30), dof=None,
               opts=dict(panel=(2.2, -3.5)), note="разрез: плита палубы снята"),
    "S5": dict(ship="modern", cam=((KX + 1.2, KY - 3.6, ZFC - 1.4), (KX + 0.9, KY + 2.0, ZFC - 2.0), 24), dof=None,
               opts=dict(panel=(2.2, -3.5), ocean=False), note="под палубой: бимсы, кницы, борт"),
    "S6": dict(ship="modern", cam=((206, -42, 5.5), (164, 4, 9), 45), dof=None,
               opts=dict(ghost=1.0, path=True), note="призрачный корпус, путь нагрузки"),
    "S7": dict(ship="old", cam=((BX - 11.3, -3.8, ZD + 2.3), (BX, 0.2, ZD + 1.0), 28), dof=(12.0, 5.6),
               opts=dict(), note="парусник: битенг и канат на палубе"),
    "S8": dict(ship="old", cam=((BX - 4.3, -4.2, ZD + 2.0), (BX, 0, ZD - 1.8), 28), dof=None,
               opts=dict(ghost=1.0, path=True), note="призрачная палуба: столб уходит к набору"),
}


def m1(t):
    """0–4 с: от каната у кнехта — отъезд назад и вбок до вида на нос громады."""
    p = smooth(t / 4.0)
    p = p ** 1.35
    loc = vlerp((KX + 1.55, KY - 0.45, ZFC + 1.1), (212, -50, 4.0), p)
    tgt = vlerp((KX + 0.6, KY + 0.35, ZFC + 0.75), (158, 2, 11), p)
    focal = lerp(50, 32, p)
    dof = (lerp(1.2, 60, p), lerp(2.8, 8, p))
    return dict(cam=(loc, tgt, focal), dof=dof, opts=dict(figure=True, t=3.0 + t))


def m2(t):
    """0–3 с: плита палубы поднимается и уходит в сторону, камера обходит."""
    dz = 2.2 * smooth(t / 1.5)
    dy = -3.5 * smooth((t - 1.0) / 1.8)
    p = smooth(t / 3.0)
    loc = vlerp((KX - 6.3, KY - 6.6, ZFC + 4.4), (KX - 4.3, KY - 3.6, ZFC + 2.9), p)
    tgt = (KX, KY - 0.2, ZFC - 0.3)
    return dict(cam=(loc, tgt, 30), dof=None, opts=dict(panel=(dz, dy), t=3.0 + t))


MOTION = {
    "M1": dict(ship="modern", fps=12, seconds=4.0, fn=m1),
    "M2": dict(ship="modern", fps=12, seconds=3.0, fn=m2),
}
