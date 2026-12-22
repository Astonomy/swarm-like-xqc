"""Citadel engines.

Hero launch engine at (0,0), three lattice lifting cranes, the crown
assembly (lowered onto the drum over f45-84, lock shoes clamping f76-90),
the segmented refractory iris at z215 opening f132-166 with extending
hydraulic rams, hot concentric vane layers warming f126-170, and eight
simplified satellite engines sharing one linked mesh.

Depends only on the kit contract (Batch, empty, key, light, linear,
surface). Z up, metres, radians, linear RGB.
"""

import math

import bpy

from kit import Batch, empty, key, light, linear, surface

TAU = math.tau

# Hero dimensions from PLAN.md.
FOOT_R = 122.0
CROWN_OUT_R = 74.0
CROWN_IN_R = 43.0
CROWN_BASE_Z = 186.0
CROWN_LIP_Z = 224.0
CROWN_LIFT = 95.0

# Crane ring, north side only so the southern shot4 sightline stays clear.
CRANE_ANGLES = (math.radians(50.0), math.radians(90.0), math.radians(130.0))
CRANE_R = 100.0
CRANE_TOP_Z = 358.0
JIB_REACH = 30.0          # mast at r100, jib tip over r70 attach lugs
CROWN_ATTACH_Z = 218.0    # top of crown lugs

# Iris: leaves hinge at the inner edge, flip up and outward.
LEAF_COUNT = 10
LEAF_HINGE_R = 40.0
LEAF_LEN = 36.0
LEAF_Z = 225.0
LEAF_OPEN = 1.53
RAM_BASE_R = 67.0
RAM_BASE_Z = 229.0
RAM_ATTACH_D = -16.0

# Vane layers (z of ring base, first warm frame, peak warm frame).
VANE_LAYERS = ((188.0, 126.0, 150.0), (196.0, 134.0, 158.0), (204.0, 142.0, 166.0))
VANE_IN_R = 36.0          # nothing citadel-built inside r<35
VANE_OUT_R = 42.0

SATELLITE_AXES = (
    (-740.0, 410.0), (685.0, 525.0), (-370.0, 1160.0), (420.0, 1480.0),
    (-1310.0, 1240.0), (1340.0, 1510.0), (-920.0, 2080.0), (1110.0, 2300.0),
)


def _aim_x(v):
    """Euler XYZ tuple that points local +X along vector v."""
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    uz = max(-1.0, min(1.0, v[2] / length))
    return (0.0, -math.asin(uz), math.atan2(v[1], v[0]))


def _clone(col, proto, name):
    """Extra object sharing the prototype mesh data."""
    obj = bpy.data.objects.new(name, proto.data)
    col.objects.link(obj)
    return obj


def _key_socket(mat, frame, value):
    """Keyframe the Principled emission strength of a kit-made material."""
    nt = mat.node_tree
    if nt is None:
        return
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            sock = n.inputs['Emission Strength']
            sock.default_value = value
            sock.keyframe_insert(data_path='default_value', frame=frame)
            return


def _key_light(obj, frame, value):
    """Keyframe a light's energy natively on its light datablock."""
    data = obj.data
    data.energy = value
    data.keyframe_insert(data_path='energy', frame=frame)


