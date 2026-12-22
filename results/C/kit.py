"""Frostline shared kit: batched geometry, shared materials, scene helpers.

Blender 5.3. Geometry helpers append into a Batch and finish() emits exactly
one mesh object. Materials are built through node trees per API.md (no
use_nodes). All vectors are XYZ tuples, sizes are full extents, Z up.
"""
import math

import bpy
from bpy_extras.anim_utils import animdata_get_channelbag_for_assigned_slot

# ------------------------------------------------------------------ vectors

def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _len(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    length = _len(a)
    if length < 1e-12:
        raise ValueError("zero-length direction vector")
    return (a[0] / length, a[1] / length, a[2] / length)


def _frame(direction):
    """Orthonormal (w, u) for an axis: w horizontal-transverse, u = dir x w.

    Falls back to a fixed horizontal reference for vertical axes so the basis
    stays finite for any direction.
    """
    d = _norm(direction)
    w = _cross((0.0, 0.0, 1.0), d)
    if _len(w) < 1e-6:
        w = (1.0, 0.0, 0.0)
    w = _norm(w)
    u = _norm(_cross(d, w))
    return w, u


# ------------------------------------------------------------- box / beam

_BOX_CORNERS = ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))
_BOX_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
              (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3))


def _box_geom(center, size, rz):
    c = tuple(float(v) for v in center)
    s = tuple(float(v) for v in size)
    ca, sa = math.cos(rz), math.sin(rz)
    verts = []
    for x, y, z in _BOX_CORNERS:
        px, py = x * s[0] * 0.5, y * s[1] * 0.5
        verts.append((c[0] + px * ca - py * sa,
                      c[1] + px * sa + py * ca,
                      c[2] + z * s[2] * 0.5))
    return verts, list(_BOX_FACES)


def _beam_geom(a, b, width, depth):
    """Rectangular beam between endpoints; width horizontal-transverse."""
    a = tuple(float(v) for v in a)
    b = tuple(float(v) for v in b)
    w, u = _frame(_sub(b, a))
    hw, hd = width * 0.5, depth * 0.5
    verts = []
    for p in (a, b):
        for sw, su in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(_add(p, _add(_mul(w, sw * hw), _mul(u, su * hd))))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return verts, faces


# ------------------------------------------------------------------- rod

def _rod_geom(a, b, radius, n, r2):
    a = tuple(float(v) for v in a)
    b = tuple(float(v) for v in b)
    w, u = _frame(_sub(b, a))
    rb = radius if r2 is None else r2
    verts = []
    for center, rad in ((a, radius), (b, rb)):
        for i in range(n):
            t = 2.0 * math.pi * i / n
            radial = _add(_mul(w, math.cos(t)), _mul(u, math.sin(t)))
            verts.append(_add(center, _mul(radial, rad)))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(n, 2 * n)))
    return verts, faces


# ------------------------------------------------------------------ ring

def _ring_geom(center, inner, outer, height, n):
    c = tuple(float(v) for v in center)
    zb, zt = c[2] - height * 0.5, c[2] + height * 0.5
    verts = []
    for radius, z in ((outer, zb), (outer, zt), (inner, zb), (inner, zt)):
        for i in range(n):
            t = 2.0 * math.pi * i / n
            verts.append((c[0] + radius * math.cos(t),
                          c[1] + radius * math.sin(t), z))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))                 # outer wall
        faces.append((2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j))  # inner
        faces.append((n + j, 3 * n + j, 3 * n + i, n + i))           # top
        faces.append((j, i, 2 * n + i, 2 * n + j))                   # bottom
    return verts, faces


# ------------------------------------------------------------------ ball

