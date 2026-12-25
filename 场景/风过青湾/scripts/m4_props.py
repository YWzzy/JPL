"""《风过青湾》M4 村落小件与可互动道具 → 资产包 props。

    Blender -b --factory-startup --python-exit-code 1 --python m4_props.py              # 全部重建并导出
    Blender ... --python m4_props.py -- WELL,LAMP                                        # 只建名字以此开头的件（试看用，会覆盖 props 包）

每件都建在原点（彼此重叠），摆放由 网页预览/public/roam/props.json 决定，props.js 负责落地、实例化和互动。
附属物按名字归到主件：COL_<件>_n 碰撞盒、WALK_<件>_n 可站面、MARK_<类别>_<件> 标记。
会动的件原点就是转轴：DOOR_gate、BUCKET、WELL_DRUM、WELL_ROPE、BELL、VANE、PINHEAD_*、SIGN_BOARD_*、DOOR_mail、BOAT。
附属件写属性 of=主件名，props.js 据此跟着主件一起摆；另有 spin / vane / lit / cloth / board / float 等属性，含义见 props.js 开头。
布料 CLOTH 的随风鼓动写在 props.js 里（挂绳的抛物线由属性 half / z / sag 给出），这里只做静止时的褶子。
"""
import importlib.util
import json
import math
import os
import sys
import zlib

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, X = K.load("m4_textures"), K.load("m4_export")
import bpy                      # noqa: E402
import numpy as np              # noqa: E402

TAU, unit, sin, cos = 2 * math.pi, K.unit, math.sin, math.cos
ONLY = tuple(sys.argv[sys.argv.index("--") + 1].split(",")) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else ()
K.stage(floor=None)
COLL = K.ensure_coll("AST_Props")
LINE_HALF, LINE_Z, LINE_SAG = 4.3, 2.06, 0.20        # 晾衣绳：半长、最低点高度、两端比中间高多少


# ============================================================================ 贴图
def _pixels(im):
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


FAB = 768                       # 布料图集：3 × 2 格，每格 1 m
FAB_AT = dict(linen=(0, 0), blue=(1, 0), stripe=(2, 0), sprig=(0, 1), red=(1, 1), canvas=(2, 1))


def _grid(n, off=0.0):
    """一米里 n 条线：每条线上摆 4 笔首尾相叠的点位 → (n*4, 2)，第一列沿线方向。"""
    a, b = np.meshgrid((np.arange(4) + 0.5) / 4, (np.arange(n) + 0.5 + off) / n)
    return np.stack([a.ravel(), b.ravel()], 1)


def _gingham(name, base, light, dark, n, seed):
    p = K.Painter(name, FAB, 1.0, base, seed=seed)
    p.strokes(40, (0.4, 0.8), (0.2, 0.4), [base], brush="wash", alpha=0.6, brk=(0.2, 0.8), jit=0.02)
    xy, w = _grid(n), 0.52 / n
    p.strokes(0, (0.30, 0.34), (w * 0.9, w * 1.05), light, ang=(0, 0.012), brush="flat", xy=xy, grain=0.10, jit=0.03, brk=(0.35, 0.65))
    p.strokes(0, (0.30, 0.34), (w * 0.9, w * 1.05), light, ang=(math.pi / 2, 0.012), brush="flat", xy=xy[:, ::-1], grain=0.10, jit=0.03, brk=(0.35, 0.65))
    g = (np.arange(n) + 0.5) / n
    q = np.stack(np.meshgrid(g, g), -1).reshape(-1, 2)
    p.strokes(0, (w * 1.02, w * 1.12), (w * 0.95, w * 1.08), dark, ang=(0, 0.05), brush="flat", xy=q, grain=0.12, jit=0.05, brk=(0.35, 0.65))
    p.strokes(260, (0.05, 0.16), (0.003, 0.006), [base], ang=(0, 0.02), brush="line", brk=(0.6, 0.9))
    return p.render(save=False)


def fabric_atlas():
    """布料图集：粗白布、蓝格布、赭条布、碎花布、红格布，外加画架上的一幅小画（原创，画的是双峰和花坡）。"""
    out = {}
    p = K.Painter("F_linen", FAB, 1.0, "#F5F0E4", seed=1)
    p.strokes(60, (0.3, 0.8), (0.15, 0.4), ["#FAF6EC", "#F2EDE1", "#F5F0E5", "#F1EEE6"], ang=(1.4, 0.4), brush="wash", alpha=0.8, brk=(0.30, 0.74))
    p.strokes(150, (0.15, 0.5), (0.03, 0.09), ["#F9F5EB", "#F2EDE2", "#F5F1E7"], ang=(1.5, 0.12), brush="dry", grain=0.02, jit=0.006, brk=(0.36, 0.66))
    p.strokes(14, (0.10, 0.4), (0.004, 0.007), ["#E8E1D2", "#EAE4D8"], ang=(1.5, 0.1), brush="line", brk=(0.35, 0.5))
    out["linen"] = p.render(save=False)
    out["blue"] = _gingham("F_blue", "#EFEBDF", ["#A9C6D8", "#A2C0D4"], ["#5F93B8", "#588BB1"], 9, 2)
    out["red"] = _gingham("F_red", "#F2E9DA", ["#E3A48F", "#DE9C88"], ["#C2543F", "#BA4C39"], 8, 3)
    p = K.Painter("F_stripe", FAB, 1.0, "#F1E8D4", seed=4)
    p.strokes(40, (0.3, 0.8), (0.15, 0.4), ["#F5EDDC", "#ECE2CC"], ang=(1.5, 0.3), brush="wash", alpha=0.7)
    for w, off, c in ((0.052, 0.0, ["#DDA343", "#D79B3B"]), (0.012, 0.32, ["#7E9A5C", "#86A163"]), (0.012, -0.32, ["#7E9A5C", "#86A163"])):
        p.strokes(0, (0.30, 0.34), (w * 0.9, w * 1.1), c, ang=(math.pi / 2, 0.008), brush="flat", xy=_grid(6, off)[:, ::-1], grain=0.08)
    out["stripe"] = p.render(save=False)
    p = K.Painter("F_sprig", FAB, 1.0, "#E9A98F", seed=5)
    p.strokes(70, (0.3, 0.8), (0.15, 0.4), ["#EDB39A", "#E5A288", "#E9AB92"], ang=(1.5, 0.4), brush="wash", alpha=0.8)
    r = np.random.default_rng(5)
    g = np.stack(np.meshgrid(np.arange(9), np.arange(9)), -1).reshape(-1, 2).astype(float)
    q = (g + 0.5 + np.stack([0.5 * (g[:, 1] % 2) - 0.25, 0 * g[:, 0]], 1) + r.uniform(-0.1, 0.1, g.shape)) / 9
    for k in range(5):
        a = TAU * k / 5 + r.uniform(0, 1, len(q))
        p.strokes(0, (0.017, 0.022), (0.013, 0.017), ["#FBF3E4", "#F7EBD8"], ang=lambda x, y, a=a: a, brush="dab", xy=q + 0.013 * np.stack([np.cos(a), np.sin(a)], 1))
    p.strokes(0, (0.010, 0.013), (0.009, 0.012), ["#E2A93A"], brush="dab", xy=q)
    p.strokes(0, (0.030, 0.040), (0.010, 0.014), ["#7F9A5B", "#8AA466"], ang=(0.9, 0.5), brush="leaf", xy=q + np.array([0.028, -0.026]))
    out["sprig"] = p.render(save=False)
    p = K.Painter("F_canvas", FAB, 1.0, "#5DB0D8", tile=False, seed=6)          # 画布上的风景：天、云、双峰、草坡、花
    p.strokes(120, (0.25, 0.6), (0.05, 0.12), ["#4FA6D2", "#66B7DC", "#58ACD6"], ang=(0.05, 0.12), brush="dry", mask=lambda x, y: y > 0.45)
    p.strokes(60, (0.2, 0.5), (0.05, 0.10), ["#A9D6E8", "#BEE0EC"], ang=(0.0, 0.1), brush="dry", mask=lambda x, y: (y > 0.42) & (y < 0.62))
    cl = np.concatenate([np.array(c) + r.normal(0, 0.035, (16, 2)) * np.array([1.6, 1]) for c in ((0.2, 0.80), (0.78, 0.74), (0.9, 0.86))])
    p.strokes(0, (0.09, 0.15), (0.07, 0.11), ["#F8F4E8", "#FFFCF2", "#E4ECEF"], ang=(0, 0.6), brush="dab", xy=cl)

    def side(x):
        """在山脊的哪一边：左坡 1（受光），右坡 -1。"""
        return np.where(np.where(x < 0.545, x < 0.38, x < 0.68), 1.0, -1.0)

    def ridge(x, y, top=0.0):
        return np.maximum(0.84 - 1.45 * np.abs(x - 0.38), 0.72 - 1.5 * np.abs(x - 0.68)) - top > y
    p.strokes(900, (0.05, 0.08), (0.04, 0.06), ["#7389A2", "#6B819B"], ang=(0, 1), brush="dab", mask=lambda x, y: ridge(x, y, 0.045) & (y > 0.28))
    for sg, cs in ((1.0, ["#AEB9BE", "#A2B0B8", "#B9C1C2"]), (-1.0, ["#667D98", "#728AA3", "#5F7690"])):
        p.strokes(900, (0.06, 0.13), (0.014, 0.028), cs, ang=lambda x, y, sg=sg: 0.97 * sg + 0.12 * np.sin(x * 60), brush="flat", mask=lambda x, y, sg=sg: ridge(x, y, 0.055) & (y > 0.30) & (side(x) == sg), grain=0.06)
        p.strokes(420, (0.04, 0.08), (0.014, 0.026), ["#FBF9F0", "#F3F4F0"] if sg > 0 else ["#C3D3E0", "#B4C7D8"], ang=lambda x, y, sg=sg: 0.97 * sg + 0 * x, brush="flat",
                  mask=lambda x, y, sg=sg: ridge(x, y, 0.035) & (side(x) == sg) & (y > np.where(x < 0.545, 0.62, 0.55) + 0.035 * np.sin(x * 75)), grain=0.05)
    p.strokes(160, (0.2, 0.4), (0.10, 0.16), ["#6FA836", "#7AB03E"], ang=(0.1, 0.2), brush="flat", mask=lambda x, y: y < 0.34 + 0.05 * np.sin(x * 5))
    p.strokes(600, (0.08, 0.22), (0.02, 0.05), ["#7DB43A", "#6BAC27", "#8CBF48", "#5D9A30"], ang=(0.18, 0.15), brush="leaf", mask=lambda x, y: y < 0.40 + 0.05 * np.sin(x * 5))
    p.strokes(260, (0.05, 0.16), (0.012, 0.03), ["#4B7A34", "#55862F"], ang=(0.18, 0.2), brush="leaf", mask=lambda x, y: y < 0.20)
    p.strokes(120, (0.012, 0.026), (0.010, 0.022), ["#F3B9C6", "#F7D3D9", "#F3E3A0", "#FFFCF2"], brush="dab", mask=lambda x, y: y < 0.30)
    tr = np.array([0.86, 0.44]) + r.normal(0, 0.045, (60, 2))
    p.strokes(0, (0.012, 0.02), (0.16, 0.2), ["#6A4A3A"], brush="flat", xy=np.array([[0.86, 0.33]]))
    p.strokes(0, (0.035, 0.06), (0.028, 0.045), ["#F0AFC0", "#F7CBD4", "#E795AC"], brush="dab", xy=tr)
    out["canvas"] = p.render(save=False)
    res = []
    for i, sfx in enumerate(("_col", "_brk")):
        A = np.ones((FAB * 2, FAB * 3, 4), np.float32)
        for k, (cx, cy) in FAB_AT.items():
            A[cy * FAB:(cy + 1) * FAB, cx * FAB:(cx + 1) * FAB] = _pixels(out[k][i])
        im = bpy.data.images.new("TEX_M4_Props_Fabric" + sfx, FAB * 3, FAB * 2)
        im.colorspace_settings.name = "Non-Color" if i else "sRGB"
        im.pixels.foreach_set(A.ravel())
        im.file_format, im.filepath_raw = "PNG", os.path.join(K.TEXDIR, im.name + ".png")
        im.save()
        im.pack()
        res.append(im)
    return res


def metal_paint():
    """旧金属：一格 0.8 m。大片冷暖灰，横向擦痕，少量锈点；铁、铜、锡由顶点色定。"""
    p = K.Painter("TEX_M4_Props_Metal", 768, 0.8, "#A8A7A2", seed=61)
    t = ["#B4B3AD", "#A8A7A2", "#9C9C99", "#ABA69C"]
    p.strokes(80, (0.2, 0.5), (0.1, 0.25), t, ang=(0, 0.8), brush="wash", alpha=0.9, brk=(0.3, 0.7))
    p.strokes(200, (0.08, 0.30), (0.02, 0.06), t, ang=(0, 0.2), brush="dry", grain=0.05, brk=(0.3, 0.7))
    p.strokes(30, (0.05, 0.14), (0.015, 0.035), ["#A6927E", "#A28F7E"], ang=(1.4, 0.5), brush="leaf", brk=(0.2, 0.4))
    p.strokes(24, (0.06, 0.2), (0.005, 0.010), ["#CDCCC5", "#C8C6BE"], ang=(0, 0.2), brush="leaf", brk=(0.65, 0.8))
    p.strokes(70, (0.008, 0.02), (0.006, 0.014), ["#7F756C", "#8A7A6C"], brush="dab", brk=(0, 0.2))
    return p.render()


def wood_paint():
    """小件用的木板：一格 2 m × 1 m，u 沿纹理。宽长笔铺大面，木筋只留几条；比共用木纹安静，窄板条上不会花。"""
    p = K.Painter("TEX_M4_Props_Wood", (2048, 1024), (2.0, 1.0), "#BDB3A3", seed=33)
    t = ["#C6BCAC", "#BDB3A3", "#B3A898", "#C2B7A2", "#B7B0A5"]
    p.strokes(60, (0.8, 1.6), (0.10, 0.24), t, ang=(0, 0.02), brush="wash", alpha=0.9, brk=(0.25, 0.75))
    p.strokes(360, (0.40, 1.10), (0.030, 0.085), t, ang=(0, 0.012), brush="flat", grain=0.07, brk=(0.25, 0.75))
    p.strokes(300, (0.25, 0.80), (0.012, 0.032), t + ["#CFC6B6", "#ABA090"], ang=(0, 0.015), brush="dry", grain=0.09, brk=(0.2, 0.8))
    p.strokes(70, (0.25, 0.80), (0.005, 0.010), ["#9A8E7E", "#A29686"], ang=(0, 0.015), brush="leaf", brk=(0, 0.25))
    p.strokes(60, (0.20, 0.60), (0.006, 0.014), ["#D8D0C1", "#D3C9B7"], ang=(0, 0.015), brush="leaf", brk=(0.75, 1))
    r = np.random.default_rng(8)
    k = np.stack([r.uniform(0, 2, 5), r.uniform(0, 1, 5)], 1)
    for a, w, c in ((1.0, 1.0, "#A5998A"), (0.55, 0.7, "#8C8071")):
        p.strokes(0, (0.09 * a, 0.12 * a), (0.034 * w, 0.044 * w), [c], ang=(0, 0.05), brush="dab", xy=k, brk=(0.15, 0.4))
    return p.render()


def leaf_paint():
    """叶与花瓣共用的浅中性底：一格 0.5 m，u 沿叶脉方向。颜色全靠顶点色。"""
    p = K.Painter("TEX_M4_Props_Leaf", 768, 0.5, "#D4D3C6", seed=71)
    t = ["#DEDDD0", "#D4D3C6", "#C9C9BC", "#D9D6C4"]
    p.strokes(90, (0.15, 0.4), (0.06, 0.16), t, ang=(0, 0.2), brush="wash", alpha=0.9, brk=(0.2, 0.8))
    p.strokes(520, (0.06, 0.22), (0.012, 0.034), t + ["#C1C2B4"], ang=(0, 0.16), brush="leaf", brk=(0.05, 0.95))
    p.strokes(150, (0.05, 0.16), (0.004, 0.009), ["#ECEADD", "#E8E6D6"], ang=(0, 0.12), brush="leaf", brk=(0.7, 1))
    p.strokes(120, (0.05, 0.18), (0.003, 0.006), ["#A9AC9B", "#B0B2A2"], ang=(0, 0.1), brush="line", brk=(0, 0.25))
    return p.render()


sc, sb = T.stone()
wc, wb = K.tex("TEX_M4_Props_Wood", wood_paint)
hc, hb = T.thatch()
pc, pb = T.plaster()
fc, fb = K.tex("TEX_M4_Props_Fabric", fabric_atlas)
mc, mb = K.tex("TEX_M4_Props_Metal", metal_paint)
lc, lb = K.tex("TEX_M4_Props_Leaf", leaf_paint)
MATS = dict(stone=K.mat_paint("MAT_Props_Stone", sc, sb, 1.6), wood=K.mat_paint("MAT_Props_Wood", wc, wb, (2.0, 1.0)), straw=K.mat_paint("MAT_Props_Straw", hc, hb, 1.6),
            clay=K.mat_paint("MAT_Props_Clay", pc, pb, 1.6), cloth=K.mat_paint("MAT_Props_Cloth", fc, fb, (3.0, 2.0)), metal=K.mat_paint("MAT_Props_Metal", mc, mb, 0.8),
            leaf=K.mat_paint("MAT_Props_Leaf", lc, lb, 0.5), glow=K.mat_paint("MAT_Props_Glow", pc, pb, 1.6))
MEAN = dict(stone=K.mean_hex(sc), wood=K.mean_hex(wc), straw=K.mean_hex(hc), clay=K.mean_hex(pc), metal=K.mean_hex(mc), leaf=K.mean_hex(lc), glow=K.mean_hex(pc), cloth=np.ones(3))


def web(key, **kw):
    m = MATS[key]
    m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **kw})


web("leaf", side="double")
web("cloth", side="double")
web("glow", glow=1, glowColor="#FFC765")


# ============================================================================ 攒件工具
def tint(mat, hexc, rng=None, j=0.0):
    """目标色 → 顶点色倍率；j 是明度抖动，色相只跟着轻轻偏一点。"""
    c = K.tint_of(hexc, MEAN[mat])
    return c if rng is None or not j else c * (1 + rng.normal(0, j)) * (1 + rng.normal(0, j * 0.35, 3))


class Obj(K.Geo):
    """一件道具。put() 按材质名收件，done() 落成物体、烘遮蔽。"""

    def __init__(self, name):
        super().__init__()
        self.name, self.rng, self.keys, self.sw, self.nv, self.ok = name, np.random.default_rng(zlib.crc32(name.encode())), [], [], [], []

    def put(self, piece, mat, col="#FFFFFF", j=0.05, smooth=False, sway=0.0, nrm=None):
        """col：十六进制（整件一色）或 (n,3) 逐顶点倍率；sway：数或逐顶点数组（米）；nrm：逐顶点法线（叶丛按团块受光用）。"""
        if mat not in self.keys:
            self.keys.append(mat)
        n = len(piece.V)
        self.add(piece, tint(mat, col, self.rng, j) if isinstance(col, str) else col, self.keys.index(mat), smooth)
        self.sw.append(np.broadcast_to(np.asarray(sway, float), (n,)))
        self.nv.append(np.zeros((n, 3)) if nrm is None else unit(nrm))
        self.ok.append(np.full(n, 0.45 if mat == "leaf" else 1.0))                  # 叶丛自己挤自己，遮蔽全算会发黑
        return self

    def done(self, origin=(0, 0, 0), occ=True, sharp=42, dist=0.7, strength=1.0, floor=True, props=None):
        """origin：转轴在建模坐标里的位置，物体会放回原处、原点落在转轴上。"""
        o = np.asarray(origin, float)
        ob = self.to_object(self.name, COLL, [MATS[k] for k in self.keys], sharp=sharp)
        me = ob.data
        if occ:
            K.bake_occ(ob, dist=dist, strength=strength, floor=floor)
            at, v = me.attributes["occ"], np.empty(len(me.vertices), np.float32)
            at.data.foreach_get("value", v)
            at.data.foreach_set("value", v * np.concatenate(self.ok).astype(np.float32))
        sw = np.concatenate(self.sw)
        if sw.max() > 0:
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", sw.astype(np.float32))
        nv = np.concatenate(self.nv)
        own = np.linalg.norm(nv, axis=1) > 0.5
        if own.any():
            a, vi = np.empty(len(me.loops) * 3, np.float32), np.empty(len(me.loops), np.int32)
            me.corner_normals.foreach_get("vector", a)
            me.loops.foreach_get("vertex_index", vi)
            a = a.reshape(-1, 3)
            a[own[vi]] = nv[vi][own[vi]]
            me.normals_split_custom_set(a)
        if np.abs(o).sum() > 0:
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            me.vertices.foreach_set("co", (v.reshape(-1, 3) - o).astype(np.float32).ravel())
            ob.location = o
        for k, v in (props or {}).items():
            ob[k] = v
        print("  %-14s %6d 三角" % (self.name, self.tris), flush=True)
        return ob


