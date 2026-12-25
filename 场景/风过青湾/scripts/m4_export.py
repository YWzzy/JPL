"""《风过青湾》M4 资产 → 网页资产包。在 Blender 里由各资产脚本调用：

    X = K.load("m4_export"); X.export("cottage", coll)        # coll 为集合或集合名

写出 网页预览/public/assets/m4/<name>.json + .bin，并把用到的贴图转成 jpg。坐标不变（Z 朝上、米）。
命名约定（集合内的物体）：
  普通网格           直接导出；每个物体的原点 = 它的转轴，物体名原样保留（DOOR_main、BUCKET、BELL…）
  COL_*   立方体网格  碰撞盒：取包围盒，只认绕 Z 的旋转，不画出来
  WALK_*  低面网格    能站上去的面（地板、台阶斜坡、屋面、桥面），不画出来
  MARK_<类别>_*  空物体  标记点：位置 + 朝向（物体的 -Y 为正面），类别如 door / seat / window / smoke / lantern / bell
材质：m4_kit 的 mat_paint / mat_flat / mat_plant 已自带网页参数（自定义属性 wb_web）。自写材质请自行设置 mat["wb_web"] = json。
网格属性：col（点，线性倍率 RGB）、occ（点）、wear（面）、sway（点，随风摆动量，米）。缺省为 1、0、0、0。
骨骼：网格带 Armature 修改器时导出蒙皮（每点最多 4 根骨头），骨架取静止姿势。
"""
import json
import math
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "网页预览", "public", "assets", "m4")


class Bin:
    def __init__(self):
        self.b = bytearray()

    def put(self, arr, dtype):
        self.b.extend(b"\0" * ((-len(self.b)) % 4))
        at = len(self.b)
        self.b.extend(np.ascontiguousarray(arr, dtype=dtype).tobytes())
        return at


def _raw(data, key, w, dtype=np.float32):
    a = np.empty(len(data) * w, dtype)
    if len(data):
        data.foreach_get(key, a)
    return a.reshape(-1, w)


def _corner(me, name, prop, w, li, vi, fi, default):
    """任意域的属性 → 逐角取值。"""
    at = me.attributes.get(name)
    if at is None:
        return np.broadcast_to(np.asarray(default, np.float32), (len(li), w)).copy()
    v = _raw(at.data, prop, w)
    return v[{"POINT": vi, "CORNER": li, "FACE": fi}[at.domain]]


def _q16(a):
    lo, hi = a.min(0), a.max(0)
    k = np.where(hi - lo > 1e-9, hi - lo, 1.0)
    return np.round((a - lo) / k * 65535).astype(np.uint16), lo.tolist(), (lo + k).tolist()


def _textures(spec):
    """贴图转 jpg（已有且较新就跳过）。来源：贴图_M4/<tex>_col|_brk.png，或 .blend 里同名图像。"""
    tex = spec.get("tex")
    if not tex:
        return
    os.makedirs(os.path.join(OUT, "tex"), exist_ok=True)
    for sfx in ("_col", "_brk"):
        dst = os.path.join(OUT, "tex", tex + sfx + ".jpg")
        src = os.path.join(os.path.dirname(HERE), "贴图_M4", tex + sfx + ".png")
        if os.path.exists(dst) and (not os.path.exists(src) or os.path.getmtime(dst) >= os.path.getmtime(src)):
            continue
        im = bpy.data.images.load(src, check_existing=False) if os.path.exists(src) else bpy.data.images[tex + sfx]
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        tmp = bpy.data.images.new("X_jpg", *im.size, alpha=False)
        tmp.colorspace_settings.name = im.colorspace_settings.name
        tmp.pixels.foreach_set(px)
        tmp.file_format, tmp.filepath_raw = "JPEG", dst + ".%d.tmp.jpg" % os.getpid()
        tmp.save(quality=90)
        os.replace(tmp.filepath_raw, dst)
        bpy.data.images.remove(tmp)


def _spec(mat):
    if mat is None or "wb_web" not in mat:
        raise ValueError("材质没有网页参数 wb_web：%s" % (mat.name if mat else "空材质槽"))
    s = json.loads(mat["wb_web"])
    _textures(s)
    return s