def _ball_geom(center, radii, n):
    c = tuple(float(v) for v in center)
    rx, ry, rz = (float(v) for v in radii)
    m = max(2, n // 2)
    verts = [(c[0], c[1], c[2] + rz)]
    for j in range(1, m):
        phi = math.pi * j / m
        sp, cp = math.sin(phi), math.cos(phi)
        for i in range(n):
            t = 2.0 * math.pi * i / n
            verts.append((c[0] + rx * sp * math.cos(t),
                          c[1] + ry * sp * math.sin(t),
                          c[2] + rz * cp))
    verts.append((c[0], c[1], c[2] - rz))
    bottom = 1 + (m - 1) * n
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((0, 1 + i, 1 + j))
    for band in range(1, m - 1):
        a0, b0 = 1 + (band - 1) * n, 1 + band * n
        for i in range(n):
            k = (i + 1) % n
            faces.append((a0 + i, b0 + i, b0 + k, a0 + k))
    last = 1 + (m - 2) * n
    for i in range(n):
        j = (i + 1) % n
        faces.append((bottom, last + j, last + i))
    return verts, faces


# ----------------------------------------------------------------- Batch

class Batch:
    """Accumulates geometry for one mesh object. finish() emits it once;
    use a fresh Batch for the next object."""

    def __init__(self):
        self._verts = []
        self._faces = []
        self._mats = []
        self._mat_index = {}

    def _append(self, verts, faces, mat):
        base = len(self._verts)
        self._verts.extend(verts)
        if mat not in self._mat_index:
            self._mat_index[mat] = len(self._mats)
            self._mats.append(mat)
        mi = self._mat_index[mat]
        for f in faces:
            self._faces.append((tuple(base + i for i in f), mi))

    def box(self, center, size, mat, rz=0.0):
        self._append(*_box_geom(center, size, rz), mat)

    def beam(self, a, b, width, depth, mat):
        self._append(*_beam_geom(a, b, width, depth), mat)

    def rod(self, a, b, radius, mat, n=12, r2=None):
        self._append(*_rod_geom(a, b, radius, n, r2), mat)

    def ring(self, center, inner, outer, height, mat, n=64):
        self._append(*_ring_geom(center, inner, outer, height, n), mat)

    def ball(self, center, radii, mat, n=12):
        self._append(*_ball_geom(center, radii, n), mat)

    def mesh(self, verts, faces, mat):
        verts = [tuple(v) for v in verts]
        out = []
        for f in faces:
            f = tuple(int(i) for i in f)
            for i in f:
                if i < 0 or i >= len(verts):
                    raise ValueError("face index out of range: %d" % i)
            out.append(f)
        self._append(verts, out, mat)

    def finish(self, col, name, parent=None):
        if not self._verts:
            raise ValueError("Batch is empty, nothing to finish")
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self._verts, [], [f for f, _ in self._faces])
        mesh.validate()
        mesh.update()
        for m in self._mats:
            mesh.materials.append(m)
        for poly, (_, mi) in zip(mesh.polygons, self._faces):
            poly.material_index = mi
        obj = bpy.data.objects.new(name, mesh)
        if parent is not None:
            obj.parent = parent
        col.objects.link(obj)
        return obj


# ------------------------------------------------------------- helpers

def empty(col, name, parent=None):
    """Linked empty object, returns it."""
    obj = bpy.data.objects.new(name, None)
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    return obj


def key(obj, path, frame, value):
    """Assign the attribute on obj and keyframe it at frame."""
    setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame)


_TRANSFORM_PATHS = ("location", "rotation_euler", "rotation_quaternion", "scale", "lens")


def linear(obj):
    """Make all existing transform keyframes linear interpolation."""
    anim = obj.animation_data
    if anim is None or anim.action is None:
        return
    bag = animdata_get_channelbag_for_assigned_slot(anim)
    if bag is None:
        return
    for fc in bag.fcurves:
        if fc.data_path in _TRANSFORM_PATHS:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def light(col, name, kind, position, color, power):
    """Linked light object (POINT or AREA), aimed along local -Z by default."""
    data = bpy.data.lights.new(name, kind)
    data.color = tuple(float(v) for v in color[:3])
    data.energy = float(power)
    obj = bpy.data.objects.new(name, data)
    obj.location = tuple(float(v) for v in position)
    col.objects.link(obj)
    return obj


