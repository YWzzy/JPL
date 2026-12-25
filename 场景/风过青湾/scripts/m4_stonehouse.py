"""《风过青湾》M4 石作建筑：红瓦农舍 farmhouse、水磨屋 mill、石拱桥 bridge、风车 windmill。

    Blender -b --factory-startup --python-exit-code 1 --python m4_stonehouse.py -- farmhouse mill bridge windmill

每座一个资产包。石块、瓦片、木板都是单独的几何；大面（灰泥、砌缝）只当底。
尺寸对着真实落点做：地面高低从 m4_site.h() 取，石基、支腿、引水渠都落在地里，不悬空。
局部约定：墙面坐标 (u, v, d) = 沿墙、向上、离墙向外；屋面坐标 (u, q, d) = 沿檐口、从檐口往里的水平距离、离瓦面向外。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, X, SITE = K.load("m4_textures"), K.load("m4_export"), K.load("m4_site")

import bpy
import numpy as np

pi, cos, sin = math.pi, math.cos, math.sin
PRE = "TEX_M4_Stonehouse_"


# ============================================================================ 贴图
def tex_tile():
    """陶瓦：一格 1.2 m。短笔横着绕瓦身走（顺坡的长笔会被看成木纹），零星白地衣和暗点。"""
    def paint():
        p = K.Painter(PRE + "Tile", 1024, 1.2, "#C9A28C", seed=61)
        t = ["#D3AD95", "#C9A28C", "#BD957F", "#D1A586", "#C39E8E"]
        up = pi / 2
        p.strokes(80, (0.3, 0.8), (0.15, 0.4), t, ang=(up, 0.8), brush="wash", alpha=0.9, brk=(0.2, 0.8))
        p.strokes(300, (0.05, 0.14), (0.035, 0.080), t, ang=(0, 0.5), brush="dry", grain=0.05, jit=0.02)
        p.strokes(120, (0.04, 0.12), (0.020, 0.045), ["#DDB9A1", "#D9B295"], ang=(0, 0.5), brush="leaf", brk=(0.75, 1.0))
        p.strokes(60, (0.04, 0.10), (0.018, 0.040), ["#B58F7C", "#B28B78"], ang=(0, 0.6), brush="leaf", brk=(0.1, 0.4))
        p.strokes(60, (0.014, 0.040), (0.010, 0.026), ["#DCD0BA", "#D3C9AE"], ang=(0, 2), brush="dab", brk=(0.5, 0.9))
        p.strokes(50, (0.012, 0.030), (0.008, 0.016), ["#A07B6A"], ang=(0, 2), brush="dab", brk=(0, 0.2))
        return p.render()
    return K.tex(PRE + "Tile", paint)


def tex_slate():
    """石板瓦：一格 1.2 m，v 顺坡。冷灰底，劈裂面是短横笔，夹一点暖褐。"""
    def paint():
        p = K.Painter(PRE + "Slate", 1024, 1.2, "#A9AFB2", seed=71)
        t = ["#B3B9BB", "#A9AFB2", "#9DA4A9", "#B0B1AC", "#A3ABB2"]
        p.strokes(80, (0.3, 0.8), (0.12, 0.35), t, ang=(0.1, 0.4), brush="wash", alpha=0.9, brk=(0.2, 0.8))
        p.strokes(420, (0.10, 0.30), (0.025, 0.070), t, ang=(0.05, 0.25), brush="dry", grain=0.09, jit=0.02)
        p.strokes(110, (0.08, 0.26), (0.010, 0.026), ["#C6CBCB", "#C9C6BC"], ang=(0.05, 0.25), brush="dry", brk=(0.75, 1.0))
        p.strokes(90, (0.08, 0.22), (0.008, 0.018), ["#878F96", "#8D8B86"], ang=(0.05, 0.3), brush="leaf", brk=(0.0, 0.3))
        p.strokes(26, (0.02, 0.06), (0.014, 0.034), ["#C2C3AC", "#B9BCA0"], ang=(0, 2), brush="dab", brk=(0.4, 0.8))
        return p.render()
    return K.tex(PRE + "Slate", paint)


def tex_cloth():
    """风叶帆布：一格 2 m。大片软晕是日晒旧色，细经纬线很淡，几道雨渍。"""
    def paint():
        p = K.Painter(PRE + "Cloth", 1024, 2.0, "#E2D8C2", seed=81)
        t = ["#E9E0CC", "#E2D8C2", "#D9CEB6", "#E5D9BF"]
        p.strokes(70, (0.5, 1.4), (0.25, 0.7), t, ang=(pi / 2, 0.4), brush="wash", alpha=0.9, brk=(0.2, 0.8))
        p.strokes(200, (0.25, 0.8), (0.05, 0.14), t, ang=(pi / 2, 0.12), brush="dry", grain=0.05, jit=0.012)
        p.strokes(110, (0.4, 1.2), (0.004, 0.007), ["#CFC3AA", "#D3C8B0"], ang=(pi / 2, 0.01), brush="line", brk=(0.2, 0.6))
        p.strokes(110, (0.4, 1.2), (0.004, 0.007), ["#CFC3AA", "#EFE8D8"], ang=(0, 0.01), brush="line", brk=(0.2, 0.8))
        p.strokes(18, (0.2, 0.6), (0.05, 0.14), ["#C9B793", "#CDBB98"], ang=(pi / 2, 0.2), brush="wash", alpha=0.6, brk=(0.1, 0.5))
        return p.render()
    return K.tex(PRE + "Cloth", paint)


def tex_glass():
    """玻璃：一格 1 m。深青底，斜着几道天光。夜里整块由 glow 点亮。"""
    def paint():
        p = K.Painter(PRE + "Glass", 512, 1.0, "#54808A", seed=91)
        p.strokes(40, (0.4, 0.9), (0.15, 0.35), ["#4A737F", "#5D8C94", "#446A78"], ang=(0.9, 0.15), brush="wash", alpha=0.9)
        p.strokes(26, (0.3, 0.8), (0.04, 0.12), ["#6FA3AC", "#7FB4BA", "#4A7683"], ang=(0.9, 0.06), brush="flat", grain=0.05)
        p.strokes(9, (0.3, 0.7), (0.02, 0.06), ["#B5DADA", "#A5D0D3"], ang=(0.9, 0.05), brush="flat", grain=0.04, brk=(0.8, 1))
        return p.render()
    return K.tex(PRE + "Glass", paint)


def tex_water():
    """渠水：一格 3 m（顺流 u）× 1.5 m。平涂浅蓝，长横笔深浅相间，少量白沫线。"""
    def paint():
        p = K.Painter(PRE + "Water", (1024, 512), (3.0, 1.5), "#62AFD0", seed=101)
        t = ["#62AFD0", "#55A2C8", "#74BDD8", "#4C97BF"]
        p.strokes(60, (0.8, 2.0), (0.14, 0.34), t, ang=(0, 0.04), brush="wash", alpha=0.95, brk=(0.3, 0.7))
        p.strokes(70, (0.4, 1.2), (0.04, 0.11), t, ang=(0, 0.05), brush="leaf", grain=0.03)
        p.strokes(26, (0.3, 0.9), (0.020, 0.045), ["#9CD6E6", "#A9DDEA"], ang=(0, 0.05), brush="leaf", brk=(0.6, 0.9))
        p.strokes(11, (0.25, 0.7), (0.014, 0.032), ["#EAF7F9", "#F4FBFB"], ang=(0, 0.05), brush="leaf", brk=(0.8, 1.0))
        return p.render()
    return K.tex(PRE + "Water", paint)


class Mats:
    """本模块全部材质：名字 → 槽位、贴图平均色（给顶点色求倍率用）。"""

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        cloth, water, stone, lime, wood = tex_cloth(), tex_water(), T.stone(), T.plaster(), T.wood()
        fire = dict(tail="c = mix(c, base * vec3(0.50, 0.29, 0.14) * (1.0 - occ * 0.6), wbNight * 0.85);")                      # 屋里入夜由炉火照着，不跟着月光变蓝
        for k, (c, b), span, web in (
                ("stone", stone, 1.6, {}), ("plaster", lime, 3.0, {}), ("wood", wood, (2.0, 1.0), {}),
                ("in_stone", stone, 1.6, fire), ("in_plaster", lime, 3.0, fire), ("in_wood", wood, (2.0, 1.0), fire),
                ("tile", tex_tile(), 1.2, {}), ("slate", tex_slate(), 1.2, {}), ("cloth", cloth, 2.0, dict(side="double", body=self.THIN)),
                ("glass", tex_glass(), 1.0, dict(glow=1, glowColor="#FFC873")), ("lamp", cloth, 2.0, dict(glow=1, glowColor="#FFD98F", side="double")),
                ("water", water, (3.0, 1.5), dict(side="double", body=self.flow(0.32))), ("fall", water, (3.0, 1.5), dict(side="double", body=self.flow(0.95)))):
            m = K.mat_paint("MAT_M4_SH_" + k.capitalize(), c, b, span)
            if web:
                m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **web})
            self.put(k, m, K.mean_hex(c))
        self.put("plant", K.mat_plant(), np.ones(3))
        self.put("iron", K.mat_flat("MAT_M4_SH_Iron", "#FFFFFF"), np.ones(3))

    # 薄布透光：背着太阳时按另一面受光算，略暗、偏暖，格子和绳的影子会透过来
    THIN = "if (dot(N, wbSunDir) < 0.0) { N = -N; base *= vec3(0.95, 0.87, 0.72); }"

    @staticmethod
    def flow(v):
        """水纹顺着 u 方向流。v：每秒走几格贴图。"""
        return "vec2 wq = uv - vec2(wbTime * %.2f, 0.0); base = texture2D(wbMap, wq).rgb * wbTint; brk = texture2D(wbBrk, wq).r;" % v

    def put(self, k, m, base):
        self.idx[k], self.base[k] = len(self.list), base
        self.list.append(m)

    def tint(self, k, col):
        return K.tint_of(col, self.base[k])


M = None        # Mats，首次建造时创建


# ============================================================================ 装配
class Asm:
    """攒一件：小件按名字取材质、按目标色上色；`with A.at(...)` 里加的东西都落在那套局部坐标里。"""

    def __init__(self):
        self.g, self.stack = K.Geo(), [(np.eye(3), np.zeros(3))]
        self.gain = 1.0                                                          # 屋里的件整体乘这个倍率：背阴处的冷色会把暖墙压成灰，先抬回来

    def at(self, t=(0, 0, 0), yaw=0.0, R=None):
        asm = self

        class Push:
            def __enter__(_):
                R0, t0 = asm.stack[-1]
                r = K.rot(0, 0, yaw) if R is None else np.asarray(R)
                asm.stack.append((R0 @ r, R0 @ np.asarray(t, float) + t0))

            def __exit__(_, *a):
                asm.stack.pop()
        return Push()

    def world(self, p):
        R, t = self.stack[-1]
        return np.asarray(p, float) @ R.T + t

    def add(self, p, col, mat, smooth=False, k=None):
        """col 目标色（十六进制）；k 逐顶点亮度倍率 (n,) 或 (n,3)。"""
        c = M.tint(mat, col) * self.gain
        if self.gain is INDOOR and "in_" + mat in M.idx:
            mat = "in_" + mat
        if k is not None:
            k = np.asarray(k, float)
            c = c * (k[:, None] if k.ndim == 1 else k)
        self.g.add(K.Piece(self.world(p.V), p.F, p.wear, p.uv), c, M.idx[mat], smooth)
        return self

    def done(self, name, coll, sharp=34, occ=0.9, others=(), origin=None, strength=1.0):
        ob = self.g.to_object(name, coll, M.list, sharp=sharp)
        if origin is not None:
            ob.data.transform(K.Matrix.Translation(-K.Vector(origin)))
            ob.location = origin
            bpy.context.view_layer.update()
        if occ:
            K.bake_occ(ob, dist=occ, rays=40, floor=False, others=others, strength=strength)
            me = ob.data                                                         # 玻璃和灯纸不吃缝隙遮蔽，否则白天像蒙了灰
            v = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", v)
            lit = [i for pl in me.polygons if pl.material_index in (M.idx["glass"], M.idx["lamp"]) for i in pl.vertices]
            v[lit] *= 0.3
            thin = [i for pl in me.polygons if pl.material_index == M.idx["cloth"] for i in pl.vertices]
            v[thin] *= 0.35                                                      # 布贴着格架，按缝隙算会整片发黑
            me.attributes["occ"].data.foreach_set("value", v)
        return ob


class Plant:
    """叶与花：一次性攒成一个物体。法线取整团的走向而不是每片叶自己的，受光才会成片。"""

    def __init__(self):
        self.V, self.F, self.c, self.nr, self.occ, self.sw, self.n = [], [], [], [], [], [], 0

    def put(self, V, F, col, nrm, occ, sway):
        V = np.asarray(V, float)
        k = len(V)
        one = lambda a, w: np.broadcast_to(np.asarray(a, float), (k, w) if w > 1 else (k,))
        self.V.append(V)
        self.F += [tuple(int(i) + self.n for i in f) for f in F]
        self.c.append(one(col, 3)), self.nr.append(one(nrm, 3)), self.occ.append(one(occ, 1)), self.sw.append(one(sway, 1))
        self.n += k

    def leaves(self, rng, P, N, size, cols, occ=0.0, sway=0.02, droop=0.5, spread=0.5, shape=None):
        """P 落点、N 所在面的朝向。叶尖朝下垂、略外翘，像瓦一样一片压一片。"""
        P, N = np.asarray(P, float), K.unit(N)
        n = len(P)
        shape = LEAF if shape is None else shape
        d = K.unit(rng.normal(0, spread, (n, 3)) + np.array([0, 0, -droop]) + 0.30 * N)
        d = K.unit(d - 0.75 * (d * N).sum(1, keepdims=True) * N)
        s = K.unit(np.cross(N + rng.normal(0, 0.25, (n, 3)), d))
        up = np.cross(d, s)
        L = size * rng.uniform(0.75, 1.25, n)
        V = P[:, None] + (L[:, None, None] * (shape[None, :, 0:1] * d[:, None] + shape[None, :, 1:2] * s[:, None] + shape[None, :, 2:3] * up[:, None]))
        m = len(shape)
        c = np.asarray(cols, float)
        c = np.repeat(c if c.ndim == 2 else np.broadcast_to(c, (n, 3)), m, 0) * np.tile(np.linspace(0.90, 1.10, m), n)[:, None]
        nn = K.unit(N + rng.normal(0, 0.16, (n, 3)))
        F = [tuple(range(i * m, i * m + m)) for i in range(n)]
        self.put(V.reshape(-1, 3), F, c, np.repeat(nn, m, 0), np.repeat(np.broadcast_to(occ, (n,)), m), np.repeat(np.broadcast_to(sway, (n,)), m) * np.tile(shape[:, 0] * 0.6 + 0.4, n))

    def bloom(self, rng, p, nrm, r, col, heart="#F3D36B", sway=0.02, layers=1):
        """一朵花：花瓣各一片，花心一小片。layers=2 时是重瓣蔷薇。"""
        nrm = K.unit(np.asarray(nrm, float) + rng.normal(0, 0.18, 3))
        a = K.unit(np.cross(nrm, (0.3, 0.2, 1.0)))
        b = np.cross(nrm, a)
        for q in range(layers):
            r1, lift, ph = r * (1 - 0.42 * q), 0.10 + 0.35 * q, rng.uniform(0, 6)
            petals = 5 if q == 0 else 3
            for i in range(petals):
                t = ph + i * K.TAU / petals
                e, f = cos(t) * a + sin(t) * b, -sin(t) * a + cos(t) * b
                w = r1 * 3.6 / petals
                o = p + nrm * r1 * (0.05 * (i % 2) + 0.12 * q)
                V = [o, o + e * r1 * 0.58 - f * w + nrm * r1 * lift, o + e * r1 * 0.98 - f * w * 0.52 + nrm * r1 * lift * 0.8, o + e * r1 * 0.98 + f * w * 0.52 + nrm * r1 * lift * 0.8, o + e * r1 * 0.58 + f * w + nrm * r1 * lift]
                self.put(V, [(0, 1, 2, 3, 4)], K.to_lin(col) * np.array([[0.72], [1.0], [1.10], [1.10], [0.96]]) * (1 - 0.14 * q) * rng.uniform(0.95, 1.05), nrm, 0, sway)
        t = np.arange(5) * K.TAU / 5
        c = p + nrm * r * (0.16 + 0.3 * (layers - 1))
        self.put(c + 0.24 * r * (np.cos(t)[:, None] * a + np.sin(t)[:, None] * b), [(0, 1, 2, 3, 4)], K.to_lin(heart), nrm, 0, sway)

    def tuft(self, rng, p, h, n, cols, lean=0.35, w=0.022, sway=0.05):
        """一撮草：几片宽叶从一点散开。"""
        for _ in range(n):
            a, k = rng.uniform(0, K.TAU), rng.uniform(0.6, 1.15) * h
            o = np.array([cos(a), sin(a), 0]) * lean * k * rng.uniform(0.3, 1.2)
            s = np.array([-sin(a), cos(a), 0]) * w * rng.uniform(0.7, 1.3)
            q = p + rng.normal(0, 0.03, 3) * (1, 1, 0)
            V = [q - s, q + s, q + o * 0.45 + s * 0.8 + (0, 0, 0.62 * k), q + o + (0, 0, k), q + o * 0.45 - s * 0.8 + (0, 0, 0.62 * k)]
            c = K.to_lin(cols[rng.integers(len(cols))])
            self.put(V, [(0, 1, 2, 3, 4)], c * np.array([[0.62], [0.62], [1.0], [1.18], [1.0]]), K.unit(np.array([0, 0, 1.0]) + 0.5 * K.unit(o)), [0.5, 0.5, 0.1, 0, 0.1], np.array([0, 0, 0.4, 1, 0.4]) * sway)

    def done(self, name, coll):
        if not self.n:
            return None
        V, c = np.concatenate(self.V), np.concatenate(self.c)
        g = K.Geo().add(K.Piece(V, self.F), c, 0, True)
        ob = g.to_object(name, coll, [K.mat_plant()])
        me = ob.data
        for k, v in (("occ", self.occ), ("sway", self.sw)):
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.concatenate(v).astype(np.float32))
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", vi)
        me.normals_split_custom_set(np.concatenate(self.nr)[vi].tolist())
        return ob


LEAF = np.array([(0, 0, 0), (0.28, 0.36, 0.07), (0.70, 0.30, 0.05), (1.0, 0, -0.06), (0.70, -0.30, 0.05), (0.28, -0.36, 0.07)])
SLIM = np.array([(0, 0, 0), (0.35, 0.17, 0.04), (0.75, 0.13, 0.02), (1.0, 0, -0.06), (0.75, -0.13, 0.02), (0.35, -0.17, 0.04)])


def pal(rng, cols, n):
    """从色板抽 n 个颜色（线性），带轻微明暗抖动。"""
    c = np.array([K.to_lin(q) for q in cols])
    return c[rng.integers(0, len(c), n)] * rng.normal(1, 0.06, (n, 1))


GREENS = ["#6FA83A", "#63A037", "#7DB341", "#58933A", "#8ABB48"]


def helper(kind, name, coll, **kw):
    """不画出来的件：COL_ 碰撞盒、WALK_ 可站面、MARK_ 标记、CLEAR 一串不长草的圆。"""
    if kind == "MARK":
        ob = bpy.data.objects.new("MARK_" + name, None)
        ob.location, ob.rotation_euler = kw["p"], (0, 0, kw.get("yaw", 0.0))
        for k, v in kw.get("props", {}).items():
            ob[k] = v
    elif kind == "COL":
        s = np.array(kw["size"], float) / 2
        me = bpy.data.meshes.new(name)
        V = [(x, y, z) for z in (-s[2], s[2]) for x, y in ((-s[0], -s[1]), (s[0], -s[1]), (s[0], s[1]), (-s[0], s[1]))]
        me.from_pydata(V, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        ob = bpy.data.objects.new("COL_" + name, me)
        ob.location, ob.rotation_euler = kw["c"], (0, 0, kw.get("yaw", 0.0))
    elif kind == "CLEAR":                                                        # MARK_clear_*：半径 r 内不要长草、种花
        for i, (x, y, r) in enumerate(kw["pts"]):
            helper("MARK", "clear_%s%d" % (name, i), coll, p=(float(x), float(y), 0.0), props=dict(r=float(r)))
        return None
    else:
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in kw["V"]], [], kw["F"])
        ob = bpy.data.objects.new("WALK_" + name, me)
    coll.objects.link(ob)
    return ob


INDOOR = np.array([1.75, 1.32, 0.90])


def lathe_strip(rows):
    """几排等长的点 → 四边形条带（给 WALK_ 用）。"""
    n = len(rows[0])
    return [p for r in rows for p in r], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n - 1)]


# ============================================================================ 石作
WARM = ["#D3C19A", "#C9B48A", "#DACBA8", "#C2AA80", "#CFB993"]
CHALK = ["#EADFC4", "#E0D2B0", "#EDE5D0", "#D8CBAB", "#D6CFBC", "#E3D5B4", "#CFC4A8"]
COOL = ["#B8B5A8", "#ABA99F", "#C2BEAF", "#A3A39B", "#BAB5A3"]
DARK = ["#958C77", "#8E8C82", "#9C8E72"]


def stone_hex(rng, u, v, warm=0.55, dark=0.12):
    """相邻石头冷暖成片：低频噪声决定这一带偏暖还是偏冷，再随机挑。返回 sRGB 数组。"""
    t = warm + 0.55 * float(K.perlin(np.array([u * 0.55 + 7.3]), np.array([v * 0.8 + 1.7]), 11)[0]) + rng.normal(0, 0.16)
    p = DARK if rng.random() < dark else WARM if t > 0.5 else COOL
    return np.clip(K.srgb(p[rng.integers(len(p))]) * rng.normal(1, 0.035), 0, 1)


def orient(V, F, c=None):
    """凸体：把朝里的面翻过来。"""
    V = np.asarray(V, float)
    c = V.mean(0) if c is None else np.asarray(c)
    out = []
    for f in F:
        p = V[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        out.append(tuple(f) if np.dot(n, p.mean(0) - c) >= 0 else tuple(f[::-1]))
    return out


_BLOCK = {}


def block(rng, sx, sy, sz, bevel=0.022, jit=0.012, wear=0.8):
    """凿过的方石 / 木墩：六面平、棱边倒角、八角各偏一点。44 面。中心在原点。"""
    if not _BLOCK:
        idx = {}
        sg = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        for i, s in enumerate(sg):
            for ax in range(3):
                idx[s, ax] = i * 3 + ax
        F = []
        for ax in range(3):
            p, q = (ax + 1) % 3, (ax + 2) % 3
            for s in (-1, 1):
                f = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]
                    k[ax], k[p], k[q] = s, a, b
                    f.append(idx[tuple(k), ax])
                F.append((tuple(f), 0))
            for a in (-1, 1):
                for b in (-1, 1):
                    k0, k1 = [0, 0, 0], [0, 0, 0]
                    k0[ax], k1[ax] = -1, 1
                    k0[p] = k1[p] = a
                    k0[q] = k1[q] = b
                    F.append(((idx[tuple(k0), p], idx[tuple(k1), p], idx[tuple(k1), q], idx[tuple(k0), q]), 1))
        for s in sg:
            F.append(((idx[s, 0], idx[s, 1], idx[s, 2]), 1))
        _BLOCK["sg"], _BLOCK["F"] = sg, F
    h = np.array([sx, sy, sz]) / 2
    b = min(bevel, 0.3 * min(sx, sy, sz))
    V = []
    for s in _BLOCK["sg"]:
        c = np.array(s) * h + rng.normal(0, jit, 3) * np.minimum(1, h * 6)
        for ax in range(3):
            o = -np.array(s) * b * rng.uniform(0.7, 1.5)
            o[ax] = 0
            V.append(c + o)
    F = orient(V, [f for f, _ in _BLOCK["F"]], (0, 0, 0))
    return K.Piece(V, F, [wear * rng.uniform(0.4, 1.0) * w for _, w in _BLOCK["F"]]).box_uv(rng)


def clip(P, p, n):
    """多边形保留 (x−p)·n ≤ 0 的一侧。"""
    if len(P) < 3:
        return P
    d = (P - p) @ n
    if (d <= 0).all():
        return P
    out = []
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if d[i] <= 0:
            out.append(P[i])
        if d[i] * d[j] < 0:
            out.append(P[i] + d[i] / (d[i] - d[j]) * (P[j] - P[i]))
    return np.array(out) if len(out) > 2 else np.zeros((0, 2))


def rubble(rng, u0, u1, v0, v1, size=(0.52, 0.32), jit=0.08, big=0.10, holes=(), wrap=False, cut=None, skip=None, bed=2.1):
    """乱石墙的石块轮廓：先按参差的层排种子点，再求 Voronoi。大小错落、层理还在，不会像蜂窝。
    holes 门窗洞 (u0,u1,v0,v1)；wrap 首尾相接（圆塔）；cut(c) → [(点, 法线)] 额外裁边；skip(u,v) 为真则不要这块；
    bed 越大层理越平直，1 左右是卵石。
    返回 [逆时针多边形 (n,2)]。"""
    sx, sz = size
    pts, v = [], v0 - sz * rng.uniform(0.0, 0.4)
    while v < v1 + sz:
        h = sz * rng.choice([0.70, 0.88, 1.0, 1.12, 1.35]) * rng.uniform(0.92, 1.08)
        u = u0 - sx * rng.uniform(0, 1)
        while u < u1 + sx * (0 if wrap else 1):
            w = sx * rng.uniform(0.62, 1.5)
            pts.append((u + w / 2 + rng.normal(0, jit * sx * 0.3), v + h / 2 + rng.normal(0, jit * h)))
            u += w
        v += h
    P = np.array(pts)
    keep = np.ones(len(P), bool)
    for i in np.flatnonzero(rng.random(len(P)) < big):                     # 偶尔一块大石：吃掉紧挨着的邻居
        if keep[i]:
            d = np.hypot((P[:, 0] - P[i, 0]) / (sx * 0.95), (P[:, 1] - P[i, 1]) / (sz * 1.05))
            keep[(d < 1) & (d > 0)] = False
    P = P[keep]
    n0 = len(P)
    if wrap:
        L = u1 - u0
        P = P[(P[:, 0] >= u0) & (P[:, 0] < u1)]
        n0 = len(P)
        P = np.concatenate([P, P + (L, 0), P - (L, 0)])
    k = sx / sz * bed
    Q = P * (1, k)
    out = []
    for i in range(n0):
        d = Q - Q[i]
        near = np.argsort((d ** 2).sum(1))[1:23]
        r = 3.2 * sx
        c = Q[i] + np.array([(-r, -r), (r, -r), (r, r), (-r, r)])
        for j in near:
            c = clip(c, (Q[i] + Q[j]) / 2, d[j])
        c = c / (1, k)
        if not wrap:
            for p, m in (((u0, 0), (-1, 0)), ((u1, 0), (1, 0))):
                c = clip(c, np.array(p, float), np.array(m, float))
        for p, m in (((0, v0), (0, -1)), ((0, v1), (0, 1))):
            c = clip(c, np.array(p, float), np.array(m, float))
        if len(c) < 3:
            continue
        g = c.mean(0)
        if skip is not None and skip(*g):
            continue
        for a0, a1, b0, b1 in holes:                                          # 门窗：沿离得最近的那条边切齐
            if c[:, 0].max() <= a0 or c[:, 0].min() >= a1 or c[:, 1].max() <= b0 or c[:, 1].min() >= b1:
                continue
            opts = [((a0, 0), (1, 0), g[0] - a0), ((a1, 0), (-1, 0), a1 - g[0]), ((0, b0), (0, 1), g[1] - b0), ((0, b1), (0, -1), b1 - g[1])]
            p, m, _ = min(opts, key=lambda o: o[2])
            c = clip(c, np.array(p, float), np.array(m, float))
            if len(c) < 3:
                break
        if len(c) >= 3 and cut is not None:
            for p, m in cut(c.mean(0)):
                c = clip(c, np.asarray(p, float), np.asarray(m, float))
        if len(c) < 3:
            continue
        a = 0.5 * abs(np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]))
        ext = c.max(0) - c.min(0)
        if a > 0.10 * sx * sz and ext.min() > 0.22 * sz:
            out.append(c)
    return out


def flat(P, d):
    """墙面局部坐标：X 沿墙、−Y 朝外、Z 向上。"""
    return np.column_stack([P[:, 0], -np.broadcast_to(d, len(P)), P[:, 1]])


def ground(z=0.0):
    """地面铺石用的摆放函数：u、v = X、Y，d 向上。"""
    return lambda P, d: np.column_stack([P[:, 0], P[:, 1], z + np.broadcast_to(d, len(P))])


def facet(rng, poly, depth=0.06, bevel=0.028, sink=0.05, tilt=0.10, bulge=0.012, gap=0.014, place=flat, rounds=1, wear=0.75, lean=False, soft=0.17):
    """一块嵌在墙里的石头：只做看得见的面。轮廓收缝、削角，正面略歪，棱边留一圈磨损。
    lean：侧壁和削角并成一圈（大面积的墙用，省四成面）。"""
    c = poly.mean(0)
    d = poly - c
    L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    P = c + d * np.maximum(1 - gap * rng.uniform(0.7, 1.6) / L, 0.5)
    e = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1)                          # 并掉过短的边
    P = P[e > 0.10 * e.max()] if (e > 0.10 * e.max()).sum() >= 4 else P
    for _ in range(rounds if len(P) < 8 else 0):                                # 边多的本来就圆，不再加点
        N = np.roll(P, -1, 0)
        P = np.stack([P * (1 - soft) + N * soft, P * soft + N * (1 - soft)], 1).reshape(-1, 2)
    m, d = len(P), P - c
    L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    e = d / L
    P2 = c + d * np.maximum(1 - bevel * rng.uniform(0.7, 1.4) / L, 0.55)
    g = rng.normal(0, tilt, 2)
    h2 = np.clip(depth + (P2 - c) @ g + rng.normal(0, 0.05 * depth, m), 0.45 * depth, 1.45 * depth)
    h1 = np.maximum(h2 - bevel * 0.85, 0.12 * depth)
    t = rng.uniform(0, K.TAU) if rng.random() < 0.3 else rng.normal(0, 0.25)
    R, o = np.array([(cos(t), sin(t)), (-sin(t), cos(t))]), rng.uniform(0, 7, 2)
    if lean:
        i, j = np.arange(m), (np.arange(m) + 1) % m
        V = np.concatenate([place(P, np.full(m, 0.004)), place(P2, h2), place(c[None], np.array([depth + bulge]))])
        F = [(a, b, b + m, a + m) for a, b in zip(i, j)] + [(2 * m, a + m, b + m) for a, b in zip(i, j)]
        uv = np.concatenate([P + e * h2[:, None], P2, c[None]]) @ R + o
        return K.Piece(V, F, np.r_[wear * 0.8 * rng.uniform(0.35, 1.0, m), np.zeros(m)], uv[[q for f in F for q in f]])
    V = np.concatenate([place(P, np.full(m, -sink)), place(P, h1), place(P2, h2), place(c[None], np.array([depth + bulge]))])
    i, j = np.arange(m), (np.arange(m) + 1) % m
    F = [(a, b, b + m, a + m) for a, b in zip(i, j)] + [(a + m, b + m, b + 2 * m, a + 2 * m) for a, b in zip(i, j)] + [(3 * m, a + 2 * m, b + 2 * m) for a, b in zip(i, j)]
    uv = np.concatenate([P + e * (h2 + sink)[:, None], P + e * (h2 - h1)[:, None], P2, c[None]]) @ R + o
    w = np.r_[np.zeros(m), wear * rng.uniform(0.35, 1.0, m), np.zeros(m)]
    return K.Piece(V, F, w, uv[[q for f in F for q in f]])


def stones(A, rng, polys, place=flat, warm=0.55, dark=0.12, col=None, moss=None, **kw):
    """把一批轮廓砌上去。moss(u, v) → 0..1：越大越偏苔绿、越暗。"""
    for P in polys:
        c = P.mean(0)
        k = dict(kw)
        k["depth"] = kw.get("depth", 0.06) * rng.uniform(0.65, 1.35)
        f = facet(rng, P, place=place, **k)
        h = stone_hex(rng, c[0], c[1], warm, dark) if col is None else K.srgb(col[rng.integers(len(col))]) * rng.normal(1, 0.04)
        if moss is not None:
            q = moss(*c) * rng.uniform(0.5, 1.3)
            if q > 0.05:
                h = h * (1 - min(q, 0.8)) + K.srgb("#93A066") * min(q, 0.8)
        lean = kw.get("lean", False)
        n = (len(f.V) - 1) // (2 if lean else 3)
        A.add(f, np.clip(h, 0, 1), "stone", True, k=np.r_[np.full(n, 0.74), [] if lean else np.full(n, 0.90), np.ones(n), 1.02])
    return A


def panel(A, rng, u0, u1, v0, v1, col, mat="plaster", holes=(), step=0.28, d=0.0, top=None, wob=0.006, shade=None, extra=(), flip=False, place=flat):
    """带洞的墙面底。逐顶点上色（shade(u,v) → 倍率 (n,3)），顶点够密，遮蔽和水渍才烘得上去。top(u)：山墙斜边。"""
    def cuts(a, b, more):
        n = max(1, int(round((b - a) / step)))
        c = np.r_[np.linspace(a, b, n + 1), [m for m in more if a < m < b]]
        c = np.unique(np.round(c, 5))
        fixed = set(np.round([a, b, *more], 5))
        out = [c[0]]
        for q in c[1:]:
            if q - out[-1] < 0.35 * step and q not in fixed:
                continue
            if q - out[-1] < 0.35 * step and out[-1] not in fixed:
                out[-1] = q
                continue
            out.append(q)
        return np.array(out)
    U = cuts(u0, u1, [h[i] for h in holes for i in (0, 1)] + list(extra))
    W = cuts(v0, v1, [h[i] for h in holes for i in (2, 3)])
    uu, vv = np.meshgrid(U, W)
    if top is not None:
        vv = np.minimum(vv, top(uu))
    P = np.column_stack([uu.ravel(), vv.ravel()])
    dd = d + wob * K.perlin(P[:, 0] * 1.3 + 3, P[:, 1] * 1.3 + rng.uniform(0, 9), 5) * 2
    V = place(P, dd)
    F, q = [], len(U)
    for j in range(len(W) - 1):
        for i in range(q - 1):
            um, vm = (U[i] + U[i + 1]) / 2, (W[j] + W[j + 1]) / 2
            if any(h[0] < um < h[1] and h[2] < vm < h[3] for h in holes) or (top is not None and W[j] >= max(top(U[i]), top(U[i + 1])) - 1e-4):
                continue
            f = (j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i)
            F.append(f[::-1] if flip else f)
    o = rng.uniform(0, 9, 2)
    A.add(K.Piece(V, F, None, (P + o)[[k for f in F for k in f]]), col, mat, True, k=None if shade is None else shade(P[:, 0], P[:, 1]))


def quoins(A, rng, x, y, z0, z1, sx, sy, big=0.56, small=0.32, h=0.31, out=0.045, **kw):
    """墙角石：长短交替咬合。(x, y) 墙角，(sx, sy) 指向屋内的符号。"""
    z, i = z0, int(rng.integers(2))
    while z < z1 - 0.1:
        k = min(h * rng.uniform(0.82, 1.2), z1 - z)
        if z1 - z - k < 0.14:
            k = z1 - z
        a, b = (big, small) if i % 2 else (small, big)
        a, b = a * rng.uniform(0.85, 1.12), b * rng.uniform(0.85, 1.12)
        o = out * rng.uniform(0.6, 1.3)
        p = block(rng, a + o, b + o, k - 0.022, bevel=0.03, jit=0.012).move(x + sx * (a - o) / 2, y + sy * (b - o) / 2, z + k / 2)
        A.add(p, stone_hex(rng, x + z, z, **kw), "stone")
        z += k
        i += 1


def blockrow(A, rng, p0, p1, w, h, size=0.6, col=None, bevel=0.03, **kw):
    """沿一条线摆一排方石（压顶、台阶沿、护栏）。p0→p1 为底面中线，w 宽 h 高。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = K.frame(p1 - p0)
    n = max(1, int(round(L / size)))
    e = np.r_[0, np.sort(np.clip(np.arange(1, n) / n + rng.normal(0, 0.16 / n, n - 1), 0.02, 0.98)), 1] * L
    for a, b in zip(e[:-1], e[1:]):
        q = block(rng, b - a - 0.014, w * rng.uniform(0.94, 1.05), h * rng.uniform(0.92, 1.07), bevel).turn(0, 0, rng.normal(0, 0.015)).move((a + b) / 2, 0, h / 2)
        c = stone_hex(rng, *(p0 + (p1 - p0) * a / L)[:2], **kw) if col is None else col[rng.integers(len(col))]
        A.add(K.Piece(q.V @ R.T + p0, q.F, q.wear, q.uv), c, "stone")


