"""《风过青湾》M8 山脚城镇的近景精细版民宅与楼房 jtown_hd：HouseA HouseB HouseC HouseD Flat5 Flat8 Depot Barnlet，各带一份 <名>_snow 雪盖。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m8_house.py -- jtown_hd
调试：M8_ONLY=HouseA,Flat5 只建这几件（不导出）；M8_SHOOT=<目录> 顺手出检查图；M4_REPAINT=<贴图名> 重画某张贴图。

骨架与 m5_town 的现有版一致：同一份尺寸表 DIM、色表 PAL、落位 PLACE、整体微歪 house_warp，门窗洞一个不挪，两级切换不跳，室内窗洞也对得上。
这里只把每个部件换成真做法：瓦一片片、板一条条、窗有框有帘、墙有雨痕裂缝补丁，再添上有人住的东西。
墙面局部坐标：x 沿墙、z 向上、-y 朝墙外；窗洞里的东西不深过 0.10 米（再往里是室内模块的墙）。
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
_bake = None
spec.loader.exec_module(R)
T, K, X, PG = R.T, R.K, R.X, R.PG

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE = "TEX_M8_House_"
SIDES = (-1, 1)
SHOT = os.environ.get("M8_SHOOT", "")
at, fill, lay, ln, dot, write, shades = R.at, R.fill, R.lay, R.ln, R.dot, R.write, R.shades

T.GLYPH.update({
    "田": [[(.14, .90), (.14, .08)], [(.14, .90), (.86, .90), (.86, .08)], [(.50, .90), (.50, .12)], [(.14, .50), (.86, .50)], [(.14, .12), (.86, .12)]],
    "中": [[(.14, .74), (.14, .34)], [(.14, .74), (.86, .74), (.86, .34)], [(.14, .38), (.86, .38)], [(.50, .98), (.50, .02)]],
    "川": [[(.20, .92), (.18, .40), (.06, .08)], [(.50, .88), (.50, .18)], [(.82, .94), (.82, .04)]],
    "小": [[(.50, .96), (.50, .08), (.36, .16)], [(.28, .66), (.10, .28)], [(.72, .66), (.92, .28)]],
    "林": [[(.04, .70), (.46, .70)], [(.26, .96), (.26, .04)], [(.25, .66), (.04, .26)], [(.28, .60), (.44, .40)], [(.54, .70), (.98, .70)], [(.76, .96), (.76, .04)], [(.74, .66), (.52, .22)], [(.78, .66), (.98, .22)]],
    "木": [[(.08, .68), (.92, .68)], [(.50, .96), (.50, .04)], [(.48, .66), (.28, .34), (.05, .14)], [(.52, .66), (.72, .34), (.95, .14)]],
    "下": [[(.06, .88), (.94, .88)], [(.48, .88), (.48, .04)], [(.52, .62), (.78, .42)]],
    "三": [[(.14, .86), (.86, .86)], [(.20, .50), (.80, .50)], [(.06, .10), (.94, .10)]],
    "二": [[(.18, .78), (.82, .78)], [(.06, .14), (.94, .14)]],
    "町": [[(.06, .84), (.06, .26)], [(.06, .84), (.46, .84), (.46, .26)], [(.26, .84), (.26, .30)], [(.06, .56), (.46, .56)], [(.06, .30), (.46, .30)], [(.52, .82), (.98, .82)], [(.76, .82), (.76, .06), (.62, .12)]],
})


# ============================================================================ 贴图：瓦、砖、铁皮、窗与小件图集
def tex_kawara():
    """熏银瓦的面：一格 1.2 m，笔顺着坡（v）走。大块青灰软晕、宽窄枯笔、顺坡的银亮细笔、暗缝，零星白霉和苔点。"""
    def paint():
        p, up = K.Painter(PRE + "Kawara", 1024, 1.2, "#A3A8AC", seed=811), pi / 2
        t = ["#ABB0B4", "#A3A8AC", "#999FA5", "#A8AAA8", "#9DA5AD", "#B0B2B0"]
        p.strokes(110, (.35, .9), (.12, .34), t, ang=(up, .25), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(340, (.14, .42), (.030, .085), t, ang=(up, .07), brush="dry", grain=.07, jit=.018, brk=(.08, .92))
        p.strokes(260, (.08, .24), (.012, .032), t + ["#BBC0C2", "#8E959C"], ang=(up, .10), brush="dry", grain=.09, jit=.02, brk=(.05, .95))
        p.strokes(70, (.06, .20), (.006, .013), ["#D2D7D8", "#C6CCCE"], ang=(up, .05), brush="leaf", brk=(.8, 1))
        p.strokes(60, (.05, .18), (.0035, .007), ["#7D858D", "#878D92"], ang=(up, .12), brush="line", brk=(0, .2))
        p.strokes(46, (.018, .050), (.012, .028), ["#BFC1B2", "#8C9288", "#C8C7B8"], ang=(0, 2), brush="dab", brk=(.2, .8))
        p.strokes(110, (.006, .016), (.005, .011), ["#7F878D", "#C9CCC6"], ang=(0, 2), brush="dab", brk=(0, .9))
        return p.render()
    return K.tex(PRE + "Kawara", paint)


BRICK = (.240, .068)                                                                          # 二丁挂外墙砖：长、高（含缝）


def tex_brick():
    """二丁挂外墙砖：一格 1.92 × 1.904 m，8 × 28 块错缝。每块自己一个色，块内两三笔，上沿一丝亮、下沿一丝暗，缝里几道渗水白碱。"""
    def paint():
        nx, nz, (w, h) = 8, 28, BRICK
        W, H = nx * w, nz * h
        p, r = K.Painter(PRE + "Brick", (1024, 1016), (W, H), "#A79F94", seed=812), np.random.default_rng(812)
        p.strokes(120, (.10, .5), (.02, .06), ["#ADA59A", "#A0988D", "#B3AB9F"], ang=(0, .05), brush="dry", grain=.05, brk=(.1, .5))
        pal = [K.srgb(c) for c in ("#D9D2C6", "#D2CABD", "#DED8CC", "#CCC3B5", "#D6CDBE", "#C6BCAE", "#E2DCD0", "#D3CCC4")]
        i, j = [q.ravel() for q in np.meshgrid(np.arange(nx), np.arange(nz))]
        n = len(i)
        x, y = ((i + .5 + .5 * (j % 2)) * w) % W, (j + .5) * h
        c = np.array(pal)[r.integers(0, len(pal), n)] * r.normal(1, .022, (n, 1))
        c[r.random(n) < .035] *= .86
        xy = np.stack([x, y], 1)
        f = lambda k: np.clip(c * k, 0, 1)
        p.strokes(n, (w * .955, w * .965), (h * .86, h * .90), rgb=f(.96), xy=xy, ang=(0, .002), brush="flat", grain=.03, jit=.004, brk=(.3, .6))
        p.strokes(n, (w * .5, w * .86), (h * .34, h * .60), rgb=f(1.02), xy=xy + r.normal(0, 1, (n, 2)) * [w * .06, h * .08], ang=(0, .02), brush="dry", grain=.08, brk=(.1, .9))
        p.strokes(n, (w * .2, w * .5), (h * .16, h * .30), rgb=f(.93), xy=xy + r.normal(0, 1, (n, 2)) * [w * .16, h * .14], ang=(0, .06), brush="dry", grain=.08, brk=(.05, .5))
        p.strokes(n, (w * .84, w * .94), (h * .07, h * .11), rgb=f(1.10), xy=xy + [0, h * .36], ang=(0, .004), brush="leaf", grain=.03, brk=(.75, 1))
        p.strokes(n, (w * .88, w * .96), (h * .08, h * .12), rgb=f(.80), xy=xy - [0, h * .38], ang=(0, .004), brush="flat", grain=.03, brk=(0, .2))
        p.strokes(26, (.10, .34), (.010, .026), ["#E6E2D8", "#C4BAAB"], ang=(pi / 2, .02), brush="dry", grain=.08, brk=(.2, .8))
        return p.render()
    return K.tex(PRE + "Brick", paint)


def tex_sheet():
    """旧铁皮漆面：一格 1.6 m，笔顺着 v。粉化的漆软晕、竖向雨水冲痕、几处起皮露出锈，钉眼往下淌一线锈。底色近中性，漆色由顶点色乘。"""
    def paint():
        p, r, up = K.Painter(PRE + "Sheet", 1024, 1.6, "#CBC8C0", seed=813), np.random.default_rng(813), pi / 2
        t = ["#D1CEC6", "#CBC8C0", "#C3C0B8", "#CECABF", "#C8C7C3"]
        p.strokes(90, (.5, 1.2), (.15, .45), t, ang=(up, .2), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(300, (.20, .70), (.020, .070), t, ang=(up, .025), brush="dry", grain=.06, jit=.014, brk=(.1, .9))
        p.strokes(110, (.12, .50), (.006, .018), ["#DDDAD2", "#B4B0A7", "#D8D4CA"], ang=(up, .02), brush="dry", grain=.06, brk=(.05, .95))
        p.strokes(50, (.10, .40), (.003, .006), ["#A6A299", "#E6E3DB"], ang=(up, .02), brush="line", brk=(0, 1))
        for q in np.stack([(np.arange(9) % 3 + r.uniform(.1, .9, 9)) * 1.6 / 3, (np.arange(9) // 3 + r.uniform(.1, .9, 9)) * 1.6 / 3], 1):      # 一摊摊锈：外圈化开，当中一粒粒聚着，往下淌几线
            s_ = r.uniform(.018, .060)
            p.strokes(3, (s_ * 1.6, s_ * 2.6), (s_ * 1.0, s_ * 1.8), ["#C7AE98", "#C4A992"], xy=q + r.normal(0, s_ * .25, (3, 2)), ang=(0, 2), brush="wash", alpha=.75, brk=(.3, .6))
            m = int(r.integers(14, 34))
            p.strokes(m, (s_ * .16, s_ * .50), (s_ * .12, s_ * .34), ["#B08A6C", "#A67B59", "#BA9878", "#97694A"], xy=q + r.normal(0, 1, (m, 2)) * s_ * .42, ang=(0, 2), brush="dab", brk=(.05, .6))
            m = int(r.integers(2, 5))
            for g in range(m):
                L = r.uniform(.05, .26)
                p.strokes(1, (L, L), (.004, .010), ["#B89478", "#C4A68C", "#AD8566"], xy=q + [[r.normal(0, s_ * .5), -L * .5]], ang=(up, .01), brush="leaf", flip=False, brk=(.3, .6))
        p.strokes(70, (.006, .016), (.005, .011), ["#9A7458", "#8F8A80"], ang=(0, 2), brush="dab", brk=(0, .4))
        return p.render()
    return K.tex(PRE + "Sheet", paint)


# ---------------------------------------------------------------------------- 图集 2048：窗里的样子、窗帘布、门牌和仪表。每张画布高恒为 1
CELLS, ATLAS, PAGE = {}, {}, 2048


def cell(name, w, h, base, wrap=False):
    def deco(fn):
        CELLS[name] = (w, h, base, wrap, fn)
        return fn
    return deco


def dim(cols, k=.62, tint=(.86, 1.0, 1.06)):
    """屋里的东西隔着玻璃看：压暗、偏青。"""
    return [np.clip(K.srgb(c) * k * A3(*tint), 0, 1) for c in ([cols] if isinstance(cols, str) else cols)]


def dusk(p, r, W, cols=("#3A4F55", "#33474E", "#425A5E", "#2F4148"), floor="#3E3C36", h=.20):
    """屋里的底：深青的墙、暖一点的地、上面压一道暗。"""
    fill(p, 0, 0, W, 1, list(cols), n=7, over=1.1, dens=1.4)
    p.strokes(26, (.3, .7), (.12, .34), list(cols), ang=(.4, .5), brush="wash", alpha=.7, brk=(.2, .8), xy=np.stack([r.uniform(0, W, 26), r.uniform(.2, 1, 26)], 1))
    fill(p, 0, 0, W, h, [floor, "#46433B", "#38362F"], n=3, over=1.1)
    ln(p, 0, h, W, h, .012, "#5A5A50")
    fill(p, 0, .93, W, 1, ["#27373D", "#2B3C42"], n=2, over=1.1)


def sheen(p, r, W, k=4, a=1.02, cols=("#7FA5AC", "#92B6BA", "#6F959E"), lo=.10, big=2):
    """玻璃上的天光：宽的淡、窄的亮，全是一个斜度。"""
    for i in range(big):
        x, y, w = r.uniform(.15, .85) * W, r.uniform(.35, .75), r.uniform(.07, .14)
        p.strokes(2, (.6, 1.0), (w * .8, w * 1.2), None, rgb=[K.srgb("#7C9EA5")] * 2, xy=[(x + q * w * .5, y + q * .03) for q in (-1, 1)], ang=(a, .01), brush="wash", alpha=.30, grain=.03, brk=(.6, .9))
        p.strokes(3, (.3, .6), (w * .10, w * .22), None, rgb=[K.srgb("#64868E")] * 3, xy=[(x + q * w * .6, y + q * .06) for q in (-1, .2, 1)], ang=(a, .01), brush="dry", grain=.10, brk=(.6, .9))
    for i in range(k):
        p.strokes(1, (.16, .42), (.010, .026), None, rgb=[K.srgb(cols[i % len(cols)])], xy=[(r.uniform(.12, .88) * W, r.uniform(lo, .85))], ang=(a, .01), brush="flat", grain=.04, brk=(.8, 1))


def shelfy(p, r, x0, x1, y, h, pal, k=.62, w=(.022, .045)):
    """一格架子上的瓶罐书本。"""
    ln(p, x0, y, x1, y, .014, dim("#8A6A4C", .7)[0])
    x = x0 + .01
    while x < x1 - .02:
        ww, hh = r.uniform(*w), h * r.uniform(.5, .92)
        at(p, [(x + ww / 2, y + hh / 2 + .006)], hh, ww * .92, dim(pal[int(r.integers(len(pal)))], k)[0], pi / 2, da=.0)
        at(p, [(x + ww * .3, y + hh * .6)], hh * .5, ww * .18, dim(pal[int(r.integers(len(pal)))], k * 1.25)[0], pi / 2, "leaf", da=.0)
        x += ww * r.uniform(1.02, 1.7)


JAR = ["#C9583F", "#E3B24C", "#5C8F86", "#E8DFC8", "#7E9C5A", "#D98C5F", "#54788C", "#F0E6D0"]


@cell("living", 512, 512, "#34474E")
def _(p, r, W):
    dusk(p, r, W)
    fill(p, .06, .48, .40, .84, dim(["#8A6A4C", "#7C5E44"], .55), n=3, over=1.0)             # 书架
    shelfy(p, r, .07, .39, .50, .14, JAR, .60, (.018, .034))
    shelfy(p, r, .07, .39, .67, .13, JAR, .60, (.018, .034))
    fill(p, .54, .56, .78, .78, dim(["#EDE3CC"], .74), n=2, over=1.0)                          # 墙上一幅山
    R.fuji(p, r, .66, .59, .20, .13, "#4E6B78", "#C9D2CC", n=10)
    for a, b, c, d in ((.54, .56, .78, .56), (.54, .78, .78, .78), (.54, .56, .54, .78), (.78, .56, .78, .78)):
        ln(p, a, b, c, d, .012, dim("#6B4E38", .6)[0])
    fill(p, .40, .10, .96, .30, dim(["#B07A5A", "#A06C50"], .62), n=3, over=1.02)              # 沙发
    fill(p, .40, .28, .96, .40, dim(["#B98464", "#A9745A"], .66), n=2, over=1.02)
    at(p, [(.54, .31), (.82, .30)], .13, .10, dim(["#E9D9B4", "#7FA09A"], .78), .2, "dab")
    ln(p, .50, 1, .50, .90, .006, "#1F2B30")                                                   # 吊灯
    at(p, [(.50, .875)], .20, .050, dim("#F2E2B8", .92)[0], 0, "dab")
    at(p, [(.50, .855)], .13, .026, "#F4E7C2", 0, "dab", brk=(.8, 1))
    sheen(p, r, W, 4)


@cell("kitchen", 512, 512, "#3A4C4E")
def _(p, r, W):
    dusk(p, r, W, ("#48605F", "#415757", "#52696A", "#3A4F50"), "#4A4A42", .10)
    for y in (.44, .66):
        shelfy(p, r, .05, .56, y, .17, JAR, .72, (.030, .055))
    fill(p, .64, .56, .95, .80, dim(["#C9CFC9", "#BAC1BC"], .62), n=3, over=1.0)               # 抽油烟机
    fill(p, .72, .80, .87, .97, dim(["#C9CFC9"], .56), n=2, over=1.0)
    ln(p, .10, .36, .60, .36, .008, "#2A3638")
    for i, (x, s) in enumerate(((.16, .10), (.30, .08), (.43, .11), (.54, .07))):                 # 挂着的锅铲
        ln(p, x, .36, x, .30, .008, "#2A3638")
        dot(p, x, .30 - s * .5, s, dim(["#C97A4A", "#9FA8A6", "#D9A05A", "#7C8A8A"][i], .74)[0])
        dot(p, x - .008, .30 - s * .46, s * .62, dim(["#C97A4A", "#9FA8A6", "#D9A05A", "#7C8A8A"][i], .92)[0])
    fill(p, 0, 0, W, .17, dim(["#D9D3C2", "#CEC7B5"], .62), n=2, over=1.02)
    at(p, [(.78, .24)], .15, .13, dim("#D8694A", .75)[0], 0, "dab")                             # 水壶
    R.ring(p, .78, .32, .045, .055, dim("#5A4A40", .6)[0], 16)
    ln(p, .28, 1, .28, .93, .006, "#1F2B30")
    at(p, [(.28, .915)], .22, .036, "#F2E9CC", 0, "dab", brk=(.8, 1))
    sheen(p, r, W, 3)


@cell("tatami", 512, 512, "#4A5450")
def _(p, r, W):
    dusk(p, r, W, ("#5C6458", "#545C52", "#666C5C", "#4C554E"), "#5C6248", .16)
    fill(p, .05, .16, .42, .62, dim(["#8A5C3C", "#7A5034", "#96663F"], .60), n=4, over=1.0)      # 桐木柜
    for y in (.27, .38, .50):
        ln(p, .05, y, .42, y, .008, "#2B241E")
        for x in (.14, .33):
            dot(p, x, y - .05, .022, dim("#C9A256", .8)[0])
    at(p, [(.24, .68)], .12, .10, dim("#D98C5F", .8)[0], 0, "dab")                                # 柜上的达摩和花瓶
    at(p, [(.34, .69)], .05, .13, dim("#A9C4C4", .8)[0], pi / 2, "dab")
    at(p, [(.34 + r.normal(0, .03), .78 + r.uniform(-.02, .06)) for _ in range(12)], .05, .022, dim(["#E9A9B4", "#7E9C5A"], .9), 1.2, "leaf", da=.8)
    fill(p, .58, .14, .74, .40, ["#EFDDB0", "#F4E6C0"], n=3, horiz=False, over=1.0)               # 纸灯
    for x in (.58, .66, .74):
        ln(p, x, .13, x, .41, .010, "#4A3A2C")
    fill(p, .62, .58, .86, .90, dim(["#EDE3CC", "#E5DAC0"], .74), n=3, over=1.0)                   # 挂轴
    at(p, [(.74, .74)], .20, .05, dim("#5A6A66", .7)[0], .6, "leaf")
    at(p, [(.74, .80)], .09, .08, dim("#C9583F", .8)[0], 0, "dab")
    sheen(p, r, W, 3)


@cell("kids", 512, 512, "#46585C")
def _(p, r, W):
    dusk(p, r, W, ("#53686A", "#4A5F62", "#5F7472", "#43565A"), "#5A5244", .14)
    fill(p, .08, .56, .52, .88, dim(["#A9CFDA", "#9CC4D0"], .72), n=3, over=1.0)                    # 地图
    at(p, [(.16 + r.uniform(0, .3), .62 + r.uniform(0, .2)) for _ in range(12)], .10, .07, dim(["#C9D08E", "#E3C27C", "#D99A78"], .78), 0, "dab", da=1)
    shelfy(p, r, .56, .96, .60, .15, JAR, .82, (.024, .045))
    fill(p, .04, .12, .60, .34, dim(["#C9A070", "#BA9264"], .70), n=3, over=1.0)                     # 书桌、地球仪、台灯
    dot(p, .18, .45, .15, dim("#5B93B0", .82)[0])
    at(p, [(.17, .47), (.21, .43)], .06, .045, dim("#A9BE74", .85)[0], .5, "dab")
    ln(p, .40, .35, .46, .50, .012, dim("#D8694A", .8)[0])
    at(p, [(.42, .52)], .12, .06, dim("#D8694A", .85)[0], -.4, "dab")
    dot(p, .76, .26, .20, dim("#C99A6A", .82)[0])                                                    # 玩具熊
    for x in (.69, .83):
        dot(p, x, .36, .07, dim("#C99A6A", .82)[0])
    dot(p, .76, .24, .09, dim("#EBD6B0", .85)[0], .8)
    sheen(p, r, W, 3)


@cell("sky", 512, 512, "#3F5F6B")
def _(p, r, W):
    dusk(p, r, W, ("#42616C", "#3A5762", "#4E6F78", "#35505B"), "#33474E", .10)
    fill(p, 0, .34, W, 1, ["#5F8C9B", "#6D9BA8", "#547F8F"], n=7, over=1.1)                          # 玻璃里映着天、云和对面的树
    for x, y, L in ((.30, .80, .5), (.72, .66, .46), (.16, .58, .3)):
        R.cloudband(p, r, x - L / 2, x + L / 2, y, .055, "#C9DBD9", 6)
        R.cloudband(p, r, x - L / 2, x + L / 2, y - .035, .035, "#9FBCC0", 4)
    at(p, np.stack([r.uniform(0, W, 40), .34 + r.normal(0, .045, 40)], 1), .16, .10, ["#41625A", "#38564F", "#4C6E60"], 0, "dab", da=1)
    sheen(p, r, W, 4, cols=("#B4D0D0", "#A2C3C6", "#CFE2DE"), big=1)


@cell("office", 512, 512, "#3E5054")
def _(p, r, W):
    dusk(p, r, W, ("#4A5E62", "#42565A", "#546A6C", "#3B4E52"), "#46463E", .12)
    for y in (.90, .80):
        for x in (.20, .52, .84):
            at(p, [(x, y)], .24 - (.9 - y) * .4, .022, "#EEF2E4", 0, da=0.0, brk=(.8, 1))
    for x in (.06, .28, .50):
        fill(p, x, .12, x + .18, .60, dim(["#9AA5A2", "#8E9A98"], .62), n=3, over=1.0)
        for y in (.24, .36, .48):
            shelfy(p, r, x + .01, x + .17, y, .09, ["#C9A87C", "#B9986E", "#D8C8A4", "#7F9698"], .72, (.03, .06))
    fill(p, .74, .12, .98, .34, dim(["#C2A070", "#B39264"], .7), n=2, over=1.0)
    fill(p, .78, .35, .92, .52, dim(["#5B6B70"], .7), n=2, over=1.0)
    sheen(p, r, W, 4)


@cell("stair", 512, 512, "#9DB4B4")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#A5BABA", "#98B0B1", "#B0C3C0"], n=8, over=1.1)
    for i in range(9):
        fill(p, .06 + i * .10, 0, .17 + i * .10, .08 + i * .085, ["#7F9899", "#88A1A1"], n=2, over=1.0)
        ln(p, .05 + i * .10, .085 + i * .085, .18 + i * .10, .085 + i * .085, .014, "#C4D3CF")
    ln(p, .02, .36, .92, 1.10, .018, "#6B8688")
    for i in range(8):
        ln(p, .06 + i * .11, .08 + i * .085, .06 + i * .11, .38 + i * .09, .008, "#6B8688")
    for x in np.arange(.125, 1, .125):                                                               # 夹丝玻璃的铁丝
        ln(p, x, 0, x, 1, .004, "#7F9A9B", "line")
        ln(p, 0, x, W, x, .004, "#7F9A9B", "line")
    sheen(p, r, W, 4, cols=("#D3E2DE", "#C6D9D6"), big=1)


@cell("frost", 512, 512, "#B4C9C7")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#B7CCC9", "#AEC4C3", "#C1D3CE", "#B3C8C4"], n=9, horiz=False, over=1.1, dens=2)
    for x, h, w, c in ((.16, .30, .09, "#E6B7A8"), (.28, .22, .08, "#9CC2D0"), (.38, .34, .08, "#EFE3BE"), (.62, .18, .15, "#A8C496"), (.82, .28, .07, "#D9A7B8")):    # 浴室里的瓶瓶罐罐，隔着磨砂只剩一团影
        for k, f in ((1.35, .5), (1.0, .8)):
            at(p, [(x, h * .52)], h * k, w * k * 1.2, K.srgb(c) * f + K.srgb("#B4C9C7") * (1 - f), pi / 2, "wash" if k > 1.2 else "dry", grain=.02)
    p.strokes(90, (.06, .22), (.008, .020), ["#C9DAD5", "#A6BDBC", "#D3E1DC"], ang=(pi / 2, .03), brush="dry", grain=.05, brk=(.2, .9))
    p.strokes(260, (.008, .018), (.006, .012), ["#CCDCD8", "#A4BBBB"], ang=(0, 2), brush="dab", brk=(.1, .9))
    ln(p, 0, .03, W, .03, .05, "#9DB4B3", "dry")


@cell("shoji", 512, 512, "#E9E3D0")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#EAE4D2", "#E4DDC9", "#EFEADB"], n=8, over=1.1, dens=2)
    p.strokes(150, (.05, .20), (.002, .004), ["#D9D0BA", "#F8F5EA"], ang=(.3, 1.2), brush="line", brk=(.1, .9))
    fill(p, .515, .425, .735, .570, ["#F6F2E6"], n=2, over=1.0)                                       # 新糊的一格
    R.petals(p, r, .16, .74, .11, "#F4E4DE", "#E9C9C0")                                                # 破洞上贴一朵纸花
    R.petals(p, r, .20, .66, .07, "#F7EFE2", "#E9C9C0")
    for x in (.02, .26, .74, .98):
        ln(p, x, -.03, x, 1.03, .016, "#96744F")
        ln(p, x + .006, -.03, x + .006, 1.03, .004, "#B8976E", "line")
    for x in (.485, .515):
        ln(p, x, -.03, x, 1.03, .026, "#8A6845")
    for y in (.02, .145, .285, .425, .570, .710, .850, .98):
        ln(p, -.03, y, W + .03, y, .013, "#9A7852")
        ln(p, -.03, y - .010, W + .03, y - .010, .005, "#C9BFA6", "line")
    fill(p, 0, 0, W, .03, ["#7F5F40"], n=1)


@cell("mesh", 512, 512, "#4C5E60")
def _(p, r, W):
    dusk(p, r, W, ("#55696A", "#4E6263", "#5E7271", "#485B5D"), "#4C4C44", .16)
    shelfy(p, r, .10, .52, .50, .15, JAR, .66, (.03, .05))
    fill(p, .60, .10, .92, .46, dim(["#A9745A", "#B98464"], .62), n=3, over=1.0)
    for x in np.arange(0, 1, .0125):                                                                    # 细纱网
        ln(p, x, 0, x, 1, .0030, "#71827F", "line")
        ln(p, 0, x, W, x, .0030, "#71827F", "line")
    p.strokes(16, (.2, .5), (.06, .16), ["#7E908C", "#6A7C7A"], ang=(1.0, .1), brush="wash", alpha=.35, brk=(.4, .8))


def fabric(name, cols, extra=None, lines=("#FFFFFF", .5)):
    """窗帘布：竖向软褶、织纹，extra 画花样。褶子由几何去做，这里只管布面。"""
    def fn(p, r, W):
        fill(p, 0, 0, W, 1, list(cols), n=6, horiz=False, over=1.2, dens=1.5)
        p.strokes(110, (.10, .40), (.006, .014), [K.srgb(c) * k for c in cols for k in (.93, 1.05)], ang=(pi / 2, .01), brush="line", brk=(.1, .9))
        if extra:
            extra(p, r, W)
        p.strokes(60, (.04, .14), (.0025, .0045), [K.srgb(c) * k for c in cols for k in (.86, 1.08)], ang=(0, .02), brush="line", brk=(.1, .9))
    CELLS[name] = (256, 256, cols[0], True, fn)


def _dots(cols, n=5, d=.07, both=True):
    def fn(p, r, W):
        for i in range(n):
            for j in range(n):
                R.petals(p, r, ((i + .5 * (j % 2) + .25) / n) % 1, (j + .5) / n, d * r.uniform(.85, 1.15), cols[(i + j) % len(cols)], "#F1D9A0")
                if both:
                    at(p, [(((i + .5 * (j % 2) + .72) / n) % 1, (j + .32) / n)], d * .8, d * .32, ["#8FA878", "#7E9A6C"], .8, "leaf", da=.6)
    return fn


fabric("c_lace", ("#E9ECE4", "#DEE3DC", "#F1F2EA"), lambda p, r, W: [R.ring(p, (i + .5 * (j % 2) + .3) / 4 % 1, (j + .5) / 4, .030, .040, "#CBD3CD", 14) for i in range(4) for j in range(4)])
fabric("c_beige", ("#E2D2AE", "#D9C79F", "#EADCBC"))
fabric("c_sage", ("#A9B892", "#9DAE86", "#B6C3A0"), lambda p, r, W: [ln(p, x, 0, x, 1, .02, "#C6D0B2") for x in (.125, .375, .625, .875)])
fabric("c_rose", ("#F0E2D2", "#EADACA", "#F5EADD"), _dots(["#D98A86", "#E0A39A"], 4, .13))
fabric("c_navy", ("#4F6C8A", "#476381", "#587692"), lambda p, r, W: [at(p, [(((i + .5 * (j % 2)) / 6 + .08) % 1, (j + .5) / 6)], .034, .034, "#DCE3E2", 0, "dab") for i in range(6) for j in range(6)])
fabric("c_amber", ("#DDB07C", "#D3A36E", "#E6BD8C"), lambda p, r, W: [ln(p, 0, y, 1, y, .012, "#EFD2A6") for y in (.1, .35, .6, .85)])


@cell("blind", 256, 256, "#D3D0C4")
def _(p, r, W):
    for i in range(14):
        y = (i + .5) / 14
        ln(p, 0, y, W, y, .066, ["#DEDBD0", "#D6D3C7", "#E3E0D6"][i % 3])
        ln(p, 0, y - .030, W, y - .030, .012, "#8E9390")
        ln(p, 0, y + .022, W, y + .022, .008, "#F2F0E7", "leaf")
    for x in (.2, .8):
        ln(p, x, 0, x, 1, .008, "#B4AF9F")


@cell("slats", 256, 256, "#D9D3C0")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#DDD7C6", "#D3CCB9", "#E3DECF"], n=6, horiz=False, over=1.1, dens=2)
    p.strokes(80, (.05, .2), (.003, .006), ["#C9C1AC", "#F3EFE2"], ang=(.3, 1.2), brush="line", brk=(.1, .9))


@cell("fan", 256, 256, "#8E9492")
def _(p, r, W):
    """空调外机的风扇罩：深洞、扇叶、一圈圈铁丝。"""
    fill(p, 0, 0, W, 1, ["#5B6163", "#555B5D"], n=5, over=1.1)
    dot(p, .5, .5, 1.02, "#3E4547")
    for a in (0.3, 0.3 + TAU / 3, 0.3 + 2 * TAU / 3):
        at(p, [(.5 + .20 * cos(a), .5 + .20 * sin(a))], .36, .22, "#666E70", a, "dab", da=0)
        at(p, [(.5 + .20 * cos(a + .2), .5 + .20 * sin(a + .2))], .30, .07, "#858D8D", a, "leaf", da=0)
    for q in (.13, .19, .25, .31, .37, .43, .485):
        R.ring(p, .5, .5, q - .006, q + .006, "#C6CAC4", 40)
    for a in np.arange(12) * TAU / 12:
        ln(p, .5 + .1 * cos(a), .5 + .1 * sin(a), .5 + .485 * cos(a), .5 + .485 * sin(a), .008, "#AFB4AF")
    dot(p, .5, .5, .20, "#D3D5CE")
    dot(p, .5, .5, .10, "#A9AEAB")


@cell("meter", 128, 128, "#DDDCD2")
def _(p, r, W):
    dot(p, .5, .5, 1.0, "#6F7C80")
    dot(p, .5, .5, .90, "#EDECE2")
    fill(p, .22, .56, .78, .74, ["#2E3436"], n=1, over=1.0)
    for i in range(5):
        write(p, r, str((3 * i + 2) % 10), .245 + i * .105, .585, .115, "#F1EFE4", w=.16)
    ln(p, .18, .36, .82, .36, .07, "#B9BDB8")
    ln(p, .44, .36, .56, .36, .07, "#C0432F")
    ln(p, .24, .82, .44, .90, .03, "#FFFFFF", "leaf")


@cell("lcd", 128, 128, "#D9D8CF")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#DCDBD2", "#D3D2C8"], n=4, over=1.1)
    fill(p, .16, .52, .84, .80, ["#9FB09A"], n=2, over=1.0)
    for i in range(4):
        write(p, r, str((7 * i + 1) % 10), .22 + i * .15, .57, .17, "#38423C", w=.14)
    ln(p, .2, .34, .8, .34, .03, "#9A9A90")
    ln(p, .2, .24, .6, .24, .03, "#9A9A90")
    dot(p, .78, .2, .10, "#C0432F")


def _plate(name, text, base, ink, w=128, h=256, size=None, vert=True, rim=None):
    def fn(p, r, W):
        fill(p, 0, 0, W, 1, shades([base], (.96, 1.04), 3), n=5, horiz=not vert, over=1.15, dens=1.6)
        s = size or (min(W * .70, .86 / len(text) / 1.1) if vert else min(.62, .86 * W / len(text) / 1.1))
        n = len(text)
        if vert:
            write(p, r, text, W / 2 - s / 2, .5 + (n * s * 1.12) / 2 - s, s, ink, 1.12, True, .125)
        else:
            write(p, r, text, W / 2 - (n * s * 1.08) / 2, .5 - s / 2, s, ink, 1.08, False, .125)
        if rim:
            for a, b, c, d in ((.0, .02, W, .02), (0, .98, W, .98), (.02, 0, .02, 1), (W - .02, 0, W - .02, 1)):
                ln(p, a, b, c, d, .035, rim)
    CELLS[name] = (w, h, base, False, fn)


_plate("n_tanaka", "田中", "#C9A36E", "#2F2620")
_plate("n_yamamoto", "山本", "#E9E6DC", "#3A3A38")
_plate("n_kobayashi", "小林", "#8A5F40", "#F1E4C4")
_plate("n_nakagawa", "中川", "#5A5F60", "#F4F1E6")
_plate("street", "山下町三", "#3F6E9A", "#F6F4E8", 96, 384)
_plate("no5", "5", "#F0EADC", "#4F7F86", 128, 160)
_plate("digits", "0123456789", "#E9E6DC", "#4A4D4C", 640, 64, .84, False)


@cell("mail", 256, 128, "#B9BDB8")
def _(p, r, W):
    """集合信箱的一格一格：投信口、号码、几张露出来的传单。"""
    fill(p, 0, 0, W, 1, ["#BEC2BD", "#B3B7B2", "#C6C9C3"], n=4, over=1.1)
    for i in range(4):
        x = (i + .5) * .5
        for q in (x - .25, x + .25):
            ln(p, q, 0, q, 1, .018, "#7E8683")
        ln(p, x - .17, .70, x + .17, .70, .10, "#4B5251")
        ln(p, x - .17, .755, x + .17, .755, .018, "#DADDD6")
        write(p, r, "%d0%d" % (1 + i // 2, 1 + i), x - .12, .34, .10, "#4A4D4C", 1.0, w=.14)
        dot(p, x + .16, .22, .07, "#8E8B78")
        if i % 3 == 0:
            at(p, [(x - .04, .66)], .20, .15, ["#F2E9CC", "#E9C0B4"], .1)
    for y in (.012, .988):
        ln(p, 0, y, W, y, .03, "#7E8683")


@cell("board", 256, 192, "#8E6B4A")
def _(p, r, W):
    """告示板：通知、社区日历、寻猫启事。"""
    fill(p, 0, 0, W, 1, ["#6F9A7C", "#688F74"], n=6, over=1.1)
    for x, y, w, h, c in ((.22, .60, .30, .44, "#F6F1E4"), (.58, .66, .26, .34, "#F4E3B0"), (.60, .24, .30, .30, "#F1EEE6"), (1.02, .56, .40, .56, "#FBF8EE"), (.24, .20, .26, .22, "#E9C9C4")):
        fill(p, x - w / 2, y - h / 2, x + w / 2, y + h / 2, [c], n=2, over=1.0)
        for k in range(int(h / .055) - 2):
            ln(p, x - w * .38, y + h * .34 - k * .05, x + w * r.uniform(.05, .38), y + h * .34 - k * .05, .012, "#8A8A84")
        dot(p, x, y + h * .46, .03, "#C0432F")
    fill(p, .90, .50, 1.14, .72, ["#E9C08A"], n=2, over=1.0)
    dot(p, 1.02, .59, .13, "#6B5A4C")
    for s in SIDES:
        at(p, [(1.02 + s * .04, .665)], .05, .04, "#6B5A4C", pi / 2 + s * .3, "leaf")
    for a, b, c, d in ((0, .02, W, .02), (0, .98, W, .98), (.02, 0, .02, 1), (W - .02, 0, W - .02, 1)):
        ln(p, a, b, c, d, .05, "#7A5A3E")


@cell("bark", 128, 128, "#D9B98A")
def _(p, r, W):
    """木头的端面：年轮和一道裂。"""
    fill(p, 0, 0, W, 1, ["#C49C6C", "#B98F60"], n=4, over=1.2)
    dot(p, .5, .5, .98, "#7E5F44")
    dot(p, .5, .5, .86, "#D3AE7C")
    for q in (.12, .20, .28, .36):
        R.ring(p, .52, .5, q - .008, q + .008, "#B58A5A", 26)
    ln(p, .52, .5, .82, .66, .02, "#7E5A3C", "leaf")


@cell("v_hana", 144, 320, "#D9838A")
def _(p, r, W):
    """竖招牌：花。"""
    fill(p, 0, 0, W, 1, ["#D9838A", "#D37A82", "#E08E94"], n=5, horiz=False, over=1.2, dens=2)
    write(p, r, "花", W / 2 - .15, .56, .30, "#FBF4EA", w=.13)
    R.petals(p, r, W / 2, .28, .27, "#FBF4EA", "#F1C558")
    for y in (.02, .98):
        ln(p, 0, y, W, y, .03, "#F3D9CF")


@cell("v_shokudo", 144, 512, "#F4ECD8")
def _(p, r, W):
    """竖招牌：食堂，上头一碗热汤。"""
    fill(p, 0, 0, W, 1, ["#F4ECD8", "#EEE4CC", "#F8F1E0"], n=5, horiz=False, over=1.2, dens=2)
    write(p, r, "食堂", W / 2 - .10, .42, .20, "#B24A36", 1.22, True, .13)
    for k in range(6):
        at(p, [(W / 2, .795 - k * .014)], .19 * (1 - .10 * k - .02 * k * k), .020, "#B24A36", 0, da=0)
    ln(p, W / 2 - .05, .705, W / 2 + .05, .705, .014, "#B24A36")
    for x in (-.045, 0, .045):
        ln(p, W / 2 + x, .825, W / 2 + x + .012, .90, .012, "#D79A78", "leaf")
    for y in (.012, .988):
        ln(p, 0, y, W, y, .02, "#B24A36")


@cell("blank", 64, 64, "#FFFFFF")
def _(p, r, W):
    T.fill(p, 0, 0, W, 1, ["#FFFFFF", "#FBFBF9"], 5, over=1.3)


def pack():
    x = y = row = 0
    for n, (w, h, *_r) in sorted(CELLS.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
        if x + w > PAGE:
            x, y, row = 0, y + row, 0
        ATLAS[n] = (x, y, w, h)
        x, row = x + w, max(row, h)
    if y + row > PAGE:
        raise ValueError("图集放不下：%d" % (y + row))


pack()


def tex_atlas():
    def paint():
        pages = [np.ones((PAGE, PAGE, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = .5
        for i, (n, (x, y, w, h)) in enumerate(ATLAS.items()):
            _w, _h, base, wrap, fn = CELLS[n]
            for pg, a in zip(pages, R.painted("M8_" + n, (w, h), (w / h, 1.0), base, wrap, 820 + i, lambda p: fn(p, np.random.default_rng(80 + i), w / h))):
                pg[y:y + h, x:x + w] = a
        return R.store(PRE + "Atlas", pages)
    return K.tex(PRE + "Atlas", paint)


def cuv(cell_, st):
    """格内 0–1 坐标 → 图集坐标，四周缩 3 像素。"""
    x, y, w, h = ATLAS[cell_]
    st = np.clip(np.asarray(st, float), 0, 1)
    return np.stack([(x + 3 + st[..., 0] * (w - 6)) / PAGE, (y + 3 + st[..., 1] * (h - 6)) / PAGE], -1)


# ============================================================================ 材质：连雪一共 14 种
class Mats(T.Mats):
    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        for k, (c, b), span, web in (
                ("tile", tex_kawara(), 1.2, {}), ("plaster", K.tex("TEX_M4_Cottage_Plaster"), 2.4, {}), ("brick", tex_brick(), (BRICK[0] * 8, BRICK[1] * 28), {}), ("stone", K.tex("TEX_M4_Stone"), 1.6, {}),
                ("board", K.tex("TEX_M4_Woodhouse_Board"), (2.0, 1.0), {}), ("wood", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}), ("sheet", tex_sheet(), 1.6, {}), ("paint", K.tex("TEX_M7_Room_Glaze"), 1.0, {}),
                ("cloth", K.tex("TEX_M7_Room_Cloth"), .8, dict(side="double"))):
            self.put(k, K.mat_paint("MAT_M8_House_" + k.capitalize(), c, b, span), K.mean_hex(c), web)
        atlas = tex_atlas()
        own = " + ".join("step(%.4f, uv.x) * step(uv.x, %.4f) * step(%.4f, uv.y) * step(uv.y, %.4f)" % tuple(v / PAGE for v in (x, x + w, y, y + h)) for x, y, w, h in (ATLAS[n] for n in ("v_hana", "v_shokudo")))
        self.put("glass", K.mat_paint("MAT_M8_House_Glass", *atlas, 1.0), np.ones(3), dict(glow=1, glowColor="#FFC873", tail="c = mix(c, tx.rgb * wbTint * 1.12, clamp(%s, 0.0, 1.0) * wbNight * .94);" % own))      # 亮灯的窗：窗景、窗帘一起亮；竖招牌按自己的颜色亮
        self.put("pane", K.mat_paint("MAT_M8_House_Pane", *atlas, 1.0), np.ones(3))                                              # 不亮的窗、门牌、仪表
        self.put("plant", K.mat_plant("MAT_M8_House_Plant"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
        self.put("lamp", K.mat_flat("MAT_M8_House_Lamp", "#F3E3B4"), np.ones(3), dict(glow=1, glowColor="#FFD48A"))
        self.put("snow", K.mat_flat("MAT_M8_Snow", "#F1F5F8"), np.ones(3))
        for a, b in (("trim", "paint"), ("metal", "paint"), ("corr", "sheet"), ("wall", "plaster"), ("dark", "wood"), ("straw", "cloth"), ("weave", "cloth"), ("atlas", "pane"), ("sign", "pane"),
                     ("signlit", "glass"), ("signcloth", "cloth"), ("head", "lamp"), ("tail", "lamp"), ("sigR", "lamp"), ("sigY", "lamp"), ("sigG", "lamp")):       # 借来的小件按这些名字取材质
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


T.LIT = ("glass", "pane", "lamp")
ALU, BRONZE, IRON, CONC, OAK, OLDW = "#C9CBC6", "#6E625A", "#4A4C4D", "#B7B3A8", "#A98A66", "#6B5140"
LEAF, GRASS = R.LEAF, ("#7FA552", "#93B45E", "#6B9148", "#A9BE6C")


# ============================================================================ 攒件
class Asm(R.Asm):
    """精细版装配器。sn 是同一栋的雪盖，和本体共用局部坐标栈。look 记着现有版每扇窗的样子和亮不亮。"""

    def __init__(self, name, seed, look=None):
        super().__init__(name, seed)
        self.look, self.sn, self.wuv, self.wm = look or {}, Snow(name + "_snow", seed + 1), np.zeros(2), ("plaster", "#FFFFFF")
        self.sn.st = self.st
        self.reg, self.cur = {}, None

    def at(self, t=(0, 0, 0), yaw=0.0, R=None):
        """进到一面已经砌好的墙的坐标里时，带上这面墙各段的材质、颜色和贴图起点。"""
        if R is None:
            self.cur = self.reg.get((tuple(np.round(t, 2) + 0.0), round(yaw, 2)), self.cur)
        return super().at(t, yaw, R)

    def put(self, p, mat="wood", col="#FFFFFF", j=0.02, **k):
        if mat == "sheet" and p.uv is not None:                                                # 漆面的笔触沿 v：长条件把 uv 对调，再各取一处
            p.uv = np.asarray(p.uv, float)[:, ::-1 if self.lengthwise else 1] + self.rng.uniform(0, 1.6, 2)
        return super().put(p, mat, col, j, **k)

    def _long(name):
        def go(self, *a, **k):
            was, self.lengthwise = self.lengthwise, True
            try:
                return getattr(super(Asm, self), name)(*a, **k)
            finally:
                self.lengthwise = was
        return go

    lengthwise = False
    B, b, bar, beam = _long("B"), _long("b"), _long("bar"), _long("beam")

    def world(self, x, y, z):
        R_, t = self.st[-1]
        return R_ @ A3(x, y, z) + t

    def pic(self, cell_, P, rect=(0, 0, 1, 1), col="#FFFFFF", mat="pane", **k):
        a, b, c, d = rect
        return self.put(T.quad(*[tuple(q) for q in P], cuv(cell_, [(a, b), (c, b), (c, d), (a, d)])), mat, col, 0, **k)

    def disc(self, cell_, c, r, n=14, axis="y", mat="pane", **k):
        t = np.arange(n) * TAU / n + pi / n
        V = [(c[0] + r * cos(q), c[1], c[2] + r * sin(q)) if axis == "y" else (c[0] + r * cos(q), c[1] + r * sin(q), c[2]) for q in t]
        return self.put(K.Piece(V, [tuple(range(n))], None, cuv(cell_, np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1))), mat, "#FFFFFF", 0, **k)

    def extr(self, sec, x0, x1, mat="paint", col="#FFFFFF", wear=None, segs=1, caps=True, j=.02, **k):
        """截面 sec=[(y, z)…] 沿局部 x 拉伸；wear 逐边。"""
        p = PG.loft([[(x, y, z) for y, z in sec] for x in np.linspace(x0, x1, segs + 1)], caps)
        p.uv = p.uv + self.rng.uniform(0, 5, 2)
        if wear is not None:
            p.wear[:len(sec) * segs] = np.tile(wear, segs)
        was, self.lengthwise = self.lengthwise, True
        try:
            return self.put(p, mat, col, j, **k)
        finally:
            self.lengthwise = was


class Snow(T.Asm):
    """雪盖：只有一种材质，圆润平滑。"""

    def lump(self, h, x0, x1, y0, y1, nu, nv, T_=.12, over=.05, droop=.03, r=.16, base=.02, jit=.16):
        """一片厚雪：h(x, y) 是底下的面。边沿是一道鼓出去的圆唇，往外探 over、往下垂 droop；中间厚薄不匀。nu、nv 是中间的分段。"""
        ST = ((0, .35, None), (0, 1.0, .36), (0, .52, .80), (1, 0, .98))                              # 边上四站：(离边几个 r, 往外探几成, 厚几成)

        def axis(a, b, n):
            L = b - a
            m = [q for q in np.linspace(a + r, b - r, max(n, 1) + 1)[1:-1]] if L > 3 * r else []
            q = min(r, L * .42)
            lo = [(a + d * q, -f, t) for d, f, t in ST]
            return lo + [(v, 0, 1.0) for v in m] + [(2 * ((a + b) / 2) - u, -f, t) for u, f, t in lo[::-1]]
        A, B = axis(x0, x1, nu), axis(y0, y1, nv)
        nx, s = len(A), self.rng.integers(1, 90)
        X_, Y = [q.ravel() for q in np.meshgrid([q[0] for q in A], [q[0] for q in B])]
        ox, oy = [q.ravel() for q in np.meshgrid([q[1] * over for q in A], [q[1] * over for q in B])]
        ta, tb = [q.ravel() for q in np.meshgrid([-1 if q[2] is None else q[2] for q in A], [-1 if q[2] is None else q[2] for q in B])]
        n1, n2 = K.perlin(X_ * .9 + s, Y * .9, 3), K.perlin(X_ * 2.6, Y * 2.6 + s, 4)
        t = np.minimum(ta, tb)
        z = np.array([h(a, b) for a, b in zip(X_, Y)]) + base + np.where(t < 0, -droop * (1 + 1.4 * n1), T_ * t * (1 + jit * 1.6 * n1 + jit * n2))
        w = 1 + .7 * n2
        V = np.stack([X_ + ox * w, Y + oy * w, z], 1)
        V[:, 0] = np.where(X_ > (x0 + x1) / 2, X_ - ox * w, X_ + ox * w)
        V[:, 1] = np.where(Y > (y0 + y1) / 2, Y - oy * w, Y + oy * w)
        F = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(B) - 1) for i in range(nx - 1)]
        return self.put(K.Piece(V, F), "snow", "#FFFFFF", 0, smooth=True)

    def flat(self, x0, x1, y0, y1, z, T_=.09, n=(1, 1), **k):
        d = min(x1 - x0, y1 - y0)
        n = tuple(max(1, int(q / .55)) for q in (x1 - x0, y1 - y0))
        return self.lump(lambda x, y: z, x0, x1, y0, y1, *n, T_, **{"r": min(.13, d * .42), "over": .028, "droop": .012, "base": .004, **k})

    def bar(self, p0, p1, w, h=.09, step=.55, drop=.02, sides=5):
        """顺着脊、栏杆、管子的一条雪：半圆截面，粗细不匀，两头收圆。"""
        p0, p1 = A3(*p0), A3(*p1)
        L = float(np.linalg.norm(p1 - p0))
        d = (p1 - p0) / L
        s = unit(np.cross([0, 0, 1], d))
        z = np.cross(d, s)
        q = np.r_[0, np.linspace(min(.06, L * .1), L - min(.06, L * .1), max(2, int(L / step) + 1)), L]
        k = 1 + self.rng.normal(0, .13, len(q))
        k[0] = k[-1] = .45
        a = np.linspace(-.12, pi + .12, sides)
        V = np.concatenate([p0 + d * t + np.outer(np.cos(a) * w / 2 * (.8 + .2 * f), s) + np.outer(np.where((a < 0) | (a > pi), -drop, np.sin(a) * h * f), z) for t, f in zip(q, k)])
        F = [(i * sides + j, i * sides + j + 1, (i + 1) * sides + j + 1, (i + 1) * sides + j) for i in range(len(q) - 1) for j in range(sides - 1)]
        p = K.Piece(V, F)
        if np.dot(np.cross(V[F[1][1]] - V[F[1][0]], V[F[1][3]] - V[F[1][0]]), z + s * .2) < 0:
            p.F = [f[::-1] for f in F]
        p.F += [tuple(range(sides))[::1], tuple((len(q) - 1) * sides + j for j in range(sides))[::-1]] if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), d) < 0 else [tuple(range(sides))[::-1], tuple((len(q) - 1) * sides + j for j in range(sides))]
        p.wear = np.zeros(len(p.F))
        return self.put(p, "snow", "#FFFFFF", 0, smooth=True)

    def cap(self, x, y, z, r, h=.10, n=9, over=.02, dome=.0):
        """圆顶上的一顶雪帽：桶、气瓶、通风球、木墩。dome 是底下那个面当中鼓起多少。"""
        k = 1 + self.rng.normal(0, .035, (5, n))
        p = K.lathe([(r + over * .2, -.02), (r + over, h * .35), (r * .84, h * .82 + dome * .25), (r * .42, h + dome * .8), (.004, h * 1.06 + dome)], n)
        p.V[:, :2] *= k.ravel()[:len(p.V), None]
        return self.put(p.move(x, y, z), "snow", "#FFFFFF", 0, smooth=True)

    def ice(self, p0, p1, n, lmax=.30):
        """檐口一排冰柱：成簇，有长有短。"""
        p0, p1, r = A3(*p0), A3(*p1), self.rng
        c = r.uniform(.05, .95, max(1, n // 6))
        for i in range(n):
            u = np.clip(c[i % len(c)] + r.normal(0, .05), .01, .99)
            L, w = lmax * r.uniform(.25, 1.0) ** 1.5 + .04, r.uniform(.010, .019)
            p = p0 + (p1 - p0) * u + A3(0, 0, .02)
            self.put(K.tube([p, p - [r.normal(0, .004), 0, L * .45], p - [0, 0, L]], [w, w * .6, .001], 3, caps=False), "snow", "#FFFFFF", 0, smooth=True)


# ============================================================================ 墙：带晕色的墙面，和贴着墙画的雨痕、裂缝、补丁
def noise(x, y, s, f=1.0):
    return K.perlin(np.asarray(x, float) * f + s * 1.7, np.asarray(y, float) * f + s * 3.1, 3)


def wall(a, L, z0, z1, col, holes=(), mat="plaster", step=1.0, y=0.0, x0=0.0, damp=1.0, eave=True, zpts=(), uvo=None):
    """一面墙，沿 x 从 x0 到 L，朝 -y，挖掉 holes=[(x, z, w, h)]。墙色成片深浅不一，墙根返潮发绿，檐下压暗。"""
    r = a.rng
    H_ = [(h[0], h[0] + h[2], h[1], h[1] + h[3]) for h in holes]
    tall = z1 - z0 > 1.0
    xs = T.cuts(x0, L, step, [v for h in H_ for v in h[:2]])
    zs = T.cuts(z0, z1, step, [v for h in H_ for v in h[2:]] + ([z1 - .28] if eave and tall else []) + ([z0 + .16, z0 + .42] if damp and tall else []) + list(zpts))
    X_, Z = [q.ravel() for q in np.meshgrid(xs, zs)]
    n = len(xs)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n - 1)
         if not any(h[0] < (xs[i] + xs[i + 1]) / 2 < h[1] and h[2] < (zs[j] + zs[j + 1]) / 2 < h[3] for h in H_)]
    if not F:
        return
    use = np.unique([i for f in F for i in f])
    mp = np.full(n * len(zs), -1)
    mp[use] = np.arange(len(use))
    X_, Z, s = X_[use], Z[use], float(r.integers(1, 60)) if uvo is None else float(np.sum(uvo) * 7)
    k = np.ones((len(X_), 3)) * (1 + .055 * noise(X_, Z, s, .8) + .030 * noise(X_, Z, s + 9, 2.1))[:, None]
    if damp:
        q = np.clip(1 - (Z - z0) / (.34 + .30 * (noise(X_, Z * 0, s + 4, 1.3) + .3)), 0, 1)[:, None] * damp
        k = k * (1 - q * A3(.30, .24, .30))
    a.wuv = (A3(*r.uniform(0, 7, 2)) if uvo is None else np.asarray(uvo, float)) if mat != "brick" else np.zeros(2)
    a.wm, a.cur = (mat, col), None
    F = [tuple(int(mp[i]) for i in f) for f in F]
    V = np.stack([X_, np.full(len(X_), y), Z], 1)
    edge = lambda q, vals: np.min(np.abs(q[:, None] - np.array(vals)[None, :]), 1) < 1e-3
    og = np.where(edge(X_, [x0, L]), .15, .55)
    if H_:
        og = np.where(edge(X_, [v for h in H_ for v in h[:2]]) | edge(Z, [v for h in H_ for v in h[2:]]), np.minimum(og, .22), og)
    if eave:
        og = np.where(edge(Z, [z1]), .80, og)
    a.put(K.Piece(V, F, None, np.array([V[i][[0, 2]] + a.wuv for f in F for i in f])), mat, col, 0, k=k, occ=og)


def decal(a, P, F, k, y=-.004, mat=None, col=None, wear=None):
    """贴在墙上的一层：UV 跟墙对齐，边上的 k 取 1 就和墙接得没有缝。"""
    P = np.asarray(P, float)
    uv, wm = next(((q[2], q[3]) for q in a.cur or () if q[0] <= P[:, 1].mean() < q[1]), (a.wuv, a.wm))
    V = np.stack([P[:, 0], np.broadcast_to(np.asarray(y, float), len(P)), P[:, 1]], 1)
    a.put(K.Piece(V, F, wear, np.array([P[i] + uv for f in F for i in f])), mat or wm[0], col or wm[1], 0, k=np.asarray(k, float), occ=.25)


def streak(a, x, z, w=.09, L=.8, tone=(.74, .72, .68), y=-.004, rows=3):
    """从 (x, z) 往下淌的一道雨痕：中间深、两边化进墙色，越往下越淡。"""
    r = a.rng
    q = np.linspace(0, 1, rows + 1)
    cx, hw = x + np.cumsum(r.normal(0, .010, rows + 1)) - .0, w / 2 * (1 - .55 * q) * r.uniform(.85, 1.15, rows + 1)
    P = np.stack([np.stack([cx + e * hw, z - q * L], 1) for e in (-1, 0, 1)], 1).reshape(-1, 2)
    s = np.stack([0 * q, (1 - q) ** .7, 0 * q], 1).ravel()[:, None]
    c = [i for i in range(rows)]
    F = [f for i in c for f in ((i * 3 + 3, i * 3 + 4, i * 3 + 1, i * 3), (i * 3 + 4, i * 3 + 5, i * 3 + 2, i * 3 + 1))]
    decal(a, P, F, 1 - s * (1 - A3(*tone)), y)


def crack(a, x, z, L=.7, ang=-1.2, w=.007, y=-.005, twig=True):
    """一道裂缝，走走停停，岔出一根小的。"""
    r = a.rng
    n = max(3, int(L / .11))
    t = ang + np.cumsum(r.normal(0, .38, n)) * .8
    P = np.concatenate([[[x, z]], [x, z] + np.cumsum(np.stack([np.cos(t), np.sin(t)], 1) * L / n, 0)])
    d = unit(np.gradient(P, axis=0))
    o = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2 * np.linspace(1, .25, n + 1) * r.uniform(.6, 1.3, n + 1))[:, None]
    V = np.concatenate([P - o, P + o])
    decal(a, V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], np.full((2 * n + 2, 3), .50), y)
    if twig:
        i = n // 2
        crack(a, *P[i], L * .4, t[i] + r.choice([-.8, .8]), w * .7, y, False)


def blotch(a, x, z, w, h, tone=(1.05, 1.05, 1.04), y=-.005, n=9, soft=.0, mat=None, col=None, rim=None):
    """一块不规则的补丁：soft=1 边缘化进墙里；rim 给上缘压一道影、下缘提一道亮（剥落的坑）。"""
    r = a.rng
    t = np.arange(n) * TAU / n + r.uniform(0, .4)
    q = r.uniform(.80, 1.12, n)
    e = np.stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7 * w / 2 * q, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .7 * h / 2 * q], 1)
    P = np.concatenate([[[x, z]], [x, z] + e * (.72 - .20 * soft), [x, z] + e])
    m, c = A3(*tone), np.ones(3)
    k = np.concatenate([[m], np.tile(m + (c - m) * .5 * soft, (n, 1)), np.tile(c * soft + m * (1 - soft), (n, 1))])
    F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]
    decal(a, P, F, k, y, mat, col)
    if rim:
        o = [x, z] + e * 1.10
        V = np.concatenate([[x, z] + e, o])
        up = np.sin(t)
        c = np.where(up[:, None] > .1, rim, 1.10 if rim < 1 else 1.0) * np.ones(3)
        decal(a, V, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], np.concatenate([c, c]), y - .001)


def moss(a, x, z, w, h, n=7, cols=("#8A9A62", "#7C8E58", "#9AA66E")):
    """墙根和檐角的青苔：一撮撮小圆片。"""
    r = a.rng
    for i in range(n):
        u, v, s = x + r.normal(0, w * .30), z + abs(r.normal(0, h * .45)), r.uniform(.025, .065)
        t = np.arange(6) * TAU / 6 + r.uniform(0, 1)
        P = np.stack([u + s * np.cos(t) * r.uniform(.8, 1.4), v + s * np.sin(t) * .8], 1)
        decal(a, P, [tuple(range(6))], np.full((6, 3), r.uniform(.9, 1.1)), -.006 - .0006 * i, None, cols[i % len(cols)])


def weather(a, L, z0, z1, holes=(), streaks=6, cracks=2, patches=2, mossy=2, peel=0):
    """一面墙的旧相：窗角和檐下的雨痕、裂缝、补过的灰、墙根的苔。"""
    r = a.rng
    free = lambda x, z, m=.12: not any(h[0] - m < x < h[0] + h[2] + m and h[1] - m < z < h[1] + h[3] + m for h in holes)
    clear = lambda x, z, w, h_: not any(h[0] - w < x < h[0] + h[2] + w and h[1] - h_ < z < h[1] + h[3] + h_ for h in holes)

    def spot(lo, hi):
        for _ in range(30):
            x, z = r.uniform(.25, L - .25), r.uniform(lo, hi)
            if free(x, z, .30):
                return x, z
    for h in holes:                                                                          # 窗台两角往下淌
        if h[1] - z0 > .35 and h[1] < z1:
            for x in (h[0] - .06, h[0] + h[2] + .06):
                streak(a, x, h[1] - .07, r.uniform(.07, .12), min(h[1] - z0 - .1, r.uniform(.4, .95)))
    for _ in range(streaks):
        x = r.uniform(.15, L - .15)
        top = z1 - r.uniform(.0, .12)
        L_ = min(r.uniform(.4, 1.2), z1 - z0 - .06)
        if clear(x, top - L_ / 2, .2, L_ / 2 + .05):
            streak(a, x, top, r.uniform(.08, .22), L_, (.84, .82, .78))
    for _ in range(patches):
        q, w_, h_ = spot(z0 + .4, z1 - .3), r.uniform(.3, .8), r.uniform(.2, .5)
        if q and clear(*q, w_ * .62 + .06, h_ * .62 + .06):
            blotch(a, *q, w_, h_, (1.07, 1.06, 1.05) if r.random() < .6 else (.92, .92, .93), soft=float(r.random() < .4))
    for _ in range(cracks):
        q, L_ = spot(z0 + .6, z1 - .1), r.uniform(.5, 1.0)
        if q and clear(q[0], q[1] - L_ / 2, L_ * .5, L_ * .6):
            crack(a, *q, L_, r.uniform(-2.0, -1.1))
    for _ in range(peel):
        q = spot(z0 + .2, z0 + .9)
        if q:
            blotch(a, *q, r.uniform(.18, .36), r.uniform(.14, .26), (1, 1, 1), -.006, 9, 0, "plaster", "#A88C66", rim=.55)
    for _ in range(mossy):
        x = r.uniform(.2, L - .2)
        if clear(x, z0 + .1, .6, .25):
            moss(a, x, z0 + .02, r.uniform(.3, .7), .14, int(r.integers(4, 8)))


# ============================================================================ 门窗
def ring(a, x, z, w, h, prof, col, mat="paint", wear=None, j=.015, k=None, occ=.7):
    """斜接的方框：prof=[(外扩, y)…] 从外圈走到里圈，朝 -y。"""
    V = [(x + sx * (w / 2 + g) + w / 2, y, z + sz * (h / 2 + g) + h / 2) for g, y in prof for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    F, uv, we, o = [], [], [], a.rng.uniform(0, 5, 2)
    arc = np.r_[0, np.cumsum([math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(prof, prof[1:])])]
    for m in range(len(prof) - 1):
        for i in range(4):
            i2 = (i + 1) % 4
            L = w if i % 2 == 0 else h
            F.append((m * 4 + i, m * 4 + i2, m * 4 + 4 + i2, m * 4 + 4 + i))
            uv += [(0, arc[m]), (L, arc[m]), (L, arc[m + 1]), (0, arc[m + 1])]
            we.append((wear or [.5] * 9)[m] * a.rng.uniform(.5, 1))
    a.put(K.Piece(V, F, we, np.array(uv) + o), mat, col, j, occ=occ, k=None if k is None else np.repeat(k, 4))


VIEW = dict(lace=("living", "c_lace"), drape=("living", "c_beige"), warm=("tatami", "c_amber"), sage=("kids", "c_sage"), blind=("office", "blind"), sky=("sky", None), plant=("kitchen", None), frost=("frost", None),
            shoji=("shoji", None), rose=("kitchen", "c_rose"), navy=("kids", "c_navy"), office=("office", None), stair=("stair", None), mesh=("mesh", None), roller=("office", "blind"), kitchen=("kitchen", None))


def drape(a, x0, x1, z0, z1, fab, mat, y=.066, tie=0.0, nv=2, k=.92, amp=.012, pleat=.075):
    """一幅窗帘：竖褶是真起伏，脊亮谷暗；tie>0 时腰上收一把。side 由 tie 的正负定。"""
    n = max(2, int(round((x1 - x0) / pleat)))
    f = a.rng.uniform(0, 6)

    def fn(s, t):
        g = 1 - abs(tie) * np.exp(-((t - .38) / .22) ** 2) if tie else 1.0
        s2 = s * g if tie > 0 else 1 - (1 - s) * g if tie < 0 else s
        return np.stack([x0 + s2 * (x1 - x0), y + amp * np.cos(s * n * TAU + f * 0) * (1 - .25 * t) + .003 * np.sin(s * 9 + f), z0 + t * (z1 - z0) + .010 * np.sin(s * n * pi + f) * (1 - t)], 1)
    p = K.sheet(fn, n * 2, nv, (x1 - x0) / .60, (z1 - z0) / .60)
    q = p.uv.reshape(-1, 4, 2)
    q = q - np.floor(q.mean(1, keepdims=True))
    p.uv = cuv(fab, q.reshape(-1, 2))
    kk = np.tile(np.where(np.arange(n * 2 + 1) % 2, 1.06, .80), nv + 1) * k
    a.put(p, mat, "#E6F0F0", 0, k=kk, smooth=False, occ=.6)


def cat(a, x, y, z, yaw=0.0, s=1.0, col="#E9DFCB", spots="#C98548", flat=.62):
    """蹲在窗台上往外看的猫：身子、头、耳朵、尾巴。"""
    with a.at((x, y, z), yaw):
        f = lambda *q, **k: a.orb(*q, **k)
        f(0, .01, .095 * s, .070 * s, .060 * s * flat, .105 * s, col, "cloth", 9, 6)
        f(-.012, -.008, .225 * s, .056 * s, .050 * s * flat, .048 * s, col, "cloth", 9, 6)
        f(.022 * s, .016, .13 * s, .056 * s, .046 * s * flat, .070 * s, spots, "cloth", 7, 5)
        f(.018 * s, -.006, .250 * s, .034 * s, .040 * s * flat, .026 * s, spots, "cloth", 7, 4)
        for e in SIDES:
            c = (-.012 + e * .034 * s, -.002, .262 * s)
            a.put(K.Piece([(c[0] - .020 * s, c[1] - .010, c[2]), (c[0] + .020 * s, c[1] - .010, c[2]), (c[0], c[1] + .012, c[2]), (c[0] + e * .010 * s, c[1], c[2] + .044 * s)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]).box_uv(), "cloth", spots if e > 0 else col, 0)
            a.b(-.012 + e * .020 * s - .006, -.012 + e * .020 * s + .006, -.052 * s * flat - .008, -.040 * s * flat, .226 * s, .240 * s, "#3A3A30", "paint", "k", j=0)
        a.tube([(.055 * s, .012, .02 * s), (.105 * s, .008, .015 * s), (.120 * s, -.004, .05 * s), (.105 * s, -.006, .085 * s)], [.017 * s, .016 * s, .014 * s, .009 * s], spots, "cloth", 5)


def keep(a, kind, x, y, z, r=None):
    """窗台上摆的小东西，都压扁在 6 厘米深以内。"""
    r = r or a.rng
    if kind == "cat":
        return cat(a, x, y, z, 0, .95, *(("#EDE4D2", "#C98548"), ("#5A5652", "#3E3B39"), ("#D9A05E", "#B97A40"))[int(r.integers(3))])
    if kind == "vase":
        a.turn([(.022, 0), (.036, .03), (.040, .07), (.020, .115), (.024, .13), (.001, .125)], x, y, z, ("#7FA6B4", "#D9785A", "#E3D7BC")[int(r.integers(3))], n=8, sq=.7)
        blooms(a, x, y, z + .12, 5, .045, .14, ("#E9828F", "#F3C95E", "#FFFFFF"), .026)
    elif kind == "daruma":
        a.orb(x, y, z + .058, .056, .036, .060, "#C8402F", n=9, m=6)
        a.orb(x, y - .018, z + .066, .034, .022, .032, "#F2E3CC", n=8, m=5)
        for e in SIDES:
            a.b(x + e * .013 - .005, x + e * .013 + .005, y - .044, y - .036, z + .066, z + .078, "#2E2A28", "paint", "k", j=0)
    elif kind == "teru":                                                                     # 晴天娃娃，挂在窗楣下
        a.bar((x, y, z), (x, y, z - .10), .003, None, "#D8694A", "cloth")
        a.orb(x, y, z - .13, .032, .024, .032, "#F6F3EA", "cloth", 8, 5)
        a.turn([(.058, 0), (.046, .04), (.016, .085)], x, y, z - .235, "#F6F3EA", "cloth", 9, sq=.6)
        a.b(x - .018, x + .018, y - .022, y - .016, z - .158, z - .150, "#D8694A", "cloth", "k", j=0)
    elif kind == "books":
        u = x - .09
        for c in ("#B5523C", "#3F6C82", "#E3B24C", "#EDE3CC", "#5C7F5A"):
            w, h = r.uniform(.022, .038), r.uniform(.15, .20)
            a.b(u, u + w, y - .03, y + .02, z, z + h, c, "paint", "kb", j=.03)
            u += w + .002
    elif kind == "bear":
        for q, s in (((x, z + .055), .052), ((x, z + .130), .040)):
            a.orb(q[0], y, q[1], s, s * .62, s, "#B9875A", "cloth", 8, 5)
        for e in SIDES:
            a.orb(x + e * .030, y, z + .163, .015, .010, .015, "#A3734A", "cloth", 6, 4)
            a.orb(x + e * .045, y - .015, z + .020, .022, .016, .020, "#A3734A", "cloth", 6, 4)
        a.orb(x, y - .024, z + .122, .017, .010, .013, "#EAD6B2", "cloth", 6, 4)
    elif kind == "plant":
        R.pot(a, x, y, z, .038, .065, ("#C77B55", "#E3DFD3", "#7F97A0")[int(r.integers(3))], .16, 12, size=.055)
    elif kind == "cactus":
        a.turn([(.030, 0), (.038, .055), (.030, .055), (.001, .050)], x, y, z, "#C77B55", n=8, sq=.8)
        a.orb(x, y, z + .095, .026, .020, .050, "#7E9F62", "cloth", 7, 5)
        a.orb(x, y - .008, z + .148, .012, .010, .010, "#E9828F", "cloth", 6, 4)
    elif kind == "bottles":
        for i, c in enumerate(("#6E8F62", "#C98A4A", "#5B87A0")):
            R.bottle(a, x + (i - 1) * .062, y, z, .022, r.uniform(.14, .20), c, "#EDE3CC", 5)


def sash(a, x, z, w, h, y, col, t=.036, mat="paint", d=.022, lite=0):
    ring(a, x, z, w, h, [(0, y), (-t, y)] if lite else [(0, y), (-t, y), (-t, y + d)], col, mat, [.55, .1])


def win(a, x, z, w, h, cell=None, lit=None, frame=ALU, panes=2, sill=True, hood=None, rail=None, shut=0, shutcol="#C9C3B4", mid=False, lat=False, item=None, grille=0, screen=None, cur=None, cover=None, wood=False,
        sheen_=None, box=None, lite=0, ajar=None):
    """推拉窗：凸出墙面的外框、一前一后两扇窗扇、窗台、滴水；后面是窗帘的真褶子和屋里的样子。
    cell / lit 缺省时照抄现有版同一扇窗（看 a.look）；item 窗台小物；grille 面格子；screen 纱窗在左(-1)右(1)；cover 窗帘每边盖多宽。"""
    r = a.rng
    key = tuple(np.round(a.world(x + w / 2, 0, z), 1) + 0.0)
    old = a.look.get(key, ("sky", False))
    a.seen.append(key)
    cell, lit = cell or old[0], old[1] if lit is None else lit
    view, fab = VIEW[cell]
    fab = cur if cur is not None else fab
    m, tone = "glass" if lit else "pane", .74
    fm = "wood" if wood else "paint"
    # 洞口四壁、屋里的样子
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, .098, z), (x + w, .098, z), (x + w, .098, z + h), (x, .098, z + h)]
    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), fm, frame, 0, k=np.repeat([.80, .60], 4), occ=.4)
    q = min(1.0, w / h) if view not in ("shoji",) else 1.0
    c = r.uniform(q / 2, 1 - q / 2) if q < 1 else .5
    v1 = min(1.0, h / w * 1.0) if w > h * 1.5 else 1.0
    a.pic(view, [(x, .097, z), (x + w, .097, z), (x + w, .097, z + h), (x, .097, z + h)], (c - q / 2, 0, c + q / 2, max(v1, .72)), mat=m, occ=.5)
    if ajar is not None:                                                                       # 有一扇障子拉开了，看得见屋里
        u = x + ajar * w / panes
        a.pic("tatami", [(u, .094, z), (u + w / panes, .094, z), (u + w / panes, .094, z + h), (u, .094, z + h)], (.08, 0, .08 + min(.9, w / panes / h), 1), mat=m, occ=.5)
    # 窗帘
    if fab == "blind":
        n, b = max(5, int(h * .72 / (.095 if lite else .055))), z + h * .28
        V = np.concatenate([[(x + .02, .052, z_), (x + w - .02, .052, z_), (x + w - .02, .070, z_ + (.07 if lite else .04)), (x + .02, .070, z_ + (.07 if lite else .04))] for z_ in b + np.arange(n) * (z + h - b - .03) / n])
        a.put(K.Piece(V, [(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3) for i in range(n)], None, np.tile(cuv("blind", [(.3, .55), (.7, .55), (.7, .575), (.3, .575)]), (n, 1))), m, "#E9ECE6", 0, k=np.tile([.86, .86, 1.06, 1.06], n), occ=.5)
        for u in (x + .15, x + w - .15):
            a.bar((u, .050, b), (u, .050, z + h), .004, None, "#A9A596", "paint", caps=False)
    elif fab:
        s = cover if cover is not None else (.47 if fab == "c_lace" else r.uniform(.20, .32))
        t = 0 if fab == "c_lace" or h < 1.3 else .42 * (r.random() < .6)
        for u0, u1, e in ((x + .01, x + w * s, 1), (x + w * (1 - s), x + w - .01, -1)):
            drape(a, u0, u1, z + .015, z + h - .035, fab, m, tie=t * e * (not lite), nv=1 if lite else 4 if t else 2, pleat=.15 if lite else .075)
        a.bar((x, .066, z + h - .028), (x + w, .066, z + h - .028), .016, None, "#B79A70", "wood", caps=False)
    # 窗扇
    f = min(.055, .09 * w)
    ring(a, x, z, w, h, [(f, 0), (f, -.036), (.0, -.036), (-.006, .010)] if lite else [(f, 0), (f, -.030), (f - .012, -.040), (.0, -.040), (-.006, .010)], frame, fm, [.1, .6, .2] if lite else [.1, .8, .25, .2])
    pw = w / panes
    for i in range(panes):
        y = .040 if i % 2 == 0 and panes > 1 else .012
        o = .022 if panes > 1 else 0
        sx, sw = x + i * pw - (o if i else 0), pw + (o if i else 0) + (o if i < panes - 1 else 0)
        if screen is not None and i == (0 if screen < 0 else panes - 1):
            a.pic("mesh", [(sx, .010, z), (sx + sw, .010, z), (sx + sw, .010, z + h), (sx, .010, z + h)], (.05, .05, .05 + .9 * min(1, sw / h), .95), mat=m, occ=.5)
            sash(a, sx, z, sw, h, -.004, "#8E9290", .024, fm, .012)
        sash(a, sx, z, sw, h, y, frame, .040 if h > .8 else .030, fm, lite=lite)
        if mid:
            a.b(sx + .03, sx + sw - .03, y, y + .02, z + h * .40, z + h * .40 + .055, frame, fm, "klr", wear=.4)
        if (sheen_ if sheen_ is not None else r.random() < .6) and view not in ("shoji", "frost") and screen is None:              # 玻璃上斜着一两道天光
            for u, ww in ((r.uniform(.12, .5), .045), (r.uniform(.5, .75), .016))[:1 if lite else 2]:
                x0, z0, L = sx + sw * u, z + h * r.uniform(.30, .55), min(h * .5, .6)
                x1 = min(x0 + L * .60, sx + sw - .06)
                P = [(x0, y + .015, z0), (x0 + ww, y + .015, z0), (x1 + ww * .6, y + .015, z0 + (x1 - x0) / .60), (x1, y + .015, z0 + (x1 - x0) / .60)]
                if x1 - x0 > .08:
                    a.pic("blank", P, (.3, .3, .6, .6), "#8FB2B8", m, occ=.3)
    if panes == 2 and h > .7 and not lite:                                                                 # 月牙锁
        a.b(x + w / 2 - .012, x + w / 2 + .012, -.008, .012, z + h * .5 - .035, z + h * .5 + .035, "#8E8B84", "paint", "k")
    if sill:
        a.extr([(.0, z + .004), (-.092, z - .016), (-.098, z - .024), (-.092, z - .052), (-.080, z - .054), (.0, z - .050)], x - f - .035, x + w + f + .035, fm if wood else "paint", frame, [.3, .9, .5, .4, 0, 0])
        a.sn.bar((x - f - .02, -.060, z - .012), (x + w + f + .02, -.060, z - .012), .085, .050, 9 if lite else .8, sides=4 if lite else 5)
    a.b(x - f - .02, x + w + f + .02, -.062, 0, z + h + f - .006, z + h + f + .012, frame, fm, "k", wear=.6)                    # 滴水
    if lat:                                                                                     # 木格子
        for u in np.arange(x + .06, x + w - .03, .105):
            a.bar((u, -.055, z - .02), (u, -.055, z + h + .02), .034, .030, "#6B4E38", "wood", up=(0, -1, 0), j=.06)
        for zz in (z + .10, z + h - .12):
            a.beam((x - f - .02, -.075, zz), (x + w + f + .02, -.075, zz), .030, .045, "#5F4431", b=.006)
    if grille:                                                                                  # 铝面格子
        for u in np.linspace(x - f + .02, x + w + f - .02, max(4, int((w + .1) / .10))):
            a.bar((u, -.105, z - .06), (u, -.105, z + h + .06), .014, .022, frame, "paint", up=(0, -1, 0), j=.02, caps=False)
        for zz in (z + .02, z + h - .02):
            a.b(x - f - .02, x + w + f + .02, -.100, -.080, zz - .014, zz + .014, frame, "paint", "")
            for u in (x - f, x + w + f - .02):
                a.b(u, u + .02, -.085, -.0, zz - .010, zz + .010, frame, "paint", "k")
    if rail:                                                                                    # 腰栏杆和上面搁的花盆
        X0, X1, y = x - .06, x + w + .06, -.18
        for zz in (.10, .50):
            a.beam((X0, y, z + zz), (X1, y, z + zz), .026, .030, rail, "paint", b=.005)
        for u in np.linspace(X0 + .02, X1 - .02, int(w / .13) + 1):
            a.bar((u, y, z + .10), (u, y, z + .50), .013, None, rail, "paint", up=(0, 1, 0), caps=False)
        for u in (X0 + .015, X1 - .015):
            for zz in (.10, .50):
                a.bar((u, y, z + zz), (u, -.0, z + zz), .024, None, rail, "paint")
            a.b(u - .03, u + .03, -.008, 0, z + .04, z + .56, rail, "paint", "k")
        a.sn.bar((X0, y, z + .515), (X1, y, z + .515), .055, .05)
    if box:                                                                                     # 窗外的花箱
        flowerbox(a, x + .06, x + w - .06, z - .02, box)
    if hood:
        awn(a, x - .14, x + w + .14, z + h + .20, hood)
    if shut:
        ww = w * .46
        shutter(a, x - f - ww if shut < 0 else x + w + f, ww, z - .05, z + h + .05, shutcol)
    if item:
        for i, it in enumerate(item if isinstance(item, (list, tuple)) else [item]):
            kind, u = it if isinstance(it, tuple) else (it, .3 + .4 * i)
            keep(a, kind, x + w * u, .072, z + h - .06 if kind == "teru" else z + .004)


def flowerbox(a, x0, x1, z, cols, y=-.17):
    a.B(x0, x1, y - .075, y + .075, z - .02, z + .13, "#8A6242", "wood", .008)
    a.b(x0 + .02, x1 - .02, y - .06, y + .06, z + .10, z + .115, "#5A4636", "wood", "bfklr")
    n = int((x1 - x0) / .16)
    T.bush(a, ((x0 + x1) / 2, y, z + .17), ((x1 - x0) / 2, .09, .07), n * 4, LEAF, .085, .012)
    for i in range(n):
        blooms(a, x0 + .08 + i * .16, y - .02, z + .12, 3, .045, .15, cols if isinstance(cols, (list, tuple)) else (cols,), .030)
    for u in (x0 + .05, x1 - .05):
        a.bar((u, 0, z - .03), (u, y - .08, z - .03), .016, None, IRON, "paint")


def awn(a, x0, x1, z, col, depth=.40, drop=.10):
    """窗上的铁皮小雨披：前沿卷边，压着几道棱，两只三角撑。"""
    P = [(x0, 0, z), (x1, 0, z), (x1, -depth, z - drop), (x0, -depth, z - drop)]
    a.put(T.slab(P, .022), "sheet", col, .03)
    n = max(2, int((x1 - x0) / .38))
    for u in np.linspace(x0 + .012, x1 - .012, n + 1):
        a.bar((u, .0, z + .008), (u, -depth, z - drop + .008), .020, .020, col, "sheet", up=(0, 0, 1), wear=.6)
    a.b(x0, x1, -depth - .012, -depth + .006, z - drop - .055, z - drop + .006, col, "sheet", "", wear=.7)
    a.b(x0, x1, -.03, 0, z, z + .035, col, "sheet", "k")
    for u in (x0 + .10, x1 - .10):
        a.bar((u, 0, z - .26), (u, -depth * .86, z - drop - .02), .016, None, IRON, "paint")
    a.sn.lump(lambda x, y: z + y / depth * drop, x0, x1, -depth, 0, 3, 1, .075, r=.12, over=.035)
    a.sn.ice((x0, -depth, z - drop - .05), (x1, -depth, z - drop - .05), int((x1 - x0) * 4), .16)


def shutter(a, x, w, z0, z1, col):
    """雨户的收纳箱：倒角箱身、里面叠着的三道横棱、顶上的小坡檐、底下一点锈。"""
    a.rbox(x, x + w, -.115, 0, z0, z1, .012, col, "sheet", 1, .010)
    n = max(3, int((z1 - z0) / .30))
    for i in range(n):
        zz = z0 + (z1 - z0) * (i + .5) / n
        a.extr([(-.115, zz - .10), (-.127, zz - .085), (-.127, zz + .085), (-.115, zz + .10)], x + .04, x + w - .04, "sheet", col, [.5, 0, .7, 0])
    a.extr([(0, z1 + .035), (-.150, z1 + .010), (-.150, z1 - .012), (0, z1 - .004)], x - .02, x + w + .02, "sheet", col, [0, .8, 0, 0])
    a.sn.flat(x, x + w, -.13, -.02, z1 + .018, .05)


def panel_door(a, x, w=.95, h=2.10, z=0.0, col="#7A5A42", glass="frost", lit=True, frame="#8E8A82", hinge=1, mat="wood", num=None):
    """平开门：门套、四块嵌板、一条磨砂窄窗、猫眼、把手、投信口、门槛和脚踢板。"""
    a.seen.append(tuple(np.round(a.world(x + w / 2, 0, z), 1) + 0.0))
    ring(a, x, z, w, h, [(.075, 0), (.075, -.035), (.060, -.045), (.0, -.045), (.0, .075)], frame, "paint", [.1, .8, .2, .1])
    y = .060
    a.put(T.quad((x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h), [(z, 0), (z, w), (z + h, w), (z + h, 0)]), mat, col, .02, k=[.82, .82, 1, 1], occ=.35)
    gx = x + (w * .60 if hinge > 0 else w * .16)
    if glass:
        ring(a, gx, z + .42, w * .22, h - .75, [(.030, y), (.030, y - .012), (.0, y - .012), (0, y - .002)], col, mat, [.2, .7, .1])
        a.pic(VIEW.get(glass, (glass,))[0], [(gx, y - .003, z + .42), (gx + w * .22, y - .003, z + .42), (gx + w * .22, y - .003, z + h - .33), (gx, y - .003, z + h - .33)], (.35, .05, .52, .95), mat="glass" if lit else "pane", occ=.4)
    px, pw = (x + .09, w * .60 - .16) if hinge > 0 else (x + w * .16 + w * .22 + .07, w * .62 - .16)
    if glass:
        for z0, z1 in ((z + .16, z + .86), (z + .98, z + h - .16)):
            ring(a, px, z0, pw, z1 - z0, [(.0, y), (-.012, y - .010), (-.034, y - .010), (-.046, y - .001)], col, mat, [.3, .6, .2])
    a.b(x + .02, x + w - .02, y - .006, y, z + .01, z + .11, "#A9A79C", "paint", "k")
    hx = x + (.075 if hinge > 0 else w - .075)
    a.b(hx - .022, hx + .022, y - .010, y, z + .88, z + 1.12, "#B9B4A4", "paint", "k", wear=.6)
    a.tube([(hx, y - .008, z + .98), (hx, y - .055, z + .98), (hx + hinge * .11, y - .058, z + .975)], .010, "#C9C4B4", "paint", 5)
    a.b(x - .05, x + w + .05, -.06, .08, z - .035, z + .004, "#9A978C", "stone", "b", wear=.7)
    if num:                                                                                     # 门号
        s = .052
        a.b(x + w / 2 - s * len(num) / 2 - .012, x + w / 2 + s * len(num) / 2 + .012, y - .009, y, z + 1.60, z + 1.70, "#E9E6DC", "paint", "k")
        for i, ch in enumerate(num):
            digit(a, ch, x + w / 2 + (i - len(num) / 2) * s, z + 1.612, s, .076, y - .0105)


def digit(a, ch, x, z, w, h, y):
    u = (.5 + (int(ch) - 4.5) * .84 * 1.08 / 10.0)                                                  # digits 那格宽 10 高 1，字宽 .84、字距 1.08
    a.pic("digits", [(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], (u - .043, .04, u + .043, .96))


def lattice(a, x, w, h, z=0.0, col="#7C5A40", cell="slats", lit=True, panes=2, bars=7, transom=0.0):
    """格子拉门：门框、横档、一根根竖棂、下面的裙板和引手，里头糊着纸或磨砂玻璃；门槛石磨得发亮。"""
    a.seen.append(tuple(np.round(a.world(x + w / 2, 0, z), 1) + 0.0))
    m, view = "glass" if lit else "pane", dict(slats="slats", frost="frost").get(cell, cell)
    for i in range(panes):
        o = .018
        x0, pw, y = x + w * i / panes - (o if i else 0), w / panes + o, .055 - .030 * (i % 2)
        a.pic(view, [(x0, y + .022, z), (x0 + pw, y + .022, z), (x0 + pw, y + .022, z + h), (x0, y + .022, z + h)], (.02 + .48 * i, .0, .50 + .48 * i, 1), mat=m, occ=.5)
        for q in ((x0, x0 + .065, z, z + h), (x0 + pw - .065, x0 + pw, z, z + h), (x0 + .065, x0 + pw - .065, z + h - .085, z + h), (x0 + .065, x0 + pw - .065, z, z + .10), (x0 + .065, x0 + pw - .065, z + .40, z + .465)):
            a.B(q[0], q[1], y - .008, y + .024, q[2], q[3], col, "wood", .006, j=.05)
        a.b(x0 + .06, x0 + pw - .06, y + .006, y + .02, z + .09, z + .41, col, "board", "k", j=.05)
        a.b(x0 + pw / 2 - .012, x0 + pw / 2 + .012, y - .002, y + .01, z + .10, z + .40, col, "wood", "k", wear=.5)
        for u in np.linspace(x0 + .065, x0 + pw - .065, bars * 2 + 1)[1:-1]:
            a.b(u - .0085, u + .0085, y, y + .018, z + .46, z + h - .08, col, "wood", "ktb", j=.07, wear=.35)
        for zz in (z + .46 + (h - .54) * q for q in (.33, .66)):
            a.b(x0 + .06, x0 + pw - .06, y + .004, y + .020, zz - .010, zz + .010, col, "wood", "klr", wear=.4)
        u = x0 + (.032 if i else pw - .032)
        a.b(u - .012, u + .012, y - .012, y - .006, z + .92, z + 1.06, "#3E3631", "paint", "", j=0)                           # 引手
    for q in ((x - .10, x + w + .10, z + h, z + h + .13), (x - .10, x, z, z + h), (x + w, x + w + .10, z, z + h)):
        a.B(q[0], q[1], -.055, .085, q[2], q[3], col, "wood", .012, j=.05)
    a.B(x - .12, x + w + .12, -.10, .09, z - .06, z + .004, "#A8A498", "stone", .012, wear=1.0)


# ============================================================================ 屋面：瓦一片片、脊一节节
SEC = ((.00, .018), (.17, .056), (.42, .012), (1.00, .014))                                          # 桟瓦的波：左边一道垄，右边一片浅谷


def tiles(a, o, u, up, W, S_, col, lo=None, hi=None, e=.345, pitch=.345, curve=0.0, mossy=.10, eave=True, th=.046, patch=.10):
    """一面坡的瓦。o 檐口左端、u 沿檐口、up 顺坡向上；lo(q)、hi(q) 是坡高 q 处的左右边界。每片 9 个三角：三折的瓦面 + 前唇。
    一片一个色：深浅、偏蓝偏褐、换过的新瓦、被水泡黑的、长青苔的；偶尔一片滑下来一点。"""
    r, u, up, o = a.rng, unit(A3(*u)), unit(A3(*up)), A3(*o)
    n = np.cross(u, up)
    lo, hi = lo or (lambda q: 0.0), hi or (lambda q: W)
    nc, nr = int(round(W / pitch)), int(math.ceil(S_ / e - .05))
    pw, sx, sh = W / nc, np.array([q[0] for q in SEC]), np.array([q[1] for q in SEC])
    s0 = float(r.integers(1, 50))
    V, F, uv, k, we = [], [], [], [], []
    for j in range(nr):
        q0, q1 = j * e, min(S_ + .01, (j + 1) * e + .025)
        for i in range(nc):
            a0, b0, a1, b1 = lo(q0 + 1e-6), hi(q0 + 1e-6), lo(q1), hi(q1)
            xl, xr = i * pw, (i + 1) * pw
            if xr <= a0 + .02 or xl >= b0 - .02:
                continue
            slip, rt = (r.uniform(.02, .05), r.normal(0, .05)) if r.random() < .006 else (0.0, r.normal(0, .006))
            c = np.full(3, r.normal(1, .055)) * (1 + patch * noise(xl, q0, s0, .55)) * A3(*(1 + r.normal(0, .016, 3)))
            t = r.random()
            c = c * A3(1.13, 1.14, 1.17) if t < .022 else c * A3(.80, .82, .86) if t < .06 else c * A3(1.04, .98, .90) if t < .12 else c
            g = np.clip((noise(xl, q0, s0 + 21, 1.1) + .10 + .25 * (1 - q0 / S_)) * 2.2, 0, 1) * mossy * r.uniform(.3, 1.6)
            c = c * (1 - g) + g * A3(.72, .92, .50)
            b, f, bk = len(V), th + r.normal(0, .003), .008
            for q, h, kk, x_ in ((q0 - slip, f, (1.0, 1.15, .98, 1.03), 0), (q1 - slip, bk, (.80, .92, .74, .80), 1)):
                bz = -curve * sin(pi * min(max(q, 0) / S_, 1.0))
                l_, h_ = (a0, b0) if x_ == 0 else (a1, max(b1, a1))
                for m in range(4):
                    x = min(max(xl + sx[m] * pw + rt * (q - q0), l_), h_)
                    V.append(o + x * u + (q + rt * sx[m] * pw * .5) * up + (h + sh[m] + bz) * n)
                    k.append(c * kk[m])
            top = [V[b + m] for m in range(4)]
            dn = -.006 if j else -.030
            V += top[1:] + [top[3] - (f + sh[3] - dn) * n, top[0] - (f + sh[0] - dn) * n]
            k += [c * .82] * 3 + [c * .45] * 2
            F += [(b + m, b + m + 1, b + 5 + m, b + 4 + m) for m in range(3)] + [(b + 12, b + 11, b + 10, b + 9, b + 8)]
            we += [0, .10, 0, .75 * r.uniform(.3, 1)]
            ou, ov = r.uniform(0, 1.2, 2)
            for m in range(3):
                uv += [(ou + sx[m] * pw, ov), (ou + sx[m + 1] * pw, ov), (ou + sx[m + 1] * pw, ov + e), (ou + sx[m] * pw, ov + e)]
            uv += [(ou, ov), (ou + .30, ov), (ou + .30, ov + .03), (ou + .12, ov + .03), (ou + .05, ov + .05)]
    a.put(K.Piece(np.array(V), F, we, np.array(uv)), "tile", col, 0, k=np.array(k), smooth=True, occ=.42)
    if eave:
        eave_row(a, o, u, up, W, col, pw, th)


def eave_row(a, o, u, up, W, col, pw, th=.046):
    """檐口的軒瓦：垂下来的弧边瓦唇，每道垄头一枚圆瓦当，当心凹一圈。"""
    z, r = A3(0, 0, 1), a.rng
    n, out = np.cross(u, up), np.cross(u, z)
    V, F, k, we = [], [], [], []
    for i in range(int(round(W / pw))):
        c, b = r.normal(1, .06), len(V)
        P = o + (i * pw) * u - .012 * up
        q = [(0, .012), (.17, .050), (.42, .008), (1.0, .010)]
        V += [P + x * pw * u + (th + h) * n + .008 * out for x, h in q[1:]] + [P + x * pw * u + d * z + .004 * out for x, d in ((1.0, -.030), (.45, -.056), (.0, -.024))]
        k += [c * 1.0] * 3 + [c * .78, c * .70, c * .78]
        F.append((b + 5, b + 4, b + 3, b + 2, b + 1, b))
        we.append(.35)
        m, cc, b = 6, P + .17 * pw * u + (th * .55) * z + .034 * out, len(V)
        t = np.arange(m) * TAU / m + pi / m
        for rr, d, f in ((.050, -.05, .8), (.050, 0, 1.10), (.026, .003, .64)):
            V += [cc + rr * (cos(q) * u + sin(q) * z) + d * out for q in t]
            k += [c * f] * m
        F += [(b + q, b + (q + 1) % m, b + m + (q + 1) % m, b + m + q) for q in range(m)] + [tuple(b + m + q for q in range(m))]
        we += [.2] * m + [.55]
        F += [tuple(b + 2 * m + q for q in range(m))]
        we += [0]
    V = np.array(V)
    a.put(K.Piece(V, F, we).box_uv(r), "tile", col, 0, k=np.array(k), occ=.5)


def ridge(a, p0, p1, col, r=.085, w=.20, tiers=2, step=.47, sag=0.0, ends=(True, True), big=1.0, snow=True):
    """瓦脊：底下 tiers 层熨斗瓦一层比一层收，上面一节节扣着冠瓦，后一节压前一节；端头立鬼瓦。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    s = unit(np.cross([0, 0, 1], d))
    z = unit(np.cross(d, s))
    n = max(2, int(round(L / step)))
    t = np.linspace(0, 1, n + 1)
    P = p0 + np.outer(t, p1 - p0) - np.outer(sag * np.sin(pi * t), [0, 0, 1])
    hh = .042
    V, F, k, we, uv = [], [], [], [], []

    def quads(A, B, c, w_, k0=1.0, k1=1.0):
        b, m = len(V), len(A)
        V.extend(list(A) + list(B))
        k.extend([c * k0] * m + [c * k1] * m)
        o_ = a.rng.uniform(0, 1.2, 2)
        for q in range(m - 1):
            F.append((b + q, b + q + 1, b + m + q + 1, b + m + q))
            we.append(w_[q % len(w_)])
            uv.extend([(o_[0] + q * .05, o_[1]), (o_[0] + q * .05 + .05, o_[1]), (o_[0] + q * .05 + .05, o_[1] + step), (o_[0] + q * .05, o_[1] + step)])
    for i in range(n):
        for e in SIDES:
            for g in range(tiers):
                c, x = a.rng.normal(1, .07) * (.92 + .04 * g), w / 2 + .035 - g * .022
                off = .5 * L / n * (g % 2) * d
                oa, ob_ = off * (i > 0), off * (i < n - 1)
                y0, y1 = g * hh - (.016 if g else .100), (g + 1) * hh
                q = [e * x * s + y0 * z, e * (x + .004) * s + (y1 - .010) * z, e * (x - .05) * s + y1 * z]
                q = q if e > 0 else q[::-1]
                quads([P[i] + oa + v - .002 * d for v in q], [P[i + 1] + ob_ + v for v in q], c, (.15, .7) if e > 0 else (.7, .15))
    q0 = tiers * hh
    a_ = np.linspace(-.25, pi + .25, 5)
    for i in range(n):                                                                              # 冠瓦
        c = a.rng.normal(1, .07) * 1.03
        A, B = [P[i] - .02 * d + (r * 1.10) * (cos(q) * s + sin(q) * z) + (q0 + .012) * z for q in a_], [P[i + 1] + (r * .95) * (cos(q) * s + sin(q) * z) + (q0 + .004) * z for q in a_]
        A0 = [P[i] - .02 * d + (r * .90) * (cos(q) * s + sin(q) * z) + q0 * z for q in a_]
        quads(A, B, c, (0,), 1.06, .88)
        quads(A0, A, c, (.8,), .5, 1.0)
    V = np.array(V)
    out = lambda f: V[list(f)].mean(0)
    ax = lambda c: p0 + np.dot(c - p0, d) * d + z * (q0 * .5) - np.outer(1, [0, 0, 1])[0] * .15
    G = []
    for f, i in zip(F, range(len(F))):
        nn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        c = out(f)
        ref = (c - ax(c)) - np.dot(c - ax(c), d) * d
        if abs(np.dot(unit(nn), d)) > .7:
            ref = -d
        if np.dot(nn, ref) < 0:
            f = f[::-1]
            uv[4 * i:4 * i + 4] = uv[4 * i:4 * i + 4][::-1]
        G.append(f)
    a.put(K.Piece(V, G, we, np.array(uv)), "tile", col, 0, k=np.array(k), smooth=True, occ=.5)
    for on, q, dd in ((ends[0], P[0], -d), (ends[1], P[-1], d)):
        if on:
            ogre(a, q, dd, z, col, q0 + r, w, big)
    if snow:
        hip = not ends[0]
        a.sn.bar(P[0] - d * .05 + z * (q0 + r * .45), P[-1] + d * .05 + z * (q0 + r * .45), r * (5.0 if hip else 3.3), r * 1.05 + .07, drop=.15 if hip else .05, sides=7 if hip else 5)


def ogre(a, p, d, z, col, h, w, s=1.0):
    """鬼瓦：卷着两撇云脚的盾形，当中一颗珠，顶上一根鸟衾。"""
    side = unit(np.cross(z, d))
    M_ = np.stack([side, -d, z], 1)                                                                   # 局部 -y 朝外
    if np.linalg.det(M_) < 0:
        M_[:, 0] *= -1
    k = s * w / .20
    with a.at(p + d * .045, R=M_):
        half = [(0, h + .12 * k), (.075 * k, h + .05 * k), (.12 * k, h - .06 * k), (.15 * k, .02), (.21 * k, -.03 * k), (.14 * k, -.085 * k), (.07 * k, -.05 * k)]
        O = np.array([(x, z_) for x, z_ in half] + [(-x, z_) for x, z_ in half[:0:-1]])
        c, n = O.mean(0), len(O)
        V = np.concatenate([np.stack([c[0] + (O[:, 0] - c[0]) * f, np.full(n, y), c[1] + (O[:, 1] - c[1]) * f], 1) for f, y in ((1, .05), (1, -.030), (.80, -.052))])
        F = [(g * n + i, g * n + n + i, g * n + n + (i + 1) % n, g * n + (i + 1) % n) for g in range(2) for i in range(n)] + [tuple(2 * n + i for i in range(n))[::-1], tuple(range(n))]
        a.put(K.Piece(V, F, [.1] * n + [.8] * n + [0, 0]).box_uv(a.rng), "tile", col, .03, k=np.repeat([.8, 1.08, .92], n), occ=.5)
        a.orb(0, -.050, c[1] + .02 * k, .040 * k, .024, .040 * k, col, "tile", 6, 4)
        a.tube([(0, .03, h + .075 * k), (0, -.075, h + .090 * k)], [.034 * k, .038 * k], col, "tile", 6)


def gutter(a, p0, p1, col="#8A857B", r=.058, fall=.02, leaf=True):
    """半圆檐沟：开口朝上，里外两面都看得见；一只只铁钩托着，沟里落了叶、长了草。"""
    p0, p1 = A3(*p0), A3(*p1)
    d = unit(p1 - p0)
    L, s = float(np.linalg.norm(p1 - p0)), unit(np.cross(d, [0, 0, 1]))
    t = np.linspace(pi, TAU, 4)
    sec = [(r * cos(q), r * sin(q)) for q in t] + [(r * .86 * cos(q), r * .86 * sin(q) + .004) for q in t[::-1]]
    m = max(1, int(L / 3))
    rings = [[p0 + d * L * q - A3(0, 0, fall * q) + x * s + y * A3(0, 0, 1) for x, y in sec] for q in np.linspace(0, 1, m + 1)]
    p = PG.loft(rings)
    p.wear[:8 * m] = np.tile([0, .1, 0, .9, 0, 0, 0, .9], m)
    a.put(p, "sheet", col, .02, occ=.6)
    for x in np.arange(.35, L, 1.5):
        c = p0 + d * x - A3(0, 0, fall * x / L)
        a.tube([c + s * (r + .006) + A3(0, 0, .012), c + s * r * .6 - A3(0, 0, r * .98), c - s * r * .6 - A3(0, 0, r * .98), c - s * (r + .012) + A3(0, 0, .05)], .007, IRON, "paint", 3, caps=False)
    if leaf:
        for x in a.rng.uniform(.2, L - .2, 2):
            c = p0 + d * x - A3(0, 0, fall * x / L + r * .45)
            R.blades(a, *c, 4, .14, .012, GRASS, .8, .01, 2, .5, .010)


def spout(a, p, wallp, z1, col="#8A857B", r=.034, out=(0, -1)):
    """落水管：檐沟底下的集水斗，弯过来贴墙，一路抱箍，末端撇向排水沟；背后的墙有一道潮痕。"""
    (x, y, z), (wx, wy) = p, wallp
    a.turn([(.032, -.13), (.062, -.03), (.066, .01), (.040, -.02)], x, y, z - .05, col, "sheet", 7)
    zz = z - .17
    a.tube([(x, y, zz + .02), (x, y, zz - .05), (x + (wx - x) * .2, y + (wy - y) * .2, zz - .12), (x + (wx - x) * .8, y + (wy - y) * .8, zz - .34), (wx, wy, zz - .42), (wx, wy, zz - .60)], r, col, "sheet", 6, caps=False)
    a.tube([(wx, wy, zz - .58), (wx, wy, (zz + z1) / 2), (wx, wy, z1 + .14), (wx + out[0] * .02, wy + out[1] * .02, z1 + .06), (wx + out[0] * .12, wy + out[1] * .12, z1)], r, col, "sheet", 6)
    for q in np.arange(z1 + .5, zz - .5, 1.05):
        a.b(wx - r - .012, wx + r + .012, wy - r - .012, wy + r + .012, q, q + .035, col, "sheet", "")


def rafters(a, x0, x1, y0, y1, z, dz, w=.055, t=.070, step=.45, col="#8A6C52"):
    """椽子：从墙边 y1 伸到檐口 y0，z 是檐口那头的高度，dz 是到墙边升多少。椽头涂白。"""
    n = max(2, int(round((x1 - x0) / step)))
    for x in np.linspace(x0, x1, n + 1):
        a.bar((x, y0, z), (x, y1, z + dz), w, t, col, "wood", j=.06, wear=.35, caps=False)
        P = [(x - w / 2, y0, z - t / 2), (x + w / 2, y0, z - t / 2), (x + w / 2, y0, z + t / 2), (x - w / 2, y0, z + t / 2)]
        a.put(T.quad(*(P if y0 < y1 else P[::-1])), "paint", "#E3DCCB", .02)


def soffit(a, x0, x1, y0, y1, ov, z, col="#D9D0BC", fascia="#6E5A4A", t=.17, mat="paint", batten=.91, raft=None):
    """箱形檐底：板子、压条、一格格通风口，外圈封檐板；转角 45 度接缝。x0..y1 是墙，z 是封檐板上沿。"""
    X0, X1, Y0, Y1, zb = x0 - ov, x1 + ov, y0 - ov, y1 + ov, z - t + .02
    for (t_, yaw, L) in ((( x0, y0, 0), 0, x1 - x0), ((x1, y0, 0), pi / 2, y1 - y0), ((x1, y1, 0), pi, x1 - x0), ((x0, y1, 0), -pi / 2, y1 - y0)):
        with a.at(t_, yaw):
            n = 5
            q = np.linspace(0, 1, n + 1)
            V = [(L * v, .02, zb) for v in q] + [(-ov + (L + 2 * ov) * v, -ov, zb) for v in q]
            a.put(K.Piece(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]).box_uv(a.rng), mat, col, 0, k=np.r_[np.full(n + 1, .90), np.full(n + 1, 1.03)], occ=.7)
            for u in np.arange(-ov + .22, L + ov - .15, .46) if raft else ():                              # 露明的椽子，转角处斜着短下去
                b = -max(0.0, -u, u - L)
                if b > -ov + .12:
                    a.bar((u, -ov + .03, zb - .030), (u, b, zb - .030), .058, .072, raft, "wood", j=.06, wear=.35, caps=False)
                    a.put(T.quad((u - .029, -ov + .03, zb - .066), (u + .029, -ov + .03, zb - .066), (u + .029, -ov + .03, zb + .006), (u - .029, -ov + .03, zb + .006)), "paint", "#E3DCCB", .02)
            if raft:
                a.beam((-ov, -ov, z - t / 2), (L + ov, -ov, z - t / 2), .045, t, fascia, "wood", segs=max(3, int(L / 1.6)))
                continue
            for u in np.arange(batten * .5, L, batten):
                a.b(u - .014, u + .014, -ov + .03, -.01, zb - .012, zb, fascia, "wood", "tkf", j=.03)
            for u in np.arange(batten, L - .3, batten * 2):
                a.b(u - .15, u + .15, -ov * .62, -ov * .38, zb - .006, zb, "#8E8A80", "paint", "t", j=.0)
                for i in range(2):
                    a.b(u - .14, u + .14, -ov * .57 + i * ov * .09, -ov * .57 + i * ov * .09 + .018, zb - .012, zb - .006, "#C9C5B8", "paint", "tlr", j=0)
            a.beam((-ov, -ov, z - t / 2), (L + ov, -ov, z - t / 2), .045, t, fascia, "wood", segs=max(3, int(L / 1.6)))


# ============================================================================ 墙上、墙边的东西
def pole(a, x, z0, z1, y=-.03, col="#B9B6AB", r=.014):
    a.tube([(x, y, z0), (x, y, z1)], r, col, "paint", 5)
    for z in np.arange(z0 + .25, z1, .7):
        a.b(x - .028, x + .028, y - r - .004, 0, z, z + .022, col, "paint", "k")


def emeter(a, x, z=1.5, top=None):
    """电表：木底板、玻璃圆罩里转盘和数字、电线管从檐下进来，旁边一只分线盒。"""
    a.B(x - .15, x + .15, -.030, 0, z - .06, z + .40, "#8E7358", "wood", .008)
    a.rbox(x - .11, x + .11, -.10, -.028, z, z + .33, .02, "#D3D2C8", "paint", 2, .008)
    a.turn([(.080, 0), (.084, .012), (.070, .030)], x, -.098, z + .20, "#9FA8A6", "paint", 14, rot=(pi / 2, 0, 0))
    a.disc("meter", (x, -.122, z + .20), .070, 14)
    a.b(x - .055, x + .055, -.106, -.098, z + .03, z + .085, "#F1EEE2", "paint", "k", j=0)
    if top:
        pole(a, x - .04, z + .33, top, -.05)
        pole(a, x + .05, z - .55, z, -.05)
    a.rbox(x + .22, x + .36, -.075, 0, z + .04, z + .24, .012, "#C6C4BA", "paint", 1, .006)
    a.tube([(x + .11, -.05, z + .14), (x + .22, -.05, z + .14)], .010, "#B9B6AB", "paint", 5)


def gasmeter(a, x, z=.55):
    """煤气表：圆角灰铁盒、液晶窗，两根黄管带阀门。"""
    a.rbox(x - .10, x + .10, -.17, -.02, z, z + .24, .03, "#D3D1C6", "paint", 2, .012)
    a.pic("lcd", [(x - .065, -.1705, z + .07), (x + .065, -.1705, z + .07), (x + .065, -.1705, z + .20), (x - .065, -.1705, z + .20)])
    for e in SIDES:
        a.tube([(x + e * .055, -.095, z + .23), (x + e * .055, -.095, z + .34), (x + e * .11, -.05, z + .39), (x + e * .11, -.035, .05)], .013, "#C9B98A", "paint", 6)
        a.b(x + e * .055 - .022, x + e * .055 + .022, -.118, -.072, z + .27, z + .295, "#B5432F" if e < 0 else "#8E8B80", "paint", "")


def gas(a, x, y, z=0.0, n=2, yaw=0.0):
    """液化气瓶一对：钢瓶带护圈和底裙，腰上一根防倒链，减压阀、软管接到墙上；底下垫一块水泥板。"""
    with a.at((x, y, z), yaw):
        w = .20 + (n - 1) * .40
        a.B(-.24, w + .02, -.24, .22, -.10, .04, CONC, "stone", .015)
        for i in range(n):
            u, c = i * .40, ("#B4B7B4", "#A9ADAC")[i % 2]
            a.turn([(.150, .04), (.152, .075), (.180, .11), (.184, .16), (.184, .92), (.170, 1.00), (.110, 1.06), (.050, 1.075)], u, 0, 0, c, "sheet", 10)
            a.turn([(.084, 1.05), (.088, 1.20), (.080, 1.20), (.078, 1.06)], u, 0, 0, c, "sheet", 8)
            a.turn([(.024, 1.07), (.030, 1.15), (.001, 1.155)], u, 0, 0, "#C9A256", "paint", 6)
            a.turn([(.187, .60), (.187, .705)], u, 0, 0, "#C96A4E", "paint", 10)
        for zz in (.78,):
            a.tube([(-.19, .19, zz)] + [(q, -.192 + .02 * abs(sin(q * 8)), zz - .02 * abs(sin(q * 7))) for q in np.linspace(-.10, w - .10, 7)] + [(w - .01, .19, zz)], .007, "#8E8B80", "paint", 4)
        for i in range(n):
            a.tube([(i * .40, -.03, 1.14), (i * .40 + .03, .08, 1.25), (w / 2 - .1, .16, 1.32)], .010, "#D9A05A", "cloth", 5)
        a.B(w / 2 - .17, w / 2 - .03, .10, .22, 1.26, 1.38, "#8FA39E", "paint", .01)
        a.tube([(w / 2 - .1, .17, 1.38), (w / 2 - .1, .19, 1.62)], .012, "#C9B98A", "paint", 5)
        for i in range(n):
            a.sn.cap(i * .40, 0, 1.19, .10, .10, 8)


def ac(a, x, y, z, yaw=0.0, feet=True, pipe_=1.9, side=1, snow=True):
    """空调外机：圆角机壳、风扇罩、侧面百叶，垫着两块水泥脚；包好的管从侧面拐上墙，用抱箍卡住，头上一个帽，滴水软管拖在地上。"""
    with a.at((x, y, z), yaw):
        h0 = .10 if feet else .0
        a.rbox(-.40, .40, -.150, .150, h0, h0 + .58, .030, "#DAD8CD", "paint", 1, .014)
        a.pic("fan", [(-.345, -.1515, h0 + .055), (.125, -.1515, h0 + .055), (.125, -.1515, h0 + .525), (-.345, -.1515, h0 + .525)])
        ring(a, -.345, h0 + .055, .47, .47, [(.012, -.150), (.012, -.164), (-.004, -.164), (-.012, -.152)], "#C9C7BC", "paint", [.1, .6, .1])
        for i in range(5):
            a.b(.19, .36, -.156, -.148, h0 + .30 + i * .042, h0 + .315 + i * .042, "#A9A79C", "paint", "k", j=0)
        a.b(.20, .35, -.155, -.148, h0 + .09, h0 + .16, "#F0EEE4", "paint", "k", j=0)
        a.b(-.40, .40, -.156, .156, h0 + .575, h0 + .592, "#C6C4B8", "paint", "", wear=.6)
        if feet:
            for q in (-.28, .28):
                a.B(q - .07, q + .07, -.21, .19, .0, h0, CONC, "stone", .012)
        e = side
        yb = .255                                                                                       # 墙面大约在外机背后 0.28
        P = [(e * .40, .06, h0 + .20), (e * .47, .08, h0 + .20), (e * .50, .16, h0 + .26), (e * .50, yb - .03, h0 + .45), (e * .50, yb - .03, pipe_ - .1), (e * .50, yb + .02, pipe_)]
        a.tube(P, .034, "#E2DCC8", "cloth", 7, k=np.repeat([1, .9, 1.02, .92, 1.03, .95], 7))
        for zz in np.arange(h0 + .7, pipe_ - .2, .55):
            a.b(e * .50 - .055, e * .50 + .055, yb - .072, yb + .02, zz, zz + .022, "#B9B6AB", "paint", "k")
        a.turn([(.075, 0), (.070, .025), (.040, .045), (.001, .048)], e * .50, yb + .02, pipe_, "#D9D6CB", "paint", 10, rot=(pi / 2, 0, 0))
        a.tube([(e * .47, .06, h0 + .16), (e * .50, .02, h0 + .02), (e * .54, -.12, .015), (e * .50, -.30, .012)], .010, "#C9CBC2", "cloth", 5)
        if snow:
            a.sn.flat(-.40, .40, -.15, .15, h0 + .59, .13)


def hood(a, x, z, s=1.0, grease=True):
    """抽油烟机的墙外罩：半圆风帽、百叶、底下一片油渍。"""
    if grease:
        blotch(a, x, z - .30 * s, .34 * s, .52 * s, (.80, .73, .62), soft=1.0)
        streak(a, x + .02, z - .2, .12, .8, (.70, .62, .50))
    a.rbox(x - .15 * s, x + .15 * s, -.17, 0, z - .14 * s, z + .15 * s, .07 * s, "#D3D1C6", "paint", 3, .015)
    for i in range(4):
        a.extr([(-.171, z + (-.10 + i * .055) * s), (-.185, z + (-.118 + i * .055) * s), (-.171, z + (-.070 + i * .055) * s)], x - .11 * s, x + .11 * s, "paint", "#B4B2A6", [.5, 0, 0])
    a.sn.flat(x - .13 * s, x + .13 * s, -.16, -.01, z + .145 * s, .07)


def vent(a, x, z, s=.09):
    """圆形换气口，带三道斜百叶。"""
    a.turn([(s, 0), (s * 1.02, .018), (s * .82, .030), (s * .80, .014), (.001, .012)], x, 0, z, "#CFCDC2", "paint", 12, rot=(pi / 2, 0, 0))
    for i in range(3):
        w = s * (.62, .76, .62)[i]
        a.b(x - w, x + w, -.034, -.016, z + (i - 1) * s * .42 - .006, z + (i - 1) * s * .42 + .010, "#B9B7AC", "paint", "k", j=0)


def underfloor(a, x, z=.16, w=.34, h=.13):
    """床下通风口：铁格子嵌在基础里。"""
    a.b(x - w / 2, x + w / 2, -.052, -.046, z - h / 2, z + h / 2, "#3E3C38", "stone", "k", j=0)
    ring(a, x - w / 2, z - h / 2, w, h, [(.016, -.045), (.016, -.060), (0, -.060), (0, -.050)], "#7E7B72", "paint", [.2, .8, .1])
    for u in np.linspace(x - w / 2, x + w / 2, 7)[1:-1]:
        a.b(u - .007, u + .007, -.056, -.050, z - h / 2, z + h / 2, "#6A675F", "paint", "ktblr", j=0)


def footing(a, x0, x1, y0, y1, h=.36, col=CONC, d=.045, mat="stone", vents=True, skip=()):
    """混凝土基础：分段的模板缝、麻面、水渍和苔，嵌着通风铁格；外面一圈浅排水沟，沟边长草。"""
    for (t_, yaw, L), k in zip(T.sides(x0 - d, x1 + d, y0 - d, y1 + d).values(), "FRBL"):
        with a.at(t_, yaw):
            wall(a, L, -.20, h, col, (), mat, .55, damp=1.3, eave=False, zpts=(.03, .16))
            a.extr([(0, h - .020), (-.0, h - .012), (.018, h + .002), (.05, h + .002), (.05, h - .02)], 0, L, mat, col, [.6, .9, .1, 0, 0], caps=False)
            for u in np.arange(1.82, L - .5, 1.82):
                a.b(u - .006, u + .006, -.003, .0, -.05, h - .015, "#8A867B", mat, "ktb", j=0)
            for u in np.arange(.9, L - .4, 2.73):
                q = u + a.rng.normal(0, .1)
                if vents and k not in skip:
                    with a.at((0, d + .002, 0)):
                        underfloor(a, q, h * .48, h=min(.13, h * .4))
            for _ in range(int(L / 1.6)):
                moss(a, a.rng.uniform(.1, L - .1), .0, .5, .10, 5)
                streak(a, a.rng.uniform(.1, L - .1), h - .02, .10, h - .06, (.80, .80, .74))


def blooms(a, x, y, z, n, rad, tall, cols, size=.04, lean=.5, stem="#6F8F55", eye="#F0C65A"):
    """一把五瓣花：花瓣一片片微微上翘，花心一点黄，细茎。每朵 12 个三角。"""
    r = a.rng
    cols = cols if isinstance(cols, (list, tuple)) else (cols,)
    for i in range(n):
        t, q = i * 2.39996 + r.uniform(-.2, .2), math.sqrt((i + .5) / n)
        c = A3(x + cos(t) * q * rad, y + sin(t) * q * rad, z + tall * (1 - .30 * q * q) * r.uniform(.88, 1.08))
        nn = unit(A3((c[0] - x) * lean / max(rad, .01), (c[1] - y) * lean / max(rad, .01) - .25, 1.0))
        u = unit(np.cross(nn, A3(.3, 1, .1)))
        v, s, V, F, k = np.cross(nn, u), size * r.uniform(.8, 1.2), [], [], []
        for m in range(5):
            g = m * TAU / 5 + t
            d, e = u * cos(g) + v * sin(g), -u * sin(g) + v * cos(g)
            V += [c, c + s * (.62 * d - .36 * e) + nn * s * .10, c + s * 1.02 * d + nn * s * .22, c + s * (.62 * d + .36 * e) + nn * s * .10]
            F.append((m * 4, m * 4 + 1, m * 4 + 2, m * 4 + 3))
            k += [.72, 1.0, 1.05, 1.0]
        N_ = np.tile(unit(nn + A3(0, 0, .5)), (20, 1))
        a.put(K.Piece(V, F), "plant", cols[i % len(cols)], .05, sway=.008, k=k, nrm=N_)
        a.put(K.Piece([c + nn * s * .10 + s * .20 * (u * cos(g) + v * sin(g)) for g in (0, 2.1, 4.2)], [(0, 1, 2)]), "plant", eye, 0, sway=.008, nrm=N_[:3])
        a.put(K.Piece([(x + (c[0] - x) * .3 - .004, y + (c[1] - y) * .3, z), (x + (c[0] - x) * .3 + .004, y + (c[1] - y) * .3, z), tuple(c)], [(0, 1, 2)]), "plant", stem, .05, sway=[0, 0, .008])


def weeds(a, x0, x1, y, n=9, h=.20, flowers=("#F3EFE4", "#F3D25E", "#E9A9B4", "#9FB2DA"), y1=None):
    """墙根的杂草和小花：几片细叶一簇，零星开花，随风动。"""
    r = a.rng
    for i in range(int(round(n * .52))):
        x, yy = r.uniform(x0, x1), y + (r.uniform(-.10, .02) if y1 is None else r.uniform(0, y1 - y))
        t = r.random()
        if t < .62:
            R.blades(a, x, yy, 0, int(r.integers(3, 6)), h * r.uniform(.6, 1.5), .016, GRASS, .75, .012, 2, .7, .022)
        elif t < .84:                                                                                 # 蒲公英似的一丛
            R.blades(a, x, yy, 0, 6, h * .55, .034, LEAF, 1.05, .01, 2, .5, .010)
            blooms(a, x, yy, 0, 2, .055, h * 1.0, (flowers[int(r.integers(len(flowers)))],), .022)
        else:
            T.bush(a, (x, yy, h * .30), (h * .55, h * .40, h * .38), 14, GRASS, .055, .010, flowers[int(r.integers(len(flowers)))])


def mossy(a, x, y, n=4, s=.07, z=0.0):
    """贴地的青苔垫。"""
    r = a.rng
    for i in range(n):
        q = s * r.uniform(.5, 1.2)
        a.orb(x + r.normal(0, s * 1.6), y + r.normal(0, s * .7), z, q, q * .8, q * .30, ("#7E9450", "#8FA35C", "#6E8648")[i % 3], "cloth", 6, 4, .05)


def pot(a, x, y, z=0.0, r=.13, h=.22, col="#B96F4E", tall=.34, kind="bush", flower=None, n=20):
    """盆栽：陶盆带厚沿和水渍，底下一只托盘。kind：bush 一团、blade 长叶、mum 顶着一片花、pine 小松、rose 攀着小架。"""
    m = 7 if r < .10 else 9
    k = np.repeat([.74, 1, 1.06, 1.04, .8], m)
    a.turn([(r * .70, 0), (r * .98, h * .82), (r * 1.14, h * .83), (r * 1.12, h), (r * .88, h * .97)], x, y, z, col, "paint" if col != "#B96F4E" else "stone", m, k=k)
    a.put(T.disc((x, y, z + h * .93), r * .95, 8, "z"), "stone", "#6B5240", 0)
    zt = z + h
    if kind == "bush":
        T.bush(a, (x, y, zt + tall * .36), (r * 1.25, r * 1.25, tall * .55), n * 2, LEAF, .10, .016, flower[0] if isinstance(flower, (list, tuple)) else flower)
    elif kind == "blade":
        R.blades(a, x, y, zt - .03, max(7, n // 2), tall * 1.25, .045, LEAF, .8, .02, 3, .6, .018)
    elif kind == "mum":
        T.bush(a, (x, y, zt + tall * .25), (r * 1.2, r * 1.2, tall * .34), n, LEAF, .085, .012)
        blooms(a, x, y, zt, n // 2 + 1, r * 1.25, tall * .85, flower if isinstance(flower, (list, tuple)) else (flower or "#E07B8B",), .040)
    elif kind == "pine":
        a.tube([(x, y, zt - .03), (x + .03, y, zt + tall * .3), (x - .03, y + .01, zt + tall * .6), (x + .02, y, zt + tall * .85)], [.020, .017, .013, .008], "#6E5842", "wood", 5)
        for u, zz, s in ((.08, .38, .9), (-.09, .62, .8), (.02, .92, .7)):
            T.bush(a, (x + u, y, zt + tall * zz), (.11 * s, .10 * s, .045), 16, ("#5E8450", "#6E9258", "#527846"), .055, .006)
    elif kind == "rose":
        for e in SIDES:
            a.bar((x + e * r * .7, y, zt - .04), (x + e * r * .5, y, zt + tall * 1.5), .010, None, "#A5845C", "wood")
        for q in (.4, .8, 1.2):
            a.bar((x - r * .7, y, zt + tall * q), (x + r * .7, y, zt + tall * q), .008, None, "#A5845C", "wood")
        T.bush(a, (x, y, zt + tall * .7), (r * 1.1, .09, tall * .85), n * 2, LEAF, .085, .014)
        blooms(a, x, y - .06, zt + tall * .2, 7, r * 1.1, tall * 1.1, (flower or "#D9667A",), .045)


def shirt(a, x, y, z, w=.46, h=.58, col="#F1EDE2", sway=.05, stripe=None, hanger=True):
    """挂在衣架上的 T 恤：领口、袖子、下摆，前后两层布，带几道竖褶。"""
    r = a.rng
    f = r.uniform(0, 6)
    n = 6
    rows = ((0, .17, .0), (.05, .40, .0), (.16, .46, .0), (.34, .42, .0), (.68, .43, .0), (1.0, .46, .0))
    for e in SIDES:
        V = [(x + (2 * i / n - 1) * hw * w, y + e * (.022 + .018 * sin(i * 1.7 + f + t * 2) * t) + .02 * sin(i * 2.3 + f) * t, z - .03 - t * h - (.030 * (1 - abs(2 * i / n - 1)) if t == 0 else 0) - .012 * sin(i * 1.9 + f) * (t == 1)) for t, hw, _ in rows for i in range(n + 1)]
        q = n + 1
        F = [(j * q + i, (j + 1) * q + i, (j + 1) * q + i + 1, j * q + i + 1)[::1 if e < 0 else -1] for j in range(len(rows) - 1) for i in range(n)]
        k = np.array([(1.05 if i % 2 else .93) * (.97 if j == 0 else 1) * ((.62 if stripe and j in (2, 3) else 1)) for j in range(len(rows)) for i in range(n + 1)])
        a.put(K.Piece(V, F).box_uv(r), "cloth", col, .02, k=k, sway=np.repeat([t * sway for t, _, _ in rows], n + 1), smooth=True)
    for s in SIDES:                                                                                   # 袖子
        P = [(x + s * .40 * w, z - .03 - .05 * h), (x + s * .74 * w, z - .03 - .30 * h), (x + s * .60 * w, z - .03 - .40 * h), (x + s * .43 * w, z - .03 - .24 * h)]
        for e in SIDES:
            V = [(u, y + e * .020 - .004 * i, v) for i, (u, v) in enumerate(P)]
            a.put(K.Piece(V, [(0, 1, 2, 3)[::1 if (e > 0) == (s > 0) else -1]]).box_uv(r), "cloth", col, .03, k=[.95, 1.03, 1.0, .88], sway=np.array([.1, .4, .4, .2]) * sway)
    if hanger:
        a.tube([(x - .40 * w, y, z - .055), (x, y, z - .015), (x + .40 * w, y, z - .055)], .006, "#6F9FB0", "paint", 4)
        a.tube([(x, y, z - .015), (x, y, z + .02), (x + .012, y, z + .035)], .004, "#A9ACA8", "paint", 3)


def towel(a, x, y, z, w=.34, h=.62, col="#F1EDE2", fab=None, sway=.05, pegs=True):
    """搭在竿上的毛巾：前长后短，过竿时拱一下；夹两只夹子。"""
    r, f = a.rng, a.rng.uniform(0, 6)
    hb = h * r.uniform(.45, .8)
    path = [(-.016, -h), (-.018, -h * .5), (-.018, -.04), (-.012, .010), (.0, .020), (.012, .010), (.018, -.04), (.018, -hb)]
    nu = 4
    V = [(x + (i / nu) * w + .006 * sin(j + f), y + py * (1 + .4 * sin(i * 2 + f) * (abs(pz) > .1)) + (.016 * sin(i * 2.1 + f) if j == 0 else 0), z + pz) for j, (py, pz) in enumerate(path) for i in range(nu + 1)]
    q = nu + 1
    F = [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(len(path) - 1) for i in range(nu)]
    sw = np.repeat([sway * min(1, abs(pz) / h) if pz < 0 else 0 for _, pz in path], q)
    p = K.Piece(V, F)
    if fab:
        arc = np.r_[0, np.cumsum([math.hypot(b[0] - c[0], b[1] - c[1]) for b, c in zip(path, path[1:])])]
        st = np.array([[(i / nu * w / .5) % 1.0, arc[j] / .5] for j in range(len(path)) for i in range(q)])
        Q = np.array([st[list(f_)] for f_ in F])
        Q = Q - np.floor(Q.mean(1, keepdims=True))
        p.uv = cuv(fab, Q.reshape(-1, 2))
        a.put(p, "pane", "#FFFFFF", 0, sway=sw)
        a.put(K.Piece(np.array(V) * [1, .5, 1] + [0, y * .5, 0], [g[::-1] for g in F]).box_uv(r), "cloth", "#E9E4D8", 0, sway=sw)
    else:
        a.put(p.box_uv(r), "cloth", col, .03, sway=sw, k=np.repeat([.96, 1, 1.04, 1.06, 1.06, 1.03, .96, .92], q), smooth=True)
    if pegs:
        for u in (.12, .88):
            a.b(x + u * w - .007, x + u * w + .007, y - .024, y + .024, z - .045, z + .032, ("#E58A5A", "#6FA3C0", "#F0C95A")[int(r.integers(3))], "paint", "", j=0)


def socks(a, x, y, z, col="#EDE7DA"):
    for e in SIDES:
        u = x + e * .045
        a.put(T.box(u - .028, u + .028, y - .010, y + .010, z - .20, z - .01, "", 0, a.rng), "cloth", col, .02, sway=.03)
        a.put(T.box(u - .028, u + .085, y - .010, y + .010, z - .26, z - .20, "", 0, a.rng), "cloth", ("#C96A5A", "#5B87A0")[int(a.rng.integers(2))], .02, sway=.035)


QUILTS = (("c_rose", "#FFFFFF"), ("c_navy", "#FFFFFF"), ("c_sage", "#FFFFFF"), ("c_rose", "#CFE0EC"), ("c_lace", "#F2D3CC"), ("c_navy", "#F0B7A2"), ("c_lace", "#F4E3B0"))
CLOTHES = ("#F3EFE4", "#A9C4D4", "#E2B4AC", "#E4CD8E", "#B9CBA6", "#7F97B8", "#D98C6A")


def line(a, x0, x1, y, z, seed=0, sway=.05, r=.014, kinds=None):
    """一竿晾着的东西：T 恤、毛巾、袜子、花布，挨着但不重样。"""
    a.tube([(x0, y, z), (x1, y, z)], r, "#C9CDCB", "paint", 6)
    rr, x = a.rng, x0 + .18
    kinds = kinds or [("s", "t", "t", "k", "f")[int(rr.integers(5))] for _ in range(20)]
    for kd in kinds:
        c = CLOTHES[int(rr.integers(len(CLOTHES)))]
        w = dict(s=.62, t=.36, k=.20, f=.48)[kd] * rr.uniform(.92, 1.08)
        if x + w > x1 - .10:
            break
        if kd == "s":
            shirt(a, x + w / 2, y, z - .02, w * .72, rr.uniform(.50, .64), c, sway, rr.random() < .3)
        elif kd == "t":
            towel(a, x, y, z, w, rr.uniform(.42, .70), c, None, sway)
        elif kd == "f":
            towel(a, x, y, z, w, rr.uniform(.62, .86), c, ("c_rose", "c_navy", "c_amber")[int(rr.integers(3))], sway)
        else:
            socks(a, x + w / 2, y, z, c)
        x += w + rr.uniform(.03, .09)


def futon(a, x, y, z, w=.95, h=.62, fab="c_rose", back=.42, t=.055, out=-1):
    """搭在栏杆上晒的被子：鼓鼓的厚边，前后垂下，两只大夹子。y、z 是栏杆顶。"""
    r = a.rng
    s = out
    mid = [(s * (.075 + t * .5), -h), (s * (.070 + t * .5), -h * .55), (s * .070, -.06), (s * .035, .028), (0, .040), (-s * .035, .028), (-s * .060, -.06), (-s * .065, -back)]
    nu, f = 6, r.uniform(0, 6)
    P = np.array(mid)
    nn = np.stack([np.gradient(P[:, 1]), -np.gradient(P[:, 0])], 1)
    nn = unit(nn) * (-1 if s < 0 else 1)
    q = nu + 1
    fat = np.array([.25] + [1.0 + .25 * (i % 2) for i in range(nu - 1)] + [.25])
    O = [(x + i / nu * w, y + p[0] + o[0] * t * fat[i], z + p[1] + o[1] * t * fat[i] + .006 * sin(i * 2 + f)) for p, o in zip(P, nn) for i in range(q)]
    I = [(x + i / nu * w, y + p[0], z + p[1]) for p in P for i in range(q)]
    m = len(P)
    F = [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(m - 1) for i in range(nu)]
    F = F if s < 0 else [g[::-1] for g in F]
    p = K.Piece(O, F)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    st = np.array([[i / nu * w / .7, arc[j] / .7] for j in range(m) for i in range(q)])
    Q = np.array([st[list(g)] for g in p.F])
    Q = Q - np.floor(Q.mean(1, keepdims=True))
    p.uv = cuv(fab, Q.reshape(-1, 2))
    k = np.tile(np.where(np.arange(q) % 2, 1.06, .93), m)
    a.put(p, "pane", "#FFFFFF", 0, k=k, smooth=True)
    a.put(K.Piece(I, [g[::-1] for g in F]).box_uv(r), "cloth", "#EFE9DC", 0)
    n = m * q
    V = np.array(O + I)
    rim = [[j * q for j in range(m)], [j * q + nu for j in range(m)], list(range(q)), [(m - 1) * q + i for i in range(q)]]
    G = [(b[i], b[i + 1], b[i + 1] + n, b[i] + n) for b in rim for i in range(len(b) - 1)]
    G = [g if np.dot(np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]), V[list(g)].mean(0) - V.mean(0)) > 0 else g[::-1] for g in G]
    a.put(K.Piece(V, G).box_uv(r), "cloth", "#F3EEE2", 0)
    for u in (.18, .82):
        a.b(x + u * w - .022, x + u * w + .022, y - .115, y + .100, z - .05, z + .085, ("#E58A5A", "#6FA3C0")[u > .5], "paint", "b", j=0, wear=.4)


def kaki(a, x, y, z, n=7, sway=.012):
    """檐下一串柿饼：草绳上一对一对。"""
    a.bar((x, y, z), (x, y, z - .10 - n * .095), .006, None, "#C9B07A", "cloth", caps=False, sway=0)
    for i in range(n):
        s = a.rng.uniform(.9, 1.1)
        a.orb(x + (.012 if i % 2 else -.012), y, z - .13 - i * .095, .036 * s, .034 * s, .033 * s, ("#D9762E", "#C9641F", "#E08A3E", "#B5561E")[i % 4], "paint", 7, 5, .05, sway=sway * i / n)
        a.b(x - .014, x + .014, y - .014, y + .014, z - .103 - i * .095, z - .095 - i * .095, "#7E8A4E", "cloth", "bkr", j=.05, sway=sway * i / n)


def chime(a, x, y, z):
    """风铃。"""
    a.bar((x, y, z), (x, y, z - .10), .003, None, "#B5432F", "cloth")
    a.turn([(.045, 0), (.048, .030), (.036, .062), (.010, .072)], x, y, z - .17, "#A9CBD6", "paint", 10)
    a.bar((x, y, z - .10), (x, y, z - .26), .003, None, "#B5432F", "cloth", sway=.01)
    a.pic("c_navy", [(x - .022, y, z - .38), (x + .022, y, z - .38), (x + .022, y, z - .26), (x - .022, y, z - .26)], (.1, .1, .4, .9), sway=[.03, .03, .01, .01])
    a.pic("c_rose", [(x + .022, y + .001, z - .38), (x - .022, y + .001, z - .38), (x - .022, y + .001, z - .26), (x + .022, y + .001, z - .26)], (.1, .1, .4, .9), sway=[.03, .03, .01, .01])


def plate_(a, x, z, name="n_tanaka", w=.10, h=.21, y=0.0, d=.022):
    """门牌：一块厚木牌。"""
    a.B(x - w / 2 - .006, x + w / 2 + .006, y - d, y, z - .006, z + h + .006, "#6B4E38", "wood", .005)
    a.pic(name, [(x - w / 2, y - d - .001, z), (x + w / 2, y - d - .001, z), (x + w / 2, y - d - .001, z + h), (x - w / 2, y - d - .001, z + h)])


def intercom(a, x, z=1.35):
    a.rbox(x - .05, x + .05, -.030, 0, z, z + .15, .012, "#D9D7CC", "paint", 2, .006)
    a.b(x - .026, x + .026, -.034, -.029, z + .088, z + .130, "#4A5558", "paint", "k", j=0)
    for i in range(3):
        a.b(x - .024, x + .024, -.033, -.029, z + .050 + i * .011, z + .055 + i * .011, "#9A988E", "paint", "k", j=0)
    a.b(x - .012, x + .012, -.036, -.029, z + .015, z + .036, "#E3B24C", "paint", "k", j=0)


def mailbox(a, x, z=1.1, col="#C04A38", w=.34, h=.26, y=0.0):
    """信箱：斜盖、投信口、露出来的半封信。"""
    a.extr([(y, z), (y, z + h + .05), (y - .07, z + h + .035), (y - .145, z + h - .02), (y - .145, z)], x - w / 2, x + w / 2, "sheet", col, [0, .4, .8, .3, .3])
    a.b(x - w * .36, x + w * .36, y - .149, y - .143, z + h * .60, z + h * .72, "#3A2C28", "paint", "k", j=0)
    a.b(x - w * .40, x + w * .40, y - .162, y - .143, z + h * .72, z + h * .76, col, "sheet", "k", wear=.8)
    a.pic("c_beige", [(x - .06, y - .150, z + h * .60), (x + .08, y - .160, z + h * .61), (x + .075, y - .175, z + h * .88), (x - .062, y - .165, z + h * .86)], (.2, .2, .8, .5))
    a.b(x + w * .30, x + w * .36, y - .150, y - .143, z + h * .22, z + h * .34, "#C9B98A", "paint", "k", j=0)
    a.sn.flat(x - w / 2, x + w / 2, y - .14, y - .01, z + h + .02, .07)


def lamp(a, x, z, y=0.0, style="box"):
    """门灯：box 木框纸灯笼，globe 奶白圆罩，tube 长条灯。"""
    if style == "box":
        a.B(x - .06, x + .06, y - .025, y, z - .10, z + .16, "#5F4A3A", "wood", .006)
        a.b(x - .068, x + .068, y - .190, y - .054, z - .10, z + .12, "#FFFFFF", "lamp", "", j=0)
        for sx in SIDES:
            for q in (-.196, -.048):
                a.b(x + sx * .070 - .008, x + sx * .070 + .008, y + q - .008, y + q + .008, z - .12, z + .14, "#4F3D30", "wood", "tb")
        for q in (-.125, .0, .125):
            a.b(x - .078, x + .078, y - .204, y - .040, z + q - .006, z + q + .008, "#4F3D30", "wood", "", wear=.5)
        a.put(K.lathe([(.150, 0), (.120, .02), (.030, .075), (.001, .08)], 4).turn(0, 0, pi / 4).move(x, y - .122, z + .135), "wood", "#5F4A3A", .03)
        a.bar((x, y, z + .10), (x, y - .06, z + .19), .014, None, IRON, "paint")
    elif style == "globe":
        a.turn([(.055, 0), (.060, .02), (.045, .03), (.040, .05)], x, y, z, "#8E8A7E", "paint", 10, rot=(pi / 2, 0, 0))
        a.orb(x, y - .10, z, .072, .072, .072, "#FFFFFF", "lamp", 10, 7, 0)
    else:
        a.B(x - .18, x + .18, y - .035, y, z - .035, z + .035, "#C9C7BC", "paint", .006)
        a.b(x - .16, x + .16, y - .075, y - .035, z - .024, z + .024, "#FFFFFF", "lamp", "k", j=0)


def shoes(a, x, y, z, yaw=0.0, col="#5A4A40", kind="shoe"):
    """一双鞋：shoe 皮鞋/运动鞋，geta 木屐，boot 长靴。"""
    with a.at((x, y, z), yaw):
        for e in SIDES:
            u = e * .062
            if kind == "geta":
                a.B(u - .045, u + .045, -.115, .115, .030, .048, "#B8925E", "wood", .010)
                for v in (-.05, .06):
                    a.b(u - .042, u + .042, v - .012, v + .012, 0, .031, "#9A7648", "wood", "t")
                a.tube([(u - .035, .05, .048), (u, -.055, .072), (u + .035, .05, .048)], .008, "#B5432F", "cloth", 4)
            else:
                h = .26 if kind == "boot" else .070
                a.b(u - .044, u + .044, -.125, .118, 0, .018, "#E3DDCF" if kind == "shoe" else "#3A3632", "paint", "b", j=0)
                a.orb(u, -.050, .030, .042, .078, .040, col, "paint", 6, 4)
                a.turn([(.040, 0), (.044, .02), (.038, h * .9), (.042, h), (.034, h - .004), (.030, .03)], u, .060, .012, col, "paint", 6, sq=1.25)


def umbrellas(a, x, y, z=0.0):
    """伞架：藤编筒里插着三把伞。"""
    a.turn([(.100, 0), (.125, .03), (.128, .44), (.140, .45), (.132, .475), (.112, .44)], x, y, z, "#C2A066", "cloth", 10)
    for zz in (.03, .42):
        a.turn([(.128, zz - .012), (.140, zz), (.129, zz + .012)], x, y, z, "#8A6242", "wood", 10)
    for dx, dy, tx, ty, c, h in ((-.05, -.02, -.05, .02, "#C0533A", .86), (.05, -.03, .06, .03, "#3F5A78", .90), (.01, .05, .0, .02, "#E3B24C", .82)):
        p0, p1 = A3(x + dx, y + dy, z + .30), A3(x + dx + tx, y + dy + ty, z + h - .16)
        a.tube([p0, p0 * .3 + p1 * .7, p1], [.032, .024, .008], c, "cloth", 6, k=np.tile([1.0, .72] * 3, 3), caps=False)
        d = unit(p1 - p0)
        a.tube([p1, p1 + d * .08, p1 + d * .115 + A3(.022, 0, 0), p1 + d * .10 + A3(.056, 0, 0), p1 + d * .06 + A3(.066, 0, 0)], .009, "#7E5636", "wood", 4)


def broom(a, x, y, z=0.0, lean=(.0, .22), L=1.35):
    """竹扫帚靠墙。"""
    p0, p1 = A3(x, y, z + .32), A3(x + lean[0], y + lean[1], z + L)
    a.tube([p0, (p0 + p1) / 2 + [.004, 0, 0], p1], .014, "#C2A05E", "wood", 5)
    r, d = a.rng, unit(p0 - p1)
    for i in range(15):
        t = i * 2.4
        o = A3(cos(t), sin(t) * .5, 0) * .075 * math.sqrt((i + .5) / 15)
        e = p0 + d * .30 + o * 1.9
        e[2] = max(e[2], z + .01)
        a.bar(p0 + o * .3 + d * -.06, e, .012, .007, ("#A98650", "#8F6F40", "#BC9A60")[i % 3], "cloth", caps=False, j=.06)
    for q in (.02, -.05):
        a.turn([(.034, 0), (.038, .01), (.034, .02)], *(p0 + d * q), "#7E5A3C", "cloth", 7)


def bucket(a, x, y, z=0.0, col="#6FA0B4", r=.13, h=.24):
    a.turn([(r * .74, 0), (r * .98, h * .94), (r * 1.06, h * .96), (r * .92, h), (r * .70, .03), (.001, .02)], x, y, z, col, "paint", 10)
    t = np.linspace(0, pi, 7)
    a.tube([(x + r * 1.02 * cos(q), y - .06 * sin(q), z + h * .92 - .10 * sin(q) * .6) for q in t], .005, "#B9BDBA", "paint", 4)


def can(a, x, y, z=0.0, col="#7FA08A"):
    """喷壶。"""
    a.turn([(.085, 0), (.090, .01), (.086, .17), (.070, .19), (.060, .185), (.060, .17), (.001, .165)], x, y, z, col, "sheet", 11)
    a.tube([(x + .08, y, z + .04), (x + .17, y, z + .12), (x + .24, y, z + .22)], [.016, .012, .010], col, "sheet", 6)
    a.turn([(.012, 0), (.030, .035), (.028, .040), (.001, .038)], x + .235, y, z + .212, col, "sheet", 8, rot=(0, .7, 0))
    a.tube([(x - .06, y, z + .18), (x - .02, y, z + .27), (x - .12, y, z + .24), (x - .13, y, z + .12), (x - .085, y, z + .06)], .008, col, "sheet", 5)


def bike(a, x, y, z=0.0, yaw=0.0, col="#6E9AA8", lean=.10):
    """买菜车：两只真轮圈带辐条、低跨梁、车筐、挡泥板、后座、脚撑。沿局部 x，车头朝 +x。"""
    with a.at((x, y, z), yaw), a.at(R=K.rot(lean, 0, 0)):
        rr, wb = .32, 1.06
        t = np.linspace(0, TAU, 17)
        for u in (0, wb):
            c = A3(u, 0, rr + .012)
            a.tube([c + [rr * cos(q), 0, rr * sin(q)] for q in t], .017, "#3F4042", "paint", 4, caps=False)
            a.tube([c + [(rr - .022) * cos(q), 0, (rr - .022) * sin(q)] for q in t], .008, "#C9CDCB", "paint", 3, caps=False)
            for q in np.arange(9) * TAU / 9:
                a.bar(c + [0, .012 * (-1) ** int(q * 10), 0], c + [(rr - .025) * cos(q), 0, (rr - .025) * sin(q)], .0035, None, "#C9CDCB", "paint", caps=False)
            a.tube([c - [0, .045, 0], c + [0, .045, 0]], .020, "#A9ADAB", "paint", 6)
            g = np.linspace(.35 if u else .15, pi - .15 if u else pi + .1, 8)
            for w0, w1 in ((-.026, .026),):
                P = [c + [(rr + .034) * cos(q), w0, (rr + .034) * sin(q)] for q in g] + [c + [(rr + .034) * cos(q), w1, (rr + .034) * sin(q)] for q in g]
                F = [(i, i + 1, 9 + i, 8 + i) for i in range(7)]
                a.put(K.Piece(P, F + [f[::-1] for f in F]).box_uv(), "paint", col, 0)
        A, B_, C, D = A3(0, 0, .33), A3(.44, 0, .27), A3(.30, 0, .80), A3(.93, 0, .86)
        tb = lambda *P, r=.015, c=col: a.tube(P, r, c, "paint", 6)
        tb(D - [.0, 0, .06], A3(.72, 0, .42), B_, r=.019)
        tb(D - [.01, 0, .13], A3(.70, 0, .56), A3(.40, 0, .50), r=.014)
        tb(B_, C)
        for e in SIDES:
            tb(B_, A + [0, e * .05, 0], r=.009)
            tb(A3(.33, 0, .70), A + [0, e * .05, 0], r=.008)
            tb(A3(.955, e * .035, .60), A3(1.00, e * .05, .46), A3(wb, e * .05, .33), r=.010)
        tb(A3(.955, 0, .60), D, A3(.90, 0, 1.00), r=.014, c="#C9CDCB")
        tb(A3(.70, -.27, .985), A3(.80, -.24, 1.0), A3(.90, -.10, 1.01), A3(.90, .10, 1.01), A3(.80, .24, 1.0), A3(.70, .27, .985), r=.010, c="#C9CDCB")
        for e in SIDES:
            tb(A3(.60, e * .275, .98), A3(.71, e * .27, .985), r=.015, c="#5A4A40")
        a.orb(.27, 0, .845, .13, .085, .035, "#5A4A40", "paint", 9, 5)
        for zz, s in ((.74, .85), (.82, .93), (.90, 1.0)):                                                 # 车筐
            a.tube([(1.10 + q[0] * s, q[1] * s, zz) for q in list(PG.rrect(.26, .34, .05)) + [PG.rrect(.26, .34, .05)[0]]], .005, "#B9BDBA", "paint", 3, caps=False)
        for q in np.linspace(0, TAU, 17)[:-1]:
            p = A3(1.10 + .13 * np.clip(1.3 * cos(q), -1, 1), .17 * np.clip(1.3 * sin(q), -1, 1), .90)
            a.bar(p, (1.10 + (p[0] - 1.10) * .82, p[1] * .82, .70), .004, None, "#B9BDBA", "paint", caps=False)
        a.b(.99, 1.21, -.14, .14, .695, .700, "#A9ADAB", "paint", "")
        a.b(-.22, .20, -.065, .065, .700, .712, "#B9BDBA", "paint", "")
        for e in SIDES:
            tb(A3(-.15, e * .06, .70), A + [0, e * .05, 0], r=.006, c="#B9BDBA")
            a.bar((.44 + e * .12, e * .075, .27 - e * .10), (.44, e * .05, .27), .014, .020, "#A9ADAB", "paint")
            a.b(.44 + e * .12 - .04, .44 + e * .12 + .04, e * .075, e * .15, .26 - e * .10, .28 - e * .10, "#4A4C4D", "paint", "")
        a.turn([(.085, -.006), (.088, 0), (.085, .006)], .44, -.055, .27, "#A9ADAB", "paint", 12, rot=(pi / 2, 0, 0))
        tb(A + [0, .06, 0], A3(-.02, .16, .01), r=.008, c="#A9ADAB")
        a.orb(.985, 0, .70, .030, .034, .034, "#F1EEE2", "paint", 7, 5)
    a.sn.bar((x + .10 * cos(yaw), y + .10 * sin(yaw), z + .83), (x + .42 * cos(yaw), y + .42 * sin(yaw), z + .83), .15, .07)


def aerial(a, x, y, z, yaw=0.0, h=1.7):
    """屋顶的鱼骨天线：桅杆、两层振子、三根拉线、一截垂下来的馈线。"""
    a.tube([(x, y, z), (x, y, z + h)], .018, "#A3A6A3", "paint", 6)
    with a.at((x, y, z), yaw):
        a.bar((-.60, 0, h - .14), (.62, 0, h - .14), .018, None, "#A3A6A3", "paint")
        for i in range(8):
            q = .32 - .020 * i
            a.bar((-.56 + i * .162, -q, h - .125), (-.56 + i * .162, q, h - .125), .009, None, "#B9BCB8", "paint", caps=False)
        a.bar((-.30, 0, h - .55), (.34, 0, h - .55), .015, None, "#A3A6A3", "paint")
        for i in range(5):
            a.bar((-.27 + i * .14, -.16 + i * .012, h - .54), (-.27 + i * .14, .16 - i * .012, h - .54), .008, None, "#B9BCB8", "paint", caps=False)
        for t in (0.6, 2.7, 4.8):
            a.bar((0, 0, h - .72), (.75 * cos(t), .75 * sin(t), .02), .004, None, "#8E918E", "paint", caps=False)
        a.tube([(.02, 0, h - .20), (.05, .02, h - .5), (.02, .02, .3), (.03, .02, .02)], .006, "#55585A", "paint", 4)


def ladder(a, p0, p1, w=.40, col="#B9BDBA", mat="paint", step=.30):
    """靠着的梯子：两根边梁、一根根踏棍。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    s = unit(np.cross(d, unit(np.cross([1, 0, 0], d)))) if abs(d[0]) < .9 else A3(0, 1, 0)
    s = unit(s - np.dot(s, d) * d)
    for e in SIDES:
        a.beam(p0 + s * e * w / 2, p1 + s * e * w / 2, .028, .055, col, mat, b=.006)
    for q in np.arange(step * .6, L - .1, step):
        a.tube([p0 + d * q - s * w / 2, p0 + d * q + s * w / 2], .013, col, mat, 5)


def drain(a, x0, x1, y=-.30, w=.26):
    """墙边的排水沟：一块块水泥盖板，两道提手槽；有一块翘着，露出黑的沟。"""
    r, n = a.rng, max(1, int(round((x1 - x0) / .60)))
    a.b(x0, x1, y - w / 2 - .03, y + w / 2 + .03, -.05, .008, "#6E6C62", "stone", "b", j=0)
    for i in range(n):
        u0, u1, e = x0 + (x1 - x0) * i / n + .005, x0 + (x1 - x0) * (i + 1) / n - .005, r.normal(.030, .004)
        a.put(topbox(r, u0, u1, y - w / 2, y + w / 2, -.02, e + .012 * (r.random() < .15), .012), "stone", ("#B7B3A8", "#ADA99D", "#BDB8AB")[i % 3], .04, occ=.6)
        for v in (-.06, .06):
            a.b((u0 + u1) / 2 - .05, (u0 + u1) / 2 + .05, y + v - .010, y + v + .010, e, e + .002, "#5E5C54", "stone", "bfklr", j=0)


def topbox(r, x0, x1, y0, y1, z0, z1, b=.014, wear=.8):
    """没有底的倒角块，18 个三角：顶面、四道倒角、四个侧面。"""
    q = lambda d, z: [(x0 + d, y0 + d, z), (x1 - d, y0 + d, z), (x1 - d, y1 - d, z), (x0 + d, y1 - d, z)]
    o = r.normal(0, .003, 4)
    top = [(x, y, z + e) for (x, y, z), e in zip(q(b, z1), o)]
    V = q(0, z0) + q(0, z1 - b) + top
    return K.Piece(V, [(8, 9, 10, 11)] + [(m * 4 + i, m * 4 + (i + 1) % 4, m * 4 + 4 + (i + 1) % 4, m * 4 + 4 + i) for m in range(2) for i in range(4)], [0] * 5 + list(wear * r.uniform(.4, 1, 4))).box_uv(r)


def paving(a, x0, x1, y0, y1, z, nx, ny, col="#B9B2A2", t=.05):
    """铺地石：一块块带倒角，高低不齐，缝里长草。"""
    r = a.rng
    for i in range(nx):
        for j in range(ny):
            u0, u1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            v0, v1 = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            c = K.srgb(col) * r.normal(1, .05) * A3(1 + r.normal(0, .015), 1, 1 + r.normal(0, .02))
            e = r.normal(0, .003)
            a.put(topbox(r, u0 + .006, u1 - .006, v0 + .006, v1 - .006, z - t, z + e, .014), "stone", "#%02X%02X%02X" % tuple(int(round(float(q) * 255)) for q in np.clip(c, 0, 1)), 0, occ=.6)


def hiproof_h(X0, X1, Y0, Y1, z, tan):
    return lambda x, y: z + tan * min(x - X0, X1 - x, y - Y0, Y1 - y)


def gable_h(Y0, Y1, z, tan, ym, z1=None):
    zr = z + (ym - Y0) * tan
    return lambda x, y: min(z + (y - Y0) * tan, zr - (y - ym) * tan)


def deck_roof(a, polys, col="#5A4A3E"):
    """瓦底下的望板：挡住瓦缝里的天光。"""
    for P in polys:
        P = np.asarray(P, float)
        P = P if np.cross(P[1] - P[0], P[2] - P[0])[2] > 0 else P[::-1]
        a.put(T.poly(P - [0, 0, .045]), "wood", col, 0, occ=.3)


def hip_roof(a, x0, x1, y0, y1, ov, z, tan, col, mossy=.12, fascia="#6E5A4A", soff="#D9D0BC", **kw):
    """四坡瓦顶：四面真瓦、五条脊、箱形檐底、一圈檐沟、厚雪和冰柱。"""
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    c, run, ym, W, D = 1 / math.hypot(1, tan), (Y1 - Y0) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0
    zr = z + run * tan
    for i, (o, u, d, L) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0), W), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0), W), ((X1, Y0, z), (0, 1, 0), (-1, 0, 0), D), ((X0, Y1, z), (0, -1, 0), (1, 0, 0), D))):
        tiles(a, o, u, A3(*d) + A3(0, 0, tan), L, run / c, col, lambda q: q * c, lambda q, L=L: L - q * c, curve=.03, mossy=mossy * (2.0 if i == 1 else 1.0))
    A, B = (X0 + run, ym, zr), (X1 - run, ym, zr)
    deck_roof(a, [[(X0, Y0, z), (X1, Y0, z), B, A], [(X1, Y1, z), (X0, Y1, z), A, B], [(X1, Y0, z), (X1, Y1, z), B], [(X0, Y1, z), (X0, Y0, z), A]])
    if W - D > .3:
        ridge(a, A, B, col, r=.090, w=.22, tiers=3)
    for sx, X_ in ((1, X0), (-1, X1)):
        for sy, Y_ in ((1, Y0), (-1, Y1)):
            ridge(a, (X_ + sx * run * .985, Y_ + sy * run * .985, zr - .02), (X_ + sx * .06, Y_ + sy * .06, z + .05), col, .072, .17, 2, ends=(False, True), big=.85)
    soffit(a, x0, x1, y0, y1, ov, z, soff, fascia)
    for p, q in (((X0, Y0 - .075), (X1, Y0 - .075)), ((X1 + .075, Y0), (X1 + .075, Y1)), ((X1, Y1 + .075), (X0, Y1 + .075)), ((X0 - .075, Y1), (X0 - .075, Y0))):
        gutter(a, (*p, z - .055), (*q, z - .055))
        a.sn.ice((*(A3(*p, 0)[:2] * .995), z - .07), (*(A3(*q, 0)[:2] * .995), z - .07), int(math.dist(p, q) * 2.4), .34)
    a.sn.lump(hiproof_h(X0, X1, Y0, Y1, z, tan), X0, X1, Y0, Y1, 13, 11, .12, base=.10, r=.24, over=.10, droop=.02)
    return zr


def pent(a, x0, x1, y, depth, z, tan, col, wood="#7A5F4A", soff="#B79E7E", gut=True, rake=True, raft=.42):
    """贴墙的单坡瓦披檐，朝 -y：瓦、椽子露明的檐底、封檐、檐沟、靠墙一道熨斗压条。返回靠墙处的高。"""
    c, zt = 1 / math.hypot(1, tan), z + depth * tan
    up = A3(0, 1, tan)
    tiles(a, (x0, y - depth, z), (1, 0, 0), up, x1 - x0, depth / c, col, mossy=.22)
    deck_roof(a, [[(x0, y - depth, z), (x1, y - depth, z), (x1, y, zt), (x0, y, zt)]])
    a.put(T.poly([(x0, y - depth, z - .035), (x0, y, zt - .035), (x1, y, zt - .035), (x1, y - depth, z - .035)]), "wood", soff, 0, occ=.6)
    rafters(a, x0 + .08, x1 - .08, y - depth + .02, y, z - .070 + .02 * tan, (depth - .02) * tan, .05, .065, raft, wood)
    a.beam((x0, y - depth - .012, z - .055), (x1, y - depth - .012, z - .055), .032, .105, wood, "wood", segs=2)
    if rake:
        for x in (x0 - .012, x1 + .012):
            a.beam((x, y - depth - .02, z - .045), (x, y, zt - .045), .032, .15, wood, "wood")
            p, q = A3(x + (.10 if x < x1 - .5 else -.10), y - depth + .01, z + .035), A3(x + (.10 if x < x1 - .5 else -.10), y, zt + .035)
            ridge(a, q, p, col, .062, .10, 1, ends=(False, False), snow=False)
    a.B(x0 - .01, x1 + .01, y - .06, y + .0, zt + .0, zt + .13, col, "tile", .012)
    a.b(x0 - .01, x1 + .01, y - .13, y - .02, zt + .012, zt + .055, col, "tile", "k", wear=.7)
    if gut:
        gutter(a, (x0, y - depth - .075, z - .045), (x1, y - depth - .075, z - .055), leaf=False)
    a.sn.lump(lambda u, v: z + (v - y + depth) * tan, x0, x1, y - depth, y, int((x1 - x0) * 1.6), 3, .11, base=.10, r=.17, over=.09, droop=.02)
    a.sn.ice((x0, y - depth - .06, z - .05), (x1, y - depth - .06, z - .05), int((x1 - x0) * 3.5), .24)
    return zt


def post(a, x, y, z0, z1, w=.13, col="#8A6E54", base=True):
    """立柱：带磨圆棱的方木，落在一块础石上，柱脚一截发黑。"""
    if base:
        a.put(K.stone(a.rng, w * 2.0, w * 2.0, .16, n=2, corner=.4).move(x, y, z0 + .03), "stone", "#A9A79E", .03)
        z0 = z0 + .09
    a.beam((x, y, z0), (x, y, z1), w, w, col, "wood", b=.014, up=(0, 1, 0), segs=1)
    a.b(x - w / 2 - .003, x + w / 2 + .003, y - w / 2 - .003, y + w / 2 + .003, z0, z0 + .10, "#5E4B3C", "wood", "tb", j=0, wear=.3)


def sudare(a, x0, x1, y, z0, z1, col="#C9AE72"):
    """卷了一半的竹帘：一根根细篾，几道棉线，底下卷成筒。"""
    n = int((z1 - z0) / .034)
    for i in range(n):
        z = z0 + (z1 - z0) * (i + .5) / n
        a.bar((x0, y + .004 * sin(i), z), (x1, y + .004 * sin(i + 1), z + .002), .010, .017, col, "cloth", caps=False, j=.07, wear=.2)
    for u in np.linspace(x0 + .08, x1 - .08, 4):
        a.bar((u, y - .007, z0), (u, y - .007, z1), .006, None, "#8E7A4E", "cloth", caps=False)
    a.tube([(x0 - .01, y, z0 - .02), (x1 + .01, y, z0 - .02)], .038, col, "cloth", 8)
    a.B(x0 - .02, x1 + .02, y - .014, y + .014, z1 - .01, z1 + .03, "#A5845C", "wood", .005)


def saucer(a, x, y, z, yaw=0.0, s=.24):
    """卫星锅。"""
    with a.at((x, y, z), yaw):
        a.turn([(.02, .0), (s * .55, .030), (s, .100), (s * .98, .106), (s * .54, .040), (.001, .012)], 0, -.02, .14, "#D9DAD2", "paint", 14, rot=(pi / 2 - .5, 0, 0))
        a.tube([(0, .02, 0), (0, .02, .14)], .016, IRON, "paint", 5)
        a.tube([(0, -.03, .02), (0, -.20, .10), (0, -.25, .20)], .008, IRON, "paint", 4)
        a.b(-.022, .022, -.285, -.225, .19, .245, "#C9C7BC", "paint")


def heater(a, x, z=1.15, w=.36, h=.56):
    """热水器：挂墙的扁盒，排气口、几根包着保温管的水管落到地。"""
    blotch(a, x, z + h + .14, w * .9, .30, (.80, .78, .74), soft=1.0)
    a.rbox(x - w / 2, x + w / 2, -.20, 0, z, z + h, .018, "#D5D3C8", "paint", 2, .010)
    a.b(x - .11, x + .11, -.215, -.198, z + h - .16, z + h - .08, "#6E6C64", "paint", "k", j=0)
    for i in range(4):
        a.b(x - .105 + i * .056, x - .085 + i * .056, -.222, -.21, z + h - .155, z + h - .085, "#B9B7AC", "paint", "k", j=0)
    a.b(x - .05, x + .05, -.206, -.198, z + .16, z + .22, "#8FA9B4", "paint", "k", j=0)
    for i, c in enumerate(("#D9CDB2", "#CFC6B4", "#C9B98A")):
        u = x - .09 + i * .09
        a.tube([(u, -.10, z + .01), (u, -.10, z - .18), (u, -.05, z - .30), (u, -.05, .02)], (.020, .020, .011)[i], c, "cloth" if i < 2 else "paint", 6)
    a.sn.flat(x - w / 2, x + w / 2, -.19, -.01, z + h, .08)


def balcony(a, x, w, z, depth=1.15, h=1.02, col="#E9E3D6", rail="#B9B7AE", t=.14, mat="plaster"):
    """实板阳台：底板带滴水线，三面栏板里外都有面，板面一格浅框、泄水孔往下淌锈，扶手一根圆管架在短脚上。"""
    a.B(x, x + w, -depth, 0, z - t, z, "#BDB8AC", "stone", .02)
    a.b(x + .05, x + w - .05, -depth + .045, -depth + .06, z - t - .012, z - t, "#8E8A80", "stone", "t", j=0)
    for (t_, yaw, L), n in ((((x, -depth, 0), 0, w), 1), (((x + w, -depth, 0), pi / 2, depth), 0), (((x, 0, 0), -pi / 2, depth), 0)):
        with a.at(t_, yaw):
            wall(a, L, z, z + h, col, (), mat, .6, damp=.45, eave=False)
            if n:
                m = max(2, int(round(L / 1.25)))
                for i in range(m):
                    ring(a, L * i / m + .07, z + .12, L / m - .14, h - .26, [(.0, .0), (-.018, .0), (-.030, -.012), (-.044, -.012), (-.050, -.001)], col, mat, [0, .1, .5, .1], occ=.45)
                weather(a, L, z, z + h, (), 5, 1, 1, 0)
                a.wm = ("stone", "#BDB8AC")
                for u in (.25, L - .25):
                    streak(a, u, z - .005, .11, t - .01, (.62, .50, .40))
                    a.turn([(.022, 0), (.022, .03), (.014, .03), (.001, .01)], u, .0, z + .055, "#8E8B80", "paint", 7, rot=(pi / 2, 0, 0))
            else:
                streak(a, a.rng.uniform(.2, L - .2), z + h - .01, .16, .5, (.84, .82, .78))
    i = .075
    for P in ([(x + w - i, -depth + i, z), (x + i, -depth + i, z), (x + i, -depth + i, z + h), (x + w - i, -depth + i, z + h)],
              [(x + w - i, 0, z), (x + w - i, -depth + i, z), (x + w - i, -depth + i, z + h), (x + w - i, 0, z + h)], [(x + i, -depth + i, z), (x + i, 0, z), (x + i, 0, z + h), (x + i, -depth + i, z + h)]):
        a.put(T.poly(P), mat, col, 0, occ=.8)
    c = "#CFC9BB"
    a.B(x - .02, x + w + .02, -depth - .02, -depth + i + .02, z + h - .01, z + h + .035, c, "stone", .010)
    for q in (x - .02, x + w - i - .02):
        a.B(q, q + i + .04, -depth + i, .0, z + h - .01, z + h + .035, c, "stone", .010)
    zr = z + h + .075
    a.tube([(x + .035, 0, zr), (x + .035, -depth + .06, zr), (x + .06, -depth + .035, zr), (x + w - .06, -depth + .035, zr), (x + w - .035, -depth + .06, zr), (x + w - .035, 0, zr)], .021, rail, "paint", 7)
    for u in np.linspace(x + .15, x + w - .15, max(3, int(w / .85))):
        a.bar((u, -depth + .035, z + h + .03), (u, -depth + .035, zr), .018, None, rail, "paint", up=(0, 1, 0), caps=False)
    a.sn.bar((x - .02, -depth + .035, z + h + .06), (x + w + .02, -depth + .035, z + h + .06), .17, .12)
    for q in (x + .035, x + w - .035):
        a.sn.bar((q, -depth + .06, z + h + .06), (q, -.01, z + h + .06), .15, .10)


def dryer(a, x, z, y=-.55, arm=.35):
    """墙上伸出来的晾竿架。"""
    a.b(x - .02, x + .02, -.012, 0, z - .22, z + .10, "#C9CBC6", "paint", "k")
    a.beam((x, 0, z), (x, y - .06, z + .03), .022, .034, "#C9CBC6", "paint", b=.005)
    a.bar((x, 0, z - .18), (x, y * .6, z + .0), .014, None, "#C9CBC6", "paint")
    a.tube([(x, y + .04, z + .06), (x, y, z + .022), (x, y - .04, z + .06)], .008, "#C9CBC6", "paint", 4)


def service(a, x, z, to, r=.008, y=-.05):
    """进户线：檐下铁架上两只白瓷绝缘子，黑线绕过来，垂个弯再贴墙走到电表管口。"""
    a.b(x - .14, x + .14, y - .02, 0, z - .015, z + .015, IRON, "paint", "k")
    for e in SIDES:
        a.turn([(.014, 0), (.030, .012), (.022, .030), (.030, .048), (.012, .062)], x + e * .09, y - .015, z + .015, "#EDE9DD", "paint", 7)
        q = [(x + e * .09, y - .015, z + .045), (x + e * .03, y - .03, z - .10), (x + .02 * e, y + .02, z - .30)]
        a.tube(q + [(x + .02 * e, -.012, z - .5), (to[0] + .02 * e - .10, -.012, to[1] + .22), (to[0] + .012 * e, -.03, to[1] + .05), (to[0] + .008 * e, y, to[1])], r, "#3E4042", "paint", 4, caps=False)


# ============================================================================ 房屋
def face(a, side, z0, z1, col, items=(), mat="plaster", old=(4, 1, 1, 2, 0), only=None, **kw):
    """一面墙连门窗。old = (檐下雨痕, 裂缝, 补丁, 苔, 剥落)。only 只画落在这个高度段里的门窗。"""
    t, yaw, L = side
    H_ = [(i["x"], i["z"], i.get("w", .95), i["h"]) for i in items]
    with a.at(t, yaw):
        wall(a, L, z0, z1, col, H_, mat, **kw)
        a.reg.setdefault((tuple(np.round(t, 2) + 0.0), round(yaw, 2)), []).append((z0, z1, a.wuv.copy(), a.wm))
        weather(a, L, z0, z1, H_, *old)
        if only is not False:
            for i in items:
                i = dict(i)
                {"win": win, "door": panel_door, "lattice": lattice}[i.pop("kind", "win")](a, **i)


def corner(a, x0, x1, y0, y1, z0, z1, col, w=.11, mat="paint", d=.018):
    """墙角包条，一层层接上去。"""
    for x in (x0, x1):
        for y in (y0, y1):
            s, t = 1 if x == x0 else -1, 1 if y == y0 else -1
            a.B(x - s * d, x + s * w, y - t * d, y + t * .01, z0, z1, col, mat, .008, wear=.9)
            a.B(x - s * d, x + s * .01, y - t * .0, y + t * w, z0, z1, col, mat, .008, wear=.9)


def belt(a, x0, x1, y0, y1, z, col, h=.16, d=.035, mat="paint", skip=()):
    """腰线：上面一道泻水坡，一截一截接着。"""
    for (t_, yaw, L), k in zip(T.sides(x0, x1, y0, y1).values(), "FRBL"):
        if k in skip:
            continue
        with a.at(t_, yaw):
            a.extr([(0, z + h / 2), (-d * .6, z + h / 2 - .004), (-d - .012, z + h / 2 - .028), (-d - .012, z + h / 2 - .050), (-d, z + h / 2 - .054), (-d, z - h / 2), (0, z - h / 2)], -d, L + d, mat, col, [.2, .9, .4, 0, 0, .4, 0], segs=max(2, int(L / 1.8)))


def HouseA(a, d, c):
    """二层住宅：蓝灰瓦四坡顶，瓷砖腰墙，木门廊，二楼阳台晾着衣服被子，檐廊下挂柿饼。"""
    x0, x1, y0, y1, z = d["x0"], d["x1"], d["y0"], d["y1"], d["z"]
    S_, top, mid, wz = T.sides(x0, x1, y0, y1), z - .13, 2.92, .98
    footing(a, x0, x1, y0, y1, .36)
    F1 = [dict(kind="lattice", x=.75, w=1.75, z=.42, h=2.05, cell="frost", bars=5), dict(x=4.45, z=.50, w=2.5, h=2.0, cell="drape", mid=True, shut=1, sill=False, cover=.24, screen=-1)]
    F2 = [dict(x=.85, z=3.75, w=1.65, h=1.10, rail="#C8C6BC", hood="#8E9AA0", box="#D9667A", item=("cat", .72)), dict(x=4.70, z=3.14, w=2.0, h=1.95, sill=False)]
    R1 = [dict(x=1.0, z=1.25, w=1.5, h=1.0, item=[("vase", .3), ("books", .72)]), dict(x=4.6, z=1.5, w=.75, h=.75, cell="frost", panes=1, grille=1)]
    R2 = [dict(x=1.0, z=3.75, w=1.5, h=1.05, hood="#8E9AA0", item=("bear", .30)), dict(x=4.3, z=3.85, w=1.2, h=.95, item=("teru", .5))]
    L1 = [dict(x=.8, z=1.35, w=1.2, h=.85, grille=1), dict(x=3.2, z=1.55, w=.6, h=.7, cell="frost", panes=1, grille=1), dict(x=4.7, z=1.2, w=1.5, h=1.0, item=[("plant", .25), ("daruma", .55), ("cactus", .78)])]
    L2 = [dict(x=1.1, z=3.75, w=1.5, h=1.05, rail="#C8C6BC"), dict(x=4.4, z=3.75, w=1.4, h=1.05, item=("teru", .3))]
    B1 = [dict(kind="door", x=1.0, z=.38, h=2.0, col="#8D9A94", glass="frost", mat="sheet"), dict(x=2.8, z=1.3, w=1.5, h=.85, cell="frost", grille=1, item=("bottles", .3)), dict(x=5.5, z=1.1, w=1.6, h=1.15, shut=-1)]
    B2 = [dict(x=1.2, z=3.75, w=1.5, h=1.05), dict(x=5.2, z=3.75, w=1.5, h=1.05, item=("books", .3))]
    for k, i1, i2 in (("F", F1, F2), ("R", R1, R2), ("L", L1, L2), ("B", B1, B2)):
        face(a, S_[k], .34, wz, c["low"], i1, "brick", (0, 0, 0, 2, 0), only=False, eave=False)
        face(a, S_[k], wz, mid, c["low"], i1, "plaster", (4, 1, 1, 0, 0), damp=0)
        face(a, S_[k], mid, top, c["wall"], i2, "plaster", (6, 2, 2, 0, 0), damp=0)
        with a.at(*S_[k][:2]):                                                                          # 腰墙压顶，遇门窗断开
            seg = [(0.0, S_[k][2])]
            for h in [(i["x"] - .10, i["x"] + i.get("w", .95) + .10) for i in i1 if i["z"] < wz < i["z"] + i["h"]]:
                seg = [q for u, v in seg for q in ((u, min(v, h[0])), (max(u, h[1]), v)) if q[1] - q[0] > .05]
            for u, v in seg:
                a.extr([(0, wz + .03), (-.045, wz + .012), (-.050, wz - .002), (-.042, wz - .030), (0, wz - .034)], u, v, "stone", "#CFC4AE", [.3, .9, .5, 0, 0], segs=max(1, int((v - u) / 1.5)))
    belt(a, x0, x1, y0, y1, mid, "#B9AC96", .15)
    corner(a, x0, x1, y0, y1, .36, top, "#DCD3C0", .10, "plaster")
    # 门廊
    yf, xl = y0 - 1.25, x0
    a.B(x0 + .35, x0 + 2.95, yf, y0, -.2, .27, "#B9B4A7", "stone", .02)
    paving(a, x0 + .35, x0 + 2.95, yf, y0 - .02, .30, 6, 3, "#C4BAA6")
    a.B(x0 + .75, x0 + 2.55, yf - .42, yf, -.2, .12, "#B9B4A7", "stone", .02)
    paving(a, x0 + .75, x0 + 2.55, yf - .42, yf, .15, 5, 1, "#C9BFAC")
    for x in (x0 + .48, x0 + 2.82):
        post(a, x, yf + .14, .28, 2.56)
    a.beam((x0 + .22, yf + .14, 2.55), (x0 + 3.08, yf + .14, 2.55), .10, .15, "#7E6048", segs=2)
    for x in (x0 + .48, x0 + 2.82):
        a.beam((x, yf + .14, 2.46), (x, y0, 2.62), .08, .12, "#7E6048")
        a.bar((x, yf + .16, 2.15), (x + (.32 if x < -2 else -.32), yf + .14, 2.50), .05, .06, "#7E6048")
    pent(a, x0 + .25, x0 + 3.05, y0, 1.45, 2.66, .34, c["roof"])
    with a.at((x0, y0, 0)):
        lamp(a, 2.72, 2.06)
        plate_(a, 2.72, 1.50, "n_tanaka")
        intercom(a, 2.72, 1.22)
        umbrellas(a, .54, -.20, .30)
        shoes(a, 1.12, -.36, .30, .15, "#7A5236", "geta")
        shoes(a, 2.05, -.34, .30, -.2, "#C9583F", "boot")
        chime(a, 2.45, -1.10, 2.48)
        a.b(1.00, 2.25, -.20, -.10, .30, .312, "#A5886A", "cloth", "b")
        mailbox(a, 3.16, 1.02)
        emeter(a, 3.66, 1.52, mid + .10)
        # 阳台：扶手、晾竿、被子、花、卫星锅
        balcony(a, 3.95, 3.75, 3.04, col="#E4DBC8")
        for u in (4.18, 7.46):
            dryer(a, u, 4.72)
        line(a, 4.05, 7.60, -.55, 4.76, kinds=["s", "t", "s", "f", "k", "s", "t"])
        futon(a, 4.30, -1.115, 4.15, 1.05, .66, "c_rose", .5)
        saucer(a, 7.45, -1.10, 4.10, .5)
        ac(a, 7.1, -.27, 3.04, 0, True, 1.45, 1)
        pot(a, 6.65, -1.0, 4.09, .075, .11, "#B96F4E", .18, "mum", ("#F3C95E", "#E9A23E"), 12)
        for u, kk in ((4.45, 7), (4.72, 6)):
            kaki(a, u, -.98, 2.90, kk)
        sudare(a, 5.75, 7.30, -1.06, 2.02, 2.86)
        # 木平台：一条条板，坐垫、茶盘、睡着的猫
        for i in range(6):
            a.B(4.2, 7.3, -.88 + i * .142, -.75 + i * .142, .375, .415, "#A98A66", "wood", .008, j=.08)
        for u in (4.35, 5.75, 7.15):
            a.beam((u, -.86, .345), (u, -.04, .345), .07, .06, "#7E6650")
            for v in (-.78, -.12):
                a.beam((u, v, .0), (u, v, .32), .08, .08, "#7E6650", up=(0, 1, 0))
                a.put(K.stone(a.rng, .2, .2, .10, n=1, corner=.4).move(u, v, .02), "stone", "#A9A79E", .03)
        a.puff(4.55, 5.05, -.72, -.28, .415, .475, "#B5523C", corner=.4)
        a.B(5.30, 5.66, -.62, -.36, .415, .430, "#6B4030", "wood", .006)
        R.teapot(a, 5.42, -.48, .43, .9, "#7F97A0")
        R.cup(a, 5.57, -.54, .43)
        cat_nap(a, 6.61, -.51, .415)
        shoes(a, 5.45, -1.05, .02, .1, "#8E9A94")
        a.put(K.stone(a.rng, .85, .40, .20, n=2, corner=.35).move(5.45, -1.06, -.06), "stone", "#A9A79E", .02)
        bucket(a, 3.92, -.42, 0, "#6FA0B4")
        for i, (u, v, r_, col, kd, fl) in enumerate(((3.35, -.24, .12, "#8E9A94", "blade", None), (4.02, -.16, .10, "#C98F62", "mum", ("#E9A9B4", "#F6E3E0")))):
            pot(a, u, v, 0, r_, .20, col, .32, kd, fl)
        broom(a, .16, -.34, 0, (.02, .28))
        service(a, 3.50, top - .12, (3.62, mid + .02))
        weeds(a, 3.1, 4.2, -.06, 7)
        weeds(a, 4.2, 8.1, -.05, 14, .16)
        weeds(a, .4, 3.0, -1.30, 6, .12)
    for q in ((.62, -.05, .30, .13, .22, "#B96F4E", "mum", "#D9667A"), (.42, -.42, 0, .17, .26, "#8E9A94", "rose", "#E9828F"), (2.72, .10, .30, .11, .18, "#5F7F96", "pine", None), (2.98, -.36, 0, .15, .24, "#B96F4E", "bush", "#F3EFE4"), (3.32, .22, 0, .13, .20, "#C9BFA8", "mum", ("#9FB2DA", "#C6B4DE"))):
        pot(a, x0 + q[0], yf + q[1], q[2], q[3], q[4], q[5], .32, q[6], q[7])
    # 右侧：空调外机、排水沟；左侧：自行车；背面：煤气、热水器、油烟罩、梯子
    ac(a, x1 + .28, y0 + 3.7, 0, pi / 2, pipe_=2.35)
    with a.at(*S_["R"][:2]):
        vent(a, 5.75, 2.35)
        vent(a, 2.95, 3.55)
        drain(a, .2, 6.8)
        weeds(a, .2, 3.0, -.08, 9)
        weeds(a, 4.4, 6.8, -.08, 8)
        for q in (.6, 6.1):
            pot(a, q, -.24, 0, .14, .22, "#8E9A94", .4, "bush" if q < 1 else "blade", None)
        pole(a, 3.6, 2.9, top, -.03)
    with a.at(*S_["L"][:2]):
        hood(a, 2.55, 2.25, .85)
        a.tube([(1.35, -.26, .05), (1.52, -.03, 2.2)], .017, "#A98650", "wood", 5)
        bucket(a, 2.2, -.32, 0, "#7FA08A")
        pot(a, 3.0, -.28, 0, .15, .24, "#B96F4E", .55, "rose", "#E9828F")
        pot(a, 3.5, -.26, 0, .12, .20, "#8E9A94", .40, "blade")
        gasmeter(a, 6.55, .62)
        weeds(a, .2, 6.8, -.08, 16)
        drain(a, 4.2, 6.8)
        vent(a, 4.25, 2.45, .07)
        plate = a.pic("street", [(6.72, -.012, 1.45), (6.86, -.012, 1.45), (6.86, -.012, 2.01), (6.72, -.012, 2.01)])
        a.b(6.715, 6.865, -.011, 0, 1.445, 2.015, "#E9E6DC", "paint", "k", j=0)
    gas(a, x0 + 3.9, y1 + .27, 0, 2, pi)
    with a.at(*S_["B"][:2]):
        heater(a, 4.72, 1.25)
        hood(a, 2.38, 2.32, .9)
        a.B(.80, 2.15, -.75, 0, -.1, .34, CONC, "stone", .02)
        a.B(.95, 2.0, -1.10, -.75, -.1, .17, CONC, "stone", .02)
        shoes(a, 1.75, -.35, .34, .3, "#8E7A62")
        a.turn([(.17, 0), (.20, .02), (.225, .42), (.235, .43), (.235, .46), (.12, .52), (.001, .53)], 2.55, -.35, 0, "#7E9AA6", "paint", 14)      # 垃圾桶
        ladder(a, (5.4, -.10, .62), (8.0, -.10, .62), .34)
        for u in (5.7, 7.6):
            a.tube([(u, 0, .82), (u, -.14, .80), (u, -.14, .87)], .010, IRON, "paint", 4)
        weeds(a, 2.8, 8.0, -.08, 12)
        weeds(a, .1, .8, -.08, 4)
    # 屋面、落水管、天线
    hip_roof(a, x0, x1, y0, y1, d["ov"], z, d["tan"], c["roof"])
    ov = d["ov"]
    spout(a, (x0 - .06, y0 - ov - .075, z - .06), (x0 - .055, y0 + .16), .06, out=(-1, 0))
    spout(a, (x1 + .06, y1 + ov + .075, z - .06), (x1 + .055, y1 - .16), .06, out=(1, 0))
    aerial(a, x1 - 1.6, .35, z + 1.4, .5)


# ---------------------------------------------------------------------------- 木板墙、双坡瓦顶、金属屋面
def mixc(col, k):
    """颜色乘一个 (3,) 倍率 → 十六进制。"""
    c = np.clip(K.srgb(col) * np.asarray(k, float), 0, 1)
    return "#%02X%02X%02X" % tuple(int(round(float(q) * 255)) for q in c)


def cutrow(seg, holes, p, q):
    for h in holes:
        if h[1] < (p + q) / 2 < h[1] + h[3]:
            seg = [s_ for u, v in seg for s_ in ((u, min(v, h[0])), (max(u, h[0] + h[2]), v)) if s_[1] - s_[0] > .03]
    return seg


def clap(a, L, z0, z1, col, holes=(), step=.20, x0=0.0, piece=1.8, mat="board", th=.034, vary=.09, batten=0.0, old=.25, bcol=None):
    """下见板：横板一层压一层，每块长短不一、颜色不一，下沿翘一点；batten>0 时每隔这么宽压一根竖押条。"""
    r = a.rng
    n = max(1, int(round((z1 - z0) / step)))
    h_ = (z1 - z0) / n
    for j in range(n):
        p, q = z0 + j * h_, z0 + (j + 1) * h_
        for u, v in cutrow([(x0, L)], holes, p, q):
            x = u
            while x < v - .02:
                w = min(piece * r.uniform(.6, 1.25), v - x)
                w = v - x if v - x - w < .35 else w
                e, f = r.normal(0, .004, 2), r.uniform(0, .010, 2)
                m = 2 if w > 1.1 else 1
                t = np.linspace(x, x + w, m + 1)
                o = np.linspace(e[0], e[1], m + 1) + r.normal(0, .002, m + 1)
                V = np.concatenate([np.stack([t, -th + o, 0 * t + p], 1), np.stack([t, 0 * t - .010, 0 * t + q + .004], 1), np.stack([t, 0 * t - .002, 0 * t + p + .004], 1)])
                c = m + 1
                F = [g for i in range(m) for g in ((i, i + 1, c + i + 1, c + i), (2 * c + i, 2 * c + i + 1, i + 1, i))]
                ou = r.uniform(0, 4, 2)
                uv = np.array([(V[i][0] + ou[0], (V[i][2] - p) + ou[1]) for g in F for i in g])
                tone = A3(*(r.normal(1, vary) * (1 + r.normal(0, .02, 3))))
                if r.random() < old * .3:                                                           # 晒得发灰的、换过的新板
                    tone = tone * (A3(1.18, 1.20, 1.22) if r.random() < .6 else A3(1.22, 1.08, .92))
                kk = np.r_[np.full(c, 1.02), np.full(c, .84), np.full(c, .5)] * np.r_[np.tile(1 - .16 * max(0, 1 - (p - z0) / .4), 3 * c)]
                a.put(K.Piece(V, F, np.tile([0.0, .75 * r.uniform(.4, 1)], m), uv), mat, mixc(col, tone), 0, k=kk, occ=.45)
                x += w
    if batten:
        for x in np.arange(x0 + batten * .5, L, batten):
            for u, v in vcut(x, z0, z1, holes):
                a.b(x - .016, x + .016, -th - .014, -.004, u, v, bcol or mixc(col, (.86, .84, .82)), "wood", "ktb", j=.06, wear=.5)


def vcut(x, z0, z1, holes, m=.02):
    seg = [(z0, z1)]
    for h in holes:
        if h[0] - m < x < h[0] + h[2] + m:
            seg = [s_ for p, q in seg for s_ in ((p, min(q, h[1])), (max(p, h[1] + h[3]), q)) if s_[1] - s_[0] > .04]
    return seg


def vboards(a, L, z0, z1, col, holes=(), step=.20, x0=0.0, mat="board", vary=.09, batten=True, top=None, bcol=None, d=.022):
    """竖板墙：一块块立着，板缝上压目板；板脚朽得参差。top(x) 给斜顶的高度。"""
    r, x, edge = a.rng, x0, []
    while x < L - .02:
        w = min(step * r.uniform(.82, 1.2), L - x)
        w = L - x if L - x - w < .07 else w
        stop = [q for h in holes for q in (h[0], h[0] + h[2]) if x + .02 < q < x + w + .02]
        w = min(stop) - x if stop else w
        for p, q in vcut(x + w / 2, z0, z1, holes, 0):
            y = -d + r.normal(0, .004)
            e = r.uniform(0, .018, 2) if p == z0 else (0, 0)
            t0, t1 = (top(x), top(x + w)) if top and q == z1 else (q, q)
            V = [(x + .003, y, p + e[0]), (x + w - .003, y, p + e[1]), (x + w - .003, y + r.normal(0, .003), t1), (x + .003, y + r.normal(0, .003), t0), (x + .003, 0, p + e[0]), (x + w - .003, 0, p + e[1]), (x + w - .003, 0, t1), (x + .003, 0, t0)]
            ou = r.uniform(0, 4, 2)
            F = [(0, 1, 2, 3), (4, 0, 3, 7), (1, 5, 6, 2)]
            uv = np.array([(V[i][2] + ou[0], V[i][0] - x + V[i][1] + ou[1]) for g in F for i in g])
            tone = r.normal(1, vary) * (1 + r.normal(0, .02, 3)) * (A3(1.16, 1.18, 1.2) if r.random() < .08 else 1)
            a.put(K.Piece(V, F, [.0, .6, .6], uv), mat, mixc(col, tone), 0, k=np.tile([.74, .74, 1, 1], 2), occ=.45)
        x += w
        edge.append(x)
    if batten:
        for x in edge[:-1]:
            for u, v in vcut(x, z0, z1, holes, .015):
                v = min(v, top(x) - .01) if top and v == z1 else v
                a.b(x - .017, x + .017, -d - .016, -d + .006, u + .01, v, bcol or mixc(col, (.9, .88, .86)), "wood", "ktb", j=.08, wear=.5)


def tri_wall(a, L, z, tan, col, mat="plaster", n=8):
    """山墙三角。"""
    x = np.linspace(0, L, n + 1)
    top = z + np.minimum(x, L - x) * tan
    s = float(a.rng.integers(1, 60))
    V = np.concatenate([np.stack([x, 0 * x, 0 * x + z], 1), np.stack([x[1:-1], 0 * x[1:-1], top[1:-1]], 1)])
    t = lambda i: 0 if i == 0 else n if i == n else n + i
    F = [tuple(dict.fromkeys((i, i + 1, t(i + 1), t(i)))) for i in range(n)]
    a.wuv, a.wm, a.cur = A3(*a.rng.uniform(0, 7, 2)), (mat, col), None
    a.put(K.Piece(V, F, None, np.array([V[i][[0, 2]] + a.wuv for f in F for i in f])), mat, col, 0, k=1 + .06 * noise(V[:, 0], V[:, 2], s, .8), occ=.55)


def rake(a, o, up, S_, out, col, e=.345, th=.046):
    """山墙边上的袖瓦：一片压一片，外侧带垂边。o 是檐口角，out 指向山墙外。"""
    o, up, out = A3(*o), unit(A3(*up)), unit(A3(*out))
    n = np.cross(out, up)
    n = n if n[2] > 0 else -n
    V, F, k, we = [], [], [], []
    for j in range(int(math.ceil(S_ / e - .05))):
        q0, q1, c, b = j * e - .01, min(S_, (j + 1) * e + .02), a.rng.normal(1, .07), len(V)
        for q, h, kk in ((q0, th + .030, 1.08), (q1, .030, .86)):
            p = o + q * up
            V += [p - .20 * out + (h - .024) * n, p - .10 * out + (h + .012) * n, p + .035 * out + h * n, p + .045 * out + (h - .13) * n]
            k += [c * kk * f for f in (.95, 1.08, 1.0, .72)]
        F += [(b + i, b + i + 1, b + 5 + i, b + 4 + i) for i in range(3)]
        V += V[b:b + 4]
        F.append((b + 8, b + 9, b + 10, b + 11))
        k += [c * .5] * 4
        we += [0, .3, .5, .8]
    V = np.array(V)
    G = []
    for i, f in enumerate(F):
        nn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        ref = -up if i % 4 == 3 else n * .6 + out * .5
        G.append(f if np.dot(nn, ref) > 0 else f[::-1])
    a.put(K.Piece(V, G, we).box_uv(a.rng), "tile", col, 0, k=np.array(k), smooth=False, occ=.5)


def gable_roof(a, x0, x1, y0, y1, ov, ox, z, tan, col, wood="#7A5F4A", under="#A98F70", mossy=.12, gut="#8A857B", raft=.45, tiers=4, snow=True):
    """双坡瓦顶，脊沿 x：两面真瓦、山边袖瓦、大脊鬼瓦、露明的椽子和望板、破风板和垂鱼、檐沟、厚雪冰柱。返回脊高。"""
    X0, X1, Y0, Y1, ym = x0 - ox, x1 + ox, y0 - ov, y1 + ov, (y0 + y1) / 2
    c, zr = 1 / math.hypot(1, tan), z + (ym - y0 + ov) * tan
    run = ym - Y0
    for i, (o, u, d) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0)))):
        up = unit(A3(*d) + A3(0, 0, tan))
        tiles(a, o, u, up, X1 - X0, run / c, col, mossy=mossy * (1 + i))
        s_, o3, u3 = (1 if i == 0 else -1), A3(*o), A3(*u)
        for x, out in ((X0, (-1, 0, 0)), (X1, (1, 0, 0))):
            rake(a, (x, o[1], z), up, run / c, out, col)
            p = A3(x - out[0] * .035, o[1] - s_ * .02, z - .075)
            a.beam(p, p + up * (run / c + .02), .040, .20, wood, "wood", up=(0, -s_ * tan, 1), segs=2, b=.012)
            for q in (.33, .66):                                                                          # 露在山墙外的檩头
                pp = A3(x - out[0] * .02, o[1], z - .17) + up * run / c * q
                a.beam(pp - A3(*out) * (ox - .02), pp - A3(*out) * .05, .11, .13, wood, "wood")
        w = .06
        q = [o3 - [0, 0, w], o3 + u3 * (X1 - X0) - [0, 0, w], o3 + u3 * (X1 - X0) + up * run / c - [0, 0, w], o3 + up * run / c - [0, 0, w]]
        p = K.Piece(np.array(q), [(3, 2, 1, 0)], None, np.array([(0, run / c), (X1 - X0, run / c), (X1 - X0, 0), (0, 0)]))
        a.put(p, "board", under, 0, occ=.6)
        a.put(T.poly([v + [0, 0, .02] for v in q]), "wood", "#5A4A3E", 0, occ=.3)
        yw = y0 if i == 0 else y1
        rafters(a, X0 + .12, X1 - .12, o[1] + s_ * .03, yw + s_ * .02, z - .095 + .03 * tan, (ov - .01) * tan, .05, .065, raft, wood)
        a.beam((X0, o[1] - s_ * .012, z - .070), (X1, o[1] - s_ * .012, z - .070), .032, .125, wood, "wood", segs=3)
        gutter(a, (X0, o[1] - s_ * .085, z - .055), (X1, o[1] - s_ * .085, z - .06), gut)
        a.sn.ice((X0, o[1] - s_ * .07, z - .07), (X1, o[1] - s_ * .07, z - .07), int((X1 - X0) * 2.6), .34)
    ridge(a, (X0 - .02, ym, zr), (X1 + .02, ym, zr), col, r=.092, w=.22, tiers=tiers, big=1.15)
    for x, e in ((X0, -1), (X1, 1)):                                                                       # 垂鱼
        with a.at((x + e * .012, ym, zr - .16), pi / 2 if e > 0 else -pi / 2):
            H_ = [(0, .16), (.10, .08), (.085, -.06), (.17, -.13), (.10, -.21), (.045, -.17), (0, -.33)]
            O = H_ + [(-x_, z_) for x_, z_ in H_[-2:0:-1]]
            n = len(O)
            V = [(x_ * 1.1, y, z_) for y, f in ((.0, 1), (-.035, 1)) for x_, z_ in O]
            a.put(K.Piece(V, [tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [0] + [.7] * n).box_uv(a.rng), "wood", wood, .04)
            a.orb(0, -.04, .02, .036, .016, .036, mixc(wood, (1.2, 1.2, 1.15)), "wood", 6, 4)
    if snow:
        a.sn.lump(gable_h(Y0, Y1, z, tan, ym), X0, X1, Y0, Y1, 11, 12, .12, base=.10, r=.24, over=.10, droop=.02)
    return zr


def bench(a, x0, x1, y, h=.40, col="#9A7A56", d=.30):
    """长条凳。"""
    a.B(x0, x1, y - d / 2, y + d / 2, h - .045, h, col, "wood", .012)
    for x in (x0 + .14, x1 - .14):
        for e in SIDES:
            a.bar((x, y + e * d * .42, 0), (x, y + e * d * .30, h - .04), .05, .05, mixc(col, (.85, .83, .8)), "wood", up=(0, 1, 0), wear=.5)
        a.bar((x, y - d * .34, h * .4), (x, y + d * .34, h * .4), .03, .04, mixc(col, (.85, .83, .8)), "wood")


def drying(a, x, y, z, kind="onion", n=7):
    """檐下挂的一串：洋葱、玉米、萝卜。"""
    r = a.rng
    a.bar((x, y, z), (x, y, z - .08 - n * .055), .012, None, "#C9B07A", "cloth", caps=False)
    for i in range(n):
        t, zz = i * 2.4, z - .10 - i * .055
        if kind == "onion":
            a.orb(x + .045 * cos(t), y + .030 * sin(t), zz, .044, .042, .040, ("#C98A4A", "#D59A56", "#B97A3E")[i % 3], "paint", 7, 5, .05)
        else:
            a.turn([(.010, 0), (.026, .03), (.024, .12), (.006, .15)], x + .035 * cos(t), y + .025 * sin(t), zz - .10, ("#E8B53E", "#E0A62E", "#F0C95A")[i % 3], "paint", 6)


def shelf_pots(a, x, y, n=3, w=.95):
    """两层花架，摆满小盆。"""
    c = "#8A6A4C"
    for zz, d in ((.42, .0), (.16, -.20)):
        a.B(x - w / 2, x + w / 2, y + d - .10, y + d + .10, zz - .025, zz, c, "wood", .006)
    for e in SIDES:
        a.bar((x + e * (w / 2 - .05), y + .08, 0), (x + e * (w / 2 - .05), y + .08, .42), .035, None, c, "wood", up=(0, 1, 0))
        a.bar((x + e * (w / 2 - .05), y - .28, 0), (x + e * (w / 2 - .05), y + .02, .40), .035, None, c, "wood")
    cs = ("#B96F4E", "#8E9A94", "#C9BFA8", "#5F7F96", "#C98F62")
    fl = ("#E9828F", ("#F3C95E", "#F0B24A"), ("#9FB2DA", "#C6B4DE"), "#F3EFE4", "#D9667A")
    for i in range(n * 2):
        u = x - w / 2 + (i % n + .5) * w / n
        zz, d = ((.42, 0), (.16, -.20))[i // n]
        pot(a, u, y + d, zz, .070, .10, cs[int(a.rng.integers(5))], .20, ("mum", "blade", "bush")[int(a.rng.integers(3))], fl[int(a.rng.integers(5))], 10)


def log_pile(a, x0, x1, y0, y1, h=.9, r=.075, roof=True):
    """劈柴垛：木柴头朝 -y，端面看得见年轮；两头立桩，上面盖一块铁皮，压着石头。"""
    rr, j, z = a.rng, 0, r
    while z < h:
        n = int((x1 - x0) / (2 * r))
        for i in range(n - j % 2):
            x, q = x0 + r + (i + .5 * (j % 2)) * 2 * r, r * rr.uniform(.82, 1.04)
            y = y0 + rr.uniform(-.03, .03)
            t = np.arange(6) * TAU / 6 + rr.uniform(0, 1)
            half = rr.random() < .35
            P = [(x + q * cos(v), z + q * (sin(v) if not half else max(sin(v), -.25))) for v in t]
            V = [(u, y, w) for u, w in P] + [(u, y1, w) for u, w in P]
            a.put(K.Piece(V, [(k, 6 + k, 6 + (k + 1) % 6, (k + 1) % 6) for k in range(6) if sin(t[k]) > -.6 or i in (0, n - 1)]).box_uv(rr), "wood", ("#7C6147", "#8A6C50", "#6E563F")[int(rr.integers(3))], .06, occ=.6)
            a.put(K.Piece(V[:6], [tuple(range(6))], None, cuv("bark", [(.5 + .47 * cos(v), .5 + .47 * sin(v)) for v in t])), "pane", mixc("#FFFFFF", rr.normal(1, .08) * A3(1, .98, .95)), 0, occ=.5)
        z += r * 1.78
        j += 1
    for x in (x0 - .05, x1 + .05):
        a.beam((x, (y0 + y1) / 2, 0), (x, (y0 + y1) / 2, h + .12), .07, .07, "#7C604A", up=(0, 1, 0))
    if roof:
        a.put(T.slab([(x0 - .12, y0 - .12, h + .12), (x1 + .12, y0 - .12, h + .12), (x1 + .12, y1 + .04, h + .20), (x0 - .12, y1 + .04, h + .20)], .02), "sheet", "#8FA3A0", 0)
        for u in np.linspace(x0, x1, int((x1 - x0) / .16) + 1):
            a.bar((u, y0 - .12, h + .128), (u, y1 + .04, h + .208), .030, .016, "#8FA3A0", "sheet", caps=True)
        for u in (x0 + .2, x1 - .25):
            a.put(K.stone(rr, .22, .17, .12, n=2, corner=.4).move(u, (y0 + y1) / 2, h + .22), "stone", "#A19E94", .04)
        a.sn.lump(lambda u, v: h + .13 + (v - y0 + .12) / (y1 - y0 + .16) * .08, x0 - .12, x1 + .12, y0 - .12, y1 + .04, 2, 1, .10)


def pole_stand(a, x0, x1, y, z=1.75, kinds=None):
    """落地晾衣架：两根立杆带三层弯钩，底下水泥墩，两根竿。"""
    for x in (x0, x1):
        a.B(x - .16, x + .16, y - .16, y + .16, -.05, .09, CONC, "stone", .02)
        a.tube([(x, y, .05), (x, y, z + .10)], .021, "#C9CBC6", "paint", 7)
        for q in (z - .45, z):
            a.tube([(x, y - .22, q + .09), (x, y - .17, q + .01), (x, y, q), (x, y + .17, q + .01), (x, y + .22, q + .09)], .011, "#C9CBC6", "paint", 5)
    line(a, x0 - .15, x1 + .15, y - .165, z + .03, kinds=kinds)
    a.tube([(x0 - .2, y + .165, z + .03), (x1 + .2, y + .165, z + .03)], .014, "#8FB0A0", "paint", 6)


def HouseB(a, d, c):
    """二层木造：深棕瓦双坡顶，一层外凸带一道长披檐；下半截风化的下见板，檐下吊着洋葱玉米，窗下一条长凳。"""
    x0, x1, y0, y1, yf, z, tan, ov = d["x0"], d["x1"], d["y0"], d["y1"], d["yf"], d["z"], d["tan"], d["ov"]
    low, up_, zp, WD = T.sides(x0, x1, yf, y1), T.sides(x0, x1, y0, y1), d["zp"], "#7A5F4A"
    top, zc = z + ov * tan - .15, zp + .55 * .4 - .12
    ze = zp + (y0 - yf + .55) * .42
    UVO = dict(F=(.3, .2), R=(1.1, .7), L=(2.3, .4), B=(3.7, 1.2))                                          # 上下两截墙接着同一张底子
    footing(a, x0, x1, yf, y1, .34)
    F1 = [dict(kind="lattice", x=4.85, w=1.80, z=.40, h=2.02, col="#74543C", cell="slats", bars=5), dict(x=.75, z=.95, w=2.9, h=1.35, cell="shoji", wood=True, frame="#7E6048", item=[("vase", .16)])]
    R1 = [dict(x=1.2, z=1.35, w=1.5, h=.95, item=[("plant", .3), ("daruma", .7)]), dict(x=4.6, z=1.45, w=1.1, h=.8, cell="frost", grille=1)]
    L1 = [dict(x=1.0, z=1.35, w=1.5, h=.95, lat=True), dict(x=4.2, z=1.35, w=1.4, h=.95, item=("cat", .6))]
    B1 = [dict(kind="door", x=5.6, z=.36, h=2.0, col="#7F8C86", glass="frost", mat="sheet"), dict(x=.8, z=1.35, w=1.6, h=.95, item=("bottles", .4)), dict(x=3.5, z=1.5, w=.7, h=.7, cell="frost", panes=1, grille=1)]
    H_ = lambda it: [(i["x"] - .09, i["z"] - .08, i.get("w", .95) + .18, i["h"] + .18) for i in it]
    for k, it, L_, zt in (("F", F1, 7.6, zc), ("R", R1, 7.0, 2.70), ("L", L1, 7.0, 2.70), ("B", B1, 7.6, 2.85)):
        face(a, low[k], .28, zt, c["wall"], it, "plaster", (3, 1, 1, 0, int(k in "RB")), damp=0, eave=False, uvo=UVO[k])
        with a.at(*low[k][:2]):
            clap(a, L_, .34, 1.18, c["low"], H_(it), .21, batten=.91)
            for h in cutrow([(0, L_)], H_(it), 1.19, 1.21):
                a.extr([(0, 1.235), (-.050, 1.215), (-.054, 1.200), (-.044, 1.165), (0, 1.165)], h[0], h[1], "wood", "#6B5140", [.2, .9, .4, 0, 0], segs=max(1, int((h[1] - h[0]) / 1.8)))
    for s, x in ((1, x1), (-1, x0)):                                                                       # 披檐两头的三角墙
        P = [(x, yf, 2.70), (x, y0, 2.70), (x, y0, ze - .10), (x, yf, zc)]
        a.put(T.poly(P if s > 0 else P[::-1]), "plaster", c["wall"], 0)
    face(a, up_["F"], ze - .2, top, c["wall"], [dict(x=.8, z=3.72, w=2.2, h=1.15, shut=1, shutcol="#8A745E", rail="#8E7A66", item=("teru", .5)), dict(x=5.0, z=3.72, w=1.7, h=1.15, rail="#8E7A66")], damp=.5)
    face(a, up_["R"], 2.70, top, c["wall"], [dict(x=2.1, z=3.7, w=1.5, h=1.05, hood="#7A6A5C", item=("books", .3))], old=(3, 2, 2, 0, 0), damp=0, uvo=(UVO["R"][0] + 1.2, UVO["R"][1]))
    face(a, up_["L"], 2.70, top, c["wall"], [dict(x=2.1, z=3.7, w=1.5, h=1.05, hood="#7A6A5C", box=("#F3C95E", "#E9A23E"))], old=(3, 2, 2, 0, 0), damp=0, uvo=UVO["L"])
    face(a, up_["B"], 2.85, top, c["wall"], [dict(x=.9, z=3.7, w=1.5, h=1.05), dict(x=4.9, z=3.7, w=1.6, h=1.05, rail="#8E7A66")], old=(5, 1, 1, 0, 0), damp=0, uvo=UVO["B"])
    for k in "RL":
        with a.at(*up_[k][:2]):
            D = y1 - y0
            tri_wall(a, D, top, tan, c["wall"])
            for zz in (2.95, top):
                a.beam((-.03, -.025, zz), (D + .03, -.025, zz), .05, .15, c["low"], "wood", segs=2)
            for u in (D * .25, D * .5, D * .75):
                a.beam((u, -.025, top + .06), (u, -.025, top + min(u, D - u) * tan - .12), .05, .12, c["low"], "wood", up=(0, 1, 0))
            a.beam((D * .25, -.028, top + D * .25 * tan - .30), (D * .75, -.028, top + D * .25 * tan - .30), .05, .11, c["low"], "wood")
            ring(a, D / 2 - .62, top + .22, .44, .42, [(.03, 0), (.03, -.05), (0, -.05), (0, -.01)], WD, "wood", [.2, .8, .2])        # 山墙透气格
            a.b(D / 2 - .62, D / 2 - .18, -.008, 0, top + .22, top + .64, "#3A322B", "wood", "k", j=0)
            for q in range(5):
                a.extr([(-.012, top + .23 + q * .085), (-.045, top + .255 + q * .085), (-.040, top + .270 + q * .085), (-.012, top + .245 + q * .085)], D / 2 - .62, D / 2 - .18, "wood", WD, [.7, .3, 0, 0], caps=False)
    for (Y0_, Z0, Z1) in ((yf, .34, 2.72), (y0, 2.75, top)):                                                # 角柱
        for x in (x0, x1):
            for y in ((Y0_, y1) if Y0_ == y0 else (yf, y1)):
                s, t = (1 if x == x0 else -1), (1 if y == Y0_ else -1)
                a.beam((x + s * .045, y + t * .045, Z0), (x + s * .045, y + t * .045, Z1), .135, .135, WD, "wood", up=(0, 1, 0), b=.012, segs=2)
    pent(a, x0 - .35, x1 + .35, y0, y0 - yf + .55, zp, .42, c["roof"], WD, gut=True)
    gable_roof(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], WD)
    a.B(.85, 3.05, yf - .75, yf, -.2, .13, "#B9B4A7", "stone", .02)
    paving(a, .85, 3.05, yf - .75, yf - .36, .16, 5, 1, "#C2BAA8")
    a.B(1.05, 2.85, yf - .36, yf, .1, .32, "#C5C0B2", "stone", .02)
    with a.at((x0, yf, 0)):
        lamp(a, 4.55, 2.02, style="globe")
        plate_(a, 4.52, 1.42, "n_kobayashi")
        intercom(a, 4.52, 1.20)
        mailbox(a, 7.08, 1.32, "#5F7F78", .32, .24)
        emeter(a, 3.93, 1.48, 2.55)
        shoes(a, 5.25, -.52, .16, .2, "#5B7F6A", "boot")
        shoes(a, 6.15, -.24, .32, -.1, "#7A5236", "geta")
        umbrellas(a, 6.90, -.22, .16)
        bench(a, .95, 3.05, -.36)
        a.puff(1.15, 1.58, -.52, -.20, .40, .455, "#5B7FA0", corner=.4)
        R.teapot(a, 2.35, -.36, .40, .95, "#8C4A36")
        R.cup(a, 2.58, -.42, .40)
        a.turn([(.20, 0), (.24, .06), (.245, .10), (.22, .09), (.001, .07)], 1.95, -.36, .40, "#C2A066", "cloth", 11)                    # 笸箩里几个柿子
        for i in range(5):
            a.orb(1.95 + .10 * cos(i * 1.3) * (i > 0), -.36 + .10 * sin(i * 1.3) * (i > 0), .50, .048, .048, .042, "#E0762A", "paint", 7, 5)
        for i, kd in enumerate(("onion", "corn", "onion", "corn")):
            drying(a, .55 + i * .30, -.34, 2.62, kd, (8, 6, 7, 7)[i])
        chime(a, 3.45, -.40, 2.60)
        shelf_pots(a, 3.62, -.42)
        for i in range(3):
            pot(a, .30 + i * .27, -.80 - .10 * (i % 2), 0, .13, (.20, .25, .20)[i], ("#B96F4E", "#8E9A94", "#C98F62")[i], (.32, .5, .30)[i], ("bush", "rose", "mum")[i], (None, "#E9828F", ("#E9B64A", "#F3D25E"))[i])
        broom(a, 7.38, -.34, 0, (.02, .28))
        weeds(a, .2, 4.6, -.06, 14)
        weeds(a, 6.9, 7.6, -.06, 3)
    ac(a, x0 - .28, 1.6, 0, -pi / 2, pipe_=1.08, side=-1)
    with a.at(*low["L"][:2]):
        log_pile(a, 5.75, 6.95, -.62, -.10, .92)
        weeds(a, .2, 5.6, -.08, 12)
        vent(a, 3.2, 2.35)
        a.tube([(3.35, -.22, .06), (3.55, -.02, 1.9)], .018, "#A98650", "wood", 5)                                                       # 靠墙的竹竿和铁锹
        a.tube([(3.50, -.20, .30), (3.62, -.02, 1.45)], .015, "#8A6C50", "wood", 5)
        a.put(K.Piece([(3.42, -.24, .02), (3.58, -.24, .02), (3.58, -.215, .24), (3.50, -.205, .30), (3.42, -.215, .24)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)]).box_uv(), "sheet", "#8E9694", .02)
    with a.at(*low["R"][:2]):
        gasmeter(a, .55, .60)
        hood(a, 3.55, 2.20, .85)
        drain(a, .2, 6.8)
        weeds(a, .3, 6.7, -.08, 12)
        pole(a, 4.2, 1.2, 2.7)
        pic = a.pic("street", [(6.68, -.042, 1.40), (6.82, -.042, 1.40), (6.82, -.042, 1.96), (6.68, -.042, 1.96)])
        a.b(6.675, 6.825, -.041, 0, 1.395, 1.965, "#E9E6DC", "paint", "k", j=0)
    gas(a, x0 + 2.6, y1 + .27, 0, 2, pi)
    with a.at(*low["B"][:2]):
        heater(a, 4.75, 1.2)
        hood(a, 2.75, 2.3, .85)
        a.B(5.45, 6.75, -.70, 0, -.1, .32, CONC, "stone", .02)
        a.turn([(.17, 0), (.20, .02), (.225, .42), (.235, .43), (.235, .46), (.12, .52), (.001, .53)], 7.15, -.32, 0, "#8E9A94", "paint", 12)
        ladder(a, (1.0, -.10, .75), (3.3, -.10, .75), .34, "#A98A66", "wood")
        weeds(a, .2, 5.4, -.08, 9)
    spout(a, (x1 + .06, y0 - ov - .085, z - .06), (x1 + .06, y0 + .20), ze + .2, out=(1, 0))
    spout(a, (x1 + .06, y1 + ov + .085, z - .06), (x1 + .06, y1 - .20), .06, out=(1, 0))
    spout(a, (x0 - .10, yf - .55 - .075, zp - .05), (x0 - .06, yf + .20), .06, out=(-1, 0))
    aerial(a, x0 + 1.4, y1 - 2.6, z + 1.5, .9)


def cat_nap(a, x, y, z, yaw=0.0, col="#E9DFCB", spots="#C98548"):
    """蜷成一团睡着的猫。"""
    with a.at((x, y, z), yaw):
        a.puff(-.19, .19, -.15, .15, .0, .125, col, n=2, corner=.5)
        a.orb(-.14, -.09, .075, .070, .062, .055, col, "cloth", 9, 6)
        a.puff(.0, .185, -.10, .13, .055, .135, spots, n=1, corner=.45)
        for e in (0, 1):
            a.put(K.Piece([(-.18 + e * .06, -.11, .115), (-.14 + e * .06, -.11, .115), (-.16 + e * .06, -.08, .115), (-.165 + e * .065, -.10, .157)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]).box_uv(), "cloth", spots, 0)
        a.tube([(.19, .01, .035), (.15, -.17, .025), (-.01, -.21, .025)], [.022, .020, .012], spots, "cloth", 6)


def coil_pig(a, x, y, z, yaw=0.0):
    """蚊香小猪：肚子里的蚊香冒着烟。"""
    with a.at((x, y, z), yaw):
        a.turn([(.045, -.11), (.075, -.09), (.095, -.02), (.090, .07), (.062, .11), (.052, .105), (.052, .02), (.001, .0)], 0, 0, .10, "#E9D9C6", "paint", 12, rot=(0, pi / 2, 0))
        a.turn([(.030, 0), (.034, .035), (.022, .036), (.001, .02)], -.10, 0, .115, "#E0BBA6", "paint", 8, rot=(0, -pi / 2, 0))
        for e in SIDES:
            for u in (-.05, .05):
                a.turn([(.016, 0), (.020, .035)], u, e * .045, 0, "#E9D9C6", "paint", 6)
            a.put(K.Piece([(-.055, e * .03, .180), (-.03, e * .055, .172), (-.05, e * .055, .218)], [(0, 1, 2), (2, 1, 0)]).box_uv(), "paint", "#E0BBA6", 0)
        a.bar((.06, 0, .10), (.03, 0, .10), .006, None, "#5F8F5A", "paint")


def pump(a, x, y, yaw=0.0):
    """手压井：水泥井台、铸铁泵身、弯把手、出水口套着布袋，底下一只木桶。"""
    with a.at((x, y, 0), yaw):
        a.put(topbox(a.rng, -.45, .45, -.60, .35, -.1, .10, .03), "stone", CONC, .02)
        g = "#5F8276"
        a.turn([(.075, .10), (.085, .12), (.060, .16), (.055, .52), (.090, .56), (.095, .74), (.080, .78), (.060, .80), (.001, .81)], 0, .05, 0, g, "sheet", 11)
        a.tube([(0, -.02, .66), (0, -.14, .665), (0, -.21, .60)], [.034, .030, .030], g, "sheet", 7)
        a.turn([(.040, 0), (.044, .10), (.030, .16), (.034, .17)], 0, -.215, .44, "#E9E3D3", "cloth", 7)
        a.bar((0, .05, .78), (0, .05, .94), .030, None, g, "sheet", up=(0, 1, 0))
        a.tube([(.0, -.10, .955), (0, .05, .94), (0, .30, .80), (0, .52, .52), (0, .56, .44)], [.014, .018, .016, .015, .017], g, "sheet", 6)
        tub(a, 0, -.36, .10, .17, .22)


def tub(a, x, y, z, r=.2, h=.25, col="#A98A62", water=True):
    """箍桶：一条条桶板，两道竹箍，里头有水。"""
    k = np.tile(a.rng.normal(1, .10, 12), 4)
    a.turn([(r * .86, 0), (r, h), (r * .90, h), (r * .82, h * .72)], x, y, z, col, "wood", 12, k=k, smooth=False)
    for q in (.22, .74):
        a.turn([(r * (.86 + .14 * q) + .003, h * q - .012), (r * (.86 + .14 * q) + .009, h * q), (r * (.86 + .14 * q) + .004, h * q + .012)], x, y, z, "#6E5236", "wood", 12)
    if water:
        a.put(T.disc((x, y, z + h * .74), r * .86, 12, "z"), "paint", "#7FB0BC", 0, occ=.2)


def hat(a, x, z, y=-.02):
    """挂在墙上的草帽。"""
    a.turn([(.21, .0), (.20, .012), (.115, .022), (.100, .085), (.060, .110), (.001, .114)], x, y, z, "#D9BC82", "cloth", 14, rot=(pi / 2 + .12, 0, 0))
    a.turn([(.118, .024), (.112, .048)], x, y - .002, z, "#B5523C", "cloth", 14, rot=(pi / 2 + .12, 0, 0))


def irimoya(a, d, col, wood="#6B5444"):
    """歇山顶：前后两坡到脊，两侧收在山花；五条脊、鬼瓦、木连格子的山花、破风板和垂鱼。"""
    x0, x1, y0, y1, ov, z, tan, g = d["x0"], d["x1"], d["y0"], d["y1"], d["ov"], d["z"], d["tan"], d["hip"]
    X0, X1, Y0, Y1 = x0 - ov, x1 + ov, y0 - ov, y1 + ov
    c, run = 1 / math.hypot(1, tan), (Y1 - Y0) / 2
    zr, W, D, over = z + run * tan, X1 - X0, Y1 - Y0, .30
    lo = lambda q: q * c if q * c < g else g - over
    for i, (o, u, dd) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0)))):
        tiles(a, o, u, A3(*dd) + A3(0, 0, tan), W, run / c, col, lo, lambda q: W - lo(q), curve=.05, mossy=.14 * (1 + i), e=.36, pitch=.36)
    for o, u, dd in (((X1, Y0, z), (0, 1, 0), (-1, 0, 0)), ((X0, Y1, z), (0, -1, 0), (1, 0, 0))):
        tiles(a, o, u, A3(*dd) + A3(0, 0, tan), D, (g + .12) / c, col, lambda q: q * c, lambda q: D - q * c, curve=.03, mossy=.18, e=.36, pitch=.36)
    zg, gx0, gx1 = z + g * tan, X0 + g, X1 - g
    deck_roof(a, [[(X0, Y0, z), (X1, Y0, z), (gx1, Y0 + g, zg), (gx0, Y0 + g, zg)], [(gx0 - over, Y0 + g, zg), (gx1 + over, Y0 + g, zg), (gx1 + over, 0, zr), (gx0 - over, 0, zr)],
                  [(X1, Y1, z), (X0, Y1, z), (gx0, Y1 - g, zg), (gx1, Y1 - g, zg)], [(gx1 + over, Y1 - g, zg), (gx0 - over, Y1 - g, zg), (gx0 - over, 0, zr), (gx1 + over, 0, zr)],
                  [(X1, Y0, z), (X1, Y1, z), (gx1, Y1 - g, zg), (gx1, Y0 + g, zg)], [(X0, Y1, z), (X0, Y0, z), (gx0, Y0 + g, zg), (gx0, Y1 - g, zg)]])
    ridge(a, (gx0 - over - .05, 0, zr), (gx1 + over + .05, 0, zr), col, r=.105, w=.26, tiers=5, sag=.03, big=1.35)
    for s, X_ in ((1, X0), (-1, X1)):
        xg = X_ + s * (g + .02)
        for t, Y_ in ((1, Y0), (-1, Y1)):
            ridge(a, (X_ + s * g, Y_ + t * g, zg + .02), (X_ + s * .05, Y_ + t * .05, z + .06), col, .075, .18, 2, ends=(False, True), big=.9)
            p, q = A3(X_ + s * (g - over), Y_ + t * (g - .06), zg - .02), A3(X_ + s * (g - over), 0, zr - .02)
            a.beam(p + [0, 0, -.05], q + [0, 0, -.05], .055, .22, wood, "wood", up=(0, -t * tan, 1), segs=2, b=.014)
            up = unit(q - p)
            rake(a, p - [0, 0, .02], up, float(np.linalg.norm(q - p)), (-s, 0, 0), col)
            u = [p + [0, 0, -.12], q + [0, 0, -.12], A3(xg, 0, zr - .14), A3(xg, Y_ + t * (g - .06), zg - .14)]                       # 山花出檐的底板
            a.put(T.poly(u if np.cross(u[1] - u[0], u[2] - u[0])[2] < 0 else u[::-1]), "board", "#8A6C52", 0, occ=.6)
        with a.at((xg - s * .0, (Y0 + g) if s < 0 else (Y1 - g), 0), pi / 2 if s < 0 else -pi / 2):                                       # 山花：木连格子
            L_ = D - 2 * g
            tri_wall(a, L_, zg - .05, tan * (zr - .08 - zg + .05) / (L_ / 2 * tan), "#5E4B3C", "wood", 6)
            hh = lambda u: zg - .05 + min(u, L_ - u) * (zr - .13 - zg) / (L_ / 2)
            for u in np.arange(.22, L_ - .15, .17):
                a.bar((u, -.030, zg), (u, -.030, hh(u)), .034, .030, "#7A5F4A", "wood", up=(0, -1, 0), caps=False)
            for q in np.arange(zg + .20, zr - .25, .17):
                w = (q - zg + .05) / ((zr - .13 - zg) / (L_ / 2))
                a.bar((w, -.040, q), (L_ - w, -.040, q), .022, .030, "#7A5F4A", "wood", up=(0, 0, 1), caps=False)
            a.beam((-.05, -.05, zg + .07), (L_ + .05, -.05, zg + .07), .06, .16, "#7A5F4A", "wood", segs=2)
        with a.at((X_ + s * (g - over - .04), 0, zr - .20), -pi / 2 if s > 0 else pi / 2):
            H_ = [(0, .16), (.12, .08), (.10, -.07), (.20, -.15), (.12, -.25), (.05, -.20), (0, -.40)]
            O = H_ + [(-x_, z_) for x_, z_ in H_[-2:0:-1]]
            n = len(O)
            V = [(x_ * 1.1, y, z_) for y in (.0, -.04) for x_, z_ in O]
            a.put(K.Piece(V, [tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [0] + [.7] * n).box_uv(a.rng), "wood", wood, .04)
            a.orb(0, -.045, .02, .042, .018, .042, mixc(wood, (1.25, 1.25, 1.2)), "wood", 7, 5)
    soffit(a, x0, x1, y0, y1, ov, z, "#B79E7E", wood, mat="board", raft="#8A6C52")
    for p, q in (((X0, Y0 - .075), (X1, Y0 - .075)), ((X1 + .075, Y0), (X1 + .075, Y1)), ((X1, Y1 + .075), (X0, Y1 + .075)), ((X0 - .075, Y1), (X0 - .075, Y0))):
        gutter(a, (*p, z - .055), (*q, z - .055), "#7E8480")
        a.sn.ice((*(A3(*p, 0)[:2] * .995), z - .07), (*(A3(*q, 0)[:2] * .995), z - .07), int(math.dist(p, q) * 1.9), .32)
    zf, zs = lambda y: z + tan * min(y - Y0, Y1 - y), lambda x: z + tan * min(x - X0, X1 - x)
    kw = dict(base=.10, r=.24, over=.10, droop=.02)
    a.sn.lump(lambda x, y: zf(y), gx0 - over, gx1 + over, Y0, Y1, 8, 9, .12, **{**kw, "over": .06})
    a.sn.lump(lambda x, y: min(zf(y), zs(x)), X0, gx0 - .02, Y0, Y1, 2, 9, .12, **kw)
    a.sn.lump(lambda x, y: min(zf(y), zs(x)), gx1 + .02, X1, Y0, Y1, 2, 9, .12, **kw)
    return zr


def HouseC(a, d, c):
    """平房：青灰瓦歇山顶，柱子露明的真壁，烧杉板腰墙，南面障子门带一条外廊；院里有手压井、柴垛、晾衣竹竿。"""
    x0, x1, y0, y1, z, ov = d["x0"], d["x1"], d["y0"], d["y1"], d["z"], d["ov"]
    S_, top, PO = T.sides(x0, x1, y0, y1), z + .02, "#7C604A"
    footing(a, x0, x1, y0, y1, .42, "#B5B0A4", .06)
    F1 = [dict(kind="lattice", x=1.15, w=1.85, z=.46, h=2.0, col="#7C5A40", bars=6), dict(x=4.4, z=.52, w=2.7, h=1.95, cell="shoji", lit=True, mid=True, sill=False, frame="#8A6A50", wood=True),
          dict(x=7.3, z=.52, w=2.7, h=1.95, cell="shoji", mid=True, sill=False, frame="#8A6A50", wood=True, ajar=1)]
    R1 = [dict(x=1.2, z=1.15, w=1.8, h=1.1, lat=True, cell="shoji", frame="#8A6A50", wood=True), dict(x=4.7, z=1.45, w=1.0, h=.75, cell="frost", grille=1)]
    L1 = [dict(x=1.0, z=1.15, w=1.6, h=1.1, item=[("cat", .3), ("plant", .75)]), dict(x=4.4, z=1.15, w=1.6, h=1.1, lat=True, cell="shoji", frame="#8A6A50", wood=True)]
    B1 = [dict(x=1.0, z=1.2, w=1.6, h=1.05, item=("bear", .3)), dict(kind="door", x=4.0, z=.44, h=1.95, col="#7C6350", glass="frost"), dict(x=5.8, z=1.4, w=1.4, h=.8, cell="frost", grille=1, item=("bottles", .7)), dict(x=8.3, z=1.2, w=1.6, h=1.05, item=[("daruma", .3), ("vase", .7)])]
    for k, it in (("F", F1), ("R", R1), ("L", L1), ("B", B1)):
        L_, H_ = S_[k][2], [(i["x"] - .09, i["z"] - .08, i.get("w", .95) + .18, i["h"] + .18) for i in it]
        face(a, S_[k], .36, top, c["wall"], it, "plaster", (3, 2, 1, 0, int(k != "F")), damp=0)
        with a.at(*S_[k][:2]):
            clap(a, L_, .42, 1.0, c["low"], H_, .195, vary=.12, batten=.0)
            for u in np.linspace(.06, L_ - .06, 7 if L_ > 8 else 5):
                if not any(i["x"] - .02 < u < i["x"] + i.get("w", .95) + .02 for i in it):
                    a.beam((u, -.012, .40), (u, -.012, top), .125, .085, PO, "wood", up=(0, 1, 0), b=.010)
            a.beam((0, -.022, 2.62), (L_, -.022, 2.62), .065, .135, PO, "wood", segs=max(3, int(L_ / 2)))
            for u, v in cutrow([(0, L_)], H_, 1.01, 1.03):
                a.beam((u, -.028, 1.02), (v, -.028, 1.02), .055, .06, PO, "wood", segs=2 if v - u > 2 else 1)
    irimoya(a, d, c["roof"])
    with a.at((x0, y0, 0)):
        # 外廊：三段长板错着接，廊下柱落在石头上
        r = a.rng
        for i in range(5):
            q = 4.25
            for w in ((1.9, 2.3, 1.75), (2.6, 1.6, 1.75), (1.4, 2.7, 1.85))[i % 3]:
                a.B(q + .002, q + w - .002, -.82 + i * .164, -.665 + i * .164, .395, .45, "#A88862", "wood", .009, j=.09)
                q += w
        a.beam((4.25, -.78, .355), (10.2, -.78, .355), .07, .085, PO, "wood", segs=3)
        for u in (4.4, 5.85, 7.3, 8.75, 10.05):
            a.beam((u, -.72, .04), (u, -.72, .33), .09, .09, PO, "wood", up=(0, 1, 0))
            a.put(K.stone(r, .24, .24, .14, n=2, corner=.4).move(u, -.72, .0), "stone", "#A9A79E", .04)
        a.put(K.stone(r, 1.3, .50, .34, n=3, corner=.35).move(6.9, -1.18, .05), "stone", "#A9A79E", .02)
        shoes(a, 6.68, -1.18, .215, .1, "#7A5236", "geta")
        shoes(a, 7.18, -1.16, .215, -.25, "#C9583F")
        a.puff(5.25, 5.72, -.62, -.18, .45, .51, "#5B7FA0", corner=.4)
        a.puff(6.05, 6.52, -.64, -.20, .45, .51, "#B5523C", corner=.4)
        tray = (5.88, -.40)
        a.B(tray[0] - .11, tray[0] + .11, tray[1] - .15, tray[1] + .15, .45, .462, "#6B4030", "wood", .005)
        R.teapot(a, tray[0], tray[1] + .05, .462, .8, "#7F97A0")
        R.cup(a, tray[0] - .04, tray[1] - .09, .462)
        cat_nap(a, 9.55, -.38, .45, .3, "#5F5A55", "#46423F")
        coil_pig(a, 4.62, -.40, .45, .5)
        chime(a, 7.05, -.62, 2.72)
        for u, kk in ((8.20, 8), (8.50, 6)):
            kaki(a, u, -.60, 2.74, kk)
        # 玄关：铺石、踏石、纸灯、门牌
        a.B(.75, 3.4, -1.25, 0, -.2, .25, "#AFAA9D", "stone", .02)
        paving(a, .75, 3.4, -1.25, -.02, .28, 5, 3, "#BDB6A6")
        a.put(K.stone(r, 1.5, .55, .30, n=3, corner=.35).move(2.07, -1.55, .02), "stone", "#A9A79E", .02)
        lamp(a, 3.36, 1.90)
        plate_(a, .86, 1.62, "n_yamamoto")
        mailbox(a, 3.92, 1.18, "#8A6242", .30, .24)
        umbrellas(a, 1.02, -.26, .28)
        shoes(a, 2.35, -.45, .28, .1, "#5B7F6A", "boot")
        hat(a, .46, 1.62, -.06)
        broom(a, 3.62, -.34, 0, (.03, .28))
        for i, (px, py) in enumerate(((.25, -.95), (.52, -1.50), (3.75, -.72), (3.68, -1.22))):
            pot(a, px, py, 0, .15 + .03 * (i == 1), .24, ("#6F7F86", "#B96F4E", "#8E7A62", "#8E9A94")[i], (.55, .32, .42, .30)[i], ("pine", "mum", "blade", "mum")[i], (None, "#E07B8B", None, ("#9FB2DA", "#C6B4DE"))[i])
        # 晾衣竹竿
        a.tube([(3.9, -.95, 2.05), (10.4, -.95, 2.05)], .019, "#B99C6E", "wood", 6)
        for u in (3.95, 10.35):
            a.beam((u, -.95, 0), (u, -.95, 2.12), .055, .055, PO, "wood", up=(0, 1, 0))
            a.bar((u, -1.10, 2.10), (u, -.95, 2.0), .03, None, PO, "wood")
        towel(a, 9.35, -.95, 2.05, .85, 1.05, "#E9E4D6", "c_navy")
        shirt(a, 8.0, -.95, 2.03, .46, .60, "#A9C4D4")
        towel(a, 7.35, -.95, 2.05, .34, .62, "#F1EDE2")
        weeds(a, 4.2, 10.4, -.30, 14, .16)
        weeds(a, .0, .7, -.08, 3)
        weeds(a, .7, 3.4, -1.30, 5, .12)
    ac(a, x1 + .28, 1.2, 0, pi / 2, pipe_=2.35)
    gas(a, x0 + 5.6, y1 + .27, 0, 2, pi)
    with a.at(*S_["R"][:2]):
        log_pile(a, .35, 2.9, -.66, -.10, .78, .085)
        hood(a, 3.75, 2.25, .85)
        gasmeter(a, 6.65, .60)
        weeds(a, 3.0, 6.9, -.08, 9)
        emeter(a, 6.10, 1.45, 2.6)
    with a.at(*S_["L"][:2]):
        pump(a, 3.55, -.75)
        bucket(a, 2.95, -.55, 0, "#6FA0B4")
        weeds(a, .2, 7.0, -.08, 15)
        a.tube([(6.55, -.20, .05), (6.72, -.02, 2.0)], .018, "#A98650", "wood", 5)
        a.tube([(6.70, -.24, .05), (6.86, -.02, 1.8)], .016, "#B99C6E", "wood", 5)
        drain(a, 4.2, 7.0)
    with a.at(*S_["B"][:2]):
        heater(a, 7.72, 1.2)
        hood(a, 5.35, 2.3, .85)
        a.B(3.85, 5.1, -.70, 0, -.1, .38, CONC, "stone", .02)
        a.B(3.95, 5.0, -1.02, -.70, -.1, .19, CONC, "stone", .02)
        tub(a, 6.4, -.40, 0, .24, .30)
        for i, u in enumerate((.6, 1.1, 1.65)):
            a.turn([(.10, 0), (.17, .10), (.18, .28), (.12, .38), (.13, .40), (.001, .40)], u, -.34, 0, ("#7A5A44", "#8E6A4E", "#6E5848")[i], "paint", 11)                # 腌菜坛子
            a.put(K.stone(r, .15, .13, .09, n=1, corner=.4).move(u, -.34, .43), "stone", "#A9A79E", .04)
        weeds(a, 2.0, 10.6, -.08, 14)
        ladder(a, (8.2, -.10, .72), (10.6, -.10, .72), .32, "#A98A66", "wood")
    spout(a, (x0 + .30, y0 - ov - .075, z - .06), (x0 + .02, y0 - .07), .06, "#7E8480", out=(-1, 0))
    spout(a, (x1 - .30, y1 + ov + .075, z - .06), (x1 - .02, y1 + .07), .06, "#7E8480", out=(1, 0))


def seams(a, o, u, up, W, S_, col, pitch=.42, h=.034, guard=True):
    """立缝金属屋面：一条条底板各有一点色差和锈，板边立着折缝；檐口一排挡雪铁脚。"""
    u, up, o, r = unit(A3(*u)), unit(A3(*up)), A3(*o), a.rng
    n, m = np.cross(u, up), max(1, int(round(W / pitch)))
    w = W / m
    for i in range(m):
        q, k = np.linspace(0, S_, 5), r.normal(1, .05)
        V = np.concatenate([[o + (i + e) * w * u + t * up + r.normal(0, .003) * n for t in q] for e in (0, 1)])
        old = r.random() < .30
        a.put(K.Piece(V, [(5 + j, 6 + j, 1 + j, j) for j in range(4)], None, np.array([(q[g % 5], (g // 5) * w) if not old else ((g // 5) * w, q[g % 5]) for j in range(4) for g in (5 + j, 6 + j, 1 + j, j)]) + r.uniform(0, 3, 2)), "sheet" if old else "paint", mixc(col, k * (1 + r.normal(0, .012, 3))), 0, k=np.tile([.90, .98, 1.02, 1.03, 1.0], 2), occ=.35)
        p = [o + i * w * u + e * .011 * u for e in (-1, 1)]
        V = [p[0], p[1], p[1] + h * n, p[0] + h * n]
        V = V + [v + S_ * up for v in V]
        a.put(K.Piece(V, [(0, 4, 7, 3), (3, 7, 6, 2), (2, 6, 5, 1), (0, 3, 2, 1)], [.1, .8, .1, .5]).box_uv(r), "sheet", mixc(col, (.94, .94, .95)), .02, occ=.4)
        if guard:
            g = o + (i + .5) * w * u + (.55 + .35 * (i % 2)) * up
            a.put(K.Piece([g - .05 * u, g + .05 * u, g + .05 * u + .07 * n, g - .05 * u + .07 * n, g + .09 * up - .05 * u, g + .09 * up + .05 * u], [(0, 1, 2, 3), (3, 2, 5, 4)], [.5, .3]).box_uv(r), "sheet", mixc(col, (.8, .8, .82)), .03)


def solar(a, o, u, up, nx=3, ny=2, w=1.0, h=.62):
    """光伏板：深蓝的格子，银框，架在瓦上。"""
    u, up, o = unit(A3(*u)), unit(A3(*up)), A3(*o)
    n = np.cross(u, up)
    R_ = np.stack([u, up, n], 1)
    with a.at(o, R=R_):
        for i in range(nx):
            for j in range(ny):
                x, y = i * (w + .02), j * (h + .02)
                a.b(x, x + w, y, y + h, .05, .085, "#C9CDCB", "paint", "b", j=.01, wear=.4)
                a.b(x + .025, x + w - .025, y + .025, y + h - .025, .0851, .0855, ("#31506E", "#2C4863", "#365877")[(i + j) % 3], "paint", "bfklr", j=.03)
                for q in range(1, 6):
                    a.b(x + w * q / 6 - .003, x + w * q / 6 + .003, y + .03, y + h - .03, .0856, .0862, "#8FA9BC", "paint", "bfklr", j=0)
                for q in range(1, 4):
                    a.b(x + .03, x + w - .03, y + h * q / 4 - .003, y + h * q / 4 + .003, .0856, .0863, "#8FA9BC", "paint", "bfklr", j=0)


def grooves(a, L, z0, z1, holes, step=.455, col="#A9A598"):
    """外墙挂板的横缝和竖缝。"""
    n = int((z1 - z0) / step)
    for i in range(1, n + 1):
        z = z0 + i * step
        if z < z1 - .05:
            for u, v in cutrow([(0, L)], holes, z - .005, z + .005):
                a.b(u, v, -.0035, 0, z - .005, z + .005, col, "plaster", "kblr", j=0, occ=.3)
    for x in np.arange(1.82, L - .4, 1.82):
        for p, q in vcut(x, z0, z1, holes, .05):
            a.b(x - .005, x + .005, -.0035, 0, p, q, col, "plaster", "ktb", j=0, occ=.3)


def HouseD(a, d, c):
    """现代二层小楼：浅色挂板墙，主体单坡立缝金属顶带光伏板，旁边木板包的小体块，铁栏杆阳台晾衣，门口有儿童车和信报箱。"""
    x0, xm, x1, y0, ym, y1, z, zb, z2 = (d[k] for k in ("x0", "xm", "x1", "y0", "ym", "y1", "z", "zb", "z2"))
    A, B_, WL, GR = T.sides(x0, xm, y0, y1), T.sides(xm, x1, ym, y1), "#55595B", "#6E7476"
    footing(a, x0, xm, y0, y1, .30, skip="R")
    footing(a, xm + .05, x1, ym, y1, .30, skip="L")
    old = (3, 1, 0, 0, 0)

    def panel(side, z0, z1, items, **kw):
        L_ = side[2]
        face(a, side, z0, z1, c["wall"], items, "plaster", old, damp=kw.pop("damp", .6), **kw)
        with a.at(*side[:2]):
            grooves(a, L_, .30, z1, [(i["x"] - .06, i["z"] - .06, i["w"] + .12, i["h"] + .12) for i in items])
    panel(A["F"], .24, z - .05, [dict(x=.8, z=.45, w=2.9, h=2.05, cell="drape", frame=WL, sill=False, screen=1), dict(x=.9, z=3.18, w=2.5, h=2.0, frame=WL, sill=False), dict(x=4.15, z=3.55, w=.38, h=1.5, frame=WL, panes=1, cell="lace")])
    H_ = [(1.2, 1.2, 1.6, 1.0), (4.6, .9, .5, 1.6), (1.1, 3.6, 1.6, 1.0), (4.4, 3.6, 1.4, 1.0)]
    L_ = y1 - y0
    panel(A["L"], .24, zb - .02, [dict(x=h[0], z=h[1], w=h[2], h=h[3], frame=WL, panes=1 if h[2] < .6 else 2, item=(None, None, ("bear", .7), ("cactus", .3))[i], hood=(None, None, "#6E7476", None)[i]) for i, h in enumerate(H_)])
    panel(A["B"], .24, zb - .02, [dict(x=.8, z=1.3, w=1.5, h=.9, frame=WL, cell="frost", grille=1), dict(x=3.0, z=3.6, w=1.4, h=1.0, frame=WL, item=("books", .3))])
    with a.at(*A["R"][:2]):
        wall(a, L_, z2 - .35, zb + .01, c["wall"], damp=0, eave=False)
        wall(a, ym - y0, .24, z2 - .1, c["wall"], [(.45, 3.6, .6, 1.3)], damp=.6)
        win(a, .45, 3.6, .6, 1.3, frame=WL, panes=1)
        grooves(a, ym - y0, .30, z2 - .1, [(.39, 3.54, .72, 1.42)])
        a.put(T.poly([(0, 0, zb), (L_, 0, zb), (0, 0, z - .05)]), "plaster", c["wall"], 0, occ=.5)
    with a.at(*A["L"][:2]):
        a.put(T.poly([(0, 0, zb - .02), (L_, 0, zb - .02), (L_, 0, z - .05)]), "plaster", c["wall"], 0, occ=.5)
    # 木板包的小体块
    F2 = [dict(kind="door", x=.65, z=.34, w=1.0, h=2.15, col="#5E6E6C", glass="frost", frame=WL, mat="paint"), dict(x=.7, z=3.5, w=.9, h=1.1, frame=WL, panes=1, item=("vase", .5))]
    R2 = [dict(x=1.4, z=1.3, w=1.3, h=.9, frame=WL, item=("bottles", .3)), dict(x=3.2, z=3.5, w=1.4, h=1.0, frame=WL, item=("teru", .4))]
    B2 = [dict(x=.6, z=3.5, w=1.1, h=.9, frame=WL)]
    for k, it, L2 in (("F", F2, x1 - xm), ("R", R2, y1 - ym), ("B", B2, x1 - xm)):
        if k == "B":
            panel(B_[k], .24, z2, it)
            continue
        face(a, B_[k], .24, z2, mixc(c["low"], (.6, .58, .55)), it, "plaster", (0, 0, 0, 0, 0), damp=0, eave=False)
        with a.at(*B_[k][:2]):
            clap(a, L2, .30, z2 - .02, c["low"], [(i["x"] - .075, i["z"] - .06, i.get("w", .95) + .15, i["h"] + .14) for i in it], .18, piece=2.4, vary=.075, th=.026, old=.12)
    a.B(x1 - .06, x1 + .035, ym - .035, ym + .06, .28, z2, "#8E7256", "wood", .010)
    a.B(x1 - .06, x1 + .035, y1 - .06, y1 + .02, .28, z2, "#8E7256", "wood", .010)
    # 屋面
    tan, ov = (z - zb) / (y1 - y0), .42
    up = unit(A3(0, -1, tan))
    o = A3(xm + .30, y1 + ov, zb - ov * tan)
    Wd, Sl = xm - x0 + .60, (y1 - y0 + 2 * ov) * math.hypot(1, tan)
    seams(a, o + [0, 0, .095], (-1, 0, 0), up, Wd, Sl, c["roof"])
    solar(a, o + up * 2.6 + A3(-1.0, 0, .10), (-1, 0, 0), up, 3, 3)
    e = o + up * Sl
    a.put(T.poly([e - [0, 0, .06], e + [-Wd, 0, -.06], o + [-Wd, 0, -.06], o - [0, 0, .06]]), "board", "#B79A78", 0, occ=.7)
    for p, q in ((o, o + [-Wd, 0, 0]), (e, e + [-Wd, 0, 0]), (o, e), (o + [-Wd, 0, 0], e + [-Wd, 0, 0])):
        a.beam(p + [0, 0, .01], q + [0, 0, .01], .055, .19, GR, "sheet", segs=2, occ=.4)
    gutter(a, o + [.02, .085, -.03], o + [-Wd - .02, .085, -.03], GR)
    a.sn.lump(lambda x, y: zb - ov * tan + .10 + (y1 + ov - y) * tan, x0 - .30, xm + .30, y0 - ov, y1 + ov, 6, 9, .13, base=.035, r=.24, over=.08)
    a.sn.ice(o + [0, .08, -.05], o + [-Wd, .08, -.05], 14, .3)
    a.put(T.poly([(xm, ym, z2 - .12), (x1, ym, z2 - .12), (x1, y1, z2 - .12), (xm, y1, z2 - .12)]), "stone", c["roof"], 0, occ=.3)
    T.inner(a, xm, x1, ym, y1, z2 - .16, z2 + .06, "#8E7256", "frk", mat="board")
    for p, q in (((xm, ym), (x1, ym)), ((x1, ym), (x1, y1)), ((x1, y1), (xm, y1))):
        a.beam((*p, z2 + .04), (*q, z2 + .04), .17, .12, GR, "sheet", segs=2)
    a.sn.lump(lambda x, y: z2 + .02, xm, x1, ym, y1, 3, 5, .13, base=.08, r=.24, over=.05)
    # 阳台：铁栏杆、晾竿、被子、花
    with a.at((x0, y0, 0)):
        X, w, zf, dp, h = .45, 3.55, 3.05, 1.25, 1.0
        a.B(X, X + w, -dp, 0, zf - .14, zf, "#BDB8AC", "stone", .02)
        for u in np.linspace(X + .1, X + w - .1, 9)[:-1]:
            a.b(u, u + .30, -dp + .12, -.05, zf, zf + .014, "#A9855E", "wood", "b", j=.06)
        a.wm, a.cur, rl = ("stone", "#BDB8AC"), None, "#7C8284"
        with a.at((X, -dp, 0)):
            for u in (.4, 1.7, 3.0):
                streak(a, u, zf - .01, .12, .12, (.66, .56, .46))
        for u in np.arange(X + .03, X + w, .118):
            a.bar((u, -dp + .04, zf + .06), (u, -dp + .04, zf + h), .016, .030, rl, "paint", up=(1, 0, 0), caps=False)
        for u in (X + .03, X + w - .03):
            for v in np.arange(.15, dp, .118):
                a.bar((u, -v, zf + .06), (u, -v, zf + h), .016, .030, rl, "paint", up=(0, 1, 0), caps=False)
            a.beam((u, -dp, zf + h + .03), (u, 0, zf + h + .03), .075, .045, rl, "paint", b=.008)
            a.bar((u, -dp, zf + .06), (u, 0, zf + .06), .035, None, rl, "paint")
            a.sn.bar((u, -dp + .05, zf + h + .045), (u, -.02, zf + h + .045), .13, .09)
        a.beam((X - .02, -dp + .04, zf + h + .03), (X + w + .02, -dp + .04, zf + h + .03), .085, .045, rl, "paint", b=.008, segs=2)
        a.bar((X, -dp + .04, zf + .06), (X + w, -dp + .04, zf + .06), .035, None, rl, "paint")
        a.sn.bar((X, -dp + .04, zf + h + .045), (X + w, -dp + .04, zf + h + .045), .14, .11)
        for u in (.72, 3.76):
            dryer(a, u, 4.86, -.62)
        line(a, .6, 3.92, -.62, 4.90, kinds=["s", "s", "t", "k", "s", "f"])
        futon(a, 2.55, -dp + .04, zf + h + .05, 1.0, .62, "c_navy", .46)
        ac(a, 3.45, -.27, zf, 0, True, 1.3, 1)
        for i, u in enumerate((.70, .98, 1.24)):
            pot(a, u, -1.02, zf + .014, .085, .13, ("#E3DFD3", "#C77B55", "#7F97A0")[i], .24, ("mum", "blade", "bush")[i], ("#F3C95E", None, "#FFFFFF")[i], 12)
        # 木平台、折叠椅、小桌
        for i in range(6):
            a.B(.6, 3.9, -.755 + i * .126, -.64 + i * .126, .255, .30, "#B08E68", "wood", .008, j=.07)
        for u in (.62, 2.25, 3.86):
            a.b(u - .03, u + .03, -.74, -.02, 0, .255, "#8A6C50", "wood", "tb")
        a.put(T.slab([(1.0, -.62, .74), (1.42, -.62, .74), (1.42, -.24, .74), (1.0, -.24, .74)], .022), "wood", "#C9A272", 0)
        for u, v in ((1.03, -.59), (1.39, -.59), (1.39, -.27), (1.03, -.27)):
            a.bar((u, v, .30), (u, v, .72), .024, None, WL, "paint", up=(0, 1, 0))
        R.cup(a, 1.12, -.50, .74)
        pot(a, 1.30, -.36, .74, .045, .07, "#E3DFD3", .14, "mum", "#E9828F", 8)
        for e in SIDES:                                                                                                                      # 折叠椅
            a.bar((1.72 + e * .20, -.62, .30), (1.72 + e * .20, -.20, .98), .020, None, WL, "paint")
            a.bar((1.72 + e * .20, -.22, .30), (1.72 + e * .20, -.60, .72), .020, None, WL, "paint")
        a.put(K.Piece([(1.53, -.58, .70), (1.91, -.58, .70), (1.91, -.30, .66), (1.53, -.30, .66), (1.53, -.22, .96), (1.91, -.22, .96)], [(0, 1, 2, 3), (3, 2, 5, 4)]).box_uv(), "cloth", "#6E9AA8", 0)
        emeter(a, 4.22, 1.40, None)
        weeds(a, .0, 4.8, -.06, 9, .14)
    # 门口：雨棚、台阶、门灯、信报箱、三轮车
    with a.at((xm, ym, 0)):
        a.B(.2, 2.15, -1.15, 0, 2.72, 2.84, GR, "sheet", .02)
        a.b(.24, 2.11, -1.11, -.02, 2.714, 2.72, "#C9A67E", "board", "t")
        a.sn.lump(lambda x, y: 2.84, .2, 2.15, -1.15, 0, 3, 1, .11, base=.01, r=.17)
        a.sn.ice((.2, -1.15, 2.74), (2.15, -1.15, 2.74), 7, .22)
        a.B(.25, 2.1, -1.3, 0, -.2, .25, "#BDB9AE", "stone", .02)
        paving(a, .25, 2.1, -1.3, -.02, .28, 4, 3, "#C4C0B4")
        a.B(.40, 1.95, -1.7, -1.3, -.2, .14, "#C5C1B6", "stone", .02)
        lamp(a, 1.88, 2.0, style="tube")
        intercom(a, 1.88, 1.30)
        plate_(a, 1.88, 1.52, "n_nakagawa", .12, .22)
        mailbox(a, .33, 1.08, "#C9604A", .28, .28)
        a.b(.80, 1.52, -.75, -.30, .28, .294, "#7F8E6A", "cloth", "b")
        pot(a, 1.90, -.95, .28, .16, .34, "#E3DFD3", .62, "bush", "#F3EFE4", 26)
        shoes(a, 1.10, -.95, .28, .2, "#E3B24C", "boot")
        umbrellas(a, 1.86, -.32, .28)
        for i in range(3):
            pot(a, 2.32 + .02 * i, -.30 - i * .30, 0, .10, .16, ("#B96F4E", "#8E9A94", "#C98F62")[i], .26, ("mum", "blade", "mum")[i], ("#E9828F", None, ("#F3C95E",))[i], 14)
    with a.at((xm + .2, ym - 2.05, 0), .5):                                                                                                 # 小孩的三轮车
        for q in ((-.26, .15), (-.26, -.15)):
            a.turn([(.001, -.014), (.085, -.014), (.090, 0), (.085, .014), (.001, .014)], q[0], q[1], .09, "#3F4042", "paint", 10, rot=(pi / 2, 0, 0))
            a.turn([(.001, -.019), (.055, -.018), (.055, .018), (.001, .019)], q[0], q[1], .09, "#E3B24C", "paint", 9, rot=(pi / 2, 0, 0))
        a.turn([(.001, -.016), (.115, -.016), (.122, 0), (.115, .016), (.001, .016)], .22, 0, .12, "#3F4042", "paint", 12, rot=(pi / 2, 0, 0))
        a.turn([(.001, -.021), (.080, -.020), (.080, .020), (.001, .021)], .22, 0, .12, "#E3B24C", "paint", 10, rot=(pi / 2, 0, 0))
        a.tube([(-.26, 0, .14), (.0, 0, .17), (.16, 0, .34)], .018, "#C9583F", "paint", 6)
        a.tube([(-.26, -.15, .09), (-.26, .15, .09)], .012, "#C9583F", "paint", 5)
        a.tube([(.22, 0, .13), (.15, 0, .42)], .016, "#C9583F", "paint", 6)
        a.tube([(.12, -.15, .44), (.15, 0, .42), (.12, .15, .44)], .012, "#C9CDCB", "paint", 5)
        a.orb(-.10, 0, .235, .095, .080, .028, "#3E6E8E", "paint", 8, 5)
    ac(a, x0 - .28, .4, 0, -pi / 2, pipe_=2.4)
    with a.at(*A["L"][:2]):
        hood(a, 5.6, 2.1, .85)
        bike(a, 5.15, -.44, 0, 0, "#C9604A", -.10)
        vent(a, 3.6, 3.0)
        weeds(a, .2, 6.6, -.08, 12)
    with a.at(*B_["R"][:2]):                                                                                                                # 热水器水箱
        a.rbox(2.90, 3.55, -.55, -.02, .06, 1.55, .03, "#CFCCC2", "paint", 2, .012)
        a.B(2.85, 3.60, -.58, 0, -.1, .06, CONC, "stone", .02)
        a.b(3.0, 3.45, -.556, -.548, 1.20, 1.38, "#B9B7AC", "paint", "k", j=0)
        for i in range(3):
            a.tube([(2.70 + i * .06, -.06, .08), (2.70 + i * .06, -.06, .30 + i * .1), (2.90, -.12, .34 + i * .1)], .016, ("#D9CDB2", "#CFC6B4", "#C9B98A")[i], "cloth", 5)
        a.sn.flat(2.90, 3.55, -.55, -.02, 1.55, .12)
        gasmeter(a, .6, .55)
        vent(a, 2.95, 2.75)
        weeds(a, .2, 5.0, -.08, 8)
        drain(a, .2, 2.6)
    with a.at(*A["B"][:2]):
        hood(a, 2.75, 2.25, .85)
        a.turn([(.17, 0), (.20, .02), (.225, .42), (.235, .43), (.235, .46), (.12, .52), (.001, .53)], .55, -.32, 0, "#7E9AA6", "paint", 12)
        weeds(a, .9, 4.8, -.08, 8)
    spout(a, (x0 - .05, y1 + ov + .085, zb - ov * tan - .06), (x0 - .05, y1 - .16), .06, "#9A9D9B", out=(-1, 0))


# ---------------------------------------------------------------------------- 楼房
def shirt2(a, x, y, z, w=.44, h=.55, col="#F1EDE2", sway=.04):
    """楼上晾的衣服：一层布，三折，短袖。"""
    f = a.rng.uniform(0, 6)
    X_ = (-1, -.33, .33, 1)
    rows = ((0, .20), (.10, .44), (.45, .42), (1, .46))
    V = [(x + u * hw * w, y + .022 * sin(u * 2 + f + t * 3) * t, z - .03 - t * h) for t, hw in rows for u in X_]
    F = [(j * 4 + i, (j + 1) * 4 + i, (j + 1) * 4 + i + 1, j * 4 + i + 1) for j in range(3) for i in range(3)]
    V += [(x + e * q[0] * w, y, z - .03 - q[1] * h) for e in SIDES for q in ((.40, .07), (.74, .30), (.60, .42), (.43, .26))]
    F += [(16, 17, 18, 19), (20, 21, 22, 23)[::-1]]
    a.put(K.Piece(V, F).box_uv(a.rng), "cloth", col, .03, k=np.r_[np.tile([1.04, .93, 1.04, .95], 4), np.full(8, .94)], sway=np.r_[np.repeat([0, .1, .5, 1], 4), np.full(8, .3)] * sway)
    a.bar((x - .19 * w, y, z - .04), (x + .19 * w, y, z - .04), .010, None, "#6F9FB0", "paint", caps=False)


def towel2(a, x, y, z, w, h, col="#F1EDE2", fab=None, sway=.04):
    """一层的毛巾、床单。"""
    f, n = a.rng.uniform(0, 6), 3
    fab, dye = fab if isinstance(fab, tuple) else (fab, "#FFFFFF")
    V = [(x + i / n * w, y - .012 + .020 * sin(i * 2.1 + f) * t, z - t * h) for t in (0, .5, 1) for i in range(n + 1)]
    F = [((j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1, j * (n + 1) + i) for j in range(2) for i in range(n)]
    sw, k = np.repeat([0, .4, 1], n + 1) * sway, np.tile([1.04, .94, 1.02, .95], 3)
    if fab:
        st = np.array([[i / n * min(1, w / .6), 1 - t * min(1, h / .6)] for t in (0, .5, 1) for i in range(n + 1)])
        a.put(K.Piece(V, F, None, cuv(fab, np.array([st[i] for g in F for i in g]))), "pane", dye, 0, k=k, sway=sw)
        a.put(K.Piece(np.array(V) + [0, .006, 0], [g[::-1] for g in F]).box_uv(a.rng), "cloth", "#E9E4D8", 0, sway=sw)
    else:
        a.put(K.Piece(V, F).box_uv(a.rng), "cloth", col, .03, k=k, sway=sw)
    a.b(x + .02, x + .035, y - .022, y + .015, z - .04, z + .025, "#E58A5A", "paint", "k", j=0)
    a.b(x + w - .035, x + w - .02, y - .022, y + .015, z - .04, z + .025, "#6FA3C0", "paint", "k", j=0)


def line2(a, x0, x1, y, z, n=4):
    r = a.rng
    a.tube([(x0, y, z), (x1, y, z)], .014, "#C9CDCB", "paint", 4, caps=False)
    x = x0 + r.uniform(.1, .3)
    for _ in range(n):
        c, t = CLOTHES[int(r.integers(len(CLOTHES)))], r.random()
        w = .50 if t < .45 else r.uniform(.32, .46) if t < .8 else r.uniform(.6, .95)
        if x + w > x1 - .05:
            break
        if t < .45:
            shirt2(a, x + w / 2, y, z, .44, r.uniform(.46, .60), c)
        elif t < .8:
            towel2(a, x, y, z, w, r.uniform(.40, .72), c)
        else:
            towel2(a, x, y, z, w, r.uniform(.62, .90), "#FFFFFF", QUILTS[int(r.integers(len(QUILTS)))])
        x += w + r.uniform(.05, .14)


def futon2(a, x, y, z, w=.95, h=.55, fab="c_rose"):
    """楼上晒的被子：厚厚一道拱过栏板，前面垂下，两只夹子。"""
    r, n, t, f = a.rng, 4, .07, a.rng.uniform(0, 6)
    fab, dye = fab if isinstance(fab, tuple) else (fab, "#FFFFFF")
    path = [(-.115, -h), (-.120, -h * .5), (-.105, .02), (-.02, .075), (.07, .02), (.075, -.22)]
    V = [(x + i / n * w, y + p_[0] - .022 * (i % 2) * (j < 3), z + p_[1] + .012 * sin(i * 2 + f) * (j == 0)) for j, p_ in enumerate(path) for i in range(n + 1)]
    q = n + 1
    F = [(j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i) for j in range(len(path) - 1) for i in range(n)]
    arc = np.r_[0, np.cumsum([math.hypot(b[0] - c[0], b[1] - c[1]) for b, c in zip(path, path[1:])])]
    st = np.array([[i / n * w / .7, arc[j] / .7] for j in range(len(path)) for i in range(q)])
    Q = np.array([st[list(g)] for g in F])
    Q = Q - np.floor(Q.mean(1, keepdims=True))
    a.put(K.Piece(V, F, None, cuv(fab, Q.reshape(-1, 2))), "pane", dye, 0, k=np.tile([.92, 1.05, .95, 1.05, .92], len(path)), smooth=True)
    V, m = np.array(V), len(path)
    B_ = np.concatenate([V[[j * q for j in range(3)]], V[[j * q for j in range(3)]] + [0, t, 0], V[[j * q + n for j in range(3)]], V[[j * q + n for j in range(3)]] + [0, t, 0], V[:q], V[:q] + [0, t, 0]])
    G = [(0, 1, 4, 3), (1, 2, 5, 4), (6, 9, 10, 7), (7, 10, 11, 8)] + [(12 + i, 12 + q + i, 13 + q + i, 13 + i) for i in range(n)]
    a.put(K.Piece(B_, G).box_uv(r), "cloth", "#EFE9DC", 0)
    for u in (.2, .8):
        a.b(x + u * w - .02, x + u * w + .02, y - .16, y + .09, z + .0, z + .10, ("#E58A5A", "#6FA3C0")[u > .5], "paint", "b", j=0)


def ac2(a, x, y, z, yaw=0.0, pipe_=1.4, snow=False):
    """楼上的空调外机，简一些：机壳、风扇、垫脚、一根包好的管。"""
    with a.at((x, y, z), yaw):
        a.rbox(-.38, .38, -.145, .145, .07, .62, .03, "#D8D6CB", "paint", 1, .014)
        a.pic("fan", [(-.33, -.1465, .11), (.12, -.1465, .11), (.12, -.1465, .56), (-.33, -.1465, .56)])
        for i in range(3):
            a.b(.18, .34, -.151, -.145, .32 + i * .07, .345 + i * .07, "#A9A79C", "paint", "kb", j=0)
        for q in (-.26, .26):
            a.b(q - .05, q + .05, -.17, .17, 0, .07, "#A5A196", "stone", "tb", j=0)
        a.tube([(.38, .05, .22), (.46, .12, .30), (.46, .20, .50), (.46, .20, pipe_), (.46, .28, pipe_ + .06)], .032, "#E2DCC8", "cloth", 5, caps=False)
        if snow:
            a.sn.flat(-.38, .38, -.145, .145, .62, .10)


def dish2(a, x, y, z, yaw=0.0, s=.20):
    with a.at((x, y, z), yaw):
        a.turn([(.02, .0), (s, .075), (s * .97, .082), (.001, .012)], 0, -.02, .12, "#D9DAD2", "paint", 9, rot=(pi / 2 - .5, 0, 0))
        a.bar((0, .02, 0), (0, .02, .12), .025, None, IRON, "paint", up=(0, 1, 0), caps=False)
        a.bar((0, -.03, .02), (0, -.21, .16), .012, None, IRON, "paint")


def vines(a, x0, x1, y, z0, z1, n=40, flowers=None):
    """苦瓜、牵牛爬成的绿帘：几根竖绳，叶子一层层叠着，零星开花。"""
    r = a.rng
    for u in np.linspace(x0, x1, max(2, int((x1 - x0) / .28) + 1)):
        a.bar((u, y, z0), (u + r.normal(0, .02), y, z1), .008, None, "#8E9A5E", "cloth", caps=False)
    for i in range(n):
        q = r.random() ** .8
        c, L = A3(r.uniform(x0, x1), y - r.uniform(.0, .06), z0 + q * (z1 - z0)), r.uniform(.07, .12)
        t = r.uniform(-.8, .8)
        d, e = A3(sin(t), 0, -cos(t)), A3(cos(t), 0, sin(t))
        fl = flowers is not None and i % 6 == 0
        V = [c, c + L * (.45 * d - .55 * e) + [0, -.02, 0], c + L * 1.15 * d + [0, -.035, 0], c + L * (.45 * d + .55 * e) + [0, -.02, 0]]
        a.put(K.Piece(V, [(0, 1, 2, 3)]), "plant", flowers if fl else LEAF[int(r.integers(4))], .07, sway=[.004, .014, .02, .014], k=[.8, 1, 1.05, 1], nrm=np.tile(unit(A3(.1 * sin(t), -.7, .75)), (4, 1)))


def rail_panel(a, x, L, y, z, h, col, joints=1, drip=True, mat="plaster", t=.09):
    """楼房阳台的实板栏杆：外面有压线、渗水痕，里外两面和顶。"""
    with a.at((x, y, 0)):
        wall(a, L, z, z + h, col, (), mat, 1.4, damp=.35, eave=False)
        a.wm = (mat, col)
        for q in (.16, h - .12):
            a.b(.05, L - .05, -.006, 0, z + q, z + q + .018, mixc(col, (.80, .79, .77)), mat, "kblr", j=0, occ=.3)
        if drip:
            for _ in range(1 if joints else 2):
                streak(a, a.rng.uniform(.15, L - .15), z + h - .005, a.rng.uniform(.10, .22), a.rng.uniform(.35, h - .1), (.80, .78, .73), rows=2)
            if a.rng.random() < .5:
                streak(a, a.rng.uniform(.3, L - .3), z + .16, .10, .15, (.62, .52, .42), rows=1)
        a.put(T.poly([(L, t, z), (0, t, z), (0, t, z + h), (L, t, z + h)]), mat, col, 0, occ=.8)


def flat_unit(a, u0, w, zb, y, seed, hb=1.08, dp=1.30, ground=False):
    """一户的阳台：每户自己一套东西。u0 起点，w 宽，y 栏板外皮，墙在 y=0。"""
    r = np.random.default_rng(seed)
    keep_, a.rng = a.rng, r
    q0, q1, yr = u0 + .10, u0 + w - .10, y + .045
    if r.random() < .72:
        ac2(a, q1 - .48, -.30, zb, 0, r.uniform(1.0, 2.1))
    if r.random() < .62:
        line2(a, q0 + .25, q1 - .25, -.78, zb + 1.95, int(r.integers(2, 6)))
        for u in (q0 + .3, q1 - .3):
            a.bar((u, -.78, zb + 1.95), (u, -.78, zb + 2.50), .016, None, "#B9BCB8", "paint", up=(0, 1, 0), caps=False)
    if r.random() < .30:
        futon2(a, u0 + r.uniform(.3, w - 1.5), yr, zb + hb + .06, r.uniform(.85, 1.05), r.uniform(.45, .62), QUILTS[int(r.integers(len(QUILTS)))])
    t = r.random()
    if t < .22:                                                                                           # 一排盆花
        for i in range(int(r.integers(2, 4))):
            pot(a, u0 + .35 + i * .34, y + .24, zb, .085, .15, ("#B96F4E", "#8E9A94", "#C98F62", "#7F97A0")[int(r.integers(4))], r.uniform(.9, 1.1), "bush" if i % 2 else "rose", ("#E9828F", "#F3EFE4", "#F3C95E", "#B9A4DA")[int(r.integers(4))], 12)
    elif t < .36:
        vines(a, u0 + .25, u0 + .25 + r.uniform(1.0, 1.5), y + .16, zb + .1, zb + 2.35, 46, ("#7F8FD6", "#F3D25E", None)[int(r.integers(3))])
    elif t < .54:                                                                                         # 栏板外挂的花箱
        x = u0 + r.uniform(.4, w - 1.4)
        a.b(x, x + .85, y - .20, y - .02, zb + hb - .26, zb + hb - .08, "#8A6242", "wood", "", j=.05)
        T.bush(a, (x + .42, y - .11, zb + hb - .02), (.42, .09, .10), 20, LEAF, .10, .012, ("#E9828F", "#F3C95E", "#D9583F")[int(r.integers(3))])
    elif t < .70:                                                                                         # 垂下来的竹帘
        x, ww = u0 + r.uniform(.2, .6), r.uniform(1.2, 1.9)
        z0 = zb + r.uniform(1.15, 1.5)
        for e in SIDES:
            P = [(x, y + .10, z0), (x + ww, y + .10, z0), (x + ww, y + .10, zb + 2.62), (x, y + .10, zb + 2.62)]
            a.put(T.quad(*(P if e < 0 else [(v[0], v[1] + .01, v[2]) for v in (P[1], P[0], P[3], P[2])]), cuv("slats", [(0, 0), (1, 0), (1, 1), (0, 1)])), "pane", "#DDC389", 0, occ=.4)
        for zz in np.arange(z0, zb + 2.6, .085):
            a.b(x, x + ww, y + .090, y + .099, zz, zz + .020, "#B0935C", "cloth", "kblr", j=.09)
        a.tube([(x, y + .10, z0 - .02), (x + ww, y + .10, z0 - .02)], .035, "#C9AE72", "cloth", 6)
    if r.random() < .22:
        dish2(a, u0 + r.uniform(.3, w - .3), y - .03, zb + hb - .05, r.uniform(-.2, .8))
    t = r.random()
    if t < .25:                                                                                           # 收纳箱、纸箱、扫帚、塑料凳
        a.b(q0 + .05, q0 + .70, -.42, -.05, zb, zb + .48, ("#7F9AA6", "#B08E64", "#C9C3B0")[int(r.integers(3))], "paint", "bk", j=.04, wear=.4)
        a.b(q0 + .10, q0 + .55, -.36, -.08, zb + .48, zb + .74, "#B99A6C", "cloth", "bk", j=.04)
    elif t < .40:
        broom(a, q0 + .15, -.30, zb, (.02, .22), 1.2)
        bucket(a, q0 + .45, -.35, zb, "#6FA0B4", .12, .22)
    elif t < .55:
        for e in (0, .55):                                                                                # 晾伞
            pass
        a.turn([(.42, .0), (.24, .13), (.02, .19), (.001, .20)], u0 + w * .45, -.55, zb + .55, ("#C0533A", "#3F5A78", "#E3B24C", "#7FA08A")[int(r.integers(4))], "cloth", 8, k=np.repeat([1, 1.04, .95, .9], 8))
        a.bar((u0 + w * .45, -.55, zb), (u0 + w * .45, -.55, zb + .73), .018, None, "#7E5636", "wood", up=(0, 1, 0))
    a.rng = keep_


def flat_door(a, x, z, w=.85, h=2.0, col="#7F938F", num="101", lamp_=True):
    """楼道里的铁门：门套、压型门板、猫眼、门把、投信口、门号、门头灯；门边一只表箱。"""
    r = a.rng
    a.put(T.quad((x, .05, z), (x + w, .05, z), (x + w, .05, z + h), (x, .05, z + h), [(0, 0), (w, 0), (w, h), (0, h)]), "sheet" if r.random() < .5 else "paint", col, .04, k=[.82, .82, 1, 1], occ=.35)
    ring(a, x, z, w, h, [(.055, 0), (.055, -.035), (0, -.035), (0, .05)], "#B9B5AA", "paint", [.2, .6, .1])
    ring(a, x + .11, z + .95, w - .22, h - 1.12, [(0, .046), (-.022, .046)], mixc(col, (.82, .82, .82)), "paint", [.3])
    a.b(x + w - .15, x + w - .09, .012, .05, z + .90, z + 1.12, "#C9C4B4", "paint", "k", j=0, wear=.5)
    a.b(x + w - .26, x + w - .09, -.012, .012, z + 1.00, z + 1.03, "#C9C4B4", "paint", "", j=0)
    a.b(x + .20, x + w - .28, .040, .05, z + .62, z + .70, "#5A5F60", "paint", "k", j=0)
    a.b(x + w / 2 - .11, x + w / 2 + .11, .042, .05, z + 1.66, z + 1.76, "#E9E6DC", "paint", "k", j=0)
    for i, ch in enumerate(num):
        digit(a, ch, x + w / 2 + (i - len(num) / 2) * .060, z + 1.668, .060, .084, .0405)
    if lamp_:
        a.b(x + w / 2 - .09, x + w / 2 + .09, -.075, .0, z + h + .13, z + h + .21, "#FFFFFF", "lamp", "k", j=0)
    a.b(x - .42, x - .09, -.012, 0, z + .10, z + 1.70, mixc(col, (.95, .95, .93)), "paint", "k", j=.02, wear=.4)                    # 表箱门
    a.pic("lcd", [(x - .32, -.0135, z + 1.20), (x - .19, -.0135, z + 1.20), (x - .19, -.0135, z + 1.33), (x - .32, -.0135, z + 1.33)])
    for i in range(3):
        a.b(x - .37, x - .14, -.018, -.012, z + .22 + i * .06, z + .25 + i * .06, "#8E8B80", "paint", "k", j=0)


def flat_porch(a, x, z, seed, depth=1.3):
    """每户门口的东西：伞、花、纸箱、小车、鞋、扫帚。x 是门的左边。"""
    r = np.random.default_rng(seed)
    keep_, a.rng = a.rng, r
    t = r.random()
    if t < .22:
        for i in range(int(r.integers(1, 3))):
            pot(a, x + 1.12 + i * .27, -.22, z, .09, .16, ("#B96F4E", "#8E9A94", "#C9BFA8")[i], .30, ("bush", "blade", "mum")[int(r.integers(3))], ("#E9828F", "#F3C95E", "#F3EFE4")[int(r.integers(3))], 12)
    elif t < .36:
        a.b(x + 1.05, x + 1.50, -.42, -.06, z, z + .34, "#B99A6C", "cloth", "bk", j=.05)
        a.b(x + 1.10, x + 1.42, -.38, -.10, z + .34, z + .56, "#C4A678", "cloth", "bk", j=.05)
        a.b(x + 1.24, x + 1.30, -.422, -.06, z, z + .342, "#D9CDB2", "paint", "bk", j=0)
    elif t < .50:
        for i, c in enumerate(("#C0533A", "#3F5A78")):
            a.tube([(x + 1.02 + i * .10, -.10, z + .06), (x + 1.04 + i * .10, -.06, z + .62), (x + 1.05 + i * .10, -.05, z + .80)], [.026, .020, .008], c, "cloth", 5)
    elif t < .53:
        umbrellas(a, x + 1.16, -.18, z)
    elif t < .70:
        a.turn([(.15, 0), (.17, .02), (.19, .36), (.20, .37), (.20, .40), (.10, .45), (.001, .46)], x + 1.24, -.26, z, "#7E9AA6", "paint", 10)
    elif t < .80:                                                                                         # 滑板车
        a.tube([(x + 1.15, -.16, z + .06), (x + 1.60, -.16, z + .06)], .020, "#C9583F", "paint", 5)
        a.tube([(x + 1.60, -.16, z + .06), (x + 1.52, -.10, z + .72)], .014, "#C9CDCB", "paint", 5)
        a.bar((x + 1.52, -.26, z + .72), (x + 1.52, .02, z + .72), .022, None, "#3F4042", "paint")
        for u in (1.13, 1.62):
            a.turn([(.001, -.012), (.05, -.012), (.05, .012), (.001, .012)], x + u, -.16, z + .05, "#3F4042", "paint", 8, rot=(pi / 2, 0, 0))
    if r.random() < .22:
        shoes(a, x + .30 + r.uniform(0, .3), -.30, z, r.uniform(-.4, .4), ("#7A5236", "#5F7F96", "#C9583F")[int(r.integers(3))], ("shoe", "geta")[int(r.integers(2))])
    if r.random() < .3:
        a.b(x + .08, x + .77, -.42, -.05, z, z + .012, ("#7F8E6A", "#A5886A", "#8A6A5C")[int(r.integers(3))], "cloth", "b", j=.05)
    a.rng = keep_


def tank(a, x, y, z, w=1.6, h=1.40, leg=.90):
    """屋顶水箱：钢架、交叉撑、拼板水箱带凸纹、顶盖、爬梯、进出水管。"""
    s = w / 2
    for dx in SIDES:
        for dy in SIDES:
            a.bar((x + dx * .60, y + dy * .60, z), (x + dx * .60, y + dy * .60, z + leg), .09, None, "#8E958F", "sheet", up=(0, 1, 0), caps=False)
            a.b(x + dx * .60 - .12, x + dx * .60 + .12, y + dy * .60 - .12, y + dy * .60 + .12, z - .02, z + .08, CONC, "stone", "b")
        a.bar((x + dx * .60, y - .60, z + .1), (x + dx * .60, y + .60, z + leg - .1), .035, None, "#8E958F", "sheet", caps=False)
        a.bar((x - .60, y + dx * .60, z + leg - .1), (x + .60, y + dx * .60, z + .1), .035, None, "#8E958F", "sheet", caps=False)
    z1 = z + leg
    a.b(x - s - .04, x + s + .04, y - s - .04, y + s + .04, z1 - .08, z1, "#9AA19B", "sheet", "", wear=.5)
    for (t_, yaw, L) in T.sides(x - s, x + s, y - s, y + s).values():
        with a.at(t_, yaw):
            for i in range(2):
                for j in range(2):
                    u, v = L * i / 2, z1 + h * j / 2
                    P = [(u, 0, v), (u + L / 2, 0, v), (u + L / 2, 0, v + h / 2), (u, 0, v + h / 2)]
                    V = P + [(u + L * .06, -.028, v + h * .06), (u + L * .44, -.028, v + h * .06), (u + L * .44, -.028, v + h * .44), (u + L * .06, -.028, v + h * .44)]
                    a.put(K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [0, .5, .4, .5, .4]).box_uv(a.rng), "sheet", "#D5D2C4", .03)
    a.b(x - s, x + s, y - s, y + s, z1 + h - .01, z1 + h + .02, "#C9C6B8", "paint", "b")
    a.turn([(.30, 0), (.30, .10), (.26, .13), (.001, .15)], x + .1, y, z1 + h + .02, "#AEB0A9", "paint", 10)
    ladder(a, (x + .3, y - s - .06, z + .05), (x + .3, y - s - .06, z1 + h + .25), .34)
    a.tube([(x - .4, y - s + .1, z1 - .05), (x - .4, y - s + .1, z + .12), (x - .4, y - s - .8, z + .12)], .035, "#B9BDBA", "paint", 6)
    a.sn.flat(x - s, x + s, y - s, y + s, z1 + h + .02, .14)


def shrubs(a, x0, x1, y, step=1.0, h=.50, flowers=("#E9828F", "#F3EFE4", "#D9667A")):
    """楼前一溜修圆的杜鹃：里面一团暗芯，外面朝外的叶子，零星开着花。"""
    r = a.rng
    for x in np.arange(x0 + step * .5, x1, step):
        s = r.uniform(.8, 1.15)
        c, rad = (x + r.normal(0, .06), y + r.normal(0, .04), h * .42 * s), (step * .50 * s, .30 * s, h * .52 * s)
        b = R.ball(rad[0] * .66, rad[1] * .66, rad[2] * .74, 9, 4)
        a.put(b.move(*c), "plant", "#5E8448", 0, occ=.35, smooth=True, k=.80 + .45 * np.clip((b.V[:, 2] - c[2]) / rad[2] + .3, 0, 1))
        for q, fl in ((50, None), (10, flowers[int(r.integers(len(flowers)))] if r.random() < .7 else None)):                      # 叶子贴着外沿长，花开在面上
            d = unit(r.normal(0, 1, (q, 3)) * [1, 1.25, .9] + [0, -.25, .35])
            for e in d:
                P, L = A3(*c) + e * rad * r.uniform(.76, .96), (.165 if fl is None else .085) * r.uniform(.8, 1.25)
                t = unit(np.cross(e, r.normal(0, 1, 3)) + e * .35)
                w_ = unit(np.cross(t, e)) * L * (.34 if fl is None else .5)
                V = np.array([P - t * L * .5, P + w_, P + t * L * .6, P - w_])
                a.put(K.Piece(V, [(0, 1, 2, 3)]), "plant", fl or LEAF[int(r.integers(len(LEAF)))], .05, k=np.full(4, .92 + .4 * np.clip(e[2] * .6 + .4, 0, 1) if fl is None else 1.05), sway=np.array([.2, .6, 1, .6]) * .008, nrm=np.tile(unit(e * [1, 1, .6] + [0, 0, .75]), (4, 1)))


def Flat5(a, d, c):
    """五层公寓：南面三十户阳台一户一个样，北面外走廊，一头瓷砖楼梯间、集合信箱和告示板，西山墙大楼号，屋顶水箱。"""
    x0, xs, x1, y0, y1, yb, yc, fh, n, z = (d[k] for k in ("x0", "xs", "x1", "y0", "y1", "yb", "yc", "fh", "n", "z"))
    m, W = 6, xs - x0
    u, r, S_, FR, ED = W / m, a.rng, T.sides(x0, xs, y0, y1), "#C9C7BF", "#C6BFB0"
    footing(a, x0, x1, y0, y1, .20, "#A9A59B", vents=False, skip="FB")
    for f in range(n):
        zb = .15 + f * fh
        H_ = [(i * u + .45, zb + .12, 2.6, 2.0) for i in range(m)]
        with a.at(S_["F"][0], 0.0):
            wall(a, W, zb, zb + fh, c["wall"], H_, "plaster", 3.8, damp=0, eave=False)
            for h in H_:
                win(a, *h, lite=1, sill=False, frame=FR, screen=(-1, 1, None, None)[int(r.integers(4))])
            for i in range(m):
                if r.random() < .5:
                    crack(a, i * u + r.uniform(3.2, 3.6), zb + 2.5, .6, -1.5)
        with a.at((x0, y0, 0)):
            t = .16
            dp = y0 - yb
            a.B(0, W, -dp, 0, zb - (t if f else .35), zb, ED, "stone", .02)
            a.wm, a.cur = ("stone", ED), None
            hb = 1.08
            for i in range(m):
                q0, w = i * u + .03, u - .06
                rail_panel(a, q0, w, -dp, zb + .02, hb - .02, c["low"])
                for e, x in ((-1, q0), (1, q0 + w)):                                                          # 栏板的侧面缝
                    P = [(x, -dp, zb + .02), (x, -dp + .09, zb + .02), (x, -dp + .09, zb + hb), (x, -dp, zb + hb)]
                    a.put(T.poly(P if e > 0 else P[::-1]), "plaster", c["low"], 0, occ=.5)
                if i:                                                                                         # 隔板：薄板、铝框
                    a.b(i * u - .012, i * u + .012, -dp + .10, -.02, zb + .06, zb + 1.90, "#D9D5C8", "paint", "", j=.03)
                    a.b(i * u - .022, i * u + .022, -dp + .10, -.02, zb + 1.88, zb + 1.92, "#B9BCB8", "paint", "")
                    a.b(i * u - .022, i * u + .022, -dp + .10, -dp + .13, zb + .02, zb + 1.9, "#B9BCB8", "paint", "bt")
                flat_unit(a, i * u, u, zb, -dp, 5000 + f * 100 + i * 7)
            with a.at((0, -dp, 0)):                                                                            # 楼板侧面的渗水痕
                a.wm, a.cur = ("stone", ED), None
                for _ in range(5):
                    streak(a, r.uniform(.2, W - .2), zb - .002, r.uniform(.10, .26), .15, (.70, .64, .56), rows=1)
            a.beam((0, -dp + .045, zb + hb + .03), (W, -dp + .045, zb + hb + .03), .13, .06, "#B4B0A5", "paint", segs=6)
            a.sn.bar((.02, -dp + .045, zb + hb + .055), (W - .02, -dp + .045, zb + hb + .055), .15, .10, 2.1)
            if f:
                a.b(.05, W - .05, -dp + .05, -dp + .065, zb - t - .012, zb - t, "#8E8A80", "stone", "t", j=0)
        # 北面外走廊
        HB = [(i * u + 1.95, zb + .95, 1.3, .95) for i in range(m)]
        HD = [(i * u + .5, zb + .02, .85, 2.0) for i in range(m)]
        with a.at(S_["B"][0], pi):
            dp = yc - y1
            wall(a, W, zb, zb + fh, c["wall"], HB + HD, "plaster", 3.8, damp=0, eave=False)
            for i, h in enumerate(HB):
                win(a, *h, cell="frost", lite=1, frame=FR, item=("bottles", .3) if r.random() < .10 else None)
                for v in np.linspace(h[0] - .02, h[0] + h[2] + .02, 6):
                    a.b(v - .008, v + .008, -.10, -.082, h[1] - .06, h[1] + h[3] + .06, FR, "paint", "ktb", j=0)
                for zz in (h[1] + .05, h[1] + h[3] - .05):
                    a.b(h[0] - .05, h[0] + h[2] + .05, -.082, -.066, zz - .014, zz + .014, FR, "paint", "klr", j=0)
                flat_door(a, HD[i][0], HD[i][1], num="%d0%d" % (f + 1, i + 1), col=("#7F938F", "#8A7A68", "#7F938F", "#7C8A93", "#8A7A68")[f])
                flat_porch(a, HD[i][0], zb, 9000 + f * 100 + i * 7)
            a.B(0, W, -dp, 0, zb - (.16 if f else .35), zb, "#C9C2B4", "stone", .02)
            for i in range(m):
                rail_panel(a, i * u, u, -dp, zb if f else zb - .1, 1.10 if f else 1.20, c["low"], t=.10)
            a.beam((0, -dp + .05, zb + 1.13), (W, -dp + .05, zb + 1.13), .14, .06, "#B4B0A5", "paint", segs=6)
            a.sn.bar((.02, -dp + .05, zb + 1.155), (W - .02, -dp + .05, zb + 1.155), .16, .10, 2.1)
            for i in range(0, m + 1, 2):
                o = .12 if i == 0 else -.12 if i == m else 0
                a.b(i * u - .12 + o, i * u + .12 + o, -dp + .10, -dp + .32, zb, zb + fh - .16, "#D9D1C2", "plaster", "bt", wear=.4)
                a.tube([(i * u + o * 1.2 + .20 * (1 if i < m else -1), -dp + .20, zb), (i * u + o * 1.2 + .20 * (1 if i < m else -1), -dp + .20, zb + fh)], .045, "#C3BDAE", "paint", 6, caps=False)
            for i in range(m):                                                                                 # 走廊顶灯
                a.b(i * u + 2.4, i * u + 2.9, -.75, -.65, zb + fh - .22, zb + fh - .165, "#FFFFFF", "lamp", "t", j=0)
    # 西山墙：瓷砖、小窗、大楼号、管子
    zt = .15 + n * fh
    HL = [(q, .15 + f * fh + .95, .8, 1.0) for f in range(n) for q in (1.6, 5.0)]
    with a.at(*S_["L"][:2]):
        L_ = y1 - y0
        wall(a, L_, .15, z, c["wall"], HL, "brick", 2.0, damp=1.0)
        a.reg[(tuple(np.round(S_["L"][0], 2) + 0.0), round(S_["L"][1], 2))] = [(0, 99, a.wuv.copy(), a.wm)]
        for h in HL:
            win(a, *h, lite=1, panes=1, frame=FR)
            for x in (h[0] - .05, h[0] + h[2] + .05):
                streak(a, x, h[1] - .06, .10, r.uniform(.5, 1.1), (.76, .74, .70), rows=2)
        for _ in range(7):
            streak(a, r.uniform(.3, L_ - .3), z - .02, r.uniform(.12, .30), r.uniform(.6, 2.2), (.78, .77, .73), rows=3)
        a.b(3.05, 4.35, -.022, 0, 11.55, 13.25, "#E3DCCB", "paint", "k", wear=.6)                                 # 楼号
        a.pic("no5", [(3.10, -.0235, 11.60), (4.30, -.0235, 11.60), (4.30, -.0235, 13.20), (3.10, -.0235, 13.20)])
        for x in (3.62, 6.95):
            a.tube([(x, -.07, .1), (x, -.07, 11.3 if x < 5 else z)], .045, "#C9C2B2", "paint", 6)
            for zz in np.arange(1.0, 11, 1.9):
                a.b(x - .065, x + .065, -.12, 0, zz, zz + .035, "#A9A598", "paint", "k", j=0)
        for q in (3.1, 6.6):
            vent(a, q, 2.45, .08)
        weeds(a, .2, L_, -.08, 12)
    # 顶板、女儿墙
    for q in ((x0 - .05, xs, yb - .02, y0 + .1), (x0 - .05, xs, y1 - .1, yc + .02)):
        a.B(*q, zt - .05, zt + .16, "#CFC7B7", "stone", .03)
    a.b(x0 - .05, x0 + .1, y0, y1, zt - .05, zt + .16, "#CFC7B7", "stone", "", j=0)
    a.put(T.poly([(x0, y0, zt + .17), (xs, y0, zt + .17), (xs, y1, zt + .17), (x0, y1, zt + .17)]), "stone", c["roof"], 0, occ=.3)
    for i in range(1, 8):                                                                                      # 防水卷材的接缝
        a.b(x0 + W * i / 8 - .02, x0 + W * i / 8 + .02, y0 + .1, y1 - .1, zt + .17, zt + .180, "#9A968B", "stone", "b", j=.03)
    for p, q in (((x0, y0), (xs, y0)), ((xs, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        T.beam(a, (*p, zt + .42), (*q, zt + .42), .16, .60, "plaster", c["low"], segs=5, bevel=.025, occ=.3)
        a.sn.bar((*p, zt + .72), (*q, zt + .72), .20, .12, 1.4)
    a.sn.lump(lambda x, y: zt + .17, x0 + .10, xs - .02, y0 + .10, y1 - .10, 10, 3, .14, r=.22, over=.0, base=.01, droop=0)
    a.sn.lump(lambda x, y: zt + .16, x0 - .05, xs, yb - .02, y0 - .09, 10, 1, .13, r=.2, over=.04, base=.01)
    a.sn.lump(lambda x, y: zt + .16, x0 - .05, xs, y1 + .09, yc + .02, 10, 1, .13, r=.2, over=.04, base=.01)
    a.sn.ice((x0, yb - .02, zt - .04), (xs, yb - .02, zt - .04), 26, .35)
    # 楼梯间
    T_, zs, ys = T.sides(xs, x1, y0, yc), z + 2.3, yc - y0
    TC = "#D6C3A8"
    for k, L_ in (("F", x1 - xs), ("R", ys), ("B", x1 - xs), ("L", ys)):
        H_ = [(.75, 1.0 + f * fh + .6, 1.1, 1.3) for f in range(n)] if k == "F" else [(3.6, 1.2 + f * fh + .4, 1.5, .9) for f in range(n)] if k == "R" else []
        with a.at(*T_[k][:2]):
            zlo = zt if k == "L" else .15
            wall(a, L_, zlo, zs, TC, H_ + ([(.75, .2, 1.1, 2.1)] if k == "F" else []), "brick", 2.4, damp=0 if k == "L" else 1, eave=True)
            a.reg[(tuple(np.round(T_[k][0], 2) + 0.0), round(T_[k][1], 2))] = [(0, 99, a.wuv.copy(), a.wm)]
            for h in H_:
                if k == "F" and h[1] < 2.31:                                                                   # 一层这扇和大门上下相接，只留玻璃的上半截
                    a.seen.append(tuple(np.round(a.world(h[0] + h[2] / 2, 0, h[1]), 1) + 0.0))
                    continue
                win(a, *h, cell="stair", lit=True, lite=1, panes=2 if k == "R" else 1, frame=FR)
                streak(a, h[0] - .05, h[1] - .06, .10, .9, (.76, .74, .70), rows=2)
            for _ in range(4):
                streak(a, r.uniform(.2, L_ - .2), zs - .02, r.uniform(.12, .28), r.uniform(.6, 1.6), (.78, .77, .73), rows=2)
    a.B(xs - .08, x1 + .08, y0 - .08, yc + .08, zs - .05, zs + .16, c["roof"], "stone", .03)
    a.sn.flat(xs - .08, x1 + .08, y0 - .08, yc + .08, zs + .16, .16)
    a.B(xs + .45, x1 - .35, y0 - 1.1, y0, 2.45, 2.60, "#C9C2B3", "stone", .02)
    a.sn.flat(xs + .45, x1 - .35, y0 - 1.1, y0, 2.60, .13)
    a.sn.ice((xs + .45, y0 - 1.1, 2.47), (x1 - .35, y0 - 1.1, 2.47), 7, .2)
    with a.at((xs, y0, 0)):                                                                                    # 楼门：铝框玻璃门，上面接着气窗
        ring(a, .75, .2, 1.1, 2.7, [(.06, 0), (.06, -.04), (0, -.04), (0, .06)], FR, "paint", [.2, .6, .1])
        a.pic("stair", [(.75, .06, .2), (1.85, .06, .2), (1.85, .06, 2.9), (.75, .06, 2.9)], (.1, 0, .5, 1), mat="glass")
        for q in ((.75, 1.31), (1.29, 1.85)):
            sash(a, q[0], .2, q[1] - q[0], 2.1, .02, FR, .06)
            a.b(q[0] + .05, q[1] - .05, .018, .04, 1.05, 1.13, FR, "paint", "k", wear=.4)
        for x in (1.22, 1.38):
            a.tube([(x, .02, .95), (x, -.03, .98), (x, -.03, 1.40), (x, .02, 1.43)], .012, "#C9C4B4", "paint", 5)
        a.B(.45, 2.15, -.75, 0, -.1, .14, CONC, "stone", .02)
        paving(a, .45, 2.15, -.75, -.02, .17, 4, 2, "#BDB8AB")
        for j in range(3):                                                                                     # 集合信箱
            a.pic("mail", [(1.94, -.17, .95 + j * .24), (2.52, -.17, .95 + j * .24), (2.52, -.17, 1.19 + j * .24), (1.94, -.17, 1.19 + j * .24)], (0, 0, .75, 1))
        a.b(1.93, 2.53, -.169, 0, .94, 1.68, "#A9ADA8", "paint", "k", wear=.6)
        a.pic("board", [(.10, -.031, 1.15), (.66, -.031, 1.15), (.66, -.031, 1.60), (.10, -.031, 1.60)])
        a.b(.08, .68, -.03, 0, 1.13, 1.62, "#7A5A3E", "wood", "k")
        a.pic("street", [(.30, -.013, 1.80), (.44, -.013, 1.80), (.44, -.013, 2.36), (.30, -.013, 2.36)])
        a.b(.29, .45, -.012, 0, 1.79, 2.37, "#E9E6DC", "paint", "k", j=0)
        lamp(a, 1.30, 2.40, -.04, "tube")
        pot(a, .28, -.45, 0, .17, .28, "#8E9A94", .55, "pine")
        pot(a, 2.42, -.45, 0, .17, .28, "#8E9A94", .40, "mum", ("#E9828F", "#F3EFE4"))
        bike(a, .30, -1.55, 0, .12, "#6E9AA8", -.06)
    # 屋顶：水箱、透气管、天线、爬梯
    for x in (-6.8, -5.0):
        tank(a, x, .6, zt + .15)
    for i, x in enumerate((-10.5, -2.2, 2.0, 7.4)):
        a.turn([(.10, 0), (.10, .55), (.17, .58), (.17, .72), (.001, .80)], x, 2.6 - (i % 2) * 1.2, zt + .17, "#B9BDB8", "sheet", 9)
    aerial(a, 4.0, 1.2, zt + .2, .3)
    aerial(a, 11.5, 1.0, zs + .1, 1.1)
    with a.at(*T_["L"][:2]):
        ladder(a, (3.2, -.12, zt + .2), (3.2, -.12, zs + .5), .42)
    for i in range(4):                                                                                         # 屋顶晾着的床单
        towel2(a, 1.6 + i * 1.1, 3.0, zt + 2.0, .95, 1.25, "#F3EFE4", (None, "c_navy", None, "c_rose")[i], .07)
    a.tube([(1.3, 3.0, zt + 2.0), (6.2, 3.0, zt + 2.0)], .014, "#C9CDCB", "paint", 4)
    for x in (1.3, 6.2):
        a.bar((x, 3.0, zt + .15), (x, 3.0, zt + 2.05), .05, None, "#B9BDBA", "paint", up=(0, 1, 0))
    # 楼前：树篱、草、一条排水沟
    for i in range(3):
        shrubs(a, x0 + .3 + i * 7.6, x0 + 6.6 + i * 7.6, yb - .52, 1.5, .70)
    with a.at((x0, yb, 0)):
        weeds(a, .2, W - .2, -.10, 11)
    with a.at((xs, yc, 0), pi):
        weeds(a, .2, W - .2, -.10, 13)
        drain(a, 3.0, 15.0, -.32)


def fire_stair(a, u0, u1, zs, g=.1, col="#8FA39E"):
    """背后的折返铁楼梯：两道梯梁、一级级踏板、平台、竖杆栏杆和扶手，刷过几遍漆，角上起锈。"""
    fr = "#8E958F"
    for f, zt in enumerate(zs):
        zb = zs[f - 1] if f else g
        zm = (zb + zt) / 2
        for (p, q, yy) in (((u0 + .9, zb), (u1 - .9, zm), -.45), ((u1 - .9, zm), (u0 + .9, zt), -1.30)):
            for e in SIDES:
                a.bar((p[0], yy + e * .39, p[1] - .03), (q[0], yy + e * .39, q[1] - .03), .035, .19, col, "sheet", caps=False, wear=.5)
            m = 7
            for i in range(m):
                t = (i + .5) / m
                x, zz = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * (i + 1) / (m + 1)
                a.b(x - .135, x + .135, yy - .38, yy + .38, zz - .025, zz, "#A9A8A0", "sheet", "lr", j=.05, wear=.7)
            y = yy - .40
            for h in (.55, 1.0):
                a.bar((p[0], y, p[1] + h), (q[0], y, q[1] + h), .035 if h > .9 else .02, None, col, "sheet", caps=False, wear=.6)
            for i in range(6):
                t = (i + .5) / 6
                x, zz = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                a.bar((x, y, zz - .02), (x, y, zz + 1.0), .016, None, col, "sheet", up=(0, 1, 0), caps=False)
        for a0, a1, zz, xe in ((u1 - .9, u1, zm, u1 - .02), (u0, u0 + .9, zt, u0 + .02)):
            a.b(a0, a1, -1.75, 0, zz - .10, zz, "#B5B2A8", "sheet", "", wear=.6)
            for h in (.55, 1.0):
                a.bar((xe, -1.74, zz + h), (xe, -.02, zz + h), .035 if h > .9 else .02, None, col, "sheet", caps=False, wear=.6)
                a.bar((a0, -1.73, zz + h), (a1, -1.73, zz + h), .035 if h > .9 else .02, None, col, "sheet", caps=False, wear=.6)
            for i in range(5):
                a.bar((xe, -1.6 + i * .36, zz), (xe, -1.6 + i * .36, zz + 1.0), .016, None, col, "sheet", up=(0, 1, 0), caps=False)
            for i in range(3):
                a.bar((a0 + .15 + i * .3, -1.73, zz), (a0 + .15 + i * .3, -1.73, zz + 1.0), .016, None, col, "sheet", up=(0, 1, 0), caps=False)
            a.sn.bar((a0, -1.73, zz + 1.02), (a1, -1.73, zz + 1.02), .06, .05, 9, sides=4)
    for u in (u0 + .05, u1 - .05):
        for yy in (-1.70, -.05):
            a.bar((u, yy, 0), (u, yy, zs[-1] + 1.0), .10, None, fr, "sheet", up=(0, 1, 0), caps=False, wear=.6)
            a.b(u - .14, u + .14, yy - .14, yy + .14, -.05, .06, CONC, "stone", "b")


def Flat8(a, d, c):
    """八层窄楼：瓷砖外墙，左边一摞阳台，右边一列窗，竖招牌，楼下花店，屋顶机房和圆水箱，背后折返铁楼梯。"""
    x0, x1, y0, y1, fh, n, z = (d[k] for k in ("x0", "x1", "y0", "y1", "fh", "n", "z"))
    r, S_, W, D, FR = a.rng, T.sides(x0, x1, y0, y1), x1 - x0, y1 - y0, "#B9B5AA"
    footing(a, x0, x1, y0, y1, .14, "#A9A59B", vents=False)
    g = 3.35
    zz = [g + f * (z - .35 - g) / (n - 1) for f in range(n)]
    HF = [(.55, zz[f] + .12, 2.7, 1.95) for f in range(n - 1)] + [(5.75, zz[f] + .85, 2.0, 1.15) for f in range(n - 1)]
    HG = [(.45, .35, 4.3, 2.3), (5.75, .16, 2.0, 2.35)]

    def reg(k):
        a.reg[(tuple(np.round(S_[k][0], 2) + 0.0), round(S_[k][1], 2))] = [(g, 99, a.wuv.copy(), a.wm)]
    with a.at(S_["F"][0], 0.0):
        wall(a, W, .1, g, "#8E8478", HG, "stone", 1.6, damp=1)
        for q in np.arange(.55, g - .2, .55):                                                              # 底层石板缝
            for u, v in cutrow([(0, W)], [(h[0] - .08, h[1] - .08, h[2] + .16, h[3] + .16) for h in HG], q - .005, q + .005):
                a.b(u, v, -.003, 0, q - .006, q + .006, "#6E665C", "stone", "kblr", j=0)
        wall(a, W, g, z, c["wall"], HF, "brick", 2.4, damp=0, eave=True)
        reg("F")
        a.cur = a.reg[(tuple(np.round(S_["F"][0], 2) + 0.0), 0.0)]
        a.B(-.03, W + .03, -.07, 0, g - .10, g + .06, "#C9BCA8", "stone", .012)
        win(a, *HG[0], cell="office", lit=True, panes=3, frame="#6E7476", cur="c_lace", cover=.16)
        lattice(a, HG[1][0], HG[1][2], HG[1][3], .16, "#6E7476", "stair", bars=0)
        a.B(5.35, 8.2, -1.25, 0, 2.75, 2.92, "#C9C2B3", "stone", .02)
        a.sn.flat(5.35, 8.2, -1.25, 0, 2.92, .13)
        a.sn.ice((5.35, -1.25, 2.78), (8.2, -1.25, 2.78), 9, .22)
        a.b(6.2, 7.3, -.80, -.50, 2.72, 2.75, "#FFFFFF", "lamp", "t", j=0)
        for i, h in enumerate(HF):
            low = h[2] > 2.5
            win(a, *h, lite=1, frame=FR, sill=not low, screen=(-1, 1, None)[int(r.integers(3))] if low else None, item=None if low else (("cat", .3), ("plant", .6), None, ("daruma", .5), ("books", .3), ("teru", .4), ("vase", .6))[i % 7],
                rail=None if low or i % 3 else "#B9BCB8")
            if not low:
                for x in (h[0] - .06, h[0] + h[2] + .06):
                    streak(a, x, h[1] - .06, .10, r.uniform(.5, 1.2), (.76, .74, .70), rows=2)
        for f in range(n - 1):
            zb, X, w, dp = zz[f], .10, 4.45, 1.15
            a.B(X, X + w, -dp, 0, zb - .14, zb, "#CFC2B0", "stone", .02)
            rail_panel(a, X, w, -dp, zb, 1.05, c["low"])
            for e, x in ((-1, X), (1, X + w)):
                with a.at((x, 0, 0) if e < 0 else (x, -dp, 0), -pi / 2 if e < 0 else pi / 2):
                    wall(a, dp, zb, zb + 1.05, c["low"], (), "plaster", 1.4, damp=.35, eave=False)
                    a.put(T.poly([(dp, .09, zb), (0, .09, zb), (0, .09, zb + 1.05), (dp, .09, zb + 1.05)]), "plaster", c["low"], 0, occ=.8)
                a.beam((x - e * .045, -dp, zb + 1.08), (x - e * .045, 0, zb + 1.08), .12, .06, "#B4AA9C", "paint")
            a.beam((X - .04, -dp + .045, zb + 1.08), (X + w + .04, -dp + .045, zb + 1.08), .13, .06, "#B4AA9C", "paint", segs=2)
            a.sn.bar((X, -dp + .045, zb + 1.105), (X + w, -dp + .045, zb + 1.105), .15, .10, 1.2)
            with a.at((0, -dp, 0)):
                a.wm, a.cur = ("stone", "#CFC2B0"), None
                for _ in range(2):
                    streak(a, r.uniform(X + .2, X + w - .2), zb - .002, r.uniform(.12, .26), .13, (.70, .64, .56), rows=1)
            flat_unit(a, X, w, zb, -dp, 7000 + f * 13, 1.05, dp)
        a.cur = a.reg[(tuple(np.round(S_["F"][0], 2) + 0.0), 0.0)]
        for u in (5.05, 8.55):                                                                            # 竖向装饰肋
            T.beam(a, (u, -.05, g), (u, -.05, z + .3), .26, .16, "brick", "#C9AF98", up=(0, 1, 0), segs=6, occ=.25)
        for _ in range(8):
            streak(a, r.uniform(5.3, 8.3), z - .02, r.uniform(.10, .26), r.uniform(.4, 1.0), (.78, .77, .73), rows=2)
        a.tube([(4.72, -.07, .1), (4.72, -.07, z)], .045, "#C9B9A6", "paint", 6)
        for q in np.arange(1.0, z, 2.0):
            a.b(4.655, 4.785, -.12, 0, q, q + .035, "#A99C8C", "paint", "k", j=0)
        # 竖招牌
        a.B(8.72, 8.90, -1.15, -.25, 5.0, 9.6, "#8B9392", "paint", .02)
        for s, u in ((1, 8.914), (-1, 8.706)):
            for cel, zl, zh in (("v_hana", 7.75, 9.55), ("v_shokudo", 5.05, 7.70)):
                P = [(u, -1.11, zl), (u, -.29, zl), (u, -.29, zh), (u, -1.11, zh)]
                a.pic(cel, P if s > 0 else [P[1], P[0], P[3], P[2]], mat="glass", occ=.2)
        for q in (5.4, 7.7, 9.2):
            a.bar((8.81, -.25, q), (8.7, .1, q), .06, None, STEEL_, "paint")
            a.b(8.66, 8.80, -.02, .1, q - .12, q + .12, STEEL_, "paint", "")
        a.sn.flat(8.72, 8.90, -1.15, -.25, 9.6, .10)
        # 楼下花店：铁皮桶里插着花、小黑板、条纹棚布、台阶
        stall(a, .55, 4.70, -.10)
        intercom(a, 8.18, 1.30)
        for j in range(2):
            a.pic("mail", [(7.93, -.13, 1.62 + j * .22), (8.45, -.13, 1.62 + j * .22), (8.45, -.13, 1.84 + j * .22), (7.93, -.13, 1.84 + j * .22)], (0, 0, .75, 1))
        a.b(7.92, 8.46, -.129, 0, 1.61, 2.07, "#A9ADA8", "paint", "k", wear=.6)
        a.B(5.55, 7.95, -.55, 0, -.1, .15, CONC, "stone", .02)
        for x in (5.50, 8.15):
            pot(a, x, -.45, 0, .17, .30, "#6E7476", .60, "bush", None, 24)
        weeds(a, 4.8, 5.4, -.06, 3)
    for k, qs in (("R", (2.2, 7.4)), ("L", (2.4, 7.2)), ("B", (1.0,))):
        L_ = S_[k][2]
        H_ = [(q, zz[f] + .9, 1.3 if k != "B" else 1.6, 1.05) for f in range(n - 1) for q in qs]
        with a.at(*S_[k][:2]):
            wall(a, L_, .1, z, c["wall"], H_, "brick", 2.6, damp=1, eave=True)
            reg(k)
            a.reg[(tuple(np.round(S_[k][0], 2) + 0.0), round(S_[k][1], 2))][0] = (0, 99, a.wuv.copy(), a.wm)
            for i, h in enumerate(H_):
                win(a, *h, lite=1, frame=FR, cell="frost" if k == "B" else None, item=(("plant", .4), None, None, ("bottles", .6), None)[i % 5])
                for x in (h[0] - .06, h[0] + h[2] + .06):
                    streak(a, x, h[1] - .06, .10, r.uniform(.5, 1.3), (.76, .74, .70), rows=2)
                if k != "B" and r.random() < .55:                                                              # 墙上托架放空调
                    x, zz_ = h[0] + h[2] + .75, h[1] - .55
                    for e in (-.28, .28):
                        a.bar((x + e, 0, zz_ - .02), (x + e, -.42, zz_ - .02), .03, None, IRON, "paint")
                        a.bar((x + e, 0, zz_ - .32), (x + e, -.38, zz_ - .03), .025, None, IRON, "paint")
                    ac2(a, x, -.24, zz_ - .05, 0, .85)
                    a.sn.bar((x - .38, -.24, zz_ + .57), (x + .38, -.24, zz_ + .57), .30, .11, 9)
                elif k != "B":
                    vent(a, h[0] + h[2] + .55, h[1] + .75, .08)
            for _ in range(10 if k != "B" else 5):
                streak(a, r.uniform(.3, L_ - .3), z - .02, r.uniform(.12, .32), r.uniform(.6, 2.6), (.78, .77, .73), rows=3)
            if k != "B":
                x = 5.55 if k == "R" else 6.35
                for o in (0, .17):
                    a.tube([(x + o, -.07, .1), (x + o, -.07, z - .1)], .045, "#C9B9A6", "paint", 6)
                for q in np.arange(1.2, z, 2.2):
                    a.b(x - .065, x + .235, -.12, 0, q, q + .035, "#A99C8C", "paint", "k", j=0)
                weeds(a, .2, L_ - .2, -.08, 12)
    with a.at(*S_["R"][:2]):
        bike(a, 1.2, -.50, 0, 0, "#C9A04E", -.08)
        gas(a, 8.4, -.30, 0, 2)
        a.rbox(9.55, 10.35, -.34, 0, .25, 1.65, .02, "#C6C4BA", "paint", 1, .01)                               # 配电箱
        a.b(9.94, 9.96, -.345, -.33, .30, 1.60, "#8E8B80", "paint", "k", j=0)
        a.b(9.66, 9.84, -.346, -.338, 1.18, 1.36, "#E3B24C", "paint", "k", j=0)
    with a.at(*S_["L"][:2]):
        gasmeter(a, 9.6, .6)
        gasmeter(a, 9.95, .6)
        gasmeter(a, 10.3, .6)
        a.turn([(.17, 0), (.20, .02), (.225, .42), (.235, .43), (.235, .46), (.12, .52), (.001, .53)], .7, -.34, 0, "#7E9AA6", "paint", 12)
        a.turn([(.17, 0), (.20, .02), (.225, .42), (.235, .43), (.235, .46), (.12, .52), (.001, .53)], 1.25, -.34, 0, "#8FA37E", "paint", 12)
    with a.at(S_["B"][0], pi):
        fire_stair(a, 4.4, 8.4, zz[:n - 1])
        for f in range(n - 1):                                                                               # 每层的太平门
            a.b(4.55, 5.25, -.02, 0, zz[f] + .02, zz[f] + 2.0, "#8A9A94", "sheet", "k", wear=.5)
            a.b(5.12, 5.18, -.05, -.02, zz[f] + .95, zz[f] + 1.08, "#C9C4B4", "paint", "k", j=0)
        weeds(a, .2, 4.2, -.08, 7)
    # 屋顶
    a.put(T.poly([(x0, y0, z - .30), (x1, y0, z - .30), (x1, y1, z - .30), (x0, y1, z - .30)]), "stone", c["roof"], 0, occ=.3)
    for i in range(1, 5):
        a.b(x0 + .1, x1 - .1, y0 + D * i / 5 - .02, y0 + D * i / 5 + .02, z - .30, z - .29, "#9A968B", "stone", "b", j=.03)
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        T.beam(a, (*p, z + .06), (*q, z + .06), .24, .16, "stone", c["low"], segs=4, bevel=.02)
        a.sn.bar((*p, z + .13), (*q, z + .13), .28, .13, 1.2)
    T.inner(a, x0, x1, y0, y1, z - .35, z + .10, c["wall"], mat="plaster")
    a.sn.lump(lambda x, y: z - .30, x0 + .12, x1 - .12, y0 + .12, .4, 5, 4, .14, r=.22, over=.0, base=.01, droop=0)
    a.sn.lump(lambda x, y: z - .30, x0 + .12, .3, .4, y1 - .12, 2, 4, .14, r=.22, over=.0, base=.01, droop=0)
    for (t_, yaw, L_), k in zip(T.sides(.4, 3.6, .6, 4.6).values(), "FRBL"):
        with a.at(t_, yaw):
            wall(a, L_, z - .3, z + 2.3, c["wall"], [(1.0, z - .28, .9, 1.98)] if k == "F" else (), "brick", 1.6, damp=.8)
            for _ in range(3):
                streak(a, r.uniform(.2, L_ - .2), z + 2.28, r.uniform(.12, .28), r.uniform(.5, 1.4), (.78, .77, .73), rows=2)
            if k == "F":
                panel_door(a, 1.0, .9, 1.96, z - .28, "#8E9A94", "frost", False, "#A9A79C", mat="sheet")
                lamp(a, 2.25, z + 1.55, style="globe")
            if k == "R":
                hood(a, 1.4, z + 1.4, 1.2)
                hood(a, 2.4, z + 1.4, 1.2)
            if k == "L":
                ladder(a, (2.0, -.12, z - .25), (2.0, -.12, z + 2.9), .42)
    a.B(.3, 3.7, .5, 4.7, z + 2.3, z + 2.45, c["roof"], "stone", .03)
    a.sn.flat(.3, 3.7, .5, 4.7, z + 2.45, .15)
    tx, ty, leg = -2.45, 1.65, z + .75                                                                          # 圆水箱
    for dx in (-3.2, -1.7):
        for dy in (.9, 2.4):
            a.bar((dx, dy, z - .3), (dx, dy, leg), .10, None, "#8E958F", "sheet", up=(0, 1, 0), caps=False)
    for p, q in (((-3.2, .9), (-1.7, .9)), ((-1.7, .9), (-1.7, 2.4)), ((-1.7, 2.4), (-3.2, 2.4)), ((-3.2, 2.4), (-3.2, .9))):
        a.bar((*p, z - .2), (*q, leg - .1), .035, None, "#8E958F", "sheet", caps=False)
        a.bar((*p, leg - .06), (*q, leg - .06), .09, None, "#8E958F", "sheet", caps=False)
    k = np.tile(np.repeat(r.normal(1, .04, 9), 2), 6)
    a.turn([(.001, 0), (1.0, .0), (1.02, .1), (1.0, 1.45), (.55, 1.68), (.001, 1.72)], tx, ty, leg, "#D5D2C4", "sheet", 18, k=k)
    for q in (.10, .55, 1.0, 1.44):
        a.turn([(1.012, q - .02), (1.040, q), (1.008, q + .02)], tx, ty, leg, "#B9B6A8", "sheet", 18)
    a.turn([(.22, 1.66), (.22, 1.78), (.001, 1.82)], tx, ty, leg, "#AEB0A9", "paint", 10)
    ladder(a, (tx + .2, ty - 1.12, z - .25), (tx + .2, ty - 1.12, leg + 1.55), .36)
    a.tube([(tx, ty, leg), (tx, ty, z - .15), (tx + 1.6, ty, z - .15), (.4, ty, z - .15)], .045, "#B9BDBA", "paint", 6)
    a.sn.cap(tx, ty, leg + 1.47, 1.0, .15, 18, .05, dome=.27)
    aerial(a, 3.0, 3.8, z + 2.4, .4)
    for i, (x, y) in enumerate(((-3.6, -3.4), (3.4, -2.6), (-.8, -4.2))):
        a.turn([(.10, 0), (.10, .50), (.17, .53), (.17, .66), (.001, .74)], x, y, z - .30, "#B9BDB8", "sheet", 9)
    line(a, -2.9, 1.6, -2.0, z + 1.45, kinds=["f", "t", "f", "s", "f", "t"], sway=.08)
    for x in (-2.95, 1.65):
        a.bar((x, -2.0, z - .3), (x, -2.0, z + 1.5), .05, None, "#B9BDBA", "paint", up=(0, 1, 0))


STEEL_ = "#A7ABA9"


def stall(a, x0, x1, y):
    """花店门口：高低两排铁皮桶插满花，木箱垫着，小黑板写着今天的花。"""
    r = a.rng
    cols = ("#E9828F", "#F3C95E", "#F6F1E6", "#B9A4DA", "#E58A5A", "#D9583F", "#F2B8C6")
    for i, u in enumerate(np.linspace(x0 + .3, x1 - 1.1, 4)):
        a.b(u - .34, u + .34, y - .42, y - .04, 0, .26, "#A98660", "wood", "bk", j=.06, wear=.4)
        for e in SIDES:
            tin(a, u + e * .17, y - .22, .26, r, cols[(i * 2 + (e > 0)) % 7])
        tin(a, u + .02, y - .62, 0, r, cols[(i * 2 + 3) % 7], .13, .26)
    u = x1 - .45
    a.put(K.Piece([(u - .28, y - .75, 0), (u + .28, y - .75, 0), (u + .28, y - .52, .95), (u - .28, y - .52, .95)], [(0, 1, 2, 3)]).box_uv(), "wood", "#7A5A3E", 0)
    a.put(K.Piece([(u - .23, y - .745, .08), (u + .23, y - .745, .08), (u + .23, y - .545, .90), (u - .23, y - .545, .90)], [(0, 1, 2, 3)]).box_uv(), "paint", "#3E4B45", 0)
    a.pic("v_hana", [(u - .10, y - .690, .36), (u + .10, y - .690, .36), (u + .10, y - .587, .80), (u - .10, y - .587, .80)], (0, .1, 1, .98), mat="pane")
    for e in SIDES:
        a.bar((u + e * .27, y - .74, .0), (u + e * .27, y - .51, .97), .03, None, "#7A5A3E", "wood")
        a.bar((u + e * .27, y - .22, .0), (u + e * .27, y - .50, .97), .03, None, "#7A5A3E", "wood")


def tin(a, x, y, z, r, col, rad=.11, h=.22):
    a.turn([(rad * .78, 0), (rad, h), (rad * 1.05, h), (rad * .9, h - .02)], x, y, z, "#B9C0BD", "sheet", 9)
    T.bush(a, (x, y, z + h + .07), (rad * 1.1, rad * 1.1, .10), 9, LEAF, .10, .010)
    blooms(a, x, y, z + h - .02, 7, rad * 1.35, .28, col, .038)


# ---------------------------------------------------------------------------- 仓库与农家小仓
TRAP = ((.0, 0), (.14, -1), (.50, -1), (.64, 0))                                                     # 角波：凹、斜、凸、斜
WAVE = ((.0, 0), (.25, -.5), (.5, -1), (.75, -.5))                                                    # 圆波，靠平滑法线看着是圆的


def corr(a, L, z0, z1, col, holes=(), pitch=.45, depth=.042, shape=TRAP, top=None, sheet=.90, step=3.2, y=0.0, x0=0.0, rust=.5, smooth=False, mat="sheet"):
    """波纹铁皮墙：真起伏，一张张板各有深浅，板脚生锈发黑。top(x) 给斜顶。"""
    r = a.rng
    fr, yy = [q[0] for q in shape], [q[1] for q in shape]
    n = int(math.ceil((L - x0) / pitch)) + 1
    st = np.array([(x0 + (i + f) * pitch, v) for i in range(n) for f, v in zip(fr, yy)])
    xs = np.unique(np.round(np.r_[st[:, 0][st[:, 0] < L - 1e-4], [x0, L], [v for h in holes for v in (h[0], h[0] + h[2]) if x0 < v < L]], 4))
    ys = y + np.interp(xs, st[:, 0], st[:, 1]) * depth
    zs = T.cuts(z0, z1, step, [v for h in holes for v in (h[1], h[1] + h[3])] + [z0 + .35])
    tone = r.normal(1, .045, int(L / sheet) + 2)[:, None] * (1 + r.normal(0, .014, (int(L / sheet) + 2, 3)))
    for i in range(len(tone)):                                                                           # 换过的、补过漆的几张
        if r.random() < .10:
            tone[i] = tone[i] * (A3(.90, .97, 1.02) if r.random() < .5 else A3(1.10, 1.09, 1.06))
    sid = np.floor((xs - x0) / sheet + 1e-6).astype(int)
    V, k = [], []
    for q in zs:
        zt = np.array([top(x) for x in xs]) if top and q == zs[-1] else np.full(len(xs), q)
        V.append(np.stack([xs, ys, zt], 1))
        low = np.clip(1 - (zt - z0) / .5, 0, 1)[:, None] * rust * (.6 + .8 * np.abs(noise(xs, zt * 0, 5, 1.7)))[:, None]
        k.append(tone[sid] * (1 + .05 * noise(xs, zt, 3, .5))[:, None] * (1 - low * A3(.22, .42, .56)) * np.where((ys - y) < -.5 * depth, 1.05, .74)[:, None])
    V, k, m = np.concatenate(V), np.concatenate(k), len(xs)
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(zs) - 1) for i in range(m - 1)
         if not any(h[0] < (xs[i] + xs[i + 1]) / 2 < h[0] + h[2] and h[1] < (zs[j] + zs[j + 1]) / 2 < h[1] + h[3] for h in holes)]
    span = {}
    for j, i, *_ in sorted((f[0] // m, f[0] % m) for f in F):                                             # 同一列里上下相连的格子并成一长条，板脚那格单留
        q = span.setdefault(i, [])
        if q and q[-1][1] == j and j > 1:
            q[-1][1] = j + 1
        else:
            q.append([j, j + 1])
    F = [(j0 * m + i, j0 * m + i + 1, j1 * m + i + 1, j1 * m + i) for i, q in span.items() for j0, j1 in q]
    use = np.unique([i for f in F for i in f])
    mp = np.full(len(V), -1)
    mp[use] = np.arange(len(use))
    F = [tuple(int(mp[i]) for i in f) for f in F]
    V, k = V[use], k[use]
    a.wuv, a.wm, a.cur = np.zeros(2), (mat, col), None
    old = r.random(len(tone)) < .28
    for g in (False, True):
        G = [f for f in F if old[min(int((V[f[0]][0] + V[f[1]][0] - 2 * x0) / 2 / sheet), len(old) - 1)] == g]
        if G:
            use = np.unique(np.array([i for f in G for i in f]))
            mp = np.full(len(V), -1)
            mp[use] = np.arange(len(use))
            a.put(K.Piece(V[use], [tuple(int(mp[i]) for i in f) for f in G], None, np.array([V[i][[0, 2]] if g else V[i][[2, 0]] * [.13, 1] for f in G for i in f])), mat if g else "paint", col, 0, k=k[use], smooth=smooth, occ=.5)


def corr_roof(a, o, u, up, W, S_, col, pitch=.30, depth=.045, shape=TRAP, sheet=.90, rows=2, smooth=False, rust=.5, patches=2):
    """波纹铁皮屋面：一张压一张，搭接处生锈；檐口看得见波形的断面；几块颜色对不上的补片。"""
    u, up, o, r = unit(A3(*u)), unit(A3(*up)), A3(*o), a.rng
    n = np.cross(u, up)
    fr, yy = [q[0] for q in shape], [q[1] for q in shape]

    def strip(x0, x1, q0, q1, lift, c, rs, lip=True):
        m = int(math.ceil((x1 - x0) / pitch)) + 1
        i0 = math.floor(x0 / pitch)
        st = np.array([((i0 + i + f) * pitch, -v) for i in range(m + 1) for f, v in zip(fr, yy)])
        xs = np.unique(np.round(np.r_[st[:, 0][(st[:, 0] > x0) & (st[:, 0] < x1)], [x0, x1]], 4))
        h = np.interp(xs, st[:, 0], st[:, 1]) * depth + lift
        V, k = [], []
        for t, g in ((0, .010), (.25, .006), (1, 0)):
            q = q0 + (q1 - q0) * t
            V.append(o + np.outer(xs, u) + q * up + np.outer(h + g, n))
            w = rs * (max(0, 1 - t * 4) + .55 * (t == 1)) * (.5 + abs(noise(xs, xs * 0 + q0, 7, 1.3)))[:, None]
            k.append(np.asarray(c) * (1 + .05 * noise(xs, xs * 0 + q, 11, .5))[:, None] * (1 - w * A3(.20, .42, .58)) * np.where(h - lift > .5 * depth, 1.05, .86)[:, None])
        m = len(xs)
        F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(2) for i in range(m - 1)]
        uv = [(xs[i % m], q0 + (q1 - q0) * (0, .25, 1)[i // m]) for f in F for i in f]
        we = [0.0] * len(F)
        if lip:                                                                                          # 板口的厚度
            V.append(V[0] - .022 * n if q0 > .2 or lift > .02 else o + np.outer(xs, u) + (q0 + .004) * up - .035 * n)              # 檐口那排一直封到底，波谷里不漏天
            k.append(k[0] * .6)
            F += [(3 * m + i, 3 * m + i + 1, i + 1, i) for i in range(m - 1)]
            uv += [(xs[i % m], .0 if i >= m else .02) for f in F[-(m - 1):] for i in f]
            we += [.7] * (m - 1)
        old = r.random() < .45
        a.put(K.Piece(np.concatenate(V), F, we, np.array(uv)[:, ::1 if old else -1] * (1 if old else A3(.16, 1)) + r.uniform(0, 3, 2)), "sheet" if old else "paint", col, 0, k=np.concatenate(k), smooth=smooth, occ=.4)
    ns = max(1, int(round(W / sheet)))
    for j in range(rows):
        q0, q1 = S_ * j / rows, min(S_, S_ * (j + 1) / rows + .10)
        for i in range(ns):
            c = r.normal(1, .05) * (1 + r.normal(0, .016, 3)) * (A3(.86, .92, .98) if r.random() < .08 else 1)
            strip(W * i / ns, W * (i + 1) / ns, q0 + r.normal(0, .008) * (j > 0), q1, .004 + .012 * j + .004 * (i % 2), c, rust * r.uniform(.4, 1.5))
    for _ in range(patches):
        x, q = r.uniform(.3, W - 1.2), r.uniform(.3, S_ - 1.0)
        strip(x, x + r.uniform(.5, .9), q, q + r.uniform(.5, .9), .034, (A3(1.16, 1.14, 1.08), A3(1.05, .80, .62), A3(.82, .92, 1.0))[int(r.integers(3))], .3)


def metal_gable(a, x0, x1, y0, y1, ov, ox, z, tan, col, trim, under, gut="#9AA5A5", raft=None, snow=.12, **kw):
    """双坡铁皮顶：波纹板、檐底、封檐、山墙包边、压在脊上的脊瓦、檐沟、雪。返回脊高。"""
    X0, X1, Y0, Y1, ym = x0 - ox, x1 + ox, y0 - ov, y1 + ov, (y0 + y1) / 2
    c, zr = 1 / math.hypot(1, tan), z + (ym - y0 + ov) * tan
    run = ym - Y0
    for i, (o, u, d) in enumerate((((X0, Y0, z), (1, 0, 0), (0, 1, 0)), ((X1, Y1, z), (-1, 0, 0), (0, -1, 0)))):
        up, o3, u3, s_ = unit(A3(*d) + A3(0, 0, tan)), A3(*o), A3(*u), (1 if i == 0 else -1)
        corr_roof(a, o3 - up * .04, u, up, X1 - X0, run / c + .04, col, **kw)
        dn = [0, 0, .10]
        q = [o3 - dn, o3 + u3 * (X1 - X0) - dn, o3 + u3 * (X1 - X0) + up * run / c - dn, o3 + up * run / c - dn]
        a.put(K.Piece(np.array(q), [(3, 2, 1, 0)], None, np.array([(0, run / c), (X1 - X0, run / c), (X1 - X0, 0), (0, 0)])), "board" if raft else "paint", under, 0, occ=.6)
        a.beam(o3 + [0, 0, -.085], o3 + u3 * (X1 - X0) + [0, 0, -.085], .045, .18, trim, "wood" if raft else "sheet", segs=max(3, int((X1 - X0) / 3)))
        for x in (.0, X1 - X0):
            p = o3 + u3 * x
            a.beam(p + [0, 0, -.045], p + up * run / c + [0, 0, -.045], .05, .21, trim, "wood" if raft else "sheet", up=np.cross(u3, up), segs=2)
        if raft:
            rafters(a, X0 + .14, X1 - .14, o3[1] + s_ * .03, (y0 if i == 0 else y1) + s_ * .02, z - .130 + .03 * tan, (ov - .01) * tan, .05, .055, raft, trim)
        if gut:
            gutter(a, o3 + [0, -s_ * .085, -.05], o3 + u3 * (X1 - X0) + [0, -s_ * .085, -.05], gut, .065)
            a.sn.ice(o3 + [0, -s_ * .07, -.08], o3 + u3 * (X1 - X0) + [0, -s_ * .07, -.08], int((X1 - X0) * 1.6), .34)
    for s in SIDES:                                                                                          # 脊盖：两片坡板加一道圆棱
        for j in range(max(2, int((X1 - X0) / 2.4))):
            m = max(2, int((X1 - X0) / 2.4))
            u0, u1 = X0 - .03 + (X1 - X0 + .06) * j / m, X0 - .03 + (X1 - X0 + .06) * (j + 1) / m + .03
            P = [(u0, ym + s * .22, zr - .22 * tan + .062), (u1, ym + s * .22, zr - .22 * tan + .062), (u1, ym, zr + .075 + .004 * (j % 2)), (u0, ym, zr + .075 + .004 * (j % 2))]
            a.put(T.slab(P if s < 0 else P[::-1], .012), "sheet", col, .05)
    a.tube([(X0 - .03, ym, zr + .075), ((X0 + X1) / 2, ym, zr + .078), (X1 + .03, ym, zr + .075)], .038, col, "sheet", 6)
    a.sn.lump(gable_h(Y0, Y1, z, tan, ym), X0, X1, Y0, Y1, 11 if X1 - X0 > 8 else 6, 10 if Y1 - Y0 > 8 else 6, snow, base=.055, r=.24, over=.11, droop=.05)
    return zr


def shutter_door(a, x, w, h, z=.1, col="#C3CCC8", d=.16, num="1", n=17):
    """卷帘门：弧面的帘片、两侧导轨、上面的卷筒箱、底梁拉手和锁、刷上去的大号码，几处撞瘪的印子。"""
    r = a.rng
    zs = np.linspace(z + .10, z + h, n + 1)
    V, F, k, we = [], [], [], []
    dent = [(r.uniform(x + .4, x + w - .4), r.uniform(z + .3, z + 1.3), r.uniform(.25, .45)) for _ in range(2)]
    xs = np.linspace(x, x + w, 6)
    for i in range(n):
        b, c = len(V), r.normal(1, .02)
        for y, q in ((d, zs[i]), (d - .028, zs[i] + (zs[i + 1] - zs[i]) * .35), (d - .028, zs[i] + (zs[i + 1] - zs[i]) * .72), (d, zs[i + 1])):
            V += [(u, y + sum(.05 * math.exp(-((u - e[0]) ** 2 + (q - e[1]) ** 2) / e[2] ** 2 * 3) for e in dent), q) for u in xs]
        k += [c * .66] * 6 + [c * 1.0] * 6 + [c * 1.05] * 6 + [c * .74] * 6
        F += [(b + g * 6 + u, b + g * 6 + u + 1, b + g * 6 + 7 + u, b + g * 6 + 6 + u) for g in range(3) for u in range(5)]
        we += [0] * 5 + [.25] * 5 + [0] * 5
    p = K.Piece(np.array(V), F, we).box_uv(r)
    p.uv = p.uv * [.32, 1]
    a.put(p, "paint", col, 0, k=np.array(k), occ=.4, smooth=True)
    V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h)]
    a.put(K.Piece(V, [(1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "sheet", "#8E8B82", 0, k=np.full(8, .7))
    a.B(x + .02, x + w - .02, d - .05, d, z, z + .11, "#8E9A9C", "sheet", .01)
    a.b(x + w / 2 - .14, x + w / 2 + .14, d - .075, d - .05, z + .03, z + .07, "#4A4C4D", "paint", "k", j=0)
    a.B(x - .12, x + w + .12, -.26, 0, z + h, z + h + .40, "#8FA3A5", "sheet", .03)
    a.b(x - .10, x + w + .10, -.268, -.25, z + h + .06, z + h + .09, "#6E8285", "sheet", "k", j=0)
    a.sn.flat(x - .12, x + w + .12, -.26, -.0, z + h + .40, .08)
    for u in (x - .10, x):
        u = u if u < x else x + w
        a.B(u, u + .10, -.055, .02, z, z + h, "#7E8E90", "sheet", .008)
        a.b(u - .02, u + .12, -.10, .02, z - .1, z + .55, "#E3B24C", "sheet", "k", j=0)
        for q in range(3):
            a.b(u - .021, u + .121, -.101, -.09, z - .05 + q * .2, z + .05 + q * .2, "#46474A", "sheet", "ktb", j=0)
    stencil(a, num, x + w / 2 - .5, z + 1.55, 1.35, d - .031)                                                # 喷漆的号码


def stencil(a, text, x, z, h, y, col="#4E6470", w=.13):
    """直接刷在门上的大字：一笔一条平片，笔头略斜，漆有薄有厚。"""
    for i, ch in enumerate(text):
        for s_ in T.GLYPH[ch]:
            P = np.array([(x + i * h + u * h, z + v * h) for u, v in s_])
            d = unit(np.diff(P, axis=0))
            for p, q, e in zip(P[:-1], P[1:], d):
                n, t = np.array([-e[1], e[0]]) * h * w / 2, e * h * w * .42
                Q = [p - t - n, q + t - n, q + t + n, p - t + n]
                Q = Q if np.linalg.det([Q[1] - Q[0], Q[2] - Q[0]]) > 0 else Q[::-1]
                a.put(K.Piece([(u, y, v) for u, v in Q], [(0, 1, 2, 3)]).box_uv(a.rng), "paint", col, .05, occ=.3)


def bollard(a, x, y, h=.92):
    """黄黑防撞柱，漆磨掉一块。"""
    for i in range(5):
        a.turn([(.080, i * h / 5), (.080, (i + 1) * h / 5)], x, y, 0, ("#E3B24C", "#46474A")[i % 2], "sheet", 9)
    a.turn([(.080, h), (.058, h + .04), (.001, h + .05)], x, y, 0, "#E3B24C", "sheet", 9)
    a.B(x - .14, x + .14, y - .14, y + .14, -.05, .03, CONC, "stone", .01)
    a.sn.cap(x, y, h + .02, .078, .08, 8)


def pallet(a, x, y, z, yaw=0.0, w=1.1, d=1.0, col="#B08E64"):
    with a.at((x, y, z), yaw):
        for i in range(6):
            q = -d / 2 + d * i / 6
            a.b(-w / 2, w / 2, q + .012, q + d / 6 - .012, .105, .125, col, "wood", "b", j=.08, wear=.3)
        for u in (-w / 2 + .05, 0, w / 2 - .05):
            a.b(u - .045, u + .045, -d / 2, d / 2, .02, .105, mixc(col, (.88, .86, .84)), "wood", "bt", j=.05)


def drum(a, x, y, z=0.0, col="#4F7F9A", lid=True):
    """油桶：两道滚筋、磨花的漆、桶口。"""
    a.turn([(.285, .0), (.290, .02), (.280, .04), (.280, .28), (.296, .30), (.280, .32), (.280, .56), (.296, .58), (.280, .60), (.285, .88), (.270, .872), (.001, .868)], x, y, z, col, "sheet", 11)
    if lid:
        a.turn([(.035, .87), (.035, .89), (.001, .892)], x + .15, y - .10, z, "#C9CBC6", "paint", 7)
    a.sn.cap(x, y, z + .885, .275, .11, 12)


def box_(a, x, y, z, w, d, h, yaw=0.0, col="#B99A6C", tape=True):
    """纸箱：封口胶带、贴的单子、塌下去的一角。"""
    with a.at((x, y, z), yaw):
        a.b(-w / 2, w / 2, -d / 2, d / 2, 0, h, col, "cloth", "b", j=.05, wear=.25)
        if tape:
            a.b(-.03, .03, -d / 2 - .002, d / 2 + .002, h - .12, h + .002, "#D9C08E", "paint", "bk", j=0)
            a.b(w * .12, w * .38, -d / 2 - .003, -d / 2, h * .30, h * .62, "#F1EEE2", "paint", "k", j=0)


def sign_(a, x, z, w=.5, h=.36):
    """安全告示：绿底白杠。"""
    a.b(x - w / 2, x + w / 2, -.055, -.040, z, z + h, "#F1EFE4", "paint", "k", j=0)
    a.b(x - w / 2 + .03, x + w / 2 - .03, -.058, -.055, z + h * .56, z + h - .03, "#4E8A6A", "paint", "k", j=0)
    a.b(x - .035, x + .035, -.060, -.058, z + h * .60, z + h - .05, "#F1EFE4", "paint", "k", j=0)
    a.b(x - .09, x + .09, -.060, -.058, z + h * .72, z + h * .82, "#F1EFE4", "paint", "k", j=0)
    for i in range(2):
        a.b(x - w * .36, x + w * (.30 - .16 * i), -.058, -.055, z + .05 + i * .07, z + .075 + i * .07, "#6E6C64", "paint", "k", j=0)


def Depot(a, d, c):
    """仓库：真波纹的米黄铁皮墙，换过几张、补过几块，两扇编号卷帘门，长雨棚，低坡铁皮顶带通风球；门边码着托盘、纸箱、油桶。"""
    x0, x1, y0, y1, z, tan, ov = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov"))
    S_, top, r = T.sides(x0, x1, y0, y1), z + ov * tan - .15, a.rng
    footing(a, x0, x1, y0, y1, .45, "#ABA79D", .08, vents=False)
    a.b(x0 + 1.5, x0 + 13.6, y0 - .10, y0 - .079, 0, .46, "#8E8B82", "stone", "kb")
    F1 = [(1.8, .10, 4.6, 4.1), (8.0, .10, 4.6, 4.1), (14.6, .48, .95, 2.05), (16.4, 1.3, 2.4, 1.15)]
    for k in "FRBL":
        L_ = S_[k][2]
        hi = [(q, 4.35, 1.7, .75) for q in (np.arange(1.6, L_ - 2, 3.4) if k != "F" else (14.6, 17.0))]
        H_ = (F1 if k == "F" else []) + hi
        with a.at(*S_[k][:2]):
            tp = (lambda x: top + min(x, L_ - x) * tan) if k in "RL" else None
            corr(a, L_, .1 if k == "F" else .40, top, c["wall"], [(h[0], h[1], h[2], h[3]) for h in H_])
            if tp:
                corr(a, L_, top, top + L_ / 2 * tan, c["wall"], (), top=tp, step=9, rust=0)
            for h in hi:
                win(a, *h, lite=1, cell=("office", "blind", "office", "sky")[int(r.integers(4))], frame="#B4B2A8", sheen_=bool(r.random() < .5))
                a.b(h[0] - .08, h[0] + h[2] + .08, -.085, 0, h[1] + h[3] + .05, h[1] + h[3] + .08, "#B4B2A8", "sheet", "k")
            for _ in range(2 if k != "F" else 1):                                                                # 打的补丁
                x, q, w, hh = r.uniform(.5, L_ - 2), r.uniform(.8, 2.9), r.uniform(.8, 1.5), r.uniform(.6, 1.2)
                if not any(h[0] - w < x < h[0] + h[2] and h[1] - hh < q < h[1] + h[3] for h in H_):
                    x = round(x / .45) * .45
                    corr(a, x + w, q, q + hh, mixc(c["wall"], (A3(.80, .92, 1.0), A3(1.0, .80, .66), A3(1.08, 1.06, 1.0))[int(r.integers(3))]), (), y=-.012, x0=x, step=9, rust=.2)
                    for u in (x, x + w):
                        for v in (q + .06, q + hh - .06):
                            a.b(u - .012, u + .012, -.058, -.02, v - .012, v + .012, "#7E7468", "paint", "k", j=0)
            for u, v in cutrow([(0, L_)], H_, 2.60, 2.62):                                                      # 腰上的横压条
                a.extr([(0, 2.66), (-.060, 2.645), (-.060, 2.585), (0, 2.57)], u, v, "sheet", "#D9CDAE", [.2, .8, .3, 0], segs=max(1, int((v - u) / 4)))
            for u, v in cutrow([(0, L_)], H_, .45, .5):
                a.extr([(0, .60), (-.055, .575), (-.058, .43), (0, .42)], u, v, "sheet", "#B9AE94", [.3, .9, .5, 0], segs=max(1, int((v - u) / 4)))
            if k in "RL":
                a.B(L_ / 2 - .55, L_ / 2 + .55, -.10, 0, top + .12, top + .72, "#9AA5A5", "sheet", .015)
                for i in range(6):
                    a.extr([(-.10, top + .19 + i * .085), (-.135, top + .165 + i * .085), (-.128, top + .15 + i * .085), (-.10, top + .175 + i * .085)], L_ / 2 - .47, L_ / 2 + .47, "sheet", "#7E8A8B", [.7, .3, 0, 0], caps=False)
            weeds(a, .3 if k != "F" else 13.4, L_ - .3, -.14, 22 if k == "B" else 11, .24)
            for _ in range(int(L_ / 4) if k != "F" else 1):
                moss(a, r.uniform(.3 if k != "F" else 13.6, L_ - .3), .02, .6, .12, 5)
    corner(a, x0, x1, y0, y1, .42, top, "#D2C6A6", .16, "sheet", .05)
    with a.at(*S_["F"][:2]):
        shutter_door(a, *F1[0][:1], F1[0][2], F1[0][3], num="1")
        shutter_door(a, *F1[1][:1], F1[1][2], F1[1][3], num="2")
        panel_door(a, 14.6, z=.48, col="#7F9698", glass="frost", frame="#9AA5A5", mat="sheet")
        win(a, *F1[3], cell="office", lit=True, frame="#C9C7BF", hood="#8FA3A5", item=[("plant", .2), ("books", .75)], grille=1)
        # 雨棚：波纹板、檩条、斜撑
        with a.at((1.4, -1.6, 4.80)):
            corr_roof(a, (0, 0, .02), (1, 0, 0), (0, 1.6, .25), 11.6, math.hypot(1.6, .25), c["roof"], .40, .040, rows=1, patches=1)
        a.b(1.4, 13.0, -1.62, -1.56, 4.68, 4.80, "#A9B4B5", "sheet", "", wear=.6)
        a.put(T.poly([(1.4, -1.6, 4.76), (1.4, 0, 5.01), (13.0, 0, 5.01), (13.0, -1.6, 4.76)]), "paint", "#C9CBC2", 0, occ=.6)
        for v, q in ((-1.1, 4.80), (-.5, 4.90)):
            a.beam((1.42, v, q), (12.98, v, q), .05, .08, STEEL_, "sheet", segs=2)
        for u in (1.5, 5.4, 9.1, 12.9):
            a.bar((u, -1.5, 4.74), (u, 0, 4.98), .07, .10, STEEL_, "sheet", wear=.5)
            a.bar((u, -1.4, 4.72), (u, 0, 4.18), .05, None, STEEL_, "sheet")
        a.sn.lump(lambda x, y: 4.83 + (y + 1.6) * .156, 1.4, 13.0, -1.6, 0, 9, 1, .12, base=.03, r=.18, over=.05)
        a.sn.ice((1.4, -1.6, 4.70), (13.0, -1.6, 4.70), 24, .30)
        for u in (4.1, 10.3):                                                                                     # 投光灯
            a.bar((u, 0, 4.52), (u, -.42, 4.62), .03, None, IRON, "paint")
            a.turn([(.05, .0), (.13, .10), (.135, .12), (.12, .12)], u, -.44, 4.60, "#6E7A7C", "sheet", 9, rot=(pi * .82, 0, 0))
            a.put(K.Piece(np.array([(u + .115 * cos(t), -.44 - .075 + .02 * sin(t), 4.51 + .10 * sin(t)) for t in np.arange(8) * TAU / 8]), [tuple(range(8))]), "lamp", "#FFFFFF", 0)
        a.B(14.3, 15.9, -.9, 0, -.2, .42, "#B5B0A4", "stone", .02)
        paving(a, 14.3, 15.9, -.9, -.02, .44, 3, 2, "#BDB8AC")
        a.B(14.5, 15.7, -1.3, -.9, -.2, .22, "#BDB8AC", "stone", .02)
        a.tube([(15.85, -.85, .42), (15.85, -.85, 1.32), (15.85, -.05, 1.32)], .022, "#E3B24C", "paint", 6)
        a.bar((15.85, -.85, .88), (15.85, -.05, .88), .018, None, "#E3B24C", "paint")
        for u in (1.45, 6.75, 7.65, 12.95):
            bollard(a, u, -.55)
        sign_(a, 13.75, 1.75)
        a.rbox(13.42, 13.98, -.24, -.03, .75, 1.45, .015, "#C0432F", "paint", 1, .01)                                 # 消火栓箱
        a.b(13.50, 13.90, -.246, -.238, 1.02, 1.36, "#D9D5C8", "paint", "k", j=0)
        a.B(16.05, 16.33, -.16, -.03, 1.55, 2.05, "#C6C4BA", "paint", .008)                                          # 配电盘和线管
        pole(a, 16.19, 2.05, top - .1, -.07)
        lamp(a, 15.90, 2.30, -.035, "tube")
        # 门边的货：托盘、纸箱、油桶、木箱
        pallet(a, 17.35, -.80, 0, .04)
        for i, (u, v, q, w, dd, hh, yaw) in enumerate(((17.05, -.95, .125, .52, .44, .42, .05), (17.62, -.92, .125, .50, .46, .38, -.06), (17.10, -.52, .125, .50, .38, .50, .02), (17.62, -.50, .125, .48, .38, .46, .04), (17.12, -.90, .545, .46, .40, .34, .12), (17.58, -.72, .585, .44, .42, .30, -.15))):
            box_(a, u, v, q, w, dd, hh, yaw, ("#B99A6C", "#C4A678", "#AE8F62")[i % 3])
        T.crate(a, 18.45, -.62, 0, .72, .60, .50, None, "#A5845C", .12)
        T.crate(a, 18.42, -.60, .50, .60, .50, .42, None, "#BB9A70", -.10)
        a.tube([(18.42 + .16 * cos(t), -.60 + .16 * sin(t), .95 + .012 * t) for t in np.linspace(0, 11, 26)], .020, "#C9B07A", "cloth", 4)                # 一盘麻绳
        drum(a, 19.35, -.52, 0, "#4F7F9A")
    for i in range(5):                                                                                            # 侧墙边一摞空托盘
        pallet(a, x1 + .85, 1.6, .13 * i, pi / 2 + r.normal(0, .05), 1.1, 1.0, ("#B08E64", "#A5845C", "#9A7B5A", "#B4936C", "#A98A66")[i])
    drum(a, x1 + .55, 3.1, 0, "#B5673E")
    drum(a, x1 + .60, 3.75, 0, "#4F7F9A")
    zr = metal_gable(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], "#A9B4B5", "#D9D3C2", pitch=.60, depth=.080, sheet=1.8, rows=2, patches=3)
    for x in (-5.5, 0.0, 5.5):                                                                                      # 屋脊通风球：一瓣瓣的叶片
        a.turn([(.30, -.15), (.29, .24), (.32, .30)], x, 0, zr, "#A9B0AD", "sheet", 12)
        k = np.tile(np.tile([1.12, .74], 8), 5)
        a.turn([(.33, .30), (.47, .40), (.50, .54), (.40, .70), (.10, .80)], x, 0, zr, "#C3C9C6", "paint", 16, k=k)
        a.turn([(.12, .795), (.10, .82), (.001, .83)], x, 0, zr, "#A9B0AD", "paint", 10)
        a.sn.cap(x, 0, zr + .62, .44, .10, 14, dome=.13)
    for x, y in ((x0 + .3, y0), (x0 + 7.4, y0), (x1 - .3, y0), (x0 + .3, y1), (x1 - .3, y1)):
        s = -1 if y < 0 else 1
        spout(a, (x, y + s * (ov + .085), z - .05), (x, y + s * .10), .06, "#B9B3A0", .050, out=(0, s))
    ac(a, x1 + .33, -3.0, 0, pi / 2, pipe_=1.9)
    ac(a, x1 + .33, -1.8, 0, pi / 2, pipe_=1.9)
    with a.at(*S_["R"][:2]):
        ladder(a, (9.4, -.18, .9), (9.4, -.18, top + 1.1), .44)
        for q in np.arange(2.6, top, .75):                                                                        # 护笼
            a.tube([(9.4 + .24 * cos(t) * 1.25, -.18 - .62 * sin(t), q) for t in np.linspace(0, pi, 7)], .012, "#B9BDBA", "paint", 4, caps=False)
        for t in np.linspace(.25, pi - .25, 4):
            a.bar((9.4 + .30 * cos(t), -.18 - .62 * sin(t), 2.6), (9.4 + .30 * cos(t), -.18 - .62 * sin(t), 5.6), .012, .03, "#B9BDBA", "paint", up=(0, 1, 0), caps=False)
        a.B(5.6, 6.4, -.10, 0, 2.95, 3.75, "#9AA5A5", "sheet", .015)                                                 # 排风扇
        a.disc("fan", (6.0, -.115, 3.35), .34, 16)
        ring(a, 5.66, 3.01, .68, .68, [(.03, -.10), (.03, -.20), (.0, -.20), (.0, -.11)], "#8E9A9C", "sheet", [.2, .8, .1])
        streak(a, 6.0, 2.94, .5, 1.2, (.66, .60, .52), -.05)
        gasmeter(a, 1.0, .7)
    with a.at(*S_["L"][:2]):
        a.tube([(3.1, -.55, .08), (4.0, -.42, .08), (6.8, -.50, .08)], .055, "#C9CBC6", "paint", 7)                  # 靠墙放的管子、板子
        a.tube([(3.4, -.66, .08), (6.9, -.68, .08)], .055, "#B9BDBA", "paint", 7)
        a.tube([(3.3, -.60, .18), (6.7, -.62, .18)], .055, "#C3C7C3", "paint", 7)
        for i in range(3):
            a.beam((8.2 + i * .34, -.55 + .03 * i, .02), (8.35 + i * .34, -.06, 2.2 + .15 * i), .24, .03, ("#B08E64", "#9A7B5A", "#C4A678")[i], "wood", up=(0, -1, 0))
        drain(a, .3, 11.7, -.36)


def barrow(a, x, y, yaw=0.0):
    """独轮车：绿漆铁斗、木把、一只胶轮，斗里一捆干草。"""
    with a.at((x, y, 0), yaw):
        t = np.arange(12) * TAU / 12
        a.turn([(.001, -.03), (.150, -.03), (.180, 0), (.150, .03), (.001, .03)], .62, 0, .18, "#46474A", "paint", 12, rot=(pi / 2, 0, 0))
        a.turn([(.001, -.036), (.10, -.035), (.10, .035), (.001, .036)], .62, 0, .18, "#C9B98A", "paint", 10, rot=(pi / 2, 0, 0))
        V = [(-.34, -.30, .62), (.42, -.24, .58), (.42, .24, .58), (-.34, .30, .62), (-.18, -.20, .30), (.26, -.16, .28), (.26, .16, .28), (-.18, .20, .30)]
        F = [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 7, 6, 5)]
        p = K.Piece(V, F + [f[::-1] for f in F], [.5] * 10).box_uv(a.rng)
        a.put(p, "sheet", "#6E9470", .02)
        for e in SIDES:
            a.tube([(.62, e * .07, .18), (.20, e * .20, .27), (-.42, e * .25, .40), (-.95, e * .27, .56)], .020, "#8E7352", "wood", 6)
            a.tube([(-.28, e * .22, .34), (-.34, e * .24, .0)], .016, "#6E7476", "paint", 5)
        T.bush(a, (.04, 0, .62), (.34, .22, .14), 34, ("#D9BC7A", "#C9A862", "#E3CC92"), .22, .004)


def daikon(a, x0, x1, y, z, n=9):
    """竹竿上晾的萝卜：一根根白萝卜带着缨子。"""
    a.tube([(x0, y, z), (x1, y, z)], .020, "#B99C6E", "wood", 6)
    for i in range(n):
        x, s = x0 + .12 + (x1 - x0 - .24) * i / (n - 1), a.rng.uniform(.85, 1.1)
        a.bar((x, y, z + .02), (x, y, z - .08), .012, None, "#C9B07A", "cloth", caps=False)
        for g in range(3):
            t = g * 2.1 + i
            P = [A3(x, y, z - .08), A3(x + .05 * cos(t), y + .05 * sin(t) - .01, z + .02), A3(x + .10 * cos(t), y + .09 * sin(t), z - .05), A3(x + .04 * cos(t + .8), y + .04 * sin(t + .8), z - .04)]
            a.put(K.Piece(P, [(0, 1, 2, 3)]), "plant", LEAF[(i + g) % 4], .05, sway=.006)
        a.turn([(.004, -.34 * s), (.018, -.26 * s), (.034, -.10 * s), (.038, -.02), (.020, .0)], x, y, z - .08, "#F1EDE0", "paint", 7, k=np.repeat([.92, .98, 1.03, 1.0, .9], 7), sway=.004)


def ivy(a, x0, z0, z1, w=.9, n=50, y=-.05):
    """爬墙藤：两根主藤，叶子贴着墙一片搭一片。"""
    r = a.rng
    for i in range(2):
        q = np.linspace(0, 1, 7)
        a.tube([(x0 + w * (.35 + .3 * i) + .12 * sin(t * 5 + i * 2), y, z0 + (z1 - z0) * t * (.95 - .2 * i)) for t in q], np.linspace(.016, .005, 7), "#6E5842", "wood", 4, caps=False)
    for i in range(n):
        t = r.random() ** .75
        c = A3(x0 + w * .5 + w * r.normal(0, .30) * (1.1 - .5 * t), y - r.uniform(.01, .07), z0 + (z1 - z0) * t)
        g, L = r.uniform(-1.0, 1.0), r.uniform(.06, .12)
        d, e = A3(sin(g), 0, -cos(g)), A3(cos(g), 0, sin(g))
        V = [c, c + L * (.40 * d - .58 * e) + [0, -.022, 0], c + L * 1.1 * d + [0, -.04, 0], c + L * (.40 * d + .58 * e) + [0, -.022, 0]]
        a.put(K.Piece(V, [(0, 1, 2, 3)]), "plant", ("#5E8A4C", "#6F9A55", "#86AE62", "#4F7844", "#B98A4A")[int(r.integers(5)) if r.random() < .4 else int(r.integers(4))], .06, sway=[.002, .008, .012, .008], k=[.75, 1, 1.05, 1], nrm=np.tile(unit(A3(.1 * g, -.75, .65)), (4, 1)))


def Barnlet(a, d, c):
    """农家小仓：风化立板墙，褪色青绿波纹顶上几块锈补片，推拉木门开着一道缝；旁边披棚里劈柴码得齐齐的，墙上挂着农具、草帽、干玉米，爬着藤。"""
    x0, x1, y0, y1, z, tan, ov = (d[k] for k in ("x0", "x1", "y0", "y1", "z", "tan", "ov"))
    S_, top, r = T.sides(x0, x1, y0, y1), z + ov * tan - .14, a.rng
    for x in (x0 + .12, 0, x1 - .12):
        for y in (y0 + .12, y1 - .12):
            a.put(K.stone(r, .42, .42, .36, n=2, corner=.4).move(x, y, .05), "stone", "#A19E94", .04)
    for y in (y0 + .02, y1 - .02):
        a.beam((x0, y, .20), (x1, y, .20), .13, .15, "#6E5642", segs=2)
    a.b(x0 + .13, x1 - .13, y0 + .13, y1 - .13, .18, top, "#5E4B3C", "wood", "tb")
    H_ = dict(F=[(1.25, .2, 1.6, 1.95)], R=[(1.2, 1.2, .9, .7)], L=[], B=[(1.7, 1.25, 1.0, .7)])
    for k in "FRLB":
        L_ = S_[k][2]
        with a.at(*S_[k][:2]):
            vboards(a, L_, .16, top + .02, c["wall"], H_[k], .19, vary=.13)
            for zz in (.24, top - .04):
                a.beam((0, -.040, zz), (L_, -.040, zz), .05, .13, c["low"], "wood", segs=2)
            for h in H_[k]:
                if k != "F":
                    win(a, *h, frame="#7C624C", panes=2, cell="sky", lit=k == "R", wood=True, item=("bottles", .4) if k == "R" else ("cactus", .3))
            if k in "RL":
                a.put(T.poly([(0, 0, top), (L_, 0, top), (L_ / 2, 0, top + L_ / 2 * tan)]), "wood", "#5E4B3C", 0)
                vboards(a, L_, top, top + 9, c["wall"], (), .19, vary=.13, top=lambda x: top + min(x, L_ - x) * tan - .01, batten=True)
                a.beam((L_ / 2, -.05, top + .1), (L_ / 2, -.05, top + L_ / 2 * tan - .10), .07, .10, c["low"], "wood", up=(0, 1, 0))
                for u in (L_ / 2 - .24, L_ / 2 + .10):
                    a.b(u, u + .14, -.052, -.030, top + .28, top + .62, "#2E2620", "wood", "k", j=0)
            weeds(a, .1, L_ - .1, -.10, 12, .24)
    for x in (x0 - .03, x1 + .03):
        for y in (y0 - .03, y1 + .03):
            s, t = (1 if x < 0 else -1), (1 if y < 0 else -1)
            a.beam((x + s * .05, y + t * .05, .12), (x + s * .05, y + t * .05, top), .13, .13, c["low"], "wood", up=(0, 1, 0), segs=2)
    with a.at(S_["F"][0], 0.0):                                                                                  # 推拉门
        a.seen += []
        for i in range(5):
            u = 1.05 + i * .35
            p = T.box(u + .004, u + .346, -.105 + r.normal(0, .003), -.065, .22 + r.uniform(0, .02), 2.12, "k", 0, r)
            ou = r.uniform(0, 3, 2)
            p.uv = np.array([(p.V[j][2] + ou[0], p.V[j][0] + ou[1]) for f in p.F for j in f])
            p.wear = np.array([.2, .5, 0, .6, .6][:len(p.F)])
            a.put(p, "board", mixc("#A07A54", r.normal(1, .09) * (1 + r.normal(0, .02, 3))), 0, k=np.where(p.V[:, 2] < 1, .82, 1.0))
        for zz in (.42, 1.92):
            a.beam((1.05, -.122, zz), (2.80, -.122, zz), .035, .13, "#7C5E44")
            for i in range(5):
                a.turn([(.016, 0), (.012, .010), (.001, .012)], 1.22 + i * .35, -.140, zz, IRON, "paint", 6, rot=(pi / 2, 0, 0))
        a.beam((1.12, -.122, .48), (2.72, -.122, 1.86), .035, .12, "#7C5E44")
        a.beam((.6, -.10, 2.20), (3.9, -.10, 2.20), .05, .09, "#6B6E6C", "sheet")
        for u in (1.3, 2.5):
            a.b(u - .032, u + .032, -.15, -.10, 2.0, 2.27, IRON, "sheet", "k")
            a.turn([(.001, -.012), (.055, -.012), (.055, .012), (.001, .012)], u, -.115, 2.27, IRON, "sheet", 9, rot=(pi / 2, 0, 0))
        a.tube([(2.62, -.125, .92), (2.62, -.175, .97), (2.62, -.175, 1.25), (2.62, -.125, 1.30)], .013, IRON, "paint", 5)
        a.b(2.88, 2.98, -.10, -.04, .98, 1.14, "#C9A256", "paint", "k", j=0)                                            # 挂锁
        # 锄头、竹耙、镰刀、草帽、灯笼、玉米
        a.tube([(.45, -.34, .03), (.50, -.07, 1.55)], .016, "#B08E64", "wood", 5)
        a.b(.36, .56, -.42, -.31, 0, .05, "#6B6E6C", "sheet", "", wear=.6)
        a.tube([(.80, -.32, .10), (.74, -.07, 1.65)], .015, "#A5845C", "wood", 5)
        for i in range(7):
            a.tube([(.80, -.32, .24), (.66 + i * .05, -.36, .08), (.66 + i * .05, -.32, .0)], .006, "#B99C6E", "wood", 3, caps=False)
        for i, (u, zz) in enumerate(((.22, 1.72), (.36, 1.80))):
            a.tube([(u, -.06, zz), (u, -.065, zz - .36)], .012, "#8E7352", "wood", 5)
            t = np.linspace(.2, 2.6, 6)
            a.tube([(u - .12 + .13 * cos(q), -.065, zz - .02 + .13 * sin(q)) for q in t], [.004, .008, .010, .010, .008, .002], "#A9ADAB", "paint", 4)
        hat(a, 3.42, 1.72, -.07)
        for i, kd in enumerate(("corn", "corn", "onion")):
            drying(a, (3.12, 3.34, 3.86)[i], -.30, 2.42, kd, 6)
        lamp(a, .92, 1.98, -.05)
        a.turn([(.15, 0), (.21, .10), (.23, .20), (.215, .20), (.14, .02)], 3.42, -.36, 0, "#B99658", "cloth", 12)                # 竹筐里的南瓜
        for i, (u, v, q) in enumerate(((3.34, -.40, .15), (3.50, -.34, .16), (3.43, -.28, .20))):
            k = np.tile([1.06, .86], 5)
            a.turn([(.02, -.06), (.085, -.03), (.095, .02), (.055, .06), (.012, .055)], u, v, q, ("#C97A34", "#6E8450", "#D98E3E")[i], "paint", 10, k=np.tile(k, 5))
        for i in range(2):                                                                                             # 米袋
            a.puff(4.02 + .06 * i, 4.44 + .06 * i, -.50, -.16, .02 + i * .24, .28 + i * .24, "#D9C9A6", n=2, corner=.42)
        T.crate(a, .28, -.62, 0, .62, .42, .26, None, "#A98660", .15)
        for i in range(5):
            a.orb(.10 + (i % 3) * .18, -.70 + (i // 3) * .17, .28, .088, .085, .075, ("#9CBB6C", "#A9C67A", "#86AE62")[i % 3], "cloth", 8, 5, .05)
    with a.at(*S_["L"][:2]):
        ivy(a, .35, .02, 2.75, 1.3, 90)
        daikon(a, 1.75, 3.25, -.30, 1.95)
        for u in (1.80, 3.20):
            a.bar((u, 0, 2.05), (u, -.34, 1.98), .035, None, c["low"], "wood")
        barrow(a, 2.55, -.85, pi + .2)
    with a.at(*S_["B"][:2]):
        ladder(a, (.35, -.42, .0), (.42, -.05, 2.35), .38, "#A98A66", "wood")
        a.turn([(.24, 0), (.29, .22), (.28, .46), (.24, .62), (.21, .62), (.21, .52), (.001, .50)], 3.45, -.42, 0, "#8E6E50", "wood", 13, k=np.tile(r.normal(1, .1, 13), 7), smooth=False)                                        # 接雨桶
        for q in (.12, .48):
            a.turn([(.283 if q > .3 else .272, q), (.291 if q > .3 else .280, q + .02), (.283 if q > .3 else .275, q + .04)], 3.45, -.42, 0, IRON, "paint", 13)
        a.put(T.disc((3.45, -.42, .55), .21, 12, "z"), "paint", "#7FB0BC", 0, occ=.2)
        broom(a, 2.95, -.34, 0, (.03, .28))
    zr = metal_gable(a, x0, x1, y0, y1, ov, d["ox"], z, tan, c["roof"], "#7C624C", "#8A6E54", None, .42, .11, pitch=.16, depth=.034, shape=WAVE, sheet=.82, rows=2, smooth=True, rust=.75, patches=2)
    for (u, v) in ((-1.4, -.9), (.6, -1.0), (1.5, .9), (-.5, 1.0)):                                                      # 压顶的石头
        a.put(K.stone(r, .24, .20, .13, n=2, corner=.4).move(u, v, zr - abs(v) * tan + .11), "stone", "#A19E94", .05)
    a.beam((x0 - .2, -1.0, zr - 1.0 * tan + .075), (x1 + .2, -1.0, zr - 1.0 * tan + .075), .07, .05, "#8A6E54", up=(0, -tan, 1), segs=2)
    sn = a.sn
    for s_, y in ((-1, y0 - ov - .05), (1, y1 + ov + .05)):                                                              # 檐口的冰柱、垂下来盖住波纹板口的雪唇
        sn.bar((x0 - d["ox"], y, z + .055), (x1 + d["ox"], y, z + .055), .17, .13, .38, drop=.055)
        sn.ice((x0 - d["ox"] + .1, y, z - .02), (x1 + d["ox"] - .1, y, z - .02), 26, .34)
    sn.bar((x0 - d["ox"] + .02, 0, zr + .10), (x1 + d["ox"] - .02, 0, zr + .10), .34, .12, .45, drop=.05)
    for (u, v) in ((-1.4, -.9), (.6, -1.0), (1.5, .9), (-.5, 1.0)):
        sn.cap(u, v, zr - abs(v) * tan + .19, .13, .07, 8)
    sn.cap(x1 + 1.75, y0 + .05, .45, .23, .13, 11)                                                          # 劈柴墩
    # 披棚与柴垛
    xs = x1 + 1.35
    for y in (y0 + .25, y1 - .25):
        post(a, xs - .1, y, 0, 1.70, .105, c["low"])
        a.bar((xs - .1, y + (.35 if y < 0 else -.35), 1.70), (xs - .1, y, 1.35), .05, None, c["low"], "wood")
    a.beam((xs - .1, y0 + .05, 1.74), (xs - .1, y1 - .05, 1.74), .09, .10, c["low"], segs=2)
    W, S2 = y1 - y0 + .2, 1.62 * math.hypot(1, .32)
    corr_roof(a, (xs + .15, y0 - .1, 1.80), (0, 1, 0), (-1, 0, .32), W, S2, "#A98A72", .16, .034, WAVE, .72, 1, True, .9, 1)
    a.put(T.poly([(xs + .15, y0 - .1, 1.75), (x1 - .1, y0 - .1, 2.25), (x1 - .1, y1 + .1, 2.25), (xs + .15, y1 + .1, 1.75)]), "board", "#7C624C", 0)
    for y in np.linspace(y0 + .1, y1 - .1, 5):
        a.bar((xs + .12, y, 1.72), (x1, y, 2.18), .05, .06, c["low"], "wood", j=.06)
    a.b(xs + .13, xs + .17, y0 - .1, y1 + .1, 1.70, 1.80, c["low"], "wood", "", wear=.5)
    for y in (y0 - .10, y1 + .10):
        a.beam((xs + .16, y, 1.775), (x1 - .02, y, 2.31), .035, .15, c["low"], "wood")
    a.sn.lump(lambda x, y: 1.83 + (xs + .15 - x) * .32, x1 + .02, xs + .15, y0 - .1, y1 + .1, 1, 5, .11, base=.03, r=.16, over=.05)
    a.sn.ice((xs + .17, y0, 1.72), (xs + .17, y1, 1.72), 9, .22)
    with a.at((x1, y0, 0), pi / 2):
        log_pile(a, .42, 2.95, -1.16, -.20, 1.32, .115, roof=False)
        a.put(K.lathe([(.24, 0), (.26, .04), (.25, .40), (.235, .43), (.001, .43)], 10, r, .03).move(.05, -1.75, 0), "wood", "#7C6147", .04)                # 劈柴墩和斧头
        a.disc("bark", (.05, -1.75, .432), .235, 10, "z")
        a.tube([(.10, -1.78, .50), (.42, -1.70, .98)], .017, "#B08E64", "wood", 5)
        a.put(K.Piece([(.02, -1.80, .43), (.02, -1.76, .43), (.14, -1.80, .60), (.14, -1.76, .60), (.20, -1.79, .50), (.20, -1.77, .50), (.08, -1.80, .36), (.08, -1.76, .36)], [(0, 2, 4, 6)[::-1], (1, 3, 5, 7), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0)], [.2, .2, .8, .3, .3, .8]).box_uv(), "sheet", "#8E9694", 0)
        for i in range(7):                                                                                                 # 劈开散落的几块
            u, v, t = r.uniform(-.35, .5), -1.75 + r.uniform(-.45, .45), r.uniform(0, 3)
            if abs(u - .05) + abs(v + 1.75) > .42:
                with a.at((u, v, .05), t):
                    a.put(K.Piece([(-.16, -.05, 0), (.16, -.05, 0), (.16, .05, 0), (-.16, .05, 0), (-.16, .0, .08), (.16, .0, .08)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]).box_uv(r), "wood", "#C9A272", .08)
    T.bush(a, (x0 - .35, y0 + .5, .25), (.35, .40, .30), 34, LEAF, .16, .02)
    T.bush(a, (x0 - .30, y1 - .4, .22), (.30, .35, .26), 28, LEAF, .15, .02, "#E9B64A")


HOUSES = [HouseA, HouseB, HouseC, HouseD, Flat5, Flat8, Depot, Barnlet]


# ============================================================================ 入口
def looks(n):
    """照现有版的随机顺序把整栋空跑一遍，记下每扇窗的样子、夜里亮不亮；门窗位置留着和精细版核对。"""
    seen, orig = {}, (T.window, T.door, T.lattice_door)

    def key(a, x, w, z):
        R_, t = a.st[-1]
        return tuple(np.round(R_ @ A3(x + w / 2, 0, z) + t, 1) + 0.0)

    def window(a, x, z, w, h, cell=None, lit=None, **k):
        q = np.random.Generator(type(a.rng.bit_generator)())
        q.bit_generator.state = a.rng.bit_generator.state
        c = cell or T.DAY[int(q.integers(len(T.DAY)))]
        seen[key(a, x, w, z)] = (c, bool(q.random() < .55) if lit is None else bool(lit), round(w, 2), round(h, 2))
        return orig[0](a, x, z, w, h, cell, lit, **k)

    def door(a, x, w=.95, h=2.10, z=0.0, **k):
        seen[key(a, x, w, z)] = ("frost", k.get("lit", True), w, h)
        return orig[1](a, x, w, h, z, **k)

    def lat(a, x, w, h, z=0.0, *p, **k):
        seen[key(a, x, w, z)] = ("slats", k.get("lit", True), w, h)
        return orig[2](a, x, w, h, z, *p, **k)
    T.window, T.door, T.lattice_door = window, door, lat
    try:
        getattr(T, n)(T.Asm(n, T.SEED[n]), T.DIM[n], T.PAL[n])
    finally:
        T.window, T.door, T.lattice_door = orig
    return seen


def build(coll, only=None):
    for fn in HOUSES:
        n = fn.__name__
        if only and n not in only:
            continue
        look = looks(n)
        a, at_, w = Asm(n, 800 + T.SEED[n], look), T.PLACE[n], T.house_warp(n)
        a.seen = []
        fn(a, T.DIM[n], T.PAL[n])
        miss = [k for k in look if min(math.dist(k, q) for q in a.seen) > .16]
        if miss:
            print("  %s 门窗对不上：%s" % (n, miss), flush=True)
        ob = a.done(coll, at_, w, sharp=66)
        a.sn.done(coll, at_, w, occ=.5, sharp=90)
        lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
        print("  %-8s 三角 %5d  雪 %4d  门窗 %d  占地 %.1f × %.1f × 高 %.1f  材质 %s" % (n, a.tris, a.sn.tris, len(a.seen), *(hi - lo), [m.name[13:] for m in ob.data.materials]), flush=True)


def fresh():
    for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M8_House_", "MAT_M8_Snow"))]:
        bpy.data.materials.remove(m)
    T.M = Mats()


def main():
    only = [q for q in os.environ.get("M8_ONLY", "").split(",") if q]
    for n in [q for q in K.argv() if not q.startswith("-")] or ["jtown_hd"]:
        K.stage(floor=None)
        fresh()
        coll = K.ensure_coll("AST_M8_" + n)
        print("【%s】" % n, flush=True)
        build(coll, only)
        if not only:
            X.export(n, coll)


if __name__ == "__main__":
    main()
