"""界潮 | TIDAL LOCK. Build the editable 288-frame master on a factory scene."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
from mathutils import Vector
import forge
from forge import scene, obj, section, copy_mesh, keys, tau
import palette
import crown
import transport
import basin
import vault
import weather
import rupture
import stratos

def settings():
    for item in list(bpy.data.objects):
        bpy.data.objects.remove(item,do_unlink=True)
    scene.name = 'Tidal Lock | Pelorus'
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = (d.type=='OPTIX')
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.sample_clamp_indirect = 3.5
    scene.render.use_motion_blur = False
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.fps = 24
    scene.render.fps_base = 1
    scene.frame_start = 1
    scene.frame_end = 288
    scene.frame_step = 1
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.32

def grade():
    tree = bpy.data.node_groups.new('Polar optics','CompositorNodeTree')
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    src = tree.nodes.new('CompositorNodeRLayers')
    out = tree.nodes.new('NodeGroupOutput')
    glow = tree.nodes.new('CompositorNodeGlare')
    glow.inputs['Type'].default_value = 'Fog Glow'
    glow.inputs['Strength'].default_value = .29
    for socket in glow.inputs:
        if socket.identifier=='Highlights Threshold':
            socket.default_value = 1.52
    tree.links.new(src.outputs['Image'],glow.inputs['Image'])
    tree.links.new(glow.outputs['Image'],out.inputs['Image'])
    src.location = (-540,0)
    glow.location = (-190,0)
    out.location = (150,0)

def occupy(name,ranges):
    # Collection-local editability plus native visibility curves surviving autoexec-off.
    for o in forge.groups[name].objects:
        track = {}
        for first,last in ranges:
            if first>1:
                track[first-1] = True
            track[first] = False
            if last<288:
                track[last+1] = True
        for path in ('hide_render','hide_viewport'):
            keys(o,path,sorted(track.items()))

def glide(points,t):
    a,b,c = [Vector(p) for p in points]
    return (1-t)**2*a+2*(1-t)*t*b+t*t*c

def photography():
    data = bpy.data.cameras.new('Super 35 | polar unit')
    data.clip_start = .12
    data.clip_end = 9500
    data.sensor_width = 36
    data.sensor_fit = 'HORIZONTAL'
    cam = obj('Master | 24 fps',data)
    cam.rotation_mode = 'QUATERNION'
    scene.camera = cam
    # Quadratic dollies are sampled at integer frames. Cuts are on successive keys.
    shots = [
        (1,51,'Haul',
         [(20,-20,2.78),(14.8,-28,3.36),(9,-31,6.9)],
         [(2,0,4.06),(1,0,4.59),(.85,0,5.38)],38,37),
        (52,107,'Mate',
         [(131,-287,337),(19,-263,327),(-55,-229,289)],
         [(5,-40,240),(1,-58,232),(0,-60,231)],40,39),
        (108,148,'Charge',
         [(9,-36,8.8),(-2,-34,10.1),(-8,-30,15.1)],
         [(0,0,11),(0,0,10.1),(0,0,15)],34,31),
        (149,177,'Shear',
         [(7,-219,4.6),(3,-212,4.3),(2,-204,3)],
         [(-1,-184,4.26),(2,-187,3.8),(0,-184,3.85)],28,26),
        (178,221,'Flashover',
         [(192,-155,382),(194,-96,363),(170,-48,310)],
         [(0,0,239),(0,0,246),(0,0,270)],41,35),
        (222,288,'Tidal Lock',
         [(142,-412,192),(24,-577,246),(-60,-640,276)],
         [(0,16,51),(0,37,58),(4,67,72)],36,30)]
    for start,end,name,path,look,lens0,lens1 in shots:
        scene.timeline_markers.new(name,frame=start)
        previous = None
        for frame in range(start,end+1):
            t = (frame-start)/(end-start)
            pos,target = glide(path,t),glide(look,t)
            if start==1:
                truck = Vector((101+.6*(frame-1),basin.ROAD,0))
                pos += truck
                target += truck
            rot = (target-pos).to_track_quat('-Z','Y')
            if previous is not None and previous.dot(rot)<0:
                rot.negate()
            previous = rot
            cam.location = pos
            cam.rotation_quaternion = rot
            data.lens = lens0+(lens1-lens0)*t
            cam.keyframe_insert(data_path='location',frame=frame)
            cam.keyframe_insert(data_path='rotation_quaternion',frame=frame)
            data.keyframe_insert(data_path='lens',frame=frame)

def district():
    basin.land()
    basin.cities()
    basin.railways()
    base = crown.distant()
    collar = crown.cap_low()
    vanes = crown.vanes_low()
    for i,(x,y) in enumerate(basin.PLANTS):
        pos = (x,y,0)
        for part in (base,vanes):
            unit = part if i==0 else copy_mesh(part,pos)
            unit.location = pos
        for j in range(8):
            arc = collar if not (i or j) else copy_mesh(collar,pos)
            arc.location = pos
            arc.rotation_euler.z = tau*j/8
    weather.cloud_bank('cirrus',[
        (-455,122,52,168,72,41),(-326,-296,41,142,51,38),(316,228,121,174,79,54),
        (491,-237,32,187,102,33),(-168,491,58,218,118,48),(796,19,94,210,76,77),
        (-619,871,112,274,147,116),(31,928,134,331,118,121),(-982,270,112,247,174,132)])

def build():
    settings()
    section('00 | Optics')
    palette.build()
    weather.materials()
    grade()
    photography()

    section('01 | Freight')
    transport.convoy()
    weather.powder()
    weather.spindrift()
    occupy('01 | Freight',[(1,51)])

    section('02 | Caldera')
    district()
    occupy('02 | Caldera',[(1,107),(149,221)])

    section('03 | Pelorus')
    crown.assemble()
    crown.lock()
    occupy('03 | Pelorus',[(1,107),(149,221)])

    section('04 | Gantry')
    crown.gantry()
    weather.vents()
    stratos.squadron(False)
    for s in (-1,1):
        weather.sparks(93,111,(s*31,-79,226),(s*8,-9,-12),11,(1,2,1),14,6+s)
    occupy('04 | Gantry',[(1,107)])

    section('05 | Feed')
    vault.build()
    for s in (-1,1):
        weather.sparks(118,138,(5.41*s,-9.1,6),(s*3,-5,1),7,(.29,.34,1.23),26,85+s)
    occupy('05 | Feed',[(108,148)])

    section('06 | Fault')
    rupture.pack()
    rupture.valves()
    rupture.thrust_lock()
    occupy('06 | Fault',[(149,177)])

    section('07 | Thrust')
    weather.ignition()
    occupy('07 | Thrust',[(178,221)])

    section('08 | High orbit')
    stratos.build()
    occupy('08 | High orbit',[(222,288)])
    scene.frame_set(1)

if __name__ == '__main__':
    build()
