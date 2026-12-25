"""《风过青湾》M5 山脚日式城镇：房屋 jtown、远景剪影 jtown_far、街道件与车辆 jstreet。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m5_town.py -- jtown jtown_far jstreet
调试：M5_ONLY=HouseA,ShopA 只建这几件（不导出）；M5_SHOOT=<目录> 顺手出检查图；M4_REPAINT=<贴图名> 重画某张贴图。

约定：1 单位 = 1 米；每件原点在自身落地中心，正面朝 -Y；各件错开摆放，页面按物体名取出来做实例。
屋面只用 tile / corr 材质，墙身只用 wall / corr，其余小件用 trim，所以按材质乘实例色就能单独换瓦色或墙色。
近景和远景共用同一份尺寸表 DIM 和色表 PAL，两级切换时轮廓、檐高、朝向不会跳。
墙面局部坐标：x 沿墙、z 向上、-y 朝墙外；屋面局部坐标：u 沿檐口、q 顺坡向上。
"""
import importlib.util
import json
import math
import os
import sys
from contextlib import contextmanager

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
X = K.load("m4_export")

import bpy
import numpy as np

pi, cos, sin, TAU, unit = math.pi, math.cos, math.sin, 2 * math.pi, K.unit
PRE = "TEX_M5_Town_"
A3 = lambda *v: np.array(v, float)


# ============================================================================ 贴图
def fill(p, x0, y0, x1, y1, cols, n=4, horiz=True, brk=(0.4, 0.6), jit=0.012, grain=0.05, over=1.10, brush="flat"):
    """用一排平行宽笔把矩形铺满，来回各一遍，边缘留一点手抖。"""
    w, h = x1 - x0, y1 - y0
    L, W = (w, h / n) if horiz else (h, w / n)
    q = (np.arange(n) + 0.5) / n
    xy = np.stack([np.full(n, (x0 + x1) / 2), y0 + q * h] if horiz else [x0 + q * w, np.full(n, (y0 + y1) / 2)], 1)
    for a in (0.0, pi):
        p.strokes(n, (L * over * 0.99, L * over * 1.01), (W * 1.22, W * 1.34), cols, ang=(a + (0 if horiz else pi / 2), 0.004), xy=xy, flip=False, brk=brk, jit=jit, grain=grain, brush=brush)


def at(p, pts, L, W, col, ang=0.0, brush="flat", brk=(0.3, 0.7), jit=0.01, grain=0.05, flip=True, da=0.02):
    """在给定的点上各落一笔。"""
    pts = np.asarray(pts, float).reshape(-1, 2)
    p.strokes(len(pts), (L * 0.95, L * 1.05), (W * 0.95, W * 1.05), [col] if isinstance(col, str) else col, ang=(ang, da), xy=pts, brush=brush, brk=brk, jit=jit, grain=grain, flip=flip)


def tex_tile():
    """日式瓦：一格 2.4 m = 8 片 × 8 层，每片 0.30 m。u 沿檐口，v 顺坡向上。每片自己一个深浅，左边一道瓦垄受光，层与层之间压一道影。"""
    def paint():
        p = K.Painter(PRE + "Tile", 1024, 2.4, "#9EA3A6", seed=301)
        r, s = np.random.default_rng(3), 0.30
        i, j = [q.ravel() for q in np.meshgrid(np.arange(8), np.arange(8))]
        x, y = i * s, j * s
        tone = np.array([K.srgb(c) for c in ("#A6ABAE", "#9EA3A6", "#969CA0", "#A4A6A3", "#99A1A8", "#ABAFAF")])[r.integers(0, 6, 64)]
        c = lambda k: np.clip(tone * k, 0, 1)
        up = (pi / 2, 0.02)
        for dx, k in ((0.07, 1.03), (0.15, 0.98), (0.235, 0.94), (0.11, 1.0), (0.20, 0.97)):
            p.strokes(64, (0.31, 0.35), (0.095, 0.115), rgb=c(k), xy=np.stack([x + dx, y + 0.15], 1), ang=up, brush="flat", grain=0.06, jit=0.02, brk=(0.25, 0.75))
        p.strokes(64, (0.20, 0.28), (0.030, 0.045), rgb=c(1.17), xy=np.stack([x + 0.062, y + 0.14], 1), ang=up, brush="dry", grain=0.06, brk=(0.7, 1.0))      # 瓦垄受光
        p.strokes(64, (0.24, 0.30), (0.022, 0.032), rgb=c(0.80), xy=np.stack([x + 0.268, y + 0.14], 1), ang=up, brush="flat", grain=0.05, brk=(0.1, 0.35))     # 瓦谷
        p.strokes(64, (0.29, 0.31), (0.014, 0.018), rgb=c(0.74), xy=np.stack([x + 0.002, y + 0.15], 1), ang=up, brush="flat", grain=0.05, brk=(0.0, 0.2))      # 片与片的缝
        p.strokes(64, (0.29, 0.32), (0.034, 0.044), rgb=c(0.60), xy=np.stack([x + 0.15, y - 0.018], 1), ang=(0, 0.025), brush="flat", grain=0.05, brk=(0.0, 0.2))   # 上一层压下来的影
        p.strokes(64, (0.22, 0.28), (0.018, 0.026), rgb=c(1.20), xy=np.stack([x + 0.14, y + 0.016], 1), ang=(0, 0.035), brush="dry", grain=0.05, brk=(0.75, 1.0))    # 瓦唇
        p.strokes(26, (0.05, 0.14), (0.020, 0.045), ["#B7B8AC", "#8C9296", "#B0AFA2"], ang=up, brush="dry", brk=(0.3, 0.8))
        p.strokes(20, (0.014, 0.034), (0.010, 0.022), ["#BFC0A8", "#7F868A"], ang=(0, 2), brush="dab", brk=(0.3, 0.7))
        return p.render()
    return K.tex(PRE + "Tile", paint)


def tex_corr():
    """波纹板：一格 2.0 m，16 道棱，棱沿 v。底是晒旧的浅灰白，接板处一道横线，钉眼往下淌一点锈。"""
    def paint():
        p = K.Painter(PRE + "Corr", 1024, 2.0, "#D3CFC5", seed=302)
        r, s = np.random.default_rng(4), 0.125
        x = np.arange(16) * s
        t = ["#D9D5CB", "#D3CFC5", "#CCC8BE", "#D6D0C2", "#CFCDC6"]
        up = pi / 2
        p.strokes(60, (0.8, 1.6), (0.3, 0.7), t, ang=(up, 0.2), brush="wash", alpha=0.9, brk=(0.25, 0.75))
        o = r.uniform(-0.5, 0.5, 16)
        for y0 in (0.5, 1.5):
            yy = y0 + o
            p.strokes(16, (1.10, 1.18), (0.050, 0.064), t, xy=np.stack([x + 0.062, yy], 1), ang=(up, 0.003), brush="flat", grain=0.04, jit=0.012, brk=(0.4, 0.75))
            p.strokes(16, (0.7, 1.0), (0.018, 0.026), ["#E6E2D9", "#E1DDD3"], xy=np.stack([x + 0.048, yy + r.uniform(-0.15, 0.15, 16)], 1), ang=(up, 0.004), brush="dry", grain=0.04, brk=(0.7, 1.0))
            p.strokes(16, (1.12, 1.2), (0.014, 0.020), ["#AFABA3", "#A8A59F", "#B4AFA5"], xy=np.stack([x + 0.002, yy], 1), ang=(up, 0.003), brush="flat", grain=0.05, brk=(0.05, 0.3))
        p.strokes(10, (0.36, 0.50), (0.016, 0.022), ["#A39F97", "#ACA79D"], xy=np.stack([np.arange(10) * 0.2 + 0.1, np.full(10, 0.012)], 1), ang=(0, 0.004), brush="flat", brk=(0.05, 0.25))
        p.strokes(8, (0.3, 0.44), (0.010, 0.014), ["#ECE8DF"], xy=np.stack([np.arange(8) * 0.25 + 0.1, np.full(8, 0.034)], 1), ang=(0, 0.004), brush="dry", brk=(0.8, 1))
        q = np.stack([x[::2] + 0.062, np.full(8, 0.075)], 1)
        p.strokes(8, (0.016, 0.022), (0.016, 0.022), ["#8E8880"], xy=q, brush="dab", brk=(0, 0.2))
        k = r.integers(0, 8, 4)
        p.strokes(4, (0.10, 0.26), (0.012, 0.024), ["#C2A98D", "#BFA78F"], xy=q[k] - [0, 0.10], ang=(up, 0.02), brush="leaf", brk=(0.3, 0.6))
        return p.render()
    return K.tex(PRE + "Corr", paint)


def tex_wall():
    """外墙涂料：一格 3 m。近白的暖灰，大片软晕叠横抹笔，几道竖向雨痕。对比收得很窄，墙色交给顶点色和实例色。"""
    def paint():
        p = K.Painter(PRE + "Wall", 1024, 3.0, "#DDD9D0", seed=303)
        t = ["#E2DED6", "#DDD9D0", "#D6D2C8", "#DFDACE", "#DAD8D2"]
        p.strokes(90, (0.8, 2.0), (0.4, 1.0), t, ang=(0, 0.5), brush="wash", alpha=0.85, brk=(0.2, 0.8))
        p.strokes(300, (0.35, 1.0), (0.07, 0.17), t, ang=(0, 0.10), brush="dry", grain=0.035, jit=0.010, brk=(0.15, 0.85))
        p.strokes(60, (0.14, 0.40), (0.04, 0.09), ["#D2CDC2", "#E6E3DB", "#D4D0C5"], ang=(0, 0.16), brush="dry", grain=0.04, brk=(0.1, 0.9))
        p.strokes(30, (0.5, 1.3), (0.05, 0.13), ["#D3CFC4", "#D5D1C8"], ang=(pi / 2, 0.012), brush="dry", grain=0.03, brk=(0.25, 0.5))
        p.strokes(18, (0.014, 0.030), (0.008, 0.016), ["#C4BEB2"], ang=(0, 2), brush="dab", brk=(0.05, 0.3))
        return p.render()
    return K.tex(PRE + "Wall", paint)


CELL = dict(lace=(0, 3), drape=(1, 3), shoji=(2, 3), blind=(3, 3), sky=(0, 2), frost=(1, 2), plant=(2, 2), shop=(3, 2),
            diner=(0, 1), roller=(1, 1), warm=(2, 1), sage=(3, 1), office=(0, 0), car=(1, 0), slats=(2, 0), stair=(3, 0))


def tex_glass():
    """窗：4×4 十六种“窗里的样子”，每格 = 整扇窗。白天是青灰的玻璃和窗帘，夜里 glow 把它点亮。"""
    def paint():
        p, c, g = K.Painter(PRE + "Glass", 1024, 1.0, "#4A6C76", tile=False, seed=304), 0.25, 0.012
        r = np.random.default_rng(5)

        def box(n):
            i, j = CELL[n]
            return i * c, j * c, (i + 1) * c, (j + 1) * c

        def sheen(n, k=5, cols=("#8FB7BC", "#7FA9B0", "#A9CCCD"), a=0.95, lim=1.0):
            x0, y0, x1, y1 = box(n)
            q = np.stack([r.uniform(x0 + 0.05, x1 - 0.05, k), r.uniform(y0 + 0.06, y0 + (y1 - y0) * lim - 0.05, k)], 1)
            p.strokes(k, (0.07, 0.15), (0.010, 0.026), list(cols), xy=q, ang=(a, 0.04), brush="flat", grain=0.05, brk=(0.6, 0.95))

        def dark(n, cols=("#4A6C76", "#426370", "#54777F", "#3E5D69")):
            x0, y0, x1, y1 = box(n)
            fill(p, x0 + 0.004, y0 + 0.004, x1 - 0.004, y1 - 0.004, list(cols), n=6, over=1.02, jit=0.03, brk=(0.2, 0.6))

        def folds(n, a, b, cols, top=1.0, bot=0.03, k=9):
            """竖着的布褶：a..b 是格内横向范围。"""
            x0, y0, x1, y1 = box(n)
            w = (b - a) * c / k
            for i in range(k):
                x = x0 + a * c + (i + 0.5) * w
                at(p, [(x, y0 + (top + bot) / 2 * c)], (top - bot) * c * 1.10, w * 1.35, cols[i % len(cols)], pi / 2, da=0.008, grain=0.04)

        for n in CELL:
            dark(n)
        folds("lace", 0.03, 0.47, ["#D5DBD6", "#C2CCC9", "#DEE2DB", "#CBD3CF"], k=9)
        folds("lace", 0.55, 0.97, ["#D5DBD6", "#C2CCC9", "#DEE2DB", "#CBD3CF"], k=9)
        sheen("lace", 3)
        sheen("drape", 6)
        folds("drape", 0.02, 0.24, ["#DCCBA6", "#C9B68F", "#E4D6B5"], k=5)
        folds("drape", 0.76, 0.98, ["#DCCBA6", "#C9B68F", "#E4D6B5"], k=5)
        x0, y0, x1, y1 = box("shoji")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#E9E3D0", "#E3DCC8", "#EEE9D9"], n=6, over=1.03)
        for q in (0.02, 0.26, 0.5, 0.74, 0.98):
            at(p, [(x0 + q * c, y0 + c / 2)], c * 1.06, 0.007 if q != 0.5 else 0.014, "#9A7F5E", pi / 2, da=0.003, brk=(0.2, 0.4))
        for q in (0.02, 0.22, 0.42, 0.62, 0.82, 0.98):
            at(p, [(x0 + c / 2, y0 + q * c)], c * 1.06, 0.006, "#9A7F5E", 0, da=0.003, brk=(0.2, 0.4))
        sheen("blind", 4, lim=0.6)
        x0, y0, x1, y1 = box("blind")
        for i in range(11):
            at(p, [(x0 + c / 2, y1 - 0.012 - i * 0.0125)], c * 1.05, 0.0098, ("#D8D6CB", "#CFCDC2")[i % 2], 0, da=0.004)
        sheen("sky", 11, ("#8FB7BC", "#6E98A2", "#B4D4D3", "#7FA9B0"))
        x0, y0, x1, y1 = box("frost")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#AFC6C5", "#A4BDBE", "#BCD0CC", "#B3C7C1"], n=9, horiz=False, over=1.03, jit=0.02)
        sheen("frost", 4, ("#CFE0DB", "#C4D8D4"), a=pi / 2)
        sheen("plant", 5)
        x0, y0, x1, y1 = box("plant")
        for q, h in ((0.18, 0.30), (0.40, 0.20), (0.66, 0.36), (0.84, 0.18)):
            m = 16
            at(p, np.stack([x0 + q * c + r.normal(0, 0.014, m), y0 + 0.052 + r.uniform(0, h, m) * c * 0.8], 1), 0.034, 0.013, ["#5E8A52", "#4C7647", "#79A05B"], 1.2, "leaf", da=0.7)
            at(p, [(x0 + q * c, y0 + 0.030)], 0.040, 0.034, ["#B9704E", "#C98A62", "#8F9A92"], pi / 2)
        # 店里：暖墙、一层层货架、顶上一排灯
        x0, y0, x1, y1 = box("shop")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#A98F67", "#B49A70", "#9C8460"], n=6, over=1.03)
        for lv in (0.10, 0.31, 0.52, 0.72):
            m = 17
            at(p, np.stack([x0 + 0.018 + np.arange(m) * 0.0135, np.full(m, y0 + lv * c + 0.022)], 1), 0.036, 0.0105, ["#C9583F", "#E3B24C", "#5C8F86", "#E8DFC8", "#7E9C5A", "#D98C5F", "#54788C"], pi / 2, da=0.03, jit=0.05)
            at(p, [(x0 + c / 2, y0 + lv * c)], c * 1.05, 0.0075, "#5F4B38", 0, da=0.002)
        at(p, [(x0 + q * c, y1 - 0.020) for q in (0.2, 0.5, 0.8)], 0.050, 0.011, "#F7EDCF", 0, da=0.01, brk=(0.8, 1))
        # 食堂：木墙、吊灯、台面和凳子
        x0, y0, x1, y1 = box("diner")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#9A7650", "#A57F57", "#8D6B49"], n=8, horiz=False, over=1.03)
        fill(p, x0 + 0.004, y0 + 0.055, x1 - 0.004, y0 + 0.085, ["#C9A070", "#D0A878"], n=2, over=1.02)
        fill(p, x0 + 0.004, y0 + 0.004, x1 - 0.004, y0 + 0.055, ["#5A4535", "#624C3A"], n=3, over=1.02)
        at(p, [(x0 + q * c, y0 + 0.16) for q in (0.14, 0.30, 0.46, 0.62, 0.78, 0.92)], 0.055, 0.022, ["#EFE4C8", "#E9DBB8"], pi / 2)
        for q in (0.22, 0.52, 0.82):
            at(p, [(x0 + q * c, y1 - 0.022)], 0.045, 0.003, "#3E3128", pi / 2)
            at(p, [(x0 + q * c, y1 - 0.052)], 0.034, 0.026, "#F6E2A6", 0, "dab", brk=(0.8, 1))
        x0, y0, x1, y1 = box("roller")
        for i in range(20):
            at(p, [(x0 + c / 2, y0 + 0.006 + i * 0.0125)], c * 1.05, 0.0118, ("#C6C2B4", "#BAB6A9", "#CDC9BC")[i % 3], 0, da=0.002)
            at(p, [(x0 + c / 2, y0 + 0.0002 + i * 0.0125)], c * 1.05, 0.0022, "#8F8C83", 0, da=0.001)
        folds("warm", 0.03, 0.49, ["#DDB98A", "#CFA777", "#E6C79C"], k=8)
        folds("warm", 0.51, 0.97, ["#DDB98A", "#CFA777", "#E6C79C"], k=8)
        folds("sage", 0.03, 0.49, ["#A9B892", "#98A982", "#B7C4A1"], k=8)
        folds("sage", 0.51, 0.80, ["#A9B892", "#98A982", "#B7C4A1"], k=6)
        sheen("office", 5, lim=0.8)
        x0, y0, x1, y1 = box("office")
        at(p, [(x0 + q * c, y1 - s_) for q in (0.2, 0.5, 0.8) for s_ in (0.022, 0.044)], 0.055, 0.008, "#DCE5D8", 0, da=0.01, brk=(0.8, 1))
        fill(p, x0 + 0.02, y0 + 0.006, x0 + 0.10, y0 + 0.07, ["#C9C2AE", "#B9B29F"], n=3, over=1.0)
        x0, y0, x1, y1 = box("car")
        fill(p, x0 + 0.002, y0 + 0.002, x1 - 0.002, y1 - 0.002, ["#3B525C", "#354A55", "#415A63"], n=6, over=1.03)
        p.strokes(7, (0.10, 0.20), (0.014, 0.034), ["#6F929B", "#86A8AD", "#5C7E89"], xy=np.stack([np.linspace(x0 + 0.05, x1 - 0.05, 7), r.uniform(y0 + 0.10, y1 - 0.06, 7)], 1), ang=(0.9, 0.04), brush="flat", brk=(0.6, 0.9))
        x0, y0, x1, y1 = box("slats")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#D9D3C0", "#CFC9B6"], n=6, over=1.03)
        for i in range(13):
            at(p, [(x0 + 0.010 + i * 0.0192, y0 + c / 2)], c * 1.05, 0.0062, "#6E5743", pi / 2, da=0.002)
        x0, y0, x1, y1 = box("stair")
        fill(p, x0 + 0.006, y0 + 0.006, x1 - 0.006, y1 - 0.006, ["#9DB4B4", "#93ABAD", "#A9BDBA"], n=5, over=1.03)
        for i in range(6):
            at(p, [(x0 + 0.04 + i * 0.034, y0 + 0.03 + i * 0.034)], 0.05, 0.016, "#6F8A8E", 0)
        for q in (0, 1, 2, 3, 4):                                                       # 格与格之间盖一道深边，把溢出来的笔收干净
            at(p, [(q * c, 0.25), (q * c, 0.75)], 0.56, 0.011, "#38535D", pi / 2, da=0.0)
            at(p, [(0.25, q * c), (0.75, q * c)], 0.56, 0.011, "#38535D", 0, da=0.0)
        return p.render()
    return K.tex(PRE + "Glass", paint)


# ---------------------------------------------------------------------------- 招牌（字是一笔笔的笔画，不用字体；“湾”“花”沿用 m4_props 路牌上的写法）
_W3 = [[(.10, .88), (.20, .78)], [(.04, .62), (.15, .53)], [(.06, .10), (.22, .42)]]
GLYPH = {
    "山": [[(.50, .95), (.50, .12)], [(.12, .62), (.12, .12), (.88, .12)], [(.88, .62), (.88, .08)]],
    "士": [[(.08, .62), (.92, .62)], [(.50, .95), (.50, .08)], [(.20, .08), (.80, .08)]],
    "富": [[(.50, .99), (.50, .90)], [(.10, .74), (.10, .87), (.90, .87), (.90, .74)], [(.28, .75), (.72, .75)], [(.33, .64), (.33, .51), (.67, .51), (.67, .64), (.33, .64)],
          [(.20, .40), (.20, .04), (.80, .04), (.80, .40), (.20, .40)], [(.50, .40), (.50, .04)], [(.20, .22), (.80, .22)]],
    "食": [[(.50, .98), (.30, .78), (.06, .62)], [(.50, .98), (.70, .78), (.95, .62)], [(.50, .80), (.50, .70)], [(.28, .66), (.72, .66), (.72, .36)], [(.28, .66), (.28, .06), (.46, .14)],
          [(.28, .51), (.72, .51)], [(.28, .36), (.72, .36)], [(.46, .34), (.66, .14), (.94, .04)], [(.80, .30), (.62, .18)]],
    "堂": [[(.50, .99), (.50, .82)], [(.26, .95), (.34, .84)], [(.74, .95), (.66, .84)], [(.08, .64), (.08, .78), (.92, .78), (.92, .64)], [(.32, .66), (.32, .48), (.68, .48), (.68, .66), (.32, .66)],
          [(.50, .44), (.50, .06)], [(.20, .28), (.80, .28)], [(.08, .06), (.92, .06)]],
    "麓": [[(.04, .89), (.46, .89)], [(.25, .99), (.25, .64)], [(.25, .86), (.06, .68)], [(.25, .86), (.44, .70)], [(.54, .89), (.96, .89)], [(.75, .99), (.75, .64)], [(.75, .86), (.56, .68)],
          [(.75, .86), (.95, .68)], [(.12, .55), (.92, .55)], [(.16, .55), (.14, .26), (.05, .02)], [(.28, .43), (.84, .43), (.84, .30), (.28, .30)], [(.44, .54), (.44, .30)], [(.65, .54), (.65, .30)],
          [(.32, .24), (.32, .03), (.50, .09)], [(.32, .15), (.50, .15)], [(.62, .25), (.62, .04), (.92, .04), (.92, .12)], [(.88, .20), (.62, .14)]],
    "青": [[(.14, .88), (.86, .88)], [(.20, .75), (.80, .75)], [(.06, .61), (.94, .61)], [(.50, .98), (.50, .61)], [(.26, .47), (.24, .04)], [(.26, .47), (.76, .47), (.76, .04), (.64, .08)],
          [(.26, .33), (.76, .33)], [(.26, .19), (.76, .19)]],
    "湾": _W3 + [[(.62, .99), (.66, .90)], [(.32, .84), (.97, .86)], [(.55, .84), (.54, .60)], [(.73, .84), (.73, .58)], [(.42, .76), (.34, .62)], [(.85, .76), (.94, .64)],
                [(.38, .50), (.87, .51), (.85, .37)], [(.40, .37), (.85, .38)], [(.40, .37), (.37, .22), (.89, .24), (.87, .02), (.72, .07)]],
    "商": [[(.50, .99), (.50, .87)], [(.06, .85), (.94, .85)], [(.34, .80), (.40, .69)], [(.66, .80), (.58, .69)], [(.12, .04), (.12, .66), (.88, .66), (.88, .06), (.78, .10)],
          [(.42, .63), (.30, .45)], [(.58, .63), (.58, .48), (.74, .48)], [(.33, .36), (.33, .14), (.67, .14), (.67, .36), (.33, .36)]],
    "店": [[(.50, .99), (.50, .88)], [(.10, .86), (.94, .86)], [(.14, .86), (.13, .40), (.04, .04)], [(.54, .76), (.54, .44)], [(.54, .62), (.86, .62)], [(.30, .42), (.30, .06), (.82, .06), (.82, .42), (.30, .42)]],
    "茶": [[(.06, .86), (.94, .86)], [(.32, .97), (.32, .76)], [(.68, .97), (.68, .76)], [(.50, .76), (.28, .58), (.04, .46)], [(.50, .76), (.72, .58), (.96, .46)], [(.26, .42), (.74, .42)],
          [(.50, .58), (.50, .04), (.40, .09)], [(.34, .30), (.20, .12)], [(.66, .30), (.82, .12)]],
    "花": [[(.08, .82), (.92, .84)], [(.34, .96), (.35, .70)], [(.66, .96), (.64, .70)], [(.36, .66), (.24, .44), (.08, .28)], [(.26, .46), (.26, .02)], [(.86, .54), (.70, .40), (.48, .30)],
          [(.54, .64), (.54, .14), (.62, .06), (.88, .06), (.93, .22)]],
    "米": [[(.08, .52), (.92, .52)], [(.50, .95), (.50, .04)], [(.22, .86), (.36, .64)], [(.78, .86), (.64, .64)], [(.48, .50), (.28, .24), (.06, .10)], [(.52, .50), (.72, .24), (.94, .10)]],
    "←": [[(.06, .50), (.94, .50)], [(.36, .80), (.06, .50), (.36, .20)]],
    "↑": [[(.50, .06), (.50, .94)], [(.20, .64), (.50, .94), (.80, .64)]],
}
# 招牌图集里每一块的位置（左、下、右、上；画布 4 × 4）
SIGN = dict(shokudo=(.05, 3.55, 1.95, 3.95), shoten=(2.05, 3.55, 3.95, 3.95), v_shokudo=(.05, 2.05, .45, 3.45), v_shoten=(.55, 2.05, .95, 3.45), noren=(1.05, 2.75, 2.45, 3.45),
            green=(2.55, 2.45, 3.95, 3.45), logo=(.05, 1.05, .98, 1.95), market=(1.05, 1.65, 1.98, 1.95), tea=(1.05, 1.05, 1.98, 1.58), vending=(2.55, 1.05, 3.35, 2.37), menu=(3.45, 1.05, 3.95, 1.68),
            poster=(3.45, 1.76, 3.95, 2.37), nobori=(2.07, 1.05, 2.45, 1.95), v_hana=(.05, .05, .45, .95), mirror=(.55, .05, 1.45, .95), fruit=(1.55, .05, 2.45, .47), goods=(1.55, .55, 2.45, .95),
            plate=(2.55, .55, 3.25, .95), lit=(3.35, .05, 3.95, .95), stripe=(1.05, 2.05, 2.45, 2.65), crest=(2.55, .05, 3.25, .47))


