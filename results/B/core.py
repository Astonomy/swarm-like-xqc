"""Underground transfer switch, its service gallery and the energized riser."""

from math import atan2, cos, hypot, pi, sin, tau
from random import Random

from foundry import Batch, area, empty, key, linear, material, point


def _materials():
    m = {name: material(name) for name in (
        'dark', 'iron', 'steel', 'chrome', 'paint', 'yellow', 'red',
        'glass', 'rubber', 'lamp', 'amber', 'cyan')}
    m['concrete'] = material('core cast concrete', (.098, .111, .116),
                             rough=.82, grain=.72, scale=1.8)
    m['floor'] = material('core damp aggregate', (.074, .083, .089),
                          rough=.66, grain=.68, scale=3.6)
    m['recess'] = material('core pitch and oxide', (.017, .023, .026),
                           metal=.24, rough=.68, grain=.42, scale=2.2)
    m['copper'] = material('core oxidized copper', (.36, .161, .065),
                           metal=.82, rough=.31, grain=.36, scale=4.1)
    m['brass'] = material('core contact alloy', (.53, .35, .14),
                          metal=.86, rough=.26, grain=.23, scale=5.7)
    m['frost'] = material('core crystallized condensate', (.49, .63, .67),
                          rough=.91, grain=.55, scale=8.5)
    m['brushed'] = material('core machined satin steel', (.31, .36, .38),
                            metal=.89, rough=.29, grain=.10, scale=8.0)
    tree = m['brushed'].node_tree
    coordinates = next(n for n in tree.nodes if n.type == 'TEX_COORD')
    texture = next(n for n in tree.nodes if n.type == 'TEX_NOISE')
    direction = tree.nodes.new('ShaderNodeVectorMath')
    direction.operation = 'MULTIPLY'
    direction.inputs[1].default_value = (2.1, 2.1, .13)
    tree.links.new(coordinates.outputs['Object'], direction.inputs[0])
    tree.links.new(direction.outputs['Vector'], texture.inputs['Vector'])
    return m


def _tube_path(b, points, radius, mat, n=16):
    for a, c in zip(points, points[1:]):
        b.pipe(a, c, radius, mat, n=n)
    for p in points[1:-1]:
        b.ball(p, (radius, radius, radius), mat, n=n)


def _deck(b, x, y0, y1, z, width, m):
    """Open service deck with realistic 1.1 m rail and triangulated brackets."""
    length = y1 - y0
    yc = (y0 + y1) / 2
    b.box((x, yc, z-.14), (width, length, .28), m['iron'], bevel=.065)
    for side in (-1, 1):
        edge = x + side * (width / 2 - .09)
        b.box((edge, yc, z+.10), (.11, length, .20), m['steel'])
        b.pipe((edge, y0, z+1.09), (edge, y1, z+1.09), .052, m['steel'], n=8)
        b.pipe((edge, y0, z+.55), (edge, y1, z+.55), .035, m['steel'], n=8)
        n = max(1, round(length / 1.8))
        for j in range(n+1):
            y = y0 + j * length / n
            b.pipe((edge, y, z), (edge, y, z+1.09), .048, m['steel'], n=8)
            if j % 3 == 0:
                b.box((edge, y, z+.035), (.22, .24, .07), m['dark'])
    for i in range(max(1, round(length / 4))):
        y = y0 + i * 4 + 1
        if y > y1:
            break
        b.box((x, y, z-.43), (width+.25, .31, .46), m['iron'])
        b.beam((x-width*.42, y, z-.35), (x+width*.42, y, z-2.24),
               .22, .24, m['steel'])
        b.beam((x+width*.42, y, z-.35), (x-width*.42, y, z-2.24),
               .22, .24, m['steel'])


def _stair(b, x, y0, y1, z0, z1, width, m):
    steps = max(1, round((z1-z0)/.177))
    run, rise = (y1-y0)/steps, (z1-z0)/steps
    for i in range(steps):
        y, z = y0 + (i+.5)*run, z0 + (i+1)*rise
        b.box((x, y, z-.045), (width, abs(run)+.04, .09), m['steel'])
        b.box((x, y+run*.47, z+.004), (width, .065, .035), m['yellow'])
    for side in (-1, 1):
        edge = x + side*(width*.5+.04)
        b.beam((edge, y0, z0-.20), (edge, y1, z1-.20), .23, .37, m['iron'])
        for h, rad in ((.53, .035), (1.10, .052)):
            b.pipe((edge, y0, z0+h), (edge, y1, z1+h), rad, m['steel'], n=8)
        for j in range(0, steps+1, 5):
            y, z = y0+j*run, z0+j*rise
            b.pipe((edge, y, z), (edge, y, z+1.10), .052, m['steel'], n=8)


