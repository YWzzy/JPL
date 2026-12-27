"""《风过青湾》M4 主角：背着手工风翼的金发少年。建模、骨骼、权重、贴图，导出资产包 hero。

    Blender -b --factory-startup --python-exit-code 1 --python m4_hero.py

头、脸和头发照 头像精修/头像_精修_2048.png 做（浅金短发、偏右分缝、露耳、琥珀色眼睛）；五官由网页端 hero.js 的 FACE 画。
身高 1.45 m，约 5.5 头身，正面朝 -Y，原点在两脚之间的地面。风翼在静止姿势里是完全展开的（冠状面上），收起由骨骼完成。
骨骼约定：每根骨头的局部坐标轴都与角色坐标轴平行（在 Blender 里看，骨头一律指向 +Y）。
  这样网页端写动作时，绕 X 就是前后摆、绕 Y 就是左右展、绕 Z 就是扭转，不用再换算每根骨头的朝向。
部件都用「一圈一圈的截面」放样；手和靴子先用椭球、圆管搭好，再融成一整块。权重按部件自己的参数算，不靠自动蒙皮。
"""
import importlib.util
import math
import os
import sys

import bpy
import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, X = K.load("m4_textures"), K.load("m4_export")
TAU, unit = K.TAU, K.unit

# ============================================================================ 配色（目标色，sRGB）
C = dict(skin="#FCDFC9", blush="#F2A98C", hair="#EFCD98", hair_dk="#CB9564", hair_lt="#FFEBC4",
         dress="#E3A32F", dress_dk="#C98420", collar="#FCF3DF", stocking="#F1E6CF", bloomer="#FDF6E6",
         boot="#80502F", boot_dk="#5E3A25", cuff="#A56F42", sole="#4B3226", lace="#EFDDB8",
         scarf="#E8604A", scarf_dk="#CC4A3A", stripe="#FBE9CF", pack="#74843F", pack_dk="#5D6C34", strap="#91603A",
         brass="#E0AC48", button="#8C5A36", sail="#FAEFD8", sail_dk="#EBD9B6", tip="#EC6A50", bamboo="#DDBB72", bamboo_dk="#B98F4C")

# ============================================================================ 骨架（关节位置，米）
A = math.radians(42)                                             # 静止姿势手臂离竖直 42°，肩部变形最匀
ARM = np.array([math.sin(A), 0, -math.cos(A)])
SH, UP, FO = np.array([0.100, 0.002, 1.066]), 0.192, 0.178       # 肩、上臂长、前臂长
WJ = [np.array(p) for p in ((0.112, 0.196, 1.078), (0.580, 0.196, 1.165), (1.080, 0.196, 1.185), (1.700, 0.196, 1.060))]
SK_Z = (0.850, 0.660, 0.455)
BONES = []                                                       # (名字, 父, 位置)
# 头按原尺寸搭好再整体收小：约 5.5 头身，正面比侧面窄。网页端 hero.js 的 HEAD 要和这里一致（高光、头上戴的东西靠它对位）
HEAD, HEAD0 = np.array([0.855, 0.915, 0.900]), np.array([0.0, 0.010, 1.178])


def fit(p, n=None):
    """把按原尺寸搭的头部件收到最终大小；n 是法线，一起换算。"""
    if isinstance(p, K.Piece):
        p.V = HEAD0 + (p.V - HEAD0) * HEAD
        return None if n is None else unit(n / HEAD)
    return HEAD0 + (np.asarray(p, float) - HEAD0) * HEAD


def bone(name, parent, p, roll=0.0):
    BONES.append((name, parent, np.asarray(p, float), roll))


def skirt_r(z):
    """罩衫在高度 z 处的（左右半宽, 前半深, 后半深）。"""
    zs = [0.440, 0.50, 0.60, 0.70, 0.80, 0.86, 0.90, 0.95, 1.00, 1.045, 1.075, 1.095, 1.110, 1.125]
    rx = [0.216, 0.206, 0.186, 0.163, 0.138, 0.119, 0.107, 0.109, 0.114, 0.116, 0.108, 0.088, 0.064, 0.050]
    rf = [0.190, 0.180, 0.161, 0.139, 0.115, 0.096, 0.086, 0.088, 0.089, 0.084, 0.074, 0.062, 0.052, 0.046]
    rb = [0.196, 0.186, 0.166, 0.144, 0.118, 0.096, 0.084, 0.085, 0.087, 0.084, 0.076, 0.066, 0.056, 0.050]
    return tuple(spl(zs, r, z) for r in (rx, rf, rb))


def spl(xs, ys, x):
    """过点的三次曲线（端点斜率取差分），比折线圆顺，又不会像高次多项式那样乱摆。"""
    xs, ys, x = np.asarray(xs, float), np.asarray(ys, float), np.asarray(x, float)
    m = np.gradient(ys, xs, axis=0)
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = np.clip((x - xs[i]) / h, 0, 1)
    if ys.ndim > 1:
        t, h = t[..., None], h[..., None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def make_bones():
    bone("root", None, (0, 0, 0))
    bone("hips", "root", (0, 0, 0.770))
    bone("spine", "hips", (0, 0, 0.880))
    bone("chest", "spine", (0, 0, 0.985))
    bone("neck", "chest", (0, 0.012, 1.105))
    bone("head", "neck", (0, 0.010, 1.180))
    for s, k in ((1, "L"), (-1, "R")):
        m = np.array([s, 1, 1])
        el, wr = SH + ARM * UP, SH + ARM * (UP + FO)
        bone("clav." + k, "chest", m * (0.028, 0.004, 1.072))
        bone("arm." + k, "clav." + k, m * SH)
        bone("fore." + k, "arm." + k, m * el)
        bone("hand." + k, "fore." + k, m * wr)
        bone("fing." + k, "hand." + k, m * (wr + ARM * 0.058))
        bone("thigh." + k, "hips", (s * 0.054, 0, 0.720))
        bone("shin." + k, "thigh." + k, (s * 0.054, 0, 0.395))
        bone("foot." + k, "shin." + k, (s * 0.054, 0, 0.075))
        bone("toe." + k, "foot." + k, (s * 0.058, -0.070, 0.022))
    for i in range(8):                                           # 裙摆：八个方向各两节，0 在正前
        a = i * math.pi / 4
        for j, z in enumerate(SK_Z[:2]):
            rx, rf, rb = skirt_r(z)
            bone("sk%d%s" % (i, "ab"[j]), "hips" if j == 0 else "sk%da" % i, (rx * math.sin(a), -(rf if math.cos(a) > 0 else rb) * math.cos(a), z))
    for s, k in ((1, "L"), (-1, "R")):
        for j in range(5):
            bone("sc%s%d" % (k, j + 1), "chest" if j == 0 else "sc%s%d" % (k, j), scarf_path(s, j * 0.145))
    bone("hairB", "head", fit((0, 0.105, 1.300)))
    bone("hairL", "head", fit((0.115, -0.010, 1.310)))
    bone("hairR", "head", fit((-0.115, -0.010, 1.310)))
    bone("ahoge", "head", fit((0.010, 0.046, 1.452)))
    for s, k in ((1, "L"), (-1, "R")):
        m = np.array([s, 1, 1])
        for j in range(3):
            bone("w%d.%s" % (j + 1, k), "chest" if j == 0 else "w%d.%s" % (j, k), m * WJ[j])
            d = WJ[j + 1] - WJ[j]
            for q in "ab":                                       # 帆布骨：原点在主杆上、局部 Z 垂直主杆。收翼时沿 Z 压扁；a、b 两组再前后错开，布就折成手风琴
                bone("s%d%s.%s" % (j + 1, q, k), "w%d.%s" % (j + 1, k), m * WJ[j], s * math.atan2(-d[2], d[0]))


def scarf_path(s, d):
    """围巾尾巴的静止走向：从后颈出发，越过背包上沿，再垂下来。d 为离起点的长度。"""
    P = np.array([(0.020, 0.078, 1.118), (0.030, 0.150, 1.125), (0.040, 0.215, 1.100), (0.046, 0.248, 1.040), (0.052, 0.256, 0.95), (0.060, 0.258, 0.74), (0.068, 0.258, 0.30)])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    p = spl(L, P, np.asarray(d, float))
    return p * np.array([s, 1, 1])


# ============================================================================ 攒件：几何 + 权重 + 法线
IDX = {}


def wt(n, **kw):
    """逐点权重。键里的双下划线代表点号：wt(n, thigh__L=...)。"""
    M = np.zeros((n, len(BONES)), np.float32)
    for k, v in kw.items():
        M[:, IDX[k.replace("__", ".")]] += np.broadcast_to(v, (n,))
    return M / np.maximum(M.sum(1, keepdims=True), 1e-6)


def swap_lr(M):
    """左右镜像后的权重。"""
    names = [b[0] for b in BONES]
    out = np.empty_like(M)
    for i, n in enumerate(names):
        k = n[:-1] + {"L": "R", "R": "L"}[n[-1]] if n.endswith((".L", ".R")) else {"hairL": "hairR", "hairR": "hairL"}.get(n, n)
        if n.startswith("sc") and n[2] in "LR":
            k = "sc" + {"L": "R", "R": "L"}[n[2]] + n[3:]
        if n.startswith("sk"):
            k = "sk%d%s" % ((8 - int(n[2])) % 8, n[3])
        out[:, IDX[k]] = M[:, i]
    return out


def vnormals(p):
    N = np.zeros_like(p.V)
    for k in (3, 4):
        F = np.array([f for f in p.F if len(f) == k])
        if len(F):
            a, b, c, d = p.V[F[:, 0]], p.V[F[:, 1]], p.V[F[:, 2]], p.V[F[:, -1]]
            n = np.cross(c - a, d - b) if k == 4 else np.cross(b - a, c - a)
            for j in range(k):
                np.add.at(N, F[:, j], n)
    return unit(N)


def mirror(p):
    q = K.Piece(p.V * [-1, 1, 1], [f[::-1] for f in p.F], p.wear.copy())
    if p.uv is not None:
        out, i = [], 0
        for f in p.F:
            out.append(p.uv[i:i + len(f)][::-1])
            i += len(f)
        q.uv = np.concatenate(out)
    return q


class Body:
    """一种材质一个网格。add 时同时交代颜色、权重和（可选）指定法线。"""

    def __init__(self):
        self.g, self.W, self.N, self.sway = K.Geo(), [], [], []

    def add(self, p, col, w, nrm=None, both=False, sway=0.0):
        n = len(p.V)
        nrm = vnormals(p) if nrm is None else nrm
        c = np.broadcast_to(np.asarray(col, float), (n, 3))
        self.g.add(p, c, smooth=True)
        self.W.append(w)
        self.N.append(nrm)
        self.sway.append(np.broadcast_to(np.asarray(sway, float), (n,)))
        if both:
            self.add(mirror(p), c, swap_lr(w), nrm * [-1, 1, 1], sway=sway)
        return self

    def build(self, name, coll, mat, rig, occ=0.8, dist=0.16):
        ob = self.g.to_object(name, coll, [mat])
        me, W = ob.data, np.concatenate(self.W)
        me.normals_split_custom_set_from_vertices(np.concatenate(self.N).tolist())
        for i, (b, *_) in enumerate(BONES):
            v = np.nonzero(W[:, i] > 0.004)[0]
            if len(v):
                g = ob.vertex_groups.new(name=b)
                for w in np.unique(np.round(W[v, i], 3)):
                    g.add(v[np.round(W[v, i], 3) == w].tolist(), float(w), "REPLACE")
        sw = np.concatenate(self.sway)
        if sw.max() > 0:
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", sw.astype(np.float32))
        ob.modifiers.new("骨架", "ARMATURE").object = rig
        ob["occ"], ob["dist"] = occ, dist
        return ob


# ============================================================================ 放样与融合
def rings(P, closed=True, cap=(False, False), col=None):
    """P (m, n, 3)：m 圈截面、每圈 n 点。UV 以米为单位，v 沿长度、u 绕圈。返回 Piece。"""
    m, n, _ = P.shape
    V = P.reshape(-1, 3)
    nj = n if closed else n - 1
    nx = np.roll(P, -1, 1)
    seg = np.linalg.norm(nx - P, axis=2).mean(0)
    u = np.r_[0, np.cumsum(seg)]
    v = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]
    F, uv = [], []
    for i in range(m - 1):
        for j in range(nj):
            j2 = (j + 1) % n
            F.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
            uv += [(u[j], v[i]), (u[j + 1], v[i]), (u[j + 1], v[i + 1]), (u[j], v[i + 1])]
    for e, i in ((cap[0], 0), (cap[1], m - 1)):
        if e:
            V = np.vstack([V, P[i].mean(0)])
            c = len(V) - 1
            for j in range(n):
                j2 = (j + 1) % n
                F.append((c, i * n + j2, i * n + j) if i == 0 else (c, i * n + j, i * n + j2))
                uv += [(u[j], v[i])] * 3
    p = K.Piece(V, F, None, np.asarray(uv))
    if cap[0] and cap[1]:                                        # 封口的件能算体积：体积为负说明里外翻了
        a = np.array([f[:3] for f in p.F])
        b = np.array([(f[0], f[2], f[3]) for f in p.F if len(f) == 4])
        vol = sum(np.einsum("ij,ij->i", V[q[:, 0]], np.cross(V[q[:, 1]], V[q[:, 2]])).sum() for q in (a, b) if len(q))
        if vol < 0:
            flip(p)
    return p