def tex_sign():
    """招牌、灯箱、自动贩卖机、菜单、反光镜的画面，全是原创图案和中性店名。"""
    def paint():
        p, r = K.Painter(PRE + "Sign", 2048, 4.0, "#D9D2C2", tile=False, seed=305), np.random.default_rng(6)

        def bg(n, cols, k=5, horiz=True, m=0.0):
            x0, y0, x1, y1 = SIGN[n]
            fill(p, x0 + m, y0 + m, x1 - m, y1 - m, cols, n=k, horiz=horiz, over=1.035, jit=0.012, grain=0.035)

        def write(text, x, y, h, col, gap=1.10, vert=False, w=0.115):
            """x, y 是第一个字的左下角。"""
            for i, ch in enumerate(text):
                ox, oy = (x, y - i * h * gap) if vert else (x + i * h * gap, y)
                for s_ in GLYPH[ch]:
                    P = np.asarray(s_, float) + r.normal(0, 0.006, (len(s_), 2))
                    d = P[1:] - P[:-1]
                    n = np.linalg.norm(d, axis=1)
                    k = len(n)
                    q = (P[1:] + P[:-1]) / 2 * h + [ox, oy]
                    ww = w * (0.72 if len(GLYPH[ch]) > 9 else 1.0) * h
                    for a in range(k):
                        p.strokes(1, (n[a] * h + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.005, brk=(0.35, 0.6))
                    if k > 1:
                        p.strokes(k - 1, (ww * 0.98,) * 2, (ww * 0.98,) * 2, [col], xy=P[1:-1] * h + [ox, oy], brush="dab", jit=0.004, brk=(0.35, 0.6))

        def disc(x, y, d, col, sq=1.0):
            p.strokes(1, (d, d), (d * sq, d * sq), [col], xy=[(x, y)], ang=(0, 0), brush="dab", jit=0.0, brk=(0.4, 0.6))

        def mount(x, y, w, h, body, snow):
            """一座原创的小山：几笔斜面 + 三笔雪。"""
            for k in range(14):
                q = (k + 0.5) / 14
                ww = w * (1 - q) ** 1.25 + w * 0.10
                at(p, [(x, y + q * h)], ww, h / 14 * 1.5, snow if q > 0.66 else body, 0, da=0.0, flip=bool(k % 2))
            for dx, l in ((-0.10, 0.20), (0.02, 0.26), (0.12, 0.17)):
                at(p, [(x + dx * w, y + h * (0.68 - l / 2))], h * l, w * 0.045, snow, pi / 2 + dx, "leaf")

        def bowl(x, y, d, col, steam):
            for k in range(6):
                at(p, [(x, y - k * d * 0.075)], d * (1 - 0.10 * k - 0.02 * k * k), d * 0.10, col, 0, da=0.0)
            at(p, [(x, y - d * 0.47)], d * 0.42, d * 0.07, col, 0, da=0.0)
            for dx in (-0.2, 0, 0.2):
                at(p, [(x + dx * d, y + d * 0.32)], d * 0.42, d * 0.07, steam, pi / 2 + 0.2, "line", da=0.05)

        fill(p, 0, 0, 4, 4, ["#D9D2C2", "#D2CBBA"], n=20, over=1.05)
        bg("shokudo", ["#EFE3C6", "#EADDBD", "#F2E8D0"])
        write("山麓食堂", .46, 3.60, .29, "#7A3A2C", 1.18)
        bowl(.255, 3.755, .20, "#B5523C", "#C98F6E")
        bg("shoten", ["#457F8B", "#3F7884", "#4B8791"])
        write("青湾商店", 2.44, 3.60, .29, "#F6EFDD", 1.18)
        for k in range(3):
            at(p, [(2.17 + k * 0.07, 3.68 + 0.035 * (k % 2))], .11, .032, "#F1D27E", 0.3 * (-1) ** k, "leaf")
        disc(2.24, 3.82, .12, "#F1D27E")
        bg("v_shokudo", ["#F4ECD8", "#F0E6CE"], 6)
        write("食堂", .105, 2.62, .29, "#B24A36", 1.30, vert=True)
        bowl(.25, 3.17, .26, "#B24A36", "#D79A78")
        bg("v_shoten", ["#4B8791", "#457F8B"], 6)
        write("青湾商店", .612, 3.09, .275, "#F6EFDD", 1.20, vert=True)
        bg("noren", ["#3F5A78", "#395370", "#466381"], 12, horiz=False)
        mount(1.75, 2.90, .62, .30, "#E9E4D4", "#F6F2E6")
        for k in range(5):
            at(p, [(1.75 + (k - 2) * 0.24, 2.835 + 0.012 * (k % 2))], .22, .030, "#E9E4D4", 0.0, "leaf")
        write("食", 1.13, 3.02, .24, "#E9E4D4")
        write("堂", 2.12, 3.02, .24, "#E9E4D4")
        bg("green", ["#2E7D5E", "#2A7557", "#338564"], 8)
        x0, y0, x1, y1 = SIGN["green"]
        for q in (y0 + .045, y1 - .045, (y0 + y1) / 2):
            at(p, [((x0 + x1) / 2, q)], 1.32, .020, "#F1F0E4", 0, da=0.0)
        for q in (x0 + .045, x1 - .045):
            at(p, [(q, (y0 + y1) / 2)], .92, .020, "#F1F0E4", pi / 2, da=0.0)
        write("富士", 2.68, 3.04, .30, "#F6F4E8", 1.18)
        write("↑", 3.50, 3.03, .32, "#F6F4E8", w=.17)
        write("青湾", 2.68, 2.56, .30, "#F6F4E8", 1.18)
        write("←", 3.48, 2.55, .32, "#F6F4E8", w=.17)
        bg("logo", ["#F0C667", "#EDBE5B", "#F3CE77"], 8)
        disc(.70, 1.68, .30, "#D65F41")
        mount(.46, 1.17, .92, .56, "#4A7391", "#F7F2E4")
        for k in range(6):
            at(p, [(.14 + k * .155, 1.135 + .014 * (k % 2))], .17, .034, "#F7F2E4", 0, "leaf")
        bg("market", ["#F4ECD8", "#EFE6CF"])
        write("山麓商店", 1.115, 1.70, .185, "#B24A36", 1.14)
        bg("tea", ["#38648A", "#325C81", "#3F6C92"], 6)
        write("茶", 1.12, 1.13, .36, "#F3CF68", w=.13)
        for k in range(6):
            at(p, [(1.74, 1.38 - k * .034)], .26 - .012 * k * k * .5, .046, "#F6EFDD", 0, da=0.0)
        at(p, [(1.895, 1.32)], .10, .030, "#F6EFDD", pi / 2)
        at(p, [(1.70, 1.485), (1.79, 1.485)], .12, .022, "#F6EFDD", pi / 2 + .2, "line")
        # 自动贩卖机正面：灯亮的货窗三排饮料，下面操作板和取物口
        bg("vending", ["#D8573F", "#D25039", "#DD6047"], 8, horiz=False)
        x0, y0, x1, y1 = SIGN["vending"]
        fill(p, x0 + .06, y0 + .50, x1 - .06, y1 - .06, ["#F2F1E6", "#ECEBDF"], n=6, over=1.0)
        for lv in range(3):
            yy = y0 + .56 + lv * .235
            m = 8
            xs = x0 + .115 + np.arange(m) * .082
            cc = [["#C9483A", "#E5B244", "#3F7F8C", "#6E9A56"], ["#5B7FA6", "#EFE6CF", "#8A5A3C", "#D9824F"], ["#6E9A56", "#D7D0BD", "#B5523C", "#46657F"]][lv]
            for q in range(m):
                at(p, [(xs[q], yy + .075)], .135, .052, cc[q % 4], pi / 2, da=0.0)
                at(p, [(xs[q], yy + .080)], .045, .050, "#F6F1E2", pi / 2, da=0.0)
                at(p, [(xs[q] - .014, yy + .075)], .11, .009, "#FBF8EC", pi / 2, "line", da=0.0)
            at(p, [((x0 + x1) / 2, yy - .018)], .68, .022, "#8E979A", 0, da=0.0)
            at(p, np.stack([xs, np.full(m, yy - .018)], 1), .032, .012, "#F3CF68", 0, da=0.0)
        fill(p, x0 + .08, y0 + .06, x1 - .08, y0 + .19, ["#4B4F52", "#43484B"], n=2, over=1.0)
        fill(p, x1 - .24, y0 + .23, x1 - .08, y0 + .46, ["#B9BDB9", "#C4C7C1"], n=3, over=1.0)
        at(p, [(x1 - .16, y0 + .40)], .09, .022, "#40464A", 0)
        at(p, [(x1 - .16, y0 + .32)], .04, .04, "#F3CF68", 0, "dab")
        mount(x0 + .30, y0 + .235, .40, .20, "#F6EFDD", "#F6EFDD")
        bg("menu", ["#3E4A46", "#394541"], 6)
        at(p, [(3.70, 1.60)], .30, .034, "#F1E9D2", 0)
        for k in range(6):
            at(p, [(3.62, 1.50 - k * .072)], .22 - .03 * (k % 3), .018, ["#EFE6CF", "#E8C978", "#D9DDCF"][k % 3], 0, "line")
            at(p, [(3.86, 1.50 - k * .072)], .07, .018, "#E9A08A", 0, "line")
        bg("poster", ["#A9D0DA", "#B6D8DE", "#9CC6D3"], 6)
        mount(3.72, 1.94, .44, .28, "#5B7FA6", "#F7F2E4")
        fill(p, 3.46, 1.78, 3.94, 1.94, ["#7FAE5C", "#6E9F52"], n=3, over=1.02)
        at(p, np.stack([r.uniform(3.48, 3.92, 26), r.uniform(1.80, 1.93, 26)], 1), .035, .024, ["#F0B9C8", "#F6D3DB"], 0, "dab", da=1.0)
        bg("nobori", ["#6E9A56", "#66924F"], 6)
        write("茶", 2.13, 1.56, .26, "#F6F2E4", w=.13)
        for k in range(4):
            at(p, [(2.26 + .055 * (-1) ** k, 1.43 - k * .075)], .15, .060, "#E8EBC9", pi / 2 - .75 * (-1) ** k, "leaf", flip=False)
        at(p, [(2.26, 1.26)], .34, .016, "#E8EBC9", pi / 2, "line")
        bg("v_hana", ["#D98A86", "#D48380"], 6)
        write("花", .11, .54, .28, "#FBF3E4", w=.13)
        for a in range(5):
            at(p, [(.25 + .062 * cos(a * TAU / 5 + .3), .30 + .062 * sin(a * TAU / 5 + .3))], .115, .075, "#FBF3E4", a * TAU / 5 + .3, "leaf", flip=False)
        disc(.25, .30, .05, "#F3CF68")
        # 反光镜里：天、远山、路
        fill(p, .55, .05, 1.45, .95, ["#A8CFDC", "#B8D9E1", "#9CC5D5"], n=8, over=1.03)
        for k in range(5):
            at(p, [(1.0, .40 + k * .030)], .80 - .13 * k, .05, "#6F93A8", 0, da=0.0)
        fill(p, .56, .06, 1.44, .40, ["#7FA45E", "#729753"], n=4, over=1.02)
        for k in range(7):
            at(p, [(1.0, .09 + k * .045)], .46 - .055 * k, .06, "#8D9294", 0, da=0.0)
        at(p, [(1.0, .16), (1.0, .29)], .08, .022, "#F2EFE2", pi / 2)
        at(p, [(.80, .74), (.92, .70)], .26, .05, "#F2F6F2", .15, "leaf")
        fill(p, *SIGN["fruit"], ["#8A6A48", "#7E6040"], n=5, over=1.03)
        for k in range(5):
            m, cc = 22, [["#D9583B", "#C94A33"], ["#E9A93E", "#E3B24C"], ["#7FA24A", "#8FB057"], ["#8C4F6E", "#9B5C7B"], ["#E8DFC8", "#D9CFB4"]][k]
            xx = 1.56 + k * .178
            at(p, np.stack([xx + .02 + (np.arange(m) % 5) * .036, .09 + (np.arange(m) // 5) * .085 + r.normal(0, .006, m)], 1), .050, .050, cc, 0, "dab", jit=0.05)
            at(p, [(xx - .002, .26)], .43, .014, "#5F4B38", pi / 2, da=0.0)
        fill(p, *SIGN["goods"], ["#C9B48C", "#BDA77F"], n=5, over=1.03)
        for lv in range(2):
            m = 16
            at(p, np.stack([1.585 + np.arange(m) * .056, np.full(m, .655 + lv * .195)], 1), .15, .046, ["#C9583F", "#E3B24C", "#5C8F86", "#F1EADA", "#7E9C5A", "#D98C5F", "#54788C"], pi / 2, da=0.02, jit=0.04)
            at(p, [(2.0, .572 + lv * .195)], .92, .018, "#6B543E", 0, da=0.0)
        bg("plate", ["#35618C", "#315A83"], 5)
        write("富士", 2.63, .62, .25, "#F6F4E8", 1.16)
        bg("lit", ["#F6F0DC", "#F2EAD2"], 6)
        x0, y0, x1, y1 = SIGN["stripe"]
        for k in range(10):
            w = (x1 - x0) / 10
            at(p, [(x0 + (k + .5) * w, (y0 + y1) / 2)], (y1 - y0) * 1.03, w * 1.12, ("#C9604A", "#F1E8D4")[k % 2], pi / 2, da=0.0, flip=bool(k % 3))
        bg("crest", ["#EDE4CE", "#E6DCC3"], 5)
        mount(2.90, .13, .46, .24, "#5B7FA6", "#F7F2E4")
        return p.render()
    return K.tex(PRE + "Sign", paint)


# ============================================================================ 材质
class Mats:
    """名字 → 槽位和贴图平均色。都用最朴素的写法（贴图 × 顶点色），页面能直接实例化或合批；只有招牌带一句“夜里按自己的颜色亮”。"""
    SELF = "c = mix(c, tx.rgb * wbTint * 1.12, wbNight * .94);"

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        wall, glass, sign = tex_wall(), tex_glass(), tex_sign()
        cloth, wood = K.tex("TEX_M4_Stonehouse_Cloth"), K.tex("TEX_M4_Props_Wood")
        for k, (c, b), span, web in (
                ("tile", tex_tile(), 2.4, {}), ("wall", wall, 3.0, {}), ("corr", tex_corr(), 2.0, {}), ("trim", wall, 1.5, {}), ("paint", wall, 2.2, {}), ("wood", wood, (2.0, 1.0), {}),
                ("glass", glass, 1.0, dict(glow=1, glowColor="#FFC873")), ("pane", glass, 1.0, {}),
                ("sign", sign, 4.0, {}), ("signlit", sign, 4.0, dict(tail=self.SELF)), ("cloth", cloth, 2.0, dict(side="double")), ("signcloth", sign, 4.0, dict(side="double"))):
            m = K.mat_paint("MAT_M5_Town_" + k.capitalize(), c, b, span)
            self.put(k, m, np.ones(3) if k in ("glass", "pane", "sign", "signlit", "signcloth") else K.mean_hex(c), web)
        self.put("plant", K.mat_plant("MAT_M5_Town_Plant"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
        for k, c, web in (("lamp", "#F3E3B4", dict(glow=1, glowColor="#FFD48A")), ("head", "#F4F1E2", dict(glow=1, glowColor="#FFF0C8")), ("tail", "#B8392E", dict(glow=1, glowColor="#FF4A36")),
                          ("sigR", "#E4432F", dict(glow=1, glowColor="#FF5A40")), ("sigY", "#8C6E30", {}), ("sigG", "#33695C", {})):
            self.put(k, K.mat_flat("MAT_M5_Town_" + k[0].upper() + k[1:], c), np.ones(3), web)

    def put(self, k, m, base, web=None):
        if web:
            m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), **web})
        self.idx[k], self.base[k] = len(self.list), base
        self.list.append(m)


M = None        # Mats，首次建造时创建
LIT = ("glass", "signlit", "lamp", "head", "tail", "sigR", "sigY", "sigG", "pane", "sign")
CONC, STEEL, DARK = "#BDB9AF", "#A7ABA9", "#4B4D4E"


# ============================================================================ 攒件
class Asm(K.Geo):
    """攒一件：小件按名字取材质、按目标色上色；`with a.at(...)` 里加的东西都落在那套局部坐标里。"""

    def __init__(self, name, seed):
        super().__init__()
        self.name, self.rng, self.sw, self.nr, self.og, self.st = name, np.random.default_rng(seed), [], [], [], [(np.eye(3), np.zeros(3))]

    @contextmanager
    def at(self, t=(0, 0, 0), yaw=0.0, R=None):
        R0, t0 = self.st[-1]
        self.st.append((R0 @ (K.rot(0, 0, yaw) if R is None else np.asarray(R, float)), R0 @ np.asarray(t, float) + t0))
        try:
            yield self
        finally:
            self.st.pop()

    def put(self, p, mat="trim", col="#FFFFFF", j=0.02, k=None, sway=0.0, smooth=False, nrm=None, occ=0.8):
        """col 目标色；j 每件的明度抖动；k 逐顶点亮度倍率；occ 遮蔽打几折（被压条、上层瓦盖住的顶点算出来是全黑，会把整格墙面拖脏）。"""
        c = K.tint_of(col, M.base[mat]) if M.list[M.idx[mat]].name[12:] not in FLATS else np.ones(3)
        c = c * (1 + self.rng.normal(0, j)) * (1 + self.rng.normal(0, j * 0.3, 3)) if j else c
        n = len(p.V)
        if k is not None:
            k = np.asarray(k, float)
            c = np.asarray(c) * (k[:, None] if k.ndim == 1 else k)
        R, t = self.st[-1]
        self.add(K.Piece(p.V @ R.T + t, p.F, p.wear, p.uv), c, M.idx[mat], smooth)
        self.sw.append(np.broadcast_to(np.asarray(sway, float), (n,)))
        self.og.append(np.broadcast_to(np.asarray(occ, float), (n,)))
        self.nr.append(np.zeros((n, 3)) if nrm is None else np.asarray(nrm, float) @ R.T)
        return self

    def done(self, coll, at=(0, 0, 0), warp=None, occ=0.95, sharp=40):
        if warp:
            self.V = [warp(v) for v in self.V]
        ob = self.to_object(self.name, coll, M.list, sharp=sharp)
        me = ob.data
        used = sorted({p.material_index for p in me.polygons})                          # 只留用到的材质槽
        re = np.zeros(len(M.list), np.int32)
        re[used] = np.arange(len(used))
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        me.materials.clear()
        for i in used:
            me.materials.append(M.list[i])
        me.polygons.foreach_set("material_index", re[mi])
        sw, nr = np.concatenate(self.sw), np.concatenate(self.nr)
        if sw.max() > 0:
            me.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", sw.astype(np.float32))
        has = np.abs(nr).sum(1) > 0.01
        if has.any():
            cn, vi = np.empty(len(me.loops) * 3, np.float32), np.empty(len(me.loops), np.int32)
            me.corner_normals.foreach_get("vector", cn)
            me.loops.foreach_get("vertex_index", vi)
            cn = cn.reshape(-1, 3)
            cn[has[vi]] = unit(nr[vi[has[vi]]])
            me.normals_split_custom_set(cn.tolist())
        bpy.context.view_layer.update()
        if occ:
            K.bake_occ(ob, dist=occ, rays=40, floor=True)
            v = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", v)
            v *= np.concatenate(self.og)
            for keys, f in ((LIT, 0.25), (("cloth", "signcloth"), 0.35), (("plant",), 0.6)):       # 玻璃、灯箱不吃缝隙遮蔽，否则白天像蒙了灰
                w = {re[M.idx[q]] for q in keys if M.idx[q] in used}
                ii = [i for pl in me.polygons if pl.material_index in w for i in pl.vertices]
                v[ii] *= f
            me.attributes["occ"].data.foreach_set("value", v)
        ob.location = at
        bpy.context.view_layer.update()
        return ob


FLATS = ("Lamp", "Head", "Tail", "SigR", "SigY", "SigG")


def warper(seed, lean=0.006, wave=0.03):
    """整座房子最后过一遍：微微歪、屋脊微塌。各构件一起动，不会错缝；远景版用同一个函数。"""
    r = np.random.default_rng(seed)
    a, b, f, g = r.uniform(-lean, lean), r.uniform(-lean, lean), r.uniform(0, TAU), r.uniform(0, TAU)

    def fn(V):
        V = np.array(V, float)
        z = V[:, 2].copy()
        h = np.clip(z / 3.0, 0, 2)
        V[:, 0] += a * z + wave * 0.35 * np.sin(z * 0.45 + f) * np.clip(z, 0, 1)
        V[:, 1] += b * z + wave * 0.35 * np.sin(z * 0.40 + g) * np.clip(z, 0, 1)
        V[:, 2] += wave * h * (np.sin(V[:, 0] * 0.42 + f) + np.sin(V[:, 1] * 0.38 + g)) * 0.5
        return V
    return fn


def box(x0, x1, y0, y1, z0, z1, skip="", wear=0.0, rng=None):
    """六面盒，skip 里的面不要：b 底 t 顶 f 前(-y) k 后 l 左 r 右。"""
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    F = [f for q, f in (("b", (0, 2, 3, 1)), ("t", (4, 5, 7, 6)), ("f", (0, 1, 5, 4)), ("r", (1, 3, 7, 5)), ("k", (3, 2, 6, 7)), ("l", (2, 0, 4, 6))) if q not in skip]
    p = K.Piece(V, F, np.full(len(F), wear))
    used = sorted({i for f in F for i in f})
    if len(used) < 8:
        mp = {v: i for i, v in enumerate(used)}
        p = K.Piece(p.V[used], [tuple(mp[i] for i in f) for f in F], p.wear)
    return grain(p.box_uv(rng), x1 - x0, y1 - y0, z1 - z0)


def grain(p, dx, dy, dz):
    """贴图的木纹沿 u；立着的件把 uv 对调，木纹才顺着高走。"""
    if dz > 1.3 * max(dx, dy):
        p.uv = p.uv[:, ::-1].copy()
    return p


def cbox(rng, x0, x1, y0, y1, z0, z1, b=0.02, jit=0.004, wear=0.7):
    """倒角方块，12 条棱各一道窄面带磨损，44 个三角。"""
    b = min(b, 0.3 * min(x1 - x0, y1 - y0, z1 - z0))
    c, h = A3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), A3((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    V, idx = [], {}
    for s in [(a, d, e) for a in (-1, 1) for d in (-1, 1) for e in (-1, 1)]:
        o = rng.normal(0, jit, 3)
        for ax in range(3):
            q = h - b
            q[ax] = h[ax]
            idx[s, ax] = len(V)
            V.append(c + np.array(s) * q + o)
    V, F, we = np.array(V), [], []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3

        def s3(a, d, e):
            q = [0, 0, 0]
            q[ax], q[u], q[v] = a, d, e
            return tuple(q)
        for a in (-1, 1):
            F.append([idx[s3(a, d, e), ax] for d, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            we.append(0.0)
        for d in (-1, 1):                                                              # 沿 ax 方向的四条棱
            for e in (-1, 1):
                F.append([idx[s3(-1, d, e), u], idx[s3(1, d, e), u], idx[s3(1, d, e), v], idx[s3(-1, d, e), v]])
                we.append(wear * rng.uniform(0.4, 1.0))
    for s in [(a, d, e) for a in (-1, 1) for d in (-1, 1) for e in (-1, 1)]:
        F.append([idx[s, 0], idx[s, 1], idx[s, 2]])
        we.append(wear * 0.7)
    F = [tuple(f) if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]), V[f].mean(0) - c) > 0 else tuple(f[::-1]) for f in F]
    return grain(K.Piece(V, F, we).box_uv(rng), x1 - x0, y1 - y0, z1 - z0)


def beam(a, p0, p1, w, t, mat="wood", col="#8A6E52", up=(0, 0, 1), j=0.04, segs=1, bevel=0.012, warp=0.002, chip=0.004, **kw):
    """从 p0 到 p1 的方料：宽 w 横放，厚 t 朝 up。带倒角磨损，每段 16 面 + 两端。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    a.put(K.plank(a.rng, L, w, t, bevel=bevel, segs=segs, warp=warp, chip=chip).turn(K.frame(p1 - p0, up)).move(*p0), mat, col, j, **kw)


def bar(a, p0, p1, w, t=None, mat="trim", col=DARK, up=(0, 0, 1), j=0.02, caps=True, wear=0.25, **kw):
    """不倒角的细杆，8–12 个三角。"""
    p0, p1 = A3(*p0), A3(*p1)
    L, t = float(np.linalg.norm(p1 - p0)), t or w
    a.put(box(0, L, -w / 2, w / 2, -t / 2, t / 2, "" if caps else "lr", wear, a.rng).turn(K.frame(p1 - p0, up)).move(*p0), mat, col, j, **kw)


def rod(a, pts, r, mat="trim", col=STEEL, sides=5, caps=False, j=0.02, **kw):
    a.put(K.tube(pts, r, sides, caps=caps), mat, col, j, smooth=True, **kw)


def quad(p0, p1, p2, p3, uv=None):
    return K.Piece([p0, p1, p2, p3], [(0, 1, 2, 3)], None, np.asarray(uv if uv is not None else [(0, 0), (1, 0), (1, 1), (0, 1)], float))


def poly(pts, d=(0, 0, 0)):
    """平面多边形，UV 按朝向投影。"""
    return K.Piece(np.asarray(pts, float) + np.asarray(d, float), [tuple(range(len(pts)))]).box_uv()


def disc(c, r, n=10, axis="y", ry=None):
    t = np.arange(n) * TAU / n
    x, z = r * np.cos(t), (ry or r) * np.sin(t)
    V = np.stack([c[0] + x, np.full(n, c[1]), c[2] + z], 1) if axis == "y" else np.stack([np.full(n, c[0]), c[1] + x, c[2] + z], 1) if axis == "x" else np.stack([c[0] + x, c[1] + z, np.full(n, c[2])], 1)
    p = K.Piece(V, [tuple(range(n))])
    return p.box_uv()


def glass_uv(cell, a=0.0, b=1.0, lo=0.0, hi=1.0, m=0.0075):
    i, j = CELL[cell]
    x0, y0, s = i * 0.25 + m, j * 0.25 + m, 0.25 - 2 * m
    return [(x0 + a * s, y0 + lo * s), (x0 + b * s, y0 + lo * s), (x0 + b * s, y0 + hi * s), (x0 + a * s, y0 + hi * s)]


def sign_uv(n, a=0.0, b=1.0, lo=0.0, hi=1.0, m=0.012):
    x0, y0, x1, y1 = SIGN[n]
    x0, y0, x1, y1 = x0 + m, y0 + m, x1 - m, y1 - m
    return [(x0 + a * (x1 - x0), y0 + lo * (y1 - y0)), (x0 + b * (x1 - x0), y0 + lo * (y1 - y0)), (x0 + b * (x1 - x0), y0 + hi * (y1 - y0)), (x0 + a * (x1 - x0), y0 + hi * (y1 - y0))]


def picture(a, n, x0, x1, z0, z1, y, mat="sign", back=False, **uv):
    """把招牌图集里的一块贴在竖直面上，朝 -y（back=True 朝 +y）。"""
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    a.put(quad(*(P if not back else [P[1], P[0], P[3], P[2]]), sign_uv(n, **uv)), mat, "#FFFFFF", 0)


# ============================================================================ 墙
def cuts(a, b, step, pts=()):
    """[a, b] 里插入必经点，再把长段按 step 等分。"""
    q = sorted({round(v, 4) for v in [a, b, *pts] if a - 1e-6 <= v <= b + 1e-6})
    out = [q[0]]
    for s, e in zip(q[:-1], q[1:]):
        n = max(1, int(math.ceil((e - s) / step - 0.35)))
        out += list(s + (e - s) * (np.arange(1, n + 1) / n))
    return np.array(out)


def wall(a, L, z0, z1, col, holes=(), mat="wall", step=1.25, y=0.0, x0=0.0, dirt=True, eave=True, zpts=()):
    """一面墙：沿 x 从 x0 到 L，朝 -y，挖掉 holes=[(x, z, w, h)]。墙脚发潮、檐下压暗用顶点色和遮蔽。"""
    H = [(h[0], h[0] + h[2], h[1], h[1] + h[3]) for h in holes]
    xs = cuts(x0, L, step, [v for h in H for v in h[:2]])
    zp = [v for h in H for v in h[2:]] + ([z1 - 0.30] if eave and z1 - z0 > 1.2 else []) + ([z0 + 0.45] if dirt and z1 - z0 > 1.2 else []) + list(zpts)
    zs = cuts(z0, z1, step, zp)
    X_, Z = np.meshgrid(xs, zs)
    V = np.stack([X_.ravel(), np.full(X_.size, y), Z.ravel()], 1)
    n, F = len(xs), []
    for j in range(len(zs) - 1):
        for i in range(n - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in H):
                continue
            F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
    use = np.unique([i for f in F for i in f])
    mp = np.full(len(V), -1)
    mp[use] = np.arange(len(use))
    V = V[use]
    k = np.ones(len(V)) + a.rng.normal(0, 0.010, len(V))
    if dirt:
        k -= 0.13 * np.clip(1 - (V[:, 2] - z0) / 0.45, 0, 1)
    p = K.Piece(V, [tuple(int(mp[i]) for i in f) for f in F]).box_uv(a.rng)
    if mat == "corr":
        p.uv = np.array([V[int(mp[i])][[0, 2]] for f in F for i in f])
    edge = lambda q, vals: np.min(np.abs(q[:, None] - np.array(vals)[None, :]), 1) < 1e-3
    og = np.where(edge(V[:, 0], [x0, L]), 0.12, 0.45)
    if H:
        og = np.where(edge(V[:, 0], [v for h in H for v in h[:2]]) | edge(V[:, 2], [v for h in H for v in h[2:]]), np.minimum(og, 0.16), og)
    if eave:
        og = np.where(edge(V[:, 2], [z1]), 0.75, og)
    a.put(p, mat, col, 0.0, k=k, occ=og)


def gable(a, L, z, tan, col, mat="wall", y=0.0, n=6, ridge=0.5):
    """山墙三角：底边 z，坡度 tan。"""
    x = np.linspace(0, L, n + 1)
    top = z + np.minimum(x / ridge, (L - x) / (1 - ridge)) * 0.5 * tan if ridge == 0.5 else z + np.minimum(x * tan, 1e9)
    V = np.concatenate([np.stack([x, 0 * x + y, 0 * x + z], 1), np.stack([x, 0 * x + y, top], 1)])
    F = []
    for i in range(n):
        f = [i, i + 1, n + 2 + i, n + 1 + i]
        if top[i] - z < 1e-6:
            f = [i, i + 1, n + 2 + i]
        elif top[i + 1] - z < 1e-6:
            f = [i, i + 1, n + 1 + i]
        F.append(tuple(f))
    p = K.Piece(V, F).box_uv(a.rng)
    if mat == "corr":
        p.uv = np.array([V[i][[0, 2]] for f in F for i in f])
    a.put(p, mat, col, 0.0, occ=0.35)


def sides(x0, x1, y0, y1):
    """矩形占地四面墙的局部坐标：前、右、后、左 → (位移, 转角, 长)。"""
    return dict(F=((x0, y0, 0), 0.0, x1 - x0), R=((x1, y0, 0), pi / 2, y1 - y0), B=((x1, y1, 0), pi, x1 - x0), L=((x0, y1, 0), -pi / 2, y1 - y0))


# ---------------------------------------------------------------------------- 窗与门
DAY = ("lace", "drape", "blind", "sky", "plant", "warm", "sage", "lace", "drape", "sky")


def window(a, x, z, w, h, cell=None, lit=None, frame="#D9D8D2", panes=2, sill=True, hood=None, rail=None, shut=0, shutcol="#C9C3B4", mid=False, lat=False, d=0.055, lite=False):
    """铝合金推拉窗：外框凸出墙面，两扇玻璃一前一后。lit 决定夜里亮不亮；lite 用于楼房，省掉窗台和内框。"""
    r = a.rng
    cell = cell or DAY[int(r.integers(len(DAY)))]
    lit = r.random() < 0.55 if lit is None else lit
    f = min(0.055, 0.09 * w)
    a.put(quad((x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h), glass_uv(cell)) if panes == 1 or lite else
          K.Piece([(x, d + 0.012, z), (x + w / 2, d + 0.012, z), (x + w / 2, d + 0.012, z + h), (x, d + 0.012, z + h), (x + w / 2, d - 0.012, z), (x + w, d - 0.012, z), (x + w, d - 0.012, z + h), (x + w / 2, d - 0.012, z + h)],
                  [(0, 1, 2, 3), (4, 5, 6, 7)], None, np.array(glass_uv(cell, 0, 0.5) + glass_uv(cell, 0.5, 1))), "glass" if lit else "pane", "#FFFFFF", 0.03)
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d + 0.012, z), (x + w, d + 0.012, z), (x + w, d + 0.012, z + h), (x, d + 0.012, z + h)]
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "trim", frame, 0, k=np.full(8, 0.72))
    out = 0.028
    for q in ((x - f, x + w + f, z + h, z + h + f), (x - f, x, z, z + h), (x + w, x + w + f, z, z + h)) + (() if sill and not lite else ((x - f, x + w + f, z - f, z),)):
        a.put(box(q[0], q[1], -out, 0.0, q[2], q[3], "k", 0.45), "trim", frame, 0.02)
    if panes > 1:
        for i in range(1, panes):
            u = x + w * i / panes
            a.put(box(u - 0.028, u + 0.028, d - 0.034, d - 0.008, z, z + h, "ktb", 0.35), "trim", frame, 0.02)
    if mid:
        a.put(box(x, x + w, d - 0.034, d - 0.010, z + h * 0.42, z + h * 0.42 + 0.05, "klr", 0.35), "trim", frame, 0.02)
    if sill and not lite:
        a.put(cbox(r, x - f - 0.03, x + w + f + 0.03, -0.075, 0.01, z - 0.06, z, 0.012), "trim", frame, 0.02)
    if lat:
        for u in np.arange(x + 0.09, x + w - 0.04, 0.15):
            bar(a, (u, -0.02, z), (u, -0.02, z + h), 0.028, 0.022, "wood", "#6B4E38", up=(0, -1, 0), caps=False)
    if hood:                                                                            # 窗上一道小雨披
        P = [(x - 0.14, 0, z + h + 0.20), (x + w + 0.14, 0, z + h + 0.20), (x + w + 0.14, -0.40, z + h + 0.10), (x - 0.14, -0.40, z + h + 0.10)]
        a.put(slab(P, 0.035), "trim", hood, 0.03)
    if rail:
        for zz in (0.12, 0.30, 0.48):
            bar(a, (x - 0.04, -0.16, z + zz), (x + w + 0.04, -0.16, z + zz), 0.024, None, "trim", rail)
        for u in (x - 0.04, x + w / 2, x + w + 0.04):
            bar(a, (u, -0.16, z + 0.02), (u, -0.16, z + 0.50), 0.024, None, "trim", rail, up=(0, 1, 0))
            bar(a, (u, -0.16, z + 0.12), (u, 0.0, z + 0.12), 0.022, None, "trim", rail)
    if shut:                                                                            # 雨户收纳箱
        ww = w * 0.46
        q = x - f - ww if shut < 0 else x + w + f
        a.put(cbox(r, q, q + ww, -0.11, 0.01, z - 0.05, z + h + 0.05, 0.015), "trim", shutcol, 0.02)
        for i in (1, 2, 3):
            a.put(box(q + 0.05, q + ww - 0.05, -0.119, -0.105, z + h * i / 4 - 0.012, z + h * i / 4 + 0.012, "k"), "trim", shutcol, 0, k=np.full(8, 0.80))


def slab(P, t):
    """四点薄板，P 为上表面（逆时针看向上），向下加厚 t，前沿和侧边带磨损。"""
    P = np.asarray(P, float)
    V = np.concatenate([P, P - [0, 0, t]])
    F = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)]
    p = K.Piece(V, F, [0, 0, .7, .7, .7, .7])
    n = np.cross(P[1] - P[0], P[2] - P[0])
    if n[2] < 0:
        p.F = [f[::-1] for f in p.F]
    return p.box_uv()


def door(a, x, w=0.95, h=2.10, z=0.0, col="#7A5A42", glass="slats", lit=True, frame="#8E8A82", hinge=1, d=0.09):
    """平开门：门套、门扇、一条竖玻璃、拉手。"""
    r = a.rng
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h)]
    a.put(K.Piece(V, [(4, 5, 6, 7)]).box_uv(), "wood", col, 0.03)
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "trim", frame, 0, k=np.full(8, 0.7))
    for q in ((x - 0.07, x + w + 0.07, z + h, z + h + 0.08), (x - 0.07, x, z, z + h), (x + w, x + w + 0.07, z, z + h)):
        a.put(box(q[0], q[1], -0.035, 0.0, q[2], q[3], "k", 0.4), "trim", frame, 0.02)
    if glass:
        gx = x + (w * 0.58 if hinge > 0 else w * 0.18)
        a.put(quad((gx, d - 0.012, z + 0.35), (gx + w * 0.24, d - 0.012, z + 0.35), (gx + w * 0.24, d - 0.012, z + h - 0.28), (gx, d - 0.012, z + h - 0.28), glass_uv(glass, 0.1, 0.4)), "glass" if lit else "pane", "#FFFFFF", 0)
    hx = x + (0.12 if hinge > 0 else w - 0.12)
    bar(a, (hx, d - 0.05, z + 0.85), (hx, d - 0.05, z + 1.25), 0.03, None, "trim", "#C9C4B6", up=(0, 1, 0))


def lattice_door(a, x, w, h, z=0.0, col="#7C5A40", cell="slats", lit=True, panes=2, d=0.08, bars=7):
    """木格栅推拉门：木框 + 竖棂，后面是磨砂玻璃。"""
    for i in range(panes):
        x0, pw, dd = x + w * i / panes, w / panes, d - 0.025 * (i % 2)
        a.put(quad((x0, dd, z), (x0 + pw, dd, z), (x0 + pw, dd, z + h), (x0, dd, z + h), glass_uv(cell, 0, 1)), "glass" if lit else "pane", "#FFFFFF", 0)
        for q in ((x0, x0 + 0.06, z, z + h), (x0 + pw - 0.06, x0 + pw, z, z + h), (x0 + 0.06, x0 + pw - 0.06, z, z + 0.32), (x0 + 0.06, x0 + pw - 0.06, z + h - 0.07, z + h), (x0 + 0.06, x0 + pw - 0.06, z + h * 0.58, z + h * 0.58 + 0.04)):
            a.put(box(q[0], q[1], dd - 0.035, dd, q[2], q[3], "k", 0.35, a.rng), "wood", col, 0.03)
        for u in np.linspace(x0 + 0.06, x0 + pw - 0.06, bars + 2)[1:-1]:
            a.put(box(u - 0.011, u + 0.011, dd - 0.026, dd - 0.004, z + 0.32, z + h - 0.07, "ktb", 0.2), "wood", col, 0.03)
    for q in ((x - 0.09, x + w + 0.09, z + h, z + h + 0.12), (x - 0.09, x, z, z + h), (x + w, x + w + 0.09, z, z + h)):
        a.put(cbox(a.rng, q[0], q[1], -0.05, d, q[2], q[3], 0.012), "wood", col, 0.03)


# ---------------------------------------------------------------------------- 屋顶
def slope(a, o, u, up, W, S, col, lo=None, hi=None, nu=8, e=0.30, th=0.052, mat="tile", tone=0.05, curve=0.0, patch=0.10, seed_uv=None):
    """一面坡，按瓦层做成一级压一级的台阶；贴图里画的瓦缝和台阶对齐。
    o 檐口左端、u 沿檐口、up 顺坡向上（单位向量）；lo(q)、hi(q) 是坡高 q 处的左右边界（四坡、歇山用）。curve 为正时坡面中段微凹。"""
    r, u, up = a.rng, unit(A3(*u)), unit(A3(*up))
    n = np.cross(u, up)
    lo, hi = lo or (lambda q: 0.0), hi or (lambda q: W)
    rows, o = int(math.ceil(S / e - 0.05)), A3(*o)
    uo, vo = (r.integers(0, 8) * 0.30, r.integers(0, 8) * 0.30) if seed_uv is None else seed_uv
    f1, f2 = r.uniform(0, 6, 2)
    V, F, uv, k, we = [], [], [], [], []
    for j in range(rows):
        q0, q1 = j * e, S if j == rows - 1 else (j + 1) * e
        a0, b0, a1, b1 = lo(q0 + 1e-6), hi(q0 + 1e-6), lo(q1 - 1e-6), hi(q1 - 1e-6)
        if b0 - a0 < 0.02:
            break
        m = max(1, min(nu, int(math.ceil((b0 - a0) / 0.75))))
        t = np.linspace(0, 1, m + 1)
        t[1:-1] += r.normal(0, 0.10 / m, m - 1)
        wob = r.normal(0, 0.006, m + 1)
        bz = lambda q: -curve * sin(pi * min(q / S, 1.0))
        rowk = 1 + r.normal(0, tone * 0.6)
        at_ = len(V)
        for q, a_, b_, lift, kk in ((q0, a0, b0, th + wob, 1.02), (q1, a1, max(b1, a1), 0.012 + 0 * wob, 0.97), (q0, a0, b0, (0.004 if j else -0.05) + 0 * wob, 0.62)):
            x = a_ + (b_ - a_) * t
            V += list(o + x[:, None] * u + q * up + (lift + bz(q))[:, None] * n)
            pt = 1 + patch * np.sin(x * 0.9 + f1 + q * 0.7) * np.sin(q * 1.3 + f2)                     # 成片的新旧瓦
            k += list(kk * rowk * pt * (1 + r.normal(0, tone * 0.5, m + 1)))
        for i in range(m):
            A, B_, C = at_, at_ + m + 1, at_ + 2 * (m + 1)
            F += [(A + i, A + i + 1, B_ + i + 1, B_ + i), (C + i, C + i + 1, A + i + 1, A + i)]
            we += [0.0, 0.5]
            xl, xu = a0 + (b0 - a0) * t, a1 + (max(b1, a1) - a1) * t
            uv += [(xl[i] + uo, q0 + vo), (xl[i + 1] + uo, q0 + vo), (xu[i + 1] + uo, q1 + vo), (xu[i] + uo, q1 + vo)]
            uv += [(xl[i] + uo, q0 + vo - 0.026), (xl[i + 1] + uo, q0 + vo - 0.026), (xl[i + 1] + uo, q0 + vo + 0.012), (xl[i] + uo, q0 + vo + 0.012)]
    a.put(K.Piece(np.array(V), F, we, np.array(uv)), mat, col, 0.0, k=np.array(k), occ=0.30)


def eave_tiles(a, o, u, up, W, col, pitch=0.30, r=0.058):
    """檐口一排瓦当：一块弧边垂瓦 + 一个圆头。"""
    u, up = unit(A3(*u)), unit(A3(*up))
    n, o, m = np.cross(u, up), A3(*o), int(round(W / pitch))
    out = np.cross(u, A3(0, 0, 1))
    V, F, k = [], [], []
    z = A3(0, 0, 1)
    for i in range(m):
        c = o + (i + 0.5) * W / m * u + 0.03 * out + 0.04 * n
        w, b = W / m / 2, len(V)
        V += [c - w * u, c + w * u, c + w * u - 0.075 * z, c + 0.35 * w * u - 0.115 * z, c - 0.35 * w * u - 0.115 * z, c - w * u - 0.075 * z]
        k += [0.95, 0.95, 0.74, 0.70, 0.70, 0.74]
        F.append((b, b + 5, b + 4, b + 3, b + 2, b + 1)[::-1])
        cc, b = c - 0.78 * w * u + 0.025 * out + 0.018 * z, len(V)
        t = np.arange(6) * TAU / 6 + 0.5
        V += [cc + r * (math.cos(q) * u + math.sin(q) * z) for q in t]
        F.append(tuple(range(b, b + 6)))
        k += [1.12] * 6
    V = np.array(V)
    F = [f if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), out) > 0 else f[::-1] for f in F]
    a.put(K.Piece(V, F, [0.2 if len(f) > 0 and i % 2 else 0.0 for i, f in enumerate(F)], np.array([(V[i] @ u % 0.2 + 0.07, 0.10 + (V[i] @ z) % 0.12) for f in F for i in f])), "tile", col, 0.0, k=np.array(k))


def ridge(a, p0, p1, col, r=0.095, h=0.13, w=0.20, step=0.70, ends=(True, True), sag=0.0):
    """瓦脊：两层熨斗瓦垫底，上面一节节扣脊瓦；两头可带鬼瓦。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    n = max(2, int(L / step))
    t = np.linspace(0, 1, n + 1)
    P = p0 + (p1 - p0) * t[:, None] - np.outer(sag * np.sin(pi * t), [0, 0, 1])
    s = unit(np.cross([0, 0, 1], d))
    z = unit(np.cross(d, s))
    V, F, uv = [], [], []
    ring = [(w / 2 + 0.03, -0.05), (w / 2 + 0.02, h * 0.45), (w / 2 - 0.02, h * 0.5), (w / 2 - 0.03, h)]
    ring = ring + [(-x, y) for x, y in ring[::-1]]
    m = len(ring)
    for i, q in enumerate(P):
        V += [q + x * s + y * z for x, y in ring]
    for i in range(n):
        for j in range(m - 1):
            F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j)[::-1])
            uv += [((i + 1) * L / n, 0.06 + j * 0.03), ((i + 1) * L / n, 0.09 + j * 0.03), (i * L / n, 0.09 + j * 0.03), (i * L / n, 0.06 + j * 0.03)]
    V = np.array(V)
    p = K.Piece(V, F, np.tile([0.0, 0.5, 0.1, 0.0, 0.1, 0.5, 0.0], n), np.array(uv))
    f = p.F[0]
    if np.dot(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]), s) < 0:
        p.F, p.uv = [q[::-1] for q in p.F], np.concatenate([np.array(uv[4 * i:4 * i + 4])[::-1] for i in range(len(F))])
    a.put(p, "tile", col, 0.0, k=np.tile(np.array([.7, .8, .95, .8, .8, .95, .8, .7]), n + 1))
    Q, R_ = [], []                                                                      # 扣脊瓦：每节后端大、前端收
    for i in range(n):
        for tt, rr in ((0.0, r * 1.06), (0.94, r * 0.92)):
            Q.append(P[i] + (P[i + 1] - P[i]) * tt + (h + r * 0.25) * z)
            R_.append(rr)
    Q.append(P[-1] + (h + r * 0.25) * z)
    R_.append(r)
    a.put(K.tube(Q, R_, 5, up=tuple(s)), "tile", col, 0.0, k=np.repeat(a.rng.normal(0.98, 0.05, len(Q)), 5), smooth=True, occ=0.4)
    for on, q, dd in ((ends[0], P[0], -d), (ends[1], P[-1], d)):
        if on:
            R = np.stack([s, dd, z], 1) if np.dot(np.cross(s, dd), z) > 0 else np.stack([-s, dd, z], 1)
            with a.at(q + dd * 0.05, R=R):
                k = w / 0.20
                a.put(cbox(a.rng, -0.15 * k, 0.15 * k, -0.05, 0.05, -0.08, h + 0.05, 0.02), "tile", col, 0.02)
                a.put(cbox(a.rng, -0.095 * k, 0.095 * k, -0.045, 0.055, h + 0.03, h + 0.20 * k, 0.03), "tile", col, 0.02)


