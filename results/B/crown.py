"""Meridian pressure tower. Local X is outboard on each of twelve radial frames."""
from math import atan, atan2, cos, hypot, pi, radians, sin
from types import SimpleNamespace

from foundry import Batch, empty, key, material


def _alloys(fire):
    names = "dark iron steel chrome paint yellow red glass snow rubber lamp amber cyan"
    m = SimpleNamespace(**{name: material(name) for name in names.split()})
    m.casting = material("Crown cast basalt", (.20, .23, .24), .1, .71, grain=.9, scale=.39)
    m.tile = material("Crown refractory", (.074, .062, .057), .54, .46, grain=.62, scale=3)

    def filament(name, color, onset, power):
        mat = material(name, (.061, .047, .034), .47, .35)
        bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Emission Color'].default_value = (*color, 1.)
        if fire:
            socket = bsdf.inputs['Emission Strength']
            for frame, value in ((onset, 0.), (onset+10, power*.19), (onset+23, power)):
                key(socket, "default_value", frame, value)
        return mat

    m.seed = filament("Crown pilot", (1., .81, .58), 153, 15.)
    m.throat = filament("Crown throat", (1., .55, .24), 157, 9.)
    m.lip = filament("Crown tungsten", (1., .29, .096), 162, 3.6)
    return m


def _vessel(col, m):
    b = Batch()
    profile = [(-4, 123), (16, 123), (60, 99), (109, 78), (166, 64), (187, 64), (198, 61)]
    for (z, r), (top, radius) in zip(profile, profile[1:]):
        b.pipe((0, 0, z), (0, 0, top), r, m.dark, 96, r2=radius, caps=top == 198)
    # Shrink bands interrupt the long unjacketed stretches of pressure shell.
    for z, r in ((26, 122), (72, 99), (93, 92), (140, 77), (174, 73), (190, 76)):
        b.ring((0, 0, z), r, r-11, 6., m.iron, 96)
        b.ring((0, 0, z+2), r+.5, r-1., .62, m.steel, 96)
    b.ring((0, 0, 194), 81, 56, 4, m.iron, 96)
    b.ring((0, 0, 197.9), 42, 18, .6, m.tile, 96)
    b.pipe((0, 0, 197.98), (0, 0, 198.8), 18.4, m.seed, 96)
    # Stepped reactor floor. The narrow hot channels are recessed behind retaining rims.
    for i in range(5):
        r, z = 19+4.5*i, 198.4+1.16*i
        b.ring((0, 0, z), r+4.3, r-.6, 1.9, m.seed if i < 2 else m.throat, 112)
        b.ring((0, 0, z+.53), r+1.17, r-.4, 2.55, m.iron, 112)
    for i in range(48):
        a = pi*i/24
        b.box((35*cos(a), 35*sin(a), 202.45), (13, .76, 1.4), m.tile,
              (0, -.24, a))
    b.finish(col, "Nested vessel and induction rings")