# ------------------------------------------------------------ materials

def _principled(mat):
    tree = mat.node_tree
    for node in tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return tree, node
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    for node in tree.nodes:
        if node.type == "OUTPUT_MATERIAL":
            tree.links.new(bsdf.outputs["BSDF"], node.inputs["Surface"])
            break
    return tree, bsdf


HAZE_NEAR = 150.0
HAZE_FAR = 7350.0
HAZE_MAX = 0.82
HAZE_COLOR = (0.44, 0.60, 0.66)
HAZE_STRENGTH = 0.85


def _haze(tree, bsdf):
    """Retain aerial perspective beyond the near edge of the colony."""
    cam = tree.nodes.new("ShaderNodeCameraData")
    dist = None
    for sock in cam.outputs:
        low = sock.name.lower()
        if "distance" in low or "depth" in low:
            dist = sock
            break
    if dist is None:
        tree.nodes.remove(cam)
        return
    out = None
    for node in tree.nodes:
        if node.type == "OUTPUT_MATERIAL":
            out = node
            break
    if out is None:
        tree.nodes.remove(cam)
        return
    mr = tree.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "LINEAR"
    mr.clamp = True
    mr.inputs["From Min"].default_value = HAZE_NEAR
    mr.inputs["From Max"].default_value = HAZE_FAR
    cap = tree.nodes.new("ShaderNodeMath")
    cap.operation = "MULTIPLY"
    cap.inputs[1].default_value = HAZE_MAX
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (HAZE_COLOR[0], HAZE_COLOR[1], HAZE_COLOR[2], 1.0)
    emit.inputs["Strength"].default_value = HAZE_STRENGTH
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(dist, mr.inputs["Value"])
    tree.links.new(mr.outputs["Result"], cap.inputs[0])
    tree.links.new(cap.outputs["Value"], mix.inputs["Fac"])
    tree.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    tree.links.new(emit.outputs["Emission"], mix.inputs[2])
    tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _wear(tree, bsdf, rough, material):
    """Restrained multiscale wear: two noise scales modulate roughness."""
    coords = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    n1 = tree.nodes.new("ShaderNodeTexNoise")
    grain = coords
    if material in ("steel", "paint", "snow"):
        stretch = tree.nodes.new("ShaderNodeVectorMath")
        stretch.operation = "MULTIPLY"
        # Wind-scoured snow runs along the basin. Meltwater streaks run down.
        stretch.inputs[1].default_value = ((0.022, 0.095, 0.18) if material == "snow"
                                            else (0.78, 0.78, 0.085))
        tree.links.new(coords, stretch.inputs[0])
        grain = stretch.outputs["Vector"]
    tree.links.new(grain, n1.inputs["Vector"])
    n1.inputs["Scale"].default_value = 0.35
    n1.inputs["Detail"].default_value = 4.0
    n2 = tree.nodes.new("ShaderNodeTexNoise")
    tree.links.new(coords, n2.inputs["Vector"])
    n2.inputs["Scale"].default_value = 3.5
    n2.inputs["Detail"].default_value = 2.0
    add = tree.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    half = tree.nodes.new("ShaderNodeMath")
    half.operation = "MULTIPLY"
    half.inputs[1].default_value = 0.5
    rng = tree.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.30
    rng.inputs["From Max"].default_value = 0.70
    rng.inputs["To Min"].default_value = max(0.0, rough - 0.12)
    rng.inputs["To Max"].default_value = min(1.0, rough + 0.12)
    tree.links.new(n1.outputs["Fac"], add.inputs[0])
    tree.links.new(n2.outputs["Fac"], add.inputs[1])
    tree.links.new(add.outputs["Value"], half.inputs[0])
    tree.links.new(half.outputs["Value"], rng.inputs["Value"])
    tree.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    # Use metres on both the vehicle and the basin, regardless of batch bounds.
    pigment = tree.nodes.new("ShaderNodeValToRGB")
    r, g, b, _ = bsdf.inputs["Base Color"].default_value
    stops = pigment.color_ramp.elements
    stops[0].position = 0.27
    stops[0].color = (r*0.57, g*0.6, b*0.62, 1)
    if material == "snow":
        stops[0].color = (0.32, 0.49, 0.59, 1)
        stops[0].position = 0.32
    elif material == "steel":
        stops[0].color = (0.105, 0.14, 0.17, 1)
    stops[1].position = 0.64
    stops[1].color = (r, g, b, 1)
    tree.links.new(n1.outputs["Fac"], pigment.inputs["Fac"])
    tree.links.new(pigment.outputs["Color"], bsdf.inputs["Base Color"])


