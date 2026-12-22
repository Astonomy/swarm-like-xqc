"""Keyed thrust fronts and blow-off clouds in the engine coordinate system."""

import math
import random
import bpy
from citadel import SATELLITE_AXES
from kit import Batch, key, light
from sky import vapour


def _radiance(core):
    # Add only the emitted light. Back walls stay transparent to other jets.
    mat = bpy.data.materials.new("Plasma filament" if core else "Expanding gas")
    tree = mat.node_tree
    tree.nodes.clear()
    node = tree.nodes.new
    link = tree.links.new
    out = node('ShaderNodeOutputMaterial')
    add = node('ShaderNodeAddShader')
    emit = node('ShaderNodeEmission')
    transparent = node('ShaderNodeBsdfTransparent')
    link(transparent.outputs[0], add.inputs[0])
    link(emit.outputs[0], add.inputs[1])
    link(add.outputs[0], out.inputs['Surface'])
    coords = node('ShaderNodeTexCoord').outputs['Generated']
    xyz = node('ShaderNodeSeparateXYZ')
    link(coords, xyz.inputs['Vector'])
    ramp = node('ShaderNodeValToRGB')
    link(xyz.outputs['Z'], ramp.inputs['Fac'])
    stops = ramp.color_ramp.elements
    # Set both endpoints before inserting intermediate elements (sorted by position).
    stops[0].color = (1, 0.36, 0.09, 1)
    stops[1].color = (0.0, 0.0, 0.0, 1)
    stops.new(0.022).color = (1.0, 0.76, 0.43, 1)
    stops.new(0.083).color = (0.23, 0.84, 1, 1) if core else (0.03, 0.55, 1, 1)
    stops.new(0.58).color = (0.08, 0.56, 0.87, 1) if core else (0.01, 0.28, 0.57, 1)
    stops.new(0.86).color = (0.02, 0.18, 0.32, 1) if core else (0.0, 0.06, 0.14, 1)
    link(ramp.outputs['Color'], emit.inputs['Color'])
    geo = node('ShaderNodeNewGeometry')
    face = node('ShaderNodeVectorMath')
    face.operation = 'DOT_PRODUCT'
    link(geo.outputs['Normal'], face.inputs[0])
    link(geo.outputs['Incoming'], face.inputs[1])
    falloff = node('ShaderNodeMath')
    falloff.operation = 'POWER'
    link(face.outputs['Value'], falloff.inputs[0])
    falloff.inputs[1].default_value = 2.0
    noise = node('ShaderNodeTexNoise')
    link(coords, noise.inputs['Vector'])
    noise.inputs['Scale'].default_value = 13.0
    noise.inputs['Detail'].default_value = 3.0
    strength = node('ShaderNodeMath')
    strength.operation = 'MULTIPLY'
    link(falloff.outputs[0], strength.inputs[0])
    link(noise.outputs['Fac'], strength.inputs[1])
    gain = node('ShaderNodeMath')
    gain.operation = 'MULTIPLY'
    link(strength.outputs[0], gain.inputs[0])
    gain.inputs[1].default_value = 5.6 if core else 0.94
    link(gain.outputs[0], emit.inputs['Strength'])
    return mat


def _flow(col, core):
    verts, faces = [], []
    n = 32
    for j in range(121):
        u = (j / 120) ** 1.5
        z = 2290 * u
        swell = 1 + 0.27 * math.sin(50 * math.log(1 + u * 5)) * math.exp(-7*u)
        # The expanding sheath breaks up while the filament tapers at the front.
        r = (11 + 6*u - 12*u**3 if core else 22 + 32*u - 26*u**3) * swell
        for i in range(n):
            a = math.tau * i / n
            w = r * (1 + (0.03 + 0.14*u) * math.sin(5*a + 28*u) + 0.06 * math.sin(9*a - 17*u))
            verts.append((w * math.cos(a) + u*10*math.sin(11*u), w*math.sin(a), z))
            if j:
                b = (j-1)*n + i
                c = (j-1)*n + (i+1) % n
                faces.append((b, c, c+n, b+n))
    batch = Batch()
    batch.mesh(verts, faces, _radiance(core))
    obj = batch.finish(col, "Ion stream" if core else "Shock diamonds")
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def _vent(col):
    rng = random.Random(400)
    b = Batch()
    b.ball((0, 0, 0), (1, 1, 1), vapour(0.145), n=16)
    proto = b.finish(col, "Pressure release")
    for i in range(54):
        ground = i >= 30
        a = i * 2.4
        t = (180 if ground else 145) + rng.randrange(14)
        base = 120 if ground else 72
        z = 4 if ground else 214
        radius = rng.uniform(29, 48) if ground else rng.uniform(12, 24)
        puff = proto if i == 0 else bpy.data.objects.new("Blowoff", proto.data)
        if i:
            col.objects.link(puff)
        puff.rotation_euler.z = a
        for dt, dist, lift, size in [(0, 0, 0, 0.001), (9, 20, 7, 0.68),
                                     (26, 58, 25, 1.32), (52, 113, 66, 1.8), (78, 151, 94, 0.001)]:
            reach = base + dist * (1.6 if ground else 0.68)
            r = radius * size
            key(puff, 'location', t+dt, (reach*math.cos(a)+dt*0.45, reach*math.sin(a),
                                          z + lift*(0.19 if ground else 1.0)))
            key(puff, 'scale', t+dt, (1.4*r, r, r*(0.46 if ground else 1.2)))


def build(col, p):
    streams = [_flow(col, core) for core in (True, False)]
    ignition = (186, 215, 220, 229, 234, 241, 248, 253, 258)
    for i, ((x, y), start) in enumerate(zip(((0, 0), *SATELLITE_AXES), ignition)):
        duration = 56 if i == 0 else 30
        for j, proto in enumerate(streams):
            jet = proto if i == 0 else bpy.data.objects.new("Thrust", proto.data)
            if i:
                col.objects.link(jet)
            jet.location = (x, y, 211)
            jet.rotation_euler.z = i * 1.72
            for dt, width, height in [(0, 0.001, 0.0001), (4, 0.49, 0.042),
                                      (11, 0.87, 0.16), (duration, 1.06, 1.0)]:
                key(jet, 'scale', start + dt, (width, width, height))
            for f in range(start+duration+5, 299, 5):
                width = 1 + 0.07 * math.sin(f * 0.44 + i + j)
                key(jet, 'scale', f, (width, width, 1.0))
        spill = light(col, "Ignition flash", 'POINT', (x, y, 269), (1, 0.49, 0.18), 0)
        spill.data.shadow_soft_size = 20
        for dt, watts in [(0, 0), (5, 790000), (15, 340000)]:
            key(spill.data, "energy", start+dt, watts)
    _vent(col)