def _mesh(ob, dg, bones, bin_, mats, name_of):
    rig = next((m.object for m in ob.modifiers if m.type == "ARMATURE" and m.object), None)
    hidden = [m for m in ob.modifiers if m.type == "ARMATURE"]
    vis = [m.show_viewport for m in hidden]
    for m in hidden:
        m.show_viewport = False
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    tl = _raw(me.loop_triangles, "loops", 3, np.int32)
    tm = _raw(me.loop_triangles, "material_index", 1, np.int32)[:, 0]
    tp = _raw(me.loop_triangles, "polygon_index", 1, np.int32)[:, 0]
    co, lv = _raw(me.vertices, "co", 3), _raw(me.loops, "vertex_index", 1, np.int32)[:, 0]
    nr = _raw(me.corner_normals, "vector", 3)
    parts = []
    if bones is not None:
        idx = {b: i for i, b in enumerate(bones)}
        W = np.zeros((len(co), len(bones)), np.float32)
        gmap = [idx.get(g.name, -1) for g in ob.vertex_groups]
        for v in me.vertices:
            for g in v.groups:
                if gmap[g.group] >= 0:
                    W[v.index, gmap[g.group]] = g.weight
        top = np.argsort(-W, 1)[:, :4]
        ww = np.take_along_axis(W, top, 1)
        if (ww.sum(1) < 1e-4).any():
            raise ValueError("%s 有 %d 个顶点没有骨骼权重" % (ob.name, int((ww.sum(1) < 1e-4).sum())))
        ww = ww / ww.sum(1, keepdims=True)
        M = np.array(ob.matrix_world)            # 蒙皮网格统一到骨架空间
        if rig:
            M = np.array(rig.matrix_world.inverted()) @ M
        co = co @ M[:3, :3].T + M[:3, 3]
        nr = nr @ np.linalg.inv(M[:3, :3])
        nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
    for mi in np.unique(tm):
        mat = me.materials[mi] if mi < len(me.materials) else None
        sp = _spec(mat)
        mats[mat.name] = sp
        t = tm == mi
        li, fi = tl[t].ravel(), np.repeat(tp[t], 3)
        vi = lv[li]
        uvl = me.uv_layers.active
        uv = _raw(uvl.data, "uv", 2)[li] if uvl else np.zeros((len(li), 2), np.float32)
        col = _corner(me, "col", "color", 4, li, vi, fi, (1, 1, 1, 1))[:, :3]
        occ, wear, sway = (_corner(me, k, "value", 1, li, vi, fi, (0,)) for k in ("occ", "wear", "sway"))
        c8 = np.round(np.sqrt(np.clip(col, 0, 4) / 4) * 255).astype(np.uint8)
        a8 = np.round(np.clip(np.hstack([occ, wear, sway, np.zeros_like(occ)]), 0, 1) * 255).astype(np.uint8)
        n8 = np.round(np.clip(nr[li], -1, 1) * 127).astype(np.int8)
        cols = [co[vi].astype(np.float32), uv]
        key = np.hstack([np.round(co[vi] * 20000).astype(np.int64), n8.astype(np.int64), np.round(uv * 8192).astype(np.int64), c8.astype(np.int64), a8.astype(np.int64)] + ([vi[:, None].astype(np.int64)] if bones is not None else []))
        kv = np.ascontiguousarray(key).view([("", key.dtype)] * key.shape[1]).ravel()
        _, sel, inv = np.unique(kv, return_index=True, return_inverse=True)
        order = np.argsort(sel, kind="stable")          # 保持原来的先后，利于显卡缓存
        rank = np.empty_like(order)
        rank[order] = np.arange(len(order))
        sel, index = sel[order], rank[inv.ravel()]
        P, lo, hi = _q16(cols[0][sel])
        T, ulo, uhi = _q16(cols[1][sel])
        n = len(sel)
        it = "u16" if n < 65536 else "u32"
        p = dict(mat=mat.name, v=n, n=len(index), it=it, min=lo, max=hi, uvmin=ulo, uvmax=uhi,
                 position=bin_.put(P, "<u2"), normal=bin_.put(np.hstack([n8[sel], np.zeros((n, 1), np.int8)]), "i1"), uv=bin_.put(T, "<u2"),
                 col=bin_.put(np.hstack([c8[sel], np.full((n, 1), 255, np.uint8)]), "u1"), aux=bin_.put(a8[sel], "u1"),
                 index=bin_.put(index, "<u2" if it == "u16" else "<u4"))
        if bones is not None:
            s = vi[sel]
            w8 = np.round(ww[s] * 255).astype(np.int32)
            w8[:, 0] += 255 - w8.sum(1)
            p["skinIndex"], p["skinWeight"] = bin_.put(top[s], "u1"), bin_.put(w8, "u1")
        parts.append(p)
    ev.to_mesh_clear()
    for m, v in zip(hidden, vis):
        m.show_viewport = v
    return parts, (name_of(rig) if rig else None)


