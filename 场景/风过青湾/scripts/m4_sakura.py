"""《风过青湾》M4 樱花树：一棵巨樱 + 三种普通樱，连同花簇、落花、树皮贴图。

    blender -b --factory-startup --python-exit-code 1 --python m4_sakura.py -- [tex] [tree] [kind=0,1,2,3]

不写参数 = 全做。产物：
  贴图_M4/TEX_M4_Sakura_Bark_*          树皮（Painter 逐笔画，横向皮孔）
  assets/m4/tex/TEX_M4_Sakura_Bloom_*   花簇图集 4×4（真花瓣网格正交渲染）：_col 颜色、_msk = (透明, 破边, 非花瓣)
  assets/m4/tex/TEX_M4_Sakura_Fallen_*  落花图集 2×2，通道同上
  assets/m4/sakura.json/.bin            树干树枝（WOOD_<kind>_L0/L1）、巨樱的可坐标记和能落脚的大枝面
  assets/m4/sakura_bloom.json/.bin      花簇落点：每簇 20 字节，按远近分级的先后排好序，网页端直接当实例属性用
做法：先定花云球（决定轮廓和空洞），再让枝条用空间殖民长进云里，最后花簇贴着云的外壳和细枝开。
花簇的明暗法线取自花云球，所以一团云有一个亮面、一个暗面，不是每张小卡片各亮各的。
"""
import importlib.util
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils.kdtree import KDTree

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
X = K.load("m4_export")
TAU = 2 * math.pi
TEXOUT = os.path.join(X.OUT, "tex")


# ============================================================================ 1) 贴图
def bark():
    """樱花树皮：一格 1.6 m，u 沿枝干、v 绕枝干。灰褐底，横向（绕干）皮孔一道道，几处翻卷的老皮。"""
    def paint():
        p = K.Painter("TEX_M4_Sakura_Bark", 1024, 1.6, "#A08D80", seed=77)
        big = ["#AD9A8B", "#A3907F", "#978680", "#A89385", "#9C8C88", "#B39F8B"]
        rd = math.pi / 2
        p.strokes(80, (0.45, 1.0), (0.24, 0.50), big, ang=(0, 0.25), brush="wash", alpha=0.95, brk=(0.15, 0.85))
        p.strokes(170, (0.30, 0.80), (0.05, 0.13), big, ang=(0, 0.12), brush="dry", grain=0.07)              # 顺干的老皮长笔
        p.strokes(200, (0.14, 0.42), (0.030, 0.075), big + ["#BBA892", "#8F7F79"], ang=(rd, 0.10), brush="dry", grain=0.07)
        p.strokes(70, (0.10, 0.30), (0.018, 0.036), ["#8D7C74", "#917F75", "#897A74"], ang=(rd, 0.09), brush="leaf", brk=(0.05, 0.35))
        p.strokes(46, (0.08, 0.24), (0.010, 0.019), ["#7A6761", "#7F6C60"], ang=(rd, 0.08), brush="leaf", brk=(0.0, 0.2))        # 皮孔：深的唇
        p.strokes(60, (0.07, 0.22), (0.008, 0.015), ["#CDB9A0", "#C5B099", "#D3C0A8"], ang=(rd, 0.08), brush="leaf", brk=(0.75, 1.0))
        p.strokes(26, (0.10, 0.30), (0.007, 0.012), ["#74625C", "#7B6962"], ang=(0, 0.35), brush="line", brk=(0.0, 0.2))         # 竖裂
        p.strokes(30, (0.12, 0.30), (0.045, 0.085), ["#BDA88F", "#B7A28D", "#C2AD96"], ang=(rd, 0.25), brush="dry", brk=(0.7, 1.0))
        return p.render()
    return K.tex("TEX_M4_Sakura_Bark", paint)


