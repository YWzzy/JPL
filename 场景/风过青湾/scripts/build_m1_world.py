"""《风过青湾》模块一：世界地貌（地形 + 河海 + 天光）。

在 Blender 里运行：会在名为 JPL_Windbay 的独立场景中重建本模块自己的对象，不动其他场景。
    import importlib.util
    spec = importlib.util.spec_from_file_location("wb_build", "<本文件路径>")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); m.run()
"""
import importlib.util
import math
import os
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("windbay_world", os.path.join(HERE, "windbay_world.py"))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)

SCENE = "JPL_Windbay"
COLLS = ["WB_Terrain", "WB_Water", "WB_Village", "WB_Vegetation", "WB_Sky", "WB_Bird", "WB_Flight", "WB_Collision",
         "WB_Cameras"]
PAINT_RES = 2048
OUTER_RES = 1024
HAZE = "#D3E2E8"


# ----------------------------------------------------------------------------- 颜色工具（均在 sRGB 画面色里调）
def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def lin(h):
    c = hexc(h) if isinstance(h, str) else np.asarray(h, float)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)) + (1.0,)


def tones(t, pal, e=0.03):
    """三段色阶：暗 / 中 / 亮，边界窄而不硬，读起来是色块而不是渐变。"""
    dark, mid, light = (hexc(c) for c in pal)
    a = W.smoothstep(0.36 - e, 0.36 + e, t)[..., None]
    b = W.smoothstep(0.68 - e, 0.68 + e, t)[..., None]
    return dark * (1 - a) + mid * (a * (1 - b)) + light * (a * b)


