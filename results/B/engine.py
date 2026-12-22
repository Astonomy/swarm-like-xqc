"""MERIDIAN • 12 second assembly. Build only. The host owns rendering and saving."""
import os
import sys
from math import radians

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import bpy
from mathutils import Vector
from foundry import key, linear, stage, empty
import convoy
import core
import crown
import icecap
import rupture
import exhaust
import stratosphere


# Each entry contains frame, camera, point of interest, horizontal-fit lens in mm.
# Both sides of every cut are authored, including the two angles in set 04.
SHOTS = (
    ('01  North road',(
        (1,(-21,-15,3.4),(-11,0,3.2),31),
        (54,(6,-17,4.6),(13,0,3.7),30))),
    ('02  The last three arcs',(
        (55,(-380,-480,240),(0,0,131),31),
        (84,(-280,-406,244),(0,0,146),34),
        (108,(-218,-375,230),(0,0,155),37))),
    ('03  Deep switchyard',(
        (109,(31,-40,18),(0,11,19),30),
        (125,(28,-35,17),(0,12,19),29),
        (136,(25,-31,16.5),(0,15,21),28),
        (154,(22,-28,18),(0,21,26),27))),
    ('04  Unshutter',(
        (155,(-128,-130,364),(0,0,214),35),
        (174,(-111,-150,335),(0,0,215),34),
        (187,(-102,-166,306),(0,0,226),32),
        (200,(-95,-182,278),(0,0,242),29))),
    ('05  Shear front',(
        (201,(-34,-240,12),(0,-165,7),23),
        (216,(-30,-246,10),(0,-165,14),23))),
    ('06  Meridian',(
        (217,(1520,-2260,1750),(0,460,670),38),
        (236,(1590,-3240,2650),(-75,920,568),34),
        (258,(1500,-4430,3910),(-190,1560,415),30.5),
        (278,(1330,-5300,4850),(-288,1920,330),28.4),
        (288,(1260,-5450,5030),(-310,1980,305),28))),
)


def _cycles(scene):
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.fps_base = 1
    scene.frame_start,scene.frame_end = 1,288
    scene.render.use_motion_blur = False
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.transparent_max_bounces = 14
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 4.5
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -.12
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError as exc:
        print('Meridian | default AgX look:',exc)
    # This preference is process-local. Do not write user preferences.
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.refresh_devices()
        if any(d.type=='OPTIX' for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type=='OPTIX'
        else:
            print('Meridian | no OptiX device visible to the build process')
    except (KeyError,AttributeError,RuntimeError,TypeError) as exc:
        print('Meridian | OptiX device discovery:',exc)


def _composite(scene):
    tree = bpy.data.node_groups.new('Meridian • halation','CompositorNodeTree')
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    src = tree.nodes.new('CompositorNodeRLayers')
    src.location = (-350,0)
    out = tree.nodes.new('NodeGroupOutput')
    out.location = (370,0)
    try:
        glare = tree.nodes.new('CompositorNodeGlare')
        glare.inputs['Type'].default_value = 'Fog Glow'
        glare.inputs['Strength'].default_value = .24
        if glare.inputs.get('Size') is not None:
            glare.inputs['Size'].default_value = .36
        threshold = next((x for x in glare.inputs if x.identifier=='Highlights Threshold'),None)
        if threshold is not None:
            threshold.default_value = 1.55
        tree.links.new(src.outputs['Image'],glare.inputs['Image'])
        tree.links.new(glare.outputs['Image'],out.inputs['Image'])
    except (RuntimeError,TypeError,KeyError,AttributeError) as exc:
        print('Meridian | bypassing halation:',exc)
        tree.links.new(src.outputs['Image'],out.inputs['Image'])


def _sky(scene):
    # A cold, diffuse winter ceiling. Warm raking key separates the silver
    # foreground metal from the cooler backlit, wind-eroded ice.
    world = bpy.data.worlds.new('A winter sun')
    scene.world = world
    tree = world.node_tree
    nodes,link = tree.nodes,tree.links.new
    nodes.clear()
    bg = nodes.new('ShaderNodeBackground')
    output = nodes.new('ShaderNodeOutputWorld')
    output.location = (260,0)
    link(bg.outputs['Background'],output.inputs['Surface'])
    bg.inputs['Strength'].default_value = .92
    tc = nodes.new('ShaderNodeTexCoord')
    tc.location = (-1350,0)
    sep = nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-1150,210)
    link(tc.outputs['Normal'],sep.inputs['Vector'])
    elev = nodes.new('ShaderNodeMath')
    elev.operation = 'ABSOLUTE'
    elev.location = (-920,295)
    link(sep.outputs['Z'],elev.inputs[0])
    stretch = nodes.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.location = (-1150,-115)
    stretch.inputs[1].default_value = (2.1,3.9,11.)
    link(tc.outputs['Normal'],stretch.inputs[0])
    weather = nodes.new('ShaderNodeTexNoise')
    weather.location = (-925,-40)
    weather.inputs['Detail'].default_value = 5.
    weather.inputs['Roughness'].default_value = .6
    weather.inputs['Scale'].default_value = 2.3
    link(stretch.outputs['Vector'],weather.inputs['Vector'])
    mod = nodes.new('ShaderNodeMath')
    mod.operation = 'MULTIPLY_ADD'
    mod.location = (-677,90)
    link(weather.outputs['Fac'],mod.inputs[0])
    mod.inputs[1].default_value = .5
    link(elev.outputs[0],mod.inputs[2])
    tone = nodes.new('ShaderNodeValToRGB')
    tone.location = (-426,70)
    ramp = tone.color_ramp
    ramp.elements[0].color = (.85,.92,.89,1.)
    ramp.elements.new(.29).color = (.57,.737,.8,1.)
    ramp.elements.new(.56).color = (.28,.426,.55,1.)
    ramp.elements[-1].color = (.131,.216,.33,1.)
    link(mod.outputs[0],tone.inputs['Fac'])
    link(tone.outputs['Color'],bg.inputs['Color'])
    sun = bpy.data.lights.new('Sun • 33° elevation','SUN')
    sun.energy = 3.4
    sun.angle = radians(3.7)
    sun.color = (1.,.876,.716)
    ob = bpy.data.objects.new('Pale sun',sun)
    scene.collection.objects.link(ob)
    ob.rotation_euler = Vector((.55,-.18,-.46)).to_track_quat('-Z','Y').to_euler()


