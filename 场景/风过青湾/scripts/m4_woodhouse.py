"""《风过青湾》M4 木作建筑：原木屋 loghouse、木板谷仓 barn、牧人小木屋 hut。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m4_woodhouse.py -- [loghouse barn hut]
不带参数时三座都做。每座各自成一个集合、各导出一个资产包（网页预览/public/assets/m4/<名>.json + .bin）。
坐标：原点在占地中心，正面朝 -Y，z = 0 是占地四角里最高那一角的地面，基座往下延伸埋进坡里。
做法：每根原木、每块板、每片木瓦都是真几何；颜色 = 自己画的贴图 × 顶点色；整座房子最后过一次 warp（屋脊下塌、墙身微歪），
轮廓不笔直而各构件之间不会错开。
"""
import importlib.util
import json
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
TAU, unit, SS = 2 * math.pi, K.unit, K.smoothstep
P = "TEX_M4_Woodhouse_"


# ============================================================================ 贴图
def tex_board():
    """旧木：一格 3.0 × 1.5 m，沿 u 顺纹。大块软笔定深浅，宽笔压出木筋，裂纹少而长——远看是整块木色，不是一把细线。"""
    def paint():
        p = K.Painter(P + "Board", (2048, 1024), (3.0, 1.5), "#B8AC9A", seed=61)
        t = ["#C2B6A3", "#B8AC9A", "#ADA18F", "#BDB097", "#B2A898", "#A99D8D"]
        p.strokes(70, (1.0, 2.2), (0.18, 0.46), t, ang=(0, 0.02), brush="wash", alpha=0.85, brk=(0.15, 0.85))
        p.strokes(330, (0.55, 1.5), (0.045, 0.13), t, ang=(0, 0.012), brush="flat", grain=0.07, jit=0.02)
        p.strokes(230, (0.35, 1.1), (0.020, 0.050), t + ["#CFC4B2", "#9C9081"], ang=(0, 0.018), brush="dry", grain=0.10, brk=(0.0, 1.0))
        p.strokes(120, (0.30, 1.0), (0.005, 0.011), ["#84786A", "#7A6E60", "#8D8173"], ang=(0, 0.015), brush="line", brk=(0, 0.15))
        p.strokes(60, (0.25, 0.8), (0.006, 0.013), ["#DBD1C0", "#D6CBB8"], ang=(0, 0.015), brush="leaf", brk=(0.85, 1))
        r = np.random.default_rng(8)
        k = np.stack([r.uniform(0, 3, 9), r.uniform(0, 1.5, 9)], 1)                    # 节疤：先一圈绕眼的弯纹，再深心
        for dy in (-1, 1):
            p.strokes(9, (0.26, 0.34), (0.012, 0.018), ["#9A8D7C"], ang=(0, 0.04), brush="leaf", xy=k + [0, dy * 0.036], brk=(0.1, 0.4), flip=False)
        for a, c in ((1.0, "#A09382"), (0.70, "#8B7D6C"), (0.38, "#6E6153")):
            p.strokes(9, (0.095 * a, 0.12 * a), (0.050 * a, 0.062 * a), [c], ang=(0, 0.05), brush="dab", xy=k, brk=(0.1, 0.3))
        return p.render()
    return K.tex(P + "Board", paint)


def tex_shake():
    """劈开的木瓦：一格 1.6 m，u 沿坡向。比木板更粗更灰，带几片地衣和雨水冲出的深道。"""
    def paint():
        p = K.Painter(P + "Shake", 1024, 1.6, "#ACA597", seed=62)
        t = ["#B7B0A1", "#ACA597", "#A19A8C", "#B3A996", "#A6A298", "#989184"]
        p.strokes(70, (0.5, 1.2), (0.10, 0.28), t, ang=(0, 0.04), brush="wash", alpha=0.9, brk=(0.1, 0.9))
        p.strokes(420, (0.20, 0.70), (0.030, 0.085), t, ang=(0, 0.03), brush="flat", grain=0.10, jit=0.025)
        p.strokes(260, (0.15, 0.50), (0.012, 0.030), t + ["#C8C1B2", "#8C8578"], ang=(0, 0.03), brush="dry", grain=0.12)
        p.strokes(130, (0.12, 0.45), (0.004, 0.009), ["#7C7568", "#746D61"], ang=(0, 0.03), brush="line", brk=(0, 0.15))
        r = np.random.default_rng(5)
        c = np.repeat(np.stack([r.uniform(0, 1.6, 9), r.uniform(0, 1.6, 9)], 1), 9, 0) + r.normal(0, 0.055, (81, 2))      # 地衣聚成几摊
        p.strokes(81, (0.03, 0.085), (0.022, 0.06), ["#B9BDA0", "#C3C2A2", "#A9B08E"], ang=(0, 1.5), brush="dab", xy=c, brk=(0.75, 1.0))
        return p.render()
    return K.tex(P + "Shake", paint)


def tex_end():
    """原木端头：年轮 + 放射裂。UV 0–1 铺满一张。"""
    def paint():
        p = K.Painter(P + "End", 512, 1.0, "#6E5238", tile=False, seed=63)
        r = np.random.default_rng(6)
        for q in np.linspace(0.49, 0.02, 26):
            n = max(5, int(70 * q))
            a = np.arange(n) * TAU / n + r.uniform(0, 6)
            e = q * (1 + 0.05 * np.sin(a * 2 + 1.0) + 0.03 * np.sin(a * 3))
            xy = np.stack([0.5 + e * np.cos(a), 0.5 + e * np.sin(a)], 1)
            pal = ["#7A5B3F", "#6B4F36"] if q > 0.45 else ["#D9B67F", "#CFA972", "#DDBD8A", "#C79E68"] if r.random() < 0.62 else ["#B98D59", "#B08450"]
            p.strokes(n, (max(0.03, 5.2 * q / n), max(0.035, 7.4 * q / n)), (0.020, 0.034), pal, xy=xy, brush="flat", grain=0.05, jit=0.02,
                      ang=lambda x, y: np.arctan2(y - 0.5, x - 0.5) + np.pi / 2, brk=(0.2, 0.8))
        a = np.array([0.4, 1.5, 2.9, 4.1, 5.3])
        d = np.array([0.20, 0.26, 0.17, 0.27, 0.22])
        p.strokes(5, (0.26, 0.40), (0.012, 0.020), ["#6A4B2F"], xy=np.stack([0.5 + d * np.cos(a), 0.5 + d * np.sin(a)], 1), flip=False,
                  ang=lambda x, y: np.arctan2(y - 0.5, x - 0.5), brush="leaf", brk=(0, 0.1))
        return p.render()
    return K.tex(P + "End", paint)


def tex_glass():
    """窗：深青玻璃，两侧拢起的布帘，斜斜一道天光。白天看是暗窗，夜里 glow 把帘子点亮。UV 0–1 = 整扇窗。"""
    def paint():
        p = K.Painter(P + "Glass", 512, 1.0, "#37545A", tile=False, seed=64)
        p.strokes(40, (0.3, 0.8), (0.12, 0.3), ["#2F4A52", "#3E5F64", "#345258", "#2B434C"], ang=(0.9, 0.2), brush="wash", alpha=0.9)
        p.strokes(26, (0.25, 0.6), (0.05, 0.12), ["#5F8A8E", "#6E9A9C", "#557F86"], ang=(0.95, 0.06), brush="flat", grain=0.05,
                  mask=lambda x, y: np.clip(1.2 - 5 * np.abs((y - x) - 0.12), 0, 1))
        p.strokes(9, (0.3, 0.6), (0.02, 0.045), ["#A9C9C6", "#93B9BA"], ang=(0.95, 0.04), brush="flat", grain=0.05,
                  mask=lambda x, y: np.clip(1.4 - 9 * np.abs((y - x) - 0.17), 0, 1))
        W = lambda y: 0.27 - 0.155 * np.exp(-((y - 0.40) / 0.17) ** 2)                 # 布帘：上宽下窄，腰里被绳子拢住
        for s in (0, 1):
            for q in np.linspace(0.0, 1.0, 9):
                y = np.linspace(1.0, 0.03, 26)
                x, dx = q * W(y), q * (W(y + 0.01) - W(y - 0.01)) / 0.02
                c = ["#E6DDC4", "#CDC1A3", "#DAD0B5", "#BBAE90"][int(q * 8) % 4]
                p.strokes(26, (0.11, 0.14), (0.034, 0.042), [c], ang=lambda X, Y, dx=dx, s=s: math.pi / 2 - np.arctan(dx) * (1 if s == 0 else -1), jit=0.012,
                          xy=np.stack([x if s == 0 else 1 - x, y], 1), brush="flat", grain=0.03)
            p.strokes(5, (0.10, 0.13), (0.03, 0.036), ["#B5533A"], ang=(0.25 if s == 0 else -0.25, 0.03), xy=np.stack([np.full(5, 0.055 if s == 0 else 0.945), np.linspace(0.39, 0.42, 5)], 1), brush="flat", grain=0.03)
        p.strokes(30, (0.12, 0.17), (0.05, 0.07), ["#D9CFB4", "#CDC1A3", "#E6DDC4"], ang=(math.pi / 2, 0.05), xy=np.stack([np.linspace(0, 1, 30), 0.955 + 0.012 * np.sin(np.linspace(0, 25, 30))], 1), brush="leaf", grain=0.03)
        return p.render()
    return K.tex(P + "Glass", paint)


def tex_sod():
    """草皮：一格 2.4 m，u 沿坡向上。先成团分出深浅，再压叶形短笔。"""
    def paint():
        p = K.Painter(P + "Sod", 1024, 2.4, "#5E982E", seed=65)
        p.strokes(120, (0.3, 0.9), (0.2, 0.5), ["#6BA52C", "#578F2E", "#78AF33", "#4C8433"], ang=(0, 0.5), brush="wash", alpha=0.85, brk=(0.1, 0.9))
        p.strokes(1500, (0.12, 0.30), (0.030, 0.060), ["#5E982E", "#6BA52C", "#528B30", "#74AC31"], ang=(0, 0.45), brush="leaf", jit=0.04)
        p.strokes(520, (0.10, 0.26), (0.022, 0.042), ["#87BB3A", "#93C446", "#457C33"], ang=(0, 0.5), brush="leaf")
        p.strokes(90, (0.06, 0.12), (0.018, 0.03), ["#C4C864", "#B2B24E"], ang=(0, 0.6), brush="leaf", brk=(0.7, 1))
        return p.render()
    return K.tex(P + "Sod", paint)


def tex_felt():
    """羊毛毡：一格 1.2 m。软晕叠短绒笔，几乎没有对比。"""
    def paint():
        p = K.Painter(P + "Felt", 512, 1.2, "#DDD5C4", seed=66)
        t = ["#E4DCCB", "#DDD5C4", "#D5CCB9", "#E0D8C9"]
        p.strokes(60, (0.3, 0.8), (0.2, 0.4), t, ang=(1.4, 0.4), brush="wash", alpha=0.85, brk=(0.3, 0.7))
        p.strokes(420, (0.08, 0.22), (0.02, 0.05), t, ang=(1.5, 0.5), brush="leaf", grain=0.03, jit=0.015, brk=(0.42, 0.58))
        p.strokes(60, (0.05, 0.12), (0.01, 0.02), ["#C9BFAA", "#EDE6D8"], ang=(1.5, 0.7), brush="leaf", brk=(0.4, 0.6))
        return p.render()
    return K.tex(P + "Felt", paint)


# ============================================================================ 材质
MATS, MEAN, IDX = [], {}, {}
UNFLIP = "if (!gl_FrontFacing) N = -N;"        # 叶片双面：背面也用给定的团块法线，免得一半叶子忽然发黑


def materials():
    """一座房共用一组材质，按名字取序号。网页端的小改动（苔、剥漆）写在 wb_web 的 body 里；夜里的灯光由场景按 MARK_window / MARK_lantern 统一打。"""
    def web(m, **kw):
        m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **kw})
        return m

    def put(key, m, mean=None):
        IDX[key] = len(MATS)
        MATS.append(m)
        MEAN[key] = np.ones(3) if mean is None else mean

    n = "MAT_M4_Woodhouse_"
    for m in [m for m in bpy.data.materials if m.name.startswith(n)]:        # 上一座的材质要新建：导出读的是求值副本，改旧材质的属性不会刷新
        bpy.data.materials.remove(m)
    c, b = tex_board()
    m0 = K.mean_hex(c)
    put("wood", K.mat_paint(n + "Wood", c, b, (3.0, 1.5)), m0)
    # 褪色的漆：漆皮顺着笔触剥开，越靠地面剥得越多，露出灰木
    put("paint", web(K.mat_paint(n + "Paint", c, b, (3.0, 1.5)), body="""
        float big = texture2D(wbBrk, wbUV * vec2(.07, .16)).r;
        float peel = smoothstep(.58, .70, brk * .45 + big * .45 + wear * .06 + (1.0 - clamp(wbO.z * .60, 0.0, 1.0)) * .24);
        base = mix(base, tx.rgb * vec3(.78, .66, .55) * clamp(wbTint.r * 1.2, 0.0, 1.0), peel * .72);"""), m0)
    c, b = tex_shake()
    put("shake", K.mat_paint(n + "Shake", c, b, 1.6), K.mean_hex(c))
    c, b = tex_end()
    put("end", K.mat_paint(n + "End", c, b, 1.0), np.array([1.0, 1, 1]))
    c, b = T.stone()
    # 石头朝上、贴地的地方长苔
    put("stone", web(K.mat_paint(n + "Stone", c, b, 1.6), body="""
        float ms = smoothstep(.56, .70, brk * .55 + N.z * .30 + clamp(.55 - wbO.z, 0.0, 1.0) * .22 - occ * .10);
        base = mix(base, vec3(.155, .245, .050) * (.75 + brk * .6), ms * .72);"""), K.mean_hex(c))
    put("stonedry", K.mat_paint(n + "StoneDry", c, b, 1.6), K.mean_hex(c))
    c, b = T.plaster()
    put("clay", K.mat_paint(n + "Clay", c, b, 3.0), K.mean_hex(c))
    c, b = tex_felt()
    put("felt", web(K.mat_paint(n + "Felt", c, b, 1.2), side="double"), K.mean_hex(c))
    c, b = T.thatch()
    put("hay", K.mat_paint(n + "Hay", c, b, 1.6), K.mean_hex(c))
    c, b = tex_sod()
    put("sod", K.mat_paint(n + "Sod", c, b, 2.4), K.mean_hex(c))
    c, b = tex_glass()
    put("glass", web(K.mat_paint(n + "Glass", c, b, 1.0), glow=1), np.array([1.0, 1, 1]))
    put("leaf", web(K.mat_plant(n + "Leaf"), body=UNFLIP))
    put("iron", K.mat_flat(n + "Iron", "#3C3B40"))
    put("lamp", web(K.mat_flat(n + "Lamp", "#E9D9A8"), glow=1, glowColor="#FFC774"))


def tn(rng, pal, mat, jit=0.04, k=1.0):
    """从色板挑一个目标色，换算成该材质贴图的顶点色倍率。"""
    h = pal if isinstance(pal, str) else pal[int(rng.integers(len(pal)))]
    return K.tint_of(h, MEAN[mat]) * k * rng.normal(1, jit)


# ============================================================================ 攒件
class Geo(K.Geo):
    """K.Geo 再加两样：sway 随风摆动量（米）、nrm 自定法线（叶簇按整团受光，不按单片叶子）。材质用名字。"""

    def __init__(self):
        super().__init__()
        self.sw, self.nr = [], []

    def add(self, piece, mat="wood", col=(1, 1, 1), smooth=False, sway=0.0, nrm=None):
        super().add(piece, np.ones(3) * col if np.ndim(col) == 0 else col, IDX[mat], smooth)
        k = len(piece.V)
        self.sw.append(np.broadcast_to(np.asarray(sway, float), (k,)))
        self.nr.append(np.zeros((k, 3)) if nrm is None else np.broadcast_to(np.asarray(nrm, float), (k, 3)))
        return self

    def merge(self, o, at=(0, 0, 0), yaw=0.0, R=None):
        """把另一组小件转 yaw、移到 at 后并进来。"""
        R = K.rot(0, 0, yaw) if R is None else R
        for V, L, nr in zip(o.V, o.L, o.nr):
            self.V.append(V @ R.T + np.asarray(at, float))
            self.L.append(L + self.n)
            self.nr.append(nr @ R.T)
        for k in ("T", "uv", "c", "w", "m", "s", "sw"):
            getattr(self, k).extend(getattr(o, k))
        self.n += o.n
        return self

    def warp(self, fn):
        self.V = [fn(v) for v in self.V]
        return self

    def tone(self, fn, skip=()):
        """按最终位置再乘一层色：墙脚潮、屋里暗、向阳褪色。fn(V) → (n,)。skip 里的材质不动。"""
        no = {IDX[k] for k in skip}
        self.c = [c if m[0] in no else c * fn(v)[:, None] for c, v, m in zip(self.c, self.V, self.m)]
        return self

    def to_object(self, name, coll, sharp=42):
        ob = super().to_object(name, coll, MATS, sharp)
        me = ob.data
        sw, nr = np.concatenate(self.sw), np.concatenate(self.nr)
        if sw.max() > 0:
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", sw.astype(np.float32))
        has = np.abs(nr).sum(1) > 0.01
        if has.any():
            cn = np.empty(len(me.loops) * 3, np.float32)
            me.corner_normals.foreach_get("vector", cn)
            vi = np.empty(len(me.loops), np.int32)
            me.loops.foreach_get("vertex_index", vi)
            cn = cn.reshape(-1, 3)
            cn[has[vi]] = unit(nr[vi[has[vi]]])
            me.normals_split_custom_set(cn.tolist())
        return ob


def lay(p, o, x, y):
    """把小件的局部 X / Y 摆到世界的 x / y 方向（Z = x × y），原点落在 o。"""
    x = unit(x)
    y = np.asarray(y, float)
    y = unit(y - np.dot(y, x) * x)
    p.V = p.V @ np.stack([x, y, np.cross(x, y)]) + np.asarray(o, float)
    return p


def box(rng, x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]
    return K.Piece(V, F).box_uv(rng, "x")


def plank(rng, L, W, T_, **kw):
    """K.plank，端面的 UV 收成一小块：断口是一片平色，不出人字纹。"""
    p = K.plank(rng, L, W, T_, **kw)
    e = p.uv[-16:]
    p.uv[-16:] = e.mean(0) + (e - e.mean(0)) * 0.12
    return p


def beam(g, rng, a, b, w, t, col, up=(0, 0, 1), mat="wood", **kw):
    """从 a 到 b 的一根方料：宽 w 横放，厚 t 朝 up。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    x = unit(b - a)
    y = np.cross(up, x)
    g.add(lay(plank(rng, float(np.linalg.norm(b - a)), w, t, **kw), a, x, y), mat, col)
    return g


def pole(g, rng, pts, r, col, mat="wood", sides=6, rough=0.05, smooth=True, sway=0.0, caps=True):
    g.add(K.tube(pts, r, sides, rng, rough, caps), mat, col, smooth, sway)
    return g


def log(g, rng, a, b, r0, r1, col, caps=(True, True), sides=9, step=0.58, endcol=(1, 1, 1), wob=0.010):
    """一根去皮原木：略有粗细变化和弯曲，端头倒一圈角，露出年轮。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    n = max(2, int(round(L / step)))
    t = np.linspace(0, 1, n + 1)
    s = rng.uniform(0, 50)
    side = unit(np.cross(d, (0.1, 0.2, 1.0)))
    up = np.cross(side, d)
    Q = a + t[:, None] * (b - a)
    Q = Q + (K.perlin(t * L * 0.55 + s, np.zeros(n + 1), 3) * wob * 2.2)[:, None] * side + (K.perlin(t * L * 0.55 + s, np.zeros(n + 1), 4) * wob)[:, None] * up
    R = r0 + (r1 - r0) * t + K.perlin(t * L * 0.9 + s, np.ones(n + 1), 5) * 0.010
    ch = 0.022
    if caps[0]:
        Q, R = np.vstack([Q[0], Q[0] + d * ch, Q[1:]]), np.r_[R[0] * 0.86, R[0], R[1:]]
    if caps[1]:
        Q, R = np.vstack([Q[:-1], Q[-1] - d * ch, Q[-1]]), np.r_[R[:-1], R[-1], R[-1] * 0.86]
    p = K.tube(Q, R, sides, rng, 0.022, caps=False, up=(0.1, 0.2, 1.0))
    ring = len(Q)
    k = 1 + np.repeat(rng.normal(0, 0.035, ring), sides)                         # 顺着长度略有深浅
    g.add(p, "wood", np.asarray(col) * k[:, None], True)
    for on, i, s_ in ((caps[0], 0, -1), (caps[1], ring - 1, 1)):
        if not on:
            continue
        rim = p.V[i * sides:(i + 1) * sides]
        c = rim.mean(0) + d * s_ * 0.008
        an = np.arange(sides) * TAU / sides + rng.uniform(0, 6)
        uv = 0.5 + 0.485 * np.stack([np.cos(an), np.sin(an)], 1)
        F = [(0, 1 + j, 1 + (j + 1) % sides) if s_ > 0 else (0, 1 + (j + 1) % sides, 1 + j) for j in range(sides)]
        U = np.vstack([[0.5, 0.5], uv])
        g.add(K.Piece(np.vstack([c, rim]), F, None, np.concatenate([U[list(f)] for f in F])), "end", endcol)
    return g


