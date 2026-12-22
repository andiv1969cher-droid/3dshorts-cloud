"""Человек-силуэт в тёмной штормовке из простых тел: руки вперёд — держит канат.
Локальная система: смотрит в +x, z вверх; всё подвешено к пустышке."""
import math

from mathutils import Vector

from common import box, cylinder, ellipsoid, empty


def mannequin(name, loc, yaw_deg, mat, hands_fwd=0.68):
    root = empty(name, loc)
    root.rotation_euler = (0, 0, math.radians(yaw_deg))

    def limb(nm, p, q, r):
        p, q = Vector(p), Vector(q)
        d = q - p
        ob = cylinder(nm, (p + q) / 2, r, d.length, mat, n=20, parent=root)
        ob.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
        return ob

    def joint(nm, p, r):
        return ellipsoid(nm, p, (r, r, r), mat, parent=root, n=20, m=12)

    # голова и капюшон
    ellipsoid(name + "Head", (0.03, 0, 1.62), (0.11, 0.12, 0.14), mat, parent=root)
    ellipsoid(name + "Hood", (-0.04, 0, 1.60), (0.15, 0.16, 0.17), mat, parent=root)
    limb(name + "Neck", (0.0, 0, 1.44), (0.02, 0, 1.56), 0.065)
    # корпус: грудь и таз
    torso = cylinder(name + "Torso", (0, 0, 1.2), 0.2, 0.52, mat, n=28, parent=root, r_top=0.23)
    torso.scale = (0.72, 1.0, 1.0)
    ellipsoid(name + "Shoulders", (0, 0, 1.44), (0.17, 0.27, 0.1), mat, parent=root)
    ellipsoid(name + "Hips", (0, 0, 0.93), (0.16, 0.21, 0.14), mat, parent=root)
    # ноги
    for side in (1, -1):
        hip = (0.0, side * 0.11, 0.9)
        knee = (0.06 * side, side * 0.125, 0.5)
        ankle = (0.1 * side, side * 0.135, 0.09)
        limb(name + "Thigh%+d" % side, hip, knee, 0.095)
        joint(name + "Knee%+d" % side, knee, 0.095)
        limb(name + "Shin%+d" % side, knee, ankle, 0.08)
        box(name + "Boot%+d" % side, (ankle[0] + 0.07, ankle[1], 0.06), (0.3, 0.13, 0.12), mat, parent=root)
    # руки к канату
    for side in (1, -1):
        sh = (0.0, side * 0.26, 1.42)
        el = (0.3, side * 0.23, 1.2)
        hand = (hands_fwd - (0.0 if side > 0 else 0.1), side * 0.1, 1.05 - (0.0 if side > 0 else 0.04))
        joint(name + "Shoulder%+d" % side, sh, 0.085)
        limb(name + "UpperArm%+d" % side, sh, el, 0.07)
        joint(name + "Elbow%+d" % side, el, 0.07)
        limb(name + "Forearm%+d" % side, el, hand, 0.06)
        ellipsoid(name + "Hand%+d" % side, hand, (0.08, 0.05, 0.09), mat, parent=root, n=20, m=12)
    return root