def _gallery(col, m):
    b = Batch()
    concrete, iron, dark, steel = (m[k] for k in ('concrete', 'iron', 'dark', 'steel'))
    b.box((0, 4, -1.35), (82, 102, 2.0), concrete)
    # The jointed wearing surface sits above the structural slab.
    for ix in range(10):
        x = -36 + 8*ix
        for iy in range(12):
            y = -42 + 8.3*iy
            b.box((x, y, -.22), (7.93, 8.23, .44), m['floor'], bevel=.035)
    for x in (-38.9, 38.9):
        b.box((x, 4, 27.3), (2.4, 103.0, 55.0), concrete)
        b.box((x, 4, 1.15), (3.0, 103, 2.3), iron)
        for y in range(-41, 54, 11):
            xi = x*.965
            b.box((xi, y, 27), (2.9, 2.6, 54), concrete, bevel=.28)
            b.box((xi*.962, y, 20.5), (.65, 2.25, 41), iron, bevel=.12)
            for z in (5, 17.5, 33, 43):
                b.box((xi*.956, y, z), (1.0, 3.4, .72), steel, bevel=.11)
        # Cast-in rails carry the pipe hangers and catwalk supports.
        for z in (9.2, 25.4, 37.7):
            b.box((x*.925, 4, z), (.78, 100, .85), iron)
    for y in (-46, 54):
        b.box((0, y, 27.4), (82, 2.9, 55.8), concrete)
        for x in (-29, -16, 0, 16, 29):
            b.box((x, y*.966, 27.5), (3.5, 2.0, 55), iron, bevel=.3)
    # Far end bulkhead with pressure-lock recesses and heavy casings.
    for x in (-23, 23):
        b.box((x, 51.6, 10.4), (17.8, 1.2, 21), dark, bevel=.32)
        b.box((x, 50.9, 9.4), (12.4, 1.15, 17.8), iron, bevel=.42)
        for side in (-1, 1):
            b.box((x+side*6.9, 50.15, 10.1), (1.12, 1.85, 20.1), steel, bevel=.15)
            b.box((x+side*5.4, 50.15, 9.4), (.25, .25, 16.6), m['yellow'])
        b.box((x, 50.0, 19.7), (15.9, 2.1, 1.35), steel, bevel=.18)
        for z in (2.3, 6.0, 9.8, 13.6, 17.2):
            b.box((x, 50.17, z), (11.9, .72, .37), m['iron'])
    # Deep ceiling trusses, each made of full-depth chords and diagonal members.
    b.box((0, 4, 56.4), (83, 103, 2.8), concrete)
    for y in (-38, -24, -10, 4, 18, 38, 51):
        for z in (44.5, 52.2):
            b.box((0, y, z), (76, 1.25, 1.29), iron, bevel=.14)
        for i in range(12):
            x0 = -36 + 6*i
            x1 = x0+6
            b.beam((x0, y, 44.5), (x1, y, 52.2), .72, .84, steel)
            b.beam((x1, y, 44.5), (x1, y, 52.2), .56, .71, iron)
        for side in (-1, 1):
            b.beam((side*37, y, 36.5), (side*29, y, 44.5), 1.2, 1.9, iron)
            b.box((side*36.2, y, 44.1), (4.1, 3.1, 1.15), steel, bevel=.18)
    for x in (-27, -15, 16, 28):
        b.box((x, 3.5, 50.5), (1.35, 99, 1.5), iron, bevel=.11)
    b.finish(col, 'Transfer gallery | pressure slab, end locks and roof trusses')

    b = Batch()
    for x in (-34.9, 34.9):
        for z in (10.2, 26.2):
            _deck(b, x, -39, 47, z, 2.9, m)
            for y in range(-35, 48, 8):
                side = 1 if x > 0 else -1
                b.beam((x-side*1.35, y, z-.4), (side*37.6, y, z-3.6), .33, .38, iron)
    for x in (-12.8, 12.8):
        _deck(b, x, -8, 23, 8.0, 2.6, m)
        _stair(b, x, -22.5, -8, .0, 8.0, 1.95, m)
        for y in (-7, 1, 9, 17, 22):
            b.box((x, y, 3.8), (.54, .66, 7.6), iron, bevel=.055)
            b.box((x, y, .17), (1.32, 1.6, .34), steel, bevel=.13)
    # Embedded maintenance channels with grate bars and paired safety edges.
    for x in (-17.15, 17.15):
        b.box((x, 2, .008), (1.14, 86, .12), m['recess'])
        for y in range(-40, 45):
            for j in range(4):
                b.box((x, y+.24*j, .10), (1.06, .046, .12), steel)
        for side in (-1, 1):
            b.box((x+side*.64, 2, .04), (.16, 86, .10), m['yellow'], bevel=.025)
    b.finish(col, 'Transfer gallery | service galleries, stairs and trench gratings')


def _utility_systems(col, m, rng):
    b = Batch()
    iron, steel, paint, dark = (m[k] for k in ('iron', 'steel', 'paint', 'dark'))
    for side in (-1, 1):
        # Separate coolant, return and cable banks run along both gallery walls.
        for j, (z, radius, mat) in enumerate((
            (3.3, 1.0, iron), (5.7, .70, paint), (13.4, .31, steel),
            (14.3, .42, m['red']), (15.4, .53, paint), (20.1, 1.12, iron),
            (23.0, .78, paint), (39.9, 1.06, iron), (42.0, .56, steel),
        )):
            x = side*(35.9 - .24*(j%2))
            _tube_path(b, [(side*34.1, -43, z-.9), (x, -40.8, z),
                           (x, 48.4, z), (side*32.8, 50.9, z)], radius, mat)
            for y in range(-37, 49, 6):
                b.pipe((x, y-.23, z), (x, y+.23, z), radius+.16, steel, n=20)
                b.pipe((x, y-.085, z), (x, y+.085, z), radius+.20, iron, n=20)
                if j % 3 == 0:
                    for a in range(6):
                        theta = tau*a/6
                        p = (x+(radius+.13)*cos(theta), y, z+(radius+.13)*sin(theta))
                        b.pipe((p[0], y-.33, p[2]), (p[0], y+.33, p[2]), .05,
                               m['brushed'], n=8)
            for y in range(-34, 48, 11):
                b.beam((side*37.5, y, z-.8), (x, y, z-.8), .34, .36, dark)
        # Crystallized condensate on the insulated cold return.
        x = side*(35.9-.24)
        for j in range(95):
            y = rng.uniform(-39, 48)
            theta = rng.uniform(.12, pi-.12)
            b.ball((x+.70*cos(theta), y, 5.7+.70*sin(theta)),
                   (rng.uniform(.04, .14), rng.uniform(.09, .38), rng.uniform(.035, .09)),
                   m['frost'], n=7)
        for j in range(3):
            x = side*(20.7+j*1.26)
            r = .32 + .12*(j==0)
            _tube_path(b, [(x, -43, 41.5), (x, 32.5, 41.5),
                           (x, 35.1, 39), (x, 35.1, 10.5)], r, steel, n=16)
            for y in range(-39, 33, 7):
                b.pipe((x, y-.16, 41.5), (x, y+.16, 41.5), r+.12, dark, n=16)
                b.beam((x, y, 42.0), (x, y, 50), .20, .24, iron)

    # Floor pump banks and the two source transformers. Fins and bushings give
    # a smaller scale to the huge contact assemblies above them.
    for side in (-1, 1):
        for y in (-31, -15, 7, 32):
            x = side*23.1
            b.box((x, y, .49), (8.4, 10.6, .98), m['concrete'], bevel=.16)
            height = 5.8 if y < 15 else 7.7
            b.box((x, y, 1+height/2), (5.8, 7.8, height), iron, bevel=.20)
            b.box((x, y, 1+height), (6.08, 8.04, .6), dark, bevel=.09)
            for face in (-1, 1):
                for i in range(16):
                    yf = y-3.58+.47*i
                    b.box((x+face*3.0, yf, 1+height*.48), (1.3, .16, height*.81),
                          steel, bevel=.055)
            for a in (-1.7, 0, 1.7):
                b.pipe((x+a, y, 1+height), (x+a, y, 3.0+height), .28, dark, n=16)
                for k in range(6):
                    z = 1.22+height+.30*k
                    b.pipe((x+a, y, z), (x+a, y, z+.13), .56, paint, n=20, r2=.43)
                b.pipe((x+a, y, 3+height), (x+a, y, 3.3+height), .43, m['copper'], n=16)
            for off in (-2.5, 2.5):
                b.box((x, y-4.14, 2.25), (4.5, .56, .48), dark, bevel=.065)
                b.box((x+off*.52, y-4.47, 2.28), (.25, .12, .20), m['lamp'])
            # Lower service boxes and pipe valve bodies.
            b.box((x-side*3.58, y+1.9, 1.9), (1.05, 2.2, 2.7), paint, bevel=.075)
            b.box((x-side*4.12, y+1.9, 2.23), (.12, .97, .6), m['glass'], bevel=.035)
            for k in (-1, 1):
                p = (x+side*3.4, y+k*2.55, 1.9)
                b.pipe(p, (x+side*5.0, p[1], p[2]), .65, m['red'], n=20)
                b.pipe((x+side*4.18, p[1], p[2]), (x+side*4.52, p[1], p[2]),
                       .9, dark, n=20)
    b.finish(col, 'Transfer gallery | coolant trunks, insulated banks and pumps')


