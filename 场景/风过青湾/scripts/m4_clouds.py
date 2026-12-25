"""《风过青湾》漫游版云画：离线生成，网页端按太阳方向重新上色（roam/skypaint.js 使用）。

    Blender -b --factory-startup --python-exit-code 1 --python m4_clouds.py -- all [--cache 目录] [--only H1,M2] [--scale .5]
    步骤可分开跑：render（堆云体、烘受光） / paint（逐笔重画） / atlas（拼图集） / strokes（天空笔触） / preview（离线看明暗，不进资产）

做法：
  1) render  云是一堆层层鼓起的球（大团 → 中团 → 小团 → 碎粒），底面削平。红、绿、蓝三盏灯分别从左、右、上照，
             一次 Cycles 渲染就得到三个方向各自的受光（含自遮挡和团块之间的反光）。
  2) paint   按受光的等值线方向铺上万笔短色带，每一笔只取一个颜色 —— 体块交界因此是笔触边而不是渐变；
             轮廓也由笔触的并集决定，不是球的圆弧。
  3) atlas   R 左受光 G 右受光 B 上受光 A 有向距离（.5 为轮廓，±24 像素）。轮廓在任何远近都清晰，还能让它慢慢翻卷。
没有写死颜色：亮/中/暗三色由网页端的时段决定。
"""
import json
import math
import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "网页预览", "public", "assets", "m4", "tex")
RANGE = 24.0        # 有向距离的范围（像素）

