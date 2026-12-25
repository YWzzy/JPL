"""《风过青湾》M6 船只 boats：河口湖「天晴」、山中湖「白鳥の湖」、钓公鱼的棚船、快艇、小渔船、单桅帆船、近海渡轮、屋形船。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m6_boats.py -- boats

约定：Z 朝上、米；每条船原点在水线中心（z=0 是水面），船头朝 −Y，水下部分封底。各船错开摆放，页面按物体名取。
单独能转的件叫 <船名>_<件名>，属性 of=<船名>，原点就是转轴，绕自身局部 Z 转；相对位置 = 该件矩阵 − 船的位置。
标记点 MARK_<类别>_<船名>_n：ride 乘客坐面（−Y 为面朝方向）、lamp 夜里亮灯的位置。
装配、窗、板、杆的做法借 m5_town，船型样条与放样借 m5_pagoda，贴图除 TEX_M6_Boat_Sign 外全是已有的。
「天晴」查实的只有：23.5×4.0 m、安宅船式样、武田菱阵幕、赤备红点缀、后部敞开可见桅杆、二层露天甲板、風林火山幟；「白鳥の湖」：通体白、天鹅造型、橡木内饰。其余尺寸与配色是按常识补的。
调试：M6_SHOT=<目录> 出检查图；M6_ONLY=Appare,Sloop 只建这几条（不导出）；M6_VIEWS=a,b,under,ride 选机位（a:3:0/-1/1 为放大 3 倍看局部坐标那一点）。
"""
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, PG, X = K.load("m5_town"), K.load("m5_pagoda"), K.load("m4_export")
K.load("m5_more")                                                               # 只为它补进 T.GLYPH 的「湖」

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
bar, rod, cbox, box, beam, quad = T.bar, T.rod, T.cbox, T.box, T.beam, T.quad
SHOT = os.environ.get("M6_SHOT", "")
SIDES = (-1, 1)

_bake = T.K.bake_occ                                                             # 船浮在水上，烘遮蔽时不要地面
T.K.bake_occ = lambda ob, **k: _bake(ob, **{**k, "floor": False})

# ============================================================================ 招牌、幕、旗
T.GLYPH.update({
    "風": [[(.18, .90), (.17, .40), (.05, .04)], [(.18, .91), (.83, .91), (.83, .36), (.89, .08), (.98, .22)], [(.36, .76), (.66, .80)], [(.33, .62), (.33, .38), (.67, .38), (.67, .62), (.33, .62)],
          [(.50, .78), (.50, .14)], [(.28, .14), (.70, .19)], [(.64, .29), (.74, .10)]],
    "林": [[(.04, .68), (.46, .68)], [(.25, .96), (.25, .04)], [(.24, .66), (.14, .40), (.02, .26)], [(.27, .62), (.36, .47), (.45, .39)],
          [(.52, .68), (.97, .68)], [(.74, .96), (.74, .04)], [(.73, .66), (.62, .38), (.47, .18)], [(.76, .66), (.86, .36), (.99, .18)]],
    "火": [[(.24, .70), (.20, .56), (.11, .46)], [(.82, .74), (.76, .60), (.66, .50)], [(.50, .96), (.48, .60), (.34, .26), (.07, .04)], [(.50, .56), (.64, .26), (.95, .04)]],
    "天": [[(.14, .86), (.86, .86)], [(.06, .54), (.94, .54)], [(.50, .86), (.46, .46), (.30, .20), (.05, .04)], [(.52, .52), (.68, .22), (.96, .04)]],
    "晴": [[(.06, .84), (.06, .16), (.33, .16), (.33, .84), (.06, .84)], [(.06, .50), (.33, .50)], [(.45, .88), (.96, .88)], [(.49, .76), (.92, .76)], [(.42, .63), (.99, .63)], [(.70, .98), (.70, .63)],
          [(.53, .50), (.51, .04)], [(.53, .50), (.88, .50), (.88, .04), (.78, .08)], [(.53, .35), (.88, .35)], [(.53, .20), (.88, .20)]],
    "白": [[(.50, .98), (.42, .80)], [(.18, .78), (.18, .04), (.82, .04), (.82, .78), (.18, .78)], [(.18, .42), (.82, .42)]],
    "鳥": [[(.48, .99), (.40, .88)], [(.24, .86), (.24, .31)], [(.24, .86), (.74, .86), (.74, .58), (.24, .58)], [(.24, .72), (.74, .72)], [(.24, .45), (.90, .45)], [(.24, .31), (.86, .31), (.84, .04), (.72, .06)],
          [(.12, .19), (.05, .04)], [(.30, .19), (.32, .07)], [(.46, .19), (.50, .08)], [(.61, .19), (.67, .09)]],
    "の": [[(.54, .78), (.46, .40), (.28, .16), (.14, .28), (.16, .54), (.38, .80), (.66, .80), (.86, .58), (.84, .30), (.58, .08)]],
    "丸": [[(.12, .66), (.70, .66), (.70, .18), (.80, .06), (.95, .10), (.95, .26)], [(.44, .96), (.40, .50), (.08, .06)], [(.22, .44), (.50, .26)]],
    "大": [[(.06, .62), (.94, .62)], [(.50, .96), (.46, .56), (.30, .24), (.06, .04)], [(.52, .60), (.68, .26), (.95, .04)]],
    "漁": T._W3 + [[(.50, .98), (.34, .76)], [(.46, .88), (.72, .88), (.62, .74)], [(.38, .72), (.38, .34), (.90, .34), (.90, .72), (.38, .72)], [(.64, .72), (.64, .34)], [(.38, .53), (.90, .53)],
                   [(.38, .22), (.31, .05)], [(.54, .22), (.54, .08)], [(.70, .22), (.74, .08)], [(.86, .22), (.96, .06)]],
})
CELLS = dict(b_maku=(.05, 2.95, 2.00, 3.95), b_nobori=(3.30, 1.05, 3.95, 3.95), b_plain=(.05, 1.90, 2.00, 2.85), b_name=(2.10, 3.45, 3.20, 3.95), b_swan=(2.10, 2.95, 3.20, 3.35),
             b_tairyo=(2.10, 2.00, 3.20, 2.85), b_maru=(2.10, 1.50, 3.20, 1.90), b_fish=(2.10, 1.05, 3.20, 1.40), b_net=(.05, .85, 1.00, 1.80), b_net2=(1.05, .85, 2.00, 1.80), b_wave=(.05, .05, 1.35, .75),
             b_ferry=(1.45, .05, 3.95, .45))


def tex_sign():
    """4×4 画布：武田菱阵幕、風林火山幟、素帆布、船名板、大渔旗、渔网、水波纹。"""
    def paint():
        p, r, at, fill = K.Painter("TEX_M6_Boat_Sign", 2048, 4.0, "#E9E3D3", tile=False, seed=911), np.random.default_rng(9), T.at, T.fill

        def bg(n, cols, k=5, horiz=True):
            fill(p, *CELLS[n], cols, n=k, horiz=horiz, over=1.03, jit=0.010, grain=0.03)

        def write(text, x, y, h, col, gap=1.14, vert=False, w=0.115):
            for i, ch in enumerate(text):
                ox, oy = (x, y - i * h * gap) if vert else (x + i * h * gap, y)
                for s_ in T.GLYPH[ch]:
                    P = np.asarray(s_, float) + r.normal(0, 0.006, (len(s_), 2))
                    d = P[1:] - P[:-1]
                    n = np.linalg.norm(d, axis=1)
                    q, ww = (P[1:] + P[:-1]) / 2 * h + [ox, oy], w * (0.72 if len(T.GLYPH[ch]) > 9 else 1.0) * h
                    for a in range(len(n)):
                        p.strokes(1, (n[a] * h + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.005, brk=(0.35, 0.6))
                    if len(n) > 1:
                        p.strokes(len(n) - 1, (ww * 0.98,) * 2, (ww * 0.98,) * 2, [col], xy=P[1:-1] * h + [ox, oy], brush="dab", jit=0.004, brk=(0.35, 0.6))

        def rhomb(x, y, hx, hy, col, n=26):
            """菱形：顺着一条边排满窄笔，边缘才利落。"""
            e, L, th = A3(hx, hy), math.hypot(hx, hy), math.atan2(hy, hx)
            q = (np.arange(n) + 0.5) / n
            c = np.array([x, y - hy]) + np.outer(q, (-hx, hy)) + e / 2
            wd = 2 * hx * hy / L / n
            for back in (0, pi):                                                               # 来回各一遍，收笔处不飞白
                p.strokes(n, (L, L), (wd * 1.5, wd * 1.6), [col], xy=c, ang=(th + back, 0), flip=False, brush="flat", grain=0.015, jit=0.006, brk=(0.35, 0.6))

        def bishi(x, y, HX, HY, col, gap=0.07):
            for dx, dy in ((0, .5), (0, -.5), (.5, 0), (-.5, 0)):
                rhomb(x + dx * HX, y + dy * HY, HX * (.5 - gap), HY * (.5 - gap), col)

        fill(p, 0, 0, 4, 4, ["#E9E3D3", "#E3DCCB"], n=20, over=1.05)
        bg("b_maku", ["#F6F1E4", "#F2ECDD", "#F8F4E9"], 6)                                     # 阵幕：白布黑菱，横向两道缝线
        for y in (3.28, 3.62):
            at(p, [(1.025, y)], 1.98, .006, "#DDD4C0", 0, "line", da=0.0)
        at(p, [(1.025, 3.925)], 1.98, .05, "#2F2C2C", 0, da=0.0)
        bishi(1.025, 3.42, .74, .43, "#2B2829")
        N = ["#26355A", "#22304F", "#2C3C64"]                                                  # 風林火山：绀地金字
        bg("b_nobori", N, 5, False)
        write("風林火山", 3.385, 3.32, .48, "#EBCB78", 1.40, True, w=.125)
        for y in (3.90, 1.10):
            at(p, [(3.625, y)], .62, .022, "#EBCB78", 0, da=0.0)
        bg("b_plain", ["#F1EBDB", "#EDE6D4", "#F4EFE2"], 7)
        for x in np.linspace(.35, 1.75, 5):
            at(p, [(x, 2.375)], .94, .005, "#DCD3BF", pi / 2, "line", da=0.0)
        bg("b_name", ["#33241C", "#3A2A20", "#2E2019"], 5)
        write("天晴", 2.24, 3.52, .37, "#EBCB78", 1.22, w=.125)
        bg("b_swan", ["#F8F4E9", "#F4EFE1"], 4)
        write("白鳥の湖", 2.185, 3.045, .215, "#33618C", 1.12, w=.12)
        bg("b_tairyo", ["#D2452F", "#C93F2B", "#DA5038"], 6)                                   # 大渔旗：日出、浪、字
        for k in range(12):
            t = pi * (k + .5) / 12
            at(p, [(2.65 + .40 * cos(t), 2.22 + .40 * sin(t))], .62, .055, "#F2C552" if k % 2 else "#E8703E", t, "leaf", da=0.0)
        fill(p, 2.11, 2.01, 3.19, 2.22, ["#2F6C9A", "#2A628D", "#377AA8"], n=3, over=1.0)
        for k in range(9):
            at(p, [(2.17 + k * .12, 2.20 + .02 * (k % 2))], .14, .035, "#F4F0E2", .5 * (-1) ** k, "leaf")
        write("大漁", 2.24, 2.32, .38, "#FBF6E6", 1.20, w=.15)
        bg("b_maru", ["#F8F4E9", "#F4EFE1"], 4)
        write("青湾丸", 2.20, 1.565, .27, "#2B2F3A", 1.18, w=.13)
        bg("b_fish", ["#2F5F86", "#2A577C", "#366A92"], 4)                                     # 棚船的招牌：三条小银鱼
        for x, y in ((2.33, 1.27), (2.65, 1.18), (2.97, 1.28)):
            at(p, [(x, y)], .24, .070, "#EDF1EC", .06, "leaf", flip=False, da=0.0)
            at(p, [(x + .125, y + .008)], .075, .060, "#EDF1EC", 1.2, "leaf", da=0.0)
            at(p, [(x - .075, y + .004)], .016, .016, "#26303A", 0, "dab")
        for n, base, cord in (("b_net", ["#27606B", "#225660", "#2C6A75"], "#6FB3AE"), ("b_net2", ["#A5503A", "#984832", "#AF5942"], "#E0A07C")):   # 渔网：深底上斜交的细绳
            bg(n, base, 6)
            x0, y0, x1, y1 = CELLS[n]
            for k in range(26):
                for s_ in SIDES:
                    x = x0 + (k + r.uniform(-.2, .2)) * (x1 - x0) / 26
                    at(p, [(x, y0 + r.uniform(.2, .75))], r.uniform(.35, .6), .009, cord, pi / 2 + s_ * .62, "line", da=.06)
        bg("b_wave", ["#3E7FA8", "#38769D", "#4589B3"], 5)
        for j in range(4):
            for k in range(8):
                x = .11 + k * .165 + .08 * (j % 2)
                if x < 1.31:
                    at(p, [(x, .15 + j * .165)], .155, .034, "#F4F0E2", .55 * (-1) ** k, "leaf")
        bg("b_ferry", ["#F8F4E9", "#F4EFE1"], 4)
        write("青湾", 1.60, .105, .29, "#2F5F8E", 1.20, w=.13)
        for k in range(9):
            at(p, [(2.42 + k * .155, .235 + .03 * (k % 2))], .17, .045, "#2F5F8E", .5 * (-1) ** k, "leaf")
        return p.render()
    return K.tex("TEX_M6_Boat_Sign", paint)


def mats():
    """m5_town 的材质照用，补上白漆、朱漆、茅草和这次的旗幕；m5_town 里写死的 trim / paint 都落到白漆上，一条船少几次绘制。"""
    M = T.M = T.Mats()
    for k, (c, b), span in (("white", PG.tex_white(), 3.0), ("lacquer", PG.tex_lacquer(), (2.0, 1.0)), ("thatch", PG.T.thatch(), 1.6)):
        M.put(k, K.mat_paint("MAT_M6_Boat_" + k.capitalize(), c, b, span), K.mean_hex(c))
    M.put("flag", K.mat_paint("MAT_M6_Boat_Sign", *tex_sign(), 4.0), np.ones(3), dict(side="double"))
    for k in ("trim", "paint", "wall"):
        M.idx[k], M.base[k] = M.idx["white"], M.base["white"]
    T.LIT = tuple(k for k in T.LIT if k in M.idx) + ("flag",)
    T.SIGN.update(CELLS)


# ============================================================================ 船型
def flip(p):
    """整件翻面。"""
    if p.uv is not None:
        q, i = np.asarray(p.uv), 0
        out = []
        for f in p.F:
            out.append(q[i:i + len(f)][::-1])
            i += len(f)
        p.uv = np.concatenate(out)
    p.F = [f[::-1] for f in p.F]
    return p


def facing(p, d):
    """让整件的面朝 d 那一侧。"""
    n = np.zeros(3)
    for f in p.F:
        q = p.V[list(f)]
        n += np.cross(q[1] - q[0], q[2] - q[0])
    return p if n @ A3(*d) >= 0 else flip(p)


def grid(G, uv, wear=None):
    """(n, m, 3) 的点阵 → 面。重合的点并掉，塌成线的不要。"""
    n, m = G.shape[:2]
    V, uv = G.reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2)
    F, U = [], []
    for i in range(n - 1):
        for j in range(m - 1):
            q = [i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j]
            q = [k for t, k in enumerate(q) if np.linalg.norm(V[k] - V[q[t - 1]]) > 1e-3]
            if len(q) > 2:
                F.append(tuple(q))
                U += [uv[k] for k in q]
    use = np.unique([i for f in F for i in f])
    mp = np.zeros(len(V), int)
    mp[use] = np.arange(len(use))
    p = K.Piece(V[use], [tuple(mp[i] for i in f) for f in F], None, np.array(U))
    p.use = use
    return p