def _anchor(b, m, idle):
    # A flared foundation with two pinned shoes and an inset access portal.
    b.box((142, 0, 2.4), (48, 52, 9), m.casting, bevel=1.1)
    b.box((142, 0, 7), (46.6, 50.6, .59), m.snow, bevel=.22)
    b.box((143, 0, 13), (35, 39, 15), m.iron, bevel=2)
    for s in (-1, 1):
        y = s*16
        b.box((145, y, 13.6), (32, 11, 15), m.casting, bevel=.83)
        b.box((155, y, 17.9), (9, 8, 24), m.iron, (0, -.41, 0), 1)
        b.box((159, y, 18.5), (2, 7.5, 24), m.paint, (0, -.41, 0), .36)
        b.pipe((148, y-6.8, 21), (148, y+6.8, 21), 4.5, m.dark, 20)
        b.pipe((148, y-7.1, 21), (148, y+7.1, 21), 3.3, m.steel, 16)
        for j in range(3):
            b.box((166, y-4+j*4, 3.1), (1.2, 2.5, 5.9), m.iron, bevel=.28)
    if idle:
        return
    b.box((165.96, 0, 3.15), (.63, 15.6, 6.55), m.dark, bevel=.3)
    for i in range(10):
        b.box((166.32, 0, .22+i*.51), (.18, 9, .46), m.steel)
    for s in (-1, 1):
        b.box((166.54, s*5, 2.78), (.85, .9, 5.7), m.yellow, bevel=.12)
        b.box((166.68, s*6.65, 3.86), (1.25, 1.75, 1.56), m.iron, bevel=.18)
        b.box((167.34, s*6.65, 4.12), (.15, 1.39, .58), m.glass)
        b.box((166.8, s*2.8, 5.75), (.32, 2.1, .22), m.lamp)
        b.box((157.5, s*6, 17), (8, 6., 15), m.dark, bevel=.58)
        for j in range(9):
            b.box((161.8, s*6, 11.8+j*1.34), (1.16, 5.6, .45), m.steel, (0, .38, 0))
        # High-pressure return lines run up the sides of the anchor.
        b.box((133, s*21.3, 19.6), (5., 7.7, 3.64), m.iron, bevel=.45)
        for j in range(3):
            y = (22.2+.99*j)*s
            b.pipe((158, y, 6), (143, y, 29), .43, m.steel)
            b.pipe((143, y, 29), (133, y, 29), .47, m.iron)
            b.pipe((133, y, 29), (133, y, 21), .44, m.steel)
        for x in (125, 138, 154, 162):
            b.pipe((x, s*22.8, 6), (x, s*22.8, 8.5), 1.3, m.dark)
            b.pipe((x, s*22.8, 8.3), (x, s*22.8, 9.25), .88, m.steel, 6)
        for j in range(4):
            b.box((158.14-j*1.23, s*16, 21.7+j*2.84), (1.96, 1.5, 2.1),
                  m.yellow, (0, -.41, 0))
    b.box((166, 0, 6.22), (3.4, 14, .55), m.iron, bevel=.13)
    b.box((166, 0, 6.55), (3.3, 14, .24), m.snow, bevel=.09)
    b.box((163, 0, 9), (6, 21.2, .65), m.iron)
    b.box((163, 0, 9.4), (6, 21.3, .24), m.snow)
    for y in range(-10, 11, 2):
        b.box((165.7, y, 10.12), (.12, .12, 1.5), m.yellow)
        b.beam((161, y, 7), (165, y, 9), .36, .36, m.steel)
    for z in (10.17, 10.88):
        b.pipe((165.7, -10, z), (165.7, 10, z), .067, m.steel, 8)
    for j in range(26):
        b.box((164.9, -8+j*.51, 9.68+.39*j), (3.2, .58, .25), m.steel)
    for x in (163.35, 166.45):
        for z in (9.63, 11.12):
            b.beam((x, -8.2, z), (x, 5.2, z+10.24), .15, .15, m.yellow)
        for j in range(0, 26, 3):
            b.box((x, -8+j*.51, 10.33+j*.39), (.12, .12, 1.56), m.iron)
    b.box((162.4, 7.6, 19.18), (8.4, 5.6, .5), m.iron)
    b.box((162.4, 7.6, 19.47), (8.4, 5.62, .13), m.snow)


def _gallery(b, m, radius, z):
    arc = radians(14.8)
    b.ring((0, 0, z), radius, radius-12., 2., m.iron, 10, -arc, arc)
    b.ring((0, 0, z+1), radius, radius-11.8, .32, m.snow, 10, -arc, arc)
    for height in (1.85, 2.55):
        b.ring((0, 0, z+height), radius, radius-.16, .16, m.steel, 10, -arc, arc)
    for j in range(-10, 11):
        a = arc*j/10
        x, y = (radius-.25)*cos(a), (radius-.25)*sin(a)
        b.box((x, y, z+1.66), (.22, .22, 1.83), m.yellow)
        if j % 4 == 0:
            b.beam((x, y, z-.68), (x-22, y*.82, z-10), .9, .9, m.steel)
            b.box((x+.22, y, z-.19), (.38, 3.46, .44), m.lamp, (0, 0, a))