# ---------------------------------------------------------------- 云的大形（手工摆的大团，决定轮廓；x 右 z 上 y 离镜头，单位=图高）
# 每团 (x, z, r, y)。size 图集里的像素，zoom 图高对应的单位长度，detail 小团的疏密
CLOUDS = {
    # 高塔：头部宽、两侧近乎竖直再往外悬挑，右肩高、左肩低；下三分之一才铺开（多半藏在山后）
    "H1": dict(size=(2048, 1536), seed=11, detail=1.0, blobs=[
        (.00, .86, .100, .02), (.13, .85, .095, .0), (-.12, .80, .105, .0), (.24, .76, .100, .0), (.05, .74, .150, -.03), (-.23, .70, .100, .0), (.30, .66, .095, .02),
        (-.10, .63, .150, -.03), (.14, .61, .170, -.05), (-.27, .60, .095, .02), (.01, .51, .180, -.07), (.25, .53, .115, -.01), (-.19, .49, .130, -.03),
        (.41, .52, .090, .0), (.48, .44, .100, .0), (.36, .41, .130, -.03), (-.37, .41, .090, .0), (-.29, .37, .120, -.03), (-.46, .34, .085, .0),
        (.12, .37, .190, -.10), (-.08, .33, .190, -.11), (.30, .28, .160, -.10), (-.28, .25, .150, -.10), (.51, .30, .110, -.01), (-.47, .23, .105, -.02),
        (.61, .21, .070, .0), (-.59, .17, .065, .0), (.00, .16, .160, -.16), (.20, .14, .150, -.17), (-.20, .14, .140, -.14), (.40, .14, .130, -.12), (-.40, .12, .095, -.10), (.55, .11, .075, -.06)]),
    # 宽山形：主峰居中偏右，左右各有一个矮一截的分峰，中间留出凹口
    "H2": dict(size=(2048, 1536), seed=23, detail=1.0, blobs=[
        (.13, .84, .100, .02), (.01, .79, .100, .0), (.24, .78, .100, .0), (.10, .70, .150, -.03), (-.05, .66, .115, .0), (.28, .66, .115, .0),
        (.14, .55, .180, -.06), (.0, .50, .150, -.04), (.29, .50, .130, -.02), (-.34, .56, .090, .0), (-.26, .50, .090, .0), (-.43, .48, .090, .0),
        (-.34, .42, .130, -.02), (-.22, .37, .120, -.04), (-.47, .36, .100, .0), (-.34, .28, .150, -.07), (-.51, .26, .100, -.02), (.49, .49, .085, .0),
        (.57, .42, .080, .0), (.42, .40, .110, -.02), (.52, .32, .120, -.03), (.40, .26, .140, -.08), (.10, .36, .190, -.10), (-.10, .27, .170, -.10),
        (.24, .27, .170, -.11), (.05, .17, .160, -.16), (-.22, .16, .140, -.14), (.24, .15, .140, -.15), (.42, .15, .110, -.12), (-.42, .15, .110, -.10),
        (-.60, .16, .065, .0), (.63, .18, .070, .0), (.62, .28, .070, .0), (-.63, .24, .050, .0)]),
    # 云堤：一排高低不等的塔头
    "H3": dict(size=(2048, 1024), seed=37, detail=.9, blobs=[
        (-.52, .62, .17, .0), (-.40, .70, .13, .02), (-.62, .46, .15, .02), (-.44, .48, .20, -.06), (-.27, .50, .15, .0), (-.76, .30, .13, .0), (-.55, .28, .20, -.1),
        (-.16, .38, .15, .0), (-.30, .28, .19, -.1), (-.02, .33, .13, .02), (.10, .42, .13, .0), (.20, .54, .125, .02), (.30, .47, .15, -.02), (.18, .32, .17, -.06),
        (.42, .35, .15, .0), (.02, .20, .16, -.1), (.32, .22, .17, -.1), (.55, .25, .13, .0), (.68, .20, .10, .02), (.80, .14, .07, .02), (-.88, .16, .075, .02),
        (-.72, .15, .12, -.06), (-.12, .15, .13, -.12), (.50, .13, .12, -.08), (.66, .11, .08, -.04)]),
    # 中等积云
    "M1": dict(size=(1024, 768), seed=41, detail=.7, blobs=[
        (-.14, .56, .15, .0), (.02, .60, .13, .0), (.17, .50, .15, .0), (-.29, .42, .14, .0), (.0, .42, .20, -.06), (.31, .36, .13, .0), (-.42, .29, .12, .0), (.14, .28, .19, -.1),
        (-.18, .26, .18, -.1), (.44, .24, .11, .0), (-.55, .19, .085, .0), (.57, .15, .07, .0), (.30, .16, .13, -.1), (-.36, .15, .12, -.08)]),
    "M2": dict(size=(1024, 768), seed=53, detail=.7, blobs=[
        (.24, .56, .15, .0), (.10, .50, .14, .0), (.37, .44, .14, .0), (.20, .36, .20, -.06), (-.06, .37, .13, .0), (-.24, .40, .12, .0), (-.36, .32, .12, .0), (-.18, .24, .18, -.05),
        (.47, .26, .13, .0), (-.49, .21, .10, .0), (.03, .20, .17, -.1), (.60, .16, .08, .0), (-.62, .13, .06, .0), (.34, .15, .14, -.1), (-.36, .14, .11, -.06)]),
    "M3": dict(size=(1024, 512), seed=67, detail=.6, blobs=[
        (-.30, .52, .20, .0), (-.10, .58, .19, .0), (-.48, .36, .17, .0), (-.20, .34, .24, -.06), (.10, .40, .18, .0), (.30, .34, .17, .0), (.12, .24, .19, -.08),
        (.48, .26, .14, .0), (-.66, .22, .11, .0), (.66, .19, .10, .0), (-.45, .18, .15, -.08), (.38, .16, .13, -.08), (.80, .13, .06, .0), (-.80, .13, .055, .0)]),
    "M4": dict(size=(1024, 512), seed=71, detail=.6, blobs=[
        (.34, .50, .19, .0), (.18, .42, .20, .0), (.50, .36, .16, .0), (.0, .32, .17, .0), (.28, .26, .21, -.08), (-.20, .36, .15, .0), (-.36, .28, .15, .0),
        (-.10, .20, .16, -.08), (-.54, .20, .11, .0), (.66, .20, .11, .0), (-.70, .13, .06, .0), (.80, .12, .055, .0), (-.38, .14, .10, -.08)]),
    # 山腰云带：很扁的一长条，几处鼓起；碎云：三五簇互不相连的小团
    "B1": dict(size=(2048, 512), seed=83, detail=.5, foot=.45, row=[(-1.75, .10), (-1.5, .16), (-1.2, .24), (-.95, .20), (-.7, .27), (-.4, .34), (-.15, .27), (.1, .22), (.38, .30), (.62, .24), (.9, .17), (1.2, .22), (1.45, .15), (1.7, .09)]),
    "B2": dict(size=(1024, 512), seed=89, detail=.5, foot=.45, row=[(-.85, .11), (-.62, .22), (-.38, .32), (-.12, .27), (.12, .35), (.36, .26), (.6, .17), (.82, .10)]),
    # clumps：每簇 (左, 右, 底高, 高)
    "S1": dict(size=(1024, 512), seed=97, detail=.6, foot=0, clumps=[(-.86, -.22, .26, .34), (-.10, .28, .62, .17), (.14, .88, .22, .30), (-.13, .05, .12, .10)]),
    "S2": dict(size=(1024, 512), seed=101, detail=.6, foot=0, clumps=[(-.88, -.58, .54, .18), (-.47, .24, .22, .36), (.36, .90, .50, .24), (.42, .74, .16, .10)]),
}
# 薄云：不需要体块，直接用长笔触画。kind: cirrus 羽状高云 / mackerel 鱼鳞絮 / veil 能飞穿的薄云
WISPS = {
    "C1": dict(size=(2048, 512), seed=5, kind="cirrus"), "C2": dict(size=(2048, 512), seed=17, kind="mackerel"),
    "V1": dict(size=(1024, 512), seed=61, kind="veil"),
}
ATLAS = 4096
PLACE = {   # 图集里的左上角
    "H1": (0, 0), "H2": (2048, 0), "H3": (0, 1536), "M1": (2048, 1536), "M2": (3072, 1536), "M3": (2048, 2304), "M4": (3072, 2304),
    "C1": (0, 2560), "C2": (0, 3072), "B1": (2048, 2816), "B2": (2048, 3328), "S1": (3072, 3328), "S2": (0, 3584), "V1": (1024, 3584),
}


# ================================================================ 1) 堆云体
def ico(sub):
    """单位二十面体球（顶点, 三角面）。"""
    t = (1 + 5 ** .5) / 2
    V = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
    F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    V /= np.linalg.norm(V, axis=1)[:, None]
    for _ in range(sub):
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        mid = V[u].mean(1); mid /= np.linalg.norm(mid, axis=1)[:, None]
        n = len(V); V = np.concatenate([V, mid]); k = len(F); a, b, c = inv[:k] + n, inv[k:2 * k] + n, inv[2 * k:] + n
        F = np.concatenate([np.stack([F[:, 0], a, c], 1), np.stack([F[:, 1], b, a], 1), np.stack([F[:, 2], c, b], 1), np.stack([a, b, c], 1)])
    return V, F