def _energy_material(label, frame, peak=7.0, steady=1.4):
    mat = material('core energized ' + label, (.069, .057, .038),
                   metal=.25, rough=.38)
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Emission Color'].default_value = (1.0, .81, .56, 1.0)
    strength = shader.inputs['Emission Strength']
    for f, e in ((109, 0.0), (frame-1, 0.0), (frame, peak),
                 (frame+2, steady), (154, steady)):
        key(strength, 'default_value', f, e)
    linear(tree)
    return mat


def _energy_light(col, name, loc, frame, peak, steady, radius, parent=None):
    light = point(col, name, loc, (1.0, .78, .50), 0, radius, parent=parent)
    for f, e in ((109, 0.0), (frame-1, 0.0), (frame, peak),
                 (frame+2, steady), (154, steady)):
        key(light.data, 'energy', f, e)
    linear(light.data)


def _fixed_switch(col, m):
    b = Batch()
    iron, steel, dark, paint = (m[k] for k in ('iron', 'steel', 'dark', 'paint'))
    pivot_y, pivot_z = -5.0, 14.0
    b.box((0, -5, 1.45), (23.2, 9.0, 2.9), m['concrete'], bevel=.32)
    b.box((0, -5, 3.06), (21.2, 7.8, .52), iron, bevel=.15)
    b.pipe((-11.0, pivot_y, pivot_z), (11.0, pivot_y, pivot_z),
           1.25, m['brushed'], n=32)
    for side in (-1, 1):
        x = side*9.25
        # Trestles hold the horizontal fulcrum over ten metres above the slab.
        b.box((x, -5, 3.58), (4.35, 5.8, 1.1), dark, bevel=.20)
        for y in (-7.1, -2.9):
            b.beam((x, y, 4.0), (x, -5, 12.3), 1.49, 1.62, iron)
            b.beam((x+side*1.7, y, 4.0), (x, -5, 11.5), .72, .91, steel)
        for z in (4.3, 8.0, 11.5):
            b.box((x, -5, z), (2.8, 4.1 if z<9 else 2.9, .75), steel, bevel=.13)
        b.box((x, -5, 13.85), (3.0, 5.5, 5.0), iron, bevel=.43)
        b.pipe((x-.85, -5, 14), (x+.85, -5, 14), 2.38, steel, n=40)
        for face in (-1, 1):
            xf = x+face*1.6
            b.pipe((xf-.13, -5, 14), (xf+.13, -5, 14), 2.13, dark, n=40)
            b.pipe((xf, -5, 14), (xf+face*.22, -5, 14), 1.69, paint, n=32)
            b.pipe((xf, -5, 14), (xf+face*.55, -5, 14), 1.08, m['brushed'], n=32)
            for j in range(12):
                a = tau*j/12
                y, z = -5+1.90*cos(a), 14+1.90*sin(a)
                b.pipe((xf, y, z), (xf+face*.20, y, z), .145, m['brushed'], n=8)
        b.box((x, -5, 16.47), (2.5, 2.9, .68), m['yellow'], bevel=.18)
        for y in (-7.2, -2.8):
            b.box((x, y, 12.0), (3.1, .46, 2.7), paint, bevel=.11)
        for dx in (-1.7, 1.7):
            for y in (-7.0, -3.0):
                b.pipe((x+dx, y, 3.93), (x+dx, y, 4.22), .22, steel, n=8)

    for x in (-4.5, 4.5):
        # Electrically isolated incoming bus feeds the hinge contact shoe.
        b.pipe((x, -34, 5.0), (x, -29, 5.0), 1.24, iron, n=24)
        bend = [(x, -29, 5.0), (x, -26.9, 5.65), (x, -25.4, 7.35),
                (x, -25.0, 9.7), (x, -24.2, 12.2), (x, -21.8, 14.0)]
        _tube_path(b, bend, 1.24, iron, n=20)
        b.pipe((x, -22, 14), (x, -6.25, 14), 1.22, m['copper'], n=32)
        for y in (-21.3, -18.4, -15.5, -12.6, -9.7):
            b.pipe((x, y-.92, 14), (x, y+.92, 14), 1.43, dark, n=32)
            for i in range(5):
                yf = y-.72+i*.36
                b.pipe((x, yf-.12, 14), (x, yf+.12, 14), 1.83, paint, n=28)
                b.pipe((x, yf+.12, 14), (x, yf+.19, 14), 1.83,
                       paint, n=28, r2=1.59)
        for y in (-20.7, -14.8, -9.5):
            b.box((x, y, 1.0), (3.6, 2.9, 2), m['concrete'], bevel=.18)
            for side in (-1, 1):
                b.beam((x+side*1.45, y, 2), (x+side*.94, y, 12.55), .64, .8, iron)
                b.beam((x+side*1.45, y+.7, 3), (x-side*.94, y+.7, 12.3), .30, .39, iron)
            b.box((x, y, 12.05), (3.35, 1.08, .8), dark, bevel=.15)
        b.box((x, -7.05, 14), (3.05, 2.2, 2.65), m['copper'], bevel=.34)
        b.box((x, -7.25, 15.26), (2.31, 1.24, .37), m['brass'], bevel=.075)

    # Independent insulated contact towers and clamp ways.
    b.box((0, 15.8, 1.45), (22.6, 9, 2.9), m['concrete'], bevel=.32)
    b.box((0, 15.8, 3.02), (21.5, 8.1, .55), iron, bevel=.16)
    for x in (-4.5, 4.5):
        b.box((x, 15.8, 3.55), (6.4, 5.75, .9), dark, bevel=.2)
        for y in (14.0, 17.6):
            b.pipe((x, y, 3.9), (x, y, 12.55), 1.28, iron, n=24)
            for i in range(8):
                z = 4.8 + i*.93
                b.pipe((x, y, z-.22), (x, y, z+.14), 1.76, paint,
                       n=28, r2=1.65)
                b.pipe((x, y, z+.14), (x, y, z+.34), 1.65, paint,
                       n=28, r2=1.39)
            b.pipe((x, y, 11.95), (x, y, 12.55), 1.66, steel, n=28)
        b.box((x, 15.75, 12.46), (6.5, 5.7, 1.08), iron, bevel=.24)
        b.box((x, 15.36, 13.035), (3.05, 3.8, .25), m['brass'], bevel=.085)
        b.box((x, 17.25, 14.0), (3.08, 1.45, 2.25), m['copper'], bevel=.23)
        for side in (-1, 1):
            b.box((x+side*2.65, 15.35, 13.12), (1.54, 4.9, .53), steel, bevel=.09)
            for y in (14.05, 16.9):
                b.pipe((x+side*1.66, y, 13.41), (x+side*3.65, y, 13.41),
                       .14, m['brushed'], n=16)
            b.box((x+side*3.4, 15.45, 14.13), (.90, 3.22, 1.62), iron, bevel=.17)
            b.box((x+side*3.84, 15.45, 14.13), (.20, 2.75, 1.23), m['yellow'], bevel=.06)
            for y in (14.4, 16.4):
                b.pipe((x+side*3.5, y, 14.11), (x+side*2.45, y, 14.11),
                       .29, m['brushed'], n=16)
    b.finish(col, 'Switch | insulated source, axle trestles and open jaw cradles')