class Hull:
    """船型：沿船长几个站，各站给半宽 b、龙骨 zb、舷顶 zs 和断面指数 f（0.4 方、1 椭圆、1.6 尖 V）。
    外板按高度切成一道道，颜色在交界处是利落的。"""

    def __init__(self, y, kn=None, b=None, zb=None, zs=None, f=0.6, rake=None):
        """rake=(前倾量, 起始高, 到哪个 y 为止)：船头越高越往前探。"""
        self.y, self.rake = np.asarray(y, float), rake
        self.bow = self.y[0]
        g = (lambda q: PG.spline(self.y, kn, q)) if kn is not None else (lambda q: np.asarray(q, float))
        self.b, self.zb, self.zs = np.maximum(g(b), 0.01), g(zb), g(zs)
        self.f = np.full(len(self.y), float(f)) if np.isscalar(f) else np.interp(self.y, kn, f) if kn is not None else np.asarray(f, float)

    def cut(self, y0, y1):
        y = np.r_[y0, self.y[(self.y > y0 + 0.02) & (self.y < y1 - 0.02)], y1]
        i = lambda q: np.interp(y, self.y, q)
        h = Hull(y, None, i(self.b), i(self.zb), i(self.zs), i(self.f), self.rake)
        h.bow = self.bow
        return h

    def lean(self, y, z):
        """船头前倾在 (y, z) 处的 y 位移。"""
        if not self.rake:
            return 0.0
        k, z0, y1 = self.rake
        return -k * np.maximum(np.asarray(z, float) - z0, 0) * np.clip((y1 - np.asarray(y, float)) / (y1 - self.bow), 0, 1) ** 2

    def warp(self, G):
        G = np.array(G, float)
        G[..., 1] += self.lean(G[..., 1], G[..., 2])
        return G

    def ang(self, z):
        t = np.clip((self.zs - z) / (self.zs - self.zb), 0, 1)
        return np.arcsin(np.clip(t ** (1 / self.f), 0, 1))

    def pts(self, a, off=0.0):
        c = np.cos(a)
        return np.stack([self.b * np.where(c > 1e-9, np.maximum(c, 1e-9) ** self.f, 0.0) + off, self.y, self.zs - (self.zs - self.zb) * np.maximum(np.sin(a), 0) ** self.f], 1)

    def half(self, z, off=0.0):
        """各站在高度 z 处的半宽。"""
        return self.pts(self.ang(z), off)[:, 0]

    def at(self, y, z=None):
        """任意 y 处的 (半宽, 舷顶高)；给了 z 就是那个高度的半宽。"""
        return float(np.interp(y, self.y, self.b if z is None else self.half(z))), float(np.interp(y, self.y, self.zs))

    def band(self, a, lo, hi, n, mat, col, off=0.0, inner=False, shade=None, sides=SIDES, j=0.0, occ=0.7):
        """两舷外板上从 lo 到 hi 的一道（高度，标量或逐站）；shade=(下, 上) 明暗倍率。inner 画的是朝里的一面。"""
        a0, a1 = self.ang(np.maximum(lo, self.zb)), self.ang(np.minimum(hi, self.zs))
        t = np.linspace(0, 1, n + 1)
        G = np.array([self.pts(a0 + (a1 - a0) * q, off) for q in t])
        G[..., 0] = np.maximum(G[..., 0], 0.0)
        v = np.r_[np.zeros((1, len(self.y))), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)]
        uv = np.stack([np.broadcast_to(self.y, v.shape), v], 2) + a.rng.uniform(0, 5, 2)
        for s in sides:
            p = grid(self.warp(G * A3(s, 1, 1)), uv)
            if (s < 0) != inner:
                flip(p)
            k = None if shade is None else np.repeat(shade[0] + (shade[1] - shade[0]) * t, len(self.y))[p.use]
            a.put(p, mat, col, j, k=k, smooth=True, occ=occ)

    def strakes(self, a, lo, hi, n, mat, cols, line=0.80):
        """木船外板：n 道列板，每道自己一个深浅，上沿压一道暗。"""
        for i in range(n):
            f = lambda q: lo + (hi - lo) * q / n
            self.band(a, f(i), f(i + 1), 1, mat, cols[i % len(cols)], shade=(1.04, line), j=0.03)

    def deck(self, a, z, mat, cols, n=8, inset=0.05, crown=0.0, up=True, occ=0.3, x=None):
        """甲板：n 条顺船的窄板。z 标量或逐站；x=(里, 外) 只铺两舷边上一条。"""
        w = np.maximum(self.half(np.minimum(z, self.zs)) - inset, 0.0)
        e = np.linspace(-1, 1, n + 1)
        z = np.broadcast_to(z, self.y.shape)
        pal = [cols] if isinstance(cols, str) else cols
        for i in range(n):
            q = [np.stack([w * e[i + k], self.y, z + crown * w * (1 - e[i + k] ** 2)], 1) for k in (0, 1)]
            G = self.warp(q)
            o = a.rng.uniform(0, 5, 2)
            p = grid(G, np.stack([np.broadcast_to(self.y, (2, len(self.y))) + o[0], G[..., 0] + o[1]], 2))
            a.put(facing(p, (0, 0, 1 if up else -1)), mat, pal[i % len(pal)], 0.03 if len(pal) > 1 else 0.0, smooth=crown > 0, occ=occ)

    def side(self, a, z, w, mat, col, off=0.0, occ=0.4):
        """两舷顶上一条平的边甲板，宽 w。"""
        x = self.half(np.minimum(z, self.zs)) + off
        z = np.broadcast_to(z, self.y.shape)
        for s in SIDES:
            G = self.warp([np.stack([s * np.maximum(x - w, 0), self.y, z], 1), np.stack([s * x, self.y, z], 1)])
            a.put(facing(grid(G, np.stack([G[..., 1], G[..., 0]], 2)), (0, 0, 1)), mat, col, 0.02, occ=occ)

    def rib(self, a, z, w, h, mat, col, off=0.0, wear=0.5, sides=SIDES, dz=0.0, ends=True):
        """贴着外板走的一根条（护舷木、舷顶压条），断面宽 w 高 h。"""
        x = self.half(np.minimum(z, self.zs)) + off
        z = np.broadcast_to(z, self.y.shape) + dz
        q = A3((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)).reshape(4, 2)
        for s in sides:
            R = [np.stack([s * np.maximum(x[i] + q[:, 0], 0.0), np.full(4, self.y[i]), z[i] + q[:, 1]], 1) for i in range(len(self.y))]
            a.put(PG.loft(self.warp(R), caps=ends, wear=wear, rng=a.rng), mat, col, 0.03, occ=0.5)

    def end(self, a, lo, hi, n, mat, col, stern=True, inside=0.0, occ=0.6):
        """艉（艏）封板，从 lo 到 hi；inside 给里面一层的缩进。"""
        i = -1 if stern else 0
        one = Hull(np.full(2, self.y[i]), None, *(np.full(2, q[i]) for q in (self.b, self.zb, self.zs)), np.full(2, self.f[i]))
        if min(hi, one.zs[0]) - max(lo, one.zb[0]) < 1e-3:
            return
        a0, a1 = one.ang(max(lo, one.zb[0])), one.ang(min(hi, one.zs[0]))
        P = np.array([one.pts(a0 + (a1 - a0) * q)[0] for q in np.linspace(0, 1, n + 1)])
        for d, sg in ((0.0, 1), (inside, -1)):
            if sg < 0 and not inside:
                continue
            G = np.array([P * A3(-1, 1, 1), P])
            G[..., 1] -= d * (1 if stern else -1)
            G = self.warp(G)
            p = facing(grid(G, np.stack([G[..., 0], G[..., 2]], 2)), (0, sg * (1 if stern else -1), 0))
            a.put(p, mat, col, 0.02, occ=occ)


# ============================================================================ 小件
def post(a, path, w, t, mat, col, wear=0.6):
    """中线上的弯木（艏柱、艉柱、舵）：path 是 (y, z)，w 左右厚，t 逐点的前后宽。"""
    P = np.array(path, float)
    d = unit(np.gradient(P, axis=0))
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    t, w = np.broadcast_to(t, len(P)), np.broadcast_to(w, len(P))
    R = [np.array([(sx * w[i] / 2, *(P[i] + n[i] * sn * t[i] / 2)) for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for i in range(len(P))]
    a.put(PG.loft(R, wear=wear, rng=a.rng), mat, col, 0.02)


def railing(a, P, h, col, mat="lacquer", step=1.2, pw=0.055, top=(0.08, 0.055), mids=(0.5,), mw=0.03, topmat=None, topcol=None):
    """栏杆：沿折线 P 立柱，顶上一道扶手，中间几道细杆。"""
    P, up = [A3(*q) for q in P], A3(0, 0, 1)
    Q = [P[0]]
    for p, q in zip(P[:-1], P[1:]):
        n = max(1, int(round(np.linalg.norm(q - p) / step)))
        Q += [p + (q - p) * i / n for i in range(1, n + 1)]
        bar(a, p + up * h, q + up * h, *top, topmat or mat, topcol or col, wear=0.6)
        for m in mids:
            bar(a, p + up * h * m, q + up * h * m, mw, None, mat, col, caps=False)
    for q in Q:
        bar(a, q, q + up * h, pw, None, mat, col, up=(0, 1, 0), caps=False)


def bench(a, p, L, yaw=0.0, col="#B98A5C", legs="#3F3A38", back=True, mat="wood"):
    """长椅：坐面高 0.44，人面朝局部 −y。"""
    with a.at(p, yaw):
        for y in (-0.13, 0.045):
            a.put(cbox(a.rng, -L / 2, L / 2, y - 0.08, y + 0.08, 0.40, 0.44, 0.010), mat, col, 0.04)
        if back:
            for z in (0.60, 0.77):
                with a.at((0, 0.17 + (z - 0.6) * 0.22, z), R=K.rot(-0.2, 0, 0)):
                    a.put(box(-L / 2, L / 2, -0.015, 0.015, -0.055, 0.055, "", 0.5, a.rng), mat, col, 0.04)
        for x in (-L / 2 + 0.12, L / 2 - 0.12):
            bar(a, (x, -0.17, 0), (x, -0.17, 0.40), 0.045, None, "white", legs, up=(0, 1, 0), caps=False)
            bar(a, (x, 0.10, 0), (x, 0.21, 0.82 if back else 0.40), 0.045, None, "white", legs, up=(0, 1, 0), caps=False)


def glow(p, cell="shoji", box_=(0.05, 0.22, 0.05, 0.19)):
    """把一件的 UV 收进玻璃图集里一小块没有格线的纸面，夜里整块亮。"""
    q = np.asarray(p.uv, float)
    lo, hi = q.min(0), q.max(0)
    q = (q - lo) / np.maximum(hi - lo, 1e-6)
    (x0, y0), (x1, _), (_, y1), _ = T.glass_uv(cell)
    p.uv = np.stack([x0 + (box_[0] + q[:, 0] * (box_[1] - box_[0])) * (x1 - x0), y0 + (box_[2] + q[:, 1] * (box_[3] - box_[2])) * (y1 - y0)], 1)
    return p


def chochin(a, p, r=0.16, h=0.40, col="#FFF3D6", cap="#33241C", n=9):
    """提灯：上端挂在 p。鼓身有几道竹箍的起伏，上下黑圈。"""
    z = np.linspace(0, 1, 7)
    pr = [(r * (0.62 + 0.38 * sin(pi * q) ** 0.6) * (1 - 0.04 * (i % 2)), h * q) for i, q in enumerate(z)]
    with a.at(A3(*p) - [0, 0, h + 0.10]):
        a.put(glow(K.lathe(pr, n)), "glass", col, 0, smooth=True)
        for zz in (-0.03, h - 0.005):
            a.put(K.lathe([(0.002, zz), (r * 0.66, zz), (r * 0.66, zz + 0.035), (0.002, zz + 0.035)], n), "white", cap, 0)
        bar(a, (0, 0, h), (0, 0, h + 0.10), 0.014, None, "white", cap, up=(0, 1, 0), caps=False)


def bulb(a, p, r=0.07, col="#FFF6DC", base="#4B4D4E"):
    """船灯：小罩子加一颗夜里亮的灯。"""
    with a.at(p):
        a.put(glow(K.lathe([(0.004, -r), (r * 0.8, -r * 0.6), (r, 0), (r * 0.8, r * 0.7), (0.004, r)], 8)), "glass", col, 0, smooth=True)
        a.put(K.lathe([(0.004, -r * 1.5), (r * 0.9, -r * 1.5), (r * 0.9, -r * 0.75), (0.004, -r * 0.7)], 8), "white", base, 0)


def donut(R, r, n=12, m=6):
    """圆环，轴沿 y，首尾严丝合缝。"""
    A, B = np.meshgrid(np.arange(n) * TAU / n, np.arange(m) * TAU / m, indexing="ij")
    V = np.stack([(R + r * np.cos(B)) * np.cos(A), r * np.sin(B), (R + r * np.cos(B)) * np.sin(A)], 2).reshape(-1, 3)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) % n * m + (j + 1) % m, (i + 1) % n * m + j) for i in range(n) for j in range(m)]
    f = V[list(F[0])]
    if np.cross(f[1] - f[0], f[2] - f[0]) @ (f.mean(0) - (R, 0, 0)) < 0:
        F = [q[::-1] for q in F]
    return K.Piece(V, F).box_uv()


def ring(a, p, R=0.34, r=0.065, yaw=0.0, c=("#E8663A", "#F6F0E2")):
    """救生圈，挂在竖面上，面朝局部 −y。"""
    with a.at(p, yaw):
        q = donut(R, r, 16)
        for i in (0, 1):                                                                    # 红白各四段，分开放，交界才利落
            a.put(K.Piece(q.V, [f for j, f in enumerate(q.F) if (j // 12) % 2 == i]).box_uv(), "white", c[i], 0, smooth=True)


def screw(a, y, z, r=0.32, blades=4, x=0.0, col="#B08C4A", shaft=0.8):
    """螺旋桨和尾轴，水下抬头能看见。"""
    rod(a, [(x, y - shaft, z + 0.05), (x, y + 0.06, z)], 0.045, "white", "#8A857B", 6, True)
    a.put(K.lathe([(0.002, -0.10), (0.07, -0.08), (0.08, 0.04), (0.002, 0.14)], 8).turn(-pi / 2, 0, 0).move(x, y, z), "white", col, 0, smooth=True)
    for i in range(blades):
        t = i * TAU / blades + 0.4
        e, f = A3(cos(t), 0, sin(t)), A3(-sin(t), 0, cos(t))
        P = [e * 0.05 - f * 0.05 + (0, -0.05, 0), e * r * 0.7 - f * r * 0.32 + (0, -0.05, 0), e * r + (0, 0, 0), e * r * 0.75 + f * r * 0.34 + (0, 0.06, 0), e * 0.05 + f * 0.05 + (0, 0.05, 0)]
        for sg in SIDES:
            a.put(facing(K.Piece(np.array(P) + A3(x, y + sg * 0.008, z), [tuple(range(5))]).box_uv(), (0, sg, 0)), "white", col, 0)


def flag(a, fn, cell, nu, nv, sway, col="#FFFFFF", mat="flag", flat=False):
    """一面布：fn(s, t) → 点，t 向上；贴招牌图集里的一块。sway(s, t) → 米。"""
    p = K.sheet(fn, nu, nv)
    s, t = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    if mat == "flag":
        (x0, y0), (x1, _), (_, y1), _ = T.sign_uv(cell)
        p.uv = np.stack([x0 + p.uv[:, 0] * (x1 - x0), y0 + p.uv[:, 1] * (y1 - y0)], 1)
    a.put(p, mat, col, 0, sway=sway(s.ravel(), t.ravel()), smooth=not flat)


def board(a, cell, p, w, h, yaw=0.0, back="#33241C", mat="wood", d=0.04):
    """船名板：一块薄板，画朝局部 −y。"""
    with a.at(p, yaw):
        a.put(box(-w / 2 - 0.03, w / 2 + 0.03, 0.0, d, -h / 2 - 0.03, h / 2 + 0.03, "", 0.5, a.rng), mat, back, 0)
        T.picture(a, cell, -w / 2, w / 2, -h / 2, h / 2, -0.006, "flag")


def steps(a, x0, x1, p0, p1, n, col="#8A6A4C", mat="wood", side=True):
    """梯子：(y, z) 从 p0 到 p1，n 级踏板。"""
    p0, p1 = A3(*p0), A3(*p1)
    for i in range(n):
        y, z = p0 + (p1 - p0) * (i + 1) / (n + 1)
        a.put(box(x0, x1, y - 0.12, y + 0.12, z - 0.035, z, "", 0.5, a.rng), mat, col, 0.05)
    if side:
        for x in (x0, x1):
            bar(a, (x, *(p0 - [0, 0.02])), (x, *(p1 - [0, 0.02])), 0.05, 0.20, mat, col, wear=0.5)


def panel(a, p0, p1, z0, z1, mat, col, d=0.0, uv=None, **kw):
    """竖直的一块板：俯视从 p0 走到 p1，朝行进方向右手边。"""
    p0, p1 = A3(*p0, 0), A3(*p1, 0)
    n = np.cross(unit(p1 - p0), (0, 0, 1)) * d
    q = quad(*(p + n + [0, 0, z] for p, z in ((p0, z0), (p1, z0), (p1, z1), (p0, z1))), uv)
    a.put(q if uv is not None else q.box_uv(a.rng), mat, col, 0, **kw)


def plan(w, y0, y1, n=5, front=1.3, rear=0.5, k=2.4):
    """舱的平面：前圆后收角。从左后角起，绕过船头，到右后角（俯视逆时针，朝外是右手边）。"""
    t = np.linspace(0, pi / 2, n + 1)
    f = np.stack([w * np.sin(t) ** (2 / k), y0 + front * (1 - np.cos(t) ** (2 / k))], 1)          # 从艏正中到右舷
    b = np.stack([w - rear + rear * np.cos(t[::2]) ** (2 / k), y1 - rear + rear * np.sin(t[::2]) ** (2 / k)], 1)
    R = np.concatenate([f, b])
    return np.concatenate([(R * A3(-1, 1))[::-1], R[1:]])


def lid(a, P, z, mat, col, up=True, occ=0.3):
    """平面轮廓 P 盖一块平板。"""
    V = np.column_stack([P, np.full(len(P), z)])
    n = len(P) // 2
    F = [(i, i + 1, len(P) - 2 - i, len(P) - 1 - i) for i in range(n - 1)] + ([(n - 1, n, n + 1)] if len(P) % 2 else [])
    a.put(facing(K.Piece(V, F).box_uv(a.rng), (0, 0, 1 if up else -1)), mat, col, 0, occ=occ)


def hoop(a, P, z0, z1, mat, col, out=0.0, wear=0.5, close=True, occ=0.6, d=0.0):
    """沿平面轮廓走一圈的竖条，out 往外挑多少；d 上沿往里收成的厚度。"""
    P = np.asarray(P, float)
    m = len(P)
    e = unit(np.roll(P, -1, 0) - P)
    nn = lambda q: np.stack([q[:, 1], -q[:, 0]], 1)
    N = unit(nn(e) + nn(np.roll(e, 1, 0)))
    if not close:
        N[0], N[-1] = nn(e[:1])[0], nn(e[-2:-1])[0]
    Q = P + N * out
    rows = [np.column_stack([Q, np.full(m, z)]) for z in (z0, z1)]
    if d:
        rows.append(np.column_stack([Q - N * d, np.full(m, z1)]))
        rows.insert(0, np.column_stack([Q - N * d, np.full(m, z0)]))
    G = np.array([np.r_[q, q[:1]] if close else q for q in rows])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[0], axis=0), axis=1))]
    v = np.array([0, d, d + z1 - z0, 2 * d + z1 - z0] if d else [0, z1 - z0])
    p = grid(G, np.stack(np.broadcast_arrays(s[None, :], v[:, None]), 2) + a.rng.uniform(0, 5, 2))
    p.wear = np.full(len(p.F), wear)
    a.put(p, mat, col, 0, occ=occ)