def grow(P, R, rng, per, size, bias, keep, bury):
    """在每个母团表面再鼓出 per 个小团。bias 朝上朝外的偏好；keep(位置)=概率，让细节成簇、留出大块安静的面。"""
    n = len(P); k = rng.poisson(per * np.ones(n)); own = np.repeat(np.arange(n), k); m = len(own)
    d = rng.normal(size=(m, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    d[:, 2] = np.where(d[:, 2] < -.15, -d[:, 2] * .8, d[:, 2]) + bias
    d[:, 1] = np.where(d[:, 1] > .35, -d[:, 1], d[:, 1])        # 背对镜头的一面看不见，全挪到前面来
    d /= np.linalg.norm(d, axis=1)[:, None]
    r = R[own] * size * np.exp(rng.normal(size=m) * .30)
    p = P[own] + d * (R[own] - r * bury)[:, None]
    ok = rng.random(m) < keep(p) * (1.15 - .75 * np.abs(d[:, 1]) ** 1.5)      # 正对镜头的面留得整一点，细节往轮廓上去
    # 埋在别的大团里面的不要
    p, r = p[ok], r[ok]
    if len(p):
        deep = np.zeros(len(p), bool)
        for q, s in zip(P, R):
            deep |= np.linalg.norm(p - q, axis=1) < s - r * 1.05
        p, r = p[~deep], r[~deep]
    return p, r


def noise3(p, f, seed):
    """几个不同方向的正弦叠出来的平滑起伏，-1..1，只用来决定哪里碎、哪里整。"""
    g = np.random.default_rng(seed); s = np.zeros(len(p))
    for _ in range(6):
        k = g.normal(size=3); k *= f / np.linalg.norm(k); s += np.sin(p @ k + g.random() * 6.28)
    return s / 3


def build(spec):
    rng = np.random.default_rng(spec["seed"]); q = spec["detail"]
    if "row" in spec:       # 扁带：给每处的高度，自动填满
        r = np.array(spec["row"], float); x = np.arange(r[0, 0], r[-1, 0], .085) + rng.normal(size=int(np.ceil((r[-1, 0] - r[0, 0]) / .085))) * .02; h = np.interp(x, r[:, 0], r[:, 1])
        b = np.concatenate([np.stack([x, .10 + h * f, np.clip(h * .42, .045, .12) * g, np.full(len(x), -.10 * f + .05)], 1) for f, g in ((.95, .8), (.5, 1.1), (.1, 1.0))]); b[:, 2] *= np.exp(rng.normal(size=len(b)) * .18)
    elif "clumps" in spec:  # 几簇互不相连的小云，各有各的平底
        b = []
        for l, r, z, h in spec["clumps"]:
            n = int((r - l) / .055) + 2; t = np.linspace(.04, .96, n); f = np.sin(np.pi * t ** rng.uniform(.7, 1.4)) ** .8 * rng.uniform(.62, 1.05, n); x = l + (r - l) * t
            for k, g in ((.80, .8), (.35, 1.0)):
                b.append(np.stack([x + rng.normal(size=n) * .012, z + h * f * k, np.clip(h * f * .30, .020, .10) * g * np.exp(rng.normal(size=n) * .2), rng.normal(size=n) * .02 - .05 * (1 - k)], 1))
        b = np.concatenate(b)
    else:
        b = np.array(spec["blobs"], float)
    # 云底补一排扁团，免得大团之间露出豁口
    x = np.arange(0, 0) if "blobs" not in spec else np.arange(b[:, 0].min() + .10, b[:, 0].max() - .08, .10); b = np.concatenate([b, np.stack([x, np.full(len(x), .125), .105 + .02 * np.sin(x * 23), np.full(len(x), -.05)], 1)])
    P0 = b[:, [0, 3, 1]].copy(); R0 = b[:, 2] * .84       # 大团收小一点，让鼓出来的中团之间留得住凹口
    calm = lambda p: np.clip(.52 + .75 * noise3(p, 7.0, spec["seed"] + 1), .06, 1)
    P1, R1 = grow(P0, R0, rng, 20, .40, .28, lambda p: np.clip(.75 + .4 * noise3(p, 5.0, spec["seed"]), .25, 1), .12)
    P2, R2 = grow(P1, R1, rng, 12 * q + 3, .42, .20, calm, .10)
    P3, R3 = grow(P2, R2, rng, 6 * q + 2, .42, .12, lambda p: np.clip(.35 + .7 * noise3(p, 16.0, spec["seed"] + 2), .03, 1), .10)
    return [(P0, R0 * .97, 4), (P1, R1, 3), (P2, R2, 2), (P3, R3, 1)]


def mesh_of(levels, rng):
    Vs, Fs, n = [], [], 0
    for P, R, sub in levels:
        V, F = ico(sub)
        sc = 1 + rng.normal(size=(len(P), 3)) * .10; sc[:, 2] *= .94
        v = P[:, None] + V[None] * (R[:, None] * sc)[:, None]
        # 球面本身再起伏一点，不要一颗颗正圆
        flat = v.reshape(-1, 3); flat += (np.repeat(P, len(V), 0) - flat) * (noise3(flat, 34.0, 3) * .035)[:, None]
        Vs.append(flat); Fs.append((F[None] + (np.arange(len(P)) * len(V))[:, None, None]).reshape(-1, 3) + n); n += len(flat)
    return np.concatenate(Vs), np.concatenate(Fs)


def render(name, spec, cache, scale):
    import bpy
    t0 = time.time(); rng = np.random.default_rng(spec["seed"] + 99)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    V, F = mesh_of(build(spec), rng)
    # 缩放到画幅里，四周留边；底面往下压平，只留一点起伏
    asp = spec["size"][0] / spec["size"][1]; base = .085; lo, hi = V.min(0), V.max(0)
    k = min((asp - .09) / (hi[0] - lo[0]), (.965 - base) / (hi[2] - .06)); V[:, 0] = (V[:, 0] - (lo[0] + hi[0]) / 2) * k; V[:, 1] *= k; V[:, 2] = (V[:, 2] - .06) * k + base
    if "clumps" in spec:    # 每个顶点归到自己那一簇的底面
        cx = (V[:, 0] / k + (lo[0] + hi[0]) / 2); z = V[:, 2]; flat = np.full(len(V), -1.)
        for l, r, zb, h in spec["clumps"]:
            zz = (zb - .06) * k + base; hit = (cx > l - .05) & (cx < r + .05) & (z > zz - .14 * k) & (z < zz + h * k * 1.3); flat[hit] = np.maximum(flat[hit], zz)
        V[:, 2] = np.where(z < flat, flat + (z - flat) * .16, z)
    z = V[:, 2]; low = (z < base) & ("clumps" not in spec)
    V[low, 2] = base + (z[low] - base) * .10 + noise3(V[low], 9.0, 8) * .008
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); me.update()
    ob = bpy.data.objects.new(name, me); sc = bpy.context.scene; sc.collection.objects.link(ob)
    m = bpy.data.materials.new("云"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (.86, .86, .86, 1); d.inputs["Roughness"].default_value = 1
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(d.outputs[0], o.inputs["Surface"]); me.materials.append(m)
    w, h = spec["size"]; asp = w / h
    # 三盏灯：红=左 绿=右 蓝=上，都略朝向镜头一侧。角度放大，影子边不会太硬
    from mathutils import Vector
    for col, to in (((1, 0, 0), (-.80, -.50, .33)), ((0, 1, 0), (.80, -.50, .33)), ((0, 0, 1), (.0, -.42, .91))):
        l = bpy.data.lights.new("灯", "SUN"); l.color = col; l.energy = math.pi; l.angle = math.radians(26)
        lo = bpy.data.objects.new("灯", l); lo.rotation_euler = Vector(to).to_track_quat("Z", "Y").to_euler(); sc.collection.objects.link(lo)
    c = bpy.data.cameras.new("机"); c.type = "ORTHO"; c.ortho_scale = max(asp, 1); co = bpy.data.objects.new("机", c); co.location = (0, -6, .5); co.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(co); sc.camera = co
    sc.world = bpy.data.worlds.new("空"); sc.world.use_nodes = True
    for n in sc.world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Color"].default_value = (.10, .10, .10, 1)
    r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = int(w * scale), int(h * scale), 100; r.film_transparent = True
    cy = sc.cycles; cy.samples = 40; cy.use_denoising = True; cy.max_bounces = 4; cy.diffuse_bounces = 4
    try:
        cy.denoiser = "OPENIMAGEDENOISE"
        p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
        for dv in p.devices:
            dv.use = dv.type == "METAL"
        cy.device = "GPU"
    except Exception as e:      # 没有可用显卡就用处理器，慢一点，结果一样
        print("改用 CPU：", e); cy.device = "CPU"
    sc.view_settings.view_transform = "Raw"; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGBA"; r.image_settings.color_depth = "32"
    r.filepath = os.path.join(cache, name + ".exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath); a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1]
    np.save(os.path.join(cache, name + ".npy"), a); bpy.data.images.remove(im)
    print(f"[云体] {name} 面 {len(F)} 用时 {time.time() - t0:.1f}s 受光均值 {a[a[..., 3] > .9][:, :3].mean(0).round(3)}")


# ================================================================ 小工具
def blur(a, s):
    """高斯模糊（只用于取色和求方向，不会出现在成品里）。"""
    if s <= 0:
        return a
    r = int(s * 3 + 1); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
    if s > 6:   # 大半径走频域
        h, w = a.shape[:2]; pad = ((r, r), (r, r)) + ((0, 0),) * (a.ndim - 2); b = np.pad(a, pad, mode="edge")
        fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]; g = np.exp(-2 * np.pi ** 2 * s * s * (fy ** 2 + fx ** 2))
        g = g if a.ndim == 2 else g[..., None]
        return np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * g, s=b.shape[:2], axes=(0, 1))[r:r + h, r:r + w].astype(np.float32)
    for ax in (0, 1):
        b = np.pad(a, [(r, r) if i == ax else (0, 0) for i in range(a.ndim)], mode="edge"); o = np.zeros_like(a, np.float32); n = a.shape[ax]
        for i, v in enumerate(k):
            o += v * (b[i:i + n] if ax == 0 else b[:, i:i + n])
        a = o
    return a


def distance(mask, rng=RANGE):
    """有向距离（像素），内正外负，超出 ±rng 截断。"""
    n = int(rng) + 1

    def to(m):      # 到 m 为真的最近距离
        g = np.where(m, 0., 1e6).astype(np.float32)
        for ax in (0, 1):
            b = np.pad(g, [(n, n) if i == ax else (0, 0) for i in range(2)], constant_values=1e6); o = np.full_like(g, 1e6); s = g.shape[ax]
            for k in range(-n, n + 1):
                o = np.minimum(o, (b[n + k:n + k + s] if ax == 0 else b[:, n + k:n + k + s]) + k * k)
            g = o
        return np.sqrt(g)
    return np.clip(np.where(mask, to(~mask) - .5, .5 - to(mask)), -rng, rng)


# ================================================================ 2) 逐笔重画
def brush(L, W, ang, rng, curl=.22):
    """一笔：两头收、边缘毛、带鬃毛条纹。返回 (覆盖 bool, 条纹 -1..1)。"""
    r = int(math.ceil(L / 2 + W / 2 + 2)); y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32); c, s = math.cos(ang), math.sin(ang)
    bend = rng.normal() * curl / max(L, 1)
    u, v = x * c + y * s, -x * s + y * c; v = v + bend * u * u; t = u / (L / 2)
    seed = rng.random(8) * 6.28; k = v / W * 9
    comb = np.sin(k * 1.9 + seed[0]) * .5 + np.sin(k * 3.7 + seed[1]) * .3 + np.sin(k * .8 + seed[2] + u / L * 2) * .4
    half = W / 2 * np.sqrt(np.clip(1 - np.abs(t) ** 2.6, 0, 1)) * (1 - .18 * np.clip(t, 0, 1)) + (np.sin(u * .55 + seed[3]) * .035 + np.sin(u * .21 + seed[4]) * .06) * W * min(1, curl / .22) ** 2     # 细长笔不要这个毛边，会变成一串珠子
    end = 1 - .10 * comb
    return (np.abs(v) < half) & (np.abs(t) < end), comb