def _crown(col, p):
    """Crown assembly parented to one animated root, plus the static drum."""
    steel, dark, concrete = p['steel'], p['dark'], p['concrete']
    root = empty(col, 'crown_root')
    root.location = (0.0, 0.0, CROWN_LIFT)
    key(root, 'location', 45, (0.0, 0.0, CROWN_LIFT))
    key(root, 'location', 84, (0.0, 0.0, 0.0))

    b = Batch()
    b.ring((0.0, 0.0, 192.0), 66.0, 78.0, 12.0, steel, n=64)      # z186-198
    b.ring((0.0, 0.0, 204.0), 60.0, 76.0, 12.0, steel, n=64)      # z198-210
    b.ring((0.0, 0.0, 214.0), 52.0, CROWN_OUT_R, 8.0, steel, n=64)  # z210-218
    b.ring((0.0, 0.0, 221.0), CROWN_IN_R, CROWN_OUT_R, 6.0, dark, n=64)  # lip z218-224
    b.ring((0.0, 0.0, 187.0), 64.0, 82.0, 2.0, concrete, n=64)    # seat deck z186-188
    for i in range(12):
        th = TAU * i / 12.0
        b.beam((77.0 * math.cos(th), 77.0 * math.sin(th), 190.0),
               (73.0 * math.cos(th), 73.0 * math.sin(th), 222.0), 2.0, 3.0, dark)
    for th in CRANE_ANGLES:
        b.box((70.0 * math.cos(th), 70.0 * math.sin(th), 216.0),
              (4.0, 3.0, 4.0), dark, rz=th)
    for i in range(LEAF_COUNT):
        th = TAU * i / LEAF_COUNT
        b.box((RAM_BASE_R * math.cos(th), RAM_BASE_R * math.sin(th), 226.5),
              (5.0, 4.0, 6.0), p['amber'], rz=th)
        b.box((42 * math.cos(th), 42 * math.sin(th), 224),
              (6, 23, 2), steel, rz=th)
    for i in range(80):
        th = TAU*i/80
        for r, w, h, mat in [(51, 10, 2, steel), (60, 5, 1, p['paint']),
                             (71, 4, 2.5, p['amber'] if i % 8 == 4 else steel)]:
            b.box((r*math.cos(th), r*math.sin(th), 224+h/2), (w, r*0.072, h), mat, th)
        for r in (48, 54, 71):
            x,y = r*math.cos(th), r*math.sin(th)
            b.rod((x,y,225.8), (x,y,226.8), 0.43, dark, n=6)
    b.ring((0,0,224.4), 64, 64.7, 1.0, p['silver'], n=120)
    b.finish(col, 'crown_body', parent=root)
    return root


def _iris_leaves(col, p, root):
    """Ten hinged refractory leaves with extending hydraulic rams."""
    dark, silver = p['dark'], p['silver']
    leaf_mat = surface('citadel_leaf', (0.34, 0.30, 0.27), 0.4, 0.65)

    hinges = []
    for i in range(LEAF_COUNT):
        th = TAU * i / LEAF_COUNT
        e = empty(col, 'iris_hinge_%d' % i, parent=root)
        e.location = (0.0, 0.0, LEAF_Z)
        e.rotation_euler = (0.0, 0.0, th)
        hinges.append(e)

    b = Batch()
    outline = [(-LEAF_LEN,-1.16), (0,-12.45), (0,12.45), (-LEAF_LEN,1.16)]
    b.mesh([(x,y,z) for z in (-0.7,0.7) for x,y in outline],
           [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], leaf_mat)
    b.rod((0,-12.5,0), (0,12.5,0), 1.0, silver, n=12)
    for i in range(1, 9):
        b.box((-4*i,0,0.81), (1.4, (40-4*i)*0.52, 0.28), dark)
    b.box((RAM_ATTACH_D, 0, 1.5), (3.5, 2.6, 1.9), silver)
    proto = b.finish(col, 'iris_leaf_0', parent=hinges[0])
    proto.location = (LEAF_HINGE_R, 0.0, 0.0)
    leaves = [proto]
    for i in range(1, LEAF_COUNT):
        leaf = _clone(col, proto, 'iris_leaf_%d' % i)
        leaf.parent = hinges[i]
        leaf.location = (LEAF_HINGE_R, 0.0, 0.0)
        leaves.append(leaf)

    for i, leaf in enumerate(leaves):
        th = TAU * i / LEAF_COUNT
        f0 = 132.0 + 0.8 * i
        f1 = 158.0 + 0.8 * i
        key(leaf, 'rotation_euler', f0, (0.0, 0.0, 0.0))
        key(leaf, 'rotation_euler', f1, (0.0, LEAF_OPEN, 0.0))
        linear(leaf)

        bs = Batch()
        bs.rod((0.0, 0.0, 0.0), (16.0, 0.0, 0.0), 0.9, dark, n=8)
        sleeve = bs.finish(col, 'iris_ram_sleeve_%d' % i, parent=root)
        sleeve.location = (RAM_BASE_R * math.cos(th), RAM_BASE_R * math.sin(th),
                           RAM_BASE_Z)

        br = Batch()
        br.rod((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), 0.5, silver, n=8)
        rod = br.finish(col, 'iris_ram_rod_%d' % i, parent=sleeve)
        for j in range(14):
            a = LEAF_OPEN*j/13
            r = LEAF_HINGE_R + RAM_ATTACH_D*math.cos(a) + 1.5*math.sin(a) - RAM_BASE_R
            z = LEAF_Z - RAM_ATTACH_D*math.sin(a) + 1.5*math.cos(a) - RAM_BASE_Z
            v = (r*math.cos(th), r*math.sin(th), z)
            key(sleeve, 'rotation_euler', f0+2*j, _aim_x(v))
            key(rod, 'scale', f0+2*j, (math.hypot(r,z), 1, 1))
        linear(sleeve)
        linear(rod)