def flip(p):
    i, out = 0, []
    for f in p.F:
        out.append(p.uv[i:i + len(f)][::-1])
        i += len(f)
    p.F, p.uv = [f[::-1] for f in p.F], np.concatenate(out)
    return p


def sweep(path, rad, n=12, up=(0, -1, 0), sec=None, cap=(True, True), tw=0.0):
    """沿折线放样。rad (m,) 或 (m,2) = 两个方向的半径；sec(a) 返回截面 (n,2)，缺省为圆；tw 截面绕轴扭转（弧度，可逐圈）。"""
    P = np.asarray(path, float)
    m = len(P)
    R = np.asarray(rad, float)
    R = np.stack([R, R], 1) if R.ndim == 1 else R
    t = unit(np.gradient(P, axis=0))
    a = np.arange(n) * TAU / n
    q = np.stack([np.cos(a), np.sin(a)], 1) if sec is None else sec(a)
    out, sd = [], None
    tw = np.broadcast_to(tw, (m,))
    for i in range(m):
        u = np.asarray(up, float) if sd is None else sd
        sd = unit(u - (u @ t[i]) * t[i])
        b = np.cross(t[i], sd)
        c, s = math.cos(tw[i]), math.sin(tw[i])
        e1, e2 = sd * c + b * s, b * c - sd * s
        out.append(P[i] + q[:, :1] * R[i, 0] * e1 + q[:, 1:] * R[i, 1] * e2)
    return rings(np.array(out), cap=cap)


def ellipsoid(c, r, n=16, m=10, tilt=(0, 0, 0)):
    la = np.linspace(-math.pi / 2, math.pi / 2, m + 1)
    a = np.arange(n) * TAU / n
    P = np.stack([np.outer(np.cos(la), np.cos(a)) * r[0], np.outer(np.cos(la), np.sin(a)) * r[1], np.outer(np.sin(la), np.ones(n)) * r[2]], 2)
    P[0], P[-1] = P[0] * 0 + [0, 0, -r[2]], P[-1] * 0 + [0, 0, r[2]]
    p = rings(P[1:-1], cap=(True, True))
    p.V[-2:] = [[0, 0, -r[2]], [0, 0, r[2]]]
    return p.turn(*tilt).move(*c)


def fuse(pieces, voxel, it=6, ratio=0.35, factor=0.5):
    """几块实体融成一张连续的皮（体素重建 → 磨顺 → 减面）。用在手和靴子上，指缝和脚背的过渡靠它。"""
    V, F, n = [], [], 0
    for p in pieces:
        V.append(p.V)
        F += [tuple(i + n for i in f) for f in p.F]
        n += len(p.V)
    me = bpy.data.meshes.new("FUSE")
    me.from_pydata(np.concatenate(V).tolist(), [], F)
    ob = bpy.data.objects.new("FUSE", me)
    bpy.context.scene.collection.objects.link(ob)
    a = ob.modifiers.new("a", "REMESH")
    a.mode, a.voxel_size = "VOXEL", voxel
    b = ob.modifiers.new("b", "SMOOTH")
    b.factor, b.iterations = factor, it
    c = ob.modifiers.new("c", "DECIMATE")
    c.ratio = ratio
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    q = K.Piece([v.co[:] for v in ev.vertices], [tuple(f.vertices) for f in ev.polygons])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return q.box_uv()


def tint(key, base):
    return K.tint_of(C.get(key, key), base)


def mixc(a, b, t):
    t = np.clip(np.asarray(t, float), 0, 1)
    return np.asarray(a) * (1 - t[:, None]) + np.asarray(b) * t[:, None]


# ============================================================================ 贴图
def tex_cloth():
    """棉麻布：一格 0.6 m。大片水洗晕开，再压斜向干笔和稀疏的布纹；对比收窄，明暗交给三段光。"""
    def paint():
        p = K.Painter("TEX_M4_Hero_Cloth", 1024, 0.6, "#D9D3C8", seed=61)
        t = ["#DDD7CC", "#D9D3C8", "#D5CFC4", "#DBD4C7", "#D6D2CA"]
        p.strokes(90, (0.14, 0.34), (0.07, 0.18), t, ang=(1.2, 0.5), brush="wash", alpha=0.85, brk=(0.2, 0.8))
        p.strokes(420, (0.07, 0.20), (0.014, 0.034), t, ang=(1.35, 0.22), brush="dry", grain=0.05, jit=0.012)
        p.strokes(220, (0.05, 0.13), (0.010, 0.022), ["#DFD9CE", "#D2CCC1"], ang=(0.25, 0.25), brush="dry", grain=0.06, jit=0.012)
        p.strokes(140, (0.02, 0.06), (0.0012, 0.0022), ["#CDC6B9", "#CBC4B8", "#E4DED4"], ang=(1.4, 0.3), brush="line", brk=(0.1, 0.9))
        return p.render()
    return K.tex("TEX_M4_Hero_Cloth", paint)


def tex_hair():
    """发束：u 沿发丝。一格 0.40 × 0.20 m。长笔顺着发丝，几根深线和亮线，像蘸着颜色扫过去的。"""
    def paint():
        p = K.Painter("TEX_M4_Hero_Hair", (1024, 512), (0.40, 0.20), "#CFC6BA", seed=62)
        t = ["#D1C8BC", "#CFC6BA", "#CCC3B7", "#D0C7B9", "#CBC1B5"]
        p.strokes(46, (0.16, 0.36), (0.030, 0.060), t, ang=(0, 0.03), brush="wash", alpha=0.9, brk=(0.15, 0.85))
        p.strokes(130, (0.12, 0.32), (0.012, 0.030), t, ang=(0, 0.03), brush="flat", grain=0.05, jit=0.010)
        p.strokes(26, (0.10, 0.28), (0.004, 0.009), ["#D8CFC3", "#D5CBBD"], ang=(0, 0.03), brush="leaf", brk=(0.75, 1))
        p.strokes(22, (0.10, 0.30), (0.002, 0.005), ["#BFB5A8", "#C1B6A9"], ang=(0, 0.03), brush="line", brk=(0, 0.25))
        return p.render()
    return K.tex("TEX_M4_Hero_Hair", paint)


def tex_sail():
    """风翼的帆布：一格 0.8 m。比衣服粗的经纬、修补的淡色块、顺翼骨方向的长笔。"""
    def paint():
        p = K.Painter("TEX_M4_Hero_Sail", 1024, 0.8, "#DAD3C4", seed=63)
        t = ["#DFD8C9", "#DAD3C4", "#D5CDBE", "#DCD4C2", "#D7D1C4"]
        p.strokes(80, (0.2, 0.5), (0.08, 0.2), t, ang=(1.5, 0.3), brush="wash", alpha=0.85, brk=(0.2, 0.8))
        p.strokes(380, (0.12, 0.34), (0.014, 0.036), t, ang=(1.55, 0.10), brush="dry", grain=0.06, jit=0.014)
        p.strokes(150, (0.06, 0.18), (0.010, 0.020), ["#E2DBCD", "#D1C9B9"], ang=(0.02, 0.12), brush="dry", grain=0.06)
        p.strokes(120, (0.05, 0.16), (0.0014, 0.0026), ["#C8BFAE", "#E8E2D6"], ang=(1.55, 0.12), brush="line", brk=(0.1, 0.9))
        return p.render()
    return K.tex("TEX_M4_Hero_Sail", paint)


# ============================================================================ 头、脸、手
HC = np.array([0.0, 0.0, 1.300])


NF = 56                                                           # 头一圈的点数


def head_piece():
    """一圈圈水平截面叠出的头：额头圆、脸颊顺、下颌收。脸部网格加密，鼻子是真的鼓出来。"""
    z = [1.171, 1.176, 1.186, 1.200, 1.220, 1.244, 1.270, 1.300, 1.332, 1.365, 1.396, 1.418, 1.432, 1.437]
    rx = [0.004, 0.023, 0.0415, 0.0600, 0.0805, 0.0975, 0.1090, 0.1155, 0.1175, 0.110, 0.090, 0.064, 0.034, 0.004]
    yf = [-0.066, -0.0845, -0.0970, -0.1045, -0.1085, -0.111, -0.1115, -0.113, -0.1155, -0.108, -0.086, -0.060, -0.030, 0.0]
    yb = [-0.056, -0.034, -0.005, 0.028, 0.062, 0.090, 0.107, 0.118, 0.121, 0.112, 0.090, 0.064, 0.036, 0.004]
    zz = np.r_[1.171, 1.1725, spl([0, 0.12, 0.5, 0.88, 1], [1.176, 1.196, 1.295, 1.415, 1.4345], np.linspace(0, 1, 28)), 1.4365]
    t = np.arange(NF) * TAU / NF
    f = t - 0.55 * np.sin(t)                                      # 点往正面聚：鼻眼一带 4–5 mm 一格，后脑稀
    P = []
    for q in zz:
        a, b, c = spl(z, rx, q), spl(z, yf, q), spl(z, yb, q)
        yc = np.clip((b + c) / 2, -0.06, 0.0)
        x, yy = np.sin(f), np.cos(f)
        e = 0.92                                                  # 略方的截面，脸不会尖成鸡蛋
        x, k = np.sign(x) * np.abs(x) ** e, np.sign(yy) * np.abs(yy) ** e
        P.append(np.stack([a * x, np.where(k > 0, yc + (b - yc) * k, yc - (c - yc) * k), np.full(NF, q)], 1))
    p = rings(np.array(P), cap=(True, True))
    V = p.V
    U = np.stack([np.arctan2(V[:, 0], -V[:, 1] + 0.004) * 0.114, V[:, 2] - HC[2]], 1)      # 脸部坐标（米）：沿脸的弧长、离头心的高度
    front = V[:, 1] < -0.03
    x, zl = V[:, 0], V[:, 2]
    s = np.where(zl > 1.2545, 0.0150, 0.0076)                     # 鼻梁缓、鼻底收
    V[:, 1] -= front * 0.0086 * np.exp(-(x / 0.0082) ** 2 - ((zl - 1.2545) / s) ** 2)
    V[:, 2] += front * 0.0020 * np.exp(-(x / 0.008) ** 2 - ((zl - 1.2545) / 0.008) ** 2)
    ex = np.exp(-((np.abs(x) - 0.043) / 0.021) ** 2 - ((zl - 1.284) / 0.022) ** 2)
    V[:, 1] += front * 0.0030 * ex                                # 眼窝极浅地收一点
    V[:, 1] -= front * 0.0022 * np.exp(-(x / 0.012) ** 2 - ((zl - 1.221) / 0.007) ** 2)     # 嘴唇一点点前凸
    p.uv = np.concatenate([U[list(g)] for g in p.F])
    n = vnormals(p)
    soft = unit((V - [0, 0.012, 1.298]) / np.array([0.117, 0.118, 0.130]) ** 2)             # 用椭球法线，脸上只有一条干净的明暗交界
    k = np.where(front, 0.80, 0.4)[:, None]
    return p, unit(n * (1 - k) + soft * k)


