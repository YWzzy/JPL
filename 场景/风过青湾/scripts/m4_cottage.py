"""《风过青湾》M4 茅草主屋 cottage 与茅草副屋 cottage2。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m4_cottage.py -- [cottage] [cottage2]

两座房共用一套做法，差别全在参数和构件清单里：
  Wall     圆角矩形墙：墙面坐标 (s 沿周长, z 高, d 离墙面外凸) → 空间。墙略内收、有起伏，不是平板
  skin     墙皮：灰泥 / 底灰 / 露石 三层，交界线是真的断口（有厚度、受光），石块真的嵌在洞里
  Roof     茅草壳：屋面坐标 (u 沿檐口, d 沿坡，0 = 檐口，负值 = 包过檐口的圆唇) → 空间
  tufts    草束：沿屋面一层压一层，法线取自大屋面，远看是一整块，明暗交界被草束打碎
屋内另有一套材质：火光和窗光预先算到顶点上（借用 wear、sway 两个通道），着色时再按时段调强弱。
"""
import importlib.util
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

S = os.path.dirname(os.path.abspath(__file__))
if "m4_kit" not in sys.modules:
    spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
    K = importlib.util.module_from_spec(spec)
    sys.modules["m4_kit"] = K
    spec.loader.exec_module(K)
K = sys.modules["m4_kit"]
T, X, M = K.load("m4_textures"), K.load("m4_export"), K.load("m4_site")
TAU, unit, rot, smooth = K.TAU, K.unit, K.rot, K.smoothstep
UP = np.array([0.0, 0.0, 1.0])
DEEP = -2.2                     # 石基埋到这里，坡地上不悬空


# ============================================================================ 贴图
def tex_thatch():
    """屋面用的茅草：一格 1.6 m，草沿 u。比共用的茅草图安静：大面同色，深色短笔成簇，不满铺。"""
    def paint():
        p = K.Painter("TEX_M4_Cottage_Thatch", 1024, 1.6, "#C39C5C", seed=151)
        t = ["#C9A262", "#C39C5C", "#BD9554", "#CDA96C", "#C2A060"]
        n = lambda x, y: 0.5 + 0.5 * np.sin(x * TAU / 1.6 + 2.0 * np.sin(y * TAU / 0.8)) * np.cos(y * TAU / 1.6 * 2 + 1.1)
        p.strokes(110, (0.6, 1.3), (0.12, 0.32), t, ang=(0, 0.04), brush="wash", alpha=0.85, brk=(0.2, 0.8))
        p.strokes(520, (0.35, 0.90), (0.030, 0.075), t, ang=(0, 0.045), brush="dry", grain=0.10, jit=0.02, brk=(0.1, 0.9))
        p.strokes(520, (0.25, 0.70), (0.014, 0.034), t + ["#D3B276", "#B58D4D"], ang=(0, 0.05), brush="leaf", jit=0.02, brk=(0.1, 0.95))
        p.strokes(430, (0.10, 0.32), (0.006, 0.013), ["#A07A42", "#A98349", "#99723B"], ang=(0, 0.05), brush="leaf", brk=(0.0, 0.25), mask=lambda x, y: n(x, y) ** 2.4)
        p.strokes(220, (0.12, 0.42), (0.008, 0.018), ["#D9BC82", "#D4B577"], ang=(0, 0.05), brush="leaf", brk=(0.75, 1.0), mask=lambda x, y: 1 - 0.8 * n(x, y))
        return p.render()
    return K.tex("TEX_M4_Cottage_Thatch", paint)


def tex_plaster():
    """奶白灰泥：一格 2.4 m。大抹痕成片，色差很窄，只在几处聚着小麻点。"""
    def paint():
        p = K.Painter("TEX_M4_Cottage_Plaster", 1024, 2.4, "#E6DCC8", seed=161)
        t = ["#EAE1CE", "#E6DCC8", "#E1D6C0", "#E8DDC5", "#E4DCCB"]
        near = lambda x, y: np.clip(1.4 * np.sin(x * TAU / 2.4 + 0.7) * np.sin(y * TAU / 2.4 * 2 + x * 2.0) - 0.2, 0, 1)
        p.strokes(120, (0.6, 1.5), (0.35, 0.9), t, ang=(0.2, 0.7), brush="wash", alpha=0.85, brk=(0.15, 0.85))
        p.strokes(150, (0.30, 0.80), (0.10, 0.24), t, ang=(0.25, 0.5), brush="dry", grain=0.035, jit=0.010, brk=(0.1, 0.9))
        p.strokes(90, (0.12, 0.30), (0.05, 0.11), ["#DED2BA", "#EFE8D8"], ang=(0.3, 0.7), brush="dry", grain=0.04, jit=0.01, brk=(0.05, 0.95))
        p.strokes(420, (0.010, 0.030), (0.007, 0.016), ["#CDBFA3", "#C6B797"], ang=(0, 2), brush="dab", brk=(0, 0.2), mask=near)
        return p.render()
    return K.tex("TEX_M4_Cottage_Plaster", paint)


def tex_glass():
    """窗里的样子：一格 = 一整扇窗（u 0–1 左右，v 0–1 上下）。深蓝绿的屋内，两侧麻布帘，斜着几道天光。"""
    def paint():
        p = K.Painter("TEX_M4_Cottage_Glass", 512, (1.0, 1.0), "#2F4650", tile=False, seed=171)
        p.strokes(60, (0.3, 0.7), (0.15, 0.4), ["#2A3F49", "#345059", "#283A43"], ang=(1.4, 0.3), brush="wash", alpha=0.9)
        p.strokes(16, (0.10, 0.30), (0.03, 0.08), ["#46606A", "#3C555E"], ang=(0, 0.1), brush="flat", xy=np.random.default_rng(3).uniform([0.25, 0.05], [0.75, 0.35], (16, 2)))
        r = np.random.default_rng(5)
        for side in (0, 1):                                                                   # 布帘：越往下收得越窄
            y = r.uniform(0.0, 1.0, 150)
            w = 0.10 + 0.20 * y ** 1.3
            x = r.uniform(0, 1, 150) * w
            p.strokes(150, (0.18, 0.36), (0.020, 0.050), ["#E9DDC2", "#DCCDAE", "#F1E8D2", "#CDBB99"], ang=(1.57, 0.05), brush="flat", grain=0.06,
                      xy=np.stack([x if side == 0 else 1 - x, y], 1), brk=(0.2, 0.9))
        p.strokes(60, (0.10, 0.20), (0.03, 0.06), ["#E9DDC2", "#DCCDAE", "#F1E8D2"], ang=(1.57, 0.12), brush="flat", grain=0.06, xy=np.stack([r.uniform(0, 1, 60), r.uniform(0.90, 1.0, 60)], 1))
        for x0, w in ((0.36, 0.05), (0.46, 0.022), (0.66, 0.035)):
            p.strokes(1, (0.8, 0.8), (w, w), ["#8FB4C0"], ang=(1.05, 0), brush="dry", grain=0.05, xy=[[x0, 0.45]])
        return p.render()
    return K.tex("TEX_M4_Cottage_Glass", paint)


def tex_quilt():
    """格子被：一格 0.8 m，红白蓝粗格，经纬各压一遍，交叉处更深。"""
    def paint():
        p = K.Painter("TEX_M4_Cottage_Quilt", 512, 0.8, "#EFE4CF", seed=181)
        bars = ((0.10, 0.17, "#CF6F55", "#A94735"), (0.30, 0.045, "#5B879C", "#47697C"), (0.50, 0.17, "#DF9C6C", "#BC6F45"), (0.70, 0.045, "#5B879C", "#47697C"))
        def lay(vert, x, w, c, y0, y1):                                        # 一道：几笔首尾相搭的宽笔
            n = max(1, int(round((y1 - y0) / 0.10)))
            for off in np.linspace(-0.32, 0.32, 3 if w > 0.1 else 1) * w:
                q = y0 + (np.arange(n) + 0.5) * (y1 - y0) / n
                xy = np.stack([np.full(n, x + off), q], 1)
                p.strokes(n, ((y1 - y0) / n * 1.25,) * 2, (w * (0.40 if w > 0.1 else 1.0),) * 2, [c], ang=(math.pi / 2 if vert else 0, 0.015), brush="flat", grain=0.07, jit=0.025, xy=xy if vert else xy[:, ::-1], brk=(0.3, 0.8))
        for vert in (0, 1):
            for x, w, c, _ in bars:
                lay(vert, x, w, c, 0.0, 0.8)
        for x, w, _, d in bars:                                                # 交叉处
            for y, h, _, d2 in bars:
                if (w > 0.1) == (h > 0.1):
                    lay(1, x, w, d, y - h / 2, y + h / 2)
        p.strokes(240, (0.03, 0.08), (0.003, 0.006), ["#F6EEDD", "#D9C7A8"], ang=(0, 0.05), brush="line")
        return p.render()
    return K.tex("TEX_M4_Cottage_Quilt", paint)


# ============================================================================ 材质
FLICK = "(1.0 + .08 * sin(wbTime * 9.0) + .05 * sin(wbTime * 23.0 + 1.3))"
# 屋内：太阳照不到的地方全靠这两样。wear 通道 = 火光与灯光，sway 通道 = 窗口进来的天光
# light.js 会把主角附近的灯再乘到画面上（wbLampMul，几盏叠加能到几十倍）。这两座房的灯光已经自己算好，
# 先除掉那一份：屋内、窗、灯、火全除；外墙留一点余量，好让旁边别人家的路灯照得到
OWN = "if (wbLampOn > .5) c /= wbLampMul(P);"
SOME = "if (wbLampOn > .5) { vec3 k = wbLampMul(P); c *= (1.0 + min((k - 1.0) * .10, vec3(.50))) / k; }"
IN_BODY = "float lamp = wear, sky = wbAux.z; wear = 0.0;"
IN_TAIL = ("c *= mix(vec3(.80, .64, .46), vec3(1.10, 1.03, .92), smoothstep(.62, .92, c.g / max(base.g, .001)));"
           "c += base * (vec3(1.0, .52, .20) * lamp * mix(.75, 2.1, wbNight) * %s + (wbMid * 1.75 + wbShade * .4) * mix(1.0, .30, wbNight) * sky + vec3(.46, .25, .085) * wbNight * (1.0 - occ * .7));" + OWN) % FLICK


def spill(lamps):
    """外墙、石台、花草在夜里被门灯和窗光照亮：灯位（物体坐标）与强度直接写成常量，白天为 0，不占灯光名额。"""
    return "if (wbNight > .01) {" + "".join(
        "{ vec3 l = vec3(%.3f, %.3f, %.3f) - wbO; float q = dot(l, l); c += base * vec3(1.0, .56, .22) * wbNight * %.3f / (.10 + q + q * q * .7) * (.22 + .78 * max(dot(normalize(wbON), l / sqrt(q)), 0.0)); }" % (*map(float, p), k)
        for p, k in lamps) + "}" + SOME


def web(m, **k):
    m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **k})
    return m


class Mats:
    """材质与各自贴图的平均色。tint(名, 目标色) → 顶点色倍率。"""

    def __init__(self, lamps=()):
        out = dict(tail=spill(lamps)) if lamps else {}
        src = dict(thatch=(tex_thatch(), 1.6), plaster=(tex_plaster(), 2.4), stone=(T.stone(), 1.6), wood=(T.wood(), (2.0, 1.0)), quilt=(tex_quilt(), 0.8))
        self.mean, self.m = {}, {}
        for k, ((c, b), sp) in src.items():
            self.mean[k] = K.mean_hex(c)
            self.m[k] = web(K.mat_paint("MAT_Cot_" + k, c, b, sp), **out)
            self.m["in_" + k] = web(K.mat_paint("MAT_CotIn_" + k, c, b, sp), sway=False, body=IN_BODY, tail=IN_TAIL)
        c, b = tex_glass()
        # 玻璃只有朝外的一面：从屋里往外看是透的，太阳也照得进来
        self.m["glass"] = web(K.mat_paint("MAT_Cot_glass", c, b, 1.0), glow=1.0, glowColor="#FFC873", sway=False,
                              tail="c = mix(c, wbSkyMid, .16 * (1.0 - wbNight) * smoothstep(.25, .9, brk)); c *= mix(1.0, .62 + .62 * exp(-5.0 * dot(uv - vec2(.5, .3), uv - vec2(.5, .3))), wbNight);" + OWN)
        self.m["plant"] = web(K.mat_plant("MAT_Cot_plant"), **out)
        self.m["iron"] = K.mat_flat("MAT_Cot_iron", "#4A4543")
        self.m["dark"] = K.mat_flat("MAT_Cot_dark", "#2C2622")
        for k in ("plant", "iron", "dark"):
            m = self.m[k].copy()
            m.name = "MAT_CotIn_" + k
            self.m["in_" + k] = web(m, sway=False, body=IN_BODY, tail=IN_TAIL)
        self.m["lamp"] = web(K.mat_flat("MAT_Cot_lamp", "#F3D9A0"), glow=1.0, glowColor="#FFD080", tail=OWN)
        self.m["fire"] = web(K.mat_plant("MAT_Cot_fire"), sway=False, tail="c = base * %s;" % FLICK + OWN,
                             vert="transformed.xy += vec2(sin(wbTime * 7.0 + position.z * 11.0 + position.x * 9.0), cos(wbTime * 6.1 + position.z * 9.0)) * uv.y * uv.y * .035; transformed.z += sin(wbTime * 8.3 + position.x * 20.0) * uv.y * .03;")

    def tint(self, k, hexes):
        one = isinstance(hexes, str)
        r = [K.tint_of(h, self.mean[k]) for h in ([hexes] if one else hexes)]
        return r[0] if one else np.array(r)


# ============================================================================ 网格
class Geo(K.Geo):
    """K.Geo 加上逐顶点的法线、遮蔽、磨损、摆动。法线缺省时用几何自身的；occk 缩放烘出来的遮蔽。"""

    def __init__(self):
        super().__init__()
        self.x = []

    def add(self, piece, col=(1, 1, 1), mat=0, smooth=False, uv=None, nrm=None, occ=0.0, wear=None, sway=0.0, occk=1.0):
        n = len(piece.V)
        super().add(piece, col, mat, smooth or nrm is not None, uv)
        f = lambda a: np.broadcast_to(np.asarray(a, float), (n,))
        self.x.append(np.column_stack([np.full((n, 3), np.nan) if nrm is None else nrm, f(occ), f(np.nan if wear is None else wear), f(sway), f(occk)]))
        return self

    def mesh(self, name, coll, mats, sharp=40, occ=None, others=()):
        """occ：传 bake_occ 的参数字典就烘遮蔽，与手给的取大。"""
        if not self.n:
            return None
        ob = self.to_object(name, coll, mats, sharp)
        me, x = ob.data, np.concatenate(self.x)
        o = x[:, 3].copy()
        if occ is not None:
            K.bake_occ(ob, others=others, **occ)
            b = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", b)
            o = np.maximum(o, b * x[:, 6])
        (me.attributes.get("occ") or me.attributes.new("occ", "FLOAT", "POINT")).data.foreach_set("value", o.astype(np.float32))
        if np.isfinite(x[:, 4]).any():                              # 有逐点磨损：面磨损摊到点上再合并
            li, fi = np.empty(len(me.loops), np.int32), np.repeat(np.arange(len(me.polygons)), [p.loop_total for p in me.polygons])
            me.loops.foreach_get("vertex_index", li)
            fw = np.empty(len(me.polygons), np.float32)
            me.attributes["wear"].data.foreach_get("value", fw)
            pw = np.bincount(li, fw[fi], len(x)) / np.maximum(np.bincount(li, minlength=len(x)), 1)
            me.attributes.remove(me.attributes["wear"])
            me.attributes.new("wear", "FLOAT", "POINT").data.foreach_set("value", np.where(np.isfinite(x[:, 4]), x[:, 4], pw).astype(np.float32))
        if x[:, 5].any():
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", x[:, 5].astype(np.float32))
        if np.isfinite(x[:, 0]).any():
            li = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", li)
            cn = np.empty(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get("vector", cn)
            cn = cn.reshape(-1, 3)
            want = x[li, :3]
            cn = np.where(np.isfinite(want), want, cn)
            me.normals_split_custom_set(unit(cn).tolist())
        print("  %s：%d 三角" % (name, self.tris), flush=True)
        return ob


def grid_faces(rows, cols, wrap=False, flip=False):
    """rows × cols 顶点的面。wrap：每行首尾相接。"""
    c = np.arange(cols if wrap else cols - 1)
    d = (c + 1) % cols
    F = np.concatenate([np.stack([r * cols + c, r * cols + d, (r + 1) * cols + d, (r + 1) * cols + c], 1) for r in range(rows - 1)])
    return F[:, ::-1] if flip else F


def surf_piece(V, F, uvv):
    """逐顶点 UV 的曲面 → Piece。"""
    F = np.asarray(F)
    return K.Piece(V, F.tolist(), None, np.asarray(uvv)[F.ravel()])


def empty(name, coll, p, yaw=0.0, **props):
    e = bpy.data.objects.new(name, None)
    e.location, e.rotation_euler, e.empty_display_size = p, (0, 0, yaw), 0.2
    for k, v in props.items():
        e[k] = v
    coll.objects.link(e)
    return e


def raw_mesh(name, coll, V, F):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def col_box(name, coll, c, h, yaw=0.0):
    s = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h
    ob = raw_mesh("COL_" + name, coll, s, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob.location, ob.rotation_euler = c, (0, 0, yaw)
    return ob


# ============================================================================ 墙
class Wall:
    """圆角矩形墙。s 从背面正中起，逆时针（从外面看是从左往右）走一圈。d>0 往外。"""

    def __init__(self, hx, hy, r, batter=0.030, lump=0.030, seed=0, xf=None):
        self.hx, self.hy, self.r, self.batter, self.lump, self.seed, self.xf = hx, hy, r, batter, lump, seed, xf
        a, b, q = hx - r, hy - r, r * math.pi / 2
        self.seg = []
        s = 0.0
        for kind, p, ln in (("L", ((0, hy), (-1, 0)), a), ("A", ((-a, b), math.pi / 2), q), ("L", ((-hx, b), (0, -1)), 2 * b), ("A", ((-a, -b), math.pi), q),
                            ("L", ((-a, -hy), (1, 0)), 2 * a), ("A", ((a, -b), 1.5 * math.pi), q), ("L", ((hx, -b), (0, 1)), 2 * b), ("A", ((a, b), 0.0), q), ("L", ((a, hy), (-1, 0)), a)):
            self.seg.append((s, ln, kind, p))
            s += ln
        self.L = s

    def front(self, x): return self.seg[4][0] + x + self.hx - self.r
    def left(self, y): return self.seg[2][0] + self.hy - self.r - y
    def right(self, y): return self.seg[6][0] + y + self.hy - self.r
    def back(self, x): return -x if x <= 0 else self.seg[8][0] + self.hx - self.r - x

    def path(self, s):
        s = np.asarray(s, float) % self.L if np.ndim(s) else np.array([float(s) % self.L])
        P, N = np.zeros((len(s), 2)), np.zeros((len(s), 2))
        for a, ln, kind, p in self.seg:
            m = (s >= a - 1e-9) & (s <= a + ln + 1e-9)
            t = s[m] - a
            if kind == "L":
                P[m] = np.array(p[0]) + t[:, None] * np.array(p[1])
                N[m] = (p[1][1], -p[1][0])
            else:
                th = p[1] + t / max(self.r, 1e-6)
                N[m] = np.stack([np.cos(th), np.sin(th)], 1)
                P[m] = np.array(p[0]) + self.r * N[m]
        return P, N

    def noise(self, s, z, k, seed=0, oct_=1):
        """墙面噪声，绕一圈首尾相接。"""
        P, _ = self.path(s)
        z = np.broadcast_to(np.asarray(z, float), (len(P),))
        a, b = P[:, 0] + 0.37 * z, P[:, 1] + z
        return K.fbm(a * k, b * k, oct_, self.seed + seed) if oct_ > 1 else K.perlin(a * k, b * k, self.seed + seed) * 1.5

    def pos(self, s, z, d=0.0):
        P, N = self.path(s)
        z = np.broadcast_to(np.asarray(z, float), (len(P),))
        off = d - self.batter * np.maximum(z, -0.2) + self.lump * self.noise(s, z, 0.55, 5)
        q = np.column_stack([P + N * np.broadcast_to(off, (len(P),))[:, None], z])
        return self.xf(q) if self.xf else q

    def normal(self, s, z):
        e = 0.05
        n = np.cross(self.pos(np.asarray(s) + e, z) - self.pos(np.asarray(s) - e, z), self.pos(s, np.asarray(z) + e) - self.pos(s, np.asarray(z) - e))
        return unit(n)

    def yaw(self, s):
        n = self.path(s)[1][0]
        return math.atan2(n[1], n[0]) + math.pi / 2             # 正面 -Y 对准外法线

    def put(self, piece, s, z, d=0.0):
        """把按「正面朝 -Y、原点在墙面」做好的小件贴到墙上。"""
        y = self.yaw(s)
        p = self.pos(s, z, d)[0]
        return piece.turn(0, 0, y).move(*p)


def iso_lines(F, xs, zs, tol=0.011, small=0.10):
    """标量场的零等值线（方格步进），连成折线后化简。返回 [(n,2), ...]。"""
    link = {}
    nz, nx = F.shape

    def cross(a, b):
        va, vb = F[a], F[b]
        t = va / (va - vb)
        return (xs[a[1]] + (xs[b[1]] - xs[a[1]]) * t, zs[a[0]] + (zs[b[0]] - zs[a[0]]) * t)

    pts = {}
    sg = F > 0
    mix = (sg[:-1, :-1].astype(int) + sg[1:, :-1] + sg[:-1, 1:] + sg[1:, 1:])
    for j, i in np.argwhere((mix > 0) & (mix < 4)):
        c = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
        e = [(c[k], c[(k + 1) % 4]) for k in range(4) if sg[c[k]] != sg[c[(k + 1) % 4]]]
        ks = []
        for a, b in e:
            k = (min(a, b), max(a, b))
            if k not in pts:
                pts[k] = cross(*k)
            ks.append(k)
        for q in range(0, len(ks) - 1, 2):
            link.setdefault(ks[q], []).append(ks[q + 1])
            link.setdefault(ks[q + 1], []).append(ks[q])
    out, seen = [], set()
    starts = [k for k, v in link.items() if len(v) == 1] + list(link)
    for st in starts:
        if st in seen:
            continue
        line, cur, prev = [st], st, None
        seen.add(st)
        while True:
            nx_ = [k for k in link[cur] if k != prev and k not in seen]
            if not nx_:
                if len(link[cur]) > 1 and line[0] in link[cur] and len(line) > 2:
                    line.append(line[0])
                break
            prev, cur = cur, nx_[0]
            seen.add(cur)
            line.append(cur)
        P = np.array([pts[k] for k in line])
        if len(P) > 3 and np.ptp(P, axis=0).max() > small:
            out.append(rdp(P, tol))
    return out


def rdp(P, tol):
    if len(P) < 3:
        return P
    a, b = P[0], P[-1]
    ab = b - a
    q = P[1:-1] - a
    n = np.linalg.norm(ab)
    d = np.linalg.norm(q, axis=1) if n < 1e-9 else np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / n
    i = int(np.argmax(d)) + 1
    if d[i - 1] <= tol:
        return np.array([a, b])
    return np.concatenate([rdp(P[:i + 1], tol)[:-1], rdp(P[i:], tol)])


FAR = lambda n: n[1] > -0.3 and n[0] > -0.3          # 朝北、朝东的墙面


def rbox(ds, dz, hw, hh, r):
    """圆角矩形的有向距离，内部为正。"""
    qx, qz = np.abs(ds) - hw + r, np.abs(dz) - hh + r
    return -(np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r)


def outline(o, grow=0.0, n=3, wob=0.0, seed=0):
    """门窗洞的轮廓（逆时针，圆角）。o = 洞字典 s,z0,z1,w。"""
    hw, r = o["w"] / 2 + grow, min(0.05 + max(grow, 0), 0.12)
    z0, z1 = o["z0"] - grow * (0 if o.get("door") else 1), o["z1"] + grow
    pts = []
    for cx, cz, a in ((-hw + r, z0 + r, math.pi), (hw - r, z0 + r, 1.5 * math.pi), (hw - r, z1 - r, 0.0), (-hw + r, z1 - r, 0.5 * math.pi)):
        for t in np.linspace(0, math.pi / 2, n):
            rr = 0.004 if o.get("door") and cz < z0 + 2 * r else r
            c0, c1 = (cx, cz) if rr == r else (math.copysign(hw - rr, cx), z0 + rr)
            pts.append((c0 + rr * math.cos(a + t), c1 + rr * math.sin(a + t)))
    P = []
    for i, p in enumerate(pts):                                       # 直边中间再加点，边线可以不直
        q = pts[(i + 1) % len(pts)]
        m = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 0.22))
        P += [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m)]
    P = np.array(P)
    if wob:
        P += np.random.default_rng(seed + int(o["s"] * 100)).normal(0, wob, P.shape) * (P[:, 1:] > z0 + 0.03)
    return P + np.array([o["s"], 0.0])