def soffit(a, x0, x1, y0, y1, ov, z, col="#E3DED0", mat="trim", fascia="#6E5A4A", t=0.17, gutter="#8A857B", ox=None, drop=0.02):
    """四面出檐：底板 + 封檐板 + 檐沟。x0..y1 是墙，ov 是出檐，z 是封檐板上沿。"""
    ox = ov if ox is None else ox
    X0, X1, Y0, Y1, zb = x0 - ox, x1 + ox, y0 - ov, y1 + ov, z - t + drop
    n = 4
    for p, q, s_, e in (((x0, y0), (x1, y0), (X1, Y0), (X0, Y0)), ((x1, y0), (x1, y1), (X1, Y1), (X1, Y0)), ((x1, y1), (x0, y1), (X0, Y1), (X1, Y1)), ((x0, y1), (x0, y0), (X0, Y0), (X0, Y1))):
        L0, L1, W0, W1 = A3(*p, zb), A3(*q, zb), A3(*e, zb), A3(*s_, zb)
        tt = np.linspace(0, 1, n + 1)[:, None]
        V = np.concatenate([L0 + (L1 - L0) * tt, W0 + (W1 - W0) * tt])
        a.put(K.Piece(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]).box_uv(a.rng), mat, col, 0.0)
    for p, q in (((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0))):
        beam(a, (*p, z - t / 2), (*q, z - t / 2), 0.045, t, "wood", fascia, segs=3)
        if gutter:
            d = unit(A3(*q, 0) - A3(*p, 0))
            o = np.cross(d, A3(0, 0, 1)) * 0.085
            rod(a, [A3(*p, z - 0.05) + o, (A3(*p, z - 0.055) + A3(*q, z - 0.055)) / 2 + o, A3(*q, z - 0.05) + o], 0.055, "trim", gutter, 5, True)


def pipe(a, x, y, z0, z1, col="#8A857B", r=0.036):
    rod(a, [(x, y, z0), (x, y, z1)], r, "trim", col, 5)
    for z in np.arange(z0 + 0.6, z1, 1.6):
        a.put(box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z, z + 0.05, "", 0.3), "trim", col, 0.03)


def hip_roof(a, x0, x1, y0, y1, ov, z, tan, col, nu=9, curve=0.03, tiles=True, sag=0.0, soff=True, **kw):
    """四坡顶。z 是檐口瓦面高度；返回 (脊高, 脊左端 x, 脊右端 x)。"""
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    c = 1 / math.hypot(1, tan)
    run = (Y1 - Y0) / 2
    S, zr = run / c, z + run * tan
    ym = (Y0 + Y1) / 2
    W, D = X1 - X0, Y1 - Y0
    for o, u, d, L in (((X0, Y0, z), (1, 0, 0), (0, 1, 0), W), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0), W), ((X1, Y0, z), (0, 1, 0), (-1, 0, 0), D), ((X0, Y1, z), (0, -1, 0), (1, 0, 0), D)):
        up = unit(A3(*d) + A3(0, 0, tan))
        slope(a, o, u, up, L, S, col, lambda q: q * c, lambda q, L=L: L - q * c, nu=nu if L == W else max(4, int(nu * D / W)), curve=curve)
        if tiles:
            eave_tiles(a, o, u, up, L, col)
    if W - D > 0.3:
        ridge(a, (X0 + run, ym, zr), (X1 - run, ym, zr), col, sag=sag)
    for sx, X_ in ((1, X0), (-1, X1)):
        for sy, Y_ in ((1, Y0), (-1, Y1)):
            ridge(a, (X_ + sx * run * 0.985, Y_ + sy * run * 0.985, zr - 0.02), (X_ + sx * 0.06, Y_ + sy * 0.06, z + 0.05), col, 0.075, 0.085, 0.16, 0.75, ends=(False, True))
    if soff:
        soffit(a, x0, x1, y0, y1, ov, z, **kw)
    return zr, X0 + run, X1 - run


def gable_roof(a, x0, x1, y0, y1, ov, ox, z, tan, col, nu=9, mat="tile", board="#6E5A4A", soff="#E3DED0", gutter="#8A857B", curve=0.0, sag=0.03, ym=None, e=0.30, barge=True):
    """双坡顶，脊沿 x。z 是檐口瓦面高度，ov 前后出檐，ox 两侧出山。返回脊高。"""
    X0, X1, Y0, Y1 = x0 - ox, x1 + ox, y0 - ov, y1 + ov
    ym = (Y0 + Y1) / 2 if ym is None else ym
    c, zr = 1 / math.hypot(1, tan), z + (ym - Y0) * tan
    for o, u, d, run in (((X0, Y0, z), (1, 0, 0), (0, 1, 0), ym - Y0), ((X1, Y1, zr - (Y1 - ym) * tan), (-1, 0, 0), (0, -1, 0), Y1 - ym)):
        up = unit(A3(*d) + A3(0, 0, tan))
        if mat == "tile":
            slope(a, o, u, up, X1 - X0, run / c, col, nu=nu, curve=curve, e=e)
            eave_tiles(a, o, u, up, X1 - X0, col)
        else:
            sheetroof(a, o, u, up, X1 - X0, run / c, col, mat, nu)
        dn = -np.cross(A3(*u), up) * 0.14                                               # 望板：檐下看得见的底面
        o_, u_ = A3(*o) + dn, A3(*u)
        q = [o_, o_ + u_ * (X1 - X0), o_ + u_ * (X1 - X0) + up * run / c, o_ + up * run / c]
        a.put(poly(q[::-1]), "trim", soff, 0.0)
        beam(a, A3(*o) + [0, 0, -0.08], A3(*o) + A3(*u) * (X1 - X0) + [0, 0, -0.08], 0.045, 0.16, "wood", board, segs=3)
        if gutter:
            g = np.cross(A3(*u), A3(0, 0, 1)) * 0.09 + [0, 0, -0.04]
            rod(a, [A3(*o) + g, A3(*o) + A3(*u) * (X1 - X0) + g], 0.055, "trim", gutter, 5, True)
        if barge:
            for x in (0.02, X1 - X0 - 0.02):
                p = A3(*o) + A3(*u) * x
                beam(a, p + [0, 0, -0.055], p + up * run / c + [0, 0, -0.055], 0.05, 0.20, "wood", board, up=np.cross(A3(*u), up), segs=2)
                if mat == "tile":
                    rod(a, [p + up * 0.02 + [0, 0, 0.075], p + up * run / c * 0.5 + [0, 0, 0.075 - curve], p + up * run / c + [0, 0, 0.075]], 0.062, "tile", col, 5, True)
    if mat == "tile":
        ridge(a, (X0 - 0.02, ym, zr), (X1 + 0.02, ym, zr), col, sag=sag)
    else:
        a.put(cbox(a.rng, X0 - 0.02, X1 + 0.02, ym - 0.14, ym + 0.14, zr - 0.03, zr + 0.06, 0.02), "trim", col, 0.02)
    return zr


def sheetroof(a, o, u, up, W, S, col, mat="corr", nu=6, nq=3, th=0.04):
    """金属板屋面：一整片带厚度，沿坡的棱来自贴图。"""
    u, up, o = unit(A3(*u)), unit(A3(*up)), A3(*o)
    n = np.cross(u, up)
    f = a.rng.uniform(0, 6)
    fn = lambda s, t: o + np.outer(s * W, u) + np.outer(t * S, up) + np.outer(th + 0.012 * np.sin(s * W * 1.1 + f) * np.sin(t * 3), n)
    p = K.sheet(fn, nu, nq, W, S)
    a.put(p, mat, col, 0.0, k=1 + a.rng.normal(0, 0.03, len(p.V)), occ=0.25)
    for q0, q1, w0, w1, m in ((0, 0, 0, W, nu), (0, S, W, W, nq), (S, S, W, 0, nu), (S, 0, 0, 0, nq)):      # 四周的板边，分段和板面一致，过 warp 后不裂缝
        t = np.linspace(0, 1, m + 1)[:, None]
        E = o + u * (w0 + (w1 - w0) * t) + up * (q0 + (q1 - q0) * t)
        a.put(K.Piece(np.concatenate([E - 0.07 * n, E + (th + 0.018) * n]), [(i, i + 1, m + 2 + i, m + 1 + i) for i in range(m)], np.full(m, 0.6)).box_uv(), "trim", col, 0.0, k=np.full(2 * m + 2, 0.82))


# ---------------------------------------------------------------------------- 配件
def ac(a, x, y, z, yaw=0.0, feet=True):
    """空调外机，出风口朝局部 -y。"""
    with a.at((x, y, z), yaw):
        h0 = 0.08 if feet else 0.0
        a.put(cbox(a.rng, -0.39, 0.39, -0.15, 0.15, h0, h0 + 0.58, 0.02), "trim", "#D9D6CB", 0.03)
        a.put(disc((-0.09, -0.156, h0 + 0.29), 0.215, 10), "trim", "#5B5F60", 0)
        for t in (0.0, pi / 3, -pi / 3):
            c, s = 0.20 * cos(t), 0.20 * sin(t)
            bar(a, (-0.09 - c, -0.162, h0 + 0.29 - s), (-0.09 + c, -0.162, h0 + 0.29 + s), 0.012, 0.030, "trim", "#C9C6BB", up=(0, -1, 0), caps=False)
        if feet:
            for q in (-0.28, 0.28):
                a.put(box(q - 0.04, q + 0.04, -0.16, 0.16, 0, 0.08, "tb"), "trim", "#8E8B84", 0)


def gas(a, x, y, z=0.0, n=2):
    """液化气瓶一对，靠墙。"""
    for i in range(n):
        p = K.lathe([(0.10, 0), (0.17, 0.05), (0.18, 0.12), (0.18, 0.92), (0.13, 1.06), (0.05, 1.10), (0.05, 1.20), (0.001, 1.21)], 8)
        a.put(p.move(x + i * 0.40, y, z), "trim", "#B4B7B4", 0.04, smooth=True)


def pot(a, x, y, z=0.0, r=0.15, h=0.24, col="#B96F4E", leaf=("#79AB54", "#8BBB5C", "#68994C"), n=26, tall=0.34, flower=None, sway=0.02):
    p = K.lathe([(r * 0.70, 0), (r * 0.98, h * 0.88), (r * 1.12, h * 0.88), (r * 1.10, h), (r * 0.86, h), (r * 0.80, h * 0.80), (0.001, h * 0.80)], 8, a.rng, 0.015)
    a.put(p.move(x, y, z), "trim", col, 0.05, smooth=True)
    bush(a, (x, y, z + h + tall * 0.36), (r * 1.15, r * 1.15, tall * 0.56), int(n * 1.5), leaf, 0.13, sway, flower)


def bush(a, c, rad, n, pal, size=0.12, sway=0.02, flower=None):
    """一团叶：叶片朝外散开，法线取整团走向，受光成片。"""
    r, c, rad = a.rng, A3(*c), A3(*rad)
    d = unit(r.normal(0, 1, (n, 3)) + [0, 0, 0.25])
    q = r.uniform(0.55, 1.0, n)
    for i in range(n):
        p = c + d[i] * rad * q[i]
        t = unit(d[i] + r.normal(0, 0.5, 3))
        s = unit(np.cross(t, r.normal(0, 1, 3)))
        L = size * r.uniform(0.7, 1.25)
        fl = flower is not None and i % 4 == 0
        V = [p - t * L * 0.5, p + s * L * 0.30, p + t * L * 0.6, p - s * L * 0.30]
        k = 0.95 + 0.50 * np.clip((d[i][2] + 0.6) / 1.6, 0, 1)
        a.put(K.Piece(V, [(0, 1, 2, 3)]), "plant", (flower if fl else pal[int(r.integers(len(pal)))]), 0.05, k=np.full(4, k if not fl else 1.0), sway=np.array([0.3, 0.8, 1.0, 0.8]) * sway, nrm=np.tile(unit(d[i] * [1, 1, 0.6] + [0, 0, 0.75]), (4, 1)))


def cloth(a, x, z, w, h, col, y=0.0, sway=0.05, shirt=False, mat="cloth", nu=3, nv=3, uv=None):
    """挂着的布：上沿固定，下沿随风。shirt 是短袖轮廓。"""
    f = a.rng.uniform(0, 6)
    if shirt:
        P = [(-.5, 1), (-.18, 1), (0, .93), (.18, 1), (.5, 1), (.72, .66), (.50, .56), (.42, .66), (.42, 0), (-.42, 0), (-.42, .66), (-.50, .56), (-.72, .66)]
        V = np.array([(x + px * w, y + 0.02 * sin(px * 5 + f), z - h + pz * h) for px, pz in P])
        p = K.Piece(V, [tuple(range(13))[::-1]]).box_uv(a.rng)
        a.put(p, mat, col, 0.03, sway=sway * np.array([(1 - pz) for _, pz in P]))
        return
    p = K.sheet(lambda s, t: np.stack([x + s * w, y + 0.035 * np.sin(s * 7 + f) * (1 - t) ** 0.6, z - h + t * h], 1), nu, nv, w, h)
    if uv:
        n, s, t = SIGN[uv], p.uv[:, 0] / w, p.uv[:, 1] / h
        p.uv = np.stack([n[0] + 0.02 + s * (n[2] - n[0] - 0.04), n[1] + 0.02 + t * (n[3] - n[1] - 0.04)], 1)
    t = (p.V[:, 2] - (z - h)) / h
    a.put(p, mat, col, 0.03 if not uv else 0, sway=sway * (1 - t))


def laundry(a, x0, x1, y, z, n=4, pal=("#F1EDE2", "#B9CDD8", "#E8C9C2", "#E4CD8E", "#C5D3B6"), sway=0.05):
    """一根晾衣竿，衣服和毛巾。"""
    rod(a, [(x0, y, z), (x1, y, z)], 0.017, "trim", "#C5C9C8", 5, True)
    r = a.rng
    xs = np.linspace(x0 + 0.25, x1 - 0.25, n + 1)
    for i in range(n):
        c, w = pal[int(r.integers(len(pal)))], (xs[i + 1] - xs[i])
        if r.random() < 0.5:
            cloth(a, (xs[i] + xs[i + 1]) / 2, z - 0.02, w * 0.62, 0.56, c, y, sway, shirt=True)
        else:
            cloth(a, xs[i] + w * 0.12, z, w * 0.72, r.uniform(0.45, 0.78), c, y, sway, nu=2, nv=2)


# ---------------------------------------------------------------------------- 标记、碰撞、可站面
def put_col(coll, name, i, at, x0, x1, y0, y1, z0, z1):
    me = bpy.data.meshes.new("COL")
    h = A3(x1 - x0, y1 - y0, z1 - z0) / 2
    V = [(sx * h[0], sy * h[1], sz * h[2]) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    me.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("COL_%s_%d" % (name, i), me)
    ob.location = (at[0] + (x0 + x1) / 2, at[1] + (y0 + y1) / 2, at[2] + (z0 + z1) / 2)
    coll.objects.link(ob)


def put_walk(coll, name, i, at, polys, warp=None):
    """polys：若干多边形顶点（房屋局部坐标），一律翻成朝上。"""
    V, F = [], []
    for P in polys:
        P = np.asarray(P, float)
        if warp:
            P = warp(P)
        if np.cross(P[1] - P[0], P[2] - P[0])[2] < 0:
            P = P[::-1]
        F.append(tuple(range(len(V), len(V) + len(P))))
        V += P.tolist()
    me = bpy.data.meshes.new("WALK")
    me.from_pydata(V, [], F)
    ob = bpy.data.objects.new("WALK_%s_%d" % (name, i), me)
    ob.location = at
    coll.objects.link(ob)


def mark(coll, name, p, yaw=0.0, **kw):
    e = bpy.data.objects.new("MARK_" + name, None)
    e.location, e.rotation_euler = p, (0, 0, yaw)
    for k, v in kw.items():
        e[k] = v
    coll.objects.link(e)


def hip_walk(x0, x1, y0, y1, ov, z, tan, up=0.10):
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    run = (Y1 - Y0) / 2
    ym, zr, z = (Y0 + Y1) / 2, z + run * tan + up, z + up
    a_, b_ = (X0 + run, ym, zr), (X1 - run, ym, zr)
    return [[(X0, Y0, z), (X1, Y0, z), b_, a_], [(X1, Y1, z), (X0, Y1, z), a_, b_], [(X1, Y0, z), (X1, Y1, z), b_], [(X0, Y1, z), (X0, Y0, z), a_]]


def gable_walk(x0, x1, y0, y1, ov, ox, z, tan, up=0.10, ym=None):
    X0, X1, Y0, Y1 = x0 - ox, x1 + ox, y0 - ov, y1 + ov
    ym = (Y0 + Y1) / 2 if ym is None else ym
    zr = z + (ym - Y0) * tan
    return [[(X0, Y0, z + up), (X1, Y0, z + up), (X1, ym, zr + up), (X0, ym, zr + up)], [(X1, Y1, zr - (Y1 - ym) * tan + up), (X0, Y1, zr - (Y1 - ym) * tan + up), (X0, ym, zr + up), (X1, ym, zr + up)]]


def flat_walk(x0, x1, y0, y1, z):
    return [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]


# ============================================================================ 尺寸与颜色（近景、远景共用）
# x0..y1 是墙身，z 是檐口瓦面（平屋顶为屋面）高度，tan 是坡度，ov / ox 是前后 / 两侧出檐
DIM = dict(
    HouseA=dict(x0=-4.1, x1=4.1, y0=-3.5, y1=3.5, z=5.55, tan=0.46, ov=0.62),
    HouseB=dict(x0=-3.8, x1=3.8, y0=-2.3, y1=3.5, yf=-3.5, z=5.25, tan=0.50, ov=0.60, ox=0.45, zp=2.72),
    HouseC=dict(x0=-5.4, x1=5.4, y0=-3.6, y1=3.6, z=2.92, tan=0.52, ov=0.85, hip=1.95),
    HouseD=dict(x0=-3.6, xm=1.3, x1=3.6, y0=-3.4, ym=-1.7, y1=3.4, z=6.25, zb=5.50, z2=5.35),
    ShopA=dict(x0=-3.3, x1=3.3, y0=-3.8, y1=3.8, z=3.70, tan=0.46, ov=0.45, ox=0.35),
    ShopB=dict(x0=-3.1, x1=3.1, y0=-4.4, y1=4.4, z=6.55, zf=7.45),
    Flat5=dict(x0=-12.7, xs=10.1, x1=12.7, y0=-3.3, y1=4.2, yb=-4.6, yc=5.6, fh=2.85, n=5, z=14.45),
    Flat8=dict(x0=-4.4, x1=4.4, y0=-5.5, y1=5.5, fh=2.95, n=8, z=24.0),
    Depot=dict(x0=-10.0, x1=10.0, y0=-6.0, y1=6.0, z=5.90, tan=0.20, ov=0.45, ox=0.40),
    Barnlet=dict(x0=-2.2, x1=2.2, y0=-1.7, y1=1.7, z=2.55, tan=0.55, ov=0.42, ox=0.35),
)
PAL = dict(
    HouseA=dict(wall="#E9E1CF", low="#D8CBB3", roof="#6C7C90"), HouseB=dict(wall="#E6D6B6", low="#8F6F54", roof="#6E5A50"), HouseC=dict(wall="#EDE7D8", low="#8A6C52", roof="#687A78"),
    HouseD=dict(wall="#EAE7DE", low="#C09A76", roof="#707B83"), ShopA=dict(wall="#DDC9A5", low="#8A6448", roof="#9C6654"), ShopB=dict(wall="#DAD8C8", low="#5F8F8C", roof="#7E9B91"),
    Flat5=dict(wall="#E1D3BD", low="#EFE8DA", roof="#BDB9AE"), Flat8=dict(wall="#DDC4AE", low="#EDE4D6", roof="#B9B5AB"), Depot=dict(wall="#E8DCBD", low="#8FA9AC", roof="#95A5AC"), Barnlet=dict(wall="#94765A", low="#7C624C", roof="#7D978B"))
SEED = {n: 11 + 7 * i for i, n in enumerate(DIM)}
PLACE = dict(HouseA=(-42, 0, 0), HouseB=(-28, 0, 0), HouseC=(-13, 0, 0), HouseD=(1, 0, 0), ShopA=(13, 0, 0), ShopB=(23, 0, 0), Barnlet=(33, 0, 0), Flat5=(-26, 26, 0), Flat8=(0, 26, 0), Depot=(22, 26, 0))


def face(a, side, z0, z1, col, items=(), mat="wall", **kw):
    """一面墙连同上面的门窗。side = sides() 里的一项；items 是字典列表，kind 缺省为窗。"""
    t, yaw, L = side
    with a.at(t, yaw):
        wall(a, L, z0, z1, col, [(i["x"], i["z"], i.get("w", 0.95), i["h"]) for i in items], mat, **kw)
        for i in items:
            i = dict(i)
            {"win": window, "door": door, "lattice": lattice_door}[i.pop("kind", "win")](a, **i)


def siding(a, L, z0, z1, col, holes=(), step=0.19, x0=0.0, vertical=False, mat="wood"):
    """木板墙：横的是一层压一层的雨淋板，竖的是一块块立板。避开门窗洞。"""
    r = a.rng
    if vertical:
        x = x0
        while x < L - 0.02:
            w = min(step * r.uniform(0.85, 1.2), L - x)
            w = L - x if L - x - w < 0.06 else w
            stop = [q for h in holes for q in (h[0], h[0] + h[2]) if x + 0.02 < q < x + w + 0.02]       # 板边对齐门窗洞
            w = min(stop) - x if stop else w
            seg = [(z0, z1)]
            for h in holes:
                if h[0] < x + w / 2 < h[0] + h[2]:
                    seg = [s for p, q in seg for s in ((p, min(q, h[1])), (max(p, h[1] + h[3]), q)) if s[1] - s[0] > 0.03]
            for p, q in seg:
                d = r.uniform(0.018, 0.036)
                P = box(x + 0.004, x + w - 0.004, -d, 0, p, q, "kbt", 0.0, r)
                P.uv = np.array([(P.V[i][2] + x * 3.1, P.V[i][0] + x * 0.7) for f in P.F for i in f])
                P.wear = np.array([0.0, 0.55, 0.55])
                a.put(P, mat, col, 0.07, occ=0.35)
            x += w
        return
    n = max(1, int(round((z1 - z0) / step)))
    h_ = (z1 - z0) / n
    for j in range(n):
        p, q, seg = z0 + j * h_, z0 + (j + 1) * h_, [(x0, L)]
        for h in holes:
            if h[1] < (p + q) / 2 < h[1] + h[3]:
                seg = [s for u, v in seg for s in ((u, min(v, h[0])), (max(u, h[0] + h[2]), v)) if s[1] - s[0] > 0.03]
        for u, v in seg:
            m = max(1, int((v - u) / 2.2))
            t = np.linspace(u, v, m + 1)
            o = r.normal(0, 0.003, m + 1)
            V = np.concatenate([np.stack([t, -0.038 + o, 0 * t + p], 1), np.stack([t, 0 * t - 0.012, 0 * t + q], 1), np.stack([t, 0 * t - 0.004, 0 * t + p], 1)])
            c = m + 1
            F = [f for i in range(m) for f in ((i, i + 1, c + i + 1, c + i), (2 * c + i, 2 * c + i + 1, i + 1, i))]
            uv = np.array([(V[i][0] + j * 0.73, V[i][2] + j * 0.31) for f in F for i in f])
            a.put(K.Piece(V, F, np.tile([0.0, 0.7], m), uv), mat, col, 0.06, occ=0.35)


def waist(a, L, z, holes, w, t, col, y=-0.02):
    """贴墙的横木条，遇到门窗洞断开。"""
    seg = [(0.0, L)]
    for h in holes:
        if h[1] < z < h[1] + h[3]:
            seg = [s for u, v in seg for s in ((u, min(v, h[0])), (max(u, h[0] + h[2]), v)) if s[1] - s[0] > 0.05]
    for u, v in seg:
        beam(a, (u, y, z), (v, y, z), w, t, "wood", col, segs=2 if v - u > 3 else 1)


def inner(a, x0, x1, y0, y1, z0, z1, col, sides_="frkl", mat="wall"):
    """女儿墙朝里的一面（墙是单面的，从屋顶上看要补上）。"""
    Q = dict(f=((x1, y0), (x0, y0)), r=((x1, y1), (x1, y0)), k=((x0, y1), (x1, y1)), l=((x0, y0), (x0, y1)))
    for q in sides_:
        (ax, ay), (bx, by) = Q[q]
        a.put(poly([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)]), mat, col, 0, occ=0.4)