def _camera(scene):
    data = bpy.data.cameras.new('36 mm gate • master lens')
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = 36.
    data.clip_start = .14
    data.clip_end = 41000.
    cam = bpy.data.objects.new('MERIDIAN • master',data)
    scene.collection.objects.link(cam)
    cam.rotation_mode = 'QUATERNION'
    for title,poses in SHOTS:
        scene.timeline_markers.new(title,frame=poses[0][0])
        last = None
        for f,p,q,lens in poses:
            rot = (Vector(q)-Vector(p)).to_track_quat('-Z','Y')
            if last is not None and rot.dot(last)<0:
                rot.negate()
            key(cam,'location',f,p)
            key(cam,'rotation_quaternion',f,rot)
            key(data,'lens',f,lens)
            last = rot
    linear(cam)
    linear(data)
    scene.camera = cam


def _set(scene,name,visibility,air=(.57,.71,.75),clear=0):
    stage(name,visibility,air,clear)
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _expose(col,start,end):
    # Key the actual render flags so every cut survives file reload and
    # random-access still extraction. Empty rig controls are never disabled.
    switches = [(start,False),(end,False)]
    if start>1:
        switches.insert(0,(start-1,True))
    if end<288:
        switches.append((end+1,True))
    for ob in list(col.objects):
        if ob.type=='EMPTY' and ob.instance_type=='NONE':
            continue
        for f,state in switches:
            key(ob,'hide_render',f,state)
            key(ob,'hide_viewport',f,state)


def build():
    scene = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    scene.name = 'MERIDIAN • icebound'
    _cycles(scene)
    _sky(scene)
    _camera(scene)
    _composite(scene)

    road = _set(scene,'01 • Haul',568,clear=12)
    convoy.build(road)
    icecap.basin(road,'road')
    exhaust.weather(road,icecap.district(road,'road'),True)
    icecap.fleet(road,'road')
    tower = bpy.data.collections.new('Hardware • terminal station')
    crown.build(tower,'idle')
    inst = empty(road,'Peripheral station',(170,560,0))
    inst.instance_type='COLLECTION'
    inst.instance_collection=tower
    _expose(road,1,54)

    lift = _set(scene,'02 • Assembly',1640,clear=305)
    icecap.basin(lift,'lift')
    exhaust.weather(lift,icecap.district(lift,'lift'),False)
    crown.build(lift,'lift')
    icecap.fleet(lift,'lift')
    _expose(lift,55,108)

    vault = _set(scene,'03 • Underground',0)
    core.build(vault)
    _expose(vault,109,154)

    fire = _set(scene,'04–05 • Light-off',1420,clear=73)
    icecap.basin(fire,'fire')
    icecap.district(fire,'fire')
    crown.build(fire,'fire')
    icecap.fleet(fire,'fire')
    rupture.build(fire)
    exhaust.blowdown(fire)
    _expose(fire,155,216)

    high = _set(scene,'06 • Group burn',15400,(.455,.614,.692),clear=3300)
    stratosphere.build(high)
    _expose(high,217,288)
    scene.frame_set(1)


# This file is the build entry point, including when a host uses run_path.
build()