# ---------------------------------------------------------------------------- 石作
STONE = ["#B8A886", "#A79F8F", "#B59F76", "#9B9383", "#AFA288", "#918D84", "#A58E6B"]


def stones(g, rng, p0, p1, z0, z1, out, thick=0.30, size=(0.40, 0.23), pal=STONE, ground=None, mat="stone", bulge=0.03, core=True, cap=None, n=2, jitter=0.32):
    """沿 p0→p1 砌一段石墙，out 为外侧方向（xy）。ground(x,y) 给出地面高度，埋得深的不做。里侧看不见的面删掉。
    cap：墙顶压一排扁石的高度。"""
    p0, p1, out = np.asarray(p0, float), np.asarray(p1, float), unit(np.append(np.asarray(out, float), 0.0))
    d = unit(np.append(p1 - p0, 0.0))
    W = float(np.linalg.norm(p1 - p0))
    top = z1 - (cap or 0.0)
    rows = [(x, z0 + z, w, h, False) for x, z, w, h in K.courses(rng, W, top - z0, size, jitter)]
    if cap:
        e = np.linspace(0, W, max(2, int(W / (size[0] * 1.35))) + 1)
        e[1:-1] += rng.uniform(-0.12, 0.12, len(e) - 2)
        rows += [((a + b) / 2, top + cap / 2, b - a, cap, True) for a, b in zip(e[:-1], e[1:])]
    for x, z, w, h, c in rows:
        q = np.append(p0, 0.0) + d * x
        if ground is not None and z + h / 2 < ground(q[0], q[1]) - 0.22:
            continue
        s = K.stone(rng, w * 1.02, thick + (0.10 if c else 0), h * 1.03, n=n, corner=0.30 if not c else 0.22, rough=0.045, wear=0.55)
        s.V[:, 1] += rng.uniform(-0.4, 1.0) * bulge
        lay(s, q + np.array([0, 0, z]) - out * (thick / 2 - (0.02 if c else 0)), d, -out)
        nr = np.array([np.cross(s.V[f[2]] - s.V[f[0]], s.V[f[3]] - s.V[f[1]]) for f in s.F])
        ok = (unit(nr) @ out) > -0.12                                                    # 背墙的面不要
        i0 = np.r_[0, np.cumsum([len(f) for f in s.F])]
        s.uv = np.concatenate([s.uv[i0[i]:i0[i + 1]] for i in range(len(s.F)) if ok[i]])
        s.F, s.wear = [f for f, o in zip(s.F, ok) if o], s.wear[ok]
        zz = (s.V[:, 2] - z) / max(h, 1e-3)
        g.add(s, mat, tn(rng, pal, mat, 0.06) * (1 + 0.16 * zz)[:, None], True)
    if core:                                                                          # 石缝后面的暗芯
        a, w = np.append(p0, z0) - out * 0.12 + d * 0.14, W - 0.28
        q = K.Piece([a, a + d * w, a + d * w + [0, 0, top - z0], a + [0, 0, top - z0]], [(0, 1, 2, 3)]).box_uv(rng)
        nrm = np.cross(q.V[1] - q.V[0], q.V[3] - q.V[0])
        if nrm @ out < 0:
            q.F = [q.F[0][::-1]]
            q.uv = q.uv[::-1]
        g.add(q, "stonedry", K.tint_of("#5B5348", MEAN["stone"]))
    return g


# ---------------------------------------------------------------------------- 屋面
def shake(rng, w, L, t, curl):
    """一片木瓦：局部 x 横向、y 沿坡向上（y=0 是露在外面的下端）、z 朝外。下端厚、棱边磨白，两角各翘各的。"""
    h = w / 2
    xs = np.array([-h, rng.uniform(-0.15, 0.15) * w, h])
    y0 = rng.uniform(-0.018, 0.018, 3) + [0, rng.uniform(-0.010, 0.006), 0]
    z = t * 2.0 + np.array([curl[0], 0.0, curl[1]])
    b = 0.016
    V = np.concatenate([np.stack([xs, y0, z - t * 1.15], 1), np.stack([xs, y0, z - 0.45 * b], 1), np.stack([xs, y0 + b, z], 1),
                        np.stack([xs * 0.99, np.full(3, L), np.full(3, t * 0.35)], 1), [[-h, L, -t * 0.2], [h, L, -t * 0.2]]])
    F = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 7, 6), (4, 5, 8, 7), (6, 7, 10, 9), (7, 8, 11, 10), (0, 3, 6, 9, 12), (2, 13, 11, 8, 5)]
    we = [0.1, 0.1, 0.9, 0.9, 0.0, 0.0, 0.25, 0.25]
    o = rng.uniform(0, 7, 2)
    uv = np.concatenate([[(V[i, 1] + (V[i, 2] if k < 4 else 0), V[i, 0] if k < 6 else V[i, 2]) for i in f] for k, f in enumerate(F)]) + o
    return K.Piece(V, F, np.array(we) * rng.uniform(0.3, 1.0), uv)


def shingles(g, rng, o, u, v, W, L, pal, seed=1, expo=0.235, wid=(0.16, 0.34), th=0.030, lo=None, hi=None, keep=None, moss=0.0, mosspal=("#5B6B35", "#6A783C", "#4D5F36")):
    """铺一面木瓦。o 檐口左端，u 沿檐口，v 沿坡向上，宽 W、坡长 L。lo(v)/hi(v) 可让左右边随高度变；keep(u,v) 留洞。
    色差按大片走：同一片区的瓦同调，零星几片新换的；苔成片长在背阴、近檐处。"""
    u, v = unit(u), unit(v)
    nr = np.cross(u, v)
    rows = int(math.ceil(L / expo))
    tilt = math.atan2(th, expo)
    for r in range(rows):
        a, b = (lo(r * expo) if lo else 0.0), (hi(r * expo) if hi else W)
        x = a - rng.uniform(0, wid[1] * 0.6)
        while x < b - 0.02:
            w = rng.uniform(*wid) if rng.random() < 0.85 else wid[1] * 1.25
            x0, x1 = max(x, a + rng.uniform(-0.025, 0.015)), min(x + w, b + rng.uniform(-0.015, 0.025))
            x += w
            if x1 - x0 < 0.05:
                continue
            c = (x0 + x1) / 2
            vv = r * expo
            if keep and not keep(c, vv):
                continue
            slip = 0.0 if rng.random() > 0.05 else rng.uniform(0.03, 0.07)
            wave = 0.020 * float(K.perlin(np.array([c * 0.8]), np.array([r * 0.31 + seed]), seed)[0])
            ln = min(expo * 1.62, L - vv + 0.04)
            curl = rng.uniform(0, 0.012, 2) + (rng.random(2) < 0.16) * rng.uniform(0.012, 0.030, 2)
            p = shake(rng, (x1 - x0) * 0.965, ln, th * rng.uniform(0.85, 1.25), curl)
            p.turn(-tilt * 0.55, 0, rng.normal(0, 0.022))
            q = np.asarray(o, float) + u * c + v * (vv + wave - slip) + nr * rng.uniform(0, 0.008)
            f1 = float(K.fbm(np.array([c * 0.42 + seed * 3.1]), np.array([vv * 0.55]), 3, seed)[0])
            f2 = float(K.fbm(np.array([c * 0.75 + 9.0]), np.array([vv * 0.9 + seed]), 3, seed + 7)[0])
            i = int(np.clip((f1 * 1.5 + 0.5 + rng.normal(0, 0.13)) * (len(pal) - 1), 0, len(pal) - 2))
            col = pal[-1] if rng.random() < 0.018 else pal[i]                       # 最后一个色 = 新换的瓦
            t = tn(rng, col, "shake", 0.055)
            if moss:
                m = float(SS(-0.05, 0.40, f2 + rng.normal(0, 0.10) - (0.46 - moss - 0.20 * math.exp(-vv / 0.8))))
                t = t * (1 - 0.88 * m) + tn(rng, list(mosspal), "shake", 0.06) * 0.88 * m
            g.add(lay(p, q, u, v), "shake", t)
    return g


def under(g, rng, o, u, v, W, L, col, t=0.035, bw=0.24, lo=None, hi=None, drop=0.045):
    """瓦下的望板：一块块横铺，檐口下和谷仓里抬头都看得见。"""
    u, v = unit(u), unit(v)
    nr = np.cross(u, v)
    n = int(math.ceil(L / bw))
    w = L / n
    for i in range(n):
        s = (i + 0.5) * w
        a, b = (lo(s) if lo else 0.0), (hi(s) if hi else W)
        g.add(lay(plank(rng, b - a, w * 0.985, t, warp=0.002, segs=max(2, int((b - a) / 1.2))), np.asarray(o, float) + u * a + v * s - nr * drop, u, v), "wood", col * rng.normal(1, 0.06))
    A, B = (lo or (lambda q: 0.0)), (hi or (lambda q: W))
    g.add(K.sheet(lambda p, q: np.stack([np.asarray(o, float) + u * (A(L * k) + 0.02 + (B(L * k) - A(L * k) - 0.04) * h) + v * L * k - nr * (drop - t * 0.5 - 0.004) for h, k in zip(p, q)]), 6, 4, W, L, flip=True), "wood", col * 0.45)
    return g


def slope(o, u, v, W, L, nu=6, nv=3, lift=0.05):
    """能站上去的屋面网格（未变形），交给 walk()。"""
    u, v = unit(u), unit(v)
    nr = np.cross(u, v)
    return K.sheet(lambda a, b: np.asarray(o, float) + a[:, None] * u * W + b[:, None] * v * L + nr * lift, nu, nv)


# ---------------------------------------------------------------------------- 花草
SUN = np.array([-0.52, -0.52, 0.68])
LEAFY = ["#2F5F3A", "#3F7A36", "#5E9A34", "#86B83F"]


def foliage(g, rng, c, rad, n, size=(0.05, 0.09), pal=LEAFY, sway=0.0, wide=0.55, down=0.2):
    """一团叶：叶片铺在椭球面上，颜色按团块受光分三四档（下、里深而冷，朝阳亮而暖），法线跟团块走。"""
    c, rad = np.asarray(c, float), np.asarray(rad, float) * np.ones(3)
    k = np.arange(n) + 0.5
    z = 1 - 1.75 * k / n
    a = k * 2.39996 + rng.uniform(0, 6)
    N = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1) + rng.normal(0, 0.16, (n, 3))
    N = unit(N)
    lit = N @ SUN * 0.62 + 0.42 + rng.normal(0, 0.13, n)
    V, F, C, Q, m = [], [], [], [], 0
    pl = [K.to_lin(h) for h in pal]
    for i in range(n):
        p = c + N[i] * rad * rng.uniform(0.72, 1.06)
        d = unit(np.cross(N[i], rng.normal(0, 1, 3)) + N[i] * rng.uniform(0.0, 0.7) - np.array([0, 0, down]))
        s = unit(np.cross(d, N[i]))
        l = rng.uniform(*size)
        w = l * wide * 0.5
        up = np.cross(s, d)
        V += [p, p + d * l * 0.45 - s * w + up * w * 0.25, p + d * l, p + d * l * 0.45 + s * w + up * w * 0.25]
        F.append((m, m + 1, m + 2, m + 3))
        m += 4
        q = pl[int(np.clip(lit[i] * len(pal), 0, len(pal) - 1))] * rng.normal(1, 0.06)
        C += [q * 0.82, q, q * 1.08, q]
        Q += [unit(N[i] + np.array([0, 0, 0.35]))] * 4
    g.add(K.Piece(V, F), "leaf", np.array(C), True, sway, np.array(Q))
    return g


