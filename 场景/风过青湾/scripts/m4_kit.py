"""《风过青湾》模块四：共用工具箱。M4 的房屋、羊群、花草、山体、树、云都用这一份，保证同一套光和同一种笔触。

    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("m4_kit", "<本目录>/m4_kit.py")
    K = importlib.util.module_from_spec(spec); sys.modules["m4_kit"] = K; spec.loader.exec_module(K)

里面有五样东西：
  1) Painter   把成千上万条笔触当真实色带摆好，用正交相机渲成可平铺贴图（_col 颜色 / _brk 破边）
  2) mat_paint 三段色阶手绘材质：暗 / 中 / 亮，由真实受光决定，交界线被 _brk 打成笔触边
  3) Geo 与小件 plank / stone / tube / lathe / sheet：每块板、每块石头都是真的几何，带棱边磨损
  4) bake_occ  把缝隙和檐下的遮蔽烘到顶点（occ：0 敞开，1 全挡）
  5) stage / shoot 与正式场景完全相同的光，单件资产先在这里过眼
约定：1 单位 = 1 米；资产原点在地面投影中心；正面朝 -Y；颜色参数一律写 sRGB 十六进制。
"""
import importlib.util
import json
import math
import os
import shutil
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

sys.dont_write_bytecode = True      # 不往仓库里添 __pycache__
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
ART = os.path.join(os.path.dirname(os.path.dirname(BASE)), "美术参考")
TEXDIR = os.path.join(BASE, "贴图_M4")
TAU = 2 * math.pi


def load(name):
    """按文件名加载同目录脚本，同名只加载一次。"""
    key = "wb_" + name
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, os.path.join(HERE, name + ".py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    return sys.modules[key]


V2 = load("build_m2_bank_veg")      # M2 工具：blade / spindle / flower_head / tube / Buf / Site …
B = V2.B                            # M1 工具：NT 节点助手、HAZE、天光、建网格
W = B.W                             # 世界函数库：高度场、河、噪声、SUN_TO、WIND_DIR
smoothstep, perlin, fbm = W.smoothstep, W.perlin, W.fbm


# ============================================================================ 颜色
def srgb(c):
    """十六进制或 0–1 数组 → sRGB 数组。"""
    return B.hexc(c) if isinstance(c, str) else np.asarray(c, float)


def to_lin(c):
    c = srgb(c)
    return np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)


def tint_of(target, base):
    """顶点色 = 目标色 ÷ 贴图平均色（线性），让中性贴图乘完正好落在目标色上。"""
    return to_lin(target) / np.maximum(to_lin(base), 1e-4)


def ensure_coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    par = parent if parent is not None else bpy.context.scene.collection
    if isinstance(par, str):
        par = bpy.data.collections[par]
    if not any(c.name == k.name for p in [par] for k in p.children) and not any(
            c.name in q.children for q in bpy.data.collections):
        if c.name not in bpy.context.scene.collection.children:
            par.children.link(c)
    return c


def hide_library(name):
    """原型库：不直接渲染，但仍可被几何节点当实例源。"""
    lc = V2._layer_coll(bpy.context.view_layer.layer_collection, name)
    if lc is not None:
        lc.exclude = True


# ============================================================================ 1) 逐笔作画的贴图
BRUSHES = {}        # 名称 -> 该笔刷各变体在原型集合中的序号
_BRUSH_COLL = "PAINT_Brushes"