class Kit:
    """各种大小、各个朝向的笔先做好一套，铺的时候直接盖。"""
    DIRS = 24

    def __init__(self, sizes, seed, per=5):
        rng = np.random.default_rng(seed)
        self.b = [[[brush(L, W, math.pi * d / self.DIRS, rng) for _ in range(per)] for d in range(self.DIRS)] for L, W in sizes]
        self.per = per

    def get(self, i, ang, k):
        return self.b[i][int(round(ang / math.pi * self.DIRS)) % self.DIRS][k % self.per]


def stamp(own, tex, cover, xs, ys, angs, ids, kit, si, rng, allow=None):
    H, W = own.shape
    for x, y, a, i, k in zip(xs, ys, angs, ids, rng.integers(0, 1 << 20, len(xs))):
        m, c = kit.get(si, a, int(k)); r = m.shape[0] // 2
        x0, y0, x1, y1 = x - r, y - r, x + r + 1, y + r + 1; cx0, cy0, cx1, cy1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if cx0 >= cx1 or cy0 >= cy1:
            continue
        mm = m[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]; cc = c[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]; sl = (slice(cy0, cy1), slice(cx0, cx1))
        if allow is not None:
            mm = mm & allow[sl]
        own[sl][mm] = i; tex[sl][mm] = cc[mm]; cover[sl] |= mm