def bloom(g, rng, p, axis, r, col, cen="#F2C23E", petals=5, sway=0.0):
    """一朵小花：几片宽瓣 + 花心，整朵同一法线，远看就是一个干净色点。"""
    ax = unit(axis)
    e1 = unit(np.cross(ax, (0.21, 0.3, 1.0)))
    e2 = np.cross(ax, e1)
    c = K.to_lin(col) * rng.normal(1, 0.05)
    a0, V, F, C = rng.uniform(0, 6), [], [], []
    for k in range(petals):
        a = a0 + TAU * k / petals
        e = math.cos(a) * e1 + math.sin(a) * e2
        s = np.cross(ax, e)
        l = r * rng.uniform(0.88, 1.1)
        V += [p + ax * 0.004, p + e * l * 0.62 - s * l * 0.42 + ax * l * 0.20, p + e * l + ax * l * 0.10, p + e * l * 0.62 + s * l * 0.42 + ax * l * 0.20]
        F.append(tuple(range(4 * k, 4 * k + 4)))
        C += [c * 0.72, c, c * 1.06, c]
    V += [p + ax * 0.016 + (e1 * x + e2 * y) * r * 0.24 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F.append(tuple(range(4 * petals, 4 * petals + 4)))
    C += [K.to_lin(cen)] * 4
    g.add(K.Piece(V, F), "leaf", np.array(C), False, sway, unit(ax * 0.6 + np.array([0, -0.2, 0.7])))
    return g


def blades(g, rng, p, n, h, w, pal, lean=0.5, out=(0, 0, 0), sway=0.0, nrm=(0, 0, 1), spread=0.05):
    """一丛宽叶草：每片两节，成丛受同一法线，读成一簇而不是一根根。"""
    V, F, C, Sw, m = [], [], [], [], 0
    pl = [K.to_lin(x) for x in pal]
    base = pl[int(rng.integers(len(pl) - 1))]
    for i in range(n):
        a = rng.uniform(0, TAU)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        s = np.array([-d[1], d[0], 0.0])
        l = h * rng.uniform(0.65, 1.15)
        k = lean * rng.uniform(0.3, 1.2)
        q = np.asarray(p, float) + d * rng.uniform(0, spread)
        m1 = q + np.array([0, 0, l * 0.55]) + (d * k + np.asarray(out)) * l * 0.30
        t1 = q + np.array([0, 0, l * (1 - 0.25 * k)]) + (d * k + np.asarray(out)) * l * 0.95
        V += [q - s * w * 0.4, q + s * w * 0.4, m1 + s * w * 0.5, m1 - s * w * 0.5, t1]
        F += [(m, m + 1, m + 2, m + 3), (m + 3, m + 2, m + 4)]
        c = base * rng.normal(1, 0.06)
        C += [c * 0.72, c * 0.72, c, c, c * 1.12 + pl[-1] * 0.12]
        Sw += [0, 0, sway * 0.4, sway * 0.4, sway]
        m += 5
    g.add(K.Piece(V, F), "leaf", np.array(C), True, np.array(Sw), nrm)
    return g


# ---------------------------------------------------------------------------- 门窗
def window(rng, w, h, wood, frame, panes=(2, 2), depth=0.10, sill=True, fw=0.085):
    """窗：局部 x 横、z 竖（z=0 在窗洞下沿）、-Y 朝外，y=0 是墙面。玻璃退进墙里 depth。"""
    g = Geo()
    c = lambda k=1.0: tn(rng, frame, "wood", 0.05, k)
    for x in (-w / 2, w / 2):
        beam(g, rng, (x, -0.02, -0.03), (x, -0.02, h + 0.03), 0.17, fw, c(), up=(1, 0, 0))
    beam(g, rng, (-w / 2 - 0.10, -0.025, h + 0.035), (w / 2 + 0.10, -0.025, h + 0.05), 0.19, fw * 1.15, c())
    if sill:
        beam(g, rng, (-w / 2 - 0.11, -0.055, -0.035), (w / 2 + 0.11, -0.055, -0.04), 0.26, 0.065, c(1.08))
    y = depth
    g.add(K.Piece([(-w / 2, y, 0), (w / 2, y, 0), (w / 2, y, h), (-w / 2, y, h)], [(0, 1, 2, 3)], None, [(0, 0), (1, 0), (1, 1), (0, 1)]), "glass")
    s = 0.042
    for x in np.linspace(-w / 2 + s, w / 2 - s, panes[0] + 1):
        beam(g, rng, (x, y - 0.018, 0), (x, y - 0.018, h), 0.036, s * (1.5 if abs(x) > w / 2 - 0.05 or panes[0] == 2 and abs(x) < 0.01 else 0.8), tn(rng, wood, "wood"), up=(1, 0, 0), warp=0.001, bevel=0.004)
    for z in np.linspace(s * 0.8, h - s * 0.8, panes[1] + 1):
        beam(g, rng, (-w / 2, y - 0.014, z), (w / 2, y - 0.014, z), 0.034, s * (1.5 if z < 0.05 or z > h - 0.05 else 0.8), tn(rng, wood, "wood"), warp=0.001, bevel=0.004)
    return g


def shutter(rng, w, h, pal, broken=False):
    """百叶窗扇：合页在 x=0，扇面向 +x，z 从 0 到 h，-Y 朝外。"""
    g = Geo()
    c = lambda k=1.0: tn(rng, pal, "wood", 0.05, k)
    for x in (0.035, w - 0.035):
        beam(g, rng, (x, 0, 0), (x, 0, h), 0.036, 0.07, c(), up=(1, 0, 0), warp=0.001, bevel=0.006)
    for z, t in ((0.045, 0.09), (h * 0.5, 0.07), (h - 0.04, 0.08)):
        beam(g, rng, (0.06, 0, z), (w - 0.06, 0, z), 0.034, t, c(0.96), warp=0.001, bevel=0.006)
    n = int(h / 0.075)
    for i in range(n):
        z = 0.10 + (h - 0.20) * (i + 0.5) / n
        if abs(z - h * 0.5) < 0.045 or (broken and i == n - 4):
            continue
        a = 0.62 + rng.normal(0, 0.05) + (0.5 if broken and i == n - 3 else 0)
        p = box(rng, 0.06, w - 0.06, -0.036, 0.036, -0.006, 0.006).turn(a, 0, 0).move(0, 0, z)
        g.add(p, "wood", c(0.94))
    return g


def door_leaf(rng, w, h, pal, frame, boards=4, brace="Z", t=0.05, iron=True, mat="wood", latch=0.86):
    """门扇：合页在原点，扇面向 +x，-Y 朝外。竖板 + 外侧横档斜撑 + 铁合页带与门环。"""
    g = Geo()
    ws = rng.uniform(0.85, 1.15, boards)
    e = np.r_[0, np.cumsum(ws / ws.sum() * w)]
    for i in range(boards):
        x = (e[i] + e[i + 1]) / 2
        g.add(lay(plank(rng, h + rng.uniform(-0.03, 0.01), (e[i + 1] - e[i]) * 0.975, t, warp=0.002, segs=5), (x, 0, 0.0), (0, 0, 1), (1, 0, 0)), mat, tn(rng, pal, mat, 0.07))
    y = -t / 2 - 0.018
    zs = [0.20 * h, 0.82 * h] if brace != "X" else [0.09, 0.52 * h, h - 0.10]
    for z in zs:
        beam(g, rng, (0.03, y, z), (w - 0.03, y, z), 0.040, 0.13, tn(rng, frame, "wood"), warp=0.002)
    if brace == "Z":
        beam(g, rng, (0.08, y, zs[0] + 0.05), (w - 0.10, y, zs[1] - 0.05), 0.034, 0.11, tn(rng, frame, "wood"), up=(-0.6, 0, 0.7), warp=0.002)
    elif brace == "X":
        for z0, z1 in ((zs[0], zs[1]), (zs[1], zs[2])):
            beam(g, rng, (0.07, y, z0 + 0.05), (w - 0.07, y, z1 - 0.05), 0.030, 0.10, tn(rng, frame, "wood"), up=(-0.7, 0, 0.7), warp=0.002)
            beam(g, rng, (w - 0.07, y - 0.006, z0 + 0.05), (0.07, y - 0.006, z1 - 0.05), 0.030, 0.10, tn(rng, frame, "wood"), up=(0.7, 0, 0.7), warp=0.002)
    if iron:
        for z in (zs[0], zs[-1]):
            g.add(box(rng, -0.02, w * 0.55, y - 0.030, y - 0.018, z - 0.022, z + 0.022), "iron")
            for k in range(3):
                g.add(K.stone(rng, 0.03, 0.02, 0.03, n=1, corner=0.6, cuts=0).move(w * (0.1 + 0.18 * k), y - 0.034, z), "iron", (1.5, 1.4, 1.3), True)
        a = np.linspace(-0.5, math.pi + 0.5, 9)
        c = np.array([w * latch, y - 0.02, h * 0.50])
        pole(g, rng, c + np.stack([0.045 * np.cos(a), np.full(9, -0.02), -0.045 * np.sin(a) - 0.01], 1), 0.008, (1.6, 1.4, 1.1), "iron", 5, 0)
        g.add(K.stone(rng, 0.07, 0.03, 0.12, n=1, corner=0.4, cuts=0).move(*c), "iron", 1.0, True)
    return g


# ---------------------------------------------------------------------------- 生活痕迹
def corn(rng, n=5, drop=0.10):
    """一串玉米，从 z=0 往下挂。外皮翻上去扎成一束。"""
    g = Geo()
    pole(g, rng, [(0, 0, 0.0), (0.004, 0, -drop)], 0.008, tn(rng, "#A08A5A", "hay"), "hay", 4)
    for i in range(n):
        a = TAU * i / n + rng.uniform(-0.2, 0.2)
        r = 0.045 + 0.018 * (i % 2)
        z = -drop - 0.03 - 0.05 * (i % 3)
        l = rng.uniform(0.17, 0.21)
        p = K.lathe([(0.010, -l), (0.026, -l * 0.86), (0.034, -l * 0.5), (0.032, -l * 0.15), (0.012, 0.0)], 7, rng, 0.05).turn(0.16 * math.sin(a), -0.16 * math.cos(a), 0)
        g.add(p.move(r * math.cos(a), r * math.sin(a), z), "hay", tn(rng, ["#E2A93A", "#D99A30", "#E8B84C", "#C9762E"], "hay", 0.05), True, 0.012)
        for _ in range(3):
            b = a + rng.normal(0, 0.7)
            d = np.array([math.cos(b), math.sin(b), 0])
            q = np.array([r * math.cos(a), r * math.sin(a), z - 0.01])
            s = np.array([-d[1], d[0], 0]) * 0.020
            g.add(K.Piece([q, q + d * 0.05 - s + [0, 0, 0.03], q + d * 0.085 - [0, 0, rng.uniform(0.02, 0.10)], q + d * 0.05 + s + [0, 0, 0.03]], [(0, 1, 2, 3)]),
                  "leaf", K.to_lin("#D8C48A") * rng.normal(1, 0.07), True, 0.015, unit(d + [0, 0, 0.6]))
    return g


def herbs(rng, l=0.42, pal=("#8E9A58", "#7C8B50", "#A3A565"), tip=None):
    """倒挂的一把草束，从 z=0 往下。"""
    g = Geo()
    pole(g, rng, [(0, 0, 0.0), (0, 0.003, -0.06)], 0.007, tn(rng, "#A08A5A", "hay"), "hay", 4)
    p = K.lathe([(0.012, -0.05), (0.030, -0.09), (0.026, -0.13), (0.055, -0.55 * l), (0.075, -0.82 * l), (0.035, -l)][::-1], 8, rng, 0.10)
    p.uv = p.uv[:, ::-1]
    g.add(p, "hay", tn(rng, list(pal), "hay", 0.05), True, 0.015)
    for i in range(26):
        a, z = rng.uniform(0, TAU), rng.uniform(0.45, 1.0) * l
        d = np.array([math.cos(a), math.sin(a), 0])
        q = d * 0.05 + [0, 0, -z]
        s = np.array([-d[1], d[0], 0]) * 0.016
        c = K.to_lin(tip if tip and z > 0.7 * l else pal[int(rng.integers(len(pal)))]) * rng.normal(1, 0.1)
        g.add(K.Piece([q, q + d * 0.02 - s - [0, 0, 0.04], q + d * 0.035 - [0, 0, 0.10], q + d * 0.02 + s - [0, 0, 0.04]], [(0, 1, 2, 3)]), "leaf", c, True, 0.02, unit(d + [0, 0, 0.4]))
    return g


def lantern(rng):
    """铁架提灯，挂点在原点，往下 0.36 m。灯芯夜里亮。"""
    g = Geo()
    a = np.linspace(0, math.pi, 7)
    pole(g, rng, np.stack([0.055 * np.cos(a), 0 * a, -0.085 + 0.07 * np.sin(a)], 1), 0.006, 1.2, "iron", 5, 0)
    g.add(K.lathe([(0.075, -0.135), (0.080, -0.125), (0.035, -0.085), (0.012, -0.075)], 8), "iron", 1.1)
    g.add(K.lathe([(0.052, -0.30), (0.060, -0.22), (0.050, -0.135)], 8), "lamp", 1.0, True)
    g.add(K.lathe([(0.0, -0.345), (0.072, -0.345), (0.076, -0.33), (0.055, -0.30), (0.0, -0.30)], 8), "iron", 1.1)
    for k in range(4):
        b = TAU * (k + 0.5) / 4
        pole(g, rng, [(0.064 * math.cos(b), 0.064 * math.sin(b), z) for z in (-0.31, -0.13)], 0.005, 1.1, "iron", 4, 0)
    return g


def bucket(rng, r=0.15, h=0.27, pal=("#A98A62", "#9C7E58", "#B29670")):
    g = Geo()
    n = 11
    for i in range(n):
        a = TAU * i / n
        d = np.array([math.cos(a), math.sin(a), 0])
        x = unit(np.array([0, 0, 1.0]) + d * 0.13)
        g.add(lay(plank(rng, h * rng.uniform(0.97, 1.03), TAU * r / n * 1.02, 0.02, segs=1, warp=0.001, bevel=0.004, taper=-0.12), d * r * 0.93, x, np.cross(d, (0, 0, -1))), "wood", tn(rng, list(pal), "wood", 0.06))
    for z in (0.06, h * 0.78):
        q = r * 0.93 + z * 0.13 + 0.012
        g.add(K.lathe([(q, z - 0.014), (q + 0.004, z), (q + 0.003, z + 0.014)], 14), "iron", 1.3)
    g.add(K.lathe([(0.0, 0.05), (r, 0.05)], 11), "wood", tn(rng, "#5A4634", "wood"))
    return g


def firewood(g, rng, x0, x1, z0, z1, y0, y1, along="y", pal=("#8A6A4A", "#7A5E44", "#96785A", "#6E5844")):
    """码起来的柴：端头朝外。沿 along 方向是柴长。"""
    z, row = z0, 0
    while z < z1:
        r = 0.078
        x = x0 + (r if row % 2 else 0)
        while x < x1:
            q = r * rng.uniform(0.72, 1.12)
            lo, hi = y0 + rng.uniform(-0.04, 0.05), y1 + rng.uniform(-0.05, 0.04)
            zz = z + r + rng.uniform(-0.008, 0.008)
            a, b = ((x + q, lo, zz), (x + q, hi, zz)) if along == "y" else ((lo, x + q, zz), (hi, x + q, zz))
            log(g, rng, a, b, q, q, tn(rng, list(pal), "wood", 0.08), sides=6 if rng.random() < 0.6 else 5, step=9, endcol=rng.uniform(0.80, 1.12) * np.array([1, 0.97, 0.92]), wob=0.002)
            x += 2 * q
        z += r * 1.75
        row += 1
    return g


def sheaf(rng, h=1.0, r=0.20):
    """一捆立着的干草：腰上扎绳，上下散开。"""
    g = Geo()
    p = K.lathe([(r * 0.95, 0.0), (r * 1.02, h * 0.10), (r * 0.74, h * 0.38), (r * 0.60, h * 0.55), (r * 0.80, h * 0.75), (r * 1.10, h * 0.94), (r * 0.6, h * 1.0), (0.0, h * 0.97)], 11, rng, 0.05)
    p.uv = p.uv[:, ::-1]
    g.add(p, "hay", tn(rng, ["#D6B263", "#CDA657", "#DDBC72"], "hay", 0.04), True)
    g.add(K.lathe([(r * 0.62, h * 0.52), (r * 0.70, h * 0.55), (r * 0.63, h * 0.58)], 11), "hay", tn(rng, "#8A6A3A", "hay"), True)
    pal = [K.to_lin(c) for c in ("#E3C983", "#CFA95A", "#B98F45")]
    for i in range(46):
        a = rng.uniform(0, TAU)
        d = np.array([math.cos(a), math.sin(a), 0])
        top = i % 3 > 0
        q = d * r * (1.0 if top else 0.95) * rng.uniform(0.7, 1.0) + [0, 0, h * (0.92 if top else 0.05)]
        s = np.array([-d[1], d[0], 0]) * 0.016
        e = q + d * rng.uniform(0.03, 0.09) + [0, 0, rng.uniform(0.05, 0.16) if top else -0.03]
        g.add(K.Piece([q - s, q + s, e], [(0, 1, 2)]), "leaf", pal[int(rng.integers(3))] * rng.normal(1, 0.06), True, 0.0, unit(d + [0, 0, 0.5]))
    return g


def haymound(g, rng, c, rx, ry, h, seed=2, nu=26, nv=9, straws=170):
    """干草堆：鼓包状，草束顺坡垂下，边缘散着草。"""
    c = np.asarray(c, float)

    def f(u, v):
        a, q = u * TAU, 1 - v
        k = 1 + 0.16 * np.sin(a * 2 + seed) + 0.10 * np.sin(a * 3 + 2 * seed)
        x, y = q * rx * k * np.cos(a), q * ry * k * np.sin(a)
        z = h * (1 - q ** 2.3) * (1 + 0.20 * K.perlin(x * 1.6 + seed, y * 1.6, 4))
        return np.stack([c[0] + x, c[1] + y, c[2] + z], 1)

    p = K.sheet(f, nu, nv, 4.0, 1.4)
    p.uv = p.uv[:, ::-1]
    g.add(p, "hay", tn(rng, "#D2AC5C", "hay"), True)
    pal = [K.to_lin(x) for x in ("#E6CC86", "#D2AB5A", "#B48A42", "#DDBB6C")]
    for _ in range(straws):
        u, v = rng.random(1), rng.random(1) ** 1.6 * 0.8
        q, q2 = f(u, v)[0], f(u, np.maximum(v - 0.08, 0))[0]
        d = unit(q2 - q + rng.normal(0, 0.04, 3))
        s = unit(np.cross(d, (0, 0, 1.0))) * 0.018
        up = np.array([0, 0, 0.02])
        l = rng.uniform(0.12, 0.26)
        g.add(K.Piece([q - s + up, q + s + up, q + d * l + s * 0.4 + up * 2.2, q + d * l - s * 0.4 + up * 2.2], [(0, 1, 2, 3)]), "leaf", pal[int(rng.integers(4))] * rng.normal(1, 0.06), True, 0.0, unit(d * [1, 1, 0] + [0, 0, 0.8]))
    return g


def ringbox(r0, r1, t, seg=28, a0=0.0, a1=TAU):
    """矩形截面的圆环（轮辋、铁箍），轴向 Z。"""
    a = np.linspace(a0, a1, seg + 1)
    V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(seg + 1, z)], 1) for r, z in ((r0, -t / 2), (r1, -t / 2), (r1, t / 2), (r0, t / 2))])
    q, F, uv = seg + 1, [], []
    for i in range(seg):
        for j in range(4):
            k = (j + 1) % 4
            F.append((j * q + i, j * q + i + 1, k * q + i + 1, k * q + i))
            uv += [(a[i] * r1, j * 0.09), (a[i + 1] * r1, j * 0.09), (a[i + 1] * r1, j * 0.09 + 0.08), (a[i] * r1, j * 0.09 + 0.08)]
    return K.Piece(V, F, None, uv)


def wheel(rng, r=0.55, pal=("#9A7A56", "#8C6E4E", "#A88862")):
    """旧车轮，轴向 Z，圆心在原点。"""
    g = Geo()
    n = 7
    for i in range(n):                                                              # 轮辋一段段拼
        g.add(ringbox(r * 0.84, r * 0.965, 0.075, 5, TAU * (i + 0.012) / n, TAU * (i + 0.988) / n), "wood", tn(rng, list(pal), "wood", 0.07))
    g.add(ringbox(r * 0.965, r, 0.082, 30), "iron", (1.5, 1.25, 1.1))
    g.add(K.lathe([(0.0, -0.13), (0.055, -0.13), (0.070, -0.09), (0.095, -0.05), (0.095, 0.05), (0.070, 0.09), (0.055, 0.13), (0.0, 0.13)], 12), "wood", tn(rng, "#7A5E42", "wood"), True)
    for z in (-0.075, 0.075):
        g.add(K.lathe([(0.082, z - 0.012), (0.090, z), (0.082, z + 0.012)], 12), "iron", (1.5, 1.25, 1.1))
    for i in range(10):
        a = TAU * (i + 0.2) / 10
        d = (math.cos(a), math.sin(a), 0)
        if i == 7:                                                                  # 断掉一根，挂在一边
            continue
        g.add(lay(plank(rng, r * 0.78, 0.045, 0.034, segs=1, warp=0.002, taper=0.15), np.array(d) * 0.08, d, (-d[1], d[0], 0)), "wood", tn(rng, list(pal), "wood", 0.07))
    return g


# ============================================================================ 标记、碰撞、可站面
def mark(coll, name, p, yaw=0.0, **kw):
    e = bpy.data.objects.new("MARK_" + name, None)
    e.location, e.rotation_euler = p, (0, 0, yaw)
    for k, v in kw.items():
        e[k] = v
    coll.objects.link(e)