def _brush_mesh(name, V, F, val, alp, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], F)
    me.update()
    me.attributes.new("bv", "FLOAT", "POINT").data.foreach_set("value", np.asarray(val, np.float32))
    me.attributes.new("ba", "FLOAT", "POINT").data.foreach_set("value", np.asarray(alp, np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections[_BRUSH_COLL].objects.link(ob)
    return ob


def _paint_mats():
    out = []
    for soft in (False, True):
        m = bpy.data.materials.new("PAINT_Soft" if soft else "PAINT_Hard")
        m.use_nodes = True
        nt = B.NT(m.node_tree)

        def inst(n, out_):
            return nt.node("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name=n).outputs[out_]

        val = nt.node("ShaderNodeAttribute", attribute_name="bv").outputs["Fac"]        # 鬃毛条之间的深浅
        amt = nt.math("MULTIPLY", nt.math("SUBTRACT", val, 0.5), inst("grain", "Fac"))
        gain = nt.math("ADD", 1.0, amt)
        col = nt.node("ShaderNodeVectorMath", operation="SCALE")
        nt.link(inst("rgb", "Vector"), col.inputs[0])
        nt.link(gain, col.inputs["Scale"])
        brk = nt.math("ADD", inst("brk", "Fac"), nt.math("MULTIPLY", nt.math("SUBTRACT", val, 0.5), 0.25), clamp=True)
        sw = nt.node("ShaderNodeValue", name="PASS")
        c = nt.mix(sw.outputs[0], col.outputs[0], nt.ramp(brk, [(0.0, 0.0), (1.0, 1.0)]))
        em = nt.node("ShaderNodeEmission")
        nt.link(c, em.inputs["Color"])
        o = nt.node("ShaderNodeOutputMaterial")
        if soft:
            a = nt.math("MULTIPLY", nt.node("ShaderNodeAttribute", attribute_name="ba").outputs["Fac"], inst("alp", "Fac"))
            mx = nt.node("ShaderNodeMixShader")
            nt.link(a, mx.inputs[0])
            nt.link(nt.node("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
            nt.link(em.outputs[0], mx.inputs[2])
            nt.link(mx.outputs[0], o.inputs["Surface"])
            m.surface_render_method = "DITHERED"
        else:
            nt.link(em.outputs[0], o.inputs["Surface"])
        out.append(m)
    return out


def _brushes():
    """笔刷原型：长 1（沿 X）、宽 1（沿 Y）。flat 宽笔 / dry 枯笔 / leaf 叶形 / line 细线 / dab 点 / wash 软晕。"""
    if BRUSHES:
        return
    bpy.data.collections.new(_BRUSH_COLL)
    hard, soft = _paint_mats()
    names = []

    def bristle(kind, k, lanes, dry, bend):
        rng = np.random.default_rng(1000 + 17 * k + lanes)
        Vs, Fs, val, n = [], [], [], 0
        xs = np.linspace(0, 1, 9)
        edges = np.linspace(-0.5, 0.5, lanes + 1)[None, :] * (1 - 0.10 * np.clip((xs - 0.55) / 0.45, 0, 1) ** 2)[:, None]
        edges = edges + rng.normal(0, 0.25 / lanes, (9, lanes + 1)) * (np.abs(np.linspace(-1, 1, lanes + 1)) > 0.9)
        arc = bend * ((xs - 0.5) ** 2 - 0.08)
        for j in range(lanes):
            q = abs((j + 0.5) / lanes - 0.5) * 2                              # 0 中心 → 1 边
            x0 = 0.05 * q ** 3 + rng.uniform(0, 0.03)
            x1 = 1.0 - 0.10 * q ** 2 - rng.uniform(0, 0.10 + 0.32 * dry)
            spans = [(x0, x1)]
            if dry and rng.random() < dry:                                     # 枯笔：中段或尾段断开
                g0 = rng.uniform(0.35, 0.8)
                spans = [(x0, min(g0, x1))] + ([(g0 + rng.uniform(0.05, 0.16), x1)] if g0 + 0.16 < x1 else [])
            v = rng.uniform(0, 1)
            for a, b in spans:
                t = np.linspace(a, b, 6)
                lo = np.interp(t, xs, edges[:, j]) + np.interp(t, xs, arc)
                hi = np.interp(t, xs, edges[:, j + 1]) + np.interp(t, xs, arc)
                m_ = 0.5 * (lo + hi)
                close = np.ones(6)
                close[-1] = 0.35 if dry else 0.7
                lo, hi = m_ + (lo - m_) * close * 1.02, m_ + (hi - m_) * close * 1.02
                Vs += [(x - 0.5, y, 0) for x, y in zip(t, lo)] + [(x - 0.5, y, 0) for x, y in zip(t, hi)]
                Fs += [(n + i, n + i + 1, n + 7 + i, n + 6 + i) for i in range(5)]
                val += [v] * 12
                n += 12
        names.append("%s_%d" % (kind, k))
        _brush_mesh(names[-1], Vs, Fs, val, [1.0] * len(Vs), hard)

    def shape(kind, k, prof, bend, seg=8):
        """中轴对称的单片：prof(t) 给半宽。左右两半深浅略不同，像一笔的压力差。"""
        rng = np.random.default_rng(2000 + 31 * k + len(kind))
        t = np.linspace(0, 1, seg + 1)
        w = np.array([prof(x) for x in t]) * (1 + rng.normal(0, 0.05, seg + 1))
        mid = bend * ((t - 0.5) ** 2 * 2 - 0.2) + rng.normal(0, 0.012, seg + 1)
        Vs = [(x - 0.5, m_ + s * h * 0.5, 0) for s in (-1, 0, 1) for x, m_, h in zip(t, mid, w)]
        q = seg + 1
        Fs = [(r * q + i, r * q + i + 1, (r + 1) * q + i + 1, (r + 1) * q + i) for r in (0, 1) for i in range(seg)]
        names.append("%s_%d" % (kind, k))
        _brush_mesh(names[-1], Vs, Fs, [0.35] * q + [0.5] * q + [0.7] * q, [1.0] * (3 * q), hard)

    def blob(kind, k, rough, rings, mat):
        rng = np.random.default_rng(3000 + 13 * k + len(kind))
        na = 20
        a = np.arange(na) * TAU / na
        rad = 1 + rough * (np.sin(3 * a + rng.uniform(0, 6)) * 0.5 + np.sin(5 * a + rng.uniform(0, 6)) * 0.35
                           + rng.normal(0, 0.35, na))
        Vs, al = [(0, 0, 0)], [1.0]
        for r, aa in rings:
            Vs += [(0.5 * r * q * math.cos(x), 0.5 * r * q * math.sin(x), 0) for x, q in zip(a, rad)]
            al += [aa] * na
        Fs = [(0, 1 + i, 1 + (i + 1) % na) for i in range(na)]
        for j in range(len(rings) - 1):
            o, p = 1 + j * na, 1 + (j + 1) * na
            Fs += [(o + i, p + i, p + (i + 1) % na, o + (i + 1) % na) for i in range(na)]
        names.append("%s_%d" % (kind, k))
        _brush_mesh(names[-1], Vs, Fs, [0.5] * len(Vs), al, mat)

    for k in range(6):
        b = (-0.10, 0.0, 0.10, 0.22, -0.22, 0.04)[k]
        bristle("flat", k, 9, 0.0, b * 0.6)
        bristle("dry", k, 11, 0.55, b * 0.6)
        shape("leaf", k, lambda t: math.sin(math.pi * min(1, t ** 0.62)) ** 0.8 if t < 1 else 0.0, b * 1.6)
        shape("line", k, lambda t: (min(1, t / 0.12) * (1 - t) ** 0.5), b * 2.2)
        blob("dab", k, 0.10, [(1.0, 1.0)], hard)
        blob("wash", k, 0.16, [(0.25, 1.0), (0.5, 0.82), (0.75, 0.38), (1.0, 0.0)], soft)
    order = sorted(names)
    for n in names:
        BRUSHES.setdefault(n.rsplit("_", 1)[0], []).append(order.index(n))


def _instancer(ob, coll, vec_scale=True):
    """在点上实例化集合成员：点属性 idx / rot / scl（向量）。其余点属性自动成为实例属性，材质按 INSTANCER 读取。"""
    ng = bpy.data.node_groups.new("GN_" + ob.name, "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    new, link = ng.nodes.new, ng.links.new
    gi, go = new("NodeGroupInput"), new("NodeGroupOutput")

    def attr(n, t):
        a = new("GeometryNodeInputNamedAttribute")
        a.data_type = t
        a.inputs["Name"].default_value = n
        return a.outputs["Attribute"]

    ci = new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = coll
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    ins = new("GeometryNodeInstanceOnPoints")
    ins.inputs["Pick Instance"].default_value = True
    link(gi.outputs[0], ins.inputs["Points"])
    link(ci.outputs["Instances"], ins.inputs["Instance"])
    link(attr("idx", "INT"), ins.inputs["Instance Index"])
    link(attr("rot", "FLOAT_VECTOR"), ins.inputs["Rotation"])
    link(attr("scl", "FLOAT_VECTOR" if vec_scale else "FLOAT"), ins.inputs["Scale"])
    link(ins.outputs["Instances"], go.inputs[0])
    md = ob.modifiers.new("实例", "NODES")
    md.node_group = ng
    return ng, new, link, gi, ins, attr


def _pt(me, name, typ, values):
    field = {"INT": "value", "FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[typ]
    me.attributes.new(name, typ, "POINT").data.foreach_set(
        field, np.asarray(values, np.int32 if typ == "INT" else np.float32).ravel())


class Painter:
    """在 span（米）见方的画布上逐笔作画。

    p = Painter("TEX_M4_Stone", 1024, 1.6, "#CFC4AC", seed=3)
    p.strokes(900, L=(.18,.45), W=(.05,.12), colors=["#D9CFB7","#BDB199"], ang=(0,.3), brush="flat", brk=(.1,.9))
    col, brk = p.render()
    先画的在下、后画的在上。tile=True 时四边自动接缝。
    """

    def __init__(self, name, size, span, base, tile=True, seed=0, brk0=0.5):
        _brushes()
        self.name, self.tile = name, tile
        self.size = (size, size) if np.isscalar(size) else tuple(size)
        self.span = (span, span * self.size[1] / self.size[0]) if np.isscalar(span) else tuple(span)
        self.base, self.brk0 = srgb(base), brk0
        self.rng = np.random.default_rng(seed)
        self.sets = []

    def strokes(self, n, L, W, colors=None, probs=None, ang=(0.0, 0.2), brush="flat", brk=(0.05, 0.95), jit=0.03,
                grain=0.14, alpha=1.0, mask=None, xy=None, rgb=None, flip=True):
        """铺 n 笔。长宽单位是米。
        ang   (均值, 抖动) 或 函数 (x, y) → 弧度数组
        mask  函数 (x, y) → 0..1 的保留概率
        xy    自定落点 (n, 2)；rgb 自定每笔颜色 (n, 3) sRGB 或 函数 (x, y) → (n, 3)
        grain 笔内鬃毛条的深浅差；alpha 只对 wash 生效
        """
        r = self.rng
        if xy is None:
            xy = np.stack([r.uniform(0, self.span[0], n), r.uniform(0, self.span[1], n)], 1)
        xy = np.asarray(xy, float)
        if mask is not None:
            xy = xy[r.random(len(xy)) < mask(xy[:, 0], xy[:, 1])]
        n = len(xy)
        if n == 0:
            return self
        if callable(ang):
            th = np.asarray(ang(xy[:, 0], xy[:, 1]), float)
        else:
            th = r.normal(ang[0], ang[1], n)
        if flip:
            th = th + np.pi * (r.random(n) < 0.5)
        if rgb is None:
            pal = np.array([srgb(c) for c in colors])
            c = pal[r.choice(len(pal), n, p=probs)]
        else:
            c = np.asarray(rgb(xy[:, 0], xy[:, 1]) if callable(rgb) else rgb, float)
        c = np.clip(c * r.normal(1, jit, (n, 1)), 0, 1)
        kinds = np.array(BRUSHES[brush])
        self.sets.append(dict(xy=xy, th=th, L=r.uniform(*L, n), W=r.uniform(*W, n), c=to_lin(c),
                              b=r.uniform(*brk, n), k=kinds[r.integers(0, len(kinds), n)],
                              g=np.full(n, grain), a=np.full(n, alpha)))
        return self

    def render(self, samples=24, want_brk=True, save=True, jpeg=False):
        t0 = time.time()
        cat = {k: np.concatenate([s[k] for s in self.sets]) for k in self.sets[0]}
        n0 = len(cat["L"])
        z = (np.arange(n0) + 1.0) / (n0 + 1)
        if self.tile:
            R = 0.55 * np.hypot(cat["L"], cat["W"])
            parts, zs = [cat], [z]
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    if ox == oy == 0:
                        continue
                    q = cat["xy"] + np.array([ox * self.span[0], oy * self.span[1]])
                    keep = (q[:, 0] > -R) & (q[:, 0] < self.span[0] + R) & (q[:, 1] > -R) & (q[:, 1] < self.span[1] + R)
                    d = {k: v[keep] for k, v in cat.items()}
                    d["xy"] = q[keep]
                    parts.append(d)
                    zs.append(z[keep])
            cat = {k: np.concatenate([p[k] for p in parts]) for k in cat}
            z = np.concatenate(zs)
        n = len(z)
        sc = bpy.data.scenes.new("PAINT_TMP")
        me = bpy.data.meshes.new("PAINT_Pts")
        me.vertices.add(n)
        me.vertices.foreach_set("co", np.column_stack([cat["xy"], z]).astype(np.float32).ravel())
        _pt(me, "idx", "INT", cat["k"])
        _pt(me, "rot", "FLOAT_VECTOR", np.column_stack([np.zeros((n, 2)), cat["th"]]))
        _pt(me, "scl", "FLOAT_VECTOR", np.column_stack([cat["L"], cat["W"], np.ones(n)]))
        _pt(me, "rgb", "FLOAT_VECTOR", cat["c"])
        _pt(me, "brk", "FLOAT", cat["b"])
        _pt(me, "grain", "FLOAT", cat["g"])
        _pt(me, "alp", "FLOAT", cat["a"])
        ob = bpy.data.objects.new("PAINT_Pts", me)
        sc.collection.objects.link(ob)
        ng = _instancer(ob, bpy.data.collections[_BRUSH_COLL])[0]
        cam = bpy.data.objects.new("PAINT_Cam", bpy.data.cameras.new("PAINT_Cam"))
        sc.collection.objects.link(cam)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = max(self.span)
        cam.data.clip_start, cam.data.clip_end = 0.5, 4.0
        cam.location = (self.span[0] / 2, self.span[1] / 2, 3.0)
        sc.camera = cam
        wd = bpy.data.worlds.new("PAINT_World")
        wd.use_nodes = True
        bg = next(x for x in wd.node_tree.nodes if x.type == "BACKGROUND")
        sc.world = wd
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
        sc.render.resolution_x, sc.render.resolution_y = self.size
        sc.render.resolution_percentage = 100
        sc.render.filter_size = 0.9
        sc.render.dither_intensity = 0.0
        sc.render.image_settings.color_mode = "RGB"
        out = []
        for ps, suffix in ((0.0, "_col"), (1.0, "_brk"))[:2 if want_brk else 1]:
            for mt in ("PAINT_Soft", "PAINT_Hard"):
                bpy.data.materials[mt].node_tree.nodes["PASS"].outputs[0].default_value = ps
            v = to_lin(self.base) if ps == 0 else np.full(3, self.brk0)
            bg.inputs["Color"].default_value = (*v, 1.0)
            sc.view_settings.view_transform = "Raw" if ps else "Standard"
            sc.view_settings.look = "None"
            jpg = jpeg and not ps
            sc.render.image_settings.file_format = "JPEG" if jpg else "PNG"
            sc.render.image_settings.quality = 92
            tmp = os.path.join(tempfile.gettempdir(), "m4_%d_%s%s%s" % (os.getpid(), self.name, suffix, ".jpg" if jpg else ".png"))
            sc.render.filepath = tmp
            bpy.ops.render.render(write_still=True, scene=sc.name)
            out.append(_adopt(tmp, self.name + suffix, bool(ps), save))
        for o in (ob, cam):
            bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
        bpy.data.node_groups.remove(ng)
        bpy.data.scenes.remove(sc)
        bpy.data.worlds.remove(wd)
        print("画完 %s：%d 笔，%.1fs" % (self.name, n0, time.time() - t0), flush=True)
        return out if want_brk else out[0]


def _adopt(tmp, name, data, save):
    """临时渲染结果 → 具名图像并打包；save 时把文件移到 贴图_M4 目录。"""
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    path = tmp
    if save:
        os.makedirs(TEXDIR, exist_ok=True)
        path = os.path.join(TEXDIR, name + os.path.splitext(tmp)[1])
        shutil.move(tmp, path)
    im = bpy.data.images.load(path)
    im.name = name
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    im.pack()
    return im


def tex(name, paint=None, fresh=False):
    """取贴图对 (col, brk)。磁盘上已有就直接用；否则调用 paint() 画出来。M4_REPAINT=1 或 fresh=True 强制重画。"""
    fresh = fresh or name in os.environ.get("M4_REPAINT", "").split(",") or os.environ.get("M4_REPAINT") == "1"
    got = []
    for sfx in ("_col", "_brk"):
        im = bpy.data.images.get(name + sfx)
        if im is None and not fresh:
            p = next((os.path.join(TEXDIR, name + sfx + e) for e in (".png", ".jpg")
                      if os.path.exists(os.path.join(TEXDIR, name + sfx + e))), None)
            if p:
                im = bpy.data.images.load(p)
                im.name = name + sfx
                im.colorspace_settings.name = "Non-Color" if sfx == "_brk" else "sRGB"
                im.pack()
        got.append(im)
    if None in got or fresh:
        if paint is None:
            raise FileNotFoundError("没有贴图也没有画法：" + name)
        got = list(paint())
    return got


def mean_hex(img):
    """贴图平均色（sRGB 0–1）。给 tint_of 当 base 用。"""
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    c = px.reshape(-1, 4)[:, :3]
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).mean(0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


# ============================================================================ 2) 手绘材质
def raw_light(nt, up=False, normal=None):
    """真实受光（含投影）：无遮挡的水平面 1.178，全阴影 0.354。up=True 法线固定朝上，只吃投影。"""
    d = nt.node("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    if up:
        n = nt.node("ShaderNodeCombineXYZ")
        n.inputs[2].default_value = 1.0
        nt.link(n.outputs[0], d.inputs["Normal"])
    elif normal is not None:
        nt.link(normal, d.inputs["Normal"])
    s = nt.node("ShaderNodeShaderToRGB")
    nt.link(d.outputs[0], s.inputs[0])
    bw = nt.node("ShaderNodeRGBToBW")
    nt.link(s.outputs[0], bw.inputs[0])
    return bw.outputs[0]


def attr(nt, name, out="Fac", kind="GEOMETRY"):
    return nt.node("ShaderNodeAttribute", attribute_type=kind, attribute_name=name).outputs[out]


def red(nt, sock):
    n = nt.node("ShaderNodeSeparateColor")
    nt.link(sock, n.inputs[0])
    return n.outputs[0]


def mul(nt, a, f):
    return nt.mix(1.0, a, (*f, 1.0) if len(f) == 3 else f, "MULTIPLY")


def inst_tint(nt, col, name="tint"):
    """乘上实例色；没有该实例属性时保持原色。"""
    t = attr(nt, name, "Vector", "INSTANCER")
    ln = nt.node("ShaderNodeVectorMath", operation="LENGTH")
    nt.link(t, ln.inputs[0])
    has = nt.math("GREATER_THAN", ln.outputs["Value"], 0.01)
    return nt.mix(1.0, col, nt.mix(has, (1, 1, 1, 1), t), "MULTIPLY")


def tex_pair(nt, col, brk, span, box=None, uv="UVMap", space="Object", blend=0.25):
    """采样贴图对。span = 贴图一格多少米。box=None 用 UV（UV 以米为单位）；box=True 三向投影。"""
    out = []
    if box:
        src = (nt.node("ShaderNodeNewGeometry").outputs["Position"] if space == "World"
               else nt.node("ShaderNodeTexCoord").outputs["Object"])
    else:
        src = nt.node("ShaderNodeUVMap", uv_map=uv).outputs[0]
    sp = (span, span) if np.isscalar(span) else tuple(span)
    mp = nt.node("ShaderNodeVectorMath", operation="MULTIPLY")
    nt.link(src, mp.inputs[0])
    mp.inputs[1].default_value = (1 / sp[0], 1 / sp[1], 1 / sp[0])
    for im in (col, brk):
        n = nt.node("ShaderNodeTexImage", image=im, interpolation="Linear", extension="REPEAT")
        if box:
            n.projection, n.projection_blend = "BOX", blend
        nt.link(mp.outputs[0], n.inputs["Vector"])
        out.append(n.outputs["Color"])
    return out[0], red(nt, out[1])


SHADE, MID, LIGHT = (0.27, 0.35, 0.46), (0.87, 0.83, 0.73), (1.15, 1.10, 0.98)
BOUNCE = (0.36, 0.40, 0.33)        # 朝下的暗面：草地反上来的暖绿


def paint_light(nt, base, brk, shade=SHADE, mid=MID, light=LIGHT, bounce=BOUNCE, amp=0.30, b1=(0.52, 0.80),
                b2=(1.03, 1.34), occ=True, wear=True, normal=None):
    """三段色阶。base 固有色，brk 破边。棱边磨损只提亮边，缝隙遮蔽只压暗、偏冷，不改固有色相。"""
    raw = raw_light(nt, normal=normal)
    off = nt.math("SUBTRACT", brk, 0.5)
    o = attr(nt, "occ") if occ else None
    if occ:
        raw = nt.math("MULTIPLY", raw, nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", o, 0.55)))
    s1 = nt.smooth(nt.math("ADD", raw, nt.math("MULTIPLY", off, amp)), *b1)
    hi = nt.math("ADD", raw, nt.math("MULTIPLY", off, amp * 1.35))
    if wear:
        w = attr(nt, "wear")
        hi = nt.math("ADD", hi, nt.math("MULTIPLY", w, 0.22))
        base = nt.mix(nt.math("MULTIPLY", w, 0.65), base, mul(nt, base, (1.30, 1.24, 1.14)))
    s2 = nt.smooth(hi, *b2)
    g = nt.node("ShaderNodeSeparateXYZ")
    nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
    dark = nt.mix(nt.smooth(g.outputs[2], 0.05, -0.65), mul(nt, base, shade), mul(nt, base, bounce))
    out = nt.mix(s1, dark, mul(nt, base, mid))
    out = nt.mix(s2, out, mul(nt, base, light))
    if occ:
        out = nt.mix(nt.math("MULTIPLY", o, 0.85), out, mul(nt, out, (0.46, 0.50, 0.62)))
    return out


def mat_paint(name, col, brk, span=1.0, box=None, uv="UVMap", tint=False, extra=None, haze=11000.0, space="Object", **light):
    """通用手绘材质 = 贴图 × 顶点色 col ×（可选）实例色，再过 paint_light 与空气透视。
    网格属性：col 顶点色（必有，Geo 会写）、occ 遮蔽、wear 棱边磨损；后两者缺省为 0。
    extra(nt, base, brk) → base：想在上光前改固有色（苔、水渍、积雪）时用。
    """
    m, nt = B.new_mat(name)
    c, b = tex_pair(nt, col, brk, span, box, uv, space)
    base = nt.mix(1.0, c, attr(nt, "col", "Color"), "MULTIPLY")
    if tint:
        base = inst_tint(nt, base)
    if extra:
        base = extra(nt, base, b)
    nt.emit(nt.haze(paint_light(nt, base, b, **light), haze))
    m["wb_purpose"] = "M4 手绘三段色阶"
    m["wb_web"] = json.dumps(dict(tex=col.name[:-4], span=span if np.isscalar(span) else list(span), box=bool(box)))      # 给 m4_export 用
    return m


def mat_plant(name="MAT_M4_Plant", haze=11000.0):
    """草叶与花瓣：颜色全在顶点色里，明暗与 M2 的 MAT_Veg_MeadowLeaf 同一公式，可带实例色 tint。"""
    old = bpy.data.materials.get(name)
    if old:
        return old
    m, nt = B.new_mat(name)
    c = inst_tint(nt, attr(nt, "col", "Color"))
    nt.emit(nt.haze(nt.mix(nt.smooth(raw_light(nt), 0.42, 1.30), V2._shade(nt, c), c), haze))
    m["wb_web"] = json.dumps(dict(side="double"))
    return m


def mat_flat(name, color, haze=11000.0, lo=0.42, hi=1.30):
    """单色小件（玻璃反光、眼睛、金属件）。"""
    m, nt = B.new_mat(name)
    c = (*to_lin(color), 1.0)
    nt.emit(nt.haze(nt.mix(nt.smooth(raw_light(nt), lo, hi), V2._shade(nt, c), c), haze))
    m["wb_web"] = json.dumps(dict(flat=color if isinstance(color, str) else "#%02X%02X%02X" % tuple(int(round(float(v) * 255)) for v in color)))
    return m


# ============================================================================ 3) 几何
def rot(rx=0.0, ry=0.0, rz=0.0):
    return np.array(Euler((rx, ry, rz)).to_matrix())


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def frame(x, up=(0, 0, 1)):
    """以 x 为长轴、尽量朝 up 的旋转矩阵（列向量为局部 X/Y/Z）。"""
    x = unit(x)
    y = np.cross(up, x)
    y = unit(y) if np.linalg.norm(y) > 1e-6 else np.array([0.0, 1.0, 0.0])
    return np.stack([x, y, np.cross(x, y)], 1)


class Piece:
    """一个小件：V 顶点、F 面（元组列表）、wear 每面磨损 0–1、uv 每角坐标（米）。变换方法返回自身，可连写。"""

    def __init__(self, V, F, wear=None, uv=None):
        self.V = np.asarray(V, float)
        self.F = [tuple(int(i) for i in f) for f in F]
        self.wear = np.zeros(len(self.F)) if wear is None else np.asarray(wear, float)
        self.uv = uv

    def turn(self, *a):
        self.V = self.V @ (a[0] if len(a) == 1 else rot(*a)).T
        return self

    def move(self, x=0.0, y=0.0, z=0.0):
        self.V = self.V + np.array([x, y, z])
        return self

    def size(self, x, y=None, z=None):
        self.V = self.V * np.array([x, x if y is None else y, x if z is None else z])
        return self

    def copy(self):
        return Piece(self.V.copy(), list(self.F), self.wear.copy(), None if self.uv is None else self.uv.copy())

    def box_uv(self, rng=None, along=None):
        """按面朝向投影 UV（米）。along='x' 时让 u 始终沿局部 X（木纹、草束走向）。"""
        out = []
        o = (0.0, 0.0) if rng is None else rng.uniform(0, 7, 2)
        for f in self.F:
            p = self.V[list(f)]
            n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]) if len(f) == 3 else np.cross(p[2] - p[0], p[3] - p[1]))
            ax = int(np.argmax(n))
            if along == "x":
                q = p[:, [0, 2]] if ax == 1 else p[:, [0, 1]] if ax == 2 else p[:, [1, 2]]
            else:
                q = p[:, [1, 2]] if ax == 0 else p[:, [0, 2]] if ax == 1 else p[:, [0, 1]]
            out.append(q + o)
        self.uv = np.concatenate(out)
        return self


class Geo:
    """攒小件，一次写成一个网格物体。"""

    def __init__(self):
        self.V, self.L, self.T, self.uv, self.c, self.w, self.m, self.s, self.n = [], [], [], [], [], [], [], [], 0

    def add(self, piece, col=(1, 1, 1), mat=0, smooth=False, uv=None):
        """col：线性倍率 (3,) 或逐顶点 (n,3)；mat：材质序号；smooth：是否平滑着色。"""
        V = piece.V
        k = len(V)
        self.V.append(V)
        self.L.append(np.array([i for f in piece.F for i in f], np.int64) + self.n)
        self.T.append(np.array([len(f) for f in piece.F], np.int64))
        q = piece.uv if uv is None else uv
        self.uv.append(np.zeros((sum(map(len, piece.F)), 2)) if q is None else np.asarray(q, float))
        c = np.asarray(col, float)
        self.c.append(np.broadcast_to(c, (k, 3)) if c.ndim == 1 else c)
        self.w.append(piece.wear)
        self.m.append(np.full(len(piece.F), mat, np.int32))
        self.s.append(np.full(len(piece.F), smooth, bool))
        self.n += k
        return self

    @property
    def tris(self):
        return int(sum((t - 2).sum() for t in self.T))

    def to_object(self, name, coll, mats, sharp=None):
        """sharp：平滑面里夹角大于该角度（度）的棱保持硬边。"""
        old = bpy.data.objects.get(name)
        if old:
            me0 = old.data
            bpy.data.objects.remove(old)
            if me0.users == 0:
                bpy.data.meshes.remove(me0)
        V, L, T = np.concatenate(self.V), np.concatenate(self.L), np.concatenate(self.T)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(L))
        me.loops.foreach_set("vertex_index", L.astype(np.int32))
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(T)[:-1]].astype(np.int32))
        me.polygons.foreach_set("loop_total", T.astype(np.int32))
        me.polygons.foreach_set("material_index", np.concatenate(self.m))
        me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate(self.uv).astype(np.float32).ravel())
        ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        ca.data.foreach_set("color", np.column_stack([np.concatenate(self.c), np.ones(len(V))]).astype(np.float32).ravel())
        me.attributes.new("wear", "FLOAT", "FACE").data.foreach_set("value", np.concatenate(self.w).astype(np.float32))
        me.polygons.foreach_set("use_smooth", np.concatenate(self.s))
        for mt in (mats if isinstance(mats, (list, tuple)) else [mats]):
            me.materials.append(mt)
        me.validate()
        me.update()
        if sharp is not None:
            me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(name, me)
        (bpy.data.collections[coll] if isinstance(coll, str) else coll).objects.link(ob)
        return ob


def plank(rng, L, Wd, T, bevel=0.007, segs=None, warp=0.004, chip=0.012, taper=0.0, wear=0.8):
    """木板 / 梁 / 柱：沿 +X，从 x=0 到 L，截面以 X 轴为中心（宽 Wd 沿 Y，厚 T 沿 Z）。棱边倒角、轻微翘曲、两端不齐。"""
    segs = segs or max(1, int(L / 0.6))
    b = min(bevel, 0.35 * T, 0.35 * Wd)
    y, z = Wd / 2, T / 2
    ring = np.array([(-y + b, -z), (y - b, -z), (y, -z + b), (y, z - b), (y - b, z), (-y + b, z), (-y, z - b), (-y, -z + b)])
    xs = np.linspace(0, L, segs + 1)
    off = rng.normal(0, warp, (segs + 1, 2))
    tw = rng.normal(0, 0.5 * warp / max(Wd, 0.05), segs + 1)
    e0, e1 = rng.uniform(-chip, chip, 2), rng.uniform(-chip, chip, 2)       # 两端的斜切
    V = []
    for i, x in enumerate(xs):
        k = 1 - taper * x / L
        ca, sa = math.cos(tw[i]), math.sin(tw[i])
        r = ring * k
        yy, zz = r[:, 0] * ca - r[:, 1] * sa + off[i, 0], r[:, 0] * sa + r[:, 1] * ca + off[i, 1]
        dx = (e0[0] * yy / y + e0[1] * zz / z if i == 0 else e1[0] * yy / y + e1[1] * zz / z if i == segs else 0 * yy)
        V.append(np.stack([x + dx, yy, zz], 1))
    V = np.concatenate(V)
    F, we, uv = [], [], []
    per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(ring, -1, 0) - ring, axis=1))]
    o = rng.uniform(0, 7, 2)
    for i in range(segs):
        for j in range(8):
            j2 = (j + 1) % 8
            F.append((i * 8 + j, i * 8 + j2, (i + 1) * 8 + j2, (i + 1) * 8 + j))
            we.append(wear * rng.uniform(0.45, 1.0) if j % 2 else 0.0)       # 单数面是倒角
            uv += [(xs[i], per[j]), (xs[i], per[j + 1]), (xs[i + 1], per[j + 1]), (xs[i + 1], per[j])]
    F += [tuple(range(7, -1, -1)), tuple(segs * 8 + j for j in range(8))]
    we += [0.35 * wear, 0.35 * wear]
    uv += [(0.02 * k, ring[j, 1] + ring[j, 0]) for k, j in enumerate(range(7, -1, -1))]
    uv += [(L + 0.02 * k, ring[j, 1] + ring[j, 0]) for k, j in enumerate(range(8))]
    return Piece(V, F, we, np.asarray(uv) + o)