def _moving_switch(col, m):
    pivot = empty(col, 'Transfer knife | common rotating fulcrum', (0, -5, 14))
    b = Batch()
    iron, steel, dark, paint = (m[k] for k in ('iron', 'steel', 'dark', 'paint'))
    stage_centres = [(3.45, 2.3), (8.9, 2.62), (14.95, 3.02)]
    energy = [_energy_material('blade section '+str(i+1), f, peak=6.5, steady=1.65)
              for i, f in enumerate((130, 132, 134))]
    for x in (-4.5, 4.5):
        b.pipe((x-1.62, 0, 0), (x+1.62, 0, 0), 1.91, iron, n=36)
        for face in (-1, 1):
            b.pipe((x+face*1.61, 0, 0), (x+face*1.85, 0, 0),
                   1.61, m['copper'], n=32)
            for j in range(8):
                theta = tau*j/8
                y, z = 1.36*cos(theta), 1.36*sin(theta)
                b.pipe((x+face*1.85, y, z), (x+face*2.0, y, z), .13, steel, n=8)
        b.box((x, 9.63, 0), (2.2, 17.25, 1.31), m['copper'], bevel=.18)
        for side in (-1, 1):
            railx = x+side*1.52
            for z in (-1.0, 1.0):
                b.box((railx, 9.4, z), (.48, 17.1, .54), iron, bevel=.075)
            b.box((railx, 9.2, 1.23), (.55, 16.55, .19), m['yellow'], bevel=.04)
            for y in (2.3, 5.6, 9.8, 13.4, 16.8):
                b.box((railx, y, 0), (.49, .50, 2.06), steel, bevel=.065)
            for y0, y1 in ((2.3, 5.6), (5.6, 9.8), (9.8, 13.4), (13.4, 16.8)):
                b.beam((railx, y0, -1), (railx, y1, 1), .30, .34, steel)
        # Armour scales bridge the two lattice flanges without concealing the copper.
        for y in (2.05, 5.2, 8.0, 11.7, 15.25, 17.35):
            b.box((x, y, .92), (2.58, 1.68, .65), paint, bevel=.17)
            for side in (-1, 1):
                b.box((x+side*1.16, y, .58), (.43, 1.65, .72), paint, bevel=.09)
                b.pipe((x+side*1.22, y-.57, 1.246), (x+side*1.22, y-.57, 1.34),
                       .10, m['brushed'], n=8)
        # Small recessed conductance windows read as the pulse travels along the blades.
        for i, (centre, length) in enumerate(stage_centres):
            for side in (-1, 1):
                b.box((x+side*1.13, centre, 0), (.26, length+.16, .61), dark, bevel=.075)
                for j in range(3):
                    y = centre+(j-1)*length/3
                    b.box((x+side*1.275, y, 0), (.07, length*.265, .28+.08*(j%2)),
                          energy[i], bevel=.035)
            b.box((x, centre, .697), (1.04, length+.12, .14), dark, bevel=.04)
            for j in range(3):
                y = centre + (j-1)*length/3
                b.box((x, y, .793), (.71+.08*(j%2), length*.26, .08), energy[i], bevel=.02)
        b.box((x, 18.28, 0), (3.12, 1.55, 2.37), iron, bevel=.25)
        b.box((x, 18.67, 0), (2.80, 1.0, 2.10), m['brass'], bevel=.19)
        # Last 2.7 m are the polished knife contact that lands in the open cradle.
        b.box((x, 20.12, 0), (2.49, 3.06, 1.78), m['brushed'], bevel=.23)
        b.box((x, 20.2, -.82), (2.2, 2.8, .17), m['brass'], bevel=.075)
        for side in (-1, 1):
            b.box((x+side*1.21, 20.18, 0), (.14, 2.6, 1.30), m['brass'], bevel=.06)
            b.box((x+side*1.23, 20.0, .69), (.10, 1.85, .15), energy[-1], bevel=.03)
    for y, z in ((1.8, 0), (8.4, -1.1), (16.2, 0)):
        width = 16.95 if abs(y-8.4)<.1 else 9.9
        b.box((0, y, z), (width, .81, .84), iron, bevel=.13)
        b.box((0, y, z+.47), (width-.8, .60, .14), m['yellow'], bevel=.035)
    for sign in (-1, 1):
        x = sign*7.7
        b.box((x, 8.4, -1.1), (1.3, 1.68, 1.38), iron, bevel=.18)
        b.pipe((x-.77, 8.4, -1.1), (x+.77, 8.4, -1.1), .65,
               m['brushed'], n=24)
    b.finish(col, 'Switch | double copper knife, ceramic scales and conductor ports', parent=pivot)

    # Each sample is shared with the pistons. This preserves the actual clevis
    # positions while the blade accelerates, seats and gives a small recoil.
    angles = (.780, .780, .780, .775, .763, .742, .714, .675, .630, .575,
              .515, .448, .375, .295, .215, .135, .070, .026, .007,
              -.004, .004, -.001, 0.0)
    for f, angle in enumerate(angles, 109):
        key(pivot, 'rotation_euler', f, (angle, 0, 0))
    linear(pivot)
    for i, (y, _) in enumerate(stage_centres):
        _energy_light(col, 'Blade window bounce '+str(i+1), (6.7, y, .66),
                      (130, 132, 134)[i], 6300, 1700, .8, parent=pivot)

    _hydraulics(col, m, angles)
    _clamps(col, m)


