"""Induction vault, behind the cut to a camera inside the foundation."""

import math
from kit import Batch, empty, key, light, surface


def _pulse(index, start):
    mat = surface("Induction %02d" % index, (0.28, 0.81, 1.0), 0.23, 0.31, 1)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for dt, value in [(-3, 0.06), (0, 8), (4, 3), (12, 1.2)]:
        key(bsdf.inputs['Emission Strength'], 'default_value', start + dt, value)
    return mat


def build(col, p):
    hall = empty(col, "Vault datum")
    hall.location = (8000, 0, 0)
    steel, dark, ivory = p['steel'], p['dark'], p['paint']
    copper, amber, silver = p['rust'], p['amber'], p['silver']
    b = Batch()
    b.box((0, 0, -0.5), (70, 74, 1), dark)
    b.box((0, 0, 28), (70, 74, 2), dark)
    for side in [-1, 1]:
        b.box((side*34, 0, 13.5), (2, 74, 27), steel)
        b.box((0, side*36, 13.5), (70, 2, 27), dark)
        for z in (4, 12, 20):
            b.box((side*18, 0, z), (6, 65, 0.42), steel)
            for h in (0.66, 1.2):
                b.rod((side*15, -32, z+h), (side*15, 32, z+h), 0.055, amber)
            for y in range(-32, 33, 2):
                b.box((side*15, y, z+0.63), (0.08, 0.08, 1.3), silver)
                b.box((side*15, y, z-0.22), (0.25, 1.1, 0.09), p['lamp'])
        for y in range(-28, 30, 6):
            b.box((side*20, y, 13), (1.8, 1.3, 26), ivory)
            for z in (1, 9, 17):
                b.beam((side*19, y, z), (side*19, y+6, z+8), 0.43, 0.47, dark)
        for x in range(3, 30, 4):
            b.rod((side*x, 21, 0), (side*x, 21, 27), 1.68, steel, n=24)
            for z in range(2, 26, 4):
                b.ring((side*x, 21, z), 1.62, 1.87, 0.55, dark, n=24)
                b.box((side*x, 19.2, z), (0.9, 0.14, 0.15), p['lamp'])
    # Separate bus bars close to the floor draw the eye in from both sides.
    for i in range(12):
        pulse = _pulse(i, 94 + 1.9*i)
        for s in (-1, 1):
            x = s*(27-i*1.88)
            for y in (-2, -1, 0, 1, 2):
                b.rod((x-s*0.94, y, 1.6), (x+s*0.94, y, 1.6), 0.41, copper)
                b.rod((x-s*0.16, y, 1.6), (x+s*0.16, y, 1.6), 0.48, pulse)
            b.box((x, 0, 0.8), (0.48, 5.7, 1.22), steel)
    for z in (1, 3, 17.8, 20.1, 22.4, 24.7, 27):
        b.ring((0, 0, z), 2.45, 6.8, 1.45, dark)
        b.ring((0, 0, z+0.48), 6.72, 6.91, 0.18, silver)
        for i in range(32):
            a = math.tau*i/32
            b.box((6.85*math.cos(a), 6.85*math.sin(a), z), (0.35, 0.69, 0.67), ivory, a)
    for i in range(15):
        z = 4.1+0.89*i
        b.ring((0, 0, z), 1.84, 3.66, 0.82, silver)
        b.ring((0, 0, z), 3.59, 3.79, 0.31, _pulse(12+i, 116+i))
    b.finish(col, "Induction vault | containment", hall)

    rotor = Batch()
    for i in range(24):
        a = math.tau*i/24
        x, y = math.cos(a), math.sin(a)
        rotor.box((4.08*x, 4.08*y, 10.3), (0.46, 0.53, 13.1), dark, a)
        for z in (5, 8, 12, 15):
            rotor.box((4.34*x, 4.34*y, z), (0.15, 0.41, 1.9), copper, a)
            rotor.box((4.43*x, 4.43*y, z+0.72), (0.06, 0.23, 0.16), p['lamp'], a)
    shaft = rotor.finish(col, "Induction vault | flywheel", hall)
    for f, a in [(90, 0), (104, 0.24), (117, 1.42), (131, 5.2)]:
        key(shaft, "rotation_euler", f, (0, 0, a))

    # Leave a service bay on the south side for the camera to see the rotor.
    for i in (0, 1, 2, 3, 4, 7):
        a = (i + 0.5)*math.tau/8
        station = empty(col, "Radial piston", hall)
        station.rotation_euler.z = a
        case, jaw = Batch(), Batch()
        case.box((10.7, 0, 10.3), (1.4, 1.55, 20.6), steel)
        jaw.box((0, 0, 10.4), (1.2, 1.22, 10.8), ivory)
        for z in (6, 7, 13.8, 14.8):
            case.rod((8.7, 0, z), (12.1, 0, z), 0.4, dark)
            jaw.rod((0.6, 0, z), (4.8, 0, z), 0.26, silver)
            jaw.box((0, 0, z), (1.45, 1.48, 0.43), amber)
        for z in range(8, 14):
            jaw.box((0, 0, z), (1.35, 1.24, 0.34), dark)
        case.finish(col, "Hydraulic case", station)
        shoe = jaw.finish(col, "Field shoe", station)
        key(shoe, 'location', 94+i, (7.8, 0, 0))
        key(shoe, 'location', 111+i, (5.2, 0, 0))
    for x, y, z, color, watts in [
        (-8, -10, 18, (1, 0.59, 0.32), 2700), (10, -8, 16, (0.51, 0.8, 1), 2200),
        (0, 14, 17, (0.48, 0.74, 1), 4900), (0, -8, 4, (0.28, 0.77, 1), 1900)
    ]:
        lamp = light(col, "Vault spill", 'POINT', (x, y, z), color, watts)
        lamp.parent = hall
        lamp.data.shadow_soft_size = 2.8
        if z == 4:
            key(lamp.data, 'energy', 110, 70)
            key(lamp.data, 'energy', 123, watts)