def _pylon(col, root, m, idle):
    b = Batch()
    _anchor(b, m, idle)

    def rail(y, z, offset=0):
        return (146-.37*z+offset, y, z)

    rake = (0, -atan(.37), 0)
    b.pipe(rail(0, 14), rail(0, 182), 8., m.iron, 20, r2=5.6)
    for s in (-1, 1):
        y = s*13.4
        b.box(rail(y, 101), (10, 7.6, 180), m.iron, rake, 1.)
        b.box(rail(y, 96, -24.5), (3.5, 4., 166), m.iron, rake)
        b.box(rail(y, 101, 5.4), (2., 6.4, 178), m.paint, rake, .48)
        b.box(rail(y, 100, 6.53), (.65, 1.92, 171), m.yellow, rake)
        b.pipe(rail(s*7.8, 17, 4), rail(s*7.8, 182, 4), 1.92, m.steel, 14)
        b.pipe(rail(s*4.2, 17, 7), rail(s*4.2, 176, 7), 1.25, m.iron)
        for j in range(9):
            z = 20+j*17
            b.beam(rail(y, z, -3), rail(y, z+16, -25), 2.2, 2.2, m.iron)
            b.beam(rail(y, z, -24), rail(y, z+16, -2), 1.63, 1.63, m.steel)
            if not idle:
                b.pipe(rail(s*7.8, z, 4), rail(s*7.8, z+1.72, 4), 2.4, m.dark)
                b.box(rail(y, z, 5.1), (3.7, 8, 2.2), m.iron, rake, .38)
                b.box(rail(y, z, 7.), (.44, 2.45, .57), m.lamp, rake)
    for z, length in ((37, 12), (68, 18), (88, 19), (122, 16), (156, 16)):
        b.box(rail(0, z, 9), (3.78, 22, length), m.iron, rake, 1)
        b.box(rail(0, z, 11), (2.2, 19.8, length-.74), m.paint, rake, .85)
        b.box(rail(0, z, 12.15), (.52, 3.67, length-1.5), m.dark, rake)
        for d in (-2, 0, 2):
            b.box(rail(0, z+d, 12.52), (.34, 3.25, .64), m.steel, rake)
    if not idle:
        _gallery(b, m, 145, 51)
        _gallery(b, m, 109, 136)
    # Transfer truss and reaction block for the two locking rams.
    b.box((87, 0, 170), (41, 34, 5), m.iron, bevel=.95)
    b.box((87, 0, 172.43), (40, 33, .63), m.snow, bevel=.25)
    b.box((77.5, 0, 185), (14, 32, 16), m.dark, bevel=1)
    for s in (-1, 1):
        y = s*13
        b.beam((105, y, 169), (84, y, 145), 2.83, 2.83, m.steel)
        b.beam((91, y, 190), (97, y, 170), 5, 5, m.iron)
        b.beam((89, y, 190), (75, y, 167), 3, 3, m.steel)
        b.box((106, y, 171), (6, 7, 6), m.iron, bevel=.74)
        b.pipe((106, y-4, 171), (106, y+4, 171), 2.4, m.steel, 16)
        b.pipe((89, y-5, 190), (89, y+5, 190), 3., m.iron, 16)
        b.pipe((89, y-5.4, 190), (89, y+5.4, 190), 1.96, m.steel, 16)
    b.finish(col, "Raft, feed risers and reaction frame", root)