def _hydraulics(col, m, angles):
    fixed = Batch()
    for sign in (-1, 1):
        x = sign*7.7
        anchor_y, anchor_z = 8.2, 3.5
        fixed.box((x, anchor_y, 1.0), (4.65, 5.25, 2.0), m['concrete'], bevel=.24)
        fixed.box((x, anchor_y, 2.05), (4.05, 4.5, .48), m['iron'], bevel=.13)
        for dx in (-1.1, 1.1):
            fixed.box((x+dx, anchor_y, 2.82), (.60, 2.6, 1.82), m['steel'], bevel=.20)
        fixed.pipe((x-1.62, anchor_y, anchor_z), (x+1.62, anchor_y, anchor_z),
                   .66, m['brushed'], n=24)
        fixed.pipe((x+sign*1.48, anchor_y, anchor_z),
                   (x+sign*1.8, anchor_y, anchor_z), .85, m['iron'], n=24)
        _tube_path(fixed, [(x+sign*1.35, anchor_y+1.1, 2.1),
                          (x+sign*2.65, anchor_y+2.0, 2.1),
                          (x+sign*2.65, anchor_y+4.4, .6),
                          (x+sign*5.3, anchor_y+4.4, .6)], .22, m['rubber'], n=12)

        ram = empty(col, 'Hydraulic pivot | '+str(sign), (x, anchor_y, anchor_z))
        b = Batch()
        b.pipe((0, 0, .27), (0, 0, 1.05), .94, m['iron'], n=24)
        b.pipe((0, 0, .95), (0, 0, 6.72), 1.01, m['yellow'], n=32)
        for z in (1.13, 2.68, 5.76, 6.62):
            b.pipe((0, 0, z-.19), (0, 0, z+.19), 1.16, m['iron'], n=28)
        b.pipe((0, 0, 6.75), (0, 0, 7.31), 1.13, m['steel'], n=32)
        b.pipe((0, 0, 7.31), (0, 0, 7.64), .86, m['brushed'], n=28)
        b.pipe((0, 0, 7.64), (0, 0, 7.72), .67, m['rubber'], n=28)
        # Real supply line and gland bolts sit outside the pressure vessel.
        _tube_path(b, [(0, .38, .37), (0, 1.20, 1.1), (0, 1.20, 5.48),
                       (0, .92, 5.92)], .14, m['steel'], n=12)
        for j in range(12):
            a = tau*j/12
            p = (.92*cos(a), .92*sin(a))
            b.pipe((p[0], p[1], 6.68), (p[0], p[1], 6.99), .095, m['brushed'], n=8)
        b.finish(col, 'Hydraulic ram | painted pressure cylinder and gland '+str(sign), parent=ram)

        rod = empty(col, 'Hydraulic rod | telescoping '+str(sign), parent=ram)
        b = Batch()
        b.pipe((0, 0, -10.0), (0, 0, -.48), .51, m['chrome'], n=32)
        b.pipe((0, 0, -.58), (0, 0, -.18), .69, m['brushed'], n=24)
        for face in (-1, 1):
            b.box((face*.72, 0, -.06), (.30, 1.40, 1.47), m['steel'], bevel=.18)
        b.pipe((-.87, 0, 0), (.87, 0, 0), .49, m['brushed'], n=24)
        b.finish(col, 'Hydraulic ram | polished extension and end clevis '+str(sign), parent=rod)
        for f, angle in enumerate(angles, 109):
            y = -5 + 8.4*cos(angle) + 1.1*sin(angle)
            z = 14 + 8.4*sin(angle) - 1.1*cos(angle)
            dy, dz = y-anchor_y, z-anchor_z
            tilt = atan2(-dy, dz)
            extension = hypot(dy, dz)
            key(ram, 'rotation_euler', f, (tilt, 0, 0))
            key(rod, 'location', f, (0, 0, extension))
        linear(ram)
        linear(rod)
    fixed.finish(col, 'Hydraulics | paired trunnion foundations and oil feeds')


def _clamps(col, m):
    for x in (-4.5, 4.5):
        for side in (-1, 1):
            label = 'Contact latch '+str(x)+' / '+str(side)
            jaw = empty(col, label)
            b = Batch()
            b.box((0, 0, 0), (.94, 3.42, 2.18), m['iron'], bevel=.18)
            b.box((-side*.465, 0, .08), (.18, 2.91, 1.56), m['brass'], bevel=.065)
            b.box((0, 0, 1.05), (1.12, 2.9, .28), m['yellow'], bevel=.075)
            for end in (-1, 1):
                b.box((side*.40, end*1.18, 0), (.26, .60, 1.38), m['steel'], bevel=.075)
                b.pipe((side*.54, end*1.18, .45), (side*.66, end*1.18, .45),
                       .12, m['brushed'], n=8)
            b.finish(col, label+' / sliding contact shoe', parent=jaw)
            for f, distance in ((109, 2.27), (128, 2.27), (130, 2.09),
                                (132, 1.81), (133, 1.85), (134, 1.835)):
                key(jaw, 'location', f, (x+side*distance, 15.35, 14.15))
            linear(jaw)

    # Brief contact arc at the instant of seating. The conductive jaws then
    # close around the knife, and the downstream energy never floats free.
    arc_mat = material('core white contact spark', (1.0, .81, .56), rough=.3, glow=19)
    for x in (-4.5, 4.5):
        arc = empty(col, 'Contact strike '+str(x), (x+1.07, 15.25, 14.6))
        b = Batch()
        paths = [
            [(0, -.76, .13), (.18, -.51, .52), (.06, -.17, .71),
             (.49, .11, .29), (.37, .32, .10), (.86, .63, -.25)],
            [(.06, -.17, .71), (.34, -.15, 1.04), (.49, .03, 1.17)],
            [(.49, .11, .29), (.73, .27, .56), (.83, .43, .42)],
        ]
        for i, pts in enumerate(paths):
            for a, c in zip(pts, pts[1:]):
                b.pipe(a, c, .045 if i==0 else .020, arc_mat, n=6)
        b.finish(col, 'Contact strike | short branching plasma '+str(x), parent=arc)
        for f, s in ((109, .0001), (126, .0001), (127, .34),
                     (128, 1.0), (129, .33), (130, .0001)):
            key(arc, 'scale', f, (s, s, s))
        linear(arc)
        light = point(col, 'Contact strike reflection '+str(x), (x+1.2, 15.25, 15.5),
                      (1.0, .84, .65), 0, .90)
        for f, e in ((109, 0), (126, 0), (127, 3500), (128, 27000),
                     (129, 4600), (130, 0)):
            key(light.data, 'energy', f, e)
        linear(light.data)


