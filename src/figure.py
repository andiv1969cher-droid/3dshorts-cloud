"""Человек-силуэт из метаболов: тёмная штормовка, руки вперёд — держит канат."""
import math

import bpy
from mathutils import Vector

from common import link


def mannequin(name, loc, yaw_deg, mat, hands_fwd=0.72):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = 0.12
    mb.render_resolution = 0.025
    mb.threshold = 0.6

    def ball(pos, r):
        e = mb.elements.new()
        e.type = "BALL"
        e.co = pos
        e.radius = r
        return e

    def ellipsoid(pos, r, size):
        e = mb.elements.new()
        e.type = "ELLIPSOID"
        e.co = pos
        e.radius = r
        e.size_x, e.size_y, e.size_z = size
        return e

    def capsule(p, q, r):
        p, q = Vector(p), Vector(q)
        d = q - p
        e = mb.elements.new()
        e.type = "CAPSULE"
        e.co = (p + q) / 2
        e.radius = r
        e.size_x = max(0.01, d.length / 2 - r * 0.6)
        e.rotation = Vector((1, 0, 0)).rotation_difference(d.normalized())
        return e

    # голова в капюшоне
    ball((0.03, 0, 1.63), 0.15)
    ball((-0.04, 0, 1.60), 0.16)
    # корпус и таз
    ellipsoid((0, 0, 1.22), 0.34, (0.17, 0.25, 0.36))
    ellipsoid((0, 0, 0.93), 0.28, (0.16, 0.22, 0.17))
    # ноги, чуть расставлены, левая вперёд
    capsule((0.0, 0.12, 0.9), (0.12, 0.16, 0.08), 0.1)
    capsule((0.0, -0.12, 0.9), (-0.1, -0.17, 0.08), 0.1)
    ball((0.2, 0.17, 0.06), 0.11)
    ball((-0.02, -0.19, 0.06), 0.11)
    # руки к канату
    hand_l = (hands_fwd, 0.1, 1.05)
    hand_r = (hands_fwd - 0.12, -0.12, 1.0)
    capsule((0.02, 0.26, 1.46), hand_l, 0.085)
    capsule((0.02, -0.26, 1.46), hand_r, 0.085)
    ball(hand_l, 0.085)
    ball(hand_r, 0.085)

    mb.materials.append(mat)
    ob = bpy.data.objects.new(name, mb)
    link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(yaw_deg))
    return ob
