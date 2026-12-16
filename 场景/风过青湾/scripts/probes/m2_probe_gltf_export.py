"""glTF 导出能力检查（技术验证）：导出带 UV、顶点色、自定义属性的两个对象，再读回 GLB 的 JSON 头。

接在两个小样脚本后面跑（同一个 Blender 进程，后台，不保存）：
  TEXPROBE_OUT=<输出目录> TEXPROBE_CAMS= Blender -b 风过青湾_v001_M1地貌.blend \
      --python scripts/probes/m2_probe_carpet_canopy.py --python scripts/probes/m2_probe_textures.py \
      --python scripts/probes/m2_probe_gltf_export.py -- <输出目录> <标签>
两条踩过的坑：
  1) 不要在 bpy.context.temp_override(scene=…, view_layer=…) 里调用导出器。脚本里增删过对象后直接这样调，
     Blender 5.3.1 会在依赖图求值处崩溃。先 view_layer.update()，再在真实上下文里导出。
  2) 自定义属性只有名字以 "_" 开头的才会带出去（并且要 export_attributes=True）。
  3) 这个 .blend 里有两个场景（JPL_Windbay 和默认的 Scene）。只按“选中”导出时要加 use_active_scene=True，
     否则默认场景里那个选中的 Cube 也会进文件。
"""
import bpy, os, json, struct
OUT = os.environ["TEXPROBE_OUT"].rstrip("/") + "/"
sc = bpy.data.scenes["JPL_Windbay"]
vl = sc.view_layers[0]
print("GLTF ctx scene =", bpy.context.scene.name, "| view layer =", bpy.context.view_layer.name)
# 导出器只带 '_' 开头的自定义属性：给要带出去的属性补一份带前缀的副本
for name in ("VEG_Probe_TrunkUV", "VEG_Probe_Rock_A"):
    me = bpy.data.objects[name].data
    for a in ("hgt", "wet"):
        src = me.attributes.get(a)
        if src and not me.attributes.get("_" + a.upper()):
            import numpy as np
            buf = np.empty(len(me.vertices), np.float32)
            src.data.foreach_get("value", buf)
            me.attributes.new("_" + a.upper(), "FLOAT", "POINT").data.foreach_set("value", buf)
    if not me.color_attributes:
        import numpy as np
        ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", np.tile(np.array([0.5, 0.6, 0.7, 1.0], np.float32), len(me.vertices)))
vl.update()
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
print("GLTF depsgraph ok, objects:", len(dg.objects))
for o in bpy.context.view_layer.objects:
    o.select_set(False)
for n_ in ("VEG_Probe_TrunkUV", "VEG_Probe_Rock_A"):
    bpy.data.objects[n_].select_set(True)
path = OUT + "probe_check.glb"
props = {p_.identifier for p_ in bpy.ops.export_scene.gltf.get_rna_type().properties}
print("GLTF has use_active_scene:", "use_active_scene" in props, "| use_visible:", "use_visible" in props, "| use_active_collection:", "use_active_collection" in props,
      "| collection:", "collection" in props)
# use_active_scene=True：不加的话，文件里另一个场景（默认的 Scene）中处于选中状态的 Cube 也会被带出去（实测）
r = bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, use_active_scene=True, export_attributes=True,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_materials="PLACEHOLDER", export_yup=True)
print("GLTF_EXPORT", r, os.path.getsize(path))
with open(path, "rb") as f:
    magic, ver, total = struct.unpack("<III", f.read(12))
    clen, ctype = struct.unpack("<II", f.read(8))
    js = json.loads(f.read(clen))
print("GLTF asset", js.get("asset"))
for me in js["meshes"]:
    for pr in me["primitives"]:
        print("GLTF mesh", me["name"], "attrs", sorted(pr["attributes"].keys()), "material", js["materials"][pr["material"]]["name"] if "material" in pr else None)
print("GLTF nodes", [(n.get("name"), n.get("translation")) for n in js["nodes"]])
