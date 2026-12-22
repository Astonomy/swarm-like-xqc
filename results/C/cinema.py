"""Camera rails and finishing for Frostline. Positions are in metres."""

import bpy
from mathutils import Vector
from kit import linear


# frame, position, point of interest, focal length on a 36 mm gate
_RAILS = (
    ((1, (-61, -354, 4.1), (-52.5, -330, 3.7), 25),
     (44, (44, -360, 7), (34, -330, 5.7), 35)),
    ((45, (-320, -393, 306), (0, 0, 205), 27),
     (65, (-110, -450, 285), (0, 0, 208), 27),
     (90, (178, -420, 256), (0, 0, 201), 26)),
    ((91, (7990, -27, 5), (8000, 0, 8), 30),
     (130, (8007, -17, 9), (8000, 0, 11), 26)),
    ((131, (124, -139, 359), (0, 0, 216), 33),
     (170, (68, -111, 317), (0, 0, 219), 30)),
    ((171, (102, -490, 84), (10, -85, 14), 29),
     (189, (114, -532, 72), (4, -32, 84), 24),
     (212, (128, -564, 61), (0, 0, 172), 26)),
    ((213, (-1470, -2480, 1840), (0, 720, 460), 35),
     (288, (380, -3390, 2400), (0, 920, 565), 36)),
)


def build(col, p):
    scene = bpy.context.scene
    data = bpy.data.cameras.new("Survey optics")
    data.sensor_width = 36
    data.clip_start = 0.12
    data.clip_end = 36000
    cam = bpy.data.objects.new("Survey", data)
    col.objects.link(cam)
    scene.camera = cam
    cam.rotation_mode = 'QUATERNION'
    for rail in _RAILS:
        previous = None
        for a, b in zip(rail, rail[1:]):
            for f in range(a[0], b[0] + 1):
                u = (f - a[0]) / (b[0] - a[0])
                pos = Vector(a[1]).lerp(Vector(b[1]), u)
                aim = Vector(a[2]).lerp(Vector(b[2]), u)
                rot = (aim - pos).to_track_quat('-Z', 'Y')
                if previous is not None and rot.dot(previous) < 0:
                    rot.negate()
                previous = rot
                cam.location = pos
                cam.rotation_quaternion = rot
                data.lens = a[3] + (b[3] - a[3]) * u
                cam.keyframe_insert(data_path="location", frame=f)
                cam.keyframe_insert(data_path="rotation_quaternion", frame=f)
                data.keyframe_insert(data_path="lens", frame=f)
    linear(cam)
    linear(data)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    tree = bpy.data.node_groups.new("Lens scatter", "CompositorNodeTree")
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type="NodeSocketColor")
    src = tree.nodes.new('CompositorNodeRLayers')
    out = tree.nodes.new('NodeGroupOutput')
    glow = tree.nodes.new('CompositorNodeGlare')
    src.location = (-320, 0)
    out.location = (320, 0)
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Strength'].default_value = 0.18
    tree.links.new(src.outputs['Image'], glow.inputs['Image'])
    tree.links.new(glow.outputs['Image'], out.inputs['Image'])