def ear_piece():
    """左耳：蛋形的浅碟，耳轮卷边、耳甲凹下去、耳垂圆厚。返回 Piece 和逐点的泛红程度。"""
    n, rho = 28, np.array([0.0, 0.22, 0.42, 0.60, 0.74, 0.86, 0.95, 1.0, 0.97, 0.80])
    a = np.arange(n) * TAU / n                                    # 0 朝后，90° 朝上
    ry = np.where(np.sin(a) > 0, 0.0195, 0.0145) * (1 - 0.12 * np.maximum(0, -np.cos(a)))
    rz = np.where(np.sin(a) > 0, 0.0285, 0.0300)
    lobe = np.exp(-((np.sin(a) + 1) / 0.35) ** 2)                 # 耳垂那一段不凹
    front = sm(0.35, 0.95, -np.cos(a))                            # 贴脸的前缘：耳轮收平
    out, red = [], []
    for i, r in enumerate(rho):
        rim = np.exp(-((r - 0.90) / 0.10) ** 2) * (1 - 0.75 * front)
        h = 0.0020 + 0.0062 * rim - 0.0052 * np.exp(-(r / 0.52) ** 2) * (1 - 0.8 * lobe)
        if i >= 8:                                                # 背面收进头里
            h = np.full(n, [-0.004, -0.013][i - 8])
        y, z = ry * r * np.cos(a), rz * r * np.sin(a) - 0.0015
        anti = np.exp(-((y - 0.003 - 0.10 * z) / 0.0030) ** 2) * sm(-0.012, 0.004, z) * (r < 0.8)              # 对耳轮的一道脊
        out.append(np.stack([h + 0.0026 * anti, y, z], 1))
        red.append(np.clip(np.exp(-((r - 0.40) / 0.30) ** 2) * (1 - lobe) * (1 - 0.75 * anti), 0, 1) * (i < 8) * 0.62)
    p = rings(np.array(out), cap=(True, False))
    if vnormals(p)[n * 5, 0] < 0:
        flip(p)
    p.turn(0.10, 0.06, 0.34).move(0.1165, 0.014, 1.266)           # 上缘略后仰，后缘往外张
    return p, np.r_[np.concatenate(red), red[0].mean()]


def hand_piece():
    """左手。先按「手臂垂下、掌心朝大腿」搭：-Z 指尖方向，-X 掌心，-Y 拇指侧。再转到静止姿势。"""
    pcs = [ellipsoid((0, 0.000, -0.034), (0.0135, 0.0255, 0.036)), ellipsoid((0.001, 0.0, -0.006), (0.0145, 0.0175, 0.022)),
           ellipsoid((-0.004, -0.014, -0.026), (0.0115, 0.013, 0.022))]
    for y, L, r in ((-0.0185, 0.045, 0.0077), (-0.0062, 0.051, 0.0080), (0.0063, 0.047, 0.0077), (0.0180, 0.036, 0.0068)):
        k = np.linspace(0, 1, 6)
        path = np.stack([0.001 - 0.013 * k ** 2, y * (1 + 0.10 * k), -0.052 - L * k], 1)
        pcs.append(sweep(path, r * (1 - 0.18 * k), 10, up=(0, 1, 0)))
        pcs.append(ellipsoid(path[-1], (r * 0.82,) * 3, 10, 6))
    k = np.linspace(0, 1, 6)
    path = np.stack([-0.004 - 0.012 * k, -0.017 - 0.026 * np.sin(k * 1.35), -0.020 - 0.043 * k], 1)
    pcs += [sweep(path, 0.0092 * (1 - 0.18 * k), 10, up=(1, 0, 0)), ellipsoid(path[-1], (0.0077,) * 3, 10, 6)]
    p = fuse(pcs, 0.0028, 5, 0.16)
    p.V *= 1.10
    zl = p.V[:, 2].copy()
    p.turn(0, -A, 0)
    p.V += SH + ARM * (UP + FO)
    fing = sm(-0.050, -0.074, zl)
    w = wt(len(p.V), fore__L=sm(0.004, 0.024, zl), hand__L=(1 - sm(0.004, 0.024, zl)) * (1 - fing), fing__L=fing)
    return p, w


def arm_t(V):
    return (V - SH) @ ARM


def limb(path_t, rad, n=14):
    """沿静止手臂方向的一段圆管。"""
    P = SH + np.outer(path_t, ARM)
    return sweep(P, rad, n, up=(0, -1, 0))


def build_skin(b):
    white = np.ones(3)
    base = K.srgb("#FFFFFF")
    sk = tint("skin", base)
    p, n = head_piece()
    b.add(p, sk, wt(len(p.V), head=1.0), fit(p, n))
    off = np.array([5.0, 0.0])                                    # 不是脸的皮肤把 UV 挪开，免得画上五官
    q = sweep([(0, 0.006, 1.060), (0, 0.010, 1.10), (0, 0.010, 1.14), (0, 0.006, 1.180), (0, 0.004, 1.205)], [0.041, 0.0375, 0.036, 0.0375, 0.042], 18)
    q.uv = q.uv + off
    z = q.V[:, 2]
    b.add(q, sk, wt(len(z), chest=1 - sm(1.075, 1.11, z), neck=sm(1.075, 1.11, z) * (1 - sm(1.14, 1.185, z)), head=sm(1.14, 1.185, z)))
    t = np.array([0.120, 0.145, 0.170, 0.188, 0.206, 0.235, 0.270, 0.305, 0.340, 0.362, 0.378])
    q = limb(t, np.stack([[0.0300, 0.0300, 0.0292, 0.0284, 0.0282, 0.0292, 0.0288, 0.0258, 0.0222, 0.0202, 0.0196],
                          [0.0300, 0.0300, 0.0292, 0.0284, 0.0278, 0.0280, 0.0272, 0.0240, 0.0200, 0.0176, 0.0168]], 1), 16)
    q.uv = q.uv + off
    a = arm_t(q.V)
    e, h = sm(UP - 0.030, UP + 0.030, a), sm(UP + FO - 0.014, UP + FO + 0.010, a)
    b.add(q, sk, wt(len(a), arm__L=1 - e, fore__L=e * (1 - h), hand__L=h), both=True)
    q = limb(np.array([0.360, 0.3605, 0.364, 0.3675, 0.368]), np.array([0.0190, 0.0222, 0.0234, 0.0222, 0.0190]), 14)
    q.uv = q.uv + off
    b.add(q, tint("#C9553F", base), wt(len(q.V), fore__L=0.5, hand__L=0.5), both=True)
    q, w = hand_piece()
    q.uv = q.uv + off
    tips = sm(0.075, 0.115, arm_t(q.V) - UP - FO)
    b.add(q, mixc(np.broadcast_to(sk, (len(q.V), 3)), tint("#F6BFA0", base), tips * 0.6), w, both=True)
    p, c = ear_piece()
    p.uv = p.uv + off
    b.add(p, mixc(np.broadcast_to(sk, (len(p.V), 3)), tint("#E58F78", base), c), wt(len(p.V), head=1.0), fit(p, vnormals(p)), both=True)
    return white


# ============================================================================ 头发
def env(al, z, off=0.0):
    """头发的大轮廓：al 方位（0 正前，绕向左），z 高度。头顶蓬、耳上饱，往颈后收短贴住。"""
    zs = [1.130, 1.160, 1.190, 1.220, 1.255, 1.295, 1.335, 1.372, 1.405, 1.434, 1.454, 1.464]
    sx = [0.056, 0.062, 0.081, 0.105, 0.1265, 0.1390, 0.1430, 0.1360, 0.1165, 0.0865, 0.0505, 0.002]              # 左右
    bk = [0.045, 0.051, 0.064, 0.088, 0.1175, 0.1400, 0.1460, 0.1385, 0.1190, 0.0890, 0.0520, 0.002]              # 后
    fr = [0.070, 0.080, 0.096, 0.114, 0.1270, 0.1350, 0.1395, 0.1340, 0.1150, 0.0850, 0.0490, 0.002]              # 前
    z = np.asarray(z, float)
    x, y = spl(zs, sx, z) + off, np.where(np.cos(al) > 0, spl(zs, fr, z), spl(zs, bk, z)) + off
    return np.stack([x * np.sin(al), 0.012 - y * np.cos(al), z + 0 * x], -1)


def lock(keys, w, n=15, ns=7, bulge=0.24, root=0.40, tip=2.3):
    """一束头发。keys 是走向的控制点（方位角°, 高度, 离大轮廓多远），中段鼓、发梢收尖；w 最大宽度。"""
    k = np.array(keys, float)
    al, u = np.radians(k[:, 0]), np.r_[0, np.cumsum(np.linalg.norm(np.diff(env(np.radians(k[:, 0]), k[:, 1], k[:, 2]), axis=0), axis=1) + 0.004)]
    d = np.linspace(0, u[-1], 90)
    ang = spl(u, al, d)
    P = env(ang, spl(u, k[:, 1], d), spl(u, k[:, 2], d))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, 1, n) ** 0.92
    path = np.stack([np.interp(t * L[-1], L, P[:, i]) for i in range(3)], 1)
    a = np.interp(t * L[-1], L, ang)
    tan = unit(np.gradient(path, axis=0))
    nr = unit((path - [0.0, 0.012, 1.300]) * [1, 1, 0.85])
    nr = unit(nr - (nr * tan).sum(1)[:, None] * tan)
    bi = np.cross(tan, nr)
    hw = 0.5 * w * np.minimum(1, root + 1.5 * t) * (1 - t ** tip) ** 0.95
    hw[-1] = 0.0010
    s = np.linspace(-1, 1, ns)
    s2 = s[::-1][1:-1]
    out = []
    for i in range(n):
        ridge = (1 - s ** 2) * bulge * hw[i] + 0.0015
        o = path[i] + np.outer(s * hw[i], bi[i]) + np.outer(ridge - (s * hw[i]) ** 2 / 0.26, nr[i])
        q = path[i] + np.outer(s2 * hw[i], bi[i]) + np.outer(-0.35 * (1 - s2 ** 2) * bulge * hw[i] - (s2 * hw[i]) ** 2 / 0.26, nr[i])
        out.append(np.vstack([o, q]))
    p = rings(np.array(out), cap=(True, True))
    # 发丝方向作 u，让贴图的长笔顺着头发
    m = 2 * ns - 2
    uv = np.empty((len(p.V), 2))
    v0 = (al[0] * 0.37 + k[-1, 1] * 5.1 + w * 13.0) % 1.0
    for i in range(n):
        uv[i * m:(i + 1) * m] = np.stack([np.full(m, t[i] * L[-1] + v0), np.r_[s, s2] * hw[i] + v0 * 0.7], 1)
    uv[-2:] = uv[[0, (n - 1) * m]]
    p.uv = np.concatenate([uv[list(f)] for f in p.F])
    tt = np.r_[np.repeat(t, m), 0, 1]
    ss = np.r_[np.tile(np.r_[np.abs(s), np.abs(s2)], n), 0, 0]
    inner = np.r_[np.tile(np.r_[np.zeros(ns), np.ones(ns - 2)], n), 0, 0]
    return p, tt, ss, inner


