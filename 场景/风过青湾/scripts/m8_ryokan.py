"""《风过青湾》M8 湖畔温泉旅馆「青湾荘」：本馆、一楼全部室内、北侧前庭，导出资产包 ryokan。

    nice -n 10 /Applications/Blender.app/Contents/MacOS/Blender -b -t 2 --factory-startup --python-exit-code 1 --python scripts/m8_ryokan.py -- ryokan
调试：M8_SHOOT=<目录> 建完存一份 ryokan.blend；再以 `-- shots 视角名…` 运行只读它出图（M8_NIGHT=1 夜景，M8_SNOW=1 带雪）；
     M8_ONLY=roof,body 只建这几部分（不导出）；M4_REPAINT=<贴图名> 重画某张贴图。

坐标：Z 朝上、米；南（−Y）是湖和富士山，北（+Y）是来路。庭院地面 z=0，室内地板 z=0.55，檐廊 z=0.50。
本馆 x −17…17、y 2…20；檐廊 y 0.6…2，西端 x −16…−14 不设栏杆，接露天温泉那边的渡廊。大门在 (−5, 38)，中轴线 x=−5 从大门直看到湖。
家具、门窗小件借 m7_rooms，屋面和墙的做法承 m5_town / m5_pagoda；所有面都用世界坐标直接建，只有门、暖帘、吊灯笼、水面的原点在自己的转轴上。
会动的和换季的单独成物体：NOREN_*（只有布，原点在挂杆正中，挂杆和布襻在 RYOKAN_body）、LANTERN_*、DOOR_*、WINTER_yukitsuri_court（雪吊）和 SNOW_* 只在雪天出现。
可走面和看得见的地面对齐到 1 厘米以内：平的用 walk，圆的用 walk_top，被褥用 drape；改了地面要同时改它们。
夜里：MAT_M8_Ryokan_Lit（亮着灯的纸窗）按图上的颜色亮，MAT_M8_Ryokan_Skin / Room（室内的面和画）自己带一层暖光，远看窗里也是亮的。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m7_rooms", S + "/m7_rooms.py")
R = importlib.util.module_from_spec(spec)
sys.modules["m7_rooms"] = R
spec.loader.exec_module(R)
T, K, X, PG = R.T, R.K, R.X, R.PG

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE = "TEX_M8_Ryokan_"
SHOOT = os.environ.get("M8_SHOOT", "")
SIDES = (-1, 1)
at, fill, ln, dot, shades, write = R.at, R.fill, R.ln, R.dot, R.shades, R.write

# ============================================================================ 字
T.GLYPH.update({
    "ゆ": [[(.24, .84), (.17, .56), (.18, .26), (.30, .42), (.46, .70), (.68, .74), (.86, .56), (.82, .32), (.66, .20), (.48, .26)], [(.55, .96), (.60, .62), (.56, .28), (.40, .04)]],
    "荘": [[(.08, .84), (.92, .84)], [(.34, .97), (.34, .75)], [(.66, .97), (.66, .75)], [(.27, .66), (.27, .03)], [(.08, .60), (.17, .49)], [(.05, .24), (.27, .37)], [(.38, .47), (.97, .47)], [(.68, .67), (.68, .08)], [(.43, .08), (.93, .08)]],
    "温": T._W3 + [[(.42, .93), (.42, .55), (.84, .55), (.84, .93), (.42, .93)], [(.42, .74), (.84, .74)], [(.38, .06), (.38, .41), (.88, .41), (.88, .06)], [(.55, .41), (.55, .06)], [(.71, .41), (.71, .06)], [(.28, .06), (.98, .06)]],
    "泉": [[(.51, .99), (.42, .88)], [(.26, .88), (.26, .55), (.74, .55), (.74, .88), (.26, .88)], [(.26, .71), (.74, .71)], [(.50, .47), (.50, .04), (.40, .09)], [(.13, .39), (.38, .39), (.26, .20), (.07, .07)], [(.84, .43), (.60, .30)], [(.56, .33), (.73, .16), (.95, .05)]],
    "雪": [[(.18, .93), (.82, .93)], [(.08, .66), (.08, .80), (.92, .80), (.92, .66)], [(.50, .93), (.50, .50)], [(.25, .70), (.40, .68)], [(.25, .58), (.40, .56)], [(.60, .70), (.75, .68)], [(.60, .58), (.75, .56)], [(.20, .42), (.80, .42), (.80, .06), (.18, .06)], [(.24, .24), (.80, .24)]],
    "湯": T._W3 + [[(.46, .95), (.46, .62), (.82, .62), (.82, .95), (.46, .95)], [(.46, .78), (.82, .78)], [(.34, .51), (.97, .51)], [(.52, .51), (.43, .35), (.31, .24)], [(.46, .38), (.90, .38), (.86, .10), (.74, .05)], [(.62, .38), (.52, .20), (.35, .07)], [(.76, .36), (.67, .16), (.52, .03)]],
})

# ============================================================================ 贴图
INDIGO, ENJI, GOLD, INK = "#2F4A72", "#9E3B34", "#D8B25C", "#2E2723"


def tex_kawara():
    """本瓦：一格 1.2 m，v 顺坡。烧成的银灰，烟熏的深浅一团一团，几道顺坡的雨痕和亮边。瓦的起伏全是真几何，这里不画缝。"""
    def paint():
        p, up, mid = K.Painter(PRE + "Kawara", 1024, 1.2, "#A4A9AE", seed=811), pi / 2, (.34, .66)
        t = ["#A9AEB3", "#9DA3A9", "#B0B4B7", "#969DA5", "#A6ABAE"]
        p.strokes(120, (.30, .80), (.16, .42), t, ang=(up, .7), brush="wash", alpha=.9, brk=mid)
        p.strokes(420, (.12, .42), (.030, .090), t, ang=(up, .16), brush="dry", grain=.07, jit=.02, brk=(.15, .85))
        p.strokes(70, (.10, .30), (.05, .14), ["#8E969F", "#B9BCBB", "#A2A79F"], ang=(up, .5), brush="wash", alpha=.55, brk=mid)
        p.strokes(260, (.05, .22), (.008, .024), ["#BEC3C6", "#8C949D", "#B4B9BC", "#99A0A6"], ang=(up, .10), brush="leaf", grain=.05, brk=(.1, .9))
        p.strokes(130, (.08, .30), (.0030, .0070), ["#7E868F", "#CDD1D2", "#868E96"], ang=(up, .05), brush="line", brk=(.05, .95))
        p.strokes(90, (.012, .030), (.010, .022), ["#C2C1B0", "#8A9190", "#A9AD98"], ang=(0, 2), brush="dab", brk=(.1, .5))
        return p.render()
    return K.tex(PRE + "Kawara", paint)


def tex_sand():
    """白砂：一格 2 m，u 顺着耙的方向。一道道耙纹：亮脊、暗沟、脊上滚下来的小石粒。"""
    def paint():
        p, r = K.Painter(PRE + "Sand", 1024, 2.0, "#DDD8CB", seed=821), np.random.default_rng(821)
        t = ["#E2DDD0", "#D8D2C4", "#E6E2D6", "#D3CDBF", "#DED8CA"]
        p.strokes(160, (.4, 1.1), (.10, .30), t, ang=(0, .15), brush="wash", alpha=.8, brk=(.3, .7))
        n = 20
        for i in range(n):
            y0 = (i + .5) * 2 / n
            f = lambda x: y0 + .010 * np.sin(x * pi + i * .6)
            for dy, w, c, br, b, k in ((-.030, .036, ["#C3BCAD", "#BDB6A8", "#C9C2B3"], "dry", (0, .35), 1.0), (.012, .044, ["#EDE9DE", "#F1EEE5", "#E8E3D7"], "dry", (.6, 1), 1.0), (.024, .010, ["#F8F6F0", "#F4F1E9"], "leaf", (.8, 1), .7), (-.044, .008, ["#A9A294", "#B1AA9C"], "line", (0, .2), .8)):
                m = int(16 * k)
                x = (np.arange(m) + r.uniform(0, 1)) * 2 / m
                p.strokes(m, (.15, .24), (w * .85, w * 1.15), c, xy=np.stack([x, f(x) + dy + r.normal(0, .002, m)], 1), ang=(0, .02), brush=br, grain=.10, brk=b)
        p.strokes(3600, (.006, .015), (.005, .011), ["#F6F3EA", "#B9B2A4", "#E9E4D7", "#A8A297", "#CFC8BA", "#C2C4C0"], ang=(0, 2), brush="dab", brk=(.1, .9), jit=.04)
        p.strokes(26, (.03, .06), (.012, .022), ["#B08A5E", "#C39A62", "#8E9A72"], ang=(0, 2), brush="leaf", brk=(.2, .8))     # 零星松针和落叶
        return p.render()
    return K.tex(PRE + "Sand", paint)


# ---------------------------------------------------------------------------- 图集：招牌、暖帘、灯笼、亮着的纸窗、屏风、襖绘、浴衣布
CELLS, ART, PAGE = {}, {}, R.PAGE


def cell(name, w, h, base, wrap=False):
    def deco(fn):
        CELLS[name] = (w, h, base, wrap, fn)
        return fn
    return deco


@cell("blank", 64, 64, "#FFFFFF")
def _(p, r, W):
    T.fill(p, 0, 0, 1, 1, ["#FFFFFF"], 2, True, (.5, .5), 0, 0, 1.2)


@cell("kanban", 704, 224, "#5A4030")
def _(p, r, W):
    """木匾：一整块老榉木，字是刻下去填了白粉的。"""
    fill(p, 0, 0, W, 1, ["#6A4A35", "#5E4130", "#745239", "#664733"], n=9, over=1.06, grain=.12)
    R.lay(p, r, 0, 0, W, 1, 90, (.10, .40), (.010, .028), ["#4A3224", "#87634A", "#3F2A1E", "#7A583F"], brush="line", grain=.05, da=.012)
    for x, y in ((.55, .30), (2.70, .72)):
        for k in range(4):
            R.ring(p, x, y, .02 + k * .03, .035 + k * .03, ["#4A3224", "#7A583F"][k % 2], 12)
    for i, c in enumerate("青湾荘"):
        write(p, r, c, .42 + i * .86 + .012, .145 - .014, .70, "#2E1E15", w=.150)
        write(p, r, c, .42 + i * .86, .145, .70, "#F3E9D0", w=.128)
    fill(p, .10, .16, .24, .84, ["#A8463A", "#9C3E34"], n=2, horiz=False, over=1.0)                      # 朱印边款
    for k in range(4):
        dot(p, .17, .27 + k * .155, .055, "#EBD9B4")


@cell("kanban_v", 160, 512, "#E8DCC2")
def _(p, r, W):
    """竖灯箱：和纸底墨字。"""
    fill(p, 0, 0, W, 1, ["#F2E8D0", "#EDE2C8", "#F6EEDA"], n=5, horiz=False, over=1.04)
    write(p, r, "温泉", .070, .720, .170, "#3A2C26", 1.10, True, .13)
    fill(p, .05, .06, W - .05, .50, [ENJI, "#A8443A"], n=4, horiz=False, over=1.0)
    for i, c in enumerate("青湾荘"):
        write(p, r, c, .092, .365 - i * .135, .118, "#F8F0DC", w=.13)


def _noren(base, dark, mark_, side=None):
    def fn(p, r, W):
        fill(p, 0, 0, W, 1, shades([base], (.93, 1.07), 3), n=14, horiz=False, over=1.04, grain=.10)
        R.weave(p, r, W, 700, K.srgb(base) * 1.16, K.srgb(base) * .82)
        R.ring(p, W / 2, .50, .325, .352, mark_, 40)
        write(p, r, "ゆ", W / 2 - .27, .235, .54, mark_, w=.155)
        if side:
            write(p, r, side[0], .10, .58, .20, mark_, w=.115)
            write(p, r, side[1], .10, .30, .20, mark_, w=.115)
            write(p, r, side[0], W - .30, .58, .20, mark_, w=.115)
            write(p, r, side[1], W - .30, .30, .20, mark_, w=.115)
        for k in range(3):                                                                               # 下摆一道青海波似的浪
            for i in range(int(W / .125) + 1):
                q = (i + .5 * (k % 2)) * .125
                R.ring(p, q, .015 + k * .034, .034, .042, mark_ if k < 2 else dark, 9)
        for k in range(26):
            ln(p, r.uniform(0, W), 0, r.uniform(0, W), .02, .004, dark)
    return fn


cell("noren_yu", 640, 288, INDIGO)(_noren(INDIGO, "#22385A", "#F4EEDD", "温泉"))
cell("noren_en", 448, 256, ENJI)(_noren(ENJI, "#7A2A27", "#F6ECD8"))


@cell("noren_mon", 576, 240, "#6B4A3A")
def _(p, r, W):
    """玄关暖帘：柿渋色，四幅布一幅一枚波纹家徽，下摆一道青海波。"""
    fill(p, 0, 0, W, 1, ["#7A5442", "#6E4A39", "#835D49"], n=12, horiz=False, over=1.05, grain=.10)
    R.weave(p, r, W, 600, "#96705A", "#553628")
    for i in range(4):
        _mon(p, W * (i + .5) / 4, .54, .225, "#F2E8D2")
    for k in range(3):
        for i in range(int(W / .10) + 1):
            R.ring(p, (i + .5 * (k % 2)) * .10, .012 + k * .028, .028, .035, "#F2E8D2" if k < 2 else "#553628", 9)


def _mon(p, x, y, q, c):
    """青湾荘的家徽：圆里三道浪。"""
    R.ring(p, x, y, q * .90, q, c, 30)
    for k in range(3):
        w = q * (.66 - .10 * abs(k - 1))
        for s in range(8):
            u = -w + 2 * w * (s + .5) / 8
            at(p, [(x + u, y + (k - 1) * q * .42 + q * .07 * sin(u / q * 6 + k))], w / 4 * 1.5, q * .115, c, math.atan(.42 * cos(u / q * 6 + k)), "flat", da=0.0)


@cell("mon", 96, 96, "#4B5056")
def _(p, r, W):
    """瓦当：巴纹。"""
    fill(p, 0, 0, 1, 1, ["#8E959C", "#878E96"], n=5, over=1.06)
    R.ring(p, .5, .5, .36, .43, "#B9BEC2", 22)
    for a in (0, TAU / 3, 2 * TAU / 3):
        dot(p, .5 + .14 * cos(a), .5 + .14 * sin(a), .20, "#C6CACC")
        for k in range(4):
            t = a + .5 + k * .36
            dot(p, .5 + (.17 + k * .018) * cos(t), .5 + (.17 + k * .018) * sin(t), .15 - k * .030, "#BCC1C4")


@cell("lantern", 640, 256, "#F4E7C6")
def _(p, r, W):
    """灯笼一圈：和纸、竹骨的横影，两面各一个大字。"""
    fill(p, 0, 0, W, 1, ["#F8EDCF", "#F3E5C2", "#FBF2DA"], n=8, over=1.03)
    for x in (W * .25, W * .75):
        write(p, r, "湯", x - .27, .24, .54, "#8E2F2A", w=.150)
    for x in (0, W * .5, W):
        _mon(p, x, .52, .16, "#3A2C26")
    for k in range(15):
        y = (k + .5) / 15
        ln(p, 0, y, W, y, .010, "#D9C492", "line")
        ln(p, 0, y + .018, W, y + .018, .008, "#FFF9E6", "leaf")
    fill(p, 0, 0, W, .05, [INK, "#3A302A"], n=2, over=1.0)
    fill(p, 0, .95, W, 1, [INK, "#3A302A"], n=2, over=1.0)


def _lit(fn=None, dim=1.0):
    """夜里亮着的纸窗。平时是淡淡的米白，夜里着色器把明暗对比拉开，所以人影画得很轻。"""
    def paint(p, r, W):
        a = [K.srgb(c) * dim for c in ("#F6EDD8", "#F2E8D0", "#F9F2E1")]
        T.fill(p, 0, 0, W, 1, a, 9, True, (.4, .6), .008, .03, 1.04)
        for k, q in enumerate((.52, .40, .28)):                                                          # 中间靠下一团灯光
            p.strokes(26, (q, q * 1.6), (q * .55, q * .9), [K.srgb(c) * dim for c in ("#FBF5E4", "#FDF8EA", "#FFFCF2")[k:k + 1]], ang=(0, .5), xy=np.stack([W * .5 + r.normal(0, .10, 26), .46 + r.normal(0, .08, 26)], 1), brush="wash", alpha=.35, brk=(.4, .6))
        for y0, c in ((.97, "#E6D7B6"), (.03, "#EADCBE")):
            p.strokes(20, (.3, .6), (.05, .12), [K.srgb(c) * dim], ang=(0, .06), xy=np.stack([r.uniform(0, W, 20), np.full(20, y0) + r.normal(0, .02, 20)], 1), brush="wash", alpha=.6, brk=(.4, .6))
        p.strokes(110, (.02, .09), (.0016, .0034), ["#E2D3AE", "#FFFDF4"], ang=(.3, 1.2), brush="line", brk=(.2, .8), xy=np.stack([r.uniform(0, W, 110), r.uniform(0, 1, 110)], 1))
        if fn:
            fn(p, r, W)
    return paint


SHADOW = ["#D3C0A0", "#CFBB9A"]


def _person(p, x, y, h, lean=0.0, cup=1, bun=True):
    """纸窗上的人影：坐着，头、发髻、肩、袖。"""
    c = SHADOW
    for k in range(26):                                                                                  # 身子
        q = k / 25
        at(p, [(x + lean * q * h * .3, y + q * h * .54)], h * (.60 - .26 * q ** .8 - .10 * max(q - .8, 0) / .2), h * .055, c[:1], 0, "flat", (.4, .6), da=0.0)
    at(p, [(x + lean * h * .33, y + h * .58)], h * .16, h * .11, c[:1], pi / 2, "flat", da=0.0)
    dot(p, x + lean * h * .36, y + h * .72, h * .225, c[0], 1.12)
    if bun:
        dot(p, x + lean * h * .36 - cup * h * .09, y + h * .82, h * .13, c[1], .9)
    at(p, [(x + cup * h * .20, y + h * .36)], h * .34, h * .11, c, cup * .5, "dab", da=0.0)
    dot(p, x + cup * h * .37, y + h * .46, h * .07, c[1])


cell("lit_a", 288, 288, "#F4EAD3")(_lit())
cell("lit_f", 288, 288, "#DCCDAE")(_lit(None, .80))


@cell("lit_c", 288, 288, "#F4EAD3")
def _(p, r, W):
    _lit(lambda p, r, W: (_person(p, .36, .10, .66, .1, 1), at(p, [(.78, .22)], .34, .035, SHADOW, 0, da=0), at(p, [(.78, .12)], .035, .20, SHADOW, 0, da=0), dot(p, .74, .28, .10, SHADOW[0], .8), dot(p, .86, .27, .06, SHADOW[0])))(p, r, W)


@cell("lit_d", 288, 288, "#F4EAD3")
def _(p, r, W):
    _lit(lambda p, r, W: (_person(p, .24, .10, .58, .15, 1), _person(p, .78, .10, .64, -.1, -1, False), at(p, [(.51, .16)], .24, .030, SHADOW, 0, da=0), dot(p, .51, .23, .09, SHADOW[1], .7)))(p, r, W)


@cell("lit_e", 288, 288, "#F4EAD3")
def _(p, r, W):
    def fn(p, r, W):                                                                                    # 花瓶和一枝梅，旁边一盏行灯
        dot(p, .32, .20, .20, SHADOW[0], 1.0)
        at(p, [(.32, .31)], .10, .07, SHADOW, pi / 2, da=0)
        for a, b in (((.32, .34), (.38, .55)), ((.38, .55), (.30, .78)), ((.38, .55), (.56, .74)), ((.56, .74), (.72, .78))):
            ln(p, *a, *b, .020, SHADOW[1])
        at(p, [(.30, .78), (.36, .66), (.46, .66), (.56, .75), (.64, .78), (.72, .79), (.33, .72), (.50, .70)], .060, .050, SHADOW, 0, "dab", da=1)
        fill(p, .70, .06, .90, .36, ["#FFFDF4"], n=2, over=1.0)
        for x in (.70, .80, .90):
            ln(p, x, .05, x, .37, .014, SHADOW[1])
    _lit(fn)(p, r, W)


@cell("lit_b", 288, 288, "#F4EAD3")
def _(p, r, W):
    def fn(p, r, W):                                                                                    # 半拉着的帘子
        for k in range(9):
            at(p, [(.04 + k * .042, .5)], 1.05, .050, ["#E6D2AA", "#DCC598", "#EDDCB8"][k % 3], pi / 2, "flat", da=.005)
        for k in range(5):
            at(p, [(.80 + k * .042, .5)], 1.05, .050, ["#E6D2AA", "#DCC598", "#EDDCB8"][k % 3], pi / 2, "flat", da=.005)
    _lit(fn)(p, r, W)


@cell("byobu", 1152, 416, "#D9B45E")
def _(p, r, W):
    """六曲金屏风：金箔底、苍松、流水、两只鹤和远远的富士。"""
    T.fill(p, 0, 0, W, 1, ["#DDB964", "#D5AE56", "#E3C172"], 10, True, (.4, .7), .012, .04, 1.03)
    for i in range(25):                                                                                 # 金箔一张张的接缝
        ln(p, i * W / 24, 0, i * W / 24, 1, .005, "#C89F48", "line")
    for j in range(9):
        ln(p, 0, j / 8, W, j / 8, .005, "#C89F48", "line")
    p.strokes(240, (.05, .16), (.02, .07), ["#E9CB80", "#CFA74E", "#E0BD69"], ang=(0, .5), brush="dry", brk=(.3, .9), xy=np.stack([r.uniform(0, W, 240), r.uniform(0, 1, 240)], 1))
    R.fuji(p, r, 1.72, .52, 1.0, .30, "#7F97A2", "#F7F1E2", n=22)
    for x, y, L in ((1.4, .53, .9), (2.0, .50, .7), (.9, .80, .8), (2.3, .84, .6)):
        for k in range(4):
            at(p, [(x + r.normal(0, .05), y + (k - 2) * .024)], L * r.uniform(.6, 1), .040, ["#EBD190", "#E5C67C"], 0, "leaf", da=.01)
    for k in range(13):                                                                                 # 群青的流水，银白的浪线
        y = .04 + k * .018
        u = np.linspace(0, W, 26)
        at(p, np.stack([u, y + .055 * np.sin(u * 2.2 + .5) + .02 * np.sin(u * 5)], 1), .16, .024, ["#33587E", "#3E6A92", "#2B4C70"], 0, "flat", da=.10)
    for k in range(6):
        u = np.linspace(0, W, 34)
        at(p, np.stack([u, .055 + k * .036 + .055 * np.sin(u * 2.2 + .5) + .02 * np.sin(u * 5)], 1), .10, .005, "#E8EDE8", 0, "line", da=.12)

    def bough(P, w):
        for a in P[1:-1]:
            dot(p, *a, w * .98, "#5A4030")
        for a, b in zip(P[:-1], P[1:]):
            ln(p, *a, *b, w, "#5A4030", "dry")
            ln(p, a[0], a[1] + w * .25, b[0], b[1] + w * .25, w * .25, "#8A6A4C", "leaf")
    bough([(.10, .16), (.22, .38), (.16, .58), (.36, .74), (.62, .80), (.86, .76)], .055)
    bough([(.22, .40), (.46, .48), (.66, .46)], .034)
    bough([(2.72, .14), (2.60, .36), (2.66, .56), (2.46, .70), (2.24, .70)], .046)
    for x, y, s in ((.12, .66, .8), (.30, .84, 1.0), (.55, .90, 1.0), (.82, .84, .9), (.98, .74, .6), (.48, .56, .8), (.68, .53, .7), (.04, .50, .6), (2.70, .66, .8), (2.50, .80, 1.0), (2.28, .78, .8), (2.14, .69, .55), (2.74, .42, .5)):
        for k in range(3):
            at(p, [(x + (k - 1) * .062 * s, y - .02 * abs(k - 1))], .150 * s, .085 * s, ["#3E6A4C", "#355E44"], 0, "dab", da=.1)
        for k in range(9):
            at(p, [(x + r.normal(0, .06) * s, y + r.normal(.012, .018) * s)], .060 * s, .012, ["#6F9A62", "#5B8A56", "#2C4E3A"], pi / 2 + r.normal(0, .7), "leaf")
    for x, y, s, f in ((1.20, .62, 1.0, 1), (1.02, .36, 1.25, -1)):                                      # 鹤
        for a in (.42, .10, -.18):
            at(p, [(x - f * .05 * s, y + .035 * s * (a + .3))], .20 * s, .046 * s, "#FBF7EC", pi - f * a if f > 0 else a, "leaf", da=0, flip=False)
        dot(p, x, y, .080 * s, "#FBF7EC", .62)
        ln(p, x + f * .03 * s, y + .01 * s, x + f * .13 * s, y + .075 * s, .014 * s, "#2F2A28")
        dot(p, x + f * .137 * s, y + .083 * s, .020 * s, "#C23B2E")
        ln(p, x + f * .14 * s, y + .078 * s, x + f * .178 * s, y + .070 * s, .006 * s, "#5E5A50")
        at(p, [(x - f * .12 * s, y - .012 * s)], .09 * s, .020 * s, "#2F2A28", pi if f > 0 else 0, "leaf", flip=False)
        ln(p, x - f * .06 * s, y - .02 * s, x - f * .15 * s, y - .045 * s, .005 * s, "#3A3430")


@cell("fusuma_ume", 1024, 448, "#E6DCC4")
def _(p, r, W):
    """四幅连着的襖绘：淡银的雪空、一树红白梅、雪压的竹。"""
    fill(p, 0, 0, W, 1, ["#E8DFC8", "#E2D8BF", "#EEE7D4"], n=10, over=1.05)
    for x, y, L in ((.5, .80, 1.0), (1.5, .70, 1.2), (1.9, .88, .8), (1.0, .52, .8)):
        R.cloudband(p, r, x - L / 2, x + L / 2, y, .045, "#F4EFE1", 6)
    for x, y, L in ((.8, .20, 1.7), (1.8, .16, 1.3), (.3, .13, .9)):                                     # 雪坡
        for k in range(5):
            at(p, [(x, y - k * .034)], L * (.7 + k * .12), .060, ["#F7F4EA", "#F1ECDF", "#E6E3D8"], 0, "leaf", da=.01)

    def br(P, w):
        for a in P[1:-1]:
            dot(p, *a, w * .98, "#4E3A32")
        for a, b in zip(P[:-1], P[1:]):
            ln(p, *a, *b, w, "#4E3A32", "dry")
            ln(p, a[0], a[1] + w * .36, b[0], b[1] + w * .36, w * .34, "#F4F1E8", "leaf")
        return [np.array(a) * (1 - t) + np.array(b) * t for a, b in zip(P[:-1], P[1:]) for t in (.2, .5, .8)]
    tips = br([(.34, .14), (.40, .34), (.32, .52), (.46, .68), (.70, .76), (.98, .74)], .052)[5:]
    tips += br([(.36, .50), (.22, .66), (.10, .72)], .026) + br([(.46, .68), (.52, .86), (.64, .95)], .024) + br([(.70, .76), (.86, .60), (1.06, .56)], .024) + br([(.98, .74), (1.16, .84), (1.30, .82)], .020)
    for q in tips:
        for k in range(3):
            x, y = q + r.normal(0, .026, 2)
            R.petals(p, r, x, y, r.uniform(.034, .054), ["#D9695E", "#F4E9E4", "#E58C84"][int(r.integers(3))], "#E8C25A")
    for x, h in ((1.72, .82), (1.86, .92), (1.98, .74), (2.14, .86)):
        for k in range(7):
            ln(p, x + .02 * sin(k), .14 + h * k / 7, x + .02 * sin(k + 1), .14 + h * (k + .94) / 7, .024, ["#8CA07C", "#7D9270"][k % 2])
        for k in range(8):
            y = .30 + r.uniform(0, h - .16)
            a = r.choice([-.5, -.8, pi + .5, pi + .8])
            at(p, [(x + .06 * cos(a), y + .06 * sin(a))], .13, .026, ["#6E8C66", "#86A078"], a, "leaf", flip=False)
            if k % 2:
                at(p, [(x + .05 * cos(a), y + .06 * sin(a) + .013)], .10, .016, "#F8F6EE", a, "leaf", flip=False)
    p.strokes(150, (.008, .018), (.008, .016), ["#FFFFFF", "#FBF9F2"], ang=(0, 1), brush="dab", brk=(.6, .9), xy=np.stack([r.uniform(0, W, 150), r.uniform(.2, 1, 150)], 1))


@cell("kakejiku", 176, 512, "#EFE7D3")
def _(p, r, W):
    """挂轴：一个「雪」字，下面一只小小的南天果盘。"""
    fill(p, 0, 0, W, 1, ["#F2EAD8", "#ECE3CD"], n=5, horiz=False, over=1.04)
    write(p, r, "雪", .055, .56, .235, "#2A2422", w=.112)
    write(p, r, "月花", .245, .36, .070, "#4A403A", 1.15, True, .13)
    fill(p, .055, .335, .095, .375, ["#B23A2E"], n=1, over=1.0)
    R.fuji(p, r, .17, .10, .30, .085, "#8FA3AE", "#F8F4EA", n=12)
    R.cloudband(p, r, .02, .32, .10, .014, "#E2D8C2", 5)


@cell("food", 384, 384, "#FFFFFF")
def _(p, r, W):
    """菜：三乘三，一格一样，贴在碗碟的圆面上。"""
    c = lambda i, j: ((i + .5) / 3, (j + .5) / 3)

    def base(i, j, cols):
        x, y = c(i, j)
        for a in range(5):
            at(p, [(x, y + (a - 2) * .060)], .34, .075, cols, 0, "flat", da=0)
        return x, y
    x, y = base(0, 0, ["#F4F1E6", "#EDE9DC"])                                                            # 刺身：鲷、鲔、萝卜丝、紫苏
    for k in range(4):
        at(p, [(x - .055 + k * .022, y + .035)], .090, .030, ["#C9433E", "#B83A38"], 1.1, "flat", da=0)
        at(p, [(x + .005 + k * .022, y - .045)], .090, .030, ["#F4D9CC", "#EFC5B6"], 1.1, "flat", da=0)
    at(p, [(x - .07, y - .05), (x - .05, y - .075)], .075, .045, "#5F8A50", .6, "leaf")
    dot(p, x + .085, y + .04, .030, "#9DBB62")
    x, y = base(1, 0, ["#D9883E", "#E09A4C"])                                                            # 天妇罗
    for k in range(5):
        at(p, [(x - .07 + k * .035, y + r.normal(0, .02))], .13, .042, ["#EDBE6E", "#F2CB82", "#E3AA56"], 1.2, "dry", da=.2)
    x, y = base(2, 0, ["#8A5A34", "#7A4E2E"])                                                            # 煮物
    for dx, dy, q, cc in ((-.05, .03, .07, "#D9772E"), (.03, .05, .06, "#EAD9B0"), (.05, -.03, .07, "#5C7E46"), (-.03, -.05, .065, "#B98A54"), (0, 0, .05, "#D9772E")):
        dot(p, x + dx, y + dy, q, cc)
    x, y = base(0, 1, ["#F6F3EA", "#F1EDE1"])                                                            # 白饭黑芝麻和梅干
    p.strokes(26, (.008, .014), (.005, .008), ["#3A3430"], xy=np.stack([x + r.normal(0, .045, 26), y + r.normal(0, .045, 26)], 1), ang=(0, 2), brush="dab")
    dot(p, x, y, .050, "#C23B38")
    x, y = base(1, 1, ["#C99A52", "#D2A660"])                                                            # 味噌汤
    for k in range(5):
        dot(p, x + r.normal(0, .045), y + r.normal(0, .045), .038, ["#F5EFDD", "#7E9C5A"][k % 2], .8)
    x, y = base(2, 1, ["#E9E4D4", "#E2DCCA"])                                                            # 玉子烧、渍物
    for k in range(3):
        at(p, [(x - .05 + k * .035, y + .025)], .060, .034, ["#F0C64E", "#EAB93E"], pi / 2, "flat", da=0)
    for k in range(6):
        dot(p, x + .045 + r.normal(0, .02), y - .045 + r.normal(0, .016), .034, ["#B46AA0", "#E8D25A", "#7FA85C"][k % 3])
    x, y = base(0, 2, ["#B9562E", "#C4632F"])                                                            # 锅物：豆腐、葱、白菜、菇、蟹
    for k in range(17):
        a, q = k * 2.4, .115 * math.sqrt((k + .5) / 17)
        dot(p, x + q * cos(a), y + q * sin(a), .052, ["#F6F1E2", "#A9C46E", "#E9A54A", "#8A6246", "#E0573C"][k % 5], .8, a)
    x, y = base(1, 2, ["#DAD2BC", "#CFC6AE"])                                                            # 盐烤香鱼
    at(p, [(x, y)], .24, .062, ["#B58A54"], .5, "leaf", da=0)
    at(p, [(x + .004, y + .012)], .20, .022, ["#D9B57C"], .5, "leaf", da=0)
    dot(p, x + .070, y - .060, .046, "#E8D25A")
    x, y = base(2, 2, ["#6E8F4E", "#64864A"])                                                            # 抹茶
    R.ring(p, x, y, .05, .07, "#A9C078", 14)
    R.ring(p, x, y, .10, .115, "#4E7040", 18)


@cell("guide", 224, 288, "#EADFC6")
def _(p, r, W):
    """木牌：汤的指引，一个温泉记号。"""
    fill(p, 0, 0, W, 1, ["#D9BC8C", "#D0B07E", "#E0C598"], n=6, over=1.05)
    for k in range(3):
        for s in range(6):
            q = s / 5
            at(p, [(W * .5 + (k - 1) * .16 + .035 * sin(q * 6), .52 + q * .30)], .085, .046, ENJI, pi / 2 - .5 * cos(q * 6), "flat", da=0)
    for t in np.linspace(pi * .92, TAU + pi * .08, 16):
        at(p, [(W * .5 + .27 * cos(t), .50 + .17 * sin(t))], .075, .050, ENJI, t + pi / 2, "flat", da=0)
    write(p, r, "温泉", .20, .10, .17, INK, 1.12, w=.13)


def yk(name, base, fn):
    cell("yk_" + name, 192, 192, base, True)(fn)


def _seigai(p, r, W):
    n = 3
    s = 1 / n
    for j in range(2 * n + 1, -2, -1):
        for i in range(-1, n + 1):
            x, y = (i + (.5 if j % 2 else 0)) * s + s / 2, j * s / 2
            for k, c in ((.50, "#F2EDDF"), (.43, INDIGO), (.33, "#F2EDDF"), (.27, INDIGO), (.16, "#F2EDDF")):
                dot(p, x, y, 2 * k * s, c)


def _bamboo(p, r, W):
    fill(p, 0, 0, 1, 1, ["#F1EDE0", "#ECE7D8"], n=6, horiz=False)
    for x in (.18, .52, .84):
        for k in range(5):
            ln(p, x, k * .2 + .01, x, k * .2 + .19, .030, ["#7FA071", "#6F9163"][k % 2])
        for k in range(9):
            a = r.choice([-.6, pi + .6, -.9, pi + .9])
            y = r.uniform(0, 1)
            at(p, [(x + .08 * cos(a), y + .08 * sin(a))], .17, .040, ["#4F7A56", "#6E9468"], a, "leaf", flip=False)


def _ajisai(p, r, W):
    fill(p, 0, 0, 1, 1, ["#EFE9E4", "#E8E1DE"], n=6, horiz=False)
    for x, y, c in ((.26, .30, "#8C7FB4"), (.74, .72, "#6F8FC0"), (.76, .20, "#B48DB0"), (.24, .80, "#7F98C8")):
        at(p, [(x + .15, y - .12), (x - .15, y - .13)], .20, .10, "#6E9468", .5, "leaf")
        for k in range(20):
            a, q = k * 2.4, .135 * math.sqrt((k + .5) / 20)
            R.petals(p, r, x + q * cos(a), y + q * sin(a), .075, shades([c], (.90, 1.15), 4)[k % 4], "#F6F1E0", 4, .8)


def _kingyo(p, r, W):
    fill(p, 0, 0, 1, 1, ["#C9DDE0", "#BFD5DA", "#D3E4E4"], n=7)
    for x, y in ((.2, .6), (.7, .1), (.55, .85)):
        R.ring(p, x, y, .10, .112, "#F4F6F0", 16)
        R.ring(p, x, y, .16, .168, "#E4EEEC", 20)
    for x, y, a, c in ((.30, .28, .5, "#D8503C"), (.74, .56, 2.6, "#E0704A"), (.30, .82, -.5, "#C9402F")):
        u = A3(cos(a), sin(a), 0)
        for t in (-.55, 0, .55):
            at(p, [(x - .13 * cos(a + t), y - .13 * sin(a + t))], .15, .062, shades([c], (1.05, 1.18)), a + t, "leaf", flip=False, da=.05)
        at(p, [(x, y)], .17, .095, c, a, "dab", da=0)
        dot(p, x + .06 * u[0], y + .06 * u[1], .026, "#2F2A28")
        at(p, [(x, y)], .10, .022, "#F8E9DC", a, "leaf")


yk("nami", INDIGO, _seigai)
yk("take", "#EFEADD", _bamboo)
yk("ajisai", "#ECE5E0", _ajisai)
yk("kingyo", "#C9DDE0", _kingyo)


def pack():
    x = y = row = 0
    for n, (w, h, *_r) in sorted(CELLS.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
        if x + w > PAGE:
            x, y, row = 0, y + row, 0
        ART[n] = (x, y, w, h)
        x, row = x + w, max(row, h)
    if y + row > PAGE:
        raise ValueError("图集放不下：需要 %d" % (y + row))


pack()


def tex_art():
    def paint():
        pages = [np.ones((PAGE, PAGE, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = .5
        for i, (n, (x, y, w, h)) in enumerate(ART.items()):
            _w, _h, base, wrap, fn = CELLS[n]
            for pg, a in zip(pages, R.painted("M8_" + n, (w, h), (w / h, 1.0), base, wrap, 860 + i, lambda p: fn(p, np.random.default_rng(90 + i), w / h))):
                pg[y:y + h, x:x + w] = a
        return R.store(PRE + "Art", pages)
    return K.tex(PRE + "Art", paint)


MINE = [False]


def cuv(cell_, st):
    """格内 0–1 → 图集坐标。自己图集里有的用自己的，没有的去 m7_rooms 的图集找。"""
    MINE[0] = cell_ in ART
    x, y, w, h = (ART if MINE[0] else R.ATLAS)[cell_]
    st = np.clip(np.asarray(st, float), 0, 1)
    return np.stack([(x + 2 + st[..., 0] * (w - 4)) / PAGE, (y + 2 + st[..., 1] * (h - 4)) / PAGE], -1)


R.cuv = cuv


# ============================================================================ 材质（18 种以内；页面按 wb_web 重建，这里的节点只为检查图）
# 灯：离镜头最近的六盏，乘法照亮，公式同网页 light.js 的 wbLampMul。出夜景前由 set_night 填位置
def _group(name, build):
    g = bpy.data.node_groups.get(name)
    if g is None:
        g = bpy.data.node_groups.new(name, "ShaderNodeTree")
        g.interface.new_socket(name="Out", in_out="OUTPUT", socket_type="NodeSocketColor")
        nt = K.B.NT.__new__(K.B.NT)
        nt.t, nt.x = g, 0
        o = nt.node("NodeGroupOutput")
        nt.link(build(nt), o.inputs[0])
    return g


def _night(nt):
    return nt.node("ShaderNodeValue", name="NIGHT", label="NIGHT").outputs[0]


def _lamps(nt):
    pos, k = nt.node("ShaderNodeNewGeometry").outputs["Position"], 0.0
    for i in range(6):
        c = nt.node("ShaderNodeCombineXYZ", name="LAMP%d" % i)
        for q in range(3):
            c.inputs[q].default_value = (0, 0, -1e4)[q]
        w = nt.node("ShaderNodeValue", name="REACH%d" % i)
        w.outputs[0].default_value = 1.0
        d = nt.node("ShaderNodeVectorMath", operation="DISTANCE")
        nt.link(pos, d.inputs[0])
        nt.link(c.outputs[0], d.inputs[1])
        q = nt.math("SUBTRACT", 1.0, nt.math("DIVIDE", d.outputs["Value"], w.outputs[0]))
        s = nt.math("ADD", nt.math("ADD", nt.math("MULTIPLY", nt.smooth(q, 0, .22), .13), nt.math("MULTIPLY", nt.smooth(q, .34, .50), .50)), nt.math("MULTIPLY", nt.smooth(q, .70, .84), .45))
        k = nt.math("MAXIMUM", k, s)
    v = nt.node("ShaderNodeCombineXYZ")
    for q, f in enumerate((5.6, 3.1, .75)):
        nt.link(nt.math("ADD", 1.0, nt.math("MULTIPLY", k, f)), v.inputs[q])
    return v.outputs[0]


def grp(nt, name, build):
    n = nt.node("ShaderNodeGroup")
    n.node_tree = _group(name, build)
    return n.outputs[0]


_paint = K.paint_light
MODE = [None]
MOON = dict(shade=(.075, .12, .255), mid=(.21, .30, .52), light=(.38, .50, .76), bounce=(.08, .125, .25))
# 室内的面白天有从窗口漫进来的光，夜里有一屋子的暖光，不靠页面那六盏灯，所以远看窗里也是亮的；/ wl 是抵掉页面随后再乘的灯光，免得过曝。
# 室内物件的 u 整体挪了 1200 米（各种贴图一格的整数倍，花样不变），共用的木、布、漆材质靠这个分出屋里屋外。
IN_U = 1200.0
WARM_DAY, WARM_NIGHT = (.60, .55, .47), (1.02, .69, .37)
# 页面夜里会把不够暖的颜色往月光蓝里拉（light.js 的 wbMoonlit），深色地板会发紫；这里先反着补一份，拉完正好落在想要的颜色上。
ROOM_GLSL = ("{ vec3 wl = wbLampMul(P), wt = base * mix(vec3(.60, .55, .47), vec3(1.02, .69, .37), wbNight) * (1.0 - occ * .55) * (.98 + .10 * N.z - .09 * N.y + .05 * N.x), wc = wt; float wy = dot(wt, vec3(.2126, .7152, .0722)); "
             "if (dot(c * wl, vec3(.2126, .7152, .0722)) < wy) { float wh = wbNight * wbNight * .66 * (1.0 - min(clamp((wl.r - 1.0) / 3.2, 0.0, 1.0) * wbNight * 2.4, 1.0)), w0 = 0.0, w1 = wh; if (wh > .01) for (int i = 0; i < 5; i++) { float wa = (w0 + w1) * .5; "
             "wc = (wt - vec3(.50, .92, 1.75) * (wa * wy / (1.0 - .1093 * wa))) / (1.0 - wa); if (wh * (1.0 - smoothstep(.12, .34, wc.r - wc.b)) > wa) w0 = wa; else w1 = wa; } c = wc / wl; } }")
IN_GLSL = "if (wbUV.x > 600.0) " + ROOM_GLSL
LIT_GLSL = "{ vec3 wl = wbLampMul(P); c = max(c, base * vec3(.86, .82, .74) * (1.0 - wbNight)); c = mix(c, pow(tx.rgb, vec3(2.2, 3.0, 4.4)) * wbTint * vec3(1.22, .92, .58) / max(wl * .55, vec3(1.0)), wbNight * .96); }"
LAMP_GLSL = R.LAMP_GLSL + " c = max(c, base * vec3(.95, .87, .72) * (1.0 - wbNight));"


def paint_light(nt, base, brk, **k):
    """m4_kit 的三段色阶，外加夜里那一套，和本包三种会自己亮的材质。"""
    night = grp(nt, "WB_NIGHT", _night)
    day, dark = _paint(nt, base, brk, **k), _paint(nt, base, brk, **{**k, **MOON})
    lamp = grp(nt, "WB_LAMPS", _lamps)
    out = nt.mix(night, day, nt.mix(1.0, dark, lamp, "MULTIPLY"))
    if MODE[0] in ("room", "inside"):
        amb = nt.mix(1.0, base, nt.mix(night, (*WARM_DAY, 1), (*WARM_NIGHT, 1)), "MULTIPLY")
        g = nt.node("ShaderNodeSeparateXYZ")
        nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
        f = nt.math("ADD", nt.math("ADD", .98, nt.math("MULTIPLY", g.outputs[2], .10)), nt.math("ADD", nt.math("MULTIPLY", g.outputs[1], -.09), nt.math("MULTIPLY", g.outputs[0], .05)))
        f = nt.math("MULTIPLY", f, nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", K.attr(nt, "occ"), .55)))
        v = nt.node("ShaderNodeVectorMath", operation="SCALE")
        nt.link(amb, v.inputs[0])
        nt.link(f, v.inputs["Scale"])
        on = 1.0
        if MODE[0] == "inside":
            u = nt.node("ShaderNodeSeparateXYZ")
            nt.link(nt.node("ShaderNodeUVMap", uv_map="UVMap").outputs[0], u.inputs[0])
            on = nt.math("GREATER_THAN", u.outputs[0], 600.0)
        out = nt.mix(on, out, v.outputs[0], "LIGHTEN")
    elif MODE[0] == "lit":
        g = nt.node("ShaderNodeSeparateColor")
        nt.link(base, g.inputs[0])
        v = nt.node("ShaderNodeCombineColor")
        for i, (e, f) in enumerate(((2.2, 1.22), (3.0, .92), (4.4, .58))):
            nt.link(nt.math("MULTIPLY", nt.math("POWER", g.outputs[i], e), f), v.inputs[i])
        out = nt.mix(nt.math("SUBTRACT", 1.0, night), out, nt.mix(1.0, base, (.86, .82, .74, 1), "MULTIPLY"), "LIGHTEN")
        out = nt.mix(nt.math("MULTIPLY", night, .96), out, v.outputs[0])
    elif MODE[0] == "glow":
        out = nt.mix(1.0, out, nt.mix(1.0, base, (.95, .87, .72, 1), "MULTIPLY"), "LIGHTEN")
        out = nt.mix(night, out, nt.mix(1.0, base, (1.25, .84, .46, 1), "MULTIPLY"))
    elif MODE[0] == "snow":
        pass
    return out


K.paint_light = paint_light


def mode(m, fn, *a, **k):
    MODE[0] = m
    try:
        return fn(*a, **k)
    finally:
        MODE[0] = None


class Mats(T.Mats):
    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        art, paper, water = tex_art(), R.tex_paper(), K.tex("TEX_M4_Stonehouse_Water")
        for k, (c, b), span, web in (("wood", K.tex("TEX_M4_Props_Wood"), (2.0, 1.0), {}), ("dark", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}), ("cloth", R.tex_cloth(), .8, dict(side="double")), ("paint", R.tex_glaze(), 1.0, {}),
                                     ("metal", R.tex_metal(), .8, {}), ("straw", K.tex("TEX_M4_Cottage_Thatch"), 1.2, dict(side="double")), ("weave", R.tex_weave(), .4, dict(side="double"))):
            self.put(k, mode("inside", K.mat_paint, N8 + k.capitalize(), c, b, span), K.mean_hex(c), dict(web, tail=IN_GLSL))
        self.put("lamp", mode("glow", K.mat_paint, N8 + "Light", *paper, .5), K.mean_hex(paper[0]), dict(glow=1, glowColor="#FFD9A0", side="double", tail=LAMP_GLSL))
        self.put("tile", K.mat_paint(N8 + "Kawara", *tex_kawara(), 1.2), K.mean_hex(tex_kawara()[0]))
        self.put("stone", mode("inside", K.mat_paint, N8 + "Stone", *K.tex("TEX_M4_Stone"), 1.6), K.mean_hex(K.tex("TEX_M4_Stone")[0]), dict(tail=IN_GLSL))
        self.put("sand", K.mat_paint(N8 + "Sand", *tex_sand(), 2.0), K.mean_hex(tex_sand()[0]))
        self.put("plaster", mode("inside", K.mat_paint, N8 + "Plaster", *K.tex("TEX_M4_Cottage_Plaster"), 2.0), K.mean_hex(K.tex("TEX_M4_Cottage_Plaster")[0]), dict(tail=IN_GLSL))
        self.put("art", mode("inside", K.mat_paint, N8 + "Art", *art, 1.0), np.ones(3), dict(side="double", tail=IN_GLSL))
        self.put("lit", mode("lit", K.mat_paint, N8 + "Lit", *art, 1.0), np.ones(3), dict(tail=LIT_GLSL))
        self.put("atlas", mode("room", K.mat_paint, N8 + "Room", *R.tex_atlas(), 1.0), np.ones(3), dict(side="double", tail=ROOM_GLSL))
        self.put("skin", mode("room", R.mat_skin), np.ones(3), dict(tail=ROOM_GLSL))
        self.list[-1].name = N8 + "Skin"
        self.put("water", K.mat_paint(N8 + "Water", *water, 2.4), K.mean_hex(water[0]))
        self.put("snow", _mat_snow(), np.ones(3))
        for a, b in (("trim", "paint"), ("glass", "paint"), ("pane", "paint"), ("plant", "art"), ("signcloth", "art"), ("wall", "plaster")):
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


N8 = "MAT_M8_Ryokan_"


def _mat_snow():
    m, nt = K.B.new_mat("MAT_M8_Snow")
    c = nt.node("ShaderNodeRGB")
    c.outputs[0].default_value = (*K.to_lin("#F1F5FA"), 1)
    nt.emit(nt.haze(paint_light(nt, c.outputs[0], K.red(nt, c.outputs[0]), amp=.02, b1=(.42, .95), b2=(.95, 1.35), shade=(.50, .62, .82), bounce=(.56, .64, .78), mid=(.90, .93, .98), light=(1.06, 1.05, 1.02), wear=False)))
    m["wb_web"] = json.dumps(dict(flat="#F1F5FA"))
    return m


# ============================================================================ 装配
CEDAR, CEDAR2, HINOKI, HINOKI2, LACQ, PLAS, KAWARA = "#5B4334", "#6B4F3C", "#D9B482", "#C99F6C", "#3A2B26", "#F0E9DA", "#707984"
STONE, MOSS, BAMBOO, SNOWC = "#B9B4A8", "#6F8A4C", "#BFA868", "#FFFFFF"
SOFT = ("lit", "lamp", "art", "atlas", "snow", "cloth", "water")
OG = {}


class Asm(R.Asm):
    def put(self, p, mat="wood", col="#FFFFFF", j=.02, **k):
        if mat == "atlas" and MINE[0]:
            mat = "art"
        elif mat == "plant":
            p.uv = np.tile(cuv("blank", (.5, .5)), (sum(map(len, p.F)), 1))
            return T.Asm.put(self, p, "plant", col, j, **k)
        return super().put(p, mat, col, j, **k)

    def wp(self, p):
        """局部 → 世界。"""
        r, t = self.st[-1]
        return r @ np.asarray(p, float) + t

    def yaw(self):
        r = self.st[-1][0]
        return math.atan2(r[1, 0], r[0, 0])

    def seat(self, x, y, z, yaw=0.0):
        self.marks.append(("seat", self.wp((x, y, z)), yaw + self.yaw()))

    def solid(self, x0, x1, y0, y1, h):
        """家具的碰撞盒，按当前局部坐标给。h 离局部地面的高；矮家具也给到 .62，比抬脚高，走过去是绕开。"""
        c = self.wp((0, 0, 0))
        col(x0, x1, y0, y1, 0, float(c[2]) + h, self.yaw(), (float(c[0]), float(c[1]), 0.0))

    def mark(self, kind, p, yaw=0.0, **kw):
        self.marks.append((kind, self.wp(p), yaw + self.yaw(), kw))

    def done(self, coll, at=(0, 0, 0), sharp=40, **props):
        """at 是物体原点（转轴），几何一律按世界坐标给。"""
        o = A3(*at)
        self.V = [v - o for v in self.V]
        if self.name in ("RYOKAN_in", "RYOKAN_props"):
            ins = {T.M.idx[q] for q in ("wood", "dark", "cloth", "paint", "metal", "straw", "weave", "stone", "plaster", "art")}
            self.uv = [u + [IN_U, 0] if m[0] in ins else u for u, m in zip(self.uv, self.m)]
        og = np.concatenate(self.og)
        ob = T.Asm.done(self, coll, at, None, 0, sharp)
        OG[ob.name] = og
        for k, v in props.items():
            ob[k] = v
        MARKS.extend(self.marks)
        print("  %-18s 三角 %6d  材质 %d" % (ob.name, self.tris, len(ob.data.materials)), flush=True)
        return ob


MARKS, COLS, WALKS = [], [], []


def col(x0, x1, y0, y1, z0, z1, yaw=0.0, c=None):
    """碰撞盒（世界坐标）。给 c 时 x0…y1 是以 c 为中心、转了 yaw 的局部尺寸。"""
    COLS.append((x0, x1, y0, y1, z0, z1, yaw, c))


def walk(name, *polys):
    WALKS.append((name, polys))


def walk_top(name, p, lo=.0, nz=.05):
    """圆鼓鼓的东西（步石、苔岛、沓脱石）：朝上的那些面原样登记成可走面，脚正好落在看得见的地方。"""
    out = []
    for f in p.F:
        q = p.V[list(f)]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        if n[2] > nz * np.linalg.norm(n) and q[:, 2].max() > lo:
            out.append(q)
    walk(name, *out)


def drape(name, a, k0, x0, x1, y0, y1, nx, ny, sink=.012):
    """软的东西（被褥）：把第 k0 块以后建的面蒙上一张网格当可走面，脚微微陷进去一点。"""
    V, F = np.concatenate(a.V), []
    for L, n in zip(a.L[k0:], a.T[k0:]):
        F += [tuple(int(i) for i in f) for f in np.split(L, np.cumsum(n)[:-1])]
    bvh = BVHTree.FromPolygons([K.Vector(v) for v in V], F)
    xs, ys = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    Z = np.full((ny + 1, nx + 1), np.nan)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            p = bvh.ray_cast(K.Vector((x, y, 2.0)), K.Vector((0, 0, -1)), 3.0)[0]
            if p:
                Z[j, i] = p.z - sink
    out = []
    for j in range(ny):
        for i in range(nx):
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            if not any(np.isnan(Z[c]) for c in q):
                P = [(xs[i_], ys[j_], Z[j_, i_]) for j_, i_ in q]
                out += [P[:3], [P[0], P[2], P[3]]]
    walk(name, *out)


def rect(x0, x1, y0, y1, z, z1=None):
    """水平矩形；给 z1 时沿 +y 从 z 升到 z1。"""
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z if z1 is None else z1), (x0, y1, z if z1 is None else z1)]


def bake(obs):
    """几件东西互相遮挡着烘。被压条盖住的顶点压缩掉全黑的一头，发光件、布、画不吃重影。"""
    for ob in obs:
        if ob.name.startswith(("SNOW", "WATER")):
            continue
        R._bake(ob, dist=.95, rays=40, floor=True, others=[q for q in obs if q is not ob and not q.name.startswith(("SNOW", "WATER"))])
        me = ob.data
        v = np.empty(len(me.vertices), np.float32)
        me.attributes["occ"].data.foreach_get("value", v)
        v = np.where(v > .40, .40 + (v - .40) * .32, v) * np.minimum(OG[ob.name] * 1.2, 1.0)
        mi, st, vi = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32), np.empty(len(me.loops), np.int32)
        me.polygons.foreach_get("material_index", mi)
        me.polygons.foreach_get("loop_total", st)
        me.loops.foreach_get("vertex_index", vi)
        soft = {T.M.idx[q] for q in SOFT}
        s = np.array([T.M.list.index(m) in soft for m in me.materials])
        v[np.unique(vi[np.repeat(s[mi], st)])] *= .45
        me.attributes["occ"].data.foreach_set("value", v)


# ============================================================================ 积雪：圆鼓鼓的雪盖，屋面、横杆、小件三种做法；冰柱
SR, SC = None, None                                                                        # SNOW_roof / SNOW_court 两个攒件


def snow_put(a, p):
    p.box_uv()
    T.Asm.put(a, p, "snow", "#FFFFFF", 0, smooth=True)


def snow_bar(a, p0, p1, w, h=.10, over=.03, segs=None, z=0.0):
    """压在横木、栏杆、墙头上的一条雪。p0–p1 是木头上表面中线。"""
    p0, p1 = A3(*p0) + [0, 0, z], A3(*p1) + [0, 0, z]
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / max(L, 1e-6)
    s = unit(np.cross([0, 0, 1], d))
    n = segs or max(1, int(L / .9))
    t = np.linspace(0, 1, n + 1)
    b, r = w / 2 + over, a.rng
    sec = [(-b, -.018), (-b * 1.02, h * .45), (-b * .62, h * .92), (b * .62, h * .92), (b * 1.02, h * .45), (b, -.018)]
    V, F = [], []
    for i, q in enumerate(t):
        e = .55 if i in (0, n) else 1.0
        k = (1 + r.normal(0, .13)) * (.72 if i in (0, n) else 1.0)
        for x, y in sec:
            V.append(p0 + (p1 - p0) * q + d * (over * (-1 if i == 0 else 1 if i == n else 0)) * (1 if y < h * .5 else .2) + s * x * (e if y > h * .5 else 1) + A3(0, 0, max(y, 0) * k + min(y, 0)))
    m = len(sec)
    for i in range(n):
        F += [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for j in range(m - 1)]
    F += [tuple(range(m)), tuple(n * m + j for j in range(m - 1, -1, -1))]
    p = K.Piece(np.array(V), F)
    f = p.F[2]
    if np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]])[2] < 0:
        p.F = [q[::-1] for q in p.F]
    snow_put(a, p)


def snow_cap(a, x, y, z, rx, ry=None, h=.10, n=9, yaw=0.0):
    """小件顶上一团圆雪：石灯笼、石头、桩头、松盘。"""
    ry = ry or rx
    pr = [(1.0, -.02), (1.05, .30 * h), (.88, .72 * h), (.48, .97 * h), (.02, h)] if rx > .1 else [(1.0, -.01), (1.0, .55 * h), (.45, h)]
    p = K.lathe(pr, n, a.rng, .035)
    p = K.Piece(p.V, p.F + [tuple(range((len(pr) - 1) * n, len(pr) * n))])
    snow_put(a, p.size(rx, ry, 1).turn(0, 0, yaw).move(x, y, z))


def icicle(a, x, y, z, L, r):
    q = a.rng.uniform(0, TAU)
    V = [(x + r * cos(q + k * TAU / 4), y + r * sin(q + k * TAU / 4), z) for k in range(4)] + [(x + a.rng.normal(0, .006), y + a.rng.normal(0, .006), z - L)]
    snow_put(a, K.Piece(V, [((k + 1) % 4, k, 4) for k in range(4)]))


# ============================================================================ 屋面：本瓦葺。一垄垄筒瓦、一级级板瓦、瓦当、椽子、破风、鬼瓦都是真几何
class Roof:
    """歇山（hip>0）/ 悬山（hip=0）。脊沿局部 X；檐口矩形 [0,W]×[0,D]，檐口高 z。
    同一个高度函数管瓦、椽、雪和标高：高 = 坡 − 微凹 + 翘角，角上两面算出来相等，所以不会错缝。"""

    def __init__(s, a, x0, x1, y0, y1, z, tan, hip, axis="x", lift=.30, reach=3.4, sag=.16, over=.42, ov=1.1, keep=None, cut=None, name="", pitch=.40, vis=(1, 1, 1, 1), qmax=None):
        s.a, s.z, s.tan, s.hip, s.lift, s.reach, s.sag, s.over, s.ov, s.keep, s.cut, s.pitch, s.vis = a, z, tan, hip, lift, reach, sag, over, ov, keep, cut, pitch, vis
        if axis == "x":
            s.O, s.X, s.Y, s.W, s.D = A3(x0, y0, 0), A3(1, 0, 0), A3(0, 1, 0), x1 - x0, y1 - y0
        else:
            s.O, s.X, s.Y, s.W, s.D = A3(x1, y0, 0), A3(0, 1, 0), A3(-1, 0, 0), y1 - y0, x1 - x0
        s.Q = s.D / 2
        s.qmax = qmax or s.Q
        W, D = s.W, s.D
        # 四面：(起角, 沿檐方向, 向内方向, 檐长)：0 前 1 右 2 后 3 左
        s.faces = [(s.O, s.X, s.Y, W), (s.O + s.X * W, s.Y, -s.X, D), (s.O + s.X * W + s.Y * D, -s.X, -s.Y, W), (s.O + s.Y * D, -s.Y, s.X, D)]

    def h(s, x, q, L):
        """x 沿檐、q 向内水平距离 → 瓦面高。"""
        x, q = np.asarray(x, float), np.asarray(q, float)
        c = lambda t: np.clip(1 - t / s.reach, 0, 1) ** 2.2
        return s.z + s.tan * q - s.sag * np.sin(pi * np.clip(q / s.Q, 0, 1)) + s.lift * c(np.minimum(x, L - x)) * c(q)

    def P(s, f, x, q, dz=0.0):
        o, u, d, L = s.faces[f]
        x, q = np.broadcast_arrays(np.asarray(x, float), np.asarray(q, float))
        return o + x[..., None] * u + q[..., None] * d + (s.h(x, q, L) + dz)[..., None] * A3(0, 0, 1)

    def spans(s, f, x):
        """这一列瓦从檐到脊有哪几段 q。"""
        L = s.faces[f][3]
        m = min(x, L - x)
        if f % 2:
            return [(0, min(m, s.hip, s.qmax))] if s.hip else []
        g = s.hip
        if not g:
            return [(0, s.Q)]
        if m >= g:
            return [(0, s.qmax)]
        return [(0, min(m, s.qmax))] + ([(g, s.qmax)] if m > g - s.over and s.qmax > g else [])

    def ok(s, P):
        return s.keep is None or s.keep(P)

    def build(s, col=KAWARA, rafters=True, ridge=True):
        a, r = s.a, s.a.rng
        base = K.tint_of(col, T.M.base["tile"])
        f0, f1 = r.uniform(0, 6, 2)
        old = lambda P: 1 + .13 * np.sin(P[0] * .55 + f0 + P[1] * .3) * np.sin(P[1] * .7 + f1)          # 成片新旧
        for f, (o, u, d, L) in enumerate(s.faces):
            if not s.vis[f] or (f % 2 and not s.hip):
                continue
            c = math.hypot(1, s.tan)
            up = unit(d + A3(0, 0, s.tan))
            nn = unit(np.cross(u, up))
            nr = max(2, int(round(L / s.pitch)))
            w = L / nr
            # 筒瓦
            V, F, uv, kk, we = [], [], [], [], []
            rad = .092
            sec = np.array([(-1.0, -.10), (-.62, .74), (.62, .74), (1.0, -.10)]) * rad
            for i in range(nr):
                x = (i + .5) * w
                v0, rowk = r.uniform(0, 5), 1 + r.normal(0, .035)
                for q0, q1 in s.spans(f, x):
                    if q1 - q0 < .06:
                        continue
                    if q0 == 0:
                        q0 = -.05
                    m = max(1, int(round((q1 - q0) / 1.25)))
                    t = np.linspace(q0, q1, m + 1)
                    for j in range(m):
                        A, B = s.P(f, x, t[j]), s.P(f, x, t[j + 1])
                        if not s.ok((A + B) / 2):
                            continue
                        b, k = len(V), rowk * old(A) * (1 + r.normal(0, .06))
                        for P, sc, up_, kz in ((A, 1.05, .042, 1.0), (B, .90, .030, .95)):
                            V += [P + u * e0 * sc + nn * (e1 * sc + up_) for e0, e1 in sec]
                            kk += [.70 * k * kz, 1.06 * k * kz, 1.06 * k * kz, .70 * k * kz]
                        for e in range(3):
                            F.append((b + e, b + e + 1, b + 5 + e, b + 4 + e))
                            uv += [(x + .1 * e, v0 + t[j] * c), (x + .1 * e + .1, v0 + t[j] * c), (x + .1 * e + .1, v0 + t[j + 1] * c), (x + .1 * e, v0 + t[j + 1] * c)]
                            we.append(.5 if e == 1 and j == 0 else 0.0)
            if V:
                T.Asm.put(a, K.Piece(np.array(V), F, we, np.array(uv)), "tile", col, 0, k=np.array(kk), occ=.55)
            # 板瓦：一级压一级
            V, F, uv, kk = [], [], [], []
            e = .44
            top = max(q for i in range(nr) for _, q in (s.spans(f, (i + .5) * w) or [(0, 0)]))
            for j in range(int(math.ceil(top / e - .05))):
                q0, q1 = j * e, min((j + 1) * e, top)
                if f % 2 or q1 <= s.hip + 1e-6 or not s.hip:
                    lo0, lo1 = (q0, q1) if s.hip else (0, 0)
                else:
                    lo0 = lo1 = s.hip - s.over
                m = max(1, int(math.ceil((L - 2 * lo0) / 1.9)))
                X0, X1 = np.linspace(lo0, L - lo0, m + 1), np.linspace(lo1, L - lo1, m + 1)
                rk = 1 + r.normal(0, .05)
                for i in range(m):
                    mid = s.P(f, (X0[i] + X0[i + 1]) / 2, (q0 + q1) / 2)
                    if not s.ok(mid):
                        continue
                    b, k = len(V), .74 * rk * old(mid) * (1 + r.normal(0, .06))
                    A = s.P(f, np.array([X0[i], X0[i + 1]]), q0, .040)
                    B = s.P(f, np.array([X1[i], X1[i + 1]]), q1, .008)
                    C = A - A3(0, 0, .055)
                    V += [*C, *A, *B]
                    kk += [k * .50, k * .50, k * 1.12, k * 1.12, k * .86, k * .86]
                    F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
                    uv += [(X0[i], q0 * c - .05), (X0[i + 1], q0 * c - .05), (X0[i + 1], q0 * c), (X0[i], q0 * c), (X0[i], q0 * c), (X0[i + 1], q0 * c), (X1[i + 1], q1 * c), (X1[i], q1 * c)]
            if V:
                T.Asm.put(a, K.Piece(np.array(V), F, None, np.array(uv)), "tile", col, 0, k=np.array(kk), occ=.45)
            s.edge(f, nr, w, col, base)
            if rafters:
                s.under(f)
            s.lid(f)
        if ridge:
            s.hips(col)
            if s.hip and s.qmax < s.Q:
                return
            g = s.hip - s.over - .10 if s.hip else -.10
            zt = s.h(s.W / 2, s.Q, s.W)
            p0, p1 = s.O + s.X * g + s.Y * s.Q + A3(0, 0, zt), s.O + s.X * (s.W - g) + s.Y * s.Q + A3(0, 0, zt)
            main_ridge(a, p0, p1, col)
            e_ = (.15, .42) if getattr(s, "soffit", False) else (0, .50)                                    # 近处能看见脊的：雪压实在脊瓦上，两头让开鬼瓦
            snow_bar(SR, p0 + A3(0, 0, e_[1]) + s.X * e_[0], p1 + A3(0, 0, e_[1]) - s.X * e_[0], .20, .17, .05, z=0)
            s.gables(col)

    def edge(s, f, nr, w, col, base):
        """檐口：瓦当圆头、垂唇、两层封檐木。"""
        a, (o, u, d, L), z = s.a, s.faces[f], A3(0, 0, 1)
        c8 = np.stack([np.cos(np.arange(8) * TAU / 8 + .39), np.sin(np.arange(8) * TAU / 8 + .39)], 1)
        for i in range(nr):
            x = (i + .5) * w
            P = s.P(f, x, -.06)
            if not s.ok(P + d * .3):
                continue
            C = P + z * .070
            V = [C + .098 * (e0 * u + e1 * z) for e0, e1 in c8]
            a.put(K.Piece(np.array(V), [tuple(range(8))], None, cuv("mon", .5 + c8 * .47)), "art", K.srgb(col) * 1.28, .05, occ=.3)
            Q = s.P(f, np.array([x + w * .24, x + w * .5, x + w * .76]), -.045)
            W_ = [Q[0] + z * .035, Q[1] + z * .022, Q[2] + z * .035, Q[2] - z * .045, Q[1] - z * .085, Q[0] - z * .045]
            T.Asm.put(a, K.Piece(np.array(W_), [(0, 5, 4, 3, 2, 1)]).box_uv(), "tile", col, .05, k=np.array([1, 1, 1, .8, .74, .8]) * .92, occ=.3)
        m = max(2, int(L / 1.25))
        x = np.linspace(0, L, m + 1)
        A = s.P(f, x, .03)
        for (q, y0, y1, cc) in ((0, -.13, -.005, CEDAR), (.05, -.165, -.12, "#4E392D")):                    # 上：瓦座；下：封檐板
            E = A + d * q
            keep = [i for i in range(m) if s.ok((E[i] + E[i + 1]) / 2 + d * .3)]
            V = np.concatenate([E + z * y0, E + z * y1, E + d * .07 + z * y0])
            F = [t for i in keep for t in ((i, i + 1, m + 2 + i, m + 1 + i), (2 * m + 2 + i, 2 * m + 3 + i, i + 1, i))]
            uv = [(p, q_) for i in keep for k in range(2) for p, q_ in ((x[i], k * .2), (x[i + 1], k * .2), (x[i + 1], k * .2 + .12), (x[i], k * .2 + .12))]
            if F:
                a.put(K.Piece(V, F, np.tile([.25, 0], len(keep)), np.array(uv)), "wood", cc, .03, occ=.35)
        if getattr(s, "soffit", False):                                                                    # 瓦头底下的裏甲：从下往上看不会从瓦缝里看穿（街上的楼才开）
            V, F = np.concatenate([s.P(f, x, .075, -.008), s.P(f, x, -.055, -.030)]), []
            F = [(m + 2 + i, m + 1 + i, i, i + 1) for i in range(m) if s.ok((V[i] + V[i + 1]) / 2 + d * .3)]
            if F:
                a.put(K.Piece(V, F).box_uv(), "tile", K.srgb(col) * .6, 0, occ=.5)

    def under(s, f, step=.44, w=.085, t=.11):
        """檐下：椽子一根根，椽头刷白；上面是望板。"""
        a, (o, u, d, L) = s.a, s.faces[f]
        ov, n = (s.ov[f] if isinstance(s.ov, tuple) else s.ov) + .12, max(2, int(L / step))
        m = max(2, int(L / 1.25))
        for i in range(m):                                                                                  # 望板
            x0, x1 = i * L / m, (i + 1) * L / m
            in0, in1 = min(ov, max(min(x0, L - x0), 0)), min(ov, max(min(x1, L - x1), 0))
            if getattr(s, "soffit", False) and not s.hip:                                                   # 没有斜脊的屋面，望板两头不用收窄
                in0 = in1 = ov if s.vis[2] else ov - .12                                                    # 披檐只铺到墙面
            Q = np.array([s.P(f, x0, .13, -.125), s.P(f, x1, .13, -.125), s.P(f, x1, max(in1, .131), -.125), s.P(f, x0, max(in0, .131), -.125)])
            if s.ok(Q.mean(0)):
                a.put(K.Piece(Q[::-1], [(0, 1, 2, 3)]).box_uv(a.rng), "wood", "#B59068", .05, occ=.35)
        for i in range(n):
            x = (i + .5) * L / n
            q1 = min(ov, x, L - x) if s.hip else ov
            if q1 < .22:
                continue
            A, B = s.P(f, x, .13, -.135 - t / 2), s.P(f, x, q1, -.135 - t / 2)
            if not s.ok((A + B) / 2):
                continue
            ax = unit(B - A)
            v = np.cross(u, ax)
            v = v if v[2] > 0 else -v
            V = [E + u * e0 * w / 2 + v * e1 * t / 2 for E in (A, B) for e0, e1 in ((-1, 1), (-1, -1), (1, -1), (1, 1))]
            LL = float(np.linalg.norm(B - A))
            a.put(K.Piece(np.array(V), [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], None, np.array([(0, 0), (0, t), (LL, t), (LL, 0)] * 3) + a.rng.uniform(0, 5, 2)), "wood", CEDAR2, .05, occ=.5)
            a.put(K.Piece(np.array(V[:4]), [(3, 2, 1, 0)]).box_uv(), "plaster", "#EFE6D2", .02, occ=.2)

    def lid(s, f, big=1.7, small=.24):
        """檐下的望板接着往里铺到屋脊：从正上方看，瓦底下处处有朝下的面，光和雪不会漏进屋。被别的屋身占掉的地方细分着让开。"""
        a, (o, u, d, L), g = s.a, s.faces[f], s.hip
        ov = (s.ov[f] if isinstance(s.ov, tuple) else s.ov) + .10
        top = min(s.qmax, g) if f % 2 else s.qmax
        lo = lambda q: q if g and q <= g + 1e-6 else (g - s.over if g else .02)
        bands = [(ov, min(g, top)), (g + 1e-5, top)] if g and not f % 2 else [(ov, top)]
        out = []

        def cut(x0, x1, q0, q1, e):
            """x 是 0–1 的比例，跟着斜脊收窄。"""
            X = lambda t, q: lo(q) + (L - 2 * lo(q)) * t
            C = [(X(x0, q0), q0), (X(x1, q0), q0), (X(x1, q1), q1), (X(x0, q1), q1)]
            P = np.array([s.P(f, x, q, -.125) for x, q in C])
            n = sum(bool(s.ok(p)) for p in P) + bool(s.ok(P.mean(0)))
            if not n:
                if e <= small * 4:
                    return
            if n == 5 or e <= small:
                if n:
                    out.append(P)
                return
            xm, qm = (x0 + x1) / 2, (q0 + q1) / 2
            for x_, x__ in ((x0, xm), (xm, x1)):
                for q_, q__ in ((q0, qm), (qm, q1)):
                    cut(x_, x__, q_, q__, e / 2)
        for q0, q1 in bands:
            if q1 - q0 < .05:
                continue
            nq = max(1, int(math.ceil((q1 - q0) / big)))
            nx = max(1, int(math.ceil((L - 2 * lo(q0)) / big)))
            for j in range(nq):
                for i in range(nx):
                    cut(i / nx, (i + 1) / nx, q0 + (q1 - q0) * j / nq, q0 + (q1 - q0) * (j + 1) / nq, big)
        for P in out:
            if np.linalg.norm(P[2] - P[3]) < .01:
                P = P[:3]
            n = np.cross(P[1] - P[0], P[2] - P[0])
            a.put(K.Piece(P[::-1] if n[2] > 0 else P, [tuple(range(len(P)))]).box_uv(a.rng), "wood", "#A8845E", .03, occ=.35)

    def hipline(s, k, n=7, q0=-.10):
        """第 k 条角脊的路径（从檐角往上）。"""
        f = k
        q = np.linspace(q0, min(s.hip, s.qmax), n)
        return s.P(f, q, q)

    def hips(s, col):
        a = s.a
        if not s.hip:
            return
        for k in range(4):
            if not (s.vis[k] and s.vis[(k + 3) % 4]):
                continue
            P = s.hipline(k)
            if not s.ok(P[1]):
                continue
            loaf_ridge(a, P + A3(0, 0, .03), .20, .17, .085, col)
            d = unit((P[0] - P[1]) * A3(1, 1, 0))
            onigawara(a, P[0] + A3(0, 0, .06) + d * .03, d, .62, col)
            Q = [P[0], P[1], *P[2::2]]                                                                      # 檐角翘得急，头一段分细，雪才贴着脊不悬空
            for A, B in zip(Q[:-1], Q[1:]):
                snow_bar(SR, A + A3(0, 0, .29), B + A3(0, 0, .29), .17, .13, .05, segs=1)
            e = 1.35 if isinstance(s.ov, tuple) else s.ov + .2
            Q = s.P(k, np.array([.10, e]), np.array([.10, e]), -.29)                      # 角梁
            a.beam(Q[1], Q[0], .15, .20, CEDAR, b=.012)
            e = unit(Q[0] - Q[1])
            a.beam(Q[0] - e * .02, Q[0] + e * .03, .17, .22, "#5E8274", "metal", b=.008)                    # 铜包头

    def gables(s, col):
        """山面：弯破风板、悬鱼、木连格子。"""
        a, g = s.a, s.hip
        n = 5
        q = np.linspace(g if g else -.05, s.Q, n)
        for e in SIDES:
            xe = (g - s.over) if g else 0.0
            xs = xe if e < 0 else s.W - xe
            out = s.X * e
            for f in (0, 2):
                x = xs if f == 0 else s.W - xs
                P = s.P(f, np.full(n, x), q)
                dd = s.faces[f][2]
                # 破风板：越往檐口越宽
                hh = np.linspace(.40, .27, n)
                c0, c1 = P + A3(0, 0, .02), P + A3(0, 0, -.02) - hh[:, None] * A3(0, 0, 1)
                th = out * .075
                R_ = np.stack([c0 + th * 0, c1 + th * 0, c1 + th, c0 + th], 1)
                a.put(PG.loft(R_, wear=.5, rng=a.rng), "wood", "#6A4C3A", .02, occ=.35)
                a.put(PG.loft(np.stack([c0 + th + A3(0, 0, -.01), c0 + th + A3(0, 0, -.09), c0 + th * 1.35 + A3(0, 0, -.09), c0 + th * 1.35 + A3(0, 0, -.01)], 1), rng=a.rng), "wood", "#8A6750", .02, occ=.3)
                loaf_ridge(a, P + A3(0, 0, .02) + out * .02, .13, .10, .080, col)                           # 山面边上的一垄
                P2 = P + A3(0, 0, .22) + out * .03
                snow_bar(SR, P2[0], P2[n // 2], .16, .12, .05, segs=2)
                snow_bar(SR, P2[n // 2], P2[-1], .16, .12, .05, segs=2)
                if not g:                                                                                   # 悬山：山墙边露出的檩头和封板
                    V = np.stack([P - A3(0, 0, .13), P - out * .5 - A3(0, 0, .13)], 1).reshape(-1, 3)
                    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
                    if np.cross(V[1] - V[0], V[3] - V[0])[2] > 0:
                        F = [t[::-1] for t in F]
                    a.put(K.Piece(V, F).box_uv(), "wood", "#B59068", 0, occ=.3)
                if g:
                    t_ = unit((P[1] - P[0]))
                    onigawara(a, P[0] + A3(0, 0, .05) - unit(t_ * A3(1, 1, 0)) * .04, -unit(t_ * A3(1, 1, 0)), .50, col)
            top = s.O + s.X * xs + s.Y * s.Q + A3(0, 0, s.h(xs, s.Q, s.W))
            with a.at(top + out * .10, math.atan2(out[1], out[0]) + pi / 2):
                gegyo(a, .50 if s.D > 9 else .40)
            if g:                                                                                           # 山花：黑底、竖格子、白灰泥
                xg = s.O + s.X * (g + .10 if e < 0 else s.W - g - .10)
                B, Tz = s.h(s.W / 2, g, s.W) - .10, s.h(s.W / 2, s.Q, s.W) - .16
                half = s.Q - g
                yy = np.linspace(-half, half, 9)
                zz = s.h(np.full(9, s.W / 2), s.Q - np.abs(yy), s.W) - .16
                V = [xg + s.Y * (s.Q + y) + A3(0, 0, z) for y, z in zip(yy, zz)] + [xg + s.Y * (s.Q + y) + A3(0, 0, B) for y in yy]
                F = [(9 + i, 10 + i, i + 1, i) for i in range(8)]
                nrm = np.cross(V[10] - V[9], V[1] - V[10])
                F = F if nrm @ out > 0 else [t[::-1] for t in F]
                a.put(K.Piece(np.array(V), F).box_uv(a.rng), "plaster", "#E9E0CD", 0, occ=.35)
                m = int(2 * half / .21)
                for i in range(1, m):
                    y = -half + 2 * half * i / m
                    zt = float(s.h(s.W / 2, s.Q - abs(y), s.W)) - .24
                    if zt - B > .16:
                        p = xg + s.Y * (s.Q + y) + out * .055
                        a.bar(p + A3(0, 0, B), p + A3(0, 0, zt), .070, .05, CEDAR, up=out, caps=False)
                for k, zz_ in enumerate(np.arange(B + .30, Tz - .25, .36)):
                    hw = float(np.interp(zz_, [B, Tz], [half, .1])) - .12
                    p = xg + s.Y * s.Q + out * .085 + A3(0, 0, zz_)
                    a.bar(p - s.Y * hw, p + s.Y * hw, .055, .04, CEDAR2, up=out)
                p = xg + s.Y * s.Q + out * .10 + A3(0, 0, B + .10)
                a.beam(p - s.Y * (half - .15), p + s.Y * (half - .15), .16, .20, CEDAR, b=.012)

    def snow(s, dz=.150, t=.13, step=1.15, drip=True):
        """屋面积雪：檐口鼓出一道圆唇、微微垂下，屋脊附近薄。"""
        a, r = SR, SR.rng
        f0, f1, f2 = r.uniform(0, 6, 3)
        lump = lambda P: .055 * np.sin(P[..., 0] * 1.1 + f0) * np.sin(P[..., 1] * .9 + f1) + .040 * np.sin(P[..., 0] * 2.3 + P[..., 1] * 1.7 + f2)
        for f, (o, u, d, L) in enumerate(s.faces):
            if not s.vis[f] or (f % 2 and not s.hip):
                continue
            g = s.hip
            top = min(s.qmax, g if f % 2 else s.Q)
            rows = [(-.145, -.055, 0), (-.175, .05, .5), (-.12, .8, .9), (.10, 1.0, 1.0)] + [(q, 1.0, 1.0) for q in np.linspace(.10, min(top, g) if g else top, max(2, int(((min(top, g) if g else top)) / 1.25) + 1))[1:]]
            parts = [(rows, True)]
            if g and not f % 2 and top > g:
                parts.append(([(g - .30, .72, 1.0)] + [(q, 1.0, 1.0) for q in np.linspace(g, top, max(2, int((top - g) / 1.3) + 1))], False))    # 头一排塞到下半截雪底下，接缝不露瓦
            for rows_, hip in parts:
                V, F, ns = [], [], None
                Lw = L - (0 if hip and g else 2 * (g - s.over if g else 0))
                m = max(3, int(Lw / step))
                side = not (hip and g)                                                                       # 两侧是山面边，要收口
                for q, kz, _ in rows_:
                    lo = max(q, 0) if hip and g else (g - s.over if g else 0.0)
                    x = np.linspace(lo - (min(q, 0) * -1 if hip and g else 0), L - lo + (min(q, 0) * -1 if hip and g else 0), m + 1)
                    if side:
                        x[0] -= .06
                        x[-1] += .06
                    P = s.P(f, np.clip(x, 0, L), max(q, 0), 0.0) + (x - np.clip(x, 0, L))[:, None] * u + min(q, 0) * d
                    zz = dz * kz + (t * kz if kz > 0 else kz) + (lump(P) * (kz if kz > 0 else 0))
                    if kz <= .06 and drip:                                                                   # 檐口的垂边一段长一段短
                        zz = zz + .045 * np.sin(x * 2.1 + f0 + f) + .030 * np.sin(x * .8 + f1) - .035
                        if getattr(s, "soffit", False) and kz < 0:
                            zz = np.minimum(zz, -.105)                                                       # 雪唇垂过瓦头的滴水，瓦尖才不会从雪底戳出来
                    if side:
                        zz[[0, -1]] = zz[[0, -1]] * .35
                    row = P + A3(0, 0, 1) * zz[:, None]
                    V.append(row)
                n = m + 1
                Vv = np.concatenate(V)
                F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows_) - 1) for i in range(m)
                     if s.ok((Vv[j * n + i] + Vv[j * n + i + 1] + Vv[(j + 1) * n + i]) / 3 + d * (.3 if rows_[j][0] < .1 else 0))]
                if getattr(s, "soffit", False) and rows_[0][0] < 0:                                         # 雪檐的底面，同上
                    F += [(t_[1], t_[0], len(Vv) + t_[0], len(Vv) + t_[1]) for t_ in F if t_[0] < m]
                    Vv = np.concatenate([Vv, V[0] + d * .16 + A3(0, 0, .03)])
                    if side:                                                                                 # 山面两边也收口
                        for c, w_ in ((0, .14), (m, -.14)):
                            b_ = len(Vv)
                            Vv = np.concatenate([Vv, np.array([R[c] for R in V]) + u * w_])
                            F += [((j * n + c, (j + 1) * n + c, b_ + j + 1, b_ + j) if c == 0 else ((j + 1) * n + c, j * n + c, b_ + j, b_ + j + 1)) for j in range(len(rows_) - 1)]
                if F:
                    use = np.unique([i for t_ in F for i in t_])
                    mp = np.zeros(len(Vv), int)
                    mp[use] = np.arange(len(use))
                    snow_put(a, K.Piece(Vv[use], [tuple(int(mp[i]) for i in t_) for t_ in F]))
            if drip:                                                                                        # 冰柱：一簇一簇
                x = .3
                while x < L - .3:
                    P = s.P(f, x, 0, -.02) - d * .10
                    if s.ok(P + d * .4) and sin(x * 1.3 + f * 2 + f0) > -.55:
                        icicle(a, *P, r.uniform(.07, .26) * (1.7 if r.random() < .14 else 1), r.uniform(.013, .024))
                    x += r.uniform(.10, .42)


def loaf_ridge(a, P, w, h, r_, col):
    """角脊、边脊：两层熨斗瓦上扣一道筒瓦，顺着折线走。"""
    P = np.asarray(P, float)
    lo = [(-w / 2 - .03, -.05), (-w / 2 - .02, h * .42), (-w / 2 + .01, h * .46), (-w / 2 + .02, h * .95), (w / 2 - .02, h * .95), (w / 2 - .01, h * .46), (w / 2 + .02, h * .42), (w / 2 + .03, -.05)]
    ring = PG.along(P, sec=np.array(lo))
    n, m = len(P), len(lo)
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    V = ring.reshape(-1, 3)
    p = K.Piece(V, F).box_uv(a.rng)
    f = p.F[3]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] < 0:
        p.F = [q[::-1] for q in p.F]
        p.box_uv(a.rng)
    T.Asm.put(a, p, "tile", col, .02, k=np.tile([.62, .82, .95, 1.05, 1.05, .95, .82, .62], n), occ=.5)
    d = unit(P[-1] - P[0])
    T.Asm.put(a, K.tube(P + A3(0, 0, h + r_ * .15), [r_ * (1 + .05 * (-1) ** i) for i in range(n)], 5, caps=False), "tile", col, .03, k=np.repeat(1 + a.rng.normal(0, .05, n), 5), smooth=True, occ=.4)


def main_ridge(a, p0, p1, col, h=.40, w=.30):
    """大脊：熨斗瓦一层层叠，层间抹白灰，顶上扣瓦，两头鬼瓦。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    s, z = unit(np.cross([0, 0, 1], d)), A3(0, 0, 1)
    n = max(2, int(L / 1.0))
    t = np.linspace(0, 1, n + 1)
    sag = -.05 * np.sin(pi * t) + .09 * np.abs(2 * t - 1) ** 2.5                                          # 脊两头微翘
    C = p0 + np.outer(t * L, d) + sag[:, None] * z
    bands = [(.5, .5, -.12, .07, 0), (.42, .42, .07, .105, 1), (.47, .47, .105, .16, 0), (.38, .38, .16, .195, 1), (.43, .43, .195, .25, 0), (.34, .34, .25, .285, 1), (.40, .34, .285, .34, 0)]
    for b0, b1, z0, z1, white in bands:
        for e in SIDES:
            V, F, k = [], [], []
            for i in range(n):
                b = len(V)
                q = 1 + a.rng.normal(0, .06)
                V += [C[i] + e * s * w * b0 + z * z0, C[i + 1] + e * s * w * b0 + z * z0, C[i + 1] + e * s * w * b1 + z * z1, C[i] + e * s * w * b1 + z * z1, C[i + 1] + e * s * w * .30 + z * z1, C[i] + e * s * w * .30 + z * z1]
                F += ([(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4, b + 5)] if e < 0 else [(b + 1, b, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)])[:1 if white else 2]
                k += [q * .86, q * .86, q, q, q * 1.1, q * 1.1]
            V = np.array(V)
            if np.dot(np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]]), e * s) < 0:
                F = [f[::-1] for f in F]
            p = K.Piece(V, F).box_uv(a.rng)
            T.Asm.put(a, p, "plaster" if white else "tile", "#EDE6D8" if white else col, 0, k=np.array(k) * (.92 if white else 1.0), occ=.4)
    T.Asm.put(a, K.tube(C + z * .375, [.115 * (1 + .05 * (-1) ** i) for i in range(n + 1)], 6, caps=True), "tile", col, .02, k=np.repeat(1.04 + a.rng.normal(0, .05, n + 1), 6), smooth=True, occ=.4)
    for q, e in ((C[0], -d), (C[-1], d)):
        onigawara(a, q + e * .02, e, 1.0, col)


ONI = [(.30, -.16), (.36, -.02), (.29, .07), (.34, .17), (.27, .24), (.29, .36), (.21, .44), (.20, .55), (.13, .60), (.10, .72), (.0, .76)]


def onigawara(a, p, d, s, col):
    """鬼瓦：两肩卷起来的盾形，当中一枚家徽，上面探出一截鸟衾。"""
    d = unit(A3(d[0], d[1], 0))
    Rm = np.stack([np.cross(-d, [0, 0, 1]), -d, A3(0, 0, 1)], 1)
    Rm = Rm if np.linalg.det(Rm) > 0 else np.stack([np.cross([0, 0, 1], -d), -d, A3(0, 0, 1)], 1)
    with a.at(p, R=Rm):                                                                                    # 局部 −Y 朝外
        H = ONI if s > .9 else ONI[::2] if s > .55 else ONI[1::3]
        out = [(x * s, z * s) for x, z in H] + [(-x * s, z * s) for x, z in H[-2::-1]]
        n, y0, y1 = len(out), -.09 * s, .10 * s
        ic = [(x * .84, .06 * s + (z - .06 * s) * .86) for x, z in out]
        V = [(x, y1, z) for x, z in out] + [(x, y0 * .3, z) for x, z in out] + [(x, y0, z) for x, z in ic]
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(2 * n, 3 * n))]
        p_ = K.Piece(V, F, np.r_[np.zeros(n), np.full(n, .6), 0, 0])
        nn = np.cross(p_.V[F[-1][1]] - p_.V[F[-1][0]], p_.V[F[-1][5]] - p_.V[F[-1][0]])
        if nn[1] > 0:
            p_.F = [f[::-1] for f in p_.F]
        T.Asm.put(a, p_.box_uv(a.rng), "tile", K.srgb(col) * .92, .02, occ=.3)
        if s > .55:
            t = np.arange(10) * TAU / 10
            a.put(K.Piece([(.145 * s * cos(q), y0 - .012, .24 * s + .145 * s * sin(q)) for q in t], [tuple(range(10))], None, cuv("mon", np.stack([.5 + .47 * np.cos(t), .5 + .47 * np.sin(t)], 1))), "art", K.srgb(col) * 1.35, 0, occ=.2)
        if s > .9:
            for e in SIDES:                                                                                # 两侧卷草
                a.put(K.lathe([(.075 * s, 0), (.060 * s, .03), (.030 * s, .035), (.001, .02)], 8).turn(pi / 2, 0, 0).move(e * .235 * s, y0 + .004, .10 * s), "tile", K.srgb(col) * 1.12, .02)
            T.Asm.put(a, K.tube([(0, .10, .66 * s), (0, -.06, .73 * s), (0, -.13, .82 * s)], [.070, .066, .062], 7), "tile", col, .02, smooth=True)


def gegyo(a, s):
    """悬鱼：破风尖下垂的一块雕板，带六叶钉。"""
    H = [(0, .10), (.20, .06), (.34, -.06), (.36, -.24), (.24, -.36), (.18, -.32), (.16, -.46), (.06, -.62), (0, -.72)]
    out = [(x * s, z * s) for x, z in H] + [(-x * s, z * s) for x, z in H[-2:0:-1]]
    n = len(out)
    V = [(x, 0, z) for x, z in out] + [(x * .9, -.055, z * .93) for x, z in out]
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
    p = K.Piece(V, F, [.7] * n + [0])
    if np.cross(p.V[F[-1][1]] - p.V[F[-1][0]], p.V[F[-1][4]] - p.V[F[-1][0]])[1] > 0:
        p.F = [f[::-1] for f in p.F]
    a.put(p.box_uv(), "wood", "#6A4C3A", 0, occ=.3)
    a.turn([(.075 * s, 0), (.085 * s, .02), (.05 * s, .035), (.001, .05)], 0, -.055, -.18 * s, R.BRASS, "metal", 6, rot=(pi / 2, 0, 0), smooth=False)


# ============================================================================ 尺寸
FL, EN, CE = .55, .50, 3.25                                                                # 室内地板、檐廊、一楼天花
BLK = dict(A=(-11.5, 4.5, 5.0, 15.4), B=(4.5, 13.6, 3.4, 17.0), C=(-15.2, -11.5, 6.6, 13.6), T=(-7.6, -2.4, 7.6, 12.8))
PX, PW, PY = -5.0, 3.7, 23.9                                                               # 唐破风门廊：中线、半宽、檐口
RING = dict(x0=-18.2, x1=18.2, y0=-.35, y1=21.2, z=3.30, tan=.36, hip=10.7)
KEEPOUT = [(b[0] + .3, b[1] - .3, b[2] + .3, b[3] - .3) for k, b in BLK.items() if k != "T"]


def ring_keep(P):
    if any(b[0] < P[0] < b[1] and b[2] < P[1] < b[3] for b in KEEPOUT):
        return False
    return not (abs(P[0] - PX) < PW - .35 and P[1] > 19.85)


def a_keep(P):
    b = BLK["T"]
    return not (b[0] + .3 < P[0] < b[1] - .3 and b[2] + .3 < P[1] < b[3] - .3) and not (P[0] > BLK["B"][0] + 1.4 and P[2] < 8.65)


def make_roofs(a):
    """四层屋面：一楼通长的披檐、主楼、东翼、西边矮一头的小楼、望楼。"""
    out = dict(
        ring=Roof(a, sag=.14, lift=.34, reach=4.2, ov=(2.30, 1.2, 1.2, 1.2), keep=ring_keep, qmax=6.6, **RING),
        A=Roof(a, -12.65, 5.65, 3.85, 16.55, 7.12, .50, 2.5, "x", ov=1.15, keep=a_keep, lift=.36),
        B=Roof(a, 3.4, 14.7, 2.3, 18.1, 6.86, .52, 2.3, "y", ov=1.1, lift=.34, keep=lambda P: not (P[0] < 4.4 and P[2] < 8.35 and 5.4 < P[1] < 15.0)),
        C=Roof(a, -16.15, -10.55, 5.65, 14.55, 6.25, .52, 1.5, "y", ov=.95, lift=.26, reach=2.4, keep=lambda P: P[0] < -11.45),
        T=Roof(a, -8.7, -1.3, 6.5, 13.9, 12.05, .60, 1.55, "y", ov=1.1, lift=.40, reach=2.9, over=.36))
    return out


# ============================================================================ 外墙
def cedar(a, k=1.0):
    return K.srgb(CEDAR) * k * a.rng.normal(1, .03)


def boards(a, x0, x1, z0, z1, col=CEDAR2, step=.20):
    """竖板墙裙，板缝压条。局部坐标，−y 朝外。"""
    n = max(1, int(round((x1 - x0) / step)))
    for i in range(n):
        u0, u1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        d = a.rng.uniform(.018, .030)
        z = np.array([z0, z0 + .16, z1])
        V = [(u, -d if s else 0, q) for q in z for u, s in ((u0 + .004, 0), (u0 + .004, 1), (u1 - .004, 1), (u1 - .004, 0))]
        F = [(k * 4 + j, k * 4 + j + 1, k * 4 + 5 + j, k * 4 + 4 + j) for k in range(2) for j in range(3)]
        p = K.Piece(V, F, [.6, 0, .6] * 2)
        p.uv = np.array([(V[i_][2] + i * .37, V[i_][0] + i * .73) for f in F for i_ in f])
        a.put(p, "wood", col, .08, k=np.repeat([.62, .90, 1.0], 4), occ=.4)


def lit(a, cell_, x0, x1, z0, z1, y, tint="#FFFFFF", back=False, **k):
    (a.back if back else a.front)(cell_, x0, x1, z0, z1, y, mat="lit", col=tint, **{"occ": .2, **k})


LITS = ("lit_a", "lit_a", "lit_c", "lit_b", "lit_d", "lit_e", "lit_a", "lit_f")
_li = [0]


def pick_lit(a):
    _li[0] += 1
    return LITS[(_li[0] * 5) % 8], K.srgb("#FFFFFF") * a.rng.uniform(.93, 1.04) * A3(1, a.rng.uniform(.96, 1.0), a.rng.uniform(.88, 1.0))


def kumiko(a, x0, x1, z0, z1, y, nx, nz, col="#8A6548", t=.020, out=-1, d=.020, frame_=.05, mid=None):
    """纸窗的框和棂条，只做朝外看得见的三面。"""
    s = "k" if out < 0 else "f"
    y0, y1 = (y - d, y) if out < 0 else (y, y + d)
    for u0, u1, w0, w1, e in ((x0, x0 + frame_, z0, z1, "tb"), (x1 - frame_, x1, z0, z1, "tb"), (x0 + frame_, x1 - frame_, z0, z0 + frame_, "lrb"), (x0 + frame_, x1 - frame_, z1 - frame_, z1, "lrt")):
        a.b(u0, u1, y0 - (.012 if out < 0 else 0), y1 + (.012 if out > 0 else 0), w0, w1, col, skip=s + e, wear=.4, occ=.4)
    for i in range(1, nx):
        u = x0 + (x1 - x0) * i / nx
        w = t * (1.9 if mid and i % mid == 0 else 1)
        a.b(u - w / 2, u + w / 2, y0, y1, z0 + frame_, z1 - frame_, col, skip=s + "tb", occ=.35)
    for i in range(1, nz):
        w = z0 + (z1 - z0) * i / nz
        a.b(x0 + frame_, x1 - frame_, y0 + (.004 if out < 0 else 0), y1 - (0 if out < 0 else .004), w - t / 2, w + t / 2, col, skip=s + "lr", occ=.35)


def sudare(a, x0, x1, z0, z1, y, roll=True):
    """竹帘：半卷着，两道编绳，下沿一根竹竿。"""
    n = max(4, int((z1 - z0) / .055))
    a.b(x0, x1, y, y + .008, z0, z1, "#B79A5E", "straw", "lrtb", 0, occ=.4)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + .5) / n
        a.b(x0, x1, y - .006, y, z - .012, z + .012, "#D0B478" if i % 3 else "#BFA062", "wood", "klrtb", .06, occ=.4)
    for u in (.18, .82):
        x = x0 + (x1 - x0) * u
        a.b(x - .012, x + .012, y - .010, y, z0, z1, ENJI, "cloth", "kblrt", 0)
    a.tube([(x0 - .03, y, z0), (x1 + .03, y, z0)], .026 if not roll else .055, "#C6A86A", "wood", 6)
    a.tube([(x0 - .03, y, z1), (x1 + .03, y, z1)], .018, "#A98A5A", "wood", 5)


def tsuma_lattice(a, x0, x1, z0, z1, cell_=None, prot=.16, step=.115, tint="#FFFFFF"):
    """出格子：探出墙面的竖格子窗，后面是亮着的纸窗。"""
    lit(a, cell_ or "lit_a", x0, x1, z0, z1, .02, tint)
    a.B(x0 - .06, x1 + .06, -prot - .05, .02, z0 - .09, z0, CEDAR, b=.01)
    a.B(x0 - .06, x1 + .06, -prot - .05, .02, z1, z1 + .08, CEDAR, b=.01)
    for x in (x0 - .035, x1 + .035):
        a.b(x - .035, x + .035, -prot, 0, z0, z1, CEDAR, skip="ktb", wear=.4)
    n = max(2, int((x1 - x0) / step))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        a.b(x - .021, x + .021, -prot + .01, -prot + .045, z0, z1, CEDAR2, skip="tb", wear=.3, occ=.5)
    for z in (z0 + (z1 - z0) * .30, z0 + (z1 - z0) * .70):
        a.b(x0, x1, -prot + .045, -prot + .070, z - .022, z + .022, CEDAR, skip="lr", occ=.5)


def plast(a, x0, x1, z0, z1, col=PLAS, holes=(), **k):
    T.wall(a, x1, z0, z1, col, holes, "plaster", .9, 0.0, x0, **{"dirt": z1 - z0 > .9, "eave": False, **k})


def frame_wall(a, L, posts, z0=.50, z1=3.42, nuki=True, foot=True, gap=None):
    """木骨：石基、土台、柱、内法、桁。gap：落地的门口，石基和土台在这一段断开。"""
    r = a.rng
    if foot:
        runs = [(0.0, gap[0]), (gap[1], L)] if gap else [(0.0, L)]
        for x, e in runs:
            while x < e - .05:
                w = min(r.uniform(1.0, 1.9), e - x)
                w = e - x if e - x - w < .35 else w
                a.B(x + .006, x + w - .006, -.10 + r.normal(0, .006), .20, -.05, .315 + r.normal(0, .004), K.srgb(STONE) * r.uniform(.86, 1.04), "stone", b=.018, wear=.5)
                x += w
        for u in np.arange(1.4, L - .6, 3.4):                                                              # 床下通风口
            if gap and gap[0] - .4 < u < gap[1] + .4:
                continue
            a.b(u - .24, u + .24, -.108, -.09, .06, .24, "#2C2624", "paint", "k")
            for i in range(5):
                a.b(u - .20 + i * .10 - .012, u - .20 + i * .10 + .012, -.122, -.106, .06, .24, CEDAR, skip="ktb")
        for x, e in runs:
            a.beam((x, -.015, .41), (e, -.015, .41), .17, .19, cedar(a, .86), segs=max(2, int((e - x) / 4)), b=.014)
    for x in posts:
        a.B(x - .085, x + .085, -.055, .10, z0, z1, cedar(a), b=.014)
        a.b(x - .10, x + .10, -.068, .08, z0, z0 + .10, "#5F6E66", "metal", "bt", wear=.3)                  # 铜柱脚
    a.beam((0, -.03, z1 - .12), (L, -.03, z1 - .12), .14, .24, cedar(a, .92), segs=max(2, int(L / 4)), b=.014)
    if nuki:
        for u, v in zip(posts[:-1], posts[1:]):
            a.B(u + .085, v - .085, -.035, .03, 2.60, 2.71, cedar(a, 1.05), b=.010)


def bay(a, u, v, kind, z1=3.18, cell_=None, tint=None, **o):
    """一间：u…v 是柱中心。"""
    x0, x1 = u + .085, v - .085
    if cell_ is None or tint is None:
        c, t = pick_lit(a)
        cell_, tint = cell_ or c, t if tint is None else tint
    if kind != "open":
        plast(a, x0, x1, 2.71, z1)                                                                          # 内法上的小壁
    if kind in ("plaster", "sign"):
        boards(a, x0, x1, .50, 1.28)
        a.B(x0, x1, -.045, .02, 1.28, 1.35, CEDAR, b=.008)
        plast(a, x0, x1, 1.35, 2.60)
    elif kind == "lattice":
        zs = o.get("sill", 1.22)
        boards(a, x0, x1, .50, zs - .09)
        m = o.get("m", .16)
        if m > .05:
            plast(a, x0, x1, zs - .09, 2.60, holes=[(x0 + m, zs, x1 - x0 - 2 * m, 2.44 - zs)])
        tsuma_lattice(a, x0 + m, x1 - m, zs, 2.44 if m > .05 else 2.52, cell_, tint=tint)
    elif kind == "shoji":
        boards(a, x0, x1, .50, .92)
        n = o.get("n", 2)
        a.B(x0, x1, -.06, .02, .92, .98, CEDAR, b=.008)
        for i in range(n):
            q0, q1 = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            yy = -.004 if i % 2 else .022
            lit(a, cell_ if i == 0 else "lit_a", q0, q1, .98, 2.60, yy, tint)
            kumiko(a, q0, q1, .98, 2.60, yy, 3, 5, "#7E5C42")
    elif kind == "round":
        plast(a, x0, x1, 1.35, 2.60)
        boards(a, x0, x1, .50, 1.28)
        a.B(x0, x1, -.045, .02, 1.28, 1.35, CEDAR, b=.008)
        cx, cz, q = (x0 + x1) / 2, 1.98, .50
        t = np.arange(20) * TAU / 20
        a.put(K.Piece([(cx + q * cos(k), -.012, cz + q * sin(k)) for k in t], [tuple(range(20))], None, cuv(cell_, np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1))), "lit", tint, 0, occ=.2)
        a.tube([(cx + (q + .02) * cos(k), -.02, cz + (q + .02) * sin(k)) for k in np.linspace(0, TAU, 25)], .042, CEDAR, "wood", 6, False)
        for k in range(-3, 4):
            h = math.sqrt(q * q - (k * .13) ** 2)
            a.tube([(cx + k * .13, -.030, cz - h), (cx + k * .13, -.030, cz + h)], .013, BAMBOO, "wood", 5)
        for k in (-1, 1):
            h = math.sqrt(q * q - (k * .19) ** 2)
            a.tube([(cx - h, -.044, cz + k * .19), (cx + h, -.044, cz + k * .19)], .011, BAMBOO, "wood", 5)
    elif kind == "board":
        boards(a, x0, x1, .50, 2.60)


def sash(a, x0, x1, z0, z1, y, col="#6E4E3A"):
    """落地门扇：木框、中梃、下腰板，不装玻璃（开着的门叠在一边）。"""
    for q0, q1, w0, w1 in ((x0, x0 + .055, z0, z1), (x1 - .055, x1, z0, z1), (x0 + .055, x1 - .055, z1 - .07, z1), (x0 + .055, x1 - .055, z0, z0 + .10), (x0 + .055, x1 - .055, z0 + .62, z0 + .66)):
        a.b(q0, q1, y - .016, y + .016, w0, w1, col, wear=.4)
    a.b(x0 + .055, x1 - .055, y - .008, y + .008, z0 + .10, z0 + .62, "#8A664A", skip="lrtb", wear=0)
    a.b((x0 + x1) / 2 - .012, (x0 + x1) / 2 + .012, y - .012, y + .012, z0 + .66, z1 - .07, col, skip="tb")


def rail(a, x0, x1, y, z, h=.82, post=1.9, col=CEDAR, snow=True, ends=(True, True), light=False):
    """高栏：望柱、三道横木、底下一排短立柱；架木头探出一截。沿局部 x。"""
    n = max(1, int(round((x1 - x0) / post)))
    xs = np.linspace(x0, x1, n + 1)
    for i, x in enumerate(xs):
        a.B(x - .042, x + .042, y - .042, y + .042, z, z + h + .03, cedar(a), b=.010)
        if not light:
            a.turn([(.034, 0), (.052, .025), (.040, .062), (.012, .092), (.002, .11)], x, y, z + h + .03, "#7E8F78", "metal", 7)       # 宝珠
    e0, e1 = (.16 if ends[0] else 0), (.16 if ends[1] else 0)
    a.B(x0 - e0, x1 + e1, y - .036, y + .036, z + h - .10, z + h - .035, CEDAR2, b=.010)
    a.B(x0, x1, y - .022, y + .022, z + h * .54, z + h * .54 + .05, CEDAR2, b=.006)
    a.B(x0, x1, y - .030, y + .030, z + .06, z + .12, CEDAR2, b=.008)
    for i in range(n):
        m = 3
        for k in range(1, m):
            x = xs[i] + (xs[i + 1] - xs[i]) * k / m
            a.b(x - .016, x + .016, y - .014, y + .014, z + .12, z + h * .54, CEDAR2, skip="tb", occ=.5)
        x = (xs[i] + xs[i + 1]) / 2
        a.b(x - .022, x + .022, y - .018, y + .018, z + h * .54 + .05, z + h - .10, CEDAR2, skip="tb", occ=.5)
    if snow:
        for p, q in zip(xs[:-1], xs[1:]):
            snow_bar(SR, a.wp((p + .05, y, z + h - .035)), a.wp((q - .05, y, z + h - .035)), .075, .075, .02, segs=1)
        for x in xs:
            snow_cap(SR, *a.wp((x, y, z + h + .12)), .062, h=.07, n=6)


def upper(a, side, z0, zf, zt, z1, n, blind=(), walls=(), gal=.70, span=None, nz=4):
    """楼上一面：一间间亮着的纸窗，外面一条窄外廊带高栏。
    z0 墙脚（埋进下层屋面）、zf 外廊地面、zt 窗顶、z1 墙顶；blind 挂帘的间，walls 做成灰泥墙的间；span 外廊的起止（局部 x）。"""
    t, yaw, L = side
    with a.at(t, yaw):
        px = np.linspace(.09, L - .09, n + 1)
        plast(a, 0, L, z0, zf - .05, K.srgb(PLAS) * .97)
        for x in np.linspace(.09, L - .09, max(2, n // 2) + 1):
            a.b(x - .07, x + .07, -.03, .02, z0, zf - .05, CEDAR, skip="kbt", wear=.3)
        a.beam((0, -.02, zf - .02), (L, -.02, zf - .02), .14, .14, CEDAR, segs=max(2, int(L / 4)), b=.012)
        for x in px:
            a.B(x - .075, x + .075, -.050, .08, zf, z1, cedar(a), b=.012)
        a.beam((0, -.03, z1 - .10), (L, -.03, z1 - .10), .13, .22, CEDAR, segs=max(2, int(L / 4)), b=.012)
        zs = zf + .22
        for i in range(n):
            x0, x1 = px[i] + .075, px[i + 1] - .075
            a.B(x0, x1, -.035, .03, zt, zt + .09, CEDAR2, b=.008)
            plast(a, x0, x1, zt + .09, z1 - .20)
            if i in walls:
                boards(a, x0, x1, zf + .05, zf + .62)
                a.b(x0, x1, -.036, .0, zf + .62, zf + .68, CEDAR, skip="klr")
                plast(a, x0, x1, zf + .68, zt)
                continue
            c, tint = pick_lit(a)
            a.b(x0, x1, -.02, .0, zf + .05, zs, CEDAR2, skip="klr", wear=.3)
            for k in range(2):
                q0, q1, yy = x0 + (x1 - x0) * k / 2, x0 + (x1 - x0) * (k + 1) / 2, (.012, .034)[k]
                a.front(c, q0, q1, zs, zt, yy, (.5 * k, 0, .5 * k + .5, 1), col=tint, mat="lit", occ=.15)
                kumiko(a, q0, q1, zs, zt, yy, 3, nz, "#7A5840", .022, frame_=.045)
            if i in blind:
                sudare(a, x0 + .02, x1 - .02, zt - (zt - zs) * a.rng.uniform(.34, .52), zt - .01, -.075)
        if gal:
            g0, g1 = span or (0.0, L)
            nb = max(3, int((g1 - g0) / 2.2))
            for j in range(4):                                                                              # 外廊地板，一条条顺长
                for k in range(nb):
                    p, q = g0 + (g1 - g0) * k / nb, g0 + (g1 - g0) * (k + 1) / nb
                    y1 = -.05 - j * (gal - .05) / 4
                    a.b(p + .003, q - .003, y1 - (gal - .05) / 4 + .006, y1, zf - .045, zf, "#7C5F49", skip="blr" if j < 3 else "lr", j=.08, wear=.4)
            for x in np.linspace(g0 + .15, g1 - .15, max(3, int((g1 - g0) / 1.3))):                          # 托木，头刷白
                a.b(x - .055, x + .055, -gal + .08, 0, zf - .20, zf - .045, CEDAR, skip="kt", wear=.4)
                a.b(x - .045, x + .045, -gal + .074, -gal + .08, zf - .19, zf - .055, "#EFE6D2", "plaster", "kbtlr", 0)
            a.beam((g0 - .12, -gal + .12, zf - .10), (g1 + .12, -gal + .12, zf - .10), .11, .10, CEDAR, segs=2)
            rail(a, g0 + .05, g1 - .05, -gal + .08, zf, .80, 1.95)


def lantern_box(a, x, y, z, w=.24, h=.38, wall_=True):
    """门灯：木框纸罩，贴墙挂。局部坐标，墙在 +y。"""
    a.b(x - w / 2 + .012, x + w / 2 - .012, y - w / 2 + .012, y + w / 2 - .012, z, z + h, "#FBF1D8", "lamp", "tb", 0)
    for sx in SIDES:
        for sy in SIDES:
            a.b(x + sx * (w / 2 - .010) - .012, x + sx * (w / 2 - .010) + .012, y + sy * (w / 2 - .010) - .012, y + sy * (w / 2 - .010) + .012, z - .02, z + h + .02, LACQ, skip="bt")
    for zz in (z + h * .5,):
        for sy in SIDES:
            a.b(x - w / 2, x + w / 2, y + sy * w / 2 - .006, y + sy * w / 2 + .006, zz - .008, zz + .008, LACQ, skip="lr")
    a.B(x - w / 2 - .02, x + w / 2 + .02, y - w / 2 - .02, y + w / 2 + .02, z - .045, z - .015, LACQ, b=.006)
    a.put(PG.loft([[(x + sx * q, y + sy * q, zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, zz in ((w * .74, z + h + .015), (w * .74, z + h + .035), (w * .20, z + h + .12))]), "wood", LACQ, 0)
    if wall_:
        a.b(x - .02, x + .02, y + w / 2, y + w / 2 + .20, z + h - .06, z + h - .02, LACQ, "metal")


SIDE1 = T.sides(-17.0, 17.0, 2.0, 20.0)


def body(a):
    """墙、柱、檐廊、外廊、门廊柱梁。"""
    r = a.rng
    # ------------------------------------------------ 一楼
    # 南面：x 从西往东（局部 x = X + 17）
    with a.at(*SIDE1["F"][:2]):
        g = lambda X: X + 17.0
        P = [g(q) for q in (-17 + .09, -16.05, -13.95, -11.5, -9.0, -6.65, -3.35, -.70, 2.0, 3.1, 5.05, 7.0, 9.0, 10.5, 12.6, 14.7, 17 - .09)]
        frame_wall(a, 34.0, P, z1=3.82)
        kinds = ["lattice", "open", "lattice", "open", "shoji", "open", "open", "open", "plaster", "open", "open", "round", "plaster", "bath", "bath", "bath"]
        for (u, v), k in zip(zip(P[:-1], P[1:]), kinds):
            if k == "bath":                                                                                 # 内汤朝湖的大窗：下半截板墙，上半敞开
                x0, x1 = u + .085, v - .085
                boards(a, x0, x1, .50, 1.30)
                a.B(x0, x1, -.09, .12, 1.30, 1.37, HINOKI2, b=.010)
                plast(a, x0, x1, 2.71, 3.58)
                a.b((x0 + x1) / 2 - .022, (x0 + x1) / 2 + .022, -.02, .03, 1.37, 2.60, CEDAR, skip="tb")
            elif k == "open":
                x0, x1 = u + .085, v - .085
                a.b(x0, x1, -.05, .12, .46, .546, "#8A664A", wear=.6)                                         # 敷居：和屋里的地板齐平
                a.b(x0, x1, .01, .05, 2.71, 3.58, "#8A664A", skip="lr", wear=0)                               # 内法上的栏间：竖棂
                for i in range(1, int((x1 - x0) / .16)):
                    x = x0 + i * .16
                    a.b(x - .014, x + .014, -.012, .01, 2.71, 3.58, CEDAR, skip="ktb", occ=.5)
            else:
                bay(a, u, v, k, z1=3.58, m=.12)
        # 开着的门扇：叠在一侧
        for X0, X1, w, yy in ((-16.0, -14.0, .62, .06), (-11.4, -9.1, .78, .05), (-11.36, -9.1, .78, .09), (-6.55, -3.4, .80, .05), (-6.50, -3.4, .80, .09), (-1.60, 0, .82, .05), (1.08, 0, .82, .05), (1.02, 0, .82, .09), (3.2, 0, .80, .05), (6.1, 0, .80, .05), (6.06, 0, .80, .09)):
            sash(a, g(X0), g(X0) + w, .535, 2.60, yy)
        sash(a, g(-3.52) - .78, g(-3.52), .535, 2.60, .05)
        lantern_box(a, g(-13.95), -.20, 2.02)
        lantern_box(a, g(9.0), -.20, 2.02)
    # 东面
    with a.at(*SIDE1["R"][:2]):
        P = [.09, 1.3, 3.2, 5.1, 7.0, 9.0, 11.0, 13.0, 15.2, 18 - .09]
        frame_wall(a, 18.0, P, z1=3.42)
        for (u, v), k in zip(zip(P[:-1], P[1:]), ["plaster", "bath", "bath", "plaster", "lattice", "plaster", "lattice", "board", "plaster"]):
            if k == "bath":
                x0, x1 = u + .085, v - .085
                boards(a, x0, x1, .50, 1.30)
                a.B(x0, x1, -.09, .12, 1.30, 1.37, HINOKI2, b=.010)
                plast(a, x0, x1, 2.71, 3.18)
                a.b((x0 + x1) / 2 - .022, (x0 + x1) / 2 + .022, -.02, .03, 1.37, 2.60, CEDAR, skip="tb")
            else:
                bay(a, u, v, k)
        # 厨房后门、柴火、气窗、排烟管、梯子
        a.B(13.25, 14.15, -.075, -.03, .52, 2.45, "#7A5A44", b=.012)
        for q in (.8, 1.45, 2.1):
            a.b(13.30, 14.10, -.095, -.075, q, q + .09, CEDAR, skip="k", wear=.4)
        a.B(13.95, 14.0, -.125, -.095, 1.35, 1.55, R.IRON, "metal", .004)
        a.B(13.0, 14.4, -.75, -.10, 0, .26, STONE, "stone", b=.03)
        walk("back_step", rect(17.10, 17.75, 15.0, 16.4, .26))
        with a.at((16.3, -.12, 0)):
            wood_pile(a, 1.9, .42, 1.15)
            a.solid(-1.10, 1.10, -.50, .05, 1.35)
        a.tube([(11.9, -.05, 2.95), (11.9, -.22, 2.95), (11.9, -.22, 3.15)], .07, "#8E9694", "metal", 8)
        for x, zz in ((4.95, 3.3), (17.6, 3.3)):
            downpipe(a, x, zz)
    # 北面（局部 x = 17 − X）
    with a.at(*SIDE1["B"][:2]):
        g = lambda X: 17.0 - X
        Xs = [17 - .09, 15.0, 12.6, 10.5, 8.4, 6.3, 4.2, 2.0, -.2, -1.65, -3.35, -6.65, -8.35, -10.4, -12.6, -14.8, -17 + .09]
        P = [g(X) for X in Xs]
        frame_wall(a, 34.0, P, z1=3.42, gap=(g(-3.35) + .06, g(-6.65) - .06))
        kinds = ["plaster", "lattice", "shoji", "shoji", "shoji", "shoji", "shoji", "round", "plaster", "side", "door", "side", "plaster", "lattice", "round", "lattice"]
        for (u, v), k in zip(zip(P[:-1], P[1:]), kinds):
            if k == "side":                                                                                # 玄关两翼：通高的细格子，里面透亮
                x0, x1 = u + .085, v - .085
                plast(a, x0, x1, 2.71, 3.18)
                lit(a, "lit_a", x0, x1, .98, 2.60, .03)
                boards(a, x0, x1, .50, .92)
                a.B(x0, x1, -.05, .02, .92, .98, CEDAR, b=.008)
                kumiko(a, x0, x1, .98, 2.60, .03, 11, 2, CEDAR2, .024, frame_=.05)
            elif k == "door":
                a.B(u + .085, v - .085, -.05, .10, 2.71, 3.18, CEDAR, b=.012)
                a.b(u + .085, v - .085, -.06, .12, .14, .184, "#8A664A", wear=.6)                             # 敷居：和石台、土间几乎齐平
                for q in (u, v):                                                                            # 门柱落在石头上
                    a.B(q - .085, q + .085, -.055, .10, .17, .52, cedar(a), b=.012)
            else:
                bay(a, u, v, k)
        # 雪季的家什：雪铲、草靴、伞架
        with a.at((g(-9.0), -.12, 0)):
            for dx, h, c in ((0, 1.45, "#B5523C"), (.32, 1.35, "#8E9694")):
                a.tube([(dx, -.30, .02), (dx, -.05, h)], .016, "#A67C52", "wood", 6)
                a.B(dx - .17, dx + .17, -.36, -.30, .02, .40, c, "paint", b=.012)
            a.solid(-.18, .50, -.38, .02, 1.45)
        with a.at((g(11.6), -.55, 0)):
            crates(a)
            a.solid(-.76, .98, -.24, .20, 1.1)
        for X in (8.4, -11.5):
            downpipe(a, g(X) + .14, 3.3)
    # 西面（局部 x = 20 − Y）
    with a.at(*SIDE1["L"][:2]):
        P = [.09, 2.2, 4.4, 6.6, 9.0, 11.0, 13.4, 15.7, 18 - .09]
        frame_wall(a, 18.0, P, z1=3.42)
        for (u, v), k in zip(zip(P[:-1], P[1:]), ["plaster", "lattice", "plaster", "lattice", "lattice", "plaster", "lattice", "plaster"]):
            bay(a, u, v, k)
        downpipe(a, 6.45, 3.3)
        with a.at((13.9, -.10, 0)):                                                                         # 挂着的蓑衣、笠和梯子
            a.beam((-.5, -.02, 1.95), (.9, -.02, 1.95), .05, .05, CEDAR2)
            for sx in (0, .42):
                a.beam((1.3 + sx, -.42, 0), (1.3 + sx, -.06, 2.75), .055, .05, "#A67C52", b=.008)
            for k in range(8):
                q = (k + .6) / 8.4
                a.bar((1.3, -.42 + .36 * q, 2.75 * q), (1.72, -.42 + .36 * q, 2.75 * q), .035, .035, "#B58E62")
            a.solid(1.26, 1.76, -.46, .02, 2.7)
    # ------------------------------------------------ 楼上
    b = BLK["A"]
    s = T.sides(*b)
    upper(a, s["F"], 4.6, 5.42, 6.98, 7.56, 8, blind=(2, 5), span=(.4, 16.0))
    upper(a, s["B"], 4.6, 5.42, 6.98, 7.56, 8, blind=(3,), walls=(), span=(0.0, 15.6))
    upper(a, s["L"], 4.6, 5.42, 6.98, 7.56, 5, gal=0, walls=(0, 1, 3, 4))
    b = BLK["B"]
    s = T.sides(*b)
    upper(a, s["F"], 4.2, 5.02, 6.56, 7.26, 4, blind=(1,))
    upper(a, s["B"], 4.2, 5.02, 6.56, 7.26, 4, blind=(2,))
    upper(a, s["R"], 4.2, 5.02, 6.56, 7.26, 6, blind=(3,), walls=(0, 5), span=(2.3, 11.3))
    b = BLK["C"]
    s = T.sides(*b)
    upper(a, s["F"], 4.05, 5.0, 6.08, 6.64, 2, gal=0, walls=(1,))
    upper(a, s["B"], 4.05, 5.0, 6.08, 6.64, 2, gal=0, walls=(0,))
    upper(a, s["L"], 4.05, 4.90, 6.08, 6.64, 4, gal=.62, walls=(0, 3), span=(1.6, 5.4), nz=3)
    b = BLK["T"]
    s = T.sides(*b)
    for k in "FRBL":                                                                                       # 望楼：四面都是灯
        upper(a, s[k], 8.45, 10.05, 11.56, 12.46, 3, gal=.78, span=(-.70, b[1] - b[0] + .70))
    for x in (b[0] - .70, b[1] + .70):
        for y in (b[2] - .70, b[3] + .70):
            a.turn([(.05, 0), (.075, .04), (.055, .10), (.012, .15), (.002, .18)], x, y, 10.88, "#7E8F78", "metal", 8)
    # B 的西墙露出 A 屋面的一截
    for y1 in (17.0, 5.0):
        with a.at((4.5, y1, 0), -pi / 2):
            plast(a, 0, 1.6, 4.15, 7.5)
            for x in (.07, 1.53):
                a.b(x - .07, x + .07, -.05, .02, 4.15, 7.4, CEDAR, skip="k")
            for zz in (5.02, 6.60, 7.2):
                a.b(.14, 1.46, -.035, .02, zz - .06, zz + .06, CEDAR, skip="klr")
    # ------------------------------------------------ 檐廊
    y0, y1, n = .60, 1.93, 9
    for j in range(n):
        p, q = y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n
        x = -16.0
        while x < 14.99:
            L = min(r.uniform(3.2, 4.6), 15.0 - x)
            L = 15.0 - x if 15.0 - x - L < 1.0 else L
            a.B(x + .003, x + L - .003, p + .004, q - .004, EN - .045, EN + r.normal(0, .0012), "#A88260", b=.008, j=.07, wear=.7)
            x += L
    a.beam((-16.02, .66, EN - .12), (15.02, .66, EN - .12), .13, .15, CEDAR, segs=8)
    a.beam((-16.02, 1.75, EN - .12), (15.02, 1.75, EN - .12), .12, .15, CEDAR, segs=6)
    col(-16, 15, .62, 1.95, 0, EN)
    posts = [-15.98, -13.95, -10.3, -6.7, -3.3, .2, 3.7, 7.2, 10.9, 14.93]
    for x in posts:
        a.B(x - .16, x + .16, .54, .86, -.04, .13, STONE, "stone", b=.03)
        a.B(x - .058, x + .058, .642, .758, .13, EN - .19, CEDAR, b=.01)
        a.B(x - .066, x + .066, .634, .766, EN, 3.10, cedar(a, 1.1), b=.016)                                  # 檐柱
        a.B(x - .30, x + .30, .64, .76, 3.08, 3.19, CEDAR, b=.012)                                          # 舟肘木
        col(x - .07, x + .07, .63, .77, EN, 2.98)
    for x in np.arange(-15, 15, 1.55):
        a.b(x - .05, x + .05, 1.70, 1.80, 0, EN - .19, CEDAR, skip="bt")
    a.tube([(x, .70, 3.285) for x in np.linspace(-17.2, 17.2, 12)], .095, "#8A664C", "wood", 8)               # 檐下通长的圆桁
    for p, q in ((-13.90, -6.70), (-3.30, 14.93)):
        k = [x for x in posts if p - .1 < x < q + .1]
        for u, v in zip(k[:-1], k[1:]):
            rail(a, u + .07, v - .07, .70, EN, .62, 1.75, CEDAR, light=True, ends=(False, False))
        col(p, q, .64, .76, EN, EN + .62)
    p = K.stone(r, 1.9, .62, .40, 3, .30, .05).move(-5.0, .22, .15)                                          # 沓脱石：顶面凿平
    p.V[:, 2] = np.minimum(p.V[:, 2], .29 + .012 * np.clip(p.V[:, 2] - .29, 0, 1))
    walk_top("step", p, .15)
    a.put(p, "stone", STONE, .02)
    snow_cap(SR, -5.0, .20, .30, .86, .24, .08, 12)
    # ------------------------------------------------ 门廊
    porch(a)
    noren_rods(a)


def wood_pile(a, w, d, h):
    """码好的柴：一根根，断面朝外，上面搭半截草帘。"""
    r = a.rng
    for i in range(int(h / .150)):
        n = int(w / .155)
        for k in range(n):
            x = -w / 2 + (k + .5 + .5 * (i % 2)) * w / n
            q = r.uniform(.062, .080)
            y0 = -d - .02 + r.normal(0, .015)
            a.put(K.lathe([(q, 0), (q, d)], 6, r, .10).turn(-pi / 2, 0, 0).move(x, y0, .075 + i * .142), "wood", ["#8A664A", "#7A5840", "#9A7654"][int(r.integers(3))], .06, smooth=False)
            t = np.arange(6) * TAU / 6
            a.put(K.Piece([(x + q * .96 * cos(e), y0 - .001, .075 + i * .142 + q * .96 * sin(e)) for e in t], [tuple(range(6))]).box_uv(r), "wood", "#DDB98A", .08)
    for s in SIDES:
        a.beam((s * (w / 2 + .10), -d / 2, 0), (s * (w / 2 + .10), -d / 2, h + .12), .07, .07, CEDAR2)
    snow_bar(SR, a.wp((-w / 2, -d / 2, h + .02)), a.wp((w / 2, -d / 2, h + .02)), d, .12, .03)


def crates(a):
    """厨房边的酒箱、萝卜和一只木桶。"""
    for x, z, c in ((-.5, 0, "#C9A25C"), (-.48, .30, "#B98E4A"), (.10, 0, "#B5523C")):
        a.b(x - .24, x + .24, -.18, .18, z, z + .27, c, "paint", "t", 0)
        for k in range(4):
            a.b(x - .25, x + .25, -.19, -.178, z + .02 + k * .065, z + .065 + k * .065, c, "paint", "k", .03, .4)
        for k in range(3 if z or x > 0 else 0):
            for m in range(2):
                R.bottle(a, x - .15 + k * .15, -.08 + m * .16, z + .02, .042, .30, "#5E7A50", n=5)
    a.turn([(.20, 0), (.24, .42), (.22, .42), (.18, .06), (.001, .06)], .72, -.05, 0, "#B58A5C", "wood", 12, smooth=False)
    for z in (.08, .32):
        a.turn([(.215 + z * .06, z), (.225 + z * .06, z + .03)], .72, -.05, 0, "#8E9694", "metal", 12)
    for k in range(4):
        t = k * 1.6
        a.turn([(.004, 0), (.040, .10), (.048, .24), (.030, .30)], .72 + .08 * cos(t), -.05 + .08 * sin(t), .20, "#F4F1E8", "paint", 7, rot=(.15 * cos(t), .15 * sin(t), 0))
        R.blades(a, .72 + .08 * cos(t), -.05 + .08 * sin(t), .50, 5, .26, .035)


def downpipe(a, x, z):
    """铜链雨落，底下一只石钵。"""
    for k in range(int((z - .4) / .26)):
        zz = z - .10 - k * .26
        a.turn([(.022, -.06), (.054, .05)], x, -.92, zz, "#7E8F78", "metal", 5, smooth=False)
    a.tube([(x, -.92, z), (x, -.92, .35)], .006, "#5F6E66", "metal", 4)
    a.turn([(.16, 0), (.24, .10), (.25, .24), (.20, .24), (.16, .16), (.001, .15)], x, -.92, 0, STONE, "stone", 11, rough=.03)
    a.solid(x - .23, x + .23, -1.15, -.69, .62)


def kara(x):
    """唐破风的轮廓：中间拱起、两肩反弯、檐角再翘一点。x 离中线的距离 → 高度。"""
    u = np.abs(np.asarray(x, float)) / PW
    return 3.62 + 1.28 * (1 + np.cos(pi * np.clip(u / .86, 0, 1))) / 2 + .16 * np.clip((u - .80) / .20, 0, 1) ** 1.8


def porch(a):
    r = a.rng
    # 石台、柱、础石
    for i in range(5):
        for j in range(3):
            x0, y0 = PX - 3.25 + i * 1.3, 19.95 + j * 1.2
            a.B(x0 + .008, x0 + 1.292, y0 + .008, y0 + 1.192, -.05, .18 + r.normal(0, .002), K.srgb("#C2BDB2") * r.uniform(.92, 1.05), "stone", b=.022, wear=.6)
    a.put(T.quad((PX - 3.23, 19.96, .172), (PX + 3.23, 19.96, .172), (PX + 3.23, 23.53, .172), (PX - 3.23, 23.53, .172)).box_uv(r), "stone", "#8F8B80", 0, occ=.5)
    for x in (PX - 2.95, PX + 2.95):
        for y in (23.15,):
            a.put(PG.loft([[(x + sx * q, y + sy * q, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.30, .16), (.30, .28), (.22, .36))]), "stone", "#D2CDC2", 0)
            a.B(x - .14, x + .14, y - .14, y + .14, .36, 3.10, "#6E4E3A", b=.026)
            a.b(x - .155, x + .155, y - .155, y + .155, .36, .52, "#7E8F78", "metal", "bt", 0, .4)
            for zz, w in ((3.10, .42), (3.22, .62)):                                                       # 斗与肘木
                a.B(x - w / 2, x + w / 2, y - .13, y + .13, zz, zz + .12, CEDAR, b=.02)
                a.B(x - .13, x + .13, y - w / 2, y + w / 2, zz, zz + .12, CEDAR, b=.02)
            col(x - .30, x + .30, y - .30, y + .30, 0, 3.2)
        a.beam((x, 23.15, 2.96), (x, 20.0, 2.96), .20, .30, "#6E4E3A", segs=2, b=.02)
    # 虹梁：微微拱起的粗梁，端头卷草
    t = np.linspace(-1, 1, 11)
    path = np.stack([PX + 3.28 * t, np.full(11, 23.15), 2.86 + .10 * (1 - t * t)], 1)
    a.put(PG.loft(PG.along(path, sec=[PG.rrect(.24, .36 - .08 * abs(q) ** 4, .03) for q in t]), wear=.6, rng=r), "wood", "#6A4A37", 0)
    for s in SIDES:
        a.put(K.Piece([(PX + s * x, 23.02, z) for x, z in ((3.26, 2.72), (3.46, 2.78), (3.52, 2.90), (3.40, 2.98), (3.26, 3.02))][::s], [tuple(range(5))]).box_uv(), "plaster", "#EFE6D2", 0)
    for s in SIDES:                                                                                        # 梁上的唐草线
        for k, (cx, q0) in enumerate(((1.9, .10), (2.35, .07))):
            a.tube([(PX + s * (cx + q0 * cos(e) * (1 - e / 9)), 23.275, 2.90 + q0 * sin(e) * (1 - e / 9)) for e in np.linspace(0, 5.4, 9)], .012, "#D8C49A", "plaster", 4, False)
    # 蟇股 + 木匾
    fr = [(-1.45, 0), (-1.10, .06), (-.80, .26), (-.55, .50), (.55, .50), (.80, .26), (1.10, .06), (1.45, 0)]
    a.put(K.Piece([(PX + x, 23.24, 3.09 + z) for x, z in fr[::-1]] + [(PX + x, 23.06, 3.09 + z) for x, z in fr[::-1]], [tuple(range(8)), tuple(range(15, 7, -1))] + [(i, 8 + i, 8 + (i + 1) % 8, (i + 1) % 8) for i in range(8)], [0, 0] + [.6] * 8).box_uv(), "wood", "#7A5842", 0)
    with a.at((PX, 23.36, 3.18), pi, K.rot(0, 0, pi) @ K.rot(.10, 0, 0)):
        a.B(-1.12, 1.12, 0, .07, -.02, .70, "#4A3226", b=.014)
        a.front("kanban", -1.04, 1.04, .035, .645, -.012)
        for q0, q1, w0, w1 in ((-1.12, 1.12, .645, .70), (-1.12, 1.12, -.02, .035), (-1.12, -1.055, .035, .645), (1.055, 1.12, .035, .645)):
            a.B(q0, q1, -.05, .01, w0, w1, "#3E2A20", b=.012)
        for sx in SIDES:
            for zz in (.02, .66):
                a.b(sx * 1.10 - .045, sx * 1.10 + .045, -.058, -.048, zz - .045, zz + .045, R.BRASS, "metal", "k", 0)
    # 屋面：铜板一片片，沿弧线铺；厚檐口三层
    n = 28
    u = np.linspace(-PW, PW, n + 1)
    arc = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(kara(u))))]
    nx = lambda x: unit(A3(-(kara(x + .02) - kara(x - .02)) / .04, 0, 1))
    Y0, Y1 = 16.4, PY
    V, F, uv, k = [], [], [], []
    for i in range(n):
        lo = i if u[i] < 0 else i + 1                                                                      # 下沿朝檐角
        hi = i + 1 if u[i] < 0 else i
        A, B = A3(u[lo] * 1.0, 0, float(kara(u[lo]))), A3(u[hi], 0, float(kara(u[hi])))
        na, nb = nx(u[lo]), nx(u[hi])
        y = Y0 + r.uniform(0, .5)
        ys = [Y0]
        while y < Y1 - .3:
            ys.append(y)
            y += r.uniform(.75, 1.15)
        ys.append(Y1)
        for p, q in zip(ys[:-1], ys[1:]):
            m = len(V)
            kk = r.normal(1, .07) * (1 + .10 * sin(p * 1.3 + i))
            for yy in (p + .004, q - .004):
                V += [A3(PX, yy, 0) + A - na * .01, A3(PX, yy, 0) + A + na * .040, A3(PX, yy, 0) + B + nb * .012]
            k += [kk * .55, kk * 1.06, kk * .94] * 2
            for a_, b_ in ((0, 1), (1, 2)):
                f = (m + a_, m + 3 + a_, m + 3 + b_, m + b_)
                nn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
                want = na if b_ == 2 else (A - B)
                F.append(f if nn @ want > 0 else f[::-1])
            for f in F[-2:]:
                uv += [(V[i_][1], arc[lo] + (.0 if (i_ - m) % 3 == 2 else .26)) for i_ in f]
    T.Asm.put(a, K.Piece(np.array(V), F, None, np.array(uv)), "metal", "#86A596", 0, k=np.array(k), occ=.5)
    m = 24
    x = np.linspace(-PW, PW, m + 1)
    z = kara(x)
    N_ = np.array([nx(q) for q in x])
    base = np.stack([PX + x, np.full(m + 1, PY), z], 1)
    for d0, d1, y, c, mt in ((.05, -.07, 0, "#7C9C8C", "metal"), (-.07, -.17, -.05, "#5E4638", "wood"), (-.17, -.26, -.11, "#6E5341", "wood")):    # 檐口层层收进
        E0, E1 = base + N_ * d0 + A3(0, y, 0), base + N_ * d1 + A3(0, y, 0)
        E2 = E1 + A3(0, -.12, 0)
        V = np.concatenate([E0, E1, E2])
        F = [f for i in range(m) for f in ((i + 1, i, m + 1 + i, m + 2 + i), (m + 2 + i, m + 1 + i, 2 * m + 2 + i, 2 * m + 3 + i))]
        p = K.Piece(V, F, np.tile([.5, 0], m)).box_uv(r)
        if np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])[1] < 0:
            p.F = [f[::-1] for f in p.F]
        a.put(p, mt, c, .02, occ=.4)
    # 唐破风板：一整块弯板，金具包尖
    y = PY - .24
    c0, c1 = base + N_ * -.25, base + N_ * (-.25) + np.stack([0 * x, 0 * x, -(.42 - .14 * np.abs(x / PW) ** 2)], 1)
    c0[:, 1] = c1[:, 1] = y
    a.put(PG.loft(np.stack([c0, c1, c1 - A3(0, .09, 0), c0 - A3(0, .09, 0)], 1), wear=.6, rng=r), "wood", "#5C4030", 0, occ=.4)
    e = np.stack([(c0 * .12 + c1 * .88), (c0 * .02 + c1 * .98)], 1) + A3(0, .012, 0)
    V = e.reshape(-1, 3)
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(m)]
    if np.cross(V[1] - V[0], V[3] - V[0])[1] < 0:
        F = [f[::-1] for f in F]
    a.put(K.Piece(V, F).box_uv(), "metal", R.BRASS, 0)
    for s in SIDES:
        q = c1[0 if s < 0 else -1]
        a.B(q[0] - .10, q[0] + .10, y - .10, y + .016, q[2] - .02, q[2] + .30, R.BRASS, "metal", b=.012)
    with a.at((PX, y + .03, float(kara(0)) - .30), pi):
        gegyo(a, .95)
        for sx in SIDES:                                                                                    # 兔毛通两翼
            H = [(.10, -.10), (.42, -.02), (.80, -.12), (.98, -.30), (.74, -.26), (.60, -.38), (.40, -.30), (.22, -.40)]
            P_ = [(sx * x_, -.03, z_) for x_, z_ in H]
            a.put(K.Piece(P_ if sx > 0 else P_[::-1], [tuple(range(8))]).box_uv(), "wood", "#7A5842", 0)
    # 门廊顶棚：弯的板和一排弯椽
    for i in range(m):
        A, B = base[i] - N_[i] * .24, base[i + 1] - N_[i + 1] * .24
        P_ = [A + A3(0, -.30, 0), B + A3(0, -.30, 0), B * A3(1, 0, 1) + A3(0, 19.6, 0), A * A3(1, 0, 1) + A3(0, 19.6, 0)]
        a.put(K.Piece(P_[::-1], [(0, 1, 2, 3)]).box_uv(r) if np.cross(P_[1] - P_[0], P_[3] - P_[0])[2] > 0 else K.Piece(P_, [(0, 1, 2, 3)]).box_uv(r), "wood", "#B08A62", .05, occ=.4)
    for yy in np.arange(20.3, PY - .4, .46):
        c = base[::2] - N_[::2] * .30
        c[:, 1] = yy
        a.put(PG.loft(PG.along(c, up=(0, 1, 0), sec=np.array([(-.05, -.04), (.05, -.04), (.05, .04), (-.05, .04)])), caps=False), "wood", CEDAR2, .04, occ=.5)
    xx = np.linspace(-PW + .35, PW - .35, 17)
    V = [(PX + q, 20.03, 3.36) for q in xx] + [(PX + q, 20.03, float(kara(q)) - .24) for q in xx]
    a.put(K.Piece(np.array(V), [(i + 1, i, 17 + i, 18 + i) for i in range(16)]).box_uv(r), "plaster", PLAS, 0, occ=.35)
    for q in (-1.65, 0, 1.65):
        a.b(PX + q - .06, PX + q + .06, 20.03, 20.09, 3.42, float(kara(q)) - .27, CEDAR, skip="f")
    a.b(PX - 2.7, PX + 2.7, 20.03, 20.08, 3.84, 3.94, CEDAR, skip="f")
    main_ridge(a, (PX, 16.6, float(kara(0)) + .02), (PX, PY + .04, float(kara(0)) + .02), KAWARA, .34, .26)
    # 门廊侧面封板：遮住披檐的切口
    for s in SIDES:
        a.b(PX + s * (PW - .32) - .03, PX + s * (PW - .32) + .03, 19.7, 21.35, 3.0, 3.54, CEDAR, skip="t")
    # 雪盖
    q = np.linspace(-PW - .10, PW + .10, 13)
    zz = kara(np.clip(q, -PW, PW))
    ys = [Y0 + .1, 18.2, 20, 21.8, PY - .15, PY + .10, PY + .15, PY + .12]
    lift = [.17, .18, .20, .19, .20, .15, .05, -.05]
    V = np.array([(PX + x_, y_, z_ + l_ * (1 if 0 < i < 12 else .55) + .03 * sin(x_ * 2 + y_)) for y_, l_ in zip(ys, lift) for i, (x_, z_) in enumerate(zip(q, zz))])
    F = [(j * 13 + i, j * 13 + i + 1, (j + 1) * 13 + i + 1, (j + 1) * 13 + i) for j in range(7) for i in range(12)]
    snow_put(SR, K.Piece(V, F))
    snow_bar(SR, (PX, 17.2, float(kara(0)) + .47), (PX, PY, float(kara(0)) + .47), .18, .16, .05)
    for x_ in np.arange(-PW + .2, PW, .27):
        if r.random() < .75:
            icicle(SR, PX + x_, PY + .05, float(kara(x_)) - .10, r.uniform(.06, .24), .018)


def roof_parts(a, rf):
    for k, s in rf.items():
        s.build()
    # 望楼尖上的铜饰、浴室屋面的汤气抜き
    x0, x1, y0, y1 = 15.05, 16.55, 5.2, 8.0
    zb = 4.10
    a.b(x0, x1, y0, y1, zb - .4, zb + .10, CEDAR, wear=.3)
    for s in SIDES:                                                                                        # 侧面百叶
        for k in range(4):
            z = zb + .16 + k * .10
            xx = (x0 + x1) / 2 + s * (x1 - x0) / 2
            a.bar((xx, y0 + .08, z), (xx, y1 - .08, z), .085, .018, CEDAR2, up=(s * .8, 0, .6))
        a.b(x0, x1, y0 if s < 0 else y1 - .06, y0 + .06 if s < 0 else y1, zb + .1, zb + .60, CEDAR, wear=.3)
    a.b(x0 + .1, x1 - .1, y0 + .06, y1 - .06, zb + .10, zb + .5, "#2C2624", "paint", "bt")
    v = Roof(a, x0 - .42, x1 + .42, y0 - .40, y1 + .40, zb + .62, .42, 0, "y", lift=.05, sag=.03, ov=.35, pitch=.36)
    v.build()
    a.mark("smoke", ((x0 + x1) / 2, (y0 + y1) / 2 - .5, zb + 1.0))
    # 厨房的烟囱：陶管、铁皮斗笠
    cx, cy = 15.7, 14.4
    a.B(cx - .24, cx + .24, cy - .24, cy + .24, 3.9, 4.75, "#A9A296", "stone", b=.03)
    a.turn([(.15, 4.72), (.13, 5.45), (.16, 5.47), (.16, 5.55)], cx, cy, 0, "#A8684A", "paint", 10)
    for k in range(4):
        a.b(cx + .12 * cos(k * pi / 2 + .4) - .012, cx + .12 * cos(k * pi / 2 + .4) + .012, cy + .12 * sin(k * pi / 2 + .4) - .012, cy + .12 * sin(k * pi / 2 + .4) + .012, 5.5, 5.72, R.IRON, "metal", "tb")
    a.turn([(.27, 5.68), (.28, 5.70), (.02, 5.86)], cx, cy, 0, "#6E7672", "metal", 10)
    snow_cap(SR, cx, cy, 5.76, .22, h=.12, n=8)
    a.mark("smoke", (cx, cy, 5.8))
    return v


def build_body(coll):
    a = Asm("RYOKAN_body", 8101)
    body(a)
    return a.done(coll)


def build_roof(coll):
    a = Asm("RYOKAN_roof", 8102)
    rf = make_roofs(a)
    v = roof_parts(a, rf)
    for s in [*rf.values(), v]:
        s.snow()
    return a.done(coll)


# ============================================================================ 室内：面、开口、骨架
Z_ = A3(0, 0, 1)


def pane(a, sk, o, ux, uy, L, H, holes=(), step=1.1, col="#FFFFFF", occ=.8, uv0=(0, 0), k=None):
    """一面铺着面材的矩形，挖掉 holes=[(u0, u1, v0, v1)]。法线 = ux × uy；uv 就是米，uv0 起点。"""
    o, ux, uy = A3(*o), A3(*ux), A3(*uy)
    xs = T.cuts(0, L, step, [v for h in holes for v in h[:2]])
    ys = T.cuts(0, H, step, [v for h in holes for v in h[2:]])
    n, V, F, uv = len(xs), [], [], []
    for y in ys:
        V += [o + ux * x + uy * y for x in xs]
    for j in range(len(ys) - 1):
        for i in range(n - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(h[0] < cx < h[1] and h[2] < cy < h[3] for h in holes):
                continue
            F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
            uv += [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
    use = np.unique([i for f in F for i in f])
    mp = np.zeros(len(V), int)
    mp[use] = np.arange(len(use))
    p = K.Piece(np.array(V)[use], [tuple(int(mp[i]) for i in f) for f in F], None, R.suv(sk, np.array(uv) + uv0))
    a.put(p, "skin", col, 0, k=1 + a.rng.normal(0, .012, len(use)), occ=occ)


def floor(a, sk, x0, x1, y0, y1, z=FL, holes=(), **k):
    pane(a, sk, (x0, y0, z), (1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, [(h[0] - x0, h[1] - x0, h[2] - y0, h[3] - y0) for h in holes], **k)


def ceiling(a, sk, x0, x1, y0, y1, z=CE, col="#E9D9BE", **k):
    pane(a, sk, (x1, y0, z), (-1, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, col=col, **k)


def walls(a, sk, x0, x1, y0, y1, z0=FL, z1=CE, holes={}, e={}, sides="FBLR", col="#FFFFFF", **k):
    """房间四面墙，朝里。holes[边] = [(u0, u1, z0, z1)]，u 用世界坐标；e[边] 是离墙线的距离（外墙 .14、隔墙 .06）。"""
    E = {**dict(F=.06, B=.06, L=.06, R=.06), **e}
    for s in sides:
        hz = s in "FB"
        L = (x1 - x0) if hz else (y1 - y0)
        o, ux, fl = {"F": ((x1, y0 + E["F"], z0), (-1, 0, 0), True), "B": ((x0, y1 - E["B"], z0), (1, 0, 0), False), "L": ((x0 + E["L"], y0, z0), (0, 1, 0), False), "R": ((x1 - E["R"], y1, z0), (0, -1, 0), True)}[s]
        lo = x0 if hz else y0
        hs = [((L - (h[1] - lo), L - (h[0] - lo)) if fl else (h[0] - lo, h[1] - lo)) + (h[2] - z0, h[3] - z0) for h in holes.get(s, ())]
        hs = [h for h in hs if h[3] > .01 and h[2] < z1 - z0 - .01]
        pane(a, sk, o, ux, Z_, L, z1 - z0, hs, col=col, uv0=(int(a.rng.integers(0, 6)), 0), **k)


def strip(a, s, c, u0, u1, z0, z1, d, col=CEDAR2, gaps=(), **k):
    """贴墙的横木：s 是墙的朝里方向 F/B/L/R，c 是墙面坐标，遇到 gaps 断开。"""
    seg = [(u0, u1)]
    for g in gaps:
        seg = [q for p, r_ in seg for q in ((p, min(r_, g[0])), (max(p, g[1]), r_)) if q[1] - q[0] > .04]
    for p, q in seg:
        lo, hi = (c, c + d) if s in "FL" else (c - d, c)
        if s in "FB":
            a.b(p, q, lo, hi, z0, z1, col, skip={"F": "f", "B": "k"}[s], wear=.45, **k)
        else:
            a.b(lo, hi, p, q, z0, z1, col, skip={"L": "l", "R": "r"}[s], wear=.45, **k)


def finish(a, x0, x1, y0, y1, gaps={}, e={}, z0=FL, z1=CE, rail_=2.08, base=.09, col=CEDAR2, sides="FBLR"):
    """幅木、长押、天花压条。gaps[边] = [(u0, u1)]（落地的开口）。"""
    E = {**dict(F=.06, B=.06, L=.06, R=.06), **e}
    for s in sides:
        c = {"F": y0, "B": y1, "L": x0, "R": x1}[s] + (E[s] if s in "FL" else -E[s])
        u0, u1 = (x0, x1) if s in "FB" else (y0, y1)
        if base:
            strip(a, s, c, u0, u1, z0, z0 + base, .018, col, gaps.get(s, ()))
        if rail_:
            strip(a, s, c, u0, u1, z0 + rail_, z0 + rail_ + .10, .030, col)
        strip(a, s, c, u0, u1, z1 - .055, z1, .045, col)


def way(a, hz, c, u0, u1, z1=2.62, t=.17, col=CEDAR, sill=True, z0=FL):
    """隔墙上的开口：两侧方柱、上框、贴地的敷居。hz：墙沿 x。"""
    B_ = (lambda p, q, w0, w1, z0_, z1_, **k: a.B(p, q, c + w0, c + w1, z0_, z1_, **k)) if hz else (lambda p, q, w0, w1, z0_, z1_, **k: a.B(c + w0, c + w1, p, q, z0_, z1_, **k))
    for u in (u0, u1):
        B_(u - .065, u + .065, -t / 2, t / 2, z0, CE, col=cedar(a), b=.012)
    B_(u0 + .065, u1 - .065, -t / 2 + .015, t / 2 - .015, z1, z1 + .11, col=col, b=.010)
    if sill:
        B_(u0 + .065, u1 - .065, -t / 2 + .015, t / 2 - .015, z0 - .01, z0 + .007, col="#8A664A", b=.003)


def koshi(a, hz, c, u0, u1, z0, z1, step=.12, w=.032, d=.055, col=CEDAR2):
    """透空的竖格子。"""
    n = max(2, int((u1 - u0) / step))
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        q = (u - w / 2, u + w / 2, c - d / 2, c + d / 2) if hz else (c - d / 2, c + d / 2, u - w / 2, u + w / 2)
        a.b(*q, z0, z1, col, skip="tb", wear=.3)


def studs(a, s, c, us, z0=FL, z1=CE, w=.11, d=.032):
    """真壁：墙面上露出来的柱子。"""
    for u in us:
        strip(a, s, c, u - w / 2, u + w / 2, z0, z1, d, cedar(a, 1.05))


def ranma(a, hz, c, u0, u1, z0=2.76, z1=3.16):
    """栏间：框里一排细棂，中段镂一道浪。"""
    koshi(a, hz, c, u0 + .07, u1 - .07, z0, z1, .15, .018, .03, "#8A6548")
    for z in (z0, z1 - .03):
        q = (u0 + .06, u1 - .06, c - .03, c + .03) if hz else (c - .03, c + .03, u0 + .06, u1 - .06)
        a.b(*q, z, z + .03, CEDAR2, wear=.3)


def inner_window(a, s, c, u0, u1, z0, z1, nx=6, nz=3, cell_="lit_a"):
    """外墙亮窗的里面：朝屋里的纸和细棂。c 是墙面坐标。"""
    yaw, o = {"F": (pi, (u1, c + .012)), "B": (0.0, (u0, c - .012)), "L": (pi / 2, (c + .012, u0)), "R": (-pi / 2, (c - .012, u1))}[s]
    with a.at((*o, 0), yaw):                                                                                  # 局部 −y 朝屋里
        lit(a, cell_, 0, u1 - u0, z0, z1, 0)
        kumiko(a, 0, u1 - u0, z0, z1, -.002, nx, nz, "#A37A56", .016, frame_=.05)


# ============================================================================ 小件
def lamp_round(a, x, y, z, r=.24, drop=.42, reach=5.5, mark=True):
    """纸灯笼吊灯。z 是灯中心。"""
    a.tube([(x, y, z + r * .86), (x, y, z + drop + r * .8)], .008, "#3B3634", "cloth", 4)
    pr = []
    for k in range(8):
        q = pi * k / 7
        pr.append((r * max(sin(q), .30), z - r * .86 * cos(q)))
        if k < 7:
            q += pi / 14
            pr.append((r * max(sin(q), .30) * .965, z - r * .86 * cos(q)))
    a.turn(pr, x, y, 0, "#FBF1D8", "lamp", 12, k=np.repeat([1.0 if i % 2 else .84 for i in range(len(pr))], 12))
    for s in SIDES:
        a.turn([(r * .30, z + s * r * .86 - .012), (r * .34, z + s * r * .86), (r * .30, z + s * r * .86 + .012)], x, y, 0, LACQ, "wood", 10)
    if mark:
        a.mark("lantern", (x, y, 1.35), reach=min(reach, 3.6))                                              # 灯点放低、照得近：页面的灯不管楼板，放高了会把屋顶的雪照黄


def lamp_box(a, x, y, z, w=.52, h=.30, drop=.40, reach=6.0, mark=True, d=None):
    """木格方灯，吊着。z 是灯底。"""
    d = d or w
    a.b(x - w / 2 + .02, x + w / 2 - .02, y - d / 2 + .02, y + d / 2 - .02, z + .02, z + h - .01, "#FBF1D8", "lamp", "", 0)
    for sx in SIDES:
        for sy in SIDES:
            a.b(x + sx * (w / 2 - .012) - .012, x + sx * (w / 2 - .012) + .012, y + sy * (d / 2 - .012) - .012, y + sy * (d / 2 - .012) + .012, z, z + h, CEDAR, skip="tb")
    for zz in (z, z + h - .024):
        for s in SIDES:
            a.b(x - w / 2, x + w / 2, y + s * (d / 2 - .012) - .012, y + s * (d / 2 - .012) + .012, zz, zz + .024, CEDAR)
            a.b(x + s * (w / 2 - .012) - .012, x + s * (w / 2 - .012) + .012, y - d / 2, y + d / 2, zz, zz + .024, CEDAR)
    for k in range(1, 4):
        for s in SIDES:
            u = x - w / 2 + w * k / 4
            a.b(u - .005, u + .005, y + s * (d / 2 - .014) - .006, y + s * (d / 2 - .014) + .006, z + .02, z + h - .02, CEDAR2, skip="tb")
            u = y - d / 2 + d * k / 4
            a.b(x + s * (w / 2 - .014) - .006, x + s * (w / 2 - .014) + .006, u - .005, u + .005, z + .02, z + h - .02, CEDAR2, skip="tb")
    for s in SIDES:
        a.tube([(x + s * w * .3, y, z + h), (x + s * w * .3, y, z + h + drop)], .006, "#3B3634", "cloth", 4)
    if mark:
        a.mark("lantern", (x, y, 1.35), reach=min(reach, 3.6))


def foot_lamp(a, x, y, z=FL, w=.20, h=.36, reach=0):
    """走廊脚边的小行灯。"""
    a.b(x - w / 2 + .014, x + w / 2 - .014, y - w / 2 + .014, y + w / 2 - .014, z + .05, z + h - .01, "#FBF1D8", "lamp", "b", 0)
    a.B(x - w / 2 - .008, x + w / 2 + .008, y - w / 2 - .008, y + w / 2 + .008, z, z + .05, LACQ, b=.006)
    for sx in SIDES:
        for sy in SIDES:
            a.b(x + sx * (w / 2 - .008) - .008, x + sx * (w / 2 - .008) + .008, y + sy * (w / 2 - .008) - .008, y + sy * (w / 2 - .008) + .008, z + .05, z + h, LACQ, skip="b")
    for zz in (z + .15, z + .25):
        for s in SIDES:
            a.b(x - w / 2, x + w / 2, y + s * (w / 2 - .006) - .004, y + s * (w / 2 - .006) + .004, zz, zz + .008, LACQ, skip="lr")
            a.b(x + s * (w / 2 - .006) - .004, x + s * (w / 2 - .006) + .004, y - w / 2, y + w / 2, zz, zz + .008, LACQ, skip="fk")
    if FL - .01 < a.wp((x, y, z))[2] < FL + .2:
        a.solid(x - w / 2 - .01, x + w / 2 + .01, y - w / 2 - .01, y + w / 2 + .01, z + .62)
    if reach:
        a.mark("lantern", (x, y, z + .3), reach=reach)


def zabu(a, x, y, z, yaw=0.0, cell_="cl_kasuri", s=.56, seat=True, back=False):
    """坐垫：中间一枚扎线。"""
    with a.at((x, y, z), yaw):
        def fn(u, v):
            p, q = np.sin((u - .5) * pi), np.sin((v - .5) * pi)
            h = np.sqrt(np.maximum((1 - p ** 4) * (1 - q ** 4), 0))
            return np.stack([s / 2 * p * (1 - .06 * (1 - q * q)), s / 2 * q * (1 - .06 * (1 - p * p)), .030 + .050 * h * (1 - .5 * np.exp(-(p * p + q * q) / .03))], 1)
        a.sheet(fn, 6, 6, cell_, (2, 2), fold=.8)
        a.put(PG.loft([[(p * k, q * k, zz) for p, q in ((-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2))] for k, zz in ((.90, .002), (.985, .032))], caps=False), "cloth", "#3C4A63" if cell_ != "cl_flower" else "#8E3A34", .03)
        a.orb(0, 0, .058, .012, col="#D9A441", mat="cloth", n=5, m=4)
        if back:                                                                                           # 座椅子
            t = np.linspace(-1, 1, 4)
            for u in (.19, 0, -.19):
                a.put(PG.loft([[(u + e * .075, s * .46 + f * .009 + .05 * q + .05 * q * q, .06 + .40 * (q + 1) / 2) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q in t]), "wood", "#8E5C3A", .03)
            a.B(-.27, .27, s * .46 + .06, s * .46 + .095, .42, .50, "#8E5C3A", b=.010)
            a.B(-.27, .27, -.22, s * .46, .001, .022, "#7A4E31", b=.006)
            a.solid(-.27, .27, s * .46 - .01, s * .46 + .11, .62)
        if seat:
            a.seat(0, 0, .062)
        if abs(a.wp((0, 0, 0))[2] - FL) < .02:                                                                                    # 铺在地上的坐垫踩上去是软软的一层
            q = s * .48
            walk("cushion", [a.wp((sx * q, sy * q, .050)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def flower_branch(a, P, r, cols, n=14, size=.028):
    """一枝梅：枝和贴枝的小花。"""
    P = np.asarray(P, float)
    a.tube(P, np.linspace(r, r * .35, len(P)), "#5E4234", "wood", 5)
    rr = a.rng
    for i in range(n):
        k = rr.integers(1, len(P))
        q = P[k - 1] + (P[k] - P[k - 1]) * rr.random() + rr.normal(0, size * .8, 3)
        d = unit(rr.normal(0, 1, 3) + A3(0, 0, .3))
        u = unit(np.cross(d, A3(.2, .1, 1)))
        v = np.cross(d, u)
        s_ = size * rr.uniform(.7, 1.2)
        a.put(K.Piece([q + s_ * (u * cos(m * TAU / 5) + v * sin(m * TAU / 5)) for m in range(5)] + [q - d * s_ * .3], [(m, (m + 1) % 5, 5) for m in range(5)]), "plant", cols[i % len(cols)], 0, k=np.r_[np.ones(5), .7])


def needle_tuft(a, x, y, z, n, L, cols=("#4E7A4E", "#3F6844", "#669058"), up=.6, sway=.006):
    """一把松针：每根一片细三角。"""
    r = a.rng
    V, F, C = [], [], []
    for i in range(n):
        d = unit(r.normal(0, 1, 3) * A3(1, 1, .6) + A3(0, 0, up)) * L * r.uniform(.7, 1.1)
        s = unit(np.cross(d, r.normal(0, 1, 3))) * L * .055
        b = len(V)
        V += [A3(x, y, z) - s, A3(x, y, z) + s, A3(x, y, z) + d]
        F.append((b, b + 1, b + 2))
        c = K.to_lin(cols[int(r.integers(len(cols)))])
        C += [c * .72, c * .72, c * 1.15]
    a.put(K.Piece(np.array(V), F), "plant", "#FFFFFF", 0, k=np.array(C), sway=np.tile([0, 0, sway], n), nrm=np.tile(unit(A3(0, 0, 1)), (len(V), 1)))


def ikebana(a, x, y, z, s=1.0, base="#3E5A66"):
    """大瓶插花：松枝、红梅、一枝南天。"""
    a.turn([(.07 * s, 0), (.13 * s, .05 * s), (.155 * s, .16 * s), (.10 * s, .30 * s), (.055 * s, .36 * s), (.075 * s, .40 * s), (.06 * s, .40 * s), (.04 * s, .34 * s)], x, y, z, base, "paint", 14)
    q = lambda *P: [(x + u * s, y + v * s, z + w * s) for u, v, w in P]
    flower_branch(a, q((0, 0, .36), (-.06, .02, .62), (-.24, .0, .86), (-.26, -.03, 1.12), (-.44, -.02, 1.30)), .016 * s, ("#C94B4B", "#E88C8C", "#F3E3DE"), 26, .034 * s)
    flower_branch(a, q((-.06, .02, .62), (.10, -.04, .92), (.06, -.05, 1.22), (.16, -.04, 1.42)), .012 * s, ("#C94B4B", "#E88C8C"), 14, .032 * s)
    a.tube(q((0, 0, .36), (.16, -.03, .58), (.38, -.06, .68), (.56, -.05, .64)), [.018 * s, .014 * s, .010 * s, .006 * s], "#6B4A36", "wood", 5)
    for u, v, w in ((.22, -.03, .64), (.38, -.06, .72), (.50, -.05, .70), (.58, -.04, .66), (.30, -.10, .70)):
        needle_tuft(a, x + u * s, y + v * s, z + w * s, 16, .15 * s)


def cat(a, x, y, z, yaw=0.0, s=1.0):
    """招财猫：举着右爪，红项圈金铃，抱一枚金小判。"""
    with a.at((x, y, z), yaw, None):
        W, RED, EAR = "#FAF6EC", "#C23B32", "#E9A9A2"
        o = lambda *p, **k: a.orb(p[0] * s, p[1] * s, p[2] * s, p[3] * s, (p[4] if len(p) > 4 else p[3]) * s, (p[5] if len(p) > 5 else p[3]) * s, **{"n": 10, "m": 7, "j": 0, **k})
        o(0, 0, .095, .085, .078, .098, col=W)
        o(0, -.012, .225, .076, .068, .064, col=W)
        for e in SIDES:
            a.put(K.Piece([(e * (.022) * s, -.012 * s, .270 * s), (e * .070 * s, -.012 * s, .258 * s), (e * .056 * s, -.012 * s, .322 * s), (e * .045 * s, .020 * s, .268 * s)], [(0, 1, 2), (1, 3, 2), (3, 0, 2)] if e > 0 else [(1, 0, 2), (3, 1, 2), (0, 3, 2)]), "paint", W, 0)
            a.put(K.Piece([(e * .032 * s, -.0135 * s, .275 * s), (e * .062 * s, -.0135 * s, .266 * s), (e * .053 * s, -.0135 * s, .308 * s)], [(0, 1, 2) if e > 0 else (1, 0, 2)]), "paint", EAR, 0)
            o(e * .040, -.066, .020, .034, .044, .022, col=W, n=7, m=5)
            o(e * .027, -.073, .232, .0095, .005, .012, col="#2E2723", n=6, m=4)
            o(e * .040, -.068, .212, .012, .006, .008, col="#F0B7AE", n=6, m=4)
        o(0, -.080, .216, .007, .005, .005, col="#D9705E", n=6, m=4)
        a.tube([(.066 * s, -.030 * s, .150 * s), (.098 * s, -.045 * s, .205 * s), (.094 * s, -.055 * s, .275 * s)], [.026 * s, .024 * s, .026 * s], W, "paint", 7)
        o(.094, -.058, .288, .028, .026, .026, col=W, n=7, m=5)
        o(-.060, -.066, .120, .026, .036, .026, col=W, n=7, m=5)
        a.turn([(.062 * s, .168 * s), (.070 * s, .176 * s), (.062 * s, .186 * s)], 0, -.008 * s, 0, RED, "cloth", 12)
        o(0, -.078, .166, .014, col=R.BRASS, mat="metal", n=7, m=5)
        o(-.012, -.084, .092, .036, .012, .052, col="#E3B84E", mat="metal", n=9, m=6)


NOREN = dict(       # 名: (图, 挂杆正中, 朝向, 总宽, 布长, 几幅)。布的下沿离脚下的地 1.28–1.38 米：主角 1.45 米，头和手正好碰到布
    gate=("noren_yu", (PX, 38.17, 2.385), pi, 2.48, 1.000, 4), genkan=("noren_mon", (PX, 20.20, 2.70), pi, 2.90, 1.190, 4),
    watari=("noren_yu", (-15.0, 1.93, 2.60), 0.0, 1.76, .735, 3), yu=("noren_en", (10.5, 9.12, 2.58), pi, 1.40, .700, 2))


def noren_cloth(a, cell_, w, h, n, sway=.05):
    """暖帘的布：n 幅各自独立，从挂杆正中（局部原点）往下垂；每幅横 8 格、竖 10 格均匀细分，页面据此掀布。局部 −y 是正面。"""
    cw, ch = CELLS[cell_][:2]
    crop = min(1.0, (cw / ch) / (w / h))                                                                    # 布比图扁就裁掉图的上边，字不压扁
    for i in range(n):
        u0, u1 = -w / 2 + w * i / n + .006, -w / 2 + w * (i + 1) / n - .006
        f = a.rng.uniform(0, 6)

        def fn(s, t):
            q = 1 - t
            return np.stack([u0 + s * (u1 - u0), .022 * np.sin(s * 9 + f) * q + .010 * np.sin(s * 5 + f + t * 3) * q, -.012 - (h - .012) * q - .006 * np.sin(s * 6 + f) * q], 1)
        p = K.sheet(fn, 8, 10, 1, 1)
        p.uv = cuv(cell_, np.stack([(i + p.uv[:, 0]) / n, p.uv[:, 1] * crop], 1))
        t = np.repeat(np.linspace(0, 1, 11), 9)
        a.put(p, "art", "#FFFFFF", 0, smooth=True, sway=sway * (1 - t) ** 1.2, k=1 + .10 * np.cos(np.tile(np.linspace(0, 1, 9), 11) * 9 + f) * (1 - t))


def noren_rods(a):
    """挂杆和帘头：不动的部分，归 RYOKAN_body。"""
    for cell_, o, yaw, w, h, n in NOREN.values():
        with a.at(o, yaw):
            a.tube([(-w / 2 - .12, 0, 0), (w / 2 + .12, 0, 0)], .017, "#A98A5A", "wood", 7)
            for i in range(n):                                                                              # 每幅布三只布襻，套在杆上
                for q in (.10, .50, .90):
                    x = -w / 2 + w * (i + q) / n
                    a.b(x - .030, x + .030, -.022, .022, -.030, .021, "#F0E8D6" if cell_ != "noren_mon" else "#6E4A39", "cloth", "b", 0)


def tray_tea(a, x, y, z, s=1.0, cups=2, col="#8C4A36"):
    R._tea(a, x, y, z, s, cups, col)


def rattan(a, x, y, z, yaw):
    """藤椅：弯扶手，藤编的座和背，一只靠垫。"""
    with a.at((x, y, z), yaw):
        c = "#B98A56"
        a.solid(-.33, .33, -.30, .42, .95)
        for s in SIDES:
            a.tube([(s * .30, -.30, 0), (s * .31, -.28, .40), (s * .33, -.24, .60), (s * .34, .05, .62), (s * .32, .26, .62)], .021, c, "wood", 6)
            a.tube([(s * .28, .34, 0), (s * .28, .30, .36), (s * .30, .30, .62), (s * .27, .40, .92)], .021, c, "wood", 6)
        a.tube([(-.27, .40, .92), (-.14, .43, .97), (.14, .43, .97), (.27, .40, .92)], .021, c, "wood", 6)
        a.b(-.29, .29, -.30, .30, .355, .395, "#C9A267", "weave", wear=.3)
        a.put(PG.loft([[(-.26, .30 + q * .10, .40 + q * .53), (.26, .30 + q * .10, .40 + q * .53), (.26, .33 + q * .10, .40 + q * .53), (-.26, .33 + q * .10, .40 + q * .53)] for q in (0, 1)]), "weave", "#C9A267", 0)
        for zz in (.10, .22):
            a.tube([(-.30, -.29, zz), (.30, -.29, zz)], .012, c, "wood", 5)
        a.puff(-.25, .25, -.27, .24, .39, .47, "#D9CDB4", n=2)
        a.sheet(lambda u, v: np.stack([-.21 + .42 * u, .20 + .09 * v - .05 * np.sin(pi * u) * np.sin(pi * v), .46 + .34 * v], 1), 4, 4, "yk_nami", (2, 2))
        a.seat(0, -.02, .47)


def folded(a, x, y, z, cell_, w=.30, d=.24, h=.055):
    """叠好的浴衣，压一条腰带。"""
    a.b(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h, "#EFE9DA", "cloth", "bt", .04)
    a.top(cell_, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + h, (0, 0, 1, d / w), occ=.4)
    a.b(x - w / 2 - .003, x + w / 2 + .003, y - .022, y + .022, z, z + h + .006, "#8E3A34" if a.rng.random() < .5 else "#C9A04E", "cloth", "b", 0)


def yukata(a, x, y, z, cell_, yaw=0.0, obi="#8E3A34", s=1.0):
    """衣桁上展开挂着的浴衣：两只袖、交领、腰带搭在竿上。z 是竿高，背面靠墙。"""
    with a.at((x, y, z), yaw):
        a.tube([(-.66 * s, -.05, 0), (.66 * s, -.05, 0)], .013, "#8A6242", "wood", 6)
        f = a.rng.uniform(0, 6)
        L = 1.30 * s

        def body(u, v):
            w = (.30 + .035 * (1 - v)) * s
            return np.stack([(-1 + 2 * u) * w, -.062 - .020 * np.sin(u * 12 + f) * (1 - v) - .012, -L * (1 - v)], 1)
        a.sheet(body, 9, 6, cell_, (3, 6), fold=1.1, sway=.012 * np.repeat(1 - np.linspace(0, 1, 7), 10))
        for e in SIDES:
            def sl(u, v):
                return np.stack([e * (.30 + .33 * u) * s, -.066 - .012 * np.sin(u * 7 + f) * (1 - v), -.52 * s * (1 - v) - .02 * u * (1 - v)], 1)
            a.sheet(sl, 3, 3, cell_, (3, 3), flip=e < 0, sway=.010 * np.repeat(1 - np.linspace(0, 1, 4), 4))
        for e, y_ in ((1, -.082), (-1, -.088)):                                                             # 交领
            P = [(e * .10 * s, y_, .01), (e * .155 * s, y_, .01), (-e * .02 * s, y_ - .008, -.52 * s), (-e * .075 * s, y_ - .008, -.52 * s)]
            a.put(T.quad(*(P if e < 0 else P)).box_uv(), "cloth", "#F4EFE2", 0)
        a.b(-.30 * s, .30 * s, -.100, -.080, -.60 * s, -.50 * s, obi, "cloth", "k", 0)
        for u in (.06, .11):
            a.b(u - .02, u + .02, -.108, -.100, -.86 * s, -.55 * s, obi, "cloth", "k", 0)


def basket(a, x, y, z, w=.44, d=.32, h=.22, towel=True, yu=None):
    """脱衣竹篮，里面叠着毛巾和浴衣。"""
    a.put(PG.loft([[(x + sx * w / 2 * q, y + sy * d / 2 * q, z + zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, zz in ((.86, 0), (1.0, h), (.95, h), (.83, .03))], caps=False), "weave", "#C9A267", .04)
    a.tube([(x + sx * w / 2, y + sy * d / 2, z + h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], .014, "#A97E4A", "wood", 5, False)
    a.b(x - w * .42, x + w * .42, y - d * .42, y + d * .42, z + .02, z + .03, "#8A6A40", "weave", "b")
    if yu:
        folded(a, x - .03, y, z + .03, yu, w * .66, d * .70, .09)
    if towel:
        a.puff(x - .13, x + .13, y - .10, y + .06, z + .10, z + h - .015, "#F6F3EA", n=1)


def bucket(a, x, y, z, s=1.0):
    """桧木小桶，两道铜箍。"""
    a.turn([(.105 * s, 0), (.118 * s, .135 * s), (.106 * s, .135 * s), (.094 * s, .02 * s), (.001, .02 * s)], x, y, z, HINOKI, "wood", 11, smooth=False, j=.05)
    for q in (.03, .10):
        a.turn([(.108 * s + q * .09, q * s), (.112 * s + q * .09, (q + .014) * s)], x, y, z, "#C08A52", "metal", 11)


def stool_bath(a, x, y, z, yaw=0.0):
    with a.at((x, y, z), yaw):
        a.B(-.17, .17, -.12, .12, .20, .235, HINOKI, b=.010)
        for s in SIDES:
            a.B(s * .13 - .014, s * .13 + .014, -.11, .11, 0, .20, HINOKI2, b=.006)
        a.b(-.12, .12, -.012, .012, .08, .12, HINOKI2)


# ============================================================================ 各个房间。a = RYOKAN_in（固定件），p = RYOKAN_props（家什）
def lay_floor(a, x0, x1, y0, y1, holes=(), sk="PlankOld", col="#FFFFFF"):
    floor(a, sk, x0, x1, y0, y1, holes=holes, col=col)


def genkan(a, p):
    """玄关：石板土间、一道木台阶、两边鞋柜、伞、拖鞋。"""
    r = a.rng
    x0, x1, y0, y1 = -8.0, -2.0, 16.9, 20.0
    for i in range(6):
        for j in range(3):
            u, v = x0 + i, 17.42 + j * .84
            a.B(u + .006, u + .994, v + .006, v + .834, .10, .18 + r.normal(0, .0015), K.srgb("#8E8F8A") * r.uniform(.90, 1.10), "stone", b=.012, wear=.4)
    a.put(T.quad((x0, 17.40, .173), (x1, 17.40, .173), (x1, 19.95, .173), (x0, 19.95, .173)).box_uv(r), "stone", "#6E6F6A", 0, occ=.5)    # 石缝垫实
    a.B(x0 + .05, x1 - .05, 17.12, 17.46, .10, .37, "#9A7350", b=.016)                                         # 式台
    a.B(x0 + .05, x1 - .05, 16.86, 17.14, .10, FL + .004, "#7E5A40", b=.018)                                   # 上框
    walls(a, "Plaster", x0, x1, 16.9, 20.0, .18, CE, holes=dict(B=[(-8, -6.65 + .02, .98, 2.60), (-6.65, -3.35, .18, 2.71), (-3.35 - .02, -2, .98, 2.60)]), e=dict(B=.12), sides="BLR", col="#F6EEDF")
    for s, c in (("L", x0 + .06), ("R", x1 - .06)):
        strip(a, s, c, 16.9, 20, .18, 1.18, .02, CEDAR2)
        strip(a, s, c, 16.9, 20, 1.18, 1.24, .035, CEDAR)
        strip(a, s, c, 16.9, 20, CE - .06, CE, .045, CEDAR)
    inner_window(a, "B", 19.88, -8.0, -6.72, .98, 2.60, 6, 4)
    inner_window(a, "B", 19.88, -3.28, -2.0, .98, 2.60, 6, 4)
    ceiling(a, "CeilWood", x0, x1, 16.9, 20.0)
    for x in np.linspace(x0 + 1, x1 - 1, 5):
        a.beam((x, 16.9, CE - .09), (x, 19.88, CE - .09), .12, .16, CEDAR, b=.012)
    a.beam((x0, 16.98, 2.92), (x1, 16.98, 2.92), .18, .30, cedar(a, 1.1), segs=2, b=.02)                       # 迎面一道大梁
    for x in (x0, x1):
        a.B(x - .09, x + .09, 16.80, 17.00, .1, CE, cedar(a, 1.1), b=.014)
    for y, yaw, x in ((18.55, pi / 2, x0 + .07), (18.55, -pi / 2, x1 - .07)):
        with p.at((x, y, .18), yaw):
            R.ShoeCabinet(p)
        col(min(x, x + .42 * (1 if yaw > 0 else -1)), max(x, x + .42 * (1 if yaw > 0 else -1)), y - .62, y + .62, 0, 1.3)
    with p.at((x1 - .10, 19.55, .18), -pi / 2):
        R.UmbrellaStand(p)
        p.solid(-.13, .13, -.28, 0, .9)
    for k, x in enumerate((-7.2, -6.7, -3.3, -2.8)):                                                            # 台阶上一溜拖鞋
        for s in SIDES:
            p.puff(x + s * .058 - .046, x + s * .058 + .046, 16.92, 17.12, FL + .004, FL + .026, "#7A3A34", n=1)
            p.puff(x + s * .058 - .050, x + s * .058 + .050, 16.90, 17.00, FL + .014, FL + .062, "#9E4B40", n=1)
    for x, c in ((-6.45, "#3F3B39"), (-3.62, "#A9764A")):                                                        # 客人脱下的鞋
        for s in SIDES:
            p.puff(x + s * .055 - .045, x + s * .055 + .045, 17.52, 17.78, .18, .245, c, "paint", 1, .4)
    lamp_box(p, -5.0, 18.6, 2.52, .74, .30, .42, 5.5, d=.74)
    walk("genkan", rect(x0, x1, 17.46, 19.95, .18), rect(x0, x1, 17.12, 17.46, .37), rect(x0, x1, 16.82, 17.14, FL))
    col(x0 - .08, x0 + .06, 17.0, 20, 0, CE)
    col(x1 - .06, x1 + .08, 17.0, 20, 0, CE)


def lobby(a, p):
    """帐场：账本、铃、灯、木牌钥匙、招财猫；对面一架金屏风和大瓶插花；上楼的箱阶。"""
    x0, x1, y0, y1 = -9.0, 2.0, 11.0, 16.9
    lay_floor(a, x0, x1, y0 - .08, y1, col="#F6E7D4")
    walls(a, "Juraku", x0, x1, y0, y1, holes=dict(B=[(-8, -2, FL, CE)]), sides="BLR")
    finish(a, x0, x1, y0, y1, gaps=dict(B=[(-8.05, -1.95)]), sides="BLR")
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    for y in (12.6, 14.6):
        a.beam((x0, y, CE - .12), (x1, y, CE - .12), .20, .24, cedar(a, 1.05), segs=3, b=.018)
    studs(a, "L", x0 + .06, (13.0 - 1.45, 16.0))
    studs(a, "R", x1 - .06, (11.6, 12.75, 15.15))
    # 帐场台
    cx0, cx1, cy0, cy1 = -.95, -.28, 12.0, 15.2
    a.b(cx0 + .06, cx1, cy0 + .04, cy1 - .04, FL, FL + .96, "#8A5C3C", wear=0, skip="b")
    a.B(cx0 - .05, cx1 + .06, cy0 - .04, cy1 + .04, FL + .96, FL + 1.02, "#A8703F", b=.014)
    a.B(cx0, cx0 + .06, cy0, cy1, FL, FL + .10, CEDAR, b=.008)
    koshi(a, False, cx0 + .03, cy0 + .04, cy1 - .04, FL + .10, FL + .92, .10, .030, .04, "#6E4A33")
    a.B(cx0 - .005, cx0 + .06, cy0, cy1, FL + .90, FL + .96, CEDAR, b=.008)
    for y in (cy0, cy1):
        a.B(cx0 - .01, cx0 + .08, y - .045, y + .045, FL, FL + .96, CEDAR, b=.010)
    col(cx0 - .05, cx1 + .06, cy0 - .05, cy1 + .05, 0, FL + 1.05)
    t = FL + 1.02
    with p.at((-.62, 0, t)):
        p.top("ledger", -.20, .20, 13.12, 13.50, .012)
        p.B(-.21, .21, 13.10, 13.52, 0, .010, "#5E3E2C", b=.003)
        p.tube([(.16, 13.36, .02), (.26, 13.18, .03)], .006, "#2E2723", "wood", 5)
        p.turn([(.055, 0), (.055, .012), (.012, .016), (.042, .022), (.046, .040), (.030, .062), (.006, .070), (.006, .082)], -.08, 12.72, 0, R.BRASS, "metal", 12)
        cat(p, .02, 14.72, 0, -pi / 2, 1.25)
        p.turn([(.05, 0), (.062, .06), (.045, .12), (.05, .13), (.038, .13)], .05, 12.24, 0, "#7F9DB4", n=10)
        R.flowers(p, .05, 12.24, .10, 9, .09, .20, ("#C94B4B", "#F3E3DE", "#E88C8C"), .034)
        p.B(-.12, .12, 14.02, 14.22, 0, .006, "#6B4430", b=.002)
        for k in range(4):
            R.cup(p, -.06 + .06 * (k % 2) * 2, 14.07 + .10 * (k // 2), .006, .028, .045, ["#E9E4D6", "#A9B8A0"][k % 2])
    with p.at((-.45, 15.0, t)):
        foot_lamp(p, 0, 0, 0, .20, .40)
    # 墙上的钥匙格：木牌挂红绳
    with p.at((x1 - .07, 13.9, 0), -pi / 2):
        W = 1.5
        p.B(-W / 2, W / 2, -.10, 0, 1.60, 2.42, "#6E4A33", b=.010)
        for i in range(6):
            for j in range(3):
                x, z = -W / 2 + .14 + i * .244, 2.30 - j * .26
                p.b(x - .10, x + .10, -.105, -.098, z - .20, z + .04, "#4A3226", skip="k", wear=0)
                p.orb(x, -.110, z, .009, col=R.BRASS, mat="metal", n=5, m=3)
                if (i * 5 + j * 3) % 7:
                    p.b(x - .032, x + .032, -.124, -.110, z - .155, z - .035, "#D9B482", wear=.4)
                    p.b(x - .018, x + .018, -.1255, -.124, z - .135, z - .055, INK, "paint", "klrtb", 0)
                    p.b(x - .005, x + .005, -.118, -.112, z - .035, z, "#B5432F", "cloth", "k", 0)
        p.B(-W / 2 - .05, W / 2 + .05, -.30, 0, .98 + FL - .55, 1.02 + FL - .55, "#8A5C3C", b=.008)
        for k in range(5):
            R.bottle(p, -.55 + k * .10, -.14, 1.02, .034, .26, ["#5E7A50", "#8A5A3C", "#6F8FA8"][k % 3])
        R.kettle(p, .45, -.15, 1.02, .8)
    col(x1 - .40, x1, 13.08, 14.72, 0, 2.4)
    with p.at((x1 - .07, 12.2, 2.30), -pi / 2):
        R.ClockPendulum(p)
    with p.at((x1 - .07, 15.7, 2.25), -pi / 2):
        R.CalendarWall(p)
    # 箱阶：贴北墙，上到二楼的暗口
    with p.at((-.45, y1 - .07, FL)):
        R.StairWood(p)
    col(-1.75, .85, y1 - 1.0, y1, 0, CE)
    a.b(-.4, .95, y1 - 1.0, y1 - .06, CE - .012, CE - .004, "#1E1714", "paint", "tfklr", 0)
    p.tube([(-1.72, y1 - 1.0, FL + .80), (-1.72, y1 - .55, FL + .62), (-1.72, y1 - .10, FL + .80)], .014, "#C23B32", "cloth", 6)      # 「止步」的红绳
    # 金屏风 + 插花
    with p.at((x0 + .16, 13.75, FL), pi / 2):
        byobu(p, 6, .70, 1.62, "byobu")
    col(x0, x0 + .55, 11.7, 15.9, 0, 2.2)
    p.B(-8.28, -7.68, 13.30, 14.20, FL, FL + .30, LACQ, b=.014)
    ikebana(p, -7.98, 13.75, FL + .30, 1.15)
    col(-8.3, -7.66, 13.28, 14.22, 0, 1.6)
    with a.at((-4.9, 13.75, FL + .002), 0, np.diag([1.62, 1.62, .25])):                                       # 地毯算地面的一部分，归固定件
        R.RugStripe(a)
    with p.at((x0 + .10, 16.35, FL), pi / 2):
        p.B(-.42, .42, -.36, 0, 0, .52, "#7E5A40", b=.012)
        p.B(-.45, .45, -.39, 0, .52, .56, "#A8703F", b=.010)
        for i, (c, w) in enumerate((("#2F4A72", .20), ("#9E3B34", .17), ("#E3B84E", .15))):
            p.b(-.36 + i * .25, -.36 + i * .25 + w, -.30, -.10, .56, .66 + .04 * i, c, "paint", "b", 0)
            p.b(-.36 + i * .25 + w * .3, -.36 + i * .25 + w * .7, -.305, -.095, .56, .664 + .04 * i, "#F4EFE2", "paint", "b", 0)
        p.front("tins", -.38, .38, .12, .40, -.362)
    lamp_box(p, -5.0, 13.7, 2.36, 1.10, .34, .42, 6.5, d=1.10)
    p.mark("guest", (.75, 13.6, FL), -pi / 2, pose="bow", role="okami")
    p.mark("guest", (-2.0, 13.3, FL), pi / 2, pose="idle")
    walk("floor", rect(-17, 17, 9.0, 11.0, FL), rect(x0, x1, 11.0, 16.9, FL))
    walk("rug", rect(-16.6, 16.6, 9.42, 10.58, FL + .009))


def byobu(a, n, w, h, cell_, fold=.19, col=LACQ):
    """折屏：n 扇，局部 −y 朝外，立在 y=0 附近，总宽约 n·w。"""
    W = n * w * math.cos(math.asin(min(fold / w, 1)))
    xs = np.linspace(-W / 2, W / 2, n + 1)
    ys = [-.06 - (fold if i % 2 else 0) for i in range(n + 1)]
    for i in range(n):
        A, B = A3(xs[i], ys[i], 0), A3(xs[i + 1], ys[i + 1], 0)
        d = unit(B - A)
        nn = np.cross(d, Z_)
        m = A3(0, 0, 1)
        P = [A + d * .02 + nn * .012 + m * .04, B - d * .02 + nn * .012 + m * .04, B - d * .02 + nn * .012 + m * (h - .02), A + d * .02 + nn * .012 + m * (h - .02)]
        a.pic(cell_, P, (i / n, 0, (i + 1) / n, 1), occ=.35)
        a.put(K.Piece([A - nn * .010 + m * .02, B - nn * .010 + m * .02, B - nn * .010 + m * h, A - nn * .010 + m * h], [(1, 0, 3, 2)]).box_uv(), "cloth", "#6E5A44", 0)
        for q0, q1 in ((A + m * .01, A + m * h), (B - m * -.01, B + m * h)):
            a.bar(q0 + d * (.011 if q0 is not None and np.allclose(q0[:2], A[:2]) else -.011), q1 + d * (.011 if np.allclose(q1[:2], A[:2]) else -.011), .024, .032, col, up=nn)
        for z in (.025, h - .012):
            a.bar(A + m * z, B + m * z, .024, .032, col, up=m)


def hall(a, p):
    """走廊：暗色长板、一条织毯、脚边的小灯，格子的影子落在地上。"""
    x0, x1, y0, y1 = -17.0, 17.0, 9.0, 11.0
    lay_floor(a, x0, x1, y0, y1, col="#EBD6BE")
    hF = [(-14.5, -12.0, FL, 2.62), (-7.0, -3.0, FL, 2.72), (-2.8, 1.8, 1.05, 2.72), (2.9, 3.9, FL, 2.62), (9.7, 11.3, FL, 2.62)]
    hB = [(-14.2, -11.6, FL, 2.62), (-9.0, 2.0, FL, CE), (4.6, 8.2, FL, 2.62)]
    walls(a, "Juraku", x0, x1, y0, y1, holes=dict(F=hF, B=hB, L=[(9.45, 10.55, 1.22, 2.44)], R=[(9.1, 10.9, 1.22, 2.44)]), e=dict(L=.14, R=.14))
    finish(a, x0, x1, y0, y1, gaps=dict(F=[h[:2] for h in hF if h[2] == FL], B=[h[:2] for h in hB]), e=dict(L=.14, R=.14), rail_=0)
    inner_window(a, "L", x0 + .14, 9.45, 10.55, 1.22, 2.44)
    inner_window(a, "R", x1 - .14, 9.1, 10.9, 1.22, 2.44)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    studs(a, "F", y0 + .06, (-16.0, -10.4, -9.0, 2.0, 6.0, 8.3, 13.2, 15.2))
    studs(a, "B", y1 - .06, (-16.0, -10.3, 2.95, 10.0, 12.5, 14.6))
    for x in np.arange(-15.7, 17, 1.9):
        a.b(x - .05, x + .05, y0 + .06, y1 - .06, CE - .10, CE, CEDAR, skip="tfk", wear=.4)
    a.b(-16.6, 16.6, 9.42, 10.58, FL + .002, FL + .008, "#7E3A36", "cloth", "b", 0, .1)                          # 织毯和两道边
    for y in (9.50, 10.50):
        a.b(-16.6, 16.6, y - .022, y + .022, FL + .008, FL + .010, "#D8C08A", "cloth", "bfklr", 0, 0)
    for u0, u1 in ((-14.5, -12.0), (-7.0, -3.0), (2.9, 3.9), (9.7, 11.3)):
        way(a, True, 9.0, u0, u1, 2.62 if u0 != -7.0 else 2.72)
    for u0, u1 in ((-14.2, -11.6), (4.6, 8.2)):
        way(a, True, 11.0, u0, u1)
    ranma(a, True, 9.0, -7.0, -3.0, 2.84, 3.20)
    # 走廊和休息厅之间的细格子
    a.B(-2.9, 1.9, 8.93, 9.07, 1.00, 1.06, CEDAR, b=.010)
    a.B(-2.9, 1.9, 8.93, 9.07, 2.72, 2.82, CEDAR, b=.010)
    koshi(a, True, 9.0, -2.86, 1.86, 1.06, 2.72, .13)
    for x in (-9.0, -7.0, -3.0, 2.0):                                                                            # 帐场一侧的立柱和梁
        a.B(x - .10, x + .10, 10.90, 11.10, FL, CE, cedar(a, 1.1), b=.016)
        col(x - .11, x + .11, 10.88, 11.12, 0, CE)
    a.beam((-9, 11.0, 2.90), (2, 11.0, 2.90), .16, .28, cedar(a, 1.05), segs=3, b=.018)
    r = a.rng
    for k, (x, y) in enumerate(((-16.2, 10.78), (-10.4, 10.78), (-10.4, 9.22), (-.5, 9.22), (3.2, 10.78), (6.4, 9.22), (9.4, 10.78), (14.6, 9.22), (14.6, 10.78))):
        foot_lamp(p, x, y)
        s = 1 if y < 10 else -1
        for i in range(-3, 4):                                                                                    # 灯前的地板上，格子的影子散开
            t0, t1 = i * .040, i * .17
            P = [(x + t0 - .006, y + s * .12, FL + .003), (x + t0 + .006, y + s * .12, FL + .003), (x + t1 + .022, y + s * .355, FL + .003), (x + t1 - .022, y + s * .355, FL + .003)]
            a.put(T.quad(*(P if s > 0 else P[::-1])).box_uv(), "wood", "#3A261C", 0, occ=0)
    for x, rr in ((-12.9, 4.6), (-5.0, 4.6), (6.4, 4.6), (12.6, 4.6)):
        lamp_round(p, x, 10.0, 2.70, .19, .30, rr, mark=x < 10)
    for x, y, yaw, c in ((-15.6, y1 - .07, 0, "ArtFuji"), (10.6, y1 - .07, 0, "ArtSet"), (7.6, y0 + .07, pi, "ArtFuji")):
        with p.at((x, y, 2.25), yaw):
            getattr(R, c)(p)
    with p.at((11.95, y0 + .068, 1.30), pi):                                                                       # 汤的指引牌
        p.front("guide", -.28, .28, 0, .72, -.03)
        R.frame(p, -.30, .30, -.02, .74, -.02, .035, .04, CEDAR)
    col(-9.2, -8.9, 9, 9.1, 0, .1)


def lounge(a, p):
    """休息厅：下沉的地炉座，自在钩吊着铁壶，正对湖山；西边两把藤椅。"""
    x0, x1, y0, y1 = -9.0, 2.0, 2.0, 9.0
    px, py, h0, zb = -.75, 5.35, 1.62, .17                                                                        # 地炉坑：中心、半边长、坑底
    lay_floor(a, x0, x1, y0 - .02, y1, holes=[(px - h0, px + h0, py - h0, py + h0)], col="#FFF1DE")
    hF = [(-9, -6.73, .92, 2.62), (-6.57, -3.43, FL, 2.71), (-3.27, 1.93, FL, 2.71)]
    walls(a, "Juraku", x0, x1, y0, y1, holes=dict(F=hF, B=[(-7, -3, FL, 2.72), (-2.8, 1.8, 1.05, 2.72)]), e=dict(F=.12))
    finish(a, x0, x1, y0, y1, gaps=dict(F=[h[:2] for h in hF if h[2] == FL], B=[(-7, -3)]), e=dict(F=.12), rail_=0)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    for x in (-6.65, -3.35, -.70):
        a.beam((x, y0 + .1, CE - .13), (x, y1, CE - .13), .22, .26, cedar(a, 1.05), segs=3, b=.02)
    a.beam((x0, 5.35, CE - .16), (x1, 5.35, CE - .16), .20, .22, cedar(a), segs=3, b=.02)
    inner_window(a, "F", y0 + .12, -8.9, -6.75, .98, 2.60, 6, 4)
    studs(a, "R", x1 - .06, (3.75, 7.0))
    studs(a, "L", x0 + .06, (4.9, 7.55))
    a.b(-5.62, -4.38, 2.35, 8.85, FL + .002, FL + .008, "#33507A", "cloth", "b", 0, .1)                            # 从走廊铺到檐廊口的藏青长毯
    for x in (-5.52, -4.48):
        a.b(x - .022, x + .022, 2.35, 8.85, FL + .008, FL + .010, "#E3D7B8", "cloth", "bfklr", 0, 0)
    # 坑
    for (ox, oy), (ux, uy) in (((px - h0, py - h0), (0, 1)), ((px + h0, py + h0), (0, -1)), ((px + h0, py - h0), (-1, 0)), ((px - h0, py + h0), (1, 0))):
        pane(a, "BoardWall", (ox, oy, zb), (ux, uy, 0), Z_, 2 * h0, FL - zb, col="#C9A889")
    floor(a, "PlankOld", px - h0, px + h0, py - h0, py + h0, zb, col="#C9AE94")
    for k in range(4):                                                                                              # 坑沿一圈厚木
        with a.at((px, py, 0), k * pi / 2):
            a.beam((-h0 - .07, -h0 - .01, FL + .008), (h0 - .07, -h0 - .01, FL + .008), .16, .05, "#7E5A40", b=.012, segs=2)
            a.beam((-.98, -.80, FL + .28), (.62, -.80, FL + .28), .36, .055, "#A8703F", b=.014, segs=2)              # 炉边的宽台面
            a.b(-.64, .64, -.64, -.60, zb, FL + .26, "#6E4E3A", skip="kt", wear=.2)
            for x in (-.90, .90):
                a.B(x - .04, x + .04, -.92, -.84, zb, FL + .26, "#6E4E3A", b=.008)
    with p.at((px, py, FL + .18)):
        R.Irori(p)
    p.tube([(px, py, FL + 2.5), (px, py, CE - .04)], .030, "#8A6A44", "wood", 8)
    r = p.rng
    for k in range(4):                                                                                              # 炉灰里插着的烤鱼
        t = .5 + k * 1.45
        c, s = cos(t), sin(t)
        q = A3(px + .30 * c, py + .30 * s, FL + .25)
        p.tube([q, q + A3(-.10 * c, -.10 * s, .34)], .004, "#D9B482", "wood", 4)
        p.tube([q + A3(-.022 * c, -.022 * s, .10), q + A3(-.045 * c, -.045 * s, .16), q + A3(-.065 * c, -.065 * s, .23), q + A3(-.085 * c, -.085 * s, .30)], [.010, .026, .022, .008], "#C08E50", "paint", 6)
    col(px - .98, px + .98, py - .98, py + .98, 0, FL + .32)
    for k in range(4):                                                                                              # 坐垫围一圈，腿放进坑里
        for u in (-.72, .72):
            x, y = px + (u * cos(k * pi / 2) - (-1.95) * sin(k * pi / 2)), py + (u * sin(k * pi / 2) + (-1.95) * cos(k * pi / 2))
            zabu(p, x, y, FL + .004, k * pi / 2 + pi, ("cl_kasuri", "yk_nami", "cl_kara", "cl_flower")[(k + (u > 0)) % 4], .60)
    for (u, v, c) in ((-.80, -.2, "#7A8E8A"), (-.78, .45, "#B08A6A"), (.80, .25, "#A9B8A0"), (.2, .80, "#7A8E8A"), (-.35, -.80, "#B08A6A")):
        R.cup(p, px + u, py + v, FL + .308, .034, .058, c)
    tray_tea(p, px + .74, py - .62, FL + .308, .85, 1)
    R.dish(p, px - .80, py + .10, FL + .308, .10, "#6F8FA8")
    for k in range(4):
        p.orb(px - .80 + .035 * cos(k * 1.6), py + .10 + .035 * sin(k * 1.6), FL + .335, .022, .022, .018, "#E8B4B0" if k % 2 else "#F3EFE2", n=6, m=5)
    # 西边：藤椅对着湖，水屋箪笥，行灯
    rattan(p, -8.05, 3.55, FL, -.25)
    rattan(p, -7.15, 4.45, FL, .30)
    p.turn([(.16, 0), (.17, .02), (.035, .04), (.030, .44), (.24, .46), (.24, .485), (.001, .485)], -7.35, 3.30, FL, "#8A5C3C", "wood", 14, smooth=False)
    tray_tea(p, -7.35, 3.30, FL + .485, .7, 1, "#4F6A5E")
    col(-7.6, -7.1, 3.05, 3.55, 0, 1.1)
    with p.at((x0 + .07, 6.55, FL), pi / 2):
        R.MizuyaTansu(p)
    col(x0, x0 + .56, 5.85, 7.25, 0, 2.3)
    with p.at((x0 + .35, 5.45, FL), pi / 2):
        R.Andon(p)
        p.solid(-.15, .15, -.15, .15, .74)
    with p.at((x0 + .07, 8.2, 2.45), pi / 2):
        R.ArtFuji(p)
    with p.at((x0 + .3, 8.2, FL), pi / 2):
        R.BenchLong(p)
        p.solid(-.80, .80, -.17, .17, .62)
    # 东墙：低柜、插花、挂轴
    with p.at((x1 - .07, 5.35, FL), -pi / 2):
        p.B(-1.5, 1.5, -.38, 0, .06, .46, "#8A5C3C", b=.010)
        for k in range(4):
            R.drawer(p, -1.48 + k * .74, -.74 + k * .74, .08, .44, -.38, "#9A6A44")
        p.b(-1.4, 1.4, -.34, -.03, 0, .06, "#4A3226")
        p.sheet(lambda s, t: np.stack([-.34 + .68 * s, -.012 - .004 * np.sin(t * 5), .82 + 1.42 * t], 1), 1, 3, "cl_kasuri", (1, 3), fold=0, col="#C9D2C6")
        p.front("kakejiku", -.25, .25, 1.0, 2.10, -.022)
        for z in (.815, 2.245):
            p.tube([(-.40, -.018, z), (.40, -.018, z)], .016, "#5A3E2C", "wood", 7)
        R.books(p, -1.42, -.72, .46, .23, -.30, .20, "books1", .1)
    with p.at((x1 - .26, 6.55, 0), -pi / 2):
        ikebana(p, 0, 0, FL + .46, .72, "#8A3F38")
    col(x1 - .46, x1, 3.8, 6.9, 0, 1.0)
    lamp_box(p, px, 3.0, 2.44, .62, .28, .42, 6.0)
    lamp_round(p, -5.0, 6.8, 2.62, .24, .34, 5.5)
    # 可走：地板四条、长毯、坑沿一圈厚木、坑底
    e0, e1 = 1.55, 1.71
    walk("floor", rect(x0, px - h0, 1.94, y1, FL), rect(px + h0, x1, 1.94, y1, FL), rect(px - h0, px + h0, 1.94, py - h0, FL), rect(px - h0, px + h0, py + h0, y1, FL), rect(px - h0, px + h0, py - h0, py + h0, zb))
    walk("rug", rect(-5.62, -4.38, 2.35, 8.85, FL + .009))
    walk("irori", rect(px - e1, px - e0, py - e1, py + e1, FL + .033), rect(px + e0, px + e1, py - e1, py + e1, FL + .033), rect(px - e1, px + e1, py - e1, py - e0, FL + .033), rect(px - e1, px + e1, py + e0, py + e1, FL + .033))
    p.mark("guest", (px - 1.95, py + .72, FL + .066), pi / 2, pose="sit")
    p.mark("guest", (px + .72, py + 1.95, FL + .066), 0.0, pose="sit")
    p.mark("steam", (px, py, FL + .95))


def tea(a, p):
    """茶与浴衣角：衣桁上展开的浴衣、叠好的一摞摞、竹篮、毛巾、一台茶柜、牛奶冰柜。出南门就是渡廊。"""
    x0, x1, y0, y1 = -17.0, -9.0, 2.0, 9.0
    lay_floor(a, x0, x1, y0 - .02, y1, sk="Plank", col="#F2DCC0")
    hF = [(-15.96, -14.03, FL, 2.71), (-13.7, -11.75, 1.22, 2.44), (-11.41, -9.09, FL, 2.71)]
    hL = [(4.55, 6.35, 1.22, 2.44)]
    walls(a, "Plaster", x0, x1, y0, y1, 1.45, CE, holes=dict(F=[(u, v, max(q, 1.45), w) for u, v, q, w in hF], B=[(-14.5, -12, 1.45, 2.62)], L=[(4.55, 6.35, 1.45, 2.44)]), e=dict(F=.12, L=.14))
    walls(a, "BoardWall", x0, x1, y0, y1, FL, 1.45, holes=dict(F=[(u, v, q, 1.46) for u, v, q, w in hF], B=[(-14.5, -12, FL, 1.46)], L=[(4.55, 6.35, 1.22, 1.46)]), e=dict(F=.12, L=.14), col="#D9BE9C")
    finish(a, x0, x1, y0, y1, gaps=dict(F=[h[:2] for h in hF if h[2] == FL], B=[(-14.5, -12)]), e=dict(F=.12, L=.14), rail_=0)
    for s, c, u0, u1, g in (("F", y0 + .12, x0, x1, [h[:2] for h in hF]), ("B", y1 - .06, x0, x1, [(-14.5, -12)]), ("L", x0 + .14, y0, y1, [(4.55, 6.35)]), ("R", x1 - .06, y0, y1, [])):
        strip(a, s, c, u0, u1, 1.44, 1.50, .035, CEDAR2, g)
    inner_window(a, "F", y0 + .12, -13.7, -11.75, 1.22, 2.44)
    inner_window(a, "L", x0 + .14, 4.55, 6.35, 1.22, 2.44)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    for x in (-15.0, -13.0, -11.0):
        a.beam((x, y0 + .1, CE - .09), (x, y1, CE - .09), .14, .17, CEDAR, segs=2, b=.014)
    studs(a, "R", x1 - .06, (3.85, 6.35, 7.95))
    studs(a, "L", x0 + .14, (4.42, 6.48))
    studs(a, "B", y1 - .06, (-15.7, -10.65))
    ys = ("yk_ajisai", "yk_nami", "yk_kingyo", "yk_take")
    for x, c, o in ((-16.25, ys[0], "#6E5A8E"), (-15.02 - .10, ys[1], "#C9A04E"), (-11.32, ys[2], "#C23B32"), (-9.95, ys[3], "#3F5F4A")):
        yukata(p, x, y1 - .07, 2.42, c, 0, o, .92)
    # 浴衣下的两只矮架：叠好的浴衣一摞摞
    for sx0, sx1 in ((-16.85, -14.62), (-11.86, -9.12)):
        with p.at((0, y1 - .07, FL)):
            for z in (.06, .40):
                p.B(sx0, sx1, -.40, 0, z, z + .03, "#A8784C", b=.008)
            for x in (sx0 + .02, (sx0 + sx1) / 2, sx1 - .02):
                p.b(x - .018, x + .018, -.39, -.01, 0, .40, "#8A5C3C")
            n = int((sx1 - sx0) / .42)
            for i in range(n):
                x = sx0 + .26 + i * (sx1 - sx0 - .52) / max(n - 1, 1)
                for k in range(3 - (i % 2)):
                    folded(p, x, -.20, .09 + k * .060, (ys + ("cl_asa", "cl_stripe"))[(i * 2 + (k > 9)) % 6])
                if i % 2 == 0:
                    basket(p, x, -.20, .43, .36, .30, .18, yu=ys[i // 2 % 4])
        col(sx0, sx1, y1 - .50, y1, 0, 1.2)
    # 茶柜、毛巾桶、牛奶柜、长凳、指引牌
    with p.at((x0 + .47, 3.25, FL), pi / 2):
        R.TeaCounter(p)
    col(x0, x0 + .80, 2.42, 4.1, 0, 1.9)
    p.mark("yukata", (-15.4, 8.0, FL + .9), 0.0)
    with p.at((x1 - .07, 3.1, FL), -pi / 2):
        R.FridgeShow(p)
    col(x1 - .76, x1, 2.6, 3.6, 0, 2.5)
    with p.at((x1 - .30, 5.2, FL), -pi / 2):
        R.BenchLong(p)
        p.solid(-.80, .80, -.17, .17, .62)
    with p.at((x1 - .07, 5.2, 2.35), -pi / 2):
        R.ArtFuji(p)
    with p.at((x1 - .07, 7.1, 1.55), -pi / 2):
        p.front("guide", -.30, .30, 0, .77, -.03)
        R.frame(p, -.32, .32, -.02, .79, -.02, .04, .04, CEDAR)
    p.turn([(.20, 0), (.24, .40), (.22, .40), (.19, .05), (.001, .05)], x1 - .42, 7.2, FL, "#C2A066", "weave", 14)
    col(x1 - .64, x1 - .20, 6.98, 7.42, 0, FL + .62)
    for k in range(7):
        t = k * 2.4
        q = .13 * math.sqrt((k + .5) / 7)
        p.tube([(x1 - .42 + q * cos(t), 7.2 + q * sin(t), FL + .20), (x1 - .42 + q * 1.1 * cos(t), 7.2 + q * 1.1 * sin(t), FL + .50)], .052, ["#F6F3EA", "#A9C3CF", "#F6F3EA", "#E9C9BE"][k % 4], "cloth", 8)
    # 中间一张缘台：坐垫、茶盘
    with p.at((-13.0, 5.4, FL)):
        p.B(-1.05, 1.05, -.52, .52, .33, .39, "#B98656", b=.014)
        for sx in SIDES:
            for sy in SIDES:
                p.B(sx * .92 - .04, sx * .92 + .04, sy * .40 - .04, sy * .40 + .04, 0, .33, "#8A5C3C", b=.010)
        p.b(-.92, .92, -.03, .03, .24, .33, "#8A5C3C")
        zabu(p, -.62, 0, .39, 0, "yk_nami", .56, seat=False)
        zabu(p, .62, 0, .39, 0, "cl_flower", .56, seat=False)
        tray_tea(p, 0, .05, .39, .9, 2)
        p.seat(-.62, -.15, .46, 0)
        p.seat(.62, -.15, .46, 0)
    col(-14.05, -11.95, 4.88, 5.92, 0, 1.0)
    lamp_box(p, -13.0, 5.4, 2.40, .90, .30, .46, 6.5, d=.60)
    p.mark("guest", (-15.3, 6.9, FL), pi, pose="idle")
    walk("floor", rect(x0, x1, 1.94, y1, FL))


def pong(a, p):
    """乒乓球角：球台、计分牌、漫画架、按摩椅。"""
    x0, x1, y0, y1 = -17.0, -9.0, 11.0, 20.0
    lay_floor(a, x0, x1, y0 - .02, y1, sk="Plank", col="#E9CFAE")
    hB = [(-14.63, -12.77, 1.22, 2.44)]
    hL = [(11.25, 13.15, 1.22, 2.44), (15.85, 17.55, 1.22, 2.44)]
    B_ = dict(B=[(-14.5, -12.9, 1.22, 2.44), (-16.75, -15.05, 1.22, 2.44)], L=hL)
    walls(a, "Plaster", x0, x1, y0, y1, 1.35, CE, holes=dict(F=[(-14.2, -11.6, 1.35, 2.62)], B=[(u, v, 1.35, w) for u, v, _, w in B_["B"]], L=[(u, v, 1.35, w) for u, v, _, w in hL]), e=dict(B=.14, L=.14), col="#F4E9D2")
    walls(a, "BoardWall", x0, x1, y0, y1, FL, 1.35, holes=dict(F=[(-14.2, -11.6, FL, 1.36)], B=[(u, v, 1.22, 1.36) for u, v, _, w in B_["B"]], L=[(u, v, 1.22, 1.36) for u, v, _, w in hL]), e=dict(B=.14, L=.14), col="#C9A889")
    finish(a, x0, x1, y0, y1, gaps=dict(F=[(-14.2, -11.6)]), e=dict(B=.14, L=.14), rail_=0)
    for u, v, q, w in B_["B"]:
        inner_window(a, "B", y1 - .14, u, v, q, w)
    for u, v, q, w in hL:
        inner_window(a, "L", x0 + .14, u, v, q, w)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    for y in (13.2, 15.5, 17.8):
        a.beam((x0 + .1, y, CE - .10), (x1, y, CE - .10), .16, .19, CEDAR, segs=3, b=.014)
    studs(a, "R", x1 - .06, (14.6, 15.7, 18.4))
    studs(a, "L", x0 + .14, (13.3, 15.7, 17.7))
    studs(a, "B", y1 - .14, (-14.78, -12.6, -10.4))
    studs(a, "F", y0 + .06, (-10.6, -15.4))
    # 球台
    cx, cy = -13.1, 15.6
    with p.at((cx, cy, FL)):
        for s in SIDES:
            p.B(*sorted((s * .004, s * 1.37)), -.7625, .7625, .735, .762, "#3E6E5A", "paint", b=.004, wear=.3)
            for q0, q1, w0, w1 in ((*sorted((s * 1.35, s * 1.37)), -.7625, .7625), (*sorted((0, s * 1.37)), -.7625, -.742), (*sorted((0, s * 1.37)), .742, .7625), (*sorted((0, s * 1.37)), -.004, .004)):
                p.b(q0, q1, w0, w1, .7621, .7628, "#F4F1E6", "paint", "bfklr", 0, 0)
            for t in SIDES:
                p.b(s * 1.12 - .022, s * 1.12 + .022, t * .56 - .022, t * .56 + .022, 0, .735, "#4B5A54", "metal")
                p.b(s * .30 - .018, s * .30 + .018, t * .56 - .018, t * .56 + .018, 0, .735, "#4B5A54", "metal")
            p.b(*sorted((s * .3, s * 1.12)), -.012, .012, .30, .33, "#4B5A54", "metal")
            p.b(s * 1.12 - .015, s * 1.12 + .015, -.56, .56, .10, .13, "#4B5A54", "metal")
        p.b(-.004, .004, -.90, .90, .765, .91, "#E4E8E2", "cloth", "", 0, 0)
        p.b(-.006, .006, -.90, .90, .905, .925, "#FFFFFF", "cloth", "", 0, 0)
        for t in SIDES:
            p.b(-.012, .012, t * .90 - .012, t * .90 + .012, .70, .925, R.IRON, "metal")
        for x, y, c, t in ((-.95, -.35, "#B5352E", .4), (.90, .30, "#2F3A44", 2.6), (.75, -.42, "#B5352E", 1.2)):                 # 球拍
            q = [(x + .080 * cos(e), y + .086 * sin(e)) for e in np.linspace(0, TAU, 12, endpoint=False)]
            p.put(K.Piece([(u, v, .764) for u, v in q] + [(u, v, .778) for u, v in q], [tuple(range(12, 24))] + [(i, (i + 1) % 12, 12 + (i + 1) % 12, 12 + i) for i in range(12)]).box_uv(), "paint", c, 0)
            p.bar((x + .07 * cos(t), y + .07 * sin(t), .771), (x + .19 * cos(t), y + .19 * sin(t), .771), .028, .018, "#D9B482")
        p.orb(-.60, -.30, .782, .020, col="#F6A04A", n=7, m=5)
        p.orb(.55, .1, .782, .020, col="#FAF7EE", n=7, m=5)
    col(cx - 1.4, cx + 1.4, cy - .8, cy + .8, 0, FL + .80)
    with p.at((cx + 2.4, cy + 1.7, FL), -.5):                                                                                    # 翻页计分牌
        for s in SIDES:
            p.beam((s * .30, -.10, 0), (s * .26, 0, 1.02), .035, .035, "#8A5C3C")
            p.b(s * .14 - .11, s * .14 + .11, -.02, .02, .74, 1.00, "#2F3A44", "paint")
            p.b(s * .14 - .095, s * .14 + .095, -.026, -.02, .76, .98, "#F4F1E6", "paint", "k", 0)
            p.b(s * .14 - .012, s * .14 + .012, -.028, -.026, .80, .94, "#B5352E" if s < 0 else INK, "paint", "k", 0)
        p.beam((-.32, 0, 1.02), (.32, 0, 1.02), .035, .035, "#8A5C3C")
        p.solid(-.32, .32, -.12, .04, 1.05)
    for y in (12.4, 13.75):
        with p.at((x1 - .07, y, FL), -pi / 2):
            R.BookShelf(p)
    col(x1 - .46, x1, 11.75, 14.4, 0, 2.7)
    with p.at((x1 - .62, 16.4, FL), -pi / 2):
        massage(p)
    with p.at((x1 - .62, 17.6, FL), -pi / 2 + .1):
        massage(p, "#6E4A3A")
    col(x1 - 1.1, x1 - .1, 15.95, 18.1, 0, 1.7)
    with p.at((x0 + .16, 14.5, FL), pi / 2):
        R.BenchLong(p)
        p.solid(-.80, .80, -.17, .17, .62)
    with p.at((x0 + .20, 14.5, 2.35), pi / 2):
        R.ArtSet(p)
    with p.at((x0 + .55, y1 - .6, FL)):
        R.PlantBig(p)
        p.solid(-.21, .21, -.21, .21, 1.3)
    for dx in (-.9, .9):
        lamp_box(p, cx + dx, cy, 2.36, .50, .22, .55, 6.0, mark=dx < 0)
    p.mark("guest", (cx - 1.95, cy + .1, FL), pi / 2, pose="idle")
    p.mark("guest", (cx + 1.95, cy - .1, FL), -pi / 2, pose="idle")
    walk("floor", rect(x0, x1, y0, y1, FL))


def massage(a, c="#5A6A5E"):
    """老式按摩椅：厚软垫，靠背里两只滚轮，投币盒。"""
    a.puff(-.36, .36, -.42, .30, .22, .46, c, "paint", 2, .30)
    a.puff(-.34, .34, .16, .42, .40, 1.22, c, "paint", 2, .30, R=(-.16, 0, 0))
    a.puff(-.20, .20, .24, .42, 1.12, 1.34, c, "paint", 1, .34)
    for s in SIDES:
        a.puff(s * .42 - .09, s * .42 + .09, -.42, .30, .10, .62, K.srgb(c) * .86, "paint", 1, .28)
        a.tube([(s * .08, .13, .72), (s * .08, .165, .92)], .035, "#C9BFA8", "paint", 6)
        a.b(s * .34 - .03, s * .34 + .03, -.36, .30, 0, .12, R.IRON, "metal")
    a.B(.44, .56, -.20, 0, .62, .80, "#C9CBC6", "metal", b=.01)
    a.b(.47, .53, -.204, -.20, .70, .715, INK, "paint", "k", 0)
    a.seat(0, -.10, .46)


def zen(a, x, y, z, yaw, k):
    """一份会席膳：朱漆膳、锅、刺身、饭、汤、煮物、筷子、酒。客人坐在局部 −y 侧。"""
    with a.at((x, y, z), yaw):
        W, D, H = .46, .36, .17
        a.B(-W / 2, W / 2, -D / 2, D / 2, H - .018, H, "#8E2F2A", "paint", b=.006, wear=.5)
        for q0, q1, w0, w1 in ((-W / 2, W / 2, -D / 2, -D / 2 + .012), (-W / 2, W / 2, D / 2 - .012, D / 2), (-W / 2, -W / 2 + .012, -D / 2 + .012, D / 2 - .012), (W / 2 - .012, W / 2, -D / 2 + .012, D / 2 - .012)):
            a.b(q0, q1, w0, w1, H, H + .018, "#7A2622", "paint", "b", 0)
        for sx in SIDES:
            a.b(sx * .17 - .012, sx * .17 + .012, -.13, .13, 0, H - .018, "#7A2622", "paint", "bt", 0)

        def food(i, j, u, v, zz, q):
            t = np.arange(9) * TAU / 9
            a.put(K.Piece([(u + q * cos(e), v + q * sin(e), zz) for e in t], [tuple(range(9))], None, cuv("food", np.stack([(i + .5 + .36 * np.cos(t)) / 3, (j + .5 + .36 * np.sin(t)) / 3], 1))), "art", "#FFFFFF", 0, occ=.2)

        def bow(i, j, u, v, q, h, c, m=9):
            a.turn([(q * .55, 0), (q * .92, h * .55), (q, h), (q * .92, h * .96), (q * .86, h * .80)], u, v, H, c, "paint", m)
            food(i, j, u, v, H + h * .84, q * .88)
        bow(0, 1, -.145, -.095, .052, .052, "#2E2A2C")
        bow(1, 1, .145, -.095, .052, .050, "#7A2622")
        bow(2, 0, 0, -.040, .046, .040, "#6F8FA8")
        bow(0, 0, -.135, .055, .072, .018, "#E9ECE6", 10)
        bow(2, 1, .02, -.128, .036, .020, "#8FA58C", 7)
        bow((1, 1)[k % 2], (0, 2)[k % 2], 0, .088, .064, .016, "#D9C6A8", 10)
        a.turn([(.045, 0), (.052, .01), (.040, .045), (.060, .050), (.068, .082), (.060, .082), (.052, .066)], .148, .062, H, "#4B4643", "metal", 10)                  # 小火锅
        food(0, 2, .148, .062, H + .074, .055)
        a.orb(.148, .062, H + .024, .018, .018, .014, "#F2803C", "lamp", 5, 4)
        for s in (0, .010):
            a.b(-.10, .10, -.166 + s, -.162 + s, H + .006, H + .010, "#5E3A2C", skip="b")
        if k % 2:                                                                                          # 德利和猪口，放在膳旁边
            a.turn([(.028, 0), (.036, .05), (.030, .09), (.013, .12), (.018, .135), (.012, .135)], .33, .05, 0, "#E9E4D6", "paint", 8)
            a.turn([(.014, 0), (.022, .03), (.018, .028)], .33, -.06, 0, "#E9E4D6", "paint", 7)


def banquet(a, p):
    """宴会厅：十份会席膳面对面两排，金屏风、四幅梅竹襖绘。"""
    x0, x1, y0, y1 = 2.0, 12.5, 11.0, 20.0
    floor(a, "Tatami", x0, x1, y0 - .02, y1, uv0=(0, .5), step=1.25)
    hF = [(4.6, 8.2, FL, 2.62)]
    hB = [(2.09, 4.11, .98, 2.60), (4.29, 6.21, .98, 2.60), (6.39, 8.31, .98, 2.60), (8.49, 10.41, .98, 2.60), (10.59, 12.4, .98, 2.60)]
    walls(a, "Juraku", x0, x1, y0, y1, holes=dict(F=hF, B=hB), e=dict(B=.12))
    finish(a, x0, x1, y0, y1, gaps=dict(F=[h[:2] for h in hF]), e=dict(B=.12), base=.05)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    for u, v, q, w in hB:
        inner_window(a, "B", y1 - .12, u, v, q, w, 6, 4)
    for x in np.arange(x0 + 1.05, x1, 1.05):
        a.b(x - .018, x + .018, y0 + .06, y1 - .12, CE - .035, CE, "#9A7350", skip="tfk", wear=.3)
    studs(a, "B", y1 - .12, (4.2, 6.3, 8.4, 10.5))
    studs(a, "R", x1 - .06, (13.05, 17.95))
    studs(a, "F", y0 + .06, (3.3, 10.2))
    # 走廊口：四扇襖，中间两扇推开
    for i, (u, y) in enumerate(((5.05, 11.03), (5.18, 10.98), (7.62, 10.98), (7.75, 11.03))):
        for s, yy in ((1, y + .012), (-1, y - .012)):
            q = [(u - .45, yy, FL + .02), (u + .45, yy, FL + .02), (u + .45, yy, 2.60), (u - .45, yy, 2.60)]
            a.pic("fusuma_ume", q if s < 0 else [q[1], q[0], q[3], q[2]], (i / 4, 0, (i + 1) / 4, 1) if s < 0 else (i / 4, 0, (i + 1) / 4, 1), occ=.4)
        R.frame(a, u - .45, u + .45, FL + .015, 2.605, y, .036, .034, LACQ)
        for s in SIDES:
            a.turn([(.030, -.002), (.030, .004), (.020, .004)], u + (.34 if i < 2 else -.34), y + s * .014, FL + 1.0, R.BRASS, "metal", 8, rot=(s * -pi / 2, 0, 0))
    col(4.6, 5.65, 10.94, 11.10, 0, 2.7)
    col(7.15, 8.2, 10.94, 11.10, 0, 2.7)
    # 西墙四幅襖绘
    with a.at((x0 + .075, 15.5, FL), pi / 2):
        for i in range(4):
            u = -1.95 + i * .975
            a.front("fusuma_ume", u, u + .975, .02, 1.74, -.008 - .02 * (i % 2 == 0), (i / 4, 0, (i + 1) / 4, 1), occ=.4)
            R.frame(a, u, u + .975, .015, 1.75, -.016 - .02 * (i % 2 == 0), .036, .03, LACQ)
        a.B(-2.03, 2.03, -.07, 0, 1.76, 1.86, CEDAR2, b=.010)
    ranma(a, False, x0 + .08, 13.5, 17.5, 2.50, 2.98)
    # 东墙：矮台、金屏风、一对烛台
    a.B(x1 - 1.35, x1 - .06, 13.2, 17.8, FL, FL + .14, "#8A5C3C", b=.014)
    floor(a, "Tatami", x1 - 1.30, x1 - .06, 13.25, 17.75, FL + .145)
    with p.at((x1 - .22, 15.5, FL + .145), -pi / 2):
        byobu(p, 6, .70, 1.62, "byobu")
    for y in (13.55, 17.45):
        foot_lamp(p, x1 - 1.0, y, FL + .145, .26, .62)
    col(x1 - .75, x1, 13.2, 17.8, 0, 2.3)
    k = 0
    for i in range(5):
        x = 3.75 + i * 1.42
        for y, yaw, s in ((14.15, 0.0, 1), (16.85, pi, -1)):
            zen(p, x, y, FL, yaw, k)
            zabu(p, x, y - s * .62, FL + .002, yaw + pi, ("cl_flower", "yk_nami")[(k // 2) % 2], .56)
            col(x - .23, x + .23, y - .18, y + .18, 0, FL + .62)                                              # 比抬脚高，走过去是绕开，不会踩上去
            k += 1
    for s, y in ((-1, 12.35), (1, 18.6)):                                                                           # 屏风两边的挂轴
        with p.at((x1 - .07, y, 0), -pi / 2):
            p.sheet(lambda u, t: np.stack([-.36 + .72 * u, -.012 - .004 * np.sin(t * 5), .95 + 1.50 * t], 1), 1, 3, "cl_kara", (1, 3), fold=0, col="#C9D2C6")
            p.front("kakejiku" if s > 0 else "scroll", -.27, .27, 1.12, 2.28, -.022)
            for z in (.945, 2.455):
                p.tube([(-.42, -.018, z), (.42, -.018, z)], .016, "#5A3E2C", "wood", 7)
    for x in (5.0, 9.3):
        lamp_box(p, x, 15.5, 2.42, 1.0, .32, .45, 6.5, d=1.0)
    p.mark("guest", (3.75, 13.53, FL + .064), pi, pose="sit")
    p.mark("guest", (5.17, 13.53, FL + .064), pi, pose="sit")
    p.mark("guest", (6.59, 17.47, FL + .066), 0.0, pose="sit")
    p.mark("guest", (10.6, 15.5, FL), -pi / 2, pose="work", role="nakai")
    walk("floor", rect(x0, x1, y0, y1, FL), rect(x1 - 1.35, x1 - .06, 13.2, 17.8, FL + .145))


def guest(a, p):
    """客房「雪见」：十叠、床之间、被褥、矮桌茶具，广缘两把藤椅对着湖。"""
    x0, x1, y0, y1 = 2.0, 9.0, 2.0, 9.0
    # 踏込 + 广缘 木地板，十叠榻榻米
    lay_floor(a, x0, 4.0, 3.6, y1, sk="Plank", col="#E9CFAE")
    lay_floor(a, x0, x1, y0 - .02, 3.6, sk="Plank", col="#E9CFAE")
    floor(a, "Tatami", 4.0, x1, 3.6, 7.6, uv0=(0, 0), step=1.0)
    a.b(4.0, x1, 7.60, 7.80, FL - .04, FL + .006, "#A8784C", skip="bk", wear=.5)
    hF = [(3.19, 4.96, FL, 2.71), (5.14, 6.91, FL, 2.71), (7.45, 8.55, 1.42, 2.54)]
    wh = [(2.95, 3.85, FL, 2.62)]
    walls(a, "Juraku", x0, x1, y0, y1, holes=dict(F=[(3.19, 6.91, FL, 2.71)], B=wh), e=dict(F=.12))
    finish(a, x0, x1, y0, y1, gaps=dict(F=[(3.1, 7.0)], B=[(2.9, 3.9)]), e=dict(F=.12), base=.05)
    ceiling(a, "CeilWood", x0, x1, y0, y1)
    # 圆窗里侧
    t = np.arange(20) * TAU / 20
    a.put(K.Piece([(8.0 - .5 * cos(q), y0 + .135, 1.98 + .5 * sin(q)) for q in t], [tuple(range(20))], None, cuv("lit_a", np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1))), "lit", "#FFFFFF", 0, occ=.2)
    a.tube([(8.0 + .52 * cos(q), y0 + .14, 1.98 + .52 * sin(q)) for q in np.linspace(0, TAU, 25)], .036, CEDAR2, "wood", 6, False)
    for k in (-.24, 0, .24):
        h = math.sqrt(.25 - k * k)
        a.tube([(8.0 + k, y0 + .15, 1.98 - h), (8.0 + k, y0 + .15, 1.98 + h)], .010, BAMBOO, "wood", 5)
    # 广缘与十叠之间：柱、鸭居、栏间，障子推到两边
    way(a, True, 3.6, 4.0, x1 - .06, 2.50, .14, sill=True)
    ranma(a, True, 3.6, 4.0, x1 - .06, 2.64, 3.16)
    for u, y in ((4.52, 3.63), (4.60, 3.57), (8.42, 3.63), (8.34, 3.57)):
        with a.at((u, y, FL + .01)):
            shoji_door(a, .90, 1.94)
    # 踏込与十叠之间
    walls_line(a, 4.0, 3.6, 7.6, [(4.35, 6.25, FL, 2.50)])
    way(a, False, 4.0, 4.35, 6.25, 2.50, .14)
    # 北边：床之间、押入
    walls(a, "Juraku", 4.0, x1, 7.6, 8.4, sides="B", e=dict(B=.0), holes=dict(B=[(4.0, 4.2, FL, FL)]))
    with p.at((5.45, 8.34, FL)):
        R.Tokonoma(p)
    a.b(4.06, 4.55, 7.72, 8.38, FL, CE, "#D9C9A6", "plaster", "ktb", 0)
    a.b(6.36, 6.44, 7.70, 8.38, FL, CE, CEDAR2, skip="ktb")
    a.b(4.52, 6.40, 7.74, 7.78, 2.74, CE, "#E3D3B0", "plaster", "ktb", 0)
    for i in range(3):
        u = 6.44 + i * .83
        a.front("fusuma", u, u + .83, FL + .02, 2.50, 7.74 - .02 * (i % 2), (i / 3, 0, i / 3 + .333, 1), occ=.4)
        R.frame(a, u, u + .83, FL + .015, 2.505, 7.73 - .02 * (i % 2), .034, .03, LACQ)
    a.b(6.44, x1 - .06, 7.74, 7.78, 2.60, CE, "#E3D3B0", "plaster", "ktb", 0)
    a.B(4.06, x1 - .06, 7.66, 7.76, 2.50, 2.61, CEDAR2, b=.008)
    # 家什
    zx, zy = 5.75, 5.0
    with p.at((zx, zy, FL)):
        R.Zataku(p)
    for s in SIDES:
        zabu(p, zx + s * .86, zy, FL + .002, -s * pi / 2, "cl_kasuri", .56, back=True)
    col(zx - .56, zx + .56, zy - .42, zy + .42, 0, FL + .62)
    k0 = len(p.V)
    for x in (7.35, 8.45):
        with p.at((x, 5.9, FL + .004)):
            R.FutonLaid(p)
    drape("futon", p, k0, 6.76, 8.94, 4.86, 6.92, 20, 24)
    with p.at((7.9, 7.25, FL), 0):
        R.Andon(p)
        p.solid(-.15, .15, -.15, .15, .74)
    for x, yaw in ((5.3, .55), (6.75, -.55)):
        rattan(p, x, 2.85, FL, yaw)
    p.turn([(.18, 0), (.19, .02), (.035, .04), (.030, .50), (.30, .52), (.30, .55), (.001, .55)], 6.02, 2.72, FL, "#8A5C3C", "wood", 16, smooth=False)
    tray_tea(p, 6.02, 2.72, FL + .55, .85, 2, "#4F6A5E")
    col(5.72, 6.32, 2.45, 3.0, 0, 1.2)
    # 踏込：衣桁和一只行李箱
    with p.at((x0 + .07, 5.2, 0), pi / 2):
        yukata(p, 0, 0, 2.30, "yk_nami", 0, "#8E3A34", .92)
    with p.at((x0 + .30, 7.4, FL)):
        p.B(-.20, .20, -.32, .32, .04, .50, "#7A4A34", "paint", b=.03)
        for y in (-.18, .18):
            p.b(-.205, .205, y - .022, y + .022, .035, .505, "#C9A256", "paint", "b", 0)
        p.tube([(0, -.09, .50), (0, -.08, .55), (0, .08, .55), (0, .09, .50)], .012, "#4A3226", "paint", 5)
        p.solid(-.20, .20, -.32, .32, .62)
    lamp_box(p, 6.5, 5.5, 2.52, .66, .26, .42, 5.5)
    p.mark("guest", (6.75, 2.85, FL + .47), -.55, pose="sit")
    walk("floor", rect(x0, 4.0, 1.94, y1, FL), rect(4.0, x1, 1.94, 7.72, FL))
    col(4.0 - .07, 4.0 + .07, 3.6, 4.35, 0, CE)
    col(4.0 - .07, 4.0 + .07, 6.25, 7.7, 0, CE)
    col(4.0, x1, 7.7, 8.5, 0, CE)
    col(x1 - 1.05, x1, 3.52, 3.68, 0, CE)
    col(4.0, 5.05, 3.52, 3.68, 0, CE)


def shoji_door(a, w, h):
    """障子一扇：两面都看得见的棂条和纸。"""
    R.frame(a, -w / 2, w / 2, 0, h, 0, .042, .030, "#C9A06E")
    a.b(-w / 2 + .04, w / 2 - .04, -.006, .006, .042, .36, "#CFA873", skip="tblr", wear=0)
    lit(a, "lit_a", -w / 2 + .04, w / 2 - .04, .38, h - .04, 0)
    lit(a, "lit_a", -w / 2 + .04, w / 2 - .04, .38, h - .04, .002, back=True)
    R.grid(a, -w / 2 + .04, w / 2 - .04, .38, h - .04, 0, 4, 6, "#D2AC7C", .012, True)


def walls_line(a, x, y0, y1, holes, sk="Juraku", t=.055):
    """沿 y 的一道隔墙，两面。"""
    for s in SIDES:
        hs = [(h[0], h[1], h[2], h[3]) for h in holes]
        walls(a, sk, *((x, x + 1) if s > 0 else (x - 1, x)), y0, y1, holes={"L" if s > 0 else "R": hs}, e={"L": t, "R": t}, sides="L" if s > 0 else "R")


def bath(a, p, coll):
    """内汤：檜木大浴槽、木桶小凳、四个洗身位、朝湖的转角窗；北边是脱衣处。"""
    x0, x1, y0, y1 = 9.0, 17.0, 2.0, 9.0
    yd = 7.1
    floor(a, "Plank", x0, x1, yd, y1, col="#E9CFAE")
    r = a.rng
    tx0, tx1, ty0, ty1, tz, wz = 11.7, 16.72, 2.28, 5.55, FL + .42, FL + .345                                        # 浴槽外沿、口高、水面
    for i in range(8):                                                                                                # 十和田石的青灰地面
        for j in range(5):
            u0, v0 = x0 + i, y0 + j * (yd - y0) / 5
            u1, v1, c = u0 + 1, v0 + (yd - y0) / 5, K.srgb("#A9BDB2") * r.uniform(.92, 1.10)
            part = [(u0, u1, v0, v1)]
            if u1 > tx0 + .04 and v0 < ty1 - .04:                                                                     # 挨着浴槽的石板裁到槽边
                part = [(u0, tx0 + .04, v0, v1), (max(u0, tx0 + .04), u1, ty1 - .04, v1)]
            for q0, q1, w0, w1 in part:
                if q1 - q0 > .05 and w1 - w0 > .05:
                    a.B(q0 + .005, q1 - .005, w0 + .005, w1 - .005, FL - .05, FL + r.normal(0, .0012), c, "stone", b=.008, wear=.3)
    for q0, q1, w0, w1 in ((x0, tx0 + .05, y0, yd), (tx0 + .05, x1, ty1 - .05, yd)):                                  # 石缝里的灰泥
        a.put(T.quad((q0, w0, FL - .008), (q1, w0, FL - .008), (q1, w1, FL - .008), (q0, w1, FL - .008)).box_uv(r), "stone", "#7C8A84", 0, occ=.4)
    hF = [(10.585, 16.91, 1.37, 2.60)]
    hR = [(3.385, 6.915, 1.37, 2.60)]
    hB = [(9.7, 11.3, FL, 2.62)]
    walls(a, "BoardWall", x0, x1, y0, y1, 1.45, CE, holes=dict(F=[(u, v, 1.45, w) for u, v, _, w in hF], R=[(u, v, 1.45, w) for u, v, _, w in hR], B=[(9.7, 11.3, 1.45, 2.62)]), e=dict(F=.12, R=.12), col="#F0D2A6")
    walls(a, "Tile", x0, x1, y0, yd, FL, 1.45, holes=dict(F=[(u, v, 1.37, 1.46) for u, v, _, w in hF], R=[(u, v, 1.37, 1.46) for u, v, _, w in hR]), e=dict(F=.12, R=.12), sides="FLR", col="#B9CBC6")
    walls(a, "BoardWall", x0, x1, yd, y1, FL, 1.45, holes=dict(B=[(9.7, 11.3, FL, 1.46)]), e=dict(R=.12), sides="BLR", col="#D9BE9C")
    finish(a, x0, x1, y0, y1, gaps=dict(B=[(9.7, 11.3)]), e=dict(F=.12, R=.12), rail_=0, base=0, col=HINOKI2)
    ceiling(a, "BoardWall", x0, x1, y0, y1, col="#E9C799")
    for x in np.arange(x0 + 1, x1, 1.6):
        a.beam((x, y0 + .1, CE - .10), (x, y1, CE - .10), .15, .18, HINOKI2, segs=2, b=.014)
    for s, c, u0, u1, g in (("F", y0 + .12, x0, 10.58, ()), ("L", x0 + .06, y0, yd, ()), ("R", x1 - .12, y0, 3.38, ()), ("R", x1 - .12, 6.92, yd, ())):
        strip(a, s, c, u0, u1, 1.43, 1.49, .04, HINOKI2, g)
    # 窗里侧的木窗台和细框
    a.B(10.58, 16.92, y0 + .02, y0 + .20, 1.33, 1.375, HINOKI, b=.008)
    a.B(x1 - .20, x1 - .02, 3.38, 6.92, 1.33, 1.375, HINOKI, b=.008)
    # 脱衣处与浴室之间：腰壁 + 格子，留门
    a.B(11.4, x1 - .12, yd - .06, yd + .06, FL, FL + .95, HINOKI2, b=.012)
    a.B(11.35, x1 - .12, yd - .08, yd + .08, FL + .95, FL + 1.0, HINOKI, b=.010)
    koshi(a, True, yd, 11.45, x1 - .12, FL + 1.0, 2.62, .16, .036, .06, HINOKI2)
    a.B(x0 + .06, x1 - .12, yd - .06, yd + .06, 2.62, 2.74, HINOKI2, b=.012)
    for x in (11.4, x0 + .12):
        a.B(x - .06, x + .06, yd - .08, yd + .08, FL, CE, HINOKI2, b=.012)
    col(11.35, x1, yd - .08, yd + .08, 0, CE)
    # 浴槽：厚檜板，内外两层，口沿一圈平台
    for q0, q1, w0, w1 in ((tx0, tx1, ty0, ty0 + .16), (tx0, tx1, ty1 - .16, ty1), (tx0, tx0 + .16, ty0 + .16, ty1 - .16), (tx1 - .16, tx1, ty0 + .16, ty1 - .16)):
        a.B(q0, q1, w0, w1, tz - .06, tz, HINOKI, b=.014, j=.03, wear=.8)
    for q in ((tx0, x1 - .12, y0 + .12, ty0), (tx1, x1 - .12, ty0, ty1)):                                              # 槽沿和墙之间铺平
        a.B(*q, FL - .06, tz - .006, HINOKI2, b=.006, wear=.4)
    for k in range(3):
        z0, z1 = FL - .02 + k * .128, FL - .02 + (k + 1) * .128 - .006
        a.b(tx0 + .03, tx1 - .03, ty1 - .06, ty1 - .03, z0, z1, HINOKI2, skip="ftb", j=.06, wear=.3)
        a.b(tx0 + .03, tx0 + .06, ty0 + .03, ty1 - .03, z0, z1, HINOKI2, skip="rtb", j=.06, wear=.3)
    ib = FL - .32
    for (ox, oy), (ux, uy), L in (((tx0 + .15, ty0 + .15), (0, 1), ty1 - ty0 - .30), ((tx1 - .15, ty1 - .15), (0, -1), ty1 - ty0 - .30), ((tx1 - .15, ty0 + .15), (-1, 0), tx1 - tx0 - .30), ((tx0 + .15, ty1 - .15), (1, 0), tx1 - tx0 - .30)):
        pane(a, "BoardWall", (ox, oy, ib), (ux, uy, 0), Z_, L, tz - ib - .02, col="#E0BE8C")
    floor(a, "BoardWall", tx0 + .15, tx1 - .15, ty0 + .15, ty1 - .15, ib, col="#D9B684")
    a.b(tx0 + .15, tx1 - .15, ty1 - .62, ty1 - .15, ib, FL - .02, HINOKI2, skip="bklr", wear=.4)                       # 水下的坐台
    a.b(tx0 + .15, tx0 + .62, ty0 + .15, ty1 - .62, ib, FL - .02, HINOKI2, skip="blk", wear=.4)
    a.B(12.6, 13.6, ty1, ty1 + .34, FL, FL + .20, HINOKI, b=.012)                                                       # 踏凳
    # 汤口：石上架一只木槽，水从槽口落下
    a.put(K.stone(r, .62, .56, .66, 3, .34, .07).move(tx1 - .34, ty0 + .42, tz + .12), "stone", "#8E9A94", .02)
    a.put(K.stone(r, .46, .40, .40, 3, .34, .07).move(tx1 - .30, ty0 + .92, tz + .04), "stone", "#A3AAA0", .02)
    b0, b1 = A3(tx1 - .30, ty0 + .42, tz + .52), A3(tx1 - 1.02, ty0 + .66, tz + .42)
    d = unit(b1 - b0)
    s_ = unit(np.cross(Z_, d))
    for u, w, h in ((0, .15, .02), (.075, .02, .09), (-.075, .02, .09)):
        a.beam(b0 + s_ * u + Z_ * (h / 2), b1 + s_ * u + Z_ * (h / 2), w, h, HINOKI, b=.005)
    # 水：槽里一道、落下一幅；水面单独成物体
    w_ = Asm("WATER_uchiyu", 8110)
    n, m = 14, 9
    gx, gy = np.linspace(tx0 + .152, tx1 - .152, n + 1), np.linspace(ty0 + .152, ty1 - .152, m + 1)
    V = np.array([(x, y, wz) for y in gy for x in gx])
    w_.put(K.Piece(V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], None, np.array([(V[i][0], V[i][1]) for j in range(m) for i_ in range(n) for i in (j * (n + 1) + i_, j * (n + 1) + i_ + 1, (j + 1) * (n + 1) + i_ + 1, (j + 1) * (n + 1) + i_)])), "water", "#7FB9AE", 0, smooth=True)
    P = [b0 + Z_ * .055, b1 + Z_ * .055, b1 + d * .04 + Z_ * .035]                                                      # 槽里那一道归家什；落下来的一股由页面按 MARK_spout 画
    V = np.array([q + s_ * e * k for q, k in zip(P, (.062, .062, .060)) for e in (-1, 0, 1)]) + np.array([Z_ * (.012 if i % 3 == 1 else 0) for i in range(9)])
    F = [(i * 3 + e, i * 3 + e + 1, i * 3 + e + 4, i * 3 + e + 3) for i in range(2) for e in range(2)]
    F = F if np.cross(V[1] - V[0], V[4] - V[1])[2] > 0 else [f[::-1] for f in F]
    p.put(K.Piece(V, F).box_uv(), "water", "#A9D3CC", 0, smooth=True)
    e_ = b1 + d * .05 + Z_ * .03
    p.mark("spout", e_, math.atan2(d[0], -d[1]), name="uchiyu", to=round(wz, 3), pool="uchiyu")
    ob = w_.done(coll, (0, 0, 0))
    p.mark("steam", (13.6, 4.2, wz))
    p.mark("steam", (15.3, 3.4, wz))
    for x, y in ((12.6, ty1 - .40), (14.2, ty1 - .40), (tx0 + .40, 3.6)):
        p.mark("soak", (x, y, FL - .02), 0.0 if y > 4 else pi / 2, name="uchiyu_%d" % (1 + (x > 12.2) + (x > 13)), pool="uchiyu")
    # 洗身位：西墙四个
    with p.at((x0 + .07, 0, FL), pi / 2):                                                                                # 局部 x = 世界 y
        for i in range(4):
            u = 2.85 + i * 1.02
            p.B(u - .42, u + .42, -.16, 0, .42, .46, "#D8DCD2", "stone", b=.010)
            p.b(u - .20, u + .20, -.022, 0, .62, 1.18, "#CFE0E2", "metal", "k", 0, 0)
            R.frame(p, u - .22, u + .22, .60, 1.20, -.014, .030, .03, HINOKI2)
            p.tube([(u - .10, 0, .52), (u - .10, -.13, .52), (u - .10, -.14, .47)], .013, R.BRASS, "metal", 6)
            p.tube([(u + .12, -.012, .52), (u + .20, -.05, .80), (u + .26, -.04, 1.10), (u + .27, -.05, 1.34)], .010, "#C9CDC9", "metal", 5)
            p.turn([(.016, 0), (.040, .02), (.040, .035), (.001, .036)], u + .27, -.08, 1.33, "#C9CDC9", "metal", 9, rot=(pi * .72, 0, 0))
            for k, c in enumerate(("#E9E4D6", "#8FA58C", "#C9A27A")):
                R.bottle(p, u + .02 + k * .085, -.08, .46, .026, .17, c, "#4A3226", 6)
            stool_bath(p, u, -.56, 0, a.rng.normal(0, .3))
            if i % 2 == 0:
                bucket(p, u + .30, -.44, 0)
            p.seat(u, -.56, .235, pi)
            p.solid(u - .17, u + .17, -.70, -.42, .62)
        p.front("fuji_day", 2.55, 6.25, 1.36, 2.55, -.012)                                                             # 墙上的富士画
        R.frame(p, 2.50, 6.30, 1.31, 2.60, -.010, .06, .03, HINOKI2)
    col(x0, x0 + .26, 2.3, 6.6, 0, 1.1)
    # 木桶码成塔
    for lv, k in ((0, 4), (1, 3), (2, 2), (3, 1)):
        for i in range(k):
            bucket(p, 14.6 + (i - (k - 1) / 2) * .26, 6.72, FL + lv * .150 + .0, 1.02)
    col(14.05, 15.15, 6.5, 6.95, 0, FL + .6)
    for x, y, t in ((11.3, 5.5, .3), (12.0, 6.35, 1.2)):
        stool_bath(p, x, y, FL, t)
        col(x - .16, x + .16, y - .14, y + .14, 0, FL + .62)
    bucket(p, 12.3, ty1 - .06, tz, 1.0)
    bucket(p, 11.55, 6.1, FL, 1.0)
    p.puff(13.9, 14.12, ty1 - .13, ty1 - .01, tz, tz + .035, "#F6F3EA", n=1)
    # 盆栽、柚子浮在水上
    for k in range(9):
        p.orb(12.5 + r.uniform(0, 3.4), 2.9 + r.uniform(0, 2.1), wz + .012, .040, .040, .038, ["#F0C64E", "#EDB73A"][k % 2], n=7, m=5)
    # 脱衣处：格子架、竹篮、洗面台、体重秤、藤凳
    with p.at((14.1, y1 - .07, FL)):
        W = 3.6
        for i in range(7):
            u = -W / 2 + W * i / 6
            p.b(u - .014, u + .014, -.40, 0, 0, 1.62, HINOKI2)
        for k in range(5):
            p.b(-W / 2, W / 2, -.41, 0, .02 + k * .40, .045 + k * .40, HINOKI, wear=.5)
        for i in range(6):
            for k in range(4):
                if (i * 3 + k * 5) % 7 in (0, 2):
                    continue
                basket(p, -W / 2 + W * (i + .5) / 6, -.20, .05 + k * .40, .50, .32, .20, towel=(i + k) % 2 == 0, yu=("yk_ajisai", "yk_nami", "yk_kingyo", "yk_take", None)[(i + k * 2) % 5])
    col(12.25, 15.95, y1 - .50, y1, 0, 2.2)
    with p.at((x1 - .13, 8.0, FL), -pi / 2):
        p.B(-.75, .75, -.46, 0, .74, .79, HINOKI, b=.012)
        p.b(-.72, .72, -.42, -.02, 0, .10, HINOKI2)
        for s in SIDES:
            p.b(s * .72 - .02, s * .72 + .02, -.42, -.02, 0, .74, HINOKI2)
            p.turn([(.08, 0), (.17, .07), (.18, .10), (.165, .10), (.12, .03), (.001, .02)], s * .34, -.24, .79, "#7F9DB4", "paint", 14)
            p.tube([(s * .34, -.06, .79), (s * .34, -.06, .98), (s * .34, -.20, 1.0), (s * .34, -.21, .95)], .012, R.BRASS, "metal", 6)
        p.b(-.68, .68, -.025, 0, 1.10, 1.78, "#CFE0E2", "metal", "k", 0, 0)
        R.frame(p, -.70, .70, 1.08, 1.80, -.018, .036, .034, HINOKI2)
    col(x1 - .62, x1, 7.2, 8.8, 0, FL + .82)
    p.turn([(.15, 0), (.16, .02), (.13, .20), (.16, .40), (.15, .42), (.001, .43)], 11.9, 7.7, FL, "#C9A267", "weave", 14)
    p.seat(11.9, 7.7, FL + .43, 0)
    col(11.74, 12.06, 7.54, 7.86, 0, FL + .62)
    lamp_box(p, 13.4, 4.4, 2.46, .60, .30, .30, 6.0)
    lamp_box(p, 12.6, 8.0, 2.46, .44, .26, .34, 4.6, mark=False)
    p.mark("guest", (12.6, ty1 - .40, FL - .02), 0.0, pose="sit", bath=1)
    walk("floor", rect(x0, x1, yd, y1, FL), rect(x0, tx0, y0, yd, FL), rect(tx0, x1, ty1, yd, FL), rect(12.6, 13.6, ty1, ty1 + .34, FL + .20), rect(tx0, x1 - .12, y0 + .12, ty0 + .16, tz), rect(tx0, tx1, ty1 - .16, ty1, tz), rect(tx0, tx0 + .16, ty0, ty1, tz), rect(tx1 - .16, x1 - .12, ty0, ty1, tz),
         rect(tx0 + .16, tx1 - .16, ty0 + .16, ty1 - .62, ib), rect(tx0 + .16, tx1 - .16, ty1 - .62, ty1 - .16, FL - .02), rect(tx0 + .16, tx0 + .62, ty0 + .16, ty1 - .62, FL - .02))
    for q in ((tx0, x1 - .10, y0 + .10, ty0 + .16), (tx0, tx1, ty1 - .16, ty1), (tx0, tx0 + .16, ty0, ty1), (tx1 - .16, x1 - .10, ty0, ty1)):       # 槽沿：从水底跨不上去，从坐台上能跨
        col(*q, 0, tz)
    col(tx1 - .68, tx1, ty0, ty0 + 1.14, 0, tz + .50)                                                                  # 汤口的石头
    return ob


def partitions():
    """隔墙的碰撞（厚 .12，洞口留开）。"""
    def line(hz, c, u0, u1, gaps, z1=CE):
        u = u0
        for g in sorted(gaps) + [(u1, u1)]:
            if g[0] - u > .05:
                col(*((u, g[0], c - .06, c + .06) if hz else (c - .06, c + .06, u, g[0])), 0, z1)
            u = g[1]
    line(True, 9.0, -17, 17, [(-14.5, -12.0), (-7.0, -3.0), (2.95, 3.85), (9.7, 11.3)])
    line(True, 11.0, -17, 17, [(-14.2, -11.6), (-9.0, 2.0), (4.6, 8.2)])
    for x, y0, y1 in ((-9, 2, 9), (2, 2, 9), (9, 2, 9), (-9, 11, 20), (2, 11, 20), (12.5, 11, 20)):
        line(False, x, y0, y1, [])
    line(True, 16.9, -9, 2, [(-8.0, -2.0)])
    # 外墙
    line(True, 2.06, -17, 17, [(-15.96, -14.04), (-11.41, -9.1), (-6.57, -3.43), (-3.27, 1.93), (3.19, 6.91)])
    line(True, 19.94, -17, 17, [(-6.55, -3.45)])
    for x in (-16.94, 16.94):
        line(False, x, 2, 20, [])
        col(min(x, x * 1.0112), max(x, x * 1.0112), 1.9, 20.12, 0, .52)                                          # 石基比墙凸出一截
    for u, v in ((-17.13, -6.58), (-3.42, 17.13)):
        col(u, v, 19.94, 20.13, 0, .52)
    for x in (-15.96, -14.04, -11.41, -9.09, -6.65, -3.35, -.70, 2.0, 3.1, 5.05, 7.0):                                         # 南面开口之间的柱
        col(x - .09, x + .09, 1.94, 2.12, 0, CE)


def doors(coll):
    """玄关一对格子拉门（往两边滑）、客房一扇。原点在门扇下沿中点；slide 是拉开时沿 axis 走多少米。"""
    out = []
    for n, x, s in (("genkan_l", PX + .82, 1), ("genkan_r", PX - .82, -1)):
        a = Asm("DOOR_" + n, 8120 + s)
        with a.at((x, 20.115, .19), pi):
            w, h = 1.66, 2.50
            for q0, q1, z0, z1 in ((-w / 2, -w / 2 + .075, 0, h), (w / 2 - .075, w / 2, 0, h), (-w / 2 + .075, w / 2 - .075, h - .09, h), (-w / 2 + .075, w / 2 - .075, 0, .12), (-w / 2 + .075, w / 2 - .075, .62, .68)):
                a.B(q0, q1, -.022, .022, z0, z1, CEDAR2, b=.006)
            a.b(-w / 2 + .07, w / 2 - .07, -.010, .010, .12, .62, "#7A5840", skip="lrtb")
            lit(a, "lit_a", -w / 2 + .07, w / 2 - .07, .68, h - .09, .004, (1, .97, .9))
            lit(a, "lit_a", -w / 2 + .07, w / 2 - .07, .68, h - .09, .006, back=True)
            for i in range(1, 13):
                u = -w / 2 + .075 + (w - .15) * i / 13
                a.b(u - .011, u + .011, -.018, .018, .68, h - .09, CEDAR, skip="tb", wear=.3)
            for z in (1.25, 1.85):
                a.b(-w / 2 + .075, w / 2 - .075, -.012, .012, z - .014, z + .014, CEDAR, skip="lr")
            for sy in SIDES:
                a.B(s * (-w / 2 + .038) - .018, s * (-w / 2 + .038) + .018, sy * .024 - .004, sy * .024 + .004, .98, 1.16, "#3E3A38", "metal", b=.004)
        COLS.append((x - .83, x + .83, 20.05, 20.17, 0, 2.8, 0.0, None, "DOOR_" + n))
        out.append(a.done(coll, (x, 20.115, .19), slide=1.45 * s, open=1.45 * s, axis="x"))
        T.mark(coll, "door_" + n, (x, 20.115, .19), pi, slide=1.45 * s)
    a = Asm("DOOR_kyaku", 8130)
    x, y = 3.40, 9.085
    with a.at((x, y, FL + .005), pi):
        w, h = .96, 2.04
        R.frame(a, -w / 2, w / 2, 0, h, 0, .060, .034, CEDAR2)
        a.b(-w / 2 + .055, w / 2 - .055, -.008, .008, .06, .52, "#8A664A", skip="lrtb")
        a.beam((-w / 2 + .06, 0, .54), (w / 2 - .06, 0, .54), .045, .030, CEDAR2, b=.004, up=(0, -1, 0))
        lit(a, "lit_e", -w / 2 + .055, w / 2 - .055, .56, h - .05, .001)
        lit(a, "lit_a", -w / 2 + .055, w / 2 - .055, .56, h - .05, .003, back=True)
        R.grid(a, -w / 2 + .055, w / 2 - .055, .56, h - .05, 0, 5, 4, CEDAR2, .016, True)
        for sy in SIDES:
            a.B(-w / 2 + .012, -w / 2 + .048, sy * .020 - .004, sy * .020 + .004, .92, 1.08, "#3E3A38", "metal", b=.003)
    COLS.append((x - .48, x + .48, 9.03, 9.13, 0, 2.7, 0.0, None, "DOOR_kyaku"))
    out.append(a.done(coll, (x, y, FL + .005), slide=.92, open=.92, axis="x"))
    T.mark(coll, "door_kyaku", (x, y, FL), pi, slide=.92)
    return out


def norens(coll, names):
    out = []
    for n in names:
        cell_, o, yaw, w, h, k = NOREN[n]
        a = Asm("NOREN_" + n, 8140 + len(n))
        with a.at(o, yaw):
            noren_cloth(a, cell_, w, h, k)
        out.append(a.done(coll, o))
    return out


def hang_lantern(coll, n, o, r=.27, h=.62, reach=3.8, mark=True):
    """吊着的长灯笼：原点在挂点，页面让它绕挂点晃。"""
    a = Asm("LANTERN_" + n, 8150 + len(n))
    x, y, z = o
    a.tube([(x, y, z), (x, y, z - .16)], .007, "#3B3634", "cloth", 4)
    z1 = z - .16
    for zz, q in ((z1 - .05, r * .62), (z1 - h - .09, r * .62)):
        a.turn([(q, 0), (q * 1.05, .012), (q * 1.05, .040), (q * .9, .05), (.001, .05)], x, y, zz, LACQ, "paint", 14)
    m, k = 16, 9
    ph = np.linspace(0, 1, k + 1)
    rad = r * (.62 + .38 * np.sin(pi * np.clip(ph, 0, 1)) ** .55)
    V = np.array([(x + q * sin(t * TAU), y - q * cos(t * TAU), z1 - .05 - h * (1 - u)) for u, q in zip(ph, rad) for t in np.linspace(0, 1, m + 1)])
    F = [(j * (m + 1) + i, j * (m + 1) + i + 1, (j + 1) * (m + 1) + i + 1, (j + 1) * (m + 1) + i) for j in range(k) for i in range(m)]
    st = np.array([(i / m, j / k) for j in range(k + 1) for i in range(m + 1)])
    uv = cuv("lantern", np.array([st[i] for f in F for i in f]))
    a.put(K.Piece(V, F, None, uv), "lit", "#FFFFFF", 0, smooth=True, k=np.repeat([1.0 if j % 2 else .93 for j in range(k + 1)], m + 1), occ=.1)
    a.tube([(x, y, z1 - h - .09), (x, y, z1 - h - .19)], .004, "#B5432F", "cloth", 4)
    a.turn([(.022, -.13), (.018, -.04), (.007, 0)], x, y, z1 - h - .18, "#B5432F", "cloth", 7)
    ob = a.done(coll, o)
    if mark:
        MARKS.append(("lantern", A3(x, y, 1.45), 0.0, dict(reach=reach, name=n)))
    return ob


def build_in(coll):
    a, p = Asm("RYOKAN_in", 8103), Asm("RYOKAN_props", 8104)
    genkan(a, p)
    lobby(a, p)
    hall(a, p)
    lounge(a, p)
    tea(a, p)
    pong(a, p)
    banquet(a, p)
    guest(a, p)
    w = bath(a, p, coll)
    partitions()
    out = [a.done(coll), p.done(coll), w, *doors(coll), *norens(coll, ("genkan", "watari", "yu"))]
    out += [hang_lantern(coll, "porch_l", (PX + 2.05, 23.15, 2.74)), hang_lantern(coll, "porch_r", (PX - 2.05, 23.15, 2.74))]
    out += [hang_lantern(coll, "engawa_%d" % i, (x, 1.05, 2.96), .19, .40, 3.0) for i, x in enumerate((-10.3, .2, 10.9))]
    walk("engawa", rect(-16.0, 15.0, .60, 1.94, EN))
    walk("ceiling", rect(-17, 17, 2, 20, CE + .03))
    walk("porch", rect(PX - 3.25, PX + 3.25, 19.95, 23.55, .18))
    return out


# ============================================================================ 前庭
GX0, GX1, GY0, GY1 = -20.0, 20.0, .6, 38.0
PATHW = 1.25
ISLES = [(-13.2, 29.6, 4.1, 2.9, .34), (7.2, 31.2, 3.6, 2.5, .30), (14.6, 26.2, 2.3, 1.7, .22)]             # 苔岛：中心、半径、高


def ground(a):
    """白砂地面（耙纹沿 x），房子底下挖空，四周往下包 0.8 米；犬走、石板路、步石、绕着苔岛的一圈圈砂纹。"""
    r = a.rng
    xs = T.cuts(GX0, GX1, 2.0, (-17.4, 17.4, PX - PATHW, PX + PATHW))
    ys = T.cuts(GY0, GY1, 2.0, (1.9, 20.2, 21.2))
    n, V, F, k = len(xs), [], [], []
    for y in ys:
        for x in xs:
            V.append((x, y, 0.0))
            wall_ = max(0, 1 - max(abs(x) - 17, 0 if 2 < y < 20 else min(abs(y - 20), abs(y - 2))) / 1.6)
            q = 1 - .16 * wall_ - .10 * max(0, 1 - (abs(abs(x - PX) - PATHW)) / 1.0) * (y > 21) + .05 * sin(x * .8 + y * .3) * sin(y * .6)
            k.append(A3(q, q, q * (1 - .02 * wall_)) * r.normal(1, .012))
    for j in range(len(ys) - 1):
        for i in range(n - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if abs(cx) < 16.8 and 1.9 < cy < 20.0:
                continue
            F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
    V = np.array(V, float)
    uv = np.array([(V[i][0], V[i][1] + .05 * sin(V[i][0] * .5)) for f in F for i in f])
    a.put(K.Piece(V, F, None, uv), "sand", "#E6E1D5", 0, k=np.array(k), occ=.5)
    for p, q in (((GX0, GY0), (GX1, GY0)), ((GX1, GY0), (GX1, GY1)), ((GX1, GY1), (GX0, GY1)), ((GX0, GY1), (GX0, GY0))):       # 裙边
        m = 12
        P = [A3(*p, 0) + (A3(*q, 0) - A3(*p, 0)) * i / m for i in range(m + 1)]
        W = np.array(P + [v - A3(0, 0, .8) for v in P])
        a.put(K.Piece(W, [(m + 1 + i, m + 2 + i, i + 1, i) for i in range(m)]).box_uv(r), "stone", "#8E8574", 0, k=np.repeat([1.0, .6], m + 1), occ=.3)
    # 犬走：檐下一道碎石带，立着的小条石收边
    for x0, x1, y0, y1 in ((-17.0, PX - 3.4, 20.1, 21.15), (PX + 3.4, 17.0, 20.1, 21.15), (-18.1, -17.0, 2.0, 21.15), (17.0, 18.1, 2.0, 21.15)):
        a.put(T.quad((x0, y0, .012), (x1, y0, .012), (x1, y1, .012), (x0, y1, .012)).box_uv(r), "stone", "#8E8B82", 0, occ=.4)
        e = (x0, x1, y1 - .05, y1 + .06) if x1 - x0 > y1 - y0 else (x0 - .055, x0 + .055, y0, y1) if x0 < 0 else (x1 - .055, x1 + .055, y0, y1)
        walk("gravel", rect(x0, x1, y0, y1, .015), rect(*e, .070))
        L, hz = max(x1 - x0, y1 - y0), x1 - x0 > y1 - y0
        m = int(L / 1.3)
        for i in range(m):
            u = L * i / m
            c = K.srgb("#A8A398") * r.uniform(.88, 1.08)
            if hz:
                a.b(x0 + u + .01, x0 + u + L / m - .01, y1 - .05, y1 + .06, -.05, .07 + r.normal(0, .002), c, "stone", "b", wear=.6)
            else:
                xx = x0 if x0 < 0 else x1
                a.b(xx - .055, xx + .055, y0 + u + .01, y0 + u + L / m - .01, -.05, .07 + r.normal(0, .002), c, "stone", "b", wear=.6)
        for _ in range(int(L * 1.7)):
            x, y = r.uniform(x0 + .1, x1 - .1), r.uniform(y0 + .1, y1 - .1)
            s = r.uniform(.035, .075)
            p = K.lathe([(1, 0), (.72, .62)], 6, r, .12)
            a.put(K.Piece(p.V, p.F + [tuple(range(6, 12))]).size(s * 1.35, s, .012 + s * .12).turn(0, 0, r.uniform(0, 6)).move(x, y, .008).box_uv(r), "stone", ["#A6A298", "#8A877E", "#BDB8AC", "#9A9284"][int(r.integers(4))], .05)
    # 石板路：大小石板拼的延段，石缝里填着苔土
    a.put(T.quad((PX - PATHW, 23.62, .044), (PX + PATHW, 23.62, .044), (PX + PATHW, GY1, .044), (PX - PATHW, GY1, .044)).box_uv(r), "stone", "#7F8468", 0, occ=.5)
    walk("path", rect(PX - PATHW, PX + PATHW, 23.62, GY1, .052), *[rect(PX + s * (PATHW + .06) - .070, PX + s * (PATHW + .06) + .060, 23.6, GY1, .085) for s in SIDES])
    y = 23.62
    while y < GY1 - .05:
        d = min(r.uniform(.55, .95), GY1 - y)
        d = GY1 - y if GY1 - y - d < .35 else d
        cs = sorted([-PATHW + .02, PATHW - .02] + list({0: [r.uniform(-.35, .35)], 1: [r.uniform(-.65, -.2), r.uniform(.25, .7)], 2: [r.uniform(-.1, .5)]}[int(r.integers(3))]))
        for u, v in zip(cs[:-1], cs[1:]):
            a.B(PX + u + .016, PX + v - .016, y + .014, y + d - .014, -.06, .052 + r.normal(0, .0018), K.srgb(["#B9B5AA", "#C6C1B5", "#A9A69D", "#BDB4A4"][int(r.integers(4))]) * r.uniform(.94, 1.05), "stone", b=.022, wear=.7)
        y += d
    for s in SIDES:                                                                                         # 路边的竖条石和一溜苔
        y = 23.6
        while y < GY1 - .1:
            d = min(r.uniform(.8, 1.4), GY1 - y)
            a.b(PX + s * (PATHW + .06) - .055, PX + s * (PATHW + .06) + .055, y + .008, y + d - .008, -.05, .085 + r.normal(0, .002), K.srgb("#8F8C84") * r.uniform(.9, 1.1), "stone", "b", wear=.7)
            y += d
    # 步石：从石板路岔出去，到红伞下的长凳
    for i, (x, y) in enumerate(((-3.0, 30.2), (-2.2, 29.75), (-1.35, 29.55), (-.5, 29.2), (.35, 28.7), (1.1, 28.1), (1.95, 27.7), (2.8, 27.45))):
        p = K.stone(r, r.uniform(.56, .72), r.uniform(.46, .58), .16, 2, .34, .04, 1).turn(0, 0, r.uniform(-.6, .6)).move(x, y, .0)
        p.V[:, 2] = np.minimum(p.V[:, 2], .056 + .10 * np.clip(p.V[:, 2] - .056, 0, 1))                       # 顶面踩平了
        walk_top("tobiishi", p)
        a.put(p, "stone", ["#A9A69D", "#B9B5AA", "#9C9A92"][i % 3], .03)
    # 苔岛
    for cx, cy, rx, ry, h in ISLES:
        moss(a, cx, cy, rx, ry, h)


def isle_edge(t, cx):
    return 1 + .10 * np.sin(2 * t + cx) + .07 * np.sin(3 * t + cx * 2.1) + .03 * np.sin(7 * t)


def moss(a, cx, cy, rx, ry, h):
    r, m = a.rng, 26
    t = np.arange(m) * TAU / m
    e = isle_edge(t, cx)
    V, k = [], []
    rows = [(1.0, 0.0), (.96, .30), (.80, .62), (.52, .90), (.22, 1.0)]
    for q, z in rows:
        for i in range(m):
            zz = h * z * (1 + .16 * sin(i * 1.7 + q * 9)) if z else -.01
            V.append((cx + rx * q * e[i] * cos(t[i]), cy + ry * q * e[i] * sin(t[i]), zz))
            k.append((.66 + .40 * z) * r.normal(1, .06) * A3(1, 1, .96))
    F = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(4) for i in range(m)] + [tuple(range(4 * m, 5 * m))]
    F = [t_ for f in F[:-1] for t_ in ((f[0], f[1], f[2]), (f[0], f[2], f[3]))] + [(4 * m, 4 * m + i, 4 * m + i + 1) for i in range(1, m - 1)]    # 先切成三角，画的面和踩的面才一样
    p = K.Piece(np.array(V), F)
    walk_top("moss", p)
    a.put(p.box_uv(r), "stone", MOSS, 0, k=np.array(k), smooth=True, occ=.6)
    # 砂纹：贴着岛边一圈圈真的小棱
    n, rings = 38, 4
    t = np.linspace(0, TAU, n + 1)
    e = isle_edge(t, cx)
    V, k, uv = [], [], []
    for j in range(rings * 2 + 1):
        d = .05 + j * .055
        V += [(cx + (rx * e[i] + d) * cos(t[i]), cy + (ry * e[i] + d) * sin(t[i]), .004 + (.016 if j % 2 else .0)) for i in range(n + 1)]
        k += [1.10 if j % 2 else .80] * (n + 1)
        uv += [(t[i] * (rx + ry) / 2, .05 * j) for i in range(n + 1)]
    F = [(j * (n + 1) + i + 1, j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1) for j in range(rings * 2) for i in range(n)]
    V = np.array(V)
    f = F[0]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] < 0:
        F = [q[::-1] for q in F]
    e = rings * 2 * (n + 1)
    walk("ripple", *[np.array([V[i], V[i + 1], V[e + i + 1], V[e + i]]) * [1, 1, 0] + [0, 0, .012] for i in range(n)])
    a.put(K.Piece(V, F, None, np.array([uv[i] for f in F for i in f])), "sand", "#EAE6DB", 0, k=np.array(k), occ=.3)


def surf_z(x, y):
    """苔岛表面大致的高。"""
    for cx, cy, rx, ry, h in ISLES:
        q = math.hypot((x - cx) / rx, (y - cy) / ry)
        if q < .95:
            return h * float(np.interp(q, [0, .22, .52, .80, .96], [1, 1, .9, .62, .30]))
    return 0.0


def rock(a, x, y, sx, sy, sz, c="#9A9C98", snow=True, sink=.25, solid=True):
    """景石：上半截落雪，脚边发青。"""
    r = a.rng
    z = surf_z(x, y)
    p = K.stone(r, sx, sy, sz, 2, .34, .07, 3).turn(r.normal(0, .08), r.normal(0, .08), r.uniform(0, 3))
    k = np.clip(.72 + .5 * (p.V[:, 2] / sz + .5), .6, 1.12)[:, None] * np.where((p.V[:, 2:] / sz + .5) < .35, A3(.86, 1.0, .74), A3(1, 1, 1))
    p = p.move(x, y, z + sz * (.5 - sink))
    a.put(p, "stone", c, .03, k=k, occ=.6)
    if snow:
        snow_cap(SC, x, y, z + sz * (.80 - sink), sx * .43, sy * .43, .13 + sz * .06, 10)
    if solid and sz * (.95 - sink) < .50:                                                                    # 矮石头抬脚就上，踩着石面走
        walk_top("rock", p)
    elif solid:
        col(x - sx * .47, x + sx * .47, y - sy * .47, y + sy * .47, 0, z + sz * (.95 - sink))


def tufts(a, x, y, n, rad, tall=.10, cols=("#7F9C52", "#93AE5E", "#6C8A48")):
    """苔面上冒出来的一撮撮短草。"""
    r = a.rng
    for _ in range(n):
        t, q = r.uniform(0, TAU), rad * math.sqrt(r.random())
        u, v = x + q * cos(t), y + q * sin(t)
        z = surf_z(u, v)
        b = []
        F = []
        for i in range(4):
            e = r.uniform(0, TAU)
            L = tall * r.uniform(.6, 1.2)
            s = A3(-sin(e), cos(e), 0) * .012
            o = A3(u, v, z - .01)
            b += [o - s, o + s, o + A3(cos(e) * L * .6, sin(e) * L * .6, L)]
            F.append((i * 3, i * 3 + 1, i * 3 + 2))
        a.put(K.Piece(np.array(b), F), "plant", cols[int(r.integers(3))], .08, k=np.tile([.7, .7, 1.12], 4), sway=np.tile([0, 0, .012], 4), nrm=np.tile([0, 0, 1.0], (12, 1)))


def pad(a, x, y, z, rx, ry, h, yaw=0.0, nt=30, snow=True, snow_h=.13):
    """松盘：修剪成云片的一团，圆顶、暗底，边上和顶上插着一把把松针。"""
    r, m = a.rng, 12
    t = np.arange(m) * TAU / m
    e = 1 + .10 * np.sin(2 * t + x) + .08 * np.sin(3 * t + y * 3) + .07 * np.where(np.arange(m) % 2, 1, -1)
    ca, sa = cos(yaw), sin(yaw)
    V, k = [], []
    for q, zz, kk in ((.60, -.10, .34), (1.0, .10, .62), (.86, .52, .90), (.50, .88, 1.10), (.0, 1.0, 1.18)):
        for i in range(m):
            u, v = rx * q * e[i] * cos(t[i]), ry * q * e[i] * sin(t[i])
            up = (.16 if i % 2 else -.10) * (.3 < zz < .95)                                                # 一团一团的起伏，凹处暗、凸处亮
            V.append((x + u * ca - v * sa, y + u * sa + v * ca, z + h * (zz + up)))
            k.append(kk * (1 + 1.1 * up) * r.normal(1, .06) * A3(1.06 if zz > .5 else .92, 1, .86 if zz > .5 else 1.0))
    F = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(4) for i in range(m)] + [tuple(range(m - 1, -1, -1))]
    V = np.array(V)
    nn = unit((V - A3(x, y, z - h * .4)) / A3(rx, ry, h * 1.4))
    a.put(K.Piece(V, F), "plant", "#54804C", 0, k=np.array(k), smooth=True, nrm=nn, sway=.012, occ=.7)
    P, G, C, N = [], [], [], []
    for i in range(nt):                                                                                      # 松针：一把 5 根
        q = ((i + .5) / nt) ** .42                                                                           # 往边上多分一些
        th = i * 2.39996 + r.normal(0, .2)
        u, v = rx * q * cos(th) * .97, ry * q * sin(th) * .97
        zz = h * float(np.interp(q, [0, .5, .86, 1.0], [1.0, .88, .52, .12]))
        o = A3(x + u * ca - v * sa, y + u * sa + v * ca, z + zz)
        d0 = unit(A3((o[0] - x) / rx, (o[1] - y) / ry, 1.05 - q * 1.15))                                     # 顶上朝天，边上往外、微微垂
        c = K.to_lin(("#6C9C58", "#5B8B50", "#8FB968", "#4A7548")[int(r.integers(4))])
        for j in range(4):
            d = unit(d0 + r.normal(0, .55, 3)) * r.uniform(.15, .27)
            s = unit(np.cross(d, r.normal(0, 1, 3))) * .019
            b = len(P)
            P += [o - s, o + s, o + d]
            G.append((b, b + 1, b + 2))
            C += [c * .72, c * .72, c * 1.25]
            N += [unit(d0 + A3(0, 0, .6))] * 3
    a.put(K.Piece(np.array(P), G), "plant", "#FFFFFF", 0, k=np.array(C), nrm=np.array(N), sway=np.tile([.012, .012, .020], len(G)))
    if snow:
        snow_cap(SC, x, y, z + h * .62, rx * .90, ry * .90, h * .36 + snow_h, 11, yaw)


def pine(a, x, y, s, seed, pads, bend, tie=None):
    """造型松：扭着的主干、伸平的枝、一层层云片；雪吊（主柱、草绳）画进 tie 那一件，只在雪天出现。pads：[(dx, dy, dz, rx, ry, 主干参数)]。"""
    r = np.random.default_rng(seed)
    z0 = surf_z(x, y) - .06
    q = np.linspace(0, 1, 12)
    B = np.array(bend, float)
    P = np.stack([x + s * PG.spline(q, B[:, 0], B[:, 1]), y + s * PG.spline(q, B[:, 0], B[:, 2]), z0 + s * PG.spline(q, B[:, 0], B[:, 3])], 1)
    rad = s * (.150 * (1 - q) ** .8 + .035)
    rad[0] *= 1.55
    rad[1] *= 1.12
    a.put(K.tube(P, rad * (1 + r.normal(0, .05, 12)), 8, a.rng, .07), "wood", "#6E5442", .02, k=np.repeat(np.linspace(.72, 1.05, 12), 8), smooth=True, occ=.6)
    for k in range(5):                                                                                       # 露根
        t = k * 1.26 + r.normal(0, .2)
        a.tube([P[0] + A3(0, 0, .16 * s), P[0] + A3(cos(t) * .24, sin(t) * .24, .08) * s, P[0] + A3(cos(t) * .46, sin(t) * .46, -.02) * s], [.070 * s, .050 * s, .018 * s], "#5E4838", "wood", 6)
    for i, (dx, dy, dz, rx, ry, u) in enumerate(pads):
        c = A3(x + s * dx, y + s * dy, z0 + s * dz)
        A = np.array([np.interp(u, q, P[:, j]) for j in range(3)])
        m = (A + c) / 2 + A3(0, 0, .10 * s) + r.normal(0, .05, 3) * s
        a.tube([A, m, c + A3(0, 0, .02)], [.055 * s, .042 * s, .022 * s], "#6E5442", "wood", 6)
        a.tube([(m + c) / 2, c + A3(rx * .5 * cos(i), ry * .5 * sin(i), .03) * s], [.024 * s, .010 * s], "#6E5442", "wood", 5)
        pad(a, *c, rx * s, ry * s, .30 * s, r.uniform(0, 3), int(38 + 26 * rx))
    if tie:                                                                                                  # 雪吊：主柱、放射的草绳、顶上的结
        H = z0 + s * (max(p[2] for p in pads) + 1.35)
        cx, cy = np.mean([p[0] for p in pads]) * s + x, np.mean([p[1] for p in pads]) * s + y
        tie.tube([(cx, cy, z0), (cx, cy, H)], [.055, .038], BAMBOO, "wood", 7)
        for zz, q_ in ((H - .10, .070), (H - .02, .085), (H + .07, .060)):
            tie.turn([(q_ * .6, -.05), (q_, 0), (q_ * .6, .05)], cx, cy, zz, "#C9AE72", "straw", 8)
        for i, (dx, dy, dz, rx, ry, u) in enumerate(pads):                                                    # 每层云片朝外的边上拴四五根
            t0 = math.atan2(y + s * dy - cy, x + s * dx - cx)
            for k in range(5):
                t = t0 + (k - 2) * .62
                e = A3(x + s * (dx + rx * .98 * cos(t)), y + s * (dy + ry * .98 * sin(t)), z0 + s * dz + .06)
                m = (A3(cx, cy, H - .05) + e) / 2 - A3(0, 0, .05)
                tie.put(K.tube([(cx, cy, H - .05), m, e], .012, 3, caps=False), "straw", "#E0C78C", .05)
        snow_cap(SC, cx, cy, H + .10, .085, h=.12, n=7)
    col(x - .24 * s, x + .24 * s, y - .24 * s, y + .24 * s, 0, 2.2)


def kasuga(a, x, y, s=1.0, yaw=0.0, mark=False):
    """春日灯笼：六角，火袋里透着光。"""
    z = surf_z(x, y) - .02
    c, m = K.srgb("#B4B0A5") * a.rng.uniform(.92, 1.04), 6
    q = lambda pr, zz, cc=c, n=m, **k: a.put(K.lathe([(p * s, w * s) for p, w in pr], n, a.rng, .008).turn(0, 0, yaw).move(x, y, z + zz * s), "stone", cc, .02, **k)
    q([(.33, 0), (.34, .10), (.26, .16), (.20, .22)], 0)
    q([(.125, 0), (.115, .26), (.135, .30), (.135, .35), (.115, .39), (.122, .72)], .20, n=9, smooth=True)
    q([(.14, 0), (.27, .10), (.29, .13), (.29, .20), (.20, .20)], .90)
    q([(.165, 0), (.165, .30)], 1.10, "#FBF1D8") if False else a.put(K.lathe([(.150 * s, 0), (.150 * s, .29 * s)], 6).turn(0, 0, yaw).move(x, y, z + 1.10 * s), "lamp", "#FBF1D8", 0)
    for i in range(6):                                                                                       # 火袋的六根角柱和上下框
        t = yaw + i * TAU / 6
        a.bar((x + .172 * s * cos(t), y + .172 * s * sin(t), z + 1.09 * s), (x + .172 * s * cos(t), y + .172 * s * sin(t), z + 1.40 * s), .055 * s, .055 * s, c, "stone", up=(cos(t), sin(t), 0), caps=False)
        t2 = t + TAU / 6
        for w in (1.115, 1.375):
            a.bar((x + .160 * s * cos(t), y + .160 * s * sin(t), z + w * s), (x + .160 * s * cos(t2), y + .160 * s * sin(t2), z + w * s), .05 * s, .055 * s, c, "stone", caps=False)
    t = np.arange(12) * TAU / 12 + yaw                                                                        # 笠：六个角翘起来
    V = []
    for rr, zz, lift in ((.17, 1.40, 0), (.40, 1.40, .070), (.41, 1.45, .080), (.24, 1.57, .012), (.10, 1.70, 0)):
        V += [(x + rr * s * (1.0 if i % 2 == 0 else .89) * cos(q_), y + rr * s * (1.0 if i % 2 == 0 else .89) * sin(q_), z + s * (zz + (lift if i % 2 == 0 else 0))) for i, q_ in enumerate(t)]
    F = [(j * 12 + i, j * 12 + (i + 1) % 12, (j + 1) * 12 + (i + 1) % 12, (j + 1) * 12 + i) for j in range(4) for i in range(12)]
    a.put(K.Piece(np.array(V), F, np.repeat([0, .8, 0, 0], 12)).box_uv(a.rng), "stone", c, .02)
    q([(.075, 0), (.105, .04), (.06, .07), (.085, .12), (.070, .19), (.012, .27)], 1.68, n=8, smooth=True)
    snow_cap(SC, x, y, z + 1.455 * s, .40 * s, h=.24 * s, n=12, yaw=yaw)
    col(x - .24 * s, x + .24 * s, y - .24 * s, y + .24 * s, 0, z + 1.6 * s)
    if mark:
        a.mark("lantern", (x, y, z + 1.25 * s), reach=4.2)


def yukimi(a, x, y, s=1.0, mark=True):
    """雪见灯笼：三条弯脚，一顶大笠，专等着落雪。"""
    z, c = surf_z(x, y), "#A9A79E"
    for k in range(3):
        t = k * TAU / 3 + .5
        a.tube([(x + .13 * s * cos(t), y + .13 * s * sin(t), z + .44 * s), (x + .32 * s * cos(t), y + .32 * s * sin(t), z + .30 * s), (x + .30 * s * cos(t), y + .30 * s * sin(t), z - .03)], [.070 * s, .062 * s, .075 * s], c, "stone", 7)
    q = lambda pr, zz, n=8, **k: a.put(K.lathe([(p * s, w * s) for p, w in pr], n, a.rng, .008).move(x, y, z + zz * s), "stone", c, .02, **k)
    q([(.16, 0), (.27, .05), (.27, .11), (.18, .11)], .42)
    a.put(K.lathe([(.165 * s, 0), (.165 * s, .24 * s)], 8).move(x, y, z + .53 * s), "lamp", "#FBF1D8", 0)
    for i in range(8):
        t = i * TAU / 8
        a.bar((x + .180 * s * cos(t), y + .180 * s * sin(t), z + .52 * s), (x + .180 * s * cos(t), y + .180 * s * sin(t), z + .78 * s), .045 * s, .045 * s, c, "stone", up=(cos(t), sin(t), 0), caps=False)
    q([(.20, 0), (.54, .02), (.56, .07), (.40, .17), (.16, .27), (.08, .29)], .77, 12)
    q([(.06, 0), (.085, .05), (.07, .12), (.01, .18)], 1.05, 8, smooth=True)
    snow_cap(SC, x, y, z + .86 * s, .55 * s, h=.30 * s, n=12)
    col(x - .4 * s, x + .4 * s, y - .4 * s, y + .4 * s, 0, z + 1.1 * s)
    if mark:
        a.mark("lantern", (x, y, z + .65 * s), reach=4.6)


def kenninji(a, x0, x1, y, h=1.66):
    """建仁寺垣：劈开的竹片竖着密排，几道横竹压住，黑棕绳打结。"""
    r = a.rng
    n = int((x1 - x0) / .118)
    for i in range(n):
        x, hh = x0 + (i + .5) * (x1 - x0) / n, h + r.normal(0, .012)
        w = .061
        V = [(x - w, y + .012, .02), (x, y - .032, .02), (x + w, y + .012, .02)]
        V = np.array(V + [(u, v, hh) for u, v, _ in V])
        c = K.to_lin(["#C2AC6C", "#B59E60", "#CDB97C", "#A8985E", "#B7A66E"][int(r.integers(5))]) / K.to_lin("#C2AC6C")
        a.put(K.Piece(V, [(j, (j + 1) % 3, 3 + (j + 1) % 3, 3 + j) for j in range(3)], None, np.array([(q, .03 * j + i * .1) for j in range(3) for q in (.0, .0, hh, hh)])), "wood", "#C2AC6C", .04, k=np.array([[.62] * 3] * 3 + [[1.0] * 3] * 3) * c, smooth=True, occ=.5)
    m = max(1, int((x1 - x0) / 1.8))
    for i in range(m + 1):
        x = x0 + (x1 - x0) * i / m
        a.B(x - .055, x + .055, y - .055, y + .055, -.05, h + .06, "#5E4838", b=.012)
        snow_cap(SC, x, y, h + .06, .075, h=.08, n=6)
    for z in (.26, .74, 1.22, h - .08):
        for s in SIDES:
            a.tube([(x0 - .03, y + s * .046, z), ((x0 + x1) / 2, y + s * .048, z + .008), (x1 + .03, y + s * .046, z)], .026, "#A8955A", "wood", 5)
        for i in range(int((x1 - x0) / 1.3)):
            x = x0 + .45 + i * 1.3 + (.4 if z > .5 else 0)
            a.b(x - .014, x + .014, y - .080, y + .080, z - .034, z + .034, "#2E2824", "cloth", "tb", 0)
    a.tube([(x0 - .04, y, h + .015), (x1 + .04, y, h + .015)], .050, "#B8A364", "wood", 6)
    snow_bar(SC, (x0, y, h + .045), (x1, y, h + .045), .10, .12, .03)
    col(x0, x1, y - .08, y + .08, 0, h)


def yotsume(a, x, y0, y1, h=1.05):
    """四目垣：疏疏的低竹篱，透得过去。"""
    n = int((y1 - y0) / 1.75)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        a.tube([(x, y, 0), (x, y, h + .10)], .045, "#6E5442", "wood", 6)
        snow_cap(SC, x, y, h + .10, .055, h=.07, n=6)
    for z in (.28, .62, .94):
        a.tube([(x, y0, z), (x, (y0 + y1) / 2, z + .01), (x, y1, z)], .021, "#B8A364", "wood", 5, False)
    for i in range(n * 4):
        if i % 4:
            y = y0 + (y1 - y0) * i / (n * 4)
            a.tube([(x + .03 * (-1) ** i, y, 0), (x + .03 * (-1) ** i, y, h)], .018, ["#C2AC6C", "#B09A5C"][i % 2], "wood", 4, False)
            a.b(x - .035, x + .035, y - .012, y + .012, .60, .65, "#2E2824", "cloth", "bt", 0)
    snow_bar(SC, (x, y0, .955), (x, y1, .955), .045, .055, .012, segs=n)
    col(x - .06, x + .06, y0, y1, 0, h)


def bench_red(a, x, y):
    """野点：红伞、铺了红毡的长凳、一只手炉。"""
    for sx in SIDES:
        a.B(x + sx * .72 - .05, x + sx * .72 + .05, y - .34, y + .34, 0, .38, "#8A5C3C", b=.012)
    a.B(x - .98, x + .98, y - .42, y + .42, .38, .44, "#A8784C", b=.014)
    a.sheet(lambda s, t: np.stack([x - .94 + 1.88 * s, y - .455 + .91 * t, .446 - .20 * np.clip((np.abs(t - .5) - .46) / .04, 0, 1) + .003 * np.sin(s * 17)], 1), 8, 14, None, 1, (1.88, .9), "cloth", "#B8352E", fold=.4)
    zabu(a, x - .5, y, .45, 0, "yk_nami", .46, seat=False)
    tray_tea(a, x + .42, y, .45, .8, 2, "#4F6A5E")
    a.seat(x - .5, y, .52, pi)
    a.seat(x + .02, y, .46, pi)
    col(x - .98, x + .98, y - .42, y + .42, 0, .46)
    # 伞：竹柄、十六骨、红纸，一圈白边
    ux, uy, H, Rr = x + 1.18, y + .55, 2.72, 1.42
    a.put(PG.loft([[(ux + sx * q, uy + sy * q, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.22, 0), (.22, .10), (.10, .22))]), "stone", "#A9A69D", 0)
    tip = A3(ux - .12, uy - .10, H)
    a.tube([(ux, uy, .1), (ux - .06, uy - .05, 1.5), tip + A3(0, 0, .10)], [.028, .026, .022], "#6E4A36", "wood", 7)
    m = 16
    t = np.arange(m) * TAU / m
    V, k = [tip], [1.0]
    for q, dz, kk in ((.52, -.20, 1.0), (.80, -.40, 1.06), (.90, -.485, 1.0), (1.0, -.60, .92)):
        for i in range(m):
            V.append(tip + A3(Rr * q * cos(t[i]), Rr * q * sin(t[i]), dz * (1.0 if i % 2 == 0 else .97)))
            k.append(kk * (1.0 if i % 2 == 0 else .88))
    V, k = np.array(V), np.array(k)
    ring_ = lambda j: [1 + j * m + i for i in range(m)]
    for cc, F in (("#B8352E", [(0, 1 + i, 1 + (i + 1) % m) for i in range(m)] + [(ring_(0)[i], ring_(1)[i], ring_(1)[(i + 1) % m], ring_(0)[(i + 1) % m]) for i in range(m)] + [(ring_(2)[i], ring_(3)[i], ring_(3)[(i + 1) % m], ring_(2)[(i + 1) % m]) for i in range(m)]),
                  ("#F3E9D2", [(ring_(1)[i], ring_(2)[i], ring_(2)[(i + 1) % m], ring_(1)[(i + 1) % m]) for i in range(m)])):
        a.put(K.Piece(V, F).box_uv(), "cloth", cc, 0, k=k)
    for i in range(0, m, 2):
        a.tube([tip + A3(0, 0, -.42), tip + A3(Rr * .60 * cos(t[i]), Rr * .60 * sin(t[i]), -.27)], .008, "#8A6242", "wood", 3)
    a.turn([(.05, -.02), (.06, .03), (.02, .10), (.001, .11)], *tip, "#3A302A", "paint", 8)
    P = [(1.02, -.60), (1.03, -.50), (.80, -.30), (.45, -.08), (.05, .10)]
    p = K.lathe([(Rr * q, z) for q, z in P], 16).move(*tip)
    snow_put(SC, p)
    col(ux - .15, ux + .15, uy - .15, uy + .15, 0, 2.2)


def tsukubai(a, x, y):
    """蹲踞：凿出来的水钵、竹筧、柄杓，旁边一组添水。"""
    r, z = a.rng, surf_z(x, y)
    a.put(K.lathe([(.30, 0), (.40, .14), (.42, .34), (.36, .46), (.25, .47), (.22, .38), (.12, .36)], 11, r, .05).move(x, y, z), "stone", "#8F938C", .02, smooth=False)
    a.put(T.disc((x, y, z + .44), .235, 11, "z"), "water", "#7FA9A6", 0)
    a.tube([(x + .62, y + .30, z), (x + .62, y + .30, z + .98)], .045, "#9DAA62", "wood", 7)
    a.tube([(x + .66, y + .32, z + .86), (x + .10, y + .05, z + .66)], .034, "#B2B26C", "wood", 7)
    a.tube([(x + .10, y + .05, z + .65), (x + .075, y + .04, z + .58), (x + .07, y + .037, z + .44)], [.012, .010, .014], "#DDEEEC", "water", 5)
    for q in (-.10, .10):
        a.tube([(x - .30, y + q, z + .485), (x + .34, y + q, z + .485)], .012, "#A8955A", "wood", 4)
    a.tube([(x + .30, y - .10, z + .51), (x - .10, y - .02, z + .515)], .009, "#C9A878", "wood", 4)
    a.turn([(.036, 0), (.040, .06), (.034, .06), (.030, .01)], x - .13, y - .01, z + .49, "#C9A878", "wood", 8)
    for dx, dy, s in ((-.62, -.10, .42), (-.30, -.58, .50), (.42, -.50, .44), (-.36, .52, .34)):
        rock(a, x + dx, y + dy, s, s * .8, s * .7, "#A3A59E")
    # 添水
    ax, ay = x - 1.15, y + .55
    zz = surf_z(ax, ay)
    for s in SIDES:
        a.tube([(ax, ay + s * .14, zz), (ax, ay + s * .14, zz + .52)], .026, "#9DAA62", "wood", 6)
    a.tube([(ax - .02, ay - .16, zz + .44), (ax - .02, ay + .16, zz + .44)], .012, "#6E5442", "wood", 5)
    a.tube([(ax + .44, ay, zz + .56), (ax - .42, ay, zz + .26)], [.040, .042], "#B8A964", "wood", 8)
    rock(a, ax - .46, ay, .30, .26, .24, "#9A9C98", solid=False)
    col(x - .42, x + .42, y - .42, y + .42, 0, z + .8)


def bamboo(a, x, y, n, H=5.4, rad=.9):
    """一小丛孟宗竹：带节的竿，梢上一层层叶，跟着风晃。"""
    r = a.rng
    for i in range(n):
        t, q = i * 2.4, rad * math.sqrt((i + .5) / n)
        x0, y0, h = x + q * cos(t), y + q * sin(t), H * r.uniform(.80, 1.08)
        lx, ly = r.normal(0, .35) + .3 * cos(t), r.normal(0, .35) + .3 * sin(t)
        m = 9
        z = np.linspace(0, h, m + 1)
        f = lambda zz: (zz / h) ** 2.2
        P = np.stack([x0 + lx * f(z), y0 + ly * f(z), z], 1)
        a.put(K.tube(P, np.linspace(.044, .014, m + 1), 6, caps=False), "wood", ["#8FA45C", "#A3AE66", "#7E9656"][i % 3], .04, smooth=True, k=np.repeat(np.where(np.arange(m + 1) % 2, 1.0, .82), 6), sway=np.repeat(.10 * f(z), 6))
        for j in range(16):
            zz = h * r.uniform(.42, 1.0)
            o = A3(x0 + lx * f(zz), y0 + ly * f(zz), zz)
            th = r.uniform(0, TAU)
            tip = o + A3(cos(th), sin(th), -.10) * r.uniform(.30, .62)
            V, F = [], []
            for b in range(5):
                c = o + (tip - o) * (.35 + .16 * b) + r.normal(0, .03, 3)
                d = unit(A3(cos(th + r.normal(0, .7)), sin(th + r.normal(0, .7)), -.55)) * r.uniform(.16, .26)
                s = unit(np.cross(d, Z_)) * .022
                k = len(V)
                V += [c, c + d * .45 - s, c + d, c + d * .45 + s]
                F.append((k, k + 1, k + 2, k + 3))
            a.put(K.Piece(np.array(V), F), "plant", ["#7FA255", "#93B35F", "#6B8F4C"][j % 3], .06, sway=.10 * float(f(zz)) + np.tile([.0, .02, .04, .02], 5), nrm=np.tile(unit(A3(cos(th) * .3, sin(th) * .3, 1)), (20, 1)))
    col(x - .6, x + .6, y - .6, y + .6, 0, 3)


def gate(a, coll):
    """数寄屋门：切妻瓦顶、棂门敞着、两翼袖壁；门额挂木匾，暖帘和一对灯笼单独成物体。"""
    global SR
    y, x0, x1 = 38.0, PX - 1.42, PX + 1.42
    keep, SR = SR, SC                                                                                         # 门顶的雪归前庭
    try:
        s = Roof(a, PX - 2.75, PX + 2.75, y - 1.42, y + 1.42, 2.86, .56, 0, "x", lift=.10, sag=.05, ov=.95, pitch=.38, reach=1.4)
        s.build()
        s.snow(step=.9)
    finally:
        SR = keep
    for x in (x0, x1):
        a.put(PG.loft([[(x + sx * q, y + sy * q, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.22, -.05), (.22, .10), (.16, .17))]), "stone", "#C2BDB2", 0)
        a.B(x - .11, x + .11, y - .11, y + .11, .17, 3.20, "#6E4E3A", b=.022)
        a.b(x - .122, x + .122, y - .122, y + .122, .17, .30, "#7E8F78", "metal", "bt", 0, .4)
        a.B(x - .075, x + .075, y - 1.02, y - .87, .0, 2.86, "#6E4E3A", b=.016)
        for z in (.70, 1.90):
            a.beam((x, y - .95, z), (x, y, z), .07, .12, CEDAR, b=.010)
        a.beam((x, y - 1.25, 2.86), (x, y + 1.25, 2.86), .13, .16, CEDAR, b=.014)
        col(x - .21, x + .21, y - .21, y + .21, 0, 3)
        col(x - .09, x + .09, y - 1.04, y - .85, 0, 3)
    a.beam((PX - 2.35, y, 2.56), (PX + 2.35, y, 2.56), .20, .26, "#6E4E3A", segs=3, b=.022)
    a.beam((PX - 2.5, y - .95, 2.88), (PX + 2.5, y - .95, 2.88), .12, .14, CEDAR, segs=2)
    a.beam((PX - 2.5, y + .95, 2.88), (PX + 2.5, y + .95, 2.88), .12, .14, CEDAR, segs=2)
    for s_ in SIDES:                                                                                           # 梁头的白
        a.b(PX + s_ * 2.352, PX + s_ * 2.358, y - .085, y + .085, 2.45, 2.67, "#EFE6D2", "plaster", "lr" if False else "", 0)
    boards_ = [(PX - 1.30 + i * .26, PX - 1.30 + (i + 1) * .26) for i in range(10)]
    for u, v in boards_:
        a.b(u + .004, v - .004, y - .03, y + .03, 2.70, 3.42, CEDAR2, skip="tb", j=.08, wear=.2)
    with a.at((PX, y + .155, 2.41), pi, K.rot(0, 0, pi) @ K.rot(.10, 0, 0) @ np.diag([.76, .76, .76])):        # 挂低一点，走近时不被檐口挡住
        a.B(-.92, .92, 0, .05, -.02, .57, "#4A3226", b=.012)
        a.front("kanban", -.86, .86, .012, .54, -.010)
        for q0, q1, w0, w1 in ((-.92, .92, .53, .57), (-.92, .92, -.02, .02), (-.92, -.875, .02, .53), (.875, .92, .02, .53)):
            a.B(q0, q1, -.035, .01, w0, w1, "#3E2A20", b=.010)
    # 两扇棂门，向里敞开
    for s_ in SIDES:
        with a.at((PX + s_ * 1.28, y - .12, .12), -s_ * (pi / 2 - .16) if s_ > 0 else (pi / 2 - .16)):
            u0, u1 = (-1.18, 0) if s_ > 0 else (0, 1.18)
            for q0, q1, w0, w1 in ((u0, u0 + .08, 0, 2.18), (u1 - .08, u1, 0, 2.18), (u0 + .08, u1 - .08, 2.09, 2.18), (u0 + .08, u1 - .08, 0, .12), (u0 + .08, u1 - .08, .74, .81)):
                a.B(q0, q1, -.028, .028, w0, w1, CEDAR2, b=.008)
            a.b(u0 + .08, u1 - .08, -.010, .010, .12, .74, "#7A5840", skip="lrtb")
            for i in range(1, 9):
                u = u0 + .08 + (1.02) * i / 9
                a.b(u - .014, u + .014, -.018, .018, .81, 2.09, CEDAR, skip="tb", wear=.3)
        col(PX + s_ * 1.22 - .10, PX + s_ * 1.22 + .10, y - 1.30, y - .12, 0, 2.3)
    # 袖壁：腰板、白墙、小瓦檐
    for s_ in SIDES:
        u0, u1 = sorted((PX + s_ * 1.53, PX + s_ * 3.02))
        for o, yaw in ((0, 0.0), (1, pi)):
            with a.at((u0 if not o else u1, y - .06 if not o else y + .06, 0), yaw):
                L = u1 - u0
                a.B(0, L, -.05, .04, -.05, .22, STONE, "stone", b=.02)
                boards(a, 0, L, .22, .92)
                a.B(0, L, -.04, .02, .92, .98, CEDAR, b=.008)
                T.wall(a, L, .98, 2.05, PLAS, [(L / 2 - .30, 1.22, .60, .52)], "plaster", .7, 0.0, 0, True, False)
                for i in range(6):
                    a.b(L / 2 - .30 + .60 * (i + .5) / 6 - .016, L / 2 - .30 + .60 * (i + .5) / 6 + .016, -.02, .05, 1.22, 1.74, CEDAR, skip="tb")
                for q0, q1, w0, w1 in ((L / 2 - .34, L / 2 + .34, 1.18, 1.22), (L / 2 - .34, L / 2 + .34, 1.74, 1.78), (L / 2 - .34, L / 2 - .30, 1.22, 1.74), (L / 2 + .30, L / 2 + .34, 1.22, 1.74)):
                    a.b(q0, q1, -.03, .06, w0, w1, CEDAR, skip="k")
        ue = PX + s_ * 3.02
        a.B(ue - .08, ue + .08, y - .09, y + .09, 0, 2.12, CEDAR, b=.014)
        a.beam((u0 - .05, y, 2.10), (u1 + .05, y, 2.10), .24, .10, CEDAR, segs=2)
        for e in SIDES:                                                                                        # 小瓦檐
            V = [(u0 - .08, y, 2.32), (u1 + .08, y, 2.32), (u1 + .08, y + e * .30, 2.17), (u0 - .08, y + e * .30, 2.17)]
            a.put(K.Piece(np.array(V if e < 0 else V[::-1])[::-1], [(0, 1, 2, 3)]).box_uv(), "tile", KAWARA, 0, k=np.full(4, .7))
            for i in range(6):
                x = u0 + (u1 - u0) * (i + .5) / 6
                a.put(K.tube([(x, y + e * .32, 2.185), (x, y + e * .02, 2.335)], .048, 5, caps=True), "tile", KAWARA, .05, smooth=True)
        a.put(K.tube([(u0 - .10, y, 2.385), (u1 + .10, y, 2.385)], .070, 6), "tile", KAWARA, .02, smooth=True)
        snow_bar(SC, (u0, y, 2.34), (u1, y, 2.34), .56, .18, .03)
        col(u0, u1, y - .09, y + .09, 0, 2.2)
    # 竖灯箱：温泉 青湾荘
    with a.at((PX - 2.28, y + .10, .52), pi):
        a.B(-.26, .26, -.16, -.02, 0, 1.52, "#3A2B26", b=.012)
        lit(a, "kanban_v", -.215, .215, .06, 1.46, -.165)
        a.put(PG.loft([[(sx * q, -.09 + sy * q * .6, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.34, 1.52), (.34, 1.56), (.06, 1.68))]), "wood", LACQ, 0)
    snow_cap(SC, PX - 2.28, y + .19, 2.08, .33, .20, .12, 9)


def shoveled(x, y0, y1, side):
    """扫到路边的雪：高低起伏的一条，随处断开。"""
    r = SC.rng
    y = y0
    while y < y1:
        L = r.uniform(1.6, 3.4)
        e = min(y + L, y1)
        n = max(3, int((e - y) / .55))
        t = np.linspace(0, 1, n + 1)
        V, F = [], []
        for i, q in enumerate(t):
            h = (.12 + .16 * r.random()) * math.sin(pi * min(max(q, .04), .96)) ** .5
            w = .20 + .22 * h / .28 + .06 * r.random()
            cx = x + side * .22 + .06 * sin(q * 7 + y)
            V += [(cx + u * w, y + (e - y) * q, z * h - (.01 if z == 0 else 0)) for u, z in ((-1, 0), (-.72, .62), (-.1, 1.0), (.62, .66), (1.05, 0))]
        F = [(i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1) for i in range(n) for j in range(4)]
        V = np.array(V)
        if np.cross(V[F[1][1]] - V[F[1][0]], V[F[1][2]] - V[F[1][0]])[2] < 0:
            F = [f[::-1] for f in F]
        snow_put(SC, K.Piece(V, F))
        y = e + r.uniform(.2, .9)


def camellia(a, x, y, s=1.0):
    """山茶：油绿的叶子，几朵红花，雪压在顶上。"""
    z = surf_z(x, y)
    T.bush(a, (x, y, z + .46 * s), (.58 * s, .52 * s, .46 * s), int(78 * s), ("#4C7C4A", "#5E8F55", "#3F6B44", "#6F9F5C"), .19, .010, None)
    r = a.rng
    for i in range(9):
        t, q = r.uniform(0, TAU), r.uniform(-.1, .9)
        d = unit(A3(cos(t), sin(t), q))
        o = A3(x, y, z + .46 * s) + d * A3(.60, .54, .48) * s
        u = unit(np.cross(d, A3(.2, .1, 1)))
        v = np.cross(d, u)
        a.put(K.Piece([o + .062 * (u * cos(m * TAU / 6) + v * sin(m * TAU / 6)) + d * .02 for m in range(6)] + [o], [(m, (m + 1) % 6, 6) for m in range(6)]), "plant", ["#C93B3B", "#D95450"][i % 2], .03, k=np.r_[np.ones(6), .62], nrm=np.tile(d, (7, 1)), sway=.010)
        a.orb(*(o + d * .016), .016, col="#F0C64E", mat="cloth", n=5, m=4)
    snow_cap(SC, x, y, z + .74 * s, .46 * s, .42 * s, .20 * s, 10)
    col(x - .35 * s, x + .35 * s, y - .35 * s, y + .35 * s, 0, z + .8 * s)


def build_court(coll):
    g, k, n, w = Asm("GROUND_court", 8105), Asm("COURT_gate", 8106), Asm("COURT_garden", 8107), Asm("WINTER_yukitsuri_court", 8108)
    ground(g)
    gate(k, coll)
    # 石灯笼、松、石、篱
    for y in (25.6, 29.4, 33.2):
        for s in SIDES:
            kasuga(n, PX + s * 2.35, y, 1.0, .26, mark=(y == 29.4) or (s > 0) == (y > 30))
    pine(n, -13.4, 29.9, 1.42, 5, [(-1.35, .10, 1.55, .92, .70, .42), (1.25, -.35, 1.80, .95, .72, .52), (-.55, .85, 2.25, .80, .62, .66), (.55, .55, 2.60, .74, .60, .80), (-.95, -.60, 2.55, .72, .58, .74), (.15, -.20, 3.10, .70, .58, .97)],
         [(0, 0, 0, 0), (.25, .30, -.05, .72), (.55, -.28, .10, 1.62), (.80, .16, .05, 2.45), (1, .10, -.10, 3.10)], tie=w)
    pine(n, 7.6, 31.6, 1.12, 9, [(1.55, -.30, 1.35, .95, .66, .40), (-1.15, .30, 1.75, .88, .68, .58), (.85, .62, 2.15, .78, .60, .74), (-.25, -.35, 2.55, .82, .66, .98)],
         [(0, 0, 0, 0), (.3, -.32, .05, .70), (.6, .30, .0, 1.50), (1, -.15, -.15, 2.55)])
    pine(n, 14.9, 26.4, .80, 14, [(.85, .10, 1.10, .78, .60, .45), (-.80, -.10, 1.45, .72, .56, .70), (.05, .10, 1.95, .70, .56, .98)], [(0, 0, 0, 0), (.4, .25, .0, .75), (.7, -.15, .05, 1.30), (1, .05, .05, 1.95)])
    for x, y, sx, sy, sz, c in ((-15.6, 28.6, 1.15, .85, 1.05, "#8E938F"), (-14.6, 27.9, .70, .55, .46, "#A3A59E"), (-10.6, 29.3, .95, .70, .62, "#9A9C98"), (5.0, 30.6, 1.25, .90, .84, "#90958F"), (4.3, 31.5, .60, .50, .40, "#A9AAA2"), (9.6, 32.2, .80, .62, .58, "#9A9C98"), (13.4, 25.5, .80, .60, .52, "#A3A59E"), (-19.0, 24.6, .9, .7, .7, "#90958F")):
        rock(n, x, y, sx, sy, sz, c)
    for cx, cy, rx, ry, h in ISLES:
        tufts(n, cx, cy, int(rx * ry * 5), min(rx, ry) * 1.0, .12)
    yukimi(n, 9.4, 30.2, 1.0)
    tsukubai(n, 15.9, 25.6)
    bench_red(n, 3.6, 26.6)
    camellia(n, -9.6, 22.0, 1.05)
    camellia(n, 10.6, 22.1, .95)
    camellia(n, 1.2, 36.6, 1.0)
    camellia(n, -18.6, 36.4, 1.15)
    camellia(n, 18.4, 34.6, 1.2)
    bamboo(n, 18.4, 23.6, 7, 5.2, .8)
    bamboo(n, -18.6, 33.6, 5, 4.8, .6)
    kenninji(n, GX0 + .05, PX - 3.12, 38.0 - .10)
    kenninji(n, PX + 3.12, GX1 - .05, 38.0 - .10)
    yotsume(n, GX0 + .06, 21.4, 37.8)
    yotsume(n, GX1 - .06, 21.4, 37.8)
    for x, y, s, r_ in ((PX - PATHW - .05, 23.9, -1, 0), (PX + PATHW + .05, 23.9, 1, 0)):
        shoveled(x, y, 36.4, s)
    n.mark("guest", (PX + .9, 24.9, .052), pi, pose="work", role="sweeper")
    n.mark("guest", (PX - .7, 34.0, .052), 0.0, pose="idle")
    out = [g.done(coll), k.done(coll), n.done(coll), w.done(coll)]
    out += norens(coll, ("gate",))
    out += [hang_lantern(coll, "gate_l", (PX + 1.98, 38.42, 2.80), .23, .52, 3.4), hang_lantern(coll, "gate_r", (PX - 1.98, 38.42, 2.80), .23, .52, 3.4, mark=False)]
    walk("court", rect(GX0, GX1, 20.0, GY1, 0.0))
    walk("court_side", rect(GX0, -17.0, GY0, 20.0, 0.0), rect(17.0, GX1, GY0, 20.0, 0.0), rect(-17.0, -16.0, GY0, 2.0, 0.0), rect(15.0, 17.0, GY0, 2.0, 0.0))
    return out


PARTS = dict(roof=build_roof, body=build_body, inside=build_in, court=build_court)


# ============================================================================ 标记、碰撞、可走面
def helpers(coll):
    n = {}
    for kind, p, yaw, *kw in MARKS:
        n[kind] = n.get(kind, 0) + 1
        kw = dict(kw[0]) if kw else {}
        T.mark(coll, "%s_%s" % (kind, kw.pop("name", n[kind])), tuple(float(v) for v in p), yaw, **kw)
    for i, (x0, x1, y0, y1, z0, z1, yaw, c, *n_) in enumerate(COLS):                                          # 门扇的碰撞盒名字里带着门名，开门时页面据此放行
        o = A3(*(c or (0, 0, 0)))
        T.put_col(coll, n_[0] if n_ else "ryokan", i, o, x0, x1, y0, y1, z0, z1)
        if yaw:
            ob = coll.objects["COL_ryokan_%d" % i]
            m = A3((x0 + x1) / 2, (y0 + y1) / 2, 0)
            ob.location = tuple(o + K.rot(0, 0, yaw) @ m + A3(0, 0, (z0 + z1) / 2))
            ob.rotation_euler = (0, 0, yaw)
    for i, (name, polys) in enumerate(WALKS):
        T.put_walk(coll, name, i, (0, 0, 0), polys)


# ============================================================================ 检查图
VIEWS = {   # 名: (眼, 看, 焦距)
    "north": ((-9.5, 46.0, 5.2), (-1.5, 12.0, 5.0), 30), "north_eye": ((-4.7, 36.2, 1.75), (-5.0, 12.0, 5.0), 24), "arrive": ((-5.0, 45.5, 1.75), (-5.0, 30.0, 3.4), 28), "south": ((7.0, -24.0, 4.2), (-1.0, 10.0, 5.2), 32), "south_low": ((-7.0, -13.0, 1.7), (1.0, 8.0, 4.4), 24),
    "aerial": ((-30.0, 42.0, 24.0), (0, 14.0, 3.5), 32), "aerial_s": ((26.0, -24.0, 20.0), (0, 10.0, 4.0), 32), "east": ((38.0, 17.0, 5.0), (0, 11.0, 5.0), 32), "west": ((-40.0, 10.0, 6.0), (0, 11.0, 5.0), 32),
    "porch": ((-8.4, 30.2, 1.9), (-4.7, 21.5, 3.1), 30), "porch_near": ((-6.6, 26.6, 1.7), (-4.8, 22.0, 3.6), 26), "eave": ((-15.2, 26.8, 3.4), (-14.8, 19.0, 4.4), 38), "eave_near": ((-14.4, -3.6, 1.7), (-12.6, 4.0, 4.2), 30),
    "tower": ((-13.0, 23.5, 10.6), (-5.0, 10.0, 11.2), 42), "engawa": ((13.8, 1.35, 2.0), (-6.0, 1.2, 1.7), 24), "gate": ((-6.4, 43.6, 1.75), (-4.8, 37.0, 2.2), 30), "court": ((8.5, 34.8, 2.6), (-6.0, 25.5, 1.4), 26),
    "court_top": ((0.0, 44.0, 17.0), (0, 28.5, 0), 30),
    "noren_genkan": ((-3.9, 23.6, 1.45), (-5.0, 20.0, 1.75), 28), "noren_watari": ((-14.2, -1.6, 1.9), (-15.0, 2.2, 1.9), 28), "noren_yu": ((9.4, 10.75, 1.9), (10.5, 9.0, 1.85), 24), "door_sill": ((-3.2, 21.6, 1.0), (-5.2, 20.0, .2), 30), "back_e": ((21.5, 22.5, 2.2), (17.3, 15.5, 1.2), 28),
    "genkan": ((-5.0, 19.6, 1.85), (-5.0, 11.0, 1.4), 20), "lobby": ((-7.9, 11.6, 2.15), (-.8, 15.2, 1.25), 22), "lounge": ((-8.2, 8.5, 2.25), (-.8, 3.6, .95), 20), "lounge_sea": ((-4.6, 10.4, 2.0), (-3.4, 0.0, 1.35), 22), "irori": ((-3.4, 3.2, 1.75), (-.6, 5.6, .85), 28),
    "room": ((4.5, 7.4, 2.1), (7.3, 3.4, .95), 20), "room2": ((7.75, 3.9, 2.0), (4.9, 7.6, 1.15), 20), "bath": ((9.6, 6.9, 2.15), (14.6, 3.2, 1.0), 20), "bath2": ((16.4, 6.6, 2.1), (10.4, 3.4, 1.1), 20),
    "yukata": ((-12.6, 6.2, 1.9), (-10.8, 8.9, 1.7), 34), "stairs": ((-4.0, 13.6, 1.8), (-.4, 13.9, 1.6), 30), "cat": ((-2.2, 14.2, 2.0), (-.55, 14.4, 1.75), 45), "rack": ((13.2, 7.4, 1.9), (14.4, 9.0, 1.4), 24), "wash": ((11.4, 4.4, 1.7), (9.1, 4.0, 1.6), 24), "byobu": ((-5.9, 13.2, 1.8), (-8.9, 13.8, 1.4), 28), "junction_s": ((2.0, -9.0, 12.0), (5.2, 6.5, 7.2), 45), "porch_top": ((-13.0, 30.0, 9.0), (-6.0, 20.0, 4.2), 40), "corner_ne": ((26.0, 31.0, 7.0), (10.0, 14.0, 4.2), 32), "se": ((25.0, -11.0, 4.0), (6.0, 8.0, 4.0), 32), "junction": ((3.0, 27.0, 9.5), (4.8, 15.5, 7.4), 50),
    "pine": ((-9.5, 33.8, 2.2), (-13.4, 29.9, 2.6), 30), "tsuku": ((13.6, 23.4, 1.7), (15.6, 25.9, .7), 34), "kasuga": ((-1.0, 31.6, 1.6), (-2.7, 29.3, 1.1), 40), "umb": ((-.6, 29.6, 1.9), (3.9, 26.6, 1.3), 34), "sw": ((-24.0, -12.0, 5.0), (-6.0, 8.0, 4.2), 32),
    "tea": ((-10.4, 2.9, 2.1), (-14.6, 8.2, 1.25), 20), "tea2": ((-16.2, 8.2, 2.1), (-11.0, 3.4, 1.2), 20), "pong": ((-9.6, 11.7, 2.2), (-14.8, 17.6, 1.1), 20), "banquet": ((2.7, 11.7, 2.2), (10.2, 16.6, .95), 20), "meal": ((3.4, 15.4, 1.45), (4.9, 14.2, .75), 34), "hall": ((-16.2, 10.0, 2.1), (4.0, 10.0, 1.4), 24)}
DUSK = [(0.0, "#1B2C52"), (.5, "#3A527F"), (.56, "#253A68"), (.75, "#13234A"), (1.0, "#0A1734")]


def setup_night(eye, on):
    """夜：天幕换成深蓝罩子，灯取离镜头最近的六盏（同网页）。"""
    g = bpy.data.node_groups
    next(n for n in g["WB_NIGHT"].nodes if n.name == "NIGHT").outputs[0].default_value = 1.0 if on else 0.0
    ls = sorted([o for o in bpy.data.objects if o.name.startswith("MARK_lantern")], key=lambda o: (o.location - K.Vector(eye)).length)[:6]
    for i in range(6):
        c, w = g["WB_LAMPS"].nodes["LAMP%d" % i], g["WB_LAMPS"].nodes["REACH%d" % i]
        p = ls[i].location if i < len(ls) else (0, 0, -1e4)
        for q in range(3):
            c.inputs[q].default_value = p[q]
        w.outputs[0].default_value = float(ls[i].get("reach", 5.0)) if i < len(ls) else 1.0
    old = bpy.data.objects.get("CHK_Dome")
    if on and not old:
        m, nt = K.B.new_mat("MAT_CHK_Dome")
        s = nt.node("ShaderNodeSeparateXYZ")
        nt.link(nt.node("ShaderNodeTexCoord").outputs["Generated"], s.inputs[0])
        nt.emit(nt.ramp(s.outputs[2], DUSK))
        p = K.lathe([(max(cos(q), .001) * 900, sin(q) * 900) for q in np.linspace(-pi / 2, pi / 2, 24)], 32)
        ge = K.Geo()
        ge.add(p, smooth=True)
        old = ge.to_object("CHK_Dome", bpy.context.scene.collection, m)
        old.visible_shadow = old.visible_diffuse = old.visible_glossy = False
    if old:
        old.hide_render = not on


def shots(names):
    night, snow, tag = os.environ.get("M8_NIGHT") == "1", os.environ.get("M8_SNOW") == "1", os.environ.get("M8_TAG", "")
    bpy.ops.wm.open_mainfile(filepath=SHOOT + "/ryokan.blend")
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.name.startswith(("SNOW", "WINTER")):
            o.hide_render = not snow
        elif o.name.startswith(("COL_", "WALK_")):
            o.hide_render = True
    fl = bpy.data.objects.get("STAGE_Floor")
    if fl:
        fl.location.z = -.30
        if snow:
            m, nt = K.B.new_mat("MAT_CHK_Snow")
            nt.emit(paint_light(nt, (.86, .90, .95, 1), K.red(nt, nt.node("ShaderNodeRGB").outputs[0]), amp=.02, occ=False, wear=False))
            fl.data.materials[0] = m
    res = tuple(int(v) for v in os.environ.get("M8_RES", "1200x800").split("x"))
    for n in names:
        e, l, mm = VIEWS[n]
        setup_night(e, night)
        K.shoot("%s/%s%s%s%s.png" % (SHOOT, n, "_night" if night else "", "_snow" if snow else "", tag), e, l, mm, res, int(os.environ.get("M8_SPP", "16")))


def main():
    global SR, SC
    args = [q for q in K.argv() if not q.startswith("-")]
    if args and args[0] == "shots":
        return shots(args[1:])
    only = [q for q in os.environ.get("M8_ONLY", "").split(",") if q]
    K.stage(floor="#6BAC27" if SHOOT else None)
    T.M = Mats()
    coll = K.ensure_coll("AST_M8_ryokan")
    SR, SC = Asm("SNOW_roof", 8201), Asm("SNOW_court", 8202)
    obs = []
    for n, fn in PARTS.items():
        if not only or n in only:
            q = fn(coll)
            obs += q if isinstance(q, list) else [q]
    for a in (SR, SC):
        if a.V:
            obs.append(a.done(coll, sharp=None))
    if os.environ.get("M8_OCC", "1") == "1":
        bake(obs)
    helpers(coll)
    print("合计三角 %d" % sum(K.tris_of(o) for o in obs), flush=True)
    if not only:
        X.export("ryokan", coll)
    if SHOOT:
        for m in bpy.data.materials:                                                                      # 和网页一样剔掉背面
            m.use_backface_culling = "double" not in m.get("wb_web", "double")
        bpy.ops.wm.save_as_mainfile(filepath=SHOOT + "/ryokan.blend", compress=False)


if __name__ == "__main__":
    main()