def _output_bus(col, m):
    b = Batch()
    contact = _energy_material('closed contact', 135, peak=8.7, steady=2.0)
    horizontal = _energy_material('manifold input', 137, peak=7.0, steady=1.7)
    diagonal = _energy_material('manifold elbow', 139, peak=7.6, steady=1.8)
    for side in (-1, 1):
        x = side*4.5
        b.box((x, 17.29, 15.19), (1.71, .75, .19), m['dark'], bevel=.05)
        b.box((x, 17.29, 15.31), (1.25, .49, .09), contact, bevel=.04)
        b.box((x, 19.11, 14), (3.08, 2.60, 2.27), m['iron'], bevel=.23)
        for y in (18.2, 20.02):
            b.box((x, y, 14), (3.28, .48, 2.49), m['paint'], bevel=.12)
        for k in (-1, 1):
            b.box((x+k*1.58, 19.12, 14.02), (.18, 1.23, .73), m['dark'], bevel=.045)
            b.box((x+k*1.69, 19.12, 14.02), (.09, .92, .48), horizontal, bevel=.035)
        b.box((x, 19.10, 15.18), (1.72, 1.47, .15), m['dark'], bevel=.045)
        b.box((x, 19.10, 15.29), (1.26, 1.10, .09), horizontal, bevel=.035)

        a, c = (x, 20.2), (side*2.65, 24.8)
        dx, dy = c[0]-a[0], c[1]-a[1]
        rotation = (0, 0, atan2(-dx, dy))
        length = hypot(dx, dy)
        centre = ((a[0]+c[0])/2, (a[1]+c[1])/2)
        b.box((*centre, 14), (2.92, length+.45, 2.2), m['iron'], rot=rotation, bevel=.22)
        for t in (.12, .50, .87):
            p = (a[0]+t*dx, a[1]+t*dy)
            b.box((*p, 14), (3.09, .44, 2.47), m['paint'], rot=rotation, bevel=.13)
        for t in (.29, .67):
            p = (a[0]+t*dx, a[1]+t*dy)
            b.box((*p, 15.14), (1.44, length*.27, .16), m['dark'], rot=rotation, bevel=.05)
            b.box((*p, 15.24), (1.05, length*.21, .09), diagonal, rot=rotation, bevel=.04)
        b.box((c[0], c[1], 14), (3.25, 1.45, 2.65), m['steel'], rot=rotation, bevel=.19)
        b.box((c[0], c[1], 15.35), (2.5, .72, .19), m['yellow'], rot=rotation, bevel=.07)
        b.box((x, 20.4, 2.2), (3.5, 2.8, 4.4), m['concrete'], bevel=.22)
        for sign in (-1, 1):
            b.beam((x+sign*1.25, 20.4, 4.4), (x+sign*.83, 20.4, 12.8),
                   .83, .95, m['iron'])
        b.box((x, 20.4, 12.48), (3.06, 1.64, .61), m['iron'], bevel=.13)
    b.finish(col, 'Switch | output conductor shoes and ceramic manifold elbow')
    _energy_light(col, 'Closed jaw reflected heat', (5.9, 16.4, 15.9), 135, 17000, 4600, 1.2)
    _energy_light(col, 'Output bus glow near clamp', (6.2, 19.1, 15.25), 137, 8300, 2450, .8)
    _energy_light(col, 'Output elbow glow', (4.5, 23.2, 15.9), 139, 11500, 3700, 1.1)