def pent(a, x0, x1, y, depth, z, tan, col, board="#6E5A4A", soff="#D9D0BC", nu=8, gutter="#8A857B", ends=True, mat="tile"):
    """贴墙的单坡披檐，朝 -y。z 是檐口高度，y 是靠墙那条边。"""
    c = 1 / math.hypot(1, tan)
    up, W, S = unit(A3(0, 1, tan)), x1 - x0, depth / c
    o = A3(x0, y - depth, z)
    if mat == "tile":
        slope(a, o, (1, 0, 0), up, W, S, col, nu=nu)
        eave_tiles(a, o, (1, 0, 0), up, W, col)
    else:
        sheetroof(a, o, (1, 0, 0), up, W, S, col, mat, max(2, nu // 2), 1)
    zt = z + depth * tan
    a.put(poly([(x0, y - depth, z - 0.10), (x0, y, zt - 0.10), (x1, y, zt - 0.10), (x1, y - depth, z - 0.10)]), "trim", soff, 0)
    beam(a, (x0, y - depth, z - 0.07), (x1, y - depth, z - 0.07), 0.045, 0.14, "wood", board, segs=2)
    if ends:
        for x in (x0 + 0.02, x1 - 0.02):
            beam(a, (x, y - depth, z - 0.05), (x, y, zt - 0.05), 0.05, 0.16, "wood", board)
            if mat == "tile":
                rod(a, [(x, y - depth + 0.02, z + 0.07), (x, y, zt + 0.07)], 0.06, "tile", col, 5, True)
    a.put(cbox(a.rng, x0, x1, y - 0.10, y + 0.02, zt - 0.01, zt + 0.12, 0.02), mat if mat == "tile" else "trim", col, 0.02)
    if gutter:
        rod(a, [(x0, y - depth - 0.08, z - 0.03), (x1, y - depth - 0.08, z - 0.04)], 0.05, "trim", gutter, 5, True)


def balcony(a, x, w, z, depth=1.15, h=1.02, col="#E9E3D6", rail="#B9B7AE", bars=False, slabc=CONC, t=0.14):
    """阳台：底板 + 三面栏板（实板或竖杆）+ 扶手。x 沿墙、朝 -y。"""
    r = a.rng
    a.put(cbox(r, x, x + w, -depth, 0.0, z - t, z, 0.02), "trim", slabc, 0.02)
    if bars:
        for u in np.arange(x + 0.03, x + w, 0.17):
            bar(a, (u, -depth + 0.04, z), (u, -depth + 0.04, z + h), 0.022, None, "trim", rail, up=(0, 1, 0), caps=False)
        for u in (x + 0.03, x + w - 0.03):
            for v in np.arange(0.20, depth, 0.17):
                bar(a, (u, -v, z), (u, -v, z + h), 0.022, None, "trim", rail, up=(0, 1, 0), caps=False)
    else:
        for q in ((x, x + w, -depth, -depth + 0.07), (x, x + 0.07, -depth + 0.07, 0), (x + w - 0.07, x + w, -depth + 0.07, 0)):
            a.put(box(*q, z + 0.04, z + h, "", 0.15, r), "wall", col, 0.015, occ=0.25)
    beam(a, (x - 0.02, -depth + 0.035, z + h + 0.03), (x + w + 0.02, -depth + 0.035, z + h + 0.03), 0.10, 0.06, "trim", rail, segs=2)
    for u in (x + 0.03, x + w - 0.03):
        beam(a, (u, -depth, z + h + 0.03), (u, 0, z + h + 0.03), 0.09, 0.055, "trim", rail)


def plinth(a, x0, x1, y0, y1, h=0.36, col=CONC, d=0.04):
    a.put(cbox(a.rng, x0 - d, x1 + d, y0 - d, y1 + d, -0.25, h, 0.03), "trim", col, 0.02)


def corners(a, x0, x1, y0, y1, z0, z1, col, w=0.11, mat="trim"):
    for x in (x0, x1):
        for y in (y0, y1):
            s, t = 1 if x == x0 else -1, 1 if y == y0 else -1
            p = box(min(x - s * 0.02, x + s * w), max(x - s * 0.02, x + s * w), min(y - t * 0.02, y + t * w), max(y - t * 0.02, y + t * w), z0, z1, "bt", 0.35, a.rng)
            if mat == "wood":                                                            # 木纹顺着柱子
                p.uv = np.array([(p.V[i][2] + x, p.V[i][0] + p.V[i][1]) for f in p.F for i in f])
            a.put(p, mat, col, 0.02, occ=0.4)


def belt(a, x0, x1, y0, y1, z, col, h=0.16, d=0.035, mat="trim"):
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        o = np.cross(unit(A3(*q, 0) - A3(*p, 0)), A3(0, 0, 1)) * d * 0.4
        beam(a, A3(*p, z) + o, A3(*q, z) + o, d, h, mat, col, segs=2)


def awning(a, x0, x1, z, depth, drop, cols, n=10, y=0.0, val=0.22):
    """布雨棚：一条条色布，前沿垂一排弧边，跟着风轻动。"""
    w = (x1 - x0) / n
    for i in range(n):
        u0, u1, c = x0 + i * w, x0 + (i + 1) * w, cols[i % len(cols)]
        m = (u0 + u1) / 2
        V = [(u0, y, z), (u1, y, z), (u1, y - depth * 0.5, z - drop * 0.42), (u0, y - depth * 0.5, z - drop * 0.42), (u1, y - depth, z - drop), (u0, y - depth, z - drop),
             (u1, y - depth - 0.02, z - drop - val * 0.72), (m, y - depth - 0.02, z - drop - val), (u0, y - depth - 0.02, z - drop - val * 0.72)]
        a.put(K.Piece(V, [(3, 2, 1, 0), (5, 4, 2, 3), (8, 7, 6, 4, 5)]).box_uv(a.rng), "cloth", c, 0.02, sway=[0, 0, 0, 0, 0, 0, .025, .035, .025])
    for u in (x0, x1):
        rod(a, [(u, y, z - drop * 0.9), (u, y - depth + 0.02, z - drop - 0.02)], 0.018, "trim", STEEL)
    rod(a, [(x0, y - depth, z - drop - 0.01), (x1, y - depth, z - drop - 0.01)], 0.02, "trim", STEEL, 5, True)


def lightbox(a, x, y, pic, w=0.46, h=1.45, yaw=0.0):
    """立式灯箱：铁框、两面灯片、底座带轮。"""
    with a.at((x, y, 0), yaw):
        a.put(cbox(a.rng, -w / 2 - 0.03, w / 2 + 0.03, -0.16, 0.16, 0.05, 0.13, 0.015), "trim", DARK, 0)
        a.put(cbox(a.rng, -w / 2 - 0.02, w / 2 + 0.02, -0.11, 0.11, 0.13, 0.17 + h + 0.04, 0.015), "trim", "#8B8F8E", 0)
        picture(a, pic, -w / 2 + 0.01, w / 2 - 0.01, 0.18, 0.16 + h, -0.124, "signlit")
        picture(a, pic, -w / 2 + 0.01, w / 2 - 0.01, 0.18, 0.16 + h, 0.124, "signlit", back=True)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a.put(disc((sx * (w / 2 - 0.03), sy * 0.12, 0.035), 0.035, 6, "x"), "trim", "#3A3A3A", 0)


def banner(a, x, y, pic="nobori", col=None, h=2.1, w=0.52, sway=0.10):
    """竖旗：竹竿、一面布，下面压着底座。"""
    a.put(cbox(a.rng, x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0, 0.10, 0.02), "trim", "#8E8B84", 0)
    rod(a, [(x, y, 0.05), (x + 0.01, y, h + 0.12)], 0.016, "trim", "#D9D5C8")
    rod(a, [(x, y, h + 0.06), (x + w, y, h + 0.06)], 0.010, "trim", "#D9D5C8")
    f = a.rng.uniform(0, 6)
    hh = h - 0.75
    p = K.sheet(lambda s, t: np.stack([x + 0.02 + s * (w - 0.03), y + 0.05 * np.sin(s * 3 + t * 4 + f) * s, h + 0.04 - hh + t * hh], 1), 3, 6, 1, 1)
    n = SIGN[pic]
    s, t = p.uv[:, 0], p.uv[:, 1]
    p.uv = np.stack([n[0] + 0.015 + s * (n[2] - n[0] - 0.03), n[1] + 0.015 + t * (n[3] - n[1] - 0.03)], 1)
    a.put(p, "signcloth", "#FFFFFF", 0, sway=sway * np.clip((p.V[:, 0] - x) / w, 0, 1))


def crate(a, x, y, z, w=0.62, d=0.42, h=0.24, pic=None, col="#A98660", yaw=0.0, tilt=0.0):
    """木箱，上面可摆满货。"""
    with a.at((x, y, z), yaw):
        a.put(box(-w / 2, w / 2, -d / 2, d / 2, 0, h, "b" + ("t" if pic else ""), 0.3, a.rng), "wood", col, 0.05)
        if pic:
            a.put(quad((-w / 2, -d / 2, h - 0.02), (w / 2, -d / 2, h - 0.02), (w / 2, d / 2, h + 0.03 + tilt), (-w / 2, d / 2, h + 0.03 + tilt), sign_uv(pic, m=0.03)), "sign", "#FFFFFF", 0)


def meter(a, x, z=1.5):
    a.put(cbox(a.rng, x - 0.14, x + 0.14, -0.13, 0.0, z, z + 0.36, 0.012), "trim", "#C9C7BE", 0.02)
    a.put(disc((x, -0.133, z + 0.23), 0.075, 8), "trim", "#7E8B8E", 0)


def dish(a, x, y, z, yaw=0.0):
    """电视天线：一根杆几条横枝，日式屋顶的标记。"""
    rod(a, [(x, y, z), (x, y, z + 1.7)], 0.018, "trim", "#9C9F9D")
    with a.at((x, y, z + 1.55), yaw):
        bar(a, (-0.55, 0, 0), (0.55, 0, 0), 0.018, None, "trim", "#9C9F9D", caps=False)
        for i in range(6):
            q = 0.30 - 0.025 * i
            bar(a, (-0.5 + i * 0.2, -q, 0), (-0.5 + i * 0.2, q, 0), 0.013, None, "trim", "#9C9F9D", caps=False)


# ============================================================================ 房屋
def HouseA(a, d, c):
    """二层住宅：蓝灰瓦四坡顶，木门廊，二楼阳台晾衣。"""
    x0, x1, y0, y1, z = d["x0"], d["x1"], d["y0"], d["y1"], d["z"]
    S_, top, mid = sides(x0, x1, y0, y1), z - 0.13, 2.92
    plinth(a, x0, x1, y0, y1)
    face(a, S_["F"], 0.3, mid, c["low"], [dict(kind="lattice", x=0.75, w=1.75, z=0.42, h=2.05, cell="frost", bars=3), dict(x=4.45, z=0.50, w=2.5, h=2.0, cell="drape", mid=True, shut=1, sill=False)])
    face(a, S_["F"], mid, top, c["wall"], [dict(x=0.85, z=3.75, w=1.65, h=1.10, rail="#C8C6BC", hood="#8E9AA0"), dict(x=4.70, z=3.14, w=2.0, h=1.95, sill=False)], dirt=False)
    face(a, S_["R"], 0.3, mid, c["low"], [dict(x=1.0, z=1.25, w=1.5, h=1.0), dict(x=4.6, z=1.5, w=0.75, h=0.75, cell="frost", panes=1)])
    face(a, S_["R"], mid, top, c["wall"], [dict(x=1.0, z=3.75, w=1.5, h=1.05, hood="#8E9AA0"), dict(x=4.3, z=3.85, w=1.2, h=0.95)], dirt=False)
    face(a, S_["L"], 0.3, mid, c["low"], [dict(x=0.8, z=1.35, w=1.2, h=0.85, lat=False), dict(x=3.2, z=1.55, w=0.6, h=0.7, cell="frost", panes=1), dict(x=4.7, z=1.2, w=1.5, h=1.0)])
    face(a, S_["L"], mid, top, c["wall"], [dict(x=1.1, z=3.75, w=1.5, h=1.05), dict(x=4.4, z=3.75, w=1.4, h=1.05)], dirt=False)
    face(a, S_["B"], 0.3, mid, c["low"], [dict(kind="door", x=1.0, z=0.38, h=2.0, col="#8D9A94", glass="frost"), dict(x=2.8, z=1.3, w=1.5, h=0.85, cell="frost"), dict(x=5.5, z=1.1, w=1.6, h=1.15)])
    face(a, S_["B"], mid, top, c["wall"], [dict(x=1.2, z=3.75, w=1.5, h=1.05), dict(x=5.2, z=3.75, w=1.5, h=1.05)], dirt=False)
    belt(a, x0, x1, y0, y1, mid, "#B9AC96")
    corners(a, x0, x1, y0, y1, 0.34, top, "#DCD3C0")
    # 门廊
    yf = y0 - 1.25
    a.put(cbox(a.rng, x0 + 0.35, x0 + 2.95, yf, y0, -0.2, 0.30, 0.03), "trim", "#C5C0B4", 0.02)
    a.put(cbox(a.rng, x0 + 0.75, x0 + 2.55, yf - 0.42, yf, -0.2, 0.15, 0.03), "trim", "#CFCABD", 0.02)
    for x in (x0 + 0.48, x0 + 2.82):
        beam(a, (x, yf + 0.14, 0.28), (x, yf + 0.14, 2.62), 0.13, 0.13, "wood", "#8A6E54", up=(0, 1, 0))
    pent(a, x0 + 0.25, x0 + 3.05, y0, 1.45, 2.66, 0.34, c["roof"], nu=4)
    # 阳台、木平台
    with a.at((x0, y0, 0)):
        balcony(a, 3.95, 3.75, 3.04, col="#E4DBC8")
        laundry(a, 4.2, 7.4, -0.55, 4.72, 4)
        for u in (4.25, 7.35):
            bar(a, (u, -0.55, 4.05), (u, -0.55, 4.76), 0.035, None, "trim", STEEL, up=(0, 1, 0))
        a.put(cbox(a.rng, 4.2, 7.3, -0.85, -0.05, 0.34, 0.42, 0.015), "wood", "#A98A66", 0.03)
        for u in (4.35, 5.75, 7.15):
            a.put(box(u - 0.05, u + 0.05, -0.80, -0.70, 0, 0.34, "tb"), "wood", "#7E6650", 0.03)
        meter(a, 3.45, 1.45)
    pot(a, x0 + 0.62, yf - 0.05, 0.30, 0.13, 0.22, n=18, flower="#D9667A")
    pot(a, x0 + 0.42, yf - 0.40, 0.0, 0.17, 0.26, "#8E9A94", n=22, tall=0.5)
    ac(a, x1 + 0.28, y0 + 3.7, 0, pi / 2)
    gas(a, x0 + 2.9, y1 + 0.24)
    hip_roof(a, x0, x1, y0, y1, d["ov"], z, d["tan"], c["roof"], nu=8)
    pipe(a, x0 - 0.06, y0 + 0.16, 0.1, top - 0.05)
    pipe(a, x1 + 0.06, y1 - 0.16, 0.1, top - 0.05)
    dish(a, x1 - 1.6, 0.35, z + 1.4, 0.5)
    return ([(x0, x1, y0, y1, 0, z), (x0 + 0.35, x0 + 2.95, yf, y0, 0, 0.30), (x0 + 3.95, x0 + 7.7, y0 - 1.15, y0, 2.9, 4.1)],
            [hip_walk(x0, x1, y0, y1, d["ov"], z, d["tan"]), flat_walk(x0 + 0.35, x0 + 2.95, yf, y0, 0.30), flat_walk(x0 + 3.95, x0 + 7.7, y0 - 1.15, y0, 3.04)])


def HouseB(a, d, c):
    """二层住宅：深棕瓦双坡顶，一层外凸、上面一道披檐；下半截雨淋板。"""
    x0, x1, y0, y1, yf, z, tan, ov = d["x0"], d["x1"], d["y0"], d["y1"], d["yf"], d["z"], d["tan"], d["ov"]
    low, up_, zp = sides(x0, x1, yf, y1), sides(x0, x1, y0, y1), d["zp"]
    top, zc = z + ov * tan - 0.15, zp + 0.55 * 0.4 - 0.12
    ze = zp + (y0 - yf + 0.55) * 0.42                                                    # 披檐靠墙处的高度
    plinth(a, x0, x1, yf, y1, 0.34)
    F1 = [dict(kind="lattice", x=4.85, w=1.80, z=0.40, h=2.02, col="#74543C", cell="slats"), dict(x=0.75, z=0.95, w=2.9, h=1.35, cell="shoji", lat=False)]
    R1 = [dict(x=1.2, z=1.35, w=1.5, h=0.95), dict(x=4.6, z=1.45, w=1.1, h=0.8, cell="frost")]
    L1 = [dict(x=1.0, z=1.35, w=1.5, h=0.95), dict(x=4.2, z=1.35, w=1.4, h=0.95)]
    B1 = [dict(kind="door", x=5.6, z=0.36, h=2.0, col="#7F8C86", glass="frost"), dict(x=0.8, z=1.35, w=1.6, h=0.95), dict(x=3.5, z=1.5, w=0.7, h=0.7, cell="frost", panes=1)]
    H = lambda it: [(i["x"] - 0.09, i["z"] - 0.08, i.get("w", 0.95) + 0.18, i["h"] + 0.18) for i in it]
    for k, it, L_, zt in (("F", F1, 7.6, zc), ("R", R1, 7.0, 2.70), ("L", L1, 7.0, 2.70), ("B", B1, 7.6, 2.85)):
        face(a, low[k], 0.28, zt, c["wall"], it, dirt=False)
        with a.at(*low[k][:2]):
            siding(a, L_, 0.34, 1.18, c["low"], H(it), 0.21)
            waist(a, L_, 1.20, H(it), 0.06, 0.07, "#6B5140")
    for s, x in ((1, x1), (-1, x0)):                                                    # 披檐两端的三角墙
        P = [(x, yf, 2.70), (x, y0, 2.70), (x, y0, ze - 0.10), (x, yf, zc)]
        a.put(poly(P if s > 0 else P[::-1]), "wall", c["wall"], 0)
    face(a, up_["F"], ze - 0.2, top, c["wall"], [dict(x=0.8, z=3.72, w=2.2, h=1.15, shut=1, rail="#8E7A66"), dict(x=5.0, z=3.72, w=1.7, h=1.15, rail="#8E7A66")], dirt=False)
    face(a, up_["R"], 2.70, top, c["wall"], [dict(x=2.1, z=3.7, w=1.5, h=1.05, hood="#7A6A5C")], dirt=False)
    face(a, up_["L"], 2.70, top, c["wall"], [dict(x=2.1, z=3.7, w=1.5, h=1.05, hood="#7A6A5C")], dirt=False)
    face(a, up_["B"], 2.85, top, c["wall"], [dict(x=0.9, z=3.7, w=1.5, h=1.05), dict(x=4.9, z=3.7, w=1.6, h=1.05)], dirt=False)
    for k in ("R", "L"):
        with a.at(*up_[k][:2]):
            gable(a, y1 - y0, top, tan, c["wall"])
            for u, zz in ((0.0, 2.95), (0.0, top)):
                beam(a, (u, -0.02, zz), (y1 - y0, -0.02, zz), 0.05, 0.14, "wood", c["low"], segs=2)
            beam(a, ((y1 - y0) / 2, -0.02, top), ((y1 - y0) / 2, -0.02, top + (y1 - y0) / 2 * tan - 0.12), 0.05, 0.13, "wood", c["low"], up=(0, 1, 0))
            a.put(box((y1 - y0) / 2 - 0.55, (y1 - y0) / 2 - 0.15, -0.04, 0, top + 0.35, top + 0.62, "k", 0.3), "trim", "#8F9490", 0)
    corners(a, x0, x1, yf, y1, 0.32, 2.72, "#7A5F4A", mat="wood")
    corners(a, x0, x1, y0, y1, 2.75, top, "#7A5F4A", mat="wood")
    pent(a, x0 - 0.35, x1 + 0.35, y0, y0 - yf + 0.55, zp, 0.42, c["roof"], nu=9)
    gable_roof(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], nu=9, soff="#CFC2A8")
    a.put(cbox(a.rng, 0.85, 3.05, yf - 0.75, yf, -0.2, 0.16, 0.03), "trim", "#C2BDB0", 0.02)
    a.put(cbox(a.rng, 1.05, 2.85, yf - 0.36, yf, 0.1, 0.32, 0.03), "trim", "#CCC7BA", 0.02)
    ac(a, x0 - 0.28, 1.6, 0, -pi / 2)
    gas(a, x0 + 2.2, y1 + 0.24)
    with a.at((x0, yf, 0)):
        meter(a, 4.30, 1.4)
    for i in range(3):
        pot(a, x0 + 0.7 + i * 0.52, yf - 0.36, 0, 0.13 + 0.03 * (i % 2), 0.20 + 0.05 * (i % 2), ("#B96F4E", "#8E9A94", "#C98F62")[i], n=18, tall=(0.32, 0.5, 0.28)[i], flower=(None, None, "#E9B64A")[i])
    pipe(a, x1 + 0.05, y0 + 0.14, 2.9, top)
    pipe(a, x1 + 0.05, y1 - 0.14, 0.1, top)
    pipe(a, x0 - 0.05, yf + 0.14, 0.1, 2.6)
    dish(a, x0 + 1.4, y1 - 2.6, z + 1.5, 0.9)
    return ([(x0, x1, yf, y1, 0, 2.75), (x0, x1, y0, y1, 2.75, z + 0.2)],
            [gable_walk(x0, x1, y0, y1, ov, d["ox"], z, tan), [[(x0 - 0.35, yf - 0.55, zp + 0.10), (x1 + 0.35, yf - 0.55, zp + 0.10), (x1 + 0.35, y0, ze + 0.10), (x0 - 0.35, y0, ze + 0.10)]]])


def irimoya(a, d, col, near=True):
    """歇山顶：前后两坡到脊，两侧只到 hip 深，上面收成山花。返回 (脊高, 山花所在 x)。"""
    x0, x1, y0, y1, ov, z, tan, g = d["x0"], d["x1"], d["y0"], d["y1"], d["ov"], d["z"], d["tan"], d["hip"]
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    c, run = 1 / math.hypot(1, tan), (Y1 - Y0) / 2
    zr, ym, W, D = z + run * tan, 0.0, X1 - X0, Y1 - Y0
    if not near:
        return zr, X0 + g, X1 - g
    over = 0.30
    lo = lambda q: q * c if q * c < g else g - over
    for o, u, dd in (((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0))):
        up = unit(A3(*dd) + A3(0, 0, tan))
        slope(a, o, u, up, W, run / c, col, lo, lambda q: W - lo(q), nu=8, curve=0.07)
        eave_tiles(a, o, u, up, W, col)
    for o, u, dd in (((X1, Y0, z), (0, 1, 0), (-1, 0, 0)), ((X0, Y1, z), (0, -1, 0), (1, 0, 0))):
        up = unit(A3(*dd) + A3(0, 0, tan))
        slope(a, o, u, up, D, (g + 0.12) / c, col, lambda q: q * c, lambda q: D - q * c, nu=5, curve=0.04)
        eave_tiles(a, o, u, up, D, col)
    ridge(a, (X0 + g - over - 0.05, ym, zr), (X1 - g + over + 0.05, ym, zr), col, r=0.11, h=0.24, w=0.24, sag=0.04)
    zg = z + g * tan
    for s, X_ in ((1, X0), (-1, X1)):
        xg = X_ + s * (g + 0.02)
        for t, Y_ in ((1, Y0), (-1, Y1)):
            ridge(a, (X_ + s * g, Y_ + t * g, zg + 0.02), (X_ + s * 0.05, Y_ + t * 0.05, z + 0.06), col, 0.08, 0.10, 0.17, 0.75, ends=(False, True))
            p, q = A3(X_ + s * (g - over), Y_ + t * (g - 0.06), zg - 0.03), A3(X_ + s * (g - over), ym, zr - 0.03)
            beam(a, p + [0, 0, -0.03], q + [0, 0, -0.03], 0.055, 0.22, "wood", "#6B5444", up=(0, -t * tan, 1), segs=2)      # 破风板
            rod(a, [p + [0, 0, 0.12], (p + q) / 2 + [0, 0, 0.09], q + [0, 0, 0.12]], 0.07, "tile", col, 5, True)
        P = [(xg, Y0 + g, zg - 0.05), (xg, Y1 - g, zg - 0.05), (xg, ym, zr - 0.08)]                         # 山花
        a.put(poly(P if s < 0 else P[::-1]), "wall", "#E6DECB", 0)
        for k in range(-3, 4):
            yy = ym + k * 0.42
            h = zr - 0.12 - abs(yy) * tan
            bar(a, (xg - s * 0.03, yy, zg), (xg - s * 0.03, yy, h), 0.06, 0.05, "wood", "#7A5F4A", up=(1, 0, 0), caps=False)
        beam(a, (xg - s * 0.03, Y0 + g + 0.2, zg + 0.06), (xg - s * 0.03, Y1 - g - 0.2, zg + 0.06), 0.06, 0.14, "wood", "#7A5F4A", segs=2)
    return zr, X0 + g, X1 - g


def HouseC(a, d, c):
    """平房：青灰瓦歇山顶，木格栅门，南面一排玻璃拉门带外廊。"""
    x0, x1, y0, y1, z, ov = d["x0"], d["x1"], d["y0"], d["y1"], d["z"], d["ov"]
    S_, top = sides(x0, x1, y0, y1), z + 0.02
    plinth(a, x0, x1, y0, y1, 0.42, "#B5B0A4", 0.06)
    F1 = [dict(kind="lattice", x=1.15, w=1.85, z=0.46, h=2.0, col="#7C5A40", bars=5), dict(x=4.4, z=0.52, w=2.7, h=1.95, cell="shoji", lit=True, mid=True, sill=False, frame="#8A6A50"),
          dict(x=7.3, z=0.52, w=2.7, h=1.95, cell="shoji", mid=True, sill=False, frame="#8A6A50")]
    R1 = [dict(x=1.2, z=1.15, w=1.8, h=1.1, lat=True, cell="shoji"), dict(x=4.7, z=1.45, w=1.0, h=0.75, cell="frost")]
    L1 = [dict(x=1.0, z=1.15, w=1.6, h=1.1), dict(x=4.4, z=1.15, w=1.6, h=1.1, lat=True, cell="shoji")]
    B1 = [dict(x=1.0, z=1.2, w=1.6, h=1.05), dict(kind="door", x=4.0, z=0.44, h=1.95, col="#7C6350", glass="frost"), dict(x=5.8, z=1.4, w=1.4, h=0.8, cell="frost"), dict(x=8.3, z=1.2, w=1.6, h=1.05)]
    for k, it in (("F", F1), ("R", R1), ("L", L1), ("B", B1)):
        L_ = S_[k][2]
        face(a, S_[k], 0.36, top, c["wall"], it, dirt=False)
        with a.at(*S_[k][:2]):
            siding(a, L_, 0.42, 1.0, c["low"], [(i["x"] - 0.09, i["z"] - 0.08, i.get("w", 0.95) + 0.18, i["h"] + 0.18) for i in it], 0.29)
            for u in np.linspace(0.06, L_ - 0.06, 7 if L_ > 8 else 5):
                if not any(i["x"] - 0.02 < u < i["x"] + i.get("w", 0.95) + 0.02 for i in it):
                    bar(a, (u, -0.015, 0.40), (u, -0.015, top), 0.12, 0.07, "wood", "#7C604A", up=(0, 1, 0), caps=False)
            beam(a, (0, -0.02, 2.62), (L_, -0.02, 2.62), 0.06, 0.13, "wood", "#7C604A", segs=2)
            waist(a, L_, 1.02, [(i["x"] - 0.09, i["z"] - 0.08, i.get("w", 0.95) + 0.18, i["h"] + 0.18) for i in it], 0.05, 0.06, "#7C604A")
    soffit(a, x0, x1, y0, y1, ov, z, "#B79E7E", "wood", "#6B5444", gutter="#7E8480")
    for sy, yy in ((-1, y0 - ov), (1, y1 + ov)):                                          # 檐下椽头
        for x in np.arange(x0 - ov + 0.3, x1 + ov - 0.2, 0.90):
            bar(a, (x, yy - sy * 0.06, z - 0.17), (x, yy - sy * ov, z - 0.15), 0.06, 0.07, "wood", "#8A6C52", caps=False)
    irimoya(a, d, c["roof"])
    # 外廊、踏石、门廊
    with a.at((x0, y0, 0)):
        for i in range(4):
            a.put(cbox(a.rng, 4.25, 10.2, -0.80 + i * 0.195, -0.62 + i * 0.195, 0.40, 0.45, 0.01), "wood", "#A88862", 0.05)
        for u in (4.4, 7.2, 10.05):
            bar(a, (u, -0.70, 0), (u, -0.70, 0.40), 0.09, None, "wood", "#7C604A", up=(0, 1, 0), caps=False)
        a.put(K.stone(a.rng, 1.3, 0.50, 0.34, n=2, corner=0.35).move(6.9, -1.18, 0.05), "trim", "#A9A79E", 0.02)
        a.put(cbox(a.rng, 0.75, 3.4, -1.25, 0, -0.2, 0.28, 0.03), "trim", "#B9B4A8", 0.02)
        a.put(K.stone(a.rng, 1.5, 0.55, 0.30, n=2, corner=0.35).move(2.07, -1.55, 0.02), "trim", "#A9A79E", 0.02)
        rod(a, [(3.35, -0.12, 1.2), (3.35, -0.16, 2.35)], 0.03, "wood", "#6B5444")
        a.put(cbox(a.rng, 3.24, 3.46, -0.26, -0.05, 1.72, 2.02, 0.012), "lamp", "#FFFFFF", 0)
        for zz in (1.70, 2.02):
            a.put(box(3.21, 3.49, -0.29, -0.02, zz, zz + 0.035, "", 0.3), "wood", "#5F4A3A", 0)
        rod(a, [(3.9, -0.95, 2.05), (10.4, -0.95, 2.05)], 0.018, "wood", "#B99C6E")          # 晾衣竹竿
        for u in (3.95, 10.35):
            bar(a, (u, -0.95, 0), (u, -0.95, 2.1), 0.05, None, "wood", "#7C604A", up=(0, 1, 0))
        cloth(a, 8.2, 2.05, 0.85, 1.15, "#E9E4D6", -0.95, 0.05)
        cloth(a, 9.25, 2.05, 0.60, 0.70, "#B4C6CF", -0.95, 0.05)
    for i, (px, py) in enumerate(((0.2, -1.0), (0.55, -1.45), (3.75, -0.7))):
        pot(a, x0 + px, y0 + py, 0, 0.15 + 0.03 * (i == 1), 0.24, ("#6F7F86", "#B96F4E", "#8E7A62")[i], n=22, tall=(0.6, 0.32, 0.45)[i], flower=(None, "#E07B8B", None)[i])
    ac(a, x1 + 0.28, 1.2, 0, pi / 2)
    gas(a, x0 + 5.0, y1 + 0.24)
    pipe(a, x0 + 0.02, y0 - 0.10, 0.1, z - 0.15, "#7E8480")
    pipe(a, x1 - 0.02, y1 + 0.10, 0.1, z - 0.15, "#7E8480")
    zr, gx0, gx1 = irimoya(None, d, None, False)
    X0, X1, Y0, Y1, g, u = x0 - ov, x1 + ov, y0 - ov, y1 + ov, d["hip"], 0.10
    zg = z + g * d["tan"]
    W1 = [[(X0, Y0, z + u), (X1, Y0, z + u), (gx1, Y0 + g, zg + u), (gx0, Y0 + g, zg + u)], [(gx0 - 0.3, Y0 + g, zg + u), (gx1 + 0.3, Y0 + g, zg + u), (gx1 + 0.3, 0, zr + u), (gx0 - 0.3, 0, zr + u)],
          [(X1, Y1, z + u), (X0, Y1, z + u), (gx0, Y1 - g, zg + u), (gx1, Y1 - g, zg + u)], [(gx1 + 0.3, Y1 - g, zg + u), (gx0 - 0.3, Y1 - g, zg + u), (gx0 - 0.3, 0, zr + u), (gx1 + 0.3, 0, zr + u)],
          [(X1, Y0, z + u), (X1, Y1, z + u), (gx1, Y1 - g, zg + u), (gx1, Y0 + g, zg + u)], [(X0, Y1, z + u), (X0, Y0, z + u), (gx0, Y0 + g, zg + u), (gx0, Y1 - g, zg + u)]]
    return ([(x0, x1, y0, y1, 0, z), (gx0, gx1, -2.2, 2.2, z, z + 1.2), (x0 + 0.75, x0 + 3.4, y0 - 1.25, y0, 0, 0.28), (x0 + 4.25, x0 + 10.2, y0 - 0.8, y0, 0, 0.45)],
            [W1, flat_walk(x0 + 0.75, x0 + 3.4, y0 - 1.25, y0, 0.28), flat_walk(x0 + 4.25, x0 + 10.2, y0 - 0.8, y0, 0.45)])


def HouseD(a, d, c):
    """现代二层小楼：浅色外墙，主体单坡金属顶，旁边平顶小体块包木色板，阳台晾衣。"""
    x0, xm, x1, y0, ym, y1, z, zb, z2 = (d[k] for k in ("x0", "xm", "x1", "y0", "ym", "y1", "z", "zb", "z2"))
    A, B_ = sides(x0, xm, y0, y1), sides(xm, x1, ym, y1)
    WL = "#55595B"
    plinth(a, x0, xm, y0, y1, 0.30)
    plinth(a, xm, x1, ym, y1, 0.30)
    face(a, A["F"], 0.24, z - 0.05, c["wall"], [dict(x=0.8, z=0.45, w=2.9, h=2.05, cell="drape", frame=WL, sill=False), dict(x=0.9, z=3.18, w=2.5, h=2.0, frame=WL, sill=False), dict(x=4.15, z=3.55, w=0.38, h=1.5, frame=WL, panes=1, cell="lace")])
    with a.at(*A["L"][:2]):                                                              # 单坡：侧墙顶边是斜的
        L_ = y1 - y0
        H = [(1.2, 1.2, 1.6, 1.0), (4.6, 0.9, 0.5, 1.6), (1.1, 3.6, 1.6, 1.0), (4.4, 3.6, 1.4, 1.0)]
        wall(a, L_, 0.24, zb - 0.02, c["wall"], H)
        a.put(poly([(0, 0, zb - 0.02), (L_, 0, zb - 0.02), (L_, 0, z - 0.05)]), "wall", c["wall"], 0)
        for h in H:
            window(a, *h, frame=WL, panes=1 if h[2] < 0.6 else 2)
    with a.at(*A["R"][:2]):
        wall(a, y1 - y0, z2 - 0.35, zb + 0.01, c["wall"], dirt=False, eave=False)
        wall(a, ym - y0, 0.24, z2 - 0.1, c["wall"], [(0.45, 3.6, 0.6, 1.3)])
        window(a, 0.45, 3.6, 0.6, 1.3, frame=WL, panes=1)
        L_ = y1 - y0
        a.put(poly([(0, 0, zb), (L_, 0, zb), (0, 0, z - 0.05)]), "wall", c["wall"], 0)
    face(a, A["B"], 0.24, zb - 0.02, c["wall"], [dict(x=0.8, z=1.3, w=1.5, h=0.9, frame=WL, cell="frost"), dict(x=3.0, z=3.6, w=1.4, h=1.0, frame=WL)])
    # 木色板小体块
    F2 = [dict(kind="door", x=0.65, z=0.34, w=1.0, h=2.15, col="#5E6E6C", glass="frost", frame=WL), dict(x=0.7, z=3.5, w=0.9, h=1.1, frame=WL, panes=1)]
    R2 = [dict(x=1.4, z=1.3, w=1.3, h=0.9, frame=WL), dict(x=3.2, z=3.5, w=1.4, h=1.0, frame=WL)]
    B2 = [dict(x=0.6, z=3.5, w=1.1, h=0.9, frame=WL)]
    for k, it, L_ in (("F", F2, x1 - xm), ("R", R2, y1 - ym), ("B", B2, x1 - xm)):
        face(a, B_[k], 0.24, z2, c["wall"] if k == "B" else c["low"], it, dirt=False)
        if k != "B":
            with a.at(*B_[k][:2]):
                siding(a, L_, 0.30, z2 - 0.02, c["low"], [(i["x"] - 0.09, i["z"] - 0.08, i.get("w", 0.95) + 0.18, i["h"] + 0.18) for i in it], 0.36)
    corners(a, x1 - 0.02, x1, ym, y1, 0.28, z2, "#8E7256", 0.09)
    # 屋面：主体单坡，小体块女儿墙
    tan = (z - zb) / (y1 - y0)
    ov = 0.42
    up = unit(A3(0, -1, tan))
    o = A3(xm + 0.30, y1 + ov, zb - ov * tan)
    Wd, Sl = xm - x0 + 0.60, (y1 - y0 + 2 * ov) * math.hypot(1, tan)
    sheetroof(a, o + [0, 0, 0.10], (-1, 0, 0), up, Wd, Sl, c["roof"], "corr", 6, 4)
    e = o + up * Sl
    a.put(poly([e - [0, 0, 0.06], e + [-Wd, 0, -0.06], o + [-Wd, 0, -0.06], o - [0, 0, 0.06]]), "trim", "#E6E2D8", 0)
    for p, q in ((o, o + [-Wd, 0, 0]), (e, e + [-Wd, 0, 0]), (o, e), (o + [-Wd, 0, 0], e + [-Wd, 0, 0])):
        beam(a, p + [0, 0, -0.02], q + [0, 0, -0.02], 0.05, 0.17, "trim", "#6E7476", segs=4, occ=0.4)
    a.put(poly([(xm, ym, z2 - 0.12), (x1, ym, z2 - 0.12), (x1, y1, z2 - 0.12), (xm, y1, z2 - 0.12)]), "corr", c["roof"], 0, occ=0.3)
    inner(a, xm, x1, ym, y1, z2 - 0.16, z2 + 0.06, "#8E7256", "frk")
    for p, q in (((xm, ym), (x1, ym)), ((x1, ym), (x1, y1)), ((x1, y1), (xm, y1))):
        beam(a, (*p, z2 + 0.04), (*q, z2 + 0.04), 0.17, 0.12, "trim", "#6E7476", segs=2)
    # 阳台、门口雨棚和台阶
    with a.at((x0, y0, 0)):
        balcony(a, 0.45, 3.55, 3.05, 1.25, 1.0, bars=True, rail="#7C8284")
        laundry(a, 0.65, 3.85, -0.62, 4.85, 4)
        for u in (0.7, 3.8):
            bar(a, (u, -0.62, 4.0), (u, -0.62, 4.9), 0.035, None, "trim", STEEL, up=(0, 1, 0))
        a.put(cbox(a.rng, 0.6, 3.9, -0.75, 0, 0.0, 0.30, 0.02), "wood", "#B08E68", 0.02)
    with a.at((xm, ym, 0)):
        a.put(cbox(a.rng, 0.2, 2.15, -1.15, 0.0, 2.72, 2.84, 0.02), "trim", "#6E7476", 0.02)
        a.put(cbox(a.rng, 0.25, 2.1, -1.3, 0, -0.2, 0.28, 0.02), "trim", "#C9C5BA", 0.02)
        a.put(cbox(a.rng, 0.40, 1.95, -1.7, -1.3, -0.2, 0.14, 0.02), "trim", "#D0CCC1", 0.02)
        a.put(cbox(a.rng, 1.78, 1.98, -0.10, 0.0, 1.85, 2.10, 0.012), "lamp", "#FFFFFF", 0)
        a.put(cbox(a.rng, 0.18, 0.48, -0.16, 0, 1.1, 1.45, 0.015), "trim", "#C9604A", 0.02)          # 信报箱
        pot(a, 1.95, -0.95, 0.28, 0.16, 0.36, "#E3DFD3", n=26, tall=0.75)
    ac(a, x0 - 0.28, 0.4, 0, -pi / 2)
    a.put(cbox(a.rng, x1 + 0.02, x1 + 0.55, 1.2, 1.85, 0, 1.55, 0.03), "trim", "#CFCCC2", 0.02)         # 热水器
    pipe(a, x0 - 0.05, y1 - 0.14, 0.1, zb - 0.1, "#9A9D9B")
    return ([(x0, xm, y0, y1, 0, zb + 0.2), (xm, x1, ym, y1, 0, z2), (xm + 0.25, xm + 2.1, ym - 1.3, ym, 0, 0.28), (x0 + 0.45, x0 + 4.0, y0 - 1.25, y0, 2.91, 4.05)],
            [[[(x0 - 0.3, y0 - ov, z + ov * tan + 0.19), (xm + 0.3, y0 - ov, z + ov * tan + 0.19), (xm + 0.3, y1 + ov, zb - ov * tan + 0.19), (x0 - 0.3, y1 + ov, zb - ov * tan + 0.19)]],
             flat_walk(xm, x1, ym, y1, z2 - 0.10), flat_walk(x0 + 0.45, x0 + 4.0, y0 - 1.25, y0, 3.05), flat_walk(xm + 0.25, xm + 2.1, ym - 1.3, ym, 0.28)])


def ShopA(a, d, c):
    """临街小店“山麓食堂”：砖红瓦双坡顶，条纹布雨棚、布帘、立式灯箱、竖旗。"""
    x0, x1, y0, y1, z, tan, ov = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov"))
    S_, top = sides(x0, x1, y0, y1), z + ov * tan - 0.15
    plinth(a, x0, x1, y0, y1, 0.26)
    F1 = [dict(kind="lattice", x=2.55, w=1.75, z=0.20, h=2.05, col="#6E4C36", cell="diner"), dict(x=4.72, z=0.95, w=1.5, h=1.25, cell="diner", lit=True, frame="#6E4C36", panes=1), dict(x=0.4, z=0.95, w=1.75, h=1.25, cell="shoji", lit=True, frame="#6E4C36")]
    R1 = [dict(x=1.4, z=1.4, w=1.3, h=0.8, cell="frost"), dict(kind="door", x=5.6, z=0.26, h=1.95, col="#7F8C86", glass=None)]
    L1 = [dict(x=1.2, z=1.3, w=1.5, h=0.95), dict(x=4.8, z=1.3, w=1.4, h=0.95)]
    B1 = [dict(x=0.9, z=1.5, w=1.3, h=0.75, cell="frost"), dict(x=3.8, z=1.4, w=1.6, h=0.9)]
    for k, it in (("F", F1), ("R", R1), ("L", L1), ("B", B1)):
        face(a, S_[k], 0.2, top, c["wall"], it, dirt=False)
        with a.at(*S_[k][:2]):
            siding(a, S_[k][2], 0.24, 0.86, c["low"], [(i["x"] - 0.09, i["z"] - 0.08, i.get("w", 0.95) + 0.18, i["h"] + 0.18) for i in it], 0.155 if k == "F" else 0.21)
            if k in "RL":
                gable(a, y1 - y0, top, tan, c["wall"])
                beam(a, (0, -0.02, top), (y1 - y0, -0.02, top), 0.05, 0.14, "wood", c["low"], segs=2)
    corners(a, x0, x1, y0, y1, 0.24, top, "#7A5A44", mat="wood")
    gable_roof(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], nu=8, soff="#CDBB98")
    with a.at((x0, y0, 0)):
        beam(a, (0.95, -0.20, 3.22), (5.65, -0.20, 3.22), 0.10, 0.94, "wood", "#6E4C36", segs=2, bevel=0.02)      # 店招
        picture(a, "shokudo", 1.03, 5.57, 2.83, 3.61, -0.262, "signlit")
        for u in (1.7, 3.3, 4.9):                                                       # 店招上的小射灯
            rod(a, [(u, -0.2, 3.70), (u, -0.55, 3.80), (u, -0.60, 3.70)], 0.012, "trim", DARK)
            a.put(K.lathe([(0.075, 0.0), (0.03, 0.09)], 6).move(u, -0.60, 3.60), "trim", DARK, 0)
        awning(a, 0.15, 6.45, 2.72, 1.25, 0.42, ["#C9604A", "#F1E8D4"], 12)
        for i in range(4):                                                               # 布帘四幅
            u, w = 2.60 + i * 0.415, 0.405
            f = a.rng.uniform(0, 6)
            p = K.sheet(lambda s, t: np.stack([u + s * w, -0.16 + 0.025 * np.sin(s * 5 + f) * (1 - t), 1.62 + t * 0.60], 1), 2, 3, 1, 1)
            n = SIGN["noren"]
            p.uv = np.stack([n[0] + 0.02 + (i + p.uv[:, 0]) / 4 * (n[2] - n[0] - 0.04), n[1] + 0.03 + p.uv[:, 1] * (n[3] - n[1] - 0.06)], 1)
            a.put(p, "signcloth", "#FFFFFF", 0, sway=0.05 * (2.22 - p.V[:, 2]) / 0.6)
        rod(a, [(2.45, -0.16, 2.23), (4.4, -0.16, 2.23)], 0.018, "wood", "#B99C6E", 5, True)
        picture(a, "menu", 2.20, 2.44, 1.30, 1.75, -0.03)
        a.put(cbox(a.rng, 0.35, 2.15, -0.42, -0.06, 0.40, 0.46, 0.015), "wood", "#A07E5A", 0.03)       # 长凳
        for u in (0.5, 2.0):
            a.put(box(u - 0.04, u + 0.04, -0.38, -0.10, 0, 0.40, "tb"), "wood", "#7C604A", 0.03)
        a.put(cbox(a.rng, 2.35, 4.5, -0.75, 0, -0.2, 0.14, 0.025), "trim", "#BDB8AC", 0.02)
        for i in range(3):
            crate(a, 5.95, -0.40, i * 0.27, 0.46, 0.36, 0.26, None, ("#C9883E", "#B9584A", "#C9883E")[i], 0.08 * (i - 1))
    lightbox(a, x0 + 4.75, y0 - 0.85, "v_shokudo", yaw=-0.45)
    banner(a, x0 + 0.05, y0 - 1.15, "nobori")
    banner(a, x1 - 0.35, y0 - 1.20, "v_hana")
    pot(a, x0 + 2.22, y0 - 0.45, 0, 0.14, 0.24, n=20, tall=0.45)
    pot(a, x0 + 4.65, y0 - 0.32, 0.0, 0.13, 0.22, "#8E9A94", n=18, tall=0.32, flower="#E9B64A")
    a.put(cbox(a.rng, x1 + 0.02, x1 + 0.42, 0.2, 0.62, 1.9, 2.4, 0.03), "trim", "#A9ACA8", 0.02)          # 排烟管
    a.put(cbox(a.rng, x1 + 0.06, x1 + 0.38, 0.24, 0.58, 2.4, 5.2, 0.03), "trim", "#B4B6B1", 0.02)
    a.put(cbox(a.rng, x1 + 0.0, x1 + 0.44, 0.18, 0.64, 5.2, 5.32, 0.03), "trim", "#8F9490", 0.02)
    ac(a, x1 + 0.28, -1.4, 0, pi / 2)
    gas(a, x0 + 3.0, y1 + 0.24, n=3)
    pipe(a, x0 - 0.05, y0 + 0.2, 0.1, top - 0.1)
    return ([(x0, x1, y0, y1, 0, z + 0.2)], [gable_walk(x0, x1, y0, y1, ov, d["ox"], z, tan)])