def paint(name, spec, cache):
    t0 = time.time(); src = np.load(os.path.join(cache, name + ".npy")); H, W = src.shape[:2]; u = W / 2048 * (1 if spec["size"][0] == 2048 else 1.45)
    rng = np.random.default_rng(spec["seed"] + 7)
    A = src[..., 3]; mask = A > .5; C = src[..., :3] / np.maximum(A, 1e-3)[..., None] * mask[..., None]
    fill = lambda s: blur(C.astype(np.float32), s) / (blur(mask.astype(np.float32), s) + 1e-4)[..., None]     # 轮廓外不掺黑
    big = np.maximum(fill(46 * u), 1e-3); C = np.where(mask[..., None], C * (big / big[mask].mean(0)) ** .75, 0)      # 归整大明暗：先是几块大的亮和暗，再有团块
    C0, C1, C2 = np.where(mask[..., None], C, fill(5 * u)), fill(4 * u), fill(11 * u)
    sd = distance(mask, 40)
    # 笔的方向：沿着明暗的等值线走（绕着团块转），靠近轮廓时沿轮廓走
    lum = fill(3.2 * u).mean(-1) * mask; gy, gx = np.gradient(blur(lum, 2 * u)); Jxx, Jyy, Jxy = (blur(q, 9 * u) for q in (gx * gx, gy * gy, gx * gy))
    ang = np.nan_to_num(.5 * np.arctan2(2 * Jxy, Jxx - Jyy) + math.pi / 2) % math.pi
    detail = blur(np.abs(C0 - C2).mean(-1), 6 * u); detail /= np.percentile(detail[mask], 90)
    own = np.full((H, W), -1, np.int32); tex = np.zeros((H, W), np.float32); cover = np.zeros((H, W), bool); val, at = [], []
    sizes = [(150, 44), (92, 28), (54, 17), (30, 10.5), (17, 7), (170, 19)]; sizes = [(max(4, a * u), max(3, b * u)) for a, b in sizes]; kit = Kit(sizes, spec["seed"])
    ys, xs = np.nonzero(mask); base_y = ys.max(); ch = base_y - ys.min(); n0 = 0

    def lay(si, count, src_c, where, jitter, spill):
        nonlocal n0
        p = where[ys, xs]; p = p / p.sum(); k = rng.choice(len(xs), count, p=p); x, y = xs[k], ys[k]
        a = ang[y, x] + rng.normal(size=count) * jitter
        flat = np.clip((y - (base_y - .10 * H)) / (.10 * H), 0, 1); a = np.where(rng.random(count) < flat * .8, rng.normal(size=count) * .10, a)       # 云底的笔是平的
        c = src_c[y, x] + rng.normal(size=(count, 1)) * .022
        # 先铺暗的后铺亮的有个好处：亮面的笔压在暗面上，团块前后分明
        o = np.argsort(c.mean(1) + rng.normal(size=count) * .16); val.append(c[o]); at.append((y * W + x)[o]); ids = np.arange(n0, n0 + count); n0 += count
        stamp(own, tex, cover, x[o], y[o], a[o] % math.pi, ids, kit, si, rng, allow=None if spill else mask_in)
    area = mask.sum(); per = lambda si, d: int(area / (sizes[si][0] * sizes[si][1] * .7) * d)
    mask_in = sd > -1
    lay(0, per(0, 2.2), C2, np.where(sd > sizes[0][1] * .45, 1., 0.) + 1e-9, .25, False)
    lay(1, per(1, 1.9), C2, np.where(sd > sizes[1][1] * .40, .35 + np.clip(detail, 0, 1.5), 0.) + 1e-9, .30, False)
    lay(2, per(2, 1.6), C1, np.where(sd > 5 * u, .12 + np.clip(detail, 0, 2) ** 1.4, 0.) + 1e-9, .35, False)
    lay(3, per(3, .8), C1, np.where(sd > 1, .02 + np.clip(detail - .5, 0, 2.5) ** 1.8 + 1.2 * (sd < 9 * u), 0.) + 1e-9, .40, True)
    lay(4, per(4, .35), C0, np.where(sd > 0, .004 + np.clip(detail - 1.0, 0, 2.5) ** 2 * .6 + 1.6 * (sd < 5 * u), 0.) + 1e-9, .55, True)
    # 云底：不是一刀切平，而是一层长长的横笔，断断续续拖出去。横笔的覆盖单独记，免得被下面咬边时一起咬掉
    body = cover.copy(); cover[:] = False
    near = fill(14 * u); yy = np.arange(H)[:, None]; xx = np.arange(W)[None]
    k = rng.choice(len(xs), 260, p=(lambda q: q / q.sum())((ys > base_y - .06 * ch) * (np.abs(xs - W / 2) < W / 2 - 105 * u) + 1e-12)); x, y = xs[k], ys[k] + (rng.normal(size=len(k)) * .013 * ch).astype(int)
    y = np.minimum(y, H - 12); val.append(near[np.minimum(y, base_y - 2), x] * .97); at.append(np.minimum(y, base_y - 2) * W + x); ids = np.arange(n0, n0 + len(k)); n0 += len(k)
    if spec.get("foot", 1):
        stamp(own, tex, cover, x, y, (rng.normal(size=len(k)) * .035) % math.pi, ids, kit, 5, rng)
    line = cover.copy(); cover |= body; gap = base_y - ch * (.030 + .020 * np.sin(xx / (83 * u) + spec['seed']) + .012 * np.sin(xx / (31 * u)))
    gap = gap if spec.get("foot", 1) else np.full((1, W), H)      # 底边先咬掉一条高低不齐的，再由横笔接上
    # 云底整片落在自己的影子里：越往下越暗，交界是横向起伏的
    foot = np.clip((yy - (base_y - ch * (.21 + .045 * np.sin(xx / (170 * u) + spec['seed'] * 2) + .02 * np.sin(xx / (59 * u))))) / (.17 * ch), 0, 1); foot = (foot * foot * (3 - 2 * foot)).astype(np.float32)
    V = np.concatenate(val); keep = (sd > 2.5 * u) & (yy < gap); cover = (cover & ((yy < gap) | line)) | keep; got = own >= 0
    col = np.where(got[..., None], V[np.maximum(own, 0)] * .74 + np.where(mask[..., None], C1, near) * .26, C1) + tex[..., None] * .016
    col = np.where(cover[..., None], col, near)
    cen = np.concatenate(at); fk = np.where(got, foot.ravel()[cen[np.maximum(own, 0)]], foot)      # 也按“一笔一个值”取
    col = col * (1 - spec.get("foot", .62) * fk[..., None])
    save(name, col, cover, cache); print(f"[重画] {name} {n0} 笔 用时 {time.time() - t0:.1f}s")