def _riser(col, m):
    b = Batch()
    cy = 29
    iron, steel, dark, paint = (m[k] for k in ('iron', 'steel', 'dark', 'paint'))
    b.pipe((0, cy, 0), (0, cy, 1.15), 9.13, m['concrete'], n=64)
    b.ring((0, cy, 1.61), 8.85, 4.5, 1.02, dark, n=64)
    b.pipe((0, cy, 2.10), (0, cy, 10.0), 6.8, iron, n=64, r2=5.95)
    b.pipe((0, cy, 9.8), (0, cy, 55.2), 4.74, dark, n=64)
    for j in range(12):
        a = tau*j/12 + pi/12
        c, s = cos(a), sin(a)
        b.box((8.05*c, cy+8.05*s, 2.15), (1.64, 2.37, .75), steel,
              rot=(0, 0, a), bevel=.13)
        b.beam((8.2*c, cy+8.2*s, 2.45), (5.83*c, cy+5.83*s, 9.35),
               .93, 1.28, iron)
        b.beam((8.26*c, cy+8.26*s, 2.95), (5.94*c, cy+5.94*s, 9.85),
               .32, .40, m['yellow'])
        for dx in (-.55, .55):
            x, y = 8.18*c-dx*s, cy+8.18*s+dx*c
            b.pipe((x, y, 2.53), (x, y, 2.84), .135, m['brushed'], n=8)
    b.ring((0, cy, 10.0), 6.44, 4.55, .74, steel, n=64)
    b.ring((0, cy, 12.2), 6.18, 4.75, 3.1, iron, n=64)
    b.ring((0, cy, 13.67), 6.42, 5.15, .60, steel, n=64)
    for j in range(8):
        a = tau*j/8 + pi/8
        b.ring((0, cy, 12.2), 6.55, 6.13, 2.07, paint, n=10,
               start=a-.22, end=a+.22)

    # Staggered insulated shells, recessed inspection windows and mechanical
    # expansion joints. Intermediate collars interrupt the line of the riser.
    tiers = ((13.98, 19.10, 141), (19.85, 25.25, 143), (26.10, 32.48, 145),
             (33.38, 38.40, 147), (39.35, 45.48, 150), (46.48, 52.00, 152))
    for i, (low, high, f) in enumerate(tiers):
        z, h = (low+high)/2, high-low
        glow = _energy_material('riser tier '+str(i+1), f,
                                peak=8.0-.32*i, steady=1.75)
        b.ring((0, cy, z), 5.22, 4.73, h, iron, n=64)
        gap = .125 + .019*(i%3)
        # Angularly offset window pairs on each tier break the vertical rhythm.
        offset = .035*((i%3)-1)
        for j in range(8):
            a = tau*j/8 + offset
            b.ring((0, cy, z), 5.82, 5.21, h-.31, paint, n=12,
                   start=a+gap+.032, end=a+tau/8-gap-.032)
            b.ring((0, cy, z), 5.33, 5.21, h-.28, dark, n=8,
                   start=a-gap-.018, end=a+gap+.018)
            for k, (mid, span) in enumerate(((-.236, .36), (.205, .30+.025*(i%2)))):
                width = gap*(.67 if k==0 else .84)
                b.ring((0, cy, z+mid*h), 5.42, 5.32, span*h, glow, n=6,
                       start=a-width, end=a+width)
            b.ring((0, cy, z), 5.53, 5.31, .24, steel, n=6,
                   start=a-gap, end=a+gap)
            for side in (-1, 1):
                theta = a+side*(gap+.015)
                b.box((5.48*cos(theta), cy+5.48*sin(theta), z),
                      (.26, .16, h-.27), steel, rot=(0, 0, theta), bevel=.045)
            theta = a+tau/16
            for side in (-1, 1):
                t = theta+side*.079
                b.box((5.94*cos(t), cy+5.94*sin(t), z),
                      (.61, .37, h-.41), m['yellow'] if j%2==0 else iron,
                      rot=(0, 0, t), bevel=.082)
                for zz in (low+.42, high-.42):
                    b.pipe((6.14*cos(t), cy+6.14*sin(t), zz),
                           (6.33*cos(t), cy+6.33*sin(t), zz), .104, steel, n=8)
        for zz in (low, high):
            b.ring((0, cy, zz), 6.44 if i%2==0 else 6.28, 5.07, .45, dark, n=64)
            b.ring((0, cy, zz+.12), 6.54 if i%2==0 else 6.38, 5.90, .16, steel, n=64)
        # The camera side of the warm aperture casts real light on the ribs.
        theta = -pi/3
        _energy_light(col, 'Riser tier '+str(i+1)+' spill',
                      (6.85*cos(theta), cy+6.85*sin(theta), z),
                      f, 14800, 4300, 1.10)
    b.ring((0, cy, 53.55), 6.75, 4.6, 2.42, iron, n=64)
    b.ring((0, cy, 54.63), 8.1, 4.54, 1.23, steel, n=64)
    b.ring((0, cy, 55.08), 9.0, 6.9, .48, m['concrete'], n=64)

    # Visible side coolant circuits support the lower pressure manifold.
    for side in (-1, 1):
        for j in range(3):
            y = cy+(j-1)*1.92
            r = .56 + .13*(j%2)
            coords = [(side*21.4, y, 1.45), (side*12.6, y, 1.45),
                      (side*11.1, y, 2.2), (side*10.1, y, 4.25),
                      (side*9.5, y, 5.72), (side*7.9, y, 6.54),
                      (side*6.35, y, 6.54)]
            _tube_path(b, coords, r, steel if j==1 else iron, n=16)
            for x in (side*19, side*15, side*12.8):
                b.pipe((x-.20, y, 1.45), (x+.20, y, 1.45), r+.22, dark, n=20)
                b.pipe((x-.10, y, 1.45), (x+.10, y, 1.45), r+.27, steel, n=20)
            b.pipe((side*6.73, y, 6.54), (side*6.40, y, 6.54),
                   r+.27, m['paint'], n=20)
    # Lower full service platform and an upper interrupted inspection deck.
    for z, outer, start, end in ((10.44, 8.4, 0, tau), (32.9, 7.55, -.62*pi, 1.12*pi)):
        inner = 6.24
        b.ring((0, cy, z), outer, inner, .32, iron, n=64, start=start, end=end)
        n = max(12, round((end-start)*outer/1.7))
        for j in range(n):
            a, a2 = start+(end-start)*j/n, start+(end-start)*(j+1)/n
            x, y = (outer-.12)*cos(a), cy+(outer-.12)*sin(a)
            x2, y2 = (outer-.12)*cos(a2), cy+(outer-.12)*sin(a2)
            b.pipe((x, y, z+.16), (x, y, z+1.26), .061, steel, n=8)
            for h, r in ((.69, .041), (1.26, .056)):
                b.pipe((x, y, z+h), (x2, y2, z+h), r, steel, n=8)
            if j%3==0:
                b.beam((x, y, z-.08), (6.0*cos(a), cy+6.0*sin(a), z-1.65),
                       .25, .34, iron)
    # Ladder rungs on the right-facing service rib are spaced at 300 mm.
    for side in (-1, 1):
        b.pipe((6.43, cy+side*.41, 11.0), (6.43, cy+side*.41, 33.1),
               .09, steel, n=10)
    for j in range(72):
        z = 11.3+.30*j
        b.pipe((6.43, cy-.43, z), (6.43, cy+.43, z), .05, steel, n=8)
    b.finish(col, 'Power riser | ribbed pressure sheath, inspection collars and conduits')


def _worker(b, origin, yaw, m):
    """One 1.78 m worker in winter workwear and a hard hat."""
    x, y, z = origin

    def at(p):
        a, c, d = p
        return (x+a*cos(yaw)-c*sin(yaw), y+a*sin(yaw)+c*cos(yaw), z+d)

    for side in (-1, 1):
        b.box(at((side*.112, .07, .07)), (.20, .34, .14), m['dark'],
              rot=(0, 0, yaw), bevel=.035)
        b.pipe(at((side*.105, .005, .16)), at((side*.105, -.02, .48)),
               .087, m['dark'], n=10, r2=.10)
        b.pipe(at((side*.105, -.02, .48)), at((side*.106, 0, .83)),
               .10, m['iron'], n=10, r2=.106)
    b.box(at((0, 0, .82)), (.39, .29, .22), m['iron'], rot=(0, 0, yaw), bevel=.06)
    b.box(at((0, 0, 1.135)), (.435, .31, .50), m['yellow'],
          rot=(0, 0, yaw), bevel=.068)
    b.box(at((0, 0, 1.04)), (.446, .31, .087), m['paint'], rot=(0, 0, yaw), bevel=.02)
    b.pipe(at((0, 0, 1.35)), at((0, 0, 1.48)), .092, m['dark'], n=10)
    b.ball(at((0, 0, 1.54)), (.106, .102, .125), m['rubber'], n=12)
    b.ball(at((0, 0, 1.69)), (.135, .126, .088), m['paint'], n=12)
    b.pipe(at((0, 0, 1.62)), at((0, 0, 1.65)), .151, m['paint'], n=16)
    for side in (-1, 1):
        shoulder, elbow = (side*.223, 0, 1.30), (side*.287, .055, 1.10)
        wrist = (side*.246, .13, .92 if side==1 else .99)
        b.pipe(at(shoulder), at(elbow), .078, m['yellow'], n=10)
        b.pipe(at(elbow), at(wrist), .067, m['iron'], n=10)
        b.ball(at(wrist), (.060, .050, .071), m['rubber'], n=9)