# ============================================================================ 天晴
RED, REDD, GOLD, PITCH = "#BE3A2C", "#9E2F26", "#D9B45A", "#33241C"
OAKD = ["#6A4A36", "#604231", "#73523C", "#5A3E2E"]
OAKL = ["#B98A5C", "#AE8054", "#C29466", "#B48659"]


def Appare(a):
    kn = [-11.7, -11.0, -9.5, -6.8, -2.5, 4.0, 8.6, 11.3]
    y = np.r_[-11.7, -11.4, -11.0, -10.3, -9.5, -8.4, -7.0, -5.2, -3.0, -0.5, 2.0, 4.5, 6.6, 8.6, 10.0, 11.3]
    h = Hull(y, kn, [.10, .52, 1.22, 1.68, 1.82, 1.82, 1.74, 1.50], [1.0, .0, -.62, -.82, -.88, -.86, -.66, -.25], [2.45, 2.18, 1.78, 1.38, 1.18, 1.15, 1.26, 1.52], [1.1, 1.0, .8, .58, .46, .45, .5, .55])
    h.band(a, -9, -0.06, 4, "white", "#7E4038", shade=(0.85, 1.0))
    h.band(a, -0.06, 0.10, 1, "white", "#2E2724")
    h.strakes(a, 0.10, h.zs, 5, "wood", OAKD)
    for lo, hi, c in ((-9, 0.10, "#7E4038"), (0.10, 9, OAKD[1])):
        h.end(a, lo, hi, 4, "white" if lo < 0 else "wood", c, inside=0.0 if lo < 0 else 0.10)
    h.rib(a, h.zs - 0.20, 0.10, 0.13, "wood", PITCH, off=0.02)
    for q in (h.cut(-11.7, -7.5), h.cut(4.2, 11.3)):                                             # 中段外板压在矢仓底下，不走红条
        q.rib(a, q.zs, 0.16, 0.07, "lacquer", RED, off=-0.02, dz=0.03)
    post(a, [(-11.05, -.02), (-11.45, .55), (-11.72, 1.45), (-11.84, 2.35), (-11.80, 3.05)], [.20, .24, .26, .26, .24], [.34, .40, .42, .38, .32], "wood", PITCH)        # 水押：微微后仰的艏柱
    post(a, [(-11.80, 3.02), (-11.79, 3.12)], .30, .40, "white", GOLD)
    post(a, [(-11.79, 3.12), (-11.76, 3.26)], .27, .36, "lacquer", RED)
    post(a, [(-11.05, -.06), (-10.6, -.34), (-9.5, -.80), (-6, -1.02), (2, -1.06), (9.0, -.92), (10.4, -.62)], .16, .30, "wood", PITCH)                                             # 龙骨
    post(a, [(11.42, 1.30), (11.40, .3), (11.36, -.85)], .10, [.30, .55, .70], "wood", OAKD[0])
    screw(a, 10.55, -.52)
    f, m, s = h.cut(-11.3, -7.4), h.cut(-7.6, 4.3), h.cut(4.1, 11.3)
    f.deck(a, 1.32, "wood", OAKL, 6)
    f.band(a, 1.30, f.zs, 1, "wood", OAKD[2], off=-0.09, inner=True)
    s.deck(a, 0.98, "wood", OAKL, 8)
    s.band(a, 0.96, s.zs, 1, "wood", OAKD[2], off=-0.09, inner=True)
    for x in SIDES:                                                                             # 系缆桩、锚机
        a.put(K.lathe([(.09, 0), (.08, .30), (.12, .34), (.12, .40), (.002, .43)], 8).move(x * .55, -9.3, 1.32), "wood", PITCH, 0, smooth=True)
    a.put(cbox(a.rng, -.28, .28, -10.35, -9.95, 1.32, 1.58), "wood", OAKD[0])
    rod(a, [(-.42, -10.15, 1.70), (.42, -10.15, 1.70)], .10, "white", "#4B4D4E", 8, True)

    # 矢仓：一层客舱
    X0, Y0, Y1, Z0, Z1 = 1.80, -7.5, 4.2, 1.05, 3.32
    a.put(box(-X0, X0, Y0, Y1, Z0 - .02, Z0 + .03, "tfklr"), "wood", OAKD[3], 0)
    sd = T.sides(-X0, X0, Y0, Y1)
    WZ, WH = 1.86, 0.86
    for q, n, w in (("R", 7, 1.04), ("L", 7, 1.04), ("F", 3, .92)):
        t, yaw, L = sd[q]
        gap = (L - n * w) / (n + 1)
        H = [(gap + i * (w + gap), WZ, w, WH) for i in range(n)]
        with a.at(t, yaw):
            T.wall(a, L, Z0, Z1, OAKD[3], H, "wood", step=3.0, dirt=False, eave=False)
            T.siding(a, L, Z0, Z1, OAKD[0], H, step=.27, vertical=True)
            for x, z, w_, h_ in H:
                T.window(a, x, z, w_, h_, cell="shoji", lit=True, frame=REDD, panes=1, lite=True)
                for u in np.linspace(x, x + w_, 6)[1:-1]:
                    bar(a, (u, -.005, z), (u, -.005, z + h_), .035, .03, "wood", PITCH, up=(0, -1, 0), caps=False)
                bar(a, (x, -.012, z + h_ * .5), (x + w_, -.012, z + h_ * .5), .035, .03, "wood", PITCH, up=(0, -1, 0), caps=False)
            for z, c, mt in ((Z0 + .08, RED, "lacquer"), (WZ - .16, PITCH, "wood"), (WZ + WH + .14, PITCH, "wood")):
                beam(a, (-.04, -.045, z), (L + .04, -.045, z), .07, .12, mt, c)
    t, yaw, L = sd["B"]
    with a.at(t, yaw):
        D = (1.15, Z0, 1.3, 1.86)
        T.wall(a, L, Z0, Z1, OAKD[3], [D], "wood", step=3.0, dirt=False, eave=False)
        T.siding(a, L, Z0, Z1, OAKD[0], [D], step=.27, vertical=True)
        a.put(quad((1.15, .05, Z0), (2.45, .05, Z0), (2.45, .05, Z0 + 1.86), (1.15, .05, Z0 + 1.86), T.glass_uv("slats")), "glass", "#FFFFFF", 0)
        for x in (1.15, 1.80, 2.45):
            bar(a, (x, -.01, Z0), (x, -.01, Z0 + 1.86), .08, .08, "lacquer", RED, up=(0, -1, 0))
        bar(a, (1.05, -.01, Z0 + 1.9), (2.55, -.01, Z0 + 1.9), .10, .10, "lacquer", RED)
    for sx in SIDES:
        for yy in (Y0, Y1):
            bar(a, (sx * X0, yy, Z0), (sx * X0, yy, Z1), .17, .17, "wood", PITCH, up=(0, 1, 0), caps=False, wear=.6)
    board(a, "b_name", (0, Y0 - .07, 1.52), .84, .38, back=GOLD, mat="white", d=.03)

    # 二层露天甲板
    X2, F2, B2, Z2 = 1.90, -7.72, 4.42, 3.44
    a.put(box(-X2, X2, F2, B2, Z1 - .02, Z2 - .012, "t"), "wood", OAKD[2], 0, occ=.5)
    e = np.linspace(-X2, X2, 13)
    for i in range(12):
        a.put(quad((e[i] + .006, F2, Z2), (e[i + 1] - .006, F2, Z2), (e[i + 1] - .006, B2, Z2), (e[i] + .006, B2, Z2), np.array([(F2, 0), (F2, .3), (B2, .3), (B2, 0)]) + a.rng.uniform(0, 5, 2)), "wood", OAKL[i % 4], .04, occ=.25)
    a.put(quad((-X2, F2, Z2 - .014), (X2, F2, Z2 - .014), (X2, B2, Z2 - .014), (-X2, B2, Z2 - .014)).box_uv(), "wood", PITCH, 0, occ=.2)
    for p, q in (((-X2, F2), (X2, F2)), ((X2, F2), (X2, B2)), ((X2, B2), (-X2, B2)), ((-X2, B2), (-X2, F2))):
        beam(a, (*p, Z2 - .06), (*q, Z2 - .06), .06, .19, "lacquer", RED, segs=2)
    r_ = X2 - .06
    railing(a, [(.52, B2 - .06, Z2), (-r_, B2 - .06, Z2), (-r_, F2 + .06, Z2), (r_, F2 + .06, Z2), (r_, B2 - .06, Z2), (1.46, B2 - .06, Z2)], .96, RED, step=1.18, pw=.07, top=(.10, .07), mids=(.36, .68), mw=.035)
    for x, yy in ((-r_, B2 - .06), (-r_, F2 + .06), (r_, F2 + .06), (r_, B2 - .06), (.52, B2 - .06), (1.46, B2 - .06)):            # 拟宝珠
        a.put(K.lathe([(.05, 0), (.065, .02), (.035, .05), (.06, .10), (.05, .15), (.003, .21)], 8).move(x, yy, Z2 + .98), "white", GOLD, 0, smooth=True)
    for i, yy in enumerate((-6.05, -4.70, -3.35, -2.00, -0.65, 0.70, 2.05)):
        for x in SIDES:
            bench(a, (x * .98, yy, Z2), 1.42)

    # 武田菱阵幕：两侧各四幅，正面不挂，免得挡住前排看船头
    def maku(p, yaw, n, w, top, hgt):
        for i in range(n):
            f_ = a.rng.uniform(0, 6)
            with a.at(p, yaw):
                fn = lambda s, t, i=i: np.stack([(i + s) * w, -.03 - .035 * (1 - t) * (1 + np.sin(s * TAU * 1.5 + f_)), top - hgt * (1 - t) - (.045 * np.sin(pi * ((s * 2) % 1.0001))) * t ** 3 + .02 * np.sin(s * TAU + f_) * (1 - t)], 1)
                flag(a, fn, "b_maku", 8, 4, lambda s, t: .055 * (1 - t))
    W4 = 9.6 / 4
    maku((X2 + .035, -6.9, 0), pi / 2, 4, W4, Z2 + .90, 1.30)
    maku((-X2 - .035, 2.7, 0), -pi / 2, 4, W4, Z2 + .90, 1.30)

    # 后部敞开的甲板：柱、顶架、收拢的顶棚、桅杆、梯子
    for x in SIDES:
        for yy in (5.9, 7.7, 9.6):
            hx = h.at(yy)[0] - .13
            bar(a, (x * hx, yy, .98), (x * hx, yy, 3.36), .11, .11, "wood", OAKD[0], up=(0, 1, 0), caps=False, wear=.6)
        beam(a, (x * (X0 - .06), 4.3, 3.36), (x * (h.at(9.8)[0] - .13), 9.8, 3.36), .12, .14, "wood", OAKD[1], segs=3)
        P = [(x * (h.at(q)[0] - .10), q, h.at(q)[1] + .05) for q in (4.4, 6.6, 8.6, 10.2, 11.15)]
        railing(a, P, .72, RED, step=1.1, pw=.06, mids=(.5,))
        with a.at((x * (h.at(7)[0] - .42), 7.6, .98), x * pi / 2):
            bench(a, (0, 0, 0), 2.6)
    railing(a, [(-h.at(11.15)[0] + .1, 11.15, 1.55), (h.at(11.15)[0] - .1, 11.15, 1.55)], .72, RED, step=1.0, pw=.06)
    for yy in (5.9, 7.7, 9.7):
        beam(a, (-h.at(yy)[0] + .10, yy, 3.46), (h.at(yy)[0] - .10, yy, 3.46), .10, .10, "wood", OAKD[1])
    zig = lambda s, t: np.stack([(2 * s - 1) * 1.72, 8.0 + 1.62 * t, 3.56 + .20 * (1 - (2 * s - 1) ** 2) + .10 * np.abs(((t * 7) % 1.0) * 2 - 1)], 1)                   # 顶棚收成一叠褶
    flag(a, zig, "b_plain", 5, 14, lambda s, t: 0 * s, "#F3E7CE", flat=True)
    steps(a, .58, 1.40, (6.55, 1.0), (4.42, 3.50), 9, OAKD[2])
    MY = 6.9
    rod(a, [(0, MY, .95), (0, MY, 3.5), (0, MY, 6.5), (0, MY, 9.35)], [.17, .165, .13, .09], "wood", "#A87B50", 10, True)
    for z, c in ((3.62, RED), (5.0, PITCH), (5.7, PITCH), (8.95, RED)):
        a.put(K.lathe([(.12, -.06), (.185 if z < 6 else .125, -.05), (.185 if z < 6 else .125, .05), (.12, .06)], 10).move(0, MY, z), "lacquer" if c == RED else "wood", c, 0)
    a.put(K.lathe([(.10, 0), (.13, .03), (.07, .08), (.10, .15), (.003, .26)], 8).move(0, MY, 9.33), "white", GOLD, 0, smooth=True)
    rod(a, [(-1.85, MY - .22, 5.55), (0, MY - .22, 5.60), (1.85, MY - .22, 5.55)], [.055, .085, .055], "wood", "#A87B50", 7, True)                                            # 帆桁和卷起来的帆
    x = np.linspace(-1.62, 1.62, 11)
    a.put(PG.loft([np.stack([np.full(8, q), MY - .24 + .14 * (1 - .35 * abs(q) / 1.6) * np.cos(np.arange(8) * TAU / 8), 5.38 + (.05 if i % 2 else 0) + .17 * (1 - .35 * abs(q) / 1.6) * np.sin(np.arange(8) * TAU / 8)], 1) for i, q in enumerate(x)], rng=a.rng), "wood", "#F1E6CD", 0, smooth=True)
    for q in x[1:-1:2]:
        a.put(K.lathe([(.15, -.025), (.185, -.02), (.185, .02), (.15, .025)], 8).turn(0, pi / 2, 0).size(1, .95, 1.12).move(q, MY - .235, 5.42), "lacquer", REDD, 0)
    for p in ((-1.80, MY - .22, 5.58), (1.80, MY - .22, 5.58)):
        rod(a, [(0, MY, 7.6), p], .012, "white", "#5A5148", 3)
    for p in ((-1.72, 8.9, 1.35), (1.72, 8.9, 1.35), (0, -7.6, 4.45), (0, 11.2, 2.25)):
        rod(a, [(0, MY, 8.9), p], .014, "white", "#5A5148", 3)
    flag(a, lambda s, t: np.stack([.06 * np.sin(s * 5) * s, MY + .08 + 1.15 * s, 9.1 + (t - .5) * .34 * (1 - .75 * s) - .10 * s], 1), "b_plain", 5, 1, lambda s, t: .14 * s, RED)
    for x in SIDES:                                                                              # 風林火山幟
        px, py = x * 1.28, 10.55
        rod(a, [(px, py, .98), (px, py, 6.35)], .030, "wood", "#D8B77E", 6, True)
        rod(a, [(px, py - .04, 6.18), (px, py + .74, 6.18)], .016, "wood", "#D8B77E", 5, True)
        a.put(K.lathe([(.03, 0), (.055, .04), (.003, .12)], 6).move(px, py, 6.34), "white", GOLD, 0)
        fn = lambda s, t, x=x: np.stack([px + .07 * np.sin((s if x > 0 else 1 - s) * 3.2 + t * 4) * (s if x > 0 else 1 - s), py + .04 + .66 * (s if x > 0 else 1 - s), 3.22 + 2.94 * t], 1)
        flag(a, fn, "b_nobori", 4, 8, lambda s, t, x=x: .12 * (s if x > 0 else 1 - s) * (1.15 - .5 * t))
    L = [(-1.45, F2 - .16, 3.02), (1.45, F2 - .16, 3.02), (0, 8.2, 3.12)]
    for p in L[:2]:
        chochin(a, (p[0], p[1], 3.42), .15, .42)
        bar(a, (p[0], F2 + .02, 3.42), (p[0], F2 - .20, 3.42), .04, None, "wood", PITCH)
    chochin(a, (0, 7.72, 3.42), .15, .40)
    L[2] = (0, 7.72, 3.05)
    return dict(ride=[(.98, -6.10, Z2 + .44)], lamp=L)