def _cassette(col, module, m, idle):
    """One replaceable annular segment including its liner, guide rails and vent."""
    b = Batch()
    a = radians(14.9)

    def band(outer, inner, z, h, mat):
        b.ring((0, 0, z), outer, inner, h, mat, 10, -a, a)

    band(79, 42, 204.5, 15., m.dark)
    band(80, 42, 197.2, 2.4, m.steel)
    band(81, 75, 202, 4.8, m.paint)
    band(81, 76, 208, 6, m.iron)
    band(81.2, 76, 211.5, 1.1, m.yellow)
    band(80, 43, 212.26, .62, m.iron)
    band(46, 41.6, 205.7, 3.2, m.throat)
    band(45, 41.1, 208.5, 1.6, m.tile)
    band(44, 41.5, 211.6, 1.43, m.lip)
    for s in (-1, 1):
        b.box((78, 13*s, 208), (7, 8, 8.4), m.steel, bevel=.75)
        b.box((76, 13*s, 212.55), (6, 7.6, .84), m.dark, bevel=.3)
        b.box((60, 10*s, 215.8), (35.4, 3.22, 6.58), m.iron, bevel=.56)
        b.box((60, 10*s, 219.3), (34.5, 2.58, .65), m.chrome, bevel=.22)
        b.box((62, 6.6*s, 213.1), (30, 1.76, 1.36), m.dark, bevel=.35)
        b.box((63, 6.6*s, 213.82), (28, .39, .33), m.cyan)
        # Split ceramic plating leaves the rack teeth and bearing races visible.
        for j in range(3):
            x = 52+j*9.5
            b.box((x, 12.26*s, 215.68), (9.28, 2.45, 6.46), m.paint, bevel=.42)
            b.box((x, 13.2*s, 218.88), (8.6, .6, .23), m.yellow)
        b.box((66, 15*s, 214.2), (16.75, 3.5, 4), m.iron, bevel=.42)
        b.box((67, 15*s, 216.19), (14.7, 2.83, .43), m.snow, bevel=.16)
        for x in (52, 74):
            b.box((x, 12.36*s, 219.), (3.5, 2.25, 2.25), m.steel, bevel=.48)
            b.pipe((x, 11.22*s, 219.76), (x, 13.6*s, 219.76), .66, m.yellow)
        if not idle:
            for j in range(24):
                b.box((46+j*1.24, 8.62*s, 219.), (.57, .73, .79), m.steel)
            for j in range(7):
                x = 62+j*1.74
                b.box((x, 15*s, 216.56), (1, 2.52, .53), m.dark, (0, -.37, 0))
            b.pipe((46, 3*s, 213.2), (77, 3*s, 213.2), .58, m.steel)
            for x in (49, 61, 74):
                b.pipe((x, 3*s, 213.2), (x+1.35, 3*s, 213.2), .77, m.iron)
    b.box((78., 0, 215.), (3.2, 20, 6.4), m.iron, bevel=.5)
    b.box((78., 0, 218.37), (2.7, 16.6, .52), m.snow, bevel=.23)
    b.box((78., 0, 218.74), (1.76, 5.48, .54), m.dark, bevel=.2)
    b.box((78., 0, 219.07), (.94, 4.55, .25), m.lamp)
    for j in range(-3, 4):
        angle = radians(4*j)
        b.box((41.54*cos(angle), 41.54*sin(angle), 205.2),
              (.97, .88, 13.8), m.tile, (0, 0, angle))
        b.box((41.2*cos(angle), 41.2*sin(angle), 212.65),
              (1.38, 2.3, 1.45), m.steel, (0, 0, angle), .26)
    b.pipe((78, 0, 202), (84, 0, 202), 3.14, m.dark, 20)
    b.pipe((84, 0, 200.5), (84, 0, 206), 2.9, m.steel, 20)
    b.ring((84, 0, 206.97), 3.35, 2.34, 2.24, m.iron, 24)
    b.ring((84, 0, 208), 3.46, 2.35, .47, m.yellow, 24)
    b.finish(col, "Socket, arc liner and bleed valve", module)


def _taper(b, left, right, w0, w1, low, high, mat):
    # Widths are half-widths. The narrow ends must fit even with all blades down.
    perimeter = ((left, -w0), (right, -w1), (right, w1), (left, w0))
    bottom = [(x, y, low) for x, y in perimeter]
    top = [(x, y, high) for x, y in perimeter]
    b.face(bottom[::-1], mat)
    b.face(top, mat)
    for j in range(4):
        b.face((bottom[j-1], bottom[j], top[j], top[j-1]), mat)