def _bump(mat, scale, strength, detail=3.0):
    tree = mat.node_tree
    _, bsdf = _principled(mat)
    noise = tree.nodes.new("ShaderNodeTexNoise")
    coords = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    tree.links.new(coords, noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.08
    if bsdf.inputs["Normal"].is_linked:
        tree.links.new(bsdf.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def _brush(mat, amount):
    _, bsdf = _principled(mat)
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = amount


def surface(name, rgb, metal, rough, emission=0.0):
    """New Principled material. Emission > 0 also uses rgb as the emission
    color with the given strength. Keep custom materials simple: the
    Principled node stays accessible via mat.node_tree."""
    mat = bpy.data.materials.new(name)
    tree, bsdf = _principled(mat)
    r, g, b = (float(rgb[0]), float(rgb[1]), float(rgb[2]))
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Metallic"].default_value = float(metal)
    bsdf.inputs["Roughness"].default_value = float(rough)
    if emission > 0.0:
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Emission Strength"].default_value = float(emission)
    else:
        _wear(tree, bsdf, float(rough), name)
        _haze(tree, bsdf)
    return mat


_PALETTE = None


def palette():
    """Shared material dict, built once and reused by every scene module."""
    global _PALETTE
    if _PALETTE is not None:
        return _PALETTE
    p = {}
    p["snow"] = surface("snow", (0.90, 0.92, 0.96), 0.0, 0.72)
    _bump(p["snow"], 1.6, 0.10, 4.0)
    _bump(p["snow"], 9.0, 0.04, 2.0)
    p["ice"] = surface("ice", (0.55, 0.72, 0.88), 0.0, 0.15)
    _bump(p["ice"], 2.2, 0.08, 3.0)
    p["rock"] = surface("rock", (0.26, 0.28, 0.31), 0.0, 0.90)
    p["concrete"] = surface("concrete", (0.52, 0.52, 0.51), 0.0, 0.85)
    p["steel"] = surface("steel", (0.44, 0.46, 0.50), 0.9, 0.35)
    _brush(p["steel"], 0.55)
    p["dark"] = surface("dark", (0.07, 0.08, 0.09), 0.6, 0.50)
    _brush(p["dark"], 0.30)
    p["silver"] = surface("silver", (0.83, 0.85, 0.88), 1.0, 0.12)
    _brush(p["silver"], 0.25)
    p["paint"] = surface("paint", (0.80, 0.76, 0.66), 0.0, 0.55)
    p["rust"] = surface("rust", (0.40, 0.21, 0.11), 0.15, 0.85)
    p["amber"] = surface("amber", (0.72, 0.48, 0.12), 0.0, 0.55)
    p["rubber"] = surface("rubber", (0.05, 0.05, 0.05), 0.0, 0.95)
    p["glass"] = surface("glass", (0.10, 0.24, 0.27), 0.2, 0.08)
    p["red"] = surface("red", (0.85, 0.08, 0.06), 0.0, 0.40, emission=5.0)
    p["lamp"] = surface("lamp", (1.00, 0.82, 0.58), 0.0, 0.40, emission=7.0)
    p["blue"] = surface("blue", (0.25, 0.65, 1.00), 0.0, 0.40, emission=6.0)
    p["hot"] = surface("hot", (1.00, 0.42, 0.08), 0.0, 0.40, emission=9.0)
    _PALETTE = p
    return p