# ============================================================================ 白鳥の湖
SWAN, SWAN2, BEAK = "#FCF8EE", "#E6EDEF", "#F09A38"


def SwanShip(a):
    y = np.r_[-9.15, -9.10, -8.98, -8.75, -8.35, -7.8, -7.1, -6.2, -5.0, -3.2, -1.0, 1.5, 4.0, 5.8, 7.2, 8.2, 8.8, 9.15]
    I = lambda *q: PG.spline(y, [-9.15, -8.75, -8.0, -7.0, -5.0, -1.0, 4.0, 7.2, 9.15], q)
    t = np.clip((y + 9.15) / 3.4, 0, 1)
    h = Hull(y, None, np.where(y < -5.75, 2.06 * np.sqrt(np.clip(1 - (1 - t) ** 2.3, 0, 1)), np.interp(y, [-5.75, -3.2, -1.0, 1.5, 4.0, 5.8, 7.2, 8.2, 8.8, 9.15], [2.06, 2.15, 2.18, 2.18, 2.12, 1.98, 1.66, 1.24, .82, .50])),
             I(.62, -.15, -.60, -.84, -.98, -1.02, -.96, -.55, .55), I(1.42, 1.66, 1.86, 1.92, 1.74, 1.62, 1.72, 2.10, 2.62), np.interp(y, [-9.15, -7, -1, 5, 9.15], [.75, .60, .55, .58, .80]))      # 圆胸脯、翘艉
    h.band(a, -9, -0.08, 5, "white", "#8FAEBB", shade=(0.80, 1.0))
    h.band(a, -0.08, 0.12, 1, "white", "#5E93AE")
    h.band(a, 0.12, h.zs, 4, "white", SWAN)
    h.end(a, -9, 9, 5, "white", SWAN)
    q = h.cut(-6.42, 9.15)
    q.rib(a, q.zs, .16, .08, "white", "#FFFDF6", off=-.03, dz=.02)
    post(a, [(-8.2, -.52), (-6, -1.02), (0, -1.16), (6, -.98), (7.9, -.30)], .16, .26, "white", "#7E9DAB")
    post(a, [(8.35, .45), (8.35, -.95)], .08, [.40, .75], "white", "#7E9DAB")
    screw(a, 7.75, -.62)
    q = h.cut(-9.15, -6.4)                                                                     # 胸口接着外板往上收圆，脖子从这里长出来
    dome = np.interp(q.y, [-9.15, -8.0, -6.4], [.45, .60, .32]) * np.sqrt(q.b / 2.06)
    e = np.sin(np.linspace(-pi / 2, pi / 2, 17))
    G = np.stack([np.outer(e, q.b), np.broadcast_to(q.y, (17, len(q.y))), q.zs + np.outer(np.sqrt(1 - e * e), dome)], 2)
    a.put(facing(grid(G, np.stack([G[..., 1], G[..., 0]], 2)), (0, 0, 1)), "white", SWAN, 0, smooth=True, occ=.5)
    h.end(a, -9, 9, 6, "white", SWAN, stern=False)
    q = h.cut(-6.4, 9.05)
    q.deck(a, 1.50, "wood", OAKL, 8, inset=.07)
    q.band(a, 1.48, q.zs, 1, "white", SWAN, off=-.08, inner=True)
    z = h.at(-6.4)
    G = np.array([np.stack([e * z[0] * .97, 0 * e - 6.4, 0 * e + 1.48], 1), np.stack([e * z[0], 0 * e - 6.4, z[1] + dome[-1] * np.sqrt(1 - e * e)], 1)])
    a.put(facing(grid(G, np.stack([G[..., 0], G[..., 2]], 2)), (0, 1, 0)), "white", SWAN, 0)

    # 舱：一圈大窗，窗里是橡木内饰
    CW, C0, C1, Z0, Z1 = 1.86, -5.1, 6.1, 1.48, 3.36
    P = plan(CW, C0, C1, 5, 1.5, .5)
    hoop(a, P, Z0, 1.98, "white", SWAN, wear=.1)
    hoop(a, P, 3.10, Z1, "white", SWAN, wear=.1)
    hoop(a, P, 1.92, 2.00, "wood", "#A9774A", out=.045, d=.06)
    hoop(a, P, 3.06, 3.14, "white", "#FFFDF6", out=.035, d=.06)
    seg = np.roll(P, -1, 0) - P
    for k in range(len(P)):                                                                              # 逐段立窗：长段再等分
        p, d = P[k], seg[k]
        L = np.linalg.norm(d)
        n = max(1, int(round(L / 1.12)))
        for j in range(n):
            u, v = p + d * j / n, p + d * (j + 1) / n
            lo = a.rng.choice([.02, .30, .52]) if L / n < .9 else a.rng.choice([.0, .12])
            panel(a, u, v, 1.98, 3.10, "glass", "#FFFFFF", 0.0, T.glass_uv("diner", lo, min(1.0, lo + .86 * min(1, L / n / 1.1))), occ=.2)
            if L / n > .30 or j == 0:
                q = A3(*u, 0) + np.cross(unit(A3(*d, 0)), (0, 0, 1)) * .015
                bar(a, q + [0, 0, 1.98], q + [0, 0, 3.10], .10 if L / n > .5 else .055, .06, "white", "#FFFDF6", up=tuple(np.cross(unit(A3(*d, 0)), (0, 0, 1))), caps=False)
    with a.at((0, C1 + .01, 0), pi):                                                         # 后门
        a.put(quad((-.45, -.03, 1.50), (.45, -.03, 1.50), (.45, -.03, 3.08), (-.45, -.03, 3.08), T.glass_uv("diner", .1, .6)), "glass", "#FFFFFF", 0)
        for x in (-.48, 0, .48):
            bar(a, (x, -.05, 1.50), (x, -.05, 3.12), .07, .05, "wood", "#A9774A", up=(0, -1, 0))

    # 露天上层甲板
    Z2 = 3.46
    R = plan(CW + .16, C0 - .12, C1 + .22, 5, 1.55, .5)
    hoop(a, R, Z1 - .02, Z2 + .06, "white", SWAN, d=.12)
    lid(a, R, Z1, "white", "#E2E2DA", up=False)
    lid(a, R, Z2, "wood", "#BE9062")
    for x in np.linspace(-1.75, 1.75, 11):                                                   # 甲板缝
        ya = C0 + .10 + 1.5 * (1 - (1 - (abs(x) / 1.95) ** 2.4) ** (1 / 2.4))
        a.put(quad((x - .012, ya, Z2 + .004), (x + .012, ya, Z2 + .004), (x + .012, C1 + .02, Z2 + .004), (x - .012, C1 + .02, Z2 + .004)).box_uv(), "wood", "#8E6844", 0, occ=.1)
    r = plan(CW + .08, C0 - .03, C1 + .12, 5, 1.5, .5)
    P3 = [(*q, Z2 + .05) for q in r]
    rail = lambda Q: railing(a, Q, .92, "#F6F1E4", "white", step=1.15, pw=.045, top=(.075, .05), mids=(.32, .64), mw=.026, topmat="wood", topcol="#A9774A")
    rail(P3)
    rail([P3[-1], (-.38, P3[-1][1], Z2 + .05)])
    for yy in (-2.75, -1.35, .05, 1.45, 2.85):
        for x in SIDES:
            bench(a, (x * .98, yy, Z2), 1.34, col="#B98A5C", legs="#EFE9DA")
    bench(a, (0, -4.02, Z2), 1.5, legs="#EFE9DA")
    steps(a, -1.30, -.52, (8.05, 1.50), (6.30, 3.50), 8, "#B98A5C")

    # 收拢的翅膀：先铺一张鼓起的底，再一层层盖羽毛
    zlo = lambda q: np.interp(q, [-6.62, -6.55, -6.35, -6.0, -5.4, -4.4, -2, 3, 6.5, 8.6], [1.16, .98, .82, .66, .50, .38, .30, .46, 1.05, 2.0])
    zhi = lambda q: np.interp(q, [-6.62, -6.55, -6.35, -6.0, -5.4, -4, 0, 4, 6.5, 8.6], [1.22, 1.40, 1.58, 1.74, 1.88, 1.98, 1.96, 2.08, 2.42, 2.85])
    dense = [Hull(np.array([q, q + .01]), None, *(np.interp([q, q + .01], y, w) for w in (h.b, h.zb, h.zs, h.f))) for q in np.linspace(-9, 9, 73)]

    def skin(yy, zz):
        """翅膀底面的半宽：贴着船舷再鼓出去一点。"""
        yy, zz = np.broadcast_arrays(np.asarray(yy, float), np.asarray(zz, float))
        t = np.clip((yy + 9) / 18 * 72, 0, 71.999)
        i, q = t.astype(int), t % 1
        g = lambda j, z: dense[j].half(z)[0]
        base = np.array([g(j, z) * (1 - w) + g(j + 1, z) * w for j, z, w in zip(i.ravel(), zz.ravel(), q.ravel())]).reshape(yy.shape)
        lo, hi = zlo(yy), zhi(yy)
        v = np.clip((zz - (lo + hi) / 2) / ((hi - lo) / 2 + 1e-6), -1, 1)
        return base + .03 + .24 * np.sqrt(1 - v * v) * np.clip((yy + 6.64) / 1.4, 0, 1) ** .5

    def feather(s_, c0, c1, c2, w0, lift, col, nu=4, nv=8, crown=.075, fat=.72):
        """一片羽：中线是 (y, z) 的二次曲线，根窄、尖圆，横着微拱。"""
        t = np.linspace(0, 1, nv + 1)
        c = np.outer((1 - t) ** 2, c0) + np.outer(2 * t * (1 - t), c1) + np.outer(t ** 2, c2)
        d = unit(np.gradient(c, axis=0))
        n = np.stack([-d[:, 1], d[:, 0]], 1)
        w = w0 * np.minimum(1, .45 + 1.1 * t) * np.sqrt(np.clip(t / .14, .02, 1)) * np.sqrt(np.clip(1 - np.clip((t - fat) / (1 - fat), 0, 1) ** 2, .0004, 1))
        q = np.linspace(-1, 1, nu + 1)
        G = c[:, None] + n[:, None] * (w[:, None] * q)[..., None]
        G[..., 0] = np.minimum(G[..., 0], 8.56)
        G[..., 1] = np.clip(G[..., 1], zlo(G[..., 0]) + .01, zhi(G[..., 0]) - .01)
        x = skin(G[..., 0], G[..., 1]) + lift * (1 - .7 * np.abs(q) ** 5) + crown * (1 - q * q) * np.minimum(1, 4 * (1 - t) + .3)[:, None] - .02 * np.abs(q) ** 3
        V = np.stack([s_ * x, G[..., 0], G[..., 1]], 2)
        p = grid(V, np.stack([np.broadcast_to(c[:, :1], x.shape), G[..., 1]], 2) + a.rng.uniform(0, 3, 2))
        k = (1.03 - .25 * np.abs(q) ** 4)[None, :] * (1 - .10 * np.clip(1 - 3 * t, 0, 1) - .14 * np.clip((t - .90) / .1, 0, 1))[:, None]
        a.put(facing(p, (s_, 0, 0)), "white", col, .008, k=k.ravel()[p.use], smooth=True, occ=.8)

    for s_ in SIDES:
        u, v = np.r_[-6.62, -6.55, -6.35, -6.0, -5.4, np.linspace(-4.6, 8.6, 16)], np.linspace(0, 1, 7)
        Z = zlo(u)[None] + (zhi(u) - zlo(u))[None] * v[:, None]
        Y = np.broadcast_to(u, Z.shape)
        x = skin(Y, Z)
        G = np.concatenate([np.stack([x, Y, Z], 2), np.stack([x[::-1] - np.minimum(.09, .03 + 2 * (x[::-1] - x[-1:])), Y[::-1], Z[::-1]], 2)])                    # 里面也要有一层：高出船舷的那截从甲板上看得见背面
        p = grid(G * A3(s_, 1, 1), np.stack([G[..., 1], G[..., 2]], 2))
        a.put(p if s_ > 0 else flip(p), "white", SWAN2, 0, smooth=True)
        for i in range(7):                                                                    # 初级飞羽：最长，往尾巴上翘
            q = i / 6
            feather(s_, (-.6 + .2 * i, .62 + 1.05 * q), (4.2, .50 + 1.45 * q), (7.35 + .22 * i, 1.02 + 1.95 * q), .24, .03 + .012 * i, SWAN if i % 2 else SWAN2, nv=11, fat=.80)
        for i in range(7):                                                                    # 次级
            q = i / 6
            feather(s_, (-4.4 + .1 * i, .58 + 1.10 * q), (-1.0, .42 + 1.34 * q), (2.1 + .30 * i, .62 + 1.40 * q), .215, .085 + .012 * i, SWAN2 if i % 2 else SWAN, nv=9, fat=.76)
        for r_, (y0, L, n, lf) in enumerate(((-3.7, 2.1, 6, .135), (-4.9, 1.9, 6, .165), (-6.0, 1.75, 5, .195))):    # 覆羽三排，前排压后排
            for i in range(n):
                q = (i + .5) / n
                zz = lambda yy: zlo(yy) + (zhi(yy) - zlo(yy)) * q
                feather(s_, (y0, zz(y0)), (y0 + L * .5, zz(y0 + L * .5) - .02), (y0 + L, zz(y0 + L) + .02), .80 / n + .06, lf, SWAN if (i + r_) % 2 else SWAN2, nv=6, fat=.55, crown=.045)

    # 尾羽
    for i in (-3, 3, -2, 2, -1, 1, 0):
        L = 2.25 - .15 * abs(i)
        t = np.linspace(0, 1, 8)
        q = K.lathe(np.stack([.006 + .30 * np.sin(pi * np.clip(t, .02, .985) ** .80) ** .75, t * L], 1), 8).size(1.0, .34, 1.0)
        q.turn(0, i * .15, 0).turn(-.70 + .05 * abs(i), 0, 0).move(i * .15, 8.45 - .06 * abs(i), 2.10 - .03 * abs(i))
        a.put(q.box_uv(a.rng), "white", SWAN if i % 2 else SWAN2, 0, smooth=True)

    # 颈与头
    t = np.linspace(0, 1, 22)
    kt = [0, .16, .34, .52, .70, .86, 1.0]
    C = np.stack([0 * t, PG.spline(t, kt, [-7.25, -7.62, -7.98, -7.72, -7.20, -7.25, -7.95]), PG.spline(t, kt, [.95, 1.95, 3.10, 4.25, 5.35, 6.30, 6.85])], 1)
    a.put(K.tube(C, PG.spline(t, kt, [1.66, 1.20, .76, .55, .43, .385, .32]), 20, up=(1.0, 0, 0)), "white", SWAN, 0, smooth=True, occ=.6)
    k = 3.5
    with a.at((0, -8.12, 6.92), R=K.rot(.10, 0, 0)):
        head = PG.blob([((0, 0, 0), (.125 * k, .165 * k, .120 * k), (.15, 0, 0)), ((0, .06 * k, -.045 * k), (.115 * k, .12 * k, .115 * k), (0, 0, 0)), ((0, -.125 * k, -.028 * k), (.080 * k, .11 * k, .070 * k), (0, 0, 0)), ((0, .165 * k, -.115 * k), (.106 * k, .110 * k, .135 * k), (-.35, 0, 0))], .055, 800).box_uv(a.rng)
        a.put(head, "white", SWAN, 0, smooth=True, occ=.5)
        N = np.arange(12) * TAU / 12
        a.put(PG.loft([np.stack([w * k * np.cos(N), 0 * N + q * k, (z + hh * np.sin(N)) * k], 1) for q, w, hh, z in ((-.17, .068, .056, -.032), (-.235, .061, .042, -.046), (-.31, .053, .029, -.061), (-.375, .043, .020, -.072), (-.405, .020, .010, -.076))]), "white", BEAK, 0, smooth=True)
        a.put(PG.loft([np.stack([w * k * np.cos(N), 0 * N + q * k, (z + hh * np.sin(N)) * k], 1) for q, w, hh, z in ((-.130, .079, .066, -.020), (-.185, .0765, .0655, -.031), (-.218, .0695, .0545, -.040))], caps=False), "white", "#33302F", 0, smooth=True)      # 喙根黑
        a.put(K.lathe([(.004, -.02 * k), (.027 * k, -.008 * k), (.024 * k, .013 * k), (.004, .022 * k)], 9).move(0, -.185 * k, .024 * k), "white", "#33302F", 0, smooth=True)
        ey, ez = -.100 * k, .026 * k                                                            # 眼睛贴着头的曲面摆：就近取一圈顶点拟合切面
        for s_ in SIDES:
            V = head.V[head.V[:, 0] * s_ > .1]
            V = V[np.argsort(np.hypot(V[:, 1] - ey, V[:, 2] - ez))[:14]]
            (x0, by, bz), *_ = np.linalg.lstsq(np.column_stack([np.ones(len(V)), V[:, 1] - ey, V[:, 2] - ez]), V[:, 0], rcond=None)
            n = unit(A3(1, -by, -bz) * s_)
            u = unit(np.cross((0, 0, 1), n))
            R = np.stack([u, np.cross(n, u), n], 1)                                              # 局部 X 沿头侧水平、Z 朝外
            fwd = 1 if u[1] < 0 else -1
            for r_, dx, dz, up, c, sq in ((.033, .006, -.003, .0025, "#33302F", (1.5, .95)), (.020, 0, 0, .0075, "#1E1C1E", (1, 1)), (.0065, .007, .008, .0135, "#FFFFFF", (1, 1))):
                e = K.lathe([(r_ * k, -.012 * k), (r_ * k, .0), (r_ * k * .72, .0055 * k), (.004, .008 * k)], 12).size(*sq, 1)
                a.put(e.move(fwd * dx * k, dz * k, up * k).turn(R).move(x0, ey, ez), "white", c, 0, smooth=True)

    for s_ in SIDES:                                                                             # 船名、救生圈
        board(a, "b_swan", (s_ * (CW + .145), 3.3, Z2 + .52), 1.75, .62, s_ * pi / 2, "#A9774A")
        ring(a, (s_ * (CW + .17), 5.0, Z2 + .52), .30, .06, s_ * pi / 2)
    L = [(0, C0 - .30, 3.24), (0, C1 + .34, 3.24), (0, -2.0, 5.1)]
    for p in L[:2]:
        bulb(a, p, .09, base="#C9B58A")
    rod(a, [(0, 4.6, Z2), (0, 4.6, 5.75)], .035, "white", "#F6F1E4", 6, True)
    bulb(a, (0, 4.6, 5.84), .09, base="#C9B58A")
    L[2] = (0, 4.6, 5.84)
    return dict(ride=[(.98, -2.80, Z2 + .44)], lamp=L)


