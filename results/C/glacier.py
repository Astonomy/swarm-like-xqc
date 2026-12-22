"""Glacial basin. The fault occupies a separate strip of moving solid ice."""

import math
import random
from kit import Batch, key


def _height(x, y):
    d = math.hypot(x, y-900)
    m = min(1, max(0, (d-1920)/1390))
    m = m*m*(3-2*m)
    wave = math.sin(0.0021*x + math.sin(0.006*y)) + math.cos(0.0036*y - 0.0013*x)
    ridge = 0
    for freq, amp in ((0.004, 440), (0.010, 214), (0.021, 101), (0.043, 48), (0.09, 20)):
        v = math.sin(freq*x + wave) * math.cos(freq*y*0.79) + 0.5*math.sin(freq*(x+y))
        ridge += amp*(1-abs(v))
    return m*max(8, 235 + 192*wave + ridge)


def _basin(col, p, rng):
    # Tight sampling at the mountain rim. The industrial shelf is level.
    def axis(lo, hi):
        return sorted(set([*range(-18000, -6000, 300), *range(-6000, 6001, 35),
                           *range(6300, 18001, 300), lo, hi]))
    xs, ys = axis(-45, 145), axis(-420, -120)
    verts, faces = [], [[], [], []]
    nx = len(xs)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            dx, dy = (rng.uniform(-13, 13) for _ in range(2)) if math.hypot(x, y-900)>1900 else (0, 0)
            h = _height(x+dx, y+dy)
            verts.append((x+dx, y+dy, h))
            if not i or not j or (-45 < x <= 145 and -420 < y <= -120):
                continue
            if x > 7500 and abs(y) < 510:
                continue
            k = j*nx+i
            for tri in ((k-nx-1, k-nx, k), (k-nx-1, k, k-1)):
                z = [verts[t][2] for t in tri]
                rise = max(z)-min(z)
                # Both halves of a ridge follow the same wind-scoured rock band.
                group = 1 if h > 390 + 125*math.sin(x*0.007+y*0.003) and rise > 29 else 0
                if 3 < rise < 9 and h < 80:
                    group = 2
                faces[group].append(tri)
    terrain = Batch()
    for tris, material in zip(faces, ('snow', 'rock', 'ice')):
        ids = {v for face in tris for v in face}
        remap = {v: i for i, v in enumerate(ids)}
        terrain.mesh([verts[i] for i in ids], [tuple(remap[v] for v in f) for f in tris], p[material])
    rim = terrain.finish(col, "Serrated polar divide")
    for polygon in rim.data.polygons:
        polygon.use_smooth = True
    drifts = Batch()
    for _ in range(930):
        x, y = rng.uniform(-2590, 2590), rng.uniform(-1200, 3100)
        if -366 < y < -220 or (abs(x)<180 and y<0):
            continue
        if abs(x)<1800 and -210 < y < 2650:
            continue
        r = rng.uniform(5, 83)
        z = _height(x, y)
        drifts.ball((x, y, z-r*0.14), (r*1.7, r*0.55, r*0.29), p['snow'], 10)
        if r > 41:
            drifts.ball((x+r*0.4, y-r*0.3, z), (r*0.4, r*0.29, r*0.18), p['rock'], 7)
    drifts.finish(col, "Windward ridges")


def _fault(col, p, rng):
    base = Batch()
    base.box((50, -270, -6.3), (190, 300, 1), p['dark'])
    base.finish(col, "Bedrock in fault")
    track = [(i*2.75+rng.uniform(-5.5, 5.5), -120-10*i) for i in range(31)]
    for i in range(30):
        x, y = track[i]
        xx, yy = track[i+1]
        f = 171 + i*0.84
        for s, edge in ((-1, -45), (1, 145)):
            b = Batch()
            local = [(x, y), (xx, yy), (edge, yy), (edge, y)]
            if s < 0:
                local.reverse()
            points = [(a, c, z) for z in (-6, -0.01) for a,c in local]
            b.mesh(points, [(0,3,2,1), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], p['ice'])
            b.mesh(points[4:], [(0,1,2,3)], p['snow'])
            slab = b.finish(col, "Fault flank")
            travel = rng.uniform(3.1, 5.2)
            for dt, gap, z in [(0,0,0), (4,0.7,1.35), (8,1,-0.24), (13,1,0.08)]:
                key(slab, 'location', f+dt, (s*travel*gap, 0, z*travel*0.26))
        # Dislodged blocks rotate about their own centroid, falling under gravity.
        for j in range(3):
            s = (-1)**(i+j)
            size = rng.uniform(0.7, 3.0)
            chunk = Batch()
            chunk.ball((0,0,0), (size*1.63, size, size*0.91), p['ice'], 6)
            chunk.ball((0,0,0.5*size), (size*1.23, size*0.85, size*0.52), p['snow'], 7)
            block = chunk.finish(col, "Calving fragments")
            speed = rng.uniform(6, 14)
            for k in range(9):
                t = k/8
                seconds = 2*speed*t/9.81
                z = -size*1.2 + t*size*1.55 + speed*seconds - 4.905*seconds**2
                key(block, 'location', f+24*seconds, (x+s*(4+t*14), y-3*j, z))
                key(block, 'rotation_euler', f+24*seconds, (t*2.3, t*s*3.6, i+j+t))


def build(col, p):
    rng = random.Random(381)
    _basin(col, p, rng)
    _fault(col, p, rng)