def save(name, col, cover, cache):
    d = blur(distance(cover).astype(np.float32), .7)
    # 亮度开方存，暗部多留级数
    q = np.sqrt(np.clip(col, 0, 1.3) / 1.3); out = np.concatenate([q, (d / RANGE * .5 + .5)[..., None]], -1); m = 4
    out[:m, :, 3] = out[-m:, :, 3] = 0; out[:, :m, 3] = out[:, -m:, 3] = 0
    np.save(os.path.join(cache, name + "_p.npy"), np.clip(out * 255 + .5, 0, 255).astype(np.uint8))


# ================================================================ 薄云：直接用长笔触画
def wisp(name, spec, cache, scale):
    """每一笔都带鬃毛空隙、半透明地叠上去：叠得多的地方实，梢头透出天色。R=B=受光，G=浓度。"""
    t0 = time.time(); W, H = (int(v * scale) * 2 for v in spec["size"]); rng = np.random.default_rng(spec["seed"]); u = H / 512      # 两倍大小画完再缩小，细笔不起锯齿
    thin = np.ones((H, W), np.float32); light = np.full((H, W), .8, np.float32); n = 0
    kind = spec["kind"]

    def dab(x, y, ln, wd, a, al, comb, tone):
        nonlocal n
        m, c = brush(max(ln, 6), max(wd, 2.2), a, rng, .05); r = m.shape[0] // 2; x, y = int(x), int(y)
        if x - r < 6 or y - r < 6 or x + r + 7 > W or y + r + 7 > H:
            return
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; s = (xx * math.cos(a) + yy * math.sin(a)) / (ln / 2)
        q = np.clip(al + c * comb, 0, .92) * np.clip((1.05 - s) * 1.6, 0, 1) * m; sl = (slice(y - r, y + r + 1), slice(x - r, x + r + 1))
        thin[sl] *= 1 - q; light[sl] = np.where(m, np.clip(tone, .4, 1.1), light[sl]); n += 1
    if kind == "mackerel":      # 鱼鳞絮：一排排短絮，中间密两头散，每一粒上缘亮
        for g in range(9):
            y0 = H * (.16 + .075 * g + rng.normal() * .012); x0, x1 = W * rng.uniform(.05, .30), W * rng.uniform(.62, .95); tilt = -.05 + rng.normal() * .015; x = x0
            while x < x1:
                t = (x - x0) / (x1 - x0); f = math.sin(math.pi * t) ** .7; size = rng.uniform(.5, 1.25) * (.45 + .75 * f); y = y0 + tilt * (x - x0) + rng.normal() * 7 * u
                if rng.random() < .35 + .6 * f:
                    for k in range(rng.integers(3, 8)):
                        dab(x + rng.normal() * 30 * u * size, y + rng.normal() * 8 * u * size, rng.uniform(44, 110) * u * size, rng.uniform(9, 22) * u * size, -.10 + rng.normal() * .16, rng.uniform(.18, .55), .18, .92 + rng.normal() * .08)
                    dab(x, y + 9 * u * size, rng.uniform(60, 120) * u * size, 10 * u * size, -.06, .25, .2, .62)
                x += rng.uniform(46, 92) * u
    else:                       # 羽状与薄纱：每束一条主脊，先铺宽而淡的底，再让细笔从主脊向后掠开，越往尾巴越疏越淡
        veil = kind == "veil"
        for g in range(8 if veil else 11):
            L = rng.uniform(.30, .62 if veil else .52) * W; x0 = rng.uniform(.04, .96 - L / W) * W; y0 = rng.uniform(.24, .76) * H if veil else rng.uniform(.24, .80) * H
            lean = rng.normal() * .03 if veil else rng.uniform(-.20, -.07); curl = rng.uniform(-.10, .10) * H; fan = rng.uniform(16, 40) * u * (1.2 if veil else 1)
            for i in range(int((30 if veil else 62) * rng.uniform(.6, 1.3))):
                wide = veil or i < 22; t = rng.beta(1.3, 1.9); off = rng.normal() * fan * (.35 + 1.1 * t) * (.8 if wide else 1); a = math.atan2(lean * L + 2 * curl * t, L) + off / (fan + 1) * .05 + rng.normal() * .03
                dab(x0 + t * L, y0 + lean * t * L + curl * t * t + off, rng.uniform(150, 430) * u * (1 - .35 * t), (rng.uniform(9, 36) if wide else rng.uniform(2.4, 8)) * u, a, (rng.uniform(.10, .28) if wide else rng.uniform(.14, .42)) * (1 - .45 * t), .10 if wide else .26, .88 + rng.normal() * .10 - off / (fan * 3) * .25)
    half = lambda a: a.reshape(H // 2, 2, W // 2, 2).mean((1, 3)); dens, light = half(1 - thin), half(light); cover = dens > .05
    save(name, np.stack([light, dens, light], -1), cover, cache); print(f"[薄云] {name} {n} 笔 用时 {time.time() - t0:.1f}s")


# ================================================================ 3) 图集
def write_png(path, a, lossless=False):
    import OpenImageIO as oiio
    s = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], "uint8")
    if path.endswith(".webp"):
        s.attribute("compression", "lossless" if lossless else "webp:90"); s.attribute("oiio:UnassociatedAlpha", 1)
    o = oiio.ImageOutput.create(path); assert o and o.open(path, s), oiio.geterror(); o.write_image(a); o.close()