class Cards:
    """花瓣、花蕊、叶、细枝的真网格，摆在 cells×cells 的方格里，正交相机一次拍成图集。
    每个顶点带三样：rgb 颜色（相对固有色倍率）、brk 破边（谁先亮谁后亮）、solid（1 = 叶和枝，不吃樱粉）。"""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed)
        self.V, self.F, self.c, self.b, self.s, self.n = [], [], [], [], [], 0

    def put(self, V, F, rgb, brk, solid):
        k = len(V)
        self.V.append(V)
        self.F.append(np.asarray(F) + self.n)
        self.c.append(np.broadcast_to(np.asarray(rgb, float), (k, 3)))
        self.b.append(np.broadcast_to(np.asarray(brk, float), (k,)))
        self.s.append(np.full(k, float(solid)))
        self.n += k

    # 花瓣参数面：t 从花心到瓣尖，s 横向 -1..1；瓣尖中间缺一口
    _t, _s = np.meshgrid(np.linspace(0, 1, 8), np.linspace(-1, 1, 7), indexing="ij")
    _t, _s = _t.ravel(), _s.ravel()
    _q = np.array([(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(7) for j in range(6)])

    def petal(self, at, ax, side, nrm, L, tone, brk, cup=0.35, wide=1.0, deep=1.0):
        t, s, r = self._t, self._s, self.r
        w = 0.47 * wide * np.sin(np.pi * np.clip(t * 0.86 + 0.02, 0, 1) ** 0.80) ** 0.62
        notch = r.uniform(0.10, 0.17) * np.exp(-(s / 0.24) ** 2) * t ** 6
        along = t * (1 - 0.13 * np.abs(s) ** 2.4 * t ** 2) - notch
        y = s * w * (1 + r.normal(0, 0.05) * s)
        z = cup * (t ** 1.8) * 0.55 + 0.22 * cup * s ** 2 * t + r.normal(0, 0.03) * s * t          # 向上拢、两侧微翘
        V = at + L * (along[:, None] * ax + y[:, None] * side + z[:, None] * nrm)
        # 花心处一抹深粉，向外很快化成近白；瓣缘一圈更亮；一侧压一点冷
        k = np.clip(1 - t / 0.62, 0, 1) ** 1.3 * deep
        c = np.array([1.0, 0.975, 0.975]) * (1 - k[:, None]) + np.array([0.97, 0.60, 0.72]) * k[:, None]
        c = c * (1 - 0.055 * np.clip(s, 0, 1)[:, None] * np.array([0.7, 1.2, 0.6])) * tone
        self.put(V, self._q, c, np.clip(brk + 0.10 * (t - 0.6) - 0.06 * np.clip(s, 0, 1), 0, 1), 0)

    def dot(self, at, u, v, r, rgb, brk, solid=0, k=7):
        a = np.arange(k) * TAU / k
        V = np.vstack([at, at + r * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)])
        F = [(0, 1 + i, 1 + (i + 1) % k, 1 + (i + 1) % k) for i in range(k)]
        self.put(V, F, rgb, brk, solid)

    def flower(self, at, nrm, R, tone, brk, openk=1.0):
        """一朵五瓣花。nrm 花面朝向，R 花瓣长。"""
        r = self.r
        nrm = K.unit(nrm)
        u = K.unit(np.cross(nrm, [0.31, 0.95, 0.05]))
        v = np.cross(nrm, u)
        a0 = r.uniform(0, TAU)
        for i in r.permutation(5):
            a = a0 + i * TAU / 5 + r.normal(0, 0.07)
            ax = math.cos(a) * u + math.sin(a) * v
            sd = np.cross(nrm, ax)
            self.petal(at + nrm * R * 0.02 * i, ax, sd, nrm, R * r.uniform(0.93, 1.06), tone * r.uniform(0.965, 1.02), brk + r.normal(0, 0.05),
                       cup=0.30 + 0.9 * (1 - openk) + r.uniform(0, 0.15), wide=r.uniform(0.94, 1.06))
        top = at + nrm * R * 0.16
        # 花心：深粉小星 + 一圈细蕊，蕊头一点黄
        for i in range(5):
            a = a0 + (i + 0.5) * TAU / 5
            ax = math.cos(a) * u + math.sin(a) * v
            sd = np.cross(nrm, ax)
            self.put(np.stack([top + ax * R * 0.25, top + sd * R * 0.075, top - ax * R * 0.05, top - sd * R * 0.075]), [(0, 1, 2, 3)], np.array([0.86, 0.36, 0.50]) * tone, 0.35, 0)
        for i in range(8):
            a = a0 + i * TAU / 8 + r.normal(0, 0.18)
            ax = math.cos(a) * u + math.sin(a) * v
            sd = np.cross(nrm, ax)
            q, w = R * r.uniform(0.24, 0.42), R * 0.013
            t2 = top + nrm * R * 0.05
            self.put(np.stack([t2 - sd * w, t2 + sd * w, t2 + ax * q + sd * w, t2 + ax * q - sd * w]), [(0, 1, 2, 3)], np.array([1.0, 0.80, 0.84]) * tone, 0.7, 0)
            self.dot(t2 + ax * q + nrm * R * 0.02, u, v, R * 0.048, np.array([1.0, 0.80, 0.42]) * tone, 0.8, k=5)

    def leaf(self, at, ax, nrm, L, rgb, brk):
        ax = K.unit(ax)
        sd = K.unit(np.cross(nrm, ax))
        t = np.linspace(0, 1, 9)
        w = 0.20 * np.sin(np.pi * t ** 0.78) ** 0.9 * (1 - 0.25 * t)
        bend = self.r.normal(0, 0.16)
        mid = at + L * (t[:, None] * ax + (bend * t ** 2)[:, None] * sd) + (0.10 * L * np.sin(np.pi * t))[:, None] * nrm
        V = np.vstack([mid - (w * L)[:, None] * sd, mid, mid + (w * L)[:, None] * sd])
        F = [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in (0, 1) for i in range(8)]
        rgb = np.asarray(rgb, float)
        self.put(V, F, np.vstack([np.tile(rgb * 0.80, (9, 1)), np.tile(rgb * 0.96, (9, 1)), np.tile(rgb * 1.16, (9, 1))]), brk, 1)

    def stem(self, pts, r0, r1, rgb, solid=1, brk=0.4):
        P = np.asarray(pts, float)
        d = K.unit(np.gradient(P, axis=0))
        sd = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
        w = np.linspace(r0, r1, len(P))[:, None]
        n = len(P)
        V = np.vstack([P - sd * w, P, P + sd * w])
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in (0, 1) for i in range(n - 1)]
        rgb = np.asarray(rgb, float)
        self.put(V, F, np.vstack([np.tile(rgb * 0.82, (n, 1)), np.tile(rgb, (n, 1)), np.tile(rgb * 1.22, (n, 1))]), brk, solid)

    def bud(self, at, ax, L, tone):
        """花苞：水滴形深粉，底下一小截暗红花萼。"""
        ax = K.unit(ax)
        sd = np.array([-ax[1], ax[0], 0.0]) if abs(ax[2]) < 0.95 else np.array([1.0, 0, 0])
        t = np.linspace(0, 1, 7)
        w = 0.34 * np.sin(np.pi * t ** 0.72) ** 0.8
        for a, b, c, s_ in ((0.0, 1.0, np.array([0.97, 0.62, 0.74]) * tone, 0), (-0.28, 0.24, np.array([0.40, 0.13, 0.12]), 1)):
            q = at + L * ((a + (b - a) * t)[:, None] * ax) + np.array([0, 0, 0.02 * s_])
            ww = (w if s_ == 0 else 0.17 * np.sin(np.pi * np.clip(t * 0.8 + 0.2, 0, 1)))[:, None] * L * sd
            V = np.vstack([q - ww, q + ww])
            self.put(V, [(i, i + 1, 8 + i, 7 + i) for i in range(6)], np.vstack([np.tile(c * 0.92, (7, 1)), np.tile(np.minimum(c * 1.10, 1.0), (7, 1))]), 0.55, s_)

    def shot(self, name, cells, px, samples=48):
        """拍两遍（颜色、数据），补好透明处的底色，写出 _col.jpg + _msk.png。"""
        V, F = np.concatenate(self.V), np.concatenate(self.F)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], [tuple(dict.fromkeys(f)) for f in F.tolist()])
        rgb, brk, sol = np.concatenate(self.c), np.concatenate(self.b), np.concatenate(self.s)
        for k, v in (("rgb", K.to_lin(np.clip(rgb, 0, 1))), ("dat", np.stack([np.clip(brk, 0, 1), sol, 0 * sol], 1))):
            me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())
        sc = bpy.data.scenes.new("SAKURA_TMP")
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        cam = bpy.data.objects.new("SAKURA_Cam", bpy.data.cameras.new("SAKURA_Cam"))
        sc.collection.objects.link(cam)
        cam.data.type, cam.data.ortho_scale = "ORTHO", cells
        cam.data.clip_start, cam.data.clip_end = 0.1, 20
        cam.location = (cells / 2, cells / 2, 8)
        sc.camera = cam
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
        sc.render.resolution_x = sc.render.resolution_y = cells * px
        sc.render.film_transparent = True
        sc.render.filter_size, sc.render.dither_intensity = 0.8, 0.0
        sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
        got = {}
        for key, view in (("rgb", "Standard"), ("dat", "Raw")):
            m = bpy.data.materials.new("SK_" + key)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            a, e, o = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
            a.attribute_name = key
            nt.links.new(a.outputs["Vector"], e.inputs["Color"])
            nt.links.new(e.outputs[0], o.inputs["Surface"])
            me.materials.clear()
            me.materials.append(m)
            sc.view_settings.view_transform, sc.view_settings.look = view, "None"
            sc.render.filepath = os.path.join(tempfile.gettempdir(), "sakura_%d_%s.png" % (os.getpid(), key))
            bpy.ops.render.render(write_still=True, scene=sc.name)
            im = bpy.data.images.load(sc.render.filepath)
            n = im.size[0]
            q = np.empty(n * n * 4, np.float32)
            im.pixels.foreach_get(q)
            got[key] = q.reshape(n, n, 4)
            bpy.data.images.remove(im)
            os.remove(sc.render.filepath)
        al = got["rgb"][..., 3]
        col, dat = bleed(got["rgb"][..., :3], al), bleed(got["dat"][..., :3], al)
        os.makedirs(TEXOUT, exist_ok=True)
        save(name + "_col", col, "JPEG", ".jpg", "sRGB")
        save(name + "_msk", np.stack([al, dat[..., 0], dat[..., 1]], 2), "PNG", ".png", "Non-Color")
        bpy.data.scenes.remove(sc)
        print("图集 %s：%d 面，覆盖率 %.2f" % (name, len(F), float((al > 0.5).mean())), flush=True)


def bleed(img, al):
    """把颜色推进透明区（先缩小求平均，再逐级放大填回），缩小显示时花边不会带出黑线。"""
    lv = [(img * al[..., None], al)]
    while lv[-1][1].shape[0] > 1:
        c, a = lv[-1]
        lv.append((0.25 * (c[::2, ::2] + c[1::2, ::2] + c[::2, 1::2] + c[1::2, 1::2]), 0.25 * (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2])))
    up = lv[-1][0] / max(float(lv[-1][1][0, 0]), 1e-6)
    for c, a in lv[-2::-1]:
        up = np.repeat(np.repeat(up, 2, 0), 2, 1)
        up = c + up * (1 - a[..., None])                 # c 已预乘
    return up


def save(name, rgb, fmt, ext, space):
    h, w = rgb.shape[:2]
    im = bpy.data.images.new(name + "_out", w, h, alpha=False)
    im.colorspace_settings.name = space
    im.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    dst = os.path.join(TEXOUT, name + ext)
    im.file_format, im.filepath_raw = fmt, dst + ".%d.tmp%s" % (os.getpid(), ext)
    im.save(quality=92)
    os.replace(im.filepath_raw, dst)
    bpy.data.images.remove(im)


LEAF = ["#A9744A", "#B08350", "#98803F", "#8C8E45", "#A4683F"]      # 刚展的嫩叶：铜红到黄绿