def in_poly(P, xy):
    x, y = xy[:, 0], xy[:, 1]
    a, b = P, np.roll(P, -1, 0)
    c = np.zeros(len(xy), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        k = ((y0 > y) != (y1 > y))
        c ^= k & (x < (x1 - x0) * (y - y0) / (y1 - y0 if y1 != y0 else 1e-12) + x0)
    return c


def cdt(loops, lines, pts):
    """loops 闭合轮廓、lines 折线、pts 散点 → (顶点 (n,2), 三角 (m,3))。"""
    V, E = [], []
    for L_, closed in [(q, True) for q in loops] + [(q, len(q) > 2 and np.allclose(q[0], q[-1])) for q in lines]:
        P = L_[:-1] if closed and np.allclose(L_[0], L_[-1]) else L_
        k = len(V)
        V += [tuple(p) for p in P]
        E += [(k + i, k + i + 1) for i in range(len(P) - 1)] + ([(k + len(P) - 1, k)] if closed else [])
    V += [tuple(p) for p in pts]
    r = delaunay_2d_cdt([Vector(map(float, v)) for v in V], E, [], 0, 1e-4)
    Vo = np.array([(v.x, v.y) for v in r[0]])
    Fo = np.array([tuple(f) for f in r[2]], np.int64)
    a, b, c = Vo[Fo[:, 0]], Vo[Fo[:, 1]], Vo[Fo[:, 2]]
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    Fo = np.where((ar < 0)[:, None], Fo[:, ::-1], Fo)[np.abs(ar) > 1e-7]
    return Vo, Fo


def bilinear(F, xs, zs, p):
    fx, fz = np.clip((p[:, 0] - xs[0]) / (xs[1] - xs[0]), 0, len(xs) - 1.001), np.clip((p[:, 1] - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.001)
    i, j = fx.astype(int), fz.astype(int)
    u, v = fx - i, fz - j
    return (F[j, i] * (1 - u) + F[j, i + 1] * u) * (1 - v) + (F[j + 1, i] * (1 - u) + F[j + 1, i + 1] * u) * v


def face_stone(rng, w, h, front, sides=3, bevel=0.022, deep=0.05, tilt=0.05, jit=0.12, corner=(0.13, 0.42), lean=False):
    """嵌在墙里的一块石头，只有看得见的正面与四侧。局部：x 右、y 上、d 外凸 → 返回 (n,3)=(x,y,d), 面, 磨损, 逐点 UV。"""
    c = np.array([(-w, -h), (w, -h), (w, h), (-w, h)], float) / 2
    c += rng.normal(0, jit, (4, 2)) * np.array([min(w, h)] * 2) * 0.8
    P = []
    for i in range(4):
        a, b, n = c[i - 1], c[i], c[(i + 1) % 4]
        k0, k1 = rng.uniform(*corner, 2) * min(w, h)                                  # 两边削得不一样多，免得都成了规整的八角
        p0, p1 = b + unit(a - b) * k0, b + unit(n - b) * k1
        for t in np.linspace(0, 1, sides):
            P.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * (0.25 * (p0 + p1) + 0.5 * b) + t * t * p1)
    P = np.array(P)
    n = len(P)
    ctr = P.mean(0)
    rad = np.linalg.norm(P - ctr, axis=1, keepdims=True)
    In = ctr + (P - ctr) * (1 - np.minimum(bevel / rad, 0.45))
    tl = rng.normal(0, tilt, 2)
    fr = lambda q: front + (q - ctr) @ tl
    V = np.concatenate([np.column_stack([P, np.full(n, -deep)]), np.column_stack([P, fr(P) - bevel * 0.85]), np.column_stack([In, fr(In) + rng.normal(0, 0.003, n)]), [[*ctr, front + 0.006]]])
    i = np.arange(n)
    j = (i + 1) % n
    if lean:                                                                         # 省掉一圈倒角，侧面直接斜到正面
        V, k = np.delete(V, np.arange(n, 2 * n), 0), np.minimum((deep + front) / rad, 0.6)
        V[:n, :2] = ctr + (P - ctr) * (1 + 0.15 * k)
        return V, [(a, b, n + b, n + a) for a, b in zip(i, j)] + [(n + a, n + b, 2 * n) for a, b in zip(i, j)], np.r_[rng.uniform(0.05, 0.35, n), np.zeros(n)], np.concatenate([ctr + (P - ctr) * (1 + k), In, [ctr]]) + rng.uniform(0, 5, 2)
    F = [(a, b, n + b, n + a) for a, b in zip(i, j)] + [(n + a, n + b, 2 * n + b, 2 * n + a) for a, b in zip(i, j)] + [(2 * n + a, 2 * n + b, 3 * n) for a, b in zip(i, j)]
    wear = np.concatenate([np.zeros(n), rng.uniform(0.15, 0.75, n), np.zeros(n)])
    uv = np.concatenate([ctr + (P - ctr) * (1 + (deep + front) / rad), P, In, [ctr]]) + rng.uniform(0, 5, 2)
    return V, F, wear, uv


def trim(lay, boxes, m=0.02, least=0.13):
    """石块遇到门窗、窗板就裁短，不伸进洞里，也不在洞边留一大片空。boxes = [(s0, s1, z0, z1)]。"""
    out = []
    for s, z, w, h in lay:
        parts = [(s - w / 2, s + w / 2)]
        for a, b, z0, z1 in boxes:
            if z + h / 2 > z0 - m + 0.02 and z - h / 2 < z1 + m - 0.02:
                parts = [q for p0, p1 in parts for q in ((p0, min(p1, a - m)), (max(p0, b + m), p1)) if q[1] - q[0] > least]
        out += [((p0 + p1) / 2, z, p1 - p0, h) for p0, p1 in parts]
    return np.array(out)


def lay_stones(G, mats, wall, stones, rng, pal, front=(0.012, 0.035), gap=0.020, mat=0, sides=3, dirt=None, key="stone", deep=0.05, plain=None):
    """把 (s, z, w, h) 的石块砌到墙面坐标上。plain(外法线) → True 的那几面用简化石块（背阴、少有人走到）。"""
    tn = mats.tint(key, pal)
    for s, z, w, h in stones:
        V, F, we, uv = face_stone(rng, w - gap, h - gap, rng.uniform(*front), sides, bevel=min(0.026, 0.16 * h), deep=deep, lean=plain is not None and bool(plain(wall.path(s)[1][0])))
        ss, zz = s + V[:, 0], z + V[:, 1]
        P = wall.pos(ss, zz, V[:, 2])
        c = tn[rng.integers(0, len(tn))] * rng.normal(1, 0.045)
        c = np.repeat(c[None], len(P), 0)
        if dirt is not None:
            c = c * dirt(ss, zz)
        a = rng.uniform(0, TAU)
        uv = uv @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        G.add(K.Piece(P, F, we, np.concatenate([uv[list(f)] for f in F])), c, mat, smooth=True)


def skin(G, mats, wall, opts, rng, holes, zlo, ztop, pick, blobs, mid=(0, 1, 2), detail=0.34):
    """墙皮。holes 门窗洞；pick(石块数组) → 露出来的石块；blobs [(s,z,rs,rz)] 只掉面层的斑。
    四层：0 灰泥亮调、3 灰泥暗调（同一平面）、1 底灰、2 石缝。返回露出的石块。"""
    st = 0.045
    xs, zs = np.arange(0, wall.L + st, st), np.arange(zlo - st, ztop + 2 * st, st)
    XX, ZZ = np.meshgrid(xs, zs)
    fx, fz = XX.ravel(), ZZ.ravel()
    n1, n2, n3 = (wall.noise(fx, fz, k, q, 2).reshape(XX.shape) for k, q in ((2.2, 31), (6.0, 32), (0.9, 33)))
    lay = np.array(K.courses(rng, wall.L, ztop - zlo, size=opts["size"], jitter=0.34))
    lay[:, 1] += zlo
    lay = trim(lay[pick(lay)], [(o["s"] - o["w"] / 2, o["s"] + o["w"] / 2, o["z0"], o["z1"]) for o in holes] + list(opts.get("keep_off", ())))
    top = opts.get("top") or (lambda s: np.full(np.shape(s), ztop))
    lay = lay[lay[:, 1] + 0.30 * lay[:, 3] < np.minimum(top(lay[:, 0] - 0.45 * lay[:, 2]), top(lay[:, 0] + 0.45 * lay[:, 2]))]
    cover = np.full(XX.shape, -1.0)                                                 # 石洞：露出石块的并集
    for s, z, w, h in lay:
        i0, i1 = np.searchsorted(xs, [s - w / 2 - 0.25, s + w / 2 + 0.25])
        j0, j1 = np.searchsorted(zs, [z - h / 2 - 0.25, z + h / 2 + 0.25])
        q = rbox(XX[j0:j1, i0:i1] - s, ZZ[j0:j1, i0:i1] - z, w / 2, h / 2, 0.05)
        cover[j0:j1, i0:i1] = np.maximum(cover[j0:j1, i0:i1], q)
    if opts.get("islands") is None:
        F2 = cover + 0.010 + 0.018 * n2
    else:                                                                           # 反过来：满墙石头，只剩几片旧灰泥
        F2 = np.full(XX.shape, 0.5)
        for s, z, rs, rz in opts["islands"]:
            ds = (XX - s + wall.L / 2) % wall.L - wall.L / 2
            for _ in range(8):
                px, pz, a = rng.normal(0, 0.40 * rs), rng.normal(0, 0.40 * rz), rng.normal(0.1, 0.35)
                k = rng.uniform(0.35, 0.70)
                u_, v_ = (ds - px) * math.cos(a) + (ZZ - z - pz) * math.sin(a), (ZZ - z - pz) * math.cos(a) - (ds - px) * math.sin(a)
                F2 = np.minimum(F2, -rbox(u_, v_, k * rs, 0.6 * k * rz + 0.02, 0.05) + 0.05 * n1 + 0.05 * n2)
    F2 = np.maximum(F2, opts["base"] + 0.05 * n1 + 0.02 * n2 - ZZ)                    # 墙脚一圈全是石头
    F1 = np.maximum(F2 + opts["halo"] * np.maximum(0.55 + 2.4 * n1 + 0.7 * n2, 0.0), opts["base"] + 0.13 + 0.16 * n1 + 0.03 * n2 - ZZ)
    for s, z, rs, rz in blobs:
        ds = (XX - s + wall.L / 2) % wall.L - wall.L / 2
        near = np.where(np.hypot(ds / (2.2 * rs), (ZZ - z) / (2.2 * rz)) < 1)
        x_, z_, n_ = ds[near], ZZ[near] - z, 0.045 * n1[near] + 0.05 * n2[near]
        for _ in range(9):                                                          # 一块斑 = 九笔斜着的短刷，聚在一起，边上散一两笔
            a, k = rng.normal(0.35, 0.45), rng.uniform(0.28, 0.62)
            px, pz = rng.normal(0, 0.42 * rs), rng.normal(0, 0.42 * rz)
            u_, v_ = (x_ - px) * math.cos(a) + (z_ - pz) * math.sin(a), (z_ - pz) * math.cos(a) - (x_ - px) * math.sin(a)
            F1[near] = np.maximum(F1[near], rbox(u_, v_, k * rs, 0.5 * k * rz + 0.02, 0.05) + n_)
    F0 = 0.35 * n3 + 0.16 * n1 + 0.03 * n2 + opts.get("tone", -0.02) - 0.10 * smooth(0.5, 2.0, ZZ)
    edge = np.minimum(XX, wall.L - XX) < 0.06                                       # 接缝两侧不许有断口
    F1, F0 = np.where(edge & (ZZ > opts["base"] + 0.2), -0.2, F1), np.where(edge, -0.2, F0)
    F0 = np.where(F1 > 0.04, -0.2, F0)                                              # 面层已经掉了的地方不用再分两调
    F2 = np.where(edge & (ZZ > opts["base"] + 0.2), -0.2 if opts.get("islands") is None else 0.2, F2)
    q = np.linspace(0, wall.L, int(wall.L / 0.3) + 1)
    zz = np.linspace(zlo, float(top(np.zeros(1))[0]), 9)
    bound = np.concatenate([np.stack([q, np.full(len(q), zlo)], 1), np.stack([np.full(7, wall.L), zz[1:-1]], 1), np.stack([q, top(q)], 1)[::-1], np.stack([np.zeros(7), zz[1:-1]], 1)[::-1]])
    outs = [outline(o, wob=0.006) for o in holes]
    lines = iso_lines(F2, xs, zs) + iso_lines(F1, xs, zs) + iso_lines(F0, xs, zs, 0.022, 0.25)
    gs = np.stack(np.meshgrid(np.arange(detail / 2, wall.L, detail), np.arange(zlo + detail / 2, ztop, detail)), -1).reshape(-1, 2)
    gs += rng.uniform(-0.3, 0.3, gs.shape) * detail
    V, F = cdt([bound] + outs, lines, gs)
    ct = V[F].mean(1)
    cls = np.where(bilinear(F0, xs, zs, ct) > 0, 3, 0)
    cls = np.where(bilinear(F1, xs, zs, ct) > 0, 1, cls)
    cls = np.where(bilinear(F2, xs, zs, ct) > 0, 2, cls)
    gone = (ct[:, 1] > top(ct[:, 0]) + 1e-3) | (ct[:, 1] < zlo) | (ct[:, 0] < 0) | (ct[:, 0] > wall.L)
    for o in outs:
        gone |= in_poly(o, ct)
    cls = np.where(gone, 9, cls)
    e = {}
    for t, f in enumerate(F):
        for u, v in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            e.setdefault((min(u, v), max(u, v)), []).append((t, u, v))
    nb = [[] for _ in F]
    for ts in e.values():
        if len(ts) == 2:
            nb[ts[0][0]].append(ts[1][0])
            nb[ts[1][0]].append(ts[0][0])
    for _ in range(3):                                                               # 单独一两个三角的碎斑并到周围去
        for t, q in enumerate(nb):
            k = cls[q]
            if cls[t] != 9 and len(q) == 3:
                v, c_ = np.unique(k[k != 9], return_counts=True)
                if len(v) and v[c_.argmax()] != cls[t] and c_.max() >= 2 and (k == cls[t]).sum() == 0:
                    cls[t] = v[c_.argmax()]
    dep = {0: opts.get("thick", 0.022), 3: opts.get("thick", 0.022), 1: 0.0, 2: -0.045, 9: -0.03}
    paint = opts["paint"]
    for k in (0, 3, 1, 2):
        f = F[cls == k]
        if not len(f):
            continue
        ids, inv = np.unique(f, return_inverse=True)
        p = V[ids]
        P = wall.pos(p[:, 0], p[:, 1], dep[k])
        key = "stone" if k == 2 else "plaster"
        G.add(surf_piece(P, inv.reshape(-1, 3), p), paint(k, p[:, 0], p[:, 1]), mid[2] if k == 2 else mid[0], nrm=wall.normal(p[:, 0], p[:, 1]), occ=0.38 if k == 2 else 0.0, occk=0.45 if k == 1 else 0.8)
    Vq, col = [], []                                                                 # 断口：高的一层到低的一层之间补一圈边
    for (a, b), ts in e.items():
        if len(ts) != 2:
            continue
        for (t, u, v), (t2, _, _) in (ts, ts[::-1]):
            d0, d1 = dep[cls[t]], dep[cls[t2]]
            if cls[t] != 9 and d0 > d1 + 1e-6 and not (cls[t2] == 9 and V[[u, v], 1].min() > top(V[[u], 0])[0] - 0.02):
                s2, z2 = V[[u, v], 0], V[[u, v], 1]
                Vq.append((s2, z2, d0, d1))
                col.append(cls[t])
    if Vq:
        s2 = np.array([[a[0][0], a[0][1], a[0][1], a[0][0]] for a in Vq]).ravel()
        z2 = np.array([[a[1][0], a[1][1], a[1][1], a[1][0]] for a in Vq]).ravel()
        d2 = np.array([[a[2], a[2], a[3], a[3]] for a in Vq]).ravel()
        P = wall.pos(s2, z2, d2)
        kc = np.repeat(np.array(col), 4)
        c = np.where((kc == 1)[:, None], paint(1, s2, z2) * 0.86, paint(0, s2, z2) * np.array([0.90, 0.84, 0.74]))
        f = np.arange(len(P)).reshape(-1, 4)[:, ::-1]
        G.add(surf_piece(P, f, np.stack([s2, z2 + d2], 1)), c, mid[0])
    if opts.get("islands") is not None:                                             # 被灰泥整块盖住的石头不用砌
        lay = lay[np.max([bilinear(F2, xs, zs, lay[:, :2] + lay[:, 2:] * q) for q in ((0, 0), (0.4, 0.4), (-0.4, 0.4), (0.4, -0.4), (-0.4, -0.4))], 0) > 0]
    return lay


def flare(o, g):
    """洞口轮廓向外放大 g 米（门的底边不动）。"""
    base = outline(o, wob=0.006)
    ctr = np.array([o["s"], (o["z0"] + o["z1"]) / 2])
    q = base - ctr
    p = ctr + q * np.where(np.abs(q) > 0.12, (np.abs(q) + g) / np.maximum(np.abs(q), 1e-6), 1.0)
    if o.get("door"):
        p[:, 1] = np.where(base[:, 1] < o["z0"] + 0.02, base[:, 1] - 0.03, p[:, 1])
    return p


def reveal(G, wall, o, depth, col, mat, inner=0.10, inside=None):
    """门窗洞的侧壁：外口圆角，往里喇叭口。depth 墙厚。inside：里半截交给屋内网格，吃窗光和灯光。"""
    rings = [(0.0, -0.012), (-0.016, -0.03), (-0.016, -0.16), (inner * 0.5, -depth + 0.05), (inner + 0.012, -depth + 0.008)]
    n = len(outline(o))
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(outline(o, wob=0.006), axis=0), axis=1))]
    P = [flare(o, g) for g, _ in rings]
    V = [wall.pos(p[:, 0], p[:, 1], d) for p, (_, d) in zip(P, rings)]
    uv = [np.stack([arc, np.full(n, -d)], 1) for _, d in rings]
    for g, a, b in ((G, 0, 5),) if inside is None else ((G, 0, 3), (inside, 2, 5)):
        g.add(surf_piece(np.concatenate(V[a:b]), grid_faces(b - a, n, wrap=True), np.concatenate(uv[a:b])), col, mat, smooth=True, wear=None if g is inside else np.repeat([0.5, 0.35, 0, 0, 0][a:b], n))


# ============================================================================ 茅草屋面
class Slope:
    """坡面的共同部分：由 surf 求法线与切向。closed：u 首尾相接；lid：坡上掀起的「眼皮」（见 Gable）。"""
    closed, lid = True, None

    def frame(self, u, d, e=0.04, **k):
        """位置、法线、沿檐口方向、上坡方向。"""
        u, d = np.broadcast_arrays(np.asarray(u, float), np.asarray(d, float))
        d1 = np.minimum(d + e, self.D - 0.002)
        T_ = unit(self.surf(u, d1, **k) - self.surf(u, d1 - 2 * e, **k))
        S_ = self.surf(u + e, d, **k) - self.surf(u - e, d, **k)
        n = np.linalg.norm(S_, axis=1)
        S_ = np.where((n > 1e-4)[:, None], S_ / np.maximum(n, 1e-9)[:, None], np.stack([np.ones(len(n)), 0 * n, 0 * n], 1))
        return self.surf(u, d, **k), unit(np.cross(S_, T_)), S_, T_


class Roof(Slope):
    """四坡圆顶。u 沿檐口（米），d 沿坡向上（米）。"""
    SEC = np.array([(0.0, 0.0, 0.0), (0.15, 0.055, -0.125), (0.29, 0.050, -0.262), (0.40, -0.030, -0.345), (0.53, -0.150, -0.365), (0.86, -0.46, -0.30)])     # 檐唇断面：(弧长, 外伸, 高)

    def __init__(self, a0, b0, ridge, ze, zr, rc=1.15, seed=0, brow=(), sag=0.10, tilt=0.0, pw=(1.5, 0.80)):
        self.a0, self.b0, self.ridge, self.ze, self.zr, self.rc, self.seed, self.brow, self.sag, self.tilt, self.pw = a0, b0, ridge, ze, zr, rc, seed, brow, sag, tilt, pw
        Lf, La, Ls = 2 * (a0 - rc), rc * math.pi / 2, 2 * (b0 - rc)
        self.cut = np.cumsum([0, Lf, La, Ls, La, Lf, La, Ls, La])
        self.U = float(self.cut[-1])
        h = np.linspace(0, 1, 400)                       # 弧长 ↔ 高度比：按正面断面取
        y, z = b0 * self.w(h), (zr - ze) * h
        arc = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(z)))]
        self.D, self._h, self._a = float(arc[-1]), h, arc

    def w(self, h): return np.maximum(1 - np.clip(h, 0, 1) ** self.pw[0], 0) ** self.pw[1]

    def plan(self, u, h):
        """檐口周长坐标 → 平面点与外法线。u=0 在正面左端，向右绕。"""
        a, b = self.ridge + (self.a0 - self.ridge) * self.w(h), self.b0 * self.w(h)
        r = np.minimum(b, self.rc)
        u = np.asarray(u) % self.U
        k = np.clip(np.searchsorted(self.cut, u, "right") - 1, 0, 7)
        f = (u - self.cut[k]) / (self.cut[k + 1] - self.cut[k])
        cx, cy = a - r, b - r
        P, N = np.zeros((len(u), 2)), np.zeros((len(u), 2))

        def fall(f, c, c0, p=2.6):                                               # 草在坡面中间直着往下，快到坡脊才往里收
            c = np.maximum(c, 1e-3)
            t, tm = np.abs(f) * c0 / c, c0 / c
            return np.sign(f) * c * t / (1 + (1 - tm ** -p) * t ** p) ** (1 / p)

        for q in range(8):
            m = k == q
            if q % 2:                                                             # 转角圆弧
                th = {1: -math.pi / 2, 3: 0.0, 5: math.pi / 2, 7: math.pi}[q] + f[m] * math.pi / 2
                sx, sy = {1: (1, -1), 3: (1, 1), 5: (-1, 1), 7: (-1, -1)}[q]
                n = np.stack([np.cos(th), np.sin(th)], 1)
                P[m] = np.stack([sx * cx[m], sy * cy[m]], 1) + n * r[m][:, None]
            else:
                t = 2 * f[m] - 1
                n = np.repeat([{0: (0, -1), 2: (1, 0), 4: (0, 1), 6: (-1, 0)}[q]], m.sum(), 0).astype(float)
                x, y = fall(t, cx[m], self.a0 - self.rc), fall(t, cy[m], self.b0 - self.rc)
                P[m] = {0: np.stack([x, -b[m]], 1), 2: np.stack([a[m], y], 1), 4: np.stack([-x, b[m]], 1), 6: np.stack([-a[m], -y], 1)}[q]
            N[m] = n
        return P, N

    def eave(self, P):
        z = self.ze + 0.035 * K.perlin(P[:, 0] * 0.45 + 3.3, P[:, 1] * 0.45, self.seed) * 1.5 + self.tilt * P[:, 0]
        for x, sd, amp, wd in self.brow:                                            # 门窗上方檐口微微拱起
            z = z + amp * np.exp(-((P[:, 0] - x) / wd) ** 2) * smooth(0.0, 1.0, sd * P[:, 1] / self.b0)
        return z

    def surf(self, u, d):
        u, d = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(d, float)))
        u, d = u.ravel(), d.ravel()
        h = np.interp(np.maximum(d, 0), self._a, self._h)
        P, N = self.plan(u, h)
        P0, _ = self.plan(u, np.zeros_like(h))
        zr = self.zr - self.sag * np.exp(-((P[:, 0] - 0.2) / 1.1) ** 2) + self.tilt * P[:, 0]
        ze = self.eave(P0)
        z = ze + (zr - ze) * h
        lump = 0.055 * K.perlin(P0[:, 0] * 0.5 + h * 1.3, P0[:, 1] * 0.5 + h * 2.1, self.seed + 3) * 1.5 * (1 - h ** 3)
        m = np.maximum(-d, 0)
        out = lump * 0.6 + np.interp(m, self.SEC[:, 0], self.SEC[:, 1])
        return np.column_stack([P + N * out[:, None], z + lump * 0.7 + np.interp(m, self.SEC[:, 0], self.SEC[:, 2])])

    def crest(self, n=15):
        """脊线，两头各伸出一点。"""
        x = np.linspace(-1, 1, n) * (self.ridge + 0.16)
        t = np.clip(x / self.ridge, -1, 1) * 0.98
        P = self.surf(np.interp(t, [-1, 1], [0, self.cut[1]]), np.full(n, self.D - 0.004))
        return np.column_stack([x, P[:, 1:]])