def lerp(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


PAL = {
    "fresh": ("#539E2C", "#6BAC27", "#83BC34"),   # 迎风鲜绿（R07 向阳草）
    "gold": ("#96993C", "#B8AB40", "#CFC25A"),    # 略干偏金（R01 金草）
    "cool": ("#3F8F4A", "#55A446", "#6DB540"),    # 沿河偏冷
    "alpine": ("#5E7F3F", "#7A963F", "#93AA4A"),  # 高处草甸
    "rock": ("#66727A", "#8E8F88", "#B5B0A0"),    # 山岩：冷暗 / 中灰 / 暖亮
    "cliff": ("#7C5C40", "#A27947", "#C6A470"),   # 海崖暖土（R03 土路）
    "snow": ("#C3D2DE", "#E2E9ED", "#F4F6F5"),
    "sand": ("#C9B88C", "#DCCB9E", "#E9DDB6"),
}


# ----------------------------------------------------------------------------- 手绘色面
def paint(F, res_m):
    """按坡向、坡度、海拔、离岸与离河距离给地面分色。F 的各场均为 [ny, nx]。返回 sRGB RGB。"""
    X, Y, H, gx, gy = F["X"], F["Y"], F["H"], F["gx"], F["gy"]
    coast_d, river_s, river_w = F["coast_d"], F["river_s"], F["river_w"]
    L = W.SUN_TO
    slope = np.hypot(gx, gy)
    ndl = (-gx * L[0] - gy * L[1] + L[2]) / np.sqrt(1.0 + slope * slope)
    lap = (np.roll(H, 1, 0) + np.roll(H, -1, 0) + np.roll(H, 1, 1) + np.roll(H, -1, 1) - 4 * H) / (res_m * res_m)
    conc = np.clip(lap * 14.0, 0.0, 1.0)
    n_zone = W.fbm(X / 560.0, Y / 560.0, 3, seed=51)
    n_mid = W.fbm(X / 120.0, Y / 120.0, 3, seed=53)
    n_fine = W.fbm(X / max(14.0, 4 * res_m), Y / max(14.0, 4 * res_m), 2, seed=55)

    # 笔触：沿坡向（平地沿风向）拉长的条纹
    dx = gx + 0.05 * W.WIND_DIR[0]
    dy = gy + 0.05 * W.WIND_DIR[1]
    nr = np.hypot(dx, dy) + 1e-9
    dx, dy = dx / nr, dy / nr
    cell = max(3.6, 1.7 * res_m)
    st = 0.0
    for k in range(-4, 5):
        st = st + W.perlin((X + k * 0.66 * cell * dx) / cell, (Y + k * 0.66 * cell * dy) / cell, seed=61)
    st = st / 9.0 * 2.6
    # 留安静区：笔触只在一部分坡面上明显，其余地方并成大色面
    quiet = W.smoothstep(-0.2, 0.35, W.fbm(X / 260.0, Y / 260.0, 2, seed=71))
    stg = st * (0.3 + 0.7 * quiet)

    # 先分坡：向阳面偏亮偏黄，背阳面偏深；笔触只是在色面上再破一层
    t = 0.5 + 0.55 * stg + 1.1 * (ndl - 0.66) + 0.16 * n_zone
    coastal = 1.0 - W.smoothstep(30.0, 300.0, coast_d)
    near_river = 1.0 - W.smoothstep(4.0, 70.0, river_s)
    gold_score = (1.15 * coastal + 0.55 * W.smoothstep(0.2, 0.5, n_zone) * W.smoothstep(0.5, 0.85, ndl)
                  - near_river + 0.22 * n_mid + 0.25 * st)
    gold = W.smoothstep(0.52, 0.62, gold_score)
    cool_score = near_river + 0.35 * (1.0 - W.smoothstep(0.3, 0.6, ndl)) + 0.22 * n_mid + 0.2 * st - 0.05
    cool = W.smoothstep(0.55, 0.75, cool_score) * (1.0 - gold)
    col = lerp(lerp(tones(t, PAL["fresh"]), tones(t, PAL["gold"]), gold), tones(t, PAL["cool"]), cool)
    col = lerp(col, tones(t, PAL["alpine"]), W.smoothstep(150.0, 330.0, H + 45.0 * n_mid))

    # 岩面：陡处与高处；近海的陡面换成暖土海崖
    rk = W.smoothstep(0.60, 0.86, slope + 0.22 * n_fine + 0.1 * n_mid)
    rk = np.maximum(rk, 0.92 * W.smoothstep(330.0, 420.0, H + 30.0 * n_mid))
    t2 = 0.5 + 1.3 * st + 0.6 * (ndl - 0.5)
    seacliff = 1.0 - W.smoothstep(120.0, 260.0, coast_d)
    col = lerp(col, lerp(tones(t2, PAL["rock"]), tones(t2, PAL["cliff"]), seacliff), rk)

    # 雪：只压在高处和背阴沟槽，过陡的岩面留不住
    sl = 452.0 - 62.0 * (1.0 - W.smoothstep(0.2, 0.75, ndl)) - 28.0 * conc
    sl = sl + 0.13 * np.maximum(0.0, np.hypot(X, Y) - 1700.0)      # 远山雪线抬高，只留雪脊
    snow = W.smoothstep(sl - 7.0, sl + 7.0, H + 20.0 * n_mid + 9.0 * n_fine)
    snow = snow * (1.0 - W.smoothstep(1.15, 1.7, slope + 0.2 * n_fine))
    col = lerp(col, tones(0.5 + 0.9 * (ndl - 0.45) + 0.5 * st, PAL["snow"]), snow)

    # 沙岸与水下
    beach = (1.0 - W.smoothstep(1.4, 3.4, H + 0.9 * n_fine + 0.6 * n_mid)) * (1.0 - W.smoothstep(60.0, 140.0, coast_d))
    beach = beach * (1.0 - rk)
    sand = lerp(np.broadcast_to(hexc("#B7A983"), col.shape), tones(0.5 + 0.8 * st + 0.3 * n_mid, PAL["sand"]),
                W.smoothstep(0.1, 0.7, H))
    col = lerp(col, sand, beach)
    # 河岸：上游碎石、下游湿土；河床
    bank = (1.0 - W.smoothstep(0.4, 3.6, river_s + 1.5 * n_fine)) * (river_s >= 0)
    upstream = W.smoothstep(55.0, 140.0, river_w)
    bank_col = lerp(np.broadcast_to(hexc("#6B7440"), col.shape), tones(t2, PAL["rock"]), upstream)
    col = lerp(col, bank_col, bank)
    bed = (river_s < 0).astype(float)
    col = lerp(col, np.broadcast_to(hexc("#4A8A86"), col.shape), bed)
    under = W.smoothstep(0.0, 4.0, -H) * (coast_d < 200.0)
    col = lerp(col, np.broadcast_to(hexc("#2F8A8C"), col.shape), under)
    return np.clip(col, 0.0, 1.0)


def fields_at(xs, ys, hf, res, half):
    """把高度场相关的量上采样到贴图分辨率。"""
    px = -half + (np.arange(res) + 0.5) * (2 * half / res)
    X, Y = np.meshgrid(px, px)
    cell = xs[1] - xs[0]
    gy, gx = np.gradient(hf["h"], cell)
    F = {"X": X, "Y": Y}
    for k, g in (("H", hf["h"]), ("gx", gx), ("gy", gy), ("coast_d", hf["coast_d"]), ("river_s", hf["river_s"]),
                 ("river_w", hf["river_w"])):
        F[k] = W.bilinear(g, xs, ys, X, Y)
    return F


def to_image(name, rgb, alpha=None, colorspace="sRGB"):
    h, w = rgb.shape[:2]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.colorspace_settings.name = colorspace      # 必须先设：改色彩空间会重置已写入的像素
    a = np.ones((h, w, 1)) if alpha is None else alpha[..., None]
    img.pixels.foreach_set(np.concatenate([rgb, a], -1).astype(np.float32).ravel())
    img.update()
    img.pack()
    return img


# ----------------------------------------------------------------------------- 场景骨架
def get_scene():
    sc = bpy.data.scenes.get(SCENE)
    if sc is None:
        sc = bpy.data.scenes.new(SCENE)
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    root = bpy.data.collections.get(SCENE)
    if root is None:
        root = bpy.data.collections.new(SCENE)
    if root.name not in sc.collection.children:
        sc.collection.children.link(root)
    for n in COLLS:
        c = bpy.data.collections.get(n) or bpy.data.collections.new(n)
        if c.name not in root.children:
            root.children.link(c)
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    vs = sc.view_settings
    for attr, val in (("view_transform", "Standard"), ("look", "None"), ("exposure", 0.0), ("gamma", 1.0)):
        try:
            setattr(vs, attr, val)
        except Exception as ex:  # 不同版本的枚举名可能不同，保留默认即可
            print("view setting skipped:", attr, ex)
    return sc


def put(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    bpy.data.collections[coll].objects.link(obj)


def fresh_mesh_object(name, coll):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    put(ob, coll)
    return ob, me


def grid_mesh(me, xs, ys, h, half, quad_mask=None):
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys)
    co = np.stack([X, Y, h], -1).reshape(-1, 3)
    ix, iy = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
    v00 = (iy * nx + ix).ravel()
    quads = np.stack([v00, v00 + 1, v00 + nx + 1, v00 + nx], 1)
    if quad_mask is not None:
        quads = quads[quad_mask.ravel()]
        used, inv = np.unique(quads, return_inverse=True)
        co = co[used]
        quads = inv.reshape(-1, 4)
    nq = len(quads)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(nq * 4)
    me.loops.foreach_set("vertex_index", quads.astype(np.int32).ravel())
    me.polygons.add(nq)
    me.polygons.foreach_set("loop_start", np.arange(0, nq * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(nq, 4, np.int32))
    uv = me.uv_layers.new(name="UVMap")
    uvs = (co[quads.ravel(), :2] + half) / (2 * half)
    uv.data.foreach_set("uv", uvs.astype(np.float32).ravel())
    me.update()
    me.validate()
    me.polygons.foreach_set("use_smooth", np.ones(nq, bool))
    me.update()


# ----------------------------------------------------------------------------- 节点小工具
class NT:
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()
        self.x = 0

    def node(self, kind, **props):
        n = self.t.nodes.new(kind)
        self.x += 190
        n.location = (self.x, -120 * (len(self.t.nodes) % 5))
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.t.links.new(a, b)

    def put(self, sock, val):
        if hasattr(val, "is_linked") or isinstance(val, bpy.types.NodeSocket):
            self.link(val, sock)
        elif isinstance(val, str):
            sock.default_value = lin(val)
        else:
            sock.default_value = val

    def mix(self, fac, a, b, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        ins = {s.identifier: s for s in n.inputs}
        self.put(ins["Factor_Float"], fac)
        self.put(ins["A_Color"], a)
        self.put(ins["B_Color"], b)
        return next(o for o in n.outputs if o.identifier == "Result_Color")

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(n.inputs[i], v)
        return n.outputs[0]

    def ramp(self, fac, stops, interp="LINEAR"):
        n = self.node("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(0.5)
        for e, (pos, c) in zip(cr.elements, stops):
            e.position = pos
            e.color = lin(c) if isinstance(c, str) else (c, c, c, 1.0)
        self.put(n.inputs[0], fac)
        return n.outputs[0]

    def smooth(self, val, lo, hi):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], val)
        n.inputs["From Min"].default_value = lo
        n.inputs["From Max"].default_value = hi
        return n.outputs[0]

    def lit(self, lo=0.2, hi=0.55):
        """受光系数：白色漫反射经 Shader to RGB 取亮度（仅 EEVEE），含山体与云的投影。"""
        d = self.node("ShaderNodeBsdfDiffuse")
        d.inputs["Color"].default_value = (1, 1, 1, 1)
        s = self.node("ShaderNodeShaderToRGB")
        self.link(d.outputs[0], s.inputs[0])
        bw = self.node("ShaderNodeRGBToBW")
        self.link(s.outputs[0], bw.inputs[0])
        return self.smooth(bw.outputs[0], lo, hi)

    def haze(self, col, scale=11000.0, cap=0.9):
        """空气透视：按视距并入山雾色，远山降对比。不是体积雾。"""
        cam = self.node("ShaderNodeCameraData")
        e = self.math("POWER", 2.718281828, self.math("MULTIPLY", cam.outputs["View Distance"], -1.0 / scale))
        f = self.math("MULTIPLY", self.math("SUBTRACT", 1.0, e), cap)
        return self.mix(f, col, HAZE)

    def emit(self, col):
        em = self.node("ShaderNodeEmission")
        self.put(em.inputs["Color"], col)
        out = self.node("ShaderNodeOutputMaterial")
        self.link(em.outputs[0], out.inputs["Surface"])


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, NT(m.node_tree)


def mat_ground(name, img, haze_scale=11000.0):
    m, nt = new_mat(name)
    tex = nt.node("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="EXTEND")
    # 近看时的细笔触：顺风向拉长的轻微明暗，避免贴近地面只剩一片糊色
    tc = nt.node("ShaderNodeTexCoord")
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.atan2(W.WIND_DIR[1], W.WIND_DIR[0]))
    mp.inputs["Scale"].default_value = (0.5, 2.2, 2.2)
    nt.link(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 2.0
    nt.link(mp.outputs[0], nz.inputs["Vector"])
    stroke = nt.ramp(nz.outputs[0], [(0.36, 0.93), (0.45, 1.0), (0.6, 1.0), (0.69, 1.05)])
    near = nt.node("ShaderNodeCameraData")
    fade = nt.smooth(near.outputs["View Distance"], 140.0, 25.0)
    stroke = nt.mix(fade, (1, 1, 1, 1), stroke)
    base = nt.mix(1.0, tex.outputs["Color"], stroke, "MULTIPLY")
    # 背光面：压暗并偏冷，保留本地颜色
    shade = nt.mix(1.0, base, (0.40, 0.42, 0.58, 1.0), "MULTIPLY")
    shade = nt.mix(1.0, shade, (0.008, 0.011, 0.03, 1.0), "ADD")
    col = nt.mix(nt.lit(0.42, 1.3), shade, base)
    nt.emit(nt.haze(col, haze_scale))
    return m


def mat_sea(img_core, img_outer):
    m, nt = new_mat("MAT_Water_Sea")
    tc = nt.node("ShaderNodeTexCoord")

    def depth(img, half):
        mp = nt.node("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (0.5, 0.5, 0)
        mp.inputs["Scale"].default_value = (0.5 / half, 0.5 / half, 1)
        nt.link(tc.outputs["Object"], mp.inputs["Vector"])
        t = nt.node("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="EXTEND")
        nt.link(mp.outputs[0], t.inputs["Vector"])
        return t.outputs["Color"]

    sx = nt.node("ShaderNodeSeparateXYZ")
    nt.link(tc.outputs["Object"], sx.inputs[0])
    inside = nt.math("MULTIPLY",
                     nt.math("LESS_THAN", nt.math("ABSOLUTE", sx.outputs[0]), W.TERRAIN_HALF - 4.0),
                     nt.math("LESS_THAN", nt.math("ABSOLUTE", sx.outputs[1]), W.TERRAIN_HALF - 4.0))
    d = nt.mix(inside, depth(img_outer, W.OUTER_HALF), depth(img_core, W.TERRAIN_HALF))
    sep = nt.node("ShaderNodeSeparateColor")
    nt.link(d, sep.inputs[0])
    dep = sep.outputs[0]          # 0 = 岸线，1 = 水深 ≥ 12 m
    cam = nt.node("ShaderNodeCameraData")
    far = nt.smooth(cam.outputs["View Distance"], 250.0, 1700.0)
    # 色区：浅滩 → 近海青 → 远海蓝
    c = nt.ramp(dep, [(0.0, "#7CC6B8"), (0.10, "#3FA7A0"), (0.34, "#2D9693"), (1.0, "#1F7F97")])
    c = nt.mix(nt.math("MULTIPLY", far, 0.8), c, "#1C7793")
    # 短横浪纹：顺岸线拉长、稀疏、断续
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(45))
    mp.inputs["Scale"].default_value = (0.03, 0.22, 1.0)
    nt.link(tc.outputs["Object"], mp.inputs["Vector"])
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 1.5
    nt.link(mp.outputs[0], nz.inputs["Vector"])
    crest = nt.ramp(nz.outputs[0], [(0.685, 0.0), (0.70, 1.0)])
    dark = nt.ramp(nz.outputs[0], [(0.33, 1.0), (0.37, 0.0)])
    c = nt.mix(nt.math("MULTIPLY", dark, 0.22), c, "#176A87")
    c = nt.mix(nt.math("MULTIPLY", nt.math("MULTIPLY", crest, nt.smooth(far, 1.0, 0.25)), 0.6), c, "#86C6CC")
    # 近岸浪边：只在很浅处，被噪声打断
    mp2 = nt.node("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.07, 0.07, 1.0)
    nt.link(tc.outputs["Object"], mp2.inputs["Vector"])
    nz2 = nt.node("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 1.0
    nt.link(mp2.outputs[0], nz2.inputs["Vector"])
    foam = nt.math("MULTIPLY", nt.smooth(dep, 0.055, 0.012), nt.ramp(nz2.outputs[0], [(0.44, 0.0), (0.5, 1.0)]))
    c = nt.mix(nt.math("MULTIPLY", foam, 0.85), c, "#EAF2EC")
    c = nt.mix(nt.lit(0.15, 0.45), nt.mix(1.0, c, (0.62, 0.68, 0.82, 1.0), "MULTIPLY"), c)
    nt.emit(nt.haze(c, 14000.0, 0.92))
    return m


def mat_river():
    m, nt = new_mat("MAT_Water_River")

    def attr(name):
        a = nt.node("ShaderNodeAttribute", attribute_name=name)
        return a.outputs["Fac"]

    edge, steep, seaward = attr("edge"), attr("steep"), attr("seaward")
    uv = nt.node("ShaderNodeTexCoord")
    # 岸影在两侧，中间映天
    c = nt.mix(nt.smooth(edge, 0.35, 1.0), "#52A6CC", "#2E7566")
    # 局部见底的浅水
    mp0 = nt.node("ShaderNodeMapping")
    mp0.inputs["Scale"].default_value = (2.2, 1.1, 1.0)
    nt.link(uv.outputs["UV"], mp0.inputs["Vector"])
    nz0 = nt.node("ShaderNodeTexNoise")
    nz0.inputs["Scale"].default_value = 1.0
    nt.link(mp0.outputs[0], nz0.inputs["Vector"])
    shallow = nt.math("MULTIPLY", nt.ramp(nz0.outputs[0], [(0.56, 0.0), (0.62, 1.0)]), nt.smooth(edge, 0.25, 0.8))
    c = nt.mix(nt.math("MULTIPLY", shallow, 0.7), c, "#6E9F7E")
    # 横向断开的反光
    mp = nt.node("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.3, 9.0, 1.0)
    nt.link(uv.outputs["UV"], mp.inputs["Vector"])
    nz = nt.node("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 1.0
    nt.link(mp.outputs[0], nz.inputs["Vector"])
    glint = nt.math("MULTIPLY", nt.ramp(nz.outputs[0], [(0.63, 0.0), (0.66, 1.0)]), nt.smooth(edge, 0.95, 0.4))
    c = nt.mix(nt.math("MULTIPLY", glint, 0.75), c, "#BFE3EE")
    # 跌水：陡段顺流的白水
    mp3 = nt.node("ShaderNodeMapping")
    mp3.inputs["Scale"].default_value = (14.0, 1.6, 1.0)
    nt.link(uv.outputs["UV"], mp3.inputs["Vector"])
    nz3 = nt.node("ShaderNodeTexNoise")
    nz3.inputs["Scale"].default_value = 1.0
    nt.link(mp3.outputs[0], nz3.inputs["Vector"])
    white = nt.math("MULTIPLY", nt.ramp(nz3.outputs[0], [(0.42, 0.0), (0.52, 1.0)]), nt.smooth(steep, 0.09, 0.26))
    c = nt.mix(nt.math("MULTIPLY", white, 0.9), c, "#EDF4F2")
    # 入海处并入近海色，接合处不出色差
    c = nt.mix(seaward, c, "#6BBDB3")
    c = nt.mix(nt.lit(0.15, 0.45), nt.mix(1.0, c, (0.55, 0.62, 0.8, 1.0), "MULTIPLY"), c)
    nt.emit(nt.haze(c))
    return m


# ----------------------------------------------------------------------------- 各部件
def build_terrain(world):
    xs, ys, core = world["xs"], world["ys"], world["core"]
    ob, me = fresh_mesh_object("TER_Core", "WB_Terrain")
    grid_mesh(me, xs, ys, core["h"], W.TERRAIN_HALF)
    F = fields_at(xs, ys, core, PAINT_RES, W.TERRAIN_HALF)
    img = to_image("TEX_Terrain_Core", paint(F, 2 * W.TERRAIN_HALF / PAINT_RES))
    me.materials.append(mat_ground("MAT_Terrain_Core", img))

    oxs, oys, outer = world["oxs"], world["oys"], world["outer"]
    ob2, me2 = fresh_mesh_object("TER_Outer", "WB_Terrain")
    cx = 0.5 * (oxs[:-1] + oxs[1:])
    QX, QY = np.meshgrid(cx, 0.5 * (oys[:-1] + oys[1:]))
    hole = (np.abs(QX) < W.TERRAIN_HALF) & (np.abs(QY) < W.TERRAIN_HALF)
    grid_mesh(me2, oxs, oys, outer["h"], W.OUTER_HALF, quad_mask=~hole)
    F2 = fields_at(oxs, oys, outer, OUTER_RES, W.OUTER_HALF)
    img2 = to_image("TEX_Terrain_Outer", paint(F2, 2 * W.OUTER_HALF / OUTER_RES))
    me2.materials.append(mat_ground("MAT_Terrain_Outer", img2, 6000.0))   # 远山降对比，让双峰的雪脊先被看到

    def depth_img(name, H):
        d = np.clip(-H / 12.0, 0.0, 1.0)
        return to_image(name, np.stack([d, d, d], -1), colorspace="Non-Color")

    return depth_img("TEX_SeaDepth_Core", F["H"]), depth_img("TEX_SeaDepth_Outer", F2["H"])


def build_water(world, depth_core, depth_outer):
    r = world["river"]
    # 海面：一张到地平线的平面，Z = 0
    ob, me = fresh_mesh_object("WAT_Sea", "WB_Water")
    R = 45000.0
    me.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat_sea(depth_core, depth_outer))
    ob.visible_shadow = False

    # 河带：沿中心线每 3 m 一个横断面，横向水平、纵向随水面高程下降
    n_end = int(np.searchsorted(r.s, r.ribbon_end))
    ids = np.arange(0, n_end, 6)
    c, t = r.xy[ids], r.tan[ids]
    nrm = np.stack([-t[:, 1], t[:, 0]], 1)
    hw, w, s = r.hw[ids], r.w[ids], r.s[ids]
    steep = np.abs(np.gradient(r.w, r.s))[ids]
    seaward = W.smoothstep(r.anchor_s[4] - 70.0, r.anchor_s[4] + 30.0, s)
    cross = [-1.0, -0.55, 0.0, 0.55, 1.0]
    verts, edge_a, steep_a, sea_a, uvs = [], [], [], [], []
    for f in cross:
        off = f * hw + (5.0 * np.sign(f) if abs(f) == 1.0 else 0.0)
        p = c + nrm * off[:, None]
        verts.append(np.stack([p[:, 0], p[:, 1], w], 1))
        edge_a.append(np.abs(off) / hw)
        steep_a.append(steep)
        sea_a.append(seaward)
        uvs.append(np.stack([off / 24.0, s / 24.0], 1))
    nc, ns = len(cross), len(ids)
    V = np.stack(verts, 1).reshape(-1, 3)          # 索引 = i * nc + j
    A_edge = np.stack(edge_a, 1).ravel()
    A_steep = np.stack(steep_a, 1).ravel()
    A_sea = np.stack(sea_a, 1).ravel()
    UV = np.stack(uvs, 1).reshape(-1, 2)
    faces = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j)
             for i in range(ns - 1) for j in range(nc - 1)]
    # 山泉小潭：起点后方补半圆
    base = len(V)
    rad = hw[0] + 5.0
    ang0 = math.atan2(nrm[0, 1], nrm[0, 0])
    fan = [(c[0, 0] + rad * math.cos(ang0 + math.pi * k / 8), c[0, 1] + rad * math.sin(ang0 + math.pi * k / 8), w[0])
           for k in range(1, 8)]
    V = np.vstack([V, np.array(fan)])
    A_edge = np.r_[A_edge, np.full(7, rad / hw[0])]
    A_steep = np.r_[A_steep, np.zeros(7)]
    A_sea = np.r_[A_sea, np.zeros(7)]
    UV = np.vstack([UV, np.array([[math.cos(math.pi * k / 8) * rad / 24.0, -math.sin(math.pi * k / 8) * rad / 24.0]
                                  for k in range(1, 8)])])
    ring = [4] + [base + k for k in range(7)] + [0]   # 左岸外缘 → 半圆 → 右岸外缘
    faces += [(2, ring[k + 1], ring[k]) for k in range(len(ring) - 1)]
    faces += [(2, 1, 0), (2, 4, 3)]

    ob2, me2 = fresh_mesh_object("WAT_River", "WB_Water")
    me2.from_pydata(V.tolist(), [], faces)
    me2.update()
    for name, arr in (("edge", A_edge), ("steep", A_steep), ("seaward", A_sea)):
        a = me2.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", arr.astype(np.float32))
    uvl = me2.uv_layers.new(name="UVMap")
    li = np.zeros(len(me2.loops), np.int32)
    me2.loops.foreach_get("vertex_index", li)
    uvl.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
    me2.polygons.foreach_set("use_smooth", np.ones(len(me2.polygons), bool))
    # 法线统一朝上
    nz = np.zeros(len(me2.polygons) * 3)
    me2.polygons.foreach_get("normal", nz)
    if (nz.reshape(-1, 3)[:, 2] < 0).mean() > 0.5:
        me2.flip_normals()
    me2.materials.append(mat_river())
    ob2.visible_shadow = False


def build_sky(sc):
    # 天空：相机看到的是手绘感的蓝青渐变；给场景补光的是一层均匀的冷天光
    wd = bpy.data.worlds.get("WORLD_Windbay") or bpy.data.worlds.new("WORLD_Windbay")
    wd.use_nodes = True
    nt = NT(wd.node_tree)
    tc = nt.node("ShaderNodeTexCoord")
    sx = nt.node("ShaderNodeSeparateXYZ")
    nt.link(tc.outputs["Generated"], sx.inputs[0])
    up = nt.math("ADD", nt.math("MULTIPLY", sx.outputs[2], 0.5), 0.5)
    sky = nt.ramp(up, [(0.0, HAZE), (0.5, HAZE), (0.535, "#9CCFE6"), (0.62, "#4AA7D2"), (0.78, "#1489BE"),
                       (1.0, "#0570A8")])
    lp = nt.node("ShaderNodeLightPath")
    col = nt.mix(lp.outputs["Is Camera Ray"], (0.30, 0.36, 0.46, 1.0), sky)
    bg = nt.node("ShaderNodeBackground")
    nt.link(col, bg.inputs["Color"])
    out = nt.node("ShaderNodeOutputWorld")
    nt.link(bg.outputs[0], out.inputs["Surface"])
    sc.world = wd

    ob = bpy.data.objects.get("SUN_Main")
    if ob is None:
        ob = bpy.data.objects.new("SUN_Main", bpy.data.lights.new("SUN_Main", "SUN"))
    put(ob, "WB_Sky")
    ob.data.energy = 4.0
    ob.data.color = (1.0, 0.95, 0.84)
    ob.data.angle = math.radians(3.0)
    ob.location = (-600.0, -600.0, 900.0)
    ob.rotation_euler = (-Vector(W.SUN_TO)).to_track_quat("-Z", "Y").to_euler()


def mat_cloud():
    m, nt = new_mat("MAT_Sky_Cloud")
    hgt = nt.node("ShaderNodeAttribute", attribute_name="hgt").outputs["Fac"]
    geo = nt.node("ShaderNodeNewGeometry")
    dot = nt.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    nt.link(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = tuple(W.SUN_TO)
    nl = nt.math("ADD", nt.math("MULTIPLY", dot.outputs["Value"], 0.5), 0.5)
    v = nt.math("ADD", nt.math("MULTIPLY", hgt, 0.45), nt.math("MULTIPLY", nl, 0.6))
    # 亮顶、冷灰云腹；中间一道较硬的边，其余柔和
    c = nt.ramp(v, [(0.10, "#A9B8C7"), (0.32, "#C6D0D9"), (0.46, "#DEE5E8"), (0.52, "#F0F1EB"), (0.85, "#FCFAF1")])
    nt.emit(nt.haze(c, 16000.0, 0.8))
    return m


def _unit_sphere():
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    v = np.array([x.co[:] for x in bm.verts])
    f = np.array([[x.index for x in face.verts] for face in bm.faces])
    bm.free()
    return v, f


def cloud_puffs(rng, length, width, height):
    """一朵云 = 几个大小悬殊的隆起；云底压平。返回 [(x, y, z, r)]。"""
    puffs = []
    n_core = int(rng.integers(3, 6))
    for i in range(n_core):
        u = (i + 0.5) / n_core - 0.5
        r = height * (0.42 + 0.42 * (1.0 - abs(2 * u)) * rng.uniform(0.8, 1.2))
        puffs.append((u * length * 0.8 + rng.normal(0, 0.04 * length), rng.normal(0, 0.1 * width), r * 0.5, r))
    for (x, y, z, r) in list(puffs):
        for _ in range(int(rng.integers(3, 6))):
            a = rng.uniform(0, 2 * math.pi)
            el = rng.uniform(-0.05, 1.0)
            r2 = r * rng.uniform(0.32, 0.62)
            d = r * 0.78
            puffs.append((x + d * math.cos(a) * math.cos(el) * 1.25, y + d * math.sin(a) * math.cos(el) * width / length * 1.6,
                          max(z + d * math.sin(el), r2 * 0.45), r2))
    for (x, y, z, r) in list(puffs[n_core:]):  # 再长一层更小的，破掉圆球轮廓
        for _ in range(int(rng.integers(1, 4))):
            a = rng.uniform(0, 2 * math.pi)
            el = rng.uniform(0.1, 1.2)
            r2 = r * rng.uniform(0.35, 0.6)
            puffs.append((x + r * 0.8 * math.cos(a) * math.cos(el), y + r * 0.8 * math.sin(a) * math.cos(el),
                          z + r * 0.8 * math.sin(el), r2))
    for _ in range(int(rng.integers(3, 6))):   # 云脚的小团
        r2 = height * rng.uniform(0.14, 0.24)
        puffs.append((rng.uniform(-0.55, 0.55) * length, rng.uniform(-0.5, 0.5) * width, r2 * 0.4, r2))
    return puffs


CLOUDS = [  # (x, y, 云底高度, 长, 宽, 厚, 朝向角)
    # 核心区上空：给草原和海湾投云影，可飞到；避开「从海上俯瞰河道」的视线
    (560.0, 420.0, 640.0, 520.0, 300.0, 170.0, 0.5),
    (-80.0, -700.0, 700.0, 460.0, 260.0, 150.0, 0.2),
    (1180.0, -120.0, 720.0, 560.0, 300.0, 180.0, 0.9),
    (60.0, 900.0, 720.0, 420.0, 240.0, 140.0, -0.3),
    (-1050.0, -260.0, 680.0, 480.0, 280.0, 160.0, 0.6),
    (240.0, -1300.0, 800.0, 520.0, 280.0, 170.0, 0.1),
    # 山腰云：断开成几段，鞍部（风口）前后留空
    (-1030.0, 640.0, 330.0, 380.0, 190.0, 70.0, 1.0),
    (-420.0, 1100.0, 320.0, 400.0, 200.0, 75.0, 0.4),
    (-1130.0, 1030.0, 300.0, 420.0, 210.0, 80.0, -0.5),
]
# 远处贴着地平线的一圈大积云
_rng = np.random.default_rng(7)
for _k in range(18):
    _a = 2 * math.pi * (_k + _rng.uniform(-0.3, 0.3)) / 18
    _d = _rng.uniform(5200.0, 10500.0)
    _ln = _rng.uniform(1800.0, 3800.0)
    if abs(_a - 0.75 * math.pi) < 0.65:      # 西北方向留给雪脊：白云不叠在雪山后面
        continue
    CLOUDS.append((_d * math.cos(_a), _d * math.sin(_a), _rng.uniform(380.0, 820.0), _ln, _ln * 0.5,
                   _ln * _rng.uniform(0.3, 0.42), _a + math.pi / 2 + _rng.uniform(-0.4, 0.4)))


def build_clouds():
    sv, sf = _unit_sphere()
    mat = mat_cloud()
    for old in [o for o in bpy.data.objects if o.name.startswith("SKY_Cloud_")]:
        me = old.data
        bpy.data.objects.remove(old)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for i, (x, y, z, ln, wd, ht, ang) in enumerate(CLOUDS):
        rng = np.random.default_rng(100 + i)
        puffs = cloud_puffs(rng, ln, wd, ht)
        vs, fs, base = [], [], 0
        for (px, py, pz, r) in puffs:
            o = rng.uniform(0, 50, 3)
            lump = (W.perlin(sv[:, 0] * 1.7 + o[0], sv[:, 1] * 1.7 + o[1], 5)
                    + W.perlin(sv[:, 1] * 1.7 + o[1], sv[:, 2] * 1.7 + o[2], 6)
                    + W.perlin(sv[:, 0] * 1.7 + o[2], sv[:, 2] * 1.7 + o[0], 7))
            v = sv * (1.0 + 0.13 * lump[:, None]) * np.array([r * 1.15, r * 1.0, r * 0.82]) + np.array([px, py, pz])
            vs.append(v)
            fs.append(sf + base)
            base += len(sv)
        V = np.vstack(vs)
        V[:, 2] = np.where(V[:, 2] < 0.0, V[:, 2] * 0.15, V[:, 2])      # 云底压平
        top = V[:, 2].max()
        ob, me = fresh_mesh_object("SKY_Cloud_%02d" % i, "WB_Sky")
        me.from_pydata(V.tolist(), [], np.vstack(fs).tolist())
        me.update()
        a = me.attributes.new("hgt", "FLOAT", "POINT")
        a.data.foreach_set("value", np.clip(V[:, 2] / top, 0.0, 1.0).astype(np.float32))
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
        me.materials.append(mat)
        ob.location = (x, y, z)
        ob.rotation_euler = (0.0, 0.0, ang)


CAMS = {   # 名称: (位置, 注视点, 焦距)
    "CAM_Overview": ((1500.0, -1750.0, 1250.0), (-120.0, 90.0, 60.0), 32.0),
    "CAM_SpawnView": ((-250.0, 45.0, 0.0), (330.0, -230.0, 0.0), 40.0),     # Z 运行时取地面 + 10 m
    "CAM_SeaBack": ((1180.0, -1010.0, 55.0), (-260.0, 300.0, 150.0), 40.0),
    "CAM_PassBack": ((-712.0, 905.0, 425.0), (-90.0, 30.0, 20.0), 28.0),
    "CAM_RiverLow": ((70.0, -150.0, 0.0), (-170.0, 330.0, 90.0), 40.0),     # 贴近溪面逆流看山
}


def build_cameras(sc, world):
    xs, ys, h = world["xs"], world["ys"], world["core"]["h"]
    for name, (pos, look, lens) in CAMS.items():
        ob = bpy.data.objects.get(name)
        if ob is None:
            ob = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        put(ob, "WB_Cameras")
        pos, look = list(pos), list(look)
        if pos[2] == 0.0:
            g = float(W.bilinear(h, xs, ys, np.array([pos[0]]), np.array([pos[1]]))[0])
            pos[2] = max(g, 0.0) + (10.0 if name == "CAM_SpawnView" else 5.0)
        if look[2] == 0.0:
            look[2] = max(float(W.bilinear(h, xs, ys, np.array([look[0]]), np.array([look[1]]))[0]), 0.0)
        ob.location = pos
        ob.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        ob.data.lens = lens
        ob.data.sensor_width = 36.0
        ob.data.clip_start = 0.5
        ob.data.clip_end = 80000.0
    sc.camera = bpy.data.objects["CAM_Overview"]


def run(parts=("terrain", "water", "sky", "cameras")):
    t0 = time.time()
    sc = get_scene()
    world = W.build_world()
    print(W.report(world))
    if "terrain" in parts:
        dc, do = build_terrain(world)
    else:
        dc, do = bpy.data.images["TEX_SeaDepth_Core"], bpy.data.images["TEX_SeaDepth_Outer"]
    if "water" in parts:
        build_water(world, dc, do)
    if "sky" in parts:
        build_sky(sc)
        build_clouds()
    if "cameras" in parts:
        build_cameras(sc, world)
    print("built %s in %.1fs" % (list(parts), time.time() - t0))
    return world