def build_hair(b, base):
    rng = np.random.default_rng(12)
    c0, dk, lt = (tint(k, base) for k in ("hair", "hair_dk", "hair_lt"))
    # 贴头的发壳：只负责不露头皮。发际线前高后低，绕开耳朵
    al = np.arange(64) * TAU / 64
    zz = np.linspace(0, 1, 14)
    f = 0.5 + 0.5 * np.cos(al)
    low = np.interp(f, [0, 0.22, 0.32, 0.42, 0.52, 0.62, 0.76, 1.0], [1.160, 1.176, 1.214, 1.288, 1.296, 1.300, 1.348, 1.380])
    P = np.array([env(al, low + (1.4635 - low) * (1 - (1 - q) ** 1.7), -0.012) for q in zz])
    p = rings(P, cap=(False, True))
    p.uv = p.uv[:, ::-1]
    b.add(p, c0 * 0.60 + dk * 0.40, wt(len(p.V), head=1.0), fit(p, vnormals(p)))

    def put(keys, w, tone=0.0, bone_="hairB", soft=0.45, **kw):
        p, t, s, inner = lock(keys, w, **kw)
        # 上色：根部和两侧深、中段亮，内侧压暗，发束之间就分得开
        k = np.clip(0.45 * (1 - sm(0.0, 0.30, t)) + 0.50 * s ** 2.4 + 0.80 * inner + 0.45 * sm(0.62, 1.0, t), 0, 1)
        g = np.exp(-((t - 0.40) / 0.18) ** 2) * (1 - s ** 2) * (1 - inner)
        col = mixc(mixc(np.broadcast_to(c0 * (1 + tone), (len(t), 3)), dk, k), lt, g * 0.70)
        m = soft * sm(0.30, 1.0, t)
        n = vnormals(p)
        big = unit((p.V - [0, 0.012, 1.295]) * [1, 1, 0.9])
        k = np.where(inner > 0, 0.0, 0.72)[:, None]                        # 法线多半跟着大轮廓走：整头只有几块明暗，不是一缕一缕地闪
        b.add(p, col, wt(len(t), head=1.0) if bone_ == "head" else wt(len(t), **{"head": 1 - m, bone_: m}), fit(p, unit(n * (1 - k) + big * k)))

    Z0 = 1.4625
    # 后颈：一圈短发，贴着脖子收尖
    for i, x in enumerate((-62, -38, -13, 13, 38, 62)):
        put(((180 + x * 0.8, 1.330, -0.012), (180 + x, 1.262, -0.006), (180 + x * 0.96, 1.212, -0.002), (180 + x * 0.9, 1.166 + 0.010 * (i % 2) + 0.0002 * abs(x), 0.002)), 0.064, -0.14, soft=0.25)
    # 后脑主层：从发旋下来的大束，梢部外翘、长短错开
    for a0, a1, z1, w, fl in ((122, 134, 1.226, 0.086, 0.020), (142, 158, 1.206, 0.090, 0.012), (166, 180, 1.218, 0.092, 0.018), (192, 203, 1.202, 0.090, 0.012), (216, 227, 1.222, 0.088, 0.022)):
        d = a1 - a0
        put(((a0 - d, Z0, 0.0), (a0, 1.436, 0.004), (a0 + d * 0.6, 1.375, 0.007), (a1, 1.305, 0.006), (a1 + d * 0.2, 1.252, 0.004), (a1 + d * 0.5, z1, fl)), w, rng.uniform(-0.04, 0.04))
    # 上层：头顶散开的几束，梢部悬空，把后脑打得蓬松
    for a0, a1, z1, w, fl in ((108, 128, 1.300, 0.070, 0.026), (150, 166, 1.284, 0.080, 0.018), (188, 198, 1.306, 0.076, 0.022), (222, 236, 1.290, 0.074, 0.024)):
        d = a1 - a0
        put(((a0 - d, Z0, 0.002), (a0, 1.440, 0.010), (a0 + d * 0.7, 1.392, 0.015), (a1, 1.342, 0.015), (a1 + d * 0.4, z1, fl)), w, 0.05, soft=0.3)
    # 两侧：盖住耳朵上缘，下半只耳朵露出来。里面先垫一层，发束之间不露头皮
    for s, k, dz in ((1, "hairL", 0.0), (-1, "hairR", 0.004)):
        put(((s * 40, Z0, -0.006), (s * 60, 1.424, 0.000), (s * 76, 1.372, 0.002), (s * 88, 1.326, 0.001), (s * 94, 1.284, 0.000)), 0.100, -0.10, "head", tip=3.2)
        put(((s * 70, Z0, -0.004), (s * 92, 1.420, 0.001), (s * 108, 1.366, 0.003), (s * 118, 1.310, 0.002), (s * 124, 1.250, 0.002)), 0.100, -0.10, "head", tip=3.0)
        put(((s * 66, Z0, 0.0), (s * 88, 1.424, 0.007), (s * 103, 1.374, 0.012), (s * 112, 1.320, 0.011), (s * 117, 1.272, 0.010), (s * 123, 1.226 + dz, 0.021)), 0.092, -0.02, k)
        put(((s * 40, Z0, 0.0), (s * 62, 1.428, 0.009), (s * 78, 1.384, 0.014), (s * 90, 1.336, 0.014), (s * 96, 1.302, 0.014), (s * 101, 1.268 + dz, 0.021)), 0.084, 0.02, k)
    # 刘海：分缝略偏右，几大束斜着往两边带，压住眉梢、收在眼角外侧，长短错开
    put(((-24, Z0, 0.0), (-40, 1.431, 0.010), (-56, 1.388, 0.014), (-70, 1.340, 0.013), (-79, 1.298, 0.012), (-83, 1.262, 0.016)), 0.076, -0.03, "hairR", 0.35)
    put(((-16, Z0, 0.0), (-26, 1.433, 0.012), (-38, 1.393, 0.017), (-52, 1.346, 0.017), (-62, 1.300, 0.013), (-66, 1.244, 0.012)), 0.074, 0.02, "hairR", 0.25)
    put(((-12, Z0, 0.002), (-12, 1.434, 0.013), (-14, 1.396, 0.020), (-25, 1.350, 0.022), (-38, 1.304, 0.017), (-46, 1.260, 0.011)), 0.074, -0.01, "head")
    put(((-10, Z0, 0.004), (-8, 1.432, 0.019), (-8, 1.396, 0.027), (-14, 1.358, 0.029), (-22, 1.324, 0.024), (-27, 1.298, 0.017)), 0.038, 0.08, "head")
    put(((26, Z0, 0.0), (42, 1.431, 0.010), (57, 1.386, 0.014), (71, 1.338, 0.013), (80, 1.296, 0.012), (85, 1.256, 0.016)), 0.076, -0.03, "hairL", 0.35)
    put(((8, Z0, 0.0), (20, 1.433, 0.012), (34, 1.392, 0.017), (49, 1.344, 0.017), (59, 1.297, 0.013), (63, 1.236, 0.012)), 0.074, 0.02, "hairL", 0.25)
    put(((-7, Z0, 0.002), (-3, 1.434, 0.013), (2, 1.396, 0.020), (15, 1.351, 0.022), (30, 1.306, 0.017), (40, 1.264, 0.011)), 0.072, -0.01, "head")
    # 外翘的发梢：左边三撮、右后一撮，破一破圆轮廓
    for keys, w, tone in ((((12, Z0, 0.004), (30, 1.448, 0.018), (47, 1.426, 0.028), (62, 1.412, 0.052)), 0.044, 0.07), (((38, Z0, 0.002), (60, 1.432, 0.013), (76, 1.394, 0.021), (86, 1.366, 0.045)), 0.056, 0.05),
                          (((50, Z0, 0.002), (78, 1.414, 0.013), (96, 1.352, 0.019), (106, 1.306, 0.040)), 0.058, 0.06), (((-66, Z0, 0.002), (-92, 1.424, 0.013), (-110, 1.366, 0.019), (-120, 1.314, 0.038)), 0.058, 0.06),
                          (((-30, Z0, 0.002), (-54, 1.440, 0.012), (-74, 1.410, 0.018), (-90, 1.384, 0.034)), 0.050, 0.07)):
        put(keys, w, tone, "hairL" if keys[0][0] > 0 else "hairR", 0.3)
    # 头顶：一片往左翘起的发尖，旁边一弯拱起的小束。都留在发旋后面：泡汤时毛巾要平放在前半边头顶
    for P, r, tone in (([(-0.038, 0.056, 1.434), (-0.014, 0.050, 1.456), (0.012, 0.044, 1.474), (0.031, 0.038, 1.496), (0.041, 0.034, 1.519)], 0.0225, 0.03),
                       ([(-0.010, 0.060, 1.438), (0.014, 0.056, 1.455), (0.038, 0.050, 1.465), (0.062, 0.044, 1.479)], 0.0170, 0.0),
                       ([(0.004, 0.050, 1.440), (-0.020, 0.048, 1.468), (-0.048, 0.050, 1.474), (-0.072, 0.056, 1.458), (-0.090, 0.062, 1.428)], 0.0190, 0.02)):
        t = np.linspace(0, 1, 14)
        P = np.array(P)
        path = spl(np.linspace(0, 1, len(P)), P, t)
        k = np.minimum(1, 0.62 + 1.3 * t) * (1 - t ** 1.9) ** 0.9
        p = sweep(path, np.stack([r * k + 0.0006, 0.40 * r * k + 0.0005], 1), 10, up=(0.45, 0.9, 0))
        p.uv = p.uv[:, ::-1]
        q = np.r_[np.repeat(t, 10), 0, 1]
        e = np.r_[np.tile(np.abs(np.cos(np.arange(10) * TAU / 10)), 14), 0, 0]
        b.add(p, mixc(mixc(np.broadcast_to(c0 * (1 + tone), (len(q), 3)), dk, 0.5 * (1 - sm(0, 0.4, q)) + 0.35 * e ** 3), lt, sm(0.2, 0.8, q) * (1 - e ** 2) * 0.7),
              wt(len(q), head=1 - sm(0, 0.35, q), ahoge=sm(0, 0.35, q) + 1e-4), fit(p, vnormals(p)))


# ============================================================================ 衣服
def fold(a, z):
    """罩衫的褶：腰下是细密的抽褶，往下并成十来道宽褶。圆背、尖谷，像手画的衣纹。返回径向位移（米）。"""
    ph = 11 * a + 0.75 * np.sin(2 * a + 0.8) + 0.55 * np.sin(3 * a + 2.1) + 0.5 * np.sin(z * 7.0 + a)
    big = np.abs(np.sin(ph / 2)) ** 0.75 - 0.62
    k = np.clip((0.90 - z) / 0.45, 0, 1)
    g = np.sin(31 * a + 1.3 * np.sin(4 * a)) * np.exp(-((z - 0.868) / 0.030) ** 2)
    up = np.sin(17 * a + 2 * np.sin(a)) * np.exp(-((z - 1.000) / 0.030) ** 2)          # 育克下的抽褶
    return big * (0.006 * sm(0, 0.12, k) + 0.030 * k ** 1.15) + 0.0030 * g + 0.0016 * up


def dress_pt(a, z, off=0.0, folds=True):
    """罩衫表面上的一点：a 绕身方位（0 正前，绕向左），z 高度，off 往外让多少。带子、口袋、扣子都用它贴身。"""
    a, z = np.asarray(a, float), np.asarray(z, float)
    rx, rf, rb = skirt_r(z)
    r = off + (fold(a, z) if folds else 0)
    c = np.cos(a)
    return np.stack(np.broadcast_arrays((rx + r) * np.sin(a), -(np.where(c > 0, rf, rb) + r) * c, z), -1)


def dress_w(V):
    """罩衫权重：上身跟胸、脊、髋，肩头分一点给锁骨和上臂；腰以下交给裙骨（方位 × 上下 两向插值）。"""
    n = len(V)
    M = np.zeros((n, len(BONES)), np.float32)
    z, x = V[:, 2], np.abs(V[:, 0])
    a = np.arctan2(V[:, 0], -V[:, 1]) % TAU
    up = sm(0.955, 1.015, z)
    mid = sm(0.850, 0.905, z) * (1 - up)
    sh = sm(0.066, 0.112, x) * sm(0.985, 1.055, z)
    M[:, IDX["chest"]], M[:, IDX["spine"]] = up * (1 - 0.75 * sh), mid
    for s, k in ((1, "L"), (-1, "R")):
        q = (np.sign(V[:, 0]) == s) * up * sh
        M[:, IDX["clav." + k]] += q * 0.45
        M[:, IDX["arm." + k]] += q * 0.30
    low = 1 - up - mid
    sk = low * sm(0.870, 0.770, z)
    M[:, IDX["hips"]] += low - sk
    i = np.floor(a / (TAU / 8)).astype(int) % 8
    f = sm(0, 1, a / (TAU / 8) - np.floor(a / (TAU / 8)))
    dn = sm(0.715, 0.600, z)
    for j, wa in ((i, 1 - f), ((i + 1) % 8, f)):
        for q, wb in (("a", 1 - dn), ("b", dn)):
            for v in range(8):
                m = j == v
                M[m, IDX["sk%d%s" % (v, q)]] += (sk * wa * wb)[m]
    return M / np.maximum(M.sum(1, keepdims=True), 1e-6)


def band(pts, nrm, w, th, n=None, round_=0.35):
    """贴着表面走的扁带子：pts 路径，nrm 每点朝外方向，w 宽、th 厚。"""
    P, N = np.asarray(pts, float), unit(np.asarray(nrm, float))
    t = unit(np.gradient(P, axis=0))
    N = unit(N - (N * t).sum(1)[:, None] * t)
    B = np.cross(t, N)
    w, th = np.broadcast_to(w, (len(P),)), np.broadcast_to(th, (len(P),))
    sec = np.array([(-1, 0.0), (-0.92, 0.75), (-0.5, 1.0), (0, 1.05), (0.5, 1.0), (0.92, 0.75), (1, 0.0), (0, -0.15)])
    return rings(np.array([p + np.outer(sec[:, 0] * w[i] / 2, B[i]) + np.outer(sec[:, 1] * th[i], N[i]) for i, p in enumerate(P)]), cap=(True, True))


def surf_n(pts):
    """罩衫表面大致朝外的方向。"""
    P = np.asarray(pts, float)
    n = P * [1, 1.15, 0]
    n[:, 2] = np.where(P[:, 2] > 1.05, (P[:, 2] - 1.05) * 1.6, 0.0)
    return unit(n)


