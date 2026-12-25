"""《风过青湾》M13 富士山北麓两处景点：过山车乐园 yuen（青湾ゆうえんち）、湖畔花园 oishi（大石公園），各带远景 _far。

    B=/Applications/Blender.app/Contents/MacOS/Blender
    $B -b --factory-startup --python-exit-code 1 --python scripts/m13_park.py -- yuen        # 或 yuen_far / oishi / oishi_far
调试：PARK_ONLY=COASTER,CAR 只建这几件（不导出）；PARK_SHOT=<目录> 出检查图；PARK_VIEWS=名字,名字 只出这几张；M4_REPAINT=TEX_M13_Park_Sign 重画图集。

坐标：1 单位 = 1 米，Z 朝上，场地原点在正中地面。两块场地的富士山都在 −Y 方向。园名、招牌、游乐设施名全是原创；大石公園、河口湖自然生活館是公共设施名。

—— 查到的 ——
FUJIYAMA：最高 79 m、落差 70 m、最大 65°、全长 2045 m、130 km/h、3 分 36 秒、1996 年开、TOGO 造
    https://en.wikipedia.org/wiki/Fujiyama_(roller_coaster)  https://coaster.cloud/en/attractions/53c8511d-fujiyama  https://rcdb.com/4961.htm
大观览车：高 50 m，一圈 11–12 分钟   https://www.yamanashi-kankou.jp/special/fujiq_2021summer.html
大石公園：湖边花街道全长 350 m、薰衣草约 3000 株、普通车位 40 个   https://www.yamanashi-kankou.jp/kankou/spot/p_8334.html
—— 看照片得来的（Wikimedia Commons，只看形制和颜色）——
File:Fujiyama_1.jpg、Fujiyama_3.jpg、Fujiyama_rollercoaster_2005-05.JPG、Fujiyama_2008_(2765653784).jpg：
    轨道是白的、枕木深，照片里支架是深灰褐色（本场景按要求改成浅色钢架）；每个支架两条腿，每条腿是一对细管加斜撑，越往下越岔开；提升段约 33°，坡顶带一小段弯再下冲，接一个五十来米高的大倾斜弯；
    站台在二层，白色波纹顶、深蓝封檐、朱红柱子伸出屋面。
File:FujiQ_Highland_MainGate.JPG、Fujikyu-view-kanransya.jpg：大门的拱形横梁与三头路灯、旋转木马的十边亭（只取格局，图案全换）。
File:170505_Kawaguchiko_Natural_Living_Center_…01–05s3.jpg：土黄墙、缓坡屋顶、正中一座深褐色上收下张的钟塔当门厅，塔上白色圆点钟面和一串蓝莓；左侧黑色钢廊架露台；前面一座石头堆的圆丘。
File:Kawaguchiko,_Part_III_-_Kawaguchiko6783.jpg：湖边步道是灰米色砖，边上矮灯柱。
—— 推测或压缩的 ——
过山车按 190×140 m 的场地压缩：最高 70 m、全长约 740 m，线形是自己排的；观览车 36 个吊舱、旋转木马和茶杯的尺寸、自然生活館的尺寸（按照片里的人和门量：塔高约 12 m、正面宽约 24 m）、花のナイアガラ的层数和长宽。

—— 物体约定 ——
会动：COASTER（path、lift、station、brake、speed）＋CAR；WHEEL（绕 Y）＋GONDOLA；CUPS、CAROUSEL（绕 Z）。它们的支架叫 STAND_/HOUSE_ 开头，不能用 WHEEL_/CUPS_ 开头，网页端按名字前缀认会动件。
铺出来的：BED_<类> 的 at 是 [[x,y,z,yaw,缩放,原型号],…]，原型是 CLUMP_<类>_<号>。大石公園四季各一套；乐园的 BED_park 是路灯、长椅、绿篱段、花境段、灌木、围栏、垃圾桶、阳伞。
网页只画正面：PARK_DIFF=1 会把剔除背面前后不一样的地方标红，存成 *_diff.png。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m8_yard", S + "/m8_yard.py")
Y = importlib.util.module_from_spec(spec)
sys.modules["m8_yard"] = Y
spec.loader.exec_module(Y)
R7, T, K, X, PG = Y.R7, Y.T, Y.K, Y.X, Y.PG
SH = PG.SH

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
UP, SIDES, WHITE = A3(0, 0, 1), (-1, 1), "#FFFFFF"
SHOT, ONLY = os.environ.get("PARK_SHOT", ""), [q for q in os.environ.get("PARK_ONLY", "").split(",") if q]
fill, ln, dot, write, at = R7.fill, R7.ln, R7.dot, R7.write, R7.at
lin, pick = Y.lin, Y.pick
PRE = "TEX_M13_Park_"

# 颜色。支架按总控的要求用浅色钢架；实物照片里是深灰褐（约 #665D60），想换回去只改 TOWER 一处
RAIL, TIE, TOWER = "#F4F1E8", "#8B8884", "#CBC6BB"
CORAL, NAVY, TEAL, CREAM, SUN, BUTTER = "#D9584A", "#2F4C80", "#3E8E93", "#F3EAD6", "#F0B54A", "#F6DE9A"
STEEL, CONC, DARK, SOIL = "#B4B9BA", "#C2BEB3", "#4A4B4E", "#7E6048"

# ============================================================================ 字：一笔笔的笔画
W3 = T._W3
T.GLYPH.update({
    "ゆ": [[(.24, .84), (.17, .56), (.18, .26), (.30, .42), (.46, .70), (.68, .74), (.86, .56), (.82, .32), (.66, .20), (.48, .26)], [(.55, .96), (.60, .62), (.56, .28), (.40, .04)]],
    "え": [[(.40, .96), (.62, .88)], [(.20, .66), (.74, .68), (.18, .08)], [(.38, .34), (.52, .36), (.56, .12), (.66, .06), (.90, .10)]],
    "ち": [[(.12, .80), (.80, .82)], [(.44, .97), (.28, .44)], [(.28, .44), (.52, .60), (.76, .54), (.82, .34), (.66, .14), (.34, .05)]],
    "き": [[(.18, .80), (.78, .86)], [(.16, .60), (.82, .66)], [(.40, .98), (.68, .42)], [(.28, .32), (.34, .12), (.72, .07)]],
    "っ": [[(.20, .42), (.56, .52), (.76, .38), (.70, .16), (.44, .06)]],
    "ぷ": [[(.42, .95), (.54, .84)], [(.50, .74), (.40, .56), (.56, .34), (.50, .12), (.32, .10)], [(.24, .44), (.08, .18)], [(.70, .46), (.88, .20)], [(.86, .98), (.76, .90), (.84, .80), (.95, .88), (.86, .98)]],
    "み": [[(.24, .84), (.54, .86), (.30, .24), (.14, .22), (.16, .40), (.50, .40), (.92, .26)], [(.76, .62), (.72, .30), (.52, .04)]],
    "や": [[(.08, .56), (.58, .76), (.86, .64), (.78, .44), (.54, .40)], [(.44, .96), (.54, .82)], [(.24, .90), (.48, .04)]],
    "げ": [[(.20, .92), (.14, .50), (.20, .10)], [(.38, .66), (.84, .68)], [(.64, .92), (.64, .40), (.46, .06)], [(.80, .98), (.86, .88)], [(.92, 1.0), (.98, .90)]],
    "ま": [[(.16, .80), (.84, .80)], [(.20, .59), (.80, .59)], [(.52, .97), (.52, .20), (.38, .08), (.24, .17), (.36, .28), (.56, .22), (.84, .07)]],
    "た": [[(.10, .76), (.58, .80)], [(.36, .97), (.14, .08)], [(.52, .54), (.88, .54)], [(.50, .24), (.60, .08), (.92, .08)]],
    "ね": [[(.28, .96), (.28, .04)], [(.08, .72), (.42, .74), (.08, .24)], [(.30, .50), (.56, .76), (.80, .70), (.88, .44), (.82, .16), (.62, .08), (.54, .20), (.72, .28), (.97, .08)]],
    "の": [[(.52, .80), (.42, .26), (.22, .12), (.10, .38), (.28, .76), (.62, .88), (.92, .58), (.84, .22), (.54, .06)]],
    "入": [[(.34, .94), (.52, .90), (.46, .56), (.08, .06)], [(.50, .66), (.66, .32), (.94, .06)]],
    "出": [[(.50, .98), (.50, .08)], [(.18, .82), (.18, .54), (.82, .54), (.82, .82)], [(.10, .40), (.10, .08), (.90, .08), (.90, .40)]],
    "小": [[(.50, .96), (.50, .06), (.38, .12)], [(.26, .66), (.08, .28)], [(.74, .66), (.92, .28)]],
    "波": W3 + [[(.40, .80), (.40, .42), (.30, .06)], [(.40, .80), (.94, .80), (.88, .64)], [(.66, .98), (.66, .52)], [(.46, .52), (.84, .52), (.68, .22), (.42, .04)], [(.52, .38), (.72, .16), (.96, .04)]],
    "木": [[(.08, .68), (.92, .68)], [(.50, .96), (.50, .04)], [(.48, .66), (.30, .34), (.06, .16)], [(.52, .66), (.70, .34), (.94, .16)]],
    "馬": [[(.22, .94), (.22, .40)], [(.22, .94), (.82, .94)], [(.22, .76), (.76, .76)], [(.22, .58), (.76, .58)], [(.52, .94), (.52, .40)], [(.22, .40), (.90, .40), (.86, .04), (.74, .10)], [(.14, .26), (.08, .08)], [(.32, .26), (.34, .12)], [(.48, .26), (.52, .13)], [(.64, .26), (.70, .15)]],
    "風": [[(.18, .90), (.17, .40), (.05, .04)], [(.18, .91), (.83, .91), (.83, .36), (.89, .08), (.98, .22)], [(.36, .76), (.66, .80)], [(.33, .62), (.33, .38), (.67, .38), (.67, .62), (.33, .62)], [(.50, .78), (.50, .14)], [(.28, .14), (.70, .19)], [(.64, .29), (.74, .10)]],
    "口": [[(.16, .82), (.16, .10), (.84, .10), (.84, .82), (.16, .82)]],
    "河": W3 + [[(.34, .88), (.97, .88)], [(.84, .88), (.84, .06), (.72, .12)], [(.42, .64), (.42, .32), (.66, .32), (.66, .64), (.42, .64)]],
    "湖": W3 + [[(.36, .72), (.64, .72)], [(.50, .96), (.50, .50)], [(.38, .46), (.38, .12), (.62, .12), (.62, .46), (.38, .46)], [(.72, .92), (.72, .30), (.66, .04)], [(.72, .92), (.95, .92), (.95, .06), (.86, .10)], [(.72, .66), (.95, .66)], [(.72, .42), (.95, .42)]],
    "大": [[(.06, .64), (.94, .64)], [(.50, .96), (.46, .50), (.08, .06)], [(.52, .60), (.70, .28), (.95, .06)]],
    "石": [[(.08, .88), (.92, .88)], [(.44, .88), (.30, .56), (.06, .30)], [(.34, .50), (.34, .08), (.80, .08), (.80, .50), (.34, .50)]],
    "公": [[(.36, .92), (.24, .66), (.06, .48)], [(.62, .92), (.76, .66), (.94, .48)], [(.50, .54), (.26, .12), (.76, .16)], [(.64, .34), (.82, .06)]],
    "園": [[(.12, .94), (.12, .04), (.88, .04), (.88, .94), (.12, .94)], [(.30, .82), (.70, .82)], [(.50, .90), (.50, .70)], [(.22, .70), (.78, .70)], [(.36, .60), (.36, .46), (.64, .46), (.64, .60), (.36, .60)], [(.48, .46), (.22, .22)], [(.40, .34), (.40, .12), (.52, .18)], [(.50, .42), (.78, .12)], [(.72, .36), (.58, .26)]],
    "自": [[(.50, .99), (.42, .86)], [(.22, .84), (.22, .04), (.78, .04), (.78, .84), (.22, .84)], [(.22, .58), (.78, .58)], [(.22, .31), (.78, .31)]],
    "然": [[(.24, .97), (.06, .64)], [(.22, .86), (.46, .86), (.32, .54), (.06, .34)], [(.22, .72), (.36, .64)], [(.52, .72), (.94, .72)], [(.72, .96), (.70, .60), (.50, .34)], [(.74, .66), (.94, .36)], [(.84, .92), (.90, .82)], [(.14, .22), (.08, .04)], [(.36, .22), (.38, .07)], [(.58, .22), (.62, .07)], [(.80, .22), (.92, .04)]],
    "生": [[(.28, .92), (.12, .62)], [(.22, .74), (.88, .74)], [(.50, .97), (.50, .06)], [(.20, .42), (.82, .42)], [(.06, .06), (.94, .06)]],
    "活": W3 + [[(.86, .94), (.46, .84)], [(.34, .64), (.97, .64)], [(.66, .88), (.66, .42)], [(.44, .40), (.44, .06), (.88, .06), (.88, .40), (.44, .40)]],
    "館": [[(.24, .97), (.04, .70)], [(.24, .97), (.44, .76)], [(.12, .68), (.36, .68), (.36, .40), (.12, .40)], [(.12, .54), (.36, .54)], [(.12, .68), (.12, .06), (.28, .16)], [(.26, .32), (.42, .08)], [(.74, .99), (.74, .88)], [(.52, .72), (.52, .86), (.97, .86), (.97, .72)], [(.60, .70), (.60, .04)], [(.60, .70), (.90, .70), (.90, .46), (.60, .46)], [(.60, .32), (.92, .32), (.92, .04), (.60, .04)]],
    "ア": [[(.10, .86), (.88, .86), (.72, .62), (.58, .52)], [(.50, .72), (.44, .36), (.20, .06)]], "イ": [[(.82, .94), (.50, .62), (.10, .40)], [(.54, .64), (.54, .04)]],
    "ス": [[(.16, .84), (.78, .84), (.54, .42), (.10, .08)], [(.54, .42), (.90, .08)]], "ー": [[(.10, .50), (.90, .50)]],
    "ナ": [[(.08, .66), (.92, .66)], [(.52, .94), (.50, .46), (.22, .06)]], "ラ": [[(.22, .88), (.78, .88)], [(.12, .62), (.86, .62), (.74, .30), (.34, .04)]],
    "ガ": [[(.08, .68), (.74, .68), (.68, .10), (.54, .14)], [(.40, .94), (.36, .46), (.08, .08)], [(.80, .98), (.86, .88)], [(.92, 1.0), (.98, .90)]],
    "ブ": [[(.12, .80), (.76, .80), (.66, .44), (.28, .06)], [(.80, .98), (.86, .88)], [(.92, 1.0), (.98, .90)]], "ル": [[(.30, .86), (.28, .42), (.08, .08)], [(.56, .92), (.56, .10), (.74, .20), (.94, .46)]],
    "ベ": [[(.06, .40), (.34, .70), (.94, .20)], [(.70, .84), (.76, .74)], [(.82, .88), (.88, .78)]], "リ": [[(.28, .88), (.28, .36)], [(.72, .92), (.72, .42), (.42, .04)]],
})
SOFT = set("ゆうえんちきっぷみやげのまたね")                                              # 平假名的笔画要圆


# ============================================================================ 贴图
def tex_brick():
    """铺地砖：一格 2.4 m = 12 × 24 块（0.2 × 0.1 m）错缝。每块自己一个深浅，缝压得浅，远看是一片暖灰。"""
    def paint():
        p = K.Painter(PRE + "Brick", 1024, 2.4, "#B4AC9D", seed=1301)
        r = np.random.default_rng(3)
        i, j = [q.ravel() for q in np.meshgrid(np.arange(12), np.arange(24))]
        x, y = i * .2 + .1 * (j % 2) + .1, j * .1 + .05
        tone = np.array([K.srgb(c) for c in ("#CFC8B9", "#C8C0B1", "#D5CEC0", "#C3BDB0", "#CEC4B2", "#D0CBC0")])[r.integers(0, 6, len(x))]
        xy = np.stack([x, y], 1)
        for k, q in ((1.0, 0), (1.03, .012), (.98, -.012)):
            p.strokes(len(x), (.176, .186), (.034, .044) if q else (.080, .086), rgb=np.clip(tone * k, 0, 1), xy=xy + [0, 2 * q], ang=(0, .012), brush="flat", grain=.05, jit=.012, brk=(.25, .8))
        p.strokes(150, (.05, .13), (.012, .026), ["#D9D3C6", "#BDB6A8"], ang=(0, .3), brush="dry", grain=.05, brk=(.2, .8))
        p.strokes(40, (.3, .8), (.12, .3), ["#C6BFB0", "#CFC9BB"], ang=(.4, .8), brush="wash", alpha=.35, brk=(.35, .65))
        p.strokes(40, (.02, .05), (.010, .022), ["#A9A793", "#B0A996"], ang=(0, 1.5), brush="dab", brk=(.1, .4))
        return p.render()
    return K.tex(PRE + "Brick", paint)


def tex_steel():
    """刷漆钢管：一格 1.2 m（绕管）× 2.4 m（顺管，v 朝上）。长笔顺着管子刷，晒褪的淡斑；每 2.4 m 一道法兰接缝：两道暗线、一圈螺栓，锈从螺栓往下淌。底色近中性，漆色由顶点色乘。"""
    def paint():
        p = K.Painter(PRE + "Paintsteel", (512, 1024), (1.2, 2.4), "#D6D1C7", seed=1321)
        r, up = np.random.default_rng(6), pi / 2
        t = ["#DCD8CE", "#D6D1C7", "#CDC8BE", "#D9D3C6", "#D0CDC6"]
        p.strokes(60, (.8, 1.9), (.12, .30), t, ang=(up, .05), brush="wash", alpha=.9, brk=(.25, .75))
        p.strokes(200, (.35, 1.1), (.040, .110), t, ang=(up, .018), brush="flat", grain=.035, jit=.008, brk=(.25, .75))
        p.strokes(70, (.25, .8), (.010, .026), ["#E9E6DE", "#E4E0D6"], ang=(up, .02), brush="dry", grain=.05, brk=(.7, 1))
        p.strokes(26, (.2, .7), (.008, .018), ["#C6C1B6", "#C9C3B7"], ang=(up, .02), brush="dry", grain=.04, brk=(.2, .45))
        p.strokes(16, (.20, .50), (.12, .26), ["#E3E1DC", "#DFDCD4"], ang=(up, .4), brush="wash", alpha=.55, brk=(.5, .8))           # 褪色发白
        p.strokes(12, (.12, .34), (.06, .16), ["#C3B49C", "#C9BAA2"], ang=(up, .3), brush="wash", alpha=.45, brk=(.2, .5))          # 旧污
        x = np.arange(12) * .1 + .05
        for y, w, c in ((.0, .150, "#C9C4B9"), (.071, .012, "#9A9488"), (-.071, .014, "#8E887C"), (.062, .008, "#ECE9E1"), (.0, .010, "#8A8478")):       # 法兰
            p.strokes(4, (.34, .36), (w * .96, w * 1.04), [c], xy=np.stack([np.arange(4) * .3 + .15, np.full(4, y % 2.4)], 1), ang=(0, .003), brush="flat", grain=.05, jit=.01, brk=(.2, .5))
        for y in (.036, -.036):
            q = np.stack([x, np.full(12, y % 2.4)], 1)
            p.strokes(12, (.034, .038), (.034, .038), ["#7F796E"], xy=q - [0, .004], brush="dab", jit=.03, brk=(.0, .2))
            p.strokes(12, (.026, .028), (.026, .028), ["#D2CDC3"], xy=q + [0, .003], brush="dab", jit=.03, brk=(.6, .9))
        rust = ["#B98C68", "#A97A56", "#C29B77", "#9C6E4C"]
        for k in r.choice(12, 5, replace=False):                                    # 从接缝往下淌的锈
            L = r.uniform(.12, .55)
            p.strokes(3, (L * .7, L), (.010, .024), rust, xy=[(x[k] + d, (2.4 - .085 - L * .45) % 2.4) for d in r.normal(0, .010, 3)], ang=(up, .012), brush="leaf", flip=False, grain=.06, brk=(.1, .45))
            p.strokes(1, (.05, .08), (.03, .05), rust, xy=[(x[k], 2.4 - .06)], ang=(up, .3), brush="dab", brk=(.1, .4))
        for _ in range(5):                                                         # 零星磕掉漆的地方
            c = r.uniform(0, 1, 2) * [1.2, 2.0] + [0, .2]
            p.strokes(2, (.03, .07), (.018, .034), rust, xy=[c, c + r.normal(0, .015, 2)], ang=(up, .8), brush="dab", brk=(.1, .4))
            p.strokes(1, (.08, .24), (.008, .015), rust, xy=[c - [0, .09]], ang=(up, .02), brush="leaf", flip=False, brk=(.2, .5))
        return p.render()
    return K.tex(PRE + "Paintsteel", paint)


CELLS, SIGN = {}, {}


def cell(name, w, h):
    def deco(fn):
        CELLS[name] = (w, h, fn)
        return fn
    return deco


def pack_cells():
    """按高度排好塞进 4 × 4 的画布。"""
    x, y, row = .02, .02, 0.0
    for n, (w, h, _) in sorted(CELLS.items(), key=lambda q: (-q[1][1], q[0])):
        if x + w > 3.98:
            x, y, row = .02, y + row + .03, 0.0
        SIGN[n] = (x, y, x + w, y + h)
        x, row = x + w + .03, max(row, h)
        assert y + h <= 4.0, "图集放不下：" + n


def board(name, text, w, h, bg, ink, size, extra=None, vert=False):
    """一块字牌：底色、一圈细边、字居中；extra 再画图案。"""
    @cell(name, w, h)
    def _(p, r, x0, y0, x1, y1):
        fill(p, x0, y0, x1, y1, bg, n=max(3, int(h * 14)), over=1.02)
        for q in (y0 + .025, y1 - .025):
            ln(p, x0 + .03, q, x1 - .03, q, .010, ink)
        for q in (x0 + .025, x1 - .025):
            ln(p, q, y0 + .03, q, y1 - .03, .010, ink)
        L = (len(text) - 1) * size * 1.14 + size
        if vert:
            write(p, r, text, (x0 + x1) / 2 - size / 2, y1 - .07 - size, size, ink, 1.12, vert=True, w=.13)
        else:
            off = extra[1] if extra else 0.0
            write(p, r, text, (x0 + x1) / 2 - L / 2 + off, (y0 + y1) / 2 - size / 2, size, ink, 1.14, w=.13)
        if extra:
            extra[0](p, r, x0, y0, x1, y1)


def waves(p, x0, x1, y, h, cols, n=8, rows=2):
    """一排浪头：小圆弧叠起来，青湾的标记。"""
    for j in range(rows):
        for i in range(n):
            cx = x0 + (x1 - x0) * (i + .5 + .5 * (j % 2)) / n
            if cx > x1 - (x1 - x0) / n * .4:
                continue
            for k, c in enumerate(cols):
                rr = h * (1 - .30 * k)
                for t in np.linspace(.35, pi - .35, 6):
                    at(p, [(cx + rr * cos(t), y - j * h * .55 + rr * sin(t) * .9)], rr * .62, h * .20, c, t + pi / 2, "leaf", da=0.0)


def cone_ice(p, x, y, h, cream="#8C7CC0", hi="#B5A8DC"):
    """一支蓝莓软冰淇淋：格子筒，三层往上收的奶油。"""
    for k in range(5):
        at(p, [(x, y + h * (.04 + .075 * k))], h * (.07 + .055 * k), h * .10, ["#D9A860", "#E2B670"][k % 2], 0, da=0.0)
    for k, w in enumerate((.42, .36, .28, .18, .09)):
        at(p, [(x + .012 * h * (-1) ** k, y + h * (.44 + .105 * k))], h * w, h * .135, cream, .10 * (-1) ** k, "dab", da=0.0)
        at(p, [(x - h * w * .16, y + h * (.465 + .105 * k))], h * w * .52, h * .040, hi, .12, "leaf", da=0.0)


def bowl(p, x, y, d, col, steam):
    for k in range(6):
        at(p, [(x, y - k * d * .075)], d * (1 - .10 * k - .02 * k * k), d * .10, col, 0, da=0.0)
    at(p, [(x, y - d * .47)], d * .42, d * .07, col, 0, da=0.0)
    for dx in (-.2, 0, .2):
        at(p, [(x + dx * d, y + d * .32)], d * .42, d * .07, steam, pi / 2 + .2, "line", da=.05)


board("tenpu", "天風", 1.10, .44, [NAVY, "#2A4675", "#35548B"], BUTTER, .30)
board("sazanami", "小波", .86, .32, ["#4F9FC4", "#4797BD", "#59A8CB"], "#FFF9EA", .21)
board("kogetsu", "湖月", .86, .32, ["#3C4F7C", "#364872"], BUTTER, .21)
board("hanacha", "花茶", .86, .32, ["#E08E93", "#DA858B"], "#FFF7EC", .21)
board("mokuba", "木馬", .86, .32, ["#B4634A", "#AB5B43"], "#FBEBC4", .21)
board("kippu", "きっぷ", .90, .28, [CORAL, "#D05043"], "#FFF7EC", .19)
board("iriguchi", "入口", .56, .24, [TEAL, "#388589"], "#FFF9EA", .17)
board("deguchi", "出口", .56, .24, ["#8C8A7E", "#85836F"], "#FFF9EA", .17)
board("shokudo", "食堂", 1.24, .34, ["#F3E7CB", "#EEE0C0"], "#A8452F", .24, (lambda p, r, x0, y0, x1, y1: bowl(p, x0 + .22, y0 + .20, .20, "#B5523C", "#C98F6E"), .12))
board("miyage", "みやげ", 1.24, .34, ["#4C8D78", "#458571"], "#FFF6DF", .24, (lambda p, r, x0, y0, x1, y1: [dot(p, x0 + .17, y0 + .17, .15, SUN), dot(p, x0 + .17, y0 + .17, .08, "#E7705A")], .10))
board("aisu", "アイス", 1.24, .34, ["#7766AC", "#7060A5"], "#FFF6E8", .24, (lambda p, r, x0, y0, x1, y1: cone_ice(p, x0 + .17, y0 + .03, .28, "#F1E9F6", "#FFFFFF"), .10))
board("ooishi", "大石公園", 1.40, .34, ["#6B4E3C", "#634736", "#735543"], "#F6ECD6", .24)
board("naiagara", "花のナイアガラ", 1.70, .30, ["#F6EFDF", "#F1E8D3"], "#B24A6A", .18)


@cell("nobori", .30, 1.10)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#5B4B97", "#54458E", "#6353A0"], n=5, horiz=False, over=1.02)
    write(p, r, "アイス", x0 + .055, y1 - .27, .19, "#FFF6E8", 1.10, vert=True, w=.14)
    cone_ice(p, (x0 + x1) / 2, y0 + .05, .36)


@cell("v_park", .30, 1.10)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, [CORAL, "#D25145", "#E06354"], n=5, horiz=False, over=1.02)
    write(p, r, "天風", x0 + .055, y1 - .27, .19, "#FFF6E8", 1.10, vert=True, w=.14)
    pts = [(x0 + .02, y0 + .12), (x0 + .10, y0 + .44), (x0 + .16, y0 + .16), (x0 + .22, y0 + .30), (x0 + .28, y0 + .12)]
    for u, v in zip(pts[:-1], pts[1:]):
        ln(p, *u, *v, .026, "#FFF6E8", "leaf")


def _coaster(p, x0, y0, w, h, col, post):
    q = np.linspace(0, 1, 26)
    z = np.interp(q, (0, .30, .36, .52, .64, .76, .86, 1), (.05, .92, .95, .12, .58, .14, .36, .10))
    for u, v in zip(q[1::2], z[1::2]):
        ln(p, x0 + u * w, y0, x0 + u * w, y0 + v * h, .008, post)
    for i in range(25):
        ln(p, x0 + q[i] * w, y0 + z[i] * h, x0 + q[i + 1] * w, y0 + z[i + 1] * h, .018, col)


@cell("map", 1.30, .86)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#BCD49A", "#C5DBA4", "#B2CC90"], n=9, over=1.02)
    path = [(.62, .04, .62, .34), (.30, .34, .98, .34), (.62, .34, .62, .66), (.16, .52, .62, .52), (.30, .16, .30, .52), (.30, .16, .62, .16)]
    for a, b, c, d in path:
        ln(p, x0 + a, y0 + b, x0 + c, y0 + d, .055, "#EFE4C9")
    dot(p, x0 + .62, y0 + .34, .17, "#EFE4C9")
    dot(p, x0 + .62, y0 + .34, .09, "#E7A2A8")
    _coaster(p, x0 + .80, y0 + .30, .46, .40, "#FBF8EC", "#8A7F80")
    R7.ring(p, x0 + .26, y0 + .68, .085, .105, "#FFFFFF")
    for t in np.arange(10) * TAU / 10:
        dot(p, x0 + .26 + .095 * cos(t), y0 + .68 + .095 * sin(t), .028, ["#E7705A", "#F0B54A", "#5FA7B8"][int(t * 3) % 3])
    for q, c in (((.44, .60), "#B4634A"), ((.80, .22), "#E08E93"), ((.16, .28), "#4F9FC4"), ((.46, .24), "#4C8D78"), ((.76, .10), "#7766AC")):
        dot(p, x0 + q[0], y0 + q[1], .085, c)
        dot(p, x0 + q[0], y0 + q[1], .040, "#FFF6E8")
    r2 = np.stack([r.uniform(x0 + .04, x1 - .04, 40), r.uniform(y0 + .04, y1 - .08, 40)], 1)
    at(p, r2, .040, .034, ["#7FA95A", "#8DB765"], 0, "dab", da=1.0)
    fill(p, x0, y1 - .10, x1, y1, [CORAL], n=2, over=1.0)
    write(p, r, "青湾", x0 + .05, y1 - .085, .070, "#FFF6E8")
    waves(p, x0 + .3, x1 - .05, y1 - .085, .05, ["#FFF6E8", "#F4C9A8"], 10, 1)


@cell("poster_a", .50, .70)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0 + .2, x1, y1, ["#F3C98C", "#EFB987", "#F6D7A0"], n=6, over=1.02)
    dot(p, x0 + .36, y1 - .20, .16, "#E7705A")
    R7.fuji(p, r, x0 + .24, y0 + .24, .46, .22, "#6F86A8", "#FBF6EA", n=16)
    fill(p, x0, y0, x1, y0 + .24, ["#4F7FA3", "#5A8AAD"], n=4, over=1.02)
    _coaster(p, x0 + .03, y0 + .06, .44, .42, "#FFF9EA", "#54516A")
    write(p, r, "天風", x0 + .06, y1 - .16, .11, NAVY, w=.14)


@cell("poster_b", .50, .70)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#46568A", "#3D4C7E", "#526298"], n=8, over=1.02)
    R7.ring(p, x0 + .25, y0 + .32, .15, .17, "#FFF2C8")
    for t in np.arange(12) * TAU / 12:
        ln(p, x0 + .25, y0 + .32, x0 + .25 + .15 * cos(t), y0 + .32 + .15 * sin(t), .006, "#BFC7E6")
        dot(p, x0 + .25 + .16 * cos(t), y0 + .32 + .16 * sin(t), .040, ["#E7705A", "#F0B54A", "#7CC0C4", "#E9A6B0"][int(round(t * 12 / TAU)) % 4])
    dot(p, x0 + .40, y1 - .12, .09, "#FBEBB8")
    write(p, r, "湖月", x0 + .05, y1 - .16, .11, "#FBEBB8", w=.14)
    fill(p, x0, y0, x1, y0 + .10, ["#2F3C66"], n=2, over=1.02)


@cell("menu", .46, .56)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#3E4A46", "#394541"], n=5, over=1.02)
    at(p, [((x0 + x1) / 2, y1 - .07)], .30, .034, "#F1E9D2", 0)
    for k in range(6):
        at(p, [(x0 + .17, y1 - .16 - k * .066)], .20 - .03 * (k % 3), .018, ["#EFE6CF", "#E8C978", "#D9DDCF"][k % 3], 0, "line")
        at(p, [(x1 - .09, y1 - .16 - k * .066)], .07, .018, "#E9A08A", 0, "line")


@cell("shelf", 1.10, .50)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#E9D9B6", "#E2D0AA"], n=5, over=1.02)
    for lv in range(3):
        yy = y0 + .035 + lv * .155
        m = 17
        xs = x0 + .05 + np.arange(m) * .0625
        for q in range(m):
            c = ["#C9583F", "#E3B24C", "#5C8F86", "#F6EFDF", "#7E9C5A", "#D98CA0", "#54788C"][(q * 3 + lv * 2) % 7]
            at(p, [(xs[q], yy + .055)], .085 + .02 * ((q + lv) % 3), .046, c, pi / 2, "dab" if (q + lv) % 4 == 0 else "flat", da=.02)
            at(p, [(xs[q], yy + .060)], .030, .036, "#FBF6EA", 0, da=0.0)
        at(p, [((x0 + x1) / 2, yy)], x1 - x0 - .02, .020, "#8A6A4E", 0, da=0.0)


@cell("clock", .50, .50)
def _(p, r, x0, y0, x1, y1):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    fill(p, x0, y0, x1, y1, ["#FBF6EA", "#F6F0E1"], n=5, over=1.02)
    R7.ring(p, cx, cy, .215, .235, NAVY)
    for k in range(12):
        t = k * TAU / 12
        ln(p, cx + .165 * cos(t), cy + .165 * sin(t), cx + .200 * cos(t), cy + .200 * sin(t), .018 if k % 3 == 0 else .010, NAVY)


@cell("scene_a", .44, .60)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0 + .2, x1, y1, ["#A9D3DE", "#B8DDE4"], n=5, over=1.02)
    R7.fuji(p, r, (x0 + x1) / 2, y0 + .24, .42, .20, "#6E90B4", "#FBF6EA", n=14)
    fill(p, x0, y0, x1, y0 + .24, ["#7FB45E", "#8CBF69"], n=4, over=1.02)
    at(p, np.stack([r.uniform(x0 + .03, x1 - .03, 30), r.uniform(y0 + .02, y0 + .2, 30)], 1), .034, .028, ["#F4C3CE", "#F8DDE3", "#F3E08A"], 0, "dab", da=1.0)


@cell("scene_b", .44, .60)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0 + .2, x1, y1, ["#F3D29C", "#F0C48E", "#EFB58A"], n=5, over=1.02)
    dot(p, x0 + .30, y0 + .40, .10, "#E7705A")
    fill(p, x0, y0, x1, y0 + .26, ["#5E9FBE", "#6BAAC6"], n=4, over=1.02)
    waves(p, x0 + .02, x1 - .02, y0 + .14, .06, ["#FBF6EA", "#9CCBDD"], 5, 3)


@cell("lakemap", 1.20, .76)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#A9C98A", "#B4D294", "#9FC080"], n=8, over=1.02)
    for x, y, a, b in ((.40, .40, .56, .20), (.74, .46, .44, .20), (.94, .38, .24, .14)):
        dot(p, x0 + x, y0 + y, a, "#6FB0CE", b / a)
    dot(p, x0 + .60, y0 + .36, .07, "#7FA95A")
    R7.fuji(p, r, x0 + .60, y0 + .03, .60, .20, "#7B93B0", "#FBF6EA", n=12)
    dot(p, x0 + .56, y0 + .57, .050, CORAL)
    dot(p, x0 + .56, y0 + .57, .022, "#FFF6E8")
    fill(p, x0, y1 - .11, x1, y1, ["#4C7A56"], n=2, over=1.0)
    write(p, r, "河口湖", x0 + .05, y1 - .095, .080, "#FFF6E8")


@cell("parking", .30, .30)
def _(p, r, x0, y0, x1, y1):
    fill(p, x0, y0, x1, y1, ["#2E62A8", "#295A9D"], n=4, over=1.02)
    ln(p, x0 + .10, y0 + .05, x0 + .10, y0 + .25, .040, "#F6F4EC")
    for q in (.25, .15):
        ln(p, x0 + .10, y0 + q, x0 + .19, y0 + q, .036, "#F6F4EC")
    ln(p, x0 + .205, y0 + .165, x0 + .205, y0 + .235, .036, "#F6F4EC")


pack_cells()


def tex_sign():
    def paint():
        p = K.Painter(PRE + "Sign", 2048, 4.0, "#D9D2C2", tile=False, seed=1311)
        fill(p, 0, 0, 4, 4, ["#D9D2C2", "#D2CBBA"], n=16, over=1.05, dens=.2)
        for i, (n, (w, h, fn)) in enumerate(CELLS.items()):
            fn(p, np.random.default_rng(40 + i), *SIGN[n])
        return p.render()
    return K.tex(PRE + "Sign", paint)


# ---------------------------------------------------------------------------- 花叶图集：一穗穗、一枝枝画好，用小片贴出来
# 资产包的贴图是 jpg，没有透明通道，所以把形状写进破边图：画过的地方 0.5–1，空白 0；材质里按破边图剔除（见 Mats.flora）
FCELL, FPOS = {}, {}


def fcell(name, w, h):
    def deco(fn):
        FCELL[name] = (w, h, fn)
        return fn
    return deco


INK = (.68, 1.0)


def st(p, xy, L, W, cols, ang, brush="leaf", brk=INK, jit=.03, grain=.08):
    """一批定点定向的笔：落点 (n,2)、长宽、颜色、角度都可以逐笔给。"""
    xy = np.asarray(xy, float).reshape(-1, 2)
    n = len(xy)
    if not n:
        return
    L, W, ang = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (L, W, ang))
    pal = np.array([K.srgb(c) for c in ([cols] if isinstance(cols, str) else cols)])
    c = pal[p.rng.integers(0, len(pal), n)] if len(pal) != n else pal
    kinds = np.array(T.K.BRUSHES[brush])
    p.sets.append(dict(xy=xy, th=ang.copy(), L=L.copy(), W=W.copy(), c=K.to_lin(np.clip(c * p.rng.normal(1, jit, (n, 1)), 0, 1)), b=p.rng.uniform(*brk, n), k=kinds[p.rng.integers(0, len(kinds), n)], g=np.full(n, grain), a=np.ones(n)))


def tip(base, L, ang):
    """叶形笔的落点：给根部、长度、朝向，算出笔的中心。"""
    base, L, ang = np.asarray(base, float).reshape(-1, 2), np.asarray(L, float), np.asarray(ang, float)
    return base + np.stack([np.cos(ang) * L / 2, np.sin(ang) * L / 2], -1)


def lav_spike(k, stagger, whorls):
    @fcell("lav_%d" % k, .20, .50)
    def _(p, r, x, y, w, h):
        cx = x + w / 2
        st(p, [(cx, y + h * .30)], h * .62, .016, "#8FA37C", pi / 2, "flat")
        for j in range(whorls):                                                    # 自下而上一圈圈小花苞，上圈压着下圈
            q = j / (whorls - 1)
            zy = y + h * (.20 + .70 * q ** .92) - (.045 if j == 0 else 0)
            m = 5 if q < .8 else 3
            half = w * .36 * math.sin(pi * (.22 + .70 * q)) ** .8
            u = np.linspace(-1, 1, m) + (stagger * .12 if j % 2 else -stagger * .12)
            a_ = pi / 2 - u * .95 + r.normal(0, .06, m)
            b = np.stack([cx + u * half * .42, np.full(m, zy) - np.abs(u) * .012], 1)
            LL = .070 * (1.05 - .35 * q) * r.uniform(.9, 1.12, m)
            st(p, tip(b, LL * 1.08, a_), LL * 1.12, .036, ["#5D4B96", "#66549F", "#554489"], a_)               # 花萼：深
            st(p, tip(b + [0, .008], LL * .82, a_), LL * .80, .026, ["#9684D6", "#A591E0", "#8C79CC"], a_)     # 花瓣：亮
            o = r.choice(m, max(1, m // 2), replace=False)
            e = tip(b, LL * 2.0, a_)[o]
            st(p, e, .017, .014, ["#CDBDF2", "#DDD0F8", "#BFADEC"], a_[o], "dab")
        st(p, [(cx, y + h * .945)], .05, .024, ["#7E6BC0"], pi / 2)


for _k, (_s, _w) in enumerate(((1, 8), (-1, 7), (.5, 9))):
    lav_spike(_k, _s, _w)


@fcell("lav_stem", .07, .56)
def _(p, r, x, y, w, h):
    cx = x + w / 2
    st(p, [(cx, y + h * .5)], h * 1.0, .020, "#8CA078", pi / 2, "flat")
    st(p, [(cx - .004, y + h * .5)], h * .96, .007, "#B4C49C", pi / 2, "flat")
    for q, s in ((.16, 1), (.20, -1), (.42, 1), (.46, -1)):
        a_ = pi / 2 - s * .32
        st(p, tip([(cx, y + h * q)], .10, a_), .10, .015, ["#93A985", "#A3B892"], a_)


@fcell("lav_leaf", .44, .56)
def _(p, r, x, y, w, h):
    cx, n = x + w / 2, 17
    u = np.linspace(-1, 1, n) + r.normal(0, .05, n)
    o = r.permutation(n)
    a_ = pi / 2 - u * .62
    LL = h * r.uniform(.62, .93, n) * (1 - .12 * np.abs(u))
    b = np.stack([cx + u * .035, np.full(n, y + .01)], 1)
    st(p, tip(b, LL, a_)[o], LL[o], .034, ["#7F9674", "#8EA583", "#728A6A", "#9BB18E"], a_[o])
    st(p, tip(b + [.003, 0], LL * .86, a_)[o], LL[o] * .82, .007, ["#B9CBA9", "#5F7759"], a_[o], "line")


def plume(name, w, h, cols, n, L, W, spread, stem, lean=.55):
    """羽状的细枝：中间一根轴，两边密密的针叶往上斜。"""
    @fcell(name, w, h)
    def _(p, r, x, y, w_, h_):
        cx = x + w_ / 2
        st(p, [(cx, y + h_ * .46)], h_ * .92, .013, stem, pi / 2, "flat")
        m = 7                                                                      # 侧枝
        for i in range(m):
            for s in SIDES:
                q = .10 + .72 * i / m + r.uniform(0, .05)
                a_ = pi / 2 - s * (.62 - .28 * q)
                LL = h_ * .34 * (1.1 - .6 * q)
                st(p, tip([(cx, y + h_ * q)], LL, a_), LL, .009, stem, a_, "flat")
        for c, k in zip(cols, (.45, .35, .20)):
            u, v = r.uniform(-1, 1, int(n * k)), r.uniform(.02, .90, int(n * k))
            half = w_ * .5 * spread * np.sin(pi * (.16 + .74 * v)) ** .7
            keep = np.abs(u) < 1
            b = np.stack([cx + u * half * .82, y + h_ * v], 1)[keep]
            a_ = (pi / 2 - u * lean + r.normal(0, .22, len(u)))[keep]
            LL = r.uniform(*L, len(b))
            b = b[:, :] + 0
            e = tip(b, LL, a_)
            ok = (np.abs(e[:, 0] - cx) < w_ * .47) & (e[:, 1] + LL * .5 < y + h_)
            st(p, e[ok], LL[ok], r.uniform(*W, ok.sum()), c, a_[ok], jit=.05)


plume("kochia_0", .44, .60, (["#8A8480", "#7C7672"], ["#BDB5AF", "#CBC3BD"], ["#ECE4DC", "#F6EFE8"]), 460, (.055, .10), (.010, .016), .95, ["#A8988C"])
plume("kochia_1", .44, .60, (["#8A8480", "#7C7672"], ["#BDB5AF", "#CBC3BD"], ["#ECE4DC", "#F6EFE8"]), 380, (.07, .13), (.009, .015), 1.0, ["#A8988C"], .75)
plume("reed", .22, .80, (["#C2AE86", "#B39E78"], ["#E0CDA4", "#D8C49A"], ["#F4E6C8"]), 300, (.05, .10), (.010, .016), .85, ["#B9A878"], .35)


@fcell("petal", .32, .44)
def _(p, r, x, y, w, h):
    cx = x + w / 2
    st(p, [(cx, y + h * .44), (cx, y + h * .40), (cx, y + h * .60)], [h * .86, h * .74, h * .70], [w * .90, w * .94, w * .66], ["#DCDCD6", "#E0E0DA", "#DCDCD6"], pi / 2, "dab", jit=.01)
    st(p, [(cx, y + h * .68)], h * .58, w * .50, "#E2E2DC", pi / 2)                       # 梢头微尖
    u = np.linspace(-1, 1, 19)
    LL = h * (.86 - .22 * np.abs(u))
    st(p, np.stack([cx + u * w * .33, y + h * (.46 - .05 * u * u)], 1), LL * (1 - .22 * u * u), .024, ["#F4F4EE", "#CFCFC9", "#E6E6E0", "#C4C4BE"], pi / 2 - u * .16, "leaf", jit=.02)
    st(p, np.stack([cx + u[::2] * w * .30, y + h * .52 + 0 * u[::2]], 1), LL[::2] * .7, .008, ["#B2B2AC", "#FBFBF6"], pi / 2 - u[::2] * .14, "line")
    st(p, np.stack([cx + u[::3] * w * .16, np.full(7, y + h * .12)], 1), h * .20, .036, ["#E9DDA0", "#DCD08E"], pi / 2 - u[::3] * .2)


@fcell("tulip_leaf", .30, .96)
def _(p, r, x, y, w, h):
    cx = x + w / 2
    st(p, [(cx, y + h * .49)], h * .97, w * .96, "#7DA468", pi / 2)
    st(p, [(cx, y + h * .36)], h * .66, w * .80, "#789F63", pi / 2, "dab")
    u = np.linspace(-1, 1, 15)
    st(p, np.stack([cx + u * w * .26, y + h * (.46 - .08 * np.abs(u))], 1), h * (.86 - .34 * np.abs(u)), .020, ["#8DB377", "#6B9058", "#9BBF85", "#628750"], pi / 2 - u * .05)
    st(p, np.stack([cx + u[1::2] * w * .22, y + h * (.45 - .08 * np.abs(u[1::2]))], 1), h * (.74 - .24 * np.abs(u[1::2])), .006, ["#B4D09C", "#54784A"], pi / 2 - u[1::2] * .04, "line")
    st(p, [(cx, y + h * .46)], h * .86, .010, "#B9D4A2", pi / 2, "line")


@fcell("tulip_stem", .06, .60)
def _(p, r, x, y, w, h):
    st(p, [(x + w / 2, y + h / 2)], h, .036, "#7FA567", pi / 2, "flat")
    st(p, [(x + w / 2 - .007, y + h / 2)], h * .97, .010, "#A5C68A", pi / 2, "flat")


@fcell("twig", .40, .56)
def _(p, r, x, y, w, h):
    cx, n = x + w / 2, 13                                                          # 剪过的老枝：灰褐，齐头，顶上几粒干花萼
    u = np.linspace(-1, 1, n) + r.normal(0, .06, n)
    a_ = pi / 2 - u * .55
    LL = h * r.uniform(.62, .88, n)
    b = np.stack([cx + u * .03, np.full(n, y + .01)], 1)
    st(p, tip(b, LL, a_), LL, .019, ["#9A8B7C", "#8A7B6D", "#A99A8A", "#7D6F62"], a_, "flat")
    st(p, tip(b + [-.003, 0], LL * .95, a_), LL * .92, .006, ["#CDBFAF", "#C1B3A2"], a_, "flat")
    e = b + np.stack([np.cos(a_), np.sin(a_)], 1) * LL[:, None]
    st(p, e, .020, .017, ["#D8CCBB", "#CABDAC"], a_, "dab")
    k = r.integers(0, n, 20)
    q = r.uniform(.35, .92, 20)
    s = r.choice([-1.0, 1.0], 20)
    st(p, tip(b[k] + np.stack([np.cos(a_[k]), np.sin(a_[k])], 1) * (LL[k] * q)[:, None], .045, a_[k] + s * .6), .045, .013, ["#A7A088", "#8E8B72", "#B8AE98"], a_[k] + s * .6)


def spray(name, w, h, cols, n, L, W, vein, tw="#7A6248"):
    """一小枝：弯弯的细茎，两侧和顶上长着卵形叶，每片叶一深一浅两半加一道叶脉。"""
    @fcell(name, w, h)
    def _(p, r, x, y, w_, h_):
        t = np.linspace(0, 1, 9)
        S_ = np.stack([x + w_ * (.50 + .07 * np.sin(t * 2.6)), y + h_ * (.02 + .70 * t)], 1)
        for u, v in zip(S_[:-1], S_[1:]):
            d = v - u
            st(p, [(u + v) / 2], np.linalg.norm(d) * 1.2, .013, tw, math.atan2(d[1], d[0]), "flat")
        q = np.linspace(.04, 1.0, n)
        s = np.where(np.arange(n) % 2, 1.0, -1.0)
        s[-1] = 0
        a_ = pi / 2 - s * (1.15 - .45 * q) + r.normal(0, .10, n)
        b = np.stack([np.interp(q, t, S_[:, 0]), np.interp(q, t, S_[:, 1])], 1)
        LL = r.uniform(*L, n) * (1.08 - .22 * q)
        for i in range(n):
            WW = r.uniform(*W)
            d = np.array([-sin(a_[i]), cos(a_[i])])
            c = tip(b[i], LL[i], a_[i])
            st(p, c, LL[i], WW, cols[1], a_[i], jit=.04)
            st(p, c + d * WW * .16, LL[i] * .90, WW * .52, cols[2], a_[i], jit=.04)
            st(p, c - d * WW * .17, LL[i] * .88, WW * .48, cols[0], a_[i], jit=.04)
            st(p, c, LL[i] * .80, .006, vein, a_[i], "line")


spray("spray_0", .52, .56, (["#4E7A38", "#578440"], ["#659548", "#6C9D4C"], ["#82B25A", "#8FBC64"]), 11, (.16, .21), (.085, .110), "#A9CC80")
spray("spray_1", .52, .56, (["#456F3A", "#4D783F"], ["#5B8A48", "#629250"], ["#78A85C", "#83B266"]), 15, (.12, .16), (.055, .075), "#9CC27E")
spray("ivy", .44, .50, (["#3F6B38", "#47743C"], ["#548647", "#5C8E4C"], ["#70A257", "#7CAE60"]), 9, (.14, .18), (.095, .125), "#A3C888")


def face(name, petals, wide, L, cols, eye, notch=0.0, ruff=False):
    """一朵朝上的花：花瓣一片片画，靠心一侧深、靠边一侧亮，中间花蕊。"""
    @fcell(name, .30, .30)
    def _(p, r, x, y, w, h):
        c = np.array([x + w / 2, y + h / 2])
        for ring in range(2 if ruff else 1):
            LL, n = L * (1 - .34 * ring), petals
            for k in r.permutation(n):
                a_ = (k + .5 * ring) * TAU / n + r.normal(0, .05)
                d, s = np.array([cos(a_), sin(a_)]), np.array([-sin(a_), cos(a_)])
                m = c + d * LL * .54
                st(p, [m, m + d * LL * .10], [LL * 1.0, LL * .80], [wide, wide * 1.06], [cols[1]], a_, "dab", jit=.03)
                st(p, [m + s * wide * .20, m - s * wide * .20], LL * .80, wide * .34, [cols[2]], a_, "leaf", jit=.03)
                st(p, [c + d * LL * .34], LL * .52, wide * .40, [cols[0]], a_, "leaf", jit=.03)
                st(p, [m + s * q * wide for q in (-.22, 0, .22)], LL * .70, .005, [cols[0]], a_, "line")
                if notch:
                    st(p, [c + d * LL * 1.03], LL * .16, wide * .20, [cols[0]], a_, "leaf")
        st(p, [c], .070, .070, eye[0], 0, "dab")
        q = r.uniform(0, TAU, 10)
        st(p, c + np.stack([np.cos(q), np.sin(q)], 1) * .022, .018, .014, eye[1:], q, "dab")


face("petunia", 5, .125, .135, ("#BDB2B4", "#E6E2E0", "#F8F6F3"), ("#E9DDA6", "#C9B86A", "#F4ECC4"), .1)
face("daisy", 13, .040, .135, ("#CFC9C0", "#ECE8E0", "#FBF9F3"), ("#D9A53A", "#B97F28", "#F0C860"))
face("cosmos", 8, .078, .140, ("#C4B4B8", "#EAE2E2", "#FAF6F4"), ("#D9B03E", "#A97D2C", "#F0CF6A"), .12)
face("marigold", 11, .066, .135, ("#B9AFA2", "#E2DACD", "#F6F0E6"), ("#D8B98C", "#B59364", "#EBD3A8"), 0, True)


@fcell("blades", .50, .70)
def _(p, r, x, y, w, h):
    cx, n = x + w / 2, 15
    u = np.linspace(-1, 1, n) + r.normal(0, .07, n)
    a_ = pi / 2 - u * .42
    LL = h * r.uniform(.60, .95, n) * (1 - .15 * np.abs(u))
    b = np.stack([cx + u * .10, np.full(n, y + .01)], 1)
    o = r.permutation(n)
    st(p, tip(b, LL, a_)[o], LL[o], .032, ["#7FA64E", "#8FB45A", "#6E9545", "#A2C06A"], a_[o])
    st(p, tip(b, LL * .85, a_)[o], LL[o] * .80, .006, ["#BDD48C", "#58803A"], a_[o], "line")


@fcell("fuzz", .60, .60)
def _(p, r, x, y, w, h):
    for n, L, W, c in ((260, (.10, .20), (.014, .026), ["#6C6660", "#625C57"]), (300, (.08, .16), (.010, .020), ["#97908A", "#8A837D"]), (180, (.05, .11), (.008, .014), ["#C9C1BA", "#D8D0C8"])):      # 芯：密不透光
        st(p, np.stack([r.uniform(x + .02, x + w - .02, n), r.uniform(y + .02, y + h - .02, n)], 1), r.uniform(*L, n), r.uniform(*W, n), c, pi / 2 + r.normal(0, .3, n))


@fcell("straw", .50, .40)
def _(p, r, x, y, w, h):
    n = 34
    st(p, np.stack([r.uniform(x + .16, x + w - .16, n), r.uniform(y + .10, y + h - .10, n)], 1), r.uniform(.16, .30, n), .012, ["#D9BE84", "#C9AD72", "#E8D29C", "#B59A62"], r.normal(0, .55, n), "flat")


@fcell("litter", .40, .40)
def _(p, r, x, y, w, h):
    n = 26
    st(p, np.stack([r.uniform(x + .05, x + w - .05, n), r.uniform(y + .05, y + h - .05, n)], 1), r.uniform(.03, .06, n), r.uniform(.014, .026, n), ["#D6D0C8", "#BEB7AE", "#ECE6DD"], r.uniform(0, TAU, n))


def pack_flora():
    x, y, row = .03, .03, 0.0
    for n, (w, h, _) in sorted(FCELL.items(), key=lambda q: (-q[1][1], q[0])):
        if x + w > 2.97:
            x, y, row = .03, y + row + .04, 0.0
        FPOS[n] = (x, y, w, h)
        x, row = x + w + .04, max(row, h)
        assert y + h <= 3.0, "花叶图集放不下：" + n


pack_flora()
FSPAN, FMEAN = 3.0, {}


def tex_flora():
    def paint():
        p = K.Painter(PRE + "Flora", 2048, FSPAN, "#8C9A80", tile=False, seed=1341, brk0=0.0)
        for i, (n, (w, h, fn)) in enumerate(FCELL.items()):
            x, y = FPOS[n][:2]
            c = "#7E6FB8" if n.startswith("lav_") and n[4:].isdigit() else "#8A7A6A" if n in ("twig",) else "#B9B2AA" if n in ("petal", "petunia", "daisy", "cosmos", "marigold", "kochia_0", "kochia_1", "fuzz", "litter") else "#CDB98C" if n in ("reed", "straw") else "#77965F"
            p.strokes(1, (w + .03,) * 2, (h + .03,) * 2, [c], xy=[(x + w / 2, y + h / 2)], ang=(0, 0), brush="flat", brk=(0, 0), jit=0, grain=0)        # 先铺一层同色的底（破边 0 = 透明），边缘才不泛白
            fn(p, np.random.default_rng(90 + i), x, y, w, h)
        return p.render()
    im = K.tex(PRE + "Flora", paint)
    if not FMEAN:                                                                  # 每格画过的地方的平均色：给顶点色求倍率
        a, b = (np.empty(len(q.pixels), np.float32) for q in im)
        im[0].pixels.foreach_get(a), im[1].pixels.foreach_get(b)
        N = im[0].size[0]
        a, b = a.reshape(N, N, 4)[..., :3], b.reshape(N, N, 4)[..., 0]
        for n, (x, y, w, h) in FPOS.items():
            s = tuple(slice(int(q / FSPAN * N), int((q + e) / FSPAN * N)) for q, e in ((y, h), (x, w)))
            FMEAN[n] = K.to_lin(a[s])[b[s] > .4].mean(0)
    return im


def cards(a, name, O, D, Sd, L, W, rgb=None, seg=1, bend=None, nrm=None, sway=0.0, occ=.2, tone=(.86, 1.08), uv=(0, 1, 0, 1), root=0.0):
    """一批花叶小片：从 O 沿 D 长出去长 L、宽 W（全宽），Sd 是宽的方向；seg 段、bend 是梢头的位移（弯）。
    rgb：逐片目标色 (n,3) 线性，None = 原画的颜色；tone：根、梢的明暗；nrm：逐片受光法线。"""
    O = np.asarray(O, float).reshape(-1, 3)
    n = len(O)
    if not n:
        return
    D, Sd = unit(np.broadcast_to(np.asarray(D, float), (n, 3))), np.broadcast_to(np.asarray(Sd, float), (n, 3))
    Sd = unit(Sd - D * (Sd * D).sum(1, keepdims=True))
    L, W = (np.broadcast_to(np.asarray(q, float), (n,))[:, None] for q in (L, W))
    B_ = np.zeros((n, 3)) if bend is None else np.broadcast_to(np.asarray(bend, float), (n, 3))
    x, y, w, h = FPOS[name]
    e = .006
    u0, u1, v0, v1 = x + e + (w - 2 * e) * uv[0], x + e + (w - 2 * e) * uv[1], y + e + (h - 2 * e) * uv[2], y + e + (h - 2 * e) * uv[3]
    V, U, k, sw = [], [], [], []
    for j in range(seg + 1):
        t = j / seg
        c = O + D * L * (t - root) + B_ * t * t
        V += [c - Sd * W / 2, c + Sd * W / 2]
        U += [(u0, v0 + (v1 - v0) * t), (u1, v0 + (v1 - v0) * t)]
        k += [tone[0] + (tone[1] - tone[0]) * t] * 2
        sw += [t ** 1.6] * 2
    m = 2 * (seg + 1)
    f = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(seg)]
    F = [tuple(q + i * m for q in g) for i in range(n) for g in f]
    U = np.array(U)
    t_ = np.ones((n, 3)) if rgb is None else np.broadcast_to(np.asarray(rgb, float), (n, 3)) / FMEAN[name]
    c = np.repeat(t_, m, 0) * np.tile(np.array(k), n)[:, None]
    N = np.cross(Sd, D) if nrm is None else np.broadcast_to(np.asarray(nrm, float), (n, 3))
    s = np.broadcast_to(np.asarray(sway, float), (n,))
    a.put(K.Piece(np.stack(V, 1).reshape(-1, 3), F, None, np.array([U[q] for g in f for q in g] * n)), "flora", WHITE, 0, k=c, smooth=True, nrm=np.repeat(unit(N), m, 0), sway=(s[:, None] * np.array(sw)).ravel(), occ=occ)


def rand_side(r, D):
    return unit(np.cross(D, unit(r.normal(0, 1, D.shape))))


# ============================================================================ 材质
def mat_vcol(name, col="#FFFFFF", **web):
    """只用顶点色：钢管、远景。网页端 = 白底 × 顶点色。"""
    m, nt = K.B.new_mat(name)
    nt.emit(nt.haze(K.paint_light(nt, nt.mix(1.0, (*K.to_lin(col), 1.0), K.attr(nt, "col", "Color"), "MULTIPLY"), .5)))
    m["wb_web"] = json.dumps(dict(flat=col, **web))
    return m


class Mats(T.Mats):
    """城区那套材质打底，招牌换成自己的图集，再加砖、钢、石、叶。"""

    def __init__(self):
        T.tex_sign = lambda: (K.tex("TEX_M5_Town_Sign"))
        super().__init__()
        sg, two = tex_sign(), dict(side="double")
        for k, tx, span, web in (("sign", sg, 4.0, {}), ("signlit", sg, 4.0, dict(tail=self.SELF)), ("signcloth", sg, 4.0, two)):
            self.put(k, K.mat_paint("MAT_M13_Park_" + k.capitalize(), *tx, span), np.ones(3), web)
        for k, tx, span, web in (("brick", tex_brick(), 2.4, {}), ("stone", Y.tex_granite(), 1.2, {}), ("rock", K.tex("TEX_M4_Stone"), 1.6, {}), ("leaf", Y.tex_leaf(), 1.0, {}),
                                 ("glaze", K.tex("TEX_M7_Room_Glaze"), 2.6, {}), ("cabin", K.tex("TEX_M7_Room_Glaze"), 2.6, two)):
            self.put(k, K.mat_paint("MAT_M13_Park_" + k.capitalize(), *tx, span), K.mean_hex(tx[0]), web)
        for k in ("steel", "tower"):                                                # 栏杆灯柱、塔架轨道：同一张漆面钢管，塔架单列一种材质，想整体换色好找
            self.put(k, K.mat_paint("MAT_M13_Park_" + k.capitalize(), *tex_steel(), (1.2, 2.4)), K.mean_hex(tex_steel()[0]))
        self.put("far", mat_vcol("MAT_M13_Park_Far"), np.ones(3))
        fl = tex_flora()                                                             # 花叶小片：破边图里空白的地方剔除；远处阈值放低，细茎不会断掉
        m = K.mat_paint("MAT_M13_Park_Flora_plant", *fl, FSPAN)
        self.put("flora", m, np.ones(3), dict(two, body="if (brk < mix(.30, .17, smoothstep(5.0, 45.0, d))) discard; brk = clamp((brk - .5) * 2.0, 0.0, 1.0); if (!gl_FrontFacing) N = -N;"))
        nt = m.node_tree                                                             # 检查图里同样剔除
        ot = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL")
        im = next(q for q in nt.nodes if q.type == "TEX_IMAGE" and q.image == fl[1])
        gt, mx, tr = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
        gt.operation, gt.inputs[1].default_value = "GREATER_THAN", .30
        old = ot.inputs["Surface"].links[0].from_socket
        nt.links.new(im.outputs["Color"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(old, mx.inputs[2])
        nt.links.new(mx.outputs[0], ot.inputs["Surface"])
        m.surface_render_method = "DITHERED"
        self.put("plant", K.mat_plant("MAT_M13_Park_Plant"), np.ones(3), dict(two, body="if (!gl_FrontFacing) N = -N;"))
        nt = self.list[-1].node_tree                                                # 背面不翻法线，和网页那句 body 一致
        nd = {k: nt.nodes.new(t) for k, t in (("g", "ShaderNodeNewGeometry"), ("m", "ShaderNodeMath"), ("v", "ShaderNodeVectorMath"))}
        nd["m"].operation, nd["v"].operation = "MULTIPLY_ADD", "SCALE"
        nd["m"].inputs[1].default_value, nd["m"].inputs[2].default_value = -2.0, 1.0
        nt.links.new(nd["g"].outputs["Backfacing"], nd["m"].inputs[0])
        nt.links.new(nd["g"].outputs["Normal"], nd["v"].inputs[0])
        nt.links.new(nd["m"].outputs[0], nd["v"].inputs["Scale"])
        for q in [q for q in nt.nodes if q.type == "BSDF_DIFFUSE"]:
            nt.links.new(nd["v"].outputs[0], q.inputs["Normal"])
        for a, b in (("plaster", "wall"), ("metal", "trim"), ("bark", "wood"), ("dark", "wood"), ("snow", "lamp"), ("poly", "cloth"), ("print", "sign"), ("atlas", "sign")):
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


T.SIGN = SIGN                                                                   # T.picture / lightbox / banner 从此用自己的图集
M = None


# ============================================================================ 装配
DOUBLE = ("flora", "plant", "cabin", "signcloth", "cloth")
FLIPS = {}


def facing(p, nrm, mat):
    """网页只画正面，面的朝向写反了就看不见。给了受光法线的，逐面对照着翻；没给的，封闭体按体积的正负整块翻。"""
    if mat in DOUBLE or not len(p.F):
        return p
    V, big = np.asarray(p.V, float), len(p.F)
    a, b, c = (np.array([f[i] for f in p.F]) for i in (0, 1, 2))
    fn = np.cross(V[b] - V[a], V[c] - V[b])
    if nrm is not None:
        N = np.asarray(nrm, float)
        bad = (fn * np.array([N[list(f)].mean(0) for f in p.F])).sum(1) < -1e-9
    else:
        cnt = {}
        for f in p.F:
            for i in range(len(f)):
                e = (f[i], f[(i + 1) % len(f)])
                cnt[e] = cnt.get(e, 0) + 1
        if any(cnt.get((v, u), 0) != q for (u, v), q in cnt.items()):                # 不封闭：没法判断，留给剔除背面的检查图
            return p
        vol = sum(float(V[f[0]] @ np.cross(V[f[i]], V[f[i + 1]])) for f in p.F for i in range(1, len(f) - 1))
        bad = np.full(big, vol < 0)
    if not bad.any():
        return p
    fr = sys._getframe(2)
    FLIPS[(fr.f_code.co_name, fr.f_lineno)] = FLIPS.get((fr.f_code.co_name, fr.f_lineno), 0) + int(bad.sum())
    F, uv, i = [], None if p.uv is None else np.array(p.uv, float), 0
    for f, q in zip(p.F, bad):
        F.append(tuple(f[::-1]) if q else tuple(f))
        if q and uv is not None:
            uv[i:i + len(f)] = uv[i:i + len(f)][::-1].copy()
        i += len(f)
    return K.Piece(V, F, p.wear, uv)


class Asm(Y.Asm):
    """一个物体。solid / walk / mk 按当前局部坐标记下世界位置，done 时一起落成 COL_ / WALK_ / MARK_。"""
    COUNT = {}

    def __init__(self, name, seed, grime=.18):
        super().__init__(name, seed)
        self.grime, self.reg = grime, []

    def put(self, p, mat="wood", col=WHITE, j=.02, **k):
        p = facing(p, k.get("nrm"), mat)
        if mat in ("far", "lamp") and p.uv is None:            # 纯色件不要贴图坐标，顶点才能共用
            p.uv = np.zeros((sum(map(len, p.F)), 2))
        elif mat in ("steel", "tower") and not k.get("smooth"):                    # 方管、钢板：刷痕和流锈竖着走
            n_ = [np.abs(np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]])) for f in p.F]
            o = self.rng.uniform(0, 1.2, 2)
            p.uv = np.array([(p.V[i][:2] if m[2] > max(m[0], m[1]) else p.V[i][[1, 2]] if m[0] > m[1] else p.V[i][[0, 2]]) for f, m in zip(p.F, n_) for i in f]) + o
        elif mat in ("glaze", "cabin") and k.get("smooth"):                       # 光滑的漆面件按顶点给贴图坐标，相邻面共用顶点
            q = np.stack([p.V[:, 0] * .8 + p.V[:, 1] * .6, p.V[:, 2] + .3 * p.V[:, 1]], 1)
            p.uv = np.array([q[i] for f in p.F for i in f])
        return super().put(p, mat, col, j, **k)

    def bulb(self, p, r, col="#FFE9BC"):
        """小灯泡：八面体。"""
        V = A3(*p) + np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]) * r
        self.put(K.Piece(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]), "lamp", col, 0, smooth=True, nrm=unit(V - A3(*p)), occ=.2)

    def wp(self, p):
        R, t = self.st[-1]
        return np.asarray(p, float) @ R.T + t

    def yaw(self):
        R = self.st[-1][0]
        return math.atan2(R[1, 0], R[0, 0])

    def solid(self, x0, x1, y0, y1, z0, z1, yaw=0.0):
        with self.at(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), yaw):
            self.reg.append(("COL", self.wp((0, 0, 0)), (abs(x1 - x0), abs(y1 - y0), z1 - z0), self.yaw()))

    def fence(self, p0, p1, h, t=.14, z=0.0):
        """沿一条线的碰撞薄墙。"""
        p0, p1 = A3(*p0[:2], z), A3(*p1[:2], z)
        d = p1 - p0
        with self.at((p0 + p1) / 2 + UP * h / 2, math.atan2(d[1], d[0])):
            self.reg.append(("COL", self.wp((0, 0, 0)), (float(np.linalg.norm(d)), t, h), self.yaw()))

    def walk(self, *polys):
        self.reg.append(("WALK", [self.wp(P) for P in polys]))

    def mk(self, what, p, yaw=0.0, **kw):
        self.reg.append(("MARK", what, self.wp(p), self.yaw() + yaw, kw))

    def out(self, coll, occ=.7, at=(0, 0, 0), yaw=0.0, props=None):
        """落成物体。at / yaw 不为零时物体原点放到那里（会动的件）。"""
        n = self.name
        if self.n:
            if any(at) or yaw:
                R = K.rot(0, 0, yaw)
                self.V = [(v - A3(*at)) @ R for v in self.V]
                self.nr = [q @ R for q in self.nr]
                keep = K.bake_occ
                T.K.bake_occ = lambda ob, **k: keep(ob, **{**k, "floor": False})        # 离地的件不拿地面算遮蔽
                try:
                    ob = self.finish(coll, at, occ)
                finally:
                    T.K.bake_occ = keep
                ob.rotation_euler = (0, 0, yaw)
            else:
                ob = self.finish(coll, at, occ)
            for k, v in (props or {}).items():
                ob[k] = v
            V = np.concatenate(self.V) + A3(*at)
            print("   %-16s 三角 %6d  x %.1f…%.1f  y %.1f…%.1f  z %.1f…%.1f" % (n, K.tris_of(ob), *V[:, 0][[V[:, 0].argmin(), V[:, 0].argmax()]], *V[:, 1][[V[:, 1].argmin(), V[:, 1].argmax()]], V[:, 2].min(), V[:, 2].max()), flush=True)
        for q in self.reg:
            c = Asm.COUNT
            key = (coll.name, q[0], q[1] if q[0] == "MARK" else n)
            c[key] = c.get(key, 0) + 1
            if q[0] == "COL":
                SH.helper("COL", "%s_%d" % (n, c[key]), coll, c=q[1], size=q[2], yaw=q[3])
            elif q[0] == "WALK":
                T.put_walk(coll, n, c[key], (0, 0, 0), q[1])
            else:
                T.mark(coll, "%s_%d" % (q[1], c[key]), q[2], q[3], **{"of": n, **q[4]})


# ---------------------------------------------------------------------------- 钢管
def struts(a, P0, P1, r, col, n=4, mat="steel", j=.04, k=None, joint=False, caps=0, **kw):
    """一批直管：P0[i] → P1[i]，n 边形，光滑法线。caps：1 封上端，2 两端都封，0 不封（插在别的件里的）。joint：贴图里的法兰从下端算起（塔架立柱用），否则随机错开。"""
    P0, P1 = np.atleast_2d(np.asarray(P0, float)), np.atleast_2d(np.asarray(P1, float))
    m = len(P0)
    if not m:
        return
    r = np.broadcast_to(np.asarray(r, float), (m,))
    low = P1[:, 2] < P0[:, 2] - 1e-6
    P0, P1 = np.where(low[:, None], P1, P0), np.where(low[:, None], P0, P1)
    d = unit(P1 - P0)
    ref = np.where(np.abs(d[:, 2:3]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    s = unit(np.cross(ref, d))
    b = np.cross(d, s)
    t = np.arange(n) * TAU / n
    N = np.cos(t)[None, :, None] * s[:, None] + np.sin(t)[None, :, None] * b[:, None]
    O = N * r[:, None, None]
    fold = np.minimum(t, TAU - t)[None] * r[:, None] + a.rng.uniform(0, 1.2, (m, 1))
    v0 = np.zeros((m, 1)) if joint else a.rng.uniform(.25, 1.6, (m, 1))
    L = np.linalg.norm(P1 - P0, axis=1)[:, None]
    uv = np.stack([np.stack([fold, np.broadcast_to(v0, (m, n))], -1), np.stack([fold, np.broadcast_to(v0 + L, (m, n))], -1)], 1).reshape(-1, 2)
    V = np.stack([P0[:, None] + O, P1[:, None] + O], 1).reshape(-1, 3)
    i = np.arange(m)[:, None] * 2 * n
    q, q2 = np.arange(n)[None], (np.arange(n)[None] + 1) % n
    F = np.stack([i + q, i + q2, i + n + q2, i + n + q], -1).reshape(-1, 4).tolist()
    c = np.repeat(1 + a.rng.normal(0, j, m), 2 * n)
    if k is not None:
        c = c * np.repeat(np.broadcast_to(k, (m,)), 2 * n)
    a.put(K.Piece(V, F, None, uv[np.array(F).ravel()]), mat, col, 0, k=c, smooth=True, nrm=np.repeat(N[:, None], 2, 1).reshape(-1, 3), **kw)
    for e in ((1,), (0, 1))[caps - 1] if caps else ():                              # 端盖
        W = V.reshape(m, 2, n, 3)[:, e].reshape(-1, 3)
        G = [tuple(range(i * n, i * n + n)) if e else tuple(range(i * n + n - 1, i * n - 1, -1)) for i in range(m)]
        a.put(K.Piece(W, G, None, np.tile(np.stack([np.cos(t), np.sin(t)], 1) * .1 + .5, (m, 1))), mat, col, 0, k=c.reshape(m, 2, n)[:, e].ravel() * .92, nrm=np.repeat(d if e else -d, n, 0), **kw)


def tubes(a, C, A_, B_, r, col, n=4, mat="steel", closed=False, k=None, **kw):
    """沿点列 C 的管，截面坐标轴 A_、B_（A × B = 前进方向）逐点给定。"""
    m = len(C)
    t = np.arange(n) * TAU / n
    N = np.cos(t)[None, :, None] * A_[:, None] + np.sin(t)[None, :, None] * B_[:, None]
    R_ = np.broadcast_to(np.asarray(r, float), (m,))
    V = (C[:, None] + N * R_[:, None, None]).reshape(-1, 3)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1))]
    fold = np.minimum(t, TAU - t)
    e = m if closed else m - 1
    i, i2 = np.arange(e)[:, None] * n, ((np.arange(e)[:, None] + 1) % m) * n
    q, q2 = np.arange(n)[None], (np.arange(n)[None] + 1) % n
    F = np.stack([i + q, i + q2, i2 + q2, i2 + q], -1).reshape(-1, 4).tolist()
    h0 = np.arange(e)[:, None] + 0 * q
    u, u2, v, v2 = R_[h0] * fold[q], R_[h0] * fold[q2], arc[h0], arc[h0 + 1]
    uv = np.stack([np.stack([u, v], -1), np.stack([u2, v], -1), np.stack([u2, v2], -1), np.stack([u, v2], -1)], 2).reshape(-1, 2) + a.rng.uniform(0, 1.2, 2)
    a.put(K.Piece(V, F, None, uv), mat, col, .01, k=k, smooth=True, nrm=N.reshape(-1, 3), **kw)


def pipe(a, P, r, col, n=6, mat="steel", **kw):
    """弯管。"""
    P = np.asarray(P, float)
    if P[-1][2] < P[0][2] - 1e-6:                                                   # 从低处往高处走，锈才往下淌
        P, r = P[::-1], (r if np.isscalar(r) else np.asarray(r)[::-1])
    for e, w in ((0, -1), (-1, 1)):                                                # 两头封上
        d = unit(P[e] - P[1 if e == 0 else -2])
        re = float(np.broadcast_to(np.asarray(r, float), (len(P),))[e])
        if re > .03:
            u = unit(np.cross(d, (.3, .2, 1.0) if abs(d[2]) < .9 else (1.0, 0, 0)))
            v = np.cross(d, u)
            th = np.arange(n) * TAU / n
            a.put(K.Piece(P[e] + re * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v), [tuple(range(n))], None, np.stack([np.cos(th), np.sin(th)], 1) * re + .4), mat, col, .02, nrm=np.tile(d, (n, 1)), **{k: v_ for k, v_ in kw.items() if k in ("occ",)})
    p = K.tube(P, r, n, caps=False)
    c = np.repeat(P, n, 0)
    q = np.arange(n) * TAU / n
    fold, i = np.minimum(q, TAU - q) * float(np.mean(r)), np.array([g for f in p.F for g in f])
    p.uv = np.column_stack([fold[i % n], np.asarray(p.uv)[:, 0]]) + a.rng.uniform(0, 1.2, 2)
    a.put(p, mat, col, .02, smooth=True, nrm=unit(p.V - c), **kw)


def hoop(a, c, R, r, col, axis="y", m=48, n=4, t0=0.0, t1=TAU, mat="steel", **kw):
    """圆环（或一段圆弧），axis 是环面的法线轴。"""
    full = t1 - t0 > TAU - 1e-6
    t = t0 + (t1 - t0) * (np.arange(m) / m if full else np.linspace(0, 1, m + 1))
    z = 0 * t
    if axis == "y":
        e, B_ = np.stack([np.cos(t), z, np.sin(t)], 1), np.broadcast_to(A3(0, 1, 0), (len(t), 3))
    elif axis == "z":
        e, B_ = np.stack([np.cos(t), np.sin(t), z], 1), np.broadcast_to(A3(0, 0, -1), (len(t), 3))
    else:
        e, B_ = np.stack([z, np.cos(t), np.sin(t)], 1), np.broadcast_to(A3(-1, 0, 0), (len(t), 3))
    tubes(a, A3(*c) + e * R, e, B_, r, col, n, mat, closed=full, **kw)


def lathe(prof, n=16):
    """K.lathe，断面从上往下写也照样朝外（网页只画正面，写反了就看不见）。"""
    pr = np.asarray(prof, float)
    z = pr[:, 1]
    return K.lathe(pr[::-1] if z[0] > z[-1] and z[0] >= z.max() - 1e-6 and z[-1] <= z.min() + 1e-6 else pr, n)


def turn(a, prof, c, col, mat="glaze", n=16, smooth=True, **kw):
    """旋转体，自下而上的 (半径, z)。"""
    a.put(lathe(prof, n).move(*c), mat, col, .015, smooth=smooth, **kw)


def plate(a, P, t, col, mat="trim", **kw):
    a.put(T.slab(P, t), mat, col, .02, **kw)


def rect(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def disc_poly(cx, cy, r, n=32, a0=0.0):
    t = a0 + np.arange(n) * TAU / n
    return np.stack([cx + r * np.cos(t), cy + r * np.sin(t)], 1)


def rail_fence(a, p0, p1, h=1.0, col="#F3F1EA", step=2.0, rows=(.5, .98), r=.026, post=.034, solid=True, n=5, pick_=0):
    """管子栏杆：立柱、横管；pick_ > 0 时再加竖条。p0、p1 带高度，可以是斜的。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    m = max(1, int(round(L / step)))
    q = np.linspace(0, 1, m + 1)[:, None]
    B_ = p0 + (p1 - p0) * q
    struts(a, B_ - UP * .06, B_ + UP * (h + .02), post, col, n, caps=1)
    for z in rows:
        struts(a, [p0 + UP * h * z], [p1 + UP * h * z], r, col, n)
    if pick_:
        k = max(2, int(L / pick_))
        q = (np.arange(k)[:, None] + .5) / k
        C = p0 + (p1 - p0) * q
        struts(a, C + UP * h * rows[0], C + UP * h * rows[-1], r * .5, col, 3)
    if solid:
        d = p1 - p0
        for i in range(max(1, int(math.ceil(abs(d[2]) / .8)))):                     # 斜的分几段台阶形的盒子
            n_ = max(1, int(math.ceil(abs(d[2]) / .8)))
            u, v = p0 + d * i / n_, p0 + d * (i + 1) / n_
            a.fence(u, v, h, .10, min(u[2], v[2]))


# ---------------------------------------------------------------------------- 立体字
def ribbon(P, w):
    P = np.asarray(P, float)
    d = unit(np.diff(P, axis=0))
    n0 = np.stack([-d[:, 1], d[:, 0]], 1)
    N = np.vstack([n0[:1], n0[-1:]]) if len(P) == 2 else np.vstack([n0[:1], np.zeros((len(P) - 2, 2)), n0[-1:]])
    for i in range(1, len(P) - 1):
        m = unit(n0[i - 1] + n0[i] + 1e-9)
        N[i] = m / max(float(m @ n0[i]), .42)
    E = P.copy()
    E[0] -= d[0] * w * .42
    E[-1] += d[-1] * w * .42
    return E + N * w / 2, E - N * w / 2


def round_(P, k=2):
    """平假名的笔画过一遍 Catmull-Rom，转角变圆。"""
    P = np.asarray(P, float)
    if len(P) < 3:
        return P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = [P[0]]
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in (np.arange(1, k + 1) / k):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def letters(a, text, x, z, h, y, col, depth=.10, mat="glaze", gap=1.14, w=.135, side=None, vert=False, bend=None, **kw):
    """立体字：正面在 y、朝 −Y，往后厚 depth（0 = 只有正面）。x 是整排中线。bend(字中心 x) → (dz, 转角) 让一排字顺着拱走。"""
    V, F, k, n = [], [], [], 0
    L = (len(text) - 1) * h * gap + h
    for i, ch in enumerate(text):
        ox, oz = (x - h / 2, z - i * h * gap) if vert else (x - L / 2 + i * h * gap, z)
        G = T.GLYPH[ch]
        ww = w * (.56 if ch in "園館" else .74 if len(G) > 9 else .88 if len(G) > 6 else 1.0)
        dz, ro = bend(ox + h / 2 - x) if bend else (0.0, 0.0)
        for s in G:
            lf, rt = ribbon(round_(s) if ch in SOFT else s, ww)
            m = len(lf)
            P = np.vstack([rt, lf]) - .5
            P = P @ np.array([(cos(ro), sin(ro)), (-sin(ro), cos(ro))])
            P = (P + .5) * h + [ox, oz + dz]
            for q, kk in ((0.0, 1.0), (depth, .62))[:2 if depth else 1]:
                V.append(np.stack([P[:, 0], np.full(2 * m, y + q), P[:, 1]], 1))
                k += [kk] * (2 * m)
            R_, L_ = n, n + m
            F += [(R_ + e, R_ + e + 1, L_ + e + 1, L_ + e) for e in range(m - 1)]
            if depth:
                b = 2 * m
                F += [(R_ + b + e, R_ + b + e + 1, R_ + e + 1, R_ + e) for e in range(m - 1)] + [(L_ + e, L_ + e + 1, L_ + b + e + 1, L_ + b + e) for e in range(m - 1)]
                F += [(L_, L_ + b, R_ + b, R_), (R_ + m - 1, R_ + m - 1 + b, L_ + m - 1 + b, L_ + m - 1)]
                n += 2 * m
            n += 2 * m
    p = K.Piece(np.concatenate(V), F)
    a.put(p, mat, col, 0, k=np.array(k), occ=.2, **kw)


# ---------------------------------------------------------------------------- 铺地
def in_poly(P, x, y):
    P = np.asarray(P, float)
    c = np.zeros(np.shape(x), bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        with np.errstate(divide="ignore", invalid="ignore"):
            c ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-300) + x0)
    return c


def ground(a, shapes, z=.03, grid=4.0, curb=None, curbcol="#CBC6BA", hole=("soil",)):
    """整块铺地一次剖分，互不重叠，不会共面闪。shapes = [(多边形, 颜色, 材质, 贴图转角)]，后面的压住前面的；材质 None = 挖空（露出地形）。
    curb(x, y) → 这里的边要不要路缘石。返回铺地区域的判断函数。"""
    from mathutils.geometry import delaunay_2d_cdt
    vs, fs = [], []
    for P, *_ in shapes:
        fs.append(list(range(len(vs), len(vs) + len(P))))
        vs += [K.Vector((float(q[0]), float(q[1]))) for q in P]
    allp = np.array([tuple(v) for v in vs])
    lo, hi = allp.min(0), allp.max(0)
    for x in np.arange(lo[0] + grid * .53, hi[0], grid):
        for y in np.arange(lo[1] + grid * .53, hi[1], grid):
            vs.append(K.Vector((float(x), float(y))))
    V2, E, F2, _, _, of = delaunay_2d_cdt(vs, [], fs, 1, 1e-4)
    V2 = np.array([tuple(v) for v in V2])
    own = [max(o) if o else -1 for o in of]
    n1 = K.perlin(V2[:, 0] * .11, V2[:, 1] * .11, 31) + .5 * K.perlin(V2[:, 0] * .37 + 5, V2[:, 1] * .37, 32)
    use = {}
    for f, o in zip(F2, own):
        if o >= 0 and shapes[o][2]:
            use.setdefault(o, []).append(tuple(f))
    for o, fl in sorted(use.items()):
        P, col, mat, ang = shapes[o]
        ids = sorted({i for f in fl for i in f})
        mp = {v: i for i, v in enumerate(ids)}
        q = V2[ids]
        R = np.array([(cos(ang), -sin(ang)), (sin(ang), cos(ang))])
        tri = [tuple(mp[i] for i in f) for f in fl]
        tri = [f if np.cross(np.append(q[f[1]] - q[f[0]], 0), np.append(q[f[2]] - q[f[0]], 0))[2] > 0 else f[::-1] for f in tri]
        a.put(K.Piece(np.column_stack([q, np.full(len(q), z)]), tri, None, np.array([q[i] @ R for f in tri for i in f])), mat, col, 0, k=1 + .07 * n1[ids], occ=.4)
    if curb:
        cnt = {}
        for f, o in zip(F2, own):
            solid_ = o >= 0 and shapes[o][2] and shapes[o][2] not in hole
            for i in range(len(f)):
                e = (f[i], f[(i + 1) % len(f)])
                cnt.setdefault(tuple(sorted(e)), []).append((solid_, e))
        for k_, v in cnt.items():
            if sum(1 for s, _ in v if s) != 1 or (len(v) == 2 and v[0][0] == v[1][0]):
                continue
            p, q = V2[k_[0]], V2[k_[1]]
            m = (p + q) / 2
            if np.linalg.norm(p - q) > .05 and curb(*m):
                T.bar(a, (*p, .035), (*q, .035), .13, .15, "stone", curbcol, caps=False, wear=.4)

    def paved(x, y):
        o = -1
        for i, s in enumerate(shapes):
            if in_poly(s[0], x, y):
                o = i
        return o >= 0 and shapes[o][2] is not None
    return paved


# ============================================================================ 轨道：平面折线倒圆角 + 高度地标 → 闭合的光滑中心线
G9 = 9.81


def fillet(C, step=.5):
    """[(x, y, 半径)] 的闭合折线倒圆角。返回点列、总长、每个角弧的起止里程。"""
    n, pts, seg = len(C), [np.array(c[:2], float) for c in C], []
    for i in range(n):
        a, b, c, r = pts[i - 1], pts[i], pts[(i + 1) % n], C[i][2]
        u, w = unit(a - b), unit(c - b)
        th = math.acos(np.clip(u @ w, -1, 1))
        p0, p1, cc = b + u * r / math.tan(th / 2), b + w * r / math.tan(th / 2), b + unit(u + w) * r / math.sin(th / 2)
        a0, a1 = math.atan2(p0[1] - cc[1], p0[0] - cc[0]), math.atan2(p1[1] - cc[1], p1[0] - cc[0])
        seg.append((p0, p1, cc, r, a0, (a1 - a0 + pi) % TAU - pi))
    out, L, m = [], 0.0, []
    for i, (p0, p1, cc, r, a0, d) in enumerate(seg):
        k = max(2, int(abs(d) * r / step))
        t = a0 + d * np.linspace(0, 1, k + 1)
        m.append((L, L + abs(d) * r))
        out.append((cc + r * np.stack([np.cos(t), np.sin(t)], 1))[:-1])
        q = seg[(i + 1) % n][0]
        l = float(np.linalg.norm(q - p1))
        out.append(p1 + (q - p1) * np.linspace(0, 1, max(1, int(l / step)) + 1)[:-1, None])
        L += abs(d) * r + l
    return np.concatenate(out), L, m


def resample(P, n):
    Q = np.vstack([P, P[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n + 1)[:-1]
    return np.stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])], 1), float(s[-1])


def blur(a, sig):
    """首尾相接的高斯平滑：曲率因此处处连续。"""
    n = len(a)
    g = np.exp(-2 * (pi * np.fft.rfftfreq(n) * sig) ** 2)
    return np.fft.irfft(np.fft.rfft(a, axis=0) * (g[:, None] if a.ndim > 1 else g), n, axis=0)


def pchip(xs, ys, L, x):
    """周期性保形三次插值。"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    n, h = len(xs), np.diff(np.r_[xs, xs[0] + L])
    d = (np.roll(ys, -1) - ys) / h
    dm, hm = np.roll(d, 1), np.roll(h, 1)
    m = np.where(d * dm > 0, 3 * (h + hm) / ((2 * h + hm) / np.where(dm == 0, 1, dm) + (h + 2 * hm) / np.where(d == 0, 1, d)), 0)
    x = (np.asarray(x) - xs[0]) % L + xs[0]
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, n - 1)
    t, j = (x - xs[i]) / h[i], (i + 1) % n
    return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + ys[j] * t * t * (3 - 2 * t) + m[j] * h[i] * t * t * (t - 1)


class Track:
    """闭合轨道。Q 中心线、T 前进方向、S 左、U 上（已按倾斜转过）、roll 倾斜、v 估算车速，都按里程等距。
    倾斜 roll 的定义：先令 上 = 尽量朝天、左 = 天 × 前，再绕前进方向右手转 roll。正值 = 往右压（右转弯）。"""

    def __init__(self, corners, heights, step=2.0, sig=(3.2, 5.0), vmin=3.0, loss=.035, glim=3.9, start=None, brake=None):
        P, L, m = fillet(corners)
        k = len(m)

        def pos(tag, i, t):
            if tag == "S":
                return m[i][0] + (m[i][1] - m[i][0]) * t                          # 第 i 个角弧之内
            a, b = m[i][1], m[(i + 1) % k][0]
            return a + ((b - a) % L) * t                                           # 第 i 个角之后的直段
        s = np.array([pos(*h[:3]) % L for h in heights])
        o = np.argsort(s)
        N = 4000
        e = L / N
        X_ = blur(resample(P, N)[0], sig[0] / e)
        Z = blur(pchip(s[o], np.array([h[3] for h in heights])[o], L, np.arange(N) * e), sig[1] / e)
        for _ in range(400):                                                       # 谷底、坡顶太急的地方局部放缓，直到竖向受力像样
            Q = np.column_stack([X_, Z])
            ds = float(np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1).mean())
            T_, Kv, ic = self.curve(Q, ds)
            v2 = self.energy(Q, ds, ic, loss, vmin)
            U_ = unit(UP - T_ * T_[:, 2:3])
            gv = (Kv * U_).sum(1) * v2 / G9 + U_[:, 2]
            live = ((np.arange(N) - ic) % N) < .80 * N
            if (gv * live).max() < glim + .4:
                break
            w = np.clip(blur((np.clip((gv - glim) / 1.5, 0, 1) + np.clip((-.15 - gv), 0, 1)) * live, 6 / e) * 2, 0, 1)
            Z = Z + w * (blur(Z, 5 / e) - Z)
        n = int(round(resample(Q, 10)[1] / step))
        F, L3 = resample(Q, n * 8)                                                 # 细一档算曲率，再抽稀
        ds = L3 / len(F)
        T_, Kv, ic = self.curve(F, ds)
        v = np.sqrt(self.energy(F, ds, ic, loss, vmin))
        d = ((np.arange(len(F)) - ic) % len(F)) * ds
        if brake is not None:
            ib = int(np.argmin(np.linalg.norm(F[:, :2] - brake[:2], axis=1) + 100 * (np.abs(F[:, 2] - brake[2]) > 5)))
            q = d - d[ib]
            v = np.where(q > 0, np.sqrt(np.maximum(v[ib] ** 2 - 2 * 8.5 * q, vmin ** 2)), v)
        S0 = unit(np.cross(UP, T_))
        U0 = np.cross(T_, S0)
        lat, ver = (Kv * S0).sum(1) * v * v, (Kv * U0).sum(1) * v * v + G9 * U0[:, 2]
        roll = blur(np.clip(-np.arctan2(lat, np.maximum(ver, .55 * G9)), -1.2, 1.2), 5 / ds)
        shift = int(np.argmin(np.linalg.norm(F - A3(*start), axis=1))) if start is not None else 0
        ix = (shift + np.arange(n) * 8) % len(F)
        self.Q, self.T, self.roll, self.v, self.n, self.L, self.ds = F[ix], T_[ix], roll[ix], v[ix], n, L3, L3 / n
        self.S0, self.U0 = S0[ix], U0[ix]
        c, s_ = np.cos(self.roll)[:, None], np.sin(self.roll)[:, None]
        self.U = self.U0 * c - self.S0 * s_
        self.S = self.S0 * c + self.U0 * s_
        self.top = int(np.argmax(self.Q[:, 2]))
        a = Kv[ix] * self.v[:, None] ** 2 + G9 * UP
        self.gv, self.gl = (a * self.U).sum(1) / G9, (a * self.S).sum(1) / G9
        self.slope = np.degrees(np.arcsin(self.T[:, 2]))

    @staticmethod
    def curve(Q, ds):
        D = lambda a: (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / (2 * ds)
        T_ = unit(D(Q))
        return T_, blur(D(T_), 1.5 / ds), int(np.argmax(Q[:, 2]))

    @staticmethod
    def energy(Q, ds, ic, loss, vmin):
        d = ((np.arange(len(Q)) - ic) % len(Q)) * ds
        return np.maximum(2 * G9 * (Q[ic, 2] - Q[:, 2] - loss * d) + vmin ** 2, vmin ** 2)

    def at(self, s):
        """任意里程（米，可为数组）处的 Q, T, S, U。"""
        s = np.atleast_1d(np.asarray(s, float)) / self.ds
        i = np.floor(s).astype(int)
        f = (s - i)[:, None]
        g = lambda a: a[i % self.n] * (1 - f) + a[(i + 1) % self.n] * f
        return g(self.Q), unit(g(self.T)), unit(g(self.S)), unit(g(self.U))

    def hits(self, P, own=None, lat=1.75, low=-.95, high=2.9):
        """这些点有没有钻进列车的行车空间。own 是自己所在的里程，前后 6 m 只算轨面以上。"""
        P = np.atleast_2d(P)
        d = P[:, None] - self.Q[None]
        near = (d ** 2).sum(2) < 14
        if not near.any():
            return False
        x, y, z = (np.abs((d * q[None]).sum(2)) for q in (self.T, self.S, self.U))
        z = (d * self.U[None]).sum(2)
        lo = np.full(self.n, low)
        if own is not None:
            q = np.abs((np.arange(self.n) * self.ds - own + self.L / 2) % self.L - self.L / 2)
            lo[q < 6] = -.45
        return bool((near & (x < 1.3) & (y < lat) & (z > lo[None]) & (z < high)).any())

    def props(self, lift, station, brake):
        path = np.column_stack([self.Q, self.roll]).round(3).tolist()
        return dict(path=json.dumps(path, separators=(",", ":")), lift=json.dumps(lift), station=json.dumps(station), brake=json.dumps(brake), length=round(self.L, 2), step=round(self.ds, 4),
                    speed=json.dumps(self.v.round(1).tolist(), separators=(",", ":")), note="path=[x,y,z,roll]，首尾相接；roll 绕前进方向右手转，正值向右压；索引 0 在站台")

    def index(self, p):
        return int(np.argmin(np.linalg.norm(self.Q - A3(*p), axis=1)))


def thin(t, tol=.04, most=9):
    """直的地方少放几圈：在误差 tol 米以内能跨就跨。返回保留的索引。"""
    out, i = [0], 0
    probe = [t.Q + t.S * .6, t.Q - t.S * .6]
    while i < t.n:
        j = i + 1
        while j < min(i + most, t.n):
            k = np.arange(i + 1, j + 1)
            f = ((k - i) / (j + 1 - i))[:, None]
            if any(np.linalg.norm(P[i] + (P[(j + 1) % t.n] - P[i]) * f - P[k % t.n], axis=1).max() > tol for P in probe):
                break
            j += 1
        i = j
        if i < t.n:
            out.append(i)
    return np.array(out)


def rails(a, t, g=1.1, r=.065, chord=.09, drop=.62, tie=1.3, col=RAIL, tiecol=TIE, n=4, webs=True):
    """两根走行轨、两根下弦管、一道道枕木，下面一排斜腹杆。轨面 = 中心线高度。"""
    i = thin(t)
    Q, S_, U_ = t.Q[i], t.S[i], t.U[i]
    for s in SIDES:
        tubes(a, Q + S_ * s * g / 2 - U_ * r, S_, U_, r, col, n, closed=True)
        tubes(a, Q + S_ * s * g * .35 - U_ * drop, S_, U_, chord, col, 4, closed=True, k=.94)
    m = int(t.L / tie)
    Q, _, S_, U_ = t.at((np.arange(m) + .5) * t.L / m)
    c = r * 2 + .05
    for i, cap in ((Q[:, 2] < 12, 2), (Q[:, 2] >= 12, 0)):                           # 高处的枕木看不清端头，不封
        struts(a, (Q - S_ * g * .60 - U_ * c)[i], (Q + S_ * g * .60 - U_ * c)[i], .062, tiecol, 4, j=.07, caps=cap)
    if webs:
        m = 2 * int(t.L / 5.0)
        s = np.arange(m) * t.L / m
        A_, B2, C_ = t.at(s), t.at(s + t.L / m / 2), t.at(s + t.L / m)
        for q in SIDES:
            top0, bot = A_[0] + A_[2] * q * g * .5 - A_[3] * c, C_[0] + C_[2] * q * g * .35 - C_[3] * drop
            low0, top1 = A_[0] + A_[2] * q * g * .35 - A_[3] * drop, C_[0] + C_[2] * q * g * .5 - C_[3] * c
            e = (np.arange(m) % 2 == 0)[:, None]
            struts(a, np.where(e, top0, low0), np.where(e, bot, top1), .036, col, 3, j=.03, k=.90)
        struts(a, (B2[0] + B2[2] * g * .35 - B2[3] * drop)[::2], (B2[0] - B2[2] * g * .35 - B2[3] * drop)[::2], .05, col, 3, k=.86)


# ---------------------------------------------------------------------------- 大过山车「天風」
CORNERS = [(-27, 44, 7), (-27, 58, 7), (88, 58, 14), (88, -54, 22), (44, -54, 22), (44, 50, 15), (74, 50, 15), (74, -50, 22), (30, -50, 22), (30, 44, 12)]
HILLS = [("S", 0, 0, 4.6), ("S", 0, 1, 4.7), ("S", 1, .6, 5.2)] + [("B", 1, q, 8.6 + (68.0 - 8.6) * (q - .07) / .84) for q in (.07, .25, .45, .65, .80, .91)] + [
    ("S", 2, .35, 70.5), ("S", 2, 1, 67.5), ("B", 2, .16, 56), ("B", 2, .52, 14), ("B", 2, .78, 4.0), ("S", 3, .05, 9), ("S", 3, .70, 34), ("S", 4, .10, 45), ("S", 4, .62, 49), ("B", 4, .02, 43), ("B", 4, .46, 12.5),
    ("B", 4, .92, 37), ("S", 5, .6, 43.5), ("S", 6, .4, 43.5), ("B", 6, .06, 36), ("B", 6, .50, 7.5), ("B", 6, .93, 24), ("S", 7, .6, 30), ("S", 8, .4, 30), ("B", 8, 0, 25), ("B", 8, .24, 12), ("B", 8, .42, 13.5), ("B", 8, .98, 11.2),
    ("S", 9, .98, 8.2), ("B", 9, .38, 4.6)]
DECK = 4.75                                                                      # 二层站台的高度
STATION = (-18.0, 13.0, 38.4, 47.6)                                              # 站房 x0 x1 y0 y1
_big = {}


def big_track():
    if not _big:
        t = Track(CORNERS, HILLS, start=(12.0, 44.0, 4.6), brake=(30.0, 10.0, 13.0))
        _big["t"] = t
        a, b = t.index((-15, 58, 8.6)), t.index((71, 58, 69))
        _big["lift"], _big["station"], _big["brake"] = [a, b], [0, t.index((-16, 44, 4.6))], [t.index((30, 10, 13)), t.n - 1]
        i = np.r_[np.arange(0, t.n, 1)]
        print("过山车：全长 %.0f m，%d 点，间距 %.2f；最高 %.1f m，最陡 %.0f°；竖向 %.1f…%.1f g，侧向 ≤ %.1f g，倾斜 ≤ %.0f°，最快 %.0f km/h" % (t.L, t.n, t.ds, t.Q[:, 2].max(), -t.slope.min(), t.gv[i].min(), t.gv.max(), np.abs(t.gl).max(), np.degrees(np.abs(t.roll).max()), t.v.max() * 3.6), flush=True)
    return _big["t"]


EAST_PATHS = [[(23.0, -21.2), (60.6, -21.2), (60.6, -18.0), (23.0, -18.0)], [(23.0, 9.6), (60.6, 9.6), (60.6, 12.8), (23.0, 12.8)], [(57.4, -21.2), (60.6, -21.2), (60.6, 12.8), (57.4, 12.8)],
              [(59 + 8.4 * math.cos(q), -4 + 8.4 * math.sin(q)) for q in np.arange(28) * TAU / 28]]              # 过山车底下的东园：两横一竖加一个圆场


def bents():
    """支架清单：每个支架两条腿，每条腿两根管。避开别处的行车空间，避不开就挪几步、收窄，再不行就不设。"""
    if "bents" in _big:
        return _big["bents"]
    t, out, skip = big_track(), [], 0
    s = 0.0
    while s < t.L:
        q = t.at(s)[0][0]
        gap = 14.0 if q[2] > 25 else 12.0
        if STATION[0] - 1 < q[0] < STATION[1] + 1 and 40 < q[1] < 48:              # 站房自己托着
            s += 3
            continue
        best = None
        for bat in (.135, .09, .05, .02):
            for sh in (0, 1.5, -1.5, 3, -3):
                Q, T_, S_, U_ = [v[0] for v in t.at(s + sh)]
                h, m = unit(S_ * (1, 1, 0)), unit(T_ * (1, 1, 0))
                legs = []
                for e in SIDES:
                    tp = Q + S_ * e * .62 - U_ * .80
                    ft = A3(*(Q[:2] + h[:2] * e * (1.25 + bat * Q[2])), .42)
                    legs.append((tp, ft))
                ok = all(25.6 < f[0] < 92.5 or f[1] > 49.6 for _, f in legs) and not any(in_poly(P, f[0] + dx, f[1] + dy) for _, f in legs for P in EAST_PATHS for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5)) and all(abs(f[1]) < 68.6 and abs(f[0]) < 92.5 and not (STATION[0] - .6 < f[0] < STATION[1] + .6 and f[1] < STATION[3] + .6) for _, f in legs)
                if ok:
                    pts = np.concatenate([tp + (ft - tp) * np.linspace(0, 1, 60)[:, None] + m * o for tp, ft in legs for o in (-.4, .4)])
                    if not t.hits(pts, s + sh):
                        best = dict(s=s + sh, Q=Q, h=h, m=m, legs=legs, top=float(Q[2]))
                        break
            if best:
                break
        if best:
            out.append(best)
        else:
            skip += 1
        s += gap
    _big["bents"] = out
    print("支架 %d 个，避不开跳过 %d 处" % (len(out), skip), flush=True)
    return out


def tower_parts():
    """支架拆成一根根管：(P0, P1, 半径, 级别)。0 主柱，1 横撑，2 斜撑，3 腿里的缀条。近景、远景共用。"""
    t, B_ = big_track(), bents()
    P0, P1, R_, lv = [], [], [], []

    def add(a, b, r, l):
        P0.append(a), P1.append(b), R_.append(r), lv.append(l)
    level = lambda b, e, z: b["legs"][e][1] + (b["legs"][e][0] - b["legs"][e][1]) * np.clip((z - b["legs"][e][1][2]) / max(b["legs"][e][0][2] - b["legs"][e][1][2], .1), 0, 1)
    for b in B_:
        H = b["top"]
        big = float(np.clip(H / 60, .25, 1))
        b["half"] = half = .26 + .30 * big
        b["r"] = .115 + .085 * big
        b["levels"] = [z for z in np.arange(9.0, H - 4, 9.0)]
        for tp, ft in b["legs"]:
            for o in (-half, half):
                add(ft + b["m"] * o, tp + b["m"] * o * .8, b["r"], 0)
            add(tp - b["m"] * half * .86, tp + b["m"] * half * .86, .12, 1)
            n = max(1, int(round((tp[2] - ft[2]) / 4.5)))
            for i in range(n):                                                    # 两根主柱之间：一道横缀、一道斜缀，像梯子
                u, v, sg, k = i / n, (i + 1) / n, 1 if i % 2 else -1, half * (1 - .1 * (2 * i + 1) / n)
                add(ft + (tp - ft) * (u + .06 / n) + b["m"] * k * sg, ft + (tp - ft) * (v - .06 / n) - b["m"] * k * sg, .042, 3)
                if i:
                    add(ft + (tp - ft) * u - b["m"] * k, ft + (tp - ft) * u + b["m"] * k, .050, 3)
        add(b["legs"][0][0], b["legs"][1][0], .14, 1)
        prev = None
        for z in b["levels"]:
            add(level(b, 0, z), level(b, 1, z), .095, 1)
            if prev is not None or z > 8:                                          # 下面一格和往上每格一对斜撑
                z0 = prev if prev is not None else .9
                add(level(b, 0, z0), level(b, 1, z), .048, 2)
                add(level(b, 1, z0), level(b, 0, z), .048, 2)
            prev = z
    for a, b in zip(B_, B_[1:] + B_[:1]):                                          # 支架与支架之间的长拉杆：隔两层一道
        if (b["s"] - a["s"]) % t.L > 19:
            continue
        for z in np.arange(18.0, min(a["top"], b["top"]) - 6, 18.0):
            for e in (0, 1):
                p, q = level(a, e, z), level(b, e, z)
                if not t.hits(p + (q - p) * np.linspace(0, 1, 12)[:, None]):
                    add(p, q, .070, 1)
    return np.array(P0), np.array(P1), np.array(R_), np.array(lv)


def COASTER(coll):
    t = big_track()
    a = Asm("COASTER", 1)
    rails(a, t)
    lift, st = _big["lift"], _big["station"]
    # 提升段的链条槽；两侧检修走道，一直铺到坡顶弯
    ch = np.arange(lift[0], lift[1] + 1)
    struts(a, t.Q[ch[:-1]] - t.U[ch[:-1]] * .10, t.Q[ch[1:]] - t.U[ch[1:]] * .10, .055, DARK, 4)
    end = t.index((86, 52, 69))
    w = np.arange(lift[0] - 3, end + 1)
    for e in SIDES:
        A_, B2 = t.Q[w] + t.S[w] * e * .80 - t.U[w] * .24, t.Q[w] + t.S[w] * e * 1.42 - t.U[w] * .24
        V = np.concatenate([A_, B2, A_ - UP * .05, B2 - UP * .05])
        m = len(w)
        i = np.arange(m - 1)
        F = [(q, q + 1, m + q + 1, m + q) if e < 0 else (m + q, m + q + 1, q + 1, q) for q in i] + [(3 * m + q, 3 * m + q + 1, 2 * m + q + 1, 2 * m + q) if e < 0 else (2 * m + q, 2 * m + q + 1, 3 * m + q + 1, 3 * m + q) for q in i]
        a.put(K.Piece(V, F), "steel", "#A9A6A0", 0, k=np.r_[np.ones(2 * m), np.full(2 * m, .6)], nrm=np.r_[np.tile(UP, (2 * m, 1)), np.tile(-UP, (2 * m, 1))])
        g = np.r_[np.arange(0, m - 13, 2), np.arange(m - 13, m)]                     # 直段隔一根，坡顶弯处密
        C = B2[g]
        struts(a, C[:-1] - UP * .025, C[1:] - UP * .025, .045, "#A9A6A0", 4)          # 走道外沿
        struts(a, C - UP * .02, C + UP * 1.05, .028, RAIL, 3)
        for z in (.55, 1.05):
            struts(a, C[:-1] + UP * z, C[1:] + UP * z, .024, RAIL, 3)
        struts(a, A_[::3], t.Q[w][::3] + t.S[w][::3] * e * .30 - t.U[w][::3] * .60, .03, TIE, 3)
    for i in np.linspace(lift[1] - 6, end - 1, 3).astype(int):                      # 坡顶的航标灯杆
        p = t.Q[i] + t.S[i] * 1.42
        struts(a, [p], [p + UP * 4.2], .045, RAIL, 4)
        a.put(lathe([(.02, -.14), (.13, 0), (.02, .14)], 6).move(*(p + UP * 4.3)), "lamp", "#FF9A7A", 0)
    for z0, z1 in ((_big["brake"][0], _big["brake"][0] + 16),):                      # 刹车鳍
        i = np.arange(z0, z1) % t.n
        struts(a, t.Q[i] - t.U[i] * .22 - t.T[i] * .5, t.Q[i] - t.U[i] * .22 + t.T[i] * .5, .07, "#8E9A9E", 4)
    a.out(coll, .5, props=t.props(lift, st, _big["brake"]))


def TOWERS(coll):
    a = Asm("COASTER_towers", 2, 0)
    r = a.rng
    P0, P1, R_, lv = tower_parts()
    for l, n, k in ((0, 5, 1.0), (1, 4, .95), (2, 3, .90), (3, 3, .92)):
        i = lv == l
        for q, cap in ((np.minimum(P0[:, 2], P1[:, 2]) < 13, {0: 0, 1: 2}.get(l, 0)), (np.minimum(P0[:, 2], P1[:, 2]) >= 13, 0)):
            struts(a, P0[i & q], P1[i & q], R_[i & q], TOWER, n, "tower", .05, k=k, joint=l == 0, caps=cap)
    for b in bents():
        yaw = math.atan2(b["m"][1], b["m"][0])
        for e, (tp, f) in enumerate(b["legs"]):
            h, d = b["half"], unit(tp - f)
            with a.at((f[0], f[1], 0), yaw):                                         # 混凝土墩、底板、加劲板
                a.put(T.box(-h - .42, h + .42, -.46, .46, -1.5, .40, "b", .6, r), "stone", CONC, .05)
                a.put(T.box(-h - .28, h + .28, -.28, .28, .40, .45, "b", .5, r), "tower", TOWER, 0, k=np.full(8, .82))
                a.solid(-h - .42, h + .42, -.46, .46, 0, .45)
                a.solid(-h - .22, h + .22, -.24, .24, .4, 2.3)
                for o in (-h, h):
                    for q in SIDES:
                        P = [(o + q * b["r"] * .8, 0, .45), (o + q * (b["r"] + .20), 0, .45), (o + q * b["r"] * .8, 0, .92)]
                        a.put(K.Piece(P + P, [(0, 1, 2), (5, 4, 3)]).box_uv(), "tower", TOWER, 0, k=np.full(6, .86), occ=.3)
        side = unit(b["legs"][1][0] * (1, 1, 0) - b["legs"][0][0] * (1, 1, 0))        # 节点板：横撑和斜撑碰头的地方，四边形钢板
        for z in b["levels"][:3]:
            for e in (0, 1):
                tp, f = b["legs"][e]
                c = f + (tp - f) * ((z - f[2]) / max(tp[2] - f[2], .1))
                s = side if e == 0 else -side
                up = unit(tp - f)
                V = [c - up * .42 - s * .08, c - up * .16 + s * .50, c + up * .16 + s * .50, c + up * .42 - s * .08]
                g = b["m"] * .055
                a.put(K.Piece([v + g for v in V] + [v - g for v in V], [(0, 1, 2, 3), (7, 6, 5, 4)]).box_uv(), "tower", TOWER, 0, k=np.full(8, .84), nrm=np.repeat(unit(np.array([g, -g])), 4, 0), occ=.2)
    a.out(coll, .5)


SEAT = "#33415F"


def cushion(a, c, size, col, ry=0.0, mat="cloth"):
    """圆角软包：沿 X 厚度方向四圈放样。"""
    n = 10
    th = (np.arange(n) + .5) * TAU / n
    f = lambda v: np.sign(v) * np.abs(v) ** .55
    G = [np.stack([np.full(n, x * size[0] / 2), -f(np.cos(th)) * size[1] / 2 * k, f(np.sin(th)) * size[2] / 2 * k], 1) for x, k in ((-1, .84), (-.55, 1.0), (.55, 1.0), (1, .84))]
    p = PG.loft(G)
    a.put(K.Piece(p.V, p.F, p.wear, p.uv).turn(0, ry, 0).move(*c), mat, col, .02, smooth=True)


def coaster_car(a, body=CORAL, trim=CREAM):
    """一节车：原点在轨道中心线上，车头朝 +X，长 2.6（车身 2.36，两头留挂钩）。两排四座，靠背、头枕、压腿杆。"""
    X0, X1, W_ = -1.18, 1.18, .74
    side = [(X0, .34), (X0 + .16, .24), (X1 - .30, .24), (X1 - .02, .40), (X1, .74), (X1 - .16, .96), (.62, .80), (.40, .74), (.24, .84), (.10, 1.10), (-.02, 1.12), (-.34, .78), (-.62, .72), (-.86, .86), (-1.02, 1.12), (X0, 1.10)]
    P = np.array(side)[::-1]
    for s in SIDES:                                                                # 侧板：一条起伏的弧线，座位处高、上车处低
        n = len(P)
        y0, y1, y2 = s * W_, s * (W_ + .05), s * (W_ - .05)
        c = P.mean(0)
        V = np.concatenate([np.stack([c[0] + (P[:, 0] - c[0]) * k, np.full(n, y), c[1] + (P[:, 1] - c[1]) * k], 1) for y, k in ((y2, 1.0), (y0, 1.0), (y1, .94))])
        F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)] + [tuple(2 * n + i for i in range(n)), tuple(range(n - 1, -1, -1))]
        F = F if s < 0 else [f[::-1] for f in F]
        a.put(K.Piece(V, F, np.r_[np.zeros(n), np.full(n, .7), 0, 0]).box_uv(a.rng), "glaze", body, .01)
        q = np.array([(X0 + .06, .56), (-.5, .46), (.3, .50), (X1 - .10, .66)])      # 腰线
        lo, hi = q - [0, .045], q + [0, .045]
        V = np.concatenate([np.stack([lo[:, 0], np.full(4, y1 + s * .008), lo[:, 1]], 1), np.stack([hi[:, 0], np.full(4, y1 + s * .008), hi[:, 1]], 1)])
        F = [(i, i + 1, 5 + i, 4 + i) for i in range(3)]
        a.put(K.Piece(V, F if s < 0 else [f[::-1] for f in F]).box_uv(), "glaze", trim, 0)
    a.B(X0 + .06, X1 - .10, -W_ + .05, W_ - .05, .22, .34, "#4B4A50", "glaze", b=.02)
    front = [(X1 - .12, .24), (X1 + .02, .40), (X1 + .04, .74), (X1 - .12, .97)]       # 前围板
    V = np.array([(x, y, z) for y in (-W_, W_) for x, z in front])
    a.put(K.Piece(V, [(i, 4 + i, 5 + i, 1 + i) for i in range(3)]).box_uv(), "glaze", body, 0, k=np.tile([.8, .95, 1.05, 1.1], 2))
    a.put(K.Piece(V - A3(.05, 0, 0), [(1 + i, 5 + i, 4 + i, i) for i in range(3)]).box_uv(), "glaze", "#4B4A50", 0)
    a.B(X0, X0 + .06, -W_ + .05, W_ - .05, .30, .96, body, "glaze", b=.02)
    for x in (-.80, .30):                                                          # 两排座
        for y in (-.35, .35):
            cushion(a, (x + .05, y, .46), (.46, .60, .20), SEAT)
            cushion(a, (x - .21, y, .82), (.15, .60, .72), SEAT, -.12)
            cushion(a, (x - .29, y, 1.29), (.13, .34, .26), "#2A3650", -.12)
            a.B(x - .30, x - .24, y - .27, y + .27, .40, 1.20, "#5A6B8C", "glaze", b=.015)
        pipe(a, [(x + .44, -.62, .44), (x + .42, -.62, .78), (x + .24, -.56, .86), (x + .20, 0, .87), (x + .24, .56, .86), (x + .42, .62, .78), (x + .44, .62, .44)], .024, BUTTER, 6)
        for y in (-.32, .32):                                                      # 压腿杆上的软包
            pipe(a, [(x + .215, y - .20, .865), (x + .20, y, .87), (x + .215, y + .20, .865)], .050, SUN, 7, "cloth")
    for x in (-.82, .82):                                                          # 轮架：上轮、侧轮、下轮
        a.B(x - .10, x + .10, -.60, .60, .13, .23, "#5E5A5C", "steel", b=.015)
        for s in SIDES:
            a.B(x - .27, x + .27, s * .67 - .03, s * .67 + .03, .06, .20, "#6A6668", "steel", b=.012)
            a.B(x - .10, x + .10, s * .67 - .025, s * .67 + .025, -.28, .07, "#6A6668", "steel", b=.012)
            for dx in (-.17, .17):
                a.put(lathe([(.004, -.04), (.10, -.04), (.13, -.025), (.13, .025), (.10, .04), (.004, .04)], 8).turn(pi / 2, 0, 0).move(x + dx, s * .55, .13), "steel", "#3B3A3E", 0)
            a.put(lathe([(.004, -.03), (.085, -.03), (.085, .03), (.004, .03)], 7).move(x, s * .705, -.065), "steel", "#3B3A3E", 0)
            a.put(lathe([(.004, -.03), (.085, -.03), (.085, .03), (.004, .03)], 7).turn(pi / 2, 0, 0).move(x, s * .55, -.225), "steel", "#3B3A3E", 0)
    for x in (X0 - .12, X1 + .06):
        struts(a, [(x - .02, 0, .20)], [(x + .16, 0, .20)], .04, "#5E5A5C", 5)


def CAR(coll):
    t = big_track()
    i = _big["station"][0] + 6
    q = t.Q[i]
    a = Asm("CAR", 3, 0)
    yaw = math.atan2(t.T[i][1], t.T[i][0])
    with a.at(q, yaw):
        coaster_car(a)
    a.out(coll, .35, at=tuple(q), yaw=yaw, props=dict(length=2.6, seats=4, count=7, note="原点在轨道中心线（轨面高度），+X 朝前，间距 2.6 m；建议一列 7 节"))


# ---------------------------------------------------------------------------- 站房
def STATION_(coll):
    a = Asm("STATION", 5)
    r = a.rng
    x0, x1, y0, y1 = STATION
    g0, g1 = 42.98, 45.02                                                          # 轨道槽两边的站台边
    L = x1 - x0
    # 一层：白墙、蓝腰线、储物柜和卷帘
    a.put(T.cbox(r, x0 - .1, x1 + .1, y0 - .1, y1 + .1, -1.5, .16, .03), "stone", CONC, .02)
    holes = [(2.2, .16, 2.6, 2.6), (6.4, .16, 2.6, 2.6), (13.7, .16, 3.6, 2.9), (22.0, 1.0, 2.6, 1.5), (26.2, 1.0, 2.6, 1.5)]
    S_ = T.sides(x0, x1, y0, y1)
    with a.at(*S_["F"][:2]):
        T.wall(a, L, .16, DECK - .28, "#EFE9DB", holes, "wall")
        for h in holes[:2]:
            T.roller(a, h[0], h[2], h[3], .16, "#5B86A8", .14, 11)
        for h in holes[3:]:
            T.window(a, *h, cell="shop", lit=True, frame=NAVY, panes=2)
        h = holes[2]                                                               # 正门洞：里面一圈暖色墙、一排寄物柜
        for P, c in (([(h[0], 0, .16), (h[0], 1.7, .16), (h[0], 1.7, 3.06), (h[0], 0, 3.06)], "#E7D3AE"), ([(h[0] + h[2], 1.7, .16), (h[0] + h[2], 0, .16), (h[0] + h[2], 0, 3.06), (h[0] + h[2], 1.7, 3.06)], "#E7D3AE"),
                     ([(h[0], 1.7, 3.06), (h[0] + h[2], 1.7, 3.06), (h[0] + h[2], 0, 3.06), (h[0], 0, 3.06)], "#D8C49E"), ([(h[0], 1.7, .16), (h[0] + h[2], 1.7, .16), (h[0] + h[2], 1.7, 3.06), (h[0], 1.7, 3.06)], "#E7D3AE")):
            a.put(T.poly(P), "wall", c, 0, occ=.4)
        for i in range(6):
            for j in range(4):
                a.b(h[0] + .11 + i * .57, h[0] + .63 + i * .57, 1.42, 1.68, .23 + j * .62, .79 + j * .62, ("#7FB0BE", "#E9C46A", "#D98F83")[(i + 2 * j) % 3], "glaze", skip="kb")
        a.B(h[0] - .16, h[0], -.05, .10, .16, 3.2, NAVY, "trim")
        a.B(h[0] + h[2], h[0] + h[2] + .16, -.05, .10, .16, 3.2, NAVY, "trim")
        a.B(h[0] - .16, h[0] + h[2] + .16, -.06, .10, 3.04, 3.24, NAVY, "trim")
        for u, n in ((11.6, "poster_a"), (19.4, "poster_b")):
            a.B(u - .56, u + .56, -.07, 0, .95, 2.5, "#6B6E72", "trim", b=.015)
            T.picture(a, n, u - .50, u + .50, 1.02, 2.43, -.075, "signlit")
    for k, items in (("B", [(3.0, 1.6, 2.2, 1.1), (12.0, 1.6, 2.2, 1.1), (22.0, 1.6, 2.2, 1.1)]), ("R", [(3.6, 1.2, 2.0, 1.4)]), ("L", [(3.4, 1.2, 2.0, 1.4)])):
        with a.at(*S_[k][:2]):
            T.wall(a, S_[k][2], .16, DECK - .28, "#EFE9DB", items, "wall")
            for h in items:
                T.window(a, *h, cell="frost", lit=False, frame=NAVY)
    T.belt(a, x0, x1, y0, y1, .42, NAVY, .30, .03)
    T.belt(a, x0, x1, y0, y1, 3.62, "#7FB4CC", .10, .03)
    a.solid(x0, x1, y0, y1, 0, DECK - .02)
    # 二层楼板：槽两边各一条，槽底封住
    for v0, v1 in ((y0 - 1.9, g0), (g1, y1 + .3)):
        a.put(T.cbox(r, x0 - .3, x1 + .3, max(v0, y0 - .3), v1, DECK - .28, DECK - .012, .03), "stone", CONC, .02)
        a.put(K.sheet(lambda u, v, v0=max(v0, y0 - .3), v1=v1: np.stack([x0 - .28 + (L + .56) * u, v0 + .02 + (v1 - v0 - .04) * v, 0 * u + DECK], 1), 16, 3, L, v1 - v0), "wood", "#C2A078", 0, k=1 + r.normal(0, .03, 17 * 4))
        for e in (v0, v1):
            if e in (g0, g1):
                a.b(x0 - .3, x1 + .3, min(e, e + (-.30 if e == g0 else .30)), max(e, e + (-.30 if e == g0 else .30)), DECK + .001, DECK + .008, SUN, "trim", skip="b")
    a.put(T.poly([(x0, g0, 3.4), (x1, g0, 3.4), (x1, g1, 3.4), (x0, g1, 3.4)]), "wall", "#7E7B77", 0)
    for g, q in ((g0, 1), (g1, -1)):                                               # 槽的两壁
        P = [(x0, g, 3.4), (x1, g, 3.4), (x1, g, DECK - .27), (x0, g, DECK - .27)]
        a.put(T.poly(P[::-1] if q > 0 else P), "wall", "#A9A49B", 0, occ=.4)
    for x in np.arange(x0 + 1.5, x1, 4.0):                                          # 托轨的横梁
        a.B(x - .14, x + .14, g0, g1, 3.62, 3.86, TIE, "steel")
    for p, q in ((x0, -1), (x1, 1)):                                                # 槽两端的墙
        a.put(T.poly([(p, g1, .2), (p, g0, .2), (p, g0, 3.4), (p, g1, 3.4)][::q]), "wall", "#EFE9DB", 0)
    # 立柱与屋顶：朱红柱子穿出屋面，白波纹顶，深蓝封檐
    ze, tan, ov = 8.35, .27, 1.0
    yS, yN = y0 + .55, y1 - .55
    T.gable_roof(a, x0, x1, y0, y1, ov, .9, ze, tan, "#F0EFEA", nu=12, mat="corr", board=NAVY, soff="#E6E1D3", gutter=None)
    for i, x in enumerate(np.linspace(x0 + .5, x1 - .5, 7)):
        for y, top in ((yS, 11.4), (yN, ze + .45)):
            pipe(a, [(x, y, DECK), (x, y, top)], .13, CORAL, 10)
            a.b(x - .22, x + .22, y - .22, y + .22, DECK, DECK + .14, CONC, "stone", skip="b", wear=.5)
        turn(a, [(.004, 0), (.10, .02), (.20, .16), (.10, .34), (.004, .60)], (x, yS, 11.36), SUN, n=8)      # 柱头：火苗形的小金顶
        for s in SIDES:
            struts(a, [(x, yS + s * .1, 11.0)], [(x, yS + s * 1.45, ze + .05 + tan * (yS + s * 1.45 - y0 + ov))], .02, "#8E9296", 3)
        a.B(x - .06, x + .06, yS, yN, ze + .30, ze + .50, NAVY, "trim")
    for y in (yS, yN):
        a.B(x0, x1, y - .07, y + .07, ze + .02, ze + .28, NAVY, "trim")
    # 站台灯、闸门、栏杆
    for x in np.linspace(x0 + 3, x1 - 3, 5):
        for y in ((y0 + g0) / 2, (g1 + y1) / 2 + .2):
            struts(a, [(x, y, 7.75)], [(x, y, 8.8)], .015, DARK, 3)
            turn(a, [(.05, .17), (.18, .12), (.245, .005), (.26, 0), (.20, .14), (.05, .20)], (x, y, 7.62), NAVY, n=10)
            a.put(lathe([(.004, -.03), (.12, -.02), (.16, .03), (.004, .04)], 8).move(x, y, 7.62), "lamp", WHITE, 0)
    a.mk("lantern", (x0 + 9, 40.6, 7.5), reach=11.0)
    a.mk("lantern", (x1 - 7, 40.6, 7.5), reach=11.0)
    t = big_track()
    for k in range(7):                                                              # 每节车前后两道闸门
        c = 12 - 2 * t.ds * 0 - 2.6 * k - 1.0
        for dx in (-.55, .55):
            q = c + dx
            struts(a, [(q - .42, g0 - .42, DECK), (q + .42, g0 - .42, DECK)], [(q - .42, g0 - .42, DECK + 1.05), (q + .42, g0 - .42, DECK + 1.05)], .025, CORAL, 5, caps=1)
            for z in (.35, .70, 1.02):
                struts(a, [(q - .42, g0 - .42, DECK + z)], [(q + .42, g0 - .42, DECK + z)], .018, CORAL, 4)
    a.fence((x0, g0 - .42), (x1, g0 - .42), 1.1, .10, DECK)
    rail_fence(a, (x0 - .2, y1 + .2, DECK), (x1 + .2, y1 + .2, DECK), 1.05, NAVY, 2.2, (.2, .6, 1.0))
    rail_fence(a, (x0 - .2, g1, DECK), (x0 - .2, y1 + .2, DECK), 1.05, NAVY, 1.4, (.2, .6, 1.0))
    rail_fence(a, (x1 + .2, g1, DECK), (x1 + .2, y1 + .2, DECK), 1.05, NAVY, 1.4, (.2, .6, 1.0))
    rail_fence(a, (x0 - .2, y0 - .2, DECK), (x0 - .2, g0, DECK), 1.05, NAVY, 1.4, (.2, .6, 1.0))
    rail_fence(a, (x1 + .2, y0 - .2, DECK), (x1 + .2, g0, DECK), 1.05, NAVY, 1.4, (.2, .6, 1.0))
    # 门前两道楼梯：右边上、左边下，中间一块平台
    yA, yB, xa, xb = 36.1, y0 - .3, -6.6, 2.6
    a.put(T.cbox(r, xa, xb, yA, yB + .02, DECK - .28, DECK, .03), "stone", CONC, .02)
    for x in (xa + .3, -4.8, .8, xb - .3):
        pipe(a, [(x, yA + .3, 0), (x, yA + .3, DECK - .28)], .14, CORAL, 10)
        a.B(x - .26, x + .26, yA + .04, yA + .56, -1.0, .14, CONC, "stone", b=.03)
        a.solid(x - .18, x + .18, yA + .1, yA + .5, 0, DECK - .3)
    a.walk(rect(x0 - .28, x1 + .28, y0 - .3, g0, DECK), rect(xa, xb, yA, y0 - .3, DECK), rect(x0 - .28, x1 + .28, g1, y1 + .3, DECK))
    n, run = 28, .30
    for s, xs in ((1, xb), (-1, xa)):
        rise = DECK / n
        for i in range(n - 1):
            z = DECK - rise * (i + 1)
            u0, u1 = xs + s * run * i, xs + s * run * (i + 1)
            a.b(min(u0, u1), max(u0, u1) + (0 if s < 0 else 0), yA + .06, yB - .06, z - .16, z, CONC, "stone", wear=.5, j=.02)
        xe = xs + s * run * (n - 1)
        for y in (yA + .03, yB - .03):                                             # 斜梁
            with a.at((0, 0, 0)):
                T.beam(a, (xs, y, DECK - .30), (xe, y, .02), .09, .42, "trim", NAVY, segs=1, warp=0)
        a.walk([(xs, yA, DECK), (xs, yB, DECK), (xe + s * run, yB, 0), (xe + s * run, yA, 0)])
        rail_fence(a, (xs, yA + .03, DECK), (xe, yA + .03, rise), 1.0, "#F3F1EA", 1.5, (.35, .68, 1.0))
        rail_fence(a, (xs, yB - .03, DECK), (xe, yB - .03, rise), 1.0, "#F3F1EA", 1.5, (.35, .68, 1.0), solid=False)
        for i in range(5):                                                         # 楼梯底下不让钻
            u0, u1 = xs + s * run * (n - 1) * i / 5, xs + s * run * (n - 1) * (i + 1) / 5
            h = DECK * (1 - (i + 1) / 5) - .1
            if h > .3:
                a.solid(min(u0, u1), max(u0, u1), yA + .05, yB - .05, 0, h)
    rail_fence(a, (xa, yA + .03, DECK), (xb, yA + .03, DECK), 1.0, "#F3F1EA", 1.5, (.35, .68, 1.0))
    rail_fence(a, (x0 - .2, y0 - .2, DECK), (xa, y0 - .2, DECK), 1.05, NAVY, 2.2, (.2, .6, 1.0))
    rail_fence(a, (xb, y0 - .2, DECK), (x1 + .2, y0 - .2, DECK), 1.05, NAVY, 2.2, (.2, .6, 1.0))
    for x, n_ in ((7.0, "iriguchi"), (-11.0, "deguchi")):
        a.B(x - .62, x + .62, yA - .02, yA + .04, 3.05, 3.60, "#6B6E72", "trim", b=.012)
        T.picture(a, n_, x - .58, x + .58, 3.08, 3.57, yA - .03, "signlit")
        struts(a, [(x - .5, yA + .02, 3.6), (x + .5, yA + .02, 3.6)], [(x - .5, yA + .02, 4.2 if x < 0 else 3.9), (x + .5, yA + .02, 3.75 if x > 0 else 4.4)], .02, DARK, 3)
    # 招牌：深蓝长匾，几道朝四面射开的黄条，中间立体的「天風」
    yb = y0 - ov - .16
    a.B(-8.4, 4.4, yb, yb + .14, 7.95, 10.05, NAVY, "trim", b=.04)
    for i, th in enumerate(np.linspace(.12, pi - .12, 15)):
        q0, q1 = 1.75, (4.6, 3.2)[i % 2]
        c = A3(-2.0, yb - .02, 8.05)
        d = A3(cos(th) * 1.25, 0, sin(th))
        p, q = c + d * q0, c + d * q1
        lim = lambda v: A3(np.clip(v[0], -8.2, 4.2), v[1], min(v[2], 9.9))
        struts(a, [lim(p)], [lim(q)], .035, SUN, 4)
    letters(a, "天風", -2.0, 8.12, 1.62, yb - .20, "#FFF4D6", .18, w=.15)
    for u in (-7.6, 3.6):                                                          # 两头的浪花
        for k in range(3):
            hoop(a, (u + (k - 1) * .42, yb - .03, 8.35 + .12 * (k % 2)), .30, .035, "#A9D6E2", "y", 9, 4, .2, pi - .2)
    a.mk("lantern", (-2.0, yb - .8, 8.8), reach=9.0)
    a.mk("folk", (-3.0, 34.6, 0), 0)
    a.mk("folk", (4.0, 41.0, DECK), pi)
    a.mk("folk", (-4.0, 41.2, DECK), pi)
    a.out(coll, .8)


# ============================================================================ 观览车「湖月」
HUB, RW, NG = A3(-60, 30, 27.0), 24.0, 36


def wheel_parts(a, thin=1.0, far=False):
    """转轮：两片钢圈夹着吊舱，内圈以里才有横撑，吊舱转到顶上也不会碰。局部坐标原点 = 轴心，轴沿 Y。"""
    mat, m = ("far", 36) if far else ("steel", 72)
    n = 3 if far else 4
    white, ys = "#F4F2EC", (-1.28, 1.28)
    rim = lambda R, y, t: np.stack([R * np.cos(t), np.full(np.shape(t), y), R * np.sin(t)], -1)
    t = np.arange(NG) * TAU / NG - pi / 2
    h = pi / NG
    for y in ys:
        for R, r in ((RW + .02, .16), (20.9, .13)) + (() if far else ((9.0, .07),)):
            hoop(a, (0, y, 0), R, r * thin, white, "y", m, n, mat=mat)
        k = t[::2] if far else t
        struts(a, np.concatenate([rim(RW, y, k), rim(20.9, y, k + h)]), np.concatenate([rim(20.9, y, k + h), rim(RW, y, k + (2 * h if not far else 4 * h))]), .055 * thin, white, 3, mat)
        q = t[::4] if far else t[::2]
        struts(a, rim(1.35, y * 1.35, q), rim(20.9, y, q), .075 * thin, white, n, mat)
        if not far:
            struts(a, np.concatenate([rim(1.35, y * 1.35, q), rim(1.35, y * 1.35, q)]), np.concatenate([rim(20.9, y, q + h * 1.6), rim(20.9, y, q - h * 1.6)]), .022, white, 3, mat)
    if not far:
        struts(a, rim(20.9, ys[0], t), rim(20.9, ys[1], t), .07, white, 4)
        struts(a, rim(20.9, ys[0], t), rim(20.9, ys[1], t + 2 * h), .035, white, 3)
        struts(a, rim(RW, ys[0] - .10, t), rim(RW, ys[1] + .10, t), .075, "#C9CDCC", 5)                    # 吊舱的轴
    s = np.linspace(0, TAU, 49 if far else 105)[:-1]                               # 灯饰：八瓣花，正反两面各一朵
    for y, e in ((ys[0] - .16, -1), (ys[1] + .16, 1)):
        for base, amp, col, r in ((13.6, 5.6, "#E9A0AE", .11), (8.6, 3.4, "#F2CF7E", .10)):
            R = base + amp * np.cos(8 * s + (pi if base < 10 else 0))
            C = np.stack([R * np.cos(s), np.full(len(s), y), R * np.sin(s)], 1)
            T_ = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0))
            B_ = np.broadcast_to(A3(0, 1, 0), C.shape)
            tubes(a, C, np.cross(B_, T_), B_, r * thin, col, 3, mat, closed=True)
    if not far:
        b = rim(RW + .10, 0, t + h)
        for y in (ys[0] - .20, ys[1] + .20):
            for i, p in enumerate(b):
                a.bulb((p[0], y, p[2]), .13, ("#FFE9BC", "#FFC9C2", "#CFEFF2")[i % 3])
    for y in (-1, 1):
        a.put(lathe([(.004, 1.95), (.95, 1.93), (1.45, 1.80), (1.50, 1.62), (.62, 1.50), (.62, 0)], 10 if far else 18).turn(-y * pi / 2, 0, 0), mat if far else "glaze", CORAL, 0, smooth=True)


def gondola(a):
    """吊舱：原点在挂轴。八边的舱身，下半截是壳，上半截敞亮的窗框，圆顶；里面两条对坐的长椅。"""
    n, ph = 8, pi / 8
    ring = lambda r, z, sq=.90: np.stack([r * np.cos(ph + np.arange(n) * TAU / n), sq * r * np.sin(ph + np.arange(n) * TAU / n), np.full(n, z)], 1)
    shell = [ring(.40, -2.50), ring(.92, -2.42), ring(1.14, -2.10), ring(1.16, -1.62)]
    a.put(PG.loft(shell), "cabin", WHITE, 0)
    a.put(PG.loft([ring(1.19, -1.64), ring(1.19, -1.56), ring(1.10, -1.55)], caps=False), "glaze", CREAM, 0)
    a.put(K.Piece(ring(1.05, -2.02), [tuple(range(n))]).box_uv(), "glaze", "#8E8A82", 0)
    a.put(K.Piece(np.vstack([ring(1.10, -2.02), ring(1.12, -1.58)]), [((i + 1) % n, i, n + i, n + (i + 1) % n) for i in range(n)]).box_uv(), "glaze", "#D9D2C2", 0, occ=.4)
    lo, hi = ring(1.13, -1.58), ring(1.10, -.74)
    struts(a, lo, hi, .038, WHITE, 4)
    struts(a, (lo + (hi - lo) * .42)[[0, 1, 4, 5]], (lo + (hi - lo) * .42)[[1, 2, 5, 6]], .02, "#B9BEBD", 3)
    a.put(PG.loft([ring(1.24, -.78), ring(1.26, -.70), ring(1.02, -.46), ring(.50, -.28), ring(.12, -.24)]), "cabin", WHITE, 0, smooth=True)
    a.put(K.Piece(ring(1.18, -.785), [tuple(range(n - 1, -1, -1))]).box_uv(), "glaze", "#E4DDCB", 0, occ=.3)
    for s in SIDES:                                                                # 座位、吊架
        a.B(s * .42 - .20 * (s < 0), s * .42 + .20 * (s > 0) + (.02 if s > 0 else -.02), -.62, .62, -1.72, -1.62, "#C59B6A", "wood", b=.015)
        a.b(s * .50 - .10, s * .50 + .10, -.55, .55, -2.02, -1.72, "#A88058", "wood", skip="b")
        struts(a, [(0, s * 1.0, -.05), (0, s * 1.0, -.05)], [(-.52, s * .86, -.58), (.52, s * .86, -.58)], .045, "#C9CDCC", 5)
    struts(a, [(0, -1.12, 0)], [(0, 1.12, 0)], .06, "#C9CDCC", 6)
    a.B(-.36, .36, -1.075, -1.02, -2.05, -1.60, CREAM, "glaze", b=.02)              # 舱门
    a.b(.24, .28, -1.12, -1.07, -1.86, -1.76, "#8E9296", "steel")
    a.put(lathe([(.004, -.03), (.10, -.02), (.10, .02), (.004, .03)], 8).move(0, 0, -.80), "lamp", "#FFE9BC", 0)


def WHEEL(coll):
    a = Asm("WHEEL", 21, 0)
    with a.at(HUB):
        wheel_parts(a)
    a.out(coll, .4, at=tuple(HUB), props=dict(count=NG, radius=RW, axis="y", speed=.03, phase=-round(pi / 2, 5), period=720.0,
                                              tints=json.dumps(["#E8776A", "#F2C063", "#7FC0C6", "#F0ECE0", "#E9A3B4", "#8FA9D6"]), note="第 i 个挂点 = 轴心 + radius·(cos θ, 0, sin θ)，θ = phase + 2πi/count；吊舱原点放在挂点上、始终竖直。tints 只乘在 MAT_M13_Park_Cabin 上"))
    a = Asm("GONDOLA", 22, 0)
    p = HUB + A3(0, 0, -RW)
    with a.at(p):
        gondola(a)
    a.out(coll, .35, at=tuple(p), props=dict(of="WHEEL", note="原型；网页按 WHEEL 的 count / radius / phase 摆一圈"))


def WHEEL_base(coll):
    a = Asm("STAND_WHEEL", 23)
    r = a.rng
    c = HUB
    for s in SIDES:
        top = c + A3(0, s * 2.75, 0)
        feet = [A3(c[0] + e * 12.5, c[1] + s * 6.2, .4) for e in SIDES]
        for f in feet:
            struts(a, [f], [top], .46, "#F4F2EC", 10)
            a.put(T.cbox(r, f[0] - 1.3, f[0] + 1.3, f[1] - 1.1, f[1] + 1.1, -1.5, .55, .08), "stone", CONC, .03)
            a.solid(f[0] - 1.3, f[0] + 1.3, f[1] - 1.1, f[1] + 1.1, 0, .6)
            q = f + (top - f) * .04
            a.solid(q[0] - .7, q[0] + .7, q[1] - .6, q[1] + .6, 0, 2.4)
        L = lambda e, u: feet[e] + (top - feet[e]) * u
        for u in (.34, .62):
            struts(a, [L(0, u)], [L(1, u)], .17, "#F4F2EC", 7)
        struts(a, [L(0, .34), L(1, .34)], [L(1, .62), L(0, .62)], .08, "#F4F2EC", 5)
        a.put(lathe([(.004, -.62), (.95, -.60), (1.10, -.30), (1.10, .45), (.80, .62), (.004, .64)], 16).turn(pi / 2, 0, 0).move(*top), "glaze", TEAL, 0, smooth=True)
    for e in SIDES:                                                                # 前后两片腿之间
        struts(a, [A3(c[0] + e * 12.5 * .66, c[1] - 4.99, 9.4)], [A3(c[0] + e * 12.5 * .66, c[1] + 4.99, 9.4)], .13, "#F4F2EC", 6)
    # 上客平台：木板面，两头台阶做成缓坡，四周栏杆；顶上小棚
    x0, x1, y0, y1, z = c[0] - 6.2, c[0] + 6.2, c[1] - 4.4, c[1] + 2.4, .42
    a.put(T.cbox(r, x0, x1, y0, y1, -1.5, z - .02, .04), "stone", CONC, .02)
    a.put(K.sheet(lambda u, v: np.stack([x0 + .06 + (x1 - x0 - .12) * u, y0 + .06 + (y1 - y0 - .12) * v, 0 * u + z], 1), 8, 4, x1 - x0, y1 - y0), "wood", "#B8926A", 0, k=1 + r.normal(0, .03, 45))
    a.walk(rect(x0, x1, y0, y1, z), [(c[0] - 2.0, y0 - 2.6, 0), (c[0] + 2.0, y0 - 2.6, 0), (c[0] + 2.0, y0, z), (c[0] - 2.0, y0, z)])
    P = [(c[0] - 2.0, y0 - 2.6, .03), (c[0] + 2.0, y0 - 2.6, .03), (c[0] + 2.0, y0, z - .01), (c[0] - 2.0, y0, z - .01)]
    a.put(T.slab(P, .30), "stone", "#D0CBBE", .02)
    for p, q in (((x0, y0), (c[0] - 2.1, y0)), ((c[0] + 2.1, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1))):
        rail_fence(a, (*p, z), (*q, z), 1.02, TEAL, 1.6, (.2, .6, 1.0))
    a.solid(x0, x1, y0, y1, -1, z - .06)
    for e in SIDES:                                                                # 排队栏杆
        rail_fence(a, (c[0] + e * 1.2, y0 + .3, z), (c[0] + e * 1.2, y0 + 2.0, z), .95, "#C9CDCC", 1.7, (.55, 1.0))
    bx, by = c[0] - 4.6, y0 + 1.1                                                   # 操作亭
    a.B(bx - .8, bx + .8, by - .7, by + .7, z, z + 1.0, CORAL, "glaze", b=.04)
    for e in SIDES:
        for f in SIDES:
            a.B(bx + e * .74 - .05, bx + e * .74 + .05, by + f * .64 - .05, by + f * .64 + .05, z + 1.0, z + 2.3, CREAM, "glaze")
    a.put(PG.loft([[(bx - w, by - w * .9, zz), (bx + w, by - w * .9, zz), (bx + w, by + w * .9, zz), (bx - w, by + w * .9, zz)] for w, zz in ((1.05, z + 2.26), (1.10, z + 2.36), (.55, z + 2.78), (.10, z + 2.95))]), "glaze", TEAL, 0)
    a.b(bx - .60, bx + .60, by - .74, by - .50, z + 1.0, z + 1.12, "#5A5C60", "glaze")
    a.solid(bx - .8, bx + .8, by - .7, by + .7, z, z + 2.3)
    # 门头：两根柱子挑一块「湖月」
    gy = y0 - 2.9
    for e in SIDES:
        pipe(a, [(c[0] + e * 2.7, gy, 0), (c[0] + e * 2.7, gy, 3.7)], .11, "#F4F2EC", 8)
        turn(a, [(.004, 0), (.18, .03), (.24, .20), (.18, .37), (.004, .42)], (c[0] + e * 2.7, gy, 3.66), "#F2CF7E", "glaze", 10)
        a.solid(c[0] + e * 2.7 - .15, c[0] + e * 2.7 + .15, gy - .15, gy + .15, 0, 3.7)
    a.B(c[0] - 2.6, c[0] + 2.6, gy - .08, gy + .08, 2.72, 3.62, "#3C4F7C", "glaze", b=.05)
    letters(a, "湖月", c[0] + .25, 2.82, .70, gy - .13, BUTTER, .05)
    a.put(lathe([(.004, -.03), (.30, -.03), (.30, .03), (.004, .03)], 18).turn(pi / 2, 0, 0).move(c[0] - 1.75, gy - .10, 3.17), "lamp", "#FBE7B2", 0)
    a.mk("lantern", (c[0], gy - .6, 3.0), reach=8.0)
    a.mk("lantern", tuple(c + A3(0, -4, 0)), reach=26.0)
    a.mk("folk", (c[0] + 3.2, y0 - 2.2, 0), 0)
    a.mk("folk", (bx + 1.5, by, z), pi)
    a.out(coll, .9)


# ============================================================================ 旋转木马「木馬」
CAR_C = A3(-24, 8, 0)
_horse = {}


def horse(a, coat, mane, saddle, blanket, pole=(0, 0)):
    """一匹跃起的木马，面朝 +X，马背中心在原点上方；原创造型：卷卷的浪花鬃毛和尾巴。"""
    ell = lambda x, z, ry, rz, n=8, tilt=0.0: np.stack([x + np.sin(np.arange(n) * TAU / n) * rz * tilt, -ry * np.cos(np.arange(n) * TAU / n), z + rz * np.sin(np.arange(n) * TAU / n)], 1)
    body = [ell(-.60, .02, .05, .07), ell(-.56, .03, .13, .15), ell(-.42, .03, .19, .20), ell(-.15, -.01, .185, .195), ell(.12, -.02, .185, .20), ell(.34, .03, .17, .21, tilt=.2), ell(.47, .10, .11, .15, tilt=.35)]
    kw = dict(smooth=True)
    a.put(PG.loft(body), "glaze", coat, 0, **kw)
    a.put(K.tube([(.32, 0, .08), (.46, 0, .26), (.58, 0, .46), (.64, 0, .62)], [.175, .135, .105, .085], 7), "glaze", coat, 0, **kw)
    a.put(K.tube([(.56, 0, .66), (.66, 0, .67), (.80, 0, .58), (.93, 0, .48), (.97, 0, .45)], [.060, .092, .078, .055, .036], 7), "glaze", coat, 0, **kw)
    for s in SIDES:
        a.put(lathe([(.030, 0), (.026, .06), (.004, .13)], 4).turn(0, -.25, 0).move(.60, s * .045, .735), "glaze", coat, 0)
        a.put(lathe([(.004, -.014), (.016, 0), (.004, .014)], 5).turn(pi / 2, 0, 0).move(.735, s * .070, .635), "glaze", "#3A2E2C", 0)
        for P, R in (([(.34, s * .10, -.06), (.56, s * .12, -.14), (.60, s * .12, -.36), (.48, s * .12, -.46)], (.085, .058, .042, .040)),
                     ([(-.44, s * .11, -.02), (-.58, s * .13, -.22), (-.78, s * .13, -.34), (-.94, s * .13, -.50)], (.105, .070, .042, .040))) if s > 0 else (([(.34, s * .10, -.06), (.48, s * .12, -.24), (.70, s * .12, -.34), (.76, s * .12, -.48)], (.085, .058, .042, .040)),
                                                                                                                        ([(-.44, s * .11, -.02), (-.46, s * .13, -.26), (-.66, s * .13, -.42), (-.78, s * .13, -.60)], (.105, .070, .042, .040))):
            a.put(K.tube(P, R, 5, caps=False), "glaze", coat, 0, **kw)
            e, d = A3(*P[-1]), unit(A3(*P[-1]) - A3(*P[-2]))
            a.put(K.tube([e - d * .01, e + d * .09], [.046, .060], 5), "glaze", saddle, 0)
    for k in range(5):                                                             # 鬃毛：一卷卷的浪头
        q = k / 4
        p = A3(.30 + .34 * q, 0, .30 + .47 * q)
        a.put(K.tube([p + A3(.03, 0, .02), p + A3(-.06, .03 * (-1) ** k, .06), p + A3(-.12, .05 * (-1) ** k, .02), p + A3(-.11, .05 * (-1) ** k, -.06)], [.054, .058, .040, .008], 4), "glaze", mane, 0, **kw)
    a.put(K.tube([(-.58, 0, .10), (-.74, 0, .20), (-.90, .03, .10), (-.94, .05, -.12), (-1.06, .05, -.22)], [.05, .075, .080, .055, .008], 6), "glaze", mane, 0, **kw)
    pad = [ell(-.26, .02, .204, .218), ell(-.03, .015, .212, .226), ell(.20, .01, .202, .218)]
    p = PG.loft(pad, caps=False)
    a.put(p, "glaze", blanket, 0, nrm=unit((p.V - A3(0, 0, .01)) * A3(.05, 1, 1)), **kw)
    a.put(K.tube([(-.20, 0, .29), (-.13, 0, .245), (.02, 0, .235), (.12, 0, .29)], [.075, .10, .10, .05], 7), "glaze", saddle, 0, **kw)
    a.put(K.tube([(.44, .118, .18), (.50, 0, .06), (.44, -.118, .18)], .020, 4), "glaze", saddle, 0)
    a.put(K.tube([(.80, .076, .58), (.60, .112, .42), (.30, .10, .30)], .010, 3, caps=False), "glaze", saddle, 0)
    a.put(K.tube([(.80, -.076, .58), (.60, -.112, .42), (.30, -.10, .30)], .010, 3, caps=False), "glaze", saddle, 0)


def CAROUSEL(coll):
    c = CAR_C + A3(0, 0, .40)
    a = Asm("CAROUSEL", 31, 0)
    with a.at(c):
        n = 40                                                                     # 转盘：木地板一圈圈，外沿金边
        for r0, r1, col in ((1.4, 3.0, "#C79B68"), (3.0, 4.6, "#B98C5B"), (4.6, 6.7, "#C79B68")):
            t = np.arange(n) * TAU / n
            V = np.concatenate([np.stack([q * np.cos(t), q * np.sin(t), 0 * t], 1) for q in (r0, r1)])
            uv = np.concatenate([np.stack([t * 4, np.full(n, q)], 1) for q in (r0, r1)])
            F = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
            a.put(K.Piece(V, F, None, np.array([(uv[k][0] + (4 * TAU if (k % n) == 0 and i == n - 1 else 0), uv[k][1]) for i, f in enumerate(F) for k in f])), "wood", col, 0)
        turn(a, [(6.62, -.18), (6.78, -.16), (6.80, -.02), (6.70, .02), (6.6, .015)], (0, 0, 0), SUN, "glaze", n)
        # 中轴：八面镜框，一面画湖山、一面画浪
        m = 8
        t = pi / m + np.arange(m) * TAU / m
        R = 1.45
        for i in range(m):
            p, q = A3(R * cos(t[i]), R * sin(t[i]), 0), A3(R * cos(t[(i + 1) % m]), R * sin(t[(i + 1) % m]), 0)
            w = float(np.linalg.norm(q - p))
            with a.at(p, math.atan2((q - p)[1], (q - p)[0])):
                a.put(T.quad((0, 0, 0), (w, 0, 0), (w, 0, 4.42), (0, 0, 4.42), [(0, 0), (w, 0), (w, 4.4), (0, 4.4)]), "glaze", CREAM, 0)
                a.b(-.02, w + .02, -.09, 0, 3.86, 4.02, SUN, "glaze", skip="k")
                T.picture(a, ("scene_a", "scene_b")[i % 2], .14, w - .14, 1.05, 2.55, -.03, "signlit")
                for u0, u1, z0, z1 in ((.08, w - .08, .95, 1.05), (.08, w - .08, 2.55, 2.68), (.06, .14, .95, 2.68), (w - .14, w - .06, .95, 2.68)):
                    a.b(u0, u1, -.07, 0, z0, z1, SUN, "glaze", skip="k")
                a.b(.04, w - .04, -.05, 0, .06, .62, CORAL, "glaze", skip="k")
                a.bulb((w / 2, -.08, 3.05), .07)
        # 顶棚底面跟着转：扇形红白条
        n = 20
        t = np.arange(n + 1) * TAU / n
        for i in range(n):
            P = [(1.3 * cos(t[i]), 1.3 * sin(t[i]), 4.35), (1.3 * cos(t[i + 1]), 1.3 * sin(t[i + 1]), 4.35), (6.6 * cos(t[i + 1]), 6.6 * sin(t[i + 1]), 3.92), (6.6 * cos(t[i]), 6.6 * sin(t[i]), 3.92)]
            a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(), "glaze", (CREAM, "#E58A7C")[i % 2], 0, occ=.3)
            a.bulb((6.35 * cos(t[i] + pi / n), 6.35 * sin(t[i] + pi / n), 3.88), .06)
        r = a.rng
        coats = ["#FBF7EC", "#F3E6D2", "#E9C9B0", "#D9DDE2", "#C98F66", "#FBF7EC"]
        sad = [CORAL, TEAL, NAVY, "#8A5FA0", "#D98A2E"]
        for cnt, R, ph in ((9, 5.5, 0), (7, 3.6, .3)):
            for i in range(cnt):
                th = ph + i * TAU / cnt
                z = 1.12 + .20 * sin(i * 2.4 + R)
                p = (R * cos(th), R * sin(th))
                if (cnt, i) in ((7, 1), (7, 5)):                                       # 两辆贝壳座椅
                    with a.at((*p, 0), th + pi / 2):
                        for q, h in ((-.55, .95), (.55, .80)):
                            a.B(q - .07, q + .07, -.60, .60, .12, h + .12, ("#7FC0C6", "#E9A3B4")[q > 0], "glaze", b=.05)
                        for e in SIDES:
                            a.B(-.62, .62, e * .60 - .05, e * .60 + .05, .10, .62, CREAM, "glaze", b=.04)
                        a.B(-.50, .50, -.55, .55, .10, .46, "#C24F48", "cloth", b=.05)
                    a.mk("seat", (*p, .46), th + pi / 2, high=.46)
                    continue
                with a.at((*p, z), th + pi / 2):
                    horse(a, coats[(i * 3 + cnt) % 6], ["#8FC6D2", "#F2C063", "#E79AA8", "#FFFFFF"][(i + cnt) % 4], sad[(i * 2 + cnt) % 5], [SUN, "#7FC0C6", "#F3EAD6", "#E9A3B4"][(i * 3) % 4])
                struts(a, [(*p, .01)], [(*p, 4.12)], .026, SUN, 6)
    a.out(coll, .45, at=tuple(c), props=dict(axis="z", spin=.26, note="整个转盘（含木马、中轴、顶棚底面）绕 Z 转"))


def CAROUSEL_house(coll):
    a = Asm("HOUSE_CAROUSEL", 32)
    r = a.rng
    with a.at(CAR_C):
        turn(a, [(8.75, -1.5), (8.75, .12), (8.62, .16), (6.95, .16)], (0, 0, 0), "#D6CFC0", "stone", 40, False)
        turn(a, [(8.05, .16), (8.05, .30), (7.98, .33), (6.86, .33), (6.86, -.2)], (0, 0, 0), "#C9C1B0", "stone", 40, False)
        a.walk([tuple(p) + (.40,) for p in disc_poly(0, 0, 6.8, 20)])
        t = np.arange(21) * TAU / 20
        for i in range(20):
            for r0, z0, r1, z1 in ((9.0, 0, 8.6, .16), (8.6, .16, 8.05, .17), (8.05, .17, 7.7, .33), (7.7, .33, 6.8, .40)):
                a.walk([(r0 * cos(t[i]), r0 * sin(t[i]), z0), (r0 * cos(t[i + 1]), r0 * sin(t[i + 1]), z0), (r1 * cos(t[i + 1]), r1 * sin(t[i + 1]), z1), (r1 * cos(t[i]), r1 * sin(t[i]), z1)])
        m, R = 10, 7.75
        t = pi / m + np.arange(m) * TAU / m - pi / 2
        for i in range(m):
            p = A3(R * cos(t[i]), R * sin(t[i]), 0)
            q = A3(R * cos(t[(i + 1) % m]), R * sin(t[(i + 1) % m]), 0)
            turn(a, [(.30, .33), (.30, .50), (.19, .62), (.15, 3.5), (.26, 3.70)], p, "#F8F3E6", "glaze", 9)
            turn(a, [(.20, .72), (.20, .84)], p, SUN, "glaze", 9)
            a.solid(p[0] - .22, p[0] + .22, p[1] - .22, p[1] + .22, 0, 3.7)
            w = float(np.linalg.norm(q - p))
            with a.at(p, math.atan2((q - p)[1], (q - p)[0])):                          # 每一边：拱券、檐壁、花边
                for sgn, y in ((1, -.12), (-1, .12)):
                    u = np.linspace(0, 1, 11)
                    z = 3.05 + .62 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
                    V = np.concatenate([np.stack([u * w, np.full(11, y), z], 1), np.stack([u * w, np.full(11, y), np.full(11, 4.95)], 1)])
                    F = [(k, k + 1, 12 + k, 11 + k) for k in range(10)]
                    a.put(K.Piece(V, F if sgn > 0 else [f[::-1] for f in F]).box_uv(r), "glaze", "#F8F3E6", 0)
                u = np.linspace(0, 1, 11)
                z = 3.05 + .62 * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))
                V = np.concatenate([np.stack([u * w, np.full(11, -.13), z], 1), np.stack([u * w, np.full(11, .13), z], 1)])
                a.put(K.Piece(V, [(k, 11 + k, 12 + k, 1 + k) for k in range(10)]).box_uv(r), "glaze", SUN, 0)
                for z0, z1, y, col in ((3.98, 4.10, .20, SUN), (4.95, 5.12, .26, SUN), (5.12, 5.30, .18, "#F8F3E6")):
                    a.B(-.05, w + .05, -y, y, z0, z1, col, "glaze", b=.03)
                for k in range(6):                                                      # 檐壁上一溜浪花浮雕
                    x = w * (k + .5) / 6
                    hoop(a, (x, -.135, 4.30), .27, .034, SUN, "y", 6, 3, .1, pi - .1, "glaze")
                for k in range(7):
                    a.bulb((w * (k + .5) / 7, -.29, 5.04), .06)
            with a.at(p, t[i]):                                                     # 转角的方墩，把两边檐壁接严
                a.B(-.21, .21, -.21, .21, 3.62, 5.16, "#F8F3E6", "glaze", b=.03)
                a.B(-.27, .27, -.27, .27, 3.97, 4.11, SUN, "glaze", b=.02)
            turn(a, [(.10, 0), (.14, .06), (.07, .14), (.16, .30), (.10, .46), (.004, .62)], p + UP * 5.30, SUN, "glaze", 8)
        # 十坡顶：白底，每道脊一根金条
        Z0, Z1 = 5.22, 7.0
        P = np.stack([(R - .1) * np.cos(t), (R - .1) * np.sin(t), np.full(m, Z0)], 1)
        ap = A3(0, 0, Z1)
        for i in range(m):
            A_, B_ = P[i], P[(i + 1) % m]
            f = lambda u, v: A_ + np.outer(u * (1 - .95 * v), B_ - A_) + np.outer(v * .95, ap - A_)
            a.put(K.sheet(lambda u, v: A_ * 1 + np.outer(u * (1 - v * .95), B_ - A_) + np.outer(v * .95, ap - A_), 4, 3, w, 7.6), "corr", ("#F4F0E6", "#EFA79B")[i % 2], 0)
            struts(a, [A_ + UP * .03], [ap + (A_ - ap) * .05 + UP * .03], .055, SUN, 4)
        turn(a, [(.52, -.12), (.55, 0), (.40, .12), (.18, .22), (.12, .50), (.34, .72), (.42, .95), (.30, 1.18), (.08, 1.30), (.05, 1.7), (.004, 1.9)], (0, 0, Z1 - .02), SUN, "glaze", 14)
        # 入口牌
        with a.at((0, 0, 0)):
            a.B(-1.15, 1.15, -8.02, -7.90, 3.42, 4.02, "#B4634A", "glaze", b=.04)
            letters(a, "木馬", 0, 3.49, .46, -8.05, "#FBEBC4", .03)
        for i in range(m):                                                         # 柱间矮栏：正面两间空着让人进
            if i in (4, 9):
                continue
            p, q = A3(8.35 * cos(t[i]), 8.35 * sin(t[i]), .16), A3(8.35 * cos(t[(i + 1) % m]), 8.35 * sin(t[(i + 1) % m]), .16)
            rail_fence(a, p, q, .82, "#F8F3E6", 1.7, (.3, 1.0), pick_=.34)
        a.solid(-1.5, 1.5, -1.5, 1.5, .4, 4.3)
        a.mk("lantern", (0, -5.8, 3.7), reach=12.0)
        a.mk("lantern", (0, 5.8, 3.7), reach=12.0)
        a.mk("folk", (3.4, -10.2, 0), pi)
        a.mk("folk", (-2.6, -10.6, 0), pi)
    a.out(coll, .8)


# ============================================================================ 茶杯「花茶」
CUP_C = A3(15, 10, 0)


def CUPS(coll):
    c = CUP_C + A3(0, 0, .34)
    a = Asm("CUPS", 41, 0)
    PAL_ = ["#E08E93", "#7FC0C6", "#F2C063", "#9C8CC4", "#8DBB7E", "#E8A27A"]
    with a.at(c):
        n = 48                                                                     # 转盘：一朵大花，花瓣就是每只杯子的地盘
        t = np.arange(n + 1) * TAU / n
        rad = 4.9 + 1.0 * np.abs(np.cos(3 * t)) ** .7
        for i in range(n):
            k = int(round(t[i] / (TAU / 6) + 1e-6 + .5 / 8)) % 6
            q = lambda R_, j: (R_ * cos(t[j]), R_ * sin(t[j]), 0)
            a.put(K.Piece([q(1.9, i), q(rad[i], i), q(rad[i + 1], i + 1), q(1.9, i + 1)], [(0, 1, 2, 3)]).box_uv(), "glaze", K.srgb(PAL_[k]) * .5 + K.srgb("#FFFFFF") * .5, 0)
            a.put(K.Piece([q(rad[i], i), q(6.25, i), q(6.25, i + 1), q(rad[i + 1], i + 1)], [(0, 1, 2, 3)]).box_uv(), "glaze", "#F6EEDC", 0)
            a.put(K.Piece([(0, 0, 0), q(1.9, i), q(1.9, i + 1)], [(0, 1, 2)]).box_uv(), "glaze", "#F2CF7E", 0)
        turn(a, [(6.24, -.16), (6.36, -.14), (6.36, -.02), (6.24, .012)], (0, 0, 0), CORAL, "glaze", n)
        # 正中一把大茶壶
        turn(a, [(.62, 0), (.70, .06), (.66, .14), (1.02, .42), (1.18, .82), (1.10, 1.22), (.78, 1.56), (.52, 1.66), (.56, 1.72), (.50, 1.78)], (0, 0, 0), "#FBF6EA", "glaze", 22)
        turn(a, [(.54, 1.74), (.46, 1.86), (.24, 1.98), (.08, 2.02), (.15, 2.14), (.13, 2.26), (.004, 2.32)], (0, 0, 0), "#E08E93", "glaze", 18)
        a.put(K.tube([(.98, 0, .72), (1.42, 0, .90), (1.62, 0, 1.28), (1.86, 0, 1.52)], [.24, .17, .12, .10], 9), "glaze", "#FBF6EA", 0, smooth=True)
        a.put(K.tube([(-1.02, 0, 1.20), (-1.44, 0, 1.36), (-1.66, 0, 1.00), (-1.48, 0, .58), (-1.10, 0, .52)], .085, 8), "glaze", "#E08E93", 0, smooth=True)
        for k in range(5):                                                          # 壶身画的花
            for s in SIDES:
                th = k * TAU / 5
                a.put(lathe([(.004, .035), (.10, .02), (.13, -.02)], 7).turn(-s * pi / 2, 0, 0).move(.20 * cos(th), s * 1.17, .84 + .20 * sin(th)), "glaze", "#E9A3B4", 0)
        for s in SIDES:
            a.put(lathe([(.004, .06), (.08, .04), (.09, 0)], 7).turn(-s * pi / 2, 0, 0).move(0, s * 1.18, .84), "glaze", SUN, 0)
    b = a
    for i in range(6):
        th = i * TAU / 6
        p = c + A3(4.15 * cos(th), 4.15 * sin(th), .02)
        col = PAL_[i]
        with b.at(p, th):
            turn(b, [(.60, 0), (1.05, .03), (1.22, .10), (1.18, .12), (.55, .07)], (0, 0, 0), "#FBF6EA", "glaze", 16)
            m = 16                                                                 # 杯身：留一个缺口当门
            t = np.linspace(.42, TAU - .42, m + 1)
            pr = [(.52, .10), (.80, .26), (.98, .60), (1.04, .96), (1.09, 1.02), (1.02, 1.03), (.97, .94), (.90, .56), (.74, .30)]
            G = np.array([np.stack([R_ * np.cos(t), R_ * np.sin(t), np.full(m + 1, z)], 1) for R_, z in pr])
            V = G.reshape(-1, 3)
            w = m + 1
            F = [(j * w + q, j * w + q + 1, (j + 1) * w + q + 1, (j + 1) * w + q) for j in range(len(pr) - 1) for q in range(m)]
            nrm = []
            R_ = np.array([q[0] for q in pr])
            dz = np.gradient(np.array([q[1] for q in pr]))
            dr = np.gradient(R_)
            for j in range(len(pr)):
                nrm.append(np.stack([np.cos(t) * dz[j], np.sin(t) * dz[j], np.full(w, -dr[j])], 1))
            k = np.repeat([.95, 1, 1, 1, 1.05, 1.05, .85, .8, .75], w)
            b.put(K.Piece(V, F).box_uv(), "glaze", col, 0, k=k, smooth=True, nrm=unit(np.concatenate(nrm)))
            for e in (0, m):                                                         # 缺口两边封口
                P = V[[j * w + e for j in range(len(pr))]]
                f = tuple(range(len(pr)))
                b.put(K.Piece(P, [f[::-1] if e else f]).box_uv(), "glaze", CREAM, 0)
            G = np.array([np.stack([R_ * np.cos(t[2:-2]), R_ * np.sin(t[2:-2]), np.full(m - 3, z)], 1) for R_, z in ((.88, .52), (.52, .52), (.52, .16))])
            w = m - 3
            b.put(K.Piece(G.reshape(-1, 3), [(j * w + q, j * w + q + 1, (j + 1) * w + q + 1, (j + 1) * w + q) for j in range(2) for q in range(w - 1)]).box_uv(), "cloth", "#C9584C" if i % 2 else "#4F7FA3", 0)
            for e in (2, -3):                                                       # 坐凳两头的侧板
                o = A3(cos(t[e]), sin(t[e]), 0)
                P = [o * .52 + UP * .16, o * .72 + UP * .20, o * .90 + UP * .52, o * .52 + UP * .52]
                b.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(), "cloth", "#C9584C" if i % 2 else "#4F7FA3", 0)
            b.put(K.Piece([(.56 * cos(q), .56 * sin(q), .115) for q in np.arange(16) * TAU / 16], [tuple(range(16))]).box_uv(), "glaze", "#B9AE98", 0)
            turn(b, [(.06, .11), (.05, .70), (.32, .72), (.34, .75), (.30, .78), (.004, .78)], (0, 0, 0), CREAM, "glaze", 12)      # 中间的方向盘
            b.put(K.tube([(-1.02, 0, .84), (-1.36, 0, .86), (-1.46, 0, .58), (-1.22, 0, .36), (-.90, 0, .40)], .055, 7), "glaze", col, 0, smooth=True)
    a.out(coll, .45, at=tuple(c), props=dict(axis="z", spin=.39, note="转盘连同六只杯子、茶壶一起绕 Z 转"))
    b = Asm("STAND_CUPS", 48)
    with b.at(CUP_C):
        turn(b, [(7.6, -1.5), (7.6, .22), (7.5, .26), (6.42, .26), (6.42, -.1)], (0, 0, 0), "#D0C8B8", "stone", 40, False)
        b.solid(-4.6, 4.6, -4.6, 4.6, 0, .30)
        b.walk([tuple(p) + (.345,) for p in disc_poly(0, 0, 6.4, 20)])
        t = np.arange(21) * TAU / 20
        for i in range(20):
            for r0, z0, r1, z1 in ((8.1, 0, 7.5, .26), (7.5, .26, 6.4, .345)):
                b.walk([(r0 * cos(t[i]), r0 * sin(t[i]), z0), (r0 * cos(t[i + 1]), r0 * sin(t[i + 1]), z0), (r1 * cos(t[i + 1]), r1 * sin(t[i + 1]), z1), (r1 * cos(t[i]), r1 * sin(t[i]), z1)])
        for i in range(20):
            if i in (14, 15):                                                      # 朝 −Y 留门
                continue
            rail_fence(b, (7.3 * cos(t[i]), 7.3 * sin(t[i]), .26), (7.3 * cos(t[i + 1]), 7.3 * sin(t[i + 1]), .26), .86, "#FBF6EA", 2.4, (.3, 1.0), pick_=.40)
        for i in (0, 3, 6, 9, 12, 17):                                             # 一圈灯柱，拉着灯串到正中的旗杆
            p = A3(7.3 * cos(t[i]), 7.3 * sin(t[i]), 0)
            pipe(b, [p, p + UP * 4.0], .06, "#FBF6EA", 8)
            b.put(lathe([(.004, -.14), (.14, 0), (.004, .14)], 8).move(*(p + UP * 4.1)), "lamp", "#FFE9BC", 0)
        for s in SIDES:
            p = A3(s * 1.5, -7.75, 0)
            pipe(b, [p, p + UP * 3.3], .09, "#E08E93", 8)
            b.solid(p[0] - .12, p[0] + .12, p[1] - .12, p[1] + .12, 0, 3.3)
        b.B(-1.6, 1.6, -7.84, -7.68, 2.5, 3.24, "#E08E93", "glaze", b=.04)
        letters(b, "花茶", 0, 2.60, .54, -7.88, "#FFF7EC", .04)
        b.mk("lantern", (0, -6.8, 3.0), reach=10.0)
        b.mk("folk", (3.6, -9.3, 0), pi)
    b.out(coll, .8)


# ============================================================================ 小过山车「小波」
KID_C = [(-88, -50, 7), (-47, -50, 7), (-47, -34, 7), (-66, -34, 6), (-66, -21, 6), (-47, -21, 6), (-47, -12, 4.4), (-88, -12, 8)]
KID_H = [("S", 7, 1, 2.3), ("B", 7, .12, 2.0), ("B", 7, .42, 2.0), ("B", 7, .55, 2.6), ("B", 7, .97, 8.4), ("S", 0, .6, 9.0), ("S", 0, 1, 8.8), ("B", 0, .30, 4.0), ("B", 0, .50, 2.6), ("B", 0, .74, 5.6), ("S", 1, .5, 5.0), ("S", 2, .3, 2.6),
         ("B", 2, .5, 4.6), ("S", 3, .5, 4.0), ("S", 4, .5, 3.8), ("B", 4, .6, 2.4), ("S", 5, .5, 4.2), ("S", 6, .5, 4.0), ("B", 6, .2, 2.6), ("B", 6, .45, 3.8), ("B", 6, .75, 2.4)]
_kid = {}


def kid_track():
    if not _kid:
        t = Track(KID_C, KID_H, step=1.6, sig=(1.8, 1.9), vmin=2.0, loss=.022, glim=2.6, start=(-88, -21, 2.2))
        _kid["t"] = t
        print("小过山车：全长 %.0f m，最高 %.1f，竖向 %.1f…%.1f g，倾斜 ≤ %.0f°" % (t.L, t.Q[:, 2].max(), t.gv.min(), t.gv.max(), np.degrees(np.abs(t.roll).max())), flush=True)
    return _kid["t"]


def kid_posts():
    t = kid_track()
    out = []
    path = lambda q: -80 < q[0] < -43 and -30.4 < q[1] < -24.2
    for s in np.arange(3.0, t.L - 1, 4.6):
        s = next((s + d for d in (0, 1.2, -1.2, 2.2, -2.2, 3.2, -3.2) if not path(t.at(s + d)[0][0])), s)
        Q, T_, S_, U_ = [v[0] for v in t.at(s)]
        if -27 < Q[1] < -18 and Q[0] < -86:
            continue
        p = Q - U_ * .52
        if t.hits(p + (A3(p[0], p[1], 0) - p) * np.linspace(.1, 1, 14)[:, None], s, .9, -.6, 1.8):
            continue
        out.append((p, S_))
    return out


def boat_car(a, head=False, col="#4F9FC4"):
    """小波的车：一条条小船，头车是一只圆头圆脑的蓝鲸。+X 朝前，长 1.7。"""
    n = 12
    th = np.arange(n) * TAU / n
    sup = lambda v, e=.7: np.sign(v) * np.abs(v) ** e
    G = []
    for x, w, z0, z1 in ((-.78, .34, .22, .62), (-.70, .46, .14, .70), (-.2, .50, .12, .66), (.3, .50, .12, .66), (.66, .44, .16, .74), (.78, .30, .26, .70)):
        G.append(np.stack([np.full(n, x), -w * sup(np.cos(th)), (z0 + z1) / 2 + (z1 - z0) / 2 * sup(np.sin(th))], 1))
    a.put(PG.loft(G), "glaze", col, 0, smooth=True)
    a.B(-.50, .46, -.36, .36, .60, .70, "#3E4A5C", "glaze", b=.02)
    a.puff(-.44, .10, -.32, .32, .66, .80, "#C9584C", "cloth", 1, .3)
    a.puff(-.56, -.42, -.32, .32, .68, 1.14, "#C9584C", "cloth", 1, .3)
    pipe(a, [(.36, -.30, .66), (.34, -.30, .92), (.34, .30, .92), (.36, .30, .66)], .022, BUTTER, 5)
    for s in SIDES:
        a.b(-.74, .74, s * .505 - .012, s * .505 + .012, .40, .48, "#FBF6EA", "glaze")
        for x in (-.5, .5):
            a.put(lathe([(.004, -.03), (.10, -.03), (.10, .03), (.004, .03)], 8).turn(pi / 2, 0, 0).move(x, s * .38, .10), "steel", "#3B3A3E", 0)
    if head:
        G = []
        for x, w, z0, z1 in ((.74, .46, .14, .78), (.98, .52, .10, .92), (1.24, .46, .12, .92), (1.44, .30, .22, .78), (1.52, .10, .40, .60)):
            G.append(np.stack([np.full(n, x), -w * sup(np.cos(th), .9), (z0 + z1) / 2 + (z1 - z0) / 2 * sup(np.sin(th), .9)], 1))
        a.put(PG.loft(G), "glaze", col, 0, smooth=True)
        for s in SIDES:
            a.put(lathe([(.004, .05), (.055, .035), (.07, 0)], 8).turn(-s * pi / 2, 0, 0).move(1.20, s * .455, .60), "glaze", "#FFFFFF", 0)
            a.put(lathe([(.004, .02), (.034, .01), (.036, 0)], 7).turn(-s * pi / 2, 0, 0).move(1.215, s * .503, .60), "glaze", "#2B2B33", 0)
            a.put(K.tube([(.90, s * .48, .30), (.80, s * .70, .22), (.62, s * .80, .20)], [.09, .06, .01], 6), "glaze", col, 0, smooth=True)
        a.put(K.tube([(1.40, -.24, .36), (1.52, 0, .32), (1.40, .24, .36)], .018, 4), "glaze", "#FBF6EA", 0)
        a.put(K.tube([(1.12, 0, .88), (1.12, 0, 1.16), (1.02, 0, 1.26)], [.03, .03, .05], 5), "glaze", "#CFEFF2", 0)
        a.put(K.tube([(1.12, 0, 1.12), (1.22, 0, 1.26)], [.03, .05], 5), "glaze", "#CFEFF2", 0)


def KIDS(coll):
    t = kid_track()
    a = Asm("KIDS", 51)
    rails(a, t, .74, .045, .075, .46, 1.0, "#5FB0CE", "#F6F1E2", 4, webs=False)
    for p, S_ in kid_posts():
        foot = A3(p[0], p[1], -.6)
        struts(a, [foot], [p - UP * .02], .10, "#F2C063", 7)
        struts(a, [p + S_ * .34 + UP * .02], [p - S_ * .34 + UP * .02], .07, "#F2C063", 5)
        a.put(T.box(p[0] - .32, p[0] + .32, p[1] - .32, p[1] + .32, -.6, .10, "b", .4, a.rng), "stone", CONC, .04)
    a.out(coll, .5, props=dict(t.props([t.index((-88, -28, 3)), int(np.argmax(t.Q[:, 2]))], [0, t.index((-88, -24, 2))], [t.index((-80, -12, 2.4)), t.n - 1]), of="小波"))
    for k in range(4):
        i = 5
        s = i * t.ds - k * 1.78
        Q, T_, S_, U_ = [v[0] for v in t.at(s)]
        b = Asm("KIDS_car_%d" % k, 52 + k, 0)
        yaw = math.atan2(T_[1], T_[0])
        with b.at(Q, yaw):
            boat_car(b, k == 0, ["#4F9FC4", "#F2C063", "#E08E93", "#8DBB7E"][k])
        b.out(coll, .3, at=tuple(Q), yaw=yaw, props=dict(on="KIDS", index=k, gap=1.78, s=round(float(s), 3)))
    a = Asm("KIDS_station", 57)                                                     # 站台在西边直段，朝东开
    r = a.rng
    x0, x1, y0, y1, z = -87.1, -82.6, -27.0, -17.6, 2.05
    a.put(T.cbox(r, x0, x1, y0, y1, -1.5, z - .02, .04), "stone", "#D6E3E4", .02)
    a.put(K.sheet(lambda u, v: np.stack([x0 + .05 + (x1 - x0 - .1) * u, y0 + .05 + (y1 - y0 - .1) * v, 0 * u + z], 1), 4, 7, x1 - x0, y1 - y0), "wood", "#C2A078", 0)
    a.solid(x0, x1, y0, y1, 0, z - .03)
    n = 12
    for i in range(n - 1):                                                         # 台阶朝 +X
        zz = z - z / n * (i + 1)
        a.b(x1 + .30 * i, x1 + .30 * (i + 1), -24.2, -20.4, zz - .2 if zz > .4 else -.1, zz, CONC, "stone", wear=.5)
    a.walk(rect(x0, x1, y0, y1, z), [(x1, -24.2, z), (x1 + .3 * n, -24.2, 0), (x1 + .3 * n, -20.4, 0), (x1, -20.4, z)])
    for y in (-24.2, -20.4):
        rail_fence(a, (x1, y, z), (x1 + .3 * (n - 1), y, .18), .95, "#F2C063", 1.6, (.5, 1.0))
        T.beam(a, (x1, y, z - .16), (x1 + .3 * (n - 1), y, .03), .08, .34, "trim", "#5FB0CE", warp=0)
    for i in range(3):
        h = z * (1 - (i + 1) / 4)
        a.solid(x1 + 3.3 * i / 4, x1 + 3.3 * (i + 1) / 4, -24.1, -20.5, 0, h)
    for p, q in (((x1, y0), (x1, -24.2)), ((x1, -20.4), (x1, y1)), ((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))):
        rail_fence(a, (*p, z), (*q, z), .95, "#F2C063", 1.6, (.5, 1.0), pick_=.24)
    for y in np.linspace(y0 + .4, y1 - .4, 4):
        for x in (x0 + .35, x1 - .3):
            pipe(a, [(x, y, z), (x, y, z + 2.75)], .07, "#F6F1E2", 8)
    m = 10                                                                         # 顶棚：一道道起伏的浪，蓝白相间
    for i in range(m):
        ya, yb = y0 - .5 + (y1 - y0 + 1) * i / m, y0 - .5 + (y1 - y0 + 1) * (i + 1) / m
        u = np.linspace(0, 1, 9)
        f = lambda y: np.stack([-89.6 + (x1 + .7 + 89.6) * u, np.full(9, y), z + 2.95 + .22 * np.sin(u * 2 * TAU)], 1)
        V = np.concatenate([f(ya), f(yb)])
        F = [(k, k + 1, 10 + k, 9 + k) for k in range(8)]
        a.put(K.Piece(V, F).box_uv(), "corr", ("#F6F1E2", "#6FB9D4")[i % 2], 0)
        a.put(K.Piece(V - UP * .06, [g[::-1] for g in F]).box_uv(), "trim", "#E3DED0", 0)
    for y in (y0 - .5, y1 + .5):
        P = np.stack([-89.6 + (x1 + .7 + 89.6) * np.linspace(0, 1, 17), np.full(17, y), z + 2.93 + .22 * np.sin(np.linspace(0, 1, 17) * 2 * TAU)], 1)
        pipe(a, P, .06, "#5FB0CE", 5)
    for x in (-89.6, x1 + .7):
        a.b(x - .05, x + .05, y0 - .55, y1 + .55, z + 2.86, z + 2.98, "#5FB0CE", "trim")
    for y in np.linspace(y0 + .4, y1 - .4, 4):
        pipe(a, [(-89.2, y, 0), (-89.2, y, z + 2.9)], .07, "#F6F1E2", 8)
    with a.at((x1 + .82, -22.3, 0), pi / 2):
        a.B(-1.7, 1.7, -.08, .08, 4.46, 5.30, "#4F9FC4", "glaze", b=.05)
        letters(a, "小波", 0, 4.57, .62, -.13, "#FFF9EA", .05)
        for s in SIDES:
            struts(a, [(s * 1.3, .1, 4.7)], [(s * 1.3, .9, 4.86)], .03, "#F6F1E2", 4)
    a.mk("lantern", (-84.6, -22.3, 4.6), reach=9.0)
    a.mk("folk", (-83.6, -21.0, z), pi / 2)
    a.mk("folk", (-77.5, -25.0, 0), -pi / 2)
    a.out(coll, .8)


# ============================================================================ 园子里的小件（两处景点共用）
def flowers(a, C, N, R, rgb, kind=None, sway=.02, occ=.15, tilt=.35):
    """一批小花：每朵一片，画好的花瓣（图集里的 petunia / daisy / cosmos / marigold），颜色用顶点色染。"""
    C = np.asarray(C, float).reshape(-1, 3)
    n, r = len(C), a.rng
    if not n:
        return
    N = unit(unit(np.broadcast_to(np.asarray(N, float), (n, 3))) + r.normal(0, tilt, (n, 3)))
    R, sway, rgb = np.broadcast_to(np.asarray(R, float), (n,)), np.broadcast_to(np.asarray(sway, float), (n,)), np.broadcast_to(np.asarray(rgb, float), (n, 3))
    D = rand_side(r, N)
    kinds = [kind] if isinstance(kind, str) else list(kind or ("petunia", "daisy", "cosmos", "marigold"))
    pick_ = r.integers(0, len(kinds), n)
    for q, name in enumerate(kinds):
        i = pick_ == q
        cards(a, name, C[i], D[i], np.cross(D[i], N[i]), R[i] * 2.35, R[i] * 2.35, rgb[i], nrm=unit(N[i] * .5 + UP * .7), sway=0.0, occ=occ, tone=(.94, 1.06), root=.5)
        a.sw[-1] = np.repeat(sway[i], 4) if i.any() else a.sw[-1]


def sprigs(a, C, N, L, W, rgb=None, kind=("spray_0", "spray_1"), sway=.02, occ=.25, up=.55, tone=(.62, 1.10)):
    """一批带叶的小枝：从 C 往 N 偏上的方向长出去。灌木、绿篱、花坛的叶子都用它。"""
    C = np.asarray(C, float).reshape(-1, 3)
    n, r = len(C), a.rng
    if not n:
        return
    N = unit(np.broadcast_to(np.asarray(N, float), (n, 3)))
    D = unit(N + UP * up + r.normal(0, .28, (n, 3)))
    L, W = np.broadcast_to(np.asarray(L, float), (n,)), np.broadcast_to(np.asarray(W, float), (n,))
    kinds = [kind] if isinstance(kind, str) else list(kind)
    pick_ = r.integers(0, len(kinds), n)
    for q, name in enumerate(kinds):
        i = pick_ == q
        cards(a, name, C[i], D[i], rand_side(r, D[i]) if i.any() else D[i], L[i], W[i], None if rgb is None else np.broadcast_to(rgb, (n, 3))[i], nrm=unit(N[i] + UP * .35), sway=sway, occ=occ, tone=tone)


def mound(a, f, nu, nv, col, wave=.10, mat="leaf"):
    """花坛里叶子的底：一张起伏的叶面。f(u, v) → 点。"""
    p = K.sheet(f, nu, nv, 1, 1)
    p.V[:, 2] += wave * .5 * (noise(p.V[:, 0] * 2.1, p.V[:, 1] * 2.1, 3) + noise(p.V[:, 0] * 5.0 + 3, p.V[:, 1] * 5.0, 4))
    p.uv = np.array([p.V[i][:2] for g in p.F for i in g])
    a.put(p, mat, col, 0, k=1 + .25 * noise(p.V[:, 0] * 1.7, p.V[:, 1] * 1.7, 5), smooth=True, occ=.5)
    return p


noise = Y.noise


def bed_box(a, x0, x1, y0, y1, h, pal, dens=.62, rim=CONC, t=.14, z=0.0, mix=None):
    """方花坛：石沿、土、一片混种的花境。"""
    for p, q, w_, d_ in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        a.B(p, q, w_, d_, z - .3, z + h, rim, "stone", b=.02)
    X0, X1, Y0, Y1 = x0 + t * .6, x1 - t * .6, y0 + t * .6, y1 - t * .6
    border(a, X0 + .05, X1 - .05, Y0 + .05, Y1 - .05, z + h, mix or [("marigold", pal[:1]), ("cosmos", pal[1:2] or pal), ("daisy", pal[2:3] or pal), ("lav", ["#7E6CC8", "#9A86D6"])], dens)
    a.put(T.poly(rect(X0, X1, Y0, Y1, z + h - .05)), "rock", SOIL, 0)
    a.solid(x0, x1, y0, y1, z - .2, z + h)


smooth = K.smoothstep


def hedge(a, p0, p1, h=1.2, w=.62, col="#5E9440", solid=True, cards=2.2, seg=1.4):
    """一溜修剪过的绿篱：起伏的叶面断面，外面再插些叶片打散轮廓。"""
    p0, p1 = A3(*p0[:2], 0), A3(*p1[:2], 0)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    if L < .2:
        return
    n = max(1, int(round(L / seg)))
    with a.at(tuple(p0), math.atan2(d[1], d[0])):
        sec = np.array([(-w / 2 * .86, -.15), (-w / 2, h * .35), (-w / 2 * .96, h * .82), (-w / 2 * .62, h), (w / 2 * .62, h), (w / 2 * .96, h * .82), (w / 2, h * .35), (w / 2 * .86, -.15)])
        xs = np.linspace(0, L, n + 1)
        j = a.rng.normal(0, .028, (n + 1, 8, 2))
        G = np.stack([np.repeat(xs[:, None], 8, 1), sec[None, :, 0] + j[..., 0], sec[None, :, 1] + j[..., 1] * (sec[None, :, 1] > .3)], -1)
        q = G.reshape(-1, 3)
        F = [(i * 8 + k, i * 8 + k + 1, i * 8 + 9 + k, i * 8 + 8 + k) for i in range(n) for k in range(7)] + [tuple(range(8)), tuple(n * 8 + k for k in range(7, -1, -1))]
        c, s = np.cumsum(np.r_[0, np.linalg.norm(np.diff(sec, axis=0), axis=1)]), a.rng.uniform(0, 3)
        uv = np.array([(q[i][0] + s, c[i % 8]) if len(f) == 4 else (q[i][1] + s, q[i][2]) for f in F for i in f])
        nn = np.repeat(np.tile(unit(np.array([(0, -1, .1), (0, -1, .2), (0, -.8, .7), (0, -.3, 1), (0, .3, 1), (0, .8, .7), (0, 1, .2), (0, 1, .1)])), (n + 1, 1))[None], 1, 0)[0]
        a.put(K.Piece(q, F, None, uv), "leaf", col, 0, k=np.tile([.62, .82, 1.0, 1.12, 1.12, 1.0, .82, .62], n + 1) * (1 + .10 * noise(q[:, 0] * .8, q[:, 2] * 2 + q[:, 1], 6)), smooth=True, nrm=nn, occ=.5)
        m = int(L * cards)
        if m:
            x, e = a.rng.uniform(0, L, m), a.rng.choice([-1.0, 1.0], m)
            z = a.rng.uniform(.55, 1.02, m) * h
            C = np.stack([x, e * w / 2 * np.where(z > h * .9, a.rng.uniform(0, .8, m), 1.0), z], 1)
            sprigs(a, C - np.stack([0 * x, e, 0 * x], 1) * .10 - UP * .06, np.stack([0 * x, e, .3 + 0 * x], 1), a.rng.uniform(.22, .32, m), a.rng.uniform(.18, .26, m), pick(a.rng, ["#6A9C4C", "#7DB058", "#5C8C45"], m, .05), sway=.012, occ=.1)
        if solid:
            a.solid(0, L, -w / 2, w / 2, 0, h)


def shrub(a, x, y, r, h=None, core="#3F6330", n=None, bloom=None, z=0.0, kind=("spray_0", "spray_1"), tint=None):
    """灌木：看不见的暗芯，外面一层层带叶的小枝；bloom 给花色。"""
    h = h or r * 1.5
    c = A3(x, y, z + h * .42)
    Y.orb(a, c, (r * .74, r * .74, h * .44), core, 7, 4, .06, "leaf", low=-.8, shade=.45, occ=.6)
    n = n or int(34 + 44 * r)
    d = Y.ball_dirs(a.rng, n, -.42, .42)
    k = .74 + .36 * np.clip(d[:, 2] * .7 + .4, 0, 1)
    g = pick(a.rng, tint or ["#6A9C4C", "#5C8C45", "#7DB058"], n, .06) * k[:, None]
    q = min(1.35, .62 + r * .75)
    sprigs(a, c + d * A3(r, r, h * .58) * a.rng.uniform(.46, .66, n)[:, None], d, a.rng.uniform(.30, .42, n) * q, a.rng.uniform(.26, .36, n) * q, g, kind)
    if bloom:
        m = int(n * .55)
        d = Y.ball_dirs(a.rng, m, -.1, .5)
        flowers(a, c + d * A3(r, r, h * .60) * 1.06, d, a.rng.uniform(.040, .058, m), pick(a.rng, bloom, m, .05))


def bench(a, x, y, yaw=0.0, L=1.7, wood="#B98D5E", iron="#4E5A5E", back=True):
    """公园长椅：铸铁脚、木条面。朝 −Y 坐。"""
    with a.at((x, y, 0), yaw):
        for v in (-.17, -.01, .15):
            a.B(-L / 2, L / 2, v - .068, v + .068, .405, .445, wood, "wood", b=.012)
        if back:
            for z, v in ((.62, .255), (.78, .295)):
                a.b(-L / 2, L / 2, v - .018, v + .018, z - .062, z + .062, wood, "wood", wear=.5)
        for u in (-L / 2 + .22, L / 2 - .22):
            struts(a, [(u, -.20, -.1), (u, .17, -.1), (u, -.24, .39)] + ([(u, .17, .39)] if back else []), [(u, -.17, .40), (u, .17, .40), (u, .20, .39)] + ([(u, .315, .86)] if back else []), .024, iron, 4)
        a.solid(-L / 2, L / 2, -.24, .30 if back else .24, 0, .45)
        for u in (-.42, .42):
            a.mk("seat", (u, -.02, .445), 0, high=.445)


def globe_lamp(a, x, y, h=3.7, col="#5E9C93", yaw=0.0):
    """三头路灯：青灰铸铁杆，三只白玻璃球。只做一份原型，铺出去用，所以舍得做细。"""
    with a.at((x, y, 0), yaw):
        turn(a, [(.20, 0), (.20, .06), (.165, .10), (.165, .16), (.115, .22), (.10, .56), (.115, .60), (.075, .68), (.055, .74), (.048, h * .70), (.075, h * .715), (.080, h * .735), (.045, h * .755), (.034, h)], (0, 0, 0), col, "glaze", 12)
        pts = [(0, h)]
        for s in SIDES:
            u = np.linspace(0, 1, 8)
            pipe(a, np.stack([s * (.04 + .38 * u), 0 * u, h * .755 + .10 * np.sin(u * pi * 1.1) - .10 * np.sin(u * pi * 2) + .18 * u ** 3], 1), .022, col, 6)
            struts(a, [(s * .04, 0, h * .70)], [(s * .24, 0, h * .765)], .014, col, 5)
            pts.append((s * .42, h * .755 + .15))
        for u, z in pts:
            turn(a, [(.03, -.02), (.06, .0), (.115, .035), (.135, .075), (.125, .085)], (u, 0, z), col, "glaze", 12)
            t = np.linspace(-1.05, pi / 2 - .02, 8)
            a.put(lathe([(.165 * cos(q), .165 * sin(q) + .21) for q in t], 12).move(u, 0, z), "lamp", "#FFF6E2", 0, smooth=True)
            turn(a, [(.035, .37), (.02, .40), (.004, .43)], (u, 0, z), col, "glaze", 8)
        a.solid(-.12, .12, -.12, .12, 0, h * .7)
        a.mk("lantern", (0, 0, h + .1), reach=9.0)


def garland(a, p0, p1, sag, pal, step=.62, sz=.34):
    """彩旗：一根细绳垂下来，挂一溜三角旗，跟着风动。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    n = max(4, int(L / step))
    u = np.linspace(0, 1, n + 1)
    P = p0 + np.outer(u, p1 - p0) - np.outer(4 * sag * u * (1 - u), UP)
    a.put(K.tube(P[::2] if n % 2 == 0 else P, .008, 3, caps=False), "steel", "#EDE7D8", 0)
    d = unit((p1 - p0) * A3(1, 1, 0))
    for i in range(n):
        m = (P[i] + P[i + 1]) / 2
        V = [m - d * sz * .45, m + d * sz * .45, m - UP * sz]
        a.put(K.Piece(V, [(0, 2, 1)]).box_uv(), "cloth", pal[i % len(pal)], .02, sway=[.02, .02, .09], occ=.1)


FLAGS = [CORAL, "#F2C063", "#7FC0C6", "#F6EFDF", "#8DBB7E", "#E9A3B4"]


def parasol(a, x, y, cols, r=1.45, h=2.45, table=True):
    """遮阳伞和小圆桌，四只圆凳。"""
    n = 8
    pipe(a, [(x, y, 0), (x, y, h)], .026, "#E9E4D6", 6)
    t = np.arange(n) * TAU / n + pi / n
    for i in range(n):
        q0, q1 = t[i], t[(i + 1) % n]
        A_, B_ = A3(x + r * cos(q0), y + r * sin(q0), h - .52), A3(x + r * cos(q1), y + r * sin(q1), h - .52)
        ap = A3(x, y, h + .04)
        m0, m1 = ap * .45 + A_ * .55 + UP * .08, ap * .45 + B_ * .55 + UP * .08
        a.put(K.Piece([ap, m0, m1, A_, B_, A_ - UP * .16, B_ - UP * .16], [(0, 1, 2), (1, 3, 4, 2), (3, 5, 6, 4)]).box_uv(), "cloth", cols[i % len(cols)], .01, sway=[0, 0, 0, .01, .01, .03, .03], occ=.2)
    if table:
        turn(a, [(.26, 0), (.24, .05), (.04, .08), (.035, .68)], (x, y, 0), "#8E9296", "glaze", 9)
        turn(a, [(.44, .69), (.46, .71), (.45, .735), (.004, .735)], (x, y, 0), "#F3EAD6", "glaze", 14)
        for k in range(4):
            th = k * pi / 2 + .5
            p = (x + .82 * cos(th), y + .82 * sin(th), 0)
            turn(a, [(.15, 0), (.13, .41), (.19, .43), (.004, .47)], p, cols[k % len(cols)], "glaze", 8)
            a.mk("seat", (p[0], p[1], .47), th + pi / 2 + pi, high=.47)
        a.solid(x - .42, x + .42, y - .42, y + .42, 0, .75)


def flower_box(a, x0, x1, y, z, pal, n=16):
    """窗下的木花箱：三块板，叶枝往外垂，开一排花。墙面局部坐标，y 是箱子靠外的一面。"""
    r = a.rng
    a.B(x0, x1, y, y + .22, z, z + .20, "#8A6242", "wood", b=.012)
    for x in (x0 + .12, x1 - .12):
        a.b(x - .02, x + .02, y + .10, y + .30, z - .10, z, "#5E4A3E", "wood", skip="k")
    m = max(6, int((x1 - x0) * 9))
    C = np.stack([r.uniform(x0 + .05, x1 - .05, m), np.full(m, y + .10), np.full(m, z + .15)], 1)
    D = unit(np.stack([r.normal(0, .5, m), r.uniform(-1.1, .1, m), r.uniform(.1, 1.0, m)], 1))
    cards(a, "spray_1", C, D, rand_side(r, D), r.uniform(.20, .30, m), r.uniform(.18, .26, m), pick(r, ["#6FA050", "#83B45E"], m), nrm=unit(D + UP * .5), sway=.015, occ=.3, tone=(.62, 1.1))
    m = int((x1 - x0) * n)
    P = np.stack([r.uniform(x0 + .04, x1 - .04, m), y + .10 - r.uniform(0, .20, m), z + .20 + r.uniform(-.06, .16, m)], 1)
    flowers(a, P, A3(0, -.8, .6), r.uniform(.034, .048, m), pick(r, pal, m, .05), ("petunia", "cosmos"), sway=.015)


def potted(a, x, y, r=.26, h=.40, col="#B96F4E", bloom=("#F6E6D8", "#E9A3B4"), z=0.0):
    turn(a, [(r * .72, 0), (r * .96, h * .80), (r * 1.10, h * .82), (r * 1.10, h), (r * .92, h), (r * .88, h * .86)], (x, y, z), col, "stone", 11)
    shrub(a, x, y, r * 1.25, r * 1.9, bloom=list(bloom), n=22, z=z + h * .80)
    a.solid(x - r, x + r, y - r, y + r, z, z + h)


def gazebo(a, x, y, R=2.7):
    """八角凉亭：木柱、弯撑、两层铁皮顶、一圈栏杆坐凳，朝南朝北各开一口。"""
    r, n = a.rng, 8
    t = pi / n + np.arange(n) * TAU / n - pi / 2 - pi / n * 2
    turn(a, [(R + .45, -1.0), (R + .45, .10), (R + .38, .14), (.004, .14)], (x, y, 0), CONC, "stone", 8, False)
    a.walk([tuple(p) + (.14,) for p in disc_poly(x, y, R + .4, 8)])
    P = [A3(x + R * cos(q), y + R * sin(q), 0) for q in t]
    for i in range(n):
        p, q = P[i], P[(i + 1) % n]
        T.beam(a, p + UP * .14, p + UP * 2.75, .15, .15, "wood", "#A87E52", up=(0, 1, 0), bevel=.02)
        a.solid(p[0] - .1, p[0] + .1, p[1] - .1, p[1] + .1, 0, 2.7)
        T.beam(a, p + UP * 2.70, q + UP * 2.70, .12, .20, "wood", "#96703F")
        d = unit(q - p)
        for u, e in ((p, 1), (q, -1)):
            struts(a, [u + UP * 2.10 + d * e * .06], [u + UP * 2.62 + d * e * .52], .045, "#96703F", 4, "wood")
        if i not in (0, 4):                                                        # 坐凳和靠背格子
            c0, c1 = p + d * .10, q - d * .10
            nn = np.cross(d, UP)
            T.beam(a, c0 + UP * .56 - nn * .20, c1 + UP * .56 - nn * .20, .34, .05, "wood", "#B98D5E")
            for z in (.62, 1.02):
                T.beam(a, c0 + UP * z + nn * .02, c1 + UP * z + nn * .02, .05, .06, "wood", "#96703F")
            for k in range(6):
                u = c0 + (c1 - c0) * (k + .5) / 6 + nn * .02
                T.bar(a, u + UP * .20, u + UP * 1.0, .05, .025, "wood", "#A87E52", caps=False)
            a.fence(p, q, 1.05, .16, .1)
            m = (p + q) / 2 - nn * .22
            a.mk("seat", (m[0], m[1], .585), math.atan2(-nn[1], -nn[0]) + pi / 2, high=.445)
    for R0, z0, R1, z1 in ((R + .62, 2.72, .95, 3.72), (1.15, 3.92, .06, 4.62)):
        turn(a, [(R0 - .03, z0 - .05), (R0, z0), (R1, z1)], (x, y, 0), "#5E9C93", "corr", 8, False)
        Q = [(x + (R0 - .03) * cos(-q), y + (R0 - .03) * sin(-q), z0 - .04) for q in np.arange(8) * TAU / 8]
        a.put(K.Piece(Q, [tuple(range(8))]).box_uv(), "wood", "#C9A878", 0, occ=.4)
    turn(a, [(.95, 3.60), (.95, 3.94)], (x, y, 0), "#F3EAD6", "wall", 8, False)
    turn(a, [(.05, 4.58), (.13, 4.70), (.10, 4.86), (.004, 5.0)], (x, y, 0), SUN, "glaze", 8)
    a.mk("lantern", (x, y, 2.5), reach=9.0)


class Kit:
    """乐园里重复的小件（路灯、长椅、灌木、绿篱段、花境段、围栏段……）只存一份原型 CLUMP_park_<号>，位置记在 BED_park 的 at 里，和大石公園的花丛同一套铺法。
    碰撞盒和标记照样按每一件的位置写进包里。"""

    def __init__(self):
        self.idx, self.protos, self.at, self.reg = {}, [], [], []

    def put(self, host, key, fn, x, y, yaw=0.0, s=1.0, z=0.0, col=True):
        if key not in self.idx:
            self.idx[key] = len(self.protos)
            b = Asm("CLUMP_park_%d" % len(self.protos), 300 + len(self.protos), 0)
            fn(b)
            self.reg.append(b.reg)
            b.reg = []
            self.protos.append(b)
        k = self.idx[key]
        p = host.wp((x, y, z))
        self.at.append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 3), round(float(yaw + host.yaw()), 3), round(float(s), 3), k])
        with host.at((x, y, z), yaw):
            for q in self.reg[k]:
                if q[0] == "COL" and col:
                    host.reg.append(("COL", host.wp(q[1] * s), tuple(v * s for v in q[2]), q[3] + host.yaw()))
                elif q[0] == "MARK":
                    host.reg.append(("MARK", q[1], host.wp(q[2] * s), q[3] + host.yaw(), {**q[4], **({"high": q[4]["high"] * s} if "high" in q[4] else {})}))

    def run(self, host, keys, fn, p, q, L, h=0.0, w=.3, flip=False):
        """沿一条线一段接一段。keys 是几种原型轮着用；h > 0 时整条线只放一只碰撞盒。"""
        p, q = np.asarray(p[:2], float), np.asarray(q[:2], float)
        D = q - p
        n = max(1, int(round(np.linalg.norm(D) / L)))
        yaw = math.atan2(D[1], D[0])
        for i in range(n):
            c = p + D * (i + .5) / n
            k = keys[(i * 5 + len(self.at)) % len(keys)]
            self.put(host, k, lambda b, k=k: fn(b, k), c[0], c[1], yaw + (pi if flip and i % 2 else 0), float(np.linalg.norm(D)) / n / L, col=False)
        if h:
            host.fence(p, q, h, w)

    def out(self, coll, host):
        host.out(coll, .5, props=dict(at=json.dumps(self.at, separators=(",", ":")), count=len(self.at), kinds=json.dumps(list(self.idx), ensure_ascii=False), note="at=[x,y,z,yaw,缩放,原型号]，原型 CLUMP_park_<号>；一年四季都显示"))
        for k, b in enumerate(self.protos):
            p = A3(-30 + 4.0 * (k % 16), 84 + 4.0 * (k // 16), 0)                      # 原型错开摆在场地外
            b.V = [v + p for v in b.V]
            b.out(coll, .4, at=tuple(p), props=dict(of="BED_park", index=k, what=list(self.idx)[k]))
        print("   小件：%d 种原型，%d 处" % (len(self.protos), len(self.at)), flush=True)


KIT = None
MIX = dict(A=[("cosmos", ["#E98FB0", "#F4D6E0", "#C94F7C"]), ("lav", ["#6E62C4", "#8574CE"]), ("marigold", ["#F0A030", "#F2C040"]), ("daisy", ["#FBF7EC"])],
           B=[("lav", ["#C8405C", "#D85A6C"]), ("petunia", ["#F6F0E8", "#EFA9BC"]), ("cosmos", ["#F2C24A", "#EE9A3E"])],
           W=[("marigold", ["#E2594C", "#F0B54A"]), ("daisy", ["#F6E6D8"]), ("cosmos", ["#EE8E7C", "#F2C063"])], C=[("petunia", ["#8C7CC0", "#E9A3B4"]), ("lav", ["#7E6CC8", "#9A86D6"]), ("daisy", ["#F8F4EA"]), ("cosmos", ["#B79AD0", "#F0C4D4"])])
SEG_ = lambda b, k: border(b, -.66, .66, -.44, .44, 0, MIX[k[-2]], 1.45)                # 花境一段：1.3 × 0.9 m
HEDGE_ = dict(hedge_tall=lambda b: hedge(b, (-1.33, 0), (1.33, 0), 1.7, .9, solid=False, cards=3.2, seg=.9), hedge_tall2=lambda b: hedge(b, (-1.33, 0), (1.33, 0), 1.72, .92, solid=False, cards=3.2, seg=.9),
              hedge_low=lambda b: hedge(b, (-.83, 0), (.83, 0), .82, .55, "#6BA24A", solid=False, cards=5, seg=.8), hedge_low2=lambda b: hedge(b, (-.83, 0), (.83, 0), .80, .57, "#6BA24A", solid=False, cards=5, seg=.8))
hedges = lambda a, p, q, tall=False: KIT.run(a, ["hedge_tall", "hedge_tall2"] if tall else ["hedge_low", "hedge_low2"], lambda b, k: HEDGE_[k](b), p, q, 2.6 if tall else 1.6, 1.7 if tall else .8, .9 if tall else .55)
flowerbed = lambda a, p, q, mix: KIT.run(a, ["border_%s%d" % (mix, i) for i in range(2)], SEG_, p, q, 1.3, flip=True)


def fence_seg(b, k):
    struts(b, [(-1.2, 0, -.06)], [(-1.2, 0, 1.07)], .034, "#F3F1EA", 6, caps=1)
    for z in (.23, .61, 1.0):
        struts(b, [(-1.2, 0, z)], [(1.2, 0, z)], .026, "#F3F1EA", 4)


def bins(b):
    for k, c in enumerate(("#5E9C93", "#D9824F")):
        q = .52 * k - .26
        turn(b, [(.21, 0), (.23, .04), (.23, .76), (.255, .80), (.24, .90), (.10, .98), (.004, .99)], (q, 0, 0), c, "glaze", 12)
        b.b(q - .11, q + .11, -.242, -.20, .60, .70, "#3E4A5C", "glaze")
        b.B(q - .13, q + .13, -.236, -.215, .30, .48, "#F3EAD6", "glaze", b=.01)
    b.solid(-.51, .51, -.25, .25, 0, 1.0)


def tree(a, kind, x, y, h):
    a.mk("tree", (x, y, 0), 0, kind=kind, h=float(h))


# ============================================================================ 大门
GY = -60.0


def GATE(coll):
    a = Asm("GATE", 61)
    r = a.rng
    xt, half = 9.4, 1.15
    for s in SIDES:                                                                # 两座塔：珊瑚红墙裙、米白身、青色尖顶
        x = s * xt
        a.put(T.cbox(r, x - half - .15, x + half + .15, GY - half - .15, GY + half + .15, -1.5, .35, .04), "stone", CONC, .02)
        for t, yaw, L in T.sides(x - half, x + half, GY - half, GY + half).values():
            with a.at(t, yaw):
                T.wall(a, L, .35, 1.75, CORAL, (), "wall", 1.2)
                T.wall(a, L, 1.75, 6.9, "#F6EEDC", [(.75, 4.6, .8, 1.35)], "wall", 1.2)
                T.window(a, .75, 4.6, .8, 1.35, cell="warm", lit=True, frame=TEAL, panes=2, sill=True)
                a.B(-.08, L + .08, -.10, .02, 1.66, 1.90, SUN, "glaze", b=.03)
                a.B(-.14, L + .14, -.16, .02, 6.62, 6.90, TEAL, "glaze", b=.04)
                for k in range(3):                                                 # 墙裙上的浪花
                    hoop(a, (L * (k + .5) / 3, -.012, .62), .34, .032, "#FBE9DA", "y", 7, 3, .1, pi - .1, "glaze")
                for k in range(5):
                    a.bulb((L * (k + .5) / 5, -.20, 6.50), .07)
        a.solid(x - half - .1, x + half + .1, GY - half - .1, GY + half + .1, 0, 7)
        c = A3(x, GY, 6.9)
        turn(a, [(1.62, -.02), (1.66, .06), (1.18, .62), (.72, 1.50), (.36, 2.55), (.10, 3.45), (.05, 3.6)], c, TEAL, "corr", 12, False)
        a.put(K.Piece([(c[0] + 1.64 * cos(-q), c[1] + 1.64 * sin(-q), 6.89) for q in np.arange(12) * TAU / 12], [tuple(range(12))]).box_uv(), "wall", "#E6DDC8", 0)
        turn(a, [(.05, 3.5), (.16, 3.62), (.20, 3.78), (.12, 3.94), (.04, 4.0), (.03, 5.6)], c, SUN, "glaze", 8)
        P = [(c[0] + .02, GY, 12.45), (c[0] + 1.35, GY, 12.12), (c[0] + .02, GY, 11.75)]
        a.put(K.Piece(P, [(0, 2, 1)]).box_uv(), "cloth", CORAL, 0, sway=[0, .16, 0], occ=.1)
    # 拱形横梁：两片弧板夹一层，正面是深青底，上沿一排浪花
    x1 = xt - half
    lo = lambda x: 4.72 + .95 * (1 - (x / x1) ** 2)
    hi = lambda x: 6.55 + 1.35 * (1 - (x / x1) ** 2)
    u = np.linspace(-x1, x1, 25)
    for y, sg, col in ((GY - .42, 1, NAVY), (GY + .42, -1, "#5F8FA8")):
        V = np.concatenate([np.stack([u, np.full(25, y), lo(u)], 1), np.stack([u, np.full(25, y), hi(u)], 1)])
        F = [(k, k + 1, 26 + k, 25 + k) for k in range(24)]
        a.put(K.Piece(V, F if sg > 0 else [f[::-1] for f in F]).box_uv(r), "wall", col, 0)
    for f, up in ((lo, False), (hi, True)):
        V = np.concatenate([np.stack([u, np.full(25, GY - .42), f(u)], 1), np.stack([u, np.full(25, GY + .42), f(u)], 1)])
        F = [(k, k + 1, 26 + k, 25 + k) for k in range(24)]
        a.put(K.Piece(V, F if up else [g[::-1] for g in F]).box_uv(r), "wall", "#E6DDC8", 0)
        for y in (GY - .46, GY + .46):
            pipe(a, np.stack([u, np.full(25, y), f(u)], 1)[::2], .10, SUN, 5, "glaze")
    dz = lambda q: hi(q) - hi(0)
    letters(a, "青湾ゆうえんち", 0, 5.98, 1.30, GY - .60, "#FFF6E2", .17, w=.15, gap=1.40, bend=lambda q: (1.12 * ((1 - (q / x1) ** 2) - 1), math.atan(-2 * 1.12 * q / x1 ** 2)))
    for k in range(27):                                                            # 沿下沿一串灯
        q = -x1 + 2 * x1 * (k + .5) / 27
        a.bulb((q, GY - .56, lo(q) + .02), .08)
    for k in range(13):                                                            # 浪头：三层圆弧的剪影板，一高一低
        q = -x1 + .5 + (2 * x1 - 1.0) * k / 12
        rr = .78 if k % 2 == 0 else .62
        z0 = hi(q) - .06
        for j, (f, c) in enumerate(((1.0, "#F6EEDC"), (.74, "#7FC0C6"), (.48, "#F6EEDC"), (.24, TEAL))):
            for y, sg in ((GY - .20 - .035 * j, 1), (GY + .02 + .035 * j, -1)):
                th = np.linspace(0, pi, 11)
                V = np.vstack([np.stack([q + rr * f * np.cos(th), np.full(11, y), z0 + rr * f * np.sin(th)], 1)])
                a.put(K.Piece(V, [tuple(range(11)) if sg > 0 else tuple(range(10, -1, -1))]).box_uv(), "glaze", c, 0, occ=.2)
        th = np.linspace(0, pi, 11)
        V = np.concatenate([np.stack([q + rr * np.cos(th), np.full(11, y), z0 + rr * np.sin(th)], 1) for y in (GY - .20, GY + .02)])
        a.put(K.Piece(V, [(i, 11 + i, 12 + i, i + 1) for i in range(10)]).box_uv(), "glaze", "#F6EEDC", 0)
    # 正中的徽，正反两面：一轮日头，一座小山，一道浪
    cz = hi(0) + 1.28
    a.put(lathe([(1.24, -.12), (1.32, -.04), (1.32, .04), (1.24, .12)], 28).turn(pi / 2, 0, 0).move(0, GY - .10, cz), "glaze", SUN, 0)
    for yaw in (0, pi):
        with a.at((0, GY - .10, cz), yaw):
            flat = lambda pts, y, col: a.put(K.Piece([(q, -y, z) for q, z in pts], [tuple(range(len(pts)))]).box_uv(), "glaze", col, 0, occ=.1)
            flat([(1.25 * cos(q), 1.25 * sin(q)) for q in np.arange(28) * TAU / 28], .12, "#F7E3B0")
            flat([(.36 + .34 * cos(q), .48 + .34 * sin(q)) for q in np.arange(16) * TAU / 16], .135, CORAL)
            flat([(-1.02, -.42), (.98, -.42), (.60, -.18), (.30, .22), (.12, .50), (-.12, .50), (-.30, .20), (-.60, -.18)], .15, "#5F82AC")
            flat([(-.245, .29), (-.13, .19), (-.04, .30), (.05, .17), (.15, .29), (.255, .29), (.12, .50), (-.12, .50)], .165, "#FDFBF3")
            for k in range(4):
                q = -.72 + .48 * k
                flat([(q + .29 * cos(t), -.74 + .36 * sin(t)) for t in np.linspace(0, pi, 9)], .165 + .006 * k, (TEAL, "#7FC0C6")[k % 2])
    with a.at((0, 0, 0), pi):                                                      # 往外走的时候看见「またね」
        letters(a, "またね", 0, 5.98, 1.20, -GY - .54, "#FFF6E2", .11, w=.15, gap=1.55, bend=lambda q: (1.12 * ((1 - (q / x1) ** 2) - 1), math.atan(-2 * 1.12 * q / x1 ** 2)))
    # 检票口：六道，每道净宽 1.5 m；小棚
    for i in range(7):
        x = -5.4 + 1.8 * i
        a.B(x - .14, x + .14, GY - .70, GY + .70, 0, .98, "#EDE6D6", "glaze", b=.04)
        a.B(x - .16, x + .16, GY - .72, GY + .72, .98, 1.05, TEAL, "glaze", b=.02)
        a.b(x - .10, x + .10, GY - .62, GY - .30, 1.05, 1.09, "#3E4A5C", "glaze", skip="b")
        a.solid(x - .15, x + .15, GY - .7, GY + .7, 0, 1.05)
        if i < 6:                                                                  # 三叉转杆，折下来的样子
            struts(a, [(x + .14, GY, .86)] * 2, [(x + .22, GY - .10, .46), (x + .22, GY + .16, .48)], .020, "#B9BEBD", 5)
    for s in SIDES:                                                                # 塔和检票口之间、塔外侧的矮墙
        for q0, q1, h in ((5.4 + .14, xt - half, 1.25), (xt + half, 15.6, 2.3)):
            p, q = sorted((s * q0, s * q1))
            a.put(T.cbox(r, p, q, GY - .16, GY + .16, -.4, h, .03), "wall", "#F6EEDC", .02)
            a.B(p - .02, q + .02, GY - .22, GY + .22, h, h + .12, CORAL, "glaze", b=.03)
            a.solid(p, q, GY - .16, GY + .16, 0, h)
        x = s * 12.9
        for y, bk in ((GY - .175, False), (GY + .175, True)):
            T.picture(a, "map" if s > 0 else "poster_a", x - (1.15 if s > 0 else .58), x + (1.15 if s > 0 else .58), .62, 2.10, y, "signlit", back=bk)
        a.mk("lantern", (s * 6.5, GY - 1.2, 4.4), reach=11.0)
    a.mk("lantern", (0, GY - 1.6, 5.0), reach=14.0)
    a.mk("door", (0, GY, 0), 0)
    # 售票亭：八角小亭，朝外一面开窗
    for s in SIDES:
        x, y = s * 13.8, GY - 5.2
        n, R = 8, 1.55
        t = pi / n + np.arange(n) * TAU / n - pi / 2 - pi / n * 2
        a.put(T.box(x - 1.7, x + 1.7, y - 1.7, y + 1.7, -1.0, .10, "b", .3, r), "stone", CONC, 0)
        for i in range(n):
            p, q = A3(x + R * cos(t[i]), y + R * sin(t[i]), 0), A3(x + R * cos(t[(i + 1) % n]), y + R * sin(t[(i + 1) % n]), 0)
            L = float(np.linalg.norm(q - p))
            face_ = math.atan2((q - p)[1], (q - p)[0])
            win = abs(face_) < 1.0
            with a.at(p, face_):
                T.wall(a, L, .10, 2.55, "#F6EEDC", [(.14, 1.05, L - .28, 1.05)] if win else (), "wall", 1.3)
                a.b(0, L, -.03, 0, .10, .85, (CORAL, "#F6EEDC")[i % 2], "wall", skip="k")
                if win:
                    T.window(a, .14, 1.05, L - .28, 1.05, cell="office", lit=True, frame=TEAL, panes=1)
                    a.B(.02, L - .02, -.30, .02, .92, 1.00, "#C59B6A", "wood", b=.015)
                a.B(-.05, .05, -.05, .05, .10, 2.55, TEAL, "glaze", b=.015)
                if win:
                    T.awning(a, 0, L, 2.52, .55, .22, [CORAL, "#F6EEDC"], 4)
        turn(a, [(1.95, 0), (1.98, .07), (1.30, .55), (.55, 1.15), (.10, 1.55), (.06, 1.6)], (x, y, 2.55), TEAL, "corr", 8, False)
        a.put(K.Piece([(x + 1.95 * cos(-q), y + 1.95 * sin(-q), 2.555) for q in np.arange(8) * TAU / 8], [tuple(range(8))]).box_uv(), "wall", "#E6DDC8", 0)
        turn(a, [(.06, 1.55), (.16, 1.66), (.12, 1.84), (.004, 1.95)], (x, y, 2.55), SUN, "glaze", 8)
        a.B(x - .80, x + .80, y - 2.02, y - 1.92, 2.62, 3.12, "#6B6E72", "trim", b=.015)
        T.picture(a, "kippu", x - .76, x + .76, 2.65, 3.09, y - 2.03, "signlit")
        a.solid(x - 1.5, x + 1.5, y - 1.5, y + 1.5, 0, 3)
        a.mk("window", (x, y - 1.5, 1.55), 0, w=1.0, h=1.0)
        a.mk("folk", (x + s * .6, y - 3.0, 0), pi)
    a.mk("folk", (-3.2, GY - 4.2, 0), pi)
    a.mk("folk", (1.4, GY - 7.0, 0), pi - .3)
    a.out(coll, .8)


# ============================================================================ 食堂、礼品屋、冰淇淋亭
def SHOPS(coll):
    a = Asm("SHOPS", 71)
    r = a.rng

    def house(w, d, z, tan, pal, front, side=(), back=(), ov=.7, ox=.5):
        """单层铺子：基座、四面墙连门窗、波纹铁双坡顶、转角线。原点在占地中心，正面朝 −Y。返回墙顶高。"""
        x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
        S_, top = T.sides(x0, x1, y0, y1), z + ov * tan - .14
        a.put(T.cbox(r, x0 - .08, x1 + .08, y0 - .08, y1 + .08, -1.5, .20, .03), "stone", CONC, .02)
        for k, it in (("F", front), ("R", side), ("L", side), ("B", back)):
            T.face(a, S_[k], .2, top, pal["wall"], it, dirt=True)
            with a.at(*S_[k][:2]):
                for p, q in gaps(S_[k][2], it):                                    # 墙裙：一块块竖板，顶上压一道线脚；正面墙脚再砌一排条石
                    w0 = .23 if k == "F" else .46
                    m = max(1, int(round((q - p) / w0)))
                    for e in range(m):
                        u0, u1 = p + (q - p) * e / m, p + (q - p) * (e + 1) / m
                        a.b(u0 + .004, u1 - .004, -.030 - .008 * r.random(), 0, .20, .76, pal["low"], "wood", skip="kb", j=.06, wear=.7)
                    a.b(p, q, -.055, 0, .76, .82, pal["trim"], "wood", skip="k", wear=.7)
                    if k == "F":
                        m = max(1, int(round((q - p) / .62)))
                        for e in range(m):
                            u0, u1 = p + (q - p) * e / m, p + (q - p) * (e + 1) / m
                            a.b(u0 + .008, u1 - .008, -.12 - .02 * r.random(), 0, -.2, .20 + .015 * r.random(), ("#BDB5A3", "#AEA693", "#C7BFAE")[int(r.integers(3))], "stone", skip="kb", j=.04, wear=.8)
                if k in "RL":
                    T.gable(a, d, top, tan, pal["wall"])
        T.corners(a, x0, x1, y0, y1, .2, top, pal["trim"])
        T.gable_roof(a, x0, x1, y0, y1, ov, ox, z, tan, pal["roof"], nu=10, mat="corr", board=pal["trim"], soff="#EFE6D2", gutter=None)
        a.solid(x0, x1, y0, y1, 0, z + .3)
        return top

    def gaps(L, it):
        s, out = 0.0, []
        for i in sorted((i for i in it if i.get("kind") in ("door", "lattice")), key=lambda i: i["x"]):
            out.append((s, i["x"] - .1))
            s = i["x"] + i.get("w", .95) + .1
        return [q for q in out + [(s, L)] if q[1] - q[0] > .05]

    # ---- 食堂：十五米宽的长屋，朝大道（+X）敞着一排大窗，条纹雨棚，屋脊上一只气楼
    with a.at((-22.0, -38, 0), pi / 2):
        w, d = 15.0, 9.0
        win = [dict(x=.9 + 2.35 * i, z=.95, w=2.0, h=1.45, cell=("diner", "warm", "diner")[i % 3], lit=True, frame="#7A5A44", panes=2) for i in (0, 1, 4, 5)]
        win = [i for i in win if i["x"] + i["w"] < w]
        top = house(w, d, 3.55, .42, dict(wall="#F1E3C2", low="#A8674A", trim="#8A5A42", roof="#C96A52"), win + [dict(kind="lattice", x=6.05, w=2.3, z=.20, h=2.15, col="#7A5A44", cell="diner")],
                    [dict(x=1.4, z=1.2, w=1.6, h=1.0, frame="#7A5A44"), dict(x=5.6, z=1.2, w=1.6, h=1.0, frame="#7A5A44")], [dict(kind="door", x=2.0, z=.2, h=2.0, col="#7F8C86", glass=None), dict(x=6, z=1.5, w=1.6, h=.8, cell="frost"), dict(x=10, z=1.5, w=1.6, h=.8, cell="frost")])
        with a.at((-w / 2, -d / 2, 0)):
            T.awning(a, .5, 5.7, 2.78, 1.45, .46, [CORAL, "#F6EFDF"], 13)
            T.awning(a, 8.7, w - .5, 2.78, 1.45, .46, [CORAL, "#F6EFDF"], 14)
            a.B(4.7, 9.7, -.90, -.72, 2.95, 4.25, "#7A4A34", "wood", b=.04)
            T.picture(a, "shokudo", 4.80, 9.60, 3.0, 4.20, -.905, "signlit")
            for u in (5.2, 9.2):
                struts(a, [(u, -.7, 3.9)], [(u, .1, 3.7)], .04, DARK, 4)
            a.B(5.6, 8.8, -.9, 0, -.2, .16, "#C9C1B0", "stone", b=.03)
            T.picture(a, "menu", 5.35, 5.85, 1.15, 1.75, -.04)
            a.B(8.45, 9.05, -.55, -.05, .0, .95, "#7A5A44", "wood")
            a.put(lathe([(.12, 0), (.17, .10), (.17, .20), (.004, .20)], 9).move(8.75, -.30, .95), "glaze", "#D9824F", 0)
        for i in (0, 1, 4, 5):
            u = -w / 2 + .9 + 2.35 * i
            if i < 5:
                flower_box(a, u + .10, u + 1.90, -d / 2 - .30, .62, [CORAL, "#F6E6D8", "#F2C063"])
        for u in (-1.75, 1.95):
            potted(a, u, -d / 2 - .55, bloom=("#E9584C", "#F6E6D8"))
        with a.at((-w / 2, -d / 2, 0)):
            ivy(a, [(.35, -.02, .2, 3.4, .9)], 70)
            T.pipe(a, w - .10, -.07, .1, 3.5, "#8A7A6A", .045)
        with a.at((0, d / 2, 0), pi):                                               # 背面：空调外机、煤气罐、空箱子、水管
            T.ac(a, -3.4, -.32, 0)
            T.ac(a, -4.5, -.32, 0)
            T.gas(a, 5.9, -.26, n=3)
            for q in range(3):
                T.crate(a, 3.55, -.34, q * .25, .56, .38, .24, None, ("#C9883E", "#8FA9A4", "#C9883E")[q], .07 * (q - 1))
            T.pipe(a, w / 2 - .12, -.06, .1, 3.5, "#8A7A6A", .045)
            a.solid(-5.0, -2.9, -.6, 0, 0, .9)
            a.solid(3.2, 6.7, -.6, 0, 0, 1.2)
        zr = 3.55 + (d / 2 + .7) * .42                                              # 气楼：一只小屋骑在脊上
        for y, yaw in ((-1.0, 0), (1.0, pi)):
            with a.at((0, y, 0), yaw):
                T.wall(a, 2.6, zr - .55, zr + .75, "#F1E3C2", [(-2.2 + i * 1.55, zr + .05, 1.2, .5) for i in range(3)], "wall", 1.4, x0=-2.6, dirt=False, eave=False)
                for i in range(3):
                    T.window(a, -2.2 + i * 1.55, zr + .05, 1.2, .5, cell="warm", lit=True, frame="#7A5A44", panes=2, lite=True)
        for x, yaw in ((2.6, pi / 2), (-2.6, -pi / 2)):
            with a.at((x, -1.0 if yaw > 0 else 1.0, 0), yaw):
                T.wall(a, 2.0, zr - .55, zr + .75, "#F1E3C2", (), "wall", 1.2, dirt=False, eave=False)
                T.gable(a, 2.0, zr + .75, .45, "#F1E3C2", n=2)
        T.gable_roof(a, -2.6, 2.6, -1.0, 1.0, .35, .35, zr + .62, .45, "#C96A52", nu=4, mat="corr", board="#8A5A42", soff="#EFE6D2", gutter=None)
        turn(a, [(.30, .95), (.30, 1.32), (.17, 1.42), (.17, 2.35), (.21, 2.38), (.21, 2.46), (.15, 2.46), (.15, 2.30)], (1.5, 0, zr), "#8F9698", "steel", 12)      # 厨房的烟囱，坐在气楼脊上
        for q in range(4):
            struts(a, [(1.5 + .17 * cos(q * pi / 2), .17 * sin(q * pi / 2), zr + 2.42)], [(1.5 + .17 * cos(q * pi / 2), .17 * sin(q * pi / 2), zr + 2.66)], .014, "#8F9698", 4)
        turn(a, [(.30, 2.64), (.29, 2.68), (.004, 2.86)], (1.5, 0, zr), "#7E8587", "steel", 12)
        a.put(K.Piece([(1.5 + .30 * cos(-q), .30 * sin(-q), zr + 2.64) for q in np.arange(12) * TAU / 12], [tuple(range(12))]).box_uv(), "steel", "#6F7678", 0)
        a.mk("smoke", (1.5, 0, zr + 2.75))
        a.mk("door", (-w / 2 + 7.2, -d / 2, .2), 0)
        T.banner(a, -5.9, -6.4, "v_park", h=2.3)
        for x in (-4.6, 4.6):
            a.mk("lantern", (x, -d / 2 - .8, 2.5), reach=8.0)
            a.mk("window", (x, -d / 2, 1.7), 0, w=4.4, h=1.4)
    for i, (x, y) in enumerate(((-13.2, -43.2), (-13.4, -39.2), (-13.2, -34.6), (-13.3, -31.2))):
        KIT.put(a, "parasol_%d" % (i % 2), lambda b, i=i: parasol(b, 0, 0, [[CORAL, "#F6EFDF"], ["#4C8D78", "#F6EFDF"]][i % 2]), x, y, .3 * i)
    # ---- 礼品屋：圆角花山墙，橱窗摆满东西
    with a.at((17.6, -42, 0), -pi / 2):
        w, d = 12.0, 8.0
        house(w, d, 3.45, .40, dict(wall="#DCE9E2", low="#4C8D78", trim="#3F7766", roof="#5E9C8C"), [dict(x=.7, z=.80, w=3.2, h=1.65, cell="shop", lit=True, frame="#F6EFDF", panes=3), dict(kind="lattice", x=4.85, w=2.3, z=.20, h=2.15, col="#3F7766", cell="shop"),
                                                                                                                     dict(x=8.1, z=.80, w=3.2, h=1.65, cell="shop", lit=True, frame="#F6EFDF", panes=3)],
              [dict(x=1.4, z=1.2, w=1.5, h=1.0, frame="#F6EFDF"), dict(x=5.0, z=1.2, w=1.5, h=1.0, frame="#F6EFDF")], [dict(kind="door", x=8.6, z=.2, h=2.0, col="#7F8C86", glass=None), dict(x=3, z=1.5, w=1.6, h=.8, cell="frost")])
        with a.at((-w / 2, -d / 2, 0)):                                            # 花山墙：立在檐前的一片假门脸
            u = np.linspace(0, 1, 33)
            z = 3.3 + 1.35 * np.clip(1.15 - np.abs(2 * u - 1) * 1.5, 0, 1) ** .6 + .55 * (np.abs(2 * u - 1) < .86)
            for y, sg in ((-.86, 1), (-.68, -1)):
                V = np.concatenate([np.stack([u * w, np.full(33, y), np.full(33, 2.72)], 1), np.stack([u * w, np.full(33, y), z], 1)])
                F = [(k, k + 1, 34 + k, 33 + k) for k in range(32)]
                a.put(K.Piece(V, F if sg > 0 else [f[::-1] for f in F]).box_uv(r), "wall", "#F2F5EC", 0)
            V = np.concatenate([np.stack([u * w, np.full(33, y), z], 1) for y in (-.92, -.62)])
            a.put(K.Piece(np.concatenate([V, V - UP * .10]), [(k, k + 1, 34 + k, 33 + k) for k in range(32)] + [(66 + k, 67 + k, k + 1, k) for k in range(32)] + [(33 + k, 34 + k, 100 + k, 99 + k) for k in range(32)]).box_uv(r), "glaze", "#4C8D78", 0)
            a.put(T.poly([(0, -.86, 2.72), (0, -.68, 2.72), (w, -.68, 2.72), (w, -.86, 2.72)]), "wall", "#CBD6CC", 0)
            for x in (0, w):
                a.put(T.poly([(x, -.68, 2.72), (x, -.86, 2.72), (x, -.86, 3.3), (x, -.68, 3.3)][::1 if x == 0 else -1]), "wall", "#F2F5EC", 0)
            T.picture(a, "miyage", 3.9, 8.1, 3.10, 4.25, -.875, "signlit")
            for x, c in ((2.1, CORAL), (9.9, "#F2C063")):                            # 墙上两朵立体的花
                for k in range(6):
                    th = k * TAU / 6
                    a.put(lathe([(.004, .05), (.21, -.02)], 7).turn(pi / 2, 0, 0).move(x + .25 * cos(th), -.88, 3.42 + .25 * sin(th)), "glaze", c, 0)
                a.put(lathe([(.004, .09), (.12, .06), (.14, 0)], 8).turn(pi / 2, 0, 0).move(x, -.88, 3.42), "glaze", "#FBF6EA", 0)
            for u in (4.15, 7.75):
                potted(a, u, -1.05, .28, .44, "#8FA9A4", ("#F2C063", "#F6EFDF", "#E9A3B4"))
            ivy(a, [(w - .30, -.02, .2, 2.7, .8)], 60, "spray_1", ["#F2A6B8", "#F6E0E6"])
            T.awning(a, .4, 4.3, 2.70, 1.35, .40, ["#4C8D78", "#F6EFDF"], 10)
            T.awning(a, 7.7, w - .4, 2.70, 1.35, .40, ["#4C8D78", "#F6EFDF"], 10)
            a.B(4.4, 7.6, -.9, 0, -.2, .16, "#C9C1B0", "stone", b=.03)
            for x in (1.6, 10.4):                                                  # 店门口的货架：两层草篮
                for lv, (y, z0) in enumerate(((-.95, .38), (-.62, .74))):
                    a.B(x - .85, x + .85, y - .20, y + .20, z0 - .05, z0, "#B98D5E", "wood")
                    P = [(x - .80, y - .21, z0), (x + .80, y - .21, z0), (x + .80, y + .15, z0 + .26), (x - .80, y + .15, z0 + .26)]
                    a.put(T.quad(*P, T.sign_uv("shelf", 0, 1, .32 * lv, .32 * lv + .32)), "sign", WHITE, 0)
                for q in (-.8, .8):
                    struts(a, [(x + q, -1.12, 0), (x + q, -.46, 0)], [(x + q, -1.12, .36), (x + q, -.46, .72)], .025, "#8A6A4E", 4)
                a.solid(x - .85, x + .85, -1.15, -.4, 0, .8)
        with a.at((0, d / 2, 0), pi):
            T.ac(a, 2.0, -.32, 0)
            T.gas(a, -.6, -.26, n=2)
            T.pipe(a, w / 2 - .12, -.06, .1, 3.4, "#6E8F84", .045)
            a.solid(1.5, 2.5, -.6, 0, 0, .9)
            a.solid(-1.0, .2, -.5, 0, 0, 1.2)
        a.mk("door", (0, -d / 2, .2), 0)
        for x in (-3.7, 3.7):
            a.mk("lantern", (x, -d / 2 - .8, 2.5), reach=8.0)
            a.mk("window", (x, -d / 2, 1.6), 0, w=3.2, h=1.6)
        a.mk("folk", (-1.0, -d / 2 - 2.2, 0), pi)
    # ---- 冰淇淋亭：六角亭，顶上立一支一人多高的蓝莓冰淇淋
    with a.at((17.4, -19.6, 0), -pi / 2 - .45):
        n, R = 6, 2.1
        t = -pi / 2 - pi / n + np.arange(n) * TAU / n
        turn(a, [(2.45, -1.2), (2.45, .10), (2.38, .14), (.004, .14)], (0, 0, 0), CONC, "stone", 6, False)
        for i in range(n):
            p, q = A3(R * cos(t[i]), R * sin(t[i]), 0), A3(R * cos(t[(i + 1) % n]), R * sin(t[(i + 1) % n]), 0)
            L = float(np.linalg.norm(q - p))
            with a.at(p, math.atan2((q - p)[1], (q - p)[0])):
                open_ = i in (0, 1, 5)                                              # 朝前的三面是窗口
                T.wall(a, L, .12, 2.75, "#EFE9F4", [(.18, 1.02, L - .36, 1.25)] if open_ else (), "wall", 1.2)
                a.b(0, L, -.03, 0, .12, .92, ("#8C7CC0", "#F6EFDF")[i % 2], "wall", skip="k")
                if open_:
                    T.window(a, .18, 1.02, L - .36, 1.25, cell="diner", lit=True, frame="#F6EFDF", panes=1)
                    a.B(.04, L - .04, -.38, .04, .92, 1.00, "#F6EFDF", "glaze", b=.02)
                    T.awning(a, -.05, L + .05, 2.62, .85, .28, ["#8C7CC0", "#F6EFDF"], 6)
                a.B(-.06, .06, -.06, .06, .12, 2.75, "#7060A5", "glaze", b=.015)
        turn(a, [(2.45, 0), (2.48, .08), (1.6, .55), (.95, .80), (.80, .86)], (0, 0, 2.75), "#8C7CC0", "corr", 6, False)
        a.put(K.Piece([(2.44 * cos(-q), 2.44 * sin(-q), 2.755) for q in np.arange(6) * TAU / 6], [tuple(range(6))]).box_uv(), "wall", "#E6DDC8", 0)
        turn(a, [(.36, 0), (.40, .10), (.62, 1.05), (.70, 1.12), (.74, 1.22), (.66, 1.26)], (0, 0, 3.55), "#E2B06A", "glaze", 14)
        for k in range(5):                                                         # 蛋筒上的斜格
            for sg in SIDES:
                th = np.linspace(0, 1, 5)
                q = k * TAU / 5 + sg * th * 1.3
                rr = .42 + .22 * th
                pipe(a, np.stack([rr * np.cos(q), rr * np.sin(q), 3.68 + .92 * th], 1), .020, "#C98F4A", 3)
        q = np.linspace(0, 3.5 * TAU, 52)                                          # 一圈圈往上盘的奶油
        f = np.linspace(0, 1, 52)
        rr = .50 * (1 - f) ** .85
        P = np.stack([rr * np.cos(q), rr * np.sin(q), 4.86 + 1.45 * f], 1)
        a.put(K.tube(P, .27 * (1 - f) ** .55 + .02, 8), "glaze", "#A898D6", 0, smooth=True)
        a.B(-1.12, 1.12, -2.62, -2.50, 2.78, 3.40, "#6B6E72", "trim", b=.015)
        T.picture(a, "aisu", -1.07, 1.07, 2.81, 3.37, -2.63, "signlit")
        for s in SIDES:
            struts(a, [(s * .9, -2.5, 3.0)], [(s * .9, -1.9, 3.05)], .03, DARK, 4)
        a.solid(-1.75, 1.75, -1.9, 1.9, 0, 3.0)
        T.banner(a, -2.75, -1.6, "nobori", h=2.3)
        T.banner(a, 2.35, -1.75, "nobori", h=2.3)
        a.mk("lantern", (0, -2.4, 2.4), reach=8.0)
        a.mk("window", (0, -1.85, 1.6), 0, w=1.7, h=1.2)
        a.mk("folk", (-.5, -3.3, 0), pi)
        a.mk("folk", (.9, -4.0, 0), pi + .2)
    a.out(coll, .8)


# ============================================================================ 铺地、绿篱、花坛、灯、旗
BR, BR2, BR3, ASPH = "#E3D3B6", "#D9A890", "#A9BDB9", "#D3CCBD"


def yuen_shapes():
    R_ = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    D = lambda x, y, r, n=40: disc_poly(x, y, r, n)
    return [
        (R_(-24, 24, -70, GY), BR, "brick", 0.0), (R_(-9, 9, GY, -20), BR, "brick", 0.0),
        (R_(-17.4, -9, -56.5, -26), ASPH, "brick", pi / 2), (R_(9, 13.6, -52, -26), ASPH, "brick", pi / 2),
        (R_(-43.6, -9, -57, -53), ASPH, "brick", pi / 2), (R_(-43.6, -39.2, -57, 16), ASPH, "brick", 0.0), (R_(-79.6, -43.6, -29.6, -25.0), ASPH, "brick", pi / 2), (R_(-79.6, -75.2, -25.0, -19.6), ASPH, "brick", pi / 2),
        (R_(-8, 5, 2, 36.6), ASPH, "brick", 0.0), (R_(-20, 17, 28.6, 38.6), ASPH, "brick", pi / 2),
        (D(15, 10, 10.4), ASPH, "brick", 0.0), (D(*CAR_C[:2], 11.6), ASPH, "brick", 0.0), (R_(-79, -35, 12.5, 26.0), ASPH, "brick", pi / 2), (R_(-41, -30, 4, 16), ASPH, "brick", pi / 2),
        (D(17.4, -19.6, 5.4, 28), ASPH, "brick", 0.0),
        (D(0, -8, 16.4, 48), BR, "brick", 0.0), (D(0, -8, 14.6, 48), BR2, "brick", 0.0), (D(0, -8, 13.6, 48), BR, "brick", 0.0), (D(0, -8, 8.2, 40), BR3, "brick", 0.0), (D(0, -8, 7.2, 40), BR, "brick", 0.0),
        (R_(-8.9, -7.9, GY, -24.8), BR2, "brick", 0.0), (R_(7.9, 8.9, GY, -24.8), BR2, "brick", 0.0), (R_(-1.4, 1.4, -70, -24.6), BR3, "brick", 0.0),
        (R_(-24, 24, -70, -69), BR2, "brick", 0.0),
        (R_(-26.4, -23.8, -27.0, -3.2), ASPH, "brick", 0.0), (R_(-26.4, -9, -27.0, -24.4), ASPH, "brick", pi / 2), (R_(-62.0, -59.4, -4.0, 12.6), ASPH, "brick", 0.0), (disc_poly(-60.7, -1.2, 4.2, 26), ASPH, "brick", .2),
    ] + [(P, ASPH, "brick", (pi / 2, pi / 2, 0.0, 0.0)[k]) for k, P in enumerate(EAST_PATHS)] + [(D(59, -4, 7.2, 30), BR2, "brick", 0.0), (D(59, -4, 6.5, 30), BR, "brick", 0.0)]


def GROUND(coll):
    a = Asm("GROUND", 81, 0)
    sh = yuen_shapes()
    paved = ground(a, sh, .03, 4.0, curb=lambda x, y: y > -69.9)
    a.out(coll, .6, props=dict(paved=json.dumps([[[round(float(q[0]), 2), round(float(q[1]), 2)] for q in s[0]] for s in sh], separators=(",", ":")), note="paved：铺了砖的多边形（场地坐标），草和野花避开；其余地面露出地形"))
    return paved


def planter(a, x0, x1, y0, y1, h, mix, rim=CONC, t=.14):
    """方花坛：石沿、土，里面一段段花境。"""
    for p, q, w_, d_ in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0 + t, y1 - t), (x1 - t, x1, y0 + t, y1 - t)):
        a.B(p, q, w_, d_, -.3, h, rim, "stone", b=.02)
    a.put(T.poly(rect(x0 + t * .6, x1 - t * .6, y0 + t * .6, y1 - t * .6, h - .06)), "rock", SOIL, 0)
    a.solid(x0, x1, y0, y1, -.2, h)
    n, m = max(1, int(round((x1 - x0 - 2 * t) / 1.3))), max(1, int(round((y1 - y0 - 2 * t) / .95)))
    for i in range(n):
        for j in range(m):
            k = "border_%s%d" % (mix, (i + j) % 2)
            KIT.put(a, k, lambda b, k=k: SEG_(b, k), x0 + t + (x1 - x0 - 2 * t) * (i + .5) / n, y0 + t + (y1 - y0 - 2 * t) * (j + .5) / m, pi * ((i + j) % 2), min((x1 - x0 - 2 * t) / n / 1.36, (y1 - y0 - 2 * t) / m / .92, 1.0), h - .05)


def GARDEN(coll):
    a = Asm("GARDEN", 82, 0)
    r = a.rng
    WARM = ["#E2594C", "#F0B54A", "#F6E6D8", "#EE8E7C"]
    COOL = ["#8C7CC0", "#E9A3B4", "#F8F4EA", "#B79AD0"]
    # 外圈绿篱
    for p, q in (((17, GY), (93, GY)), ((-93, GY), (-17, GY)), ((93, GY), (93, 68)), ((93, 68), (-93, 68)), ((-93, 68), (-93, GY))):
        hedges(a, p, q, True)
    # 园内矮篱：大道两侧、广场四角
    for p, q in (((-9.7, -51.6), (-9.7, -46.4)), ((9.6, -59), (9.6, -52.4)), ((-9.7, -59), (-9.7, -57.4)), ((14.2, -52.6), (23.4, -52.6)), ((-38.4, -52.4), (-28, -52.4)), ((-38.6, -52.0), (-38.6, -14)), ((-20.6, 28), (-20.6, 22.5)), ((6.0, 21.0), (6.0, 27.8)), ((-9.0, 18.6), (-9.0, 27.8)), ((6.0, 27.8), (17, 27.8)), ((-20.6, 27.8), (-9.0, 27.8))):
        hedges(a, p, q)
    # 中央花坛：三层圆台，正中一座四面钟
    c = A3(0, -8, 0)
    for R_, h, z in ((4.6, .42, 0), (2.7, .50, .42)):
        turn(a, [(R_, -.3), (R_, z + h - .04), (R_ - .05, z + h), (R_ - .24, z + h), (R_ - .26, z + h - .10)], c, "#D6CFC0", "stone", 28, False)
    t = np.linspace(0, 1, 2)
    for r0, r1, z0, z1, pal, n in ((2.75, 4.36, .38, .66, WARM, 470), (.55, 2.46, .86, 1.34, COOL, 210)):
        mound(a, lambda u, v, r0=r0, r1=r1, z0=z0, z1=z1: np.stack([c[0] + (r1 + (r0 - r1) * v) * np.cos(u * TAU), c[1] + (r1 + (r0 - r1) * v) * np.sin(u * TAU), z0 + (z1 - z0) * smooth(0, .5, v)], 1), 26, 3, "#5C8A3E", .05)
        th, q = r.uniform(0, TAU, n), np.sqrt(r.uniform(0, 1, n))
        R_ = r0 + (r1 - r0) * (1 - (1 - q) ** 1.1)
        band = (np.floor(th / TAU * 12) % len(pal)).astype(int)
        z = z0 + (z1 - z0) * smooth(0, .5, (r1 - R_) / (r1 - r0)) + r.uniform(.04, .12, n)
        flowers(a, np.stack([c[0] + R_ * np.cos(th), c[1] + R_ * np.sin(th), z + .06], 1), UP, r.uniform(.040, .060, n), lin(pal)[band] * r.normal(1, .06, (n, 1)), ("petunia", "cosmos", "daisy"))
        m = n // 2
        sprigs(a, np.stack([c[0] + R_[:m] * np.cos(th[:m]), c[1] + R_[:m] * np.sin(th[:m]), z[:m] - .12], 1), UP, r.uniform(.18, .27, m), r.uniform(.17, .25, m), pick(r, ["#6FA050", "#83B45E", "#5D8F44"], m), "spray_1")
    a.solid(-4.1, 4.1, -12.1, -3.9, 0, .45)
    a.solid(-1.9, 1.9, -9.9, -6.1, .4, 1.3)
    # 方花坛
    for x0, x1, y0, y1, pal in ((-6.6, -3.4, -33.2, -31.6, COOL), (3.4, 6.6, -33.2, -31.6, COOL), (-6.6, -3.4, -46.0, -44.4, WARM), (3.4, 6.6, -46.0, -44.4, WARM), (-22, -18, -67, -65.2, WARM), (18, 22, -67, -65.2, WARM),
                                (-52, -46, 13.6, 15.0, COOL), (-74, -68, 13.6, 15.0, COOL), (-18.4, -13.6, 29.8, 31.2, WARM), (10, 15, 29.8, 31.2, WARM)):
        planter(a, x0, x1, y0, y1, .40, "W" if pal is WARM else "C")
    # 东园（过山车底下）和西边草地上的花境、矮篱
    for p, q, k in (((31.6, -17.3), (40.6, -17.3), "A"), ((47.2, -21.9), (56.6, -21.9), "B"), ((31.6, 8.9), (40.6, 8.9), "B"), ((47.2, 13.5), (56.6, 13.5), "A"), ((-23.1, -20.6), (-23.1, -9.6), "A"), ((-58.6, 4.0), (-58.6, 11.4), "B"), ((61.5, -17.4), (61.5, -13.0), "A"), ((61.5, 5.0), (61.5, 9.2), "B"),
                    ((-37.9, -50), (-37.9, -40), "B"), ((-37.9, -32), (-37.9, -23), "A"), ((-27.4, -52.0), (-12, -52.0), "A"), ((14.4, -52.0), (23.2, -52.0), "B"), ((27.0, 14.2), (36, 14.2), "A"), ((-20.0, 27.2), (-9.6, 27.2), "B"), ((6.6, 27.2), (16.6, 27.2), "A"), ((24.6, -22.0), (33.0, -22.0), "A")):
        flowerbed(a, p, q, k)
    for p, q in (((24.6, -17.4), (31.0, -17.4)), ((24.6, 9.0), (31.0, 9.0)), ((47.4, -17.4), (56.8, -17.4)), ((47.4, 9.0), (56.8, 9.0)), ((-27.0, -20.8), (-27.0, -9.4)), ((-79, 27.6), (-67, 27.6)), ((-53, 27.6), (-41, 27.6))):
        hedges(a, p, q)
    for th in np.arange(4) * pi / 2 + pi / 4:                                       # 凉亭四角各一块花坛
        x, y = 59 + 10.6 * cos(th), -4 + 10.6 * sin(th)
        with a.at((x, y, 0), th + pi / 2):
            planter(a, -1.95, 1.95, -.62, .62, .36, "W" if cos(th) * sin(th) > 0 else "C")
    # 圆灌木
    for x, y, s in ((-11, 20.5, .8), (-12.6, 21.8, .6), (8, 23, .75), (9.6, 24.4, .6), (-36.2, -8, .8), (-35, -10.4, .65), (-36, -20, .7), (-30.6, -56, .7), (22.6, -56.4, .8), (12, -56.8, .7), (-12, -58.4, .6), (22.5, -29.5, .8), (21, -31.6, .6), (-34, 20, .7), (-16.6, -23, .7),
                    (-30, -26, .8), (-28.4, -24.4, .6), (-46, 8, .75), (-52, 4, .8), (-64, 6, .7), (-76, 5, .8), (-84, 10, .8), (-33, 24, .8),
                    (27.5, -24, .9), (29.4, -25.2, .7), (36, -25, .8), (52, -26, .9), (64.6, -22.6, .8), (66, -20.8, .6), (69, -6, .8), (69.4, 1.0, .7), (64.4, 15.2, .9), (53, 17, .8), (37, 15.6, .7), (28, 16, .8), (35, -6, .8), (36.4, -4.4, .6), (50, -2, .7), (35, 3, .8), (-29.6, -15, .7), (-66.4, -3.4, .7), (-54.6, -4.2, .7)):
        k = int(abs(x * 7 + y)) % 4
        KIT.put(a, "shrub_%d" % k, lambda b, k=k: (shrub(b, 0, 0, 1.0, 1.35, bloom=(["#F6E6D8", "#EE8E7C"], ["#E9A3B4", "#F8F4EA"], None, ["#8FA9D6", "#C4D0EE"])[k], n=130), b.solid(-.7, .7, -.7, .7, 0, 1.0)), x, y, float(r.uniform(0, TAU)), s)
    # 树：都站在草地上，离轨道远远的
    t = big_track()
    n = 0
    spots = [("spruce", -88, 62, 11), ("spruce", -80, 58, 10), ("oak", -70, 62, 8), ("spruce", -60, 58, 11), ("oak", -50, 63, 8), ("spruce", -42, 57, 10), ("spruce", -36, 64, 11), ("spruce", -89, 48, 10), ("oak", -80, 47, 8), ("oak", -48, 47, 8), ("spruce", -38, 46, 9),
             ("sakura", -13.6, 24.6, 5.5), ("sakura", 11.6, 24.6, 5.0), ("sakura", -31, -20, 5.5), ("sakura", -30, -46.5, 5.5), ("oak", -30.5, -30, 6.5), ("sakura", 19.6, -55.6, 5.0), ("sakura", -20.5, -56.0, .0), ("oak", -56, -57, 6.5), ("oak", -76, -57, 7), ("sakura", -57, -2, 5.5), ("sakura", -71, -2.5, 5.5), ("oak", -86, 2, 7),
             ("oak", 34, -66, 7), ("oak", 56, -66, 7.5), ("oak", 80, -66, 7), ("oak", -36, -66, 7), ("oak", -60, -66, 7.5), ("oak", -82, -66, 7), ("spruce", 89, 64, 9), ("birch", 36, 62.5, 6), ("birch", 60, 6, 6), ("birch", 58, 16, 6.5), ("oak", 60, -10, 6), ("birch", 37.5, -8, 5.5), ("birch", 82, 24, 6), ("birch", 81, 6, 5.5), ("oak", 59, 30, 7), ("sakura", 51, -6, 5.0), ("birch", 71.2, -14.2, 6), ("birch", 70.6, 7.2, 6), ("sakura", 37, -13.4, 4.5), ("birch", 47.6, 5.6, 5.5), ("oak", 58, 20, 7), ("oak", 59, -30, 7), ("birch", 51, -32, 6), ("birch", 82, -20, 5), ("sakura", -66, 5, 5.5), ("sakura", -51, 2, 5.5), ("oak", -80, 4, 7), ("sakura", -31, -13, 5.0)]
    for kind, x, y, h in spots:
        d = np.linalg.norm(t.Q[:, :2] - [x, y], axis=1)
        low = d < 4.2 + (.0 if kind == "spruce" else 1.0)
        if h < 1 or any(in_poly(q[0], x + dx, y + dy) for q in yuen_shapes() for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))) or (low.any() and t.Q[low, 2].min() < h + 2.5):
            print("   树让开轨道：", kind, x, y)
            continue
        n += 1
        tree(a, kind, x, y, h)
    a.out(coll, .6)


def FURN(coll):
    a = Asm("FURN", 83)
    # 四面钟
    with a.at((0, -8, 0)):
        turn(a, [(.42, .9), (.42, 1.45), (.30, 1.55), (.16, 1.70), (.12, 4.0), (.20, 4.10), (.34, 4.20)], (0, 0, 0), TEAL, "glaze", 12)
        for k in range(4):
            with a.at(yaw=k * pi / 2):
                a.B(-.52, .52, -.52, -.40, 4.20, 5.24, TEAL, "glaze", b=.03)
                T.picture(a, "clock", -.44, .44, 4.28, 5.16, -.53, "signlit")
                for th, L, w in ((1.05, .20, .035), (-.30, .30, .024)):
                    struts(a, [(0, -.555, 4.72)], [(L * sin(th), -.555, 4.72 + L * cos(th))], w * .6, NAVY, 4)
        a.put(PG.loft([[(-q, -q, z), (q, -q, z), (q, q, z), (-q, q, z)] for q, z in ((.66, 5.22), (.68, 5.32), (.36, 5.72), (.06, 6.02))]), "corr", CORAL, 0)
        turn(a, [(.05, 0), (.13, .10), (.10, .24), (.02, .34), (.015, .9)], (0, 0, 6.0), SUN, "glaze", 8)
        a.mk("lantern", (0, -.7, 4.7), reach=7.0)
        a.mk("bell", (0, 0, 5.0))
    # 路灯
    for x, y in POSTS + [(-13, -17.6), (13, -17.0), (-13, 1.6), (12.2, 2.6), (-6.6, 14), (3.6, 26), (-35.6, 16.6), (-47, 12.9), (-73, 12.9), (-38.9, -36), (-38.9, -10), (-60, -25.4), (-20, -65.6), (20, -65.6), (-28, -52.6), (-22.9, -13.6), (-58.2, 1.6), (33.4, -21.9), (55.6, -17.2), (62.2, -10.8), (62.2, 3.6), (43.6, 13.4), (26.6, 13.4)]:
        KIT.put(a, "lamp", lambda b: globe_lamp(b, 0, 0, 3.7), x, y, pi / 2 * (int(abs(x)) % 2), 3.9 / 3.7 if abs(x) < 8 and y < -24 else 3.5 / 3.7)
    # 长椅
    for x, y, yaw in ((-5.4, -5.4, -pi / 2), (5.4, -5.4, pi / 2), (-5.4, -11, -pi / 2), (5.4, -11, pi / 2), (0, -14.4, 0), (-1.2, -1.8, pi), (-5.0, -34.0, 0), (5.0, -34.0, 0), (-5.0, -43.6, pi), (5.0, -43.6, pi), (-7.2, 20, pi / 2), (4.2, 20, -pi / 2),
                      (-16, 32.2, pi), (12.5, 32.2, pi), (-49, 16.0, pi), (-71, 16.0, pi), (-42.8, -40, pi / 2), (-42.8, -12, pi / 2), (-11.5, 17.5, 0), (-20.0, -68.0, 0), (20.0, -68.0, 0), (45.6, -17.4, 0), (45.6, 9.0, 0), (-22.6, -8.0, pi / 2), (-63.6, .6, -pi / 2), (-60.7, -4.4, pi), (65.4, -6.6, pi / 2), (65.4, -1.4, pi / 2), (52.6, -1.4, -pi / 2), (28.2, -21.9, pi)):
        k = int(abs(x + y)) % 2
        KIT.put(a, "bench_%d" % k, lambda b, k=k: bench(b, 0, 0, 0, wood=("#B98D5E", "#7FA7A0")[k]), x, y, yaw)
    gazebo(a, 59, -4)
    # 拍照板：画着浪和山，留两个圆洞露脸
    with a.at((54.2, -10.6, 0), .6):
        a.B(-1.5, 1.5, -.04, .04, .15, 2.25, "#EDE6D6", "glaze", b=.02)
        T.picture(a, "scene_b", -1.42, 1.42, .22, 2.18, -.045, "signlit")
        for x_, z_ in ((-.55, 1.45), (.60, 1.30)):
            a.put(lathe([(.004, -.012), (.17, -.012), (.17, .012), (.004, .012)], 14).turn(pi / 2, 0, 0).move(x_, -.055, z_), "glaze", "#3E4A5C", 0)
            hoop(a, (x_, -.06, z_), .18, .022, SUN, "y", 14, 4, mat="glaze")
        for s in SIDES:
            struts(a, [(s * 1.1, .05, 1.7)], [(s * 1.1, .9, 0)], .035, "#8A6242", 4, "wood")
        a.solid(-1.5, 1.5, -.1, .5, 0, 2.2)
    # 导览图、垃圾桶
    for x, y, yaw in ((-10.8, -24.4, .5), (-37.6, 2.0, pi / 2), (26.2, -16.6, -.3)):
        with a.at((x, y, 0), yaw):
            for s in SIDES:
                a.B(s * .92 - .06, s * .92 + .06, -.06, .06, -.2, 2.35, TEAL, "glaze", b=.015)
            a.B(-.98, .98, -.05, .05, .92, 2.22, "#EDE6D6", "glaze", b=.02)
            T.picture(a, "map", -.84, .84, .98, 2.16, -.055, "signlit")
            a.put(PG.loft([[(x_, -.34, 2.36), (x_, .30, 2.36), (x_, .30, 2.42), (x_, -.02, 2.60), (x_, -.34, 2.42)] for x_ in (-1.15, 1.15)]), "corr", CORAL, 0)
            a.solid(-1, 1, -.1, .1, 0, 2.3)
    for x, y in ((-10.4, -28.8), (10.2, -30.6), (-14.6, -10), (14.8, -12), (-9.0, 30.4), (-46, 17.4), (-12.2, -47.5), (46.4, -22.4), (63.0, 13.4), (-24.6, -28.2)):
        KIT.put(a, "bins", bins, x + .26, y)
    # 围栏：轨道底下、小过山车、观览车后面都不让进
    W_ = "#F3F1EA"
    for p, q in (((13.4, 47.8), (13.4, 67.4)), ((-18.4, 40.2), (-34, 40.2)), ((-34, 40.2), (-34, 26.6)), ((-34, 26.6), (-53.7, 26.6)), ((-66.3, 26.6), (-92.6, 26.6)),
                 ((-44.2, -55.4), (-44.2, -30.2)), ((-44.2, -30.2), (-82.5, -30.2)), ((-82.5, -30.2), (-82.5, -27.2)), ((-44.2, -24.4), (-74.6, -24.4)), ((-74.6, -24.4), (-74.6, -19.0)), ((-74.6, -19.0), (-82.5, -19.0)), ((-44.2, -24.4), (-44.2, -6.8)), ((-44.2, -6.8), (-92.6, -6.8)), ((-82.5, -19.0), (-82.5, -17.7)), ((-44.2, -55.4), (-92.6, -55.4))):
        KIT.run(a, ["fence"], fence_seg, p, q, 2.4, 1.05, .12)
        struts(a, [(*q, -.06)], [(*q, 1.07)], .034, W_, 6, caps=1)
    a.mk("folk", (-3.0, -26, 0), .4)
    a.mk("folk", (-10.5, -1.0, 0), -pi / 2)
    a.mk("folk", (2.0, 16.0, 0), pi)
    a.mk("folk", (-40.6, -31.0, 0), -pi / 2)
    a.out(coll, .6)


POSTS = [(-7.4, -52), (7.4, -52), (-7.4, -40), (7.4, -40), (-7.4, -28), (7.4, -28)]


def PARK_KIT(coll):
    """放在最后：彩旗，连同前面登记的全部小件原型。"""
    a, posts = Asm("BED_park", 88, 0), POSTS
    # 彩旗：大道上一道道交叉着拉，广场上从钟顶往四面拉
    for i in range(0, len(posts) - 2, 2):
        (x0, y0), (x1, y1) = posts[i], posts[i + 3]
        garland(a, (x0, y0, 4.15), (x1, y1, 4.15), .75, FLAGS)
        garland(a, (posts[i + 1][0], y0, 4.15), (posts[i + 2][0], y1, 4.15), .75, FLAGS[3:] + FLAGS[:3])
    for i in range(0, len(posts), 2):
        garland(a, (*posts[i], 4.18), (*posts[i + 1], 4.18), .55, FLAGS)
    for p, q in (((33.4, -21.9), (55.6, -17.2)), ((26.6, 13.4), (43.6, 13.4))):
        garland(a, (*p, 3.75), (*q, 3.75), .9, FLAGS, .8)
    for x, y in ((-13, -17.6), (13, -17.0), (-13, 1.6), (12.2, 2.6)):
        garland(a, (0, -8, 6.7), (x, y, 3.85), .8, FLAGS)
    KIT.out(coll, a)


# ============================================================================ 乐园远景
def yuen_far(coll):
    a = Asm("YUEN_far", 91, 0)
    t = big_track()
    i = thin(t, .16, 5)                                                            # 轨道：直处疏、弯处密，一根扁方管把上下弦都包进去
    m = len(i)
    Q, S_, U_ = t.Q[i], t.S[i], t.U[i]
    V = np.stack([Q + S_ * .62 - U_ * .02, Q - S_ * .62 - U_ * .02, Q - S_ * .42 - U_ * .70, Q + S_ * .42 - U_ * .70], 1)
    F = [(i * 4 + (k + 1) % 4, i * 4 + k, ((i + 1) % m) * 4 + k, ((i + 1) % m) * 4 + (k + 1) % 4) for i in range(m) for k in range(4)]
    N = unit(V - V.mean(1, keepdims=True))
    a.put(K.Piece(V.reshape(-1, 3), F), "far", RAIL, 0, k=np.tile([1.40, 1.40, 1.15, 1.15], m), smooth=True, nrm=unit(N.reshape(-1, 3) + UP * 1.1))
    lift = _big["lift"]
    w = np.arange(lift[0], t.index((86, 52, 69)), 5)
    for e in SIDES:                                                                # 提升段的扶手，远看是轨道上一道细边
        P = t.Q[w] + t.S[w] * e * 1.4 + UP * .75
        struts(a, P[:-1], P[1:], .05, RAIL, 3, "far")
    B_ = bents()
    P0, P1, R_, k = [], [], [], []
    lv = lambda b, e, z: b["legs"][e][1] + (b["legs"][e][0] - b["legs"][e][1]) * np.clip(z / max(b["legs"][e][0][2], .1), 0, 1)
    for i, b in enumerate(B_):
        for e in (0, 1):
            tp, ft = b["legs"][e]
            P0.append(ft - UP * 1.4), P1.append(tp), R_.append(.16 + .16 * min(b["top"] / 60, 1))
        zs = list(np.arange(12.0, b["top"] - 5, 14.0))
        for z in zs:
            P0.append(lv(b, 0, z)), P1.append(lv(b, 1, z)), R_.append(.10)
        for q, (z0, z1) in enumerate(zip([.5] + zs, zs)):
            P0.append(lv(b, q % 2, z0)), P1.append(lv(b, 1 - q % 2, z1)), R_.append(.08)
        c = B_[(i + 1) % len(B_)]
        if (c["s"] - b["s"]) % t.L < 16:
            for z in np.arange(12.0, min(b["top"], c["top"]) - 5, 26.0):
                p, q = (lv(b, 0, z) + lv(b, 1, z)) / 2, (lv(c, 0, z) + lv(c, 1, z)) / 2
                P0.append(p), P1.append(q), R_.append(.08)
    struts(a, P0, P1, np.array(R_), TOWER, 3, "far", .04, k=.90)
    with a.at(HUB):                                                                # 观览车
        wheel_parts(a, 1.5, True)
        tint = ["#E8776A", "#F2C063", "#7FC0C6", "#F0ECE0", "#E9A3B4", "#8FA9D6"]
        for i in range(NG):
            th = -pi / 2 + i * TAU / NG
            p = (RW * cos(th), 0, RW * sin(th))
            a.put(lathe([(.4, -2.5), (1.25, -1.6), (.2, -.2)], 5).move(*p), "far", tint[i % 6], 0)
    for s_ in SIDES:
        top = HUB + A3(0, s_ * 2.75, 0)
        for e in SIDES:
            struts(a, [A3(HUB[0] + e * 12.5, HUB[1] + s_ * 6.2, -1.2)], [top], .5, "#F4F2EC", 5, "far")
        for u in (.34, .62):
            q = lambda e: A3(HUB[0] + e * 12.5, HUB[1] + s_ * 6.2, .4) * (1 - u) + top * u
            struts(a, [q(-1)], [q(1)], .2, "#F4F2EC", 3, "far")
    k_ = kid_track()                                                               # 小过山车
    m = k_.n // 3
    Q, _, S_, U_ = k_.at(np.arange(m) * k_.L / m)
    V = np.stack([Q + S_ * .42, Q - S_ * .42, Q - U_ * .50], 1)
    F = [(i * 3 + (q + 1) % 3, i * 3 + q, ((i + 1) % m) * 3 + q, ((i + 1) % m) * 3 + (q + 1) % 3) for i in range(m) for q in range(3)]
    a.put(K.Piece(V.reshape(-1, 3), F), "far", "#5FB0CE", 0, smooth=True, nrm=unit(V - V.mean(1, keepdims=True)).reshape(-1, 3))
    ps = kid_posts()[::3]
    struts(a, [A3(p[0], p[1], -.5) for p, _ in ps], [p for p, _ in ps], .12, "#F2C063", 3, "far")

    def block(x0, x1, y0, y1, z0, z1, col):
        a.put(T.box(x0, x1, y0, y1, z0, z1, "b"), "far", col, 0)

    def roof(x0, x1, y0, y1, z, zr, col, axis="x"):
        P = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        R2 = [(x0, (y0 + y1) / 2, zr), (x1, (y0 + y1) / 2, zr)] if axis == "x" else [((x0 + x1) / 2, y0, zr), ((x0 + x1) / 2, y1, zr)]
        F = [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)] if axis == "x" else [(1, 2, 5, 4), (3, 0, 4, 5), (0, 1, 4), (2, 3, 5), (3, 2, 1, 0)]
        a.put(K.Piece(P + R2, F).box_uv(), "far", col, 0)
    x0, x1, y0, y1 = STATION
    block(x0, x1, y0, y1, -1, DECK, "#EFE9DB")
    roof(x0 - .9, x1 + .9, y0 - 1, y1 + 1, 8.35, 9.85, "#F0EFEA")
    block(-8.4, 4.4, y0 - 1.16, y0 - 1.0, 7.95, 10.05, NAVY)
    for x in np.linspace(x0 + .5, x1 - .5, 7):
        struts(a, [(x, y0 + .55, DECK), (x, y1 - .55, DECK)], [(x, y0 + .55, 11.8), (x, y1 - .55, 8.6)], .15, CORAL, 3, "far")
    for s_ in SIDES:                                                               # 大门
        block(s_ * 9.4 - 1.15, s_ * 9.4 + 1.15, GY - 1.15, GY + 1.15, -1, 1.75, CORAL)
        block(s_ * 9.4 - 1.15, s_ * 9.4 + 1.15, GY - 1.15, GY + 1.15, 1.75, 6.9, "#F6EEDC")
        a.put(lathe([(1.66, 0), (.72, 1.5), (.05, 3.6)], 8).move(s_ * 9.4, GY, 6.9), "far", TEAL, 0)
        block(*sorted((s_ * 10.55, s_ * 15.6)), GY - .2, GY + .2, 0, 2.4, "#F6EEDC")
        a.put(lathe([(1.5, 0), (1.5, 2.5), (1.95, 2.5), (.05, 4.1)], 8).move(s_ * 13.8, GY - 5.2, 0), "far", "#E9CDB4", 0)
    u = np.linspace(-8.25, 8.25, 9)
    lo, hi = 4.72 + .95 * (1 - (u / 8.25) ** 2), 7.0 + 1.5 * (1 - (u / 8.25) ** 2)
    for y, sg in ((GY - .42, 1), (GY + .42, -1)):
        V = np.concatenate([np.stack([u, np.full(9, y), lo], 1), np.stack([u, np.full(9, y), hi], 1)])
        F = [(i, i + 1, 10 + i, 9 + i) for i in range(8)]
        a.put(K.Piece(V, F if sg > 0 else [f[::-1] for f in F]).box_uv(), "far", NAVY, 0)
    V = np.concatenate([np.stack([u, np.full(9, y), hi], 1) for y in (GY - .42, GY + .42)])
    a.put(K.Piece(V, [(i, i + 1, 10 + i, 9 + i) for i in range(8)]).box_uv(), "far", "#E6DDC8", 0, nrm=np.tile(UP, (18, 1)))
    c = CAR_C                                                                      # 木马亭、茶杯台、铺子
    a.put(lathe([(8.7, -1), (8.7, .2), (7.6, .3), (7.6, .4)], 12).move(*c), "far", "#CFC8B8", 0)
    a.put(lathe([(7.9, 3.4), (7.9, 5.3), (7.7, 5.3), (.4, 7.0), (.1, 8.8)], 10).move(*c), "far", "#F4E6D4", 0)
    a.put(lathe([(1.5, .3), (1.5, 4.4)], 6).move(*c), "far", "#E9B9A4", 0)
    a.put(lathe([(7.6, -1), (7.6, .3), (.004, .35)], 12).move(*CUP_C), "far", "#E9D9CC", 0)
    a.put(lathe([(.7, .3), (1.18, 1.1), (.5, 2.0), (.1, 2.6)], 7).move(*CUP_C), "far", "#FBF6EA", 0)
    block(-26.5, -17.5, -45.5, -30.5, -1, 3.8, "#F1E3C2")
    roof(-27.2, -16.8, -46, -30, 3.55, 5.75, "#C96A52", "y")
    block(13.6, 21.6, -48, -36, -1, 3.7, "#DCE9E2")
    roof(12.9, 22.3, -48.5, -35.5, 3.45, 5.35, "#5E9C8C", "y")
    a.put(lathe([(2.1, 0), (2.1, 2.75), (2.45, 2.75), (.8, 3.6), (.6, 4.8), (.78, 5.0), (.45, 5.7), (.05, 6.3)], 7).move(17.4, -19.6, 0), "far", "#B4A6D8", 0)
    block(-89.6, -81.9, -27.5, -17.1, 4.9, 5.1, "#A9D4E0")
    block(-87.1, -82.6, -27, -17.6, -1, 2.05, "#D6E3E4")
    for p, q in (((17, GY), (93, GY)), ((-93, GY), (-17, GY)), ((93, GY), (93, 68)), ((93, 68), (-93, 68)), ((-93, 68), (-93, GY))):
        x, y = sorted((p[0], q[0])), sorted((p[1], q[1]))
        block(x[0] - .4, x[1] + .4, y[0] - .4, y[1] + .4, -.5, 1.7, "#46702F")
    a.out(coll, .1)


# ============================================================================ 大石公園
OCHRE, UMBER, UMBER2 = "#BD965C", "#5C493D", "#6E5849"
BEDS = [(-19.0, 4.0, -13.0, -8.5), (6.6, 31.0, -13.0, -8.5), (-19.0, 4.0, -5.7, -1.4)]       # 三块花圃 x0 x1 y0 y1
HALL = A3(-29, 3.5, 0)                                                            # 自然生活館正面墙中点；正面朝 +X
bed_z = lambda x, y: .13 + .05 * noise(np.asarray(x, float) * .5, np.asarray(y, float) * .7, 12)


def oishi_shapes():
    R_ = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    PAVE_, PATH_, TAR, PALE_ = "#CFC6B6", "#D9CCB0", "#8B8A89", "#C9C1B2"
    s = [(R_(-46, 46, -17.6, -14.3), PAVE_, "brick", 0.0),
         (R_(-25.4, -19.0, -14.3, 16.0), PALE_, "brick", 0.0), (R_(-46, -25.4, -14.3, -9.6), PALE_, "brick", 0.0),
         (R_(-19.0, 33.0, -8.5, -5.7), PATH_, "brick", pi / 2), (R_(4.0, 6.6, -14.3, 8.6), PATH_, "brick", 0.0), (R_(21.6, 43.6, -8.5, -3.6), PATH_, "brick", pi / 2),
         (R_(31.0, 34.0, -14.3, -8.5), PATH_, "brick", 0.0), (disc_poly(39.6, -11.6, 4.4, 28), PATH_, "brick", .3), (R_(-19.0, 43.4, 8.6, 11.4), PATH_, "brick", pi / 2), (R_(21.4, 23.6, -4.0, 9.0), PATH_, "brick", 0.0), (disc_poly(36.0, 13.2, 4.0, 26), PATH_, "brick", .3),
         (R_(-15.0, 16.0, 11.4, 23.0), TAR, "tar", 0.0), (R_(16.0, 24.0, 15.0, 24.0), TAR, "tar", 0.0)]
    return s + [(R_(*b), None, None, 0.0) for b in BEDS]


def OI_GROUND(coll):
    a = Asm("GROUND", 101, 0)
    r = a.rng
    M.idx["tar"], M.base["tar"] = M.idx["stone"], M.base["stone"]
    sh = oishi_shapes()
    inbed = lambda x, y: any(b[0] - .1 < x < b[1] + .1 and b[2] - .1 < y < b[3] + .1 for b in BEDS)
    ground(a, sh, .03, 3.4, curb=lambda x, y: not inbed(x, y) and abs(x) < 45.8 and y < 23.8 and not (y > 14.9 and 15.9 < x < 16.1))
    for x0, x1, y0, y1 in BEDS:                                                    # 花圃：翻松的土，四周压一圈原木
        nu, nv = int((x1 - x0) / .8), 6
        p = K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, bed_z(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v)], 1), nu, nv, x1 - x0, y1 - y0)
        a.put(p, "rock", SOIL, 0, k=1 + .16 * noise(p.V[:, 0] * 1.3, p.V[:, 1] * 1.9, 13), smooth=True, occ=.3)
        for p_, q_ in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            p_, q_ = A3(*p_, .09), A3(*q_, .09)
            L = float(np.linalg.norm(q_ - p_))
            m = max(1, int(L / 2.3))
            for i in range(m):
                u, v = p_ + (q_ - p_) * (i + .012) / m, p_ + (q_ - p_) * (i + .988) / m
                a.put(K.tube([u, v], [.085 * r.uniform(.92, 1.08)] * 2, 6), "wood", ("#A98A68", "#9A7C5C", "#B39471")[i % 3], .04, smooth=False)
    # 停车场：白线、车轮挡、P 牌
    line = lambda p, q, w=.10: a.put(T.quad(*[(*v, .040) for v in ((p[0] - w / 2, p[1]), (q[0] + w / 2, p[1]), (q[0] + w / 2, q[1]), (p[0] - w / 2, q[1]))] if abs(p[0] - q[0]) < .01 else [(*v, .040) for v in ((p[0], p[1] - w / 2), (q[0], p[1] - w / 2), (q[0], p[1] + w / 2), (p[0], p[1] + w / 2))]), "trim", "#F1EDE0", 0, occ=.2)
    for i in range(11):
        x = -13.4 + 2.6 * i
        line((x, 17.8), (x, 22.6))
        if i < 10:
            for s in (-.55, .55):
                a.b(x + 1.3 + s - .28, x + 1.3 + s + .28, 21.9, 22.05, .03, .15, "#D6D0C2", "stone", wear=.5)
    line((-13.4, 22.6), (12.6, 22.6))
    for x, sg in ((-9.0, 1), (6.0, -1)):                                           # 行车方向箭头
        a.put(T.poly([(x - sg * .9, 14.35, .040), (x + sg * .5, 14.35, .040), (x + sg * .5, 14.05, .040), (x + sg * 1.2, 14.5, .040), (x + sg * .5, 14.95, .040), (x + sg * .5, 14.65, .040), (x - sg * .9, 14.65, .040)][::sg]), "trim", "#F1EDE0", 0, occ=.2)
    with a.at((17.0, 12.6, 0)):
        pipe(a, [(0, 0, -.3), (0, 0, 2.9)], .04, "#C9CDCC", 7)
        a.B(-.40, .40, -.07, -.03, 2.1, 2.9, "#2E62A8", "trim", b=.02)
        T.picture(a, "parking", -.36, .36, 2.14, 2.86, -.075, "signlit")
        a.solid(-.08, .08, -.08, .08, 0, 2.9)
    a.out(coll, .6, props=dict(paved=json.dumps([[[round(float(q[0]), 2), round(float(q[1]), 2)] for q in s[0]] for s in sh if s[2]] + [[[b[0], b[2]], [b[1], b[2]], [b[1], b[3]], [b[0], b[3]]] for b in BEDS], separators=(",", ":")), note="paved：铺地和花圃的多边形（场地坐标），草避开"))


def HALL_(coll):
    """河口湖自然生活館：土黄墙、缓坡大屋顶，正中一座上收下张的深褐钟塔当门厅；左侧黑钢廊架露台，窗口卖蓝莓冰淇淋。"""
    a = Asm("HALL", 111)
    r = a.rng
    W, D, ze, tan = 12.0, 15.0, 4.1, .258
    with a.at(HALL, pi / 2):                                                       # 局部：X = 世界 +Y（右手边是北），−Y = 世界 +X（正面）
        a.put(T.cbox(r, -W - .1, W + .1, -.1, D + .1, -1.5, .18, .03), "stone", CONC, .02)
        S_ = T.sides(-W, W, 0, D)
        fr = "#3E3632"
        north = [dict(x=W + 4.7 + 1.42 * i, z=1.25, w=1.24, h=1.45, cell=("shop", "diner", "shop", "warm", "shop")[i], lit=True, frame=fr, panes=1) for i in range(5)]
        south = [dict(x=1.2, z=.18, w=1.9, h=2.25, cell="shop", lit=True, frame=fr, panes=2, sill=False), dict(x=5.3, z=1.05, w=1.9, h=1.25, cell="diner", lit=True, frame="#F1EADB", panes=1)]
        T.face(a, S_["F"], .18, ze, OCHRE, south + north, step=1.6)
        T.face(a, S_["R"], .18, ze, OCHRE, [dict(x=1.6 + 3.2 * i, z=1.4, w=1.5, h=1.1, frame=fr, cell=("lace", "blind", "drape", "plant")[i]) for i in range(4)], step=1.8)
        T.face(a, S_["L"], .18, ze, OCHRE, [dict(x=1.4 + 3.2 * i, z=.95, w=2.2, h=1.75, frame=fr, cell=("diner", "warm", "diner", "sky")[i], lit=True, panes=2) for i in range(4)], step=1.8)
        T.face(a, S_["B"], .18, ze, OCHRE, [dict(kind="door", x=4.0, z=.18, h=2.1, col="#6E6259", glass=None), dict(x=9, z=1.7, w=1.4, h=.8, cell="frost", frame=fr), dict(x=15, z=1.7, w=1.4, h=.8, cell="frost", frame=fr)], step=1.8)
        for k in "FB":
            with a.at(*S_[k][:2]):
                T.gable(a, 2 * W, ze, tan, OCHRE, n=10)
                for x0, x1 in (((0, W - 2.6), (W + 2.6, 2 * W)) if k == "F" else ((0, 2 * W),)):
                    a.b(x0, x1, -.03, 0, .18, .60, "#8F7048", "wall", skip="k")
        with a.at((0, 0, 0), pi / 2):                                               # 大屋顶：脊沿进深
            T.gable_roof(a, 0, D, -W, W, .9, .9, ze - .9 * tan + .12, tan, "#6B564A", nu=10, mat="corr", board=UMBER, soff="#A08A6E", gutter=None, barge=False)
        for y in (-.93, D + .93):                                                    # 山面的封檐板
            for s in SIDES:
                T.beam(a, (s * (W + .9), y, ze - .9 * tan + .06), (0, y, ze + W * tan + .06), .07, .42, "wood", UMBER, segs=3, up=(0, 0, 1))
        zr = ze + W * tan
        # 屋面上浅瓦的天窗小屋
        with a.at((-6.6, 8.4, 0), pi / 2):
            zq = ze + (W - 6.6) * tan
            T.wall(a, 2.2, zq - 1.0, zq + 1.5, "#C9AE80", [(-1.6, zq + .55, 3.2, .7)], "wall", 1.6, y=-1.3, x0=-2.2, dirt=False, eave=False)
            with a.at((0, -1.3, 0)):
                T.window(a, -1.6, zq + .55, 3.2, .7, cell="sky", lit=False, frame=fr, panes=3, lite=True)
            for x, q in ((-2.2, -1), (2.2, 1)):
                P = [(x, -1.3, zq - 1.0), (x, 1.3, zq - .6), (x, 1.3, zq + 2.1), (x, -1.3, zq + 1.5)]
                a.put(T.poly(P if q > 0 else P[::-1]), "wall", "#C9AE80", 0, occ=.3)
            a.put(T.poly([(2.2, 1.3, zq - .6), (-2.2, 1.3, zq - .6), (-2.2, 1.3, zq + 2.1), (2.2, 1.3, zq + 2.1)]), "wall", "#C9AE80", 0, occ=.3)
            T.sheetroof(a, (-2.6, -1.7, zq + 1.42), (1, 0, 0), unit(A3(0, 1, .235)), 5.2, 3.5, "#CDB79A", "corr", 5, 2)
            a.put(T.poly([(-2.6, 1.7, zq + 2.16), (2.6, 1.7, zq + 2.16), (2.6, -1.7, zq + 1.36), (-2.6, -1.7, zq + 1.36)]), "trim", "#A08A6E", 0)
        a.solid(-W, W, 0, D, 0, 6)
        # ---- 钟塔：下摆外张，往上收，四坡小帽
        Zs = np.array([0, .8, 1.7, 2.75, 4.2, 6.0, 8.2, 10.5])
        hw = np.interp(Zs, [0, 1.7, 4.2, 10.5], [4.2, 3.35, 2.62, 1.80])
        yf = np.interp(Zs, [0, 1.7, 4.2, 10.5], [-3.9, -3.25, -2.70, -1.85])
        yb = np.interp(Zs, [0, 6.0, 10.5], [.1, 1.9, 1.75])
        half = lambda z: float(np.interp(z, [0, 1.7, 4.2, 10.5], [4.2, 3.35, 2.62, 1.80]))
        front = lambda z: float(np.interp(z, [0, 1.7, 4.2, 10.5], [-3.9, -3.25, -2.70, -1.85]))
        dw = 1.65
        def q(P, col=UMBER, **k):                                                   # 竖贴的深色木板：贴图转 90°，木纹顺着高走
            p = T.poly(P)
            p.uv = np.asarray(p.uv)[:, ::-1] + r.uniform(0, 2, 2)
            a.put(p, "wood", col, .03, occ=.4, **k)
        for i in range(7):
            z0, z1 = Zs[i], Zs[i + 1]
            if z1 <= 2.76:                                                         # 门洞两侧
                for s in SIDES:
                    P = [(s * dw, yf[i], z0), (s * hw[i], yf[i], z0), (s * hw[i + 1], yf[i + 1], z1), (s * dw, yf[i + 1], z1)]
                    q(P if s > 0 else P[::-1])
            else:
                q([(-hw[i], yf[i], z0), (hw[i], yf[i], z0), (hw[i + 1], yf[i + 1], z1), (-hw[i + 1], yf[i + 1], z1)])
                if z0 > 5:
                    q([(hw[i], yb[i], z0), (-hw[i], yb[i], z0), (-hw[i + 1], yb[i + 1], z1), (hw[i + 1], yb[i + 1], z1)])
            for s in SIDES:
                P = [(s * hw[i], yf[i], z0), (s * hw[i], yb[i], z0), (s * hw[i + 1], yb[i + 1], z1), (s * hw[i + 1], yf[i + 1], z1)]
                q(P if s > 0 else P[::-1], UMBER2 if z1 < 3 else UMBER)
        for s in SIDES:                                                            # 棱线和竖向的分缝
            E = np.stack([s * hw, yf - .01, Zs], 1)
            pipe(a, E, .055, "#6B5648", 5)
            for f in (.18, .42, .66, .88):                                          # 压缝的竖条
                pipe(a, [(s * half(z) * f, front(z) - .005, z) for z in (2.80, 4.2, 6.5, 10.4)], .020, "#7A6455", 4)
            for y_ in (.30, .65):
                pipe(a, [(s * (half(z) + .004), front(z) + (float(np.interp(z, Zs, yb)) - front(z)) * y_, z) for z in (.4, 1.7, 4.2, 7.0, 10.4)], .020, "#7A6455", 4)
            struts(a, [(s * dw, front(0), .1)], [(s * dw, front(2.75), 2.75)], .07, "#6B5648", 5)
        struts(a, [(-dw, front(2.75) - .02, 2.75)], [(dw, front(2.75) - .02, 2.75)], .07, "#6B5648", 5)
        # 门洞里：两侧墙、顶、玻璃门
        for s in SIDES:
            P = [(s * dw, front(0), .1), (s * dw, -.6, .1), (s * dw, -.6, 2.75), (s * dw, front(2.75), 2.75)]
            a.put(T.poly(P[::-1] if s > 0 else P), "wall", "#8A7058", 0, occ=.5)
        a.put(T.poly([(-dw, -.6, 2.75), (dw, -.6, 2.75), (dw, front(2.75), 2.75), (-dw, front(2.75), 2.75)]), "wall", "#7A6350", 0, occ=.5)
        a.put(T.box(-dw, dw, -4.6, -.6, -1.0, .10, "b"), "stone", "#B9B1A2", 0)
        with a.at((0, -.62, 0)):
            T.window(a, -dw + .06, .12, 2 * dw - .12, 2.55, cell="shop", lit=True, frame="#2F2A28", panes=4, sill=False, d=.03)
        a.solid(-dw, dw, -.7, 0, 0, 3)
        for s in SIDES:
            a.solid(*sorted((s * dw, s * 4.1)), -3.8, 0, 0, 2.7)
        z0 = 10.5
        a.put(PG.loft([[(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)] for w, y0, y1, z in ((2.0, -2.08, 1.95, z0 - .02), (2.08, -2.16, 2.03, z0 + .10), (1.95, -2.03, 1.90, z0 + .16), (.10, -.15, .05, z0 + 1.45))]), "corr", "#B9A48C", 0)
        turn(a, [(.10, 0), (.05, .12), (.02, .7)], (0, -.05, z0 + 1.42), DARK, "glaze", 6)
        # 钟面：十二根白刻度，没有外圈；下面一串蓝莓
        tilt = -math.atan((front(10.5) - front(4.2)) / 6.3)
        with a.at((0, front(9.0) - .03, 9.0), R=K.rot(tilt, 0, 0)):
            for k in range(12):
                th = k * TAU / 12
                c, d = A3(sin(th), 0, cos(th)), .20 if k % 3 == 0 else .13
                struts(a, [c * (.92 - d)], [c * .92], .045 if k % 3 == 0 else .032, "#FBF8F0", 4)
            for th, L, w in ((.35, .50, .040), (.95, .72, .028)):
                struts(a, [(0, -.03, 0)], [(L * sin(th), -.03, L * cos(th))], w, "#FBF8F0", 4)
            a.put(lathe([(.004, -.04), (.07, -.04), (.07, .04), (.004, .04)], 8).turn(pi / 2, 0, 0), "glaze", "#FBF8F0", 0)
        with a.at((0, front(7.0) - .10, 7.0), R=K.rot(tilt, 0, 0)):
            for x, z, c in ((-.30, .12, 0), (0, .22, 1), (.30, .10, 0), (-.16, -.10, 1), (.16, -.12, 2), (.42, -.18, 1), (-.42, -.16, 2), (0, -.36, 0), (.28, -.42, 1), (-.26, -.42, 0), (.04, -.64, 2)):
                turn(a, [(.004, -.17), (.12, -.12), (.17, 0), (.12, .12), (.06, .15), (.06, .11), (.004, .09)], (x, -.05 - .03 * (c == 1), z), ("#4F6FB5", "#6B86C8", "#3F5A9C")[c], "glaze", 8)
            for x, z, t_ in ((-.34, .46, 2.3), (.06, .56, 1.5), (.42, .42, .8)):
                d = A3(cos(t_), 0, sin(t_))
                n_ = A3(-sin(t_), 0, cos(t_))
                c = A3(x, -.06, z)
                a.put(K.Piece([c - d * .26, c - n_ * .12 - UP * 0, c + d * .28, c + n_ * .12], [(0, 1, 2, 3)]).box_uv(), "glaze", "#6FA05A", 0)
        with a.at((0, front(3.4) - .035, 3.4), R=K.rot(-math.atan((front(4.2) - front(1.7)) / 2.5), 0, 0)):
            letters(a, "河口湖自然生活館", 0, -.30, .46, -.05, "#FBF8F0", .06, gap=1.10)
            letters(a, "ブルーベリーの館", 0, .40, .29, -.05, "#C9D4F0", .05, gap=1.16, bend=lambda q_: (-.075 * q_ * q_ + .10, math.atan(-.15 * q_)))
        a.mk("lantern", (0, -4.6, 2.9), reach=8.0)
        a.mk("lantern", (0, front(9) - 1.0, 9.0), reach=7.0)
        a.mk("door", (0, front(0), .1), 0)
        a.walk(rect(-dw, dw, -4.6, -.62, .10), [(-dw, -5.2, 0), (dw, -5.2, 0), (dw, -4.6, .10), (-dw, -4.6, .10)])
        # ---- 廊架露台（南边）：木平台高出 0.55，黑钢柱、百叶顶
        X0, X1, Y0, z = -15.4, -4.3, -5.6, .55
        a.put(T.box(X0, X1, Y0, -.02, -1.2, z - .06, "b"), "stone", "#A9A294", 0)
        for i in range(14):
            v0, v1 = Y0 + (Y0 * -1 - .02) * i / 14, Y0 + (Y0 * -1 - .02) * (i + 1) / 14
            a.b(X0, X1, v0 + .012, v1 - .012, z - .06, z, ("#9C7A58", "#8E6E4F", "#A88462")[i % 3], "wood", skip="b", wear=.4)
        a.solid(X0, X1, Y0, 0, -1, z - .04)
        nst = 4
        for i in range(nst - 1):                                                   # 台阶在靠塔的一头，朝正面下
            zz = z - z / nst * (i + 1)
            a.b(-8.8, -4.5, Y0 - .36 * (i + 1), Y0 - .36 * i, -.1, zz, "#8E6E4F", "wood", wear=.6)
        a.walk(rect(X0, X1, Y0, 0, z), [(-8.8, Y0 - .36 * nst, 0), (-4.5, Y0 - .36 * nst, 0), (-4.5, Y0, z), (-8.8, Y0, z)])
        blk = "#3A3634"
        px = np.linspace(X0 + .12, X1 - .12, 5)
        for x in px:
            for y in (Y0 + .12, -.35):
                a.b(x - .06, x + .06, y - .06, y + .06, z, z + 2.65, blk, "steel", skip="b")
                if y < -1:
                    a.solid(x - .08, x + .08, y - .08, y + .08, z, z + 2.6)
            a.b(x - .05, x + .05, Y0 - .3, -.03, z + 2.65, z + 2.83, blk, "steel")
        for y in (Y0 - .3, Y0 + .12, -.35):
            a.b(X0 - .2, X1 + .2, y - .05, y + .05, z + 2.65, z + 2.85, blk, "steel")
        for i in range(24):                                                        # 顶上的百叶
            x = X0 - .1 + (X1 - X0 + .2) * (i + .5) / 24
            a.put(T.box(x - .13, x + .13, Y0 - .25, -.05, z + 2.86, z + 2.89, ""), "steel", "#5A5450", 0)
        for p, q_ in (((X0, Y0), (-8.9, Y0)), ((X0, Y0), (X0, -.05)), ((X1, Y0 + .05), (X1, -3.8))):
            rail_fence(a, (*p, z), (*q_, z), 1.0, blk, 1.4, (.12, 1.0), .022, .028, pick_=.16)
        for x, y in ((-13.2, -3.9), (-13.2, -1.6), (-10.4, -2.0)):                    # 木桌凳
            a.B(x - .80, x + .80, y - .36, y + .36, z + .68, z + .74, "#B98D5E", "wood", b=.015)
            for s in SIDES:
                a.B(x - .75, x + .75, y + s * .66 - .14, y + s * .66 + .14, z + .40, z + .45, "#A87E52", "wood", b=.012)
                struts(a, [(x + s * .55, y - .70, z), (x + s * .55, y + .70, z)], [(x + s * .55, y + .12, z + .68), (x + s * .55, y - .12, z + .68)], .035, blk, 4)
                for u in (-.4, .4):
                    a.mk("seat", (x + u, y + s * .66, z + .45), pi if s < 0 else 0, high=.45)
            a.solid(x - .8, x + .8, y - .8, y + .8, z, z + .72)
        # 冰淇淋窗口：窗台、紫条雨棚、灯箱牌
        with a.at((-6.7 + .05, 0, z - .18)):
            a.B(-1.15, 1.15, -.42, .02, .98, 1.05, "#F1EADB", "glaze", b=.02)
            T.awning(a, -1.35, 1.35, 2.28, .95, .30, ["#7766AC", "#F6EFDF"], 9)
            T.picture(a, "menu", -1.62, -1.20, 1.10, 1.62, -.04)
        with a.at((-6.65, Y0 - .36, 0)):                                            # 廊架前沿挂的招牌
            a.B(-.95, .95, -.05, .05, z + 2.10, z + 2.60, "#6B6E72", "trim", b=.015)
            T.picture(a, "aisu", -.90, .90, z + 2.125, z + 2.575, -.055, "signlit")
        a.mk("window", (-6.65, -.1, 1.9), 0, w=1.9, h=1.2)
        a.mk("lantern", (-6.65, -1.0, 2.8), reach=7.0)
        a.mk("lantern", (-12.5, -2.8, 3.0), reach=8.0)
        a.mk("folk", (-6.2, -1.5, z), pi)
        a.mk("folk", (-7.4, -2.0, z), pi - .2)
        # 墙脚一圈毛石；北墙和廊柱上爬的藤
        for k in "FRL":
            with a.at(*S_[k][:2]):
                L, x = S_[k][2], 0.0
                while x < L - .05:
                    w_ = min(r.uniform(.42, .78), L - x)
                    if not (k == "F" and (W - 4.3 < x + w_ / 2 < W + 4.3 or 1.0 < x + w_ / 2 < 3.3)):
                        p = K.stone(r, w_ - .02, .20, r.uniform(.42, .56), n=1, corner=.24, rough=.03, cuts=1, skew=.02)
                        a.put(p.move(x + w_ / 2, -.05, .26), "rock", ("#B2A996", "#A39A88", "#BEB5A2", "#988F7F")[int(r.integers(4))], .04)
                    x += w_
        ivy(a, [(11.8, -.02, .2, 4.0, 1.5), (4.6, -.02, .3, 4.6, 1.1)], n=150)
        with a.at((0, D, 0), pi):                                                   # 背面：外机、送货的筐、水管
            for u in (-6.6, -5.4, 8.6):
                T.ac(a, u, -.32, 0)
                a.solid(u - .5, u + .5, -.6, 0, 0, .9)
            for q in range(4):
                T.crate(a, 5.4 + .7 * (q % 2), -.36, .25 * (q // 2), .56, .40, .24, None, ("#7766AC", "#A98660")[q % 2], .06 * (q - 1))
            a.solid(5.0, 6.5, -.6, 0, 0, .55)
            for u in (-W + .25, W - .25):
                T.pipe(a, u, -.06, .1, 3.9, "#7A6A58", .045)
        # 北边：矮墙花台、贴墙长凳
        a.B(4.4, 12.2, -2.1, -1.85, -.4, .62, "#A79F90", "stone", b=.03)
        a.B(11.95, 12.2, -1.85, 0, -.4, .62, "#A79F90", "stone", b=.03)
        a.B(4.4, 4.65, -1.85, 0, -.4, .62, "#A79F90", "stone", b=.03)
        mound(a, lambda u, v: np.stack([4.6 + 7.4 * u, -1.87 + 1.85 * v, .55 + .25 * smooth(0, .5, v)], 1), 12, 3, "#7F9A48", .10)
        a.solid(4.4, 12.2, -2.1, 0, 0, .62)
        border(a, 4.75, 11.85, -1.80, -.15, .72, [("marigold", ["#F2C832", "#F6D95E"]), ("daisy", ["#FBF6E6"]), ("lav", ["#8C78CC"])], 1.0)
        for x in (6.2, 9.6):
            bench(a, x, -2.55, 0, 2.2, "#A87E52", "#5E5A5C", back=False)
        for x in (12.9, 13.5):                                                       # 自动贩卖机一样的取水柜、垃圾桶
            turn(a, [(.21, 0), (.23, .78), (.255, .80), (.24, .90), (.004, .99)], (x + .3, -.5, 0), ("#5E9C93", "#B98D5E")[x > 13], "glaze", 9)
        T.banner(a, 4.9, -2.9, "nobori", h=2.35)
        T.banner(a, 7.6, -3.1, "nobori", h=2.35)
        T.banner(a, -4.4, -6.6, "nobori", h=2.35)
        for x in (-3.4, 3.0):                                                       # 门口的陶盆
            for k in range(2):
                cx, cy = x + .62 * k * np.sign(x), -4.75 - .10 * k
                turn(a, [(.22, 0), (.30, .34), (.33, .42), (.29, .43), (.26, .36)], (cx, cy, 0), "#D9D2C4", "stone", 10)
                shrub(a, cx, cy, .30, .55, bloom=["#F6E6D8", "#E9A3B4", "#F2CF5E"] if k else ["#8C7CC0", "#F8F4EA"], n=24, z=.34)
                a.solid(cx - .3, cx + .3, cy - .3, cy + .3, 0, .5)
    a.out(coll, .9)


def ivy(a, stems, n=120, kind="ivy", flowers_=None):
    """爬墙的藤：墙面局部坐标（−Y 朝外）。stems = [(x, y, z0, z1, 横向铺开)]，藤条弯弯往上，叶枝一片压一片。"""
    r = a.rng
    for x, y, z0, z1, w in stems:
        P0 = []
        for k in range(4):
            t = np.linspace(0, 1, 7)
            P = np.stack([x + w * (r.uniform(-.5, .5) * t + .10 * np.sin(t * 7 + k)), np.full(7, y - .02), z0 - .3 + (z1 - z0 + .3) * t * r.uniform(.6, 1.0)], 1)
            pipe(a, P, .012, "#6E5842", 3, "wood")
            P0.append(P)
        Q = np.concatenate(P0)
        i = r.integers(0, len(Q), n)
        C = Q[i] + np.stack([r.normal(0, w * .16, n), -r.uniform(.02, .09, n), r.normal(0, .16, n)], 1)
        C[:, 2] = np.maximum(C[:, 2], .05)
        N = np.broadcast_to(A3(0, -1, 0), (n, 3))
        D = unit(np.stack([r.normal(0, .8, n), r.uniform(-.30, -.05, n), r.uniform(-.5, .9, n)], 1))
        cards(a, kind, C, D, np.cross(D, N), r.uniform(.24, .38, n), r.uniform(.20, .32, n), pick(r, ["#5E9048", "#4E8040", "#74A85A"], n, .07), nrm=unit(N + UP * .4), sway=.010, occ=.25, tone=(.68, 1.12))
        if flowers_:
            m = n // 3
            flowers(a, C[:m] - A3(0, .07, 0), N[:m], .05, pick(r, flowers_, m), "petunia", sway=.012)


def border(a, x0, x1, y0, y1, z, mix, dens=1.0):
    """花境：叶丛打底，几种花一片片混着开。mix = [(花名, 颜色)]，花名 lav = 穗状花（鼠尾草一类）。"""
    r = a.rng
    S_ = (x1 - x0) * (y1 - y0) * dens
    m = int(13 * S_)
    C = np.stack([r.uniform(x0, x1, m), r.uniform(y0, y1, m), np.full(m, z - .04)], 1)
    D = unit(UP + r.normal(0, .42, (m, 3)))
    k = np.arange(m) % 3
    for q, (name, L, w) in enumerate((("spray_1", .36, .30), ("blades", .34, .28), ("lav_leaf", .30, .28))):
        i = k == q
        cards(a, name, C[i], D[i], rand_side(r, D[i]), L * r.uniform(.8, 1.2, i.sum()), w, pick(r, ["#6A9C4C", "#7DB058", "#5C8C45"], int(i.sum()), .07), nrm=unit(D[i] * .4 + UP), sway=.025, occ=.45, tone=(.50, 1.08))
    n = int(30 * S_)
    x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n)
    band = (np.floor((x - x0) / 1.15 + .8 * np.sin(y * 2.1) + r.normal(0, .25, n)) % len(mix)).astype(int)
    for q, (name, cols) in enumerate(mix):
        i = band == q
        c = int(i.sum())
        if not c:
            continue
        h = r.uniform(.26, .44, c)
        B_ = np.stack([x[i], y[i], np.full(c, z - .02)], 1)
        d = unit(UP + r.normal(0, .14, (c, 3)))
        s = rand_side(r, d)
        cards(a, "tulip_stem", B_, d, s, h, .010, pick(r, ["#7FA567"], c), nrm=UP, sway=.03, occ=.3, tone=(.6, 1.0))
        if name == "lav":
            for w in (s, np.cross(d, s)):
                cards(a, "lav_1", B_ + d * (h * .92)[:, None], d, w, r.uniform(.15, .21, c), .055, pick(r, cols, c, .06), nrm=unit(d + UP * .4), sway=.05, occ=.1)
        else:
            flowers(a, B_ + d * h[:, None], d - A3(0, .35, 0), r.uniform(.036, .052, c), pick(r, cols, c, .05), name, sway=.035)


def cairn(a, x, y):
    """门前的石丘：六角水泥台座，上面一圈圈码石头，尖顶。"""
    r = a.rng
    n, R = 6, 2.9
    turn(a, [(R + .12, -1.2), (R + .12, .10), (R, .12), (R, .70), (R + .06, .72), (R + .06, .84), (R - .28, .84), (R - .30, .66)], (x, y, 0), "#B7B0A2", "stone", n, False)
    t = np.arange(n) * TAU / n
    for i in range(n):                                                             # 台座侧面的方块纹
        p, q = A3(x + R * cos(t[i]), y + R * sin(t[i]), 0), A3(x + R * cos(t[(i + 1) % n]), y + R * sin(t[(i + 1) % n]), 0)
        L = float(np.linalg.norm(q - p))
        with a.at(p, math.atan2((q - p)[1], (q - p)[0]) + 0):
            for k in range(5):
                a.b(.12 + (L - .24) * k / 5 + .03, .12 + (L - .24) * (k + 1) / 5 - .03, -.045, 0, .22, .62, ("#C6BFB0", "#A9A294")[k % 2], "stone", skip="k", wear=.6)
    a.put(T.poly([(x + (R - .2) * cos(q), y + (R - .2) * sin(q), .74) for q in t]), "rock", SOIL, 0)
    turn(a, [(2.20, .60), (1.85, 1.25), (1.0, 2.05), (.1, 2.55)], (x, y, 0), "#7E776B", "rock", 14)
    for j, (q, z, s, m) in enumerate(((2.42, .92, .66, 20), (2.02, 1.28, .62, 17), (1.62, 1.64, .58, 14), (1.20, 1.98, .54, 11), (.78, 2.30, .48, 7), (.32, 2.56, .42, 4))):
        for i in range(m):
            th = (i + .5 * (j % 2) + r.uniform(-.12, .12)) * TAU / m
            p = K.stone(r, s * r.uniform(.95, 1.35), s * r.uniform(.62, .85), s * r.uniform(.55, .75), n=1, corner=.42, rough=.05, cuts=1)
            c = ("#A8A092", "#958D80", "#B6AD9C", "#8C8478", "#9EA08C")[int(r.integers(5))]
            a.put(p.turn(0, .10, 0).turn(0, 0, th + pi / 2).move(x + q * cos(th), y + q * sin(th), z), "rock", c if j < 4 else "#7E776B", .05, smooth=False)
    for i in range(46):                                                            # 石缝里长的草花
        th, q = r.uniform(0, TAU), r.uniform(.75, 2.55)
        p = A3(x + q * cos(th), y + q * sin(th), 2.55 - q * .62)
        o = A3(cos(th), sin(th), .5)
        k = 4
        D = unit(o + r.normal(0, .5, (k, 3)) + UP * .3)
        cards(a, "spray_1", np.tile(p, (k, 1)), D, rand_side(r, D), r.uniform(.16, .26, k), r.uniform(.14, .22, k), pick(r, ["#7DA860", "#8FB86C"], k), nrm=unit(o), sway=.01, occ=.3)
        flowers(a, p + o * .10 + r.normal(0, .07, (4, 3)), o, .034, pick(r, [["#F2C832"], ["#F6F0E4"], ["#D9668C"]][i % 3], 4), "daisy")
    a.solid(x - 2.6, x + 2.6, y - 2.3, y + 2.3, 0, 2.2)


def WATERFRONT(coll):
    """湖边：乱石护坡、压顶石矮堤、步道矮灯、面湖的长椅、小看台、观景小广场和园名石。"""
    a = Asm("LAKESIDE", 121)
    r = a.rng
    slope = lambda P, d: np.column_stack([P[:, 0], -19.05 - np.broadcast_to(d, len(P)) * .9 - .62 * (.28 - P[:, 1]), P[:, 1] + np.broadcast_to(d, len(P)) * .45])
    A_, B_ = np.array([(-46.0, -1.5), (46.0, -1.5), (46.0, .28), (-46.0, .28)]), None
    a.put(K.Piece(slope(A_, 0.0), [(0, 1, 2, 3)]).box_uv(), "rock", "#6E695D", 0)
    for P in SH.rubble(r, -46.0, 46.0, -1.5, .26, size=(1.12, .60), big=.18):
        if len(P) < 3:
            continue
        f = SH.facet(r, P, depth=.13 * r.uniform(.7, 1.3), bevel=.07, tilt=.12, gap=.025, place=slope, rounds=0, lean=True)
        c = K.srgb(("#A8A294", "#969184", "#B5AE9E", "#8C897E", "#A39C88")[int(r.integers(5))])
        wet = np.clip(-.25 - P[:, 1].mean(), 0, .8)
        a.put(K.Piece(f.V, f.F, f.wear, f.uv), "rock", np.clip(c * (1 - .35 * wet) + (K.srgb("#7F8F58") - c) * .30 * wet, 0, 1), .03, smooth=True)
    x = -46.0
    while x < 45.9:                                                                # 矮堤：一块接一块的长石
        L = min(r.uniform(1.0, 1.7), 46.0 - x)
        L = 46.0 - x if 46.0 - x - L < .6 else L
        p = K.stone(r, L - .02, r.uniform(.52, .64), r.uniform(.46, .58), n=1, corner=.26, rough=.03, cuts=1, skew=.03)
        a.put(p.move(x + L / 2, -18.75 + r.normal(0, .03), .16), "rock", ("#B5AE9E", "#A8A294", "#C0B8A6", "#9C978A")[int(r.integers(4))], .04)
        x += L
    a.solid(-46, 46, -19.1, -18.42, -1.5, .40)
    for i, x in enumerate(np.arange(-42.5, 44, 7.6)):                              # 步道边的黑色矮灯柱
        y = -14.05 if not any(b[0] - .3 < x < b[1] + .3 for b in BEDS[:2]) else -17.85
        turn(a, [(.10, 0), (.10, .74), (.085, .75)], (x, y, 0), "#33343A", "glaze", 9)
        a.put(lathe([(.082, .75), (.082, .93)], 9).move(x, y, 0), "lamp", "#FFE9BC", 0)
        turn(a, [(.082, .93), (.11, .94), (.11, 1.0), (.004, 1.02)], (x, y, 0), "#33343A", "glaze", 9)
        a.solid(x - .11, x + .11, y - .11, y + .11, 0, 1.0)
        a.mk("lantern", (x, y, .85), reach=5.0)
    for q in range(4):                                                             # 树荫下的圆场：四张长椅围着
        th = q * pi / 2 + pi / 4
        bench(a, 36.0 + 2.9 * cos(th), 13.2 + 2.9 * sin(th), th - pi / 2 + pi, 1.6, "#B98D5E", "#4E5254")
    for x in (-40, -33.5, -22, -11, .5, 9, 24, 36.8, 42.4):                         # 长椅面湖
        bench(a, x, -15.0 if x < 30 else -13.2, 0, 1.8, ("#A87E52", "#B98D5E")[int(x) % 2], "#4E5254")
    # 小看台：三级木台阶座，朝湖朝富士山
    x0, x1, yf_ = 9.0, 20.0, -4.9
    for i in range(3):
        y0, z = yf_ + 1.05 * i, .42 * (i + 1)
        a.put(T.box(x0, x1, y0 + .06, yf_ + 3.15, z - .42 if i else -.5, z - .05, "b" if i == 0 else "bk", .3, r), "stone", "#BDB6A8", .02)
        for j in range(3):
            a.B(x0 - .03, x1 + .03, y0 + .33 * j, y0 + .33 * (j + 1) - .012, z - .05, z, ("#B98D5E", "#A87E52", "#C49A6A")[(i + j) % 3], "wood", b=.012)
        a.walk(rect(x0, x1, y0, y0 + 1.05, z))
        a.solid(x0, x1, y0, yf_ + 3.15, z - .42, z - .04)
        for u in np.arange(x0 + 1.0, x1, 1.8):
            a.mk("seat", (float(u), y0 + .3, z), 0, high=.42)
    a.put(T.box(x0, x1, yf_ + 3.15, yf_ + 3.30, -.4, 1.62, "b", .4, r), "stone", "#BDB6A8", .02)
    a.B(x0 - .06, x1 + .06, yf_ + 3.08, yf_ + 3.38, 1.62, 1.72, "#A87E52", "wood", b=.015)
    a.solid(x0, x1, yf_ + 3.12, yf_ + 3.34, 0, 1.7)
    for s, xs in ((-1, x0), (1, x1)):                                              # 两头的步级
        for i in range(3):
            q0, q1 = sorted((xs, xs + s * 1.3))
            a.b(q0, q1, yf_ + 1.05 * i, yf_ + 3.15, .42 * i if i else -.3, .42 * (i + .5), "#C9C1B2", "stone", wear=.5)
            a.b(q0, q1, yf_ + 1.05 * i + .52, yf_ + 3.15, .42 * (i + .5), .42 * (i + 1), "#C9C1B2", "stone", wear=.5)
        q0, q1 = sorted((xs, xs + s * 1.3))
        a.walk([(q0, yf_ - .3, 0), (q1, yf_ - .3, 0), (q1, yf_ + 2.6, 1.26), (q0, yf_ + 2.6, 1.26)], rect(q0, q1, yf_ + 2.6, yf_ + 3.15, 1.26))
        rail_fence(a, (xs + s * 1.3, yf_ - .1, 0), (xs + s * 1.3, yf_ + 2.6, 1.26), .95, "#6B5F55", 1.5, (.5, 1.0))
        rail_fence(a, (xs + s * 1.3, yf_ + 2.6, 1.26), (xs + s * 1.3, yf_ + 3.2, 1.26), .95, "#6B5F55", 1.5, (.5, 1.0))
        rail_fence(a, (xs + s * 1.3, yf_ + 3.2, 1.26), (xs, yf_ + 3.2, 1.26), .95, "#6B5F55", 1.5, (.5, 1.0))
        a.solid(q0, q1, yf_ + 1.4, yf_ + 3.15, 0, .55)
    # 园名石：一块立石，刻着「大石公園」
    with a.at((39.6, -8.3, 0), 0):
        p = K.stone(r, 3.1, .85, 1.55, n=3, corner=.36, rough=.05, cuts=2, skew=.05)
        a.put(p.move(0, 0, .62), "rock", "#9A948A", .02, smooth=True)
        a.B(-1.16, 1.16, -.50, -.40, .40, 1.06, UMBER2, "wood", b=.03)
        letters(a, "大石公園", 0, .51, .44, -.53, "#FBF6EA", .03)
        for x, s in ((-1.9, .6), (1.8, .75), (2.4, .45)):
            a.put(K.stone(r, s * 1.3, s, s * .8, n=2, corner=.4, cuts=1).move(x, r.normal(0, .15), s * .22), "rock", "#A8A294", .04, smooth=True)
        a.solid(-1.6, 1.6, -.5, .45, 0, 1.4)
    # 湖区导览图
    for x, y, yaw in ((35.4, -7.4, 0), (-20.4, 14.4, pi / 2)):
        with a.at((x, y, 0), yaw):
            for s in SIDES:
                a.B(s * .86 - .06, s * .86 + .06, -.06, .06, -.3, 2.25, "#6B5F55", "wood", b=.015)
            a.B(-.92, .92, -.04, .04, .95, 2.12, "#EDE6D6", "glaze", b=.02)
            T.picture(a, "lakemap", -.76, .76, 1.02, 2.06, -.045, "signlit")
            a.put(T.slab([(-1.12, -.40, 2.34), (1.12, -.40, 2.34), (1.12, .36, 2.52), (-1.12, .36, 2.52)], .06), "corr", UMBER2, 0)
            a.solid(-.95, .95, -.08, .08, 0, 2.2)
    cairn(a, -16.0, 3.4)
    a.mk("folk", (12.0, -15.2, 0), 0)
    a.mk("folk", (13.0, -15.4, 0), .2)
    a.mk("folk", (-14.0, -7.0, 0), 0)
    a.mk("folk", (30.0, -5.6, 0), pi)
    a.mk("folk", (40.6, -12.6, 0), 0)
    a.mk("folk", (-22.6, -3.0, 0), -pi / 2)
    a.out(coll, .7)


# ---------------------------------------------------------------------------- 花のナイアガラ
NIA = A3(32.6, -2.9, 0)
nia_y = lambda x: .018 * (np.asarray(x, float)) ** 2                               # 微微往里弯
TIER, NW = 8, 9.0


def NIAGARA(coll):
    a = Asm("NIAGARA", 131)
    with a.at(NIA):
        n = 9
        xs = np.linspace(-NW, NW, n)
        for i in range(TIER):                                                      # 一级级木槽，跟着弧线走
            y, z = .62 * i, .30 + .40 * i
            for x0, x1 in zip(xs[:-1], xs[1:]):
                p, q = A3(x0, float(nia_y(x0)) + y, z), A3(x1, float(nia_y(x1)) + y, z)
                T.beam(a, p - A3(0, .20, 0), q - A3(0, .20, 0), .05, .24, "wood", ("#8E6E4F", "#9C7A58")[i % 2], warp=.001)
                a.put(T.slab([p + A3(0, -.20, -.06), q + A3(0, -.20, -.06), q + A3(0, .24, -.06), p + A3(0, .24, -.06)], .04), "wood", "#7A5E45", .02)
        for x in xs:                                                               # 斜撑架子
            y0 = float(nia_y(x))
            top = A3(x, y0 + .62 * (TIER - 1) + .28, .30 + .40 * (TIER - 1) + .1)
            struts(a, [A3(x, y0 - .22, -.4), A3(x, top[1], -.6), A3(x, y0 + 2.2, -.4)], [A3(x, y0 - .22, .30), top, A3(x, y0 + 2.2, 1.55)], .055, "#6E5643", 5)
            struts(a, [A3(x, y0 - .2, .10)], [top - UP * .1], .055, "#6E5643", 5)
        for z in (.6, 1.6, 2.6):
            P = np.stack([xs, nia_y(xs) + .62 * (TIER - 1) + .30, np.full(n, z)], 1)
            struts(a, P[:-1], P[1:], .045, "#7A5E45", 4)
        for x0, x1 in zip(xs[:-1], xs[1:]):                                          # 背面钉一层板条，从停车场那边看不见槽底
            for k in range(6):
                u, v = x0 + (x1 - x0) * (k + .08) / 6, x0 + (x1 - x0) * (k + .92) / 6
                yb = lambda x: float(nia_y(x)) + .62 * (TIER - 1) + .36
                a.put(T.poly([(v, yb(v), .10), (u, yb(u), .10), (u, yb(u), 3.10), (v, yb(v), 3.10)]), "wood", ("#8E6E4F", "#9C7A58", "#866648")[k % 3], .03)
                a.put(T.poly([(u, yb(u) - .02, .10), (v, yb(v) - .02, .10), (v, yb(v) - .02, 3.10), (u, yb(u) - .02, 3.10)]), "wood", "#6E5643", .03)
        a.B(-1.75, 1.75, -1.15, -1.08, .52, 1.08, "#6B6E72", "trim", b=.015)
        T.picture(a, "naiagara", -1.70, 1.70, .55, 1.05, -1.155, "signlit")
        for s in SIDES:
            a.B(s * 1.5 - .04, s * 1.5 + .04, -1.08, -1.0, -.3, 1.0, "#6E5643", "wood")
        a.solid(-1.75, 1.75, -1.16, -1.0, 0, 1.05)
        for x0, x1 in zip(xs[:-1], xs[1:]):
            y = float(nia_y((x0 + x1) / 2))
            for y0, y1, h in ((-.3, 1.2, .5), (1.2, 2.6, 1.5), (2.6, 4.75, 3.0)):
                a.solid(x0, x1, y + y0, y + y1, 0, h)
    a.out(coll, .5)
    b = Asm("NIAGARA_plant", 132, 0)
    r = b.rng
    PAL_ = [["#F7F2E8", "#F2E9DA"], ["#F2C948", "#EFB83A"], ["#EE8FA8", "#E9799A"], ["#D9483F", "#CB3F3A"], ["#9A7AC2", "#8B6AB8"], ["#F2A65A", "#EE9548"]]
    with b.at(NIA):
        for i in range(TIER):
            y, z = .62 * i, .30 + .40 * i
            nu = 40
            u = np.linspace(-NW + .1, NW - .1, nu + 1)
            sag = .10 + .09 * noise(u * 1.3, 0 * u + i * 3.1, 14)
            G = np.array([np.stack([u, nia_y(u) + y + dy, z + dz - (sag if k == 0 else 0 * u)], 1) for k, (dy, dz) in enumerate(((-.33, .02), (-.30, .17), (-.05, .25), (.20, .14)))])
            G += r.normal(0, .015, G.shape)
            p = Y.skin(G, wrap=False)
            p.uv = None
            nn = np.repeat(unit(np.array([(0, -1, .2), (0, -.8, .7), (0, -.1, 1), (0, .5, .8)])), nu + 1, 0)
            V = p.V
            b.put(K.Piece(V, p.F, None, np.array([(V[q][0], V[q][2] * 1.6 - V[q][1]) for f in p.F for q in f])), "leaf", "#5C8A3E", 0, k=np.repeat([.70, .95, 1.1, .8], nu + 1) * (1 + .12 * noise(V[:, 0] * 2, V[:, 2] * 3, 15)), smooth=True, nrm=nn, occ=.35)
            m = int(11.5 * 2 * NW)
            x = r.uniform(-NW + .12, NW - .12, m)
            t = r.beta(1.3, 1.6, m)                                                  # 0 垂在前沿下，1 槽面上
            dy, dz = np.interp(t, [0, .45, .8, 1], [-.36, -.33, -.10, .16]), np.interp(t, [0, .45, .8, 1], [-.10, .17, .28, .19])
            band = (np.floor((x + NW) / 3.0 + .42 * i + .22 * np.sin(x * .9 + i)) % len(PAL_)).astype(int)
            c = np.array([lin(PAL_[k])[int(q)] for k, q in zip(band, r.integers(0, 2, m))]) * r.normal(1, .05, (m, 1))
            N_ = unit(np.stack([0 * x, np.interp(t, [0, .6, 1], [-1, -.8, -.1]), np.interp(t, [0, .6, 1], [.15, .6, 1])], 1))
            flowers(b, np.stack([x, nia_y(x) + y + dy, z + dz], 1), N_, r.uniform(.055, .085, m), c, sway=.015 + .03 * (1 - t))
    b.out(coll, .4, props=dict(seasons="spring,summer,autumn", note="花のナイアガラ的花叶，冬天可以藏掉，只留木架"))


# ---------------------------------------------------------------------------- 随季节换的花圃
# CLUMP_<花>_<号>：一丛的原型（原点在根部地面中心）；BED_<花>：这一季的垄土和覆盖物，属性 at = [[x, y, z, yaw, 缩放, 原型号], …]，网页照它铺
def fan_dirs(r, n, tilt, start=0.0):
    """n 根从根部放射状长出的方向：中间直立、外圈倒开，用黄金角排，不扎堆。返回 (方位单位向量, 离中心 0–1, 倾角)。"""
    q = np.sqrt((np.arange(n) + .5) / n)
    th = np.arange(n) * 2.39996 + start + r.normal(0, .18, n)
    e = np.stack([np.cos(th), np.sin(th), 0 * th], 1)
    return e, q, np.radians(tilt) * q + r.normal(0, .05, n)


def clump_lavender(a, k):
    """一丛薰衣草：48 根细茎，先直后往外弯，顶上一穗 6–9 厘米的花（十字两片），根部一圈窄长的灰绿叶。"""
    r = a.rng
    n = (48, 44, 52)[k]
    e, q, tl = fan_dirs(r, n, (54, 60, 47)[k])
    L = r.uniform(.44, .53, n) * (1.03 - .16 * q)
    O = e * (.055 * q)[:, None]
    d0 = unit(e * np.sin(tl * .55)[:, None] + UP * np.cos(tl * .55)[:, None])
    d1 = unit(e * np.sin(tl * 1.18)[:, None] + UP * np.cos(tl * 1.18)[:, None])
    end = O + d0 * (L * .5)[:, None] + d1 * (L * .5)[:, None]
    mid = O + d0 * (L * .5)[:, None]
    N = unit(e * (.25 + q)[:, None] + UP * .75)
    S0 = rand_side(r, d0)
    # 茎两段：下段在下、上段接着弯出去
    g = pick(r, ["#8FA57C", "#9DB08A", "#84996F"], n, .05)
    cards(a, "lav_stem", O, d0, S0, L * .5, .030, g * .82, uv=(0, 1, 0, .52), nrm=N, occ=.5, sway=.012, tone=(.60, .95))
    cards(a, "lav_stem", mid, d1, S0, L * .5, .028, g, uv=(0, 1, .48, 1), nrm=N, sway=.030, tone=(.95, 1.05))
    hue = [["#6A5BC0", "#7A66C8", "#5F55B4", "#8A74CE"], ["#7B5FBE", "#8E6CC8", "#6E58B8", "#A084D4"], ["#6658BA", "#9A7FD0", "#7C68C4", "#B49ADC"]][k]
    c = pick(r, hue, n, .07) * (.80 + .30 * (1 - q))[:, None]
    H, W = r.uniform(.070, .098, n), r.uniform(.030, .037, n)
    S1 = rand_side(r, d1)
    for s in (S1, np.cross(d1, S1)):
        for v in range(3):
            i = np.arange(n) % 3 == v
            cards(a, "lav_%d" % v, (end - d1 * .012)[i], d1[i], s[i], H[i], W[i], c[i], nrm=N[i], sway=.034, occ=.1, tone=(.80, 1.12))
    m = 15                                                                         # 基部叶丛：两圈，朝外张
    e, q, tl = fan_dirs(r, m, 72, .7)
    tl = np.maximum(tl, .35)
    d = unit(e * np.sin(tl)[:, None] + UP * np.cos(tl)[:, None])
    cards(a, "lav_leaf", e * .02, d, np.cross(UP, e), r.uniform(.20, .30, m), r.uniform(.15, .21, m), pick(r, ["#7E9672", "#8CA27E", "#71896A"], m, .05), nrm=unit(e * .5 + UP), sway=.010, occ=.55, tone=(.55, 1.05))


def clump_kochia(a, k):
    """一棵地肤：蓬松的圆球，密密的羽状细枝往外张，红里透粉，靠地的几枝还是黄绿。"""
    r = a.rng
    R = (.33, .30, .35)[k]
    c0 = A3(0, 0, R * .98)
    top, low = [("#D5434F", "#B9713C"), ("#C93652", "#A8553A"), ("#DD5A55", "#B08A45")][k]
    p = lathe([(.05, 0), (R * .40, R * .24), (R * .58, R * .72), (R * .58, R * 1.20), (R * .36, R * 1.54), (.004, R * 1.64)], 8)
    x, y, w, h = FPOS["fuzz"]                                                       # 芯：密实的细枝，免得透光
    q = np.arctan2(p.V[:, 1], p.V[:, 0]) / TAU
    uv = []
    for f in p.F:
        u = np.array([q[i] for i in f])
        u = np.where(u.max() - u > .5, u + 1, u)
        uv += [(x + .02 + (w - .04) * ((uu + .5) / 1.12), y + .02 + (h - .04) * p.V[i][2] / (R * 1.64)) for uu, i in zip(u, f)]
    t = np.clip(p.V[:, 2] / (R * 1.8), 0, 1)[:, None]
    a.put(K.Piece(p.V, p.F, None, np.array(uv)), "flora", WHITE, 0, k=(lin(low) * (1 - t) + lin(top) * t) * .46 / FMEAN["fuzz"], smooth=True, nrm=unit(p.V - c0), occ=.5)
    n = 124
    d = unit(np.stack([np.cos(np.arange(n) * 2.39996), np.sin(np.arange(n) * 2.39996), 0 * np.arange(n)], 1) * np.sqrt(np.clip(1 - np.linspace(-.93, .985, n) ** 2, 0, 1))[:, None] + UP * np.linspace(-.93, .985, n)[:, None])
    d = unit(d + r.normal(0, .07, (n, 3)))
    g = unit(d * .84 + UP * (.18 + .34 * np.clip(d[:, 2:3] + .5, 0, 1)))                # 枝条朝上斜着长，贴地的往外平伸
    z = d[:, 2:3] * .5 + .5
    c = pick(r, [top], n, .045) * z ** .7 + pick(r, [low], n, .06) * (1 - z ** .7)
    c *= .84 + .24 * z
    O = c0 + d * R * .50
    cards(a, "kochia_0", O, g, rand_side(r, g), r.uniform(.21, .27, n) * R / .33, r.uniform(.14, .19, n) * R / .33, c, seg=1, nrm=unit(d + UP * .35), sway=.014, occ=.25, tone=(.62, 1.12))
    m = 40                                                                         # 外层再插几枝长短不齐的，轮廓才蓬松
    i = r.choice(n, m, replace=False)
    g = unit(d[i] * .95 + UP * .35 + r.normal(0, .12, (m, 3)))
    cards(a, "kochia_1", c0 + d[i] * R * .72, g, rand_side(r, g), r.uniform(.20, .27, m) * R / .33, r.uniform(.13, .17, m) * R / .33, c[i] * 1.06, nrm=unit(d[i] + UP * .4), sway=.018, occ=.1, tone=(.72, 1.14))


TULIP = [("#D93A3C", "#F0705C"), ("#F2C22E", "#F8DC6A"), ("#EC7F9E", "#F7B4C4"), ("#F6F0E4", "#FFFDF6"), ("#7D4C9E", "#A77CC2"), ("#EC7E34", "#F6AC62")]


def clump_tulip(a, k):
    """一簇五株郁金香，同一个颜色：六片花瓣里外两层合成杯，直茎，每株两三片带弧度的宽叶。"""
    r = a.rng
    c0, c1 = (K.to_lin(q) for q in TULIP[k])
    m = 5
    e, q, _ = fan_dirs(r, m, 10, r.uniform(0, 6))
    B_ = e * (.155 * q)[:, None] + r.normal(0, .012, (m, 3)) * A3(1, 1, 0)
    for i in range(m):
        H = r.uniform(.30, .40)
        d = unit(UP + r.normal(0, .07, 3) * A3(1, 1, 0) + e[i] * .08)
        T_ = B_[i] + d * H
        s = rand_side(r, d[None])[0]
        for side in (s, np.cross(d, s)):
            cards(a, "tulip_stem", B_[i], d, side, H + .01, .016, None, nrm=unit(A3(0, -.5, .8)), sway=.030, occ=.3, tone=(.70, 1.05))
        ph = r.uniform(0, TAU)
        op = r.uniform(.0, .10)                                                    # 开合
        for ring in (1, 0):                                                        # 里层三片、外层三片
            for j in range(3):
                th = ph + j * TAU / 3 + ring * TAU / 6
                o = cos(th) * s + sin(th) * np.cross(d, s)
                sd = np.cross(d, o)
                r0, r1, r2 = .010, .034 - .006 * ring + op * .1, .022 - .006 * ring + op * .3
                h = .078 * r.uniform(.94, 1.06)
                P = [T_ - d * .004 + o * r0, T_ + d * h * .42 + o * r1, T_ + d * h + o * r2]
                W = .056 - .006 * ring
                x, y, w, hh = FPOS["petal"]
                V, uv, kk, nn = [], [], [], []
                for t, (p, wd) in zip((0, .46, 1), zip(P, (W, W, W))):
                    for u in (-1, 0, 1):
                        V.append(p + sd * u * wd * .5 - o * (.010 if u and 0 < t < 1 else .006 if u else 0))
                        uv.append((x + w * (.5 + .47 * u), y + .008 + (hh - .02) * t))
                        kk.append((c0 * (1 - t) + c1 * t) * (.80 if ring else 1.0) * (1.04 if u == 0 else .94) * (.80 + .28 * t) / FMEAN["petal"])
                        nn.append(unit(o + sd * u * .6 + d * .35))
                F = [(b * 3 + u, b * 3 + u + 1, b * 3 + u + 4, b * 3 + u + 3) for b in range(2) for u in range(2)]
                a.put(K.Piece(np.array(V), F, None, np.array([uv[g] for f in F for g in f])), "flora", WHITE, 0, k=np.array(kk), smooth=True, nrm=np.array(nn), sway=.034, occ=.12)
        nl = 3 if i % 2 else 2
        for j in range(nl):
            th = ph + .6 + j * TAU / nl + r.normal(0, .2)
            o = A3(cos(th), sin(th), 0)
            LL = r.uniform(.24, .33)
            cards(a, "tulip_leaf", B_[i] + o * .006 + UP * .005, unit(UP + o * .30), np.cross(UP, o), LL, r.uniform(.052, .070), pick(r, ["#7FA873", "#8DB47E", "#6F9A64"], 1, .05), seg=3, bend=o * LL * .34 - UP * LL * .10, nrm=unit(o * .6 + UP * .7), sway=.016, occ=.3, tone=(.62, 1.08))


def clump_bare(a, k):
    """冬天剪过的薰衣草桩：短短一蓬灰褐老枝，根上留着几片灰绿的旧叶。"""
    r = a.rng
    n = (15, 13, 17)[k]
    e, q, tl = fan_dirs(r, n, 62)
    tl = np.maximum(tl, .12)
    d = unit(e * np.sin(tl)[:, None] + UP * np.cos(tl)[:, None])
    s = rand_side(r, d)
    L = r.uniform(.17, .25, n)
    cards(a, "twig", e * .015, d, s, L, r.uniform(.12, .17, n), pick(r, ["#9A8A7A", "#A9998A", "#87796B"], n, .05), nrm=unit(e * .5 + UP * .8), sway=.004, occ=.4, tone=(.55, 1.12))
    m = 7
    e, q, tl = fan_dirs(r, m, 80, 1.1)
    d = unit(e * np.sin(np.maximum(tl, .6))[:, None] + UP * np.cos(np.maximum(tl, .6))[:, None])
    cards(a, "lav_leaf", e * .02, d, np.cross(UP, e), r.uniform(.12, .18, m), r.uniform(.10, .15, m), pick(r, ["#8C957C", "#99A088", "#7D8670"], m, .05), nrm=unit(e * .5 + UP), sway=.004, occ=.5, tone=(.55, 1.0))


def spots(dx, dy, seed, jit=.10, edge=.34):
    """花圃里错位密植的落点。返回 (n, 3) 和每点 (第几块, 第几排)。"""
    r = np.random.default_rng(seed)
    out, row = [], []
    for k, (x0, x1, y0, y1) in enumerate(BEDS):
        ny = int(round((y1 - y0 - 2 * edge) / dy)) + 1
        for j, y in enumerate(np.linspace(y0 + edge, y1 - edge, ny)):
            nx = int(round((x1 - x0 - 2 * edge) / dx)) + 1
            xs = np.linspace(x0 + edge, x1 - edge, nx)
            if j % 2:
                xs = (xs[1:] + xs[:-1]) / 2
            out.append(np.stack([xs, np.full(len(xs), y)], 1) + r.normal(0, jit, (len(xs), 2)) * [dx, dy * .5])
            row += [(k, j)] * len(xs)
    P = np.concatenate(out)
    return np.column_stack([P, bed_z(P[:, 0], P[:, 1])]), np.array(row), r


def bed_ground(a, dy, edge, col, h=.075):
    """一垄垄拱起的土，垄沟在排与排之间。返回地面高度函数。"""
    def top(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        z = bed_z(x, y) + .012
        for x0, x1, y0, y1 in BEDS:
            ny = int(round((y1 - y0 - 2 * edge) / dy)) + 1
            ys = np.linspace(y0 + edge, y1 - edge, ny)
            near = np.min(np.abs(y[..., None] - ys), -1)
            z = np.where((y > y0) & (y < y1) & (x > x0) & (x < x1), z + h * np.clip(1 - near / ((ys[1] - ys[0]) * .40), 0, 1) ** .7 * (1 + .5 * noise(x.ravel() * 1.9, y.ravel() * 3.1, 16).reshape(x.shape)), z)
        return z
    for x0, x1, y0, y1 in BEDS:
        ny = int(round((y1 - y0 - 2 * edge) / dy)) + 1
        ys = np.linspace(y0 + edge, y1 - edge, ny)
        step = ys[1] - ys[0]
        v = np.unique(np.concatenate([[y0 + .10], *[(y - step * .36, y - step * .16, y + step * .16, y + step * .36) for y in ys], [y1 - .10]]).clip(y0 + .10, y1 - .10))
        u = np.linspace(x0 + .10, x1 - .10, int((x1 - x0) / 1.5) + 1)
        U, V_ = np.meshgrid(u, v)
        near = np.min(np.abs(V_[..., None] - ys), -1)
        Z = top(U, V_)
        P = np.stack([U, V_, Z], -1).reshape(-1, 3)
        n = len(u)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(v) - 1) for i in range(n - 1)]
        a.put(K.Piece(P, F, None, np.array([P[i][:2] for f in F for i in f])), "rock", col, 0, k=(.66 + .50 * np.clip(1 - near.ravel() / (step * .40), 0, 1)) * (1 + .12 * noise(P[:, 0] * 2.3, P[:, 1] * 2.9, 17)), smooth=True, occ=.3)
    return top


BED_DEF = dict(                                                                    # 原型函数、几种、丛距、排距、缩放、季节
    lavender=(clump_lavender, 3, .56, .60, (.94, 1.16), "summer"), kochia=(clump_kochia, 3, .74, .72, (.86, 1.14), "autumn"),
    tulip=(clump_tulip, 6, .47, .50, (.90, 1.12), "spring"), bare=(clump_bare, 3, .56, .60, (.90, 1.20), "winter"))


def BED(kind):
    def make(coll):
        fn, protos, dx, dy, sc, season = BED_DEF[kind]
        a = Asm("BED_" + kind, 140 + len(kind), 0)
        r = a.rng
        edge = .34 if kind != "kochia" else .42
        P, row, q = spots(dx, dy, 7 + len(kind), .07, edge)
        top = bed_ground(a, dy, edge, dict(lavender="#6E5442", kochia="#745640", tulip="#6A4F3D", bare="#75604E")[kind], .05 if kind == "tulip" else .075)
        n = len(P)
        if kind == "tulip":                                                         # 一垄一个颜色，隔两排换
            pr = (row[:, 1] // 2 + 2 * row[:, 0]) % 6
        elif kind == "lavender":                                                    # 三种混着，每隔几排偏一偏色，远看是一道道浪
            pr = np.where(q.random(n) < .30, q.integers(0, 3, n), np.array([0, 0, 1, 1, 2, 0, 1, 2])[row[:, 1] % 8])
        else:
            pr = q.integers(0, protos, n)
        s = q.uniform(*sc, n)
        yaw = q.uniform(0, TAU, n)
        P[:, 2] = top(P[:, 0], P[:, 1]) - .02
        at_ = [[round(float(x), 2), round(float(y), 2), round(float(z), 3), round(float(w), 2), round(float(k), 2), int(i)] for (x, y, z), w, k, i in zip(P, yaw, s, pr)]
        m = dict(lavender=190, kochia=240, tulip=110, bare=560)[kind]                 # 垄上的覆盖物：落花、落叶、稻草
        i = q.integers(0, n, m)
        C = P[i] + np.column_stack([q.normal(0, dx * .5, m), q.normal(0, dy * .4, m), np.zeros(m)])
        ok = np.any([(C[:, 0] > b[0] + .3) & (C[:, 0] < b[1] - .3) & (C[:, 1] > b[2] + .3) & (C[:, 1] < b[3] - .3) for b in BEDS], 0)
        C = C[ok]
        C[:, 2] = top(C[:, 0], C[:, 1]) + .022
        m = len(C)
        th = q.uniform(0, TAU, m)
        cards(a, "straw" if kind in ("bare", "kochia") else "litter", C - np.stack([np.cos(th), np.sin(th), 0 * th], 1) * .16, np.stack([np.cos(th), np.sin(th), 0 * th], 1), np.stack([-np.sin(th), np.cos(th), 0 * th], 1), q.uniform(.30, .44, m) * (1.25 if kind == "bare" else 1), q.uniform(.26, .38, m) * (1.25 if kind == "bare" else 1),
              pick(q, dict(lavender=["#8F7CC6", "#A896D4"], kochia=["#C98A5A", "#B8583F"], tulip=["#EC9AAE", "#F2D27A", "#F3ECE0"], bare=["#D6BD88", "#C6AA74"])[kind], m, .05), nrm=UP, occ=.2)
        a.out(coll, .3, props=dict(season=season, at=json.dumps(at_, separators=(",", ":")), count=n, note="at=[x,y,z,yaw,缩放,原型号]，原型是 CLUMP_%s_<号>；四个 BED_ 同一块花圃，按季节只显示一个" % kind))
        print("   %s：%d 丛" % (kind, n), flush=True)
        for k in range(protos):
            b = Asm("CLUMP_%s_%d" % (kind, k), 200 + 17 * k + len(kind), 0)
            fn(b, k)
            row_ = list(BED_DEF).index(kind)
            p = (-10 + 2.0 * k, 34 + 2.5 * row_, 0)                                  # 错开摆在场地外，网页只取形状
            for w in range(len(b.V)):
                b.V[w] = b.V[w] + A3(*p)
            b.out(coll, .22, at=p, props=dict(of="BED_" + kind, index=k))
    return make



def reeds(a, x, y, tall, z=.02):
    """一丛芒草：几片叶丛交叉着插，高的再抽几枝芦花；矮的开黄花。"""
    r = a.rng
    m = 9
    th = np.arange(m) * TAU / m + r.normal(0, .2, m)
    e = np.stack([np.cos(th), np.sin(th) * .6, 0 * th], 1)
    k = 1.25 if tall else .78
    D = unit(UP + e * r.uniform(.12, .55, m)[:, None])
    B_ = A3(x, y, z) + e * .10
    cards(a, "blades", B_, D, rand_side(r, D), r.uniform(.60, .86, m) * k, r.uniform(.42, .58, m) * k, pick(r, ["#8BB055", "#9DBB63", "#79A04B"], m, .06), seg=2, bend=e * .16 * k - UP * .05, nrm=unit(e * .4 + UP), sway=.06, occ=.35, tone=(.55, 1.10))
    if tall:
        q = 6
        D = unit(UP + e[:q] * r.uniform(.08, .30, q)[:, None])
        L = r.uniform(.95, 1.25, q)
        S_ = rand_side(r, D)
        cards(a, "lav_stem", B_[:q], D, S_, L, .034, pick(r, ["#B5B07A"], q), nrm=unit(e[:q] * .4 + UP), sway=.08, occ=.2)
        for s_ in (S_, np.cross(D, S_)):
            cards(a, "reed", B_[:q] + D * (L * .90)[:, None], D, s_, r.uniform(.28, .38, q), .085, None, seg=2, bend=e[:q] * .07 - UP * .02, nrm=unit(e[:q] * .4 + UP), sway=.10, occ=.05)
    else:
        q = 9
        flowers(a, B_[r.integers(0, m, q)] + np.stack([r.normal(0, .12, q), r.normal(0, .08, q), r.uniform(.34, .56, q)], 1), UP - A3(0, .6, 0), .046, pick(r, ["#F2B84B", "#EE9A3E", "#E2703A"], q), "daisy", sway=.05)


def OI_GARDEN(coll):
    """不随季节整块换的草木：矮篱、灌木、湖边的芒草、岸边花；树只给落点。"""
    a = Asm("GARDEN", 151, 0)
    r = a.rng
    for p, q in (((-18.6, 7.9), (3.4, 7.9)), ((7.2, 7.9), (20.8, 7.9)), ((24.4, 3.6), (43.4, 3.6)), ((-15.6, 23.6), (15.6, 23.6)), ((-45.6, -9.2), (-45.0, 23.4)), ((-28, 23.6), (-16, 23.6)), ((24.6, 23.6), (45.4, 23.6)), ((45.4, 23.6), (45.4, -5.0))):
        hedge(a, p, q, .95, .60, "#6BA24A", cards=1.2, seg=1.8)
    for x, y, s, b in ((22.8, -9.8, 0, 0), (-17.2, 6.2, .6, 1), (-12.4, 6.4, .5, 0), (2.4, 5.4, .7, 2), (8.4, 1.4, .7, 1), (10.2, 2.6, .55, 0), (18.6, 2.2, .7, 2), (20.4, 3.0, .6, 0), (43.8, -2.0, .7, 1), (43.6, .6, .6, 0), (35.6, -14.0, 0, 0), (45.0, -13.6, .6, 2), (26, 13.4, .8, 1), (31, 16.6, .7, 0), (41.6, 16.8, .8, 2), (28.6, 14, .8, 0), (41, 13.4, .9, 1), (-8.6, 2.2, .7, 1), (-3.0, 1.6, .6, 2)):
        if s:
            shrub(a, x, y, s, bloom=(["#8FA9D6", "#A9BCE4"], ["#E9A3B4", "#F8F4EA"], None)[b])
            a.solid(x - s * .7, x + s * .7, y - s * .7, y + s * .7, 0, s)
    # 上层小路和看台边的花境
    A_ = [("cosmos", ["#E98FB0", "#F4D6E0", "#C94F7C"]), ("lav", ["#6E62C4", "#8574CE"]), ("marigold", ["#F0A030", "#F2C040"]), ("daisy", ["#FBF7EC"])]
    B_ = [("lav", ["#C8405C", "#D85A6C"]), ("petunia", ["#F6F0E8", "#EFA9BC"]), ("cosmos", ["#F2C24A", "#EE9A3E"])]
    for b in ((-18.4, 3.2, 7.0, 7.55, A_), (7.6, 19.2, 7.0, 7.55, B_), (24.6, 43.0, 4.05, 4.75, A_), (24.6, 43.0, 7.5, 8.15, B_), (-18.6, 3.6, -.95, -.35, B_), (34.6, 35.3, -13.6, -9.0, A_)):
        border(a, *b[:4], .03, b[4])
    # 堤边一丛丛的芒草和矮花
    for x in np.arange(-44, 45, 2.1):
        x = float(x + r.normal(0, .5))
        if r.random() < .22 or abs(x) > 45:
            continue
        reeds(a, x, -18.12 + r.normal(0, .06), r.random() < .42)
    for k, x, y, h in (("sakura", -24, 18.8, 5.5), ("sakura", -31, 19.4, 6.0), ("birch", -38, 19.8, 7), ("oak", 27, 18.5, 7), ("oak", 35, 19.0, 7.5), ("birch", 44, 14.5, 6.5), ("sakura", 22.4, 13.6, 5.0), ("birch", 30, 15.6, 6), ("sakura", -11, 4.6, 4.5), ("sakura", 13.6, 5.2, 4.5), ("spruce", 43, 20.6, 8), ("spruce", -43.4, 20.4, 8)):
        tree(a, k, x, y, h)
    a.out(coll, .6)


# ============================================================================ 大石公園远景
def oishi_far(coll):
    a = Asm("OISHI_far", 161, 0)

    def block(x0, x1, y0, y1, z0, z1, col, skip="b"):
        a.put(T.box(x0, x1, y0, y1, z0, z1, skip), "far", col, 0)
    with a.at(HALL, pi / 2):
        W, D, ze, zr = 12.0, 15.0, 4.1, 7.2
        block(-W, W, 0, D, -1.2, ze, OCHRE, "bt")
        for y, s in ((0, 1), (D, -1)):
            P = [(-W, y, ze), (W, y, ze), (0, y, zr)]
            a.put(K.Piece(P, [(0, 1, 2) if s > 0 else (2, 1, 0)]).box_uv(), "far", OCHRE, 0)
        P = [(-W - .9, -.9, ze - .15), (0, -.9, zr + .1), (W + .9, -.9, ze - .15), (-W - .9, D + .9, ze - .15), (0, D + .9, zr + .1), (W + .9, D + .9, ze - .15)]
        V = P + [(x, y, z - .35) for x, y, z in P]
        F = [(0, 1, 4, 3), (1, 2, 5, 4), (9, 10, 7, 6), (10, 11, 8, 7), (6, 7, 1, 0), (7, 8, 2, 1), (3, 4, 10, 9), (4, 5, 11, 10), (0, 3, 9, 6), (8, 11, 5, 2)]
        a.put(K.Piece(V, F).box_uv(), "far", "#6B564A", 0)
        z = [0, 1.7, 4.2, 10.5]
        rg = [[(-w, y0, h), (w, y0, h), (w, y1, h), (-w, y1, h)] for h, w, y0, y1 in zip(z, (4.2, 3.35, 2.62, 1.8), (-3.9, -3.25, -2.7, -1.85), (.1, .6, 1.5, 1.75))]
        a.put(PG.loft(rg), "far", UMBER, 0)
        a.put(PG.loft([[(-w, -w - .05, h), (w, -w - .05, h), (w, w - .05, h), (-w, w - .05, h)] for w, h in ((2.05, 10.5), (2.05, 10.65), (.1, 11.95))]), "far", "#B9A48C", 0)
        a.put(K.Piece([(-1.65, -3.95, .1), (1.65, -3.95, .1), (1.65, -3.10, 2.75), (-1.65, -3.10, 2.75)], [(0, 1, 2, 3)]).box_uv(), "far", "#3A332F", 0)
        a.put(K.Piece([(.78 * cos(q), -2.12, 9.0 + .78 * sin(q)) for q in np.arange(10) * TAU / 10], [tuple(range(10))]).box_uv(), "far", "#8A7E74", 0)
        a.put(K.Piece([(-2.1, -3.0, 3.1), (2.1, -3.0, 3.1), (2.1, -2.92, 3.55), (-2.1, -2.92, 3.55)], [(0, 1, 2, 3)]).box_uv(), "far", "#C9C0B4", 0)
        block(5, 11.6, -.05, .02, 1.25, 2.7, "#4F6A70", "bk")
        block(-15.4, -4.3, -5.6, 0, -1, .55, "#8E7A62")
        block(-15.6, -4.1, -5.9, 0, 3.2, 3.42, "#4A4542", "")
        for x in np.linspace(-15.3, -4.4, 5):
            struts(a, [(x, -5.5, .5)], [(x, -5.5, 3.3)], .08, "#3A3634", 3, "far")
    V = np.array([(-46, -20.2, -1.5), (46, -20.2, -1.5), (46, -19.05, .3), (-46, -19.05, .3), (46, -18.4, .4), (-46, -18.4, .4), (46, -18.4, 0), (-46, -18.4, 0)])
    a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7)]).box_uv(), "far", "#A39C8C", 0)
    flat = lambda x0, x1, y0, y1, z, col: a.put(K.Piece(rect(x0, x1, y0, y1, z), [(0, 1, 2, 3)]).box_uv(), "far", col, 0)
    for k, (x0, x1, y0, y1) in enumerate(BEDS):                                    # 花圃：七百米外才看见，四季用一个中性的灰绿
        for j in range(3):
            v0, v1 = y0 + .2 + (y1 - y0 - .4) * j / 3, y0 + .2 + (y1 - y0 - .4) * (j + 1) / 3
            V = [(x0 + .2, v0, .05), (x1 - .2, v0, .05), (x1 - .4, (v0 + v1) / 2, .5), (x0 + .4, (v0 + v1) / 2, .5), (x1 - .2, v1, .05), (x0 + .2, v1, .05)]
            a.put(K.Piece(V, [(0, 1, 2, 3), (3, 2, 4, 5), (1, 4, 2), (0, 3, 5)]).box_uv(), "far", "#8A9474", .03)
    flat(-46, 46, -17.6, -14.3, .06, "#CFC6B6")
    flat(-25.4, -19, -14.2, 16, .06, "#C9C1B2")
    flat(-15, 16, 11.4, 23, .06, "#8B8A89")
    flat(-19, 33, -8.4, -5.8, .06, "#D9CCB0")
    a.put(K.Piece([(23.6, -1.6, .1), (41.6, -1.6, .1), (41.6, 3.2, 3.3), (23.6, 3.2, 3.3), (41.6, 3.2, 0), (23.6, 3.2, 0)], [(0, 1, 2, 3), (3, 2, 4, 5), (1, 4, 2), (0, 3, 5)]).box_uv(), "far", "#D98FA0", 0)
    for i in range(3):
        block(9, 20, -4.9 + 1.05 * i, -1.75, -.2, .42 * (i + 1), "#B79A76")
    a.put(lathe([(3, -.5), (3, .8), (2.5, .8), (.1, 2.75)], 7).move(-16.0, 3.4, 0), "far", "#9A9286", 0)
    for p, q in (((-18.6, 7.9), (3.4, 7.9)), ((7.2, 7.9), (19.6, 7.9)), ((22.0, 3.6), (43.4, 3.6)), ((-15.6, 23.6), (15.6, 23.6)), ((24.6, 23.6), (45.4, 23.6)), ((45.4, 23.6), (45.4, -5.0)), ((-45.6, -9.2), (-45.0, 23.4))):
        x, y = sorted((p[0], q[0])), sorted((p[1], q[1]))
        block(x[0] - .3, x[1] + .3, y[0] - .3, y[1] + .3, -.3, .95, "#4F7A35")
    a.out(coll, .1)


# ============================================================================ 入口
ITEMS = {
    "yuen": dict(COASTER=COASTER, COASTER_towers=TOWERS, CAR=CAR, STATION=STATION_, WHEEL=WHEEL, STAND_WHEEL=WHEEL_base, CAROUSEL=CAROUSEL, HOUSE_CAROUSEL=CAROUSEL_house, CUPS=CUPS, KIDS=KIDS, GATE=GATE, SHOPS=SHOPS, GROUND=GROUND, GARDEN=GARDEN, FURN=FURN, BED_park=PARK_KIT),
    "oishi": dict(GROUND=OI_GROUND, HALL=HALL_, LAKESIDE=WATERFRONT, NIAGARA=NIAGARA, BED_lavender=BED("lavender"), BED_kochia=BED("kochia"), BED_tulip=BED("tulip"), BED_bare=BED("bare"), GARDEN=OI_GARDEN),
}
LIMIT = {"yuen": 160000, "yuen_far": 8000, "oishi": 160000, "oishi_far": 3000}


def main():
    global M, KIT
    names = K.argv() or ["yuen", "yuen_far", "oishi", "oishi_far"]
    K.stage(floor="grass" if SHOT else None)
    M = T.M = Y.M = Mats()
    for n in names:
        coll = K.ensure_coll("AST_M13_" + n)
        KIT = Kit()
        if n.endswith("_far"):
            globals()[n](coll)
        else:
            for k, fn in ITEMS[n].items():
                if not ONLY or any(k == q or q.endswith("*") and k.startswith(q[:-1]) for q in ONLY):
                    fn(coll)
        if not ONLY:
            st = X.export(n, coll)
            print("【%s】三角 %d / %d，bin %.2f MB" % (n, st["tris"], LIMIT[n], st["bytes"] / 1e6), flush=True)
            if st["tris"] > LIMIT[n] or st["bytes"] > 5e6:
                print("!!!! 超限", flush=True)
        if FLIPS:
            print("   翻正的面：" + "，".join("%s:%d×%d" % (*k, v) for k, v in sorted(FLIPS.items(), key=lambda q: -q[1])[:24]), flush=True)
            FLIPS.clear()
        if SHOT:
            shots(n, coll)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


def shots(n, coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")) or ob.name.startswith("CLUMP_") and "proto" not in os.environ.get("PARK_VIEWS", ""):
            ob.hide_render = True
    ground_ = bpy.data.objects.get("STAGE_Floor")
    if ground_ and n.startswith("oishi"):                                          # 湖边：台子在 y = −19 处收住，外面换成水
        for v in ground_.data.vertices:
            v.co.y = max(v.co.y, -19.0)
        if not bpy.data.objects.get("STAGE_Water"):
            me = bpy.data.meshes.new("STAGE_Water")
            me.from_pydata([(-400, -400, -.55), (400, -400, -.55), (400, -18.9, -.55), (-400, -18.9, -.55)], [], [(0, 1, 2, 3)])
            me.materials.append(K.mat_flat("MAT_STAGE_Water", "#5FA9CB"))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new("STAGE_Water", me))
    g = bpy.data.objects.get("GONDOLA")
    if g:                                                                          # 检查图里把吊舱挂满
        for i in range(1, NG):
            o = bpy.data.objects.new("TMP_G%d" % i, g.data)
            th = -pi / 2 + i * TAU / NG
            o.location = HUB + A3(RW * cos(th), 0, RW * sin(th))
            coll.objects.link(o)
    for ob in [o for o in coll.objects if o.name.startswith("BED_") and "at" in o]:
        kind = ob.name[4:]
        want = kind in ("park", os.environ.get("PARK_BED", "lavender"))
        ob.hide_render = not want
        for i, (x, y, z, w, k, p) in enumerate(json.loads(ob["at"]) if want else ()):
            o = bpy.data.objects.new("TMP_B%d" % i, bpy.data.objects["CLUMP_%s_%d" % (kind, p)].data)
            o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, w), (k, k, k)
            coll.objects.link(o)
    c = bpy.data.objects.get("CAR")
    if c:                                                                          # 一列车停在站台，一列在坡顶往下冲
        t = big_track()
        for i, s in enumerate([_big["station"][0] * t.ds + 12 - 2.6 * k for k in range(1, 7)] + [t.index((88, 34, 58)) * t.ds - 2.6 * k for k in range(7)]):
            Q, T_, S_, U_ = [v[0] for v in t.at(s)]
            o = bpy.data.objects.new("TMP_C%d" % i, c.data)
            o.matrix_world = K.Matrix(np.vstack([np.column_stack([T_, S_, U_, Q]), [0, 0, 0, 1]]).tolist())
            coll.objects.link(o)
    for m in M.list:                                                               # 和网页一样只画正面，写反的面在检查图里就露馅
        m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
    only = [q for q in os.environ.get("PARK_VIEWS", "").split(",") if q]
    for name, eye, look, lens, res in VIEWS.get(n, []):
        if not only or name in only:
            f = os.path.join(SHOT, "%s_%s.png" % (n, name))
            K.shoot(f, eye, look, lens, res, samples=12)
            if os.environ.get("PARK_DIFF"):                                         # 再画一张不剔除背面的，两张不一样的地方就是写反的面，标红
                on = [m for m in M.list if m.use_backface_culling]
                for m in on:
                    m.use_backface_culling = False
                g = f.replace(".png", "_two.png")
                K.shoot(g, eye, look, lens, res, samples=12)
                for m in on:
                    m.use_backface_culling = True
                px = []
                for q in (f, g):
                    im = bpy.data.images.load(q, check_existing=False)
                    v = np.empty(len(im.pixels), np.float32)
                    im.pixels.foreach_get(v)
                    px.append(v.reshape(-1, 4))
                    bpy.data.images.remove(im)
                bad = np.abs(px[0][:, :3] - px[1][:, :3]).max(1) > .12
                if bad.mean() > 1e-4:
                    out = px[0] * .45
                    out[bad] = (1, 0, 0, 1)
                    out[:, 3] = 1
                    im = bpy.data.images.new("DIFF", *res)
                    im.pixels.foreach_set(out.ravel())
                    im.filepath_raw, im.file_format = f.replace(".png", "_diff.png"), "PNG"
                    im.save()
                    bpy.data.images.remove(im)
                print("   剔除差异 %s：%.2f%%" % (name, bad.mean() * 100), flush=True)
                os.remove(g)


VIEWS = {
    "yuen": [("front", (0, -150, 26), (12, 10, 26), 26, (1500, 900)), ("photo", (-26, -66, 24), (52, 20, 30), 28, (1400, 1000)), ("top", (0, -118, 128), (0, -4, 0), 30, (1500, 1050)), ("under", (22, -30, 1.6), (60, 14, 26), 20, (1300, 900)),
             ("station", (4, 13, 1.7), (-3, 40, 6.2), 24, (1400, 950)), ("deck", (11, 40.2, 6.4), (-4, 44.2, 5.2), 26, (1300, 850)), ("car", (7.6, 40.9, 6.3), (3.6, 44, 5.0), 40, (1200, 800)), ("crest", (62, 40, 74), (78, 57, 68), 40, (1300, 850)),
             ("wheel", (-60, -22, 9), (-60, 30, 25), 22, (1000, 1100)), ("wheelb", (-52, 15, 1.7), (-60, 27, 4), 24, (1300, 900)), ("horse", (-24, -9.5, 1.8), (-24, 8, 3.2), 24, (1300, 900)), ("horse2", (-20.5, -2.6, 1.9), (-23.6, 3.0, 1.5), 32, (1200, 850)), ("cups", (13, -4.5, 4.2), (18, 8, .8), 28, (1300, 900)),
             ("kids", (-40, -58, 9), (-68, -28, 3), 26, (1400, 900)), ("kids2", (-76, -27, 1.7), (-86, -22, 3), 24, (1300, 900)),
             ("gate", (3.5, -84, 1.7), (0, -58, 5.4), 26, (1400, 950)), ("gatein", (-6, -44, 1.7), (1, -60, 4.6), 24, (1400, 900)), ("avenue", (2.5, -56, 1.7), (-2, -20, 3.6), 22, (1500, 950)), ("food", (-4, -47, 1.8), (-20, -36, 2.6), 24, (1400, 900)), ("gift", (4, -36, 1.8), (17, -41, 2.4), 24, (1400, 900)),
             ("ice", (9.5, -23.5, 1.7), (17.4, -19.6, 2.8), 26, (1200, 950)), ("plaza", (-14, -24, 5.5), (2, -4, 2.2), 24, (1500, 950)), ("plan", (0, -2, 240), (0, -1.9, 0), 40, (1500, 1150)), ("dist", (-420, -900, 60), (0, 0, 34), 90, (1300, 700)), ("east", (44, -30, 7), (60, -2, 3), 26, (1500, 950)), ("east2", (47, -15.6, 1.7), (59, -4, 2.0), 24, (1400, 900)), ("back1", (-40, -40, 5), (-22, -38, 2), 26, (1300, 850)), ("lanes", (-9.0, -63.6, 1.7), (1.5, -60, .8), 28, (1300, 800)), ("back2", (40, -46, 6), (17, -36, 2), 26, (1300, 850)), ("back3", (4, 66, 5), (-3, 47, 4), 24, (1300, 850)), ("high", (-60, -70, 40), (-20, 0, 0), 26, (1500, 950)), ("kit", (-13, 78.5, 2.2), (-13, 86, .6), 26, (1600, 700)), ("hedge", (-24.6, -16.5, 1.7), (-27.4, -13.5, .5), 30, (1300, 850)), ("west", (-20, -30, 6), (-42, -4, 1), 26, (1500, 950)), ("side", (200, -20, 30), (40, 0, 30), 30, (1400, 900))],
    "yuen_far": [("dist", (-420, -900, 60), (0, 0, 34), 90, (1300, 700)), ("top", (0, -118, 128), (0, -4, 0), 30, (1500, 1050)), ("photo", (-26, -66, 24), (52, 20, 30), 28, (1400, 1000))],
    "oishi": [("top", (4, -58, 46), (0, 0, 0), 30, (1500, 1000)), ("hall", (-6, -4.0, 2.2), (-28, 3.0, 4.6), 26, (1400, 1000)), ("hallne", (-11, 19, 1.7), (-28, 2.5, 4.4), 24, (1400, 950)), ("ice", (-22.4, -9.6, 1.7), (-29, -4.0, 2.0), 24, (1300, 900)),
              ("lav", (-13, -15.2, 1.6), (6, -9.4, .5), 26, (1500, 950)), ("near", (-8.6, -14.2, 1.3), (-6.6, -11.4, .4), 32, (1300, 900)), ("proto", (-7.0, 30.2, 1.5), (-7.0, 36, .3), 34, (1500, 800)), ("nia", (30, -11.6, 1.7), (32.6, -1.6, 1.7), 24, (1500, 900)), ("stand", (6.0, -11.4, 1.8), (15, -3.4, .8), 28, (1300, 850)), ("shore", (22, -25.5, 1.5), (4, -17.5, .3), 26, (1500, 850)),
              ("walk", (-38, -16.6, 1.7), (0, -15.6, 1.2), 28, (1500, 900)), ("east", (47, -21, 6), (10, -4, 1.0), 26, (1500, 950)), ("back", (30, 26, 9), (4, 2, 1), 26, (1500, 950)), ("sign", (41.5, -14.8, 1.6), (39.0, -8.3, 1.0), 30, (1300, 850)), ("rear", (-58, 26, 10), (-36, 4, 2), 28, (1400, 900)), ("cairn", (-11.6, -1.2, 1.8), (-16, 3.4, 1.2), 32, (1200, 850))],
    "oishi_far": [("top", (4, -58, 46), (0, 0, 0), 30, (1500, 1000)), ("walk", (47, -21, 6), (10, -4, 1.0), 26, (1500, 950))],
}

if __name__ == "__main__":
    main()