def export(name, coll, out=None):
    """导出一个集合（含子集合）。返回统计。"""
    out = out or OUT
    os.makedirs(out, exist_ok=True)
    coll = bpy.data.collections[coll] if isinstance(coll, str) else coll
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bin_, mats, skins = Bin(), {}, {}
    doc = dict(format="windbay-pack-1", name=name, bin=name + ".bin", objects=[], cols=[], walks=[], marks=[])
    for ob in sorted(coll.all_objects, key=lambda o: o.name):
        M = np.array(ob.matrix_world)
        if ob.type == "EMPTY":
            if ob.name.startswith("MARK_"):
                doc["marks"].append(dict(name=ob.name, kind=ob.name.split("_")[1], p=[round(float(v), 4) for v in M[:3, 3]], yaw=round(math.atan2(M[1, 0], M[0, 0]), 5),
                                         props={k: ob[k] for k in ob.keys() if isinstance(ob[k], (int, float, str))}))
            continue
        if ob.type != "MESH":
            continue
        if ob.name.startswith(("COL_", "WALK_")):
            v = _raw(ob.data.vertices, "co", 3)
            if ob.name.startswith("COL_"):
                yaw, s = math.atan2(M[1, 0], M[0, 0]), np.linalg.norm(M[:3, :3], axis=0)
                lo, hi = v.min(0), v.max(0)
                c = M[:3, :3] @ ((lo + hi) / 2) + M[:3, 3]
                doc["cols"].append(dict(name=ob.name, c=[round(float(q), 4) for q in c], h=[round(float(q), 4) for q in (hi - lo) / 2 * s], yaw=round(yaw, 5)))
            else:
                ob.data.calc_loop_triangles()
                t = _raw(ob.data.loop_triangles, "vertices", 3, np.int32).ravel()
                w = v @ M[:3, :3].T + M[:3, 3]
                doc["walks"].append(dict(name=ob.name, tri=np.round(w[t].astype(float), 3).ravel().tolist()))
            continue
        if not len(ob.data.polygons):
            continue
        rig = next((m.object for m in ob.modifiers if m.type == "ARMATURE" and m.object), None)
        bones = None
        if rig:
            bs = list(rig.data.bones)
            bones = [b.name for b in bs]
            if rig.name not in skins:
                skins[rig.name] = dict(bones=[dict(name=b.name, parent=bones.index(b.parent.name) if b.parent else -1,
                                                  rest=np.array((b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local).T.ravel().round(6).tolist()) for b in bs])
        parts, skin = _mesh(ob, dg, bones, bin_, mats, lambda r: r.name)
        d = dict(name=ob.name, matrix=(np.eye(4) if rig else M).T.ravel().round(6).tolist(), parts=parts,
                 props={k: ob[k] for k in ob.keys() if isinstance(ob[k], (int, float, str))})
        if skin:
            d["skin"] = skin
        doc["objects"].append(d)
    doc["materials"], doc["skins"] = mats, skins
    tris = sum(p["n"] // 3 for o in doc["objects"] for p in o["parts"])
    doc["stats"] = dict(objects=len(doc["objects"]), tris=tris, verts=sum(p["v"] for o in doc["objects"] for p in o["parts"]), bytes=len(bin_.b))
    with open(os.path.join(out, name + ".bin"), "wb") as f:
        f.write(bytes(bin_.b))
    with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("导出 %s：%s，碰撞盒 %d，可站面 %d，标记 %d" % (name, doc["stats"], len(doc["cols"]), len(doc["walks"]), len(doc["marks"])), flush=True)
    return doc["stats"]