class Gable(Slope):
    """双坡顶的一面。side=-1 正面、+1 背面。u 从（站在这一面外头看的）左山墙边量起；u 超出两头 = 包过山墙边的圆唇。
    lid = (u 中心, d 唇口, d 收口, 掀起高, 半宽)：坡上掀起一道眼皮，底下开气窗。"""
    closed = False
    SEC = Roof.SEC
    VER = np.array([(0.0, 0.0, 0.0), (0.12, 0.05, 0.07), (0.26, 0.05, 0.19), (0.40, -0.04, 0.27), (0.62, -0.55, 0.27)])       # 山墙边断面：(弧长, 外伸, 沿法线往里)

    def __init__(self, side, x0, b0, ze, zr, seed=0, sag=0.10, horn=0.10, pw=(1.18, 0.92), brow=(), lid=None):
        self.side, self.x0, self.b0, self.ze, self.zr, self.seed, self.sag, self.horn, self.pw, self.brow, self.lid = side, x0, b0, ze, zr, seed, sag, horn, pw, brow, lid
        self.U = 2 * x0
        h = np.linspace(0, 1, 400)
        y, z = b0 * self.w(h), (zr - ze) * h
        a = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(z)))]
        self.D, self._h, self._a = float(a[-1]), h, a

    w = Roof.w

    def x_of(self, u): return (np.asarray(u) - self.x0) * -self.side

    def lift(self, u, d):
        if self.lid is None:
            return 0.0
        uc, d1, d2, H, wd = self.lid
        return H * np.exp(-((u - uc) / wd) ** 2 * (1 + 0.35 * ((u - uc) / wd) ** 2)) * smooth(d2, d1, d)

    def surf(self, u, d, up=False):
        u, d = np.broadcast_arrays(np.atleast_1d(np.asarray(u, float)), np.atleast_1d(np.asarray(d, float)))
        u, d = u.ravel(), d.ravel()
        h = np.interp(np.maximum(d, 0), self._a, self._h)
        uc = np.clip(u, 0, self.U)
        m = np.maximum(-u, 0) + np.maximum(u - self.U, 0)
        x = self.x_of(uc)
        out = np.interp(m, self.VER[:, 0], self.VER[:, 1]) * np.sign(x)
        inn = np.interp(m, self.VER[:, 0], self.VER[:, 2])
        t = x / self.x0
        zr = self.zr - self.sag * np.exp(-((x + 0.4) / 1.5) ** 2) + self.horn * np.abs(t) ** 3
        ze = self.ze + 0.035 * K.perlin(x * 0.45 + 9.1, np.full(len(x), self.side * 3.7), self.seed) * 1.5 + 0.05 * t ** 2
        for xb, sd, amp, wd in self.brow:
            ze = ze + (amp * np.exp(-((x - xb) / wd) ** 2) if sd == self.side else 0)
        y = self.b0 * self.w(h)
        lump = 0.05 * K.perlin(x * 0.5, np.full(len(x), self.side * 2.2) + h * 2.1, self.seed + 3) * 1.5 * (1 - h ** 3)
        q = np.maximum(-d, 0)
        o = np.interp(q, self.SEC[:, 0], self.SEC[:, 1]) + lump * 0.6
        end = 1 - 0.42 * smooth(0.55, 0.0, np.minimum(uc, self.U - uc))
        z = ze + (zr - ze) * h + lump * 0.7 + np.interp(q, self.SEC[:, 0], self.SEC[:, 2]) * end
        k = 0.72                                                                    # 坡面法线的大致方向：山墙边往里收用
        if up:
            z = z + self.lift(uc, d)
        return np.column_stack([x + out, self.side * (y + o - inn * (1 - k)), z - inn * k])

    def split(self, u, d, L):
        """有眼皮时草束分两批：唇口以上的跟着掀起来、草尖停在唇口；唇口以下的照常，但不许顶进气窗。"""
        uc, d1, d2, H, wd = self.lid
        zone = self.lift(u, np.full(len(u), d1)) > 0.05
        over = zone & (d > d1 + 0.06)
        Lo = np.where(over, np.minimum(L, d - d1 + 0.10), L)
        dn = np.where(zone & ~over, np.minimum(d, d1 - 0.16), d)
        cross = ~zone
        return ((lambda a, b: self.frame(a, b, up=True)), over, Lo, d), (self.frame, ~over & (cross | (dn > 0.05)), L, dn)

    def crest(self, n=21):
        u = np.linspace(-0.05, self.U + 0.05, n)
        return self.surf(u, np.full(n, self.D - 0.004))


def tufts(G, fr, rng, u, d, L, w, lift, colf, mat=0, cols=3, rows=(0.0, 0.5, 1.0), tooth=(0.05, 0.16), dome=0.02, base=0.012, fan=0.0, skew=0.06, nmix=0.30, root=0.70, occ=(0.45, 0.0), back=None, wear=0.22, ntilt=0.10):
    """一批草束。u、d 是草根位置，草尖顺坡往下 L 米；每束 cols 条，尖端开叉。fr(u, d) → 位置, 法线, 横向, 上坡。"""
    n = len(u)
    L, w, lift = (np.broadcast_to(np.asarray(a, float), (n,)) for a in (L, w, lift))
    t = np.asarray(rows, float)
    q = np.linspace(-0.5, 0.5, cols + 1)
    R, C = len(t), cols + 1
    sk = rng.normal(0, skew, n)
    tt = np.broadcast_to(t[None, :, None], (n, R, C))
    qq = np.broadcast_to(q[None, None, :], (n, R, C))
    th = tt[:, -1:, 1:] * 0 + 1 + rng.uniform(*tooth, (n, 1, cols)) / L[:, None, None]      # 开叉的尖
    qh = np.broadcast_to(((q[1:] + q[:-1]) / 2)[None, None], (n, 1, cols)) + rng.normal(0, 0.06, (n, 1, cols))
    tA, qA = np.concatenate([tt.reshape(n, -1), th.reshape(n, -1)], 1), np.concatenate([qq.reshape(n, -1), qh.reshape(n, -1)], 1)
    m = tA.shape[1]
    uu = u[:, None] + qA * w[:, None] * (1 + fan * tA) + sk[:, None] * tA * L[:, None]
    dd = d[:, None] - tA * L[:, None]
    P, N, S_, T_ = fr(uu.ravel(), dd.ravel())
    hh = base + lift[:, None] * tA ** 1.2 * np.where(tA > 1, 0.92, 1) + dome * (1 - 4 * qA ** 2) * (0.35 + 0.65 * np.minimum(tA, 1)) + rng.normal(0, 0.004, (n, m))
    P = P + N * hh.ravel()[:, None]
    a, b = rng.normal(0, ntilt, (2, n))
    Nn = unit(N + S_ * (np.repeat(a, m) + nmix * 2 * qA.ravel())[:, None] + T_ * np.repeat(b, m)[:, None])
    c = np.repeat(colf(u, d - L * 0.6)[:, None], m, 1) * rng.normal(1, 0.035, (n, 1, 1))
    lane = rng.normal(1, 0.04, (n, C))
    lanes = np.concatenate([np.repeat(lane[:, None], R, 1).reshape(n, -1), lane[:, 1:]], 1)
    sh = root + (1 - root) * np.minimum(tA * 1.6, 1) + 0.06 * np.maximum(tA - 0.9, 0)
    c = c * (lanes * sh)[..., None]
    F = [(r * C + k + 1, r * C + k, (r + 1) * C + k, (r + 1) * C + k + 1) for r in range(R - 1) for k in range(cols)]
    F3 = [((R - 1) * C + k + 1, (R - 1) * C + k, R * C + k) for k in range(cols)]
    o = (np.arange(n) * m)[:, None, None]
    fa = (np.array(F)[None] + o).reshape(-1, 4).tolist() + (np.array(F3)[None] + o).reshape(-1, 3).tolist()
    ro = rng.uniform(0, 8, (n, 2))
    uv = np.stack([ro[:, :1] - tA * L[:, None], ro[:, 1:] + qA * w[:, None]], -1).reshape(-1, 2)
    corner = np.concatenate([np.array(f) for f in fa])
    oc = occ[0] + (occ[1] - occ[0]) * np.clip(tA * 1.5, 0, 1)
    we = wear * np.clip((tA - 0.75) / 0.25, 0, 1) * rng.uniform(0.2, 1.0, (n, 1))
    G.add(K.Piece(P, fa, None, uv[corner]), c.reshape(-1, 3), mat, nrm=Nn, occ=oc.ravel(), wear=we.ravel())
    if back is not None:                                     # 檐口的草要从下面也看得见，补一层朝里的背面
        fb = [f[::-1] for f in fa]
        G.add(K.Piece(P - N * 0.004, fb, None, uv[np.concatenate([np.array(f) for f in fb])]), c.reshape(-1, 3) * back, mat, nrm=-Nn, occ=0.5)


def spread(rng, roof, d, gap, jit=0.35, keep=None):
    """在坡面高度 d 上按真实间距铺一圈落点，返回 (u, 该处 u 的实际伸缩)。"""
    u = np.linspace(0, roof.U, 721)
    P = roof.surf(u, np.full(len(u), d))
    ds = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.r_[0, np.cumsum(ds)]
    n = max(3, int(s[-1] / gap))
    q = (np.arange(n) + 0.5 + rng.uniform(-jit, jit, n)) * s[-1] / n
    uu = np.interp(q, s, u)
    k = np.maximum(np.interp(uu, 0.5 * (u[1:] + u[:-1]), ds / np.diff(u)), 0.12)
    if keep is not None:
        m = keep(roof.surf(uu, np.full(len(uu), d)))
        uu, k = uu[m], k[m]
    return uu, k


def straw_color(roof, mats, rng, gold, old, moss, moss_amt=1.0):
    """草色：几块大色斑铺开整面金黄；朝北朝东、靠檐口的地方转灰、生苔；零星几束深色当笔触。"""
    g, o, m = (mats.tint("thatch", c) for c in (gold, old, moss))

    def f(u, d):
        P, N, _, _ = roof.frame(u, d)
        a = K.fbm(P[:, 0] * 0.55 + P[:, 2] * 0.4, P[:, 1] * 0.55 + P[:, 2] * 0.9, 2, roof.seed + 40)
        b = K.fbm(P[:, 0] * 1.1 + 7, P[:, 1] * 1.1 + P[:, 2], 2, roof.seed + 41)
        i = np.clip(((a * 0.9 + 0.5) * len(g) + rng.normal(0, 0.45, len(u))).astype(int), 0, len(g) - 1)
        c = g[i]
        shade = smooth(0.05, 0.75, N[:, 0] * 0.65 + N[:, 1] * 0.75)                  # 背阴程度
        k = np.clip(0.75 * shade + 0.5 * smooth(0.1, 0.5, b), 0, 1)[:, None]
        c = c * (1 - 0.7 * k) + o[rng.integers(0, len(o), len(u))] * 0.7 * k
        w = moss_amt * smooth(0.02, 0.42, b + 0.42 * shade - 0.16 - 0.10 * d / roof.D) * (0.25 + 0.75 * shade)
        w = (w * (0.6 + 0.8 * rng.random(len(u))))[:, None].clip(0, 0.85)
        c = c * (1 - w) + m[rng.integers(0, len(m), len(u))] * w
        return c * np.where(rng.random(len(u)) < 0.06, 0.80, 1.0)[:, None]
    return f


def thatch(G, roof, mats, rng, colf, courses, gap=0.158, avoid=None, fringe=1.0, seg=66):
    """整张草顶：底壳 + 一层压一层的草束 + 檐口三圈垂草。avoid(P) → True 的地方不长草（烟囱脚）。
    roof.closed：四坡顶绕一圈；双坡顶每面各调一次，两头包过山墙的边。"""
    keep = None if avoid is None else (lambda P: ~avoid(P))
    wrap = roof.closed
    d = np.r_[-0.86, -0.62, -0.46, -0.34, -0.22, -0.10, np.linspace(0, 1, 11) ** 1.05 * roof.D]
    u = np.linspace(0, roof.U, seg, endpoint=False) if wrap else np.r_[-0.62, -0.40, -0.26, -0.12, np.linspace(0, roof.U, seg), roof.U + np.array([0.12, 0.26, 0.40, 0.62])]
    nu = len(u)
    uu, dd = np.tile(u, len(d)), np.repeat(d, nu)
    P, N, _, _ = roof.frame(uu, dd)
    under = (dd < -0.3) | (uu < -0.3) | (uu > roof.U + 0.3)
    c = colf(uu, dd) * np.where(under, 0.55, 0.86)[:, None]
    F = grid_faces(len(d), nu, wrap=wrap)
    uvc = np.stack([-dd, uu], 1)[F.ravel()]
    if wrap:
        uvc.reshape(-1, 4, 2)[np.arange(len(F)) % nu == nu - 1, 1:3, 1] = roof.U
    if not wrap:
        fu, fd = uu[F].mean(1), dd[F].mean(1)
        hole = (fd < -0.34) & ((fu < 0.32) | (fu > roof.U - 0.32))            # 檐角底面剪掉，由墙角的垫石收口
        F, uvc = F[~hole], uvc.reshape(-1, 4, 2)[~hole].reshape(-1, 2)
    G.add(K.Piece(P, F.tolist(), None, uvc), c, 0, nrm=N, occ=np.where(under, 0.75, 0.30))
    m = (np.r_[-0.30, -0.60, -0.90])                                      # 檐内暗藏一层朝下的面：投影只认背光面，没有它墙顶会漏进一条光
    q = roof.surf(np.tile(u, 3), np.repeat(m, nu)) + UP * 0.17
    G.add(K.Piece(q, grid_faces(3, nu, wrap=wrap, flip=True).tolist()), mats.tint("thatch", "#6B5434"), 0, occ=0.8)
    top = roof.D
    for k in range(courses):                                              # 自下而上，每层起点错开，层线不整齐
        f = (k + 0.92) / courses
        d0 = f * top
        u, sc = spread(rng, roof, max(d0 - 0.35, 0.05), gap * rng.uniform(0.92, 1.08), keep=keep)
        if not wrap:                                                      # 山墙边：草束一直包到侧面
            m = 7
            u, sc = np.r_[u, rng.uniform(-0.36, 0.04, m), roof.U + rng.uniform(-0.04, 0.36, m)], np.r_[sc, np.full(2 * m, 1.0)]
        n = len(u)
        L = rng.uniform(0.80, 1.06, n) * (1.0 if k else 0.92)
        dr = np.minimum(d0 + np.clip(rng.normal(0, 0.08, n), -0.10, 0.16), top - 0.02)
        rows = (0.0, 0.45, 1.0) if k else (0.0, 0.4, 0.75, 1.0)
        for fr, m, L_, dr_ in (((roof.frame, np.ones(n, bool), L, dr),) if roof.lid is None else roof.split(u, dr, L)):
            if m.any():
                tufts(G, fr, rng, u[m], dr_[m], L_[m], rng.uniform(0.17, 0.30, m.sum()) / sc[m], rng.uniform(0.035, 0.075, m.sum()), colf, rows=rows)
    # 檐口：外圈顺坡挑出去，中圈往下垂，内圈在底下压暗
    for d0, L, lean, gp, shade_, bk in ((0.12, 0.44, None, 0.110, 1.0, None), (-0.13, 0.27, 0.34, 0.100, 0.92, 0.5), (-0.33, 0.20, -0.10, 0.175, 0.62, 0.5)):
        u, sc = spread(rng, roof, max(d0, 0.0), gp / fringe)
        n = len(u)
        hang(G, roof, rng, u, d0 + rng.normal(0, 0.03, n), d0, L * rng.uniform(0.75, 1.2, n), rng.uniform(0.12, 0.20, n) / sc, lean, lambda a, b, k=shade_: colf(a, np.maximum(b, 0)) * k, bk)


def hang(G, roof, rng, u, d, d0, L, w, lean, colf, back, mat=0):
    """檐口的垂草。lean=None 顺着坡面走；否则从 d0 起沿固定方向直着垂，lean 是往外撇多少。"""
    def fr(uq, dq):
        P, N, S_, T_ = roof.frame(uq, np.full(len(uq), d0))
        o = unit(np.cross(S_, UP) * np.array([1, 1, 0]))
        g = unit(o * lean - UP)
        return P + g * (d0 - dq)[:, None], unit(np.cross(S_, -g)), S_, -g
    free = lean is not None
    tufts(G, fr if free else roof.frame, rng, u, d, L, w, rng.uniform(0.02, 0.05, len(u)), colf, mat, rows=(0.0, 1.0) if free else (0.0, 0.55, 1.0), tooth=(0.03, 0.12),
          occ=(0.45, 0.10) if free else (0.35, 0.0), back=back, dome=0.014, root=0.62, cols=3 if free else 4)


def ridge_cap(G, lanes, line, mats, rng, colf, wood, rope, avoid=None, roll="#D09A48"):
    """屋脊：再压一层厚草，两道草绳箍住，绳间用劈开的榛木条打叉，一根根木钉别住；脊缝上横压一条草卷。
    lanes 是脊两侧的坡面（四坡顶只有一张，首尾相接）；line 是脊线折线 (n,3)。"""
    keep = None if avoid is None else (lambda P: ~avoid(P))
    P = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] 
    e = np.minimum(s, s[-1] - s)
    r = 0.095 * (0.25 + 0.75 * smooth(0.0, 0.45, e)) * rng.uniform(0.85, 1.15, len(s))
    P = P + UP * (0.030 - 0.30 * np.maximum(0.28 - e, 0))[:, None]
    ok = np.ones(len(P), bool) if keep is None else keep(P)
    b = 0
    while b < len(P):                                                     # 烟囱把草卷断开
        if not ok[b]:
            b += 1
            continue
        a = b
        while b < len(P) and ok[b]:
            b += 1
        if b - a > 1:
            G.add(K.tube(P[a:b], r[a:b], 9, rng, 0.05), mats.tint("thatch", roll) * rng.normal(1, 0.05, (9 * (b - a), 1)), 0, smooth=True, wear=0.1)
    for roof in lanes:
        u, sc = spread(rng, roof, roof.D - 0.45, 0.100, keep=keep)
        n = len(u)
        tufts(G, roof.frame, rng, u, np.full(n, roof.D - 0.015), rng.uniform(0.66, 0.80, n), rng.uniform(0.17, 0.25, n) / sc, rng.uniform(0.085, 0.11, n), lambda a, b: colf(a, b) * 0.96, rows=(0.0, 0.40, 1.0), tooth=(0.04, 0.10), dome=0.03, base=0.05)
        for dd, rr in ((0.27, 0.019), (0.52, 0.022)):
            u = np.linspace(0, roof.U, 90)
            Q, N, _, _ = roof.frame(u, np.full(len(u), roof.D - dd))
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
            q = np.linspace(0, s[-1], max(12, int(s[-1] / 0.27)))
            uq = np.interp(q, s, u)
            Q, N, _, _ = roof.frame(uq, roof.D - dd + 0.012 * np.sin(q * 3.1) + rng.normal(0, 0.006, len(q)))
            Q = Q + N * (0.085 if dd < 0.4 else 0.112)
            if roof.closed:
                Q[-1] = Q[0]
            ok = np.ones(len(Q), bool) if keep is None else keep(Q)
            cut = np.flatnonzero(np.diff(np.r_[False, ok, False].astype(int)))          # 遇烟囱断开
            for a, b in zip(cut[::2], cut[1::2]):
                if b - a > 2:
                    G.add(K.tube(Q[a:b], rr, 4, rng, 0.05, caps=False), rope, 1, smooth=True)
        m = max(6, int(s[-1] / 0.46))
        for i in range(m):                                                # 打叉的木条
            a, b = np.interp([i / m, (i + 1) / m], np.linspace(0, 1, len(uq)), uq)
            for x, y in ((a, b), (b, a)):
                Q, N, _, _ = roof.frame(np.array([x, (x + y) / 2, y]), roof.D - np.array([0.28, 0.40, 0.52]))
                Q = Q + N * np.array([[0.095], [0.11], [0.120]])
                if keep is None or keep(Q).all():
                    G.add(K.tube(Q, 0.011, 3, rng, 0.05), wood * rng.uniform(0.85, 1.15), 1, smooth=True)
            Q, N, S_, T_ = roof.frame(np.array([a]), np.array([roof.D - 0.52]))
            G.add(K.tube(np.array([Q[0] + N[0] * 0.09 + T_[0] * 0.05, Q[0] + N[0] * 0.17 - T_[0] * 0.02]), [0.013, 0.016], 4, rng), wood * 0.9, 1)


# ============================================================================ 门窗与石作
WOOD = ["#8A6646", "#7D5B3E", "#95724F", "#6F5138"]
WOOD_OLD = ["#8F7A63", "#7F6B56", "#9A866D"]
STONES = ["#C6AC84", "#B89D74", "#AD9A7C", "#C0B090", "#A08D70", "#B3A58E"]
def house_mats(mats, inside=False):
    k = "in_" if inside else ""
    return [mats.m[k + "stone"], mats.m[k + "plaster"], mats.m[k + "wood"], mats.m[k + "iron"], mats.m["glass"], mats.m["lamp"], mats.m[k + "dark"], mats.m[k + "quilt"], mats.m[k + "thatch"], mats.m[k + "plant"]]


STONE, PLAS, WOODM, IRON, GLASS, LAMP, DARK, QUILT, STRAW, PLANT = range(10)