def _blade(col, truck, m, idle):
    b = Batch()
    _taper(b, -38, -.7, 1.5, 11.04, -1.55, 1.25, m.tile)
    _taper(b, -36.7, -2.4, 1.65, 10.12, .85, 1.62, m.steel)
    _taper(b, -38, -36.67, 1.51, 1.84, -.92, 1.72, m.lip)
    for j in range(5):
        x = -36.48+j*6.72
        w = 1.15+j*1.67
        _taper(b, x, x+6.44, w, w+1.58, 1.44, 2.13, m.iron if j < 2 else m.paint)
        b.box((x+3, 0, 2.17), (5.71, w*.87, .5), m.dark, bevel=.23)
        for s in (-1, 1):
            b.beam((x, s*(w-.47), 2.14), (x+6.3, s*(w+1.06), 2.14),
                   .36, .36, m.lip if j < 3 else m.yellow)
            if not idle and j >= 2:
                for dx in (1., 5.34):
                    p = (x+dx, s*(.57*w+.2*dx))
                    b.pipe((*p, 2.1), (*p, 2.47), .42, m.iron, 8)
                    b.pipe((*p, 2.39), (*p, 2.53), .27, m.chrome, 6)
        for dx in (1.5, 3., 4.5):
            b.box((x+dx, 0, 2.46), (.62, w*.77, .35), m.steel, (0, -.32, 0))
    for s in (-1, 1):
        b.box((-14, 5*s, -1.48), (4.55, 2.6, 3), m.steel, bevel=.5)
        b.pipe((-14, 3.3*s, -1.9), (-14, 6.8*s, -1.9), 1.04, m.iron, 16)
        b.pipe((0, s*6.8, 0), (0, s*8.7, 0), 3.28, m.yellow, 18)
        b.pipe((0, s*8.6, 0), (0, s*11.1, 0), 2.23, m.chrome, 18)
    b.pipe((0, -7, 0), (0, 7, 0), 2.63, m.iron, 20)
    return b.finish(col, "Pivoting refractory leaf", truck)


def _rams(col, parent, m, base, offset, length, radius):
    """Mirrored pair. The rod origin sits at its cross pin in barrel coordinates."""
    barrel, rod = Batch(), Batch()
    for y in (-offset, offset):
        barrel.pipe((0, y, 0), (0, y, length), radius, m.iron, 16)
        for t in (.1, .76, .93):
            barrel.pipe((0, y, length*t), (0, y, length*(t+.07)),
                        radius*1.17, m.yellow if t == .76 else m.steel, 16)
        rod.pipe((0, y, -.84*length), (0, y, 0), .69*radius, m.chrome, 16)
        rod.pipe((0, y, -1.27*radius), (0, y, 0), .97*radius, m.dark, 16)
    tube = barrel.finish(col, "Honed cylinders", parent, base)
    return tube, rod.finish(col, "Telescoping pistons", tube)


def _pose(obj, path, frame, value):
    if frame is None:
        setattr(obj, path, value)
    else:
        key(obj, path, frame, value)


def _stroke(rams, frame, dx, dz):
    tube, rod = rams
    _pose(tube, "rotation_euler", frame, (0, atan2(dx, dz), 0))
    _pose(rod, "location", frame, (0, 0, hypot(dx, dz)))


def _ease(frame, start, end):
    t = min(1., max(0., (frame-start)/(end-start)))
    return t*t*(3-2*t)


def _nozzle(col, module, m, idle, opening, deployed):
    b = Batch()
    for s in (-1, 1):
        b.box((0, 10*s, -1.13), (6.25, 2.74, 3.22), m.iron, bevel=.48)
        b.pipe((0, 8.87*s, 0), (0, 11.26*s, 0), 2.52, m.iron, 16)
        b.pipe((0, 11.24*s, 0), (0, 11.44*s, 0), 1.76, m.steel, 16)
        b.pipe((0, 11.41*s, 0), (0, 11.61*s, 0), .99, m.dark, 8)
        b.box((.55, 5*s, -6.6), (3.6, 3.16, 4.1), m.steel, bevel=.61)
        b.pipe((0, 3*s, -7.2), (0, 7*s, -7.2), 1.5, m.dark)
    b.box((1.16, 0, -4.32), (2.84, 22, 2.4), m.iron, bevel=.47)
    truck = b.finish(col, "Nozzle rack carriage", module)
    leaf = _blade(col, truck, m, idle)
    rams = _rams(col, truck, m, (0, 0, -7.2), 5, 11., 1.1)
    # Withdraw first so the induction rings are exposed before thrust deflection.
    for frame in range(opening, 185) if opening else (None,):
        slide = _ease(frame, opening, opening+20) if opening else float(deployed)
        angle = _ease(frame, opening+14, 184) if opening else float(deployed)
        theta = radians(-3.5 + 40*angle)
        _pose(truck, "location", frame, (46+27*slide, 0, 222))
        _pose(leaf, "rotation_euler", frame, (0, theta, 0))
        # Rotate the cross pin (-14, -1.9) around the trunnion in the radial plane.
        _stroke(rams, frame, -14*cos(theta)-1.9*sin(theta),
                7.2 + 14*sin(theta)-1.9*cos(theta))