# ============================================================================ 木作
OAK, OLD, PALE, WET = ["#8F6A4A", "#825F44", "#997552"], ["#8E7A64", "#9A866E", "#836F5A"], ["#B08A60", "#A57F57", "#BB976C"], ["#7C6A52", "#70604A", "#87765C"]


def beam(A, rng, p0, p1, w, t, cols=OAK, up=(0, 0, 1), lite=False, **kw):
    """从 p0 到 p1 的一根木料，宽 w（横向）厚 t（朝 up）。lite：不倒角的六面条，给细件和看不清的地方用。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    if lite or max(w, t) < 0.07 and not kw:                                              # 细条看不出倒角，只留六个面
        y, z, o = w / 2, t / 2, rng.uniform(0, 7, 2)
        V = [(x, a, b) for x in (0, L) for a, b in ((-y, -z), (y, -z), (y, z), (-y, z))]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]
        uv = [(V[k][0], (V[k][1] if f[0] % 2 == 0 else V[k][2]) + 0.1 * i) for i, f in enumerate(F[:4]) for k in f] + [(V[k][1], V[k][2]) for f in F[4:] for k in f]
        q = K.Piece(V, F, None, np.array(uv) + o)
    else:
        q = K.plank(rng, L, w, t, **{"segs": 1, "warp": 0.003, **kw})
    q.turn(K.frame(p1 - p0, up)).move(*p0)
    A.add(q, K.srgb(cols[rng.integers(len(cols))]) * rng.normal(1, 0.035), "wood")


def boards(A, rng, u0, u1, v0, v1, d, cols, w=0.17, t=0.03, vertical=True, top=None):
    """一面木板墙 / 门板：竖拼或横拼，缝宽窄不一。"""
    a, b = (u0, u1) if vertical else (v0, v1)
    n = max(1, int(round((b - a) / w)))
    e = np.linspace(a, b, n + 1)
    for i in range(n):
        m, wd = (e[i] + e[i + 1]) / 2, (e[i + 1] - e[i]) - 0.010
        if vertical:
            z1 = v1 if top is None else top(m)
            beam(A, rng, (m, -d, v0 + rng.uniform(-0.01, 0.01)), (m, -d + rng.normal(0, 0.003), z1), wd, t, cols, up=(0, -1, 0))
        else:
            beam(A, rng, (u0, -d, m), (u1, -d + rng.normal(0, 0.003), m), wd, t, cols, up=(0, -1, 0))


def shutter(A, rng, x, z, w, h, side, cols, ang, off=0.035):
    """百叶窗扇：竖板 + 两道横档 + 斜撑。side −1 左扇 / 1 右扇，ang 从贴墙往外翘的角度。"""
    with A.at((x, -off, z), yaw=side * ang * -1):
        s = side
        n = 3
        for i in range(n):
            u = s * (w * (i + 0.5) / n)
            beam(A, rng, (u, -0.02, rng.uniform(-0.008, 0.008)), (u, -0.02, h + rng.uniform(-0.008, 0.008)), w / n - 0.008, 0.028, cols, up=(0, -1, 0))
        for v in (0.16 * h, 0.84 * h):
            beam(A, rng, (s * 0.02, -0.048, v), (s * (w - 0.02), -0.048, v), 0.075, 0.024, cols, up=(0, -1, 0))
        beam(A, rng, (s * 0.04, -0.046, 0.21 * h), (s * (w - 0.04), -0.046, 0.79 * h), 0.06, 0.02, cols, up=(0, -1, 0))


TEAL = ["#4E9490", "#478A88", "#5A9F98"]


def window(A, rng, coll, tag, u, v, w, h, shut=TEAL, lintel="stone", sill=True, frame=PALE, deep=0.2, curtain="#F2E9D6", cross=(1, 1), wall="#DCCBA6", plants=None, box=None, ang=None, off=0.035):
    """墙洞里的一扇窗，坐标为当前墙面局部系；(u, v) 是洞口底边中点。返回洞口范围。"""
    with A.at((u, 0, v)):
        x = w / 2
        rev = [((-x, 0), (-x, h)), ((-x, h), (x, h)), ((x, h), (x, 0)), ((x, 0), (-x, 0))]         # 四个洞壁
        for i, ((a, b), (c, d)) in enumerate(rev):
            V = [(a, -0.01, b), (c, -0.01, d), (c, deep + 0.02, d), (a, deep + 0.02, b)]
            A.add(K.Piece(V, [(3, 2, 1, 0)], None, np.array([(0, deep), (w, deep), (w, 0), (0, 0)])), wall, "plaster", k=np.full(4, 0.82 if i < 3 else 1.0))
        A.add(K.Piece([(-x, deep, 0), (x, deep, 0), (x, deep, h), (-x, deep, h)], [(0, 1, 2, 3)], None, np.array([(0, 0), (w, 0), (w, h), (0, h)]) + rng.uniform(0, 3, 2)), "#5E929A", "glass")
        if curtain:
            for s in (-1, 1):                                                   # 两片半拉的帘子，贴在玻璃前面
                z = np.linspace(h * 0.96, h * 0.06, 4)
                pinch = np.array([0.34, 0.30, 0.20, 0.30]) * w
                V = [(s * (x - 0.02), deep - 0.012, q) for q in z] + [(s * (x - p), deep - 0.012 - 0.01 * (k % 2), q) for k, (p, q) in enumerate(zip(pinch, z))]
                F = [(i, i + 1, 5 + i, 4 + i) if s > 0 else (4 + i, 5 + i, i + 1, i) for i in range(3)]
                A.add(K.Piece(V, F, None, np.array([(V[k][0], V[k][2]) for f in F for k in f])), curtain, "lamp", k=np.r_[np.full(4, 0.9), np.full(4, 1.0)])
        f = 0.065
        y = deep - 0.045
        for a, b, c, d in ((-x, f / 2, x, f / 2), (-x, h - f / 2, x, h - f / 2), (-x + f / 2, 0, -x + f / 2, h), (x - f / 2, 0, x - f / 2, h)):
            beam(A, rng, (a, y, b), (c, y, d), f, 0.07, frame, up=(0, -1, 0))
        for i in range(cross[0]):
            q = -x + w * (i + 1) / (cross[0] + 1)
            beam(A, rng, (q, y, f), (q, y, h - f), 0.045, 0.045, frame, up=(0, -1, 0))
        for i in range(cross[1]):
            q = h * (i + 1) / (cross[1] + 1) + (0.10 * h if cross[1] == 1 else 0)
            beam(A, rng, (-x + f, y, q), (x - f, y, q), 0.036, 0.040, frame, up=(0, -1, 0))
        if sill:
            A.add(block(rng, w + 0.26, 0.24, 0.09, 0.02).move(0, -0.03, -0.045), "#CDBE9C", "stone")
        if lintel == "stone":
            n = max(3, int(round((w + 0.3) / 0.24)) | 1)
            for i in range(n):                                                  # 平拱：楔形石向圆心收
                t = (i - (n - 1) / 2) / n
                b = block(rng, (w + 0.34) / n - 0.012, 0.16, 0.26 + (0.05 if i == n // 2 else 0), 0.02, 0.006)
                b.V[:, 0] *= 1 + 0.30 * b.V[:, 2] / 0.13 * 0.5
                A.add(b.turn(0, t * 0.55, 0).move(t * (w + 0.34), 0.01 - off, h + 0.13 - 0.10 * t * t + 0.02), stone_hex(rng, u + t, v, 0.62), "stone")
        elif lintel:
            beam(A, rng, (-x - 0.20, 0.035 - off, h + 0.08), (x + 0.20, 0.035 - off, h + 0.085), 0.17, 0.17, OAK, bevel=0.018, chip=0.03, up=(0, -1, 0))
        if shut:
            for s in (-1, 1):
                shutter(A, rng, s * (x + 0.015), 0.0, w / 2, h, s, shut, rng.uniform(0.10, 0.32) if ang is None else ang, off)
        if box is not None and plants is not None:                              # 窗台花箱
            boards(A, rng, -x * 0.92, x * 0.92, -0.02, 0.17, 0.30, OAK, w=0.2, vertical=False)
            for s in (-1, 1):
                beam(A, rng, (s * x * 0.92, -0.30, 0.075), (s * x * 0.92, -0.10, 0.075), 0.03, 0.17, OAK)
            posy(plants, rng, A, [(q, -0.20, 0.17) for q in np.linspace(-x * 0.78, x * 0.78, max(3, int(w / 0.18)))], 0.13, box)
        helper("MARK", "window_" + tag, coll, p=A.world([0, 0.0, h / 2]), yaw=_yaw(A), props=dict(w=float(w), h=float(h)))
    return (u - w / 2, u + w / 2, v, v + h)


def _yaw(A):
    R = A.stack[-1][0]
    return math.atan2(R[1, 0], R[0, 0])


def posy(PL, rng, A, pts, r, cols, leaves=16, blooms=7, lift=1.0):
    """花箱、花盆里的一丛：叶团 + 花头。"""
    for p in pts:
        c = A.world(p)
        d = K.unit(rng.normal(0, 1, (leaves, 3)) * (1, 1, 0.8) + (0, 0, 0.55))
        P = c + d * r * rng.uniform(0.35, 1.0, (leaves, 1)) + (0, 0, 0.35 * r * lift)
        PL.leaves(rng, P, d, 0.105, pal(rng, GREENS, leaves), occ=np.clip(0.55 - d[:, 2] * 0.5, 0, 0.6), sway=0.012, droop=0.35)
        for _ in range(blooms):
            q = K.unit(rng.normal(0, 1, 3) * (1, 1, 0.6) + (0, 0, 0.85))
            PL.bloom(rng, c + q * r * rng.uniform(0.95, 1.25) + (0, 0, 0.4 * r * lift), q, rng.uniform(0.040, 0.058), cols[rng.integers(len(cols))], sway=0.018)


def pot(A, PL, rng, p, r=0.17, h=0.30, col="#C06B48", flowers=("#D9483B", "#E4674F"), tall=1.0):
    A.add(K.lathe([(r * 0.62, 0), (r * 0.80, h * 0.45), (r * 0.94, h * 0.80), (r * 1.08, h * 0.82), (r * 1.08, h), (r * 0.90, h), (r * 0.86, h * 0.86), (0.01, h * 0.86)], 12).move(*p), K.srgb(col) * rng.normal(1, 0.05), "tile", True)
    posy(PL, rng, A, [(p[0], p[1], p[2] + h * 0.9)], r * 1.35, flowers, leaves=34, blooms=12, lift=tall)


def door(rng, coll, name, p, yaw, w, h, cols, turn=1.9, arch=False, glass=False, hinge=-1):
    """门扇单独成物体，原点在合页下端。hinge −1 合页在左。"""
    D = Asm()
    s = -hinge
    n = max(3, int(round(w / 0.17)))
    top = (lambda u: h - (0.16 * (2 * u / w - 1) ** 2 if arch else 0))
    for i in range(n):
        u = w * (i + 0.5) / n
        beam(D, rng, (s * u, 0, 0.015), (s * u, 0, top(u)), w / n - 0.008, 0.045, cols, up=(0, -1, 0))
    for v in (0.20 * h, 0.78 * h):
        beam(D, rng, (s * 0.03, -0.035, v), (s * (w - 0.05), -0.035, v), 0.12, 0.03, cols, up=(0, -1, 0))
        D.add(block(rng, w * 0.62, 0.012, 0.035, 0.005, 0.001).move(s * w * 0.32, -0.055, v), "#4A4640", "iron")
    if glass:
        D.add(K.Piece([(s * w / 2 + a, -0.040, b * h) for a, b in ((-0.15, 0.52), (0.15, 0.52), (0.15, 0.70), (-0.15, 0.70))], [(0, 1, 2, 3)], None, np.array([(0, 0), (.3, 0), (.3, .3), (0, .3)])), "#5E929A", "glass")
        for a, b, c, d in ((-0.17, 0.515, 0.17, 0.515), (-0.17, 0.705, 0.17, 0.705), (-0.16, 0.51, -0.16, 0.71), (0.16, 0.51, 0.16, 0.71), (0, 0.51, 0, 0.71)):
            beam(D, rng, (s * w / 2 + a, -0.046, b * h), (s * w / 2 + c, -0.046, d * h), 0.035, 0.03, cols, up=(0, -1, 0))
    D.add(K.tube([(s * (w - 0.10), -0.03, 0.47 * h), (s * (w - 0.10), -0.085, 0.48 * h), (s * (w - 0.10), -0.085, 0.535 * h), (s * (w - 0.10), -0.03, 0.545 * h)], 0.012, 5), "#6B5A3C", "iron", True)
    ob = D.done("DOOR_" + name, coll)
    ob.location, ob.rotation_euler = p, (0, 0, yaw)
    ob["open"] = float(turn * s)
    bpy.context.view_layer.update()
    return ob


def lantern(A, rng, coll, tag, p, s=1.0, hang=True):
    """挂灯 / 座灯：四根细木条、纸面、小坡顶。纸面 glow。"""
    with A.at(p):
        w, h = 0.105 * s, 0.24 * s
        z = -h - 0.10 * s if hang else 0.04 * s
        V = [(a * w * 0.86, b * w * 0.86, z + c) for c in (0, h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        A.add(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(rng), "#FFF1CF", "lamp")
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            beam(A, rng, (a * w, b * w, z - 0.02), (a * w, b * w, z + h + 0.02), 0.022 * s, 0.022 * s, OAK)
        A.add(block(rng, 2.5 * w, 2.5 * w, 0.035 * s, 0.008, 0.002).move(0, 0, z - 0.02), "#6E4F38", "wood")
        r = 2.0 * w
        V = [(-r, -r, z + h + 0.01), (r, -r, z + h + 0.01), (r, r, z + h + 0.01), (-r, r, z + h + 0.01), (0, 0, z + h + 0.13 * s)]
        A.add(K.Piece(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]).box_uv(rng), "#5B4A3E", "wood")
        if hang:
            A.add(K.tube([(0, 0, z + h + 0.10 * s), (0, 0, 0)], 0.008, 4, caps=False), "#4A4640", "iron")
        helper("MARK", "lantern_" + tag, coll, p=A.world([0, 0, z + h / 2]), yaw=_yaw(A), props=dict(r=5.0))


# ============================================================================ 屋面
class Slope:
    """一面坡：f(u, q) → 点。u 沿檐口，q 从檐口往里的水平距离；half(q) 为该高度的半宽。"""

    def __init__(self, f, half, qmax):
        self.f, self.half, self.qmax = f, half, qmax
        q = np.linspace(0, qmax, 65)
        P = np.array([f(0.0, v) for v in q])
        self.q, self.arc = q, np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

    def q_at(self, s):
        return float(np.interp(s, self.arc, self.q))

    def frame(self, u, q):
        e = 0.03
        a = K.unit(self.f(u + e, q) - self.f(u - e, q))
        q0, q1 = max(q - e, 0), min(q + e, self.qmax)
        b = self.f(u, q1) - self.f(u, q0)
        n = K.unit(np.cross(a, b))
        return np.stack([a, np.cross(n, a), n], 1)


def shell(A, rng, s, d0=0.0, d1=-0.07, under=("wood", "#6F5A45"), over=("wood", "#5B4A3E"), nu=10, nq=6):
    """瓦片底下的望板：上面给瓦缝兜底，下面是看得见的檐底。"""
    for d, (mat, col), flip in ((d0, over, False), (d1, under, True)):
        def fn(a, b):
            out = []
            for x, y in zip(a, b):
                q = y * s.qmax
                h = s.half(q)
                u = (2 * x - 1) * h
                out.append(s.f(u, q) + s.frame(u, q)[:, 2] * d)
            return np.array(out)
        A.add(K.sheet(fn, nu, nq, 2 * s.half(0), s.arc[-1], flip=flip), col, mat, True)


def tejas(A, rng, s, cols, old, pitch=0.235, expo=0.33, L=0.43, lichen=0.25):
    """筒瓦：仰瓦作槽、俯瓦作拱，逐片错位。旧瓦成片出现，不是均匀撒点。"""
    n = max(1, int(round(s.arc[-1] / expo)))
    ex = s.arc[-1] / n
    a = np.linspace(0.05, 0.95, 5) * pi
    b = np.linspace(-1, 1, 3)
    seed = rng.uniform(0, 50)
    for j in range(n):
        q = s.q_at(j * ex)
        h = s.half(q) - 0.05
        m = int(round(2 * h / pitch))
        for i in range(m + 1):
            for pan in (True, False):
                u = -h + 2 * h * (i + (0.5 if pan else 0.0)) / m
                if pan and i == m:
                    continue
                R, p = s.frame(u, q), s.f(u, q)
                l = L * rng.uniform(0.96, 1.04)
                if pan:
                    w0, w1, th = 0.108, 0.098, 0.014
                    z = lambda t: 0.004 + 0.050 * t * t
                    f0 = np.column_stack([b * w0, np.zeros(3), z(b) + 0.028])
                    f1 = np.column_stack([b * w1, np.full(3, l), z(b) - 0.004])
                    V = np.concatenate([f0, f1, f0 - (0, 0, th)])
                    F = [(k, k + 1, k + 4, k + 3) for k in range(2)] + [(6 + k, 7 + k, k + 1, k) for k in range(2)]
                    uv = np.concatenate([f0[:, :2], f1[:, :2], f0[:, :2] - (0, 0.02)])
                else:
                    r0, r1, th = 0.094 * rng.uniform(0.96, 1.05), 0.078, 0.018
                    lift = rng.uniform(0.026, 0.040)
                    f0 = np.column_stack([-r0 * np.cos(a), np.full(5, -0.012), 0.82 * r0 * np.sin(a) + lift])
                    f1 = np.column_stack([-r1 * np.cos(a), np.full(5, l), 0.82 * r1 * np.sin(a) + 0.004])
                    g0 = np.column_stack([-(r0 - th) * np.cos(a), np.full(5, -0.008), 0.82 * (r0 - th) * np.sin(a) + lift - 0.002])
                    V = np.concatenate([f0, f1, g0])
                    F = [(k, k + 1, k + 6, k + 5) for k in range(4)] + [(10 + k, 11 + k, k + 1, k) for k in range(4)]
                    arc = np.linspace(0, 0.29, 5)
                    uv = np.concatenate([np.column_stack([arc, np.zeros(5)]), np.column_stack([arc, np.full(5, l)]), np.column_stack([arc, np.full(5, -0.02)])])
                t = rng.normal(0, 0.022)
                V = V @ np.array([(cos(t), sin(t), 0), (-sin(t), cos(t), 0), (0, 0, 1)])
                k = float(K.perlin(np.array([u * 0.7 + seed]), np.array([j * ex * 0.9 + seed * 0.3]), 21)[0])
                aged = rng.random() < np.clip(0.07 + 1.1 * (k - 0.12), 0.02, 0.8)
                c = K.srgb((old if aged else cols)[rng.integers(len(old if aged else cols))]) * rng.normal(1, 0.045)
                g = np.clip(lichen * (1 - j / 3.0) + 0.5 * (0.05 - k), 0, 0.42) * rng.random()             # 檐口几排生苔
                c = c * (1 - g) + K.srgb("#A99A5E") * g
                if pan:
                    c = c * 0.88
                nn = len(V)
                w3 = nn // 3
                sh = np.repeat([1.0, 0.84, 0.72], w3)
                wr = np.repeat([0.0, 0.0 if pan else 0.35], w3 - 1)
                A.add(K.Piece(V @ R.T + p, F, wr, (uv + rng.uniform(0, 5, 2))[[x for f in F for x in f]]), np.clip(c, 0, 1), "tile", True, k=sh)


def ridge_tiles(A, rng, pts, cols, r=0.135, L=0.40, mortar="#D9CBAA"):
    """脊瓦：一片压一片的大弧瓦，底下露一条灰浆。pts 为折线（脊线或戗脊线）。"""
    P = np.asarray(pts, float)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = max(1, int(round(arc[-1] / L)))
    at = lambda s: np.array([np.interp(s, arc, P[:, k]) for k in range(3)])
    a = np.linspace(0.02, 0.98, 7) * pi
    for i in range(n):
        p0, p1 = at(arc[-1] * i / n), at(arc[-1] * (i + 1) / n)
        R = K.frame(p1 - p0)
        l = np.linalg.norm(p1 - p0) + 0.06
        r0, r1 = r * rng.uniform(0.98, 1.05), r * 0.90
        ring = lambda x, q, z: np.column_stack([np.full(7, x), -q * np.cos(a), q * 0.86 * np.sin(a) + z])
        V = np.concatenate([ring(-0.02, r0, 0.022), ring(l, r1, 0.0), ring(-0.016, r0 - 0.022, 0.018)])
        F = [(k, k + 7, k + 8, k + 1) for k in range(6)] + [(k + 1, k + 15, k + 14, k) for k in range(6)]
        t = np.linspace(0, 0.42, 7)
        uv = np.concatenate([np.column_stack([t, np.full(7, x)]) for x in (0, l, -0.02)]) + rng.uniform(0, 5, 2)
        A.add(K.Piece(V @ R.T + p0, F, np.r_[np.zeros(6), np.full(6, 0.4)], uv[[x for f in F for x in f]]), K.srgb(cols[rng.integers(len(cols))]) * rng.normal(1, 0.05), "tile" if mortar else "slate", True)
        A.add(block(rng, l, r * 1.96, 0.09, 0.02, 0.012).turn(R).move(*((p0 + p1) / 2 - (0, 0, 0.012))), mortar or "#6E777C", "plaster" if mortar else "slate")


def slates(A, rng, s, cols, mossy="#8A9361", w=(0.27, 0.48), expo=0.285, L=0.44, th=0.026, mat="slate", moss=0.35, chip=0.05, gap=lambda u, q: False):
    """石板瓦 / 木瓦：每片宽窄不一、下缘缺角、微微翘起。檐口与阴湿处发绿。gap(u, q)：老虎窗之类要空出来的地方。"""
    n = max(1, int(round(s.arc[-1] / expo)))
    ex = s.arc[-1] / n
    seed = rng.uniform(0, 50)
    for j in range(n):
        q = s.q_at(j * ex)
        h, h2 = s.half(q), s.half(s.q_at(min(j * ex + L, s.arc[-1])))
        u = -h - rng.uniform(0, 0.1)
        while u < h:
            wd = min(rng.uniform(*w), h - u + 0.06)
            um = u + wd / 2
            u += wd
            if wd < 0.09 or gap(um, q):
                continue
            l = min(L * rng.uniform(0.95, 1.05), s.arc[-1] - j * ex + 0.03)
            x, t0 = wd / 2 - 0.006, th * rng.uniform(0.8, 1.35)
            c0, c1 = rng.uniform(0.15, 1.0, 2) * chip
            shrink = max(0.0, (h - h2) * 0.5) if abs(um) > h - 0.45 else 0.0                       # 靠戗脊的瓦上端收窄，不戳出脊线
            sl, sr = (shrink, 0) if um < 0 else (0, shrink)
            y0 = rng.uniform(-0.018, 0.018)
            top = np.array([(-x + sl, l, 0.004), (-x, y0 + c0, t0 * 1.7), (-x + c0, y0, t0 * 1.75), (x - c1, y0 + rng.normal(0, 0.006), t0 * 1.75), (x, y0 + c1, t0 * 1.7), (x - sr, l, 0.004)])
            V = np.concatenate([top, top - (0, 0, t0)])
            F = [tuple(range(6))] + [(k + 6, k + 7, k + 1, k) for k in (1, 2, 3)]                       # 两侧长边被邻瓦挡住，不做
            R, p = s.frame(um, q), s.f(um, q)
            a = rng.normal(0, 0.014)
            V = V @ np.array([(cos(a), sin(a), 0), (-sin(a), cos(a), 0), (0, 0, 1)]) + (0, 0, rng.uniform(0, 0.008))
            k = float(K.perlin(np.array([um * 0.6 + seed]), np.array([j * ex * 0.8 + 3]), 23)[0])
            c = K.srgb(cols[rng.integers(len(cols))]) * rng.normal(1, 0.05)
            g = np.clip(moss * (1.0 - j / (0.45 * n)) + 0.9 * (k - 0.05), 0, 0.75) * rng.uniform(0.2, 1.0) * (moss > 0)
            c = c * (1 - g) + K.srgb(mossy) * g
            uv = np.concatenate([top[:, :2], top[:, :2] * (1.1, 1)]) + rng.uniform(0, 5, 2)
            A.add(K.Piece(V @ R.T + p, F, np.r_[0, np.full(3, 0.35)], uv[[z for f in F for z in f]][:, ::-1] if mat == "wood" else uv[[z for f in F for z in f]]), np.clip(c, 0, 1), mat, k=np.r_[0.82, 1, 1.03, 1.03, 1, 0.82, np.full(6, 0.72)])


def gable(xm, hx, yc, b, zc, tan, sag=0.07, cast=0.05):
    """双坡顶的两面坡。xm 中点、hx 半长（含山墙出挑）、yc 脊线 y、b 脊到檐口的水平距离、zc 檐口高。脊线中段微微塌下去。"""
    H = b * tan

    def z(u, q):
        t = q / b
        return zc + H * (t - cast * math.sin(pi * t)) - sag * (1 - (u / hx) ** 2) * t
    fr = Slope(lambda u, q: np.array([xm + u, yc - b + q, z(u, q)]), lambda q: hx, b)
    bk = Slope(lambda u, q: np.array([xm - u, yc + b - q, z(u, q)]), lambda q: hx, b)
    return fr, bk, H


def rafters(A, rng, s, n, w=0.075, t=0.10, L=0.62, off=-0.12, cols=OLD, inset=0.14):
    """檐下露头的椽子。"""
    for i in range(n):
        u = (s.half(0) - inset) * (2 * i / (n - 1) - 1)
        q = s.q_at(0.03)
        R = s.frame(u, q)
        p = s.f(u, q) + R[:, 2] * off
        beam(A, rng, p, p + R[:, 1] * L, w, t, cols, up=R[:, 2], lite=True)


def terrain(b, r=16.0):
    """落点处的地面函数（局部坐标，z 相对落地高度）和一张只用来算遮蔽的地面网格。"""
    c, s = cos(b["yaw"]), sin(b["yaw"])
    z0 = b.get("z", b.get("water"))

    def gl(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        return SITE.h(b["x"] + x * c - y * s, b["y"] + x * s + y * c) - z0
    n = 41
    X_, Y_ = np.meshgrid(np.linspace(-r, r, n), np.linspace(-r, r, n))
    me = bpy.data.meshes.new("TMP_Ground")
    me.from_pydata(np.column_stack([X_.ravel(), Y_.ravel(), gl(X_.ravel(), Y_.ravel())]).tolist(), [], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)])
    ob = bpy.data.objects.new("TMP_Ground", me)
    bpy.context.scene.collection.objects.link(ob)
    return gl, ob


def spot(name):
    s = SITE.site()
    return s["bridge"] if name == "bridge" else next(b for b in s["buildings"] if b["pack"] == name)


def climb(PL, rng, A, dens, box, n, cols, size=0.13, thick=0.22, bloom=None, nb=0, r=0.05, layers=2):
    """爬墙的藤：dens(u, v) → 0..1 决定哪儿有叶，厚度也跟着它走，边缘薄、中间鼓。坐标为当前墙面局部系。"""
    u, v = rng.uniform(box[0], box[1], n * 6), rng.uniform(box[2], box[3], n * 6)
    k = np.array([dens(a, b) for a, b in zip(u, v)])
    lump = 0.5 + 0.5 * K.perlin(u * 2.2 + 3, v * 2.2 + 8, 31) * 1.6                       # 一团一团的起伏
    keep = np.flatnonzero(rng.random(len(k)) < k * np.clip(0.35 + lump, 0, 1))[:n]
    u, v, k, lump = u[keep], v[keep], k[keep], lump[keep]
    d = 0.03 + thick * np.clip(k, 0, 1) ** 0.6 * np.clip(0.3 + 0.9 * lump, 0.1, 1.2) * rng.uniform(0.35, 1.0, len(k)) ** 0.5
    e = 0.12
    bump = lambda a, b: K.perlin(a * 2.2 + 3, b * 2.2 + 8, 31)
    gu, gv = (bump(u + e, v) - bump(u - e, v)) / (2 * e), (bump(u, v + e) - bump(u, v - e)) / (2 * e)
    N = K.unit(np.column_stack([-gu * 0.55, -np.ones(len(u)), -gv * 0.55 + 0.35]))
    P = np.column_stack([u, -d, v])
    R, t = A.stack[-1]
    deep = np.clip(1.15 - d / (thick * np.clip(0.3 + 0.9 * lump, 0.1, 1.2) + 0.03), 0, 1)
    lit = np.clip(0.5 - 0.35 * gv, 0, 1)                                              # 每团的上半边亮、下半边暗
    c = pal(rng, cols, len(u)) * (1 - 0.40 * deep[:, None]) * (0.78 + 0.20 * np.clip(lump, 0, 1) + 0.34 * lit)[:, None]
    PL.leaves(rng, P @ R.T + t, N @ R.T, size, c, occ=0.55 * deep, sway=0.012 + 0.10 * d, droop=0.75, spread=0.42)
    if nb:
        s = rng.choice(len(u), min(nb * 3, len(u)), replace=False, p=np.clip(lump, 0.02, 1) / np.clip(lump, 0.02, 1).sum())
        for i in s[:nb]:
            q = np.array([u[i], -d[i] - 0.05, v[i]])
            PL.bloom(rng, q @ R.T + t, N[i] @ R.T, r * rng.uniform(0.8, 1.2), bloom[rng.integers(len(bloom))], heart="#F2D9A0", layers=layers, sway=0.02)


def skirt(PL, rng, gl, pts, h=0.26, flowers=(), n=4, p_flower=0.25, lift=0.0):
    """墙脚的草：沿一串点种，遮住石基入土的硬线。"""
    for x, y in pts:
        p = np.array([x, y, float(gl(x, y)) - 0.03 + lift])
        PL.tuft(rng, p, h * rng.uniform(0.7, 1.3), n, ["#6BAC27", "#5F9E2A", "#7DB838", "#4E8A30"])
        if flowers and rng.random() < p_flower:
            q = p + (rng.normal(0, 0.05), rng.normal(0, 0.05), h * rng.uniform(0.8, 1.2))
            PL.bloom(rng, q, (0, -0.4, 1), rng.uniform(0.035, 0.055), flowers[rng.integers(len(flowers))], sway=0.05)


def along(rng, p0, p1, step, off=0.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    n = max(1, int(L / step))
    m = np.array([(p1 - p0)[1], -(p1 - p0)[0]]) / L
    return [p0 + (p1 - p0) * (i + rng.random()) / n + m * (off + rng.uniform(0, 0.10)) for i in range(n)]


def walk_slope(coll, name, s, d=0.10, nq=5):
    q = np.linspace(0, s.qmax, nq)
    rows = [[s.f(k * s.half(v), v) + s.frame(k * s.half(v), v)[:, 2] * d for k in (-1, 0, 1)] for v in q]
    V, F = lathe_strip(rows)
    helper("WALK", name, coll, V=V, F=F)


def walls_col(coll, tag, x0, x1, y0, y1, z0, z1, t=0.3, gaps=()):
    """四面墙的碰撞盒；gaps = [(边 'f/b/l/r', 起, 止, 洞高[, 楼上洞底, 楼上洞顶])] 门洞处断开，其余仍挡。"""
    for side in "fblr":
        lo, hi = (x0, x1) if side in "fb" else (y0, y1)
        c = {"f": y0 + t / 2, "b": y1 - t / 2, "l": x0 + t / 2, "r": x1 - t / 2}[side]
        seg, at = [], lo
        for _, a, b, h, *up in sorted(g for g in gaps if g[0] == side):
            seg += [(at, a, z0, z1)] + ([(a, b, h, up[0]), (a, b, up[1], z1)] if up else [(a, b, h, z1)])
            at = b
        seg.append((at, hi, z0, z1))
        for i, (a, b, e, f) in enumerate(seg):
            if b - a < 0.02 or f - e < 0.02:
                continue
            m, n = (a + b) / 2, b - a
            helper("COL", "%s_%s%d" % (tag, side, i), coll, c=(m, c, (e + f) / 2) if side in "fb" else (c, m, (e + f) / 2), size=(n, t, f - e) if side in "fb" else (t, n, f - e))


def room(A, rng, x0, x1, y0, y1, z0, z1, gaps=(), col="#E8DABC", floor=PALE):
    """门一开看得见的屋里：地板、四壁、顶棚。墙面朝里。"""
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    for side, p, yaw, half in (("f", (xm, y0, 0), pi, (x1 - x0) / 2), ("b", (xm, y1, 0), 0, (x1 - x0) / 2), ("l", (x0, ym, 0), pi / 2, (y1 - y0) / 2), ("r", (x1, ym, 0), -pi / 2, (y1 - y0) / 2)):
        hs = []
        for _, a, b, h, *_u in (g for g in gaps if g[0] == side):
            a, b = (a - xm, b - xm) if side in "fb" else (a - ym, b - ym)
            hs.append((-b, -a, z0 - 1, h) if side in "fr" else (a, b, z0 - 1, h))
        with A.at(p, yaw=yaw):
            panel(A, rng, -half, half, z0, z1, col, holes=hs, step=0.7)
    n = int((y1 - y0) / 0.24)
    for i in range(n):
        y = y0 + (i + 0.5) * (y1 - y0) / n
        beam(A, rng, (x0, y, z0 - 0.02), (x1, y, z0 - 0.02), (y1 - y0) / n - 0.008, 0.04, floor, lite=True)
    A.add(K.Piece([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(3, 2, 1, 0)]).box_uv(), "#8A715A", "wood")
    for i in range(int((x1 - x0) / 0.8)):
        x = x0 + 0.4 + i * 0.8
        beam(A, rng, (x, y0, z1 - 0.07), (x, y1, z1 - 0.07), 0.12, 0.14, OLD, lite=True)


def chimney(A, rng, coll, x, y, z0, z1, w=0.62, pots=2):
    z = z0
    while z < z1 - 0.05:
        h = rng.uniform(0.17, 0.26)
        k = 1 + 0.05 * (z1 - z) / (z1 - z0)
        a = rng.uniform(0.40, 0.60) * w * k
        for s, l in ((-1, a), (1, w * k - a)):
            b = block(rng, l - 0.012, w * k, h - 0.014, 0.028, 0.014).move(s * (w * k - l) / 2, 0, 0)
            if int(z * 10) % 2:
                b.turn(0, 0, pi / 2)
            A.add(b.move(x, y, z + h / 2), stone_hex(rng, x + s, z, 0.62), "stone")
        z += h
    A.add(block(rng, w + 0.22, w + 0.22, 0.11, 0.03).move(x, y, z + 0.05), "#CFC0A0", "stone")
    for i in range(pots):
        px = x + (i - (pots - 1) / 2) * 0.27
        A.add(K.lathe([(0.125, 0), (0.105, 0.05), (0.095, 0.24), (0.125, 0.27), (0.125, 0.32), (0.085, 0.32), (0.080, 0.20)], 10).move(px, y, z + 0.10), "#B9674A", "tile", True)
    helper("MARK", "smoke_main", coll, p=(x, y, z + 0.45))
    helper("COL", "chimney", coll, c=(x, y, (z0 + z + 0.4) / 2), size=(w + 0.1, w + 0.1, z + 0.4 - z0))


def bench(A, rng, coll, tag, p, yaw=0.0, L=1.35):
    """靠墙长凳，坐面高 0.45。"""
    with A.at(p, yaw=yaw):
        for k in (-0.10, 0.10):
            beam(A, rng, (-L / 2, k, 0.43), (L / 2, k, 0.43), 0.185, 0.045, PALE)
        for x in (-L / 2 + 0.16, L / 2 - 0.16):
            beam(A, rng, (x, 0, -0.3), (x, 0, 0.41), 0.09, 0.30, OAK, up=(0, -1, 0))
        helper("MARK", "seat_" + tag, coll, p=A.world([0, 0, 0.455]), yaw=_yaw(A), props=dict(n=2))
        helper("COL", "seat_" + tag, coll, c=A.world([0, 0, 0.08]), size=(L, 0.4, 0.74), yaw=_yaw(A))


# ============================================================================ 红瓦农舍
def farmhouse(coll):
    rng = np.random.default_rng(311)
    gl, tg = terrain(spot("farmhouse"))
    A, R, PL = Asm(), Asm(), Plant()
    RED, AGED = ["#C4553A", "#BC4C32", "#CC6243", "#B44A33", "#D07350", "#C75B3D"], ["#8F4B3C", "#9B5341", "#7F4A40", "#A35C44"]
    LIME, ROSE = "#EFE5CD", ["#E0567A", "#EC87A0", "#F6C5CB", "#D8456B", "#F2A3B3"]
    x0, xm, x1, yd, zw, tan = -4.5, 2.0, 4.5, 2.8, 2.62, 0.68                    # 主屋 / 偏屋分界 xm
    fr, bk, H = gable((x0 + xm) / 2, (xm - x0) / 2 + 0.32, 0.0, yd + 0.42, zw - 0.42 * tan + 0.05, tan)
    wy, wb, wz, wt = 0.15, 2.25, 2.10, 0.62                                       # 偏屋：脊线 y、半深、墙高、坡
    wf, wk, _ = gable((xm - 0.05 + x1 + 0.28) / 2, (x1 + 0.28 - xm + 0.05) / 2, wy, wb + 0.36, wz - 0.36 * wt + 0.05, wt, sag=0.03)

    def expose(seed, half):
        """哪里的灰泥掉了露出石头：墙脚一定露，往上成片，靠墙角更多。"""
        def fn(u, v):
            n = float(K.perlin(np.array([u * 0.75 + seed]), np.array([v * 0.9 + seed * 0.7]), 41)[0])
            return not (v < 0.30 + 0.10 * math.sin(u * 2.3 + seed) or n + 0.42 * math.exp(-max(v, 0) / 0.65) + 0.20 * math.exp(-(half - abs(u)) / 0.5) > 0.44)
        return fn

    def lime(seed, half, skip):
        def fn(u, v):
            k = np.ones((len(u), 3))
            k *= (1 - 0.20 * np.exp(-np.maximum(v, 0) / 0.40))[:, None] ** np.array([1.0, 0.95, 1.35])                       # 墙脚返潮
            n = K.perlin(u * 0.75 + seed, v * 0.9 + seed * 0.7, 41) + 0.42 * np.exp(-np.maximum(v, 0) / 0.65) + 0.20 * np.exp(-(half - np.abs(u)) / 0.5)
            edge = np.clip((n - 0.14) / 0.28, 0, 1)
            k *= 1 - edge[:, None] * np.array([0.10, 0.17, 0.32])                                                               # 剥落边缘泛黄
            w = K.perlin(u * 1.6 + 5, v * 0.35 + seed, 43)
            return k * (1 - 0.10 * np.clip(w * 1.6, 0, 1))[:, None]
        return fn

    def wall(p, yaw, half, z1, holes, seed, top=None, back=False):
        sk = expose(seed, half)
        g0 = min(float(gl(*(A.world([u, 0, 0])[:2]))) for u in (-half, 0, half))
        panel(A, rng, -half, half, -0.5, z1, LIME, holes=holes, top=top, shade=lime(seed, half, sk), extra=(0.0,) if top is not None else ())
        ps = rubble(rng, -half, half, g0 - 0.30, z1 if top is None else z1 - 0.5, (0.40, 0.25), holes=holes, skip=lambda u, v: sk(u, v) or (top is not None and v > float(top(np.array([u]))[0]) - 0.15))
        stones(A, rng, ps, warm=0.68, dark=0.07, depth=0.045, bevel=0.024, tilt=0.06, moss=lambda u, v: max(0, 0.5 - (v - g0) * 0.9))
        A.add(K.Piece([(-half, 0.02, -2.2), (half, 0.02, -2.2), (half, 0.02, -0.4), (-half, 0.02, -0.4)], [(0, 1, 2, 3)]).box_uv(), "#9A927E", "stone")

    # ---- 主屋四面墙 + 偏屋
    cx, hx = (x0 + xm) / 2, (xm - x0) / 2
    dx, dw, dh = 1.0, 0.98, 2.04
    with A.at((cx, -yd, 0)):
        holes = [window(A, rng, coll, "front1", -2.70 - cx, 0.92, 0.95, 1.18, plants=PL, box=["#F4F0E2", "#EFA9B8", "#E86E8A"]), window(A, rng, coll, "front2", -0.78 - cx, 0.92, 0.80, 1.18, plants=PL, box=["#F4F0E2", "#F2C14E", "#E86E8A"]),
                 (dx - cx - dw / 2, dx - cx + dw / 2, 0.0, dh)]
        wall(None, 0, hx, zw, holes, 2.0)
    topL = lambda u: np.array([fr.f(0, max(fr.qmax - abs(q), 0))[2] - 0.05 for q in np.ravel(u)]).reshape(np.shape(u))
    with A.at((x0, 0, 0), yaw=-pi / 2):
        holes = [window(A, rng, coll, "left", -0.95, 0.95, 0.80, 1.05), window(A, rng, coll, "attic", 0.0, 2.86, 0.52, 0.62, lintel="wood", curtain=None, cross=(1, 1))]
        wall(None, 0, yd, 4.75, holes, 5.0, top=topL)
    with A.at((xm, 0, 0), yaw=pi / 2):
        panel(A, rng, -yd, yd, -0.5, 4.75, LIME, top=topL, extra=(0.0,), shade=lime(9.0, yd, None))
    with A.at((cx, yd, 0), yaw=pi):
        holes = [window(A, rng, coll, "back1", 1.5, 0.95, 0.80, 1.05), window(A, rng, coll, "back2", -1.4, 0.95, 0.80, 1.05)]
        wall(None, 0, hx, zw, holes, 13.0)
    wc, wh = (xm + x1) / 2, (x1 - xm) / 2
    with A.at((wc, wy - wb, 0)):
        wall(None, 0, wh, wz, [window(A, rng, coll, "wing", 0.10, 0.88, 0.78, 0.92, lintel="wood")], 17.0)
    with A.at((wc, wy + wb, 0), yaw=pi):
        wall(None, 0, wh, wz, [], 19.0)
    topR = lambda u: np.array([wf.f(0, max(wf.qmax - abs(q), 0))[2] - 0.05 for q in np.ravel(u)]).reshape(np.shape(u))
    with A.at((x1, wy, 0), yaw=pi / 2):
        wall(None, 0, wb, 3.6, [window(A, rng, coll, "wing2", 0.55, 0.95, 0.62, 0.80, lintel="wood")], 23.0, top=topR)
    for x, y, sx, sy, z1 in ((x0, -yd, 1, 1, zw), (x0, yd, 1, -1, zw), (xm, -yd, -1, 1, zw), (x1, wy - wb, -1, 1, wz), (x1, wy + wb, -1, -1, wz)):
        quoins(A, rng, x, y, float(gl(x, y)) - 0.35, z1 - 0.02, sx, sy, warm=0.70, dark=0.05)

    # ---- 门：石框、木门、台阶、门灯
    with A.at((dx, -yd, 0)):
        for s in (-1, 1):
            z = 0.0
            for i in range(6):
                k = dh / 6
                A.add(block(rng, 0.26 if i % 2 else 0.19, 0.24, k - 0.014, 0.025).move(s * (dw / 2 + (0.13 if i % 2 else 0.095)), 0.045, z + k / 2), stone_hex(rng, i, s, 0.75, 0.03), "stone")
                z += k
        for i in range(7):                                                      # 门顶一道浅弧拱石
            t = (i - 3) / 3 * 0.42
            r = 1.52
            A.add(block(rng, 0.205, 0.22, 0.27 + (0.05 if i == 3 else 0), 0.022, 0.006).turn(0, t, 0).move(r * sin(t), 0.035, dh + 0.12 + r * cos(t) - r), stone_hex(rng, i, 3, 0.75, 0.03), "stone")
        for s in (-1, 1):
            A.add(K.Piece([(s * dw / 2, 0.0, 0), (s * dw / 2, 0.40, 0), (s * dw / 2, 0.40, dh), (s * dw / 2, 0.0, dh)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(), "#D9C9A6", "plaster")
        A.add(K.Piece([(-dw / 2, 0.0, dh), (dw / 2, 0.0, dh), (dw / 2, 0.40, dh), (-dw / 2, 0.40, dh)], [(0, 3, 2, 1)][::-1]).box_uv(), "#C9B890", "plaster")
        A.add(block(rng, dw - 0.01, 0.50, 0.14, 0.02).move(0, 0.22, -0.045), "#C9BB99", "stone")
        A.add(block(rng, dw + 0.34, 0.62, 0.17, 0.03).move(0, -0.10, -0.07), "#D2C4A4", "stone")
        A.add(block(rng, dw + 0.95, 0.52, 0.17, 0.035).move(0.04, -0.60, -0.20), "#C6B897", "stone")
        beam(A, rng, (dw / 2 + 0.34, 0.02, 2.02), (dw / 2 + 0.34, -0.34, 2.10), 0.05, 0.05, OAK)
        lantern(A, rng, coll, "door", (dw / 2 + 0.34, -0.30, 2.06), 0.95)
    d = door(rng, coll, "main", (dx - dw / 2 + 0.02, -yd + 0.12, 0.02), 0.0, dw - 0.04, dh - 0.03, ["#B07C48", "#A6723F", "#BC8952"], glass=True)
    helper("MARK", "door_main", coll, p=(dx, -yd - 0.45, 0.0), props=dict(door="DOOR_main"))
    gaps = [("f", dx - dw / 2, dx + dw / 2, dh)]
    A.gain = INDOOR
    room(A, rng, x0 + 0.38, xm - 0.05, -yd + 0.38, yd - 0.38, 0.02, 2.55, gaps)
    # 屋里：炉膛的火光、一张桌、两只凳
    with A.at((x0 + 0.66, 0.9, 0.02), yaw=pi / 2):
        for sx in (-1, 1):
            A.add(block(rng, 0.26, 0.55, 1.05, 0.03).move(sx * 0.52, 0, 0.52), "#B8A98A", "stone")
        A.add(block(rng, 1.45, 0.62, 0.16, 0.03).move(0, 0, 1.13), "#C9BA98", "stone")
        A.add(block(rng, 1.1, 0.45, 1.3, 0.03).move(0, 0.08, 1.85), "#D8CAA8", "plaster")
        A.add(K.Piece([(-0.42, 0.20, 0), (0.42, 0.20, 0), (0.42, 0.20, 1.06), (-0.42, 0.20, 1.06)], [(0, 1, 2, 3)]).box_uv(), "#4A3A32", "stone")
        for a, b, c, d in ((-0.30, -0.12, 0.30, 0.02), (-0.28, 0.08, 0.26, -0.10), (-0.18, 0.0, 0.22, 0.0)):
            A.add(K.tube([(a, b, 0.07 + 0.10 * (b == 0)), (c, d, 0.07 + 0.10 * (b == 0))], 0.055, 7, rng, 0.05), "#6A4A34", "wood")
        for a, h_, w_, col in ((-0.13, 0.42, 0.13, "#F08A3A"), (0.12, 0.36, 0.12, "#EE7A30"), (0.0, 0.55, 0.15, "#F6B04A"), (0.02, 0.30, 0.08, "#FFE08A")):      # 火苗：几片叶形
            y = -0.02 - 0.03 * (col == "#FFE08A")
            V = [(a, y, 0.12), (a + w_, y, 0.12 + 0.30 * h_), (a + 0.4 * w_, y, 0.12 + 0.68 * h_), (a + 0.12 * w_, y, 0.12 + h_), (a - 0.5 * w_, y, 0.12 + 0.62 * h_), (a - w_, y, 0.12 + 0.28 * h_)]
            A.add(K.Piece(V, [tuple(range(6))]).box_uv(), col, "lamp")
    with A.at((-0.9, 0.3, 0.02)):
        for i in range(4):
            beam(A, rng, (-0.75, -0.33 + 0.22 * i, 0.74), (0.75, -0.33 + 0.22 * i, 0.74), 0.21, 0.045, PALE)
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            beam(A, rng, (a * 0.62, b * 0.3, 0), (a * 0.62, b * 0.3, 0.72), 0.08, 0.08, OAK)
        A.add(K.lathe([(0.05, 0), (0.09, 0.08), (0.06, 0.18), (0.075, 0.22)], 10).move(0.1, 0, 0.765), "#6FA3AC", "plaster", True)
        posy(PL, rng, A, [(0.1, 0, 1.0)], 0.12, ROSE)
        for q in (-1.05, 1.05):
            bench(A, rng, coll, "table%d" % (q > 0), (0, q * 0.62, 0), 0 if q < 0 else pi, 1.1)
    A.gain = 1.0

    # ---- 屋顶
    for s in (fr, bk, wf, wk):
        shell(R, rng, s, 0.0, -0.06)
    tejas(R, rng, fr, RED, AGED)
    tejas(R, rng, bk, RED, AGED)
    tejas(R, rng, wf, RED, AGED, lichen=0.35)
    tejas(R, rng, wk, RED, AGED, lichen=0.35)
    rl = lambda s, a, b: [s.f(u, s.qmax) + (0, 0, 0.035) for u in np.linspace(a, b, 9)]
    ridge_tiles(R, rng, rl(fr, -fr.half(0) - 0.02, fr.half(0) + 0.02), RED)
    ridge_tiles(R, rng, rl(wf, -wf.half(0) + 0.06, wf.half(0) + 0.02), RED)
    for s, n in ((fr, 13), (bk, 13), (wf, 6), (wk, 6)):
        rafters(R, rng, s, n)
    for s in (fr, bk, wf, wk):                                                   # 山墙博风板
        for e in ((-1, 1) if s in (fr, bk) else ((1,) if s is wf else (-1,))):
            u = e * (s.half(0) - 0.03)
            P = [s.f(u, q) - (0, 0, 0.055) for q in np.linspace(0, s.qmax, 4)]
            for a, b in zip(P[:-1], P[1:]):
                beam(R, rng, a, b + (b - a) * 0.02, 0.055, 0.21, OAK)
    chimney(R, rng, coll, -2.75, 0.42, 3.7, 5.45)

    # ---- 葡萄架：偏屋门前一块荫
    px0, px1, py = xm + 0.45, x1 - 0.05, -3.45
    for x in (px0, px1):
        zg = float(gl(x, py))
        A.add(block(rng, 0.30, 0.30, 0.34, 0.03).move(x, py, zg + 0.05), "#BFB294", "stone")
        beam(A, rng, (x, py, zg + 0.18), (x, py, 2.12), 0.12, 0.12, OAK, segs=2, up=(0, -1, 0))
        for s in (-1, 1):
            if xm < x + s * 0.4 < x1 + 0.1:
                beam(A, rng, (x, py, 1.68), (x + s * 0.40, py, 2.08), 0.07, 0.07, OAK)
        helper("COL", "pergola%d" % (x > 3), coll, c=(x, py, 0.9), size=(0.2, 0.2, 2.6))
    beam(A, rng, (px0 - 0.35, py, 2.17), (px1 + 0.35, py, 2.17), 0.12, 0.12, OAK)
    for x in np.linspace(px0 - 0.2, px1 + 0.2, 7):
        beam(A, rng, (x, wy - wb + 0.02, 2.03), (x, py - 0.38, 2.29), 0.07, 0.09, OAK)
    n = 900
    P = np.column_stack([rng.uniform(px0 - 0.35, px1 + 0.4, n), rng.uniform(py - 0.45, wy - wb - 0.02, n)])
    lump = K.perlin(P[:, 0] * 1.9, P[:, 1] * 1.9 + 4, 51)
    P, lump = P[lump > -0.30], lump[lump > -0.30]
    z = 2.30 + 0.24 * np.clip(lump + 0.35, 0, 1) - 0.08 * (P[:, 1] - py) + rng.uniform(-0.10, 0.05, len(P))
    PL.leaves(rng, np.column_stack([P, z]), np.column_stack([lump * 0.2, np.full(len(P), -0.25), np.ones(len(P))]), 0.17, pal(rng, ["#7FB23E", "#6FA83A", "#94BF4B", "#5E9A35"], len(P)) * (0.82 + 0.4 * np.clip(lump + 0.3, 0, 1))[:, None], occ=np.clip(0.3 - lump, 0, 0.5), sway=0.02, droop=0.25)
    P2 = np.column_stack([rng.uniform(px0 - 0.3, px1 + 0.4, 150), py - 0.40 + rng.normal(0, 0.10, 150), 2.24 - np.abs(rng.normal(0, 0.20, 150))])
    PL.leaves(rng, P2, np.tile([0, -1, 0.2], (150, 1)), 0.16, pal(rng, GREENS, 150), sway=0.035, droop=0.9)
    for _ in range(11):                                                          # 葡萄串
        c = np.array([rng.uniform(px0, px1), rng.uniform(py - 0.2, -2.35), 2.10])
        for k in range(16):
            t = k / 16
            q = c + np.array([*rng.normal(0, 0.042 * (1 - 0.7 * t), 2), -0.30 * t])
            V = q + 0.030 * np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])
            PL.put(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], K.to_lin(["#6B4A86", "#7D5596", "#5A4278"][k % 3]), K.unit(V - q), 0.25 * t, 0.012)
    vine = lambda pts, r: A.add(K.tube(pts, np.linspace(r, r * 0.45, len(pts)), 6, rng, 0.12), "#7A6148", "wood", True)
    zg = float(gl(px1, py))
    vine([(px1 + 0.30, py + 0.10, zg - 0.05), (px1 + 0.16, py - 0.02, 0.45), (px1 + 0.02, py - 0.12, 0.95), (px1 - 0.11, py + 0.02, 1.45), (px1 + 0.03, py + 0.12, 1.9), (px1 - 0.3, py + 0.2, 2.3)], 0.045)
    bench(A, rng, coll, "wing", (wc + 0.05, wy - wb - 0.36, float(gl(wc, -2.4))), 0.0, 1.5)

    # ---- 蔷薇：从左前角爬上山墙，沿檐口一直牵到门头
    with A.at((cx, -yd, 0)):
        def dens(u, v):
            x = u + cx
            col_ = math.exp(-((x + 4.08 - 0.14 * sin(v * 2.4)) / 0.30) ** 2) * (v < 2.55)
            arch = math.exp(-((v - 2.36 - 0.07 * sin(x * 2.6)) / (0.17 + 0.06 * sin(x * 4.1))) ** 2) * (1 if x < 0.7 else max(0, 1 - (x - 0.7) / 1.0))
            drop = 0.7 * math.exp(-((x - 1.62) / 0.13) ** 2) * (1.7 < v < 2.5)
            return min(1, col_ + arch + drop)
        climb(PL, rng, A, dens, (-hx, hx - 0.05, 0.0, 2.56), 1600, GREENS, size=0.115, bloom=ROSE, nb=75, r=0.072)
    with A.at((x0, 0, 0), yaw=-pi / 2):
        def dens(u, v):
            a = math.exp(-(((u - 2.05 + 0.25 * v) / 0.75) ** 2 + ((v - 1.4) / 1.45) ** 4))
            b = math.exp(-(((u - 0.95) / 0.62) ** 2 + ((v - 2.75) / 0.42) ** 2))
            return min(1, a + 0.9 * b) * (v < float(topL(u)) - 0.12)
        climb(PL, rng, A, dens, (-0.6, yd, 0.0, 3.6), 1850, GREENS, size=0.115, bloom=ROSE, nb=95, r=0.072, thick=0.28)
    for p in ([(-4.72, -2.55, -0.3), (-4.62, -2.42, 0.25), (-4.60, -2.05, 0.8), (-4.60, -2.15, 1.4), (-4.58, -1.6, 2.1), (-4.58, -0.9, 2.7)], [(-4.28, -3.02, -0.3), (-4.12, -2.92, 0.25), (-4.22, -2.88, 0.8), (-4.02, -2.88, 1.5), (-4.12, -2.88, 2.1), (-3.5, -2.88, 2.36)]):
        vine(p, 0.034)

    # ---- 陶盆、柴垛、牛奶桶、墙脚草花
    for x, y, r, h, f, t in ((0.18, -3.18, 0.20, 0.34, ["#E0483A", "#EA6A4E"], 1.0), (-0.22, -3.42, 0.14, 0.24, ["#F2C14E", "#F6D77A"], 0.9), (1.82, -3.12, 0.22, 0.38, ["#F2F0E6", "#F6C5CB"], 1.1), (2.02, -3.50, 0.13, 0.22, ["#7E8FD0", "#9AA6DC"], 0.9)):
        pot(A, PL, rng, (x, y, float(gl(x, y)) - 0.01), r, h, flowers=f, tall=t)
    with A.at((x1 + 0.24, -0.95, 0)):                                            # 山墙下的柴垛
        z0 = float(gl(x1 + 0.2, -0.9))
        for i in range(9):
            for j in range(6 - (i % 2)):
                y = -0.92 + 0.175 * i * 1.0
                z = z0 + 0.09 + 0.165 * j + (0.08 if i % 2 else 0)
                r = rng.uniform(0.070, 0.092)
                A.add(K.tube([(-0.20 + rng.uniform(-.02, .02), y, z), (0.20 + rng.uniform(-.03, .03), y, z)], r, 6, rng, 0.05), ["#B08A60", "#9C7A55", "#C09A6C"][rng.integers(3)], "wood")
        helper("COL", "logs", coll, c=(x1 + 0.24, -1.16, z0 + 0.5), size=(0.45, 1.6, 1.1))
    white = ["#F6F2E4", "#F2C14E", "#EFA9B8"]
    for a, b, o in (((x0, -yd), (0.2, -yd), 0.10), ((xm + 0.1, wy - wb), (x1, wy - wb), 0.08), ((x0, yd), (x0, -yd), 0.10), ((x1, wy - wb), (x1, wy + wb), 0.10), ((x1, wy + wb), (x0, yd), 0.10)):
        skirt(PL, rng, gl, along(rng, a, b, 0.17, o), 0.26, white)

    # ---- 碰撞、可站面
    walls_col(coll, "main", x0, xm, -yd, yd, -2.2, zw + 0.1, t=0.38, gaps=gaps)
    walls_col(coll, "wing", xm, x1, wy - wb, wy + wb, -2.2, wz + 0.1)
    for n, s in (("roofF", fr), ("roofB", bk), ("roofWF", wf), ("roofWB", wk)):
        walk_slope(coll, n, s)
    helper("WALK", "floor", coll, V=[(x0 + 0.3, -yd + 0.36, 0.03), (xm, -yd + 0.36, 0.03), (xm, yd - 0.3, 0.03), (x0 + 0.3, yd - 0.3, 0.03)], F=[(0, 1, 2, 3)])
    zs = float(gl(dx, -yd - 1.3))
    helper("WALK", "step", coll, V=[(dx - 0.7, -yd - 1.25, zs - 0.03), (dx + 0.7, -yd - 1.25, zs - 0.03), (dx + 0.7, -yd - 0.32, 0.03), (dx - 0.7, -yd - 0.32, 0.03), (dx - 0.5, -yd + 0.40, 0.03), (dx + 0.5, -yd + 0.40, 0.03)], F=[(0, 1, 2, 3), (3, 2, 5, 4)])
    helper("CLEAR", "house", coll, pts=[(-3.0, 0, 2.9), (-0.6, -0.8, 2.6), (-0.6, 0.8, 2.6), (3.2, 0.1, 2.3), (dx, -yd - 0.8, 0.9)])
    body = A.done("AST_Farmhouse", coll, others=(tg,))
    R.done("AST_FarmhouseRoof", coll, others=(body,), strength=0.7)
    PL.done("PLANT_Farmhouse", coll)


# ============================================================================ 水、动件的小工具
def ribbon(A, pts, width, mat, side=None, crown=0.0, col=None, nx=2, k=None):
    """顺流水带：pts 从上游到下游，u 沿水流（米），水纹贴图就沿它走。"""
    P = np.asarray(pts, float)
    w = np.broadcast_to(np.asarray(width, float), (len(P),))
    tan = K.unit(np.gradient(P, axis=0))
    sd = K.unit(np.cross(tan * (1, 1, 0) + (1e-6, 0, 0), (0, 0, 1.0))) if side is None else np.broadcast_to(np.asarray(side, float), P.shape)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    e = np.linspace(-0.5, 0.5, nx + 1)
    V = (P[:, None] + sd[:, None] * (w[:, None] * e[None])[..., None] + np.array([0, 0, 1.0]) * (crown * (1 - 4 * e ** 2))[None, :, None]).reshape(-1, 3)
    n = nx + 1
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(P) - 1) for j in range(nx)]
    if np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[2] < 0:
        F = [f[::-1] for f in F]
    uv = np.column_stack([np.repeat(arc, n), (w[:, None] * e[None]).ravel() + 0.4])
    A.add(K.Piece(V, F, None, uv[[q for f in F for q in f]]), col or ("#93CDE8" if mat == "fall" else "#6BB4DA"), mat, True, k=None if k is None else np.repeat(np.asarray(k, float), n))


def foam(A, rng, c, r, n, z, size=0.12, squash=1.0):
    """白沫：落水点周围一圈圈扁平的碎块，越靠中心越密。"""
    for _ in range(n):
        a, q = rng.uniform(0, K.TAU), r * rng.uniform(0, 1) ** 0.6
        s = size * rng.uniform(0.5, 1.4) * (1.15 - 0.6 * q / r)
        t = np.sort(rng.uniform(0, K.TAU, 7))
        P = np.array([c[0] + q * cos(a), c[1] + q * sin(a) * squash]) + np.column_stack([np.cos(t) * s * 1.4, np.sin(t) * s * squash])
        if len(np.unique(t)) == 7:
            V = np.column_stack([P, np.full(7, z + rng.uniform(0.004, 0.03))])
            A.add(K.Piece(np.concatenate([V, [[*P.mean(0), z + 0.05 * s / size]]]), [(7, i, (i + 1) % 7) for i in range(7)]).box_uv(rng), ["#F4FBFB", "#E4F4F7", "#FFFFFF"][rng.integers(3)], "plaster", True)


def set_sway(ob, fn):
    """给普通物体写随风摆动量：fn(局部坐标 (n,3)) → 米。"""
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", np.asarray(fn(v.reshape(-1, 3)), np.float32))


def boulder(A, rng, p, s, warm=0.4, moss=0.0, n=2):
    if n == 1:                                                                   # 小石头：八边的矮圆墩，比方块省面也更像河石
        q = K.lathe([(0.42, -0.35), (0.52, 0.0), (0.44, 0.26), (0.22, 0.42), (0.01, 0.46)], 8, rng, 0.07)
        q.V *= s * np.array([rng.uniform(0.95, 1.6), rng.uniform(0.8, 1.05), rng.uniform(0.7, 1.0)])
        q.V[:, 2] += 0.16 * q.V[:, 0] * rng.normal(0, 1)
        q.box_uv(rng)
    else:
        q = K.stone(rng, s * rng.uniform(0.9, 1.5), s * rng.uniform(0.8, 1.1), s * rng.uniform(0.6, 0.9), n=n, corner=0.5, cuts=2)
    c = stone_hex(rng, p[0], p[1], warm)
    m = np.clip(q.V[:, 2:3] / (0.4 * s), 0, 1) * moss
    A.add(q.turn(0, 0, rng.uniform(0, 6)).move(*p), c, "stone", True, k=1 - m * np.array([[0.42, 0.18, 0.62]]))


def sack(A, rng, p, h=0.62, r=0.24, col="#D9C6A0"):
    """粮袋：底下坐出一圈肚子，袋口扎绳，立着微微歪。"""
    n = 13
    q = K.lathe([(r * 0.80, 0), (r * 1.02, h * 0.07), (r * 1.10, h * 0.24), (r * 1.02, h * 0.46), (r * 0.82, h * 0.66), (r * 0.46, h * 0.80), (r * 0.27, h * 0.86), (r * 0.40, h * 0.93), (r * 0.50, h * 1.0), (0.01, h * 0.94)], n)
    a = np.arctan2(q.V[:, 1], q.V[:, 0])
    t = np.clip(q.V[:, 2] / h, 0, 1.1)
    ph = rng.uniform(0, 6)
    q.V[:, :2] *= (1 + 0.05 * np.sin(2 * a + ph) * (1 - t) + 0.10 * np.sin(5 * a + ph * 2) * np.clip(t - 0.45, 0, 1))[:, None]        # 越靠近袋口褶子越深
    q.V[:, :2] += np.outer(t ** 1.5, rng.normal(0, 0.10, 2)) * h * 0.6
    A.add(q.move(*p), K.srgb(col) * rng.normal(1, 0.04), "cloth", True, k=np.clip(0.80 + 0.30 * t, 0, 1.05))
    c = q.V[6 * n:7 * n].mean(0)
    A.add(K.lathe([(r * 0.29, -0.02), (r * 0.35, 0), (r * 0.29, 0.02)], 8).move(*c), "#A5834F", "cloth", True)


def rail(A, rng, coll, tag, p0, p1, h=0.95, step=0.17, cols=OAK, posts=True):
    """木栏杆：立柱、上下横木、细档。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    beam(A, rng, p0 + (0, 0, h), p1 + (0, 0, h), 0.10, 0.06, cols)
    beam(A, rng, p0 + (0, 0, 0.12), p1 + (0, 0, 0.12), 0.06, 0.05, cols)
    n = max(1, int(L / step))
    for i in range(1, n):
        q = p0 + (p1 - p0) * i / n
        beam(A, rng, q + (0, 0, 0.12), q + (0, 0, h - 0.02), 0.036, 0.036, cols, up=(0, -1, 0))
    if posts:
        for q in (p0, p1):
            beam(A, rng, q - (0, 0, 0.05), q + (0, 0, h + 0.10), 0.09, 0.09, cols, up=(0, -1, 0))
    m = (p0 + p1) / 2
    helper("COL", "rail_" + tag, coll, c=m + (0, 0, h / 2), size=(L, 0.08, h), yaw=math.atan2(p1[1] - p0[1], p1[0] - p0[0]))


