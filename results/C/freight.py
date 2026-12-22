"""A six-axle transfer rig, service convoy and suspended freight line."""

import math
import random
import bpy
from kit import Batch, key, linear, empty, light


def _tire(col, p):
    b = Batch()
    for y, width, r, mat in [(0, 1.09, 1.32, 'rubber'), (0, 1.13, 0.92, 'dark'),
                              (0, 1.2, 0.81, 'steel'), (0, 1.26, 0.52, 'dark'),
                              (0, 1.34, 0.38, 'amber')]:
        b.rod((0,y-width/2,0), (0,y+width/2,0), r, p[mat], 32)
    for j in range(32):
        a = j*math.tau/32
        x, z = math.cos(a), math.sin(a)
        for s in (-1, 1):
            b.beam((x*1.34,0,z*1.34), (1.34*x-0.14*z,s*0.53,1.34*z+0.14*x),
                   0.18, 0.15, p['rubber'])
            if j % 3 == 0:
                b.rod((x*0.64,s*0.58,z*0.64), (x*0.64,s*0.68,z*0.64),
                      0.079, p['silver'], 6)
    return b.finish(col, "Crawler tire")


def _body(col, p):
    b = Batch()
    steel, paint, dark, amber = (p[k] for k in ('steel', 'paint', 'dark', 'amber'))
    b.box((0,0,2.23), (20,4.1,1.27), dark)
    b.box((0,0,3.28), (20.8,6.89,0.48), steel)
    b.box((-3.4,0,3.61), (13.4,6.82,0.38), amber)
    # The removable cylindrical heat exchanger is strapped to the rear cradle.
    b.rod((-9.6,0,5.21), (2.9,0,5.21), 1.82, steel, 28)
    for i in range(15):
        x = -9.7+i*0.89
        b.rod((x,0,5.21), (x+0.25,0,5.21), 1.96, dark if i%4 else amber, 24)
        if i%3 == 0:
            b.box((x,0,7.16), (0.5,1.54,0.16), p['snow'])
    b.box((7.3,0,4.26), (6,6.29,1.63), paint)
    b.box((7.1,0,5.87), (5.4,5.98,1.72), p['glass'])
    b.box((7,0,6.83), (5.97,6.58,0.32), dark)
    b.box((6.85,0,7.02), (5.54,6.28,0.16), p['snow'])
    b.box((10.36,0,3.53), (0.67,6.95,0.61), amber)
    for j in range(-4,5):
        b.box((10.35,j*0.38,4.49), (0.23,0.19,0.92), dark)
    for y in (-2.92, 0, 2.92):
        b.box((9.81,y,5.86), (0.22,0.22,1.86), paint)
    for side in (-1,1):
        for x in (4.5, 5.55, 8.6, 9.71):
            b.box((x,side*3,5.91), (0.22,0.29,1.91), paint)
        b.box((7.17,side*3.16,4.32), (3.07,0.16,1.25), amber)
        b.box((6.18,side*3.29,4.68), (0.48,0.1,0.13), dark)
        b.box((10.48,side*2.37,4.4), (0.23,1.01,0.42), p['lamp'])
        b.rod((9.72,side*3.02,6.44), (9.31,side*3.83,6.24), 0.062, steel)
        b.box((9.31,side*3.83,5.94), (0.21,0.47,0.84), dark)
        for z in (3.36,3.95,4.54,5.13):
            b.box((4.34,side*3.42,z), (0.93,0.37,0.096), steel)
        for x in (3.87,4.81):
            b.rod((x,side*3.51,3.25), (x,side*3.51,5.94), 0.055, amber)
        for k in range(4):
            y, z = side*(2.15+0.11*k), 4.26+k*0.54
            b.rod((-9.8,y,z), (2.98,y,z), 0.219, p['rust'] if k==2 else steel)
        for x in (-9.65,-7.2,-3.5,0,2.85):
            b.box((x,side*2.82,5.2), (0.31,0.37,3.23), dark)
            b.beam((x,side*2.79,6.59), (x,side*1.49,7.28), 0.26,0.29,amber)
            b.rod((x,side*3.27,3.68),(x,side*3.27,4.86),0.047,amber)
            b.box((x,side*3.46,3.31), (0.47,0.1,0.12), p['lamp'])
        for z in (4.17,4.82):
            b.rod((-9.85,side*3.27,z),(2.85,side*3.27,z),0.054,amber)
        b.rod((5,side*2.43,7.09),(5,side*2.43,7.4),0.2,p['red'])
        b.box((-10.4,side*2.85,3.22), (0.15,0.54,0.19), p['red'])
    for x in AXLES:
        b.rod((x,-2.84,1.42), (x,2.84,1.42), 0.43, dark)
        for s in (-1,1):
            b.rod((x,2*s,1.43), (x+1.1,2*s,2.9), 0.21, steel)
    return b.finish(col, "Heat exchanger carrier")