def ShopB(a, d, c):
    """二层商铺“青湾商店”：正面高出屋顶的招牌墙，玻璃店面，青绿雨棚，门口摆着果箱。"""
    x0, x1, y0, y1, z, zf = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "zf"))
    S_, mid = sides(x0, x1, y0, y1), 3.35
    plinth(a, x0, x1, y0, y1, 0.16)
    face(a, S_["F"], 0.1, mid, c["low"], [dict(x=0.35, z=0.45, w=2.0, h=2.1, cell="shop", lit=True, panes=1, frame="#E3DECF"), dict(kind="lattice", x=2.62, z=0.14, w=1.55, h=2.4, col="#D9D4C6", cell="shop", bars=0),
                                         dict(x=4.45, z=0.45, w=1.45, h=2.1, cell="shop", lit=True, panes=1, frame="#E3DECF")], dirt=False)
    face(a, S_["F"], mid, zf, c["wall"], [dict(x=0.75, z=4.05, w=1.9, h=1.25, rail="#8E9A98", hood="#6E9490"), dict(x=3.55, z=4.05, w=1.9, h=1.25, rail="#8E9A98", hood="#6E9490")], dirt=False)
    face(a, S_["R"], 0.1, z + 0.25, c["wall"], [dict(x=2.0, z=1.5, w=1.4, h=0.8, cell="frost"), dict(x=2.0, z=4.1, w=1.5, h=1.05), dict(x=5.6, z=4.1, w=1.5, h=1.05)])
    face(a, S_["L"], 0.1, z + 0.25, c["wall"], [dict(kind="door", x=1.4, z=0.16, h=2.0, col="#8E9A94", glass="frost"), dict(x=1.6, z=4.1, w=1.5, h=1.05), dict(x=5.4, z=4.1, w=1.5, h=1.05), dict(x=5.0, z=1.5, w=1.3, h=0.8, cell="frost")])
    face(a, S_["B"], 0.1, z + 0.25, c["wall"], [dict(kind="door", x=0.8, z=0.16, h=2.0, col="#8E9A94", glass=None), dict(x=2.8, z=1.4, w=1.6, h=0.95), dict(x=0.9, z=4.1, w=1.5, h=1.05), dict(x=3.8, z=4.1, w=1.5, h=1.05)])
    a.put(box(x0, x1, y0 + 0.001, y0 + 0.22, z, zf, "fb", 0.2, a.rng), "wall", c["wall"], 0.01)
    beam(a, (x0 - 0.05, y0 + 0.09, zf + 0.05), (x1 + 0.05, y0 + 0.09, zf + 0.05), 0.34, 0.13, "trim", c["low"], segs=2, bevel=0.02)
    for x in (x0 + 0.1, x1 - 0.1):                                                       # 两侧壁柱
        beam(a, (x, y0 - 0.02, 0.14), (x, y0 - 0.02, zf), 0.24, 0.10, "trim", "#C9C5B4", up=(0, 1, 0), segs=2, occ=0.2)
    beam(a, (x0, y0 - 0.03, mid + 0.55), (x1, y0 - 0.03, mid + 0.55), 0.09, 0.10, "trim", "#C9C5B4", segs=2)
    # 屋面
    a.put(K.sheet(lambda s, t: np.stack([x0 + s * (x1 - x0), y0 + 0.2 + t * (y1 - y0 - 0.2), z + 0.10 - 0.10 * t], 1), 5, 6, x1 - x0, y1 - y0), "corr", c["roof"], 0, occ=0.35)
    for p, q in (((x1, y0 + 0.2), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0 + 0.2))):
        beam(a, (*p, z + 0.27), (*q, z + 0.27), 0.20, 0.12, "trim", "#B9BDB4", segs=2)
    inner(a, x0, x1, y0 + 0.2, y1, z - 0.05, z + 0.30, c["wall"], "rkl")
    a.put(cbox(a.rng, -0.6, 0.7, 2.2, 3.2, z, z + 0.75, 0.04), "trim", "#C5C6BE", 0.02)
    ac(a, -1.9, 1.0, z + 0.04, 0.2)
    ac(a, -1.9, 2.2, z + 0.02, 0.0)
    with a.at((x0, y0, 0)):
        beam(a, (0.35, -0.10, 3.32), (5.85, -0.10, 3.32), 0.12, 1.08, "trim", "#D9D4C4", segs=2, bevel=0.02)
        picture(a, "shoten", 0.44, 5.76, 2.86, 3.78, -0.178, "signlit")
        awning(a, 0.2, 6.0, 2.72, 1.15, 0.42, ["#5F9490", "#EFE8D6"], 11)
        # 突出的竖招牌
        a.put(cbox(a.rng, 5.98, 6.16, -0.95, -0.25, 3.95, 6.75, 0.02), "trim", "#8B9392", 0)
        for s, u in ((1, 6.174), (-1, 5.966)):
            P = [(u, -0.92, 4.0), (u, -0.28, 4.0), (u, -0.28, 6.70), (u, -0.92, 6.70)]
            a.put(quad(*(P if s > 0 else [P[1], P[0], P[3], P[2]]), sign_uv("v_shoten")), "signlit", "#FFFFFF", 0)
        for zz in (4.3, 6.4):
            bar(a, (6.07, -0.25, zz), (6.07, 0.05, zz), 0.05, None, "trim", STEEL)
        # 门口货架
        for i, (u, pic) in enumerate(((0.75, "fruit"), (1.50, "goods"), (2.18, "fruit"), (5.0, "goods"), (5.62, "fruit"))):
            crate(a, u, -0.62, 0.34 if i % 2 == 0 else 0.30, 0.70, 0.50, 0.22, pic, "#B08E64", 0, 0.14)
            crate(a, u, -0.60, 0.0, 0.58, 0.40, 0.32, None, "#8E7354")
        picture(a, "poster", 5.98, 6.02, 1.1, 1.7, -0.03)
        picture(a, "poster", 2.42, 2.60, 1.4, 1.75, -0.02)
    banner(a, x0 + 2.55, y0 - 1.25, "nobori")
    lightbox(a, x1 - 1.55, y0 - 1.05, "v_hana", 0.42, 0.95, -0.4)
    ac(a, x1 + 0.28, 2.6, 0, pi / 2)
    gas(a, x0 + 4.2, y1 + 0.24)
    pipe(a, x1 + 0.05, y1 - 0.2, 0.1, z)
    pipe(a, x0 - 0.05, y1 - 0.2, 0.1, z)
    return ([(x0, x1, y0, y1, 0, z + 0.05), (x0, x1, y0, y0 + 0.22, z, zf + 0.1)], [flat_walk(x0, x1, y0 + 0.2, y1, z + 0.08)])


