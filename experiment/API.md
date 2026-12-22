# Blender 5.3 Python API 离线速查

按 [5.3 Python API](https://docs.blender.org/api/5.3/) 与本机同版本官方脚本整理。先读本文再编码。生成与修复时不启动 Blender，不在外部 Python 导入 bpy。以下片段供工程脚本使用。后台模式优先使用数据接口，避免依赖当前选中对象、活动编辑器和交互上下文。

## 合成

5.3 的场景合成树用 `scene.compositing_node_group`。输出为颜色接口与 `NodeGroupOutput`。勿用旧的 `scene.node_tree`、`CompositorNodeComposite`。辉光菜单采用可见名称，`glare.glare_type` 已不可用。可选效果的示意如下。

```python
tree = bpy.data.node_groups.new("Image FX", "CompositorNodeTree")
scene.compositing_node_group = tree
scene.render.use_compositing = True
tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type="NodeSocketColor")
src = tree.nodes.new('CompositorNodeRLayers')
out = tree.nodes.new('NodeGroupOutput')
glow = tree.nodes.new('CompositorNodeGlare')
glow.inputs['Type'].default_value = 'Fog Glow'
glow.inputs['Strength'].default_value = 0.25
tree.links.new(src.outputs['Image'], glow.inputs['Image'])
tree.links.new(glow.outputs['Image'], out.inputs['Image'])
```

按名称查端口，避免数字索引。其他辉光设置也走输入端，如 `Quality`、`Size`、`Threshold`。Size 是相对大小。若有同名或分组端口，可遍历 inputs 比对 `socket.identifier`，如 `Highlights Threshold`。可选效果若不兼容可直连渲染层与输出，保留诊断日志。

依据为 [Scene](https://docs.blender.org/api/5.3/bpy.types.Scene.html#bpy.types.Scene.compositing_node_group)、[合成示例](https://github.com/blender/blender/blob/v5.3.0/scripts/startup/bl_operators/clip.py)、[菜单取值](https://github.com/blender/blender/blob/v5.3.0/scripts/startup/bl_ui/node_add_menu_compositor.py)、[菜单赋值](https://github.com/blender/blender/blob/v5.3.0/scripts/startup/bl_ui/node_add_menu.py) 和 [Glare 端口定义](https://github.com/blender/blender/blob/v5.3.0/source/blender/nodes/composite/nodes/node_composite_glare.cc)。

## 动画和相机

- 先设置属性，再按 `obj.keyframe_insert(data_path="rotation_euler", index=2, frame=f)` 插帧。连续旋转可用未取模的欧拉角（弧度）。节点插帧可直接对具体 socket 调用 `socket.keyframe_insert(data_path="default_value", frame=f)`。用 `scene.frame_set(f)` 求值。确保重开后只靠原生动画数据就能播放，避免依赖临时回调、外部 Python 模块或自定义驱动函数。
- 5.3 的 Action 无旧式 `action.fcurves`。已有关键帧的对象可通过安装包自带的辅助函数访问对应插槽。仅给须匀速的曲线设置线性插值。

```python
from bpy_extras.anim_utils import animdata_get_channelbag_for_assigned_slot
bag = animdata_get_channelbag_for_assigned_slot(obj.animation_data) if obj.animation_data else None
if bag:
    for fc in bag.fcurves:
        if fc.data_path == "rotation_euler" and fc.array_index == 2:
            for p in fc.keyframe_points:
                p.interpolation = 'LINEAR'
```

- 将相机对象赋给 `scene.camera`。无父对象相机朝向用 `(Vector(target) - cam.location).to_track_quat('-Z', 'Y')`，配合 `cam.rotation_mode = 'QUATERNION'` 和 `cam.rotation_quaternion`。同一空间内计算，避免零向量。远近裁剪用 `cam.data.clip_start`、`cam.data.clip_end`，覆盖近景和远方山脉。焦距用 `cam.data.lens`。剪切点注意插值穿越与跨帧运动模糊。

参考 [关键帧](https://docs.blender.org/api/5.3/bpy.types.bpy_struct.html#bpy.types.bpy_struct.keyframe_insert)、[Action](https://docs.blender.org/api/5.3/bpy.types.Action.html)、[插槽曲线](https://docs.blender.org/api/5.3/bpy.types.ActionChannelbag.html)、[动画辅助函数](https://github.com/blender/blender/blob/v5.3.0/scripts/modules/bpy_extras/anim_utils.py)、[Camera](https://docs.blender.org/api/5.3/bpy.types.Camera.html) 和 [向量](https://docs.blender.org/api/5.3/mathutils.html#mathutils.Vector.to_track_quat)。

## 材质与几何

- `mat = bpy.data.materials.new(name)` 后用 `mat.node_tree`。5.3 的 `Material.use_nodes` 已弃用。按 `n.type == 'BSDF_PRINCIPLED'` 找主节点。常用输入 `Base Color`、`Metallic`、`Roughness`、`Specular IOR Level`、`Emission Color`、`Emission Strength`。颜色给线性 RGBA 四元组，强度给浮点数。世界背景用 `scene.world.node_tree`，先确保 world 存在。
- 网格路径为 `mesh = bpy.data.meshes.new(name)`、`mesh.from_pydata(verts, [], faces)`、`mesh.validate()`、`mesh.update()`、`obj = bpy.data.objects.new(name, mesh)`、`collection.objects.link(obj)`。先保证 collection 链接到场景中。面使用有效顶点索引，平滑用 `polygon.use_smooth`。高密度重复件可共享网格数据，减少显存和依赖图开销。
- `bm = bmesh.new()` 后用 `bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1, radius2=1, depth=2)`。球体参数为 `create_icosphere(bm, subdivisions=2, radius=1)` 或 `create_uvsphere(bm, u_segments=24, v_segments=12, radius=1)`。写回 `bm.to_mesh(mesh)` 后 `bm.free()`。大量几何优先批量建网格。

参考 [Material](https://docs.blender.org/api/5.3/bpy.types.Material.html)、[官方材质辅助代码](https://github.com/blender/blender/blob/v5.3.0/scripts/modules/bpy_extras/node_shader_utils.py)、[Mesh](https://docs.blender.org/api/5.3/bpy.types.Mesh.html) 和 [BMesh 操作](https://docs.blender.org/api/5.3/bmesh.ops.html)。
