"""Check the on-disk project on reload before starting any render."""
import json
from pathlib import Path

import bpy

scene = bpy.context.scene
files = [Path(p) for p in bpy.utils.blend_paths(absolute=True,packed=False)
         if p and not p.startswith("<")]
# Blender's factory workspace can link its own essential drawing brush library.
factory = Path(bpy.utils.resource_path("LOCAL"))/"datafiles/assets/brushes/essentials_brushes-gp_draw.blend"
brushes = [p for p in files if p.is_file() and p.resolve()==factory.resolve()]
files = [p for p in files if p not in brushes]
project = Path(bpy.data.filepath)
output = {
    "project":project.name,
    "blender":bpy.app.version_string,
    "camera":scene.camera.name if scene.camera else None,
    "engine":scene.render.engine,
    "objects":len(scene.objects),"meshes":len(bpy.data.meshes),
    "materials":len(bpy.data.materials),"collections":len(bpy.data.collections),
    "lights":len(bpy.data.lights),
    "missing":[str(f) for f in files if not f.exists()],
    "unpacked":[str(f) for f in files],
    "factory_brushes":[str(f) for f in brushes],
    "size":[scene.render.resolution_x,scene.render.resolution_y],
    "frames":[scene.frame_start,scene.frame_end,scene.frame_step],
    "fps":scene.render.fps/scene.render.fps_base,
    "actions":len(bpy.data.actions),
    "markers":{m.name:m.frame for m in scene.timeline_markers},
}
Path("check.json").write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding="utf8")
print(output, flush=True)
if project.resolve() != (Path.cwd()/"engine.blend").resolve():
    raise RuntimeError("Wrong file on reload")
if not scene.camera or files or output["frames"] != [1,288,1] or output["fps"] != 24 or output["size"] != [1920,1080]:
    raise RuntimeError(f"Reloaded scene failed delivery checks: {output}")