def _vanes(col, p, root):
    """Deep concentric hot vane layers warming sequentially."""
    for j, (z0, f0, f1) in enumerate(VANE_LAYERS):
        mat = surface('iris_vane_%d' % j, (1.0, 0.45, 0.15), 0.2, 0.6, emission=1.0)
        _key_socket(mat, f0, 0.0)
        _key_socket(mat, f1, 3.5)
        b = Batch()
        b.ring((0.0, 0.0, z0 + 2.5), VANE_IN_R, VANE_OUT_R, 5.0, mat, n=48)
        for i in range(18):
            th = TAU * i / 18.0
            rm = (VANE_IN_R + VANE_OUT_R) / 2.0
            b.box((rm * math.cos(th), rm * math.sin(th), z0 + 2.5),
                  (VANE_OUT_R - VANE_IN_R, 0.8, 5.0), mat, rz=th)
        b.finish(col, 'iris_vanes_%d' % j, parent=root)
        lt = light(col, 'iris_glow_%d' % j, 'POINT', (0.0, 0.0, z0 + 2.5),
                   (1.0, 0.55, 0.25), 0.0)
        _key_light(lt, f0, 0.0)
        _key_light(lt, f1, 2500.0)


def _hero_body(col, p):
    """Fluted tapered drum mountain with splayed buttresses."""
    steel, dark, concrete, paint, rust, snow, lamp = (
        p['steel'], p['dark'], p['concrete'], p['paint'],
        p['rust'], p['snow'], p['lamp'])

    b = Batch()
    b.ring((0.0, 0.0, 3.0), 96.0, FOOT_R, 6.0, concrete, n=64)
    b.rod((0.0, 0.0, 0.0), (0.0, 0.0, 30.0), 122.0, steel, n=48, r2=112.0)
    b.rod((0.0, 0.0, 30.0), (0.0, 0.0, 70.0), 110.0, steel, n=48, r2=98.0)
    b.rod((0.0, 0.0, 70.0), (0.0, 0.0, 110.0), 96.0, steel, n=48, r2=88.0)
    b.rod((0.0, 0.0, 110.0), (0.0, 0.0, 150.0), 86.0, steel, n=48, r2=80.0)
    b.rod((0.0, 0.0, 150.0), (0.0, 0.0, 186.0), 78.0, steel, n=48, r2=76.0)
    b.finish(col, 'hero_drums')

    b = Batch()
    for i in range(8):
        th = TAU * i / 8.0
        b.beam((124.0 * math.cos(th), 124.0 * math.sin(th), 6.0),
               (92.0 * math.cos(th), 92.0 * math.sin(th), 110.0),
               7.0, 12.0, concrete)
    for deg in (20.0, 340.0):
        th = math.radians(deg)
        b.beam((124.0 * math.cos(th), 124.0 * math.sin(th), 6.0),
               (94.0 * math.cos(th), 94.0 * math.sin(th), 96.0),
               6.0, 10.0, concrete)
    b.finish(col, 'hero_buttresses')

    # Fluting ribs, omitted across the diagonal void wedge 200-260 deg.
    b = Batch()
    for i in range(24):
        th = TAU * i / 24.0
        deg = math.degrees(th) % 360.0
        if 200.0 <= deg <= 260.0:
            continue
        b.beam((121.0 * math.cos(th), 121.0 * math.sin(th), 6.0),
               (81.0 * math.cos(th), 81.0 * math.sin(th), 180.0),
               2.5, 4.0, steel)
    b.finish(col, 'hero_fluting')

    # Short spans follow the curved shell. Each landing ties into a drum.
    b = Batch()
    levels = ((0, 128), (30, 120), (70, 106), (110, 97), (150, 89), (183, 84))
    for sector in (227, 282, 319):
        def node(z, r, angle):
            a = math.radians(sector + angle)
            return (r * math.cos(a), r * math.sin(a), z)

        for z, r in levels:
            b.box(node(z + 0.5, r - 4, 0), (14, 0.34*r, 1.4), dark, math.radians(sector))
            b.box(node(z + 1.36, r - 1, 0), (8, 0.32*r, 0.34), snow, math.radians(sector))
            for side in (-8, 8):
                th = math.radians(sector + side)
                b.box(node(z + 1, r, side), (5, 4.2, 4), steel, th)
                b.box(node(z + 1, r + 2.55, side), (0.3, 3, 0.67), lamp, th)
        for k, ((z, r), (top, end)) in enumerate(zip(levels, levels[1:])):
            for side in (-8, 8):
                b.beam(node(z, r, side), node(top, end, side), 2.3, 3.2, dark)
                b.beam(node(z, r, side), node(top, end, -side), 1.05, 1.25, steel)
            for offset, mat in ((-3, rust), (0, p['silver']), (3, steel)):
                a, c = node(z, r+2, offset), node(top, end+2, offset)
                b.rod(a, c, 1.22, mat)
                for t in (0.19, 0.82):
                    joint = tuple(x + (y-x)*t for x, y in zip(a, c))
                    b.ring(joint, 0.76, 1.57, 1.0, p['amber'] if k == 0 else dark, 12)
    for deg in (30.0, 170.0, 310.0):
        th = math.radians(deg)
        dth = math.radians(6.0)
        b.rod((88.0 * math.cos(th - dth), 88.0 * math.sin(th - dth), 148.0),
              (78.0 * math.cos(th + dth), 78.0 * math.sin(th + dth), 186.0),
              0.7, dark, n=6)
        b.rod((88.0 * math.cos(th + dth), 88.0 * math.sin(th + dth), 148.0),
              (78.0 * math.cos(th - dth), 78.0 * math.sin(th - dth), 186.0),
              0.7, dark, n=6)
    b.finish(col, 'hero_void_trusses')

    # Offset service tower and clustered external pipe bundles (asymmetry).
    b = Batch()
    th = math.radians(25.0)
    tx, ty = 106.0 * math.cos(th), 106.0 * math.sin(th)
    b.box((tx, ty, 47.0), (8.0, 8.0, 94.0), paint, rz=th)
    b.box((tx, ty, 97.0), (10.0, 10.0, 6.0), dark, rz=th)
    for deg in (338.0, 345.0, 352.0, 359.0, 6.0):
        ph = math.radians(deg)
        b.rod((119.0 * math.cos(ph), 119.0 * math.sin(ph), 10.0),
              (80.0 * math.cos(ph), 80.0 * math.sin(ph), 170.0), 1.1, rust, n=8)
    b.finish(col, 'hero_tower_pipes')

    # Catwalk decks with snow, fine rails, stanchions and access lights.
    b = Batch()
    decks = ((30.0, 100.0, 116.0), (70.0, 86.0, 102.0),
             (110.0, 76.0, 92.0), (150.0, 68.0, 84.0))
    for z, ri, ro in decks:
        b.ring((0.0, 0.0, z + 0.6), ri, ro, 1.2, concrete, n=48)
        b.ring((0.0, 0.0, z + 1.35), ri + 0.5, ro - 0.5, 0.3, snow, n=48)
        for hz in (z + 2.2, z + 2.8):
            b.ring((0.0, 0.0, hz), ro + 0.9, ro + 1.1, 0.12, dark, n=32)
        for i in range(16):
            th = TAU * i / 16.0
            x, y = (ro + 1.0) * math.cos(th), (ro + 1.0) * math.sin(th)
            b.rod((x, y, z + 1.2), (x, y, z + 2.8), 0.09, dark, n=6)
        for i in range(6):
            th = TAU * i / 6.0 + 0.2
            b.box(((ro - 1.0) * math.cos(th), (ro - 1.0) * math.sin(th), z + 1.8),
                  (0.5, 0.5, 0.5), lamp, rz=th)
    b.finish(col, 'hero_catwalks')