def col(coll, name, x0, x1, y0, y1, z0, z1, yaw=0.0):
    me = bpy.data.meshes.new("COL_" + name)
    h = np.array([x1 - x0, y1 - y0, z1 - z0]) / 2
    V = [(sx * h[0], sy * h[1], sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("COL_" + name, me)
    ob.location, ob.rotation_euler = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (0, 0, yaw)
    coll.objects.link(ob)


def walk(coll, name, piece, warp=None):
    V = warp(piece.V) if warp else piece.V
    F = [f if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] >= 0 else f[::-1] for f in piece.F]        # 一律法线朝上
    me = bpy.data.meshes.new("WALK_" + name)
    me.from_pydata(V.tolist(), [], F)
    coll.objects.link(bpy.data.objects.new("WALK_" + name, me))


def quad(a, b, c, d):
    return K.Piece([a, b, c, d], [(0, 1, 2, 3)])


def moving(coll, name, g, at, yaw=0.0, **props):
    """会动的件：自己成一个物体，原点就是转轴。"""
    ob = g.to_object(name, coll)
    ob.location, ob.rotation_euler = at, (0, 0, yaw)
    for k, v in props.items():
        ob[k] = v
    return ob


def finish(coll, body, movers, low):
    """遮蔽一起烘：本体要算上门扇，门扇要算上本体。low：测试地面放在多深（避免把埋进坡里的那截烘黑）。"""
    me = bpy.data.meshes.new("GROUND_TMP")
    me.from_pydata([(-60, -60, low), (60, -60, low), (60, 60, low), (-60, 60, low)], [], [(0, 1, 2, 3)])
    gr = bpy.data.objects.new("GROUND_TMP", me)
    bpy.context.scene.collection.objects.link(gr)
    bpy.context.view_layer.update()
    print("遮蔽", body.name, round(K.bake_occ(body, dist=0.9, rays=40, floor=False, others=[gr] + movers), 3), flush=True)
    for m in movers:
        K.bake_occ(m, dist=0.7, rays=32, floor=False, others=[body])
    bpy.data.objects.remove(gr)
    st = X.export(coll.name[4:], coll)
    by = {}
    for o in [body] + movers:
        o.data.calc_loop_triangles()
        for t in o.data.loop_triangles:
            k = MATS[t.material_index].name[18:]
            by[k] = by.get(k, 0) + 1
    print("  面数按材质", dict(sorted(by.items(), key=lambda q: -q[1])), flush=True)
    return st


# ============================================================================ 组合件
def cut(iv, holes):
    """区间 iv=(a,b) 挖掉若干 (c,d)，返回剩下的段。"""
    out = [iv]
    for c, d in holes:
        out = [q for a, b in out for q in ((a, min(b, c)), (max(a, d), b)) if q[1] - q[0] > 0.04]
    return out


def boards(g, rng, o, x, up, W, z0, top, pal, mat="wood", holes=(), wid=(0.17, 0.27), t=0.032, rag=0.04, gap=(0.002, 0.009), segs=0.55, tones=None, fix=(0.0, None), inner=(0, 1.0)):
    """竖板墙：从 o 沿 x 铺开，板沿 up 立起，外侧 = x × up 的反面都行（板两面一样）。top(s) 给出 s 处的上沿。
    holes = [(s0,s1,z0,z1)] 门窗洞；板缝对齐洞边。"""
    o, x, up = np.asarray(o, float), unit(x), unit(up)
    keys = sorted({0.0, W, *[min(max(h[0], 0), W) for h in holes], *[min(max(h[1], 0), W) for h in holes]})
    for a, b in zip(keys[:-1], keys[1:]):
        if b - a < 0.02:
            continue
        n = max(1, int(round((b - a) / rng.uniform(*wid))))
        ws = rng.uniform(0.8, 1.2, n)
        e = a + np.r_[0, np.cumsum(ws / ws.sum() * (b - a))]
        for i in range(n):
            c, w = (e[i] + e[i + 1]) / 2, e[i + 1] - e[i] - rng.uniform(*gap)
            zt = max(top(e[i]), top(e[i + 1]), top(c))
            for p, q in cut((z0 + rng.uniform(-rag, rag * 0.3), zt), [(h[2], h[3]) for h in holes if h[0] - 0.01 < c < h[1] + 0.01]):
                pc = plank(rng, q - p, w, t, bevel=0.006, warp=0.004, segs=max(1, int((q - p) / segs)))
                pc.V[:, 0] += p
                lim = np.array([top(c + y) for y in pc.V[:, 1]])                       # 山墙斜边：板头顺着屋面切
                pc.V[:, 0] = np.minimum(pc.V[:, 0], lim)
                new = rng.random() < fix[0]                                            # 坏了换上的板：没刷漆的木色
                mt = "wood" if new else mat
                col = tn(rng, fix[1] if new else pal, mt, 0.06)
                if tones is not None:
                    col = col * tones(c, pc.V[:, 0])[:, None]
                if inner[0]:                                                          # 朝屋里的那一面暗下去
                    col = np.where((pc.V[:, 2] * inner[0] > 0)[:, None], tn(rng, ["#8C7256", "#7E664C", "#96795A"], mt, 0.08) * inner[1], np.ones((len(pc.V), 1)) * col)
                nudge = rng.uniform(-0.008, 0.008)
                g.add(lay(pc, o + x * c + np.cross(x, up) * nudge, up, x), mt, col)
    return g


def rocking_chair(rng):
    """摇椅，面朝 -Y，原点在摇板着地处；网页端可绕 X 轻摇。"""
    g = Geo()
    pal = ["#8C5E3C", "#7E5436", "#986A46"]
    c = lambda: tn(rng, pal, "wood", 0.05)
    for s in (-1, 1):
        x = 0.25 * s
        y = np.linspace(-0.46, 0.54, 9)
        pole(g, rng, np.stack([np.full(9, x), y, 0.028 + 0.32 * (y - 0.02) ** 2], 1), 0.021, c(), sides=6)
        pole(g, rng, [(x, -0.22, 0.05), (x * 0.98, -0.21, 0.66)], 0.020, c())
        pole(g, rng, [(x, 0.20, 0.04), (x * 0.96, 0.25, 0.50), (x * 0.92, 0.40, 1.08)], 0.022, c())
        beam(g, rng, (x * 1.02, -0.30, 0.675), (x * 0.98, 0.30, 0.66), 0.07, 0.026, c())
    for i in range(5):
        beam(g, rng, (-0.27, -0.21 + i * 0.105, 0.405), (0.27, -0.21 + i * 0.105, 0.405), 0.095, 0.024, c(), segs=1)
    for z, y in ((0.55, 0.265), (1.04, 0.39)):
        beam(g, rng, (-0.25, y, z), (0.25, y, z), 0.024, 0.075, c())
    for i in range(5):
        x = -0.17 + i * 0.085
        beam(g, rng, (x, 0.268, 0.55), (x * 1.05, 0.385, 1.02), 0.016, 0.05, c(), up=(1, 0, 0))
    q = K.stone(rng, 0.44, 0.42, 0.075, n=3, corner=0.55, rough=0.03, cuts=0, skew=0.02).move(0, -0.01, 0.455)          # 坐垫
    g.add(q, "felt", tn(rng, "#B5533A", "felt"), True)
    r = 7                                                                              # 搭在椅背上的毯子：横条
    for i in range(r):
        def f(u, v, i=i):
            t = (i + v) / r
            s = np.where(t < 0.42, 0.42 - t, t - 0.42)
            z = 1.09 - s * 0.95 - 0.012 * np.sin(u * 17)
            y = np.where(t < 0.42, 0.335 - 0.25 * s, 0.445 - 0.14 * s) + 0.010 * np.sin(u * 9 + 2 * t)
            return np.stack([-0.18 + 0.33 * u, y, z], 1)
        g.add(K.sheet(f, 5, 1, 0.33, 0.1), "felt", tn(rng, ("#D9CBA8", "#4F7F86", "#D9CBA8", "#C98B3C", "#D9CBA8", "#4F7F86", "#D9CBA8")[i], "felt"), True)
    return g


def flowerbox(rng, w, cols, trail=True):
    """窗台花箱：局部坐标与 window 相同，箱口在 z=0，-Y 朝外。"""
    g = Geo()
    c = lambda: tn(rng, ["#7D5B3E", "#6F4F36", "#8A6748"], "wood", 0.05)
    beam(g, rng, (-w / 2, -0.29, -0.10), (w / 2, -0.29, -0.10), 0.028, 0.20, c())
    for x in (-w / 2, w / 2):
        beam(g, rng, (x, -0.30, -0.10), (x, -0.08, -0.10), 0.028, 0.20, c())
        beam(g, rng, (x * 0.8, -0.27, -0.22), (x * 0.8, -0.05, -0.42), 0.05, 0.05, c())
    g.add(box(rng, -w / 2, w / 2, -0.28, -0.08, -0.06, -0.03), "clay", tn(rng, "#5A4632", "clay"))
    n = 6
    for i in range(n):
        x = -w / 2 + w * (i + 0.5) / n
        h = rng.uniform(0.09, 0.14)
        foliage(g, rng, (x, -0.20, 0.03), (w / n * 0.75, 0.13, h), 44, (0.055, 0.10), sway=0.012)
        k = cols[i % len(cols)]                                                        # 一窝一个颜色，不匀着撒
        for _ in range(9):
            a, b = rng.uniform(0, TAU), rng.uniform(0.1, 0.95)
            q = np.array([x + math.cos(a) * b * w / n * 0.7, -0.21 + math.sin(a) * b * 0.13 - 0.02, 0.05 + h * (1.15 - 0.6 * b * b)])
            bloom(g, rng, q, (math.cos(a) * b * 0.5, -0.55 + math.sin(a) * 0.4, 0.8), rng.uniform(0.040, 0.056), k, sway=0.015)
    if trail:
        for _ in range(6):
            x = rng.uniform(-w / 2, w / 2)
            for j in range(rng.integers(3, 6)):
                foliage(g, rng, (x + 0.02 * j * rng.normal(), -0.32, -0.02 - 0.065 * j), 0.035, 6, (0.05, 0.075), sway=0.02 + 0.004 * j, down=0.6)
    return g


def ivy(g, rng, path, spread, out, n, size=(0.09, 0.16)):
    """贴墙爬的藤：沿 path 长成几团，叶子都朝 out 摊开。"""
    path, out = np.asarray(path, float), unit(np.asarray(out, float))
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    pl = [K.to_lin(h) for h in ("#234A33", "#2F6238", "#4C8636", "#74A93C")]
    side = unit(np.cross(out, (0, 0, 1.0)))
    V, F, C, Q, m = [], [], [], [], 0
    for i in range(n):
        under_ = i % 4 == 0
        s = arc[-1] * (i + rng.random()) / n
        c = np.array([np.interp(s, arc, path[:, k]) for k in range(3)])
        w = spread * (0.30 + 0.95 * abs(math.sin(s * 2.3 + 0.7)) ** 1.5) * (1.0 - 0.45 * s / arc[-1])
        a, b = rng.normal(0, w * 0.5), 0.0 if under_ else rng.uniform(0, 1)
        p = c + side * a + out * (0.02 + 0.09 * b * (1 - min(1, abs(a) / (w + 1e-6)) * 0.6)) + [0, 0, rng.normal(0, 0.05)]
        d = unit(np.array([0, 0, -1.0]) + side * rng.normal(0, 0.7) + out * rng.uniform(0.1, 0.5))
        x = unit(np.cross(d, out))
        l = rng.uniform(*size) * (1.7 if under_ else 1.0)
        nn = np.cross(x, d)
        nn = nn if nn @ out > 0 else -nn
        V += [p, p + d * l * 0.38 - x * l * 0.42, p + d * l, p + d * l * 0.38 + x * l * 0.42]
        F.append((m, m + 1, m + 2, m + 3))
        m += 4
        t = pl[int(np.clip((0.15 + b * 0.7 + rng.normal(0, 0.12)) * 4, 0, 3))] * rng.normal(1, 0.06)
        C += [t * 0.8, t, t * 1.1, t]
        Q += [unit(out + [0, 0, 0.55] + side * a / (w + 0.05) * 0.5)] * 4
    g.add(K.Piece(V, F), "leaf", np.array(C), True, 0.008, np.array(Q))
    return g


# ============================================================================ 原木屋
def loghouse():
    """7.6 × 5.6。屋脊沿 X；大坡屋面到右侧顺势压低成门廊，左侧留出晒得到太阳的原木墙和花窗；石烟囱贴在东山墙外。"""
    rng = np.random.default_rng(11)
    coll, g = K.ensure_coll("AST_loghouse"), Geo()
    XW, YF, YB, ZB, ZR, YR = 3.5, -1.3, 2.7, 0.42, 5.45, 0.7
    R, PIT, ZE = 0.150, 0.285, 3.12                                             # 原木半径、层高、檐墙顶（屋面从这里起坡）
    th = math.atan2(ZR - ZE, YR - YF)
    co, si = math.cos(th), math.sin(th)
    line = lambda y: ZE + (min(y - YF, YB - y)) * math.tan(th)                   # 山墙斜边
    SUNNY, SHADY = ["#C3925A", "#B78550", "#CB9E68", "#AE7F52", "#BD9A72", "#B98C5A"], ["#A9815A", "#9C7655", "#B08A66", "#967660", "#A27F63"]
    TRIM, GREEN, SHK = ["#7B583C", "#6D4D35", "#866246"], ["#3F6A4C", "#386145", "#47745A"], ["#5C5A58", "#6A6763", "#7A756E", "#8A847A", "#9A9386", "#A8926F"]
    GRAY = lambda x, y: -0.17 - 0.035 * x

    def warp(V):
        """屋脊中段下塌、门廊檐口微垂，檐线以上整体有一点点不正。"""
        V = V.copy()
        x, y, z = V.T.copy()
        hi = SS(2.5, 5.4, z)
        V[:, 2] -= 0.15 * hi * np.exp(-((x + 0.4) / 2.2) ** 2) + 0.055 * SS(-1.9, -3.2, y) * SS(2.1, 2.5, z) * np.exp(-((x - 1.6) / 1.4) ** 2)
        k = SS(2.2, 3.2, z)
        V[:, 0] += k * 0.035 * K.perlin(y * 0.5 + 3, z * 0.6, 5) + 0.012 * (z - 2.4) * k
        V[:, 1] += k * 0.040 * K.perlin(x * 0.45 + 7, z * 0.5, 6)
        V[:, 2] += k * 0.040 * K.perlin(x * 0.7, y * 0.6 + 2, 7)
        return V

    # ---- 石基：露出地面的一圈真石头，下面接到 -2.2
    for p0, p1, out, zt in (((-3.62, YF - 0.06), (3.62, YF - 0.06), (0, -1), ZB), ((3.62, YB + 0.06), (-3.62, YB + 0.06), (0, 1), ZB),
                            ((3.60, YF - 0.06), (3.60, YB + 0.06), (1, 0), ZB + 0.14), ((-3.60, YB + 0.06), (-3.60, YF - 0.06), (-1, 0), ZB + 0.14)):
        stones(g, rng, p0, p1, -0.50, zt, out, thick=0.34, size=(0.58, 0.30) if out[1] < 0 else (0.68, 0.36), ground=GRAY, bulge=0.05)
    g.add(box(rng, -3.5, 3.5, YF + 0.06, YB - 0.06, -2.2, ZB - 0.04), "stone", K.tint_of("#8D8574", MEAN["stone"]))

    # ---- 原木墙：前后墙与两侧墙错开半层，转角互相咬住、端头伸出来
    door, wa, wb = (-0.52, 0.52, ZB, 2.42), (-2.80, -1.70, 1.34, 2.34), (1.36, 2.30, 1.34, 2.24)
    walls = [("x", YF + R, -XW, XW, ZB + R, [door, wa, wb], SUNNY, -1), ("x", YB - R, -XW, XW, ZB + R, [(-1.7, -0.9, 1.4, 2.2)], SHADY, 1),
             ("y", -XW + R, YF, YB, ZB + R + PIT / 2, [(0.3, 1.15, 1.45, 2.3)], SUNNY, -1), ("y", XW - R, YF, YB, ZB + R + PIT / 2, [], SHADY, 1)]
    for ax, f, a, b, z0, holes, pal, s in walls:
        for i in range(9):
            z = z0 + i * PIT
            r0, r1 = (R * rng.uniform(1.0, 1.08), R * rng.uniform(0.92, 1.0))[::rng.choice([-1, 1])]
            room = 1.0 if ax == "x" else max(0.0, (ZE - z - 0.22) / math.tan(th))                # 最上几根缩短，别从屋面里戳出来
            ea, eb = min(room, rng.uniform(0.20, 0.34)), min(room, rng.uniform(0.20, 0.34))
            tone = tn(rng, pal, "wood", 0.06) * (0.88 if i == 0 else 1.0)
            for p, q in cut((a - ea, b + eb), [(h[0] - 0.02, h[1] + 0.02) for h in holes if h[2] - 0.10 < z < h[3] + 0.06]):
                A, B = ((p, f, z), (q, f, z)) if ax == "x" else ((f, p, z), (f, q, z))
                log(g, rng, A, B, r0, r1, tone, caps=(p < a, q > b), endcol=rng.uniform(0.85, 1.1) * np.array([1, 0.96, 0.9]))
        zt = z0 + 8 * PIT                                                                  # 木缝填的泥，凹在原木之间
        d = f + s * (R - 0.055)
        for p, q in cut((a + 0.1, b - 0.1), [(h[0], h[1]) for h in holes]) + [(h[0], h[1]) for h in holes]:
            hz = [(h[2], h[3]) for h in holes if abs(h[0] - p) < 1e-6 and abs(h[1] - q) < 1e-6]
            for u, w in cut((ZB, zt), hz):
                fn = (lambda s_, t_: np.stack([p + (q - p) * s_, np.full_like(s_, d), u + (w - u) * t_], 1)) if ax == "x" else (lambda s_, t_: np.stack([np.full_like(s_, d), p + (q - p) * s_, u + (w - u) * t_], 1))
                g.add(K.sheet(fn, max(1, int((q - p) / 0.4)), max(1, int((w - u) / 0.285)), q - p, w - u, flip=(s > 0) == (ax == "x")), "clay", tn(rng, "#C2AC82", "clay", 0.02), True)

    # ---- 门洞、门、门里一小间玄关
    y0 = YF + 0.05
    for x in (-0.56, 0.56):
        beam(g, rng, (x, y0, ZB), (x, y0, 2.44), 0.30, 0.13, tn(rng, TRIM, "wood"), up=(1, 0, 0))
    beam(g, rng, (-0.78, y0 - 0.03, 2.47), (0.80, y0 - 0.03, 2.49), 0.34, 0.19, tn(rng, TRIM, "wood"))
    beam(g, rng, (-0.62, y0 - 0.02, ZB + 0.015), (0.62, y0 - 0.02, ZB + 0.015), 0.36, 0.05, tn(rng, "#9A7E60", "wood"))
    dk = lambda k=1.0: tn(rng, ["#7A5C42", "#6E523B", "#84664A"], "wood", 0.06, k)
    for i in range(7):                                                                    # 玄关：地板、后墙、两侧、顶
        beam(g, rng, (-0.70, YF + 0.25 + 0.17 * i, ZB - 0.01), (0.70, YF + 0.25 + 0.17 * i, ZB - 0.01), 0.165, 0.03, dk(1.2))
        x = -0.60 + 0.2 * i
        beam(g, rng, (x, -0.10 - 0.012 * (i % 2), ZB), (x, -0.10 - 0.012 * (i % 2), 2.5), 0.03, 0.225, dk(), up=(1, 0, 0))
        for sx in (-0.70, 0.70):
            beam(g, rng, (sx, YF + 0.25 + 0.17 * i, ZB), (sx, YF + 0.25 + 0.17 * i, 2.5), 0.165, 0.03, dk(0.9), up=(1, 0, 0))
    g.add(box(rng, -0.7, 0.7, YF + 0.2, -0.05, 2.50, 2.53), "wood", dk(0.7))
    beam(g, rng, (-0.55, -0.22, 1.95), (0.55, -0.22, 1.95), 0.20, 0.03, dk(1.2))
    for x, r, h, c in ((-0.38, 0.055, 0.15, "#6E8F96"), (-0.22, 0.045, 0.11, "#C08A4A"), (0.05, 0.06, 0.13, "#D8CDB0"), (0.30, 0.05, 0.17, "#7C5B3E")):
        g.add(K.lathe([(r * 0.8, 1.965), (r, 1.965 + h * 0.4), (r * 0.7, 1.965 + h * 0.85), (r * 0.75, 1.965 + h), (0, 1.965 + h)], 9).move(x, -0.22, 0), "clay", tn(rng, c, "clay"), True)
    g.merge(lantern(rng), (0.30, -0.28, 1.86))
    g.add(K.sheet(lambda u, v: np.stack([-0.38 + 0.34 * u + 0.05 * (v - 0.5) * (u - 0.5), -0.16 - 0.04 * np.sin(u * 14) - 0.03, 1.72 - 0.85 * v], 1), 8, 4, 0.34, 0.85), "felt", tn(rng, "#5E7F88", "felt"), True)
    movers = [moving(coll, "DOOR_main", door_leaf(rng, 0.98, 1.97, ["#8B5434", "#7F4B2F", "#965E3C"], ["#6B452C", "#74503A"], 4, "Z"), (-0.49, YF + 0.10, ZB + 0.045), open=1.62, w=0.98, h=1.97, label="开门")]

    # ---- 窗：左边一扇大的带花箱晒太阳，右边一扇在门廊里
    SASH = ["#E3D8BE", "#D9CDB2"]
    for x, z, w, h, pn, sw in ((-2.25, 1.34, 1.10, 1.00, (2, 3), 0.50), (1.83, 1.34, 0.94, 0.90, (2, 2), 0.42)):
        g.merge(window(rng, w, h, SASH, TRIM, pn), (x, YF, z))
        g.merge(shutter(rng, sw, h + 0.04, GREEN, broken=w < 1), (x - w / 2 - 0.05, YF - 0.115, z - 0.02), math.pi + 0.10)
        g.merge(shutter(rng, sw, h + 0.04, GREEN), (x + w / 2 + 0.05, YF - 0.115, z - 0.02), -0.16 if w < 1 else -0.30)
        mark(coll, "window_%s" % ("a" if w > 1 else "b"), (x, YF - 0.12, z + h / 2))
    g.merge(flowerbox(rng, 1.26, ["#D8453C", "#F4EFE0", "#E8788C", "#D8453C", "#F2B838", "#F4EFE0"]), (-2.25, YF - 0.03, 1.27))
    g.merge(window(rng, 0.80, 0.80, SASH, TRIM, (2, 2)), (-1.30, YB, 1.40), math.pi)
    g.merge(window(rng, 0.85, 0.85, SASH, TRIM, (2, 2)), (-XW, 0.725, 1.45), -math.pi / 2)
    mark(coll, "window_c", (-XW - 0.12, 0.725, 1.88), -math.pi / 2)

    # ---- 山墙：竖板 + 阁楼小窗
    GAB = ["#8A6547", "#7D5A3F", "#94704F", "#83624A"]
    boards(g, rng, (XW - 0.05, YF, 0), (0, 1, 0), (0, 0, 1), YB - YF, 3.05, lambda s: line(YF + s) - 0.02, GAB, holes=[(1.18, 1.72, 3.55, 4.13)])
    boards(g, rng, (-XW + 0.05, YF, 0), (0, 1, 0), (0, 0, 1), YB - YF, 3.05, lambda s: line(YF + s) - 0.02, ["#9A7452", "#8E6A4A", "#A57F5A"], holes=[(1.65, 2.35, 3.45, 4.17)])
    g.merge(window(rng, 0.54, 0.58, SASH, TRIM, (2, 2), 0.07, fw=0.07), (XW, YF + 1.45, 3.55), math.pi / 2)
    g.merge(window(rng, 0.70, 0.72, SASH, TRIM, (2, 2), 0.07, fw=0.07), (-XW, YF + 2.0, 3.45), -math.pi / 2)
    for sx in (-1, 1):
        g.merge(shutter(rng, 0.30, 0.74, GREEN), (-XW - 0.10, YF + 2.0 + sx * 0.40, 3.44), -math.pi / 2 + (math.pi + 0.2 if sx > 0 else -0.2))
        log(g, rng, (sx * (XW - 0.02), YF + 0.04, 3.10), (sx * (XW - 0.02), YB - 0.04, 3.10), 0.10, 0.10, tn(rng, SHADY if sx > 0 else SUNNY, "wood"), sides=8)
    mark(coll, "window_attic", (XW + 0.12, YF + 1.45, 3.84), math.pi / 2)

    # ---- 屋面
    ov, x0, W = 0.52, -4.08, 8.16
    n = np.array([0, -si, co])
    of = np.array([x0, YF - ov * co, ZE - ov * si]) + n * 0.10
    L = (YR - YF) / co + ov + 0.03
    PX0, PYE, PZE = -1.32, -3.22, 2.62                                             # 门廊屋面：左缘、檐口
    pv = np.array([0, -0.95 - PYE, 3.62 - PZE])
    PL, pn = float(np.linalg.norm(pv)), unit(np.cross((1, 0, 0), pv))
    dx, dw = -2.12, 0.56                                                           # 老虎窗中心、半宽
    keep = lambda c, v: not (x0 + c > PX0 + 0.05 and v < 0.93) and not (abs(x0 + c - dx) < dw - 0.12 and 0.98 < v < 2.2) and not (3.52 < x0 + c and 3.10 < v < 3.3)
    shingles(g, rng, of, (1, 0, 0), (0, co, si), W, L, SHK, 3, moss=0.10, keep=keep)
    ob_ = np.array([-x0, YB + ov * co, ZE - ov * si]) + np.array([0, si, co]) * 0.10
    shingles(g, rng, ob_, (-1, 0, 0), (0, -co, si), W, L, SHK, 5, moss=0.26, expo=0.27, wid=(0.20, 0.40))
    po = np.array([PX0, PYE, PZE]) + pn * 0.06
    PW = 3.78 - PX0
    shingles(g, rng, po, (1, 0, 0), pv, PW, PL, SHK, 4, moss=0.14)
    dkw = K.tint_of("#7A6048", MEAN["wood"])
    under(g, rng, of, (1, 0, 0), (0, co, si), W, 1.0, dkw, hi=lambda s: PX0 - x0)
    under(g, rng, of + np.array([0, co, si]) * 1.0, (1, 0, 0), (0, co, si), W, L - 1.0, dkw, bw=0.5)
    under(g, rng, ob_, (-1, 0, 0), (0, -co, si), W, L, dkw, bw=0.45)
    under(g, rng, po, (1, 0, 0), pv, PW, PL, dkw)
    # 椽头
    for x in np.r_[np.arange(-3.85, -1.45, 0.48)]:
        a = np.array([x, YF - (ov - 0.05) * co, ZE - (ov - 0.05) * si]) + n * -0.03
        beam(g, rng, a, a + np.array([0, co, si]) * 0.9, 0.085, 0.12, tn(rng, TRIM, "wood"), up=n)
    for x in np.arange(-3.85, 3.9, 0.55):
        a = np.array([x, YB + (ov - 0.05) * co, ZE - (ov - 0.05) * si]) + np.array([0, si, co]) * -0.03
        beam(g, rng, a, a + np.array([0, -co, si]) * 0.9, 0.085, 0.12, tn(rng, TRIM, "wood"), up=(0, si, co))
    for x in np.arange(PX0 + 0.22, 3.7, 0.56):
        a = np.array([x, PYE, PZE]) + unit(pv) * 0.06 - pn * 0.055
        beam(g, rng, a, a + unit(pv) * 2.0, 0.08, 0.10, tn(rng, TRIM, "wood"), up=pn)
    # 封檐板：顶端交叉出头
    for sx in (-1, 1):
        x = sx * 4.09
        for s, dy in ((1, co), (-1, -co)):
            nn = np.array([0, -s * si, co])
            a = np.array([x + 0.022 * s, YF if s > 0 else YB, ZE]) + np.array([0, -dy, -si]) * (ov + 0.03) + nn * 0.055
            cut0 = 0.92 if sx > 0 and s > 0 else 0.0                                  # 右前坡下半截被门廊屋面接走了
            beam(g, rng, a + np.array([0, dy, si]) * cut0, a + np.array([0, dy, si]) * (L + 0.30), 0.042, 0.21, tn(rng, ["#6F4F38", "#7D5B40"], "wood"), up=nn, segs=8, warp=0.010)
    for x in (PX0 - 0.01, 3.79):
        a = np.array([x, PYE, PZE]) - unit(pv) * 0.03 + pn * 0.01
        beam(g, rng, a, a + unit(pv) * (PL + (0.0 if x > 0 else 0.02)), 0.042, 0.19, tn(rng, ["#6F4F38", "#7D5B40"], "wood"), up=pn, segs=5, warp=0.008)
    for i in range(4):                                                              # 压脊板
        a, b = -4.14 + i * 2.07, -4.14 + (i + 1) * 2.07 + 0.04
        for s in (-1, 1):
            nn = np.array([0, s * si, co])
            c = np.array([0, YR, ZR + 0.205]) + np.array([0, s * co, -si]) * 0.10
            beam(g, rng, c + [a, 0, 0.012 * (i % 2)], c + [b, 0, 0.012 * (i % 2)], 0.21, 0.034, tn(rng, ["#7B6A58", "#8A7763", "#6F6051"], "wood"), up=nn, segs=4)

    # ---- 老虎窗
    fy, zb, ze, zp = -1.00, line(-1.00) + 0.02, 4.30, 4.90
    boards(g, rng, (dx - dw, fy, 0), (1, 0, 0), (0, 0, 1), 2 * dw, zb - 0.05, lambda s: ze + (zp - ze) * (1 - abs(s / dw - 1)) - 0.03, GAB, holes=[(dw - 0.29, dw + 0.29, zb + 0.20, zb + 0.80)], wid=(0.13, 0.19))
    g.merge(window(rng, 0.58, 0.60, SASH, GREEN, (2, 2), 0.06, fw=0.065), (dx, fy - 0.01, zb + 0.20))
    mark(coll, "window_dormer", (dx, fy - 0.12, zb + 0.5))
    for s in (-1, 1):
        q = K.Piece([(dx + s * dw, fy, zb - 0.1), (dx + s * dw, 0.0, zb - 0.1), (dx + s * dw, 0.0, ze), (dx + s * dw, fy, ze)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)])
        g.add(q.box_uv(rng), "wood", tn(rng, GAB, "wood"))
        beam(g, rng, (dx + s * (dw - 0.02), fy - 0.02, zb - 0.06), (dx + s * (dw - 0.02), fy - 0.02, ze), 0.09, 0.09, tn(rng, TRIM, "wood"), up=(1, 0, 0))
        k = np.array([s * dw, 0, ze - zp])
        k = k / np.linalg.norm(k)                                                    # 沿坡向下
        lo = np.array([dx, fy - 0.24, zp + 0.05]) + k * 0.98
        u = (0, 1, 0) if s > 0 else (0, -1, 0)
        o = lo if s > 0 else lo + [0, 1.44, 0]
        shingles(g, rng, o, u, -k, 1.44, 0.98, SHK, 8 + s, expo=0.19, wid=(0.12, 0.24), th=0.024)
        under(g, rng, o, u, -k, 1.44, 0.98, dkw, bw=0.5, drop=0.03)
        beam(g, rng, np.array([dx, fy - 0.255, zp + 0.03]) + k * 1.02, np.array([dx, fy - 0.255 - 0.01 * s, zp + 0.03]) - k * 0.03, 0.036, 0.13, tn(rng, ["#6F4F38", "#7D5B40"], "wood"), up=np.cross(k, (0, 1, 0)) * s)
    beam(g, rng, (dx, fy - 0.28, zp + 0.105), (dx, 0.35, zp + 0.105), 0.16, 0.05, tn(rng, "#7B6A58", "wood"))

    # ---- 石烟囱：下宽上窄，肩上铺斜石
    CH = STONE
    for a, b, y, d, z0, z1 in ((3.42, 4.26, 0.55, 1.70, -0.50, 2.80), (3.44, 4.12, 0.80, 1.46, 2.95, 6.30)):
        sz = (0.46, 0.28) if z1 < 4 else (0.38, 0.25)
        stones(g, rng, (a, y), (b, y), z0, z1, (0, -1), 0.22, sz, CH, GRAY, bulge=0.035)
        stones(g, rng, (b, y), (b, d), z0, z1, (1, 0), 0.22, sz, CH, GRAY, bulge=0.035)
        stones(g, rng, (b, d), (a, d), z0, z1, (0, 1), 0.22, sz, CH, GRAY, bulge=0.035)
        if z1 > 5:
            stones(g, rng, (a, d), (a, y), 4.55, z1, (-1, 0), 0.22, sz, CH, bulge=0.035)
        g.add(box(rng, a + 0.10, b - 0.10, y + 0.10, d - 0.10, z0, z1 - 0.12), "stonedry", K.tint_of("#5B5348", MEAN["stone"]))
    for (cx, cy, sx, sy, rx, ry) in ((3.85, 0.66, 0.92, 0.36, 0.62, 0), (3.85, 1.59, 0.92, 0.36, -0.62, 0), (4.20, 1.12, 0.26, 0.86, 0, 0.62)):
        g.add(K.stone(rng, sx, sy, 0.13, n=3, corner=0.2, rough=0.04).turn(rx, ry, 0).move(cx, cy, 2.89), "stone", tn(rng, CH, "stone"), True)
    for i, (cx, cy, sx, sy) in enumerate(((3.78, 0.84, 0.90, 0.28), (3.78, 1.42, 0.90, 0.28), (3.46, 1.13, 0.26, 0.62), (4.10, 1.13, 0.26, 0.62))):
        g.add(K.stone(rng, sx, sy, 0.115, n=2, corner=0.22, rough=0.04).move(cx, cy, 6.34 + 0.008 * i), "stone", tn(rng, CH, "stone"), True)
    g.add(K.lathe([(0.17, 6.34), (0.155, 6.52), (0.135, 6.62), (0.165, 6.64), (0.165, 6.70), (0.12, 6.70), (0.11, 6.40)], 12, rng, 0.012).move(3.78, 1.13, 0), "clay", tn(rng, "#B0683F", "clay"), True)
    mark(coll, "smoke_main", (3.80, 1.13, 6.74), size=1.0)
    ivy(g, rng, [(4.30, 0.62, -0.35), (4.30, 0.66, 0.9), (4.29, 0.86, 1.9), (4.22, 1.15, 2.9), (4.17, 1.02, 3.7)], 0.42, (1, -0.25, 0), 430)
    ivy(g, rng, [(4.02, 0.50, -0.35), (3.95, 0.50, 0.7), (3.85, 0.50, 1.5)], 0.26, (0.1, -1, 0), 130)

    # ---- 门廊
    fl = ["#A58B6C", "#9A8062", "#B0967A", "#8F775C", "#A8927A"]
    x = -1.12
    while x < 3.48:
        w = rng.uniform(0.16, 0.23)
        beam(g, rng, (x + w / 2, -2.92 + rng.uniform(-0.025, 0.02), ZB - 0.022), (x + w / 2, YF + 0.02, ZB - 0.022), w * 0.965, 0.045, tn(rng, fl, "wood", 0.06), segs=3)
        x += w
    beam(g, rng, (-1.12, -2.84, 0.29), (3.50, -2.84, 0.29), 0.12, 0.17, tn(rng, TRIM, "wood"), segs=6)
    for xx in (-1.06, 3.44):
        beam(g, rng, (xx, -2.86, 0.29), (xx, YF, 0.29), 0.12, 0.17, tn(rng, TRIM, "wood"))
    for xx in (-0.98, 0.85, 2.1, 3.36):
        for z in (-0.32, -0.08, 0.13):
            g.add(K.stone(rng, 0.36, 0.34, 0.22, n=2).move(xx + rng.uniform(-0.02, 0.02), -2.76, z), "stone", tn(rng, STONE, "stone", 0.06), True)
    for a, b, k in (((-0.86, -2.72), (3.26, -2.72), 19), ((3.38, -2.62), (3.38, YF - 0.05), 6), ((-1.02, YF - 0.05), (-1.02, -2.62), 6)):      # 廊下的围裙板
        a, b = np.array(a), np.array(b)
        for i in range(k):
            q = a + (b - a) * (i + 0.5) / k
            beam(g, rng, (*q, -0.50), (*q, 0.24 + rng.uniform(-0.02, 0.0)), 0.026, float(np.linalg.norm(b - a)) / k * 0.93, tn(rng, ["#7E6A54", "#6F5C48", "#8A755D"], "wood", 0.07), up=(*(b - a), 0), segs=2)
        g.add(quad((*a, -0.6), (*b, -0.6), (*b, 0.3), (*a, 0.3)).box_uv(rng).move(-0.04 * np.sign(b - a)[1], 0.04 * np.sign(b - a)[0], 0), "wood", K.tint_of("#4A3D32", MEAN["wood"]))
    POST = ["#A98660", "#9B7A56", "#B4946E"]
    for xx in (-0.98, 0.86, 3.36):
        log(g, rng, (xx, -2.72, ZB), (xx + rng.uniform(-0.02, 0.02), -2.70, 2.55), 0.088, 0.074, tn(rng, POST, "wood"), caps=(False, False), sides=9, wob=0.02)
        g.add(K.stone(rng, 0.26, 0.26, 0.10, n=2).move(xx, -2.72, ZB + 0.03), "stone", tn(rng, STONE, "stone"), True)
        for s in (-1, 1):
            if (xx < 0 and s < 0) or (xx > 3 and s > 0):
                continue
            t = np.linspace(0, 1, 5)
            pole(g, rng, np.stack([xx + s * 0.48 * t ** 0.8, np.full(5, -2.71), 1.98 + 0.55 * t ** 1.5 + 0.02 * np.sin(t * 6)], 1), np.linspace(0.045, 0.034, 5), tn(rng, POST, "wood"), sides=7)
    log(g, rng, (-1.24, -2.71, 2.60), (3.66, -2.71, 2.60), 0.088, 0.080, tn(rng, POST, "wood"), sides=9)
    for xx in (-0.98, 3.36):                                                        # 门廊两头：梁 + 三角封板
        log(g, rng, (xx, -2.95, 2.62), (xx, YF, 2.62), 0.075, 0.075, tn(rng, POST, "wood"), caps=(True, False), sides=8)
        boards(g, rng, (xx, -2.68, 0), (0, 1, 0), (0, 0, 1), 1.40, 2.66, lambda s: PZE + (-2.68 + s - PYE) * pv[2] / pv[1] - 0.05, GAB, wid=(0.15, 0.22), rag=0)
    rails = [((0.95, -2.71), (3.28, -2.71)), ((3.36, -2.62), (3.36, YF - 0.02)), ((-0.98, -2.62), (-0.98, YF - 0.02))]
    for a, b in rails:
        a, b = np.array(a), np.array(b)
        l = np.linalg.norm(b - a)
        for z, r in ((1.18, 0.040), (0.62, 0.030)):
            m = (a + b) / 2
            pole(g, rng, [(*a, z), (*(a * 0.6 + b * 0.4), z + rng.uniform(-0.012, 0.018)), (*m, z + 0.01), (*b, z)], r, tn(rng, POST, "wood"), sides=7)
        k = max(2, int(l / 0.21))
        for i in range(k):
            q = a + (b - a) * (i + 0.5) / k + rng.normal(0, 0.012, 2)
            pole(g, rng, [(*q, 0.60), (*(q + rng.normal(0, 0.012, 2)), 0.90), (*q, 1.17)], 0.019 * rng.uniform(0.85, 1.2), tn(rng, POST, "wood", 0.08), sides=5, caps=False)
    for y0, z in ((-2.90, 0.265), (-3.24, 0.10)):                                     # 两级台阶
        for j in range(2):
            beam(g, rng, (-0.78 + rng.uniform(-0.02, 0.02), y0 - 0.085 - 0.17 * j, z - 0.025), (0.70, y0 - 0.085 - 0.17 * j, z - 0.025), 0.165, 0.055, tn(rng, fl, "wood", 0.06), segs=3)
        beam(g, rng, (-0.72, y0 - 0.30, z - 0.14), (0.64, y0 - 0.30, z - 0.14), 0.03, 0.18, tn(rng, TRIM, "wood"), segs=2)
        for xx in (-0.72, 0.64):
            beam(g, rng, (xx, y0 + 0.05, z - 0.17), (xx, y0 - 0.32, z - 0.17), 0.06, 0.24, tn(rng, TRIM, "wood"))
    g.add(K.stone(rng, 1.25, 0.46, 0.20, n=4, corner=0.2, rough=0.04).move(-0.05, -3.78, -0.14), "stone", tn(rng, STONE, "stone"), True)

    # ---- 生活痕迹：玉米、草束、提灯、扫帚、木桶、柴垛、花圃
    for x, y, z, w in ((-3.30, YF - 0.27, 2.70, "c"), (-3.05, YF - 0.27, 2.70, "h"), (-1.45, YF - 0.27, 2.72, "c"), (1.30, -2.62, 2.52, "c"), (1.62, -2.62, 2.52, "h"), (1.95, -2.62, 2.52, "l"), (2.28, -2.62, 2.52, "c")):
        g.merge(corn(rng, 5, 0.12) if w == "c" else herbs(rng) if w == "h" else herbs(rng, 0.38, ("#8E8A6A", "#7C8060"), "#9B7FC0"), (x, y, z), rng.uniform(0, 6))
    g.merge(lantern(rng), (-0.68, -1.58, 2.42))
    beam(g, rng, (-0.68, YF + 0.05, 2.43), (-0.68, -1.66, 2.43), 0.03, 0.03, 1.2, mat="iron", warp=0.0, chip=0)
    mark(coll, "lantern_porch", (-0.68, -1.58, 2.18))
    pole(g, rng, [(0.80, -1.47, ZB + 0.28), (0.86, -1.43, 1.75)], 0.014, tn(rng, "#B69A6E", "wood"), sides=5)            # 扫帚
    p = K.lathe([(0.10, 0.0), (0.085, 0.10), (0.045, 0.26), (0.018, 0.32)], 9, rng, 0.10).turn(0.02, 0.04, 0)
    p.uv = p.uv[:, ::-1]
    g.add(p.move(0.79, -1.475, ZB), "hay", tn(rng, "#C49A50", "hay"), True)
    g.merge(bucket(rng), (3.02, -1.62, ZB))
    for a, h in ((0.4, 0.42), (2.2, 0.36), (4.0, 0.46), (5.3, 0.33)):
        foliage(g, rng, (3.02 + 0.05 * math.cos(a), -1.62 + 0.05 * math.sin(a), ZB + h), (0.12, 0.12, 0.10), 26, (0.07, 0.12), sway=0.01)
        for _ in range(5):
            b = rng.uniform(0, 6)
            bloom(g, rng, np.array([3.02 + 0.13 * math.cos(b), -1.62 + 0.13 * math.sin(b), ZB + h + rng.uniform(0.0, 0.10)]), (math.cos(b) * 0.6, math.sin(b) * 0.6, 0.7), 0.05, "#F4EFE0" if h > 0.4 else "#E8A0B0", sway=0.012)
    firewood(g, rng, -1.20, 0.38, -0.30, 1.00, 3.62, 4.02, "x")
    for y in (-1.28, 0.44):
        pole(g, rng, [(3.98, y, -0.5), (3.99, y, 1.15)], 0.035, tn(rng, POST, "wood"))
    for i in range(3):
        beam(g, rng, (3.56 + 0.18 * i, -1.36, 1.13 - 0.05 * i), (3.56 + 0.18 * i, 0.50, 1.15 - 0.05 * i), 0.19, 0.03, tn(rng, ["#8D7C69", "#7E6E5C"], "wood"), up=(0.27, 0, 1))
    for i, (x, h, k) in enumerate(((-3.55, 0.30, "#F4EFE0"), (-3.15, 0.44, "#C96FA8"), (-2.70, 0.28, "#F2C23E"), (-2.30, 0.36, "#E8788C"), (-1.90, 0.27, "#F4EFE0"), (-1.50, 0.42, "#8E78C8"))):
        c = np.array([x, YF - 0.52 + 0.06 * math.sin(i * 2.3), -0.10])
        foliage(g, rng, c + [0, 0, h * 0.42], (0.26, 0.20, h * 0.55), 64, (0.08, 0.15), sway=0.02, wide=0.45)
        blades(g, rng, c, 12, h * 1.1, 0.030, ("#3F7A36", "#5E9A34", "#86B83F"), out=(0, -0.3, 0), sway=0.04, spread=0.2, nrm=(-0.2, -0.4, 0.8))
        for _ in range(14):
            a, b = rng.uniform(0, 6.28), rng.uniform(0, 1) ** 0.6
            q = c + [0.27 * b * math.cos(a), 0.20 * b * math.sin(a) - 0.03, h * (1.08 - 0.38 * b * b) + rng.uniform(-0.02, 0.05)]
            bloom(g, rng, q, (0.4 * math.cos(a) * b, -0.55 + 0.3 * math.sin(a), 0.8), rng.uniform(0.042, 0.062), k, sway=0.03)
    for i in range(7):
        g.add(K.stone(rng, rng.uniform(0.24, 0.40), 0.22, 0.20, n=2).turn(0, 0, rng.normal(0, 0.2)).move(-3.72 + 0.40 * i, YF - 0.84 + 0.05 * math.sin(i * 1.7), -0.10), "stone", tn(rng, STONE, "stone", 0.06), True)

    # ---- 会动的：风铃、摇椅
    b = Geo()
    pole(b, rng, [(0, 0, 0), (0, 0, -0.10)], 0.005, tn(rng, "#8A6A3A", "hay"), "hay", 4)
    b.add(K.lathe([(0.068, -0.235), (0.074, -0.225), (0.060, -0.165), (0.040, -0.120), (0.015, -0.102), (0.0, -0.100)], 14), "clay", tn(rng, "#5E8E96", "clay"), True)
    b.add(K.lathe([(0.0, -0.13), (0.052, -0.17), (0.062, -0.23)], 12), "clay", tn(rng, "#33474A", "clay"), True)
    b.add(K.lathe([(0.0755, -0.226), (0.0765, -0.218), (0.0735, -0.208)], 14), "clay", tn(rng, "#E8DDBE", "clay"), True)
    pole(b, rng, [(0, 0, -0.12), (0, 0, -0.34)], 0.0035, tn(rng, "#8A6A3A", "hay"), "hay", 4, sway=0.004)
    b.add(K.stone(rng, 0.03, 0.03, 0.03, n=1, corner=0.6, cuts=0).move(0, 0, -0.225), "iron", 1.3, True)
    for s in (1, -1):
        b.add(K.sheet(lambda u, v: np.stack([-0.032 + 0.064 * u, 0.012 * np.sin(v * 5) * s ** 0 + 0 * u, -0.34 - 0.22 * v], 1), 1, 6, 0.06, 0.22, flip=s < 0), "clay", tn(rng, "#EDE2C4", "clay"), True)
    movers.append(moving(coll, "BELL_chime", b, (0.40, -2.98, 2.60), wind=1, swing=0.32, sound="chime", label="摇风铃"))
    pole(g, rng, [(0.40, -2.60, 2.66), (0.40, -2.98, 2.62), (0.40, -3.00, 2.60)], 0.010, 1.3, "iron", 5)
    mark(coll, "bell_chime", (0.40, -2.98, 2.40), sound="chime")
    movers.append(moving(coll, "ROCK_chair", rocking_chair(rng), (2.62, -2.02, ZB), -0.35, axis="x", swing=0.16, label="坐摇椅"))
    mark(coll, "seat_chair", (2.60, -2.04, ZB + 0.47), -0.35, high=0.47)
    mark(coll, "door_main", (0, YF - 0.35, ZB))

    g.tone(lambda V: 1 - 0.20 * SS(0.75, -0.05, V[:, 2]))
    g.tone(lambda V: np.where((np.abs(V[:, 0]) < 0.72) & (V[:, 1] > YF + 0.16) & (V[:, 1] < 0.0) & (V[:, 2] > 0.3) & (V[:, 2] < 2.6), 0.62 - 0.22 * SS(YF + 0.2, -0.2, V[:, 1]), 1.0), ("glass", "lamp"))
    g.warp(warp)
    body = g.to_object("loghouse_body", coll)

    # ---- 碰撞与可站面
    col(coll, "house", -XW, XW, YF, YB, -0.6, 3.0)
    col(coll, "gable1", -XW, XW, YF + 0.55, YB - 0.55, 3.0, 3.7)
    col(coll, "gable2", -XW, XW, YF + 1.15, YB - 1.15, 3.7, 4.5)
    col(coll, "dormer", dx - dw, dx + dw, fy, 0.0, 3.4, 4.6)
    col(coll, "chimney", 3.42, 4.24, 0.60, 1.66, -0.6, 2.95)
    col(coll, "chimney_top", 3.46, 4.10, 0.82, 1.44, 2.95, 6.4)
    col(coll, "woodpile", 3.5, 4.04, -1.32, 0.48, -0.4, 1.1)
    for i, xx in enumerate((-0.98, 0.86, 3.36)):
        col(coll, "post%d" % i, xx - 0.09, xx + 0.09, -2.80, -2.62, 0, 2.6)
    col(coll, "rail_front", 0.92, 3.36, -2.76, -2.66, 0, 1.2)
    col(coll, "rail_right", 3.31, 3.41, -2.7, YF, 0, 1.2)
    col(coll, "rail_left", -1.03, -0.93, -2.7, YF, 0, 1.2)
    walk(coll, "porch", quad((-1.12, -2.93, ZB), (3.5, -2.93, ZB), (3.5, YF, ZB), (-1.12, YF, ZB)))
    walk(coll, "steps", quad((-0.80, -3.86, -0.12), (0.72, -3.86, -0.12), (0.72, -2.93, ZB), (-0.80, -2.93, ZB)))
    walk(coll, "roof_front_l", slope(of, (1, 0, 0), (0, co, si), PX0 - x0, L, 3, 4), warp)
    walk(coll, "roof_front_r", slope(of + np.array([PX0 - x0, 0, 0]) + np.array([0, co, si]) * 1.0, (1, 0, 0), (0, co, si), W - (PX0 - x0), L - 1.0, 5, 3), warp)
    walk(coll, "roof_back", slope(ob_, (-1, 0, 0), (0, -co, si), W, L, 7, 4), warp)
    walk(coll, "roof_porch", slope(po, (1, 0, 0), pv, PW, PL, 5, 2), warp)
    return finish(coll, body, movers, -0.24)