# ============================================================================ 水磨屋
def mill(coll):
    rng = np.random.default_rng(727)
    gl, tg = terrain(spot("mill"), 30.0)
    A, R, PL = Asm(), Asm(), Plant()
    x1, y1, zw = 4.0, 3.2, 4.70
    a, b, z0, H = x1 + 0.50, y1 + 0.50, 4.46, 2.78
    zq = lambda q: z0 + H * (q / b - 0.085 * sin(pi * q / b))                    # 檐口外撇、近脊变陡的坡线
    RF = Slope(lambda u, q: np.array([u, -b + q, zq(q)]), lambda q: a - q, b)
    RB = Slope(lambda u, q: np.array([-u, b - q, zq(q)]), lambda q: a - q, b)
    RR = Slope(lambda u, q: np.array([a - q, u, zq(q)]), lambda q: b - q, b)
    RL = Slope(lambda u, q: np.array([-a + q, -u, zq(q)]), lambda q: b - q, b)
    SL, WOODRED = ["#76858D", "#828F93", "#6A7A85", "#8E9793", "#7C8079", "#8C8678"], ["#A8553A", "#9E4D35", "#B05E42"]
    dx, dw, dh = -0.7, 1.0, 2.05

    # ---- 四面毛石墙
    def wall(half, holes, seed):
        q = [A.world([u, 0, 0])[:2] for u in np.linspace(-half, half, 5)]
        g0 = min(float(gl(*p)) for p in q)
        panel(A, rng, -half, half, g0 - 0.35, zw, "#AFA287", holes=holes, step=0.9)
        ps = rubble(rng, -half, half, g0 - 0.30, zw, (0.71, 0.395), big=0.05, holes=holes)
        stones(A, rng, ps, warm=0.50, dark=0.10, depth=0.066, bevel=0.036, gap=0.010, tilt=0.09, lean=True, moss=lambda u, v: max(0, 0.55 - (v - g0) * 0.55))
        A.add(K.Piece([(-half, 0.02, -2.6), (half, 0.02, -2.6), (half, 0.02, g0 - 0.3), (-half, 0.02, g0 - 0.3)], [(0, 1, 2, 3)]).box_uv(), "#8E8672", "stone")

    BOX = ["#F4F0E2", "#EFA9B8", "#D9483B"]
    with A.at((0, -y1, 0)):
        holes = [window(A, rng, coll, "front", 2.65, 0.90, 0.85, 1.10, WOODRED, off=0.10, plants=PL, box=BOX), window(A, rng, coll, "frontL", -2.86, 0.90, 0.72, 1.00, WOODRED, off=0.10),
                 window(A, rng, coll, "up1", 2.65, 3.02, 0.80, 0.98, WOODRED, off=0.10, lintel="wood"), window(A, rng, coll, "up2", -2.86, 3.02, 0.70, 0.98, WOODRED, off=0.10, lintel="wood"),
                 (dx - dw / 2, dx + dw / 2, 0.0, dh), (dx - 0.46, dx + 0.46, 2.60, 4.42)]
        wall(x1, holes, 1)
    with A.at((x1, 0, 0), yaw=pi / 2):
        holes = [window(A, rng, coll, "right", 2.12, 2.95, 0.66, 0.92, None, off=0.10, lintel="wood"), window(A, rng, coll, "right2", -2.12, 2.95, 0.66, 0.92, None, off=0.10, lintel="wood")]
        wall(y1, holes, 2)
    with A.at((0, y1, 0), yaw=pi):
        holes = [window(A, rng, coll, "back1", 2.4, 0.95, 0.80, 1.05, WOODRED, off=0.10), window(A, rng, coll, "back2", -2.4, 2.95, 0.72, 0.95, WOODRED, off=0.10, lintel="wood"), window(A, rng, coll, "back3", 1.0, 2.95, 0.72, 0.95, WOODRED, off=0.10, lintel="wood"), (-1.3, -0.3, 0.0, dh)]
        wall(x1, holes, 3)
    with A.at((-x1, 0, 0), yaw=-pi / 2):
        holes = [window(A, rng, coll, "left1", -1.4, 0.95, 0.80, 1.05, WOODRED, off=0.10), window(A, rng, coll, "left2", 1.3, 0.95, 0.80, 1.05, WOODRED, off=0.10, plants=PL, box=BOX), window(A, rng, coll, "left3", 0.0, 3.0, 0.72, 0.95, WOODRED, off=0.10, lintel="wood")]
        wall(y1, holes, 4)
    for x, y, sx, sy in ((-x1, -y1, 1, 1), (x1, -y1, -1, 1), (x1, y1, -1, -1), (-x1, y1, 1, -1)):
        quoins(A, rng, x, y, float(gl(x, y)) - 0.4, zw - 0.02, sx, sy, 0.68, 0.40, 0.36, out=0.06, warm=0.62, dark=0.04)

    # ---- 两扇大门 + 阳台门
    def doorway(w, h, wall_y=0.0):
        for s in (-1, 1):
            beam(A, rng, (s * (w / 2 + 0.07), -0.05, 0), (s * (w / 2 + 0.07), -0.05, h + 0.02), 0.15, 0.22, OAK, up=(0, -1, 0), bevel=0.015)
            A.add(K.Piece([(s * w / 2, 0.0, 0), (s * w / 2, 0.48, 0), (s * w / 2, 0.48, h), (s * w / 2, 0.0, h)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(), "#C9BB9A", "plaster")
        beam(A, rng, (-w / 2 - 0.32, -0.05, h + 0.11), (w / 2 + 0.32, -0.05, h + 0.12), 0.21, 0.28, OAK, up=(0, -1, 0), bevel=0.02, chip=0.03)
        A.add(block(rng, w + 0.2, 0.40, 0.12, 0.025).move(0, -0.05, -0.055), "#CBBE9F", "stone")
        A.add(block(rng, w - 0.01, 0.46, 0.12, 0.02).move(0, 0.29, -0.045), "#C2B493", "stone")
    with A.at((dx, -y1, 0)):
        doorway(dw, dh)
    with A.at((0.8, y1, 0), yaw=pi):
        doorway(dw, dh)
        A.add(block(rng, 1.7, 0.55, 0.16, 0.035).move(0, -0.42, -0.16), "#C6B897", "stone")
        beam(A, rng, (0.92, 0.02, 2.10), (0.92, -0.34, 2.16), 0.05, 0.05, OAK)
        lantern(A, rng, coll, "back", (0.92, -0.30, 2.12), 0.95)
    with A.at((dx, -y1, 2.60)):
        doorway(0.92, 1.82)
    HONEY = ["#A9794A", "#9E7042", "#B58553"]
    door(rng, coll, "main", (dx - dw / 2 + 0.02, -y1 + 0.13, 0.02), 0.0, dw - 0.04, dh - 0.03, HONEY)
    door(rng, coll, "back", (0.8 + dw / 2 - 0.02, y1 - 0.13, 0.02), pi, dw - 0.04, dh - 0.03, HONEY)
    door(rng, coll, "balcony", (dx - 0.44, -y1 + 0.12, 2.62), 0.0, 0.88, 1.79, HONEY, glass=True, turn=1.7)
    for n, p, yw in (("main", (dx, -y1 - 0.55, 0), 0.0), ("back", (0.8, y1 + 0.75, float(gl(0.8, y1 + 0.75))), pi), ("balcony", (dx, -y1 - 0.5, 2.62), 0.0)):
        helper("MARK", "door_" + n, coll, p=p, yaw=yw, props=dict(door="DOOR_" + n))

    # ---- 屋里：磨盘、大齿轮、粮袋
    gaps = [("f", dx - dw / 2, dx + dw / 2, dh, 2.58, 4.42), ("b", 0.8 - dw / 2, 0.8 + dw / 2, dh)]
    A.gain = INDOOR
    room(A, rng, -x1 + 0.46, x1 - 0.46, -y1 + 0.46, y1 - 0.46, 0.02, 2.42, gaps, col="#D9CCB0")
    with A.at((2.1, 0.0, 0.02)):
        for q in range(4):
            beam(A, rng, (0.62 * cos(q * pi / 2 + pi / 4), 0.62 * sin(q * pi / 2 + pi / 4), 0), (0.62 * cos(q * pi / 2 + pi / 4), 0.62 * sin(q * pi / 2 + pi / 4), 0.50), 0.14, 0.14, OAK, up=(0, -1, 0))
        for z, r_ in ((0.50, 0.78), (0.72, 0.74)):
            A.add(K.lathe([(0.02, z), (r_ - 0.04, z), (r_, z + 0.04), (r_, z + 0.17), (r_ - 0.03, z + 0.20), (0.02, z + 0.20)], 18), "#C2B79D", "stone", True)
        A.add(K.lathe([(0.10, 1.10), (0.34, 1.50), (0.36, 1.50), (0.12, 1.08)], 4), "#9A7752", "wood")
        A.add(K.tube([(0.35, 0, 1.53), (1.6, 0, 1.53)], 0.11, 8), "#7D5B41", "wood", True)
        ang = np.arange(12) * K.TAU / 12
        for t in ang:                                                                      # 立齿轮
            beam(A, rng, (0.70, 0.62 * cos(t), 1.53 + 0.62 * sin(t)), (0.70, 0.62 * cos(t + 0.53), 1.53 + 0.62 * sin(t + 0.53)), 0.10, 0.12, OAK, up=(1, 0, 0))
            beam(A, rng, (0.66, 0.60 * cos(t), 1.53 + 0.60 * sin(t)), (0.52, 0.60 * cos(t), 1.53 + 0.60 * sin(t)), 0.05, 0.05, PALE)
        for t in ang[::3]:
            beam(A, rng, (0.70, 0, 1.53), (0.70, 0.60 * cos(t), 1.53 + 0.60 * sin(t)), 0.08, 0.08, OAK, up=(1, 0, 0))
    for x, y, q in ((-2.9, 1.9, 1), (-2.35, 2.15, 0.9), (-2.95, 1.25, 0.95)):
        sack(A, rng, (x, y, 0.02), 0.78 * q, 0.27 * q)

    ux0, ux1, uy1 = dx - 1.7, dx + 1.7, -0.4                                      # 二楼小间：阳台门推开看得见
    room(A, rng, ux0, ux1, -y1 + 0.46, uy1, 2.62, 4.40, [("f", dx - 0.46, dx + 0.46, 4.41)], col="#D9CCB0")
    for i in range(3):
        beam(A, rng, (ux0 + 0.12 + 0.30 * i, uy1 - 1.95, 3.02), (ux0 + 0.12 + 0.30 * i, uy1 - 0.1, 3.02), 0.28, 0.05, PALE, lite=True)
    A.add(block(rng, 0.92, 1.80, 0.20, 0.06).move(ux0 + 0.45, uy1 - 1.02, 3.14), "#E9DDC2", "cloth")
    A.add(block(rng, 0.96, 1.15, 0.12, 0.05).move(ux0 + 0.46, uy1 - 1.38, 3.24), "#6FA3AC", "cloth")
    A.add(block(rng, 0.62, 0.34, 0.14, 0.05).move(ux0 + 0.45, uy1 - 0.32, 3.30), "#F4EEDD", "cloth")
    lantern(A, rng, coll, "upper", (dx + 0.7, uy1 - 0.6, 4.30), 0.9)
    A.gain = 1.0

    # ---- 前台：石砌平台，左侧下台阶；二层木阳台架在上面
    tx0, tx1, ty = -2.95, 1.55, -y1 - 1.75
    for p, yw, half in (((( tx0 + tx1) / 2, ty, 0), 0.0, (tx1 - tx0) / 2), ((tx1, -y1 - 0.875, 0), pi / 2, 0.875), ((tx0, -y1 - 0.875, 0), -pi / 2, 0.875)):
        with A.at(p, yaw=yw):
            g0 = min(float(gl(*A.world([u, 0, 0])[:2])) for u in (-half, 0, half))
            panel(A, rng, -half, half, g0 - 0.5, -0.10, "#A89B80", step=0.6)
            stones(A, rng, rubble(rng, -half, half, g0 - 0.35, -0.10, (0.58, 0.34)), warm=0.45, depth=0.055, lean=True, moss=lambda u, v: 0.4)
    A.add(K.Piece([(tx0, ty, -0.03), (tx1, ty, -0.03), (tx1, -y1, -0.03), (tx0, -y1, -0.03)], [(0, 1, 2, 3)]).box_uv(), "#9C9078", "plaster")
    stones(A, rng, rubble(rng, tx0, tx1 - 0.30, ty + 0.30, -y1, (0.66, 0.54), jit=0.25, bed=0.9), place=ground(-0.03), warm=0.6, depth=0.035, tilt=0.02, bevel=0.022, lean=True)
    blockrow(A, rng, (tx0, ty + 0.15, -0.12), (tx1, ty + 0.15, -0.12), 0.34, 0.16, warm=0.7)
    blockrow(A, rng, (tx1 - 0.15, ty + 0.3, -0.12), (tx1 - 0.15, -y1, -0.12), 0.34, 0.16, warm=0.7)
    gs = float(gl(tx0 - 2.0, -y1 - 0.9))
    ns = max(3, int(round(-gs / 0.18)))
    for i in range(ns):
        z, x = -(i + 1) * (-gs / ns) + 0.02, tx0 - 0.30 * i
        blockrow(A, rng, (x - 0.15 - 0.02, ty + 0.18, z - 0.30), (x - 0.15 - 0.02, -y1 - 0.02, z - 0.30), 0.36, 0.30, 0.62, warm=0.62)
    for i in range(ns):                                                          # 台阶外侧的矮墙，一级一级跌下去
        z, x = -(i + 1) * (-gs / ns) + 0.02, tx0 - 0.30 * i
        A.add(block(rng, 0.315, 0.26, 0.62, 0.03).move(x - 0.155, ty + 0.06, z + 0.20 - 0.31), stone_hex(rng, x, i, 0.62), "stone")
    bx0, bx1, by, bz = dx - 1.75, dx + 1.75, -y1 - 1.35, 2.56
    for x in (bx0 + 0.10, bx1 - 0.10):
        beam(A, rng, (x, by + 0.10, -0.02), (x, by + 0.10, bz - 0.16), 0.15, 0.15, OAK, up=(0, -1, 0), bevel=0.015)
        A.add(block(rng, 0.30, 0.30, 0.16, 0.03).move(x, by + 0.10, 0.06), "#C9BC9D", "stone")
        for s in (-1, 1):
            if bx0 < x + s * 0.5 < bx1:
                beam(A, rng, (x, by + 0.10, bz - 0.78), (x + s * 0.55, by + 0.10, bz - 0.20), 0.08, 0.08, OAK, up=(0, -1, 0))
        beam(A, rng, (x, by + 0.10, bz - 0.72), (x, by + 0.68, bz - 0.20), 0.08, 0.08, OAK)
        helper("COL", "post%d" % (x > dx), coll, c=(x, by + 0.10, 1.2), size=(0.18, 0.18, 2.5))
    beam(A, rng, (bx0 - 0.12, by + 0.10, bz - 0.14), (bx1 + 0.12, by + 0.10, bz - 0.14), 0.13, 0.15, OAK, bevel=0.015)
    for x in np.linspace(bx0 + 0.06, bx1 - 0.06, 8):
        beam(A, rng, (x, -y1 + 0.05, bz - 0.075), (x, by - 0.14, bz - 0.075), 0.08, 0.11, OAK, lite=True)
    n = 7
    for i in range(n):
        y = by + (i + 0.5) * (-y1 - by) / n
        beam(A, rng, (bx0 - 0.04, y, bz), (bx1 + 0.04, y, bz), (-y1 - by) / n - 0.010, 0.04, PALE)
    rail(A, rng, coll, "f", (bx0 + 0.04, by + 0.06, bz + 0.02), (bx1 - 0.04, by + 0.06, bz + 0.02))
    rail(A, rng, coll, "l", (bx0 + 0.04, by + 0.06, bz + 0.02), (bx0 + 0.04, -y1 - 0.02, bz + 0.02), posts=False)
    rail(A, rng, coll, "r", (bx1 - 0.04, -y1 - 0.02, bz + 0.02), (bx1 - 0.04, by + 0.06, bz + 0.02), posts=False)
    for u in (dx - 0.95, dx + 0.95):                                             # 栏杆外挂花箱
        with A.at((u, by + 0.01, bz + 0.62)):
            boards(A, rng, -0.50, 0.50, 0.0, 0.18, 0.24, OAK, w=0.19, vertical=False)
            for s in (-1, 1):
                beam(A, rng, (s * 0.50, -0.24, 0.09), (s * 0.50, -0.02, 0.09), 0.03, 0.18, OAK)
            posy(PL, rng, A, [(q, -0.13, 0.18) for q in np.linspace(-0.40, 0.40, 5)], 0.14, ["#E86E8A", "#F6C5CB", "#F4F0E2"], leaves=12, blooms=6)
            for q in np.linspace(-0.45, 0.45, 20):
                PL.leaves(rng, [A.world((q, -0.26, 0.12 - rng.uniform(0, 0.42)))], [A.world((0, -1, 0)) - A.world((0, 0, 0))], 0.10, pal(rng, GREENS, 1), sway=0.04, droop=1.0)
    lantern(A, rng, coll, "terrace", (dx + 0.95, by + 0.35, bz - 0.14), 1.0)
    bench(A, rng, coll, "terrace", (0.75, -y1 - 0.30, 0.0), 0.0, 1.25)
    pot(A, PL, rng, (dx - 0.85, -y1 - 0.30, 0.0), 0.20, 0.34, flowers=["#7E8FD0", "#A9B3E4", "#F4F0E2"])
    pot(A, PL, rng, (tx1 - 0.30, ty + 0.34, 0.03), 0.19, 0.32, flowers=["#F2C14E", "#F6D77A"])
    sack(A, rng, (-2.05, -y1 - 0.35, 0.0), 0.72, 0.26)
    sack(A, rng, (-2.50, -y1 - 0.42, 0.0), 0.62, 0.24)

    # ---- 屋面：四坡石板瓦 + 吊粮的老虎窗
    lx, lw, ly = dx, 0.86, -y1 - 0.78                                            # 老虎窗中线、半宽、正面 y
    inside = lambda u, q: abs(u - lx) < lw - 0.06 and q < 2.0
    for s in (RF, RB, RR, RL):
        shell(R, rng, s, 0.0, -0.08)
    BIG = dict(w=(0.32, 0.56), expo=0.31, L=0.47)
    slates(R, rng, RF, SL, gap=inside, **BIG)
    for s in (RB, RR, RL):
        slates(R, rng, s, SL, **BIG)
    qs = np.linspace(0, b, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ridge_tiles(R, rng, [(sx * (a - q), sy * (b - q), zq(q) + 0.03) for q in qs], ["#8D979A", "#7F8B90", "#98988D"], r=0.115, L=0.42, mortar=None)
    ridge_tiles(R, rng, [(x, 0, zq(b) + 0.04) for x in np.linspace(-(a - b) - 0.06, a - b + 0.06, 5)], ["#8D979A", "#7F8B90"], r=0.15, L=0.40, mortar=None)
    for s, n in ((RF, 13), (RB, 13), (RR, 10), (RL, 10)):
        rafters(R, rng, s, n, w=0.09, t=0.12, L=0.66, off=-0.145, inset=0.70)
    for p, q in (((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b))):    # 檐口封板
        beam(R, rng, (p[0] * 0.995, p[1] * 0.995, z0 - 0.03), (q[0] * 0.995, q[1] * 0.995, z0 - 0.03), 0.05, 0.12, OLD, segs=3)
    for sx in (-1, 1):
        with R.at((lx + sx * lw, 0, 0), yaw=sx * pi / 2):
            u0, u1 = (ly, -1.55) if sx > 0 else (1.55, -ly)
            boards(R, rng, u0, u1, 4.36, 5.80, 0.0, OLD, w=0.21)
    top = lambda u: 5.80 + 0.78 * (lw + 0.02 - abs(u)) - 0.03
    with R.at((lx, ly, 0)):
        panel(R, rng, -lw, lw, 4.36, 6.6, "#6E5B49", "wood", holes=[(-0.34, 0.34, 4.86, 5.72)], top=lambda u: 5.80 + 0.78 * (lw - np.abs(u)), extra=(0.0,), step=0.9, d=-0.015)
        e = np.linspace(-lw, lw, 10)
        for u, v in zip(e[:-1], e[1:]):
            m = (u + v) / 2
            if abs(m) < 0.36:
                beam(R, rng, (m, -0.012, 4.32), (m, -0.012, 4.84), v - u - 0.01, 0.035, OLD, up=(0, -1, 0))
                beam(R, rng, (m, -0.012, 5.74), (m, -0.012, top(m)), v - u - 0.01, 0.035, OLD, up=(0, -1, 0))
            else:
                beam(R, rng, (m, -0.012, 4.32), (m, -0.012, top(m)), v - u - 0.01, 0.035, OLD, up=(0, -1, 0))
        window(R, rng, coll, "hatch", 0.0, 4.86, 0.68, 0.86, WOODRED, lintel=None, sill=False, curtain=None, ang=0.75)
        beam(R, rng, (-lw - 0.06, -0.05, 4.84), (lw + 0.06, -0.05, 4.84), 0.10, 0.07, OAK, up=(0, -1, 0))
    n = 4
    for i in range(n):
        y = ly + (i + 0.5) * 0.80 / n
        beam(R, rng, (lx - lw, y, 4.34), (lx + lw, y, 4.34), 0.80 / n - 0.01, 0.045, OLD)
    for sx in (-1, 1):
        beam(R, rng, (lx + sx * (lw - 0.08), -y1 + 0.1, 4.27), (lx + sx * (lw - 0.08), ly - 0.10, 4.27), 0.12, 0.14, OAK)
        beam(R, rng, (lx + sx * (lw - 0.08), -y1 - 0.04, 3.72), (lx + sx * (lw - 0.08), ly + 0.10, 4.20), 0.09, 0.09, OAK)
    hy, yc, hw = 1.72, -2.62, lw + 0.27
    LR = Slope(lambda u, q: np.array([lx + hw - q, yc + u, 5.60 + 0.78 * q]), lambda q: hy, hw)
    LL = Slope(lambda u, q: np.array([lx - hw + q, yc - u, 5.60 + 0.78 * q]), lambda q: hy, hw)
    for s in (LR, LL):
        shell(R, rng, s, 0.0, -0.05, nu=4, nq=2)
        slates(R, rng, s, SL, w=(0.22, 0.38), expo=0.25, L=0.40, moss=0.2)
        P = [s.f((-1 if s is LR else 1) * (hy - 0.03), q) - (0, 0, 0.05) for q in (0, hw)]
        beam(R, rng, P[0], P[1], 0.05, 0.18, WOODRED)
    ridge_tiles(R, rng, [(lx, y, 5.60 + 0.78 * hw + 0.03) for y in np.linspace(yc - hy - 0.03, -0.9, 5)], ["#8D979A", "#7F8B90"], r=0.12, L=0.4, mortar=None)
    beam(R, rng, (lx, -2.6, 6.16), (lx, ly - 0.92, 6.16), 0.13, 0.16, OAK, bevel=0.015)
    beam(R, rng, (lx, ly - 0.02, 5.90), (lx, ly - 0.50, 6.10), 0.07, 0.08, OAK)
    chimney(R, rng, coll, -2.35, 1.0, 5.4, 7.55, 0.58, 1)

    # 吊绳与粮袋：单独成件，随风晃
    Q = Asm()
    py = ly - 0.74
    Q.add(K.lathe([(0.03, -0.035), (0.13, -0.03), (0.10, 0), (0.13, 0.03), (0.03, 0.035)], 12).turn(0, pi / 2, 0).move(lx, py, 5.93), "#5E4A3A", "wood", True)
    Q.add(K.tube([(lx, py - 0.10, 5.93), (lx, py - 0.10, 4.0), (lx, py - 0.10, 2.18)], 0.014, 5), "#CDB98C", "cloth", True)
    Q.add(K.tube([(lx, py + 0.10, 5.93), (lx, py + 0.02, 4.4), (lx, -y1 - 1.20, 3.62)], 0.012, 5), "#CDB98C", "cloth", True)
    sack(Q, rng, (lx, py - 0.10, 1.52), 0.74, 0.25)
    set_sway(Q.done("AST_MillHoist", coll, occ=0), lambda v: np.clip((5.9 - v[:, 2]) / 4.4, 0, 1) ** 1.5 * 0.06)

    # ---- 水轮：上射式。水从槽口落到轮顶前侧，轮顶朝 -Y 转，即绕 +X 正转
    cx, wy, cz, Rw, ww = 5.12, 0.0, 1.55, 2.05, 0.96
    W_ = Asm()
    with W_.at((cx, wy, cz)):
        N = 24
        for sx in (-1, 1):
            x = sx * ww / 2
            for i in range(N):                                                   # 轮圈：两层错缝的弧板
                t0, t1 = i * K.TAU / N, (i + 1) * K.TAU / N
                for r_, w_, dd, o in ((Rw - 0.17, 0.34, 0.0, 0.0), (Rw - 0.10, 0.12, 0.035 * sx, 0.5)):
                    p, q = [np.array([x + dd, r_ * cos(t + o * K.TAU / N), r_ * sin(t + o * K.TAU / N)]) for t in (t0 - 0.004, t1 + 0.004)]
                    beam(W_, rng, p, q, 0.045, w_, WET if i % 3 else OLD, up=(p + q) * (0, 1, 1), lite=o > 0)
            for i in range(8):
                t = (i + 0.5) * K.TAU / 8
                beam(W_, rng, (x * 0.86, 0.10 * cos(t), 0.10 * sin(t)), (x * 0.94, (Rw - 0.28) * cos(t), (Rw - 0.28) * sin(t)), 0.10, 0.075, OLD, up=(1, 0, 0))
        for i in range(N):                                                       # 戽斗：底板 + 斜挡板
            t = i * K.TAU / N
            rad, tg_ = np.array([0, cos(t), sin(t)]), np.array([0, -sin(t), cos(t)])
            p = rad * (Rw - 0.02) + tg_ * -0.10
            q = rad * (Rw - 0.31) + tg_ * 0.06
            m = (p + q) / 2
            beam(W_, rng, m - (ww / 2 - 0.01, 0, 0), m + (ww / 2 - 0.01, 0, 0), np.linalg.norm(p - q), 0.035, WET, up=np.cross(p - q, (1, 0, 0)), lite=True)
            m = rad * (Rw - 0.33) + tg_ * (Rw * pi / N)
            beam(W_, rng, m - (ww / 2 - 0.01, 0, 0), m + (ww / 2 - 0.01, 0, 0), 2 * pi * (Rw - 0.33) / N, 0.03, WET, up=rad, lite=True)
        W_.add(K.tube([(-1.30, 0, 0), (-0.55, 0, 0), (0.55, 0, 0), (1.12, 0, 0)], [0.12, 0.15, 0.15, 0.10], 10, rng, 0.02), "#6E5540", "wood", True)
        for x in (-0.42, 0.42):
            W_.add(K.lathe([(0.14, -0.05), (0.25, -0.05), (0.25, 0.05), (0.14, 0.05)], 12).turn(0, pi / 2, 0).move(x, 0, 0), "#5D5348", "iron")
    ob = W_.done("WHEEL_main", coll, origin=(cx, wy, cz), occ=0.6)
    ob["spin"], ob["axis"] = 0.5, "x"
    helper("COL", "wheel", coll, c=(cx, wy, cz + 0.1), size=(ww + 0.1, 2 * Rw * 0.94, 2 * Rw))
    # 轮坑：石池，池水没过轮底一点；外侧石墩托住轮轴
    zp, zr, ox, py0, py1 = -0.40, -0.22, 6.42, -2.62, 1.45
    with A.at((ox, (py0 + py1) / 2, 0), yaw=pi / 2):
        h_ = (py1 - py0) / 2
        g0 = min(float(gl(ox, y)) for y in (py0, 0, py1))
        stones(A, rng, rubble(rng, -h_, h_, g0 - 0.35, zr - 0.04, (0.54, 0.31)), warm=0.4, depth=0.05, lean=True, moss=lambda u, v: 0.55)
        panel(A, rng, -h_, h_, g0 - 0.5, zr - 0.04, "#8F8A70", step=0.6)
    with A.at(((x1 + ox) / 2, py0, 0)):
        h_ = (ox - x1) / 2
        g0 = min(float(gl(x, py0)) for x in (x1, ox))
        stones(A, rng, rubble(rng, -h_, h_, g0 - 0.35, zr - 0.04, (0.50, 0.30), holes=[(-0.62, 0.52, zp - 0.12, 1.0)]), warm=0.4, depth=0.05, lean=True, moss=lambda u, v: 0.6)
        panel(A, rng, -h_, h_, g0 - 0.5, zr - 0.04, "#8F8A70", step=0.6, holes=[(-0.62, 0.52, zp - 0.12, 1.0)])
    blockrow(A, rng, (ox - 0.16, py0, zr - 0.12), (ox - 0.16, py1, zr - 0.12), 0.38, 0.17, warm=0.45)
    blockrow(A, rng, (x1 + 0.05, py1 + 0.10, zr - 0.12), (ox, py1 + 0.10, zr - 0.12), 0.40, 0.20, warm=0.45)
    for u0, u1 in ((x1 + 0.05, 4.56), (5.78, ox)):
        blockrow(A, rng, (u0, py0 + 0.10, zr - 0.12), (u1, py0 + 0.10, zr - 0.12), 0.38, 0.17, 0.5, warm=0.45)
    for i, z in enumerate(np.arange(-0.9, 1.30, 0.31)):                          # 轴墩
        A.add(block(rng, 0.44, 0.74 - 0.05 * i, 0.30, 0.03).move(6.16, 0, z + 0.155), stone_hex(rng, 6, z, 0.5), "stone")
    beam(A, rng, (6.16, -0.24, 1.36), (6.16, 0.24, 1.36), 0.36, 0.14, OAK)
    helper("COL", "pier", coll, c=(6.16, 0, 0.2), size=(0.5, 0.75, 2.3))
    helper("COL", "basin", coll, c=(ox - 0.16, (py0 + py1) / 2, zr - 0.9), size=(0.4, py1 - py0, 1.8))
    helper("COL", "basinF", coll, c=((x1 + ox) / 2, py0 + 0.1, zp - 0.95), size=(ox - x1, 0.4, 1.8))

    # ---- 架空木水槽：从坡上的泉池引到轮顶，跨过屋后的小路（槽底离路面 ≥ 2 m）
    fx, fy0, fy1 = cx, 0.12, 25.2
    bed = lambda y: 3.71 + 0.010 * (y - fy0)
    n = 8
    for i in range(n):
        ya, yb = fy0 + (fy1 - fy0) * i / n, fy0 + (fy1 - fy0) * (i + 1) / n
        beam(A, rng, (fx, ya - 0.03, bed(ya) - 0.025), (fx, yb + 0.03, bed(yb) - 0.025), 0.66, 0.05, OLD, segs=2)
        for s in (-1, 1):
            beam(A, rng, (fx + s * 0.315, ya - rng.uniform(0, 0.05), bed(ya) + 0.13), (fx + s * 0.315, yb + rng.uniform(0, 0.05), bed(yb) + 0.13), 0.05, 0.34, OLD if (i + s) % 3 else WET, segs=2)
        for y in (ya + 0.15, (ya + yb) / 2):                                     # 卡箍：横档 + 两根立木
            beam(A, rng, (fx - 0.46, y, bed(y) + 0.335), (fx + 0.46, y, bed(y) + 0.335), 0.08, 0.055, OAK)
            beam(A, rng, (fx - 0.46, y, bed(y) - 0.085), (fx + 0.46, y, bed(y) - 0.085), 0.10, 0.07, OAK, lite=True)
            for s in (-1, 1):
                beam(A, rng, (fx + s * 0.375, y, bed(y) - 0.13), (fx + s * 0.375, y, bed(y) + 0.40), 0.066, 0.066, OAK, up=(0, -1, 0))
    path = [(-1.2, 10.7), (9.5, 11.9)]                                            # 屋后小路在 X = fx 处的 y，支架让开它
    yp = path[0][1] + (fx - path[0][0]) / (path[1][0] - path[0][0]) * (path[1][1] - path[0][1])
    ys = [2.9, 6.0, yp - 1.75, yp + 1.75, 16.4, 19.6, 22.6]
    for i, y in enumerate(ys):
        zt = bed(y) - 0.12
        if zt - float(gl(fx, y)) < 1.1:                                          # 离地近的地方不支架子，垫一摞石头
            g = float(gl(fx, y))
            for k in range(2):
                A.add(block(rng, 0.92 - 0.14 * k, 0.46, (zt - g + 0.3) / 2, 0.04).move(fx, y, g - 0.3 + (k + 0.5) * (zt - g + 0.3) / 2), stone_hex(rng, y, k, 0.5), "stone")
            continue
        for s in (-1, 1):
            g = float(gl(fx + s * 0.75, y))
            beam(A, rng, (fx + s * (0.36 + 0.13 * (zt - g)), y, g - 0.45), (fx + s * 0.34, y, zt), 0.14, 0.14, OAK, up=(0, -1, 0), bevel=0.014)
            A.add(block(rng, 0.36, 0.36, 0.30, 0.04).move(fx + s * (0.36 + 0.13 * (zt - g)), y, g + 0.02), stone_hex(rng, y, s, 0.5), "stone")
            helper("COL", "trestle%d%d" % (i, s > 0), coll, c=(fx + s * (0.36 + 0.065 * (zt - g)), y, (zt + g) / 2), size=(0.24, 0.2, zt - g))
        g = float(gl(fx, y))
        if zt - g > 1.2:
            m = g + 0.45 * (zt - g)
            beam(A, rng, (fx - 0.62, y - 0.09, m), (fx + 0.62, y - 0.09, m), 0.09, 0.06, OAK, up=(0, -1, 0))
            beam(A, rng, (fx - 0.40, y - 0.10, m + 0.05), (fx + 0.36, y - 0.10, zt - 0.12), 0.08, 0.05, OAK, up=(0, -1, 0))
        for d in (-1, 1):                                                        # 顺槽方向的斜撑
            if zt - g > 1.4:
                beam(A, rng, (fx, y, zt - 0.62), (fx, y + d * 0.62, zt + 0.02), 0.08, 0.08, OAK, lite=True)
        if zt - g > 1.4:
            beam(A, rng, (fx, y, zt - 0.72), (fx, y, zt), 0.10, 0.10, OAK, up=(0, -1, 0))
    beam(A, rng, (x1 - 0.1, 0.30, bed(0.3) - 0.17), (fx + 0.5, 0.30, bed(0.3) - 0.17), 0.12, 0.13, OAK)
    beam(A, rng, (x1, 0.30, bed(0.3) - 0.95), (fx - 0.1, 0.30, bed(0.3) - 0.24), 0.10, 0.10, OAK)
    helper("COL", "flume", coll, c=(fx, (fy0 + fy1) / 2, bed(12.6) + 0.10), size=(0.74, fy1 - fy0, 0.5))
    helper("WALK", "flume", coll, V=[(fx - 0.36, fy0, bed(fy0) + 0.36), (fx + 0.36, fy0, bed(fy0) + 0.36), (fx + 0.36, fy1, bed(fy1) + 0.36), (fx - 0.36, fy1, bed(fy1) + 0.36)], F=[(0, 1, 2, 3)])

    # ---- 水：槽水、落水、池水、出水小溪
    WA, WF, WT_ = Asm(), Asm(), Asm()
    yy = np.linspace(fy1 + 0.9, fy0 - 0.02, 40)
    ribbon(WA, np.column_stack([np.full(40, fx), yy, bed(yy) + 0.13]), 0.60, "water")
    t = np.linspace(0, 1, 9)
    ribbon(WF, np.column_stack([np.full(9, fx), fy0 - 0.02 - 0.62 * t, bed(fy0) + 0.13 - 0.62 * t ** 2]), np.linspace(0.60, 0.74, 9), "fall", side=(1, 0, 0), nx=3, crown=0.03)
    for x, w_, a0, dy in ((-0.34, 0.20, 0.55, 0.02), (-0.20, 0.30, 0.10, 0.05), (0.02, 0.22, 0.75, 0.03), (0.14, 0.34, -0.10, 0.07), (0.35, 0.20, 0.40, 0.04), (0.02, 0.62, -0.42, 0.10)):
        t = np.linspace(0, 1, 11)                                                # 戽斗里漏下来的水帘：先贴着轮缘滑，过了最外点就垂直落
        z = cz + Rw * sin(a0) - (cz + Rw * sin(a0) - zp - 0.02) * t ** 1.5
        edge = np.sqrt(np.maximum((Rw + 0.02) ** 2 - (z - cz) ** 2, 0))
        yy = -np.maximum.accumulate(edge) - dy * t
        w_t = w_ * np.minimum(1, 0.12 + 3.2 * t) * (1 + 0.25 * t)
        ribbon(WF, np.column_stack([cx + x + 0.03 * np.sin(5 * t + x * 9), yy, z]), w_t, "fall", side=(1, 0, 0), nx=2)
    WT_.add(K.sheet(lambda u, v: np.column_stack([x1 + 0.02 + u * (ox - x1 - 0.1), py1 - v * (py1 - py0), np.full(len(u), zp)]), 6, 10, 2.4, 4.0, flip=True), "#62ABD2", "water", True)
    foam(WT_, rng, (cx, -1.95), 0.85, 42, zp, 0.12, 0.7)
    foam(WT_, rng, (cx, py0 + 0.2), 0.5, 14, zp, 0.08, 0.5)
    way = np.array([(5.16, py0 - 0.62), (5.30, -4.2), (6.1, -6.0), (7.7, -7.9), (9.2, -9.9), (11.0, -11.6), (12.7, -13.3), (14.2, -15.0)])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    q = np.linspace(0, s[-1], 60)
    C = np.column_stack([np.interp(q, s, way[:, 0]), np.interp(q, s, way[:, 1])])
    for _ in range(4):
        C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
    wd = np.interp(q, [0, 1.2, 6, s[-1]], [1.25, 0.95, 1.05, 1.7]) * (1 + 0.10 * np.sin(q * 2.1))
    d = K.unit(np.gradient(C, axis=0))
    nrm = np.column_stack([d[:, 1], -d[:, 0]])
    zg = np.max([gl(C[:, 0] + nrm[:, 0] * e * wd, C[:, 1] + nrm[:, 1] * e * wd) for e in (-0.5, -0.25, 0, 0.25, 0.5)], axis=0) + 0.09
    zg = np.minimum.accumulate(zg)
    ribbon(WT_, np.column_stack([C, zg]), wd, "water", nx=3)
    t = np.linspace(0, 1, 9)                                                     # 池口的小瀑布
    ribbon(WT_, np.column_stack([np.full(9, 5.16), py0 + 0.24 - 0.86 * t, zp + 0.005 - (zp - zg[0] + 0.02) * t ** 2.1]), np.linspace(1.12, 1.24, 9), "fall", side=(1, 0, 0), nx=3)
    foam(WT_, rng, C[0] + (0, 0.02), 0.62, 34, zg[0], 0.11, 0.6)
    for i in (18, 27, 38, 49):
        foam(WT_, rng, C[i], 0.42, 7, zg[i], 0.07)
    WA.done("WATER_flume", coll, occ=0)
    WF.done("WATER_fall", coll, occ=0)
    WT_.done("WATER_tail", coll, occ=0)
    wl = float(SITE.water(-18, 78)) - spot("mill")["z"]
    for i in range(3, 62):                                                       # 溪边的石头和水草，盖住水带的边
        if float(gl(*C[i])) < wl - 0.3:
            break
        for e in (-1, 1):
            if rng.random() < 0.62:
                p = C[i] + nrm[i] * e * (wd[i] / 2 + rng.uniform(-0.02, 0.16)) + d[i] * rng.uniform(-0.1, 0.1)
                boulder(A, rng, (*p, float(gl(*p)) + 0.04), rng.uniform(0.24, 0.50), 0.45, 0.7, n=1)
            if rng.random() < 0.6:
                p = C[i] + nrm[i] * e * (wd[i] / 2 + rng.uniform(0.15, 0.45))
                PL.tuft(rng, np.array([*p, float(gl(*p)) - 0.03]), rng.uniform(0.25, 0.45), 6, ["#6BAC27", "#5F9E2A", "#86BE3F"], w=0.028)
                if rng.random() < 0.4:
                    PL.bloom(rng, np.array([*p, float(gl(*p)) + rng.uniform(0.25, 0.36)]), (0, -0.3, 1), 0.055, ["#F6F2E4", "#F2C14E", "#8FA0DC", "#EFA9B8"][rng.integers(4)], sway=0.05)
    # 泉池：槽头的一圈石头，水面和槽水齐平
    cy, zs = fy1 + 1.25, bed(fy1) + 0.13
    t = np.arange(14) * K.TAU / 14
    A.add(K.Piece(np.column_stack([fx + 1.05 * np.cos(t), cy + 1.0 * np.sin(t), np.full(14, zs)]), [tuple(range(14))]).box_uv(), "#6FBBD6", "plaster")
    for i, w_ in enumerate(t + 0.1):
        if abs(math.remainder(w_ + pi / 2, K.TAU)) < 0.32:
            continue
        p = (fx + 1.18 * cos(w_), cy + 1.12 * sin(w_))
        g = float(gl(*p))
        boulder(A, rng, (*p, (zs + g) / 2 + 0.02), max(0.50, (zs - g) * 1.5), 0.45, 0.8)
        PL.tuft(rng, np.array([fx + 1.55 * cos(w_), cy + 1.5 * sin(w_), g]), 0.45, 7, ["#6BAC27", "#5F9E2A", "#86BE3F"], w=0.03)
        PL.bloom(rng, np.array([fx + 1.5 * cos(w_), cy + 1.45 * sin(w_), g + 0.42]), (0, -0.3, 1), 0.06, ["#F6F2E4", "#8FA0DC", "#EFA9B8"][i % 3], sway=0.05)
    skirt(PL, rng, gl, [(ox + rng.uniform(0.05, 0.3), y) for y in np.arange(py0, py1, 0.16)], 0.34, ["#F6F2E4", "#8FA0DC"])
    skirt(PL, rng, gl, [(fx + rng.uniform(-0.9, 0.9), y + rng.uniform(-0.3, 0.3)) for y in ys for _ in range(6)], 0.30, ["#F6F2E4", "#F2C14E"])

    # ---- 藤：左前角爬到二层窗边；槽板下垂着湿苔
    with A.at((0, -y1, 0)):
        climb(PL, rng, A, lambda u, v: min(1, math.exp(-((u + 3.86 - 0.16 * max(v, 0) ** 0.8 * 0.35) / 0.30) ** 2) * (v < 3.6) + 0.95 * math.exp(-(((u + 3.0) / 0.95) ** 2 + ((v - 2.42) / 0.26) ** 2))), (-x1, -1.9, -1.2, 4.0), 560, ["#5F9A3A", "#6FA83F", "#558C3A", "#7DB346"], size=0.16)
    with A.at((-x1, 0, 0), yaw=-pi / 2):
        climb(PL, rng, A, lambda u, v: min(1, math.exp(-(((u - 2.75 + 0.10 * v) / 0.85) ** 2 + ((v - 1.5) / 2.3) ** 4)) + 0.9 * math.exp(-(((u - 1.2) / 1.1) ** 2 + ((v - 2.45) / 0.30) ** 2))), (-0.6, y1, -1.2, 4.3), 840, ["#5F9A3A", "#6FA83F", "#558C3A", "#7DB346"], size=0.16, thick=0.26)
    m = 130
    y = rng.uniform(fy0, 9.0, m)
    e = rng.choice([-1, 1], m)
    PL.leaves(rng, np.column_stack([fx + e * 0.345, y, bed(y) - rng.uniform(0.02, 0.22, m)]), np.column_stack([e, 0 * y, 0 * y]), 0.15, pal(rng, ["#7FA24A", "#6C9340", "#90B056"], m), sway=0.02, droop=1.2, shape=SLIM)
    for p, q, o in (((-x1, -y1), (tx0 - 2.2, -y1), 0.1), ((tx1, -y1), (x1, -y1), 0.1), ((x1, y1), (-x1, y1), 0.12), ((-x1, y1), (-x1, -y1), 0.12), ((tx0, ty), (tx1, ty), 0.08)):
        skirt(PL, rng, gl, along(rng, p, q, 0.19, o), 0.30, ["#F6F2E4", "#F2C14E", "#EFA9B8"])

    # ---- 碰撞、可站面
    walls_col(coll, "main", -x1, x1, -y1, y1, -2.6, zw, t=0.46, gaps=gaps)
    helper("COL", "terrace", coll, c=((tx0 + tx1) / 2, -y1 - 0.875, -1.35), size=(tx1 - tx0, 1.75, 2.6))
    for n, s in (("roofF", RF), ("roofB", RB), ("roofR", RR), ("roofL", RL), ("dormerR", LR), ("dormerL", LL)):
        walk_slope(coll, n, s)
    q4 = lambda x0_, x1_, y0_, y1_, z: [(x0_, y0_, z), (x1_, y0_, z), (x1_, y1_, z), (x0_, y1_, z)]
    helper("WALK", "floor", coll, V=q4(-x1 + 0.4, x1 - 0.4, -y1 + 0.4, y1 - 0.4, 0.03), F=[(0, 1, 2, 3)])
    helper("WALK", "sill", coll, V=q4(dx - 0.5, dx + 0.5, -y1 - 0.1, -y1 + 0.45, 0.03), F=[(0, 1, 2, 3)])
    helper("WALK", "terrace", coll, V=q4(tx0, tx1, ty, -y1, 0.02), F=[(0, 1, 2, 3)])
    xe = tx0 - 0.30 * ns
    helper("WALK", "steps", coll, V=[(xe - 0.25, ty + 0.2, gs - 0.06), (tx0, ty + 0.2, 0.02), (tx0, -y1, 0.02), (xe - 0.25, -y1, gs - 0.06)], F=[(0, 1, 2, 3)])
    zb_ = float(gl(0.8, y1 + 1.1))
    helper("WALK", "back", coll, V=[(0.2, y1 - 0.45, 0.03), (1.4, y1 - 0.45, 0.03), (1.4, y1 + 0.25, 0.03), (0.2, y1 + 0.25, 0.03), (1.5, y1 + 1.2, zb_ - 0.03), (0.1, y1 + 1.2, zb_ - 0.03)], F=[(0, 1, 2, 3), (3, 2, 4, 5)])
    helper("WALK", "balcony", coll, V=q4(bx0, bx1, by, -y1, bz + 0.03), F=[(0, 1, 2, 3)])
    helper("WALK", "upper", coll, V=q4(ux0, ux1, -y1 - 0.1, uy1, 2.64), F=[(0, 1, 2, 3)])
    helper("CLEAR", "house", coll, pts=[(-1.9, 0, 3.5), (1.9, 0, 3.5), (-1.8, ty + 0.9, 1.3), (0.4, ty + 0.9, 1.3), (tx0 - 1.0, ty + 0.9, 1.1), (5.3, -1.6, 1.2), (5.3, 0.4, 1.2), (fx, cy, 1.5)])
    helper("CLEAR", "stream", coll, pts=[(*C[i], wd[i] / 2 + 0.12) for i in range(0, 60, 3)])
    body = A.done("AST_Mill", coll, others=(tg,))
    R.done("AST_MillRoof", coll, others=(body,), strength=0.8)
    PL.done("PLANT_Mill", coll)


# ============================================================================ 石拱桥
def bridge(coll):
    rng = np.random.default_rng(1303)
    br = spot("bridge")
    gl, tg = terrain(br, 24.0)
    A, D, PL = Asm(), Asm(), Plant()
    L, za, zb, rise = br["span"] / 2 + 3.2, br["za"] - br["water"], br["zb"] - br["water"], 1.78
    w0, wo = 1.30, 1.64                                                          # 桥面净半宽、外墙面
    deck = lambda x: za + (zb - za) * (np.clip(x, -L, L) + L) / (2 * L) + rise * (0.5 + 0.5 * np.cos(pi * np.clip(x, -L, L) / L))
    flare = lambda x: 0.42 * K.smoothstep(L - 2.4, L + 0.2, np.abs(x))           # 两头像喇叭口一样张开
    cross = [(float(gl(sx * L, 1.6)) - float(gl(sx * L, -1.6))) / 3.2 for sx in (-1, 1)]         # 两岸横坡：桥头顺着它歪一点，不被草坡埋掉一半
    tilt = lambda x: np.where(np.asarray(x) < 0, cross[0], cross[1]) * K.smoothstep(L - 3.4, L, np.abs(x))
    a_, top = br["span"] / 2 - 0.42, float(deck(0.0)) - 0.74                     # 拱脚半跨、拱顶净高
    rise_ = top + 0.25
    Rc = (a_ * a_ + rise_ * rise_) / (2 * rise_)
    cz, dv = top - Rc, 0.50                                                      # 圆心高、拱石厚

    # ---- 拱石：一圈放射排列，四块拼满桥宽，外缘一长一短
    tm = math.acos(min(0.999, (-0.62 - cz) / Rc))
    n = 27
    for i in range(n):
        t = -tm + 2 * tm * (i + 0.5) / n
        key = i == n // 2
        ys = [-wo - 0.07, -wo + (0.62 if i % 2 else 0.88), 0.18 if i % 2 else -0.15, wo - (0.88 if i % 2 else 0.62), wo + 0.07]
        for j in range(4):
            face = j in (0, 3)
            d_ = dv * (1.22 if key and face else rng.uniform(0.94, 1.08) if face else 0.9)
            q = block(rng, 2 * tm * Rc / n - 0.016, ys[j + 1] - ys[j] - 0.016, d_, 0.03 if face else 0.022, 0.010)
            q.V[:, 0] *= 1 + q.V[:, 2] / Rc                                      # 楔形：外宽内窄
            q.V[:, 1] *= 1.05 if key and face else 1
            z = Rc + d_ / 2
            q.turn(0, t, 0).move(z * sin(t), (ys[j] + ys[j + 1]) / 2, cz + z * cos(t))
            wet = np.clip(1 - (cz + Rc * cos(t)) / 0.7, 0, 1)
            c = stone_hex(rng, i * 0.4, j, 0.74, 0.04) * (1 - 0.42 * wet) + K.srgb("#7F8B5E") * 0.42 * wet
            A.add(q, c * (1.03 if key else 1), "stone")

    A.add(K.sheet(lambda u, v: np.column_stack([(Rc + 0.16) * np.sin((2 * u - 1) * tm), (2 * v - 1) * (wo - 0.05), cz + (Rc + 0.16) * np.cos((2 * u - 1) * tm)]), 24, 1, 12, 3.2, flip=True), "#8F8670", "stone", True)     # 垫在拱石缝后面，不漏光

    # ---- 两侧拱肩墙
    lim = L + 1.6
    for side in (-1, 1):
        def place(P, d, s=side):
            x = P[:, 0] * -s
            return np.column_stack([x, s * (wo - 0.02 + flare(x) + np.broadcast_to(d, len(P))), P[:, 1]])
        X_ = lambda u: -side * u
        Ro = Rc + dv + 0.02

        def cut(c):
            x, dx_ = X_(c[0]), 0.05
            g = (float(deck(x + dx_)) - float(deck(x - dx_))) / (2 * dx_) * -side
            m = K.unit(np.array([-g, 1.0]))
            out = [((c[0], float(deck(x) + tilt(x) * side * wo) - 0.10), m)]
            r_ = np.array([c[0], c[1] - cz])
            out.append((np.array([0, cz]) + K.unit(r_) * Ro, -K.unit(r_)))
            return out
        skip = lambda u, v: np.hypot(u, v - cz) < Ro - 0.02 or v > float(deck(X_(u)) + tilt(X_(u)) * side * wo) - 0.12 or v < float(gl(X_(u), side * (wo + 0.1))) - 0.45
        ps = rubble(rng, -lim, lim, -1.3, float(deck(0)) + 0.1, (0.52, 0.27), big=0.08, cut=cut, skip=skip)
        stones(A, rng, ps, place=place, warm=0.66, dark=0.06, depth=0.05, bevel=0.026, gap=0.010, tilt=0.07, lean=True, moss=lambda u, v: max(0, 0.75 - v * 0.8))

        def back(u, v, s=side):
            x = (2 * u - 1) * lim * -s
            ins = np.abs(x) < Rc + 0.2
            b = np.where(ins, cz + np.sqrt(np.maximum((Rc + 0.2) ** 2 - x * x, 0)), -1.6)
            b = np.maximum(b, -1.6)
            return np.column_stack([x, s * (wo - 0.025 + flare(x)), b + v * (deck(x) + tilt(x) * s * wo - b)])
        A.add(K.sheet(back, 40, 5, 2 * lim, 3.0), "#AFA287", "plaster", True)

    # ---- 桥面：卵石铺面，中间一条走得发亮的大石板
    def road(P, d):
        x = P[:, 0]
        y = P[:, 1] * (1 + flare(x) / w0)
        return np.column_stack([x, y, deck(x) + tilt(x) * y + np.broadcast_to(d, len(P)) + 0.02 - 0.03 * (P[:, 1] / w0) ** 2])
    D.add(K.sheet(lambda u, v: road(np.column_stack([(2 * u - 1) * (L + 2), (2 * v - 1) * (w0 + 0.2)]), -0.012), 44, 4, 2 * L + 4, 2.8), "#93906A", "plaster", True)
    ps = rubble(rng, -L - 1.5, L + 1.5, -w0 - 0.02, w0 + 0.02, (0.34, 0.27), jit=0.22, big=0.14, bed=1.0)
    stones(D, rng, ps, place=road, warm=0.62, dark=0.06, depth=0.034, bevel=0.034, gap=0.012, tilt=0.03, bulge=0.012, lean=True, moss=lambda u, v: max(0, (abs(v) - 0.85) * 0.9))

    # ---- 腰线石 + 护栏：顺着桥面弧线一块接一块
    m = 34
    xs = np.linspace(-L - 0.25, L + 0.25, m + 1)
    for side in (-1, 1):
        for i in range(m):
            for w_, h_, z_, o, j_, col in ((0.50, 0.13, -0.115, 0.03, 0.0, None), (0.30, 0.34, 0.02, 0.0, 0.5, None), (0.40, 0.15, 0.36, 0.0, 0.0, "cap")):
                e0, e1 = xs[i] + j_ * (xs[1] - xs[0]), xs[i + 1] + j_ * (xs[1] - xs[0])
                if e1 > L + 0.3:
                    continue
                p, q = [np.array([x, side * (w0 + 0.19 + o + float(flare(x))), float(deck(x) + tilt(x) * side * (w0 + 0.3)) + z_]) for x in (e0, e1)]
                R = K.frame(q - p)
                b = block(rng, np.linalg.norm(q - p) - 0.012, w_ * rng.uniform(0.95, 1.04), h_ * rng.uniform(0.93, 1.06), 0.034 if col else 0.024, 0.010)
                c = stone_hex(rng, xs[i], side * 2 + z_, 0.72, 0.03)
                A.add(K.Piece((b.V + (0, 0, h_ / 2)) @ R.T + (p + q) / 2, b.F, b.wear, b.uv), c * (1.04 if col else 1), "stone")
        for i in range(12):                                                      # 护栏碰撞盒：按弧线分段抬高
            e0, e1 = -L + 2 * L * i / 12, -L + 2 * L * (i + 1) / 12
            x = (e0 + e1) / 2
            y = side * (w0 + 0.19 + float(flare(x)))
            ztop = float(max(deck(e0), deck(e1), deck(x)) + tilt(x) * y) + 0.50
            helper("COL", "rail%d_%d" % (side > 0, i), coll, c=(x, y, ztop - 0.55), size=((e1 - e0) * 1.02, 0.36, 1.1), yaw=math.atan2(side * float(flare(e1) - flare(e0)), e1 - e0))
    # ---- 桥头石柱：对角两根点灯，另两根顶一个球石
    for sx in (-1, 1):
        for side in (-1, 1):
            x, y = sx * (L + 0.42), side * (w0 + 0.24 + float(flare(L + 0.4)))
            z = float(deck(x) + tilt(x) * y) - 0.65
            for i, h_ in enumerate((0.62, 0.42, 0.40, 0.38)):
                A.add(block(rng, 0.58 - 0.03 * i, 0.58 - 0.03 * i, h_ - 0.014, 0.035).move(x, y, z + h_ / 2), stone_hex(rng, x, y + i, 0.75, 0.03), "stone")
                z += h_
            A.add(block(rng, 0.68, 0.68, 0.12, 0.03).move(x, y, z + 0.06), "#D3C6A6", "stone")
            helper("COL", "pillar%d%d" % (sx > 0, side > 0), coll, c=(x, y, z - 0.8), size=(0.58, 0.58, 1.8))
            if sx * side > 0:
                z += 0.12
                A.add(block(rng, 0.36, 0.36, 0.10, 0.02).move(x, y, z + 0.05), "#C9BC9D", "stone")          # 石灯：座、四柱、纸面、出檐石顶
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    A.add(block(rng, 0.075, 0.075, 0.36, 0.012, 0.004).move(x + a * 0.145, y + b * 0.145, z + 0.27), "#C4B697", "stone")
                g = 0.135
                V = [(x + a * g, y + b * g, z + c) for c in (0.10, 0.44) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                A.add(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(rng), "#FFF1CF", "lamp")
                A.add(K.lathe([(0.10, 0.44), (0.40, 0.45), (0.42, 0.50), (0.24, 0.62), (0.10, 0.72), (0.085, 0.76), (0.10, 0.82), (0.01, 0.90)], 4).turn(0, 0, pi / 4).move(x, y, z), "#BDB293", "stone")
                helper("MARK", "lantern_%s" % ("a" if sx < 0 else "b"), coll, p=(x, y, z + 0.27), props=dict(r=7.0))
            else:
                t = np.linspace(-1.25, pi / 2 - 0.02, 8)
                A.add(K.lathe([(0.225 * cos(k), 0.225 * sin(k)) for k in t], 12, rng, 0.018).move(x, y, z + 0.32), "#CDBF9E", "stone", True)
    # ---- 拱脚与岸边的护脚石
    for sx in (-1, 1):
        for i in range(13):
            y = rng.uniform(-2.7, 2.7)
            x = sx * (a_ + rng.uniform(-0.05, 0.75) + 0.10 * max(0, abs(y) - 1.6))
            if abs(y) < 1.7:
                x = sx * (a_ - rng.uniform(0.0, 0.28))
            g = float(gl(x, y))
            boulder(A, rng, (x, y, max(g, -0.32) + 0.10), rng.uniform(0.34, 0.72), 0.35, 0.8)
    # ---- 缝里的草和花、垂下来的藤
    G = ["#6BAC27", "#7DB838", "#5F9E2A", "#8CC24A"]
    FL = ["#F6F2E4", "#F2C14E", "#EFA9B8", "#8FA0DC", "#F6C5CB"]
    for side in (-1, 1):
        for x in np.sort(rng.uniform(-L - 0.6, L + 0.6, 120)):
            v = side * (w0 - abs(rng.normal(0, 0.07)) - 0.02)
            if K.perlin(np.array([x * 0.8]), np.array([side * 3.0]), 61)[0] < -0.12:
                continue
            p = road(np.array([[x, v]]), 0.01)[0]
            PL.tuft(rng, p, rng.uniform(0.10, 0.22), 4, G, w=0.016, sway=0.03)
            if rng.random() < 0.34:
                PL.bloom(rng, p + (0, -side * 0.02, rng.uniform(0.10, 0.18)), (0, -side * 0.2, 1), rng.uniform(0.030, 0.045), FL[rng.integers(5)], sway=0.03)
        for x in rng.uniform(-L, L, 26):                                         # 腰线石缝里钻出来的小草
            p = np.array([x, side * (wo + 0.10 + float(flare(x))), float(deck(x) + tilt(x) * side * wo) + rng.choice([-0.12, 0.02])])
            PL.tuft(rng, p, rng.uniform(0.10, 0.18), 3, G, w=0.015)
        for c, wd_, ln in ((-5.9, 0.75, 1.15), (4.7, 0.95, 1.35), (-2.7, 0.45, 0.62)) if side < 0 else ((5.6, 0.9, 1.2), (-4.4, 0.8, 1.05)):
            n_ = int(470 * wd_)
            x = c + rng.normal(0, wd_ * 0.5, n_)
            t = rng.random(n_) ** 1.3 * np.exp(-((x - c) / wd_) ** 2) * (0.75 + 0.35 * np.sin(x * 9))
            z = deck(x) + tilt(x) * side * wo + 0.50 - t * ln
            y = side * (wo + 0.06 + flare(x) + np.where(z > deck(x) - 0.02, -0.02, 0.05) + rng.uniform(0, 0.10, n_))
            top_ = t < 0.06
            y = np.where(top_, side * (w0 + 0.19 + flare(x) + rng.uniform(-0.16, 0.2, n_)), y)
            N = np.column_stack([0 * x, np.where(top_, 0.3, 1.0) * side, np.where(top_, 1.0, 0.45)])
            lump = K.perlin(x * 2.4, z * 2.4, 63)
            PL.leaves(rng, np.column_stack([x, y, z + 0.03 * top_]), N, 0.125, pal(rng, GREENS, n_) * (0.86 + 0.5 * np.clip(lump + 0.2, 0, 1))[:, None], occ=np.clip(0.3 - lump, 0, 0.4), sway=0.012 + 0.045 * t, droop=0.9)
            for k in rng.choice(n_, int(16 * wd_), replace=False):
                PL.bloom(rng, np.array([x[k], y[k] + side * 0.05, z[k] + 0.02]), N[k], rng.uniform(0.040, 0.06), ["#F6C5CB", "#F4F0E2", "#EC87A0"][rng.integers(3)], sway=0.03)
    for sx in (-1, 1):
        for side in (-1, 1):
            pts = [(sx * x, side * (wo + 0.12 + float(flare(x)) + rng.uniform(0, 0.35))) for x in np.arange(a_ + 0.2, L + 1.0, 0.13)]
            skirt(PL, rng, gl, [q for q in pts if float(gl(*q)) > 0.02], 0.36, FL, n=5, p_flower=0.32)

    # ---- 可站面：两端各多伸 2 m 埋进岸里
    xs = np.r_[-L - 2, np.linspace(-L, L, 25), L + 2]
    rows = [[(x, k * (w0 + 0.06 + float(flare(x))), float(deck(x) + tilt(x) * k * (w0 + 0.06 + float(flare(x)))) + 0.045) for k in (-1, 0, 1)] for x in xs]
    V, F = lathe_strip(rows)
    helper("WALK", "deck", coll, V=V, F=F)
    helper("CLEAR", "deck", coll, pts=[(s_ * x, 0.0, 1.55 + float(flare(x))) for s_ in (-1, 1) for x in (a_ + 0.9, L - 1.2, L + 0.1)])
    body = A.done("AST_Bridge", coll, others=(tg,))
    D.done("AST_BridgeDeck", coll, others=(body,), occ=0.5, strength=0.8)
    PL.done("PLANT_Bridge", coll)


# ============================================================================ 风车
def windmill(coll):
    rng = np.random.default_rng(1907)
    gl, tg = terrain(spot("windmill"), 24.0)
    A, C, PL = Asm(), Asm(), Plant()
    zt, zp, Rr = 7.35, 0.75, 3.0                                                 # 塔顶高、木平台高、弧长换算用的半径
    r = lambda z: 1.76 + 1.24 * np.abs(np.clip((zt - z) / zt, 0, None)) ** 1.55
    rx = lambda z: np.where(np.asarray(z, float) >= 0, r(np.maximum(z, 0)), 3.0 - 0.17 * np.asarray(z, float))

    def tower(P, d):
        t = P[:, 0] / Rr
        q = rx(P[:, 1]) + np.broadcast_to(d, len(P))
        return np.column_stack([q * np.sin(t), -q * np.cos(t), P[:, 1]])
    low = float(min(gl(3.2 * cos(t), 3.2 * sin(t)) for t in np.linspace(0, 6.28, 24)))

    # ---- 塔身开口：门、四扇小窗
    wins = [("w1", 62, 2.05, 0.62, 0.82), ("w2", -58, 3.55, 0.58, 0.78), ("w3", 24, 5.05, 0.56, 0.74), ("w4", 112, 4.75, 0.56, 0.74), ("w5", 178, 2.6, 0.60, 0.80), ("w6", -125, 5.0, 0.56, 0.74)]
    holes = []
    dw, dh = 1.02, 2.02
    for tag, deg, z, w, h in wins:
        with A.at((sin(math.radians(deg)) * (float(r(z)) + 0.02), -cos(math.radians(deg)) * (float(r(z)) + 0.02), 0), yaw=math.radians(deg)):
            window(A, rng, coll, tag, 0.0, z, w, h, None, lintel="wood", deep=0.24, curtain=None)
            for s in (-1, 1):                                                    # 窗两侧的框石
                for k in range(3):
                    A.add(block(rng, 0.26 if k % 2 else 0.18, 0.26, h / 3 - 0.012, 0.024).move(s * (w / 2 + (0.13 if k % 2 else 0.09)), 0.03, z + h * (k + 0.5) / 3), CHALK[rng.integers(6)], "stone")
        k = Rr / float(r(z + h / 2))
        c = math.radians(deg) * Rr
        c = math.remainder(c, 2 * pi * Rr)
        holes.append((c - w / 2 * k, c + w / 2 * k, z, z + h))
    k = Rr / float(r(zp + 1))
    holes.append((-dw / 2 * k, dw / 2 * k, zp, zp + dh))
    C0 = pi * Rr
    panel(A, rng, -C0, C0, low - 0.6, zt, "#B5A88C", holes=[(a, b, c, d) for a, b, c, d in holes if a > -C0 and b < C0] + [(a + 2 * C0, b + 2 * C0, c, d) for a, b, c, d in holes if a <= -C0] + [(a - 2 * C0, b - 2 * C0, c, d) for a, b, c, d in holes if b >= C0], step=0.55, place=tower)
    under = lambda u, v: v < float(gl(3.1 * sin(u / Rr), -3.1 * cos(u / Rr))) - 0.4
    ps = rubble(rng, -C0, C0, low - 0.45, 6.78, (0.64, 0.335), big=0.05, holes=holes, wrap=True, skip=under)
    stones(A, rng, ps, place=tower, col=CHALK, depth=0.062, bevel=0.034, gap=0.010, tilt=0.07, lean=True, moss=lambda u, v: max(0, 0.42 - (v - float(gl(3.1 * sin(u / Rr), -3.1 * cos(u / Rr)))) * 0.35))
    for z, n, h_, o in ((6.82, 26, 0.26, 0.10), (7.08, 28, 0.28, 0.17)):          # 塔顶两圈出挑石，托住木帽
        for i in range(n):
            t = K.TAU * (i + 0.5 * (n % 4 > 0)) / n
            q = float(r(z)) + o
            A.add(block(rng, K.TAU * q / n - 0.014, 0.42, h_ - 0.012, 0.028).turn(0, 0, t).move((q - 0.19) * sin(t), -(q - 0.19) * cos(t), z + h_ / 2), CHALK[rng.integers(7)], "stone")

    # ---- 门：拱石门框、门灯、门牌
    rd = float(r(zp)) + 0.02
    with A.at((0, -rd, zp)):
        for s in (-1, 1):
            for i in range(6):
                k = dh / 6
                A.add(block(rng, 0.32 if i % 2 else 0.22, 0.36, k - 0.012, 0.028).move(s * (dw / 2 + (0.16 if i % 2 else 0.11)), 0.10, k * (i + 0.5)), CHALK[rng.integers(6)], "stone")
            A.add(K.Piece([(s * dw / 2, 0.0, 0), (s * dw / 2, 0.52, 0), (s * dw / 2, 0.52, dh), (s * dw / 2, 0.0, dh)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(), "#CDBE9C", "plaster")
        for i in range(9):
            t = (i - 4) / 4 * 0.62
            A.add(block(rng, 0.17, 0.36, 0.32 + (0.06 if i == 4 else 0), 0.024, 0.006).turn(0, t, 0).move(1.10 * sin(t), 0.12, dh + 0.12 + 1.10 * cos(t) - 1.10), CHALK[rng.integers(6)], "stone")
        A.add(block(rng, dw + 0.02, 1.10, 0.14, 0.02).move(0, 0.42, -0.045), "#C9BC9D", "stone")
        beam(A, rng, (dw / 2 + 0.42, 0.10, 2.10), (dw / 2 + 0.42, -0.34, 2.16), 0.06, 0.06, OAK)
        lantern(A, rng, coll, "door", (dw / 2 + 0.42, -0.28, 2.12), 1.0)
    door(rng, coll, "main", (-dw / 2 + 0.02, -rd + 0.20, zp + 0.03), 0.0, dw - 0.04, dh - 0.04, ["#4B8F8C", "#458683", "#55999A"], glass=True)
    helper("MARK", "door_main", coll, p=(0, -rd - 0.5, zp + 0.03), props=dict(door="DOOR_main"))

    # ---- 塔里：木地板、主轴、齿盘、粮袋
    t = np.linspace(0, K.TAU, 25)
    ri, zi = 2.08, 3.0
    A.gain = INDOOR
    A.add(K.Piece(np.column_stack([ri * np.cos(t[:-1]), ri * np.sin(t[:-1]), np.full(24, zp + 0.02)]), [tuple(range(24))]).box_uv(), "#A98A66", "wood")
    A.add(K.Piece(np.column_stack([ri * np.cos(t[:-1]), ri * np.sin(t[:-1]), np.full(24, zi)]), [tuple(range(23, -1, -1))]).box_uv(), "#7E6B58", "wood")
    th0 = math.asin(dw / 2 / ri)
    A.add(K.sheet(lambda u, v: np.column_stack([ri * np.sin(th0 + u * (K.TAU - 2 * th0)), -ri * np.cos(th0 + u * (K.TAU - 2 * th0)), zp + v * (zi - zp)]), 26, 3, 15, 2.6, flip=True), "#D2C4A3", "plaster", True)
    A.add(K.sheet(lambda u, v: np.column_stack([ri * np.sin(-th0 + u * 2 * th0), -ri * np.cos(-th0 + u * 2 * th0), zp + dh + v * (zi - zp - dh)]), 2, 1, 1, 0.6, flip=True), "#D2C4A3", "plaster", True)
    A.add(K.tube([(0, 0.2, zp), (0, 0.2, 2.2), (0, 0.2, zi)], 0.17, 8), "#8F6A4A", "wood", True)
    A.add(K.lathe([(0.2, 2.42), (0.92, 2.44), (0.95, 2.51), (0.92, 2.58), (0.2, 2.58)], 16).move(0, 0.2, 0), "#9A7350", "wood")
    A.add(K.lathe([(0.02, zp + 0.55), (0.66, zp + 0.55), (0.70, zp + 0.60), (0.70, zp + 0.80), (0.02, zp + 0.82)], 16).move(0, 0.2, 0), "#C2B79D", "stone", True)
    A.add(K.lathe([(0.72, zp), (0.72, zp + 0.55), (0.02, zp + 0.55)], 12).move(0, 0.2, 0), "#8E6E50", "wood")
    for x, y, q in ((1.25, 0.95, 1.0), (1.50, 0.40, 0.9), (0.80, 1.45, 0.95)):
        sack(A, rng, (x, y, zp + 0.02), 0.8 * q, 0.28 * q)

    A.gain = 1.0

    # ---- 绕塔木平台
    ro, N = 4.50, 16
    pol = lambda t, q: np.array([q * sin(t), -q * cos(t)])                      # t 从正面（-Y）往 +X 量
    m = 72
    for i in range(m):                                                          # 辐射状铺板：里窄外宽
        t0, t1 = K.TAU * i / m, K.TAU * (i + 1) / m
        a, b, c, d = pol(t0 + 0.0022, 2.62), pol(t0 + 0.0014, ro + rng.uniform(-0.03, 0.05)), pol(t1 - 0.0014, ro + rng.uniform(-0.03, 0.05)), pol(t1 - 0.0022, 2.62)
        dz = rng.uniform(-0.006, 0.006)
        V = [(*q, zp + z + dz) for z in (-0.045, 0.0) for q in (a, b, c, d)]
        L_ = np.array([(0, 0), (1.8, 0), (1.8, 0.38), (0, 0.24)]) + rng.uniform(0, 5, 2)
        F = orient(V, [(4, 5, 6, 7), (0, 1, 2, 3), (1, 2, 6, 5)])
        A.add(K.Piece(V, F, [0, 0, 0.5], np.concatenate([L_, L_, L_])), K.srgb(PALE[rng.integers(3)]) * rng.normal(0.98, 0.05), "wood")
    gaps = {0, N - 4}                                                            # 0：正面台阶口；N-4：上坡一侧直接踏上来
    ang = [K.TAU * (i - 0.5) / N for i in range(N)]
    for i, t in enumerate(ang):
        p, q = pol(t, ro - 0.14), pol(t, 2.7)
        g = float(gl(*p))
        beam(A, rng, (*q, zp - 0.12), (*pol(t, ro + 0.06), zp - 0.12), 0.11, 0.15, OAK)
        if zp - g > 0.45:
            beam(A, rng, (*p, g - 0.35), (*p, zp - 0.04), 0.17, 0.17, OAK, up=(cos(t), sin(t), 0), bevel=0.016)
            A.add(block(rng, 0.40, 0.40, 0.34, 0.04).turn(0, 0, t).move(*p, g + 0.02), stone_hex(rng, t, 0, 0.6), "stone")
        if zp - g > 1.3:
            for s in (-1, 1):
                e = pol(t + s * 0.17, ro - 0.14)
                beam(A, rng, (*p, zp - 0.95), (*e, zp - 0.20), 0.09, 0.09, OAK, up=(sin(t), -cos(t), 0))
        beam(A, rng, (*p, zp - 0.05), (*p, zp + 1.06), 0.11, 0.11, OAK, up=(cos(t), sin(t), 0))
        e = pol(ang[(i + 1) % N], ro - 0.14)
        beam(A, rng, (*p, zp - 0.28), (*e, zp - 0.28), 0.10, 0.17, OAK)
        if i in gaps:
            continue
        beam(A, rng, (*p, zp + 0.98), (*e, zp + 0.98), 0.12, 0.07, OAK)
        for h_ in (0.34, 0.66):
            beam(A, rng, (*p, zp + h_), (*e, zp + h_), 0.05, 0.075, OAK)
        c = (p + e) / 2
        helper("COL", "rail%d" % i, coll, c=(*c, zp + 0.52), size=(np.linalg.norm(e - p), 0.10, 1.04), yaw=math.atan2(e[1] - p[1], e[0] - p[0]))
    # 台阶：从正面平台口沿 +X 方向斜下，落到下坡草地
    sy0, sy1, sx0 = -ro + 0.06, -ro - 1.06, 0.86
    for i in range(6):
        y = sy0 - 0.02 - (i + 0.5) * (sy0 - sy1) / 6
        beam(A, rng, (-0.88, y, zp - 0.022), (sx0 + 0.02, y, zp - 0.022), (sy0 - sy1) / 6 - 0.010, 0.045, PALE)
    sx1 = sx0 + 1.0
    while zp - float(gl(sx1, sy1)) > (sx1 - sx0) * 0.70 and sx1 < 9:
        sx1 += 0.05
    gz = float(gl(sx1, sy1))
    n = int(round((zp - gz) / 0.195))
    for i in range(n):
        x, z = sx0 + (sx1 - sx0) * (i + 0.6) / n, zp - (zp - gz) * (i + 1) / n
        beam(A, rng, (x, sy0 - 0.06, z), (x, sy1 + 0.02, z), 0.31, 0.05, PALE, up=(0, 0, 1))
    for y in (sy0 - 0.06, sy1 + 0.02):
        beam(A, rng, (sx0 - 0.15, y, zp - 0.12), (sx1 + 0.12, y, gz - 0.14), 0.07, 0.26, OAK)
    zs = lambda x: zp - (zp - gz) * (x - sx0) / (sx1 - sx0)
    for x in (sx0 + 0.05, (sx0 + sx1) / 2, sx1 - 0.1):
        beam(A, rng, (x, sy1, min(zs(x), float(gl(x, sy1))) - 0.3), (x, sy1, zs(x) + 1.0), 0.10, 0.10, OAK, up=(0, -1, 0))
        if x < sx1 - 0.5:
            beam(A, rng, (x, sy0 - 0.02, float(gl(x, sy0)) - 0.3), (x, sy0 - 0.02, zs(x) - 0.10), 0.10, 0.10, OAK, up=(0, -1, 0))
    for h_ in (0.50, 0.95):
        beam(A, rng, (sx0, sy1, zp + h_), (sx1 - 0.05, sy1, gz + h_), 0.06 if h_ < 0.9 else 0.10, 0.07, OAK)
        beam(A, rng, (-0.86, sy1, zp + h_), (sx0, sy1, zp + h_), 0.06 if h_ < 0.9 else 0.10, 0.07, OAK)
    beam(A, rng, (-0.84, sy1 + 0.02, float(gl(-0.84, sy1)) - 0.3), (-0.84, sy1 + 0.02, zp + 1.0), 0.10, 0.10, OAK, up=(0, -1, 0))
    for h_ in (0.50, 0.95):
        beam(A, rng, (-0.84, sy1, zp + h_), (-0.84, sy0 + 0.05, zp + h_), 0.06 if h_ < 0.9 else 0.10, 0.07, OAK)
    helper("COL", "railS1", coll, c=(0.0, sy1, zp + 0.5), size=(1.75, 0.1, 1.05))
    helper("COL", "railS2", coll, c=(-0.86, (sy0 + sy1) / 2, zp + 0.5), size=(0.1, sy0 - sy1, 1.05))
    A.add(block(rng, 0.70, 1.25, 0.20, 0.04).move(sx1 + 0.30, (sy0 + sy1) / 2, gz - 0.05), "#C6B897", "stone")
    # 上坡一侧的踏板
    tu = ang[N - 4] + pi / N
    with A.at((0, 0, 0), yaw=tu):
        g = float(gl(*pol(tu, ro + 0.95)))
        for i in range(5):
            x = -0.70 + 0.28 * (i + 0.5)
            beam(A, rng, (x, -ro + 0.10, zp - 0.02), (x, -ro - 1.05, g + 0.02), 0.27, 0.05, PALE)
    # 平台上的生活痕迹：粮袋、木箱、长凳、花盆
    for deg, q in ((-28, 3.35), (-36, 3.45), (-33, 3.95)):
        p = pol(math.radians(deg), q)
        sack(A, rng, (*p, zp), 0.70, 0.25)
    with A.at((*pol(math.radians(52), 3.10), zp), yaw=math.radians(52)):
        bench(A, rng, coll, "deck", (0, 0, 0), 0.0, 1.3)
    for deg, f in ((17, ["#F2C14E", "#F6D77A"]), (-17, ["#E0483A", "#EA6A4E"]), (80, ["#F2F0E6", "#F6C5CB"])):
        pot(A, PL, rng, (*pol(math.radians(deg), 3.12), zp), 0.19, 0.32, flowers=f)

    # ---- 木帽：船形弧顶，朝向谷口；前后山墙钉竖板
    cy = math.radians(38)
    prof = np.array([(2.12, 0.0), (2.13, 0.40), (1.98, 1.00), (1.60, 1.66), (1.00, 2.22), (0.40, 2.64), (0.0, 2.84)])
    pt = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]
    pt /= pt[-1]
    hy = 2.20

    def capf(side):
        def f(u, q):
            y = u * side
            w = np.interp(q, pt, prof[:, 0]) * (1 - 0.20 * (y / hy) ** 2)
            z = np.interp(q, pt, prof[:, 1]) * (1 - 0.05 * (y + hy) / hy) + 0.10 * (y / hy) ** 2 * q
            return np.array([side * w, y, z])
        return Slope(f, lambda q: hy, 1.0)
    SHAKE = ["#A8714C", "#9A6443", "#B57D55", "#8C5C40", "#AD7850"]
    with C.at((0, 0, zt - 0.02), yaw=cy):
        SR, SL_ = capf(1), capf(-1)
        for s in (SR, SL_):
            shell(C, rng, s, 0.0, -0.05, nu=8, nq=8)
            slates(C, rng, s, SHAKE, mossy="#8F9058", w=(0.20, 0.34), expo=0.27, L=0.44, th=0.028, mat="wood", moss=0.18, chip=0.03)
        ridge_tiles(C, rng, [SR.f(y, 1.0) + (0, 0, 0.03) for y in np.linspace(-hy - 0.05, hy + 0.05, 9)], ["#8C5C40", "#9A6443"], r=0.13, L=0.45, mortar=None)
        for y, yw in ((-hy + 0.10, 0.0), (hy - 0.10, pi)):
            wy = 1 - 0.20 * (y / hy) ** 2
            zk = (1 - 0.05 * (y + hy) / hy)
            topf = lambda u: np.interp(np.abs(u), prof[::-1, 0] * wy, prof[::-1, 1]) * zk + 0.02
            with C.at((0, y, 0), yaw=yw):
                V = [(sg * prof[k, 0] * wy, 0.05, prof[k, 1] * zk - 0.06) for sg, ks in ((-1, range(len(prof))), (1, range(len(prof) - 2, -1, -1))) for k in ks]
                C.add(K.Piece(V, [tuple(range(len(V) - 1, -1, -1))]).box_uv(), "#4E4034", "wood")          # 板缝后面衬一层，不透天
                e = np.linspace(-prof[0, 0] * wy + 0.05, prof[0, 0] * wy - 0.05, 18)
                for a, b in zip(e[:-1], e[1:]):
                    beam(C, rng, ((a + b) / 2, 0, -0.10), ((a + b) / 2, 0, float(topf((a + b) / 2))), b - a - 0.008, 0.05, ["#CFA974", "#C39C68", "#D8B583"], up=(0, -1, 0))
                P = [np.array([s * prof[k, 0] * wy, -0.07, prof[k, 1] * zk + 0.02]) for s in (-1,) for k in range(len(prof))] + [np.array([prof[k, 0] * wy, -0.07, prof[k, 1] * zk + 0.02]) for k in range(len(prof) - 2, -1, -1)]
                for a, b in zip(P[:-1], P[1:]):                                  # 弧形封檐板，漆成蓝绿
                    beam(C, rng, a, b + (b - a) * 0.03, 0.08, 0.20, TEAL, up=(0, 0, 1) if abs((b - a)[0]) > 0.1 else (1, 0, 0))
                beam(C, rng, (-prof[0, 0] * wy, -0.05, -0.05), (prof[0, 0] * wy, -0.05, -0.05), 0.12, 0.16, OAK)
                window(C, rng, coll, "cap%d" % (yw > 0), 0.0, 1.62 if yw == 0 else 0.75, 0.44, 0.46, None, lintel=None, sill=False, curtain=None, deep=-0.04)
        for s in (-1, 1):                                                        # 帽底圈梁
            P = [np.array([s * prof[0, 0] * (1 - 0.20 * (y / hy) ** 2) - s * 0.03, y, -0.03]) for y in np.linspace(-hy + 0.08, hy - 0.08, 6)]
            for a, b in zip(P[:-1], P[1:]):
                beam(C, rng, a, b, 0.12, 0.17, OAK)
        C.add(K.Piece([(-1.75, -hy, -0.05), (1.75, -hy, -0.05), (2.08, -0.8, -0.05), (2.08, 0.8, -0.05), (1.75, hy, -0.05), (-1.75, hy, -0.05), (-2.08, 0.8, -0.05), (-2.08, -0.8, -0.05)], [tuple(range(7, -1, -1))]).box_uv(), "#6F5A45", "wood")
        C.add(K.lathe([(0.30, -0.12), (0.36, -0.10), (0.36, 0.12), (0.26, 0.14)], 14).turn(pi / 2, 0, 0).move(0, -hy + 0.02, 1.18), "#7D6048", "wood", True)
        # 尾杆：从帽后斜撑到平台边，转帽对风用
        a, b = np.array([0, hy - 0.2, 0.30]), np.array([0, 4.16, zp + 0.62 - zt])
        beam(C, rng, a, b, 0.17, 0.17, OAK, segs=2, up=(1, 0, 0), bevel=0.016)
        for s in (-1, 1):
            beam(C, rng, (s * 1.72, hy - 0.9, -0.02), b + (s * 0.05, 0, 0.42), 0.11, 0.11, OAK, segs=2, up=(1, 0, 0))
        for i in range(8):                                                       # 绞盘轮
            t = K.TAU * i / 8
            beam(C, rng, b + (0.13, 0, 0), b + (0.13, 0.42 * cos(t), 0.42 * sin(t)), 0.04, 0.04, OAK)
            beam(C, rng, b + (0.13, 0.40 * cos(t), 0.40 * sin(t)), b + (0.13, 0.40 * cos(t + K.TAU / 8), 0.40 * sin(t + K.TAU / 8)), 0.05, 0.05, OAK, up=(1, 0, 0))
        # 帽顶风旗
        C.add(K.tube([(0, 0.4, 2.65), (0, 0.4, 3.95)], [0.035, 0.02], 6), "#5E4A3A", "wood", True)
        C.add(K.lathe([(0.02, 0), (0.09, 0.07), (0.02, 0.15)], 10).move(0, 0.4, 3.92), "#D9A441", "iron", True)

    # ---- 旗与彩旗绳：都写了 sway，随全场的风动
    Q = Asm()
    f0 = np.array([-sin(cy) * 0.4, cos(cy) * 0.4, zt - 0.02])
    wd_ = np.array([0.78, 0.62, 0.0])
    c_, s_ = cos(-spot("windmill")["yaw"]), sin(-spot("windmill")["yaw"])
    wd_ = K.unit(np.array([wd_[0] * c_ - wd_[1] * s_, wd_[0] * s_ + wd_[1] * c_, 0]))        # 世界风向换到局部：旗往下风飘
    sd_ = np.array([-wd_[1], wd_[0], 0])
    sway = []

    def flag(o, L_, h_, col, amp, taper):
        q = K.sheet(lambda u, v: o + np.outer(u * L_, wd_) + np.outer(0.10 * L_ * np.sin(u * 5.5) * u, sd_) + np.outer((v - 0.5) * h_ * (1 - taper * u) - 0.10 * u * u * L_, (0, 0, 1)), 7, 2, L_, h_)
        Q.add(q, col, "cloth", True)
        sway.append(np.tile(np.linspace(0, 1, 8) ** 1.3 * amp, 3))
    flag(f0 + (0, 0, 3.64), 1.55, 0.50, "#D2533B", 0.28, 0.75)
    for t0, t1 in ((74, 98), (130, 142), (-150, -165), (-104, -112)):
        a = np.array([*(2.05 * np.array([sin(math.radians(t0)), -cos(math.radians(t0))])), zt - 0.15])
        b = np.array([*pol(math.radians(t1), ro - 0.14), zp + 1.05])
        s = np.linspace(0, 1, 16)
        P = a + np.outer(s, b - a) - np.outer(np.sin(pi * s) * 0.55, (0, 0, 1))
        q = K.tube(P, 0.011, 3, caps=False)
        Q.add(q, "#E8DCC2", "cloth")
        sway.append(np.repeat(np.sin(pi * s) * 0.10, 3))
        d = K.unit((b - a) * (1, 1, 0))
        for i in range(1, 15):
            p, e = P[i], K.unit(P[i + 1] - P[i - 1]) * 0.16
            V = [p - e, p + e, p + 0.05 * wd_ - (0, 0, 0.42)]
            Q.add(K.Piece(V, [(0, 1, 2)], None, np.array([(0, .3), (.3, .3), (.15, 0)])), ["#D2533B", "#F1E3C2", "#4E9A97", "#E3A93F"][i % 4], "cloth")
            sway.append(np.array([1, 1, 1.9]) * sin(pi * s[i]) * 0.10 + (0, 0, 0.05))
    ob = Q.done("AST_WindmillFlags", coll, occ=0)
    ob.data.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", np.concatenate(sway).astype(np.float32))

    # ---- 风叶：原点在轮毂，绕局部 Y 转；从正面看顺时针，格子在后缘、挡风板在前缘
    B_ = Asm()
    Rb = 4.62
    for i in range(4):
        with B_.at(R=K.rot(0, i * pi / 2, 0)):
            beam(B_, rng, (0, 0, 0.0), (0, 0, Rb), 0.20, 0.17, OAK, up=(0, -1, 0), segs=3, taper=0.45, bevel=0.018)
            tw = lambda z: math.tan(math.radians(19 - 14 * (z - 0.9) / (Rb - 0.9)))                 # 扭角：根部陡、梢部平
            P = lambda x, z, o=0.0: np.array([x, -x * tw(z) + o, z])
            zs_ = np.linspace(1.02, Rb - 0.10, 11)
            for z in zs_:
                beam(B_, rng, P(0.27, z), P(-1.34, z), 0.055, 0.036, PALE, up=(0, -1, 0))
            for x in (-0.46, -0.90, -1.33, 0.26):
                for a, b in zip(zs_[:-1:5], zs_[5::5]):
                    beam(B_, rng, P(x, a), P(x, b), 0.050, 0.036, PALE, up=(0, -1, 0))
            for a, b in zip(zs_[:-1:5], zs_[5::5]):                                                  # 前缘挡风板
                beam(B_, rng, P(0.17, a, -0.03), P(0.17, b, -0.03), 0.16, 0.024, TEAL, up=(0, -1, 0))
            nu, nv = 5, 20
            u, v = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))]
            z = 1.16 + (Rb - 0.18 - 1.16) * v
            bay = np.abs(np.sin(v * pi * 5))                                                         # 系绳之间鼓起、后缘收成扇贝边
            x = -0.03 - (1.13 + 0.10 * bay * 0.9 - 0.07) * u
            tl = np.tan(np.radians(19 - 14 * (z - 0.9) / (Rb - 0.9)))
            V = np.column_stack([x, -x * tl - 0.045 - 0.055 * np.sin(pi * u) * (0.35 + 0.65 * bay), z])
            q = nu + 1
            F = [(j * q + k, j * q + k + 1, (j + 1) * q + k + 1, (j + 1) * q + k) for j in range(nv) for k in range(nu)]
            for lo, hi, col in ((0, 17, "#F4EAD2"), (17, 19, "#CF5540"), (19, 20, "#F4EAD2")):
                G = [f for f in F if lo * q <= f[0] < hi * q]
                used = sorted({k for f in G for k in f})
                mp = {k: j for j, k in enumerate(used)}
                B_.add(K.Piece(V[used], [tuple(mp[k] for k in f) for f in G], None, np.array([(x[k], z[k]) for f in G for k in f]) + i * 0.7), col, "cloth", True, k=0.94 + 0.10 * bay[used] * np.sin(pi * u[used]))
            for v_ in np.linspace(0, 1, 6):                                                          # 系绳
                z_ = 1.16 + (Rb - 0.18 - 1.16) * v_
                B_.add(K.tube([P(-1.08, z_, -0.05), P(-1.36, z_, -0.01)], 0.012, 4, caps=False), "#B79F74", "cloth")
    B_.add(block(rng, 0.50, 0.42, 0.50, 0.05).turn(0, pi / 4, 0), "#6E553F", "wood")
    B_.add(K.lathe([(0.24, 0.0), (0.21, 0.10), (0.10, 0.17), (0.01, 0.19)], 12).turn(pi / 2, 0, 0).move(0, -0.20, 0), "#C9A24A", "iron", True)
    B_.add(K.tube([(0, 0.15, 0), (0, 0.9, 0), (0, 2.1, 0)], [0.20, 0.19, 0.16], 12), "#8A6547", "wood", True)
    ob = B_.done("SAILS_main", coll, occ=0.35, strength=0.7)
    me = ob.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    cloth = np.zeros(len(v), bool)
    for pl in me.polygons:
        if pl.material_index == M.idx["cloth"]:
            cloth[list(pl.vertices)] = True
    set_sway(ob, lambda p: np.where(cloth, 0.035 * np.clip((np.hypot(p[:, 0], p[:, 2]) - 1.0) / 1.5, 0, 1), 0))
    hub = np.array([0, -hy - 0.52, 1.18])
    ob.location = (hub[0] * cos(cy) - hub[1] * sin(cy), hub[0] * sin(cy) + hub[1] * cos(cy), zt - 0.02 + hub[2])
    ob.rotation_euler = (math.radians(-5), 0, cy)
    ob["spin"], ob["axis"], ob["wind"] = 0.6, "y", 1

    # ---- 塔脚草花与攀藤
    WILD = ["#F6F2E4", "#F2C14E", "#EFA9B8", "#8FA0DC"]
    skirt(PL, rng, gl, [pol(t, float(rx(float(gl(*pol(t, 3.1))))) + rng.uniform(0.05, 0.35)) for t in np.linspace(0, K.TAU, 130)], 0.32, WILD)
    skirt(PL, rng, gl, [pol(t, ro + rng.uniform(-0.3, 0.3)) for t in ang for _ in range(5)], 0.34, WILD, p_flower=0.4)
    nl = 1500
    u, z = rng.uniform(-1.05, 1.05, nl * 3), rng.uniform(-0.6, 5.2, nl * 3)
    dens = np.exp(-((u - 0.20 * np.sin(z * 1.1)) / (0.62 - 0.085 * z)) ** 2) * np.clip((5.2 - z) / 1.6, 0, 1)
    lump = K.perlin(u * 4.4 + 2, z * 2.0, 71)
    kp = np.flatnonzero(rng.random(nl * 3) < dens * np.clip(0.75 + lump, 0, 1))[:nl]
    u, z, lump = u[kp], z[kp], lump[kp]
    t = u + math.radians(-92)
    d = 0.06 + 0.22 * np.clip(0.5 + lump, 0, 1) * rng.uniform(0.4, 1, len(u))
    q = rx(z) + d
    gv = K.perlin(u * 4.4 + 2, (z + 0.1) * 2.0, 71) - K.perlin(u * 4.4 + 2, (z - 0.1) * 2.0, 71)
    PL.leaves(rng, np.column_stack([q * np.sin(t), -q * np.cos(t), z]), np.column_stack([np.sin(t), -np.cos(t), 0.35 - 1.5 * gv]), 0.17, pal(rng, ["#5F9A3A", "#6FA83F", "#558C3A", "#7DB346"], len(u)) * (0.80 + 0.25 * np.clip(lump, 0, 1) + np.clip(0.18 - 0.9 * gv, 0, 0.4))[:, None], occ=np.clip(0.35 - d, 0, 0.35), sway=0.02, droop=0.8)

    # ---- 碰撞、可站面
    th = K.TAU / 12
    for lo, hi, q in ((low - 0.8, 3.4, float(rx(0.9))), (3.4, zt, float(r(4.4)))):
        for i in range(12):
            t = th * i
            if i == 0 and lo < 3:
                for s in (-1, 1):
                    w_ = q * math.tan(th / 2) - dw / 2
                    helper("COL", "tower%d_%d%d" % (lo > 3, i, s > 0), coll, c=(s * (dw / 2 + w_ / 2), -q + 0.24, (lo + hi) / 2), size=(w_, 0.48, hi - lo))
                helper("COL", "tower_lintel", coll, c=(0, -q + 0.24, (zp + dh + hi) / 2), size=(dw, 0.48, hi - zp - dh))
                helper("COL", "tower_sill", coll, c=(0, -q + 0.24, (lo + zp - 0.05) / 2), size=(dw, 0.48, zp - 0.05 - lo))
                continue
            helper("COL", "tower%d_%d" % (lo > 3, i), coll, c=((q - 0.24) * sin(t), -(q - 0.24) * cos(t), (lo + hi) / 2), size=(2 * q * math.tan(th / 2), 0.48, hi - lo), yaw=t)
    helper("COL", "cap", coll, c=(0, 0, zt + 1.0), size=(3.5, 4.2, 2.1), yaw=cy)
    ts = np.linspace(0, K.TAU, 33)
    V, F = lathe_strip([[(*pol(t, 2.3), zp + 0.01) for t in ts], [(*pol(t, ro + 0.02), zp + 0.01) for t in ts]])
    helper("WALK", "deck", coll, V=V, F=[f[::-1] for f in F])
    V = [(*pol(t, ri + 0.25), zp + 0.03) for t in ts[:-1]]
    helper("WALK", "floor", coll, V=V, F=[tuple(range(32))])
    helper("WALK", "landing", coll, V=[(-0.88, sy1, zp + 0.01), (sx0, sy1, zp + 0.01), (sx0, sy0 + 0.1, zp + 0.01), (-0.88, sy0 + 0.1, zp + 0.01)], F=[(0, 1, 2, 3)])
    helper("WALK", "stairs", coll, V=[(sx0, sy1, zp + 0.01), (sx1 + 0.55, sy1, gz - 0.02 - (zp - gz) * 0.55 / (sx1 - sx0) * 0.3), (sx1 + 0.55, sy0, gz - 0.02 - (zp - gz) * 0.55 / (sx1 - sx0) * 0.3), (sx0, sy0, zp + 0.01)], F=[(0, 1, 2, 3)])
    a, b = pol(tu, ro - 0.1), pol(tu, ro + 1.1)
    e = np.array([cos(tu), sin(tu)]) * 0.72
    zu = float(gl(*b))
    helper("WALK", "ramp", coll, V=[(*(a - e), zp + 0.01), (*(b - e), zu + 0.02), (*(b + e), zu + 0.02), (*(a + e), zp + 0.01)], F=[(0, 1, 2, 3)])
    R = K.rot(0, 0, cy)
    for n, s in (("capR", SR), ("capL", SL_)):
        g = Slope(lambda u, q, s=s: R @ s.f(u, q) + (0, 0, zt - 0.02), s.half, 1.0)
        walk_slope(coll, n, g, nq=7)
    helper("CLEAR", "tower", coll, pts=[(0, 0, 3.1), (sx1 + 0.3, (sy0 + sy1) / 2, 0.7)])
    body = A.done("AST_Windmill", coll, others=(tg,))
    C.done("AST_WindmillCap", coll, others=(body,))
    PL.done("PLANT_Windmill", coll)


# ============================================================================ 入口
def main():
    global M
    names = K.argv() or ["farmhouse", "mill", "bridge", "windmill"]
    K.stage(floor=None)
    M = Mats()
    for n in names:
        coll = K.ensure_coll("AST_SH_" + n)
        globals()[n](coll)
        st = X.export(n, coll)
        if os.environ.get("SH_STAT"):
            for ob in coll.objects:
                if ob.type == "MESH" and not ob.name.startswith(("COL_", "WALK_")):
                    c = {}
                    for q in ob.data.polygons:
                        k = M.list[q.material_index].name[10:] if len(ob.data.materials) > 1 else "plant"
                        c[k] = c.get(k, 0) + q.loop_total - 2
                    print("   ", ob.name, sum(c.values()), c)
        print("【%s】三角 %d / 90000，bin %.2f MB / 5" % (n, st["tris"], st["bytes"] / 1e6), flush=True)
        for ob in list(coll.objects) + [o for o in bpy.data.objects if o.name.startswith("TMP_")]:      # 清掉这一座，免得下一座的同名件被加上 .001
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