# ============================================================================ 小船通用件
def outboard(a, y, z, s=1.0, col="#F4EFE3", stripe="#2F6E9E"):
    """舷外机：挂在艉板 y 处，z 是艉板顶。"""
    with a.at((0, y, z)):
        a.put(cbox(a.rng, -.15 * s, .15 * s, .10 * s, .56 * s, .10 * s, .52 * s, .07 * s), "white", col, 0)
        a.put(box(-.155 * s, .155 * s, .14 * s, .53 * s, .24 * s, .31 * s), "white", stripe, 0)
        a.put(box(-.07 * s, .07 * s, -.10 * s, .16 * s, -.22 * s, .14 * s, "", .4), "white", "#4B4D4E", 0)
        a.put(K.Piece([(sx * .045 * s, yy * s, zz * s) for sx in SIDES for yy, zz in ((.18, .12), (.42, .12), (.38, -1.18), (.24, -1.18))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]).box_uv(), "white", "#5C6063", 0)
        a.put(box(-.10 * s, .10 * s, .16 * s, .56 * s, -.86 * s, -.84 * s), "white", "#5C6063", 0)
    screw(a, y + .46 * s, z - 1.02 * s, .15 * s, 3, shaft=.30 * s)


def bunting(a, p0, p1, n, sag, cols, h=.26, w=.20, sway=.05):
    """一根绳上挂一串三角小旗。"""
    p0, p1 = A3(*p0), A3(*p1)
    at = lambda q: p0 + (p1 - p0) * q - A3(0, 0, sag * 4 * q * (1 - q))
    rod(a, [at(q) for q in np.linspace(0, 1, max(4, n // 2))], .008, "white", "#E9E2CF", 3)
    d = unit(p1 - p0) * w / 2
    (x0, y0), _, (x1, y1), _ = T.sign_uv("b_plain")
    for i in range(n):
        c = at((i + .5) / n)
        a.put(K.Piece([c - d, c + d, c - A3(0, 0, h)], [(0, 1, 2)], None, np.array([(x0, y0), (x0 + .2, y0), (x0 + .1, y0 + .2)])), "flag", cols[i % len(cols)], .02, sway=[0, 0, sway])


def tyre(a, x, y, z, r=.24):
    s = 1 if x > 0 else -1
    a.put(donut(r, .075, 11, 5).turn(0, 0, pi / 2).move(x + s * .06, y, z), "white", "#45484A", 0, smooth=True)
    rod(a, [(x + s * .05, y, z + r), (x - s * .04, y, z + r + .28)], .012, "white", "#CDBB94", 3)


def seat(a, x, y, z, w=.52, col="#F4EFE3", pad="#4C86AE"):
    """快艇座椅：坐面高 z+0.40，人面朝 −y。"""
    with a.at((x, y, z)):
        a.put(cbox(a.rng, -w / 2, w / 2, -.24, .24, 0, .30, .03), "white", col, 0)
        a.put(cbox(a.rng, -w / 2 + .02, w / 2 - .02, -.25, .20, .28, .40, .035), "white", pad, 0)
        with a.at((0, .24, .34), R=K.rot(-.16, 0, 0)):
            a.put(cbox(a.rng, -w / 2, w / 2, -.01, .09, 0, .52, .035), "white", col, 0)
            a.put(cbox(a.rng, -w / 2 + .05, w / 2 - .05, -.05, .01, .06, .47, .02), "white", pad, 0)


# ============================================================================ 钓公鱼的棚船
def DomeBoat(a):
    kn = [-4.5, -4.0, -3.0, 0, 3.5, 4.5]
    h = Hull(np.r_[-4.5, -4.25, -3.9, -3.2, -1.5, 0, 1.5, 3.0, 4.0, 4.5], kn, [1.20, 1.50, 1.66, 1.70, 1.70, 1.62], [.20, -.12, -.32, -.36, -.34, -.24], [.66, .60, .54, .50, .50, .52], .22)
    h.band(a, -9, .04, 4, "white", "#7E4A40", shade=(.85, 1))
    h.band(a, .04, h.zs, 2, "white", "#4B7F98")
    for st in (True, False):
        h.end(a, -9, .04, 3, "white", "#7E4A40", st)
        h.end(a, .04, 9, 2, "white", "#4B7F98", st)
        yy = h.y[-1 if st else 0]
        bar(a, (-h.at(yy)[0], yy, h.at(yy)[1]), (h.at(yy)[0], yy, h.at(yy)[1]), .12, .10, "white", "#45484A", wear=.3)
    h.rib(a, h.zs, .10, .10, "white", "#45484A")
    h.deck(a, h.zs, "wood", OAKL, 9, inset=.02)
    W, Y0, Y1, Z0, Z1, RISE = 1.34, -2.75, 3.15, .50, 2.18, .40
    CREAM, GRN = "#EFE6CE", "#5E9088"
    sd = T.sides(-W, W, Y0, Y1)
    side_ = [dict(x=.42 + i * 1.32, z=1.12, w=1.02, h=.74, cell=c, lit=True, frame="#F6F1E4", mid=False) for i, c in enumerate(("warm", "plant", "lace", "warm"))]
    T.face(a, sd["R"], Z0, Z1, CREAM, side_, mat="white", dirt=False, eave=False, step=2.0)
    T.face(a, sd["L"], Z0, Z1, CREAM, [dict(q, cell=c) for q, c in zip(side_, ("lace", "warm", "sky", "warm"))], mat="white", dirt=False, eave=False, step=2.0)
    T.face(a, sd["F"], Z0, Z1, CREAM, [dict(kind="door", x=.30, z=.50, w=.86, h=1.62, col="#A9774A", glass="warm", frame="#F6F1E4"), dict(x=1.46, z=1.12, w=.86, h=.74, cell="warm", lit=True, frame="#F6F1E4")], mat="white", dirt=False, eave=False, step=2.0)
    T.face(a, sd["B"], Z0, Z1, CREAM, [dict(x=.83, z=1.12, w=1.02, h=.74, cell="warm", lit=True, frame="#F6F1E4")], mat="white", dirt=False, eave=False, step=2.0)
    for q in "RLFB":                                                                          # 墙脚一道绿
        t, yaw, L = sd[q]
        with a.at(t, yaw):
            for u, v in ([(0, .22), (1.24, L)] if q == "F" else [(0, L)]):
                a.put(box(u - (.02 if u == 0 else 0), v + (.02 if v == L else 0), -.022, 0, Z0, Z0 + .34, "kb", .4), "white", GRN, 0)
    t = np.linspace(-1, 1, 11)
    zr = lambda q: Z1 + RISE * (1 - q * q)
    for yy, sg in ((Y0, -1), (Y1, 1)):                                                         # 山墙的弓形
        V = [(q * W, yy, zr(q)) for q in t]
        a.put(facing(K.Piece(V, [tuple(range(11))]).box_uv(), (0, sg, 0)), "white", CREAM, 0, occ=.3)
    WR, y0, y1 = W + .16, Y0 - .30, Y1 + .22
    zt = lambda q: Z1 - .05 + (RISE + .10) * (1 - q * q)
    a.put(facing(K.sheet(lambda s, v: np.stack([(2 * s - 1) * WR, y0 + (y1 - y0) * v, zt(2 * s - 1) + .05], 1), 10, 4, 3.2, 6.4), (0, 0, 1)), "white", GRN, 0, smooth=True, occ=.3)
    a.put(facing(K.sheet(lambda s, v: np.stack([(2 * s - 1) * WR, y0 + (y1 - y0) * v, zt(2 * s - 1)], 1), 10, 1, 3.2, 6.4), (0, 0, -1)), "white", "#DAD5C4", 0, smooth=True)
    for yy in (y0, -1.4, .2, 1.8, y1):                                                          # 压板的弓条
        R_ = [np.array([(q * (WR + .01), yy + e, zt(q) + g) for e, g in ((-.035, -.02), (.035, -.02), (.035, .085), (-.035, .085))]) for q in t]
        a.put(PG.loft(R_, wear=.5, rng=a.rng), "white", "#4F7C75", 0)
    for s in SIDES:
        bar(a, (s * WR, y0, zt(1) + .02), (s * WR, y1, zt(1) + .02), .05, .10, "white", "#4F7C75")
    cx, cy = .66, 1.05                                                                          # 炉子的小烟囱
    a.put(K.lathe([(.14, 2.38), (.14, 2.50), (.075, 2.54), (.075, 3.20), (.002, 3.20)], 9).move(cx, cy, 0), "white", "#6F7476", 0, smooth=True)
    a.put(K.lathe([(.002, 3.25), (.16, 3.25), (.16, 3.28), (.002, 3.40)], 9).move(cx, cy, 0), "white", "#5C6063", 0)
    for t_ in range(3):
        bar(a, (cx + .07 * cos(t_ * TAU / 3), cy + .07 * sin(t_ * TAU / 3), 3.18), (cx + .07 * cos(t_ * TAU / 3), cy + .07 * sin(t_ * TAU / 3), 3.27), .015, None, "white", "#5C6063", up=(0, 1, 0), caps=False)
    board(a, "b_fish", (0, Y0 - .04, 2.355), .76, .24, back="#F6F1E4", mat="white")
    for x in SIDES:
        for yy in (-3.6, 3.95):
            a.put(K.lathe([(.06, 0), (.055, .22), (.09, .25), (.09, .30), (.002, .32)], 8).move(x * 1.40, yy, .54), "white", "#45484A", 0, smooth=True)
        for yy in (-2.2, .3, 2.7):
            tyre(a, x * 1.70, yy, .26, .21)
    a.put(K.lathe([(.13, 0), (.16, .26), (.145, .26), (.12, .05), (.002, .05)], 9).move(-1.12, -3.45, .55), "white", "#D9694A", 0, smooth=True)          # 小桶、短竿
    for i in range(3):
        rod(a, [(-1.24 + .05 * i, -3.0, .56), (-1.12 + .10 * i, -2.80, 2.0)], .010, "wood", "#C99B5E", 4)
    outboard(a, 4.52, .56, 1.0, "#4F5558", "#E3DDCD")
    L = [(-.60, Y0 - .20, 2.12), (0, Y1 + .12, 2.20)]
    for p in L:
        bulb(a, p, .07)
    return dict(lamp=L)


# ============================================================================ 快艇
def MotorBoat(a):
    BLUE, W_ = "#2F6E9E", "#FAF6EB"
    kn = [-3.0, -2.4, -1.4, 0, 1.6, 2.8]
    h = Hull(np.r_[-3.0, -2.9, -2.7, -2.35, -1.9, -1.4, -.8, 0, .8, 1.7, 2.8], kn, [.04, .52, .92, 1.08, 1.10, 1.04], [.40, -.10, -.32, -.40, -.38, -.32], [1.00, .95, .87, .79, .75, .75], [1.5, 1.25, .95, .72, .62, .60], rake=(.50, .10, -.9))
    h.band(a, -9, .03, 4, "white", "#C9D4D6", shade=(.85, 1))
    h.band(a, .03, .13, 1, "white", BLUE)
    h.band(a, .13, h.zs - .30, 2, "white", W_)
    h.band(a, h.zs - .30, h.zs - .13, 1, "white", BLUE)
    h.band(a, h.zs - .13, h.zs, 1, "white", W_)
    h.end(a, -9, .13, 3, "white", "#C9D4D6")
    h.end(a, .13, 9, 2, "white", W_, inside=.10)
    h.rib(a, h.zs - .02, .06, .06, "white", "#DDE2E0", off=.01)
    h.end(a, -9, 9, 3, "white", W_, stern=False)
    f, c, b = h.cut(-2.98, -.72), h.cut(-.72, 2.80), h.cut(2.12, 2.80)
    f.deck(a, f.zs, "white", W_, 8, inset=0, crown=.10)
    for lo, hi in ((-2.2, -1.5), (-1.42, -.80)):                                               # 前甲板软垫
        for x in SIDES:
            z = h.at((lo + hi) / 2)[1] + .075
            a.put(cbox(a.rng, min(x * .02, x * .40), max(x * .02, x * .40), lo, hi, z - .05, z + .07, .03), "white", "#4C86AE", 0)
    c.side(a, c.zs, .19, "white", W_)
    q = c.cut(-.72, 2.12)
    q.band(a, .20, q.zs, 1, "white", "#E9E4D6", off=-.19, inner=True)
    q.deck(a, .21, "wood", OAKL, 8, inset=.10)
    b.deck(a, b.zs - .02, "white", W_, 2, inset=.02)                                             # 艉部平台与软垫
    y0 = q.at(2.12)
    a.put(facing(quad((-.95, 2.12, .2), (.95, 2.12, .2), (.95, 2.12, y0[1]), (-.95, 2.12, y0[1])).box_uv(), (0, -1, 0)), "white", "#E9E4D6", 0)
    a.put(cbox(a.rng, -.78, .78, 2.16, 2.62, .74, .86, .04), "white", "#4C86AE", 0)
    e, w = np.linspace(-1, 1, 9), h.at(-.72)
    G = np.array([np.stack([e * (w[0] - .16), 0 * e - .72, 0 * e + .20], 1), np.stack([e * w[0], 0 * e - .72, w[1] + .10 * w[0] * (1 - e * e)], 1)])      # 前甲板底下的立墙，上沿跟着拱
    a.put(facing(grid(G, np.stack([G[..., 0], G[..., 2]], 2)), (0, 1, 0)), "white", "#E9E4D6", 0)
    a.put(cbox(a.rng, -.80, .80, -.74, -.42, .62, .92, .05), "white", W_, 0)                       # 仪表台、方向盘
    a.put(cbox(a.rng, -.70, -.20, -.47, -.40, .70, .88, .02), "white", "#4B4D4E", 0)
    rod(a, [(-.45, -.42, .78), (-.45, -.27, .82)], .022, "white", "#8A8F90", 5)
    with a.at((-.45, -.25, .83)):
        a.put(donut(.155, .017, 12, 5).turn(-.25, 0, 0), "white", "#3B3836", 0, smooth=True)
        for t in (0, TAU / 3, -TAU / 3):
            bar(a, (0, 0, 0), (.15 * sin(t), -.036 * cos(t), .15 * cos(t)), .02, None, "white", "#8A8F90", caps=False)
    zb, zt = .92, 1.34                                                                            # 三折风挡
    B = [(-.93, -.18, zb), (-.62, -.92, zb + .02), (.62, -.92, zb + .02), (.93, -.18, zb)]
    U = [(-.88, -.10, zt - .08), (-.56, -.62, zt), (.56, -.62, zt), (.88, -.10, zt - .08)]
    for i in range(3):
        a.put(facing(quad(B[i], B[i + 1], U[i + 1], U[i], T.glass_uv("car")), ((-1, -.3, 0), (0, -1, .5), (1, -.3, 0))[i]), "pane", "#D6E6EA", 0)
        bar(a, U[i], U[i + 1], .030, None, "white", "#C9CFCE")
        bar(a, B[i], B[i + 1], .035, None, "white", "#C9CFCE")
    for p, q_ in zip(B, U):
        bar(a, p, q_, .030, None, "white", "#C9CFCE", up=(0, 1, 0))
    for yy in (.22, 1.32):
        for x in SIDES:
            seat(a, x * .44, yy, .21)
    for x in SIDES:                                                                               # 船头扶手、羊角
        P = [(x * max(h.at(q_)[0] - .06, .02), q_ + h.lean(q_, h.at(q_)[1]), h.at(q_)[1] + .20) for q_ in (-2.92, -2.5, -2.0, -1.4)]
        rod(a, P + [(x * (h.at(-1.15)[0] - .06), -1.15, h.at(-1.15)[1])], .016, "white", "#D5DAD8", 5)
        for p in P[:3]:
            rod(a, [p, (p[0], p[1], p[2] - .22)], .012, "white", "#D5DAD8", 4)
        a.put(box(x * .97 - .025, x * .97 + .025, 2.30, 2.50, .78, .83), "white", "#C9CFCE", 0)
    outboard(a, 2.86, .74, .95)
    rod(a, [(.80, 2.66, .74), (.80, 2.66, 1.55)], .014, "white", "#D5DAD8", 5)
    L = [(0, -2.98, h.at(-2.72)[1] + .10), (.80, 2.66, 1.60)]
    bulb(a, L[0], .05)
    bulb(a, L[1], .055)
    flag(a, lambda s, t: np.stack([.80 + .02 * np.sin(s * 5), 2.68 + .34 * s, 1.18 + .24 * t], 1), "b_wave", 4, 1, lambda s, t: .07 * s)
    return dict(ride=[(.44, .20, .61)], lamp=L)


# ============================================================================ 沿海小渔船
def FishBoat(a):
    BLUE, W_ = "#2F6C97", "#FAF6EB"
    kn = [-6.2, -5.4, -4.0, -2.0, 1.0, 4.0, 5.7]
    h = Hull(np.r_[-6.2, -6.05, -5.7, -5.2, -4.5, -3.6, -2.4, -1.0, .6, 2.4, 4.0, 5.0, 5.7], kn, [.05, .50, 1.05, 1.42, 1.50, 1.42, 1.28], [1.20, -.05, -.50, -.64, -.68, -.58, -.42], [2.60, 2.18, 1.62, 1.18, .98, 1.00, 1.08], [1.6, 1.4, 1.1, .75, .56, .5, .5], rake=(.26, .35, -2.6))
    h.band(a, -9, -.04, 4, "white", "#9A4A3C", shade=(.82, 1))
    h.band(a, -.04, .22, 1, "white", BLUE)
    h.band(a, .22, h.zs - .26, 2, "white", W_)
    h.band(a, h.zs - .26, h.zs - .16, 1, "white", BLUE)
    h.band(a, h.zs - .16, h.zs, 1, "white", W_)
    for lo, hi, c in ((-9, -.04, "#9A4A3C"), (-.04, .22, BLUE), (.22, 9, W_)):
        h.end(a, lo, hi, 3, "white", c, inside=.10 if hi > 1 else 0.0)
    h.rib(a, h.zs, .15, .07, "white", "#8FB3C4", off=-.03, dz=.02)
    st = [(-5.0, -.30), (-5.62, -.02), (-6.02, .55)] + [(-6.2 + h.lean(-6.2, z), z) for z in (1.25, 1.9, 2.6, 3.02)]                                                      # 尖而上翘的船头
    post(a, st, [.10, .12, .13, .13, .13, .12, .10], [.16, .18, .20, .20, .20, .20, .16], "white", W_)
    post(a, [st[-1], (st[-1][0] - .05, st[-1][1] + .20)], .125, .19, "white", BLUE)
    post(a, [(-5.45, -.10), (-4.9, -.36), (-4.0, -.56), (-2, -.74), (2, -.80), (4.8, -.66)], .13, .22, "white", "#7E3C31")
    post(a, [(5.45, .30), (5.45, -.80)], .06, [.30, .52], "white", "#7E3C31")
    screw(a, 5.05, -.48, .26, 3)
    DK, BUL = .48, h.cut(-6.15, 5.7)
    BUL.deck(a, np.maximum(DK, np.interp(BUL.y, [-5.6, -4.0, -3.4], [1.45, 1.12, DK])), "white", ["#B9C4B8", "#B2BDB2"], 6, inset=.05)
    BUL.band(a, np.maximum(DK - .02, np.interp(BUL.y, [-5.6, -4.0, -3.4], [1.43, 1.10, DK - .02])), BUL.zs, 1, "white", "#E6E3D6", off=-.09, inner=True)
    # 驾驶室：靠后
    X0, Y0, Y1, Z1 = .86, 1.35, 3.25, 2.52
    sd = T.sides(-X0, X0, Y0, Y1)
    wn = lambda x, w, c="sky": dict(x=x, z=1.52, w=w, h=.62, cell=c, lit=True, frame="#5C6B72", panes=1, lite=True)
    T.face(a, sd["F"], DK, Z1, W_, [wn(.10, .46), wn(.63, .46), wn(1.16, .46)], mat="white", dirt=False, eave=False, step=2)
    T.face(a, sd["R"], DK, Z1, W_, [wn(.18, .62), wn(1.02, .62, "warm")], mat="white", dirt=False, eave=False, step=2)
    T.face(a, sd["L"], DK, Z1, W_, [wn(.26, .62, "warm"), wn(1.10, .62)], mat="white", dirt=False, eave=False, step=2)
    T.face(a, sd["B"], DK, Z1, W_, [dict(kind="door", x=.52, z=DK, w=.68, h=1.70, col="#5F8CA3", glass="sky", frame="#8FB3C4")], mat="white", dirt=False, eave=False, step=2)
    a.put(cbox(a.rng, -X0 - .14, X0 + .14, Y0 - .30, Y1 + .16, Z1 - .02, Z1 + .09, .03), "white", BLUE, 0)
    a.put(box(-X0 - .015, X0 + .015, Y0 - .015, Y1 + .015, 1.24, 1.34, "bt", .3), "white", BLUE, 0)
    # 桅杆、信号灯、雷达、旗
    MY = 2.45
    rod(a, [(0, MY, Z1), (0, MY, 5.55)], [.065, .04], "white", "#E9E4D6", 7, True)
    rod(a, [(-.62, MY, 4.45), (.62, MY, 4.45)], .024, "white", "#E9E4D6", 5, True)
    rod(a, [(0, MY, 4.9), (0, 5.45, 1.15)], .010, "white", "#6B6158", 3)
    a.put(K.lathe([(.002, 0), (.22, .01), (.25, .07), (.22, .14), (.002, .16)], 10).move(0, MY - .28, 3.42), "white", W_, 0, smooth=True)
    bar(a, (0, MY, 3.40), (0, MY - .36, 3.40), .05, None, "white", "#E9E4D6")
    L = [(0, MY, 5.62), (-.56, MY, 4.56), (.56, MY, 4.56)]
    bulb(a, L[0], .075)
    bulb(a, L[1], .07, "#FFF6DC")
    bulb(a, L[2], .07, "#FFF6DC")
    COL = ["#D2452F", "#F2C552", "#3F86B4", "#F6F1E4", "#6E9A56"]
    bunting(a, (0, MY - .04, 5.35), (0, st[-1][0] - .02, 3.16), 17, .42, COL)
    rod(a, [(-1.0, 5.45, 1.05), (-1.0, 5.52, 3.75)], .022, "wood", "#D8B77E", 5, True)
    flag(a, lambda s, t: np.stack([-1.0 - .05 * np.sin(s * 4 + t), 5.54 + 1.25 * (1 - s), 2.70 + .95 * t - .05 * (1 - s)], 1), "b_tairyo", 6, 4, lambda s, t: .13 * (1 - s))      # 大渔旗：左舷看是正字
    for s in SIDES:
        with a.at((s * (h.at(-3.9)[0] - .02), -3.9, 1.24), s * (pi / 2 - .22)):
            a.put(quad((-.62, -.055, -.16), (.62, -.055, -.16), (.62, -.115, .16), (-.62, -.115, .16), T.sign_uv("b_maru")), "flag", "#FFFFFF", 0)
    # 甲板：绞网机、网堆、浮球、鱼箱
    with a.at((0, -2.75, DK)):
        for x in SIDES:
            a.put(cbox(a.rng, x * .52 - .06, x * .52 + .06, -.24, .24, 0, .74, .02), "white", "#5F8CA3", 0)
        a.put(K.lathe([(.34, -.46), (.34, -.41), (.13, -.38), (.10, 0), (.13, .38), (.34, .41), (.34, .46), (.002, .46)], 12).turn(0, pi / 2, 0).move(0, 0, .60), "white", "#E0A43C", 0, smooth=True)
        a.put(K.lathe([(.002, -.46), (.34, -.46)], 12).turn(0, pi / 2, 0).move(0, 0, .60), "white", "#E0A43C", 0)
        a.put(cbox(a.rng, .60, .86, -.17, .17, .12, .56, .03), "white", "#4F6E7C", 0)
    def heap(c, r, hh, cell, sd_):
        rg = np.random.default_rng(sd_)
        n, m = 14, 5
        th, q = np.arange(n + 1) * TAU / n, np.linspace(0, 1, m + 1)
        rr = 1 + .13 * rg.normal(0, 1, (m + 1, n))
        rr = np.c_[rr, rr[:, :1]]
        G = np.stack([c[0] + r[0] * np.cos(q * pi / 2)[:, None] ** .7 * np.cos(th) * rr, c[1] + r[1] * np.cos(q * pi / 2)[:, None] ** .7 * np.sin(th) * rr, c[2] + hh * np.sin(q * pi / 2)[:, None] * (rr * .5 + .5)], 2)
        (x0, y0), _, (x1, y1), _ = T.sign_uv(cell)
        uv = np.stack(np.broadcast_arrays(x0 + (x1 - x0) * (.5 + .48 * (G[..., 0] - c[0]) / (r[0] * 1.5)), y0 + (y1 - y0) * (.5 + .48 * (G[..., 1] - c[1]) / (r[1] * 1.5))), 2)
        a.put(facing(grid(G, uv), (0, 0, 1)), "flag", "#FFFFFF", 0, smooth=True, occ=1.6)
    heap((-.35, -.95, DK), (.72, .85), .62, "b_net", 3)
    heap((.62, .20, DK), (.55, .62), .46, "b_net2", 5)
    ball = lambda x, yy, z, r, c: a.put(K.lathe([(r * max(cos(t), .02), r * sin(t)) for t in np.linspace(-pi / 2, pi / 2, 6)], 8).move(x, yy, z), "white", c, .02, smooth=True)
    for i, (x, yy, z) in enumerate(((.30, -1.45, .60), (.52, -1.20, .60), (.42, -1.68, .59), (-.70, -.10, .60), (-.92, -.32, .60), (-.40, -.95, 1.17), (-.62, -.62, 1.02), (.62, .20, 1.02), (.92, -.35, .60))):
        ball(x, yy, z, .13, ("#E8763A", "#F2C552", "#F6F1E4")[i % 3])
    for i, (x, yy, z) in enumerate(((-.70, 3.85, 0), (-.70, 3.85, .27), (-.70, 4.45, 0), (.15, 4.45, 0))):
        T.crate(a, x, yy, DK + z, .72, .50, .24, col=("#5F9FC0", "#E9E2CF")[i % 2])
    for s in SIDES:
        ring(a, (s * (X0 + .06), 2.30, 1.0), .24, .05, s * pi / 2)
        for yy in (-1.6, .4, 2.6):
            tyre(a, s * (h.at(yy, .55)[0] + .02), yy, .52, .20)
    return dict(lamp=L)


# ============================================================================ 单桅帆船
def Sloop(a):
    NAVY, CRM = "#2E4C72", "#F7F0DF"
    kn = [-4.5, -3.8, -2.4, -.6, 1.2, 3.2, 4.4]
    h = Hull(np.r_[-4.5, -4.35, -4.0, -3.4, -2.6, -1.6, -.4, .9, 2.2, 3.4, 4.4], kn, [.04, .42, .98, 1.36, 1.40, 1.16, .86], [.62, .10, -.24, -.44, -.44, -.12, .16], [1.20, 1.11, 1.00, .91, .88, .93, .99], [1.3, 1.05, .82, .72, .70, .74, .80], rake=(.42, .15, -2.2))
    h.band(a, -9, .02, 4, "white", "#A24C3E", shade=(.85, 1))
    h.band(a, .02, .12, 1, "white", CRM)
    h.band(a, .12, h.zs - .16, 3, "white", NAVY)
    h.band(a, h.zs - .16, h.zs - .10, 1, "white", "#E2B95C")
    h.band(a, h.zs - .10, h.zs, 1, "white", NAVY)
    h.end(a, -9, h.zs[-1], 4, "white", NAVY)
    h.rib(a, h.zs, .07, .07, "wood", "#A9774A", off=-.02, dz=.015)
    h.end(a, -9, 9, 3, "white", NAVY, stern=False)
    f, c, b = h.cut(-4.46, 1.25), h.cut(1.25, 3.55), h.cut(3.55, 4.40)
    f.deck(a, f.zs, "white", CRM, 8, inset=.02, crown=.05)
    b.deck(a, b.zs, "white", CRM, 4, inset=.02, crown=.03)
    c.side(a, c.zs, .34, "white", CRM)
    # 驾驶舱：两条长座、舱底、舵
    zc = .42
    x1 = c.half(c.zs) - .34
    for s in SIDES:
        G = np.array([np.stack([s * x1, c.y, c.zs], 1), np.stack([s * x1, c.y, 0 * c.y + zc], 1)])
        a.put(facing(grid(G, np.stack([G[..., 1], G[..., 2]], 2)), (-s, 0, 0)), "white", CRM, 0)
        lo, hi = 1.27, 3.53
        a.put(facing(quad((s * .40, lo, .70), (s * 1.02, lo, .70), (s * .86, hi, .70), (s * .40, hi, .70)).box_uv(a.rng), (0, 0, 1)), "wood", "#B98A5C", 0, occ=.4)
        a.put(facing(quad((s * .40, lo, zc), (s * .40, hi, zc), (s * .40, hi, .70), (s * .40, lo, .70)).box_uv(), (-s, 0, 0)), "white", CRM, 0)
    a.put(facing(quad((-.41, 1.25, zc), (.41, 1.25, zc), (.41, 3.55, zc), (-.41, 3.55, zc)).box_uv(a.rng), (0, 0, 1)), "wood", "#A9774A", 0, occ=.4)
    for yy, sg, cr in ((1.25, 1, .05), (3.55, -1, .03)):                                       # 前后两道立墙，上沿跟着甲板的拱
        q = h.at(yy)
        x = np.linspace(-1, 1, 9) * q[0]
        G = np.array([np.stack([x * (h.at(yy, zc)[0] - .03) / q[0], 0 * x + yy, 0 * x + zc], 1), np.stack([x * .985, 0 * x + yy, q[1] + cr * q[0] * (1 - (x / q[0]) ** 2)], 1)])
        a.put(facing(grid(G, np.stack([G[..., 0], G[..., 2]], 2)), (0, sg, 0)), "white", CRM, 0)
    bar(a, (0, 4.05, 1.10), (0, 2.75, 1.22), .05, .045, "wood", "#A9774A", wear=.6)                       # 舵柄
    # 舱顶
    SEC = A3((-2.55, .42, .98, 1.08), (-2.25, .56, .95, 1.27), (-1.2, .78, .90, 1.40), (.2, .88, .86, 1.44), (1.25, .86, .84, 1.42)).reshape(5, 4)
    a.put(PG.loft([np.array([(-w, yy, z0), (w, yy, z0), (w * .90, yy, z1 - .04), (w * .72, yy, z1), (-w * .72, yy, z1), (-w * .90, yy, z1 - .04)]) for yy, w, z0, z1 in SEC], rng=a.rng), "white", CRM, 0, occ=.5)
    sec = lambda q: [float(np.interp(q, SEC[:, 0], SEC[:, k])) for k in (1, 2, 3)]
    a.put(cbox(a.rng, -.36, .36, .35, 1.30, 1.42, 1.50, .02), "wood", "#A9774A", 0)
    a.put(quad((.34, 1.265, .80), (-.34, 1.265, .80), (-.34, 1.265, 1.40), (.34, 1.265, 1.40), T.glass_uv("warm", 0, .5)), "glass", "#FFFFFF", 0)
    for s in SIDES:                                                                                  # 舷窗
        for yy, w in ((-1.95, .55), (-1.05, .50), (-.40, .50), (.42, .58)):
            P = []
            for q, t_ in ((yy, .22), (yy + w, .22), (yy + w, .82), (yy, .82)):
                w_, z0, z1 = sec(q)
                P.append((s * (w_ * (1 - .10 * t_) + .016), q, z0 + (z1 - .04 - z0) * t_))
            a.put(facing(quad(*P, T.glass_uv("warm", .05, .45)), (s, 0, 0)), "glass", "#FFFFFF", 0)
        P = [(s * sec(q)[0] * .66, q, sec(q)[2] + d) for q, d in ((-1.75, -.01), (-1.65, .06), (-.8, .06), (.1, .06), (.95, .06), (1.05, -.01))]
        rod(a, P, .018, "wood", "#A9774A", 4)
    # 桅杆、支索、栏索
    MY, MT = -.85, 11.9
    rod(a, [(0, MY, 1.30), (0, MY, 7.0), (0, MY, MT)], [.075, .070, .05], "white", "#EFEBE0", 8, True)
    for z, w in ((5.0, .72), (8.6, .52)):
        rod(a, [(-w, MY + .08, z), (0, MY, z), (w, MY + .08, z)], .022, "white", "#D5D2C6", 5, True)
    for s in SIDES:
        rod(a, [(s * (h.at(-.7)[0] - .07), -.70, h.at(-.7)[1]), (s * .72, MY + .08, 5.0), (s * .52, MY + .08, 8.6), (0, MY, MT - .5)], .011, "white", "#8E9496", 3)
        rod(a, [(s * (h.at(-.4)[0] - .07), -.42, h.at(-.4)[1]), (0, MY, 5.0)], .010, "white", "#8E9496", 3)
        P = [(s * max(h.at(q)[0] - .06, .03), q + h.lean(q, h.at(q)[1]), h.at(q)[1] + .52) for q in (-4.35, -3.2, -1.8, -.2, 1.4, 2.9, 4.3)]
        for dz in (0, -.26):
            rod(a, [(x, yy, z + dz) for x, yy, z in P], .009, "white", "#B9BEBC", 3)
        for x, yy, z in P:
            rod(a, [(x, yy, z), (x, yy, z - .54)], .014, "white", "#D5DAD8", 4, True)
    rod(a, [(0, 4.36, .98), (0, MY, MT - .1)], .011, "white", "#8E9496", 3)
    J0, J1 = A3(0, -4.80, 1.26), A3(0, MY - .06, 10.7)
    rod(a, [J0, J1], .012, "white", "#8E9496", 3)
    # 龙骨、舵
    foil = lambda c_, yy, z, t_: np.array([(t_ * u, yy + c_ * v, z) for u, v in ((0, -.5), (.5, -.2), (.42, .12), (0, .5), (-.42, .12), (-.5, -.2))])
    a.put(PG.loft([foil(1.75, .10, -.36, .20), foil(1.45, .22, -.95, .17), foil(1.20, .34, -1.55, .15)], rng=a.rng), "white", "#A24C3E", 0, smooth=True)
    a.put(K.lathe([(.004, -.95), (.15, -.70), (.21, -.20), (.18, .40), (.004, 1.0)], 9).turn(-pi / 2, 0, 0).size(1.1, 1, .8).move(0, .42, -1.62), "white", "#8E4336", 0, smooth=True)
    a.put(PG.loft([foil(.50, 4.0, .30, .08), foil(.46, 4.05, -.35, .07), foil(.36, 4.10, -1.05, .05)], rng=a.rng), "white", "#A24C3E", 0, smooth=True)
    a.put(box(-.035, .035, 3.95, 4.47, .25, 1.12), "white", NAVY, 0)
    L = [(0, MY, MT + .08), (0, 1.05, 1.575)]
    bulb(a, L[0], .06)
    bulb(a, L[1], .05)

    CLOTH, SEA = "#FBF5E6", "#4E86AC"

    def mainsail(q):
        """原点在桅杆上、帆桁高度；局部 +y 往船尾。"""
        q.put(K.lathe([(.05, -.06), (.095, -.05), (.095, .05), (.05, .06)], 8), "white", "#C9CFCE", 0)
        rod(q, [(0, .06, 0), (0, 3.95, .06)], [.055, .045], "white", "#EFEBE0", 7, True)
        P_, E = 9.35, 3.80
        chord = lambda t: E * (1 - t) ** .86 * (1 + .10 * np.sin(pi * t)) + .10

        def fn(s, t):
            c_ = chord(t)
            return np.stack([.115 * c_ * np.sin(pi * s ** .72) * (.35 + .65 * np.minimum(1, t * 5 + .1)) + .10 * t * s, .085 + s * c_, .14 + P_ * t + .06 * s * (1 - t)], 1)
        cut = [0, .10, .16, .34, .52, .70, .86, 1.0]                                              # 一道道拼幅，靠下一条蓝
        for i in range(7):
            t0, t1 = cut[i], cut[i + 1]
            p = K.sheet(lambda s, t: fn(s, t0 + (t1 - t0) * t), 7, 2, E, P_ * (t1 - t0))
            ss, tt = p.V[:, 1] / E, p.V[:, 2] / P_
            p.uv = p.uv * .45                                                                    # 帆大，布纹放粗些
            q.put(p, "cloth", SEA if i == 1 else CLOTH, 0, k=np.where(np.arange(len(p.V)) < 8, .93, 1.0), sway=.055 * np.clip(ss, 0, 1) * np.sin(pi * np.clip(tt * .92 + .06, 0, 1)), smooth=True)
        for t_ in (.24, .43, .61, .78):                                                             # 帆骨
            s = np.linspace(.45, 1.0, 5)
            V = fn(s, 0 * s + t_)
            for e in SIDES:
                G = np.array([V + A3(e * .008, 0, -.03), V + A3(e * .008, 0, .03)])
                q.put(facing(grid(G, np.stack([G[..., 1], G[..., 2]], 2)), (e, 0, 0)), "cloth", "#D9CDB2", 0, sway=np.tile(.055 * s * sin(pi * min(t_ * .92 + .06, 1)), 2))
        rod(q, [(0, 2.9, .02), (0, 2.75, -.55)], .012, "white", "#E9E2CF", 3)

    R_ = np.stack([A3(1, 0, 0), np.cross(unit(J1 - J0), A3(1, 0, 0)), unit(J1 - J0)], 1)

    def jib(q):
        """局部 Z 沿前支索向上，+y 朝船尾。"""
        H, tack, clew = np.linalg.norm(J1 - J0) - .55, A3(0, 0, .22), R_.T @ (A3(.30, -1.02, 1.62) - J0)
        head = A3(0, 0, H)

        def fn(s, t):
            l0 = tack + (head - tack) * t[:, None]
            l1 = clew + (head - clew) * t[:, None]
            c_ = np.linalg.norm(l1 - l0, axis=1)
            v = l0 + (l1 - l0) * s[:, None]
            v[:, 0] += .12 * c_ * np.sin(pi * s ** .75)
            v[:, 1] -= .05 * c_ * s * np.sin(pi * t)
            return v
        for i, (t0, t1) in enumerate(((0, .12), (.12, .19), (.19, .44), (.44, .70), (.70, .985))):
            p = K.sheet(lambda s, t: fn(s, t0 + (t1 - t0) * t), 6, 2, 3.0, H * (t1 - t0))
            p.uv = p.uv * .45
            q.put(p, "cloth", SEA if i == 1 else CLOTH, 0, k=np.where(np.arange(len(p.V)) < 7, .93, 1.0), sway=.05 * np.tile(np.linspace(0, 1, 7), 3) * .9, smooth=True)
        for e in SIDES:
            rod(q, [clew, R_.T @ (A3(e * .78, .55, .95) - J0)], .010, "white", "#E9E2CF", 3)
    return dict(lamp=L, parts=[("Main", mainsail, A3(0, MY, 2.02), np.eye(3)), ("Jib", jib, J0, R_)])


# ============================================================================ 近海小渡轮
def Ferry(a):
    W_, BLUE = "#FAF6EB", "#2F6C97"
    kn = [-22.5, -20.5, -16, -9, 0, 12, 19, 22.2]
    h = Hull(np.r_[-22.5, -22.0, -20.8, -18.6, -15.5, -11, -4, 5, 13, 18.5, 22.2], kn, [.12, 1.75, 3.95, 4.92, 5.0, 5.0, 4.80, 4.40], [3.2, -.9, -2.0, -2.2, -2.2, -2.1, -1.2, .1], [5.3, 4.9, 4.25, 3.65, 3.45, 3.45, 3.55, 3.65], [1.4, 1.15, .8, .5, .42, .42, .48, .5], rake=(.42, .2, -14.0))
    h.band(a, -9, -.15, 4, "white", "#9A4A3C", shade=(.82, 1))
    h.band(a, -.15, .25, 1, "white", "#2C3F52")
    h.band(a, .25, 1.55, 2, "white", W_)
    h.band(a, 1.55, 2.45, 1, "white", BLUE)
    h.band(a, 2.45, h.zs, 1, "white", W_)
    for lo, hi, c in ((-9, -.15, "#9A4A3C"), (-.15, 1.55, W_), (1.55, 2.45, BLUE), (2.45, 9, W_)):
        h.end(a, lo, hi, 2, "white", c, inside=.12 if hi > 5 else 0.0)
    h.rib(a, h.zs, .22, .16, "white", "#D9D6CB", off=-.05)
    b = h.cut(-21.8, 22.2)
    b.deck(a, b.zs - 1.05, "white", "#7FA08C", 2, inset=.05)
    b.band(a, b.zs - 1.07, b.zs, 1, "white", "#E6E3D6", off=-.10, inner=True)
    for x in SIDES:
        screw(a, 20.2, -1.25, .72, 4, x * 1.7, shaft=2.4)
        with a.at((x * 1.7, 0, 0)):
            post(a, [(21.3, .2), (21.3, -1.95)], .14, [.9, 1.3], "white", "#7E3C31")

    def tier(w, y0, y1, z0, z1, wins, cell, wz, wh, front=3.0):
        """一层舱：圆头平面、一排窗、顶上挑出的甲板。"""
        P = plan(w, y0, y1, 4, front, .8)
        hoop(a, P, z0, z1, "white", W_, wear=.1)
        for s in SIDES:
            ys = np.linspace(y0 + front + .5, y1 - 1.2, wins + 1)
            for i in range(wins):
                u, v = ys[i] + .16, ys[i + 1] - .16
                p0, p1 = ((w, u), (w, v)) if s > 0 else ((-w, v), (-w, u))
                panel(a, p0, p1, z0 + wz, z0 + wz + wh, "glass", "#FFFFFF", .03, T.glass_uv(cell[i % len(cell)]))
        m = len(P) // 2
        for i in range(m - 3, m + 3):
            q0, q1 = P[i], P[i + 1]
            panel(a, q0 + (q1 - q0) * .07, q1 - (q1 - q0) * .07, z0 + wz, z0 + wz + wh, "glass", "#FFFFFF", .03, T.glass_uv("sky"))
        return P

    def slab(w, y0, y1, z, front, d=.18, col="#7FA08C"):
        P = plan(w, y0, y1, 4, front, .8)
        hoop(a, P, z - d, z, "white", W_, wear=.4)
        lid(a, P, z, "white", col)
        lid(a, P, z - d, "white", "#D5D5CB", up=False)
        return P

    def fence(P, z, i0=0, i1=None, hh=1.05, step=3.0):
        q = [(*(p * A3(.985, 1)), z) for p in P[i0:i1]]
        railing(a, q, hh, "#F6F1E4", "white", step=step, pw=.06, top=(.08, .06), mids=(.34, .67), mw=.035)
    tier(4.50, -14.6, 16.5, 2.45, 5.20, 14, ("lace", "sky", "drape", "sky", "warm"), 1.20, 1.05, 3.8)
    P = slab(4.95, -15.2, 19.0, 5.30, 3.2)
    fence(P, 5.30)
    tier(3.75, -12.6, 11.0, 5.30, 7.85, 11, ("sky", "lace", "sky", "drape"), .95, 1.05)
    P = slab(4.45, -13.3, 13.0, 7.95, 3.0)
    fence(P, 7.95)
    tier(2.75, -11.9, -6.2, 7.95, 10.25, 3, ("sky",), 1.0, .85, 1.6)                                   # 驾驶台
    a.put(box(-4.3, 4.3, -10.4, -8.2, 9.95, 10.12), "white", W_, 0)
    slab(3.05, -12.5, -5.8, 10.40, 1.7, .16, "#C9D0C8")
    rod(a, [(0, -8.4, 10.4), (0, -8.2, 15.0)], [.17, .09], "white", W_, 7, True)                        # 桅、雷达
    bar(a, (-1.3, -8.3, 13.2), (1.3, -8.3, 13.2), .10, None, "white", W_)
    bar(a, (-1.0, -8.9, 12.0), (1.0, -8.9, 12.0), .16, .22, "white", "#4B4D4E")
    bar(a, (0, -8.3, 11.85), (0, -9.0, 11.85), .12, None, "white", W_)
    a.put(K.lathe([(1.25, 7.95), (1.18, 9.6)], 14).size(1, 1.55, 1).move(0, 5.6, 0), "white", W_, 0, smooth=True)       # 烟囱
    a.put(K.lathe([(1.18, 9.6), (1.13, 10.5)], 14).size(1, 1.55, 1).move(0, 5.68, 0), "white", BLUE, 0, smooth=True)
    a.put(K.lathe([(1.13, 10.5), (1.10, 11.2), (.95, 11.2), (.9, 10.8), (.002, 10.8)], 14).size(1, 1.55, 1).move(0, 5.75, 0), "white", "#3B3F42", 0, smooth=True)
    for x in (-.4, .4):
        rod(a, [(x, 5.8, 10.8), (x, 5.95, 11.7)], .20, "white", "#5C6063", 7)
    for s in SIDES:                                                                                     # 救生艇两对
        for yy in (-1.6, 9.8):
            t = np.linspace(-1, 1, 7)
            N = np.arange(8) * TAU / 8
            a.put(PG.loft([np.stack([s * 4.15 + .68 * (1 - abs(q) ** 2.6 * .85) * np.cos(N), 0 * N + yy + 2.1 * q, 9.05 + .52 * (1 - abs(q) ** 3 * .7) * np.sin(N) + .10 * q * q], 1) for q in t], rng=a.rng), "white", "#E8763A", 0, smooth=True)
            a.put(box(s * 4.15 - .72, s * 4.15 + .72, yy - 1.75, yy + 1.75, 9.02, 9.10), "white", W_, 0)
            for q in (-1.5, 1.5):
                rod(a, [(s * 3.55, yy + q, 7.95), (s * 3.45, yy + q, 9.7), (s * 4.15, yy + q, 10.05)], .07, "white", "#D9D6CB", 5)
                rod(a, [(s * 4.15, yy + q, 10.05), (s * 4.15, yy + q, 9.45)], .02, "white", "#5C6063", 3)
        board(a, "b_ferry", (s * 5.035, 5.0, 2.98), 5.0, .80, s * pi / 2, W_, "white", .02)
        q = [(s * (h.at(yy)[0] - .15), yy + h.lean(yy, h.at(yy)[1]), h.at(yy)[1]) for yy in (-15.6, -18.6, -20.8, -21.9)]
        railing(a, q, .75, "#F6F1E4", "white", step=2.4, pw=.06, mids=(.5,))
        q = [(s * (h.at(yy)[0] - .15), yy, h.at(yy)[1]) for yy in (16.0, 19.5, 22.0)]
        railing(a, q, .75, "#F6F1E4", "white", step=2.4, pw=.06, mids=(.5,))
        for yy in (17.6, 18.7):
            bar(a, (s * 4.55, yy, 2.45), (s * 4.55, yy, 5.15), .16, None, "white", W_, up=(0, 1, 0), caps=False)
    a.put(cbox(a.rng, -.9, .9, -18.7, -17.3, 3.1, 3.75, .08), "white", "#4F6E7C", 0)
    L = [(0, -8.2, 15.15), (4.3, -9.3, 10.0), (-4.3, -9.3, 10.0)]
    bulb(a, L[0], .16)
    bulb(a, (L[1][0], L[1][1] - 1.15, 10.02), .12, "#BFE3B8")
    bulb(a, (L[2][0], L[2][1] - 1.15, 10.02), .12, "#F0A08C")
    L[1:] = [(4.3, -10.45, 10.02), (-4.3, -10.45, 10.02)]
    return dict(lamp=L)


# ============================================================================ 河上的屋形船
def RiverBoat(a):
    kn = [-5.5, -4.6, -3.0, 0, 3.0, 4.6, 5.5]
    h = Hull(np.r_[-5.5, -5.2, -4.7, -3.9, -2.8, -1.4, 0, 1.4, 2.8, 3.9, 4.7, 5.5], kn, [.42, .74, 1.06, 1.20, 1.16, .92, .66], [.42, .02, -.24, -.30, -.26, -.02, .26], [.98, .80, .62, .56, .60, .76, .92], .42)
    W3 = ["#8C6748", "#805D41", "#977152"]
    h.band(a, -9, .0, 4, "wood", "#5E4636", shade=(.85, 1))
    h.strakes(a, 0, h.zs, 3, "wood", W3)
    for st in (True, False):
        h.end(a, -9, 9, 4, "wood", W3[0], st, inside=.08)
        yy = h.y[-1 if st else 0]
        beam(a, (-h.at(yy)[0] - .10, yy, h.at(yy)[1] + .03), (h.at(yy)[0] + .10, yy, h.at(yy)[1] + .03), .16, .10, "wood", "#6E4F38")
    h.rib(a, h.zs, .11, .07, "wood", "#A87B50", off=-.01, dz=.02)
    m = h.cut(-3.85, 3.85)
    m.deck(a, .20, "wood", OAKL, 8, inset=.05)
    m.band(a, .19, m.zs, 1, "wood", W3[1], off=-.07, inner=True)
    for y0, y1, sg in ((-5.42, -3.85, 1), (3.85, 5.42, -1)):                                          # 艏艉的平台
        q = h.cut(y0, y1)
        q.deck(a, q.zs - .025, "wood", OAKL, 6, inset=.0)
        yy = -3.85 * sg
        z = h.at(yy)
        a.put(facing(quad((-z[0] + .02, yy, .19), (z[0] - .02, yy, .19), (z[0], yy, z[1] - .02), (-z[0], yy, z[1] - .02)).box_uv(a.rng), (0, sg, 0)), "wood", W3[1], 0)
    # 两排顺船长凳，前面一条横凳朝船头
    for s in SIDES:
        with a.at((s * .74, .45, .20), -s * pi / 2):
            bench(a, (0, 0, 0), 5.2, back=False, legs="#6E4F38")
    bench(a, (0, -2.92, .20), 1.75, legs="#6E4F38")
    # 弧顶草棚
    Y0, Y1, WR, ZE, RS = -3.55, 3.55, 1.34, 2.16, .52
    Yp = (-3.25, -1.62, 0, 1.62, 3.25)
    for s in SIDES:
        for yy in Yp:
            x = h.at(yy)[0] - .06
            bar(a, (s * x, yy, h.at(yy)[1] - .3), (s * 1.10, yy, 2.24), .085, .085, "wood", "#7A5A42", up=(0, 1, 0), caps=False, wear=.7)
        beam(a, (s * 1.12, Y0 + .1, 2.24), (s * 1.12, Y1 - .1, 2.24), .10, .12, "wood", "#7A5A42", segs=3)
        bar(a, (s * (h.at(0)[0] - .02), Yp[0], 1.05), (s * (h.at(0)[0] - .02), Yp[-1], 1.05), .05, .06, "wood", "#A87B50", wear=.6)
    zt = lambda q: ZE + RS * (1 - np.abs(q) ** 2.2)
    for yy in Yp:
        t = np.linspace(-1, 1, 7)
        a.put(PG.loft([np.array([(q * 1.16, yy + e, zt(q * .87) + g - .03) for e, g in ((-.035, -.08), (.035, -.08), (.035, 0), (-.035, 0))]) for q in t], wear=.4, rng=a.rng), "wood", "#7A5A42", 0)
    r = a.rng
    n, mm = 14, 10
    bump = r.normal(0, .014, (mm + 1, n + 1))

    def roof(s, t, th, k=1.0):
        q = 2 * s - 1
        i = (np.round(t * mm).astype(int), np.round(s * n).astype(int))
        return np.stack([q * WR, Y0 + (Y1 - Y0) * t + .05 * np.sin(q * 9) * (np.abs(t - .5) > .49), zt(q) + th * (1 + .25 * (1 - q * q)) + bump[i] * k], 1)
    a.put(facing(K.sheet(lambda s, t: roof(s, t, .17), n, mm, 3.0, 7.1), (0, 0, 1)), "thatch", "#C9AE72", 0, k=1 + r.normal(0, .05, (n + 1) * (mm + 1)), smooth=True, occ=.3)
    a.put(facing(K.sheet(lambda s, t: roof(s, t, .0, 0), n, 4, 3.0, 7.1), (0, 0, -1)), "wood", "#9C7A56", 0, smooth=True)
    s = np.linspace(0, 1, n + 1)
    for t0, d in ((0.0, (0, -1, 0)), (1.0, (0, 1, 0))):                                                 # 草顶的断口
        G = np.array([roof(s, 0 * s + t0, 0, 0), roof(s, 0 * s + t0, .17)])
        a.put(facing(grid(G, np.stack([G[..., 0], G[..., 2]], 2)), d), "thatch", "#A98D58", 0, occ=.4)
    t = np.linspace(0, 1, mm + 1)
    for e in (0, 1):
        G = np.array([roof(0 * t + e, t, 0, 0), roof(0 * t + e, t, .17)])
        a.put(facing(grid(G, np.stack([G[..., 1], G[..., 2]], 2)), (2 * e - 1, 0, 0)), "thatch", "#A98D58", 0, occ=.4)
    zc = float(zt(0)) + .17 * 1.25                                                                       # 顶脊：竹竿压草
    for x, dz in ((0, .05), (-.26, .02), (.26, .02)):
        rod(a, [(x, Y0 - .10, zc + dz - (.02 if x else 0)), (x, Y1 + .10, zc + dz - (.02 if x else 0))], .035, "wood", "#CDB06C", 6, True)
    for yy in np.linspace(Y0 + .25, Y1 - .25, 7):
        rod(a, [(-.42, yy, zc - .045), (0, yy, zc + .10), (.42, yy, zc - .045)], .030, "wood", "#8E6844", 5, True)
    for s_ in SIDES:                                                                                      # 檐下一串灯笼
        for i, yy in enumerate(np.linspace(-3.05, 3.05, 7)):
            chochin(a, (s_ * 1.27, yy, 2.20), .115, .27, "#FFF1CF" if i % 2 else "#F0826A", n=8)
    chochin(a, (0, Y0 - .02, 2.62), .15, .36, "#FFF1CF")
    rod(a, [(.34, 4.98, .60), (.30, 5.02, 2.6), (.22, 5.06, 5.0)], [.036, .034, .026], "wood", "#C9B06A", 7, True)                # 撑篙，立在艉座的环里
    for z in (1.25, 2.1, 2.95, 3.8, 4.55):
        a.put(K.lathe([(.030, -.02), (.044, 0), (.030, .02)], 7).move(.345 - .030 * (z - .6) + (.004 if z < 2.6 else 0), 4.98 + .019 * (z - .6), z), "wood", "#A48A4C", 0, smooth=True)
    a.put(cbox(r, .20, .48, 4.84, 5.12, .74, .92, .02), "wood", "#6E4F38", 0)
    for s_ in SIDES:
        a.put(cbox(r, s_ * .40 - .05, s_ * .40 + .05, -4.95, -4.85, .72, 1.02, .015), "wood", "#6E4F38", 0)
    for z, q in ((.74, .20), (.80, .17)):                                                                  # 一盘缆绳
        a.put(donut(q, .035, 12, 5).turn(pi / 2, 0, 0).move(-.05, -4.45, z), "wood", "#CDBB94", 0, smooth=True)
    return dict(ride=[(0, -2.97, .64)], lamp=[(0, Y0 - .02, 2.36), (1.27, 0, 1.97), (-1.27, 0, 1.97)])


# ============================================================================ 摆放、导出、检查图
FLEET = {Appare: (0, 0), SwanShip: (12, 0), DomeBoat: (21, 0), MotorBoat: (27, 0), FishBoat: (33, 0), Sloop: (40, 0), RiverBoat: (46, 0), Ferry: (58, 0)}
LIMIT = dict(Appare=26000, SwanShip=24000, Ferry=9000)


def boats(coll, only=()):
    for i, (fn, (x, y)) in enumerate(FLEET.items()):
        n = fn.__name__
        if only and n not in only:
            continue
        a, at = T.Asm(n, 601 + 17 * i), A3(x, y, 0)
        got = fn(a)
        big = n in ("Appare", "SwanShip", "Ferry")
        ob = a.done(coll, tuple(at), None, occ=1.0 if big else .6)
        tris, mats_ = a.tris, {m.name for m in ob.data.materials}
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        for part, build, p, R in got.get("parts", ()):
            q = T.Asm("%s_%s" % (n, part), 701 + i)
            build(q)
            o = q.done(coll, (0, 0, 0), None, occ=.4)
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = R, at + p
            o.matrix_world = K.Matrix(M.tolist())
            o["of"] = n
            tris += q.tris
            print("     └ %-12s 三角 %5d  轴心 (%.2f, %.2f, %.2f)" % (o.name, q.tris, *p), flush=True)
        for kind in ("ride", "lamp"):
            for j, p in enumerate(got.get(kind, ())):
                T.mark(coll, "%s_%s_%d" % (kind, n, j + 1), at + A3(*p), of=n)
        print("  %-10s 三角 %5d  宽 %.2f × 长 %.2f × 高 %.2f（z %.2f…%.2f） 材质 %d %s" % (n, tris, *(hi - lo), lo[2], hi[2], len(mats_), sorted(q[12:] for q in mats_)), flush=True)
        if tris > LIMIT.get(n, 8000):
            raise SystemExit("面数超了：%s %d" % (n, tris))


VIEWS = dict(a=(-.62, -1.0, .34), b=(.75, .95, .50), side=(1.0, -.04, .10), bow=(.22, -1.0, .16), under=(-.55, -.60, -.55), top=(-.35, -.55, 1.1), ride=None)


def shots(coll, only=()):
    want = [q for q in os.environ.get("M6_VIEWS", "a,b").split(",") if q]
    for m in bpy.data.materials:                                                                  # 和网页一样剔掉背面，绕反的面在这里就能看出来
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    me = bpy.data.meshes.new("STAGE_Water")
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(K.mat_flat("MAT_STAGE_Water", "#5FA9CB"))
    water = bpy.data.objects.new("STAGE_Water", me)
    bpy.context.scene.collection.objects.link(water)
    meshes = [q for q in coll.objects if q.type == "MESH"]
    for ob in [q for q in meshes if "of" not in q]:
        mine = [ob] + [q for q in meshes if q.get("of") == ob.name]
        for q in meshes:
            q.hide_render = q not in mine
        P = np.array([q.matrix_world @ K.Vector(c) for q in mine for c in q.bound_box])
        lo, hi = P.min(0), P.max(0)
        for v in want:
            name, _, zoom = v.partition(":")                                                       # a:2.0:x,y,z 放大看局部
            zoom, _, look = zoom.partition(":")
            lo_ = np.maximum(lo, (-1e9, -1e9, -.2)) if name != "under" else lo
            c, s = (lo_ + hi) / 2, float(np.linalg.norm(hi - lo_))
            if look:
                c = np.array(ob.location) + A3(*map(float, look.split("/")))
            water.hide_render = name == "under"
            if name == "ride":                                                                     # 坐在乘客位上平视船头
                e = bpy.data.objects.get("MARK_ride_%s_1" % ob.name)
                if e:
                    K.shoot("%s/%s_ride.png" % (SHOT, ob.name), tuple(e.location + K.Vector((0, 0, .75))), tuple(e.location + K.Vector((0, -10, -.3))), 22, (1300, 900), 24)
                continue
            K.shoot("%s/%s_%s.png" % (SHOT, ob.name, v.replace(":", "_").replace("/", "_")), tuple(c + unit(A3(*VIEWS[name])) * s * 1.40 / float(zoom or 1)), tuple(c), 42, (1300, 900), 24)


def main():
    only = [q for q in os.environ.get("M6_ONLY", "").split(",") if q]
    for n in [q for q in K.argv() if not q.startswith("-")] or ["boats"]:
        K.stage(floor=None)
        mats()
        coll = K.ensure_coll("AST_M6_" + n)
        boats(coll, only)
        if not only:
            X.export(n, coll)
        if SHOT:
            shots(coll, only)


if __name__ == "__main__":
    main()
