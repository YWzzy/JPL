"""《风过青湾》M8 城区近景精细版：七间店铺 jshops_hd、街道件 jstreet_hd。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 2 --factory-startup --python-exit-code 1 --python m8_shop.py -- jshops_hd jstreet_hd

页面 40 米以内显示这里的店，再远换回 m5_town / m5_more 的 jtown、jshops。所以占地、檐高、屋面、门窗洞、招牌的位置和内容、主色、原点、朝向、整屋微歪（warper 的种子）
都直接取自那两个脚本的 DIM / PAL / SHOPS，不另抄一份；这里只把每个部件换成精细做法，再加街上的东西。
有暖帘的店另有 NOREN_<店名>：只有布，原点在挂杆正中，属性 of = 店名，ox、oy、oz = 相对本店原点的偏移（米）；挂杆和布耳在店里。红绿灯三只灯头的材质名带 SigR / SigY / SigG。
每间店另有 <名>_snow：屋顶、雨棚、招牌、墙头的积雪和冰柱，材质 MAT_M8_Snow，原点和房子相同。街道件会积雪的同理。
调试：M8_ONLY=ShopA,Pole 只建这几件（不导出）；M8_SHOOT=<目录> 出检查图；M8_VIEW=a,n,b,s 挑机位；M4_REPAINT=<贴图名> 重画某张贴图。

约定沿用 m5_town：墙面局部坐标 x 沿墙、z 向上、−y 朝墙外；屋面局部坐标 u 沿檐口、q 顺坡向上。
"""
import importlib.util
import json
import math
import os
import sys
import tempfile
from contextlib import contextmanager

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
X5 = K.load("m5_more")                                                 # 五家新店的配色、招牌图集
R = K.load("m7_rooms")                                                 # 作画小件（字、富士、花瓣）和杂货小件（碗、瓶、书、花）
T, PG, X = R.T, R.PG, R.X                                              # 装配、门窗尺寸表、街道件
K = R.K

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE = "TEX_M8_Shop_"
SIDES = (-1, 1)
SHOOT = os.environ.get("M8_SHOOT", "")
at, fill, lay, write, dot, ln, fuji, petals, shades, cloudband = R.at, R.fill, R.lay, R.write, R.dot, R.ln, R.fuji, R.petals, R.shades, R.cloudband

# ============================================================================ 字：补价牌、公用设施、站牌要用的
T.GLYPH.update({k: v for k, v in X5.T.GLYPH.items() if k not in T.GLYPH})
_W = T._W3
T.GLYPH.update({
    "円": [[(.16, .90), (.16, .04)], [(.16, .90), (.84, .90), (.84, .04), (.72, .08)], [(.50, .90), (.50, .50)], [(.16, .50), (.84, .50)]],
    "氷": [[(.50, .97), (.50, .06), (.40, .12)], [(.24, .88), (.34, .78)], [(.10, .62), (.38, .62), (.26, .34), (.06, .14)], [(.86, .78), (.58, .56)], [(.54, .58), (.70, .30), (.95, .10)]],
    "塩": [[(.04, .66), (.36, .66)], [(.20, .92), (.20, .26)], [(.03, .20), (.38, .30)], [(.54, .97), (.42, .74)], [(.50, .84), (.92, .84)], [(.52, .70), (.52, .46), (.88, .46), (.88, .70), (.52, .70)],
          [(.46, .34), (.46, .08)], [(.46, .34), (.92, .34), (.92, .08)], [(.61, .34), (.61, .08)], [(.77, .34), (.77, .08)], [(.36, .07), (.98, .07)]],
    "電": [[(.22, .95), (.78, .95)], [(.10, .68), (.10, .80), (.90, .80), (.90, .68)], [(.50, .95), (.50, .58)], [(.26, .71), (.38, .70)], [(.26, .61), (.38, .60)], [(.62, .70), (.74, .71)], [(.62, .60), (.74, .61)],
          [(.22, .50), (.22, .16), (.78, .16), (.78, .50), (.22, .50)], [(.22, .33), (.78, .33)], [(.50, .50), (.50, .06), (.92, .04), (.93, .14)]],
    "話": [[(.18, .96), (.26, .88)], [(.04, .80), (.40, .80)], [(.08, .66), (.36, .66)], [(.08, .53), (.36, .53)], [(.10, .40), (.10, .08), (.36, .08), (.36, .40), (.10, .40)], [(.86, .94), (.54, .84)],
          [(.46, .66), (.96, .66)], [(.71, .88), (.71, .42)], [(.54, .40), (.54, .06), (.88, .06), (.88, .40), (.54, .40)]],
    "消": _W + [[(.36, .92), (.44, .78)], [(.92, .92), (.82, .78)], [(.64, .98), (.64, .70)], [(.42, .68), (.42, .04)], [(.42, .68), (.88, .68), (.88, .04), (.78, .08)], [(.42, .48), (.88, .48)], [(.42, .28), (.88, .28)]],
    "栓": [[(.04, .70), (.40, .70)], [(.22, .97), (.22, .03)], [(.22, .66), (.04, .34)], [(.24, .60), (.38, .44)], [(.68, .97), (.42, .64)], [(.68, .97), (.96, .64)], [(.54, .58), (.84, .58)], [(.52, .34), (.86, .34)],
          [(.42, .07), (.97, .07)], [(.69, .58), (.69, .07)]],
    "営": [[(.24, .95), (.32, .84)], [(.49, .98), (.52, .86)], [(.78, .96), (.68, .84)], [(.08, .66), (.08, .80), (.92, .80), (.92, .66)], [(.32, .68), (.32, .48), (.68, .48), (.68, .68), (.32, .68)],
          [(.22, .34), (.22, .05), (.78, .05), (.78, .34), (.22, .34)], [(.50, .48), (.44, .34)]],
    "業": [[(.40, .98), (.40, .80)], [(.60, .98), (.60, .80)], [(.20, .94), (.28, .83)], [(.80, .94), (.72, .83)], [(.06, .79), (.94, .79)], [(.32, .76), (.37, .65)], [(.68, .76), (.63, .65)], [(.16, .62), (.84, .62)],
          [(.22, .49), (.78, .49)], [(.06, .35), (.94, .35)], [(.50, .62), (.50, .02)], [(.46, .33), (.28, .17), (.06, .07)], [(.54, .33), (.72, .17), (.94, .07)]],
    "町": [[(.06, .86), (.06, .24), (.48, .24), (.48, .86), (.06, .86)], [(.27, .86), (.27, .24)], [(.06, .55), (.48, .55)], [(.54, .84), (.98, .84)], [(.77, .84), (.77, .06), (.62, .13)]],
    "内": [[(.14, .74), (.14, .04)], [(.14, .74), (.86, .74), (.86, .04), (.74, .08)], [(.50, .96), (.46, .56), (.24, .28)], [(.50, .56), (.74, .30)]],
    "会": [[(.50, .97), (.30, .74), (.05, .56)], [(.50, .97), (.70, .74), (.95, .56)], [(.32, .60), (.68, .60)], [(.14, .42), (.86, .42)], [(.44, .42), (.24, .10), (.74, .13)], [(.64, .26), (.80, .05)]],
    "祭": [[(.30, .97), (.20, .76), (.05, .60)], [(.28, .84), (.46, .84), (.32, .58), (.08, .38)], [(.22, .72), (.32, .66)], [(.54, .88), (.88, .88), (.72, .66)], [(.56, .80), (.72, .56), (.95, .42)], [(.34, .48), (.66, .48)],
          [(.18, .32), (.82, .32)], [(.50, .32), (.50, .03), (.40, .08)], [(.30, .22), (.16, .08)], [(.70, .22), (.84, .08)]],
    "バ": [[(.34, .76), (.24, .40), (.08, .14)], [(.58, .78), (.76, .46), (.90, .14)], [(.76, .96), (.82, .84)], [(.90, 1.0), (.96, .88)]], "ス": [[(.16, .84), (.78, .84), (.54, .42), (.10, .08)], [(.54, .42), (.90, .08)]],
    "ア": [[(.10, .86), (.88, .86), (.72, .62), (.58, .52)], [(.50, .72), (.44, .36), (.20, .06)]], "イ": [[(.82, .94), (.50, .62), (.10, .40)], [(.54, .64), (.54, .04)]],
    "丁": [[(.06, .88), (.94, .88)], [(.52, .88), (.52, .06), (.34, .14)]], "日": [[(.20, .92), (.20, .06), (.80, .06), (.80, .92), (.20, .92)], [(.20, .50), (.80, .50)]],
    "古": [[(.06, .72), (.94, .72)], [(.50, .96), (.50, .42)], [(.22, .42), (.22, .06), (.78, .06), (.78, .42), (.22, .42)]], "二": [[(.20, .78), (.80, .78)], [(.06, .14), (.94, .14)]], "三": [[(.14, .86), (.86, .86)], [(.22, .50), (.78, .50)], [(.06, .10), (.94, .10)]],
    "〒": [[(.14, .90), (.86, .90)], [(.10, .60), (.90, .60)], [(.50, .60), (.50, .04)]], "→": [[(.94, .50), (.06, .50)], [(.64, .80), (.94, .50), (.64, .20)]],
})

# ============================================================================ 贴图一：印刷品图集。价牌、海报、旗、灯笼、饮料、井盖……新画的在这里，书脊、货架这些从室内图集裁一块过来
CELLS = {}


def cell(name, w, h, base="#F3EBDA"):
    def deco(fn):
        CELLS[name] = (w, h, base, fn)
        return fn
    return deco


BORROW = ("books1", "books2", "books3", "covers", "goods", "drinks", "papers", "post_card", "notes", "sack", "tins", "menu", "post_fire", "post_hike", "calendar", "news", "scale", "dial", "clock", "cl_check", "fuji_dusk")
for _n in BORROW:
    CELLS[_n] = (*R.ATLAS[_n][2:], None, None)


def paper_(p, W, cols, n=6, aged=True, r=None):
    """旧纸：边上晒黄，几道折痕。"""
    fill(p, 0, 0, W, 1, cols, n=n)
    if aged:
        for x0, y0, x1, y1 in ((0, 0, W, .05), (0, .95, W, 1), (0, 0, .05, 1), (W - .05, 0, W, 1)):
            lay(p, r, x0, y0, x1, y1, 8, (.2, .6), (.3, .9), shades(cols, (.80, .92)), vert=x1 - x0 < .1, brush="dry")


def bowl_(p, r, x, y, d, col, inner, steam=None):
    """一只碗：弧形碗身、圈足、碗口的椭圆，冒三缕热气。"""
    for k in range(9):
        q = k / 8
        at(p, [(x, y - q * d * .42)], d * math.sqrt(max(1 - (q * .92) ** 2, .1)), d * .075, [K.srgb(col) * (1.05 - .20 * q)], 0, da=0.0)
    at(p, [(x, y - d * .46)], d * .40, d * .07, [K.srgb(col) * .78], 0, da=0.0)
    dot(p, x, y + d * .02, d * 1.0, K.srgb(col) * 1.10, .22)
    dot(p, x, y + d * .025, d * .86, inner, .16)
    if steam:
        for dx in (-.22, 0, .22):
            at(p, [(x + dx * d, y + d * .34)], d * .44, d * .070, steam, pi / 2 + .25, "leaf", da=.05)


def noren_(p, r, W, cols, seam):
    fill(p, 0, 0, W, 1, cols, n=16, horiz=False)
    R.weave(p, r, W, 700, K.srgb(cols[0]) * 1.18, K.srgb(cols[0]) * .84)
    for k in range(9):                                                                       # 布上的竖褶
        ln(p, W * (k + .5) / 9 + r.normal(0, .02), .02, W * (k + .5) / 9 + r.normal(0, .02), .96, .030, K.srgb(cols[0]) * (.88 if k % 2 else 1.10), "dry")
    ln(p, 0, .965, W, .965, .05, seam)
    ln(p, 0, .025, W, .025, .03, K.srgb(cols[0]) * .72)


@cell("noren_shoku", 640, 256)
def _(p, r, W):
    noren_(p, r, W, ["#3F5A78", "#395370", "#466381"], "#33475F")
    fuji(p, r, W * .5, .22, 1.20, .52, "#DCD9CC", "#F6F2E6", shade="#C3C6C4")
    for k in range(6):
        cloudband(p, r, W * .5 - .9 + k * .28, W * .5 - .45 + k * .28, .16 + .03 * (k % 2), .030, "#E9E4D4", 2)
    write(p, r, "食", .13, .36, .36, "#F1ECDC", w=.125)
    write(p, r, "堂", W - .50, .36, .36, "#F1ECDC", w=.125)


@cell("noren_tea", 640, 256)
def _(p, r, W):
    noren_(p, r, W, ["#38648A", "#325C81", "#3F6C92"], "#2A4C6C")
    write(p, r, "茶", .30, .17, .64, "#F3CF68", w=.13)
    bowl_(p, r, W * .73, .50, .56, "#F6EFDD", "#8FA85E", "#F6EFDD")
    for x, y, a in ((1.34, .24, .6), (2.36, .22, 2.5), (1.30, .74, -.5)):
        at(p, [(x, y)], .16, .06, "#A9C27A", a, "leaf")


@cell("noren_fuji", 640, 256)
def _(p, r, W):
    noren_(p, r, W, ["#EDE4CE", "#E6DCC3", "#F1E9D6"], "#CDBFA0")
    fuji(p, r, W * .5, .14, 1.9, .64, "#5B7FA6", "#FBF7EC", shade="#4C6E94")
    dot(p, W * .80, .72, .17, "#C9543A")
    for k in range(5):
        cloudband(p, r, .1 + k * .45, .75 + k * .45, .15 + .05 * (k % 2), .035, "#F6EFDD", 3)


def flag_(p, r, W, cols, ink, text, h, y, art):
    fill(p, 0, 0, W, 1, cols, n=10)
    R.weave(p, r, W, 260, K.srgb(cols[0]) * 1.14, K.srgb(cols[0]) * .86)
    for q in (.012, .988):
        ln(p, 0, q, W, q, .022, K.srgb(cols[0]) * .78)
    write(p, r, text, (W - h) / 2, y, h, ink, gap=1.16, vert=True, w=.13)
    art()


@cell("flag_tea", 160, 384)
def _(p, r, W):
    def art():
        ln(p, W / 2, .08, W / 2 + .01, .52, .016, "#E8EBC9")
        for k in range(6):
            at(p, [(W / 2 + .062 * (-1) ** k, .47 - k * .062)], .15, .058, "#E8EBC9", pi / 2 - .75 * (-1) ** k, "leaf", flip=False)
    flag_(p, r, W, ["#6E9A56", "#66924F", "#76A35E"], "#F6F2E4", "茶", .29, .62, art)


@cell("flag_tea2", 160, 384)
def _(p, r, W):
    flag_(p, r, W, ["#38648A", "#325C81", "#3F6C92"], "#F3CF68", "茶", .30, .60, lambda: bowl_(p, r, W / 2, .34, .27, "#F6EFDD", "#8FA85E", "#F6EFDD"))


@cell("flag_hana", 160, 384)
def _(p, r, W):
    def art():
        petals(p, r, W / 2, .36, .24, "#FBF3E4", "#F3CF68")
        petals(p, r, W * .30, .15, .12, "#FBF3E4", "#F3CF68")
        petals(p, r, W * .74, .19, .10, "#F6D8D2", "#F3CF68")
    flag_(p, r, W, ["#D98A86", "#D48380", "#DF9793"], "#FBF3E4", "花", .30, .60, art)


@cell("flag_shoku", 160, 384)
def _(p, r, W):
    flag_(p, r, W, ["#F4ECD8", "#F0E6CE"], "#B24A36", "食堂", .245, .44, lambda: bowl_(p, r, W / 2, .84, .22, "#B24A36", "#E3C48A", "#D79A78"))
    bowl_(p, r, W / 2, .20, .15, "#B24A36", "#E3C48A")


@cell("ice", 192, 256)
def _(p, r, W):
    """刨冰旗：白底蓝浪，一个红“氷”字。"""
    fill(p, 0, 0, W, 1, ["#F6F6EF", "#F1F2EC"], n=8)
    for k in range(4):
        for j in range(5):
            at(p, [(j * .19 + .05 * (k % 2), .06 + k * .055)], .20, .050, ["#5B93B5", "#7FB1C9", "#3F7A9E", "#A9CEDB"][k], .25 * (-1) ** j, "leaf")
    for x in (.12, .30, .55, .66):
        dot(p, x, .30 + .06 * sin(x * 20), .035, "#7FB1C9")
    ln(p, 0, .97, W, .97, .05, "#C0432F")
    write(p, r, "氷", W / 2 - .27, .36, .54, "#C0432F", w=.14)


@cell("tags", 512, 192, "#FFFFFF")
def _(p, r, W):
    """十六张手写价牌：上排黄、白、粉的纸片，下排黑板片和红圈特价。"""
    c, h = W / 8, .5
    price = ("100円", "80円", "150円", "200円", "50円", "120円", "300円", "98円", "100円", "180円", "250円", "60円", "本日", "米", "茶", "500円")
    for i, s in enumerate(price):
        x0, y0 = (i % 8) * c, (1 - i // 8) * h
        bg = ("#F6E08A", "#F7F1E0", "#F2C4B8", "#F6E08A", "#F7F1E0", "#CFE0C0", "#F6E08A", "#F7F1E0")[i % 8] if i < 8 else ("#35433F", "#F7F1E0", "#C9543A", "#35433F", "#F6E08A", "#F7F1E0", "#CFE0C0", "#C9543A")[i % 8]
        ink = "#F6EFDD" if bg in ("#35433F", "#C9543A") else ("#B8382C", "#3A3230")[i % 2]
        fill(p, x0, y0, x0 + c, y0 + h, [bg, K.srgb(bg) * .97], n=4, over=1.02)
        for q in range(3):
            ln(p, x0 + .05, y0 + .075 + q * .040, x0 + c - .06 - .03 * q, y0 + .075 + q * .040, .011, ink, "line")
        n = len(s)
        g = min(.80 * c / n, .20)
        write(p, r, s, x0 + (c - g * n * 1.02) / 2, y0 + .235, g, ink, gap=1.04, w=.15)
    for i in range(1, 8):
        ln(p, i * c, 0, i * c, 1, .012, "#8E7F68")
    ln(p, 0, .5, W, .5, .012, "#8E7F68")


@cell("enamel", 384, 192)
def _(p, r, W):
    """搪瓷招牌三块：盐、酒、米，釉面磕掉的地方露锈。"""
    for i, (bg, ring, ch, ink) in enumerate((("#2F5F8E", "#F4EFE0", "塩", "#F4EFE0"), ("#C0432F", "#F4EFE0", "酒", "#F4EFE0"), ("#F2EAD4", "#2F6F5E", "米", "#C0432F"))):
        x0, w = i * W / 3, W / 3
        fill(p, x0, 0, x0 + w, 1, [bg, K.srgb(bg) * 1.05], n=7, over=1.02)
        for q in (.05, .95):
            ln(p, x0 + .04, q, x0 + w - .04, q, .022, ring)
        for q in (.04, w - .04):
            ln(p, x0 + q, .05, x0 + q, .95, .022, ring)
        write(p, r, ch, x0 + w / 2 - .20, .40, .40, ink, w=.14)
        ln(p, x0 + .14, .26, x0 + w - .14, .26, .030, ink)
        ln(p, x0 + .20, .17, x0 + w - .20, .17, .020, ink)
        for k in range(9):                                                                   # 锈斑和往下淌的锈
            x, y = x0 + r.choice([.05, w - .05, r.uniform(.1, w - .1)]), r.choice([.06, .94, r.uniform(.1, .9)])
            dot(p, x, y, r.uniform(.03, .07), "#7A4A32")
            dot(p, x, y, r.uniform(.015, .03), "#4A3026")
            ln(p, x, y, x, y - r.uniform(.06, .16), .012, "#A8714A", "leaf")


@cell("aisu", 384, 160)
def _(p, r, W):
    """冰柜侧面：冰棍、甜筒和“アイス”。"""
    fill(p, 0, 0, W, 1, ["#BFE0E6", "#B3D8E1", "#CBE6E8"], n=8)
    for k in range(26):
        dot(p, r.uniform(0, W), r.uniform(0, 1), r.uniform(.02, .05), "#EAF5F3")
    write(p, r, "アイス", .16, .30, .42, "#D0503C", gap=1.0, w=.17)
    for x, c in ((1.72, "#F2A7B4"), (1.92, "#F6E3A0")):
        fill(p, x - .07, .42, x + .07, .82, [c], n=2, horiz=False, over=1.05)
        dot(p, x, .82, .14, c)
        ln(p, x, .42, x, .20, .035, "#D9B482")
    for y in (.52, .60, .68):
        dot(p, 2.16, y, .24 - (y - .52) * .8, "#F6EFDD")
    for k in range(6):
        at(p, [(2.16, .46 - k * .055)], .17 - k * .026, .06, "#D9A466", 0, da=0.0)
    for y in (.03, .97):
        ln(p, 0, y, W, y, .06, "#D0503C")


@cell("timetable", 192, 256, "#F7F4EA")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F7F4EA", "#F2EEE2"], n=6)
    fill(p, 0, .88, W, 1, ["#3F7F6E", "#46897A"], n=2)
    write(p, r, "河口湖", .07, .905, .075, "#F7F4EA", 1.15)
    for i in range(12):
        y = .82 - i * .066
        fill(p, .02, y, W - .02, y + .058, [["#E4EBDD", "#F7F4EA"][i % 2]], n=1, over=1.0)
        write(p, r, str(6 + i) if 6 + i < 10 else str(6 + i), .04, y + .010, .040, "#C0432F", .75, w=.16)
        for k in range(int(r.integers(3, 6))):
            write(p, r, "%02d" % int(r.integers(0, 60)), .17 + k * .112, y + .012, .034, "#3A3A3A", .80, w=.15)
    ln(p, .135, .06, .135, .87, .006, "#3F7F6E")


@cell("bus_round", 192, 192)
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#F4F1E4", "#EFEBDC"], n=6)
    fill(p, 0, .36, 1, .66, ["#C9543A", "#D05F44"], n=4)
    write(p, r, "バス", .24, .385, .24, "#F7F2E2", 1.08, w=.16)
    write(p, r, "湖口", .30, .74, .15, "#3A3A3A", 1.3, w=.13)
    fuji(p, r, .5, .07, .62, .22, "#4F7F9E", "#F7F4EA", n=12)


@cell("bus_rt", 192, 64)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#3F7F6E", "#46897A"], n=3)
    write(p, r, "富士山", .22, .26, .50, "#F7F4EA", 1.12, w=.13)
    write(p, r, "→", 2.25, .28, .46, "#F3CF68", w=.18)


@cell("post", 128, 128)
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#F6F1E4", "#F1EBDB"], n=5)
    write(p, r, "〒", .28, .42, .46, "#C0432F", w=.20)
    for q in range(3):
        ln(p, .16, .30 - q * .09, .84 - .1 * q, .30 - q * .09, .030, "#4A4340", "line")


@cell("phone", 256, 80)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#3E8F62", "#479B6C"], n=3)
    write(p, r, "電話", 1.05, .16, .68, "#F7F4EA", 1.16, w=.13)
    ln(p, .30, .34, .74, .34, .16, "#F7F4EA")                                                   # 听筒
    dot(p, .28, .46, .26, "#F7F4EA")
    dot(p, .76, .46, .26, "#F7F4EA")


@cell("hydrant", 192, 192)
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#C93A2C", "#D24434"], n=6)
    R.ring(p, .5, .5, .42, .47, "#F7F2E2")
    write(p, r, "消火栓", .385, .655, .23, "#F7F2E2", 1.10, True, w=.14)


@cell("hose", 192, 64)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C93A2C", "#D24434"], n=3)
    write(p, r, "消火栓", .42, .22, .56, "#F7F2E2", 1.22, w=.14)


@cell("manhole", 448, 448, "#4A4744")
def _(p, r, W):
    """彩色井盖：富士、樱花、湖水，铸铁的凸线把颜色隔开。"""
    IR, IR2 = "#4B4947", "#64615D"
    fill(p, 0, 0, 1, 1, [IR, "#524F4C"], n=10)
    dot(p, .5, .5, .84, "#A9D2DE")
    for k in range(7):
        cloudband(p, r, .16, .84, .60 + k * .04, .022, ["#BFE0E4", "#9CC8D8"][k % 2], 2)
    dot(p, .72, .74, .13, "#E3694A")
    fuji(p, r, .5, .36, .84, .42, "#4F77A6", "#F6F3E8", shade="#3F6694", n=24)
    for k in range(7):                                                                      # 湖水一层层的浪
        y = .355 - k * .042
        w = math.sqrt(max(.42 ** 2 - (y - .5) ** 2, 0)) * 2
        at(p, [(.5, y)], w * .98, .046, [["#3F86A3", "#5FA3B8", "#7FBBC6"][k % 3]], 0, da=0.0)
        for j in range(5):
            at(p, [(.5 + (j - 2) * w * .19 + .02 * (k % 2), y + .012)], .10, .012, "#D9ECEA", .2, "leaf")
    for i in range(12):                                                                     # 一圈樱花
        t = i * TAU / 12 + .13
        petals(p, r, .5 + .355 * cos(t), .5 + .355 * sin(t), .135 if i % 2 else .105, "#F2B3C2" if i % 2 else "#F9D8DE", "#D9566E")
    for a, b, c in ((.430, .455, IR2), (.455, .50, IR)):
        R.ring(p, .5, .5, a, b, c)
    for i in range(40):
        t = i * TAU / 40
        at(p, [(.5 + .474 * cos(t), .5 + .474 * sin(t))], .030, .016, "#7C7872", t, "flat")
    for x in (.045, .955):
        dot(p, x, .5, .030, "#23211F")


@cell("cans", 512, 128)
def _(p, r, W):
    """八种罐身：绿茶、咖啡、橙汁、牛奶、苏打、乌龙、苹果、汤。"""
    c = W / 8
    for i, (bg, band) in enumerate((("#4F8F5A", "#E8EBC9"), ("#6A4632", "#E9C98A"), ("#E88A3A", "#F9E7B4"), ("#F4F1E6", "#5B8FBE"), ("#4F9CC4", "#F4F4EC"), ("#8A5A32", "#F1D9A0"), ("#C9483A", "#F6E9C8"), ("#E5B244", "#B5432F"))):
        x0 = i * c
        fill(p, x0, 0, x0 + c, 1, [bg, K.srgb(bg) * 1.05], n=5, horiz=False, over=1.02)
        fill(p, x0 + .015, .26, x0 + c - .015, .56, [band], n=3, over=1.0)
        ln(p, x0 + .05, .05, x0 + .05, .95, .030, K.srgb(bg) * 1.28, "leaf")
        ln(p, x0 + c - .03, .05, x0 + c - .03, .95, .035, K.srgb(bg) * .72)
        m = (x0 + c / 2, .72)
        if i in (0, 5):
            for a in (.6, 1.57, 2.5):
                at(p, [(m[0] + .07 * cos(a), .70 + .08 * sin(a))], .17, .06, band, a, "leaf", flip=False)
        elif i == 1:
            dot(p, *m, .15, band, 1.3)
            ln(p, m[0], .64, m[0], .80, .018, bg)
        elif i in (2, 6):
            dot(p, *m, .17, band)
            at(p, [(m[0] + .05, .83)], .09, .04, "#6E9A4E", .7, "leaf")
        else:
            for q in range(3):
                dot(p, m[0] + (q - 1) * .055, .70 + .05 * (q % 2), .065, band)
        ln(p, x0 + .06, .41, x0 + c - .06, .41, .055, bg)
        ln(p, x0 + .08, .15, x0 + c - .08, .15, .035, band)
        for y in (.015, .985):
            ln(p, x0, y, x0 + c, y, .045, "#D6D8D6")


@cell("btns", 512, 48)
def _(p, r, W):
    """贩卖机货架下的一条：价签和按钮。"""
    fill(p, 0, 0, W, 1, ["#E9ECE8", "#DFE3DF"], n=2)
    for i in range(8):
        x = (i + .5) * W / 8
        fill(p, x - .50, .42, x + .30, .94, ["#3E4A52"], n=2, over=1.0)
        write(p, r, ("130", "120", "150", "110", "160", "130", "140", "120")[i], x - .44, .50, .34, "#F6D97A", .82, w=.17)
        fill(p, x - .50, .06, x + .30, .34, ["#C0432F" if i % 3 == 0 else "#4F87B4"], n=1, over=1.0)
        dot(p, x + .47, .50, .28, "#8CD07A" if i != 4 else "#E3694A")


@cell("vend_low", 256, 256)
def _(p, r, W):
    """贩卖机下半身的画：奶白底上一座山和樱花瓣。"""
    fill(p, 0, 0, 1, 1, ["#F4EBD8", "#EFE5CF"], n=7)
    dot(p, .74, .72, .22, "#E3694A")
    fuji(p, r, .48, .22, 1.02, .50, "#5B7FA6", "#FBF8EE", shade="#4C6E94")
    fill(p, 0, 0, 1, .24, ["#7FAE5C", "#8DB964"], n=4)
    q = np.stack([r.uniform(0, 1, 46), r.uniform(.02, .24, 46)], 1)
    at(p, q, .050, .034, ["#F0B9C8", "#F6D3DB", "#FBF3E6"], 0, "dab", da=1.0)
    at(p, r.uniform([0, .3], [1, 1], (18, 2)), .045, .026, ["#F0B9C8", "#F3C6D0"], 0, "leaf", da=1.5)


@cell("lens", 192, 64, "#20262A")
def _(p, r, W):
    """红绿灯的镜片：绿、黄、红，同心的菱纹。三只都画成亮着的样子，灭的由页面按实例色压暗。"""
    for i, (c, k) in enumerate((("#35C7A2", 1.0), ("#F2B63A", 1.0), ("#EE4A34", 1.0))):
        dot(p, i + .5, .5, 1.02, K.srgb(c) * k * .80)
        dot(p, i + .5, .5, .86, K.srgb(c) * k)
        for a in range(12):
            for q in (.18, .32):
                dot(p, i + .5 + q * cos(a * TAU / 12 + q * 9), .5 + q * sin(a * TAU / 12 + q * 9), .09, K.srgb(c) * k * 1.22)
        dot(p, i + .40, .62, .16, np.clip(K.srgb(c) * k * 1.6, 0, 1), .6, .7)


@cell("block", 64, 288)
def _(p, r, W):
    """电线杆上的街区牌。"""
    fill(p, 0, 0, W, 1, ["#2F5F94", "#35689E"], n=3, horiz=False)
    write(p, r, "青湾町", .035, .80, .150, "#F6F4E8", 1.10, True, w=.15)
    write(p, r, "二丁目", .055, .30, .115, "#F6F4E8", 1.10, True, w=.15)
    for y in (.012, .988):
        ln(p, 0, y, W, y, .012, "#F6F4E8")


@cell("poleads", 128, 320)
def _(p, r, W):
    """电线杆上裹的广告：山麓食堂，前面往右。"""
    fill(p, 0, 0, W, 1, ["#F3E3B4", "#EFDCA6"], n=8)
    fill(p, 0, 0, W, .17, ["#B5432F", "#BE4C38"], n=2)
    write(p, r, "山麓食堂", .11, .76, .175, "#8A3428", 1.10, True, w=.13)
    write(p, r, "→", .10, .035, .19, "#F7EFD9", w=.18)


@cell("chalk", 192, 256, "#35433F")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#35433F", "#3B4A45", "#303D39"], n=8)
    lay(p, r, 0, 0, W, 1, 26, (.2, .5), (.02, .08), ["#46564F", "#4B5B55"], brush="dry")
    write(p, r, "本日", .16, .80, .16, "#F2D98A", 1.2, w=.12)
    bowl_(p, r, W / 2, .66, .30, "#E58A6A", "#F3E3B4", "#EFEBDD")
    for k, (s, c, y) in enumerate((("うどん", "#F4F0E2", .40), ("そば", "#F2C4B8", .27), ("天丼", "#CFE3B4", .14))):
        write(p, r, s, .06, y, .095, c, .98, w=.12)
        write(p, r, ("350", "380", "600")[k], .47, y + .005, .080, "#F2D98A", .72, w=.14)


def lantern_(p, r, W, base, band, ink, text, h):
    """展开的灯笼纸：竹骨一圈圈，正面写字（左右各一遍，前后都看得见）。"""
    fill(p, 0, 0, W, 1, [base, K.srgb(base) * 1.05, K.srgb(base) * .96], n=10)
    for y in (.05, .95):
        fill(p, 0, y - .05, W, y + .05, [band], n=2, over=1.0)
    n = len(text)
    for x in (W * .25, W * .75):
        write(p, r, text, x - h / 2, .5 + (n / 2 - 1) * h * 1.12 + .02, h, ink, 1.12, True, w=.15)
    for k in range(1, 12):
        ln(p, 0, k / 12, W, k / 12, .010, K.srgb(base) * .72)
        ln(p, 0, k / 12 + .016, W, k / 12 + .016, .008, np.clip(K.srgb(base) * 1.22, 0, 1), "line")


@cell("lant_red", 256, 192)
def _(p, r, W):
    lantern_(p, r, W, "#C9402E", "#3A2C28", "#2A1F1C", "食堂", .32)


@cell("lant_tea", 256, 192)
def _(p, r, W):
    lantern_(p, r, W, "#F3E8CC", "#5E7F54", "#4A6A42", "茶", .46)


@cell("lant_fest", 256, 192)
def _(p, r, W):
    lantern_(p, r, W, "#F6ECD2", "#C9402E", "#B8382C", "祭", .46)
    for y in (.16, .84):
        fill(p, 0, y - .04, W, y + .04, ["#D9604A"], n=1, over=1.0)


@cell("open", 96, 160, "#C9A272")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#CDA675", "#C49A66"], n=5, horiz=False)
    write(p, r, "営業中", .17, .665, .26, "#3A2A20", 1.08, True, w=.13)


@cell("gacha", 256, 128)
def _(p, r, W):
    """扭蛋机：左半是透明罩里的一堆蛋，右半是上面的宣传卡。"""
    fill(p, 0, 0, 1, 1, ["#5E6A70", "#525E64"], n=6)
    q = [(x + .055 * (j % 2), y) for j, y in enumerate(np.arange(.07, .72, .115)) for x in np.arange(.05, 1.0, .125)]
    for x, y in q:
        c = ["#E3694A", "#F0C24E", "#5FA3B8", "#7FA85E", "#D98AB0", "#F3EAD2"][int(r.integers(6))]
        dot(p, x, y, .135, K.srgb(c) * .82)
        dot(p, x, y + .012, .115, c)
        dot(p, x - .02, y + .035, .04, "#FBF8EE")
    fill(p, 1, 0, 2, 1, ["#F3CF68", "#EFC657"], n=5)
    petals(p, r, 1.30, .60, .46, "#E3694A", "#FBF3E4")
    for k, c in enumerate(("#5FA3B8", "#7FA85E")):
        dot(p, 1.66 + .10 * k, .68 - .26 * k, .26, c)
        dot(p, 1.62 + .10 * k, .74 - .26 * k, .07, "#FBF8EE")
    write(p, r, "100円", 1.10, .08, .20, "#B8382C", .90, w=.16)


@cell("chonai", 320, 64)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#6B4C36", "#61442F"], n=3)
    write(p, r, "町内会", 1.30, .17, .66, "#F5EBD2", 1.20, w=.13)
    fuji(p, r, .62, .16, 1.0, .62, "#8FA9B8", "#F6F2E6", n=10)


@cell("produce", 384, 192)
def _(p, r, W):
    """箱子侧面贴的彩色商标：苹果、橘子、青菜。"""
    for i, (bg, c, leaf) in enumerate((("#3F6C82", "#D9583B", "#8FB057"), ("#2F6F5E", "#EFA03A", "#8FB057"), ("#E9DFC2", "#7FA24A", "#4F7F45"))):
        x0 = i * W / 3
        fill(p, x0, 0, x0 + W / 3, 1, [bg], n=6, over=1.02)
        dot(p, x0 + .33, .56, .48, "#F6EFDD")
        dot(p, x0 + .33, .54, .34, c)
        dot(p, x0 + .27, .61, .09, np.clip(K.srgb(c) * 1.3, 0, 1))
        at(p, [(x0 + .40, .74)], .17, .07, leaf, .6, "leaf")
        ln(p, x0 + .10, .18, x0 + .56, .18, .07, "#F6EFDD" if i < 2 else "#B5432F")


@cell("blank", 64, 64, "#FFFFFF")
def _(p, r, W):
    T.fill(p, 0, 0, W, 1, ["#FFFFFF", "#FBFBF9"], 5, over=1.3)


ATLAS, PAGE = {}, 2048


def pack():
    x = y = row = 0
    for n, (w, h, *_r) in sorted(CELLS.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
        if x + w > PAGE:
            x, y, row = 0, y + row, 0
        ATLAS[n] = (x, y, w, h)
        x, row = x + w, max(row, h)
    if y + row > PAGE:
        raise ValueError("图集放不下：需要 %d" % (y + row))
    return y + row


print("印刷品图集用到 %d / %d 行" % (pack(), PAGE), flush=True)
OLD_ATLAS = dict(R.ATLAS)


def tex_print():
    def paint():
        old = [R.pixels(im) for im in K.tex("TEX_M7_Room_Atlas")]
        pages = [np.ones((PAGE, PAGE, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = .5
        for i, (n, (x, y, w, h)) in enumerate(ATLAS.items()):
            base, fn = CELLS[n][2:]
            if fn is None:
                u, v = OLD_ATLAS[n][:2]
                src = [a[v:v + h, u:u + w] for a in old]
            else:
                src = R.painted("M8_" + n, (w, h), (w / h, 1.0), base, False, 1700 + i, lambda p: fn(p, np.random.default_rng(140 + i), w / h))
            for pg, a in zip(pages, src):
                pg[y:y + h, x:x + w] = a
        return R.store(PRE + "Print", pages)
    return K.tex(PRE + "Print", paint)


# ============================================================================ 贴图二：窗里的样子，4 × 4 格，一格一整扇
GC = {n: (i % 4, 3 - i // 4) for i, n in enumerate(("diner", "tea", "rice", "shop", "flower", "book", "lace", "drape", "shoji", "blind", "frost", "plant", "warm", "sage", "sky", "slats"))}


def _glass_cell(n, p, r):
    """一格画布 1 × 1。前几种是店里：后墙、货架、吊灯，都压暗压暖，退在真货后面。"""
    dark = ["#3F5F69", "#385660", "#4A6B74", "#33505A"]

    def room(wall, floor):
        fill(p, 0, .16, 1, 1, wall, n=9)
        fill(p, 0, 0, 1, .18, floor, n=4)
        ln(p, 0, .18, 1, .18, .020, K.srgb(wall[0]) * .62)
        p.strokes(16, (.3, .7), (.15, .4), [K.srgb(wall[0]) * .82, K.srgb(wall[0]) * 1.12], ang=(0, .4), brush="wash", alpha=.5)

    def shelf(y, x0, x1, pal, h=.11, w=(.030, .055), board="#4E3A2A"):
        x = x0
        fill(p, x0 - .02, y - .01, x1 + .02, y + h * 1.35, [K.srgb(board) * .75], n=3, over=1.0)
        while x < x1 - .02:
            q, hh = r.uniform(*w), h * r.uniform(.65, 1.1)
            c = K.srgb(pal[int(r.integers(len(pal)))])
            fill(p, x, y, min(x + q, x1), y + hh, [c, c * .94], n=2, horiz=False, over=1.02, dens=.3)
            ln(p, x + .006, y + .01, x + .006, y + hh * .92, .006, np.clip(c * 1.25, 0, 1), "leaf")
            x += q + .006
        ln(p, x0 - .02, y - .012, x1 + .02, y - .012, .022, board)
        ln(p, x0 - .02, y - .002, x1 + .02, y - .002, .006, K.srgb(board) * 1.6, "leaf")

    def lamp(x, y, d=.12):
        """吊灯：搪瓷伞罩、亮灯泡，周围一圈软光。"""
        ln(p, x, 1, x, y + d * .3, .006, "#2E2622")
        dot(p, x, y - d * .04, d * .46, "#FFE9B4", .8)
        for k in range(5):
            at(p, [(x, y + d * (.34 - k * .07))], d * (.30 + .24 * k), d * .10, ["#B8A47A" if k < 4 else "#8E7A54"], 0, da=0.0)

    def sheen(k=4, cols=("#8FB7BC", "#A9CCCD", "#7FA9B0"), a=.95):
        q = np.stack([r.uniform(.1, .9, k), r.uniform(.2, .8, k)], 1)
        p.strokes(k, (.30, .62), (.012, .050), list(cols), xy=q, ang=(a, .03), brush="flat", grain=.05, brk=(.6, .95))

    def folds(a, b, cols, top=1.0, bot=.02, k=9):
        w = (b - a) / k
        for i in range(k):
            x = a + (i + .5) * w
            c = K.srgb(cols[i % len(cols)])
            at(p, [(x, (top + bot) / 2)], (top - bot) * 1.06, w * 1.35, [c], pi / 2, da=.006, grain=.04)
            at(p, [(x - w * .20, (top + bot) / 2)], (top - bot) * .96, w * .26, [np.clip(c * 1.10, 0, 1)], pi / 2, "dry", da=.008)
            at(p, [(x + w * .42, (top + bot) / 2)], (top - bot) * 1.0, w * .24, [c * .74], pi / 2, "flat", da=.006)

    def night():
        fill(p, 0, 0, 1, 1, dark, n=9, jit=.03)
        p.strokes(14, (.3, .8), (.2, .5), dark, ang=(1.2, .4), brush="wash", alpha=.7)
    if n == "diner":
        room(["#9A7650", "#A57F57", "#8D6B49"], ["#4A382C", "#54402F"])
        for x in np.arange(.04, 1, .085):
            ln(p, x, .18, x, 1, .008, "#6E4F36", "line")
        shelf(.60, .08, .60, ["#E9E4D6", "#C9543A", "#38557A", "#D9C9A0", "#7E9C5A"], .08, (.035, .06))
        for i, (t_, k_) in enumerate((("うどん", 0), ("そば", 1), ("天丼", 0), ("定食", 0), ("玉丼", 1), ("酒", 0))):          # 墙上的品名木札
            x = .06 + i * .096
            fill(p, x, .73, x + .074, .95, ["#E9D9B0", "#E3D0A2"], n=2, horiz=False, over=1.0, dens=.2)
            write(p, r, t_, x + .010, .885, .054, ("#4A332A", "#B0392C")[k_], 1.08, True, w=.15)
        fill(p, .68, .40, .98, .92, ["#3F5A78", "#466381", "#395370"], n=5, horiz=False)      # 通厨房的暖帘
        for x in (.78, .88):
            ln(p, x, .40, x, .80, .008, "#22303F")
        fuji(p, r, .83, .50, .24, .13, "#D9D6C8", "#F1ECDC", n=10)
        fill(p, .68, .18, .98, .40, ["#5A4030"], n=3)
        fill(p, 0, .20, .64, .30, ["#C9A070", "#D0A878"], n=3)                                 # 台面
        fill(p, 0, .06, .64, .20, ["#6A4A34", "#5E422E"], n=5, horiz=False)
        for x in (.10, .28, .46):
            dot(p, x, .115, .12, "#B5432F", .5)
            ln(p, x, .11, x, .0, .014, "#8E9494")
        for x in (.18, .50, .84):
            lamp(x, .80 if x != .50 else .84)
    elif n in ("tea", "rice", "shop", "flower", "book"):
        wall = dict(tea=["#8A7350", "#94805A", "#7C6646"], rice=["#9A7F58", "#A58A62", "#8C724E"], shop=["#A98F67", "#B49A70", "#9C8460"], flower=["#A3967C", "#B0A388", "#94886E"], book=["#8A6848", "#7C5C3E", "#966F4C"])[n]
        room(wall, ["#5A4635", "#634E3B"])
        pal = dict(tea=["#2F6F5E", "#B5432F", "#D9A441", "#3F5A78", "#7E9C5A", "#E8DFC8"], rice=["#E3D3AC", "#EDE3CC", "#C9A36C", "#D9C79A", "#B5523C"], shop=["#C9583F", "#E3B24C", "#5C8F86", "#E8DFC8", "#7E9C5A", "#D98C5F", "#54788C"],
                   flower=["#6E8F5A", "#5E7F4C", "#87A56C", "#B9704E", "#8FA3A5"], book=["#B5523C", "#3F6C82", "#E3B24C", "#5C7F5A", "#EDE3CC", "#7A4A5E", "#C98A5A", "#4B5A78"])[n]
        w = (.016, .034) if n == "book" else (.030, .056)
        for y in (.24, .42, .60, .78):
            if n == "flower" and y > .5:
                continue
            for a, b in ((.05, .46), (.54, .95)):
                shelf(y, a, b, pal, .12 if n != "rice" else .10, w if n != "rice" else (.07, .12))
        for x in (.03, .50, .97):
            ln(p, x, .16, x, .95, .022, "#4E3A2A")
        if n == "flower":
            for k in range(70):
                x, y = r.uniform(.05, .95), r.uniform(.30, .98)
                at(p, [(x, y)], .09, .034, ["#6E8F52", "#5B7F48", "#86A562"], r.uniform(0, 6), "leaf")
            for k in range(22):
                petals(p, r, r.uniform(.06, .94), r.uniform(.34, .72), r.uniform(.045, .075), ["#E8A0AE", "#F6EFE0", "#F0C75E", "#C986B0", "#E2705C"][k % 5])
        for x in (.27, .73):
            lamp(x, .90, .13)
    elif n == "lace":
        night()
        for a, b in ((.02, .48), (.52, .98)):
            folds(a, b, ["#D5DBD6", "#C2CCC9", "#DEE2DB", "#CBD3CF"], k=9)
        q = np.stack([r.uniform(0, 1, 240), r.uniform(.03, .22, 240)], 1)
        at(p, q, .022, .012, ["#F2F4EE", "#AEBDBE"], 0, "leaf", da=1.2)
        sheen(3)
    elif n == "drape":
        night()
        at(p, r.uniform([.3, .04], [.7, .4], (16, 2)), .16, .05, ["#54707A", "#6C8A92", "#2E454E"], 0, "flat")
        sheen(5)
        folds(.0, .26, ["#DCCBA6", "#C9B68F", "#E4D6B5"], k=5)
        folds(.74, 1.0, ["#DCCBA6", "#C9B68F", "#E4D6B5"], k=5)
        for x in (.12, .88):
            ln(p, x - .12, .42, x + .12, .42, .030, "#B5523C")
    elif n == "shoji":
        fill(p, 0, 0, 1, 1, ["#E9E3D0", "#E3DCC8", "#EEE9D9"], n=9)
        p.strokes(26, (.2, .5), (.1, .3), ["#F3EEDF", "#DAD2BC"], ang=(.2, .6), brush="wash", alpha=.6)
        p.strokes(120, (.02, .07), (.002, .004), ["#CFC4A8", "#F9F5EA"], ang=(.3, 1.2), brush="line")
        fill(p, .60, .40, .74, .60, ["#F6F2E6"], n=3)                                          # 补过的一格
    elif n == "blind":
        night()
        sheen(4)
        for i in range(24):
            y = .985 - i * .026
            ln(p, 0, y, 1, y + .002, .020, ("#D8D6CB", "#CFCDC2", "#DEDCD2")[i % 3])
            ln(p, 0, y - .011, 1, y - .009, .004, "#9A988C")
        for x in (.2, .8):
            ln(p, x, .36, x, 1, .006, "#8E8C82", "line")
    elif n == "frost":
        fill(p, 0, 0, 1, 1, ["#AFC6C5", "#A4BDBE", "#BCD0CC", "#B3C7C1"], n=16, horiz=False, jit=.02)
        p.strokes(500, (.02, .05), (.010, .022), ["#BFD2CE", "#9DB8B9", "#CADAD5", "#A9C1C0"], ang=(0, 2), brush="dab", brk=(.1, .9))
        p.strokes(10, (.3, .7), (.02, .05), ["#CFE0DB", "#C4D8D4"], ang=(pi / 2, .05), brush="dry")
        at(p, [(.24, .12), (.38, .15), (.60, .11)], .16, .07, ["#7F9DA6", "#B98A78", "#8FA98C"], pi / 2, "wash")
    elif n == "plant":
        night()
        sheen(5)
        for q, h in ((.16, .42), (.38, .26), (.64, .52), (.85, .30)):
            m = 34
            at(p, np.stack([q + r.normal(0, .05, m), .14 + r.uniform(0, h, m)], 1), .11, .042, ["#5E8A52", "#4C7647", "#79A05B", "#8DB268"], 1.2, "leaf", da=.7)
            fill(p, q - .055, .01, q + .055, .13, [["#B9704E", "#C98A62", "#8F9A92"][int(r.integers(3))]], n=2, dens=.3)
        folds(.0, .10, ["#DCCBA6", "#C9B68F"], k=2)
    elif n in ("warm", "sage"):
        cols = ["#DDB98A", "#CFA777", "#E6C79C"] if n == "warm" else ["#A9B892", "#98A982", "#B7C4A1"]
        night()
        folds(.01, .50, cols, k=8)
        folds(.50, .99 if n == "warm" else .82, cols, k=8 if n == "warm" else 5)
        for x in np.arange(.06, .98, .12):
            for y in (.14, .20):
                dot(p, x, y, .020, K.srgb(cols[2]) * 1.05)
    elif n == "sky":
        night()
        for y, c in ((.80, "#7FA9B4"), (.62, "#6C97A4"), (.46, "#5C8593")):
            cloudband(p, r, 0, 1, y, .10, c, 4)
        sheen(8, ("#8FB7BC", "#6E98A2", "#B4D4D3"))
    elif n == "slats":
        room(["#A98560", "#B08D67", "#9C7A56"], ["#5A4635"])
        shelf(.52, .10, .90, ["#C9583F", "#E3B24C", "#E8DFC8", "#7E9C5A", "#54788C"], .10)
        fill(p, 0, .18, 1, .34, ["#C9A070", "#BE9463"], n=3)
        for x in (.28, .72):
            lamp(x, .84, .15)


def tex_glass():
    def paint():
        pages = [np.ones((2048, 2048, 4), np.float32) for _ in range(2)]
        for i, (n, (cx, cy)) in enumerate(GC.items()):
            for pg, a in zip(pages, R.painted("M8_G_" + n, (512, 512), (1.0, 1.0), "#3F5F69", False, 1900 + i, lambda p: _glass_cell(n, p, np.random.default_rng(240 + i)))):
                pg[cy * 512:cy * 512 + 512, cx * 512:cx * 512 + 512] = a
        return R.store(PRE + "Glass", pages)
    return K.tex(PRE + "Glass", paint)


def tex_kawara():
    """瓦面：一格 0.9 m。烧出来的灰一片暖一片冷，顺水的长笔，窑变的亮斑，几点白藓。颜色由顶点色乘。"""
    def paint():
        p = K.Painter(PRE + "Kawara", 1024, .9, "#B4B3AF", seed=811)
        t = ["#BDBCB7", "#B4B3AF", "#A9A9A7", "#B9B5AC", "#ACAFB2"]
        up = pi / 2
        p.strokes(90, (.25, .6), (.12, .32), t, ang=(up, .5), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(300, (.10, .32), (.018, .052), t, ang=(up, .12), brush="dry", grain=.09, jit=.014, brk=(.1, .9))
        p.strokes(130, (.05, .18), (.008, .020), ["#C9C8C2", "#9A9A99", "#C4BFB3", "#A2A6A9"], ang=(up, .10), brush="leaf", brk=(.05, .95))
        p.strokes(40, (.06, .20), (.005, .010), ["#DAD9D2", "#D2CFC6"], ang=(up, .08), brush="leaf", brk=(.8, 1))
        p.strokes(60, (.03, .12), (.003, .006), ["#7F8080", "#87857F"], ang=(up, .3), brush="line", brk=(0, .2))
        p.strokes(80, (.008, .022), (.007, .016), ["#C8CBB4", "#D3D3C4", "#8A8B87"], ang=(0, 2), brush="dab", brk=(.1, .9))
        return p.render()
    return K.tex(PRE + "Kawara", paint)


# ============================================================================ 材质：两包合用这 16 种，另加红绿灯三只灯头各一种
class Mats(T.Mats):
    SIG = "float sigOn = smoothstep(.30, .90, diffuseColor.r); c = mix(c, base * (1.10 + .35 * wbNight), max(sigOn * .82, wbNight * .92));"      # 页面把灭的那两只实例色压到 .16；亮的白天也自己发光
    GOODS = "c = mix(c, base * vec3(1.22, 1.02, .76), wbNight * .82);"                       # 橱窗里的货：夜里被店里的灯照着

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        glass, prints, glaze = tex_glass(), tex_print(), K.tex("TEX_M7_Room_Glaze")
        one, SELF = np.ones(3), dict(tail=T.Mats.SELF)
        for k, (c, b), span, web, flat in (
                ("tile", tex_kawara(), .9, {}, 0), ("wall", K.tex("TEX_M4_Cottage_Plaster"), 2.4, {}, 0), ("stone", K.tex("TEX_M4_Stone"), 1.6, {}, 0), ("wood", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}, 0),
                ("paint", glaze, 1.0, {}, 0), ("goods", glaze, 1.0, dict(tail=self.GOODS), 0), ("metal", K.tex("TEX_M7_Room_Metal"), .8, {}, 0), ("cloth", K.tex("TEX_M4_Stonehouse_Cloth"), 2.0, dict(side="double"), 0),
                ("glass", glass, 1.0, dict(glow=1, glowColor="#FFC873"), 1), ("pane", glass, 1.0, {}, 1), ("sign", K.tex("TEX_M5_Town_Sign"), 4.0, SELF, 1), ("sign2", K.tex("TEX_M5_More_Sign"), 4.0, SELF, 1),
                ("print", prints, 1.0, dict(side="double"), 1), ("lit", prints, 1.0, SELF, 1)):
            self.put(k, K.mat_paint("MAT_M8_Shop_" + k.capitalize(), c, b, span), one if flat else K.mean_hex(c), web)
        self.put("plant", K.mat_plant("MAT_M8_Shop_Plant"), one, dict(body="if (!gl_FrontFacing) N = -N;"))
        old = bpy.data.materials.get("MAT_M8_Snow")
        if old:
            bpy.data.materials.remove(old)
        self.put("snow", K.mat_flat("MAT_M8_Snow", "#F3F6FA"), one)
        for k in ("SigR", "SigY", "SigG"):                                                    # 名字里的 SigR / SigY / SigG 是页面切换红绿灯的依据
            self.put(k, K.mat_paint("MAT_M8_Shop_" + k, *prints, 1.0), one, dict(tail=self.SIG))
        for a, b in (("trim", "paint"), ("atlas", "print"), ("signcloth", "print"), ("lamp", "lit"), ("signlit", "sign"), ("dark", "wood"), ("weave", "cloth"), ("straw", "cloth"), ("corr", "metal")):      # 旧脚本的小件按这些名字取材质
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


T.LIT = ("glass", "pane", "sign", "sign2", "lit", "goods", "SigR", "SigY", "SigG")
R.ATLAS, R.PAGE = ATLAS, PAGE
cuv = R.cuv
CONC, GALV, IRON, BRASS, RUST, CREAM = "#BDB7A8", "#A9ADAB", "#4B4A4B", "#C2A05C", "#9A5F3E", "#EFE6D0"
LEAF = ("#79A552", "#8DB860", "#668F48", "#9CC06A")
rot = K.rot


TALLY = {}


def tallied(fn):
    """调试用：M8_TALLY=1 时统计每个部件用了多少三角。"""
    def go(a, *p, **k):
        t0 = a.tris
        out = fn(a, *p, **k)
        TALLY[fn.__name__] = TALLY.get(fn.__name__, 0) + a.tris - t0
        return out
    return go if os.environ.get("M8_TALLY") else fn


class Asm(R.Asm):
    """remap：临时把某种材质换成另一种（橱窗里的货改用会亮的那种）；cull：背朝里的面不要，省面数。"""

    def __init__(self, name, seed):
        super().__init__(name, seed)
        self.remap, self.cull = {}, False

    def put(self, p, mat="paint", col="#FFFFFF", j=0.02, **k):
        mat = self.remap.get(mat, mat)
        if mat == "plant":
            p.uv = np.zeros((sum(map(len, p.F)), 2))
        elif p.uv is None:
            p.box_uv(self.rng)
        if self.cull:
            Rm, keep, at_ = self.st[-1][0], [], 0
            uv, F, w = [], [], []
            for f, ww in zip(p.F, p.wear):
                q = p.V[list(f)]
                n = Rm @ np.cross(q, np.roll(q, -1, 0)).sum(0)
                if n[1] < .25 * np.linalg.norm(n) + 1e-12:
                    F.append(f), w.append(ww), uv.append(p.uv[at_:at_ + len(f)])
                at_ += len(f)
            if not F:
                return self
            p = K.Piece(p.V, F, w, np.concatenate(uv))
        return T.Asm.put(self, p, mat, col, j, **k)

    @contextmanager
    def goods(self):
        self.remap, self.cull = dict(paint="goods", metal="goods", wood="goods"), True
        try:
            yield self
        finally:
            self.remap, self.cull = {}, False


def lerp(a, b, t):
    return a + (b - a) * t


def tint(mat, col):
    """目标色 → 这种材质上的线性倍率。"""
    return K.tint_of(col, M.base[mat])


def noise(x, y, f, s):
    return K.perlin(np.asarray(x, float) * f, np.asarray(y, float) * f, s)


def hexk(col, k):
    """十六进制颜色按明度倍率调。"""
    return np.clip(K.srgb(col) * k, 0, 1)


def mixc(a, b, t):
    return K.srgb(a) * (1 - t) + K.srgb(b) * t


# ============================================================================ 墙：抹灰、雨痕、剥落、木板
def plaster(a, L, z0, z1, col, holes=(), step=.56, mat="wall", x0=0.0, damp=.20, soot=.14, seed=0, bump=.008, top=None, zpts=()):
    """抹灰墙：网格上有起伏和大块深浅，墙脚返潮，檐下发暗。holes = [(x, z, w, h)]。top(x) 给山墙的上沿。"""
    H = [(h[0], h[0] + h[2], h[1], h[1] + h[3]) for h in holes]
    xs = T.cuts(x0, L, step, [v for h in H for v in h[:2]])
    zs = T.cuts(z0, z1, step, [v for h in H for v in h[2:]] + ([z0 + .28] if damp else []) + list(zpts))
    n = len(xs)
    X_, Z = np.meshgrid(xs, zs)
    x, z = X_.ravel(), Z.ravel()
    if top is not None:                                                                     # 山墙：整片往上压成三角
        z = z0 + (z - z0) / (z1 - z0) * (top(x) - z0)
    F = []
    for j in range(len(zs) - 1):
        for i in range(n - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in H):
                F.append((j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i))
    s = 17 + seed * 13 + int(a.rng.integers(1000))
    edge = lambda q, vals: np.min(np.abs(q[:, None] - np.array(vals)[None, :]), 1) < 1e-3
    fix = edge(x, [x0, L] + [v for h in H for v in h[:2]]) | edge(z, [z0, z1] + [v for h in H for v in h[2:]])
    y = np.where(fix, 0, bump * noise(x, z, 1.3, s))
    big, mid = noise(x, z, .55, s + 1), noise(x, z, 1.7, s + 2)
    k = 1 + .11 * big + .07 * mid + a.rng.normal(0, .012, len(x))
    k -= damp * np.clip(1 - (z - z0 - .10 * mid) / .50, 0, 1)
    if top is None:
        k -= soot * np.clip(1 - (z1 - z) / .45, 0, 1)
    k = k[:, None] * np.stack([1 + .035 * mid, np.ones(len(x)), 1 - .05 * mid - .06 * np.clip(1 - (z - z0) / .5, 0, 1)], 1)
    V = np.stack([x, y, z], 1)
    use = np.unique([i for f in F for i in f])
    mp = np.full(len(V), -1)
    mp[use] = np.arange(len(use))
    p = K.Piece(V[use], [tuple(int(mp[i]) for i in f) for f in F]).box_uv(a.rng)
    a.put(p, mat, col, 0, k=k[use], occ=np.where(fix[use], .30, .55), smooth=True)


def streak(a, x, z, w, h, col, k=.72, mat="wall", y=-.006, tint=(1.0, .97, .90)):
    """往下淌的雨痕：上沿深，越往下越窄越淡，最后和墙色一样。"""
    r = a.rng
    n = 4
    t = np.linspace(0, 1, n)
    ww = w / 2 * (1 - .75 * t ** 1.3) * r.uniform(.85, 1.1, n)
    cx = x + r.normal(0, .010, n)
    V = np.concatenate([np.stack([cx - ww, np.full(n, y), z - h * t], 1), np.stack([cx + ww, np.full(n, y), z - h * t], 1)])
    kk = np.tile(k + (1 - k) * t ** 1.2, 2)[:, None]
    a.put(K.Piece(V, [(i + 1, n + i + 1, n + i, i) for i in range(n - 1)]).box_uv(r), mat, col, 0, k=kk * (np.array(tint) * (1 - kk) + kk), occ=.3)


def flake(a, x, z, rx, rz, wallc, under="#A9855E", mat="wall", lath=False):
    """灰皮剥落：翘起一圈灰皮的断口，里面露出底层的草泥（lath 时还露几根竹条）。"""
    r, n = a.rng, 15 if lath else 12
    t = np.arange(n) * TAU / n
    q = 1 + .20 * np.sin(2 * t + r.uniform(0, 6)) + .13 * np.sin(5 * t + r.uniform(0, 6)) + r.normal(0, .09, n)       # 断口进进出出，不能是个多边形
    P = lambda f, y: np.stack([x + rx * q * f * np.cos(t), np.full(n, y), z + rz * q * f * np.sin(t)], 1)
    V = np.concatenate([P(1.20, 0.0), P(1.02, -.016), P(.95, -.004)])
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(2) for i in range(n)]
    k = np.repeat([.98, 1.08, .62], n)
    a.put(K.Piece(V, F, np.repeat([0, .3], n)).box_uv(r), mat, wallc, 0, k=k, occ=.4)
    c = np.array([[x, -.0045, z]])
    a.put(K.Piece(np.concatenate([P(.97, -.0045), c]), [(i, (i + 1) % n, n) for i in range(n)]).box_uv(r), mat, under, .03, k=np.r_[np.full(n, .86), 1.06], occ=.5)
    if lath:
        for u in np.arange(-.6, .7, .3):
            w = rx * math.sqrt(1 - u * u) * .82
            a.bar((x - w, -.008, z + u * rz), (x + w * r.uniform(.6, 1), -.008, z + u * rz + r.normal(0, .006)), .012, .010, "#C9A66C", "wood", caps=False)


def patch(a, x, z, w, h, col, mat="wall", y=-.007):
    """后补的一块灰：方方的，抹痕和周围不一样。"""
    r = a.rng
    n = 10
    t = np.arange(n) * TAU / n + .3
    sq = lambda v: np.sign(v) * np.abs(v) ** .45
    V = np.stack([x + w / 2 * sq(np.cos(t)) * r.uniform(.9, 1.08, n), np.full(n, y), z + h / 2 * sq(np.sin(t)) * r.uniform(.88, 1.1, n)], 1)
    O = V + np.stack([.016 * np.cos(t), np.full(n, -y), .016 * np.sin(t)], 1)
    a.put(K.Piece(np.concatenate([V, O]), [tuple(range(n))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [0] + [.4] * n).box_uv(r), mat, col, .02, k=np.r_[r.uniform(.95, 1.05, n), np.full(n, .88)], occ=.3)


def crack(a, pts, w=.007, col="#7D6B54", y=-.005):
    P = np.array(pts, float)
    d = unit(np.gradient(P, axis=0))
    o = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2 * np.linspace(1, .3, len(P)))[:, None]
    V = np.concatenate([np.insert(P + o, 1, y, 1), np.insert(P - o, 1, y, 1)])
    n = len(P)
    p = K.Piece(V, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)])
    q = V[list(p.F[0])]
    if np.cross(q[1] - q[0], q[2] - q[0])[1] > 0:
        p.F = [f[::-1] for f in p.F]
    a.put(p.box_uv(a.rng), "wall", col, 0, occ=.2)


def cut(seg, holes, a0, a1, axis=0):
    """一段 [u, v] 减去若干洞。holes = [(lo, hi)]。"""
    for lo, hi in holes:
        seg = [s for u, v in seg for s in ((u, min(v, lo)), (max(u, hi), v)) if s[1] - s[0] > .03]
    return seg


def clap(a, L, z0, z1, col, holes=(), step=.155, x0=0.0, batten=.455, mat="wood", bcol=None, dirt=.25, tone=.10, old=.06, piece=.55):
    """押缘下见板：一块块搭接的横板，长短错开、深浅不一，外面钉竖压条。holes = [(x, z, w, h)]。"""
    r = a.rng
    n = max(1, int(round((z1 - z0) / step)))
    hh = (z1 - z0) / n
    for j in range(n):
        p, q = z0 + j * hh, z0 + (j + 1) * hh
        seg = cut([(x0, L)], [(h[0], h[0] + h[2]) for h in holes if h[1] < (p + q) / 2 < h[1] + h[3]], x0, L)
        for u, v in seg:
            s = u
            while s < v - .01:
                e = min(v, s + r.uniform(.9, 2.0))
                e = v if v - e < .35 else e
                m = max(1, int((e - s) / piece))
                t = np.linspace(s + .002, e - .002, m + 1)
                o, d = r.normal(0, .003, m + 1), r.normal(0, .0025, m + 1)
                V = np.concatenate([np.stack([t, -.036 + o, p - .010 + d], 1), np.stack([t, 0 * t - .010, 0 * t + q + .004], 1), np.stack([t, 0 * t - .006, p - .008 + d], 1)])
                c = m + 1
                F = [f for i in range(m) for f in ((i, i + 1, c + i + 1, c + i), (2 * c + i, 2 * c + i + 1, i + 1, i))]
                uv = np.array([(V[i][0] + j * .73, V[i][2] * 1.2 + j * .31) for f in F for i in f])
                base = hexk(col, 1 + r.normal(0, tone))
                if r.random() < old:                                                         # 换过的新板、晒灰的旧板
                    base = mixc(base, ("#CDB28A", "#9A948A")[int(r.integers(2))], .45)
                k = np.concatenate([np.full(c, 1.03), np.full(c, .84), np.full(c, .55)]) * (1 - dirt * np.clip(1 - (V[:, 2] - z0) / .30, 0, 1))
                a.put(K.Piece(V, F, np.tile([0.0, .75], m), uv), mat, base, .02, k=k, occ=.40)
                s = e
    if batten:
        nb = max(1, int(round((L - x0) / batten)))
        for i in range(nb + 1):
            x = lerp(x0 + .02, L - .02, i / nb)
            for u, v in cut([(z0, z1)], [(h[1], h[1] + h[3]) for h in holes if h[0] - .01 < x < h[0] + h[2] + .01], z0, z1):
                a.b(x - .015, x + .015, -.052, -.030, u, v, hexk(col, .86) if bcol is None else bcol, mat, "ktb", .05, .5, occ=.4)


def planks_v(a, L, z0, z1, col, holes=(), step=.24, x0=0.0, mat="wood", batten=True, tone=.09, y=0.0, dirt=.2):
    """竖板墙：一块块立板，缝上压细条。"""
    r = a.rng
    x = x0
    while x < L - .02:
        w = min(step * r.uniform(.82, 1.2), L - x)
        w = L - x if L - x - w < .08 else w
        stop = [q for h in holes for q in (h[0], h[0] + h[2]) if x + .02 < q < x + w + .02]
        w = min(stop) - x if stop else w
        c = hexk(col, 1 + r.normal(0, tone))
        for p, q in cut([(z0, z1)], [(h[1], h[1] + h[3]) for h in holes if h[0] < x + w / 2 < h[0] + h[2]], z0, z1):
            d = r.uniform(.014, .026)
            zz = T.cuts(p, q, 1.2, [z0 + .3])
            m = len(zz)
            V = np.concatenate([np.stack([np.full(m, x + .004), np.full(m, y - d), zz], 1), np.stack([np.full(m, x + w - .004), np.full(m, y - d + r.normal(0, .004)), zz], 1)])
            F = [(i, m + i, m + i + 1, i + 1) for i in range(m - 1)]
            uv = np.array([(V[i][2] * (.55 if mat == "paint" else 1) + x * 3.1, V[i][0] + x * .7) for f in F for i in f])
            k = np.tile(1 - dirt * np.clip(1 - (zz - z0) / .4, 0, 1), 2)
            a.put(K.Piece(V, F, None, uv), mat, c, 0, k=k, occ=.45)
            if batten:
                a.b(x + w - .017, x + w + .017, y - d - .016, y - .006, p, q, c * .90, mat, "ktb", .04, .5, occ=.4)
        x += w


def strip(a, p0, p1, w, t, col, mat="wood", bev=.006, segs=2, j=.03, y=0.0, **k):
    """贴在墙上的木料（柱、梁、压条）：正面、两道倒角、两个侧面，微微弯。p = (x, z)，t 是凸出墙面多少。"""
    r = a.rng
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = unit(p1 - p0)
    s = np.array([d[1], -d[0]])
    L = float(np.linalg.norm(p1 - p0))
    V = []
    for i in range(segs + 1):
        c = lerp(p0, p1, i / segs) + s * r.normal(0, .003)
        dy = r.normal(0, .0015)
        for q, yy in ((-w / 2, 0), (-w / 2, -t + bev), (-w / 2 + bev, -t), (w / 2 - bev, -t), (w / 2, -t + bev), (w / 2, 0)):
            V.append((c[0] + s[0] * q, y + yy + (dy if yy else 0), c[1] + s[1] * q))
    F = [(i * 6 + g, i * 6 + g + 1, i * 6 + g + 7, i * 6 + g + 6) for i in range(segs) for g in range(5)]
    P = np.array(V)
    n = np.cross(P[F[2][1]] - P[F[2][0]], P[F[2][2]] - P[F[2][0]])
    F = F if n[1] < 0 else [f[::-1] for f in F]
    acc = np.r_[0, np.cumsum([t, bev * 1.4, w - 2 * bev, bev * 1.4, t])]
    o = r.uniform(0, 7, 2)
    uv = np.array([(o[0] + (i // 6) * L / segs, o[1] + acc[i % 6]) for f in F for i in f])
    a.put(K.Piece(P, F, [.1, .8, 0, .8, .1] * segs, uv), mat, col, j, **{"occ": .5, **k})


def rects(x0, x1, z0, z1, holes):
    """把墙面拆成躲开洞口的若干矩形。"""
    xs = sorted({x0, x1, *[min(max(v, x0), x1) for h in holes for v in (h[0], h[0] + h[2])]})
    out = []
    for u, v in zip(xs[:-1], xs[1:]):
        if v - u > .01:
            out += [(u, v, p, q) for p, q in cut([(z0, z1)], [(h[1], h[1] + h[3]) for h in holes if h[0] < (u + v) / 2 < h[0] + h[2]], z0, z1)]
    return out


def clip(P, x0, x1, z0, z1):
    """凸多边形裁到矩形里。点为 (x, z, d)。"""
    for ax, lim, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for p, q in zip(P, P[1:] + P[:1]):
            a_, b_ = s * (p[ax] - lim), s * (q[ax] - lim)
            if a_ >= 0:
                out.append(p)
            if a_ * b_ < 0:
                t = a_ / (a_ - b_)
                out.append(tuple(p[i] + (q[i] - p[i]) * t for i in range(3)))
        P = out
        if len(P) < 3:
            return []
    return P


def copper(a, x0, x1, z0, z1, col, holes=(), kind="diamond", w=.36, h=.30, mat="metal", brown=.25, y=0.0, tone=.10):
    """铜板立面：菱形或横条的薄板，一片搭一片，边上翘起一点；铜绿深浅不一，零星还是没变绿的褐色。"""
    r = a.rng
    for u, v, p, q in rects(x0, x1, z0, z1, holes):
        if kind == "diamond":
            for j in range(int((p - z0) / h * 2) - 2, int((q - z0) / h * 2) + 2):
                for i in range(int((u - x0) / w) - 1, int((v - x0) / w) + 2):
                    cx, cz = x0 + (i + .5 * (j % 2)) * w, z0 + j * h / 2
                    P = clip([(cx, cz - h / 2, -.020), (cx + w / 2, cz, -.012), (cx, cz + h / 2, -.002), (cx - w / 2, cz, -.012)], u, v, p, q)
                    if not P:
                        continue
                    seed = (i * 7349 + j * 9151) % 997 / 997
                    c = hexk(col, 1 + (seed - .5) * 2 * tone)
                    if (seed * 13.7) % 1 < brown:
                        c = mixc(c, "#8A6248", .15 + .25 * ((seed * 5.3) % 1))
                    n = len(P)
                    V = [(px, y + d, pz) for px, pz, d in P]
                    low = [i_ for i_ in range(n) if (P[i_][1] + P[(i_ + 1) % n][1]) / 2 < cz - .01 and abs(P[i_][1] - P[(i_ + 1) % n][1]) > 1e-4]
                    F, we = [tuple(range(n))], [0.0]
                    for e in low:                                                              # 下面两条边翻出厚度
                        b = len(V)
                        g = (e + 1) % n
                        V += [(V[e][0], y, V[e][2] + .004), (V[g][0], y, V[g][2] + .004)]
                        F.append((b, b + 1, g, e))
                        we.append(.7)
                    a.put(turnuv(K.Piece(V, F, we).box_uv(r)), mat, c, .01, occ=.35)
        else:
            n = max(1, int(round((q - p) / h)))
            for j in range(n):
                lo, hi = p + j * (q - p) / n, p + (j + 1) * (q - p) / n
                s = u - (r.uniform(.2, .8) * w if v - u > w else 0)
                while s < v - .01:
                    e = min(v, s + w)
                    b = max(s, u)
                    if e - b > .02:
                        c = hexk(col, 1 + r.normal(0, tone))
                        c = mixc(c, "#8A6248", r.uniform(.2, .55)) if r.random() < brown else c
                        V = [(b + .003, y - .014, lo), (e - .003, y - .014, lo), (e - .003, y - .003, hi + .003), (b + .003, y - .003, hi + .003), (b, y, lo), (e, y, lo)]
                        a.put(K.Piece(V, [(0, 1, 2, 3), (4, 5, 1, 0)], [0, .7]).box_uv(r), mat, c, .01, k=[1.04, 1.04, .90, .90, .5, .5], occ=.35)
                    s += w


def bricks(a, x0, x1, z0, z1, cols, holes=(), w=.21, h=.085, gap=.008, mat="paint", d=.012, grout="#9A9488", shine=.5):
    """贴面小砖：一块块真的凸出来，缝里是灰浆。"""
    r = a.rng
    for u, v, p, q in rects(x0, x1, z0, z1, holes):
        a.put(T.quad((u, -.001, p), (v, -.001, p), (v, -.001, q), (u, -.001, q)).box_uv(r), "stone", grout, 0, occ=.3)
        for j in range(int((p - z0) / h) - 1, int((q - z0) / h) + 1):
            for i in range(int((u - x0) / w) - 1, int((v - x0) / w) + 1):
                s, e = x0 + (i + .5 * (j % 2)) * w, z0 + j * h
                b, c, lo, hi = max(s + gap / 2, u), min(s + w - gap / 2, v), max(e + gap / 2, p), min(e + h - gap / 2, q)
                if c - b < .015 or hi - lo < .015:
                    continue
                m = min(.006, (c - b) / 4, (hi - lo) / 4)
                V = [(b, 0, lo), (c, 0, lo), (c, 0, hi), (b, 0, hi), (b + m, -d, lo + m), (c - m, -d, lo + m), (c - m, -d, hi - m), (b + m, -d, hi - m)]
                col = cols[(i * 31 + j * 17 + (i * j) % 5) % len(cols)]
                a.put(K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)], [0, .5, .8]).box_uv(r), mat, col, .05, occ=.25)


# ============================================================================ 瓦顶
KP = KP4 = np.array([(0.0, .014), (.15, .060), (.40, .006), (1.0, .012)])                   # 栈瓦的波形：左边一道瓦垄，右边是瓦谷
KP3 = np.array([(0.0, .012), (.20, .058), (1.0, .010)])


def kawara(a, o, u, up, W, S, col, pitch=.30, e=.334, th=.044, odd=.05, seed=0, moss=.5, lite=False):
    """一片片的栈瓦：每片自己的深浅、歪斜和高低，前沿有厚度。行距、列距和旧版贴图里画的一致。"""
    r, u, up, o = np.random.default_rng(4000 + seed), unit(A3(*u)), unit(A3(*up)), A3(*o)
    n = np.cross(u, up)
    nc, rows = int(round(W / pitch)), int(math.ceil(S / e - .05))
    KP = KP3 if lite else KP4
    w, m = W / nc, len(KP)
    pal = [K.srgb(c) for c in (hexk(col, 1.0), hexk(col, 1.10), hexk(col, .90), mixc(col, "#B9A48C", .22), mixc(col, "#5F6D7A", .22), mixc(col, "#C98F6E", .16))]
    V, F, uv, k, we, C = [], [], [], [], [], []
    f = r.uniform(0, 6, 3)
    for j in range(rows):
        q0, q1 = j * e, min((j + 1) * e + .015, S)
        for i in range(nc):
            b = len(V)
            x = (i + KP[:, 0]) * w
            dq, dz, tl = r.normal(0, .006), r.normal(0, .003), r.normal(0, .005)
            if r.random() < .025 and j:                                                     # 滑下来一点的瓦
                dq -= r.uniform(.02, .05)
            hz = KP[:, 1] + dz + tl * (KP[:, 0] - .5)
            for q, h in ((q0 + dq, hz + th), (q1, hz * .92 + .010), (q0 + dq + .004, hz * .5 + (.000 if j else -.045))):
                V += list(o + x[:, None] * u + (q * up)[None, :] + h[:, None] * n)
            cx, cq = (i + .5) * w, (j + .5) * e
            t = 1 + .10 * sin(cx * .9 + f[0] + cq * .6) * sin(cq * 1.2 + f[1]) + r.normal(0, .055)
            c = pal[int(r.choice(6, p=(.40, .16, .16, .10, .12, .06)))] if r.random() > odd else hexk(col, r.uniform(.62, .78))
            c = tint("tile", c) * t
            c = c * (1 - .22 * np.clip(1 - cq / .9, 0, 1) * np.array([1, .80, 1.10]) * moss)                 # 檐口一带常年潮，长一层青苔色
            kk = np.concatenate([np.array([.98, 1.16, 1.0]) if lite else np.array([.98, 1.16, .96, 1.02]), np.array([.84, .94, .84]) if lite else np.array([.84, .94, .80, .84]), np.full(m, .50)])
            C += list(c[None, :] * kk[:, None])
            off = r.uniform(0, 3, 2)
            for s in range(m - 1):
                F += [(b + s, b + s + 1, b + m + s + 1, b + m + s), (b + 2 * m + s, b + 2 * m + s + 1, b + s + 1, b + s)]
                we += [.30 if s == 0 else 0.0, .75]
                x0, x1 = KP[s, 0] * w, KP[s + 1, 0] * w
                uv += [off + (x0, 0), off + (x1, 0), off + (x1, e), off + (x0, e), off + (x0, -.05), off + (x1, -.05), off + (x1, 0), off + (x0, 0)]
    a.put(K.Piece(np.array(V), F, we, np.array(uv)), "tile", M.base["tile"], 0, k=np.array(C), smooth=True, occ=.30)
    q = [o - .012 * n, o + W * u - .012 * n, o + W * u + S * up - .012 * n, o + S * up - .012 * n]                    # 瓦缝底下的防水毡
    a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(), "tile", hexk(col, .45), 0, occ=.3)


def noki(a, o, u, up, W, col, pitch=.30, r_=.060, tag=True):
    """檐口的轩瓦：每片前面垂一道弧边，瓦垄头上一只圆瓦当，中间鼓一朵小花纹。"""
    u, up, o = unit(A3(*u)), unit(A3(*up)), A3(*o)
    n, z, out = np.cross(u, up), A3(0, 0, 1), np.cross(u, A3(0, 0, 1))
    nc = int(round(W / pitch))
    w = W / nc
    for i in range(nc):
        c0 = o + out * .022 + n * .040
        x = (i + KP[:, 0]) * w
        top = c0 + x[:, None] * u + KP[:, 1][:, None] * n
        low = c0 + x[:, None] * u + (KP[:, 1] * .55 - np.array([.040, .062, .080, .054]))[:, None] * z + out * .006
        V = np.concatenate([top, low, top - out * .05])
        F = [(4 + s, 5 + s, 1 + s, s) for s in range(3)] + [(s, s + 1, 9 + s, 8 + s) for s in range(3)]
        tone = a.rng.normal(1, .06)
        a.put(K.Piece(V, F, [.5] * 3 + [.6] * 3).box_uv(a.rng), "tile", hexk(col, tone), 0, k=np.repeat([1.0, .78, 1.0], 4), occ=.4)
        c = o + (i + .13) * w * u + n * .058 + out * .040 - z * .012
        t = np.arange(8) * TAU / 8 + .2
        ring = lambda q, d: c + d * out + q * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * z)
        V = np.concatenate([ring(r_, 0), ring(r_ * .68, -.008), [c + out * .010]])
        F = [(s, (s + 1) % 8, 8 + (s + 1) % 8, 8 + s) for s in range(8)] + [(8 + s, 8 + (s + 1) % 8, 16) for s in range(8)]
        if tag:                                                                               # 朝街的一面再给圆筒的侧边
            b = len(V)
            V = np.concatenate([V, ring(r_, -.05)[:6]])
            F += [(b + s, b + s + 1, s + 1, s) for s in range(5)]
        a.put(K.Piece(V, F, [.7] * 8 + [.0] * (len(F) - 8)).box_uv(a.rng), "tile", hexk(col, tone * 1.04), 0, k=np.r_[np.full(8, 1.10), np.full(8, .80), 1.15, np.full(len(V) - 17, .8)], occ=.35)


def mune(a, p0, p1, col, sag=0.0, layers=2, w=.21, ends=(True, True)):
    """瓦脊：几层熨斗瓦错缝叠上去，抹一道白灰，顶上扣圆冠瓦，两头是鬼瓦。"""
    p0, p1, r = A3(*p0), A3(*p1), a.rng
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    s = unit(np.cross([0, 0, 1], d))
    z = unit(np.cross(d, s))
    P = lambda t: p0 + d * t - A3(0, 0, sag * sin(pi * min(max(t / L, 0), 1)))
    fr = lambda t, x, h: tuple(P(t) + x * s + h * z)
    for sd in SIDES:                                                                          # 脊根的灰泥
        q = [fr(0, sd * (w / 2 + .06), -.03), fr(L, sd * (w / 2 + .06), -.03), fr(L, sd * (w / 2 - .01), .045), fr(0, sd * (w / 2 - .01), .045)]
        a.put(K.Piece(q if sd < 0 else [q[1], q[0], q[3], q[2]], [(0, 1, 2, 3)]).box_uv(r), "wall", "#CFC8B8", .02, occ=.4)
    for m in range(layers):
        h, ww = .030 + m * .052, w / 2 + .030 - m * .018
        t = -(.17 if m % 2 else 0)
        while t < L - .01:
            a0, a1 = max(t, 0) + .002, min(t + .34, L) - .002
            if a1 - a0 > .03:
                e = r.normal(0, .003, 2)
                V = [fr(tt, x, hh) for tt in (a0, a1) for x, hh in ((-ww + e[0], h - .004), (-ww + .012 + e[0], h + .044), (ww - .012 + e[1], h + .044), (ww + e[1], h - .004))]
                a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], [.5, .2, .5]).box_uv(r), "tile", hexk(col, r.normal(1, .07)), 0, k=[.78, 1.05, 1.05, .78] * 2, occ=.4)
            t += .34
    h0 = .030 + layers * .052
    nk = max(2, int(L / .34))
    ang = np.linspace(0, pi, 6)
    for i in range(nk):
        t0, t1 = i * L / nk, (i + 1) * L / nk + .02
        rr = .092 * r.normal(1, .02)
        V = [fr(tt, -q * cos(g), h0 - .01 + q * sin(g)) for tt, q in ((t0, rr * 1.10), (min(t1, L), rr * .94), (t0, rr * .80)) for g in ang]
        F = [f for g in range(5) for f in ((g, g + 1, 7 + g, 6 + g), (12 + g, 13 + g, 1 + g, g))]
        p = K.Piece(V, F, [0, .6] * 5).box_uv(r)
        a.put(p, "tile", hexk(col, r.normal(1.02, .06)), 0, k=np.r_[np.full(6, 1.05), np.full(6, .9), np.full(6, .5)], smooth=True, occ=.35)
    for on, t, dd in ((ends[0], 0, -d), (ends[1], L, d)):
        if on:
            Rm = np.stack([np.cross(dd, z), -dd, z], 1)                                        # 局部 −y 朝山面外
            with a.at(P(t), R=Rm):
                oni(a, col, w)


def oni(a, col, w=.21):
    """鬼瓦：云头轮廓的厚板，中间一团鼓包，两边卷云。"""
    P = [(-.19, -.10), (.19, -.10), (.215, .02), (.15, .085), (.165, .16), (.085, .235), (.05, .32), (0, .355), (-.05, .32), (-.085, .235), (-.165, .16), (-.15, .085), (-.215, .02)]
    k = w / .21
    n = len(P)
    f = lambda q, y: [(x * q * k, y, z * q + (1 - q) * .1) for x, z in P]
    V = f(1, .05) + f(1, -.035) + f(.86, -.060)
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n)), tuple(range(n - 1, -1, -1))]
    a.put(K.Piece(V, F, [.3] * n + [.8] * n + [0, 0]).box_uv(a.rng), "tile", hexk(col, .96), 0, k=np.r_[np.full(n, .8), np.full(n, 1.05), np.full(n, .92)], occ=.5)
    a.put(R.ball(.075, .035, .075, 9, 5).move(0, -.062, .10), "tile", hexk(col, 1.1), 0, smooth=True)
    for s in SIDES:
        t = np.linspace(.4, 5.2, 8)
        q = .065 * (1 - t / 7.5)
        a.put(K.tube(np.stack([s * (.115 + q * np.cos(t)), 0 * t - .066, .015 + q * np.sin(t)], 1), .013, 4, up=(0, 1, 0)), "tile", hexk(col, 1.12), 0, smooth=True)


def gutter(a, p0, p1, col="#8C7466", r_=.058, drop=.03, hang=.85):
    """半圆的檐沟：里外两层，铁箍挂着，微微往一头倾。"""
    p0, p1 = A3(*p0), A3(*p1) - A3(0, 0, drop)
    d = unit(p1 - p0)
    s = unit(np.cross([0, 0, 1], d))
    L, n = float(np.linalg.norm(p1 - p0)), 6
    ang = np.linspace(pi, TAU, 6)
    for q, sg in ((r_, 1), (r_ * .88, -1)):
        V = [p0 + d * L * i / n + q * (cos(g) * s + sin(g) * A3(0, 0, 1)) + a.rng.normal(0, .002) for i in range(n + 1) for g in ang]
        F = [(i * 6 + g, i * 6 + g + 1, (i + 1) * 6 + g + 1, (i + 1) * 6 + g) for i in range(n) for g in range(5)]
        F = F if (np.dot(np.cross(np.subtract(V[F[2][1]], V[F[2][0]]), np.subtract(V[F[2][2]], V[F[2][0]])), [0, 0, -1]) > 0) == (sg > 0) else [f[::-1] for f in F]
        a.put(K.Piece(V, F).box_uv(a.rng), "metal", col if sg > 0 else hexk(col, .62), 0, k=1 + a.rng.normal(0, .06, len(V)), smooth=True, occ=.4)
    for i in range(max(2, int(L / hang)) + 1):
        c = lerp(p0, p1, min(max(i / max(2, int(L / hang)), .02), .98))
        a.tube([c + (r_ + .006) * (cos(g) * s + sin(g) * A3(0, 0, 1)) for g in np.linspace(pi, TAU, 5)], .008, IRON, "metal", 3, False)


def pipe(a, pts, col="#8C7466", r_=.034, clamp=1.3, wall=(0, 1, 0)):
    """落水管：接头、卡箍，下端弯出来。"""
    P = [A3(*p) for p in pts]
    a.put(K.tube(P, r_, 6), "metal", col, .02, smooth=True, k=1 + np.repeat(a.rng.normal(0, .05, len(P)), 6))
    for p, q in zip(P[:-1], P[1:]):
        if abs((q - p)[2]) > 1.0:
            for t in np.arange(.35, abs((q - p)[2]), clamp):
                c = p + (q - p) * t / abs((q - p)[2])
                a.put(K.lathe([(r_ * 1.25, -.02), (r_ * 1.25, .02)], 6).move(*c), "metal", hexk(col, .72), 0, smooth=True)
                a.bar(c, c + A3(*wall) * .07, .014, .022, IRON, "metal", caps=False)


def gable_top(a, x0, x1, y0, y1, ov, ox, z, tan, col, board="#6B4C38", soff="#C2A67E", seed=0):
    """双坡瓦顶：瓦、轩瓦、脊、鬼瓦、袖瓦、破风板、椽子、望板、檐沟。尺寸和 m5_town.gable_roof 一样。"""
    r = a.rng
    X0, X1, Y0, Y1 = x0 - ox, x1 + ox, y0 - ov, y1 + ov
    ym, c = (Y0 + Y1) / 2, 1 / math.hypot(1, tan)
    run, W = ym - Y0, X1 - X0
    zr, S_ = z + run * tan, run / c
    for side, (o, u, d) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0)))):
        up, o, u = unit(A3(*d) + A3(0, 0, tan)), A3(*o), A3(*u)
        n = np.cross(u, up)
        kawara(a, o, u, up, W, S_, col, seed=seed * 2 + side, moss=.35 if side == 0 else 1.0, lite=side == 1)
        noki(a, o, u, up, W, col, tag=side == 0)
        dn = -n * .10                                                                          # 望板：一条条，檐下抬头看得见
        m = 24
        for i in range(m):
            s0, s1 = i * W / m, (i + 1) * W / m - .004
            q = [o + dn + u * s0, o + dn + u * s0 + up * (ov / c + .10), o + dn + u * s1 + up * (ov / c + .10), o + dn + u * s1]
            a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(r), "wood", hexk(soff, r.normal(1, .07)), 0, occ=.5)
        for s0, s1 in ((0, ox), (W - ox, W)):                                                  # 山面挑出去的那一条
            q = [o + dn + u * s0 + up * ov / c, o + dn + u * s0 + up * S_, o + dn + u * s1 + up * S_, o + dn + u * s1 + up * ov / c]
            a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(r), "wood", hexk(soff, .94), 0, occ=.5)
        nr = 16
        for i in range(nr):                                                                    # 椽子
            s0 = lerp(.16, W - .16, i / (nr - 1))
            p = o + u * s0 + dn * 1.34
            a.bar(p + up * .03, p + up * (ov / c + .08), .050, .062, hexk(board, r.normal(1.12, .06)), "wood", up=tuple(n), wear=.5, occ=.5)
        beam_ = o + u * W
        T.beam(a, o + A3(0, 0, -.075), beam_ + A3(0, 0, -.075), .035, .13, "wood", board, segs=5, warp=.004)
        g = np.cross(u, A3(0, 0, 1)) * .10 + A3(0, 0, -.035)
        gutter(a, o + g + u * .02, beam_ + g - u * .02, "#8A6A58" if side == 0 else "#8C7E70")
        for s0, sg in ((0, -1), (W, 1)):                                                       # 破风板 + 袖瓦
            e = o + u * s0
            T.beam(a, e + dn * 1.05 - u * sg * .015, e + dn * 1.05 - u * sg * .015 + up * S_, .045, .19, "wood", board, up=tuple(n), segs=3, warp=.004)
            rows = int(math.ceil(S_ / .334 - .05))
            sec = [(-.13, .052), (-.055, .088), (.018, .060), (.030, -.065)]
            for j in range(rows):
                q0, q1 = j * .334 + r.normal(0, .006), min(j * .334 + .364, S_)
                V = [e + u * sg * x + up * q + n * (h + lift) for q, lift in ((q0, .030), (q1, .0)) for x, h in sec]
                F = [(i, i + 1, 5 + i, 4 + i) for i in range(3)] + [(0, 3, 2, 1)]
                F = F if sg > 0 else [f[::-1] for f in F]
                a.put(K.Piece(V, F, [.2, .4, .5, .6]).box_uv(r), "tile", hexk(col, r.normal(1.0, .08)), 0, k=[1.0, 1.10, 1.0, .82, .88, .95, .88, .74], occ=.4)
    mune(a, (X0 - .02, ym, zr + .02), (X1 + .02, ym, zr + .02), col, sag=.03)
    for x, s in ((x0, -1), (x1, 1)):                                                           # 山面：檩条头、悬鱼
        for y, h in ((ym, zr - .30), (y0 + .06, z + ov * tan - .20), (y1 - .06, z + ov * tan - .20), ((y0 + ym) / 2, (z + ov * tan + zr) / 2 - .26), ((y1 + ym) / 2, (z + ov * tan + zr) / 2 - .26)):
            a.B(x, x + s * (ox - .02), y - .055, y + .055, h - .07, h + .07, board, "wood", .010)
        with a.at((x + s * (ox + .035), ym, zr - .16), s * pi / 2):
            V = [(-.10, 0, .02), (.10, 0, .02), (.075, 0, -.12), (.03, 0, -.17), (0, 0, -.27), (-.03, 0, -.17), (-.075, 0, -.12)]
            V = V + [(p[0], .03, p[2]) for p in V]
            a.put(K.Piece(V, [(0, 6, 5, 4, 3, 2, 1)] + [(i, (i + 1) % 7, 7 + (i + 1) % 7, 7 + i) for i in range(7)], [.2] + [.6] * 7).box_uv(r), "wood", hexk(board, 1.05), 0)
    return zr


# ============================================================================ 门窗
def pane(a, x0, x1, z0, z1, y, cell_, rect=(0, 0, 1, 1), lit=True, col="#FFFFFF"):
    i, j = GC[cell_]
    m = .004
    s = lambda t, e: (e + m + t * (1 - 2 * m)) / 4
    u0, v0, u1, v1 = s(rect[0], i), s(rect[1], j), s(rect[2], i), s(rect[3], j)
    a.put(T.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), "glass" if lit else "pane", col, 0, occ=.5)


def glints(a, x0, x1, z0, z1, y, n=3, col="#A3C0C4", seed=0):
    """玻璃上斜着的几道天光：细长的笔触，浮在玻璃面上。"""
    r = np.random.default_rng(900 + seed)
    w, h = x1 - x0, z1 - z0
    for i in range(n):
        L = min(w * .50, h * .40, .55) * r.uniform(.5, 1)
        cx, cz, t = x0 + w * (.22 + .56 * (i + r.uniform(0, .6)) / n), z0 + h * r.uniform(.42, .74), r.uniform(.003, .007) * (1.7 if i == 0 else 1)
        dx, dz = L * .5, L * .86
        P = [(cx - dx / 2 - t, cz - dz / 2), (cx - dx / 2 + t * .6, cz - dz / 2 - t), (cx + dx / 2 + t, cz + dz / 2), (cx + dx / 2 - t * .5, cz + dz / 2 + t)]
        P = [(min(max(p, x0 + .01), x1 - .01), min(max(q, z0 + .01), z1 - .01)) for p, q in P]
        a.put(K.Piece([(p, y, q) for p, q in P], [(0, 1, 2, 3)]).box_uv(), "paint", col, .03, occ=.1)


def reveal(a, x, z, w, h, d, col, mat="wood", k=.72):
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h)]
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(a.rng), mat, col, 0, k=np.full(8, k))


def sash(a, x0, x1, z0, z1, y, col, nx=1, nz=1, w=.045, t=.032, bar=.018, mat="wood", kick=0.0):
    """一扇窗：四根边料加窗棂。kick 是下面实木板的高度。"""
    for q in ((x0, x0 + w, z0, z1), (x1 - w, x1, z0, z1), (x0 + w, x1 - w, z0, z0 + w * 1.25), (x0 + w, x1 - w, z1 - w, z1)):
        a.slab(q[0], q[1], y - t, y, q[2], q[3], col, mat, .005, .03) if t > .026 else a.b(q[0], q[1], y - t, y, q[2], q[3], col, mat, "k", .02, .5)
    lo = z0 + w * 1.25
    if kick:
        a.slab(x0 + w, x1 - w, y - t, y, z0 + kick, z0 + kick + w, col, mat, .005, .03)
        m = max(2, int((x1 - x0 - 2 * w) / .16))
        for i in range(m):
            p, q = lerp(x0 + w, x1 - w, i / m), lerp(x0 + w, x1 - w, (i + 1) / m)
            a.slab(p + .002, q - .002, y - t * .5, y, lo, z0 + kick, hexk(col, a.rng.normal(1.06, .06)), mat, .004, .02)
        lo = z0 + kick + w
    for i in range(1, nx):
        u = lerp(x0 + w, x1 - w, i / nx)
        a.b(u - bar / 2, u + bar / 2, y - t * .8, y - .002, lo, z1 - w, col, mat, "ktb", .03, .4)
    for i in range(1, nz):
        u = lerp(lo, z1 - w, i / nz)
        a.b(x0 + w, x1 - w, y - t * .7, y - .002, u - bar / 2, u + bar / 2, col, mat, "klr", .03, .4)


def casing(a, x, z, w, h, col, f=.070, out=.045, sill=True, mat="wood", d=.06, head=True):
    """窗套：两根立料、上槛、带斜面的窗台。"""
    for q in (x - f, x + w):
        a.B(q, q + f, -out, .01, z - .01, z + h + .01, col, mat, .008)
    a.B(x - f - .025, x + w + f + .025, -out - .012, .01, z + h, z + h + f, col, mat, .008)
    if sill:
        a.B(x - f - .04, x + w + f + .04, -out - .055, .012, z - .052, z, hexk(col, 1.05), mat, .010)
        a.b(x - f, x + w + f, -out + .005, .0, z - .10, z - .052, hexk(col, .85), mat, "kt")


def hood(a, x0, x1, z, d=.36, col="#7E9A90", drop=.10, mat="metal", bracket=True):
    """窗上的小雨披：折边的薄铁皮，两只铁撑。"""
    r = a.rng
    m = max(2, int((x1 - x0) / .45))
    for i in range(m):
        p, q = lerp(x0, x1, i / m), lerp(x0, x1, (i + 1) / m)
        V = [(p, -d, z - drop), (q, -d, z - drop), (q, 0, z), (p, 0, z), (p, -d, z - drop - .045), (q, -d, z - drop - .045)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (4, 5, 1, 0), (3, 2, 5, 4)], [0, .7, 0]).box_uv(r), mat, hexk(col, r.normal(1, .06)), 0, k=[1.05, 1.05, .9, .9, .8, .8], occ=.4)
        a.bar((q, -d, z - drop + .008), (q, 0, z + .008), .016, .014, hexk(col, .9), mat, caps=False)
    for s, u in ((-1, x0), (1, x1)):
        V = [(u, 0, z), (u, -d, z - drop), (u, -d, z - drop - .045), (u, 0, z - .06)]
        a.put(K.Piece(V if s < 0 else V[::-1], [(0, 1, 2, 3)]).box_uv(r), mat, hexk(col, .9), 0)
        if bracket:
            a.bar((u - s * .06, -.01, z - .26), (u - s * .06, -d + .05, z - drop - .03), .018, .012, IRON, "metal", caps=False)


def railing(a, x0, x1, z, h=.52, d=.17, col="#6E7F7C", scroll=True, step=.135):
    """窗前的铁艺栏杆：扁铁上下框、细竖杆，中间一圈圈卷花。"""
    y = -d
    for zz, t in ((z + .05, .016), (z + h, .024), (z + h - .10, .012)):
        a.bar((x0, y, zz), (x1, y, zz), t, t, col, "metal", caps=True)
    n = max(3, int(round((x1 - x0) / step)))
    for i in range(n + 1):
        u = lerp(x0, x1, i / n)
        if i in (0, n):
            a.bar((u, y, z), (u, y, z + h + .02), .024, .024, col, "metal", up=(0, 1, 0))
            a.put(R.ball(.020, n=6, m=4).move(u, y, z + h + .035), "metal", col, 0, smooth=True)
            for zz in (z + .05, z + h):
                a.bar((u, y, zz), (u, .0, zz), .016, .016, col, "metal", caps=False)
        else:
            a.bar((u, y, z + .05), (u, y, z + h - .10), .011, .011, col, "metal", up=(0, 1, 0), caps=False)
    if scroll:
        m = max(2, int((x1 - x0) / .46))
        for i in range(m):
            cx, cz = lerp(x0, x1, (i + .5) / m), z + (h - .05) / 2
            for s in SIDES:
                t = np.linspace(-.5, 4.4, 9)
                q = .075 * (1 - t / 7.0)
                a.put(K.tube(np.stack([cx + s * (.062 - q * np.cos(t) * .9), 0 * t + y - .012, cz + q * np.sin(t) * 1.15], 1), .008, 3, caps=False, up=(0, 1, 0)), "metal", col, 0, smooth=True)
            a.put(R.ball(.018, .012, n=6, m=4).move(cx, y - .012, cz), "metal", BRASS, 0, smooth=True)


def alu(a, x, z, w, h, cell_=None, lit=None, col="#CFCFC8", lattice=False, hood_=None, wallc=None, seed=0):
    """侧面、背面的铝窗：两扇推拉玻璃一前一后，纱窗、导轨、窗台，磨砂窗外面一排防盗格。窗台两头往下淌水痕。"""
    r = a.rng
    cell_ = cell_ or T.DAY[int(r.integers(len(T.DAY)))]
    lit = r.random() < .55 if lit is None else lit
    reveal(a, x, z, w, h, .07, col, "paint")
    f = .040
    for q in ((x - f, x + w + f, z + h, z + h + f), (x - f, x, z, z + h), (x + w, x + w + f, z, z + h)):
        a.slab(q[0], q[1], -.030, 0, q[2], q[3], col, "paint", .006, .02)
    a.B(x - f - .03, x + w + f + .03, -.085, .01, z - .045, z, col, "paint", .010)
    for i in range(2):
        p, y = x + w * i / 2 - (.015 if i else 0), .058 - .026 * (1 - i)
        q = p + w / 2 + .015
        pane(a, p, q, z, z + h, y, cell_, (i * .5, 0, i * .5 + .5, 1), lit)
        sash(a, p, q, z, z + h, y, col, 1, 1, .030, .022, mat="paint")
    a.b(x + w / 2 - .035, x + w / 2 - .020, -.004, .03, z + h * .42, z + h * .42 + .07, "#8E908C", "metal", "k")
    glints(a, x + .03, x + w - .03, z + .05, z + h - .05, .020, 2, seed=seed + int(x * 100))
    if lattice:
        for u in np.linspace(x + .05, x + w - .05, max(4, int(w / .11))):
            a.b(u - .009, u + .009, -.060, -.045, z - .02, z + h + .02, "#B9B9B2", "metal", "kb", .02, .4)
        for zz in (z + .10, z + h - .10):
            a.bar((x - .03, -.043, zz), (x + w + .03, -.043, zz), .022, .012, "#B9B9B2", "metal", up=(0, -1, 0))
    if hood_ is not None:
        hood(a, x - .12, x + w + .12, z + h + .20, .32, hood_)
    if wallc is not None:
        for u, k in ((x - f, .74), (x + w + f, .78), (x + w * r.uniform(.3, .7), .86)):
            streak(a, u, z - .05, r.uniform(.05, .11), r.uniform(.45, .95), wallc, k)


def sidedoor(a, x, z, w=.95, h=2.0, col="#7F8C86", glass=None, hinge=1, frame_="#8E8A82", lit=True):
    """后门：凹进去的门扇压着几道横棱，猫眼、门把、门槛石，门上一盏小壁灯。"""
    r = a.rng
    reveal(a, x, z, w, h, .09, frame_, "paint", .66)
    for q in ((x - .07, x + w + .07, z + h, z + h + .08), (x - .07, x, z, z + h), (x + w, x + w + .07, z, z + h)):
        a.slab(q[0], q[1], -.038, 0, q[2], q[3], frame_, "paint", .008, .02)
    a.b(x, x + w, .085, .09, z, z + h, hexk(col, .92), "metal", "klrtb")
    for p, q in ((.08, .62), (.70, 1.28), (1.36, h - .10)) if not glass else ((.08, .62), (.70, .96)):
        a.slab(x + .09, x + w - .09, .066, .088, z + p, z + q, col, "metal", .012, .03)
    if glass:
        pane(a, x + .16, x + w - .16, z + 1.05, z + h - .14, .080, glass, (.2, 0, .8, 1), lit)
        sash(a, x + .13, x + w - .13, z + 1.02, z + h - .11, .080, hexk(col, .85), 1, 2, .03, .02, .02, "metal")
    hx = x + (.10 if hinge > 0 else w - .10)
    a.put(R.ball(.030, n=7, m=5).move(hx, .035, z + .98), "metal", BRASS, 0, smooth=True)
    a.b(hx - .022, hx + .022, .078, .085, z + .86, z + 1.06, BRASS, "metal", "k")
    a.B(x - .10, x + w + .10, -.30, .02, z - .18, z - .01, "#ADA79A", "stone", .02)
    lampbox(a, x + w / 2, z + h + .20)


def lampbox(a, x, z, y=0.0):
    """门边的小壁灯：铁托、奶白玻璃罩。"""
    a.b(x - .05, x + .05, y - .02, y, z - .02, z + .12, IRON, "metal", "k")
    a.tube([(x, y - .02, z + .08), (x, y - .10, z + .12), (x, y - .12, z + .07)], .010, IRON, "metal", 4)
    a.turn([(.012, .07), (.070, .050), (.074, .040)], x, y - .12, z, IRON, "metal", 9)
    a.put(litball(.052, .060).move(x, y - .12, z + .005), "lit", "#FFEFC8", 0, smooth=True)


def litball(rx, rz=None, n=8, m=5):
    """会亮的灯泡：UV 都落在图集的白格里。"""
    p = R.ball(rx, rx, rz or rx, n, m)
    p.uv = np.tile(cuv("blank", (.5, .5)), (sum(map(len, p.F)), 1))
    return p


def litpiece(p):
    p.uv = np.tile(cuv("blank", (.5, .5)), (sum(map(len, p.F)), 1))
    return p


def koshi(a, x, w, h, z, col="#6E4C36", cell_="slats", bars=7, kick=.42, d=.085, lit=True, light="#6E4C36"):
    """木格子推拉门：两扇一前一后，下面实木腰板，竖棂两道横档，铜拉手，石门槛上的铁轨；门头一根粗过梁。"""
    f = .09
    for q in (x - f, x + w):
        a.B(q, q + f, -.065, d, z - .04, z + h + .02, col, "wood", .010)
    a.B(x - f - .05, x + w + f + .05, -.085, d, z + h, z + h + .13, col, "wood", .012)
    reveal(a, x, z, w, h, d + .02, col)
    for i in range(2):
        p, y = x + w * i / 2 - (.03 if i else 0), d - .035 * (1 - i)
        q = p + w / 2 + .03
        pane(a, p + .03, q - .03, z + kick, z + h - .04, y - .006, cell_, (i * .5, .18, i * .5 + .5, 1), lit)
        sash(a, p, q, z + .012, z + h - .005, y, col, 1, 1, .062, .034, kick=kick)
        for u in np.linspace(p + .062, q - .062, bars + 2)[1:-1]:
            a.b(u - .010, u + .010, y - .032, y - .008, z + kick + .06, z + h - .06, hexk(col, a.rng.normal(1.08, .05)), "wood", "ktb", .03, .4)
        for v in (.34, .74):
            zz = lerp(z + kick, z + h, v)
            a.b(p + .06, q - .06, y - .026, y - .006, zz - .012, zz + .012, col, "wood", "klr", .03, .4)
        hx = p + .031 if i == 0 else q - .031
        a.b(hx - .013, hx + .013, y - .0375, y - .033, z + .95, z + 1.12, BRASS, "metal", "k", 0)
    a.B(x - f, x + w + f, -.10, d, z - .055, z + .010, "#A39C8E", "stone", .012)
    for y in (d - .052, d - .017):
        a.b(x, x + w, y - .006, y + .006, z + .010, z + .020, "#8E9290", "metal", "b", 0)


# ============================================================================ 招牌、雨棚、布
# 每块招牌上写了什么、写在图集哪里（左下角 x, y、字高、字距、竖排）：立体字照着原来的笔画凸出来，颜色从画面上取
TEXT = dict(shokudo=("山麓食堂", .46, 3.60, .29, 1.18, 0), shoten=("青湾商店", 2.44, 3.60, .29, 1.18, 0), v_shokudo=("食堂", .105, 2.62, .29, 1.30, 1), v_shoten=("青湾商店", .612, 3.09, .275, 1.20, 1), v_hana=("花", .11, .54, .28, 1.1, 0),
            tea=("花茶堂", .62, 3.60, .29, 1.14, 0), rice=("富士米店", 2.42, 3.60, .29, 1.14, 0), flower=("青山花店", .42, 3.10, .29, 1.14, 0), book=("湖山堂", 2.70, 3.10, .29, 1.14, 0), food=("河口食堂", .46, 2.60, .29, 1.14, 0),
            v_tea=("茶花", .105, 1.66, .29, 1.3, 1), v_rice=("米店", .605, 1.66, .29, 1.3, 1), v_flower=("花店", 1.105, 1.66, .29, 1.3, 1), v_book=("湖山堂", 1.612, 2.08, .275, 1.24, 1), v_food=("食堂", 2.105, 1.66, .29, 1.3, 1),
            l_tea=("茶", .10, .46, .30, 1.1, 0), l_rice=("米", .60, .40, .30, 1.1, 0), l_book=("堂", 1.63, .14, .24, 1.1, 0), l_food=("食", 2.13, .14, .24, 1.1, 0))


def sheet_of(key, swap):
    """招牌名 → (材质, 图集里的矩形, 键)。五家新店按各自的 swap 换到第二张图集。"""
    k = swap.get(key, key)
    return ("sign2", X5.CELLS[k], k) if key in swap else ("sign", T.SIGN[k], k)


def signface(a, key, swap, P, m=.012, raised=.022, crop=None):
    """贴一块招牌画面，再把字一笔笔凸出来。P：左下、右下、右上、左上四点（正面看）。"""
    mat, (x0, y0, x1, y1), k = sheet_of(key, swap)
    x0, y0, x1, y1 = x0 + m, y0 + m, x1 - m, y1 - m
    P = np.array(P, float)
    o, U, Vv = P[0], P[1] - P[0], P[3] - P[0]
    n = unit(np.cross(U, Vv))
    a.put(T.quad(*[tuple(q) for q in P], [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), mat, "#FFFFFF", 0, occ=.4)
    if k not in TEXT or not raised:
        return
    to = lambda q, d: o + (q[0] - x0) / (x1 - x0) * U + (q[1] - y0) / (y1 - y0) * Vv + n * d
    text, tx, ty, h, gap, vert = TEXT[k]
    for i, ch in enumerate(text):
        ox, oy = (tx, ty - i * h * gap) if vert else (tx + i * h * gap, ty)
        ww = (.115 if k[1] != "_" or k[0] == "v" else .13) * (.72 if len(T.GLYPH[ch]) > 9 else 1.0) * h * .96
        for g, st in enumerate(T.GLYPH[ch]):
            Q = np.array(st, float) * h + [ox, oy]
            for b, c in zip(Q[:-1], Q[1:]):
                L = np.linalg.norm(c - b)
                d = (c - b) / L
                e = np.array([-d[1], d[0]]) * ww / 2
                b_, c_ = b - d * ww * .46, c + d * ww * .46
                dp = raised * (1 + .06 * (g % 4))
                C = [b_ - e, c_ - e, c_ + e, b_ + e]
                mid = (b + c) / 2
                In = [mid + (q - mid) * .90 for q in C]
                V = [to(q, 0) for q in C] + [to(q, dp) for q in In]
                uvp = [mid + (q - mid) @ d * d * .80 + (q - mid) @ (e / (ww / 2)) * (e / (ww / 2)) * .35 for q in C]
                F = [(4, 5, 6, 7)] + [(s, (s + 1) % 4, 4 + (s + 1) % 4, 4 + s) for s in range(4)]
                uv = [uvp[s] for s in range(4)] + [uvp[s] for r_ in range(4) for s in (r_, (r_ + 1) % 4, (r_ + 1) % 4, r_)]
                a.put(K.Piece(V, F, [0] + [.4] * 4, np.array(uv)), mat, "#FFFFFF", 0, k=np.r_[np.full(4, .62), np.full(4, 1.0)], occ=.15)


def board(a, key, swap, x0, x1, z0, z1, y, frame_="#6E4C36", w=.08, depth=.10, mat="wood", cap="#7E8E88", lamps=3, lampc="#3F5F58", tuck=False):
    """店招：厚木框、凹进去的画面、凸出来的字，顶上一条铁皮披水，铁件拉着墙；上面几盏弯脖子射灯。y 是画面所在平面。"""
    r = a.rng
    signface(a, key, swap, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)])
    a.b(x0, x1, y + .004, y + depth, z0, z1, hexk(frame_, .8), mat, "f")
    for q in ((x0 - w, x1 + w, z0 - w, z0), (x0 - w, x1 + w, z1, z1 + w)):
        T.beam(a, (q[0], y + depth / 2 - .012, (q[2] + q[3]) / 2), (q[1], y + depth / 2 - .012, (q[2] + q[3]) / 2), depth + .03, w, mat, frame_, segs=5, bevel=.012, warp=.002)
    for q in (x0 - w / 2, x1 + w / 2):
        T.beam(a, (q, y + depth / 2 - .012, z0), (q, y + depth / 2 - .012, z1), depth + .02, w, mat, frame_, up=(0, -1, 0), segs=2, bevel=.012, warp=.001)
    zc = z1 + w + .008
    for i in range(4):
        p, q = lerp(x0 - w - .03, x1 + w + .03, i / 4), lerp(x0 - w - .03, x1 + w + .03, (i + 1) / 4)
        V = [(p, y - .045, zc - .012), (q, y - .045, zc - .012), (q, y + depth + .02, zc + .022), (p, y + depth + .02, zc + .022), (p, y - .045, zc - .040), (q, y - .045, zc - .040)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (4, 5, 1, 0)], [0, .8]).box_uv(r), "metal", hexk(cap, r.normal(1, .07)), 0, occ=.4)
    for q in (x0 + .25, x1 - .25):
        a.bar((q, y + depth, z1 + w * .5), (q, 0, z1 + w * .5 + .02), .030, .012, IRON, "metal")
    for i in range(lamps):
        u = lerp(x0, x1, (i + .5) / lamps) if lamps > 1 else (x0 + x1) / 2
        goose(a, u, y + depth * .5, z1 + w, lampc, tuck=tuck)


def goose(a, x, y, z, col="#3F5F58", reach=.36, up=.10, tuck=False):
    """弯脖子射灯：搪瓷罩外绿内白，灯泡夜里亮。"""
    t = np.linspace(0, 1, 6)
    if tuck:                                                                                  # 屋檐底下没地方：从招牌框正面伸出来
        y, z, reach, up = y - .10, z - .035, .20, .012
    P = np.stack([0 * t + x, y - reach * (t ** 1.4), z + up * np.sin(t * pi * .86) * 1.5], 1)
    a.tube(P, .011, IRON, "metal", 5, False)
    a.put(K.lathe([(.030, -.01), (.030, .012), (.001, .014)], 7).move(x, y, z), "metal", IRON, 0, smooth=True)
    c = P[-1]
    Rm = rot(-.35, 0, 0)
    a.put(K.lathe([(.088, -.085), (.075, -.045), (.030, -.012), (.022, .024)], 8).turn(Rm).move(*c), "metal", col, .02, smooth=True)
    a.put(K.lathe([(.024, -.024), (.070, -.050), (.088, -.085)], 8).turn(Rm).move(*c), "paint", "#F3EFE2", 0, smooth=True)
    a.put(litball(.030, .034, 6, 4).turn(Rm).move(*(c + Rm @ A3(0, 0, -.060))), "lit", "#FFEFC8", 0, smooth=True)


def awning(a, x0, x1, z, depth, drop, cols, n=12, val=.22, patches=2, crank=True, fade=.10, arms=True, seed=0):
    """条纹布棚：每条色布在两根撑杆之间往下坠一点，前沿垂弧边；晒褪、水渍、补丁、线脚都有；墙上卷轴盒、折叠撑臂、摇杆。"""
    r = a.rng
    W, m = x1 - x0, n * 2
    rows = np.array([0, .16, .36, .58, .80, 1.0])
    ribs = 4
    f = r.uniform(0, 6)
    sagf = lambda x: np.abs(np.sin(pi * (x - x0) / W * ribs))

    def pos(x, t):
        x, t = np.asarray(x, float), np.asarray(t, float)
        s = (.030 + .012 * np.sin(x * 2.3 + f)) * sagf(x) * np.sin(pi * np.clip(t, 0, 1)) + .016 * sagf(x) * t
        return np.stack([x, -depth * t, z - drop * t ** 1.06 - s], -1)
    for i in range(n):
        c = K.srgb(cols[i % len(cols)])
        c = mixc(c, "#E9DEC4", fade + .06 * r.random()) * r.uniform(.96, 1.03)
        xs = np.linspace(x0 + i * W / n, x0 + (i + 1) * W / n, 4)
        G = np.array([pos(xs, np.full(4, t)) for t in rows])                                   # 顶面
        lo = G[-1]
        V = np.concatenate([G.reshape(-1, 3), lo + [0, -.018, -.055], lo + np.stack([[0] * 4, [-.020 - r.uniform(0, .012)] * 4, [-val * .74, -val * .99, -val * .99, -val * .74]], 1)])
        F = [(j * 4 + s + 4, j * 4 + s + 5, j * 4 + s + 1, j * 4 + s) for j in range(7) for s in range(3)]
        u = V[:, 0] - x0 + 3 * r.random()
        vv = np.r_[np.repeat(rows * depth * 1.05, 4), np.repeat([depth * 1.05 + .06, depth * 1.05 + val], 4)]
        uv = np.array([(u[k_], vv[k_]) for f_ in F for k_ in f_])
        t = np.r_[np.repeat(rows, 4), np.ones(8)]
        k = (1.04 - .10 * noise(V[:, 0], t, 3.0, seed + 3) - .16 * np.clip(t - .72, 0, 1) - .05 * sagf(V[:, 0]) * t) * np.r_[np.ones(24), np.full(4, .92), np.full(4, .84)]
        sw = np.r_[np.zeros(20), np.full(4, .004), np.full(4, .014), [.030, .040, .040, .030]]
        a.put(K.Piece(V, F, None, uv), "cloth", c, 0, k=k, sway=sw, smooth=True, occ=.30)
        if i:                                                                                # 条与条之间的线脚
            q = np.array([pos(xs[0], t_) for t_ in rows]) + [0, 0, .003]
            V = np.concatenate([q - [.006, 0, 0], q + [.006, 0, 0.0]])
            a.put(K.Piece(V, [(s + 1, 7 + s, 6 + s, s) for s in range(5)]).box_uv(r), "cloth", hexk(c, .82), 0, occ=.2)
    for i in range(patches):                                                                  # 补丁：四角微翘，一圈粗针脚
        u, t = r.uniform(x0 + .8, x1 - .8), r.uniform(.25, .75)
        w, h = r.uniform(.16, .26), r.uniform(.12, .18)
        g = np.array([pos(u + sx * w / 2 + r.normal(0, .01), t + sy * h / 2 / depth) + [0, 0, .008] for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))])
        pc = ("#D8C49A", "#C98F7A", "#8FA59A")[int(r.integers(3))]
        a.put(K.Piece(g, [(0, 1, 2, 3)]).box_uv(r), "cloth", pc, 0, occ=.2)
        for p, q in zip(g, np.roll(g, -1, 0)):
            for v in (.2, .5, .8):
                c = lerp(p, q, v) + [0, 0, .003]
                d = unit(q - p)
                e = unit(np.cross(d, [0, 0, 1])) * .010
                a.put(K.Piece([c - e - d * .003, c + e - d * .003, c + e + d * .003, c - e + d * .003], [(0, 1, 2, 3)]).box_uv(), "cloth", "#5E4A3C", 0, occ=.2)
    # 架子
    a.tube([(x0 - .02, -depth, z - drop - .020), (x1 + .02, -depth, z - drop - .020)], .021, "#C5C2B6", "metal", 6)
    a.B(x0 - .03, x1 + .03, -.13, .0, z + .005, z + .115, "#D5CFBE", "metal", .025)               # 卷轴盒
    for i in range(int(W / 1.1) + 1):
        u = lerp(x0 + .1, x1 - .1, i / int(W / 1.1))
        a.b(u - .012, u + .012, -.140, .0, z - .005, z + .122, "#B7B1A1", "metal", "k", occ=.4)
    if arms:
        for s, u in ((1, x0 + .22), (-1, x1 - .22)):                                          # 折臂
            e = A3(u + s * .55, -depth * .52, z - drop * .55 - .13)
            for p, q in ((A3(u, -.05, z - .05), e), (e, A3(u + s * .06, -depth + .02, z - drop - .035))):
                a.bar(p, q, .030, .036, "#C5C2B6", "metal")
            a.put(K.lathe([(.034, -.03), (.034, .03), (.001, .032)], 8).move(*e), "metal", "#8E8C84", 0, smooth=True)
        for u in (x0 + .02, x1 - .02):                                                        # 两侧斜撑
            a.tube([(u, -.01, z - drop * .92 - .28), (u, -depth + .03, z - drop - .03)], .012, "#A9ADAB", "metal", 5)
    if crank:                                                                                 # 摇杆：挂在卷轴盒下面
        u = x1 - .34
        a.tube([(u, -.15, z + .03), (u + .01, -.17, z - .04), (u + .015, -.165, 1.46), (u + .07, -.19, 1.44), (u + .072, -.19, 1.30)], .009, "#B9B6AA", "metal", 4)
        a.tube([(u + .072, -.19, 1.40), (u + .072, -.19, 1.29)], .015, "#B5432F", "paint", 6)


def norens(a, cell_, x0, x1, z0, z1, y=-.16, n=4, pole="#B99C6E", inset=.10, ear="#E9E1CC"):
    """暖帘：挂杆、托架、布耳留在店里；布单独成一个物体（见 noren_ob），人穿过时页面要把它掀开。"""
    w, zp = (x1 - x0) / n, z1 + .016
    for i in range(n):
        for v in (.12, .5, .88):                                                              # 布耳：绕过挂杆，下端压住布的上沿
            u = x0 + (i + v) * w
            a.b(u - .022, u + .022, y - .024, y + .024, z1 - .022, z1 + .042, ear, "cloth", "tb", 0)
    a.tube([(x0 - .14, y, zp + .004), ((x0 + x1) / 2, y, zp), (x1 + .14, y, zp + .004)], .017, pole, "wood", 7)
    for u in (x0 - inset, x1 + inset):
        a.bar((u, 0, z1 + .0), (u, y - .02, z1 - .005), .018, .026, IRON, "metal")
    a.noren = (cell_, x0, x1, z0, z1, y, n, zp, a.st[-1])


def noren_ob(coll, name, a, pos, warp, seed):
    """暖帘的布：原点在挂杆正中，布往 −Z 垂，布面法线沿局部 Y；每幅 7 × 10 格均匀细分，幅与幅之间断开。跟着整屋的微歪走，和挂杆对得上。"""
    cell_, x0, x1, z0, z1, y, n, zp, (R0, t0) = a.noren
    b, w = Asm("NOREN_" + name, seed), (x1 - x0) / n
    o = warp([R0 @ A3((x0 + x1) / 2, y, zp) + t0])[0]
    with b.at(t0, R=R0):
        for i in range(n):
            f, u = b.rng.uniform(0, 6), x0 + i * w
            fold = lambda s, t: .010 * np.sin(s * 11 + f) * (1.4 - t) + .020 * np.sin(s * 5.5 + f) * (1 - t)       # 上沿平，越往下褶越松
            p = K.sheet(lambda s, t: np.stack([u + .006 + s * (w - .012), y + fold(s, t), z0 + t * (z1 - z0)], 1), 7, 10, 1, 1)
            s, t = np.tile(np.linspace(0, 1, 8), 11), np.repeat(np.linspace(0, 1, 11), 8)
            p.uv = cuv(cell_, np.stack([(i + p.uv[:, 0]) / n, p.uv[:, 1]], 1))
            b.put(p, "print", "#FFFFFF", 0, sway=.040 * (1 - t) ** 1.2, k=(1 - .10 * t ** 3) * (1 + .07 * np.cos(s * 11 + f) * (1.2 - t)), smooth=True)
    ob = b.done(coll, 0 * o, lambda V: warp(V) - o, occ=0)
    ob.location = A3(*pos) + o
    ob["of"] = name
    ob["ox"], ob["oy"], ob["oz"] = (round(float(v), 4) for v in o)
    return b.tris


def lightbox(a, x, y, key, swap, w=.46, h=1.45, yaw=0.0, cord=None):
    """立式灯箱：铝框、两面灯片、顶上提手、轮子、一只沙袋压着，电线拖到墙根。"""
    with a.at((x, y, 0), yaw):
        a.B(-w / 2 - .05, w / 2 + .05, -.18, .18, .055, .135, "#4B4D4E", "metal", .020)
        a.b(-w / 2, w / 2, -.112, .112, .135, h + .20, "#D9DAD4", "paint", "fk", occ=.4)
        for q in ((-w / 2 - .025, -w / 2 + .012), (w / 2 - .012, w / 2 + .025)):
            a.B(q[0], q[1], -.130, .130, .13, h + .205, "#8F9694", "metal", .010)
        a.B(-w / 2 - .025, w / 2 + .025, -.130, .130, h + .175, h + .225, "#8F9694", "metal", .014)
        z0, z1 = .16, h + .18
        for s in (-1, 1):
            P = [(-w / 2 + .01, -.121, z0), (w / 2 - .01, -.121, z0), (w / 2 - .01, -.121, z1), (-w / 2 + .01, -.121, z1)]
            signface(a, key, swap, P if s < 0 else [(-p[0], .121, p[2]) for p in P], raised=.008 if s < 0 else 0)
        a.tube([(-.07, 0, h + .22), (-.06, 0, h + .27), (.06, 0, h + .27), (.07, 0, h + .22)], .009, IRON, "metal", 4, False)
        for sx in SIDES:
            for sy in SIDES:
                a.put(K.lathe([(.001, -.014), (.034, -.012), (.034, .012), (.001, .014)], 6).turn(0, pi / 2, 0).move(sx * w / 2, sy * .13, .035), "paint", "#3A3A3A", 0, smooth=True)
        a.puff(-.16, .10, .10, .24, .13, .22, "#C9B48C", "cloth")
    if cord:
        P = np.array([(x + .1, y + .15, .05), (lerp(x, cord[0], .3) + .12, lerp(y, cord[1], .35), .012), (lerp(x, cord[0], .7) - .08, lerp(y, cord[1], .7), .012), (cord[0], cord[1] - .02, .012), (cord[0], cord[1] - .015, cord[2])])
        a.tube(P, .008, "#3E4142", "paint", 3, False)
        a.b(cord[0] - .035, cord[0] + .035, cord[1] - .035, cord[1], cord[2] - .02, cord[2] + .09, "#E4E0D4", "paint", "k")


def flagpole(a, x, y, cell_, h=2.1, w=.52, sway=.11):
    """竖旗：注水底座、两节竹竿、一面布，竿上一排布耳。"""
    a.B(x - .19, x + .19, y - .19, y + .19, 0, .085, "#A3A49C", "paint", .035)
    a.put(K.lathe([(.055, .08), (.045, .12), (.024, .13), (.022, .16)], 8).move(x, y, 0), "paint", "#A3A49C", 0, smooth=True)
    a.tube([(x, y, .10), (x + .004, y, 1.05), (x + .012, y, h + .13)], .014, "#E9E2CC", "paint", 6)
    a.put(R.ball(.022, n=6, m=4).move(x + .012, y, h + .14), "paint", "#C0432F", 0, smooth=True)
    a.tube([(x, y, h + .06), (x + w + .02, y, h + .055)], .008, "#E9E2CC", "paint", 4)
    f, hh = a.rng.uniform(0, 6), h - .75
    p = K.sheet(lambda s, t: np.stack([x + .028 + s * (w - .03) + .012 * np.sin(t * 6 + f) * s, y + (.055 * np.sin(s * 3.2 + t * 4 + f) + .02 * np.sin(s * 7 + f)) * s, h + .040 - hh + t * hh - .02 * s * (1 - t)], 1), 5, 9, 1, 1)
    p.uv = cuv(cell_, p.uv)
    a.put(p, "print", "#FFFFFF", 0, sway=sway * np.clip((p.V[:, 0] - x) / w, 0, 1), k=.97 + .07 * np.sin(p.V[:, 0] * 14 + p.V[:, 2] * 3 + f), smooth=True, occ=.3)
    for z in np.linspace(h - hh + .10, h - .02, 6):
        a.b(x - .018, x + .040, y - .018, y + .018, z - .018, z + .018, "#F1EADA", "cloth", "lr", 0)


def paperon(a, cell_, x0, x1, z0, z1, y=-.012, rect=(0, 0, 1, 1), curl=.02, tape=True, mat="print", tilt=0.0):
    """贴在墙上的纸：四角一点翘，可以歪，角上贴着胶带。"""
    r = a.rng
    f = r.uniform(0, 6)
    cx, cz, c, s_ = (x0 + x1) / 2, (z0 + z1) / 2, cos(tilt), sin(tilt)

    def fn(s, t):
        u, v = x0 + s * (x1 - x0) - cx, z0 + t * (z1 - z0) - cz
        e = np.clip((np.abs(s - .5) * 2) ** 4 * (np.abs(t - .5) * 2) ** 4, 0, 1) * curl * (1 + np.sin(s * 5 + t * 3 + f))
        return np.stack([cx + u * c - v * s_, y - e - .003 * np.sin(s * 7 + f), cz + u * s_ + v * c], 1)
    p = K.sheet(fn, 2, 3, 1, 1)
    a_, b, c_, d = rect
    p.uv = cuv(cell_, np.stack([a_ + p.uv[:, 0] * (c_ - a_), b + p.uv[:, 1] * (d - b)], 1))
    a.put(p, mat, "#FFFFFF", 0, k=1 + r.normal(0, .02, len(p.V)), occ=.3)
    if tape:
        for sx, sz in ((x0, z1), (x1, z1)):
            q = [(sx - .022, y - .004, sz - .012), (sx + .022, y - .004, sz - .020), (sx + .024, y - .004, sz + .010), (sx - .020, y - .004, sz + .018)]
            a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(), "paint", "#E9DDB4", .04, occ=.2)


def tag(a, i, x, z, y, w=.085, tilt=0.0, stick=True, lean=.0):
    """手写价牌：第 i 张，插一根竹签。"""
    h = w * 1.45
    c, s_ = cos(tilt), sin(tilt)
    q = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    P = [(x + u * c - v * s_, y + lean * v, z + u * s_ + v * c) for u, v in q]
    rc = ((i % 8) / 8 + .004, (1 - i // 8) / 2 + .01, (i % 8 + 1) / 8 - .004, (2 - i // 8) / 2 - .01)
    a.pic("tags", P, rc, mat="print", occ=.2)
    if stick:
        a.b(x - .005, x + .005, y + .002, y + .008, z - .12, z + .02, "#C9A66C", "wood", "k", 0)


def plate(a, cell_, x0, x1, z0, z1, y=-.02, rect=(0, 0, 1, 1), t=.014, back="#8E8A82", bolts=True, mat="print"):
    """搪瓷牌、铁皮牌：有厚度，四角螺钉。"""
    a.slab(x0, x1, y, y + t, z0, z1, back, "metal", .004, 0)
    a.front(cell_, x0 + .004, x1 - .004, z0 + .004, z1 - .004, y - .0015, rect, mat=mat, occ=.3)
    if bolts:
        for u in (x0 + .025, x1 - .025):
            for v in (z0 + .025, z1 - .025):
                a.b(u - .006, u + .006, y - .006, y, v - .006, v + .006, "#7A6A5C", "metal", "k", 0)


def lantern(a, x, y, z, cell_="lant_red", s=1.0, sway=.012, hook=.10, cap="#2E2826"):
    """灯笼：竹骨一棱一棱的鼓肚子，上下黑圈，夜里亮。z 是挂点。"""
    rr, h = .145 * s, .36 * s
    zt = z - hook
    n, m = 12, 7
    t = np.linspace(0, 1, m)
    prof = rr * (1 - .34 * np.abs(2 * t - 1) ** 2.6) * (1 + .028 * np.where(np.arange(m) % 2, 1, -1))
    ang = np.linspace(-pi, pi, n + 1)                                                          # u = .25 正对 −y
    V = [(x + q * cos(g), y + q * sin(g), zt - .035 * s - h * (1 - tt)) for tt, q in zip(t, prof) for g in ang]
    F, uv = [], []
    for j in range(m - 1):
        for i in range(n):
            F.append((j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i))
            uv += [(i / n, t[j]), ((i + 1) / n, t[j]), ((i + 1) / n, t[j + 1]), (i / n, t[j + 1])]
    sw = lambda P: sway * np.clip((z - np.asarray(P)[:, 2]) / (h + hook), 0, 1.2)
    a.put(K.Piece(V, F, None, cuv(cell_, np.array(uv))), "lit", "#FFFFFF", 0, k=np.repeat(1 + .05 * np.where(np.arange(m) % 2, 1, -1), n + 1), sway=sw(V), smooth=True, occ=.2)
    for zz, q in ((zt - .035 * s, 1), (zt - .035 * s - h - .035 * s, 1)):
        p = K.lathe([(rr * .60, 0), (rr * .64, .010 * s), (rr * .64, .030 * s), (rr * .56, .036 * s), (.001, .036 * s)], 10).move(x, y, zz)
        a.put(p, "paint", cap, 0, sway=sw(p.V), smooth=True)
    a.tube([(x, y, z), (x, y, zt)], .004, IRON, "metal", 3, False)
    p = K.tube([(x, y, zt - h - .07 * s), (x, y, zt - h - .16 * s)], [.010, .014], 4)
    a.put(p, "cloth", "#C9402E" if cell_ != "lant_tea" else "#5E7F54", 0, sway=sw(p.V))


def bulbs(a, pts, n=8, sag=.05, col="#FFEFC8", r_=.030, cord="#3A3C3A", hang=.05):
    """一串灯泡：垂着的电线，黑胶木灯座，小灯泡。pts 是几个挂点，段内平均分。"""
    pts = [A3(*p) for p in pts]
    for p, q in zip(pts[:-1], pts[1:]):
        t = np.linspace(0, 1, 7)
        P = p + (q - p) * t[:, None] - np.outer(sag * np.sin(pi * t), [0, 0, 1])
        a.tube(P, .006, cord, "paint", 3, False)
        m = max(1, int(round(n / (len(pts) - 1))))
        for i in range(m):
            v = (i + .5) / m
            c = p + (q - p) * v - A3(0, 0, sag * sin(pi * v))
            a.put(K.lathe([(.015, -hang), (.012, .002)], 5).move(*c), "paint", "#2E2C2A", 0, smooth=True)
            a.put(litball(r_, r_ * 1.25, 6, 4).move(*(c - A3(0, 0, hang + r_ * .8))), "lit", col if isinstance(col, str) else col[i % len(col)], 0, smooth=True, sway=.004)


def wire(a, pts, r_=.007, col="#34373A", sag=.0, n=6):
    pts = [A3(*p) for p in pts]
    out = [pts[0]]
    for p, q in zip(pts[:-1], pts[1:]):
        t = np.linspace(0, 1, n + 1)[1:] if sag else np.array([1.0])
        out += list(p + (q - p) * t[:, None] - np.outer(sag * np.sin(pi * t), [0, 0, 1]))
    a.tube(np.array(out), r_, col, "paint", 3, False)


# ============================================================================ 街上的小东西
def pot(a, x, y, z=0.0, r_=.13, h=.21, col="#B96F4E", tall=.34, n=26, leaf=LEAF, flower=None, size=.11, sway=.02, shape="bush", saucer=True, sq=False):
    """花盆：外翻的盆口、盆土、一圈水渍；shape 选圆丛、长叶、直立的枝。"""
    r = a.rng
    if sq:
        a.B(x - r_ * 1.5, x + r_ * 1.5, y - r_, y + r_, z, z + h, col, "paint", .014)
        a.b(x - r_ * 1.4, x + r_ * 1.4, y - r_ * .88, y + r_ * .88, z + h - .02, z + h + .004, "#5A4434", "stone", "bfklr")
    else:
        prof = [(r_ * .68, 0), (r_ * .92, h * .78), (r_ * 1.09, h * .80), (r_ * 1.10, h), (r_ * .90, h * .99), (r_ * .84, h * .84)]
        a.put(K.lathe(prof, 9, r, .012).move(x, y, z), "paint", col, .04, smooth=True, k=np.repeat([.78, .98, 1.02, 1.12, .8, .45], 9))
        a.put(T.disc((x, y, z + h * .86), r_ * .86, 8, "z"), "stone", "#5A4434", 0, occ=.3)
        if saucer and r_ > .125:
            a.put(K.lathe([(r_ * .9, 0), (r_ * 1.18, .024), (r_ * 1.0, .020)], 9).move(x, y, z), "paint", hexk(col, .85), 0, smooth=True)
    c = (x, y, z + h)
    if shape == "bush":
        for _ in range(5):
            t = r.uniform(0, TAU)
            a.tube([c, (x + r_ * .5 * cos(t), y + r_ * .5 * sin(t), z + h + tall * .5)], [.008, .004], "#6B5A3C", "wood", 3, False)
        T.bush(a, (x, y, z + h + tall * .42), (r_ * (1.75 if sq else 1.30), r_ * 1.25, tall * .56), int(n * 1.7), leaf, size * .80, sway, flower)
    elif shape == "blade":
        R.blades(a, x, y, z + h * .9, max(5, n // 3), tall * 1.2, size * .55, leaf, .75, r_ * .3, 4, sway=sway)
    else:
        for i in range(max(3, n // 12)):
            t, L = i * 2.4 + r.uniform(0, 1), tall * r.uniform(.75, 1.05)
            tip = A3(x + r_ * .8 * cos(t), y + r_ * .8 * sin(t), z + h + L)
            a.tube([(x + r_ * .2 * cos(t), y + r_ * .2 * sin(t), z + h * .9), tip], [.010, .005], "#7A6A48", "wood", 4, False)
            T.bush(a, tuple(tip - A3(0, 0, L * .22)), (r_ * .75, r_ * .75, L * .42), n // 2, leaf, size * .80, sway, flower)


def tuft(a, x, y, z=0.0, n=5, h=.14, cols=LEAF):
    """墙根钻出来的草。"""
    R.blades(a, x, y, z, n, h, .016, cols, .8, .015, 2, sway=.012)


def fruitbox(a, x, y, z, w=.62, d=.42, h=.20, kind="apple", col="#B08E64", yaw=0.0, tilt=.16, price=None, label=None, dense=1.0):
    """果箱：木条钉的箱子斜着摆，里面一颗颗真的水果蔬菜，插着手写价牌。"""
    r = a.rng
    with a.at((x, y, z), yaw):
        with a.at((0, 0, 0), R=rot(tilt, 0, 0)):
            for s in SIDES:
                for q in (0, 1):
                    a.b(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .014))), .012 + q * h * .50, .012 + q * h * .50 + h * .43, hexk(col, r.normal(1, .07)), "wood", "", .04, .5)
                for q in SIDES:
                    a.b(*sorted((q * w / 2, q * (w / 2 - .020))), *sorted((s * d / 2 * .98, s * (d / 2 - .035))), 0, h + .01, hexk(col, .88), "wood", "b", .03, .5)
                a.b(*sorted((s * w / 2, s * (w / 2 - .014))), -d / 2 + .02, d / 2 - .02, .012, h, hexk(col, r.normal(.96, .05)), "wood", "b", .03, .5)
            a.b(-w / 2 + .015, w / 2 - .015, -d / 2 + .015, d / 2 - .015, h * .45, h * .55, "#6B543E", "wood", "bfklr")
            if label is not None:
                a.front("produce", -w * .20, w * .20, .02, h * .93, -d / 2 - .004, (label / 3, 0, (label + 1) / 3, 1), mat="print", occ=.3)
            pal = dict(apple=("#D14A38", "#DB6047", "#C43E32"), mikan=("#EFA03A", "#E8912E", "#F2B050"), green=("#8FB057", "#7FA24A", "#A2BE66"), persimmon=("#DD7432", "#E5863F", "#D2682A"), potato=("#C9A36C", "#B98F5E", "#D4B27F"), eggplant=("#5B4068", "#6A4C78", "#4C3558"),
                       tomato=("#D9402F", "#E2553E", "#C93A2C"), peach=("#F0B09A", "#EFA08C", "#F6C6AE"))
            if kind in pal:
                R0 = dict(apple=.043, mikan=.036, persimmon=.042, potato=.040, tomato=.038, peach=.044, green=.046, eggplant=.036)[kind]
                R0 *= 1.24
                nx, ny = int((w - .04) / (R0 * 2.02)), int((d - .04) / (R0 * 1.95))
                for j in range(ny):
                    for i in range(nx - (j % 2)):
                        if r.random() > dense:
                            continue
                        cx, cy = (i - (nx - 1 - (j % 2)) / 2) * R0 * 2.04, (j - (ny - 1) / 2) * R0 * 1.95
                        s = r.uniform(.92, 1.08)
                        cc = pal[kind][int(r.integers(3))]
                        a.put(R.ball(R0 * s * (.72 if kind == "eggplant" else 1), R0 * s * (1.35 if kind == "eggplant" else 1), R0 * s * .92, 7, 4, -.55).move(cx, cy, h + .010 * r.random()), "paint", cc, .03, smooth=True, k=np.repeat([.62, .92, 1.08, 1.14], 7))
                        if kind in ("persimmon", "tomato", "eggplant", "apple") and (i + j) % 2 == 0:
                            t = r.uniform(0, 3)
                            q = [(cx + .022 * cos(t + k_ * TAU / 4), cy + .022 * sin(t + k_ * TAU / 4), h + R0 * .95) for k_ in range(4)]
                            a.put(K.Piece(q, [(0, 1, 2, 3)]), "plant", "#6E8F4A", .05, occ=.2)
            elif kind == "leafy":                                                               # 青菜、大葱、萝卜
                for i in range(int(w / .095)):
                    cx = -w / 2 + .06 + i * .095
                    a.turn([(.012, 0), (.030, .03), (.026, .15)], cx, -d * .30, h - .01, "#F1EFDD", "paint", 7, rot=(-1.25, 0, r.normal(0, .08)))
                    R.blades(a, cx, -d * .06, h, 5, .24, .070, ("#6E9D4C", "#82AE58", "#5C8B46"), .95, .01, 3, sway=.006)
            elif kind == "corn":
                for i in range(int(w / .085)):
                    cx = -w / 2 + .055 + i * .085
                    a.turn([(.010, 0), (.030, .04), (.032, .16), (.012, .25)], cx, -d * .34, h + .01, "#E9C04E", "paint", 7, rot=(-1.40, 0, r.normal(0, .05)))
                    R.blades(a, cx, -d * .05, h + .01, 3, .22, .060, ("#A9BE6A", "#93B058"), .9, .01, 3, sway=.004)
        if price is not None:
            tag(a, price, w * r.uniform(-.25, .25), h + .13 + d * tilt * .4, d * .10, .095, r.normal(0, .08))


def beercase(a, x, y, z=0.0, col="#D9A33E", yaw=0.0, bottles=True, w=.44, d=.36, h=.31):
    """塑料酒箱：四面开窗的筐，里面插着瓶子（只做露出来的瓶颈）。"""
    with a.at((x, y, z), yaw):
        for s in SIDES:
            for q in ((0, .075), (h - .085, h)):
                a.b(-w / 2, w / 2, *sorted((s * d / 2, s * (d / 2 - .016))), *q, col, "paint", "", .02, .7)
                a.b(*sorted((s * w / 2, s * (w / 2 - .016))), -d / 2, d / 2, *q, col, "paint", "", .02, .7)
            for u in np.linspace(-w / 2 + .02, w / 2 - .02, 5):
                a.b(u - .014, u + .014, *sorted((s * d / 2 * .985, s * (d / 2 - .014))), .07, h - .08, hexk(col, .93), "paint", "tb" + ("k" if s < 0 else "f"), .02)
            for u in np.linspace(-d / 2 + .02, d / 2 - .02, 4):
                a.b(*sorted((s * w / 2 * .985, s * (w / 2 - .014))), u - .014, u + .014, .07, h - .08, hexk(col, .93), "paint", "tb" + ("r" if s < 0 else "l"), .02)
        a.b(-w / 2 + .02, w / 2 - .02, -d / 2 + .02, d / 2 - .02, .07, h * (.55 if bottles else .30), "#4A3A2A", "paint", "b", 0, .1)
        if bottles:
            for i in range(4):
                for j in range(3):
                    if a.rng.random() < .85:
                        c = ("#6B4A2E", "#5C4028", "#4F7A56")[int(a.rng.integers(3))]
                        a.put(K.lathe([(.034, .20), (.013, .27), (.013, .318), (.016, .322), (.001, .338)], 5).move(-w / 2 + .065 + i * .105, -d / 2 + .07 + j * .11, 0), "paint", c, .04, smooth=True, k=np.repeat([1, 1.1, 1.1, 2.6, 2.8], 5))


def bench(a, x, y, w=1.7, d=.36, h=.42, col="#A07E5A", yaw=0.0, felt=None):
    """长凳：三块板子、八字腿、横档；felt 铺一块红毡。"""
    r = a.rng
    with a.at((x, y, 0), yaw):
        for i in range(3):
            q = -d / 2 + (i + .5) * d / 3
            T.beam(a, (-w / 2 + r.normal(0, .012), q, h - .02), (w / 2 + r.normal(0, .012), q, h - .02), d / 3 - .010, .042, "wood", hexk(col, r.normal(1, .08)), segs=3, bevel=.008)
        for s in SIDES:
            for t in SIDES:
                T.beam(a, (s * (w / 2 - .16), t * d * .30, h - .045), (s * (w / 2 - .10), t * d * .42, 0), .055, .055, "wood", hexk(col, .78), up=(0, 1, 0))
            T.beam(a, (s * (w / 2 - .13), -d * .36, .15), (s * (w / 2 - .13), d * .36, .15), .045, .040, "wood", hexk(col, .78))
        T.beam(a, (-w / 2 + .13, 0, .155), (w / 2 - .13, 0, .155), .045, .035, "wood", hexk(col, .82), segs=2)
        if felt:
            a.sheet(lambda s, t: np.stack([-w * .46 + .92 * w * s, -d * .62 + d * 1.24 * t, h + .006 - .13 * np.clip((np.abs(t - .5) * 2 - .78) / .22, 0, 1) ** 1.3 + .004 * np.sin(s * 9)], 1), 10, 8, None, 1, (w, d), "cloth", felt)


def cat(a, x, y, z, yaw=0.0, pose="sit", col="#D9924E", dark="#A8602E", white="#F4ECDC"):
    """猫：sit 端坐，loaf 揣着手趴着，sleep 蜷成一团。身子融成一体，花纹画在顶点上。"""
    e0 = (0, 0, 0)
    if pose == "sit":
        b = [((0, .05, .10), (.085, .105, .10), e0), ((0, .00, .19), (.070, .075, .12), (.25, 0, 0)), ((0, -.035, .27), (.052, .050, .07), e0)]
        for s in SIDES:
            b += [((s * .034, -.060, .11), (.022, .024, .11), e0), ((s * .036, -.082, .014), (.024, .034, .016), e0), ((s * .070, .055, .055), (.040, .075, .055), e0), ((s * .072, -.015, .015), (.026, .045, .017), e0)]
        head, tail = A3(0, -.062, .345), [(.03, .14, .03), (.12, .13, .02), (.15, .04, .02), (.12, -.05, .022), (.075, -.10, .024)]
    elif pose == "loaf":
        b = [((0, .03, .085), (.095, .155, .085), e0), ((0, -.09, .085), (.080, .075, .080), e0), ((0, -.115, .030), (.065, .055, .030), e0)]
        head, tail = A3(0, -.165, .165), [(.06, .16, .04), (.12, .11, .03), (.13, .0, .025), (.105, -.08, .025)]
    else:
        b = [((0, .0, .070), (.145, .115, .070), e0), ((.055, -.045, .065), (.085, .070, .060), e0), ((-.07, -.02, .062), (.075, .085, .058), e0)]
        head, tail = A3(-.045, -.115, .062), [(.12, .06, .035), (.155, -.03, .03), (.09, -.115, .028), (.0, -.155, .026)]
    b += [(tuple(head), (.062, .056, .052), e0), (tuple(head + [0, -.040, -.014]), (.032, .028, .022), e0)]
    for s in SIDES:
        b += [(tuple(head + [s * .026, -.022, -.012]), (.022, .026, .020), e0)]
    b += PG.limb(tail[0], tail[1], .022, .021, 4) + [c for p, q in zip(tail[1:-1], tail[2:]) for c in PG.limb(p, q, .021, .017, 4)]
    p = PG.blob(b, .0125, 560, 2)
    V = p.V
    lin = lambda h: tint("cloth", h)
    C = np.tile(lin(col), (len(V), 1))
    st = np.sin(V[:, 1] * 95 + np.sin(V[:, 0] * 30) * 1.2 + V[:, 2] * 25)
    C[(st > .55) & (V[:, 2] > .05)] = lin(dark)
    belly = (V[:, 1] < head[1] + .02) & (V[:, 2] < head[2] - .035) | (V[:, 2] < .025) | ((np.abs(V[:, 0] - head[0]) < .026) & (V[:, 1] < head[1] - .030) & (V[:, 2] < head[2] + .012))
    C[belly] = lin(white)
    with a.at((x, y, z), yaw):
        a.put(p.box_uv(a.rng), "cloth", M.base["cloth"], 0, k=C, smooth=True, occ=.5)
        for s in SIDES:                                                                        # 耳朵
            c = head + [s * .036, .006, .040]
            q = [c + [-.020, .0, 0], c + [.020, .0, 0], c + [s * .008, .004, .040], c + [0, .018, .002], c + [0, -.012, .002]]
            a.put(K.Piece(q, [(0, 4, 2), (4, 1, 2), (1, 3, 2), (3, 0, 2)]).box_uv(), "cloth", col, 0, occ=.2)
            if pose == "sit":
                a.put(R.ball(.0095, .005, .011, 6, 4).move(*(head + [s * .024, -.053, .008])), "paint", "#2B2A26", 0, smooth=True)
                a.put(R.ball(.003, .002, .003, 4, 3).move(*(head + [s * .024 - .003, -.059, .012])), "paint", "#FBF8EE", 0)
            else:
                a.b(*sorted((head[0] + s * .016, head[0] + s * .034)), head[1] - .056, head[1] - .049, head[2] + .004, head[2] + .008, "#3A2E28", "paint", "k", 0)
        a.put(R.ball(.007, .005, .005, 5, 3).move(*(head + [0, -.068, -.008])), "paint", "#C97A6E", 0)
        a.tube([head + [-.04, -.012, -.040], head + [0, -.046, -.046], head + [.04, -.012, -.040]], .006, "#C0432F", "cloth", 4, False)
        a.put(R.ball(.010, n=6, m=4).move(*(head + [0, -.052, -.052])), "metal", BRASS, 0, smooth=True)


def bike(a, x, y, yaw=0.0, col="#5F8F8C", lean=.10, basket=True, box=None, lite=False):
    """买菜车：弯梁、前筐、挡泥板、辐条、铃铛，支架撑着往一边歪。局部 −y 是车头。"""
    Rl, r = .325, a.rng
    with a.at((x, y, 0), yaw):
        with a.at(R=rot(0, lean, 0)):
            W = ((-.53, 0), (.50, 0))
            for cy, _ in W:
                g = np.linspace(0, TAU, 15 if lite else 17)
                a.put(K.tube(np.stack([0 * g, cy + Rl * np.cos(g), Rl + Rl * np.sin(g)], 1), .019, 4 if lite else 5, caps=False, up=(1, 0, 0)), "paint", "#3A3A3A", 0, smooth=True)
                a.put(K.tube(np.stack([0 * g, cy + (Rl - .026) * np.cos(g), Rl + (Rl - .026) * np.sin(g)], 1), .009, 3, caps=False, up=(1, 0, 0)), "metal", "#C9CCC8", 0, smooth=True)
                for i in range(8):
                    t = i * TAU / 8
                    if lite:                                                                    # 辐条用两面的细片
                        q, e, o = A3((.018 * (-1) ** i), cy, Rl), A3(0, cy + (Rl - .03) * cos(t + .1), Rl + (Rl - .03) * sin(t + .1)), A3(0, -sin(t), cos(t)) * .003
                        a.put(K.Piece([q - o, q + o, e + o, e - o], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "metal", "#D6D8D4", 0)
                        continue
                    a.bar((.018 * (-1) ** i, cy + .02 * cos(t), Rl + .02 * sin(t)), (0, cy + (Rl - .03) * cos(t + .1), Rl + (Rl - .03) * sin(t + .1)), .004, .004, "#D6D8D4", "metal", caps=False)
                a.put(K.lathe([(.026, -.035), (.026, .035), (.001, .036)], 7).turn(0, pi / 2, 0).move(0, cy, Rl), "metal", "#B4B8B6", 0, smooth=True)
                g = np.linspace(-.35, 2.5, 8) if cy > 0 else np.linspace(.55, 3.1, 8)
                fr = np.stack([0 * g, cy + (Rl + .034) * np.cos(g), Rl + (Rl + .034) * np.sin(g)], 1)
                V = np.concatenate([fr + [-.030, 0, 0], fr + [.030, 0, 0]])
                F = [(i, i + 1, 9 + i, 8 + i) for i in range(7)]
                a.put(K.Piece(np.concatenate([V, V]), F + [tuple(16 + q for q in f[::-1]) for f in F]).box_uv(), "metal", col, 0, smooth=True)
            H, S_, BB, RW, FW = A3(0, -.36, .80), A3(0, .17, .56), A3(0, .07, .29), A3(0, .50, Rl), A3(0, -.53, Rl)
            for p, rr in (([H - [0, 0, .06], (0, -.20, .46), BB], .021), ([H - [0, 0, .16], (0, -.16, .36), BB + [0, .0, .03]], .015), ([BB, S_, (0, .20, .74)], .017), ([S_ + [0, 0, .02], RW], .010), ([BB, RW], .011), ([(0, -.32, .96), H, (0, -.44, .56), FW], .015)):
                a.tube(p, rr, col, "metal", 5 if lite else 6)
            a.B(-.066, .066, .10, .34, .745, .80, "#4A3A32", "cloth", .022) if lite else a.puff(-.070, .070, .10, .34, .745, .81, "#4A3A32", "cloth")
            a.tube([(-.27, -.12, .99), (-.25, -.22, 1.00), (-.10, -.32, .99), (0, -.33, .97), (.10, -.32, .99), (.25, -.22, 1.00), (.27, -.12, .99)], .010, "#C9CCC8", "metal", 5)
            for s in SIDES:
                a.tube([(s * .268, -.20, .998), (s * .275, -.09, .988)], .016, "#4A3A32", "paint", 6)
                a.tube([(s * .20, -.27, .985), (s * .24, -.29, .965)], .005, "#C9CCC8", "metal", 3, False)
                a.bar((s * .085, .07 + s * .09, .29 - s * .11), (s * .085, .07, .29), .020, .012, "#B4B8B6", "metal")
                a.b(s * .13 - .045, s * .13 + .045, .07 + s * .09 - .03, .07 + s * .09 + .03, .285 - s * .11, .305 - s * .11, "#3A3A3A", "paint")
            a.b(.040, .052, .0, .48, .235, .345, col, "metal")
            a.put(R.ball(.026, n=7, m=4).move(-.17, -.28, 1.015), "metal", "#D6D8D4", 0, smooth=True)
            a.tube([(.03, .44, .20), (.17, .50, .012), (.18, .46, .010)], .009, "#B4B8B6", "metal", 4)
            for s in SIDES:                                                                      # 后架
                a.tube([(s * .07, .22, .70), (s * .075, .66, .70)], .008, "#B4B8B6", "metal", 4)
                a.tube([(s * .07, .60, .70), (s * .03, .50, Rl)], .007, "#B4B8B6", "metal", 4, False)
            for q in (.30, .42, .54, .64):
                a.b(-.07, .07, q - .008, q + .008, .695, .707, "#B4B8B6", "metal")
            a.b(-.028, .028, .695, .715, .56, .62, "#D9402F", "paint")
            a.put(R.ball(.045, .05, .045, 7 if lite else 8, 4 if lite else 5).move(0, -.50, .72), "metal", "#D6D8D4", 0, smooth=True)
            if basket:                                                                          # 前筐：铁丝编的
                zb, zt = .74, .98
                lo, hi = [(-.13, -.66), (.13, -.66), (.13, -.44), (-.13, -.44)], [(-.18, -.74), (.18, -.74), (.18, -.41), (-.18, -.41)]
                for k_ in range(4):
                    p, q, P, Q = lo[k_], lo[(k_ + 1) % 4], hi[k_], hi[(k_ + 1) % 4]
                    a.bar((*P, zt), (*Q, zt), .016, .016, "#D9D5C6", "metal")
                    a.bar((*p, zb), (*q, zb), .010, .010, "#D9D5C6", "metal")
                    for v in (.5,) if lite else (.33, .66):
                        a.bar((*lerp(A3(*p), A3(*P), v), lerp(zb, zt, v)), (*lerp(A3(*q), A3(*Q), v), lerp(zb, zt, v)), .006, .006, "#D9D5C6", "metal", caps=False)
                    for v in np.linspace(0, 1, 5 if lite else 6)[:-1]:
                        if lite:
                            b0, b1, o = A3(*lerp(A3(*p), A3(*q), v), zb), A3(*lerp(A3(*P), A3(*Q), v), zt), unit(A3(*q, 0) - A3(*p, 0)) * .0035
                            a.put(K.Piece([b0 - o, b0 + o, b1 + o, b1 - o], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "metal", "#D9D5C6", 0)
                            continue
                        a.bar((*lerp(A3(*p), A3(*q), v), zb), (*lerp(A3(*P), A3(*Q), v), zt), .006, .006, "#D9D5C6", "metal", caps=False)
                a.b(-.12, .12, -.65, -.45, zb, zb + .012, "#B9B5A6", "metal", "b")
            if box:                                                                             # 后架上绑一只箱子
                a.B(-.19, .19, .24, .66, .715, .98, box, "wood", .010)
                a.b(-.196, .196, .30, .33, .712, .985, "#3A3A3A", "cloth", "b", 0)
                a.b(-.196, .196, .56, .59, .712, .985, "#3A3A3A", "cloth", "b", 0)


def gacha(a, x, y, z=0.0, col="#C9402E", yaw=0.0, base=True):
    """扭蛋机：铁皮身、透明罩里一堆彩蛋、旋钮、出蛋口。"""
    w, d = .36, .34
    with a.at((x, y, z), yaw):
        if base:
            for s in SIDES:
                for t in SIDES:
                    a.bar((s * .14, t * .13, 0), (s * .14, t * .13, .34), .026, .026, "#8E9290", "metal", up=(0, 1, 0))
            a.b(-.15, .15, -.14, .14, .14, .16, "#8E9290", "metal")
        z0 = .34 if base else 0
        a.B(-w / 2, w / 2, -d / 2, d / 2, z0, z0 + .30, col, "paint", .020)
        a.b(-w / 2 + .015, w / 2 - .015, -d / 2 + .015, d / 2 - .015, z0 + .30, z0 + .62, "#DCE6E3", "paint", "btfk")
        a.front("gacha", -w / 2 + .012, w / 2 - .012, z0 + .30, z0 + .615, -d / 2 + .012, (0, 0, .5, .96), mat="print", occ=.2)
        a.back("gacha", -w / 2 + .012, w / 2 - .012, z0 + .30, z0 + .615, d / 2 - .012, (0, 0, .5, .96), mat="print", occ=.2)
        glints(a, -w / 2 + .03, w / 2 - .03, z0 + .32, z0 + .60, -d / 2 + .004, 2, seed=int(x * 50))
        for s in SIDES:
            for t in SIDES:
                a.b(*sorted((s * w / 2, s * (w / 2 - .018))), *sorted((t * d / 2, t * (d / 2 - .018))), z0 + .29, z0 + .63, "#D6D8D4", "metal", "bt", .02, .5)
        a.B(-w / 2 - .008, w / 2 + .008, -d / 2 - .008, d / 2 + .008, z0 + .615, z0 + .675, col, "paint", .016)
        a.front("gacha", -.13, .13, z0 + .145, z0 + .285, -d / 2 - .003, (.5, 0, 1, 1), mat="print", occ=.2)
        a.put(K.lathe([(.050, 0), (.050, .012), (.030, .018), (.030, .030), (.001, .032)], 10).turn(pi / 2, 0, 0).move(-.07, -d / 2, z0 + .080), "metal", "#D6D8D4", 0, smooth=True)
        a.b(-.078, -.062, -d / 2 - .048, -d / 2 - .026, z0 + .045, z0 + .115, "#EDEFEA", "metal")
        a.b(.02, .14, -d / 2 - .004, -d / 2 + .01, z0 + .025, z0 + .125, "#2E3234", "paint", "k")
        a.b(.015, .145, -d / 2 - .030, -d / 2, z0 + .015, z0 + .030, "#8E9290", "metal", "k")


def broom(a, x, y, z=0.0, lean=(.0, .16), h=1.30, head="#C9A25C"):
    """竹扫帚靠着墙。"""
    p, q = A3(x, y, z + .02), A3(x + lean[0], y + lean[1], z + h)
    d = unit(q - p)
    a.tube([p + d * .30, q], .013, "#B99C5E", "wood", 6)
    r = a.rng
    for i in range(18):
        t, w = i * 2.4, .070 * math.sqrt((i + .5) / 18)
        o = A3(cos(t) * w * 1.5, sin(t) * w * .7, 0)
        b = p + o + r.normal(0, .006, 3) * [1, 1, 0]
        T.bar(a, tuple(b), tuple(p + d * .42 + o * .14), .013, .008, "wood", hexk(head, r.normal(1, .12)), caps=False)
    for v in (.34, .39):
        a.put(K.lathe([(.024, -.010), (.026, 0), (.024, .010)], 7).turn(K.frame(d, (0, 1, 0)) @ rot(0, pi / 2, 0)).move(*(p + d * v)), "cloth", "#B5432F", 0, smooth=True)


def bucket(a, x, y, z=0.0, r_=.13, h=.23, col="#8FA3A8", mat="metal", water=True):
    a.put(K.lathe([(r_ * .78, 0), (r_ * .97, h * .95), (r_ * 1.04, h * .96), (r_ * 1.02, h), (r_ * .93, h * .97), (r_ * .88, h * .70)], 10).move(x, y, z), mat, col, .02, smooth=True, k=np.repeat([.8, 1.0, 1.1, 1.12, .7, .5], 10))
    a.put(T.disc((x, y, z + h * .72), r_ * .90, 10, "z"), "paint", "#6E98A6" if water else "#4A4640", 0, occ=.3)
    for zz in (.18, .80):
        a.put(K.lathe([(r_ * (.78 + .20 * zz) + .003, h * zz - .006), (r_ * (.78 + .20 * zz) + .003, h * zz + .006)], 10).move(x, y, z), mat, hexk(col, .86), 0, smooth=True)
    t = np.linspace(0, pi, 7)
    a.tube(np.stack([x + r_ * np.cos(t), y - .55 * r_ * np.sin(t), z + h * .95 - .02 * np.sin(t)], 1), .005, IRON, "metal", 4, False)


def outdoor(a, x, y, z=0.0, yaw=0.0, col="#DAD6C8", feet=True, duct=None, lite=False):
    """空调外机：格栅、扇叶、侧面检修盖，水泥脚块；duct 是冷媒管爬墙的高度。"""
    with a.at((x, y, z), yaw):
        h0 = .09 if feet else 0
        a.B(-.39, .39, -.15, .15, h0, h0 + .58, col, "paint", .022)
        a.put(T.disc((-.10, -.153, h0 + .30), .225, 18), "paint", "#474C4E", 0, occ=.3)
        for i in range(4):
            t = i * pi / 2 + .4
            q = A3(-.10, -.156, h0 + .30)
            u, v = A3(cos(t), 0, sin(t)), A3(-sin(t), 0, cos(t))
            a.put(K.Piece([q + u * .04 - v * .02, q + u * .20 - v * .055, q + u * .20 + v * .055, q + u * .04 + v * .02], [(0, 1, 2, 3)]).box_uv(), "paint", "#8E9694", 0, occ=.2)
        for rr in (.228,) if lite else (.10, .165, .228):
            g = np.linspace(0, TAU, 13)
            a.put(K.tube(np.stack([-.10 + rr * np.cos(g), 0 * g - .163, h0 + .30 + rr * np.sin(g)], 1), .004, 3, caps=False, up=(0, 1, 0)), "metal", "#C9C7BC", 0, smooth=True)
        for t in (0, pi / 3, -pi / 3):
            a.bar((-.10 - .225 * cos(t), -.166, h0 + .30 - .225 * sin(t)), (-.10 + .225 * cos(t), -.166, h0 + .30 + .225 * sin(t)), .008, .006, "#C9C7BC", "metal", up=(0, -1, 0), caps=False)
        a.slab(.20, .36, -.158, -.148, h0 + .08, h0 + .50, hexk(col, .95), "paint", .006)
        for k_ in range(5):
            a.b(.391, .396, -.10, .10, h0 + .16 + k_ * .07, h0 + .175 + k_ * .07, "#8E8B80", "paint", "l", 0)
        if feet:
            for q in (-.28, .28):
                a.B(q - .05, q + .05, -.18, .18, 0, .09, "#A9A498", "stone", .012)
        if duct:
            a.B(.12, .20, .15, .22, h0 + .30, duct, "#D9D2BE", "paint", .014)
            a.B(.10, .22, .12, .24, duct - .02, duct + .12, "#D9D2BE", "paint", .020)
            a.tube([(.16, .14, h0 + .36), (.28, .17, h0 + .34), (.35, .13, h0 + .26)], .020, "#E9E2D0", "cloth", 5, False)
            a.tube([(.10, .17, h0 + .2), (.06, .10, .03), (.02, -.24, .015)], .010, "#9AA39F", "paint", 4, False)


def gasset(a, x, y, z=0.0, n=2):
    """煤气罐一排：罐肩、护圈、阀门、橡皮管接到墙上的表，铁链拴着。"""
    for i in range(n):
        c = (x + i * .40, y, z)
        a.put(K.lathe([(.12, 0), (.165, .02), (.170, .10), (.176, .11), (.176, .90), (.150, 1.00), (.06, 1.07), (.04, 1.08)], 10).move(*c), "metal", hexk("#B4B7B4", a.rng.normal(1, .05)), 0, smooth=True, k=np.repeat([.6, .75, .85, .95, 1.05, 1.1, .95, .9], 10))
        a.put(K.lathe([(.095, 1.04), (.100, 1.16), (.090, 1.16), (.085, 1.05)], 8).move(*c), "metal", "#A3A7A4", 0, smooth=True)
        a.tube([(c[0], c[1], z + 1.07), (c[0], c[1], z + 1.14)], .020, BRASS, "metal", 6)
        a.tube([(c[0], c[1] + .01, z + 1.12), (c[0] + .09, c[1] - .05, z + 1.26), (c[0] + .16, c[1] - .13, z + 1.36)], .009, "#C97A4A", "paint", 4, False)
    g = np.linspace(x - .20, x + (n - 1) * .40 + .20, 9)
    a.tube(np.stack([g, y + .182 - 0 * g, z + .74 - .03 * np.sin((g - g[0]) / (g[-1] - g[0]) * pi * n) ** 2], 1), .008, IRON, "metal", 3, False)


def meterbox(a, x, z=1.55, pipe_to=None):
    """电表：灰壳、玻璃罩里的刻度盘，上下两根线管。"""
    a.B(x - .13, x + .13, -.10, 0, z, z + .34, "#C9C5B6", "paint", .014)
    a.put(K.lathe([(.095, 0), (.095, .035), (.080, .055), (.001, .058)], 14).turn(pi / 2, 0, 0).move(x, -.10, z + .21), "paint", "#DDE5E2", 0, smooth=True)
    a.put(K.Piece([(x + .068 * cos(t), -.160, z + .21 + .068 * sin(t)) for t in np.arange(12) * TAU / 12], [tuple(range(12))], None, cuv("scale", [(.5 + .5 * cos(t), .5 + .5 * sin(t)) for t in np.arange(12) * TAU / 12])), "print", "#FFFFFF", 0, occ=.2)
    a.b(x - .07, x + .07, -.104, -.10, z + .03, z + .08, "#8E8B80", "paint", "k", 0)
    a.tube([(x - .05, -.04, z + .34), (x - .05, -.04, pipe_to or z + 1.2)], .016, "#B9B4A4", "paint", 6, False)
    a.tube([(x + .06, -.04, z), (x + .06, -.04, z - .75)], .016, "#B9B4A4", "paint", 6, False)


def letterbox(a, x, z, col="#B5432F"):
    a.B(x - .16, x + .16, -.13, 0, z, z + .24, col, "metal", .016)
    a.b(x - .12, x + .12, -.134, -.128, z + .155, z + .180, "#2E2A28", "paint", "k", 0)
    a.B(x - .175, x + .175, -.15, .0, z + .235, z + .262, hexk(col, .85), "metal", .008)
    a.front("post", x - .045, x + .045, z + .03, z + .13, -.1325, mat="print", occ=.2)


def sudare(a, x0, x1, z0, z1, y=-.10, col="#C9A86A", n=26, roll=True):
    """竹帘：细竹篾一根根，四道编绳，上面卷起一截。"""
    r = a.rng
    for i in range(n):
        z = lerp(z1, z0, (i + .5) / n)
        a.bar((x0 + r.normal(0, .006), y + .006 * sin(i * .5), z), (x1 + r.normal(0, .006), y + .006 * sin(i * .5), z), (z1 - z0) / n * .62, .006, hexk(col, r.normal(1, .10)), "wood", caps=False, sway=.012 * (i / n))
    for u in np.linspace(x0 + .10, x1 - .10, 4):
        a.b(u - .006, u + .006, y - .010, y - .004, z0, z1, "#7A5A3C", "cloth", "k", 0)
    a.tube([(x0 - .04, y, z1 + .02), (x1 + .04, y, z1 + .02)], .016, "#B08C54", "wood", 6)
    if roll:
        a.tube([(x0, y, z0 - .03), (x1, y, z0 - .03)], .034, col, "wood", 7)


def climb(a, pts, n=40, col=LEAF, flower=None, size=.10, sway=.02, thick=.012, off=.05):
    """贴墙爬的藤：主茎加一片片叶子，零星开花。"""
    P = np.array(pts, float)
    a.tube(P, np.linspace(thick, thick * .5, len(P)), "#6E5842", "wood", 4, False)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    r = a.rng
    for i in range(n):
        u = s[-1] * r.random() ** .8
        c = np.array([np.interp(u, s, P[:, k_]) for k_ in range(3)]) + r.normal(0, 1, 3) * [.11, .02, .11] + [0, -off * r.random(), 0]
        t, L = r.uniform(0, TAU), size * r.uniform(.7, 1.25)
        dirn = A3(cos(t), -.25, sin(t) - .45)
        dirn = unit(dirn)
        side = unit(np.cross(dirn, [0, -1, .2]))
        fl = flower is not None and i % 5 == 0
        if fl:                                                                                 # 喇叭花
            c = c + [0, -.045, 0]
            R0 = size * .52
            V = [c + [R0 * cos(g), -.012, R0 * sin(g)] for g in np.arange(7) * TAU / 7] + [c + [0, .035, 0]]
            a.put(K.Piece(V, [(k_, (k_ + 1) % 7, 7) for k_ in range(7)]), "plant", flower if isinstance(flower, str) else flower[i // 5 % len(flower)], .05, k=np.r_[np.full(7, 1.05), 1.9], sway=sway, nrm=np.tile([0, -.8, .6], (8, 1)))
        else:
            V = [c - dirn * L * .45, c - dirn * L * .15 + side * L * .42, c + dirn * L * .6, c - dirn * L * .15 - side * L * .42]
            a.put(K.Piece(V, [(0, 1, 2, 3)]), "plant", col[int(r.integers(len(col)))], .07, sway=sway * np.array([.4, .8, 1, .8]), nrm=np.tile(unit(A3(dirn[0] * .3, -.75, .62)), (4, 1)))


# ============================================================================ 橱窗：洞口往里 0.24 m 的一格，后面是画出来的店堂，前面摆真的货
def fooditem(a, i, x, y, z):
    """食堂的蜡样：汤面、天妇罗盖饭、咖喱、定食、刨冰、汽水。"""
    r = a.rng
    k = i % 7
    if k in (0, 3):                                                                           # 汤面
        c = ("#38557A", "#B5432F")[k // 3]
        a.put(K.lathe([(.030, 0), (.036, .012), (.082, .050), (.090, .076), (.082, .076), (.074, .060)], 10).move(x, y, z), "paint", c, 0, smooth=True)
        a.put(T.disc((x, y, z + .066), .080, 10, "z"), "paint", "#C98A4A" if k else "#E3C48A", 0, occ=.2)
        for q in range(3):
            t = r.uniform(0, TAU)
            a.tube([(x + .055 * cos(t + s) * (.4 + .5 * s), y + .055 * sin(t + s) * (.4 + .5 * s), z + .068 + .008 * sin(s * 3)) for s in (0, .5, 1.0, 1.4)], .0055, "#F4E6BE", "paint", 3, False)
        for q, cc in enumerate(("#F6F1E4", "#D9683F", "#7E9C4E")):
            a.put(R.ball(.020, .020, .010, 6, 4).move(x + .034 * cos(q * 2.1 + i), y + .034 * sin(q * 2.1 + i) - .01, z + .076), "paint", cc, 0, smooth=True)
        a.put(K.Piece([(x + .04, y + .02, z + .06), (x + .085, y + .03, z + .13), (x + .055, y + .05, z + .14), (x + .02, y + .04, z + .07)], [(0, 1, 2, 3)]).box_uv(), "paint", "#2F3A34", 0)
    elif k == 1:                                                                              # 天丼
        a.put(K.lathe([(.034, 0), (.040, .010), (.076, .040), (.084, .070), (.074, .066)], 9).move(x, y, z), "paint", "#2E2A28", 0, smooth=True)
        a.put(R.ball(.074, .074, .030, 8, 3, 0).move(x, y, z + .062), "paint", "#F6F2E6", 0, smooth=True)
        for q in range(3):
            a.b(x - .055 + q * .036, x - .022 + q * .036, y - .060, y + .045, z + .080, z + .106, "#E0A44C", "paint", "b", .05, .5)
            a.put(R.ball(.012, .016, .010, 5, 3).move(x - .037 + q * .036, y + .055, z + .098), "paint", "#D9583B", 0)
    elif k == 2:                                                                              # 咖喱饭
        a.put(K.lathe([(.055, 0), (.108, .016), (.100, .018), (.060, .008)], 10).move(x, y, z), "paint", "#F1EFE6", 0, smooth=True)
        a.put(R.ball(.050, .056, .034, 8, 4, 0).move(x - .030, y, z + .010), "paint", "#F8F4E8", 0, smooth=True)
        a.put(R.ball(.056, .052, .020, 8, 4, 0).move(x + .034, y, z + .010), "paint", "#9A5A2A", 0, smooth=True)
        for q in range(3):
            a.put(R.ball(.013, .013, .010, 5, 3).move(x + .02 + .02 * q, y - .02 + .018 * (q % 2), z + .032), "paint", ("#E08A3A", "#E9D08A", "#E08A3A")[q], 0)
    elif k == 4:                                                                              # 定食托盘
        a.B(x - .135, x + .135, y - .080, y + .080, z, z + .012, "#4A332A", "wood", .004)
        R.bowl(a, x - .080, y - .030, z + .012, .038, .036, "#B5432F", "#F6F2E6", .016)
        R.bowl(a, x + .080, y - .032, z + .012, .036, .034, "#2E2A28", "#C98A4A", .002)
        a.put(K.lathe([(.040, 0), (.066, .010), (.040, .008)], 11).move(x, y + .022, z + .012), "paint", "#DDE6E6", 0, smooth=True)
        a.b(x - .050, x + .045, y + .002, y + .040, z + .020, z + .040, "#C9854A", "paint", "b", .05, .5)
    elif k == 5:                                                                              # 刨冰
        a.put(K.lathe([(.034, 0), (.012, .010), (.010, .034), (.050, .060), (.062, .082), (.054, .078)], 8).move(x, y, z), "paint", "#BFDDE2", 0, smooth=True)
        a.put(R.ball(.056, .056, .072, 8, 4, 0).move(x, y, z + .076), "paint", "#F4F8F8", .02, smooth=True)
        a.put(R.ball(.044, .044, .040, 7, 3, 0).move(x, y, z + .112), "paint", "#E3506A", 0, smooth=True)
    else:                                                                                     # 蜜瓜汽水
        a.put(K.lathe([(.030, 0), (.030, .006), (.008, .012), (.010, .030), (.030, .050), (.036, .125), (.032, .118)], 7).move(x, y, z), "paint", "#5FB87A", 0, smooth=True)
        a.put(R.ball(.026, .026, .024, 7, 4).move(x, y, z + .130), "paint", "#F8F2DE", 0, smooth=True)
        a.put(R.ball(.010, n=5, m=3).move(x + .006, y - .012, z + .156), "paint", "#D9402F", 0)
        a.bar((x + .010, y, z + .09), (x + .038, y + .006, z + .190), .006, .006, "#F3EAD2", "paint", caps=False)


def goodsrow(a, kind, x0, x1, y, z, hmax=.30, seed=0):
    """一层货：从左摆到右。kind 决定摆什么。"""
    r = a.rng
    x = x0
    i = seed
    while True:
        if kind == "food":
            w = .235 if i % 7 != 4 else .30
            if x + w > x1:
                break
            fooditem(a, i, x + w / 2, y, z)
            tag(a, i % 16, x + w / 2 + .05, z + .006, y - .105, .042, 0, False)
        elif kind == "tins":                                                                  # 茶叶罐
            w = .120
            if x + w > x1:
                break
            q = .046 * r.uniform(.9, 1.1)
            h = r.uniform(.13, .19)
            c = ("#2F6F5E", "#B5432F", "#D9A441", "#3F5A78", "#7A4A5E", "#6E8F4E")[i % 6]
            a.put(K.lathe([(q, 0), (q, h), (q * 1.06, h), (q * 1.06, h + .032), (q * .3, h + .040), (.001, h + .040)], 10).move(x + w / 2, y, z), "paint", c, 0, smooth=True)
            g = np.linspace(-1.0, 1.0, 5)
            V = [(x + w / 2 + (q + .0015) * sin(t), y - (q + .0015) * cos(t), z + zz) for zz in (h * .15, h * .86) for t in g]
            p = K.Piece(V, [(s, s + 1, 6 + s, 5 + s) for s in range(4)])
            p.uv = cuv("tins", [((i % 6 + u) / 6, v) for s in range(4) for u, v in ((s / 4, .02), ((s + 1) / 4, .02), ((s + 1) / 4, .98), (s / 4, .98))])
            a.put(p, "lit", "#FFFFFF", 0, smooth=True, occ=.2)
        elif kind == "tea_bowls":
            w = .135
            if x + w > x1:
                break
            c = ("#5E7F6A", "#8C4A36", "#E4DCC6", "#38557A", "#3A3632", "#B08A5A")[i % 6]
            if i % 3 == 1:
                R.teapot(a, x + w / 2 + .01, y, z, .75, c)
            else:
                a.put(K.lathe([(.026, 0), (.030, .008), (.050, .030), (.054, .074), (.048, .072), (.040, .02)], 11).move(x + w / 2, y, z), "paint", c, 0, smooth=True, k=np.repeat([.7, .8, 1, 1.12, .8, .5], 11))
            x += .02
        elif kind == "ceramic":
            w = .15
            if x + w > x1:
                break
            c = ("#E9E4D6", "#4F7F8C", "#B9704E", "#DDE6E2", "#3F5A78")[i % 5]
            p = ([(.035, 0), (.060, .05), (.050, .12), (.018, .16), (.022, .19), (.016, .19)], [(.050, 0), (.058, .10), (.050, .10)], [(.03, 0), (.065, .03), (.070, .07), (.060, .06)])[i % 3]
            a.put(K.lathe(p, 11).move(x + w / 2, y, z), "paint", c, 0, smooth=True)
        elif kind == "sacks":                                                                 # 米袋
            w = .26
            if x + w > x1:
                break
            h = min(.34, hmax)
            a.puff(x + .01, x + w - .01, y - .065, y + .065, z, z + h, ("#EDE3C8", "#E3D3AC", "#F1EADA")[i % 3], "paint", 2, .40)
            a.front("sack", x + .045, x + w - .045, z + h * .18, z + h * .80, y - .068, mat="lit", occ=.2)
            a.tube([(x + w / 2 - .05, y, z + h + .004), (x + w / 2, y - .01, z + h + .022), (x + w / 2 + .05, y, z + h + .004)], .010, "#B5432F" if i % 2 else "#54788C", "paint", 5)
        elif kind == "bins":                                                                  # 斜口米箱
            w = .30
            if x + w > x1:
                break
            c = ("#F6F1E0", "#E9DDB8", "#C98F5A", "#7A4A3A")[i % 4]
            a.b(x + .008, x + w - .008, y - .09, y + .09, z, z + .15, ("#B98F5E", "#AE8454")[i % 2], "wood", "b")
            a.put(R.ball(w * .44, .080, .05, 9, 4, 0).move(x + w / 2, y, z + .145), "paint", c, .02, smooth=True)
            tag(a, (9, 13, 0, 8)[i % 4], x + w / 2, z + .19, y + .02, .06, 0, True)
        elif kind == "cans":
            w = .082
            if x + w > x1:
                break
            can(a, x + w / 2, y, z, i % 8, .033, .115)
        elif kind == "boxes":
            w, h = r.uniform(.08, .15), r.uniform(.10, min(.22, hmax))
            if x + w > x1:
                break
            c = ("#C9583F", "#E3B24C", "#5C8F86", "#F1EADA", "#7E9C5A", "#54788C", "#D98C5F")[int(r.integers(7))]
            a.b(x, x + w - .008, y - .05, y + .05, z, z + h, c, "paint", "b", .02, .4)
            a.b(x + .012, x + w - .020, y - .0525, y - .049, z + h * .30, z + h * .78, "#F6EFDD", "paint", "k", 0)
            a.b(x + .020, x + w - .028, y - .0540, y - .051, z + h * .46, z + h * .60, hexk(c, .8), "paint", "k", 0)
        elif kind == "bottles":
            w = .085
            if x + w > x1:
                break
            c = ("#6B4A2E", "#4F7A56", "#C9D6D2", "#3F6C82")[i % 4]
            R.bottle(a, x + w / 2, y, z, .032, .24, c, "#D9B45C", 8)
            a.b(x + w / 2 - .022, x + w / 2 + .022, y - .0345, y - .030, z + .05, z + .11, "#F6EFDD", "paint", "k", 0)
        elif kind == "covers":                                                                # 摊开封面的书
            w = .165
            if x + w > x1:
                break
            q = i % 8
            P = [(x + .006, y - .02, z + .004), (x + w - .006, y - .02, z + .004), (x + w - .006, y + .055, z + .215), (x + .006, y + .055, z + .215)]
            a.pic("covers", P, ((q % 4) / 4, .5 - q // 4 * .5, (q % 4 + 1) / 4, 1 - q // 4 * .5), mat="lit", occ=.2)
            a.b(x + .004, x + w - .004, y - .03, y - .018, z, z + .018, "#8A6242", "wood", "k", 0)
        elif kind == "books":
            L = x1 - x0
            name = ("books1", "books2", "books3")[i % 3]
            h = .235
            s0 = r.uniform(0, .3)
            a.front(name, x0, x1, z, z + h * .9, y - .05, (s0, 0, min(1, s0 + L / (h * ATLAS[name][2] / ATLAS[name][3])), .9), mat="lit", occ=.2)
            a.b(x0, x1, y - .05, y + .05, z, z + h * .9 - .004, "#D3C6A8", "paint", "bfk", 0)
            break
        elif kind == "vases":                                                                 # 花桶
            w = .235
            if x + w > x1:
                break
            flowerbucket(a, x + w / 2, y, z, .078, .15, i, min(hmax, .34), 6)
        else:
            raise ValueError(kind)
        x += w
        i += 1


FLO = (("#E9596A", "#F08A94"), ("#F6D65C", "#F2B93E"), ("#F6F2E8", "#EDE6F2"), ("#B98AC0", "#9A74B4"), ("#F2A0B4", "#F9CBD6"), ("#6F8FCB", "#8FA9DC"), ("#F08A4A", "#F6B27A"), ("#D9402F", "#E2604A"))


def flowerbucket(a, x, y, z, r_=.10, h=.21, i=0, tall=.40, n=9, metal=True):
    c = ("#8FA9A8", "#C98A6A", "#E9E4D6", "#7F9DB4", "#A9ADA6")[i % 5]
    a.put(K.lathe([(r_ * .74, 0), (r_ * 1.0, h * .95), (r_ * 1.05, h), (r_ * .92, h * .97), (r_ * .85, h * .7)], 9).move(x, y, z), "metal" if metal and i % 3 == 0 else "paint", c, .02, smooth=True, k=np.repeat([.78, 1, 1.12, .7, .4], 9))
    R.blades(a, x, y, z + h * .75, 5, tall * .85, .050, LEAF, .75, r_ * .3, 2, sway=.012)
    pal, r = FLO[(i * 3 + 1) % 8], a.rng
    for q in range(n):
        t, u = q * 2.39996 + i, math.sqrt((q + .5) / n)
        o = A3(cos(t) * u * r_ * 1.25, sin(t) * u * r_ * 1.25, tall * (1 - .30 * u * u) * r.uniform(.86, 1.05))
        blossom(a, A3(x, y, z + h * .8) + o, unit(A3(o[0] * 3, o[1] * 3 - .10, .30)), .047 * r.uniform(.85, 1.2), pal[q % 2], 5)
        if q % 2 == 0:
            a.put(K.Piece([(x + o[0] * .2 - .004, y + o[1] * .2, z + h * .7), (x + o[0] * .2 + .004, y + o[1] * .2, z + h * .7), tuple(A3(x, y, z + h * .8) + o)], [(0, 1, 2)]), "plant", "#6F8F55", .05)


def blossom(a, c, nn, s, col, k=5, eye="#F3CF68", sway=.012):
    """一朵花：几瓣往外翘的花瓣，中间一点花心。"""
    u = unit(np.cross(nn, A3(.31, .9, .17)))
    v = np.cross(nn, u)
    V, F, kk = [c - nn * s * .25], [], [.72]
    for m in range(k):
        t = m * TAU / k
        d0, d1, d2 = (u * cos(t + e) + v * sin(t + e) for e in (-.42, 0, .42))
        b = len(V)
        V += [c + d0 * s * .72 + nn * s * .06, c + d1 * s * 1.05 + nn * s * .10, c + d2 * s * .72 + nn * s * .06]
        kk += [.95, 1.08, .95]
        F.append((0, b, b + 1, b + 2))
    a.put(K.Piece(V, F), "plant", col, .05, k=np.array(kk), sway=sway, nrm=np.tile(unit(nn + A3(0, 0, .4)), (len(V), 1)))
    q = [c + (u * cos(t) + v * sin(t)) * s * .22 + nn * s * .04 for t in (0, 2.1, 4.2)]
    a.put(K.Piece(q, [(0, 1, 2)]), "plant", eye, 0, sway=sway, nrm=np.tile(unit(nn + A3(0, 0, .4)), (3, 1)))


def can(a, x, y, z, i, r_=.033, h=.12, n=6, mat="lit"):
    """饮料罐：前半圈贴罐身画，顶上铝盖。"""
    g = np.linspace(-1.35, 1.35, n // 2 + 2)
    m = len(g)
    V = [(x + r_ * sin(t), y - r_ * cos(t), z + zz) for zz in (0, h) for t in g]
    p = K.Piece(V, [(s, s + 1, m + s + 1, m + s) for s in range(m - 1)])
    p.uv = cuv("cans", [((i + u) / 8, v) for s in range(m - 1) for u, v in ((s / (m - 1), 0), ((s + 1) / (m - 1), 0), ((s + 1) / (m - 1), 1), (s / (m - 1), 1))])
    a.put(p, mat, "#FFFFFF", 0, smooth=True, occ=.2)
    a.put(K.lathe([(r_ * .96, h), (r_ * .82, h + .006), (.001, h + .004)], n).move(x, y, z), "goods", "#D9DBD8", 0, occ=.2)


def display(a, x, z, w, h, cell_, rows, col="#6E4C36", grid_=(1, 1), depth=.24, panes=1, shelfc="#A8825A", seed=0, frame_=.055, lamps=2, kick=0.0, mat="wood"):
    """橱窗：木框大玻璃，里面几层搁板摆满货，头上一排小灯，最后面是画出来的店堂。rows = [(货, 离地高)]，高度从洞口下沿算。"""
    r = a.rng
    with a.goods():
        for P, k in (([(x, 0, z), (x, depth, z), (x, depth, z + h), (x, 0, z + h)], .62), ([(x + w, depth, z), (x + w, 0, z), (x + w, 0, z + h), (x + w, depth, z + h)], .62)):
            a.cull = False
            a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(r), "wood", hexk(shelfc, k * 1.1), 0, occ=.5)
        a.put(K.Piece([(x, 0, z), (x + w, 0, z), (x + w, depth, z), (x, depth, z)], [(0, 1, 2, 3)]).box_uv(r), "wood", shelfc, 0, occ=.5)
        a.put(K.Piece([(x, depth, z + h), (x + w, depth, z + h), (x + w, 0, z + h), (x, 0, z + h)], [(0, 1, 2, 3)]).box_uv(r), "wood", hexk(shelfc, .6), 0, occ=.5)
        a.cull = True
    pane(a, x, x + w, z, z + h, depth, cell_, (.02, .10, .98, .98) if h > 1.5 else (.02, .24, .98, .98), True)
    with a.goods():
        for i, (kind, zz) in enumerate(rows):
            if zz > .02:
                a.b(x + .01, x + w - .01, .055, depth - .005, z + zz - .018, z + zz, shelfc, "wood", "bk", 0, .5)
                a.b(x + .01, x + w - .01, .050, .056, z + zz - .026, z + zz + .012, hexk(shelfc, 1.15), "wood", "k", 0, .5)
            up = (rows[i + 1][1] if i + 1 < len(rows) else h) - zz - .05
            goodsrow(a, kind, x + .04, x + w - .04, .145, z + zz + .002, up, seed + i * 3)
    for i in range(lamps):                                                                     # 橱窗顶上的小灯
        u = lerp(x, x + w, (i + .5) / lamps)
        a.put(K.lathe([(.052, -.055), (.018, -.012), (.014, 0)], 9).move(u, .12, z + h), "paint", "#3F5F58", 0, smooth=True)
        a.put(litball(.026, .026, 7, 4).move(u, .12, z + h - .058), "lit", "#FFEFC8", 0, smooth=True)
    for i in range(panes):
        p, q = x + w * i / panes, x + w * (i + 1) / panes
        sash(a, p, q, z, z + h, .040, col, *grid_, frame_, .036, .022, mat, kick)
        glints(a, p + .06, q - .06, z + h * .10, z + h * .94, .020, 2, seed=seed + i)


# ============================================================================ 雪：贴着底下的造型另铺一层，边缘鼓圆、檐口微微垂下
RIM = np.array([(.030, -.30), (.052, .28), (.036, .74), (-.030, .97)])                       # (往外伸, 相当于几成厚)


def snowsheet(a, P, W, L, thick=.13, nu=20, nv=8, edges="lrfb", sag=.045, seed=0, up=(0, 0, 1), wob=.35, rim=1.0, fine=True):
    """P(u, v) 给出底面上的点（u 0..W，v 0..L，v=0 是檐口）。edges 里的边收成圆边，其余的边平接。"""
    up, RM, EV = A3(*up), RIM if fine else RIM[[0, 1, 3]], [1, .7, .25, 0] if fine else [1, .7, 0]

    def axis(D, n, lo, hi):
        s, h, e = [], [], []
        if lo:
            s += [-q * rim for q, _ in RM]
            h += [q for _, q in RM]
            e += EV
        mid = np.linspace(0.10 * rim if lo else 0, D - (.10 * rim if hi else 0), n + 1)
        s, h, e = s + list(mid), h + [1.0] * (n + 1), e + [0] * (n + 1)
        if hi:
            s += [D + q * rim for q, _ in RM[::-1]]
            h += [q for _, q in RM[::-1]]
            e += EV[::-1]
        return np.array(s), np.array(h), np.array(e)
    us, hu, _ = axis(W, nu, "l" in edges, "r" in edges)
    vs, hv, ev = axis(L, nv, "f" in edges, "b" in edges)
    if "b" in edges:
        ev = np.where(vs > L / 2, 0, ev)
    U, Vv = np.meshgrid(us, vs)
    u, v = U.ravel(), Vv.ravel()
    H = np.minimum(np.tile(hu, len(vs)), np.repeat(hv, len(us)))
    E = np.repeat(ev, len(us))
    t = thick * (1 + wob * 1.3 * noise(u, v, .55, 50 + seed) + wob * .5 * noise(u, v, 2.3, 51 + seed))
    B_ = P(u, v)
    base = np.asarray(B_, float) + up * (H * t)[:, None]
    base[:, 2] -= E * sag * (1 + .6 * noise(u, v, 1.6, 52 + seed))
    n = len(us)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(vs) - 1) for i in range(n - 1)]
    q = np.asarray(P(np.array([0, W, 0.0]), np.array([0, 0, L])), float)
    if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0:
        F = [f[::-1] for f in F]
    a.put(K.Piece(base, F).box_uv(), "snow", "#FFFFFF", 0, smooth=True, occ=.35)


def snowtop(a, x0, x1, y0, y1, z, thick=.10, seed=0, step=.45, sag=.02, rim=None, wob=.3):
    """平顶上的一块雪。"""
    W, L = x1 - x0, y1 - y0
    rim = rim if rim is not None else min(1.0, 3.2 * min(W, L))
    f = z if callable(z) else (lambda x, y: np.full(len(x), z))
    snowsheet(a, lambda u, v: np.stack([x0 + u, y0 + v, f(x0 + np.clip(u, 0, W), y0 + np.clip(v, 0, L))], 1), W, L, min(thick, .55 * min(W, L)), max(1, int(W / step)), max(1, int(L / step)), "lrfb", sag, seed, rim=rim, wob=wob, fine=False)


def snowridge(a, pts, r_=.15, h=.13, seed=0):
    """屋脊、横杆上骑着的一道雪：半圆的拱，两头收圆。"""
    P = np.asarray(pts, float)
    d = unit(np.gradient(P, axis=0))
    s = unit(np.cross([0, 0, 1], d))
    ang = np.linspace(0, pi, 7)
    n = len(P)
    e = np.minimum(1, .35 + 1.6 * np.minimum(np.arange(n), n - 1 - np.arange(n)) / max(2, n / 4))
    k = e * (1 + .25 * noise(np.arange(n), 0 * P[:, 0], .45, 60 + seed))
    V = np.concatenate([P[i] + (r_ * k[i] * np.cos(ang))[:, None] * s[i] + (h * k[i] * np.sin(ang) ** .8 - .012)[:, None] * [0, 0, 1] for i in range(n)])
    F = [(i * 7 + g, i * 7 + g + 1, (i + 1) * 7 + g + 1, (i + 1) * 7 + g) for i in range(n - 1) for g in range(6)] + [tuple(range(7)), tuple((n - 1) * 7 + g for g in range(6, -1, -1))]
    p = K.Piece(V, F)
    q = V[list(F[2])]
    if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0:
        p.F = [f[::-1] for f in F]
    a.put(p.box_uv(), "snow", "#FFFFFF", 0, smooth=True, occ=.35)


def icicles(a, p0, p1, n=30, lo=.06, hi=.34, r_=.016, seed=0):
    """一排冰柱，长短成群。"""
    r = np.random.default_rng(700 + seed)
    p0, p1 = A3(*p0), A3(*p1)
    for i in range(n):
        t = (i + r.uniform(.1, .9)) / n
        L = lerp(lo, hi, r.random() ** 1.8 * (.45 + .55 * abs(sin(t * 7 + seed))))
        q = r_ * (.6 + 1.4 * L / hi) * r.uniform(.8, 1.2)
        c = p0 + (p1 - p0) * t
        a.put(K.lathe([(.001, -L), (q * .62, -L * .5), (q, .01)], 4).move(*c), "snow", "#FFFFFF", 0, smooth=True, occ=.1)


def gable_snow(a, x0, x1, y0, y1, ov, ox, z, tan, thick=.15, seed=0):
    X0, X1, Y0, Y1 = x0 - ox, x1 + ox, y0 - ov, y1 + ov
    ym, c = (Y0 + Y1) / 2, 1 / math.hypot(1, tan)
    run, W = ym - Y0, X1 - X0
    for i, (o, u, d) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0)))):
        up, o, u = unit(A3(*d) + A3(0, 0, tan)), A3(*o), A3(*u)
        n = np.cross(u, up)
        snowsheet(a, lambda q, v: o + np.outer(q, u) + np.outer(v, up) + n * .070, W, run / c - .02, thick, 18, 7, "lrf", .07, seed + i, unit(n + A3(0, 0, 1)), .55)
        icicles(a, o + u * .15 - A3(*d) * .02 + A3(0, 0, -.045), o + u * (W - .15) - A3(*d) * .02 + A3(0, 0, -.045), 28 if i == 0 else 16, seed=seed + 5 + i)
    zr = z + run * tan
    t = np.linspace(X0 - .04, X1 + .04, 17)
    snowridge(a, np.stack([t, 0 * t + ym, zr + .20 - .03 * np.sin(pi * (t - X0) / W)], 1), .20, .15, seed)


def awning_snow(a, x0, x1, z, depth, drop, thick=.085, seed=0, part=(.0, 1.0)):
    """棚布上的雪：靠墙厚，往前薄，压在两根撑杆之间坠下去。"""
    W = x1 - x0
    L = math.hypot(depth, drop)
    P = lambda u, v: np.stack([x0 + u, -depth + np.clip(v, -.06, L) * depth / L, z - drop + v * drop / L + .004 - .030 * np.abs(np.sin(pi * np.clip(u, 0, W) / W * 4)) * np.sin(pi * np.clip(v / L, 0, 1))], 1)
    snowsheet(a, P, W, L - .13, thick, max(8, int(W / .42)), 3, "lrf", .04, seed)
    icicles(a, (x0 + .1, -depth - .02, z - drop - .02), (x1 - .1, -depth - .02, z - drop - .02), 12, .04, .16, .010, seed + 3)


# ============================================================================ 店一：双坡瓦顶的平房（山麓食堂 / 花茶堂 / 富士米店）
def gable_shop(a, s, d, c, cfg):
    x0, x1, y0, y1, z, tan, ov, ox = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov", "ox"))
    r, swap = a.rng, cfg["swap"]
    side, top, W, D = T.sides(x0, x1, y0, y1), z + ov * tan - .15, x1 - x0, y1 - y0
    WD, WALL, LOW = cfg.get("timber", "#6E4C36"), c["wall"], c["low"]
    # 石脚：一截一截的条石，缝里返潮
    for k in "FRBL":
        with a.at(*side[k][:2]):
            u, L = 0.0, side[k][2]
            while u < L - .01:
                e = min(L, u + r.uniform(.9, 1.6))
                e = L if L - e < .4 else e
                a.B(u - (.04 if u == 0 else -.004), e + (.04 if e == L else -.004), -.045 + r.normal(0, .004), .05, -.25, .255 + r.normal(0, .004), hexk("#B4AD9E", r.normal(1, .05)), "stone", .018, occ=.5)
                u = e
            for q in range(3 if k != "F" else 0):
                tuft(a, r.uniform(.4, L - .4), -.09, 0, 6, .13)
    F = [(2.46, .16, 1.93, 2.25), (4.72, .95, 1.5, 1.25), (.4, .95, 1.75, 1.25)]
    Rr = [(1.4, 1.4, 1.3, .8), (5.6, .26, .95, 1.95)]
    Ll = [(1.2, 1.3, 1.5, .95), (4.8, 1.3, 1.4, .95)]
    Bb = [(.9, 1.5, 1.3, .75), (3.8, 1.4, 1.6, .9)]
    grow = lambda H: [(h[0] - .09, h[1] - .09, h[2] + .18, h[3] + .19) for h in H]
    for n, (k, H) in enumerate((("F", F), ("R", Rr), ("L", Ll), ("B", Bb))):
        L = side[k][2]
        with a.at(*side[k][:2]):
            plaster(a, L, .2, top + (.05 if k in "FB" else 0), WALL, [(2.55, .20, 1.75, 2.05), *F[1:]] if k == "F" else H, seed=n, damp=0)
            clap(a, L, .25, .86, LOW, grow(H), .155 if k == "F" else .19, old=.09)
            for u, v in cut([(0, L)], [(h[0] - .09, h[0] + h[2] + .09) for h in H if h[1] < .80], 0, L):                  # 腰板上的披水条
                T.beam(a, (u, -.040, .875), (v, -.040, .875), .070, .040, "wood", hexk(LOW, .92), segs=2, bevel=.008)
            if k in "RL":
                plaster(a, L, top, top + L / 2 * tan, WALL, step=.55, seed=n + 7, damp=0, soot=0, top=lambda x: top + .055 + np.maximum(np.minimum(x, L - x) * tan, .003))
                strip(a, (0, top), (L, top), .15, .065, WD, segs=5, bev=.010)
                posts = [1.90, 3.80, 5.70] if k == "L" else [.95, 3.10, 4.40, 6.75]
                for u in posts:
                    lo = max([.88] + [h[1] + h[3] + .10 for h in H if h[0] - .08 < u < h[0] + h[2] + .08])
                    strip(a, (u, lo), (u, top - .07), .105, .032, hexk(WD, r.normal(1.05, .05)))
                strip(a, (L / 2, top + .07), (L / 2, top + L / 2 * tan - .06), .12, .034, WD)
                strip(a, (.80 / tan - .05, top + .80), (L - .80 / tan + .05, top + .80), .11, .030, WD, segs=3)
                for s_ in SIDES:                                                               # 山尖的木格气窗
                    gx = L / 2 + s_ * .42
                    a.b(gx - .24, gx + .24, -.006, 0, top + .28, top + .66, "#2E2622", "wood", "k", 0)
                    for q in range(5):
                        a.b(gx - .24, gx + .24, -.030, -.004, top + .30 + q * .072, top + .335 + q * .072, hexk(WD, 1.1), "wood", "k", .04, .4)
                    R.frame(a, gx - .27, gx + .27, top + .25, top + .69, -.022, .035, .03, WD)
    for x, sx in ((x0, 1), (x1, -1)):                                                          # 角柱
        for y, sy in ((y0, 1), (y1, -1)):
            T.beam(a, (x + sx * .045, y + sy * .045, .25), (x + sx * .045, y + sy * .045, top), .14, .14, "wood", "#7A5A44", up=(0, 1, 0), segs=3, bevel=.014, warp=.003)
    gable_top(a, x0, x1, y0, y1, ov, ox, z, tan, c["roof"], WD, "#BFA37C", s)
    # —— 正面
    with a.at((x0, y0, 0)):
        koshi(a, 2.55, 1.75, 2.05, .20, WD, cfg.get("door", "slats"))
        casing(a, 4.72, .95, 1.5, 1.25, WD)
        display(a, 4.72, .95, 1.5, 1.25, cfg["room"], cfg["rows"], WD, (1, 1), seed=s * 5, lamps=2)
        casing(a, .40, .95, 1.75, 1.25, WD)
        reveal(a, .40, .95, 1.75, 1.25, .07, WD)
        for i in range(2):                                                                     # 左窗：障子
            p = .40 + i * .875 - (.02 if i else 0)
            y = .062 - .028 * (1 - i)
            pane(a, p, p + .895, .95, 2.20, y, "shoji", (i * .5, 0, i * .5 + .5, 1), True)
            sash(a, p, p + .895, .95, 2.20, y, hexk(WD, 1.15), 4, 5, .050, .030, .013)
        board(a, "shokudo", swap, 1.03, 5.57, 2.83, 3.61, -.262, WD if cfg.get("frame") is None else cfg["frame"], tuck=True)
        awning(a, .15, 6.45, 2.72, 1.25, .42, cfg["awn"], 12, seed=s)
        norens(a, cfg["noren"], 2.60, 4.25, 1.62, 2.21)
        P = [(2.205, -.034, 1.30), (2.435, -.034, 1.30), (2.435, -.034, 1.75), (2.205, -.034, 1.75)]                        # 门边的菜单板
        a.b(2.185, 2.455, -.030, 0, 1.28, 1.77, WD, "wood", "k")
        a.front("chalk", 2.205, 2.435, 1.30, 1.75, -.034, mat="print", occ=.3) if not swap else signface(a, "menu", swap, P, raised=.006)
        for q in range(3):                                                                     # 踏步石
            a.B(2.35 + q * .72, 3.06 + q * .72, -.75 + r.normal(0, .008), .02, -.2, .14 + r.normal(0, .004), hexk("#B9B2A3", r.normal(1, .05)), "stone", .024, occ=.5)
        wire(a, [(.10, -.10, top - .10), (.10, -.06, 2.95), (.75, -.05, 2.88), (.95, -.05, 2.80)], .007)                    # 进户线：瓷瓶、绕了几圈的线
        for q in range(3):
            a.put(K.lathe([(.022, 0), (.026, .02), (.014, .03), (.024, .045), (.012, .06)], 8).turn(pi / 2, 0, 0).move(.10 + q * .10, -.03, top - .12), "paint", "#EDE9DC", 0, smooth=True)
        for q in range(4):
            g = np.linspace(0, TAU, 9)
            a.tube(np.stack([.12 + (.07 + .008 * q) * np.cos(g), 0 * g - .07 - .006 * q, 2.98 + (.08 + .006 * q) * np.sin(g)], 1), .006, "#34373A", "paint", 3, False)
        bulbs(a, [(.10, -.40, 3.60), (2.30, -.40, 3.62), (4.40, -.40, 3.62), (6.50, -.40, 3.60)], 12, .10)
        cfg["props"](a, "F")
    lightbox(a, x0 + 4.75, y0 - .85, "v_shokudo", swap, yaw=-.45, cord=(x0 + 4.52, y0, .42))
    flagpole(a, x0 + .05, y0 - 1.15, cfg["flags"][0])
    flagpole(a, x1 - .35, y0 - 1.20, cfg["flags"][1])
    # —— 两侧和背面
    with a.at(*side["R"][:2]):
        alu(a, 1.4, 1.4, 1.3, .8, "frost", True, lattice=True, hood_="#8FA09A", wallc=WALL, seed=1)
        sidedoor(a, 5.6, .26, .95, 1.95, "#7F8C86")
        a.B(4.0, 4.42, -.42, -.02, 1.90, 2.42, "#A9ACA8", "metal", .030)                        # 排油烟的风管
        for q in range(4):
            a.B(4.05, 4.37, -.38, -.05, 2.42 + q * .70, 3.11 + q * .70, hexk("#B4B6B1", r.normal(1, .05)), "metal", .018)
            a.b(4.035, 4.385, -.395, -.03, 2.42 + q * .70, 2.45 + q * .70, "#8F9490", "metal", "")
        a.B(3.98, 4.44, -.44, .02, 5.20, 5.32, "#8F9490", "metal", .025)
        for zz in (2.9, 4.3):
            a.bar((4.21, 0, zz), (4.21, -.06, zz), .36, .03, IRON, "metal")
        streak(a, 4.12, 1.90, .16, .85, WALL, .66), streak(a, 4.32, 1.88, .10, .6, WALL, .74)
        flake(a, 3.55, 1.55, .20, .26, WALL, lath=True), flake(a, .55, 2.55, .17, .13, WALL), flake(a, 6.95, 2.9, .22, .16, WALL)
        patch(a, 5.0, 2.95, .50, .36, hexk(WALL, .93)), crack(a, [(2.75, 1.0), (2.82, 1.28), (2.77, 1.55), (2.90, 1.85), (2.86, 2.2)])
        crack(a, [(6.55, 3.4), (6.4, 3.1), (6.46, 2.8), (6.3, 2.5)])
        meterbox(a, .55, 1.50, top - .1)
        enamel(a, 0, 3.32, 1.12, .30, .44)
        cfg["props"](a, "R")
    outdoor(a, x1 + .28, -1.4, 0, pi / 2, duct=2.6)
    with a.at(*side["L"][:2]):
        alu(a, 1.2, 1.3, 1.5, .95, "lace", None, hood_="#8FA09A", wallc=WALL, seed=3)
        alu(a, 4.8, 1.3, 1.4, .95, "drape", None, hood_="#8FA09A", wallc=WALL, seed=4)
        flake(a, 3.35, 1.95, .26, .20, WALL, lath=True), flake(a, 6.9, 1.35, .20, .27, WALL), flake(a, .42, 3.05, .18, .13, WALL), patch(a, 3.4, 2.95, .55, .32, hexk(WALL, 1.05))
        crack(a, [(6.4, 3.5), (6.5, 3.15), (6.42, 2.9), (6.55, 2.6), (6.5, 2.45)]), crack(a, [(.95, 1.0), (.9, 1.3), (.98, 1.55)])
        for u in (1.95, 5.75):
            streak(a, u, top - .08, .10, 1.0, WALL, .80)
        cfg["props"](a, "L")
    with a.at(*side["B"][:2]):
        alu(a, .9, 1.5, 1.3, .75, "frost", None, lattice=True, wallc=WALL, seed=5)
        alu(a, 3.8, 1.4, 1.6, .9, "sage", None, wallc=WALL, seed=6)
        flake(a, 2.95, 2.55, .28, .20, WALL, lath=True), flake(a, 6.1, 1.5, .2, .25, WALL), patch(a, 1.6, 2.85, .6, .35, hexk(WALL, .92))
        for u in (2.6, 5.7):
            strip(a, (u, .88), (u, top - .02), .105, .032, hexk(WD, 1.05))
        cfg["props"](a, "B")
    gasset(a, x0 + 3.0, y1 + .24, 0, 3)
    eave = z - .035
    pipe(a, [(x0 - .22, y0 - ov - .10, eave - .05), (x0 - .20, y0 - ov - .10, eave - .16), (x0 - .055, y0 + .20, eave - .42), (x0 - .055, y0 + .20, .16), (x0 - .10, y0 + .12, .05)], "#8A6A58", wall=(1, 0, 0))
    pipe(a, [(x1 + .20, y1 + ov + .10, eave - .05), (x1 + .20, y1 + ov + .08, eave - .16), (x1 + .055, y1 - .25, eave - .42), (x1 + .055, y1 - .25, .16), (x1 + .10, y1 - .2, .05)], "#8C7E70", wall=(-1, 0, 0))


def enamel(a, i, x, z, w=.30, h=.40, y=-.05, tilt=0.0):
    """墙上的搪瓷招牌：0 盐 1 酒 2 米。"""
    plate(a, "enamel", x - w / 2, x + w / 2, z - h / 2, z + h / 2, y, (i / 3 + .004, .01, (i + 1) / 3 - .004, .99))


def gable_shop_snow(a, s, d, cfg):
    x0, x1, y0, y1, z, tan, ov, ox = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov", "ox"))
    gable_snow(a, x0, x1, y0, y1, ov, ox, z, tan, .15, s * 3)
    with a.at((x0, y0, 0)):
        awning_snow(a, .15, 6.45, 2.72, 1.25, .42, .10, s)
        snowtop(a, .38, 2.12, -.40, -.08, .445, .07, s + 1)
        snowtop(a, .92, 5.68, -.32, -.14, 3.715, .06, s + 2, .4, .01)
        cfg["snow"](a)
    with a.at((x0 + 4.75, y0 - .85, 0), -.45):
        snowtop(a, -.25, .25, -.13, .13, 1.675, .08, s + 4, .2)
    snowtop(a, x1 + .13, x1 + .43, -1.79, -1.01, .67, .10, s + 5, .25)
    snowtop(a, x1 - .02, x1 + .46, .16, .66, 5.32, .11, s + 6, .25)
    with a.at(*T.sides(x0, x1, y0, y1)["R"][:2]):
        snowtop(a, 1.26, 2.84, -.33, -.02, lambda x, y: 2.41 + y * .30, .07, s + 7, .3)
    with a.at(*T.sides(x0, x1, y0, y1)["L"][:2]):
        for u, w in ((1.08, 1.74), (4.68, 1.64)):
            snowtop(a, u, u + w, -.33, -.02, lambda x, y: 2.46 + y * .30, .07, s + 8, .3)


def props_A(a, wall_):
    r = a.rng
    if wall_ == "F":
        bench(a, 1.25, -.26, 1.80, .36, .46, "#A07E5A")
        for x in (2.40, 4.44):
            lantern(a, x, -.62, 2.30, "lant_red", 1.0)
        beercase(a, 5.95, -.40, 0, "#C9883E", -.06, False), beercase(a, 5.95, -.40, .315, "#B9584A", .05, False), beercase(a, 5.95, -.40, .63, "#C9883E", 0, True)
        pot(a, 2.22, -.52, 0, .14, .23, "#B96F4E", .46, 30, shape="stem")
        pot(a, 4.62, -.30, 0, .13, .20, "#8E9A94", .30, 26, flower="#E9B64A")
        paperon(a, "post_hike", .06, .33, 1.35, 1.75, tilt=.03)
        paperon(a, "menu", 4.42, 4.60, 1.05, 1.62, rect=(0, 0, .125, 1), tape=False), paperon(a, "menu", 4.42, 4.60, 1.66, 2.10, rect=(.5, 0, .625, 1), tape=False)
        paperon(a, "menu", 6.28, 6.42, 1.30, 1.78, rect=(.625, 0, .75, 1), tape=False)
        plate(a, "open", 2.76, 2.90, 1.22, 1.45, .012, mat="print")
        cat(a, 1.62, -.26, .46, .5, "loaf")
        for q, x in enumerate((.62, .84)):                                                        # 凳上的坐垫、报纸
            a.puff(x - .11, x + .11, -.37, -.15, .462, .505, ("#B5432F", "#3F5A78")[q], "cloth")
        a.b(1.05, 1.32, -.36, -.18, .463, .470, "#EDE6D2", "paint", "b", 0)
        a.top("news", 1.05, 1.32, -.36, -.18, .4715, mat="print", occ=.2)
        pot(a, 5.25, -.28, 0, .11, .17, "#5F7F8C", .26, 22, flower="#D9667A"), pot(a, 5.52, -.24, 0, .09, .15, "#B96F4E", .34, 16, shape="blade")
        bucket(a, .22, -.42, 0, .11, .20, "#6E94A6", "paint")
    elif wall_ == "R":
        beercase(a, 6.95, -.26, 0, "#4F7F9E", .04)
        letterbox(a, 5.28, 1.25)
        T.bush(a, (.35, -.30, .22), (.34, .20, .26), 84, LEAF, .095, .02, "#E9B64A")
        bucket(a, 3.55, -.24, 0, .13, .24, "#8FA3A8")
    elif wall_ == "L":
        broom(a, 4.36, -.26, 0, (.10, .22)), broom(a, 4.12, -.22, 0, (.02, .19), 1.18, "#B98F4E")
        for i, (u, sh, fl, c, h) in enumerate(((2.95, "bush", "#D9667A", "#B96F4E", .34), (3.30, "blade", None, "#7F9A94", .42), (3.62, "stem", "#F1EAD6", "#6F7F86", .48), (2.62, "bush", "#8F86B8", "#C98F62", .28))):
            pot(a, u, -.24 - .04 * (i % 2), 0, .12 + .02 * (i % 2), .20, c, h, 30, flower=fl, shape=sh)
        climb(a, [(6.62, -.05, .12), (6.70, -.05, .7), (6.55, -.05, 1.3), (6.74, -.05, 1.9), (6.62, -.05, 2.5), (6.80, -.05, 3.0)], 120, flower=("#5B6FC0", "#8A5FB8", "#D9709A"), thick=.012, size=.115)
        a.tube([(6.45, -.04, .3), (6.45, -.04, 3.1)], .010, "#B99C5E", "wood", 5), a.tube([(6.85, -.04, .3), (6.85, -.04, 3.1)], .010, "#B99C5E", "wood", 5)
        pot(a, 6.62, -.22, 0, .16, .22, "#8FA3A5", .10, 10)
    else:
        a.tube([(.2, -.12, 2.35), (2.6, -.12, 2.32)], .014, "#B99C5E", "wood", 5)                  # 后墙晾着的抹布
        for i, (u, c) in enumerate(((.5, "#F1EDE2"), (.95, "#B9CDD8"), (1.42, "#E8C9C2"), (1.9, "#F1EDE2"))):
            T.cloth(a, u, 2.34, .34, .46, c, -.12, .05, nu=3, nv=4)
        bucket(a, 5.5, -.25)


# ============================================================================ 店二：看板建筑（青湾商店 / 青山花店 / 湖山堂 / 河口食堂）
def moulding(a, x0, x1, z, prof, col, mat="wall", segs=6, y=0.0, ends=True):
    """横线脚：prof = [(往外凸, z)] 自下而上，沿 x 拉过去；两头封口。"""
    r = a.rng
    m = len(prof)
    xs = np.linspace(x0, x1, segs + 1)
    V = np.array([(x, y - d, z + h + r.normal(0, .0015)) for x in xs for d, h in prof])
    F = [(i * m + g, (i + 1) * m + g, (i + 1) * m + g + 1, i * m + g + 1) for i in range(segs) for g in range(m - 1)]
    we = np.tile([.55 if g % 2 else .15 for g in range(m - 1)], segs)
    k = np.tile([.80 if h < prof[-1][1] * .35 else 1.04 for _, h in prof], segs + 1)
    if ends:
        F += [tuple(range(m - 1, -1, -1)), tuple(segs * m + g for g in range(m))]
        we = np.r_[we, .2, .2]
    a.put(K.Piece(V, F, we).box_uv(r), mat, col, .015, k=k, occ=.40)


def ring_relief(a, x, z, r0, r1, col, mat="wall", d=.05, n=22, y=0.0):
    """圆框浮雕。"""
    t = np.arange(n) * TAU / n
    P = lambda q, yy: np.stack([x + q * np.cos(t), np.full(n, y + yy), z + q * np.sin(t)], 1)
    V = np.concatenate([P(r1 + .02, 0), P(r1, -d), P((r0 + r1) / 2, -d * 1.25), P(r0, -d), P(r0 - .02, -.004)])
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(4) for i in range(n)]
    a.put(K.Piece(V, F, np.repeat([.1, .6, .6, .1], n)).box_uv(a.rng), mat, col, 0, k=np.repeat([.85, 1.05, 1.10, 1.0, .75], n), smooth=True, occ=.4)


def relief(a, pts, d, col, mat="wall", y=0.0, bev=.012):
    """一块平浮雕：轮廓往外拉 d，边上倒角。pts 是 (x, z)，逆时针。"""
    P = np.array(pts, float)
    c = P.mean(0)
    n = len(P)
    I = c + (P - c) * (1 - bev / max(np.linalg.norm(P - c, axis=1).mean(), .02))
    V = [(p[0], y, p[1]) for p in P] + [(p[0], y - d + bev * .7, p[1]) for p in P] + [(p[0], y - d, p[1]) for p in I]
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(2) for i in range(n)] + [tuple(range(2 * n, 3 * n))]
    a.put(K.Piece(V, F, [.1] * n + [.7] * n + [0]).box_uv(a.rng), mat, col, .01, k=np.r_[np.full(n, .72), np.full(n, 1.04), np.full(n, 1.02)], occ=.4)


def emblem(a, x, z, kind, wall_, acc, mat="wall", d=0.0):
    """女儿墙正中的店徽浮雕。d：底下的饰面有多厚，整块往外垫出来。"""
    if d:
        with a.at((0, -d, 0)):
            return emblem(a, x, z, kind, wall_, acc, mat)
    lite = hexk(wall_, 1.06)
    ring_relief(a, x, z, .40, .47, lite, mat)
    a.put(T.disc((x, -.006, z), .41, 20), "metal" if mat == "metal" else mat, hexk(wall_, .80), 0, occ=.3)
    if kind in ("mount", "book"):
        relief(a, [(x - .36, z - .16), (x + .36, z - .16), (x + .12, z + .13), (x + .06, z + .16), (x - .05, z + .15), (x - .12, z + .12)], .030, acc, "paint", -.004)
        relief(a, [(x - .13, z + .06), (x - .06, z + .02), (x - .01, z + .07), (x + .05, z + .01), (x + .15, z + .07), (x + .12, z + .13), (x + .06, z + .165), (x - .05, z + .155), (x - .12, z + .125)], .038, "#F3EEDF", "paint", -.004)
    if kind == "mount":
        a.put(R.ball(.075, .02, .075, 10, 5).move(x + .20, -.012, z + .23), "paint", "#C9604A", 0, smooth=True)
        for q in range(3):
            w = .34 - .05 * q
            a.b(x - w, x + w, -.026, -.004, z - .205 - q * .055, z - .180 - q * .055, "#DCE6E0", "paint", "k")
    elif kind == "book":
        for s in SIDES:
            relief(a, [(x, z - .30), (x + s * .27, z - .26), (x + s * .27, z - .15), (x, z - .19)][::s], .040, "#F1E8D2", "paint", -.004)
    elif kind == "flower":
        for q in range(6):
            t = q * TAU / 6 + .5
            a.put(R.ball(.105, .030, .075, 8, 4).turn(0, -t, 0).move(x + .15 * cos(t), -.018, z + .15 * sin(t)), "paint", "#F2D2D2" if q % 2 else "#F7EBE2", 0, smooth=True)
        a.put(R.ball(.060, .045, .060, 8, 4).move(x, -.030, z), "paint", "#E3B85C", 0, smooth=True)
    elif kind == "bowl":
        relief(a, [(x - .24, z + .02), (x - .17, z - .14), (x - .08, z - .20), (x + .08, z - .20), (x + .17, z - .14), (x + .24, z + .02)], .040, acc, "paint", -.004)
        for q in (-.10, 0, .10):
            t = np.linspace(0, 1, 6)
            a.tube(np.stack([x + q + .025 * np.sin(t * 6), 0 * t - .016, z + .07 + .19 * t], 1), .012, "#F3EEDF", "paint", 4)


def garland(a, x0, x1, z, drop, col, n=17, flowers=("#EBC3C0", "#F6E9DC", "#E3A9A6")):
    """灰塑的花环：叶子一片压一片垂成弧，中间压着花，两头系着飘带。"""
    pt = lambda t: np.array([lerp(x0, x1, t), z - drop * 4 * t * (1 - t)])
    for i in range(n):
        t = (i + .5) / n
        c, d = pt(t), unit(pt(min(t + .01, 1)) - pt(max(t - .01, 0)))
        d = d if t < .5 else -d
        for s in SIDES:
            e = np.array([d[0] * .74 - s * d[1] * .67, d[1] * .74 + s * d[0] * .67])            # 叶尖朝弧底两边分
            q = np.array([-e[1], e[0]])
            L, w = .135 * (1 - .35 * abs(2 * t - 1)), .040
            V = [(*(c - e * .02),), (*(c + e * L * .45 - q * w),), (*(c + e * L),), (*(c + e * L * .45 + q * w),)]
            V = [(p[0], -.012, p[1]) for p in V] + [((c + e * L * .45)[0], -.040, (c + e * L * .45)[1])]
            F = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
            a.put(K.Piece(V, F, [.2, .5, .5, .2]).box_uv(a.rng), "wall", hexk(col, 1.04 if s > 0 else .92), .03, k=[.85, .92, .95, .92, 1.10], occ=.2)
        if i % 4 == 2:
            a.put(R.ball(.052, .036, .052, 7, 3, .0).turn(pi / 2, 0, 0).move(c[0], -.026, c[1]), "paint", flowers[(i // 4) % len(flowers)], 0, smooth=True, k=np.repeat([.86, 1.02, 1.12], 7))
    for x in (x0, x1):
        a.put(R.ball(.050, .050, .032, 8, 3, .0).turn(pi / 2, 0, 0).move(x, -.004, z), "wall", hexk(col, 1.08), 0, smooth=True)
        for s in SIDES:
            relief(a, [(x - .012 * s, z - .03), (x + s * .035, z - .04), (x + s * .055, z - .20), (x + s * .012, z - .17)][::-s], .016, hexk(col, 1.03), "wall", 0, .006)


def woodwin(a, x, z, w, h, cell_, lit, col="#7E8E86", grid_=(2, 3), transom=True, seed=0):
    """二楼的木窗：窗套带小檐，上面一排气窗，下面两扇对开，漆皮晒旧。"""
    f = .075
    reveal(a, x, z, w, h, .07, col)
    casing(a, x, z, w, h, col, f, .048)
    moulding(a, x - f - .05, x + w + f + .05, z + h + f, [(.0, 0), (.040, .004), (.055, .030), (.085, .045), (.085, .062), (.0, .078)], hexk(col, 1.05), "wood", 3)
    zt = z + h * (.74 if transom else 1)
    if transom:
        a.b(x, x + w, -.012, .06, zt - .022, zt + .022, col, "wood", "k", .03, .5)
        for i in range(4):
            p, q = x + w * i / 4, x + w * (i + 1) / 4
            pane(a, p, q, zt + .02, z + h, .055, cell_, (i / 4, .74, i / 4 + .25, 1), lit, "#FFFFFF" if i % 3 else "#F2DDB0")
            a.b(q - .016, q + .016, .010, .052, zt + .02, z + h, col, "wood", "ktb", .03, .4)
    for i in range(2):
        p, q, y = x + w * i / 2, x + w * (i + 1) / 2, .058 - .012 * i
        pane(a, p, q, z, zt, y, cell_, (i * .5, 0, i * .5 + .5, .74 if transom else 1), lit)
        sash(a, p, q, z, zt, y, col, *grid_, .042, .030, .016)
    glints(a, x + .06, x + w - .06, z + .08, zt - .05, .014, 2, seed=seed)


def turnuv(p):
    """笔触转成竖的。"""
    p.uv = p.uv[:, ::-1].copy()
    return p


def tin(a, L, z0, z1, col, holes=(), sheet=2.9, pitch=.32, rust=.6, seed=0):
    """波形铁皮的侧墙：一张张搭着钉，竖棱真的凸出来；接缝和钉眼往下淌锈。"""
    r = a.rng
    for u, v, p, q in rects(0, L, z0, z1, holes):
        nz = max(1, int(round((q - p) / sheet)))
        for j in range(nz):
            lo, hi = lerp(p, q, j / nz), lerp(p, q, (j + 1) / nz)
            i0, i1 = int(math.floor(u / pitch)), int(math.ceil(v / pitch))
            for i in range(i0, i1):
                xs = np.array([0, .30, .42, .68, .80]) * pitch + i * pitch
                xs = np.r_[xs, (i + 1) * pitch]
                ds = np.array([0, 0, .020, .020, 0, 0]) + .012
                b, c = max(xs[0], u), min(xs[-1], v)
                if c - b < .01:
                    continue
                keep = (xs > b - 1e-6) & (xs < c + 1e-6)
                X_ = np.unique(np.r_[b, xs[keep], c])
                D = np.interp(X_, xs, ds)
                m = len(X_)
                t = hexk(col, 1 + .06 * sin((i // 4) * 2.3 + j * 1.7 + seed) + r.normal(0, .015))
                V = np.concatenate([np.stack([X_, -D - .010, np.full(m, lo - .016)], 1), np.stack([X_, -D, np.full(m, hi)], 1)])
                k = np.r_[np.full(m, 1.0 - .22 * (lo < z0 + .1)), np.full(m, .86)]
                F = [(g, g + 1, m + g + 1, m + g) for g in range(m - 1)]
                a.put(turnuv(K.Piece(V, F, [.55 if abs(D[g] - D[g + 1]) > .01 else 0 for g in range(m - 1)]).box_uv(r)), "metal", t, 0, k=k, occ=.4)
                if r.random() < rust * .28:                                                # 锈痕
                    c_ = X_.mean()
                    h = r.uniform(.25, .8)
                    a.put(K.Piece([(c_ - .02, -.040, hi - .05), (c_ + .03, -.040, hi - .05), (c_ + .012, -.040, hi - .05 - h), (c_ - .004, -.040, hi - .05 - h)], [(3, 2, 1, 0)]).box_uv(), "metal", mixc(col, RUST, .55), 0, k=[.95, .95, 1.25, 1.25], occ=.2)
                if i % 3 == 0:
                    a.b(i * pitch + pitch * .55 - .008, i * pitch + pitch * .55 + .008, -.040, -.030, hi - .05, hi - .034, RUST, "metal", "k", 0)


def futon(a, x, z, w, h, y, col="#F1EDE2", pat="#8FA9C4", sway=.02):
    """搭在栏杆上晒的被子：前后两片，圆鼓的边。"""
    f = a.rng.uniform(0, 6)
    prof = [(-.10, -h), (-.115, -h * .5), (-.10, -.05), (-.04, .035), (.03, .02), (.06, -.10), (.055, -h * .4)]
    V, n, m = [], 9, len(prof)
    xs = np.linspace(x, x + w, n)
    for i, u in enumerate(xs):
        e = .55 if i in (0, n - 1) else 1
        for d, zz in prof:
            V.append((u + .006 * sin(zz * 9 + f), y + d * e + .010 * sin(u * 9 + f), z + zz + .012 * sin(u * 7 + f) * (zz < -.2)))
    F = [(i * m + g, (i + 1) * m + g, (i + 1) * m + g + 1, i * m + g + 1) for i in range(n - 1) for g in range(m - 1)]
    C = np.array([tint("cloth", col) * (1 if i % 2 else .94) for i in range(n) for _ in range(m)])
    V = np.array(V)
    a.put(K.Piece(V, F).box_uv(a.rng), "cloth", M.base["cloth"], 0, k=C, sway=sway * np.clip((z - V[:, 2]) / h, 0, 1), smooth=True, occ=.4)
    for i in range(3):                                                                         # 蓝条纹
        u = lerp(x, x + w, (i + 1) / 4)
        P = np.array([(u, y + d - .008, z + zz) for d, zz in prof[:4]])
        q = np.concatenate([P - [.022, 0, 0], P + [.022, 0, 0]])
        a.put(K.Piece(q, [(g, 4 + g, 5 + g, g + 1) for g in range(3)]).box_uv(), "cloth", pat, 0, sway=sway * np.clip((z - q[:, 2]) / h, 0, 1), occ=.3)


def flowertray(a, x0, x1, y, z, seed=0, col="#8A6648", n=26, cols=("#E9596A", "#F6D65C", "#F6F2E8", "#D98AB0")):
    """木花槽：一排开着的花，边上垂几条藤。"""
    r = a.rng
    a.B(x0, x1, y - .09, y + .09, z, z + .17, col, "wood", .010)
    a.b(x0 + .02, x1 - .02, y - .075, y + .075, z + .15, z + .172, "#5A4434", "stone", "bfklr")
    W = x1 - x0
    T.bush(a, ((x0 + x1) / 2, y, z + .24), (W / 2, .11, .12), int(n * W * 1.6), LEAF, .085, .016)
    for i in range(int(n * W * .55)):
        c = A3(r.uniform(x0 + .04, x1 - .04), y + r.normal(-.03, .05), z + .25 + r.uniform(0, .12))
        blossom(a, c, unit(A3(r.normal(0, .3), -.7, .8)), .038 * r.uniform(.8, 1.2), cols[(i + seed) % len(cols)])
    for i in range(int(W * 5)):
        u = r.uniform(x0 + .05, x1 - .05)
        for q in range(int(r.integers(2, 5))):
            c = A3(u + r.normal(0, .02), y - .105, z + .12 - q * .06)
            a.put(K.Piece([c + [-.022, 0, 0], c + [0, -.008, -.036], c + [.022, 0, 0], c + [0, 0, .016]], [(0, 1, 2, 3)]), "plant", LEAF[(i + q) % 4], .06, sway=.012, nrm=np.tile([0, -.8, .6], (4, 1)))


def hangbasket(a, x, y, z, cols=("#E9596A", "#F6F2E8"), s=1.0):
    """吊篮。"""
    r = a.rng
    for t in (0, 2.1, 4.2):
        a.tube([(x, y, z), (x + .11 * s * cos(t), y + .11 * s * sin(t), z - .30 * s)], .004, IRON, "metal", 3, False)
    a.put(K.lathe([(.03 * s, -.44 * s), (.10 * s, -.38 * s), (.13 * s, -.29 * s), (.10 * s, -.30 * s)], 9).move(x, y, z), "cloth", "#8A6242", .03, smooth=True)
    T.bush(a, (x, y, z - .27 * s), (.19 * s, .19 * s, .12 * s), 44, LEAF, .075, .02)
    for i in range(14):
        t, u = i * 2.4, math.sqrt((i + .5) / 14)
        o = A3(cos(t) * u * .19, sin(t) * u * .19, .10 * (1 - u * u) - .10 * u) * s
        blossom(a, A3(x, y, z - .19 * s) + o, unit(o + A3(0, 0, .12)), .034, cols[i % len(cols)], sway=.02)


def front_shop(a, s, d, c, cfg):
    x0, x1, y0, y1, z, zf = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "zf"))
    r, swap, side, mid = a.rng, cfg["swap"], T.sides(x0, x1, y0, y1), 3.35
    W, WALL, LOW, style = x1 - x0, c["wall"], c["low"], cfg["face"]
    FR, PIL, SASH = cfg.get("frame", "#E3DECF"), "#C9C5B4", cfg.get("sash", "#7E8E86")
    # 石脚
    for k in "FRBL":
        with a.at(*side[k][:2]):
            u, L = 0.0, side[k][2]
            while u < L - .01:
                e = min(L, u + r.uniform(.9, 1.6))
                e = L if L - e < .4 else e
                a.B(u - (.04 if u == 0 else -.004), e + (.04 if e == L else -.004), -.045 + r.normal(0, .004), .05, -.25, .16 + r.normal(0, .003), hexk("#B4AD9E", r.normal(1, .05)), "stone", .018, occ=.5)
                u = e
            for q in range(3 if k != "F" else 0):
                tuft(a, r.uniform(.4, L - .4), -.09, 0, 5, .14)
    lowH = [(.35, .45, 2.0, 2.1), (2.62, .14, 1.55, 2.4), (4.45, .45, 1.45, 2.1)]
    upH = [(.75, 4.05, 1.9, 1.25), (3.55, 4.05, 1.9, 1.25)]
    # —— 正面
    with a.at(*side["F"][:2]):
        plaster(a, W, .1, mid, hexk(LOW, .92), lowH, seed=1, damp=.1, soot=.1, step=.8)
        g = [(h[0] - .09, h[1] - .10 if h[1] > .2 else 0, h[2] + .18, h[3] + .20 + (.1 if h[1] < .2 else 0)) for h in lowH]
        if cfg["lowface"] == "copper":
            copper(a, .14, W - .14, .16, 2.86, LOW, g, "strip", .46, .235, brown=.22)
        elif cfg["lowface"] == "tile":
            bricks(a, .14, W - .14, .16, 2.80, [LOW, hexk(LOW, 1.10), hexk(LOW, .90), mixc(LOW, "#F1E4CE", .15)], g, .21, .105)
        else:
            clap(a, W - .10, .16, 2.80, LOW, g, .21, x0=.10, batten=0, tone=.06, old=0)
        # 二层立面
        zt = zf - .02
        if style == "ashlar":                                                                  # 灰泥仿石：横竖勾缝，缝里发暗
            plaster(a, W, mid, zf, WALL, upH, seed=2, damp=0, soot=.10, step=.52)
            zs = [3.98 + .335 * q for q in range(10) if 3.98 + .335 * q < zf - .45]
            for q, zz in enumerate(zs):
                for u, v in cut([(.2, W - .2)], [(h[0] - .10, h[0] + h[2] + .10) for h in upH if h[1] - .12 < zz < h[1] + h[3] + .24], 0, W):
                    a.put(T.quad((u, -.010, zz - .010), (v, -.010, zz - .010), (v, -.010, zz + .010), (u, -.010, zz + .010)).box_uv(r), "wall", hexk(WALL, .66), 0, occ=.2)
                for i in range(9):
                    u = .55 + i * .76 + .38 * (q % 2)
                    if u < W - .3 and zz + .335 < zf - .40 and not any(h[0] - .14 < u < h[0] + h[2] + .14 and h[1] - .4 < zz < h[1] + h[3] + .2 for h in upH):
                        a.put(T.quad((u - .008, -.010, zz), (u + .008, -.010, zz), (u + .008, -.010, zz + .335), (u - .008, -.010, zz + .335)).box_uv(r), "wall", hexk(WALL, .70), 0, occ=.2)
        elif style == "stucco":
            plaster(a, W, mid, zf, WALL, upH, seed=3, damp=0, soot=.08, step=.52)
            for u, v in ((.32, .58), (2.92, 3.28), (5.62, 5.88)):                              # 窗间的凹板
                for zz, h in ((4.08, 1.16),):
                    R.frame(a, u, v, zz, zz + h, -.010, .032, .022, hexk(WALL, 1.07), "wall")
        elif style == "timber":
            planks_v(a, W, 3.92, zf - .30, WALL, [(h[0] - .10, h[1] - .12, h[2] + .20, h[3] + .30) for h in upH], .22, 0, "paint", True, .06, 0, 0)
            plaster(a, W, mid, zf, hexk(WALL, .8), upH, seed=4, damp=0, step=.9)
        else:
            plaster(a, W, mid, zf, hexk(WALL, .9), upH, seed=5, damp=0, step=.9)
            copper(a, .14, W - .14, 3.95, zf - .18, WALL, [(h[0] - .11, h[1] - .13, h[2] + .22, h[3] + .33) for h in upH], "diamond", .40, .40, brown=.07, tone=.09)
        # 线脚：腰线、檐口、齿饰、压顶
        moulding(a, -.02, W + .02, 3.855, [(.0, 0), (.050, .008), (.050, .035), (.085, .055), (.085, .085), (.0, .105)], PIL)
        moulding(a, .08, W - .08, zf - .42, [(.0, 0), (.030, .006), (.045, .030), (.045, .050), (.0, .060)], hexk(WALL, 1.05), "wall")
        if cfg.get("dentil", True):
            nd = 26
            for i in range(nd):
                u = lerp(.30, W - .30, i / (nd - 1))
                a.b(u - .050, u + .050, -.060, 0, zf - .27, zf - .16, hexk(WALL, r.normal(1.04, .03)), "wall", "k", 0, .5, occ=.5)
        moulding(a, -.05, W + .05, zf - .155, [(.0, 0), (.070, .010), (.085, .045), (.125, .070), (.125, .100), (.0, .120)], hexk(WALL, 1.03), "wall")
        copper_cap(a, -.06, W + .06, zf - .015, zf + .115, LOW, d0=.095, d1=.27)
        for u in (.10, W - .10):                                                               # 两侧壁柱：柱脚、凹槽、柱头
            a.B(u - .12, u + .12, -.075, .01, .14, zf - .16, PIL, "wall", .012, occ=.3)
            a.B(u - .15, u + .15, -.105, .01, .12, .42, hexk(PIL, .94), "stone", .016)
            for q in (-.055, 0, .055):
                a.b(u + q - .010, u + q + .010, -.082, -.070, 4.05, zf - .62, hexk(PIL, .74), "wall", "k", 0)
            for zz, w_, h, p_ in ((zf - .50, .13, .05, .090), (zf - .45, .15, .07, .110), (zf - .38, .135, .05, .095)):
                a.B(u - w_, u + w_, -p_, .01, zz, zz + h, hexk(PIL, 1.05), "wall", .010)
        emblem(a, W / 2, lerp(5.60, zf - .42, .56), cfg["emblem"], WALL, cfg.get("emcol", LOW), "wall", dict(timber=.050, copper=.018).get(style, 0))
        if style == "stucco":
            for u in ((.45, 2.45), (3.75, 5.75)):
                garland(a, *u, zf - .56, .26, hexk(WALL, .92))
        for i, h in enumerate(upH):
            woodwin(a, *h, cfg["upcell"][i], i == cfg.get("litwin", 0), SASH, seed=s * 7 + i)
            if cfg.get("railtray"):
                flowertray(a, h[0] + .04, h[0] + h[2] - .04, -.20, h[1] + .02, i)
            railing(a, h[0] - .06, h[0] + h[2] + .06, h[1] + .0, .52, .30 if cfg.get("railtray") else .19, cfg.get("rail", "#5E706D"))
            hood(a, h[0] - .15, h[0] + h[2] + .15, h[1] + h[3] + .20, .40, "#6E9490" if cfg.get("hood") is None else cfg["hood"])
            for u, k in ((h[0] - .06, .76), (h[0] + h[2] + .06, .80)):
                streak(a, u, h[1] - .10, .08, r.uniform(.05, .08), WALL, k) if style == "none" else None
        # 店面
        for i, h in enumerate((lowH[0], lowH[2])):
            casing(a, *h, FR, .075, .045, mat="paint")
            display(a, *h, cfg["room"], cfg["rows"][i], FR, (1, 1), seed=s * 9 + i * 4, lamps=2, panes=2 if i == 0 else 1, frame_=.05, mat="paint")
            a.B(h[0] - .10, h[0] + h[2] + .10, -.20, .0, 2.575, 2.70, "#B9B7AA", "metal", .022)       # 卷帘门盒
            for u in (h[0] - .055, h[0] + h[2] + .015):
                a.b(u, u + .040, -.075, -.03, h[1] - .02, 2.58, "#A3A69F", "metal", "kb", .02, .5)
            a.b(h[0], h[0] + h[2], -.12, -.09, 2.545, 2.58, "#9BA09A", "metal", "")
        shopdoor(a, 2.62, .14, 1.55, 2.4, FR, cfg["room"])
        if cfg.get("noren"):
            norens(a, cfg["noren"], 2.66, 4.13, 1.70, 2.35, -.17, 4, inset=.08)
        board(a, "shoten", swap, .44, 5.76, 2.86, 3.78, -.178, cfg.get("boardc", "#D9D4C4"), .08, .11, "paint", hexk(LOW, .9), lamps=4, lampc=cfg.get("lampc", "#3F5F58"))
        awning(a, .20, 6.0, 2.72, 1.15, .42, cfg["awn"], 11, seed=s)
        sidesign(a, "v_shoten", swap, 6.07, -.95, -.25, 3.95, 6.75)
        wire(a, [(.16, -.06, zf - .75), (.30, -.05, 5.7), (.28, -.05, 4.4), (.24, -.05, 3.98)], .007)
        cfg["props"](a, "F")
    flagpole(a, x0 + 2.55, y0 - 1.25, cfg["flag"])
    lightbox(a, x1 - 1.55, y0 - 1.05, "v_hana", swap, .42, .95, -.4, cord=(x1 - 1.72, y0, .42))
    # —— 两侧、背面
    holes = dict(R=[(2.0, 1.5, 1.4, .8), (2.0, 4.1, 1.5, 1.05), (5.6, 4.1, 1.5, 1.05)], L=[(1.4, .16, .95, 2.0), (1.6, 4.1, 1.5, 1.05), (5.4, 4.1, 1.5, 1.05), (5.0, 1.5, 1.3, .8)],
                 B=[(.8, .16, .95, 2.0), (2.8, 1.4, 1.6, .95), (.9, 4.1, 1.5, 1.05), (3.8, 4.1, 1.5, 1.05)])
    for n, k in enumerate("RLB"):
        L, H = side[k][2], holes[k]
        G = [(h[0] - .05, h[1] - .06, h[2] + .10, h[3] + .11) for h in H]
        with a.at(*side[k][:2]):
            st = cfg["side"]
            if st == "tin":
                plaster(a, L, .1, z + .25, hexk(WALL, .8), H, step=1.6, damp=0, bump=0)
                tin(a, L, .18, z + .24, WALL, G, seed=n)
            elif st == "clap":
                plaster(a, L, .1, z + .25, hexk(WALL, .8), H, step=1.6, damp=0, bump=0)
                clap(a, L, .18, z + .22, WALL, G, .245, batten=.91, tone=.040, old=0, bcol=hexk(WALL, .93), mat="wall", piece=1.1)
            elif st == "plank":
                plaster(a, L, .1, z + .25, hexk(WALL, .8), H, step=1.6, damp=0, bump=0)
                planks_v(a, L, .18, z + .22, WALL, G, .26, 0, "paint", True, .07)
            else:
                plaster(a, L, .1, z + .25, WALL, H, seed=6 + n, step=.62)
                flake(a, L * .45, 2.9, .26, .20, WALL, lath=True), flake(a, L - .6, 1.4, .20, .30, WALL), flake(a, .5, 5.2, .2, .16, WALL), flake(a, L * .62, .75, .30, .20, WALL, "#B0A998")
                patch(a, L * .30, 3.4, .7, .4, hexk(WALL, .94)), patch(a, L * .8, 5.7, .55, .5, hexk(WALL, 1.05))
                crack(a, [(L * .5, 6.4), (L * .52, 6.0), (L * .49, 5.6), (L * .53, 5.1), (L * .51, 4.8)]), crack(a, [(L * .2, .4), (L * .22, .9), (L * .19, 1.3), (L * .23, 1.8)])
            for u in (.25, L * .5, L - .3):
                streak(a, u, z + .20, r.uniform(.10, .16), r.uniform(.7, 1.6), WALL, .80, y=-.045 if st in ("tin", "clap", "plank") else -.006, mat="wall") if st == "plaster" else None
            for i, h in enumerate(H):
                if h[3] == 2.0:
                    sidedoor(a, h[0], h[1], h[2], h[3], "#8E9A94", "frost" if k == "L" else None)
                else:
                    small = h[3] < .85
                    alu(a, *h, "frost" if small else None, None, lattice=small, hood_=None if small or i % 2 else hexk(LOW, 1.05), wallc=WALL if st == "plaster" else None, seed=n * 5 + i)
            if k == "R":
                meterbox(a, .55, 1.50, 3.6)
            cfg["props"](a, k)
    outdoor(a, x1 + .28, 2.6, 0, pi / 2, duct=2.7)
    gasset(a, x0 + 4.2, y1 + .24, 0, 2)
    for x, sx in ((x1, 1), (x0, -1)):
        pipe(a, [(x + sx * .055, y1 - .20, z + .05), (x + sx * .055, y1 - .20, .16), (x + sx * .10, y1 - .16, .05)], "#8A857B" if sx > 0 else "#8A6A58", wall=(-sx, 0, 0))
        a.B(x + sx * .01, x + sx * .13, y1 - .28, y1 - .12, z - .02, z + .16, "#8A857B", "metal", .016)
    # —— 屋面：平铺的铁皮、女儿墙背面、水箱、外机
    a.put(K.sheet(lambda p, q: np.stack([x0 + p * W, y0 + .2 + q * (y1 - y0 - .2), z + .10 - .10 * q + .008 * np.sin(p * 21) * np.sin(q * 9)], 1), 6, 8, W, y1 - y0), "metal", c["roof"], 0, k=1 + .10 * noise(np.tile(np.linspace(0, 6, 7), 9), np.repeat(np.linspace(0, 9, 9), 7), .8, 5), occ=.4)
    for i in range(12):
        u = lerp(x0 + .25, x1 - .25, i / 11)
        a.bar((u, y0 + .22, z + .115), (u, y1 - .05, z + .018), .045, .035, hexk(c["roof"], r.normal(1.04, .05)), "metal", wear=.6)
    for p, q in (((x1, y0 + .2), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0 + .2))):
        T.beam(a, (*p, z + .27), (*q, z + .27), .20, .12, "stone", "#B9BDB4", segs=5, bevel=.016)
    T.inner(a, x0, x1, y0 + .2, y1, z - .05, z + .30, hexk(WALL, .85), "rkl")
    a.put(T.poly([(x1, y0 + .22, z), (x0, y0 + .22, z), (x0, y0 + .22, zf), (x1, y0 + .22, zf)]), "wall", hexk(WALL, .88), 0, occ=.3)
    for x, f in ((x0, 1), (x1, -1)):
        q = [(x, y0 + .22, z), (x, y0, z), (x, y0, zf), (x, y0 + .22, zf)]
        a.put(T.poly(q if f > 0 else q[::-1]), "wall", WALL, 0, occ=.3)
    for i in range(5):                                                                         # 女儿墙背后的斜撑
        u = lerp(x0 + .5, x1 - .5, i / 4)
        T.beam(a, (u, y0 + .24, z + .05), (u, y0 + .24, zf - .12), .06, .05, "wood", "#7A6450", up=(0, 1, 0))
        T.beam(a, (u, y0 + .28, zf - .30), (u, y0 + .95, z + .14), .06, .05, "wood", "#7A6450", up=(0, 1, 1))
    watertank(a, .05, 2.7, z)
    outdoor(a, -1.9, 1.0, z + .05, .2, lite=True), outdoor(a, -1.9, 2.2, z + .03, 0, lite=True)


def copper_cap(a, x0, x1, z0, z1, col, d0=.1, d1=.27):
    """女儿墙的压顶：一节节铜皮包着，接缝起棱，往下淌一点绿锈。"""
    r = a.rng
    n = max(3, int((x1 - x0) / .62))
    for i in range(n):
        p, q = lerp(x0, x1, i / n) + .002, lerp(x0, x1, (i + 1) / n) - .002
        c = hexk(col, r.normal(1, .06))
        V = [(p, -d0, z0), (q, -d0, z0), (q, -d0, z1 - .02), (p, -d0, z1 - .02), (p, 0, z1 + .012), (q, 0, z1 + .012), (q, d1, z1 - .01), (p, d1, z1 - .01), (p, d1, z0 - .03), (q, d1, z0 - .03), (p, 0, z0), (q, 0, z0)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7), (7, 6, 9, 8), (10, 11, 1, 0)], [0, .7, .2, .2, .2]).box_uv(r), "metal", c, 0, k=[.85, .85, 1.05, 1.05, 1.08, 1.08, .95, .95, .7, .7, .6, .6], occ=.35)
        a.b(q - .010, q + .014, -d0 - .010, d1, z1 - .02, z1 + .020, hexk(col, 1.08), "metal", "b", 0, .6)
        if r.random() < .6:
            h = r.uniform(.05, .14)
            u = r.uniform(p + .05, q - .05)
            a.put(K.Piece([(u - .02, -d0 - .004, z0 + .05), (u + .02, -d0 - .004, z0 + .05), (u + .006, -d0 - .004, z0 + .05 - h), (u - .006, -d0 - .004, z0 + .05 - h)], [(3, 2, 1, 0)]).box_uv(), "metal", "#A9CDBE", 0, occ=.2)
    for x, f in ((x0, -1), (x1, 1)):
        V = [(x, d1, z0 - .03), (x, -d0, z0), (x, -d0, z1 - .02), (x, 0, z1 + .012), (x, d1, z1 - .01)]
        a.put(K.Piece(V if f < 0 else V[::-1], [(0, 1, 2, 3, 4)]).box_uv(r), "metal", col, 0, occ=.35)


def shopdoor(a, x, z, w, h, col, cell_):
    """店门：两扇大玻璃推拉门，下面一截实板，贴着营业牌和小招贴，门口铜轨。"""
    d, f = .09, .08
    for q in (x - f, x + w):
        a.B(q, q + f, -.055, d, z - .02, z + h + .02, col, "paint", .010)
    a.B(x - f - .03, x + w + f + .03, -.075, d, z + h, z + h + .11, col, "paint", .012)
    reveal(a, x, z, w, h, d + .02, col, "paint")
    for i in range(2):
        p, y = x + w * i / 2 - (.03 if i else 0), d - .035 * (1 - i)
        q = p + w / 2 + .03
        pane(a, p + .03, q - .03, z + .34, z + h - .04, y - .006, cell_, (i * .5, .12, i * .5 + .5, .98), True)
        sash(a, p, q, z + .012, z + h - .005, y, col, 1, 1, .060, .034, mat="paint", kick=.32)
        zz = z + h * .56
        a.b(p + .06, q - .06, y - .034, y - .004, zz - .022, zz + .022, col, "paint", "klr", .03, .5)
        hx = q - .10 if i == 0 else p + .10
        a.tube([(hx, y - .036, z + .92), (hx, y - .075, z + .95), (hx, y - .075, z + 1.25), (hx, y - .036, z + 1.28)], .010, BRASS, "metal", 5)
        glints(a, p + .08, q - .08, z + .42, z + h - .12, y - .012, 2, seed=int(x * 9) + i)
    a.front("open", x + .30, x + .44, z + 1.52, z + 1.76, d - .055, mat="print", occ=.2)
    a.tube([(x + .32, d - .056, z + 1.76), (x + .37, d - .058, z + 1.84), (x + .42, d - .056, z + 1.76)], .004, "#5A4030", "cloth", 3, False)
    a.front("notes", x + w - .30, x + w - .14, z + 1.50, z + 1.70, d - .024, mat="print", occ=.2)
    a.B(x - f, x + w + f, -.16, d, z - .20, z + .010, "#A9A294", "stone", .016)
    a.b(x + .15, x + w - .15, -.62, -.18, 0, .018, "#8A5A46", "cloth", "b")                        # 门口的棕垫
    a.b(x + .22, x + w - .22, -.56, -.24, .017, .020, "#A9785C", "cloth", "b", 0)


def sidesign(a, key, swap, x, y0, y1, z0, z1):
    """伸出墙外的竖招牌：铁框、两面立体字、上下铁花托架、顶上小帽、斜拉铁丝。"""
    t = .09
    a.B(x - t, x + t, y0, y1, z0, z1, "#8B9392", "metal", .020)
    a.B(x - t - .02, x + t + .02, y0 - .02, y1 + .02, z1, z1 + .045, "#7E8E88", "metal", .012)
    a.B(x - t - .012, x + t + .012, y0 - .012, y1 + .012, z0 - .035, z0, "#7E8E88", "metal", .010)
    for s in SIDES:
        u = x + s * (t + .012)
        P = [(u, y0 + .03, z0 + .05), (u, y1 - .03, z0 + .05), (u, y1 - .03, z1 - .05), (u, y0 + .03, z1 - .05)]
        signface(a, key, swap, P if s > 0 else [P[1], P[0], P[3], P[2]], raised=.012)
        for q in (y0 + .012, y1 - .012):
            a.b(*sorted((x + s * t, x + s * (t + .022))), q - .012, q + .012, z0, z1, "#A3ABA8", "metal", "", 0, .6)
    for zz in (z0 + .35, z1 - .35):
        a.bar((x, y1, zz), (x, .04, zz), .040, .040, IRON, "metal")
        a.b(x - .07, x + .07, -.012, .01, zz - .08, zz + .08, IRON, "metal")
        g = np.linspace(.2, 4.6, 8)
        q = .070 * (1 - g / 7.5)
        a.put(K.tube(np.stack([0 * g + x, -.125 + q * np.cos(g), zz - .095 + q * np.sin(g)], 1), .008, 4, up=(1, 0, 0)), "metal", IRON, 0, smooth=True)
    a.tube([(x, y0 + .05, z1 + .04), (x - .10, -.01, z1 + .42)], .006, IRON, "metal", 3, False)


def watertank(a, x, y, z):
    """屋顶水箱：角铁架子上的一只方箱，爬梯、水管、检修盖。"""
    a.B(x - .62, x + .62, y - .47, y + .47, z + .22, z + .75, "#C5C6BE", "paint", .040)
    for zz in (.38, .56):
        a.b(x - .635, x + .635, y - .485, y + .485, z + zz, z + zz + .025, "#AEB0A8", "paint", "bt", 0, .5)
    for sx in SIDES:
        for sy in SIDES:
            a.bar((x + sx * .55, y + sy * .40, z), (x + sx * .55, y + sy * .40, z + .23), .05, .05, "#7E8784", "metal", up=(0, 1, 0))
    a.tube([(x + .66, y, z + .30), (x + .76, y, z + .28), (x + .76, y, z + .06), (x + 1.6, y + .1, z + .06)], .024, "#9AA39F", "metal", 6)
    a.put(K.lathe([(.17, 0), (.17, .012), (.15, .030), (.001, .034)], 10).move(x - .25, y, z + .735), "paint", "#B4B6AE", 0, smooth=True)


def front_shop_snow(a, s, d, cfg):
    x0, x1, y0, y1, z, zf = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "zf"))
    W = x1 - x0
    snowsheet(a, lambda u, v: np.stack([x0 + .10 + u, y0 + .24 + v, z + .11 - .10 * v / (y1 - y0)], 1), W - .20, y1 - y0 - .34, .17, 9, 9, "lrfb", 0, s, rim=.5, wob=.6, fine=False)
    snowsheet(a, lambda u, v: np.stack([x0 - .05 + u, y0 - .10 + v, 0 * u + zf + .120], 1), W + .10, .36, .13, 13, 1, "lrfb", .03, s + 1, fine=False)
    icicles(a, (x0 + .05, y0 - .125, zf + .0), (x1 - .05, y0 - .125, zf + .0), 5, .05, .20, .011, s + 2)
    for i, (X0, X1, Y0, Y1) in enumerate(((x1 - .10, x1 + .10, y0 + .24, y1 + .10), (x0 - .10, x0 + .10, y0 + .24, y1 + .10), (x0 - .10, x1 + .10, y1 - .10, y1 + .10))):
        snowsheet(a, lambda u, v: np.stack([X0 + u, Y0 + v, 0 * u + z + .33], 1), X1 - X0, Y1 - Y0, .11, 1 if i < 2 else 9, 10 if i < 2 else 1, "lrfb", .02, s + 3 + i, rim=.7, fine=False)
    snowtop(a, -.58, .68, 2.22, 3.18, z + .75, .13, s + 7)
    for y in (1.0, 2.2):
        snowtop(a, -2.28, -1.52, y - .14, y + .14, z + .70, .09, s + 8, .4, rim=.6)
    with a.at((x0, y0, 0)):
        awning_snow(a, .20, 6.0, 2.72, 1.15, .42, .10, s)
        snowtop(a, .33, 5.87, -.22, -.06, 3.885, .07, s + 9, .5, .01)
        for u in (.60, 3.40):
            snowtop(a, u, u + 2.2, -.41, -.02, lambda x, y: 5.51 + y * .25, .08, s + 10, .4)
        snowtop(a, 5.96, 6.18, -.97, -.23, 6.79, .10, s + 11, .3)
        cfg["snow"](a)
    side = T.sides(x0, x1, y0, y1)
    for k, u in (("R", 5.6), ("L", 5.4), ("B", .9)):                                            # 侧面、背面的小雨披
        with a.at(*side[k][:2]):
            snowtop(a, u - .10, u + 1.60, -.31, -.02, lambda x, y: 5.36 + y * .31, .07, s + 14, .5)
    with a.at((x1 - 1.55, y0 - 1.05, 0), -.4):
        snowtop(a, -.23, .23, -.13, .13, 1.175, .07, s + 12, .25)
    snowtop(a, x1 + .13, x1 + .43, 2.21, 2.99, .67, .10, s + 13, .3)


# ============================================================================ 各店自己的家当
def props_B(a, w):
    """青湾商店：果蔬箱、冰柜、扭蛋机、明信片架、二楼晒被子。"""
    if w == "F":
        for i, (u, kind, pr, lb, dp) in enumerate(((.75, "apple", 2, 0, 1), (1.50, "mikan", 0, 1, 1), (2.18, "leafy", 9, 2, 1), (5.0, "tomato", 10, 0, 1), (5.62, "persimmon", 5, 1, 1))):
            fruitbox(a, u, -.62, .34 if i % 2 == 0 else .30, .70, .50, .20, kind, "#B08E64", 0, .20, pr, lb)
            a.B(u - .29, u + .29, -.80, -.42, 0, .30, hexk("#8E7354", a.rng.normal(1, .06)), "wood", .010)
            for q in (.08, .17):
                a.b(u - .292, u + .292, -.803, -.417, q, q + .010, "#4E3D2C", "wood", "tb", 0)
        futon(a, 3.75, 4.60, 1.05, .62, -.20, "#F1EDE2", "#7F9DBE")
        plate(a, "enamel", 2.40, 2.56, 1.50, 1.78, -.045, (.004, .01, .33, .99))
        paperon(a, "post_hike", 5.95, 6.13, 1.20, 1.52, -.090)
        bulbs(a, [(.35, -.95, 2.28), (3.1, -.98, 2.28), (5.85, -.95, 2.28)], 10, .05)
        a.tube([(2.45, -.30, 0), (2.45, -.30, 1.45)], .016, IRON, "metal", 5)                      # 明信片转架
        for zz in (.75, 1.05, 1.35):
            for q in range(4):
                with a.at((2.45, -.30, zz), q * pi / 2 + .5):
                    a.front("post_card", -.10, .10, -.10, .12, -.085, (.25 * q, .34 * (zz > 1), .25 * q + .5 if q < 3 else 1, .34 * (zz > 1) + .66), mat="print", occ=.2)
                    a.b(-.105, .105, -.095, -.080, -.125, -.095, IRON, "metal", "")
        a.put(K.lathe([(.15, 0), (.15, .02), (.02, .035)], 10).move(2.45, -.30, 0), "metal", IRON, 0, smooth=True)
        broom(a, .16, -.24, .0, (.02, .16), 1.15)
    elif w == "R":
        icebox(a, 1.10, -.42, 0, 0)
        for q in range(2):
            gacha(a, 4.35 + q * .42, -.24, 0, ("#C9402E", "#3F7F8C")[q])
        enamel(a, 1, 3.85, 1.25, .30, .42), enamel(a, 0, 3.85, 1.75, .30, .42)
        beercase(a, 7.6, -.26, 0, "#D9A33E", .05, False), beercase(a, 7.6, -.26, .315, "#B9584A", -.05)
    elif w == "L":
        for i, (u, sh, fl, c) in enumerate(((3.0, "bush", "#D9667A", "#B96F4E"), (3.36, "stem", None, "#7F9A94"), (3.70, "blade", None, "#C98F62"), (4.05, "bush", "#E9B64A", "#6F7F86"))):
            pot(a, u, -.22, 0, .13, .21, c, .34 + .08 * (i % 2), 28, flower=fl, shape=sh)
        bike(a, 7.2, -.36, pi / 2 + .04, "#6F9A8C", .12)
    else:
        beercase(a, 5.3, -.28, 0, "#C9883E", .1, False), bucket(a, 2.2, -.26), a.B(4.8, 5.05, -.4, -.05, 0, .30, "#8E7354", "wood", .01)


def icebox(a, x, y, z=0.0, yaw=0.0):
    """冰柜：圆角的铁皮柜、斜玻璃盖、里面一格格冰棍，侧面“アイス”。"""
    w, d, h = 1.05, .62, .80
    with a.at((x, y, z), yaw):
        a.rbox(-w / 2, w / 2, -d / 2, d / 2, .06, h, .06, "#DCEAEA", "paint", 2, .020)
        a.b(-w / 2 + .02, w / 2 - .02, -d / 2 + .03, d / 2 - .02, 0, .07, "#4B4D4E", "metal", "tb")
        a.front("aisu", -w / 2 + .05, w / 2 - .05, .16, .55, -d / 2 - .004, mat="print", occ=.2)
        a.b(-w / 2 - .008, w / 2 + .008, -d / 2 - .012, d / 2 + .008, .66, .70, "#C9402E", "paint", "", 0, .6)
        for q, (y0, y1, zz) in enumerate(((-d / 2 + .02, .02, h + .012), (-.02, d / 2 - .02, h + .030))):
            a.b(-w / 2 + .03, w / 2 - .03, y0, y1, h - .002, zz - .004, "#8FC0CC", "paint", "b", 0)
            for i in range(6):
                for j in range(2):
                    c = ("#F2A7B4", "#F6E3A0", "#9FD0D8", "#D9B08A", "#F6F2E8")[(i * 2 + j + q) % 5]
                    a.b(-w / 2 + .07 + i * .155, -w / 2 + .19 + i * .155, y0 + .03 + j * .125, y0 + .125 + j * .125, zz - .004, zz + .002, c, "paint", "b", 0)
            for e in ((-w / 2 + .015, -w / 2 + .045), (w / 2 - .045, w / 2 - .015)):
                a.b(*e, y0, y1, h - .002, zz + .012, "#D6D8D4", "metal", "b", 0, .6)
            for e in ((y0, y0 + .03), (y1 - .03, y1)):
                a.b(-w / 2 + .045, w / 2 - .045, *e, h - .002, zz + .012, "#D6D8D4", "metal", "b", 0, .6)
        for i in range(3):
            q = [(-w / 2 + .15 + i * .3, -.22, h + .016), (-w / 2 + .18 + i * .3, -.22, h + .016), (-w / 2 + .30 + i * .3, -.04, h + .016), (-w / 2 + .27 + i * .3, -.04, h + .016)]
            a.put(K.Piece(q, [(0, 1, 2, 3)]).box_uv(), "paint", "#E3F1F0", 0, occ=.1)
        for sx in SIDES:
            for sy in SIDES:
                a.b(sx * .44 - .03, sx * .44 + .03, sy * .24 - .03, sy * .24 + .03, 0, .07, "#3A3A3A", "paint", "t")


def props_C(a, w):
    """花茶堂：竹帘、红毡长凳、茶箱、大茶缸。"""
    r = a.rng
    if w == "F":
        bench(a, 1.25, -.28, 1.80, .40, .46, "#A07E5A", 0, "#C0432F")
        a.b(.95, 1.35, -.40, -.16, .472, .486, "#4A332A", "wood", "b")                          # 茶盘
        R.teapot(a, 1.08, -.28, .486, 1.0, "#5E7F6A"), R.cup(a, 1.24, -.22, .486), R.cup(a, 1.25, -.34, .486)
        cat(a, 1.80, -.26, .475, -.4, "sit", "#5A544E", "#3A3632", "#EDE6DA")
        sudare(a, .36, 2.20, 1.42, 2.28, -.115)
        for x in (2.40, 4.44):
            lantern(a, x, -.62, 2.30, "lant_tea", 1.05, cap="#4A3A2E")
        for q, (x, y, h, c) in enumerate(((5.70, -.36, .62, "#B08C5C"), (6.12, -.30, .50, "#A37E50"))):        # 茶箱
            a.B(x - .24, x + .24, y - .20, y + .20, 0, h, c, "wood", .012)
            for zz in (.05, h - .09):
                a.b(x - .245, x + .245, y - .205, y + .205, zz, zz + .05, hexk(c, .82), "wood", "tb", .03, .5)
            a.front("tins", x - .12, x + .12, h * .28, h * .72, y - .2065, (.0 + .33 * q, 0, .167 + .33 * q, 1), mat="print", occ=.2)
        a.put(K.lathe([(.15, 0), (.20, .10), (.20, .30), (.13, .42), (.14, .46), (.11, .46)], 13).move(5.70, -.36, .62), "paint", "#6E4A34", .02, smooth=True)
        a.put(K.lathe([(.155, 0), (.14, .035), (.03, .06), (.03, .10), (.001, .10)], 13).move(5.70, -.36, 1.08), "wood", "#A07E5A", .02, smooth=True)
        a.puff(5.93, 6.31, -.46, -.12, .50, .92, "#D9CDA8", "cloth", 2, .40)
        tag(a, 14, 6.12, .60, -.47, .13, 0, False)
        pot(a, 2.22, -.52, 0, .14, .22, "#6F8F86", .44, 30, shape="stem"), pot(a, 4.62, -.30, 0, .13, .20, "#8E9A94", .30, 26, flower="#E9B64A")
        pot(a, 5.22, -.26, 0, .12, .18, "#5E7F6A", .36, 24, shape="blade")
        plate(a, "tins", 4.42, 4.60, 1.35, 1.72, -.03, (0, 0, .167, 1))
        paperon(a, "post_fire", 6.27, 6.44, 1.25, 1.55)
    elif w == "R":
        letterbox(a, 5.28, 1.25, "#4F7F6C"), beercase(a, 6.95, -.26, 0, "#4F7F9E", .04)
        bucket(a, 3.55, -.24, 0, .13, .24, "#8FA3A8")
        for q in range(3):
            pot(a, .35 + q * .34, -.26, 0, .12, .20, ("#6F7F86", "#B96F4E", "#8FA3A5")[q], .30, 24, flower=(None, "#D9667A", None)[q])
    elif w == "L":
        broom(a, 4.36, -.26, 0, (.10, .22))
        climb(a, [(3.0, -.05, .15), (3.12, -.05, .8), (2.95, -.05, 1.5), (3.2, -.05, 2.2), (3.0, -.05, 2.9), (3.4, -.05, 3.5)], 130, size=.12, thick=.016)
        climb(a, [(3.0, -.05, .6), (3.45, -.05, 1.2), (3.6, -.05, 1.9), (3.9, -.05, 2.5)], 70, size=.11)
        pot(a, 6.6, -.24, 0, .15, .24, "#5E7F6A", .5, 34, shape="stem"), pot(a, 6.98, -.22, 0, .12, .20, "#B96F4E", .3, 26, flower="#F1EAD6"), pot(a, 6.25, -.2, 0, .11, .17, "#8FA3A5", .3, 20, shape="blade")
    else:
        bucket(a, 5.5, -.25)


def tawara(a, x, y, z, L=.62, r_=.19, col="#D4B36A", yaw=0.0):
    """稻草米俵：横躺的草包，几道绳子，两头编的圆盖。"""
    with a.at((x, y, z + r_), yaw):
        p = K.lathe([(.02, -L / 2 - .012), (r_ * .62, -L / 2 - .006), (r_ * .92, -L / 2 + .02), (r_, -L * .30), (r_ * .97, -L * .10), (r_ * .97, L * .10), (r_, L * .30), (r_ * .92, L / 2 - .02), (r_ * .62, L / 2 + .006), (.02, L / 2 + .012)], 12, a.rng, .012)
        a.put(p.turn(0, pi / 2, 0), "wood", col, .02, smooth=True, k=np.tile(1 + .10 * np.where(np.arange(12) % 2, 1, -1), 10))
        for q in (-.34, -.12, .12, .34):
            g = np.linspace(0, TAU, 10)
            a.put(K.tube(np.stack([0 * g + q * L * 1.05, (r_ + .006) * np.cos(g), (r_ + .006) * np.sin(g)], 1), .014, 3, caps=False, up=(1, 0, 0)), "wood", "#A9823E", .04, smooth=True)


def props_D(a, w):
    """富士米店：米俵堆、米袋、磅秤、运货自行车、屋檐下的猫。"""
    if w == "F":
        bench(a, 1.25, -.28, 1.80, .38, .46, "#A07E5A")
        for q in range(3):
            a.puff(.45 + q * .42, .84 + q * .42, -.44, -.12, .462, .80, ("#EDE3C8", "#E3D3AC", "#F1EADA")[q], "cloth", 2, .40)
            a.front("sack", .54 + q * .42, .75 + q * .42, .50, .74, -.446, mat="print", occ=.2)
            a.tube([(.58 + q * .42, -.28, .80), (.645 + q * .42, -.29, .825), (.71 + q * .42, -.28, .80)], .012, ("#B5432F", "#54788C", "#B5432F")[q], "cloth", 5)
        for q, (x, y, z) in enumerate(((5.62, -.62, 0), (5.62, -.24, 0), (5.62, -.43, .325))):
            tawara(a, x, y, z)
        for x in (2.40, 4.44):
            lantern(a, x, -.62, 2.30, "lant_fest", 1.0)
        cat(a, 5.66, -.43, .705, -.6, "sleep", "#E9E0D0", "#8A7C6C", "#F6F1E6")
        a.B(4.52, 4.92, -.50, -.12, 0, .10, "#5F7F78", "metal", .012), a.B(4.54, 4.90, -.48, -.14, .10, .125, "#CDD2D2", "metal", .004)      # 磅秤
        a.B(4.68, 4.76, -.14, -.06, .08, .92, "#5F7F78", "metal", .010)
        a.put(K.lathe([(.14, 0), (.145, .02), (.145, .05), (.125, .06)], 16).turn(pi / 2, 0, 0).move(4.72, -.08, 1.02), "metal", "#5F7F78", 0, smooth=True)
        a.put(K.Piece([(4.72 + .125 * cos(t), -.1395, 1.02 + .125 * sin(t)) for t in np.arange(14) * TAU / 14], [tuple(range(14))], None, cuv("scale", [(.5 + .5 * cos(t), .5 + .5 * sin(t)) for t in np.arange(14) * TAU / 14])), "print", "#FFFFFF", 0, occ=.2)
        enamel(a, 2, 4.50, 1.55, .22, .32, -.03), enamel(a, 1, 6.36, 1.50, .20, .30, -.03)
        pot(a, 2.20, -.52, 0, .14, .23, "#7F6A54", .44, 28, shape="stem")
        paperon(a, "post_hike", .06, .33, 1.35, 1.75, tilt=-.03)
    elif w == "R":
        letterbox(a, 5.28, 1.25), beercase(a, 6.95, -.26, 0, "#D9A33E", .04, False)
        bucket(a, 3.55, -.24)
        T.bush(a, (.35, -.30, .22), (.34, .20, .26), 84, LEAF, .095, .02, "#D9667A")
    elif w == "L":
        bike(a, 3.55, -.36, pi / 2 + .04, "#4A5A62", .12, True, "#B08E64")
        for i, (u, sh, fl, c) in enumerate(((6.5, "bush", "#E9B64A", "#B96F4E"), (6.86, "stem", None, "#6F7F86"), (7.2, "blade", None, "#7F9A94"))):
            pot(a, u, -.22, 0, .13, .21, c, .34 + .08 * (i % 2), 28, flower=fl, shape=sh)
    else:
        bucket(a, 5.5, -.25)
        for q in range(2):
            tawara(a, 1.4 + q * .1, -.26 - .0 * q, .0 + q * .36, .60, .18)


def props_E(a, w):
    """青山花店：阶梯花架、花桶、吊篮、爬满墙的蔷薇、浇水壶。"""
    r = a.rng
    if w == "F":
        for i, u in enumerate((.75, 1.50, 2.18, 5.0, 5.62)):                                    # 两级木阶，一桶桶花（位置照旧版的货架）
            a.B(u - .34, u + .34, -.90, -.62, 0, .14, "#C9A676", "wood", .010), a.B(u - .34, u + .34, -.62, -.34, 0, .34, "#C2A070", "wood", .010)
            for q in range(2):
                flowerbucket(a, u - .17 + q * .34, -.76, .14, .095, .19, i * 2 + q, .34, 9)
                if q == i % 2 or i in (0, 4):
                    flowerbucket(a, u - .16 + q * .33, -.47, .34, .10, .21, i * 2 + q + 3, .42, 9)
            if i % 2 == 0:
                tag(a, (2, 0, 6)[i // 2], u, .02, -.905, .09, 0, False)
        for x in (.22, 2.46, 4.32):
            hangbasket(a, x + .05, -.60, 2.30, ("#E9596A", "#F6F2E8") if x != 2.46 else ("#B98AC0", "#F6D65C"))
        a.put(K.lathe([(.085, 0), (.095, .02), (.09, .17), (.075, .18)], 9).move(4.05, -.42, 0), "metal", "#6E94A6", 0, smooth=True)       # 浇水壶
        a.tube([(4.12, -.42, .05), (4.24, -.43, .14), (4.32, -.44, .22)], .014, "#6E94A6", "metal", 5), a.tube([(3.98, -.42, .16), (3.95, -.42, .25), (4.05, -.42, .29), (4.11, -.42, .17)], .010, "#6E94A6", "metal", 4)
        climb(a, [(6.02, -.12, .2), (6.08, -.11, 1.0), (5.98, -.11, 1.8), (6.06, -.11, 2.5)], 60, flower=("#E9596A", "#F2A0B4"), size=.09)
    elif w == "R":
        climb(a, [(.15, -.07, .2), (.30, -.07, 1.1), (.15, -.07, 2.0), (.55, -.07, 2.9), (.4, -.07, 3.7), (1.0, -.07, 4.5), (1.5, -.07, 5.6)], 150, flower=("#E9596A", "#F2A0B4", "#F6E3DC"), size=.12, thick=.020)
        climb(a, [(.30, -.07, 1.6), (1.0, -.07, 2.5), (1.6, -.07, 3.1), (2.3, -.07, 3.5)], 80, flower=("#E9596A", "#F2A0B4"), size=.11)
        for i in range(4):
            pot(a, 4.0 + i * .36, -.24, 0, .13, .21, ("#B96F4E", "#8FA3A5", "#C98F62", "#6F7F86")[i], .30 + .07 * (i % 2), 26, flower=("#D9667A", None, "#8F86B8", "#E9B64A")[i], shape=("bush", "blade", "bush", "stem")[i])
        fruitbox(a, 7.4, -.30, 0, .60, .40, .20, "none", "#8E7354", 0, 0)
    elif w == "L":
        for i in range(5):
            pot(a, 2.75 + i * .36, -.24, 0, .13, .21, ("#8FA3A5", "#B96F4E", "#E9E4D6", "#6F7F86", "#C98F62")[i], .30 + .08 * (i % 2), 26, flower=("#F1EAD6", "#D9667A", None, "#E9B64A", "#8F86B8")[i], shape=("bush", "bush", "blade", "bush", "stem")[i])
        broom(a, 6.75, -.26, 0, (.05, .20)), bucket(a, 7.05, -.28), bucket(a, 7.36, -.24, 0, .12, .22, "#6E94A6", "paint")
    else:
        for q in range(3):
            pot(a, 2.0 + q * .16, -.22 - .1 * (q % 2), .0, .10, .16, "#B96F4E", .02, 2, saucer=False)
        beercase(a, 5.3, -.28, 0, "#5E8F62", .1, False)


def props_F(a, w):
    """湖山堂：特价书车、杂志架、书摊、读报的长凳、猫。"""
    r = a.rng
    if w == "F":
        for i, (u, name, s0) in enumerate(((.75, "books1", .0), (1.50, "books3", .2), (2.18, "books2", .1), (5.0, "books1", .5), (5.62, "books3", .5))):      # 五只书箱：上面书脊朝天，下面一排
            a.B(u - .33, u + .33, -.84, -.42, 0, .30, hexk("#8E7354", r.normal(1, .06)), "wood", .010)
            z0 = .34 if i % 2 == 0 else .30
            a.b(u - .35, u + .35, -.87, -.85, z0 - .04, z0 + .14, "#B08E64", "wood", ""), a.b(u - .35, u + .35, -.39, -.37, z0 - .04, z0 + .24, "#B08E64", "wood", "")
            for q in SIDES:
                a.b(*sorted((u + q * .35, u + q * .33)), -.87, -.37, z0 - .04, z0 + .19, "#A58258", "wood", "")
            a.b(u - .33, u + .33, -.85, -.39, z0 - .04, z0 - .01, "#8E7354", "wood", "b")
            for row, (yy, zz) in enumerate(((-.80, z0), (-.60, z0 + .07))):
                x = u - .32
                while x < u + .28:                                                             # 一本本立着的书
                    t, h = r.uniform(.022, .048), r.uniform(.17, .235)
                    c = R.BOOKPAL[int(r.integers(len(R.BOOKPAL)))]
                    with a.at((x + t / 2, yy, zz - .01), R=rot(-.30, r.normal(0, .05), 0)):
                        a.b(-t / 2 + .001, t / 2 - .001, 0, .15, 0, h, c, "paint", "bk", .04, .4)
                        a.b(-t / 2 + .004, t / 2 - .004, .004, .146, h - .003, h + .0015, "#EFE6D0", "paint", "bfklr", 0)
                        a.b(-t / 2 + .003, t / 2 - .003, -.0015, 0, h * .55, h * .80, "#F3EAD2", "paint", "kbt", 0) if t > .028 else None
                    x += t + .002
            tag(a, (4, 0, 7, 3, 4)[i], u + .18, z0 + .14, -.60, .10, r.normal(0, .06))
        for q in range(3):
            plate(a, "covers", 2.405, 2.545, 1.05 + q * .30, 1.29 + q * .30, -.05, (.25 * q, .5, .25 * q + .25, 1), bolts=False)
            plate(a, "covers", 4.23, 4.37, 1.05 + q * .30, 1.29 + q * .30, -.05, (.25 * q + .25, 0, .25 * q + .5, .5), bolts=False)
        bulbs(a, [(.35, -.95, 2.28), (3.1, -.98, 2.28), (5.85, -.95, 2.28)], 10, .05)
        cat(a, 5.62, -.58, .53, .2, "loaf", "#4A4642", "#2E2A28", "#F1EBDD")
        paperon(a, "post_hike", 5.95, 6.13, 1.20, 1.52, -.090)
    elif w == "R":
        for q in range(2):
            gacha(a, 4.35 + q * .42, -.24, 0, ("#3F7F8C", "#D9A33E")[q])
        for i in range(3):                                                                     # 待收的旧书捆
            a.B(1.0 + i * .30, 1.27 + i * .30, -.42, -.12, 0, .22 + .05 * (i % 2), ("#D3C6A8", "#C9B48C", "#DCD0B4")[i], "paint", .006)
            a.b(1.12 + i * .30, 1.15 + i * .30, -.424, -.116, -.001, .224 + .05 * (i % 2), "#A8584A", "cloth", "b", 0)
        paperon(a, "fuji_dusk", 3.75, 4.35, 1.35, 1.75, -.045), paperon(a, "post_fire", 1.0, 1.40, 1.30, 1.88, -.045)
        beercase(a, 7.6, -.26, 0, "#D9A33E", .05, False)
    elif w == "L":
        bench(a, 3.4, -.30, 1.5, .36, .44), a.top("news", 3.0, 3.28, -.42, -.22, .4435, mat="print", occ=.2)
        bike(a, 7.0, -.36, pi / 2 + .04, "#A8584A", .12)
        pot(a, 4.45, -.22, 0, .13, .21, "#B96F4E", .36, 26, flower="#E9B64A"), pot(a, 2.60, -.22, 0, .13, .21, "#7F9A94", .42, 26, shape="stem")
        paperon(a, "post_hike", 3.1, 3.5, 1.30, 1.88, -.045)
    else:
        bucket(a, 2.2, -.26), a.B(4.8, 5.2, -.4, -.05, 0, .30, "#8E7354", "wood", .01)


def props_G(a, w):
    """河口食堂：蜡样柜、红灯笼、冰旗、写着今日菜的黑板、送外卖的车。"""
    r = a.rng
    if w == "F":
        for i, x in enumerate((.50, 2.40, 4.36)):
            lantern(a, x, -.72, 2.30, "lant_red", .95)
        for i, u in enumerate((.75, 1.50, 2.18, 5.0, 5.62)):                                    # 五只货箱照旧，换成食材
            fruitbox(a, u, -.62, .34 if i % 2 == 0 else .30, .70, .50, .20, ("leafy", "potato", "corn", "leafy", "tomato")[i], "#B08E64", 0, .20, (12, 4, 9, 1, 10)[i], (2, None, 1, None, 0)[i])
            a.B(u - .29, u + .29, -.80, -.42, 0, .30, hexk("#8E7354", r.normal(1, .06)), "wood", .010)
        iceflag(a, 5.12, -1.02, 2.20)
        with a.at((4.25, -.80, 0), .25):                                                       # A 字黑板
            for s in SIDES:
                with a.at((0, s * .16, 0), R=rot(s * .20, 0, 0)):
                    a.B(-.24, .24, -.014, .014, .04, .86, "#8A6242", "wood", .008)
                    (a.front if s < 0 else a.back)("chalk", -.205, .205, .12, .82, s * .016, mat="print", occ=.2)
        for q in range(4):
            paperon(a, "menu", 2.415, 2.535, .95 + q * .38, 1.30 + q * .38, -.035, (.125 * q, 0, .125 * q + .125, 1), tape=False) if q < 3 else None
            paperon(a, "menu", 4.245, 4.365, .95 + q * .38, 1.30 + q * .38, -.035, (.125 * q + .5, 0, .125 * q + .625, 1), tape=False) if q < 3 else None
        futon(a, .95, 4.60, .95, .58, -.20, "#EFE6D8", "#C98F7A")
    elif w == "R":
        a.B(4.05, 4.47, -.42, -.02, 1.90, 2.42, "#A9ACA8", "metal", .030)                       # 油烟管
        for q in range(4):
            a.B(4.10, 4.42, -.38, -.05, 2.42 + q * 1.0, 3.41 + q * 1.0, hexk("#B4B6B1", r.normal(1, .05)), "metal", .018)
        a.B(4.02, 4.50, -.44, .0, 6.42, 6.54, "#8F9490", "metal", .025)
        for q in range(2):
            beercase(a, 7.6, -.26, q * .315, ("#D9A33E", "#B9584A")[q], .05 * (-1) ** q, q == 1)
        bucket(a, 3.7, -.24)
    elif w == "L":
        bike(a, 3.5, -.36, pi / 2 + .04, "#B5432F", .12, False, "#C9CCC8")
        for i in range(2):
            pot(a, 7.0 + i * .36, -.24, 0, .13, .21, ("#B96F4E", "#6F7F86", "#8FA3A5")[i], .32, 26, flower=("#D9667A", None, "#E9B64A")[i], shape=("bush", "blade", "stem")[i])
        broom(a, 4.72, -.26, 0, (.03, .20))
    else:
        beercase(a, 5.3, -.28, 0, "#C9883E", .1), bucket(a, 2.2, -.26)


def iceflag(a, x, y, z, w=.40, h=.52):
    """刨冰旗，挂在棚沿下。"""
    a.tube([(x - .03, y, z + .01), (x + w + .03, y, z + .01)], .009, "#E9E2CC", "paint", 5)
    f = a.rng.uniform(0, 6)
    p = K.sheet(lambda s, t: np.stack([x + s * w, y + .025 * np.sin(s * 5 + f) * (1 - t), z - h + t * h], 1), 4, 5, 1, 1)
    p.uv = cuv("ice", p.uv)
    a.put(p, "print", "#FFFFFF", 0, sway=.05 * (z - p.V[:, 2]) / h, smooth=True, occ=.3)


def snow_goods(a):
    """货箱、阶梯上落的薄雪（棚子外面那一条）。"""
    for u in (.75, 1.50, 2.18, 5.0, 5.62):
        snowtop(a, u - .30, u + .30, -.86, -.72, .47, .045, int(u * 10), .7)


# ============================================================================ 街道件。原点、尺寸、挂线点和 m5_town 的 jstreet 一致；新增的件原点都在落地中心，正面朝 −Y
def stained(a, p, mat, col, z0=0.0, z1=1.0, dark=.70, **k):
    """立着的件：靠地一截发污，往上变干净。"""
    z = p.V[:, 2]
    return a.put(p, mat, col, 0, k=(dark + (1 - dark) * np.clip((z - z0) / (z1 - z0), 0, 1)) * (1 + a.rng.normal(0, .02, len(z))), **k)


def bolt(a, x, y, z, r_=.012, axis="y", s=-1, col="#8E8F8B"):
    t = np.arange(5) * TAU / 5 + .3
    ring = lambda q, h: np.stack([q * np.cos(t), q * np.sin(t), np.full(5, h)], 1)
    p = K.Piece(np.concatenate([ring(r_, 0), ring(r_ * .85, .012)]), [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)] + [(5, 6, 7, 8, 9)]).box_uv()
    p.turn(*((pi / 2 * -s, 0, 0) if axis == "y" else (0, pi / 2 * s, 0) if axis == "x" else (0, 0, 0)))
    a.put(p.move(x, y, z), "metal", col, 0)


def insulator(a, x, y, z, s=1.0, col="#EDE9DC", n=9):
    """瓷瓶：两三道伞裙，底下一根铁脚。"""
    prof, k = ([(.012, -.06), (.012, .0), (.058, .022), (.030, .050), (.063, .086), (.032, .112), (.055, .150), (.035, .20), (.044, .228), (.001, .248)], [.5, .5, 1.0, .75, 1.02, .75, 1.03, .8, 1.05, 1.08]) if s > .9 else (
        [(.012, .0), (.060, .024), (.030, .056), (.062, .100), (.034, .16), (.044, .225), (.001, .248)], [.5, 1.0, .75, 1.03, .8, 1.05, 1.08])       # 小的那几只省几圈
    a.put(K.lathe([(q * s, h * s) for q, h in prof], n).move(x, y, z), "paint", col, .02, smooth=True, k=np.repeat(k, n))


def bird(a, x, y, z, yaw=0.0, col="#8A6242", dark="#5A4030", s=1.0):
    """蹲着的麻雀。"""
    with a.at((x, y, z), yaw):
        a.put(R.ball(.036 * s, .056 * s, .038 * s, 8, 5).turn(.35, 0, 0).move(0, 0, .040 * s), "paint", col, .03, smooth=True, k=np.repeat([1.7, 1.5, 1.1, .85, .8], 8))
        a.put(R.ball(.027 * s, n=7, m=5).move(0, -.040 * s, .082 * s), "paint", dark, .02, smooth=True)
        a.put(R.ball(.018 * s, .012 * s, .014 * s, 6, 3).move(0, -.058 * s, .076 * s), "paint", "#EDE3CC", 0, smooth=True)
        a.put(K.Piece([(-.006 * s, -.064 * s, .084 * s), (.006 * s, -.064 * s, .084 * s), (0, -.084 * s, .078 * s), (0, -.064 * s, .092 * s)], [(0, 1, 2), (1, 3, 2), (3, 0, 2)]).box_uv(), "paint", "#3A3230", 0)
        a.put(K.Piece([(-.014 * s, .045 * s, .045 * s), (.014 * s, .045 * s, .045 * s), (.012 * s, .115 * s, .030 * s), (-.012 * s, .115 * s, .030 * s)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "paint", dark, 0)


def pole_hd(a, transformer=True, vine=True):
    """水泥电杆 11 m：杆身有环向的模板缝和水渍；双横担、瓷瓶、拉线夹、脚钉、街区牌、裹着的广告、通信线盒。"""
    r = a.rng
    zs = np.array([-.4, .0, .28, 1.0, 2.0, 3.0, 4.2, 5.5, 7.0, 8.4, 9.6, 11.0])
    rad = .17 - .0062 * zs
    P = np.stack([.012 * np.sin(zs * .6), .015 * np.sin(zs * .45 + 1), zs], 1)
    pt = lambda z: A3(np.interp(z, zs, P[:, 0]), np.interp(z, zs, P[:, 1]), z)
    q = K.tube(P, rad, 12, r, .003)
    a.put(q, "stone", "#BAB6AB", 0, smooth=True, k=(.80 + .20 * np.clip(q.V[:, 2] / 2.5, 0, 1)) * (1 + .05 * noise(np.arctan2(q.V[:, 1], q.V[:, 0]) * 2, q.V[:, 2], .9, 7)))
    a.put(K.lathe([(.108, 0), (.100, .045), (.055, .070), (.001, .075)], 12).move(*pt(10.98)), "stone", "#A19D93", 0, smooth=True)
    a.put(K.lathe([(.30, -.05), (.29, .03), (.20, .055), (.172, .06)], 12, r, .03), "stone", "#A8A294", 0, smooth=True)
    for i in range(6):                                                                         # 黄黑护套：两头翻边，磨花
        z0, z1 = .30 + i * .28, .30 + (i + 1) * .28
        c = ("#E1B045", "#4A4A4A")[i % 2]
        ring = K.lathe([(.182, 0), (.181, .28)], 12, r, .004).move(*(pt(z0) * [1, 1, 0] + [0, 0, z0]))
        a.put(ring, "paint", c, 0, smooth=True, k=1 + r.normal(0, .05, len(ring.V)))
    for z in (.34, 1.92):
        a.put(K.lathe([(.189, -.015), (.189, .015)], 12).move(*(pt(z) * [1, 1, 0] + [0, 0, z])), "metal", "#8E8F8B", 0, smooth=True)
    # 街区牌、编号牌、裹着的广告
    a.b(-.055, .055, -.190, -.178, 2.28, 2.74, "#8E8A82", "metal", "k", 0)
    a.front("block", -.052, .052, 2.285, 2.735, -.192, mat="print", occ=.3)
    n = 9
    g = np.linspace(-pi / 2 - 1.05, -pi / 2 + 1.05, n)
    rr = .162
    V = [(rr * cos(t) + .01, rr * sin(t), z) for z in (3.02, 3.82) for t in g]
    p = K.Piece(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
    p.uv = cuv("poleads", [(u, v) for i in range(n - 1) for u, v in ((i / (n - 1), 0), ((i + 1) / (n - 1), 0), ((i + 1) / (n - 1), 1), (i / (n - 1), 1))])
    a.put(p, "print", "#FFFFFF", 0, smooth=True, occ=.3)
    for z in (3.05, 3.79):
        a.put(K.lathe([(rr + .005, -.010), (rr + .005, .010)], 13).move(.01, 0, z), "metal", "#B4B8B6", 0, smooth=True)
    for i in range(12):                                                                        # 脚钉：左右交替，头上弯一点
        z, s = 2.55 + i * .48, 1 if i % 2 else -1
        c = pt(z)
        a.tube([c + [s * .10, .02, 0], c + [s * .28, .02, .012], c + [s * .30, .02, .040]], .012, "#8E8F8B", "metal", 3)
    # 两道横担、斜撑、U 形夹
    pts = [(0.0, y, 10.72) for y in (-.95, -.42, .55)]
    for z, y0, y1, w in ((10.45, -1.15, .75, .085), (9.55, -.95, .55, .075)):
        for dx in (-.12, .12):
            T.beam(a, (dx, y0, z), (dx, y1, z), .045, w, "metal", "#8F9490", segs=1, bevel=.008)
            for y in np.arange(y0 + .12, y1, .42):
                bolt(a, dx * 1.19, y, z, .012, "x", 1 if dx > 0 else -1)
        for y in (y0 * .7, y1 * .72):
            a.bar((0.0, y, z - .03), (0.0, .0, z - .52), .035, .035, "#8F9490", "metal")
        for y in (y0 + .06, y1 - .06, -.16, .16):
            a.bar((-.12, y, z), (.12, y, z), .022, .022, "#7E8280", "metal", caps=False)
        g = np.linspace(-pi / 2, pi / 2, 6)
        a.tube(np.stack([-.0 + .135 * np.sin(g) * 0 - .0, .125 * np.sin(g), 0 * g + z - .02], 1) + [.128, 0, 0], .010, "#7E8280", "metal", 4, False)
        for zz in (z - .52,):
            a.put(K.lathe([(.122, -.03), (.124, .03)], 12).move(*pt(zz)), "metal", "#7E8280", 0, smooth=True)
    for x, y, z in pts:
        a.b(x - .14, x + .14, y - .03, y + .03, z - .26, z - .215, "#8F9490", "metal")
        insulator(a, x, y, z - .215, n=7)
        a.tube([(x - .05, y - .035, z + .005), (x, y - .045, z + .010), (x + .05, y - .035, z + .005)], .006, "#5A5C5A", "metal", 4)        # 线夹
        a.tube([(x - .34, y, z - .01), (x - .10, y, z + .004), (x + .10, y, z + .004), (x + .34, y, z - .01)], .012, "#34373A", "paint", 4)
    for y in (-.80, -.35, .40):
        insulator(a, 0, y, 9.61, .62, "#7E5A48", 5)
    # 低压线架：三只鼓形瓷瓶
    a.bar((0, .16, 8.05), (0, .16, 8.75), .030, .05, "#8F9490", "metal", up=(0, 1, 0))
    for z in (8.15, 8.40, 8.65):
        a.put(K.lathe([(.018, -.045), (.045, -.032), (.025, 0), (.045, .032), (.018, .045)], 7).move(0, .215, z), "paint", "#EDE9DC", 0, smooth=True)
        a.tube([(-.24, .235, z - .01), (0, .248, z), (.24, .235, z - .01)], .011, "#34373A", "paint", 4)
    # 引下线：沿着杆身走，扎带一道道
    a.tube([(.02, -.17, 9.7), (.05, -.17, 8.0), (.04, -.165, 6.0), (.035, -.165, 4.4), (.03, -.180, 2.1)], .020, "#6C706E", "paint", 6)
    a.tube([(.07, -.14, 9.0), (.09, -.14, 7.2), (.085, -.14, 5.2)], .014, "#4B4D4E", "paint", 5)
    for z in np.arange(4.8, 9.5, 1.1):
        c = pt(z)
        w = np.interp(z, zs, rad) + .010
        a.put(K.lathe([(w, -.008), (w + .002, .008)], 10).move(*c), "metal", "#8E8F8B", 0, smooth=True)
    # 盘着的通信线、接头盒
    for q in range(2):
        g = np.linspace(0, TAU, 11)
        a.tube(np.stack([.20 + (.15 + .012 * q) * np.cos(g), -.02 - .015 * q + 0 * g, 5.15 + (.19 + .015 * q) * np.sin(g)], 1), .010, "#2E3032", "paint", 3, False)
    a.put(K.lathe([(.001, -.24), (.045, -.22), (.055, -.16), (.055, .16), (.045, .22), (.001, .24)], 9).turn(0, pi / 2, 0).move(-.05, .19, 6.05), "paint", "#3A3D3F", 0, smooth=True)
    a.tube([(-.30, .19, 6.05), (-.55, .19, 6.02)], .014, "#2E3032", "paint", 5), a.tube([(.20, .19, 6.05), (.50, .19, 6.03)], .014, "#2E3032", "paint", 5)
    a.B(-.14, .14, -.36, -.15, 3.98, 4.44, "#C3C5BD", "paint", .020)                             # 开关箱
    a.b(-.10, .10, -.366, -.358, 4.05, 4.37, "#AEB1A8", "paint", "k", 0)
    a.b(.06, .085, -.375, -.36, 4.16, 4.24, IRON, "metal", "k", 0)
    if transformer:
        for z in (7.75, 8.65):
            T.beam(a, (-.05, -.10, z), (-.05, -.62, z), .30, .05, "metal", "#8F9490", segs=2)
            a.put(K.lathe([(.138, -.04), (.140, .04)], 12).move(*pt(z)), "metal", "#7E8280", 0, smooth=True)
        c = A3(0, -.52, 7.80)
        a.put(K.lathe([(.22, 0), (.285, .03), (.300, .08), (.300, .84), (.322, .86), (.325, .93), (.300, .95), (.16, 1.05), (.001, 1.07)], 14, r, .003).move(*c), "metal", "#A7ACA8", 0, smooth=True, k=np.repeat([.7, .8, .9, 1.0, 1.06, 1.08, 1.05, 1.0, 1.0], 14))
        for i in range(9):                                                                     # 散热片
            t = TAU * i / 9 + .2
            o = A3(cos(t), sin(t), 0)
            a.bar(c + o * .325 + [0, 0, .16], c + o * .325 + [0, 0, .78], .024, .075, "#9BA19D", "metal", up=tuple(o), caps=True)
        for q in (-.14, 0, .14):
            insulator(a, q, -.52, 8.83, .85, n=6)
            a.tube([(q, -.52, 9.04), (q * 1.5, -.60, 9.26), (q * .9, -.56, 9.50)], .010, "#3A3C3A", "paint", 4)
        a.b(-.115, .115, -.858, -.846, 8.14, 8.40, "#E1B045", "paint", "k", 0)
        a.put(K.Piece([(-.02, -.862, 8.36), (.045, -.862, 8.36), (.008, -.862, 8.29), (.050, -.862, 8.29), (-.035, -.862, 8.17), (-.005, -.862, 8.265), (-.045, -.862, 8.265)], [(6, 5, 4), (6, 4, 5), (0, 6, 5, 2, 1)][::2]).box_uv(), "paint", "#2E2A28", 0)
        a.tube([(.20, -.40, 7.84), (.24, -.22, 7.70), (.12, -.12, 7.4)], .016, "#34373A", "paint", 5)
    else:
        a.B(-.16, .16, .13, .42, 5.1, 5.75, "#C6C6BD", "paint", .020)
        a.b(-.12, .12, .418, .428, 5.18, 5.66, "#AEB1A8", "paint", "f", 0)
    bird(a, -.12, .25, 10.50, 1.2)
    if vine:                                                                                   # 牵牛花一圈圈往上绕
        t = np.linspace(0, 1, 40)
        for ph, H, c in ((0, 3.6, ("#5B6FC0", "#7A5FB8")), (2.4, 2.7, ("#D9709A", "#F1EAF2"))):
            g = ph + t * TAU * 2.3
            zz = .04 + t * H
            w = np.interp(zz, zs, rad) + .030
            V = np.stack([w * np.cos(g) + np.interp(zz, zs, P[:, 0]), w * np.sin(g) + np.interp(zz, zs, P[:, 1]), zz], 1)
            a.tube(V[::3], np.linspace(.010, .005, 14), "#7A8A4E", "wood", 3, False)
            for i in range(int(22 * H)):
                u = r.random() ** .9
                gg, z = ph + u * TAU * 2.3 + r.normal(0, .5), .04 + u * H + r.normal(0, .05)
                o = A3(cos(gg), sin(gg), 0)
                w_ = np.interp(z, zs, rad) + r.uniform(.03, .09)
                cc = o * w_ + [0, 0, z]
                nn = unit(o + [0, 0, .45])
                if i % 7 == 0:
                    s1, s2 = unit(np.cross(o, [0, 0, 1])), A3(0, 0, 1)
                    cc = cc + o * .045
                    R0 = .058
                    V = [cc + (s1 * cos(k_) + s2 * sin(k_)) * R0 + o * .012 for k_ in np.arange(7) * TAU / 7] + [cc - o * .040]
                    f = K.Piece(V, [(k_, 7, (k_ + 1) % 7) for k_ in range(7)])
                    a.put(f, "plant", c[(i // 7) % 2], .05, k=np.r_[np.full(7, 1.05), 1.9], sway=.012, nrm=np.tile(nn, (8, 1)))
                else:
                    L = .105 * r.uniform(.7, 1.2)
                    dn = unit(A3(0, 0, -1) + np.cross(o, [0, 0, 1]) * r.normal(0, .8) + o * .25)
                    sd = unit(np.cross(dn, o))
                    a.put(K.Piece([cc - dn * L * .4, cc - dn * L * .25 + sd * L * .45, cc + dn * L * .6, cc - dn * L * .25 - sd * L * .45], [(0, 1, 2, 3)]), "plant", LEAF[int(r.integers(4))], .07, sway=.012, nrm=np.tile(nn, (4, 1)))
    for i in range(4):
        t = i * 1.6 + .5
        tuft(a, .24 * cos(t), .24 * sin(t), 0, 5, .16)
    return pts


def Pole(a):
    pts = pole_hd(a)
    return [("wire_%d" % (i + 1), p, 0.0) for i, p in enumerate(pts)], (-.18, .18, -.18, .18, 0, 11.0)


def PoleLamp(a):
    pole_hd(a, False, False)
    P = [(0, -.08, 5.70), (0, -.28, 5.98), (0, -.55, 6.22), (0, -1.05, 6.38), (0, -1.60, 6.42)]
    a.tube(P, [.036, .034, .032, .030, .028], "#8F9490", "metal", 9)
    a.tube([(0, -.10, 6.30), (0, -.50, 6.30), (0, -.95, 6.36)], .012, "#8F9490", "metal", 5)
    for z in (5.62, 5.80, 6.28):
        a.put(K.lathe([(.142, -.03), (.145, 0), (.142, .03)], 13).move(0, 0, z), "metal", "#7E8280", 0, smooth=True)
        bolt(a, .10, -.12, z, .014)
    sec = lambda y, w, h: [(w * cos(t), y, 6.43 + h * sin(t)) for t in np.arange(12) * TAU / 12]
    p = PG.loft([sec(-1.46, .04, .035), sec(-1.56, .09, .055), sec(-1.80, .135, .075), sec(-2.02, .12, .06), sec(-2.11, .05, .03)])
    a.put(p.box_uv(a.rng), "paint", "#C9CBC4", 0, smooth=True)
    g = np.arange(12) * TAU / 12
    ring = lambda s, z: [(.105 * s * cos(t), -1.81 + .235 * s * sin(t), z) for t in g]
    V = ring(1, 6.385) + ring(.86, 6.325) + ring(.45, 6.300) + [(0, -1.81, 6.296)]
    F = [(m * 12 + (i + 1) % 12, m * 12 + i, m * 12 + 12 + i, m * 12 + 12 + (i + 1) % 12) for m in range(2) for i in range(12)] + [(24 + (i + 1) % 12, 24 + i, 36) for i in range(12)]
    q = litpiece(K.Piece(V, F))
    a.put(q, "lit", "#FFF1CC", 0, smooth=True)
    with a.at((0, 0, 0), pi):                                                                    # 背面贴着的招贴、铁丝绑着的小牌
        n = 8
        gg = np.linspace(-pi / 2 - 1.0, -pi / 2 + 1.0, n)
        V = [(.160 * cos(t), .160 * sin(t), z) for z in (1.98 + .06, 2.52) for t in gg]
        p = K.Piece(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
        p.uv = cuv("post_hike", [(u, v) for i in range(n - 1) for u, v in ((i / (n - 1), 0), ((i + 1) / (n - 1), 0), ((i + 1) / (n - 1), 1), (i / (n - 1), 1))])
        a.put(p, "print", "#FFFFFF", 0, smooth=True, occ=.3)
    return [("lantern", (0, -1.81, 6.28), 0.0)], (-.18, .18, -.18, .18, 0, 11.0)


def TrafficLight(a):
    """横式红绿灯：灯箱三只深遮光檐、同心纹镜片，横臂有法兰和拉杆，柱脚螺栓、控制箱、按钮盒、路口名牌。"""
    r, g = a.rng, "#9DA39F"
    stained(a, K.lathe([(.23, -.02), (.23, .035), (.15, .040), (.150, .10), (.122, .13), (.114, 1.5), (.108, 3.0), (.098, 4.6), (.085, 6.3), (.070, 6.35), (.001, 6.37)], 14, r, .002), "metal", g, 0, 1.2, .72, smooth=True)
    for i in range(6):
        t = i * TAU / 6
        bolt(a, .19 * cos(t), .19 * sin(t), .035, .020, "z")
        q = K.Piece([(.115 * cos(t), .115 * sin(t), .04), (.205 * cos(t), .205 * sin(t), .04), (.12 * cos(t), .12 * sin(t), .20)], [(0, 1, 2), (2, 1, 0)])
        a.put(q.box_uv(), "metal", g, 0)
    P = [(.05, 0, 5.35), (.45, 0, 5.56), (.9, 0, 5.72), (1.5, 0, 5.84), (2.2, 0, 5.90), (4.55, 0, 5.92)]
    a.tube(P, [.080, .074, .068, .063, .058, .045], g, "metal", 11)
    a.put(R.ball(.047, n=9, m=5).move(4.55, 0, 5.92), "metal", g, 0, smooth=True)
    a.tube([(.05, 0, 6.15), (1.80, 0, 5.90)], .020, g, "metal", 6)
    for z in (5.28, 6.15):
        a.put(K.lathe([(.104, -.07), (.112, -.05), (.112, .05), (.104, .07)], 14).move(0, 0, z), "metal", "#8E9490", 0, smooth=True)
        for s in SIDES:
            bolt(a, s * .06, -.10, z, .014)
    z, x0 = 5.42, 3.05
    a.rbox(x0, x0 + 1.32, -.13, .10, z - .23, z + .23, .10, "#D9DAD2", "paint", 4, .020)
    a.rbox(x0 + .03, x0 + 1.29, -.148, -.12, z - .20, z + .20, .085, "#5B6463", "paint", 4, .010)
    for q in (x0 + .30, x0 + 1.02):
        a.bar((q, 0, z + .20), (q, 0, 5.90), .05, .05, g, "metal", up=(0, 1, 0))
        a.put(K.lathe([(.078, -.05), (.080, 0), (.078, .05)], 11).turn(0, pi / 2, 0).move(q, 0, 5.905), "metal", "#8E9490", 0, smooth=True)
    a.b(x0 + .62, x0 + .70, .10, .16, z - .10, z + .10, "#8E9490", "metal")
    for i in range(3):
        c = A3(x0 + .245 + i * .415, -.150, z)
        t = np.arange(18) * TAU / 18
        V = np.concatenate([[c + [0, -.030, 0]], np.stack([c[0] + .085 * np.cos(t), 0 * t + c[1] - .022, z + .085 * np.sin(t)], 1), np.stack([c[0] + .150 * np.cos(t), 0 * t + c[1], z + .150 * np.sin(t)], 1)])
        F = [(0, 1 + k, 1 + (k + 1) % 18) for k in range(18)] + [(1 + k, 19 + k, 19 + (k + 1) % 18, 1 + (k + 1) % 18) for k in range(18)]
        uv = cuv("lens", [((i + .5 + (V[k][0] - c[0]) / .30 * .92) / 3, .5 + (V[k][2] - z) / .30 * .92) for f in F for k in f])
        a.put(K.Piece(V, F, None, uv), ("SigG", "SigY", "SigR")[i], "#FFFFFF", 0, smooth=True)
        g_ = np.linspace(-.55, pi + .55, 15)                                                  # 遮光檐：里外两层，往下斜切
        dep = .10 + .15 * np.clip(np.sin(np.clip(g_, 0, pi)), 0, 1) ** .6
        rim = lambda rr, y: np.stack([c[0] + rr * np.cos(g_), y, z + rr * np.sin(g_)], 1)
        V = np.concatenate([rim(.166, 0 * g_ - .146), rim(.174, -.146 - dep), rim(.160, -.146 - dep), rim(.154, 0 * g_ - .146)])
        F = [(m * 15 + k + 1, m * 15 + k, m * 15 + 15 + k, m * 15 + 16 + k) for m in range(3) for k in range(14)]
        q = V[list(F[7])]
        F = F if np.cross(q[1] - q[0], q[2] - q[0])[2] > 0 else [f[::-1] for f in F]
        a.put(K.Piece(V, F, [0] * 14 + [.7] * 14 + [0] * 14).box_uv(), "paint", "#4B5453", 0, smooth=True, k=np.repeat([1, 1.05, .8, .5], 15), occ=.5)
        a.put(K.lathe([(.168, 0), (.172, .012), (.156, .016)], 18).turn(pi / 2, 0, 0).move(c[0], -.146, z), "paint", "#3E4645", 0, smooth=True)
    a.b(1.15, 2.25, -.10, -.06, 5.02, 5.60, "#E6E3D8", "paint")                                    # 路口名牌
    T.picture(a, "plate", 1.18, 2.22, 5.05, 5.57, -.104, "sign")
    for u in (1.35, 2.05):
        a.bar((u, -.05, 5.62), (u, -.02, 5.80), .030, .012, "#8E9490", "metal", up=(0, 1, 0))
    a.B(-.17, .17, .10, .36, 1.2, 1.95, "#C3C5BD", "paint", .025)                                  # 控制箱
    a.b(-.14, .14, .355, .368, 1.25, 1.90, "#AEB1A8", "paint", "f", 0), a.b(.08, .11, .366, .380, 1.52, 1.62, IRON, "metal", "f", 0)
    a.B(-.19, .19, .08, .38, 1.95, 1.985, "#AEB1A8", "paint", .010)
    a.tube([(.10, .20, 1.2), (.105, .15, .6), (.10, .12, .10)], .020, "#8E9490", "metal", 6)
    a.B(-.09, .09, -.195, -.10, 1.0, 1.24, "#E1B045", "paint", .014)                               # 行人按钮盒
    a.put(K.lathe([(.040, 0), (.040, .010), (.030, .022), (.001, .026)], 11).turn(pi / 2, 0, 0).move(0, -.195, 1.09), "paint", "#C9483A", 0, smooth=True)
    a.b(-.065, .065, -.198, -.194, 1.15, 1.21, "#F6F1E2", "paint", "k", 0)
    a.front("notes", -.075, .075, 1.45, 1.63, -.1195, mat="print", occ=.3)                         # 贴纸
    for i in range(4):
        tuft(a, .27 * cos(i * 1.7), .27 * sin(i * 1.7), 0, 5, .13)
    return [], (-.17, .17, -.17, .17, 0, 6.3)


def SignGreen(a):
    """绿色指路牌：牌面有折边和背后的加强筋，抱箍螺栓，柱脚水泥墩。"""
    r = a.rng
    stained(a, K.lathe([(.26, -.1), (.25, .07), (.20, .11), (.092, .13), (.086, 1.6), (.083, 3.4), (.080, 5.03), (.060, 5.065), (.001, 5.08)], 13, r, .003), "metal", "#A9ADA8", 0, 1.0, .72, smooth=True)
    x0, x1, z0, z1 = -.55, 2.05, 3.05, 4.92
    a.B(x0, x1, -.165, -.115, z0, z1, "#D9DAD2", "metal", .014)
    T.picture(a, "green", x0 + .02, x1 - .02, z0 + .02, z1 - .02, -.169, "sign", m=.035)
    for u, v, p, q in ((x0 - .012, x1 + .012, z0 - .012, z0 + .018), (x0 - .012, x1 + .012, z1 - .018, z1 + .012), (x0 - .012, x0 + .018, z0, z1), (x1 - .018, x1 + .012, z0, z1)):
        a.b(u, v, -.180, -.108, p, q, "#C6CAC4", "metal", "", 0, .7)
    for z in (z0 + .40, z1 - .40):
        T.beam(a, (x0 + .1, -.085, z), (x1 - .1, -.085, z), .05, .08, "metal", "#8F9490", segs=3, bevel=.008)
        a.put(K.lathe([(.094, -.045), (.098, -.03), (.098, .03), (.094, .045)], 13).move(0, 0, z), "metal", "#7E8280", 0, smooth=True)
        for s in SIDES:
            bolt(a, s * .115, .02, z, .014, "y", 1), a.b(s * .115 - .018, s * .115 + .018, -.06, .02, z - .035, z + .035, "#7E8280", "metal", "", 0)
    for u in np.linspace(x0 + .30, x1 - .30, 5):
        a.b(u - .02, u + .02, -.115, -.092, z0 + .06, z1 - .06, "#A9ADA8", "metal", "f", 0)
    for u in (x0 + .10, x1 - .10):
        for z in (z0 + .10, z1 - .10):
            bolt(a, u, -.169, z, .016)
    for i, (u, w, h) in enumerate(((.2, .05, .5), (1.3, .035, .34), (1.85, .06, .6))):               # 从牌顶淌下来的水痕（背面）
        a.put(K.Piece([(u - w, -.1135, z1 - .02), (u + w, -.1135, z1 - .02), (u + w * .3, -.1135, z1 - h), (u - w * .3, -.1135, z1 - h)], [(0, 1, 2, 3)]).box_uv(), "metal", "#8A8E86", 0, occ=.2)
    a.b(-.06, .06, -.100, -.088, 1.55, 1.75, "#E1B045", "paint", "k", 0)
    a.put(R.ball(.03, n=7, m=4).move(0, -.093, 1.68), "paint", "#C9483A", 0, smooth=True)
    for i in range(5):
        tuft(a, .28 * cos(i * 1.3), .28 * sin(i * 1.3), 0, 6, .17)
    bird(a, 1.55, -.14, z1 + .010, -.5)
    return [], (-.12, .12, -.12, .12, 0, 5.0)


def SignShop(a):
    """高立式广告牌：两根钢柱之间有斜拉和爬梯，灯箱一层层，边上一圈小灯泡；两面都有画，夜里亮。"""
    r = a.rng
    a.B(-1.25, 1.25, -.40, .40, -.3, .38, "#B5B1A6", "stone", .05)
    a.B(-1.29, 1.29, -.44, .44, -.3, .10, "#A8A294", "stone", .04)
    for x in (-.78, .78):
        stained(a, K.lathe([(.13, .3), (.122, 2.0), (.118, 5.0), (.112, 9.06), (.001, 9.12)], 13, r, .002).move(x, 0, 0), "metal", "#C6C8C0", .3, 1.6, .74, smooth=True)
        a.put(K.lathe([(.23, .38), (.23, .42), (.135, .44), (.125, .56)], 12).move(x, 0, 0), "metal", "#9DA39F", 0, smooth=True)
        for i in range(6):
            bolt(a, x + .185 * cos(i * TAU / 6), .185 * sin(i * TAU / 6), .42, .020, "z")
    for z0, z1 in ((1.5, 2.55), (2.75, 3.80)):                                                  # 斜拉
        for s in SIDES:
            a.bar((s * -.78, 0, z0), (s * .78, 0, z1), .030, .030, "#AEB2AC", "metal")
        a.bar((-.78, 0, z1 + .08), (.78, 0, z1 + .08), .06, .06, "#C6C8C0", "metal")
    for z in np.arange(1.0, 4.0, .33):                                                          # 爬梯
        a.bar((.90, .14, z), (1.16, .14, z), .020, .020, "#AEB2AC", "metal")
    for x in (.90, 1.16):
        a.bar((x, .14, .7), (x, .14, 4.1), .026, .026, "#AEB2AC", "metal", up=(0, 1, 0))
        for z in (.8, 2.4, 3.9):
            a.bar((x, .14, z), (.80, .06, z), .018, .018, "#AEB2AC", "metal", caps=False)
    for n, (pic, z0, z1, col) in enumerate((("logo", 6.72, 9.05, "#D9A94A"), ("market", 5.72, 6.52, "#C9604A"), ("tea", 4.10, 5.52, "#38648A"))):
        a.B(-1.22, 1.22, -.20, .20, z0, z1, col, "paint", .035)
        for s in SIDES:
            T.picture(a, pic, -1.17, 1.17, z0 + .05, z1 - .05, s * .212, "sign", s > 0, m=.03)
            for u, v, p, q in ((-1.23, 1.23, z0 - .01, z0 + .045), (-1.23, 1.23, z1 - .045, z1 + .01), (-1.23, -1.175, z0, z1), (1.175, 1.23, z0, z1)):
                a.b(u, v, *sorted((s * .195, s * .235)), p, q, hexk(col, .92), "paint", "", 0, .7)
        for s in SIDES:                                                                         # 侧面的散热百叶
            with a.at((s * 1.22, 0, 0), s * pi / 2):
                for q in range(int((z1 - z0) / .16) - 1):
                    a.b(-.13, .13, -.012, 0, z0 + .12 + q * .16, z0 + .155 + q * .16, hexk(col, .72), "paint", "k", 0, .4)
    for s in SIDES:                                                                             # 顶上那块的一圈灯泡
        for i in range(11):
            a.put(litball(.034, .034, 6, 3).move(-1.15 + i * .23, s * .240, 9.022), "lit", "#FFEFC8", 0, smooth=True)
        for i in range(9):
            for x in SIDES:
                a.put(litball(.034, .034, 6, 3).move(x * 1.202, s * .240, 6.92 + i * .235), "lit", "#FFEFC8", 0, smooth=True)
    a.tube([(.95, 0, .4), (.97, .02, 1.0)], .024, "#8F9490", "metal", 6), a.tube([(.97, .02, 1.4), (.95, .02, 2.8), (.90, .02, 4.1)], .020, "#8F9490", "metal", 6)
    a.B(.84, 1.10, -.12, .06, 1.0, 1.42, "#C3C5BD", "paint", .018), a.b(.88, 1.06, -.126, -.118, 1.06, 1.36, "#AEB1A8", "paint", "k", 0)
    paperon(a, "post_hike", -.90, -.66, 1.15, 1.50, -.128)
    for i in range(5):
        tuft(a, -1.32 + i * .62, -.46 if i % 2 else .47, 0, 5, .17)
    bird(a, -.5, 0, 9.06, .4), bird(a, .36, 0, 9.06, -.3)
    return [], (-1.25, 1.25, -.40, .40, 0, 9.0)


def Vending(a):
    """自动贩卖机：玻璃窗后面三排真的饮料罐，每排下面一条价签和按钮；投币口、出钞口、取物口、机身的画，旁边一只双孔回收桶。"""
    r, w, d, h, RED = a.rng, .54, .37, 1.86, "#D8604A"
    a.B(-w - .05, w + .05, -d - .03, d + .02, -.1, .09, "#B5B1A6", "stone", .022)
    y = -d
    for q in ((-w, w, y + .20, d, .09, h), ):                                                 # 后半截机身
        a.B(*q, RED, "paint", .030)
    x0, x1, z0, z1 = -w + .055, w - .055, .92, h - .10
    for u, v, p, q in ((-w, x0, .09, h), (x1, w, .09, h), (x0, x1, z1, h), (x0, x1, .09, z0)):        # 前脸：窗洞四周
        a.b(u, v, y, y + .21, p, q, RED, "paint", "k", 0, .5)
    a.put(litpiece(T.quad((x0, y + .19, z0), (x1, y + .19, z0), (x1, y + .19, z1), (x0, y + .19, z1))), "lit", "#F6F3E6", 0, occ=.3)
    for P in ([(x0, y, z0), (x0, y + .19, z0), (x0, y + .19, z1), (x0, y, z1)], [(x1, y + .19, z0), (x1, y, z0), (x1, y, z1), (x1, y + .19, z1)], [(x0, y + .19, z1), (x1, y + .19, z1), (x1, y, z1), (x0, y, z1)]):
        a.put(litpiece(K.Piece(P, [(0, 1, 2, 3)])), "lit", "#DAD8CC", 0, occ=.4)
    rows = (1.555, 1.265, .985)
    for k, z in enumerate(rows):
        a.b(x0, x1, y + .045, y + .19, z - .012, z, "#C9CCC8", "goods", "k", 0, .4)
        m = 9
        for i in range(m):
            can(a, lerp(x0 + .055, x1 - .055, i / (m - 1)), y + .105, z + .002, (i * 3 + k * 5 + i // 3) % 8, .036, (.150, .135, .175)[k], 8)
        a.front("btns", x0, x1, z - .062, z - .010, y + .040, (0, 0, 1, 1), mat="lit", occ=.2)
        for i in range(m - 1):                                                                 # 凸出来的按钮
            u = lerp(x0 + .115, x1 - .02, i / (m - 2))
            a.put(litpiece(T.box(u - .012, u + .012, y + .030, y + .041, z - .050, z - .024, "k")), "lit", "#8CD07A" if (i + k) % 5 else "#E3694A", 0)
    a.put(litpiece(T.box(x0 + .02, x1 - .02, y + .02, y + .05, z1 - .035, z1 - .008, "k")), "lit", "#FFF6DC", 0)        # 灯管
    glints(a, x0 + .04, x1 - .04, z0 + .05, z1 - .05, y + .012, 2, "#DCEBE8", 3)
    R.frame(a, x0 - .012, x1 + .012, z0 - .012, z1 + .012, y - .004, .026, .02, "#D6D8D4", "metal")
    a.front("vend_low", -w + .07, .16, .30, .86, y - .004, (.0, .10, 1, .98), mat="lit", occ=.2)      # 机身下半的画
    a.b(.20, w - .05, y - .010, y, .47, .88, "#C4C7C1", "metal", "k", 0, .5)                          # 操作面板
    a.b(.24, .34, y - .014, y - .008, .80, .806, "#2E3234", "paint", "k", 0), a.b(.23, .36, y - .018, y - .008, .76, .84, "#E9ECE8", "paint", "k", 0), a.b(.25, .34, y - .0205, y - .016, .795, .803, "#2E3234", "paint", "k", 0)
    a.put(K.lathe([(.022, 0), (.022, .008), (.012, .010)], 9).turn(pi / 2, 0, 0).move(.43, y - .010, .81), "metal", "#D6D8D4", 0, smooth=True), a.b(.427, .433, y - .022, y - .018, .796, .824, "#2E3234", "paint", "k", 0)
    a.b(.24, .44, y - .016, y - .008, .66, .73, "#3A4448", "paint", "k", 0), a.put(litpiece(T.box(.26, .33, y - .018, y - .014, .675, .715, "k")), "lit", "#9FD88C", 0)
    a.b(.29, .37, y - .020, y - .008, .52, .60, "#2E3234", "paint", "k", 0), a.b(.41, .45, y - .024, y - .008, .53, .59, "#E9C04E", "paint", "k", 0)
    a.b(-w + .07, w - .07, y - .006, y, .115, .275, "#4B4F52", "paint", "k", 0)                        # 取物口：斜翻板
    a.put(T.quad((-w + .10, y - .010, .13), (w - .10, y - .010, .13), (w - .10, y - .045, .255), (-w + .10, y - .045, .255)).box_uv(), "paint", "#6B7276", 0), a.b(-w + .09, w - .09, y - .055, y, .255, .275, "#8E9490", "metal", "k", 0, .6)
    a.B(-w - .012, w + .012, y - .055, d + .005, h - .015, h + .030, hexk(RED, .90), "paint", .016)     # 顶檐
    a.front("vend_low", -w + .02, w - .02, h - .092, h - .022, y - .003, (0, .30, 1, .42), mat="lit", occ=.2)
    for s in SIDES:
        with a.at((s * w, 0, 0), s * pi / 2):
            relief(a, [(-.32, .55), (.32, .55), (.08, 1.02), (.02, .97), (-.04, .985), (-.10, 1.05)][::1], .006, "#F1EADA", "paint", 0, .004)
            for q in range(5):
                a.b(-.14, .14, -.008, 0, .20 + q * .045, .222 + q * .045, hexk(RED, .66), "paint", "k", 0)
            streak(a, .20 * s, 1.72, .05, .5, RED, .80, "paint")
    with a.at((0, d, 0), pi):
        for q in range(9):
            a.b(-.36, .36, -.012, 0, .30 + q * .06, .33 + q * .06, "#5B6163", "metal", "k", 0)
        a.tube([(.42, -.02, .30), (.47, -.05, .10), (.50, -.03, -.02)], .012, "#3A3C3A", "paint", 5)
    x = w + .32
    prof = [(.165, 0), (.190, .02), (.200, .05), (.198, .70), (.212, .72), (.212, .76), (.190, .84), (.10, .895), (.001, .90)]
    stained(a, K.lathe(prof, 16, r, .002).move(x, .05, 0), "paint", "#6E94A6", 0, .5, .8, smooth=True)
    for q in (-.075, .075):
        a.put(K.lathe([(.058, 0), (.060, .014), (.046, .018)], 12).turn(pi / 2, 0, 0).move(x + q, -.140, .64), "paint", "#E9ECE8", 0, smooth=True), a.put(T.disc((x + q, -.150, .64), .046, 12), "paint", "#23282A", 0)
    a.b(x - .085, x + .085, -.156, -.145, .28, .46, "#F1EADA", "paint", "k", 0), a.front("cans", x - .05, x + .05, .30, .44, -.158, (0, 0, .25, 1), mat="print", occ=.2)
    a.turn([(.030, 0), (.032, .10), (.001, .102)], w + .10, -.30, 0, "#C9483A", "metal", 9, rot=(0, pi / 2, .5))             # 没扔准的空罐
    return [], (-w, w, -d, d, 0, h)


def GuardRail(a):
    """白护栏一段 4 m，首尾能接：波形板有回弯，螺栓、反光片、漆皮磕掉的锈。"""
    r = a.rng
    prof = [(-.026, .395), (-.034, .400), (-.060, .428), (-.092, .452), (-.098, .478), (-.092, .505), (-.060, .528), (-.044, .545), (-.060, .562), (-.092, .585), (-.098, .612), (-.092, .638), (-.060, .662), (-.034, .690), (-.026, .695)]
    n, m = 8, len(prof)
    X_ = np.linspace(-2, 2, n + 1)
    V = np.array([(x, y + .004 * sin(x * 2.1) * (abs(x) < 1.99), z + .006 * sin(x * 1.3 + 1) * (abs(x) < 1.99)) for x in X_ for y, z in prof])
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)]
    k = (1 + r.normal(0, .025, len(V))) * np.tile([.86 + .14 * (z > .5) for _, z in prof], n + 1)
    p = K.Piece(np.concatenate([V, V + [0, .010, 0]]), F + [tuple(len(V) + q for q in f[::-1]) for f in F], np.tile([.8, .2, .3, .7, .7, .3, .1, .1, .3, .7, .7, .3, .2, .8], 2 * n))
    a.put(p.box_uv(r), "paint", "#EDEAE0", 0, k=np.r_[k, k * .8], occ=.4, smooth=True)
    for _ in range(13):                                                                          # 掉漆的锈斑，往下淌
        x, (y, z) = r.uniform(-1.9, 1.9), prof[int(r.choice([4, 10]))]
        w, h = r.uniform(.02, .06), r.uniform(.03, .07)
        a.put(K.Piece([(x - w, y - .003, z - h * .3), (x + w * .3, y - .003, z - h * .4), (x + w, y - .003, z + h * .1), (x + w * .1, y - .003, z + h * .35)], [(0, 1, 2, 3)]).box_uv(), "metal", RUST, .1, occ=.2)
        a.put(K.Piece([(x - .008, y + .002, z - h * .3), (x + .012, y + .002, z - h * .3), (x + .004, y + .030, z - h - .06), (x, y + .030, z - h - .06)], [(3, 2, 1, 0)]).box_uv(), "metal", "#B98A66", .05, occ=.2)
    for x in (-1.0, 1.0):
        stained(a, K.lathe([(.057, -.2), (.057, .02), (.056, .72), (.060, .725), (.058, .755), (.030, .78), (.001, .785)], 12).move(x, .045, 0), "paint", "#E4E1D7", 0, .35, .62, smooth=True)
        a.B(x - .055, x + .055, -.055, .03, .46, .63, "#C9C8BF", "metal", .010)
        for z in (.49, .60):
            bolt(a, x, -.058, z, .014)
        a.put(litpiece(K.lathe([(.036, 0), (.034, .012), (.001, .016)], 12).turn(pi / 2, 0, 0).move(x + .16, -.096, .612)), "lit", "#F2A24A", 0)
        a.put(K.lathe([(.040, -.004), (.042, .010)], 12).turn(pi / 2, 0, 0).move(x + .16, -.094, .612), "metal", "#8E9490", 0)
        a.put(K.lathe([(.12, -.02), (.11, .03), (.057, .05)], 11, r, .06).move(x, .045, 0), "stone", "#B5B1A6", 0, smooth=True)
        tuft(a, x + .12, .10, 0, 7, .22), tuft(a, x - .14, .08, 0, 6, .16)
    for x in (-1.6, -.2, .35, 1.7):
        tuft(a, x, .06, 0, 6, .20)
    return [], (-2, 2, -.10, .10, 0, .75)


def Barrier(a):
    """橡胶警示柱：黑黄相间，反光带，磨花的底座。"""
    r = a.rng
    a.put(K.lathe([(.130, -.05), (.132, .015), (.122, .032), (.085, .046), (.064, .062), (.058, .075)], 16, r, .006), "paint", "#4A4A4A", 0, smooth=True)
    for i in range(3):
        bolt(a, .105 * cos(i * 2.1 + .4), .105 * sin(i * 2.1 + .4), .036, .014, "z")
    for i in range(6):
        z0, z1 = .06 + i * .122, .06 + (i + 1) * .122
        p = K.lathe([(.0585, z0), (.0590, z0 + .006), (.0590, z1 - .006), (.0585, z1)], 16, r, .004)
        a.put(p, "paint", ("#E5B646", "#4A4A4A")[i % 2], 0, smooth=True, k=1 + r.normal(0, .05, len(p.V)))
    a.put(K.lathe([(.058, .79), (.060, .800), (.054, .822), (.030, .833), (.001, .836)], 16), "paint", "#4A4A4A", 0, smooth=True)
    for z in (.365, .610):
        a.put(litpiece(K.lathe([(.0608, z - .032), (.0622, z - .026), (.0622, z + .026), (.0608, z + .032)], 16)), "lit", "#F2EDD8", 0, smooth=True)
    for i in range(4):
        tuft(a, .15 * cos(i * 1.6), .15 * sin(i * 1.6), 0, 4, .10)
    return [], (-.07, .07, -.07, .07, 0, .84)


def Mirror(a):
    """橙色道路反光镜：弯头立柱，两面圆镜各朝一边，雨檐、抱箍、警示牌。"""
    r, o = a.rng, "#E0823C"
    stained(a, K.lathe([(.18, -.1), (.175, .05), (.13, .08), (.054, .09), (.050, 1.5), (.047, 2.93), (.035, 2.96), (.001, 2.97)], 13, r, .003), "paint", o, 0, .8, .70, smooth=True)
    a.put(K.lathe([(.21, -.1), (.20, .03), (.12, .05)], 11, r, .03), "stone", "#B5B1A6", 0, smooth=True)
    for s in SIDES:
        Rm = rot(0, 0, s * .55) @ rot(.14, 0, 0)
        c = A3(s * .40, -.16, 2.62)
        a.tube([(0, 0, 2.62 + .08 * s), (s * .13, -.01, 2.62 + .07 * s), (s * .24, -.04, 2.62 + .04 * s), tuple(c + [0, .10, 0])], .021, o, "paint", 7)
        a.put(K.lathe([(.056, -.04), (.058, 0), (.056, .04)], 12).move(0, 0, 2.62 + .08 * s), "metal", "#8E9490", 0, smooth=True), bolt(a, 0, -.058, 2.62 + .08 * s, .012)
        with a.at(c, R=Rm):
            n, rad = 24, .40
            t = np.arange(n) * TAU / n
            V, uvp = [(0, -.085, 0)], []
            for q, y in ((.36, -.076), (.70, -.045), (1.0, .0)):
                V += [(rad * q * cos(k), y, rad * q * sin(k)) for k in t]
            F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + m * n + i, 1 + (m + 1) * n + i, 1 + (m + 1) * n + (i + 1) % n, 1 + m * n + (i + 1) % n) for m in range(2) for i in range(n)]
            b = T.SIGN["mirror"]
            cx, cy, hh = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, .41
            uv = np.array([(cx + V[i][0] / rad * hh, cy + V[i][2] / rad * hh) for f in F for i in f])
            a.put(K.Piece(np.array(V), F, None, uv), "sign", "#FFFFFF", 0, smooth=True, occ=.2)
            a.put(K.tube([(rad * 1.03 * cos(k), 0, rad * 1.03 * sin(k)) for k in np.linspace(0, TAU, n + 1)], .026, 6, caps=False, up=(0, 1, 0)), "paint", o, 0, smooth=True)
            a.put(K.Piece([(rad * 1.02 * cos(k), .02, rad * 1.02 * sin(k)) for k in t] + [(rad * .4 * cos(k), .08, rad * .4 * sin(k)) for k in t] + [(0, .092, 0)], [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + [(n + i, 2 * n, n + (i + 1) % n) for i in range(n)]).box_uv(), "paint", o, 0, smooth=True)
            k = np.linspace(.30, pi - .30, 13)                                                 # 雨檐
            V = np.concatenate([np.stack([rad * 1.06 * np.cos(k), 0 * k + .02, rad * 1.06 * np.sin(k)], 1), np.stack([rad * 1.12 * np.cos(k), -.20 * np.sin(k) ** .5, rad * 1.12 * np.sin(k)], 1), np.stack([rad * 1.09 * np.cos(k), -.20 * np.sin(k) ** .5 + .004, rad * 1.09 * np.sin(k)], 1)])
            F = [(i, i + 1, 14 + i, 13 + i) for i in range(12)] + [(13 + i, 14 + i, 27 + i, 26 + i) for i in range(12)] + [(26 + i, 27 + i, i + 1, i) for i in range(12)]
            q = V[list(F[6])]
            F = F if np.cross(q[1] - q[0], q[2] - q[0])[2] > 0 else [f[::-1] for f in F]
            a.put(K.Piece(V, F, [.1] * 12 + [.8] * 12 + [0] * 12).box_uv(), "paint", o, 0, occ=.5, k=np.repeat([1, 1.05, .7], 13))
    a.B(-.17, .17, -.078, -.052, 1.75, 2.05, "#E9B84A", "paint", .010)
    for i in range(3):
        a.b(-.12, .12, -.083, -.077, 1.81 + i * .075, 1.84 + i * .075, "#4A4A4A", "paint", "k", 0)
    for s in SIDES:
        bolt(a, s * .15, -.080, 2.03, .009), bolt(a, s * .15, -.080, 1.77, .009)
    for z in (1.80, 2.0):
        a.put(K.lathe([(.053, -.012), (.055, 0), (.053, .012)], 12).move(0, 0, z), "metal", "#8E9490", 0, smooth=True)
    for i in range(5):
        tuft(a, .23 * cos(i * 1.3), .23 * sin(i * 1.3), 0, 6, .18)
    bird(a, -.40, -.24, 3.045, .3)
    return [], (-.06, .06, -.06, .06, 0, 2.95)


def Planter(a):
    """门前一组盆栽：木架上两盆、地上三盆、泡沫箱里的葱、洒水壶，还有一只猫。"""
    r = a.rng
    for q in range(2):
        T.beam(a, (-.85, .095 + q * .145, .28), (.15, .095 + q * .145, .28), .135, .036, "wood", hexk("#A07E5A", r.normal(1, .06)), segs=2, bevel=.006)
    for x in (-.75, .05):
        for y in (.07, .27):
            a.b(x - .025, x + .025, y - .025, y + .025, 0, .265, "#7C604A", "wood", "tb", .03, .5)
        a.b(x - .015, x + .015, .07, .27, .10, .14, "#7C604A", "wood", "", .03)
    pot(a, -.62, .17, .30, .14, .22, "#B96F4E", .36, 40, flower="#D9667A", sway=.03, size=.10), pot(a, -.12, .17, .30, .12, .20, "#8FA3A5", .30, 34, flower="#F1EAD6", sway=.03, size=.10)
    pot(a, .52, .12, 0, .21, .34, "#7F9A94", .92, 74, leaf=("#6B9E52", "#7BAE5A", "#5C8E4A"), sway=.05, shape="stem", size=.13)
    pot(a, -.45, -.24, 0, .13, .20, "#C98F62", .26, 34, flower="#E9B64A", sway=.03, size=.09), pot(a, .14, -.22, 0, .16, .22, "#6F7F86", .34, 38, flower="#8F86B8", sway=.03, size=.10)
    a.b(-1.05, -.62, -.38, -.10, 0, .20, "#E9E6DC", "paint", "tb", 0, .6)                            # 泡沫箱
    for u, v, p, q in ((-1.05, -.62, -.38, -.355), (-1.05, -.62, -.125, -.10), (-1.05, -1.025, -.355, -.125), (-.645, -.62, -.355, -.125)):
        a.b(u, v, p, q, .195, .215, "#F1EEE6", "paint", "b", 0, .6)
    a.b(-1.03, -.64, -.36, -.12, .15, .175, "#7A5E48", "stone", "bfklr")
    a.b(-.93, -.74, -.384, -.379, .06, .13, "#5C8F86", "paint", "k", 0)
    for i in range(30):                                                                          # 葱
        x, y, h, l = r.uniform(-1.0, -.67), r.uniform(-.34, -.14), r.uniform(.22, .36), r.normal(0, .05, 2)
        p = K.tube([(x, y, .17), (x + l[0] * .4, y + l[1] * .4, .17 + h * .55), (x + l[0], y + l[1], .17 + h)], [.008, .007, .001], 3, caps=False)
        a.put(p, "plant", ("#6E9D4C", "#82AE58", "#5C8B46")[i % 3], .05, k=np.repeat([1.35, 1.0, 1.15], 3), sway=np.repeat([0, .012, .03], 3), smooth=True)
    a.put(K.lathe([(.088, 0), (.096, .02), (.092, .16), (.078, .178), (.066, .176), (.06, .12)], 13).move(.86, -.20, 0), "metal", "#6E94A6", 0, smooth=True)
    a.tube([(.93, -.20, .05), (1.02, -.21, .12), (1.11, -.22, .215)], [.016, .013, .011], "#6E94A6", "metal", 6), a.put(K.lathe([(.012, 0), (.030, .030), (.001, .036)], 9).turn(0, .75, 0).move(1.11, -.22, .215), "metal", "#6E94A6", 0, smooth=True)
    a.tube([(.79, -.20, .16), (.755, -.20, .23), (.79, -.20, .285), (.86, -.20, .295), (.925, -.20, .24), (.925, -.20, .17)], .009, "#6E94A6", "metal", 5)
    cat(a, .74, -.36, 0, .35, "sit", "#D9A05E", "#A86A34", "#F6F0E2")
    return [], (-1.05, .72, -.38, .34, 0, .55)


def Fence(a):
    """围墙一段 3 m：砌块三层加压顶，上面木板条，板子有高有低；墙根青苔，墙头探出来一枝花。首尾能接。"""
    r = a.rng
    a.b(-1.5, 1.5, -.045, .045, -.2, .62, "#8E8B82", "stone", "b", 0, 0)
    for j in range(3):
        o = 0.0 if j % 2 == 0 else -.2
        edges = [-1.5] + [e for e in np.arange(-1.5 + o + .4, 1.5, .4) if -1.49 < e < 1.49] + [1.5]
        for p, q in zip(edges[:-1], edges[1:]):
            a.B(p + .005, q - .005, -.065 + r.normal(0, .003), .065, j * .20 + .005 - (.1 if j == 0 else 0), (j + 1) * .20 - .005, hexk(("#BDB9AE", "#B4B1A7", "#C5C0B4", "#B9B2A3")[int(r.integers(4))], .86 if j == 0 else 1), "stone", .012, occ=.6)
            if j == 1 and r.random() < .3:                                                       # 透空花砖
                c = (p + q) / 2
                for s in SIDES:
                    a.b(c - .11, c + .11, *sorted((s * .064, s * .070)), .235, .365, "#5E5B54", "stone", "k" if s < 0 else "f", 0)
                    a.put(K.Piece([(c + .10 * cos(t), s * .074, .30 + .055 * sin(t)) for t in np.arange(8) * TAU / 8][::-s], [tuple(range(8))]).box_uv(), "stone", "#BDB9AE", 0)
    for i in range(3):
        a.B(-1.5 + i, -.5 + i, -.10, .10, .60, .685, hexk("#CDC8BC", r.normal(1, .04)), "stone", .022)
    for x in (-1.42, 0.0, 1.42):
        T.beam(a, (x, .025, .66), (x, .025, 1.62), .09, .09, "wood", "#7C604A", up=(0, 1, 0), segs=2)
    for z in (.86, 1.44):
        T.beam(a, (-1.5, .02, z), (1.5, .02, z), .045, .08, "wood", "#7C604A", segs=4)
    n = 22
    for i in range(n):
        x = -1.5 + (i + .5) * 3.0 / n
        c = hexk(("#9A7A5A", "#8E7052", "#A68664")[i % 3], r.normal(1, .08))
        c = mixc(c, "#A9A59A", .45) if r.random() < .15 else c
        T.beam(a, (x, -.035, .74 + r.uniform(-.015, .015)), (x + r.normal(0, .006), -.035, 1.60 + r.normal(0, .018)), .112, .022, "wood", c, up=(0, -1, 0), j=.03, segs=1, bevel=.006)
        for z in (.86, 1.44):
            a.b(x - .006, x + .006, -.050, -.045, z - .006, z + .006, "#5E4A3C", "metal", "k", 0)
    for i in range(3):
        p, q = -1.5 + i, -.5 + i
        a.put(T.slab([(p, -.13, 1.665 + r.normal(0, .003)), (q, -.13, 1.665), (q, .11, 1.715), (p, .11, 1.715)], .035), "wood", hexk("#7C604A", r.normal(1, .06)), 0)
    climb(a, [(-1.05, -.075, .05), (-.95, -.085, .5), (-1.08, -.08, 1.0), (-.8, -.10, 1.5), (-.45, -.13, 1.72)], 90, flower=("#F6F2E8", "#F2A0B4"), size=.10, off=.03)
    for i in range(7):
        tuft(a, -1.3 + i * .42, -.10 if i % 3 else .10, 0, 6, .15)
    for i in range(6):                                                                           # 墙脚的青苔
        x = r.uniform(-1.3, 1.3)
        a.put(R.ball(r.uniform(.06, .13), .020, .035, 7, 3, 0).move(x, -.068, .0), "plant", ("#7C9450", "#8BA35C")[i % 2], .05, smooth=True)
    return [], (-1.5, 1.5, -.10, .10, 0, 1.68)


# —— 新增
def BusStop(a):
    """公交站：木板小候车棚（瓦楞铁顶、长椅、时刻表、旧海报、一盏灯），前面立着圆站牌。"""
    r = a.rng
    a.B(-1.45, 1.45, -.72, .74, -.12, .06, "#B9B2A3", "stone", .025)
    for x in (-1.25, 1.25):
        for y, h in ((-.55, 2.42), (.58, 2.18)):
            T.beam(a, (x, y, .05), (x, y, h), .095, .095, "wood", "#7C604A", up=(0, 1, 0), segs=3, bevel=.010)
            a.B(x - .075, x + .075, y - .075, y + .075, .05, .12, "#8E8B84", "stone", .012)
    for y, z in ((-.55, 2.42), (.58, 2.18)):
        T.beam(a, (-1.42, y, z), (1.42, y, z), .085, .10, "wood", "#6E523C", segs=3)
    for x in (-1.25, -.42, .42, 1.25):
        T.beam(a, (x, -.95, 2.545), (x, .86, 2.21), .06, .07, "wood", "#7C604A", segs=2)
    m = 24                                                                                       # 波形铁皮顶
    xs = np.linspace(-1.55, 1.55, m * 2 + 1)
    zz = .012 * np.where(np.arange(m * 2 + 1) % 2, 1, -1)
    top = lambda y: 2.605 - (y + 1.0) * .185
    ys = (-1.02, -.05, .95)
    V = np.concatenate([np.stack([xs, np.full(len(xs), y), top(y) + zz], 1) for y in ys])
    n = len(xs)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(2) for i in range(n - 1)]
    k = 1 + .08 * noise(V[:, 0], V[:, 1], 1.6, 9) + r.normal(0, .02, len(V))
    a.put(turnuv(K.Piece(np.concatenate([V, V - [0, 0, .008]]), F + [tuple(len(V) + q for q in f[::-1]) for f in F]).box_uv(r)), "metal", "#8FA39C", 0, k=np.r_[k, k * .75], occ=.4)
    for i in range(12):
        v = [(-1.44 + i * .26, y) for y in ys][i % 3]
        a.put(K.Piece([(v[0] - .03, -1.0, top(-1.0) + .016), (v[0] + .03, -1.0, top(-1.0) + .016), (v[0] + .012, -1.0 + .5, top(-.5) + .016), (v[0] - .012, -1.0 + .5, top(-.5) + .016)], [(0, 1, 2, 3)]).box_uv(), "metal", mixc("#8FA39C", RUST, .6), 0, occ=.2) if i % 2 else None
    with a.at((0, .58, 0)):                                                                       # 后墙、侧墙的板
        planks_v(a, 1.22, .22, 2.14, "#A98A66", [(-.58, 1.10, 1.16, .74)], .20, -1.22, "wood", True, .08, 0, .25)
        with a.at((0, .045, 0), pi):
            planks_v(a, 1.22, .22, 2.14, "#9A7C5A", [(-.58, 1.10, 1.16, .74)], .24, -1.22, "wood", False, .08, 0, .25)
        R.frame(a, -.60, .60, 1.08, 1.86, -.02, .05, .05, "#6E523C", mid=(0,))
    for s in SIDES:
        with a.at((s * 1.25, -.02 if s > 0 else .56, 0), pi / 2 * s):
            planks_v(a, .58, .22, 1.62, "#A98A66", (), .19, 0, "wood", False, .08, 0, .25)
        with a.at((s * 1.25 - s * .03, .56 if s > 0 else -.02, 0), -pi / 2 * s):
            planks_v(a, .58, .22, 1.62, "#B09270", (), .19, 0, "wood", False, .08, 0, .25)
    for i in range(3):                                                                           # 长椅
        T.beam(a, (-1.08, .30 - i * .13, .47), (1.08, .30 - i * .13, .47), .12, .036, "wood", hexk("#B08E64", r.normal(1, .06)), segs=3, bevel=.007)
    for x in (-.9, 0, .9):
        a.b(x - .03, x + .03, .02, .36, .41, .452, "#6E523C", "wood", ""), a.b(x - .03, x + .03, .28, .34, .06, .42, "#6E523C", "wood", "tb"), a.b(x - .03, x + .03, .04, .10, .06, .42, "#6E523C", "wood", "tb")
    for i, (c, col) in enumerate(((-.62, "#B5432F"), (.55, "#4F7F9E"))):
        a.puff(c - .18, c + .18, .06, .38, .488, .535, col, "cloth", 2, .40)
    with a.at((0, .535, 0)):
        paperon(a, "fuji_dusk", -1.14, -.66, 1.28, 1.62, -.03), paperon(a, "timetable", .68, 1.04, 1.18, 1.66, -.03), paperon(a, "papers", -.50, -.18, .74, .98, -.03)
    goose(a, 0, -.52, 2.30, "#3F5F58", .18, .02, False)
    x = -1.70                                                                                    # 站牌
    a.put(K.lathe([(.24, 0), (.24, .05), (.20, .10), (.05, .13), (.032, .15)], 14, r, .01).move(x, -.62, 0), "stone", "#A8A294", 0, smooth=True)
    stained(a, K.lathe([(.030, .10), (.029, 2.45), (.001, 2.47)], 9).move(x, -.62, 0), "paint", "#E9E4D6", 0, .8, .7, smooth=True)
    for s in SIDES:
        t = np.arange(20) * TAU / 20
        V = [(x + .27 * cos(q), -.62 + s * .024, 2.20 + .27 * sin(q)) for q in t]
        a.put(K.Piece(V if s < 0 else V[::-1], [tuple(range(20))], None, cuv("bus_round", [(.5 + .5 * cos(q) * (1 if s < 0 else 1), .5 + .5 * sin(q)) for q in (t if s < 0 else (pi - t)[::-1])])), "print", "#FFFFFF", 0, occ=.2)
    a.put(K.lathe([(.272, -.026), (.285, -.020), (.285, .020), (.272, .026)], 20).turn(pi / 2, 0, 0).move(x, -.62, 2.20), "metal", "#C9C6BA", 0, smooth=True)
    a.b(x - .26, x + .26, -.640, -.600, 1.72, 1.89, "#C9C6BA", "metal", "", 0, .5), a.b(x - .20, x + .20, -.645, -.595, 1.00, 1.60, "#C9C6BA", "metal", "", 0, .5)
    for f, y in ((a.front, -.642), (a.back, -.598)):
        f("bus_rt", x - .25, x + .25, 1.725, 1.885, y, mat="print", occ=.2)
    a.front("timetable", x - .185, x + .185, 1.03, 1.57, -.647, mat="print", occ=.2), a.back("papers", x - .185, x + .185, 1.08, 1.50, -.593, mat="print", occ=.2)
    pot(a, 1.66, -.40, 0, .15, .24, "#B96F4E", .34, 34, flower="#D9667A"), pot(a, 1.70, .02, 0, .12, .20, "#8FA3A5", .40, 24, shape="blade")
    for i in range(6):
        tuft(a, -1.3 + i * .5, .80, 0, 6, .17)
    return [("seat_BusStop_1", (-.62, .20, .50), 0.0), ("seat_BusStop_2", (.55, .20, .50), 0.0), ("lantern_BusStop", (0, -.68, 2.24), 0.0)], [(-1.3, 1.3, .52, .66, 0, 2.2), (-1.3, -1.2, .0, .6, 0, 1.7), (1.2, 1.3, .0, .6, 0, 1.7), (-1.1, 1.1, .02, .38, 0, .5), (-1.76, -1.64, -.68, -.56, 0, 2.5)]


def PostBox(a):
    """红色圆筒老邮筒：石台座、圆肩的帽檐、投信口的小雨檐、取件门、铸铁的凸线。"""
    r, RED = a.rng, "#C23A2C"
    a.B(-.30, .30, -.30, .30, -.1, .10, "#B5B1A6", "stone", .030)
    n = 22
    prof = [(.235, .10), (.235, .16), (.215, .185), (.200, .20), (.200, .86), (.206, .87), (.206, .90), (.200, .91), (.200, 1.13), (.215, 1.145), (.250, 1.155), (.252, 1.185), (.225, 1.215), (.180, 1.265), (.110, 1.305), (.040, 1.325), (.036, 1.345), (.001, 1.355)]
    stained(a, K.lathe(prof, n, r, .0015), "paint", RED, .1, .6, .74, smooth=True)
    a.b(-.105, .105, -.222, -.185, 1.000, 1.050, "#2A2422", "paint", "k", 0)                        # 投信口
    for z, d in ((.985, .008), (1.058, .040)):
        g = np.linspace(-.62, .62, 7)
        V = [((.200 + q) * sin(t), -(.200 + q) * cos(t), zz) for q, zz in ((0, z + .014), (d, z + .006), (d, z - .006), (0, z - .006)) for t in g]
        a.put(K.Piece(V, [(m * 7 + i + 1, m * 7 + i, m * 7 + 7 + i, m * 7 + 8 + i) for m in range(3) for i in range(6)], [.4] * 18).box_uv(), "paint", hexk(RED, 1.06), 0, smooth=True)
    cur = lambda x0, x1, z0, z1, q, m=8: [((.200 + q) * sin(t), -(.200 + q) * cos(t), z) for z in (z0, z1) for t in np.linspace(x0, x1, m)]
    for t0, t1, z0, z1, q, col in ((-.50, .50, .30, .80, .006, hexk(RED, 1.08)), (-.42, .42, .36, .56, .009, hexk(RED, .96))):       # 取件门
        V = cur(t0, t1, z0, z1, q) + cur(t0 - .03, t1 + .03, z0 - .008, z1 + .008, 0)
        F = [(i, i + 1, 9 + i, 8 + i) for i in range(7)] + [(16 + i, 17 + i, 1 + i, i) for i in range(7)] + [(8 + i, 9 + i, 25 + i, 24 + i) for i in range(7)] + [(16, 0, 8, 24), (7, 23, 31, 15)]
        a.put(K.Piece(V, F, [0] * 7 + [.8] * 16).box_uv(), "paint", col, 0, smooth=True)
    p = K.Piece(cur(-.30, .30, .60, .77, .0085, 5), [(i, i + 1, 6 + i, 5 + i) for i in range(4)])
    p.uv = cuv("post", [(u, v) for i in range(4) for u, v in ((i / 4, .05), ((i + 1) / 4, .05), ((i + 1) / 4, .95), (i / 4, .95))])
    a.put(p, "print", "#FFFFFF", 0, smooth=True, occ=.2)
    a.put(K.lathe([(.018, 0), (.016, .010), (.001, .012)], 8).turn(pi / 2, 0, -.40).move(.205 * sin(.42), -.205 * cos(.42), .58), "metal", BRASS, 0, smooth=True)
    for s in SIDES:
        for z in (.38, .72):
            c = A3(.203 * sin(s * .50), -.203 * cos(s * .50), z)
            if s < 0:
                a.put(K.lathe([(.012, -.035), (.012, .035)], 6).move(*c), "metal", hexk(RED, .9), 0, smooth=True)
    p = K.Piece(cur(pi - .45, pi + .45, .55, .95, .004, 6), [(i, i + 1, 7 + i, 6 + i) for i in range(5)])
    p.uv = cuv("notes", [(u, v) for i in range(5) for u, v in ((i / 5, 0), ((i + 1) / 5, 0), ((i + 1) / 5, 1), (i / 5, 1))])
    a.put(p, "print", "#FFFFFF", 0, smooth=True, occ=.2)
    for i in range(14):                                                                          # 掉漆
        t, z = r.uniform(0, TAU), r.choice([.17, .88, 1.17, r.uniform(.25, 1.1)])
        w, h = r.uniform(.04, .10), r.uniform(.010, .030)
        q = .2075 if z < 1.14 and z > .2 else .2375 if z < .3 else .2535
        V = [(q * sin(t + e * w), -q * cos(t + e * w), z + f * h) for e, f in ((-1, -.4), (.2, -1), (1, .3), (-.1, 1))]
        a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(), "metal", ("#7A4632", "#E9D9CC")[i % 4 == 0], .05, occ=.2)
    for i in range(5):
        tuft(a, .36 * cos(i * 1.3 + .3), .36 * sin(i * 1.3 + .3), 0, 6, .15)
    cat(a, 0, .03, 1.335, 2.7, "loaf", "#8E8A84", "#5C5852", "#EFEAE0")
    return [], [(-.24, .24, -.24, .24, 0, 1.36)]


def PhoneBox(a):
    """公用电话亭：四面玻璃（只做框和反光）、绿色公用电话、电话簿、亮着灯的顶牌。"""
    r, w, h, AL = a.rng, .46, 2.18, "#B9C4BE"
    a.B(-w - .06, w + .06, -w - .06, w + .06, -.1, .08, "#B5B1A6", "stone", .025)
    for sx in SIDES:
        for sy in SIDES:
            a.B(*sorted((sx * w, sx * (w - .055))), *sorted((sy * w, sy * (w - .055))), .08, h, AL, "metal", .010)
    for k in range(4):
        with a.at((0, 0, 0), k * pi / 2):
            y = -w
            for z, t in ((.08, .055), (.62, .045), (1.40, .030), (h - .06, .06)):
                a.b(-w + .055, w - .055, y + .006, y + .048, z, z + t, AL, "metal", "", 0, .6)
            if k == 0:                                                                          # 正面的折叠门
                for u in (-.022, .0):
                    a.b(u, u + .022, y + .004, y + .040, .12, h - .06, hexk(AL, .9), "metal", "tb", 0, .6)
                a.bar((-.075, y - .020, .95), (-.075, y - .020, 1.30), .018, .018, "#D6D8D4", "metal", up=(0, 1, 0)), a.bar((-.075, y - .02, .97), (-.03, y + .01, .97), .012, .012, "#D6D8D4", "metal"), a.bar((-.075, y - .02, 1.28), (-.03, y + .01, 1.28), .012, .012, "#D6D8D4", "metal")
            else:
                for s in SIDES:
                    a.put(T.quad(*[(-s * v, y + .022 + (.004 if s > 0 else 0), z) for v, z in ((-w + .055, .13), (w - .055, .13), (w - .055, .62), (-w + .055, .62))]).box_uv() if s < 0 else T.quad((w - .055, y + .026, .13), (-w + .055, y + .026, .13), (-w + .055, y + .026, .62), (w - .055, y + .026, .62)).box_uv(), "paint", "#8FB5A6", 0, occ=.4)
            glints(a, -w + .08, w - .08, .70, 1.38, y + .020, 2, "#BFD6D6", k), glints(a, -w + .08, w - .08, 1.46, h - .10, y + .020, 2, "#BFD6D6", k + 5)
    a.B(-w - .045, w + .045, -w - .045, w + .045, h, h + .05, hexk(AL, .95), "metal", .014)
    for k in range(4):                                                                          # 顶上的灯箱
        with a.at((0, 0, 0), k * pi / 2):
            a.front("phone", -w + .02, w - .02, h + .055, h + .235, -w - .002, (0, .05, 1, .95), mat="lit", occ=.2)
            a.b(-w, w, -w - .012, -w + .01, h + .045, h + .062, AL, "metal", "k", 0, .6), a.b(-w, w, -w - .012, -w + .01, h + .230, h + .250, AL, "metal", "k", 0, .6)
    a.put(K.Piece([(-w - .03, -w - .03, h + .25), (w + .03, -w - .03, h + .25), (w + .03, w + .03, h + .25), (-w - .03, w + .03, h + .25), (-w * .5, -w * .5, h + .33), (w * .5, -w * .5, h + .33), (w * .5, w * .5, h + .33), (-w * .5, w * .5, h + .33)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]).box_uv(), "metal", "#8FA39C", 0)
    a.put(litpiece(T.quad((-.18, .18, h - .008), (.18, .18, h - .008), (.18, -.18, h - .008), (-.18, -.18, h - .008))), "lit", "#FFF4D8", 0)
    a.put(T.quad((-w, w, h - .002), (w, w, h - .002), (w, -w, h - .002), (-w, -w, h - .002)).box_uv(), "paint", "#D9DDD6", 0)
    a.b(-w + .06, w - .06, .14, w - .03, .86, .90, "#A98A66", "wood", "", 0, .6)                    # 搁板和电话
    a.B(-.17, .17, .20, w - .04, .90, 1.36, "#4F9C74", "paint", .030)
    a.b(-.05, .13, .19, .20, 1.17, 1.30, "#2E3A36", "paint", "k", 0)
    for i in range(12):
        a.b(-.030 + i % 3 * .050, .004 + i % 3 * .050, .180, .192, 1.005 + i // 3 * .036, 1.030 + i // 3 * .036, "#E9ECE4", "paint", "k", 0)
    a.b(.04, .13, .186, .196, .93, .975, "#2E3A36", "paint", "k", 0)
    a.puff(-.155, -.105, .10, .185, .98, 1.10, "#3E7F5E", "paint", 1), a.puff(-.155, -.105, .10, .185, 1.20, 1.32, "#3E7F5E", "paint", 1), a.puff(-.150, -.110, .115, .165, 1.05, 1.26, "#3E7F5E", "paint", 1)
    t = np.linspace(0, 1, 16)
    a.tube(np.stack([-.13 + .10 * np.sin(t * pi) + .012 * np.cos(t * 40), .14 + .012 * np.sin(t * 40), .99 - .22 * np.sin(t * pi) - .02 * t], 1), .006, "#2E3230", "paint", 4, False)
    for i, c in enumerate(("#E9C04E", "#4F87B4")):
        a.b(.19 + i * .06, .24 + i * .06, .18, .40, .90, 1.16, c, "paint", "b", .03, .4), a.b(.195 + i * .06, .235 + i * .06, .175, .182, .98, 1.10, "#F6F1E2", "paint", "k", 0)
    a.front("notes", -.36, -.21, 1.42, 1.62, w - .05, mat="print", occ=.2), a.front("post_fire", .10, .36, 1.44, 1.80, w - .05, mat="print", occ=.2)
    for i in range(6):
        tuft(a, (-1) ** i * .56, -.5 + i * .2, 0, 6, .16)
    return [("lantern_PhoneBox", (0, 0, 2.0), 0.0)], [(-w, w, -w, w, 0, 2.5)]


def Hydrant(a):
    """消火栓：红色水带箱、圆形标志牌、地上的消火栓头。"""
    r, RED = a.rng, "#C93A2C"
    a.B(-.42, .42, -.12, .16, .0, .10, "#B5B1A6", "stone", .022)
    for s in SIDES:
        a.b(s * .33 - .03, s * .33 + .03, -.06, .10, .10, .24, "#8E3A30", "metal", "tb", 0)
    a.B(-.38, .38, -.12, .15, .22, 1.02, RED, "paint", .020)
    a.B(-.40, .40, -.15, .17, 1.02, 1.06, hexk(RED, .9), "paint", .012)
    for s in SIDES:
        x0, x1 = sorted((s * .008, s * .355))
        a.slab(x0, x1, -.134, -.118, .26, .98, hexk(RED, 1.05), "paint", .010)
        for z in (.38, .86):
            a.put(K.lathe([(.012, -.035), (.012, .035)], 6).move(s * .362, -.128, z), "metal", "#8E3A30", 0, smooth=True)
    a.b(.02, .045, -.150, -.132, .58, .70, "#D6D8D4", "metal", "k", 0, .5)
    a.front("hose", -.32, .32, .76, .93, -.1355, (0, .02, 1, .98), mat="print", occ=.2)
    for q in range(4):
        a.b(-.30, -.06, -.138, -.133, .32 + q * .045, .342 + q * .045, hexk(RED, .62), "paint", "k", 0)
    a.b(.10, .30, -.138, -.134, .34, .50, "#F6F1E2", "paint", "k", 0)
    for q in range(3):
        a.b(.12, .28 - .03 * q, -.1395, -.137, .46 - q * .04, .472 - q * .04, "#5A4A44", "paint", "k", 0)
    x = .60                                                                                      # 标志牌
    stained(a, K.lathe([(.12, -.05), (.115, .03), (.034, .05), (.030, 2.50), (.001, 2.52)], 11).move(x, .04, 0), "paint", RED, 0, .7, .72, smooth=True)
    t = np.arange(22) * TAU / 22
    for s in SIDES:
        V = [(x + .29 * cos(q), .04 + s * .042, 2.20 + .29 * sin(q)) for q in t]
        a.put(K.Piece(V if s < 0 else V[::-1], [tuple(range(22))], None, cuv("hydrant", [(.5 + .5 * cos(q), .5 + .5 * sin(q)) for q in (t if s < 0 else (pi - t)[::-1])])), "print", "#FFFFFF", 0, occ=.2)
    a.put(K.lathe([(.292, -.044), (.304, -.036), (.304, .036), (.292, .044)], 22).turn(pi / 2, 0, 0).move(x, .04, 2.20), "metal", "#D6D3C8", 0, smooth=True)
    for z in (2.05, 2.35):
        a.put(K.lathe([(.036, -.02), (.036, .02)], 9).move(x, .04, z), "metal", "#8E9490", 0, smooth=True)
    c = (-.66, -.02, 0)                                                                          # 地上式栓头
    a.put(K.lathe([(.13, 0), (.13, .03), (.085, .045), (.075, .10), (.075, .46), (.095, .48), (.095, .53), (.070, .60), (.030, .635), (.026, .665), (.001, .67)], 15, r, .003).move(*c), "paint", RED, 0, smooth=True, k=np.repeat([.7, .75, .8, .9, 1, 1.05, 1.08, 1.05, 1.05, 1.1, 1.1], 15))
    for t_ in (-pi / 2, 0, pi):
        d = A3(cos(t_), sin(t_), 0)
        a.put(K.lathe([(.045, .06), (.045, .11), (.055, .112), (.055, .135), (.030, .140), (.001, .142)], 10).turn(K.frame(d) @ rot(0, pi / 2, 0)).move(c[0], c[1], .38), "paint" if t_ < 0 else "metal", hexk(RED, .95) if t_ < 0 else "#C9A65A", 0, smooth=True)
    for i in range(6):
        bolt(a, c[0] + .105 * cos(i * TAU / 6), c[1] + .105 * sin(i * TAU / 6), .03, .012, "z", col="#8E3A30")
    a.tube([(c[0] + .06, c[1] - .10, .33), (c[0] + .09, c[1] - .13, .24), (c[0] + .03, c[1] - .12, .16)], .006, "#C9A65A", "metal", 4, False)
    for i in range(6):
        tuft(a, -.8 + i * .28, .22, 0, 6, .16)
    return [], [(-.40, .40, -.14, .17, 0, 1.06), (.54, .66, -.02, .10, 0, 2.5), (-.78, -.54, -.14, .10, 0, .67)]


def Manhole(a):
    """彩色井盖：直径 0.6，高出地面 1 厘米；画着富士和樱花，外圈一粒粒防滑凸点。"""
    n, R0 = 36, .30
    t = np.arange(n) * TAU / n
    ring = lambda q, z: [(q * cos(k), q * sin(k), z) for k in t]
    V = ring(R0, .0) + ring(R0, .008) + ring(R0 - .004, .010) + ring(R0 * .915, .010) + ring(R0 * .905, .0075) + ring(R0 * .5, .0075) + [(0, 0, .0075)]
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(5) for i in range(n)] + [(5 * n + i, 5 * n + (i + 1) % n, 6 * n) for i in range(n)]
    uv = cuv("manhole", [(.5 + V[k][0] / R0 * .5, .5 + V[k][1] / R0 * .5) for f in F for k in f])
    a.put(K.Piece(V, F, [.2] * n + [.7] * n + [.1] * n + [.5] * n + [0] * 2 * n, uv), "print", "#FFFFFF", 0, occ=.1)
    a.put(K.Piece(ring(R0 + .028, .0) + ring(R0 + .026, .005) + ring(R0 + .003, .005) + ring(R0 + .002, -.004), [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(3) for i in range(n)], [.4] * n + [.2] * n + [0] * n).box_uv(), "metal", "#5E5B57", 0, occ=.2)
    for i in range(40):
        k = i * TAU / 40 + .04
        with a.at((.284 * cos(k), .284 * sin(k), .0100), k):
            a.put(T.box(-.0075, .0075, -.009, .009, 0, .0022, "b", .6), "metal", "#7C7872", .04, occ=.1)
    return [], None


def GutterLid(a):
    """水沟盖板（混凝土）一节 1 m：两道提手槽、防滑压纹、掉角，缝里长草。"""
    r = a.rng
    for i in range(2):
        x0, x1 = -.5 + i * .5 + .004, i * .5 - .004
        a.B(x0, x1, -.20, .20, -.08, .020 + r.normal(0, .002), hexk("#B9B4A8", r.normal(1, .05)), "stone", .012)
        for q in range(6):                                                                       # 压纹
            u = lerp(x0 + .06, x1 - .06, q / 5)
            a.b(u - .008, u + .008, -.13, .13, .019, .0245, "#A8A396", "stone", "b", 0, .6)
        for s in SIDES:
            a.b(x0 + .17, x1 - .17, *sorted((s * .165, s * .202)), .0195, .0212, "#3E3B36", "stone", "bfklr", 0)
    for s in SIDES:                                                                              # 沟沿
        for i in range(2):
            a.B(-.5 + i * .5 + .003, i * .5 - .003, *sorted((s * .205, s * .285)), -.10, .014, hexk("#C5C0B4", r.normal(1, .04)), "stone", .012)
    for i in range(6):
        tuft(a, r.uniform(-.45, .45), (-1) ** i * .203, .0, 4, .09)
    for i in range(3):
        a.put(R.ball(.05, .016, .012, 7, 3, 0).move(-.3 + i * .32, .203 * (-1) ** i, .012), "plant", "#7C9450", .05, smooth=True)
    return [], None


def GutterGrate(a):
    """水沟盖板（铁格）一节 1 m：扁铁一根根，底下黑黑的沟，卡着几片落叶。"""
    r = a.rng
    a.b(-.5, .5, -.20, .20, -.16, -.15, "#2E2C28", "stone", "bfklr", 0)
    for P in ([(-.5, -.20, -.15), (.5, -.20, -.15), (.5, -.20, .0), (-.5, -.20, .0)], [(.5, .20, -.15), (-.5, .20, -.15), (-.5, .20, .0), (.5, .20, .0)]):
        a.put(K.Piece(P[::-1], [(0, 1, 2, 3)]).box_uv(), "stone", "#6E6A60", 0, k=[.9, .9, .5, .5])
    for i in range(21):
        u = -.5 + (i + .5) / 21
        a.b(u - .0045, u + .0045, -.185, .185, -.028, .016, hexk("#8A8E8A", r.normal(1, .06)), "metal", "b", 0, .6)
    for y in (-.19, -.065, .065, .19):
        a.bar((-.498, y, -.004), (.498, y, -.004), .012 if abs(y) < .1 else .020, .036, "#8A8E8A", "metal", wear=.6)
    for s in SIDES:
        for i in range(2):
            a.B(-.5 + i * .5 + .003, i * .5 - .003, *sorted((s * .205, s * .285)), -.10, .014, hexk("#C5C0B4", r.normal(1, .04)), "stone", .012)
    for i in range(7):
        c, t = A3(r.uniform(-.45, .45), r.uniform(-.17, .17), .019 if i % 2 else -.12), r.uniform(0, 6)
        u, v = A3(cos(t), sin(t), .12), A3(-sin(t), cos(t), .1)
        a.put(K.Piece([c - u * .035, c + v * .018, c + u * .040, c - v * .018], [(0, 1, 2, 3)]), "plant", ("#C98A4A", "#D9B04E", "#B5663A", "#8FA04E")[i % 4], .05)
    for i in range(4):
        tuft(a, r.uniform(-.45, .45), (-1) ** i * .205, .0, 4, .09)
    return [], None


def Bench(a):
    """街边长椅：铸铁卷花的椅脚和扶手，木条座面靠背，坐着一只猫。"""
    r, L, GR = a.rng, 1.55, "#3F5F58"
    for x in (-L / 2 + .14, L / 2 - .14):
        for P, q in (([(x, -.24, 0), (x, -.22, .20), (x, -.23, .40), (x, .16, .415)], .020), ([(x, .30, 0), (x, .20, .20), (x, .16, .41), (x, .22, .62), (x, .29, .86)], .022), ([(x, -.23, .40), (x, -.27, .54), (x, -.24, .63), (x, -.05, .645), (x, .22, .62)], .018)):
            a.tube(P, q, GR, "metal", 7)
        t = np.linspace(-.3, 4.8, 11)
        q = .085 * (1 - t / 7)
        a.put(K.tube(np.stack([0 * t + x, -.03 + q * np.cos(t) * 1.2, .235 + q * np.sin(t) * 1.3], 1), .010, 5, up=(1, 0, 0)), "metal", GR, 0, smooth=True), a.put(K.tube(np.stack([0 * t + x, -.03 - q * np.cos(t) * .7, .53 + q * np.sin(t) * .8], 1), .009, 5, up=(1, 0, 0)), "metal", GR, 0, smooth=True)
        for y in (-.24, .30):
            a.put(K.lathe([(.040, 0), (.036, .014), (.022, .020)], 9).move(x, y, 0), "metal", GR, 0, smooth=True)
    a.tube([(-L / 2 + .14, .06, .20), (L / 2 - .14, .06, .20)], .013, GR, "metal", 6)
    for i in range(5):
        y = -.215 + i * .092
        T.beam(a, (-L / 2, y, .445 - .006 * (i == 2) + .004 * (i == 0)), (L / 2, y, .445 - .006 * (i == 2) + .004 * (i == 0)), .080, .030, "wood", hexk("#B08258", r.normal(1, .07)), segs=3, bevel=.008)
    for i in range(3):
        z = .56 + i * .115
        T.beam(a, (-L / 2, .175 + i * .038, z), (L / 2, .175 + i * .038, z), .088, .028, "wood", hexk("#B08258", r.normal(1, .07)), up=(0, -.95, .31), segs=3, bevel=.008)
    for x in (-L / 2 + .14, L / 2 - .14):
        for i in range(5):
            a.put(K.lathe([(.010, 0), (.008, .004), (.001, .005)], 6).move(x, -.215 + i * .092, .461), "metal", "#C9C6BA", 0)
    cat(a, .38, -.03, .462, .5, "sleep", "#4A4642", "#2E2A28", "#F1EBDD")
    a.b(-.52, -.22, -.16, .04, .462, .470, "#EDE6D2", "paint", "b", 0), a.top("news", -.52, -.22, -.16, .04, .4712, mat="print", occ=.2)
    for i in range(6):
        tuft(a, -.7 + i * .28, .26 if i % 2 else -.24, 0, 5, .13)
    return [("seat_Bench_1", (-.05, -.03, .46), 0.0), ("seat_Bench_2", (-.60, -.03, .46), 0.0)], [(-L / 2, L / 2, -.26, .32, 0, .48)]


def NoticeBoard(a):
    """町内会公告栏：带小瓦顶的木牌，贴满通知、海报、照片，两块玻璃推门开着一扇。"""
    r = a.rng
    for x in (-.86, .86):
        T.beam(a, (x, 0, -.1), (x, 0, 1.98), .10, .10, "wood", "#6E523C", up=(0, 1, 0), segs=3, bevel=.012)
        a.B(x - .11, x + .11, -.11, .11, -.1, .12, "#A8A294", "stone", .020)
        T.beam(a, (x, .05, 1.0), (x, .42, .02), .06, .06, "wood", "#6E523C", up=(1, 0, 0))
    a.b(-.82, .82, -.012, .030, .78, 1.72, "#C9B48C", "cloth", "", 0)
    a.b(-.82, .82, .030, .045, .74, 1.76, "#7C604A", "wood", "f", 0)
    R.frame(a, -.84, .84, .72, 1.78, -.045, .065, .075, "#7C604A", mid=(0,))
    a.front("chonai", -.60, .60, 1.785, 1.925, -.052, mat="print", occ=.3)
    a.B(-.64, .64, -.050, -.020, 1.775, 1.935, "#61442F", "wood", .008)
    P = lambda c, x0, x1, z0, z1, t=0.0, rc=(0, 0, 1, 1): paperon(a, c, x0, x1, z0, z1, -.016, rc, .012, True, tilt=t)
    P("post_hike", -.74, -.46, 1.24, 1.66, .02), P("papers", -.42, -.08, .88, 1.14, -.02), P("calendar", -.42, -.12, 1.22, 1.66), P("news", -.74, -.50, .90, 1.16, .04)
    P("post_fire", .10, .38, 1.24, 1.66, -.02), P("fuji_dusk", .42, .76, 1.40, 1.64, .02), P("notes", .44, .62, 1.10, 1.34, .05), P("timetable", .12, .30, .86, 1.12, .0), P("covers", .36, .56, .86, 1.04, -.04, (0, .5, .5, 1)), P("post_card", .62, .78, .88, 1.05, .03, (0, 0, .5, .66))
    for i in range(16):
        x, z = r.choice([-.74, -.42, .12, .44]) + r.uniform(0, .25), r.choice([1.13, 1.65, 1.04]) + r.uniform(-.01, .01)
        a.put(R.ball(.009, .008, .009, 5, 3).move(x, -.030, z), "paint", ("#C9483A", "#E9C04E", "#4F87B4", "#6E9A56")[i % 4], 0)
    for i, x in enumerate((-.36,)):                                                                # 推到一边的玻璃门
        R.frame(a, x - .42, x + .42, .77, 1.73, -.066, .030, .018, "#B4B8B6", "metal"), glints(a, x - .36, x + .36, .82, 1.68, -.068, 3, "#CFE0E0", 4)
    for side_ in SIDES:                                                                            # 小顶：木板上铺一排排石板瓦
        for j in range(3):
            for i in range(11):
                x0 = -1.10 + i * .2 + (.1 if j % 2 else 0)
                x1 = min(x0 + .196, 1.10)
                if x1 - x0 < .03:
                    continue
                y0, y1 = side_ * (.38 - j * .13), side_ * (.38 - j * .13 - .15)
                z = lambda y, e: 2.20 - abs(y) * .55 + e
                V = [(x0, y0, z(y0, .022)), (x1, y0, z(y0, .022)), (x1, y1, z(y1, .004)), (x0, y1, z(y1, .004)), (x0, y0, z(y0, .0)), (x1, y0, z(y0, .0))]
                F = [(0, 1, 2, 3), (4, 5, 1, 0)] if side_ < 0 else [(3, 2, 1, 0), (0, 1, 5, 4)]
                a.put(K.Piece(V, F, [0, .7]).box_uv(r), "tile", hexk("#6C7A86", r.normal(1, .10)), 0, k=[1.05, 1.05, .9, .9, .5, .5], occ=.35)
        q = [(-1.12, side_ * .385, 1.985), (1.12, side_ * .385, 1.985), (1.12, 0, 2.195), (-1.12, 0, 2.195)]
        a.put(K.Piece(q[::-1] if side_ < 0 else q, [(0, 1, 2, 3)]).box_uv(r), "wood", "#A98A66", 0, occ=.5)
        T.beam(a, (-1.12, side_ * .385, 1.985), (1.12, side_ * .385, 1.985), .030, .045, "wood", "#6E523C", segs=3)
    a.B(-1.13, 1.13, -.05, .05, 2.19, 2.245, "#5F6D78", "tile", .016)
    for x in (-1.10, 1.10):
        a.put(K.Piece([(x, -.37, 1.99), (x, .37, 1.99), (x, 0, 2.19)], [(0, 1, 2), (2, 1, 0)]).box_uv(), "wood", "#8E7052", 0)
    for x in (-.86, .86):
        T.beam(a, (x, -.34, 1.985), (x, .34, 1.985), .07, .07, "wood", "#6E523C")
    pot(a, .55, -.22, 0, .12, .19, "#8FA3A5", .28, 26, flower="#8F86B8"), pot(a, .20, -.24, 0, .10, .16, "#B96F4E", .24, 20, flower="#E9B64A")
    for i in range(6):
        tuft(a, -.95 + i * .38, .10 * (-1) ** i, 0, 6, .16)
    return [], [(-.95, .95, -.10, .10, 0, 2.2)]


def LanternString(a):
    """两杆之间一串灯笼：跨度 9 m，两端在 (±4.5, 0, 4.30)，中间垂下 0.5 m；灯笼之间夹着小三角旗。"""
    L, z0, sag = 9.0, 4.30, .50
    f = lambda u: A3(-L / 2 + L * u, 0, z0 - sag * 4 * u * (1 - u))
    a.tube([f(u) for u in np.linspace(0, 1, 25)], .009, "#3A3C3A", "paint", 4, False)
    a.tube([f(u) + [0, .02, .06 * sin(pi * u) + .02] for u in np.linspace(0, 1, 17)], .005, "#8E9490", "metal", 3, False)
    n = 9
    for i in range(n):
        c = f((i + .5) / n)
        lantern(a, *c, ("lant_red", "lant_fest", "lant_tea")[i % 3] if i % 2 else "lant_fest", .92, .05, .05)
    for i in range(n - 1):
        for q in (-.17, 0, .17):
            u = (i + 1) / n + q / L
            c = f(u)
            col = ("#C9604A", "#F1E8D4", "#5F9490", "#E3B24C", "#D98A92")[(i * 3 + int(q * 6)) % 5]
            V = [c + [-.075, 0, 0], c + [.075, 0, 0], c + [.045, .010, -.12], c + [0, .016, -.21], c + [-.045, .010, -.12]]
            a.put(K.Piece(V, [(4, 2, 1, 0), (3, 2, 4)]).box_uv(a.rng), "cloth", col, .03, sway=[0, 0, .02, .04, .02], occ=.2)
    for s in SIDES:
        c = A3(s * L / 2, 0, z0)
        a.put(K.tube([c + .03 * A3(cos(t), 0, sin(t)) for t in np.linspace(0, TAU, 9)], .007, 4, caps=False, up=(0, 1, 0)), "metal", "#8E9490", 0, smooth=True)
    return [("hook_LanternString_1", (-L / 2, 0, z0), 0.0), ("hook_LanternString_2", (L / 2, 0, z0), 0.0), ("lantern_LanternString", (0, 0, z0 - sag - .3), 0.0)], None


def FlowerBox(a):
    """路边木花箱：木条箱、铁箍，满满一箱花，边上垂着藤。"""
    r, L, D, H = a.rng, 1.10, .40, .36
    for s in SIDES:
        for q in range(3):
            a.B(-L / 2, L / 2, *sorted((s * D / 2, s * (D / 2 - .028))), .05 + q * .105, .05 + q * .105 + .098, hexk("#9A7452", r.normal(1, .08)), "wood", .008)
            a.B(*sorted((s * L / 2, s * (L / 2 - .028))), -D / 2 + .03, D / 2 - .03, .05 + q * .105, .05 + q * .105 + .098, hexk("#8E6A4A", r.normal(1, .08)), "wood", .008)
        for t in SIDES:
            a.B(s * (L / 2 - .02) - .035, s * (L / 2 - .02) + .035, *sorted((t * (D / 2 + .012), t * (D / 2 - .04))), 0, H + .02, "#7C604A", "wood", .010)
    a.b(-L / 2 + .03, L / 2 - .03, -D / 2 + .03, D / 2 - .03, H - .06, H - .03, "#5A4434", "stone", "bfklr")
    T.bush(a, (0, 0, H + .06), (L / 2 - .02, D / 2 + .02, .15), 150, LEAF, .10, .020)
    cols = ("#E9596A", "#F6D65C", "#F6F2E8", "#B98AC0", "#F2A0B4", "#F08A4A")
    for i in range(58):
        x, y = r.uniform(-L / 2 + .04, L / 2 - .04), r.uniform(-D / 2, D / 2)
        blossom(a, A3(x, y, H + .10 + r.uniform(0, .12) - .15 * (abs(y) / D) ** 2), unit(A3(x * .4, y * 2.2, .8)), .046 * r.uniform(.8, 1.25), cols[int((x + L / 2) / L * 3.2 + r.uniform(0, 1.6)) % 6])
    for i in range(10):
        u, s = r.uniform(-L / 2 + .08, L / 2 - .08), -1 if i % 3 else 1
        for q in range(int(r.integers(3, 6))):
            c = A3(u + r.normal(0, .02), s * (D / 2 + .025), H - .02 - q * .055)
            a.put(K.Piece([c + [-.026, 0, 0], c + [0, s * .010, -.042], c + [.026, 0, 0], c + [0, 0, .018]], [(0, 1, 2, 3)]), "plant", LEAF[(i + q) % 4], .06, sway=.014, nrm=np.tile([0, s * .8, .6], (4, 1)))
    plate(a, "chonai", -.24, .24, .16, .255, -D / 2 - .012, (0, 0, 1, 1), .010, "#61442F", False)
    for i in range(5):
        tuft(a, -.5 + i * .25, -.24, 0, 5, .12)
    return [], [(-L / 2, L / 2, -D / 2, D / 2, 0, .5)]


def BikeRack(a):
    """自行车架：四只弯管，停着四辆颜色、配件都不一样的车。"""
    for x in (-1.05, 1.05):
        a.tube([(x, -.42, .02), (x, .30, .02)], .022, "#A9ADAB", "metal", 6)
    for y in (-.42, .30):
        a.tube([(-1.10, y, .025), (1.10, y, .025)], .020, "#A9ADAB", "metal", 6)
    for i in range(4):
        x = -.78 + i * .52
        for e in (-.045, .045):
            a.tube([(x + e, -.40, .02), (x + e, -.38, .28), (x + e, -.26, .36), (x + e, -.14, .28), (x + e, -.12, .02)], .010, "#A9ADAB", "metal", 4, False)
        col, lean = ("#B5432F", "#5F8F8C", "#3F4A52", "#E3B85C")[i], (.06, -.05, .07, -.04)[i]
        bike(a, x, .30, a.rng.normal(0, .02), col, lean, i in (0, 1, 3), "#B08E64" if i == 2 else None, True)
    return [], [(-1.1, 1.1, -.45, 1.0, 0, 1.0)]


def Bollard(a):
    """石头车挡：六棱收腰的小石柱，顶上刻着一座山，两边铁环挂着链子。"""
    r = a.rng
    a.put(K.lathe([(.19, -.08), (.185, .035), (.165, .06), (.13, .075)], 12, r, .02), "stone", "#A8A294", 0, smooth=True)
    P = [(.128, .06), (.122, .10), (.105, .16), (.098, .52), (.112, .57), (.124, .60), (.124, .64), (.110, .675), (.070, .72), (.028, .745), (.001, .75)]
    stained(a, K.lathe(P, 12, r, .010), "stone", "#C5BFAF", 0, .5, .72)
    for z in (.18, .50):
        a.put(K.lathe([(.106, z - .012), (.112, z), (.106, z + .012)], 12), "stone", "#B5AF9F", 0)
    with a.at((0, -.100, 0)):
        relief(a, [(-.050, .30), (.050, .30), (.016, .375), (.008, .380), (-.008, .380), (-.016, .375)], .012, "#5B7FA6", "paint", 0, .003), relief(a, [(-.017, .354), (-.006, .346), (.004, .356), (.016, .348), (.016, .375), (.008, .380), (-.008, .380), (-.016, .375)], .015, "#F3EEDF", "paint", 0, .003)
    for s in SIDES:
        a.put(K.lathe([(.020, 0), (.020, .010), (.010, .014)], 8).turn(0, s * pi / 2, 0).move(s * .100, 0, .44), "metal", IRON, 0, smooth=True)
        a.put(K.tube([(s * (.128 + .026 * cos(t)), .0, .425 + .026 * sin(t)) for t in np.linspace(0, TAU, 9)], .006, 5, caps=False, up=(0, 1, 0)), "metal", IRON, 0, smooth=True)
        for q in range(5):
            c = A3(s * (.158 + q * .012), .0, .392 - q * .046)
            t = np.linspace(0, TAU, 8)
            a.put(K.tube(np.stack([c[0] + (.013 * np.cos(t) if q % 2 else 0 * t), c[1] + (0 * t if q % 2 else .013 * np.cos(t)), c[2] + .029 * np.sin(t)], 1), .0055, 4, caps=False, up=(0, 1, 0) if q % 2 else (1, 0, 0)), "metal", IRON, 0, smooth=True)
    for i in range(5):
        a.put(R.ball(.030, .014, .020, 6, 3, 0).turn(0, 0, i * 1.3).move(.165 * cos(i * 1.3), .165 * sin(i * 1.3), .035), "plant", "#7C9450", .05, smooth=True), tuft(a, .20 * cos(i * 1.3 + .5), .20 * sin(i * 1.3 + .5), 0, 5, .12)
    bird(a, .0, .0, .742, .6)
    return [], [(-.13, .13, -.13, .13, 0, .75)]


# —— 街道件的雪
def dome(a, x, y, z, rx, ry=None, h=.07, seed=0, n=12):
    """圆顶上的一团雪，边上鼓出来。"""
    ry = ry or rx
    r = np.random.default_rng(300 + seed)
    k = 1 + .06 * np.sin(np.arange(n) * TAU / n * 2 + seed) + r.normal(0, .02, n)
    t = np.arange(n) * TAU / n
    ring = lambda q, zz: np.stack([x + rx * q * k * np.cos(t), y + ry * q * k * np.sin(t), np.full(n, z + zz)], 1)
    V = np.concatenate([ring(1.04, -h * .18), ring(1.12, h * .22), ring(1.05, h * .62), ring(.72, h * .92), ring(.36, h * 1.03), [(x, y, z + h * 1.06)]])
    F = [(m * n + i, m * n + (i + 1) % n, (m + 1) * n + (i + 1) % n, (m + 1) * n + i) for m in range(4) for i in range(n)] + [(4 * n + i, 4 * n + (i + 1) % n, 5 * n) for i in range(n)]
    a.put(K.Piece(V, F).box_uv(), "snow", "#FFFFFF", 0, smooth=True, occ=.3)


def snow_pole(a, transformer=True):
    dome(a, .0, .01, 11.05, .105, h=.12)
    for z, y0, y1 in ((10.45, -1.15, .75), (9.55, -.95, .55)):
        for dx in (-.12, .12):
            snowridge(a, [(dx, y, z + .040) for y in np.linspace(y0, y1, 9)], .034, .055, int(z * 10))
    for y in (-.95, -.42, .55):
        dome(a, 0, y, 10.75, .045, h=.05, n=8)
    if transformer:
        dome(a, 0, -.52, 8.76, .315, h=.12, seed=2, n=16)
    else:
        snowridge(a, [(0, -.28, 6.015), (0, -.55, 6.25), (0, -1.05, 6.41), (0, -1.50, 6.45)], .034, .05, 3)
        dome(a, 0, -1.81, 6.49, .125, .24, .07, 4, 14)
        snowtop(a, -.15, .15, .14, .41, 5.75, .08, 5)
    snowtop(a, -.13, .13, -.35, -.17, 4.44, .07, 6)


SNOWS = dict(
    Pole=lambda a: snow_pole(a), PoleLamp=lambda a: snow_pole(a, False),
    TrafficLight=lambda a: (dome(a, 0, 0, 6.36, .075, h=.07, n=10), snowridge(a, [(x, 0, np.interp(x, (.9, 1.5, 2.2, 4.55), (5.785, 5.90, 5.955, 5.965))) for x in np.linspace(.9, 4.5, 15)], .050, .06, 2), snowtop(a, 3.07, 4.35, -.12, .09, 5.65, .08, 3, .3), snowtop(a, -.18, .18, .09, .37, 1.985, .07, 4),
                            [dome(a, 3.295 + i * .415, -.27, 5.585, .11, .11, .05, i, 10) for i in range(3)], icicles(a, (3.15, -.13, 5.20), (4.28, -.13, 5.20), 9, .04, .12, .008, 5)),
    SignGreen=lambda a: (snowridge(a, [(x, -.143, 4.935) for x in np.linspace(-.55, 2.05, 15)], .050, .085, 1), dome(a, 0, 0, 5.07, .075, h=.07, n=10), icicles(a, (-.45, -.17, 3.04), (1.95, -.17, 3.04), 14, .04, .15, .009, 2)),
    SignShop=lambda a: (snowtop(a, -1.22, 1.22, -.20, .20, 9.05, .14, 1, .3), snowtop(a, -1.20, -.93, -.19, .19, 6.52, .06, 2), snowtop(a, .93, 1.20, -.19, .19, 6.52, .06, 3), snowtop(a, -1.22, 1.22, -.39, -.16, .38, .09, 4, .3), snowtop(a, -1.22, 1.22, .16, .39, .38, .09, 5, .3), icicles(a, (-1.1, -.21, 4.09), (1.1, -.21, 4.09), 14, .05, .20, .010, 6)),
    Vending=lambda a: (snowtop(a, -.54, .54, -.41, .36, 1.89, .13, 1, .25), dome(a, .86, .05, .845, .175, h=.10, seed=2, n=14), icicles(a, (-.45, -.425, 1.84), (.45, -.425, 1.84), 8, .04, .11, .008, 3)),
    GuardRail=lambda a: (snowsheet(a, lambda u, v: np.stack([-2 + u, -.070 + v, 0 * u + .690], 1), 4.0, .085, .075, 16, 1, "fb", .02, 1, rim=.6, wob=.5), [dome(a, x, .045, .775, .060, h=.07, seed=i, n=10) for i, x in enumerate((-1.0, 1.0))]),
    Barrier=lambda a: (dome(a, 0, 0, .825, .062, h=.075, n=12), dome(a, .0, .0, .02, .14, h=.05, n=12)),
    Mirror=lambda a: ([snowridge(a, [A3(s * .40, -.16, 2.62) + rot(0, 0, s * .55) @ rot(.14, 0, 0) @ A3(.44 * cos(t), -.08, .44 * sin(t)) for t in np.linspace(.55, pi - .55, 9)], .055, .075, s + 2) for s in SIDES], dome(a, 0, 0, 2.965, .05, h=.05, n=9), snowridge(a, [(x, -.065, 2.05) for x in np.linspace(-.17, .17, 5)], .022, .04, 3)),
    Planter=lambda a: ([dome(a, x, y, z, q, h=.06, seed=i, n=10) for i, (x, y, z, q) in enumerate(((-.62, .17, .74, .14), (-.12, .17, .68, .12), (.52, .12, 1.10, .17), (-.45, -.24, .36, .11), (.14, -.22, .42, .13)))], snowtop(a, -1.04, -.63, -.37, -.11, .215, .07, 7)),
    Fence=lambda a: (snowsheet(a, lambda u, v: np.stack([-1.5 + u, -.13 + v, 1.672 + v * .208], 1), 3.0, .24, .12, 14, 1, "fb", .03, 1, rim=.8, wob=.6, fine=True), snowsheet(a, lambda u, v: np.stack([-1.5 + u, -.10 + v, 0 * u + .686], 1), 3.0, .055, .06, 14, 1, "fb", .015, 2, rim=.5), icicles(a, (-1.4, -.13, 1.635), (1.4, -.13, 1.635), 14, .03, .11, .008, 3)),
    BusStop=lambda a: (snowsheet(a, lambda u, v: np.stack([-1.55 + u, -1.02 + v, 2.62 - v * .185], 1), 3.10, 1.97, .15, 12, 7, "lrfb", .05, 1), icicles(a, (-1.45, -1.03, 2.59), (1.45, -1.03, 2.59), 18, .05, .24, .012, 2), snowridge(a, [(-1.70 + .29 * cos(t), -.62, 2.20 + .29 * sin(t)) for t in np.linspace(.6, pi - .6, 8)], .036, .06, 3), snowtop(a, -1.96, -1.44, -.645, -.595, 1.89, .05, 4), dome(a, 1.66, -.40, .58, .15, h=.06, seed=5, n=10)),
    PostBox=lambda a: (dome(a, 0, 0, 1.235, .235, h=.12, n=18), [snowtop(a, *q, .10, .06, 3 + i) for i, q in enumerate(((-.29, .29, -.29, -.23), (-.29, .29, .23, .29)))]),
    PhoneBox=lambda a: (snowtop(a, -.49, .49, -.49, .49, lambda x, y: 2.43 + .08 * np.clip((.49 - np.maximum(np.abs(x), np.abs(y))) / .26, 0, 1), .15, 1, .2), icicles(a, (-.44, -.50, 2.42), (.44, -.50, 2.42), 9, .04, .16, .010, 2), icicles(a, (.50, -.44, 2.42), (.50, .44, 2.42), 7, .04, .14, .010, 3)),
    Hydrant=lambda a: (snowtop(a, -.40, .40, -.15, .17, 1.06, .11, 1, .25), dome(a, -.66, -.02, .60, .095, h=.09, seed=2, n=12), snowridge(a, [(.60 + .31 * cos(t), .04, 2.20 + .31 * sin(t)) for t in np.linspace(.6, pi - .6, 8)], .050, .07, 3)),
    Bench=lambda a: (snowsheet(a, lambda u, v: np.stack([-.77 + u, -.26 + v, 0 * u + .462], 1), 1.54, .42, .10, 8, 3, "lrfb", .02, 1), snowridge(a, [(x, .262, .838) for x in np.linspace(-.77, .77, 11)], .030, .06, 2)),
    NoticeBoard=lambda a: ([snowsheet(a, (lambda u, v: np.stack([-1.12 + u, -.39 + v, 2.012 + v * .55], 1)) if s < 0 else (lambda u, v: np.stack([1.12 - u, .39 - v, 2.012 + v * .55], 1)), 2.24, .34, .11, 10, 2, "lrf", .04, 2 + s) for s in SIDES], snowridge(a, [(x, 0, 2.245) for x in np.linspace(-1.16, 1.16, 13)], .115, .11, 4), icicles(a, (-1.05, -.40, 1.975), (1.05, -.40, 1.975), 13, .04, .17, .010, 5)),
    LanternString=lambda a: [dome(a, -4.5 + 9 * (i + .5) / 9, 0, 4.30 - 2.0 * ((i + .5) / 9) * (1 - (i + .5) / 9) - .055, .105, h=.055, seed=i, n=10) for i in range(9)],
    FlowerBox=lambda a: snowtop(a, -.52, .52, -.19, .19, .50, .12, 1, .16, .02, wob=.7),
    BikeRack=lambda a: [[dome(a, -.78 + i * .52, .53, .81, .070, .12, .055, i, 10), snowtop(a, -.95 + i * .52, -.61 + i * .52, -.43, -.13, .985, .06, i + 5) if i != 2 else snowtop(a, -.93 + i * .52, -.57 + i * .52, .55, .95, .985, .09, 9), snowridge(a, [(-.78 + i * .52, .30 + y, z) for y, z in ((.32, .67), (.50, .70), (.68, .67))], .032, .045, i)] for i in range(4)],
    Bollard=lambda a: (dome(a, 0, 0, .655, .115, h=.10, n=14), dome(a, 0, 0, .03, .185, h=.05, n=14)),
)
STREET = dict(Pole=(0, 0), PoleLamp=(4, 0), TrafficLight=(7, 0), SignGreen=(14, 0), SignShop=(20, 0), Vending=(25, 0), GuardRail=(30, 0), Barrier=(33.5, 0), Mirror=(35.5, 0), Planter=(38.5, 0), Fence=(42.5, 0),
              BusStop=(0, 8), PostBox=(4, 8), PhoneBox=(6.5, 8), Hydrant=(9.5, 8), Manhole=(12, 8), GutterLid=(14, 8), GutterGrate=(16, 8), Bench=(18.5, 8), NoticeBoard=(22, 8), LanternString=(30, 8), FlowerBox=(37, 8), BikeRack=(40, 8), Bollard=(43, 8))
FNS = [Pole, PoleLamp, TrafficLight, SignGreen, SignShop, Vending, GuardRail, Barrier, Mirror, Planter, Fence, BusStop, PostBox, PhoneBox, Hydrant, Manhole, GutterLid, GutterGrate, Bench, NoticeBoard, LanternString, FlowerBox, BikeRack, Bollard]


def jstreet_hd(coll, only=None):
    for i, fn in enumerate(FNS):
        n = fn.__name__
        if only and n not in only:
            continue
        a, pos = Asm(n, 1501 + 13 * i), (*STREET[n], 0)
        marks, cols = fn(a)
        w = T.warper(900 + i, .003, .008) if n == "Vending" else None                               # 种子与旧版一致
        a.done(coll, pos, w, occ=.6)
        for m, p, yaw in marks:
            T.mark(coll, m, A3(*pos) + p, yaw, of=n)
        for j, c in enumerate(cols if isinstance(cols, list) else [cols] if cols else []):
            T.put_col(coll, n, j + 1, pos, *c)
        s = 0
        if n in SNOWS:
            b = Asm(n + "_snow", 1700 + 13 * i)
            SNOWS[n](b)
            b.done(coll, pos, w, occ=0)
            s = b.tris
        print("  %-13s 三角 %5d   雪 %4d" % (n, a.tris, s), flush=True)


# ============================================================================ 清单与入口
SHOPS = {}


def shop_list():
    """名字 → (底子, 尺寸, 颜色, 整屋微歪的种子, 本店做法)。尺寸、颜色、种子全取自旧脚本。"""
    one = dict(ShopA=(T.DIM["ShopA"], T.PAL["ShopA"], T.SEED["ShopA"], {}, "ShopA"), ShopB=(T.DIM["ShopB"], T.PAL["ShopB"], T.SEED["ShopB"], {}, "ShopB"))
    for i, (n, fn, base, pal, swap, dim, cloth, _) in enumerate(X5.SHOPS):
        one[n] = ({**T.DIM[base], **dim}, pal, 311 + i, {k: v for k, v in swap.items() if k != "awning"}, base)
    return one


snow_A = lambda a: (snowtop(a, 5.73, 6.17, -.58, -.22, .95, .10, 31, .3), snowtop(a, 2.36, 4.48, -.74, -.40, .14, .06, 32))
CFG = dict(
    ShopA=dict(awn=["#C9604A", "#F1E8D4"], noren="noren_shoku", flags=("flag_tea", "flag_hana"), room="diner", rows=[("food", .0), ("food", .42), ("cans", .84)], props=props_A, snow=snow_A),
    ShopC=dict(awn=["#6E8F62", "#F1ECD9"], noren="noren_tea", flags=("flag_tea", "flag_tea"), room="tea", rows=[("tea_bowls", .0), ("tins", .34), ("tins", .74)], props=props_C, frame="#5A4636", snow=lambda a: (snowtop(a, 5.88, 6.36, -.50, -.10, .90, .09, 31, .3), snowtop(a, 2.36, 4.48, -.74, -.40, .14, .06, 32))),
    ShopD=dict(awn=["#40566E", "#E9E2CF"], noren="noren_fuji", flags=("flag_tea2", "flag_hana"), room="rice", rows=[("bins", .0), ("sacks", .40), ("boxes", .92)], props=props_D, frame="#5A4030", timber="#5E4634", snow=lambda a: (snowtop(a, 5.33, 5.91, -.58, -.28, .68, .09, 31, .3), snowtop(a, 2.36, 4.48, -.74, -.40, .14, .06, 32))),
    ShopB=dict(awn=["#5F9490", "#EFE8D6"], face="ashlar", lowface="copper", side="plaster", emblem="mount", upcell=("drape", "lace"), room="shop", flag="flag_tea", rows=([("bottles", .0), ("boxes", .42), ("cans", .84), ("cans", 1.10), ("boxes", 1.36)], [("ceramic", .0), ("boxes", .42), ("cans", .84), ("bottles", 1.20)]), props=props_B, snow=snow_goods),
    ShopE=dict(awn=["#D98A92", "#F6EDE2"], face="stucco", lowface="tile", side="clap", emblem="flower", upcell=("lace", "plant"), room="flower", flag="flag_hana", rows=([("vases", .0), ("ceramic", .62), ("vases", 1.02)], [("vases", .0), ("ceramic", .62), ("vases", 1.02)]), props=props_E, railtray=True, hood="#B9A09A", sash="#F0E6DA", snow=snow_goods),
    ShopF=dict(awn=["#C9943E", "#F2E8CF"], face="timber", lowface="clap", side="plank", emblem="book", noren="noren_fuji", upcell=("warm", "blind"), room="book", flag="flag_tea", rows=([("covers", .0), ("books", .42), ("covers", .80), ("books", 1.20), ("books", 1.56)], [("covers", .0), ("books", .42), ("covers", .80), ("books", 1.20), ("books", 1.56)]), props=props_F, sash="#6B5138", hood="#8E7A5E", rail="#4B4A4B", snow=snow_goods),
    ShopG=dict(awn=["#D8743F", "#F5EAD3"], face="copper", lowface="tile", side="tin", emblem="bowl", emcol="#D8743F", noren="noren_shoku", upcell=("sage", "warm"), room="diner", flag="flag_shoku", rows=([("food", .0), ("food", .50), ("bottles", 1.02)], [("food", .0), ("ceramic", .50), ("bottles", 1.02)]), props=props_G, sash="#6E8480", hood="#7FA097", snow=snow_goods),
)


def jshops_hd(coll, only=None):
    for i, (n, (d, c, seed, swap, base)) in enumerate(shop_list().items()):
        if (only and n not in only) or n not in CFG:
            continue
        cfg, pos, w = {**CFG[n], "swap": swap}, (i * 11.0, 0, 0), T.warper(seed, .007, .045)
        body, snow = (gable_shop, gable_shop_snow) if base == "ShopA" else (front_shop, front_shop_snow)
        a = Asm(n, 1200 + 17 * i)
        body(a, i, d, c, cfg)
        a.done(coll, pos, w, occ=.85)
        b = Asm(n + "_snow", 1300 + 17 * i)
        snow(b, i, d, cfg)
        b.done(coll, pos, w, occ=0)
        cloth = noren_ob(coll, n, a, pos, w, 1400 + 17 * i) if cfg.get("noren") else 0
        print("  %-8s 三角 %6d   雪 %5d   暖帘 %4d" % (n, a.tris, b.tris, cloth), flush=True)


VIEWS = dict(a=((-6.5, -13.5, 3.4), (0, 0, None), 35), n=((.9, -8.2, 1.65), (.2, -3.8, 1.75), 26), b=((9, 11, 6.4), (0, 0, None), 35), l=((-8.6, -6.6, 1.7), (-2.9, -1.6, 1.8), 30), r=((8.4, -6.4, 1.7), (2.9, -1.8, 1.8), 30),
             w=((4.4, -6.6, 1.6), (2.1, -3.9, 1.45), 34), t=((-3.4, -7.6, 1.6), (-1.6, -3.9, 1.6), 32), u=((-1.0, -6.0, 1.5), (.6, -3.8, 3.3), 26), s=((-6.5, -13.5, 5.4), (0, 0, None), 35), h=((-2.6, -10.2, 4.0), (.2, -4.4, 5.3), 34), d=((-1.2, -7.4, 1.5), (-1.6, -4.6, 1.15), 34), e=((4.2, -7.6, 1.5), (2.4, -4.6, 1.1), 34),
             z=((7, -9, 15), (0, 1, 5.5), 35), y=((-8, 10.5, 1.8), (-1.0, 3, 3.0), 30))


def look(out, coll, names, views):
    for m in bpy.data.materials:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    obs = [q for q in coll.objects if q.type == "MESH"]
    home = {q.name: tuple(q.location) for q in obs}
    for n in names:
        me, sn, no = (bpy.data.objects.get(q) for q in (n, n + "_snow", "NOREN_" + n))
        for v in views:
            for q in obs:
                q.hide_render = not (q is me or q is no or (v == "s" and q is sn))
            for q in (me, sn):
                if q:
                    q.location = (0, 0, 0)
            if no:
                no.location = (no["ox"], no["oy"], no["oz"])
            hh = max(p[2] for p in me.bound_box)
            hh = 6.2 if 5 < hh < 7 else 7.9 if 7 < hh < 9 else hh
            eye, to, lens = VIEWS.get(v, VIEWS["a"])
            if n in STREET:                                                                    # 街道件：按大小自动退到合适的距离
                lo, hi = np.array(me.bound_box).min(0), np.array(me.bound_box).max(0)
                c, sz = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
                dv = dict(a=(-.62, -1, .42), b=(.75, .85, .62), n=(.35, -1, .10), s=(-.62, -1, .55)).get(v, (-.62, -1, .42))
                eye, to, lens = tuple(c + unit(A3(*dv)) * sz * 1.55), tuple(c), 42
            K.shoot("%s/%s_%s.png" % (out, n, v), eye, (to[0], to[1], hh * .42 if to[2] is None else to[2]), lens, (1300, 1000), 24)
        for q in (me, sn, no):
            if q:
                q.location = home[q.name]


def main():
    global M
    if os.environ.get("M8_TALLY"):
        for k, v in list(globals().items()):
            if callable(v) and getattr(v, "__module__", "") == __name__ and getattr(v, "__code__", None) and v.__code__.co_varnames[:1] == ("a",) and k not in ("tallied", "lerp", "mixc"):
                globals()[k] = tallied(v)
        for o, ks in ((T, ("beam", "bush", "cloth", "bar")), (R, ("bottle", "blades", "frame", "bowl", "teapot")), (R.Asm, ("B", "b", "slab", "tube", "turn", "puff"))):
            for k in ks:
                setattr(o, k, tallied(getattr(o, k)))
    only, out, views = [q for q in os.environ.get("M8_ONLY", "").split(",") if q], SHOOT, os.environ.get("M8_VIEW", "a,n").split(",")
    build = dict(jshops_hd=jshops_hd, jstreet_hd=jstreet_hd)
    for n in [q for q in K.argv() if not q.startswith("-")] or list(build):
        K.stage(floor="#6BAC27" if out else None)
        for m in [m for m in bpy.data.materials if m.name.startswith("MAT_M8_S")]:
            bpy.data.materials.remove(m)
        M = T.M = Mats()
        coll = K.ensure_coll("AST_M8_" + n)
        print("【%s】" % n, flush=True)
        build[n](coll, only)
        if not only:
            with tempfile.TemporaryDirectory(dir=os.path.dirname(X.OUT)) as tmp:               # 先写到旁边再换上，页面不会读到半截
                X.export(n, coll, tmp)
                for e in (".bin", ".json"):
                    os.replace(os.path.join(tmp, n + e), os.path.join(X.OUT, n + e))
        if TALLY:
            print("  ".join("%s %d" % q for q in sorted(TALLY.items(), key=lambda q: -q[1])), flush=True)
        if out:
            look(out, coll, [q.name for q in coll.objects if q.type == "MESH" and not q.name.endswith("_snow") and not q.name.startswith(("COL_", "NOREN_"))], views)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