def beam(G, rng, a, b, w, t, col, mat=WOODM, up=(0, 0, 1), **k):
    """两点之间一根方木。w 横向宽，t 朝 up 的厚。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = K.plank(rng, float(np.linalg.norm(b - a)), w, t, **k)
    p.V = p.V @ K.frame(b - a, up).T + a
    G.add(p, col, mat, smooth=k.get("bevel", 0.007) > 0.012)
    return p


def window(G, mats, wall, o, rng, coll, name, nx=4, nz=2, wood="#7A5A40", lintel=True, sill=True, depth=0.13, split=True, inside=None, shutters=None):
    """内缩的格子窗：外框、粗中梃、细窗棂、一整块玻璃（自带布帘的画），外窗台和木过梁。"""
    s, w, z0, z1 = o["s"], o["w"], o["z0"], o["z1"]
    zc, h = (z0 + z1) / 2, z1 - z0
    put = lambda p, c, m=WOODM, **k: G.add(wall.put(p, s, zc), c, m, **k)
    wc = lambda: mats.tint("wood", wood) * rng.uniform(0.86, 1.12)
    vert = lambda L, Wd, T_, **k: K.plank(rng, L, Wd, T_, **k).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2)      # 竖料：长沿 z，宽沿 x
    for sx in (-1, 1):
        put(vert(h, 0.075, 0.09, segs=2).move(sx * (w / 2 - 0.035), depth, -h / 2), wc())
    for sz, tk in ((-1, 0.085), (1, 0.075)):
        put(K.plank(rng, w - 0.06, 0.09, tk, segs=2).move(-w / 2 + 0.03, depth, sz * (h / 2 - 0.035)), wc())
    iw, ih = w - 0.14, h - 0.14
    for i in range(1, nx):
        mid = split and nx % 2 == 0 and i == nx // 2
        put(vert(ih, 0.060 if mid else 0.026, 0.055 if mid else 0.034, segs=1, warp=0.002).move(-iw / 2 + iw * i / nx, depth + 0.01, -ih / 2), wc())
    for j in range(1, nz):
        put(K.plank(rng, iw, 0.034, 0.026, segs=2, warp=0.002).move(-iw / 2, depth + 0.012, -ih / 2 + ih * j / nz), wc())
    g = K.Piece([(-iw / 2, depth + 0.03, -ih / 2), (iw / 2, depth + 0.03, -ih / 2), (iw / 2, depth + 0.03, ih / 2), (-iw / 2, depth + 0.03, ih / 2)], [(0, 1, 2, 3)], None, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float))
    put(g, (1, 1, 1), GLASS)
    if sill:
        put(K.plank(rng, w + 0.26, 0.25, 0.062, bevel=0.014, segs=3).move(-w / 2 - 0.13, -0.015, -h / 2 - 0.022), mats.tint("wood", "#8B6E50"))
    if lintel:
        put(K.plank(rng, w + 0.46, 0.14, 0.145, bevel=0.018, segs=3, warp=0.008).move(-w / 2 - 0.23, 0.012, h / 2 + 0.085), mats.tint("wood", "#7E6147"))
    if inside is not None:                                               # 里窗台：一块厚木板
        inside.add(wall.put(K.plank(rng, w + 0.16, 0.26, 0.045, segs=2).move(-w / 2 - 0.08, 0.36, -h / 2 + 0.012), s, zc), mats.tint("wood", "#A98A64"), WOODM)
    if shutters:
        for sx in (-1, 1):
            c = mats.tint("wood", shutters)
            x0 = sx * (w / 2 + 0.05)
            for k in range(3):
                put(vert(h + 0.02, 0.118, 0.026, segs=2).move(x0 + sx * (0.06 + 0.122 * k), -0.055 - 0.012 * k * rng.uniform(0.4, 1), -h / 2 - 0.01), c * rng.uniform(0.85, 1.12))
            for zz in (-0.30, 0.30):
                put(K.plank(rng, 0.36, 0.022, 0.07, segs=1).move(x0 if sx > 0 else x0 - 0.36, -0.090, zz * h), c * 0.85)
    y = wall.yaw(s)
    empty("MARK_window_" + name, coll, wall.pos(s, zc, 0.02)[0], y, w=w, h=h)


def door(name, coll, mats, wall, o, rng, wood, open_=1.75, wreath=None, battens=(0.32, 0.98, 1.66), ajar=0.0):
    """厚木板门：竖板拼、三道横档、铁合页、门环。物体原点在合页上，绕 z 转正角度 = 往屋里开。"""
    fw = 0.075
    w, h = o["w"] - 2 * fw, o["z1"] - o["z0"] - fw
    g = Geo()
    n = 5
    ws = rng.uniform(0.85, 1.15, n)
    ws = ws / ws.sum() * (w - 0.012)
    x = 0.006
    for k in range(n):
        g.add(K.plank(rng, h - 0.03, ws[k] - 0.006, 0.05, bevel=0.009, segs=3, warp=0.003).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2).move(x + ws[k] / 2, 0.0, 0.02), mats.tint("wood", wood) * rng.uniform(0.82, 1.12), 0)
        x += ws[k]
    g.add(K.plank(rng, h - 0.05, w - 0.03, 0.012, segs=1, warp=0.0).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2).move(w / 2, 0.012, 0.03), mats.tint("wood", "#4A3626"), 0)
    for z in battens:
        g.add(K.plank(rng, w - 0.10, 0.030, 0.115, bevel=0.010, segs=2, warp=0.003).move(0.05, -0.038, z), mats.tint("wood", wood) * rng.uniform(0.72, 0.88), 0)
    for z in (battens[0], battens[-1]):                                  # 合页：长铁条，头上打卷，钉三颗钉
        L = w * 0.62
        g.add(K.plank(rng, L, 0.010, 0.045, bevel=0.003, segs=2, taper=0.45, warp=0.002).move(0.0, -0.058, z), (1, 1, 1), 1)
        g.add(K.tube([(0.0, -0.035, z - 0.05), (0.0, -0.035, z + 0.05)], 0.018, 6), (1, 1, 1), 1, smooth=True)
        for q in (0.18, 0.5, 0.82):
            g.add(K.stone(rng, 0.022, 0.014, 0.022, n=1, cuts=0).move(q * L, -0.066, z), (1.3, 1.3, 1.3), 1, smooth=True)
    a = np.linspace(0, TAU, 13)
    hx, hz = w - 0.13, 1.12
    g.add(K.tube(np.stack([hx + 0.055 * np.sin(a), np.full(13, -0.052), hz - 0.055 + 0.055 * np.cos(a)], 1), 0.0085, 5, caps=False), (1.2, 1.2, 1.2), 1, smooth=True)
    g.add(K.stone(rng, 0.075, 0.02, 0.10, n=1, cuts=0).move(hx, -0.034, hz - 0.01), (1, 1, 1), 1)
    if wreath is not None:
        wreath(g, rng, (w / 2, -0.075, 1.38))
    ob = g.mesh("DOOR_main", coll, [mats.m["wood"], mats.m["iron"], mats.m["plant"]], occ=dict(dist=0.12, floor=False, strength=0.8))
    x0 = o["w"] / 2 - fw
    y = wall.yaw(o["s"])
    p = wall.pos(o["s"], o["z0"], 0.0)[0]
    ob.location = p + rot(0, 0, y) @ np.array([-x0, 0.15, 0.0])
    ob.rotation_euler = (0, 0, y + ajar)
    ob["open"] = open_ - ajar
    empty("MARK_door_" + name, coll, p + rot(0, 0, y) @ np.array([0, -0.25, 0.0]), y, w=w, h=h)
    return ob


def door_frame(G, mats, wall, o, rng, wood="#6E523B", sillc="#BDAF96"):
    """门框与石门槛。"""
    s, z0, h, w = o["s"], o["z0"], o["z1"] - o["z0"], o["w"]
    c = lambda: mats.tint("wood", wood) * rng.uniform(0.88, 1.1)
    for sx in (-1, 1):
        G.add(wall.put(K.plank(rng, h, 0.080, 0.15, bevel=0.012, segs=3).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2).move(sx * (w / 2 - 0.036), 0.13, 0), s, z0), c(), WOODM)
    G.add(wall.put(K.plank(rng, w, 0.15, 0.085, bevel=0.012, segs=2).move(-w / 2, 0.13, h - 0.036), s, z0), c(), WOODM)
    G.add(wall.put(K.plank(rng, w + 0.50, 0.12, 0.17, bevel=0.022, segs=3, warp=0.010).move(-w / 2 - 0.25, 0.02, h + 0.09), s, z0), mats.tint("wood", "#7E6147"), WOODM)
    G.add(wall.put(K.stone(rng, w + 0.10, 0.52, 0.16, n=3, corner=0.14, rough=0.03, cuts=1).move(0, 0.12, -0.082), s, z0), mats.tint("stone", sillc), STONE)


def chimney(G, mats, rng, at, base, top, hx, hy, lean, coll, pal=STONES, pot=True, size=(0.34, 0.20), name="main", cream=None, plain=FAR):
    """歪一点的石烟囱：逐层砌石、出挑的压顶、一只陶烟囱帽。"""
    R = rot(lean[1], lean[0], 0.06)
    xf = lambda q: q @ R.T + np.array([at[0], at[1], base])
    H = top - base
    w = Wall(hx, hy, 0.05, 0.028, 0.012, 77, xf)
    n = 44
    s, z = np.tile(np.linspace(0, w.L, n, endpoint=False), 2), np.repeat([0.0, H], n)
    G.add(surf_piece(w.pos(s, z, -0.012), grid_faces(2, n, wrap=True), np.stack([s, z], 1)), mats.tint("plaster", "#C8B690"), PLAS, smooth=True, occ=0.35)
    lay = K.courses(rng, w.L, H - 0.02, size=size, jitter=0.30)
    a = [r for r in lay if cream is None or rng.random() > cream]
    lay_stones(G, mats, w, a, rng, pal, front=(0.016, 0.040), gap=0.016, mat=STONE, sides=2, plain=plain)
    if cream:                                                             # 还剩着旧灰泥的石块：浅色、贴得更平
        lay_stones(G, mats, w, [r for r in lay if r not in a], rng, ["#E9DCC0", "#E2D3B3"], front=(0.020, 0.030), gap=0.006, mat=STONE, sides=2, plain=plain)
    b = K.stone(rng, 2 * hx + 0.20, 2 * hy + 0.20, 0.10, n=4, corner=0.10, rough=0.03, cuts=2, skew=0.02).move(0, 0, H + 0.04)            # 压顶：一整块扁石
    b.V = xf(b.V)
    G.add(b, mats.tint("stone", pal[0]) * 1.02, STONE, smooth=True)
    tip = H + 0.10
    if pot:
        pr = [(0.150, H + 0.05), (0.150, H + 0.16), (0.118, H + 0.20), (0.108, H + 0.42), (0.135, H + 0.45), (0.138, H + 0.50), (0.100, H + 0.50), (0.092, H + 0.30)]
        b = K.lathe(pr, 14, rng, 0.012)
        b.V = xf(b.V + np.array([0.02, 0.0, 0.0]))
        G.add(b, mats.tint("plaster", "#C2714C"), PLAS, smooth=True)
        tip = H + 0.50
    empty("MARK_smoke_" + name, coll, xf(np.array([[0.02, 0.0, tip]]))[0])
    return w


# ============================================================================ 草木（与 MAT_M4_Plant 同一画法：颜色全在顶点上）
def lin(hexes):
    return np.array([K.to_lin(h) for h in hexes])


def leaves(G, rng, C, Nr, size, cols, mat=PLANT, sway=0.0, wide=0.62, droop=0.35, occ=0.0, soft=0.55, fine=False):
    """一批叶片（每片 2 三角，沿中脉微折；fine 时叶形更圆，4 三角）。Nr 是所在叶团的外法线：叶面多半朝外，法线向团面靠拢，整丛才成片受光。"""
    n = len(C)
    size = np.broadcast_to(np.asarray(size, float), (n,))
    Nr = unit(Nr)
    r = unit(rng.normal(0, 1, (n, 3)))
    ax = unit(np.cross(Nr, r) + np.array([0, 0, -droop]))
    nf = unit(Nr + 0.55 * r)
    ax = unit(ax - nf * np.sum(ax * nf, 1, keepdims=True))
    sd = np.cross(nf, ax)
    a = size[:, None]
    at = lambda x, y, z: C + ax * a * x + sd * a * wide * y + nf * a * z
    V = np.stack([at(-0.5, 0, 0), at(-0.12, 0.5, 0.05), at(0.22, 0.36, 0.02), at(0.5, 0, -0.08), at(0.22, -0.36, 0.02), at(-0.12, -0.5, 0.05)], 1)
    if not fine:
        V = V[:, [0, 1, 3, 5]]
    m = V.shape[1]
    o = np.arange(n)[:, None, None] * m
    F = (np.array([(0, 1, 2, 3), (0, 3, 4, 5)] if fine else [(0, 1, 2), (0, 2, 3)])[None] + o).reshape(-1, 4 if fine else 3).tolist()
    fm = lambda q: np.repeat(np.broadcast_to(np.asarray(q, float), (n,)), m)
    G.add(K.Piece(V.reshape(-1, 3), F, None, np.zeros((sum(map(len, F)), 2))), np.repeat(cols, m, 0), mat, nrm=np.repeat(unit(soft * Nr + (1 - soft) * nf + 0.12 * UP), m, 0), occ=fm(occ), sway=fm(sway))


def blossoms(G, rng, C, Nr, R, cols, eye="#E8B93E", mat=PLANT, sway=0.0, petals=5, cup=0.15):
    """一批小花：petals 片花瓣，中间一点花心。"""
    n = len(C)
    if not n:
        return
    R = np.broadcast_to(np.asarray(R, float), (n,))[:, None]
    Nr = unit(Nr + rng.normal(0, 0.28, (n, 3)))
    a = unit(np.cross(Nr, unit(rng.normal(0, 1, (n, 3)))))
    b = np.cross(Nr, a)
    V, c = [], []
    for k in range(petals):
        t0 = TAU * k / petals
        for t, r, z in ((t0, 0.10, 0.0), (t0 - 0.46, 0.78, cup), (t0, 1.05, cup * 0.8), (t0 + 0.46, 0.78, cup)):
            V.append(C + (a * math.cos(t) + b * math.sin(t)) * R * r + Nr * R * z)
            c.append(cols * (0.86 if r < 0.2 else 1.0))
    F = [(4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3) for k in range(petals)]
    e = 4 * petals
    for k in range(4):
        t = TAU * k / 4
        V.append(C + (a * math.cos(t) + b * math.sin(t)) * R * 0.26 + Nr * R * (cup * 0.6 + 0.05))
        c.append(np.repeat(K.to_lin(eye)[None], n, 0))
    F.append((e, e + 1, e + 2, e + 3))
    m = len(V)
    V, c = np.stack(V, 1).reshape(-1, 3), np.stack(c, 1).reshape(-1, 3)
    fa = (np.array(F)[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 4).tolist()
    G.add(K.Piece(V, fa, None, np.zeros((4 * len(fa), 2))), c, mat, nrm=np.repeat(unit(Nr + 0.25 * UP), m, 0), sway=np.repeat(np.broadcast_to(np.asarray(sway, float), (n,)), m))


def grass(G, rng, B_, H, W_, cols, mat=PLANT, lean=0.35, sway=0.05, nrm=None):
    """一批草叶：三节，弯着收尖。"""
    n = len(B_)
    H, W_ = np.broadcast_to(np.asarray(H, float), (n,)), np.broadcast_to(np.asarray(W_, float), (n,))
    a = rng.uniform(0, TAU, n)
    dr = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    sd = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    ln = rng.uniform(0.3, 1.0, n) * lean
    V, c, sw = [], [], []
    for t, w in ((0, 1.0), (0.4, 0.9), (0.75, 0.55), (1.0, 0.0)):
        p = B_ + UP * (H * (t - 0.18 * ln * t * t))[:, None] + dr * (H * ln * t ** 1.8)[:, None]
        for s in ((-1, 1) if w else (0,)):
            V.append(p + sd * (s * w * W_ / 2)[:, None])
            c.append(cols * (0.62 + 0.45 * t))
            sw.append(np.full(n, sway * t ** 1.5) * H / 0.4)
    m = len(V)
    F4, F3 = [(0, 1, 3, 2), (2, 3, 5, 4)], [(4, 5, 6)]
    o = (np.arange(n) * m)[:, None, None]
    fa = (np.array(F4)[None] + o).reshape(-1, 4).tolist() + (np.array(F3)[None] + o).reshape(-1, 3).tolist()
    N = np.repeat((unit(UP * 0.9 + dr * 0.35) if nrm is None else np.broadcast_to(nrm, (n, 3))), m, 0)
    G.add(K.Piece(np.stack(V, 1).reshape(-1, 3), fa, None, np.zeros((sum(map(len, fa)), 2))), np.stack(c, 1).reshape(-1, 3), mat, nrm=N, sway=np.stack(sw, 1).ravel())


GREEN = ["#5C8F33", "#6FA63A", "#4C7C34", "#86B848", "#3F6B36"]
ROSE, WHITE_, YEL, BLUE_, RED_ = ["#E88BA0", "#F2A9B5", "#DB6C88", "#F7CDD0"], ["#FBF6E8", "#F4EBD6"], ["#F2C445", "#E9A92F"], ["#7C8FD0", "#9AA6E0", "#6B79BE"], ["#D8503E", "#C23B34", "#E8705A"]


def pick_cols(rng, hexes, n, jit=0.08):
    return lin(hexes)[rng.integers(0, len(hexes), n)] * rng.normal(1, jit, (n, 1))


def bush(G, rng, c, r, n, size, greens=GREEN, flowers=None, nf=0, fr=0.03, sway=0.03, low=0.15):
    """一丛：叶子铺在椭球面上，底下暗、顶上亮；花开在朝上朝外的一面。r = (rx, ry, rz)。"""
    r = np.asarray(r, float)
    d = unit(rng.normal(0, 1, (n, 3)) * np.array([1, 1, 0.9]) + np.array([0, 0, 0.45]))
    d[:, 2] = np.maximum(d[:, 2], -low)
    k = rng.uniform(0.45, 1.05, n)[:, None] ** 0.8
    P = np.asarray(c) + d * r * k
    h = d[:, 2] * k[:, 0]
    col = pick_cols(rng, greens, n) * (0.55 + 0.55 * smooth(-0.1, 0.8, h))[:, None]
    leaves(G, rng, P, d, rng.uniform(*size, n), col, sway=sway * np.maximum(h, 0), occ=0.45 * (1 - smooth(0.0, 0.7, h)))
    if nf:
        d = unit(rng.normal(0, 1, (nf, 3)) + np.array([0, -0.3, 0.8]))
        d[:, 2] = np.abs(d[:, 2])
        blossoms(G, rng, np.asarray(c) + d * r * rng.uniform(0.98, 1.14, nf)[:, None], d, rng.uniform(0.75, 1.2, nf) * fr, pick_cols(rng, flowers, nf, 0.05), sway=sway)


def hollyhock(G, rng, p, H, cols):
    """蜀葵：一根高秆，自下而上由大到小开着碗口大的花，底下几片大叶。"""
    p = np.asarray(p, float)
    t = np.linspace(0, 1, 6)
    b = rng.normal(0, 0.05, 2)
    pts = p + np.stack([b[0] * t ** 2, b[1] * t ** 2, H * t], 1)
    G.add(K.tube(pts, np.linspace(0.013, 0.005, 6), 4), K.to_lin("#6B9440"), PLANT, smooth=True, sway=np.repeat(0.05 * t ** 2, 4))
    n = int(H / 0.052)
    q = np.linspace(0.30, 0.97, n)
    a = np.arange(n) * 2.4 + rng.uniform(0, 6)
    d = np.stack([np.cos(a), np.sin(a) - 0.45, 0.25 + 0 * a], 1)
    r = 0.078 * (1 - 0.72 * ((q - 0.30) / 0.67) ** 1.5)
    C = p + np.stack([b[0] * q ** 2, b[1] * q ** 2, H * q], 1) + unit(d) * 0.042
    blossoms(G, rng, C, d, r, cols[rng.integers(0, len(cols))] * rng.uniform(0.88, 1.10, (n, 1)), eye="#F1D98A", sway=0.05 * q ** 2, cup=0.35)
    m = 26
    q = rng.uniform(0.02, 0.62, m) ** 1.2
    a = rng.uniform(0, TAU, m)
    d = np.stack([np.cos(a), np.sin(a), 0.5 + 0 * a], 1)
    leaves(G, rng, p + np.stack([0 * q, 0 * q, H * q], 1) + unit(d) * (0.10 * (1 - q))[:, None], d, 0.19 * (1.15 - q), pick_cols(rng, GREEN, m) * (0.7 + 0.5 * q)[:, None], wide=0.95, sway=0.04 * q, fine=True)


def climber(G, rng, wall, stems, n, size, flowers=None, nf=0, fr=0.04, spread_=0.16, greens=GREEN, thick=0.022, bark="#6E5842"):
    """爬墙藤：stems 为墙面坐标折线 [(s, z), ...]，叶子聚在茎的两侧，越往梢越密，花成簇。"""
    A, W_a = [], []
    for st in stems:
        st = np.asarray(st, float)
        t = np.linspace(0, len(st) - 1, 14)
        q = np.stack([np.interp(t, np.arange(len(st)), st[:, k]) for k in (0, 1)], 1)
        q[1:-1] += rng.normal(0, 0.022, (12, 2))
        P = wall.pos(q[:, 0], q[:, 1], 0.045)
        G.add(K.tube(P, np.linspace(thick, thick * 0.3, 14), 5, rng, 0.08), K.to_lin(bark), PLANT, smooth=True)
        A.append(q)
        W_a.append(np.linspace(0.25, 1.0, 14))
    A, w = np.concatenate(A), np.concatenate(W_a)
    i = rng.choice(len(A), n, p=w / w.sum())
    rr = np.minimum(np.abs(rng.normal(0, 1, n)), 1.7) * spread_ * (0.5 + 0.7 * w[i])
    a = rng.uniform(0, TAU, n)
    q = A[i] + np.stack([rr * np.cos(a), rr * np.sin(a)], 1)
    d = 0.05 + 0.13 * rng.random(n) * np.exp(-(rr / (1.6 * spread_)) ** 2) + 0.02
    N = wall.normal(q[:, 0], q[:, 1])
    side = wall.pos(q[:, 0], q[:, 1], d) - wall.pos(A[i, 0], A[i, 1], 0.0)
    N = unit(N * 0.9 + unit(side) * 0.55 + UP * 0.25)
    c = pick_cols(rng, greens, n) * (0.62 + 3.0 * (d - 0.06))[:, None].clip(0.5, 1.15)
    leaves(G, rng, wall.pos(q[:, 0], q[:, 1], d), N, rng.uniform(*size, n), c, occ=0.5 * (d < 0.10), sway=0.012, fine=True, wide=0.78)
    if nf:
        ctr = A[rng.choice(len(A), max(3, nf // 5), p=w / w.sum())]
        q = ctr[rng.integers(0, len(ctr), nf)] + rng.normal(0, 0.10, (nf, 2))
        blossoms(G, rng, wall.pos(q[:, 0], q[:, 1], 0.20 + 0.03 * rng.random(nf)), wall.normal(q[:, 0], q[:, 1]) + UP * 0.3, rng.uniform(0.75, 1.25, nf) * fr, pick_cols(rng, flowers, nf, 0.05), sway=0.012, cup=0.4)


# ============================================================================ 小物
def ground_of(pack):
    """这座房在布局里的位置决定四周地面的高低：返回 局部 (x, y) → 地面相对地坪的高度。"""
    b = next(q for q in M.buildings() if q["pack"] == pack)
    c, s = math.cos(b["yaw"]), math.sin(b["yaw"])
    return lambda x, y: float(M.h(b["x"] + x * c - y * s, b["y"] + x * s + y * c)) - b["z"]


def bucket(G, mats, rng, p, r=0.15, h=0.27, tilt=0.0, wood="#A07C55", m=WOODM, iron=IRON):
    """木桶：板条桶身、两道铁箍、提梁。"""
    R = rot(tilt, 0, rng.uniform(0, 6))
    put = lambda q, c, mt, **k: G.add(q.turn(R).move(*p), c, mt, **k)
    n = 11
    for k in range(n):
        a = TAU * k / n
        put(K.plank(rng, h, TAU * (r + 0.09 * h) / n * 1.03, 0.020, bevel=0.004, segs=1, warp=0.0, chip=0.006).turn(0, -math.pi / 2, 0).move(r, 0, 0).turn(0, 0.10, 0).turn(0, 0, a), mats.tint("wood", wood) * rng.uniform(0.85, 1.1), m)
    for z in (0.05, h - 0.06):
        a = np.linspace(0, TAU, 15)
        put(K.tube(np.stack([(r + 0.013 + 0.10 * z) * np.cos(a), (r + 0.013 + 0.10 * z) * np.sin(a), np.full(15, z)], 1), 0.009, 4, caps=False), (1.2, 1.2, 1.2), iron, smooth=True)
    put(K.Piece([(r * 0.95 * math.cos(q), r * 0.95 * math.sin(q), h * 0.72) for q in np.linspace(0, TAU, 12, endpoint=False)], [tuple(range(12))]), mats.tint("wood", "#4C6A70") * 0.9, m)
    a = np.linspace(0, math.pi, 9)
    put(K.tube(np.stack([(r + 0.03) * np.cos(a), 0.05 * np.sin(a), h + 0.17 * np.sin(a)], 1), 0.007, 4), (1.2, 1.2, 1.2), iron, smooth=True)


def pot(G, mats, rng, p, r, h, col="#BF7350", m=PLAS):
    """陶花盆：口沿一圈厚边，里面是土。"""
    G.add(K.lathe([(r * 0.68, 0), (r * 0.92, h * 0.78), (r * 1.06, h * 0.78), (r * 1.08, h), (r * 0.90, h), (r * 0.86, h * 0.86)], 14, rng, 0.012).move(*p), mats.tint("plaster", col), m, smooth=True)
    G.add(K.Piece([(p[0] + r * 0.88 * math.cos(q), p[1] + r * 0.88 * math.sin(q), p[2] + h * 0.88) for q in np.linspace(0, TAU, 12, endpoint=False)], [tuple(range(12))]), mats.tint("plaster", "#5A4433"), m, occ=0.4)


def log(G, mats, rng, a, b, r, bark="#7C6147", heart="#D9B483", sides=7, split=False, m=WOODM):
    """一截劈柴：树皮外圈、浅色截面；split 时劈成半圆。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    R = K.frame(b - a)
    th = np.linspace(0, math.pi if split else TAU, sides, endpoint=split) + rng.uniform(0, 6)
    n = len(th)
    q = np.stack([0 * th, np.cos(th), np.sin(th)], 1) * r * rng.uniform(0.86, 1.10, (n, 1))
    V = np.concatenate([a + q @ R.T, b + q @ R.T, a + q @ R.T, b + q @ R.T])
    j = [(i, (i + 1) % n) for i in range(n)]
    F = [(x, y, n + y, n + x) for x, y in j] + [tuple(2 * n + i for i in range(n))[::-1], tuple(3 * n + i for i in range(n))]
    c = np.repeat((mats.tint("wood", bark) * rng.uniform(0.8, 1.15))[None], 4 * n, 0)
    c[2 * n:] = mats.tint("wood", heart) * rng.uniform(0.85, 1.08)
    if split:
        c[[0, n - 1, n, 2 * n - 1]] = mats.tint("wood", heart) * 0.95
    L = float(np.linalg.norm(b - a))
    uv = [(0, 0.3 * x / n) if k < 2 else (L, 0.3 * x / n) for f in F[:n] for k, x in enumerate(f)] + [tuple(q[i % n, 1:]) for f in F[n:] for i in f]
    pc = K.Piece(V, F, None, np.array(uv, float) + rng.uniform(0, 4, 2))
    G.add(pc, c, m)


def woodpile(G, mats, rng, wall, s0, s1, z0, h, depth=0.36):
    """贴墙码好的劈柴，两头立柱挡住，顶上搭一块旧板。z0 可以是函数（地面高低）。"""
    r = 0.075
    z = 0.0
    row = 0
    while z < h:
        s = s0 + (r if row % 2 else 0) + 0.02
        while s < s1 - r:
            rr = r * rng.uniform(0.78, 1.12)
            sp = rng.random() < 0.45
            zz = max(z0(s0), z0(s1)) + z + rr
            log(G, mats, rng, wall.pos(s, zz, 0.05 + rng.uniform(0, 0.03))[0], wall.pos(s, zz, 0.05 + depth + rng.uniform(-0.04, 0.05))[0], rr * (1.15 if sp else 1), split=sp, sides=5 if sp else 7)
            s += 2 * rr * 0.98
        z += 2 * r * 0.88
        row += 1
    for s in (s0 - 0.05, s1 + 0.05):
        for d in (0.10, 0.40):
            a = wall.pos(s, z0(s) - 0.25, d)[0]
            beam(G, rng, a, a + UP * (h + 0.42), 0.06, 0.06, mats.tint("wood", WOOD_OLD[0]) * rng.uniform(0.85, 1.05), up=(1, 0, 0))


