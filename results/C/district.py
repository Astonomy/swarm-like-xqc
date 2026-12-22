"""Foundries, service viaducts and the lifter squadron."""

import math
import random
import bpy
from citadel import SATELLITE_AXES
from kit import Batch, key, linear


def _lifter(col, p):
    b = Batch()
    b.beam((-11, 0, 0), (10, 0, 0), 3.8, 3.3, p['dark'])
    b.rod((-10, 0, 0), (7, 0, 0), 2.8, p['paint'], n=8, r2=2.2)
    b.rod((7, 0, 0), (12, 0, -0.5), 2.2, p['glass'], n=8, r2=1.1)
    for sign in (-1, 1):
        b.beam((-7, sign*1.6, 0), (-12, sign*2.7, 4.6), 0.6, 2, p['amber'])
        b.beam((-12, sign*2.7, 4.6), (-15, sign*2.7, 4.6), 0.55, 1.8, p['dark'])
        b.rod((-10, sign*1.8, -1), (-2, sign*1.8, -1), 0.81, p['steel'])
        for x in (-7, 5):
            y = sign*7.7
            b.beam((x+1, 0, 1), (x, y, 0), 2.65, 0.82, p['paint'])
            b.ring((x, y, 0), 2.3, 3.1, 2.6, p['dark'], 24)
            b.ring((x, y, 0.42), 3.05, 3.17, 0.51, p['amber'], 24)
            b.ring((x, y, -1.32), 1.99, 2.47, 0.12, p['blue'], 24)
            b.rod((x, y, -1.2), (x, y, 1.4), 0.72, p['silver'])
            for blade in range(10):
                a = blade*math.tau/10
                b.box((x+1.5*math.cos(a), y+1.5*math.sin(a), 0.2),
                      (1.69, 0.48, 0.08), p['steel'], a)
            b.ball((x, y+sign*3.1, 0), (0.25, 0.23, 0.21), p['red'])
    b.box((0, 0, -2.44), (8.3, 3.2, 1.63), p['amber'])
    for x in range(-4, 5, 2):
        b.box((x, 0, -2.44), (0.28, 3.31, 1.87), p['steel'])
    proto = b.finish(col, "Lift escort")
    for i, (x, y, z) in enumerate([(172, -155, 232), (130, -132, 249), (100, -102, 241),
                                   (163, -67, 270), (-172, -170, 140), (-206, -138, 155),
                                   (-243, -115, 145)]):
        wing = proto if not i else bpy.data.objects.new("Lift escort", proto.data)
        if i:
            col.objects.link(wing)
        f = 65 if i < 4 else 190
        for dt in (-190, -25, 0, 25, 235):
            key(wing, 'location', f+dt, (x+dt*1.33, y-dt*0.19, z+dt*0.095))
            key(wing, 'rotation_euler', f+dt, (0.19*math.sin(dt*0.06+i), -0.07, -0.14))
        linear(wing)


def build(col, p):
    rng = random.Random(72)
    steel, dark, snow, lamp = (p[k] for k in ('steel', 'dark', 'snow', 'lamp'))
    sites = [(0, 0), *SATELLITE_AXES]
    b = Batch()
    for x0, y0 in sites:
        # Incoming services cross bare ice between dense islands of industry.
        for side in (-1, 1):
            for y in (-85, 5, 95, 185):
                if rng.random() < 0.22:
                    continue
                for d in (184, 269, 354):
                    x = x0+side*d
                    cy = y0+y
                    if abs(abs(x)-152) < 44 or min(math.hypot(x-a, cy-c) for a,c in sites) < 169:
                        continue
                    h = rng.uniform(12, 49)
                    w = rng.uniform(36, 61)
                    b.box((x, cy, 1), (75, 79, 2), p['concrete'])
                    if rng.random() < 0.27:
                        for k in (-19, 19):
                            b.rod((x, cy+k, 2), (x, cy+k, h), 15, steel, 24)
                            b.ring((x, cy+k, h-4), 14.5, 15.6, 2.6, p['rust'], 24)
                            b.rod((x, cy+k, h), (x, cy+k, h+4), 15, snow, 24, 4)
                        continue
                    b.box((x, cy, h/2+1), (w, 67, h), rng.choice([p['paint'], steel, p['concrete']]))
                    b.box((x, cy, h+1), (w+2, 69, 1.6), snow)
                    for j in range(-26, 30, 8):
                        b.box((x, cy+j, h+2.6), (w*0.74, 3, 2), dark)
                        b.box((x, cy+j, h+3.7), (w*0.74, 2.7, 0.37), snow)
                        b.box((x, cy+j, h/2+1), (w+1.15, 0.86, h), steel)
                    for floor in range(7, int(h), 7):
                        b.box((x, cy-33.8, floor), (w-2, 1, 3.3), dark)
                        for dx in range(-14, 17, 6):
                            b.box((x+dx, cy-34.4, floor), (4.8, 0.4, 1.4),
                                  lamp if rng.random() < 0.18 else p['glass'])
                    for k in (0, 7):
                        pos = (x+w/2+3, cy+13+k)
                        b.rod((*pos, 2), (*pos, h+16), 2.4, dark)
                        b.rod((*pos, h+11), (*pos, h+14), 2.6, p['amber'])
                        b.ball((*pos, h+16), (0.63, 0.63, 0.69), p['red'], 8)
        for y in (-141, 138):
            b.box((x0, y0+y, 8), (843, 11, 1.6), dark)
            for dy in (-3, 3):
                b.box((x0, y0+y+dy, 9.2), (843, 0.8, 1.0), p['silver'])
            for dx in range(-420, 421, 35):
                b.box((x0+dx, y0+y, 4), (3.4, 8.5, 8), p['concrete'])
                b.box((x0+dx, y0+y-5.6, 8.8), (1.6, 0.65, 0.66), lamp)
    for x in (-152, 152):
        b.box((x, 1085, 8), (11, 2672, 1.5), steel)
        for dx in (-3, 3):
            b.box((x+dx, 1085, 9.2), (0.8, 2672, 0.91), p['silver'])
        for y in range(-245, 2415, 38):
            b.box((x, y, 4), (8, 3.4, 8), p['concrete'])
    b.finish(col, "Colony | refinery terraces")
    _lifter(col, p)
