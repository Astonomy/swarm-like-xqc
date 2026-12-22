"""Frostline. Assemble the film in a factory Blender 5.3 scene."""

import sys
from pathlib import Path

import bpy


sys.path.insert(0, str(Path(__file__).resolve().parent))

import cinema
import citadel
import district
import exhaust
import freight
import glacier
import kit
import reactor
import sky


def _configure(scene):
    scene.frame_start = 1
    scene.frame_end = 288
    render = scene.render
    render.fps = 24
    render.fps_base = 1.0
    render.resolution_x = 1920
    render.resolution_y = 1080
    render.resolution_percentage = 100
    render.use_motion_blur = False
    render.engine = 'CYCLES'
    preferences = bpy.context.preferences.addons['cycles'].preferences
    preferences.compute_device_type = 'OPTIX'
    preferences.refresh_devices()
    for device in preferences.devices:
        device.use = device.type == 'OPTIX'
    cycles = scene.cycles
    cycles.device = 'GPU'
    cycles.samples = 16
    cycles.use_denoising = True
    cycles.max_bounces = 5
    cycles.diffuse_bounces = 2
    cycles.glossy_bounces = 2
    cycles.transparent_max_bounces = 16
    cycles.volume_bounces = 0


def main():
    scene = bpy.context.scene
    scene.name = "Frostline"
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    _configure(scene)
    palette = kit.palette()
    for name, module in (
        ("01 | Ice basin", glacier),
        ("02 | Colony", district),
        ("03 | Logistics", freight),
        ("04 | Thruster works", citadel),
        ("05 | Induction vault", reactor),
        ("06 | Ignition", exhaust),
        ("07 | Atmosphere", sky),
        ("08 | Photography", cinema),
    ):
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        module.build(collection, palette)
    for frame, shot in (
        (1, "Convoy"), (45, "Lift"), (91, "Induction"),
        (131, "Aperture"), (171, "Rupture"), (213, "Ascent"),
    ):
        scene.timeline_markers.new(shot, frame=frame)
    scene.frame_set(1)


if __name__ == "__main__":
    main()