def build_cloth(b, base):
    rng = np.random.default_rng(5)
    c = {k: tint(k, base) for k in C}
    # ---- 罩衫：外层从领口到裙摆，翻边后内衬再上到腰
    n = 84
    a = np.arange(n) * TAU / n
    zo = np.r_[1.122, 1.110, 1.094, 1.074, 1.050, 1.030, np.linspace(1.008, 0.90, 6), np.linspace(0.884, 0.462, 15)]
    out = [dress_pt(a, z) for z in zo]
    hem = [dress_pt(a, 0.4505, 0.0015), dress_pt(a, 0.4465, -0.0015), dress_pt(a, 0.4505, -0.0050)]
    zi = np.linspace(0.50, 0.76, 3)
    P = np.array(out + hem + [dress_pt(a, z, -0.0065) for z in zi])
    p = flip(rings(P))
    m = len(P)
    rr = np.repeat(np.arange(m), n)
    zz = np.repeat(np.r_[zo, 0.4505, 0.4465, 0.4505, zi], n)
    f = np.clip(fold(np.tile(a, m), zz) / 0.018, -1, 1)
    k = np.clip(0.55 * np.clip(-f, 0, 1) * sm(0.92, 0.72, zz) + 0.45 * np.exp(-((zz - 0.880) / 0.018) ** 2), 0, 1)
    col = mixc(np.broadcast_to(c["dress"], (m * n, 3)), c["dress_dk"], k)
    col = mixc(col, tint("#F0BC52", base), np.clip(f, 0, 1) * 0.45 * sm(0.80, 0.55, zz) * (rr < len(zo)))
    col = np.where((rr >= len(zo) + 2)[:, None], tint("#A9691F", base), col)
    b.add(p, col, dress_w(p.V))
    # 裙摆上方两道压褶（塔克褶），手工衣服的味道；一圈细滚边
    for z, w in ((0.500, 0.0030), (0.518, 0.0022)):
        q = np.arange(n + 1) * TAU / n
        r = flip(rings(np.array([dress_pt(a, z + 0.004, 0.0004), dress_pt(a, z + 0.001, w + 0.0012), dress_pt(a, z - 0.003, w), dress_pt(a, z - 0.005, 0.0002)])))
        b.add(r, c["dress_dk"], dress_w(r.V))
    # 育克：胸前背后一道横缝，用细绳滚边
    q = np.linspace(0, TAU, 57)[:-1]
    ring = dress_pt(q, 1.018 + 0.006 * np.cos(2 * q), 0.0014)
    t = sweep(np.vstack([ring, ring[:1]]), np.full(57, 0.0030), 5, up=(0, 0, 1), cap=(False, False))
    b.add(t, c["dress_dk"], dress_w(t.V))
    # 腰带：窄皮带 + 小黄铜扣
    q = np.linspace(0, TAU, 65)[:-1]
    P = np.array([dress_pt(q, 0.893 + dz, o, False) for dz, o in ((-0.0125, 0.0005), (-0.0110, 0.0062), (0.0, 0.0070), (0.0110, 0.0062), (0.0125, 0.0005))])
    r = rings(P)
    b.add(r, mixc(np.broadcast_to(c["strap"], (len(r.V), 3)), c["boot_dk"], np.repeat([0.5, 0, 0, 0, 0.5], 64)), dress_w(r.V))
    ctr = dress_pt(0.0, 0.893, 0.0075, False)
    r = sweep([ctr + (x, 0, z) for x, z in ((-0.014, -0.0135), (0.014, -0.0135), (0.014, 0.0135), (-0.014, 0.0135), (-0.014, -0.0135))], np.full(5, 0.0026), 6, up=(0, -1, 0))
    b.add(r, c["brass"], wt(len(r.V), spine=1))
    for z in (0.998, 0.966, 0.934):                                # 前襟木扣
        r = ellipsoid(dress_pt(0.0, z, 0.003), (0.0072, 0.0036, 0.0072), 12, 6)
        b.add(r, c["button"], wt(len(r.V), chest=sm(0.955, 1.015, np.full(len(r.V), z)), spine=1 - sm(0.955, 1.015, np.full(len(r.V), z))))
    # 贴袋：右前裙片上一只，袋口翻边
    pa, pz = np.meshgrid(np.linspace(-0.92, -0.42, 9), np.linspace(0, 1, 8))
    bot = 0.628 + 0.016 * np.abs((pa + 0.67) / 0.25) ** 3
    V = dress_pt(pa.ravel(), (bot + (0.722 - bot) * pz).ravel(), 0.0055 - 0.0035 * (np.maximum(np.abs((pa + 0.67) / 0.25), 1 - 0 * pa * 0) > 0.99).ravel() * (np.abs((pa.ravel() + 0.67) / 0.25) > 0.99))
    F = [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(7) for j in range(8)]
    q = K.Piece(V, F)
    uv = np.stack([pa.ravel() * 0.15, V[:, 2]], 1)
    q.uv = np.concatenate([uv[list(f_)] for f_ in F])
    b.add(q, tint("#D8952A", base), dress_w(V))
    e = [dress_pt(x, 0.722, 0.0062) for x in np.linspace(-0.93, -0.41, 9)]
    r = band(e, surf_n(e), 0.016, 0.0035)
    b.add(r, c["collar"], dress_w(r.V))
    e = [dress_pt(x, 0.628 + 0.016 * abs((x + 0.67) / 0.25) ** 3 if abs(x + 0.67) < 0.249 else z, 0.0045) for x, z in [(-0.92, 0.718), (-0.92, 0.69), (-0.92, 0.665)] + [(x, 0) for x in np.linspace(-0.905, -0.435, 9)] + [(-0.42, 0.665), (-0.42, 0.69), (-0.42, 0.718)]]
    r = sweep(e, np.full(len(e), 0.0017), 5)
    b.add(r, c["dress_dk"], dress_w(r.V))
    # ---- 圆领：两片奶白，前后开口，边缘有厚度
    for s in (1, -1):
        u = np.linspace(0.05, math.pi - 0.05, 22)
        rows = []
        for q, dz in ((0, 0.0025), (0.35, 0.0052), (0.7, 0.0062), (0.94, 0.0060), (1.0, 0.0030), (0.93, 0.0006), (0.5, 0.0004)):
            round_ = 1 - 0.55 * np.exp(-(u / 0.22) ** 2) - 0.55 * np.exp(-((math.pi - u) / 0.22) ** 2)
            ext = q * round_
            z = 1.118 - ext * (0.047 + 0.010 * np.sin(u))
            rows.append(dress_pt(s * u, z, dz, False))
        r = rings(np.array(rows), closed=False)
        r = r if s > 0 else flip(r)
        b.add(flip(r), mixc(np.broadcast_to(c["collar"], (len(r.V), 3)), tint("#E3D3B4", base), np.repeat([0.5, 0.1, 0, 0, 0.3, 0.8, 1], 22)), dress_w(r.V))
    # ---- 袖子：泡泡袖收在肘上，奶白袖口
    t = np.array([-0.045, -0.030, -0.010, 0.012, 0.038, 0.066, 0.094, 0.120, 0.142, 0.156, 0.163])
    rad = np.array([0.030, 0.042, 0.051, 0.057, 0.0605, 0.0615, 0.0605, 0.0575, 0.050, 0.042, 0.0385])
    n2 = 29
    P = SH + np.outer(t, ARM)
    q = sweep(P, rad, n2, up=(0, -1, 0), cap=(False, False))
    V = q.V.reshape(len(t), n2, 3)
    aa = np.arange(n2) * TAU / n2
    for i, ti in enumerate(t):                                     # 袖山和袖口的抽褶
        d = V[i] - P[i]
        k = 0.05 * sm(0.07, 0.155, ti) + 0.030 * sm(0.05, 0.0, ti)
        V[i] = P[i] + d * (1 + k * np.sin(9 * aa + 1.3 * np.sin(2 * aa) + ti * 14))[:, None] + np.array([0, 0, -0.006]) * sm(0.02, 0.12, ti) * (1 - sm(0.13, 0.16, ti))
    q.V = V.reshape(-1, 3)
    at = arm_t(q.V)
    w = wt(len(at), chest=0.55 * (1 - sm(-0.045, -0.005, at)), clav__L=0.45 * (1 - sm(-0.045, -0.005, at)) + sm(-0.045, -0.005, at) * (1 - sm(-0.02, 0.045, at)), arm__L=sm(-0.02, 0.045, at))
    dk = np.tile(np.clip(-np.sin(9 * aa + 1.3 * np.sin(2 * aa)), 0, 1), len(t)) * np.repeat(0.5 * sm(0.09, 0.155, t) + 0.3 * sm(0.04, 0.0, t), n2)
    b.add(q, mixc(np.broadcast_to(c["dress"], (len(at), 3)), c["dress_dk"], dk), w, both=True)
    t = np.array([0.157, 0.158, 0.164, 0.176, 0.182, 0.183, 0.180, 0.160])
    q = limb(t, np.array([0.036, 0.0400, 0.0418, 0.0412, 0.0395, 0.0370, 0.0345, 0.0335]), 28)
    a2 = arm_t(q.V)
    b.add(q, c["collar"], wt(len(a2), arm__L=1 - 0.35 * sm(0.165, 0.190, a2), fore__L=0.35 * sm(0.165, 0.190, a2)), both=True)
    # ---- 长袜、灯笼裤
    z = np.array([0.745, 0.70, 0.64, 0.58, 0.52, 0.47, 0.435, 0.415, 0.397, 0.380, 0.358, 0.330, 0.295, 0.255, 0.215, 0.175, 0.140, 0.105])
    r1 = np.array([0.054, 0.056, 0.0550, 0.0525, 0.0490, 0.0455, 0.0425, 0.0412, 0.0405, 0.0398, 0.0395, 0.0402, 0.0400, 0.0378, 0.0342, 0.0308, 0.0290, 0.0285])
    yo = np.array([0, 0, 0, 0, -0.001, -0.002, -0.0035, -0.005, -0.0055, -0.0045, -0.001, 0.003, 0.0055, 0.0055, 0.004, 0.002, 0.001, 0])
    q = sweep(np.stack([0 * z + 0.054 + 0.003 * sm(0.72, 0.5, z) * 0, yo, z], 1), r1, 16)
    z2 = q.V[:, 2]
    e, h = sm(0.440, 0.350, z2), sm(0.112, 0.080, z2)
    col = mixc(np.broadcast_to(c["stocking"], (len(z2), 3)), tint("#E2CFAE", base), 0.5 * np.exp(-((z2 - 0.372) / 0.012) ** 2) * (q.V[:, 1] > 0) + 0.35 * np.exp(-((z2 - 0.215) / 0.02) ** 2))
    b.add(q, col, wt(len(z2), thigh__L=1 - e, shin__L=e * (1 - h), foot__L=h), both=True, sway=0.35 * sm(0.36, 0.42, z2))     # 衣料的 sway 借来存“深度退让”（分米）：腿贴着裙面时让裙子遮住它
    z = np.array([0.775, 0.740, 0.70, 0.65, 0.60, 0.56, 0.525, 0.500, 0.484, 0.474, 0.466, 0.456, 0.4525, 0.455, 0.470])
    r1 = np.array([0.044, 0.050, 0.0545, 0.0580, 0.0630, 0.0690, 0.0700, 0.0630, 0.0535, 0.0500, 0.0530, 0.0600, 0.0605, 0.0575, 0.0480])
    q = sweep(np.stack([0 * z + 0.058, 0 * z, z], 1), r1, 28, cap=(False, False))
    V = q.V.reshape(len(z), 28, 3)
    aa = np.arange(28) * TAU / 28
    for i, zi_ in enumerate(z):
        ctr = np.array([0.058, 0, zi_])
        k = 0.055 * sm(0.60, 0.50, zi_) + 0.03 * sm(0.475, 0.455, zi_)
        V[i] = ctr + (V[i] - ctr) * (1 + k * np.sin(7 * aa + 0.8 * np.sin(2 * aa)))[:, None]
    V[..., 0] = np.maximum(V[..., 0], 0.002)
    q.V = V.reshape(-1, 3)
    z2 = q.V[:, 2]
    hp = sm(0.690, 0.755, z2)
    b.add(q, mixc(np.broadcast_to(c["bloomer"], (len(z2), 3)), tint("#E6D6B6", base), np.exp(-((z2 - 0.476) / 0.007) ** 2)), wt(len(z2), hips=hp, thigh__L=1 - hp), both=True, sway=0.35)
    build_boots(b, c, base)
    build_scarf(b, c, base, rng)
    build_pack(b, c, base)