def islands(mask, step):
    """互不相连的几块各自的外框（像素，左上右下），从大到小；太小的不要。"""
    g = mask[::step, ::step] | mask[step // 2::step, step // 2::step][:mask.shape[0] // step, :mask.shape[1] // step]; seen = np.zeros_like(g); out = []
    for y, x in zip(*np.nonzero(g)):
        if seen[y, x]:
            continue
        todo, cells = [(y, x)], []; seen[y, x] = True
        while todo:
            b, a = todo.pop(); cells.append((b, a))
            for v, u in ((b + 1, a), (b - 1, a), (b, a + 1), (b, a - 1)):
                if 0 <= v < g.shape[0] and 0 <= u < g.shape[1] and g[v, u] and not seen[v, u]:
                    seen[v, u] = True; todo.append((v, u))
        c = np.array(cells)
        if len(c) > 12:
            own = np.zeros(mask.shape, bool)
            for v, u in cells:
                own[v * step:(v + 1) * step, u * step:(u + 1) * step] = True
            yy, xx = np.nonzero(own & mask); out.append((len(c), (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1)))
    return [r for _, r in sorted(out, reverse=True)]


def atlas(cache, scale):
    n = int(ATLAS * scale); im = np.zeros((n, n, 4), np.uint8); rect = {}
    for k, (x, y) in PLACE.items():
        f = os.path.join(cache, k + "_p.npy")
        if not os.path.exists(f):
            print("缺", k); continue
        a = np.load(f)
        if k in WISPS:      # 薄云的浓度在颜色通道里，整块都要留着：边界上突然清零会在压缩后振出一圈虚线
            a[..., 3] = np.maximum(a[..., 3], 1)
        x, y = int(x * scale), int(y * scale); im[y:y + a.shape[0], x:x + a.shape[1]] = a; s = a[..., 3] > 127; yy, xx = np.nonzero(s)
        w, h = (CLOUDS.get(k) or WISPS[k])["size"]
        if "clumps" in CLOUDS.get(k, {}):       # 碎云每一朵也能单独拿来用，免得四朵一组的图案到处重复
            for j, (x0, y0, x1, y1) in enumerate(islands(s, 16)):
                x0, y0, x1, y1 = max(x0 - 10, 0), max(y0 - 10, 0), min(x1 + 10, a.shape[1]), min(y1 + 10, a.shape[0]); q = s[y0:y1, x0:x1]; qy, qx = np.nonzero(q); qh, qw = q.shape
                rect[f"{k}.{j}"] = dict(uv=[(x + x0) / n, 1 - (y + y1) / n, qw / n, qh / n], size=[qw, qh], kind="puff", box=[round(float(v), 4) for v in (qx.min() / qw, 1 - qy.max() / qh, qx.max() / qw, 1 - qy.min() / qh)])
        # 贴图坐标（v 朝上）、像素宽高、云身实际占的范围（落脚高度、左右边）
        rect[k] = dict(uv=[PLACE[k][0] / ATLAS, 1 - (PLACE[k][1] + h) / ATLAS, w / ATLAS, h / ATLAS], size=[w, h], kind=(WISPS.get(k) or {}).get("kind", "cumulus"),
                       box=[round(float(v), 4) for v in (xx.min() / a.shape[1], 1 - yy.max() / a.shape[0], xx.max() / a.shape[1], 1 - yy.min() / a.shape[0])])
    im[im[..., 3] == 0] = 0
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, "CLOUD_atlas.webp"); write_png(p, im)
    json.dump(dict(note="由 scripts/m4_clouds.py 生成，不要手改", size=ATLAS, range=RANGE, gain=1.3, rects=rect), open(os.path.join(OUT, "CLOUD_atlas.json"), "w"), ensure_ascii=False, indent=1)
    print("图集", p, round(os.path.getsize(p) / 1e6, 2), "MB")