def stone(rng, sx, sy, sz, n=3, corner=0.30, rough=0.05, cuts=2, wear=0.7, skew=0.10):
    """一块石头：圆角方块 + 歪斜 + 低频起伏 + 几刀斜切面。中心在原点，尺寸为全长宽高（米）。n 越大越细（3 → 96 面）。"""
    g = np.linspace(-1, 1, n + 2)
    idx, V, F, tag = {}, [], [], []

    def vid(p):
        k = tuple(np.round(p, 5))
        if k not in idx:
            idx[k] = len(V)
            V.append(p)
        return idx[k]

    for ax in range(3):
        for s in (-1, 1):
            for i in range(n + 1):
                for j in range(n + 1):
                    q = []
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = np.zeros(3)
                        p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, g[a], g[b]
                        q.append(vid(p))
                    F.append(tuple(q if s > 0 else q[::-1]))
                    tag.append(max(i in (0, n), j in (0, n)) * 1.0)
    V = np.array(V)
    r = 1 - corner
    core = np.clip(V, -r, r)
    d = V - core
    V = core + corner * d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * (np.linalg.norm(d, axis=1, keepdims=True) > 1e-9)
    o = rng.uniform(0, 40, 6)
    low = np.stack([perlin(V[:, 1] * 0.9 + o[0], V[:, 2] * 0.9 + o[1], 3), perlin(V[:, 2] * 0.9 + o[2], V[:, 0] * 0.9 + o[3], 4),
                    perlin(V[:, 0] * 0.9 + o[4], V[:, 1] * 0.9 + o[5], 5)], 1)
    V = V * (1 + 2.6 * rough * low) + rng.normal(0, rough * 0.22, V.shape)
    for _ in range(cuts):                                               # 斜切：把一角削平，读得出面
        nrm = unit(rng.normal(0, 1, 3) * np.array([1, 1, 0.8]))
        h = V @ nrm
        lim = rng.uniform(0.80, 0.98) * h.max()
        V = V - np.outer(np.maximum(0, h - lim) * 0.9, nrm)
    k = rng.normal(0, skew, 4)
    V[:, 0] += k[0] * V[:, 2] + k[1] * V[:, 0] * V[:, 2]                 # 上下不等宽、左右不等高，避免一排方砖
    V[:, 2] += k[2] * V[:, 0] + k[3] * V[:, 0] * V[:, 2]
    V = V * 0.5 * np.array([sx, sy, sz]) / np.maximum(np.abs(V).max(0), 1e-6)
    return Piece(V, F, np.array(tag) * wear * rng.uniform(0.3, 1.0, len(F))).box_uv(rng)