def broom(G, mats, rng, foot, head, m=WOODM, pl=PLANT):
    """倚着墙的扫帚：细枝一把扎住。foot 扫帚头着地处，head 杆梢。"""
    foot, head = np.asarray(foot, float), np.asarray(head, float)
    d = unit(head - foot)
    G.add(K.tube([foot + d * 0.36, foot + d * 0.8, head], 0.014, 5, rng), mats.tint("wood", "#A9875D"), m, smooth=True)
    n = 46
    R = K.frame(d)
    a = rng.uniform(0, TAU, n)
    r0, r1 = 0.026 * np.sqrt(rng.random(n)), 0.10 * np.sqrt(rng.random(n))
    e = lambda r: (R[:, 1][None] * (r * np.cos(a))[:, None] + R[:, 2][None] * (r * 0.55 * np.sin(a))[:, None])
    top, mid, bot = foot + d * 0.46 + e(r0), foot + d * 0.30 + e(r0 + 0.012), foot + e(r1) + rng.normal(0, 0.012, (n, 3))
    sd = np.cross(d, unit(e(r1) + 1e-6)) * 0.006
    V = np.stack([top - sd, top + sd, mid - sd, mid + sd, bot - sd * 0.6, bot + sd * 0.6], 1).reshape(-1, 3)
    fa = (np.array([(0, 1, 3, 2), (2, 3, 5, 4)])[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 4).tolist()
    G.add(K.Piece(V, fa, None, np.zeros((4 * len(fa), 2))), np.repeat(pick_cols(rng, ["#B98F55", "#A27A44", "#CBA468"], n), 6, 0), pl)
    a = np.linspace(0, 3 * TAU, 25)
    G.add(K.tube(foot + d * (0.36 + 0.03 * a / a[-1])[:, None] + (R[:, 1][None] * np.cos(a)[:, None] + R[:, 2][None] * np.sin(a)[:, None] * 0.7) * 0.036, 0.006, 4), K.to_lin("#B04F30"), pl, smooth=True)


def bench(G, mats, rng, c, L=1.30, h=0.44, yaw=0.0, wood="#A0805B", m=WOODM):
    """长凳：两块厚板坐面，四条外撇的腿。"""
    R = rot(0, 0, yaw)
    put = lambda q, k, **kw: G.add(q.turn(R).move(*c), k, m, **kw)
    for sy in (-0.085, 0.085):
        put(K.plank(rng, L, 0.160, 0.050, bevel=0.012, segs=3).move(-L / 2, sy, h - 0.025), mats.tint("wood", wood) * rng.uniform(0.9, 1.1))
    for sx in (-1, 1):
        put(K.plank(rng, 0.30, 0.09, 0.05, segs=1).turn(0, 0, math.pi / 2).move(sx * (L / 2 - 0.18), -0.15, h - 0.075), mats.tint("wood", wood) * 0.8)
        for sy in (-1, 1):
            a, b = np.array([sx * (L / 2 - 0.18), sy * 0.10, h - 0.06]), np.array([sx * (L / 2 - 0.10), sy * 0.16, -0.02])
            p = K.plank(rng, float(np.linalg.norm(b - a)), 0.050, 0.050, bevel=0.008, segs=1)
            p.V = p.V @ K.frame(b - a, (0, 1, 0)).T + a
            put(p, mats.tint("wood", wood) * rng.uniform(0.75, 0.95))


def lantern(G, mats, rng, p, s=1.0, hook=None):
    """铁提灯：四根角柱、玻璃芯、尖顶、提环。p 是灯底中心。"""
    p = np.asarray(p, float)
    q = lambda pr, n: K.lathe([(r * s, z * s) for r, z in pr], n).turn(0, 0, math.pi / 4).move(*p)
    G.add(q([(0.0, 0.0), (0.072, 0.0), (0.072, 0.022), (0.055, 0.03)], 4), (1, 1, 1), IRON)
    G.add(q([(0.048, 0.028), (0.052, 0.168)], 4), (1, 1, 1), LAMP)
    G.add(q([(0.082, 0.165), (0.082, 0.18), (0.022, 0.235), (0.012, 0.26), (0.0, 0.262)], 4), (1, 1, 1), IRON)
    G.add(q([(0.055, 0.166), (0.082, 0.165)], 4), (1, 1, 1), IRON)
    for a in range(4):
        t = TAU * a / 4
        G.add(K.tube(p + np.array([[0.052 * math.cos(t), 0.052 * math.sin(t), 0.02], [0.056 * math.cos(t), 0.056 * math.sin(t), 0.17]]) * s, 0.006 * s, 4), (1, 1, 1), IRON)
    a = np.linspace(0, TAU, 9)
    G.add(K.tube(p + np.stack([0.026 * np.cos(a), 0 * a, 0.285 + 0.026 * np.sin(a)], 1) * s, 0.004 * s, 4, caps=False), (1, 1, 1), IRON)
    if hook is not None:
        G.add(K.tube(hook, 0.009, 5), (1, 1, 1), IRON, smooth=True)


def flags(G, mats, rng, x0, x1, y0, y1, z, size=(0.74, 0.50), pal=STONES, thick=0.10, mat=STONE, key="stone", gap=0.030):
    """石板地：不规则的板石，缝里露着土。"""
    tn = mats.tint(key, pal)
    for cx, cy, w, h in K.courses(rng, x1 - x0, y1 - y0, size=size, jitter=0.28):
        V, F, we, uv = face_stone(rng, w - gap, h - gap, 0.0, 3, bevel=0.016, deep=thick, tilt=0.010, jit=0.09, corner=(0.10, 0.20))
        P = np.column_stack([V[:, 0] + x0 + cx, V[:, 1] + y0 + cy, V[:, 2] + z + rng.normal(0, 0.004)])
        G.add(K.Piece(P, F, we, np.concatenate([uv[list(f)] for f in F])), tn[rng.integers(0, len(tn))] * rng.normal(1.02, 0.045), mat, smooth=True)


def quad(G, mats, p, key, hexc, mat, **k):
    """一块平面（四点逆时针）。"""
    p = np.asarray(p, float)
    uv = np.stack([(p - p[0]) @ unit(p[1] - p[0]), (p - p[0]) @ unit(np.cross(np.cross(p[1] - p[0], p[3] - p[0]), p[1] - p[0]))], 1)
    G.add(K.Piece(p, [(0, 1, 2, 3)], None, uv), mats.tint(key, hexc), mat, **k)


# ============================================================================ 主屋
def build_cottage():
    rng = np.random.default_rng(2207)
    coll = K.ensure_coll("AST_Cottage")
    mats = Mats([((2.62, -3.02, 1.80), 0.70), ((-2.02, -3.10, 1.35), 0.42), ((0.95, -3.15, 1.0), 0.16)])          # 门灯、花箱窗、门缝
    gz = ground_of("cottage")
    FL, HX, HY = 0.14, 4.2, 2.6                                               # 室内地坪；墙脚半长、半深
    wall = Wall(HX, HY, 0.42, 0.030, 0.034, seed=11)
    DX, SX = 1.55, -0.52                                                      # 门、台阶的位置：台阶接村路，上了石台再拐到门口
    dr = dict(s=wall.front(DX), w=1.27, z0=FL, z1=2.28, door=True)
    wins = dict(front=(dict(s=wall.front(-2.02), w=1.36, z0=0.98, z1=1.78), 4), west=(dict(s=wall.left(-0.75), w=0.78, z0=1.02, z1=1.72), 2),
                east=(dict(s=wall.right(-0.35), w=0.78, z0=1.02, z1=1.72), 2), back=(dict(s=wall.back(-0.78), w=0.86, z0=1.04, z1=1.70), 2))
    holes = [dr] + [w[0] for w in wins.values()]
    roof = Roof(HX + 0.47, HY + 0.47, 1.80, 2.56, 5.00, rc=1.30, seed=5, brow=((DX, -1, 0.15, 0.95), (-2.02, -1, 0.06, 1.0), (-0.78, 1, 0.07, 0.9)), tilt=0.012)
    CH = (0.98, 0.34)                                                         # 烟囱出屋面处
    near = lambda P: (np.abs(P[:, 0] - CH[0]) < 0.42) & (np.abs(P[:, 1] - CH[1]) < 0.36)

    # ---- 茅草
    t = Geo()
    colf = straw_color(roof, mats, rng, ["#CF9F50", "#DAAE60", "#D4A557", "#DFB76C"], ["#B79A63", "#A98F5E", "#BDA46F"], ["#8E9150", "#7F8A48", "#9C9A58"])
    thatch(t, roof, mats, rng, colf, 7, avoid=near)
    ridge_cap(t, [roof], roof.crest(), mats, rng, colf, mats.tint("wood", "#8A6B48"), mats.tint("wood", "#9A7848"), avoid=near)
    top = t.mesh("ThatchRoof", coll, [mats.m["thatch"], mats.m["wood"]], sharp=None)

    # ---- 墙
    G = Geo()
    F_ = wall.front
    clusters = [(F_(-3.35), 0.35, 1.0, 0.55), (F_(-3.95), 1.0, 0.45, 0.6), (F_(0.62), 0.25, 0.75, 0.45), (F_(3.9), 0.45, 0.7, 0.75), (F_(2.5), 0.15, 0.4, 0.30), (F_(-0.9), 0.10, 0.45, 0.25),
                (wall.left(1.7), 0.45, 0.9, 0.6), (wall.left(-2.0), 1.75, 0.5, 0.35), (wall.right(1.2), 0.4, 1.0, 0.7), (wall.right(-1.9), 1.5, 0.5, 0.5), (wall.back(2.9), 0.5, 1.0, 0.7), (wall.back(-2.6), 0.4, 1.1, 0.6), (wall.back(0.9), 1.7, 0.5, 0.35)]

    def pick(L):
        m = np.zeros(len(L), bool)
        for s, z, rs, rz in clusters:
            ds = (L[:, 0] - s + wall.L / 2) % wall.L - wall.L / 2
            m |= np.hypot(ds / rs, (L[:, 1] - z) / rz) < 1 + 0.25 * np.sin(L[:, 0] * 9 + L[:, 1] * 13)
        return m & (L[:, 1] - L[:, 3] / 2 > 0.12)

    blobs = [(F_(-0.35), 1.45, 0.42, 0.30), (F_(-2.9), 1.55, 0.26, 0.20), (F_(0.70), 1.05, 0.22, 0.34), (F_(3.05), 1.25, 0.30, 0.42), (F_(3.75), 1.75, 0.24, 0.20), (F_(-3.6), 1.55, 0.2, 0.16), (F_(-1.2), 0.62, 0.30, 0.16),
             (wall.left(0.6), 1.4, 0.4, 0.3), (wall.left(1.9), 1.7, 0.3, 0.2), (wall.right(0.9), 1.6, 0.5, 0.3), (wall.right(-1.2), 0.7, 0.4, 0.4), (wall.back(-1.8), 1.4, 0.5, 0.3), (wall.back(1.9), 1.5, 0.4, 0.4)]
    cream, tone, tan = mats.tint("plaster", "#FBF0D8"), mats.tint("plaster", "#F3E2BE"), mats.tint("plaster", "#D3B17E")
    damp, joint = mats.tint("plaster", "#C2AE7E"), mats.tint("stone", "#A38B68")

    def paint(k, s, z):
        n = wall.noise(s, z, 1.3, 71, 2)
        c = np.repeat({0: cream, 3: tone, 1: tan, 2: joint}[k][None], len(s), 0) * (1 + 0.06 * n[:, None])
        if k == 2:
            return c
        w = (0.75 * smooth(0.62, 0.0, z + 0.22 * n))[:, None]                 # 墙脚返潮
        c = c * (1 - w) + damp * w
        for o in holes[1:]:                                                   # 窗台下的雨痕
            q = 0.40 * np.exp(-(((s - o["s"]) - 0.30 * o["w"] * np.sin(s * 13)) / (0.40 * o["w"])) ** 2) * smooth(o["z0"] - 0.75, o["z0"] - 0.08, z) * (z < o["z0"])
            c = c * (1 - q[:, None]) + tone * 0.82 * q[:, None]
        return c * (1 - smooth(1.35, 1.75, z)[:, None] * np.array([0.05, 0.11, 0.22]))

    lay = skin(G, mats, wall, dict(size=(0.40, 0.235), base=0.03, halo=0.085, paint=paint, keep_off=[(o["s"] - o["w"] / 2 - 0.08, o["s"] + o["w"] / 2 + 0.08, o["z0"] - 0.12, o["z1"] + 0.2) for o in holes]), rng, holes, -0.10, 2.50, pick, blobs, mid=(PLAS, 0, STONE))
    face = np.array([wall.path(q[0])[1][0][1] < -0.3 for q in lay])
    for m, k in ((face, 3), (~face, 2)):                                       # 正面看得最近，石块轮廓给细一点
        lay_stones(G, mats, wall, lay[m], rng, STONES, front=(0.016, 0.036), gap=0.030, sides=k, plain=FAR)
    n = 60                                                                    # 石基：大块石头，坡下露得多，底下一直埋到 DEEP
    s, z = np.tile(np.linspace(0, wall.L, n, endpoint=False), 3), np.repeat([DEEP, -1.0, 0.06], n)
    G.add(surf_piece(wall.pos(s, z, 0.0), grid_faces(3, n, wrap=True), np.stack([s, z], 1)), mats.tint("stone", "#86735A"), STONE, smooth=True, occ=0.4)
    base = [(s_, z_ - 1.02, w_, h_) for s_, z_, w_, h_ in K.courses(rng, wall.L, 1.10, size=(0.64, 0.30), jitter=0.30)]
    mossy = lambda s, z: 1 - (0.25 * smooth(0.1, 0.7, wall.noise(s, z, 1.7, 90, 2)))[:, None] * np.array([1.0, 0.45, 1.0])
    base = [q for q in base if not (abs(q[0] - dr["s"]) < 0.62 and q[1] > -0.2)]
    base = [q for q in base if q[1] + q[3] / 2 > gz(*wall.path(q[0])[0][0]) - 0.22]                       # 埋在坡里的不砌
    lay_stones(G, mats, wall, base, rng, ["#B59F7C", "#A8957A", "#BEAE90", "#9C8A6F", "#A79A85"], front=(0.050, 0.085), gap=0.024, dirt=mossy, sides=2, plain=FAR)
    cr = mats.tint("plaster", "#F4E6C8")
    ins = Geo()
    for k, (o, nx) in wins.items():
        reveal(G, wall, o, 0.40, cr, PLAS, inside=ins)
        window(G, mats, wall, o, rng, coll, k, nx=nx, inside=ins)
    reveal(G, wall, dr, 0.40, cr, PLAS, inner=0.06, inside=ins)
    door_frame(G, mats, wall, dr, rng)
    chimney(G, mats, rng, CH, 4.15, 5.86, 0.36, 0.31, (0.050, -0.03), coll, pal=["#D8C7A4", "#CDBB97", "#C3B293", "#DCCFB2", "#BBA888"], cream=0.35)

    # ---- 门前石台、台阶
    TX0, TX1, TY0, TY1 = -1.42, 2.92, -2.62, -4.02
    flags(G, mats, rng, TX0 - 0.05, TX1 + 0.05, TY1 - 0.06, TY0 + 0.10, 0.0, pal=["#D2C3A2", "#C8B896", "#BFB195", "#D8CCAF", "#CBB98F"])
    ter = Wall((TX1 - TX0) / 2, (TY0 - TY1) / 2 + 0.3, 0.05, 0.02, 0.02, 31, lambda q: q + np.array([(TX0 + TX1) / 2, (TY0 + TY1) / 2 + 0.3, 0]))
    s, z = np.tile(np.linspace(0, ter.L, 40, endpoint=False), 2), np.repeat([DEEP, -0.02], 40)
    G.add(surf_piece(ter.pos(s, z, -0.01), grid_faces(2, 40, wrap=True), np.stack([s, z], 1)), mats.tint("stone", "#86735A"), STONE, occ=0.4)
    quad(G, mats, [(TX0, TY1, -0.03), (TX1, TY1, -0.03), (TX1, TY0 + 0.1, -0.03), (TX0, TY0 + 0.1, -0.03)], "stone", "#7C7A50", STONE, occ=0.35)
    tl = [(s_, z_ - 1.0, w_, h_) for s_, z_, w_, h_ in K.courses(rng, ter.L, 0.93, size=(0.42, 0.20), jitter=0.32)]
    tl = [q for q in tl if ter.pos(q[0], 0.0)[0][1] < TY0 + 0.05 and q[1] + q[3] / 2 > gz(*ter.pos(q[0], 0.0)[0][:2]) - 0.22]
    lay_stones(G, mats, ter, tl, rng, ["#BFA882", "#B09B7B", "#C6B693", "#A3917A"], front=(0.02, 0.055), gap=0.022, dirt=mossy, sides=2)
    steps = 3
    for i in range(steps):
        zt, y = -0.17 * (i + 1), TY1 - 0.10 - 0.33 * i
        w0 = 1.42 + 0.10 * i
        c = np.cumsum(np.r_[0, rng.dirichlet([14, 14, 14] if i % 2 else [16, 16])]) * w0 - w0 / 2 + SX
        for a, b in zip(c[:-1], c[1:]):
            G.add(K.stone(rng, b - a - 0.012, 0.46, 0.44, n=3, corner=0.10, rough=0.015, cuts=0, skew=0.012).move((a + b) / 2, y - 0.12, zt - 0.22), mats.tint("stone", ["#CDBD9B", "#C3B391", "#D3C5A6"][rng.integers(0, 3)]) * rng.uniform(0.94, 1.05), STONE, smooth=True)

    # ---- 靠墙的小物
    bench(G, mats, rng, (-0.28, -2.92, 0.0), yaw=0.03)
    empty("MARK_seat_bench", coll, (-0.28, -2.94, 0.44), 0.03, w=1.3, high=0.44)
    hk = wall.pos(F_(2.62), 2.02, 0.0)[0]
    lantern(G, mats, rng, hk + np.array([0, -0.26, -0.36]), 1.15, hook=[hk, hk + np.array([0, -0.14, 0.05]), hk + np.array([0, -0.26, 0.02]), hk + np.array([0, -0.265, -0.05])])
    empty("MARK_lantern_door", coll, hk + np.array([0, -0.26, -0.24]))
    bucket(G, mats, rng, (0.66, -3.02, 0.0))
    broom(G, mats, rng, (0.74, -2.80, 0.02), wall.pos(F_(0.60), 1.42, 0.05)[0])
    for x, y, r, h in ((2.62, -3.72, 0.17, 0.27), (2.28, -3.80, 0.12, 0.20), (0.62, -3.86, 0.15, 0.24)):
        pot(G, mats, rng, (x, y, 0.0), r, h)
    woodpile(G, mats, rng, wall, wall.left(1.95), wall.left(0.15), lambda s: gz(-4.55, 1.0) + 0.02, 0.92)
    s0, s1 = wall.left(2.10), wall.left(0.0)                                  # 柴垛顶上的旧板
    for i, d in enumerate((0.10, 0.31)):
        beam(G, rng, wall.pos(s0, 1.16 - 0.06 * i, d)[0], wall.pos(s1, 1.13 - 0.06 * i, d)[0], 0.22, 0.03, mats.tint("wood", WOOD_OLD[i]), segs=3)
    fb, fz = F_(-2.02), 0.80                                                  # 窗下花箱
    G.add(wall.put(K.plank(rng, 1.42, 0.022, 0.19, segs=2).move(-0.71, -0.27, 0), fb, fz), mats.tint("wood", "#8E6B4B"), WOODM)
    G.add(wall.put(K.plank(rng, 1.42, 0.24, 0.022, segs=1).move(-0.71, -0.14, -0.08), fb, fz), mats.tint("wood", "#7A5A40"), WOODM)
    for sx in (-0.70, 0.70):
        G.add(wall.put(K.plank(rng, 0.26, 0.022, 0.19, segs=1).turn(0, 0, -math.pi / 2).move(sx, -0.01, 0), fb, fz), mats.tint("wood", "#8E6B4B"), WOODM)
        G.add(wall.put(K.plank(rng, 0.30, 0.05, 0.05, segs=1).turn(0, -0.85, 0).turn(0, 0, -math.pi / 2).move(sx * 0.7, -0.01, -0.30), fb, fz), mats.tint("wood", "#6F523A"), WOODM)
    G.add(wall.put(K.plank(rng, 1.38, 0.22, 0.02, segs=1).move(-0.69, -0.14, 0.055), fb, fz), mats.tint("wood", "#5A4433"), WOODM)
    house = G.mesh("House", coll, house_mats(mats), sharp=42, occ=dict(dist=0.55, floor=False), others=[top])

    # ---- 草木
    P = Geo()
    c0 = wall.pos(fb, fz, 0.14)[0]
    for i, x in enumerate(np.linspace(-0.60, 0.60, 7)):
        bush(P, rng, c0 + np.array([x, 0, 0.12]), (0.14, 0.13, rng.uniform(0.12, 0.17)), 34, (0.05, 0.085), flowers=[RED_, ROSE, WHITE_, RED_, YEL, ROSE, RED_][i], nf=13, fr=0.034, sway=0.015)
    leaves(P, rng, c0 + np.column_stack([rng.uniform(-0.66, 0.66, 60), rng.uniform(-0.17, -0.10, 60), rng.uniform(-0.16, 0.06, 60)]), np.tile([0, -1, 0.2], (60, 1)), 0.06, pick_cols(rng, GREEN, 60) * 0.8, droop=1.2, sway=0.02)
    climber(P, rng, wall, [[(F_(2.55), 0.0), (F_(2.50), 0.8), (F_(2.62), 1.5), (F_(2.40), 2.15), (F_(1.9), 2.36), (F_(1.2), 2.38)], [(F_(2.50), 0.8), (F_(2.95), 1.4), (F_(3.05), 1.9), (F_(3.35), 2.25)], [(F_(2.62), 1.5), (F_(2.85), 2.0), (F_(2.8), 2.35)]],
            660, (0.075, 0.125), flowers=ROSE + WHITE_[:1], nf=70, fr=0.055, spread_=0.17)
    climber(P, rng, wall, [[(wall.back(3.6), -0.4), (wall.back(3.4), 0.8), (wall.back(3.0), 1.6), (wall.back(2.2), 2.2)], [(wall.back(3.4), 0.8), (wall.back(3.9), 1.5), (wall.right(1.9), 2.1)], [(wall.back(3.0), 1.6), (wall.back(3.3), 2.3)]],
            380, (0.08, 0.14), greens=["#4F7F38", "#5F9440", "#3F6B36", "#719F42"], spread_=0.24)
    for x, H in ((-3.62, 1.55), (-3.30, 1.95), (-3.02, 1.35), (3.42, 1.75), (3.72, 1.30)):
        hollyhock(P, rng, (x, -2.6 - rng.uniform(0.18, 0.34), gz(x, -2.8) - 0.03), H, pick_cols(rng, ROSE + WHITE_ + ["#C94F6A", "#F0C6A0"], 8, 0))
    for x, fl, nf in ((-3.95, YEL, 12), (-3.45, WHITE_, 16), (-2.75, BLUE_, 16), (-2.25, ROSE, 14), (-1.75, WHITE_, 12), (3.15, BLUE_, 14), (3.60, YEL, 12), (4.05, WHITE_, 14)):
        y = -2.6 - rng.uniform(0.20, 0.42)
        r = rng.uniform(0.17, 0.25)
        bush(P, rng, (x, y, gz(x, y) + 0.02), (r, r * 0.8, r * 1.0), 36, (0.07, 0.12), flowers=fl, nf=nf, fr=0.034)
    for x, y in [(x, -2.6 - rng.uniform(0.10, 0.5)) for x in np.r_[np.linspace(-4.3, -1.5, 9), np.linspace(3.0, 4.3, 5)]] + [(-4.2 - rng.uniform(0.1, 0.3), y) for y in np.linspace(-2.4, -0.2, 5)] + [(4.2 + rng.uniform(0.1, 0.3), y) for y in np.linspace(-2.4, 2.4, 9)] + [(x, 2.6 + rng.uniform(0.1, 0.3)) for x in np.linspace(-4, 4, 13)]:
        n = 15
        b = np.column_stack([x + rng.normal(0, 0.085, n), y + rng.normal(0, 0.07, n), np.zeros(n)])
        b[:, 2] = gz(x, y) - 0.03
        grass(P, rng, b, rng.uniform(0.14, 0.38, n), rng.uniform(0.028, 0.046, n), pick_cols(rng, ["#6BAC27", "#7DB936", "#5C9A2B", "#93C446"], n))
    for x, y, h, fl in ((2.62, -3.72, 0.27, ROSE), (2.28, -3.80, 0.20, YEL), (0.62, -3.86, 0.24, BLUE_)):
        bush(P, rng, (x, y, h + 0.07), (0.15, 0.15, 0.17), 74, (0.065, 0.105), flowers=fl, nf=20, fr=0.036)
    for x, y in ((TX0 + 0.1, TY1 + 0.02), (1.15, TY1 - 0.02), (2.95, TY1 + 0.3), (2.95, -2.9), (-1.42, -3.2)):      # 石台边沿垂下来的小花
        bush(P, rng, (x, y, -0.02), (0.22, 0.16, 0.11), 46, (0.04, 0.075), flowers=WHITE_ if x < 1 else ROSE, nf=20, fr=0.022, low=0.6)
    roof_plants(P, roof, rng)
    P.mesh("Plants", coll, house_mats(mats))

    door("cottage", coll, mats, wall, dr, rng, "#86613F", wreath=garland)
    furn = inside_cottage(coll, mats, wall, dr, wins, rng, ins, FL, CH)
    solids_cottage(coll, wall, roof, dr, FL, (TX0, TX1, TY0, TY1), DX, SX, steps, furn, CH)
    return coll


def garland(g, rng, c):
    """门上的干花环。"""
    n = 70
    a = rng.uniform(0, TAU, n)
    C = np.asarray(c) + np.column_stack([0.13 * np.cos(a), -0.015 + rng.normal(0, 0.012, n), 0.13 * np.sin(a)]) + rng.normal(0, 0.014, (n, 3))
    d = np.column_stack([np.cos(a) * 0.4, np.full(n, -1.0), np.sin(a) * 0.4])
    leaves(g, rng, C, d, rng.uniform(0.04, 0.07, n), pick_cols(rng, ["#6F8B45", "#8FA055", "#5C7A40"], n), mat=2)
    a = rng.uniform(-2.6, -0.5, 9)
    blossoms(g, rng, np.asarray(c) + np.column_stack([0.13 * np.cos(a), np.full(9, -0.04), 0.13 * np.sin(a)]), np.tile([0, -1, 0.1], (9, 1)), 0.026, pick_cols(rng, ["#E8705A", "#F2C445", "#FBF6E8"], 9), mat=2)


def roof_plants(G, roof, rng, n=18):
    """屋顶上落了籽长出来的草：只在屋脊和背阴的檐口，几小撮。"""
    u = np.r_[rng.uniform(roof.cut[2], roof.cut[5], n * 2 // 3), rng.uniform(0, roof.U, n - n * 2 // 3)]
    d = np.r_[rng.uniform(0.1, 0.9, n * 2 // 3), rng.uniform(roof.D - 0.8, roof.D - 0.3, n - n * 2 // 3)]
    P, N, _, _ = roof.frame(u, d)
    for p, nn in zip(P, N):
        k = 9
        grass(G, rng, p + nn * 0.05 + rng.normal(0, 0.05, (k, 3)) * np.array([1, 1, 0.2]), rng.uniform(0.10, 0.24, k), 0.016, pick_cols(rng, ["#8DA94A", "#A3B45A", "#7C9A42"], k), nrm=unit(nn + UP))


def rafters(G, mats, rng, ix, iy, z0, rh, z1, step=0.78, r=0.055):
    """屋里看得见的木架：脊檩、椽子、四根角椽、两道檩条。"""
    c = lambda: mats.tint("wood", ["#8C6C4B", "#7C5E41", "#96775A"][rng.integers(0, 3)]) * rng.uniform(0.9, 1.1)
    pole = lambda a, b, q: G.add(K.tube(np.linspace(a, b, 4) + np.r_[[[0, 0, 0]], rng.normal(0, 0.014, (2, 3)), [[0, 0, 0]]], [q * 1.1, q, q, q * 0.92], 6, rng, 0.05), c(), WOODM, smooth=True)
    pole((-rh - 0.1, 0, z1 - 0.06), (rh + 0.1, 0, z1 - 0.06), 0.075)
    dn = np.array([0, 0, -0.07])
    for x in np.arange(-rh, rh + 0.01, 2 * rh / max(1, round(2 * rh / step))):
        for sy in (-1, 1):
            pole(np.array([x * 1.02, sy * iy, z0]) + dn, np.array([x, 0.04 * sy, z1]) + dn, r)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pole(np.array([sx * ix, sy * iy, z0]) + dn, np.array([sx * rh, 0, z1]) + dn, r * 1.1)
            x = sx * (rh + (ix - rh) * 0.62)
            pole(np.array([x, sy * iy, z0]) + dn, np.array([x, sy * iy * 0.60, z0 + (z1 - z0) * 0.38]) + dn, r * 0.85)
        pole(np.array([sx * ix, 0, z0]) + dn, np.array([sx * rh, 0, z1]) + dn, r)
    k = 0.46
    a, b, z = rh + (ix - rh) * (1 - k), iy * (1 - k), z0 + (z1 - z0) * k - 0.15
    for p, q in (((-a, -b, z), (a, -b, z)), ((-a, b, z), (a, b, z)), ((-a, -b, z), (-a, b, z)), ((a, -b, z), (a, b, z))):
        pole(p, q, r * 0.95)


def chair(G, mats, rng, c, yaw, wood="#A47C52"):
    """小木椅：草编座、横档靠背。"""
    R = rot(0, 0, yaw)
    put = lambda q, k, m=WOODM, **kw: G.add(q.turn(R).move(*c), k, m, **kw)
    w = lambda: mats.tint("wood", wood) * rng.uniform(0.85, 1.1)
    for sx in (-0.18, 0.18):
        put(K.tube([(sx, -0.17, 0), (sx * 0.98, -0.165, 0.45)], [0.018, 0.021], 6), w(), smooth=True)
        put(K.tube([(sx, 0.17, 0), (sx, 0.17, 0.45), (sx * 1.03, 0.235, 0.92)], [0.018, 0.021, 0.016], 6), w(), smooth=True)
    for z, y in ((0.60, 0.195), (0.72, 0.21), (0.84, 0.225)):
        put(K.plank(rng, 0.36, 0.014, 0.055, segs=2).move(-0.18, y, z), w())
    for y, z in ((-0.165, 0.2), (0.17, 0.24)):
        put(K.tube([(-0.18, y, z), (0.18, y, z)], 0.012, 5), w(), smooth=True)
    put(K.plank(rng, 0.42, 0.38, 0.045, bevel=0.016, segs=2).move(-0.21, 0, 0.455), mats.tint("thatch", "#D2B173"), STRAW)


def table(G, mats, rng, c, L, W_, h=0.74, wood="#A17B53"):
    c = np.asarray(c, float)
    n = 3
    for k in range(n):
        G.add(K.plank(rng, L, W_ / n - 0.006, 0.042, bevel=0.010, segs=3).move(c[0] - L / 2, c[1] + (k + 0.5) * W_ / n - W_ / 2, c[2] + h - 0.021), mats.tint("wood", wood) * rng.uniform(0.92, 1.1), WOODM)
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = c + np.array([sx * (L / 2 - 0.10), sy * (W_ / 2 - 0.09), 0])
            beam(G, rng, a, a + UP * (h - 0.04), 0.062, 0.062, mats.tint("wood", wood) * 0.85, up=(1, 0, 0), bevel=0.010)
        beam(G, rng, c + np.array([sx * (L / 2 - 0.10), -W_ / 2 + 0.1, h - 0.10]), c + np.array([sx * (L / 2 - 0.10), W_ / 2 - 0.1, h - 0.10]), 0.03, 0.08, mats.tint("wood", wood) * 0.8)
    for sy in (-1, 1):
        beam(G, rng, c + np.array([-L / 2 + 0.1, sy * (W_ / 2 - 0.09), h - 0.10]), c + np.array([L / 2 - 0.1, sy * (W_ / 2 - 0.09), h - 0.10]), 0.03, 0.08, mats.tint("wood", wood) * 0.8)


def crock(G, mats, rng, p, r, h, col, key="plaster", mat=PLAS, neck=0.62, n=9):
    """坛罐瓶碗：一条肚子鼓、口收的断面。"""
    pr = [(r * 0.62, 0), (r * 0.95, h * 0.22), (r, h * 0.50), (r * 0.82, h * 0.78), (r * neck, h * 0.90), (r * neck * 1.12, h), (r * neck * 0.9, h), (r * neck * 0.8, h * 0.85)]
    G.add(K.lathe(pr, n, rng, 0.01).move(*p), mats.tint(key, col), mat, smooth=True)


def herbs(G, rng, p, L=0.34, cols=("#7E9A52", "#93A860", "#6C8648"), tip=None, n=34):
    """倒挂着晾的一把草药。p 是扎口。"""
    p = np.asarray(p, float)
    t = rng.random(n) ** 0.7
    a = rng.uniform(0, TAU, n)
    d = np.stack([np.cos(a), np.sin(a), 0 * a - 0.8], 1)
    C = p - UP * (L * (0.15 + 0.85 * t))[:, None] + d * np.array([1, 1, 0]) * (0.02 + 0.075 * t * rng.random(n))[:, None]
    c = pick_cols(rng, list(cols), n)
    if tip:
        m = t > 0.62
        c[m] = pick_cols(rng, list(tip), int(m.sum()))
    leaves(G, rng, C, d + UP * 0.9, rng.uniform(0.05, 0.09, n), c, wide=0.45, droop=2.2)
    G.add(K.tube([p + UP * 0.10, p + UP * 0.03, p - UP * L * 0.45], [0.004, 0.016, 0.010], 5), K.to_lin("#A9895A"), PLANT)


def flames(G, rng, c, s=1.0):
    """炉火：三层火舌，外橙、中黄、芯近白。uv.y 给着色器当离火根的高度用。"""
    for n, r, h, w, col, fwd in ((11, 0.18, 0.46, 0.095, "#F47A22", 0.05), (10, 0.14, 0.34, 0.075, "#FFB23A", -0.05), (7, 0.10, 0.21, 0.055, "#FFF3B4", -0.10)):
        for k in range(n):
            a, q = TAU * k / n + rng.uniform(-0.3, 0.3), r * math.sqrt(rng.random())
            b = np.asarray(c) + s * np.array([q * math.cos(a) * 1.35, q * math.sin(a) * 0.45 + fwd, 0])
            hh, y = h * rng.uniform(0.65, 1.1) * s, rng.uniform(-0.6, 0.6)
            sd = np.array([math.cos(y), math.sin(y), 0]) * w * s
            t = np.array([0, 0.25, 0.55, 0.80, 1.0])
            ww = np.array([0.55, 1.0, 0.72, 0.36, 0.0])
            bend = rng.normal(0, 0.05, 2) * s
            m = b + np.stack([bend[0] * t ** 2, bend[1] * t ** 2, hh * t], 1)
            V = np.concatenate([m - sd * ww[:, None] * 0.5, m + sd * ww[:, None] * 0.5])
            F = [(i, 5 + i, 6 + i, i + 1) for i in range(4)]
            uv = np.array([(0, t[i % 5]) for f in F for i in f], float)
            G.add(K.Piece(V, F, None, uv), K.to_lin(col) * np.repeat(np.linspace(1.15, 0.92, 5)[None], 2, 0).ravel()[:, None], 0)


def light_bake(ob, lamps, skies, ambient=0.05):
    """屋内的光算到顶点上：火与灯写进 wear 通道，窗门进来的天光写进 sway 通道（着色器里的用法见 IN_BODY / IN_TAIL）。"""
    me = ob.data
    n = len(me.vertices)
    P, N = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", P)
    me.vertices.foreach_get("normal", N)
    P, N = P.reshape(-1, 3).astype(float), N.reshape(-1, 3).astype(float)
    bvh = BVHTree.FromPolygons([tuple(v) for v in P], [tuple(p.vertices) for p in me.polygons])
    warm, sky = np.zeros(n), np.full(n, ambient)
    Q = P + N * 0.03

    def seen(q, to):
        d = np.asarray(to) - q
        L = float(np.linalg.norm(d))
        return bvh.ray_cast(Vector(q), Vector(d / L), max(L - 0.16, 0.0))[0] is None

    for c, power, soft in lamps:
        d = np.asarray(c) - Q
        r2 = (d ** 2).sum(1)
        g = power / (soft + r2) * np.clip(0.30 + 0.70 * (d * N).sum(1) / np.sqrt(r2), 0, 1)
        for i in np.nonzero(g > 0.01)[0]:
            warm[i] += g[i] * (1.0 if seen(Q[i], c) else 0.30)
    for c, nn, area in skies:
        d = np.asarray(c) - Q
        r2 = (d ** 2).sum(1)
        r = np.sqrt(r2)
        g = area * np.clip((d * N).sum(1) / r, 0, 1) * np.clip(-(d @ nn) / r, 0, 1) / (0.35 + r2) * 1.15
        for i in np.nonzero(g > 0.004)[0]:
            sky[i] += g[i] * (1.0 if seen(Q[i], c) else 0.12)
    for k, v in (("wear", np.clip(warm, 0, 1)), ("sway", np.clip(sky, 0, 1))):
        if me.attributes.get(k):
            me.attributes.remove(me.attributes[k])
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype(np.float32))


def inside_cottage(coll, mats, wall, dr, wins, rng, G, FL, CH):
    """主屋屋内。G 里已有里窗台。返回家具的碰撞盒 [(名, 中心, 半长, 转角)]。"""
    IX, IY, Z0 = wall.hx - 0.40, wall.hy - 0.40, 2.44
    RH, Z1 = 1.55, 4.58
    cols = []
    # ---- 墙里皮
    ho = [flare(o, 0.06 if o.get("door") else 0.10) for o in [dr] + [w[0] for w in wins.values()]]
    q = np.linspace(0, wall.L, 48)
    zz = np.linspace(FL - 0.03, Z0 - 0.02, 5)
    bound = np.concatenate([np.stack([q, np.full(48, zz[0])], 1), np.stack([np.full(3, wall.L), zz[1:-1]], 1), np.stack([q, np.full(48, zz[-1])], 1)[::-1], np.stack([np.zeros(3), zz[1:-1]], 1)[::-1]])
    gs = np.stack(np.meshgrid(np.arange(0.2, wall.L, 0.42), np.arange(FL + 0.3, Z0, 0.42)), -1).reshape(-1, 2) + rng.uniform(-0.1, 0.1, (int(np.ceil((wall.L - 0.2) / 0.42)) * int(np.ceil((Z0 - FL - 0.3) / 0.42)), 2))
    V, F = cdt([bound] + ho, [], gs)
    ct = V[F].mean(1)
    gone = np.zeros(len(F), bool)
    for o in ho:
        gone |= in_poly(o, ct)
    P = wall.pos(V[:, 0], V[:, 1], -0.40)
    k = smooth(1.0, 0.1, V[:, 1])[:, None]
    c = mats.tint("plaster", "#EFDDB8") * (1 - k) + mats.tint("plaster", "#D6BC8C") * k
    G.add(surf_piece(P, F[~gone][:, ::-1], V), c * rng.normal(1, 0.02, (len(V), 1)), PLAS, nrm=-wall.normal(V[:, 0], V[:, 1]))
    # ---- 地板
    y = -IY - 0.04
    while y < IY + 0.02:
        w = rng.uniform(0.21, 0.29)
        x = -IX - 0.05
        while x < IX:
            L = min(rng.uniform(1.6, 2.8), IX + 0.05 - x)
            if IX + 0.05 - x - L < 0.5:
                L = IX + 0.05 - x
            G.add(K.plank(rng, L - 0.006, w - 0.008, 0.05, bevel=0.006, warp=0.002, chip=0.002, segs=max(1, int(L / 0.85))).move(x, y + w / 2, FL - 0.025), mats.tint("wood", ["#A98259", "#9C754E", "#B38D63", "#A17B55"][rng.integers(0, 4)]) * rng.uniform(0.92, 1.06), WOODM)
            x += L
        y += w
    quad(G, mats, [(-IX - 0.1, -IY - 0.3, FL - 0.055), (IX + 0.1, -IY - 0.3, FL - 0.055), (IX + 0.1, IY + 0.1, FL - 0.055), (-IX - 0.1, IY + 0.1, FL - 0.055)], "wood", "#3B2B1F", WOODM)
    # ---- 草顶里皮、木架
    e = [np.array(p, float) for p in ((-IX - 0.12, -IY - 0.12, Z0 - 0.09), (IX + 0.12, -IY - 0.12, Z0 - 0.09), (IX + 0.12, IY + 0.12, Z0 - 0.09), (-IX - 0.12, IY + 0.12, Z0 - 0.09), (-RH, 0, Z1), (RH, 0, Z1))]
    for a, b, c1, d1, nu in ((0, 1, 5, 4, 14), (1, 2, 5, 5, 8), (2, 3, 4, 5, 14), (3, 0, 4, 4, 8)):
        U, V_ = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, 7))
        U, V_ = U.ravel()[:, None], V_.ravel()[:, None]
        Q = (e[a] * (1 - U) + e[b] * U) * (1 - V_) + (e[d1] * (1 - U) + e[c1] * U) * V_
        nn = unit(np.cross(e[b] - e[a], e[d1] - e[a]))
        Q = Q - nn * 0.03 * K.perlin(Q[:, 0] * 2.1 + 5, Q[:, 1] * 2.1 + Q[:, 2], 3)[:, None]
        uv = np.stack([(Q - e[a]) @ unit(np.cross(nn, e[b] - e[a])), (Q - e[a]) @ unit(e[b] - e[a])], 1)
        col = mats.tint("thatch", "#B8925A") * (0.86 + 0.25 * rng.random((len(Q), 1)))
        G.add(surf_piece(Q, grid_faces(7, nu + 1, flip=True), uv), col, STRAW, smooth=True)
    rafters(G, mats, rng, IX, IY, Z0, RH, Z1)
    zb = 3.22                                                                 # 拉梁：离地坪 3 m，走路碰不到头
    hb = IY * (1 - (zb - Z0) / (Z1 - Z0)) + 0.06
    for x in (-2.0, -0.25, 2.05):
        k = 1.0 if abs(x) < RH else 1 - 0.5 * (abs(x) - RH) / (IX - RH)
        beam(G, rng, (x, -hb * k, zb), (x + 0.04, hb * k, zb), 0.13, 0.15, mats.tint("wood", "#7E5F42"), bevel=0.022, segs=4, warp=0.010)
    for a, b in (((-IX, -IY + 0.05, Z0 - 0.02), (IX, -IY + 0.05, Z0 - 0.02)), ((-IX, IY - 0.05, Z0 - 0.02), (IX, IY - 0.05, Z0 - 0.02)), ((-IX + 0.05, -IY, Z0 - 0.02), (-IX + 0.05, IY, Z0 - 0.02)), ((IX - 0.05, -IY, Z0 - 0.02), (IX - 0.05, IY, Z0 - 0.02))):
        beam(G, rng, a, b, 0.14, 0.15, mats.tint("wood", "#84654A"), bevel=0.018, segs=6, warp=0.008)
        if max(a[1], b[1]) > 0:                                                      # 踢脚板；正面有门，断开
            beam(G, rng, (a[0], a[1], FL + 0.05), (b[0], b[1], FL + 0.05), 0.10, 0.11, mats.tint("wood", "#8E6C4C"), segs=4)
    for a, b in ((-IX, dr["s"] - wall.front(0) - 0.72), (dr["s"] - wall.front(0) + 0.72, IX)):
        beam(G, rng, (a, -IY + 0.05, FL + 0.05), (b, -IY + 0.05, FL + 0.05), 0.10, 0.11, mats.tint("wood", "#8E6C4C"), segs=4)
    # ---- 壁炉
    fx, y0, y1 = 1.15, 1.42, IY
    pal = ["#BFA986", "#AF9878", "#C9B695", "#A48F72"]
    hearth = K.stone(rng, 2.05, 1.32, 0.14, n=4, corner=0.10, rough=0.02, cuts=0, skew=0.01).move(fx, 1.55, FL + 0.03)
    G.add(hearth, mats.tint("stone", "#B7A486"), STONE, smooth=True)
    for sx in (-1, 1):
        z = FL + 0.04
        for r in range(4):
            h = [0.27, 0.24, 0.26, 0.24][r]
            G.add(K.stone(rng, 0.36 * rng.uniform(0.94, 1.06), 0.80, h * 0.98, n=2, corner=0.16, rough=0.025, cuts=1, skew=0.03).move(fx + sx * 0.72, (y0 + y1) / 2 + 0.02, z + h / 2), mats.tint("stone", pal[rng.integers(0, 4)]) * rng.uniform(0.92, 1.06), STONE, smooth=True)
            z += h
    zt = FL + 1.05
    beam(G, rng, (fx - 1.02, y0 + 0.04, zt + 0.08), (fx + 1.02, y0 + 0.05, zt + 0.10), 0.22, 0.19, mats.tint("wood", "#745338"), bevel=0.025, segs=4, warp=0.010)
    beam(G, rng, (fx - 1.12, y0 - 0.02, zt + 0.21), (fx + 1.12, y0 - 0.02, zt + 0.21), 0.36, 0.045, mats.tint("wood", "#8D6A48"), bevel=0.010, segs=4)
    soot = lambda p, **k: quad(G, mats, p, "stone", "#54463B", STONE, **k)
    a, b = fx - 0.51, fx + 0.51
    soot([(a, y1 - 0.12, FL), (b, y1 - 0.12, FL), (b, y1 - 0.12, zt + 0.1), (a, y1 - 0.12, zt + 0.1)])
    soot([(a, y0 + 0.02, FL), (a, y1, FL), (a, y1, zt + 0.1), (a, y0 + 0.02, zt + 0.1)])
    soot([(b, y1, FL), (b, y0 + 0.02, FL), (b, y0 + 0.02, zt + 0.1), (b, y1, zt + 0.1)])
    lo = np.array([(fx - 0.92, y0 + 0.03, zt - 0.03), (fx + 0.92, y0 + 0.03, zt - 0.03), (fx + 0.92, y1 + 0.02, zt - 0.03), (fx - 0.92, y1 + 0.02, zt - 0.03)])
    hi = np.array([(CH[0] - 0.38, CH[1] - 0.32, 4.45), (CH[0] + 0.38, CH[1] - 0.32, 4.45), (CH[0] + 0.38, CH[1] + 0.32, 4.45), (CH[0] - 0.38, CH[1] + 0.32, 4.45)])
    t = np.linspace(0, 1, 7)
    soot([(a, y0 + 0.05, zt + 0.02), (a, y1, zt + 0.02), (b, y1, zt + 0.02), (b, y0 + 0.05, zt + 0.02)])
    bend = 1 - (1 - t) ** 1.35                                                # 烟罩先收得快，再斜着通到烟囱
    Vh = np.concatenate([lo + (hi - lo) * np.array([bb, tt, tt])[None] for tt, bb in zip(t, bend)])
    rows = [np.concatenate([np.linspace(r[i], r[(i + 1) % 4], 4, endpoint=False) for i in range(4)]) for r in Vh.reshape(7, 4, 3)]
    Vh = np.concatenate(rows)
    G.add(surf_piece(Vh, grid_faces(7, 16, wrap=True), np.stack([np.tile(np.arange(16) * 0.4, 7), Vh[:, 2]], 1)), mats.tint("plaster", "#EAD6AE") * (0.80 + 0.22 * smooth(1.4, 2.6, Vh[:, 2]))[:, None], PLAS, smooth=True)
    for i in range(5):                                                        # 柴火架上几根粗柴
        x, dz = (-0.26, -0.09, 0.08, 0.24, 0.0)[i], (0, 0, 0, 0, 0.11)[i]
        log(G, mats, rng, (fx + x, 1.50, FL + 0.17 + dz), (fx + x * 0.7, 1.98, FL + 0.18 + dz), 0.055, bark="#4A3527", heart="#8A5A34")
    G.add(K.tube([(fx - 0.50, 1.95, FL + 0.86), (fx - 0.1, 1.72, FL + 0.90), (fx + 0.06, 1.70, FL + 0.90), (fx + 0.06, 1.70, FL + 0.80)], 0.012, 5), (1, 1, 1), IRON, smooth=True)
    pr = [(0.02, 0.0), (0.11, 0.015), (0.155, 0.09), (0.150, 0.17), (0.125, 0.205), (0.137, 0.22), (0.115, 0.22), (0.11, 0.18)]
    G.add(K.lathe(pr, 14, rng, 0.006).move(fx + 0.06, 1.70, FL + 0.50), mats.tint("plaster", "#3E3733"), PLAS, smooth=True)
    a = np.linspace(0, math.pi, 9)
    G.add(K.tube(np.stack([fx + 0.06 + 0.13 * np.cos(a), np.full(9, 1.70), FL + 0.70 + 0.10 * np.sin(a)], 1), 0.006, 4), (1, 1, 1), IRON, smooth=True)
    fire = Geo()
    flames(fire, rng, (fx, 1.66, FL + 0.19))
    fire.mesh("Fire", coll, [mats.m["fire"]], sharp=None)
    empty("MARK_fire_hearth", coll, (fx, 1.80, FL + 0.18), 0.0, r=0.25)
    for x, r, h, col in ((-0.86, 0.075, 0.17, "#C9B48D"), (-0.66, 0.060, 0.24, "#7E9A9A"), (0.80, 0.085, 0.14, "#B9694A"), (0.60, 0.055, 0.19, "#E6DABD")):
        crock(G, mats, rng, (fx + x, y0 - 0.02, zt + 0.235), r, h, col)
    for i, (x, z, r) in enumerate(((-0.72, 1.86, 0.13), (-0.40, 1.80, 0.105), (0.42, 1.84, 0.12))):       # 铜锅挂在烟罩前
        yy = y0 + 0.03 + (z - zt + 0.03) / (4.48 - zt) * (CH[1] - 0.35 - y0) - 0.07
        G.add(K.lathe([(0.005, 0.0), (r * 0.96, 0.004), (r, 0.05), (r * 1.05, 0.055), (r * 0.94, 0.05), (r * 0.90, 0.012), (0.0, 0.010)], 16).turn(math.pi / 2, 0, 0).move(fx + x, yy, z), mats.tint("plaster", "#D08650"), PLAS, smooth=True)
        G.add(K.plank(rng, 0.20, 0.02, 0.008, segs=1).turn(0, -math.pi / 2, 0).move(fx + x, yy - 0.01, z + r - 0.01), (1.3, 1.3, 1.3), IRON)
    for i in range(9):                                                        # 炉边的备柴
        log(G, mats, rng, (fx + 1.10 + 0.13 * (i % 3) + 0.06 * (i // 3 % 2), 1.55, FL + 0.07 + 0.12 * (i // 3)), (fx + 1.12 + 0.13 * (i % 3) + 0.06 * (i // 3 % 2), 2.08, FL + 0.07 + 0.12 * (i // 3)), 0.062, split=i % 2 == 0)
    cols += [("hearth", (fx, 1.72, FL + 0.7), (0.95, 0.50, 0.9), 0), ("firewood", (fx + 1.28, 1.84, FL + 0.2), (0.24, 0.32, 0.25), 0)]
    # ---- 床
    bx0, bx1, by0, by1 = -IX + 0.04, -IX + 2.02, IY - 1.06, IY - 0.04
    wd = lambda h="#9A7449": mats.tint("wood", h) * rng.uniform(0.88, 1.08)
    for x, h in ((bx0 + 0.03, 1.02), (bx1 - 0.03, 0.70)):
        for y in (by0 + 0.04, by1 - 0.04):
            beam(G, rng, (x, y, FL), (x, y, FL + h), 0.075, 0.075, wd(), up=(1, 0, 0), bevel=0.012)
        for z in np.arange(0.38, h - 0.05, 0.155):
            beam(G, rng, (x, by0 + 0.04, FL + z), (x, by1 - 0.04, FL + z), 0.028, 0.135, wd())
    for y in (by0 + 0.03, by1 - 0.03):
        beam(G, rng, (bx0, y, FL + 0.32), (bx1, y, FL + 0.32), 0.04, 0.17, wd())
    def bed_top(u, v):                                                        # 被子：中间鼓、边上垂下来，带几道褶
        x = bx0 + 0.52 + u * (bx1 - bx0 - 0.60)
        y = by0 - 0.035 + v * (by1 - by0 + 0.02)
        e_ = smooth(0.0, 0.16, v)
        z = FL + 0.36 + 0.24 * e_ + 0.030 * np.sin(u * 7 + v * 4) * e_ + 0.018 * np.sin(u * 17 + 2) * (1 - e_)
        return np.stack([x, y - 0.02 * np.sin(u * 17) * (1 - e_), z], 1)
    G.add(K.sheet(bed_top, 14, 9, su=1.4, sv=1.2), mats.tint("quilt", "#E2C3A4") * 1.18, QUILT, smooth=True)
    G.add(K.sheet(lambda u, v: np.stack([bx0 + 0.42 + 0.16 * u, by0 - 0.03 + v * (by1 - by0 + 0.01), FL + 0.37 + 0.255 * smooth(0, 0.16, v) + 0.03 * np.sin(u * math.pi)], 1), 3, 9, 0.2, 1.0), mats.tint("plaster", "#F4ECDB") * 1.1, PLAS, smooth=True)
    pil = K.stone(rng, 0.40, 0.68, 0.19, n=4, corner=0.62, rough=0.04, cuts=0, skew=0.04).turn(0, 0.22, 0).move(bx0 + 0.27, (by0 + by1) / 2, FL + 0.64)
    G.add(pil, mats.tint("plaster", "#FBF4E4") * 1.12, PLAS, smooth=True)
    G.add(K.stone(rng, bx1 - bx0 - 0.1, by1 - by0 - 0.24, 0.20, n=2, corner=0.1, rough=0.01, cuts=0, skew=0).move((bx0 + bx1) / 2, (by0 + by1) / 2 + 0.05, FL + 0.44), mats.tint("plaster", "#EADFC6"), PLAS, smooth=True)
    cols.append(("bed", ((bx0 + bx1) / 2, (by0 + by1) / 2, FL + 0.32), ((bx1 - bx0) / 2 + 0.02, (by1 - by0) / 2 + 0.03, 0.34), 0))
    zs = 1.62                                                                 # 床头上方一块搁板：书和小罐
    beam(G, rng, (bx0 + 0.1, IY - 0.12, zs), (bx1 - 0.35, IY - 0.12, zs), 0.21, 0.032, wd("#8B6746"))
    x = bx0 + 0.22
    for i in range(9):
        w, h = rng.uniform(0.026, 0.05), rng.uniform(0.17, 0.24)
        G.add(K.plank(rng, h, 0.15, w, bevel=0.004, segs=1, warp=0.001).turn(0, -math.pi / 2, 0).turn(0, 0.14 if i == 8 else 0, 0).move(x + w / 2, IY - 0.12, zs + 0.016), mats.tint("plaster", ["#8E4B3C", "#4F6E78", "#B08A4A", "#6B7B4E", "#D8C9A6", "#7A5A6B"][rng.integers(0, 6)]), PLAS)
        x += w + 0.004
    crock(G, mats, rng, (bx1 - 0.62, IY - 0.12, zs + 0.016), 0.07, 0.15, "#6F8E93")
    # ---- 窗前的桌椅
    tx, ty = -2.02, -1.30
    table(G, mats, rng, (tx, ty, FL), 1.26, 0.74)
    chair(G, mats, rng, (tx + 0.10, ty + 0.72, FL), 0.12 + math.pi * 0)
    chair(G, mats, rng, (tx - 1.02, ty + 0.05, FL), math.pi / 2 - 0.15)
    h = FL + 0.74
    crock(G, mats, rng, (tx - 0.12, ty - 0.12, h), 0.075, 0.19, "#6E93A3")                               # 桌上一罐野花
    bush(G, rng, (tx - 0.12, ty - 0.12, h + 0.26), (0.12, 0.12, 0.11), 46, (0.045, 0.075), flowers=ROSE + WHITE_ + YEL, nf=22, fr=0.030)
    G.add(K.plank(rng, 0.42, 0.24, 0.022, bevel=0.007, segs=1).turn(0, 0, 0.3).move(tx + 0.10, ty + 0.05, h + 0.012), wd("#C09A66"), WOODM)
    G.add(K.stone(rng, 0.24, 0.13, 0.10, n=3, corner=0.7, rough=0.05, cuts=0).turn(0, 0, 0.35).move(tx + 0.27, ty + 0.12, h + 0.07), mats.tint("plaster", "#C98B45"), PLAS, smooth=True)
    G.add(K.lathe([(0.03, 0), (0.06, 0.006), (0.115, 0.055), (0.12, 0.062), (0.10, 0.05), (0.05, 0.014), (0.0, 0.012)], 14).move(tx - 0.42, ty + 0.10, h), mats.tint("plaster", "#E9DEC4"), PLAS, smooth=True)
    for k in range(5):
        G.add(K.stone(rng, 0.07, 0.07, 0.066, n=2, corner=0.9, rough=0.02, cuts=0).move(tx - 0.42 + 0.045 * math.cos(k * 1.4) * (k > 0), ty + 0.10 + 0.045 * math.sin(k * 1.4) * (k > 0), h + 0.055 + (0.04 if k == 0 else 0)), mats.tint("plaster", ["#C8402F", "#D8703A", "#B8B04A"][k % 3]), PLAS, smooth=True)
    lp = np.array([tx + 0.35, ty + 0.45, 2.30])
    lantern(G, mats, rng, lp, 1.25, hook=[lp + [0, 0, 0.38], lp + [0, 0.02, 0.62], lp + [0.0, 0.05, 0.92]])
    empty("MARK_lantern_table", coll, lp + UP * 0.12)
    cols += [("table", (tx, ty, FL + 0.37), (0.63, 0.37, 0.37), 0), ("chair1", (tx + 0.10, ty + 0.74, FL + 0.3), (0.21, 0.21, 0.3), 0), ("chair2", (tx - 1.02, ty + 0.05, FL + 0.3), (0.21, 0.21, 0.3), 0)]
    # ---- 东墙的碗橱
    cy0, cy1, cx = 0.38, 1.36, IX - 0.02
    for y in np.linspace(cy0, cy1, 3)[:-1]:
        for k in range(3):
            w = (cy1 - cy0) / 6
            beam(G, rng, (cx - 0.44, y + (k + 0.5) * w, FL + 0.05), (cx - 0.44, y + (k + 0.5) * w, FL + 0.82), w - 0.008, 0.028, wd("#7C9088"), up=(1, 0, 0), bevel=0.006)
        G.add(K.stone(rng, 0.03, 0.03, 0.03, n=1, corner=0.6, cuts=0).move(cx - 0.475, y + (0.40 if y < cy0 + 0.1 else 0.09), FL + 0.46), (1.4, 1.3, 1.1), IRON, smooth=True)
    for y in (cy0, cy1):
        beam(G, rng, (cx - 0.22, y, FL), (cx - 0.22, y, FL + 0.84), 0.03, 0.44, wd("#7C9088"), up=(1, 0, 0))
        beam(G, rng, (cx - 0.12, y, FL + 0.88), (cx - 0.12, y, FL + 1.90), 0.028, 0.24, wd("#7C9088"), up=(1, 0, 0))
    beam(G, rng, (cx - 0.24, cy0 - 0.04, FL + 0.865), (cx - 0.24, cy1 + 0.04, FL + 0.865), 0.52, 0.042, wd("#A27B52"))
    for z in (1.27, 1.60, 1.92):
        beam(G, rng, (cx - 0.12, cy0, FL + z), (cx - 0.12, cy1, FL + z), 0.24, 0.026, wd("#7C9088"))
    for z, items in ((0.887, 5), (1.284, 5), (1.614, 6)):
        for k in range(items):
            y = cy0 + 0.11 + (cy1 - cy0 - 0.2) * k / (items - 1)
            if z > 1.5:                                                      # 立着的盘子
                r = 0.095 * rng.uniform(0.85, 1.1)
                G.add(K.lathe([(0.01, 0.0), (r * 0.55, 0.004), (r, 0.022), (r * 0.98, 0.027), (r * 0.5, 0.010), (0.0, 0.008)], 12).turn(0, -math.pi / 2 + 0.2, 0).move(cx - 0.05, y, FL + z + r), mats.tint("plaster", ["#E9E2D0", "#8FB0B8", "#E4CDA0"][k % 3]), PLAS, smooth=True)
            else:
                crock(G, mats, rng, (cx - (0.14 if z > 1 else 0.20), y, FL + z), rng.uniform(0.045, 0.075), rng.uniform(0.11, 0.22), ["#C9824E", "#E6DABD", "#6F8E93", "#A9B48A", "#8E5A45", "#D9B26A"][rng.integers(0, 6)])
    cols.append(("cupboard", (cx - 0.24, (cy0 + cy1) / 2, FL + 0.95), (0.26, (cy1 - cy0) / 2 + 0.03, 0.97), 0))
    # ---- 门边：木桶、苹果筐、挂帽
    r = [(0.20, 0), (0.245, 0.18), (0.255, 0.34), (0.245, 0.50), (0.205, 0.68), (0.18, 0.68), (0.18, 0.62)]
    bp = (IX - 0.34, -1.72, FL)
    G.add(K.lathe(r, 16, rng, 0.012).move(*bp), mats.tint("wood", "#96704A"), WOODM, smooth=True)
    G.add(K.lathe([(0.19, 0.63), (0.0, 0.63)], 16).move(*bp), mats.tint("wood", "#B08C60"), WOODM)
    for z, q in ((0.12, 0.236), (0.54, 0.240)):
        a = np.linspace(0, TAU, 17)
        G.add(K.tube(np.stack([bp[0] + q * np.cos(a), bp[1] + q * np.sin(a), np.full(17, FL + z)], 1), 0.011, 4, caps=False), (1.2, 1.2, 1.2), IRON, smooth=True)
    sk = np.array([IX - 0.86, -1.90, FL])                                     # 柳条筐
    for k in range(6):
        a = np.linspace(0, TAU, 15)
        q = 0.15 + 0.012 * k
        G.add(K.tube(sk + np.stack([q * np.cos(a), q * np.sin(a), 0.03 + 0.037 * k + 0.006 * np.sin(a * 7 + k * math.pi)], 1), 0.021, 4, rng, 0.08, caps=False), mats.tint("wood", "#B99058") * rng.uniform(0.85, 1.1), WOODM, smooth=True)
    for k in range(11):
        a, q = k * 2.4, 0.045 * math.sqrt(k)
        G.add(K.stone(rng, 0.085, 0.085, 0.08, n=2, corner=0.9, rough=0.02, cuts=0).move(sk[0] + q * math.cos(a), sk[1] + q * math.sin(a), FL + 0.27 - 0.012 * k ** 0.5), mats.tint("plaster", ["#C8402F", "#D65A38", "#C9A33F"][k % 3]), PLAS, smooth=True)
    cols += [("barrel", (bp[0], bp[1], FL + 0.35), (0.25, 0.25, 0.35), 0), ("basket", (sk[0], sk[1], FL + 0.14), (0.2, 0.2, 0.14), 0)]
    hat = K.lathe([(0.205, -0.006), (0.205, 0.004), (0.10, 0.02), (0.095, 0.08), (0.06, 0.11), (0.0, 0.115)], 18, rng, 0.02).turn(math.pi / 2 + 0.12, 0, 0)
    hat.V = hat.V @ rot(0, 0, math.pi).T + np.array([2.62, -IY + 0.03, 1.62])
    G.add(hat, mats.tint("thatch", "#E0BE7E"), STRAW, smooth=True)
    # ---- 地毯：一圈圈编出来的
    ang = np.linspace(0, TAU, 40, endpoint=False)
    rg = [0.0, 0.16, 0.30, 0.42, 0.55, 0.70, 0.82, 0.93, 1.0]
    cc = ["#B4523A", "#E2C98F", "#4F7480", "#E2C98F", "#C4603F", "#8D9A5B", "#E2C98F", "#A8452F"]
    for k in range(8):
        V = np.concatenate([np.stack([0.42 + 1.12 * q * np.cos(ang), 0.02 + 0.74 * q * np.sin(ang), np.full(40, FL + 0.018 + 0.004 * (q < 0.99))], 1) for q in rg[k:k + 2]])
        G.add(surf_piece(V, grid_faces(2, 40, wrap=True, flip=True), np.stack([np.tile(ang, 2) * 0.9, np.repeat([0.0, 0.1], 40)], 1)), mats.tint("wood", cc[k]) * rng.uniform(0.95, 1.05), WOODM, smooth=True)
    # ---- 挂着的草药
    for x, y, cset, tip in ((-0.25, -0.85, 0, ["#8C7FBE", "#A79AD2"]), (-0.22, -0.45, 1, None), (-0.24, 0.55, 2, ["#E9C24D", "#D9A53A"]), (-0.26, 0.95, 0, ["#D88B9C", "#E8AFB8"]), (2.08, -0.50, 1, ["#C9503E"]), (2.06, 0.35, 0, None)):
        herbs(G, rng, (x, y, zb - 0.16), rng.uniform(0.30, 0.42), cols=(("#7E9A52", "#93A860", "#6C8648"), ("#8C9A5E", "#A8AE72", "#7C8A50"), ("#A89A5A", "#8FA055", "#BBA968"))[cset], tip=tip)
    sill = wall.pos(wins["front"][0]["s"] + 0.42, 1.0, -0.36)[0]
    pot(G, mats, rng, (sill[0], sill[1], 1.02), 0.075, 0.12)
    bush(G, rng, (sill[0], sill[1], 1.18), (0.09, 0.08, 0.10), 30, (0.04, 0.07), flowers=RED_, nf=9, fr=0.026)
    ob = G.mesh("Inside", coll, house_mats(mats, True), sharp=42, occ=dict(dist=0.55, floor=False, strength=0.9))
    skies = []
    for o in [dr] + [w[0] for w in wins.values()]:
        s, z = o["s"], (o["z0"] + o["z1"]) / 2
        nn = np.r_[wall.path(s)[1][0], 0.0]
        skies.append((wall.pos(s, z, -0.38)[0], nn, o["w"] * (o["z1"] - o["z0"])))
    light_bake(ob, [((fx, 1.36, FL + 0.55), 1.50, 0.60), (lp + UP * 0.1, 0.45, 0.35)], skies)
    return cols


def solids_cottage(coll, wall, roof, dr, FL, ter, DX, SX, steps, furn, CH):
    """碰撞盒：墙按门洞断开，家具各一只。可站面：地坪 + 门槛斜坡 + 石台 + 台阶斜坡 + 屋面。"""
    HX, HY, t = wall.hx, wall.hy, 0.20
    a, b = DX - dr["w"] / 2 + 0.05, DX + dr["w"] / 2 - 0.05
    z0, z1 = -1.2, 2.45
    zc, hz = (z0 + z1) / 2, (z1 - z0) / 2
    for n, x0, x1 in (("front_l", -HX, a), ("front_r", b, HX)):
        col_box(n, coll, ((x0 + x1) / 2, -HY + t, zc), ((x1 - x0) / 2, t, hz))
    col_box("lintel", coll, (DX, -HY + t, (dr["z1"] + 2.45) / 2), (dr["w"] / 2, t, (2.45 - dr["z1"]) / 2))
    col_box("DOOR_main", coll, (DX, -HY + 0.14, FL + 1.03), (dr["w"] / 2, 0.06, 1.03))         # 与门同名：门开时由网页端关掉
    col_box("back", coll, (0, HY - t, zc), (HX, t, hz))
    for n, sx in (("left", -1), ("right", 1)):
        col_box(n, coll, (sx * (HX - t), 0, zc), (t, HY - 2 * t, hz))
    for n, c, h, y in furn:
        col_box(n, coll, c, h, y)
    x0, x1, y0, y1 = ter
    col_box("terrace", coll, ((x0 + x1) / 2, (y0 + y1) / 2, -0.62), ((x1 - x0) / 2, (y0 - y1) / 2, 0.50))
    col_box("bench", coll, (-0.28, -2.93, 0.25), (0.66, 0.18, 0.25))                              # 比一步能跨的高一点，免得走着走着上了凳
    p, q = wall.pos(wall.left(2.0), 0.5, 0.24)[0], wall.pos(wall.left(0.1), 0.5, 0.24)[0]
    col_box("woodpile", coll, (p + q) / 2, (0.24, abs(p[1] - q[1]) / 2, 0.70))
    col_box("chimney", coll, (CH[0] + 0.05, CH[1], 5.0), (0.38, 0.33, 0.95))
    IX, IY = HX - 0.40, HY - 0.40
    V = [(-IX, -IY, FL), (IX, -IY, FL), (IX, IY, FL), (-IX, IY, FL), (a, -IY, FL), (b, -IY, FL), (a, -HY - 0.12, FL), (b, -HY - 0.12, FL), (a - 0.1, -HY - 0.42, 0.0), (b + 0.1, -HY - 0.42, 0.0)]
    raw_mesh("WALK_floor", coll, V, [(0, 4, 5, 1, 2, 3), (6, 7, 5, 4), (8, 9, 7, 6)])
    yb, zb = y1 - 0.10 - 0.33 * steps + 0.10, -0.17 * steps
    w = 0.80
    V = [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (SX - w, y1, 0), (SX + w, y1, 0), (SX - w, yb, zb), (SX + w, yb, zb), (SX - w, yb - 0.7, zb - 0.36), (SX + w, yb - 0.7, zb - 0.36)]
    raw_mesh("WALK_terrace", coll, V, [(3, 4, 5, 2, 1, 0), (6, 7, 5, 4), (8, 9, 7, 6)])
    walk_roof(coll, roof)


def walk_roof(coll, roof, nu=36, d=(-0.10, 0.6, 1.4, 2.3, 3.2)):
    """屋面的可站面：贴着草束的平均厚度，稀疏网格，屋脊封口。"""
    d = np.r_[[x for x in d if x < roof.D - 0.4], roof.D - 0.02]
    u = np.linspace(0, roof.U, nu, endpoint=False)
    P, N, _, _ = roof.frame(np.tile(u, len(d)), np.repeat(d, nu))
    P = P + N * 0.06
    raw_mesh("WALK_roof", coll, np.concatenate([P, P[-nu:] * np.array([1, 0, 1])]), grid_faces(len(d) + 1, nu, wrap=True))


# ============================================================================ 副屋
def build_cottage2():
    """石墙双坡茅草屋：山墙到顶，正面屋坡掀起一道眼皮窗，东头贴着外砌的大烟囱。漆成灰绿的门和窗板，绣球花。"""
    rng = np.random.default_rng(3319)
    coll = K.ensure_coll("AST_Cottage2")
    mats = Mats([((1.82, -2.95, 1.78), 0.70), ((-1.75, -2.95, 1.30), 0.40), ((2.72, -2.90, 1.30), 0.16)])
    gz = ground_of("cottage2")
    FL, HX, HY = 0.08, 3.8, 2.5
    wall = Wall(HX, HY, 0.16, 0.030, 0.040, seed=23)
    ZE, ZR, X0, B0 = 2.40, 5.02, HX + 0.34, HY + 0.44
    DX = 1.02
    paintc = "#6F9189"
    lid = (X0 - 1.55, 1.52, 3.15, 0.72, 0.86)                                  # 眼皮窗：u 中心、唇口、收口、掀起、半宽
    k = dict(seed=17, sag=0.13, horn=0.13)
    front, back = Gable(-1, X0, B0, ZE, ZR, brow=((DX, -1, 0.12, 0.8),), lid=lid, **k), Gable(1, X0, B0, ZE, ZR, **k)
    CX = HX + 0.02                                                             # 外砌烟囱：贴着东山墙
    near = lambda P: (P[:, 0] > CX - 0.20) & (np.abs(P[:, 1]) < 0.40)

    # ---- 茅草：比主屋旧一些，灰一点
    t = Geo()
    old, moss = ["#B59C6A", "#A5905F", "#BBA470"], ["#8A9150", "#76854A", "#9A9A5A"]
    gold = ["#C79A52", "#D2A860", "#CDA158", "#D8B26C"]
    ropec, woodc = mats.tint("wood", "#94744A"), mats.tint("wood", "#866846")
    colf = [straw_color(r, mats, rng, gold, old, moss, 1.15) for r in (front, back)]
    for r, c in zip((front, back), colf):
        thatch(t, r, mats, rng, c, 7, avoid=near, seg=22, gap=0.195 if r is front else 0.235, fringe=0.86)
    ridge_cap(t, [front, back], front.crest(), mats, rng, colf[0], woodc, ropec, avoid=near, roll="#C69C55")
    eyelid(t, front, mats, rng, colf[0], coll)
    for r in (front, back):                                                    # 屋里朝下的一层：给影子封口，从门缝也看不穿
        V = np.array([(-HX + 0.3, r.side * (HY - 0.1), ZE + 0.02), (HX - 0.3, r.side * (HY - 0.1), ZE + 0.02), (HX - 0.3, 0, ZR - 0.42), (-HX + 0.3, 0, ZR - 0.42)])
        f = [(0, 1, 2, 3)] if r.side > 0 else [(3, 2, 1, 0)]
        t.add(K.Piece(V, f), mats.tint("thatch", "#5A472F"), 0)
    top = t.mesh("ThatchRoof", coll, [mats.m["thatch"], mats.m["wood"], mats.m["plaster"], mats.m["glass"]], sharp=None)

    # ---- 石墙
    G = Geo()
    F_ = wall.front
    dr = dict(s=F_(DX), w=1.14, z0=FL, z1=2.16, door=True)
    wins = dict(front=(dict(s=F_(-1.75), w=1.02, z0=0.96, z1=1.74), 4, True), side=(dict(s=F_(2.72), w=0.52, z0=1.08, z1=1.62), 2, False),
                west=(dict(s=wall.left(0.55), w=0.66, z0=1.02, z1=1.66), 2, False), attic=(dict(s=wall.left(-0.05), w=0.44, z0=3.02, z1=3.50), 2, False), back=(dict(s=wall.back(-1.2), w=0.70, z0=1.06, z1=1.70), 2, False))
    holes = [dr] + [w[0] for w in wins.values()]
    prof_h = np.linspace(0, 1, 200)
    prof_y, prof_z = front.b0 * front.w(prof_h), ZE + (ZR - ZE) * prof_h

    def top_of(s):                                                             # 墙顶藏在草顶底下
        P = np.abs(wall.path(np.asarray(s, float))[0])
        return np.interp(-P[:, 1], -prof_y, prof_z) + front.horn * (P[:, 0] / X0) ** 3 * np.interp(-P[:, 1], -prof_y, prof_h) - 0.15

    o1 = wins["front"][0]
    off = [(o1["s"] - o1["w"] / 2 - 0.40, o1["s"] + o1["w"] / 2 + 0.40, o1["z0"], o1["z1"]), (dr["s"] - 0.80, dr["s"] + 0.80, dr["z1"], dr["z1"] + 0.16)] + [(o["s"] - o["w"] / 2 - 0.15, o["s"] + o["w"] / 2 + 0.15, o["z1"], o["z1"] + 0.10) for o in holes[1:]] + [(wall.right(-0.72), wall.right(0.72), -9.0, 2.30)]      # 窗板、过梁、烟囱背后
    clear = lambda L: np.ones(len(L), bool)
    isl = [(F_(-0.55), 1.50, 0.62, 0.50), (F_(-3.05), 1.30, 0.42, 0.50), (F_(2.0), 1.75, 0.30, 0.45), (F_(3.3), 0.95, 0.30, 0.30), (wall.left(1.6), 1.3, 0.6, 0.6), (wall.left(-1.5), 1.9, 0.6, 0.5), (wall.left(0.7), 2.6, 0.6, 0.35),
           (wall.back(1.6), 1.4, 0.9, 0.6), (wall.back(-2.6), 1.6, 0.6, 0.5), (wall.right(1.7), 1.5, 0.4, 0.6)]
    cream, tone, tan = mats.tint("plaster", "#F1E4C6"), mats.tint("plaster", "#E8D6AE"), mats.tint("plaster", "#C9AD80")
    joint, lich = mats.tint("stone", "#8F7E64"), mats.tint("stone", "#8E8B5E")

    def paint(k, s, z):
        n = wall.noise(s, z, 1.3, 71, 2)
        c = np.repeat({0: cream, 3: tone, 1: tan, 2: joint}[k][None], len(s), 0) * (1 + 0.07 * n[:, None])
        w = (0.6 * smooth(0.7, 0.0, z + 0.3 * n))[:, None]
        c = c * (1 - w) + (lich if k == 2 else mats.tint("plaster", "#B9A97E")) * w
        return c * (1 - smooth(1.35, 1.75, z)[:, None] * smooth(2.6, 2.3, z)[:, None] * np.array([0.05, 0.10, 0.20]))

    lay = skin(G, mats, wall, dict(size=(0.57, 0.325), keep_off=off, base=-9.0, halo=0.075, paint=paint, islands=isl, top=top_of, thick=0.030), rng, holes, -0.72, 5.02, clear, [], mid=(PLAS, 0, STONE), detail=1.0)
    lay = lay[lay[:, 1] + lay[:, 3] / 2 > np.array([gz(*wall.path(a)[0][0]) for a in lay[:, 0]]) - 0.20]

    def dirt(s, z):                                                            # 墙脚发暗生苔，山墙尖上晒得白
        n = wall.noise(s, z, 1.1, 88, 2)
        w = np.clip(smooth(0.9, -0.2, z + 0.5 * n) * 0.45 + 0.25 * smooth(0.25, 0.7, n), 0, 1)[:, None]
        return 1 - w * np.array([0.28, 0.16, 0.42])

    face = np.array([wall.path(q[0])[1][0][1] < -0.3 for q in lay])
    for m, k_ in ((face, 3), (~face, 2)):
        lay_stones(G, mats, wall, lay[m], rng, ["#BFA988", "#AE9C82", "#C9B797", "#A3937B", "#B7A994", "#998B78", "#C2A67E"], front=(0.022, 0.058), gap=0.022, sides=k_, dirt=dirt, plain=lambda n: n[1] > -0.3)
    n = 48
    s, z = np.tile(np.linspace(0, wall.L, n, endpoint=False), 2), np.repeat([DEEP, -0.70], n)
    G.add(surf_piece(wall.pos(s, z, 0.0), grid_faces(2, n, wrap=True), np.stack([s, z], 1)), joint, STONE, smooth=True, occ=0.4)
    for sx in (-1, 1):                                                         # 正面两角、门边立几块大角石
        z = -0.55
        i = 0
        while z < 2.2:
            h = rng.uniform(0.34, 0.44)
            w, d = (0.52, 0.34) if i % 2 else (0.34, 0.52)
            G.add(K.stone(rng, w, d, h - 0.02, n=1, corner=0.22, rough=0.03, cuts=1, skew=0.03).move(sx * (HX - 0.035 * max(z, 0) - w / 2 + 0.075), -HY + 0.035 * max(z, 0) + d / 2 - 0.075, z + h / 2), mats.tint("stone", ["#C8B595", "#BBA988", "#D0C0A2"][i % 3]) * rng.uniform(0.92, 1.05), STONE, smooth=True)
            z += h
            i += 1
    stone_c = mats.tint("stone", "#C2B293")
    for sx in (-1, 1):                                                         # 檐角垫石：从墙角挑出来托住草檐
        for sy in (-1, 1):
            G.add(K.stone(rng, 0.62, 0.66, 0.34, n=2, corner=0.20, rough=0.03, cuts=1, skew=0.04).move(sx * (HX - 0.09), sy * (HY - 0.02), 2.27), stone_c * rng.uniform(0.92, 1.02), STONE, smooth=True)
    for key, (o, nx, sh) in wins.items():
        reveal(G, wall, o, 0.24, mats.tint("plaster", "#E6D7B8"), PLAS, inner=0.0)
        window(G, mats, wall, o, rng, coll, key, nx=nx, wood="#6F8A82", shutters=paintc if sh else None, sill=False, lintel=False)
        w = o["w"]
        G.add(wall.put(K.stone(rng, w + 0.34, 0.26, 0.17, n=1, corner=0.22, rough=0.03, cuts=1).move(0, 0.06, 0.075), o["s"], o["z1"]), stone_c * rng.uniform(0.94, 1.05), STONE, smooth=True)       # 石过梁、石窗台
        G.add(wall.put(K.stone(rng, w + 0.22, 0.30, 0.09, n=1, corner=0.22, rough=0.03, cuts=0).move(0, 0.02, -0.035), o["s"], o["z0"]), stone_c * 1.05, STONE, smooth=True)
    reveal(G, wall, dr, 0.34, mats.tint("plaster", "#B8A481"), PLAS, inner=0.0)
    door_frame(G, mats, wall, dr, rng, wood="#5E4A38")

    # ---- 外砌烟囱：下宽上窄，肩上铺斜石
    pal = ["#BFA988", "#AE9C82", "#C9B797", "#A3937B", "#B7A994"]
    for (z0, z1, hx, hy) in ((-0.62, 2.35, 0.34, 0.80), (2.35, 3.30, 0.33, 0.56)):
        w = Wall(hx, hy, 0.05, 0.012, 0.015, 41 + int(z0), lambda q, z0=z0: q + np.array([CX + 0.22, 0, z0]))
        m = 24
        s, z = np.tile(np.linspace(0, w.L, m, endpoint=False), 2), np.repeat([DEEP - z0 if z0 < 0 else 0.0, z1 - z0], m)
        G.add(surf_piece(w.pos(s, z, -0.012), grid_faces(2, m, wrap=True), np.stack([s, z], 1)), joint, STONE, smooth=True, occ=0.35)
        L = [q for q in K.courses(rng, w.L, z1 - z0, size=(0.50, 0.29), jitter=0.30) if w.pos(q[0], q[1])[0][0] > HX - 0.02]
        lay_stones(G, mats, w, L, rng, pal, front=(0.02, 0.05), gap=0.020, sides=2, plain=FAR, dirt=(lambda s, z, z0=z0: dirt(np.zeros(len(z)), z + z0)) if z0 < 0 else None)
        for sy in (-1, 1):                                                     # 肩石
            G.add(K.stone(rng, 0.76, 0.34, 0.12, n=1, corner=0.20, rough=0.03, cuts=1).turn(sy * -0.62, 0, 0).move(CX + 0.22, sy * (hy - 0.12), z1 + 0.05), mats.tint("stone", "#B9AB90"), STONE, smooth=True)
    chimney(G, mats, rng, (CX + 0.20, 0.0), 3.20, 5.78, 0.32, 0.36, (0.030, 0.02), coll, pal=["#C9B797", "#BFA988", "#AE9C82", "#D0C2A4", "#B7A994"], size=(0.38, 0.245), name="cottage2")

    # ---- 门前：一块大门石、两级宽台阶
    zg = gz(DX, -3.4)
    G.add(K.stone(rng, 1.90, 1.05, 0.40, n=4, corner=0.10, rough=0.02, cuts=1, skew=0.01).move(DX, -HY - 0.52, FL - 0.06 - 0.20), mats.tint("stone", "#C6B697"), STONE, smooth=True)
    z, y, nstep = FL - 0.06, -HY - 1.04, 0
    while z - 0.17 > zg - 0.10:
        z -= 0.17
        nstep += 1
        G.add(K.stone(rng, 1.62 - 0.12 * nstep, 0.50, 0.40, n=3, corner=0.12, rough=0.025, cuts=1, skew=0.02).move(DX - 0.14 * nstep, y - 0.10, z - 0.20), mats.tint("stone", "#BCAC8D"), STONE, smooth=True)
        y -= 0.32
    foot = (y - 0.1, z)                                                        # 台阶落地处，给可站斜坡用
    st = lambda x, y: (x, y, gz(x, y))
    b = np.array(st(-0.42, -2.92))                                             # 石凳：两块墩子一条石板
    for sx in (-0.42, 0.42):
        G.add(K.stone(rng, 0.24, 0.32, 0.62, n=2, corner=0.18, rough=0.03, cuts=1).move(b[0] + sx, b[1], b[2] + 0.08), mats.tint("stone", "#A99A80"), STONE, smooth=True)
    G.add(K.stone(rng, 1.30, 0.42, 0.11, n=4, corner=0.14, rough=0.025, cuts=1, skew=0.01).move(b[0], b[1], b[2] + 0.42), mats.tint("stone", "#CABB9D"), STONE, smooth=True)
    empty("MARK_seat_bench", coll, (b[0], b[1] - 0.02, b[2] + 0.475), 0.0, w=1.2, high=0.475)
    hk = wall.pos(F_(1.82), 2.0, 0.02)[0]
    lantern(G, mats, rng, hk + np.array([0, -0.26, -0.36]), 1.1, hook=[hk, hk + np.array([0, -0.14, 0.05]), hk + np.array([0, -0.26, 0.02]), hk + np.array([0, -0.265, -0.05])])
    empty("MARK_lantern_door", coll, hk + np.array([0, -0.26, -0.24]))
    barrel(G, mats, rng, st(3.45, -2.98), 0.27, 0.80)
    cartwheel(G, mats, rng, np.array(st(-3.10, -2.72)), 0.52)
    house = G.mesh("House", coll, house_mats(mats), sharp=42, occ=dict(dist=0.50, floor=False), others=[top])
    ob = door("cottage2", coll, mats, wall, dr, rng, paintc, open_=1.45, battens=(0.30, 1.62))

    # ---- 门里：一间两米见方的储藏间，够探身进去看一眼，夜里透暖光
    I = Geo()
    x0, x1, y0, y1, zt = DX - 1.15, DX + 1.15, -HY + 0.34, -HY + 2.30, 2.32
    for p, key, c, m in ((((x0, y1, FL), (x1, y1, FL), (x1, y1, zt), (x0, y1, zt)), "plaster", "#A78E68", PLAS), (((x0, y0, FL), (x0, y1, FL), (x0, y1, zt), (x0, y0, zt)), "plaster", "#A78E68", PLAS),
                         (((x1, y1, FL), (x1, y0, FL), (x1, y0, zt), (x1, y1, zt)), "plaster", "#A78E68", PLAS), (((x0, y0 - 0.34, FL), (x1, y0 - 0.34, FL), (x1, y1, FL), (x0, y1, FL)), "wood", "#7A5C40", WOODM),
                         (((x0, y0, zt), (x0, y1, zt), (x1, y1, zt), (x1, y0, zt)), "wood", "#5A4430", WOODM)):
        quad(I, mats, p, key, c, m)
    wl, wr = DX - dr["w"] / 2 + 0.02, DX + dr["w"] / 2 - 0.02
    for a, b_ in ((x0, wl), (wr, x1)):
        quad(I, mats, [(b_, y0, FL), (a, y0, FL), (a, y0, zt), (b_, y0, zt)], "plaster", "#8E7856", PLAS)
    quad(I, mats, [(wr, y0, dr["z1"] - 0.02), (wl, y0, dr["z1"] - 0.02), (wl, y0, zt), (wr, y0, zt)], "plaster", "#8E7856", PLAS)
    table(I, mats, rng, (DX + 0.25, y1 - 0.36, FL), 1.1, 0.55)
    for q, col in ((-0.1, "#6F8E93"), (0.12, "#C9824E"), (0.55, "#D9B26A")):
        crock(I, mats, rng, (DX + q, y1 - 0.34, FL + 0.74), 0.08, rng.uniform(0.15, 0.28), col)
    beam(I, rng, (x0 + 0.1, y1 - 0.12, FL + 1.45), (x1 - 0.1, y1 - 0.12, FL + 1.45), 0.2, 0.03, mats.tint("wood", "#7E6147"))
    for k in range(3):
        crock(I, mats, rng, (x0 + 0.45 + 0.42 * k, y1 - 0.12, FL + 1.465), rng.uniform(0.05, 0.08), rng.uniform(0.12, 0.24), ["#C9824E", "#E6DABD", "#6F8E93", "#A9B48A"][k % 4])
    lp = np.array([DX + 0.45, y1 - 0.40, FL + 0.74])
    lantern(I, mats, rng, lp, 1.0)
    ins = I.mesh("Inside", coll, house_mats(mats, True), sharp=42, occ=dict(dist=0.6, floor=False))
    light_bake(ins, [(lp + UP * 0.25 + np.array([0, -0.20, 0]), 0.85, 0.40)], [(wall.pos(dr["s"], 1.1, -0.30)[0], np.array([0, -1.0, 0]), 1.2)], ambient=0.02)

    # ---- 草木：蓝紫绣球一左一右，常春藤爬上西山墙
    P = Geo()
    blue, lilac = ["#8E9FDC", "#A9B4E8", "#7C8BD0", "#B7A8E2"], ["#C9A2DA", "#DDB6DF", "#B48CD0", "#E9C9E4"]
    for x, y, r, fl in ((0.02, -2.95, 0.36, blue), (2.30, -2.98, 0.42, lilac), (2.92, -2.92, 0.34, blue), (-2.45, -2.90, 0.36, lilac)):
        hydrangea(P, rng, np.array(st(x, y)), r, fl)
    climber(P, rng, wall, [[(wall.left(-1.95), -0.4), (wall.left(-1.85), 0.9), (wall.left(-1.35), 1.7), (wall.left(-0.9), 2.7)], [(wall.left(-1.85), 0.9), (F_(-3.55), 1.5), (F_(-3.2), 2.15)], [(wall.left(-1.35), 1.7), (wall.left(-1.8), 2.4)], [(wall.left(-1.95), -0.3), (wall.left(-1.1), 0.7), (wall.left(-0.35), 0.95)]],
            500, (0.095, 0.155), greens=["#4F7F38", "#5F9440", "#3F6B36", "#719F42", "#86B848"], spread_=0.21)
    for x, fl, nf in ((-3.60, WHITE_, 14), (-1.95, YEL, 12), (-1.35, WHITE_, 14), (3.75, WHITE_, 12)):
        y = -2.5 - rng.uniform(0.24, 0.42)
        r = rng.uniform(0.16, 0.22)
        bush(P, rng, (x, y, gz(x, y) + 0.02), (r, r * 0.8, r), 38, (0.07, 0.12), flowers=fl, nf=nf, fr=0.034)
    spots = [(x, -2.5 - rng.uniform(0.12, 0.45)) for x in np.r_[np.linspace(-3.8, -0.8, 6), np.linspace(2.2, 3.9, 4)]] + [(-3.8 - rng.uniform(0.1, 0.3), y) for y in np.linspace(-2.2, 2.3, 7)] + [(x, 2.5 + rng.uniform(0.1, 0.3)) for x in np.linspace(-3.6, 3.6, 7)] + [(4.5, y) for y in (-1.2, -0.4, 0.5, 1.3)]
    for x, y in spots:
        n = 11
        b = np.column_stack([x + rng.normal(0, 0.13, n), y + rng.normal(0, 0.10, n), np.full(n, gz(x, y) - 0.03)])
        grass(P, rng, b, rng.uniform(0.14, 0.38, n), rng.uniform(0.028, 0.046, n), pick_cols(rng, ["#6BAC27", "#7DB936", "#5C9A2B", "#93C446"], n))
    for r in (front, back):
        for _ in range(7):
            q, nn, _, _ = r.frame(np.array([rng.uniform(0.3, r.U - 0.3)]), np.array([rng.uniform(r.D - 0.5, r.D - 0.1) if r is front else rng.uniform(0.2, r.D)]))
            grass(P, rng, q[0] + nn[0] * 0.06 + rng.normal(0, 0.05, (8, 3)) * np.array([1, 1, 0.2]), rng.uniform(0.10, 0.24, 8), 0.016, pick_cols(rng, ["#8DA94A", "#A3B45A", "#7C9A42"], 8), nrm=unit(nn[0] + UP))
    P.mesh("Plants", coll, house_mats(mats))

    # ---- 碰撞与可站面
    zc, hz = 0.6, 1.8
    rx0, rx1, ry1 = DX - 1.15, DX + 1.15, -HY + 2.30                            # 储藏间的三面墙；其余全是实心
    col_box("body_l", coll, ((-HX + rx0) / 2, 0.17, zc), ((rx0 + HX) / 2, HY - 0.17, hz))
    col_box("body_r", coll, ((HX + rx1) / 2, 0.17, zc), ((HX - rx1) / 2, HY - 0.17, hz))
    col_box("body_n", coll, ((rx0 + rx1) / 2, (ry1 + HY) / 2, zc), ((rx1 - rx0) / 2, (HY - ry1) / 2, hz))
    col_box("lintel", coll, (DX, -HY + 0.17, (dr["z1"] + 2.4) / 2), (dr["w"] / 2, 0.17, (2.4 - dr["z1"]) / 2))
    col_box("DOOR_main", coll, (DX, -HY + 0.17, FL + 1.0), (dr["w"] / 2, 0.06, 1.0))
    col_box("table", coll, (DX + 0.25, ry1 - 0.36, FL + 0.37), (0.56, 0.29, 0.38))
    a, b = DX - dr["w"] / 2 + 0.05, DX + dr["w"] / 2 - 0.05
    for nme, p, q in (("front_l", -HX, a), ("front_r", b, HX)):
        col_box(nme, coll, ((p + q) / 2, -HY + 0.17, zc), ((q - p) / 2, 0.17, hz))
    col_box("chimney", coll, (CX + 0.20, 0, 2.4), (0.36, 0.80, 3.4))
    col_box("bench", coll, (-0.42, -2.92, gz(-0.42, -2.92) + 0.25), (0.62, 0.20, 0.26))
    col_box("barrel", coll, (3.45, -2.98, gz(3.45, -2.98) + 0.4), (0.26, 0.26, 0.4))
    yb, z = foot
    c = 0.14 * nstep
    V = [(a - 0.35, -HY - 1.0, FL - 0.06), (b + 0.35, -HY - 1.0, FL - 0.06), (b + 0.35, -HY + 0.10, FL - 0.06), (a - 0.35, -HY + 0.10, FL - 0.06), (a - 0.2 - c, yb, z), (b + 0.2 - c, yb, z), (a - 0.2 - c, yb - 0.6, z - 0.3), (b + 0.2 - c, yb - 0.6, z - 0.3)]
    raw_mesh("WALK_step", coll, V, [(0, 1, 2, 3), (4, 5, 1, 0), (6, 7, 5, 4)])
    raw_mesh("WALK_room", coll, [(rx0, -HY - 0.05, FL), (rx1, -HY - 0.05, FL), (rx1, ry1, FL), (rx0, ry1, FL)], [(0, 1, 2, 3)])
    for r, nme in ((front, "WALK_roof_s"), (back, "WALK_roof_n")):
        d = np.r_[-0.10, 0.9, lid[1] - 0.02, lid[1] + 0.02, 2.4, r.D - 0.02] if r.lid else np.r_[-0.10, 1.2, 2.5, r.D - 0.02]
        u = np.linspace(0, r.U, 15)
        Q, N, _, _ = r.frame(np.tile(u, len(d)), np.repeat(d, 15), )
        if r.lid:
            up = np.repeat(d > lid[1], 15)
            Q2, _, _, _ = r.frame(np.tile(u, len(d)), np.repeat(d, 15), up=True)
            Q = np.where(up[:, None], Q2, Q)
        Q = Q + N * 0.06
        raw_mesh(nme, coll, np.concatenate([Q, Q[-15:] * np.array([1, 0, 1])]), grid_faces(len(d) + 1, 15))      # 最后一排收到脊线上，不留缝
    return coll


def eyelid(G, roof, mats, rng, colf, coll):
    """眼皮窗：掀起的草檐底下补一层壳、一圈垂草，里面是弧顶的灰泥窗脸和一扇小窗。材质序号：0 草 1 木 2 灰泥 3 玻璃。"""
    uc, d1, d2, H, wd = roof.lid
    u = np.linspace(uc - 2.1 * wd, uc + 2.1 * wd, 25)
    d = np.linspace(d1, d2 + 0.15, 8)
    uu, dd = np.tile(u, 8), np.repeat(d, 25)
    P, N, _, _ = roof.frame(uu, dd, up=True)
    G.add(surf_piece(P - N * 0.015, grid_faces(8, 25), np.stack([-dd, uu], 1)), colf(uu, dd) * 0.86, 0, nrm=N, occ=0.30)
    a, na, _, _ = roof.frame(u, np.full(25, d1), up=True)
    base = roof.surf(u, np.full(25, d1 + 0.30))
    lipu = a + np.array([0, 0.30 * -roof.side, -0.02])
    lipu[:, 2] = np.maximum(a[:, 2] - 0.10, base[:, 2] - 0.05)
    G.add(K.Piece(np.concatenate([a, lipu]), grid_faces(2, 25, flip=True).tolist() + grid_faces(2, 25).tolist()), mats.tint("thatch", "#7A5E38"), 0, occ=0.6)
    face = np.concatenate([base - UP * 0.10 + np.array([0, -0.02, 0]), np.column_stack([base[:, :2] + np.array([0, -0.02]), np.maximum(lipu[:, 2] + 0.03, base[:, 2] - 0.09)])])
    G.add(surf_piece(face, grid_faces(2, 25), face[:, [0, 2]]), mats.tint("plaster", "#EBDCB8"), 2, occ=0.25)
    m = np.nonzero(roof.lift(u, np.full(25, d1)) > 0.03)[0]
    q = np.linspace(u[m[0]], u[m[-1]], 24) + rng.uniform(-0.03, 0.03, 24)
    tufts(G, roof.frame, rng, q, np.full(24, d1 + 0.24), rng.uniform(0.72, 0.98, 24), rng.uniform(0.20, 0.30, 24), rng.uniform(0.045, 0.075, 24), colf, 0, root=0.80, occ=(0.35, 0.0))
    n = 44
    q = np.interp((np.arange(n) + rng.uniform(-0.3, 0.3, n)) / (n - 1), [0, 1], [u[m[0]], u[m[-1]]])

    def fr(uq, dq):                                                            # 垂草挂在唇口上
        P, N, S_, _ = roof.frame(uq, np.full(len(uq), d1 + 0.05), up=True)
        g = unit(np.array([0, 0.40 * roof.side, -1.0]))
        return P + g * (d1 + 0.05 - dq)[:, None], unit(np.cross(S_, -g)), S_, np.repeat(-g[None], len(uq), 0)
    k = roof.lift(q, np.full(n, d1)) / H
    tufts(G, fr, rng, q, np.full(n, d1 + 0.05) + rng.normal(0, 0.015, n), (0.14 + 0.07 * k) * rng.uniform(0.85, 1.15, n), rng.uniform(0.11, 0.17, n), 0.03, lambda a_, b_: colf(a_, np.full(len(a_), d1 + 0.2)), 0, rows=(0.0, 1.0), tooth=(0.02, 0.08), dome=0.02, back=0.5, root=0.75, occ=(0.25, 0.0))
    c = roof.surf(np.array([uc]), np.array([d1 + 0.30]))[0]
    w, h = 0.66, 0.36
    zc, y = c[2] + 0.085 + h / 2, c[1] - 0.02
    for sx in (-1, 1):
        G.add(K.plank(rng, h, 0.055, 0.06, segs=1).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2).move(c[0] + sx * (w / 2 - 0.02), y - 0.02, zc - h / 2), mats.tint("wood", "#6F8A82"), 1)
    for sz in (-1, 1):
        G.add(K.plank(rng, w + 0.05, 0.07, 0.055, segs=1).move(c[0] - w / 2 - 0.025, y - 0.025, zc + sz * (h / 2 - 0.01)), mats.tint("wood", "#6F8A82") * 0.95, 1)
    for sx in (-w / 6, w / 6):
        G.add(K.plank(rng, h, 0.024, 0.03, segs=1, warp=0.001).turn(0, -math.pi / 2, 0).turn(0, 0, math.pi / 2).move(c[0] + sx, y - 0.02, zc - h / 2), mats.tint("wood", "#6F8A82"), 1)
    G.add(K.Piece([(c[0] - w / 2, y - 0.006, zc - h / 2), (c[0] + w / 2, y - 0.006, zc - h / 2), (c[0] + w / 2, y - 0.006, zc + h / 2), (c[0] - w / 2, y - 0.006, zc + h / 2)], [(0, 1, 2, 3)], None, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)), (1, 1, 1), 3)
    empty("MARK_window_eyelid", coll, (c[0], y - 0.05, zc), 0.0, w=w, h=h)


def hydrangea(G, rng, p, r, flowers):
    """绣球：一丛大叶子上顶着一团团圆花球。花球用几十片小瓣铺在球面上，成团不散。"""
    bush(G, rng, p + UP * r * 0.55, (r, r * 0.8, r * 0.85), 64, (0.11, 0.17), sway=0.02, low=0.5)
    m = 8
    a, q = np.arange(m) * 2.4 + rng.uniform(0, 6), np.sqrt((np.arange(m) + 0.6) / m)
    for k in range(m):
        c = p + np.array([r * 0.92 * q[k] * math.cos(a[k]), r * 0.75 * q[k] * math.sin(a[k]) - 0.05, r * (0.62 + 0.86 * math.sqrt(max(1 - 0.72 * q[k] ** 2, 0)))])
        R = rng.uniform(0.085, 0.125)
        n = 17
        d = unit(rng.normal(0, 1, (n, 3)) + np.array([0, -0.30, 0.55]))
        col = lin(flowers)[rng.integers(0, len(flowers))] * (0.72 + 0.40 * smooth(-0.4, 0.9, d[:, 2]))[:, None] * rng.normal(1, 0.05, (n, 1))
        leaves(G, rng, c + d * R, d, rng.uniform(0.070, 0.095, n), col, wide=1.05, droop=0.0, soft=0.88, sway=0.02, fine=True)


def barrel(G, mats, rng, p, r, h):
    """接雨水的木桶。"""
    pr = [(0.80, 0), (0.94, 0.25), (1.0, 0.5), (0.95, 0.76), (0.82, 1.0), (0.74, 1.0), (0.74, 0.90)]
    G.add(K.lathe([(r * a, h * b) for a, b in pr], 16, rng, 0.010).move(*p), mats.tint("wood", "#8B6B4B"), WOODM, smooth=True)
    G.add(K.lathe([(r * 0.75, h * 0.91), (0.0, h * 0.91)], 16).move(*p), mats.tint("wood", "#42626A"), WOODM)
    for z in (0.10, 0.34, 0.68, 0.92):
        q = r * np.interp(z, [b for _, b in pr[:5]], [a for a, _ in pr[:5]]) + 0.004
        a = np.linspace(0, TAU, 17)
        G.add(K.tube(np.stack([p[0] + q * np.cos(a), p[1] + q * np.sin(a), np.full(17, p[2] + z * h)], 1), 0.010, 4, caps=False), (1.2, 1.2, 1.2), IRON, smooth=True)


def cartwheel(G, mats, rng, p, r):
    """倚着墙的旧车轮。"""
    lean = rot(-0.20, 0, 0)
    c = p + np.array([0, 0, r * 0.98])
    a = np.linspace(0, TAU, 21)
    ring_ = lambda q, off: np.stack([q * np.cos(a), np.full(21, off), q * np.sin(a)], 1) @ lean.T + c
    G.add(K.tube(ring_(r, 0), 0.038, 6, caps=False), mats.tint("wood", "#8A7057"), WOODM, smooth=True)
    G.add(K.tube(ring_(r + 0.030, 0), 0.016, 4, caps=False), (1.2, 1.2, 1.2), IRON, smooth=True)
    G.add(K.tube(np.array([[0, -0.09, 0], [0, 0.09, 0]]) @ lean.T + c, 0.075, 9), mats.tint("wood", "#765C45"), WOODM, smooth=True)
    for k in range(10):
        t = TAU * k / 10 + 0.1
        d = np.array([math.cos(t), 0, math.sin(t)])
        G.add(K.tube(np.array([d * 0.06, d * (r - 0.02)]) @ lean.T + c, [0.024, 0.019], 5), mats.tint("wood", "#907658") * rng.uniform(0.85, 1.1), WOODM, smooth=True)


if __name__ == "__main__":
    K.stage(floor=None)
    want = K.argv() or ["cottage", "cottage2"]
    if "cottage" in want:
        X.export("cottage", build_cottage())
    if "cottage2" in want:
        for o in list(bpy.data.objects):                                       # 两座房各有一扇 DOOR_main，先清台再建下一座
            bpy.data.objects.remove(o)
        X.export("cottage2", build_cottage2())