def _cranes(col, p):
    """Three lattice lifting cranes with taut cables that pay out f45-84."""
    dark, amber, concrete = p['dark'], p['amber'], p['concrete']
    b = Batch()
    b.box((0.0, 0.0, 2.0), (7.0, 7.0, 4.0), concrete)
    corners = ((2.2, 2.2), (-2.2, 2.2), (-2.2, -2.2), (2.2, -2.2))
    tops = ((1.2, 1.2), (-1.2, 1.2), (-1.2, -1.2), (1.2, -1.2))
    for (cx, cy), (txx, tyy) in zip(corners, tops):
        b.rod((cx, cy, 0.0), (txx, tyy, 356.0), 0.5, dark, n=8)
    for k in range(9):
        z = 20.0 + 40.0 * k
        w = 2.2 - 1.0 * z / 356.0
        pts = ((w, w), (-w, w), (-w, -w), (w, -w))
        z2 = z + 40.0
        w2 = 2.2 - 1.0 * z2 / 356.0
        pts2 = ((w2, w2), (-w2, w2), (-w2, -w2), (w2, -w2))
        for m in range(4):
            x0, y0 = pts[m]
            x1, y1 = pts[(m + 1) % 4]
            b.rod((x0, y0, z), (x1, y1, z), 0.28, dark, n=6)
            if k < 8:
                x2, y2 = pts2[(m + 1) % 4]
                b.rod((x0, y0, z), (x2, y2, z2), 0.24, dark, n=6)
    b.beam((0.0, 0.0, 354.0), (JIB_REACH, 0.0, CRANE_TOP_Z), 1.6, 1.6, amber)
    b.rod((0.0, 0.0, 354.0), (-12.0, 0.0, 356.0), 0.4, dark, n=6)
    proto = b.finish(col, 'lift_crane_0')
    for i, th in enumerate(CRANE_ANGLES):
        obj = proto if i == 0 else _clone(col, proto, 'lift_crane_%d' % i)
        obj.location = (CRANE_R * math.cos(th), CRANE_R * math.sin(th), 0.0)
        obj.rotation_euler = (0.0, 0.0, th + math.pi)

    # Cables hang from the jib tips over the crown lugs, vertical, paying out.
    len0 = CRANE_TOP_Z - (CROWN_ATTACH_Z + CROWN_LIFT)
    len1 = CRANE_TOP_Z - CROWN_ATTACH_Z
    for i, th in enumerate(CRANE_ANGLES):
        cb = Batch()
        cb.rod((0.0, 0.0, 0.0), (0.0, 0.0, -1.0), 0.35, dark, n=6)
        c = cb.finish(col, 'lift_cable_%d' % i)
        c.location = ((CRANE_R - JIB_REACH) * math.cos(th),
                      (CRANE_R - JIB_REACH) * math.sin(th), CRANE_TOP_Z)
        key(c, 'scale', 45, (1.0, 1.0, len0))
        key(c, 'scale', 84, (1.0, 1.0, len1))