def mirror(g):
    """左右翻面（对开门的另一扇）。"""
    g.V = [v * [-1, 1, 1] for v in g.V]
    g.nr = [v * [-1, 1, 1] for v in g.nr]
    for i, (L, T_) in enumerate(zip(g.L, g.T)):
        e = np.r_[0, np.cumsum(T_)]
        o = np.concatenate([np.arange(b - 1, a - 1, -1) for a, b in zip(e[:-1], e[1:])])
        g.L[i], g.uv[i] = L[o], g.uv[i][o]
    return g


def ladder(g, rng, a, b, w, n, pal):
    """梯子：a、b 为两头中点，w 为宽（沿 X）。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    for s in (-1, 1):
        pole(g, rng, [a + [s * w / 2, 0, 0], (a + b) / 2 + [s * w / 2 * 0.95, 0.01, 0], b + [s * w / 2 * 0.88, 0, 0]], 0.030, tn(rng, pal, "wood"), sides=6)
    for i in range(n):
        q = a + (b - a) * (i + 0.7) / n
        pole(g, rng, [q - [w * 0.52, 0, 0], q + [w * 0.52, 0, 0.01]], 0.019, tn(rng, pal, "wood", 0.08), sides=5)
    return g


def fork(g, rng, foot, top, pal=("#B08E62", "#A5845A")):
    """草叉：齿朝上靠着墙。"""
    foot, top = np.asarray(foot, float), np.asarray(top, float)
    d = unit(top - foot)
    pole(g, rng, [foot, foot + (top - foot) * 0.5 + [0.01, 0, 0], top], 0.016, tn(rng, list(pal), "wood"), sides=6)
    s = unit(np.cross(d, (1.0, 0.3, 0)))
    s = unit(np.cross(d, s))
    for k in (-1, 0, 1):
        pole(g, rng, [top, top + s * 0.075 * k + d * 0.05, top + s * 0.085 * k + d * 0.18, top + s * 0.075 * k + d * 0.34], [0.010, 0.009, 0.007, 0.003], 1.6, "iron", sides=5)
    return g


# ============================================================================ 谷仓
def barn():
    """6.0 × 4.4。山墙朝前的双坡大屋顶，屋脊前端挑出一截遮住吊钩；褪色赭红竖板墙，对开大门里面能走进去。地面往 +X 一侧低 0.6 m。"""
    rng = np.random.default_rng(23)
    coll, g = K.ensure_coll("AST_barn"), Geo()
    XW, YF, YB, HB, ZE, ZR, OV = 3.0, -2.2, 2.2, 0.50, 2.62, 5.50, 0.52
    th = math.atan2(ZR - ZE, XW)
    co, si = math.cos(th), math.sin(th)
    line = lambda x: ZE + (XW - abs(x)) * math.tan(th)
    GRAY = lambda x, y: -0.36 - 0.092 * x
    RED, FIX = ["#A8563F", "#9B4C39", "#B0654A", "#8F4636", "#A35A45"], ["#B4946A", "#A98A64", "#9C8B78"]
    TRIM, FRAME = ["#A2917A", "#978670", "#AD9B82"], ["#8A6E50", "#7C6248", "#957A5A"]
    SHK = ["#5E5650", "#6E655C", "#7F7468", "#8E8172", "#9C8F7E", "#A28D6B"]

    def warp(V):
        V = V.copy()
        x, y, z = V.T.copy()
        k = SS(2.2, 3.4, z)
        V[:, 2] -= 0.13 * SS(2.6, 5.4, z) * np.exp(-((y - 0.3) / 1.5) ** 2) - 0.03 * k * K.perlin(x * 0.7, y * 0.7, 3)
        V[:, 0] += 0.030 * np.maximum(z - 0.6, 0) * SS(2.4, 5.0, z) + k * 0.04 * K.perlin(y * 0.5, z * 0.6, 4)
        V[:, 1] += k * 0.03 * K.perlin(x * 0.5, z * 0.5, 8)
        return V

    # ---- 石脚与地面
    for p0, p1, out in (((-3.12, YF - 0.08), (-1.24, YF - 0.08), (0, -1)), ((1.24, YF - 0.08), (3.12, YF - 0.08), (0, -1)), ((3.12, YF - 0.08), (3.12, YB + 0.08), (1, 0)),
                        ((3.12, YB + 0.08), (-3.12, YB + 0.08), (0, 1)), ((-3.12, YB + 0.08), (-3.12, YF - 0.08), (-1, 0))):
        stones(g, rng, p0, p1, -0.95, HB, out, thick=0.32, size=(0.50, 0.28), ground=GRAY, bulge=0.05)
    g.add(box(rng, -3.0, 3.0, YF + 0.04, YB - 0.04, -2.2, -0.03), "stone", K.tint_of("#857C6C", MEAN["stone"]))
    g.add(K.sheet(lambda u, v: np.stack([-2.95 + 5.9 * u, YF - 0.05 + 4.3 * v, 0.012 * K.perlin(u * 9, v * 7, 2)], 1), 12, 9, 5.9, 4.3), "clay", tn(rng, "#94774F", "clay"), True)
    for a, b, c, d in (((-2.80, 2.1), (-2.80, -2.1), 1, 0), ((2.80, -2.1), (2.80, 2.1), -1, 0), ((2.8, 1.88), (-2.8, 1.88), 0, -1), ((-1.24, -1.9), (-2.8, -1.9), 0, 1), ((2.8, -1.9), (1.24, -1.9), 0, 1)):
        q = quad((*a, 0), (*b, 0), (*b, HB), (*a, HB)).box_uv(rng)
        nrm = np.cross(q.V[1] - q.V[0], q.V[3] - q.V[0])
        if nrm @ np.array([c, d, 0]) < 0:
            q = quad((*b, 0), (*a, 0), (*a, HB), (*b, HB)).box_uv(rng)
        g.add(q, "stonedry", tn(rng, STONE, "stone"))
        g.add(quad((*a, HB), (*b, HB), (b[0] - c * 0.3, b[1] - d * 0.3, HB), (a[0] - c * 0.3, a[1] - d * 0.3, HB)).box_uv(rng), "stonedry", tn(rng, STONE, "stone"))

    # ---- 板墙：下半截与山尖分两层，山尖压出来 4 cm；越往下漆越褪
    door, loft, coop = (XW - 1.16, XW + 1.16, 0, 2.40), (XW - 0.52, XW + 0.52, 3.02, 4.14), (0.62, 1.10, 0.62, 1.14)
    tone = lambda c, z: 1.05 - 0.16 * SS(1.6, 0.4, z) + 0.10 * SS(2.6, 4.8, z)
    kw, DK = dict(tones=tone, fix=(0.09, FIX)), 0.40
    boards(g, rng, (-XW, YF, 0), (1, 0, 0), (0, 0, 1), 2 * XW, HB - 0.06, lambda s: 2.70, RED, "paint", holes=[door, coop], inner=(1, DK), **kw)
    boards(g, rng, (-XW, YF - 0.045, 0), (1, 0, 0), (0, 0, 1), 2 * XW, 2.60, lambda s: line(s - XW) - 0.02, RED, "paint", holes=[loft], rag=0.05, inner=(1, DK), **kw)
    boards(g, rng, (XW, YF, 0), (0, 1, 0), (0, 0, 1), YB - YF, HB - 0.06, lambda s: ZE + 0.02, RED, "paint", holes=[(2.75, 3.40, 1.30, 1.92)], inner=(1, DK), **kw)
    boards(g, rng, (-XW, YF, 0), (0, 1, 0), (0, 0, 1), YB - YF, HB - 0.06, lambda s: ZE + 0.02, RED, "paint", holes=[(1.7, 2.3, 1.35, 1.92)], inner=(-1, DK), **kw)
    boards(g, rng, (-XW, YB, 0), (1, 0, 0), (0, 0, 1), 2 * XW, HB - 0.06, lambda s: line(s - XW) - 0.02, RED, "paint", wid=(0.22, 0.32), inner=(-1, DK), **kw)
    for sx in (-1, 1):                                                               # 角柱、腰线
        for y in (YF - 0.03, YB + 0.03):
            beam(g, rng, (sx * (XW + 0.01), y, HB - 0.08), (sx * (XW + 0.01), y, ZE + 0.05), 0.15, 0.15, tn(rng, TRIM, "wood"), up=(1, 0, 0))
        g.merge(window(rng, 0.62, 0.60, ["#CFC2A6"], TRIM, (2, 2), 0.06, fw=0.07), (sx * (XW + 0.02), YF + (3.075 if sx > 0 else 2.0), 1.31 if sx > 0 else 1.35), sx * math.pi / 2)
        mark(coll, "window_%s" % ("r" if sx > 0 else "l"), (sx * (XW + 0.14), YF + (3.075 if sx > 0 else 2.0), 1.62), sx * math.pi / 2)
    beam(g, rng, (-XW - 0.10, YF - 0.09, 2.60), (XW + 0.10, YF - 0.09, 2.62), 0.11, 0.17, tn(rng, TRIM, "wood"), segs=8)
    for i, (z, a, b) in enumerate(((1.02, -1.62, -0.62), (1.21, -1.70, -0.70), (1.41, -1.55, -0.75))):        # 东墙：破洞上钉的三块补板
        beam(g, rng, (XW + 0.035, a, z), (XW + 0.035, b, z + 0.03 * (i - 1)), 0.026, 0.17, tn(rng, FIX, "wood"))
        for y in (a + 0.08, b - 0.08):
            g.add(K.stone(rng, 0.02, 0.026, 0.026, n=1, corner=0.6, cuts=0).move(XW + 0.052, y, z), "iron", 1.4, True)

    # ---- 门框、对开门、阁楼门
    for x in (-1.22, 1.22):
        beam(g, rng, (x, YF - 0.07, -0.05), (x, YF - 0.07, 2.52), 0.20, 0.15, tn(rng, TRIM, "wood"), up=(1, 0, 0))
    beam(g, rng, (-1.42, YF - 0.10, 2.45), (1.42, YF - 0.10, 2.47), 0.22, 0.16, tn(rng, TRIM, "wood"))
    g.add(K.stone(rng, 2.45, 0.42, 0.18, n=5, corner=0.16, rough=0.025).move(0, YF - 0.10, -0.075), "stone", tn(rng, STONE, "stone"), True)
    DOOR = ["#7E4635", "#73402F", "#88503C"]
    leaf = lambda: door_leaf(rng, 1.135, 2.32, DOOR, TRIM, 5, "X", mat="paint", latch=0.90)
    movers = [moving(coll, "DOOR_left", leaf(), (-1.145, YF - 0.09, 0.03), open=-1.95, w=1.135, h=2.32, pair="DOOR_right", label="开谷仓门"),
              moving(coll, "DOOR_right", mirror(leaf()), (1.145, YF - 0.09, 0.03), open=1.95, w=1.135, h=2.32, pair="DOOR_left", label="开谷仓门")]
    mark(coll, "door_main", (0, YF - 0.7, 0.0))
    y = YF - 0.10
    for x in (-0.56, 0.56):
        beam(g, rng, (x, y, 2.96), (x, y, 4.20), 0.10, 0.10, tn(rng, TRIM, "wood"), up=(1, 0, 0))
    beam(g, rng, (-0.70, y, 4.19), (0.70, y, 4.20), 0.12, 0.11, tn(rng, TRIM, "wood"))
    beam(g, rng, (-0.70, y - 0.03, 2.98), (0.70, y - 0.03, 2.98), 0.20, 0.08, tn(rng, TRIM, "wood"))
    g.merge(door_leaf(rng, 0.52, 1.10, DOOR, TRIM, 3, "Z", 0.036, mat="paint"), (-0.60, y - 0.07, 3.03), -2.05)
    g.merge(mirror(door_leaf(rng, 0.52, 1.10, DOOR, TRIM, 3, "Z", 0.036, mat="paint")), (0.60, y - 0.07, 3.03), 2.45)
    haymound(g, rng, (0, YF + 0.14, 2.92), 0.50, 0.42, 0.62, 5, 14, 5, 60)
    for i in range(40):                                                              # 干草从阁楼口挂下来
        x, l = rng.uniform(-0.46, 0.46), rng.uniform(0.10, 0.34)
        q = np.array([x, YF - 0.20, 3.04 + rng.uniform(0, 0.10)])
        e = q + [rng.normal(0, 0.05), -0.06 - 0.05 * rng.random(), -l]
        m = (q + e) / 2 + [0, -0.06, 0.05]
        g.add(K.Piece([q - [0.016, 0, 0], q + [0.016, 0, 0], m + [0.014, 0, 0], m - [0.014, 0, 0], e], [(0, 1, 2, 3), (3, 2, 4)]), "leaf",
              K.to_lin(["#E3C983", "#CFA95A", "#B98F45"][i % 3]) * rng.normal(1, 0.06), True, np.array([0, 0, 0.006, 0.006, 0.02]), (0, -0.7, 0.6))

    # ---- 屋面：前端越近屋脊挑得越远
    hood = lambda v: 0.62 * (np.clip(v / (XW / co + OV), 0, 1) ** 2.2)
    yb, yf = YB + 0.42, YF - 0.46
    L, W = XW / co + OV + 0.02, yb - yf
    slopes = []
    for s in (-1, 1):                                                               # s=-1 西坡，s=1 东坡
        v = np.array([-s * co, 0, si])
        n = np.array([s * si, 0, co])
        u = np.array([0, float(s), 0])
        o = np.array([s * XW, yf if s > 0 else yb, ZE]) - v * OV + n * 0.10
        lo = (lambda q: -float(hood(q))) if s > 0 else None
        hi = None if s > 0 else (lambda q: W + float(hood(q)))
        shingles(g, rng, o, u, v, W, L, SHK, 11 + s, expo=0.25, wid=(0.18, 0.38), th=0.033, lo=lo, hi=hi, moss=0.10 if s < 0 else 0.24)
        under(g, rng, o, u, v, W, L, tn(rng, "#8A6E52", "wood"), bw=0.31, lo=lo, hi=hi)
        slopes.append((o, u, v))
        for y in np.r_[np.linspace(yf + 0.12, yb - 0.10, 9)]:                           # 椽子
            a = np.array([s * XW, y, ZE]) - v * (OV - 0.04) - n * 0.035
            beam(g, rng, a, a + v * (L - 0.10), 0.075, 0.11, tn(rng, FRAME, "wood"), up=n, segs=5)
        a = np.array([s * XW, yf - 0.02, ZE]) - v * (OV + 0.05) + n * 0.055                  # 封檐板跟着挑檐弯出去
        for y0, sg, hd in ((yf - 0.02, -1, True), (yb + 0.02, 1, False)):
            pc = lay(plank(rng, L + 0.24, 0.045, 0.24, segs=10, warp=0.007), a * [1, 0, 1] + [0, y0 + 0.024 * s, 0], v, np.cross(n, v))
            if hd:
                pc.V[:, 1] -= hood((pc.V - a) @ v)
            g.add(pc, "wood", tn(rng, TRIM, "wood"))
    for i in range(3):                                                              # 压脊板
        a, b = yf - 0.66 + i * 1.98, yf - 0.66 + (i + 1) * 1.98 + 0.05
        for s in (-1, 1):
            n = np.array([s * si, 0, co])
            c = np.array([0, 0, ZR + 0.205]) + np.array([s * co, 0, -si]) * 0.10
            beam(g, rng, c + [0, a, 0.012 * (i % 2)], c + [0, b, 0.012 * (i % 2)], 0.21, 0.036, tn(rng, ["#7D7366", "#8C8172"], "wood"), up=n, segs=4)

    # ---- 吊钩：挑梁、滑轮
    beam(g, rng, (0, -1.2, 4.74), (0, -3.42, 4.74), 0.13, 0.17, tn(rng, FRAME, "wood"))
    beam(g, rng, (0, YF - 0.05, 4.30), (0, -2.95, 4.68), 0.09, 0.09, tn(rng, FRAME, "wood"))
    for x in (-0.05, 0.05):
        g.add(box(rng, x - 0.008, x + 0.008, -3.24, -3.16, 4.40, 4.68), "iron", 1.3)
    q = Geo()
    q.add(ringbox(0.045, 0.105, 0.05, 14).turn(0, math.pi / 2, 0), "wood", tn(rng, "#8A6E50", "wood"))
    q.add(K.lathe([(0, -0.055), (0.03, -0.055), (0.03, 0.055), (0, 0.055)], 8).turn(0, math.pi / 2, 0), "iron", 1.4)
    pole(q, rng, [(0, 0.10, 0.0), (0, 0.105, -0.5), (0, 0.10, -1.05)], 0.011, tn(rng, "#B79A62", "hay"), "hay", 5)
    pole(q, rng, [(0, -0.10, 0.0), (0.005, -0.10, -0.4), (0, -0.095, -0.72)], 0.012, tn(rng, "#B79A62", "hay"), "hay", 5)
    a = np.linspace(-1.2, math.pi, 8)
    pole(q, rng, [(0, -0.095, -0.70), (0, -0.095, -0.78)] + [(0, -0.095 - 0.045 * math.cos(t) + 0.045, -0.83 - 0.045 * math.sin(t)) for t in a[::-1]], 0.010, 1.4, "iron", 5)
    p = sheaf(rng, 0.62, 0.17)
    q.merge(p, (0, -0.06, -1.42))
    for t in (0.0, math.pi / 2):
        b = np.linspace(0, math.pi, 7)
        pole(q, rng, np.stack([0.15 * np.cos(b) * math.cos(t), -0.06 + 0.15 * np.cos(b) * math.sin(t), -1.08 + 0.22 * np.sin(b)], 1), 0.009, tn(rng, "#8A6A3A", "hay"), "hay", 4)
    movers.append(moving(coll, "HOIST_hook", q, (0, -3.20, 4.42), wind=1, axis="x", swing=0.10))
    # 屋脊风标：一只张开翅膀的鸟，迎风转
    pole(g, rng, [(0, 1.15, 5.45), (0, 1.15, 6.28)], 0.018, 1.2, "iron", 6)
    q = Geo()
    out = np.array([(-0.46, 0.02), (-0.36, 0.09), (-0.22, 0.10), (-0.10, 0.12), (-0.20, 0.27), (-0.24, 0.42), (-0.16, 0.50), (-0.04, 0.42), (0.07, 0.26), (0.13, 0.13), (0.22, 0.15), (0.29, 0.19), (0.36, 0.18), (0.40, 0.145), (0.49, 0.12), (0.39, 0.105), (0.30, 0.05), (0.14, 0.0), (-0.08, 0.0), (-0.26, 0.03)])[::-1]
    m = len(out)
    V = [(x, -0.012, z + 0.12) for x, z in out] + [(x, 0.012, z + 0.12) for x, z in out]
    tri = [tuple(range(m - 1, -1, -1)), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
    q.add(K.Piece(V, tri), "iron", 1.15)
    pole(q, rng, [(-0.46, 0, 0.05), (0.50, 0, 0.05)], 0.012, 1.2, "iron", 5)
    q.add(K.Piece([(0.48, -0.004, -0.01), (0.62, 0, 0.05), (0.48, 0.004, 0.11)], [(0, 1, 2), (2, 1, 0)]), "iron", 1.2)
    pole(q, rng, [(0, 0, -0.02), (0, 0, 0.14)], 0.026, 1.2, "iron", 6)
    movers.append(moving(coll, "VANE_bird", q, (0.05, 1.15, 6.14), -0.6, wind=1, axis="z", vane=1))

    # ---- 仓内：柱梁、阁楼、梯子、草堆
    IN = ["#8C7256", "#7E664C", "#997E60"]
    for y in (-0.72, 0.42, 2.02):
        for x in (-2.72, 2.72):
            beam(g, rng, (x, y, 0.0), (x, y, 2.62), 0.15, 0.15, tn(rng, IN, "wood"), up=(1, 0, 0))
            beam(g, rng, (x, y, 1.75), (x * 0.74, y, 2.40), 0.09, 0.09, tn(rng, IN, "wood"))
        beam(g, rng, (-2.9, y, 2.46), (2.9, y, 2.46), 0.15, 0.18, tn(rng, IN, "wood"))
    x = -2.88
    while x < 2.86:
        w = rng.uniform(0.20, 0.30)
        beam(g, rng, (x + w / 2, 0.30 + rng.uniform(-0.04, 0.02), 2.575), (x + w / 2, 2.14, 2.575), w * 0.98, 0.04, tn(rng, IN, "wood", 0.06), segs=2)
        x += w
    haymound(g, rng, (-0.75, 1.42, 2.58), 1.95, 0.95, 1.15, 3, 22, 7, 130)
    haymound(g, rng, (-1.75, 1.05, 0.0), 1.10, 1.05, 1.35, 7, 24, 8, 170)
    ladder(g, rng, (1.35, -0.42, 0.0), (1.35, 0.26, 2.98), 0.46, 9, FRAME)
    for x, y, h in ((2.35, 1.55, 1.05), (1.95, 1.70, 0.98), (2.42, 1.08, 0.95)):
        g.merge(sheaf(rng, h, 0.21), (x, y, 0.0), rng.uniform(0, 6))
    for i in range(90):                                                              # 地上散着的草
        c = np.array([rng.uniform(-2.5, 2.5), rng.uniform(-2.6, 1.6), 0.022])
        if c[1] < -2.2 and abs(c[0]) > 1.1:
            continue
        a, l = rng.uniform(0, TAU), rng.uniform(0.10, 0.24)
        d = np.array([math.cos(a), math.sin(a), 0]) * l
        n = np.array([-math.sin(a), math.cos(a), 0]) * 0.012
        zz = 0 if c[1] > -2.25 else -0.30 * (-2.25 - c[1])
        g.add(K.Piece([c - d / 2 - n + [0, 0, zz], c + d / 2 - n * 0.4 + [0, 0, zz], c + d / 2 + n * 0.4 + [0, 0, zz], c - d / 2 + n + [0, 0, zz]], [(0, 1, 2, 3)]), "leaf", K.to_lin(["#D8BC74", "#C6A052", "#E3CB88"][i % 3]), True, 0, (0, 0, 1))
    g.merge(lantern(rng), (0.35, -0.72, 2.37))
    mark(coll, "lantern_in", (0.35, -0.72, 2.12))
    mark(coll, "ladder", (1.35, -0.60, 0.0), math.pi)

    # ---- 门外：石坡道、鸡舍门与小坡道、靠墙的车轮草叉草捆
    R0 = lambda x, y: (y - (YF - 0.25)) * 0.30                                       # 石坡道的面
    for cx, cy, w, h in K.courses(rng, 2.7, 1.30, (0.46, 0.30), 0.3):
        x, y = cx - 1.35, YF - 0.28 - cy
        p = K.stone(rng, w * 0.96, h * 0.95, 0.20, n=2, corner=0.24, rough=0.03, cuts=1)
        g.add(p.turn(0.29, 0, 0).move(x, y, R0(x, y) - 0.10), "stone", tn(rng, STONE, "stone", 0.06), True)
    g.add(quad((-1.32, YF - 0.2, -0.05), (-1.32, YF - 1.5, -0.44), (1.32, YF - 1.5, -0.44), (1.32, YF - 0.2, -0.05)).box_uv(rng), "clay", tn(rng, "#6E5C40", "clay"))
    cx = -XW + 0.86                                                                   # 鸡舍门洞
    beam(g, rng, (cx - 0.31, YF - 0.05, 0.59), (cx + 0.31, YF - 0.05, 0.59), 0.13, 0.06, tn(rng, TRIM, "wood"))
    beam(g, rng, (cx - 0.33, YF - 0.05, 1.18), (cx + 0.33, YF - 0.05, 1.19), 0.10, 0.07, tn(rng, TRIM, "wood"))
    for x in (-0.27, 0.27):
        beam(g, rng, (cx + x, YF - 0.05, 0.58), (cx + x, YF - 0.05, 1.18), 0.09, 0.055, tn(rng, TRIM, "wood"), up=(1, 0, 0))
    g.add(box(rng, cx - 0.33, cx + 0.33, YF + 0.02, YF + 0.42, 0.55, 1.25), "wood", tn(rng, "#6B5642", "wood"))
    g.add(quad((cx - 0.24, YF + 0.012, 0.62), (cx + 0.24, YF + 0.012, 0.62), (cx + 0.24, YF + 0.012, 1.15), (cx - 0.24, YF + 0.012, 1.15)).box_uv(rng), "wood", K.tint_of("#5A4838", MEAN["wood"]))
    haymound(g, rng, (cx, YF - 0.01, 0.60), 0.23, 0.10, 0.07, 4, 10, 3, 34)
    beam(g, rng, (cx + 0.02, YF - 0.075, 1.12), (cx + 0.02, YF - 0.085, 1.62), 0.50, 0.026, tn(rng, FIX, "wood"), up=(0, -1, 0))            # 提起来的小闸板
    a, b = np.array([cx, YF - 0.06, 0.585]), np.array([cx - 0.10, YF - 1.42, -0.20])
    for s in (-1, 1):
        beam(g, rng, a + [0.088 * s, 0, 0], b + [0.088 * s, 0, 0], 0.17, 0.032, tn(rng, TRIM, "wood"), segs=3)
    for i in range(8):
        q = a + (b - a) * (i + 0.7) / 8.2 + [0, -0.012, 0.028]
        beam(g, rng, q - [0.17, 0, 0], q + [0.17, 0, 0], 0.032, 0.024, tn(rng, FIX, "wood"), segs=1)
    wy = -1.18                                                                         # 东墙根
    g.merge(wheel(rng, 0.62), (XW + 0.36, wy, -0.02), R=np.stack([[0, 1, 0], [-0.20, 0, 0.98], [0.98, 0, 0.20]], 1))
    fork(g, rng, (XW + 0.42, -0.28, -0.60), (XW + 0.10, -0.12, 0.92))
    pole(g, rng, [(XW + 0.36, -0.02, -0.60), (XW + 0.09, 0.02, 1.30)], 0.017, tn(rng, FIX, "wood"), sides=6)              # 木耙
    beam(g, rng, (XW + 0.08, -0.26, 1.31), (XW + 0.08, 0.30, 1.29), 0.04, 0.05, tn(rng, FIX, "wood"))
    for i in range(7):
        pole(g, rng, [(XW + 0.09, -0.22 + 0.08 * i, 1.29), (XW + 0.17, -0.22 + 0.08 * i, 1.27)], 0.008, tn(rng, FIX, "wood"), sides=4)
    for x, y, h, t in ((XW + 0.36, 1.62, 0.98, 0.10), (XW + 0.40, 1.98, 0.90, 0.13), (XW + 0.62, 1.78, 0.80, 0.02)):
        q = sheaf(rng, h, 0.20)
        q.V = [v @ K.rot(0, -t, 0).T for v in q.V]
        g.merge(q, (x, y, GRAY(x, 0) - 0.03))
    for x, y, h, t in ((1.94, YF - 0.42, 0.98, 0.12), (2.34, YF - 0.45, 1.06, 0.10), (2.74, YF - 0.40, 0.92, 0.12), (2.18, YF - 0.72, 0.84, 0.05)):   # 门右晒着太阳的草捆
        q = sheaf(rng, h, 0.21)
        q.V = [v @ K.rot(-t, 0, 0).T for v in q.V]
        g.merge(q, (x, y, GRAY(x, 0) - 0.02), rng.uniform(-0.3, 0.3))
    fork(g, rng, (1.50, YF - 0.42, -0.44), (1.56, YF - 0.13, 1.02))
    g.merge(bucket(rng, 0.16, 0.29), (-1.62, YF - 0.50, GRAY(-1.6, 0)))
    g.merge(lantern(rng), (1.58, YF - 0.30, 2.30))
    pole(g, rng, [(1.58, YF - 0.02, 2.20), (1.58, YF - 0.16, 2.33), (1.58, YF - 0.30, 2.31)], 0.012, 1.3, "iron", 5)
    mark(coll, "lantern_door", (1.58, YF - 0.30, 2.06))
    a = np.linspace(-0.6, math.pi + 0.6, 10)                                             # 门楣上钉的马蹄铁
    pole(g, rng, np.stack([0.075 * np.cos(a), np.full(10, YF - 0.225), 2.80 - 0.085 * np.sin(a)], 1), 0.014, 1.5, "iron", 5)
    for i, x in enumerate((-2.78, -2.45, 2.92, 3.30, 3.42, 3.36)):                           # 墙根的草和蒲公英
        y = YF - 0.32 if i < 2 else (YF - 0.25, 0.75, 1.15, -0.55)[i - 2]
        c = np.array([x, y, GRAY(x, 0) - 0.02])
        blades(g, rng, c, 16, 0.42, 0.034, ("#3F7A36", "#5E9A34", "#86B83F"), sway=0.05, spread=0.18, nrm=(-0.2, -0.3, 0.9))
        for _ in range(4):
            bloom(g, rng, c + [rng.normal(0, 0.12), rng.normal(0, 0.12), rng.uniform(0.26, 0.42)], (0, -0.4, 0.9), 0.045, "#F2C52E" if i % 2 else "#F4EFE0", sway=0.05)

    def dim(lo):
        """屋里压暗，越靠大门越亮。"""
        return lambda V: np.where((np.abs(V[:, 0]) < XW - 0.05) & (V[:, 1] > YF + 0.05) & (V[:, 1] < YB - 0.05) & (V[:, 2] > 0.03), lo + 0.30 * SS(-0.9, YF, V[:, 1]) * SS(2.6, 1.0, V[:, 2]), 1.0)

    g.tone(dim(0.40), ("glass", "lamp", "hay", "leaf", "iron", "paint", "shake"))
    g.tone(dim(0.66), ("glass", "lamp", "wood", "clay", "stone", "stonedry", "iron", "paint", "shake"))
    g.warp(warp)
    body = g.to_object("barn_body", coll)
    w = 0.16
    col(coll, "front_l", -XW - 0.1, -1.18, YF - 0.16, YF + w, -0.9, 2.7)
    col(coll, "front_r", 1.18, XW + 0.1, YF - 0.16, YF + w, -0.9, 2.7)
    col(coll, "lintel", -XW, XW, YF - 0.12, YF + 0.10, 2.42, 3.7)
    col(coll, "lintel2", -1.7, 1.7, YF - 0.12, YF + 0.10, 3.7, 4.8)
    col(coll, "right", XW - w, XW + 0.12, YF - 0.1, YB + 0.1, -0.9, 2.62)
    col(coll, "left", -XW - 0.12, -XW + w, YF - 0.1, YB + 0.1, -0.9, 2.62)
    col(coll, "back", -XW - 0.1, XW + 0.1, YB - w, YB + 0.14, -0.9, 3.4)
    col(coll, "back2", -1.9, 1.9, YB - w, YB + 0.10, 3.4, 4.6)
    col(coll, "wheel", XW + 0.12, XW + 0.52, wy - 0.6, wy + 0.6, -0.8, 0.55)
    col(coll, "sheaves", 1.72, 2.95, YF - 0.75, YF - 0.16, -0.8, 0.5)
    col(coll, "DOOR_left", -1.16, 0.0, YF - 0.16, YF - 0.02, -0.4, 2.36)
    col(coll, "DOOR_right", 0.0, 1.16, YF - 0.16, YF - 0.02, -0.4, 2.36)
    walk(coll, "floor", quad((-XW, YF, 0.01), (XW, YF, 0.01), (XW, YB, 0.01), (-XW, YB, 0.01)))
    walk(coll, "sill", quad((-1.22, YF - 0.27, 0.01), (1.22, YF - 0.27, 0.01), (1.22, YF, 0.01), (-1.22, YF, 0.01)))
    walk(coll, "ramp", quad((-1.35, YF - 1.70, -0.45), (1.35, YF - 1.70, -0.45), (1.35, YF - 0.25, 0.01), (-1.35, YF - 0.25, 0.01)))
    walk(coll, "loft", quad((-2.88, 0.28, 2.60), (2.88, 0.28, 2.60), (2.88, 2.14, 2.60), (-2.88, 2.14, 2.60)))
    walk(coll, "hay", K.sheet(lambda u, v: np.stack([-1.75 + (1 - v) * 0.95 * np.cos(u * TAU), 1.05 + (1 - v) * 0.92 * np.sin(u * TAU), 1.25 * (1 - (1 - v) ** 2.3)], 1), 10, 3))
    for (o, u, v), nm in zip(slopes, ("roof_w", "roof_e")):
        walk(coll, nm, slope(o, u, v, W, L, 4, 5), warp)
    return finish(coll, body, movers, -0.5)


# ============================================================================ 牧人小木屋
def hut():
    """4.6 × 3.6。坡很陡：门前（-Y）贴着山，东面和北面（朝村子）悬着，露出两三米高的干垒石台。石阶沿台子南缘从东侧爬上来。草皮屋顶。"""
    rng = np.random.default_rng(37)
    coll, g = K.ensure_coll("AST_hut"), Geo()
    TX0, TX1, TY0, TY1 = -2.35, 2.95, -2.15, 1.95                                    # 石台
    XA, XB, YF, YB, ZE, YR = -2.0, 1.6, -0.95, 1.65, 2.12, 0.35                         # 屋身
    TAN = math.tan(math.radians(39))
    ZR = ZE + (YR - YF) * TAN
    GR = lambda x, y: -1.38 - 0.385 * x - 0.277 * y                                    # 落点的坡面
    WALL, TRIM = ["#A4977F", "#B0A28A", "#958871", "#AB9775", "#9C8C74", "#8D8272"], ["#7E664C", "#725B43", "#8B7256"]
    DRY = ["#ACA08A", "#9C9589", "#B0A07E", "#8F8A7F", "#A59A84", "#878479", "#A08E70"]

    def warp(V):
        """石台下宽上窄；屋顶塌一点、整屋朝坡下歪一点。"""
        V = V.copy()
        x, y, z = V.T.copy()
        d = np.maximum(-z - 0.1, 0) * 0.075
        inn = (x > TX0 - 0.35) & (x < TX1 + 0.45) & (y > TY0 - 0.30) & (y < TY1 + 0.45)
        V[:, 0] += np.where(inn, d * np.clip((x - 0.3) / 2.65, -1, 1), 0)
        V[:, 1] += np.where(inn, d * np.clip((y + 0.1) / 2.05, -1, 1), 0)
        k = SS(1.9, 3.0, z)
        V[:, 2] -= 0.10 * SS(2.0, 3.1, z) * np.exp(-((x + 0.1) / 1.2) ** 2) - 0.03 * k * K.perlin(x, y, 2)
        V[:, 0] += 0.028 * np.maximum(z, 0) * SS(0.3, 2.0, z)
        return V

    # ---- 石台
    for p0, p1, out in (((TX0, TY0), (TX1, TY0), (0, -1)), ((TX1, TY0), (TX1, TY1), (1, 0)), ((TX1, TY1), (TX0, TY1), (0, 1)), ((TX0, TY1), (TX0, TY0), (-1, 0))):
        stones(g, rng, p0, p1, -3.45, -0.02, out, thick=0.36, size=(0.54, 0.29), pal=DRY, ground=GR, bulge=0.07, cap=0.13, jitter=0.38)
    g.add(box(rng, TX0 + 0.14, TX1 - 0.14, TY0 + 0.14, TY1 - 0.14, -3.4, -0.12), "stonedry", K.tint_of("#5B5348", MEAN["stone"]))
    g.add(quad((TX0 + 0.1, TY0 + 0.1, -0.045), (TX1 - 0.1, TY0 + 0.1, -0.045), (TX1 - 0.1, TY1 - 0.1, -0.045), (TX0 + 0.1, TY1 - 0.1, -0.045)).box_uv(rng), "sod", tn(rng, "#5E8A34", "sod"))
    for cx, cy, w, h in K.courses(rng, TX1 - TX0 - 0.5, TY1 - TY0 - 0.5, (0.62, 0.46), 0.34):                       # 台面石板，缝里长草
        x, y = TX0 + 0.25 + cx, TY0 + 0.25 + cy
        if XA + 0.2 < x < XB - 0.2 and YF + 0.25 < y < YB - 0.1:
            continue
        p = K.stone(rng, w * 0.95, h * 0.93, 0.12, n=2, corner=0.20, rough=0.03, cuts=1, skew=0.05)
        g.add(p.turn(0, 0, rng.normal(0, 0.05)).move(x, y, -0.055 + rng.uniform(-0.008, 0.010)), "stone", tn(rng, DRY, "stone", 0.06), True)
    # ---- 石阶：贴着南缘，东低西高
    X0, X1, N = -0.30, 3.75, 10
    run, rise = (X1 - X0) / N, 2.10 / N
    for i in range(N + 1):
        z = -rise * i
        x0 = X0 + run * (i - 1) if i else -1.30
        w = run + 0.10 if i else 1.05
        c = x0 + w / 2
        for j in range(1 if i else 2):
            wj = w if i else w / 2
            g.add(K.stone(rng, wj * 0.98, 0.98 + rng.uniform(-0.05, 0.06), 0.26, n=3, corner=0.17, rough=0.03, cuts=1, skew=0.04).move(x0 + wj * (j + 0.5), TY0 - 0.50 + rng.uniform(-0.03, 0.03), z - 0.13), "stone", tn(rng, DRY, "stone", 0.05) * 1.06, True)
        zz = z - 0.25
        while zz > GR(c, TY0 - 0.9) - 0.30:
            h = rng.uniform(0.20, 0.30)
            n = 2 if (w > 0.6 or rng.random() < 0.25) else 1
            for j in range(n):
                g.add(K.stone(rng, w / n * 0.98, 0.34, h * 0.97, n=2, rough=0.045).move(x0 + w * (j + 0.5) / n, TY0 - 0.80, zz - h / 2), "stone", tn(rng, DRY, "stone", 0.06), True)
            zz -= h
        if i == N:
            g.add(K.stone(rng, 0.36, 0.9, 0.40, n=2).move(x0 + w + 0.12, TY0 - 0.5, z - 0.32), "stone", tn(rng, DRY, "stone"), True)
    g.add(quad((-1.3, TY0 - 0.72, -3.0), (3.7, TY0 - 0.72, -3.0), (3.7, TY0 - 0.72, -2.2), (-1.3, TY0 - 0.72, -0.15)).box_uv(rng), "stonedry", K.tint_of("#5B5348", MEAN["stone"]))

    # ---- 屋身：厚板横叠，角上交错出头
    door, wn = (-1.42, -0.58, 0.0, 1.76), (0.22, 0.88, 0.92, 1.52)
    t, bh = 0.10, 0.272
    walls = [("x", YF + t / 2, XA, XB, [door, wn], 0.0), ("x", YB - t / 2, XA, XB, [], 0.0), ("y", XA + t / 2, YF, YB, [], 0.5), ("y", XB - t / 2, YF, YB, [(0.12, 0.62, 1.02, 1.50)], 0.5)]
    for ax, f, a, b, holes, off in walls:
        rows = 8
        for i in range(rows):
            z = 0.06 + bh * (i + 0.5 + off * 0.5)
            if z + bh / 2 > ZE + 0.10:
                continue
            e0, e1 = rng.uniform(0.09, 0.17, 2)
            c = tn(rng, WALL, "wood", 0.07) * (0.86 if i == 0 else 1)
            for p, q in cut((a - e0, b + e1), [(h[0], h[1]) for h in holes if h[2] - 0.08 < z < h[3] + 0.08]):
                A, B = ((p, f, z), (q, f, z)) if ax == "x" else ((f, p, z), (f, q, z))
                beam(g, rng, A, B, t * rng.uniform(0.95, 1.2), bh * 0.965, c, bevel=0.018, warp=0.006, segs=max(2, int((q - p) / 0.45)))
        for p, q in cut((a + 0.02, b - 0.02), [(h[0], h[1]) for h in holes]):
            V = [(p, f, 0.05), (q, f, 0.05), (q, f, ZE), (p, f, ZE)] if ax == "x" else [(f, p, 0.05), (f, q, 0.05), (f, q, ZE), (f, p, ZE)]
            Q = quad(*V).box_uv(rng)                                                     # 板缝后面塞的苔
            Q.F, Q.uv = [(0, 1, 2, 3), (3, 2, 1, 0)], np.concatenate([Q.uv, Q.uv[::-1]])
            Q.wear = np.zeros(2)
            g.add(Q, "sod", tn(rng, "#5A6B34", "sod"))
    for x in (XA + t / 2, XB - t / 2):                                                  # 两侧墙最底下补一根地栿
        beam(g, rng, (x, YF - 0.08, 0.09), (x, YB + 0.08, 0.09), t * 1.2, 0.22, tn(rng, TRIM, "wood"), bevel=0.018)
    for x in (XA + 0.02, XB - 0.02):                                                    # 角上垫的石头
        for y in (YF + 0.02, YB - 0.02):
            g.add(K.stone(rng, 0.42, 0.38, 0.16, n=2).move(x, y, 0.02), "stone", tn(rng, DRY, "stone"), True)
    line = lambda y: ZE + min(y - YF, YB - y) * TAN
    for x in (XA + 0.03, XB - 0.03):                                                     # 山尖竖板
        boards(g, rng, (x, YF, 0), (0, 1, 0), (0, 0, 1), YB - YF, 2.02, lambda s: line(YF + s) + 0.02, WALL, rag=0.03, wid=(0.18, 0.28))

    # ---- 门窗、门里一小截暗间
    for x in (door[0] - 0.03, door[1] + 0.03):
        beam(g, rng, (x, YF + 0.02, 0.0), (x, YF + 0.02, 1.80), 0.22, 0.12, tn(rng, TRIM, "wood"), up=(1, 0, 0))
    beam(g, rng, (door[0] - 0.22, YF, 1.83), (door[1] + 0.22, YF, 1.85), 0.26, 0.15, tn(rng, TRIM, "wood"))
    g.add(K.stone(rng, 1.05, 0.40, 0.13, n=3, corner=0.18, rough=0.03).move(-1.0, YF - 0.06, 0.02), "stone", tn(rng, DRY, "stone"), True)
    for i in range(6):
        x = -1.5 + 0.2 * i
        beam(g, rng, (x, -0.05 - 0.012 * (i % 2), 0.0), (x, -0.05 - 0.012 * (i % 2), 1.95), 0.03, 0.225, tn(rng, "#6E5A44", "wood", 0.06), up=(1, 0, 0))
        beam(g, rng, (x, YF, 0.05), (x, -0.05, 0.05), 0.19, 0.03, tn(rng, "#8A7256", "wood", 0.06))
    for x in (-1.56, -0.44):
        g.add(box(rng, x - 0.02, x + 0.02, YF + 0.1, 0.0, 0.0, 1.95), "wood", tn(rng, "#6E5A44", "wood"))
    g.add(K.sheet(lambda u, v: np.stack([-0.86 + 0.26 * u, -0.10 - 0.05 * np.sin(u * 9) * v - 0.02, 1.55 - 0.95 * v], 1), 6, 4, 0.3, 0.9), "felt", tn(rng, "#5C4A5E", "felt"), True)      # 挂着的斗篷
    movers = [moving(coll, "DOOR_main", door_leaf(rng, 0.80, 1.70, ["#7D6A55", "#8A7660", "#73614D"], TRIM, 3, "Z", 0.055), (-1.40, YF - 0.06, 0.09), open=-1.75, w=0.80, h=1.70, label="开门")]
    mark(coll, "door_main", (-1.0, YF - 0.5, 0.0))
    SASH = ["#D9CDB2", "#CFC2A6"]
    g.merge(window(rng, 0.66, 0.60, SASH, TRIM, (2, 2), 0.09), (0.55, YF, 0.92))
    g.merge(window(rng, 0.46, 0.44, SASH, TRIM, (2, 1), 0.08, fw=0.07), (XB, 0.37, 1.05), math.pi / 2)
    mark(coll, "window_front", (0.55, YF - 0.12, 1.22))
    mark(coll, "window_east", (XB + 0.12, 0.37, 1.27), math.pi / 2)

    # ---- 草皮屋顶：一整块鼓起来的草皮，檐口用圆木拦着
    RX0, RX1, OV, TH = XA - 0.44, XB + 0.46, 0.46, 0.21
    half = YR - YF + OV

    def sod(u, v, lift=0.0):
        """u 沿屋脊，v 从南檐（0）过屋脊（0.5）到北檐（1）。屋脊抹圆，四边往下收。"""
        x = RX0 + (RX1 - RX0) * u
        d = np.abs(v - 0.5) * 2
        y = YR + (v - 0.5) * 2 * half
        z = ZR - np.sqrt((d * half * TAN) ** 2 + 0.20 ** 2) + 0.20
        e = np.minimum(np.minimum(u, 1 - u) * (RX1 - RX0), (1 - d) * half * 1.3)
        z = z + TH * SS(-0.03, 0.17, e) ** 0.6 + 0.075 * K.fbm(x * 0.9 + 3, y * 0.9, 3, 21) * SS(0, 0.4, e) + 0.05 * K.perlin(x * 2.3, y * 2.3, 9) * SS(0, 0.3, e) + lift
        return np.stack([x, y, z], 1)

    nu, nv = 34, 32
    sh = K.sheet(sod, nu, nv, RX1 - RX0, 2 * half / math.cos(math.atan(TAN)))
    sh.uv = sh.uv[:, ::-1]
    hue = K.fbm(sh.V[:, 0] * 0.8, sh.V[:, 1] * 0.8 + 5, 3, 31)
    GRN = np.array([K.tint_of(h, MEAN["sod"]) for h in ("#4F7F30", "#649A2E", "#79AC34", "#97B544")])
    f = np.clip((hue + 0.45) * 3, 0, 2.999)
    i0 = f.astype(int)
    g.add(sh, "sod", GRN[i0] * (1 - (f - i0))[:, None] + GRN[i0 + 1] * (f - i0)[:, None], True)
    tilt = math.atan(TAN)
    for s in (-1, 1):
        n = np.array([0, s * math.sin(tilt), math.cos(tilt)])
        v = np.array([0, -s * math.cos(tilt), math.sin(tilt)])
        o = np.array([RX1 - 0.02 if s > 0 else RX0 + 0.02, YR + s * half, ZR - half * TAN]) + n * 0.02
        under(g, rng, o, (-s, 0, 0), v, RX1 - RX0 - 0.04, half / math.cos(tilt), tn(rng, "#7E6850", "wood"), bw=0.30, drop=0.02)
        for x in np.linspace(RX0 + 0.16, RX1 - 0.16, 8):                                 # 檐下露头的圆椽
            a = np.array([x, YR + s * half, ZR - half * TAN]) - n * 0.07 + v * 0.02
            log(g, rng, a, a + v * 0.75, 0.050, 0.055, tn(rng, TRIM, "wood"), caps=(True, False), sides=7)
        a = np.array([0, YR + s * (half + 0.02), ZR - half * TAN]) + n * 0.10                    # 拦草皮的圆木
        log(g, rng, a + [RX0 - 0.12, 0, 0], a + [RX1 + 0.12, 0, 0], 0.085, 0.075, tn(rng, WALL, "wood"), sides=9, wob=0.02)
        for x in (RX0 + 0.5, 0, RX1 - 0.5):
            pole(g, rng, [a + [x, 0, 0] - n * 0.12 - v * 0.02, a + [x, 0, 0] - v * 0.10, a + [x, 0, 0] + n * 0.14 - v * 0.04], 0.026, tn(rng, TRIM, "wood"), sides=5)
        for x in (RX0 - 0.01, RX1 + 0.01):                                               # 山墙侧的封檐圆木
            a2 = np.array([x, YR + s * (half + 0.06), ZR - half * TAN - 0.05 * TAN]) + n * 0.02
            beam(g, rng, a2, a2 + v * (half / math.cos(tilt) + 0.18), 0.055, 0.17, tn(rng, TRIM, "wood"), up=n, segs=5, warp=0.008)
    # 草：成团成簇，边沿的往外披，屋脊的站着；花只开几摊
    TUFT = [("#3F7A2E", "#5C9630", "#86B83F"), ("#4B8630", "#6BA52C", "#9CC548"), ("#5A8F2E", "#7DAE36", "#B4C452")]
    clump = K.poisson(rng, 1500, lambda r, k: np.stack([r.uniform(0.01, 0.99, k), r.uniform(0.01, 0.99, k)], 1) * [RX1 - RX0, 2 * half], 0.135)
    for q in clump:
        u, v = q[0] / (RX1 - RX0), q[1] / (2 * half)
        p = sod(np.array([u]), np.array([v]))[0]
        e = min(u, 1 - u) * (RX1 - RX0)
        s = 1 if v > 0.5 else -1
        edge = 1 - SS(0.0, 0.25, min(e, (1 - abs(v - 0.5) * 2) * half))
        big = float(K.fbm(np.array([p[0] * 1.1]), np.array([p[1] * 1.1]), 3, 44)[0])
        out = np.array([(1 if u > 0.5 else -1) * edge * 0.9 * (e < 0.3), s * (0.25 + 0.9 * edge * (e >= 0.3)), 0])
        h = 0.10 + 0.10 * SS(-0.1, 0.5, big) + 0.05 * edge + 0.05 * math.exp(-((v - 0.5) / 0.05) ** 2)
        nn = unit(np.array([0, s * 0.55 * min(1, abs(v - 0.5) * 8), 0.85]))
        blades(g, rng, p - [0, 0, 0.02], 7, h * rng.uniform(0.85, 1.25), 0.042, TUFT[int(np.clip((big + 0.5) * 3 + rng.normal(0, 0.5), 0, 2))], out=out, sway=0.035, spread=0.07, nrm=nn, lean=0.7)
    for u, v, r, k, m in ((0.20, 0.22, 0.30, "#F6F1E2", 24), (0.36, 0.33, 0.22, "#F2C52E", 14), (0.62, 0.17, 0.30, "#E27FA0", 20), (0.86, 0.36, 0.26, "#F6F1E2", 18), (0.52, 0.47, 0.20, "#F2C52E", 12),
                          (0.90, 0.70, 0.30, "#E27FA0", 20), (0.66, 0.80, 0.30, "#F6F1E2", 22), (0.30, 0.74, 0.28, "#9A86D0", 18), (0.95, 0.52, 0.18, "#F2C52E", 10)):
        for _ in range(m):
            a, b = rng.uniform(0, TAU), rng.random() ** 0.6 * r
            q = sod(np.array([np.clip(u + b * math.cos(a) / (RX1 - RX0), 0.01, 0.99)]), np.array([np.clip(v + b * math.sin(a) / (2 * half), 0.01, 0.99)]))[0]
            s = 1 if v > 0.5 else -1
            bloom(g, rng, q + [0, 0, rng.uniform(0.12, 0.20)], (rng.normal(0, 0.3), s * 0.5 + rng.normal(0, 0.3), 0.8), rng.uniform(0.045, 0.062), k, sway=0.035)
    q = sod(np.array([0.13]), np.array([0.60]))[0]                                          # 屋顶上自己长出来的一丛小灌木
    pole(g, rng, [q - [0, 0, 0.1], q + [0.03, 0.02, 0.18], q + [0.0, 0.05, 0.38]], [0.022, 0.016, 0.010], tn(rng, "#6E5A44", "wood"), sides=5)
    for d, r in (((0, 0.04, 0.42), 0.20), ((-0.16, 0.02, 0.30), 0.15), ((0.17, 0.08, 0.32), 0.16)):
        foliage(g, rng, q + d, (r, r, r * 0.85), 84, (0.09, 0.15), sway=0.03, wide=0.65)

    # ---- 小石烟囱
    cx, cy = 0.92, 0.98
    for a, b, o in (((-0.26, -0.24), (0.26, -0.24), (0, -1)), ((0.26, -0.24), (0.26, 0.24), (1, 0)), ((0.26, 0.24), (-0.26, 0.24), (0, 1)), ((-0.26, 0.24), (-0.26, -0.24), (-1, 0))):
        stones(g, rng, np.array(a) + [cx, cy], np.array(b) + [cx, cy], 2.55, 3.74, o, 0.16, (0.30, 0.20), DRY, bulge=0.03, mat="stonedry", core=False)
    g.add(box(rng, cx - 0.17, cx + 0.17, cy - 0.15, cy + 0.15, 2.5, 3.68), "stonedry", K.tint_of("#5B5348", MEAN["stone"]))
    for x, y in ((-0.18, -0.16), (0.18, -0.16), (0.18, 0.16), (-0.18, 0.16)):
        g.add(K.stone(rng, 0.14, 0.13, 0.15, n=1).move(cx + x, cy + y, 3.80), "stonedry", tn(rng, DRY, "stone"), True)
    g.add(K.stone(rng, 0.74, 0.68, 0.10, n=3, corner=0.18, rough=0.04).turn(0.04, -0.05, 0.1).move(cx, cy, 3.91), "stonedry", tn(rng, DRY, "stone"), True)
    mark(coll, "smoke_main", (cx, cy, 3.98), size=0.75)

    # ---- 晾羊毛毡的架子（斜放在门前台角，村里和坡下都看得见）
    A, Bp = np.array([1.30, -1.78, 0.0]), np.array([2.52, -0.62, 0.0])
    d = unit(Bp - A)
    nrm = np.array([d[1], -d[0], 0])                                                    # 朝东南
    POLE = ["#A68A66", "#9A7E5C", "#B2966F"]
    for q in (A, Bp):
        pole(g, rng, [q - [0, 0, 0.05], q + [0.01, 0.01, 0.8], q + [0, 0, 1.62]], [0.040, 0.036, 0.030], tn(rng, POLE, "wood"), sides=7)
        for s in (-1, 1):                                                              # 树杈
            pole(g, rng, [q + [0, 0, 1.46], q + d * 0.02 + nrm * s * 0.06 + [0, 0, 1.62], q + nrm * s * 0.09 + [0, 0, 1.76]], [0.026, 0.022, 0.014], tn(rng, POLE, "wood"), sides=6)
        pole(g, rng, [q + nrm * 0.42 + [0, 0, -0.02], q + [0, 0, 0.95]], 0.022, tn(rng, POLE, "wood"), sides=5)
    pole(g, rng, [A - d * 0.20 + [0, 0, 1.63], (A + Bp) / 2 + [0, 0, 1.58], Bp + d * 0.22 + [0, 0, 1.64]], 0.028, tn(rng, POLE, "wood"), sides=7)
    lw = float(np.linalg.norm(Bp - A))
    for s0, w, lf, lb, c, st in ((0.13, 0.72, 0.98, 0.70, "#E9DFC6", "#B5533A"), (0.93, 0.60, 0.80, 0.86, "#A48C74", "#E2D6BB")):
        def f(u, v, s0=s0, w=w, lf=lf, lb=lb):
            """毡子搭在横杆上：v 从外侧下摆过杆顶到里侧下摆。"""
            L_ = v * (lf + lb)
            z = np.where(L_ < lf, 1.61 - (lf - L_), 1.61 - (L_ - lf)) + 0.035 * np.exp(-((L_ - lf) / 0.05) ** 2)
            side = np.where(L_ < lf, 1.0, -1.0) * (1 - np.exp(-((L_ - lf) / 0.05) ** 2))
            k = np.abs(L_ - lf)
            o = side * (0.045 + 0.05 * k + 0.018 * np.sin(u * 11 + 2.0) * np.minimum(k * 1.5, 1))
            q = A + d * (s0 + w * u + 0.015 * np.sin(k * 5))[:, None] + nrm * o[:, None]
            q[:, 2] = z
            return q
        T_ = lf + lb
        cuts = [0, 0.07 / T_, 0.21 / T_, 0.26 / T_, 0.30 / T_, 0.5, 1 - 0.30 / T_, 1 - 0.26 / T_, 1 - 0.21 / T_, 1 - 0.07 / T_, 1]
        for i, (v0, v1) in enumerate(zip(cuts[:-1], cuts[1:])):
            p = K.sheet(lambda u, v: f(u, v0 + (v1 - v0) * v), 8, 6 if i in (4, 5) else 1, w, (v1 - v0) * T_)
            sw = 0.055 * np.clip((1.60 - p.V[:, 2]) / 0.9, 0, 1) ** 1.3
            g.add(p, "felt", tn(rng, st if i in (1, 3, 6, 8) else c, "felt", 0.012), True, sw)
    # ---- 牧杖、长凳、奶桶、羊毛筐、护栏、柴
    a = np.linspace(0, 1.25 * math.pi, 10)
    B0 = np.array([-0.40, YF - 0.42, 0.0])
    T0 = np.array([-0.34, YF - 0.13, 1.62])
    ch = np.stack([0.085 - 0.085 * np.cos(a), 0 * a, 0.10 * np.sin(a)], 1)
    pole(g, rng, np.vstack([[B0, B0 * 0.5 + T0 * 0.5 + [0.012, 0, 0]], T0 + ch]), np.r_[0.017, 0.017, np.linspace(0.016, 0.011, 10)], tn(rng, "#9A6E42", "wood"), sides=7)
    for x in (0.22, 0.92):
        g.add(K.stone(rng, 0.24, 0.30, 0.38, n=2).move(x, YF - 0.36, 0.18), "stone", tn(rng, DRY, "stone"), True)
    beam(g, rng, (0.0, YF - 0.36, 0.40), (1.14, YF - 0.36, 0.41), 0.34, 0.065, tn(rng, WALL, "wood"), segs=4)
    mark(coll, "seat_bench", (0.62, YF - 0.38, 0.435), high=0.435)
    CAN = "#A9B0AE"
    for x, y, s in ((-1.78, YF - 0.30, 1.0), (-1.70, YF - 0.62, 0.82)):
        p = K.lathe([(0.0, 0.0), (0.125, 0.0), (0.135, 0.03), (0.135, 0.30), (0.120, 0.36), (0.075, 0.42), (0.072, 0.47), (0.095, 0.49), (0.095, 0.52), (0.05, 0.545), (0.0, 0.55)], 14).size(s)
        g.add(p.move(x, y, 0.01), "clay", tn(rng, CAN, "clay"), True)
        for z in (0.09, 0.27):
            g.add(K.lathe([(0.136 * s, (z - 0.01) * s), (0.142 * s, z * s), (0.136 * s, (z + 0.01) * s)], 14).move(x, y, 0.01), "clay", tn(rng, "#87908F", "clay"), True)
    q = np.array([1.10, YF - 0.62, 0.0])                                                    # 一筐刚剪的羊毛
    for i in range(5):
        r = 0.20 + 0.014 * i
        g.add(ringbox(r - 0.02, r + 0.012, 0.056, 16).move(q[0], q[1], 0.035 + 0.055 * i), "hay", tn(rng, ["#B08A52", "#A07C48"][i % 2], "hay"), True)
    for _ in range(9):
        b, r = rng.uniform(0, TAU), rng.uniform(0, 0.15)
        g.add(K.stone(rng, 0.20, 0.20, 0.16, n=2, corner=0.8, rough=0.05, cuts=0, wear=0).move(q[0] + r * math.cos(b), q[1] + r * math.sin(b), 0.30 + 0.05 * rng.random()), "felt", tn(rng, "#F1EADA", "felt", 0.02), True)
    ys = np.linspace(TY0 + 1.75, TY1 - 0.16, 4)                                               # 东缘护栏
    for i, y in enumerate(ys):
        pole(g, rng, [(TX1 - 0.20, y, -0.05), (TX1 - 0.19 + 0.03 * (i % 2), y, 0.6), (TX1 - 0.20, y + 0.02, 1.02 + 0.05 * (i % 2))], [0.042, 0.038, 0.030], tn(rng, POLE, "wood"), sides=7)
    for z in (0.46, 0.88):
        pole(g, rng, [(TX1 - 0.15, y + (-0.18 if i == 0 else 0.2 if i == 3 else 0), z + rng.uniform(-0.03, 0.03)) for i, y in enumerate(ys)], 0.030, tn(rng, POLE, "wood"), sides=7)
    firewood(g, rng, -0.55, 1.35, 0.02, 0.86, XA - 0.30, XA - 0.02, "x")
    g.merge(lantern(rng), (-0.22, YF - 0.26, 1.74))
    pole(g, rng, [(-0.22, YF, 1.66), (-0.22, YF - 0.15, 1.77), (-0.22, YF - 0.27, 1.75)], 0.010, 1.3, "iron", 5)
    mark(coll, "lantern_door", (-0.22, YF - 0.26, 1.50))
    g.merge(herbs(rng, 0.34), (0.05, YF - 0.16, 1.84))
    q = Geo()                                                                           # 羊铃：挂在门右，碰一下会响
    pole(q, rng, [(0, 0, 0), (0, 0, -0.09)], 0.007, tn(rng, "#6E4A30", "hay"), "hay", 5)
    q.add(K.lathe([(0.0, -0.205), (0.050, -0.215), (0.054, -0.205), (0.046, -0.13), (0.030, -0.092), (0.0, -0.088)], 12), "clay", tn(rng, "#B08A3E", "clay"), True)
    q.add(K.stone(rng, 0.028, 0.028, 0.04, n=1, corner=0.6, cuts=0).move(0, 0, -0.225), "iron", 1.3, True)
    movers.append(moving(coll, "BELL_sheep", q, (-1.62, YF - 0.13, 1.62), wind=1, swing=0.22, sound="sheepbell", label="摇羊铃"))
    pole(g, rng, [(-1.62, YF, 1.61), (-1.62, YF - 0.15, 1.63)], 0.011, tn(rng, TRIM, "wood"), sides=5)
    mark(coll, "bell_sheep", (-1.62, YF - 0.13, 1.50), sound="sheepbell")
    # 石缝里的草、墙脚的蕨
    for _ in range(30):
        s = int(rng.integers(3))
        x, y, o = ((rng.uniform(TX0, TX1), TY1, (0, 1, 0)), (TX1, rng.uniform(TY0, TY1), (1, 0, 0)), (rng.uniform(-1.3, 3.4), TY0 - 0.95, (0, -1, 0)))[s]
        zt = -0.1 if s < 2 else min(-0.05, -0.52 * (x + 0.3)) - 0.25
        zb = GR(x, y) + 0.05
        if zb > zt - 0.1:
            continue
        z = rng.uniform(zb, zt)
        k = 0.075 * max(-z - 0.1, 0) if s < 2 else 0
        c = np.array([x, y, z]) + np.array(o) * (k + 0.03)
        blades(g, rng, c, 9, rng.uniform(0.12, 0.22), 0.034, TUFT[int(rng.integers(3))], out=np.array(o) * 0.9, sway=0.03, spread=0.07, nrm=unit(np.array(o) * 0.8 + [0, 0, 0.7]), lean=0.8)
    for x, y in [(TX1 + 0.42, y) for y in np.arange(-1.7, 2.1, 0.42)] + [(x, TY1 + 0.36) for x in np.arange(-1.8, 2.9, 0.45)]:
        if rng.random() < 0.25:
            continue
        x, y = x + rng.uniform(-0.12, 0.14), y + rng.uniform(-0.12, 0.14)
        k = rng.uniform(0.55, 1.15)
        blades(g, rng, (x, y, GR(x, y) - 0.05), int(9 + 10 * k), 0.40 * k, 0.045, TUFT[int(rng.integers(3))], sway=0.05, spread=0.10 + 0.16 * k)
    for i in range(16):                                                                  # 台面石缝
        x, y = rng.uniform(TX0 + 0.3, TX1 - 0.3), rng.uniform(TY0 + 0.2, YF - 0.15)
        blades(g, rng, (x, y, -0.03), 7, 0.13, 0.03, TUFT[int(rng.integers(3))], sway=0.02, spread=0.06, lean=0.8)

    g.warp(warp)
    body = g.to_object("hut_body", coll)
    col(coll, "house", XA - 0.05, XB + 0.05, YF - 0.05, YB + 0.05, 0, ZE + 0.1)
    col(coll, "gable", XA, XB, YR - 0.6, YR + 0.6, ZE + 0.1, ZE + 0.75)
    col(coll, "terrace", TX0 - 0.05, TX1 + 0.12, TY0 - 0.02, TY1 + 0.12, -3.4, -0.06)
    for i in range(4):                                                                  # 石阶下面的实体，跟着台阶一级级矮下去
        a, b = -1.30 + 1.27 * i, -1.30 + 1.27 * (i + 1)
        col(coll, "stair%d" % i, a, b, TY0 - 1.0, TY0, -3.4, min(-0.06, -0.5185 * (b - X0)) - 0.10)
    col(coll, "chimney", cx - 0.27, cx + 0.27, cy - 0.25, cy + 0.25, 2.4, 3.95)
    col(coll, "rail", TX1 - 0.24, TX1 - 0.10, ys[0] - 0.1, ys[-1] + 0.1, 0, 1.0)
    walk(coll, "terrace", quad((TX0 - 0.05, TY0 - 0.05, 0.0), (TX1 + 0.05, TY0 - 0.05, 0.0), (TX1 + 0.05, TY1 + 0.05, 0.0), (TX0 - 0.05, TY1 + 0.05, 0.0)))
    walk(coll, "landing", quad((-1.32, TY0 - 1.0, 0.0), (X0, TY0 - 1.0, 0.0), (X0, TY0, 0.0), (-1.32, TY0, 0.0)))
    walk(coll, "stairs", quad((X0, TY0 - 1.0, 0.0), (X1 + 0.35, TY0 - 1.0, -2.28), (X1 + 0.35, TY0, -2.28), (X0, TY0, 0.0)))
    walk(coll, "roof", K.sheet(sod, 6, 8), warp)
    return finish(coll, body, movers, -60.0)


BUILD = dict(loghouse=loghouse, barn=barn, hut=hut)


def main():
    names = [a for a in K.argv() if not a.startswith("-")] or list(BUILD)
    for n in names:
        K.stage(floor=None)
        MATS.clear()
        materials()
        BUILD[n]()


if __name__ == "__main__":
    main()