def _latches(col, root, m, seat):
    b = Batch()
    for s in (-1, 1):
        y = s*13
        b.box((0, y, 12.6), (4.4, 5.62, 26.4), m.iron, bevel=.67)
        b.box((2.27, y, 16.2), (1.34, 5., 20.4), m.paint, bevel=.46)
        b.box((-1, y, 27.1), (7.2, 6.26, 3.4), m.yellow, bevel=.55)
        b.box((2.9, y, 21.8), (1.4, 4.3, 1.22), m.dark, bevel=.38)
        b.box((3.61, y, 21.8), (.22, 3.7, .59), m.amber)
        b.pipe((2, y-3.6, 12), (2, y+3.6, 12), 1.91, m.steel, 16)
        b.pipe((2, y-4., 12), (2, y+4., 12), 1.28, m.dark, 16)
    dogs = b.finish(col, "Twin hold-down hooks", root, (89, 0, 190))
    rams = _rams(col, root, m, (106, 0, 171), 13, 22., 1.91)
    for frame in range(seat, seat+13) if seat else (None,):
        u = _ease(frame, seat, seat+12) if seat else 1.
        theta = radians(32-49*u)
        _pose(dogs, "rotation_euler", frame, (0, theta, 0))
        _stroke(rams, frame, -17+2*cos(theta)+12*sin(theta),
                19-2*sin(theta)+12*cos(theta))


def _derrick(col, root, m, bearing):
    """Slewing frame faces the lifting block centered at local (63, 0)."""
    x, y = 198*cos(bearing), 198*sin(bearing)
    reach = hypot(63-x, y)
    b = Batch()
    corners = ((1, 1), (1, -1), (-1, -1), (-1, 1))

    def mast(j, k):
        span = 18-10*j/14
        u, v = corners[k]
        return (u*span, v*span, 15*j)

    for k, (u, v) in enumerate(corners):
        b.box((u*18, v*18, 2), (13, 13, 11), m.casting, bevel=1)
        b.beam(mast(0, k), mast(14, k), 3.2, 3.2, m.iron)
        for j in range(14):
            b.beam(mast(j, k), mast(j, k-1), 1.15, 1.15, m.iron)
            b.beam(mast(j, k-j%2), mast(j+1, k-1+j%2), 1.54, 1.54,
                   m.yellow if 9 <= j < 12 else m.steel)
    for j in (4, 8, 12, 14):
        size = 42-20*j/14
        b.box((0, 0, 15*j), (size, size, 2.4), m.iron, bevel=.45)
        b.box((0, 0, 15*j+1.27), (size-.26, size-.26, .44), m.snow)
        for s in (-1, 1):
            b.box((0, s*size*.5, 15*j), (4, .3, .92), m.amber)
    b.pipe((0, 0, 210), (0, 0, 216), 11., m.dark, 24)
    b.ring((0, 0, 214.5), 12, 10, 1.2, m.yellow, 24)
    b.box((-18, 0, 217.8), (63, 21, 5.2), m.iron, bevel=.92)
    for j in range(4):
        b.box((-41, 0, 222.6+j*4.35), (16, 25, 4.16), m.casting, bevel=.54)
    b.box((-41, 0, 237.92), (15.34, 24.33, .74), m.snow)
    for s in (-1, 1):
        b.box((3, 9*s, 224), (13, 6, 8), m.paint, bevel=.72)
        b.box((5, 9*s, 225.3), (10, 6.2, 3.3), m.glass, bevel=.3)
        b.box((9.6, 9*s, 222.5), (.46, 4, .56), m.lamp)
        # A-frame and backstays carry bending loads to the counterweight stack.
        head = (-13, s*5, 287)
        b.beam((2, 8*s, 219), head, 2, 2, m.yellow)
        b.beam((-29, 8*s, 218), head, 2, 2, m.iron)
        b.pipe(head, (-45, 10*s, 237), .66, m.steel)
        for t in (.48, .92):
            b.pipe(head, (t*reach, s*4, 230+65*t), .46, m.dark, 8)
    b.pipe((-13, -7, 287), (-13, 7, 287), 2.16, m.iron)
    b.box((-13, 0, 289.36), (2, 4., .9), m.amber)

    def jib(j, k):
        u, v = corners[k]
        return (reach*j/16, 4*u, 224+65*j/16+5.7*v)

    for k in range(4):
        b.beam(jib(0, k), jib(16, k), 1.5, 1.5, m.yellow)
        for j in range(16):
            b.beam(jib(j, k), jib(j, k-1), .78, .78, m.iron)
            b.beam(jib(j, k-j%2), jib(j+1, k-1+j%2), .86, .86, m.steel)
    b.box((reach, 0, 288.6), (8, 11, 13), m.iron, bevel=.94)
    b.pipe((reach, -6, 285), (reach, 6, 285), 3.61, m.yellow, 20)
    b.pipe((reach, -6.34, 285), (reach, 6.34, 285), 2.34, m.dark, 20)
    b.box((reach, 0, 295.26), (3, 4, .6), m.amber)
    b.finish(col, "Erection derrick", root, (x, y, 0), (0, 0, atan2(-y, 63-x)))