def build_boots(b, c, base):
    x0 = 0.056
    shaft = sweep([(x0, 0.004, z) for z in (0.215, 0.18, 0.14, 0.10, 0.060)], [0.0425, 0.0420, 0.0400, 0.0390, 0.0370], 18)
    up = fuse([shaft, ellipsoid((x0, 0.016, 0.046), (0.0345, 0.0385, 0.041)), ellipsoid((x0 + 0.001, -0.032, 0.046), (0.0335, 0.060, 0.036)),
               ellipsoid((x0 + 0.003, -0.086, 0.036), (0.0385, 0.046, 0.0315)), ellipsoid((x0, -0.022, 0.074), (0.0315, 0.040, 0.036))], 0.0056, 9, 0.14)
    up.V[:, 2] = np.maximum(up.V[:, 2], 0.012)
    y, z = up.V[:, 1], up.V[:, 2]

    def w(y, z):
        f = sm(0.155, 0.085, z)
        t = f * sm(-0.050, -0.088, y)
        return wt(len(y), shin__L=1 - f, foot__L=f - t, toe__L=t)
    dark = 0.55 * sm(0.050, 0.016, z) + 0.45 * np.exp(-((z - 0.105 - (y + 0.02) * 0.4) / 0.010) ** 2) * (y > -0.05) + 0.25 * sm(-0.098, -0.120, y)
    up.uv = up.uv * 0.8
    b.add(up, mixc(np.broadcast_to(c["boot"], (len(y), 3)), c["boot_dk"], dark), w(y, z), both=True)
    # 鞋底：脚印轮廓挤出一层，后跟另垫一块
    a = np.arange(28) * TAU / 28
    yy = -0.034 - 0.097 * np.cos(a)
    hw = spl([-0.131, -0.115, -0.085, -0.050, -0.010, 0.030, 0.055, 0.063], [0.012, 0.031, 0.0405, 0.037, 0.031, 0.033, 0.026, 0.010], yy)
    foot = np.stack([x0 + 0.002 * (yy < -0.05) + np.sign(np.sin(a)) * hw * np.abs(np.sin(a)) ** 0.25, yy], 1)
    ctr = foot.mean(0)
    P = np.array([np.column_stack([ctr + (foot - ctr) * k, np.full(28, zq)]) for zq, k in ((0.0, 0.95), (0.003, 1.0), (0.014, 1.02), (0.018, 0.99), (0.020, 0.90))])
    q = rings(P, cap=(True, True))
    b.add(q, c["sole"], w(q.V[:, 1], q.V[:, 2] * 0), both=True)
    # 翻下来的靴口
    q = sweep([(x0, 0.004, z) for z in (0.216, 0.2225, 0.219, 0.205, 0.188, 0.180, 0.183, 0.196)], [0.0385, 0.0430, 0.0475, 0.0500, 0.0500, 0.0475, 0.0440, 0.0425], 24, cap=(False, False))
    b.add(q, mixc(np.broadcast_to(c["cuff"], (len(q.V), 3)), c["boot_dk"], np.repeat([0.7, 0.2, 0, 0, 0.1, 0.5, 0.9, 1], 24)), wt(len(q.V), shin__L=1), both=True)
    # 鞋带三道 + 蝴蝶结
    for z, yq in ((0.150, -0.0385), (0.122, -0.0430), (0.098, -0.0560)):
        r = sweep([(x0 + x, yq + 9.0 * x * x, z + 0.10 * abs(x)) for x in np.linspace(-0.019, 0.019, 6)], np.full(6, 0.0027), 6)
        b.add(r, c["lace"], w(r.V[:, 1], r.V[:, 2]), both=True)
    for s in (1, -1):
        t = np.linspace(0, TAU, 12)
        r = sweep(np.stack([x0 + s * (0.002 + 0.0095 * (1 - np.cos(t))), -0.0415 - 0.004 * np.sin(t / 2), 0.153 - 0.0065 * np.sin(t) - 0.0045 * (1 - np.cos(t))], 1), np.full(12, 0.0021), 5)
        b.add(r, c["lace"], wt(len(r.V), shin__L=1), both=True)


def build_scarf(b, c, base, rng):
    NS, NA = 30, 12
    # 颈上两圈：下圈大而松，上圈斜压着，截面带拧出来的褶
    for R, z0, rt, tilt, ph, tone in ((0.0700, 1.1100, 0.0275, 0.15, 0.0, 0.10), (0.0600, 1.1400, 0.0245, -0.10, 2.0, 0.0)):
        t = np.arange(NS) * TAU / NS
        P = np.stack([R * 1.08 * np.sin(t), 0.008 - R * np.cos(t) - 0.004 * np.cos(t), z0 - 0.016 * np.cos(t) + tilt * R * np.sin(t)], 1)
        out = []
        aa = np.arange(NA) * TAU / NA
        for i in range(NS):
            o = unit(np.array([np.sin(t[i]), -np.cos(t[i]), 0.0]))
            k = 1 + 0.13 * np.sin(3 * aa + 2.0 * t[i] + ph) + 0.05 * np.sin(5 * aa - 3 * t[i])
            rr = rt * (1 + 0.10 * np.sin(3 * t[i] + ph)) * k
            out.append(P[i] + np.outer(rr * np.cos(aa) * 0.88, o) + np.outer(rr * np.sin(aa) * 1.10, (0, 0, 1)))
        out.append(out[0])
        q = rings(np.array(out))
        vol = np.einsum("ij,ij->i", vnormals(q), q.V - np.repeat(np.vstack([P, P[:1]]), NA, 0)).sum()
        q = flip(q) if vol < 0 else q
        dk = np.clip(-np.sin(3 * np.tile(aa, NS + 1) + 2.0 * np.repeat(np.r_[t, 0], NA) + ph), 0, 1) ** 1.5
        zq = q.V[:, 2]
        b.add(q, mixc(np.broadcast_to(c["scarf"], (len(dk), 3)), c["scarf_dk"], dk * 0.7 + tone), wt(len(dk), chest=1 - sm(1.085, 1.145, zq) * 0.75, neck=sm(1.085, 1.145, zq) * 0.75))
    q = ellipsoid((0.0, 0.088, 1.122), (0.030, 0.021, 0.025), 16, 10, (0.25, 0, 0.2))             # 后颈的结
    b.add(q, c["scarf"], wt(len(q.V), chest=0.7, neck=0.3))
    # 两条尾巴：宽扁、纵向起褶，末端两道奶白条和流苏
    for s, k, L, tw in ((1, "L", 0.725, 0.0), (-1, "R", 0.660, 1.0)):
        m = 19
        e = [L - 0.050 + q for q in (-0.0125, 0.0125)] + [L - 0.092 + q for q in (-0.0125, 0.0125)]
        d = np.sort(np.r_[np.linspace(0, L - 0.115, m - 9), np.concatenate([[q - 0.0006, q + 0.0006] for q in e]), L - 0.018, L])
        m = len(d)
        P = scarf_path(s, d)
        T_ = unit(np.gradient(P, d, axis=0))
        side = np.array([1.0, 0, 0])
        w = spl([0, 0.06, 0.20, 0.45, 0.70, 0.75], [0.030, 0.048, 0.070, 0.086, 0.096, 0.098], d)
        u = np.linspace(-1, 1, 11)
        rows = []
        for i in range(m):
            nr = unit(np.cross(T_[i], side))
            nr = nr if nr[1] + nr[2] > 0 else -nr
            wav = (0.0085 * np.sin(u * 5.2 + tw + d[i] * 3) + 0.004 * np.sin(u * 9 + d[i] * 7)) * sm(0, 0.12, d[i])
            th = 0.0036 * (1 - u ** 6) + 0.0004
            top = P[i] + np.outer(u * w[i] / 2, side) + np.outer(wav + th, nr)
            bot = P[i] + np.outer(u[::-1][1:-1] * w[i] / 2, side) + np.outer((wav - th)[::-1][1:-1], nr)
            rows.append(np.vstack([top, bot]))
        q = rings(np.array(rows), cap=(True, True))
        dd = np.r_[np.repeat(d, 20), 0, L]
        uu = np.r_[np.tile(np.r_[u, u[::-1][1:-1]], m), 0, 0]
        dk = np.clip(-np.sin(uu * 5.2 + tw + dd * 3), 0, 1) * 0.55
        col = mixc(np.broadcast_to(c["scarf"], (len(dd), 3)), c["scarf_dk"], dk)
        on = ((np.abs(dd - (L - 0.050)) < 0.0125) | (np.abs(dd - (L - 0.092)) < 0.0125))
        col = np.where(on[:, None], c["stripe"], col)
        b.add(q, col, chain_w("sc" + k, dd))
        for x in np.linspace(-0.9, 0.9, 9):                         # 流苏
            p0 = P[-1] + side * x * w[-1] / 2
            l = rng.uniform(0.030, 0.040)
            r = sweep([p0 + (0, 0, 0.004), p0 + (0.002 * x, 0, -l * 0.5), p0 + (0.005 * x, 0, -l)], np.array([0.0030, 0.0042, 0.0014]), 5)
            b.add(r, c["scarf"] if int(round(x * 4.4)) % 2 else c["stripe"], chain_w("sc" + k, np.full(len(r.V), L)))


def chain_w(pre, d):
    """链条权重：每节 0.145 m，节间平滑过渡；起头一小段固定在胸上。"""
    M = np.zeros((len(d), len(BONES)), np.float32)
    q = np.clip(d / 0.145, 0, 5)
    for j in range(5):
        lo = 1.0 if j == 0 else sm(j - 0.40, j + 0.40, q)
        hi = 0.0 if j == 4 else sm(j + 0.60, j + 1.40, q)
        M[:, IDX["%s%d" % (pre, j + 1)]] = lo - hi
    return M