def bloom():
    """花簇图集 4×4。0–6 近看的花团（10–25 朵），7–9 带细枝的疏枝，10–15 远看的大团（花小而多）。"""
    g = Cards(20261224)
    r = g.r
    tw = K.srgb("#6E5148")

    def one(cell):
        cx, cy = cell % 4 + 0.5, cell // 4 + 0.5
        O = np.array([cx, cy, 0.0])

        def tidy(p, R):                                    # 不许出格，留边给缩小图
            q = p[:2] - O[:2]
            lim = 0.468 - R * 0.95
            k = max(1.0, float(np.abs(q).max()) / max(lim, 1e-3))
            return np.array([O[0] + q[0] / k, O[1] + q[1] / k, p[2]])

        def tone(z):                                       # 压在下面的花更粉更暗，浮在上面的近白
            k = np.clip(z, 0, 1)
            return np.array([0.94, 0.80, 0.87]) * (1 - k) + np.array([1.0, 1.0, 1.0]) * k

        def flower(p, d, R, h, op=1.0):
            g.flower(tidy(p, R), d, R, tone(h) * r.uniform(0.97, 1.02), 0.18 + 0.62 * h + r.normal(0, 0.09), op)

        def leaves(n, rad, L):
            for _ in range(n):
                a = r.uniform(0, TAU)
                d = np.array([math.cos(a), math.sin(a), 0.0])
                g.leaf(tidy(O + d * rad * r.uniform(0.85, 1.05) + [0, 0, -0.3], L * 0.9), d + r.normal(0, 0.35, 3) * [1, 1, 0], np.array([0, 0, 1.0]), L * r.uniform(0.7, 1.1),
                       K.srgb(LEAF[r.integers(len(LEAF))]), r.uniform(0.3, 0.7))

        def loose(n, R):                                   # 边缘的散瓣
            for _ in range(n):
                a, q = r.uniform(0, TAU), r.uniform(0.34, 0.44)
                b = r.uniform(0, TAU)
                ax = np.array([math.cos(b), math.sin(b), 0.2])
                nz = K.unit(np.array([r.normal(0, 0.4), r.normal(0, 0.4), 1.0]))
                ax = K.unit(ax - nz * np.dot(ax, nz))
                g.petal(tidy(O + [math.cos(a) * q, math.sin(a) * q, 0.05], R), ax, np.cross(nz, ax), nz, R, tone(r.uniform(0.3, 1)), r.uniform(0.3, 0.8), deep=0.5)

        if cell < 7:                                       # 近看：两三个小花球挤成一团，外形各不相同
            R = (0.082, 0.086, 0.079, 0.088, 0.084, 0.080, 0.090)[cell]
            rad = (0.20, 0.19, 0.20, 0.18, 0.19, 0.21, 0.17)[cell]
            off = ([(-0.13, -0.05), (0.14, 0.07), (0.02, 0.20)], [(-0.17, 0.05), (0.10, -0.08), (0.20, 0.16)], [(0, -0.14), (-0.15, 0.10), (0.16, 0.11)],
                   [(-0.05, -0.16), (0.06, 0.06), (-0.04, 0.24)], [(-0.18, -0.10), (0.0, 0.02), (0.19, 0.12)], [(-0.12, 0.10), (0.13, -0.08), (0.12, 0.19)], [(-0.10, -0.06), (0.13, 0.06)])[cell]
            leaves((3, 0, 2, 4, 0, 1, 5)[cell], 0.34, 0.17)
            for x, y in off:                               # 花梗和花苞，从花团后面探出来
                q = O + np.array([x, y, 0.0])
                for _ in range(2):
                    a = math.atan2(y, x) + r.normal(0, 0.8)
                    e = tidy(q + (rad + 0.075) * np.array([math.cos(a), math.sin(a), 0.0]), 0.045)
                    g.stem([q, (q + e) / 2 + r.normal(0, 0.012, 3) * [1, 1, 0], e], 0.0042, 0.0034, K.srgb("#A06A55"))
                    if r.random() < 0.6:
                        g.bud(e, e - q, 0.050, tone(0.6))
            for j, (x, y) in enumerate(off):
                zc, m = 0.14 * j, int(round(1.02 * (rad / R) ** 2 * 1.9))
                for i in range(m):                         # 半球上排花：中间朝上、近白，四周侧着、偏粉
                    th, ph = math.acos(1 - (i + 0.4) / m * 0.98), i * 2.4 + j + r.normal(0, 0.2)
                    d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
                    flower(O + [x, y, zc] + d * rad * np.array([1, 0.95, 0.9]) + r.normal(0, 0.010, 3), d * 0.8 + np.array([0, 0, 0.75]) + r.normal(0, 0.15, 3), R * r.uniform(0.92, 1.08),
                           float(np.clip(0.10 + 0.70 * d[2] + 0.6 * zc, 0, 1)), r.uniform(0.8, 1))
            loose(2, R)
        elif cell < 10:                                    # 疏枝：一根细枝，两侧三五成簇，末端是花苞
            y0 = {7: 0.0, 8: 0.05, 9: -0.04}[cell]
            t = np.linspace(0, 1, 14)
            bend = (0.10, -0.12, 0.16)[cell - 7]
            tilt = (0.25, -0.15, 0.05)[cell - 7]
            P = O + np.stack([-0.43 + 0.80 * t, y0 + tilt * (t - 0.5) + bend * (4 * t * (1 - t) - 0.5), 0.02 * t], 1)
            g.stem(P, 0.0095, 0.0032, tw)
            for j in (3, 6, 8, 11):
                sgn = 1 if j % 2 else -1
                d = np.array([0.5, sgn * 0.8, 0.0])
                e = P[j] + 0.13 * K.unit(d)
                g.stem([P[j], (P[j] + e) / 2 + [0, sgn * 0.01, 0], e], 0.0045, 0.003, tw)
                R = 0.072
                for k in range(r.integers(4, 7)):
                    a = k * 2.2 + r.uniform(0, 1)
                    d2 = np.array([math.cos(a), math.sin(a), 0.7])
                    flower(e + d2 * np.array([0.072, 0.072, 0.05]) + [0, 0, 0.03 * k], d2 + [0, 0, 0.4], R, 0.3 + 0.14 * k, r.uniform(0.7, 1))
                if j in (3, 8):
                    g.leaf(tidy(P[j] + [0, 0, 0.03], 0.1), np.array([0.7, -sgn * 0.7, 0]), np.array([0, 0, 1.0]), 0.12, K.srgb(LEAF[j % 5]), 0.5)
            for k in range(3):
                d = K.unit(np.array([1.0, r.normal(0, 0.7), 0]))
                e = P[-1] + 0.05 * d
                g.stem([P[-1], e], 0.0028, 0.0022, K.srgb("#A06A55"))
                g.bud(tidy(e, 0.04), d, 0.040, tone(0.5))
        else:                                              # 远看：七八个小花球连成不规则的一大团，花只有 5 cm 左右
            R = 0.043
            m = 9
            # 外形要像一笔花点子：有长有短、有豁口，不能是圆片
            ang = r.uniform(0, TAU) + np.cumsum(r.uniform(0.35, 1.25, m)) / (m * 0.8) * TAU
            q = np.stack([np.cos(ang), np.sin(ang) * r.uniform(0.62, 0.95)], 1) * r.uniform(0.10, 0.33, (m, 1))
            tw_ = r.uniform(0, TAU)
            q = q @ np.array([[math.cos(tw_), math.sin(tw_)], [-math.sin(tw_), math.cos(tw_)]])
            q[-1] = r.normal(0, 0.05, 2)
            leaves(3, 0.36, 0.085)
            for i, (x, y) in enumerate(q):
                rr = r.uniform(0.075, 0.145) if i < m - 1 else 0.19
                zc = 0.25 * r.random() + (0.10 if i == m - 1 else 0)
                n = int(1.55 * (rr / R) ** 2)
                for k in range(n):
                    th, ph = math.acos(1 - (k + 0.5) / n), k * 2.4 + i
                    d = np.array([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
                    flower(O + [x, y, zc] + d * rr + r.normal(0, 0.006, 3), d * 0.8 + [0, 0, 0.8] + r.normal(0, 0.2, 3), R * r.uniform(0.85, 1.15), float(np.clip(0.05 + 0.60 * d[2] + 1.1 * zc, 0, 1)), 1)
            loose(5, R)
            for _ in range(9):                             # 团外再挂几朵单花，远看就是碎开的花边
                a, q = r.uniform(0, TAU), r.uniform(0.33, 0.43)
                flower(O + [math.cos(a) * q, math.sin(a) * q, r.uniform(0, 0.2)], np.array([0, 0, 1.0]) + r.normal(0, 0.25, 3), R, r.uniform(0.2, 0.9))

    for c in range(16):
        one(c)
    g.shot("TEX_M4_Sakura_Bloom", 4, 512)


def fallen():
    """落花图集 2×2：0 稀、1 密、2 顺着边线聚成一条、3 密而带几朵整花。俯视，瓣子平躺、方向全乱。"""
    g = Cards(515)
    r = g.r
    for cell in range(4):
        O = np.array([cell % 2 + 0.5, cell // 2 + 0.5, 0.0])
        n = (34, 120, 130, 100)[cell]
        for i in range(n):
            R = r.uniform(0.030, 0.043)
            if cell == 2:
                x = r.uniform(-0.46, 0.46)
                p = np.array([x, 0.05 * math.sin(x * 9) + r.normal(0, 0.075), 0])
            else:
                q = 0.455 * math.sqrt(r.random()) ** (1.15 if cell else 0.9)
                a = r.uniform(0, TAU)
                p = np.array([math.cos(a) * q, math.sin(a) * q, 0])
                p[:2] *= 1 - 0.25 * max(0.0, math.sin(a * 3 + cell)) * q / 0.455              # 外形不圆
            p[:2] = np.clip(p[:2], -0.455, 0.455)
            b = r.uniform(0, TAU)
            nz = K.unit(np.array([r.normal(0, 0.28), r.normal(0, 0.28), 1.0]))
            ax = np.array([math.cos(b), math.sin(b), 0.0])
            ax = K.unit(ax - nz * np.dot(ax, nz))
            tn = np.array([1.0, 0.97, 0.98]) * r.uniform(0.90, 1.0) if r.random() < 0.72 else np.array([0.98, 0.84, 0.90])
            at = O + p + [0, 0, 0.0008 * i]
            if cell == 3 and i % 25 == 0:
                g.flower(at + [0, 0, 0.1], nz, R * 1.15, tn, 0.6, 0.9)
            else:
                g.petal(at, ax, np.cross(nz, ax), nz, R, tn, r.uniform(0.25, 0.85), cup=r.uniform(0.1, 0.5), wide=r.uniform(0.85, 1.1), deep=0.8)
    g.shot("TEX_M4_Sakura_Fallen", 2, 512)


# ============================================================================ 2) 树形
def V3(*a):
    return np.array(a, float)


def azi(deg):
    a = math.radians(deg)
    return V3(math.cos(a), math.sin(a), 0)


# 每种树形的设计参数。axis：树干中轴（x, y, z, 半径）；limb：(方位角°, 出枝高度, 水平长度, 抬升, 梢头下垂, 根部半径, 左右摆幅)
# cloud：花云球半径（主枝梢, 侧枝梢）与扁度；top：顶上补的云 (x, y, z, 半径)
KINDS = [
    dict(axis=[(0.14, 0.05, -1.3, 0.55), (0.08, 0.0, 0.0, 0.56), (-0.16, 0.06, 0.7, 0.47), (-0.06, 0.28, 1.4, 0.43), (0.24, 0.24, 2.1, 0.46), (0.42, 0.02, 2.8, 0.40), (0.36, -0.10, 3.4, 0.33)],
         limb=[(208, 1.90, 7.8, 1.0, 0.8, 0.33, 0.85), (262, 2.70, 6.9, 2.4, 1.0, 0.29, 0.9), (318, 2.15, 7.0, 1.7, 1.0, 0.29, 0.8), (18, 3.05, 7.2, 2.7, 0.9, 0.29, 0.9),
               (78, 2.05, 6.9, 1.8, 1.0, 0.30, 0.8), (140, 2.75, 6.6, 3.6, 0.7, 0.28, 0.8), (300, 3.35, 3.4, 5.8, 0.1, 0.27, 0.6), (105, 3.35, 3.0, 6.3, 0.1, 0.25, 0.6)],
         elbow=[0.0, 0.8, 0.55, 0.9, 0.7, 1.0, 0.3, 0.3], puffs=2, hang=(0.5, 1.25), roots=9, strand=True, cloud=(1.70, 1.36), flat=0.60, top=[(0.6, -0.8, 11.0, 1.75), (-1.6, 1.4, 10.7, 1.65), (1.9, 1.6, 10.2, 1.6), (-0.4, -3.2, 9.2, 1.5), (-3.2, -0.6, 9.0, 1.55), (3.4, -1.0, 8.6, 1.4)],
         step=0.24, thick=0.075, voxel=0.045, tris=15000, clusters=9500, attract=46, seed=7),
    dict(axis=[(0, 0, -1.0, 0.24), (0, 0, 0, 0.235), (0.05, 0.03, 0.8, 0.19), (0.02, 0.08, 1.7, 0.18), (0.06, 0.04, 2.3, 0.16)],           # 直立：主枝斜向上收成高脚杯
         limb=[(200, 1.65, 2.4, 3.1, 0.2, 0.120, 0.42), (275, 1.95, 2.2, 3.7, 0.2, 0.115, 0.4), (340, 1.75, 2.6, 2.8, 0.3, 0.115, 0.42), (60, 2.05, 2.3, 3.4, 0.2, 0.115, 0.4), (130, 1.85, 2.5, 2.7, 0.3, 0.110, 0.42), (20, 2.15, 0.8, 4.6, 0.0, 0.125, 0.3)],
         elbow=[0.3, 0.35, 0.3, 0.35, 0.3, 0.1], puffs=2, hang=(0.3, 0.7), roots=6, strand=False, cloud=(1.12, 0.92), flat=0.74, top=[(0.2, 0.1, 6.9, 0.95)],
         step=0.17, thick=0.045, voxel=0.028, tris=4200, clusters=3400, attract=40, seed=21),
    dict(axis=[(0, 0, -1.0, 0.25), (0, 0, 0, 0.25), (0.10, 0, 0.7, 0.20), (0.45, 0.04, 1.4, 0.19), (0.95, 0.02, 2.0, 0.17), (1.45, -0.04, 2.45, 0.155)],   # 斜伸：干向 +X 倾，枝条探出去再垂下来
         limb=[(5, 2.35, 3.8, 1.6, 1.6, 0.140, 0.5), (-38, 2.15, 3.1, 2.3, 1.1, 0.115, 0.45), (46, 2.25, 3.0, 2.6, 1.0, 0.115, 0.45), (95, 1.9, 2.4, 2.9, 0.5, 0.105, 0.4), (-100, 1.75, 2.4, 2.7, 0.5, 0.105, 0.4), (175, 1.65, 2.0, 3.4, 0.2, 0.105, 0.35)],
         elbow=[0.1, 0.25, 0.25, 0.3, 0.3, 0.3], puffs=2, hang=(0.4, 1.0), roots=6, strand=False, cloud=(1.12, 0.92), flat=0.66, top=[(1.0, 0.1, 6.0, 1.05)],
         step=0.17, thick=0.045, voxel=0.028, tris=4200, clusters=3400, attract=40, seed=33),
    dict(axis=[(0, 0, -1.0, 0.27), (0, 0, 0, 0.27), (-0.06, 0.05, 0.6, 0.22), (0.04, 0.02, 1.3, 0.21), (0.0, -0.04, 1.8, 0.19)],           # 开展：低分枝，伞一样平铺开
         limb=[(195, 1.35, 3.2, 1.5, 0.6, 0.130, 0.5), (250, 1.6, 3.0, 2.3, 0.6, 0.120, 0.48), (310, 1.45, 3.3, 1.8, 0.6, 0.125, 0.5), (10, 1.65, 3.1, 2.5, 0.6, 0.120, 0.48), (70, 1.45, 3.0, 1.7, 0.6, 0.120, 0.5), (130, 1.7, 2.9, 2.6, 0.5, 0.115, 0.48), (330, 1.8, 1.0, 4.2, 0.0, 0.115, 0.3)],
         elbow=[0.3, 0.35, 0.25, 0.35, 0.3, 0.35, 0.1], puffs=2, hang=(0.3, 0.8), roots=7, strand=False, cloud=(1.18, 0.95), flat=0.62, top=[(0.2, -0.3, 6.3, 1.05), (-0.9, 0.9, 5.9, 0.95)],
         step=0.17, thick=0.045, voxel=0.028, tris=4600, clusters=3800, attract=40, seed=49),
]


def spline(P, n):
    """过点的光滑曲线（Catmull-Rom），P 可带半径等附加列。"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(0, len(P) - 1 - 1e-9, n):
        i = int(t)
        f = t - i
        a, b, c, d = Q[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


class Tree:
    def __init__(self, kind):
        self.k, self.d = kind, KINDS[kind]
        self.r = np.random.default_rng(self.d["seed"])
        self.P, self.parent, self.rad = [], [], []         # 节点：位置、父节点、设计半径（0 = 由下游枝条推算）
        self.axis = spline(self.d["axis"], 26)
        self.build_limbs()
        self.build_clouds()
        self.colonise()
        self.thicken()

    def node(self, p, parent, r=0.0):
        self.P.append(np.asarray(p, float))
        self.parent.append(parent)
        self.rad.append(float(r))
        return len(self.P) - 1

    def path(self, pts, parent, r0, r1, pw=0.9):
        """沿折线种一串节点；返回序号。"""
        ids, n = [], len(pts)
        for i, p in enumerate(pts):
            parent = self.node(p, parent, r0 + (r1 - r0) * (i / max(n - 1, 1)) ** pw)
            ids.append(parent)
        return ids

    def build_limbs(self):
        d, r, st = self.d, self.r, self.d["step"]
        self.trunk = []
        last = -1
        for q in self.axis:
            last = self.node(q[:3], last, q[3])
            self.trunk.append(last)
        tz = self.axis[:, 2]
        self.tips, self.limbs = [], []
        for li, (az, z0, L, up, droop, r0, wob) in enumerate(d["limb"]):
            base = int(np.argmin(np.abs(tz - z0)))
            a, side = azi(az), azi(az + 90)
            o = self.axis[base, :3]
            n = max(6, int(L * 1.25 / st))
            t = np.linspace(0, 1, n)
            ph = r.uniform(0, TAU)
            sw = wob * ((np.sin(t * 5.0 + ph) - math.sin(ph)) * t ** 0.5 + 0.42 * (np.sin(t * 12.5 + ph * 2) - math.sin(ph * 2)) * t ** 0.5)
            lift = up * (1 - (1 - np.clip(t / 0.86, 0, 1)) ** 1.55) - droop * np.clip((t - 0.62) / 0.38, 0, 1) ** 1.8 + 0.42 * wob * (np.sin(t * 9 + ph * 3) - math.sin(ph * 3)) * t ** 0.4
            lift = lift + d["elbow"][li] * K.smoothstep(0.0, 0.24, t)                       # 肘：先往上蹿一截，再拐平往外走
            pts = o + (L * (t ** 0.93 if d["elbow"][li] < 0.2 else t * (0.62 + 0.38 * K.smoothstep(0.0, 0.35, t))))[:, None] * a + sw[:, None] * side + lift[:, None] * V3(0, 0, 1)
            ids = self.path(pts[1:], self.trunk[base], r0, 0.028 if self.k else 0.05, 0.75)
            self.limbs.append(ids)
            self.tips.append((pts[-1], 0))
            # 侧枝：左右交替，越靠梢越短，先平出再抬头
            subs = (0.30, 0.46, 0.62, 0.78) if self.k == 0 and L > 5 else (0.40, 0.66) if L > 1.6 else (0.55,)
            sg = 1 if li % 2 else -1
            for j, tt in enumerate(subs):
                sg = -sg
                k = min(len(ids) - 2, int(tt * (len(ids) - 1)))
                dirn = K.unit(self.P[ids[k + 1]] - self.P[ids[k - 1]])
                dirn = K.unit(V3(dirn[0], dirn[1], 0.0) + 1e-6)
                ln = L * (0.46 - 0.20 * tt) * r.uniform(0.85, 1.15) + (0.9 if self.k == 0 else 0.55)
                ang = sg * math.radians(r.uniform(38, 62))
                b = V3(dirn[0] * math.cos(ang) - dirn[1] * math.sin(ang), dirn[0] * math.sin(ang) + dirn[1] * math.cos(ang), 0)
                m = max(4, int(ln / st))
                s_ = np.linspace(0, 1, m)
                rise = ln * r.uniform(0.18, 0.62) * (1 if j % 2 == 0 else 0.55)
                q = self.P[ids[k]] + (ln * s_)[:, None] * b + (0.13 * ln * (np.sin(s_ * 6 + li + j) - math.sin(li + j)))[:, None] * np.cross(b, V3(0, 0, 1)) + (rise * s_ ** 0.8 - 0.25 * droop * s_ ** 3)[:, None] * V3(0, 0, 1)
                rs = self.rad[ids[k]] * 0.58
                sub = self.path(q[1:], ids[k], rs, 0.020, 0.8)
                self.tips.append((self.P[sub[-1]], 1))

    def build_clouds(self):
        """花云球：每个枝梢顶一朵扁云，互相挤开一点，中间自然留出能看见天和枝条的空洞。"""
        d, r = self.d, self.r
        C, R = [], []
        for p, lv in self.tips:
            k = d["cloud"][lv] * r.uniform(0.86, 1.16)
            C.append(p + V3(0, 0, 0.32 * k * d["flat"]))
            R.append(k)
        for x, y, z, k in d["top"]:
            C.append(V3(x, y, z))
            R.append(k)
        C, R = np.array(C), np.array(R)
        home = C.copy()
        zs = V3(1, 1, 1 / d["flat"])
        for _ in range(40):                                # 太挤就推开（按扁球的尺度量距离），同时往原位拉
            D = (C[:, None] - C[None]) * zs
            L = np.linalg.norm(D, axis=2) + np.eye(len(C)) * 1e3
            want = 0.80 * (R[:, None] + R[None])
            push = np.maximum(want - L, 0)[..., None] * D / L[..., None] * 0.18
            C = C + push.sum(1) / zs + (home - C) * 0.05
        C[:, 2] = np.maximum(C[:, 2], (1.15 if self.k else 2.5) + R * d["flat"] * 0.55)     # 树下留出站人的高度
        self.C, self.R, self.E = C, R, np.stack([R, R, R * d["flat"]], 1)
        self.E *= r.uniform(0.92, 1.08, self.E.shape)
        # 大云边上带几团小的，轮廓才不是一排大球
        pc, pe = [], []
        axis = C.mean(0)
        for c, e, k in zip(C, self.E, R):
            for j in range(d["puffs"]):
                a = math.atan2(c[1] - axis[1], c[0] - axis[0]) + r.uniform(-1.9, 1.9)
                el = r.uniform(-0.35, 0.65)
                n = V3(math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))
                q = k * r.uniform(0.34, 0.60)
                pc.append(c + n * e * r.uniform(0.98, 1.22))
                pe.append(V3(q * r.uniform(0.9, 1.25), q * r.uniform(0.9, 1.25), q * r.uniform(0.62, 0.85)))
        self.main = len(C)
        C, self.E = np.vstack([C, pc]), np.vstack([self.E, pe])
        R = np.r_[R, [e[0] for e in pe]]
        C[:, 2] = np.maximum(C[:, 2], (1.05 if self.k else 2.3) + self.E[:, 2] * 0.8)
        self.C, self.R = C, R
        # 垂梢：云的外缘下方挂几条细枝，越往下花越小
        self.hang = []
        for c, e in zip(C[:self.main], self.E[:self.main]):
            out = math.atan2(c[1] - axis[1], c[0] - axis[0])
            for j in range(3):
                a = out + r.uniform(-1.5, 1.5)
                p = c + V3(math.cos(a) * e[0] * r.uniform(0.70, 1.0), math.sin(a) * e[1] * r.uniform(0.70, 1.0), -e[2] * r.uniform(0.15, 0.5))
                L = min(r.uniform(*d["hang"]), p[2] - (0.9 if self.k else 1.7))
                if L > 0.2:
                    t = np.linspace(0, 1, 7)
                    self.hang.append(p + (0.45 * L * (t - 0.35 * t * t))[:, None] * azi(math.degrees(a)) - (L * t ** 1.25)[:, None] * V3(0, 0, 1) + r.normal(0, 0.015, (7, 3)))
        # 每朵云再长几个小鼓包，轮廓和明暗才有大小层次；鼓包偏上半
        self.lob = []
        for i in range(self.main):
            m = 5
            for j in range(m):
                a = j * TAU / m + r.uniform(-0.4, 0.4)
                el = r.uniform(0.05, 0.75)
                n = V3(math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))
                k = R[i] * r.uniform(0.36, 0.52)
                self.lob.append((i, C[i] + n * self.E[i] * 0.80, V3(k, k, k * (0.5 + 0.5 * d["flat"]))))
            self.lob.append((i, C[i] + V3(0, 0, self.E[i, 2] * 0.55), V3(0.5, 0.5, 0.42) * R[i]))

    def colonise(self):
        d, r, st = self.d, self.r, self.d["step"]
        A = []
        for c, e in zip(self.C, self.E):
            n = max(5, int(d["attract"] * (e[0] / d["cloud"][1]) ** 2))
            u = r.normal(0, 1, (n, 3))
            u = u / np.linalg.norm(u, axis=1, keepdims=True) * r.uniform(0.25, 1, (n, 1)) ** (1 / 3) * 0.97
            A.append(c + u * e)
        A = np.concatenate(A)
        ntr = len(self.trunk)
        for it in range(70):
            n = len(self.P)
            kd = KDTree(n)
            for i in range(ntr, n):
                kd.insert(self.P[i], i)
            kd.balance()
            pull, keep = {}, np.ones(len(A), bool)
            for ai, a in enumerate(A):
                _, i, dist = kd.find(a)
                if dist < st * 1.35:
                    keep[ai] = False
                elif dist < 3.2:
                    pull.setdefault(i, []).append(K.unit(a - self.P[i]))
            A = A[keep]
            if not len(A) or not pull:
                break
            for i, ds in pull.items():
                p = self.parent[i]
                go = K.unit(self.P[i] - self.P[p]) if p >= 0 else V3(0, 0, 1)
                v = K.unit(np.mean(ds, 0) + 0.45 * go + r.normal(0, 0.16, 3) + V3(0, 0, 0.05))
                q = self.P[i] + v * st
                if kd.find(q)[2] > st * 0.55:
                    self.node(q, i)

    def thicken(self):
        """枝条粗细：下游细枝的截面加起来（指数 2.3），主枝不低于设计值。再把长出来的小枝磨顺。"""
        n = len(self.P)
        P, par = np.array(self.P), np.array(self.parent)
        fixed = np.array(self.rad)
        kids = [[] for _ in range(n)]
        for i, p in enumerate(par):
            if p >= 0:
                kids[p].append(i)
        for _ in range(3):
            Q = P.copy()
            for i in range(n):
                if fixed[i] == 0 and par[i] >= 0 and kids[i]:
                    Q[i] = 0.5 * P[i] + 0.25 * P[par[i]] + 0.25 * np.mean(P[kids[i]], 0)
            P = Q
        ex, tip = 2.15, 0.0095
        acc = np.zeros(n)
        for i in range(n - 1, -1, -1):
            if acc[i] == 0:
                acc[i] = tip ** ex
            rr = max(acc[i] ** (1 / ex), fixed[i])
            if fixed[i] and par[i] >= 0 and fixed[par[i]]:
                rr = min(rr, fixed[i] * 1.25)
            acc[i] = max(acc[i], rr ** ex)
            if par[i] >= 0:
                acc[par[i]] += acc[i] if not fixed[i] else 0
            fixed[i] = rr
        self.P, self.par, self.rr, self.kids = P, par, fixed, kids
        # 拆成一条条链：每个节点把最粗的孩子留给自己，其余的另起一条，从父节点里面长出来
        self.chains = []
        todo = [(0, None)]
        while todo:
            i, frm = todo.pop()
            ch = [] if frm is None else [frm]
            while True:
                ch.append(i)
                ks = kids[i]
                if not ks:
                    break
                if i in self._trunkset and any(k in self._trunkset for k in ks):
                    main = next(k for k in ks if k in self._trunkset)
                else:
                    main = max(ks, key=lambda k: self.rr[k])
                todo += [(k, i) for k in ks if k != main]
                i = main
            self.chains.append((ch, frm is not None))

    @property
    def _trunkset(self):
        if not hasattr(self, "_ts"):
            self._ts = set(self.trunk)
        return self._ts


# ============================================================================ 3) 枝干网格
def limb_tubes(t):
    """粗的部分（要融合）与细的部分（直接放样）分两堆。返回 [(点, 半径, 边数)]。"""
    d, thick, thin = t.d, [], []
    thin += [(P, np.linspace(0.010, 0.004, len(P))) for P in t.hang]
    for ch, forked in t.chains:
        P, R = t.P[ch], t.rr[ch].copy()
        if forked:
            R[0] = min(R[0] * 0.8, R[1] * 1.45)            # 枝领：出枝处略粗，很快收回去
            if len(R) > 2:
                R[1] *= 1.10
        big = R > d["thick"]
        cut = int(np.argmin(big)) if not big.all() else len(R)
        if cut >= 2:
            thick.append((P[:min(cut + 1, len(P))], R[:min(cut + 1, len(R))]))
        s = max(cut - 1, 0) if cut >= 2 else 0
        if len(P) - s >= 2:
            thin.append((P[s:], R[s:]))
    r = t.r
    base = t.axis
    if d["strand"]:                                        # 老树干：几股拧在一起的筋，向上通到主枝，向下摊成根
        n = len(d["limb"])
        for li, (az, z0, *_, r0, _w) in enumerate(d["limb"]):
            if z0 >= 3.2:
                continue
            q = []
            for z in np.linspace(0.15, z0, 9):
                c = np.array([np.interp(z, base[:, 2], base[:, i]) for i in range(3)])
                tw = az + (z0 - z) * 34                     # 越往下越拧
                q.append(np.r_[c + azi(tw) * (0.42 + 0.12 * math.exp(-z * 2)), r0 * (0.86 + 0.16 * math.sin(z * 3.4 + li * 1.7))])
            thick.append((np.array(q)[:, :3], np.array(q)[:, 3]))
        for az, z, k in ((250, 1.25, 0.20), (40, 0.95, 0.17), (150, 1.75, 0.19), (320, 1.9, 0.15)):       # 树瘤
            c = np.array([np.interp(z, base[:, 2], base[:, i]) for i in range(3)]) + azi(az) * 0.56
            thick.append((np.stack([c - [0, 0, k * 0.7], c, c + [0, 0, k * 0.8]]), np.array([k * 0.5, k, k * 0.45])))
    roots = []
    m, c0 = d["roots"], base[int(np.argmin(np.abs(base[:, 2]))), :3]
    R0 = np.interp(0.4, base[:, 2], base[:, 3])
    for i in range(m):                                     # 根盘：从干基隆起，蜿蜒几下扎进土里
        a = i * 360 / m + r.uniform(-13, 13) + (14 if d["strand"] else 0)
        big = d["strand"]
        L = R0 * r.uniform(3.6, 5.4) if big else R0 * r.uniform(3.0, 4.4)
        seat = big and i in (2, 6)                         # 两条高一点、平一点的根，正好坐人
        if seat:
            L = 2.55
        s = np.linspace(0, 1, 11)
        z = (0.95 * R0 * 2.1) * np.exp(-s * (4.2 if not seat else 2.6)) * (1 - s) + (-0.42 * s ** 2.2 * (1.6 if not big else 1.0)) + 0.03 * np.sin(s * 9 + i)
        if seat:
            z = np.interp(s, [0, .16, .32, .52, .70, .86, 1], [0.80, 0.42, 0.24, 0.20, 0.12, -0.12, -0.45])
        w = r.uniform(-1, 1)
        dirs = np.array([azi(a + w * 26 * math.sin(q * 3.2) + (0 if q < 0.55 else r.normal(0, 3))) for q in s])
        P = c0 + dirs * (R0 * 0.45 + L * s)[:, None] + z[:, None] * V3(0, 0, 1)
        Rr = (R0 * (0.52 if big else 0.50)) * (1 - 0.80 * s ** 0.8) * r.uniform(0.85, 1.1)
        if seat:
            Rr = np.interp(s, [0, .3, .6, 1], [0.26, 0.215, 0.18, 0.05])
            t.seats.append((P[4], Rr[4], K.unit(dirs[4])))
        thick.append((P, Rr))
        roots.append((P, Rr))
        if big and not seat and r.random() < 0.7:          # 老根再分一叉
            b = azi(a + r.choice([-1, 1]) * 48)
            q = P[4] + (np.linspace(0, 1, 6) * L * 0.42)[:, None] * b + (-0.32 * np.linspace(0, 1, 6) ** 1.5)[:, None] * V3(0, 0, 1)
            thick.append((q, np.linspace(Rr[4] * 0.8, 0.03, 6)))
            roots.append((q, np.linspace(Rr[4] * 0.8, 0.03, 6)))
    return thick, thin, roots


def raw_mesh(name, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V).tolist(), [], [tuple(f) for f in F])
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def fuse(parts, voxel, tris, seed):
    """多根圆管 → 体素融合 → 磨顺分叉 → 减面。得到没有接缝的老树干。"""
    Vs, Fs, n = [], [], 0
    for P, R in parts:
        m = max(3, len(P))
        t = tube_piece(P, R, 10)
        Vs.append(t.V)
        Fs += [tuple(i + n for i in f) for f in t.F]
        n += len(t.V)
    ob = raw_mesh("SK_FUSE", np.concatenate(Vs), Fs)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = 0.5, 5
    bpy.context.view_layer.update()
    n = len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) * 2
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = min(1.0, tris / n)
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    V = np.empty(len(ev.vertices) * 3, np.float32)
    ev.vertices.foreach_get("co", V)
    F = [tuple(p.vertices) for p in ev.polygons]
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return V.reshape(-1, 3).astype(float), F


def tube_piece(P, R, sides):
    return K.tube(P, R, sides=sides, caps=True, up=(0.31, 0.17, 0.93) if abs(K.unit(P[1] - P[0])[2]) < 0.9 else (1, 0.1, 0))


class Wrap:
    """给融合后的树干贴 UV：找最近的中轴（干、主枝、根），u = 沿轴的米数，v = 绕轴的弧长；绕一圈正好是整数格贴图，不留接缝。"""

    def __init__(self, paths):
        self.S = []
        for P, R in paths:
            P, R = np.asarray(P, float), np.asarray(R, float)
            tan = K.unit(np.gradient(P, axis=0))
            side = K.unit(np.cross(tan[0], (0.31, 0.17, 0.93) if abs(tan[0][2]) < 0.9 else (1, 0.1, 0)))
            fr = []
            for q in tan:
                side = K.unit(side - np.dot(side, q) * q)
                fr.append((side, np.cross(q, side)))
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            rm = float(np.mean(R))
            self.S.append((P, R, np.array(fr), arc, 1.6 * max(1, round(TAU * rm / 1.6)) if rm > 0.2 else max(TAU * rm, 0.28), len(self.S) * 0.37))

    def near(self, c):
        """每个面心 → (哪条轴)。比的是离轴表面的距离，粗的地方不会被旁边细枝抢走。"""
        best, who = np.full(len(c), 1e9), np.zeros(len(c), int)
        for k, (P, R, *_ ) in enumerate(self.S):
            a, b = P[:-1], P[1:]
            ab = b - a
            t = np.clip(((c[:, None] - a) * ab).sum(2) / (ab * ab).sum(1), 0, 1)
            q = a + t[..., None] * ab
            d = np.linalg.norm(c[:, None] - q, axis=2) / np.maximum(R[:-1] + t * (R[1:] - R[:-1]), 0.02)
            m = d.min(1)
            w = m < best
            best[w], who[w] = m[w], k
        return who

    def uv(self, k, p):
        P, R, fr, arc, C, off = self.S[k]
        a, b = P[:-1], P[1:]
        ab = b - a
        t = np.clip(((p[:, None] - a) * ab).sum(2) / (ab * ab).sum(1), 0, 1)
        q = a + t[..., None] * ab
        i = np.argmin(np.linalg.norm(p[:, None] - q, axis=2), 1)
        j = np.arange(len(p))
        tt = t[j, i][:, None]
        w = p - q[j, i]
        s_ = fr[i, 0] * (1 - tt) + fr[i + 1, 0] * tt
        b_ = fr[i, 1] * (1 - tt) + fr[i + 1, 1] * tt
        th = np.arctan2((w * b_).sum(1), (w * s_).sum(1))
        return arc[i] + tt[:, 0] * (arc[i + 1] - arc[i]) + off, th, C


def moss_of(V, N, kind, big):
    """青苔：干基、背阴（东北）一侧、大枝朝上的面。0–1。"""
    n = K.fbm(V[:, 0] * 1.7 + V[:, 2] * 0.9 + kind * 9, V[:, 1] * 1.7 - V[:, 2] * 1.3, 3, 5)
    low = np.exp(-np.maximum(V[:, 2], 0) / (0.75 if big else 0.4))
    shade = np.clip(0.5 + 0.55 * (N[:, 0] + N[:, 1]) * 0.7, 0, 1)
    top = np.clip((N[:, 2] - 0.35) / 0.5, 0, 1) * np.clip(1.25 - V[:, 2] / (6.0 if big else 3.5), 0, 1)
    return np.clip(low * (0.30 + 0.75 * shade) + 0.85 * top * (0.4 + 0.6 * shade) + n * 0.55 - 0.18, 0, 1)


def wood(t, coll, mat, base):
    """一棵树的木头：L0 近看，L1 远看（只留看得见的枝）。"""
    d = t.d
    t.seats = []
    thick, thin, roots = limb_tubes(t)
    big = d["strand"]
    up = np.vstack([t.axis, t.axis[-1] + np.r_[(t.axis[-1] - t.axis[-6])[:3] / np.linalg.norm((t.axis[-1] - t.axis[-6])[:3]) * (1.6 if big else 0.8), 0]])      # 中轴往上延一截，杈口那圈的 UV 才不会挤在一个数上拉丝
    wrap = Wrap([(up[:, :3], up[:, 3] * (1.25 if big else 1.1))] + [(t.P[c2], t.rr[c2]) for ch, f in t.chains for c2 in [ch if f else ch[len(t.trunk) - 1:]] if len(c2) > 2 and t.rr[c2[1]] > d["thick"]] + roots)
    out = {}
    for lod, (vox, tris, sides, rmin) in enumerate([(d["voxel"], d["tris"], None, 0.0), (d["voxel"] * 2.0, d["tris"] // 7, 3, 0.016 if t.k else 0.024)]):
        V, F = fuse(thick, vox, tris, t.k)
        Fa = np.array([f if len(f) == 3 else f[:3] for f in F])
        c = V[Fa].mean(1)
        who = wrap.near(c)
        uv = [None] * len(F)
        for k in np.unique(who):
            fs = np.nonzero(who == k)[0]
            idx = np.concatenate([F[i] for i in fs])
            u, th, C = wrap.uv(k, V[idx])
            at = 0
            for i in fs:
                m = len(F[i])
                h = th[at:at + m]
                h = h[0] + (h - h[0] + math.pi) % TAU - math.pi              # 跨过接缝的面：角度接着往下数
                uv[i] = np.stack([u[at:at + m], h / TAU * C], 1)
                at += m
        g = K.Geo()
        g.add(K.Piece(V, F, None, np.concatenate(uv)), (1, 1, 1), 0, True)
        nb = len(V)
        for P, R in thin:
            keep = R >= rmin
            if keep.sum() < 2:
                continue
            P, R = P[keep], R[keep]
            sd = sides or (7 if R.max() > 0.05 else 5 if R.max() > 0.022 else 3)
            if len(P) > 4:                                 # 隔点抽稀，梢头保留
                step = 2 if lod == 0 else 3
                sel = sorted(set(list(range(0, len(P), step)) + [len(P) - 1]))
                P, R = P[sel], R[sel]
            R = R.copy()
            R[-1] *= 0.45
            g.add(tube_piece(P, R, sd), (1, 1, 1), 0, True)
        ob = g.to_object("WOOD_%d_L%d" % (t.k, lod), coll, [mat])
        me = ob.data
        K.bake_occ(ob, dist=0.8 if big else 0.5, rays=40)
        n = len(me.vertices)
        co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_get("normal", no)
        co, no = co.reshape(-1, 3).astype(float), no.reshape(-1, 3).astype(float)
        fine = np.arange(n) >= nb
        # 色：干基偏冷灰，往上偏暖褐，细枝深红褐；大块深浅用低频噪声
        h = np.clip(co[:, 2] / (4.0 if big else 2.5), 0, 1)[:, None]
        nz = K.fbm(co[:, 0] * 0.9 + 3, co[:, 1] * 0.9 + co[:, 2] * 0.7, 3, 11)[:, None]
        c = K.srgb("#8A7A74") * (1 - h) + K.srgb("#94796A") * h
        c = np.where(fine[:, None], K.srgb("#86695E"), c) * (1 + 0.16 * nz)
        ca = me.color_attributes["col"]
        ca.data.foreach_set("color", np.column_stack([K.tint_of(np.clip(c, 0, 1), base), np.ones(n)]).astype(np.float32).ravel())
        me.attributes.remove(me.attributes["wear"])
        ms = moss_of(co, no, t.k, big)
        ms[fine] = 0
        me.attributes.new("wear", "FLOAT", "POINT").data.foreach_set("value", ms.astype(np.float32))
        me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", t.sway(co).astype(np.float32))
        out[lod] = g.tris
    return out


def sway_at(self, p):
    """随风摆动量（米）：离树干越远、越高越活；粗枝几乎不动。花簇和细枝用同一个式子，才不会花枝分家。"""
    q = np.hypot(p[:, 0] - np.interp(p[:, 2], self.axis[:, 2], self.axis[:, 0]), p[:, 1] - np.interp(p[:, 2], self.axis[:, 2], self.axis[:, 1]))
    H = 12.5 if self.k == 0 else 7.0
    a = np.clip(q / (9.0 if self.k == 0 else 4.0), 0, 1.2) ** 1.6
    return np.clip(0.26 * a + 0.10 * np.clip(p[:, 2] / H - 0.35, 0, 1), 0, 0.4) * np.clip((p[:, 2] - 1.2) / 1.5, 0, 1)


Tree.sway = sway_at


# ============================================================================ 4) 花簇落点
def ell(p, c, e):
    return np.linalg.norm((p - c) / e, axis=-1)


def blossoms(t):
    """花簇贴着花云的外壳开，壳里零星，露在外面的细枝上也开几小簇。返回逐簇数据（已按分级先后排序）。"""
    d, r = t.d, np.random.default_rng(t.d["seed"] + 100)
    balls = [(i, c, e) for i, (c, e) in enumerate(zip(t.C, t.E))] + t.lob
    area = np.array([e[0] ** 2 for _, _, e in balls])
    N = int(d["clusters"] * 2.3)
    P, own = [], []
    for (i, c, e), n in zip(balls, (N * area / area.sum()).astype(int)):
        k = np.arange(n) + 0.5
        z = 1 - 2 * k / n
        a = k * 2.39996323 + r.uniform(0, 6)
        u = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
        P.append(c + u * e * r.uniform(0.80, 1.05, (n, 1)) + r.normal(0, 0.05, (n, 3)))
        own.append(np.full(n, i))
    P, own = np.concatenate(P), np.concatenate(own)
    deep = np.min([ell(P, c, e) for _, c, e in balls], 0)                    # <1 = 埋在别的球里
    n3 = K.fbm(P[:, 0] * 0.85 + P[:, 2] * 0.6 + d["seed"], P[:, 1] * 0.85 - P[:, 2] * 0.7, 3, 3)
    und = (P[:, 2] - t.C[own, 2]) / t.E[own, 2]
    keep = (deep > 0.72) | (r.random(len(P)) < 0.10)
    keep &= n3 > -0.30 - 0.25 * r.random(len(P))                             # 成片的空洞，不是均匀变稀
    keep &= ~((und < -0.55) & (r.random(len(P)) < 0.55))                      # 云底稀，仰头能看见枝条
    P, own = P[keep], own[keep]
    kind = np.zeros(len(P))
    # 细枝上的小簇
    Q = []
    for i in range(len(t.P)):
        if t.rr[i] < 0.030 and i not in t._trunkset:
            q = t.P[i]
            if min(ell(q, c, e) for _, c, e in balls) > 0.88:
                Q.append(q + r.normal(0, 0.05, 3))
            elif not t.kids[i] and r.random() < 0.6:
                Q.append(q)
    for H in t.hang:                                                           # 垂梢上一路开下来
        L = np.linalg.norm(H[-1] - H[0])
        for u in np.arange(0.05, 1.0, 0.13 / L):
            Q.append(np.array([np.interp(u, np.linspace(0, 1, len(H)), H[:, j]) for j in range(3)]) + r.normal(0, 0.035, 3))
    Q = np.array(Q).reshape(-1, 3)
    o2 = np.argmin([ell(Q, c, e) for c, e in zip(t.C, t.E)], 0) if len(Q) else np.zeros(0, int)
    P, own, kind = np.vstack([P, Q]), np.r_[own, o2], np.r_[kind, np.ones(len(Q))]
    # 离得太近的去掉一个
    kd = KDTree(len(P))
    for i, p in enumerate(P):
        kd.insert(p, i)
    kd.balance()
    gone, gap = np.zeros(len(P), bool), 0.185 if t.k == 0 else 0.155
    for i in r.permutation(len(P)):
        if not gone[i]:
            for _, j, _d in kd.find_range(P[i], gap):
                if j != i:
                    gone[j] = True
    P, own, kind = P[~gone], own[~gone], kind[~gone]
    # 明暗法线：大云 + 所在鼓包 + 整个树冠，按比例混
    crown = np.array([t.C[:, 0].mean(), t.C[:, 1].mean(), t.C[:, 2].min() * 0.6 + t.C[:, 2].mean() * 0.4])
    nb = K.unit((P - t.C[own]) / t.E[own])
    D = np.array([ell(P, c, e) for _, c, e in t.lob])
    li = np.argmin(D, 0)
    lc, le = np.array([c for _, c, _ in t.lob])[li], np.array([e for _, _, e in t.lob])[li]
    nl = K.unit((P - lc) / le)
    N_ = K.unit(0.50 * nb + 0.42 * nl + 0.22 * K.unit(P - crown))
    # 遮蔽：向上半球被别的云挡掉多少
    ks = np.arange(20) + 0.5
    z = 1 - 0.92 * ks / 20
    az = ks * 2.39996323
    occ = np.zeros(len(P))
    for dx, dy, dz in np.stack([np.sqrt(1 - z * z) * np.cos(az), np.sqrt(1 - z * z) * np.sin(az), z], 1):
        v = V3(dx, dy, dz)
        hit = np.zeros(len(P))
        for c, e in zip(t.C, t.E):
            o = (P + 0.25 * N_ - c) / e
            w = v / e
            A_, B_, C_ = (w * w).sum(), (o * w).sum(1), (o * o).sum(1) - 0.72
            q = B_ * B_ - A_ * C_
            sq = np.sqrt(np.maximum(q, 0))
            ln = np.where((q > 0) & (-B_ + sq > 0), (-B_ + sq - np.maximum(-B_ - sq, 0)) / A_, 0)   # 穿过云的长度
            hit = np.maximum(hit, np.clip(ln / 0.9, 0, 1))
        occ += hit / 20
    # 分级先后：最远点优先，任何一段前缀都铺得匀；细枝小簇排在后面，远看先隐去
    n = len(P)
    on_hang = np.zeros(n, bool)
    for H in t.hang:
        on_hang |= (np.min(np.linalg.norm(P[:, None] - H[None], axis=2), 1) < 0.12) & (kind == 1)
    rank = np.zeros(n)
    dmin = np.full(n, 1e9)
    i = int(np.argmax(P[:, 2]))
    main = kind == 0
    dmin[~main] = -1
    for q in range(int(main.sum())):
        rank[i] = q / main.sum()
        dmin = np.minimum(dmin, np.where(main, ((P - P[i]) ** 2).sum(1), -1))
        dmin[i] = -1
        i = int(np.argmax(dmin))
    rank[~main] = np.where(on_hang[~main], r.uniform(0.03, 0.55, int((~main).sum())), r.uniform(0.30, 1.0, int((~main).sum())))
    od = np.argsort(rank, kind="stable")
    P, own, kind, N_, occ = P[od], own[od], kind[od], N_[od], occ[od]
    # 卡片：朝向在法线附近乱偏；大小；用哪一格
    hung = np.zeros(n)
    for H in t.hang:
        d2 = np.min(np.linalg.norm(P[:, None] - H[None], axis=2), 1)
        hung = np.maximum(hung, np.where((d2 < 0.12) & (kind == 1), np.clip((H[0, 2] - P[:, 2]) / max(H[0, 2] - H[-1, 2], 0.1), 0, 1), 0))
    card = K.unit(N_ + r.normal(0, 0.45, (n, 3)))
    size = np.where(kind == 0, r.uniform(0.50, 0.70, n), r.uniform(0.42, 0.56, n)) * (1.0 if t.k == 0 else 0.92) * (1 - 0.45 * hung)
    cell = np.where(kind == 0, r.choice(7, n, p=[.17, .17, .17, .12, .15, .17, .05]), r.choice([7, 8, 9, 6, 3, 0], n, p=[.10, .10, .10, .25, .25, .20]))
    cell = np.where(hung > 0, r.choice([6, 3, 0, 4], n), cell)
    edge = (kind == 0) & (r.random(n) < 0.05)
    cell[edge] = r.choice([7, 8, 9], int(edge.sum()))
    return dict(P=P, N=N_, card=card, size=size, cell=cell, occ=occ, own=own, sway=t.sway(P), roll=r.uniform(-1, 1, n), rnd=r.random(n))


def write_bloom(sets):
    b = X.Bin()
    doc = dict(format="windbay-bloom-1", bin="sakura_bloom.bin", stride=28, layout="f32 x,y,z,size | i8 nx,ny,nz,roll | i8 cx,cy,cz,sway(/127*.4 m) | u8 cell,occ,rnd,cloud", kinds=[])
    for k, (t, s) in sorted(sets.items()):
        n = len(s["P"])
        rec = np.zeros(n, dtype=[("p", "<f4", 4), ("n", "i1", 4), ("c", "i1", 4), ("m", "u1", 4)])
        rec["p"] = np.column_stack([s["P"], s["size"]])
        rec["n"] = np.round(np.column_stack([s["N"], s["roll"]]) * 127)
        rec["c"] = np.round(np.column_stack([s["card"], np.clip(s["sway"] / 0.4, 0, 1)]) * 127)
        rec["m"] = np.column_stack([s["cell"], np.round(np.clip(s["occ"], 0, 1) * 255), np.round(s["rnd"] * 255), s["own"] % 256])
        raw = np.frombuffer(rec.tobytes(), np.uint8)
        lo, hi = s["P"].min(0) - 0.4, s["P"].max(0) + 0.4
        rad = float(np.quantile(np.hypot(s["P"][:, 0] - s["P"][:, 0].mean(), s["P"][:, 1] - s["P"][:, 1].mean()), 0.97))
        doc["kinds"].append(dict(kind=k, offset=b.put(raw, np.uint8), count=n, min=lo.round(3).tolist(), max=hi.round(3).tolist(), centre=[round(float(v), 3) for v in s["P"].mean(0)],
                                 crown=round(rad, 2), height=round(float(hi[2]), 2), trunk=round(float(np.interp(1.2, t.axis[:, 2], t.axis[:, 3])) * (1.35 if t.d["strand"] else 1.0), 3),
                                 clouds=[[round(float(v), 3) for v in (*c, *e)] for c, e in zip(t.C, t.E)]))
        print("花簇 kind %d：%d 簇，冠幅 %.1f × %.1f，高 %.1f" % (k, n, hi[0] - lo[0], hi[1] - lo[1], hi[2]), flush=True)
    with open(os.path.join(X.OUT, "sakura_bloom.bin"), "wb") as f:
        f.write(bytes(b.b))
    with open(os.path.join(X.OUT, "sakura_bloom.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))


def perches(t, coll):
    """巨樱：根盘上的坐处、低枝上的坐处，和飞累了能落脚的大枝面。"""
    def mark(name, p, face, high):
        e = bpy.data.objects.new(name, None)
        e.location = p
        e.rotation_euler = (0, 0, math.atan2(face[1], face[0]) + math.pi / 2)            # -Y 朝外
        e["high"] = high
        coll.objects.link(e)
    for i, (p, r, out) in enumerate(t.seats):
        mark("MARK_seat_root%d" % i, p + V3(0, 0, r * 0.93), np.cross(out, V3(0, 0, 1)) * (1 if i else -1), 0.42)
    low = t.limbs[0]
    k = low[int(len(low) * 0.30)]
    tan = K.unit(t.P[low[int(len(low) * 0.30) + 1]] - t.P[k])
    mark("MARK_perch_limb", t.P[k] + V3(0, 0, t.rr[k] * 0.95), np.cross(tan, V3(0, 0, 1)), 0.42)
    for li, ids in enumerate(t.limbs):
        P, R = t.P[ids], t.rr[ids]
        tan = K.unit(np.gradient(P, axis=0))
        ok = (R > 0.12) & (np.abs(tan[:, 2]) < 0.62)
        V, F = [], []
        for p, r_, q in zip(P[ok], R[ok], tan[ok]):
            sd = K.unit(np.cross(q, V3(0, 0, 1))) * max(r_, 0.22)
            V += [p + sd + V3(0, 0, r_ * 0.9), p - sd + V3(0, 0, r_ * 0.9)]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(V) // 2 - 1)]
        if F:
            ob = raw_mesh("WALK_limb%d" % li, V, F)
            bpy.context.scene.collection.objects.unlink(ob)
            coll.objects.link(ob)


def build(kinds):
    K.stage(floor=None)
    coll = K.ensure_coll("AST_Sakura")
    col, brk = bark()
    mat = K.mat_paint("MAT_M4_SakuraBark", col, brk, 1.6)
    base = K.mean_hex(col)
    sets = {}
    for k in kinds:
        t = Tree(k)
        st = wood(t, coll, mat, base)
        sets[k] = (t, blossoms(t))
        if t.d["strand"]:
            perches(t, coll)
        print("树 kind %d：节点 %d，链 %d，花云 %d，木头 L0 %d / L1 %d 三角面" % (k, len(t.P), len(t.chains), len(t.C), st[0], st[1]), flush=True)
    write_bloom(sets)
    X.export("sakura", coll)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bark()                                                 # 必须在 stage() 清场之前画，清场会连笔刷一起删掉
    os.environ.pop("M4_REPAINT", None)
    if not args or "tex" in args:
        bloom()
        fallen()
    if not args or "tree" in args:
        build([0, 1, 2, 3])