def tube(points, radii, sides=8, rng=None, rough=0.0, caps=True, up=(0.3, 0.2, 1.0)):
    """沿折线放样的圆管（枝、绳、铁件、腿）。UV：u 沿长度，v 绕一圈，均为米。"""
    P = np.asarray(points, float)
    R = np.broadcast_to(np.asarray(radii, float), (len(P),))
    tan = unit(np.gradient(P, axis=0))
    side = unit(np.cross(tan[0], up))
    V, UV, arc = [], [], np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    a = np.arange(sides) * TAU / sides
    for i in range(len(P)):
        side = unit(side - np.dot(side, tan[i]) * tan[i])
        b = np.cross(tan[i], side)
        r = R[i] * (1 + (0 if rng is None else rng.normal(0, rough, sides)))
        V.append(P[i] + (r * np.cos(a))[:, None] * side + (r * np.sin(a))[:, None] * b)
    F, o = [], (0, 0) if rng is None else rng.uniform(0, 5, 2)
    for i in range(len(P) - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            F.append((i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j))
            v0, v1 = TAU * R[i] * j / sides, TAU * R[i] * (j + 1) / sides
            UV += [(arc[i], v0), (arc[i], v1), (arc[i + 1], v1), (arc[i + 1], v0)]
    if caps:
        F += [tuple(range(sides - 1, -1, -1)), tuple((len(P) - 1) * sides + j for j in range(sides))]
        UV += [(0.0, 0.0)] * (2 * sides)
    return Piece(np.concatenate(V), F, None, np.asarray(UV) + np.asarray(o))


def lathe(profile, sides=24, rng=None, rough=0.0):
    """绕 Z 旋转成型（桶、罐、井圈、帽子）。profile = [(半径, z), ...] 自下而上。"""
    pr = np.asarray(profile, float)
    a = np.arange(sides) * TAU / sides
    k = np.ones((len(pr), sides)) if rng is None else 1 + rng.normal(0, rough, (len(pr), sides))
    V = np.concatenate([np.stack([r * q * np.cos(a), r * q * np.sin(a), np.full(sides, z)], 1) for (r, z), q in zip(pr, k)])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
    F, UV = [], []
    for i in range(len(pr) - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            F.append((i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j))
            r = max(pr[i, 0], pr[i + 1, 0])
            UV += [(TAU * r * j / sides, arc[i]), (TAU * r * (j + 1) / sides, arc[i]),
                   (TAU * r * (j + 1) / sides, arc[i + 1]), (TAU * r * j / sides, arc[i + 1])]
    return Piece(V, F, None, np.asarray(UV))


def sheet(fn, nu, nv, su=1.0, sv=1.0, flip=False):
    """参数曲面：fn(u, v) → (n,3)，u、v ∈ [0,1]。su、sv 是 UV 两个方向的米数。"""
    U, Vv = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    P = np.asarray(fn(U.ravel(), Vv.ravel()), float)
    F, UV = [], []
    q = nu + 1
    uv = np.stack([U.ravel() * su, Vv.ravel() * sv], 1)
    for j in range(nv):
        for i in range(nu):
            f = (j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i)
            f = f[::-1] if flip else f
            F.append(f)
            UV += [uv[k] for k in f]
    return Piece(P, F, None, np.asarray(UV))


def courses(rng, width, height, size=(0.34, 0.20), jitter=0.35):
    """把 width × height 的墙面排成乱石层，返回 [(x中心, z中心, 宽, 高)]，x ∈ [0,width]。"""
    out, z = [], 0.0
    while z < height - 0.4 * size[1]:
        h = min(size[1] * rng.uniform(1 - jitter, 1 + jitter), height - z)
        if height - z - h < 0.45 * size[1]:
            h = height - z
        x = 0.0
        while x < width - 1e-6:
            w = size[0] * rng.uniform(1 - 1.3 * jitter, 1 + 1.5 * jitter)
            if width - x - w < 0.5 * size[0]:
                w = width - x
            if h > 0.85 * size[1] and w < 0.9 * size[0] and rng.random() < 0.35:       # 偶尔两块小石摞成一层
                k = rng.uniform(0.4, 0.6)
                out += [(x + w / 2, z + h * k / 2, w, h * k), (x + w / 2, z + h * (1 + k) / 2, w, h * (1 - k))]
            else:
                out.append((x + w / 2, z + h / 2, w, h))
            x += w
        z += h
    return out


# ============================================================================ 4) 顶点遮蔽
def bake_occ(ob, dist=0.9, rays=48, floor=True, others=(), strength=1.0):
    """从每个顶点向半球投射，写点属性 occ（0 敞开 → 1 全挡）。用几何节点批量求交，几十万顶点也只要几秒。"""
    ng = bpy.data.node_groups.new("GN_OCC", "GeometryNodeTree")
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    new, link = ng.nodes.new, ng.links.new
    gi, go = new("NodeGroupInput"), new("NodeGroupOutput")
    target = gi.outputs[0]
    join = new("GeometryNodeJoinGeometry")
    link(gi.outputs[0], join.inputs[0])
    for o in others:
        oi = new("GeometryNodeObjectInfo")
        oi.transform_space = "RELATIVE"
        oi.inputs["Object"].default_value = o
        link(oi.outputs["Geometry"], join.inputs[0])
    if floor:
        gr = new("GeometryNodeMeshGrid")
        gr.inputs["Size X"].default_value = gr.inputs["Size Y"].default_value = 400.0
        gr.inputs["Vertices X"].default_value = gr.inputs["Vertices Y"].default_value = 2
        link(gr.outputs["Mesh"], join.inputs[0])
    target = join.outputs[0]
    nrm, pos = new("GeometryNodeInputNormal"), new("GeometryNodeInputPosition")

    def vm(op, a, b=None, s=None):
        n = new("ShaderNodeVectorMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            link(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v)
        if s is not None:
            n.inputs["Scale"].default_value = s
        return n

    def mt(op, a, b=None):
        n = new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            link(v, n.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(n.inputs[i], "default_value", v)
        return n.outputs[0]

    src = vm("ADD", pos.outputs[0], vm("SCALE", nrm.outputs[0], s=0.004).outputs[0]).outputs[0]
    acc, wsum = None, None
    k = np.arange(rays) + 0.5
    z = 1 - 2 * k / rays
    az = k * 2.39996323
    dirs = np.stack([np.sqrt(1 - z * z) * np.cos(az), np.sqrt(1 - z * z) * np.sin(az), z], 1)
    for d in dirs:
        w = mt("MAXIMUM", vm("DOT_PRODUCT", nrm.outputs[0], tuple(d)).outputs["Value"], 0.0)
        rc = new("GeometryNodeRaycast")
        link(target, rc.inputs["Target Geometry"])
        link(src, rc.inputs["Source Position"])
        rc.inputs["Ray Direction"].default_value = tuple(d)
        rc.inputs["Ray Length"].default_value = dist
        near = mt("SUBTRACT", 1.0, mt("DIVIDE", rc.outputs["Hit Distance"], dist))
        near = mt("MULTIPLY", rc.outputs["Is Hit"], mt("POWER", mt("MAXIMUM", near, 0.0), 0.6))
        t = mt("MULTIPLY", w, near)
        acc = t if acc is None else mt("ADD", acc, t)
        wsum = w if wsum is None else mt("ADD", wsum, w)
    st = new("GeometryNodeStoreNamedAttribute")
    st.data_type, st.domain = "FLOAT", "POINT"
    st.inputs["Name"].default_value = "occ"
    link(gi.outputs[0], st.inputs["Geometry"])
    link(mt("DIVIDE", acc, mt("MAXIMUM", wsum, 1e-4)), st.inputs["Value"])
    link(st.outputs[0], go.inputs[0])
    md = ob.modifiers.new("OCC", "NODES")
    md.node_group = ng
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = ev.data.attributes["occ"]
    v = np.empty(len(ev.data.vertices), np.float32)
    a.data.foreach_get("value", v)
    ob.modifiers.remove(md)
    bpy.data.node_groups.remove(ng)
    v = np.clip((v - 0.08) / 0.72 * strength, 0, 1)
    me = ob.data
    at = me.attributes.get("occ") or me.attributes.new("occ", "FLOAT", "POINT")
    at.data.foreach_set("value", v)
    return float(v.mean())


# ============================================================================ 5) 摆放
class Ground:
    """落地：逐点投射到真实地表网格（可多张）。测试台上没有地形时退回 z=0。"""

    def __init__(self, names=("TER_Core",)):
        self.obs = [bpy.data.objects[n] for n in names if bpy.data.objects.get(n)]

    def at(self, x, y):
        best = None
        for o in self.obs:
            ok, p, n, _ = o.ray_cast((float(x), float(y), 3000.0), (0.0, 0.0, -1.0))
            if ok and (best is None or p.z > best[0]):
                best = (p.z, np.array(n))
        return best if best else (0.0, np.array([0.0, 0.0, 1.0]))

    def many(self, xy):
        z, n = np.empty(len(xy)), np.empty((len(xy), 3))
        for i, (x, y) in enumerate(xy):
            z[i], n[i] = self.at(x, y)
        return z, n


def stand(nrm, yaw, lean=1.0):
    """让局部 +Z 贴着地面法线、再绕自身转 yaw 的欧拉角 (n,3)。lean 0 = 保持竖直，1 = 完全贴坡。"""
    n = unit(np.asarray(nrm) * np.array([lean, lean, 1.0]))
    co, si = np.cos(yaw), np.sin(yaw)
    lx = n[:, 0] * co + n[:, 1] * si
    ly = -n[:, 0] * si + n[:, 1] * co
    return np.column_stack([-np.arcsin(np.clip(ly, -1, 1)), np.arctan2(lx, n[:, 2]), yaw])


def scatter(name, coll, protos, xyz, idx, rotv, scale, tint=None, lod=None, shadow=True):
    """点上实例化原型集合 protos（按物体名排序取 idx）。
    lod = (淡入起, 淡入止, 淡出起, 淡出止)：离活动相机的距离，None 端用 0 / 1e9。每个点有自己的随机阈值，不整片跳变。
    """
    n = len(xyz)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.asarray(xyz, np.float32).ravel())
    rng = np.random.default_rng(len(name) * 7919 + n)
    _pt(me, "idx", "INT", idx)
    _pt(me, "rot", "FLOAT_VECTOR", rotv)
    sc = np.asarray(scale, float)
    _pt(me, "scl", "FLOAT_VECTOR", np.repeat(sc[:, None], 3, 1) if sc.ndim == 1 else sc)
    _pt(me, "tint", "FLOAT_VECTOR", np.ones((n, 3)) if tint is None else tint)
    _pt(me, "randk", "FLOAT", rng.random(n))
    ob = bpy.data.objects.new(name, me)
    (bpy.data.collections[coll] if isinstance(coll, str) else coll).objects.link(ob)
    pc = bpy.data.collections[protos] if isinstance(protos, str) else protos
    ng, new, link, gi, ins, at = _instancer(ob, pc)
    if lod:
        cam, oi = new("GeometryNodeInputActiveCamera"), new("GeometryNodeObjectInfo")
        oi.transform_space = "RELATIVE"
        link(cam.outputs[0], oi.inputs["Object"])
        d = new("ShaderNodeVectorMath")
        d.operation = "DISTANCE"
        link(new("GeometryNodeInputPosition").outputs[0], d.inputs[0])
        link(oi.outputs["Location"], d.inputs[1])

        def step(lo, hi, a, b):
            mr = new("ShaderNodeMapRange")
            mr.interpolation_type = "SMOOTHSTEP"
            link(d.outputs["Value"], mr.inputs["Value"])
            for k, v in zip(("From Min", "From Max", "To Min", "To Max"), (lo, hi, a, b)):
                mr.inputs[k].default_value = v
            return mr.outputs["Result"]

        a0, a1, b0, b1 = lod
        mm = new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        link(step(a0, max(a1, a0 + 1e-3), 0.0 if a1 > 0 else 1.0, 1.0), mm.inputs[0])
        link(step(b0, max(b1, b0 + 1e-3), 1.0, 0.0), mm.inputs[1])
        lt = new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        link(at("randk", "FLOAT"), lt.inputs[0])
        link(mm.outputs[0], lt.inputs[1])
        link(lt.outputs[0], ins.inputs["Selection"])
    ob.visible_shadow = shadow
    return ob


def poisson(rng, n_try, sampler, radius):
    """拒绝采样的硬核散点。sampler(rng, n) → (n,2)；radius 为标量或函数 (x, y) → 半径。"""
    xy = sampler(rng, n_try)
    rad = np.full(len(xy), radius) if np.isscalar(radius) else np.asarray(radius(xy[:, 0], xy[:, 1]))
    cell = float(rad.max())
    grid, keep = {}, []
    for i, (x, y) in enumerate(xy):
        kx, ky = int(math.floor(x / cell)), int(math.floor(y / cell))
        r = rad[i]
        if any((x - xy[j, 0]) ** 2 + (y - xy[j, 1]) ** 2 < max(r, rad[j]) ** 2
               for a in (-1, 0, 1) for b in (-1, 0, 1) for j in grid.get((kx + a, ky + b), ())):
            continue
        grid.setdefault((kx, ky), []).append(i)
        keep.append(i)
    return xy[keep]


# ============================================================================ 6) 测试台
def stage(floor="#6BAC27", clear=True):
    """与正式场景同一套太阳、天光、色彩管理的空台子。floor=None 不放地面。"""
    if clear:
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
    sc = B.get_scene()
    if bpy.context.window:
        bpy.context.window.scene = sc
    B.build_sky(sc)
    sc.eevee.taa_render_samples = 32
    if floor:
        col, brk = tex("TEX_M4_StageGrass", _stage_grass)
        me = bpy.data.meshes.new("STAGE_Floor")
        R = 400.0
        me.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)])
        m, nt = B.new_mat("MAT_STAGE_Floor")
        c, _ = tex_pair(nt, col, brk, 9.0, box=True, space="World")
        nt.emit(nt.haze(nt.mix(nt.smooth(raw_light(nt), 0.42, 1.30), V2._shade(nt, c), c)))
        me.materials.append(m)
        ob = bpy.data.objects.new("STAGE_Floor", me)
        sc.collection.objects.link(ob)
    return sc