def box(owner, n, c, h, yaw=0.0):
    """碰撞盒：中心 c，半长 h。"""
    bpy.ops.mesh.primitive_cube_add(size=2)
    b = bpy.context.object
    b.name, b.location, b.scale, b.rotation_euler = "COL_%s_%d" % (owner, n), c, h, (0, 0, yaw)
    _own(b)


def walk(owner, n, quads):
    """可站面：quads = [[4 个点], ...]，点按逆时针（朝上）。"""
    me = bpy.data.meshes.new("WALK_%s_%d" % (owner, n))
    V = [tuple(p) for q in quads for p in q]
    me.from_pydata(V, [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))])
    b = bpy.data.objects.new(me.name, me)
    COLL.objects.link(b)


def mark(kind, owner, p, yaw=0.0, **props):
    b = bpy.data.objects.new("MARK_%s_%s" % (kind, owner), None)
    b.location, b.rotation_euler = p, (0, 0, yaw)
    for k, v in props.items():
        b[k] = v
    COLL.objects.link(b)


def _own(b):
    for u in list(b.users_collection):
        u.objects.unlink(b)
    COLL.objects.link(b)


def curve(pts, n):
    """过点的光滑曲线（Catmull-Rom），取 n+1 个点。"""
    P = np.asarray(pts, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 1 - 1e-9, n + 1)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def beam(o, a, b, w, t, col, up=(0, 0, 1), mat="wood", j=0.06, **kw):
    """从 a 到 b 的木条：宽 w 横放，厚 t 朝 up。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    kw.setdefault("bevel", min(0.012, 0.16 * min(w, t)))
    p = K.plank(o.rng, float(np.linalg.norm(b - a)), w, t, **kw)
    return o.put(p.turn(K.frame(b - a, up)).move(*a), mat, col, j)


def disc(center, axis, r, sides, rng=None, dome=0.0, rough=0.0):
    """圆片（木头断面、桶盖、水面）。"""
    a = np.arange(sides) * TAU / sides
    rr = r * (1 + (0 if rng is None else rng.normal(0, rough, sides)))
    V = np.column_stack([np.full(sides, 0.0), rr * np.cos(a), rr * np.sin(a)])
    V = np.vstack([V, [dome, 0, 0]])
    F = [(i, (i + 1) % sides, sides) for i in range(sides)]
    uv = np.array([V[k][1:] for f in F for k in f])
    return K.Piece(V, F, None, uv + (0 if rng is None else rng.uniform(0, 3, 2))).turn(K.frame(axis, (0.1, 0.2, 1) if abs(unit(axis)[2]) < 0.9 else (1, 0, 0))).move(*center)


def pole(o, pts, radii, col, sides=8, end="#C9A878", mat="wood", rough=0.05, n=None, sway=0.0, caps=(0, 1)):
    """原木、树枝、绳：沿曲线放样，两头露出浅色断面。"""
    P = np.asarray(pts, float) if n is None else curve(pts, n)
    R = np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(np.atleast_1d(radii))), np.atleast_1d(np.asarray(radii, float))) if np.ndim(radii) else np.full(len(P), radii)
    t = K.tube(P, R, sides, o.rng, rough, caps=False)
    j = np.tile(np.array([[0, 1, 1, 0]]) + np.arange(sides)[:, None], (len(P) - 1, 1)).ravel()     # 粗细变化时 v 仍按平均半径算，节与节之间木纹才接得上
    t.uv = np.column_stack([t.uv[:, 0], t.uv[0, 1] + TAU * R.mean() * j / sides])
    o.put(t, mat, col, 0.05, smooth=True, sway=sway)
    for e in caps if end else ():
        q, d = (P[0], P[0] - P[1]) if e == 0 else (P[-1], P[-1] - P[-2])
        o.put(disc(q, d, (R[0] if e == 0 else R[-1]) * 0.99, sides, o.rng, dome=0.006), mat, end, 0.05)
    return o


def rope(o, pts, r=0.012, col="#C7AE7C", sides=5, n=None, sway=0.0):
    P = np.asarray(pts, float) if n is None else curve(pts, n)
    return o.put(K.tube(P, r, sides, o.rng, 0.06), "straw", col, 0.04, smooth=True, sway=sway)


def leaf(L, Wd, bend=0.5, fold=0.25, seg=4, prof=0.7, tip=0.0, rng=None):
    """一片叶 / 花瓣：根在原点，沿 +X 伸出，正面朝 +Z，梢头往下弯 bend 弧度，两边上翘 fold。prof 越小越靠根部宽。"""
    t = np.linspace(0, 1, seg + 1)
    a = bend * t ** 1.3
    d = np.diff(t, prepend=0) * L
    x, z = np.cumsum(np.cos(a) * d), -np.cumsum(np.sin(a) * d)
    w = 0.5 * Wd * np.maximum(np.sin(math.pi * np.clip(t, 0, 1) ** prof), 0) ** 0.8
    w[0], w[-1] = max(w[0], 0.06 * Wd), max(w[-1], tip * 0.5 * Wd, 1e-4)
    if rng is not None:
        w = w * (1 + rng.normal(0, 0.06, seg + 1))
    V = np.concatenate([np.stack([x, s * w, z + (abs(s) * fold) * w], 1) for s in (-1, 0, 1)])
    q = seg + 1
    F = [(r * q + i, r * q + i + 1, (r + 1) * q + i + 1, (r + 1) * q + i) for r in (0, 1) for i in range(seg)]
    uv = np.array([(t[k % q] * L, (k // q - 1) * w[k % q]) for f in F for k in f])
    return K.Piece(V, F, None, uv + (0 if rng is None else rng.uniform(0, 3, 2)))


def aim(piece, pos, d, up=(0, 0, 1)):
    """把局部 +X 转到方向 d、+Z 尽量朝 up，再移到 pos。"""
    return piece.turn(K.frame(d, up)).move(*pos)


def grad(mat, piece, c0, c1, rng, j=0.05, axis=0, p=1.0):
    """沿局部轴从 c0 渐变到 c1 的顶点色（必须在旋转之前取）。"""
    v = piece.V[:, axis]
    k = ((v - v.min()) / max(np.ptp(v), 1e-9))[:, None] ** p
    return (K.tint_of(c0, MEAN[mat]) * (1 - k) + K.tint_of(c1, MEAN[mat]) * k) * (1 + rng.normal(0, j))


GRASS = (("#4F8A2A", "#9BCB45"), ("#55902C", "#8AC03B"), ("#467F2D", "#7BB53A"))


def tuft(o, x, y, z=0.0, r=0.12, h=0.28, n=14, lean=0.6, pal=GRASS):
    """墙根、柱脚的一丛草：宽叶片成束往外弯，把物件和地面接起来。"""
    g = o.rng
    for _ in range(int(n * 1.5)):
        a, q = g.uniform(0, TAU), g.random() ** 0.6
        L = h * g.uniform(0.65, 1.30)
        lf = leaf(L, 0.040 * (L / 0.28) ** 0.5 * g.uniform(0.8, 1.35), g.uniform(0.6, 1.7) * lean, 0.25, 2, 0.6)
        c = pal[g.integers(len(pal))]
        col = grad("leaf", lf, c[0], c[1], g, 0.06)
        up = 1.05 - 0.35 * q
        d = np.array([cos(a) * q * lean * 1.3 + 1e-3, sin(a) * q * lean * 1.3, up])
        sw = 0.05 * (lf.V[:, 0] / max(lf.V[:, 0].max(), 1e-6)) ** 1.5
        aim(lf, (x + r * q * cos(a), y + r * q * sin(a), z - 0.02), d, (cos(a), sin(a), 0.4))
        nr = np.broadcast_to([0.45 * cos(a) - 0.15, 0.45 * sin(a) - 0.15, 1.0], lf.V.shape)
        o.put(lf, "leaf", col, smooth=True, sway=sw, nrm=nr)
    return o


def petal(L, Wd, bend, seg):
    """花瓣：根窄、中段最宽、梢头圆。seg=1 时只有两折（成簇的小花用），否则与叶片同结构更圆。"""
    if seg > 1:
        return leaf(L, Wd, bend, 0.10, seg + 1, 0.95, 0.45)
    t, w = np.array([0, 0.62, 1.0]), 0.5 * Wd * np.array([0.22, 1.0, 0.52])
    z = -np.array([0, 0.10, 0.34]) * bend * L
    V = np.concatenate([np.stack([t * L, q * w, z], 1) for q in (-1, 1)])
    return K.Piece(V, [(0, 1, 4, 3), (1, 2, 5, 4)], None, V[[0, 1, 4, 3, 1, 2, 5, 4]][:, :2])


def flower(o, pos, nrm, r, col, eye="#E2A93A", petals=5, seg=2, cup=0.35, wd=0.95, sway=0.0):
    """一朵花：花瓣一片片长在花心周围。"""
    g, nrm = o.rng, unit(np.asarray(nrm, float))
    M = K.frame(nrm, (0.3, 0.1, 1) if abs(nrm[2]) < 0.9 else (1, 0.2, 0))
    a0 = g.uniform(0, TAU)
    c = tint("leaf", col, g, 0.05)
    for k in range(petals):
        a = a0 + TAU * k / petals + g.normal(0, 0.06)
        d = M[:, 1] * cos(a) + M[:, 2] * sin(a)
        pt = petal(r * g.uniform(0.92, 1.08), r * wd * TAU / petals * 0.92, 0.5, seg)
        cc = np.broadcast_to(c, pt.V.shape) * (0.86 + 0.18 * (pt.V[:, :1] / r))
        aim(pt, np.asarray(pos) + nrm * 0.004, d + nrm * cup, nrm)
        o.put(pt, "leaf", cc, smooth=True, sway=sway, nrm=np.broadcast_to(nrm + 0.35 * d + np.array([0, 0, 0.25]), pt.V.shape))
    o.put(disc(np.asarray(pos) + nrm * 0.006, nrm, r * 0.26, 6, dome=r * 0.14), "leaf", eye, 0.05, smooth=True, sway=sway)
    return o


def posy(o, c, rad, leaves=60, flowers=16, pal=("#F3B9C6",), green=(("#4C8230", "#8FC044"), ("#578E37", "#A3CB55")), lsize=(0.07, 0.13), fsize=(0.035, 0.05), eye="#E2A93A", petals=5, seg=1, sway=0.02, low=-0.15, core=True):
    """一团花叶：叶子贴着椭球往外长，法线按整团取，远看是一块有明暗面的绿，花成小簇点在上面。"""
    g, c, rad = o.rng, np.asarray(c, float), np.asarray(rad, float)
    if core:
        s = K.stone(g, 1.55 * rad[0], 1.55 * rad[1], 1.55 * rad[2], n=2, corner=0.9, rough=0.08, cuts=0).move(*c)
        o.put(s, "leaf", green[0][0], 0.0, smooth=True)
    m = lsize[0] + lsize[1]
    leaves = max(leaves, int(2.2 * TAU * (rad[0] * rad[1] + rad[2] * (rad[0] + rad[1])) / 3 * (1 - low) / (0.31 * m * m / 2)))

    def on(n, lo):
        z = g.uniform(lo, 1, n)
        a = g.uniform(0, TAU, n)
        return np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    for d in on(leaves, low):
        L = g.uniform(*lsize)
        lf = leaf(L, L * 0.62, g.uniform(0.3, 1.0), 0.25, 2 if L > 0.09 else 1, 0.75 if L > 0.09 else 0.9, 0.12)
        p = green[g.integers(len(green))]
        col = grad("leaf", lf, p[0], p[1], g, 0.07) * (0.80 + 0.25 * max(d[2], 0))
        t = unit(np.cross(d, g.normal(0, 1, 3)))
        aim(lf, c + d * rad * g.uniform(0.70, 0.95), d * 0.75 + t * 0.8 + np.array([0, 0, 0.15]), d + np.array([0, 0, 0.3]))
        o.put(lf, "leaf", col, smooth=True, sway=sway, nrm=np.broadcast_to(d + np.array([0, 0, 0.2]), lf.V.shape))
    flowers = int(flowers * 1.7)
    k = max(1, flowers // 5)
    cen = on(k, 0.10)
    for i in range(flowers):
        d = unit(cen[i % k] + g.normal(0, 0.28, 3))
        d[2] = abs(d[2])
        flower(o, c + d * rad * g.uniform(1.0, 1.14) + 0.01, d + np.array([-0.1, -0.15, 0.3]), 1.30 * g.uniform(*fsize), pal[(i % k) % len(pal)], eye, petals, seg, sway=sway)
    return o


def mossy(o, piece, col, amt=0.6, moss="#7F9444", j=0.06, zmin=0.35):
    """石头顶面长青苔：按法线和噪声把顶点色推向苔绿。返回逐顶点倍率。"""
    g, V = o.rng, piece.V
    N = np.zeros_like(V)
    for f in piece.F:
        p = V[list(f)]
        n = np.cross(p[2] - p[0], p[3] - p[1]) if len(f) > 3 else np.cross(p[1] - p[0], p[2] - p[0])
        N[list(f)] += n
    N = unit(N)
    k = np.clip((N[:, 2] - zmin) * 2.2, 0, 1) * np.clip(amt * 1.6 + K.perlin(V[:, 0] * 2.3 + 7.1, V[:, 1] * 2.3 + 3.3, 11) * 1.6, 0, 1)
    a, b = tint("stone", col, g, j), tint("stone", moss, g, 0.08)
    return a * (1 - k[:, None]) + b * k[:, None]


ROCK = ("#C4B08C", "#B7A383", "#CDB993", "#AFA28B", "#BAB3A2", "#C3A77C", "#A9A18E")


def rockcol(rng, x=0.0, z=0.0):
    """相邻石头颜色成片：先按低频噪声选冷暖，再抖一下。"""
    k = float(np.ravel(K.perlin(np.array([x * 0.9 + 3.1]), np.array([z * 1.3 + 1.7]), 5))[0]) * 1.6 + 0.5 + rng.normal(0, 0.22)
    return ROCK[int(np.clip(k, 0, 0.999) * len(ROCK))]


# ============================================================================ 各件道具
ASSETS = []


def asset(fn):
    """登记一件；函数名就是主件名。文件末尾统一建造，命令行给了名单时只建名单里的。"""
    ASSETS.append(fn)
    return fn


def boxpiece(sx, sy, sz):
    """直边方块（墙芯、玻璃芯），中心在原点。"""
    q = np.array([[x, y, z] for z in (-0.5, 0.5) for y in (-0.5, 0.5) for x in (-0.5, 0.5)]) * [sx, sy, sz]
    return K.Piece(q, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]).box_uv()


# ---------------------------------------------------------------------------- 干垒石墙
def wall(name, L=2.4, H=1.02, D=0.48, prof=None, ivy=False, fallen=0):
    """一段干垒墙：乱石层 + 压顶石 + 深色墙芯，往地下多砌 0.4 m。prof(x) 给墙头高度（缺口、塌落用）。"""
    o = Obj(name)
    g, top = o.rng, prof or (lambda x: H)
    for x, z, w, h in K.courses(g, L, H + 0.40, (0.44, 0.225), 0.34):
        x, z = x - L / 2, z - 0.40
        if z > top(x) - 0.02:
            continue
        d = D * g.uniform(0.95, 1.10) * (1.07 - 0.12 * max(z, 0) / H)
        p = K.stone(g, w * 1.17, d, h * 1.18, n=2, corner=0.40, rough=0.05, cuts=2, skew=0.12).move(x, g.normal(0, 0.012), z)
        o.put(p, "stone", mossy(o, p, rockcol(g, x + len(name), z), 0.45 if z < 0.12 or z > top(x) - 0.25 else 0.10), smooth=True)
    x = -L / 2
    while x < L / 2 - 0.05:                                                        # 压顶石：扁、宽，出檐一点，略歪
        w = min(g.uniform(0.34, 0.62), L / 2 - x)
        w = L / 2 - x if L / 2 - x - w < 0.2 else w
        c = x + w / 2
        if top(c) > H - 0.05:
            h = g.uniform(0.11, 0.17)
            p = K.stone(g, w * 1.03, D * g.uniform(1.04, 1.18), h, n=2, corner=0.42, rough=0.06, cuts=2, skew=0.08).turn(g.normal(0, 0.05), g.normal(0, 0.04), g.normal(0, 0.04)).move(c, g.normal(0, 0.015), H + h * 0.42)
            o.put(p, "stone", mossy(o, p, rockcol(g, c + 9, 3), 0.75), smooth=True)
        x += w
    xs = np.linspace(-L / 2, L / 2, 9)
    for a, b in zip(xs[:-1], xs[1:]):
        t = min(top(a), top(b)) - 0.10
        o.put(boxpiece(b - a, D * 0.74, t + 0.4).move((a + b) / 2, 0, (t - 0.4) / 2), "stone", "#6A6250", 0)
    for _ in range(fallen):                                                        # 掉在墙脚的石头
        s = g.uniform(0.16, 0.34)
        q = np.array([g.normal(0, 0.45), -D / 2 - g.uniform(0.12, 0.5)])
        p = K.stone(g, s * 1.3, s, s * 0.8, n=2, corner=0.42, rough=0.06).turn(g.normal(0, 0.3), g.normal(0, 0.3), g.uniform(0, 3)).move(*q, s * 0.25)
        o.put(p, "stone", mossy(o, p, rockcol(g, q[0], 0), 0.6), smooth=True)
    for _ in range(9):
        s = g.choice([-1, 1])
        tuft(o, g.uniform(-L / 2 + 0.1, L / 2 - 0.1), s * (D / 2 + 0.03), 0, 0.09, g.uniform(0.18, 0.36), 7)
    if ivy:
        vine(o, [(-0.75, -D / 2 - 0.02, 0.0), (-0.55, -D / 2 - 0.03, 0.45), (-0.15, -D / 2 - 0.02, 0.85), (0.35, -D / 2 - 0.05, 1.10), (0.8, -D / 2 - 0.04, 0.95)], 70)
        vine(o, [(-0.55, -D / 2 - 0.03, 0.45), (-0.85, -D / 2 - 0.03, 0.8), (-0.95, -0.12, 1.20), (-0.75, 0.2, 1.18)], 40)
    return o.done(dist=0.45)


def vine(o, pts, n, L=(0.09, 0.16), out=(0, -1, 0.35), green=(("#437A2E", "#7FB43E"), ("#4F8A35", "#97C450"))):
    """攀在墙上的藤：一根细茎，叶子两侧交错、朝外。"""
    g, P = o.rng, curve(pts, 40)
    pole(o, P[::3], [0.012, 0.005], "#6B5A3C", 5, None)
    for _ in range(n):
        i = g.integers(0, len(P) - 1)
        s = g.uniform(*L)
        lf = leaf(s, s * 0.85, g.uniform(0.2, 0.9), 0.2, 3, 0.62)
        c = green[g.integers(len(green))]
        d = np.array([g.normal(0, 1), 0.1 * out[1], g.normal(-0.5, 0.7)])
        N = np.array([g.normal(0, 0.25), out[1], out[2]])
        aim(lf, P[i] + g.normal(0, 0.07, 3) * [1, 0.25, 1] + 0.02 * np.array(out), d, N)
        o.put(lf, "leaf", tint("leaf", c[0], g, 0.05) * 0.35 + tint("leaf", c[1], g, 0.08) * 0.65, smooth=True, sway=0.012, nrm=np.broadcast_to(N + [0, 0, 0.2], lf.V.shape))


@asset
def WALL_A():
    wall("WALL_A")


@asset
def WALL_B():
    wall("WALL_B", ivy=True)


@asset
def WALL_LOW():
    wall("WALL_LOW", prof=lambda x: 0.38 + 0.64 * K.smoothstep(0.20, 0.95, abs(x - 0.1)) if abs(x - 0.1) < 0.95 else 1.02, fallen=6)


@asset
def WALL_CORNER():
    """墙垛：转角、断头、门洞两侧都用它，任何角度都接得住。"""
    o, z, k = Obj("WALL_CORNER"), -0.4, 0
    g = o.rng
    while z < 1.12:
        h = g.uniform(0.19, 0.27)
        a, b = (0.40, 0.26) if k % 2 else (0.28, 0.38)
        for sx in (-1, 1):
            for sy in (-1, 1):
                w, d = (a, b) if sx * sy > 0 else (b, a)
                p = K.stone(g, w * 1.06, d * 1.06, h * 1.08, n=2, corner=0.34, rough=0.045, cuts=2).move(sx * (0.33 - w / 2), sy * (0.33 - d / 2), z + h / 2)
                o.put(p, "stone", mossy(o, p, rockcol(g, sx + k, z), 0.15), smooth=True)
        z, k = z + h, k + 1
    o.put(boxpiece(0.54, 0.54, z + 0.35).move(0, 0, (z - 0.45) / 2), "stone", "#6A6250", 0)
    p = K.stone(g, 0.82, 0.80, 0.18, n=3, corner=0.30, rough=0.03, cuts=1, skew=0.03).move(0, 0, z + 0.07)
    o.put(p, "stone", mossy(o, p, "#BDB199", 0.7), smooth=True)
    for a in (0.6, 2.2, 3.9, 5.2):
        tuft(o, 0.36 * cos(a), 0.36 * sin(a), 0, 0.1, g.uniform(0.2, 0.34), 8)
    o.done(dist=0.45)
    box("WALL_CORNER", 1, (0, 0, 0.6), (0.36, 0.36, 0.75))


# ---------------------------------------------------------------------------- 木栅栏与栅门
OLDWOOD = ("#AE906C", "#A08262", "#B99B75", "#A59078")


@asset
def FENCE_POST():
    o = Obj("FENCE_POST")
    g = o.rng
    pole(o, [(0, 0, -0.5), (0.01, 0, 0.4), (-0.015, 0.01, 1.08)], [0.072, 0.066, 0.055], "#8B6F52", 8, rough=0.06, n=5)
    o.put(K.tube([(0, 0, 0.60), (0, 0, 0.70)], 0.071, 8, g, 0.04, caps=False), "straw", "#B79C6A", smooth=True)
    tuft(o, 0.03, -0.05, 0, 0.1, 0.32, 13)
    tuft(o, -0.03, 0.07, 0, 0.1, 0.26, 9)
    o.done()


def rails(name, pickets):
    o = Obj(name)
    g, L = o.rng, 2.2
    for k, z in enumerate((0.36, 0.74)):
        a, b = (-L / 2 - 0.07, 0.05 * (-1) ** k, z + g.normal(0, 0.03)), (L / 2 + 0.07, 0.05 * (-1) ** (k + 1), z + g.normal(0, 0.03))
        beam(o, a, b, 0.045, 0.105, OLDWOOD[k], segs=5, warp=0.012, chip=0.04, taper=0.08 * (1 if k else -1), bevel=0.014)
    if pickets:
        for i in range(9):
            x = -L / 2 + 0.16 + i * (L - 0.32) / 8 + g.normal(0, 0.02)
            h = 0.92 + g.normal(0, 0.05)
            beam(o, (x, -0.075, 0.08), (x + g.normal(0, 0.03), -0.08, h), 0.105 * g.uniform(0.85, 1.15), 0.024, OLDWOOD[g.integers(4)], up=(0, -1, 0), segs=2, warp=0.006, chip=0.035)
    else:
        beam(o, (-0.9, -0.06, 0.20), (0.75, 0.05, 0.86), 0.04, 0.085, OLDWOOD[2], segs=4, warp=0.010, chip=0.03, bevel=0.012)
    for x in (-0.7, 0.1, 0.8):
        tuft(o, x + g.normal(0, 0.1), g.normal(0, 0.06), 0, 0.12, g.uniform(0.24, 0.42), 8)
    o.done()


@asset
def FENCE_A():
    rails("FENCE_A", False)


@asset
def FENCE_B():
    rails("FENCE_B", True)


@asset
def GATE():
    """栅门：两根粗柱 + 一扇横条门（DOOR_gate，铰链在左柱）。净宽 2 m。"""
    o = Obj("GATE")
    g = o.rng
    for s in (-1, 1):
        pole(o, [(s * 1.12, 0, -0.6), (s * 1.10, 0, 0.6), (s * 1.12, 0.01, 1.42)], [0.115, 0.105, 0.095], "#7F654A", 9, rough=0.05, n=6)
        o.put(K.stone(g, 0.30, 0.30, 0.10, n=2, corner=0.6, cuts=1).move(s * 1.12, 0.01, 1.46), "stone", "#B3A689", smooth=True)
        for a in (0.4, 2.4, 4.4):
            q = K.stone(g, 0.24, 0.20, 0.18, n=2, corner=0.42).turn(0, 0, a).move(s * 1.12 + 0.17 * cos(a), 0.17 * sin(a), 0.02)
            o.put(q, "stone", mossy(o, q, rockcol(g, s, a), 0.6), smooth=True)
        tuft(o, s * 1.12, -0.18, 0, 0.13, 0.34, 14)
        tuft(o, s * 1.16, 0.2, 0, 0.1, 0.28, 9)
        posy(o, (s * 1.36, -0.10, 0.10), (0.17, 0.15, 0.17), 26, 9, ("#F7EFE0", "#F3D27A") if s < 0 else ("#E9A6BC", "#F7EFE0"), fsize=(0.026, 0.036), petals=5)
    for z in (0.38, 0.98):
        beam(o, (-1.03, -0.02, z), (-0.93, -0.03, z), 0.03, 0.05, "#4A5153", mat="metal")
    o.done()
    d = Obj("DOOR_gate")
    x0, x1 = -0.95, 0.97
    for z, w in ((0.22, 0.12), (0.46, 0.09), (0.70, 0.09), (0.95, 0.11)):
        beam(d, (x0 + 0.02, 0, z + d.rng.normal(0, 0.008)), (x1, 0, z + d.rng.normal(0, 0.012)), 0.030, w, OLDWOOD[d.rng.integers(4)], segs=4, warp=0.006, chip=0.02)
    for x, w, h in ((x0 + 0.06, 0.11, 1.10), (x1 - 0.06, 0.10, 1.06), (0.0, 0.08, 1.02)):
        beam(d, (x, -0.030, 0.12), (x + d.rng.normal(0, 0.006), -0.030, h), w, 0.030, OLDWOOD[1], up=(0, -1, 0), segs=2, chip=0.02)
    beam(d, (x0 + 0.08, 0.030, 0.20), (x1 - 0.08, 0.030, 0.96), 0.028, 0.095, OLDWOOD[2], segs=3, chip=0.02)
    for z in (0.38, 0.98):
        beam(d, (x0 - 0.04, -0.050, z), (x0 + 0.42, -0.052, z), 0.012, 0.045, "#4A5153", mat="metal", bevel=0.003)
    pole(d, [(x1 - 0.03, -0.06, 0.86), (x1 + 0.05, -0.075, 0.87), (x1 + 0.13, -0.05, 0.86)], 0.013, "#4A5153", 6, None, "metal", n=4)
    d.done((x0, 0, 0), props=dict(of="GATE", open=1.75))
    box("GATE", 1, (-1.12, 0, 0.6), (0.12, 0.12, 0.8))
    box("GATE", 2, (1.12, 0, 0.6), (0.12, 0.12, 0.8))
    mark("gate", "GATE", (0.3, 0, 0.9))


# ---------------------------------------------------------------------------- 晾衣绳
def rope_z(x):
    return LINE_Z + LINE_SAG * (np.asarray(x) / LINE_HALF) ** 2


def fab_uv(cell, u, v, su=1.0, sv=1.0):
    cx, cy = FAB_AT[cell]
    return np.stack([cx + 0.03 + 0.94 * np.mod(u * su, 1.0001), cy + 0.03 + 0.94 * np.mod(v * sv, 1.0001)], -1)


def cloth(o, fn, nu, nv, cell, k, su=1.0, sv=1.0, band=None, col=(1, 1, 1), flip=False):
    """布片：fn(u,v) → 位置；k 软硬（写进 sway，props.js 乘在鼓动量上）；band=(v0,v1,另一格布) 镶边。"""
    p = K.sheet(fn, nu, nv, flip=flip)
    uv = p.uv.copy()
    q = fab_uv(cell, uv[:, 0], uv[:, 1], su, sv)
    if band:
        mid = np.repeat(uv.reshape(-1, 4, 2)[:, :, 1].mean(1), 4)
        m = (mid > band[0]) & (mid < band[1])
        q[m] = fab_uv(band[2], uv[m, 0], uv[m, 1], su, sv)
    p.uv = q
    return o.put(p, "cloth", np.asarray(col, float), smooth=True, sway=k)


PEGS = []


def hung(o, x0, w, front, back, cell, k=1.0, pegs=3, fold=0.034, nu=22, nv=16, **kw):
    """搭在绳上的一块布：前后两层，夹子之间往下坠，夹子处起竖褶。"""
    g = o.rng
    ph, tl = g.uniform(0, 6, 4), g.normal(0, 0.03)
    for s, drop in ((-1, front), (1, back)):
        if drop <= 0:
            continue

        def fn(u, v, s=s, drop=drop):
            x = x0 + (u - 0.5) * w * (1 - 0.03 * v * np.sin(2 * u + ph[0]))
            h = drop * v * (1 + tl * (u - 0.5) + 0.02 * np.sin(5 * u + ph[1]) * v)
            sag = 0.022 * np.abs(np.sin(math.pi * u * (pegs - 1))) * (1 - v) ** 2
            q = h / max(front, back)                                               # 两层用同一组褶子（按垂距算），才不会互相穿出来
            wav = np.sin(TAU * u * (pegs - 1) + math.pi / 2) * np.exp(-2.2 * q) + 0.9 * np.sin(TAU * u * 1.7 + ph[2] + 1.3 * q) * q + 0.45 * np.sin(TAU * u * 3.9 + ph[3] - q) * q ** 1.5
            y = s * (0.006 + 0.032 * np.minimum(q * 3, 1)) + fold * wav
            return np.stack([x, y, rope_z(x) - h - sag], 1)
        cloth(o, fn, nu, nv, cell, k, flip=s > 0, **kw)
    for i in range(pegs):
        PEGS.append(x0 + (i / (pegs - 1) - 0.5) * (w - 0.08))


def peg(o, x):
    z = float(rope_z(x))
    for s in (-1, 1):
        beam(o, (x, s * 0.024, z - 0.062), (x + 0.006, s * 0.012, z + 0.050), 0.020, 0.013, "#D9B47E", up=(0, 1, 0), segs=1, bevel=0.002, warp=0, chip=0)


def shirt(o, x0, cell, w=0.44, L=0.62, k=0.75, flare=1.12, sleeve=0.30, collar=None, sv=0.8):
    """夹着两肩晾的小衬衣 / 小裙子：前后两片鼓开一点，两只袖子垂着。flare 是下摆与肩宽之比。"""
    g = o.rng
    for s in (-1, 1):
        def fn(u, v, s=s):
            q = 2 * u - 1
            wd = w * (1 + (flare - 1) * v ** 1.2)
            x = x0 + q * wd / 2
            neck = (0.075 if s < 0 else 0.035) * np.clip(1 - (q / 0.42) ** 2, 0, 1) ** 0.6
            sl = 0.035 * np.abs(q) ** 1.5
            y = s * (0.010 + 0.055 * np.sqrt(np.clip(1 - q ** 2, 0, 1)) * np.minimum(v * 3, 1)) + 0.018 * flare * np.sin(q * 7 * flare + s) * v ** 1.2
            return np.stack([x, y, rope_z(x0) - 0.01 - (neck + sl) * (1 - v) - v * L * (1 + 0.02 * np.sin(q * 5))], 1)
        cloth(o, fn, 16, 12, cell, k, su=0.8, sv=sv, flip=s > 0)
        if sleeve:
            z0 = float(rope_z(x0)) - 0.10
            P = curve([(x0 + s * (w / 2 - 0.05), 0, z0), (x0 + s * (w / 2 + 0.05), -0.01, z0 - 0.05), (x0 + s * (w / 2 + 0.10), -0.015, z0 - 0.08 - sleeve)], 5)
            t = K.tube(P, np.linspace(0.075, 0.068, 6), 10, g, 0.05, caps=False)
            t.V[:, 1] *= 0.55
            t.uv = fab_uv(cell, t.uv[:, 0], t.uv[:, 1])
            o.put(t, "cloth", np.ones(3), smooth=True, sway=k)
        PEGS.append(x0 + s * (w / 2 - 0.06))
    if collar:
        for s in (-1, 1):
            c = leaf(0.10, 0.07, 0.3, 0.05, 2, 0.8, 0.5)
            c.uv = fab_uv(collar, c.uv[:, 0], c.uv[:, 1] + 0.5)
            aim(c, (x0 + s * 0.015, -0.045, float(rope_z(x0)) - 0.105), (s * 0.9, -0.1, 0.25), (0, -1, 0.1))
            o.put(c, "cloth", np.ones(3), smooth=True, sway=k)


@asset
def LINE():
    """晾衣绳：两根树杈杆 + 绳 + 木夹；布料单独成 CLOTH，由 props.js 的布料着色器鼓动。"""
    c = Obj("CLOTH")
    PEGS.clear()
    hung(c, -3.05, 1.72, 1.55, 1.18, "linen", 1.0, 4, band=(0.86, 0.93, "blue"))
    shirt(c, -1.70, "stripe", 0.46, 0.60, 0.7, 1.10, 0.26, "linen")
    hung(c, -0.68, 1.06, 0.92, 0.55, "blue", 0.9, 3)
    shirt(c, 0.36, "sprig", 0.34, 0.86, 0.8, 2.05, 0.0, "linen", sv=0.94)
    hung(c, 1.08, 0.46, 0.80, 0.42, "stripe", 0.8, 2, nu=10)
    hung(c, 2.52, 1.86, 1.62, 1.30, "linen", 1.0, 4)
    hung(c, 3.82, 0.40, 0.52, 0.34, "red", 0.75, 2, nu=10)
    c.done(dist=0.10, strength=0.55, floor=False, props=dict(of="LINE", cloth=1, half=LINE_HALF, z=LINE_Z, sag=LINE_SAG))
    o = Obj("LINE")
    g = o.rng
    for s in (-1, 1):
        x = s * (LINE_HALF + 0.05)
        zt = float(rope_z(LINE_HALF))
        pole(o, [(x + s * 0.10, 0, -0.5), (x + s * 0.05, 0.01, 1.1), (x, 0, zt + 0.02)], [0.062, 0.055, 0.045], "#8A6E50", 8, rough=0.07, n=7)
        pole(o, [(x, 0, zt - 0.10), (x + s * 0.09, 0.02, zt + 0.10), (x + s * 0.13, 0.03, zt + 0.32)], [0.036, 0.024], "#8A6E50", 6, n=4)     # 树杈
        pole(o, [(x + s * 0.01, 0, zt - 0.06), (x - s * 0.05, -0.02, zt + 0.12), (x - s * 0.06, -0.03, zt + 0.24)], [0.032, 0.022], "#8A6E50", 6, n=4)
        pole(o, [(x + s * 0.04, 0.0, 1.30), (x + s * 0.75, 0.05, -0.15)], [0.034, 0.040], "#7E654A", 6)                                     # 斜撑
        rope(o, [(x, 0, zt - 0.02), (x + s * 0.02, 0.05, zt), (x + s * 0.05, 0, zt + 0.02), (x, -0.052, zt), (x - s * 0.03, 0, zt)], 0.011, n=10)
        tuft(o, x + s * 0.08, -0.04, 0, 0.12, 0.32, 14)
        tuft(o, x + s * 0.72, 0.04, 0, 0.1, 0.26, 8)
    xs = np.linspace(-LINE_HALF, LINE_HALF, 25)
    o.put(K.tube(np.column_stack([xs, 0 * xs, rope_z(xs)]), 0.0085, 5, g, 0.05), "straw", "#D8C79F", smooth=True)
    basket(o, (1.75, -0.75, 0), 0.30, 0.24, "#B98D55")                               # 洗衣篮：里面还有一团没晾的白布
    for a in range(5):
        p = K.stone(g, 0.30, 0.24, 0.17, n=3, corner=0.8, rough=0.10, cuts=0).turn(g.normal(0, 0.4), g.normal(0, 0.4), g.uniform(0, 3)).move(1.75 + 0.11 * cos(a * 1.4), -0.75 + 0.11 * sin(a * 1.4), 0.235)
        p.uv = fab_uv("blue" if a == 3 else "linen", p.uv[:, 0], p.uv[:, 1])
        o.put(p, "cloth", np.ones(3), smooth=True)
    for x in PEGS:
        peg(o, x)
    o.done()
    for s in (-1, 1):
        box("LINE", 1 if s < 0 else 2, (s * (LINE_HALF + 0.08), 0, 1.0), (0.08, 0.08, 1.2))


def basket(o, c, r, h, col, handle=False, flare=1.18, sides=26):
    """编篮：每一圈内外交错半格，边口一圈粗辫。"""
    g, rows = o.rng, max(4, int(h / 0.035))
    a = np.arange(sides) * TAU / sides
    V, F, uv = [], [], []
    for i in range(rows + 1):
        k = i / rows
        rr = r * (1 / flare + (1 - 1 / flare) * k ** 0.7) * (1 + 0.030 * np.where((np.arange(sides) // 2 + i) % 2, 1, -1))
        V.append(np.stack([rr * np.cos(a), rr * np.sin(a), np.full(sides, h * k)], 1))
    for i in range(rows):
        for j in range(sides):
            q = (j + 1) % sides
            F.append((i * sides + j, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + j))
            uv += [(j * 0.05, i * 0.5), (j * 0.05 + 0.05, i * 0.5), (j * 0.05 + 0.05, i * 0.5 + 0.04), (j * 0.05, i * 0.5 + 0.04)]
    p = K.Piece(np.concatenate(V), F, None, np.array(uv)).move(*c)
    o.put(p, "straw", np.concatenate([np.broadcast_to(tint("straw", col, g, 0.10), (sides, 3)) for _ in range(rows + 1)]), smooth=False)
    inner = K.lathe([(0.02, 0.05), (r * 0.80, 0.05), (r * 0.93, h * 0.98)], sides // 2)
    inner.F = [f[::-1] for f in inner.F]
    o.put(inner.move(*c), "straw", "#7E5F38", 0.02, smooth=True)
    ring = np.column_stack([r * np.cos(np.linspace(0, TAU, 21)), r * np.sin(np.linspace(0, TAU, 21)), np.full(21, h)]) + np.asarray(c)
    o.put(K.tube(ring, 0.017, 6, g, 0.12, caps=False), "straw", "#A87C47", smooth=True)
    if handle:
        t = np.linspace(0, math.pi, 12)
        o.put(K.tube(np.column_stack([r * np.cos(t), 0 * t, h + r * 1.05 * np.sin(t)]) + np.asarray(c), 0.014, 6, g, 0.1), "straw", "#A87C47", smooth=True)


# ---------------------------------------------------------------------------- 石井
WELL_AXLE = 1.56


@asset
def WELL():
    """石井：井圈三层石 + 压顶石，木架小顶，辘轳、绳、桶各自成件。井水面做在地面以上 0.16 m（地形会从井圈里穿过）。"""
    o = Obj("WELL")
    g, z = o.rng, -0.22
    for c in range(4):
        n, h = (12, 13, 12, 13)[c], (0.25, 0.23, 0.22, 0.21)[c]
        for i in range(n):
            a = TAU * (i + 0.5 * (c % 2) + g.normal(0, 0.04)) / n
            w = TAU * 0.68 / n * g.uniform(1.10, 1.24)
            p = K.stone(g, w, 0.32 * g.uniform(0.94, 1.12), h * 1.16, n=2 if c else 1, corner=0.38, rough=0.05, cuts=2).turn(0, 0, a + math.pi / 2).move(0.67 * cos(a), 0.67 * sin(a), z + h / 2)
            o.put(p, "stone", mossy(o, p, rockcol(g, 2 * a, z), 0.55 if c == 0 else 0.16 + 0.35 * (sin(a) > 0.2)), smooth=True)
        z += h
    for i in range(10):
        a = TAU * (i + 0.3 + g.normal(0, 0.03)) / 10
        p = K.stone(g, 0.455, 0.43 * g.uniform(0.95, 1.08), 0.125, n=2, corner=0.40, rough=0.045, cuts=2).turn(g.normal(0, 0.03), g.normal(0, 0.03), a + math.pi / 2).move(0.685 * cos(a), 0.685 * sin(a), z + 0.05)
        o.put(p, "stone", mossy(o, p, "#BDB095" if i % 3 else "#A9A18E", 0.62), smooth=True)
    o.put(K.lathe([(0.72, -0.2), (0.72, 0.62)], 20), "stone", "#6A6250", 0, smooth=True)
    inner = K.lathe([(0.52, 0.0), (0.52, 0.35), (0.52, 0.80)], 20)
    inner.F = [f[::-1] for f in inner.F]
    k = np.clip(inner.V[:, 2:] / 0.8, 0, 1)
    o.put(inner, "stone", tint("stone", "#2E3437") * (1 - k) + tint("stone", "#6F6A5C") * k, smooth=True)
    o.put(disc((0, 0, 0.16), (0, 0, 1), 0.53, 20), "clay", "#4E93A6", 0, smooth=True)
    o.put(disc((-0.10, -0.12, 0.165), (0, 0, 1), 0.22, 12, g, rough=0.12), "clay", "#9CCBD6", 0, smooth=True)
    for s in (-1, 1):                                                                 # 木架
        x = s * 0.96
        beam(o, (x, 0, -0.4), (x - s * 0.02, 0, 2.14), 0.135, 0.125, "#8A6A48", up=(0, 1, 0), segs=5, warp=0.008, bevel=0.018)
        beam(o, (x - s * 0.02, -0.60, 2.02), (x - s * 0.02, 0.60, 2.02), 0.10, 0.10, "#7E6143", segs=3, warp=0.005, chip=0.02)
        for q in (-1, 1):
            beam(o, (x - s * 0.02, q * 0.04, 1.62), (x - s * 0.02, q * 0.42, 1.99), 0.06, 0.06, "#8F7050", segs=1)
        beam(o, (x + s * 0.03, -0.02, WELL_AXLE - 0.10), (x + s * 0.03, -0.02, WELL_AXLE + 0.10), 0.17, 0.05, "#6F5640", up=(s, 0, 0), segs=1)
    beam(o, (-1.22, 0, 2.52), (1.22, 0, 2.50), 0.09, 0.11, "#7E6143", segs=4, warp=0.006)
    for s in (-1, 1):
        for q in (-1, 1):
            beam(o, (s * 0.94, q * 0.70, 1.98), (s * 0.94, 0, 2.52), 0.075, 0.065, "#7E6143", segs=1)
    roof(o, 1.24, 0.80, 2.60, 1.99, rows=5)
    for i, a in enumerate(np.linspace(math.pi * 1.12, math.pi * 1.95, 6)):            # 井台前的石板
        p = K.stone(g, 0.50, 0.40, 0.12, n=2, corner=0.38, rough=0.05, cuts=2).turn(0, 0, a + math.pi / 2 + g.normal(0, 0.1)).move(1.10 * cos(a), 1.08 * sin(a), 0.005 + g.uniform(-0.01, 0.015))
        o.put(p, "stone", mossy(o, p, rockcol(g, a, 1), 0.30), smooth=True)
    for a in (0.25, 0.9, 1.5, 2.1, 2.8, 3.35, 6.1):
        tuft(o, 0.92 * cos(a), 0.92 * sin(a), 0, 0.12, g.uniform(0.22, 0.40), 11)
    posy(o, (-0.62, 0.86, 0.12), (0.24, 0.17, 0.20), 30, 10, ("#8FA9DE", "#C9D5F2"), fsize=(0.030, 0.040), lsize=(0.10, 0.15))
    posy(o, (0.95, 0.62, 0.10), (0.18, 0.16, 0.16), 24, 8, ("#F7EFE0", "#F3D27A"), fsize=(0.028, 0.038), lsize=(0.09, 0.14))
    o.done(dist=0.6)
    d = Obj("WELL_DRUM")
    pole(d, [(-1.02, 0, WELL_AXLE), (1.06, 0, WELL_AXLE)], 0.030, "#6B5038", 8, "#B08F66")
    pole(d, [(-0.62, 0, WELL_AXLE), (-0.2, 0, WELL_AXLE), (0.2, 0, WELL_AXLE), (0.62, 0, WELL_AXLE)], 0.088, "#A5815A", 12, "#C9A878", rough=0.03)
    t = np.linspace(0, 1, 100)
    rope(d, np.column_stack([-0.17 + 0.34 * t, 0.101 * np.cos(t * TAU * 11), WELL_AXLE + 0.101 * np.sin(t * TAU * 11)]), 0.0165, "#CDB583", 5)
    beam(d, (1.05, 0, WELL_AXLE), (1.05, 0.0, WELL_AXLE - 0.34), 0.05, 0.035, "#8F7050", up=(1, 0, 0), segs=1)
    pole(d, [(1.05, 0, WELL_AXLE - 0.31), (1.27, 0, WELL_AXLE - 0.31)], 0.020, "#C29A6B", 7)
    d.done((0, 0, WELL_AXLE), floor=False, props=dict(of="WELL"))
    r = Obj("WELL_ROPE")
    zs = np.linspace(0, -1, 9)
    r.put(K.tube(np.column_stack([0 * zs, 0 * zs - 0.10, zs + WELL_AXLE]), 0.0125, 6, r.rng, 0.05), "straw", "#CDB583", smooth=True)
    r.done((0, -0.10, WELL_AXLE), occ=False, props=dict(of="WELL"))
    b = Obj("BUCKET")
    pail(b, (0, -0.10, WELL_AXLE - 0.62), 0.150, 0.27, water=True)
    b.done((0, -0.10, WELL_AXLE - 0.17), floor=False, props=dict(of="WELL"))
    p = Obj("PAIL")
    pail(p, (0, 0, 0), 0.150, 0.27, water=True, bail=-0.42)
    p.done()
    box("WELL", 1, (0, 0, 0.42), (0.84, 0.60, 0.44))
    box("WELL", 2, (0, 0, 0.42), (0.60, 0.84, 0.44))
    box("WELL", 3, (-0.96, 0, 1.1), (0.08, 0.08, 1.1))
    box("WELL", 4, (0.96, 0, 1.1), (0.08, 0.08, 1.1))
    mark("well", "WELL", (0, -1.15, 0.9))


def roof(o, hx, hy, zr, ze, rows=5, w=(0.17, 0.27), cols=("#94806A", "#A48C6E", "#857665", "#9A7F60"), moss="#8F9560"):
    """小两坡木瓦顶：脊沿 X，瓦片一排压一排，檐口参差。"""
    g = o.rng
    L = math.hypot(hy, zr - ze)
    for s in (-1, 1):
        d = unit(np.array([0, s * hy, ze - zr]))
        n = np.array([0, s * (zr - ze), hy]) / L
        o.put(boxpiece(2 * hx - 0.08, L, 0.016).turn(np.stack([np.array([1.0, 0, 0]), d, np.cross([1.0, 0, 0], d)], 1)).move(0, s * hy / 2, (zr + ze) / 2 - 0.012), "wood", "#5E4C3A", 0)
        for r in range(rows):
            x = -hx + g.uniform(-0.05, 0.0)
            t0 = L * (rows - 1 - r) / rows - 0.03
            while x < hx - 0.03:
                ww = min(g.uniform(*w), hx + 0.03 - x)
                if ww < 0.09:
                    break
                lz = L / rows * 1.42
                a = np.array([x + ww / 2, 0, zr]) + d * t0 + n * 0.022
                b = a + d * (lz + g.normal(0, 0.018)) + n * 0.022 * g.uniform(0.7, 1.5)
                c = cols[g.integers(len(cols))]
                if g.random() < 0.10 + 0.10 * (s > 0):
                    c = moss
                p = boxpiece(1, 1, 1)                                                  # 瓦片很小，不做倒角，只把下沿削斜、略歪
                p.V = np.column_stack([(p.V[:, 0] + 0.5) * np.linalg.norm(b - a) + np.where(p.V[:, 0] > 0, g.uniform(-0.014, 0.014) * np.sign(p.V[:, 1]), 0), p.V[:, 1] * ww * 0.95 * np.where(p.V[:, 0] > 0, g.uniform(0.93, 1.0), 1), p.V[:, 2] * 0.020])
                p.box_uv(g, along="x")
                p.wear = np.where(np.arange(6) == 5, 0.8, 0.0)
                o.put(p.turn(K.frame(b - a, n)).move(*a), "wood", c, 0.09)
                x += ww
    beam(o, (-hx - 0.03, -0.045, zr + 0.022), (hx + 0.03, -0.045, zr + 0.030), 0.13, 0.022, cols[1], up=(0, -0.55, 0.8), segs=3, warp=0.004)
    beam(o, (-hx - 0.02, 0.045, zr + 0.022), (hx + 0.03, 0.045, zr + 0.030), 0.13, 0.022, cols[2], up=(0, 0.55, 0.8), segs=3, warp=0.004)


def pail(o, c, r, h, water=False, bail=1.0, n=13, col=("#B08A5C", "#A17B50", "#BC9668")):
    """木桶：一圈桶板 + 两道铁箍 + 提梁。bail=1 提梁立起，负值垂在桶外侧。"""
    g, c = o.rng, np.asarray(c, float)
    for i in range(n):
        a = TAU * i / n
        d = np.array([cos(a), sin(a), 0])
        beam(o, c + d * r * 0.88, c + d * r * 1.04 + [0, 0, h + g.normal(0, 0.006)], TAU * r / n * 1.10, 0.018, col[g.integers(len(col))], up=d, segs=1, chip=0.004, warp=0.001, bevel=0.004)
    o.put(disc(c + [0, 0, 0.03], (0, 0, 1), r * 0.9, n), "wood", "#6F5338", 0)
    if water:
        o.put(disc(c + [0, 0, h * 0.80], (0, 0, 1), r * 0.97, n), "clay", "#6FB3C6", 0, smooth=True)
        o.put(disc(c + [-0.03, -0.03, h * 0.80 + 0.003], (0, 0, 1), r * 0.45, 9, g, rough=0.15), "clay", "#C4E2E6", 0, smooth=True)
    for k in (0.22, 0.78):
        q = r * (0.88 + 0.16 * k) + 0.012
        o.put(K.lathe([(q, h * k - 0.012), (q + 0.004, h * k), (q + 0.002, h * k + 0.014)], n * 2).move(*c), "metal", "#5A6264", smooth=True)
    t = np.linspace(0, math.pi, 11)
    R, H = r * 1.06, h * 0.62
    e = math.pi / 2 * bail
    P = np.column_stack([R * np.cos(t), -H * np.sin(t) * cos(e), h * 0.93 + H * np.sin(t) * sin(e)]) + c
    o.put(K.tube(P, 0.0065, 5), "metal", "#5A6264", smooth=True)
    o.put(K.tube(P[4:7], 0.014, 6), "wood", "#C29A6B", smooth=True)


# ---------------------------------------------------------------------------- 灯柱
LAMP_HOOK = (0.60, 0.0, 2.36)


def lantern(o, top, w=0.128, h=0.32, frame="#47605C", glass="GLASS"):
    """小屋形提灯：四坡顶、四面玻璃带十字窗棂。玻璃另成一件（glow）。top 是挂钩点。"""
    x, y, z = top
    zt = z - 0.12
    sw = 0.03

    def bar(a, b, t=0.016):
        o.put(boxpiece(float(np.linalg.norm(np.subtract(b, a))), t, t).move(float(np.linalg.norm(np.subtract(b, a))) / 2).turn(K.frame(np.subtract(b, a), (0, 1, 0) if abs(b[2] - a[2]) > 0.05 else (0, 0, 1))).move(*a), "metal", frame, 0.05, sway=sw)
    rf = K.lathe([(w * 1.62, zt - 0.035), (w * 1.52, zt - 0.015), (w * 0.62, zt + 0.055), (w * 0.30, zt + 0.072), (w * 0.26, zt + 0.10), (0.004, zt + 0.112)], 4).turn(0, 0, math.pi / 4)
    o.put(rf.move(x, y, 0), "metal", frame, 0, sway=sw)
    a = np.linspace(0, TAU, 13)
    o.put(K.tube(np.column_stack([x + 0.026 * np.cos(a), 0 * a + y, zt + 0.130 + 0.026 * np.sin(a)]), 0.005, 5, caps=False), "metal", "#3E4A4C", smooth=True, sway=0.015)
    zb = zt - 0.03 - h
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar((x + sx * w, y + sy * w, zb), (x + sx * w * 1.08, y + sy * w * 1.08, zt - 0.02), 0.020)
    for zz, t, k in ((zb, 0.024, 1.0), (zt - 0.035, 0.018, 1.07), (zb + h * 0.55, 0.010, 1.04)):
        for s in (-1, 1):
            bar((x - w * k, y + s * w * k, zz), (x + w * k, y + s * w * k, zz), t)
            bar((x + s * w * k, y - w * k, zz), (x + s * w * k, y + w * k, zz), t)
    for s in (-1, 1):
        bar((x, y + s * w * 1.03, zb), (x, y + s * w * 1.05, zt - 0.03), 0.009)
        bar((x + s * w * 1.03, y, zb), (x + s * w * 1.05, y, zt - 0.03), 0.009)
    o.put(boxpiece(2.3 * w, 2.3 * w, 0.018).move(x, y, zb - 0.012), "metal", frame, 0, sway=sw)
    o.put(K.lathe([(0.004, zb - 0.055), (0.018, zb - 0.045), (0.012, zb - 0.025), (0.03, zb - 0.018)], 8).move(x, y, 0), "metal", frame, 0, smooth=True, sway=sw)
    return (x, y, zb, zt - 0.03, w, h, sw)


def glass(name, spec_, of, col="#F7E3AE"):
    x, y, z0, z1, w, h, sw = spec_
    o = Obj(name)
    p = boxpiece(1, 1, 1)
    k = np.where(p.V[:, 2] > 0, 1.03, 0.96)
    p.V = np.column_stack([x + p.V[:, 0] * 2 * w * k * 0.97, y + p.V[:, 1] * 2 * w * k * 0.97, (z0 + z1) / 2 + p.V[:, 2] * (z1 - z0)])
    o.put(p, "glow", col, 0, sway=sw)
    o.done(occ=False, props=dict(of=of, lit=1))


@asset
def LAMP():
    """路边灯柱：带疤的原木杆，一根弯枝挑出提灯。LAMP_GLASS 夜里发光。"""
    o = Obj("LAMP")
    g = o.rng
    pole(o, [(0.03, 0, -0.5), (0.0, 0.01, 0.6), (0.025, 0, 1.6), (0.0, 0, 2.62)], [0.095, 0.082, 0.072, 0.058], "#8D6D4C", 9, rough=0.05, n=10)
    pole(o, [(-0.10, 0, 2.38), (0.18, 0.005, 2.43), (0.44, 0, 2.53), (0.66, 0, 2.47)], [0.042, 0.036, 0.026], "#84664A", 7, rough=0.06, n=8)
    pole(o, [(0.03, 0, 1.92), (0.13, 0, 2.18), (0.33, 0, 2.45)], [0.026, 0.024, 0.018], "#84664A", 6, n=6)
    for z in (2.33, 2.40, 2.47):
        a = np.linspace(0, TAU, 11)
        rope(o, np.column_stack([0.012 + 0.074 * np.cos(a), 0.074 * np.sin(a), z + 0.012 * np.cos(a * 1 + z)]), 0.012, "#CDB583", 5)
    rope(o, [(LAMP_HOOK[0], 0, LAMP_HOOK[2] + 0.13), (LAMP_HOOK[0], 0, LAMP_HOOK[2] + 0.0)], 0.008, "#4A5153")
    cap = K.lathe([(0.115, 2.585), (0.11, 2.61), (0.02, 2.70), (0.004, 2.705)], 8, g, 0.05)
    o.put(cap, "wood", "#6F5A45", smooth=False)
    s = lantern(o, LAMP_HOOK)
    for i in range(6):
        a = TAU * i / 6 + g.normal(0, 0.15)
        q = g.uniform(0.17, 0.27)
        p = K.stone(g, q * 1.25, q, q * 0.8, n=1, corner=0.42, rough=0.05).turn(g.normal(0, 0.1), g.normal(0, 0.1), a + 1.57).move(0.19 * cos(a), 0.19 * sin(a), 0.03)
        o.put(p, "stone", mossy(o, p, rockcol(g, a, i), 0.55), smooth=True)
    for a in (0.5, 1.9, 3.3, 4.6, 5.7):
        tuft(o, 0.27 * cos(a), 0.27 * sin(a), 0, 0.09, g.uniform(0.2, 0.36), 7)
    o.done()
    glass("LAMP_GLASS", s, "LAMP")
    box("LAMP", 1, (0.01, 0, 1.2), (0.13, 0.13, 1.5))
    mark("lantern", "LAMP", (LAMP_HOOK[0], 0, LAMP_HOOK[2] - 0.28))


# ---------------------------------------------------------------------------- 柴、草、凳
def billet(o, c, L, r, kind, a0, d=(0, 1, 0), bark="#7C6148", cut="#DDB882"):
    """一根劈柴：圆木 / 对半 / 四开，断面浅色带一圈深边。c 为中心，d 为长轴。"""
    g = o.rng
    if kind == 0:
        a = np.arange(9) * TAU / 9
        q = np.stack([np.cos(a), np.sin(a)], 1) * g.uniform(0.92, 1.06, (9, 1))
        rim = np.ones(9, bool)
    else:
        n, span = (6, math.pi) if kind == 1 else (4, math.pi / 2)
        a = np.linspace(-span / 2, span / 2, n)
        q = np.vstack([np.stack([np.cos(a), np.sin(a)], 1), [[0.02, 0.02]]]) - [0.42, 0]
        rim = np.r_[np.ones(n, bool), False]
    k, M = len(q), K.rot(a0, 0, 0)
    M = K.frame(d) @ M
    q = q * r
    ends = [np.column_stack([np.full(k, s * L / 2 + g.normal(0, 0.008)), q]) for s in (-1, 1)]
    F = [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
    uv = np.array([(0 if m < 2 else L, (j + (m in (1, 2))) * r * 0.7) for j in range(k) for m in range(4)]) + g.uniform(0, 3, 2)
    side = K.Piece(np.concatenate(ends), F, None, uv)
    cc = np.tile(np.where(rim[:, None], tint("wood", bark, g, 0.10), tint("wood", cut, g, 0.05)), (2, 1))
    o.put(side.turn(M).move(*c), "wood", cc, smooth=kind == 0)
    for s, e in zip((-1, 1), ends):
        V = np.vstack([e, e.mean(0) * [1, 0.25, 0.25] + [s * 0.004, 0, 0]])
        f = [(j, (j + 1) % k, k) if s > 0 else ((j + 1) % k, j, k) for j in range(k)]
        cap = K.Piece(V, f, None, np.array([V[i][1:] * 0.8 for t in f for i in t]) + g.uniform(0, 3, 2))
        cc = np.vstack([np.broadcast_to(tint("wood", "#B58C5C", g, 0.06), (k, 3)), tint("wood", cut, g, 0.06)[None]])
        o.put(cap.turn(M).move(*c), "wood", cc)


@asset
def WOODPILE():
    """柴垛：两柱夹着一垛劈柴，上面斜盖旧木板；旁边是劈柴墩和斧头。"""
    o = Obj("WOODPILE")
    g = o.rng
    for s in (-1, 1):
        for y, h in ((-0.26, 1.42), (0.26, 1.22)):
            pole(o, [(s * 1.08, y, -0.3), (s * 1.07, y, 0.6), (s * 1.09, y, h)], [0.045, 0.038], "#8B6F52", 7, n=4)
        beam(o, (s * 1.08, -0.42, 1.44), (s * 1.08, 0.40, 1.22), 0.05, 0.05, "#80664B", segs=1)
    for y in (-0.18, 0.18):
        beam(o, (-1.0, y, 0.05), (1.0, y, 0.05), 0.09, 0.08, "#7A6048", segs=2)
    z, row = 0.17, 0
    while z < 1.10:
        x = -0.97 + (row % 2) * 0.04
        while x < 0.97:
            r = g.uniform(0.060, 0.098)
            kind = g.choice([0, 1, 1, 2, 2])
            billet(o, (x + r, g.normal(0, 0.02), z + g.normal(0, 0.008)), 0.52 + g.normal(0, 0.03), r * (1.0 if kind == 0 else 1.18), kind, g.uniform(0, TAU), (0.02 * g.normal(), 1, 0))
            x += 1.86 * r
        z, row = z + 0.137, row + 1
    for k in range(4):
        y = -0.46 + 0.245 * k
        zz = 1.505 - 0.27 * (y + 0.42) + 0.012 * (k % 2)
        beam(o, (-1.25 + g.normal(0, 0.03), y + 0.12, zz), (1.24 + g.normal(0, 0.04), y + 0.12, zz + g.normal(0, 0.01)), 0.27, 0.026, OLDWOOD[k], up=(0, 0.26, 1), segs=3, warp=0.008, chip=0.03)
    for x, y in ((-0.6, -0.1), (0.5, 0.12)):
        p = K.stone(g, 0.24, 0.18, 0.11, n=2, corner=0.5).move(x, y, 1.51 - 0.27 * (y + 0.42))
        o.put(p, "stone", mossy(o, p, "#B7A78B", 0.4), smooth=True)
    pole(o, [(1.62, -0.50, -0.1), (1.62, -0.50, 0.42)], [0.235, 0.215], "#7C6148", 14, "#DDB882", rough=0.03, caps=(1,))         # 劈柴墩
    pole(o, [(1.60, -0.52, 0.47), (1.74, -0.60, 0.72), (1.95, -0.70, 1.02)], [0.017, 0.020], "#C79A66", 7, n=5)
    beam(o, (1.52, -0.48, 0.415), (1.63, -0.535, 0.545), 0.035, 0.15, "#8D989B", up=(0.6, -0.1, -0.5), mat="metal", segs=1, bevel=0.012, taper=0.0)
    for k in range(6):
        a = g.uniform(0, TAU)
        billet(o, (1.62 + 0.45 * cos(a), -0.55 + 0.36 * sin(a), 0.055), 0.34, 0.07, 2, g.uniform(0, 6), (cos(a * 2.3), sin(a * 2.3), 0))
    for x, y in ((-1.2, -0.3), (-0.5, -0.34), (0.4, -0.34), (1.25, 0.2), (1.9, -0.45)):
        tuft(o, x, y, 0, 0.12, g.uniform(0.2, 0.32), 9)
    o.done(dist=0.4)
    box("WOODPILE", 1, (0, 0, 0.7), (1.2, 0.38, 0.8))
    box("WOODPILE", 2, (1.62, -0.5, 0.2), (0.24, 0.24, 0.24))


@asset
def HAYSTACK():
    """草垛：圆锥草堆套着一根木杆，草束一层压一层往下披，边上插一把木叉。"""
    o = Obj("HAYSTACK")
    g = o.rng
    prof = np.array([(1.16, -0.15), (1.34, 0.30), (1.34, 0.80), (1.18, 1.35), (0.86, 1.85), (0.45, 2.28), (0.06, 2.60)])
    o.put(K.lathe(prof, 20, g, 0.03), "straw", "#CDA659", 0, smooth=True)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    hay = ("#DDBB6C", "#D0AC5C", "#E6C97F", "#C59E50", "#D8B568")
    for k, s in enumerate(np.linspace(0.62, arc[-1] - 0.05, 11)):
        r, z = np.interp(s, arc, prof[:, 0]), np.interp(s, arc, prof[:, 1])
        r2, z2 = np.interp(s - 0.3, arc, prof[:, 0]), np.interp(s - 0.3, arc, prof[:, 1])
        d0, n = unit(np.array([r2 - r, z2 - z])), max(7, int(TAU * r / 0.21))
        for i in range(n):
            a = TAU * (i + 0.5 * (k % 2) + g.normal(0, 0.18)) / n
            e, t = np.array([cos(a), sin(a), 0]), np.array([-sin(a), cos(a), 0])
            d = e * d0[0] + np.array([0, 0, d0[1]]) + t * g.normal(0, 0.12)
            N = e * -d0[1] + np.array([0, 0, d0[0]])
            p = K.perlin(np.array([a * 1.3]), np.array([z * 1.1]), 3)[0]
            base = tint("straw", hay[g.integers(len(hay))], g, 0.04) * (1 + 0.35 * p)
            nr = N * 0.8 + e * 0.3 + [0, 0, 0.15]
            for q in range(4 if (i + k) % 2 else 3):                                                         # 一束 = 一片宽的打底，三绺细的压在上面、伸出去把齐边打碎
                wide = q == 0
                lf = leaf(g.uniform(0.56, 0.70) if wide else g.uniform(0.46, 0.74), g.uniform(0.36, 0.46) if wide else g.uniform(0.10, 0.17), g.uniform(-0.06, 0.14), -0.14 if wide else 0.2, 3 if wide else 2, 0.80 if wide else 0.62, 0.55 if wide else 0.06)
                off = t * (0 if wide else (q - 2) * 0.105 + g.normal(0, 0.02))
                aim(lf, e * r + off + [0, 0, z] + N * (0.02 + 0.004 * k + (0 if wide else 0.022)) + (0 if wide else 1) * d * g.uniform(0.02, 0.16), d + N * 0.05 + t * (0 if wide else g.normal(0, 0.10)), N)
                o.put(lf, "straw", base * (1 if wide else g.uniform(0.94, 1.14)), smooth=True, nrm=np.broadcast_to(nr, lf.V.shape))
    pole(o, [(0, 0, 2.3), (0.02, 0, 2.7), (-0.03, 0.01, 3.12)], [0.04, 0.032], "#8B6F52", 7, n=4)
    for z in (2.56, 2.60):
        a = np.linspace(0, TAU, 11)
        rope(o, np.column_stack([0.10 * np.cos(a), 0.10 * np.sin(a), z + 0.01 * np.sin(2 * a)]), 0.018, "#A98343", 5)
    for i in range(16):                                                               # 散在脚边的草
        a = g.uniform(0, TAU)
        lf = leaf(g.uniform(0.3, 0.5), 0.10, 0.2, 0.1, 2, 0.7, 0.2)
        aim(lf, (1.25 * cos(a), 1.25 * sin(a), 0.03), (cos(a + g.normal(0, 0.7)), sin(a + g.normal(0, 0.7)), 0.02))
        o.put(lf, "straw", hay[i % 5], 0.08, smooth=True, nrm=np.broadcast_to([0, 0, 1], lf.V.shape))
    f = np.array([-0.95, -1.25, 0.0])                                                 # 木叉
    u = unit(np.array([0.35, 0.62, 1.55]))
    pole(o, [f, f + u * 1.15], [0.020, 0.018], "#C79A66", 7)
    for q in (-1, 0, 1):
        s = np.array([0.87, -0.49, 0]) * q
        pole(o, [f + u * 1.12, f + u * 1.25 + s * 0.09, f + u * 1.62 + s * 0.12 + [0, -0.05, 0]], [0.014, 0.007], "#C79A66", 5, None, n=5)
    for a in (0.3, 1.4, 2.5, 3.5, 4.4, 5.5):
        tuft(o, 1.36 * cos(a), 1.36 * sin(a), 0, 0.13, g.uniform(0.2, 0.34), 9)
    o.done(dist=0.5, strength=0.8)
    box("HAYSTACK", 1, (0, 0, 0.9), (0.95, 0.95, 1.1))
    box("HAYSTACK", 2, (0, 0, 0.9), (0.95, 0.95, 1.1), math.pi / 4)


@asset
def BENCH():
    """长木凳：一整块带树皮边的厚板，两只板腿，一根横档。"""
    o = Obj("BENCH")
    g = o.rng
    beam(o, (-0.92, 0, 0.43), (0.92, 0, 0.435), 0.38, 0.062, "#B9905F", segs=6, warp=0.007, chip=0.03, bevel=0.016)
    for s in (-1, 1):
        beam(o, (s * 0.94, -0.195 + 0.39 * (s > 0), 0.425), (-s * 0.94, -0.195 + 0.39 * (s > 0), 0.425), 0.035, 0.052, "#7C5F44", segs=5, warp=0.010, chip=0.02)
        beam(o, (s * 0.62, 0, -0.12), (s * 0.60, 0, 0.405), 0.30, 0.060, "#A07C54", up=(1, 0, 0), segs=1, taper=0.08)
        for y in (-0.08, 0.08):
            o.put(disc((s * 0.605, y, 0.468), (0, 0, 1), 0.020, 7), "wood", "#7C5F44", 0)
    beam(o, (-0.74, 0, 0.21), (0.74, 0, 0.205), 0.035, 0.075, "#8C6C4A", segs=2)
    for x, y in ((-0.66, -0.2), (-0.55, 0.2), (0.6, 0.2), (0.7, -0.18)):
        tuft(o, x, y, 0, 0.10, g.uniform(0.18, 0.30), 9)
    o.done()
    box("BENCH", 1, (0, 0, 0.22), (0.92, 0.19, 0.24))
    mark("seat", "BENCH", (0, -0.04, 0.465), 0, label="坐下歇歇")


# ---------------------------------------------------------------------------- 路牌（字是一笔笔的笔画，不用字体）
WATER3 = [[(.10, .88), (.20, .78)], [(.04, .62), (.15, .53)], [(.06, .10), (.22, .42)]]
BEI = [[(.46, .92), (.46, .64)], [(.46, .92), (.64, .93), (.64, .64)], [(.55, .84), (.54, .66), (.44, .52)], [(.57, .64), (.65, .54)]]
GLYPH = {
    "风": [[(.22, .90), (.22, .45), (.08, .08)], [(.22, .90), (.76, .90), (.76, .40), (.82, .14), (.95, .10), (.96, .26)], [(.62, .72), (.46, .42), (.30, .20)], [(.34, .66), (.52, .42), (.66, .22)]],
    "车": [[(.20, .80), (.80, .82)], [(.44, .97), (.28, .56), (.78, .58)], [(.06, .32), (.94, .34)], [(.54, .72), (.54, .00)]],
    "河": WATER3 + [[(.30, .84), (.97, .86)], [(.38, .64), (.40, .34)], [(.38, .64), (.63, .65), (.61, .36)], [(.40, .38), (.61, .39)], [(.83, .85), (.83, .08), (.70, .15)]],
    "湾": WATER3 + [[(.62, .99), (.66, .90)], [(.32, .84), (.97, .86)], [(.55, .84), (.54, .60)], [(.73, .84), (.73, .58)], [(.42, .76), (.34, .62)], [(.85, .76), (.94, .64)],
                   [(.38, .50), (.87, .51), (.85, .37)], [(.40, .37), (.85, .38)], [(.40, .37), (.37, .22), (.89, .24), (.87, .02), (.72, .07)]],
    "樱": [[(.04, .68), (.38, .70)], [(.21, .96), (.21, .02)], [(.21, .66), (.04, .30)], [(.23, .58), (.36, .42)]] + BEI + [[(x + .27, y) for x, y in s] for s in BEI] + [
        [(.64, .50), (.52, .28), (.90, .02)], [(.82, .36), (.68, .14), (.44, .02)], [(.42, .36), (.98, .38)]],
    "花": [[(.08, .82), (.92, .84)], [(.34, .96), (.35, .70)], [(.66, .96), (.64, .70)], [(.36, .66), (.24, .44), (.08, .28)], [(.26, .46), (.26, .02)], [(.86, .54), (.70, .40), (.48, .30)],
          [(.54, .64), (.54, .14), (.62, .06), (.88, .06), (.93, .22)]],
    "坡": [[(.06, .62), (.36, .64)], [(.21, .88), (.21, .22)], [(.03, .16), (.38, .30)], [(.46, .78), (.94, .80), (.88, .66)], [(.47, .78), (.46, .42), (.34, .05)], [(.68, .97), (.68, .52)],
          [(.48, .52), (.84, .53), (.70, .24), (.46, .04)], [(.54, .40), (.72, .18), (.96, .04)]],
}


def brushwrite(o, text, x0, z0, h, y, col="#F4E9CC", back=False, gap=1.12):
    """在竖直的牌面上写字：每一笔是一条薄笔触，起笔重、收笔轻。back=True 写在背面（从 +Y 看是正的）。"""
    g, w = o.rng, 0.105 * h
    for i, ch in enumerate(text):
        for s in GLYPH[ch]:
            P = np.asarray(s, float) + g.normal(0, 0.008, (len(s), 2))
            Q = np.concatenate([np.linspace(P[k], P[k + 1], 4)[: 4 if k == len(P) - 2 else 3] for k in range(len(P) - 1)])
            t = unit(np.gradient(Q, axis=0))
            n = np.stack([-t[:, 1], t[:, 0]], 1)
            u = np.linspace(0, 1, len(Q))
            r = w * 0.5 * (0.86 + 0.34 * np.exp(-((u - 0.02) / 0.12) ** 2) - 0.38 * np.clip((u - 0.78) / 0.22, 0, 1) ** 2) * g.uniform(0.92, 1.1)
            L = np.vstack([Q + n * (r / h)[:, None], Q - n * (r / h)[:, None]]) * h
            X = L[:, 0] + i * h * gap
            V = np.column_stack([x0 + X if not back else x0 - X, np.full(len(L), y), z0 + L[:, 1]])
            m = len(Q)
            F = [(m + k, m + k + 1, k + 1, k) for k in range(m - 1)]
            o.put(K.Piece(V, F, None, np.array([V[a][[0, 2]] for f in F for a in f])), "leaf", col, 0.02, smooth=True)


def slab(poly, th, bev=0.006):
    """轮廓片：poly 为 (x,z)，从 -Y 看逆时针；厚 th，带倒角。"""
    P = np.asarray(poly, float)
    c, n = P.mean(0), len(P)
    q = P + (c - P) / np.maximum(np.linalg.norm(c - P, axis=1, keepdims=True), 1e-6) * bev * 1.6
    V = np.concatenate([np.column_stack([a[:, 0], np.full(n, y), a[:, 1]]) for a, y in ((q, -th / 2), (P, -th / 2 + bev), (P, th / 2 - bev), (q, th / 2))])
    F, w, uv = [tuple(range(n)), tuple(3 * n + i for i in range(n - 1, -1, -1))], [0.0, 0.0], []
    uv += [V[i][[0, 2]] for f in F for i in f]
    for r in range(3):
        for j in range(n):
            f = (r * n + j, (r + 1) * n + j, (r + 1) * n + (j + 1) % n, r * n + (j + 1) % n)
            F.append(f)
            w.append(0.0 if r == 1 else 0.9)
            uv += [(V[i][0] + V[i][2], V[i][1]) for i in f]
    return K.Piece(V, F, w, np.array(uv))


@asset
def SIGN():
    """三向木路牌：老木柱，三块漆成旧绿的箭头板（各成一件，绕柱子转到要指的方向）。"""
    o = Obj("SIGN")
    g = o.rng
    pole(o, [(0.03, 0, -0.6), (0.0, 0.02, 0.7), (0.03, 0, 1.7), (0.0, 0, 2.42)], [0.092, 0.080, 0.072, 0.066], "#96754F", 9, rough=0.05, n=10)
    o.put(K.lathe([(0.12, 2.40), (0.125, 2.425), (0.03, 2.52), (0.004, 2.53)], 9, g, 0.05), "wood", "#6F5A45", smooth=False)
    for i in range(7):
        a = TAU * i / 7 + g.normal(0, 0.15)
        q = g.uniform(0.18, 0.32)
        p = K.stone(g, q * 1.25, q, q * 0.85, n=2, corner=0.42, rough=0.05).turn(g.normal(0, 0.1), g.normal(0, 0.1), a + 1.57).move(0.24 * cos(a), 0.24 * sin(a), 0.04)
        o.put(p, "stone", mossy(o, p, rockcol(g, a, i), 0.55), smooth=True)
    for a in (0.2, 1.3, 2.3, 3.4, 4.4, 5.4):
        tuft(o, 0.34 * cos(a), 0.34 * sin(a), 0, 0.12, g.uniform(0.24, 0.44), 11)
    posy(o, (0.38, -0.30, 0.08), (0.20, 0.17, 0.17), 30, 10, ("#F7EFE0", "#F3D27A", "#F0B9C8"), fsize=(0.026, 0.038))
    o.done()
    for k, (text, z, tilt, c) in enumerate((("风车", 2.18, 0.03, "#4F8468"), ("樱花坡", 1.88, -0.025, "#C06F62"), ("河湾", 1.58, 0.02, "#4C8296"))):
        b = Obj("SIGN_BOARD_%d" % (k + 1))
        L, h, T_ = 0.36 + 0.215 * len(text), 0.255, 0.036
        r = b.rng.normal(0, 0.008, 14)
        poly = [(-0.24, -h / 2 + r[0]), (0.2, -h / 2 + r[1]), (L - 0.12, -h / 2 + r[2]), (L + 0.07 + r[3], r[4]), (L - 0.12, h / 2 + r[5]), (0.2, h / 2 + r[6]), (-0.24, h / 2 + r[7]), (-0.185 + r[8], r[9])]
        M = K.rot(0, tilt, 0)
        p = slab(poly, T_, 0.008).turn(M).move(0, -0.092, z)
        b.put(p, "wood", c, 0)
        for x in (-0.05, 0.05):
            b.put(disc(M @ np.array([x, 0, 0.0]) + [0, -0.092 - T_ / 2 - 0.004, z], (0, -1, 0), 0.013, 7, dome=0.006), "metal", "#4A5153", 0, smooth=True)
        n0 = len(b.V)
        brushwrite(b, text, 0.13, z - 0.082, 0.168, -0.092 - T_ / 2 - 0.0025)
        brushwrite(b, text, 0.13 + 0.168 * 1.12 * len(text), z - 0.082, 0.168, -0.092 + T_ / 2 + 0.0025, back=True)
        for i in range(n0, len(b.V)):                                                  # 字跟着板子一起歪
            b.V[i] = (b.V[i] - [0, 0, z]) @ M.T + [0, 0, z]
        b.done((0, 0, 0), dist=0.3, floor=False, props=dict(of="SIGN", board=k))
    box("SIGN", 1, (0, 0, 1.0), (0.12, 0.12, 1.4))
    mark("sign", "SIGN", (0, 0, 1.0))


@asset
def MAILBOX():
    """木信箱：小房子形，前门往下翻（DOOR_mail），侧面一面小黄旗。"""
    o = Obj("MAILBOX")
    g = o.rng
    beam(o, (0, 0, -0.5), (0.015, 0, 1.02), 0.095, 0.095, "#96754F", up=(0, 1, 0), segs=3, warp=0.006)
    beam(o, (0, 0.10, 0.80), (0, 0.02, 0.62), 0.05, 0.05, "#7E6143", segs=1)
    w, h = 0.165, 0.21
    prof = [(-w, 0), (w, 0), (w, h), (0, h + 0.13), (-w, h)]
    p = slab(prof, 0.42, 0.010).move(0, 0, 1.03)
    o.put(p, "wood", "#C8664A", 0)
    beam(o, (-w - 0.05, 0, 1.02), (w + 0.05, 0, 1.02), 0.46, 0.026, "#8A6A48", segs=1)
    for s in (-1, 1):
        a, b = np.array([0, 0, 1.03 + h + 0.150]), np.array([s * (w + 0.065), 0, 1.03 + h - 0.028])
        beam(o, a, b, 0.52, 0.024, "#5D7F76", up=(s * 0.6, 0, 1), segs=1, chip=0.008)
    o.put(slab([(-w + 0.022, 0.018), (w - 0.022, 0.018), (w - 0.022, h - 0.01), (0, h + 0.095), (-w + 0.022, h - 0.01)], 0.012, 0.003).move(0, -0.2105, 1.03), "wood", "#3E302A", 0)
    beam(o, (0.02, -0.215, 1.052), (0.05, -0.212, 1.21), 0.13, 0.006, "#F4ECD8", up=(0, -1, 0), segs=1, bevel=0.001, mat="clay")
    beam(o, (-0.04, -0.219, 1.052), (-0.075, -0.216, 1.18), 0.12, 0.006, "#CFE0E6", up=(0, -1, 0), segs=1, bevel=0.001, mat="clay")
    beam(o, (w + 0.012, -0.05, 1.10), (w + 0.014, -0.05, 1.42), 0.018, 0.014, "#8A6A48", up=(1, 0, 0), segs=1, bevel=0.003)
    o.put(slab([(-0.05, 1.33), (0.075, 1.345), (0.045, 1.38), (0.078, 1.415), (-0.05, 1.42)], 0.012, 0.003).turn(0, 0, math.pi / 2).move(w + 0.026, 0.0, 0), "wood", "#E2A63A", 0)
    for a in (0.8, 2.6, 4.2, 5.6):
        tuft(o, 0.1 * cos(a), 0.1 * sin(a), 0, 0.10, g.uniform(0.22, 0.36), 10)
    posy(o, (-0.24, 0.05, 0.08), (0.19, 0.16, 0.19), 30, 10, ("#F2B4C4", "#F8D9DF"), fsize=(0.030, 0.042))
    o.done()
    d = Obj("DOOR_mail")
    y = -0.224
    d.put(slab([(-w + 0.012, 0.0), (w - 0.012, 0.0), (w - 0.012, h - 0.005), (0, h + 0.105), (-w + 0.012, h - 0.005)], 0.022, 0.005).move(0, y, 1.045), "wood", "#E9DBBC", 0)
    d.put(slab([(-0.085, h * 0.62), (0.085, h * 0.62), (0.085, h * 0.62 + 0.026), (-0.085, h * 0.62 + 0.026)], 0.008, 0.002).move(0, y - 0.011, 1.045), "wood", "#4A382E", 0)
    d.put(K.lathe([(0.016, 0), (0.018, 0.010), (0.010, 0.022), (0.002, 0.026)], 8).turn(math.pi / 2, 0, 0).move(0, y - 0.010, 1.045 + h * 0.98), "metal", "#C8A050", 0, smooth=True)
    flower(d, (0, y - 0.013, 1.045 + h * 0.30), (0, -1, 0), 0.042, "#D9735E", "#E2A93A", 5, 1)
    d.done((0, y + 0.008, 1.047), floor=False, props=dict(of="MAILBOX", open=1.35))
    box("MAILBOX", 1, (0, 0, 0.7), (0.17, 0.20, 0.75))
    mark("mail", "MAILBOX", (0, -0.35, 1.0))


# ---------------------------------------------------------------------------- 陶罐、花盆、桶、奶桶、蜂箱
def pot(o, c, prof, col, rim=None, soil=None, sides=18):
    """陶器：手拉坯，略不圆；soil 为土面高度。"""
    g, c = o.rng, np.asarray(c, float)
    p = K.lathe(prof, sides, g, 0.008)
    z = p.V[:, 2:]
    k = np.clip((z - prof[0][1]) / max(prof[-1][1] - prof[0][1], 1e-6), 0, 1)
    cc = tint("clay", col, g, 0.03) * (0.90 + 0.14 * k)
    if rim:
        cc = np.where(k > 0.80, tint("clay", rim, g, 0.02), cc)
    o.put(p.move(*c), "clay", cc, smooth=True)
    if soil is not None:
        r = np.interp(soil, [q[1] for q in prof[:-2]], [q[0] for q in prof[:-2]])
        o.put(disc(c + [0, 0, soil], (0, 0, 1), r * 0.97, 14, g, 0.02), "clay", "#6B4A34", 0, smooth=True)


def spike(o, p, d, L, col, green="#7FA05A", n=6, sway=0.03):
    """穗状花（薰衣草一类）：细秆 + 一节节小花。"""
    g, p, d = o.rng, np.asarray(p, float), unit(np.asarray(d, float))
    lf = leaf(L, 0.012, 0.15, 0, 2, 0.3, 0.5)
    o.put(aim(lf, p, d, (0.2, -1, 0.1)), "leaf", green, smooth=True, sway=sway * 0.5)
    for i in range(n):
        q = p + d * L * (0.52 + 0.48 * i / n)
        r = 0.020 * (1.15 - 0.7 * i / n)
        s = K.stone(g, r * 1.5, r * 1.5, r * 1.9, n=0, corner=0.6, rough=0.0, cuts=0, skew=0).turn(0, 0, g.uniform(0, 3)).move(*q)
        o.put(s, "leaf", col[g.integers(len(col))], 0.06, smooth=True, sway=sway)


TERRA = "#CC8055"


@asset
def POT_A():
    o = Obj("POT_A")
    pot(o, (0, 0, 0), [(0.115, 0), (0.130, 0.03), (0.165, 0.20), (0.172, 0.22), (0.190, 0.222), (0.192, 0.275), (0.172, 0.278), (0.165, 0.24)], TERRA, "#D79267", soil=0.235)
    posy(o, (0, 0, 0.36), (0.20, 0.20, 0.17), 50, 26, ("#D9503F", "#E8705A", "#D9503F"), eye="#F2C9A0", fsize=(0.030, 0.042), lsize=(0.07, 0.11))
    o.done()


@asset
def POT_B():
    o = Obj("POT_B")
    pot(o, (0, 0, 0), [(0.15, 0), (0.20, 0.03), (0.255, 0.14), (0.262, 0.165), (0.275, 0.17), (0.275, 0.205), (0.250, 0.207), (0.245, 0.18)], "#7FA0A8", "#D7C9A8", soil=0.175)
    posy(o, (-0.06, 0.02, 0.24), (0.21, 0.20, 0.14), 50, 20, ("#FBF6E8", "#FBF6E8", "#F3E3EE"), eye="#E8B13A", petals=8, fsize=(0.032, 0.044), lsize=(0.06, 0.10))
    for i in range(9):
        a = o.rng.uniform(0, TAU)
        spike(o, (0.13 + 0.05 * cos(a), 0.05 * sin(a), 0.22), (0.25 * cos(a) + 0.12, 0.25 * sin(a), 1), 0.32, ("#8E86C8", "#A79BD8"))
    o.done()


@asset
def POT_C():
    o = Obj("POT_C")
    pot(o, (0, 0, 0), [(0.10, 0), (0.12, 0.02), (0.150, 0.20), (0.165, 0.34), (0.180, 0.355), (0.180, 0.395), (0.158, 0.397), (0.150, 0.36)], "#D8B98A", "#E3CBA0", soil=0.36)
    for i in range(26):
        a, r = o.rng.uniform(0, TAU), o.rng.random() ** 0.5
        spike(o, (0.11 * r * cos(a), 0.11 * r * sin(a), 0.35), (0.42 * r * cos(a), 0.42 * r * sin(a), 1), o.rng.uniform(0.34, 0.50), ("#8E86C8", "#A79BD8", "#7C78BC"))
    posy(o, (0, 0, 0.38), (0.16, 0.16, 0.09), 30, 0, green=(("#5F8A55", "#9BBE86"), ("#6B9560", "#A9C98F")), lsize=(0.07, 0.12), low=0.0)
    o.done()


@asset
def JAR():
    """陶罐：一高一矮，一只盖着木盖，一只斜靠着。"""
    o = Obj("JAR")
    pot(o, (0, 0, 0), [(0.13, 0), (0.17, 0.05), (0.235, 0.22), (0.240, 0.34), (0.185, 0.48), (0.135, 0.53), (0.150, 0.575), (0.165, 0.585), (0.12, 0.588)], "#B9764E", "#8C6B57")
    pole(o, [(0, 0, 0.585), (0, 0, 0.612)], 0.158, "#A9814F", 14, "#C49B66", rough=0.01, caps=(1,))
    o.put(K.lathe([(0.02, 0.61), (0.026, 0.635), (0.004, 0.65)], 8), "wood", "#8A6A48", smooth=True)
    a = np.linspace(0, TAU, 17)
    rope(o, np.column_stack([0.147 * np.cos(a), 0.147 * np.sin(a), 0.535 + 0.006 * np.sin(3 * a)]), 0.011)
    pot(o, (0.36, -0.08, 0), [(0.09, 0), (0.12, 0.04), (0.165, 0.17), (0.155, 0.27), (0.105, 0.34), (0.125, 0.375), (0.10, 0.376)], "#7FA0A8", "#D7C9A8")
    tuft(o, 0.2, 0.12, 0, 0.12, 0.3, 11)
    tuft(o, -0.2, -0.1, 0, 0.1, 0.22, 8)
    o.done()


def staves(o, c, prof, n, cols, mat="wood"):
    """桶身：一条条桶板，板缝往里收一线。prof = [(半径, z)...]。"""
    g, pr = o.rng, np.asarray(prof, float)
    m = len(pr)
    for i in range(n):
        a = TAU * (i + np.array([0.02, 0.10, 0.90, 0.98])) / n
        d = np.array([0.965, 1.0, 1.0, 0.965])
        V = np.concatenate([np.stack([r * d * np.cos(a), r * d * np.sin(a), np.full(4, z + (g.normal(0, 0.004) if k in (0, m - 1) else 0))], 1) for k, (r, z) in enumerate(pr)])
        F = [(k * 4 + j, k * 4 + j + 1, k * 4 + j + 5, k * 4 + j + 4) for k in range(m - 1) for j in range(3)]
        u0 = g.uniform(0, 2, 2)
        uv = np.array([(V[q][2], (q % 4) * 0.03) for f in F for q in f]) + u0
        o.put(K.Piece(V, F, [0.6 if (j % 3) != 1 else 0.0 for j in range(len(F))], uv).move(*c), mat, cols[g.integers(len(cols))], 0.06, smooth=True)


def hoop(o, c, r, z, h=0.035, col="#5A6264", n=26):
    o.put(K.lathe([(r - 0.004, z - h / 2), (r + 0.008, z - h / 2), (r + 0.008, z + h / 2), (r - 0.004, z + h / 2)], n).move(*c), "metal", col, 0)


@asset
def BARREL():
    """雨水桶：半人高，里面有水，漂着两片花瓣。"""
    o = Obj("BARREL")
    pr = [(0.255, 0.0), (0.290, 0.18), (0.305, 0.40), (0.290, 0.62), (0.258, 0.80)]
    staves(o, (0, 0, 0), pr, 15, ("#A98357", "#9A764D", "#B58F62"))
    inner = K.lathe([(0.235, 0.62), (0.238, 0.80), (0.256, 0.801)], 15)
    inner.F = [f[::-1] for f in inner.F[:15]] + [f[::-1] for f in inner.F[15:]]
    o.put(inner, "wood", "#7C5F44", 0, smooth=True)
    for z, r in ((0.10, 0.276), (0.27, 0.300), (0.56, 0.297), (0.72, 0.274)):
        hoop(o, (0, 0, 0), r, z)
    o.put(disc((0, 0, 0.70), (0, 0, 1), 0.242, 16), "clay", "#5FA3B8", 0, smooth=True)
    o.put(disc((-0.05, -0.05, 0.703), (0, 0, 1), 0.12, 10, o.rng, rough=0.15), "clay", "#B7DCE4", 0, smooth=True)
    for x, y, a in ((0.08, -0.06, 0.4), (-0.09, 0.08, 2.0), (0.02, 0.12, 4.0)):
        o.put(aim(leaf(0.035, 0.026, 0.2, 0.2, 1, 0.8, 0.3), (x, y, 0.708), (cos(a), sin(a), 0.05)), "leaf", "#F6CBD6", smooth=True)
    for a in (0.6, 2.1, 3.6, 5.0):
        tuft(o, 0.29 * cos(a), 0.29 * sin(a), 0, 0.09, o.rng.uniform(0.18, 0.3), 8)
    o.done()
    box("BARREL", 1, (0, 0, 0.4), (0.26, 0.26, 0.42))


@asset
def MILKCAN():
    """奶桶两只：锡皮，一高一矮，盖子带提环。"""
    o = Obj("MILKCAN")
    for x, y, s, a in ((0, 0, 1.0, 0.3), (0.38, 0.10, 0.82, 1.2)):
        pr = np.array([(0.165, 0.0), (0.172, 0.015), (0.172, 0.36), (0.165, 0.38), (0.105, 0.47), (0.098, 0.50), (0.098, 0.535), (0.122, 0.545), (0.122, 0.575), (0.085, 0.60), (0.02, 0.612), (0.004, 0.613)]) * s
        o.put(K.lathe(pr, 20, o.rng, 0.004).move(x, y, 0), "metal", "#C3CBCB" if s == 1 else "#B2BDC0", 0, smooth=True)
        for z in (0.06, 0.34):
            hoop(o, (x, y, 0), 0.173 * s, z * s, 0.018 * s, "#A5AFB1", 20)
        for q in (0, math.pi):
            d = np.array([cos(a + q), sin(a + q), 0])
            P = np.array([d * 0.16 + [0, 0, 0.385], d * 0.215 + [0, 0, 0.42], d * 0.20 + [0, 0, 0.485], d * 0.103 + [0, 0, 0.50]]) * s + [x, y, 0]
            o.put(K.tube(curve(P, 7), 0.0095 * s, 6), "metal", "#8E989B", 0, smooth=True)
        t = np.linspace(0, math.pi, 8)
        o.put(K.tube(np.column_stack([0.045 * np.cos(t), 0 * t, 0.60 + 0.045 * np.sin(t)]) * s + [x, y, 0], 0.007 * s, 5), "metal", "#8E989B", 0, smooth=True)
    tuft(o, 0.2, 0.18, 0, 0.12, 0.28, 10)
    tuft(o, 0.18, -0.12, 0, 0.09, 0.2, 7)
    o.done(sharp=35)
    box("MILKCAN", 1, (0.19, 0.05, 0.28), (0.34, 0.17, 0.3), 0.2)


def hive(name, cols):
    """蜂箱：两层箱子错开一点叠着，前面踏板和巢门，坡顶压一块石头。"""
    o = Obj(name)
    g = o.rng
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(o, (sx * 0.19, sy * 0.17, -0.25), (sx * 0.185, sy * 0.165, 0.27), 0.05, 0.05, "#8A6A48", up=(0, 1, 0), segs=1)
    beam(o, (-0.27, 0, 0.27), (0.27, 0, 0.27), 0.54, 0.035, "#9A764D", segs=1)
    z = 0.29
    for k, h in enumerate((0.24, 0.21)):
        o.put(K.plank(g, 0.47, 0.44, h, 0.012, 1, 0.002, 0.004).move(-0.235, 0, 0).box_uv(g, along="x").turn(0, 0, g.normal(0, 0.03)).move(g.normal(0, 0.006), 0, z + h / 2), "wood", cols[k], 0.02)
        beam(o, (-0.06, -0.226, z + h * 0.72), (0.06, -0.226, z + h * 0.72), 0.016, 0.026, "#6B5640", segs=1, warp=0, chip=0, bevel=0.004)
        z += h + 0.004
    o.put(slab([(-0.10, 0.0), (0.10, 0.0), (0.09, 0.026), (-0.09, 0.026)], 0.01, 0.002).move(0, -0.222, 0.30), "wood", "#3A2C26", 0)
    beam(o, (-0.17, -0.29, 0.285), (0.17, -0.29, 0.285), 0.16, 0.018, "#B58F62", up=(0, -0.2, 1), segs=1)
    for s in (-1, 1):
        beam(o, (0, 0, z + 0.115), (s * 0.31, 0, z - 0.012), 0.58, 0.022, cols[2], up=(s * 0.4, 0, 1), segs=1, chip=0.008)
    for y in (-0.21, 0.21):
        o.put(slab([(-0.235, 0), (0.235, 0), (0.0, 0.095)], 0.024, 0.004).move(0, y, z), "wood", cols[1], 0)
    p = K.stone(g, 0.20, 0.16, 0.10, n=2, corner=0.5).turn(0, 0.2, 0.6).move(0.08, 0.03, z + 0.135)
    o.put(p, "stone", mossy(o, p, "#B7A78B", 0.4), smooth=True)
    for a in (0.7, 2.4, 3.9, 5.5):
        tuft(o, 0.27 * cos(a), 0.25 * sin(a), 0, 0.12, g.uniform(0.24, 0.40), 11)
    posy(o, (0.40, 0.05, 0.07), (0.18, 0.15, 0.17), 30, 10, ("#C9B4E2", "#F7EFE0"), fsize=(0.026, 0.036))
    o.done()
    box(name, 1, (0, 0, 0.5), (0.27, 0.27, 0.5))


@asset
def HIVE_A():
    hive("HIVE_A", ("#EBD7A0", "#F1E7CC", "#7E8F86"))


@asset
def HIVE_B():
    hive("HIVE_B", ("#9FBEC6", "#EBD7A0", "#B4684C"))


@asset
def CART():
    """手推车装着花：两只辐条轮，车斗里几团花挤着往外垂。"""
    o = Obj("CART")
    g = o.rng
    wz, wr = 0.40, 0.40
    for s in (-1, 1):
        y = s * 0.43
        M = K.rot(math.pi / 2, 0, 0)
        rim = K.lathe([(wr - 0.055, -0.026), (wr - 0.006, -0.026), (wr, 0), (wr - 0.006, 0.026), (wr - 0.055, 0.026), (wr - 0.055, -0.026)], 22, g, 0.004).turn(M)
        o.put(rim.move(0.12, y, wz), "wood", "#8C6746", 0)
        o.put(K.lathe([(wr - 0.004, -0.018), (wr + 0.008, -0.018), (wr + 0.008, 0.018), (wr - 0.004, 0.018)], 22).turn(M).move(0.12, y, wz), "metal", "#5A6264", 0)
        for i in range(9):
            a = TAU * i / 9 + 0.2
            beam(o, (0.12 + 0.05 * cos(a), y, wz + 0.05 * sin(a)), (0.12 + (wr - 0.045) * cos(a), y, wz + (wr - 0.045) * sin(a)), 0.026, 0.030, "#B08A5C", up=(0, 1, 0), segs=1, warp=0.001, chip=0)
        o.put(K.lathe([(0.055, -0.06), (0.062, -0.045), (0.062, 0.045), (0.055, 0.06), (0.03, 0.075), (0.004, 0.076)], 12).turn(-s * math.pi / 2, 0, 0).move(0.12, y, wz), "wood", "#8C6746", 0, smooth=True)
    pole(o, [(0.12, -0.46, wz), (0.12, 0.46, wz)], 0.024, "#7E6143", 7)
    zb = 0.50
    for k in range(5):
        beam(o, (-0.62, -0.26 + 0.13 * k, zb), (0.62, -0.26 + 0.13 * k, zb), 0.125, 0.026, OLDWOOD[k % 4], segs=2, warp=0.003)
    for s in (-1, 1):
        beam(o, (0.72, s * 0.31, zb - 0.045), (-1.32, s * 0.27, zb + 0.10), 0.055, 0.060, "#96754F", segs=4, warp=0.004)
        pole(o, [(-1.26, s * 0.272, zb + 0.095), (-1.48, s * 0.268, zb + 0.115)], 0.022, "#C29A6B", 7)
        for k in range(2):
            beam(o, (-0.66, s * (0.335 + 0.03 * k), zb + 0.08 + 0.135 * k), (0.66, s * (0.335 + 0.03 * k), zb + 0.085 + 0.135 * k), 0.022, 0.125, OLDWOOD[(k + s) % 4], up=(0, -0.2 * s, 1), segs=2, warp=0.003)
        for x in (-0.56, 0.0, 0.56):
            beam(o, (x, s * 0.352, zb - 0.02), (x, s * 0.392, zb + 0.30), 0.045, 0.024, "#80664B", up=(0, s, 0), segs=1)
        beam(o, (-0.60, s * 0.27, zb + 0.03), (-0.66, s * 0.28, -0.05), 0.05, 0.05, "#80664B", up=(1, 0, 0), segs=1)
    for x in (-0.65, 0.65):
        for k in range(2):
            beam(o, (x, -0.34, zb + 0.08 + 0.135 * k), (x, 0.34, zb + 0.085 + 0.135 * k), 0.022, 0.125, OLDWOOD[k], segs=1)
    o.put(boxpiece(1.24, 0.62, 0.14).move(0, 0, zb + 0.12), "clay", "#6B4A34", 0)
    heads = (((-0.40, -0.10, 0.30), (0.27, 0.27, 0.21), ("#F0A6B8", "#F7C6D0", "#E98BA2"), 25, 5, (0.040, 0.056)), ((0.02, 0.08, 0.34), (0.27, 0.27, 0.24), ("#FBF6E8", "#FBF6E8", "#F6E9A8"), 26, 6, (0.038, 0.052)),
             ((0.42, -0.08, 0.30), (0.27, 0.27, 0.21), ("#EFB13E", "#F3C766", "#E98F4A"), 22, 5, (0.040, 0.054)), ((-0.12, -0.24, 0.24), (0.20, 0.17, 0.15), ("#9C94D6", "#B9B2E6"), 14, 5, (0.030, 0.040)))
    for c, r, pal, n, pet, fs in heads:
        posy(o, (c[0], c[1], zb + c[2] - 0.05), r, 50, n, pal, fsize=fs, petals=pet, seg=1, sway=0.025, lsize=(0.09, 0.14))
    for i in range(14):
        a = g.uniform(0, TAU)
        spike(o, (0.32 + 0.12 * cos(a), 0.18 + 0.08 * sin(a), zb + 0.3), (0.2 * cos(a), 0.2 * sin(a) + 0.12, 1), g.uniform(0.28, 0.42), ("#8E86C8", "#A79BD8"))
    for x in (-0.3, 0.15, 0.45):                                                       # 垂到车帮外的枝叶
        vine(o, [(x, -0.33, zb + 0.30), (x + 0.03, -0.42, zb + 0.26), (x + 0.02, -0.44, zb + 0.08), (x - 0.03, -0.42, zb - 0.06)], 12, (0.06, 0.09))
    for x, y in ((-0.66, -0.3), (-0.62, 0.3), (0.2, -0.46), (0.05, 0.48)):
        tuft(o, x, y, 0, 0.11, g.uniform(0.2, 0.32), 9)
    o.done(dist=0.4)
    box("CART", 1, (0.05, 0, 0.5), (0.7, 0.42, 0.5))


# ---------------------------------------------------------------------------- 菜畦
@asset
def BED():
    """一垄菜地：3.6 m 长的土垄，两侧往下斜进地里，表面有土块。"""
    o = Obj("BED")
    g = o.rng

    def fn(u, v):
        q = 2 * v - 1
        x = (u - 0.5) * 3.6 * (1 + 0.02 * np.sin(v * 9))
        y = q * (0.46 + 0.03 * np.sin(u * 19) + 0.02 * np.sin(u * 47))
        e = np.minimum(1, (0.5 - np.abs(u - 0.5)) * 14)
        z = -0.22 + (0.36 + 0.03 * K.perlin(u * 14, v * 4, 3)) * np.clip(1 - np.abs(q) ** 3.2, 0, 1) ** 0.6 * (0.25 + 0.75 * e)
        return np.stack([x, y, z], 1)
    p = K.sheet(fn, 30, 8, 3.6, 0.9)
    k = K.perlin(p.V[:, 0] * 2.1, p.V[:, 1] * 3.0, 8)[:, None]
    o.put(p, "clay", tint("clay", "#8F6847") * (1 + 0.45 * k), smooth=True)
    for _ in range(34):
        s = g.uniform(0.04, 0.10)
        x, y = g.uniform(-1.7, 1.7), g.normal(0, 0.26)
        q = K.stone(g, s * 1.3, s, s * 0.8, n=1, corner=0.6, rough=0.08).turn(0, 0, g.uniform(0, 3)).move(x, y, 0.115 - 0.32 * abs(y) ** 1.7)
        o.put(q, "clay", "#9C7350", 0.10, smooth=True)
    for x in np.linspace(-1.6, 1.6, 7):
        tuft(o, x + g.normal(0, 0.1), g.choice([-1, 1]) * 0.47, 0, 0.10, g.uniform(0.12, 0.22), 6)
    o.done(strength=0.7)


@asset
def CABBAGE():
    """卷心菜：外叶摊开带浅脉，里面一层层抱成球。"""
    o = Obj("CABBAGE")
    g = o.rng
    o.put(K.stone(g, 0.20, 0.20, 0.18, n=2, corner=0.95, rough=0.04, cuts=0).move(0, 0, 0.12), "leaf", "#BFDB8C", 0, smooth=True)
    for ring, (n, L, up, z, c) in enumerate(((8, 0.28, 0.22, 0.03, ("#4F8F4E", "#79B05A")), (7, 0.22, 0.75, 0.045, ("#69A653", "#97C763")), (6, 0.17, 1.6, 0.06, ("#8FC162", "#BADB82")))):
        for i in range(n):
            a = TAU * (i + 0.5 * ring) / n + g.normal(0, 0.12)
            e = np.array([cos(a), sin(a), 0])
            lf = leaf(L * g.uniform(0.9, 1.1), L * 0.98, (0.7, -0.5, -1.0)[ring], 0.22, 4, 0.62, 0.35)
            lf.V[:, 2] += 0.012 * np.sin(lf.V[:, 1] * 70) * (np.abs(lf.V[:, 1]) > 0.02)                # 波浪叶边
            col = grad("leaf", lf, c[1], c[0], g, 0.05, p=0.8)
            mid = np.abs(lf.V[:, 1:2]) < 0.004
            col = np.where(mid, tint("leaf", "#C6DF9A"), col)
            aim(lf, e * 0.035 + [0, 0, z], e + [0, 0, up], [0, 0, 1])
            o.put(lf, "leaf", col, smooth=True, nrm=np.broadcast_to(e * 0.5 + [0, 0, 0.9], lf.V.shape))
    o.done(dist=0.25, strength=1.3)


@asset
def CARROT():
    """胡萝卜：露出一点橙色肩头，羽状叶往上散开。"""
    o = Obj("CARROT")
    g = o.rng
    o.put(K.lathe([(0.030, -0.04), (0.036, 0.02), (0.026, 0.045), (0.004, 0.05)], 8), "clay", "#E0803A", 0, smooth=True)
    for i in range(9):
        a = TAU * i / 9 + g.normal(0, 0.2)
        e, L = np.array([cos(a), sin(a), 0]), g.uniform(0.24, 0.36)
        st = curve([(0, 0, 0.04), e * 0.05 + [0, 0, L * 0.6], e * g.uniform(0.12, 0.20) + [0, 0, L]], 6)
        o.put(K.tube(st, np.linspace(0.005, 0.002, 7), 3, caps=False), "leaf", "#7FAE4A", 0, smooth=True, sway=0.03 * np.repeat(np.linspace(0, 1, 7), 3))
        for k in range(2, 7):
            for s in (-1, 1):
                d = unit(np.cross(e, [0, 0, 1]) * s + e * 0.35 + [0, 0, 0.55])
                lf = leaf(0.115 * (1.25 - 0.11 * k), 0.056, 0.5, 0.2, 1, 0.8, 0.15)
                aim(lf, st[k], d, e * 0.3 + [0, 0, 1])
                o.put(lf, "leaf", ("#6BA93C", "#84BE4A", "#9ACB58")[g.integers(3)], 0.05, smooth=True, sway=0.03 * k / 6, nrm=np.broadcast_to(e * 0.6 + [0, 0, 1], lf.V.shape))
    o.done(dist=0.2)


@asset
def SUNFLOWER():
    """向日葵：花盘朝 -Y、略低头，两圈花瓣，心形大叶。"""
    o = Obj("SUNFLOWER")
    g = o.rng
    st = curve([(0, 0.02, -0.05), (0.03, 0.03, 0.7), (-0.01, 0.04, 1.35), (0, -0.03, 1.66)], 12)

    def sw(z):
        return 0.12 * np.clip(np.asarray(z) / 1.7, 0, 1) ** 1.6
    t = K.tube(st, np.linspace(0.024, 0.016, 13), 7, g, 0.04)
    o.put(t, "leaf", "#6F9E42", 0, smooth=True, sway=sw(t.V[:, 2]))
    for i in range(7):
        a, k = 2.4 * i + 0.3, 2 + i
        e, L = np.array([cos(a), sin(a), 0]), 0.36 - 0.022 * i
        lf = leaf(L, L * 0.86, 1.15, 0.16, 5, 0.56, 0.0)
        col = grad("leaf", lf, "#5C9438", "#9AC752", g, 0.05)
        aim(lf, st[k], e + [0, 0, 0.55])
        o.put(lf, "leaf", col, smooth=True, sway=sw(st[k][2]) + 0.02, nrm=np.broadcast_to(e * 0.45 + [0, 0, 1], lf.V.shape))
    c, n = st[-1] + [0, -0.03, 0.02], unit(np.array([0, -1, -0.12]))
    M, s1 = K.frame(n), float(sw(1.7))
    for ring, (m, L, lift, cc) in enumerate(((15, 0.150, -0.10, "#E8A62E"), (15, 0.128, 0.22, "#F6C53C"))):
        for i in range(m):
            a = TAU * (i + 0.5 * ring) / m + g.normal(0, 0.05)
            d = M[:, 1] * cos(a) + M[:, 2] * sin(a)
            lf = leaf(L * g.uniform(0.9, 1.1), 0.052, 0.3 * g.normal(), 0.2, 2, 0.75, 0.05)
            aim(lf, c + d * 0.082 + n * 0.012 * ring, d + n * lift, n)
            o.put(lf, "leaf", cc, 0.05, smooth=True, sway=s1, nrm=np.broadcast_to(n + 0.3 * d + [0, 0, 0.3], lf.V.shape))
    for r, z, cc in ((0.100, 0.018, "#8A5A2E"), (0.062, 0.030, "#5E3E26")):
        o.put(disc(c + n * z, n, r, 14, g, dome=0.012, rough=0.03), "clay", cc, 0, smooth=True, sway=s1)
    o.put(disc(c - n * 0.012, -n, 0.085, 10, dome=0.03), "leaf", "#6F9E42", 0, smooth=True, sway=s1)
    o.done(dist=0.25)


@asset
def CAN():
    """浇水壶。"""
    o = Obj("CAN")
    o.put(K.lathe([(0.115, 0), (0.120, 0.01), (0.112, 0.20), (0.116, 0.212), (0.10, 0.215)], 16), "metal", "#7FA79A", 0, smooth=True)
    o.put(disc((0, 0, 0.17), (0, 0, 1), 0.108, 14), "clay", "#5FA3B8", 0)
    o.put(K.tube([(0.10, 0, 0.05), (0.20, 0, 0.14), (0.30, 0, 0.27)], [0.026, 0.018, 0.014], 8, caps=False), "metal", "#7FA79A", 0, smooth=True)
    o.put(K.lathe([(0.014, 0), (0.042, 0.045), (0.002, 0.052)], 10).turn(0, 0.72, 0).move(0.295, 0, 0.265), "metal", "#A9C6BC", 0, smooth=True)
    t = np.linspace(-0.3, 2.7, 10)
    o.put(K.tube(np.column_stack([-0.04 - 0.12 * np.cos(t), 0 * t, 0.17 + 0.15 * np.sin(t)]), 0.009, 6), "metal", "#5F8379", 0, smooth=True)
    o.done(sharp=35)


# ---------------------------------------------------------------------------- 码头与小船（z = 0 是水面）
DECK = 0.56


@asset
def PIER():
    """小木码头：伸向 -Y，横铺旧木板，圆木桩高低不齐，尽头一根桩上挂着提灯。"""
    o = Obj("PIER")
    g, y = o.rng, 1.95
    k = 0
    while y > -6.85:
        w = g.uniform(0.17, 0.235)
        e = g.normal(0, 0.035, 2)
        beam(o, (-0.88 + e[0], y - w / 2, DECK - 0.022 + g.normal(0, 0.004)), (0.88 + e[1], y - w / 2 + g.normal(0, 0.008), DECK - 0.022 + g.normal(0, 0.004)), w * 0.94, 0.044, ("#B7986F", "#A98B66", "#C2A47B", "#A8957B")[g.integers(4)], segs=2, warp=0.004, chip=0.02, bevel=0.009)
        y, k = y - w, k + 1
    for x in (-0.62, 0.62):
        beam(o, (x, 2.0, DECK - 0.10), (x, -6.75, DECK - 0.10), 0.10, 0.12, "#7E6143", segs=5, warp=0.004)
    for i, yy in enumerate((0.7, -1.2, -3.1, -5.0, -6.62)):
        beam(o, (-0.95, yy + 0.11, DECK - 0.20), (0.95, yy + 0.11, DECK - 0.20), 0.09, 0.11, "#6F5640", segs=1)
        for s in (-1, 1):
            h = {(-1, 4): 2.52, (1, 3): 1.12, (-1, 1): 1.06, (1, 0): 1.00, (1, 4): 1.10}.get((s, i), DECK + 0.06 + g.uniform(0, 0.06))
            x = s * 0.97
            pole(o, [(x + s * 0.05, yy, -2.4), (x, yy, 0.2), (x + g.normal(0, 0.012), yy + g.normal(0, 0.012), h)], [0.095, 0.088, 0.078], "#8B6F52", 9, "#CDB187", rough=0.045, n=7)
            wet = K.tube([(x + s * 0.012, yy, -0.20), (x + s * 0.004, yy, 0.09)], 0.094, 9, g, 0.05, caps=False)
            o.put(wet, "wood", "#5F6B4E", 0.05, smooth=True)                         # 水线一圈青苔
    for s, i0, yy0, i1, yy1 in ((1, 0, 0.7, 3, -5.0), (1, 3, -5.0, 4, -6.62)):          # 右侧桩间的粗绳
        rope(o, [(s * 0.97, yy0, 0.94), (s * 1.0, (yy0 + yy1) / 2, 0.70 if yy0 > 0 else 0.86), (s * 0.97, yy1, 1.00)], 0.020, "#C7AE7C", 6, n=14)
    for z in (0.90, 0.94, 0.98):
        a = np.linspace(0, TAU, 12)
        rope(o, np.column_stack([0.97 + 0.098 * np.cos(a), -5.0 + 0.098 * np.sin(a), z + 0.008 * np.cos(a)]), 0.018, "#C7AE7C", 5)
    a = np.linspace(0, TAU * 3.3, 44)                                                 # 盘着的绳子
    rope(o, np.column_stack([-0.55 + (0.11 + 0.012 * a / 2) * np.cos(a), -5.7 + (0.11 + 0.012 * a / 2) * np.sin(a), DECK + 0.02 + 0.006 * a / TAU]), 0.017, "#CDB583", 5)
    pail(o, (0.55, -6.05, DECK), 0.13, 0.23, bail=-0.42)
    pole(o, [(-0.97, -6.62, 2.40), (-0.78, -6.72, 2.50), (-0.55, -6.85, 2.46)], [0.032, 0.022], "#84664A", 6, n=5)
    hook = (-0.62, -6.81, 2.38)
    rope(o, [(hook[0], hook[1], hook[2] + 0.09), hook], 0.007, "#4A5153")
    s = lantern(o, hook)
    for x, y in ((-0.98, 1.4), (0.98, 1.5), (-1.0, 0.85), (1.05, 0.95)):
        tuft(o, x, y, 0.42, 0.14, g.uniform(0.35, 0.55), 12)
    o.done(floor=False, dist=0.5)
    glass("PIER_GLASS", s, "PIER")
    walk("PIER", 1, [[(-0.9, -6.86, DECK), (0.9, -6.86, DECK), (0.9, 1.95, DECK), (-0.9, 1.95, DECK)], [(-0.9, 1.95, DECK), (0.9, 1.95, DECK), (0.9, 2.6, 0.2), (-0.9, 2.6, 0.2)]])
    box("PIER", 1, (-0.97, -6.62, 1.5), (0.09, 0.09, 1.1))
    mark("lantern", "PIER", (hook[0], hook[1], hook[2] - 0.28))
    mark("seat", "PIER", (0.15, -6.72, DECK + 0.02), 0, label="坐在码头边")


@asset
def BOAT():
    """小木船：叠板船身、一道旧红漆，两条横坐板，一对桨搁在船里。船头朝 -Y，缆绳绕在左前方的桩上。"""
    o = Obj("BOAT")
    g = o.rng
    ys, ye = 1.52, -1.78

    def hull(t, s, off=0.0):
        """t 船尾→船头，s 龙骨→船舷。"""
        b = (0.47 + 0.16 * np.sin(math.pi * np.clip(t * 0.95 + 0.10, 0, 1))) * np.sqrt(np.clip(1 - np.clip((t - 0.30) / 0.70, 0, 1) ** 2.4, 0, 1)) + 0.012
        zt = 0.32 + 0.05 * (1 - t) ** 2 + 0.25 * t ** 3
        zb = -0.18 + 0.03 * (1 - t) ** 2 + 0.24 * np.clip(t - 0.45, 0, 1) ** 2.2
        x = (b - off) * np.clip(s, 0, 1) ** 0.52
        return x, ys + (ye - ys) * t + 0.10 * s * np.clip(t - 0.8, 0, 1) * -2.0, zb + (zt - zb) * np.clip(s, 0, 1) ** 1.25 + off * 0.6 * (1 - s)
    ss = [0, 0.16, 0.34, 0.54, 0.76, 1.0]
    paint = ("#A97C50", "#B2855A", "#A97C50", "#E9DEC2", "#C2563C")
    for sd in (-1, 1):
        for k in range(5):
            for inner in (False, True):
                def fn(u, v, a=ss[k], b=ss[k + 1], inn=inner):
                    x, y, z = hull(u, a + (b - a) * v, 0.035 if inn else 0.0)
                    lap = 0.0 if inn else 0.016 * (1 - v)                               # 叠板：下沿往外翘一线
                    return np.stack([sd * (x + lap), y, z], 1)
                p = K.sheet(fn, 18, 1, 3.4, 0.14, flip=(sd > 0) != inner)
                p.uv = p.uv + g.uniform(0, 2, 2)
                o.put(p, "wood", "#C09566" if inner else paint[k], 0.04, smooth=True)
            if k:
                def lip(u, v, a=ss[k]):
                    x, y, z = hull(u, a)
                    return np.stack([sd * (x + 0.016 * v), y, z], 1)
                o.put(K.sheet(lip, 18, 1, 3.4, 0.02, flip=sd < 0), "wood", "#6F5138", 0, smooth=True)
        t = np.linspace(0, 1, 22)
        x, y, z = hull(t, 1.0)
        o.put(K.tube(np.column_stack([sd * x, y, z + 0.008]), 0.030, 7, g, 0.02), "wood", "#E9DEC2", 0.03, smooth=True)   # 船舷
    q = np.linspace(0, 1, 7)
    x, y, z = hull(np.zeros(7), q)
    poly = np.concatenate([np.column_stack([-x[::-1], z[::-1]]), np.column_stack([x[1:], z[1:]])])
    o.put(slab(poly, 0.036, 0.004).move(0, ys - 0.012, 0), "wood", "#C09566", 0)
    o.put(slab(poly, 0.024, 0.006).move(0, ys + 0.018, 0), "wood", "#C2563C", 0)
    beam(o, (0, ye - 0.16, 0.66), (0, ye + 0.06, 0.02), 0.055, 0.060, "#E9DEC2", up=(0, -1, 0.3), segs=2)
    for t in (0.14, 0.32, 0.50, 0.68, 0.84):                                            # 肋骨
        for sd in (-1, 1):
            x, y, z = hull(np.full(7, t), np.linspace(0, 0.97, 7), 0.045)
            o.put(K.tube(np.column_stack([sd * x, y, z + 0.004]), 0.016, 5), "wood", "#8C6746", 0.04, smooth=True)
    def half(t, z):
        """船身在高度 z 处的半宽（内壁）。"""
        q = np.linspace(0.02, 1, 60)
        x, _, h = hull(np.full(60, t), q, 0.035)
        return float(np.interp(z, h, x))
    zf = 0.075                                                                         # 铺板必须高过水面：河面是一张平面，会从船舱里穿过来
    ts = np.linspace(0.0, 0.90, 11)
    X = np.array([half(t, zf) for t in ts])
    for k in range(7):
        def board(u, v, k=k):
            t = 0.90 * u
            return np.stack([np.interp(t, ts, X) * (-1 + 2 * (k + 0.02 + 0.96 * v) / 7), ys + (ye - ys) * t - 0.02, zf + 0.004 * (k % 2) + 0 * u], 1)
        p = K.sheet(board, 10, 1, 3.0, 0.13)
        p.uv = p.uv + g.uniform(0, 2, 2)
        o.put(p, "wood", OLDWOOD[k % 4], 0.05)
    for yy in (0.72, -0.42):
        w = half((yy - ys) / (ye - ys), 0.215) - 0.005
        beam(o, (-w, yy, 0.225), (w, yy, 0.225), 0.25, 0.036, "#C9A06D", segs=2, warp=0.003, chip=0.0)
    for sd in (-1, 1):                                                                 # 桨
        a, b = np.array([sd * 0.13, -1.05, 0.31]), np.array([sd * 0.31, 0.90, 0.285])      # 桨叶朝船尾，船头太窄搁不下
        pole(o, [a, b], [0.020, 0.017], "#D3AE7A", 7)
        d = unit(b - a)
        o.put(aim(slab([(0, -0.055), (0.42, -0.075), (0.46, 0), (0.42, 0.075), (0, 0.055)], 0.022, 0.006).turn(math.pi / 2, 0, 0), b - d * 0.03, d), "wood", "#C2563C", 0)
        pole(o, [(sd * 0.60, 0.16, 0.30), (sd * 0.61, 0.16, 0.42)], 0.014, "#5A6264", 6, None, "metal")
    rope(o, [(0, ye - 0.05, 0.50), (-0.30, ye + 0.45, 0.42), (-0.60, ye + 0.85, 0.50), (-0.86, -0.72, 0.87)], 0.016, "#CDB583", 6, n=14)
    p = K.stone(g, 0.34, 0.26, 0.14, n=3, corner=0.8, rough=0.08, cuts=0).move(0.0, 0.72, 0.300)                        # 坐垫
    p.uv = fab_uv("blue", p.uv[:, 0], p.uv[:, 1])
    o.put(p, "cloth", np.ones(3), smooth=True)
    for k in range(len(o.V)):                                                          # 吃水浅一点，晃的时候水也漫不过铺板
        o.V[k] = o.V[k] + [0, 0, 0.05]
    o.done(floor=False, dist=0.4, props=dict(float=1))
    mark("boat", "BOAT", (0, 0.68, 0.42), 0)


# ---------------------------------------------------------------------------- 踏脚石、野餐、画架、阳伞
def step(name, sx, sy):
    o = Obj(name)
    g = o.rng
    p = K.stone(g, sx, sy, 0.24, n=3, corner=0.42, rough=0.05, cuts=3, skew=0.04).move(0, 0, -0.030)
    o.put(p, "stone", mossy(o, p, ROCK[g.integers(len(ROCK))], 0.18), smooth=True)
    for _ in range(4):
        a = g.uniform(0, TAU)
        tuft(o, sx * 0.50 * cos(a), sy * 0.50 * sin(a), 0, 0.07, g.uniform(0.12, 0.22), 6)
    o.done()


@asset
def STEP_A():
    step("STEP_A", 0.56, 0.44)


@asset
def STEP_B():
    step("STEP_B", 0.46, 0.42)


@asset
def STEP_C():
    step("STEP_C", 0.62, 0.38)


@asset
def PICNIC():
    """野餐布：红格布摊在草上，篮子、面包、苹果、奶酪、汽水瓶、草帽和一本翻开的书；旁边一截圆木当凳子。"""
    o = Obj("PICNIC")
    g = o.rng

    up = 0.09                                                                          # 布压在草尖上，离地一截

    def fn(u, v):
        x, y = (u - 0.5) * 2.0, (v - 0.5) * 1.8
        r = np.maximum(np.abs(u - 0.5), np.abs(v - 0.5)) * 2
        x, y = x + 0.04 * np.sin(v * 11), y + 0.05 * np.sin(u * 9 + 1)
        z = 0.075 + 0.020 * np.sin(u * 13 + 2 * v) * np.sin(v * 10) + 0.022 * r ** 8 * np.sin(u * 31 + v * 27) - 0.13 * r ** 12     # 四边垂进草里
        return np.stack([x, y, z], 1)
    p = K.sheet(fn, 26, 24)
    p.uv = fab_uv("red", p.uv[:, 0], p.uv[:, 1], 1.0, 1.0)
    o.put(p, "cloth", np.ones(3), smooth=True)
    basket(o, (0.48, 0.38, 0.08), 0.23, 0.22, "#B98D55", handle=True)
    c = K.stone(g, 0.40, 0.36, 0.13, n=3, corner=0.8, rough=0.08, cuts=0).move(0.48, 0.38, 0.31)
    c.uv = fab_uv("linen", c.uv[:, 0], c.uv[:, 1])
    o.put(c, "cloth", np.ones(3), smooth=True)
    for i, (x, a) in enumerate(((0.40, 0.4), (0.54, 0.7))):                               # 长面包
        P = np.array([(x, 0.30, 0.36), (x + 0.05, 0.36, 0.46), (x + 0.12, 0.42, 0.58)])
        o.put(K.tube(curve(P, 6), np.array([0.026, 0.036, 0.039, 0.039, 0.038, 0.034, 0.022]), 9, g, 0.03), "clay", "#D49A55", 0.05, smooth=True)
    o.put(K.lathe([(0.004, 0), (0.12, 0.004), (0.15, 0.020), (0.144, 0.022), (0.10, 0.010), (0.004, 0.010)], 20).move(-0.20, -0.12, 0.085), "clay", "#F2ECDC", 0, smooth=True)
    o.put(K.stone(g, 0.19, 0.13, 0.10, n=3, corner=0.7, rough=0.04, cuts=0).turn(0, 0, 0.5).move(-0.20, -0.12, 0.14), "clay", "#D49A55", 0, smooth=True)
    for x, y, c in ((0.18, -0.34, "#CF4A38"), (0.28, -0.26, "#D9663F"), (0.14, -0.22, "#C8D06A")):
        ap = K.lathe([(0.012, 0.0), (0.034, 0.008), (0.043, 0.036), (0.034, 0.066), (0.010, 0.062), (0.003, 0.056)], 12, g, 0.02)
        o.put(ap.move(x, y, 0.085), "clay", c, 0, smooth=True)
        o.put(K.tube([(x, y, 0.14), (x + 0.008, y, 0.165)], 0.003, 4), "wood", "#6B5038", 0)
    o.put(slab([(0, 0), (0.16, 0), (0.15, 0.07), (0, 0.075)], 0.09, 0.006).turn(0, 0, -0.5).move(-0.52, 0.10, 0.085), "clay", "#F0CE6E", 0)
    b = K.lathe([(0.034, 0), (0.038, 0.01), (0.038, 0.13), (0.016, 0.19), (0.014, 0.235), (0.018, 0.24), (0.016, 0.255), (0.003, 0.256)], 12)
    o.put(b.move(0.02, 0.42, 0.085), "clay", "#8FC4B4", 0, smooth=True)
    for s in (-1, 1):                                                                 # 翻开的书
        def page(u, v, s=s):
            return np.stack([s * u * 0.15, (v - 0.5) * 0.21, 0.022 * np.sin(math.pi * u ** 0.6) + 0.006], 1)
        o.put(K.sheet(page, 5, 1, 0.15, 0.2, flip=s < 0).turn(0, 0, 0.35).move(-0.45, -0.46, 0.085), "clay", "#F6EFDD", 0, smooth=True)
    o.put(boxpiece(0.32, 0.225, 0.008).turn(0, 0, 0.35).move(-0.45, -0.46, 0.086), "clay", "#4C8296", 0)
    hat = K.lathe([(0.215, 0.0), (0.20, 0.010), (0.115, 0.016), (0.105, 0.060), (0.075, 0.095), (0.004, 0.102)], 22, g, 0.012)
    o.put(hat.turn(0.06, -0.05, 0).move(0.62, -0.42, 0.09), "straw", "#E6C684", 0, smooth=True)
    o.put(K.lathe([(0.113, 0.016), (0.119, 0.020), (0.112, 0.042), (0.106, 0.044)], 22).turn(0.06, -0.05, 0).move(0.62, -0.42, 0.09), "leaf", "#C2563C", 0, smooth=True)
    for k in range(len(o.V)):                                                          # 布和布上的东西整体抬高
        o.V[k] = o.V[k] + [0, 0, up]
    pole(o, [(-0.62, 1.32, 0.18), (0.55, 1.28, 0.17)], [0.185, 0.175], "#7C6148", 12, "#DDB882", rough=0.035, n=4)      # 圆木凳
    for x, y in ((-0.7, 1.15), (0.6, 1.12), (0.0, 1.5), (-0.3, 1.1), (0.95, 0.8), (-1.0, -0.6)):
        tuft(o, x, y, 0, 0.12, g.uniform(0.2, 0.32), 9)
    o.done(dist=0.3, strength=0.8)
    box("PICNIC", 1, (-0.03, 1.30, 0.15), (0.6, 0.17, 0.2), -0.03)
    mark("seat", "PICNIC", (0.0, 1.22, 0.36), 0, label="树下坐坐")


@asset
def EASEL():
    """画架：三脚架上一幅刚画了一半的双峰；画者坐在 -Y 侧的小凳上，朝 +Y 看景。"""
    o = Obj("EASEL")
    g = o.rng
    top = np.array([0, 0.02, 1.62])
    for x, y in ((-0.36, -0.12), (0.36, -0.12)):
        beam(o, (x, y, -0.05), (x * 0.10, 0.0, 1.60), 0.036, 0.026, "#B98F5E", up=(0, -1, 0), segs=2, warp=0.002)
    beam(o, (0.0, 0.58, -0.05), top, 0.034, 0.026, "#A57D50", up=(0, 1, 0), segs=2)
    beam(o, (-0.36, -0.085, 0.72), (0.36, -0.085, 0.72), 0.075, 0.026, "#B98F5E", segs=1)
    beam(o, (-0.20, -0.035, 1.02), (0.20, -0.035, 1.02), 0.026, 0.026, "#A57D50", segs=1)
    M, c = K.rot(-0.13, 0, 0), np.array([0, -0.062, 1.02])
    o.put(boxpiece(0.74, 0.030, 0.56).turn(M).move(*c), "clay", "#EFE6D2", 0)
    q = K.Piece([(-0.36, -0.0165, -0.27), (0.36, -0.0165, -0.27), (0.36, -0.0165, 0.27), (-0.36, -0.0165, 0.27)], [(0, 1, 2, 3)], None, fab_uv("canvas", np.array([0, 1.0, 1.0, 0]), np.array([0.02, 0.02, 0.86, 0.86])))
    o.put(q.turn(M).move(*c), "cloth", np.ones(3))
    for i in range(4):
        beam(o, (-0.28 + 0.05 * i, -0.105, 0.742), (-0.25 + 0.05 * i, -0.125, 0.752), 0.008, 0.008, "#D3AE7A", segs=1, bevel=0.001) if i < 2 else None
    s = np.array([0.30, -0.86, 0])                                                      # 小凳
    o.put(K.lathe([(0.004, 0.395), (0.175, 0.395), (0.185, 0.41), (0.180, 0.432), (0.004, 0.436)], 16).move(*s), "wood", "#C49A66", 0)
    for a in (0.5, 2.6, 4.7):
        beam(o, s + [0.20 * cos(a), 0.20 * sin(a), -0.06], s + [0.10 * cos(a), 0.10 * sin(a), 0.40], 0.034, 0.034, "#A57D50", segs=1)
    b = np.array([-0.42, -0.72, 0])                                                      # 颜料箱
    o.put(K.plank(g, 0.36, 0.24, 0.085, 0.008, 1, 0, 0).move(-0.18, 0, 0).turn(0, 0, 0.25).move(b[0], b[1], 0.055), "wood", "#A57D50", 0)
    o.put(K.plank(g, 0.36, 0.24, 0.020, 0.005, 1, 0, 0).move(-0.18, 0, 0).turn(-1.25, 0, 0.25).move(b[0] - 0.045, b[1] + 0.16, 0.19), "wood", "#B98F5E", 0)
    for i, cc in enumerate(("#D9503F", "#F0C23C", "#4FA6D2", "#6BAC27", "#F6EFDD", "#8E86C8")):
        u = K.rot(0, 0, 0.25) @ np.array([-0.13 + 0.052 * i, -0.02 + 0.03 * (i % 2), 0.102])
        o.put(K.stone(g, 0.034, 0.075, 0.020, n=1, corner=0.7, rough=0.02, cuts=0).turn(0, 0, 0.25 + g.normal(0, 0.2)).move(*(b + u)), "clay", cc, 0, smooth=True)
    for x, y in ((-0.38, -0.12), (0.4, -0.1), (0.02, 0.6), (0.36, -1.05), (-0.62, -0.7)):
        tuft(o, x, y, 0, 0.10, g.uniform(0.18, 0.32), 9)
    o.done(dist=0.35)
    box("EASEL", 1, (0, 0.05, 0.7), (0.30, 0.18, 0.75))
    mark("seat", "EASEL", (s[0], s[1], 0.44), math.pi, label="坐下看双峰")


@asset
def PARASOL():
    """浅色阳伞：白布伞面，八根伞骨，伞沿一圈浅蓝，斜插在草坡上。"""
    o = Obj("PARASOL")
    g = o.rng
    M = K.rot(0.10, -0.24, 0)
    H, R = 2.12, 1.18

    def P(v):
        return np.asarray(v, float) @ M.T
    o.put(K.tube(P([(0, 0, -0.45), (0, 0, 1.0), (0, 0, H + 0.12)]), 0.021, 8), "wood", "#C79A66", 0, smooth=True)
    o.put(K.lathe([(0.030, H + 0.03), (0.034, H + 0.06), (0.010, H + 0.16), (0.003, H + 0.18)], 8).turn(M), "wood", "#8A6A48", 0, smooth=True)

    def dome(r, a, lift=0.0):
        """伞面高度：两根伞骨之间往下兜，边沿成小弧。"""
        s = np.abs(np.sin(4 * a))
        return H + lift - 0.50 * r ** 1.9 - 0.055 * s * r ** 2, r * R * (1 - 0.045 * s * r ** 3)
    n = 8
    for k in range(n):
        for inner in (False, True):
            def fn(u, v, k=k, inn=inner):
                a = TAU * (k + u) / n
                z, r = dome(0.02 + 0.98 * v, a - 0.0, -0.012 if inn else 0.0)
                return P(np.stack([r * np.cos(a), r * np.sin(a), z], 1))
            q = K.sheet(fn, 6, 8, flip=not inner)
            uv = q.uv.copy()
            q.uv = fab_uv("linen", uv[:, 0] * 0.9, uv[:, 1])
            sw = 0.03 * np.linalg.norm(q.V[:, :2] - P([[0, 0, H]])[0, :2], axis=1)
            o.put(q, "cloth", np.array([1.0, 0.985, 0.95]) if not inner else np.array([0.90, 0.92, 0.94]), smooth=True, sway=sw)

        def hem(u, v, k=k):
            a = TAU * (k + u) / n
            z, r = dome(np.ones_like(u), a)
            return P(np.stack([(r + 0.002) * np.cos(a), (r + 0.002) * np.sin(a), z - v * (0.085 + 0.030 * np.abs(np.sin(8 * a)))], 1))
        q = K.sheet(hem, 12, 1, flip=False)
        q.uv = fab_uv("blue", q.uv[:, 0] * 0.9, 0.30 + 0.12 * q.uv[:, 1])
        o.put(q, "cloth", np.ones(3), smooth=True, sway=0.036)
        a = TAU * k / n
        rib = [(r * cos(a), r * sin(a), z - 0.022) for z, r in (dome(t, a) for t in np.linspace(0.02, 1.0, 6))]
        o.put(K.tube(P(rib), 0.0065, 4), "wood", "#B98F5E", 0, smooth=True, sway=0.02)
        z, r = dome(0.55, a)
        o.put(K.tube(P([(0.02 * cos(a), 0.02 * sin(a), H - 0.55), (r * cos(a), r * sin(a), z - 0.025)]), 0.005, 4), "wood", "#B98F5E", 0, smooth=True)
    tuft(o, 0, 0, 0, 0.12, 0.32, 13)
    o.done(dist=0.5, strength=0.6)
    box("PARASOL", 1, (0, 0, 0.8), (0.05, 0.05, 1.0))


# ---------------------------------------------------------------------------- 铜钟、风向标、纸风车
BELL_Z = 1.98


@asset
def BELLSTAND():
    """村口铜钟架：两根粗柱夹一根横梁，小木瓦顶，脚下石墩。BELL 绕横梁摆。"""
    o = Obj("BELLSTAND")
    g = o.rng
    for s in (-1, 1):
        x = s * 0.72
        beam(o, (x + s * 0.06, 0, -0.5), (x - s * 0.02, 0, 2.36), 0.15, 0.14, "#96754F", up=(0, 1, 0), segs=5, warp=0.007, bevel=0.020)
        for q in (-1, 1):
            beam(o, (x + s * 0.02, q * 0.46, -0.1), (x, q * 0.05, 0.92), 0.085, 0.080, "#80664B", segs=1)
            p = K.stone(g, 0.36, 0.34, 0.26, n=2, corner=0.40, rough=0.05).turn(0, 0, g.uniform(-0.2, 0.2)).move(x + s * 0.02, q * 0.46, 0.06)
            o.put(p, "stone", mossy(o, p, rockcol(g, s, q), 0.6), smooth=True)
        p = K.stone(g, 0.44, 0.42, 0.30, n=2, corner=0.38, rough=0.05).move(x + s * 0.04, 0, 0.08)
        o.put(p, "stone", mossy(o, p, "#C4B08C", 0.5), smooth=True)
        beam(o, (x - s * 0.04, 0, 1.72), (x - s * 0.36, 0, 2.05), 0.075, 0.07, "#8F7050", segs=1)
        beam(o, (x - s * 0.02, -0.46, 2.30), (x - s * 0.02, 0.46, 2.30), 0.09, 0.09, "#7E6143", segs=1)
        for q in (-1, 1):
            beam(o, (x - s * 0.02, q * 0.56, 2.27), (x - s * 0.02, 0, 2.72), 0.07, 0.06, "#7E6143", segs=1)
        tuft(o, x + s * 0.28, -0.12, 0, 0.13, 0.36, 13)
        tuft(o, x + s * 0.1, 0.62, 0, 0.12, 0.28, 10)
        tuft(o, x - s * 0.05, -0.68, 0, 0.12, 0.3, 11)
    beam(o, (-0.92, 0, 2.12), (0.92, 0, 2.10), 0.13, 0.15, "#8A6A48", segs=4, warp=0.006, chip=0.02)
    beam(o, (-1.02, 0, 2.70), (1.02, 0, 2.69), 0.07, 0.09, "#7E6143", segs=3)
    roof(o, 1.05, 0.66, 2.78, 2.26, rows=4)
    posy(o, (1.02, -0.30, 0.08), (0.24, 0.20, 0.20), 40, 13, ("#F0B9C8", "#F9E1E6"), fsize=(0.030, 0.042))
    for x in (-0.05, 0.05):
        o.put(K.tube([(x, 0, 2.03), (x, 0, 1.955)], 0.014, 6), "metal", "#4A5153", 0, smooth=True)
    o.done()
    b = Obj("BELL")
    z = BELL_Z
    pr = np.array([(0.235, -0.47), (0.250, -0.455), (0.238, -0.42), (0.190, -0.30), (0.165, -0.18), (0.150, -0.10), (0.105, -0.055), (0.035, -0.045), (0.004, -0.044)])
    b.put(K.lathe(pr + [0, z], 24), "metal", "#C08A3E", 0, smooth=True)
    inn = K.lathe(np.array([(0.232, -0.468), (0.205, -0.40), (0.165, -0.28), (0.140, -0.13), (0.004, -0.10)]) + [0, z], 20)
    inn.F = [f[::-1] for f in inn.F]
    b.put(inn, "metal", "#6B4A2A", 0, smooth=True)
    for q, r in ((-0.40, 0.236), (-0.37, 0.223), (-0.125, 0.160)):
        a = np.linspace(0, TAU, 25)
        b.put(K.tube(np.column_stack([r * np.cos(a), r * np.sin(a), 0 * a + z + q]), 0.008, 5, caps=False), "metal", "#DDAE62", 0, smooth=True)
    a = np.linspace(0, TAU, 13)
    b.put(K.tube(np.column_stack([0.040 * np.cos(a), 0 * a, z - 0.012 + 0.040 * np.sin(a)]), 0.013, 6, caps=False), "metal", "#A9793F", 0, smooth=True)
    b.put(K.tube([(0, 0, z - 0.10), (0, 0, z - 0.46)], 0.010, 6), "metal", "#4A5153", 0, smooth=True)
    b.put(K.stone(b.rng, 0.075, 0.075, 0.085, n=2, corner=0.9, rough=0, cuts=0).move(0, 0, z - 0.48), "metal", "#6B5B4A", 0, smooth=True)
    rope(b, [(0, 0, z - 0.52), (0.006, 0, z - 0.72), (0, 0, z - 0.98)], 0.013, "#CDB583", 6, n=5)
    b.put(K.stone(b.rng, 0.055, 0.055, 0.075, n=2, corner=0.8, rough=0.05, cuts=0).move(0, 0, z - 1.0), "straw", "#C2563C", 0, smooth=True)
    b.done((0, 0, z), floor=False, strength=0.6, props=dict(of="BELLSTAND"))
    for i, s in enumerate((-1, 1)):
        box("BELLSTAND", i + 1, (s * 0.74, 0, 1.0), (0.16, 0.30, 1.2))
    mark("bell", "BELLSTAND", (0, -0.35, 1.2))


@asset
def VANEPOLE():
    """风向标：一根木杆，顶上铁件；VANE 是迎风飞的燕子和箭。"""
    o = Obj("VANEPOLE")
    g = o.rng
    H = 4.3
    pole(o, [(0.02, 0, -0.6), (0, 0.01, 1.6), (0.02, 0, 3.2), (0, 0, H)], [0.085, 0.072, 0.058, 0.046], "#96754F", 9, rough=0.04, n=10)
    o.put(K.lathe([(0.052, H - 0.10), (0.058, H - 0.05), (0.058, H), (0.02, H + 0.03), (0.012, H + 0.05)], 10), "metal", "#4A5153", 0, smooth=True)
    o.put(K.tube([(0, 0, H), (0, 0, H + 0.62)], 0.011, 6), "metal", "#4A5153", 0, smooth=True)
    for i in range(4):
        a = TAU * i / 4
        e = np.array([cos(a), sin(a), 0])
        o.put(K.tube([e * 0.01 + [0, 0, H + 0.16], e * 0.30 + [0, 0, H + 0.16]], 0.008, 5), "metal", "#4A5153", 0, smooth=True)
        o.put(K.stone(g, 0.05, 0.05, 0.05, n=1, corner=0.9, rough=0, cuts=0).move(*(e * 0.31 + [0, 0, H + 0.16])), "metal", "#C08A3E" if i == 1 else "#4A5153", 0, smooth=True)
    for i in range(6):
        a = TAU * i / 6 + g.normal(0, 0.15)
        q = g.uniform(0.2, 0.32)
        p = K.stone(g, q * 1.25, q, q * 0.85, n=2, corner=0.42, rough=0.05).turn(g.normal(0, 0.1), g.normal(0, 0.1), a + 1.57).move(0.21 * cos(a), 0.21 * sin(a), 0.04)
        o.put(p, "stone", mossy(o, p, rockcol(g, a, i), 0.55), smooth=True)
    for a in (0.4, 1.8, 3.0, 4.3, 5.6):
        tuft(o, 0.3 * cos(a), 0.3 * sin(a), 0, 0.11, g.uniform(0.24, 0.42), 10)
    o.done()
    v, z = Obj("VANE"), H + 0.46
    v.put(K.tube([(-0.52, 0, z), (0.50, 0, z)], 0.010, 6), "metal", "#4A5153", 0, smooth=True)
    v.put(slab([(-0.66, z), (-0.50, z - 0.062), (-0.535, z), (-0.50, z + 0.062)], 0.014, 0.003), "metal", "#C08A3E", 0)
    v.put(slab([(0.34, z - 0.004), (0.44, z - 0.075), (0.60, z - 0.095), (0.54, z), (0.60, z + 0.095), (0.44, z + 0.075)], 0.012, 0.003), "metal", "#4A5153", 0)
    zz = z + 0.17
    v.put(K.tube([(0, 0, z), (0, 0, zz)], 0.009, 6), "metal", "#4A5153", 0, smooth=True)
    body = [(-0.235, 0.030), (-0.17, 0.0), (-0.05, -0.030), (0.09, -0.012), (0.30, -0.075), (0.17, 0.012), (0.34, 0.040), (0.10, 0.045), (0.02, 0.060), (0.15, 0.245), (-0.04, 0.105), (-0.11, 0.070), (-0.175, 0.068)]
    v.put(slab(np.array(body) + [0, zz], 0.022, 0.004), "metal", "#3F5A66", 0)
    v.put(slab(np.array([(-0.165, 0.004), (-0.05, -0.026), (0.03, -0.010), (-0.06, 0.018), (-0.15, 0.022)]) + [0, zz], 0.028, 0.004), "metal", "#EADFC6", 0)
    v.done((0, 0, H), floor=False, strength=0.4, props=dict(of="VANEPOLE", vane=1))
    box("VANEPOLE", 1, (0, 0, 1.0), (0.12, 0.12, 1.4))


def pinwheel(name, a, b):
    """纸风车：竹签上一只折纸风轮（PINHEAD_*），绕局部 Y 转。"""
    o = Obj(name)
    o.put(K.tube([(0, 0.012, -0.12), (0.004, 0.012, 0.5), (0, 0.012, 1.02)], 0.0085, 6, o.rng, 0.03), "wood", "#D3AE7A", 0, smooth=True)
    tuft(o, 0, 0, 0, 0.06, 0.2, 6)
    o.done()
    h, z = Obj("PINHEAD_" + name[-1]), 0.96
    r = 0.165
    for k in range(4):
        M = K.rot(0, TAU * k / 4, 0)

        def fn(u, v):
            """一瓣：外缘从角上折回花心，纸面鼓起来。"""
            x = r * u * (0.16 + 0.84 * (1 - v) ** 0.8)
            q = r * u * (0.98 * np.sin(math.pi * 0.5 * v) ** 0.9 * (1 - 0.35 * v))
            return np.stack([x, -0.010 - 0.055 * np.sin(math.pi * v) * u ** 1.2 - 0.012 * v, q], 1)
        p = K.sheet(fn, 5, 6, 0.16, 0.16)
        col = np.where((p.V[:, 1:2] < -0.045), tint("leaf", b), tint("leaf", a))
        h.put(p.turn(M).move(0, 0, z), "leaf", col, smooth=True)
    h.put(K.lathe([(0.004, -0.03), (0.014, -0.022), (0.018, -0.008), (0.012, 0.0)], 8).turn(-math.pi / 2, 0, 0).move(0, -0.03, z), "metal", "#E2A63A", 0, smooth=True)
    h.done((0, 0, z), floor=False, strength=0.5, props=dict(of=name, spin=11.0, axis="y", wind=1))


@asset
def PIN_A():
    pinwheel("PIN_A", "#E2654C", "#F7E6C8")


@asset
def PIN_B():
    pinwheel("PIN_B", "#5E9FC4", "#F7E6C8")


@asset
def PIN_C():
    pinwheel("PIN_C", "#EDB840", "#F2EAD6")


for fn in ASSETS:
    if not ONLY or fn.__name__.startswith(ONLY):
        fn()
X.export("props", COLL)
