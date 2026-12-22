"""Low polar sun and broken altocumulus in the high view."""

import math
import bpy
from mathutils import Vector
from kit import Batch, light


def vapour(peak):
    mat = bpy.data.materials.new("Scattered ice crystals")
    tree = mat.node_tree
    tree.nodes.clear()
    node = tree.nodes.new
    link = tree.links.new
    out = node('ShaderNodeOutputMaterial')
    fog = node('ShaderNodeVolumeScatter')
    fog.inputs['Color'].default_value = (0.89, 0.95, 1.0, 1)
    fog.inputs['Anisotropy'].default_value = 0.12
    link(fog.outputs['Volume'], out.inputs['Volume'])
    uvw = node('ShaderNodeTexCoord').outputs['Generated']
    noise = node('ShaderNodeTexNoise')
    link(uvw, noise.inputs['Vector'])
    noise.inputs['Scale'].default_value = 6.8
    noise.inputs['Detail'].default_value = 4
    distance = node('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    link(uvw, distance.inputs[0])
    distance.inputs[1].default_value = (0.5, 0.5, 0.46)
    clouds = node('ShaderNodeMath')
    clouds.operation = 'SUBTRACT'
    link(noise.outputs['Fac'], clouds.inputs[0])
    link(distance.outputs['Value'], clouds.inputs[1])
    density = node('ShaderNodeMapRange')
    density.clamp = True
    density.inputs['From Min'].default_value = 0.12
    density.inputs['From Max'].default_value = 0.43
    density.inputs['To Max'].default_value = peak
    link(clouds.outputs['Value'], density.inputs['Value'])
    link(density.outputs['Result'], fog.inputs['Density'])
    # Bound the diffuse skylight fill to the same ice particles as the scatter.
    if peak < 0.03:
        fill = node('ShaderNodeEmission')
        fill.inputs['Color'].default_value = (0.19, 0.28, 0.33, 1)
        link(density.outputs['Result'], fill.inputs['Strength'])
        add = node('ShaderNodeAddShader')
        link(fog.outputs['Volume'], add.inputs[0])
        link(fill.outputs['Emission'], add.inputs[1])
        link(add.outputs[0], out.inputs['Volume'])
    return mat


def build(col, p):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Polar twilight")
    scene.world = world
    tree = world.node_tree
    tree.nodes.clear()
    node = tree.nodes.new
    link = tree.links.new
    output = node('ShaderNodeOutputWorld')
    bg = node('ShaderNodeBackground')
    link(bg.outputs['Background'], output.inputs['Surface'])
    coords = node('ShaderNodeTexCoord')
    split = node('ShaderNodeSeparateXYZ')
    link(coords.outputs['Normal'], split.inputs['Vector'])
    elevation = node('ShaderNodeMath')
    elevation.operation = 'ABSOLUTE'
    link(split.outputs['Z'], elevation.inputs[0])
    ramp = node('ShaderNodeValToRGB')
    stops = ramp.color_ramp.elements
    stops[0].color = (0.83, 0.92, 0.92, 1)
    stops[1].color = (0.10, 0.21, 0.39, 1)
    stops.new(0.22).color = (0.43, 0.60, 0.73, 1)
    link(elevation.outputs['Value'], ramp.inputs['Fac'])
    link(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.81
    sun = light(col, "Winter solstice", 'SUN', (500, 290, 320), (1, 0.85, 0.67), 3.65)
    sun.rotation_euler = Vector((-1, -0.48, -0.69)).to_track_quat('-Z', 'Y').to_euler()
    sun.data.angle = math.radians(4.5)

    # Shared, tightly bounded volumes leave the central foreground unobstructed.
    mist = vapour(0.010)
    shape = Batch()
    shape.ball((0, 0, 0), (1, 1, 1), mist, n=24)
    proto = shape.finish(col, "Polar cloud")
    banks = [
        (-1580, -970, 780, 790, 350, 136), (-1270, -760, 870, 560, 260, 120),
        (-1180, 230, 700, 710, 370, 165), (-1730, 430, 790, 870, 340, 160),
        (-610, 1010, 725, 605, 270, 140), (320, 210, 820, 640, 290, 162),
        (980, 100, 785, 700, 380, 134), (1180, -180, 755, 700, 240, 125),
        (1190, -1500, 722, 840, 480, 170), (650, -1320, 805, 500, 250, 110),
        (750, 1590, 840, 890, 550, 200), (-1340, 2110, 860, 1150, 530, 215),
        (-250, 2580, 760, 970, 380, 158), (1950, 2390, 735, 1150, 460, 130),
        (-3000, 2520, 730, 1870, 580, 210), (800, 3890, 810, 1900, 780, 240),
        (-2150, 4260, 940, 1890, 690, 290),
    ]
    for i, (x, y, z, rx, ry, rz) in enumerate(banks):
        cloud = proto if i == 0 else bpy.data.objects.new("Rime bank", proto.data)
        if i:
            col.objects.link(cloud)
        cloud.location = (x, y, z)
        cloud.scale = (rx, ry, rz)
        cloud.rotation_euler.z = 0.39 + 0.22 * math.sin(i * 5.0)