def _stage_grass():
    p = Painter("TEX_M4_StageGrass", 1024, 9.0, "#68A82B", seed=5)
    g = ["#6BAC27", "#74B32D", "#5FA02A", "#82BA36", "#559A2E"]
    p.strokes(700, (1.2, 2.6), (0.35, 0.8), g, ang=(0.65, 0.18), brush="wash", alpha=0.8, brk=(0.3, 0.7))
    p.strokes(9000, (0.25, 0.6), (0.05, 0.10), g, ang=(0.65, 0.35), brush="leaf")
    p.strokes(900, (0.2, 0.5), (0.03, 0.06), ["#93C446", "#4B8A2C"], ang=(0.65, 0.35), brush="leaf")
    return p.render()


def camera(name, eye, look, lens=35.0):
    ob = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if not ob.users_collection:
        bpy.context.scene.collection.objects.link(ob)
    ob.location = eye
    ob.rotation_euler = (Vector(look) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    ob.data.lens, ob.data.sensor_width = lens, 36.0
    ob.data.clip_start, ob.data.clip_end = 0.05, 80000.0
    return ob


def shoot(path, eye=None, look=None, lens=35.0, res=(1200, 800), samples=32, cam=None):
    """出一张图。给 eye/look 或现成相机名 cam。"""
    sc = bpy.context.scene
    ob = bpy.data.objects[cam] if cam else camera("CAM_Shoot", eye, look, lens)
    sc.camera = ob
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = samples
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.view_layer.update()
    t = time.time()
    bpy.ops.render.render(write_still=True, scene=sc.name)
    print("出图 %s %.1fs" % (os.path.basename(path), time.time() - t), flush=True)
    return path


def tris_of(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def montage(out, files, cols=2, cell=(960, 640)):
    """把几张图拼成一张对照表，方便一次看完。"""
    cw, ch = cell
    rows = math.ceil(len(files) / cols)
    S = np.full((rows * ch, cols * cw, 4), 0.32, np.float32)
    S[..., 3] = 1
    for i, f in enumerate(files):
        im = bpy.data.images.load(f)
        w, h = im.size
        p = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(p)
        p = p.reshape(h, w, 4)
        bpy.data.images.remove(im)
        k = min(cw / w, ch / h)
        nw, nh = int(w * k), int(h * k)
        r = max(1, int(round(1 / k)))
        yi, xi = ((np.arange(nh) + 0.5) / k).astype(int), ((np.arange(nw) + 0.5) / k).astype(int)
        q = np.mean([p[np.ix_(np.clip(yi + a - r // 2, 0, h - 1), np.clip(xi + b - r // 2, 0, w - 1))]
                     for a in range(r) for b in range(r)], axis=0) if r <= 4 else p[np.ix_(yi.clip(0, h - 1), xi.clip(0, w - 1))]
        a = q[..., 3:4]
        y0, x0 = (rows - 1 - i // cols) * ch, (i % cols) * cw
        S[y0:y0 + nh, x0:x0 + nw, :3] = q[..., :3] * a + S[y0:y0 + nh, x0:x0 + nw, :3] * (1 - a)
    im = bpy.data.images.new("montage", cols * cw, rows * ch)
    im.pixels.foreach_set(S.ravel())
    im.filepath_raw, im.file_format = out, "PNG"
    im.save()
    bpy.data.images.remove(im)
    return out


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