def _service_detail(col, m, rng):
    b = Batch()
    for x, y, yaw in ((12.7, -4.7, 1.57), (12.7, 17.8, 1.12),
                      (-12.8, 10.7, -1.65), (34.7, 12.5, 1.30)):
        _worker(b, (x, y, 10.2 if abs(x)>30 else 8.0), yaw, m)
    for side in (-1, 1):
        x = side*12.85
        for y in (3.7, 21.1):
            b.box((x, y, 8.72), (1.03, .91, 1.44), m['paint'], bevel=.073)
            b.box((x, y-.48, 8.86), (.75, .07, .45), m['glass'], bevel=.025)
            b.box((x+.22, y-.53, 8.68), (.085, .05, .09), m['cyan'])
            b.box((x-.24, y-.53, 8.68), (.085, .05, .09), m['amber'])
        # Chilled service branch at the foreground edge of the mechanism.
        for j in range(2):
            xx, z = side*(15.0+j*.88), 3.55-j*.64
            _tube_path(b, [(xx, -30.5, .95), (xx, -28.3, 2.1),
                           (xx, -26.5, z), (xx, 23.7, z)], .36, m['steel'], n=16)
            for y in range(-24, 24, 6):
                b.pipe((xx, y-.13, z), (xx, y+.13, z), .50, m['iron'], n=20)
                b.box((xx, y, z/2-.26), (.35, .47, z-.52), m['iron'], bevel=.045)
            for i in range(54):
                y = rng.uniform(-25.8, 23.5)
                a = rng.uniform(.1, pi-.1)
                b.ball((xx+.36*cos(a), y, z+.36*sin(a)),
                       (rng.uniform(.027, .078), rng.uniform(.09, .32), .035),
                       m['frost'], n=7)
    b.finish(col, 'Gallery | maintenance crew, local instruments and chilled service branches')


def _lighting(col, m):
    b = Batch()
    # Broad reflectors are suspended well below the trusses; their pools of
    # cool task light leave the bays between them in shadow.
    fixtures = (
        ('Knife service flood', (18.5, -14, 32.2), (0, 1.0, 14.5), 61000, 5.4),
        ('Receiving jaw service flood', (18.3, 14.5, 33.8), (0, 14.5, 13), 48000, 4.8),
        ('Left inspection flood', (-19.0, -1, 30.1), (0, 4, 16.0), 35000, 4.2),
        ('Far rim flood', (-15.5, 39, 42.6), (0, 16, 19), 68000, 5.4),
        ('Riser maintenance flood', (13.4, 17.5, 42.4), (0, 29, 35), 31000, 4.6),
        ('Source rack overhead', (3.0, -27, 37.0), (0, -21, 10), 25000, 3.8),
        ('Far service lock', (25, 42, 32.8), (23, 49, 9.0), 27000, 4.2),
        ('Opposite lock', (-24, 43, 29), (-23, 49, 8), 17000, 3.7),
    )
    roof_y = (-38, -24, -10, 4, 18, 38, 51)
    for i, (label, loc, target, power, size) in enumerate(fixtures):
        x, y, z = loc
        b.box((x, y, z+.48), (size*1.18, size*.58, .84), m['iron'], bevel=.16)
        b.box((x, y, z+.02), (size*1.04, size*.49, .24), m['dark'], bevel=.07)
        for j in (-1, 0, 1):
            b.box((x+j*size*.31, y, z-.13), (size*.265, size*.37, .13),
                  m['lamp'], bevel=.04)
        support_y = min(roof_y, key=lambda yy: abs(yy-y))
        for side in (-1, 1):
            b.beam((x+side*size*.38, y, z+.91),
                   (x+side*size*.38, support_y, 51.9), .18, .25, m['steel'])
        tint = (.79, .90, 1.0) if i%3 else (.88, .94, 1.0)
        area(col, label, (x, y, z-.29), target, tint, power, size)

    for side in (-1, 1):
        for y, z in ((-25, 13.4), (-2, 13.4), (22, 13.4), (36, 29.1)):
            x = side*32.6
            b.box((side*34.1, y, z), (2.7, .24, .25), m['iron'], bevel=.035)
            b.box((x, y, z), (.72, 2.46, .77), m['iron'], bevel=.08)
            b.box((x-side*.09, y, z-.421), (.49, 1.96, .10), m['lamp'], bevel=.025)
            area(col, 'Catwalk task pool '+str(side)+' '+str(y), (x, y, z-.57),
                 (side*28, y+1.5, z-5), (.72, .86, 1.0), 4200, 1.7)
        for y in (-5, 16):
            x = side*10.45
            b.box((x, y, 9.35), (.44, .48, 2.5), m['iron'], bevel=.09)
            b.pipe((x, y, 10.60), (x, y, 10.86), .25, m['amber'], n=16)
            b.pipe((x, y, 10.86), (x, y, 10.96), .24, m['iron'], n=16)
            point(col, 'Contact warning fixture '+str(side)+' '+str(y),
                  (x, y, 10.98), (1.0, .43, .12), 650, .35)
            # Low, shielded task lamp lights the front face of the support tower.
            b.box((side*13.1, y, 8.83), (.56, .87, .63), m['iron'], bevel=.07)
            b.box((side*12.80, y, 8.83), (.09, .66, .36), m['lamp'], bevel=.025)
            area(col, 'Cradle maintenance pool '+str(side)+' '+str(y),
                 (side*12.70, y, 8.83), (side*5.2, y, 6.7),
                 (.90, .96, 1.0), 3600, 1.45)
    b.finish(col, 'Gallery | suspended work lights and amber interlocks')


def build(col):
    """Build the isolated shot 109–154 using only native geometry and keys."""
    rng = Random(541)
    m = _materials()
    _gallery(col, m)
    _utility_systems(col, m, rng)
    _fixed_switch(col, m)
    _moving_switch(col, m)
    _output_bus(col, m)
    _riser(col, m)
    _service_detail(col, m, rng)
    _lighting(col, m)