def build_pack(b, c, base):
    chest = lambda V: wt(len(V), chest=1.0)
    # 帆布包身：圆角方盒，底部鼓
    P = []
    for i, la in enumerate(np.linspace(-math.pi / 2, math.pi / 2, 15)):
        cz, sz = np.abs(np.cos(la)) ** 0.42, np.sign(np.sin(la)) * np.abs(np.sin(la)) ** 0.62
        a = np.arange(36) * TAU / 36
        cx, cy = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.48, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.55
        sag = 1 + 0.07 * (1 - sz) / 2
        P.append(np.stack([0.089 * sag * cz * cx, 0.150 + 0.055 * sag * cz * cy, np.full(36, 0.930 + 0.112 * sz)], 1))
    q = rings(np.array(P)[1:-1], cap=(True, True))
    z = q.V[:, 2]
    b.add(q, mixc(np.broadcast_to(c["pack"], (len(z), 3)), c["pack_dk"], 0.7 * sm(0.90, 0.82, z)), chest(q.V))
    # 包盖：从前上沿翻过来盖住后面上半，边缘有厚度、下缘微弧
    u, v = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(0, 1, 12))
    prof = np.array([(0.100, 1.046), (0.125, 1.055), (0.165, 1.056), (0.198, 1.046), (0.2130, 1.020), (0.2160, 0.985), (0.2170, 0.945), (0.2175, 0.915)])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]

    def flap(u, v, off):
        d = v * (L[-1] - 0.016 * np.abs(u) ** 2.4)
        p = spl(L, prof, d)
        n = np.stack([-np.gradient(spl(L, prof, np.linspace(0, L[-1], 60))[:, 1]), np.gradient(spl(L, prof, np.linspace(0, L[-1], 60))[:, 0])], 1)
        n = unit(n)[np.clip((d / L[-1] * 59).astype(int), 0, 59)]
        n = np.where((n[:, :1] + n[:, 1:]) < 0, -n, n)
        x = u * 0.0955
        e = np.abs(u) ** 5 * 0.014
        return np.stack([x, p[:, 0] + n[:, 0] * (off - e), p[:, 1] + n[:, 1] * (off - e)], 1)
    top, bot = flap(u.ravel(), v.ravel(), 0.0075).reshape(12, 15, 3), flap(u.ravel(), v.ravel(), 0.0005).reshape(12, 15, 3)
    q = rings(np.concatenate([top, bot[:, ::-1]], 1), cap=(True, True))
    k = np.r_[np.tile(np.r_[np.abs(np.linspace(-1, 1, 15)) ** 8, np.ones(15)], 12), 0, 0]
    zz = np.r_[np.repeat(np.linspace(0, 1, 12), 30), 0, 1]
    b.add(q, mixc(np.broadcast_to(tint("#82934A", base), (len(k), 3)), c["pack_dk"], np.clip(k * 0.8 + sm(0.93, 1.0, zz) * 0.5, 0, 1)), chest(q.V))
    # 两条皮扣带、铜扣；侧袋；包底卷毯
    for s in (1, -1):
        e = np.array([(s * 0.046, 0.2215, 1.012), (s * 0.046, 0.2245, 0.985), (s * 0.046, 0.2255, 0.945), (s * 0.046, 0.2255, 0.912), (s * 0.046, 0.2160, 0.885), (s * 0.046, 0.2100, 0.862)])
        r = band(e, np.tile([0, 1.0, 0.0], (6, 1)), 0.0165, 0.0036)
        b.add(r, c["strap"], chest(r.V))
        o = np.array([s * 0.046, 0.2300, 0.922])
        r = sweep([o + (x, 0, z) for x, z in ((-0.012, -0.010), (0.012, -0.010), (0.012, 0.010), (-0.012, 0.010), (-0.012, -0.010))], np.full(5, 0.0024), 6, up=(0, 1, 0))
        b.add(r, c["brass"], chest(r.V))
    q = ellipsoid((0, 0.158, 0.792), (0.112, 0.030, 0.030), 24, 14)                                  # 卷毯：横在包底
    a = np.arctan2(q.V[:, 2] - 0.792, q.V[:, 1] - 0.158)
    q.V[:, 0] = np.sign(q.V[:, 0]) * np.minimum(np.abs(q.V[:, 0]) * 1.35, 0.112)
    q = sweep([(x, 0.160, 0.792) for x in np.linspace(-0.112, 0.112, 15)], np.r_[0.020, 0.0275, np.full(11, 0.0295), 0.0275, 0.020], 18, up=(0, 0, 1))
    xx = q.V[:, 0]
    col = mixc(np.broadcast_to(tint("#D9C49A", base), (len(xx), 3)), tint("#C9A56C", base), (np.abs(np.abs(xx) - 0.090) < 0.010) * 1.0)
    b.add(q, col, chest(q.V))
    for s in (1, -1):
        t = np.linspace(0, TAU, 15)
        r = band(np.stack([0 * t + s * 0.052, 0.160 + 0.0305 * np.cos(t), 0.792 + 0.0305 * np.sin(t)], 1), np.stack([0 * t, np.cos(t), np.sin(t)], 1), 0.013, 0.0030)
        b.add(r, c["strap"], chest(r.V))
    # 肩带：过肩、下胸前、从腋下绕回包底
    path = [(0.052, 0.098, 1.062), (0.058, 0.060, 1.098), (0.064, 0.016, 1.1115), (0.068, -0.030, 1.098), (0.071, -0.064, 1.066), (0.075, -0.0815, 1.020), (0.084, -0.0830, 0.975), (0.101, -0.066, 0.935),
            (0.1215, -0.030, 0.906), (0.1250, 0.012, 0.886), (0.112, 0.056, 0.868), (0.088, 0.098, 0.852)]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    P = spl(L, np.array(path), np.linspace(0, L[-1], 34))
    N = unit(P - np.stack([0 * P[:, 0] + P[:, 0] * 0.35, 0 * P[:, 0] + 0.004, np.minimum(P[:, 2], 1.045)], 1))
    r = band(P, N, np.interp(np.linspace(0, 1, 34), [0, 0.1, 0.5, 0.65, 1], [0.022, 0.026, 0.026, 0.019, 0.017]), 0.0050)
    b.add(r, c["strap"], dress_w(r.V) * 0.4 + chest(r.V) * 0.6, both=True)


# ============================================================================ 背架与风翼
SIDE = [(0.118, 0.655), (0.330, 0.560), (0.600, 0.545), (0.880, 0.600), (1.180, 0.700)]                 # 五根长翼骨的末端 (x, z)
FEA = [(1.395, 0.700), (1.560, 0.752), (1.690, 0.840), (1.775, 0.955)]                                   # 四片翼指的末端


def wing_lead(s):
    """前缘主杆：s 0–3 依次走过三节。"""
    P = np.array(WJ)
    p = np.stack([np.interp(s, range(4), P[:, i]) for i in range(3)], -1)
    f = s - np.floor(np.minimum(s, 2.999))
    p[..., 2] += 0.018 * 4 * f * (1 - f)                                                              # 每节微拱
    return p


def wing_w(s, ch, alt):
    """帆布权重。s 沿翼展（0–3），ch 从前缘到后缘 0–1，alt 0/1 归哪一组折褶骨。"""
    n = len(s)
    M = np.zeros((n, len(BONES)), np.float32)
    ch = sm(0.0, 0.22, ch)                                         # 离开主杆一点点就完全归帆布骨，压扁时不会鼓出中段
    for j in range(3):
        a = (1.0 if j == 0 else sm(j - 0.10, j + 0.10, s)) - (0.0 if j == 2 else sm(j + 0.90, j + 1.10, s))
        M[:, IDX["w%d.L" % (j + 1)]] = a * (1 - ch)
        M[:, IDX["s%da.L" % (j + 1)]] = a * ch * (1 - alt)
        M[:, IDX["s%db.L" % (j + 1)]] = a * ch * alt
    return M


def build_wing(sail, wood, rib, bs, bw):
    c = {k: tint(k, bs) for k in C}
    root = [0.0, 0.62, 1.20, 1.62, 2.0]                            # 五根翼骨在主杆上的起点
    ribs = [(r, np.array([x, WJ[0][1], z])) for r, (x, z) in zip(root, SIDE)]
    NU, NV = 6, 12

    def panel(s0, e0, s1, e1, scal, bill, tipk, col0, col1, nu=NU, nv=NV, close=False):
        """两根翼骨之间的一幅帆布：后缘内凹成扇贝边，中间被风鼓起。双层带边，收边一圈包绳。"""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
        u, v = u.ravel(), v.ravel()
        s = s0 + (s1 - s0) * u
        a = wing_lead(s)
        e = e0 * (1 - u)[:, None] + e1 * u[:, None]
        mid = (e0 + e1) / 2 - wing_lead(np.array((s0 + s1) / 2))
        e = e - scal * 4 * (u * (1 - u))[:, None] * mid / np.linalg.norm(mid)
        P = a + (e - a) * v[:, None]
        P[:, 1] += bill * 4 * u * (1 - u) * np.sin(np.pi * np.minimum(v, 1) ** 0.75) + 0.010 * np.sin(np.pi * v) - 0.006
        k = (np.round(v * nv).astype(int) % 2).astype(float)       # 奇偶行分给两组骨，收翼时折成手风琴
        w = wing_w(s, v, np.where(v >= 1, 0.5, k))
        F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
        uv = np.stack([P[:, 0], P[:, 2]], 1)
        t = np.clip((v - tipk[0]) / (tipk[1] - tipk[0]), 0, 1)
        t = np.where(t > 0.5, 1.0, 0.0) if tipk[2] else sm(0, 1, t)
        seam = np.maximum(np.exp(-(u * np.linalg.norm(e0 - e1) / 0.012) ** 2), np.exp(-((1 - u) * np.linalg.norm(e0 - e1) / 0.012) ** 2)) * 0.6
        col = mixc(mixc(np.broadcast_to(col0, (len(u), 3)), c["sail_dk"], np.clip(seam + 0.6 * (1 - v) ** 6, 0, 1)), col1, t)
        top = K.Piece(P + [0, 0.0016, 0], F, None, np.concatenate([uv[list(f)] for f in F]))
        bot = K.Piece(P - [0, 0.0016, 0], [f[::-1] for f in F], None, np.concatenate([uv[list(f[::-1])] for f in F]))
        n = vnormals(top)
        if n[:, 1].mean() < 0:
            top, bot = flip(top), flip(bot)
            n = -n
        fl = v ** 1.5 * (0.35 + 0.65 * 4 * u * (1 - u))
        sail.add(top, col, w, n, both=True, sway=fl)
        sail.add(bot, col * 0.97, w, -n, both=True, sway=fl)
        ed = P[-(nu + 1):]                                         # 后缘包绳
        r = sweep(ed, np.full(nu + 1, 0.0042), 6, up=(0, 1, 0))
        ww = np.vstack([np.repeat(w[-(nu + 1):], 6, 0), w[[-(nu + 1), -1]]])
        sail.add(r, col[-1] * 0.93, ww, both=True, sway=np.r_[np.repeat(fl[-(nu + 1):], 6), fl[-(nu + 1)], fl[-1]])
        return P, w

    for i in range(4):
        panel(ribs[i][0], ribs[i][1], ribs[i + 1][0], ribs[i + 1][1], 0.050, 0.034, (0.86, 0.87, True), c["sail"], c["sail"] if i < 2 else tint("#F3C9A6", bs))
    # 翼指：外段分成四片，像初级飞羽，末端珊瑚红
    fr = [2.0, 2.22, 2.46, 2.70, 2.93]
    bones_ = []
    for i, (x, z) in enumerate(FEA):
        tip = np.array([x, WJ[0][1], z])
        s0, s1 = fr[i], fr[i + 1]
        a0, a1 = wing_lead(np.array(s0)), wing_lead(np.array(s1))
        inner = a0 + (tip - a0) * 0.80 + np.array([-0.050, 0, 0.004]) if i else a0 + (tip - a0) * 0.86 + np.array([-0.075, 0, -0.010])
        feather(sail, c, bs, s0, s1, a0, a1, inner, tip)
        bones_.append((s0 * 0.35 + s1 * 0.65, tip))
    # ---- 竹骨
    wc = {k: tint(k, bw) for k in ("bamboo", "bamboo_dk", "brass", "strap")}

    def cane(P, r0, r1, w, nodes=4, n=7):
        """一根竹竿：竹节处略鼓、颜色深一线。"""
        m = len(P)
        t = np.linspace(0, 1, m)
        nd = np.exp(-(((t * nodes) % 1.0 - 0.5) / 0.055) ** 2)
        p = sweep(P, (r0 + (r1 - r0) * t) * (1 + 0.22 * nd), n, up=(0, 1, 0))
        p.uv = p.uv[:, ::-1]
        q = np.r_[np.repeat(nd, n), 0, 0]
        return p, mixc(np.broadcast_to(wc["bamboo"], (len(q), 3)), wc["bamboo_dk"], q), np.vstack([np.repeat(w, n, 0), w[[0, -1]]])
    for j in range(3):                                             # 前缘主杆三节，接头处缠皮
        s = np.linspace(j + (0.02 if j else 0), j + (0.98 if j < 2 else 0.97), 13)
        P = wing_lead(s) + [0, 0.004, 0]
        w = np.zeros((13, len(BONES)), np.float32)
        w[:, IDX["w%d.L" % (j + 1)]] = 1
        wood.add(*cane(P, (0.0120, 0.0108, 0.0092)[j], (0.0108, 0.0092, 0.0050)[j], w, 4), both=True)
        for e, k in ((0, 1.35), (-1, 1.30)):
            if j == 2 and e == -1:
                continue
            q = P[e] + np.outer(np.linspace(0.0, 0.040, 6) * (1 if e == 0 else -1), unit(P[1] - P[0]))
            r = sweep(q, (0.0120, 0.0108, 0.0092)[j] * k * np.array([0.9, 1.04, 0.98, 1.05, 0.98, 0.9]), 8, up=(0, 1, 0))
            wood.add(r, wc["strap"], np.tile(w[:1], (len(r.V), 1)), both=True)
    for r0, e in ribs:
        v = np.linspace(0, 1.012, 14)
        a = wing_lead(np.array(r0))
        P = a + np.outer(v, e - a)
        P[:, 1] += 0.010 * np.sin(np.pi * np.minimum(v, 1)) - 0.012                                   # 翼骨压在帆布下面
        w = wing_w(np.full(14, max(r0, 0.0)), np.minimum(v, 1), np.full(14, 0.5))
        rib.add(*cane(P, 0.0066, 0.0040, w, 3, 6), both=True)
    for r0, e in bones_:
        v = np.linspace(0, 0.955, 12)
        a = wing_lead(np.array(r0))
        P = a + np.outer(v, e - a)
        P[:, 1] -= 0.010
        w = wing_w(np.full(12, r0), v, np.full(12, 0.5))
        rib.add(*cane(P, 0.0050, 0.0030, w, 2, 5), both=True)


