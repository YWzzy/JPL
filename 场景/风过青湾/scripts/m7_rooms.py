"""《风过青湾》M7 室内资产包 rooms：房间面材、隔断开口，和甲州古民家 / 昭和 / 现代 / 织物工坊 / 民宿 / 店铺 / 公寓仓库的家具。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python m7_rooms.py -- rooms

约定：Z 朝上、米；正面朝 −Y。落地件原点在占地中心的地面；hang=1 的原点在挂点（顶边中点，背面贴墙 y=0，往下挂）；ceil=1 的原点在天花板。
WindowFrame / WindowTall 的原点在窗框下沿中点，摆的时候自己抬到窗台高。
属性：w d h 占地宽、深、高（米）；solid 挡路；wall 背面平整可靠墙；hang 挂墙；ceil 吊顶；group 分组字母；of 标记点属于哪件。
坐面 MARK_seat_<名>_n：高度在 z，−Y 为面朝方向；冒热气的地方 MARK_steam_<名>_n。
面材 Skin_<名>：全部共用材质 MAT_M7_Room_Skin，UV 就是米。u0 属性是这种面材的 u 起点，铺任意大的面只要 uv = (u0 + x, y)，|x| < 32；
    一格重复 per 米（1 或 2），接缝都落在整米上，直接拿 1×1 m 薄片一块块拼也对得上。横向木纹、榻榻米长边沿 v。
画面都在图集 TEX_M7_Room_Atlas 里（挂画、书脊、布纹……），全部原创。装配、方料、管件、旋转体借 m4_kit / m5_town / m5_pagoda。
调试：M7_ONLY=名字,名字 只建这几件（不导出）；M7_SHOT=<目录> 出检查图；M7_SHEET=C,E 只出这几组；M4_REPAINT=TEX_M7_Room_Atlas 重画图集。
"""
import importlib.util
import json
import math
import os
import sys
import tempfile

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m5_town", S + "/m5_town.py")
T = importlib.util.module_from_spec(spec)
sys.modules["m5_town"] = T
spec.loader.exec_module(T)
K, X = T.K, T.X
PG = K.load("m5_pagoda")

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE = "TEX_M7_Room_"
SHOT = os.environ.get("M7_SHOT", "")
SIDES = (-1, 1)

# ============================================================================ 字：一笔笔的笔画，补几个菜单、日历上用的
T.GLYPH.update({
    "う": [[(.36, .94), (.62, .86)], [(.20, .62), (.56, .70), (.76, .56), (.70, .30), (.42, .04)]],
    "ど": [[(.32, .92), (.40, .56)], [(.76, .72), (.40, .54), (.24, .32), (.36, .12), (.78, .08)], [(.74, .98), (.80, .88)], [(.88, 1.0), (.94, .90)]],
    "と": [[(.32, .92), (.40, .56)], [(.80, .74), (.40, .54), (.24, .32), (.36, .12), (.82, .08)]],
    "ん": [[(.54, .94), (.12, .06), (.34, .42), (.52, .40), (.56, .12), (.72, .06), (.94, .34)]],
    "ほ": [[(.18, .92), (.12, .50), (.18, .08)], [(.40, .86), (.92, .86)], [(.38, .62), (.94, .62)], [(.68, .86), (.68, .20), (.52, .06), (.38, .17), (.52, .27), (.94, .10)]],
    "そ": [[(.26, .90), (.74, .90), (.14, .54), (.92, .58), (.54, .40), (.46, .16), (.74, .04)]],
    "ば": [[(.16, .92), (.10, .50), (.16, .08)], [(.36, .66), (.86, .66)], [(.62, .92), (.62, .18), (.46, .06), (.34, .16), (.50, .26), (.86, .08)], [(.80, .98), (.86, .88)], [(.94, 1.0), (1.0, .90)]],
    "丼": [[(.10, .72), (.90, .72)], [(.04, .40), (.96, .40)], [(.34, .96), (.34, .40), (.18, .06)], [(.66, .96), (.66, .06)], [(.48, .60), (.54, .50)]],
    "定": [[(.50, .99), (.50, .88)], [(.10, .70), (.10, .86), (.90, .86), (.90, .70)], [(.24, .64), (.76, .64)], [(.50, .64), (.50, .12)], [(.50, .38), (.78, .38)], [(.30, .46), (.26, .22), (.08, .04)], [(.24, .22), (.50, .08), (.94, .06)]],
    "肉": [[(.14, .74), (.14, .04)], [(.14, .74), (.86, .74), (.86, .04), (.74, .08)], [(.50, .96), (.46, .60), (.26, .44)], [(.50, .66), (.72, .50)], [(.50, .44), (.28, .22)], [(.50, .38), (.72, .20)]],
    "玉": [[(.14, .90), (.86, .90)], [(.20, .52), (.80, .52)], [(.06, .08), (.94, .08)], [(.50, .90), (.50, .08)], [(.66, .32), (.76, .20)]],
    "酒": T._W3 + [[(.36, .90), (.96, .90)], [(.42, .70), (.42, .04), (.90, .04), (.90, .70), (.42, .70)], [(.56, .90), (.56, .52), (.48, .36)], [(.74, .90), (.74, .40), (.86, .40)], [(.42, .24), (.90, .24)]],
    "本": [[(.08, .70), (.92, .70)], [(.50, .96), (.50, .04)], [(.48, .68), (.30, .36), (.06, .18)], [(.52, .68), (.70, .36), (.94, .18)], [(.32, .22), (.68, .22)]],
    "月": [[(.24, .94), (.22, .34), (.08, .04)], [(.24, .94), (.80, .94), (.80, .04), (.66, .10)], [(.24, .66), (.80, .66)], [(.24, .40), (.80, .40)]],
    "火": [[(.24, .70), (.20, .56), (.11, .46)], [(.82, .74), (.76, .60), (.66, .50)], [(.50, .96), (.48, .60), (.34, .26), (.07, .04)], [(.50, .56), (.64, .26), (.95, .04)]],
    "天": [[(.14, .86), (.86, .86)], [(.06, .54), (.94, .54)], [(.50, .86), (.46, .46), (.30, .20), (.05, .04)], [(.52, .52), (.68, .22), (.96, .04)]],
    "0": [[(.50, .94), (.24, .74), (.24, .26), (.50, .06), (.76, .26), (.76, .74), (.50, .94)]], "1": [[(.32, .76), (.54, .94), (.54, .06)]],
    "2": [[(.24, .74), (.46, .94), (.74, .76), (.68, .48), (.24, .08), (.80, .08)]], "3": [[(.26, .84), (.52, .94), (.74, .74), (.48, .52), (.78, .28), (.52, .06), (.22, .16)]],
    "4": [[(.62, .06), (.62, .94), (.18, .30), (.84, .30)]], "5": [[(.74, .92), (.32, .92), (.28, .56), (.58, .60), (.78, .32), (.54, .06), (.22, .14)]],
    "6": [[(.70, .90), (.38, .66), (.24, .30), (.48, .06), (.76, .26), (.56, .48), (.28, .36)]], "7": [[(.20, .92), (.80, .92), (.44, .06)]],
    "8": [[(.50, .52), (.26, .74), (.50, .94), (.74, .74), (.50, .52), (.22, .26), (.50, .06), (.78, .26), (.50, .52)]], "9": [[(.74, .62), (.48, .50), (.26, .72), (.50, .94), (.74, .72), (.70, .34), (.44, .06)]],
})


# ============================================================================ 作画小件（图集里每张画布高恒为 1，宽 = 宽高比）
def at(p, pts, L, W, col, ang=0.0, brush="flat", brk=(0.12, 0.88), **k):
    T.at(p, pts, L, W, [col] if isinstance(col, np.ndarray) else col, ang, brush, brk, **k)


def shades(cols, k=(0.93, 1.06), n=2):
    """一组颜色各自再调出深浅两三档，叠色用。"""
    return [K.srgb(c) * f * A3(1 + (f - 1) * .10, 1, 1 - (f - 1) * .10) for c in cols for f in np.linspace(*k, n)]


def lay(p, r, x0, y0, x1, y1, n, L, W, cols, vert=False, brush="dry", brk=(0.05, 0.95), jit=0.012, grain=0.08, da=0.02, wrap=False):
    """在矩形里撒 n 笔，整笔不出界（wrap 时顺笔方向可以跨过接缝）。L、W 是占矩形长、宽的比例。"""
    if n < 1:
        return
    lx, ly = x1 - x0, y1 - y0
    long, short = (ly, lx) if vert else (lx, ly)
    Ls, Ws = r.uniform(*L, n) * long, r.uniform(*W, n) * short
    u = r.uniform(0, 1, n) * long if wrap else Ls / 2 + r.uniform(0, 1, n) * np.maximum(long - Ls, 0)
    v = Ws / 2 + r.uniform(0, 1, n) * np.maximum(short - Ws, 0)
    xy = np.stack([x0 + v, y0 + u] if vert else [x0 + u, y0 + v], 1)
    pal = np.array([K.srgb(c) for c in cols])
    for i in range(n):
        p.strokes(1, (Ls[i],) * 2, (Ws[i],) * 2, None, xy=xy[i:i + 1], rgb=pal[r.integers(0, len(pal), 1)], ang=(pi / 2 if vert else 0, da), brush=brush, brk=brk, jit=jit, grain=grain)


def fill(p, x0, y0, x1, y1, cols, n=4, horiz=True, over=1.10, jit=0.012, grain=0.05, dens=1.0):
    """铺一块底：宽笔打底，再叠一层枯笔、几根细的亮线暗线。"""
    T.fill(p, x0, y0, x1, y1, cols, n, horiz, (0.25, 0.75), jit, grain, over)
    m = int(dens * min(46, 6 + 60 * abs(x1 - x0) * abs(y1 - y0)))
    r, vert = p.rng, not horiz
    lay(p, r, x0, y0, x1, y1, m, (.16, .46), (.5 / n, 1.1 / n), shades(cols), vert, "dry", grain=.07)
    lay(p, r, x0, y0, x1, y1, m // 2, (.10, .32), (.12 / n, .30 / n), shades(cols, (.86, 1.10)), vert, "leaf", grain=.04, da=.03)


def write(p, r, text, x, y, h, col, gap=1.10, vert=False, w=0.115):
    """x, y 是第一个字的左下角。"""
    for i, ch in enumerate(text):
        ox, oy = (x, y - i * h * gap) if vert else (x + i * h * gap, y)
        for s_ in T.GLYPH[ch]:
            P = np.asarray(s_, float) + r.normal(0, 0.006, (len(s_), 2))
            d = P[1:] - P[:-1]
            n, q, ww = np.linalg.norm(d, axis=1), (P[1:] + P[:-1]) / 2 * h + [ox, oy], w * (0.72 if len(T.GLYPH[ch]) > 9 else 1.0) * h
            for a in range(len(n)):
                p.strokes(1, (n[a] * h + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.005, brk=(0.35, 0.6))
            if len(n) > 1:
                p.strokes(len(n) - 1, (ww * 0.98,) * 2, (ww * 0.98,) * 2, [col], xy=P[1:-1] * h + [ox, oy], brush="dab", jit=0.004, brk=(0.35, 0.6))


def dot(p, x, y, d, col, sq=1.0, ang=0.0):
    p.strokes(1, (d, d), (d * sq, d * sq), [col], xy=[(x, y)], ang=(ang, 0), brush="dab", jit=0.0, brk=(0.4, 0.6))


def ln(p, x0, y0, x1, y1, w, col, brush="flat", grain=0.06):
    """两点之间一笔。"""
    L = math.hypot(x1 - x0, y1 - y0)
    p.strokes(1, (L * 1.04, L * 1.04), (w, w), None, rgb=[K.srgb(col)], xy=[((x0 + x1) / 2, (y0 + y1) / 2)], ang=(math.atan2(y1 - y0, x1 - x0), 0), brush=brush, flip=False, jit=0.0, grain=grain, brk=(0.15, 0.85))


def fuji(p, r, x, y, w, h, body, snow, line=0.62, n=26, shade=None):
    """一座原创的富士：长长的凹坡、平顶、参差的雪线。左坡受光右坡背光，笔都顺着山势往下走。x 山顶中线，y 山脚。"""
    H = abs(h)
    hw = lambda q: w * (0.5 * (1 - q) ** 1.55 * 0.88 + 0.060)
    edge = lambda u: line + 0.07 * np.sin(u * 9 + x * 5) + 0.05 * np.sin(u * 23 + 1.0) + 0.05 * np.abs(u)
    for k in range(n):
        q = (k + 0.5) / n
        at(p, [(x, y + q * h)], 2.06 * hw(q), H / n * 1.7, snow if q > line + 0.10 else body, 0, da=0.0, jit=0.006, flip=bool(k % 2))
    m = int(np.clip(420 * H * w, 26, 260))
    u, q = r.uniform(-.96, .96, m), r.uniform(0.03, 0.97, m) ** 1.1
    dark = shades([shade or body], (.86, .96), 2)
    lite = shades([body], (1.0, 1.12), 2)
    lq = np.minimum(.16, .9 * (1 - q) + .04)
    dx = u * (hw(q - .02) - hw(q + .02)) / .04
    a = np.arctan2(h, -dx)
    for i in range(m):
        s_ = q[i] - lq[i] * .4 > edge(u[i])
        c = (shades([snow], (.985, 1.0), 2) if u[i] < .12 else shades([snow], (.84, .92), 2)) if s_ else (lite if u[i] < .05 else dark)
        if not s_ and q[i] > edge(u[i]) - .10:
            continue
        L = math.hypot(lq[i] * H, dx[i] * lq[i]) * (1.0 if s_ else 1.4)
        p.strokes(1, (L,) * 2, (w * .016, w * .034), None, xy=[(x + u[i] * hw(q[i]) * .95, y + q[i] * h)], rgb=[c[int(r.integers(len(c)))]], ang=(a[i], .05), brush="flat" if i % 3 else "leaf", brk=(.05, .95), jit=.012, grain=.05)
    for i in range(11):                                                             # 雪一条条往下淌
        u_ = (i + .5) / 11 * 2 - 1
        q1, q0 = line + .20, edge(u_) - .05 - .13 * r.random() - .05 * (i % 2)
        ln(p, x + u_ * hw(q1) * .9, y + q1 * h, x + u_ * hw(q0) * .98, y + q0 * h, w * .024, snow if u_ < .2 else K.srgb(snow) * .92, "leaf")
    for u_ in (-0.5, 0.0, 0.5):                                                     # 平顶的三个小尖
        dot(p, x + u_ * w * 0.075, y + h * (0.985 + 0.010 * (u_ == 0)), w * 0.036, snow, 0.7)


def cloudband(p, r, x0, x1, y, w, col, n=4):
    """一缕横云：几笔扁的叠起来。"""
    for k in range(n):
        L = (x1 - x0) * r.uniform(0.45, 0.8)
        at(p, [(r.uniform(x0 + L / 2, x1 - L / 2), y + (k - n / 2) * w * 0.55)], L, w, col, 0, "leaf", da=0.01)


def pine(p, r, x, y, h, col="#3F5F4A", trunk="#6B4F3C"):
    ln(p, x, y, x + h * 0.10, y + h * 0.75, h * 0.07, trunk, "flat")
    for q, w in ((0.45, 0.8), (0.68, 0.62), (0.88, 0.40), (1.0, 0.22)):
        at(p, [(x + h * 0.08 * q * 1.2 + r.normal(0, 0.02) * h, y + h * q)], h * w, h * 0.17, col, 0, "dab")


def ring(p, x, y, r0, r1, col, n=None):
    """一圈：沿圆周首尾相接的宽笔，再压几笔深浅。"""
    m, q = n or max(14, int(90 * r1)), (r0 + r1) / 2
    for k, c in ((1.0, [col]), (.45, shades([col]))):
        for t in (np.arange(m) + p.rng.random()) * TAU / m:
            at(p, [(x + q * cos(t), y + q * sin(t))], TAU * q / m * 1.35, abs(r1 - r0) * 1.06 * k, [c[int(p.rng.integers(len(c)))]] if k == 1 else c, t + pi / 2, "flat" if k == 1 else "dry", da=0.0)


def weave(p, r, W, n, lite, dark, horiz=True):
    """织纹：经纬两向的短细线。"""
    for a in (0.0, pi / 2):
        p.strokes(n, (.05, .16), (.0035, .0070), [lite, dark], ang=(a, .02), brush="line", brk=(.1, .9), xy=np.stack([r.uniform(0, W, n), r.uniform(0, 1, n)], 1))


def petals(p, r, x, y, d, col, eye="#F0C860", n=5, w=0.62):
    a0 = r.uniform(0, TAU)
    for a in a0 + np.arange(n) * TAU / n:
        at(p, [(x + d * 0.27 * cos(a), y + d * 0.27 * sin(a))], d * 0.52, d * 0.52 * w, col, a, "dab", da=0.0)
        at(p, [(x + d * 0.22 * cos(a), y + d * 0.22 * sin(a))], d * 0.34, d * 0.52 * w * .34, shades([col], (.88, .88), 1), a, "leaf", da=0.0, flip=False)
        at(p, [(x + d * 0.36 * cos(a + .2), y + d * 0.36 * sin(a + .2))], d * 0.22, d * 0.10, shades([col], (1.07, 1.07), 1), a, "leaf", da=0.0)
    dot(p, x, y, d * 0.20, eye)


# ---------------------------------------------------------------------------- 图集：每格 (宽, 高, 底色, 是否四方连续, 画法)
CELLS = {}


def cell(name, w, h, base, wrap=False):
    def deco(fn):
        CELLS[name] = (w, h, base, wrap, fn)
        return fn
    return deco


@cell("blank", 64, 64, "#FFFFFF")
def _(p, r, W):
    T.fill(p, 0, 0, W, 1, ["#FFFFFF", "#FBFBF9"], 5, over=1.3)


@cell("scroll", 256, 576, "#EFE6D0")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#EFE6D0", "#EBE0C8", "#F2EAD8"], n=9, over=1.1)
    at(p, [(W * .72, .80)], .085, .085, "#D8694A", 0, "dab")
    fuji(p, r, W * .5, .40, W * 1.05, .27, "#7C8FA0", "#F8F4E8", shade="#6C7F92")
    for y, c in ((.42, "#EFE6D0"), (.38, "#E8DEC8"), (.33, "#EFE6D0")):
        cloudband(p, r, -.05, W + .05, y, .035, c, 5)
    for x, h in ((.05, .13), (.11, .10), (.33, .12), (.40, .15)):
        pine(p, r, x, .15, h, "#4E6656")
    fill(p, 0, 0, W, .15, ["#C9CDB8", "#BFC5AE", "#D3D3BF"], n=4)
    for k in range(5):
        cloudband(p, r, 0, W, .03 + k * .024, .008, "#F2EBDA", 2)
    write(p, r, "富士", .035, .90, .050, "#5A4A40", vert=True)
    dot(p, .062, .80, .030, "#C0432F", 1.0)


@cell("fuji_day", 512, 320, "#A9CFDA")
def _(p, r, W):
    fill(p, 0, .42, W, 1, ["#A4CCDA", "#B4D6DE", "#98C3D5"], n=9)
    for x, y, L in ((.32, .86, .5), (1.22, .80, .6), (1.02, .92, .3)):
        cloudband(p, r, x - L / 2, x + L / 2, y, .045, "#F6F4EA", 5)
    fuji(p, r, W * .53, .36, 1.25, .44, "#5F83A6", "#F8F5EA", shade="#52759A")
    for x in np.linspace(0, W, 9):
        at(p, [(x, .37 + .02 * sin(x * 7))], .34, .075, ["#6E9A78", "#7BA680", "#648F72"], 0, "dab")
    fill(p, 0, .10, W, .35, ["#7FB1C4", "#8CBCCB", "#74A7BC"], n=6)
    fuji(p, r, W * .53, .345, 1.1, -.20, "#7396AF", "#D9E6E6", n=16)
    for k in range(14):
        cloudband(p, r, 0, W, r.uniform(.12, .33), .008, "#C9DFE2", 1)
    fill(p, 0, 0, W, .11, ["#7FAE5C", "#6E9F52", "#8DB964"], n=3)
    ln(p, 1.06, .185, 1.24, .185, .030, "#7A5540")                                     # 一条小渔船
    ln(p, 1.15, .19, 1.15, .27, .010, "#5A4030")
    for x0 in (0.0, W):                                                                # 两边探进来的樱枝
        s = 1 if x0 == 0 else -1
        ln(p, x0, .97, x0 + s * .34, .80, .020, "#6B4A3A", "leaf")
        q = r.normal(0, 1, (46, 2)) * [.10, .06] + [x0 + s * .16, .86]
        at(p, q, .050, .044, ["#F6C9D2", "#F9DCE1", "#EFAFBF"], 0, "dab", da=1.0)
    q = np.stack([r.uniform(0, W, 40), r.uniform(.01, .09, 40)], 1)
    at(p, q, .026, .018, ["#F6C9D2", "#F3E08A", "#FFFFFF"], 0, "dab", da=1.0)


@cell("fuji_dusk", 384, 256, "#E9B98A")
def _(p, r, W):
    for k, c in enumerate(["#F1D09A", "#EFBF8C", "#E5A283", "#C98A8A", "#9A7C95", "#6F6C92", "#55608A"]):
        fill(p, 0, .34 + k * .095, W, .44 + k * .095, [c], n=2, over=1.06)
    fuji(p, r, W * .46, .32, 1.15, .40, "#5B5578", "#EBD3CB")
    for x in np.linspace(.05, W, 7):
        at(p, [(x, .33)], .36, .06, ["#48506A", "#525A74"], 0, "dab")
    fill(p, 0, 0, W, .31, ["#D9A48A", "#C98F86", "#E3B490"], n=6)
    for k in range(16):
        cloudband(p, r, 0, W, r.uniform(.02, .30), .010, ["#F3D3A6", "#8F7A92"][k % 2], 1)
    for x, h in ((.10, .52), (.24, .40), (1.36, .58)):
        pine(p, r, x, .02, h, "#33443F", "#3C3430")
    dot(p, W * .80, .60, .10, "#FBE7B2")


@cell("snowvil", 256, 320, "#5F7899")
def _(p, r, W):
    fill(p, 0, .5, W, 1, ["#4F6A8E", "#5B7698", "#6A84A3"], n=6)
    fuji(p, r, W * .5, .50, .85, .30, "#8296AE", "#F1F1EC", line=.35)
    fill(p, 0, 0, W, .50, ["#EDEFEC", "#E2E8EA", "#F4F4EF"], n=6)
    for x, y, s in ((.20, .34, .24), (.55, .26, .30), (.30, .10, .26)):
        fill(p, x - s * .34, y, x + s * .34, y + s * .30, ["#7A5A45", "#6B4E3D"], n=3)
        for k in range(6):
            at(p, [(x, y + s * (.30 + k * .075))], s * (1.05 - k * .17), s * .11, "#F8F7F2", 0, da=0.0)
        at(p, [(x - s * .12, y + s * .14), (x + s * .14, y + s * .14)], s * .13, s * .12, "#F6CF7A", 0)
    for x, y, h in ((.06, .30, .18), (.72, .40, .16), (.70, .08, .24)):
        pine(p, r, x, y, h, "#48606A")
    at(p, np.stack([r.uniform(0, W, 70), r.uniform(0, 1, 70)], 1), .014, .014, "#FFFFFF", 0, "dab")


@cell("calendar", 224, 320, "#F6F1E4")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F6F1E4", "#F2ECDC"], n=5, over=1.1)
    fill(p, .04, .54, W - .04, .94, ["#A9D0DA", "#B6D8DE"], n=5, over=1.0)
    fuji(p, r, W * .5, .62, .56, .22, "#5B7FA6", "#F8F5EA")
    fill(p, .04, .54, W - .04, .63, ["#E9B7C3", "#F0C9D1"], n=3, over=1.0)
    write(p, r, "4月", .06, .435, .075, "#B5432F")
    for k in range(7):
        for j in range(5):
            if 2 <= j * 7 + k < 32:
                at(p, [(.075 + k * .092, .375 - j * .074)], .036, .030, "#C0432F" if k == 0 else "#4F6F9A" if k == 6 else "#5A544C", 0, "dab")
    for j in range(6):
        ln(p, .04, .412 - j * .074, W - .04, .412 - j * .074, .005, "#CFC6B2")
    at(p, [(.075 + 3 * .092, .375 - 2 * .074)], .066, .066, "#E58A6A", 0, "dab")
    ln(p, 0, .975, W, .975, .05, "#8A6A4E")


@cell("map", 384, 288, "#EADFC2")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C9D3A4", "#D3D9B0", "#BFCB98"], n=8)
    for k in range(7):
        s = .62 - k * .08
        dot(p, .72, .34, s, ["#B7BF8E", "#C3BC8C", "#CDB489", "#C9A585", "#BE9A86", "#D9D2C6", "#F4F0E6"][k], .92)
    for x, y, a, b in ((.30, .78, .20, .09), (.56, .84, .24, .09), (.80, .86, .17, .08), (1.06, .76, .26, .10), (1.20, .50, .12, .20)):
        dot(p, x, y, a, "#6FA6BE", b / a)
    for q in ([(.0, .68), (.36, .70), (.72, .74), (1.0, .64), (1.33, .66)], [(1.0, .64), (1.05, .30), (.92, 0)], [(.36, .70), (.22, .36), (.30, 0)]):
        for u, v in zip(q[:-1], q[1:]):
            ln(p, *u, *v, .014, "#D8694A")
    for k in range(9):
        at(p, [(r.uniform(.1, 1.25), r.uniform(.1, .95))], .075, .016, "#6B5A4A", 0)
    write(p, r, "富士山", .56, .30, .085, "#6B4A3A", 1.05)
    fill(p, 0, .955, W, 1, ["#8A6A4E"], n=1)
    fill(p, 0, 0, W, .045, ["#8A6A4E"], n=1)


@cell("post_fire", 208, 304, "#2F3550")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#2F3550", "#363D5C", "#2A2F48"], n=7, horiz=False)
    fuji(p, r, W * .5, .50, .60, .22, "#4B5578", "#C9CEDA")
    for x in (.14, .34, .54):                                                          # 秋天的大松明
        fill(p, x - .035, .10, x + .035, .46, ["#8A5E3C", "#7A5236"], n=2, horiz=False)
        for q in (.16, .26, .36):
            ln(p, x - .045, q, x + .045, q, .014, "#D9BE8A")
        for a, s, c in ((0, .15, "#E2603A"), (.02, .11, "#F09A3E"), (.04, .07, "#F8DA7A")):
            at(p, [(x, .50 + a)], s * 1.5, s * .8, c, pi / 2, "leaf", flip=False)
    write(p, r, "火", W * .5 - .10, .775, .20, "#F2E3C0", w=.13)
    fill(p, 0, 0, W, .085, ["#C0432F", "#B53C2A"], n=2)


@cell("post_hike", 208, 304, "#F0D9A0")
def _(p, r, W):
    fill(p, 0, .3, W, 1, ["#F2DCA4", "#EFD292", "#F5E4B6"], n=6)
    dot(p, .50, .74, .20, "#E2785A")
    fuji(p, r, W * .42, .28, .90, .42, "#4F7F86", "#F7F2E4", shade="#447279")
    fill(p, 0, 0, W, .30, ["#5F8F5E", "#6E9D66", "#548354"], n=5)
    for q in ([(.0, .06), (.22, .14), (.40, .10), (.50, .24)],):
        for u, v in zip(q[:-1], q[1:]):
            ln(p, *u, *v, .022, "#E9D7AE")
    ln(p, .40, .115, .40, .185, .030, "#C0502F")                                       # 小小的登山人
    dot(p, .40, .205, .032, "#F0CBA8")
    ln(p, .37, .222, .43, .222, .014, "#E3CC8E")
    ln(p, .435, .09, .425, .20, .007, "#6B4F3C")
    write(p, r, "山", .06, .80, .15, "#3C5F64", w=.13)


@cell("post_card", 256, 192, "#8A6A4E")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#8A6A4E", "#7E6046"], n=5)
    for i in range(12):
        x, y = .17 + (i % 4) * .332, .17 + (i // 4) * .33
        c = [("#A9D0DA", "#5B7FA6"), ("#F1D09A", "#7A6A8E"), ("#F3CBD4", "#6C8FA8"), ("#3F4B6E", "#8FA0BE"), ("#CFE0C0", "#4F7F86"), ("#F4ECD8", "#C0553A")][(i * 5 + i // 4) % 6]
        fill(p, x - .14, y - .12, x + .14, y + .12, ["#F6F1E4"], n=2, over=1.0)
        fill(p, x - .125, y - .105, x + .125, y + .105, [c[0]], n=2, over=1.0)
        fuji(p, r, x, y - .09, .24, .14, c[1], "#F8F5EA", n=8)


def _art(name, base, fn):
    cell(name, 144, 208, base)(fn)


def _a1(p, r, W):
    fill(p, 0, 0, W, 1, ["#EFE8DA", "#EAE1D0"], n=6)
    ln(p, W * .5, .10, W * .48, .90, .016, "#6B7F5E")
    for k in range(7):
        for s in SIDES:
            y = .22 + k * .095
            at(p, [(W * .49 + s * .13, y + .05)], .27 - k * .02, .075, ["#7E9A6E", "#6B8A62", "#93AB7E"], s * .7 + (pi if s < 0 else 0) * 0 + (0 if s > 0 else pi), "leaf", flip=False)


def _a2(p, r, W):
    fill(p, 0, 0, W, 1, ["#D9C6B0", "#DDCDB9"], n=6)
    dot(p, W * .62, .72, .30, "#D9785A")
    for k, c in enumerate(["#8C9EA6", "#6F868F", "#546B75"]):
        for q in range(7):
            at(p, [(W * (.3 + .25 * k % 1), .40 - k * .13 - q * .02)], W * (.5 + q * .16), .05, c, 0, da=0.0)


def _a3(p, r, W):
    fill(p, 0, 0, W, 1, ["#3F5A78", "#466381", "#395370"], n=6)
    dot(p, W * .5, .66, .34, "#F2E6C4")
    dot(p, W * .58, .70, .28, "#456280")
    for k in range(5):
        cloudband(p, r, 0, W, .10 + k * .07, .020, ["#8FA9BC", "#6E8CA5"][k % 2], 2)


_art("art_leaf", "#EFE8DA", _a1)
_art("art_hill", "#D9C6B0", _a2)
_art("art_moon", "#3F5A78", _a3)


def _books(pal, wmin, wmax, tall, seed):
    def fn(p, r, W):
        r = np.random.default_rng(seed)
        fill(p, 0, 0, W, 1, ["#4B3A2E", "#43342A"], n=4)
        x = .01
        while x < W - .03:
            w = r.uniform(wmin, wmax)
            h, c = r.uniform(*tall), pal[int(r.integers(len(pal)))]
            lean = 0.0 if r.random() < .9 else .10
            at(p, [(x + w / 2 + lean * .3, h / 2)], h * 1.02, w * .98, c, pi / 2 - lean * .6, da=0.0, jit=.03)
            lite = "#F3EAD4" if np.mean(K.srgb(c)) < .72 else "#8A5A44"
            if r.random() < .75:
                at(p, [(x + w / 2 + lean * .3, h * r.uniform(.55, .68))], h * .30, w * .42, lite, pi / 2 - lean * .6, "flat")
            if r.random() < .5:
                at(p, [(x + w / 2, h * .16)], w * .9, .035, lite, 0)
            if w > .11:
                for q in np.linspace(.36, .76, 6):                                       # 书名一个个小字
                    at(p, [(x + w / 2 + lean * .3, h * q)], w * .34, .016, K.srgb(c) * (.62 if lite == "#F3EAD4" else 1.0) if .54 < q < .69 else lite, 0, "leaf")
                for q in (.93, .06):
                    at(p, [(x + w / 2, h * q)], w * .86, .010, lite, 0, "line")
            ln(p, x + w * .10, .02, x + w * .10 + lean * .6, h * .97, w * .09, K.srgb(c) * 1.12, "leaf")
            ln(p, x + w * .90, .02, x + w * .90 + lean * .6, h * .97, w * .10, K.srgb(c) * .84, "leaf")
            ln(p, x + w, .01, x + w, h * .98, .008, "#3A2C24")
            x += w + (.05 * lean * 10 if lean else 0)
        ln(p, 0, .008, W, .008, .03, "#3A2C24")
    return fn


BOOKPAL = ["#B5523C", "#3F6C82", "#E3B24C", "#5C7F5A", "#EDE3CC", "#7A4A5E", "#C98A5A", "#4B5A78", "#D9CDB2", "#8FA9A0", "#A83E36", "#F1E9D8"]
cell("books1", 768, 192, "#43342A")(_books(BOOKPAL, .10, .24, (.70, .96), 4))
cell("books2", 768, 192, "#43342A")(_books(["#EDE3CC", "#D9CDB2", "#8A5A3C", "#5A4636", "#7C6A50", "#A88A5E", "#4F5F56"], .14, .30, (.74, .96), 9))
cell("books3", 768, 144, "#43342A")(_books(["#F1E9D8", "#F4C2C8", "#A9CFDA", "#F2D88C", "#E58A6A", "#9CC08A", "#F6F1E4"], .13, .19, (.88, .93), 5))


@cell("covers", 256, 192, "#F1EADA")
def _(p, r, W):
    pal = [("#D8694A", "#F6EBD2"), ("#4F7F86", "#F2DCA4"), ("#F2DCA4", "#5A4A40"), ("#6E8F62", "#F6F1E4"), ("#3F5A78", "#F3CBD4"), ("#F3CBD4", "#B5432F"), ("#EDE3CC", "#3F6C82"), ("#7A4A5E", "#F1D09A")]
    for i in range(8):
        x, y = (i % 4) * W / 4, (i // 4) * .5
        a, b = pal[i]
        fill(p, x + .004, y + .006, x + W / 4 - .004, y + .494, [a], n=4, over=1.0)
        at(p, [(x + W / 8, y + .41)], .24, .050, b, 0)
        at(p, [(x + W / 8, y + .34)], .16, .022, b, 0)
        [lambda: fuji(p, r, x + W / 8, y + .06, .28, .16, b, "#FFFFFF", n=8), lambda: petals(p, r, x + W / 8, y + .17, .20, b), lambda: dot(p, x + W / 8, y + .17, .18, b), lambda: pine(p, r, x + W / 8, y + .05, .20, b, b)][i % 4]()
        ln(p, x + .012, y + .01, x + .012, y + .49, .014, "#8A7A66")


@cell("record", 128, 128, "#2B2A2C")
def _(p, r, W):
    for k, c in enumerate(["#2F2D30", "#3B383B", "#2B292C", "#3F3C3F", "#2D2B2E"]):
        ring(p, .5, .5, .5 - (k + 1) * .066, .5 - k * .066, c)
    for d in np.linspace(.40, .96, 9):
        for q in np.linspace(0, TAU, 22, endpoint=False):
            at(p, [(.5 + d / 2 * cos(q), .5 + d / 2 * sin(q))], .10, .004, "#57535A", q + pi / 2, "line")
    dot(p, .5, .5, .36, "#D8694A")
    dot(p, .5, .5, .30, "#E8A070")
    dot(p, .5, .5, .05, "#F6F1E4")
    for a in (.5, 2.2, 3.7):
        ln(p, .5 + .24 * cos(a), .5 + .24 * sin(a), .5 + .46 * cos(a), .5 + .46 * sin(a), .05, "#6A666A", "leaf")


@cell("fusuma", 512, 512, "#E9DFC6")
def _(p, r, W):
    """四分之二幅连着的淡山水：左半一扇、右半一扇。"""
    fill(p, 0, 0, W, 1, ["#EAE1C9", "#E6DBC0", "#EEE6D1"], n=9, over=1.06)
    fuji(p, r, .62, .50, .95, .26, "#A9B4B4", "#F4F0E2", n=22)
    for x, y, L in ((.30, .56, .7), (.80, .50, .5), (.55, .46, .8), (.15, .40, .4)):
        cloudband(p, r, x - L / 2, x + L / 2, y, .030, "#EFE7D2", 5)
    for x0, y, c in ((.0, .40, "#C2C5B4"), (.30, .37, "#B7BDAC"), (.68, .39, "#C2C5B4"), (.95, .42, "#B7BDAC")):
        for k in range(6):
            at(p, [(x0 + .03 * k, y - k * .016)], .16 + k * .07, .028, c, 0, "dab")
    fill(p, 0, .10, W, .30, ["#DDD9C4", "#D6D4BE", "#E3DDC8"], n=6, over=1.04)
    for k in range(16):
        cloudband(p, r, 0, W, r.uniform(.12, .30), .006, ["#C5CBBE", "#F0EAD8"][k % 2], 1)
    for x, h in ((.06, .20), (.15, .26), (.24, .17), (.88, .30), (.97, .22)):
        pine(p, r, x, .05, h, "#7F8F78", "#8A7A62")
    ln(p, .46, .205, .56, .205, .012, "#7A6A54")
    ln(p, .51, .21, .51, .26, .005, "#7A6A54")
    for k in range(5):
        x = .62 + k * .035
        ln(p, x, .70 + .012 * abs(k - 2), x + .016, .712 + .012 * abs(k - 2), .005, "#8A8474")
        ln(p, x + .016, .712 + .012 * abs(k - 2), x + .032, .70 + .012 * abs(k - 2), .005, "#8A8474")
    fill(p, 0, 0, W, .05, ["#CFC29E", "#C7B992"], n=2)


@cell("menu", 512, 256, "#C9A070")
def _(p, r, W):
    items = ["うどん", "ほうとう", "そば", "天丼", "肉うどん", "玉子丼", "定食", "山酒"]
    items[5], items[7] = "玉丼", "酒"
    for i, t in enumerate(items):
        x = i * W / 8
        fill(p, x + .008, .008, x + W / 8 - .008, .992, [["#D9B482", "#D3AC78"], ["#E3C594", "#DEBE8B"], ["#CFA873", "#CAA26D"]][i % 3], n=4, horiz=False, over=1.0, jit=.02)
        h = min(.175, .70 / len(t) / 1.08)
        write(p, r, t, x + W / 16 - h / 2, .90 - h, h, "#3E2C24" if i not in (1, 4) else "#A83A2A", 1.10, vert=True, w=.12)
        for k in range(3):
            at(p, [(x + W / 16, .125 - k * .034)], [.10, .10, .06][k], .015, "#A83A2A", 0)
        dot(p, x + W / 16, .955, .024, "#5A4030")


@cell("clock", 128, 128, "#F4EEDC")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F4EEDC", "#F0E8D2"], n=4)
    for i in range(12):
        a = i * TAU / 12
        ln(p, .5 + .36 * cos(a), .5 + .36 * sin(a), .5 + .43 * cos(a), .5 + .43 * sin(a), .05 if i % 3 == 0 else .026, "#4B3A2E")
    ln(p, .5, .5, .5 - .20, .5 + .12, .045, "#2E2622")
    ln(p, .5, .5, .5 + .08, .5 + .33, .030, "#2E2622")
    dot(p, .5, .5, .07, "#B08A3E")


@cell("tvcrt", 160, 128, "#8FB2B8")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#9CBFC2", "#A9C9C8", "#8FB4BA"], n=5)
    fuji(p, r, W * .60, .26, .9, .42, "#5F7F8E", "#EFF3EA", n=16)
    fill(p, 0, 0, W, .28, ["#7F9F72", "#75966A"], n=3)
    dot(p, .30, .50, .22, "#EFCBA6", 1.15)                                              # 天气预报员
    dot(p, .30, .60, .24, "#4A3A34", .62)
    fill(p, .15, .06, .45, .36, ["#C9705A", "#BF6650"], n=3)
    fill(p, .06, .05, W - .06, .16, ["#F3EBD6"], n=1)
    at(p, [(.40, .105), (.80, .105)], .30, .035, "#5A5048", 0)
    for y in np.linspace(.05, .95, 9):
        ln(p, 0, y, W, y, .008, "#C2D6D2")
    ln(p, .10, .62, .42, .94, .06, "#DCE9E4", "leaf")


@cell("tvbig", 352, 208, "#5F8FA6")
def _(p, r, W):
    fill(p, 0, .3, W, 1, ["#7FB0C4", "#8CBCCB", "#6FA2BA"], n=6)
    cloudband(p, r, .1, .9, .82, .05, "#EEF2EC", 6)
    fuji(p, r, W * .60, .30, 1.4, .44, "#4F7396", "#F4F4EE", shade="#446688")
    fill(p, 0, 0, W, .32, ["#5F8F5E", "#6E9D66", "#548354"], n=5)
    at(p, np.stack([r.uniform(0, W, 60), r.uniform(.02, .24, 60)], 1), .05, .04, ["#E9A5B6", "#F4C9D2", "#B98AC0"], 0, "dab")
    fill(p, 0, 0, W, .06, ["#22282C"], n=1)
    ln(p, 1.10, .55, 1.45, .96, .05, "#B9D3DA", "leaf")


@cell("drinks", 384, 192, "#E9EDE6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#E9EDE6", "#E0E7E2"], n=4)
    for lv in range(2):
        y0, m, x = lv * .5 + .035, 0, .035
        while x < W - .05:
            c = [("#C9483A", "#F6EBD8"), ("#6E9A56", "#F3EFD8"), ("#E5B244", "#8A4A2E"), ("#3F7F9C", "#F4F6F0"), ("#F3EFE4", "#C9583F"), ("#8A5A3C", "#F0DDB4"), ("#E88A4A", "#FBF3DC"), ("#5B6FA6", "#F0EFE6")][int(r.integers(8))]
            n = int(r.integers(2, 4))
            tall = r.random() < .6
            for _k in range(n):
                h = .36 if tall else .22
                at(p, [(x, y0 + h * .42)], h * .84, .066, c[0], pi / 2, da=0.0)
                if tall:
                    at(p, [(x, y0 + h * .92)], h * .26, .032, c[0], pi / 2, da=0.0)
                    at(p, [(x, y0 + h * 1.06)], .020, .036, "#F6F1E2", pi / 2, da=0.0)
                at(p, [(x, y0 + h * .42)], h * .34, .060, c[1], pi / 2, da=0.0)
                at(p, [(x - .018, y0 + h * .42)], h * .7, .010, "#FFFFFF", pi / 2, "line", da=0.0)
                x += .076
            x += .012
        ln(p, 0, lv * .5 + .014, W, lv * .5 + .014, .030, "#9AA5A6")


@cell("goods", 384, 192, "#8A6A48")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#6B5038", "#604732"], n=4)
    pal = ["#C9583F", "#E3B24C", "#5C8F86", "#F1EADA", "#7E9C5A", "#D98C5F", "#54788C", "#E9A5A0", "#8A4E3C", "#D9CDB2"]
    for lv in range(2):
        y0, x = lv * .5 + .035, .012
        while x < W - .05:
            c, k = pal[int(r.integers(10))], int(r.integers(4))
            w, h, n = [(.10, .30, 3), (.075, .20, 4), (.16, .24, 2), (.12, .36, 2)][k]
            for _k in range(n):
                fill(p, x + .003, y0, x + w - .003, y0 + h, [c], n=2, horiz=False, over=1.0)
                at(p, [(x + w / 2, y0 + h * .56)], w * .72, h * .26, "#F6EFDD" if c != "#F1EADA" else "#B5523C", 0)
                if k in (0, 2):
                    dot(p, x + w / 2, y0 + h * .56, w * .34, pal[(pal.index(c) + 3) % 10])
                x += w
            x += .015
        ln(p, 0, lv * .5 + .014, W, lv * .5 + .014, .032, "#A9855C")


@cell("tins", 256, 96, "#2F5F56")
def _(p, r, W):
    for i in range(6):
        x = i * W / 6
        c = ["#2F6F5E", "#B5432F", "#D9A441", "#3F5A78", "#7A4A5E", "#6E8F4E"][i]
        fill(p, x, 0, x + W / 6, 1, [c], n=3, horiz=False, over=1.0)
        fill(p, x + .07, .22, x + W / 6 - .07, .78, ["#F3EBD6", "#EFE5CC"], n=2, over=1.0)
        if i % 2 == 0:
            write(p, r, "茶", x + W / 12 - .15, .34, .30, "#4B3A2E", w=.12)
        else:
            petals(p, r, x + W / 12, .5, .34, c)
        ln(p, x + .02, .12, x + W / 6 - .02, .12, .03, "#E9C978")
        ln(p, x + .02, .90, x + W / 6 - .02, .90, .03, "#E9C978")


@cell("papers", 256, 192, "#B08A5E")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#BE9A6C", "#B69163", "#C5A277"], n=6)
    for x, y, w, h, c, k in ((.05, .50, .34, .44, "#F6F1E4", 0), (.43, .56, .30, .38, "#F2DCA4", 1), (.78, .48, .26, .46, "#F3CBD4", 0), (1.07, .54, .22, .40, "#CFE0D8", 2),
                             (.08, .06, .28, .38, "#CFE0C0", 2), (.40, .05, .42, .44, "#F6F1E4", 3), (.88, .06, .38, .38, "#F4EBD2", 0)):
        fill(p, x, y, x + w, y + h, [c], n=3, over=1.0)
        if k == 3:
            fuji(p, r, x + w / 2, y + .12, w * .9, h * .5, "#5B7FA6", "#FFFFFF", n=10)
        elif k == 1:
            petals(p, r, x + w / 2, y + h * .35, .16, "#D8694A")
        for q in range(4 if k == 0 else 2):
            at(p, [(x + w * .5, y + h * (.80 - q * .17))], w * (.75 - .2 * (q % 2)), .020, "#6B6258", 0, "line")
        dot(p, x + w / 2, y + h - .025, .032, ["#C0432F", "#3F7F9C", "#E3B24C"][k % 3])


@cell("carton", 128, 128, "#C49A68")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C9A06E", "#C49A68", "#CFA877"], n=5)
    ln(p, 0, .5, 1, .5, .13, "#E0C396")
    fill(p, .10, .10, .46, .36, ["#F3EBD6"], n=2, over=1.0)
    for q in range(3):
        at(p, [(.28, .30 - q * .07)], .26 - .06 * q, .022, "#5A5048", 0, "line")
    for x in (.70, .84):
        ln(p, x, .12, x, .34, .030, "#8A5A3C")
        at(p, [(x - .025, .30), (x + .025, .30)], .08, .026, "#8A5A3C", 0)


@cell("piano", 512, 64, "#F4EFE2")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F4EFE2", "#EFE9DA"], n=3)
    n = 49
    for i in range(n + 1):
        ln(p, i * W / n, 0, i * W / n, 1, .018, "#8A8276")
    for i in range(n):
        if i % 7 in (0, 1, 3, 4, 5):
            ln(p, (i + 1) * W / n, .38, (i + 1) * W / n, 1.05, .085, "#2B2624")


@cell("pc", 192, 128, "#F0EEE6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#7FB0C4", "#8CBCCB"], n=4)
    fuji(p, r, W * .7, 0, 1.1, .6, "#4F7396", "#F4F4EE", n=14)
    fill(p, .10, .22, .92, .86, ["#F6F3EA"], n=4, over=1.0)
    fill(p, .10, .78, .92, .88, ["#D8694A"], n=1, over=1.0)
    for q in range(6):
        at(p, [(.42 - .05 * (q % 3), .70 - q * .075)], .46 - .1 * (q % 3), .026, ["#7A7468", "#A9A294"][q % 2], 0, "line")
    fill(p, 0, 0, W, .08, ["#3B4A56"], n=1)


@cell("keys", 192, 64, "#D9D6CC")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C9C6BC"], n=2)
    for j in range(4):
        for i in range(14):
            if not (j == 0 and 3 < i < 10):
                at(p, [(.13 + i * .212, .15 + j * .235)], .17, .19, "#F1EEE4", 0)
    ln(p, .92, .15, 2.08, .15, .19, "#F1EEE4")


@cell("globe", 256, 128, "#6FA6BE")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#6FA6BE", "#7BB0C6", "#659DB7"], n=5)
    for x, y, a, b, t in ((.35, .70, .40, .30, -.3), (.55, .30, .22, .34, .2), (1.02, .72, .34, .20, .1), (1.05, .42, .30, .36, .1), (1.45, .72, .60, .34, 0), (1.70, .28, .24, .16, 0), (1.52, .52, .16, .20, .3)):
        for _k in range(5):
            dot(p, x + r.normal(0, a * .22), y + r.normal(0, b * .22), a * .62, ["#C9BE7A", "#A9B86E", "#D9B878"][_k % 3], b / a * .9, t)
    for y in (.25, .5, .75):
        ln(p, 0, y, W, y, .008, "#B9D6DC")
    fill(p, 0, .95, W, 1, ["#F3F1E8"], n=1)
    fill(p, 0, 0, W, .07, ["#F3F1E8"], n=1)


@cell("dial", 96, 96, "#2B2A2C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#2B2A2C"], n=2)
    dot(p, .5, .5, .96, "#4A474A")
    for i in range(10):
        a = i * TAU / 12 + .9
        dot(p, .5 + .34 * cos(a), .5 + .34 * sin(a), .15, "#F1EADA")
    dot(p, .5, .5, .40, "#EFE5CC")
    dot(p, .5, .5, .10, "#6B6258")


@cell("till", 128, 96, "#E6E0D0")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#E6E0D0", "#DED7C5"], n=3)
    for j in range(4):
        for i in range(6):
            at(p, [(.14 + i * .21, .15 + j * .235)], .165, .17, ["#F8F4E8", "#A9B8BC", "#E58A6A", "#7F9C7A"][0 if i < 3 else 1 if i < 5 else 2 + j % 2], 0)


@cell("lift", 64, 160, "#C9CBC6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C9CBC6", "#C2C5C0"], n=4)
    fill(p, .06, .78, W - .06, .95, ["#2E3236"], n=2, over=1.0)
    write(p, r, "3", .13, .795, .14, "#F08A4A", w=.15)
    for y, s in ((.52, 1), (.30, -1)):
        dot(p, W / 2, y, .16, "#F4F1E6")
        ln(p, W / 2 - .04, y - s * .02, W / 2, y + s * .03, .022, "#6A6F70")
        ln(p, W / 2 + .04, y - s * .02, W / 2, y + s * .03, .022, "#6A6F70")
    dot(p, W / 2, .12, .06, "#8E9490")


@cell("plates", 256, 64, "#F3EFE2")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F3EFE2", "#EDE8D8"], n=2)
    for i in range(8):
        x, y = (i % 4) * W / 4, .5 * (1 - i // 4)
        write(p, r, "%d0%d" % (1 + i // 4, 1 + i % 4), x + .20, y + .09, .32, "#4B4A48", .72, w=.13)
        ln(p, x, 0, x, 1, .02, "#A9A294")
    ln(p, 0, .5, W, .5, .02, "#A9A294")


@cell("ember", 256, 256, "#B9B2A6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#BDB6AA", "#B3ACA0", "#C8C2B6"], n=5)
    p.strokes(60, (.05, .16), (.03, .07), ["#CFC9BE", "#A8A196", "#BDB6AA"], ang=(0, 1), brush="dab")
    q = r.normal(0, .12, (34, 2)) + .5
    at(p, q, .11, .085, ["#3B3230", "#4A3A34", "#2E2826"], 0, "dab", da=1.0)
    at(p, r.normal(0, .085, (20, 2)) + .5, .085, .05, ["#E8683A", "#F0924A", "#D24A2E"], 0, "dab", da=1.0)
    at(p, r.normal(0, .06, (8, 2)) + .5, .045, .03, "#FBD07A", 0, "dab", da=1.0)


@cell("ledger", 128, 96, "#F6F1E4")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F6F1E4", "#F2ECDC"], n=3)
    ln(p, W / 2, 0, W / 2, 1, .022, "#B9AE98")
    for x0 in (.06, W / 2 + .05):
        for q in range(7):
            ln(p, x0, .86 - q * .12, x0 + .54, .86 - q * .12, .010, "#BCCAD0")
            if r.random() < .8:
                at(p, [(x0 + .16 + .05 * r.random(), .895 - q * .12)], .26, .034, "#4B4A58", 0, "line")
    ln(p, W / 2 + .05, .5, W / 2 + .59, .5, .008, "#D88A7A")


@cell("noren", 384, 176, "#38557A")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#3A577C", "#34506F", "#416086"], n=14, horiz=False)
    fuji(p, r, W * .5, .26, 1.0, .42, "#EDE6D4", "#EDE6D4", n=20)
    for k in range(5):
        cloudband(p, r, W * .18, W * .82, .24 - k * .018, .020, "#EDE6D4" if k % 2 else "#3A577C", 2)
    write(p, r, "山", .20, .36, .32, "#EDE6D4", w=.13)
    write(p, r, "麓", W - .52, .36, .32, "#EDE6D4", w=.13)
    ln(p, 0, .965, W, .965, .07, "#2C435F")
    weave(p, r, W, 320, "#5878A0", "#2A4262")


@cell("news", 128, 128, "#E9E4D6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#E9E4D6", "#E3DDCD"], n=4)
    fill(p, .08, .80, .70, .92, ["#4B4744"], n=2, over=1.0)
    fill(p, .50, .42, .92, .74, ["#A9A49A", "#8E8980"], n=3, over=1.0)
    fuji(p, r, .71, .45, .36, .20, "#6B6762", "#F1EEE6", n=8)
    for q in range(12):
        ln(p, .08, .73 - q * .055, .44, .73 - q * .055, .016, "#8E8980", "line")
        if q > 5:
            ln(p, .52, .73 - q * .055, .92, .73 - q * .055, .016, "#8E8980", "line")


@cell("scale", 96, 96, "#F4F1E6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F4F1E6"], n=3)
    for i in range(16):
        a = i * TAU / 16
        ln(p, .5 + .34 * cos(a), .5 + .34 * sin(a), .5 + .43 * cos(a), .5 + .43 * sin(a), .03, "#5A5450")
    ln(p, .5, .5, .70, .74, .035, "#C0432F")
    dot(p, .5, .5, .09, "#5A5450")


@cell("sack", 128, 160, "#E3D3AC")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#E6D8B4", "#DFCFA6", "#EADDBC"], n=6, horiz=False)
    dot(p, W / 2, .56, .54, "#B5432F")
    write(p, r, "米", W / 2 - .17, .39, .34, "#F6EFDD", w=.14)
    at(p, [(W / 2, .16), (W / 2, .10)], .46, .030, "#5A5048", 0)


@cell("notes", 128, 160, "#D3DAD6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F1F0EA", "#ECEBE4"], n=4)
    for x, y, w, h, c in ((.08, .58, .30, .34, "#F6EBAE"), (.44, .50, .28, .40, "#F3CBD4"), (.10, .12, .34, .38, "#F9F6EC"), (.50, .10, .24, .30, "#CFE0D8")):
        fill(p, x, y, x + w, y + h, [c], n=2, over=1.0)
        for q in range(3):
            at(p, [(x + w / 2, y + h * (.68 - q * .2))], w * .66, .020, "#8A8276", 0, "line")
        dot(p, x + w / 2, y + h - .03, .055, ["#C0432F", "#3F7F9C", "#6E9A56", "#E3B24C"][int(x * 10) % 4])


# ---- 布纹（四方连续）
@cell("cl_flower", 256, 256, "#B8473A", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#B8473A", "#B04236", "#C04E40"], n=8, over=1.2)
    for x, y, d, c in ((.25, .27, .30, "#F4E3C4"), (.74, .70, .32, "#F2C9A0"), (.72, .20, .20, "#EFA79A"), (.22, .74, .21, "#F4E3C4"), (.50, .48, .15, "#E9B24C"), (.98, .45, .16, "#F2C9A0"), (.48, .96, .17, "#EFA79A")):
        for a in range(4):
            aa = a * pi / 2 + x * 9
            at(p, [(x + d * .62 * cos(aa), y + d * .62 * sin(aa))], d * .55, d * .22, ["#4F6F5A", "#3F5F52"], aa + .4, "leaf", da=0.0)
        petals(p, r, x, y, d, c, "#E3A63E", 6)
        petals(p, r, x, y, d * .5, "#FBF1DC" if c != "#F4E3C4" else "#EFA79A", "#C98A2E", 6)
    weave(p, r, W, 420, "#D9705E", "#94352A")


@cell("cl_futon", 224, 224, "#7F9DB4", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#89A6BA", "#7F9DB4", "#93AEC0"], n=7, over=1.2)
    for x, y, d in ((.22, .24, .26), (.72, .30, .22), (.45, .70, .28), (.92, .80, .20)):
        petals(p, r, x, y, d, ["#F3EEE2", "#F1DDE0", "#F6F1E4"][int(d * 100) % 3], "#E3B24C", 5, .8)
        at(p, [(x + d * .7, y - d * .4), (x - d * .6, y + d * .5)], d * .5, d * .2, "#5E7F6A", .7, "leaf")
    p.strokes(26, (.03, .05), (.02, .03), ["#DCE6E6"], ang=(0, 1), brush="dab")
    weave(p, r, W, 380, "#A9C1CF", "#6B8AA2")


@cell("cl_kara", 160, 160, "#3F6A54", True)
def _(p, r, W):
    """唐草：一卷卷的藤。"""
    fill(p, 0, 0, W, 1, ["#3F6A54", "#3A634E", "#45725B"], n=6, over=1.2)
    for x, y, s in ((.27, .28, 1), (.77, .28, -1), (.52, .78, 1), (.02, .78, -1)):
        t = np.linspace(0, 2.6 * pi / 1.3, 16)
        q = np.stack([x + s * (.03 + .030 * t) * np.cos(t), y + (.03 + .030 * t) * np.sin(t)], 1)
        for u, v in zip(q[:-1], q[1:]):
            ln(p, *u, *v, .026, "#EDE6D0")
        dot(p, *q[0], .05, "#EDE6D0")
        at(p, [q[-1]], .10, .045, "#EDE6D0", .8, "leaf")
    weave(p, r, W, 320, "#5F8A70", "#2F5442")


@cell("cl_kasuri", 192, 192, "#2F4766", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#304968", "#2B4260", "#365070"], n=9, over=1.2, horiz=False)
    for i in range(4):
        for j in range(4):
            x, y = (i + .5) / 4, (j + .5) / 4
            if (i + j) % 2:
                ln(p, x - .055, y, x + .055, y, .026, "#E4E2D4", "dry")
                ln(p, x, y - .055, x, y + .055, .026, "#E4E2D4", "dry")
            else:
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    dot(p, x + a * .026, y + b * .026, .026, "#B9C6CC")
    weave(p, r, W, 420, "#4F6A8C", "#223650")


@cell("cl_check", 192, 192, "#EFE4CC", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F1E8D4", "#EDE2CA"], n=4, over=1.2)
    for k in range(4):
        q = (k + .25) / 4
        ln(p, 0, q, 1, q, .11, "#D9A08A")
        ln(p, q, 0, q, 1, .11, "#D9A08A")
    for k in range(4):
        for j in range(4):
            at(p, [((k + .25) / 4, (j + .25) / 4)], .11, .11, "#BF6650", 0)
    weave(p, r, W, 150, "#FBF5E6", "#C9A98E")


@cell("cl_stripe", 192, 192, "#EDE7DA", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F1ECE0", "#EBE4D5"], n=4, horiz=False, over=1.2)
    for q, w, c in ((.12, .10, "#8FA9B4"), (.27, .025, "#8FA9B4"), (.50, .025, "#D9A66A"), (.62, .10, "#8FA9B4"), (.77, .025, "#8FA9B4"), (.95, .025, "#D9A66A")):
        ln(p, q, 0, q, 1, w, c)
    weave(p, r, W, 150, "#FBF8EF", "#CFC6B2")


@cell("cl_rug", 192, 192, "#EAE1CF", True)
def _(p, r, W):
    """北欧织毯：一排排菱形和锯齿。"""
    fill(p, 0, 0, W, 1, ["#ECE3D2", "#E6DCC8"], n=6, over=1.2)
    for y, c in ((.0, "#5F7F8C"), (.5, "#C98A5A")):
        ln(p, 0, y + .06, 1, y + .06, .030, c)
        ln(p, 0, y + .44, 1, y + .44, .030, c)
        for k in range(4):
            x = (k + .5) / 4
            for s, cc in ((.115, c), (.065, "#ECE3D2"), (.032, c)):
                p.strokes(1, (s * 1.7,) * 2, (s * 1.7,) * 2, [cc], xy=[(x, y + .25)], ang=(pi / 4, 0), brush="flat", jit=0, grain=.03)
    weave(p, r, W, 240, "#F8F3E6", "#C9BA9C")


@cell("cl_warp", 256, 256, "#E4E6E0", True)
def _(p, r, W):
    """富士吉田的蓝白条布：细经线、一排小小的山。"""
    fill(p, 0, 0, W, 1, ["#E9EAE3", "#E1E4DF"], n=8, horiz=False, over=1.2)
    for i in range(32):
        c = "#3F6390" if (i // 4) % 2 == 0 else "#A9BCCB" if i % 4 == 1 else None
        if c:
            ln(p, (i + .5) / 32, 0, (i + .5) / 32, 1, .022, c)
    fill(p, 0, .38, 1, .64, ["#2E4C74", "#2A466C"], n=4, over=1.2)
    for k in range(4):                                                                # 深蓝地上一排白色小山
        fuji(p, r, (k + .5) / 4, .42, .26, .15, "#A9BCCB", "#F4F1E4", n=9)
    for y in (.36, .66):
        ln(p, 0, y, 1, y, .016, "#2E4C74")
    weave(p, r, 1, 90, "#F8F8F2", "#7F9AB2")
    p.strokes(70, (.10, .3), (.004, .008), ["#FFFFFF", "#8FA6BA"], ang=(0, .01), brush="line")


@cell("cl_asa", 160, 160, "#C9A2A0", True)
def _(p, r, W):
    """麻叶纹。"""
    fill(p, 0, 0, W, 1, ["#CFA9A6", "#C79F9C"], n=5, over=1.2)
    for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1), (.5, .5)):
        for a in range(6):
            t = a * pi / 3 + pi / 6
            ln(p, cx, cy, cx + .29 * cos(t), cy + .29 * sin(t), .020, "#F6ECE4")
            ln(p, cx + .29 * cos(t), cy + .29 * sin(t), cx + .29 * cos(t + pi / 3), cy + .29 * sin(t + pi / 3), .020, "#F6ECE4")
    weave(p, r, W, 320, "#E3C4C0", "#AE8683")


@cell("rug_round", 256, 256, "#D9CDB4")
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#D9CDB4"], n=6)
    for r0, r1, c in ((.0, .10, "#EDE4D0"), (.10, .16, "#8FA58C"), (.16, .25, "#E6DCC6"), (.25, .30, "#D9A06A"), (.30, .38, "#E6DCC6"), (.38, .43, "#8FA58C"), (.43, .475, "#E6DCC6"), (.475, .50, "#C9A874")):
        ring(p, .5, .5, r0, r1, c)
    for i, d in enumerate(np.linspace(.08, .98, 22)):                                  # 辫绳一圈圈盘出来
        for q in np.linspace(0, TAU, int(60 * d) + 8, endpoint=False):
            at(p, [(.5 + d / 2 * cos(q), .5 + d / 2 * sin(q))], .024, .0065, "#A8926E" if i % 2 else "#F8F2E2", q + pi / 2 + (.5 if i % 2 else -.5), "leaf")


@cell("washi", 256, 256, "#F6F1E3", True)
def _(p, r, W):
    """和纸：软晕里埋着长长短短的楮纤维。"""
    p.strokes(40, (.3, .8), (.15, .4), ["#F8F4E8", "#F3EDDD", "#F6F1E3"], ang=(.4, .8), brush="wash", alpha=.8, brk=(.2, .8))
    p.strokes(150, (.05, .22), (.002, .005), ["#E2D8C0", "#FFFDF6", "#E9E0CB", "#D9CDB2"], ang=(.3, 1.2), brush="line", brk=(.1, .9))
    p.strokes(24, (.02, .06), (.006, .012), ["#E6DCC6", "#FFFDF6"], ang=(0, 2), brush="leaf", brk=(.1, .9))


ATLAS, PAGE = {}, 2048


def pack():
    """架式排格：高的先放。返回 {名: (x, y, w, h)} 像素。"""
    x = y = row = 0
    for n, (w, h, *_r) in sorted(CELLS.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
        if x + w > PAGE:
            x, y, row = 0, y + row, 0
        ATLAS[n] = (x, y, w, h)
        x, row = x + w, max(row, h)
    if y + row > PAGE:
        raise ValueError("图集放不下：需要 %d" % (y + row))
    return y + row


print("图集用到 %d / %d 行" % (pack(), PAGE), flush=True)


def pixels(im):
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


def painted(name, size, span, base, wrap, seed, fn):
    """单独一小张画布画完取回像素 (颜色, 破边)，不落盘。"""
    p = K.Painter(name, size, span, base, tile=wrap, seed=seed)
    fn(p)
    out = []
    for im in p.render(samples=16, save=False):
        out.append(pixels(im).copy())
        f = im.filepath_raw
        bpy.data.images.remove(im)
        if f.startswith(tempfile.gettempdir()) and os.path.exists(f):
            os.remove(f)
    return out


def store(name, pages):
    out = []
    for sfx, a in zip(("_col", "_brk"), pages):
        old = bpy.data.images.get(name + sfx)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(name + sfx, a.shape[1], a.shape[0], alpha=False)
        im.colorspace_settings.name = "Non-Color" if sfx == "_brk" else "sRGB"
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw, im.file_format = os.path.join(K.TEXDIR, name + sfx + ".png"), "PNG"
        im.save()
        im.pack()
        out.append(im)
    return out


def tex_atlas():
    def paint():
        pages = [np.ones((PAGE, PAGE, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = 0.5
        for i, (n, (x, y, w, h)) in enumerate(ATLAS.items()):
            _w, _h, base, wrap, fn = CELLS[n]
            for pg, a in zip(pages, painted("M7_" + n, (w, h), (w / h, 1.0), base, wrap, 700 + i, lambda p: fn(p, np.random.default_rng(40 + i), w / h))):
                pg[y:y + h, x:x + w] = a
        return store(PRE + "Atlas", pages)
    return K.tex(PRE + "Atlas", paint)


# ---------------------------------------------------------------------------- 面材图集 4096×2048：前 5 种 2 m 一格占 1024 像素，其余 1 m 一格占 512；四周各 16 像素回绕边防串色
SKINS, BIG = {}, 5


def skin(name, base):
    def deco(fn):
        SKINS[name] = (len(SKINS), 2.0 if len(SKINS) < BIG else 1.0, base, fn)
        return fn
    return deco


def slot(i):
    """格号 → 左下角像素、边长。"""
    if i < BIG:
        return (i % 4) * 1024, (i // 4) * 1024, 1024
    s_, j = BIG + (i - BIG) // 4, (i - BIG) % 4
    return (s_ % 4) * 1024 + (j % 2) * 512, (s_ // 4) * 1024 + (j // 2) * 512, 512


@skin("Tatami", "#C9BE82")
def _(p, r):
    """1×2 m 一张，长边沿 v，墨绿布边在两条长边；第二列错开半张。灯芯草一根根横着编，露出一点经线的起伏。"""
    t = ["#CFC48C", "#C6BB7E", "#D4CA96", "#BFB477", "#CBC088", "#C9C08E"]
    for i in range(2):
        for j in range(2):
            y0 = j * 2.0 - (0 if i == 0 else 1.0)
            k = .97 if (i + j) % 2 else 1.02
            T.fill(p, i, y0, i + 1.0, y0 + 2.0, ["#C6BB7E", "#CBC088"], 14, over=1.0)
            n = 170
            q = y0 + (np.arange(n) + .5) * 2 / n
            for u in (.28, .72):
                p.strokes(n, (.46, .52), (.0095, .0125), None, rgb=np.array([K.srgb(t[g]) for g in r.integers(0, 6, n)]) * k, xy=np.stack([np.full(n, i + u) + r.normal(0, .02, n), q], 1), ang=(0, .001), brush="flat", grain=.07, brk=(.08, .92))
    m = 5200                                                                         # 编纹：错开的短草节，亮一根暗一根
    row = r.integers(0, 340, m)
    col = r.integers(0, 60, m) + .5 * (row % 2)
    x = (col / 60 * 2) % 2
    p.strokes(m, (.018, .034), (.0035, .0060), ["#E0D7A6", "#B0A568", "#D8CE9A", "#A99E62", "#BDB276"], ang=(0, .03), brush="leaf", brk=(.05, .95), xy=np.stack([x, (row + .5) / 340 * 2], 1))
    p.strokes(26, (.25, .6), (.12, .3), ["#D6CB98", "#BDB580", "#D9CFA2"], ang=(pi / 2, .4), brush="wash", alpha=.38, brk=(.2, .8))    # 走得多的地方磨亮
    for i in range(2):
        ln(p, i, .0 if i == 0 else 1.0, i + 1, .0 if i == 0 else 1.0, .010, "#6B6440")
        ln(p, i, .012 if i == 0 else 1.012, i + 1, .012 if i == 0 else 1.012, .006, "#E0D7A6")
        for s_ in (.020, .980):
            at(p, [(i + s_, q * .25 + .125) for q in range(8)], .28, .040, ["#4B5842", "#445039", "#52604A"], pi / 2, da=0.0, grain=.06)
            for q in range(40):                                                      # 布边上的小菱纹
                at(p, [(i + s_, q * .05 + .025)], .026, .008, "#8E9A72" if q % 2 else "#6F7C5A", pi / 2, "leaf")
                at(p, [(i + s_ - .011, q * .05), (i + s_ + .011, q * .05)], .020, .004, "#76835F", pi / 2 + (.5 if q % 2 else -.5), "leaf")
            for e in (-.0195, .0195):
                at(p, [(i + s_ + e, q * .25 + .125) for q in range(8)], .27, .004, "#343D2C", pi / 2, "line", da=.002)


def boards(cols, dark, lite, seam, width, joints=True, vert=False, batten=None):
    """木板面：逐块铺底，再叠宽笔、枯笔、暗筋、亮线、节疤；板端都接在整米上。"""
    def fn(p, r):
        nb = int(round(2 / width))
        for k in range(nb):
            q0, q1 = k * width, (k + 1) * width
            js = ([0.0, 1.0] if k % 2 else [float(k % 4 == 0)]) if joints else [0.0]
            js += [js[0] + 2.0]
            for a, b in zip(js[:-1], js[1:]):
                c = K.srgb(cols[int(r.integers(len(cols)))])
                pal = [c * f * A3(1 + g, 1, 1 - g) for f, g in ((.95, .0), (1.0, .01), (1.05, -.01), (.98, .02), (1.02, -.02))]
                R_ = (q0, a, q1, b) if vert else (a, q0, b, q1)
                wr, ln_ = not joints, b - a
                T.fill(p, *R_, pal[:3], max(2, int(width / .06)), not vert, (.2, .8), .010, .06, 1.14 if wr else 1.0)
                lay(p, r, *R_, int(11 * ln_), (.25 / ln_, .75 / ln_), (.10, .30), pal, vert, "flat", grain=.12, da=.006, wrap=wr)
                lay(p, r, *R_, int(16 * ln_), (.18 / ln_, .60 / ln_), (.04, .14), pal + [c * .90, c * 1.08], vert, "dry", grain=.16, da=.008, wrap=wr)
                lay(p, r, *R_, int(9 * ln_), (.15 / ln_, .55 / ln_), (.018, .040), [dark, K.srgb(dark) * 1.1], vert, "line", (0, .2), da=.010, wrap=wr)
                lay(p, r, *R_, int(5 * ln_), (.12 / ln_, .40 / ln_), (.018, .045), [lite], vert, "leaf", (.8, 1), da=.010, wrap=wr)
                if r.random() < .42:                                                    # 节疤：绕眼的弯纹、深心
                    u, v = r.uniform(a + .2, b - .2), (q0 + q1) / 2 + r.normal(0, width * .14)
                    for f, g, cc in ((1.0, 1.0, c * .86), (.68, .75, c * .72), (.36, .5, K.srgb(dark) * .85)):
                        at(p, [(v, u) if vert else (u, v)], min(.10, width * .62) * f, min(.044, width * .30) * g, [cc], pi / 2 if vert else 0, "dab", (.1, .4))
                if joints:
                    ln(p, *((q0, a, q1, a) if vert else (a, q0, a, q1)), .006, seam)
                    for e in (.03, -.03):                                                  # 板头两颗钉
                        for f in (.25, .75):
                            u, v = (a + e) % 2, q0 + width * f
                            dot(p, *((v, u) if vert else (u, v)), .009, K.srgb(seam) * .8)
        for k in range(nb):
            q = k * width
            for h in (.25, .75, 1.25, 1.75):
                g = lambda o, w_, c_, br="flat": at(p, [(q + o, h) if vert else (h, q + o)], .54, w_, c_, pi / 2 if vert else 0, br, da=.001)
                if batten:                                                              # 天花的细压条：木色条、上亮下影
                    g(0, batten[0], [batten[1]])
                    g(batten[0] * .28, .006, lite, "leaf")
                    g(-batten[0] * .10, .004, K.srgb(batten[1]) * .82, "line")
                    g(-batten[0] * .58, .010, seam)
                else:
                    g(0, .008, seam)
                    g(.008, .005, lite, "leaf")
    return fn


skin("Plank", "#D2AC7C")(boards(["#D6B184", "#CDA675", "#DAB88D", "#D0A97A", "#C99F6E"], "#A97C50", "#EBD3AC", "#8A6644", .125))
skin("PlankOld", "#6B4F3A")(boards(["#6E523D", "#634834", "#785A43", "#5C4331", "#6A4E3A"], "#3E2B20", "#97775A", "#2E2019", .20))
skin("BoardWall", "#A98360")(boards(["#B08A66", "#A67F5C", "#B8936F", "#A17956"], "#7A5538", "#CFAE88", "#553B29", .20, False, True))
skin("CeilWood", "#CDAF86")(boards(["#D3B68E", "#CBAC82", "#D8BD98", "#C7A77C"], "#A78358", "#E8D4B3", "#745840", .50, False, False, (.034, "#9A7550")))


def soft(t, near, dabs, lines=None, brush="dry", W_=(.08, .20), n=110, extra=None):
    """抹出来的面：软晕、宽抹痕、短抹痕、麻点、发丝裂。笔大而软，明度差收得很窄，1 m 重复也看不出格子。"""
    def fn(p, r):
        near_ = lambda x, y: np.clip(1.3 * np.sin(x * TAU + .7) * np.sin(y * TAU * 2 + np.sin(x * TAU) * 1.5) - .15, 0, 1)      # 麻点聚成几摊
        p.strokes(80, (.35, .9), (.20, .50), t, ang=(.2, .7), brush="wash", alpha=.85, brk=(.30, .70))
        p.strokes(n, (.25, .62), W_, t, ang=(.25, .45), brush=brush, grain=.035, jit=.006, brk=(.28, .72))
        p.strokes(n // 3, (.09, .22), (.030, .075), near, ang=(.3, .6), brush="dry", grain=.04, jit=.006, brk=(.20, .80))
        p.strokes(50, (.3, .7), (.12, .30), t, ang=(.2, .7), brush="wash", alpha=.55, brk=(.35, .65))
        p.strokes(260, (.005, .015), (.004, .008), dabs, ang=(0, 2), brush="dab", brk=(0, .25), mask=near_)
        if lines:
            p.strokes(5, (.06, .20), (.0020, .0035), lines, ang=(1.1, .6), brush="line", brk=(0, .25))
        if extra:
            extra(p, r)
    return fn


skin("Doma", "#A88F72")(soft(["#AC9478", "#A68D70", "#AF987C", "#A48B6E"], ["#9F876B", "#B49D81"], ["#8C7860", "#C2B096", "#85705A"], ["#8F785E"], n=100,
                             extra=lambda p, r: p.strokes(40, (.010, .026), (.009, .018), ["#94806A", "#BBA98F", "#978C7E"], ang=(0, 1), brush="dab", brk=(.1, .9))))


def tiles(n, pal, grout, shine, odd=None):
    """小方砖：勾缝先铺，一块块上釉，釉面有深边、斜光、几块花砖，缝里渗一点水渍。"""
    def fn(p, r):
        T.fill(p, 0, 0, 1, 1, [grout], 8, True, (.2, .8), over=1.2)
        lay(p, r, 0, 0, 1, 1, 60, (.1, .3), (.01, .03), shades([grout], (.88, 1.08)), wrap=True)
        s = 1 / n
        for i in range(n):
            for j in range(n):
                c = K.srgb(odd[1][int(r.integers(len(odd[1])))] if odd and r.random() < odd[0] else pal[int(r.integers(len(pal)))]) * r.normal(1, .012)
                x, y = (i + .5) * s, (j + .5) * s
                at(p, [(x, y)], s * .91, s * .90, [c * .93], 0, da=.01, grain=.02)
                at(p, [(x, y)], s * .90, s * .91, [c * .93], pi / 2, da=.01, grain=.02)
                at(p, [(x + s * .015, y + s * .02)], s * .80, s * .78, [c], 0, da=.02, grain=.04)
                if n <= 12:
                    at(p, [(x + r.normal(0, s * .06), y - s * .16)], s * .62, s * .22, [c * .975], .1, "dry")
                    at(p, [(x - s * .05, y + s * .10)], s * .55, s * .20, [c * 1.03], .15, "dry")
                if r.random() < (.75 if n <= 12 else .4):
                    at(p, [(x - s * .17, y + s * .22)], s * .34, s * .07, shine, .65, "leaf")
        p.strokes(18, (.03, .09), (.003, .006), shades([grout], (.72, .8)), ang=(0, .02), brush="line", xy=np.stack([r.uniform(0, 1, 18), r.integers(0, n, 18) / n], 1))
    return fn


skin("Tile", "#E9EBE2")(tiles(10, ["#EDEFE7", "#E6EAE1", "#F1F1EA", "#E2E8E2"], "#B4B5A9", "#FFFFFF", (.07, ["#9FC0C2", "#C9DDD6", "#B9D2D0"])))
skin("Concrete", "#B4B1A8")(soft(["#B6B3AA", "#B1AEA5", "#B9B6AE", "#AEACA3"], ["#ABA9A0", "#BFBCB4"], ["#9A9890", "#C7C5BD"], ["#9A988F"]))
skin("Plaster", "#EFE9DC")(soft(["#F0EADE", "#EDE7DA", "#F2EDE2", "#EBE5D7"], ["#E8E1D2", "#F5F1E7"], ["#D9D0BD", "#D3C9B5"], ["#DAD1BE"]))
skin("Juraku", "#C8AE86")(soft(["#CAB089", "#C6AB83", "#CDB48E", "#C4A981"], ["#C0A67E", "#D1B993"], ["#A98C64", "#DECAA6", "#B0946C"], None, n=100, extra=lambda p, r: (
    p.strokes(1500, (.003, .008), (.0025, .0050), ["#B99D74", "#D8C19B", "#B2966D", "#D3BB94"], ang=(0, 2), brush="dab", brk=(.1, .9)),                  # 砂粒
    p.strokes(170, (.008, .028), (.0020, .0040), ["#AE9168", "#E0CCA8", "#A2855D"], ang=(0, 1.2), brush="line", brk=(0, 1)))))                          # 掺在土里的稻草屑


@skin("Paper", "#EFE9DD")
def _(p, r):
    T.fill(p, 0, 0, 1, 1, ["#F0EADF", "#ECE5D8"], 8, False, (.2, .8), .006, over=1.2)
    p.strokes(120, (.15, .5), (.03, .09), ["#F2EDE3", "#EBE4D7", "#EFE9DD", "#EEE6D9"], ang=(pi / 2, .04), brush="dry", grain=.03, jit=.006, brk=(.1, .9))
    p.strokes(160, (.03, .10), (.002, .004), ["#E2D9C8", "#F9F6EE"], ang=(pi / 2, .02), brush="line", brk=(.1, .9))
    for i in range(8):
        for j in range(8):
            x, y = (i + .5) / 8, (j + .25 + .5 * (i % 2)) / 8
            ln(p, x, y - .030, x + .002, y + .004, .0035, "#CFC3AA", "line")
            at(p, [(x, y + .020), (x - .014, y - .004), (x + .015, y - .003)], .034, .012, ["#D9CDB6", "#D2C7B2", "#DDD2BD"], pi / 2, "leaf", da=.5)
            at(p, [(x + .002, y + .022)], .018, .004, "#F6F1E6", pi / 2, "leaf")


@skin("PaperGreen", "#9DB08C")
def _(p, r):
    """昭和绿花壁纸：竖条底上一枝枝小花，底子有纸纹和一点晒褪的深浅。"""
    T.fill(p, 0, 0, 1, 1, ["#A3B592", "#9DB08C"], 8, False, (.2, .8), .006, over=1.2)
    p.strokes(110, (.15, .5), (.025, .07), ["#A5B794", "#98AB87", "#A0B38F", "#A9BA99"], ang=(pi / 2, .04), brush="dry", grain=.04, jit=.008, brk=(.1, .9))
    p.strokes(150, (.03, .10), (.002, .004), ["#B7C6A6", "#8BA07A"], ang=(pi / 2, .02), brush="line", brk=(.1, .9))
    for i in range(4):
        for h in (.25, .75):
            at(p, [(i / 4, h)], .54, .020, ["#BCCAA9", "#B7C6A4"], pi / 2, da=0.0)
            at(p, [(i / 4, h)], .52, .004, "#DDE4CC", pi / 2, "line", da=0.0)
            at(p, [(i / 4 + .018, h), (i / 4 - .018, h)], .54, .0045, "#7F9670", pi / 2, da=0.0)
        for j in range(4):
            x, y = (i + .5) / 4 + .004, (j + .25 + .5 * (i % 2)) / 4
            ln(p, x - .020, y - .080, x + .008, y + .02, .006, "#5F7F5A")
            ln(p, x - .006, y - .030, x + .034, y - .018, .004, "#5F7F5A", "line")
            at(p, [(x - .036, y - .045), (x + .026, y - .046), (x + .030, y - .082)], .050, .022, ["#6E8F62", "#7E9C6E"], .9, "leaf", da=.8)
            at(p, [(x - .036, y - .045), (x + .026, y - .046)], .034, .004, "#A9BE94", .9, "line", da=.3)
            petals(p, r, x + .006, y + .030, .080, "#F3EAD2" if (i + j) % 2 else "#EBC6A6", "#D8A24A")
            petals(p, r, x + .040, y - .012, .034, "#EBC6A6" if (i + j) % 2 else "#F3EAD2", "#D8A24A")


skin("CeilWhite", "#F1EEE6")(soft(["#F2EFE8", "#EFECE4", "#F4F1EB", "#EDEAE1"], ["#EAE6DC", "#F7F5EF"], ["#E0DACD"], None, n=90))
skin("TileBlue", "#6F9FB0")(tiles(20, ["#6F9FB0", "#7FACB9", "#6293A6", "#8AB5BF"], "#D3D8CF", "#CFE4E6", (.10, ["#DDE8E2", "#4F7F96"])))


def tex_skin():
    def paint():
        col, brk = (np.ones((2048, 4096, 4), np.float32) for _ in range(2))
        brk[..., :3] = 0.5
        for n, (i, per, base, fn) in SKINS.items():
            x, y, s_ = slot(i)
            for pg, a in zip((col, brk), painted("M7_S_" + n, s_ - 32, per, base, True, 900 + i, lambda p: fn(p, np.random.default_rng(60 + i)))):
                pg[y:y + s_, x:x + s_] = np.pad(a, ((16, 16), (16, 16), (0, 0)), mode="wrap")
        return store(PRE + "Skin", (col, brk.reshape(1024, 2, 2048, 2, 4).mean((1, 3))))              # 破边图减半，省显存
    return K.tex(PRE + "Skin", paint)


# ---------------------------------------------------------------------------- 主材：各自成对的手绘贴图（木、暗木、茅草借 M4 现成的）
def tex_cloth():
    """粗织布：一格 0.8 m。软晕、竖向褶影，经纬线一根根压上去，粗节露在外头。底色近中性，颜色由顶点色乘。"""
    def paint():
        p, r = K.Painter(PRE + "Cloth", 1024, 0.8, "#DCD6CA", seed=72), np.random.default_rng(72)
        t = ["#E2DCD1", "#DCD6CA", "#D4CDC0", "#DFD8CB"]
        p.strokes(70, (.25, .6), (.10, .28), t, ang=(pi / 2, .4), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(150, (.12, .40), (.025, .07), t, ang=(pi / 2, .10), brush="dry", grain=.05, jit=.012, brk=(.1, .9))
        n = 130
        for a in (0, 1):                                                               # 经纬各一遍：一段段浮在上面的线
            for k in range(5):
                q = np.stack([(np.arange(n) + .5) / n * .8, r.uniform(0, .8, n)], 1)
                p.strokes(n, (.03, .11), (.0024, .0040), ["#EFEAE0", "#C6BEB0", "#E8E2D6", "#BDB5A6"], ang=(pi / 2 if a else 0, .006), brush="line" if k % 2 else "leaf", brk=(.05, .95), xy=q if a else q[:, ::-1])
        p.strokes(60, (.012, .035), (.004, .008), ["#F3EEE4", "#B9B1A2"], ang=(0, .05), brush="leaf", brk=(.1, .9))
        p.strokes(8, (.12, .3), (.03, .07), ["#C9C1B1"], ang=(pi / 2, .2), brush="wash", alpha=.5, brk=(.1, .5))
        return p.render()
    return K.tex(PRE + "Cloth", paint)


def tex_glaze():
    """陶瓷与漆面：一格 1 m。大片釉色软晕，几道宽而软的抹亮，细细的开片，零星釉泡。"""
    def paint():
        p = K.Painter(PRE + "Glaze", 1024, 1.0, "#DEDCD5", seed=73)
        t = ["#E4E2DB", "#DEDCD5", "#D7D5CD", "#E0DDD3", "#DADAD6"]
        p.strokes(90, (.3, .8), (.15, .40), t, ang=(.1, .5), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(150, (.14, .42), (.04, .11), t, ang=(.05, .15), brush="dry", grain=.05, jit=.010, brk=(.1, .9))
        p.strokes(70, (.06, .22), (.012, .035), ["#EFEDE7", "#D0CDC4"], ang=(.05, .2), brush="dry", grain=.04, brk=(.05, .95))
        p.strokes(20, (.10, .26), (.005, .011), ["#EFEEE9"], ang=(.05, .10), brush="leaf", brk=(.8, 1))
        p.strokes(46, (.05, .18), (.0016, .0028), ["#BDB9AE", "#C6C2B8"], ang=(.8, .9), brush="line", brk=(0, .25))
        p.strokes(80, (.005, .012), (.004, .009), ["#C2BEB3", "#F4F2EC"], ang=(0, 2), brush="dab", brk=(0, 1))
        return p.render()
    return K.tex(PRE + "Glaze", paint)


def tex_metal():
    """金属：一格 0.8 m。冷暖灰的宽笔、横向拉丝、一道道亮光和擦痕，边角零星锈点。生铁、铜、不锈钢都由顶点色乘出来。"""
    def paint():
        p = K.Painter(PRE + "Metal", 1024, 0.8, "#C2C3C1", seed=71)
        t = ["#C9CBC9", "#BFC1C0", "#CFCFCB", "#B7B9BA", "#C6C3BC"]
        p.strokes(80, (.2, .55), (.08, .22), t, ang=(0, .10), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(240, (.10, .38), (.012, .045), t, ang=(0, .03), brush="dry", grain=.08, jit=.012, brk=(.1, .9))
        p.strokes(200, (.06, .30), (.0022, .0050), ["#DEDFDC", "#A9ACAD", "#D6D7D4", "#9FA2A3"], ang=(0, .02), brush="line", brk=(.05, .95))
        p.strokes(30, (.08, .26), (.006, .014), ["#ECEDE9", "#E4E5E1"], ang=(0, .03), brush="leaf", brk=(.8, 1))
        p.strokes(16, (.03, .10), (.002, .004), ["#8E8F8F"], ang=(.6, .8), brush="line", brk=(0, .2))
        p.strokes(40, (.005, .013), (.004, .009), ["#A08F7E", "#96897C"], ang=(0, 2), brush="dab", brk=(0, .25))
        return p.render()
    return K.tex(PRE + "Metal", paint)


def tex_glass():
    """室内的玻璃：一格 1 m。浅灰青，磨砂的软晕，几道很淡的斜光和水汽。"""
    def paint():
        p = K.Painter(PRE + "Glass", 512, 1.0, "#BCCBCB", seed=75)
        t = ["#C2D0CF", "#B6C6C7", "#C8D4D1", "#BCCBCB"]
        p.strokes(70, (.25, .7), (.12, .35), t, ang=(.9, .3), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(60, (.15, .5), (.02, .07), t, ang=(.9, .08), brush="dry", grain=.04, jit=.008, brk=(.1, .9))
        p.strokes(12, (.2, .55), (.012, .035), ["#DCE6E3", "#D5E0DD"], ang=(.9, .04), brush="flat", grain=.03, brk=(.8, 1))
        p.strokes(60, (.02, .08), (.002, .004), ["#D9E3E0", "#A9BABB"], ang=(pi / 2, .1), brush="line", brk=(.1, .9))
        return p.render()
    return K.tex(PRE + "Glass", paint)


def tex_paper():
    """灯罩的和纸：一格 0.5 m，埋着楮纤维。"""
    def paint():
        p = K.Painter(PRE + "Paper", 512, .5, "#EFE9DA", seed=76)
        p.strokes(50, (.12, .4), (.08, .2), ["#F2ECDE", "#EBE4D3", "#EFE9DA"], ang=(.4, .8), brush="wash", alpha=.8, brk=(.2, .8))
        p.strokes(200, (.02, .10), (.0010, .0024), ["#DCD0B4", "#FBF8EE", "#E3D9C2", "#CFC2A4"], ang=(.3, 1.2), brush="line", brk=(.1, .9))
        p.strokes(30, (.01, .03), (.003, .006), ["#E0D5BD", "#FBF8EE"], ang=(0, 2), brush="leaf", brk=(.1, .9))
        return p.render()
    return K.tex(PRE + "Paper", paint)


def tex_weave():
    """竹编、藤编：一格 0.4 m。两经两纬挑压的方格，每条篾片有亮脊和暗缝。"""
    def paint():
        p, r = K.Painter(PRE + "Weave", 1024, 0.4, "#6E5536", seed=74), np.random.default_rng(74)
        n = 20
        s = .4 / n
        t = ["#CDAA72", "#C29C62", "#D8B882", "#B98F56", "#C8A66E"]
        for i in range(n):
            for j in range(n):
                v = (i // 2 + j // 2) % 2
                x, y, a = (i + .5) * s, (j + .5) * s, pi / 2 if v else 0.0
                c = K.srgb(t[int(r.integers(5))])
                at(p, [(x, y)], s * 1.36, s * .84, [c], a, "flat", grain=.12, da=.02)
                o = s * .26
                at(p, [(x - o, y) if v else (x, y + o)], s * 1.1, s * .16, [c * 1.14], a, "leaf", (.7, 1), da=.02)
                at(p, [(x + o, y) if v else (x, y - o)], s * 1.1, s * .14, [c * .74], a, "line", (0, .3), da=.02)
                for e in SIDES:                                                       # 压在下面的两头发暗
                    at(p, [(x, y + e * s * .62) if v else (x + e * s * .62, y)], s * .7, s * .16, [c * .62], a + pi / 2, "leaf", (0, .3), da=.05)
        p.strokes(120, (.02, .06), (.0012, .0022), ["#EBD3A4", "#8A6A42"], ang=(0, .03), brush="line", brk=(.1, .9))
        p.strokes(120, (.02, .06), (.0012, .0022), ["#EBD3A4", "#8A6A42"], ang=(pi / 2, .03), brush="line", brk=(.1, .9))
        return p.render()
    return K.tex(PRE + "Weave", paint)


# ============================================================================ 材质：一共 11 种
SKIN_GLSL = ("{ float sk = floor(wbUV.x / 64.0), bg = step(sk, 4.5), pr = 1.0 + bg, sl = bg > .5 ? sk : 5.0 + floor((sk - 5.0) / 4.0), sj = mod(sk - 5.0, 4.0); "
             "vec2 sz = vec2(.25, .5) * (bg > .5 ? .96875 : .46875), so = vec2(mod(sl, 4.0), floor(sl / 4.0)) * vec2(.25, .5) + (1.0 - bg) * vec2(mod(sj, 2.0), floor(sj / 2.0)) * vec2(.125, .25) + vec2(.00390625, .0078125); "
             "vec2 sf = so + fract(wbUV / pr) * sz, sx = dFdx(wbUV) * sz / pr, sy = dFdy(wbUV) * sz / pr; tx = textureGrad(wbMap, sf, sx, sy); brk = textureGrad(wbBrk, sf, sx, sy).r; base = tx.rgb * wbTint * diffuseColor.rgb; }")


def mat_skin():
    """面材：u 的整 64 倍挑格子，剩下的按米重复。Blender 里用节点照抄网页那条公式。"""
    (c, b), (m, nt) = tex_skin(), K.B.new_mat("MAT_M7_Room_Skin")
    s = nt.node("ShaderNodeSeparateXYZ")
    nt.link(nt.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0], s.inputs[0])
    f = nt.math
    mod, fl, add, mul_ = (lambda a, n: f("FLOORED_MODULO", a, n)), (lambda a: f("FLOOR", a)), (lambda a, q: f("ADD", a, q)), (lambda a, q: f("MULTIPLY", a, q))
    sk = fl(f("DIVIDE", s.outputs[0], 64.0))
    bg = f("LESS_THAN", sk, 4.5)
    sm = f("SUBTRACT", 1.0, bg)
    pr, j = add(bg, 1.0), f("SUBTRACT", sk, 5.0)
    sl, sj = add(mul_(bg, sk), mul_(sm, add(fl(f("DIVIDE", j, 4.0)), 5.0))), mod(j, 4.0)
    sz = add(mul_(bg, .96875), mul_(sm, .46875))
    big, sub = (mod(sl, 4.0), fl(f("DIVIDE", sl, 4.0))), (mod(sj, 2.0), fl(f("DIVIDE", sj, 2.0)))
    uv = nt.node("ShaderNodeCombineXYZ")
    for k, (q, e) in enumerate(((.25, .00390625), (.5, .0078125))):
        o = add(add(mul_(big[k], q), mul_(sm, mul_(sub[k], q / 2))), e)
        nt.link(add(o, mul_(f("FRACT", f("DIVIDE", s.outputs[k], pr)), mul_(sz, q))), uv.inputs[k])
    t = []
    for im in (c, b):
        n = nt.node("ShaderNodeTexImage", image=im, interpolation="Linear", extension="REPEAT")
        nt.link(uv.outputs[0], n.inputs["Vector"])
        t.append(n.outputs["Color"])
    nt.emit(nt.haze(K.paint_light(nt, nt.mix(1.0, t[0], K.attr(nt, "col", "Color"), "MULTIPLY"), K.red(nt, t[1]))))
    m["wb_web"] = json.dumps(dict(tex=PRE + "Skin", span=1, body=SKIN_GLSL))
    return m


# 夜里亮起来时带上各自的颜色：炭火橙红、灶火发蓝、纸灯暖白
LAMP_GLSL = "{ vec3 lc = tx.rgb * wbTint; c *= mix(vec3(1.0), pow(lc / max(max(lc.r, lc.g), max(lc.b, .001)), vec3(.8)), wbNight); }"


class Mats(T.Mats):
    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        wash = tex_paper()
        for k, (c, b), span, web in (("wood", K.tex("TEX_M4_Props_Wood"), (2.0, 1.0), {}), ("dark", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}), ("cloth", tex_cloth(), 0.8, dict(side="double")), ("paint", tex_glaze(), 1.0, {}),
                                     ("metal", tex_metal(), 0.8, {}), ("straw", K.tex("TEX_M4_Cottage_Thatch"), 1.2, dict(side="double")), ("weave", tex_weave(), 0.4, dict(side="double")),
                                     ("glass", tex_glass(), 1.0, {})):
            self.put(k, K.mat_paint("MAT_M7_Room_" + k.capitalize(), c, b, span), K.mean_hex(c), web)
        self.put("lamp", K.mat_paint("MAT_M7_Room_Light", *wash, 0.5), K.mean_hex(wash[0]), dict(glow=1, glowColor="#FFD9A0", side="double", tail=LAMP_GLSL))
        self.put("atlas", K.mat_paint("MAT_M7_Room_Atlas", *tex_atlas(), 1.0), np.ones(3), dict(side="double"))
        self.put("skin", mat_skin(), np.ones(3))
        for a, b in (("trim", "paint"), ("pane", "glass"), ("plant", "atlas"), ("signcloth", "atlas")):      # m5_town 的小件按这些名字取材质
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


T.LIT = ("lamp",)
FLOOR = [True]
_bake = K.bake_occ


def bake_occ(ob, **k):
    """挂墙、吊顶的件底下没有地面。被压条盖住的顶点算出来是全黑，会把整块板拖脏，所以高的一头压缩掉。"""
    _bake(ob, **{**k, "floor": FLOOR[0], "rays": 40})
    q = ob.data.attributes["occ"].data
    v = np.empty(len(q), np.float32)
    q.foreach_get("value", v)
    q.foreach_set("value", np.where(v > .40, .40 + (v - .40) * .30, v))


K.bake_occ = bake_occ


# ============================================================================ 装配
HIN, OAK, KEY, WAL, OLD, DK = "#DDBB8C", "#C49A66", "#96643F", "#7F5A42", "#765842", "#573E2F"      # 桧 栎 榉 胡桃 旧木 熏黑
IRON, STEEL, BRASS, WHITE, CREAM, CLAY = "#4A4746", "#CDD2D2", "#C9A256", "#F3F0E7", "#EBE0C6", "#B9775A"
LEAF = ("#6F9A55", "#86AE62", "#5C8650", "#9CBB6C")


def cuv(cell_, st):
    """格内 0–1 坐标 → 图集坐标，四周缩 2 像素。"""
    x, y, w, h = ATLAS[cell_]
    st = np.clip(np.asarray(st, float), 0, 1)
    return np.stack([(x + 2 + st[..., 0] * (w - 4)) / PAGE, (y + 2 + st[..., 1] * (h - 4)) / PAGE], -1)


def suv(name, xy):
    """面材坐标：米 → 带格号偏移的 uv。"""
    return np.asarray(xy, float) + [SKINS[name][0] * 64 + 32, 0]


def ball(rx, ry=None, rz=None, n=8, m=5, lo=-pi / 2, hi=pi / 2):
    t = np.linspace(lo, hi, m)
    return K.lathe([(max(cos(q), 0.02), sin(q)) for q in t], n).size(rx, ry or rx, rz or rx)


def long_uv(p, d, rng):
    """木纹顺着最长的那条边走。"""
    ax, o, out = int(np.argmax(d)), rng.uniform(0, 7, 2), []
    for f in p.F:
        P = p.V[list(f)]
        n = np.abs(np.cross(P[1] - P[0], P[2] - P[0]))
        a = [q for q in range(3) if q != int(np.argmax(n))]
        a = [ax, a[0] if a[1] == ax else a[1]] if ax in a else a
        out.append(P[:, a] + o)
    p.uv = np.concatenate(out)
    return p


class Asm(T.Asm):
    def __init__(self, name, seed):
        super().__init__(name, seed)
        self.marks = []

    def put(self, p, mat="wood", col="#FFFFFF", j=0.02, **k):
        if mat == "wood" and K.to_lin(col) @ A3(.21, .72, .07) < .125:              # 深色木头换成木筋更密的那张
            mat = "dark"
        if mat == "plant":
            p.uv = np.tile(cuv("blank", (.5, .5)), (sum(map(len, p.F)), 1))
        elif p.uv is None:
            p.box_uv(self.rng)
        return super().put(p, mat, col, j, **k)

    # ---- 盒子
    def B(self, x0, x1, y0, y1, z0, z1, col=OAK, mat="wood", b=.010, j=.035, wear=.75, **k):
        """倒角块，棱边带磨损：方墩 44 面；薄板长条只倒长边，28 面。"""
        lo, hi = A3(min(x0, x1), min(y0, y1), z0), A3(max(x0, x1), max(y0, y1), z1)
        d = hi - lo
        if d.max() < .085:                                                               # 小零件看不出倒角
            return self.b(x0, x1, y0, y1, z0, z1, col, mat, j=j, wear=wear * .5, **k)
        if d.max() < 3.6 * d.min():
            p = T.cbox(self.rng, lo[0], hi[0], lo[1], hi[1], z0, z1, b, .0015, wear)
        else:
            i = int(np.argmax(d))
            u, v = (i + 1) % 3, (i + 2) % 3
            sec, V = PG.rrect(d[u], d[v], b), np.zeros((16, 3))
            for k_, e in enumerate((lo[i], hi[i])):
                V[k_ * 8:k_ * 8 + 8, i], V[k_ * 8:k_ * 8 + 8, u], V[k_ * 8:k_ * 8 + 8, v] = e, sec[:, 0] + (lo[u] + hi[u]) / 2, sec[:, 1] + (lo[v] + hi[v]) / 2
            p = K.Piece(V, [(q, (q + 1) % 8, 8 + (q + 1) % 8, 8 + q) for q in range(8)] + [tuple(range(7, -1, -1)), tuple(range(8, 16))], [0, wear] * 4 + [wear * .3] * 2)
        return self.put(long_uv(p, d, self.rng), mat, col, j, **k)

    def b(self, x0, x1, y0, y1, z0, z1, col=OAK, mat="wood", skip="", j=.03, wear=.15, **k):
        """素盒 12 面。"""
        p = T.box(*sorted((x0, x1)), *sorted((y0, y1)), z0, z1, skip, wear, self.rng)
        return self.put(long_uv(p, (abs(x1 - x0), abs(y1 - y0), z1 - z0), self.rng), mat, col, j, **k)

    def puff(self, x0, x1, y0, y1, z0, z1, col="#D9CDB4", mat="cloth", n=2, corner=.36, R=None, **k):
        """圆鼓鼓的垫子。"""
        p = K.stone(self.rng, abs(x1 - x0), abs(y1 - y0), z1 - z0, n=n, corner=corner, rough=.006, cuts=0, wear=0, skew=.008)
        if R is not None:
            p.turn(*R)
        return self.put(p.move((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, col, .02, smooth=True, **k)

    def rbox(self, x0, x1, y0, y1, z0, z1, r, col, mat="paint", n=3, b=.012, **k):
        """圆角机壳：XZ 面圆角矩形，沿 y 拉伸，前面收一圈小边。"""
        cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2

        def sec(y, d):
            return [(cx + qx * (hx - r) + (r - d) * cos(t), y, cz + qz * (hz - r) + (r - d) * sin(t))
                    for qx, qz, a0 in ((1, -1, -pi / 2), (1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi)) for t in np.linspace(a0, a0 + pi / 2, n + 1)]
        p = PG.loft([sec(y1, 0), sec(y0 + b, 0), sec(y0, b)])
        p.box_uv(self.rng)
        p.wear = np.r_[np.zeros(4 * (n + 1)), np.full(4 * (n + 1), .55), 0, 0]
        return self.put(p, mat, col, .015, **k)

    def slab(self, x0, x1, y0, y1, z0, z1, col=OAK, mat="wood", b=.007, j=.035, **k):
        """贴在柜子上的面板：正面、四道倒角带磨损、四个侧面，18 面。y0 朝外。"""
        q = lambda y, d: [(x0 + d, y, z0 + d), (x1 - d, y, z0 + d), (x1 - d, y, z1 - d), (x0 + d, y, z1 - d)]
        V = q(y1, 0) + q(y0 + b, 0) + q(y0, b)
        p = K.Piece(V, [(8, 9, 10, 11)] + [(m * 4 + i, m * 4 + (i + 1) % 4, m * 4 + 4 + (i + 1) % 4, m * 4 + 4 + i) for m in range(2) for i in range(4)], [0] * 5 + [.75] * 4)
        return self.put(long_uv(p, (x1 - x0, .001, z1 - z0), self.rng), mat, col, j, **{"occ": .5, **k})

    # ---- 图集贴面
    def pic(self, cell_, P, rect=(0, 0, 1, 1), col="#FFFFFF", mat="atlas", **k):
        a, b, c, d = rect
        return self.put(T.quad(*[tuple(q) for q in P], cuv(cell_, [(a, b), (c, b), (c, d), (a, d)])), mat, col, 0, **k)

    def front(self, cell_, x0, x1, z0, z1, y, rect=(0, 0, 1, 1), **k):
        return self.pic(cell_, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], rect, **k)

    def back(self, cell_, x0, x1, z0, z1, y, rect=(0, 0, 1, 1), **k):
        return self.pic(cell_, [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)], rect, **k)

    def top(self, cell_, x0, x1, y0, y1, z, rect=(0, 0, 1, 1), **k):
        return self.pic(cell_, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], rect, **k)

    def disc(self, cell_, c, r, n=16, axis="y", **k):
        t = np.arange(n) * TAU / n + pi / n
        st = np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1)
        V = [(c[0] + r * cos(q), c[1], c[2] + r * sin(q)) if axis == "y" else (c[0] + r * cos(q), c[1] + r * sin(q), c[2]) for q in t]
        return self.put(K.Piece(V, [tuple(range(n))], None, cuv(cell_, st)), "atlas", "#FFFFFF", 0, **k)

    def skin(self, name, P, wh, **k):
        """一块面材：P 四角（左下起逆时针），wh 宽高（米）。"""
        return self.put(T.quad(*P, suv(name, [(0, 0), (wh[0], 0), wh, (0, wh[1])])), "skin", "#FFFFFF", 0, **{"occ": .3, **k})

    def sheet(self, fn, nu, nv, cell_=None, rep=(1, 1), size=(1, 1), mat="cloth", col="#FFFFFF", flip=False, fold=1.0, k=1.0, **kw):
        """曲面布。给 cell_ 就铺图集里的四方连续花纹，横竖各重复 rep 次（nu、nv 要是 rep 的整数倍）。褶子的脊提亮、谷压暗。"""
        p = K.sheet(fn, nu, nv, 1 if cell_ else size[0], 1 if cell_ else size[1], flip)
        G = p.V.reshape(nv + 1, nu + 1, 3)
        E = np.pad(G, ((1, 1), (1, 1), (0, 0)), mode="reflect", reflect_type="odd")
        nn = unit(np.cross(E[1:-1, 2:] - E[1:-1, :-2], E[2:, 1:-1] - E[:-2, 1:-1])) * (-1 if flip else 1)
        lap = (E[1:-1, 2:] + E[1:-1, :-2] + E[2:, 1:-1] + E[:-2, 1:-1]) / 4 - G
        s = -(lap * nn).sum(2) / np.maximum(np.linalg.norm(E[1:-1, 2:] - E[1:-1, :-2], axis=2) / 2, 1e-4)
        k = k * (1 + fold * np.clip(s * 1.6, -.34, .20)).ravel()
        if cell_:
            q = p.uv.reshape(-1, 4, 2) * rep
            p.uv, mat = cuv(cell_, (q - np.floor(q.mean(1, keepdims=True))).reshape(-1, 2)), "atlas"
        return self.put(p, mat, col, 0, **{"smooth": True, "k": k, **kw})

    # ---- 圆的
    def turn(self, prof, x, y, z, col, mat="paint", n=10, rot=None, sq=1.0, rough=0.0, j=.02, **k):
        n0, n = n, min(n, 6 + int(65 * max(q for q, _ in prof)))                         # 细的少分几段
        if n != n0 and np.ndim(k.get("k")) == 1:
            k["k"] = np.repeat(np.asarray(k["k"])[::n0], n)
        p = K.lathe(prof, n, self.rng if rough else None, rough)
        if sq != 1.0:
            p.size(1, sq, 1)
        if rot:
            p.turn(*rot)
        return self.put(p.move(x, y, z), mat, col, j, **{"smooth": True, **k})

    def orb(self, x, y, z, rx, ry=None, rz=None, col="#E58F3A", mat="paint", n=7, m=5, j=.04, **k):
        return self.put(ball(rx, ry, rz, n, m).move(x, y, z), mat, col, j, **{"smooth": True, **k})

    def tube(self, pts, r, col=IRON, mat="metal", n=5, caps=True, **k):
        q = float(np.max(r))
        return self.put(K.tube(np.asarray(pts, float), r, min(n, 4) if q < .010 else n, caps=caps and q >= .012), mat, col, .02, **{"smooth": True, **k})

    def bar(self, p0, p1, w, t=None, col=OAK, mat="wood", **k):
        """细方条 12 面。"""
        T.bar(self, p0, p1, w, t, mat, col, **k)
        return self

    def beam(self, p0, p1, w, t, col=OAK, mat="wood", b=.010, **k):
        if max(w, t) < .036:
            return self.bar(p0, p1, w, t, col, mat, wear=.4, **k)
        T.beam(self, p0, p1, w, t, mat, col, bevel=b, warp=.001, chip=.001, **k)
        return self

    def seat(self, x, y, z, yaw=0.0):
        self.marks.append(("seat", (x, y, z), yaw))


# ============================================================================ 小物件
def cup(a, x, y, z, r=.036, h=.07, col="#E9E4D6", tea="#8FA060"):
    a.turn([(r * .66, 0), (r, h * .4), (r, h), (r * .84, h * .80)], x, y, z, col, n=8)
    a.put(T.disc((x, y, z + h * .81), r * .84, 8, "z"), "paint", tea, 0)


def bowl(a, x, y, z, r=.06, h=.055, col="#B5432F", fill_="#F6F2E6", heap=.02):
    a.turn([(r * .44, 0), (r * .86, h * .55), (r, h), (r * .80, h * .75)], x, y, z, col, n=9)
    a.put(ball(r * .88, r * .88, heap + .004, 7, 3, 0).move(x, y, z + h * .80), "paint", fill_, .02, smooth=True)


def dish(a, x, y, z, r=.09, col="#E9ECE6", sq=1.0):
    a.turn([(r * .5, 0), (r, .017), (r * .6, .010), (.001, .008)], x, y, z, col, n=11, sq=sq)


def bottle(a, x, y, z, r=.032, h=.22, col="#6E8F62", cap="#EDE3CC", n=7):
    a.turn([(r, 0), (r, h * .60), (r * .38, h * .80), (r * .38, h * .94)], x, y, z, col, n=n)
    a.turn([(r * .46, h * .92), (r * .46, h), (.001, h)], x, y, z, cap, n=5)


def teapot(a, x, y, z, s=1.0, col="#8C4A36", mat="paint"):
    a.turn([(.045 * s, 0), (.075 * s, .030 * s), (.072 * s, .065 * s), (.038 * s, .095 * s), (.010 * s, .106 * s), (.013 * s, .120 * s)], x, y, z, col, mat, n=9)
    a.tube([(x - .065 * s, y, z + .040 * s), (x - .105 * s, y, z + .060 * s), (x - .120 * s, y, z + .092 * s)], [.018 * s, .012 * s, .009 * s], col, mat)
    a.tube([(x, y - .070 * s, z + .055 * s), (x, y - .135 * s, z + .072 * s)], .011 * s, col, mat)


def kettle(a, x, y, z, s=1.0, col="#C9CCC8", mat="metal", handle=DK):
    a.turn([(.085 * s, 0), (.115 * s, .030 * s), (.112 * s, .085 * s), (.070 * s, .135 * s), (.038 * s, .148 * s), (.012 * s, .156 * s), (.014 * s, .174 * s)], x, y, z, col, mat, n=11)
    a.tube([(x + .10 * s, y, z + .070 * s), (x + .155 * s, y, z + .110 * s), (x + .178 * s, y, z + .145 * s)], [.022 * s, .014 * s, .011 * s], col, mat)
    t = np.linspace(0, pi, 6)
    a.tube(np.stack([x + .095 * s * np.cos(t), 0 * t + y, z + (.115 + .13 * np.sin(t)) * s], 1), .007 * s, handle, mat, 4, False)


def frame(a, x0, x1, z0, z1, y, w=.03, t=.02, col=DK, mat="wood", mid=()):
    """竖直的木框：两竖两横。mid 再加几根竖梃的 x。"""
    put = (lambda p, q: a.beam(p, q, w, t, col, mat, .004, up=(0, -1, 0))) if w >= .036 else (lambda p, q: a.bar(p, q, w, t, col, mat, up=(0, -1, 0), wear=.4))
    for x in (x0 + w / 2, x1 - w / 2, *mid):
        put((x, y, z0), (x, y, z1))
    for z in (z0 + w / 2, z1 - w / 2):
        put((x0 + w, y, z), (x1 - w, y, z))


def framed(a, cell_, x0, x1, z0, z1, w=.03, col=DK, inset=.0, rect=(0, 0, 1, 1), matc=WHITE):
    """挂墙的画：背板、框、可选一圈白卡纸。y=0 是墙。"""
    a.b(x0 + .004, x1 - .004, -.012, 0, z0 + .004, z1 - .004, matc, "paint", "k", 0)
    e = w * .8 + inset
    a.front(cell_, x0 + e, x1 - e, z0 + e, z1 - e, -.0135, rect)
    frame(a, x0, x1, z0, z1, -.012, w, .024, col)


def paper(a, x0, x1, z0, z1, y, both=True, m=.45, off=.002):
    """一面和纸，纤维按大约 0.45 m 一格铺开。"""
    nx, nz = max(1, round((x1 - x0) / m)), max(1, round((z1 - z0) / m))
    a.sheet(lambda s, t: np.stack([x0 + s * (x1 - x0), 0 * s + y, z0 + t * (z1 - z0)], 1), nx, nz, "washi", (nx, nz), occ=.35, smooth=False)
    if both:
        a.sheet(lambda s, t: np.stack([x1 - s * (x1 - x0), 0 * s + y + off, z0 + t * (z1 - z0)], 1), nx, nz, "washi", (nx, nz), occ=.35, smooth=False)


def grid(a, x0, x1, z0, z1, y, nx, nz, col=HIN, t=.012, both=False):
    """棂条。both 时背面也有。"""
    for s in ((-1, 1) if both else (-1,)):
        for i in range(1, nx):
            x = x0 + (x1 - x0) * i / nx
            a.bar((x, y + s * .006, z0), (x, y + s * .006, z1), t, t, col, up=(0, -1, 0), caps=False)
        for i in range(1, nz):
            z = z0 + (z1 - z0) * i / nz
            a.bar((x0, y + s * .007, z), (x1, y + s * .007, z), t, t, col, up=(0, -1, 0), caps=False)


def drawer(a, x0, x1, z0, z1, y, col=KEY, pull="ring", g=.005, d=.016, mat="wood", pc=IRON, **k):
    """一只抽屉面或柜门：凸出 d，四周留缝。pull：ring 铁环 / knob 圆钮 / bar 横把 / left right 竖把 / None。"""
    a.slab(x0 + g, x1 - g, y - d, y + .004, z0 + g, z1 - g, col, mat, **k)
    x, z, f = (x0 + x1) / 2, (z0 + z1) / 2, y - d
    if pull == "ring":
        a.b(x - .035, x + .035, f - .004, f, z - .004, z + .022, pc, "metal", "k")
        t = np.linspace(pi, TAU, 5)
        a.tube(np.stack([x + .030 * np.cos(t), 0 * t + f - .010, z + .010 + .026 * np.sin(t)], 1), .005, pc, "metal", 3, False)
    elif pull == "knob":
        a.put(ball(.013, .013, .013, 6, 3).move(x, f - .010, z), "metal", pc, 0, smooth=True)
    elif pull == "bar":
        q = min(.07, (x1 - x0) * .25)
        a.b(x - q, x + q, f - .022, f - .010, z1 - g - .040, z1 - g - .028, pc, "metal")
    elif pull in ("left", "right"):
        xx = x0 + g + .035 if pull == "left" else x1 - g - .035
        a.b(xx - .006, xx + .006, f - .022, f - .010, z - .06, z + .06, pc, "metal")


def books(a, x0, x1, z0, h, y, d=.17, cell_="books1", s0=0.0, back=False):
    """一排书：前脸是书脊图（裁到大多数书的高度），上面是书口，两头是封面色。"""
    e, q = .90, 1 if back else -1
    s1, z1 = min(1.0, s0 + (x1 - x0) / (h * ATLAS[cell_][2] / ATLAS[cell_][3])), z0 + h * e
    (a.back if back else a.front)(cell_, x0, x1, z0, z1, y, (s0, 0, s1, e), occ=.5)
    y1 = y - q * d
    lo, hi = sorted((y - q * .001, y1))
    a.b(x0, x1, lo, hi, z0, z1 - .004, "#D3C6A8", "paint", "bfklr", 0)
    a.b(x0, x1, lo, hi, z0, z1 - .004, a.rng.choice(["#8A4A3A", "#4B5A66", "#6E6048", "#7C6A50"]), "cloth", "btfk", 0)


def pot(a, x, y, z, r=.10, h=.17, col=CLAY, tall=.25, n=20, leaf=LEAF, flower=None, size=.11):
    a.turn([(r * .72, 0), (r * .98, h * .84), (r * 1.10, h * .84), (r * 1.08, h), (r * .88, h), (r * .82, h * .84), (.001, h * .84)], x, y, z, col, n=9, rough=.01)
    T.bush(a, (x, y, z + h + tall * .34), (r * 1.25, r * 1.25, tall * .55), n, leaf, size, .008, flower)


def blades(a, x, y, z, n, L, w, cols=LEAF, spread=.7, base=.02, seg=3, droop=.7, sway=.012):
    """一丛长叶（兰、剑叶、龟背竹）：每片弯着往外倒，中间宽、中脉凹下去。"""
    r = a.rng
    for i in range(n):
        t, l_ = i * 2.39996 + r.uniform(-.3, .3), L * r.uniform(.65, 1.05)
        lean = spread * r.uniform(.35, 1.0)
        q = np.linspace(0, 1, seg + 1)
        rad, zz = base + l_ * lean * q ** 1.15, l_ * (math.sqrt(max(1 - (lean * .8) ** 2, .1)) * q - droop * lean * q ** 2 * .6)
        ww = w * np.sin(pi * np.clip(q * .80 + .16, 0, 1)) ** .8
        ww[-1] = .003
        c, s = cos(t), sin(t)
        P = np.stack([np.stack([x + rad * c - k * ww * s / 2, y + rad * s + k * ww * c / 2, z + zz + abs(k) * ww * .12], 1) for k in (-1, 0, 1)], 1)
        F = [(u * 3 + k, (u + 1) * 3 + k, (u + 1) * 3 + k + 1, u * 3 + k + 1) for u in range(seg) for k in range(2)]
        a.put(K.Piece(P.reshape(-1, 3), F), "plant", cols[i % len(cols)], .06, sway=np.repeat(q * sway, 3), smooth=True, k=np.tile([1.06, .84, .98], len(P)), nrm=np.tile(unit(A3(c * .45, s * .45, 1)), (len(P) * 3, 1)))


def flowers(a, x, y, z, n, rad, tall, cols, size=.045, stem="#6F8F55", lean=.45):
    """一把花：茎和朝外仰的小花盘，花心深一点。"""
    r = a.rng
    for i in range(n):
        t, q = i * 2.39996, math.sqrt((i + .5) / n)
        o = A3(cos(t) * q * rad, sin(t) * q * rad, tall * (1 - .30 * q * q) * r.uniform(.88, 1.05))
        nn = unit(A3(o[0] * lean / rad, o[1] * lean / rad, 1.0))
        u = unit(np.cross(nn, A3(.3, 1, .1)))
        v, s, k = np.cross(nn, u), size * r.uniform(.8, 1.2), 6
        P = [A3(x, y, z) + o + s * (1 if m % 2 else .86) * (u * cos(m * TAU / k) + v * sin(m * TAU / k)) for m in range(k)] + [A3(x, y, z) + o - nn * s * .32]
        a.put(K.Piece(P, [(m, (m + 1) % k, k) for m in range(k)]), "plant", cols[i % len(cols)], .05, sway=.006, k=np.r_[np.full(k, 1.0), .66], nrm=np.tile(unit(nn + A3(0, 0, .5)), (k + 1, 1)))
        if i % 2 == 0:
            a.put(K.Piece([(x + o[0] * .2 - .004, y + o[1] * .2, z), (x + o[0] * .2 + .004, y + o[1] * .2, z), tuple(A3(x, y, z) + o)], [(0, 1, 2)]), "plant", stem, .05)


def chair(a, x, y, yaw=0.0, col=OAK, seat="#D9CDB4", h=.43, back=.78, w=.42, slat=True):
    """餐椅：四腿、软坐垫、弯背板。−Y 是坐的人脸朝的方向。"""
    with a.at((x, y, 0), yaw):
        q = w / 2 - .025
        for sx in SIDES:
            a.bar((sx * q, -q, 0), (sx * q * .94, -q * .94, h - .02), .030, .030, col)
            a.bar((sx * q * 1.05, q + .02, 0), (sx * q * .94, q * .94, h), .030, .030, col)
            a.bar((sx * q * .94, q * .94, h - .01), (sx * q, q + .06, back), .028, .028, col)
        a.B(-w / 2, w / 2, -w / 2, w / 2 - .01, h - .045, h - .012, col, b=.008)
        a.puff(-w / 2 + .012, w / 2 - .012, -w / 2 + .012, w / 2 - .02, h - .014, h + .026, seat, n=1, corner=.30)
        t = np.linspace(-1, 1, 4)
        for zz, hh in ((back - .05, .085),) + (((h + .17, .04),) if slat else ()):
            a.put(PG.loft([[(tt * (q + .012), q + .055 + .028 * (1 - tt * tt) - (back - zz) * .10 + e * .010, zz + f * hh / 2) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for tt in t]), "wood", col, .03)
    a.seat(x, y, h + .02, yaw)


def stool(a, x, y, h=.68, col=OAK, seat="#B5523C", r=.16, metal=False, n=12):
    if metal:
        a.turn([(.17, 0), (.17, .012), (.030, .030), (.026, h - .05)], x, y, 0, STEEL, "metal", n)
        a.tube([(x + .135 * cos(q), y + .135 * sin(q), h * .36) for q in np.linspace(0, TAU, 9)], .010, STEEL, n=3, caps=False)
        a.bar((x - .13, y, h * .36), (x + .13, y, h * .36), .012, .012, STEEL, "metal", caps=False)
    else:
        for i in range(4):
            t = pi / 4 + i * pi / 2
            a.bar((x + r * .98 * cos(t), y + r * .98 * sin(t), 0), (x + r * .62 * cos(t), y + r * .62 * sin(t), h - .03), .026, .026, col)
        for s in SIDES:
            a.bar((x - r * .6, y + s * r * .6, h * .34), (x + r * .6, y + s * r * .6, h * .34), .018, .018, col)
    a.turn([(r * .86, h - .05), (r, h - .035), (r, h - .008), (r * .82, h + .004), (.001, h + .008)], x, y, 0, seat, "cloth" if metal else "wood", n)
    a.seat(x, y, h)


ITEMS = {}


def item(group, **kw):
    def deco(fn):
        ITEMS[fn.__name__] = (fn, group, dict(dict(solid=1, wall=0, hang=0, ceil=0), **kw))
        return fn
    return deco


# ============================================================================ B 隔断与开口
@item("B")
def Shoji(a):
    """障子一扇 0.9×1.8：下有腰板，左下角一块新补的纸。"""
    frame(a, -.45, .45, 0, 1.8, 0, .042, .030, HIN)
    a.B(-.41, .41, -.008, .008, .042, .36, "#CFA873", b=.004)
    for z in (.10, .20, .30):
        a.bar((-.41, -.010, z), (.41, -.010, z), .012, .008, HIN, up=(0, -1, 0), caps=False)
    a.beam((-.41, 0, .375), (.41, 0, .375), .034, .026, HIN, b=.004, up=(0, -1, 0))
    paper(a, -.41, .41, .39, 1.76, .006)
    grid(a, -.41, .41, .39, 1.76, 0, 4, 7, HIN, both=False)
    P = [(-.33, .47), (-.27, .455), (-.23, .51), (-.26, .565), (-.32, .56), (-.355, .515)]
    a.put(K.Piece([(x, .0045, z) for x, z in P], [tuple(range(6))]).box_uv(), "paint", "#FBF8EF", 0, occ=.2)
    a.turn([(.026, 0), (.026, .006), (.018, .004), (.001, .002)], .428, -.015, .92, DK, "wood", 10, rot=(pi / 2, 0, 0))


def _fusuma(a, u0, painted=True):
    a.B(-.435, .435, -.012, .012, .02, 1.78, "#EFE6D0", "paint", .004, wear=.1)
    if painted:
        a.front("fusuma", -.43, .43, .025, 1.775, -.0135, (u0, 0, u0 + .5, 1), occ=.4)
        a.back("washi", -.43, .43, .025, 1.775, .0135, occ=.4)
    else:
        for s in SIDES:
            y = s * .0135
            a.sheet(lambda q, t: np.stack([-s * (q - .5) * .86, 0 * q + y, .025 + 1.75 * t], 1), 2, 4, "washi", (2, 4), occ=.4, smooth=False)
        for k, (z, c) in enumerate(((.30, "#CBD0BE"), (.44, "#DAD9C6"), (.55, "#E6E0CC"))):          # 腰上几道云母色的横霞
            x = np.linspace(-.43, .43, 9)
            up, lo = z + .035 * np.sin(x * 7 + k * 2), z - .055 + .02 * np.sin(x * 9 + k)
            V = [(q, -.0150 - k * .0004, w) for q, w in zip(x, lo)] + [(q, -.0150 - k * .0004, w) for q, w in zip(x, up)]
            a.put(K.Piece(V, [(i, i + 1, 10 + i, 9 + i) for i in range(8)]).box_uv(), "cloth", c, 0, occ=.4)
    frame(a, -.45, .45, 0, 1.8, 0, .026, .032, "#3E2C24")
    for s in SIDES:
        a.turn([(.034, 0), (.034, .005), (.025, .005), (.022, -.004), (.001, -.004)], .36 * (1 if u0 == 0 else -1), s * .0135, .86, "#4A3428", "metal", 12, rot=(-s * pi / 2 if s > 0 else pi / 2, 0, 0))


@item("B")
def Fusuma(a):
    _fusuma(a, 0)


@item("B")
def FusumaR(a):
    """和 Fusuma 接得上的右半幅。"""
    _fusuma(a, .5)


@item("B")
def FusumaPlain(a):
    _fusuma(a, 0, False)


def _jamb(a, w, h, col, d=.12, t=.055):
    for s in SIDES:
        a.beam((s * (w / 2 + t / 2), 0, 0), (s * (w / 2 + t / 2), 0, h), t, d, col, b=.008, up=(0, -1, 0))
    a.beam((-w / 2 - t, 0, h + t / 2), (w / 2 + t, 0, h + t / 2), t, d, col, b=.008, up=(0, -1, 0))


@item("B")
def DoorWood(a):
    _jamb(a, .80, 2.02, "#A87B50")
    a.B(-.395, .395, -.018, .018, .008, 2.015, "#BE9058", b=.005)
    for yaw in (0, pi):
        with a.at((0, 0, 0), yaw):
            for z0, z1 in ((.12, .86), (1.02, 1.90)):
                for x0, x1 in ((-.29, -.01), (.01, .29)):
                    a.slab(x0, x1, -.025, -.017, z0, z1, "#C89C66", b=.006)
    for y in SIDES:
        a.turn([(.026, 0), (.026, .006), (.010, .010), (.010, .030), (.027, .040), (.029, .055), (.018, .066), (.001, .068)], .335, y * .018, .95, BRASS, "metal", 9, rot=(-y * pi / 2, 0, 0))
    a.b(-.40, .40, -.05, .05, 0, .008, "#8E6844")


@item("B")
def DoorFront(a):
    """玄关门的里面：铁门、长玻璃条、猫眼、门链、信箱口。"""
    _jamb(a, .86, 2.06, "#8A7F72", .14)
    a.B(-.425, .425, -.022, .022, .02, 2.05, "#5F7A74", "paint", .006)
    a.b(-.43, .43, -.07, .07, 0, .02, "#A9A79E", "metal")
    for z0, z1 in ((.62, .98), (1.10, 1.90)):
        a.B(-.33, .10, -.030, -.020, z0, z1, "#6C8A83", "paint", .006)
    a.B(-.30, .06, -.040, -.028, .74, .84, STEEL, "metal", .004)                          # 信箱翻盖
    a.b(.20, .30, -.026, -.020, .50, 1.88, "#BFD6D6", "glass", "k")
    frame(a, .185, .315, .485, 1.895, -.026, .016, .012, "#4F6660", "paint")
    a.turn([(.016, 0), (.016, .008), (.008, .010), (.001, .008)], -.115, -.030, 1.52, BRASS, "metal", 8, rot=(pi / 2, 0, 0))
    a.B(.345, .405, -.032, -.020, .90, 1.16, STEEL, "metal", .004)
    a.tube([(.375, -.030, 1.00), (.375, -.075, 1.00), (.27, -.080, 1.00)], .010, STEEL)
    a.turn([(.017, 0), (.017, .014), (.001, .016)], .375, -.032, 1.11, STEEL, "metal", 8, rot=(pi / 2, 0, 0))
    a.tube([(.40, -.030, 1.30), (.36, -.055, 1.24), (.30, -.050, 1.25), (.24, -.034, 1.32)], .005, BRASS)
    a.b(.20, .27, -.032, -.022, 1.31, 1.335, BRASS, "metal")
    a.B(-.38, -.20, -.034, -.022, 1.92, 1.99, "#4A4746", "metal", .004)                    # 闭门器
    a.bar((-.29, -.045, 1.955), (.10, -.075, 2.04), .018, .010, STEEL, "metal")


@item("B")
def LatticeDoor(a):
    frame(a, -.45, .45, 0, 2.0, 0, .050, .032, "#8A5C3C")
    a.B(-.40, .40, -.007, .007, .05, .32, "#9A6A46", b=.004)
    a.beam((-.40, 0, .335), (.40, 0, .335), .032, .028, "#8A5C3C", b=.004, up=(0, -1, 0))
    a.beam((-.40, 0, 1.40), (.40, 0, 1.40), .030, .028, "#8A5C3C", b=.004, up=(0, -1, 0))
    for z0, z1 in ((.35, 1.385), (1.415, 1.95)):
        a.b(-.40, .40, .002, .006, z0, z1, "#D3DFD8", "glass", "tblr")
    for i in range(1, 12):
        x = -.40 + .80 * i / 12
        a.bar((x, -.004, .35), (x, -.004, 1.95), .018, .022, "#9A6A46", up=(0, -1, 0), caps=False)
    a.B(.40, .428, -.022, -.014, .86, 1.02, "#4A3428", "metal", .003)


def _drape(a, x0, x1, z0, z1, cell_, rep, col, y=-.055, nu=18, nv=4, waist=None, amp=.028, pleats=5, side=1):
    """一幅窗帘：竖褶，可在 waist 高度往边上一束。"""
    f = a.rng.uniform(0, 6)

    def fn(s, t):
        g = 0.0 if waist is None else np.exp(-((z0 + t * (z1 - z0) - waist) / .20) ** 2) * .62 + np.where(z0 + t * (z1 - z0) < waist, .30, 0.0)
        g = np.clip(g, 0, .68)
        edge = x0 if side > 0 else x1
        x = x0 + s * (x1 - x0)
        x = x + (edge - x) * g
        return np.stack([x, y + amp * np.sin(s * pleats * TAU + f) * (1 - .35 * t) - .01 * np.sin(s * 9 + t * 4), z0 + t * (z1 - z0) + .010 * np.sin(s * pleats * TAU + f + 1) * (1 - t)], 1)
    a.sheet(fn, nu, nv, cell_, rep, (abs(x1 - x0) * 1.3, z1 - z0), "cloth", col, sway=.018 * np.repeat(1 - np.linspace(0, 1, nv + 1), nu + 1), fold=1.2)


def _rod(a, w, z=0.0, y=-.055, col="#8A6242", mat="wood"):
    a.tube([(-w / 2, y, z), (w / 2, y, z)], .012, col, mat, 6)
    for s in SIDES:
        a.orb(s * (w / 2 + .012), y, z, .020, col=col, mat=mat)
        a.b(s * (w / 2 - .10) - .008, s * (w / 2 - .10) + .008, y, 0, z - .010, z + .010, col, mat)


@item("B", hang=1, solid=0)
def Curtain(a):
    """窗帘一对 1.6×1.4，用布带束在两边。"""
    _rod(a, 1.6)
    for s in SIDES:
        x0, x1 = (-.80, -.06) if s < 0 else (.06, .80)
        _drape(a, x0, x1, -1.40, -.012, "cl_futon", (3, 6), "#FFFFFF", waist=-.86, side=-s, nu=15, nv=6)
        a.turn([(.105, -.018), (.112, 0), (.105, .018)], s * .690, -.055, -.86, "#EDE3CC", "cloth", 8, sq=.5)
    for i in range(12):
        x = -.76 + i * 1.52 / 11
        a.turn([(.019, -.006), (.019, .006)], x, -.055, 0, BRASS, "metal", 6, rot=(0, pi / 2, 0))


@item("B", hang=1, solid=0)
def CurtainLong(a):
    """落地窗帘 1.9×2.05：外层亚麻，里层白纱。"""
    _rod(a, 1.9, col=IRON, mat="metal")
    _drape(a, -.62, .62, -2.02, -.01, None, 1, "#F4F1E8", y=-.030, nu=20, nv=2, amp=.014, pleats=8)
    for s in SIDES:
        x0, x1 = (-.94, -.42) if s < 0 else (.42, .94)
        _drape(a, x0, x1, -2.03, -.012, None, 1, "#A8B39A", y=-.062, nu=20, nv=4, side=-s, pleats=6)
        a.b(x0, x1, -.075, -.045, -.035, -.004, "#9BA68C", "cloth", "k")


def _window(a, w, h, sill, col="#C9A272"):
    for z in (0, h):
        a.beam((-w / 2, -.05, z + (.03 if z == 0 else -.03)), (w / 2, -.05, z + (.03 if z == 0 else -.03)), .10, .06, col, b=.008)
    for s in SIDES:
        a.beam((s * (w / 2 - .03), -.05, .06), (s * (w / 2 - .03), -.05, h - .06), .06, .10, col, b=.008, up=(0, -1, 0))
    for i, y in enumerate((-.070, -.035)):                                                 # 两扇推拉窗，前后错开
        x0, x1 = (-w / 2 + .06, .02) if i == 0 else (-.02, w / 2 - .06)
        frame(a, x0, x1, .06, h - .06, y, .035, .028, "#B98F5E")
        if h > 1.5:
            a.beam((x0 + .04, y, h * .42), (x1 - .04, y, h * .42), .030, .022, "#B98F5E", b=.004, up=(0, -1, 0))
    a.B(-.018, .018, -.100, -.080, h * .5 - .035, h * .5 + .035, BRASS, "metal", .004)
    a.tube([(0, -.10, h * .5 + .01), (.02, -.115, h * .5 + .035), (.045, -.11, h * .5 + .03)], .006, BRASS)
    if sill:
        a.B(-w / 2 - .05, w / 2 + .05, -.17, 0, -.035, 0, col, b=.008)


@item("B", wall=1, solid=0)
def WindowFrame(a):
    _window(a, 1.6, 1.0, True)


@item("B", wall=1, solid=0)
def WindowTall(a):
    _window(a, 1.8, 2.0, False)


@item("B", hang=1, solid=0)
def Noren(a):
    """暖帘：两幅，中间开衩。"""
    a.tube([(-.78, -.02, -.012), (.78, -.02, -.012)], .015, "#A98A5A", "wood", 7)
    for s in SIDES:
        f = a.rng.uniform(0, 6)
        x0 = -.70 if s < 0 else .008
        a.sheet(lambda q, t: np.stack([x0 + q * .692, -.02 + .020 * np.sin(q * 11 + f) * (1 - t) + 0 * q, -.68 + .655 * t + .008 * np.sin(q * 6 + f) * (1 - t)], 1), 10, 5, "noren", (1, 1),
                sway=.05 * np.repeat(1 - np.linspace(0, 1, 6), 11))
        g = a.V[-1]                                                                          # uv 只取自己那半幅
        n = 50 * 4
        x, y, w, h = ATLAS["noren"]
        u = a.uv[-1]
        u[:, 0] = (x / PAGE) + (u[:, 0] - x / PAGE) * .5 + (0 if s < 0 else .5 * w / PAGE)
        for i in range(4):
            xx = x0 + .06 + i * .19
            a.b(xx, xx + .055, -.038, -.002, -.045, .008, "#38557A", "cloth", "b")


@item("B", solid=0)
def StepBoard(a):
    """玄关台阶框：厚框木、踏板、下面收鞋的暗缝。"""
    a.B(-.80, .80, -.16, -.05, .06, .18, "#8E623F", b=.014)
    a.B(-.80, .80, -.05, .16, .145, .178, "#A87B50", b=.006)
    a.b(-.80, .80, -.05, .16, 0, .145, "#4A3426", skip="t")
    a.b(-.80, .80, -.10, -.05, 0, .06, "#3A291E")
    for x in (-.30, -.17):                                                                 # 一双室内拖鞋
        a.puff(x - .045, x + .045, -.02, .15, .178, .200, "#C9705A", n=1)
        a.puff(x - .050, x + .050, -.03, .06, .190, .235, "#D98C74", n=1)
    a.B(.36, .62, -.03, .12, .178, .186, "#B49A70", "weave", .003)


@item("B", wall=1)
def StairWood(a):
    """靠墙的木楼梯：沿 +X 往上走，2.6 m 走到 2.4 m 高。底下是一格格的箱柜。"""
    n, L, H = 12, 2.48, 2.4
    r_, g = H / n, L / n
    for i in range(n):
        x, z = -L / 2 + i * g, (i + 1) * r_
        a.B(x - .025, x + g + .004, -.88, -.02, z - .035, z, ["#B88C5C", "#AE8254", "#C09664"][i % 3], b=.008)
        a.b(x + .004, x + .020, -.86, -.03, z - r_, z - .035, "#8A6242", skip="tbk")
    for y0, y1 in ((-.90, -.865), (-.035, 0)):                                               # 斜梁
        a.beam((-L / 2 + .10, (y0 + y1) / 2, .128), (L / 2, (y0 + y1) / 2, H - .10), .035, .26, "#94683F", b=.008)
    for i in range(3):                                                                     # 楼梯下的柜门
        x0 = -.62 + i * .64
        z1 = (x0 + L / 2) / L * H - .22
        a.b(x0, x0 + .64, -.855, -.03, 0, z1, "#8A6040", skip="b")
        for k in range(max(1, int(z1 / .52))):
            q = z1 / max(1, int(z1 / .52))
            drawer(a, x0, x0 + .64, k * q, (k + 1) * q, -.855, "#A47648")
    for i in (0, 6, 11):
        x, z = -L / 2 + i * g + .06, (i + 1) * r_
        if z + .8 < 2.5:
            a.beam((x, -.86, z), (x, -.86, z + .74), .04, .04, "#7E5636", b=.006, up=(0, -1, 0))
    a.tube([(-L / 2 + .05, -.86, .95), (-L / 2 + .05 + 1.42, -.86, 2.27)], .026, "#7E5636", "wood", 7)


# ============================================================================ C 甲州古民家
@item("C")
def Irori(a):
    """1.2 m 见方的地炉：黑亮的炉框，灰里埋着炭，梁上吊下来的自在钩挂着铁壶。"""
    for k in range(4):
        with a.at((0, 0, 0), k * pi / 2):
            a.beam((-.60, -.525, .06), (.45, -.525, .06), .15, .12, "#4E382B", b=.014, segs=2)
    a.b(-.45, .45, -.45, .45, 0, .012, "#3A302A", "paint", "b")
    a.sheet(lambda s, t: np.stack([-.45 + .9 * s, -.45 + .9 * t, .068 + .016 * np.sin(s * 9) * np.sin(t * 8) - .020 * np.exp(-((s - .5) ** 2 + (t - .5) ** 2) / .02)], 1), 6, 6, "ember", (1, 1), occ=.35)
    r = a.rng
    for i in range(7):
        t = i * TAU / 7 + r.normal(0, .15)
        q = .10 + .04 * (i % 2)
        p0 = A3(q * cos(t), q * sin(t), .075)
        a.tube([p0, p0 * A3(.35, .35, 1) + A3(0, 0, .050)], [.022, .019], "#3A3230", "paint", 6)
    for i in range(5):
        t = i * TAU / 5
        a.orb(.045 * cos(t), .045 * sin(t), .090, .030, .024, .020, "#F2803C", "lamp", 6, 4)
    a.tube([(.115 * cos(t), .115 * sin(t), .150) for t in np.linspace(0, TAU, 13)], .007, IRON, n=4, caps=False)     # 五德
    for t in (0.4, 2.5, 4.6):
        a.tube([(.115 * cos(t), .115 * sin(t), .150), (.125 * cos(t), .125 * sin(t), .055)], .007, IRON, n=4)
    a.tube([(0, 0, 2.40), (0, 0, 1.16)], [.030, .028], "#8A6A44", "wood", 8)                  # 竹筒
    for z in (2.32, 1.95, 1.58, 1.20):
        a.turn([(.031, -.008), (.034, 0), (.031, .008)], 0, 0, z, "#6E5234", "wood", 8)
    fish = [(-.24, 0), (-.17, .040), (-.06, .058), (.08, .040), (.15, .012), (.23, .060), (.21, 0), (.23, -.055), (.15, -.012), (.06, -.040), (-.08, -.050), (-.19, -.030)]
    with a.at((.02, 0, 1.18), 0, K.rot(0, .16, 0)):                                         # 鱼形横木
        for s in SIDES:
            a.put(K.Piece([(x, s * .016, z) for x, z in (fish if s < 0 else fish[::-1])], [tuple(range(12))]).box_uv(), "wood", "#5E4432", 0)
        a.put(K.Piece([(x, y, z) for y in (-.016, .016) for x, z in fish], [((i + 1) % 12, i, 12 + i, 12 + (i + 1) % 12) for i in range(12)]).box_uv(), "wood", "#6B4E39", 0)
    a.tube([(0, 0, 1.22), (0, 0, .62), (.035, 0, .555), (.015, 0, .515), (-.018, 0, .535)], .008, IRON, n=5)
    kettle(a, 0, 0, .255, 1.12, "#4B4643", handle="#4B4643")
    for x, y, c in ((-.525, -.30, "#7A8E8A"), (.525, .18, "#B08A6A")):
        cup(a, x, y, .12, .036, .062, c)
    for k, x in enumerate((-.50, -.47)):
        a.bar((x, .20, .126), (x + .02, .46, .126), .008, .006, IRON, "metal")


@item("C", wall=1)
def Kamado(a):
    """两眼土灶：抹圆的泥台，灶口黑烟子里有火，上面坐着羽釜和木盖。"""
    W, D, H = 1.5, .74, .60
    sec = lambda z, e: [(x, y, z) for x, y in [(-W / 2 + e, 0), (-W / 2 + e, -D + .16 + e), (-W / 2 + .05 + e, -D + .05 + e), (-W / 2 + .16 + e, -D + e), (0, -D - .02 + e), (W / 2 - .16 - e, -D + e), (W / 2 - .05 - e, -D + .05 + e), (W / 2 - e, -D + .16 + e), (W / 2 - e, 0)]]
    p = PG.loft([sec(0, -.02), sec(.10, 0), sec(.42, .012), sec(H - .04, .02), sec(H, .06)])
    a.put(p.box_uv(a.rng), "paint", "#C9B08A", .01, smooth=False, k=np.repeat([.70, .86, 1.0, 1.02, 1.05], 9))
    a.b(-W / 2 + .02, W / 2 - .02, -.05, 0, H - .01, H + .10, "#B99C74", "paint", "b")
    for i, x in enumerate((-.37, .37)):
        t = np.linspace(0, pi, 9)
        arch = [(x - .15, .08)] + [(x + .15 * cos(pi - q), .22 + .15 * sin(q)) for q in t] + [(x + .15, .08)]
        a.put(K.Piece([(u, -D - .022, z) for u, z in arch], [tuple(range(len(arch)))]).box_uv(), "paint", "#2A2320", 0, occ=.3)
        m = len(arch)
        out = [(x + (u - x) * 1.22, z + (.03 if z > .1 else 0)) for u, z in arch]
        a.put(K.Piece([(u, -D - .034, z) for u, z in arch] + [(u, -D - .026, z) for u, z in out], [(k, m + k, m + k + 1, k + 1) for k in range(m - 1)]).box_uv(), "paint", "#A58A66", 0)
        for k, (dx, h, c) in enumerate(((-.05, .14, "#E8683A"), (.045, .12, "#F0924A"), (0, .09, "#FBD07A"))):       # 火苗
            a.put(K.Piece([(x + dx - .045 + .01 * k, -D - .028 - k * .002, .09), (x + dx + .045 - .01 * k, -D - .028 - k * .002, .09), (x + dx + .012, -D - .028 - k * .002, .09 + h)], [(0, 1, 2)]).box_uv(), "lamp", c, 0)
        for k in range(3):
            a.tube([(x - .05 + k * .05, -D - .20 - .03 * k, .035), (x - .03 + k * .03, -D + .02, .095)], .020, "#8A6A4A", "wood", 6)
        a.turn([(.20, 0), (.205, .03), (.165, .04)], x, -.37, H - .02, "#5A4E44", "paint", 14)
        # 羽釜：圆腹、一圈宽檐、厚木盖
        a.turn([(.13, 0), (.175, .04), (.255, .055), (.258, .068), (.180, .075), (.170, .18)], x, -.37, H + .01, "#4F4A48", "metal", 14)
        a.turn([(.172, .18), (.172, .225), (.001, .228)], x, -.37, H + .01, "#C49A66", "wood", 14, smooth=False)
        a.B(x - .10, x + .10, -.395, -.345, H + .236, H + .272, "#A87B50", b=.006)
    a.b(-W / 2 - .02, W / 2 + .02, -D - .30, -D - .02, 0, .012, "#8C7A66", "paint", "b", .02)


def _iron_corner(a, x0, x1, z0, z1, y, s=.09):
    """包角：正面一片、侧面一片，折过棱去。"""
    for x, sx in ((x0, 1), (x1, -1)):
        for z, sz in ((z0, 1), (z1, -1)):
            Q = [(0, 0), (s, 0), (s * .72, s * .28), (s * .28, s * .72), (0, s)]
            P = [(x - sx * .002 + sx * u, y, z + sz * v) for u, v in Q]
            a.put(K.Piece(P if sx * sz > 0 else P[::-1], [tuple(range(5))]).box_uv(), "metal", IRON, 0)
            P = [(x - sx * .002, y + u, z + sz * v) for u, v in Q]
            a.put(K.Piece(P[::-1] if sx * sz > 0 else P, [tuple(range(5))]).box_uv(), "metal", IRON, 0)


@item("C", wall=1)
def Tansu(a):
    """叠起来的两截大衣橱：榉木面、黑铁角、铁环。"""
    W, D = 1.12, .45
    for z0, z1 in ((.05, .60), (.615, 1.16)):
        a.B(-W / 2, W / 2, -D + .02, 0, z0, z1, "#7E4F33", b=.008)
        for s in SIDES:                                                                    # 侧面提环
            a.tube([(s * (W / 2 + .004), -D / 2 - .06, z1 - .16), (s * (W / 2 + .028), -D / 2 - .06, z1 - .21), (s * (W / 2 + .028), -D / 2 + .06, z1 - .21), (s * (W / 2 + .004), -D / 2 + .06, z1 - .16)], .006, IRON, n=4)
    a.b(-W / 2 + .02, W / 2 - .02, -D + .05, -.02, 0, .05, "#4E3324")
    y = -D + .02
    drawer(a, -W / 2, W / 2, .05, .325, y, "#96603A")
    drawer(a, -W / 2, W / 2, .325, .60, y, "#8E5936")
    drawer(a, -W / 2, 0.06, .615, .86, y, "#96603A")
    drawer(a, 0.06, W / 2, .615, .86, y, "#9A643E")
    drawer(a, -W / 2, .16, .86, 1.16, y, "#8E5936")
    a.B(.165, W / 2 - .005, y - .016, y + .004, .865, 1.155, "#8A5534", b=.006)               # 小开门，一把铁锁
    a.turn([(.052, 0), (.052, .006), (.018, .010), (.001, .010)], .365, y - .016, 1.01, IRON, "metal", 12, rot=(pi / 2, 0, 0))
    a.b(.345, .385, y - .034, y - .026, .955, 1.00, IRON, "metal")
    for z0, z1 in ((.05, .60), (.615, 1.16)):
        _iron_corner(a, -W / 2, W / 2, z0, z1, y - .0175)
    for x in (-.30, .30):
        for z in (.18, .455):
            a.b(x - .010, x + .010, y - .020, y - .015, z - .12, z + .12, IRON, "metal", "k")
    a.B(-.40, -.16, -.36, -.12, 1.16, 1.30, "#8A6A48", "weave", .012)                         # 顶上搁着旧藤箱、布包
    a.b(-.405, -.155, -.365, -.115, 1.275, 1.31, "#A98A5A", "weave")
    a.puff(.05, .40, -.36, -.08, 1.155, 1.27, "#4F6C8C", n=2)
    a.orb(.22, -.22, 1.285, .045, .035, .030, "#3F5A78", "cloth")


@item("C", wall=1)
def MizuyaTansu(a):
    """水屋箪笥：上面格子拉门露着碗，中间小抽屉，下面木门。"""
    W, D, H = 1.30, .44, 1.74
    y = -D
    for s in SIDES:
        a.B(min(s * W / 2, s * (W / 2 - .03)), max(s * W / 2, s * (W / 2 - .03)), y, 0, 0, H, "#6E4A32", b=.006)
    a.b(-W / 2 + .03, W / 2 - .03, -.02, 0, .04, H - .03, "#5A3D2B", skip="k")
    for z in (.05, .78, .98, 1.38, H - .03):
        a.B(-W / 2 + .03, W / 2 - .03, y + .01, -.01, z - .015, z + .015, "#7E5638", b=.004)
    a.B(-W / 2 - .03, W / 2 + .03, y - .03, 0, H - .015, H + .025, "#6E4A32", b=.010)
    for i in range(2):                                                                     # 下面两扇板门
        x0, x1 = (-W / 2 + .03, .02) if i == 0 else (-.02, W / 2 - .03)
        yy = y + .015 + .020 * (1 - i)
        a.b(x0 + .03, x1 - .03, yy - .004, yy + .006, .10, .74, "#94653F")
        frame(a, x0, x1, .065, .765, yy, .0355, .022, "#7E5638")
        a.beam((x0 + .04, yy, .42), (x1 - .04, yy, .42), .035, .018, "#7E5638", b=.004, up=(0, -1, 0))
    for i in range(4):
        x0 = -W / 2 + .03 + i * (W - .06) / 4
        drawer(a, x0, x0 + (W - .06) / 4, .795, .965, y + .015, "#94653F")
    for x, z, c in ((-.42, .995, "#E9ECE6"), (-.16, .995, "#B5432F"), (.14, .995, "#C9A27A"), (.42, .995, "#8FA58C"),
                    (-.42, 1.395, "#6F8FA8"), (-.20, 1.395, "#E9ECE6"), (.05, 1.395, "#C9A27A"), (.38, 1.395, "#5A4A44")):
        if z < 1.2:
            for k in range(2):
                a.turn([(.028, 0), (.064, .045), (.055, .045), (.03, .012)], x, -.20, z + k * .030, c, "paint", 7)
        else:
            a.turn([(.045, 0), (.080, .10), (.060, .19), (.042, .21), (.050, .235)], x, -.20, z, c, "paint", 7)
    for i in range(2):                                                                     # 上面两扇细格子门
        x0, x1 = (-W / 2 + .03, .02) if i == 0 else (-.02, W / 2 - .03)
        yy = y + .015 + .020 * (1 - i)
        frame(a, x0, x1, .995, H - .045, yy, .034, .020, "#7E5638")
        for k in range(1, 8):
            x = x0 + .03 + (x1 - x0 - .06) * k / 8
            a.bar((x, yy, 1.02), (x, yy, H - .07), .009, .010, "#94653F", up=(0, -1, 0), caps=False)
        for z in (1.20, 1.38, 1.56):
            a.bar((x0 + .03, yy - .004, z), (x1 - .03, yy - .004, z), .009, .008, "#94653F", up=(0, -1, 0), caps=False)


def _tea(a, x, y, z, s=1.0, cups=2, col="#8C4A36", tray=True):
    if tray:
        a.turn([(.15 * s, 0), (.175 * s, .022), (.168 * s, .024), (.150 * s, .008), (.001, .008)], x, y, z, "#6B4430", "wood", 16)
        z += .008
    teapot(a, x + .03 * s, y + .03 * s, z, s * .85, col)
    for i in range(cups):
        t = pi + .6 + i * 1.1
        cup(a, x + .115 * s * cos(t), y + .115 * s * sin(t), z, .030, .052, ["#E9E4D6", "#A9B8A0", "#D9C6A8"][i % 3])


@item("C")
def Zataku(a):
    """矮方桌，桌上一壶茶和一碟煎饼。"""
    a.B(-.55, .55, -.40, .40, .285, .325, "#8E5C3A", b=.014)
    for s in SIDES:
        a.b(-.46, .46, s * .32 - .012, s * .32 + .012, .215, .285, "#7A4E31")
        a.b(s * .47 - .012, s * .47 + .012, -.31, .31, .215, .285, "#7A4E31")
        for t in SIDES:
            a.B(s * .47 - .035, s * .47 + .035, t * .32 - .035, t * .32 + .035, 0, .285, "#6E452B", b=.010)
    _tea(a, .12, .06, .325, 1.0, 2)
    dish(a, -.25, -.08, .325, .095, "#6F8FA8")
    for i in range(5):
        t = i * 1.3
        a.turn([(.036, 0), (.034, .010), (.001, .012)], -.25 + .035 * cos(t), -.08 + .035 * sin(t), .338 + i * .006, "#C98F4E", "paint", 8, rot=(.1 * i, .08, 0))
    a.top("news", -.12, .16, -.34, -.12, .3265)


@item("C", solid=0)
def Zabuton(a):
    """絣布坐垫，中间和四角有扎线。"""
    def pad(sg):
        def fn(s, t):
            u, v = np.sin((s - .5) * pi), np.sin((t - .5) * pi)
            h = np.sqrt(np.maximum((1 - u ** 4) * (1 - v ** 4), 0))
            dip = .55 * np.exp(-(u * u + v * v) / .03)
            return np.stack([.275 * u * (1 - .07 * (1 - v * v)), .275 * v * (1 - .07 * (1 - u * u)), .040 + sg * .040 * h * (1 - dip)], 1)
        return fn
    a.sheet(pad(1), 8, 8, "cl_kasuri", (2, 2), fold=.8)
    a.sheet(pad(-1), 4, 4, "cl_kasuri", (2, 2), flip=True)
    for x, y in ((-.262, -.262), (.262, -.262), (.262, .262), (-.262, .262)):
        for k in (-.5, 0, .5):
            t = math.atan2(y, x) + k
            a.put(K.Piece([(x, y, .046), (x + .042 * cos(t - .1), y + .042 * sin(t - .1), .012), (x + .042 * cos(t + .1), y + .042 * sin(t + .1), .012)], [(0, 1, 2)]), "plant", "#D9A441", 0)
    a.orb(0, 0, .058, .012, col="#D9A441", mat="cloth")
    a.seat(0, 0, .075)


@item("C", wall=1)
def Tokonoma(a):
    """壁龛：黑漆床框、磨圆的床柱、土墙，挂着一幅富士，前面一瓶插花。"""
    W, D, H = 1.80, .60, 2.20
    a.skin("Juraku", [(-W / 2, -.004, .12), (W / 2, -.004, .12), (W / 2, -.004, H), (-W / 2, -.004, H)], (W, H - .12))
    for s in SIDES:
        P = [(s * W / 2, -D + .10, .12), (s * W / 2, -.004, .12), (s * W / 2, -.004, H), (s * W / 2, -D + .10, H)]
        a.skin("Juraku", P if s < 0 else [P[1], P[0], P[3], P[2]], (D - .10, H - .12))
    a.B(-W / 2, W / 2, -D, -D + .10, 0, .125, "#2E2320", b=.008, wear=.4)
    a.B(-W / 2, W / 2, -D + .10, 0, .09, .120, "#A9764A", b=.004)
    r = a.rng
    z = np.linspace(0, H, 9)
    a.tube(np.stack([np.full(9, -W / 2 + .06) + r.normal(0, .004, 9), np.full(9, -D + .07) + r.normal(0, .004, 9), z], 1), .055 + r.normal(0, .003, 9), "#8A5C3C", "wood", 9)    # 床柱
    a.beam((-W / 2, -D + .07, H - .06), (W / 2, -D + .07, H - .06), .10, .12, "#A98055", b=.012)
    a.beam((W / 2 - .04, -D + .07, .12), (W / 2 - .04, -D + .07, H - .12), .08, .08, "#A98055", b=.010, up=(0, -1, 0))
    x0, x1 = -.05, .43                                                                       # 挂轴
    a.sheet(lambda s, t: np.stack([x0 - .05 + s * (x1 - x0 + .10), -.020 - .006 * np.sin(t * 5), .56 + 1.48 * t], 1), 1, 4, "cl_kasuri", (1, 4), fold=0, col="#C9D2C6")
    a.sheet(lambda s, t: np.stack([x0 + s * (x1 - x0), -.024 - .006 * np.sin((.14 + t * .74) * 5), .56 + 1.48 * (.14 + t * .74)], 1), 1, 4, "scroll", (1, 1), fold=0)
    for z_ in (.555, 2.045):
        a.tube([(x0 - .085, -.022, z_), (x1 + .085, -.022, z_)], .014, "#5A3E2C", "wood", 7)
    a.tube([(x0 + .06, -.014, 2.05), (.19, -.006, 2.12), (x1 - .06, -.014, 2.05)], .003, "#8A7A62", "cloth", 3)
    a.B(-.72, -.28, -.42, -.14, .12, .155, "#4A3428", b=.006)                                   # 花台
    a.turn([(.055, 0), (.085, .05), (.095, .12), (.060, .20), (.036, .235), (.046, .26), (.036, .26), (.028, .22)], -.50, -.28, .155, "#5F7F8C", "paint", 14)
    for pts, w in (([(-.50, -.28, .38), (-.46, -.29, .60), (-.36, -.31, .84), (-.22, -.30, 1.00)], .009), ([(-.50, -.28, .38), (-.55, -.30, .58), (-.67, -.33, .70)], .007), ([(-.46, -.29, .60), (-.33, -.34, .68)], .005)):
        a.tube(pts, w, "#6B4A36", "wood", 5)
    c = np.array([(-.36, -.31, .84), (-.22, -.30, 1.00), (-.28, -.31, .93), (-.42, -.30, .72), (-.33, -.34, .68), (-.60, -.31, .64), (-.67, -.33, .70), (-.25, -.29, .96)])
    for i in range(26):                                                                    # 枝上的花
        q = c[i % 8] + r.normal(0, .030, 3)
        d = unit(r.normal(0, 1, 3) + A3(0, -.8, .4))
        u = unit(np.cross(d, A3(.2, .1, 1)))
        v = np.cross(d, u)
        s_ = .024 * r.uniform(.7, 1.2)
        a.put(K.Piece([q + s_ * (u * cos(k * TAU / 5) + v * sin(k * TAU / 5)) for k in range(5)] + [q - d * .006], [(k, (k + 1) % 5, 5) for k in range(5)]), "plant", ["#F3C3CD", "#F9DCE1", "#E9A5B6"][i % 3], 0, k=np.r_[np.ones(5), .7])
    blades(a, -.50, -.28, .40, 5, .30, .030, ("#6F9A55", "#5C8650"), .8)
    a.turn([(.05, 0), (.075, .03), (.07, .055), (.05, .07), (.02, .085), (.001, .09)], -.12, -.34, .12, "#B08A3E", "metal", 10)       # 香炉


@item("C", wall=1)
def Butsudan(a):
    """佛坛：关着门的深木小柜，金色合页，前面香炉、烛台、磬。"""
    W, D = .62, .48
    a.B(-W / 2, W / 2, -D, 0, 0, .46, "#4A3024", b=.010)
    for z0, z1 in ((.05, .24), (.24, .43)):
        drawer(a, -W / 2 + .02, W / 2 - .02, z0, z1, -D, "#5E3E2C", "ring", pc=BRASS)
    a.B(-W / 2 - .03, W / 2 + .03, -D - .03, 0, .46, .49, "#54382A", b=.008)
    a.B(-W / 2 + .02, W / 2 - .02, -D + .10, 0, .49, 1.38, "#462D22", b=.008)
    y = -D + .10
    for s in SIDES:
        x0, x1 = sorted((s * .004, s * (W / 2 - .03)))
        a.B(x0, x1, y - .022, y, .53, 1.33, "#573727", b=.006)
        for z0, z1 in ((.57, .80), (.84, 1.29)):
            a.B(x0 + .03, x1 - .03, y - .030, y - .018, z0, z1, "#6A4431", b=.008)
        for z in (.60, .93, 1.26):
            a.b(*sorted((s * (W / 2 - .032), s * (W / 2 - .085))), y - .034, y - .021, z - .022, z + .022, BRASS, "metal", "k")
        a.b(*sorted((s * .010, s * .034)), y - .036, y - .021, .90, .98, BRASS, "metal", "k")
        a.orb(s * .024, y - .042, .94, .010, col=BRASS, mat="metal", n=6, m=4)
    a.B(-W / 2 - .02, W / 2 + .02, -D + .05, 0, 1.38, 1.42, "#54382A", b=.010)
    a.B(-W / 2 + .03, W / 2 - .03, -D + .09, -.01, 1.42, 1.46, "#462D22", b=.010)
    a.turn([(.03, 0), (.045, .02), (.05, .05), (.044, .05), (.040, .035), (.001, .034)], 0, -.45, .49, "#8FA58C", "paint", 10)          # 香炉
    for k in (-.008, .006):
        a.bar((k, -.45, .52), (k * 2, -.45, .60), .003, .003, "#7A5A44", "wood")
    for s in SIDES:
        a.turn([(.026, 0), (.008, .012), (.007, .06), (.020, .068), (.018, .072)], s * .17, -.45, .49, BRASS, "metal", 8)
        a.turn([(.009, .07), (.009, .135), (.001, .137)], s * .17, -.45, .49, WHITE, "paint", 6)
        a.orb(s * .17, -.45, .642, .006, .006, .014, "#F6C35A", "lamp", 5, 4)
    a.puff(.215, .305, -.40, -.31, .49, .515, "#8A3A44", n=1)
    a.turn([(.022, .02), (.038, .032), (.042, .062), (.037, .062), (.030, .04)], .26, -.355, .49, BRASS, "metal", 9)


@item("C", solid=0)
def Andon(a):
    """行灯：和纸方罩，底下带小抽屉。"""
    a.B(-.15, .15, -.15, .15, 0, .10, "#5E4030", b=.008)
    drawer(a, -.11, .11, .015, .085, -.15, "#7A543C", "knob")
    for x in SIDES:
        for y in SIDES:
            a.beam((x * .125, y * .125, .10), (x * .125, y * .125, .70), .018, .018, "#5E4030", b=.003, up=(0, 1, 0))
    for k in range(4):
        with a.at((0, 0, 0), k * pi / 2):
            a.put(T.quad((-.118, -.120, .13), (.118, -.120, .13), (.118, -.120, .665), (-.118, -.120, .665)).box_uv(a.rng), "lamp", "#FBEFD2", 0)
            for z in (.125, .31, .49, .672):
                a.bar((-.12, -.126, z), (.12, -.126, z), .010, .010, "#6B4A38", up=(0, -1, 0), caps=False)
            a.bar((0, -.126, .13), (0, -.126, .67), .008, .008, "#6B4A38", up=(0, -1, 0), caps=False)
    a.b(-.11, .11, -.11, .11, .672, .676, "#FBEFD2", "lamp")
    for x in SIDES:
        a.bar((x * .125, -.12, .69), (x * .125, .12, .69), .012, .012, "#5E4030")
    a.tube([(-.125, 0, .69), (-.08, 0, .80), (.08, 0, .80), (.125, 0, .69)], .008, "#5E4030", "wood", 5)


@item("C", wall=1)
def SilkRack(a):
    """养蚕的竹架：三层大圆匾，桑叶上爬着白蚕，最上一层结了茧。"""
    W, D, H = 1.36, .80, 1.62
    bam = lambda p, q, r_=.020: a.tube([p, q], [r_, r_ * .94], "#B59A5C", "wood", 6)
    for x in (-W / 2 + .04, W / 2 - .04):
        for y in (-D + .04, -.04):
            bam((x, y, 0), (x, y, H), .023)
            for z in (.62, 1.10):
                a.turn([(.022, -.006), (.028, 0), (.022, .006)], x, y, z, "#9A804A", "wood", 6)
    for i, z in enumerate((.38, .84, 1.30)):
        for y in (-D + .04, -.04):
            bam((-W / 2 - .02, y, z), (W / 2 + .02, y, z), .017)
        for x in (-W / 2 + .04, 0, W / 2 - .04):
            bam((x, -D, z + .026), (x, 0, z + .026), .012)
        for x in (-W / 2 + .04, W / 2 - .04):
            for y in (-D + .04, -.04):
                a.turn([(.035, -.022), (.035, .022)], x, y, z, "#D9BE82", "straw", 5)
        a.turn([(.33, 0), (.375, .056), (.345, .018), (.001, .014)], 0, -D / 2, z + .040, "#D0AC70", "weave", 18)
        a.turn([(.380, .046), (.378, .066)], 0, -D / 2, z + .040, "#B08A50", "weave", 18)
        r = a.rng
        n = 20 if i < 2 else 0
        for k in range(n):                                                                 # 桑叶
            t, q = k * 2.4, .30 * math.sqrt((k + .5) / n)
            c, aa, s = A3(q * cos(t), -D / 2 + q * sin(t), z + .064 + r.uniform(0, .012)), r.uniform(0, 6), .070
            u, v = A3(cos(aa), sin(aa), r.normal(0, .15)), A3(-sin(aa), cos(aa), r.normal(0, .15))
            a.put(K.Piece([c - u * s * .5, c + v * s * .36, c + u * s * .6, c - v * s * .36], [(0, 3, 2, 1)]), "plant", LEAF[k % 4], .05, nrm=np.tile([0, 0, 1.0], (4, 1)))
        for k in range(6 if i < 2 else 11):
            t, q = k * 2.4 + 1, .29 * math.sqrt((k + .5) / (6 if i < 2 else 11))
            c, aa = (q * cos(t), -D / 2 + q * sin(t), z + .078 if i < 2 else z + .070), r.uniform(0, 3)
            if i < 2:
                e = A3(cos(aa), sin(aa), 0) * .026
                a.tube([A3(*c) - e, A3(*c) + (0, 0, .008), A3(*c) + e], [.005, .0075, .005], "#F4F1E6", "paint", 4)
            else:
                a.put(ball(.026, .016, .016, 5, 4).turn(0, 0, aa).move(*c), "paint", "#F8F5EA", .02, smooth=True)


@item("C", hang=1, solid=0)
def StrawSet(a):
    """挂在墙上的蓑衣、草帽、镰刀、草绳。"""
    a.B(-.62, .62, -.035, 0, -.09, 0, "#6B4C36", b=.008)
    for x in (-.40, .02, .30, .52):
        a.tube([(x, -.03, -.05), (x, -.10, -.035)], .010, "#4E3728", "wood", 6)
    r = a.rng
    for lv, (z, w, h) in enumerate(((-.10, .15, .34), (-.24, .22, .36), (-.42, .27, .42))):                 # 蓑衣三层草，越往下越宽
        for k in range(15):
            u = (k + .5) / 15 * 2 - 1
            x, y = -.40 + u * w, -.035 - .075 * math.sqrt(max(0, 1 - u * u)) - (2 - lv) * .012
            L = h * r.uniform(.85, 1.1)
            dx = u * .10 + r.normal(0, .010)
            e = .030 + .004 * lv
            a.put(K.Piece([(x - e, y, z), (x + e, y, z), (x + e * .9 + dx * .5, y - .012, z - L * .55), (x + dx + r.normal(0, .01), y - .004, z - L), (x - e * .9 + dx * .5, y - .012, z - L * .55)], [(4, 3, 2, 1, 0)], None,
                          np.array([(L, 0), (L * .45, 0), (0, .02), (L * .45, .05), (L, .05)])), "straw", ["#D9BC82", "#CBAA6C", "#E2CA94"][k % 3], .05, sway=.004)
    a.turn([(.10, -.016), (.115, 0), (.10, .016)], -.40, -.065, -.105, "#A88850", "straw", 10, sq=.55)
    with a.at((.10, -.075, -.30), 0, K.rot(pi / 2 - .16, 0, 0)):                                # 草帽，帽心朝外
        a.turn([(.225, 0), (.20, .035), (.12, .085), (.05, .125), (.012, .140), (.001, .142)], 0, 0, 0, "#DDBF82", "weave", 18)
        a.turn([(.228, -.006), (.234, .002), (.224, .008)], 0, 0, 0, "#A88850", "weave", 18)
    with a.at((.33, -.055, -.34), 0, K.rot(0, .10, 0)):                                         # 镰刀
        a.tube([(0, 0, .24), (0, 0, -.20)], [.013, .015], "#A67C52", "wood", 7)
        t = np.linspace(-.2, 1.25, 7)
        out, inn = [(-.17 * math.sin(q) * 1.15, 0, .20 + .10 * cos(q) * .9 - .055) for q in t], [(-.13 * math.sin(q) * 1.05, 0, .20 + .055 * cos(q) - .045) for q in t]
        V = [(x, y, z) for y in (-.004, .004) for x, _, z in out + inn[::-1]]
        a.put(K.Piece(V, [tuple(range(14))[::-1], tuple(range(14, 28))]).box_uv(), "metal", "#A9ADAE", 0)
        a.turn([(.018, -.012), (.018, .012)], 0, 0, .20, IRON, "metal", 6)
    for k in range(2):                                                                       # 草绳圈
        t = np.linspace(0, TAU, 12)
        a.tube(np.stack([.52 + (.085 + .010 * (k % 2)) * np.cos(t), 0 * t - .055 - .014 * k, -.17 + (.125 + .008 * k) * np.sin(t)], 1), .010, "#CDB070", "straw", 4, False)


@item("C")
def WaterJar(a):
    """褐釉水缸：流下来的釉、半边木盖、一把竹勺。"""
    a.turn([(.19, 0), (.27, .12), (.315, .32), (.30, .50), (.262, .585), (.285, .615), (.290, .640), (.262, .645), (.245, .60)], 0, 0, 0, "#7A4E34", "paint", 18, k=np.repeat([.72, .86, 1.0, 1.05, 1.1, 1.25, 1.3, 1.2, .8], 18))
    m = 30
    t = np.linspace(0, TAU, m + 1)
    drip = .47 - .13 * np.maximum(0, np.sin(t * 3 + 1)) ** 3 - .08 * np.maximum(0, np.sin(t * 5 + 2)) ** 3
    V = [(f * cos(q), f * sin(q), z) for lv in range(3) for q, d in zip(t, drip) for z in [(d, .53, .588)[lv]] for f in [np.interp(z, [.12, .32, .50, .585], [.27, .315, .30, .262]) + .010]]
    a.put(K.Piece(V, [(u * (m + 1) + i, u * (m + 1) + i + 1, (u + 1) * (m + 1) + i + 1, (u + 1) * (m + 1) + i) for u in range(2) for i in range(m)]).box_uv(), "paint", "#A98C5E", 0, smooth=True)
    a.put(T.disc((0, 0, .585), .245, 18, "z"), "glass", "#8FB6B8", 0, occ=.2)
    q = np.linspace(pi / 2, 3 * pi / 2, 10)
    P = [(.285 * cos(v), .285 * sin(v)) for v in q]
    V = [(x, y, z) for z in (.647, .672) for x, y in P]
    a.put(K.Piece(V, [tuple(range(10))[::-1], tuple(range(10, 20))] + [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)]).box_uv(), "wood", "#B98F5E", 0)
    a.B(-.19, -.15, -.17, .17, .672, .694, "#9A7148", b=.004)
    with a.at((.06, .02, .67), .5, None):
        a.turn([(.040, -.035), (.042, .040), (.037, .040), (.036, -.030), (.001, -.030)], .10, 0, .012, "#C2A766", "wood", 9)
        a.tube([(.10, 0, .030), (-.32, .02, .052)], .007, "#C2A766", "wood", 5)


@item("C")
def Daikoku(a):
    """大黑柱：手斧削过的粗柱，熏得黑亮，腰上系一圈草绳。"""
    a.B(-.19, .19, -.19, .19, 0, .06, "#A59E90", "paint", .02)
    r = a.rng
    zs = np.r_[.06, np.linspace(.35, 2.35, 8), 2.6]
    ring_ = PG.rrect(.24, .24, .028)
    P = np.array([np.column_stack([ring_ * (1 + r.normal(0, .012)) + r.normal(0, .002, (8, 2)), np.full(8, z)]) for z in zs])
    p = PG.loft(P, wear=.9)
    a.put(p, "wood", "#4E3829", .01, smooth=False)
    for i in range(26):                                                                    # 斧痕
        k, z, u = i % 4, r.uniform(.2, 2.5), r.uniform(-.07, .07)
        with a.at((0, 0, 0), k * pi / 2):
            h, w = r.uniform(.05, .10), r.uniform(.018, .034)
            a.put(K.Piece([(u - w, -.1225, z), (u, -.1235, z - h * .5), (u + w, -.1225, z), (u, -.1235, z + h * .5)], [(0, 1, 2, 3)]).box_uv(), "wood", ["#6B4E3A", "#3E2C21"][i % 2], 0)
    for z in (1.705, 1.742):
        t = np.linspace(0, TAU, 17)
        e = np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t))) ** -1 * .128
        e = np.minimum(e, .160)
        a.tube(np.stack([e * np.cos(t), e * np.sin(t), np.full(17, z) + .006 * np.sin(t * 8)], 1), .020, "#D9BE82", "straw", 4, False)
    for x in (-.07, .0, .07):
        z = 1.71
        for k, e in enumerate((.0, .014, -.002)):                                          # 折成三段的白纸条
            a.put(K.Piece([(x + e - .016, -.150 - k * .001, z), (x + e - .016, -.151 - k * .001, z - .06), (x + e + .016, -.151 - k * .001, z - .06), (x + e + .016, -.150 - k * .001, z)], [(0, 1, 2, 3)]).box_uv(), "cloth", "#FBF9F2", 0, sway=.006)
            z -= .055


# ============================================================================ D 昭和
@item("D")
def Kotatsu(a):
    """被炉：花棉被垂到榻榻米上，桌上一篮橘子、一杯茶、半张报纸。"""
    def fn(s, t):
        u, v = (s - .5) * 2, (t - .5) * 2
        m = np.maximum(np.abs(u), np.abs(v))
        e = np.clip((m - .46) / .54, 0, 1)
        ang = np.arctan2(v, u)
        w = np.sin(ang * 9 + 1) * .5 + np.sin(ang * 14) * .5
        g = np.where(m <= .46, m / .46 * .41, .41 + .50 * e ** .80 + .030 * w * e)
        z = np.where(m <= .46, .372, .360 * (1 - e) ** 1.25 + .012 + .020 * w * e * (1 - e) * 4)
        q = np.maximum(m, 1e-6)
        return np.stack([u / q * g, v / q * g * .92, z], 1)
    a.sheet(fn, 15, 15, "cl_flower", (5, 5), fold=1.1)
    a.B(-.40, .40, -.37, .37, .385, .420, "#8A5A3A", b=.012)
    a.b(-.365, .365, -.335, .335, .4195, .4225, "#6F8F6B", "cloth", "b")
    a.turn([(.075, 0), (.120, .050), (.128, .056), (.112, .052), (.07, .014), (.001, .012)], -.10, .04, .4225, "#B98F56", "weave", 14)
    for i in range(7):
        t, q = i * 2.4, (.055 if i < 6 else .0)
        a.orb(-.10 + q * cos(t), .04 + q * sin(t), .462 + (.036 if i > 5 else 0), .033, .033, .028, ["#EE9A3C", "#E88B2E", "#F2A84E"][i % 3], n=6, m=5)
        if i > 3:
            a.orb(-.10 + q * cos(t), .04 + q * sin(t), .492 + (.036 if i > 5 else 0), .006, .006, .004, "#5C7F4A", n=5, m=3)
    cup(a, .22, -.12, .4225, .034, .075, "#6F8FA8")
    a.top("news", .02, .30, .06, .32, .4240)
    a.puff(.20, .235, -.29, -.25, .4225, .437, "#EE9A3C", "paint", 1)
    for k in range(4):
        t = k * pi / 2
        a.seat(.86 * sin(t), -.80 * cos(t), .06, t + pi)


def _legs(a, x, y, h, col, r_=.018, sx=1.15):
    for u in SIDES:
        for v in SIDES:
            a.tube([(u * x, y[0] if v < 0 else y[1], h), (u * x * sx, (y[0] if v < 0 else y[1]) + v * .02, 0)], [r_, r_ * .6], col, "wood", 6)


@item("D", wall=1)
def TvCrt(a):
    """木壳显像管电视，四条斜腿，顶上铺着垫布，立着天线和木雕小熊。"""
    _legs(a, .26, (-.36, -.06), .32, "#6E4A32")
    a.rbox(-.36, .36, -.42, 0, .32, .84, .035, "#9A6A44", "wood", 3, .012)
    a.rbox(-.335, .145, -.440, -.415, .345, .815, .045, "#5B4638", "paint", 3, .010)
    x0, x1, z0, z1 = -.300, .110, .400, .765
    a.sheet(lambda s, t: np.stack([x0 + s * (x1 - x0), -.443 - .022 * (1 - (2 * s - 1) ** 2) * (1 - (2 * t - 1) ** 2), z0 + t * (z1 - z0)], 1), 6, 5, "tvcrt", (1, 1), fold=0, occ=.15)
    frame(a, x0 - .012, x1 + .012, z0 - .012, z1 + .012, -.443, .014, .012, "#D9CDB2", "paint")
    a.B(.165, .335, -.436, -.415, .345, .815, "#C9B48E", "paint", .006)
    for z in (.745, .655):
        a.turn([(.034, 0), (.034, .010), (.024, .026), (.001, .026)], .250, -.436, z, "#4A4038", "paint", 10, rot=(pi / 2, 0, 0))
        a.b(.246, .254, -.468, -.460, z - .022, z + .022, "#EDE3CC", "paint")
    a.b(.180, .320, -.440, -.434, .365, .575, "#7A6652", "cloth", "k")
    for k in range(6):
        a.b(.180, .320, -.444, -.440, .382 + k * .033, .390 + k * .033, "#B39B74", "paint", "k")
    for i, c in enumerate(("#C0533A", "#EDE3CC", "#EDE3CC")):
        a.b(.190 + i * .045, .220 + i * .045, -.442, -.434, .592, .606, c, "paint", "k")
    a.sheet(lambda s, t: np.stack([-.21 + .42 * s, -.47 + .44 * t, .845 - .10 * np.clip((.10 - t) / .10, 0, 1)], 1), 4, 10, None, 1, (.42, .44), "cloth", "#F3EEDF", occ=.3)
    for i in range(8):                                                                     # 垫布的牙边
        x = -.21 + .42 * (i + .5) / 8
        a.put(K.Piece([(x - .026, -.4715, .746), (x + .026, -.4715, .746), (x, -.4715, .716)], [(0, 2, 1)]).box_uv(), "cloth", "#F3EEDF", 0)
    a.turn([(.045, 0), (.040, .022), (.012, .030), (.001, .032)], .10, -.18, .846, "#4A4746", "paint", 10)
    for s in SIDES:
        a.tube([(.10, -.18, .872), (.10 + s * .22, -.15, 1.24)], [.005, .003], STEEL, n=4)
    # 木雕小熊
    x, y, z, c = -.12, -.22, .848, "#6B4A36"
    a.puff(x - .040, x + .040, y - .060, y + .070, z + .035, z + .105, c, "wood", 1, .42)
    for u in SIDES:
        for v in (-.040, .050):
            a.tube([(x + u * .026, y + v, z), (x + u * .024, y + v, z + .055)], [.016, .018], "#5A3E2C", "wood", 5)
        a.orb(x + u * .022, y - .085, z + .142, .010, .006, .011, c, "wood", 5, 4)
    a.orb(x, y - .085, z + .112, .032, .036, .031, c, "wood", 7, 5)
    a.orb(x, y - .118, z + .102, .015, .018, .013, "#A87F58", "wood", 5, 4)
    a.put(ball(.008, .030, .007, 5, 4).move(x, y - .138, z + .094), "paint", "#D98A5A", 0, smooth=True)


@item("D", wall=1)
def PhoneBlack(a):
    """黑电话放在小台上，底下垫着钩针花边，旁边记事本和铅笔。"""
    for x in SIDES:
        for y in (-.33, -.03):
            a.bar((x * .17, y, 0), (x * .17, y, .66), .028, .028, "#7E5638")
    a.B(-.22, .22, -.37, 0, .66, .685, "#8E6240", b=.008)
    drawer(a, -.17, .17, .57, .655, -.33, "#9A6A44", "knob")
    a.b(-.17, .17, -.32, -.03, .24, .26, "#7E5638")
    a.b(-.13, .10, -.28, -.08, .26, .30, "#E3C86A", "paint", j=0)                                # 黄页
    a.b(-.12, .11, -.27, -.07, .30, .325, "#B9C6B0", "paint")
    n = 32                                                                                 # 钩花垫：一圈圈扇贝边
    for k, (r0, r1, c) in enumerate(((.0, .06, "#F6F1E4"), (.06, .11, "#EFE7D4"), (.11, .165, "#F8F4EA"))):
        t = np.arange(n) * TAU / n
        q = lambda b: np.stack([-.02 + b * np.cos(t), -.19 + b * np.sin(t)], 1)
        rim = r1 * (1 + (.055 * np.abs(np.sin(t * 8)) if k == 2 else 0))
        V = [(*u, .687 + k * .0002) for u in q(max(r0, .002))] + [(*u, .6865) for u in np.stack([-.02 + rim * np.cos(t), -.19 + rim * np.sin(t)], 1)]
        a.put(K.Piece(V, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]).box_uv(), "cloth", c, 0)
    x, y, z = -.02, -.18, .688
    sec = lambda h, w, d, dy=0: [(x + u * w, y + dy + v * d, z + h) for u, v in ((-1, -.8), (-.8, -1), (.8, -1), (1, -.8), (1, .8), (.8, 1), (-.8, 1), (-1, .8))]
    a.put(PG.loft([sec(0, .098, .092), sec(.018, .096, .090), sec(.062, .072, .066, .010), (sec(.098, .056, .030, .040))], wear=.6), "paint", "#2F2D2E", 0)
    with a.at((x, y - .036, z + .062), 0, K.rot(.72, 0, 0)):
        a.turn([(.050, 0), (.050, .010), (.047, .012)], 0, 0, 0, "#2F2D2E", "paint", 14)
        a.disc("dial", (0, 0, .013), .047, 14, "z")
    for s in SIDES:
        a.b(x + s * .045 - .008, x + s * .045 + .008, y + .015, y + .060, z + .092, z + .118, "#2F2D2E", "paint")
        a.orb(x + s * .092, y + .038, z + .122, .027, .027, .020, "#2A2829", n=9, m=5)
    t = np.linspace(-1, 1, 7)
    a.tube(np.stack([x + .092 * t, 0 * t + y + .038, z + .138 + .016 * (1 - t * t)], 1), [.013, .014, .013, .013, .013, .014, .013], "#2F2D2E", "paint", 7)
    t = np.linspace(0, 6 * TAU, 30)
    a.tube(np.stack([x - .105 - .05 * np.sin(t / t[-1] * pi), y + .02 - .10 * t / t[-1] + .006 * np.cos(t), z + .012 + .006 * np.sin(t) + .09 * (1 - t / t[-1]) ** 3], 1), .0028, "#2F2D2E", "paint", 3)
    a.top("ledger", .125, .205, -.33, -.23, .690, (0, 0, .5, 1))
    a.tube([(.12, -.20, .692), (.20, -.17, .692)], .0035, "#D9A441", "wood", 5)


def _doll(a, x, y, z, s, c1, c2):
    """木芥子小人偶。"""
    a.turn([(.020 * s, 0), (.022 * s, .02 * s), (.016 * s, .070 * s), (.012 * s, .078 * s)], x, y, z, c1, "wood", 8)
    a.turn([(.0205 * s, .022 * s), (.0195 * s, .042 * s)], x, y, z, c2, "paint", 8)
    a.orb(x, y, z + .096 * s, .021 * s, .021 * s, .022 * s, "#EBCDA2", "wood", 8, 6)
    a.put(ball(.0218 * s, .0218 * s, .023 * s, 8, 4, .25).move(x, y, z + .097 * s), "paint", "#2F2622", 0, smooth=True)


@item("D", wall=1)
def Chadansu(a):
    """茶柜：玻璃拉门里摆着茶具，柜顶一台收音机、两个小木偶。"""
    W, D = .92, .38
    a.b(-W / 2 + .02, W / 2 - .02, -.015, 0, .03, 1.08, "#6E4A32")
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .024))), -D, 0, 0, 1.08, "#8E5C3A", b=.006)
    for z in (.03, .46, .60, .84, 1.06):
        a.B(-W / 2 + .02, W / 2 - .02, -D + (.0 if z in (.03, .46, 1.06) else .03), -.01, z, z + .022, "#96643F", b=.005)
    a.B(-W / 2 - .015, W / 2 + .015, -D - .015, 0, 1.08, 1.105, "#96643F", b=.008)
    for i in range(2):
        drawer(a, -W / 2 + .024 + i * (W - .048) / 2, -W / 2 + .024 + (i + 1) * (W - .048) / 2, .055, .27, -D + .012, "#A97248", "bar", pc=BRASS)
        drawer(a, -W / 2 + .024 + i * (W - .048) / 2, -W / 2 + .024 + (i + 1) * (W - .048) / 2, .27, .455, -D + .012, "#A97248", "bar", pc=BRASS)
        drawer(a, -W / 2 + .024 + i * (W - .048) / 2, -W / 2 + .024 + (i + 1) * (W - .048) / 2, .485, .60, -D + .012, "#A97248", "bar", pc=BRASS)
    for x, c in ((-.30, "#E9ECE6"), (.22, "#C9705A"), (.33, "#8FA58C")):
        cup(a, x, -.16, .624, .036, .075, c)
    teapot(a, .03, -.16, .624, .9, "#7A8E8A")
    for x, c in ((-.31, "#D9A441"), (-.14, "#2F6F5E")):
        a.turn([(.045, 0), (.045, .12), (.048, .122), (.048, .150), (.001, .152)], x, -.17, .864, c, "metal", 8)
        a.pic("tins", [(x - .030, -.217, .885), (x + .030, -.217, .885), (x + .030, -.217, .965), (x - .030, -.217, .965)], (0 if c == "#D9A441" else .334, 0, (0 if c == "#D9A441" else .334) + .166, 1))
    for x in (.16, .32):
        a.turn([(.030, 0), (.062, .055), (.054, .055), (.03, .014)], x, -.17, .864, ["#6F8FA8", "#E9ECE6"][int(x * 100) % 2], "paint", 7)
    for i in range(2):                                                                     # 玻璃拉门：只画框和两道斜光
        x0, x1 = (-W / 2 + .026, .015) if i == 0 else (-.015, W / 2 - .026)
        y = -D + .010 + .016 * (1 - i)
        frame(a, x0, x1, .624, 1.058, y, .026, .013, "#A97248")
        for q in (.10, .19):
            a.put(K.Piece([(x0 + q, y, .66), (x0 + q + (.03 if q < .15 else .012), y, .66), (x0 + q + .18, y, 1.02), (x0 + q + .15, y, 1.02)], [(0, 1, 2, 3)]).box_uv(), "glass", "#E6EFEC", 0, occ=.1)
    # 收音机、偶人、相框
    a.rbox(-.36, .02, -.26, -.08, 1.106, 1.335, .030, "#A4683E", "wood", 3, .012)
    a.b(-.335, -.125, -.268, -.258, 1.135, 1.305, "#D9C79E", "cloth", "k")
    for k in range(5):
        a.b(-.335, -.125, -.272, -.268, 1.150 + k * .032, 1.156 + k * .032, "#8A6242", "wood", "k")
    a.b(-.105, .000, -.268, -.258, 1.235, 1.305, "#F3E6B8", "lamp", "k")
    a.b(-.062, -.058, -.271, -.266, 1.24, 1.30, "#C0432F", "paint", "k")
    for x in (-.082, -.022):
        a.turn([(.020, 0), (.020, .014), (.001, .016)], x, -.262, 1.175, "#EDE3CC", "paint", 10, rot=(pi / 2, 0, 0))
    _doll(a, .15, -.18, 1.106, 1.7, "#D9B482", "#B5432F")
    _doll(a, .225, -.16, 1.106, 1.3, "#D9B482", "#3F6A54")
    a.b(.29, .42, -.12, -.105, 1.106, 1.255, "#6E4A32", skip="f")
    a.front("post_card", .302, .408, 1.118, 1.243, -.1215, (.01, .34, .25, .66))


@item("D", wall=1)
def SinkSteel(a):
    """不锈钢流理台：小方砖背板，水槽里泡着碗，两眼燃气灶上炖着锅，墙上一台热水器。"""
    W, D, H = 1.80, .56, .80
    a.b(-W / 2, W / 2, -D + .02, 0, .08, H - .03, "#E6DFC8", "paint", "bk")
    a.b(-W / 2 + .02, W / 2 - .02, -D + .06, 0, 0, .08, "#5A5048", "paint", "bk")
    for i in range(4):
        x0 = -W / 2 + i * W / 4
        drawer(a, x0, x0 + W / 4, .10, .56 if i else .76, -D + .02, "#D9E0CC" if i % 2 else "#E3E6D2", "right" if i % 2 else "left", mat="paint", pc=STEEL)
        if i:
            drawer(a, x0, x0 + W / 4, .56, .76, -D + .02, "#E3E6D2", "bar", mat="paint", pc=STEEL)
    x0, x1 = -.72, -.12                                                                      # 台面让出水槽
    for u0, u1, v0, v1 in ((-W / 2, x0, -D, 0), (x1, W / 2, -D, 0), (x0, x1, -D, -D + .08), (x0, x1, -.10, 0)):
        a.b(u0, u1, v0, v1, H - .03, H, STEEL, "metal", j=0, occ=.4)
    a.b(-W / 2, W / 2, -D - .006, -D, H - .035, H + .004, "#DDE2E1", "metal", wear=.8)
    V = [(x0, -D + .08), (x1, -D + .08), (x1, -.10), (x0, -.10)]
    W_ = [(x0 + .03, -D + .11), (x1 - .03, -D + .11), (x1 - .03, -.13), (x0 + .03, -.13)]
    a.put(K.Piece([(*q, H) for q in V] + [(*q, H - .18) for q in W_], [((i + 1) % 4, i, 4 + i, 4 + (i + 1) % 4) for i in range(4)] + [(4, 5, 6, 7)]).box_uv(), "metal", "#B9C0C1", 0, occ=.6)
    bowl(a, -.52, -.32, H - .175, .075, .06, "#E9ECE6", "#B9D0D2", 0)
    dish(a, -.32, -.26, H - .165, .10, "#6F8FA8")
    a.skin("Tile", [(-W / 2, -.006, H), (W / 2, -.006, H), (W / 2, -.006, H + .70), (-W / 2, -.006, H + .70)], (W, .70))
    a.b(-W / 2, W / 2, -.014, 0, H + .70, H + .72, "#C9CFC6", "paint")
    for x, c in ((-.47, "#4F7F9C"), (-.37, "#C0533A")):                                         # 墙上出水的双把龙头
        a.turn([(.022, 0), (.014, .02), (.014, .05), (.026, .058), (.001, .064)], x, -.006, H + .26, STEEL, "metal", 7, rot=(pi / 2, 0, 0))
        a.orb(x, -.074, H + .26, .008, col=c, n=5, m=4)
    a.tube([(-.42, -.02, H + .26), (-.42, -.06, H + .30), (-.42, -.16, H + .32), (-.42, -.24, H + .28), (-.42, -.245, H + .22)], .012, STEEL, n=7)
    # 燃气灶
    a.B(.20, .84, -.52, -.08, H, H + .10, "#B9C4BF", "metal", .012)
    for i, x in enumerate((.36, .68)):
        a.turn([(.095, 0), (.080, .014), (.050, .006)], x, -.29, H + .10, "#3B3634", "metal", 11)
        for k in range(4):
            t = k * pi / 2 + .4
            a.bar((x + .04 * cos(t), -.29 + .04 * sin(t), H + .122), (x + .115 * cos(t), -.29 + .115 * sin(t), H + .122), .008, .016, "#3B3634", "metal")
        a.turn([(.024, 0), (.022, .022), (.001, .022)], x, -.52, H + .05, "#3B3634", "paint", 9, rot=(pi / 2, 0, 0))
        a.b(x - .003, x + .003, -.548, -.542, H + .05, H + .072, WHITE, "paint")
    a.turn([(.105, 0), (.120, .02), (.124, .118)], .36, -.29, H + .13, "#D8B04A", "metal", 13)   # 黄铝锅
    a.turn([(.128, .118), (.110, .138), (.016, .150), (.020, .172)], .36, -.29, H + .13, "#E2C06A", "metal", 13)
    for s in SIDES:
        a.tube([(.36 + s * .12, -.31, H + .22), (.36 + s * .155, -.29, H + .225), (.36 + s * .12, -.27, H + .22)], .008, "#8A6A3A", n=4)
    a.turn([(.085, 0), (.130, .042), (.07, .010), (.001, .008)], .68, -.29, H + .13, "#3F3B39", "metal", 13)      # 煎锅
    a.tube([(.68, -.41, H + .165), (.68, -.60, H + .20)], [.010, .014], "#5A3E2C", "wood", 6)
    for i in range(2):                                                                     # 沥水架上的盘子
        with a.at((.02 + i * .030, -.25, H + .085), 0, K.rot(0, pi / 2 - .18, 0)):
            a.turn([(.085, 0), (.075, .012), (.001, .010)], 0, 0, 0, ["#E9ECE6", "#A9C0CC", "#EFE3C8"][i % 3], "paint", 10)
    a.b(-.03, .18, -.36, -.14, H + .004, H + .018, STEEL, "metal")
    for y in (-.355, -.145):
        a.tube([(-.03, y, H + .02), (-.03, y, H + .09), (.18, y, H + .09), (.18, y, H + .02)], .004, STEEL, n=4)
    # 热水器
    a.rbox(-.62, -.26, -.20, 0, 1.32, 1.80, .02, "#EDE8DA", "paint", 2, .010)
    a.b(-.56, -.32, -.208, -.198, 1.68, 1.75, "#B9C4BF", "metal", "k")
    for k in range(4):
        a.b(-.55, -.33, -.212, -.206, 1.688 + k * .015, 1.694 + k * .015, "#4A4746", "metal", "k")
    a.b(-.47, -.41, -.208, -.198, 1.47, 1.53, "#3A4A52", "glass", "k")
    a.orb(-.44, -.210, 1.488, .010, .004, .012, "#6FA8E0", "lamp", 5, 4)
    a.turn([(.028, 0), (.026, .024), (.001, .024)], -.44, -.20, 1.40, "#C0533A", "paint", 9, rot=(pi / 2, 0, 0))
    a.tube([(-.34, -.10, 1.32), (-.34, -.05, 1.24), (-.37, -.03, H + .27)], .009, "#B98A5A", n=5)
    a.tube([(-.52, -.10, 1.32), (-.52, -.05, 1.22), (-.47, -.03, H + .27)], .009, STEEL, n=5)
    a.tube([(-.44, -.10, 1.80), (-.44, -.10, 1.98), (-.44, -.01, 2.02)], .045, "#C9CDC8", n=7, caps=False)
    for x, l_, c in ((.32, .26, STEEL), (.46, .24, "#A67C52")):                  # 挂着的勺铲
        a.tube([(x, -.022, 1.36), (x, -.022, 1.36 - l_)], .005, c, "metal" if c == STEEL else "wood", 4)
        a.orb(x, -.030, 1.36 - l_, .030, .012, .034, c, "metal" if c == STEEL else "wood", 7, 5)
    a.bar((.22, -.018, 1.37), (.60, -.018, 1.37), .012, .012, STEEL, "metal")
    a.sheet(lambda s, t: np.stack([.68 + .16 * s, -.022 - .008 * np.sin(s * 9), 1.10 + .26 * t], 1), 4, 3, "cl_check", (1, 1), sway=.004)


@item("D", wall=1)
def FridgeOld(a):
    """圆角绿冰箱：镀铬把手，贴着便条，顶上一只纸箱和一把葱。"""
    W, D, H = .58, .58, 1.30
    for x in SIDES:
        for y in (-D + .10, -.06):
            a.turn([(.018, 0), (.022, .05)], x * .22, y, 0, "#4A4746", "metal", 6)
    a.rbox(-W / 2, W / 2, -D + .05, 0, .04, H, .075, "#9CBFA4", "paint", 4, .010)
    a.rbox(-W / 2 + .004, W / 2 - .004, -D, -D + .05, .90, H - .004, .072, "#A8CAB0", "paint", 4, .020)
    a.rbox(-W / 2 + .004, W / 2 - .004, -D, -D + .05, .06, .885, .060, "#A8CAB0", "paint", 4, .020)
    for z0, z1 in ((.95, 1.10), (.62, .84)):
        a.tube([(-W / 2 + .065, -D + .002, z0), (-W / 2 + .065, -D - .035, z0 + .025), (-W / 2 + .065, -D - .035, z1 - .025), (-W / 2 + .065, -D + .002, z1)], .010, STEEL, n=6)
    a.b(.05, .20, -D - .006, -D + .002, 1.14, 1.165, STEEL, "metal", "k")
    a.front("notes", -.04, .20, .46, .78, -D - .003, occ=.2)
    a.rbox(-W / 2 + .03, W / 2 - .03, -D + .03, -D + .05, .02, .055, .01, "#5A6A5E", "paint", 1, .004)
    a.b(-.16, .16, -.44, -.14, H, H + .22, "#CDA46C", "paint", "f", 0)
    a.front("carton", -.16, .16, H, H + .22, -.44)
    for k in range(6):
        a.tube([(.18 + .010 * (k % 3), -.36 + .012 * k, H + .012 + .010 * (k % 2)), (.20 + .012 * (k % 3), -.10 + .012 * k, H + .012 + .010 * (k % 2))], [.010, .007], ["#F3F0E0", "#8FB06A"][k % 2], "paint", 5)


@item("D")
def ChabuDai(a):
    """圆矮桌，刚摆好的一顿饭：米饭、味噌汤、烤鱼、腌菜、一壶茶。"""
    a.turn([(.36, .262), (.455, .285), (.470, .300), (.462, .318), (.001, .320)], 0, 0, 0, "#9C6840", "wood", 26, smooth=False)
    for k in range(4):
        t = pi / 4 + k * pi / 2
        a.bar((.30 * cos(t), .30 * sin(t), .27), (.33 * cos(t), .33 * sin(t), 0), .050, .034, "#8A5936", up=(cos(t), sin(t), 0))
    for k in range(2):
        a.bar((-.21 + k * .42, -.21, .20), (-.21 + k * .42, .21, .20), .030, .020, "#7E5030")
    z = .320
    for s in SIDES:
        t0 = -pi / 2 if s < 0 else pi / 2
        c, e = A3(cos(t0), sin(t0), 0), A3(-sin(t0), cos(t0), 0)
        q = c * .30 - e * .11
        bowl(a, q[0], q[1], z, .056, .052, "#6F8FA8", "#F8F5EA", .026)
        q = c * .30 + e * .06
        bowl(a, q[0], q[1], z, .058, .050, "#6A3428", "#C99A5A", .002)
        for k in range(3):
            p = q + e * .02 * (k - 1) + c * .014 * (k % 2)
            a.b(p[0] - .008, p[0] + .008, p[1] - .008, p[1] + .008, z + .041, z + .050, "#F6F1E0" if k != 1 else "#6E9A56", "paint", "bk")
        for k in (-.005, .005):
            p0, p1 = c * (.385 + k) - e * .11, c * (.385 + k) + e * .10
            a.bar((*p0[:2], z + .006), (*p1[:2], z + .006), .005, .005, "#A83A2A", "wood")
    dish(a, -.06, .01, z, .125, "#E9ECE6", .62)                                              # 烤秋刀鱼
    f = [(-.105, .0), (-.075, .018), (0, .024), (.06, .014), (.088, .002), (.112, .020), (.108, 0), (.112, -.020), (.088, -.004), (.06, -.014), (0, -.020), (-.075, -.014)]
    a.put(K.Piece([(-.06 + x, .012 + y, z + h) for h in (.018, .032) for x, y in f], [tuple(range(12, 24))] + [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)]).box_uv(), "paint", "#7F8C94", 0, k=np.r_[np.full(12, .8), np.full(12, 1.0)])
    for k in range(4):
        a.b(-.12 + k * .035, -.112 + k * .035, .000, .026, z + .032, z + .0335, "#5A4030", "paint", "b")
    a.orb(.030, -.030, z + .024, .014, col="#E8D24E")
    for (x, y), c, m in (((.20, .06), "#8FA58C", "#7E9C4E"), ((-.27, .12), "#C9A27A", "#E3B24C"), ((.13, -.13), "#6F8FA8", "#C9583F")):
        dish(a, x, y, z, .052, c)
        for k in range(4):
            a.b(x - .026 + .013 * k, x - .015 + .013 * k, y - .016 + .004 * (k % 2), y + .014, z + .010, z + .022, m, "paint", "b")
    teapot(a, .27, -.06, z, .8, "#5E4A40")
    for k in range(4):
        t = k * pi / 2
        a.seat(.76 * sin(t), -.76 * cos(t), .06, t + pi)


@item("D")
def FanOld(a):
    """老电风扇：铁网罩、三片淡蓝扇叶、底座一排琴键。"""
    a.turn([(.165, 0), (.170, .020), (.150, .042), (.050, .060), (.030, .085)], 0, 0, 0, "#8FB0A6", "paint", 18, sq=1.1)
    for i in range(4):
        a.B(-.066 + i * .034, -.038 + i * .034, -.150, -.118, .040, .058, "#EDE3CC" if i else "#C0533A", "paint", .004)
    a.tube([(0, .01, .06), (0, .01, .52)], [.024, .016], STEEL, n=8)
    a.rbox(-.055, .055, -.05, .12, .50, .61, .045, "#8FB0A6", "paint", 3, .012)
    c = A3(0, -.09, .56)
    for y, r_ in ((-.055, .215), (0, .225), (.055, .205)):
        t = np.linspace(0, TAU, 21)
        a.tube(np.stack([r_ * np.cos(t), 0 * t + c[1] + y, c[2] + r_ * np.sin(t)], 1), .0050 if y else .0075, STEEL, n=3, caps=False)
    for y, r1, sg in ((-.075, .06, -1), (.060, .05, 1)):
        n = 18 if sg < 0 else 8
        for i in range(n):
            t = i * TAU / n
            a.put(K.tube([(.030 * cos(t), c[1] + y, c[2] + .030 * sin(t)), (.150 * cos(t), c[1] + y * 1.02, c[2] + .150 * sin(t)), (.224 * cos(t), c[1], c[2] + .224 * sin(t))], .0024, 3, caps=False), "metal", STEEL, 0)
    a.turn([(.034, 0), (.034, .008), (.001, .012)], 0, c[1] - .075, c[2], "#C0533A", "paint", 12, rot=(pi / 2, 0, 0))
    a.turn([(.030, -.03), (.030, .03), (.001, .035)], 0, c[1], c[2], "#EDE3CC", "paint", 10, rot=(pi / 2, 0, 0))
    for k in range(3):
        t0 = k * TAU / 3 + .3
        P = [(r_ * cos(t0 + d), c[1] + .022 * math.sin(d * 2.2) * (r_ / .19), c[2] + r_ * sin(t0 + d)) for r_, ds in ((.035, (0, .35, .7)), (.12, (-.15, .35, .85)), (.185, (.0, .42, .82))) for d in ds]
        F = [(i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j) for i in range(2) for j in range(2)]
        for sg in (0, 1):
            a.put(K.Piece(P, [f[::-1] for f in F] if sg else F).box_uv(), "paint", "#9CC3D0", 0, smooth=True)


@item("D", wall=1)
def SewingMachine(a):
    """脚踏缝纫机：铸铁花腿、木台面、黑机头描金，针下压着一块花布。"""
    for s in SIDES:
        x = s * .36
        for p, q in (((x, -.40, .02), (x, -.26, .72)), ((x, -.04, .02), (x, -.16, .72)), ((x, -.40, .02), (x, -.12, .46)), ((x, -.04, .02), (x, -.30, .46)), ((x, -.36, .16), (x, -.08, .16))):
            a.bar(p, q, .022, .030, "#3E3A39", "metal")
        t = np.linspace(0, TAU, 9)
        a.tube(np.stack([0 * t + x, -.22 + .065 * np.cos(t), .34 + .065 * np.sin(t)], 1), .009, "#3E3A39", n=4, caps=False)
        for y in (-.42, -.02):
            a.b(x - .03, x + .03, y - .03, y + .03, 0, .025, "#3E3A39", "metal")
    a.bar((-.36, -.22, .10), (.36, -.22, .10), .022, .022, "#3E3A39", "metal")
    a.B(-.17, .17, -.38, -.10, .115, .130, "#3E3A39", "metal", .004)
    for k in range(5):
        a.b(-.15, .15, -.365 + k * .052, -.345 + k * .052, .130, .136, "#5A5553", "metal", "b")
    t = np.linspace(0, TAU, 17)
    a.tube(np.stack([0 * t + .33, -.13 + .15 * np.cos(t), .34 + .15 * np.sin(t)], 1), .010, "#3E3A39", n=4, caps=False)
    for k in range(3):
        u = k * pi / 3
        a.bar((.33, -.13 - .15 * cos(u), .34 - .15 * sin(u)), (.33, -.13 + .15 * cos(u), .34 + .15 * sin(u)), .010, .010, "#3E3A39", "metal")
    a.tube([(.33, -.26, .38), (.315, -.20, .76)], .003, "#8A6242", "cloth", 3)
    a.B(-.47, .47, -.43, 0, .72, .752, "#A06C42", b=.010)
    for s in SIDES:
        drawer(a, *sorted((s * .44, s * .24)), .60, .715, -.36, "#96643F", "knob", pc=BRASS)
        a.b(*sorted((s * .435, s * .245)), -.35, -.05, .605, .715, "#8A5936")
    blk, z = "#2F2D2E", .752
    a.B(-.20, .24, -.27, -.11, z, z + .030, blk, "paint", .008)
    a.puff(.10, .22, -.25, -.13, z + .02, z + .26, blk, "paint", 2, .30)                         # 机头立柱、横臂、针杆
    a.tube([(.18, -.19, z + .235), (.02, -.19, z + .245), (-.14, -.19, z + .225)], [.044, .036, .040], blk, "paint", 9)
    a.tube([(-.14, -.19, z + .26), (-.14, -.19, z + .10)], [.036, .024], blk, "paint", 9)
    a.tube([(-.14, -.19, z + .10), (-.14, -.19, z + .035)], .005, STEEL, n=5)
    a.b(-.155, -.125, -.225, -.175, z + .034, z + .040, STEEL, "metal")
    a.turn([(.075, -.012), (.082, 0), (.075, .012), (.050, .010), (.050, -.010)], .245, -.19, z + .20, STEEL, "metal", 16, rot=(0, pi / 2, 0))
    a.turn([(.026, -.02), (.026, .02), (.001, .022)], .255, -.19, z + .20, blk, "paint", 8, rot=(0, pi / 2, 0))
    a.b(-.05, .10, -.2285, -.2275, z + .225, z + .250, BRASS, "metal", "k")
    a.b(-.17, .21, -.2712, -.270, z + .010, z + .016, BRASS, "metal", "k")
    a.turn([(.016, 0), (.012, .008), (.012, .045), (.016, .053)], .05, -.19, z + .275, "#C0533A", "cloth", 8)
    a.sheet(lambda s, t: np.stack([-.42 + .44 * s, -.45 + .30 * t, np.where(t < .12, z + .006 - (.12 - t) * 1.6, z + .038 * np.clip((s - .3) * 3, 0, 1) + .006 + .008 * np.sin(s * 12 + t * 5))], 1), 9, 7, "cl_futon", (3, 1), sway=0)


@item("D", wall=1)
def Mirror3(a):
    """三面镜梳妆台：矮抽屉柜，镜子两翼往里收，台上瓶瓶罐罐，前面一只小圆凳。"""
    a.B(-.40, .40, -.36, 0, .10, .46, "#8E4F38", b=.010)
    _legs(a, .34, (-.32, -.04), .10, "#6E3C2A", .020, 1.0)
    for i in range(2):
        for x0, x1 in ((-.39, -.13), (.13, .39)):
            drawer(a, x0, x1, .12 + i * .165, .285 + i * .165, -.36, "#A05C42", "knob", pc=BRASS)
    drawer(a, -.13, .13, .285, .45, -.36, "#A05C42", "bar", pc=BRASS)
    a.B(-.42, .42, -.38, 0, .46, .482, "#A05C42", b=.007)
    for i, (x, w, yaw) in enumerate(((0, .40, 0), (-.205, .24, -.62), (.205, .24, .62))):
        with a.at((x, -.055, .50), yaw):
            x0, x1 = (-w / 2, w / 2) if i == 0 else ((-w, 0) if i == 1 else (0, w))
            a.B(x0, x1, -.012, .012, 0, .82, "#8E4F38", b=.006)
            a.b(x0 + .022, x1 - .022, -.016, -.012, .024, .796, "#C6DAD9", "glass", "k")
            for q in ((.25, .06), (.42, .02)):
                u = x0 + .03 + (x1 - x0 - .06) * q[0]
                a.put(K.Piece([(u, -.0168, .16), (u + q[1] * (x1 - x0) * 2, -.0168, .16), (u + (x1 - x0) * .32 + q[1] * .8, -.0168, .66), (u + (x1 - x0) * .32, -.0168, .66)], [(0, 1, 2, 3)]).box_uv(), "glass", "#EAF3F0", 0, occ=.1)
    a.b(-.30, .30, -.05, -.01, .482, .50, "#6E3C2A")
    for x, y, r_, h, c in ((-.30, -.22, .024, .11, "#D98A92"), (-.22, -.25, .026, .065, "#E9D9A8"), (.27, -.22, .025, .12, "#9CC3C0")):
        bottle(a, x, y, .482, r_, h, c, BRASS, 7)
    a.b(-.02, .14, -.28, -.245, .483, .490, "#A9764A")                                         # 木梳
    a.b(-.02, .14, -.312, -.282, .484, .488, "#A9764A")
    a.puff(-.12, -.04, -.32, -.24, .482, .510, "#E9A5B6", n=1)
    a.turn([(.15, 0), (.16, .02), (.14, .05), (.15, .27), (.17, .29)], 0, -.62, 0, "#8E4F38", "wood", 12)
    a.turn([(.172, .285), (.182, .31), (.172, .345), (.10, .362), (.001, .364)], 0, -.62, 0, "#C77F86", "cloth", 14)
    a.seat(0, -.62, .36, pi)


def _futon(a, x0, x1, y0, y1, z0, z1, cell_=None, rep=(2, 2), col="#F1EDE2", nu=6, nv=6, wave=.012, under=True):
    """一床叠着或摊着的棉被：上下两面鼓起来，四周一圈厚边。"""
    f, zc, hh = a.rng.uniform(0, 6, 3), (z0 + z1) / 2, (z1 - z0) / 2

    def fn(sg):
        def g(s, t):
            u, v = np.sin((s - .5) * pi), np.sin((t - .5) * pi)
            h = np.sqrt(np.maximum((1 - u ** 8) * (1 - v ** 8), 0))
            w = wave * h * (np.sin(u * 4 + f[0]) + np.sin(v * 5 + f[1])) if sg > 0 else 0 * u
            return np.stack([(x0 + x1) / 2 + (x1 - x0) / 2 * u, (y0 + y1) / 2 + (y1 - y0) / 2 * v, zc + sg * hh * (.50 + .50 * h) + w], 1)
        return g
    a.sheet(fn(1), nu, nv, cell_, rep, (x1 - x0, y1 - y0), "cloth", col, fold=1.3)
    if under:
        a.sheet(fn(-1), nu, nv, cell_, rep, (x1 - x0, y1 - y0), "cloth", col, flip=True)
    s = np.linspace(0, 1, nu + 1)
    t = np.linspace(0, 1, nv + 1)
    loop = np.concatenate([np.stack([s[:-1], 0 * s[:-1]], 1), np.stack([0 * t[:-1] + 1, t[:-1]], 1), np.stack([s[:0:-1], 0 * s[1:] + 1], 1), np.stack([0 * t[1:], t[:0:-1]], 1)])
    m = len(loop)
    mid = fn(1)(loop[:, 0], loop[:, 1]) * .5 + fn(-1)(loop[:, 0], loop[:, 1]) * .5
    mid[:, :2] += unit(mid[:, :2] - A3((x0 + x1) / 2, (y0 + y1) / 2)) * hh * .45
    V = np.concatenate([fn(-1)(loop[:, 0], loop[:, 1]), mid, fn(1)(loop[:, 0], loop[:, 1])])
    Q = [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(2) for i in range(m)]
    p = K.Piece(V, Q)
    if cell_:
        p.uv = cuv(cell_, [(u, v) for k in range(2) for i in range(m) for u, v in ((0, .2 * k), (1, .2 * k), (1, .2 * k + .2), (0, .2 * k + .2))])
    a.put(p, "atlas" if cell_ else "cloth", "#FFFFFF" if cell_ else col, 0, k=np.repeat([.86, 1.0, 1.0], m), smooth=True)


@item("D", wall=1)
def FutonFold(a):
    """叠好的被褥：褥子、花被、毯子，最上面两只枕头。"""
    _futon(a, -.50, .50, -.68, -.01, -.032, .13, None, 1, "#EDE7D8", 4, 4, under=False)
    _futon(a, -.49, .50, -.67, -.02, .12, .24, None, 1, "#E6DFCD", 4, 4, under=False)
    _futon(a, -.50, .48, -.69, -.01, .23, .37, "cl_futon", (4, 3), nu=8, nv=6, under=False)
    _futon(a, -.48, .49, -.66, -.02, .355, .475, "cl_asa", (6, 4), nu=6, nv=4, under=False)
    for x, r_ in ((-.21, .06), (.23, -.10)):
        with a.at((x, -.34, .47), r_):
            a.puff(-.19, .19, -.13, .13, 0, .10, "#F6F2E6", n=2, corner=.45)
            a.b(-.11, .11, -.128, .128, .094, .101, "#A9BFCB", "cloth", "b")


@item("D", solid=0)
def FutonLaid(a):
    """铺开的被褥：掀起一角的花被，荞麦枕。枕头在 +Y。"""
    _futon(a, -.50, .50, -.92, 1.02, 0, .10, None, 1, "#F1ECDF", 4, 6, .006, under=False)

    def fn(s, t):
        u, v = (s - .5) * 2, t
        x, y = .60 * u, -1.06 + 1.62 * v
        lift = np.clip((np.abs(u) - .72) / .28, 0, 1)
        z = .165 + .022 * np.sin(u * 3.2 + v * 6) * (1 - lift) + .016 * np.sin(v * 13 + u * 2) - .135 * lift ** 1.6 - .13 * np.clip((.07 - v) / .07, 0, 1) ** 1.5
        k = np.clip((s - .60) / .40, 0, 1) * np.clip((v - .72) / .28, 0, 1)                   # 右上角掀开
        return np.stack([x - .42 * k, y - .34 * k, np.maximum(z, .012) + .10 * np.sin(np.minimum(k * 2.2, pi))], 1)
    a.sheet(fn, 12, 16, "cl_flower", (3, 4), fold=1.3)
    a.sheet(lambda s, t: fn(s * .60, .88 + .13 * t) + A3(0, 0, .008), 6, 2, None, 1, (.7, .22), "cloth", "#F8F5EC", fold=.8)
    a.puff(-.22, .22, .64, .92, .09, .20, "#EFE9DA", n=2, corner=.45)
    a.b(-.14, .14, .645, .915, .194, .202, "#7F9DB4", "cloth", "b")
    a.turn([(.05, 0), (.052, .008), (.001, .010)], .62, .86, 0, "#8E5C3A", "wood", 12)            # 枕边一杯水
    cup(a, .62, .86, .010, .030, .075, "#CFE0E2", "#DCEAEA")


@item("D")
def StoveKero(a):
    """煤油炉：云母窗里一圈红火，铁丝护栏，上面坐着冒热气的水壶。"""
    a.B(-.20, .20, -.20, .20, 0, .035, "#8A8E88", "metal", .010)
    a.turn([(.165, .035), (.170, .06), (.170, .18), (.150, .20), (.120, .205)], 0, 0, 0, "#D9D3BE", "paint", 18)
    a.turn([(.105, .20), (.105, .41)], 0, 0, 0, "#F2894A", "lamp", 16)
    for z in (.20, .27, .34, .41):
        a.turn([(.108, z - .006), (.113, z), (.108, z + .006)], 0, 0, 0, "#6A6562", "metal", 16)
    for k in range(8):
        t = k * TAU / 8
        a.bar((.110 * cos(t), .110 * sin(t), .20), (.110 * cos(t), .110 * sin(t), .41), .006, .006, "#6A6562", "metal", caps=False)
    a.turn([(.110, .41), (.150, .425), (.155, .445), (.100, .450), (.001, .450)], 0, 0, 0, "#7A7672", "metal", 18)
    for z in (.12, .24, .36, .47):
        q = .205
        a.tube([(q * sx, q * sy, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], .0042, STEEL, n=4, caps=False)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
        a.tube([(.205 * sx, .205 * sy, .03), (.205 * sx, .205 * sy, .475)], .0042, STEEL, n=4)
    a.turn([(.026, 0), (.024, .020), (.001, .021)], .06, -.168, .115, "#4A4746", "paint", 9, rot=(pi / 2, 0, 0))
    a.b(-.10, -.02, -.176, -.166, .09, .14, "#C9A256", "metal", "k")
    kettle(a, 0, 0, .450, 1.10, "#D8C07A")
    a.marks.append(("steam", (.19, 0, .62), 0.0))


@item("D", hang=1, solid=0)
def CalendarWall(a):
    a.b(-.175, .175, -.010, 0, -.505, -.030, "#EFE8D8", "paint", "k")
    a.sheet(lambda s, t: np.stack([-.18 + .36 * s, -.012 - .045 * np.maximum(0, s - .55) * np.maximum(0, .35 - t) * 6, -.51 + .49 * t], 1), 6, 6, "calendar", (1, 1), fold=1.2, sway=.004)
    a.B(-.19, .19, -.020, 0, -.034, -.016, "#8A6242", b=.004)
    a.tube([(-.09, -.012, -.018), (0, -.010, .006), (.09, -.012, -.018)], .002, "#8A7A62", "cloth", 3)
    a.orb(0, -.012, .006, .007, col=BRASS, mat="metal", n=6, m=4)
    a.tube([(.198, -.012, -.02), (.198, -.012, -.17)], .004, "#C0533A", "wood", 5)


@item("D", hang=1, solid=0)
def ClockPendulum(a):
    """八角挂钟：下面玻璃窗里铜摆，侧着垂。"""
    R = .165
    t = np.arange(8) * TAU / 8 + pi / 8
    P = lambda q, y: [(q * cos(u), y, -R - .01 + q * sin(u)) for u in t]
    a.put(PG.loft([P(R, 0), P(R, -.075), P(R * .93, -.095), P(R * .80, -.095)], wear=.8).box_uv(a.rng), "wood", "#7E4A30", .01)
    a.disc("clock", (0, -.0965, -R - .01), R * .82, 24)
    c = np.linspace(0, TAU, 25)
    a.tube(np.stack([R * .82 * np.cos(c), 0 * c - .098, -R - .01 + R * .82 * np.sin(c)], 1), .007, BRASS, n=5, caps=False)
    z0, z1 = -.60, -.30
    V = [(-.095, z1), (-.095, z0 + .05), (-.05, z0), (.05, z0), (.095, z0 + .05), (.095, z1)]
    a.put(PG.loft([[(x, 0, z) for x, z in V], [(x, -.075, z) for x, z in V], [(x * .94, -.085, z) for x, z in V]], wear=.7).box_uv(a.rng), "wood", "#7E4A30", .01)
    a.b(-.066, .066, -.088, -.082, z0 + .055, z1 - .02, "#3A2A22", "paint", "k")
    a.bar((.006, -.092, z1 - .01), (.022, -.092, z0 + .115), .006, .004, BRASS, "metal", up=(0, -1, 0))
    a.turn([(.034, 0), (.032, .006), (.001, .009)], .024, -.090, z0 + .10, BRASS, "metal", 14, rot=(pi / 2, 0, 0))
    frame(a, -.074, .074, z0 + .045, z1 - .01, -.088, .012, .010, "#96603A")
    a.tube([(0, -.02, -.02), (0, -.02, .008)], .008, BRASS, n=6)
    for s in SIDES:
        a.orb(s * .085, -.045, z0 + .03, .012, .012, .020, "#96603A", "wood", 6, 4)


@item("D", wall=1)
def KidsDesk(a):
    """学习桌：书架上课本和地球仪，红书包挂在桌边，本子摊着。"""
    W, D = 1.0, .56
    for x0, x1 in ((-W / 2, -W / 2 + .03), (.16, .19), (W / 2 - .03, W / 2)):
        a.B(x0, x1, -D + .02, 0, 0, .70, "#C99F68", b=.006)
    a.B(-W / 2 - .01, W / 2 + .01, -D, 0, .70, .728, "#D6B07A", b=.008)
    for k, (z0, z1) in enumerate(((.05, .33), (.33, .52), (.52, .695))):
        drawer(a, .185, W / 2 - .02, z0, z1, -D + .02, "#D6B07A", "knob", pc="#5F8FA6")
    a.b(-W / 2 + .03, .16, -.02, 0, .25, .70, "#B98F5E", skip="k")
    a.b(-W / 2 + .03, .16, -.12, -.02, .12, .15, "#B98F5E")
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .022))), -.24, 0, .728, 1.30, "#C99F68", b=.005)
    a.b(-W / 2 + .02, W / 2 - .02, -.012, 0, .728, 1.30, "#D6B584", skip="k")
    a.B(-W / 2 + .02, W / 2 - .02, -.23, -.01, 1.03, 1.05, "#D6B07A", b=.004)
    a.B(-W / 2, W / 2, -.24, 0, 1.28, 1.302, "#D6B07A", b=.005)
    books(a, -.46, .02, 1.05, .19, -.19, .16, "books3", .1)
    books(a, -.46, -.18, .728, .22, -.19, .16, "books1", .5)
    a.front("post_hike", .07, .20, 1.06, 1.25, -.014)
    # 地球仪
    a.turn([(.055, 0), (.050, .012), (.010, .020), (.008, .040)], .34, -.12, 1.05, "#4A4746", "metal", 12)
    p = K.sheet(lambda s, t: np.stack([.078 * np.cos((t - .5) * pi) * np.cos(-s * TAU) * -1, .078 * np.cos((t - .5) * pi) * np.sin(-s * TAU) * -1, .078 * np.sin((t - .5) * pi)], 1), 12, 7)
    p.uv = cuv("globe", p.uv)
    p.F = [f[::-1] for f in p.F]
    p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    a.put(p.turn(0, .4, 0).move(.34, -.12, 1.165), "atlas", "#FFFFFF", 0, smooth=True)
    t = np.linspace(-1.9, 1.25, 9)
    a.tube(np.stack([.34 + .088 * np.cos(t), 0 * t - .12, 1.165 + .088 * np.sin(t)], 1), .005, BRASS, n=4)
    # 台灯、本子、笔筒
    a.turn([(.06, 0), (.055, .014), (.012, .022)], .06, -.18, .728, "#C0533A", "paint", 12)
    a.tube([(.06, -.18, .745), (.10, -.20, .90), (.02, -.30, 1.00)], .007, "#C0533A", "metal", 5)
    with a.at((.01, -.315, .985), 0, K.rot(.5, 0, 0)):
        a.turn([(.070, -.05), (.036, .03), (.012, .038), (.001, .04)], 0, 0, 0, "#C0533A", "paint", 12)
        a.orb(0, 0, -.030, .024, col="#FBEFC8", mat="lamp", n=7, m=5)
    a.top("ledger", -.34, -.04, -.47, -.27, .7295)
    a.tube([(-.16, -.44, .734), (-.05, -.37, .734)], .004, "#4F7F9C", "wood", 5)
    a.turn([(.034, 0), (.034, .09), (.030, .09), (.030, .02)], .36, -.32, .728, "#7E9C5A", "paint", 9)
    for k in range(4):
        a.tube([(.355 + .006 * k, -.32, .74), (.33 + .02 * k, -.33 + .012 * k, .90)], .0035, ["#E3B24C", "#C0533A", "#4F7F9C", "#D9B482"][k], "wood", 4)
    # 红书包
    with a.at((-W / 2 - .115, -.30, .36), pi / 2):
        a.puff(-.14, .14, -.10, .08, 0, .34, "#B8392E", "paint", 2, .22)
        a.puff(-.145, .145, -.108, .086, .16, .355, "#C64A3C", "paint", 1, .18)
        a.puff(-.115, .115, -.135, -.08, .02, .15, "#B8392E", "paint", 1, .25)
        a.b(-.012, .012, -.115, -.107, .12, .20, BRASS, "metal", "k")
        for s in SIDES:
            a.tube([(s * .08, .08, .33), (s * .09, .125, .26), (s * .09, .125, .08), (s * .08, .08, .03)], .011, "#9A2F26", "paint", 4)
        a.tube([(-.03, .05, .345), (0, .055, .385), (.03, .05, .345)], .007, "#9A2F26", "paint", 4)
    chair(a, -.16, -.72, pi, "#C99F68", "#5F8FA6")


# ============================================================================ E 现代木调与北欧
def _cushion(a, x, y, z, w, h, cell_=None, col="#D9CDB4", tilt=.35, yaw=0.0, d=.11):
    """靠枕：四角尖、中间鼓，斜靠着。"""
    def fn(sg):
        def g(s, t):
            u, v = np.sin((s - .5) * pi), np.sin((t - .5) * pi)
            q = np.sqrt(np.maximum((1 - u ** 4) * (1 - v ** 4), 0))
            return np.stack([w / 2 * u * (1 - .08 * (1 - v * v)), sg * d / 2 * q, h / 2 + h / 2 * v * (1 - .08 * (1 - u * u))], 1)
        return g
    with a.at((x, y, z), 0, K.rot(-tilt, 0, yaw)):
        for sg in SIDES:
            a.sheet(fn(sg), 4, 4, cell_, (2, 2) if cell_ else 1, (w, h), "cloth", "#FFFFFF" if cell_ else col, flip=sg > 0, fold=.8)


@item("E", wall=1)
def SofaWood(a):
    """木框布沙发 1.8 m：弯扶手、两块坐垫，搭着一条毯子。"""
    W, D = 1.80, .80
    for s in SIDES:
        x = s * (W / 2 - .035)
        a.beam((x, -D + .06, 0), (x, -D + .06, .56), .045, .050, OAK, up=(0, 1, 0))
        a.beam((x, -.10, 0), (x, -.04, .74), .045, .050, OAK, up=(0, 1, 0))
        t = np.linspace(0, 1, 5)
        a.put(PG.loft(PG.along(np.stack([0 * t + x, -D + .015 + t * (D - .06), .575 + .022 * np.sin(t * pi)], 1), sec=PG.rrect(.075, .032, .010)), wear=.8), "wood", OAK, .02)
        a.beam((x, -D + .06, .26), (x, -.08, .24), .030, .060, OAK)
    a.beam((-W / 2 + .05, -D + .07, .27), (W / 2 - .05, -D + .07, .27), .035, .075, OAK, up=(0, 0, 1))
    a.beam((-W / 2 + .05, -.09, .25), (W / 2 - .05, -.09, .25), .035, .075, OAK)
    a.beam((-W / 2 + .05, -.045, .70), (W / 2 - .05, -.045, .70), .030, .070, OAK)
    for k in range(7):
        x = -W / 2 + .22 + k * (W - .44) / 6
        a.bar((x, -.09, .28), (x, -.045, .68), .022, .014, OAK, up=(0, -1, 0), caps=False)
    for s in SIDES:
        a.puff(*sorted((s * .005, s * (W / 2 - .065))), -D + .02, -.12, .27, .43, "#8FA39B", n=2, corner=.34)
        with a.at((s * .417, -.165, .40), 0, K.rot(-.20, 0, 0)):
            a.puff(-.405, .405, -.085, .085, 0, .40, "#97ABA3", n=2, corner=.42)
        a.seat(s * .42, -.48, .42)
    _cushion(a, -.60, -.29, .43, .40, .38, "cl_check", tilt=.42, yaw=.12)
    _cushion(a, .52, -.28, .43, .42, .40, None, "#D9A05A", tilt=.40, yaw=-.15)
    a.sheet(lambda s, t: np.stack([.60 + .22 * s + .012 * np.sin(t * 7), np.interp(t, [0, .28, .72, 1], [-D - .015, -D + .0, -.24, -.20]), np.interp(t, [0, .26, .34, .72, 1], [.16, .425, .447, .447, .70]) + .006 * np.sin(s * 16)], 1), 6, 9, "cl_rug", (1, 3), fold=.8)


@item("E", wall=1)
def SofaGrey(a):
    """灰布三人沙发：矮宽，细木腿，几只靠枕。"""
    W, D = 2.10, .88
    for x in SIDES:
        for y in (-D + .10, -.08):
            a.tube([(x * (W / 2 - .12), y, 0), (x * (W / 2 - .14), y, .14)], [.014, .021], OAK, "wood", 7)
    c = "#A3A7A6"
    a.puff(-W / 2 + .02, W / 2 - .02, -D + .02, -.02, .12, .29, c, n=1, corner=.12)
    for s in SIDES:
        a.puff(*sorted((s * W / 2, s * (W / 2 - .17))), -D, -.01, .12, .58, c, n=2, corner=.30)
    a.puff(-W / 2 + .10, W / 2 - .10, -.22, 0, .20, .76, c, n=2, corner=.24)
    for k in range(3):
        x0 = -W / 2 + .175 + k * (W - .35) / 3
        x1 = x0 + (W - .35) / 3
        a.puff(x0 + .003, x1 - .003, -D + .005, -.20, .275, .43, "#ACB0AE", n=2, corner=.30)
        with a.at(((x0 + x1) / 2, -.255, .41), 0, K.rot(-.16, 0, 0)):
            a.puff(-(x1 - x0) / 2 + .006, (x1 - x0) / 2 - .006, -.075, .075, 0, .36, "#ACB0AE", n=2, corner=.42)
        a.seat((x0 + x1) / 2, -.55, .42)
    _cushion(a, -.68, -.36, .43, .42, .40, "cl_stripe", tilt=.40, yaw=.18)
    _cushion(a, -.36, -.38, .43, .36, .34, None, "#C98A6A", tilt=.45, yaw=-.10)
    _cushion(a, .70, -.36, .43, .42, .40, "cl_kasuri", tilt=.40, yaw=-.16)
    a.b(-.02, .22, -.70, -.50, .432, .450, "#D8694A", "paint", "b")
    a.top("covers", -.02, .22, -.70, -.50, .4515, (0, .5, .25, 1))


@item("E", wall=1)
def TvLow(a):
    """矮电视柜：平板电视、小音箱、绿植和遥控器，柜格里放着书和唱片。"""
    W, D = 1.80, .40
    a.B(-W / 2, W / 2, -D, 0, .36, .395, OAK, b=.008)
    a.B(-W / 2, W / 2, -D, 0, .08, .11, OAK, b=.006)
    for x in (-W / 2 + .015, -.31, .31, W / 2 - .015):
        a.B(x - .014, x + .014, -D + .005, 0, .11, .36, OAK, b=.004)
    for x in SIDES:
        for y in (-D + .06, -.06):
            a.tube([(x * (W / 2 - .10), y, 0), (x * (W / 2 - .13), y, .08)], [.013, .018], WAL, "wood", 6)
    a.b(-W / 2 + .03, W / 2 - .03, -.012, 0, .11, .36, "#A9814F", skip="k")
    for s in SIDES:
        for k in range(10):
            x = s * .325 + s * (k + .5) * .055
            a.bar((x, -D + .012, .118), (x, -D + .012, .352), .022, .016, "#D0A872", up=(0, -1, 0), caps=False)
    books(a, -.28, .02, .112, .19, -D + .10, .2, "books1", .2)
    for k in range(9):
        a.b(.07 + k * .022, .088 + k * .022, -D + .07, -.06, .112, .33 - .004 * (k % 3), ["#B5523C", "#EDE3CC", "#3F6C82", "#E3B24C", "#5C7F5A"][k % 5], "paint", "bk")
    a.B(-.62, .62, -.135, -.105, .46, 1.17, "#26282A", "paint", .006)
    a.front("tvbig", -.605, .605, .478, 1.155, -.1365, occ=.1)
    a.b(-.17, .17, -.20, -.06, .395, .405, "#26282A", "metal")
    a.b(-.03, .03, -.125, -.095, .40, .47, "#26282A", "metal")
    a.rbox(.68, .80, -.24, -.10, .395, .60, .02, "#EDE8DA", "paint", 2, .008)
    a.turn([(.042, 0), (.040, .006), (.012, .008), (.001, .010)], .74, -.24, .51, "#6A6E70", "cloth", 12, rot=(pi / 2, 0, 0))
    pot(a, -.76, -.19, .395, .07, .12, "#E9E4D6", .24, 12)
    a.b(.38, .42, -.34, -.18, .396, .412, "#3A3C3E", "paint")


@item("E")
def CoffeeTable(a):
    """椭圆茶几：下层隔板放杂志，上面咖啡和一小瓶花。"""
    t = np.arange(28) * TAU / 28
    el = lambda x, y, z: [(x * np.sign(cos(q)) * abs(cos(q)) ** .8, y * np.sign(sin(q)) * abs(sin(q)) ** .8, z) for q in t]
    a.put(PG.loft([el(.47, .25, .355), el(.50, .275, .372), el(.495, .270, .388)], wear=.9), "wood", "#C9A06A", .01)
    for x in SIDES:
        for y in SIDES:
            a.tube([(x * .36, y * .17, .36), (x * .42, y * .21, 0)], [.020, .012], WAL, "wood", 7)
    a.B(-.34, .34, -.16, .16, .150, .164, "#C9A06A", b=.004)
    for k, (x, c) in enumerate(((-.16, 0), (-.13, .25), (-.15, .5))):
        z = .165 + k * .016
        a.b(x - .11, x + .11, -.13, .13, z, z + .015, ["#EDE3CC", "#4F7F86", "#D8694A"][k], "paint", "b")
    a.top("covers", -.26, -.04, -.13, .13, .2125, (.25, .5, .5, 1))
    a.b(.02, .24, -.13, .10, .389, .403, "#6E8F62", "paint", "b")
    a.top("covers", .02, .24, -.13, .10, .4035, (.5, 0, .75, .5))
    dish(a, -.14, -.10, .389, .062, "#E9E4D6")
    cup(a, -.14, -.10, .396, .038, .060, "#E9E4D6", "#6B4630")
    a.turn([(.030, 0), (.045, .03), (.042, .075), (.018, .11), (.022, .13), (.016, .13)], -.28, .08, .389, "#6F9FB0", "paint", 10)
    flowers(a, -.28, .08, .50, 9, .07, .15, ("#F3EAD2", "#EBC6A6", "#E9A98F"), .032)
    blades(a, -.28, .08, .50, 4, .13, .030)


@item("E")
def DiningSet(a):
    """餐桌四椅：桌上餐垫、盘子、一瓶绿枝。"""
    a.B(-.70, .70, -.40, .40, .69, .725, "#CFA873", b=.012)
    for x in SIDES:
        for y in SIDES:
            a.tube([(x * .60, y * .31, .69), (x * .64, y * .35, 0)], [.030, .018], "#C49A66", "wood", 8)
    for y in SIDES:
        a.b(-.58, .58, y * .30 - .010, y * .30 + .010, .635, .69, "#C49A66")
    for k, (x, y) in enumerate(((-.34, -.24), (.34, -.24), (-.34, .24), (.34, .24))):
        a.sheet(lambda s, t: np.stack([x - .19 + .38 * s, y - .13 + .26 * t, 0 * s + .7265], 1), 1, 1, "cl_stripe", (1, 1), fold=0, smooth=False)
        dish(a, x, y, .727, .105, ["#E9ECE6", "#C9D6D2"][k % 2])
        chair(a, x, (-.60 if y < 0 else .60), pi if y < 0 else 0, "#C49A66", ["#B9BFA6", "#C98A6A", "#8FA9B4", "#D9C08A"][k], slat=False)
    a.turn([(.035, 0), (.055, .04), (.050, .13), (.028, .17), (.032, .19), (.024, .19)], .02, .02, .725, "#C9D8D6", "paint", 10)
    blades(a, .02, .02, .88, 9, .34, .040, ("#7E9C5A", "#93AE6E", "#6B8A50"), .6)


def _tap(a, x, y, z, h=.26, r_=.15, col=STEEL):
    t = np.linspace(0, pi * .95, 6)
    a.tube([(x, y, z), (x, y, z + h)] + [(x, y - r_ / 2 + r_ / 2 * cos(q), z + h + r_ / 2 * sin(q)) for q in t[1:]] + [(x, y - r_, z + h - .05)], .011, col, n=6)
    a.tube([(x + .012, y, z + .06), (x + .06, y, z + .085)], .007, col, n=5)
    a.turn([(.024, 0), (.024, .014), (.012, .018)], x, y, z, col, "metal", 9)


def _basin(a, x0, x1, y0, y1, z, dep=.16, col="#C3CACB"):
    """往下凹的水槽：只画里面。"""
    V = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    W_ = [(x0 + .02, y0 + .02), (x1 - .02, y0 + .02), (x1 - .02, y1 - .02), (x0 + .02, y1 - .02)]
    a.put(K.Piece([(*q, z) for q in V] + [(*q, z - dep) for q in W_], [((i + 1) % 4, i, 4 + i, 4 + (i + 1) % 4) for i in range(4)] + [(4, 5, 6, 7)]).box_uv(), "metal", col, 0, occ=.6)


def _counter(a, W, y0, y1, z0, z1, hole, col="#E9E6DC", mat="paint"):
    """留着水槽洞的台面。"""
    x0, x1, v0, v1 = hole
    for q in ((-W / 2, x0, y0, y1), (x1, W / 2, y0, y1), (x0, x1, y0, v0), (x0, x1, v1, y1)):
        a.b(*q, z0, z1, col, mat, j=0, wear=.3, occ=.5)


@item("E")
def KitchenIsland(a):
    """岛台：木面白柜，水槽和龙头，头顶一只吊柜挂着锅，前面两只高凳。"""
    W = 2.40
    a.b(-W / 2 + .04, W / 2 - .04, -.12, .34, .08, .87, "#F0EDE4", "paint", "bt")
    a.b(-W / 2 + .08, W / 2 - .08, -.06, .30, 0, .08, "#6A6862", "paint", "bt")
    for k in range(8):
        x = -W / 2 + .04 + (k + .5) * (W - .08) / 8
        a.slab(x - .141, x + .141, -.136, -.118, .10, .855, "#D0AC78", b=.005)
    for k in range(4):
        x0 = -W / 2 + .05 + k * (W - .10) / 4
        with a.at((0, .34, 0), pi):
            drawer(a, -x0 - (W - .10) / 4, -x0, .10, .86, 0, "#F4F1E8", "bar", mat="paint", pc="#8A8E8C")
    _counter(a, W, -.34, .38, .87, .905, (.30, .86, -.06, .28), "#CFA873", "wood")
    _basin(a, .30, .86, -.06, .28, .904)
    with a.at((.58, .30, .905), pi):
        _tap(a, 0, 0, 0)
    a.b(-.70, -.14, -.10, .30, .905, .911, "#2E3032", "glass", "b")
    for x in (-.56, -.28):
        a.turn([(.075, 0), (.080, .001)], x, .10, .912, "#8A8E90", "metal", 14)
    a.turn([(.085, 0), (.10, .02), (.10, .10), (.105, .105), (.095, .105)], -.56, .10, .913, "#C9553C", "paint", 14)
    a.turn([(.100, .105), (.085, .125), (.02, .135), (.018, .150), (.001, .152)], -.56, .10, .913, "#D0634A", "paint", 14)
    a.B(-1.08, -.82, -.10, .16, .905, .925, "#B98F5E", b=.005)
    for k in range(3):
        a.orb(-.98 + k * .065, .03 + .03 * (k % 2), .952, .032, .032, .029, ["#C9583F", "#E3B24C", "#7FA24A"][k], n=7, m=5)
    pot(a, 1.05, .12, .905, .055, .09, "#F0EDE4", .14, 8, size=.07)
    # 吊柜
    a.B(-W / 2 + .30, W / 2 - .30, -.14, .22, 1.92, 2.32, "#D6B482", b=.008)
    for s in SIDES:
        a.bar((s * (W / 2 - .40), .04, 2.32), (s * (W / 2 - .40), .04, 2.42), .03, .03, "#6A6E70", "metal")
    for k in range(3):
        drawer(a, -.90 + k * .60, -.30 + k * .60, 1.93, 2.31, -.14, "#DDBE90", None)
    a.b(-.60, .60, -.03, .05, 1.905, 1.92, "#FBF1D4", "lamp", "t")
    a.tube([(-.86, -.10, 1.86), (.86, -.10, 1.86)], .007, "#6A6E70", n=5)
    for x in (-.86, .86):
        a.tube([(x, -.10, 1.86), (x, -.10, 1.92)], .007, "#6A6E70", n=4)
    for x, r_, c in ((-.72, .075, "#C98A5A"), (.74, .085, "#3F3B39")):
        with a.at((x, -.10, 1.86 - .17 - r_), 0, K.rot(pi / 2, 0, 0)):
            a.turn([(r_ * .8, 0), (r_, .04), (r_ * .95, .04), (r_ * .75, .006), (.001, .005)], 0, 0, 0, c, "metal", 12)
        a.bar((x, -.10, 1.86 - .18), (x, -.10, 1.855), .014, .006, c, "metal", up=(0, -1, 0))
    for x in (-.45, .35):
        stool(a, x, -.58, .66, "#C49A66", "#D9B482")
        a.marks[-1] = ("seat", (x, -.58, .66), pi)


@item("E", wall=1)
def KitchenWall(a):
    """一字橱柜：水槽、灶、抽油烟机、上柜、小方砖墙，台面上零零碎碎的调料。"""
    W, D, H = 2.40, .62, .86
    a.b(-W / 2, W / 2, -D + .04, 0, .09, H - .04, "#E9E5DA", "paint", "bkt")
    a.b(-W / 2 + .02, W / 2 - .02, -D + .09, 0, 0, .09, "#5F5B55", "paint", "bkt")
    for k, (x0, x1) in enumerate(((-1.20, -.70), (-.70, -.10), (-.10, .40), (.40, 1.20))):
        if k in (0, 3):
            drawer(a, x0, x1, .10, .46, -D + .04, "#CFAA78", "bar", pc="#7A7E7C")
            drawer(a, x0, x1, .46, .81, -D + .04, "#CFAA78", "bar", pc="#7A7E7C")
        else:
            drawer(a, x0, x1, .10, .81, -D + .04, "#D4B080", "right" if k == 1 else "left", pc="#7A7E7C")
    _counter(a, W, -D, 0, H - .04, H, (-.66, -.06, -D + .10, -.14), "#ECE9E0")
    _basin(a, -.66, -.06, -D + .10, -.14, H - .001)
    _tap(a, -.36, -.08, H)
    a.skin("Tile", [(-W / 2, -.004, H), (W / 2, -.004, H), (W / 2, -.004, 1.48), (-W / 2, -.004, 1.48)], (W, 1.48 - H))
    a.b(.48, 1.10, -.54, -.10, H, H + .012, "#33353A", "glass", "b")
    for x in (.64, .94):
        for y in (-.32,):
            a.turn([(.05, 0), (.06, .010), (.036, .014), (.001, .014)], x, y, H + .012, "#3B3634", "metal", 10)
            for q in (0, pi / 2):
                a.bar((x - .10 * cos(q), y - .10 * sin(q), H + .034), (x + .10 * cos(q), y + .10 * sin(q), H + .034), .010, .012, "#3B3634", "metal")
    kettle(a, .94, -.32, H + .04, .88, "#8FA9A8")
    a.turn([(.10, 0), (.115, .02), (.115, .11), (.12, .115), (.108, .115)], .64, -.32, H + .04, STEEL, "metal", 14)
    a.turn([(.115, .115), (.095, .132), (.018, .142), (.016, .158), (.001, .160)], .64, -.32, H + .04, "#DDE2E1", "metal", 14)
    # 抽油烟机
    V = lambda x, y0, y1, z: [(.79 - x, y1, z), (.79 - x, y0, z), (.79 + x, y0, z), (.79 + x, y1, z)]
    a.put(PG.loft([V(.33, -.50, 0, 1.55), V(.33, -.50, 0, 1.60), V(.15, -.28, 0, 1.78), V(.15, -.28, 0, 2.30)], wear=0).box_uv(), "metal", STEEL, 0)
    a.b(.52, 1.06, -.46, -.05, 1.546, 1.549, "#7A7E7C", "metal", "t")
    for k, (x0, x1) in enumerate(((-1.20, -.66), (-.66, -.12), (-.12, .42))):                    # 上柜
        a.B(x0 + .003, x1 - .003, -.34, 0, 1.56, 2.30, "#E9E5DA", "paint", .005)
        if k != 1:
            drawer(a, x0, x1, 1.56, 2.30, -.34, "#D4B080", "right" if k == 0 else "left", pc="#7A7E7C")
        else:
            a.b(x0 + .03, x1 - .03, -.345, -.338, 1.60, 2.26, "#8A6A48", "wood", "k")
            for z in (1.60, 1.93):
                a.b(x0 + .03, x1 - .03, -.352, -.342, z, z + .016, "#D4B080", "wood", "k")
                for i in range(3):
                    x = x0 + .13 + i * .14
                    a.turn([(.032, 0), (.040, .06), (.028, .15 - .04 * (i % 2)), (.018, .16 - .04 * (i % 2))], x, -.37, z + .016, ["#E9ECE6", "#6F8FA8", "#C98A5A", "#8FA58C"][i], "paint", 7)
    a.b(-1.20, .42, -.30, -.26, 1.548, 1.56, "#FBF1D4", "lamp", "t")
    for k, (x, h, c) in enumerate(((-1.08, .20, "#5A3A2A"), (-1.00, .17, "#C9A24E"), (-.92, .22, "#7E9C5A"))):
        bottle(a, x, -.12, H, .028, h, c, ["#C0533A", "#EDE3CC"][k % 2], 6)
    a.B(-.02, .30, -.10, -.075, H, H + .24, "#B98F5E", b=.006)                                  # 靠墙的砧板
    a.turn([(.045, 0), (.050, .12), (.044, .12), (.042, .03)], .38, -.14, H, "#E9E4D6", "paint", 9)
    for k in range(4):
        t = k * 1.6
        a.tube([(.38, -.14, H + .05), (.38 + .035 * cos(t), -.14 + .035 * sin(t), H + .26 + .02 * (k % 2))], .005, ["#B98F5E", STEEL][k % 2], "wood" if k % 2 == 0 else "metal", 4)
    a.sheet(lambda s, t: np.stack([-1.05 + .20 * s, -D - .012 - .006 * np.sin(s * 10), .44 + .30 * t], 1), 4, 3, "cl_check", (1, 1))


@item("E", wall=1)
def FridgeNew(a):
    """三门冰箱：便条、磁贴，顶上一只藤筐。"""
    W, D, H = .68, .66, 1.80
    a.B(-W / 2, W / 2, -D + .06, 0, .03, H, "#D9DCD8", "paint", .010)
    for x0, x1, z0, z1 in ((-W / 2, W / 2, .05, .42), (-W / 2, W / 2, .43, .78), (-W / 2, W / 2, .79, H - .005)):
        a.B(x0 + .002, x1 - .002, -D, -D + .062, z0, z1, "#EEF0EC", "paint", .012)
        a.b(x0 + .02, x1 - .02, -D - .003, -D + .01, z1 - .012, z1 - .002, "#8E9490", "metal", "k") if z1 < 1 else a.b(-W / 2 + .022, -W / 2 + .036, -D - .022, -D - .008, .95, 1.45, "#B9BFBC", "metal")
    a.b(-W / 2 + .04, W / 2 - .04, -D + .04, -.04, 0, .04, "#4A4C4C", "paint")
    a.front("notes", -.06, .22, 1.16, 1.51, -D - .002, occ=.2)
    a.front("post_card", -.06, .10, .98, 1.10, -D - .002, (.5, .66, .75, 1), occ=.2)
    a.orb(.20, -D - .006, 1.05, .018, .008, .018, "#C0533A", n=7, m=4)
    a.sheet(lambda s, t: np.stack([.24 + .09 * s, -D - .020 - .004 * np.sin(s * 9), .56 + .20 * t], 1), 3, 2, "cl_stripe", (1, 1))
    a.b(-.20, .20, -.42, -.14, H, H + .16, "#C9A66E", "weave", "bt")
    a.b(-.21, .21, -.43, -.13, H + .15, H + .175, "#B08A50", "weave", "bt")
    a.b(-.19, .19, -.41, -.15, H + .11, H + .15, "#E9E0CC", "cloth", "b")


@item("E", wall=1)
def BookShelf(a):
    """满当当的书架：书、绿植、相框、小摆件。"""
    W, D, H = 1.20, .30, 1.90
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .025))), -D, 0, 0, H, "#C49A66", b=.005)
    a.b(-W / 2 + .02, W / 2 - .02, -.010, 0, .05, H, "#A9814F", skip="k")
    zs = np.array([.05, .43, .80, 1.15, 1.50, H - .025])
    for z in zs:
        a.B(-W / 2 + .022, W / 2 - .022, -D + .004, -.008, z, z + .024, "#C9A06A", b=.004)
    a.b(-W / 2 + .03, W / 2 - .03, -D + .02, -.02, 0, .05, "#8A6242", skip="bt")
    z = zs + .024
    y = -D + .045
    books(a, -.57, .10, z[0], .27, y, .2, "books2", .05)
    a.B(.14, .56, -D + .03, -.03, z[0], z[0] + .25, "#C2A066", "weave", .010)                     # 收纳筐
    books(a, -.57, -.10, z[1], .26, y, .2, "books1", .0)
    a.b(-.06, .22, -D + .05, -.05, z[1], z[1] + .035, "#EDE3CC", "paint")
    a.b(-.05, .20, -D + .06, -.05, z[1] + .035, z[1] + .065, "#3F6C82", "paint")
    pot(a, .06, -.16, z[1] + .065, .040, .06, CLAY, .09, 6, size=.055)
    books(a, .27, .57, z[1], .25, y, .2, "books2", .55)
    books(a, -.38, .57, z[2], .23, y, .2, "books1", .45)
    a.turn([(.04, 0), (.055, .06), (.03, .15), (.035, .18), (.026, .18)], -.48, -.16, z[2], "#6F9FB0", "paint", 9)
    books(a, -.57, .05, z[3], .20, y, .18, "books3", .0)
    a.b(.12, .36, -.075, -.05, z[3], z[3] + .20, "#7F5A42", skip="f")
    a.front("fuji_dusk", .135, .345, z[3] + .015, z[3] + .185, -.0765)
    _doll(a, .45, -.16, z[3], 1.6, "#D9B482", "#4F7F86")
    books(a, .02, .57, z[4], .24, y, .2, "books1", .2)
    pot(a, -.38, -.16, z[4], .075, .12, "#E9E4D6", .20, 9)
    T.bush(a, (-.42, -.29, z[4] - .02), (.07, .03, .16), 9, LEAF, .08, .012)                      # 垂下来的藤
    pot(a, .38, -.15, H, .07, .10, CLAY, .18, 8)


@item("E", solid=0)
def FloorLamp(a):
    """三脚落地灯。"""
    for k in range(3):
        t = k * TAU / 3 + .5
        a.tube([(.05 * cos(t), .05 * sin(t), 1.18), (.27 * cos(t), .27 * sin(t), 0)], [.017, .013], "#C49A66", "wood", 7)
    a.turn([(.055, 1.13), (.062, 1.15), (.062, 1.19), (.030, 1.21), (.012, 1.22), (.012, 1.30)], 0, 0, 0, BRASS, "metal", 12)
    a.turn([(.21, 1.24), (.155, 1.56)], 0, 0, 0, "#FBEFD2", "lamp", 20)
    for r_, z in ((.211, 1.24), (.156, 1.56)):
        a.turn([(r_ - .003, z - .007), (r_ + .004, z), (r_ - .003, z + .007)], 0, 0, 0, "#C9A878", "cloth", 20)
    a.orb(0, 0, 1.36, .035, .035, .045, "#FFF3CF", "lamp", 8, 6)
    a.tube([(.05, .02, 1.24), (.05, .02, 1.02)], .002, BRASS, n=3)
    a.orb(.05, .02, 1.01, .008, col=BRASS, mat="metal", n=5, m=4)


@item("E", ceil=1, solid=0)
def PendantLamp(a):
    """搪瓷吊灯：绿罩白里。"""
    a.turn([(.045, -.03), (.050, -.012), (.050, 0)], 0, 0, 0, "#4A4746", "metal", 12)
    a.tube([(0, 0, -.02), (0, 0, -.62)], .004, "#3B3634", "cloth", 4)
    a.turn([(.205, -.80), (.200, -.785), (.165, -.725), (.080, -.675), (.040, -.660), (.034, -.610), (.012, -.600)], 0, 0, 0, "#4F7F78", "paint", 20)
    p = K.lathe([(.202, -.7985), (.160, -.7285), (.075, -.6815), (.02, -.669)], 20)
    p.F, p.uv = [f[::-1] for f in p.F], p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    a.put(p, "paint", "#F6F2E6", 0, smooth=True)
    a.orb(0, 0, -.745, .038, .038, .048, "#FFF3CF", "lamp", 9, 7)


@item("E", ceil=1, solid=0)
def CeilingLight(a):
    """日式圆吸顶灯：木圈、奶白罩、拉绳。"""
    a.turn([(.10, -.13), (.22, -.118), (.265, -.085), (.268, -.05)], 0, 0, 0, "#FBF3DC", "lamp", 24)
    a.put(T.disc((0, 0, -.13), .10, 24, "z").turn(pi, 0, 0).move(0, 0, -.26), "lamp", "#FBF3DC", 0)
    for r0, r1, z in ((.262, .285, -.055), (.262, .285, -.020)):
        a.turn([(r0, z - .016), (r1, z - .013), (r1, z + .013), (r0, z + .016)], 0, 0, 0, "#B98F5E", "wood", 24, smooth=False)
    a.turn([(.23, -.03), (.23, 0)], 0, 0, 0, "#E9E4D6", "paint", 20)
    for k in range(4):
        t = k * pi / 2 + .4
        a.bar((.05 * cos(t), .05 * sin(t), -.134), (.275 * cos(t), .275 * sin(t), -.068), .012, .008, "#B98F5E", up=(0, 0, 1))
    a.tube([(.06, 0, -.13), (.06, 0, -.42)], .002, "#EDE3CC", "cloth", 3)
    a.turn([(.004, 0), (.012, .010), (.008, .04), (.002, .045)], .06, 0, -.46, "#B98F5E", "wood", 6)


@item("E", ceil=1, solid=0)
def PendantPaper(a):
    """纸灯笼吊灯：一圈圈竹骨。"""
    a.tube([(0, 0, 0), (0, 0, -.36)], .004, "#3B3634", "cloth", 4)
    a.turn([(.04, -.02), (.045, 0)], 0, 0, 0, "#7F5A42", "wood", 10)
    n = 9
    pr = []
    for k in range(n + 1):
        q = pi * k / n
        z, r_ = -.60 - .235 * cos(q), .245 * max(sin(q), .28)
        pr.append((r_, z))
        if k < n:
            q2 = pi * (k + .5) / n
            pr.append((.245 * max(sin(q2), .28) * .972, -.60 - .235 * cos(q2)))
    a.turn(pr, 0, 0, 0, "#FBF1D8", "lamp", 14, k=np.repeat([1.0 if i % 2 else .82 for i in range(len(pr))], 14))
    for z in (-.837, -.363):
        a.turn([(.066, z - .008), (.075, z), (.066, z + .008)], 0, 0, 0, "#7F5A42", "wood", 14)
    a.tube([(0, 0, -.84), (0, 0, -.95)], .003, "#B5432F", "cloth", 4)
    a.turn([(.014, -.10), (.012, -.03), (.005, 0)], 0, 0, -.93, "#B5432F", "cloth", 7)


@item("E", wall=1)
def BedLow(a):
    """矮木床：条纹被子掀着角，脚头搭一条毯子。床头在 +Y 靠墙。"""
    W, L = 1.44, 2.06
    a.B(-W / 2, W / 2, -L, -.03, .14, .24, OAK, b=.010)
    for x in SIDES:
        for y in (-L + .16, -.30):
            a.B(x * (W / 2 - .13) - .035, x * (W / 2 - .13) + .035, y - .035, y + .035, 0, .14, WAL, b=.008)
    a.B(-W / 2 - .02, W / 2 + .02, -.045, 0, .10, .78, OAK, b=.010)
    for k in range(8):
        x = -W / 2 + .10 + k * (W - .20) / 7
        a.B(x - .070, x + .070, -.062, -.043, .32, .74, "#CFA873", b=.005)
    a.puff(-W / 2 + .035, W / 2 - .035, -L + .04, -.06, .20, .44, "#F3EFE4", n=2, corner=.16)
    for s in SIDES:
        with a.at((s * .34, -.27, .43), 0, K.rot(-.32, 0, s * .05)):
            a.puff(-.29, .29, -.19, .19, 0, .13, "#F6F2E8" if s < 0 else "#DDE3DC", n=2, corner=.45)

    def fn(s, t):
        u = (s - .5) * 2
        x, y = .80 * u, -L - .02 + 1.50 * t
        e = np.clip((np.abs(u) - .86) / .14, 0, 1)
        z = .485 + .016 * np.sin(u * 5 + t * 6) + .012 * np.sin(t * 15 + u * 2) - .25 * e ** 1.3 - .30 * np.clip((.05 - t) / .05, 0, 1) ** 1.2
        k = np.clip((s - .62) / .38, 0, 1) * np.clip((t - .74) / .26, 0, 1)
        return np.stack([np.clip(x, -.755, .755) - .42 * k, y - .32 * k, np.maximum(z, .10) + .11 * np.sin(np.minimum(k * 2.3, pi))], 1)
    a.sheet(fn, 12, 12, "cl_stripe", (4, 4), fold=1.3)
    a.sheet(lambda s, t: fn(s, .02 + .30 * t) + A3(0, 0, .014) + np.stack([(s - .5) * .035, 0 * s, 0 * s], 1), 12, 4, "cl_check", (6, 2), fold=1.2)
    a.seat(-W / 2 - .02, -1.15, .46, -pi / 2)
    a.seat(W / 2 + .02, -1.15, .46, pi / 2)


@item("E", wall=1)
def Desk(a):
    """电脑桌椅：显示器、键盘、台灯、马克杯，墙边几本书。"""
    W, D = 1.20, .60
    a.B(-W / 2, W / 2, -D, 0, .70, .73, "#CFA873", b=.008)
    for s in SIDES:
        for p, q in (((s * .52, -D + .06, 0), (s * .52, -D + .06, .70)), ((s * .52, -.06, 0), (s * .52, -.06, .70)), ((s * .52, -D + .06, .04), (s * .52, -.06, .04))):
            a.bar(p, q, .032, .032, "#4A4C4C", "metal")
    a.bar((-.52, -.06, .60), (.52, -.06, .60), .025, .05, "#4A4C4C", "metal")
    a.B(-.31, .31, -.155, -.130, .86, 1.23, "#2C2E30", "paint", .006)
    a.front("pc", -.295, .295, .878, 1.215, -.1565, occ=.1)
    a.b(-.025, .025, -.13, -.11, .74, .95, "#8E9490", "metal")
    a.B(-.12, .12, -.20, -.05, .73, .742, "#8E9490", "metal", .004)
    a.b(-.22, .16, -.42, -.28, .731, .744, "#D9D6CC", "paint", "b")
    a.top("keys", -.22, .16, -.42, -.28, .7445)
    a.puff(.21, .27, -.40, -.30, .731, .758, "#EDEBE4", "paint", 1)
    cup(a, .42, -.40, .73, .040, .085, "#C98A6A", "#5A3A2A")
    a.turn([(.068, 0), (.064, .014), (.012, .020)], -.46, -.14, .73, "#E9E4D6", "metal", 12)
    a.tube([(-.46, -.14, .745), (-.50, -.12, 1.00), (-.36, -.24, 1.16)], .008, "#E9E4D6", "metal", 6)
    with a.at((-.35, -.255, 1.14), 0, K.rot(.35, -.25, 0)):
        a.turn([(.062, -.06), (.040, .02), (.012, .03), (.001, .032)], 0, 0, 0, "#E9E4D6", "paint", 12)
        a.orb(0, 0, -.040, .022, col="#FFF3CF", mat="lamp", n=7, m=5)
    books(a, .36, .58, .73, .23, -.18, .16, "books1", .62)
    chair(a, .0, -.74, pi, "#C49A66", "#8FA39B")


@item("E")
def PlantBig(a):
    """龟背竹似的大盆栽，1.5 m 高。"""
    a.turn([(.13, 0), (.175, .06), (.19, .26), (.205, .27), (.205, .31), (.175, .31), (.165, .27), (.001, .27)], 0, 0, 0, "#E3DCCB", "paint", 16)
    a.put(T.disc((0, 0, .275), .165, 12, "z"), "straw", "#6B4F3A", 0)
    r = a.rng
    for i in range(15):
        t, h = i * 2.39996, .42 + .066 * i
        q = .40 * (1 - i / 28) * r.uniform(.8, 1.1)
        p0, p1 = A3(.02 * cos(t), .02 * sin(t), .27), A3(q * cos(t), q * sin(t), h + .12)
        a.tube([p0, p0 * .45 + p1 * .55 + A3(-.05 * cos(t), -.05 * sin(t), .10), p1], [.009, .007, .005], "#6F8F55", "paint", 4)
        s = .26 * r.uniform(.8, 1.15) * (1 - i / 60)
        d = unit(A3(cos(t), sin(t), -.55 + r.normal(0, .15)))
        v = unit(np.cross(A3(0, 0, 1), d))
        n = np.cross(d, v)
        out = [(-.10, 0), (-.16, .22), (.06, .42), (.22, .40), (.18, .24), (.40, .36), (.56, .28), (.48, .14), (.74, .18), (1.0, 0)]
        E = [(x, y) for x, y in out] + [(x, -y) for x, y in out[-2:0:-1]]
        V = [p1 + s * (x * d + y * v + n * (-.35 * x * x - .30 * y * y)) for x, y in E] + [p1 + s * (.30 * d - n * .02)]
        m = len(E)
        c = LEAF[i % 4]
        a.put(K.Piece(V, [((k + 1) % m, k, m) for k in range(m)]), "plant", c, .05, k=np.r_[np.full(m, 1.04), .78], sway=.012, smooth=True, nrm=np.tile(unit(n + A3(0, 0, .6)), (m + 1, 1)))


@item("E", solid=0)
def PlantSmall(a):
    """窗台小盆栽三只，放在一只木托盘上。"""
    a.B(-.24, .24, -.08, .08, 0, .014, "#B98F5E", b=.004)
    pot(a, -.15, 0, .014, .055, .09, CLAY, .16, 16, size=.055)
    a.turn([(.038, 0), (.052, .05), (.048, .07), (.040, .07), (.001, .06)], .01, 0, .014, "#6F9FB0", "paint", 10)
    a.turn([(.030, .058), (.040, .085), (.036, .125), (.018, .145), (.001, .150)], .01, 0, .014, "#7E9C6E", "paint", 9, k=np.tile([1.0, .78, 1.0, .80, 1.0, .78, 1.0, .8, .9], 5))   # 仙人球
    flowers(a, .01, 0, .15, 2, .014, .020, ("#E9A5B6",), .018)
    a.turn([(.045, 0), (.050, .08), (.044, .08), (.040, .06), (.001, .06)], .16, 0, .014, "#E9E4D6", "paint", 10)
    blades(a, .16, 0, .07, 11, .19, .022, ("#7E9C5A", "#93AE6E", "#5C8650"), .75)


@item("E", solid=0)
def RugRound(a):
    """辫绳编的圆地毯 1.6 m。"""
    n = 40
    t = np.arange(n) * TAU / n
    q = 1 + .006 * np.sin(t * 5)
    a.put(K.Piece([(.80 * w * cos(u), .80 * w * sin(u), .014) for u, w in zip(t, q)] + [(0, 0, .014)], [(i, (i + 1) % n, n) for i in range(n)], None,
                  cuv("rug_round", np.array([p for i in range(n) for p in ((.5 + .49 * cos(t[i]), .5 + .49 * sin(t[i])), (.5 + .49 * cos(t[(i + 1) % n]), .5 + .49 * sin(t[(i + 1) % n])), (.5, .5))]))), "atlas", "#FFFFFF", 0)
    a.tube([(.80 * w * cos(u), .80 * w * sin(u), .008) for u, w in zip(np.r_[t, 0], np.r_[q, q[0]])], .011, "#C9A874", "cloth", 3, False)


@item("E", solid=0)
def RugStripe(a):
    """北欧织毯 2.0×1.4，两头流苏，一角微微翘。"""
    lift = lambda s, t: .035 * np.clip((s - .86) / .14, 0, 1) * np.clip((.16 - t) / .16, 0, 1)
    a.sheet(lambda s, t: np.stack([-.96 + 1.92 * s, -.70 + 1.40 * t, .010 + .003 * np.sin(s * 9) + lift(s, t)], 1), 12, 9, "cl_rug", (4, 3), fold=.5)
    for s in SIDES:
        for k in range(28):
            y = -.69 + 1.38 * (k + .5) / 28
            w = a.rng.normal(0, .006)
            a.put(K.Piece([(s * .955, y - .016, .011), (s * .955, y + .016, .011), (s * 1.02, y + .012 + w, .004), (s * 1.02, y - .012 + w, .004)], [(0, 3, 2, 1) if s > 0 else (0, 1, 2, 3)]).box_uv(), "cloth", "#EFE6D2", .03)


@item("E", hang=1, solid=0)
def ArtFuji(a):
    framed(a, "fuji_day", -.50, .50, -.66, 0, .036, "#8A6242", .045)
    a.tube([(-.20, -.004, -.01), (0, -.004, .035), (.20, -.004, -.01)], .002, "#8A7A62", "cloth", 3)


@item("E", hang=1, solid=0)
def ArtSet(a):
    for k, n in enumerate(("art_leaf", "art_hill", "art_moon")):
        x, z = -.40 + k * .40, [-.02, .0, -.035][k]
        with a.at((x, 0, z)):
            framed(a, n, -.155, .155, -.44, 0, .018, ["#C49A66", "#4A4746", "#C49A66"][k], .020)


@item("E", wall=1)
def CatTree(a):
    """猫爬架：剑麻柱、小屋、吊床，最上面蜷着一只三花猫。"""
    a.B(-.30, .30, -.50, 0, 0, .035, "#E0D6C2", "cloth", .010)
    for x, y, z0, z1 in ((-.20, -.12, .03, 1.32), (.20, -.38, .03, .62), (.18, -.10, .60, 1.02), (-.20, -.40, .03, .62)):
        a.tube([(x, y, z0), (x, y, z1)], .042, "#D3B684", "straw", 9)
    a.b(-.04, .26, -.30, -.02, .035, .33, "#CDBFA6", "cloth", "bf")                                 # 小屋
    t = np.linspace(pi, 0, 13)                                                                # 拱门洞：洞沿和外框一一对应连成片
    arc = [(.025, .035)] + [(.11 + .085 * cos(q), .16 + .085 * sin(q)) for q in t] + [(.195, .035)]
    out = [(-.04, .035)] + [(.11 + e * .15, min(.33, .16 + e * math.tan(q) * .15)) if abs(math.tan(q)) < 1.13 else (.11 + .17 / math.tan(q), .33) for q in t for e in [1 if cos(q) > 0 else -1]] + [(.26, .035)]
    m = len(arc)
    a.put(K.Piece([(u, -.30, z) for u, z in arc + out], [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]).box_uv(), "cloth", "#D9CCB4", 0)
    for e, u in ((-1, -.04), (1, .26)):                                                       # 上面两个外角
        k = [q for q in range(m) if abs(out[q][0] - u) < 1e-6 and out[q][1] < .33]
        k = max(k, key=lambda q: out[q][1])
        nb = k + 1 if e < 0 else k - 1
        P = [(*out[k][:1], -.30, out[k][1]), (out[nb][0], -.30, out[nb][1]), (u, -.30, .33)]
        a.put(K.Piece(P if e < 0 else P[::-1], [(0, 1, 2)]).box_uv(), "cloth", "#D9CCB4", 0)
    a.b(.02, .20, -.10, -.09, .04, .28, "#5A4A40", "cloth", "k", 0)
    for x0, x1, y0, y1, z in ((-.30, .30, -.50, -.02, .62), (-.32, .02, -.30, .0, 1.32), (.02, .32, -.24, 0, 1.00)):
        a.B(x0, x1, y0, y1, z, z + .035, "#E0D6C2", "cloth", .012)
    a.turn([(.135, .0), (.150, .05), (.140, .085), (.115, .085), (.105, .035), (.001, .030)], -.15, -.15, 1.355, "#CDBFA6", "cloth", 14)
    # 蜷着的猫
    a.puff(-.245, -.045, -.225, -.065, 1.385, 1.485, "#F3EBDC", n=2, corner=.5)
    a.orb(-.235, -.185, 1.462, .052, .050, .044, "#F3EBDC", "cloth", 8, 6)
    a.puff(-.130, -.040, -.200, -.080, 1.435, 1.492, "#D98A4A", n=1, corner=.45)
    a.orb(-.240, -.165, 1.490, .036, .030, .022, "#5A4A44", "cloth", 7, 5)
    for s, c in ((-1, "#5A4A44"), (1, "#D98A4A")):
        a.put(K.Piece([(-.235 + s * .040 - .016, -.180, 1.490), (-.235 + s * .040 + .016, -.180, 1.490), (-.235 + s * .040, -.170, 1.490), (-.235 + s * .046, -.182, 1.526)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]).box_uv(), "cloth", c, 0)
    a.tube([(-.05, -.10, 1.42), (-.03, -.20, 1.42), (-.12, -.262, 1.42), (-.21, -.262, 1.43)], [.018, .017, .015, .011], "#D98A4A", "cloth", 6)
    a.tube([(.24, -.20, 1.00), (.25, -.21, .80)], .002, "#C0533A", "cloth", 3)
    a.orb(.25, -.21, .78, .026, col="#C0533A", mat="cloth", n=7, m=5)


@item("E", wall=1)
def PianoUp(a):
    """立式钢琴：琴谱摊着，节拍器，小凳子。"""
    W, D = 1.48, .58
    c = "#5A3524"
    a.B(-W / 2 + .03, W / 2 - .03, -.32, 0, .04, 1.20, c, b=.008)
    a.B(-W / 2 + .01, W / 2 - .01, -.35, 0, 1.18, 1.215, "#6B4030", b=.010)
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .055))), -.36, 0, 0, 1.18, c, b=.010)
        a.B(*sorted((s * W / 2, s * (W / 2 - .060))), -D, -.30, .58, .78, c, b=.016)
        a.beam((s * (W / 2 - .035), -D + .06, .06), (s * (W / 2 - .035), -D + .06, .58), .060, .060, c, up=(0, -1, 0))
        a.B(*sorted((s * W / 2, s * (W / 2 - .07))), -D, -.02, 0, .07, c, b=.012)
    a.B(-W / 2 + .05, W / 2 - .05, -D + .01, -.30, .58, .655, c, b=.008)
    a.top("piano", -W / 2 + .085, W / 2 - .085, -D + .035, -.37, .673)
    a.b(-W / 2 + .085, W / 2 - .085, -D + .033, -.37, .655, .672, "#EFE8D8", "paint", "bk")
    a.b(-W / 2 + .06, W / 2 - .06, -.375, -.355, .672, .682, "#9A2F36", "cloth")
    for z0, z1 in ((.12, .54), (.80, 1.13)):
        a.B(-W / 2 + .12, W / 2 - .12, -.336, -.318, z0, z1, "#6B4030", b=.012)
    a.B(-.30, .30, -.40, -.345, .86, .875, "#6B4030", b=.004)
    a.pic("ledger", [(-.20, -.385, .876), (.20, -.385, .876), (.20, -.342, 1.10), (-.20, -.342, 1.10)])
    for k in (-1, 0, 1):
        a.b(k * .07 - .018, k * .07 + .018, -.42, -.32, .055, .068, BRASS, "metal")
    a.put(PG.loft([[(.50 + x * w, -.20 + y * w * .8, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((1.215, .055), (1.30, .040), (1.38, .022))]).box_uv(), "wood", "#A06C42", .01)
    a.bar((.50, -.243, 1.24), (.525, -.226, 1.40), .004, .003, BRASS, "metal")
    a.turn([(.04, 0), (.055, .05), (.03, .12), (.036, .14), (.028, .14)], -.50, -.18, 1.215, "#6F9FB0", "paint", 9)
    flowers(a, -.50, -.18, 1.33, 9, .08, .13, ("#F3EAD2", "#E9A5B6", "#E3B24C"), .034)
    a.B(-.29, .29, -1.08, -.76, .44, .47, c, b=.008)
    a.puff(-.285, .285, -1.075, -.765, .465, .525, "#8A3A44", n=2, corner=.30)
    for x in SIDES:
        for y in (-1.05, -.79):
            a.bar((x * .255, y, 0), (x * .255, y, .44), .036, .036, c)
    a.seat(0, -.92, .52, pi)


@item("E", wall=1)
def ShoeCabinet(a):
    """玄关鞋柜：百叶门，上面一盆花、钥匙盘，柜脚空出来放着几双鞋。"""
    W, D = 1.20, .36
    a.B(-W / 2, W / 2, -D, 0, .20, .92, "#D9BA8A", b=.006)
    a.B(-W / 2 - .01, W / 2 + .01, -D - .012, 0, .92, .945, "#CFA873", b=.006)
    for s in SIDES:
        a.b(*sorted((s * W / 2, s * (W / 2 - .025))), -D, 0, 0, .20, "#D9BA8A")
    a.b(-W / 2, W / 2, -.02, 0, 0, .20, "#8A6A48", skip="k")
    for k in range(3):
        x0 = -W / 2 + .008 + k * (W - .016) / 3
        x1 = x0 + (W - .016) / 3
        frame(a, x0 + .004, x1 - .004, .215, .912, -D - .006, .0355, .018, "#D2AE7A")
        for q in range(7):
            z = .285 + q * .085
            a.bar((x0 + .036, -D - .004, z), (x1 - .036, -D - .004, z), .012, .060, "#C9A36C", up=(0, -.35, 1), caps=False)
        a.orb(x1 - .026 if k != 1 else x0 + .026, -D - .022, .56, .010, col=BRASS, mat="metal", n=6, m=4)
    pot(a, -.36, -.18, .945, .085, .13, "#E9E4D6", .26, 13, flower="#E9A5B6")
    dish(a, .10, -.20, .945, .075, "#6F8FA8")
    a.tube([(.09, -.21, .958), (.13, -.18, .958)], .004, BRASS, n=4)
    a.turn([(.022, -.003), (.022, .003)], .07, -.215, .960, BRASS, "metal", 8)
    a.b(.36, .52, -.060, -.040, .945, 1.14, "#7F5A42", skip="f")
    a.front("fuji_day", .372, .508, .960, 1.125, -.0615, (.25, 0, .75, 1))
    for k, (x, c) in enumerate(((-.40, "#3F3B39"), (-.02, "#C0533A"), (.36, "#EDE8DA"))):    # 鞋
        for s in SIDES:
            u = x + s * .048
            a.puff(u - .040, u + .040, -.33, -.09, .0, .055, c, "paint", 1, .40)
            a.b(u - .034, u + .034, -.17, -.088, .045, .092, c, "paint", "b", 0)


@item("E", wall=1, solid=0)
def UmbrellaStand(a):
    """伞架：藤编筒里插着三把伞。"""
    a.turn([(.105, 0), (.125, .03), (.130, .45), (.138, .46), (.130, .475), (.118, .47), (.112, .06), (.001, .05)], 0, -.15, 0, "#C2A066", "weave", 14)
    for z in (.03, .44):
        a.turn([(.128, z - .012), (.139, z), (.128, z + .012)], 0, -.15, 0, "#8A6242", "wood", 14)
    for x, y, tx, ty, c, h in ((-.05, -.17, -.05, .02, "#C0533A", .86), (.05, -.18, .06, .03, "#3F5A78", .90), (.01, -.09, .0, .02, "#E3B24C", .82)):
        p0, p1 = A3(x, y, .06), A3(x + tx, y + ty, h - .16)
        a.tube([p0, p0 * .75 + p1 * .25, p0 * .25 + p1 * .75, p1], [.006, .030, .024, .008], c, "cloth", 8, k=np.tile([1.0, .72] * 4, 4))
        d = unit(p1 - p0)
        t = np.linspace(0, pi * 1.05, 5)
        a.tube([p1, p1 + d * .07] + [p1 + d * (.07 + .035 * sin(q)) + A3(.035 * (1 - cos(q)), 0, 0) for q in t[1:]], .009, "#7E5636", "wood", 6)


@item("E", wall=1)
def Washer(a):
    """洗衣机和洗手台：滚筒里转着衣服，镜子、小灯、一叠毛巾。"""
    a.rbox(-.72, -.12, -.60, 0, 0, .88, .025, "#F0F0EA", "paint", 2, .012)
    a.b(-.70, -.14, -.603, -.596, .75, .85, "#D9DDD9", "paint", "k")
    a.b(-.40, -.24, -.607, -.600, .775, .825, "#2E3236", "glass", "k")
    a.turn([(.028, 0), (.026, .020), (.001, .021)], -.60, -.603, .80, "#B9BFBC", "metal", 12, rot=(pi / 2, 0, 0))
    a.turn([(.215, 0), (.215, .018), (.180, .030), (.165, .012)], -.42, -.600, .42, "#C9CFCC", "metal", 22, rot=(pi / 2, 0, 0))
    a.put(T.disc((-.42, -.610, .42), .172, 20), "glass", "#5F7E8C", 0, occ=.2)
    for k, (x, z, c) in enumerate(((-.48, .36, "#D98A92"), (-.38, .34, "#E9E0CC"), (-.42, .42, "#6F8FA8"))):
        a.put(ball(.075, .012, .055, 8, 5).move(x, -.612, z), "cloth", c, 0, smooth=True)
    a.puff(-.62, -.34, -.42, -.14, .88, .95, "#E9E0CC", n=1)
    a.puff(-.61, -.35, -.41, -.15, .945, 1.01, "#8FA9B4", n=1)
    bottle(a, -.22, -.22, .88, .045, .25, "#4F8FB0", "#F3F0E7", 8)
    # 洗手台
    x0, x1 = -.06, .72
    a.b(x0, x1, -.48, 0, 0, .74, "#E6D2AE", "wood", "bkt")
    for i in range(2):
        drawer(a, x0 + i * .39, x0 + (i + 1) * .39, .08, .73, -.48, "#DDC296", "right" if i == 0 else "left", pc=STEEL)
    with a.at(((x0 + x1) / 2, 0, 0)):
        _counter(a, x1 - x0, -.52, 0, .74, .80, (-.26, .26, -.44, -.12), "#F3F2EC")
        _basin(a, -.26, .26, -.44, -.12, .799, .12, "#F0F1EC")
        _tap(a, 0, -.07, .80, .10, .13)
        a.b(-.36, .36, -.030, 0, 1.02, 1.80, "#E6D2AE", "wood", "k")
        a.b(-.335, .335, -.034, -.028, 1.05, 1.77, "#C9DBDA", "glass", "k")
        for q, w in ((-.18, .07), (-.06, .025)):
            a.put(K.Piece([(q, -.036, 1.12), (q + w, -.036, 1.12), (q + w + .22, -.036, 1.70), (q + .22, -.036, 1.70)], [(0, 1, 2, 3)]).box_uv(), "glass", "#EAF3F0", 0, occ=.1)
        a.b(-.22, .22, -.075, -.01, 1.83, 1.88, "#FBF3DC", "lamp")
        a.b(-.36, .36, -.12, -.02, .98, .995, "#E6D2AE")
        a.turn([(.028, 0), (.030, .075), (.025, .075), (.024, .02)], .26, -.07, .995, "#8FA9A8", "paint", 8)
        for k, c in enumerate(("#C0533A", "#4F7F9C")):
            a.tube([(.26, -.07, 1.01), (.25 + .03 * k, -.075, 1.15)], .004, c, "paint", 4)
        bottle(a, -.27, -.07, .995, .024, .11, "#E9C2C8", WHITE, 6)
    a.sheet(lambda s, t: np.stack([.735 + 0 * s - .004 * np.sin(s * 9), -.40 + .28 * s, .34 + .38 * t], 1), 4, 3, "cl_asa", (1, 1), flip=False)


@item("E", wall=1)
def Bathtub(a):
    """日式深浴缸：蓝马赛克贴边，木盖板推开一半，小木凳和木桶。"""
    W, D, H = 1.50, .78, .58
    x0, x1, y0, y1 = -W / 2, W / 2, -D, 0
    a.skin("TileBlue", [(x0, y0, 0), (x1, y0, 0), (x1, y0, H), (x0, y0, H)], (W, H))
    a.skin("TileBlue", [(x1, y0, 0), (x1, y1, 0), (x1, y1, H), (x1, y0, H)], (D, H))
    a.skin("TileBlue", [(x0, y1, 0), (x0, y0, 0), (x0, y0, H), (x0, y1, H)], (D, H))
    e = .10
    for q, wh in ((((x0, y0), (x1, y0), (x1 - e, y0 + e), (x0 + e, y0 + e)), 0), (((x1, y0), (x1, y1), (x1 - e, y1 - e), (x1 - e, y0 + e)), 0), (((x1, y1), (x0, y1), (x0 + e, y1 - e), (x1 - e, y1 - e)), 0), (((x0, y1), (x0, y0), (x0 + e, y0 + e), (x0 + e, y1 - e)), 0)):
        p = K.Piece([(*u, H) for u in q], [(0, 1, 2, 3)])
        p.uv = suv("TileBlue", np.array(q) + 5)
        a.put(p, "skin", "#FFFFFF", 0, occ=.3)
    V = lambda d, z: [(x0 + e + d, y0 + e + d, z), (x1 - e - d, y0 + e + d, z), (x1 - e - d, y1 - e - d, z), (x0 + e + d, y1 - e - d, z)]
    a.put(K.Piece(V(-.012, H + .002) + V(-.012, H + .022) + V(.012, H + .022) + V(.03, H - .13), [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4, 8 + (i + 1) % 4, 8 + i) for i in range(4)] + [(8 + i, 8 + (i + 1) % 4, 12 + (i + 1) % 4, 12 + i) for i in range(4)]).box_uv(), "paint", "#F3F2EC", 0, occ=.4)
    a.sheet(lambda s, t: np.stack([x0 + e + .02 + s * (W - 2 * e - .04), y0 + e + .02 + t * (D - 2 * e - .04), H - .10 + .006 * np.sin(s * 14 + t * 5)], 1), 8, 4, None, 1, (1.2, .5), "glass", "#9CCBCB", fold=1.5, occ=.2)
    for k in range(6):                                                                     # 木盖板
        a.B(x0 + .05 + k * .115, x0 + .155 + k * .115, y0 + .04, y1 - .04, H + .022, H + .044, ["#DDBE90", "#D3B080"][k % 2], b=.004)
    a.b(x0 + .05, x0 + .73, y0 + .14, y0 + .18, H + .044, H + .058, "#C9A36C")
    a.orb(.35, -.42, H - .07, .040, .030, .024, "#F0C24A", n=8, m=6)                              # 黄鸭子
    a.orb(.325, -.425, H - .035, .022, .020, .020, "#F0C24A", n=7, m=5)
    a.puff(.290, .308, -.434, -.416, H - .042, H - .032, "#E8833A", "paint", 1)
    a.tube([(.30, 0, .86), (.30, -.06, .86), (.30, -.16, .84), (.30, -.18, .78)], .014, STEEL, n=7)
    for s, c in ((-1, "#4F7F9C"), (1, "#C0533A")):
        a.turn([(.026, 0), (.022, .03), (.001, .032)], .30 + s * .09, 0, .86, c, "paint", 9, rot=(pi / 2, 0, 0))
    # 木桶、木凳
    a.turn([(.10, 0), (.125, .14), (.114, .14), (.095, .02), (.001, .02)], .55, -.98, 0, "#D3B080", "wood", 14)
    for z in (.035, .105):
        r_ = .10 + .025 * z / .14
        a.turn([(r_, z - .008), (r_ + .004, z), (r_ + .002, z + .008)], .55, -.98, 0, "#8A6A3E", "metal", 14)
    a.B(.02, .34, -1.10, -.88, .22, .245, "#DDBE90", b=.006)
    for s in SIDES:
        a.B(.18 + s * .125 - .012, .18 + s * .125 + .012, -1.08, -.90, 0, .22, "#D3B080", b=.005)
    a.seat(.18, -.99, .245, 0)


@item("E", wall=1)
def ToiletWc(a):
    """马桶：毛巾布套、水箱顶上带小水龙头，旁边一篮纸卷。"""
    c = "#F3F2EC"
    a.B(-.20, .20, -.19, 0, .36, .80, c, "paint", .024)
    a.B(-.21, .21, -.20, 0, .80, .83, c, "paint", .012)
    a.B(-.105, .105, -.30, -.01, 0, .38, c, "paint", .020)
    a.tube([(0, -.05, .83), (0, -.05, .91), (0, -.11, .915), (0, -.115, .89)], .010, STEEL, n=6)
    a.tube([(-.21, -.12, .70), (-.23, -.12, .70), (-.23, -.17, .69)], .008, STEEL, n=5)
    n = 18
    t = np.arange(n) * TAU / n
    egg = lambda w, l_, y, z: np.stack([w * np.sin(t), y - l_ * np.cos(t) * np.where(np.cos(t) > 0, 1.15, .85), np.full(n, z)], 1)
    a.put(PG.loft([egg(.115, .20, -.34, 0), egg(.105, .18, -.34, .10), egg(.15, .20, -.40, .28), egg(.185, .225, -.42, .37), egg(.19, .23, -.42, .395)]), "paint", c, .01, smooth=True)
    a.put(PG.loft([egg(.192, .232, -.42, .396), egg(.198, .238, -.42, .408), egg(.196, .236, -.42, .428)], caps=True), "paint", "#E9E7DE", 0, smooth=False)
    a.put(PG.loft([egg(.185, .225, -.42, .430), egg(.190, .230, -.42, .438), egg(.180, .220, -.42, .458)]), "cloth", "#C9A2A0", 0, smooth=False)
    a.b(-.15, .15, -.205, -.18, .39, .46, "#E9E7DE", "paint")
    a.b(-.16, .16, -.17, -.03, .831, .838, "#C9A2A0", "cloth", "b")
    a.turn([(.095, 0), (.115, .10), (.108, .10), (.09, .02), (.001, .02)], .36, -.16, 0, "#C2A066", "weave", 12)
    for x, y, z in ((.33, -.17, .02), (.38, -.14, .10)):
        a.turn([(.047, 0), (.050, .100), (.016, .104), (.016, .09)], x, y, z, "#F8F6EE", "cloth", 10)
    a.seat(0, -.42, .458)


# ============================================================================ F 富士吉田织物工坊
def _spool(a, x, y, z, col, s=1.0, n=7, rot=None):
    """锥形线轴：木芯露头，线一层层绕着。"""
    with a.at((x, y, z), 0, rot):
        a.turn([(.040 * s, .010 * s), (.027 * s, .102 * s), (.012 * s, .108 * s)], 0, 0, 0, col, "cloth", n, k=np.repeat([.86, 1.06, .9], n))
        a.turn([(.012 * s, .100 * s), (.010 * s, .128 * s)], 0, 0, 0, "#C9A36C", "wood", 4)


YARN = ("#C0432F", "#E3B24C", "#3F6390", "#6E9A56", "#8A5A86", "#EDE3CC", "#D98A5A", "#4F8F8C", "#D98A92", "#2F4766", "#A9BCCB", "#B5832F")


@item("F")
def Loom(a):
    """木框老织机：蓝白经线从后面的经轴过综片、筘，到前面卷成布；织工坐在 −Y 一侧。"""
    W, c = 1.50, "#8A6242"
    for s in SIDES:
        x = s * W / 2
        for y, h in ((-.62, .82), (-.05, 1.62), (.62, .95)):
            a.beam((x, y, 0), (x, y, h), .080, .080, c, up=(0, 1, 0), b=.010)
        a.beam((x, -.66, .16), (x, .66, .16), .060, .080, c)
        a.beam((x, -.66, .74), (x, .66, .74), .060, .080, c)
        a.beam((x, -.30, 1.55), (x, .30, 1.55), .060, .070, c)
    for y, z in ((-.05, 1.60), (.62, .20), (-.62, .30)):
        a.beam((-W / 2, y, z), (W / 2, y, z), .060, .075, c)
    for y, z, r_, col in ((.60, .82, .085, "#E4E6E0"), (-.60, .60, .070, "#3F6390")):              # 经轴、卷布轴
        a.tube([(-W / 2 - .06, y, z), (W / 2 + .06, y, z)], .032, "#A67C52", "wood", 8)
        a.sheet(lambda s, t: np.stack([-.60 + 1.20 * s, y - r_ * np.cos(t * TAU), z + r_ * np.sin(t * TAU)], 1), 4, 10, "cl_warp", (4, 2), fold=0)
        for s in SIDES:
            a.turn([(.13, -.012), (.13, .012), (.001, .013)], s * .63, y, z, "#A67C52", "wood", 12, rot=(0, s * pi / 2, 0))
    a.tube([(-W / 2, -.62, .80), (W / 2, -.62, .80)], .030, "#A67C52", "wood", 8)                      # 胸梁
    pts = [(.60, .905), (.30, .885), (-.02, .860), (-.30, .842), (-.62, .832), (-.655, .80), (-.66, .62)]
    for (y0, z0), (y1, z1), n in zip(pts[:-1], pts[1:], (2, 2, 2, 2, 1, 1)):
        woven = y0 <= -.29
        a.sheet(lambda s, t: np.stack([-.60 + 1.20 * s, y1 + (y0 - y1) * t, z1 + (z0 - z1) * t], 1), 4, 1, "cl_warp", (4, 1), fold=0, k=1.0 if woven else 1.08, occ=.3)
    for k, (y, dz) in enumerate(((.03, .03), (-.05, -.03))):                                           # 两片综
        for z in (1.12 + dz, .58 + dz):
            a.bar((-.64, y, z), (.64, y, z), .022, .034, "#A67C52")
        for i in range(20):
            x = -.60 + 1.20 * (i + .5) / 20
            a.put(K.Piece([(x - .006, y, .60 + dz), (x + .006, y, .60 + dz), (x + .006, y, 1.11 + dz), (x - .006, y, 1.11 + dz)], [(0, 1, 2, 3)]).box_uv(), "cloth", "#EDE6D2", .05)
        for x in (-.45, .45):
            a.tube([(x, y, 1.13 + dz), (x, -.05, 1.57)], .004, "#D9BE82", "cloth", 3)
    for z, h in ((1.00, .05), (.76, .06)):                                                           # 筘框
        a.beam((-.68, -.24, z), (.68, -.24, z), .040, h, "#96683F", b=.006)
    for i in range(30):
        x = -.60 + 1.20 * (i + .5) / 30
        a.put(K.Piece([(x - .005, -.24, .78), (x + .005, -.24, .78), (x + .005, -.24, .98), (x - .005, -.24, .98)], [(0, 1, 2, 3)]).box_uv(), "straw", "#C9A860", .04)
    for s in SIDES:
        a.bar((s * .66, -.24, .72), (s * .66, -.14, 1.55), .030, .040, "#96683F")
    a.put(PG.loft([[(x, -.42 + v * w, .868 + u * .016) for v, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for x, w in ((-.16, .003), (-.09, .024), (.05, .024), (.12, .003))]).box_uv(), "wood", "#C49A66", .02)     # 梭子
    a.tube([(-.07, -.42, .886), (.03, -.42, .886)], .012, "#3F6390", "cloth", 6)
    for x in (-.14, .14):
        a.beam((x, -.50, .05), (x, .10, .12), .090, .022, "#A67C52", b=.005)
    a.B(-.42, .42, -.98, -.74, .50, .535, "#A67C52", b=.008)
    for s in SIDES:
        a.B(s * .36 - .018, s * .36 + .018, -.96, -.76, 0, .50, "#8A6242", b=.006)
    a.puff(-.24, .24, -.97, -.75, .53, .565, "#3F5A78", n=1)
    a.seat(0, -.86, .56, pi)


@item("F", wall=1)
def SpoolRack(a):
    """彩线轴架：斜插着一排排线轴。"""
    W, H = 1.20, 1.66
    for s in SIDES:
        a.beam((s * (W / 2 - .02), -.34, 0), (s * (W / 2 - .02), -.06, H), .036, .050, "#A67C52", up=(0, -1, 0), b=.006)
        a.bar((s * (W / 2 - .02), -.02, 0), (s * (W / 2 - .02), -.05, H - .04), .034, .034, "#96683F")
        a.bar((s * (W / 2 - .02), -.33, .05), (s * (W / 2 - .02), -.02, .05), .030, .030, "#96683F")
    for r_ in range(5):
        z = .22 + r_ * .32
        y = -.34 + .28 * z / H
        a.bar((-W / 2, y, z), (W / 2, y, z), .022, .050, "#B98F5E", up=(0, -.2, 1))
        for i in range(6):
            x = -W / 2 + .14 + i * .184
            _spool(a, x, y - .012, z + .010, YARN[(i + r_ * 5) % 12] if r_ != 2 else YARN[[2, 10, 5, 2, 10, 5][i]], 1.7, 6, K.rot(.62, 0, 0))
    a.b(-.40, .10, -.30, -.04, .02, .16, "#C2A066", "weave", "t")
    for k in range(5):
        a.orb(-.33 + k * .09, -.17 + .05 * (k % 2), .155, .058, .055, .050, YARN[(k * 3 + 1) % 12], "cloth", 7, 4)


@item("F", wall=1)
def FabricShelf(a):
    """布卷架：一卷卷本地条布、绣布、素布，下面叠着布料。"""
    W, D, H = 1.40, .50, 1.75
    for s in SIDES:
        for y in (-D + .03, -.03):
            a.beam((s * (W / 2 - .03), y, 0), (s * (W / 2 - .03), y, H), .050, .050, "#8A6242", up=(0, 1, 0), b=.006)
    zs = (.10, .56, 1.02, 1.46)
    for z in zs:
        a.B(-W / 2, W / 2, -D, 0, z - .025, z, "#A67C52", b=.006)
    r = a.rng
    plain = ("#3F6390", "#C98A6A", "#EDE3CC", "#6E8F62", "#8A4A56", "#D9A441", "#7F9DB4", "#4A4746")
    pat = ("cl_warp", "cl_flower", "cl_kasuri", "cl_asa", "cl_kara", "cl_futon", "cl_check")
    j = 0
    for lv, z in enumerate(zs[1:]):
        n = 9
        for i in range(n + (n - 1 if lv < 2 else 0)):
            row = i >= n
            x = -W / 2 + .115 + (i - n * row) * .146 + .073 * row
            zz, rr = z + .072 + row * .126, .070
            j += 1
            if j % 5 in (1, 3):
                c = pat[(j * 3) % 7]
                a.sheet(lambda s, q: np.stack([x + rr * np.cos(q * TAU), -.03 - (D - .06) * (1 - s), zz + rr * np.sin(q * TAU)], 1), 1, 8, c, (1, 1), fold=0)
            else:
                c = plain[j % 8]
                a.turn([(rr, 0), (rr, D - .06)], x, -.03, zz, c, "cloth", 7, rot=(pi / 2, 0, 0))
            a.put(T.disc((x, -D + .029, zz), rr, 8), "cloth", K.srgb("#EDE3CC") if j % 5 in (1, 3) else K.srgb(plain[j % 8]) * .82, 0)
            a.put(T.disc((x, -D + .027, zz), .020, 5), "wood", "#8A6242", 0)
    for i, (x, m) in enumerate(((-.45, 5), (0, 4), (.44, 6))):                                            # 叠好的布
        for k in range(m):
            a.b(x - .19, x + .19, -D + .04, -.05, .10 + k * .055, .15 + k * .055, plain[(i * 3 + k * 5) % 8], "cloth", "bk")


@item("F")
def DressForm(a):
    """人台：披着刚织好的条布，脖子上挂着软尺。"""
    for k in range(3):
        t = k * TAU / 3 + .4
        a.tube([(0, 0, .14), (.14 * cos(t), .14 * sin(t), .10), (.23 * cos(t), .23 * sin(t), 0)], [.018, .016, .012], "#6E4A32", "wood", 6)
    a.tube([(0, 0, .10), (0, 0, .80)], .017, "#6E4A32", "wood", 8)
    pr = [(.02, .74), (.150, .76), (.172, .86), (.160, .96), (.122, 1.08), (.140, 1.20), (.162, 1.28), (.150, 1.38), (.105, 1.45), (.050, 1.475), (.046, 1.54), (.001, 1.545)]
    a.turn(pr, 0, 0, 0, "#DCCBA8", "cloth", 14, sq=.72)
    a.turn([(.050, 1.535), (.030, 1.555), (.014, 1.575), (.018, 1.60), (.001, 1.61)], 0, 0, 0, "#6E4A32", "wood", 10, sq=.8)
    z_, r_ = np.array([p[1] for p in pr[1:10]]), np.array([p[0] for p in pr[1:10]])

    def fn(s, t):
        """斜披的布：从左肩绕过前胸到右腰，再垂下来。"""
        z = 1.47 - .98 * t - .10 * s * (1 - t)
        ang = -pi * .98 + s * pi * 1.02
        q = np.interp(z, z_, r_, left=.185) + .014 + np.where(z < .86, .030 * np.sin(s * 22 + 1) * np.clip((.86 - z) * 4, 0, 1) + .07 * np.clip(.86 - z, 0, 1), 0)
        return np.stack([q * np.cos(ang), q * .74 * np.sin(ang), z], 1)
    a.sheet(fn, 15, 12, "cl_warp", (5, 6), fold=1.0, sway=.012 * np.repeat(np.linspace(0, 1, 13), 16))
    a.tube([(-.062, .02, 1.46), (-.075, -.085, 1.36), (-.070, -.125, 1.18)], .0055, "#E9C44C", "cloth", 4)
    a.tube([(.062, .02, 1.46), (.078, -.090, 1.34), (.072, -.128, 1.08)], .0055, "#E9C44C", "cloth", 4)


# ============================================================================ G 登山民宿
def _tuck(a, x0, x1, y0, y1, z, cell_, rep, nu, nv, head=1):
    """铺在窄床上的毯子：两边垂下，床头翻出一道白边。"""
    def fn(s, t):
        u = (s - .5) * 2
        e = np.clip((np.abs(u) - .88) / .12, 0, 1)
        return np.stack([x0 + (x1 - x0) * t, (y0 + y1) / 2 + (y1 - y0) / 2 * np.clip(u * 1.06, -1.015, 1.015), z + .010 * np.sin(u * 5 + t * 7) + .010 * np.sin(t * 17) - .13 * e], 1)
    a.sheet(fn, nu, nv, cell_, rep, fold=1.2, flip=True)


@item("G", wall=1)
def BunkBed(a):
    """上下铺：松木粗料、格子毯、爬梯，下铺床头一盏小灯。长边靠墙。"""
    L, D, H = 2.04, .98, 1.72
    c = "#CFA268"
    for x in SIDES:
        for y in (-D + .04, -.04):
            a.beam((x * (L / 2 - .04), y, 0), (x * (L / 2 - .04), y, H), .080, .080, c, up=(0, 1, 0), b=.012)
        for z in (.34, .58, 1.22, 1.46, 1.64):
            a.bar((x * (L / 2 - .04), -D + .08, z), (x * (L / 2 - .04), -.08, z), .030, .090, c, wear=.5)
    for z in (.30, 1.22):
        for y in (-D + .04, -.04):
            a.beam((-L / 2 + .08, y, z), (L / 2 - .08, y, z), .035, .130, c, b=.008)
        a.puff(-L / 2 + .09, L / 2 - .09, -D + .06, -.05, z + .02, z + .17, "#F1EBDD", n=2, corner=.18)
        k = z > 1
        _tuck(a, -L / 2 + .10, L / 2 - .62, -D + .05, -.05, z + .185, "cl_check" if k else "cl_kasuri", (4, 5), 8, 10)
        a.puff(L / 2 - .52, L / 2 - .13, -D + .16, -.16, z + .16, z + .27, "#F6F2E8", n=2, corner=.45)
        if not k:
            a.seat(-.35, -.70, z + .19)
    for z in (1.44, 1.60):
        a.beam((-L / 2 + .08, -D + .04, z), (.42, -D + .04, z), .028, .070, c, b=.006)
    for x in (.50, .88):
        a.beam((x, -D - .10, 0), (x, -D + .00, 1.72), .040, .060, c, up=(1, 0, 0), b=.008)
    for k in range(5):
        z = .28 + k * .29
        a.beam((.50, -D - .10 + .10 * z / 1.72, z), (.88, -D - .10 + .10 * z / 1.72, z), .050, .032, "#D9B07A", b=.006)
    a.b(L / 2 - .30, L / 2 - .20, -.075, -.03, .98, 1.08, "#FBEFD2", "lamp")


@item("G", hang=1, solid=0)
def GearWall(a):
    """挂满装备的木条：登山包、盘好的绳、手杖、斗笠、头灯和一张地图。"""
    for z in (-.03, -.66):
        a.B(-.80, .80, -.028, 0, z - .07, z + .03, "#A67C52", b=.007)
    for x in (-.64, -.24, .06, .30, .62):
        a.tube([(x, -.02, -.04), (x, -.09, -.028)], .010, "#5A3E2C", "wood", 6)
    # 背包
    with a.at((-.56, -.03, -.66), 0):
        a.puff(-.17, .17, -.24, 0, 0, .50, "#4F7F86", n=2, corner=.28)
        a.puff(-.175, .175, -.255, .005, .43, .58, "#3F6C73", n=2, corner=.40)
        a.puff(-.12, .12, -.31, -.20, .05, .25, "#5B8E95", n=1, corner=.30)
        for s in SIDES:
            a.b(s * .09 - .012, s * .09 + .012, -.268, -.245, .28, .56, "#C98A4A", "paint", "k")
            a.b(s * .09 - .018, s * .09 + .018, -.276, -.260, .37, .40, STEEL, "metal")
            a.puff(*sorted((s * .16, s * .215)), -.19, -.06, .06, .24, "#3F6C73", n=1)
        a.tube([(-.19, -.12, -.045), (.19, -.12, -.045)], .062, "#D8743F", "cloth", 9)
        a.tube([(-.03, -.02, .57), (0, -.03, .635), (.03, -.02, .57)], .008, "#3F6C73", "cloth", 4)
    for k in range(2):                                                                              # 绳
        t = np.linspace(0, TAU, 12)
        a.tube(np.stack([-.24 + (.085 + .008 * (k % 2)) * np.cos(t), 0 * t - .050 - .016 * k, -.20 + (.150 + .010 * k) * np.sin(t)], 1), .0095, "#D8643F" if k % 2 else "#E08A5A", "cloth", 4, False)
    a.turn([(.045, -.030), (.050, 0), (.045, .030)], -.24, -.072, -.20, "#D8643F", "cloth", 8, sq=.8, rot=(0, 0, 0))
    for x, tx, c in ((.02, .03, "#A6825A"), (.09, -.02, "#8A6242")):                                     # 手杖
        a.tube([(x, -.045, -.02), (x + tx, -.050, -1.22)], [.014, .011], c, "wood", 7)
        a.orb(x, -.045, -.008, .022, .020, .018, "#6E4A32", "wood", 7, 5)
        a.turn([(.016, 0), (.012, .035)], x + tx, -.05, -1.255, IRON, "metal", 6)
        for q in range(2):
            a.b(x + tx * (.3 + q * .1) - .015, x + tx * (.3 + q * .1) + .015, -.064, -.036, -.42 - q * .11, -.40 - q * .11, "#5A3E2C", "paint", "tb")        # 烙印
    with a.at((.38, -.075, -.30), 0, K.rot(pi / 2 - .12, 0, 0)):
        a.turn([(.215, 0), (.15, .055), (.07, .105), (.001, .135)], 0, 0, 0, "#DDBF82", "weave", 16)
        a.turn([(.216, -.006), (.224, .002), (.212, .008)], 0, 0, 0, "#A88850", "weave", 16)
    a.b(.24, .76, -.010, 0, -1.10, -.72, "#EFE6D0", "paint", "k", 0)
    a.front("map", .25, .75, -1.09, -.73, -.0115)
    a.tube([(.62, -.075, -.04), (.55, -.06, -.16), (.62, -.05, -.24), (.69, -.06, -.16), (.62, -.075, -.04)], .009, "#3F3B39", "cloth", 4, False)       # 头灯
    a.turn([(.026, 0), (.030, .02), (.024, .024), (.001, .022)], .62, -.055, -.24, "#D8D4C8", "metal", 9, rot=(pi / 2, 0, 0))
    a.turn([(.032, 0), (.036, .02), (.036, .20), (.018, .235), (.020, .26), (.001, .262)], .16, -.05, -.98, "#C0533A", "metal", 9)      # 水壶
    a.tube([(.16, -.05, -.73), (.16, -.04, -.68)], .004, IRON, n=3)


@item("G")
def GuestDesk(a):
    """小前台：按铃、登记本、明信片架，后面一排钥匙。"""
    W, D = 1.40, .56
    a.b(-W / 2 + .03, W / 2 - .03, -D / 2 + .04, D / 2 - .06, 0, 1.00, "#9A6E48", skip="bt")
    for k in range(10):
        x = -W / 2 + .03 + (k + .5) * (W - .06) / 10
        a.slab(x - (W - .06) / 20 + .002, x + (W - .06) / 20 - .002, -D / 2 + .022, -D / 2 + .04, .08, .96, ["#B98F5E", "#AE8454", "#C49A66"][k % 3], b=.005)
    a.B(-W / 2, W / 2, -D / 2, D / 2, 1.00, 1.045, "#8A5C3C", b=.012)
    a.b(-W / 2 + .02, W / 2 - .02, -D / 2 + .010, -D / 2 + .04, 0, .08, "#5A3E2C", skip="bk")
    z = 1.045
    a.turn([(.045, 0), (.045, .008), (.038, .012), (.030, .030), (.010, .038), (.006, .046), (.001, .048)], -.22, -.14, z, BRASS, "metal", 12)
    a.b(-.10, .26, -.20, .04, z, z + .012, "#6B4430", "paint", "b")
    a.top("ledger", -.09, .25, -.19, .03, z + .013)
    a.tube([(.14, -.17, z + .020), (.27, -.10, z + .022)], .005, "#2F2D2E", "paint", 5)
    # 明信片架：两面斜板
    for k, yy in enumerate((-.10, -.02, .06)):
        z0 = z + .02 + k * .10
        a.pic("post_card", [(-.62, yy, z0), (-.34, yy, z0), (-.34, yy + .035, z0 + .115), (-.62, yy + .035, z0 + .115)], (0, k / 3, 1, k / 3 + .333))
        a.b(-.63, -.33, yy - .012, yy + .002, z0 - .012, z0 + .018, "#B98F5E")
    for s in (-.635, -.325):
        a.put(K.Piece([(s, -.12, z), (s, .12, z), (s, .12, z + .34), (s, .08, z + .34)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "wood", "#B98F5E", 0)
    a.turn([(.07, 0), (.065, .012), (.014, .022), (.012, .18)], .50, .05, z, BRASS, "metal", 12)          # 台灯
    a.turn([(.125, .16), (.085, .29)], .50, .05, z, "#FBEFD2", "lamp", 16)
    pot(a, .36, .16, z, .045, .07, CLAY, .12, 9, size=.055)
    a.front("post_hike", -.16, .16, .30, .77, -D / 2 + .020)
    for s in SIDES:
        a.bar((s * .55, D / 2 - .05, z), (s * .55, D / 2 - .05, z + .62), .030, .030, "#8A5C3C")
    a.B(-.58, .58, D / 2 - .065, D / 2 - .035, z + .38, z + .62, "#A67C52", b=.006)
    for i in range(8):
        x, zz = -.49 + i * .14, z + .56
        a.orb(x, D / 2 - .072, zz, .006, col=BRASS, mat="metal", n=5, m=3)
        a.b(x - .015, x + .015, D / 2 - .076, D / 2 - .068, zz - .085, zz - .035, ["#C0533A", "#E3B24C", "#4F7F86", "#EDE3CC"][i % 4], "paint", "k")
        a.b(x - .003, x + .003, D / 2 - .075, D / 2 - .069, zz - .13, zz - .085, BRASS, "metal", "k")


@item("G", wall=1)
def WoodStove(a):
    """铸铁柴炉：玻璃门里红通通的，烟囱直上天花板，旁边一筐劈柴。"""
    y, c = -.42, "#45413F"
    a.B(-.42, .52, -.84, 0, 0, .035, "#9A8F80", "paint", .010)
    for x in SIDES:
        for v in (-.60, -.24):
            a.bar((x * .20, v, .035), (x * .17, v, .15), .040, .040, c, "metal")
    a.B(-.26, .26, -.66, -.18, .14, .68, c, "metal", .020)
    a.B(-.29, .29, -.69, -.15, .68, .715, "#524D4A", "metal", .010)
    a.B(-.20, .20, -.685, -.655, .23, .62, "#524D4A", "metal", .010)
    a.b(-.145, .145, -.690, -.684, .29, .56, "#F0843F", "lamp", "k")
    for k, (x, h, col) in enumerate(((-.07, .17, "#FBD07A"), (.03, .21, "#F9BE5E"), (.09, .13, "#FBD07A"))):
        a.put(K.Piece([(x - .045, -.6915, .30), (x + .045, -.6915, .30), (x + .012, -.6915, .30 + h)], [(0, 1, 2)]).box_uv(), "lamp", col, 0)
    a.b(-.145, .145, -.695, -.689, .422, .432, c, "metal", "k")
    a.b(-.006, .006, -.695, -.689, .29, .56, c, "metal", "k")
    a.tube([(.175, -.69, .40), (.175, -.72, .41), (.175, -.72, .46)], .009, BRASS, n=5)
    a.b(-.12, .12, -.690, -.655, .175, .205, "#524D4A", "metal")
    a.tube([(0, y + .06, .71), (0, y + .06, 2.40)], .065, "#4A4643", "metal", 12, False)
    for z in (.74, 1.38, 2.02):
        a.turn([(.066, z - .018), (.074, z), (.066, z + .018)], 0, y + .06, 0, "#5A5552", "metal", 12)
    a.turn([(.12, 2.37), (.12, 2.40)], 0, y + .06, 0, "#5A5552", "metal", 14)
    kettle(a, -.15, -.52, .715, .85, "#C0533A", "paint")
    a.turn([(.15, 0), (.18, .20), (.186, .205), (.178, .215), (.145, .03)], .74, -.30, 0, "#B08A50", "weave", 14)
    r = a.rng
    for k in range(9):                                                                              # 劈柴：三角截面、浅色劈面
        t, q = k * 2.4, .10 * math.sqrt((k + .5) / 9)
        p0, p1 = A3(.74 + q * cos(t), -.30 + q * sin(t), .04), A3(.74 + q * 1.5 * cos(t), -.30 + q * 1.5 * sin(t), .34 + r.uniform(0, .09))
        a.put(K.tube([p0, p1], .040, 3), "wood", ["#D9B482", "#8A6A4A", "#C49A66"][k % 3], .05)


@item("G")
def BenchLong(a):
    """长木凳，铺着一条织花长垫。"""
    a.B(-.80, .80, -.17, .17, .385, .425, "#B08455", b=.012)
    for s in SIDES:
        for y in SIDES:
            a.beam((s * .64, y * .10, .385), (s * .70, y * .15, 0), .055, .040, "#9A6E48", b=.008, up=(1, 0, 0))
        a.beam((s * .665, -.13, .17), (s * .665, .13, .17), .030, .045, "#9A6E48", b=.005)
    a.beam((-.665, 0, .17), (.665, 0, .17), .026, .050, "#9A6E48", b=.005)
    a.sheet(lambda s, t: np.stack([-.72 + 1.44 * s, -.185 + .37 * t, .438 + .010 * np.sin(np.pi * t) + .004 * np.sin(s * 20) - .045 * np.clip((np.abs(t - .5) - .45) / .05, 0, 1)], 1), 12, 6, "cl_rug", (6, 1), fold=1)
    for k in (-.48, 0, .48):
        a.seat(k, 0, .44)


# ============================================================================ H 店铺
@item("H")
def CounterBar(a):
    """食堂吧台：厚木台面、竖条木裙板、酱油瓶筷子筒，前面四只红垫高凳。"""
    W = 2.60
    a.b(-W / 2 + .04, W / 2 - .04, -.10, .30, 0, .98, "#7E5638", skip="bt")
    for k in range(11):
        x = -W / 2 + .04 + (k + .5) * (W - .08) / 11
        a.slab(x - .112, x + .112, -.118, -.10, .10, .96, ["#A8764A", "#9C6B42", "#B07E52"][k % 3], b=.006)
    a.b(-W / 2 + .05, W / 2 - .05, -.112, -.09, 0, .10, "#4A3426", skip="bk")
    a.B(-W / 2, W / 2, -.26, .32, .98, 1.035, "#C99B66", b=.014)
    a.B(-W / 2 + .03, W / 2 - .03, .10, .30, 1.035, 1.16, "#A8764A", b=.008)
    a.tube([(-W / 2 + .10, -.20, .22), (W / 2 - .10, -.20, .22)], .020, BRASS, n=7)
    for s in SIDES:
        a.bar((s * (W / 2 - .20), -.20, .22), (s * (W / 2 - .20), -.10, .26), .016, .016, BRASS, "metal")
    for k, x in enumerate((-.80, .62)):
        z = 1.035
        a.turn([(.036, 0), (.038, .10), (.032, .10), (.030, .03)], x, .03, z, ["#5F7F8C", "#8A5936", "#7E9C5A"][k], "paint", 8)
        for q in range(4):
            a.bar((x - .012 + .008 * q, .03, z + .04), (x - .022 + .014 * q, .025 + .008 * (q % 2), z + .19), .005, .005, "#D9B482")
        bottle(a, x + .10, .04, z, .026, .13, "#4A2E22", "#C0432F", 6)
        a.turn([(.022, 0), (.026, .05), (.016, .065), (.014, .08)], x + .165, .045, z, "#C0432F", "paint", 7)
        a.b(x - .19, x - .08, .055, .066, z, z + .15, "#8A5936", skip="b")
        a.front("menu", x - .184, x - .086, z + .008, z + .142, .0535, (k * .25, .3, k * .25 + .25, 1))
    bowl(a, -.46, -.10, 1.035, .092, .080, "#38557A", "#E3C98A", .004)                               # 一碗吉田乌冬
    for q in range(3):
        a.b(-.49 + q * .028, -.47 + q * .028, -.13, -.07, 1.107, 1.115, ["#7E9C4E", "#8A5A3C", "#D9683F"][q], "paint", "b")
    for k in range(3):
        a.turn([(.045, 0), (.088, .050), (.070, .046)], 1.12, .20, 1.16 + k * .024, "#E9ECE6", "paint", 9)
    for x in (-.96, -.32, .32, .96):
        stool(a, x, -.62, .70, "#7E5638", "#B5432F", .165, True, 10)
        a.marks[-1] = ("seat", (x, -.62, .71), pi)


@item("H")
def TableShop(a):
    """两人桌椅：格子桌布、调料盘、立着的菜单。"""
    a.B(-.38, .38, -.36, .36, .69, .72, "#A8764A", b=.010)
    a.sheet(lambda s, t: np.stack([-.40 + .80 * s, -.38 + .76 * t, .7225 - .15 * np.clip((np.maximum(np.abs(s - .5) * 2, np.abs(t - .5) * 2) - .955) / .045, 0, 1)], 1), 8, 8, "cl_check", (4, 4), fold=.4)
    a.turn([(.21, 0), (.20, .02), (.035, .05), (.030, .66), (.10, .69)], 0, 0, 0, "#4A4746", "metal", 12)
    a.B(-.10, .10, .12, .26, .725, .738, "#8A5936", b=.004)
    bottle(a, -.05, .19, .738, .024, .13, "#4A2E22", "#C0432F", 6)
    a.turn([(.022, 0), (.024, .06), (.012, .07)], .02, .19, .738, "#F3F0E7", "paint", 7)
    a.b(.05, .09, .15, .23, .738, .80, "#F3F0E7", "paint", "b")
    a.b(.12, .235, .20, .21, .725, .90, "#8A5936", skip="b")
    a.front("menu", .126, .229, .735, .892, .1985, (0, .3, .25, 1))
    for y, yaw in ((-.62, pi), (.62, 0)):
        chair(a, 0, y, yaw, "#8A5936", "#B5432F")
    for y, c in ((-.18, "#CFE0E2"), (.02, "#CFE0E2")):
        a.turn([(.026, 0), (.032, .085), (.024, .05)], -.22 if y < 0 else .24, y, .725, c, "glass", 8)


def _spines(a, W, y, z, back, k):
    cells = ("books1", "books3", "books2", "books1")
    books(a, -W / 2 + .03, .02, z, .25, y, .24, cells[k % 4], (k * .13) % .4, back)
    books(a, .03, W / 2 - .03, z, .24, y, .24, cells[(k + 1) % 4], (k * .17) % .4, back)


@item("H")
def ShelfBooks(a):
    """书店双面书架：两面都是书脊，中间一层平摊封面，侧板贴着海报。"""
    W, D, H = 1.60, .60, 1.62
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .028))), -D / 2, D / 2, 0, H, "#B98F5E", b=.008)
    a.b(-W / 2 + .02, W / 2 - .02, -.008, .008, .08, H, "#8A6242", skip="b")
    a.B(-W / 2 - .02, W / 2 + .02, -D / 2 - .02, D / 2 + .02, H, H + .03, "#A67C52", b=.008)
    a.b(-W / 2 + .02, W / 2 - .02, -D / 2 + .03, D / 2 - .03, 0, .08, "#6E4A32", skip="b")
    for k, z in enumerate((.08, .46, .84, 1.22)):
        a.B(-W / 2 + .025, W / 2 - .025, -D / 2 + .01, D / 2 - .01, z, z + .025, "#C49A66", b=.005)
        if k != 2:
            _spines(a, W, -D / 2 + .035, z + .025, False, k)
            _spines(a, W, D / 2 - .035, z + .025, True, k + 2)
        else:
            for sg in SIDES:                                                                  # 斜摊着的封面
                for i in range(4):
                    x0 = -W / 2 + .08 + i * .37
                    P = [(x0, sg * (D / 2 - .03), z + .030), (x0 + .30, sg * (D / 2 - .03), z + .030), (x0 + .30, sg * .10, z + .30), (x0, sg * .10, z + .30)]
                    P = P if sg < 0 else [P[1], P[0], P[3], P[2]]
                    a.pic("covers", P, ((i % 4) * .25, .5 * (sg > 0), (i % 4) * .25 + .25, .5 * (sg > 0) + .5))
                    a.b(x0, x0 + .30, *sorted((sg * (D / 2 - .025), sg * (D / 2 - .045))), z + .02, z + .045, "#A67C52")
    with a.at((W / 2 + .001, 0, 0), pi / 2):
        a.front("post_fire", -.17, .17, .86, 1.36, -.002)
    with a.at((-W / 2 - .001, 0, 0), -pi / 2):
        a.front("post_hike", -.17, .17, .86, 1.36, -.002)
    for k in range(4):
        a.b(-.60, -.38, -.12, .05, H + .03 + k * .028, H + .056 + k * .028, ["#3F6C82", "#EDE3CC", "#C0533A", "#7E9C5A"][k], "paint", "b")
    pot(a, .50, 0, H + .03, .06, .09, CLAY, .16, 11, size=.07)


@item("H", wall=1)
def ShelfGoods(a):
    """杂货货架：罐头、袋装点心、洗衣粉，最下层一筐筐的菜。"""
    W, D, H = 1.30, .52, 1.62
    for s in SIDES:
        for y in (-D + .10, -.02):
            a.bar((s * (W / 2 - .02), y, 0), (s * (W / 2 - .02), y, H), .035, .035, "#8FA9A8", "paint")
    a.b(-W / 2, W / 2, -.012, 0, .40, H, "#C9D3CE", "paint", "k")
    for k, z in enumerate((.42, .82, 1.22)):
        a.B(-W / 2, W / 2, -D + .08, -.01, z - .022, z, "#C49A66", b=.005)
        a.b(-W / 2, W / 2, -D + .072, -D + .082, z - .030, z + .016, "#F3EAD2", "paint", "k")
        for q in range(4):
            a.b(-.56 + q * .32, -.46 + q * .32, -D + .068, -D + .074, z - .026, z + .012, ["#C0432F", "#E3B24C"][q % 2], "paint", "k")
        a.b(-W / 2 + .03, W / 2 - .03, -D + .17, -.02, z, z + .20, "#7A5A40", "paint", "bfk")
        a.front("goods", -W / 2 + .03, W / 2 - .03, z, z + .33, -D + .168, ((0, .5, 1, 1) if k % 2 else (0, 0, 1, .5)), occ=.5)
        x = -W / 2 + .07                                                                       # 前排摆几件真的
        while x < W / 2 - .12:
            q = int(a.rng.integers(3))
            c = ["#C9583F", "#E3B24C", "#5C8F86", "#F1EADA", "#7E9C5A", "#54788C", "#D98C5F"][int(a.rng.integers(7))]
            if q == 0:
                a.turn([(.036, 0), (.036, .11), (.001, .112)], x + .04, -D + .125, z, c, "paint", 8)
                a.turn([(.0365, .030), (.0365, .080)], x + .04, -D + .125, z, "#F6EFDD", "paint", 8)
                x += .095
            else:
                w, h = (.10, .17) if q == 1 else (.15, .11)
                a.b(x, x + w, -D + .092, -D + .15, z, z + h, c, "paint", "b")
                a.b(x + .02, x + w - .02, -D + .089, -D + .093, z + h * .35, z + h * .75, "#F6EFDD", "paint", "k")
                x += w + (.22 if q == 2 else .02)
    for i, (x, c, sz) in enumerate(((-.43, ("#C9583F", "#D9683F"), .042), (0, ("#C9A36C", "#B98F5E"), .046), (.43, ("#7FA24A", "#93B45C"), .050))):
        a.b(x - .195, x + .195, -D, -.10, .10, .28, "#C49A66", "weave", "tb")
        a.b(x - .185, x + .185, -D + .01, -.11, .20, .24, "#5A4030", "paint", "bfklr")
        for k in range(7):
            a.orb(x - .125 + (k % 3) * .125 + .06 * (k // 3 % 2), -D + .09 + (k // 3) * .12, .262, sz * 1.3, sz * 1.25, sz, c[k % 2], n=5, m=4)
    a.b(-W / 2, W / 2, -D + .02, -.05, .07, .10, "#8A6242")


@item("H")
def FlowerStand(a):
    """花店阶梯花架：三层木阶，十二桶花。"""
    W = 1.60
    for k, (y0, y1, z) in enumerate(((-.50, -.18, .16), (-.18, .14, .42), (.14, .46, .68))):
        a.B(-W / 2, W / 2, y0, y1, z - .03, z, "#C9A676", b=.008)
        a.b(-W / 2 + .02, W / 2 - .02, y0 + .02, y0 + .035, z - (.13 if k == 0 else .26), z - .03, "#A98458", skip="tbk")
        for s in SIDES:
            a.bar((s * (W / 2 - .03), y0 + .16, 0), (s * (W / 2 - .03), y0 + .16, z - .03), .035, .035, "#A98458")
    pal = (("#E9596A", "#F08A94"), ("#F6D65C", "#F2B93E"), ("#F6F2E8", "#EDE6F2"), ("#B98AC0", "#9A74B4"), ("#F2A0B4", "#F9CBD6"), ("#6F8FCB", "#8FA9DC"), ("#F08A4A", "#F6B27A"))
    j = 0
    for k, (y, z, h) in enumerate(((-.34, .16, .24), (-.02, .42, .26), (.30, .68, .30))):
        for i in range(4):
            x = -.60 + i * .40 + (.03 if k % 2 else -.02)
            c = ["#8FA9A8", "#C98A6A", "#E9E4D6", "#7F9DB4", "#A9ADA6"][(j * 2 + k) % 5]
            a.turn([(.085, 0), (.112, .20), (.095, .16)], x, y, z, c, "metal" if j % 3 == 0 else "paint", 9)
            blades(a, x, y, z + .16, 3, h * .95, .050, LEAF, .80, .03, 2)
            flowers(a, x, y, z + .17, 10, .130, h, pal[(j * 3 + k) % 7], .050, lean=.6)
            j += 1
    a.b(.40, .70, -.535, -.525, .02, .135, "#F3EAD2", "paint", "k")                                   # 价牌
    for q in range(2):
        a.b(.45, .65 - q * .06, -.538, -.534, .09 - q * .04, .105 - q * .04, "#5A4A40", "paint", "k")


@item("H", wall=1)
def RiceBins(a):
    """米店：斜口木米柜盛着三样米，插着价牌和木升；旁边一台磅秤、一袋新米。"""
    for i in range(3):
        x0 = -.86 + i * .40
        sec = [(0, 0), (-.50, 0), (-.50, .44), (-.34, .66), (0, .80)]                             # (y, z) 侧面
        P = lambda x: [(x, y, z) for y, z in sec]
        a.put(PG.loft([P(x0 + .004), P(x0 + .396)]).box_uv(a.rng), "wood", ["#B98F5E", "#AE8454", "#C49A66"][i], .02)
        c = ("#F6F1E0", "#E9DDB8", "#C98F5A")[i]
        n = unit(A3(0, -.22, .16))
        a.sheet(lambda s, t: np.stack([x0 + .04 + .32 * s, -.475 + .115 * t, .475 + .160 * t + .035 * np.sin(s * pi) * np.sin(t * pi)], 1), 5, 4, None, 1, (.5, .4), "cloth", c, fold=.6)
        frame_ = [(x0 + .04, -.485, .468), (x0 + .36, -.485, .468), (x0 + .36, -.350, .655), (x0 + .04, -.350, .655)]
        for u, v in zip(frame_, frame_[1:] + frame_[:1]):
            a.bar(u, v, .024, .024, "#8A6242", up=tuple(n))
        a.b(x0 + .13, x0 + .27, -.385, -.378, .60, .73, "#F6F1E4", "paint")
        a.front("sack", x0 + .135, x0 + .265, .605, .725, -.3865, (.2, .38, .8, .75))
        a.b(x0 + .195, x0 + .205, -.383, -.378, .54, .61, "#8A6242")
        a.B(x0 + .05, x0 + .35, -.515, -.50, .06, .32, "#A67C52", b=.005)
    a.b(-.80, -.70, -.46, -.36, .555, .63, "#D9B482", skip="t")                                     # 木升
    a.tube([(-.30, -.42, .55), (-.24, -.55, .68)], [.012, .010], "#8A6242", "wood", 6)
    # 磅秤
    a.B(.42, .80, -.44, -.08, 0, .10, "#5F7F78", "metal", .012)
    a.B(.44, .78, -.42, -.10, .10, .125, STEEL, "metal", .004)
    a.B(.57, .65, -.10, -.03, .08, .92, "#5F7F78", "metal", .010)
    a.turn([(.15, 0), (.155, .02), (.155, .06), (.13, .075)], .61, -.03, 1.02, "#5F7F78", "metal", 18, rot=(pi / 2, 0, 0))
    a.disc("scale", (.61, -.1065, 1.02), .132, 18)
    a.puff(.47, .75, -.38, -.14, .12, .56, "#E3D3AC", n=2, corner=.34)                                 # 米袋
    a.sheet(lambda s, t: np.stack([.50 + .22 * s, -.385 - .012 * np.sin(s * pi) * np.sin(t * pi), .19 + .28 * t], 1), 3, 3, "sack", (1, 1), fold=0)
    a.tube([(.55, -.27, .56), (.61, -.28, .60), (.67, -.27, .56)], .012, "#B5432F", "cloth", 5)
    a.B(-.88, .36, -.10, 0, .80, .83, "#8A6242", b=.006)
    for k in range(4):
        a.b(-.80 + k * .24, -.62 + k * .24, -.09, -.01, .83, 1.02 - .03 * (k % 2), ["#E3D3AC", "#C9A36C", "#EDE3CC", "#B98F5E"][k], "cloth", "b")


@item("H")
def TeaCounter(a):
    """茶叶柜台：台面一排茶叶罐、试喝的茶盘和小秤，正面是一格格抽屉。"""
    W, D, H = 1.60, .55, .92
    a.b(-W / 2 + .02, W / 2 - .02, -D / 2 + .02, D / 2 - .02, .06, H - .03, "#6E4A32", skip="bt")
    a.b(-W / 2 + .05, W / 2 - .05, -D / 2 + .05, D / 2 - .05, 0, .06, "#4A3426", skip="bt")
    a.B(-W / 2, W / 2, -D / 2, D / 2, H - .03, H, "#8A5936", b=.010)
    for r_ in range(3):
        for i in range(5):
            x0 = -W / 2 + .03 + i * (W - .06) / 5
            drawer(a, x0, x0 + (W - .06) / 5, .08 + r_ * .265, .345 + r_ * .265, -D / 2 + .02, "#96643F", None)
            a.b(x0 + .10, x0 + .21, -D / 2 - .002, -D / 2 + .004, .22 + r_ * .265, .26 + r_ * .265, "#F3EBD6", "paint", "k")
            a.b(x0 + .146, x0 + .164, -D / 2 - .012, -D / 2 + .004, .166 + r_ * .265, .184 + r_ * .265, BRASS, "metal", "k")
    a.B(-W / 2 + .05, W / 2 - .05, .02, D / 2 - .04, H, H + .13, "#8A5936", b=.008)
    for i in range(6):                                                                       # 茶叶罐
        x, c = -.62 + i * .248, ["#2F6F5E", "#B5432F", "#D9A441", "#3F5A78", "#7A4A5E", "#6E8F4E"][i]
        z = H + .13
        a.turn([(.075, 0), (.075, .20), (.080, .200), (.080, .245), (.020, .255), (.020, .277)], x, .125, z, c, "metal", 8)
        t = np.linspace(-.9, .9, 5)
        V = [(x + .0765 * sin(q), .125 - .0765 * cos(q), z + h) for h in (.035, .175) for q in t]
        p = K.Piece(V, [(k, k + 1, 6 + k, 5 + k) for k in range(4)])
        p.uv = cuv("tins", [((i + u) / 6, v) for k in range(4) for u, v in ((k / 4, .02), ((k + 1) / 4, .02), ((k + 1) / 4, .98), (k / 4, .98))])
        a.put(p, "atlas", "#FFFFFF", 0, smooth=True)
    _tea(a, -.40, -.13, H, 1.0, 2, "#5E7F6A")
    a.B(.22, .46, -.20, -.04, H, H + .05, "#4A4746", "metal", .008)                                  # 小秤
    a.turn([(.085, 0), (.095, .012), (.001, .010)], .34, -.12, H + .065, BRASS, "metal", 14)
    a.tube([(.34, -.12, H + .05), (.34, -.12, H + .068)], .02, STEEL, n=6)
    a.put(ball(.055, .055, .025, 8, 3, 0).move(.34, -.12, H + .075), "straw", "#6E8F4E", .02, smooth=True)
    a.b(.56, .72, -.18, -.06, H, H + .20, "#E9E0CC", "paint", "b")
    a.front("tins", .57, .71, H + .02, H + .18, -.1815, (0, 0, .167, 1))


@item("H")
def Register(a):
    """收银台：老式收银机、零钱盘、小招财摆件。"""
    a.b(-.38, .38, -.22, .22, 0, .84, "#A67C52", skip="bt")
    for k in range(5):
        a.slab(-.38 + k * .152 + .003, -.38 + (k + 1) * .152 - .003, -.235, -.22, .06, .82, ["#C49A66", "#B98F5E"][k % 2], b=.005)
    a.B(-.42, .42, -.26, .25, .84, .875, "#8A5936", b=.010)
    z = .875
    a.B(-.28, .12, -.17, .20, z, z + .11, "#8E9C94", "paint", .010)
    a.slab(-.27, .11, -.185, -.165, z + .012, z + .095, "#A9B5AC", "paint")
    a.b(-.10, -.06, -.190, -.184, z + .045, z + .065, BRASS, "metal", "k")
    V = lambda x: [(x, -.17, z + .11), (x, .20, z + .11), (x, .20, z + .34), (x, .06, z + .34), (x, -.15, z + .16)]
    a.put(PG.loft([V(-.27), V(.11)]).box_uv(), "paint", "#B9C4BA", .01)
    n0, n1 = A3(0, -.145, z + .166), A3(0, .055, z + .336)
    a.pic("till", [(-.24, *(n0 + A3(0, -.002, .003))[1:]), (.08, *(n0 + A3(0, -.002, .003))[1:]), (.08, *(n1 + A3(0, -.002, .003))[1:]), (-.24, *(n1 + A3(0, -.002, .003))[1:])])
    a.B(-.20, .04, .08, .18, z + .34, z + .47, "#8E9C94", "paint", .010)
    a.b(-.18, .02, .072, .082, z + .37, z + .44, "#2E3A34", "glass", "k")
    for k in range(4):
        a.b(-.155 + k * .042, -.135 + k * .042, .068, .074, z + .38, z + .43, "#8FE0A0", "lamp", "k")
    a.sheet(lambda s, t: np.stack([.02 + .06 * s, .12 - .05 * np.sin(t * 2.2), z + .34 + .10 * np.sin(t * 2.6)], 1), 1, 5, None, 1, (.1, .2), "cloth", "#F8F6EE", fold=0)
    a.b(.17, .37, -.20, -.06, z, z + .012, "#3F6C82", "paint", "b")
    for k in range(4):
        a.turn([(.013, 0), (.013, .004), (.001, .005)], .22 + .03 * (k % 3), -.15 + .035 * (k // 2), z + .013, [BRASS, STEEL][k % 2], "metal", 7)
    x, y = .28, .09                                                                          # 招手的小猫
    a.turn([(.045, 0), (.055, .03), (.045, .075), (.030, .09)], x, y, z, "#F6F2E8", "paint", 9)
    a.orb(x, y - .005, z + .115, .042, .038, .036, "#F6F2E8", n=8, m=6)
    for s in SIDES:
        a.put(K.Piece([(x + s * .028 - .013, y, z + .135), (x + s * .028 + .013, y, z + .135), (x + s * .030, y + .012, z + .135), (x + s * .032, y, z + .168)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]).box_uv(), "paint", "#E08A6A", 0)
        a.orb(x + s * .015, y - .041, z + .120, .004, .003, .006, "#2F2622", n=4, m=3)
    a.tube([(x + .045, y - .01, z + .07), (x + .062, y - .02, z + .12), (x + .056, y - .03, z + .155)], [.014, .013, .015], "#F6F2E8", "paint", 6)
    a.turn([(.040, .083), (.043, .089), (.040, .095)], x, y, z, "#C0432F", "cloth", 9)


@item("H", wall=1)
def FridgeShow(a):
    """饮料冷柜：亮着灯，三层瓶瓶罐罐，玻璃门上反着光。"""
    W, D, H = .92, .62, 1.92
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .045))), -D, 0, .30, H - .24, "#EDEFEA", "paint", .008)
    a.b(-W / 2 + .04, W / 2 - .04, -.03, 0, .06, H, "#EEF3EE", "paint", "k")
    a.B(-W / 2, W / 2, -D, 0, .06, .30, "#EDEFEA", "paint", .008)
    a.B(-W / 2, W / 2, -D, 0, H - .24, H, "#C0432F", "paint", .010)
    for k in range(3):                                                                       # 灯箱上画一座小山
        a.b(-.20 + .05 * k, .20 - .05 * k, -D - .004, -D + .002, H - .19 + k * .040, H - .15 + k * .040, "#F6F1E2", "paint", "k")
    a.b(-W / 2 + .06, W / 2 - .06, -D + .03, -D + .06, H - .27, H - .24, "#FBF8EA", "lamp", "t")
    for k in range(4):
        a.b(-.30, .30, -D - .004, -D + .002, .10 + k * .035, .115 + k * .035, "#6A6F70", "metal", "k")
    for k, z in enumerate((.30, .76, 1.22)):
        a.b(-W / 2 + .045, W / 2 - .045, -D + .06, -.03, z, z + .012, "#C9D3D0", "metal")
        a.front("drinks", -W / 2 + .05, W / 2 - .05, z + .012, z + .40, -.16, ((0, .5, 1, 1) if k % 2 else (0, 0, 1, .5)), occ=.2)
        for i in range(8):
            x, c = -.355 + i * .101, ["#C9483A", "#6E9A56", "#E5B244", "#3F7F9C", "#E88A4A", "#8A5A3C", "#F3EFE4", "#5B6FA6"][(i // 2 + k * 3) % 8]
            if k == 1:
                a.turn([(.036, 0), (.036, .13), (.030, .14)], x, -.42, z + .012, c, "paint", 6)
            else:
                a.turn([(.038, 0), (.038, .17), (.014, .235), (.014, .27)], x, -.42, z + .012, c, "paint", 5)
                a.turn([(.0385, .05), (.0385, .13)], x, -.42, z + .012, "#F6F1E2", "paint", 5)
    frame(a, -W / 2 + .035, W / 2 - .035, .31, H - .25, -D + .012, .040, .030, "#B9BFBC", "metal")
    for q, w in ((-.22, .10), (-.04, .03)):
        a.put(K.Piece([(q, -D + .012, .40), (q + w, -D + .012, .40), (q + w + .22, -D + .012, 1.62), (q + .22, -D + .012, 1.62)], [(0, 1, 2, 3)]).box_uv(), "glass", "#EAF4F2", 0, occ=.1)
    a.tube([(.36, -D, .80), (.36, -D - .045, .82), (.36, -D - .045, 1.18), (.36, -D, 1.20)], .012, STEEL, n=6)
    for x in SIDES:
        for y in (-D + .06, -.06):
            a.turn([(.022, 0), (.022, .06)], x * .38, y, 0, "#3B3634", "paint", 6)


@item("H", hang=1, solid=0)
def MenuWall(a):
    """一排手写菜单木牌，麻绳挂在竹竿上，有几块歪着。"""
    a.tube([(-1.06, -.028, -.02), (0, -.028, -.026), (1.06, -.028, -.02)], .016, "#B59A5C", "wood", 7)
    for s in (-.98, 0, .98):
        a.b(s - .010, s + .010, -.045, 0, -.045, .010, IRON, "metal")
    for i in range(8):
        x = -.91 + i * .26
        with a.at((x, -.028, -.045), 0, K.rot(0, a.rng.normal(0, .035), 0)):
            for s in SIDES:
                a.tube([(s * .05, 0, .02), (s * .04, -.004, -.06)], .003, "#C9B07A", "straw", 3)
            a.B(-.095, .095, -.010, .010, -.50, -.055, "#C9A070", b=.006)
            a.front("menu", -.091, .091, -.496, -.059, -.0115, (i / 8 + .003, .01, (i + 1) / 8 - .003, .99))


@item("H", wall=1)
def NoodleKitchen(a):
    """开放厨房：煮面大锅插着四只捞子，砧板上晾着生面，摞着大碗，上头一根挂勺的横杆。"""
    W, D, H = 2.40, .74, .84
    for x0, x1 in ((-1.20, -.32), (.42, 1.20)):
        a.b(x0, x1, -D + .02, 0, .08, H - .03, "#B9C0C0", "metal", "bk")
        n = 2
        for i in range(n):
            drawer(a, x0 + i * (x1 - x0) / n, x0 + (i + 1) * (x1 - x0) / n, .10, H - .04, -D + .02, "#CDD2D2", "bar", mat="metal", pc="#8E9490")
        a.B(x0, x1, -D, 0, H - .03, H, "#D9DDDC", "metal", .006)
    a.b(-.32, .42, -D + .02, 0, 0, .70, "#8E9490", "metal", "bk")                                     # 灶台
    a.b(-.22, .32, -D + .014, -D + .022, .12, .52, "#3B3634", "metal", "k")
    for k in range(3):
        a.put(K.Piece([(-.14 + k * .14, -D + .010, .30), (-.04 + k * .14, -D + .010, .30), (-.08 + k * .14, -D + .010, .46)], [(0, 1, 2)]).box_uv(), "lamp", "#6FA8E0", 0)
    a.b(-.32, .42, -D, 0, .70, .74, "#6A6E70", "metal")
    x, y, z = .05, -.38, .74
    a.turn([(.26, 0), (.285, .03), (.290, .36), (.303, .376), (.275, .372), (.272, .30)], x, y, z, "#D3D8D8", "metal", 17)
    a.put(T.disc((x, y, z + .315), .273, 17, "z"), "glass", "#E9E6D0", 0, occ=.2)
    for s in SIDES:
        a.tube([(x + s * .285, y - .05, z + .28), (x + s * .335, y - .05, z + .29), (x + s * .335, y + .05, z + .29), (x + s * .285, y + .05, z + .28)], .010, "#8E9490", n=5)
    for k in range(4):                                                                       # 捞面篓
        u, v = x - .115 + (k % 2) * .23, y - .10 + (k // 2) * .21
        a.turn([(.045, .27), (.082, .395), (.072, .38)], u, v, z, "#B9BFBE", "metal", 8)
        a.put(ball(.066, .066, .030, 7, 3, 0).move(u, v, z + .345), "straw", "#EAD9A6", .02, smooth=True)
        a.tube([(u, v - .07, z + .39), (u + (.02 if k % 2 else -.02), v - .36, z + .55)], [.007, .012], "#8A6242", "wood", 5)
    # 左台：生面、砧板、刀
    a.B(-1.12, -.62, -.62, -.22, H, H + .035, "#D9B482", b=.008)
    for i in range(6):
        u, v = -1.03 + (i % 3) * .155, -.52 + (i // 3) * .19
        a.sheet(lambda s, t: np.stack([u - .066 + .132 * s + .008 * np.sin(t * 9), v - .055 + .110 * t, H + .038 + .034 * np.sin(np.pi * s) ** .6 * (.70 + .30 * np.abs(np.sin(t * 3 * pi)))], 1), 3, 5, None, 1, (.14, .4), "straw", "#F0E2B4", fold=1.4)
    a.b(-.56, -.38, -.50, -.485, H + .003, H + .012, "#8A6242")
    a.b(-.58, -.38, -.485, -.42, H + .004, H + .008, STEEL, "metal")
    a.turn([(.10, 0), (.13, .10), (.12, .10), (.095, .02), (.001, .02)], -.46, -.18, H, STEEL, "metal", 13)
    a.put(ball(.105, .105, .030, 8, 3, 0).move(-.46, -.18, H + .085), "straw", "#8FB46A", .03, smooth=True)               # 葱花
    # 右台：大碗
    for i, (u, v, n) in enumerate(((.60, -.26, 4), (.82, -.22, 3), (.72, -.50, 2))):
        for q in range(n):
            a.turn([(.045, 0), (.098, .070), (.082, .062)], u, v, H + q * .034, ["#38557A", "#E9ECE6"][(i + q) % 2], "paint", 9)
    a.turn([(.105, 0), (.118, .20), (.100, .19)], 1.04, -.22, H, "#D8B04A", "metal", 12)
    a.tube([(1.04, -.22, H + .10), (.98, -.36, H + .36)], .007, STEEL, n=5)
    # 横杆挂勺
    for s in SIDES:
        a.bar((s * 1.12, -.10, H), (s * 1.12, -.10, 1.72), .030, .030, "#8E9490", "metal")
    a.tube([(-1.12, -.10, 1.70), (1.12, -.10, 1.70)], .012, "#8E9490", n=6)
    for k, u in enumerate((-.88, -.68, .62, .84)):
        a.tube([(u, -.10, 1.70), (u, -.112, 1.40)], .006, STEEL, n=4)
        a.turn([(.02, 0), (.050, .030), (.040, .026)], u, -.125, 1.355, [STEEL, "#C98A5A"][k % 2], "metal", 8)
    a.sheet(lambda s, t: np.stack([-.30 + .62 * s, -.085 - .012 * np.sin(s * 14) * (1 - t), 1.34 + .345 * t], 1), 10, 3, "noren", (1, 1), sway=.02 * np.repeat(1 - np.linspace(0, 1, 4), 11))
    a.marks.append(("steam", (x, y, z + .42), 0.0))


# ============================================================================ I 公寓与仓库
@item("I", wall=1)
def MailBoxes(a):
    """集合信箱：两排八格，投信口、门牌、小挂锁，几张传单露在外头，底下一格放宅配箱。"""
    W, D = 1.60, .30
    for s in SIDES:
        a.B(*sorted((s * W / 2, s * (W / 2 - .03))), -D, 0, 0, 1.52, "#8FA09C", "metal", .006)
    a.B(-W / 2, W / 2, -D - .01, 0, 1.50, 1.54, "#8FA09C", "metal", .006)
    a.b(-W / 2 + .03, W / 2 - .03, -.01, 0, 0, 1.50, "#7A8A86", "metal", "k")
    a.b(-W / 2 + .03, W / 2 - .03, -D + .02, 0, .76, 1.50, "#6F7F7B", "metal", "bk")
    for k in range(8):
        x0, z0 = -W / 2 + .035 + (k % 4) * .3825, 1.135 if k < 4 else .775
        a.slab(x0 + .004, x0 + .3785, -D, -D + .022, z0, z0 + .350, "#C3CFCB", "metal", b=.006, j=.05)
        a.b(x0 + .05, x0 + .33, -D - .006, -D + .002, z0 + .265, z0 + .300, "#3B4442", "metal", "k")
        a.b(x0 + .045, x0 + .335, -D - .014, -D - .002, z0 + .298, z0 + .312, "#A9B5B1", "metal", "k")
        a.front("plates", x0 + .05, x0 + .19, z0 + .185, z0 + .235, -D - .002, ((k % 4) * .25, .5 if k >= 4 else 0, (k % 4) * .25 + .25, 1 if k >= 4 else .5))
        a.b(x0 + .27, x0 + .31, -D - .016, -D, z0 + .09, z0 + .13, BRASS if k % 3 else STEEL, "metal", "k")
        a.tube([(x0 + .277, -D - .008, z0 + .13), (x0 + .29, -D - .008, z0 + .155), (x0 + .303, -D - .008, z0 + .13)], .004, STEEL, n=4)
        if k in (1, 4, 6):
            c = ["#F3CBD4", "#F2DCA4", "#CFE0D8"][k % 3]
            a.put(K.Piece([(x0 + .10, -D - .008, z0 + .285), (x0 + .26, -D - .008, z0 + .285), (x0 + .25, -D - .075, z0 + .255), (x0 + .11, -D - .070, z0 + .26)], [(0, 3, 2, 1), (0, 1, 2, 3)]).box_uv(), "cloth", c, 0)
    a.B(-W / 2 + .03, W / 2 - .03, -D + .01, -.01, .715, .745, "#8FA09C", "metal", .005)
    for x, w, h in ((-.56, .34, .28), (-.16, .26, .36)):
        a.b(x - w / 2, x + w / 2, -.27, -.04, 0, h, "#C49A68", "paint", "bf")
        a.front("carton", x - w / 2, x + w / 2, 0, h, -.27)
    a.turn([(.10, 0), (.12, .34), (.110, .34), (.09, .02)], .52, -.16, 0, "#5F7F8C", "metal", 12)          # 废纸桶
    for k in range(4):
        a.puff(.46 + .04 * k, .54 + .04 * k, -.20 + .03 * (k % 2), -.12 + .03 * (k % 2), .29, .37, ["#F3F0E7", "#F2DCA4", "#E9E4D6", "#CFE0D8"][k], "paint", 1, .3)


@item("I", wall=1)
def ElevatorDoor(a):
    """电梯门：不锈钢门框，对开门，旁边楼层灯和按钮。"""
    a.B(-.72, -.50, -.13, 0, 0, 2.28, "#B9BFBE", "metal", .010)
    a.B(.50, .72, -.13, 0, 0, 2.28, "#B9BFBE", "metal", .010)
    a.B(-.50, .50, -.13, 0, 2.08, 2.28, "#B9BFBE", "metal", .010)
    for s in SIDES:
        x0, x1 = sorted((s * .004, s * .50))
        a.B(x0, x1, -.055, -.02, .015, 2.08, "#A9B2B2", "metal", .006)
        a.slab(x0 + .05, x1 - .05, -.060, -.054, .20, 1.92, "#B9C2C1", "metal", b=.010)
        a.b(*sorted((s * .14, s * .36)), -.064, -.059, 1.10, 1.70, "#8FA9AE", "glass", "k")
        frame(a, *sorted((s * .13, s * .37)), 1.09, 1.71, -.062, .014, .010, "#8E9490", "metal")
    a.b(-.50, .50, -.13, 0, 0, .014, "#8E9490", "metal", "b")
    for y in (-.10, -.075, -.045):
        a.b(-.50, .50, y - .004, y + .004, .014, .017, "#5A5E5E", "metal", "b")
    a.b(.555, .665, -.140, -.128, .92, 1.22, "#8E9490", "metal", "k")
    a.front("lift", .562, .658, .93, 1.21, -.1415)
    a.b(-.16, .16, -.138, -.128, 2.13, 2.23, "#2E3236", "paint", "k")
    a.front("lift", -.045, .045, 2.145, 2.215, -.1395, (.05, .78, .95, .95))
    for s in SIDES:
        a.put(K.Piece([(s * .10 - .022, -.1395, 2.165), (s * .10 + .022, -.1395, 2.165), (s * .10, -.1395, 2.205)], [(0, 1, 2)]).box_uv(), "lamp", "#F2A05A" if s < 0 else "#6A6E70", 0)
    a.front("papers", -.695, -.525, 1.20, 1.45, -.1315, (.60, .02, 1, .52))


@item("I", hang=1, solid=0)
def NoticeBoard(a):
    """告示板：软木底、图钉、层层叠叠的通知，角上翘着。"""
    a.b(-.74, .74, -.018, 0, -.99, -.01, "#BE9A6C", "paint", "k")
    a.front("papers", -.72, .72, -.975, -.025, -.0195)
    frame(a, -.76, .76, -1.01, 0, -.022, .040, .034, "#8A6242")
    r = a.rng
    for i, (x, z, w, h, cell_, rect) in enumerate(((-.50, -.10, .24, .35, "post_fire", (0, 0, 1, 1)), (.42, -.44, .25, .36, "post_hike", (0, 0, 1, 1)), (.05, -.08, .30, .24, "map", (0, 0, 1, 1)), (-.22, -.58, .20, .27, "calendar", (0, 0, 1, 1)))):
        a.sheet(lambda s, t: np.stack([x - w / 2 + w * s, -.026 - .030 * np.clip(s - .4, 0, 1) * np.clip(.7 - t, 0, 1) * 2, z - h + h * t], 1), 3, 3, cell_, (1, 1), fold=1, sway=.004)
        a.turn([(.011, 0), (.007, .010), (.010, .018), (.001, .020)], x, -.024, z - .015, ["#C0432F", "#3F7F9C", "#E3B24C", "#6E9A56"][i], "paint", 6, rot=(pi / 2, 0, 0))
    a.B(-.30, .30, -.06, -.02, -1.045, -1.01, "#8A6242", b=.005)
    for k in range(3):
        a.b(-.24 + k * .06, -.17 + k * .06, -.050, -.040, -1.01, -.97, ["#F2DCA4", "#C0533A", "#CFE0D8"][k], "paint", "b")


def _carton(a, x, y, z, w, d, h, col="#C49A68", yaw=0.0):
    with a.at((x, y, z), yaw):
        a.b(-w / 2, w / 2, -d / 2, d / 2, 0, h, col, "paint", "bf", .03)
        a.front("carton", -w / 2, w / 2, 0, h, -d / 2, col="#FFFFFF")
        a.b(-w / 2 - .001, w / 2 + .001, -.03, .03, h - .001, h + .002, "#E0C396", "paint", "b", 0)


def _pallet(a, x, y, z, w, d, col="#C49A66"):
    for k in range(5):
        yy = y - d / 2 + (k + .5) * d / 5
        a.b(x - w / 2, x + w / 2, yy - d * .075, yy + d * .075, z + .085, z + .105, col, skip="b", j=.06)
    for u in (-w / 2 + .05, 0, w / 2 - .05):
        a.b(x + u - .045, x + u + .045, y - d / 2, y + d / 2, z, z + .085, "#A67C52", skip="tb", j=.06)


@item("I", wall=1)
def PalletRack(a):
    """仓库货架：蓝立柱、橙横梁，托盘上码着纸箱、麻袋和木桶。"""
    W, D, H = 2.40, 1.00, 3.00
    blue, org = "#3F6C9A", "#E07A3A"
    for s in SIDES:
        for y in (-D + .04, -.04):
            a.b(s * (W / 2 - .04) - .04, s * (W / 2 - .04) + .04, y - .035, y + .035, 0, H, blue, "paint", "b", wear=.4)
        for k in range(4):
            z = .25 + k * .66
            a.bar((s * (W / 2 - .04), -D + .06, z), (s * (W / 2 - .04), -.06, z + .52 * (1 if k % 2 else -.3) + .1), .030, .022, blue, "paint")
    for z in (1.02, 2.02):
        for y in (-D + .04, -.04):
            a.b(-W / 2 + .08, W / 2 - .08, y - .025, y + .025, z, z + .11, org, "paint", wear=.5)
            for s in SIDES:
                a.b(*sorted((s * (W / 2 - .08), s * (W / 2 - .11))), y - .032, y + .032, z - .05, z + .15, org, "paint")
        for k in range(4):
            a.b(-.90 + k * .60 - .03, -.90 + k * .60 + .03, -D + .06, -.06, z + .085, z + .105, "#9AA5A6", "metal", "b")
    r = a.rng
    for z in (0, 1.115, 2.115):
        for x in (-.57, .57):
            _pallet(a, x, -.50, z, 1.02, .88)
    j = 0
    for z, x, rows in ((0, -.57, ((.33, .40, 3), (.30, .34, 3))), (1.115, .57, ((.50, .36, 2), (.33, .30, 3))), (2.115, -.57, ((.50, .42, 2),))):
        zz = z + .105
        for w, h, n in rows:
            for i in range(n):
                if n == 3 and j % 7 == 5:
                    j += 1
                    continue
                _carton(a, x + (i - (n - 1) / 2) * w, -.50 + r.normal(0, .015), zz, w - .012, .80, h - .006, ["#C49A68", "#B98F5E", "#D0A878"][j % 3], r.normal(0, .02))
                j += 1
            zz += h
    for k in range(5):                                                                       # 麻袋
        a.puff(.12 + (k % 2) * .44 + (.20 if k == 4 else 0), .58 + (k % 2) * .44 + (.20 if k == 4 else 0), -.84, -.18, .10 + (k // 2) * .17, .30 + (k // 2) * .17, ["#D9C79E", "#CDB98C"][k % 2], n=1, corner=.42)
    for k, (x, y) in enumerate(((-.80, -.60), (-.34, -.56))):
        a.turn([(.17, 0), (.20, .20), (.17, .42), (.15, .42), (.001, .40)], x, y, 1.22, "#A67C52", "wood", 11)
        for z in (.10, .32):
            q = .187
            a.turn([(q + .006, z - .015), (q + .006, z + .015)], x, y, 1.22, IRON, "metal", 11)
    a.b(.20, .94, -.86, -.16, 2.22, 2.62, "#8FA9B4", "cloth", "b")                                     # 盖着布的货
    for x in (.38, .76):
        a.b(x - .012, x + .012, -.865, -.155, 2.215, 2.626, "#E0A03A", "cloth", "b")


def _tyre(a, x, y, r_, w, rim="#C9CBC6", n=14, lug=0):
    """轮子：轴沿 X。lug 给拖拉机的人字花纹。"""
    a.turn([(r_ * .60, -w / 2), (r_ * .93, -w / 2), (r_, -w * .30), (r_, w * .30), (r_ * .93, w / 2), (r_ * .60, w / 2)], x, y, r_, "#3F4143", "paint", n, rot=(0, pi / 2, 0))
    s = 1 if x > 0 else -1
    a.put(K.lathe([(r_ * .62, w / 2 - .006), (r_ * .50, w / 2 - .028), (r_ * .20, w / 2 - .020), (r_ * .15, w / 2 + .008), (.001, w / 2 + .010)], n).turn(0, s * pi / 2, 0).move(x, y, r_), "metal", rim, 0, smooth=True)
    a.put(T.disc((x - s * w * .42, y, r_), r_ * .62, n, "x") if s < 0 else T.disc((0, 0, 0), r_ * .62, n, "x").turn(0, 0, pi).move(x - w * .42, y, r_), "paint", "#3F4143", 0)
    for k in range(lug):
        t = k * TAU / lug
        for s in SIDES:
            t1 = t + (.5 * TAU / lug if s > 0 else 0)
            p0, p1 = (x + s * w * .48, y + r_ * .94 * cos(t1), r_ + r_ * .94 * sin(t1)), (x + s * .012, y + r_ * .955 * cos(t1 + .28), r_ + r_ * .955 * sin(t1 + .28))
            a.bar(p0, p1, .032, .034, "#36383A", "paint", up=(0, cos(t1), sin(t1)), caps=False)


@item("I")
def Forklift(a):
    """小叉车：黄车身、护顶架、门架和货叉，叉子朝 −Y。"""
    yel, blk = "#E3A93A", "#3F4143"
    for s in SIDES:
        _tyre(a, s * .42, -.52, .25, .18, "#E9E4D6", 12)
        _tyre(a, s * .42, .55, .20, .15, "#E9E4D6", 12)
    side = [(-.72, .20), (-.72, .46), (-.42, .52), (-.30, .42), (.02, .42), (.10, .88), (.62, .92), (.84, .82), (.88, .32), (.76, .18)]
    a.put(PG.loft([[(x, y * k_, z) for y, z in side] for x, k_ in ((-.36, .985), (-.33, 1.0), (.33, 1.0), (.36, .985))], wear=0).box_uv(a.rng), "paint", yel, .01)
    for s in SIDES:                                                                          # 后轮罩、踏步
        a.b(*sorted((s * .34, s * .50)), .34, .78, .42, .46, blk, "paint")
        a.b(*sorted((s * .34, s * .50)), -.78, -.26, .52, .56, yel, "paint")
        a.b(*sorted((s * .355, s * .46)), -.22, .12, .24, .27, blk, "metal")
        a.b(*sorted((s * .3605, s * .366)), .14, .60, .62, .72, blk, "paint")
    a.B(-.34, .34, .66, .92, .30, .86, blk, "paint", .04)                                      # 配重
    for z in (.44, .54, .64):
        a.b(-.24, .24, .918, .925, z, z + .03, "#2E3032", "paint", "f")
    a.b(-.32, .32, -.62, .0, .425, .435, "#6A6E70", "metal", "b")
    a.puff(-.24, .24, .02, .48, .90, 1.03, "#33302E", "paint", 1, .30)
    a.puff(-.23, .23, .42, .54, .98, 1.40, "#33302E", "paint", 1, .30)
    a.put(PG.loft([[(-.20, y0, z0), (.20, y0, z0), (.20, y1, z0), (-.20, y1, z0)] for y0, y1, z0 in ((-.56, -.34, .44), (-.56, -.38, .92), (-.50, -.36, 1.02))]).box_uv(), "paint", blk, 0)
    a.tube([(0, -.42, .98), (0, -.28, 1.12)], .018, blk, n=6)
    t = np.linspace(0, TAU, 15)
    a.tube(np.stack([.15 * np.cos(t), -.27 + .11 * np.sin(t), 1.12 + .10 * np.sin(t)], 1), .014, "#2E3032", "paint", 5, False)
    a.bar((0, -.35, 1.05), (0, -.19, 1.19), .03, .012, "#2E3032", "paint")
    for x, c in ((.17, "#C0432F"), (.23, "#2E3032")):
        a.tube([(x, -.42, .98), (x, -.36, 1.14)], .007, STEEL, n=4)
        a.orb(x, -.355, 1.155, .018, col=c, n=6, m=4)
    for s in SIDES:                                                                          # 护顶架
        a.bar((s * .36, -.60, .52), (s * .33, -.36, 1.98), .045, .045, blk, "paint")
        a.bar((s * .34, .70, .88), (s * .33, .50, 1.98), .045, .045, blk, "paint")
        a.bar((s * .33, -.38, 1.98), (s * .33, .52, 1.98), .045, .045, blk, "paint")
        a.b(*sorted((s * .29, s * .37)), -.63, -.59, .60, .68, "#FBF1D4", "lamp")
        a.b(*sorted((s * .22, s * .32)), .918, .926, .74, .79, "#C0432F", "lamp", "f")
    for k in range(5):
        a.bar((-.33, -.36 + k * .21, 1.985), (.33, -.36 + k * .21, 1.985), .04, .03, blk, "paint")
    a.turn([(.04, 0), (.04, .06), (.025, .08), (.001, .085)], .0, .48, 2.0, "#F0A040", "lamp", 8)
    for s in SIDES:                                                                          # 门架、货叉
        a.b(*sorted((s * .20, s * .28)), -.86, -.76, .06, 2.02, blk, "metal")
        a.b(*sorted((s * .14, s * .20)), -.85, -.78, .10, 1.92, "#5A5E60", "metal")
        a.b(*sorted((s * .16, s * .27)), -1.86, -.91, .10, .125, "#5A5E60", "metal", wear=.7)
        a.b(*sorted((s * .16, s * .27)), -.935, -.89, .10, .56, "#5A5E60", "metal", wear=.7)
        a.tube([(s * .08, -.81, .10), (s * .08, -.81, 1.60)], .012, "#8E9490", n=4)
    for z in (.12, 1.05, 1.96):
        a.b(-.28, .28, -.85, -.77, z, z + .07, blk, "metal")
    for z in (.22, .50):
        a.b(-.42, .42, -.91, -.86, z, z + .07, "#6A6E70", "metal", wear=.5)
    for x in (-.40, -.20, 0, .20, .40):
        a.b(x - .015, x + .015, -.90, -.87, .56, 1.16, blk, "metal")
    a.b(-.415, .415, -.90, -.87, 1.14, 1.18, blk, "metal")
    a.tube([(0, -.81, .10), (0, -.81, 1.78)], .032, "#8E9490", n=8)
    a.seat(0, .22, 1.03)


@item("I")
def CrateStack(a):
    """摞着的木箱和啤酒箱：最上面装着苹果，旁边倒扣一只。"""
    def crate(x, y, z, w, d, h, yaw, col, fill_=None):
        with a.at((x, y, z), yaw):
            for s in SIDES:
                for k in range(3):
                    zz = .012 + k * h / 3
                    a.b(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .012))), zz, zz + h / 3 - .022, col, j=.06, wear=.4)
                    a.b(*sorted((s * w / 2, s * (w / 2 - .012))), -d / 2 + .012, d / 2 - .012, zz, zz + h / 3 - .022, col, j=.06, wear=.4)
            for sx in SIDES:
                for sy in SIDES:
                    a.b(*sorted((sx * (w / 2 - .012), sx * (w / 2 - .042))), *sorted((sy * (d / 2 - .012), sy * (d / 2 - .042))), 0, h, "#A67C52", skip="b")
            a.b(-w / 2 + .012, w / 2 - .012, -d / 2 + .012, d / 2 - .012, .0, h * (.55 if fill_ else .06), "#7A5A40", skip="bfklr")
            if fill_:
                for k in range(11):
                    a.orb(-w / 2 + .085 + (k % 4) * .13 + .06 * (k // 4 % 2), -d / 2 + .09 + (k // 4) * (d - .18) / 2, h * .74 + .012 * (k % 2), .062, .060, .052, fill_[k % len(fill_)], n=6, m=4)
    crate(-.24, .02, 0, .56, .40, .30, .03, "#C9A36C")
    crate(-.22, .0, .305, .56, .40, .30, -.06, "#D3B080")
    crate(-.24, .01, .61, .56, .40, .28, .05, "#C49A66", ("#C9483A", "#D9683F", "#B53C2A"))
    for k in range(2):                                                                       # 塑料酒瓶箱
        z = k * .31
        c = ("#C9A03A", "#B5432F")[k]
        with a.at((.36, .0 + .02 * k, z), .08 * (1 - 2 * k)):
            for s in SIDES:
                a.b(-.22, .22, *sorted((s * .165, s * .150)), .0, .13, c, "paint", "b", 0)
                a.b(-.22, .22, *sorted((s * .165, s * .150)), .20, .30, c, "paint", "b", 0)
                a.b(*sorted((s * .22, s * .205)), -.165, .165, .0, .30, c, "paint", "b", 0)
                a.b(-.06, .06, *sorted((s * .168, s * .150)), .13, .20, c, "paint", "tb", 0)
            a.b(-.205, .205, -.15, .15, .01, .02, "#5A4030", "paint", "bfklr")
            for i in range(6 if k else 0):
                bottle(a, -.135 + (i % 3) * .135, -.07 + (i // 3) * .14, .02, .040, .33 if k else .27, ["#5A3A24", "#3F6A4A"][k], "#EDE3CC", 6)


@item("I", wall=1)
def Workbench(a):
    """工作台：厚木面、台钳、工具挂板，抽屉半开，刨花没扫。"""
    W, D, H = 1.60, .64, .84
    a.B(-W / 2, W / 2, -D, 0, H - .06, H, "#C49A66", b=.012)
    for x in SIDES:
        for y in (-D + .06, -.06):
            a.B(x * (W / 2 - .08) - .04, x * (W / 2 - .08) + .04, y - .04, y + .04, 0, H - .06, "#A67C52", b=.008)
    a.B(-W / 2 + .06, W / 2 - .06, -D + .05, -.05, .16, .185, "#B98F5E", b=.005)
    a.b(-.70, -.10, -D + .03, -.04, .56, H - .06, "#A67C52", skip="t")
    drawer(a, -.70, -.40, .565, H - .065, -D + .03, "#B98F5E", "bar")
    drawer(a, -.40, -.10, .565, H - .065, -D + .03, "#B98F5E", "bar")
    for k, (x, w, c) in enumerate(((-.50, .34, "#C0533A"), (-.02, .30, "#5F7F8C"), (.42, .32, "#C49A68"))):
        a.B(x - w / 2, x + w / 2, -.50, -.16, .185, .40 + .04 * k, c, "metal" if k < 2 else "paint", .010)
        if k < 2:
            a.tube([(x - .08, -.33, .40 + .04 * k), (x - .07, -.33, .45 + .04 * k), (x + .07, -.33, .45 + .04 * k), (x + .08, -.33, .40 + .04 * k)], .009, IRON, n=5)
    a.b(-W / 2, W / 2, -.025, 0, H, 1.86, "#C9B48E", "wood", "bk")                                     # 挂板
    frame(a, -W / 2, W / 2, H, 1.86, -.028, .030, .022, "#A67C52")
    y = -.045
    # 锤、锯、扳手、螺丝刀、卷尺、剪
    a.tube([(-.64, y, 1.30), (-.64, y, 1.66)], .013, "#B98F5E", "wood", 6)
    a.B(-.70, -.565, y - .020, y + .018, 1.64, 1.69, "#6A6E70", "metal", .006)
    a.put(K.Piece([(-.46, y, 1.70), (-.42, y, 1.22), (-.34, y, 1.24), (-.30, y, 1.70)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "metal", "#CDD2D2", 0)
    a.B(-.47, -.29, y - .012, y + .012, 1.68, 1.76, "#A8623A", b=.008)
    for k in range(3):
        x, l_ = -.17 + k * .10, .30 - .05 * k
        a.b(x - .010, x + .010, y - .004, y + .006, 1.68 - l_, 1.68, STEEL, "metal")
        for zz, q in ((1.69, .022), (1.68 - l_, .020)):
            a.turn([(q, -.006), (q, .006), (q * .5, .006)], x, y, zz, STEEL, "metal", 6, rot=(pi / 2, 0, 0))
    for k in range(5):
        x = .20 + k * .065
        a.tube([(x, y, 1.70), (x, y, 1.60)], [.013, .011], ["#C0533A", "#E3B24C", "#3F6C82"][k % 3], "paint", 6)
        a.tube([(x, y, 1.60), (x, y, 1.46 + .02 * (k % 2))], .004, STEEL, n=4)
    a.turn([(.10, -.02), (.10, .02), (.07, .022), (.07, -.022)], .66, y - .01, 1.58, "#D8743F", "cloth", 13, rot=(pi / 2, 0, 0))   # 线圈
    a.B(.14, .74, -.13, -.028, 1.18, 1.20, "#B98F5E", b=.004)
    for k in range(4):
        a.turn([(.034, 0), (.034, .080), (.036, .080), (.036, .098), (.001, .099)], .23 + k * .13, -.080, 1.20, ["#CFE0E2", "#D9CDB2"][k % 2] if k != 3 else "#E3B24C", "paint", 7)
    # 台钳
    x = .56
    a.B(x - .07, x + .07, -.60, -.44, H, H + .05, "#4F6C82", "metal", .008)
    a.B(x - .06, x + .06, -.50, -.44, H + .05, H + .15, "#4F6C82", "metal", .010)
    a.B(x - .06, x + .06, -.66, -.60, H + .03, H + .15, "#4F6C82", "metal", .010)
    a.b(x - .062, x + .062, -.605, -.592, H + .12, H + .155, STEEL, "metal")
    a.b(x - .062, x + .062, -.508, -.495, H + .12, H + .155, STEEL, "metal")
    a.tube([(x, -.74, H + .075), (x, -.50, H + .075)], .014, STEEL, n=7)
    a.tube([(x - .09, -.72, H + .075), (x + .09, -.72, H + .075)], .007, STEEL, n=5)
    # 台面：刨子、木料、刨花
    a.B(-.44, -.18, -.40, -.33, H, H + .05, "#A8623A", b=.008)
    a.b(-.34, -.32, -.385, -.345, H + .03, H + .11, STEEL, "metal")
    a.B(-.72, .20, -.22, -.12, H, H + .035, "#DDBE90", b=.004)
    r = a.rng
    for k in range(9):
        c = A3(r.uniform(-.70, .30), r.uniform(-.60, -.28), H + .018)
        t = np.linspace(0, 4.6, 6)
        w = A3(cos(k), sin(k), 0)
        P = [c + w * (.020 * np.cos(q)) + A3(0, 0, .020 * np.sin(q)) + e * A3(-w[1], w[0], 0) * .012 for q in t for e in SIDES]
        a.put(K.Piece(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(5)]).box_uv(), "cloth", "#EBCB98", .05)


@item("I", wall=1)
def FarmTools(a):
    """靠墙的农具：锄头、竹耙、铁锹、三齿叉、镰刀，脚边一只竹篓。"""
    a.B(-.66, .66, -.06, 0, 1.24, 1.30, "#8A6242", b=.008)
    def pole(x, l_, y0, col="#A67C52", dx=0.0):
        p0, p1 = A3(x, y0, .02), A3(x + dx, -.075, l_)
        a.tube([p0, p0 * .5 + p1 * .5 + A3(0, -.004, 0), p1], [.016, .015, .014], col, "wood", 7)
        return p0, unit(p1 - p0), p1
    p0, d, p1 = pole(-.50, 1.42, -.34)                                                           # 锄头（头朝上）
    a.B(-.515, -.485, -.16, -.055, 1.36, 1.41, IRON, "metal", .006)
    a.put(PG.loft([[(-.50 + x * w, y - t_, z) for x, t_ in ((-1, 0), (1, 0), (1, .012), (-1, .012))] for y, z, w in ((-.155, 1.40, .050), (-.215, 1.28, .062), (-.245, 1.14, .070))], wear=0).box_uv(), "metal", "#7A7E80", 0)
    p0, d, p1 = pole(-.24, 1.46, -.36, "#C2A766", .02)                                            # 竹耙
    for k in range(9):
        u = (k - 4) / 4
        a.tube([(-.22, -.080, 1.34), (-.22 + u * .13, -.095, 1.48), (-.22 + u * .20, -.115, 1.60), (-.22 + u * .20, -.160, 1.62)], .0055, "#D0B56E", "wood", 4)
    for z, q in ((1.46, .125), (1.53, .165)):
        a.tube([(-.22 - q, -.098, z), (-.22 + q, -.098, z)], .006, "#A88850", "wood", 4)
    a.tube([(.06, -.30, .34), (.05, -.075, 1.22)], [.016, .015], "#A67C52", "wood", 7)              # 铁锹（头朝下）
    a.tube([(-.01, -.072, 1.235), (.11, -.072, 1.235)], .015, "#8A6242", "wood", 6)
    V = [(-.10, .36), (.10, .36), (.105, .14), (.055, .04), (0, .0), (-.055, .04), (-.105, .14)]
    f = lambda x, z, e: (.06 + x, -.30 - (.36 - z) * .22 - .018 * (1 - (x / .11) ** 2) + e, z + .01)
    for e, fl in ((0, 1), (.006, 0)):
        c = [f(0, .20, e)]
        P = [f(x, z, e) for x, z in V] + c
        a.put(K.Piece(P, [((k + 1) % 7, k, 7) if fl else (k, (k + 1) % 7, 7) for k in range(7)]).box_uv(), "metal", "#8E9496", 0, smooth=True)
    a.tube([(.06, -.305, .28), (.058, -.27, .46)], [.024, .018], "#7A7E80", n=6)
    p0, d, p1 = pole(.32, 1.34, -.32, "#A67C52", -.02)                                             # 三齿叉
    for u in (-1, 0, 1):
        a.tube([(.30, -.078, 1.32), (.30 + u * .075, -.085, 1.38), (.30 + u * .080, -.100, 1.64)], [.011, .010, .004], IRON, n=5)
    a.tube([(.52, -.075, 1.36), (.52, -.075, 1.06)], .013, "#A67C52", "wood", 6)                    # 镰刀挂着
    t = np.linspace(.0, 1.5, 6)
    o = [(.52 - .20 * math.sin(q), 1.36 - .09 * (1 - cos(q)) + .01) for q in t]
    n = [(.52 - .185 * math.sin(q), 1.33 - .080 * (1 - cos(q)) * 1.3) for q in t]
    for fl in (0, 1):
        a.put(K.Piece([(x, -.082, z) for x, z in o + n], [(k + 1, k, 6 + k, 7 + k) if fl else (k, k + 1, 7 + k, 6 + k) for k in range(5)]).box_uv(), "metal", "#A9ADAE", 0)
    a.turn([(.13, 0), (.15, .05), (.185, .30), (.195, .305), (.185, .315), (.150, .10), (.001, .08)], .50, -.24, 0, "#C2A066", "weave", 14)
    for k in range(6):
        t_ = k * 2.4
        a.orb(.50 + .09 * cos(t_), -.24 + .09 * sin(t_), .265, .055, .055, .045, ["#D9683F", "#E08A4A", "#C98F5A"][k % 3], n=6, m=4)
    T.bush(a, (.50, -.24, .36), (.13, .13, .08), 12, LEAF, .10, .006)


@item("I")
def Tractor(a):
    """手扶拖拉机：人字花纹大轮、红机头、长扶手，后面拖着旋耕刀。车头朝 −Y。"""
    red, blk = "#C0432F", "#3F4143"
    for s in SIDES:
        _tyre(a, s * .30, .02, .29, .15, "#E9C44C", 14, 10)
    a.tube([(-.24, .02, .29), (.24, .02, .29)], .035, blk, n=8)
    a.B(-.11, .11, -.14, .22, .24, .50, "#6A6E70", "metal", .018)                                  # 变速箱
    a.B(-.055, .055, -.80, .10, .30, .36, blk, "metal", .010)
    a.B(-.055, .055, -.84, -.78, .28, .46, blk, "metal", .010)
    a.B(-.15, .15, -.74, -.20, .36, .56, "#5A5E60", "metal", .016)                                  # 发动机
    for k in range(5):
        a.b(-.165, .165, -.66 + k * .055, -.64 + k * .055, .42, .54, "#7A7E80", "metal", "b")
    a.puff(-.17, .17, -.76, -.22, .55, .74, red, "paint", 2, .30)                                  # 油箱机罩
    a.turn([(.035, 0), (.035, .022), (.001, .026)], .04, -.38, .735, BRASS, "metal", 8)
    a.b(-.172, -.166, -.62, -.36, .62, .67, "#F3EBD6", "paint")
    a.b(.166, .172, -.62, -.36, .62, .67, "#F3EBD6", "paint")
    a.turn([(.075, 0), (.080, .02), (.070, .05), (.001, .055)], 0, -.765, .62, "#E9E4D6", "metal", 12, rot=(pi / 2, 0, 0))
    a.turn([(.060, .052), (.001, .058)], 0, -.767, .62, "#FBF1D4", "lamp", 12, rot=(pi / 2, 0, 0))
    a.tube([(.12, -.52, .56), (.20, -.52, .62), (.20, -.52, .88), (.20, -.46, .92)], [.018, .018, .026, .018], "#7A6A5E", n=7)         # 排气管
    a.turn([(.105, -.022), (.115, 0), (.105, .022), (.04, .022)], -.18, -.46, .46, blk, "metal", 14, rot=(0, -pi / 2, 0))        # 皮带轮
    a.turn([(.075, -.020), (.082, 0), (.075, .020), (.03, .020)], -.18, .02, .42, blk, "metal", 12, rot=(0, -pi / 2, 0))
    for z0, z1 in ((.572, .500), (.348, .340)):
        a.bar((-.185, -.46, z0), (-.185, .02, z1), .030, .008, "#2E3032", "paint", up=(0, 0, 1))
    for s in SIDES:                                                                          # 挡泥板、扶手
        t = np.linspace(.5, 2.5, 6)
        V = [(s * x, .02 + .345 * cos(q), .29 + .345 * sin(q)) for x in (.215, .385) for q in t]
        F_ = [(k, k + 1, 7 + k, 6 + k) for k in range(5)]
        for fl in (0, 1):
            a.put(K.Piece(V, [q[::-1] for q in F_] if fl else F_).box_uv(), "paint", red, 0, smooth=True)
        a.tube([(s * .09, .10, .46), (s * .15, .46, .72), (s * .27, 1.00, .90), (s * .29, 1.22, .90)], .017, blk, "metal", 7)
        a.tube([(s * .283, 1.10, .90), (s * .291, 1.235, .90)], .024, "#2E3032", "paint", 7)
        a.tube([(s * .27, 1.00, .885), (s * .30, 1.12, .845)], .007, STEEL, n=4)
    a.tube([(-.20, .72, .806), (.20, .72, .806)], .012, blk, n=5)
    a.tube([(.0, .18, .50), (.02, .52, .92)], .009, STEEL, n=5)
    a.orb(.02, .525, .935, .024, col=red, n=7, m=5)
    a.B(-.07, .07, .20, .44, .26, .38, "#6A6E70", "metal", .012)                                    # 旋耕部
    t = np.linspace(-.3, 2.2, 6)
    V = [(x, .56 + .235 * cos(q), .20 + .235 * sin(q)) for x in (-.27, .27) for q in t]
    for fl in (0, 1):
        a.put(K.Piece(V, [(k, k + 1, 7 + k, 6 + k)[::(-1 if fl else 1)] for k in range(5)]).box_uv(), "paint", red, 0, smooth=True)
    a.tube([(-.27, .56, .20), (.27, .56, .20)], .020, blk, n=6)
    for k in range(6):
        x = -.23 + k * .092
        for e in range(2):
            t0 = k * .9 + e * pi
            a.tube([(x, .56, .20), (x, .56 + .13 * cos(t0), .20 + .13 * sin(t0)), (x + .03 * (1 if k % 2 else -1), .56 + .175 * cos(t0 + .35), .20 + .175 * sin(t0 + .35))], [.012, .012, .008], "#8E9496", n=4)
    a.tube([(0, .74, .44), (0, .84, .12)], .016, blk, n=5)
    a.b(-.05, .05, .80, .92, .02, .035, blk, "metal")


# ============================================================================ 组装与导出
def make(name, coll, pos, seed):
    fn, group, props = ITEMS[name]
    a = Asm(name, seed)
    fn(a)
    V = np.concatenate(a.V)
    lo, hi = V.min(0), V.max(0)
    off = A3((lo[0] + hi[0]) / 2, 0 if props["hang"] else (lo[1] + hi[1]) / 2, 0)              # 挂墙件的 y=0 就是墙面
    FLOOR[0] = not (props["hang"] or props["ceil"])
    ob = a.done(coll, pos, lambda v: v - off, occ=.55, sharp=62)
    FLOOR[0] = True
    for k, q in zip("wdh", hi - lo):
        ob[k] = round(float(q if k != "h" or not FLOOR[0] or props["hang"] or props["ceil"] else hi[2]), 3)
    for k, q in props.items():
        ob[k] = q
    ob["group"] = group
    n = {}
    for kind, p, yaw in a.marks:
        n[kind] = n.get(kind, 0) + 1
        T.mark(coll, "%s_%s_%d" % (kind, name, n[kind]), A3(*pos) + p - off, yaw, of=name)
    print("  %s %-14s 三角 %5d  %.2f × %.2f × %.2f  材质 %d" % (group, name, a.tris, ob["w"], ob["d"], ob["h"], len(ob.data.materials)), flush=True)
    return ob, a.tris


def skins(coll):
    for n, (i, per, *_r) in SKINS.items():
        a = Asm("Skin_" + n, 5)
        a.skin(n, [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], (1, 1))
        ob = a.done(coll, (i * 1.5, 6, 0), occ=0)
        for k, q in dict(w=1.0, d=1.0, h=0.0, group="A", u0=float(i * 64 + 32), per=per).items():
            ob[k] = q


def rooms(coll, only=()):
    total, row = 0, {}
    if not only:
        skins(coll)
    for i, (n, (fn, g, p)) in enumerate(ITEMS.items()):
        if only and n not in only and g not in only:
            continue
        x = row.get(g, 0.0)
        ob, t = make(n, coll, (0, 0, 0), 1700 + 7 * i)
        ob_x = x + ob["w"] / 2
        for q in coll.objects:                                                               # 按真实宽度一件件往右排
            if q == ob or q.get("of") == n:
                q.location.x += ob_x
                q.location.y -= "BCDEFGHI".index(g) * 7.0
        row[g] = x + ob["w"] + .8
        total += t
    print("合计三角 %d" % total, flush=True)


# ============================================================================ 检查图
def plane(name, P, col="#CFC8BA", mat="paint", sk=None, wh=None):
    a = Asm(name, 3)
    if sk:
        a.skin(sk, P, wh)
    else:
        a.put(T.quad(*P).box_uv(), mat, col, 0)
    return a.done(bpy.context.scene.collection, occ=0)


def show(obs, on):
    for q in obs:
        q.hide_render = q not in on


# 样板房 4×4 m，原点在地面正中；墙：back y=2、left x=-2、right x=2。(名字, x, y, 转角, 高度)
L_, R_ = pi / 2, -pi / 2
ROOMS = dict(
    C_kominka=dict(floor="Tatami", wall="Juraku", low=None, eye=(.55, -3.9, 1.75), look=(-.05, .6, .72), near=[((-.75, -1.55, 1.05), (.35, .35, .35), 40), ((.55, -.2, 1.35), (1.5, 1.6, .75), 40)], put=[
        ("Tokonoma", -1.05, 1.70, 0, 0), ("MizuyaTansu", 1.05, 1.76, 0, 0), ("Tansu", 1.74, .55, R_, 0), ("StrawSet", 2.0, -.85, R_, 1.95), ("Butsudan", -1.72, .72, L_, 0),
        ("FusumaR", -1.97, -.12, L_, 0), ("Fusuma", -1.95, -1.01, L_, 0), ("Irori", .1, -.35, 0, 0), ("Zabuton", .1, .62, .1, 0), ("Zabuton", -.90, -.35, 1.5, 0), ("Zabuton", 1.05, -.45, 1.7, 0), ("Andon", -.02, 1.45, .2, 0), ("WaterJar", 1.55, -1.45, 0, 0)]),
    E_nordic=dict(floor="Plank", wall="Plaster", low=None, eye=(.7, -3.9, 1.70), look=(-.05, .6, .82), near=[((.75, -.9, 1.15), (-.55, 1.0, .42), 38), ((.2, .1, 1.35), (1.6, 1.5, .95), 38)], put=[
        ("SofaWood", -.55, 1.59, 0, 0), ("ArtFuji", -.55, 2.0, 0, 1.95), ("BookShelf", 1.20, 1.83, 0, 0), ("RugRound", -.45, .25, 0, 0), ("CoffeeTable", -.45, .30, 0, .012), ("TvLow", -1.79, -.55, L_, 0), ("PlantBig", -1.55, 1.40, .4, 0),
        ("WindowFrame", 1.92, -.20, R_, .95), ("Curtain", 1.90, -.20, R_, 2.08), ("CatTree", 1.72, .80, R_, 0), ("Desk", 1.48, -.85, R_, 0), ("FloorLamp", .42, 1.62, 0, 0), ("PendantPaper", -.45, .30, 0, 2.5)]))


def room(name, coll, spec):
    """把面材和家具摆成一间房，出一张全景、两张近景。"""
    sc, tmp, h = bpy.context.scene.collection, [], 2.5
    f, w = spec["floor"], spec["wall"]
    tmp.append(plane("CHK_f", [(-2, -2, 0), (2, -2, 0), (2, 2, 0), (-2, 2, 0)], sk=f, wh=(4, 4)))
    tmp.append(plane("CHK_b", [(-2, 2, 0), (2, 2, 0), (2, 2, h), (-2, 2, h)], sk=w, wh=(4, h)))
    tmp.append(plane("CHK_l", [(-2, -2, 0), (-2, 2, 0), (-2, 2, h), (-2, -2, h)], sk=w, wh=(4, h)))
    tmp.append(plane("CHK_r", [(2, 2, 0), (2, -2, 0), (2, -2, h), (2, 2, h)], sk=w, wh=(4, h)))
    for n, x, y, yaw, z in spec["put"]:
        q = bpy.data.objects[n].copy()
        q.location, q.rotation_euler, q.hide_render = (x, y, z), (0, 0, yaw), False
        sc.objects.link(q)
        tmp.append(q)
    K.shoot("%s/room_%s.png" % (SHOT, name), spec["eye"], spec["look"], 24, (1500, 1000), 32)
    for i, (e, l, mm) in enumerate(spec.get("near", ())):
        K.shoot("%s/room_%s_%d.png" % (SHOT, name, i + 1), e, l, mm, (1500, 1000), 32)
    for q in tmp:
        bpy.data.objects.remove(q)


def shots(coll):
    """逐件小图拼成每组一张；M7_SHEET 限定组。"""
    os.makedirs(SHOT, exist_ok=True)
    for m in bpy.data.materials:                                                              # 和网页一样剔掉背面，绕反的面在这里就能看出来
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    obs = [q for q in coll.objects if q.type == "MESH"]
    floor, wall = plane("CHK_Floor", [(-90, -90, 0), (90, -90, 0), (90, 90, 0), (-90, 90, 0)]), plane("CHK_Wall", [(-4, 0, -4), (4, 0, -4), (4, 0, 3), (-4, 0, 3)], "#D9D0BC")
    want = [q for q in os.environ.get("M7_SHEET", "").split(",") if q]
    for g in sorted({q["group"] for q in obs}):
        if want and g not in want:
            continue
        fs = []
        for ob in [q for q in obs if q["group"] == g]:
            hang, ceil = ob.get("hang"), ob.get("ceil")
            show(obs, [ob])
            floor.hide_render, wall.hide_render = bool(hang or ceil), not hang
            wall.location = ob.location
            lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
            c, s = np.array(ob.location) + (lo + hi) / 2, float(np.linalg.norm(hi - lo))
            f = "%s/one/%s.png" % (SHOT, ob.name)
            d = unit(A3(-.55, -1.0, -.35 if ceil else .42))
            K.shoot(f, tuple(c + d * s * 1.62), tuple(c), 46, (560, 500), 12)
            fs.append(f)
        K.montage("%s/sheet_%s.png" % (SHOT, g), fs, 5 if len(fs) > 8 else 4, (560, 500))
    floor.hide_render = wall.hide_render = True
    show(obs, [])
    for n, spec in ROOMS.items():
        if not want or n[0] in want:
            room(n, coll, spec)


def main():
    only = [q for q in os.environ.get("M7_ONLY", "").split(",") if q]
    for n in [q for q in K.argv() if not q.startswith("-")] or ["rooms"]:
        K.stage(floor=None)
        T.M = Mats()
        coll = K.ensure_coll("AST_M7_" + n)
        print("【%s】" % n, flush=True)
        rooms(coll, only)
        if not only:
            X.export(n, coll)
        if SHOT:
            shots(coll)


if __name__ == "__main__":
    main()
