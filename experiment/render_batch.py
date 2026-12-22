"""Blender 5.3 driver. Called after engine.py or after loading the saved project."""
from pathlib import Path
import sys

import bpy

args = sys.argv[sys.argv.index("--")+1:]
stage = args[0]
folder = Path.cwd()
project = folder / "engine.blend"
scene = bpy.context.scene
render = scene.render
if not scene.camera:
    raise RuntimeError("The active scene needs a camera")
if stage != "build" and Path(bpy.data.filepath).resolve() != project.resolve():
    raise RuntimeError("Loaded the wrong project")

render.engine = "CYCLES"
cycles = scene.cycles
cycles.device = "GPU"
cycles.samples = 16
cycles.use_adaptive_sampling = True
cycles.adaptive_min_samples = 4
cycles.adaptive_threshold = 0.05
cycles.use_denoising = True
cycles.denoiser = "OPENIMAGEDENOISE"
render.resolution_x, render.resolution_y = 1920, 1080
render.resolution_percentage = 100
render.pixel_aspect_x = render.pixel_aspect_y = 1
scene.frame_start, scene.frame_end, scene.frame_step = 1, 288, 1
render.fps, render.fps_base = 24, 1.0
render.use_file_extension = True
render.use_multiview = render.use_border = render.use_placeholder = False
render.image_settings.file_format = "PNG"
render.image_settings.color_mode = "RGB"
render.image_settings.color_depth = "8"
render.filepath = "//frames/engine_####"

if stage == "build":
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(project), relative_remap=False):
        raise RuntimeError("Saving the editable project failed")
else:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    active = [d.name for d in prefs.devices if d.use]
    if not active:
        raise RuntimeError("No OptiX device available")
    print("Using OptiX", active, flush=True)
    render.use_persistent_data = True
    if stage == "preview":
        render.resolution_x, render.resolution_y = 640, 360
        render.use_overwrite = True
        cycles.samples = 4
        for frame in map(int, args[1:]):
            scene.frame_set(frame)
            render.filepath = f"//preview/engine_{frame:04d}.png"
            print("Preview", frame, flush=True)
            if "FINISHED" not in bpy.ops.render.render(write_still=True):
                raise RuntimeError(f"Preview failed on frame {frame}")
    elif stage == "render":
        render.use_overwrite = False
        if "FINISHED" not in bpy.ops.render.render(animation=True):
            raise RuntimeError("Animation cancelled")
    else:
        raise ValueError(f"Unknown stage {stage}")
print("FINISHED", stage, flush=True)