def Flat5(a, d, c):
    """五层公寓楼：南面一排排阳台，北面外走廊，一头楼梯间，屋顶水箱。"""
    x0, xs, x1, y0, y1, yb, yc, fh, n, z = (d[k] for k in ("x0", "xs", "x1", "y0", "y1", "yb", "yc", "fh", "n", "z"))
    m, W = 6, xs - x0
    u = W / m
    r = a.rng
    a.put(cbox(r, x0 - 0.06, x1 + 0.06, y0 - 0.05, y1 + 0.05, -0.3, 0.22, 0.03), "trim", "#A9A59B", 0)
    S_ = sides(x0, xs, y0, y1)
    pal = ("#F1EDE2", "#B9CDD8", "#E8C9C2", "#E4CD8E", "#C5D3B6")
    for f in range(n):
        zb = 0.15 + f * fh
        H = [(i * u + 0.45, zb + 0.12, 2.6, 2.0) for i in range(m)]
        with a.at(S_["F"][0], 0.0):
            wall(a, W, zb, zb + fh, c["wall"], H, step=2.6, dirt=False, eave=False)
            for h in H:
                window(a, *h, lite=True, panes=2, sill=False, frame="#C9C7BF")
        with a.at((x0, y0, 0)):
            t = 0.16
            a.put(cbox(r, 0.0, W, yb - y0, 0.0, zb - (t if f else 0.35), zb, 0.02), "trim", "#D2CABB", 0.01)
            hb = 1.08
            for i in range(m):                                                           # 每户一块栏板，户间留一道缝
                q0, q1 = i * u + 0.03, (i + 1) * u - 0.03
                a.put(box(q0, q1, yb - y0, yb - y0 + 0.09, zb + 0.02, zb + hb, "b", 0.15, r), "wall", c["low"], 0.02, occ=0.22)
                if i:
                    a.put(box(i * u - 0.025, i * u + 0.025, yb - y0 + 0.1, 0, zb, zb + 1.9, "bk", 0.1), "trim", "#C9C4B6", 0.02)
                if r.random() < 0.42:
                    a.put(cbox(r, i * u + 3.15, i * u + 3.75, -0.95, -0.65, zb + 0.02, zb + 0.55, 0.02), "trim", "#D9D6CB", 0.02)
                if r.random() < 0.45:
                    rod(a, [(q0 + 0.3, -0.85, zb + 1.95), (q1 - 0.3, -0.85, zb + 1.95)], 0.016, "trim", STEEL, 4)
                    for k in range(int(r.integers(2, 5))):
                        cloth(a, q0 + 0.45 + k * 0.62, zb + 1.95, 0.48, r.uniform(0.45, 0.85), pal[int(r.integers(5))], -0.85, 0.04, nu=1, nv=2)
            beam(a, (0, yb - y0 + 0.045, zb + hb + 0.03), (W, yb - y0 + 0.045, zb + hb + 0.03), 0.13, 0.06, "trim", "#B4B0A5", segs=1)
        # 北面外走廊
        HB = [q for i in range(m) for q in ((i * u + 0.5, zb + 0.02, 0.85, 2.0), (i * u + 1.95, zb + 0.95, 1.3, 0.95))]
        with a.at(S_["B"][0], pi):
            wall(a, W, zb, zb + fh, c["wall"], HB, step=2.6, dirt=False, eave=False)
            for k, h in enumerate(HB):
                if k % 2:
                    window(a, *h, lite=True, cell="frost", panes=2, frame="#C9C7BF")
                else:
                    a.put(quad((h[0], 0.06, h[1]), (h[0] + h[2], 0.06, h[1]), (h[0] + h[2], 0.06, h[1] + h[3]), (h[0], 0.06, h[1] + h[3])).box_uv(r), "trim", ("#7F938F", "#8A7A68")[f % 2], 0.03)
                    for q in ((h[0] - 0.05, h[0], h[1], h[1] + h[3]), (h[0] + h[2], h[0] + h[2] + 0.05, h[1], h[1] + h[3]), (h[0] - 0.05, h[0] + h[2] + 0.05, h[1] + h[3], h[1] + h[3] + 0.06)):
                        a.put(box(q[0], q[1], -0.03, 0.06, q[2], q[3], "k", 0.3), "trim", "#B9B5AA", 0)
                    a.put(box(h[0] + 0.40, h[0] + 0.50, -0.02, 0.0, h[1] + h[3] + 0.18, h[1] + h[3] + 0.28, "k"), "lamp", "#FFFFFF", 0)
            a.put(cbox(r, 0.0, W, y1 - yc, 0.0, zb - (0.16 if f else 0.35), zb, 0.02), "trim", "#CFC8BA", 0.01)
            a.put(box(0.0, W, y1 - yc, y1 - yc + 0.10, zb + (0.0 if f else -0.1), zb + 1.10, "b", 0.15, r), "wall", c["low"], 0.01, occ=0.22)
            beam(a, (0, y1 - yc + 0.05, zb + 1.13), (W, y1 - yc + 0.05, zb + 1.13), 0.14, 0.06, "trim", "#B4B0A5", segs=1)
            for i in range(0, m + 1, 2):
                a.put(box(i * u - 0.12 + (0.12 if i == 0 else -0.12 if i == m else 0), i * u + 0.12 + (0.12 if i == 0 else -0.12 if i == m else 0), y1 - yc + 0.10, y1 - yc + 0.32, zb, zb + fh - 0.16, "bt", 0.2), "trim", "#D9D1C2", 0)
    for k in "L":                                                                         # 西山墙：两列小窗
        HL = [(q, 0.15 + f * fh + 0.95, 0.8, 1.0) for f in range(n) for q in (1.6, 5.0)]
        with a.at(*S_[k][:2]):
            wall(a, y1 - y0, 0.15, z, c["wall"], HL, step=2.6)
            for h in HL:
                window(a, *h, lite=True, panes=1, frame="#C9C7BF")
    # 顶板、女儿墙、楼梯间
    zt = 0.15 + n * fh
    for q in ((x0 - 0.05, xs, yb - 0.02, y1), (x0 - 0.05, xs, y1, yc + 0.02)):
        a.put(cbox(r, *q, zt - 0.05, zt + 0.16, 0.03), "trim", "#D2CABB", 0)
    a.put(poly([(x0, y0, zt + 0.17), (xs, y0, zt + 0.17), (xs, y1, zt + 0.17), (x0, y1, zt + 0.17)]), "trim", c["roof"], 0, occ=0.3)
    for p, q in (((x0, y0), (xs, y0)), ((xs, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        beam(a, (*p, zt + 0.42), (*q, zt + 0.42), 0.16, 0.60, "wall", c["low"], segs=3, bevel=0.025, occ=0.3)
    T_, zs = sides(xs, x1, y0, yc), z + 2.3
    ys = yc - y0
    for k, L_ in (("F", x1 - xs), ("R", ys), ("B", x1 - xs), ("L", ys)):
        H = [(0.75, 1.0 + f * fh + 0.6, 1.1, 1.3) for f in range(n)] if k == "F" else [(3.6, 1.2 + f * fh + 0.4, 1.5, 0.9) for f in range(n)] if k == "R" else []
        with a.at(*T_[k][:2]):
            wall(a, L_, zt if k == "L" else 0.15, zs, "#D6C3A8", H, step=2.8, eave=False)
            for h in H:
                window(a, *h, lite=True, cell="stair", lit=True, panes=1, frame="#C9C7BF")
    a.put(cbox(r, xs - 0.08, x1 + 0.08, y0 - 0.08, yc + 0.08, zs - 0.05, zs + 0.16, 0.03), "trim", c["roof"], 0)
    a.put(cbox(r, xs + 0.45, x1 - 0.35, y0 - 1.1, y0, 2.45, 2.60, 0.02), "trim", "#C9C2B3", 0)
    with a.at((xs, y0, 0)):
        a.put(quad((0.75, -0.02, 0.2), (1.85, -0.02, 0.2), (1.85, -0.02, 2.3), (0.75, -0.02, 2.3), glass_uv("stair")), "glass", "#FFFFFF", 0)
    for x in (-6.8, -5.0):                                                               # 屋顶水箱
        for dx in (-0.6, 0.6):
            for dy in (-0.6, 0.6):
                bar(a, (x + dx, 0.6 + dy, zt + 0.15), (x + dx, 0.6 + dy, zt + 1.05), 0.09, None, "trim", STEEL, up=(0, 1, 0), caps=False)
        a.put(cbox(r, x - 0.8, x + 0.8, -0.2, 1.4, zt + 1.05, zt + 2.45, 0.06), "trim", "#D5D2C4", 0.02)
        a.put(K.lathe([(0.30, 0), (0.30, 0.12), (0.001, 0.16)], 8).move(x, 0.6, zt + 2.45), "trim", "#AEB0A9", 0)
    dish(a, 4.0, 1.2, zt + 0.2, 0.3)
    dish(a, 11.5, 1.0, zs + 0.1, 1.1)
    return ([(x0, xs, y0, y1, 0, zt + 0.17), (xs, x1, y0, yc, 0, zs + 0.16), (x0, xs, yb, y0, 0, zt), (x0, xs, y1, yc, 0, zt)], [flat_walk(x0, xs, yb, yc, zt + 0.18), flat_walk(xs, x1, y0, yc, zs + 0.17)])


def Flat8(a, d, c):
    """八层窄楼：左边一摞阳台，右边一列窗，竖招牌，屋顶机房和水箱，背后折返楼梯。"""
    x0, x1, y0, y1, fh, n, z = (d[k] for k in ("x0", "x1", "y0", "y1", "fh", "n", "z"))
    r, S_, W, D = a.rng, sides(x0, x1, y0, y1), x1 - x0, y1 - y0
    a.put(cbox(r, x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05, -0.3, 0.16, 0.03), "trim", "#A9A59B", 0)
    g = 3.35                                                                             # 一层层高
    zz = [g + f * (z - 0.35 - g) / (n - 1) for f in range(n)]
    HF = [(0.55, zz[f] + 0.12, 2.7, 1.95) for f in range(n - 1)] + [(5.75, zz[f] + 0.85, 2.0, 1.15) for f in range(n - 1)]
    HG = [(0.45, 0.35, 4.3, 2.3), (5.75, 0.16, 2.0, 2.35)]
    with a.at(S_["F"][0], 0.0):
        wall(a, W, 0.1, g, "#8E8478", HG, step=2.8, dirt=False)
        wall(a, W, g, z, c["wall"], HF, step=2.8, dirt=False, eave=False)
        window(a, *HG[0], cell="office", lit=True, panes=3, frame="#6E7476", lite=True)
        lattice_door(a, HG[1][0], HG[1][2], HG[1][3], 0.16, "#6E7476", "stair", bars=0)
        a.put(cbox(r, 5.35, 8.2, -1.25, 0, 2.75, 2.92, 0.02), "trim", "#C9C2B3", 0)
        for h in HF:
            window(a, *h, lite=True, frame="#B9B5AA", panes=2, sill=h[2] < 2.5)
        for f in range(n - 1):
            zb = zz[f]
            a.put(cbox(r, 0.10, 4.55, -1.15, 0, zb - 0.14, zb, 0.02), "trim", "#D6CABA", 0.01)
            a.put(box(0.10, 4.55, -1.15, -1.06, zb, zb + 1.05, "b", 0.15, r), "wall", c["low"], 0.02, occ=0.22)
            for q in ((0.10, 0.19), (4.46, 4.55)):
                a.put(box(q[0], q[1], -1.06, 0, zb, zb + 1.05, "bk", 0.15, r), "wall", c["low"], 0.02, occ=0.22)
            beam(a, (0.06, -1.105, zb + 1.08), (4.59, -1.105, zb + 1.08), 0.13, 0.06, "trim", "#B4AA9C")
            if r.random() < 0.5:
                rod(a, [(0.4, -0.7, zb + 1.95), (4.2, -0.7, zb + 1.95)], 0.016, "trim", STEEL, 4)
                for k in range(int(r.integers(2, 5))):
                    cloth(a, 0.7 + k * 0.72, zb + 1.95, 0.52, r.uniform(0.5, 0.85), ("#F1EDE2", "#B9CDD8", "#E8C9C2", "#E4CD8E")[int(r.integers(4))], -0.7, 0.04, nu=1, nv=2)
            a.put(cbox(r, 3.55, 4.25, -0.45, -0.12, zb, zb + 0.55, 0.02), "trim", "#D9D6CB", 0.02)
        for u in (5.05, 8.55):                                                           # 竖向装饰肋
            beam(a, (u, -0.05, g), (u, -0.05, z + 0.3), 0.26, 0.16, "trim", "#C9AF98", up=(0, 1, 0), segs=4, occ=0.2)
        # 竖招牌
        a.put(cbox(r, 8.72, 8.90, -1.15, -0.25, 5.0, 9.6, 0.02), "trim", "#8B9392", 0)
        for s, u in ((1, 8.914), (-1, 8.706)):
            for pic, zl, zh in (("v_hana", 7.75, 9.55), ("v_shokudo", 5.05, 7.70)):
                P = [(u, -1.11, zl), (u, -0.29, zl), (u, -0.29, zh), (u, -1.11, zh)]
                a.put(quad(*(P if s > 0 else [P[1], P[0], P[3], P[2]]), sign_uv(pic)), "signlit", "#FFFFFF", 0)
        for q in (5.4, 7.7, 9.2):
            bar(a, (8.81, -0.25, q), (8.7, 0.1, q), 0.06, None, "trim", STEEL)
    for k, qs in (("R", (2.2, 7.4)), ("L", (2.4, 7.2)), ("B", (1.0,))):
        L_ = S_[k][2]
        H = [(q, zz[f] + 0.9, 1.3 if k != "B" else 1.6, 1.05) for f in range(n - 1) for q in qs]
        with a.at(*S_[k][:2]):
            wall(a, L_, 0.1, z, c["wall"], H, step=2.9, eave=False)
            for h in H:
                window(a, *h, lite=True, frame="#B9B5AA", panes=2, cell="frost" if k == "B" else None)
    with a.at(S_["B"][0], pi):                                                           # 折返楼梯
        u0, u1 = 4.4, 8.4
        for f in range(n - 1):
            zb, zm, zt = (zz[f - 1] if f else 0.1), 0, zz[f]
            zm = (zb + zt) / 2
            for (p, q, yy) in (((u0 + 0.9, zb), (u1 - 0.9, zm), -0.45), ((u1 - 0.9, zm), (u0 + 0.9, zt), -1.30)):
                bar(a, (p[0], yy, p[1]), (q[0], yy, q[1]), 0.80, 0.12, "trim", "#A9A8A0", caps=False)
                bar(a, (p[0], yy - 0.42, p[1] + 0.62), (q[0], yy - 0.42, q[1] + 0.62), 0.04, 0.85, "trim", "#8FA39E", caps=False)
            a.put(box(u1 - 0.9, u1, -1.75, 0, zm - 0.12, zm, "", 0.2), "trim", "#B5B2A8", 0)
            a.put(box(u0, u0 + 0.9, -1.75, 0, zt - 0.12, zt, "", 0.2), "trim", "#B5B2A8", 0)
            a.put(box(u1 - 0.04, u1, -1.75, 0, zm, zm + 1.0, "b", 0.2), "trim", "#8FA39E", 0)
            a.put(box(u0, u0 + 0.04, -1.75, 0, zt, zt + 1.0, "b", 0.2), "trim", "#8FA39E", 0)
        for u in (u0 + 0.05, u1 - 0.05):
            for yy in (-1.70, -0.05):
                bar(a, (u, yy, 0), (u, yy, zz[n - 2] + 1.0), 0.10, None, "trim", "#8E958F", up=(0, 1, 0), caps=False)
    # 屋顶
    a.put(poly([(x0, y0, z - 0.30), (x1, y0, z - 0.30), (x1, y1, z - 0.30), (x0, y1, z - 0.30)]), "trim", c["roof"], 0, occ=0.3)
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        beam(a, (*p, z + 0.06), (*q, z + 0.06), 0.24, 0.16, "trim", c["low"], segs=2, bevel=0.02)
    inner(a, x0, x1, y0, y1, z - 0.35, z + 0.10, c["wall"])
    a.put(cbox(r, 0.4, 3.6, 0.6, 4.6, z - 0.3, z + 2.3, 0.04), "wall", c["wall"], 0, occ=0.3)
    a.put(cbox(r, 0.3, 3.7, 0.5, 4.7, z + 2.3, z + 2.45, 0.03), "trim", c["roof"], 0)
    a.put(box(1.4, 2.3, 0.56, 0.60, z - 0.3, z + 1.7, "k", 0.2), "trim", "#8E9A94", 0)
    for dx in (-3.2, -1.7):
        for dy in (0.9, 2.4):
            bar(a, (dx, dy, z - 0.3), (dx, dy, z + 0.75), 0.10, None, "trim", STEEL, up=(0, 1, 0), caps=False)
    a.put(K.lathe([(0.001, 0), (1.0, 0.0), (1.02, 0.1), (1.0, 1.45), (0.55, 1.68), (0.001, 1.72)], 12).move(-2.45, 1.65, z + 0.75), "trim", "#D5D2C4", 0, smooth=True)
    dish(a, 3.0, 3.8, z + 2.4, 0.4)
    return ([(x0, x1, y0, y1, 0, z - 0.25), (0.4, 3.6, 0.6, 4.6, z - 0.3, z + 2.45), (x0 + 0.1, x0 + 4.55, y0 - 1.15, y0, g - 0.2, z), (x0, x0 + 4.0, y1, y1 + 1.75, 0, zz[n - 2] + 1.0)],
            [flat_walk(x0, x1, y0, y1, z - 0.29), flat_walk(0.3, 3.7, 0.5, 4.7, z + 2.46)])


def roller(a, x, w, h, z=0.1, col="#C3CCC8", d=0.16, n=14):
    """卷帘门：一条条横棱。"""
    zs = np.linspace(z, z + h, n + 1)
    V, F = [], []
    for i in range(n):
        b = len(V)
        V += [(x, d - 0.035, zs[i]), (x + w, d - 0.035, zs[i]), (x + w, d, zs[i + 1]), (x, d, zs[i + 1]), (x, d, zs[i]), (x + w, d, zs[i])]
        F += [(b, b + 1, b + 2, b + 3), (b + 4, b + 5, b + 1, b)]
    a.put(K.Piece(V, F, np.tile([0.0, 0.4], n)).box_uv(a.rng), "trim", col, 0, k=1 + np.repeat(a.rng.normal(0, 0.03, n), 6), occ=0.35)
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h)]
    a.put(K.Piece(V, [(1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "trim", "#8E8B82", 0, k=np.full(8, 0.7))
    a.put(cbox(a.rng, x - 0.12, x + w + 0.12, -0.26, 0.0, z + h, z + h + 0.40, 0.03), "trim", "#8FA3A5", 0.02)
    for u in (x - 0.10, x + w):
        a.put(box(u, u + 0.10, -0.05, 0, z, z + h, "k", 0.35), "trim", "#7E8E90", 0)


def Depot(a, d, c):
    """单层仓库：浅米色波纹板墙，两扇卷帘门，低坡金属顶带通风器。"""
    x0, x1, y0, y1, z, tan, ov = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov"))
    S_, top = sides(x0, x1, y0, y1), z + ov * tan - 0.15
    a.put(cbox(a.rng, x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, -0.3, 0.45, 0.03), "trim", "#ABA79D", 0)
    a.put(box(x0 + 1.5, x0 + 13.6, y0 - 0.10, y0 - 0.079, 0.0, 0.46, "kb"), "trim", "#8E8B82", 0)
    F1 = [(1.8, 0.10, 4.6, 4.1), (8.0, 0.10, 4.6, 4.1), (14.6, 0.48, 0.95, 2.05), (16.4, 1.3, 2.4, 1.15)]
    for k in "FRBL":
        L_ = S_[k][2]
        hi = [(q, 4.35, 1.7, 0.75) for q in (np.arange(1.6, L_ - 2, 3.4) if k != "F" else (14.6, 17.0))]
        H = (F1 if k == "F" else []) + hi
        with a.at(*S_[k][:2]):
            wall(a, L_, 0.1 if k == "F" else 0.40, top, c["wall"], H, "corr", step=2.4)
            for h in hi:
                window(a, *h, lite=True, cell="office", panes=2, frame="#B4B2A8", lit=a.rng.random() < 0.4)
            for u in np.arange(2.5, L_ - 1, 2.5):                                          # 板缝压条
                if not any(h[0] - 0.05 < u < h[0] + h[2] + 0.05 for h in H):
                    a.put(box(u - 0.035, u + 0.035, -0.035, 0, 0.42, top, "kbt", 0.4), "trim", "#D9CDAE", 0.02)
            beam(a, (0, -0.03, 0.52), (L_, -0.03, 0.52), 0.06, 0.12, "trim", "#B9AE94", segs=3) if k != "F" else None
            if k in "RL":
                gable(a, y1 - y0, top, tan, c["wall"], "corr", n=8)
                a.put(cbox(a.rng, (y1 - y0) / 2 - 0.55, (y1 - y0) / 2 + 0.55, -0.08, 0, top + 0.12, top + 0.72, 0.02), "trim", "#9AA5A5", 0)
                for i in range(4):
                    a.put(box((y1 - y0) / 2 - 0.47, (y1 - y0) / 2 + 0.47, -0.10, -0.08, top + 0.20 + i * 0.12, top + 0.25 + i * 0.12, "k", 0.2), "trim", "#7E8A8B", 0)
            if k == "F":
                roller(a, *F1[0][:1], F1[0][2], F1[0][3])
                roller(a, *F1[1][:1], F1[1][2], F1[1][3])
                door(a, 14.6, z=0.48, col="#7F9698", glass="frost", frame="#9AA5A5")
                window(a, *F1[3], cell="office", lit=True, frame="#C9C7BF", hood="#8FA3A5")
                a.put(slab([(1.4, 0, 5.05), (13.0, 0, 5.05), (13.0, -1.6, 4.80), (1.4, -1.6, 4.80)], 0.10), "corr", c["roof"], 0)
                for u in (1.5, 7.2, 12.9):
                    bar(a, (u, -1.5, 4.72), (u, 0, 4.25), 0.07, None, "trim", STEEL)
                a.put(cbox(a.rng, 14.3, 15.9, -0.9, 0, -0.2, 0.44, 0.03), "trim", "#BDB8AC", 0)
                a.put(cbox(a.rng, 14.5, 15.7, -1.3, -0.9, -0.2, 0.22, 0.03), "trim", "#C5C0B4", 0)
                for u in (1.45, 6.75, 7.65, 12.95):                                          # 防撞柱
                    for i in range(5):
                        a.put(K.lathe([(0.08, i * 0.18), (0.08, (i + 1) * 0.18)], 8).move(u, -0.55, 0), "trim", ("#E3B24C", "#46474A")[i % 2], 0, smooth=True)
                    a.put(K.lathe([(0.08, 0.90), (0.05, 0.95), (0.001, 0.96)], 8).move(u, -0.55, 0), "trim", "#E3B24C", 0, smooth=True)
                for i, (u, v) in enumerate(((17.0, -0.55), (17.7, -0.6), (17.35, -0.56))):
                    crate(a, u, v, 0.0 if i < 2 else 0.52, 0.62, 0.6, 0.5, None, ("#B08E64", "#A5845C", "#BB9A70")[i], 0.1 * i)
    corners(a, x0, x1, y0, y1, 0.42, top, "#D2C6A6", 0.16)
    zr = gable_roof(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], nu=10, mat="corr", board="#A9B4B5", soff="#D9D3C2", gutter="#9AA5A5")
    for x in (-5.5, 0.0, 5.5):                                                           # 屋脊通风器
        a.put(K.lathe([(0.30, -0.15), (0.28, 0.25), (0.48, 0.35), (0.50, 0.60), (0.30, 0.78), (0.001, 0.82)], 10).move(x, 0, zr), "trim", "#B9BFBC", 0.02, smooth=True)
    for x, y in ((x0 + 0.3, y0 - 0.10), (x0 + 7.4, y0 - 0.10), (x1 - 0.3, y0 - 0.10), (x0 + 0.3, y1 + 0.10), (x1 - 0.3, y1 + 0.10)):
        pipe(a, x, y, 0.1, z - 0.05, "#B9B3A0", 0.055)
    ac(a, x1 + 0.28, -3.0, 0, pi / 2)
    ac(a, x1 + 0.28, -2.0, 0, pi / 2)
    return ([(x0, x1, y0, y1, 0, z + 0.1), (x0 + 1.4, x0 + 13.0, y0 - 1.6, y0, 4.7, 5.05)], [gable_walk(x0, x1, y0, y1, ov, d["ox"], z, tan)])


def Barnlet(a, d, c):
    """农家小仓：立板墙，褪色青绿铁皮顶，推拉木门，旁边一间堆柴的披棚。"""
    x0, x1, y0, y1, z, tan, ov = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov"))
    S_, top, r = sides(x0, x1, y0, y1), z + ov * tan - 0.14, a.rng
    for x in (x0 + 0.12, 0, x1 - 0.12):
        for y in (y0 + 0.12, y1 - 0.12):
            a.put(K.stone(r, 0.40, 0.40, 0.34, n=2, corner=0.4).move(x, y, 0.05), "trim", "#A19E94", 0.03)
    a.put(box(x0 + 0.07, x1 - 0.07, y0 + 0.07, y1 - 0.07, 0.18, top, "tb"), "wood", "#5E4B3C", 0)
    H = dict(F=[(1.25, 0.2, 1.6, 1.95)], R=[(1.2, 1.2, 0.9, 0.7)], L=[], B=[(1.7, 1.25, 1.0, 0.7)])
    for k in "FRLB":
        with a.at(*S_[k][:2]):
            siding(a, S_[k][2], 0.18, top + 0.02, c["wall"], H[k], 0.21, vertical=True)
            for zz in (0.24, top - 0.04):
                beam(a, (0, -0.035, zz), (S_[k][2], -0.035, zz), 0.05, 0.13, "wood", c["low"], segs=2)
            for h in H[k]:
                if k != "F":
                    window(a, *h, frame="#7C624C", panes=2, cell="sky", d=0.02, lit=k == "R")
            if k in "RL":
                L_ = y1 - y0
                a.put(poly([(0, 0, top), (L_, 0, top), (L_ / 2, 0, top + L_ / 2 * tan)]), "wood", "#5E4B3C", 0)
                n = 14
                for i in range(n):                                                      # 山花立板
                    u0, u1 = L_ * i / n, L_ * (i + 1) / n
                    t0, t1 = [top + min(q, L_ - q) * tan for q in (u0, u1)]
                    e = r.uniform(0.02, 0.035)
                    p = K.Piece([(u0 + .004, -e, top), (u1 - .004, -e, top), (u1 - .004, -e, t1), (u0 + .004, -e, t0)], [(0, 1, 2, 3)], [0.1], np.array([(top, u0), (top, u1), (t1, u1), (t0, u0)]))
                    a.put(p, "wood", c["wall"], 0.07, occ=0.35)
    corners(a, x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, 0.1, top, c["low"], 0.12, "wood")
    with a.at(S_["F"][0], 0.0):                                                          # 推拉门：滑轨、五块板、斜撑
        for i in range(5):
            u = 1.05 + i * 0.35
            p = box(u + 0.004, u + 0.346, -0.10, -0.06, 0.22, 2.12, "k", 0.0, r)
            p.uv = np.array([(p.V[j][2] + i * 1.3, p.V[j][0]) for f in p.F for j in f])
            a.put(p, "wood", "#A07A54", 0.06)
        for zz in (0.42, 1.92):
            beam(a, (1.05, -0.115, zz), (2.80, -0.115, zz), 0.03, 0.12, "wood", "#7C5E44")
        beam(a, (1.12, -0.115, 0.48), (2.72, -0.115, 1.86), 0.03, 0.12, "wood", "#7C5E44")
        beam(a, (0.6, -0.10, 2.20), (3.9, -0.10, 2.20), 0.05, 0.09, "trim", "#6B6E6C")
        for u in (1.3, 2.5):
            a.put(box(u - 0.03, u + 0.03, -0.14, -0.10, 2.0, 2.24, "k"), "trim", DARK, 0)
        bar(a, (2.62, -0.14, 0.95), (2.62, -0.14, 1.25), 0.03, None, "trim", DARK, up=(0, 1, 0))
        rod(a, [(0.45, -0.32, 0.02), (0.50, -0.06, 1.55)], 0.016, "wood", "#B08E64")            # 靠墙的锄头和竹耙
        a.put(box(0.36, 0.56, -0.38, -0.30, 0.0, 0.05, "", 0.4), "trim", "#6B6E6C", 0)
        rod(a, [(0.80, -0.30, 0.02), (0.74, -0.06, 1.65)], 0.015, "wood", "#A5845C")
        for i in range(5):
            bar(a, (0.80, -0.30, 0.20), (0.68 + i * 0.06, -0.33, 0.0), 0.012, None, "wood", "#A5845C", caps=False)
    zr = gable_roof(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], nu=5, mat="corr", board="#7C624C", soff="#8A6E54", gutter=None)
    # 披棚与柴垛
    xs = x1 + 1.35
    for y in (y0 + 0.25, y1 - 0.25):
        beam(a, (xs - 0.1, y, 0), (xs - 0.1, y, 1.72), 0.10, 0.10, "wood", c["low"], up=(0, 1, 0))
    beam(a, (xs - 0.1, y0 + 0.05, 1.74), (xs - 0.1, y1 - 0.05, 1.74), 0.09, 0.10, "wood", c["low"])
    up = unit(A3(-1, 0, 0.32))
    sheetroof(a, (xs + 0.15, y0 - 0.1, 1.76), (0, 1, 0), up, y1 - y0 + 0.2, 1.62 * math.hypot(1, 0.32), "#A98A72", "corr", 4, 2)
    a.put(poly([(xs + 0.15, y0 - 0.1, 1.75), (x1 - 0.1, y0 - 0.1, 2.25), (x1 - 0.1, y1 + 0.1, 2.25), (xs + 0.15, y1 + 0.1, 1.75)]), "wood", "#7C624C", 0)
    for j in range(6):
        for i in range(8 - j % 2):
            y = y0 + 0.55 + (i + 0.5 * (j % 2)) * 0.27
            p = K.tube([(x1 + 0.25, y, 0.13 + j * 0.225), (xs - 0.15 + r.uniform(-0.05, 0.05), y, 0.13 + j * 0.225)], r.uniform(0.105, 0.13), 6)
            a.put(p, "wood", ("#A88762", "#9A7B5A", "#B4936C")[int(r.integers(3))], 0.06)
    bush(a, (x0 - 0.35, y0 + 0.5, 0.25), (0.35, 0.4, 0.3), 26, ("#79AB54", "#8BBB5C", "#68994C"), 0.18, 0.02)
    bush(a, (x0 - 0.30, y1 - 0.4, 0.22), (0.3, 0.35, 0.26), 20, ("#79AB54", "#8BBB5C"), 0.17, 0.02, "#E9B64A")
    return ([(x0, x1, y0, y1, 0, z + 0.2), (x1, xs, y0, y1, 0, 1.75)],
            [gable_walk(x0, x1, y0, y1, ov, d["ox"], z, tan, 0.08), [[(xs + 0.15, y0 - 0.1, 1.80), (xs + 0.15, y1 + 0.1, 1.80), (x1 - 0.1, y1 + 0.1, 2.28), (x1 - 0.1, y0 - 0.1, 2.28)]]])


def house_warp(n):
    return warper(SEED[n], *((0.002, 0.02) if n in ("Flat5", "Flat8", "Depot") else (0.007, 0.045)))


HOUSES = [HouseA, HouseB, HouseC, HouseD, ShopA, ShopB, Flat5, Flat8, Depot, Barnlet]


def jtown(coll, only=None):
    for fn in HOUSES:
        n = fn.__name__
        if only and n not in only:
            continue
        a, at, w = Asm(n, SEED[n]), PLACE[n], house_warp(n)
        cols, walks = fn(a, DIM[n], PAL[n])
        ob = a.done(coll, at, w)
        for i, q in enumerate(cols):
            put_col(coll, n, i + 1, at, *q)
        for i, q in enumerate(walks):
            put_walk(coll, n, i + 1, at, q, w)
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        print("  %-8s 三角 %5d  占地 %.1f × %.1f × 高 %.1f  材质 %d" % (n, a.tris, *(hi - lo), len(ob.data.materials)), flush=True)


# ============================================================================ 远景剪影
class Far:
    """只有顶点色的低面剪影。col 是固有色（线性），窗面片 occ = 1 作标记。"""

    def __init__(self):
        self.V, self.F, self.c, self.o = [], [], [], []

    def poly(self, P, col, win=False):
        b = len(self.V)
        self.V += [tuple(map(float, p)) for p in P]
        self.F.append(tuple(range(b, b + len(P))))
        self.c += [K.to_lin(col)] * len(P)
        self.o += [1.0 if win else 0.0] * len(P)

    def box(self, x0, x1, y0, y1, z0, z1, col, faces="frkl", top=None):
        Q = dict(f=[(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], r=[(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
                 k=[(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], l=[(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
                 t=[(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], b=[(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)])
        for f in faces:
            self.poly(Q[f], top if f == "t" and top is not None else col)

    def win(self, side, u0, u1, z0, z1, col="#62808A", d=0.06):
        """side = sides() 里的一项；u 沿墙。"""
        (x, y, _), yaw, _ = side
        c, s = cos(yaw), sin(yaw)
        P = [(u0, -d, z0), (u1, -d, z0), (u1, -d, z1), (u0, -d, z1)]
        self.poly([(x + c * u - s * v, y + s * u + c * v, z) for u, v, z in P], col, True)

    def prism3(self, P, z0, z1, col):
        """三棱柱加顶，7 个三角：远看当水箱。P 逆时针。"""
        for i in range(3):
            p, q = P[i], P[(i + 1) % 3]
            self.poly([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], col)
        self.poly([(*p, z1) for p in P], col)

    def hip(self, x0, x1, y0, y1, ov, z, tan, col, soff="#CFC6B4"):
        for P in hip_walk(x0, x1, y0, y1, ov, z, tan, 0.05):
            self.poly(P, col)
        self.box(x0 - ov, x1 + ov, y0 - ov, y1 + ov, z - 0.10, z, soff, "b")

    def gable(self, x0, x1, y0, y1, ov, ox, z, tan, col, wall, soff="#B9A98E"):
        W = gable_walk(x0, x1, y0, y1, ov, ox, z, tan, 0.05)
        for P in W:
            self.poly(P, col)
            self.poly([(p[0], p[1], p[2] - 0.12) for p in P[::-1]], soff)
        zt, ym = z + ov * tan - 0.10, (y0 + y1) / 2
        zr = zt + (y1 - y0) / 2 * tan
        self.poly([(x1, y0, zt), (x1, y1, zt), (x1, ym, zr)], wall)
        self.poly([(x0, y1, zt), (x0, y0, zt), (x0, ym, zr)], wall)

    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def done(self, name, coll, at, warp, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(warp(np.array(self.V)).tolist(), [], self.F)
        me.update()
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.column_stack([np.array(self.c), np.ones(len(self.V))]).astype(np.float32).ravel())
        me.attributes.new("occ", "FLOAT", "POINT").data.foreach_set("value", np.array(self.o, np.float32))
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        ob.location = at
        coll.objects.link(ob)
        return ob


def far_mat():
    m = K.mat_plant("MAT_M5_Town_Far")                                                  # Blender 里直接读顶点色；网页端就是一张白底，不带贴图
    m["wb_web"] = json.dumps(dict(flat="#FFFFFF"))
    return m


SHOJI = "#C9C4B2"


def tone(col, k):
    """近景的瓦缝、檐影会把平均色压低一点，按实测比例折进远景的平涂色。"""
    v = K.to_lin(col) * k
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def far_shape(n, d, c):
    """十种房屋的远景版：占地、檐高、朝向都取自 DIM，颜色取自 PAL。"""
    f = Far()
    x0, x1, y0, y1 = d["x0"], d["x1"], d["y0"], d["y1"]
    c = dict(wall=tone(c["wall"], 0.92), low=tone(c["low"], 0.92), roof=tone(c["roof"], 0.86 if n in ("HouseA", "HouseB", "HouseC", "ShopA") else 0.95))
    if n == "HouseA":
        S_, z = sides(x0, x1, y0, y1), d["z"]
        f.box(x0, x1, y0, y1, 0, 2.92, c["low"])
        f.box(x0, x1, y0, y1, 2.92, z, c["wall"])
        f.hip(x0, x1, y0, y1, d["ov"], z, d["tan"], c["roof"])
        zt = 2.66 + 1.45 * 0.34
        f.poly([(x0 + .25, y0 - 1.45, 2.72), (x0 + 3.05, y0 - 1.45, 2.72), (x0 + 3.05, y0, zt), (x0 + .25, y0, zt)], c["roof"])
        f.box(x0 + .35, x0 + 2.95, y0 - 1.25, y0, 0, 0.30, "#C5C0B4", "ft")
        f.box(x0 + 3.95, x0 + 7.70, y0 - 1.15, y0, 2.90, 4.10, "#E4DBC8", "frlt", "#8E8A80")
        for k, w in (("F", ((.75, 2.5, .42, 2.4), (4.45, 6.95, .5, 2.5), (.85, 2.5, 3.75, 4.85), (4.7, 6.7, 4.1, 5.1))), ("R", ((1.0, 2.5, 1.25, 2.25), (1.0, 2.5, 3.75, 4.8))),
                     ("L", ((4.7, 6.2, 1.2, 2.2), (1.1, 2.6, 3.75, 4.8))), ("B", ((2.8, 4.3, 1.3, 2.15), (1.2, 2.7, 3.75, 4.8), (5.2, 6.7, 3.75, 4.8)))):
            for q in w:
                f.win(S_[k], *q)
    elif n == "HouseB":
        yf, z, tan, ov, zp = d["yf"], d["z"], d["tan"], d["ov"], d["zp"]
        L_, U = sides(x0, x1, yf, y1), sides(x0, x1, y0, y1)
        ze = zp + (y0 - yf + .55) * .42
        f.box(x0, x1, yf, y1, 0, 1.18, c["low"])
        f.box(x0, x1, yf, y1, 1.18, 2.75, c["wall"])
        f.box(x0, x1, y0, y1, 2.75, z + ov * tan - 0.10, c["wall"])
        f.gable(x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], c["wall"])
        P = [(x0 - .35, yf - .55, zp + .05), (x1 + .35, yf - .55, zp + .05), (x1 + .35, y0, ze + .05), (x0 - .35, y0, ze + .05)]
        f.poly(P, c["roof"])
        f.poly([(p[0], p[1], p[2] - .12) for p in P[::-1]], "#B9A98E")
        f.win(L_["F"], 4.85, 6.65, .4, 2.4, "#94816A")
        f.win(L_["F"], .75, 3.65, .95, 2.3, SHOJI)
        for q in ((.8, 3.0, 3.72, 4.87), (5.0, 6.7, 3.72, 4.87)):
            f.win(U["F"], *q)
        for k in "RL":
            f.win(L_[k], 1.0, 2.5, 1.35, 2.3)
            f.win(U[k], 2.1, 3.6, 3.7, 4.75)
        f.win(L_["B"], .8, 2.4, 1.35, 2.3)
        for q in ((.9, 2.4, 3.7, 4.75), (4.9, 6.5, 3.7, 4.75)):
            f.win(U["B"], *q)
    elif n == "HouseC":
        S_, z, ov, g, tan = sides(x0, x1, y0, y1), d["z"], d["ov"], d["hip"], d["tan"]
        f.box(x0, x1, y0, y1, 0, 1.0, c["low"])
        f.box(x0, x1, y0, y1, 1.0, z, c["wall"])
        zr, a0, a1 = irimoya(None, d, None, False)
        X0, X1, Y0, Y1, u = x0 - ov, x1 + ov, y0 - ov, y1 + ov, 0.05
        zg = z + g * tan
        for s in (1, -1):
            YY = lambda y: y * s
            for P in ([(X0, Y0, z + u), (X1, Y0, z + u), (a1, Y0 + g, zg + u), (a0, Y0 + g, zg + u)], [(a0 - .3, Y0 + g, zg + u), (a1 + .3, Y0 + g, zg + u), (a1 + .3, 0, zr + u), (a0 - .3, 0, zr + u)]):
                P = [(x, YY(y), h) for x, y, h in P]
                f.poly(P if s > 0 else P[::-1], c["roof"])
        f.poly([(X1, Y0, z + u), (X1, Y1, z + u), (a1, Y1 - g, zg + u), (a1, Y0 + g, zg + u)], c["roof"])
        f.poly([(X0, Y1, z + u), (X0, Y0, z + u), (a0, Y0 + g, zg + u), (a0, Y1 - g, zg + u)], c["roof"])
        f.poly([(a1, Y0 + g, zg), (a1, Y1 - g, zg), (a1, 0, zr)], "#B8A78E")
        f.poly([(a0, Y1 - g, zg), (a0, Y0 + g, zg), (a0, 0, zr)], "#B8A78E")
        f.box(X0, X1, Y0, Y1, z - .12, z, "#A48C6E", "b")
        f.box(x0 + 4.25, x0 + 10.2, y0 - .8, y0, 0, .45, "#A88862", "ft")
        f.win(S_["F"], 1.15, 3.0, .46, 2.46, "#94816A")
        f.win(S_["F"], 4.4, 10.0, .52, 2.47, SHOJI)
        for k, w in (("R", (1.2, 3.0)), ("L", (1.0, 2.6)), ("L", (4.4, 6.0)), ("B", (1.0, 2.6)), ("B", (5.8, 7.2)), ("B", (8.3, 9.9))):
            f.win(S_[k], *w, 1.15, 2.25)
    elif n == "HouseD":
        xm, ym, z, zb, z2 = (d[k] for k in ("xm", "ym", "z", "zb", "z2"))
        A, B_ = sides(x0, xm, y0, y1), sides(xm, x1, ym, y1)
        w = c["wall"]
        f.poly([(x0, y0, 0), (xm, y0, 0), (xm, y0, z), (x0, y0, z)], w)
        f.poly([(xm, y1, 0), (x0, y1, 0), (x0, y1, zb), (xm, y1, zb)], w)
        f.poly([(x0, y1, 0), (x0, y0, 0), (x0, y0, z), (x0, y1, zb)], w)
        f.poly([(xm, y0, 0), (xm, y1, 0), (xm, y1, zb), (xm, y0, z)], w)
        f.box(xm, x1, ym, y1, 0, z2, c["low"], "fr")
        f.box(xm, x1, ym, y1, 0, z2, w, "k")
        f.box(xm, x1, ym, y1, 0, z2 - .05, w, "t", c["roof"])
        t, ov = (z - zb) / (y1 - y0), .42
        P = [(x0 - .3, y0 - ov, z + ov * t + .15), (xm + .3, y0 - ov, z + ov * t + .15), (xm + .3, y1 + ov, zb - ov * t + .15), (x0 - .3, y1 + ov, zb - ov * t + .15)]
        f.poly(P, c["roof"])
        f.poly([(p[0], p[1], p[2] - .22) for p in P[::-1]], "#A9A79F")
        f.box(x0 + .45, x0 + 4.0, y0 - 1.25, y0, 2.91, 3.05, "#A5A49C", "ftb")
        f.box(xm + .2, xm + 2.15, ym - 1.15, ym, 2.72, 2.84, "#6E7476", "ftb")
        for k, q in (("F", (.8, 3.7, .45, 2.5)), ("F", (.9, 3.4, 3.18, 5.18)), ("L", (1.2, 2.8, 1.2, 2.2)), ("L", (1.1, 2.7, 3.6, 4.6)), ("L", (4.4, 5.8, 3.6, 4.6)), ("B", (.8, 2.3, 1.3, 2.2)), ("B", (3.0, 4.4, 3.6, 4.6))):
            f.win(A[k], *q)
        f.win(B_["R"], 1.4, 2.7, 1.3, 2.2)
        f.win(B_["R"], 3.2, 4.6, 3.5, 4.5)
        f.win(B_["F"], .7, 1.6, 3.5, 4.6)
    elif n == "ShopA":
        S_, z, tan, ov = sides(x0, x1, y0, y1), d["z"], d["tan"], d["ov"]
        f.box(x0, x1, y0, y1, 0, .86, c["low"])
        f.box(x0, x1, y0, y1, .86, z + ov * tan - .10, c["wall"])
        f.gable(x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], c["wall"])
        P = [(x0 + .15, y0 - 1.25, 2.30), (x1 - .15, y0 - 1.25, 2.30), (x1 - .15, y0, 2.74), (x0 + .15, y0, 2.74)]
        f.poly(P, "#DDA38F")
        f.poly([(p[0], p[1], p[2] - .1) for p in P[::-1]], "#C08C78")
        f.win(S_["F"], .98, 5.62, 2.80, 3.64, "#DDCFB0", .26)
        f.win(S_["F"], .4, 6.2, .95, 2.2, "#A8967C")
        for k, w in (("R", (1.4, 2.7)), ("L", (1.2, 2.7)), ("L", (4.8, 6.2)), ("B", (.9, 2.2)), ("B", (3.8, 5.4))):
            f.win(S_[k], *w, 1.35, 2.25)
    elif n == "ShopB":
        S_, z, zf = sides(x0, x1, y0, y1), d["z"], d["zf"]
        f.box(x0, x1, y0, y1, 0, z + .33, c["wall"], "rkl")
        f.box(x0, x1, y0, y0 + .22, 0, 3.35, c["low"], "f")
        f.box(x0, x1, y0, y0 + .22, 3.35, zf, c["wall"], "f")
        f.box(x0, x1, y0, y0 + .22, z, zf + .1, c["wall"], "krlt", c["low"])
        f.box(x0, x1, y0 + .2, y1, 0, z + .28, c["roof"], "t")
        f.box(-.6, .7, 2.2, 3.2, z, z + .75, "#C5C6BE", "frklt")
        P = [(x0 + .2, y0 - 1.15, 2.30), (x1 - .2, y0 - 1.15, 2.30), (x1 - .2, y0, 2.74), (x0 + .2, y0, 2.74)]
        f.poly(P, "#A3BFB6")
        f.win(S_["F"], .35, 5.85, 2.78, 3.86, "#5D8E96", .18)
        f.win(S_["F"], .35, 5.9, .45, 2.55, "#B8A284")
        for k, w in (("F", (.75, 2.65)), ("F", (3.55, 5.45)), ("R", (2.0, 3.5)), ("R", (5.6, 7.1)), ("L", (1.6, 3.1)), ("L", (5.4, 6.9)), ("B", (.9, 2.4)), ("B", (3.8, 5.3))):
            f.win(S_[k], *w, 4.1, 5.2)
        f.box(x1 - .22, x1 - .04, y0 - .95, y0 - .25, 3.95, 6.75, "#4F8A93", "rl")
    elif n == "Flat5":
        xs, yb, yc, fh, z = (d[k] for k in ("xs", "yb", "yc", "fh", "z"))
        zt, S_ = .15 + 5 * fh, sides(x0, xs, y0, y1)
        f.box(x0, xs, y0, y1, 0, zt + .55, c["wall"], "fkl")
        f.box(xs, x1, y0, yc, 0, z + 2.45, "#D6C3A8", "frkt", c["roof"])
        f.poly([(xs, yc, zt), (xs, y0, zt), (xs, y0, z + 2.45), (xs, yc, z + 2.45)], "#D6C3A8")
        f.box(x0, xs, yb, yc, 0, zt + .40, c["wall"], "t", c["roof"])
        for i in range(5):
            zz = .15 + i * fh
            f.poly([(x0, yb, zz - .16), (xs, yb, zz - .16), (xs, yb, zz + 1.13), (x0, yb, zz + 1.13)], c["low"])
            m = xs - x0
            f.win(S_["F"], .5, m * (.48 if i else .97), zz + 1.2, zz + 2.1, "#7F8F8C")
            if i:                                                                         # 首层省几片：前窗并成一条，后面的栏板贴着地看不见
                f.win(S_["F"], m * .52, m - .5, zz + 1.2, zz + 2.1, "#7F8F8C")
                f.poly([(xs, yc, zz - .16), (x0, yc, zz - .16), (x0, yc, zz + 1.13), (xs, yc, zz + 1.13)], c["low"])
                f.win(S_["B"], .5, m - .5, zz + 1.2, zz + 1.9, "#7C9296")
        f.prism3([(-7.6, -.2), (-4.2, -.2), (-5.9, 1.6)], zt + .38, zt + 2.45, "#D5D2C4")
    elif n == "Flat8":
        S_, z, g = sides(x0, x1, y0, y1), d["z"], 3.35
        zz = [g + i * (z - .35 - g) / 7 for i in range(8)]
        f.box(x0, x1, y0, y1, 0, z + .14, c["wall"])
        f.box(x0, x1, y0, y1, 0, z + .08, c["wall"], "t", c["roof"])
        f.box(.4, 3.6, .6, 4.6, z - .1, z + 2.45, c["wall"], "frklt", c["roof"])
        f.box(x0 + .1, x0 + 4.55, y0 - 1.15, y0, g, z - 1.9, c["low"], "rl")
        for i in range(7):
            f.poly([(x0 + .1, y0 - 1.15, zz[i] - .14), (x0 + 4.55, y0 - 1.15, zz[i] - .14), (x0 + 4.55, y0 - 1.15, zz[i] + 1.08), (x0 + .1, y0 - 1.15, zz[i] + 1.08)], c["low"])
            f.win(S_["F"], 5.75, 7.75, zz[i] + .85, zz[i] + 2.0)
        f.win(S_["F"], .45, 7.75, .3, 2.6, "#5F747A")
        for k, us in (("R", (4.8,)), ("L", (2.4, 7.2)), ("B", (1.0,))):                   # 侧面整列合成竖条
            for u in us:
                f.win(S_[k], u + .25, u + 1.05, g + .9, z - 1.4, "#A09A8E")
        f.prism3([(-3.5, .8), (-1.4, .8), (-2.45, 2.7)], z + .05, z + 2.4, "#D5D2C4")
    elif n == "Depot":
        S_, z, tan, ov = sides(x0, x1, y0, y1), d["z"], d["tan"], d["ov"]
        f.box(x0, x1, y0, y1, 0, z + ov * tan - .10, c["wall"])
        f.gable(x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], c["wall"], "#C9C2B0")
        P = [(x0 + 1.4, y0 - 1.6, 4.80), (x0 + 13, y0 - 1.6, 4.80), (x0 + 13, y0, 5.05), (x0 + 1.4, y0, 5.05)]
        f.poly(P, c["roof"])
        f.poly([(p[0], p[1], p[2] - .1) for p in P[::-1]], "#8C9A9C")
        for u in (1.8, 8.0):
            f.poly([(x0 + u, y0 - .05, .1), (x0 + u + 4.6, y0 - .05, .1), (x0 + u + 4.6, y0 - .05, 4.2), (x0 + u, y0 - .05, 4.2)], "#B4BDBA")
        f.win(S_["F"], 14.6, 18.7, 4.35, 5.1)
        f.win(S_["F"], 16.4, 18.8, 1.3, 2.45)
        for q in np.arange(1.6, 18, 3.4):
            f.win(S_["B"], q, q + 1.7, 4.35, 5.1)
        for k in "RL":
            for q in (1.6, 5.0, 8.4):
                f.win(S_[k], q, q + 1.7, 4.35, 5.1)
    elif n == "Barnlet":
        S_, z, tan, ov = sides(x0, x1, y0, y1), d["z"], d["tan"], d["ov"]
        f.box(x0, x1, y0, y1, 0, z + ov * tan - .10, c["wall"])
        f.gable(x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], c["wall"], "#7C624C")
        f.poly([(x0 + 1.05, y0 - .10, .22), (x0 + 2.8, y0 - .10, .22), (x0 + 2.8, y0 - .10, 2.12), (x0 + 1.05, y0 - .10, 2.12)], "#A07A54")
        xs = x1 + 1.5
        P = [(xs, y0 - .1, 1.80), (xs, y1 + .1, 1.80), (x1 - .1, y1 + .1, 2.29), (x1 - .1, y0 - .1, 2.29)]
        f.poly(P, "#A98A72")
        f.poly([(p[0], p[1], p[2] - .1) for p in P[::-1]], "#7C624C")
        f.box(x1, xs - .3, y0 + .4, y1 - .4, 0, 1.4, "#A3845F", "frk")
        f.win(S_["R"], 1.2, 2.1, 1.2, 1.9)
        f.win(S_["B"], 1.7, 2.7, 1.25, 1.95)
    return f


def jtown_far(coll, only=None):
    mat = far_mat()
    for n in DIM:
        if only and n not in only:
            continue
        f = far_shape(n, DIM[n], PAL[n])
        f.done(n + "_far", coll, PLACE[n], house_warp(n), mat)
        print("  %-12s 三角 %3d" % (n + "_far", f.tris), flush=True)
        assert f.tris <= 70, n


# ============================================================================ 街道件
def pole_body(a, transformer=True):
    """水泥电杆 11 m：横担、绝缘子、脚钉、黄黑护套。线沿局部 X 走，横担沿 Y。返回三个挂线点。"""
    r = a.rng
    zs = np.array([-0.4, 1.5, 3.5, 5.5, 7.5, 9.5, 11.0])
    P = np.stack([0.012 * np.sin(zs * 0.6), 0.015 * np.sin(zs * 0.45 + 1), zs], 1)
    a.put(K.tube(P, 0.17 - 0.0062 * zs, 10, r, 0.004), "trim", "#BAB6AB", 0, smooth=True)
    a.put(K.lathe([(0.105, 0), (0.09, 0.05), (0.001, 0.07)], 10).move(0, 0, 10.98), "trim", "#A19D93", 0, smooth=True)
    for i in range(6):                                                                    # 护套
        a.put(K.lathe([(0.180, 0.30 + i * 0.28), (0.178, 0.30 + (i + 1) * 0.28)], 10), "trim", ("#E1B045", "#4A4A4A")[i % 2], 0.02, smooth=True)
    a.put(cbox(r, -0.09, 0.09, -0.185, -0.15, 2.35, 2.72, 0.01), "trim", "#E6E3D8", 0)
    a.put(box(-0.065, 0.065, -0.190, -0.184, 2.56, 2.66, "k"), "trim", "#4F7F6C", 0)
    for i in range(13):                                                                   # 脚钉
        z, s = 2.9 + i * 0.42, 1 if i % 2 else -1
        bar(a, (s * 0.10, 0, z), (s * 0.30, 0, z + 0.015), 0.022, None, "trim", "#8E8F8B")
    pts = [(0.0, y, 10.72) for y in (-0.95, -0.42, 0.55)]
    for z, y0, y1, w in ((10.45, -1.15, 0.75, 0.085), (9.55, -0.95, 0.55, 0.075)):         # 两道横担和斜撑
        for dx in (-0.12, 0.12):
            beam(a, (dx, y0, z), (dx, y1, z), 0.045, w, "trim", "#8F9490", bevel=0.008)
        for y in (y0 * 0.7, y1 * 0.72):
            bar(a, (0.0, y, z - 0.03), (0.0, 0.0, z - 0.52), 0.035, None, "trim", "#8F9490")
    ins = [(0.0, 0), (0.05, 0), (0.055, 0.05), (0.028, 0.06), (0.062, 0.10), (0.060, 0.14), (0.028, 0.15), (0.050, 0.19), (0.030, 0.24), (0.001, 0.245)][1:]
    for x, y, z in pts:
        a.put(box(x - 0.14, x + 0.14, y - 0.03, y + 0.03, z - 0.24, z - 0.20), "trim", "#8F9490", 0)
        a.put(K.lathe(ins, 8).move(x, y, z - 0.215), "trim", "#E9E5D9", 0.02, smooth=True)
    for y in (-0.80, -0.35, 0.40):
        a.put(K.lathe([(0.035, 0), (0.05, 0.04), (0.025, 0.07), (0.045, 0.11), (0.001, 0.14)], 7).move(0, y, 9.59), "trim", "#7E5A48", 0.02, smooth=True)
    rod(a, [(0.02, -0.18, 9.7), (0.05, -0.17, 8.0), (0.04, -0.175, 6.0), (0.03, -0.18, 2.1)], 0.020, "trim", "#6C706E", 5)   # 引下线
    if transformer:
        for z in (7.75, 8.65):
            beam(a, (-0.05, 0.0, z), (-0.05, -0.62, z), 0.30, 0.05, "trim", "#8F9490")
        a.put(K.lathe([(0.24, 0.0), (0.29, 0.05), (0.30, 0.12), (0.30, 0.86), (0.32, 0.88), (0.32, 0.94), (0.20, 1.05), (0.001, 1.08)], 12, r, 0.004).move(0, -0.52, 7.80), "trim", "#A7ACA8", 0, smooth=True)
        for i in range(8):                                                                # 散热片
            t = TAU * i / 8 + 0.2
            c = A3(cos(t), sin(t), 0)
            bar(a, c * 0.315 + [0, -0.52, 7.98], c * 0.315 + [0, -0.52, 8.58], 0.03, 0.05, "trim", "#9BA19D", up=tuple(c), caps=False)
        for q in (-0.13, 0.13):
            a.put(K.lathe([(0.04, 0), (0.055, 0.05), (0.03, 0.08), (0.05, 0.12), (0.001, 0.17)], 7).move(q, -0.52, 8.82), "trim", "#E9E5D9", 0, smooth=True)
            rod(a, [(q, -0.52, 8.97), (q * 1.6, -0.62, 9.25), (q * 0.6, -0.60, 9.52)], 0.012, "trim", "#4A4D4C", 4)
        a.put(box(-0.12, 0.12, -0.845, -0.825, 8.15, 8.40, "k", 0.2), "trim", "#E1B045", 0)
    else:
        a.put(cbox(r, -0.16, 0.16, 0.12, 0.42, 5.1, 5.75, 0.02), "trim", "#C6C6BD", 0)
    a.put(cbox(r, -0.14, 0.14, -0.36, -0.14, 3.35, 3.85, 0.02), "trim", "#C3C5BD", 0)
    return pts


def Pole(a):
    pts = pole_body(a)
    return [("wire_%d" % (i + 1), p, 0.0) for i, p in enumerate(pts)], (-0.18, 0.18, -0.18, 0.18, 0, 11.0)


def PoleLamp(a):
    pole_body(a, False)
    P = [(0, -0.08, 5.70), (0, -0.45, 6.15), (0, -1.05, 6.38), (0, -1.60, 6.42)]
    rod(a, P, 0.032, "trim", "#8F9490", 6)
    for z in (5.62, 5.80):
        a.put(cbox(a.rng, -0.17, 0.17, -0.19, 0.17, z, z + 0.05, 0.01), "trim", "#8F9490", 0)
    a.put(cbox(a.rng, -0.13, 0.13, -2.10, -1.50, 6.36, 6.50, 0.03), "trim", "#C9CBC4", 0)
    V = [(-0.11, -2.06, 6.352), (0.11, -2.06, 6.352), (0.11, -1.56, 6.352), (-0.11, -1.56, 6.352), (-0.08, -2.00, 6.30), (0.08, -2.00, 6.30), (0.08, -1.62, 6.30), (-0.08, -1.62, 6.30)]
    a.put(K.Piece(V, [(7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]).box_uv(), "lamp", "#FFFFFF", 0)
    return [("lantern", (0, -1.81, 6.28), 0.0)], (-0.18, 0.18, -0.18, 0.18, 0, 11.0)


def TrafficLight(a):
    """横式红绿灯：立杆在原点，横臂往 +X 伸到路上，灯面朝 -Y，从左到右 绿、黄、红。"""
    r, g = a.rng, "#9DA39F"
    a.put(K.lathe([(0.17, 0), (0.17, 0.05), (0.115, 0.08), (0.112, 3.0), (0.085, 6.3), (0.05, 6.36), (0.001, 6.37)], 10), "trim", g, 0, smooth=True)
    P = [(0.05, 0, 5.35), (0.9, 0, 5.72), (2.2, 0, 5.90), (4.55, 0, 5.92)]
    rod(a, P, [0.075, 0.065, 0.058, 0.045], "trim", g, 8, True)
    rod(a, [(0.05, 0, 6.15), (1.6, 0, 5.98)], 0.022, "trim", g)
    z, x0 = 5.42, 3.05
    a.put(cbox(r, x0, x0 + 1.32, -0.13, 0.10, z - 0.23, z + 0.23, 0.05), "trim", "#D9DAD2", 0)
    a.put(cbox(r, x0 + 0.03, x0 + 1.29, -0.145, -0.12, z - 0.20, z + 0.20, 0.03), "trim", "#5B6463", 0)
    for q in (x0 + 0.30, x0 + 1.02):
        bar(a, (q, 0, z + 0.20), (q, 0, 5.90), 0.05, None, "trim", g, up=(0, 1, 0))
    for i, m in enumerate(("sigG", "sigY", "sigR")):
        c = A3(x0 + 0.245 + i * 0.415, -0.150, z)
        a.put(disc(tuple(c), 0.150, 14), m, "#FFFFFF", 0)
        t = np.linspace(-0.25, pi + 0.25, 10)                                              # 遮光檐
        V = np.concatenate([np.stack([c[0] + 0.168 * np.cos(t), 0 * t - 0.145, c[2] + 0.168 * np.sin(t)], 1), np.stack([c[0] + 0.172 * np.cos(t), -0.36 + 0.10 * (1 - np.sin(np.clip(t, 0, pi))), c[2] + 0.172 * np.sin(t)], 1)])
        F = [(k, k + 1, 11 + k, 10 + k) for k in range(9)]
        a.put(K.Piece(np.concatenate([V, V * 1.0]), F + [tuple(20 + q for q in f[::-1]) for f in F]).box_uv(), "trim", "#4B5453", 0, occ=0.5)
    a.put(cbox(r, 1.15, 2.25, -0.10, -0.06, 5.02, 5.60, 0.01), "trim", "#E6E3D8", 0)                          # 路口名牌
    picture(a, "plate", 1.18, 2.22, 5.05, 5.57, -0.114)
    a.put(cbox(r, -0.17, 0.17, 0.10, 0.36, 1.2, 1.95, 0.02), "trim", "#C3C5BD", 0)                                # 控制箱
    a.put(cbox(r, -0.09, 0.09, -0.19, -0.10, 1.0, 1.22, 0.01), "trim", "#E1B045", 0)
    a.put(disc((0, -0.193, 1.10), 0.035, 8), "trim", "#C9483A", 0)
    return [], (-0.17, 0.17, -0.17, 0.17, 0, 6.3)


def SignGreen(a):
    """绿色指路牌：单柱，牌面偏向一侧。"""
    r = a.rng
    a.put(K.lathe([(0.20, -0.1), (0.20, 0.06), (0.085, 0.08), (0.080, 5.05), (0.001, 5.08)], 9), "trim", "#A9ADA8", 0, smooth=True)
    x0, x1, z0, z1 = -0.55, 2.05, 3.05, 4.92
    a.put(cbox(r, x0, x1, -0.16, -0.11, z0, z1, 0.012), "trim", "#D9DAD2", 0)
    picture(a, "green", x0 + 0.02, x1 - 0.02, z0 + 0.02, z1 - 0.02, -0.168, m=0.035)
    for z in (z0 + 0.40, z1 - 0.40):
        beam(a, (x0 + 0.1, -0.085, z), (x1 - 0.1, -0.085, z), 0.05, 0.08, "trim", "#8F9490", bevel=0.008)
    return [], (-0.12, 0.12, -0.12, 0.12, 0, 5.0)


def SignShop(a):
    """高立式广告牌：双柱，上面一块富士日出图，下面两条店招，两面都有画，夜里亮。"""
    r = a.rng
    a.put(cbox(r, -1.25, 1.25, -0.40, 0.40, -0.3, 0.38, 0.04), "trim", "#B5B1A6", 0)
    for x in (-0.78, 0.78):
        a.put(K.lathe([(0.12, 0.3), (0.115, 9.1), (0.001, 9.12)], 10).move(x, 0, 0), "trim", "#C6C8C0", 0, smooth=True)
        a.put(K.lathe([(0.20, 0.38), (0.20, 0.44), (0.12, 0.50)], 10).move(x, 0, 0), "trim", "#9DA39F", 0)
    for pic, z0, z1, col in (("logo", 6.72, 9.05, "#D9A94A"), ("market", 5.72, 6.52, "#C9604A"), ("tea", 4.10, 5.52, "#38648A")):
        a.put(cbox(r, -1.22, 1.22, -0.20, 0.20, z0, z1, 0.035), "trim", col, 0)
        for back in (False, True):
            picture(a, pic, -1.17, 1.17, z0 + 0.05, z1 - 0.05, 0.214 if back else -0.214, "signlit", back, m=0.03)
    bar(a, (-0.78, 0, 3.0), (0.78, 0, 3.0), 0.08, None, "trim", "#C6C8C0")
    rod(a, [(0.95, 0.0, 0.4), (0.95, 0.02, 4.1)], 0.02, "trim", "#8F9490")
    a.put(cbox(r, 0.86, 1.10, -0.08, 0.08, 1.0, 1.4, 0.015), "trim", "#C3C5BD", 0)
    return [], (-1.25, 1.25, -0.40, 0.40, 0, 9.0)


def Vending(a):
    """自动贩卖机：原创红色机身，灯亮的货窗；旁边一只回收桶。"""
    r, w, d, h = a.rng, 0.54, 0.37, 1.86
    a.put(cbox(r, -w - 0.05, w + 0.05, -d - 0.03, d + 0.02, -0.1, 0.09, 0.02), "trim", "#B5B1A6", 0)
    a.put(cbox(r, -w, w, -d, d, 0.09, h, 0.035), "trim", "#D8604A", 0)
    picture(a, "vending", -w + 0.025, w - 0.025, 0.13, h - 0.045, -d - 0.015, "signlit", m=0.045)
    for q in ((-w, -w + 0.035, 0.10, h), (w - 0.035, w, 0.10, h)):
        a.put(box(q[0], q[1], -d - 0.045, -d, q[2], q[3], "k", 0.5), "trim", "#C9513C", 0)
    a.put(cbox(r, -w, w, -d - 0.05, -d + 0.02, h - 0.07, h + 0.02, 0.015), "trim", "#C9513C", 0)
    a.put(box(-w + 0.04, w - 0.04, -d - 0.035, -d, 0.80, 0.825, "k", 0.4), "trim", "#8E979A", 0)
    a.put(quad((-w + 0.09, -d - 0.012, 0.22), (w - 0.09, -d - 0.012, 0.22), (w - 0.09, -d - 0.045, 0.36), (-w + 0.09, -d - 0.045, 0.36)).box_uv(), "trim", "#5B5F60", 0)
    picture(a, "crest", -w + 0.14, w - 0.14, h - 0.70, h - 0.28, d + 0.012, back=True)
    for s, x in ((1, w + 0.014), (-1, -w - 0.014)):                                        # 侧面一条白色山形
        P = [(x, -d + 0.05, 0.55), (x, d - 0.05, 0.55), (x, 0.08, 1.02), (x, -0.02, 0.96), (x, -0.10, 1.05)]
        a.put(poly(P if s > 0 else P[::-1]), "trim", "#F1EADA", 0)
    x = w + 0.32
    a.put(K.lathe([(0.17, 0), (0.19, 0.03), (0.20, 0.72), (0.21, 0.74), (0.19, 0.84), (0.08, 0.90), (0.001, 0.90)], 12).move(x, 0.05, 0), "trim", "#6E94A6", 0, smooth=True)
    for q in (-0.075, 0.075):
        a.put(disc((x + q, -0.148, 0.64), 0.045, 8), "trim", "#3F4648", 0)
    a.put(box(x - 0.08, x + 0.08, -0.152, -0.145, 0.30, 0.45, "k"), "trim", "#F1EADA", 0)
    return [], (-w, w, -d, d, 0, h)


def GuardRail(a):
    """白护栏一段 4 m，首尾能接：柱距 2 m，柱在 ±1 m。路在 -Y 一侧。"""
    prof = [(-0.030, 0.40), (-0.095, 0.455), (-0.095, 0.50), (-0.045, 0.545), (-0.095, 0.59), (-0.095, 0.635), (-0.030, 0.69)]
    n = 4
    X_ = np.linspace(-2, 2, n + 1)
    m = len(prof)
    V = np.array([(x, y + 0.004 * sin(x * 2.1), z + 0.006 * sin(x * 1.3 + 1)) for x in X_ for y, z in prof])
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    B_ = V + [0, 0.012, 0]
    p = K.Piece(np.concatenate([V, B_]), F + [tuple(len(V) + q for q in f[::-1]) for f in F], np.tile([0.2, 0.6, 0.1, 0.1, 0.6, 0.2], 2 * n))
    a.put(p.box_uv(a.rng), "trim", "#EDEAE0", 0, occ=0.4)
    for x in (-1.0, 1.0):
        a.put(K.lathe([(0.055, -0.2), (0.055, 0.74), (0.040, 0.77), (0.001, 0.78)], 8).move(x, 0.045, 0), "trim", "#E4E1D7", 0.02, smooth=True)
        a.put(cbox(a.rng, x - 0.05, x + 0.05, -0.05, 0.03, 0.47, 0.62, 0.01), "trim", "#C9C8BF", 0)
        a.put(disc((x, -0.103, 0.545), 0.032, 7), "trim", "#E08A3A", 0)
        a.put(K.lathe([(0.10, -0.02), (0.09, 0.03), (0.056, 0.05)], 8).move(x, 0.045, 0), "trim", "#B5B1A6", 0)
    return [], (-2, 2, -0.10, 0.10, 0, 0.75)


def Barrier(a):
    a.put(K.lathe([(0.13, -0.05), (0.13, 0.025), (0.075, 0.045), (0.05, 0.05)], 10), "trim", "#4A4A4A", 0, smooth=True)
    for i in range(6):
        z0, z1 = 0.04 + i * 0.125, 0.04 + (i + 1) * 0.125
        a.put(K.lathe([(0.058, z0), (0.057, z1)], 10), "trim", ("#4A4A4A", "#E5B646")[i % 2], 0, smooth=True)
    a.put(K.lathe([(0.057, 0.79), (0.050, 0.825), (0.001, 0.835)], 10), "trim", "#4A4A4A", 0, smooth=True)
    for z in (0.445, 0.695):
        a.put(K.lathe([(0.061, z - 0.03), (0.061, z + 0.03)], 10), "trim", "#F6EFD6", 0, smooth=True)
    return [], (-0.07, 0.07, -0.07, 0.07, 0, 0.84)


def Mirror(a):
    """橙色道路反光镜：弯头立柱，两面圆镜各朝一边。"""
    r, o = a.rng, "#E0823C"
    a.put(K.lathe([(0.16, -0.1), (0.16, 0.04), (0.050, 0.06), (0.047, 2.95), (0.001, 2.97)], 9), "trim", o, 0, smooth=True)
    for s in (-1, 1):
        R = K.rot(0, 0, s * 0.55) @ K.rot(0.14, 0, 0)
        c = A3(s * 0.40, -0.16, 2.62)
        rod(a, [(0, 0, 2.62 + 0.08 * s), (s * 0.2, -0.03, 2.62 + 0.05 * s), tuple(c + [0, 0.10, 0])], 0.022, "trim", o)
        with a.at(c, R=R):
            n, rad = 18, 0.40
            t = np.arange(n) * TAU / n
            V, F, uv = [(0, -0.085, 0)], [], []
            for q, y in ((0.5, -0.066), (1.0, 0.0)):
                V += [(rad * q * cos(k), y, rad * q * sin(k)) for k in t]
            F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
            b = SIGN["mirror"]
            cx, cy, hh = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 0.41
            uv = np.array([(cx + V[i][0] / rad * hh, cy + V[i][2] / rad * hh) for f in F for i in f])
            a.put(K.Piece(np.array(V), F, None, uv), "sign", "#FFFFFF", 0, smooth=True)
            ring = K.tube([(rad * 1.03 * cos(k), 0.0, rad * 1.03 * sin(k)) for k in np.linspace(0, TAU, n + 1)], 0.026, 5, caps=False, up=(0, 1, 0))
            a.put(ring, "trim", o, 0, smooth=True)
            a.put(K.Piece([(rad * 1.02 * cos(k), 0.02, rad * 1.02 * sin(k)) for k in t] + [(0, 0.09, 0)], [(i, n, (i + 1) % n) for i in range(n)]).box_uv(), "trim", o, 0, smooth=True)
            k = np.linspace(0.35, pi - 0.35, 9)                                            # 上缘雨檐
            V = np.concatenate([np.stack([rad * 1.06 * np.cos(k), 0 * k + 0.02, rad * 1.06 * np.sin(k)], 1), np.stack([rad * 1.10 * np.cos(k), -0.20 * np.sin(k) ** 0.5, rad * 1.10 * np.sin(k)], 1)])
            F = [(i, i + 1, 10 + i, 9 + i) for i in range(8)]
            a.put(K.Piece(np.concatenate([V, V]), F + [tuple(18 + q for q in f[::-1]) for f in F]).box_uv(), "trim", o, 0, occ=0.5)
    a.put(cbox(r, -0.17, 0.17, -0.075, -0.05, 1.75, 2.05, 0.008), "trim", "#E9B84A", 0)
    for i in range(3):
        a.put(box(-0.12, 0.12, -0.080, -0.074, 1.81 + i * 0.075, 1.84 + i * 0.075, "k"), "trim", "#4A4A4A", 0)
    return [], (-0.06, 0.06, -0.06, 0.06, 0, 2.95)


def Planter(a):
    """门前一组盆栽：高低错落五盆，一只泡沫箱种着葱，叶子随风动。"""
    r = a.rng
    a.put(cbox(r, -0.85, 0.15, 0.02, 0.32, 0.26, 0.30, 0.01), "wood", "#A07E5A", 0.03)
    for x in (-0.75, 0.05):
        a.put(box(x - 0.03, x + 0.03, 0.05, 0.29, 0, 0.26, "tb", 0.3), "wood", "#7C604A", 0.03)
    pot(a, -0.62, 0.17, 0.30, 0.14, 0.22, "#B96F4E", n=30, tall=0.36, flower="#D9667A", sway=0.03)
    pot(a, -0.12, 0.17, 0.30, 0.12, 0.20, "#8FA3A5", n=26, tall=0.30, flower="#F1EAD6", sway=0.03)
    pot(a, 0.52, 0.12, 0.0, 0.21, 0.34, "#7F9A94", leaf=("#6B9E52", "#7BAE5A", "#5C8E4A"), n=54, tall=0.95, sway=0.05)
    pot(a, -0.45, -0.24, 0.0, 0.13, 0.20, "#C98F62", n=28, tall=0.26, flower="#E9B64A", sway=0.03)
    pot(a, 0.14, -0.22, 0.0, 0.16, 0.22, "#6F7F86", n=30, tall=0.34, flower="#8F86B8", sway=0.03)
    a.put(box(-1.05, -0.62, -0.38, -0.10, 0.0, 0.20, "tb", 0.4, r), "trim", "#E9E6DC", 0)
    a.put(quad((-1.03, -0.36, 0.17), (-0.64, -0.36, 0.17), (-0.64, -0.12, 0.17), (-1.03, -0.12, 0.17)).box_uv(), "trim", "#7A5E48", 0)
    for i in range(34):                                                                   # 葱叶
        x, y, h, l = r.uniform(-1.0, -0.67), r.uniform(-0.34, -0.14), r.uniform(0.22, 0.36), r.normal(0, 0.05, 2)
        w = 0.010
        V = [(x - w, y, 0.17), (x + w, y, 0.17), (x + w * 0.8 + l[0] * 0.5, y + l[1] * 0.5, 0.17 + h * 0.6), (x - w * 0.8 + l[0] * 0.5, y + l[1] * 0.5, 0.17 + h * 0.6), (x + l[0], y + l[1], 0.17 + h)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 4)]), "plant", ("#6E9D4C", "#82AE58", "#5C8B46")[i % 3], 0.05, k=[0.8, 0.8, 1.1, 1.1, 1.25], sway=[0, 0, 0.015, 0.015, 0.03], nrm=np.tile([0, -0.5, 0.85], (5, 1)))
    a.put(K.lathe([(0.085, 0), (0.095, 0.02), (0.09, 0.17), (0.075, 0.18)], 9).move(0.86, -0.20, 0), "trim", "#6E94A6", 0, smooth=True)    # 洒水壶
    rod(a, [(0.93, -0.20, 0.05), (1.05, -0.21, 0.14), (1.13, -0.22, 0.22)], 0.014, "trim", "#6E94A6")
    rod(a, [(0.79, -0.20, 0.16), (0.76, -0.20, 0.25), (0.86, -0.20, 0.29), (0.92, -0.20, 0.17)], 0.011, "trim", "#6E94A6")
    return [], (-1.05, 0.72, -0.38, 0.34, 0, 0.55)


def Fence(a):
    """围墙一段 3 m：下面三层砌块加压顶，上面木板条。首尾能接。"""
    r = a.rng
    a.put(box(-1.5, 1.5, -0.045, 0.045, -0.2, 0.62, "b"), "trim", "#8E8B82", 0)
    for j in range(3):
        o = 0.0 if j % 2 == 0 else -0.2
        x = -1.5
        while x < 1.499:
            q = min(1.5, (math.floor((x - o + 1.5) / 0.4 + 1e-6) + 1) * 0.4 + o - 1.5)
            q = q if q > x + 0.02 else q + 0.4
            q = min(q, 1.5)
            a.put(cbox(r, x + 0.005, q - 0.005, -0.065, 0.065, j * 0.20 + 0.005 - (0.1 if j == 0 else 0), (j + 1) * 0.20 - 0.005, 0.012), "trim", ("#BDB9AE", "#B4B1A7", "#C5C0B4", "#B9B2A3")[int(r.integers(4))], 0.03, occ=0.6)
            x = q
    a.put(cbox(r, -1.5, 1.5, -0.10, 0.10, 0.60, 0.68, 0.02), "trim", "#CDC8BC", 0)
    for x in (-1.42, 0.0, 1.42):
        beam(a, (x, 0.02, 0.66), (x, 0.02, 1.62), 0.09, 0.09, "wood", "#7C604A", up=(0, 1, 0))
    for z in (0.86, 1.44):
        beam(a, (-1.5, 0.02, z), (1.5, 0.02, z), 0.045, 0.08, "wood", "#7C604A", segs=2)
    n = 22
    for i in range(n):
        x = -1.5 + (i + 0.5) * 3.0 / n
        beam(a, (x, -0.035, 0.74 + r.uniform(-0.01, 0.01)), (x + r.normal(0, 0.004), -0.035, 1.60 + r.normal(0, 0.012)), 0.105, 0.022, "wood", ("#9A7A5A", "#8E7052", "#A68664")[i % 3], up=(0, -1, 0), j=0.05, bevel=0.006)
    a.put(slab([(-1.52, -0.12, 1.66), (1.52, -0.12, 1.66), (1.52, 0.10, 1.71), (-1.52, 0.10, 1.71)], 0.035), "wood", "#7C604A", 0)
    return [], (-1.5, 1.5, -0.10, 0.10, 0, 1.68)


# ---------------------------------------------------------------------------- 车：车头朝 -Y，原点在车底中心
def arch(y, r, z0, n=6):
    """轮拱：轮廓底边上从后往前的一段圆弧（轮廓按逆时针走，底边沿 +y）。"""
    t = np.linspace(pi, 0, n + 1)
    return [(y + r * cos(k), z0 + r * sin(k) * 1.02) for k in t]


def hull(a, prof, W, r, col, mat="paint", tumble=lambda z: 1.0, smooth=True, j=0.0, occ=0.7, arches=()):
    """侧面轮廓 prof=[(y, z)] 沿 X 拉成车身，两侧各收一道圆边；tumble(z) 让上部往里收。arches=[(y, r, z0)] 的内壁和车底涂深色。"""
    P = np.array(prof, float)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    P = P if area > 0 else P[::-1]
    e0, e1 = unit(P - np.roll(P, 1, 0)), unit(np.roll(P, -1, 0) - P)
    n_ = lambda e: np.stack([-e[:, 1], e[:, 0]], 1)                                          # 朝里的法线
    m = unit(n_(e0) + n_(e1))
    k = 1 / np.maximum((m * n_(e0)).sum(1), 0.5)
    q = len(P)
    rings = []
    for x, d in ((-W / 2, 1.0), (-W / 2 + 0.35 * r, 0.30), (-W / 2 + r, 0.0), (W / 2 - r, 0.0), (W / 2 - 0.35 * r, 0.30), (W / 2, 1.0)):
        Q = P + m * (k * d * r)[:, None]
        rings.append(np.column_stack([x * np.array([tumble(z) for z in P[:, 1]]), Q]))
    V = np.concatenate(rings)
    F, we = [], []
    for i in range(5):
        for t in range(q):
            u = (t + 1) % q
            F.append((i * q + t, i * q + u, (i + 1) * q + u, (i + 1) * q + t))
            we.append(0.45 if i in (0, 1, 3, 4) else 0.0)
    inside = lambda p: any(math.hypot(p[0] - y, p[1] - z0) < rr * 1.06 for y, rr, z0 in arches)
    z_ = P[:, 1].min() + 0.02
    dark = [2 * q + t for t in range(q) if (inside(P[t]) and inside(P[(t + 1) % q])) or (P[t, 1] < z_ and P[(t + 1) % q, 1] < z_)]
    F += [tuple(range(q))[::-1], tuple(5 * q + t for t in range(q))]
    we += [0, 0]
    keep = [i for i in range(len(F)) if i not in set(dark)]
    a.put(K.Piece(V, [F[i] for i in keep], [we[i] for i in keep]).box_uv(a.rng), mat, col, j, smooth=smooth, occ=occ)
    if dark:
        a.put(K.Piece(V[2 * q:4 * q], [tuple(i - 2 * q for i in F[t]) for t in dark]).box_uv(a.rng), "trim", "#4B4D4E", 0, occ=0.5)


def flank(a, pts, W, mat="pane", col="#FFFFFF", tumble=lambda z: 1.0, d=0.006, cell="car"):
    """贴在两侧车身上的面（侧窗、色带）。pts = [(y, z)]。"""
    P = np.array(pts, float)
    lo, hi = P.min(0), P.max(0)
    for s in (-1, 1):
        V = np.array([(s * (W / 2 * tumble(z) + d), y, z) for y, z in P])
        f = tuple(range(len(P)))
        nx = np.cross(V[1] - V[0], V[2] - V[0])[0]
        p = K.Piece(V, [f if nx * s > 0 else f[::-1]])
        if mat in ("pane", "glass"):
            b = glass_uv(cell)
            t = (P - lo) / (hi - lo)
            p.uv = np.array([(b[0][0] + t[i][0] * (b[1][0] - b[0][0]), b[0][1] + t[i][1] * (b[2][1] - b[0][1])) for i in p.F[0]])
        else:
            p.box_uv(a.rng)
        a.put(p, mat, col, 0)


def screen(a, p0, p1, w0, w1, d=0.008, back=False, cell="car", mat="pane", col="#FFFFFF"):
    """前后风挡：p0 下缘 (y, z)、p1 上缘，w 是半宽。"""
    n = unit(A3(0, -(p1[1] - p0[1]), p1[0] - p0[0])) * d * (-1 if back else 1)
    V = [A3(-w0, *p0) + n, A3(w0, *p0) + n, A3(w1, *p1) + n, A3(-w1, *p1) + n]
    a.put(quad(*(V if not back else [V[1], V[0], V[3], V[2]]), glass_uv(cell)), mat, col, 0)


def wheel(a, x, y, r=0.29, w=0.17, rim="#C9CBC6", n=12):
    s = 1 if x > 0 else -1
    with a.at((x, y, r), R=K.rot(0, s * pi / 2, 0)):
        a.put(K.lathe([(r * 0.62, -w / 2), (r * 0.93, -w / 2), (r, -w * 0.32), (r, w * 0.32), (r * 0.93, w / 2), (r * 0.62, w / 2 - 0.012)], n), "trim", "#45484A", 0, smooth=True, occ=0.5)
        a.put(K.lathe([(r * 0.64, w / 2 - 0.015), (r * 0.54, w / 2 - 0.035), (r * 0.30, w / 2 - 0.03), (r * 0.22, w / 2 - 0.008), (0.001, w / 2 - 0.004)], n), "trim", rim, 0, smooth=True, occ=0.4)


def seam(a, p, q, W, tumble=lambda z: 1.0, w=0.014, col="#6A6F70"):
    """车门缝：两侧各一条细线，(y, z) → (y, z)。"""
    p, q = A3(*p), A3(*q)
    n = unit(A3(-(q - p)[1], (q - p)[0])) * w / 2
    flank(a, [tuple(p - n), tuple(q - n), tuple(q + n), tuple(p + n)], W, "trim", col, tumble, 0.004)


def plate(a, y, z, col="#F1EFE4", back=False):
    s = 1 if back else -1
    a.put(box(-0.165, 0.165, min(y, y + s * 0.012), max(y, y + s * 0.012), z, z + 0.165, "f" if back else "k", 0.2), "trim", col, 0)
    for x0, x1, z0, z1 in ((-0.12, 0.12, 0.03, 0.085), (-0.07, 0.07, 0.11, 0.135)):
        a.put(box(x0, x1, min(y, y + s * 0.016), max(y, y + s * 0.016), z + z0, z + z1, "f" if back else "k"), "trim", "#4F7F6C", 0)


def mirrors(a, W, y, z, col="#4B4D4E"):
    for s in (-1, 1):
        bar(a, (s * (W / 2 - 0.03), y, z), (s * (W / 2 + 0.09), y - 0.03, z + 0.06), 0.025, None, "trim", col)
        a.put(cbox(a.rng, min(s * (W / 2 + 0.06), s * (W / 2 + 0.17)), max(s * (W / 2 + 0.06), s * (W / 2 + 0.17)), y - 0.075, y - 0.02, z, z + 0.20, 0.012), "trim", col, 0)


def lamps(a, W, y, z, w=0.20, h=0.13, mat="head", back=False, d=0.03, rim="#8E979A"):
    s = 1 if back else -1
    for q in (-1, 1):
        x0, x1 = sorted((q * (W / 2 - 0.05), q * (W / 2 - 0.05 - w)))
        a.put(box(x0 - 0.012, x1 + 0.012, min(y - s * 0.03, y + s * d * 0.6), max(y - s * 0.03, y + s * d * 0.6), z - 0.012, z + h + 0.012, "f" if back else "k", 0.4), "trim", rim, 0)
        a.put(cbox(a.rng, x0, x1, min(y, y + s * d), max(y, y + s * d), z, z + h, 0.010, 0.001, 0.3), mat, "#FFFFFF", 0)


def KeiTruck(a):
    """轻型小货车：平头驾驶室，低栏货斗里几箱菜。3.4 × 1.48 × 1.78。"""
    W, c, r = 1.48, "#E9E8E0", a.rng
    t = lambda z: 1 - 0.10 * max(0.0, z - 1.0)
    P = [(-1.62, 0.32)] + arch(-1.13, 0.34, 0.32) + [(-0.50, 0.32), (-0.50, 1.66), (-0.60, 1.77), (-1.10, 1.78), (-1.24, 1.70), (-1.62, 0.98), (-1.69, 0.60)]
    hull(a, P, W, 0.05, c, tumble=t, arches=[(-1.13, 0.34, 0.32)])
    screen(a, (-1.600, 1.03), (-1.272, 1.655), 0.62, 0.60)
    flank(a, [(-1.40, 1.06), (-0.70, 1.06), (-0.70, 1.60), (-1.17, 1.60)], W, tumble=t)
    screen(a, (-0.50, 1.08), (-0.50, 1.58), 0.52, 0.50, back=True)
    for y in (-0.62,):
        seam(a, (y, 0.42), (y, 1.66), W, t)
    seam(a, (-1.47, 0.72), (-1.47, 1.0), W, t)
    flank(a, [(-0.80, 0.90), (-0.68, 0.90), (-0.68, 0.935), (-0.80, 0.935)], W, "trim", "#5B5F60", t, 0.012)
    a.put(cbox(r, -W / 2 + 0.02, W / 2 - 0.02, -1.75, -1.62, 0.32, 0.54, 0.03), "trim", "#CFCFC6", 0)
    a.put(cbox(r, -0.44, 0.44, -1.705, -1.66, 0.62, 0.72, 0.01), "trim", "#5B5F60", 0)
    lamps(a, W, -1.685, 0.60, 0.22, 0.15)
    plate(a, -1.752, 0.345, "#F0CF62")
    mirrors(a, W, -1.40, 1.05)
    a.put(box(-0.50, 0.50, -1.45, 1.60, 0.30, 0.55, "t"), "trim", "#4B4D4E", 0)                                  # 底盘
    a.put(cbox(r, -W / 2, W / 2, -0.44, 1.70, 0.60, 0.68, 0.015), "paint", c, 0)
    for x in (-W / 2, W / 2 - 0.04):
        a.put(cbox(r, x, x + 0.04, -0.44, 1.70, 0.68, 0.97, 0.012), "paint", c, 0.01)
    for y in (-0.44, 1.66):
        a.put(cbox(r, -W / 2 + 0.04, W / 2 - 0.04, y, y + 0.04, 0.68, 0.97, 0.012), "paint", c, 0.01)
    for x in (-0.60, 0.60):                                                               # 货架门架
        bar(a, (x, -0.41, 0.95), (x, -0.41, 1.72), 0.04, None, "trim", "#8E979A", up=(0, 1, 0))
    bar(a, (-0.62, -0.41, 1.72), (0.62, -0.41, 1.72), 0.04, None, "trim", "#8E979A")
    for y in (0.1, 0.65, 1.2):
        for s in (-1, 1):
            a.put(box(min(s * W / 2, s * (W / 2 + 0.012)), max(s * W / 2, s * (W / 2 + 0.012)), y, y + 0.05, 0.60, 0.92, "", 0.3), "trim", "#B9BCB6", 0)
    for i, (x, y, pic) in enumerate(((-0.36, 0.0, "fruit"), (0.32, 0.05, "fruit"), (-0.34, 0.55, "goods"), (0.34, 0.62, "fruit"))):
        crate(a, x, y, 0.68, 0.60, 0.44, 0.26, pic, ("#B08E64", "#C9883E")[i % 2], 0.04 * (i - 1.5))
    lamps(a, W, 1.70, 0.44, 0.26, 0.10, "tail", True)
    a.put(box(-W / 2 + 0.03, W / 2 - 0.03, 1.60, 1.69, 0.40, 0.58, "", 0.3), "trim", "#5B5F60", 0)
    plate(a, 1.695, 0.41, "#F0CF62", True)
    for x in (-W / 2 + 0.10, W / 2 - 0.10):
        for y in (-1.13, 0.95):
            wheel(a, x, y, 0.275, 0.15)
        a.put(box(x - 0.02, x + 0.02, 1.30, 1.33, 0.12, 0.60, "", 0), "trim", "#4B4D4E", 0)
    return [], (-W / 2, W / 2, -1.75, 1.72, 0, 1.0)


def Van(a):
    """单厢面包车：4.2 × 1.68 × 1.95。"""
    W, c, r = 1.68, "#ECEAE1", a.rng
    t = lambda z: 1 - 0.11 * max(0.0, z - 1.0)
    P = [(-1.98, 0.30)] + arch(-1.32, 0.38, 0.30) + arch(1.26, 0.38, 0.30) + [(2.05, 0.30), (2.10, 0.70), (2.06, 1.20), (1.94, 1.86), (1.80, 1.95), (-1.02, 1.95), (-1.24, 1.86), (-1.86, 1.02), (-2.06, 0.84), (-2.10, 0.50)]
    hull(a, P, W, 0.07, c, tumble=t, arches=[(-1.32, 0.38, 0.30), (1.26, 0.38, 0.30)])
    screen(a, (-1.835, 1.06), (-1.275, 1.815), 0.72, 0.66)
    flank(a, [(-1.52, 1.08), (-0.70, 1.08), (-0.70, 1.72), (-1.13, 1.72)], W, tumble=t)
    flank(a, [(-0.58, 1.08), (0.52, 1.08), (0.52, 1.72), (-0.58, 1.72)], W, tumble=t)
    flank(a, [(0.64, 1.08), (1.76, 1.08), (1.68, 1.72), (0.64, 1.72)], W, tumble=t)
    screen(a, (2.055, 1.22), (1.955, 1.76), 0.66, 0.62, back=True)
    for q in (((-0.64, 0.42), (-0.64, 1.80)), ((0.58, 0.55), (0.58, 1.80)), ((-1.66, 0.75), (-1.66, 1.0))):
        seam(a, *q, W, t)
    seam(a, (0.62, 0.98), (2.0, 0.98), W, t, 0.022, "#A9ABA4")                                # 滑门导轨
    for y in (-0.84, -0.50):
        flank(a, [(y, 0.92), (y + 0.13, 0.92), (y + 0.13, 0.955), (y, 0.955)], W, "trim", "#5B5F60", t, 0.012)
    a.put(cbox(r, -W / 2 + 0.03, W / 2 - 0.03, -2.16, -2.02, 0.30, 0.54, 0.04), "trim", "#C6C8C0", 0)
    a.put(cbox(r, -W / 2 + 0.03, W / 2 - 0.03, 2.05, 2.16, 0.30, 0.52, 0.04), "trim", "#C6C8C0", 0)
    a.put(cbox(r, -0.46, 0.46, -2.115, -2.07, 0.62, 0.76, 0.012), "trim", "#5B5F60", 0)
    for z in (0.66, 0.71):
        a.put(box(-0.43, 0.43, -2.122, -2.112, z, z + 0.015, "k", 0.3), "trim", "#B9BCB6", 0)
    lamps(a, W, -2.09, 0.62, 0.24, 0.17)
    lamps(a, W, 2.075, 0.74, 0.13, 0.38, "tail", True)
    plate(a, -2.162, 0.34)
    plate(a, 2.112, 0.70, back=True)
    mirrors(a, W, -1.60, 1.06)
    a.put(box(-0.62, 0.62, -1.9, 1.95, 0.22, 0.50, "t"), "trim", "#4B4D4E", 0)
    for y in (-0.55, 0.40, 1.35):                                                          # 车顶横梁
        a.put(cbox(r, -0.70, 0.70, y, y + 0.05, 2.00, 2.04, 0.01), "trim", "#8E979A", 0)
    for x in (-0.66, 0.66):
        bar(a, (x, -0.65, 1.97), (x, 1.50, 1.97), 0.035, None, "trim", "#8E979A")
    for x in (-W / 2 + 0.11, W / 2 - 0.11):
        for y in (-1.32, 1.26):
            wheel(a, x, y, 0.315, 0.18)
    return [], (-W / 2, W / 2, -2.16, 2.16, 0, 1.95)


def BoxTruck(a):
    """厢式货车：浅蓝平头，米白波纹板货厢，后面对开门。6.3 × 2.05 × 2.95。"""
    W, c, r = 1.96, "#A9C6CF", a.rng
    t = lambda z: 1 - 0.07 * max(0.0, z - 1.35)
    P = [(-3.02, 0.42)] + arch(-2.28, 0.46, 0.42) + [(-1.50, 0.42), (-1.50, 2.12), (-1.62, 2.22), (-2.36, 2.24), (-2.54, 2.14), (-3.02, 1.28), (-3.09, 0.80)]
    hull(a, P, W, 0.06, c, tumble=t, arches=[(-2.28, 0.46, 0.42)])
    screen(a, (-2.985, 1.36), (-2.585, 2.08), 0.84, 0.80)
    flank(a, [(-2.74, 1.36), (-1.86, 1.36), (-1.86, 2.04), (-2.42, 2.04)], W, tumble=t)
    seam(a, (-1.74, 0.55), (-1.74, 2.10), W, t)
    seam(a, (-2.80, 0.95), (-2.80, 1.30), W, t)
    flank(a, [(-2.02, 1.14), (-1.86, 1.14), (-1.86, 1.18), (-2.02, 1.18)], W, "trim", "#5B5F60", t, 0.012)
    a.put(cbox(r, -W / 2, W / 2, -3.16, -3.0, 0.40, 0.70, 0.04), "trim", "#D9D8CE", 0)
    a.put(cbox(r, -0.56, 0.56, -3.11, -3.05, 0.84, 1.10, 0.015), "trim", "#5B5F60", 0)
    for z in (0.90, 0.97, 1.04):
        a.put(box(-0.52, 0.52, -3.118, -3.108, z, z + 0.018, "k", 0.3), "trim", "#C9CCC6", 0)
    lamps(a, W, -3.075, 0.84, 0.28, 0.17)
    plate(a, -3.162, 0.46, "#4F7F6C")
    mirrors(a, W, -2.86, 1.45)
    a.put(cbox(r, -0.80, 0.80, -2.40, -1.62, 2.22, 2.62, 0.10), "paint", c, 0, occ=0.4)                       # 导流罩
    # 货厢
    y0, y1, z0, z1, h = -1.40, 3.08, 0.92, 2.95, 1.025
    n = 4
    for q0, q1 in (((-h, y0), (h, y0)), ((h, y0), (h, y1)), ((h, y1), (-h, y1)), ((-h, y1), (-h, y0))):
        L_ = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
        d = (A3(*q1, 0) - A3(*q0, 0)) / L_
        p = K.sheet(lambda s, v: A3(*q0, z0) + np.outer(s * L_, d) + np.outer(v * (z1 - z0), [0, 0, 1]), n if L_ > 3 else 2, 2, L_, z1 - z0)
        a.put(p, "corr", "#EFE9DA", 0, occ=0.4)
    a.put(poly([(-h, y0, z1), (h, y0, z1), (h, y1, z1), (-h, y1, z1)]), "trim", "#E3DFD2", 0, occ=0.3)
    a.put(poly([(-h, y1, z0), (h, y1, z0), (h, y0, z0), (-h, y0, z0)]), "trim", "#6A6D6B", 0)
    for x in (-h, h):
        for y in (y0, y1):
            beam(a, (x, y, z0 - 0.02), (x, y, z1 + 0.02), 0.09, 0.09, "trim", "#C6C8C0", up=(0, 1, 0), bevel=0.02, occ=0.4)
        for z in (z0, z1):
            beam(a, (x, y0, z), (x, y1, z), 0.09, 0.09, "trim", "#C6C8C0", bevel=0.02, occ=0.4)
    for y in (y0, y1):
        for z in (z0, z1):
            beam(a, (-h, y, z), (h, y, z), 0.09, 0.09, "trim", "#C6C8C0", bevel=0.02, occ=0.4)
    a.put(box(-0.012, 0.012, y1, y1 + 0.02, z0 + 0.05, z1 - 0.05, "f"), "trim", "#6A6D6B", 0)                  # 后门
    for x in (-0.55, -0.12, 0.12, 0.55):
        bar(a, (x, y1 + 0.05, z0 + 0.03), (x, y1 + 0.05, z1 - 0.05), 0.030, None, "trim", "#A9ADA8", up=(0, 1, 0))
        bar(a, (x, y1 + 0.075, z0 + 0.55), (x + (0.22 if x < 0 else -0.22), y1 + 0.075, z0 + 0.55), 0.03, None, "trim", "#8E979A")
    for s in (-1, 1):                                                                      # 侧面一座小山标记
        u = s * (h + 0.006)
        P = [(u, 0.35, 1.45), (u, 1.75, 1.45), (u, 1.22, 2.12), (u, 1.08, 2.04), (u, 0.92, 2.16)]
        a.put(poly(P if s > 0 else P[::-1]), "trim", "#7FA3B4", 0)
        P = [(u * 1.002, 0.77, 1.955), (u * 1.002, 0.95, 1.86), (u * 1.002, 1.06, 1.94), (u * 1.002, 1.18, 1.85), (u * 1.002, 1.345, 1.963), (u * 1.002, 1.22, 2.12), (u * 1.002, 1.08, 2.04), (u * 1.002, 0.92, 2.16)]
        a.put(poly(P if s > 0 else P[::-1]), "trim", "#F6F2E6", 0)
    # 底盘、侧防护、尾灯
    a.put(box(-0.42, 0.42, -2.9, 3.0, 0.50, 0.92, "t"), "trim", "#4B4D4E", 0)
    for s in (-1, 1):
        for z in (0.48, 0.70):
            bar(a, (s * 0.96, -1.2, z), (s * 0.96, 1.15, z), 0.03, 0.08, "trim", "#C6C8C0")
        for y in (-1.0, 0.0, 1.0):
            bar(a, (s * 0.93, y, 0.44), (s * 0.93, y, 0.92), 0.04, None, "trim", "#8E979A", up=(0, 1, 0))
        a.put(cbox(r, min(s * 0.62, s * 0.92), max(s * 0.62, s * 0.92), -1.25, -0.55, 0.46, 0.84, 0.03), "trim", "#8E979A", 0)
        a.put(box(s * 0.80 - 0.16, s * 0.80 + 0.16, 2.72, 2.74, 0.20, 0.88, ""), "trim", "#4B4D4E", 0)
    a.put(cbox(r, -h, h, 3.0, 3.14, 0.60, 0.78, 0.02), "trim", "#D9D8CE", 0)
    lamps(a, 2.05, 3.13, 0.62, 0.42, 0.13, "tail", True)
    plate(a, 3.142, 0.605, "#4F7F6C", True)
    for y in (-2.28, 1.95):
        for x in (-W / 2 + 0.14, W / 2 - 0.14):
            wheel(a, x, y, 0.385, 0.24, "#D9D8CE")
    return [], (-h, h, -3.16, 3.14, 0, 2.95)


def CarSmall(a):
    """两厢小车：圆润的短鼻子，浅水青。3.7 × 1.62 × 1.50。"""
    W, c, r = 1.62, "#AFCDCB", a.rng
    t = lambda z: 1 - 0.30 * max(0.0, z - 0.90) - 0.10 * max(0.0, 0.42 - z)
    P = [(-1.72, 0.26)] + arch(-1.14, 0.35, 0.26) + arch(1.14, 0.35, 0.26) + [(1.76, 0.26), (1.85, 0.46), (1.84, 0.82), (1.74, 0.98), (1.42, 1.42), (1.18, 1.50), (-0.18, 1.51), (-0.46, 1.42), (-1.02, 0.95), (-1.62, 0.80), (-1.82, 0.62), (-1.84, 0.42)]
    hull(a, P, W, 0.09, c, tumble=t, arches=[(-1.14, 0.35, 0.26), (1.14, 0.35, 0.26)])
    screen(a, (-0.985, 0.985), (-0.495, 1.395), 0.70, 0.62)
    screen(a, (1.715, 1.02), (1.465, 1.375), 0.68, 0.60, back=True)
    flank(a, [(-0.72, 0.99), (0.14, 0.99), (0.14, 1.40), (-0.24, 1.40)], W, tumble=t)
    flank(a, [(0.24, 0.99), (1.30, 0.99), (1.10, 1.40), (0.24, 1.40)], W, tumble=t)
    for q in (((0.19, 0.34), (0.19, 1.44)), ((-0.80, 0.42), (-0.80, 0.95)), ((1.02, 0.66), (1.34, 0.99))):
        seam(a, *q, W, t)
    for y in (-0.06, 0.82):
        flank(a, [(y, 0.84), (y + 0.14, 0.84), (y + 0.14, 0.875), (y, 0.875)], W, "trim", "#8E979A", t, 0.012)
    a.put(cbox(r, -W / 2 + 0.06, W / 2 - 0.06, -1.90, -1.76, 0.24, 0.46, 0.05), "paint", c, 0, occ=0.4)
    a.put(cbox(r, -W / 2 + 0.06, W / 2 - 0.06, 1.78, 1.91, 0.24, 0.48, 0.05), "paint", c, 0, occ=0.4)
    a.put(cbox(r, -0.40, 0.40, -1.918, -1.86, 0.27, 0.37, 0.012), "trim", "#4B4D4E", 0)
    a.put(cbox(r, -0.36, 0.36, -1.862, -1.80, 0.54, 0.61, 0.012), "trim", "#5B5F60", 0)
    for s in (-1, 1):                                                                       # 圆头灯
        x = s * 0.60
        a.put(K.lathe([(0.12, -0.03), (0.115, 0.012), (0.07, 0.045), (0.001, 0.055)], 10).turn(pi / 2, 0, 0).move(x, -1.775, 0.645), "head", "#FFFFFF", 0, smooth=True)
        a.put(K.lathe([(0.138, -0.05), (0.138, 0.012), (0.118, 0.02)], 10).turn(pi / 2, 0, 0).move(x, -1.775, 0.645), "trim", "#D9DAD2", 0, smooth=True)
    lamps(a, W, 1.845, 0.62, 0.14, 0.24, "tail", True)
    plate(a, -1.908, 0.40)
    plate(a, 1.852, 0.60, back=True)
    mirrors(a, W, -0.72, 0.98, c)
    a.put(box(-0.60, 0.60, -1.65, 1.65, 0.18, 0.42, "t"), "trim", "#4B4D4E", 0)
    for s in (-1, 1):
        bar(a, (0.02 * s + 0.02, -1.0, 0.955), (0.42 * s + 0.15, -0.945, 1.05), 0.014, None, "trim", "#4B4D4E")              # 雨刷
    rod(a, [(0.35, 1.1, 1.50), (0.36, 1.25, 1.72)], 0.008, "trim", "#5B5F60", 4)
    for x in (-W / 2 + 0.10, W / 2 - 0.10):
        for y in (-1.14, 1.14):
            wheel(a, x, y, 0.29, 0.17)
    return [], (-W / 2, W / 2, -1.90, 1.90, 0, 1.45)


STREET = {Pole: (0, 0), PoleLamp: (4, 0), TrafficLight: (7, 0), SignGreen: (14, 0), SignShop: (20, 0), Vending: (25, 0), GuardRail: (30, 0), Barrier: (33.5, 0), Mirror: (35.5, 0), Planter: (38.5, 0), Fence: (42.5, 0),
          KeiTruck: (0, -12), Van: (4, -12), BoxTruck: (9, -12), CarSmall: (14, -12)}
CARS = ("KeiTruck", "Van", "BoxTruck", "CarSmall")


def jstreet(coll, only=None):
    for i, (fn, (x, y)) in enumerate(STREET.items()):
        n = fn.__name__
        if only and n not in only:
            continue
        a, at_ = Asm(n, 501 + 13 * i), (x, y, 0)
        marks, c = fn(a)
        w = warper(900 + i, 0.003, 0.008) if n in CARS + ("Vending",) else None
        ob = a.done(coll, at_, w, occ=0.6)
        for m, p, yaw in marks:
            mark(coll, m, A3(*at_) + p, yaw, of=n)
        put_col(coll, n, 1, at_, *c)
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        print("  %-12s 三角 %5d  占地 %.2f × %.2f × 高 %.2f  材质 %d" % (n, a.tris, *(hi - lo), len(ob.data.materials)), flush=True)


BUILD = dict(jtown=jtown, jtown_far=jtown_far, jstreet=jstreet)


# ============================================================================ 入口
def close_ups(out, coll):
    """逐件出两张检查图。"""
    obs = [q for q in coll.objects if q.type == "MESH"]
    for m in bpy.data.materials:                                                              # 和网页一样剔掉背面，绕反的面在这里就能看出来
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    vis = [q for q in obs if not q.name.startswith(("COL_", "WALK_"))]
    for ob in vis:
        for q in obs:
            q.hide_render = q != ob
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        c, s = np.array(ob.location) + (lo + hi) / 2, float(np.linalg.norm(hi - lo))
        for tag, dv in (("a", (-0.62, -1.0, 0.42)), ("b", (0.75, 0.85, 0.62))):
            K.shoot("%s/%s_%s.png" % (out, ob.name, tag), tuple(c + unit(A3(*dv)) * s * (1.42 if s < 30 and hi[2] < 2.5 * max(hi[0], hi[1]) else 1.85)), tuple(c), 42, (1200, 850), 24)


def main():
    global M
    only, out = [q for q in os.environ.get("M5_ONLY", "").split(",") if q], os.environ.get("M5_SHOOT")
    for n in [q for q in K.argv() if not q.startswith("-")] or list(BUILD):
        K.stage(floor="#6BAC27" if out else None)
        for m in [m for m in bpy.data.materials if m.name.startswith("MAT_M5_Town_")]:       # 导出读的是求值副本，旧材质改属性不刷新，每包重建
            bpy.data.materials.remove(m)
        M = Mats()
        coll = K.ensure_coll("AST_M5_" + n)
        print("【%s】" % n, flush=True)
        BUILD[n](coll, only)
        if not only:
            X.export(n, coll)
        if out:
            close_ups(out, coll)
        for ob in list(coll.objects):                                                         # 清掉这一包，免得下一包的同名件被加上 .001
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