def feather(sail, c, bs, s0, s1, a0, a1, inner, tip):
    """一片翼指：叶形帆布，根部在主杆上，末端圆尖。"""
    nu, nv = 6, 12
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    u, v = u.ravel(), v.ravel()
    s = s0 + (s1 - s0) * u
    a = wing_lead(s)
    ax = tip - (a0 * 0.35 + a1 * 0.65)
    L = np.linalg.norm(ax)
    ax = ax / L
    lat = np.cross(ax, [0, 1, 0])
    lat = lat if lat[0] > 0 else -lat
    hw = 0.074 * (0.86 + 0.30 * np.sin(np.pi * v ** 0.9)) * np.maximum(0, 1 - np.maximum(0, (v - 0.70) / 0.30) ** 2.2) ** 0.5 + 0.001
    ctr = (a0 * 0.35 + a1 * 0.65) + np.outer(v * L, ax)
    free = ctr + ((u * 1.55 - 1.0) * hw)[:, None] * lat
    k = sm(0.0, 0.34, v)[:, None]
    P = a * (1 - k) * (1 - v)[:, None] + free * (1 - (1 - k) * (1 - v)[:, None])
    P[:, 1] += 0.016 * np.sin(np.pi * u) * np.sin(np.pi * v ** 0.8) + (u - 0.35) * 0.014 * sm(0.1, 0.5, v) - 0.004           # 每片略斜着搭在下一片上
    alt = (np.round(v * nv).astype(int) % 2).astype(float)
    w = wing_w(s * (1 - 0.6 * v) + (s0 * 0.35 + s1 * 0.65) * 0.6 * v, v, alt)
    F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    uv = np.stack([P[:, 0], P[:, 2]], 1)
    edge = v + 0.05 * np.sin(u * 9 + s0 * 7)
    col = mixc(np.broadcast_to(c["sail"], (len(u), 3)), tint("#F6B895", bs), sm(0.36, 0.40, edge))
    col = mixc(col, c["tip"], sm(0.50, 0.54, edge))
    col = mixc(col, c["sail_dk"], 0.5 * (1 - v) ** 8)
    top = K.Piece(P + [0, 0.0016, 0], F, None, np.concatenate([uv[list(f)] for f in F]))
    bot = K.Piece(P - [0, 0.0016, 0], [f[::-1] for f in F], None, np.concatenate([uv[list(f[::-1])] for f in F]))
    n = vnormals(top)
    if n[:, 1].mean() < 0:
        top, bot, n = flip(top), flip(bot), -n
    fl = v ** 1.6
    sail.add(top, col, w, n, both=True, sway=fl)
    sail.add(bot, col * 0.97, w, -n, both=True, sway=fl)
    G = P.reshape(nv + 1, nu + 1, 3)                                # 左、末端、右 一圈包绳
    wg, cg, fg = w.reshape(nv + 1, nu + 1, -1), col.reshape(nv + 1, nu + 1, 3), fl.reshape(nv + 1, nu + 1)
    i0 = 3
    ed = np.vstack([G[i0:, 0], G[-1, 1:-1], G[i0:, -1][::-1]])
    we = np.vstack([wg[i0:, 0], wg[-1, 1:-1], wg[i0:, -1][::-1]])
    ce = np.vstack([cg[i0:, 0], cg[-1, 1:-1], cg[i0:, -1][::-1]])
    fe = np.r_[fg[i0:, 0], fg[-1, 1:-1], fg[i0:, -1][::-1]]
    r = sweep(ed, np.full(len(ed), 0.0036), 5, up=(0, 1, 0))
    sail.add(r, np.vstack([np.repeat(ce, 5, 0), ce[[0, -1]]]) * 0.93, np.vstack([np.repeat(we, 5, 0), we[[0, -1]]]), both=True, sway=np.r_[np.repeat(fe, 5), fe[0], fe[-1]])


def build_bundle(b, wood, bs, bw):
    """收起的风翼：帆布顺着三节主杆卷成束，用皮绳扎两道；外段是珊瑚红的翼尖，像合拢的燕尾。
    sway 通道借来存“离轴多远”（米），网页端按它把布束瘪回主杆里：展翼时布从束里抽出来，收翼时再裹上。"""
    c = {k: tint(k, bs) for k in ("sail", "sail_dk", "tip")}
    NB = 13
    for j in range(3):
        a, d = WJ[j], WJ[j + 1] - WJ[j]
        L = np.linalg.norm(d)
        d = d / L
        dn = unit(np.cross([0, 1, 0], d))                          # 垂直主杆、朝后缘
        dn = dn if dn[2] < 0 else -dn
        t = np.r_[0.02, 0.05, 0.12, 0.22, 0.27, 0.32, 0.45, 0.58, 0.68, 0.73, 0.78, 0.88, 0.96, 1.0]
        pinch = 1 - 0.24 * np.exp(-((t - 0.27) / 0.035) ** 2) - 0.24 * np.exp(-((t - 0.73) / 0.035) ** 2)
        w = np.interp(t, [0, 0.10, 0.5, 0.9, 1], [0.011, 0.026, (0.031, 0.030, 0.029)[j], 0.024, 0.011])
        if j == 2:                                                 # 外段：越过杆头，收成两片尖梢
            t = np.r_[t[:-2], 0.94, 0.985, 1.02, 1.045]
            pinch = np.r_[pinch[:-2], 1, 1, 1, 1]
            w = np.r_[w[:-2], 0.023, 0.018, 0.010, 0.002]
        aa = np.arange(NB) * TAU / NB
        out, off = [], []
        for ti, wi, pi in zip(t, w, pinch):
            lob = 1 + 0.13 * np.sin(5 * aa + 0.7 + j + ti * 1.6)
            u, v = np.cos(aa) * wi * pi * lob, np.sin(aa) * wi * 0.62 * pi * lob
            out.append(a + d * ti * L + np.outer(u + wi * 0.55, dn) + np.outer(v, (0, 1, 0)))
            off.append(np.hypot(u, v))
        p = rings(np.array(out), cap=(True, True))
        off = np.r_[np.concatenate(off), 0.0, 0.0]
        tt, lb = np.r_[np.repeat(t, NB), t[0], t[-1]], np.r_[np.tile(np.sin(5 * aa + 0.7 + j), len(t)), 0, 0]
        uv = np.stack([np.r_[np.tile(aa, len(t)), 0, 0] * 0.03, tt * L], 1)
        p.uv = np.concatenate([uv[list(f)] for f in p.F])
        col = mixc(np.broadcast_to(c["sail"], (len(tt), 3)), c["sail_dk"], np.clip(-lb, 0, 1) * 0.85)
        if j == 2:
            col = np.where((tt + 0.03 * lb > 0.50)[:, None], c["tip"] * (1 - 0.16 * np.clip(-lb, 0, 1))[:, None], col)
        b.add(p, col, wt(len(tt), **{"w%d__L" % (j + 1): 1.0}), both=True, sway=off * 10)          # 存成分米，8 位精度够用
        for q in (0.27, 0.73):
            r0 = np.interp(q, t, w * pinch) * 1.06
            k = np.linspace(0, TAU, 10)
            ctr = a + d * q * L + dn * np.interp(q, t, w) * 0.55
            r = band(ctr + np.outer(np.cos(k) * r0, dn) + np.outer(np.sin(k) * r0 * 0.66, (0, 1, 0)), np.outer(np.cos(k), dn) + np.outer(np.sin(k), (0, 1, 0)), 0.013, 0.0028)
            b.add(r, tint("strap", bs), wt(len(r.V), **{"w%d__L" % (j + 1): 1.0}), both=True, sway=np.full(len(r.V), r0 * 9.5))


def build_frame(wood, bw):
    """背架：两竖三横的竹架，翼根是铜箍。"""
    c = {k: tint(k, bw) for k in ("bamboo", "bamboo_dk", "brass", "strap")}

    def cane(P, r):
        m = len(P)
        t = np.linspace(0, 1, m)
        nd = np.exp(-(((t * 3) % 1.0 - 0.5) / 0.06) ** 2)
        p = sweep(P, r * (1 + 0.20 * nd), 7, up=(0, 1, 0))
        p.uv = p.uv[:, ::-1]
        q = np.r_[np.repeat(nd, 7), 0, 0]
        wood.add(p, mixc(np.broadcast_to(c["bamboo"], (len(q), 3)), c["bamboo_dk"], q), wt(len(q), chest=1))
    for s in (1, -1):
        t = np.linspace(0, 1, 14)[:, None]
        cane(np.array([s * 0.1045, 0.150, 0.775]) * (1 - t) + np.array([s * 0.1045, 0.176, 1.110]) * t, 0.0092)
    for z, y in ((1.078, 0.1735), (0.838, 0.1555)):
        t = np.linspace(-1, 1, 14)
        cane(np.stack([t * 0.124, 0 * t + y + 0.0, 0 * t + z], 1), 0.0082)
    for s in (1, -1):
        for z, y in ((1.078, 0.175), (0.838, 0.156)):               # 十字绑绳
            p = ellipsoid((s * 0.1045, y, z), (0.0150, 0.0150, 0.0135), 10, 6)
            wood.add(p, c["strap"], wt(len(p.V), chest=1))
        o = np.array([s * WJ[0][0], WJ[0][1], WJ[0][2]])
        r = sweep([o + (0, y, 0) for y in (-0.020, -0.018, 0.012, 0.015)], [0.012, 0.0165, 0.0165, 0.012], 14, up=(1, 0, 0))
        wood.add(r, c["brass"], wt(len(r.V), chest=1))


# ============================================================================ 组装
def rig_object(coll):
    ar = bpy.data.armatures.new("RIG_Hero")
    ob = bpy.data.objects.new("RIG_Hero", ar)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for n, par, p, roll in BONES:
        e = ar.edit_bones.new(n)
        e.head, e.tail, e.roll = p, p + np.array([0, 0.04, 0]), roll
        if par:
            e.parent = eb[par]
        eb[n] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    tilted = {b[0] for b in BONES if b[3]}
    for x in ar.bones:
        if x.name not in tilted and np.abs(np.array(x.matrix_local.to_3x3()) - np.eye(3)).max() > 1e-4:
            raise ValueError("骨头 %s 的局部轴没有对齐角色坐标" % x.name)
    return ob


def main():
    K.stage(floor=None)
    coll = K.ensure_coll("AST_Hero")
    make_bones()
    IDX.update({b[0]: i for i, b in enumerate(BONES)})
    (cc, cb), (hc, hb), (sc, sb), (wc, wb) = tex_cloth(), tex_hair(), tex_sail(), T.wood()
    m_cloth = K.mat_paint("MAT_Hero_Cloth", cc, cb, 0.6)
    m_hair = K.mat_paint("MAT_Hero_Hair", hc, hb, (0.40, 0.20))
    m_sail = K.mat_paint("MAT_Hero_Sail", sc, sb, 0.8)
    m_wood = K.mat_paint("MAT_Hero_Bamboo", wc, wb, (0.5, 0.25))
    m_skin = K.mat_flat("MAT_Hero_Skin", "#FFFFFF")
    rig = rig_object(coll)
    skin, hair, cloth, sail, wood, rib, bundle = (Body() for _ in range(7))
    build_skin(skin)
    build_hair(hair, K.mean_hex(hc))
    build_cloth(cloth, K.mean_hex(cc))
    build_wing(sail, wood, rib, K.mean_hex(sc), K.mean_hex(wc))
    build_frame(wood, K.mean_hex(wc))
    build_bundle(bundle, wood, K.mean_hex(sc), K.mean_hex(wc))
    obs = [skin.build("HERO_skin", coll, m_skin, rig, 0.55, 0.10), hair.build("HERO_hair", coll, m_hair, rig, 0.60, 0.05), cloth.build("HERO_cloth", coll, m_cloth, rig, 0.75, 0.14)]
    wing = [sail.build("HERO_sail", coll, m_sail, rig, 0.4, 0.06), wood.build("HERO_bamboo", coll, m_wood, rig, 0.6, 0.05),
            rib.build("HERO_rib", coll, m_wood, rig, 0.3, 0.05), bundle.build("HERO_bundle", coll, m_sail, rig, 0.3, 0.05)]                # 细翼骨单独成件：收拢后藏进布里，网页端直接不画
    for o in obs:                                                    # 遮蔽只在身体之间算；展开的风翼不参与，免得在背上留下印子
        md = [m for m in o.modifiers]
        for m in md:
            m.show_viewport = False
        print("遮蔽", o.name, round(K.bake_occ(o, o["dist"], 40, False, [q for q in obs if q is not o], o["occ"]), 3))
        for m in md:
            m.show_viewport = True
    for o in wing[1:]:
        o.modifiers[0].show_viewport = False
        print("遮蔽", o.name, round(K.bake_occ(o, o["dist"], 32, False, [], o["occ"]), 3))
        o.modifiers[0].show_viewport = True
    for o in obs + wing:
        print("  %-12s 三角面 %d" % (o.name, K.tris_of(o)))
    X.export("hero", coll)
    if "--blend" in K.argv():
        bpy.ops.wm.save_as_mainfile(filepath=K.argv()[K.argv().index("--blend") + 1])


main()