def _install(col, root, module, m, bearing, height, seat):
    _derrick(col, root, m, bearing)
    b, lines = Batch(), Batch()
    b.box((63, 0, 236), (8, 8, 4.5), m.iron, bevel=.53)
    b.pipe((63, -4.32, 236), (63, 4.32, 236), 2.35, m.yellow, 18)
    for s in (-1, 1):
        b.box((63, s*12.36, 228.5), (24.34, 2.24, 3), m.yellow, bevel=.23)
        b.box((63, s*12.36, 230.02), (24, 1.7, .38), m.steel)
        b.box((63, s*13.54, 228.5), (3.1, .25, .61), m.amber)
        for x in (52, 74):
            b.pipe((x, s*12.36, 220.36), (x, s*12.36, 228), .43, m.steel)
            b.box((x, s*12.36, 221.2), (1.7, 2.4, 2.48), m.dark, bevel=.28)
            b.pipe((x, s*12.36, 230), (63, s*2, 235.82), .44, m.steel)
        for x in (-1.72, 1.72):
            lines.pipe((x, s*2.5, 0), (x, s*2.5, -1), .27, m.dark, 8)
    for x in (52, 63, 74):
        b.box((x, 0, 228.5), (1.63, 25., 2.1), m.iron)
    spreader = b.finish(col, "Four-point spreader", root)
    ropes = lines.finish(col, "Variable drop reeving", root, (63, 0, 285))
    # The shot begins mid-descent. Brake into the seat, wait for both dogs, then
    # hoist the unloaded spreader. The rope length follows the lower sheave block.
    for frame in range(55, 109):
        t = min(1., (frame-55)/(seat-55))
        load = height*(1-t)**2*(1+.68*t)
        if frame <= seat:
            key(module, "location", frame, (0, 0, load))
        free = max(0., (frame-seat-12)/(108-seat-12))
        lift = load+13*free**1.6
        key(spreader, "location", frame, (0, 0, lift))
        key(ropes, "scale", frame, (1, 1, 48-lift))


def build(col, mode):
    idle, fire = mode in ("idle", "aloft"), mode == "fire"
    m = _alloys(fire)
    _vessel(col, m)
    # Sector index, crane bearing (world degrees), starting clearance, contact frame.
    lifts = {8: (-187, 35, 85), 10: (-21, 29, 89), 4: (44, 22, 87)}
    for sector in range(12):
        azimuth = sector*pi/6
        root = empty(col, f"Radial frame {sector+1:02}")
        root.rotation_euler = (0, 0, azimuth)
        _pylon(col, root, m, idle)
        module = empty(col, "Removable crown arc", parent=root)
        _cassette(col, module, m, idle)
        _nozzle(col, module, m, idle, 155+sector%3 if fire else None, mode == "aloft")
        seat = None
        if mode == "lift" and sector in lifts:
            bearing, height, seat = lifts[sector]
            _install(col, root, module, m, radians(bearing)-azimuth, height, seat)
        _latches(col, root, m, seat)