AXLES = (-8.44, -5.41, -2.38, 1.33, 5.13, 8.29)


def build(col, p):
    rng = random.Random(903)
    b = Batch()
    b.box((0,-330,0.005), (2350,36,0.29), p['snow'])
    for y in (-330,-317):
        for s in (-1,1):
            b.box((0,y+s*2.88,0.143), (2300,1.66,0.03), p['ice'])
            for j in range(-290,290):
                b.box((j*0.55,y+s*2.88,0.164), (0.21,1.28,0.017),
                      p['concrete'] if rng.random()<0.51 else p['snow'], s*0.25)
    for _ in range(215):
        x = rng.uniform(-220,220)
        y = rng.choice([-347,-341,-323,-311])+rng.uniform(-1.4,1.4)
        b.ball((x,y,0.10), (rng.uniform(1,5),rng.uniform(0.4,1.6),rng.uniform(0.17,0.61)),
               p['snow'], 9)
    b.box((0,-251,9), (3700,9,1.6), p['dark'])
    for y in (-253, -249):
        b.box((0,y,10.05), (3700,0.45,0.5), p['silver'])
    for x in range(-1800,1800,45):
        b.box((x,-251,4.13), (3.6,6,8.3), p['concrete'])
        for d in (-1,1):
            b.beam((x,-251,2), (x+9*d,-251,8.2), 3.31,1.4,p['steel'])
        b.box((x,-255.6,9), (1.36,0.33,0.36), p['lamp'])
    b.finish(col, "Convoy way and raised track")
    cars = Batch()
    for i in range(9):
        x = 21*i
        cars.box((x,0,0.55), (20.72,5.3,1.12), p['dark'])
        cars.box((x,0,3.11), (19.62,5.1,4.08), p['paint'])
        cars.box((x,0,3.47), (19.75,5.22,1.12), p['glass'])
        cars.box((x,0,5.24), (19.12,4.99,0.31), p['snow'])
        for dx in range(-9,10,3):
            cars.box((x+dx,0,3.11), (0.29,5.28,4.11), p['amber'])
    train = cars.finish(col, "Ice express")
    key(train,'location',1,(-73,-251,10.3))
    key(train,'location',288,(-660,-251,10.3))
    linear(train)
    tire, body = _tire(col,p), _body(col,p)
    speed = 88/43
    for i, (lag,y) in enumerate([(0,-330), (35,-330), (72,-330), (21,-317), (56,-317)]):
        rig = empty(col, "Cargo train")
        for f in (1,288):
            key(rig, 'location', f, (-54-lag+speed*(f-1), y, 0.15))
        linear(rig)
        carrier = body if i==0 else bpy.data.objects.new("Carrier", body.data)
        if i:
            col.objects.link(carrier)
        carrier.parent = rig
        for x in AXLES:
            for s in (-1,1):
                wheel = tire if i==0 and x==AXLES[0] and s==-1 else bpy.data.objects.new("Tread",tire.data)
                if wheel != tire:
                    col.objects.link(wheel)
                wheel.parent = rig
                wheel.location = (x, s*2.85, 1.42)
                for f in (1,288):
                    key(wheel, 'rotation_euler', f, (0, (f-1)*speed/1.42, 0))
                linear(wheel)
        if i == 0:
            headlight = light(col, "Road lighting", 'POINT', (11,0,3.6), (1.0,0.78,0.52), 480)
            headlight.parent = rig
            headlight.data.shadow_soft_size = 1.54