def _shoes(col, p):
    """Lock shoes sliding from the drum to clamp the crown skirt, f76-90."""
    b = Batch()
    b.box((0.0, 0.0, 0.0), (5.0, 4.0, 6.0), p['amber'])
    proto = b.finish(col, 'lock_shoe_0')
    for i in range(4):
        th = math.pi / 4.0 + i * math.pi / 2.0
        obj = proto if i == 0 else _clone(col, proto, 'lock_shoe_%d' % i)
        obj.rotation_euler = (0.0, 0.0, th)
        r0, r1 = 86.0, 78.6
        obj.location = (r0 * math.cos(th), r0 * math.sin(th), 192.0)
        key(obj, 'location', 76, (r0 * math.cos(th), r0 * math.sin(th), 192.0))
        key(obj, 'location', 90, (r1 * math.cos(th), r1 * math.sin(th), 192.0))
        linear(obj)


def _satellites(col, p):
    """Eight simplified engines sharing one linked mesh, throats open."""
    steel, dark, concrete = p['steel'], p['dark'], p['concrete']
    b = Batch()
    b.ring((0.0, 0.0, 2.5), 38.0, 50.0, 5.0, concrete, n=48)
    b.rod((0.0, 0.0, 0.0), (0.0, 0.0, 14.0), 50.0, steel, n=32, r2=45.0)
    b.rod((0.0, 0.0, 14.0), (0.0, 0.0, 40.0), 45.0, steel, n=32, r2=38.0)
    b.rod((0.0, 0.0, 40.0), (0.0, 0.0, 62.0), 38.0, steel, n=32, r2=33.0)
    b.ring((0.0, 0.0, 67.0), 20.0, 33.0, 10.0, steel, n=48)
    b.ring((0.0, 0.0, 78.0), 17.0, 30.0, 12.0, dark, n=48)
    for i in range(6):
        th = TAU * i / 6.0
        b.beam((51.0 * math.cos(th), 51.0 * math.sin(th), 4.0),
               (36.0 * math.cos(th), 36.0 * math.sin(th), 50.0), 4.0, 7.0, concrete)
    b.ring((0.0, 0.0, 15.0), 44.0, 47.0, 0.8, dark, n=32)
    for z, r in ((40, 39), (62, 34), (73, 33)):
        b.ring((0, 0, z), r-3, r+1, 1.35, dark, n=48)
        b.ring((0, 0, z+0.86), r-2, r+0.9, 0.4, p['snow'], n=48)
    for i in range(18):
        a = TAU*i/18
        x, y = math.cos(a), math.sin(a)
        b.rod((47*x, 47*y, 15), (34*x, 34*y, 63), 0.72, dark, n=8)
        b.box((34*x, 34*y, 72.8), (0.8, 2, 0.62), p['lamp'], a)
    proto = b.finish(col, 'satellite_engine_0')
    for i, (x, y) in enumerate(SATELLITE_AXES):
        obj = proto if i == 0 else _clone(col, proto, 'satellite_engine_%d' % (i + 1))
        obj.scale = (2.45, 2.45, 224/84)
        obj.location = (x, y, 0.0)


def build(col, p):
    """Build every citadel engine into collection col using materials p."""
    root = _crown(col, p)
    _iris_leaves(col, p, root)
    _vanes(col, p, root)
    _hero_body(col, p)
    _cranes(col, p)
    _shoes(col, p)
    _satellites(col, p)