def strokes(scale):
    """天空底的笔触：可平铺。R 宽笔的深浅，G 稀疏的干笔细纹，B 团状起伏（银河、光圈的破边用）。都以 .5 或 0 为“没有”。
    三个通道互不相干，必须无损存：有损格式会把 R 的笔纹串进 B。"""
    n = int(1024 * scale) * 2; rng = np.random.default_rng(77); k = n / 1024
    tone, dry = np.full((n, n), .5, np.float32), np.zeros((n, n), np.float32)

    def put(L, W, a, fn, x, y):
        m, c = brush(L, W, a, rng, .06); r = m.shape[0] // 2; iy, ix = (np.arange(y - r, y + r + 1) % n), (np.arange(x - r, x + r + 1) % n); ix = np.ix_(iy, ix); fn(ix, m, c)
    for _ in range(620):        # 宽笔：斜着扫，深浅差很小，层层盖
        v = .5 + rng.normal() * .17

        def f(ix, m, c, v=v):
            tone[ix] = np.where(m, tone[ix] * .35 + (v + c * .05) * .65, tone[ix])
        put(rng.uniform(260, 520) * k, rng.uniform(26, 74) * k, -.40 + rng.normal() * .10, f, *rng.integers(0, n, 2))
    for _ in range(46):         # 干笔：几根一撮，毛多墨少
        x, y = rng.integers(0, n, 2); a = -.40 + rng.normal() * .08
        for _ in range(rng.integers(2, 7)):
            def f(ix, m, c, q=rng.uniform(.3, 1)):
                dry[ix] = np.maximum(dry[ix], np.where(m, np.clip(c * 1.1 - .05, 0, 1) * q, 0))
            put(rng.uniform(120, 420) * k, rng.uniform(5, 16) * k, a + rng.normal() * .03, f, x + int(rng.normal() * 34 * k), y + int(rng.normal() * 34 * k))
    yy, xx = np.mgrid[0:n, 0:n] / n * 2 * math.pi; lump = np.zeros((n, n))
    for f, am in ((2, 1), (3, .8), (5, .6), (8, .42), (13, .3), (21, .2), (34, .13)):
        for _ in range(3):
            i, j = rng.integers(-f, f + 1, 2); lump += am * np.sin(xx * i + yy * j + rng.random() * 6.28 + np.sin(xx * j - yy * i + rng.random() * 6.28) * .7)
    lump = (lump - lump.mean()) / lump.std() * .2 + .5
    a = np.stack([tone, dry, lump], -1).reshape(n // 2, 2, n // 2, 2, 3).mean((1, 3)); p = os.path.join(OUT, "CLOUD_stroke.webp"); write_png(p, np.clip(a * 255 + .5, 0, 255).astype(np.uint8), True); print("天空笔触", round(os.path.getsize(p) / 1e6, 2), "MB")


# ================================================================ 离线看明暗（和网页端同一个算法，调形体时不用开浏览器）
def shade(p, sun, thin=False):
    q = p.astype(np.float32) / 255; c = (q[..., :3] ** 2) * 1.3; a = np.clip((q[..., 3] - .5) * 2 * RANGE + .5, 0, 1)[..., None]
    x, y, z = np.array(sun) / np.linalg.norm(sun); L, R, T = c[..., 0], c[..., 1], c[..., 2]; F = (L + R + T) / 3 * 1.12
    l = L * max(-x, 0) ** 2 + R * max(x, 0) ** 2 + T * y * y + F * max(z, 0) ** 2 + F * .35 * max(-z, 0) ** 2
    if thin:
        a = a * np.clip(R, 0, 1)[..., None]; l = L * .75
    lin = lambda h: np.array([((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)])
    lit, mid, dark, sky = lin("#FFFCF2"), lin("#DCE8EF"), lin("#9DB8CF"), lin("#1583BF"); ss = lambda a0, b0, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a0) / (b0 - a0), 0, 1))[..., None]
    col = dark + (mid - dark) * ss(.12, .36, l); col = col + (lit - col) * ss(.40, .62, l)
    o = sky * (1 - a) + col * a; return np.clip(np.where(o < .0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - .055) * 255, 0, 255).astype(np.uint8)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]; opt = {argv[i][2:]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    steps = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or not argv[i - 1].startswith("--"))] or ["all"]
    cache = opt.get("cache") or os.path.join(tempfile.gettempdir(), "wb_clouds"); os.makedirs(cache, exist_ok=True); scale = float(opt.get("scale", 1)); only = opt.get("only", "").split(",") if opt.get("only") else None
    pick = lambda d: [(k, v) for k, v in d.items() if not only or k in only]; do = lambda s: s in steps or "all" in steps
    if do("render"):
        for k, v in pick(CLOUDS):
            render(k, v, cache, scale)
    if do("paint"):
        for k, v in pick(CLOUDS):
            paint(k, v, cache)
        for k, v in pick(WISPS):
            wisp(k, v, cache, scale)
    if do("atlas"):
        atlas(cache, scale)
    if do("strokes"):
        strokes(1)
    if "preview" in steps:
        for k, v in pick({**CLOUDS, **WISPS}):
            for tag, sun in (("L", (-.72, .55, .42)), ("F", (.15, .6, .78)), ("B", (.3, .5, -.8))):
                if tag in opt.get("sun", "L"):
                    write_png(os.path.join(opt.get("out", cache), f"sky_{k}_{tag}.jpg"), shade(np.load(os.path.join(cache, k + "_p.npy")), sun, k in WISPS))


main()
