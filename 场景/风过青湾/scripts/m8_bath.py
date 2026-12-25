"""《风过青湾》M8 湖畔露天温泉庭院 rotenburo：三级台地、五处汤池、渡廊、汤屋、东屋、造型松、雪猴，另带一套厚雪盖。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 2 --factory-startup --python-exit-code 1 --python m8_bath.py -- rotenburo

坐标：Z 朝上、米；南（−Y）是湖和富士山。本馆在 y ≥ 0.6，檐廊地板 z=0.5，渡廊从 x −16…−14、y=0.6 接过来。上台 z=0、中台 −1.3、下台 −2.8、湖面 −4.2。
水面 WATER_<池>（平的单独网格，UV 按米）；SNOW_* 厚雪盖、WINTER_yukitsuri 雪吊，只在雪天显示；MONKEY_*、FLOAT_*、SHISHI_tube 是单独活动的件。
调试：M8_SHOT=<目录> 出检查图；M8_VIEWS=a,b 只出这几张；M8_PART=ground,rocks 只建这几部分（不导出）；M8_LOOK=clear|snow；M8_CHECK=1 走一遍全园，核对可走面、标记、雪厚；M4_REPAINT=<贴图名> 重画贴图。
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

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
PRE = "TEX_M8_Bath_"
SHOT = os.environ.get("M8_SHOT", "")
UP = A3(0, 0, 1)

# ============================================================================ 字：汤名木牌、暖帘
T.GLYPH.update({
    "ゆ": [[(.20, .84), (.15, .52), (.20, .24), (.27, .44), (.42, .68), (.62, .76), (.82, .64), (.86, .44), (.74, .27), (.54, .25), (.42, .36)], [(.55, .97), (.60, .62), (.56, .30), (.36, .03)]],
    "の": [[(.54, .80), (.44, .42), (.26, .18), (.12, .34), (.20, .66), (.48, .84), (.78, .74), (.90, .46), (.78, .18), (.54, .06)]],
    "湯": T._W3 + [[(.46, .95), (.46, .62), (.86, .62), (.86, .95), (.46, .95)], [(.46, .78), (.86, .78)], [(.32, .51), (.98, .51)], [(.50, .51), (.42, .38), (.30, .27)], [(.45, .39), (.91, .39), (.88, .08), (.78, .04)],
                  [(.60, .39), (.50, .20), (.34, .06)], [(.77, .39), (.67, .18), (.50, .02)]],
    "岩": [[(.50, .98), (.50, .66)], [(.22, .88), (.22, .66), (.78, .66), (.78, .88)], [(.08, .52), (.92, .52)], [(.46, .52), (.34, .32), (.08, .12)], [(.36, .32), (.36, .04), (.80, .04), (.80, .32), (.36, .32)]],
    "乳": [[(.46, .97), (.12, .87)], [(.12, .77), (.16, .65)], [(.28, .79), (.30, .67)], [(.46, .83), (.40, .67)], [(.12, .56), (.44, .56), (.28, .42)], [(.28, .42), (.30, .06), (.17, .10)], [(.03, .32), (.52, .34)], [(.66, .94), (.66, .14), (.76, .06), (.94, .08), (.97, .26)]],
    "檜": [[(.03, .68), (.38, .68)], [(.21, .97), (.21, .03)], [(.20, .64), (.03, .32)], [(.23, .56), (.36, .42)], [(.69, .99), (.55, .80), (.40, .68)], [(.69, .99), (.83, .80), (.99, .68)], [(.56, .70), (.82, .70)],
          [(.48, .60), (.48, .40), (.90, .40), (.90, .60), (.48, .60)], [(.69, .60), (.69, .40)], [(.53, .29), (.53, .04), (.85, .04), (.85, .29), (.53, .29)], [(.53, .17), (.85, .17)]],
    "無": [[(.26, .97), (.09, .74)], [(.20, .82), (.90, .82)], [(.05, .57), (.96, .57)], [(.12, .32), (.91, .32)], [(.28, .82), (.28, .32)], [(.45, .82), (.45, .32)], [(.62, .82), (.62, .32)], [(.79, .82), (.79, .32)],
          [(.16, .20), (.07, .04)], [(.38, .20), (.41, .06)], [(.60, .20), (.66, .06)], [(.80, .21), (.95, .04)]],
    "限": [[(.10, .94), (.10, .04)], [(.10, .94), (.34, .94), (.24, .68), (.36, .46), (.26, .32), (.15, .36)], [(.50, .92), (.50, .05), (.68, .16)], [(.50, .92), (.88, .92), (.88, .54)], [(.50, .73), (.88, .73)], [(.50, .54), (.88, .54)],
          [(.91, .40), (.72, .29)], [(.62, .50), (.74, .24), (.98, .04)]],
    "足": [[(.26, .94), (.26, .66), (.74, .66), (.74, .94), (.26, .94)], [(.50, .66), (.50, .08)], [(.50, .38), (.84, .38)], [(.28, .50), (.24, .24), (.05, .04)], [(.22, .22), (.46, .08), (.97, .04)]],
})


# ============================================================================ 贴图
def tex_rock():
    """湿润的安山岩：一格 2.4 m。大块冷暖灰晕染 → 斜向的宽面 → 枯笔 → 裂纹（一道暗、旁边一道亮）→ 浅地衣点。中性灰，苔、湿痕、矿物线交给顶点色。"""
    def paint():
        p, r = K.Painter(PRE + "Rock", 1024, 2.4, "#A9A9A3", seed=801), np.random.default_rng(81)
        t = ["#B4B2AA", "#A6A8A5", "#989C9C", "#ADA89D", "#9FA2A0", "#BAB8B0"]
        a = lambda x, y: .55 + .55 * K.perlin(x * .9, y * .9, 3) + .2
        p.strokes(60, (.7, 1.5), (.35, .8), t, ang=(.6, .5), brush="wash", alpha=.9, brk=(.15, .85))
        p.strokes(420, (.22, .60), (.09, .22), t, ang=a, brush="flat", grain=.10, jit=.03, brk=(.1, .9))
        p.strokes(520, (.12, .36), (.04, .10), t + ["#8F9494", "#C3C0B6"], ang=a, brush="dry", grain=.12, jit=.03, brk=(.05, .95))
        p.strokes(150, (.10, .30), (.03, .07), ["#C9C6BB", "#D0CDC2"], ang=a, brush="dry", grain=.10, brk=(.7, 1.0))
        p.strokes(170, (.10, .28), (.02, .05), ["#80878A", "#888B89"], ang=a, brush="leaf", grain=.10, brk=(.0, .25))
        for c in r.uniform(0, 2.4, (17, 2)):                                       # 裂纹：一条折来折去的细线，隔一段旁边亮一下
            th = r.normal(.85, .35)
            for k in range(int(r.integers(3, 7))):
                L, h = r.uniform(.07, .17), th + r.normal(0, .45)
                e = c + L * np.array([cos(h), sin(h)])
                p.strokes(1, (L * 1.15,) * 2, (.007, .013), ["#6A7174"], ang=(h, 0), xy=[(c + e) / 2], brush="leaf", brk=(0, .15), flip=False)
                if k % 2:
                    p.strokes(1, (L * .8,) * 2, (.007, .010), ["#C9C7BD"], ang=(h, 0), xy=[(c + e) / 2 + np.array([-sin(h), cos(h)]) * .011], brush="leaf", brk=(.8, 1))
                c = e
        p.strokes(120, (.012, .045), (.010, .035), ["#D3D2C2", "#C6C9B8", "#CFC9AE"], ang=(0, 2), brush="dab", brk=(.6, .95))
        p.strokes(200, (.010, .030), (.007, .018), ["#73797A", "#7E807C"], ang=(0, 2), brush="dab", brk=(0, .3))
        return p.render()
    return K.tex(PRE + "Rock", paint)


def tex_moss():
    """杉苔：一格 1.6 m。绿晕上一层层短小的笔尖，亮尖朝同一个方向，间或落着松针和一两片枯叶。"""
    def paint():
        p = K.Painter(PRE + "Moss", 1024, 1.6, "#7F9A4C", seed=802)
        g = ["#86A150", "#7A9549", "#91AB58", "#6F8B45", "#9AB061"]
        p.strokes(70, (.35, .9), (.2, .5), g, ang=(.4, .6), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(2600, (.030, .075), (.018, .040), g, ang=(1.2, .55), brush="leaf", grain=.08, jit=.03, brk=(.1, .9))
        p.strokes(1100, (.018, .045), (.010, .022), ["#5F7B3F", "#668142", "#587240"], ang=(1.2, .7), brush="leaf", brk=(0, .3), jit=.03)
        p.strokes(1900, (.020, .050), (.009, .019), ["#A9C069", "#B5C974", "#9DB65E"], ang=(1.2, .5), brush="leaf", brk=(.65, 1), jit=.03)
        p.strokes(320, (.012, .024), (.008, .014), ["#C8D58C", "#D2DA9A"], ang=(1.2, .8), brush="dab", brk=(.8, 1))
        p.strokes(110, (.06, .11), (.0030, .0048), ["#A9824F", "#8E6A41", "#BC9560"], ang=(0, 2), brush="line", brk=(.3, .8))
        p.strokes(12, (.035, .055), (.016, .026), ["#B2713C", "#C28A4A", "#9A5E38"], ang=(0, 2), brush="leaf", brk=(.3, .9))
        return p.render()
    return K.tex(PRE + "Moss", paint)


def tex_gravel():
    """碎石地：一格 1.2 m，每颗一笔影、一笔石、一笔亮。偏中性，铺白砂时把 uv 放密、颜色提白。"""
    def paint():
        p, r = K.Painter(PRE + "Gravel", 1024, 1.2, "#8F8C84", seed=803), np.random.default_rng(83)
        p.strokes(60, (.3, .8), (.15, .4), ["#99968D", "#86847D", "#8E8C86"], ang=(0, 2), brush="wash", alpha=.8)
        t = np.array([K.srgb(c) for c in ("#B5B1A6", "#A5A29A", "#9A9C9B", "#C2BDB0", "#ADA596", "#8E9294", "#CBC6BA")])
        for n, a, b in ((1500, .022, .040), (900, .034, .056), (190, .055, .080)):
            q, L = r.uniform(0, 1.2, (n, 2)), r.uniform(a, b, n)
            th, c = r.uniform(0, TAU, n), t[r.integers(0, 7, n)] * r.normal(1, .04, (n, 1))
            for i in range(n):
                w = L[i] * r.uniform(.62, .85)
                p.strokes(1, (L[i] * 1.22,) * 2, (w * 1.22,) * 2, ["#67655F"], xy=[q[i] + (.0035, -.0050)], ang=(th[i], 0), brush="dab", brk=(0, .1))
                p.strokes(1, (L[i],) * 2, (w,) * 2, None, rgb=c[i:i + 1], xy=q[i:i + 1], ang=(th[i], 0), brush="dab", brk=(.3, .7))
                p.strokes(1, (L[i] * .55,) * 2, (w * .40,) * 2, None, rgb=np.clip(c[i:i + 1] * 1.14, 0, 1), xy=[q[i] + (-.002, w * .16)], ang=(th[i] * .2, 0), brush="leaf", brk=(.8, 1))
        return p.render()
    return K.tex(PRE + "Gravel", paint)


def tex_bark():
    """杉皮：一格 1.6 m，纤维沿 u。一条条长而薄的皮，撕开的毛边、缝里发黑，背阴处带点灰绿。松树、梅树的干也用它。"""
    def paint():
        p, r = K.Painter(PRE + "Bark", 1024, 1.6, "#957461", seed=804), np.random.default_rng(84)
        t = ["#A0806B", "#8E6E5B", "#AB8B74", "#836452", "#9A7D6C", "#94786A"]
        p.strokes(50, (.6, 1.4), (.12, .3), t, ang=(0, .06), brush="wash", alpha=.9)
        p.strokes(520, (.35, .95), (.022, .060), t, ang=(0, .025), brush="flat", grain=.13, jit=.03, brk=(.1, .9))
        p.strokes(520, (.20, .60), (.010, .026), t + ["#B99A82"], ang=(0, .04), brush="dry", grain=.13, jit=.03, brk=(.1, .95))
        p.strokes(330, (.16, .55), (.006, .013), ["#573F35", "#4C382F", "#644A3E"], ang=(0, .035), brush="leaf", brk=(0, .15))
        p.strokes(330, (.10, .40), (.003, .007), ["#C9AB92", "#D3B79E", "#BF9F86"], ang=(0, .05), brush="line", brk=(.75, 1))
        p.strokes(70, (.05, .16), (.006, .016), ["#9A9C82", "#A9A78F", "#8C9079"], ang=(0, .06), brush="leaf", brk=(.4, .8))
        return p.render()
    return K.tex(PRE + "Bark", paint)


# 画面图集 4 × 4：左、下、右、上
ATL = dict(noren=(.05, 3.10, 2.05, 3.95), noren_s=(.05, 2.45, 2.05, 3.02), iwa=(2.15, 2.75, 2.55, 3.95), nyuto=(2.65, 2.75, 3.05, 3.95), hinoki=(3.15, 2.75, 3.55, 3.95), mugen=(.05, 1.05, .45, 2.35), ashi=(.55, 1.05, .95, 2.35), yu=(3.62, 3.55, 3.97, 3.95),
           sake=(3.62, 2.75, 3.97, 3.45), mirror=(1.05, 1.35, 1.75, 2.35), dial=(1.85, 1.75, 2.45, 2.35), manner=(2.55, 1.55, 3.55, 2.65), wave=(.05, .05, .95, .95), asa=(1.05, .05, 1.95, .95), towel=(2.05, .05, 2.95, .95),
           chochin=(3.05, .05, 3.95, .95), sky=(1.05, 1.02, 1.75, 1.28), blank=(3.62, 1.05, 3.95, 1.45), floor=(1.85, 1.02, 3.55, 1.48))


def tex_sign():
    """暖帘、汤名木牌、浴衣布纹、镜子、体重秤表盘、泡汤礼仪图、灯笼纸。全是自己画的，不写任何真实店名。"""
    def paint():
        p, r = K.Painter(PRE + "Sign", 2048, 4.0, "#D9D2C2", tile=False, seed=805), np.random.default_rng(85)
        W_ = lambda *a, **k: R.write(p, r, *a, **k)

        def bg(n, cols, k=6, horiz=True, m=0.0):
            x0, y0, x1, y1 = ATL[n]
            T.fill(p, x0 + m, y0 + m, x1 - m, y1 - m, cols, n=k, horiz=horiz, over=1.035, jit=.014, grain=.05)
            return x0, y0, x1, y1

        T.fill(p, 0, 0, 4, 4, ["#D9D2C2", "#D2CBBA"], n=20, over=1.05)
        for n, h, q in (("noren", .60, 1.0), ("noren_s", .38, .82)):                    # 暖帘两幅：北口的大「ゆ」；南口横幅宽，字先写窄一点
            x0, y0, x1, y1 = bg(n, ["#2F4766", "#2A405D", "#36506F", "#304A6B"], 18, False)
            p.strokes(200, (.10, .34), (.008, .020), ["#3F5C7E", "#243852", "#466488"], ang=(pi / 2, .02), brush="leaf", brk=(.1, .9), xy=np.stack([r.uniform(x0 + .04, x1 - .04, 200), r.uniform(y0 + .17, y1 - .17, 200)], 1))
            T.GLYPH["細"] = [[(.5 + (a - .5) * q, b) for a, b in g] for g in T.GLYPH["ゆ"]]
            W_("細", (x0 + x1) / 2 - h * .52, y1 - .06 - h, h, "#F4EFE1", w=.135)
            for k in range(15):                                                        # 下摆两道水波
                for j in range(2 if n == "noren" else 1):
                    T.at(p, [(x0 + .09 + k * .130, y0 + .065 + j * .060 + .012 * (k % 2))], .15, .018, "#C9D6DC", 0.35 * (-1) ** k, "leaf")
            for k in (.21, .79):                                                       # 左右各一枚圆纹：三道热气
                c = x0 + (x1 - x0) * k, y1 - .08 - h * .5
                R.ring(p, *c, h * .22 * q, h * .27 * q, "#DDE4E2")
                for e in (-1, 0, 1):
                    T.at(p, [(c[0] + e * h * .085 * q, c[1])], h * (.26 if e == 0 else .19), .020, "#DDE4E2", pi / 2 + .12, "leaf")
        wood = [["#D9BE93", "#D1B487", "#DFC69D"], ["#CDAE82", "#C6A678", "#D4B78C"]]
        for i, (n, t) in enumerate((("iwa", "岩の湯"), ("nyuto", "乳の湯"), ("hinoki", "檜の湯"), ("mugen", "無限の湯"), ("ashi", "足湯"))):
            x0, y0, x1, y1 = bg(n, wood[i % 2], 7, False)
            p.strokes(46, (.12, .5), (.004, .010), ["#B5946A", "#E8D2AC", "#A98960"], ang=(pi / 2, .02), brush="line", brk=(.1, .9), xy=np.stack([r.uniform(x0 + .02, x1 - .02, 46), r.uniform(y0 + .22, y1 - .22, 46)], 1))
            h = {2: .30, 3: .29, 4: .255}[len(t)]
            W_(t, (x0 + x1) / 2 - h / 2, y1 - .10 - h - (.20 if len(t) == 2 else 0), h, "#2E2622", 1.16, vert=True, w=.125)
        x0, y0, x1, y1 = bg("yu", ["#C4553D", "#BC4E38", "#CC5F45"], 5)
        W_("ゆ", x0 + .045, y0 + .07, .27, "#F8F1E0", w=.14)
        x0, y0, x1, y1 = bg("sake", ["#F1EAD8", "#EAE2CE"], 5)
        R.fuji(p, r, (x0 + x1) / 2, y0 + .10, .30, .17, "#5B7FA6", "#FBF8F0", n=14)
        W_("富士", x0 + .035, y0 + .40, .135, "#2B2624", 1.1, w=.14)
        R.dot(p, x1 - .075, y0 + .30, .060, "#D2553F")
        x0, y0, x1, y1 = bg("mirror", ["#BFD6D9", "#AFCACF", "#CCDFDF", "#A5C2C9"], 9)
        p.strokes(16, (.3, .6), (.02, .06), ["#E3EEEC", "#DBE9E8", "#96B6BF"], ang=(.9, .03), brush="flat", brk=(.6, 1), xy=np.stack([r.uniform(x0 + .2, x1 - .2, 16), r.uniform(y0 + .25, y1 - .25, 16)], 1))
        x0, y0, x1, y1 = bg("sky", ["#8FB4C4", "#A2C3CE"], 4)
        x0, y0, x1, y1 = bg("dial", ["#F4F0E4", "#EDE8DA"], 5)
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        R.ring(p, *c, .235, .262, "#3F3B38")
        for k in range(24):
            a = pi / 2 - k * TAU / 24
            q = [c[0] + .205 * cos(a), c[1] + .205 * sin(a)]
            T.at(p, [q], .045 if k % 4 == 0 else .026, .009, "#3F3B38", a, da=0)
        R.ln(p, c[0], c[1], c[0] + .15, c[1] + .12, .012, "#C04A35")
        R.dot(p, *c, .035, "#3F3B38")
        x0, y0, x1, y1 = bg("manner", ["#F3EAD4", "#EDE3CB", "#F6EFDD"], 8)              # 泡汤礼仪：四格小人画
        for i in range(4):
            a, b = x0 + .06 + (i % 2) * .46, y0 + .06 + (1 - i // 2) * .52
            T.fill(p, a, b, a + .42, b + .46, [["#CFE1DF", "#D8E7E3"], ["#F0D9B8", "#F4E0C4"], ["#D5E0C4", "#DDE6CD"], ["#EFCFC2", "#F3D8CC"]][i], n=4, over=1.0)
            T.fill(p, a + .03, b + .03, a + .39, b + .12, ["#6FA5AE", "#7DB0B7"], n=2, over=1.0)
            sk = "#E9B592"
            R.dot(p, a + .21, b + .27, .105, sk)
            T.at(p, [(a + .21, b + .15)], .15, .10, sk, 0, "dab")
            R.dot(p, a + .21, b + .31, .085, "#4B3A32", .55)
            if i == 0:
                T.at(p, [(a + .33, b + .24)], .11, .07, "#C99A62", 0)
            elif i == 1:
                T.at(p, [(a + .21, b + .355)], .12, .035, "#FBF7EC", .1)
            elif i == 2:
                T.at(p, [(a + .10, b + .30), (a + .32, b + .33)], .09, .02, "#6FA5AE", 1.3, "leaf")
            else:
                R.ln(p, a + .05, b + .05, a + .37, b + .41, .024, "#C4553D")
        x0, y0, x1, y1 = bg("wave", ["#EFEADC", "#E9E3D3"], 6)                          # 青海波
        for j in range(8):
            for i in range(-1, 8):
                x, y = x0 + (i + .5 * (j % 2) + .25) * .1286, y0 + .06 + j * .112
                for q, w in ((.058, .013), (.038, .010), (.018, .010)):
                    for a in np.linspace(.35, pi - .35, 5):
                        X_, Y_ = x + q * cos(a), y + q * sin(a)
                        if x0 + .015 < X_ < x1 - .015 and Y_ < y1 - .015:
                            T.at(p, [(X_, Y_)], q * .62, w, "#3E5F86", a + pi / 2, da=0)
        x0, y0, x1, y1 = bg("asa", ["#35506F", "#2F4866", "#3B5878"], 6)                  # 麻叶
        for j in range(-1, 9):
            for i in range(-1, 8):
                x, y = x0 + (i + .5 * (j % 2)) * .15, y0 + j * .13
                for a in range(3):
                    th = a * pi / 3 + pi / 6
                    if x0 + .05 < x < x1 - .05 and y0 + .05 < y < y1 - .05:
                        T.at(p, [(x, y)], .145, .0075, "#DCE4E4", th, "line", da=0)
        x0, y0, x1, y1 = bg("towel", ["#FAF7EE", "#F4F0E4"], 7)
        p.strokes(260, (.02, .06), (.006, .012), ["#EDE8DA", "#FFFFFF"], ang=(0, 1.6), brush="leaf", xy=np.stack([r.uniform(x0 + .05, x1 - .05, 260), r.uniform(y0 + .05, y1 - .05, 260)], 1))
        for q in (.10, .15, .80):
            T.at(p, [((x0 + x1) / 2, y0 + q)], .86, .020, "#5E86A6", 0, da=0)
        W_("ゆ", x0 + .32, y0 + .30, .30, "#5E86A6", w=.12)
        x0, y0, x1, y1 = bg("chochin", ["#F7ECD0", "#F2E5C4", "#FAF1DA"], 8)
        W_("湯", x0 + .20, y0 + .22, .48, "#B23F2D", w=.135)
        for q in np.arange(.05, .90, .062):
            T.at(p, [((x0 + x1) / 2, y0 + q)], .88, .006, "#D9C69C", 0, da=0)
        x0, y0, x1, y1 = bg("floor", ["#D8D6CA", "#CFCDC1"], 4)
        bg("blank", ["#FFFFFF", "#FFFFFF"], 4)
        return p.render()
    return K.tex(PRE + "Sign", paint)


def auv(cell, st):
    x0, y0, x1, y1 = ATL[cell]
    m = .034
    st = np.clip(np.asarray(st, float), 0, 1)
    return np.stack([x0 + m + st[..., 0] * (x1 - x0 - 2 * m), y0 + m + st[..., 1] * (y1 - y0 - 2 * m)], -1)


# ============================================================================ 材质
SNOWY = []                                              # 检查图专用：雪天时朝上的面变白（页面自己会做，这里只是照着看）


def frost(nt, base, brk):
    v = nt.node("ShaderNodeValue")
    v.outputs[0].default_value = 0.0
    SNOWY.append(v.outputs[0])
    g = nt.node("ShaderNodeSeparateXYZ")
    nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
    k = nt.smooth(nt.math("ADD", g.outputs[2], nt.math("MULTIPLY", nt.math("SUBTRACT", brk, .5), .5)), .62, .80)
    k = nt.math("MULTIPLY", k, nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", K.attr(nt, "occ"), 1.0)))
    return nt.mix(nt.math("MULTIPLY", k, v.outputs[0]), base, (.86, .90, .95, 1))


class Mats(T.Mats):
    """17 种。键名照 m7_rooms，它的小件（桶、碗、方料、布）可以直接用。"""

    def __init__(self):
        self.list, self.idx, self.base = [], {}, {}
        both = dict(side="double")
        for k, (c, b), sp, web in (
                ("rock", tex_rock(), 2.4, {}), ("moss", tex_moss(), 1.6, {}), ("gravel", tex_gravel(), 1.2, {}), ("bark", tex_bark(), 1.6, {}), ("wood", K.tex("TEX_M4_Props_Wood"), (2.0, 1.0), {}),
                ("dark", K.tex("TEX_M4_Wood"), (2.0, 1.0), {}), ("paint", R.tex_glaze(), 1.0, {}), ("plaster", K.tex("TEX_M4_Cottage_Plaster"), 3.0, {}), ("metal", R.tex_metal(), .8, {}),
                ("cloth", R.tex_cloth(), .8, both), ("straw", K.tex("TEX_M4_Cottage_Thatch"), 1.2, both), ("fur", K.tex("TEX_M4_Animals_Hide"), .55, {})):
            self.put(k, K.mat_paint("MAT_M8_Bath_" + k.capitalize(), c, b, sp, extra=None if k == "fur" else frost), K.mean_hex(c), web)
        wash = R.tex_paper()
        self.put("lamp", K.mat_paint("MAT_M8_Bath_Light", *wash, .5), K.mean_hex(wash[0]), dict(glow=1, glowColor="#FFD08A", side="double"))
        self.put("atlas", K.mat_paint("MAT_M8_Bath_Sign", *tex_sign(), 4.0), np.ones(3), both)
        self.put("plant", mat_leaf("MAT_M8_Bath_Plant"), np.ones(3), dict(body="if (!gl_FrontFacing) N = -N;"))
        self.put("snow", K.mat_flat("MAT_M8_Snow", "#F2F6FA"), K.srgb("#F2F6FA"))
        for a, b in (("trim", "paint"), ("pane", "atlas"), ("signcloth", "atlas"), ("glass", "atlas"), ("weave", "straw")):
            self.idx[a], self.base[a] = self.idx[b], self.base[b]


def mat_leaf(name):
    m, nt = K.B.new_mat(name)
    c = frost(nt, K.attr(nt, "col", "Color"), .5)
    nt.emit(nt.haze(nt.mix(nt.smooth(K.raw_light(nt), .42, 1.30), K.V2._shade(nt, c), c), 11000.0))
    m["wb_web"] = json.dumps(dict(side="double"))
    return m


def mat_water():
    """水：检查图里用半透明的青色顶着，页面会按 WATER_* 的名字换成自己的水。"""
    m = bpy.data.materials.new("MAT_M8_Bath_Water")
    m.use_nodes = True
    nt = K.B.NT(m.node_tree)
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    e, t, mx, o = nt.node("ShaderNodeEmission"), nt.node("ShaderNodeBsdfTransparent"), nt.node("ShaderNodeMixShader"), nt.node("ShaderNodeOutputMaterial")
    f = nt.node("ShaderNodeFresnel")
    f.inputs["IOR"].default_value = 1.25
    nt.link(nt.mix(f.outputs[0], K.attr(nt, "col", "Color"), (.80, .92, .98, 1)), e.inputs[0])
    nt.link(nt.math("ADD", nt.attr_alpha if hasattr(nt, "attr_alpha") else K.attr(nt, "wear"), nt.math("MULTIPLY", f.outputs[0], .5), clamp=True), mx.inputs[0])
    nt.link(t.outputs[0], mx.inputs[1])
    nt.link(e.outputs[0], mx.inputs[2])
    nt.link(mx.outputs[0], o.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    m["wb_web"] = json.dumps(dict(flat="#8FD0CB"))
    return m


# ============================================================================ 攒件
class Asm(R.Asm):
    """m7_rooms 的装配器，另加：逐顶点上色 paint、按自己的遮蔽范围收尾。"""

    def put(self, p, mat="wood", col="#FFFFFF", j=0.02, **k):
        if mat == "wood" and K.to_lin(col) @ A3(.21, .72, .07) < .125:
            mat = "dark"
        if p.uv is None:
            p.box_uv(self.rng)
        return T.Asm.put(self, p, mat, col, j, **k)

    def paint(self, p, rgb, mat, smooth=False, nrm=None, occ=.8, sway=0.0):
        """rgb：逐顶点 sRGB 目标色 (n,3)。"""
        if p.uv is None:
            p.box_uv(self.rng)
        return T.Asm.put(self, p, mat, "#FFFFFF", 0, k=K.to_lin(np.clip(rgb, 0, 1.0)), smooth=smooth, nrm=nrm, occ=occ, sway=sway)

    def cell(self, cell, P, rect=(0, 0, 1, 1), col="#FFFFFF", **k):
        """图集里的一格贴到四边形上。P 左下起逆时针。"""
        a, b, c, d = rect
        return T.Asm.put(self, T.quad(*[tuple(q) for q in P], auv(cell, np.array([(a, b), (c, b), (c, d), (a, d)], float))), "atlas", col, 0, **k)

    def close(self, coll, occ=.9, others=(), at=(0, 0, 0), sharp=38):
        """写成物体。others 参与遮蔽的别的物体。at 物体原点（几何整体挪回去）。"""
        if any(at):
            self.V = [v - A3(*at) for v in self.V]
        ob = self.done(coll, occ=0, sharp=sharp)
        ob.location = at
        bpy.context.view_layer.update()
        if occ:
            R._bake(ob, dist=occ, rays=40, floor=False, others=others)
            me = ob.data
            v = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", v)
            v = np.where(v > .45, .45 + (v - .45) * .35, v) * np.concatenate(self.og)
            me.attributes["occ"].data.foreach_set("value", v.astype(np.float32))
        print("   %-16s %6d 面" % (self.name, K.tris_of(ob)), flush=True)
        return ob


def mix(a, b, k):
    a, b = (K.srgb(q) if isinstance(q, str) else np.asarray(q, float) for q in (a, b))
    k = np.asarray(k, float)
    return a * (1 - k[..., None]) + b * k[..., None]


def nz(x, y, f=1.0, seed=1):
    return np.asarray(K.perlin(np.asarray(x, float) * f + seed * 1.7, np.asarray(y, float) * f + seed * .9, 100 + seed))


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def area_normals(V, F):
    """按面积加权的顶点法线：大面保持平，窄倒角把明暗转过去，像刀砍过又磨圆的石头。"""
    N = np.zeros_like(V)
    for f in F:
        q = V[list(f)]
        n = np.cross(q - q[0], np.roll(q, -1, 0) - q[0]).sum(0)
        N[list(f)] += n * (np.linalg.norm(n) + 1e-9) ** .5
    return unit(N)


# ============================================================================ 平面几何：曲线、距离场、等值线、约束剖分
def spline_loop(P, step=.35):
    """闭合的 Catmull-Rom 曲线，按弧长重新取点。"""
    P = np.asarray(P, float)
    n, out = len(P), []
    for i in range(n):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        t = np.linspace(0, 1, 16, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return resample(np.concatenate(out), step, True)


def spline_open(P, step=.35):
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t, out = np.linspace(0, 1, 16, endpoint=False)[:, None], []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return resample(np.vstack([*out, P[-1:]]), step, False)


def resample(P, step, closed):
    Q = np.vstack([P, P[:1]]) if closed else P
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    n = max(3 if closed else 1, int(round(s[-1] / step)))
    t = np.linspace(0, s[-1], n + 1)[:-1 if closed else None]
    return np.stack([np.interp(t, s, Q[:, k]) for k in range(Q.shape[1])], 1)


def ribbon2(P, w):
    """折线加宽成闭合多边形。"""
    P = np.asarray(P, float)
    t = unit(np.gradient(P, axis=0))
    n = np.stack([-t[:, 1], t[:, 0]], 1) * np.broadcast_to(np.asarray(w, float), (len(P),))[:, None] / 2
    return np.vstack([P + n, (P - n)[::-1]])


def ccw(P):
    P = np.asarray(P, float)
    a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P if a > 0 else P[::-1]


def seg_dist(Q, A, B):
    """点集 Q 到一组线段的最近距离。"""
    out = np.full(len(Q), 1e9)
    e = B - A
    l2 = np.maximum((e * e).sum(1), 1e-12)
    for i in range(0, len(Q), 6000):
        q = Q[i:i + 6000, None]
        t = np.clip(((q - A) * e).sum(2) / l2, 0, 1)
        out[i:i + 6000] = np.sqrt((((q - A) - e * t[..., None]) ** 2).sum(2).min(1))
    return out


def inside(Q, P):
    x, y, c = Q[:, 0], Q[:, 1], np.zeros(len(Q), bool)
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        if y0 != y1:
            c ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return c


def sdf(Q, P):
    """到闭合多边形的有向距离，外正内负。"""
    Q, P = np.asarray(Q, float).reshape(-1, 2), np.asarray(P, float)
    d = seg_dist(Q, P, np.roll(P, -1, 0))
    return np.where(inside(Q, P), -d, d)


def line_dist(Q, P):
    P = np.asarray(P, float)
    return seg_dist(np.asarray(Q, float).reshape(-1, 2), P[:-1], P[1:])


class Field:
    """平面上的标量场：先在格子上算好，之后插值取。"""

    def __init__(self, fn, x0=-24.6, x1=24.6, y0=-27.6, y1=1.2, h=.12):
        self.x0, self.y0, self.h = x0, y0, h
        self.nx, self.ny = int((x1 - x0) / h) + 1, int((y1 - y0) / h) + 1
        g = np.stack(np.meshgrid(x0 + np.arange(self.nx) * h, y0 + np.arange(self.ny) * h), -1)
        self.v = np.asarray(fn(g.reshape(-1, 2))).reshape(self.ny, self.nx)

    def __call__(self, x, y):
        u, v = np.clip((np.asarray(x, float) - self.x0) / self.h, 0, self.nx - 1.001), np.clip((np.asarray(y, float) - self.y0) / self.h, 0, self.ny - 1.001)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        G = self.v
        return (G[j, i] * (1 - a) + G[j, i + 1] * a) * (1 - b) + (G[j + 1, i] * (1 - a) + G[j + 1, i + 1] * a) * b

    def blur(self, n=1):
        for _ in range(n):
            G = np.pad(self.v, 1, mode="edge")
            self.v = (G[1:-1, 1:-1] * 4 + G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 8
        return self

    def contour(self, lv, step=.35, least=.8):
        """等值线：折线列表 [(点, 是否闭合)]。"""
        G, seg = self.v - lv, {}
        G = np.where(np.abs(G) < 1e-9, 1e-9, G)
        def cut(j0, i0, j1, i1):
            a, b = G[j0, i0], G[j1, i1]
            t = a / (a - b)
            return (self.x0 + (i0 + (i1 - i0) * t) * self.h, self.y0 + (j0 + (j1 - j0) * t) * self.h)
        s = G > 0
        m = (s[:-1, :-1] + 2 * s[:-1, 1:] + 4 * s[1:, 1:] + 8 * s[1:, :-1])
        links = {}
        pts = {}
        for j, i in zip(*np.nonzero((m > 0) & (m < 15))):
            e = {}
            for k, (q0, q1) in enumerate((((j, i), (j, i + 1)), ((j, i + 1), (j + 1, i + 1)), ((j + 1, i), (j + 1, i + 1)), ((j, i), (j + 1, i)))):
                if s[q0] != s[q1]:
                    key = (q0, q1)
                    pts.setdefault(key, cut(*q0, *q1))
                    e[k] = key
            ks = list(e.values())
            for a, b in ([(ks[0], ks[1])] if len(ks) == 2 else [(ks[0], ks[3]), (ks[1], ks[2])] if len(ks) == 4 else []):
                links.setdefault(a, []).append(b)
                links.setdefault(b, []).append(a)
        out, seen = [], set()
        for start in sorted(links, key=lambda q: len(links[q])):                          # 先从断头开始走
            if start in seen:
                continue
            path, cur, prev = [start], start, None
            seen.add(start)
            while True:
                nx = [q for q in links[cur] if q != prev and q not in seen]
                if not nx:
                    break
                prev, cur = cur, nx[0]
                seen.add(cur)
                path.append(cur)
            closed = len(path) > 3 and start in links[cur]
            P = np.array([pts[q] for q in path])
            if len(P) < 4 or np.linalg.norm(np.diff(P, axis=0), axis=1).sum() < least:
                continue
            out.append((resample(P, step, closed), closed))
        return out


def cdt(loops, lines=(), pts=()):
    """约束剖分。loops {名字: 闭合多边形}；lines [(点, 闭合)]。返回 (点, 三角形, 每个三角形落在哪几个 loop 里)。"""
    V, E, F, names = [], [], [], []
    for n, P in loops.items():
        k = len(V)
        V += [Vector(q) for q in ccw(P)]
        names.append(n)
        F.append(list(range(k, len(V))))
    for P, closed in lines:
        k, m = len(V), len(P)
        V += [Vector(q) for q in P]
        E += [(k + i, k + (i + 1) % m) for i in range(m if closed else m - 1)]
    V += [Vector(q) for q in pts]
    v, _, f, _, _, of = delaunay_2d_cdt(V, E, F, 0, 1e-4, True)
    return np.array([q[:] for q in v]), [tuple(q) for q in f], [{names[i] for i in q} for q in of]


def bake2(tris, P2):
    """三角形统一朝上。"""
    out = []
    for a, b, c in tris:
        s = (P2[b, 0] - P2[a, 0]) * (P2[c, 1] - P2[a, 1]) - (P2[c, 0] - P2[a, 0]) * (P2[b, 1] - P2[a, 1])
        if abs(s) > 1e-7:
            out.append((a, b, c) if s > 0 else (a, c, b))
    return out


def jitter_grid(rng, x0, x1, y0, y1, s, k=.3):
    g = np.stack(np.meshgrid(np.arange(x0 + s / 2, x1, s), np.arange(y0 + s / 2, y1, s)), -1).reshape(-1, 2)
    return g + rng.uniform(-k, k, g.shape) * s


def voronoi(P, lo, hi, near=16):
    """每个点的地盘（凸多边形），裁在矩形 lo–hi 里。"""
    P, out = np.asarray(P, float), []
    for i, p in enumerate(P):
        poly = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
        for j in np.argsort(((P - p) ** 2).sum(1))[1:near]:
            m, n = (p + P[j]) / 2, P[j] - p
            q, new = [(x - m[0]) * n[0] + (y - m[1]) * n[1] for x, y in poly], []
            for a in range(len(poly)):
                b = (a + 1) % len(poly)
                if q[a] <= 0:
                    new.append(poly[a])
                if (q[a] < 0 < q[b]) or (q[b] < 0 < q[a]):
                    t = q[a] / (q[a] - q[b])
                    new.append((poly[a][0] + (poly[b][0] - poly[a][0]) * t, poly[a][1] + (poly[b][1] - poly[a][1]) * t))
            poly = new
            if len(poly) < 3:
                break
        out.append(tidy(poly))
    return out


def tidy(poly, eps=.055):
    """去掉挨得太近的角点。"""
    P = [np.asarray(q, float) for q in poly]
    while len(P) > 3:
        d = [np.linalg.norm(P[i] - P[(i + 1) % len(P)]) for i in range(len(P))]
        i = int(np.argmin(d))
        if d[i] > eps:
            break
        j = (i + 1) % len(P)
        P[i] = (P[i] + P[j]) / 2
        P.pop(j)
    return np.array(P)


def shrink(P, g):
    """凸多边形往里收 g 米（每条边平移后重新求角点）；太小就返回 None。"""
    P = ccw(P)
    n = len(P)
    e = unit(np.roll(P, -1, 0) - P)
    nn = np.stack([-e[:, 1], e[:, 0]], 1)
    out = []
    for i in range(n):
        a, b = nn[i - 1], nn[i]
        k = a[0] * b[1] - a[1] * b[0]
        ca, cb = a @ P[i] + g, b @ P[i] + g
        out.append(P[i] + a * g if abs(k) < .12 else np.array([(ca * b[1] - cb * a[1]) / k, (a[0] * cb - b[0] * ca) / k]))
    Q = np.array(out)
    if np.any(((np.roll(Q, -1, 0) - Q) * e).sum(1) < .01):
        c = P.mean(0)
        r = np.maximum(1 - g / np.maximum(np.linalg.norm(P - c, axis=1), 1e-6) * 1.25, .35)
        return c + (P - c) * r[:, None]
    return Q


# ============================================================================ 石头
STONES = ["#959A9C", "#A19D93", "#8A9093", "#99958D", "#A7A49B", "#7F8689"]
MOSS, WET, LIME = "#7E9548", A3(.56, .60, .64), "#E8DEC0"


def rockpaint(a, P, N, base, wl=None, moss=.35, seed=0, wet=0.0):
    """石头的颜色：上亮下暗、顶上和背阴处生苔；wl 是水面高：水下发青、水线一圈钙华白、再上去一截湿黑。"""
    x, y, z = P.T
    n1, n2 = nz(x + z * .7, y - z * .5, .9, 3 + seed), nz(x * 1.2 - z, y + z * .8, 2.6, 7 + seed)
    c = mix(base, K.srgb(base) * A3(1.10, 1.08, 1.04), np.clip(.5 + n1, 0, 1))
    c = c * (1 + .10 * n2)[:, None] * (.90 + .13 * np.clip(N[:, 2], -.6, 1))[:, None]
    k = np.clip(ss(.45, .95, N[:, 2] + .7 * n1 + .35 * n2) * moss * 2.2, 0, .92)
    if wl is not None:
        k = k * ss(wl + .22, wl + .50, z)
    c = mix(c, mix("#6E8440", "#98AC57", np.clip(.5 + n2, 0, 1)), k)
    c = mix(c, "#7C6350", .26 * ss(.10, .55, n2) * (1 - k) * (N[:, 2] < .5))              # 铁锈色的水痕
    if np.any(wet):
        c = c * (1 - wet * (1 - WET))
    if wl is not None:
        h = z - wl + .05 * n1
        w = 1 - ss(.10, .34, h)
        c = c * (1 - w[:, None] * (1 - WET))
        c = mix(c, LIME, .72 * ss(-.05, .0, h) * (1 - ss(.045, .10, h)))
        c = mix(c, "#B08E5E", .38 * ss(.03, .08, h) * (1 - ss(.09, .14, h)))
        c = mix(c, mix("#7FA39A", "#C9BC94", np.clip(.4 + n2, 0, 1)), .55 * (1 - ss(-.10, -.02, h)))
    return c


def hull(rng, w, d, h, n=15, bevel=.085, flat=.35, box=.72, dis=15, tilt=.10, foot=.20):
    """一块大石：在鼓胀的盒面上撒十几个点取凸包，合并近乎共面的小面，再给每条棱倒角。返回 bmesh 和倒角面的编号集合。"""
    n = max(9, int(round(n * .69)))
    k = np.arange(n) + .5
    z = 1 - 2 * k / n
    az = k * 2.39996 + rng.uniform(0, TAU)
    D = np.stack([np.sqrt(1 - z * z) * np.cos(az), np.sqrt(1 - z * z) * np.sin(az), z], 1) + rng.normal(0, .20, (n, 3))
    D = unit(D)
    P = np.sign(D) * np.abs(D) ** box * rng.uniform(.80, 1.0, (n, 1))
    P[:, 2] = np.clip(P[:, 2], -.86, 1 - flat * rng.uniform(.6, 1.0))                     # 顶上削平一块
    P[:, :2] *= (1 - foot * P[:, 2:])                                                   # 下盘宽、上头收，像从地里长出来的
    P[:, 0] += P[:, 2] * rng.normal(0, tilt)
    P[:, 1] += P[:, 2] * rng.normal(0, tilt)
    P[:, 2] = (P[:, 2] - P[:, 2].min()) / np.ptp(P[:, 2]) * 2 - 1
    P = P / np.abs(P).max(0) * A3(w, d, h) / 2
    bm = bmesh.new()
    vs = [bm.verts.new(q) for q in P]
    g = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=list({v for v in g["geom_interior"] + g["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(dis), verts=bm.verts[:], edges=bm.edges[:])
    if bevel:
        o = bevel * min(w, d, h) * rng.uniform(.8, 1.2)
        ly = bm.faces.layers.int.new("edge")
        r = bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=o, offset_type="OFFSET", segments=1, profile=.5, affect="EDGES", clamp_overlap=True)
        for f in r["faces"]:
            f[ly] = 1
    bm.normal_update()
    return bm


def rock(a, rng, c, size, yaw=0.0, lean=(0, 0), base=None, wl=None, floor=None, moss=.35, wet=0.0, n=15, flat=.35, bevel=.085, lv=(), fine=.55, box=.72, tilt=.10):
    """放一块石头。c 底面中心（埋进地里的部分自己减掉），size 宽深高，floor 以下的部分切掉。返回世界坐标的点，给雪盖和碰撞用。"""
    w, d, h = size
    bm = hull(rng, w, d, h, n, bevel, flat, box, tilt=tilt)
    Rm = K.rot(0, 0, yaw) @ K.rot(lean[0], lean[1], 0)
    for v in bm.verts:
        v.co = Vector(Rm @ np.array(v.co) + A3(c[0], c[1], c[2] + h / 2))
    cut = lambda co, no, **k: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, **k)
    if floor is not None:
        cut((0, 0, floor), (0, 0, -1), clear_outer=True)
    zs = [] if wl is None else [wl - .01, wl + .09, wl + .28] if max(size) > 1.15 else [wl, wl + .09] if bevel else [wl + .07]
    hi = max(v.co.z for v in bm.verts)
    lo = min(v.co.z for v in bm.verts)
    for q in list(zs) + list(lv) + ([lo + (hi - lo) * t for t in (.45, .75)] if fine and max(size) > 1.4 else []):
        if lo + .02 < q < hi - .02:
            cut((0, 0, q), (0, 0, 1))
    if fine and max(w, d) > 1.4:                                                          # 大石头竖着再切两刀，苔和湿痕才有地方落色
        for t in np.arange(-w / 2 + fine * 1.2, w / 2 - fine * .6, fine * 1.9):
            cut(tuple(A3(c[0], c[1], 0) + Rm @ A3(t, 0, 0)), tuple(Rm @ A3(1, .25, .1)))
    bm.normal_update()
    bm.verts.index_update()
    ly = bm.faces.layers.int.get("edge")
    V, F = np.array([v.co[:] for v in bm.verts]), [tuple(v.index for v in f.verts) for f in bm.faces]
    we = np.array([.75 * rng.uniform(.4, 1) if f[ly] else 0.0 for f in bm.faces]) if ly else None
    bm.free()
    N = area_normals(V, F)
    base = base or STONES[int(rng.integers(len(STONES)))]
    col = rockpaint(a, V, N, K.srgb(base) * rng.normal(1, .04), wl, moss, int(rng.integers(50)), wet)
    pc = K.Piece(V, F, we).box_uv(rng)
    th = rng.uniform(-1.1, .7)
    pc.uv = pc.uv @ np.array([[cos(th), sin(th)], [-sin(th), cos(th)]])
    a.paint(pc, col, "rock", smooth=True, nrm=N, occ=.9)
    rock.top, rock.F = lids(V, F), F
    return V


def lids(V, F, up=.08):
    """凸石头朝上的面，共面的碎片并成一块多边形，拿去当可走面。"""
    g = {}
    for f in F:
        q = V[list(f)]
        n = np.cross(q - q[0], np.roll(q, -1, 0) - q[0]).sum(0)
        n = n / max(np.linalg.norm(n), 1e-9)
        if n[2] > up:
            k = next((k for k in g if abs(k[0] - n[0]) + abs(k[1] - n[1]) + abs(k[2] - n[2]) < .02 and abs(k[3] - n @ q[0]) < .004), None) or (*n, n @ q[0])
            g.setdefault(k, []).append(q)
    out = []
    for q in g.values():
        P = sorted({tuple(np.round(p, 5)) for p in np.concatenate(q)})
        lo, hi = chain(P), chain(P[::-1])
        if len(lo) + len(hi) > 4:
            out.append(np.array(lo[:-1] + hi[:-1]))
    return out


def chain(P):
    """凸包的半边（按 x 排好序的点）。"""
    H = []
    for p in P:
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= 1e-9:
            H.pop()
        H.append(p)
    return H


def prism(a, rng, poly, z, th=.12, lite=False, bevel=.03, base=None, tilt=.012, side=True, moss=.0, wl=None, wet=0.0, mat="rock", dome=.0, floor=None, deck=0):
    """平放的石板：凸多边形，顶面在 z，带倒角和一点歪。th 厚；side=False 只做倒角（嵌在地里的铺石）。deck：1 顶面能踩，2 连倒角一起。"""
    P = ccw(np.asarray(poly, float))
    n, c = len(P), P.mean(0)
    s = rng.normal(0, tilt, 2)
    zt = lambda Q: z + (Q - c) @ s
    inr = c + (P - c) * (1 - bevel / np.maximum(np.linalg.norm(P - c, axis=1), .05))[:, None]
    ring = [np.column_stack([P, zt(P) - bevel * .8]), np.column_stack([inr, zt(inr)])]
    if lite:
        ring[0][:, 2] = z - th
    elif side:
        ring.insert(0, np.column_stack([c + (P - c) * rng.uniform(.93, 1.0, (n, 1)), np.full(n, z - th if floor is None else floor)]))
    V = np.concatenate(ring)
    m = len(ring)
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    F.append(tuple((m - 1) * n + j for j in range(n)))
    if dome:
        V[-n:, 2] += dome
    we = np.r_[np.zeros(n * (m - 2)), rng.uniform(.25, .7, n), 0]
    N = area_normals(V, F)
    if deck > 1:
        walk(V[-n:], *[V[list(f)] for f in F[-1 - n:-1]])
    elif deck:                                                                            # 取到倒角的一半处，少一圈碎面
        Q = (V[-n:, :2] + P) / 2
        walk(np.column_stack([Q, zt(Q)]))
    base = base or STONES[int(rng.integers(len(STONES)))]
    a.paint(K.Piece(V, F, we).box_uv(rng), rockpaint(a, V, N, K.srgb(base) * rng.normal(1, .05), wl, moss, int(rng.integers(50)), wet), mat, smooth=True, nrm=N, occ=.75)
    return V


def roundish(rng, c, rx, ry, yaw=0.0, n=8, k=.12):
    t = (np.arange(n) + rng.uniform(-.2, .2, n)) * TAU / n
    q = np.stack([rx * np.cos(t), ry * np.sin(t)], 1) * rng.uniform(1 - k, 1 + k, (n, 1))
    return q @ np.array([[cos(yaw), sin(yaw)], [-sin(yaw), cos(yaw)]]) + np.asarray(c, float)


def rubble(a, rng, path, z0, z1, size=(.62, .42), batter=.10, depth=.13, base=None, moss=.25, wl=None, wet=None, out=1, back=True, cap=False):
    """野面石垣。cap：墙头朝上的面登记成可走面。path 平面折线，墙面朝它的左手边（out=1）或右手边（−1）；z0、z1 底和顶（常数或函数 s→z）。
    先在展开的墙面上分地盘，下大上小，再把每块做成鼓出来的多边形石头。"""
    path = np.asarray(path, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    tan = unit(np.gradient(path, axis=0)) if len(path) > 2 else np.repeat(unit(path[1:] - path[:1]), 2, 0)
    f = lambda q: q if callable(q) else (lambda t: np.full(np.shape(t), float(q)))
    z0, z1 = f(z0), f(z1)

    def place(t, z, d):
        t, z = np.asarray(t, float), np.asarray(z, float)
        p = np.stack([np.interp(t, s, path[:, k]) for k in (0, 1)], -1)
        g = unit(np.stack([np.interp(t, s, tan[:, k]) for k in (0, 1)], -1))
        n = np.stack([-g[..., 1], g[..., 0]], -1) * out
        return np.concatenate([p + n * (d + batter * (z1(t) - z))[..., None], z[..., None]], -1)
    L, top, bot = s[-1], float(np.max(z1(s))), float(np.min(z0(s)))
    pts, z, row = [], bot, 0
    while z < top:
        q = (z - bot) / max(top - bot, 1e-6)
        k = 1.18 - .42 * q
        hh, ww = size[1] * k, size[0] * k
        m = max(1, int(L / ww))
        pts.append(np.stack([(np.arange(m) + .5 * (row % 2) + rng.uniform(-.30, .30, m)) * L / m, z + hh * (.5 + rng.uniform(-.24, .24, m))], 1))
        z, row = z + hh, row + 1
    pts = np.concatenate(pts)
    pts = pts[(pts[:, 1] < z1(pts[:, 0]) - .36 * size[1]) & (pts[:, 1] > z0(pts[:, 0]) + .22 * size[1])]
    if back:
        t = np.linspace(0, L, max(2, int(L / .9)))
        V = np.concatenate([place(t, z0(t) - .02, np.full(len(t), -.01)), place(t, z1(t) + (-.045 if cap else .01), np.full(len(t), -.01))])
        n = len(t)
        F = [(i, i + 1, n + i + 1, n + i) if out < 0 else (i + 1, i, n + i, n + i + 1) for i in range(n - 1)]
        a.put(K.Piece(V, F), "rock", back if isinstance(back, str) else "#4A4B45", 0, occ=.4)
    cnt = 0
    for c, poly in zip(pts, voronoi(pts, (0, bot - .05), (L, top + .04))):
        if len(poly) < 3:
            continue
        t1, b1 = float(z1(c[0])), float(z0(c[0]))
        if c[1] > t1 + .06 or c[1] < b1 - .12:
            continue
        P = poly.copy()
        P[:, 1] = np.clip(P[:, 1], z0(P[:, 0]) - .03, 9e9)
        P[:, 1] = np.where(P[:, 1] > z1(P[:, 0]) - .12, z1(P[:, 0]) + rng.uniform(-.02, .05), P[:, 1])
        P = tidy(P, .05)
        if len(P) < 3 or np.ptp(P[:, 1]) < .07 or np.ptp(P[:, 0]) < .07:
            continue
        P = shrink(P, .008)
        n = len(P)
        dep = depth * rng.uniform(.55, 1.25)
        r = min(np.ptp(P[:, 0]), np.ptp(P[:, 1]))
        Q = shrink(P, min(.24 * r, .075))
        g = rng.normal(0, .16, 2)
        d1 = np.full(n, dep * .52)
        d2 = dep + (Q - Q.mean(0)) @ g
        V = np.concatenate([place(P[:, 0], P[:, 1], np.full(n, -.0)), place(P[:, 0] + (Q - P)[:, 0] * .22, P[:, 1] + (Q - P)[:, 1] * .22, d1), place(Q[:, 0], Q[:, 1], d2)])
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)] + [tuple(2 * n + j for j in range(n))]
        if out > 0:
            F = [q[::-1] for q in F]
        N = area_normals(V, F)
        b = K.srgb(base or STONES[int(rng.integers(len(STONES)))]) * rng.normal(.97, .055)
        if cap:
            walk(*[V[list(f)] for f in F if unit(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[1]]))[2] > .5 and V[list(f), 2].min() > t1 - .14])
        rel = np.clip((V[:, 2] - b1) / max(t1 - b1, .3), 0, 1)
        col = rockpaint(a, V, N, b, wl, moss, int(rng.integers(50)), 0 if wet is None else wet(V)[:, None] if callable(wet) else wet)
        col = mix(col, "#66774A", .42 * (1 - ss(0, .35, rel)) * (moss > 0)) * (.88 + .12 * rel)[:, None]
        a.paint(K.Piece(V, F, np.r_[np.zeros(n), rng.uniform(.15, .7, n), 0]).box_uv(rng), col, "rock", smooth=True, nrm=N, occ=.85)
        cnt += 1
    return cnt


# ============================================================================ 总平面
X0, X1, Y0, Y1 = -24.0, 24.0, -27.0, 0.6
ZU, ZM, ZL, LAKE = 0.0, -1.3, -2.8, -4.2
WL = dict(iwa=-1.42, nyuto=-1.40, mugen=-2.86, yukawa_a=-1.47, yukawa_b=-2.98, hinoki=-.52, tsubo1=-.36, tsubo2=-.36, ashi=.24)
arr2 = lambda *q: np.array(q, float).reshape(-1, 2)

LA = arr2(-24, -8.2, -21, -8.2, -12, -7.9, -10.8, -8.4, -9.2, -9.6, -6.4, -8.85, -3.2, -8.55, -.6, -8.95, 1.7, -10.0, 3.3, -9.6, 4.15, -8.3, 6.1, -7.9, 9, -8.1, 13, -8.5, 17, -8.8, 20, -8.3, 24, -8.0)      # 上台、中台的分界
LB = arr2(-24, -17.5, -18, -18.0, -14, -18.2, -11.6, -18.1, -8.4, -18.35, -3, -18.95, 3, -18.8, 6.4, -18.2, 8.5, -18.0, 13, -18.5, 18, -18.9, 24, -18.5)                                                        # 中台、下台的分界


def edge_line(P):
    x = np.linspace(X0, X1, 161)
    y = np.interp(x, P[:, 0], P[:, 1])
    for _ in range(3):
        y[1:-1] = (y[:-2] + 2 * y[1:-1] + y[2:]) / 4
    return np.stack([x, y], 1)


LA, LB = edge_line(LA), edge_line(LB)
yA, yB = (lambda x: np.interp(x, LA[:, 0], LA[:, 1])), (lambda x: np.interp(x, LB[:, 0], LB[:, 1]))

IWA = spline_loop(arr2(-9.6, -12.4, -8.9, -10.3, -6.3, -9.35, -3.2, -9.0, -.6, -9.4, 1.6, -10.6, 2.8, -12.6, 2.1, -14.9, -.3, -16.3, -3.2, -15.75, -6.0, -16.55, -8.7, -15.4), .42)
NYUTO = spline_loop(arr2(6.8, -13.1, 7.5, -11.7, 9.6, -11.15, 11.8, -11.5, 12.8, -12.9, 12.1, -14.7, 10.0, -15.2, 7.8, -14.7), .40)
MUGEN = np.vstack([spline_open(arr2(5.55, -26.55, 5.6, -24.2, 5.1, -22.3, 3.0, -21.95, .5, -22.15, -2.4, -21.9, -4.9, -22.2, -5.6, -23.9, -5.55, -26.55), .42), arr2(-3.7, -26.55, -1.8, -26.55, 0, -26.55, 1.8, -26.55, 3.7, -26.55)])
BROOK_A = spline_open(arr2(-7.7, -15.6, -8.05, -16.6, -8.3, -17.6, -8.45, -18.5), .35)
BROOK_B = spline_open(arr2(-8.45, -18.2, -8.75, -19.7, -9.55, -21.4, -9.35, -23.3, -10.2, -25.2, -9.9, -27.1), .45)
YA, YB = ribbon2(BROOK_A, .75), ribbon2(BROOK_B, np.interp(np.linspace(0, 1, len(BROOK_B)), [0, .1, .5, 1], [1.5, 1.35, 1.0, 1.25]))
SAND = spline_loop(arr2(-9.0, -2.7, -7.6, -1.55, -4.5, -1.25, -1.7, -1.7, -1.0, -2.9, -2.4, -4.0, -5.0, -4.25, -7.8, -3.9), .4)
rect = lambda x0, x1, y0, y1: arr2(x0, y0, x1, y0, x1, y1, x0, y1)
S1, S2, S3 = (4.2, 6.0, -8.95, -5.95, 0.0, ZM, 8), (6.5, 8.3, -20.65, -17.4, ZM, ZL, 9), (-13.7, -11.9, -20.65, -17.4, ZM, ZL, 9)       # 石阶：x0 x1 下沿y 上沿y 上z 下z 级数
HOUSE, PORCH, CORR = (-21.0, -12.0, -13.0, -6.0), (-16.5, -13.5, -15.6, -13.0), (-16.0, -14.0, -6.0, 0.6)
PLAT = (15.0, 22.8, -17.3, -10.4)
ASHI = (8.2, 13.6, -3.3, -1.9)
PATHS = [(arr2(5.1, .9, 5.1, -2.0, 5.3, -4.2, 5.1, -6.2), 1.75), (arr2(5.1, -3.9, 7.4, -4.35, 10.5, -4.4, 14.2, -4.2), 1.3),
         (arr2(-15.0, -15.4, -14.6, -16.7, -12.8, -17.0), 2.0), (arr2(-15.2, -16.3, -11, -17.0, -7.5, -17.45, -3.5, -17.25, 0, -17.5, 4, -17.0), 1.35), (arr2(-12.6, -16.5, -11.3, -15.0, -10.2, -14.2), 1.3),
         (arr2(5.0, -9.0, 4.8, -11.5, 4.7, -14.5, 5.4, -17.2, 7.3, -17.6), 2.1), (arr2(5.4, -16.6, 10, -16.55, 14, -16.2, 15.6, -15.4), 1.35), (arr2(4.8, -10.2, 8.5, -9.9, 12.0, -10.0), 1.1),
         (arr2(-12.8, -20.5, -10.8, -21.6, -9.0, -21.55, -6.8, -21.1, -3, -20.85, 0, -20.95, 4, -20.9, 7.2, -20.9), 1.5), (arr2(6.6, -20.9, 6.95, -23.0, 6.9, -25.9), 1.3), (arr2(-6.6, -21.0, -6.75, -23.5, -6.7, -25.9), 1.15)]
PAVED = [rect(4.0, 14.8, -1.7, .9), rect(ASHI[0] - .8, ASHI[1] + .8, ASHI[2] - .5, .9), spline_loop(arr2(3.5, -9.3, 6.7, -9.2, 6.2, -11.5, 6.1, -14.5, 7.4, -15.9, 7.2, -18.2, 3.0, -18.2, 1.6, -17.4, 3.2, -15.5, 3.7, -12.5), .5)]


ZONES = [((3.9, 14.9), (-6.4, .7), "up", .92), ((1.4, 8.4), (-18.1, -9.2), "mid", .94), ((-13.3, 7.9), (-26.6, -20.0), "low", .90), ((-16.3, -13.4), (-17.3, -15.5), "mid", .74)]       # 铺铁平石的几块


def pave(x, y, d):
    """铺石底下的碎石垫高 2 厘米，石缝就只剩一指深。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = np.max([ss(x0 - .5, x0, x) * ss(x1 + .5, x1, x) * ss(y0 - .5, y0, y) * ss(y1 + .5, y1, y) for (x0, x1), (y0, y1), _, _ in ZONES], 0)
    return .020 * k * ss(-.02, -.16, d)


def h_up(x, y):
    """上台：微微起伏的苔地，岩风吕北面那一段是往下跌的石坡，瀑布口拱起一块。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ss(-11.7, -10.3, x) * (1 - ss(2.6, 3.7, x))
    t = np.clip((-4.7 - y) / np.maximum(-4.7 - yA(x), .5), 0, 1)
    z = -1.18 * m * t ** 1.7 + .42 * np.exp(-((x + 3.4) / 1.7) ** 2 - ((y + 7.35) / .75) ** 2)
    k = ss(.2, 1.0, moss_far(x, y))
    z = z + k * (.10 + .10 * nz(x, y, .35, 11)) + .34 * np.exp(-((x + 9.8) / 2.4) ** 2 - ((y + 5.1) / 1.1) ** 2) + .38 * np.exp(-((x - 18) / 3.2) ** 2 - ((y + 5.0) / 2.0) ** 2) + .22 * np.exp(-((x - 9.5) / 2.6) ** 2 - ((y + 6.4) / 1.0) ** 2)
    return z * ss(.7, -.2, y)


def h_mid(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = ss(.2, 1.0, moss_far(x, y))
    return ZM + k * (.08 + .08 * nz(x, y, .4, 12)) + .40 * np.exp(-((x - 13.9) / 1.2) ** 2 - ((y + 10.2) / 1.5) ** 2) + .25 * np.exp(-((x + 18.5) / 3.0) ** 2 - ((y + 15.9) / 1.2) ** 2)


def h_low(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    k = ss(.2, 1.0, moss_far(x, y))
    z = ZL + k * (.08 + .08 * nz(x, y, .4, 13)) + .85 * ss(-21.6, -19.3, y) * ss(10.5, 13.5, x) + .5 * ss(-21.4, -19.4, y) * ss(-15.5, -18.0, x) + .35 * np.exp(-((x + 16.5) / 2.2) ** 2 - ((y + 24.2) / 1.5) ** 2) + .30 * np.exp(-((x - 13.5) / 3.0) ** 2 - ((y + 24.8) / 1.3) ** 2)
    return z


_FAR = None


def moss_far(x, y):
    return _FAR(x, y)


def fields():
    """路面、池子、房子占掉的地方之外就是苔地。值为到硬质地面的距离。"""
    global _FAR
    if _FAR is not None:
        return _FAR
    boxes = [HOUSE, PORCH, (CORR[0] - .25, CORR[1] + .25, CORR[2], 1.2), PLAT] + [q[:4] for q in (S1, S2, S3)]

    def fn(Q):
        d = np.full(len(Q), 9.0)
        for P, w in PATHS:
            d = np.minimum(d, line_dist(Q, spline_open(P, .4)) - w / 2 + .10 * nz(Q[:, 0], Q[:, 1], 1.1, 21))
        for P in PAVED + [SAND]:
            d = np.minimum(d, sdf(Q, P))
        for b in boxes:
            d = np.minimum(d, sdf(Q, rect(*b)))
        for P, w in ((IWA, .55), (NYUTO, .5), (MUGEN, .75), (YA, .12), (YB, .15)):
            d = np.minimum(d, sdf(Q, P) - w)
        return d
    _FAR = Field(fn).blur(2)
    return _FAR


# ============================================================================ 地面
TERR = {}


def terraces():
    """三块台地各自的外轮廓和高度函数。"""
    if not TERR:
        n = LA[::4], LB[::4]
        TERR["up"] = (np.vstack([n[0], arr2(X1, -4, X1, Y1), np.stack([np.linspace(X1, X0, 33)[1:], np.full(32, Y1)], 1), arr2(X0, -4)]), h_up)
        TERR["mid"] = (np.vstack([n[1], arr2(X1, -13), n[0][::-1], arr2(X0, -13)]), h_mid)
        TERR["low"] = (np.vstack([np.stack([np.linspace(X0, X1, 33), np.full(33, Y0)], 1), arr2(X1, -23), n[1][::-1], arr2(X0, -23)]), h_low)
    return TERR


HOLES = dict(up=[("S1", rect(*S1[:4]))], mid=[("IWA", IWA), ("NYUTO", NYUTO), ("YA", YA), ("S1", rect(*S1[:4])), ("S2", rect(*S2[:4])), ("S3", rect(*S3[:4]))], low=[("MUGEN", MUGEN), ("YB", YB), ("S2", rect(*S2[:4])), ("S3", rect(*S3[:4]))])


def lift(d):
    """苔比路面高出一指，边上圆圆地鼓起来。"""
    return .065 * ss(.0, .20, d)


GM = {}                                                # 三块台地真正的网格：顶点、三角、约束线，雪被和可走面都照着它来
_GB = [None]


def ground_z(x, y, none=None):
    """这一点地面网格的高（不含石头、砂和池底）。"""
    h = _GB[0].ray_cast((float(x), float(y), 3), (0, 0, -1), 12)[0]
    return none if h is None else h.z


def ground(coll):
    a = Asm("GROUND_garden", 1)
    rng, D = a.rng, fields()
    lines = D.contour(.0, .52) + D.contour(.20, .75)
    for key, (outer, h) in terraces().items():
        loops = {"T": outer, **{n: P for n, P in HOLES[key]}}
        lo, hi = outer.min(0), outer.max(0)
        pts = jitter_grid(rng, lo[0], hi[0], lo[1], hi[1], 1.35)
        d = D(*pts.T)
        near = np.min([np.abs(sdf(pts, P)) for P in loops.values()], 0)
        pts = pts[(near > .3) & (np.abs(d) > .16) & (np.abs(d - .2) > .16) & (sdf(pts, outer) < -.25)]
        ln_ = []
        for P, c in lines:                                                              # 等值线裁进这块台地
            ok = (sdf(P, outer) < -.14) & np.all([sdf(P, q) > .10 for _, q in HOLES[key]], 0)
            ln_ += runs(P, ok, c)
        P2, tris, tags = cdt(loops, ln_, pts)
        keep = [i for i, t in enumerate(tags) if t == {"T"}]
        tris = bake2([tris[i] for i in keep], P2)
        used = np.unique(np.array(tris))
        re = np.full(len(P2), -1)
        re[used] = np.arange(len(used))
        P2, tris = P2[used], [tuple(int(re[i]) for i in t) for t in tris]
        x, y = P2.T
        d = D(x, y)
        z = h(x, y) + lift(d) + pave(x, y, d)
        V = np.column_stack([x, y, z])
        GM[key] = dict(V=V, tris=tris, lines=ln_)
        L = dict(up=LA, mid=LB, low=arr2(X0, Y0, X1, Y0))[key]                               # 台地边沿往下翻一道土唇，塞住地面和石垣之间的缝
        ids = np.nonzero(line_dist(P2, L) < .07)[0]
        ids = ids[np.argsort(V[ids, 0])]
        q, k = V[ids], len(ids)
        rim = {tuple(sorted(e)) for t in tris for e in zip(t, t[1:] + t[:1])}                   # 只在真有地面的那几段翻边，石阶口、溪口空着
        lip = np.concatenate([q, q + [0, -.055, -.10], q + [0, -.055, -.45]])
        a.put(K.Piece(lip, [(j * k + k + i, j * k + k + i + 1, j * k + i + 1, j * k + i) for j in range(2) for i in range(k - 1) if tuple(sorted((int(ids[i]), int(ids[i + 1])))) in rim]), "rock", "#75735F", .02, occ=.5)
        walk(*[V[list(t)] for t in tris])
        cen = P2[np.array(tris)].mean(1)
        dc = D(*cen.T)
        n1, n2 = nz(x, y, .45, 31), nz(x, y, 1.5, 32)
        pool = np.min([sdf(P2, P) for P in (IWA, NYUTO, MUGEN, YA, YB)], 0)
        wet = 1 - ss(.15, 1.5, pool)
        n3 = nz(x, y, .16, 33)
        moss = mix(mix("#5F7B45", "#8DA254", np.clip(.45 + .9 * n1 + .6 * n3, 0, 1)), "#A39C62", .50 * ss(.18, .60, n2))
        moss = mix(moss, "#4D5F3A", .50 * ss(.10, .50, -n3 - .3 * n2))
        moss = mix(moss, "#55603A", .60 * (1 - ss(.0, .30, d)))
        path = mix(mix("#8F8B80", "#A39E90", np.clip(.5 + n1, 0, 1)), "#777A6C", .5 * ss(-.25, -.0, d)) * (1 - .34 * wet)[:, None]
        N = area_normals(V, tris)
        for mat, sel, col in (("moss", dc >= 0, moss), ("gravel", dc < 0, path)):
            f = [t for t, k in zip(tris, sel) if k]
            u = np.unique(np.array(f))
            r2 = np.full(len(V), -1)
            r2[u] = np.arange(len(u))
            ff = [tuple(int(r2[i]) for i in t) for t in f]
            a.paint(K.Piece(V[u], ff, None, np.array([V[u][i][:2] for t in ff for i in t])), col[u], mat, smooth=True, nrm=N[u], occ=.7)
    n, V, F = 0, [], []
    for q in GM.values():
        V.append(q["V"])
        F += [tuple(i + n for i in t) for t in q["tris"]]
        n += len(q["V"])
    _GB[0] = BVHTree.FromPolygons(np.concatenate(V).tolist(), F)
    basins(a)
    sand(a)
    skirts(a)
    cuts_back(a)
    return a.close(coll, occ=1.1)


def runs(P, ok, closed):
    """折线按 ok 截成几段。"""
    if closed and ok.all():
        return [(P, True)]
    out, cur = [], []
    if closed:
        k = int(np.argmin(ok))
        P, ok = np.roll(P, -k, 0), np.roll(ok, -k)
    for q, g in zip(P, ok):
        if g:
            cur.append(q)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [(np.array(c), False) for c in out if len(c) > 1]


BASIN = dict(iwa=(IWA, ZM, .40, .72), nyuto=(NYUTO, ZM, .40, .62), mugen=(MUGEN, ZL, .37, .74), yukawa_a=(YA, ZM, 0, .22), yukawa_b=(YB, ZL, 0, .20))


def inset(P, g):
    """沿有向距离场往里收，凹角不打结。"""
    P = np.asarray(P, float)
    e = 1e-3
    Q = P.copy()
    for _ in range(3):
        d = sdf(Q, P)
        gx = (sdf(Q + [e, 0], P) - sdf(Q - [e, 0], P)) / (2 * e)
        gy = (sdf(Q + [0, e], P) - sdf(Q - [0, e], P)) / (2 * e)
        G = np.stack([gx, gy], 1)
        k = np.linalg.norm(G, axis=1) < .2
        if k.any():
            t = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
            G[k] = np.stack([t[k, 1], -t[k, 0]], 1) * (1 if sdf(P[:1] + 1e-3 * np.array([[t[0, 1], -t[0, 0]]]), P)[0] > 0 else -1)
        Q = Q - unit(G) * (d + g)[:, None]
    return Q


def basins(a):
    """池底、坐台、池壁。水下的石色偏青，坐台边沿有一圈钙华。"""
    rng = a.rng
    for n, (P, zg, bench, deep) in BASIN.items():
        w = WL[n]
        P = ccw(P)
        rings = [(0.0, zg + .02), (.02, w - .02), (.05, w - bench if bench else w - deep * .6)]
        if bench:
            rings += [(.60, w - bench - .01), (.68, w - deep + .02)]
        elif True:
            rings += [(.16, w - deep)]
        R_ = [np.column_stack([inset(P, g) if g else P, np.full(len(P), z)]) for g, z in rings]
        m = len(P)
        V = np.concatenate(R_)
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(R_) - 1) for j in range(m)]
        z = V[:, 2]
        c = mix("#8C958F", "#A7A48F", np.clip(.5 + nz(V[:, 0], V[:, 1], 1.2, 41), 0, 1))
        c = mix(c, LIME, .75 * (np.abs(z - w) < .03))
        c = c * np.where(z > w + .03, .60, .92)[:, None]
        a.paint(K.Piece(V, F, None).box_uv(rng), c, "rock", smooth=True, nrm=np.zeros_like(V), occ=.45)
        rim = np.column_stack([P, R_[2][:, 2]])                                                    # 可走面：坐台一直铺到池壁，不留缝
        for q0, q1 in (((rim, R_[3]), (R_[3], R_[4])) if bench else ((rim, R_[2]), (R_[2], R_[3]))):
            walk(*[[q0[j], q0[(j + 1) % m], q1[(j + 1) % m], q1[j]] for j in range(m)])
        Q = R_[-1][:, :2]
        lo, hi = Q.min(0), Q.max(0)
        pt = jitter_grid(rng, lo[0], hi[0], lo[1], hi[1], .95)
        pt = pt[sdf(pt, Q) < -.35] if len(pt) else pt
        P2, tris, tags = cdt({"Q": Q}, (), pt)
        tris = bake2([t for t, g in zip(tris, tags) if g], P2)
        V = np.column_stack([P2, w - deep + .03 * nz(P2[:, 0], P2[:, 1], .8, 42)])
        walk(*[V[list(t)] for t in tris])
        c = mix("#7F918C", "#A5A690", np.clip(.5 + 1.2 * nz(P2[:, 0], P2[:, 1], .7, 43), 0, 1))
        a.paint(K.Piece(V, tris, None, np.array([V[i][:2] for t in tris for i in t])), c, "rock", smooth=True, occ=.35)


def sand(a):
    """枯山水：白砂上真的耙出沟脊，绕着石头打圈，外面一排平行的波。用细密的格网，高差 2.5 厘米。"""
    rng = a.rng
    st = [(-6.6, -2.75, .62), (-3.0, -2.55, .42)]
    lo, hi = SAND.min(0), SAND.max(0)
    f = Field(lambda Q: sdf(Q, SAND))
    zs = lambda x, y: h_up(x, y)
    rows = np.arange(lo[1] - .18, hi[1] + .20, .074)                                      # 一行脊、一行沟
    x = np.linspace(lo[0] - .2, hi[0] + .2, 47)
    G = np.stack(np.meshgrid(x, rows), -1)
    n = len(x)

    def warp(Q):                                                                        # 直线遇到石头就绕开
        Q = Q.copy()
        for cx, cy, r in st:
            v = Q - [cx, cy]
            d = np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
            Q = [cx, cy] + v / d * (d ** 3 + (r * 1.05) ** 3) ** (1 / 3)
        return Q
    W_ = warp(G)
    W_[..., 1] += .05 * np.sin(W_[..., 0] * 1.1)
    q = W_.reshape(-1, 2)
    d = f(*q.T)
    k = np.clip(-d / .12, 0, 1)
    ridge = np.repeat((np.arange(len(rows)) % 2) * 1.0, n)
    z = zs(*q.T) + .012 + .026 * ridge * k + .010 * (1 - k)
    V = np.column_stack([q, z])
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    F = [t for t in F if (d[list(t)] < .17).all()]
    u = np.unique(np.array(F))
    re = np.full(len(V), -1)
    re[u] = np.arange(len(u))
    V, F = V[u], [tuple(int(re[i]) for i in t) for t in F]
    c = mix("#CFC9BA", "#F3EFE4", ridge[u]) * (1 + .03 * nz(V[:, 0], V[:, 1], .8, 51))[:, None]
    a.paint(K.Piece(V, F, None, np.array([V[i][:2] * 4.6 for t in F for i in t])), c, "gravel", smooth=True, occ=.3)
    Q = ccw(resample(SAND, .8, True))                                                     # 踩在沟脊的一半高
    P2, tris, _ = cdt({"q": Q}, (), jitter_grid(np.random.default_rng(7), lo[0] + 1.2, hi[0] - 1.2, lo[1] + .8, hi[1] - .8, 1.0, .1))
    z = zs(*P2.T) + .024
    walk(*[[(*P2[i], z[i]) for i in t] for t in bake2(tris, P2)])


def skirts(a):
    """石垣背后的土和四周的深色衬底：石头之间漏出来的地方不透光。"""
    o = [((X0, Y0), (X1, Y0)), ((X1, Y0), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, Y0))]
    for (x0, y0), (x1, y1) in o:
        n = 28
        x, y = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, n + 1)
        top = np.array([side_top(p, q) for p, q in zip(x, y)])
        V = np.concatenate([np.column_stack([x, y, np.full(n + 1, -4.9)]), np.column_stack([x, y, top])])
        a.put(K.Piece(V, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]), "rock", "#55564E", 0, occ=.3)


def cuts_back(a):
    for L, hu, hd, gaps in ((LA, h_up, h_mid, [S1]), (LB, h_mid, h_low, [S2, S3])):
        Q = L[::2]
        x, y = Q.T
        t, b = hu(x, y + .06) - .05, hd(x, y - .06) - .12
        t = np.where(np.abs(x + 8.45) < .5, np.minimum(t, WL["yukawa_a"] - .06), t) if L is LB else t
        V = np.concatenate([np.column_stack([x, y + .02, b]), np.column_stack([x, y + .02, t])])
        n = len(x)
        F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1) if not any(x[i] > g[0] - .25 and x[i + 1] < g[1] + .25 for g in gaps) and max(t[i] - b[i], t[i + 1] - b[i + 1]) > .2]
        a.put(K.Piece(V, F), "rock", "#4F504A", 0, occ=.3)


def side_top(x, y):
    h = h_up if y > yA(x) else h_mid if y > yB(x) else h_low
    return float(h(np.array([x]), np.array([y]))[0]) + .05


# ============================================================================ 水面
def water(coll, mat):
    """每个池子一张平的水面，边缘伸进石头底下。col、wear 只给检查图用。"""
    tone = dict(iwa=("#5FB9B4", .50), nyuto=("#DCEFEA", .93), mugen=("#58AFC0", .52), yukawa_a=("#86C9C4", .42), yukawa_b=("#86C9C4", .42), hinoki=("#8FD0C0", .50), tsubo1=("#7CC4B4", .55), tsubo2=("#7CC4B4", .55), ashi=("#8ACBC4", .48))
    circ = lambda c, r, n=20: np.stack([c[0] + r * np.cos(np.arange(n) * TAU / n), c[1] + r * np.sin(np.arange(n) * TAU / n)], 1)
    mu = inset(ccw(MUGEN), -.22)
    mu[:, 1] = np.where(ccw(MUGEN)[:, 1] < -26.4, -27.07, mu[:, 1])
    mu[:, 0] = np.where(mu[:, 1] < -26.4, np.clip(mu[:, 0], -5.6, 5.6), mu[:, 0])
    yb = inset(ccw(YB), -.10)
    yb[:, 1] = np.maximum(yb[:, 1], -27.02)
    x0, x1, y0, y1 = TUB
    P = dict(iwa=inset(ccw(IWA), -.25), nyuto=inset(ccw(NYUTO), -.25), mugen=mu, yukawa_a=inset(ccw(YA), -.10), yukawa_b=yb, hinoki=rect(x0 + .05, x1 - .05, y0 + .05, y1 - .05),
             tsubo1=circ(TSUBO[0], .56), tsubo2=circ(TSUBO[1], .56), ashi=rect(ASHI[0] + .16, ASHI[0] + 5.20, ASHI[2] + .18, ASHI[2] + 1.12))
    for n, q in P.items():
        q = ccw(q)
        V2, tris, tags = cdt({"q": q}, (), jitter_grid(np.random.default_rng(5), *np.array([q.min(0), q.max(0)]).T.ravel(), 2.0) if n in ("iwa", "nyuto", "mugen") else ())
        tris = bake2([t for t, g in zip(tris, tags) if g], V2)
        c, al = tone[n]
        g = K.Geo()
        g.add(K.Piece(np.column_stack([V2, np.zeros(len(V2))]), tris, np.full(len(tris), al), np.array([V2[i] for t in tris for i in t])), K.to_lin(c), 0, True)
        ob = g.to_object("WATER_" + n, coll, [mat])
        ob.location = (0, 0, WL[n])
        ob["depth"] = float({"hinoki": .5, "ashi": .24, "tsubo1": .6, "tsubo2": .6}.get(n, BASIN[n][3] if n in BASIN else .5))
        ob["tint"] = c
        ob["milky"] = float(al > .8)


# ============================================================================ 石组、石垣、石阶、铺石
TUB = (16.5, 18.9, -14.8, -12.8)                       # 檜木浴槽内沿
TSUBO = [(21.0, -12.4), (21.2, -14.6)]                 # 两只陶缸
FALLS = [(-4.45, .02, .72), (-2.28, -.22, .55)]        # 热汤瀑布：x、出水口高、宽
PUT = []                                               # 摆过的大石：(中心, 尺寸, 朝向, 顶高, 离地面的底)，碰撞盒用


def big(a, c, size, yaw=0.0, wl=None, floor=None, gz=None, solid=True, **k):
    """c 底面中心。gz 旁边地面的高，用来判断要不要挡路。"""
    V = rock(a, a.rng, c, size, yaw, wl=wl, floor=floor, **k)
    top = float(V[:, 2].max())
    g = top - .5 if gz is None else gz
    lid = rock.top
    if top - g > 1.6 and k.get("flat", .35) < .8:                                         # 高的跳上去才踩得到：把倒角并掉，省面
        bm = bmesh.new()
        for p in V[V[:, 2] > g - .12]:
            bm.verts.new(p)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.07)
        r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list({v for v in r["geom_interior"] + r["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
        bm.verts.index_update()
        bm.normal_update()
        lid = [np.array([v.co[:] for v in f.verts]) for f in bm.faces if f.normal.z > .25]
        bm.free()
    walk(*[f for f in lid if f[:, 2].max() > g - .60])
    PUT.append(dict(c=(c[0], c[1]), size=size, yaw=yaw, top=top, gz=g, solid=solid, lo=float(V[:, 2].min()), V=V, E=np.array(sorted({tuple(sorted(e)) for f in rock.F for e in zip(f, f[1:] + f[:1])}))))
    return V


def tiers(q, base):
    """石头的碰撞盒，一层一层叠：每层的顶在 z，底面只盖住石头高过 z 的那一块（切成几条，贴着轮廓），所以人站到哪一层，脚下都是石面而不是盒子。
    页面里人一步能跨 0.46 米：矮于这个的石头没有盒子，直接踩上去；高的每层隔 0.47，从哪一层都翻不进石头肚子里。"""
    c, s_ = cos(q["yaw"]), sin(q["yaw"])
    L = q["V"] @ np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
    a, b = L[q["E"][:, 0]], L[q["E"][:, 1]]
    for z in base:
        t = (a[:, 2] - z) * (b[:, 2] - z) < 0
        k = ((z - a[t, 2]) / (b[t, 2] - a[t, 2]))[:, None]
        p = sorted(map(tuple, np.concatenate([L[L[:, 2] >= z][:, :2], a[t, :2] + (b[t, :2] - a[t, :2]) * k])))
        if len(p) < 3 or p[-1][0] - p[0][0] < .06:
            continue
        lo, hi = np.array(chain(p)), np.array(chain(p[::-1]))[::-1]
        w = p[-1][0] - p[0][0]
        n = min(4, max(1, int(math.ceil(w / .42))))
        u = np.linspace(p[0][0] + min(.10 * w, .09), p[-1][0] - min(.10 * w, .09), n + 1)
        v0, v1 = np.interp(u, *lo.T), np.interp(u, *hi.T)
        for i in range(n):
            y0, y1 = max(v0[i], v0[i + 1]) - .03, min(v1[i], v1[i + 1]) + .03
            m, g = np.array([(u[i] + u[i + 1]) / 2, (y0 + y1) / 2]), (y1 - y0) / 2
            if g > .03:
                yield m[0] * c - m[1] * s_, m[0] * s_ + m[1] * c, (u[i + 1] - u[i]) / 2 + .005, g, z


def rocks_iwa(a):
    w, f = WL["iwa"], -2.16
    g = ZM
    S_ = lambda x, y, sx, sy, top, yaw=0.0, wl=w, base=f, **k: big(a, (x, y, base), (sx, sy, top - base), yaw, wl=wl, floor=base, gz=g, **k)
    # 滝石组：西侧主石最高，中间分水石，东侧副石依次低下去；出水口是两块平石
    S_(-6.00, -8.95, 1.85, 1.55, .95, .25, n=17, moss=.45, base=-2.1, lean=(.10, .10), flat=.12, tilt=.22)
    S_(-6.75, -9.45, 1.05, .95, -.42, -.4, n=13, moss=.5)
    S_(-3.36, -8.92, 1.10, 1.35, .26, -.15, n=15, moss=.3, wet=.55, flat=.2, tilt=.16)
    S_(-1.02, -9.05, 1.70, 1.25, -.30, .35, n=16, moss=.45, lean=(.08, -.10), flat=.3)
    S_(-.15, -9.55, 1.00, .85, -.72, -.3, n=13)
    big(a, (-3.35, -8.28, f), (4.7, .75, -.42 - f), 0, floor=-1.7, n=16, flat=.8, box=.5, tilt=0, wet=.8, moss=.25, gz=g, solid=False)          # 背后一整块，不透光
    for x, z, ww in FALLS:
        big(a, (x, -8.58, z - .50), (ww + .62, 1.30, .50), .0, n=13, flat=.95, wet=.85, moss=.15, gz=g, solid=False, box=.42, tilt=0)
        big(a, (x, -8.72, f), (ww + .60, .72, z - .10 - f), .0, wl=w, floor=f, n=13, flat=.8, wet=.95, moss=.1, gz=g, box=.42, tilt=0)
        big(a, (x + .15, -9.72, f), (.62, .5, w + .10 - f), .5, wl=w, floor=f, n=11, wet=.8, moss=0, solid=False)
    # 西北到东屋：中等的石头一块压一块
    S_(-8.15, -9.85, 1.85, 1.25, -.52, -.55, n=16, moss=.5)
    S_(-9.65, -11.05, 1.20, 1.55, -.78, .15, n=15, moss=.45)
    S_(-9.95, -13.95, 1.15, 1.25, -.98, .3, n=14, moss=.4, flat=.55)
    S_(-8.95, -15.55, 1.45, .95, -1.02, -.45, n=14, flat=.6)
    # 南沿压低，看湖的方向敞开
    S_(-6.15, -16.80, 1.95, .85, -1.10, .10, n=14, flat=.8, box=.55, moss=.15)
    S_(-3.25, -16.10, 1.95, 1.10, -1.02, -.12, n=15, flat=.95, box=.45, moss=.2, tilt=0)
    S_(-1.55, -16.35, .85, .70, -1.16, .5, n=12, flat=.6)
    S_(.55, -16.55, 1.55, .90, -1.08, .28, n=14, flat=.75, box=.55, moss=.15)
    S_(2.30, -15.35, 1.15, 1.35, -.72, .35, n=15, moss=.35)
    # 东北：副峰
    S_(1.35, -10.35, 1.65, 1.25, -.28, -.55, n=16, moss=.5, lean=(-.06, .10))
    S_(2.65, -11.35, 1.15, 1.05, -.80, -.3, n=14, moss=.35)
    # 卧石：两块半浸在汤里
    S_(-1.35, -12.75, 2.05, 1.15, -1.10, .32, n=16, flat=.7, moss=.0, lean=(0, .07))
    S_(-.20, -13.35, .72, .60, -1.26, -.2, n=12, moss=0)
    S_(-5.35, -13.65, 1.25, .85, -1.22, -.35, n=14, flat=.6, moss=0)
    fringe(a, IWA, w, f, g, gaps=[(3.0, -13.5, 1.1), (-9.9, -12.6, .75), (-8.0, -16.2, .55)], low=lambda x, y: y < -14.6, seed=61)


def rocks_nyuto(a):
    w, f, g = WL["nyuto"], -2.05, ZM
    c = ["#B5AFA0", "#A9A69B", "#BDB6A4", "#9FA09A"]
    S_ = lambda x, y, sx, sy, top, yaw=0.0, **k: big(a, (x, y, f), (sx, sy, top - f), yaw, wl=w, floor=f, gz=g, **{"base": c[int(a.rng.integers(4))], "bevel": .15, "box": .85, **k})
    S_(13.15, -11.65, 1.65, 1.35, -.38, .5, n=17, moss=.45)
    S_(12.15, -10.95, 1.05, .85, -.80, -.2, moss=.4)
    S_(13.15, -13.75, 1.05, 1.30, -.82, .1, n=15)
    S_(12.25, -15.10, 1.35, .95, -1.02, .5, flat=.6)
    S_(9.10, -10.75, 1.45, .85, -.88, .08, moss=.35)
    S_(7.10, -11.70, 1.05, 1.15, -.90, .4)
    S_(10.30, -15.60, 1.55, .80, -1.12, -.05, flat=.75)
    S_(8.20, -15.15, .95, .75, -1.08, .4, flat=.6)
    S_(11.15, -13.85, .80, .60, -1.22, .3, moss=0)
    fringe(a, NYUTO, w, f, g, gaps=[(6.6, -13.6, .85)], low=lambda x, y: y < -13.5, seed=62, cols=c, bevel=.15, box=.85)


def rocks_mugen(a):
    w, f, g = WL["mugen"], -3.62, ZL
    S_ = lambda x, y, sx, sy, top, yaw=0.0, **k: big(a, (x, y, f), (sx, sy, top - f), yaw, wl=w, floor=f, gz=g, **k)
    S_(-6.20, -22.55, 1.45, 1.35, -1.98, .4, n=16, moss=.45)
    S_(-5.35, -21.75, .95, .75, -2.45, -.3, moss=.4)
    S_(-6.15, -25.95, 1.00, 1.45, -2.30, .1, n=15, moss=.35)
    S_(6.15, -22.45, 1.25, 1.20, -2.22, -.35, n=15, moss=.4)
    S_(6.20, -26.05, 1.10, 1.35, -2.12, -.1, n=16, moss=.4)
    S_(5.55, -25.05, .70, .80, -2.62, .4)
    S_(-3.05, -21.70, 1.55, .80, -2.60, .05, flat=.8, box=.55)
    S_(1.10, -21.80, 1.75, .85, -2.62, -.08, flat=.8, box=.55)
    S_(3.75, -22.95, 1.05, .75, -2.66, .5, flat=.6, moss=0)
    fringe(a, MUGEN, w, f, g, gaps=[(-1.1, -22.0, .85), (0, -26.6, 5.75)], low=lambda x, y: True, seed=63)
    rng = a.rng                                                                       # 南沿：八条磨平的长石，水漫过去
    e = np.linspace(-5.75, 5.75, 9)
    e[1:-1] += rng.normal(0, .14, 7)
    for i, (x0, x1) in enumerate(zip(e[:-1], e[1:])):
        P = arr2(x0 + .006, -27.15 + rng.normal(0, .012), x1 - .006, -27.15 + rng.normal(0, .012), x1 - .006, -26.50, x0 + .006, -26.50)
        prism(a, rng, P, w - .018, bevel=.035, tilt=.0, wl=w, wet=.7, floor=-3.1, base="#7F8688", deck=2)


def fringe(a, P, wl, floor, gz, gaps, low, seed, cols=None, **kw):
    """沿池边补石头：大石头之间塞中石、小石，长边顺着岸线，大小成组，不排成一圈。gaps 留给人下水。"""
    rng = np.random.default_rng(seed)
    P = resample(ccw(P), .12, True)
    n = len(P)
    t = unit(np.roll(P, -3, 0) - np.roll(P, 3, 0))
    out = np.stack([t[:, 1], -t[:, 0]], 1)
    got = [(q["c"][0], q["c"][1], .40 * (q["size"][0] + q["size"][1]) / 2 * 1.12) for q in PUT]
    got += [(x, y, r) for x, y, r in gaps]
    clash = lambda x, y, r: any(math.hypot(x - gx, y - gy) < (gr + r) * .86 for gx, gy, gr in got)
    for lo, hi, tries in ((.62, .95, 90), (.38, .60, 105), (.20, .34, 90)):
        for _ in range(tries):
            i = int(rng.integers(n))
            L = rng.uniform(lo, hi)
            o = rng.uniform(-.05, .30) * (1 if lo > .3 else 1.5)
            x, y = P[i] + out[i] * o
            if clash(x, y, L * .5):
                continue
            hgt = L * rng.uniform(.34, .62) * (.60 if low(x, y) else 1.0)
            yaw = math.atan2(t[i][1], t[i][0]) + rng.normal(0, .25)
            top = gz + .04 + hgt * .75
            k = dict(base=cols[int(rng.integers(len(cols)))]) if cols else {}
            big(a, (x, y, max(floor, top - L * 1.0)), (L * 1.12, L * rng.uniform(.62, .90), top - max(floor, top - L * 1.0)), yaw, wl=wl, floor=max(floor, wl - .30), gz=gz, solid=L > .5, n=int(rng.integers(10, 13)), flat=rng.uniform(.3, .7), moss=.3 if not low(x, y) else .12, fine=0, **{**k, **kw, **({} if L > .52 else dict(bevel=0))})
            got.append((x, y, L * .5))


def rocks_garden(a):
    """苔地、石坡、石阶两侧、湖岸的景石：三五成组，主石带两三块附石。"""
    rng = a.rng
    H = lambda x, y: side_top(x, y) - .05

    def grp(x, y, sx, sy, hh, yaw=0.0, sub=(), **k):
        z = H(x, y)
        big(a, (x, y, z - .28), (sx, sy, hh + .28), yaw, floor=z - .22, gz=z, **k)
        for dx, dy, s_, h_ in sub:
            q = H(x + dx, y + dy)
            big(a, (x + dx, y + dy, q - .2), (s_, s_ * rng.uniform(.65, .85), h_ + .2), rng.uniform(0, 3), floor=q - .15, gz=q, solid=h_ > .35, n=11, fine=0, bevel=.085 if s_ > .72 else 0)
    grp(-6.6, -2.75, .95, .80, 1.05, .3, [(.62, .22, .55, .30)], moss=.3, n=15, lean=(.06, .04))                # 白砂里的立石
    grp(-3.0, -2.55, .95, .62, .36, -.2, moss=.2, flat=.6)
    grp(-10.3, -6.2, 1.35, 1.0, .85, .3, [(-.9, .3, .6, .32), (.75, -.65, .75, .42)], moss=.55)
    grp(-7.9, -7.35, 1.15, .95, .62, -.4, [(.95, .25, .5, .25)], moss=.5)
    grp(.55, -7.25, 1.25, .95, .72, .5, [(-.95, .35, .6, .30), (.8, -.7, .7, .45)], moss=.5)
    grp(-11.35, -8.35, .95, .85, .62, .3, [(.75, -.45, .6, .4), (-.45, -.75, .55, .35)], moss=.45)
    grp(2.35, -8.6, 1.05, .85, .70, -.3, [(-.2, .95, .6, .35)], moss=.45)
    big(a, (3.38, -8.92, -1.75), (1.45, 1.35, 1.80), .2, floor=-1.5, gz=ZM, n=16, moss=.45, tilt=.05)
    big(a, (2.62, -9.42, -1.75), (.95, .85, 1.05), -.4, floor=-1.5, gz=ZM, n=14, moss=.4)
    big(a, (3.72, -7.95, -1.2), (.95, 1.15, 1.42), .05, floor=-1.1, gz=ZU, n=15, moss=.45, tilt=.05)
    grp(3.62, -6.7, .62, .8, .42, .2, moss=.4)
    grp(6.62, -8.15, .95, .95, .95, -.2, [(.85, .55, .7, .5)], moss=.5)
    grp(6.50, -6.4, .75, .65, .46, .4, moss=.4)
    grp(10.6, -6.6, 1.15, .85, .62, .2, [(.9, .2, .6, .33)], moss=.55)
    grp(16.2, -6.9, 1.35, 1.0, .85, -.4, [(-1.0, .2, .7, .4), (.5, .9, .5, .28)], moss=.55)
    grp(21.4, -2.9, 1.0, .85, .70, .5, [(-.8, -.4, .55, .3)], moss=.5)
    grp(5.95, -17.35, .75, .95, .55, .1, moss=.4)
    grp(8.85, -17.45, .85, .8, .62, -.2, [(.7, .3, .5, .3)], moss=.45)
    grp(-11.35, -17.5, .72, .85, .48, .2, moss=.4)
    grp(-14.2, -17.6, .8, .75, .55, -.1, [(-.75, .1, .5, .3)], moss=.45)
    grp(-19.0, -15.7, 1.3, 1.0, .85, .2, [(1.0, -.3, .7, .4)], moss=.5)
    grp(-11.4, -20.9, .8, .7, .50, .4, moss=.4)
    grp(-14.3, -21.0, 1.0, .85, .75, 0, [(-.9, -.4, .6, .35)], moss=.5)
    grp(6.0, -20.0, .85, .7, .55, .3, moss=.4)
    grp(9.0, -20.3, 1.05, .9, .8, -.3, [(.9, -.4, .7, .4)], moss=.5)
    grp(-13.2, -25.9, 2.1, 1.25, 1.05, .15, [(1.45, .25, .95, .6), (-1.4, .15, .85, .5)], moss=.45, n=17)
    grp(-18.6, -25.7, 1.7, 1.15, .80, -.2, [(1.2, -.2, .8, .4)], moss=.5)
    grp(-22.4, -25.4, 1.3, 1.1, .7, .3, moss=.5)
    grp(10.2, -26.0, 1.85, 1.15, .85, -.1, [(-1.25, .15, .75, .4), (1.3, .2, .9, .5)], moss=.45, n=17)
    grp(17.2, -25.8, 2.2, 1.35, 1.15, .2, [(1.6, .3, .9, .5), (-1.5, .0, .8, .45)], moss=.5, n=17)
    grp(22.3, -25.2, 1.3, 1.1, .75, -.3, moss=.5)
    grp(15.6, -20.0, 1.2, .9, .65, .3, [(1.0, .2, .6, .35)], moss=.55)
    grp(20.6, -20.4, 1.0, .9, .6, -.4, moss=.5)
    for B, wl, gz, gap in ((BROOK_A, WL["yukawa_a"], ZM, (-17.95, -16.9)), (BROOK_B, WL["yukawa_b"], ZL, (-22.1, -21.0))):          # 小溪两岸
        P = resample(B, .5, False)
        t = unit(np.gradient(P, axis=0))
        for i, (x, y) in enumerate(P):
            for s_ in (-1, 1):
                if gap[0] < y < gap[1] or rng.random() < .18 or y < -26.6:
                    continue
                L = rng.uniform(.30, .66)
                q = np.array([x, y]) + np.array([-t[i][1], t[i][0]]) * s_ * (.46 + L * .30 + .12 * (wl < -2)) + rng.normal(0, .07, 2)
                big(a, (*q, wl - .22), (L * 1.1, L * .85, gz + L * .36 - wl + .22), math.atan2(t[i][1], t[i][0]) + rng.normal(0, .4), wl=wl, floor=wl - .2, gz=gz, solid=False, n=11, fine=0, moss=.35, bevel=0)
    for sx, z, sz in ((-9.35, -2.95, -1.05), (-7.55, -2.95, -1.12)):                                                              # 溪流跌下石垣处的夹石
        big(a, (sx, -18.45, z), (.85, .95, sz - z), .2, floor=z, gz=ZL, n=14, moss=.45)
    big(a, (-8.45, -18.42, -3.2), (1.0, .6, 1.66), 0, floor=-3.2, n=12, wet=.95, moss=.1, flat=.6, wl=WL["yukawa_b"], gz=ZL)


def stairs(a):
    """野面石的台阶：每级两三块厚石板，前沿参差。"""
    rng = a.rng
    for x0, x1, yb, yt, zt, zb, n in (S1, S2, S3):
        rise, run = (zt - zb) / n, (yt - yb) / n
        a.put(K.Piece([(x0 - .1, yb, zb - .10), (x1 + .1, yb, zb - .10), (x1 + .1, yt + .1, zt - .10), (x0 - .1, yt + .1, zt - .10)], [(0, 1, 2, 3)]), "rock", "#4A4B45", 0, occ=.3)
        yl = float((yA if zt > -1 else yB)((x0 + x1) / 2))
        for x, s_ in ((x0, 1), (x1, -1)):                                                     # 踏步切进台地，两边露出来的土坎砌石
            Q = np.stack([np.full(7, x), np.linspace(yt + .05, yl - .1, 7) if s_ > 0 else np.linspace(yl - .1, yt + .05, 7)], 1)
            hu = np.array([ground_z(x - s_ * .06, max(q, yl + .10), side_top(x - s_ * .05, max(q, yl + .05))) for q in Q[:, 1]]) - .01
            sv = np.linspace(0, abs(yt + .05 - yl + .1), 7)
            lo_ = zb + (Q[:, 1] - yb) / (yt - yb) * (zt - zb) - .1
            if yl > yb + .4:                                                                   # 探到下一台外面的那半截，侧面也砌起来
                P = np.stack([np.full(6, x), np.linspace(yb + .1, yl - .02, 6) if s_ > 0 else np.linspace(yl - .02, yb + .1, 6)], 1)[::-1]
                pv = np.linspace(0, yl - .12 - yb, 6)
                pt = zb + (P[:, 1] - yb) / (yt - yb) * (zt - zb) + .02
                rubble(a, rng, P, zb - .12, lambda t, pv=pv, pt=pt: np.maximum(np.interp(t, pv, pt), zb + .02), size=(.50, .34), depth=.04, batter=.0, moss=.3)
            rubble(a, rng, Q, lambda t, sv=sv, lo_=lo_: np.minimum(np.interp(t, sv, lo_), np.interp(t, sv, hu) - .05), lambda t, sv=sv, hu=hu: np.interp(t, sv, hu), size=(.62, .42), depth=.05, batter=.0, moss=.3, cap=True, back="#7D7F77")
        for i in range(n):
            y = yb + run * i
            m = 2 if i % 2 else 3 if rng.random() < .4 else 2
            e = np.linspace(x0 - .06, x1 + .06, m + 1)
            e[1:-1] += rng.normal(0, .16, m - 1)
            for p, q in zip(e[:-1], e[1:]):
                f = rng.normal(0, .025, 2)
                P = arr2(p + .008, y - .05 + f[0], (p + q) / 2, y - .075 + rng.normal(0, .02), q - .008, y - .05 + f[1], q - .008, y + run + .10, p + .008, y + run + .10)
                prism(a, rng, P, zb + rise * (i + 1) + rng.normal(0, .004), bevel=.028, tilt=.008, floor=zb + rise * i - .10, moss=.10, wet=.25, deck=2)


def kerbs(a):
    """石阶切口两侧的压边石：一条条长石板，把土坎的上沿盖住。"""
    r = np.random.default_rng(67)
    for x0, x1, yb, yt, zt, zb, n in (S1, S2, S3):
        for x, s_ in ((x0, -1), (x1, 1)):
            lo = float((yA if zt > -1 else yB)(x)) + .02
            e = np.linspace(lo, yt + .06, max(2, int(round((yt - lo) / .72))) + 1)
            e[1:-1] += r.normal(0, .06, len(e) - 2)
            for p, q in zip(e[:-1], e[1:]):
                w = r.uniform(.20, .27)
                P = arr2(x - s_ * .035, p + .006, x + s_ * w, p + .006, x + s_ * (w + r.normal(0, .015)), q - .006, x - s_ * .035, q - .006)
                g = [ground_z(x + s_ * u, v, zt) for u in (.03, .14, w) for v in (p + .03, (p + q) / 2, q - .03)]
                prism(a, r, P, max(g) + .022, bevel=.022, tilt=.003, floor=min(g) - .16, moss=.22, base=["#9A9D9B", "#A19D93", "#8E9493"][int(r.integers(3))], deck=2)


def flags(a):
    """铺石：主要的路和池边用乱形的铁平石拼；次要的路用飞石。"""
    rng, D = a.rng, fields()
    keep = [rect(*q[:4]) for q in (S1, S2, S3, PORCH)] + [IWA, NYUTO, MUGEN, YA, YB]
    for (x0, x1), (y0, y1), key, s_ in ZONES:
        pts = jitter_grid(rng, x0, x1, y0, y1, s_, .36)
        pts = pts[D(*pts.T) < .25]
        for P in voronoi(pts, (x0, y0), (x1, y1)):
            if len(P) < 3:
                continue
            P = shrink(tidy(P, .09), .016)
            c = P.mean(0)
            if (D(*P.T) > .03).any() or D(*c) > -.06 or min(sdf(P, q).min() for q in keep) < .02 or np.ptp(P, 0).min() < .16:
                continue
            if sdf(P, rect(ASHI[0], ASHI[1], ASHI[2], ASHI[3])).min() < 0:
                continue
            pool = min(sdf(c[None], q)[0] for q in (IWA, NYUTO, MUGEN))
            zg = max(ground_z(*q, -9) for q in (c, *(c + (P - c) * .92)))
            prism(a, rng, P, zg + .015 + rng.normal(0, .004), bevel=.022, tilt=.007, side=False, deck=1, moss=.10, wet=.85 * (1 - ss(.3, 1.6, pool)), base=["#9A9C99", "#A6A297", "#8B9294", "#ACA89C", "#94908A"][int(rng.integers(5))])

    def steps(P, gap, r, h, seed=0, wob=.16):
        P = resample(spline_open(P, .2), gap, False)
        t = unit(np.gradient(P, axis=0))
        for i, q in enumerate(P):
            q = q + np.array([-t[i][1], t[i][0]]) * wob * (-1) ** i
            k = rng.uniform(.85, 1.2)
            P_ = roundish(rng, q, r * 1.15 * k, r * .88 * k, math.atan2(t[i][1], t[i][0]) + pi / 2 + rng.normal(0, .3), 7)
            zz = [ground_z(*e, float(h(*q))) for e in (q, *P_)]                             # 贴着真正的地面：最高处也露出三指
            prism(a, rng, P_, max(zz) + .040, bevel=.045, th=max(.10, max(zz) - min(zz) + .08), lite=True, tilt=.010, moss=.12, wet=.3, deck=2)
            STEP.append((q[0], q[1], r * k))
    steps(arr2(-15.0, -16.2, -11, -17.05, -9.2, -17.3), .62, .27, h_mid)
    steps(arr2(-7.4, -17.45, -3.5, -17.25, 0, -17.5, 2.6, -17.35), .62, .27, h_mid)
    steps(arr2(-12.6, -16.6, -11.3, -15.1, -10.4, -14.4), .60, .27, h_mid)
    steps(arr2(8.0, -16.5, 11, -16.5, 14, -16.2, 15.2, -15.6), .62, .27, h_mid)
    steps(arr2(6.6, -9.9, 9.4, -9.75, 12.6, -9.9), .62, .25, h_mid)
    steps(arr2(4.0, -3.6, 1.6, -4.7, -1.4, -5.0, -4.6, -5.35, -8.2, -5.1, -11.0, -4.6, -13.2, -3.4), .60, .24, h_up)                       # 上台：横穿苔地的飞石
    steps(arr2(-9.9, -.2, -10.6, -2.0, -11.4, -3.6), .56, .24, h_up)
    steps(arr2(14.6, -3.9, 17.0, -3.2, 19.4, -2.2, 21.6, -.9), .60, .24, h_up)
    steps(arr2(7.7, -22.3, 10.2, -23.0, 13.0, -23.1, 16.0, -22.4), .62, .25, h_low)
    steps(arr2(-14.0, -21.6, -16.6, -22.3, -19.6, -22.6), .62, .25, h_low)
    P = arr2(-9.15, -17.95, -7.75, -18.02, -7.62, -17.02, -8.5, -16.92, -9.2, -17.05)                                                     # 跨小溪的一整块石桥
    prism(a, rng, P, ZM + .10, bevel=.05, th=.24, tilt=0, moss=.15, wet=.35, base="#9A9C99", deck=2)
    prism(a, rng, arr2(-9.6, .25, -8.2, .22, -8.25, -.45, -9.55, -.5), .24, bevel=.05, floor=-.1, base="#A7A49B", deck=2)                        # 沓脱石
    prism(a, rng, arr2(4.3, .52, 5.95, .50, 5.9, -.28, 4.35, -.32), .25, bevel=.05, floor=-.1, base="#9FA19C", deck=2)


# 下汤踩的一级石阶：(x, y, 朝向, 岸高, 池)
DIPS = ((2.75, -13.45, pi / 2, ZM, "iwa"), (-9.55, -12.65, -pi / 2, ZM, "iwa"), (6.95, -13.75, -pi / 2, ZM, "nyuto"), (-1.15, -22.20, pi, ZL, "mugen"), (1.9, -22.20, pi, ZL, "mugen"))


def dips(a):
    r = np.random.default_rng(66)
    for x, y, yaw, zg, w in DIPS:
        c, s_ = cos(yaw), sin(yaw)
        P = arr2(-.74, -.30, -.02, -.33, .74, -.30, .77, .20, .60, .36, -.05, .39, -.62, .36, -.78, .18) + r.normal(0, .02, (8, 2))
        P = np.stack([x + P[:, 0] * c - P[:, 1] * s_, y + P[:, 0] * s_ + P[:, 1] * c], 1)
        prism(a, r, P, (zg + WL[w] - .40) / 2, bevel=.04, tilt=.004, floor=WL[w] - .80, wl=WL[w], moss=0, base="#A7A595", deck=2)


STEP = []


def walls(a):
    rng = a.rng
    top = lambda h, L, off=.0: (lambda t: h(np.interp(t, *arc(L)[:2]), np.interp(t, arc(L)[0], arc(L)[2]) + off) + .03)

    def arc(L):
        return np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))], L[:, 0], L[:, 1]

    def run(L, x0, x1, hu, hd, **k):
        x = np.linspace(x0, x1, max(3, int((x1 - x0) / .6)))
        Q = np.stack([x, np.interp(x, L[:, 0], L[:, 1])], 1)
        s_ = arc(Q)[0]
        zt = hu(Q[:, 0], Q[:, 1] + .05) + .05
        zb = hd(Q[:, 0], Q[:, 1] - .25) - .06
        rubble(a, rng, Q, lambda t: np.interp(t, s_, zb), lambda t: np.interp(t, s_, zt), out=-1, cap=True, **k)
    for x0, x1, k in ((-24, -21, 1), (-12.1, -10.6, .8), (2.7, 4.15, .55), (6.05, 24, 1)):
        run(LA, x0, x1, h_up, h_mid, size=(.88 * k, .56 * k), moss=.35)
    damp = lambda V: np.exp(-((V[:, 0] + 8.5) / 1.1) ** 2) * .8
    for x0, x1, k in ((-24, -13.75, 1), (-11.85, -9.0, .85), (-7.9, 6.45, .80), (8.35, 24, 1)):
        run(LB, x0, x1, h_mid, h_low, size=(.84 * k, .54 * k), moss=.38, wet=damp)
    big_ = dict(size=(1.62, 1.0), depth=.17, batter=.022, moss=.25)
    for x, ys in ((X0, (Y1, float(yA(X0)), float(yB(X0)), Y0)), (X1, (Y0, float(yB(X1)), float(yA(X1)), Y1))):                                 # 东西两侧
        for y0, y1 in zip(ys[:-1], ys[1:]):
            Q = np.stack([np.full(9, x), np.linspace(y0, y1, 9)], 1)
            m = (y0 + y1) / 2
            zt = [side_top(x * .998, y0 + (y1 - y0) * np.clip(t, .03, .97)) for t in np.linspace(0, 1, 9)]
            s_ = arc(Q)[0]
            rubble(a, rng, Q, -4.8, lambda t, s_=s_, zt=zt: np.interp(t, s_, zt), out=-1, **big_)
    x = np.linspace(X0, X1, 65)                                                                                                             # 湖岸
    Q = np.stack([x, np.full(65, Y0 + .0)], 1)
    zt = np.array([side_top(q, Y0 + .1) for q in x])
    zt = np.where(np.abs(x) < 5.8, WL["mugen"] - .16, np.where(np.abs(x + 9.95) < .7, WL["yukawa_b"] - .04, zt))
    face = lambda V: np.where(np.abs(V[:, 0]) < 5.9, .85, 0) + .5 * (1 - ss(-4.2, -3.7, V[:, 2])) * (np.abs(V[:, 0]) >= 5.9)
    for lo_, hi_, dp in ((X0, -5.85, .19), (-5.85, 5.85, .05), (5.85, X1, .19)):
        u = np.linspace(lo_, hi_, max(9, int((hi_ - lo_) / .75)))
        zz = np.interp(u, x, zt) if dp > .1 else np.full(len(u), WL["mugen"] - .10)
        rubble(a, rng, np.stack([u, np.full(len(u), Y0)], 1), -4.8, lambda t, u=u, zz=zz: np.interp(t, u - u[0], zz), out=-1, wet=face, **{**big_, "size": (1.30, .80) if dp > .1 else (1.05, .62), "depth": dp, "batter": .025 if dp > .1 else .02})


def rocks(coll, others=()):
    a = Asm("ROCKS", 2)
    rocks_iwa(a)
    n = [("岩", a.tris)]
    for f in (rocks_nyuto, rocks_mugen, rocks_garden, stairs, flags, walls, dips, kerbs):
        f(a)
        n.append((f.__name__, a.tris))
    print("   石：" + "，".join("%s %d" % (k, v - w) for (k, v), (_, w) in zip(n, [("", 0)] + n[:-1])), flush=True)
    return a.close(coll, occ=1.0, others=others)


# ============================================================================ 木构：屋面、墙、门帘
TIM, TIMD, HINOKI, PALE = "#7A5C46", "#5E4636", "#CFA878", ["#B08A64", "#A67F5B", "#BC966E"]          # 熏旧的杉柱 / 更深的梁 / 檜木 / 地板
BAMB, BAMG, ROPE = ["#C9B071", "#BDA264", "#D3BC80"], ["#8FA35A", "#9DAE66", "#83984F"], "#3A322C"
SIDES = (-1, 1)


def bamboo(a, p0, p1, r, col=None, n=6, knots=None, caps=True, **k):
    """一根竹：每隔一段鼓一圈竹节，节下一道白粉。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    n = min(n, 6)
    m = max(1, int(L / (knots or max(.55, r * 13))))
    t, rr, kk = [0], [r], [1.0]
    for i in range(1, m + 1):
        q = (i - .5 + a.rng.uniform(-.12, .12)) / m
        e = r * .38 / L
        t += [q - e, q, q + e]
        rr += [r * .985, r * 1.13, r * .985]
        kk += [.96, .72, 1.12]
    t, rr, kk = np.r_[t, 1], np.r_[rr, r], np.r_[kk, 1.0]
    if r < .016:
        t, rr, kk = t[[0, -1]], rr[[0, -1]], kk[[0, -1]]
    c = (col or BAMB) if not isinstance(col, str) else [col]
    a.put(K.tube(p0 + np.outer(t, p1 - p0), rr, n, a.rng if r > .02 else None, .01, caps=caps), "wood", c[int(a.rng.integers(len(c)))], .05, k=np.repeat(kk, n), smooth=True, **k)


def tie(a, p, d, r, w=.05, col=ROPE):
    """棕绳绑扎：绕几圈，朝外打个结。"""
    d = unit(A3(*d))
    a.put(K.tube(np.array([A3(*p) - d * w / 2, A3(*p), A3(*p) + d * w / 2]), [r * .96, r * 1.12, r * .96], 6, a.rng, .03, caps=False), "straw", col, .05, smooth=True)


def barkroof(a, o, u, v, W, S, course=.46, col="#8B6A56", lo=None, hi=None, poles=True, th=.05, under="#8A6B52", raft=.52, curve=.0, sheet=(.34, .70)):
    """杉皮葺的一面坡：o 檐口左角，u 沿檐，v 顺坡向上（单位向量），W 宽 S 坡长。一层层皮错开压着，外面横一道竖一道压青竹。"""
    o, u, v = A3(*o), unit(A3(*u)), unit(A3(*v))
    n = unit(np.cross(u, v))
    n = n if n[2] > 0 else -n
    lo, hi = lo or (lambda q: 0.0), hi or (lambda q: W)
    at = lambda x, q, h=0.0: o + u * x + v * q + n * (h - curve * 4 * (q / S) * (1 - q / S))
    up = np.dot(np.cross(u, v), n) > 0
    def face(P, c, mat="bark", k=None, occ=.5, uv=None):
        f = [tuple(range(len(P)))]
        q = K.Piece(np.array(P), f if up else [f[0][::-1]])
        uv = None if uv is None else np.asarray(uv, float)
        q.uv = uv if up or uv is None else uv[::-1]
        a.put(q if q.uv is not None else q.box_uv(a.rng), mat, c, .0, k=k, occ=occ)
    m = max(2, int(S / course))
    for j in range(m):
        q0, q1 = S * j / m - (.03 if j else .06), min(S, S * (j + 1) / m + .10)
        x, hi_ = lo(max(q0, 0)), hi(max(q0, 0))
        while x < hi_ - .05:
            w = min(a.rng.uniform(*sheet), hi_ - x)
            if hi_ - x - w < .16:
                w = hi_ - x
            c = mix(K.srgb(col) * a.rng.normal(1, .075), a.rng.choice(["#9A8470", "#7C5A48", "#8C8C6E", "#6F5546"]), a.rng.uniform(0, .45))
            f0, f1, h0 = a.rng.uniform(-.03, .03), a.rng.uniform(-.03, .03), th + a.rng.uniform(.0, .022)
            xa, xb = max(x, lo(q1)), min(x + w, hi(q1))
            if xb - xa < .02:
                x += w
                continue
            uo = a.rng.uniform(0, 5, 2)
            A_, B_, C_, D_ = at(x + .006, q0 + f0, h0), at(x + w - .006, q0 + f1, h0), at(xb, q1, .012), at(xa, q1, .012)
            face([A_, B_, C_, D_], c, uv=np.array([(0, 0), (0, w), (q1 - q0, w), (q1 - q0, 0)]) + uo, k=[.94, .94, 1.04, 1.04])
            face([at(x + .006, q0 + f0, -.01 if j == 0 else .012), at(x + w - .006, q0 + f1, -.01 if j == 0 else .012), B_, A_], K.srgb(c) * .62, uv=np.array([(0, 0), (w, 0), (w, .05), (0, .05)]) + uo, occ=.3)
            x += w
    q = np.array([lo(0), hi(0), hi(S), lo(S)])                                               # 望板，朝下
    P = [at(q[0], 0, -.02), at(q[3], S, -.02), at(q[2], S, -.02), at(q[1], 0, -.02)]
    pc = K.Piece(np.array(P), [(0, 1, 2, 3) if up else (3, 2, 1, 0)])
    pc.uv = np.array([(0, q[0]), (S, q[3]), (S, q[2]), (0, q[1])])[:: 1 if up else -1]
    a.put(pc, "wood", under, 0, occ=.55)
    if raft:
        for x in np.arange(lo(0) + raft * .4, hi(0) - .05, raft):
            e = S
            while e > .3 and not (lo(e) - 1e-6 <= x <= hi(e) + 1e-6):
                e -= .1
            T.bar(a, at(x, -.01, -.065), at(x, e, -.065), .055, .085, "wood", TIM, up=tuple(n), j=.05, caps=False)
    if poles:
        old = ["#9C8F6C", "#A89A74", "#8E8263"]
        for q_ in np.linspace(.17, S - .22, max(2, int(round(S / 1.30)))):
            bamboo(a, at(lo(q_) + .02, q_, th + .05), at(hi(q_) - .02, q_, th + .05), .023, old, 3, 2.6)
        for x in np.arange(.75, W - .3, 2.05):
            e = S
            while e > .3 and not (lo(e) <= x <= hi(e)):
                e -= .1
            bamboo(a, at(x, .05, th + .088), at(x, e - .02, th + .088), .019, old, 3, 2.6)
    return at


def fascia(a, p0, p1, h=.16, t=.045, col=TIMD):
    a.beam(p0, p1, t, h, col, "wood", .008)


def cape(a, p0, p1, r=.15, col="#7D6150", step=.75):
    """屋脊：杉皮卷成一长条，两侧压竹，隔一段用绳扎一道、插一对千木似的交叉竹。"""
    p0, p1 = A3(*p0), A3(*p1)
    L, d = float(np.linalg.norm(p1 - p0)), unit(p1 - p0)
    s_ = unit(np.cross(d, UP))
    n = max(2, int(L / .8))
    c = p0 + np.outer(np.linspace(0, 1, n + 1), p1 - p0)
    prof = np.array([(-1.9, -.62), (-1.35, .10), (-.55, .62), (0, .74), (.55, .62), (1.35, .10), (1.9, -.62)]) * r
    V = np.concatenate([q + prof[:, :1] * s_ + prof[:, 1:] * UP + a.rng.normal(0, .008, (7, 3)) for q in c])
    F = [(i * 7 + j, i * 7 + j + 1, (i + 1) * 7 + j + 1, (i + 1) * 7 + j) for i in range(n) for j in range(6)]
    pc = K.Piece(V, F)
    if np.cross(V[F[2][1]] - V[F[2][0]], V[F[2][2]] - V[F[2][0]])[2] < 0:
        pc.F = [f[::-1] for f in F]
    a.put(pc.box_uv(a.rng), "bark", col, .03, k=np.repeat(1 + a.rng.normal(0, .05, n + 1), 7), smooth=True, occ=.4)
    for e in SIDES:
        bamboo(a, p0 - d * .08 + s_ * e * r * 1.05 + UP * r * .46, p1 + d * .08 + s_ * e * r * 1.05 + UP * r * .46, .027, ["#A89A74"], 4, 2.6)
    for x in np.arange(.35, L - .1, step):
        q = p0 + d * x
        t = np.linspace(-1, 1, 5)
        a.put(K.tube([q + s_ * r * 1.35 * k + UP * r * (.80 - .62 * k * k) for k in t[::2]], .019, 4, caps=False), "straw", ROPE, .05, smooth=True)


def boards(a, x0, x1, z0, z1, y=0.0, col=TIM, w=.21, t=.028, horiz=False, gap=-.004, j=.075):
    """一块块竖板（或横板），深浅各不相同，边上露缝。双面都看得见。"""
    L = (z1 - z0) if horiz else (x1 - x0)
    n = max(1, int(round(L / w)))
    e = np.linspace(0, L, n + 1)
    e[1:-1] += a.rng.normal(0, w * .08, n - 1)
    for p, q in zip(e[:-1], e[1:]):
        o = a.rng.uniform(-.004, .004)
        b = (x0, x1, y - t / 2 + o, y + t / 2 + o, z0 + p + gap / 2, z0 + q - gap / 2) if horiz else (x0 + p + gap / 2, x0 + q - gap / 2, y - t / 2 + o, y + t / 2 + o, z0, z1)
        c = K.srgb(col) * a.rng.normal(1, j)
        kz = np.array([.80 if not horiz and z == 0 else 1.0 for z in (0, 0, 0, 0, 1, 1, 1, 1)])
        a.put(R.long_uv(T.box(*b, "bt" if not horiz else "lr", .12, a.rng), (b[1] - b[0], .001, b[5] - b[4]), a.rng), "wood", c, 0, k=kz if len(kz) == 8 else None, occ=.6)


def plaster(a, x0, x1, z0, z1, y=0.0, t=.07, col="#E9DCC0", stain=True):
    """两面抹灰的墙心：檐下暗、下沿潮，几道雨痕。"""
    nx, nz = max(1, int((x1 - x0) / .55)), max(1, int((z1 - z0) / .45))
    for s_ in SIDES:
        f = (lambda u, v: np.stack([x0 + (x1 - x0) * u, 0 * u + y - t / 2, z0 + (z1 - z0) * v], 1)) if s_ < 0 else (lambda u, v: np.stack([x1 - (x1 - x0) * u, 0 * u + y + t / 2, z0 + (z1 - z0) * v], 1))
        q = K.sheet(f, nx, nz, x1 - x0, z1 - z0)
        q.uv = q.uv + a.rng.uniform(0, 3, 2)
        v = (q.V[:, 2] - z0) / (z1 - z0)
        a.put(q, "plaster", col, .01, k=1 - .13 * (1 - ss(0, .3, v)) * stain - .10 * ss(.75, 1, v) + a.rng.normal(0, .018, len(v)), occ=.45)


def panes(a, x0, x1, z0, z1, y=0.0, nx=9, nz=4, col=TIMD, paper=True, w=.035, bars=.021, both=True):
    """格子窗：外框、竖棂密横棂疏，后面糊纸（夜里透光）。"""
    R.frame(a, x0, x1, z0, z1, y - .012, w, .05, col)
    if paper:
        for s_ in SIDES:
            P = [(x0 + w, y + .012, z0 + w), (x1 - w, y + .012, z0 + w), (x1 - w, y + .012, z1 - w), (x0 + w, y + .012, z1 - w)]
            P = P if s_ < 0 else [(p[0], p[1] + .004, p[2]) for p in (P[1], P[0], P[3], P[2])]
            a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(a.rng), "lamp", "#F6EBCF", 0, occ=.3)
    for i in range(1, nx):                                                                      # 棂条穿过纸，两面都看得见
        x = x0 + w + (x1 - x0 - 2 * w) * i / nx
        a.b(x - bars / 2, x + bars / 2, y - .022, y + .036, z0 + w, z1 - w, col, "wood", "bt", j=.04)
    for i in range(1, nz):
        z = z0 + w + (z1 - z0 - 2 * w) * i / nz
        a.b(x0 + w, x1 - w, y - .016, y + .030, z - bars / 2, z + bars / 2, col, "wood", "lr", j=.04)


NOREN = ((1, "noren", (-15.0, -5.86, .50 + 2.06), pi, 1.72, .73, 3), (2, "noren_s", (-15.0, -13.12, -.04 + 2.06), 0.0, 2.60, .73, 5))        # 编号、画、挂杆正中、朝向、宽、布长、幅数；下沿离地 1.33


def noren_rod(a, o, w, k):
    """挂杆和一排布耳：留在房子上。"""
    x, y, z = o
    bamboo(a, (x - w / 2 - .12, y, z), (x + w / 2 + .12, y, z), .018, BAMB, 6)
    for i in range(k):
        for t in (.14, .50, .86):
            u = x - w / 2 + w * (i + t) / k
            a.b(u - .026, u + .026, y - .024, y + .024, z - .050, z + .022, "#2F4766", "cloth", "b", j=.02)


def norens(coll):
    """「ゆ」暖帘：每条一个物体，原点在挂杆正中，布往下垂，布面法线沿局部 Y；幅与幅断开，人走过来能掀起来。"""
    for n, cell, o, yaw, w, h, k in NOREN:
        a = Asm("NOREN_bath_%d" % n, 95 + n)
        with a.at(o, yaw=yaw):
            for i in range(k):
                f = a.rng.uniform(0, 6)
                p, q = -w / 2 + w * i / k + .006, -w / 2 + w * (i + 1) / k - .006
                pc = K.sheet(lambda s_, t: np.stack([p + (q - p) * s_, (.020 * np.sin(s_ * 8 + f) + .009 * np.sin(s_ * 4 + f + t * 4)) * (1 - t) ** .8, -h * (1 - t) + .008 * np.sin(s_ * 5 + f) * (1 - t)], 1), 8, 10, 1, 1)
                pc.uv = auv(cell, np.stack([(i + .008 + pc.uv[:, 0] * .984) / k, pc.uv[:, 1]], 1))
                t = np.repeat(np.linspace(0, 1, 11), 9)
                T.Asm.put(a, pc, "atlas", "#FFFFFF", 0, smooth=True, sway=.05 * (1 - t), k=(1 + .10 * np.sin(np.tile(np.linspace(0, 1, 9), 11) * 8 + f) * (1 - t)) * (1 - .22 * ss(.90, 1, t)), occ=.9)
        a.close(coll, occ=0, at=o)


def chochin(a, x, y, z, r=.11, h=.30, word=True, drop=.16):
    """小灯笼：鼓肚子、一圈圈竹骨，上下黑漆口，正面写「湯」。z 是灯笼中心。"""
    m = 7
    t = np.linspace(-1, 1, m)
    pr = [(r * math.sqrt(max(1 - .62 * q * q, .05)) * (1 + .030 * (i % 2)), z + h * .42 * q) for i, q in enumerate(t)]
    a.put(K.lathe(pr, 11).move(x, y, 0), "lamp", "#F8E9C6", .01, k=np.repeat([1.0 if i % 2 else .90 for i in range(m)], 11), smooth=True, occ=.2)
    for s_ in SIDES:
        a.turn([(r * .66, -.018), (r * .66, .018), (.001, .018)] if s_ > 0 else [(.001, -.018), (r * .66, -.018), (r * .66, .018)], x, y, z + s_ * h * .45, "#2E2825", "paint", 8, smooth=False)
    a.tube([(x, y, z + h * .45), (x, y, z + h * .45 + drop)], .006, ROPE, "straw", 4, False)
    if word:
        for yaw in (0, pi):
            with a.at((x, y, z), yaw=yaw):
                q = K.sheet(lambda u, v: np.stack([r * 1.045 * np.sin((u - .5) * 1.5) * np.sqrt(1 - .62 * ((v - .5) * 1.5) ** 2), -r * 1.045 * np.cos((u - .5) * 1.5) * np.sqrt(1 - .62 * ((v - .5) * 1.5) ** 2), (v - .5) * h * .63], 1), 3, 3)
                q.uv = auv("chochin", .18 + q.uv * .66)
                T.Asm.put(a, q, "lamp" if False else "atlas", "#FFFFFF", 0, smooth=True, occ=.2)


def bucket(a, x, y, z, r=.12, h=.11, col=HINOKI, water=False, tilt=None, handle=False):
    """木桶：一片片桶板，两道铜箍。"""
    n = 9
    p = K.lathe([(r * .90, 0), (r, h), (r * .87, h), (r * .80, .022), (.001, .020)], n)
    kk = np.tile(1 + a.rng.normal(0, .075, n), 5) * np.repeat([.86, 1.06, 1.10, .74, .78], n)
    with a.at((x, y, z), R=np.eye(3) if tilt is None else K.rot(*tilt)):
        a.put(R.long_uv(p, (.001, .001, h), a.rng), "wood", col, .03, k=kk, smooth=False, occ=.5)
        for q in (.24, .74):
            rr = r * (.90 + .10 * q)
            a.put(K.lathe([(rr + .004, h * q - .007), (rr + .005, h * q + .007)], n), "metal", "#B9824C", .02, smooth=True)
        if water:
            a.put(T.disc((0, 0, h * .78), r * .86, n, "z"), "paint", "#9CC9C8", 0, occ=.2)
        if handle:
            a.b(-.013, .013, r * .84, r * .98, h * .9, h * 1.9, col, "wood")
            a.b(-.013, .013, -r * .98, -r * .84, h * .9, h * 1.9, col, "wood")
            a.tube([(0, -r * .92, h * 1.78), (0, r * .92, h * 1.78)], .011, col, "wood", 6)


def ladle(a, p, d, L=.38, r=.045):
    """木勺：竹柄加一只小杯。p 杯口中心，d 柄的方向。"""
    d = unit(A3(*d))
    a.turn([(r * .86, -.055), (r, 0), (r * .84, 0), (r * .70, -.045), (.001, -.045)], *p, HINOKI, "wood", 9)
    bamboo(a, A3(*p) + d * r * .6 + (0, 0, -.02), A3(*p) + d * L, .009, BAMB, 5)


def towel(a, x, y, z, w=.24, d=.16, n=3, yaw=0.0, col="#F7F3E8", stripe="#5E86A6"):
    """叠好的毛巾一摞。"""
    with a.at((x, y, z), yaw=yaw):
        for i in range(n):
            q = a.rng.normal(0, .006, 2)
            a.puff(-w / 2 + q[0], w / 2 + q[0], -d / 2 + q[1], d / 2 + q[1], i * .042, i * .042 + .046, col, n=1, corner=.42, occ=.5)
            a.b(-w * .30 + q[0], -w * .22 + q[0], -d / 2 + q[1] - .0015, d / 2 + q[1] + .0015, i * .042 + .004, i * .042 + .0478, stripe, "cloth", "b", 0)


def geta(a, x, y, z, yaw=0.0, col="#A47C56", strap="#B23F2D"):
    """一双木屐。"""
    with a.at((x, y, z), yaw=yaw):
        for s_ in SIDES:
            with a.at((s_ * .062, a.rng.normal(0, .012), 0), yaw=a.rng.normal(0, .08)):
                a.b(-.046, .046, -.115, .115, .038, .056, col, "wood", wear=.6)
                for q in (-.055, .050):
                    a.b(-.044, .044, q - .011, q + .011, 0, .038, col, "wood", "t")
                for e in SIDES:
                    a.tube([(0, -.062, .056), (e * .026, -.020, .083), (e * .044, .040, .056)], .0075, strap, "cloth", 4, False)


def yukata(a, x, z, y=0.0, cell="wave", s_=1.0, obi="#B5523C", yaw=0.0, sway=.03):
    """搭在竿上的浴衣：两只平伸的袖子、交叠的前襟、垂下来的带子。z 是肩线。"""
    with a.at((x, y, z), yaw=yaw):
        def leaf(x0, x1, z0, z1, y0, n=5, m=5, amp=.018, f=0.0, rect_=(0, 0, 1, 1)):
            pc = K.sheet(lambda u, v: np.stack([(x0 + (x1 - x0) * u) * s_, y0 + amp * np.sin(u * 9 + f) * (1 - v) + 0 * u, (z0 + (z1 - z0) * v) * s_], 1), n, m)
            pc.uv = auv(cell, np.stack([rect_[0] + pc.uv[:, 0] * (rect_[2] - rect_[0]), rect_[1] + pc.uv[:, 1] * (rect_[3] - rect_[1])], 1))
            v = np.repeat(np.linspace(0, 1, m + 1), n + 1)
            T.Asm.put(a, pc, "atlas", "#FFFFFF", 0, smooth=True, sway=sway * (1 - v), k=1 + .12 * np.sin(np.tile(np.linspace(0, 1, n + 1), m + 1) * 9 + f) * (1 - v) - .05 * (1 - v), occ=.4)
        for q, yy in ((1, -.030), (0, .030)):                                                # 前后两片
            leaf(-.30, .30, -1.18, 0, yy, 6, 4, .020, q * 2.0, (.0, .0, .6, 1))
            for e in SIDES:
                leaf(*(sorted((e * .30, e * .66))), -.46, -.01, yy * .8, 2, 2, .010, e + q, (.62, .3, .98, .8))
        for e in SIDES:                                                                      # 领子
            a.bar((e * .085 * s_, -.038, .0), (-e * .02 * s_, -.044, -.62 * s_), .050, .008, "#2F4766" if cell == "wave" else "#EFEADC", "cloth", up=(0, -1, 0))
        a.b(-.305 * s_, .305 * s_, -.052, -.040, -.60 * s_, -.50 * s_, obi, "cloth", j=.02)
        a.b(.03, .085, -.058, -.050, -1.02 * s_, -.55 * s_, obi, "cloth", sway=.02)


# ============================================================================ 渡廊
F1, F2 = .50, -.04                                     # 脱衣所、洗い場的地面
COLS, WALKS = [], []                                   # 房子、栏杆这些件自己登记碰撞盒和可站面


def col(x0, x1, y0, y1, z0, z1, yaw=0.0):
    COLS.append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, yaw))


def walk(*polys):
    WALKS.extend(polys)
    if os.environ.get("M8_CHECK"):
        k = sys._getframe(1).f_code.co_name
        TALLY[k] = TALLY.get(k, 0) + sum(len(p) - 2 for p in polys)


TALLY = {}


def level(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def corridor(coll, others):
    a = Asm("CORRIDOR", 11)
    x0, x1, y0, y1 = CORR
    ys = [.42, -1.70, -3.80, -5.86]
    for i, y in enumerate(np.arange(y1 - .10, y0, -.205)):                                   # 地板横铺
        q = a.rng.normal(0, .010, 2)
        a.b(x0 + .03 + q[0], x1 - .03 + q[1], y - .099, y + .099, F1 - .042, F1 + a.rng.normal(0, .0015), PALE[i % 3], "wood", "b", j=.07, occ=.6)
    for x in (x0 + .05, x1 - .05):
        a.beam((x, y1 - .02, F1 - .12), (x, y0, F1 - .12), .11, .15, TIMD, segs=3)
        a.beam((x, y1 - .1, 2.52), (x, y0 + .02, 2.52), .11, .15, TIMD, segs=3)
        for y in ys:
            a.beam((x, y, .10), (x, y, 2.50), .115, .115, TIM, up=(0, -1, 0), segs=2)
            prism(a, a.rng, roundish(a.rng, (x, y), .20, .19, 0, 8, .06), .13, bevel=.04, floor=-.12, wet=.2)
            col(x - .08, x + .08, y - .08, y + .08, 0, 2.6)
        for ya, yb in zip(ys[:-1], ys[1:]):                                                 # 低栏：上下两道圆木、几根短柱、斜格
            if x > -15 and yb == ys[1]:
                gap = None
            a.tube([(x, ya, F1 + .47), (x, yb, F1 + .47)], .030, TIM, "wood", 7, False)
            a.bar((x, ya, F1 + .13), (x, yb, F1 + .13), .045, .05, TIM)
            for q in np.linspace(ya, yb, 8)[1:-1]:
                a.bar((x, q, F1 + .15), (x, q, F1 + .45), .028, .028, TIMD, up=(0, -1, 0), caps=False)
            col(x - .06, x + .06, yb, ya, F1, F1 + .52)
    for y in ys:                                                                             # 梁和叉手
        a.beam((x0 - .16, y, 2.60), (x1 + .16, y, 2.60), .11, .15, TIMD)
        a.beam((-15, y, 2.62), (-15, y, 2.98), .09, .09, TIM, up=(0, -1, 0))
        for e in SIDES if y > ys[-1] else ():                                                 # 靠汤屋那一榀不做叉手，给暖帘让开
            a.beam((-15 + e * .93, y, 2.18), (-15 + e * .55, y, 2.54), .06, .06, TIM, up=(0, -1, 0))
    tan, half, zr = .36, 1.46, 3.00
    sl = half * math.hypot(1, tan)
    top, bot = .54, -6.62
    for e in SIDES:                                                                          # 屋面
        oy = bot if e > 0 else top
        barkroof(a, (-15 + e * half, oy, zr - half * tan), (0, 1 if e > 0 else -1, 0), (-e, 0, tan), top - bot, sl, course=.40, sheet=(.32, .62))
        fascia(a, (-15 + e * (half - .02), bot, zr - half * tan - .075), (-15 + e * (half - .02), top, zr - half * tan - .075), .10)
    cape(a, (-15, top + .04, zr + .10), (-15, bot + .55, zr + .10), .115)
    for e in SIDES:                                                                          # 端头的博风板
        a.beam((-15 + e * half, top + .01, zr - half * tan - .05), (-15, top + .01, zr - .05), .04, .13, TIMD)
    for i, y in enumerate((-.62, -2.75, -4.85)):                                              # 一排小灯笼，两侧错开挂
        chochin(a, -14.0 + .02, y, 2.16, .115, .31, drop=.20)
        MARKS.append(("lantern", (-14.0, y, 2.16), 0, {}))
    for y in (-1.70, -3.80):
        chochin(a, -15.95, y - 1.05, 2.16, .115, .31, drop=.20)
    MARKS.append(("lantern", (-15.95, -3.8, 2.16), 0, {}))
    for y in (-2.7, -4.8):                                                                   # 廊边两盆草、一把立着的伞
        R.pot(a, -13.55, y, .02, .13, .17, "#6E7F86", .24, 16, ("#5F7F4C", "#7A9A58", "#54713F"))
    walk([(x0, y0 - .02, F1), (x1, y0 - .02, F1), (x1, y1 + .05, F1), (x0, y1 + .05, F1)])
    return a.close(coll, occ=.8, others=others)


MARKS = []


# ============================================================================ 汤屋（脱衣所 + 洗い场）
LOG = []


def bathhouse(coll, others):
    """木构平房：北半脱衣所 z=0.5，三级木阶下到洗い场 z=−0.04，南门出去七级石阶到中台。杉皮屋顶上骑一座小气楼，热气从那里冒出来。"""
    a = Asm("BATH_house", 12)
    x0, x1, y0, y1 = HOUSE
    ym, yk = -9.90, -9.90 - .96                                                               # 台阶上沿、下沿
    zt, rng = 3.20, a.rng
    # ---- 石基：南面、东面露在中台上，用整齐一点的切石
    for P, hi in ((arr2(x0, y0, x1, y0), F2 - .14), (arr2(x1, y0, x1, ym + .1), F2 - .14), (arr2(x1, ym + .05, x1, -7.5), F1 - .16), (arr2(x0, ym - .05, x0, y0), F2 - .14), (arr2(x0, -7.9, x0, ym - .1), F1 - .16)):
        Q = np.stack([np.linspace(P[0, k], P[1, k], 9) for k in (0, 1)], 1)
        rubble(a, rng, Q, ZM - .08, hi, size=(.72, .44), depth=.10, batter=.04, moss=.3, out=-1)
    for x_, s_ in ((x0, 1), (x1, -1)):                                                          # 转角的隅石：长短边交错着叠
        z = ZM - .1
        for i in range(4):
            h_ = (F2 - .14 - ZM + .1) / 4
            lx, ly = (.58, .36) if i % 2 else (.36, .58)
            g_ = .13 - .03 * i
            P = arr2(x_ - s_ * g_, y0 - g_, x_ + s_ * lx, y0 - g_, x_ + s_ * lx, y0 + ly, x_ - s_ * g_, y0 + ly)
            prism(a, rng, P, z + h_ - .008, bevel=.035, tilt=.003, floor=z, moss=.15)
            z += h_
    for y_, za in ((y1 + .0, -.05),):
        a.put(T.box(x0, x1, y_ - .04, y_, za - .1, F1 - .12, "", 0, rng), "rock", "#7F827C", 0)
    for x_ in (x0, x1):
        a.put(T.box(x_ - .03, x_ + .03, -7.9, y1, -.15, F1 - .16, "", 0, rng), "rock", "#7F827C", 0)
    LOG.append(("石基", a.tris))
    # ---- 地板
    n = int((x1 - x0) / .19)
    e = np.linspace(x0, x1, n + 1)
    for p, q in zip(e[:-1], e[1:]):
        c = PALE[int(rng.integers(3))]
        a.b(p + .002, q - .002, ym, y1 + .02, F1 - .04, F1 + rng.normal(0, .001), c, "wood", "bk", j=.06, occ=.5)
    for i in range(3):                                                                         # 三级木阶
        z = F1 - .18 * (i + 1)
        y_ = ym - .32 * i
        if i < 2:                                                                              # 第三级就是洗い场的石地面
            a.B(-16.55, -13.45, y_ - .345, y_ + .02, z - .045, z, PALE[i % 3], b=.010)
            walk(level(-16.55, -13.45, y_ - .345, y_ + .02, z))
        a.b(-16.5, -13.5, y_ - .025, y_ - .005, z, z + .14, TIMD, "wood", "bk")
    a.b(x0, x1, ym - .02, ym, F2 - .1, F1 - .04, TIMD, "wood", "bk", j=.02)
    walk([(x0, ym - .01, F1), (x1, ym - .01, F1), (x1, y1 + .05, F1), (x0, y1 + .05, F1)], [(x0, y0 - .05, F2), (x1, y0 - .05, F2), (x1, ym, F2), (x0, ym, F2)])
    ex, ey = np.linspace(x0, x1, 15), np.linspace(y0, ym - .02, 6)                               # 洗い场：十和田石板，青灰，湿
    for i in range(14):
        for j in range(5):
            P = arr2(ex[i] + .006, ey[j] + .006, ex[i + 1] - .006, ey[j] + .006, ex[i + 1] - .006, ey[j + 1] - .006, ex[i] + .006, ey[j + 1] - .006)
            prism(a, rng, P, F2 + rng.normal(0, .0015), bevel=.008, tilt=.001, side=False, wet=.35, base=["#98A09C", "#A2A8A1", "#8E9793"][int(rng.integers(3))])
    a.put(T.box(x0, x1, y0, ym, F2 - .10, F2 - .012, "b", 0, rng), "rock", "#4F5654", 0)
    LOG.append(("地板", a.tris))
    # ---- 柱与梁
    px = [-21.0, -19.0, -17.0, -16.35, -13.65, -12.0]
    pn = [-21.0, -18.6, -16.12, -13.88, -12.0]
    def post(x, y, z, w=.15):
        a.beam((x, y, z), (x, y, zt), w, w, TIM, up=(0, -1, 0), segs=2, b=.014)
    for x in (-21.0, -18.6, -16.5, -13.5, -12.0):
        post(x, y0, F2 - .16)
    for x in pn:
        post(x, y1, F1 - .12)
    for x in (x0, x1):
        for y in (-8.0, ym, -11.6):
            post(x, y, F2 - .16 if y < ym + .01 else F1 - .12)
    for x in (-18.6, -12.9 + .0):
        pass
    for y in (y0, y1, ym):
        a.beam((x0 - .30, y, zt + .02), (x1 + .30, y, zt + .02), .14, .20, TIMD, segs=2)
    for x in (x0, -18.0, -15.0, x1):
        a.beam((x, y0 - .30, zt - .16), (x, y1 + .30, zt - .16), .14, .20, TIMD, segs=2)
    for y, z in ((y0, F2), (y1, F1)):
        a.beam((x0, y, z - .02), (x1, y, z - .02), .15, .13, TIMD, segs=1)
        a.beam((x0, y, z + 2.10), (x1, y, z + 2.10), .10, .11, TIM, segs=1)
    for x in (x0, x1):
        a.beam((x, ym, F1 - .02), (x, y1, F1 - .02), .15, .13, TIMD, segs=2)
        a.beam((x, y0, F2 - .02), (x, ym, F2 - .02), .15, .13, TIMD, segs=2)
        a.beam((x, y0, F2 + 2.10), (x, ym, F2 + 2.10), .10, .11, TIM, segs=2)
        a.beam((x, ym, F1 + 2.10), (x, y1, F1 + 2.10), .10, .11, TIM, segs=2)

    LOG.append(("柱梁", a.tris))
    # ---- 墙：每一间一种
    def bay(p, L, yaw, z, kind, sill=.86, nx=11):
        with a.at(p, yaw=yaw):
            hd = zt - .06
            lt = z + 2.05
            if kind == "open":
                return
            if kind == "slat":                                                                    # 竹格子，透风
                boards(a, .07, L - .07, z + .05, z + .62)
                a.beam((.07, 0, z + .66), (L - .07, 0, z + .66), .07, .07, TIM)
                for i in range(int(L / .105)):
                    a.tube([(.12 + i * .105, 0, z + .69), (.12 + i * .105, 0, (z + lt) / 2 + rng.uniform(-.2, .4)), (.12 + i * .105, 0, lt)], [.017, .020, .017], BAMB[i % 3], "wood", 4, False)
            else:
                boards(a, .07, L - .07, z + .05, z + sill)
                a.beam((.07, -.02, z + sill + .02), (L - .07, -.02, z + sill + .02), .10, .06, TIM)
                if kind == "win":
                    w = (L - .30) / 2
                    for i in range(2):
                        panes(a, .10 + i * (w + .06), .10 + i * (w + .06) + w + .02, z + sill + .06, lt, -.012 + .035 * (i % 2), max(4, int(w / .13)), 4)
                    a.b(.07, L - .07, -.10, .02, z + sill + .035, z + sill + .055, TIM)
                elif kind == "plain":
                    plaster(a, .05, L - .05, z + sill + .05, lt)
            plaster(a, .05, L - .05, lt + .08, hd)
        c0 = A3(*p)[:2]
        d = A3(cos(yaw), sin(yaw), 0)[:2]
        q0, q1 = c0, c0 + d * L
        col(min(q0[0], q1[0]) - .07, max(q0[0], q1[0]) + .07, min(q0[1], q1[1]) - .07, max(q0[1], q1[1]) + .07, z, zt)
    bay((x0, y0, 0), 2.4, 0, F2, "win")                                                             # 南面：窗、门、窗
    bay((-18.6, y0, 0), 2.1, 0, F2, "win")
    bay((-13.5, y0, 0), 1.5, 0, F2, "win")
    with a.at((-16.5, y0, 0)):
        plaster(a, .05, 2.95, F2 + 2.13, zt - .06)
    bay((x1, y0, 0), 1.4, pi / 2, F2, "slat")                                                        # 东面，看着岩风吕
    bay((x1, -11.6, 0), 1.7, pi / 2, F2, "win")
    bay((x1, ym, 0), 1.9, pi / 2, F1, "win")
    bay((x1, -8.0, 0), 2.0, pi / 2, F1, "plain")
    bay((x0, y1, 0), 2.0, -pi / 2, F1, "plain")                                                       # 西面
    bay((x0, -8.0, 0), 1.9, -pi / 2, F1, "plain")
    bay((x0, ym, 0), 1.7, -pi / 2, F2, "plain")
    bay((x0, -11.6, 0), 1.4, -pi / 2, F2, "slat")
    bay((x1, y1, 0), 1.88, pi, F1, "win")                                                             # 北面，中间是渡廊进来的口
    bay((-16.12, y1, 0), 2.48, pi, F1, "plain")
    bay((-18.6, y1, 0), 2.4, pi, F1, "win")
    with a.at((-13.88, y1, 0), yaw=pi):
        plaster(a, .05, 2.19, F1 + 2.13, zt - .06)
    LOG.append(("墙", a.tris))
    # ---- 门口的暖帘和招牌
    for _, _, o, _, w, _, k in NOREN:
        noren_rod(a, o, w, k)
    for x in (-16.5, -13.5):                                                                           # 南门推开的格子门
        s_ = 1 if x < -15 else -1
        panes(a, *sorted((x + s_ * .05, x + s_ * .82)), F2 + .03, F2 + 2.03, y0 + .07, 7, 9, TIM)
        a.b(*sorted((x + s_ * .09, x + s_ * .78)), y0 + .05, y0 + .09, F2 + .05, F2 + .40, TIMD)
        col(*sorted((x + s_ * .0, x + s_ * .80)), y0 + .02, y0 + .12, F2, F2 + 2.0)
    MARKS.append(("door", (-15, y1, F1), pi, dict(of="bathhouse_in")))
    MARKS.append(("door", (-15, y0, F2), 0, dict(of="bathhouse_out")))
    LOG.append(("门帘", a.tris))
    # ---- 屋顶：两坡 + 气楼
    tan, ov, ox = .47, .88, .72
    yc = (y0 + y1) / 2
    hy = (y1 - y0) / 2 + ov
    ze, zr = zt + .14 - ov * tan, zt + .14 + (y1 - y0) / 2 * tan
    sl = hy * math.hypot(1, tan)
    W = x1 - x0 + 2 * ox
    barkroof(a, (x0 - ox, yc - hy, ze), (1, 0, 0), (0, 1, tan), W, sl, sheet=(.50, .95))
    barkroof(a, (x1 + ox, yc + hy, ze), (-1, 0, 0), (0, -1, tan), W, sl, sheet=(.50, .95))
    for s_ in SIDES:
        fascia(a, (x0 - ox, yc + s_ * (hy - .02), ze - .085), (x1 + ox, yc + s_ * (hy - .02), ze - .085), .13)
        for x in (x0 - ox + .03, x1 + ox - .03):                                                        # 博风板、悬鱼
            a.beam((x, yc + s_ * (hy + .02), ze - .06), (x, yc, zr - .06), .055, .21, TIMD, segs=3)
    for x, s_ in ((x0, -1), (x1, 1)):                                                                   # 山墙：木筋白墙
        with a.at((x, yc, 0), yaw=s_ * pi / 2):
            g = (y1 - y0) / 2
            for q in SIDES:
                P = [(-g, 0, zt - .10), (g, 0, zt - .10), (g, 0, zt + .08), (0, 0, zt + .10 + g * tan), (-g, 0, zt + .08)]
                P = P if q < 0 else P[::-1]
                a.put(K.Piece(np.array(P) + [0, -.03 if q < 0 else .03, 0], [(0, 1, 2, 3, 4)]).box_uv(rng), "plaster", "#E9DCC0", 0, occ=.35)
            for q in (-g * .5, 0, g * .5):
                a.beam((q, -.035, zt + .05), (q, -.035, zt + .10 + (g - abs(q)) * tan), .10, .08, TIM, up=(0, -1, 0))
            a.beam((-g * .52, -.045, zt + .10 + g * .48 * tan), (g * .52, -.045, zt + .10 + g * .48 * tan), .08, .12, TIM)
            for u0, u1, v0, v1, m_ in ((-.46, .46, -.46, .46, "wood"),):                                       # 山墙上的「ゆ」字招牌，带一片小披檐
                zc = zt + .74
                a.B(u0, u1, -.12, -.05, zc + v0, zc + v1, HINOKI, b=.012)
                a.cell("yu", [(-.40, -.124, zc - .40), (.40, -.124, zc - .40), (.40, -.124, zc + .40), (-.40, -.124, zc + .40)], occ=.2)
                for e_ in SIDES:
                    a.b(-.60, .60, -.30, -.02, zc + .50, zc + .54, TIMD) if e_ > 0 else None
        a.beam((x + s_ * (ox - .02), yc, zr - .20), (x + s_ * (ox - .02), yc, zr - .72), .20, .04, TIMD, up=(1, 0, 0))
    # 气楼
    lx0, lx1, lh = -18.2, -14.8, .52
    zb = zr - .62 * tan
    for s_ in SIDES:
        with a.at((0, yc + s_ * .56, 0), yaw=0 if s_ < 0 else pi):
            q0, q1 = (lx0, lx1) if s_ < 0 else (-lx1, -lx0)
            R.frame(a, q0, q1, zb, zr + lh, 0, .075, .07, TIMD, mid=[q0 + (q1 - q0) * k / 4 for k in (1, 2, 3)])
            for i in range(4):
                for z in np.arange(zb + .10, zr + lh - .10, .105):                                          # 百叶
                    xa = q0 + (q1 - q0) * i / 4 + .04
                    a.b(xa, xa + (q1 - q0) / 4 - .08, -.005, .035, z, z + .028, TIM, "wood", "lrk", j=.05)
        hs = .92
        ob_ = (lx0 - .42 if s_ < 0 else lx1 + .42, yc + s_ * hs, zr + lh + .02 - (hs - .56) * tan)
        barkroof(a, ob_, (1 if s_ < 0 else -1, 0, 0), (0, -s_, tan), lx1 - lx0 + .84, hs * math.hypot(1, tan), course=.42, raft=.42, poles=True)
    for x, s_ in ((lx0, -1), (lx1, 1)):
        P = np.array([(x, yc - .56, zb - .1), (x, yc + .56, zb - .1), (x, yc + .56, zr + lh), (x, yc, zr + lh + .56 * tan), (x, yc - .56, zr + lh)])
        a.put(K.Piece(P if s_ > 0 else P[::-1], [(0, 1, 2, 3, 4)]).box_uv(rng), "wood", TIM, 0, occ=.4)
    ztop = zr + lh + .02 + .56 * tan
    cape(a, (lx0 - .46, yc, ztop + .13), (lx1 + .46, yc, ztop + .13), .125)
    cape(a, (x0 - ox - .06, yc, zr + .12), (lx0 - .1, yc, zr + .12), .15)
    cape(a, (lx1 + .1, yc, zr + .12), (x1 + ox + .06, yc, zr + .12), .15)
    MARKS.append(("steam", (-16.5, yc, ztop - .05), 0, dict(size=1.6)))
    for i in range(9):                                                                                    # 屋面上压几块石头
        s_ = SIDES[i % 2]
        q = rng.uniform(.25, .8)
        x = rng.uniform(x0, x1)
        if lx0 - .7 < x < lx1 + .7 and q > .55:
            continue
        rock(a, rng, (x, yc + s_ * hy * (1 - q), ze + hy * q * tan + .07), (.24, .20, .13), rng.uniform(0, 3), n=9, bevel=0, moss=.4, fine=0)
    ROOF.update(house=dict(x0=x0 - ox, x1=x1 + ox, yc=yc, hy=hy, ze=ze, zr=zr, tan=tan), vent=dict(x0=lx0 - .42, x1=lx1 + .42, yc=yc, hy=.92, ze=zr + lh + .02 - .36 * tan, zr=ztop, tan=tan))
    LOG.append(("屋顶", a.tris))
    interior(a, x0, x1, y0, y1, ym, zt)
    LOG.append(("室内", a.tris))
    # ---- 南门外的石阶
    sx0, sx1, sy0, sy1 = PORCH
    n = 7
    for i in range(n):
        z = ZM + (F2 - ZM) * (i + 1) / n
        y = sy0 + (sy1 - sy0) * i / n
        e = np.array([sx0, sx0 + 1.0 + rng.uniform(-.1, .1), sx0 + 2.05 + rng.uniform(-.1, .1), sx1])
        for p, q in zip(e[:-1], e[1:]):
            prism(a, rng, arr2(p + .006, y - .03, q - .006, y - .03, q - .006, y + .46, p + .006, y + .46), z, bevel=.022, tilt=.003, floor=z - .30, wet=.3, base=["#A3A29B", "#9A9D9B"][i % 2], deck=2)
    for x in (sx0 - .10, sx1 + .10):                                                                       # 竹扶手
        for i in range(3):
            y = sy0 + .1 + (sy1 - sy0 - .15) * i / 2
            z = ZM + (F2 - ZM) * (y - sy0) / (sy1 - sy0)
            a.beam((x, y, z - .3), (x, y, z + .84), .07, .07, TIM, up=(0, -1, 0))
        bamboo(a, (x, sy0 - .05, ZM + .84), (x, sy1 - .02, F2 + .84), .032, BAMB, 7)
        col(x - .05, x + .05, sy0, sy1, ZM, F2 + .8)
    LOG.append(("石阶", a.tris))
    print("   汤屋：" + "，".join("%s %d" % (k, v - w) for (k, v), (_, w) in zip(LOG, [("", 0)] + LOG[:-1])), flush=True)
    return a.close(coll, occ=1.0, others=others)


ROOF = {}


def interior(a, x0, x1, y0, y1, ym, zt):
    """汤屋里头：竹篮架、长凳、体重秤、镜台、浴衣、礼仪图；下面一排洗い场。"""
    rng = a.rng
    # 竹篮架，靠西北角
    for (xa, xb, yy, yaw) in ((-20.75, -16.7, y1 - .10, pi),):
        n, d = 7, .40
        w = (xb - xa) / n
        for z in (.30, .78, 1.26):
            a.B(xa, xb, yy - d, yy - .02, F1 + z - .028, F1 + z, HINOKI, b=.006)
        for x in np.linspace(xa, xb, n + 1):
            a.b(x - .014, x + .014, yy - d, yy - .02, F1, F1 + 1.62, HINOKI, j=.05)
        a.B(xa - .03, xb + .03, yy - d - .02, yy, F1 + 1.62, F1 + 1.655, HINOKI, b=.006)
        for i in range(n):
            for j, z in enumerate((.30, .78, 1.26)):
                if rng.random() < .22:
                    continue
                x = xa + w * (i + .5)
                q = K.lathe([(.80, 0), (1.04, 1.0), (.80, .30), (.001, .30)], 8).turn(0, 0, pi / 8)
                q.V = np.sign(q.V) * np.abs(q.V) ** np.array([.72, .72, 1]) * [w * .40, d * .40, .20] + [x, yy - d * .52, F1 + z + .002]
                a.put(q, "straw", ["#B98F56", "#A9814C", "#C49C62"][int(rng.integers(3))], .05, k=np.repeat([.72, 1.14, .62, .5], 8), occ=.5)
                if rng.random() < .42:
                    a.puff(x - w * .28, x + w * .28, yy - d * .80, yy - d * .24, F1 + z + .09, F1 + z + .24, ["#E9E2D2", "#5F7FA0", "#C98A7A", "#8FA08A", "#D9C08A"][int(rng.integers(5))], n=1, corner=.4)
        col(xa, xb, yy - d - .03, yy, F1, F1 + 1.66)
    # 长凳两条
    for x, y, yaw in ((-18.8, -8.75, 0), (-12.62, -8.0, pi / 2)):
        with a.at((x, y, F1), yaw=yaw):
            for q in (-.13, .0, .13):
                a.B(-.80, .80, q - .058, q + .058, .385, .42, HINOKI, b=.008, j=.06)
            for q in (-.62, .62):
                a.B(q - .035, q + .035, -.17, .17, 0, .385, HINOKI, b=.008)
            a.bar((-.62, 0, .16), (.62, 0, .16), .04, .06, HINOKI)
        MARKS.append(("guest", (x, y, F1 + .42), yaw + (0 if yaw == 0 else -pi / 2 - pi / 2), dict(pose="sit", high=.42)))
        col(*((x - .82, x + .82, y - .19, y + .19) if yaw == 0 else (x - .19, x + .19, y - .82, y + .82)), F1, F1 + .42)
    towel(a, -19.25, -8.76, F1 + .42, n=3)
    # 镜台：东墙窗下
    with a.at((x1 - .10, -8.95, F1), yaw=pi / 2):                                                     # 局部 -y 朝屋外；人站在 +y 一侧
        a.B(-.85, .85, .03, .50, .74, .79, HINOKI, b=.010)
        for q in (-.80, 0, .80):
            a.B(q - .025, q + .025, .06, .46, 0, .74, TIM, b=.008)
        for q in (-.42, .42):
            a.turn([(.10, 0), (.175, .055), (.185, .095), (.165, .095), (.10, .025), (.001, .020)], q, .27, .79, "#7E9CA6", "paint", 14)
            a.tube([(q, .09, .79), (q, .09, .98), (q, .20, 1.00), (q, .22, .96)], .013, "#B08A52", "metal", 6)
        for q, c in ((-.10, "#D9C9A6"), (.02, "#A9BFB0"), (.10, "#C98A6A")):
            R.bottle(a, q, .16, .79, .026, .15, c)
        towel(a, .70, .27, .79, .20, .14, 2)
        for q in (-.42, .42):
            a.cell("mirror", [(q + .24, .065, .98), (q - .24, .065, .98), (q - .24, .065, 1.62), (q + .24, .065, 1.62)], occ=.2)
            with a.at((q, .07, 0), yaw=pi):
                R.frame(a, -.26, .26, .96, 1.64, .0, .04, .03, TIM)
    col(x1 - .62, x1, -9.82, -8.08, F1, F1 + .8)
    # 体重秤
    with a.at((-13.15, -6.65, F1), yaw=-.35):
        a.B(-.19, .19, -.26, .26, .03, .10, "#55646A", "metal", b=.012)
        a.b(-.16, .16, -.18, .22, .10, .108, "#3E4442", "paint")
        a.tube([(0, .22, .10), (0, .22, 1.18)], .028, "#7F9093", "metal", 8)
        with a.at((0, .22, 1.34), yaw=0):
            a.put(K.lathe([(.001, -.05), (.175, -.05), (.185, .0), (.175, .05), (.001, .05)], 18).turn(pi / 2, 0, 0), "metal", "#8FA0A2", .0, smooth=False)
            t = np.arange(18) * TAU / 18
            T.Asm.put(a, K.Piece(np.stack([.160 * np.cos(t), 0 * t - .053, .160 * np.sin(t)], 1), [tuple(range(18))], None, auv("dial", np.stack([.5 + .47 * np.cos(t), .5 + .47 * np.sin(t)], 1))), "atlas", "#FFFFFF", 0, occ=.2)
    col(-13.4, -12.9, -6.95, -6.35, F1, F1 + 1.5)
    # 墙上：礼仪图、挂钟似的木牌、浴衣
    with a.at((x0 + .05, -9.35, F1), yaw=pi / 2):
        a.B(-.56, .56, -.030, -.004, 1.02, 2.0, TIM, b=.008)
        a.cell("manner", [(-.51, -.033, 1.07), (.51, -.033, 1.07), (.51, -.033, 1.95), (-.51, -.033, 1.95)], occ=.2)
    with a.at((x0 + .05, -7.2, F1), yaw=pi / 2):
        a.bar((-.95, -.06, 1.78), (.95, -.06, 1.78), .035, .035, TIMD)
        yukata(a, -.50, 1.72, -.10, "wave", .82, "#2F4766", sway=.0)
        yukata(a, .52, 1.72, -.10, "asa", .82, "#C9A25A", sway=.0)
    # 台阶两侧的矮栏
    for xa, xb in ((x0 + .08, -16.6), (-13.4, x1 - .08)):
        a.beam((xa, ym + .04, F1 + .72), (xb, ym + .04, F1 + .72), .07, .06, TIM, segs=2)
        for x in np.arange(xa + .06, xb, .15):
            a.bar((x, ym + .04, F1), (x, ym + .04, F1 + .70), .026, .026, TIM, up=(0, -1, 0), caps=False)
        a.beam((xb if xb < -16 else xa, ym + .04, F1), (xb if xb < -16 else xa, ym + .04, F1 + .84), .09, .09, TIMD, up=(0, -1, 0))
        col(xa, xb, ym - .02, ym + .10, F2, F1 + .75)
    # 洗い场：西墙一排四个位子
    for i, y in enumerate((-10.95, -11.75, -12.55)):
        with a.at((x0 + .08, y, F2), yaw=pi / 2):                                                        # 局部 −y 朝屋里
            a.cell("mirror", [(-.17, -.034, .55), (.17, -.034, .55), (.17, -.034, .98), (-.17, -.034, .98)], occ=.2)
            R.frame(a, -.19, .19, .53, 1.0, -.03, .025, .02, HINOKI)
            a.B(-.30, .30, -.24, -.01, .32, .36, HINOKI, b=.008)
            a.tube([(-.05, -.02, .46), (-.05, -.12, .46), (-.05, -.13, .41)], .012, "#B98A4E", "metal", 6)
            a.orb(.06, -.07, .46, .022, col="#B98A4E", mat="metal", n=5, m=4)
            R.bottle(a, .20, -.10, .36, .024, .15, ["#E9E4D6", "#9DB59A", "#D9B08A"][i % 3])
            with a.at((0, -.62, 0), yaw=rng.normal(0, .25)):                                                # 小木凳
                a.B(-.17, .17, -.11, .11, .20, .235, HINOKI, b=.010)
                for q in (-.13, .13):
                    a.B(q - .015, q + .015, -.10, .10, 0, .20, HINOKI, b=.005)
            bucket(a, .30, -.52, 0, .125, .11, water=i == 1)
    for i in range(6):                                                                                     # 门边摞着的木桶
        lv = [0, 0, 0, 1, 1, 2][i]
        bucket(a, -12.45 - .27 * ([0, 1, 2, .5, 1.5, 1][i]), -12.70, F2 + .115 * lv, .125, .11, col=["#CFA878", "#C49A68", "#D8B486"][i % 3])
    a.b(-15.9, -14.1, -12.85, -11.55, F2 + .001, F2 + .030, "#C7AC82", "wood", "b", j=.0) if False else None
    for i in range(9):                                                                                      # 门口的木踏板
        y = -12.82 + i * .135
        a.B(-15.85, -14.15, y, y + .10, F2 + .022, F2 + .045, HINOKI, b=.006, j=.06)
    for x in (-15.6, -14.4):
        a.b(x - .03, x + .03, -12.82, -11.63, F2, F2 + .022, TIM)
    walk(level(-15.85, -14.15, -12.82, -11.64, F2 + .045))
    for x, y in ((-18.2, -8.0), (-14.4, -8.0), (-16.4, -11.8)):                                               # 吊灯：竹骨纸罩
        z = 2.58
        a.put(K.lathe([(.16, -.13), (.20, -.06), (.20, .06), (.16, .13)], 10).move(x, y, z), "lamp", "#F9ECCB", .0, smooth=True, occ=.2)
        for q in (-.13, .13):
            a.put(K.lathe([(.168, q - .008), (.168, q + .008)], 10).move(x, y, z), "wood", TIMD, 0, smooth=True)
        a.tube([(x, y, z + .13), (x, y, zt - .1)], .007, ROPE, "straw", 4, False)
    MARKS.append(("lantern", (-18.2, -8.0, 2.58), 0, {}))
    MARKS.append(("lantern", (-14.4, -8.0, 2.58), 0, {}))
    MARKS.append(("lantern", (-16.4, -11.8, 2.58), 0, {}))
    MARKS.append(("guest", (-18.0, -7.3, F1), 0, dict(pose="idle")))


# ============================================================================ 东屋：岩风吕西角的茅顶
GZ = (-8.35, -11.95, 1.25, .92, 2.62)                                # 中心 x y、柱距半边、檐口 z、顶 z


def gazebo(coll, others):
    a = Asm("GAZEBO", 13)
    cx, cy, h, ze, zt = GZ
    rng = a.rng
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        x, y = cx + sx * h, cy + sy * h
        wet = sdf(np.array([[x, y]]), IWA)[0] < 0
        zf = -1.10 if wet else -1.08
        big(a, (x, y, -2.16 if wet else -1.6), (.62, .60, zf + (2.16 if wet else 1.6)), rng.uniform(0, 3), wl=WL["iwa"] if wet else None, floor=-2.16 if wet else -1.4, gz=ZM, n=13, flat=.7, box=.55, moss=.1)
        P = [(x + rng.normal(0, .012), y + rng.normal(0, .012), z) for z in (zf - .04, -.35, .35, ze + .12)]
        a.put(K.tube(P, [.082, .076, .074, .070], 10, rng, .025), "wood", "#8E6E54", .04, k=np.repeat([.62, 1, 1, .9], 10), smooth=True)          # 磨去皮的原木柱
        col(x - .1, x + .1, y - .1, y + .1, -2.1, ze)
    for s_ in SIDES:                                                                                          # 桁、梁、贯
        a.tube([(cx - h - .42, cy + s_ * h, ze + .10), (cx + h + .42, cy + s_ * h, ze + .10)], .068, "#80614A", "wood", 9)
        a.tube([(cx + s_ * h, cy - h - .42, ze + .21), (cx + s_ * h, cy + h + .42, ze + .21)], .064, "#80614A", "wood", 9)
        a.bar((cx - h, cy + s_ * h, ze - .30), (cx + h, cy + s_ * h, ze - .30), .05, .10, TIM)
        a.bar((cx + s_ * h, cy - h, ze - .38), (cx + s_ * h, cy + h, ze - .38), .05, .10, TIM)
    a.tube([(cx - h, cy, ze + .30), (cx + h, cy, ze + .30)], .06, "#80614A", "wood", 8)
    a.beam((cx, cy, ze + .3), (cx, cy, zt - .2), .10, .10, TIM, up=(0, -1, 0))
    e = h + .82                                                                                               # 檐口半宽
    # 茅草：由下往上五层，每层下沿参差；檐口剪得厚厚的
    lay = 5
    prof = lambda t: (e * (1 - t) ** .94 + .10 * t, ze + .30 + (zt - ze - .32) * t ** .92)                       # t 0 檐口 → 1 顶
    def ring(r, z, m, jr=0.0, jz=0.0):
        t = (np.arange(m * 4) / m)
        k = np.floor(t).astype(int)
        f = t - k
        c = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)], float)
        Q = c[k] * (1 - f)[:, None] + c[k + 1] * f[:, None]
        rr = np.linalg.norm(Q, axis=1)
        Q = Q * (1 - .13 * np.clip(rr - 1.12, 0, 1) / .3)[:, None]                                              # 四角磨圆
        return np.column_stack([cx + Q[:, 0] * (r + rng.normal(0, jr, len(Q))), cy + Q[:, 1] * (r + rng.normal(0, jr, len(Q))), z + rng.normal(0, jz, len(Q))])
    m = 9
    n = m * 4
    for j in range(lay):
        t0, t1 = j / lay, min(1, (j + 1) / lay + .07)
        (r0, z0), (r1, z1) = prof(t0), prof(t1)
        R_ = [ring(r0 - .05, z0 - (.26 if j == 0 else .10), m, .008, .016), ring(r0 + .02, z0 - (.10 if j == 0 else .035), m, .010, .012), ring(r0 - .03, z0 + .05, m, .006, .006), ring((r0 * .45 + r1 * .55), z0 * .45 + z1 * .55 + .05, m, .004, .006), ring(r1, z1, m)]
        V = np.concatenate(R_)
        F = [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(4) for q in range(n)]
        pc = K.Piece(V, F, None, np.array([(V[v][2] * 1.5 + j * .37 + .6 * (abs(V[v][0] - cx) + abs(V[v][1] - cy)), (v % n) * .30 + (n * .30 if v % n == 0 and f[0] % n == n - 1 else 0)) for f in F for v in f]))
        k = np.concatenate([np.full(n, .50), np.full(n, .86), np.full(n, 1.08), np.full(n, 1.0), np.full(n, .95)]) * np.tile(1 + rng.normal(0, .06, n), 5)
        c = ["#A88C62", "#B0946A", "#A48A64", "#B59A70", "#AC9268"][j]
        g = np.clip(.5 + nz(V[:, 0], V[:, 1], 1.6, 71 + j), 0, 1)[:, None]
        a.put(pc, "straw", c, .02, k=k[:, None] * (1 - g * .5 + g * .5 * np.array([.80, .96, .62])), smooth=True, occ=.6)
    V = np.concatenate([ring(e - .06, ze + .06, m), ring(.12, zt - .42, m)])                                      # 顶棚底面：竹椽铺草
    a.put(K.Piece(V, [(q, n + q, n + (q + 1) % n, (q + 1) % n) for q in range(n)]).box_uv(rng), "straw", "#8E7350", 0, occ=.6)
    for i in range(4):
        with a.at((cx, cy, 0), yaw=i * pi / 2):
            for x in np.linspace(-e * .8, e * .8, 7):
                a.tube([(x, -e + .10, ze + .035), (x * .12, -.18, zt - .47)], .020, BAMB[int(rng.integers(3))], "wood", 4, False)
            bamboo(a, (-e + .28, -e + .26, ze + .03), (e - .28, -e + .26, ze + .03), .022, BAMB, 5, .9)
    a.turn([(.30, -.12), (.33, -.02), (.26, .08), (.15, .16), (.10, .17), (.12, .24), (.08, .31), (.001, .34)], cx, cy, zt - .04, "#7B6A52", "bark", 12, rough=.02)      # 顶冠
    for q in np.linspace(0, TAU, 9)[:-1]:
        a.tube([(cx + .30 * cos(q), cy + .30 * sin(q), zt - .14), (cx + .13 * cos(q), cy + .13 * sin(q), zt + .13)], .014, ROPE, "straw", 4, False)
    chochin(a, cx, cy, ze - .12, .15, .40, drop=.26)
    MARKS.append(("lantern", (cx, cy, ze - .12), 0, {}))
    ROOF["gazebo"] = dict(prof=prof, ring=ring, m=m)
    for d in np.linspace(0, TAU, 5)[:-1]:                                                                          # 水面上方的热气
        pass
    return a.close(coll, occ=.8, others=others)


# ============================================================================ 草木
G_PINE = ("#3C5C38", "#557A3E", "#8CA955")


def leaves(a, P, D, L, W, rgb, nrm=None, sway=.01, tip=None, fold=0.0):
    """一批叶片（菱形，2 面一片）。P 叶根，D 朝向，L W 长宽，rgb (n,3)；法线统一给，受光成片。"""
    r, n = a.rng, len(P)
    D = unit(D)
    S_ = unit(np.cross(D, r.normal(0, 1, (n, 3))))
    L, W = (np.broadcast_to(np.asarray(q, float), (n,))[:, None] for q in (L, W))
    V = np.stack([P, P + D * L * .48 + S_ * W / 2, P + D * L - UP * L * fold, P + D * L * .48 - S_ * W / 2], 1).reshape(-1, 3)
    F = [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)]
    c = np.repeat(np.asarray(rgb, float), 4, 0) * np.tile([.80, .98, 1.10 if tip is None else tip, .98], n)[:, None]
    N = None if nrm is None else np.repeat(unit(nrm), 4, 0)
    a.paint(K.Piece(V, F, None, np.zeros((4 * n, 2))), c, "plant", nrm=N, sway=np.tile([.2, .7, 1, .7], n) * np.repeat(np.broadcast_to(sway, (n,)), 4), occ=.5)


def shades_of(r, pal, n, k=.06):
    c = np.array([K.srgb(q) for q in pal])
    return c[r.integers(0, len(c), n)] * r.normal(1, k, (n, 1))


def puff(a, c, rad, col, n=9, m=3, rough=.08, mat="plant", under=True, k0=.62, lo=-.55):
    """一团叶冠的底子：压扁的圆丘，下暗上亮。"""
    r = a.rng
    t = np.linspace(lo if under else 0, pi / 2, m + 1)
    pr = [(max(cos(q), .02), sin(q)) for q in t]
    p = K.lathe(pr, n, r, rough)
    if under:
        p.F.append(tuple(range(n - 1, -1, -1)))
        p.uv = np.zeros((sum(map(len, p.F)), 2))
        p.wear = np.zeros(len(p.F))
    z = p.V[:, 2]
    p.V = p.V * A3(*rad) + A3(*c)
    N = unit((p.V - A3(*c)) / A3(*rad) + [0, 0, .25])
    if mat == "moss":
        p.box_uv(r)
    a.paint(p, K.srgb(col) * (k0 + (1.05 - k0) * np.clip((z + .5) / 1.5, 0, 1))[:, None], mat, smooth=True, nrm=N, occ=.5)


def branch(a, P, r0, r1, col="#8A6C58", n=6, step=.32, wob=.03, mat="bark", caps=False):
    """弯弯扭扭的枝干。返回重采样后的中线。"""
    Q = spline_open(np.asarray(P, float), step)
    Q[1:-1] += a.rng.normal(0, wob, (len(Q) - 2, 3))
    rr = np.linspace(r0, r1, len(Q)) * (1 + a.rng.normal(0, .07, len(Q)))
    p = K.tube(Q, rr, n, a.rng, .06, caps=caps)
    N = None
    c = K.srgb(col) * np.repeat(np.linspace(.86, 1.05, len(Q)), n)[:, None]
    c = mix(c, "#7E8C55", .45 * np.clip(nz(p.V[:, 0] * 2, p.V[:, 2] * 2, 1.3, 81) + .15, 0, 1) * (r0 > .05))          # 干上的苔
    a.paint(p, c, mat, smooth=True, nrm=N, occ=.6)
    return Q


PINES = []


def pine(a, base, trunk, pads, r0=.17, prop=None, seed=0):
    """造型松：干按给定的点弯，pads = [(x, y, z, 半径, 从干上哪一点（0–1）伸出去)]，云片状的松针一层层托着。坐标相对 base。"""
    r, b = a.rng, A3(*base)
    T_ = branch(a, b + np.asarray(trunk, float), r0, r0 * .34, "#8E6F5C", 8, .26, .035)
    prism_roots = [(b + A3(cos(t) * .42, sin(t) * .36, -.06)) for t in np.linspace(0, TAU, 6)[:-1] + .4]
    for q in prism_roots:
        a.paint(K.tube(np.array([T_[1], (T_[0] + q) / 2 + (0, 0, .10), q]), [r0 * .75, r0 * .5, .03], 5, r, .05, caps=False), np.tile(K.srgb("#7D6250"), (15, 1)), "bark", smooth=True)
    got = []
    for x, y, z, rad, t in pads:
        c = b + A3(x, y, z)
        q = T_[min(len(T_) - 1, int(t * (len(T_) - 1)))]
        m = (q + c) / 2 + A3(*r.normal(0, .06, 2), .10 * rad - .05)
        branch(a, [q, m, c - (0, 0, .10 * rad)], r0 * .38 * min(1, .5 + rad * .5), .022, "#84664F", 5, .48, .03)
        rx, ry, rz = rad * r.uniform(.95, 1.1), rad * r.uniform(.75, .92), rad * .27
        yaw = r.uniform(0, pi)
        puff(a, c + (0, 0, .03), (rx * .80, ry * .80, rz * .80), "#4E7040", 9, 2, .10, "moss", k0=.50, lo=-.28)
        n = int(24 + 40 * rad ** 1.6)
        u, th = np.clip(((np.arange(n) + .5) / n) ** .40, 0, 1), np.arange(n) * 2.39996 + yaw
        e = np.stack([np.cos(th) * u, np.sin(th) * u], 1)
        P = c + np.column_stack([e[:, 0] * rx, e[:, 1] * ry, rz * np.sqrt(np.clip(1 - .92 * u ** 2, 0, 1))])
        P[:, :2] -= e * .06 * u[:, None]
        nn = unit(np.column_stack([e * (.35 + 1.1 * u[:, None] ** 3), 1.05 - 1.0 * u ** 3]))
        k = 3                                                                                      # 每丛三根针
        Pn, Nn = np.repeat(P, k, 0), np.repeat(nn, k, 0)
        D = unit(Nn + r.normal(0, .52, (n * k, 3)))
        L = np.repeat(r.uniform(.13, .20, n), k) * (.8 + .3 * rad)
        S_ = unit(np.cross(D, r.normal(0, 1, (n * k, 3)))) * .023 * (.8 + .4 * rad)
        V = np.stack([Pn - S_, Pn + S_, Pn + D * L[:, None]], 1).reshape(-1, 3)
        top = np.repeat(np.repeat(np.clip(.25 + .75 * nn[:, 2] - .25 * u, 0, 1), k), 3)
        col_ = mix(mix(G_PINE[0], G_PINE[1], np.clip(top * 1.5, 0, 1)), G_PINE[2], np.clip(top * 1.6 - .75, 0, 1))
        col_ = col_ * np.repeat(np.repeat(r.normal(1, .10, n), k), 3)[:, None] * np.tile([.72, .72, 1.22], n * k)[:, None]
        a.paint(K.Piece(V, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n * k)], None, np.zeros((3 * n * k, 2))), col_, "plant", nrm=np.repeat(unit(Nn + [0, 0, .5]), 3, 0), sway=np.tile([.004, .004, .012], n * k), occ=.4)
        got.append((c, rx, ry, rz, yaw))
    if prop is not None:                                                                            # 撑着老枝的木拐
        x, y, zt, zb = prop
        for dx in (-.16, .16):
            a.tube([(b[0] + x + dx * 1.7, b[1] + y, zb), (b[0] + x + dx * .15, b[1] + y, zt)], .032, "#8C7358", "wood", 6)
        a.tube([(b[0] + x - .20, b[1] + y, zt - .02), (b[0] + x + .20, b[1] + y, zt - .02)], .036, "#8C7358", "wood", 6)
        tie(a, (b[0] + x, b[1] + y, zt), (1, 0, 0), .07, .08, "#5A4A3A")
    PINES.append(dict(base=b, trunk=T_, pads=got))
    x, y = b[:2]
    col(x - r0, x + r0, y - r0, y + r0, b[2] - .2, b[2] + 2.0)


def plum(a, base, h=2.6, pal=("#E0617F", "#D24A6C", "#EE8FA2"), lean=(.35, -.2), n=200, bark="#6E5648", seed=1):
    """老梅：粗短扭曲的干，枝先横着折再直直往上蹿，花贴着枝开。"""
    r, b = np.random.default_rng(seed), A3(*base)
    k = h / 2.6
    T_ = branch(a, b + np.array([(0, 0, -.1), (.10, .05, .35), (-.05 + lean[0] * .5, lean[1] * .4, .75), (.12 + lean[0], lean[1], 1.15)]) * k, .13 * k, .075 * k, bark, 7, .16, .03)
    tw = []
    for i in range(7):
        q = T_[int(len(T_) * (.38 + .60 * i / 6)) if i < 6 else -1]
        t = i * 2.4 + r.uniform(-.3, .3)
        d = A3(cos(t), sin(t), 0)
        L = r.uniform(.55, .95) * k
        A_ = [q, q + d * L * .5 + (0, 0, .16 * k), q + d * L + (0, 0, r.uniform(.25, .60) * k)]
        B_ = branch(a, A_, .050 * k, .024 * k, bark, 5, .22, .025)
        tw.append(B_)
        for j in range(4):
            s_ = B_[int(len(B_) * (.35 + .2 * j)) if j < 3 else -1]
            e = d * r.uniform(-.1, .5) + A3(*r.normal(0, .35, 2), 1.0)
            C_ = [s_, s_ + unit(e) * r.uniform(.35, .75) * k]
            C_ = np.array([C_[0], (C_[0] + C_[1]) / 2 + A3(*r.normal(0, .03, 3)), C_[1]])
            a.paint(K.tube(C_, [.014 * k, .009 * k, .003], 3, caps=False), np.tile(K.srgb("#7A6A50"), (9, 1)), "bark", smooth=True)
            tw.append(resample(C_, .05, False))
    Q = np.concatenate([q[1:] for q in tw])
    Q = Q[r.integers(0, len(Q), n)] + r.normal(0, .022, (n, 3))
    t = np.arange(5) * TAU / 5
    d = unit(r.normal(0, 1, (n, 3)) + [0, 0, .4])
    x = unit(np.cross(d, r.normal(0, 1, (n, 3))))
    y = np.cross(d, x)
    R_ = r.uniform(.024, .043, n) * (k ** .5)
    V = (Q[:, None] + d[:, None] * .014 + (x[:, None] * np.cos(t)[None, :, None] + y[:, None] * np.sin(t)[None, :, None]) * R_[:, None, None]).reshape(-1, 3)
    F = [tuple(range(5 * i, 5 * i + 5)) for i in range(n)]
    c = np.repeat(shades_of(r, pal, n), 5, 0) * np.tile([1.08, 1.0, .86, .92, 1.04], n)[:, None]
    a.paint(K.Piece(V, F, None, np.zeros((5 * n, 2))), c, "plant", smooth=True, nrm=np.repeat(unit(d * [1, 1, .4] + [0, 0, .5]), 5, 0), sway=.008, occ=.3)
    col(b[0] - .14, b[0] + .14, b[1] - .14, b[1] + .14, b[2] - .1, b[2] + 1.4)


def maple(a, base, h=2.8, n=300, pal=("#C9492F", "#DB6A35", "#B53A2C", "#E08A3E"), seed=2, lean=(0, 0)):
    """红叶枫：细干分两三枝，叶片平平地铺成几层。"""
    r, b = np.random.default_rng(seed), A3(*base)
    k, tips = h / 2.8, []
    for i in range(3):
        t = i * 2.1 + .5
        e = A3(cos(t) * .55 + lean[0], sin(t) * .45 + lean[1], 0) * k
        Q = branch(a, [b + (0, 0, -.1), b + e * .22 + (0, 0, .7 * k), b + e * .75 + (0, 0, 1.45 * k), b + e * 1.5 + (0, 0, 2.15 * k)], .060 * k, .016, "#7A6A5C", 5, .36, .03)
        for j in range(4):
            q = Q[int(len(Q) * (.42 + .17 * j)) if j < 3 else -1]
            t2 = t + (j - 1.5) * 1.1 + r.normal(0, .3)
            c = q + A3(cos(t2) * .62, sin(t2) * .55, .22) * k * r.uniform(.8, 1.1)
            a.paint(K.tube(np.array([q, (q + c) / 2 + (0, 0, .06), c]), [.014, .010, .004], 3, caps=False), np.tile(K.srgb("#7A6A5C"), (9, 1)), "bark", smooth=True)
            tips.append(c)
    tips = np.array(tips)
    m = r.integers(0, len(tips), n)
    P = tips[m] + np.column_stack([r.normal(0, .27 * k, (n, 2)), r.normal(0, .060 * k, n)])
    t, L = r.uniform(0, TAU, n), r.uniform(.085, .135, n) * k ** .5
    up = unit(np.column_stack([r.normal(0, .30, (n, 2)), np.ones(n)]))
    X_ = unit(np.cross(up, np.column_stack([np.cos(t), np.sin(t), 0 * t])))
    Y_ = np.cross(up, X_)
    pts = np.array([(0, -.15), (.72, .42), (0, 1.15), (-.72, .42)])                               # 远看是一片片菱叶，密密地铺成层
    V = (P[:, None] + (X_[:, None] * pts[None, :, :1] + Y_[:, None] * pts[None, :, 1:]) * L[:, None, None] - UP * (np.abs(pts[:, 0]) * .30)[None, :, None] * L[:, None, None]).reshape(-1, 3)
    c = np.repeat(shades_of(r, pal, n, .10), 4, 0) * np.tile([.85, 1.0, 1.12, 1.0], n)[:, None]
    a.paint(K.Piece(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], None, np.zeros((4 * n, 2))), c, "plant", nrm=np.repeat(unit(np.column_stack([(P - b)[:, :2], np.zeros(n)]) * .8 + up * .55), 4, 0), sway=.022, occ=.3)
    col(b[0] - .1, b[0] + .1, b[1] - .1, b[1] + .1, b[2] - .1, b[2] + 1.4)


def clipped(a, x, y, z, rx, ry, h, pal=("#5E7D3C", "#6F9045", "#4F6D36"), n=None, flower=None):
    """修成圆丘的杜鹃：底子一个鼓包，表面贴一层小叶。"""
    r = a.rng
    puff(a, (x, y, z), (rx, ry, h), pal[1], 10, 2, .05, "moss", under=False, k0=.62)
    n = n or int(14 + 22 * rx * ry)
    u = 1 - (np.arange(n) + .5) / n
    t = np.arange(n) * 2.39996 + r.uniform(0, 6)
    d = np.column_stack([np.sqrt(1 - u * u) * np.cos(t), np.sqrt(1 - u * u) * np.sin(t), u])
    P = A3(x, y, z) + d * A3(rx, ry, h) * r.uniform(.97, 1.03, (n, 1))
    c = mix(shades_of(r, pal, n), K.srgb(pal[1]) * 1.25, .7 * u)
    if flower:
        m = r.random(n) < .16
        c[m] = shades_of(r, flower, int(m.sum()))
    leaves(a, P - d * .02, d * .55 + r.normal(0, .55, (n, 3)) + [0, 0, .25], r.uniform(.07, .12, n), r.uniform(.045, .07, n), c, nrm=d + [0, 0, .45], sway=.004)
    MOUND.append((x, y, z, rx, ry, h))


MOUND = []


def camellia(a, x, y, z, s_=1.0, fl=("#C93A45", "#D9505A"), n=124):
    """山茶：直立的灌木，厚亮的深绿叶，红花黄蕊，落了几朵在地上。"""
    r = a.rng
    for i in range(3):
        t = i * 2.1
        branch(a, [(x, y, z - .05), (x + .10 * cos(t), y + .10 * sin(t), z + .5 * s_), (x + .22 * cos(t) * s_, y + .22 * sin(t) * s_, z + 1.15 * s_)], .035 * s_, .014, "#8B7A66", 5, .4, .02)
    C_ = [(0, 0, 1.12, .52), (.24, .10, .78, .46), (-.24, -.08, .84, .46), (.02, -.22, .55, .40)]
    for cx, cy, cz, q in C_:
        puff(a, (x + cx * s_, y + cy * s_, z + cz * s_), (q * .70 * s_, q * .70 * s_, q * .66 * s_), "#48693A", 8, 2, .1, "moss", k0=.5)
    m = r.integers(0, 4, n)
    c = np.array([(x + q[0] * s_, y + q[1] * s_, z + q[2] * s_) for q in C_])[m]
    q = np.array([w[3] * s_ for w in C_])[m][:, None]
    d = unit(r.normal(0, 1, (n, 3)) + [0, 0, .25])
    leaves(a, c + d * q * r.uniform(.72, .95, (n, 1)), d + r.normal(0, .45, (n, 3)), r.uniform(.10, .15, n) * s_, r.uniform(.055, .08, n) * s_, mix(shades_of(r, ("#3F6236", "#4F7540", "#365630"), n), "#8DB06A", .55 * np.clip(d[:, 2], 0, 1)), nrm=d + [0, 0, .5], sway=.008, fold=.12)
    for i in range(7):                                                                                  # 花
        if i < 5:
            j = int(r.integers(0, 4))
            dd = unit(r.normal(0, 1, 3) + [0, -.3, .25])
            p = A3(x + C_[j][0] * s_, y + C_[j][1] * s_, z + C_[j][2] * s_) + dd * C_[j][3] * s_ * .98
        else:
            dd = unit(A3(r.normal(0, .2), r.normal(0, .2), 1))
            p = A3(x + r.uniform(-.7, .7), y + r.uniform(-.7, .7), z + .04)
        Rf = K.frame(dd, (.2, .3, 1)) @ np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
        fs = r.uniform(.040, .052)
        q_ = K.lathe([(.30 * fs, .05 * fs), (1.15 * fs, .85 * fs), (.40 * fs, .45 * fs)], 6, r, .06).turn(Rf)
        a.paint(q_.move(*p), np.tile(shades_of(r, fl, 1), (18, 1)) * np.repeat([.78, 1.12, .8], 6)[:, None], "plant", nrm=np.tile(unit(dd + [0, 0, .3]), (18, 1)), occ=.3)
        a.paint(K.lathe([(.36 * fs, .45 * fs), (.01, 1.02 * fs)], 5).turn(Rf).move(*p), np.tile(K.srgb("#F0CB57"), (10, 1)), "plant", nrm=np.tile(dd, (10, 1)), occ=.2)
    MOUND.append((x, y, z + .95 * s_, .52 * s_, .50 * s_, .62 * s_))


def nandina(a, x, y, z, s_=1.0, stems=4):
    """南天：直杆丛生，羽叶一层层，叶色带红，顶上垂着红果。"""
    r = a.rng
    P, D, C = [], [], []
    for i in range(stems):
        t = i * 2.4
        e = A3(cos(t), sin(t), 0)
        h = r.uniform(.75, 1.25) * s_
        q0, q1 = A3(x, y, z) + e * .06, A3(x, y, z + h) + e * (.10 + .16 * r.random()) * s_
        a.paint(K.tube(np.array([q0, q1]), [.012, .008], 4, caps=False), np.tile(K.srgb("#8B7355"), (8, 1)), "bark", smooth=True)
        for j in range(3):
            q = q0 + (q1 - q0) * (.52 + .24 * j)
            for k in range(3):
                b = r.uniform(0, TAU)
                d = unit(A3(cos(b), sin(b), .28))
                for g in (.10, .20):
                    for w in SIDES:
                        P.append(q + d * g * s_)
                        D.append(d * .55 + w * np.cross(d, UP) * .8 + (0, 0, -.12))
                        C.append(["#7E9A4E", "#94A855", "#B5643E", "#6A8A48", "#C2553B"][int(r.integers(5))])
        if i < 3:                                                                                         # 果穗
            for g in range(8):
                c = q1 + A3(r.normal(0, .035), r.normal(0, .035), .05 - g * .017) + e * .06
                a.paint(K.lathe([(.021, -.010), (.021, .010), (.002, .022)], 3).move(*c), np.tile(K.srgb("#CF3B2E") * r.normal(1, .1), (9, 1)), "plant", smooth=True, occ=.2)
    n = len(P)
    leaves(a, np.array(P), np.array(D), r.uniform(.075, .115, n) * s_, r.uniform(.030, .044, n) * s_, np.array([K.srgb(c) for c in C]) * r.normal(1, .06, (n, 1)), nrm=np.array(D) * [1, 1, 0] + r.normal(0, .2, (n, 3)) + [0, 0, .4], sway=.018)


def ferns(a, pts, s0=.42, pal=("#6F9444", "#87AB52", "#5C8039")):
    """蕨：每丛七八片羽叶，弧形垂下，两排小叶。"""
    r = a.rng
    V, F, C, N, SW = [], [], [], [], []
    for x, y, z, s_ in pts:
        m = 6
        for i in range(m):
            t = i * TAU / m + r.uniform(-.3, .3)
            e, L = A3(cos(t), sin(t), 0), s0 * s_ * r.uniform(.75, 1.15)
            sd = A3(-sin(t), cos(t), 0)
            c = K.srgb(pal[int(r.integers(3))]) * r.normal(1, .06)
            q = np.linspace(0, 1, 6)
            mid = A3(x, y, z) + np.outer(L * q, e) + np.outer(L * (.95 * q - .95 * q ** 2.2), UP)
            for j in range(1, 6):
                w = L * .26 * (1 - (j - 1) / 5.4)
                for g in SIDES:
                    b = len(V)
                    V += [mid[j - 1], mid[j], (mid[j - 1] + mid[j]) / 2 + sd * g * w + e * w * .45 - UP * w * .18]
                    F.append((b, b + 1, b + 2))
                    C += [c * .78, c * .92, c * 1.15]
                    N += [unit(UP + e * .3)] * 3
                    SW += [.004 * j, .004 * j, .005 * j]
    a.paint(K.Piece(np.array(V), F, None, np.zeros((len(V), 2))), np.array(C), "plant", nrm=np.array(N), sway=np.array(SW), occ=.4)


def tufts(a, pts, L=.20, pal=("#4F6E3A", "#64853F", "#7B9A4A"), n=9):
    """龙须草、麦冬：石头脚边一小撮一小撮的细叶。"""
    r = a.rng
    m = len(pts)
    P = np.repeat(np.asarray(pts, float)[:, :3], n, 0) + np.column_stack([r.normal(0, .035, (m * n, 2)), np.zeros(m * n)])
    D = np.column_stack([r.normal(0, .62, (m * n, 2)), np.ones(m * n)])
    leaves(a, P - [0, 0, .02], D, r.uniform(.6, 1.2, m * n) * L * np.repeat(np.asarray(pts)[:, 3], n), .016, shades_of(r, pal, m * n), nrm=D * [.4, .4, 1], sway=.02, fold=.25)


def grove(a):
    """东北角一小片孟宗竹：青绿的竹竿带白粉节，梢头弯下来，遮住东侧。"""
    r = a.rng
    pts = [(22.7, -1.0), (21.9, -1.7), (22.9, -2.5), (22.2, -3.6), (22.95, -4.6), (22.3, -5.3), (20.6, -.75), (19.2, -.45)]
    for x, y in pts:
        z, h = Z(x, y), r.uniform(4.6, 6.4)
        t = r.uniform(0, TAU)
        e = A3(-abs(cos(t)), sin(t) * .6, 0) * r.uniform(.7, 1.3)
        q = np.linspace(0, 1, 8)
        P = A3(x, y, z - .1) + np.outer(q * h, UP) + np.outer(q ** 2.6 * h * .16, e) - np.outer(q ** 5 * h * .05, UP)
        kk = np.repeat(np.where(np.arange(8) % 2, 1.08, .88), 6)[:, None]
        a.paint(K.tube(P, np.linspace(.050, .010, 8), 6, caps=False), mix("#6F8F4A", "#A3AE5E", np.full(48, r.random() * .6)) * kk, "wood", smooth=True, sway=np.repeat(q ** 2 * .10, 6), occ=.5)
        col(x - .06, x + .06, y - .06, y + .06, z, z + 2)
        m = 15                                                                                   # 每节伸出一根细枝，枝头一簇五片叶
        s_ = np.linspace(.36, 1.0, m)
        b = np.stack([np.interp(s_, q, P[:, k]) for k in range(3)], 1)
        t = np.arange(m) * 2.6 + r.uniform(0, 6)
        d = np.column_stack([np.cos(t), np.sin(t), np.full(m, .45)])
        L = (.62 - .34 * s_) * r.uniform(.8, 1.2, m)
        leaves(a, b, d, L, .012, np.tile(K.srgb("#8C9A58"), (m, 1)), sway=.04 + .05 * s_)
        o = np.repeat(b + unit(d) * L[:, None] * .92, 5, 0) + r.normal(0, .07, (m * 5, 3))
        g = np.repeat(d * [1, 1, 0], 5, 0) + r.normal(0, .65, (m * 5, 3)) + [0, 0, -.55]
        leaves(a, o, g, r.uniform(.22, .34, m * 5), r.uniform(.038, .056, m * 5), shades_of(r, ("#7F9F4E", "#97B35A", "#6A8C45"), m * 5), nrm=g * .6 + [0, 0, .75], sway=.06, fold=.1)


def Z(x, y):
    """这一点的地面高：先取真正的网格，落在洞里再按高度函数算。"""
    g = ground_z(x, y)
    if g is not None:
        return g
    h = h_up if y > yA(x) else h_mid if y > yB(x) else h_low
    return float(h(np.array([x]), np.array([y]))[0] + lift(fields()(np.array([x]), np.array([y])))[0])


def plants(coll, others):
    a = Asm("GARDEN_plants", 21)
    r = a.rng
    # 三棵松：乳白汤边的老松探到水面上；上台一棵挂雪吊的高松；湖边一棵往水上斜出去的矮松
    pine(a, (14.05, -10.45, Z(14.05, -10.45)), [(0, 0, -.2), (.10, .05, .5), (-.35, -.10, 1.25), (-1.05, -.55, 1.80), (-1.45, -.70, 2.45), (-1.20, -.45, 3.15)],
         [(-3.55, -1.75, 1.95, .80, .52), (-2.55, -1.75, 2.30, .85, .60), (-2.35, -.35, 2.65, .72, .72), (-.35, -1.25, 2.55, .74, .66), (-1.75, -1.25, 3.05, .72, .84), (-.45, .15, 2.95, .66, .80), (-1.25, -.45, 3.60, .74, 1.0), (.75, .15, 1.85, .72, .36), (.35, -.85, 1.55, .60, .34)], .20, prop=(-2.55, -1.35, Z(14.05, -10.45) + 1.93, -1.25))
    pine(a, (18.1, -5.0, Z(18.1, -5.0)), [(0, 0, -.2), (-.10, .08, .7), (.18, -.06, 1.6), (-.06, .06, 2.6), (.08, 0, 3.7), (.02, 0, 4.35)],
         [(1.45, -.35, 1.60, .82, .30), (-1.40, .30, 1.80, .85, .36), (.15, -1.35, 2.05, .78, .42), (.30, 1.25, 2.20, .74, .46), (-1.10, -.65, 2.65, .72, .56), (1.10, .45, 2.85, .70, .62), (-.35, .85, 3.35, .60, .74), (.55, -.70, 3.55, .58, .80), (-.45, -.20, 4.05, .54, .90), (.05, .05, 4.60, .56, 1.0)], .19)
    pine(a, (-15.4, -24.3, Z(-15.4, -24.3)), [(0, 0, -.2), (.25, -.10, .45), (.95, -.45, 1.05), (1.55, -.95, 1.35), (2.25, -1.55, 1.85)],
         [(3.05, -2.05, 1.95, .80, 1.0), (2.05, -.70, 2.15, .78, .78), (1.15, -1.55, 1.75, .74, .60), (.35, .55, 1.65, .82, .36), (-.75, -.35, 1.25, .76, .22), (1.35, .15, 2.45, .64, .72), (2.65, -1.35, 2.55, .60, .92)], .20, prop=(2.05, -1.30, Z(-15.4, -24.3) + 1.60, -2.75))
    plum(a, (7.95, -6.35, Z(7.95, -6.35)), 2.75, seed=4, lean=(-.35, -.35), n=350)
    plum(a, (-11.85, -23.6, Z(-11.85, -23.6)), 2.5, ("#FBF4EA", "#F6E9E0", "#FFFFFF"), seed=8, lean=(.4, .1), bark="#74604F", n=310)
    maple(a, (-.75, -7.05, Z(-.75, -7.05)), 2.8, 500, seed=5, lean=(-.15, -.40))
    maple(a, (10.9, -20.1, Z(10.9, -20.1)), 2.3, 320, seed=6, lean=(-.2, -.25))
    for x, y, s_, f in ((2.95, -1.75, .95, ("#C93A45", "#D9505A")), (21.9, -6.3, 1.15, ("#C93A45", "#D9505A")), (-19.6, -16.4, 1.05, ("#E9A6B0", "#F2C3C6")), (-22.2, -4.2, 1.1, ("#C93A45", "#D9505A"))):
        camellia(a, x, y, Z(x, y), s_, f)
    for x, y, s_ in ((-12.35, -2.35, 1.0), (-17.7, -14.2, .95), (6.75, -10.75, .85), (-7.75, -24.9, .8)):
        nandina(a, x, y, Z(x, y), s_)
    for x, y, rx, ry, h in ((12.7, -7.45, .85, .62, .52), (14.1, -7.25, .55, .50, .38), (19.8, -7.35, .95, .65, .55), (9.35, -7.35, .60, .48, .36), (-.15, -1.15, .62, .50, .40), (-10.7, -1.15, .70, .55, .45), (1.75, -6.1, .72, .55, .42),
                            (12.6, -19.6, .95, .62, .52), (18.4, -19.95, 1.05, .70, .60), (22.2, -20.6, .85, .65, .50), (-16.9, -19.55, 1.0, .62, .55), (-20.9, -19.9, .90, .70, .55), (-2.45, -19.65, .78, .46, .40), (2.75, -19.60, .62, .44, .34),
                            (8.75, -25.1, .72, .60, .42), (14.2, -25.2, .85, .62, .48), (-20.6, -25.6, .82, .62, .48), (-21.9, -14.6, .95, .75, .60), (-5.9, -19.9, .52, .42, .32), (-6.1, -18.30, .50, .34, .30), (-2.15, -18.62, .62, .34, .34), (2.35, -18.50, .48, .32, .28), (15.6, -23.7, .60, .5, .36)):
        clipped(a, x, y, Z(x, y) - .05, rx, ry, h, flower=("#D9718C", "#E58FA5") if x in (12.6, -.15) else None)
    fp = [(-7.05, -8.55, 1.1), (-4.0, -7.75, .8), (.55, -8.55, 1.0), (-8.9, -8.6, 1.0), (-11.5, -8.9, 1.1), (3.3, -7.6, .9), (6.9, -9.0, .9), (8.6, -9.2, .8), (15.2, -9.7, .9), (-11.4, -18.9, 1.0), (-9.9, -18.9, .9), (-6.9, -19.2, 1.0), (5.6, -18.9, .9), (-4.1, -19.35, .9), (.55, -19.3, .8), (9.4, -18.8, .9),
          (13.9, -11.9, .8), (-11.6, -3.3, .9), (-10.7, -16.2, .8), (-8.0, -23.8, .8)]
    ferns(a, [(x, y, Z(x, y) - .02, q) for x, y, q in fp])
    tp = [(x + r.normal(0, .55), y + r.normal(0, .45), r.uniform(.8, 1.4)) for x, y in [(q["c"][0], q["c"][1]) for q in PUT if q["size"][0] > .8] for _ in range(2)]
    D = fields()
    tp = [(x, y, Z(x, y), q) for x, y, q in tp if D(np.array([x]), np.array([y]))[0] > .05 and abs(x) < 23.6 and -26.6 < y < 0]
    tufts(a, tp[:42])
    grove(a)
    return a.close(coll, occ=.6, others=others)


# ============================================================================ 小景与用具
def yukimi(a, x, y, z, s_=1.0, yaw=0.0):
    """雪见灯笼：三只弯脚托着六角火袋，头上一顶宽宽的伞。"""
    r = a.rng
    C = K.srgb("#A3A39A") * r.normal(1, .04)
    def part(prof, n=6, sm=False, moss=.3, ph=0.0):
        p = K.lathe([(q * s_, h * s_) for q, h in prof], n, r, .008).turn(0, 0, ph)
        N = area_normals(p.V, p.F) if sm else None
        a.paint(p, rockpaint(a, p.V + [x, y, 0], area_normals(p.V, p.F), C, None, moss, 5), "rock", smooth=sm, nrm=N, occ=.8)
    with a.at((x, y, z), yaw=yaw):
        for i in range(3):
            t = i * TAU / 3 + pi / 6
            e = A3(cos(t), sin(t), 0)
            P = [e * .15 + (0, 0, .46), e * .27 + (0, 0, .40), e * .33 + (0, 0, .24), e * .29 + (0, 0, .08), e * .34 + (0, 0, -.06)]
            p = K.tube(np.array(P) * s_, np.array([.075, .080, .068, .055, .070]) * s_, 5, r, .04)
            a.paint(p, rockpaint(a, p.V, area_normals(p.V, p.F), C, None, .25, 9), "rock", smooth=True, occ=.8)
        part([(.20, .42), (.31, .45), (.33, .50), (.31, .54), (.01, .54)])
        part([(.19, .54), (.19, .57), (.01, .57)], ph=0)
        for i in range(6):                                                                              # 火袋：六根角柱夹着窗纸
            t = i * TAU / 6
            e, t2 = A3(cos(t), sin(t), 0), t + TAU / 6
            e2 = A3(cos(t2), sin(t2), 0)
            a.paint(T.box(-.022 * s_, .022 * s_, -.022 * s_, .022 * s_, .55 * s_, .78 * s_, "bt").turn(0, 0, t).move(*(e * .175 * s_)), np.tile(C * .95, (8, 1)), "rock", occ=.6)
            P = [e * .165 * s_ + (0, 0, .57 * s_), e2 * .165 * s_ + (0, 0, .57 * s_), e2 * .165 * s_ + (0, 0, .76 * s_), e * .165 * s_ + (0, 0, .76 * s_)]
            a.put(K.Piece(np.array(P), [(0, 1, 2, 3)]).box_uv(r), "lamp", "#FBEBC4", 0, occ=.2)
        part([(.19, .76), (.50, .745), (.555, .775), (.53, .82), (.34, .885), (.16, .955), (.09, .975)], 6, True, .55)
        part([(.08, .965), (.105, .985), (.085, 1.01), (.075, 1.03), (.095, 1.08), (.055, 1.14), (.005, 1.17)], 8, True, .2)
    col(x - .34 * s_, x + .34 * s_, y - .34 * s_, y + .34 * s_, z - .1, z + 1.1 * s_)
    MARKS.append(("lantern", (x, y, z + .66 * s_), 0, {}))
    CAPS.append(("yukimi", (x, y, z), s_, yaw))


CAPS = []


def andon(a, x, y, z, yaw=0.0, mark=True):
    """路边的矮行灯：木框糊纸，顶上一片斜板。"""
    with a.at((x, y, z), yaw=yaw):
        a.b(-.085, .085, -.085, .085, -.05, .10, TIMD)
        for q in (-.075, .075):
            for w in (-.075, .075):
                a.b(q - .012, q + .012, w - .012, w + .012, .10, .44, TIM, "wood", "bt")
        for i in range(4):
            with a.at(yaw=i * pi / 2):
                a.put(K.Piece([(-.07, -.070, .11), (.07, -.070, .11), (.07, -.070, .42), (-.07, -.070, .42)], [(0, 1, 2, 3)]).box_uv(a.rng), "lamp", "#F9EAC6", 0, occ=.2)
                a.b(-.07, .07, -.080, -.070, .255, .268, TIM, "wood", "lr")
        a.B(-.115, .115, -.115, .115, .44, .47, TIMD, b=.008)
    CAPS.append(("andon", (x, y, z + .47), 1, yaw))
    if mark:
        MARKS.append(("lantern", (x, y, z + .28), 0, {}))


def lanterns(coll, others):
    a = Asm("LANTERNS", 31)
    for x, y, s_, yaw in ((12.45, -10.25, 1.05, .2), (-4.55, -16.95, .92, .5), (-9.7, -2.3, 1.0, 0), (8.95, -6.55, .95, .3), (-7.75, -23.0, .95, .1), (9.3, -23.9, 1.05, .4)):
        yukimi(a, x, y, Z(x, y) - .03, s_, yaw)
    for i, (x, y, yaw) in enumerate(((4.0, -4.6, .1), (6.25, -10.4, 0), (3.4, -16.3, .3), (-12.7, -17.75, .2), (8.7, -20.4, -.2), (-7.7, -20.1, 0), (14.5, -15.3, .1), (6.35, -5.4, 0), (-.9, -18.3, 0))):
        andon(a, x, y, Z(x, y) - .02, yaw)
    return a.close(coll, occ=.45, others=others)


def plaque(a, x, y, z, cell, yaw=0.0, h=1.05):
    """汤名立牌：一根带皮的木桩、一块厚板，头上小披檐。"""
    with a.at((x, y, z), yaw=yaw):
        a.tube([(0, .03, -.1), (.004, .03, h * .6), (0, .03, h + .30)], [.045, .040, .038], "#8C6F56", "wood", 8)
        a.B(-.115, .115, -.035, .005, h - .42, h + .20, "#C9A678", b=.010, j=.03)
        a.cell(cell, [(-.10, -.0365, h - .405), (.10, -.0365, h - .405), (.10, -.0365, h + .185), (-.10, -.0365, h + .185)], occ=.15)
        for e in SIDES:
            a.bar((0, -.02, h + .325), (e * .19, -.02, h + .245), .17, .022, TIMD, up=(0, 0, 1))
    col(x - .1, x + .1, y - .1, y + .1, z - .1, z + h + .3)
    CAPS.append(("plaque", (x, y, z + h + .33), 1, yaw))


def spout(a, p0, p1, r=.034, z_to=0.0, post=None, box=False, stand=True):
    """出水的竹管（或木樋）：p0 根，p1 口。MARK_spout 给落下的起点。"""
    p0, p1 = A3(*p0), A3(*p1)
    d = unit(p1 - p0)
    if box:
        a.beam(p0, p1, .16, .035, "#9A7A5C", up=(0, 0, 1))
        s_ = unit(np.cross(d, UP))
        for e in SIDES:
            a.beam(p0 + s_ * e * .085 + UP * .045, p1 + s_ * e * .085 + UP * .045, .025, .12, "#8E6F52", up=(0, 0, 1))
        a.put(T.box(0, float(np.linalg.norm(p1 - p0)), -.07, .07, .018, .040, "bfklr").turn(K.frame(d)).move(*p0), "paint", "#A9CFCC", 0, occ=.3)
    else:
        bamboo(a, p0, p1, r, BAMG, 7, .34)
        a.put(K.tube(np.array([p1 - d * .02, p1 + d * .003]), [r * .82, r * .80], 7), "paint", "#6A5A40", 0, smooth=True)
    if stand:
        q = p0 + (p1 - p0) * .35
        zb = (post if post is not None else q[2] - .6)
        for e in (-.05, .05):
            s_ = unit(np.cross(d, UP)) * e * 1.4
            bamboo(a, (q + s_)[:2].tolist() + [zb], q + s_ + UP * .10, .014, BAMB, 5)
        tie(a, q, unit(np.cross(d, UP)), r * 1.15, .10)
    MARKS.append(("spout", tuple(p1 + d * .02 - UP * r * .4), math.atan2(d[0], -d[1]), dict(to=round(float(z_to), 3), r=float(r))))


def bridge(a):
    """小木桥：两根弯梁、一块块桥板、低低的圆木栏，柱头包铜。"""
    x0, x1, cy, w, rise = -10.95, -7.85, -21.52, 1.25, .30
    zz = lambda x: ZL + .10 + rise * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)
    xs = np.linspace(x0, x1, 9)
    for e in SIDES:
        P = np.array([(x, cy + e * w * .40, zz(x) - .10) for x in xs])
        a.put(PG.loft(PG.along(P, UP, PG.rrect(.12, .16, .012)), wear=.6, rng=a.rng), "wood", TIMD, .03)
    n = 17
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        s_ = (zz(x + .05) - zz(x - .05)) / .1
        q = a.rng.normal(0, .012, 2)
        with a.at((x, cy, zz(x) + .0), R=K.rot(0, -math.atan(s_), 0)):
            a.B(-.085, .085, -w / 2 + q[0], w / 2 + q[1], -.045, a.rng.normal(0, .002), ["#9C7C60", "#A98A6C", "#8F7158"][i % 3], b=.009, j=.06)
    for e in SIDES:
        y = cy + e * (w / 2 - .06)
        for x in (x0 + .12, (x0 + x1) / 2, x1 - .12):
            a.beam((x, y, zz(x) - .1), (x, y, zz(x) + .58), .085, .085, "#8C5A44", up=(0, -1, 0))
            a.turn([(.052, 0), (.060, .02), (.045, .05), (.058, .085), (.04, .125), (.003, .15)], x, y, zz(x) + .58, "#5E7F76", "metal", 8)
        for h, r in ((.48, .030), (.24, .020)):
            a.tube([(x, y, zz(x) + h) for x in np.linspace(x0 + .05, x1 - .05, 7)], r, "#9A6650", "wood", 6)
        col(x0, x1, y - .05, y + .05, ZL, ZL + .95)
    walk(*[[(p, cy - w / 2, zz(p)), (q, cy - w / 2, zz(q)), (q, cy + w / 2, zz(q)), (p, cy + w / 2, zz(p))] for p, q in zip(xs[:-1], xs[1:])])
    CAPS.append(("bridge", (x0, x1, cy, w, rise), 1, 0))


def fence(a):
    """建仁寺垣：竖着的半边竹一片挨一片，三道押缘夹住，棕绳打结，顶上扣一根玉缘。东西两侧，逐台跌下来。"""
    r = a.rng
    for s_ in SIDES:
        x = s_ * 23.62
        for y0, y1, z, h in ((.45, -7.75, ZU, 1.85), (-8.35, -14.9, ZM, 1.80), (-15.0, -17.6, ZM, 1.35)):
            n = int((y0 - y1) / .148)
            ys = np.linspace(y0, y1, n + 1)
            zz = np.array([Z(x * .995, max(min(q, .3), -26)) for q in np.linspace(y0, y1, 7)])
            zb = np.interp(-ys, -np.linspace(y0, y1, 7), zz)
            V, F, C = [], [], []
            top = float(np.median(zb)) + h
            for i in range(n):
                a0, a1 = ys[i] - .001, ys[i + 1] + .001
                m, b = (a0 + a1) / 2, len(V)
                c = mix("#C0A970", "#8F9A5E", r.random() * .55) * r.normal(1, .08)
                t = top + r.normal(0, .010) - .02
                for zq, k in ((zb[i] - .05, .66), (t, 1.04)):
                    V += [(x, a0, zq), (x - s_ * .040, m, zq), (x, a1, zq)]
                    C += [c * k * .80, c * k * 1.08, c * k * .80]
                F += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
            V = np.array(V)
            g = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
            if g[0] * -s_ < 0:
                F = [f[::-1] for f in F]
            a.paint(K.Piece(V, F, None, np.array([(V[i][2], V[i][1]) for f in F for i in f])), np.array(C), "wood", occ=.4)
            b_ = [(x + s_ * .004, y0, zb[0] - .05), (x + s_ * .004, y1, zb[-1] - .05), (x + s_ * .004, y1, top), (x + s_ * .004, y0, top)]
            a.put(K.Piece(b_ if s_ < 0 else b_[::-1], [(0, 1, 2, 3)], None, np.array([(0, 0), (0, 3), (1.8, 3), (1.8, 0)]) if s_ < 0 else np.array([(1.8, 0), (1.8, 3), (0, 3), (0, 0)])), "wood", "#9A8A5E", 0, occ=.4)
            for q in (.30, .62, .90):                                                          # 押缘
                zq = float(np.median(zb)) + h * q
                bamboo(a, (x - s_ * .062, y0, zq), (x - s_ * .062, y1, zq), .026, BAMB, 4, 2.4)
                for y in np.arange(y0 - .6, y1, -1.55):
                    a.put(K.tube(np.array([(x - s_ * .062, y - .022, zq), (x - s_ * .062, y + .022, zq)]), [.036, .036], 4, caps=False), "straw", ROPE, .05, smooth=True)
            bamboo(a, (x, y0 + .05, top), (x, y1 - .05, top), .046, BAMB, 6, 3.4)
            for y in np.arange(y0, y1 - .1, -(y0 - y1) / max(2, round((y0 - y1) / 2.1))):
                a.tube([(x + s_ * .06, y, float(np.median(zb)) - .2), (x + s_ * .06, y, top + .02)], .05, "#6E5642", "wood", 5)
            col(x - .08, x + .10, y1, y0, z - .2, top)
            CAPS.append(("fence", (x, y0, y1, top), 1, 0))


def terrace_deck(a):
    """东端的檜木平台：浴槽、两只陶缸、浴衣架、木桶。"""
    r = a.rng
    x0, x1, y0, y1 = PLAT
    z = ZM + .30
    n = int((y1 - y0) / .172)
    e = np.linspace(y0, y1, n + 1)
    tx0, tx1, ty0, ty1 = TUB[0] - .09, TUB[1] + .09, TUB[2] - .09, TUB[3] + .09
    for i, (p, q) in enumerate(zip(e[:-1], e[1:])):
        c = ["#A58C72", "#967D65", "#B39A7E"][i % 3]
        cut_ = [(x0, x1)]
        if p < ty1 - .02 and q > ty0 + .02:
            cut_ = [(x0, tx0), (tx1, x1)]
        for u, v in cut_:
            f = r.normal(0, .012, 2)
            a.b(u + (f[0] if u == x0 else 0), v + (f[1] if v == x1 else 0), p + .003, q - .003, z - .045, z + r.normal(0, .002), c, "wood", "b", j=.07)
    for x in (x0 + .05, x1 - .05):
        a.beam((x, y0 + .05, z - .13), (x, y1 - .05, z - .13), .10, .17, TIMD, segs=3)
    for y in (y0 + .05, y1 - .05):
        a.beam((x0 + .05, y, z - .13), (x1 - .05, y, z - .13), .10, .17, TIMD, segs=3)
    for x in np.linspace(x0 + .15, x1 - .15, 5):
        for y in (y0 + .1, y1 - .1):
            a.B(x - .06, x + .06, y - .06, y + .06, ZM - .15, z - .05, TIMD, b=.01)
    for i, (d, h) in enumerate(((.42, .15),)):                                                  # 上平台的石阶
        prism(a, r, arr2(x0 - .48, -15.9, x0 - .02, -15.92, x0 - .02, -14.75, x0 - .46, -14.72), ZM + .15, bevel=.03, floor=ZM - .1, wet=.3, deck=2)
    walk(*[level(*q, z) for q in ((x0, tx0, y0, y1), (tx1, x1, y0, y1), (tx0, tx1, y0, ty0), (tx0, tx1, ty1, y1))])
    # 檜木浴槽：厚板对接，角上露榫，口沿磨圆；里面一圈坐板
    X0_, X1_, Y0_, Y1_ = TUB
    zt, zb, t = WL["hinoki"] + .015, WL["hinoki"] - .50, .085
    HI = ["#D9B684", "#D2AD79", "#E0C093"]
    for i in range(4):
        za, zc = zb - .05 + (zt - zb + .05) * i / 4, zb - .05 + (zt - zb + .05) * (i + 1) / 4
        for y, s_ in ((Y0_ - t / 2, -1), (Y1_ + t / 2, 1)):
            a.B(X0_ - t - .05, X1_ + t + .05, y - t / 2, y + t / 2, za + .001, zc - .001, HI[(i + (s_ > 0)) % 3], b=.007 if i < 3 else .016, j=.04, occ=.6)
        for x, s_ in ((X0_ - t / 2, -1), (X1_ + t / 2, 1)):
            a.B(x - t / 2, x + t / 2, Y0_ - .001, Y1_ + .001, za + .001, zc - .001, HI[(i + 1 + (s_ > 0)) % 3], b=.007 if i < 3 else .016, j=.04, occ=.6)
    for i in range(11):
        u = X0_ + (X1_ - X0_) * i / 11
        a.b(u + .002, u + (X1_ - X0_) / 11 - .002, Y0_, Y1_, zb - .04, zb, "#BFA583", "wood", "b", j=.05, occ=.4)
    a.B(X0_, X1_, Y1_ - .42, Y1_, zb + .10, WL["hinoki"] - .38, "#C9AC84", b=.012, occ=.4)
    a.B(X0_, X1_, Y0_, Y0_ + .30, zb + .06, zb + .12, "#C4A67E", b=.012, occ=.4)
    for q in (.0,):                                                                             # 踏凳
        a.B(X0_ - .62, X0_ - .16, -14.2, -13.4, z + .17, z + .21, HINOKI, b=.010)
        for y in (-14.12, -13.48):
            a.B(X0_ - .58, X0_ - .20, y - .02, y + .02, z, z + .17, HINOKI, b=.006)
    walk(level(X0_ - .62, X0_ - .16, -14.2, -13.4, z + .21), level(X0_, X1_, Y0_, Y1_, zb), level(X0_, X1_, Y1_ - .42, Y1_, WL["hinoki"] - .38), level(X0_, X1_, Y0_, Y0_ + .30, zb + .12))
    for b in ((X0_ - t, X1_ + t, Y0_ - t, Y0_), (X0_ - t, X1_ + t, Y1_, Y1_ + t), (X0_ - t, X0_, Y0_, Y1_), (X1_, X1_ + t, Y0_, Y1_)):
        col(*b, z - .1, zt)
    spout(a, (17.9, -12.05, z + 1.02), (17.75, -12.92, z + .82), .036, WL["hinoki"], stand=False)
    for x in (17.72, 18.02):                                                                     # 出水口后面的小竹架
        bamboo(a, (x, -12.32, z), (x, -12.32, z + 1.16), .022, BAMG, 6)
    bamboo(a, (17.50, -12.32, z + .87), (18.24, -12.32, z + .87), .018, BAMB, 5)
    # 陶缸：一只青瓷流釉，一只信乐赭土
    for i, (cx, cy) in enumerate(TSUBO):
        h, zr = .98, WL["tsubo%d" % (i + 1)] + .012
        pr = [(.40, zr - h), (.56, zr - h * .82), (.69, zr - h * .45), (.70, zr - h * .22), (.645, zr - .05), (.660, zr - .012), (.640, zr), (.590, zr - .008), (.585, zr - .05), (.600, zr - .412), (.33, zr - .412), (.30, zr - h * .74), (.001, zr - h * .74)]          # 里面一圈坐台
        q = K.lathe(pr, 18, r, .004)
        V = q.V
        th = np.arctan2(V[:, 1], V[:, 0])
        drip = zr - h * (.36 + .13 * np.sin(th * 5 + i) + .07 * np.sin(th * 11 + 2))
        body, glaze = (("#7A5A44", "#6FA79C"), ("#B5714A", "#D9C9A4"))[i]
        c = mix(body, glaze, ss(-.06, .06, V[:, 2] - drip))
        c = c * (1 + .10 * nz(th * 2, V[:, 2] * 3, 1.4, 91 + i))[:, None]
        c[V[:, 2] > zr - .03] = K.srgb(glaze) * 1.12
        ins = np.repeat(np.arange(len(pr)) >= 8, 18)
        c[ins] = K.srgb(glaze) * .72
        q.V = V + [cx, cy, 0]
        a.paint(q, c, "paint", smooth=True, occ=.6)
        a.put(K.lathe([(.74, z + .002), (.84, z + .016), (.60, z + .016)], 18).move(cx, cy, 0), "paint", "#8FB4B0", 0, smooth=True, occ=.5)
        a_ = pi * .75 if i == 0 else pi * 1.02
        d = A3(cos(a_), sin(a_), 0)
        p = A3(cx, cy, zr + .40) - d * .92
        spout(a, p, A3(cx, cy, zr + .27) - d * .34, .026, WL["tsubo%d" % (i + 1)], stand=False)
        bamboo(a, (p[0] + d[0] * .12, p[1] + d[1] * .12, z), (p[0] + d[0] * .12, p[1] + d[1] * .12, zr + .56), .030, BAMG, 6)
        for k in range(12):                                                                       # 缸沿一圈挡住，缸里头是空的
            t_ = k * TAU / 12
            col(cx + .645 * cos(t_) - .045, cx + .645 * cos(t_) + .045, cy + .645 * sin(t_) - .175, cy + .645 * sin(t_) + .175, z - .1, zr, t_)
        o = lambda r_, z_: [(cx + r_ * cos(q), cy + r_ * sin(q), z_) for q in np.arange(12) * TAU / 12]
        walk(o(.31, zr - h * .74), *[[p0, p1, q1, q0] for p0, p1, q1, q0 in zip(o(.61, zr - .412), np.roll(o(.61, zr - .412), -1, 0), np.roll(o(.32, zr - .412), -1, 0), o(.32, zr - .412))])
        sx, sy = cx - 1.02, cy - .30 + .1 * i                                                      # 踩着进缸的小木墩
        a.B(sx - .20, sx + .20, sy - .24, sy + .24, z + .001, z + .30, ["#8E6E52", "#9A7A5C"][i], b=.018)
        walk(level(sx - .20, sx + .20, sy - .24, sy + .24, z + .30))
    # 浴衣架
    yy = -10.85
    for x in (15.9, 18.6):
        bamboo(a, (x, yy, z), (x, yy, z + 1.72), .032, BAMG, 7)
        bamboo(a, (x, yy - .30, z), (x, yy + .02, z + .9), .018, BAMB, 5)
        tie(a, (x, yy, z + 1.60), (1, 0, 0), .045, .08)
    bamboo(a, (15.55, yy, z + 1.60), (18.95, yy, z + 1.60), .026, BAMG, 7)
    yukata(a, 16.62, z + 1.60, yy, "wave", .92, "#B5523C")
    yukata(a, 17.95, z + 1.60, yy, "asa", .92, "#D8B25C")
    col(15.8, 18.7, yy - .08, yy + .08, z, z + 1.6)
    towel(a, 19.45, -10.80, z + .46, yaw=.1)
    a.B(19.05, 20.25, -11.0, -10.62, z + .42, z + .46, HINOKI, b=.01)                             # 放东西的矮架
    a.B(19.10, 20.20, -10.98, -10.64, z + .14, z + .17, HINOKI, b=.008)
    for x in (19.12, 20.18):
        a.B(x - .025, x + .025, -10.98, -10.64, z, z + .42, HINOKI, b=.008)
    for i, x in enumerate((19.35, 19.65, 19.95)):
        bucket(a, x, -10.81, z + .17, .115, .10, HI[i])
    R.bottle(a, 19.95, -10.85, z + .46, .030, .20, "#E9E4D6")
    col(19.05, 20.25, -11.0, -10.62, z, z + .6)
    bucket(a, 16.10, -12.45, z, .15, .15, HI[1], water=True)
    ladle(a, (16.13, -12.42, z + .20), (.75, .35, .30))
    bucket(a, 19.35, -15.35, z + .115, .125, .11, HI[2], tilt=(0, 1.42, .4))
    geta(a, 15.75, -15.9, z, -.35)
    geta(a, 16.10, -16.02, z, .15, "#8E6A4A", "#2F4766")
    for x, y in ((15.12, y0 + .12), (x1 - .1, y0 + .12), (18.9, y0 + .12)):                          # 南沿矮栏：只到膝盖
        a.beam((x, y, z - .1), (x, y, z + .50), .085, .085, TIM, up=(0, -1, 0))
    a.beam((15.12, y0 + .12, z + .47), (x1 - .1, y0 + .12, z + .47), .07, .06, TIM, segs=4)
    a.beam((15.12, y0 + .12, z + .22), (x1 - .1, y0 + .12, z + .22), .035, .06, TIM, segs=4)
    col(15.1, x1, y0 + .05, y0 + .18, z, z + .5)
    CAPS.append(("rail", (15.12, x1 - .1, y0 + .12, z + .50), 1, 0))
    MARKS.append(("guest", (15.75, -12.0, z), .8, dict(pose="idle")))
    MARKS.append(("lantern", (22.45, -10.75, z + 1.4), 0, {}))
    a.beam((22.45, -10.60, z), (22.45, -10.60, z + 1.85), .08, .08, TIM, up=(0, -1, 0))                 # 立灯
    a.beam((22.45, -10.52, z + 1.75), (22.45, -11.0, z + 1.75), .05, .06, TIM)
    chochin(a, 22.45, -10.88, z + 1.40, .13, .36, drop=.16)


def footbath(a):
    """足汤：石砌的浅槽，北边一条厚木长凳，毛毡、红伞、热毛巾。"""
    r = a.rng
    x0, y0, y1 = ASHI[0], ASHI[2] + .08, ASHI[2] + 1.22
    x1 = x0 + 5.35
    for i, (u, v) in enumerate(zip(np.linspace(x0, x1, 7)[:-1], np.linspace(x0, x1, 7)[1:])):         # 南北两沿的切石
        for ya, yb in ((y0, y0 + .24), (y1 - .24, y1)):
            P = arr2(u + .005, ya, v - .005, ya, v - .005, yb, u + .005, yb)
            prism(a, r, P, .30, bevel=.025, tilt=.003, floor=-.1, wet=.25, moss=.05, base=["#A3A39C", "#989D9C", "#ACA99F"][i % 3])
    for u in (x0, x1 - .22):
        prism(a, r, arr2(u, y0 + .24, u + .22, y0 + .24, u + .22, y1 - .24, u, y1 - .24), .295, bevel=.025, tilt=0, floor=-.1, wet=.25, base="#A0A09A")
    a.put(T.box(x0 + .1, x1 - .1, y0 + .1, y1 - .1, -.05, .028, "b"), "rock", "#9DB0A8", 0, occ=.3)
    yb = y1 + .02                                                                                      # 长凳
    for i in range(3):
        a.B(x0 + .05, x1 - .05, yb - .13 + i * .165, yb + .025 + i * .165, .425, .475, ["#C9A678", "#BD986B", "#D0AF83"][i], b=.012, j=.03)
    for x in np.linspace(x0 + .35, x1 - .35, 4):
        a.B(x - .05, x + .05, yb + .02, yb + .34, 0, .425, TIM, b=.012)
    for x, w_ in ((x0 + .95, .52), (x0 + 3.9, .52)):                                                     # 毛毡
        a.b(x - w_, x + w_, yb - .135, yb + .36, .475, .487, "#BE3F33", "cloth", "b", j=.02)
    towel(a, x0 + 2.35, yb + .12, .476)
    bucket(a, x0 + 2.85, yb + .14, .476, .11, .10)
    R.teapot(a, x0 + 1.70, yb + .14, .476, .9, "#4F6F62")
    R.cup(a, x0 + 1.92, yb + .06, .476)
    R.cup(a, x0 + 3.1, yb + .06, .476)
    spout(a, (x1 + .55, y0 + .55, .86), (x1 - .28, y0 + .60, .66), .032, WL["ashi"], post=0.0)
    col(x0, x1, y0, y0 + .24, -.1, .30)
    col(x0, x1, y1 - .24, yb - .13, -.1, .30)
    col(x0 + .05, x1 - .05, yb - .13, yb + .355, -.1, .478)
    col(x0, x0 + .2, y0, y1, -.1, .30)
    col(x1 - .2, x1, y0, y1, -.1, .30)
    walk(level(x0 + .18, x1 - .18, y0 + .2, y1 - .2, .028))
    geta(a, x0 + .55, yb + .62, .04, 2.9)
    parasol(a, x1 + .55, yb + .30, .04)
    plaque(a, x0 - .55, yb + .05, .03, "ashi", .25)


def parasol(a, x, y, z, R_=1.35, h=2.25):
    """野点伞：朱红的大纸伞，细骨、黑顶、白圈。"""
    n = 20
    t = np.arange(n) * TAU / n
    c0 = mix("#C4402F", "#B93728", (np.arange(n) % 2) * 1.0)
    pr = [(.05, h), (.45, h - .10), (.98, h - .30), (1.10, h - .355), (R_, h - .50)]
    V, C = [], []
    for i, (q, zz) in enumerate(pr):
        for j in range(n):
            V.append((q * cos(t[j]), q * sin(t[j]), zz - .018 * (j % 2) * (i > 0)))
            C.append([K.srgb("#2E2825"), c0[j], c0[j] * 1.04, K.srgb("#EFE3CB"), c0[j]][i])
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(4) for j in range(n)]
    F = [f[::-1] for f in F]
    with a.at((x, y, z), R=K.rot(.05, -.06, 0)):
        a.paint(K.Piece(np.array(V), F).box_uv(a.rng), np.array(C), "cloth", smooth=False, occ=.3)
        for j in range(0, n, 2):
            a.tube([(.05 * cos(t[j]), .05 * sin(t[j]), h - .03), (R_ * cos(t[j]), R_ * sin(t[j]), h - .525)], .008, "#8C6A46", "wood", 3, False)
            a.tube([(.04 * cos(t[j]), .04 * sin(t[j]), h - .62), (.72 * cos(t[j]), .72 * sin(t[j]), h - .235)], .006, "#8C6A46", "wood", 3, False)
        a.tube([(0, 0, -.1), (0, 0, h + .06)], .026, "#3E302A", "wood", 8)
        a.turn([(.05, 0), (.055, .05), (.03, .10), (.001, .11)], 0, 0, h, "#2E2825", "paint", 8)
        a.turn([(.22, 0), (.20, .10), (.05, .13), (.001, .13)], 0, 0, -.02, "#7E7F7A", "rock", 10, smooth=False)
    col(x - .15, x + .15, y - .15, y + .15, z, z + 2)
    CAPS.append(("parasol", (x, y, z + h), R_, 0))


def shishi(a, coll):
    """鹿威し：石手水钵、竹筧、两根竹桩夹着一截会翻的竹筒。竹筒单独成物体，原点在转轴，绕 X 转。"""
    r = a.rng
    cx, cy = -11.15, -2.75
    z = Z(cx, cy) - .03
    V = K.lathe([(.36, -.1), (.42, .10), (.40, .30), (.34, .34), (.26, .33), (.22, .22), (.001, .20)], 13, r, .05)
    V.V[:, 1] *= .86
    V.V = V.V + [cx, cy - .62, z]
    a.paint(V, rockpaint(a, V.V, area_normals(V.V, V.F), "#9A9D99", z + .27, .5, 3), "rock", smooth=True, nrm=area_normals(V.V, V.F), occ=.8)
    a.put(T.disc((cx, cy - .62, z + .285), .245, 13, "z", .21), "paint", "#7FB3AE", 0, occ=.2)
    piv = (cx, cy, z + .66)
    for e in SIDES:
        bamboo(a, (cx + e * .105, cy, z - .1), (cx + e * .105, cy, z + .84), .026, BAMG, 7, .3)
    a.tube([(cx - .16, cy, piv[2]), (cx + .16, cy, piv[2])], .010, "#6E5642", "wood", 6)
    bamboo(a, (cx - .15, cy, z + .80), (cx + .15, cy, z + .80), .013, BAMB, 5)
    spout(a, (cx - .06, cy + .98, z + 1.06), (cx, cy + .22, z + .96), .024, piv[2] + .12, stand=False)          # 竹筧从北边引过来
    bamboo(a, (cx - .055, cy + .86, z - .1), (cx - .055, cy + .86, z + 1.20), .034, BAMG, 7, .32)
    rock(a, r, (cx + .02, cy + .52, z - .06), (.34, .26, .27), .3, n=12, bevel=.10, fine=0, flat=.6, moss=.3)           # 竹筒尾巴敲的石头
    for i in range(9):
        t = i * .7
        rock(a, r, (cx + .55 * cos(t), cy - .60 + .50 * sin(t), z - .04), (.20, .16, .13), t, n=9, bevel=0, fine=0, moss=.4)
    col(cx - .45, cx + .45, cy - 1.0, cy + .2, z, z + .8)
    b = Asm("SHISHI_tube", 33)
    rest = .46                                                                                             # 平时：尾巴搭在石头上，口朝上接水
    with b.at((0, 0, 0), R=K.rot(-rest, 0, 0)):
        L0, L1, q = -.46, .56, .047                                                                          # 口在 −Y，尾在 +Y
        ts = np.array([L0 + .10, L0 + .115, -.20, -.185, -.17, .12, .135, .15, L1 - .02, L1])
        rs = np.array([q, q, q, q * 1.12, q, q, q * 1.12, q, q, q * .85])
        n = 10
        p = K.tube(np.column_stack([0 * ts, ts, 0 * ts]), rs, n, r, .01, caps=False)
        cc = np.repeat([1, 1, .96, .70, 1.12, .96, .70, 1.12, .95, .8], n)
        b.put(p, "wood", "#93A65E", .0, k=cc, smooth=True)
        t = np.arange(n) * TAU / n                                                                             # 斜切的筒口：上缘长、下缘短，看得见里壁
        s0 = K.tube(np.column_stack([0 * ts[:2], ts[:2], 0 * ts[:2]]), q, n).V[:n]
        lip = s0.copy()
        lip[:, 1] = L0 + .10 - .15 * (.5 - .5 * s0[:, 2] / q) + .06
        inn = lip * [.82, 1, .82]
        deep = inn.copy()
        deep[:, 1] = -.12
        W_ = np.concatenate([s0, lip, inn, deep, [[0, -.12, 0]]])
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(3) for j in range(n)] + [(3 * n + j, 3 * n + (j + 1) % n, 4 * n) for j in range(n)]
        F = [f[::-1] for f in F]
        b.put(K.Piece(W_, F).box_uv(r), "wood", "#C9B97E", 0, k=np.concatenate([np.full(n, .95), np.full(n, 1.05), np.full(n, .8), np.full(n, .35), [.3]]), smooth=False)
        b.put(T.disc((0, L1, 0), q * .85, n, "y").turn(0, 0, pi).move(0, 2 * L1, 0) if False else K.Piece([(q * .85 * cos(k), L1, q * .85 * sin(k)) for k in t[::-1]], [tuple(range(n))]).box_uv(), "wood", "#C2A878", 0)
        b.put(K.tube(np.array([(-.075, 0, 0), (.075, 0, 0)]), .013, 6), "wood", "#6E5642", 0, smooth=True)
    b.V = [v + A3(*piv) for v in b.V]
    ob = b.close(coll, occ=.12, at=piv)
    ob["rest"], ob["tip"], ob["axis"] = rest, 1.02, "x"


def rails(a):
    """下汤的木扶手。"""
    for (x0, y0, z0), (x1, y1, z1) in (((3.15, -12.95, ZM), (2.05, -12.85, -2.05)), ((-1.75, -21.85, ZL), (-1.72, -22.95, -3.55)), ((6.55, -14.15, ZM), (7.65, -14.0, -2.0))):
        for q in (0, 1):
            x, y, z = (x0, y0, z0) if q == 0 else (x1, y1, z1)
            a.tube([(x, y, z - .1), (x, y, z + .86 + (.12 if q else 0))], .042, "#9C7A5A", "wood", 8)
        a.tube([(x0, y0, z0 + .80), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 + .86), (x1, y1, z1 + .92)], .036, "#B08B66", "wood", 8)


def rest_bench(a):
    """下台湖边的歇脚处：竹床几、红毡、清酒，一把矮凳。"""
    x, y = 9.0, -22.3
    z = Z(x, y)
    with a.at((x, y, z), yaw=.35):
        for i in range(9):
            bamboo(a, (-.78, -.32 + i * .08, .40), (.78, -.32 + i * .08, .40), .038, BAMB, 5, .9)
        for u in (-.62, .62):
            a.B(u - .04, u + .04, -.34, .34, .30, .37, TIM, b=.01)
            for v in (-.28, .28):
                a.B(u - .035, u + .035, v - .035, v + .035, -.1, .31, TIM, b=.008)
        a.b(-.35, .72, -.34, .34, .437, .449, "#BE3F33", "cloth", "b", j=.02)
        a.B(-.72, -.40, -.18, .18, .44, .462, "#5E3E30", "paint", b=.008)
        R.bottle(a, -.60, .04, .462, .034, .20, "#3F6B5E")
        a.cell("sake", [(-.632, .004, .50), (-.568, .004, .50), (-.568, .004, .585), (-.632, .004, .585)], occ=.1)
        R.cup(a, -.48, -.08, .462, .028, .035, "#E9E4D6", "#F6F0DC")
        R.cup(a, -.50, .10, .462, .028, .035, "#E9E4D6", "#F6F0DC")
        towel(a, .55, .16, .449, .22, .15, 2, .3)
    MARKS.append(("guest", (x + .15, y + .02, z + .45), .35, dict(pose="sit", high=.45)))
    col(x - .78, x + .78, y - .37, y + .37, z, z + .44, .35)


def props(coll, others):
    a = Asm("GARDEN_props", 32)
    log = []
    for f in (fence, terrace_deck, footbath, bridge, rails, rest_bench):
        k = a.tris
        f(a)
        log.append("%s %d" % (f.__name__, a.tris - k))
    shishi(a, coll)
    r = a.rng
    for cell, x, y, yaw in (("iwa", -11.05, -15.55, .55), ("nyuto", 6.15, -15.35, -.25), ("hinoki", 14.75, -14.45, -.5), ("mugen", 5.75, -21.25, -.35)):
        plaque(a, x, y, Z(x, y) - .02, cell, yaw)
    # 出水：岩风吕东岸、乳汤北岸（木樋）、无边汤西北角
    spout(a, (3.35, -11.75, -.42), (2.25, -12.0, -.62), .042, WL["iwa"], post=ZM)
    spout(a, (9.55, -10.15, -.62), (9.65, -11.55, -.78), .05, WL["nyuto"], box=True, stand=False)
    for x in (9.42, 9.72):
        bamboo(a, (x, -10.55, ZM - .1), (x, -10.55, -.55), .028, BAMG, 6)
    spout(a, (-6.55, -21.75, -1.92), (-5.15, -22.65, -2.12), .042, WL["mugen"], post=ZL)
    # 岩风吕入口的挂汤石钵、池边的桶和毛巾
    for x, y, s_ in ((-11.55, -14.75, 1.0), (3.95, -11.6, .85), (6.35, -22.0, .85)):
        z = Z(x, y) - .04
        p = K.lathe([(.30 * s_, -.1), (.36 * s_, .16 * s_), (.34 * s_, .42 * s_), (.27 * s_, .43 * s_), (.23 * s_, .30 * s_), (.001, .28 * s_)], 12, r, .045)
        p.V = p.V + [x, y, z]
        a.paint(p, rockpaint(a, p.V, area_normals(p.V, p.F), "#9A9D98", z + .36 * s_, .3, 4), "rock", smooth=True, nrm=area_normals(p.V, p.F), occ=.8)
        a.put(T.disc((x, y, z + .375 * s_), .25 * s_, 12, "z"), "paint", "#8FC2BC", 0, occ=.2)
        ladle(a, (x - .10, y - .06, z + .47 * s_), (.8, .45, .12), .42)
        col(x - .25 * s_, x + .25 * s_, y - .25 * s_, y + .25 * s_, z, z + .375 * s_)
    for x, y, q in ((3.60, -14.15, 0), (3.88, -14.30, 0), (3.72, -14.22, .118), (13.3, -16.65, 0), (-7.05, -21.35, 0), (6.05, -16.0, 0)):
        bucket(a, x, y, Z(x, y) + .035 + q, .125, .11, [HINOKI, "#C49A68", "#D8B486"][int(r.integers(3))])
    prism(a, r, roundish(r, (4.1, -13.35), .34, .26, .3, 8), ZM + .34, bevel=.04, floor=ZM - .05, moss=.1, deck=2)                      # 平顶石上放着叠好的浴衣毛巾
    towel(a, 4.1, -13.35, ZM + .345, yaw=.5)
    geta(a, 3.45, -13.95, ZM + .05, 1.9)
    geta(a, -2.35, -21.35, ZL + .05, .3, "#8E6A4A", "#2F4766")
    geta(a, 6.05, -14.55, ZM + .05, -1.4)
    for x, y, s_ in ((-13.05, -.15, .9),):                                                                                       # 檐廊边靠着的雪铲和竹扫帚
        z = Z(x, y)
        bamboo(a, (x, y, z), (x - .10, y + .42, z + 1.45), .016, BAMB, 5)
        a.put(K.lathe([(.02, .34), (.06, .22), (.12, 0), (.001, .02)], 9, r, .12).turn(-.25, 0, 0).move(x, y - .02, z), "straw", "#A3824F", .05)
    print("   小景：" + "，".join(log), flush=True)
    return a.close(coll, occ=.6, others=others)


# ============================================================================ 雪猴
AN = K.load("m4_animals")


class Fur:
    """把 m4_animals 的毛束、身体外壳接到这里的装配器上。"""

    def __init__(self, a, M_, s_):
        self.a, self.M, self.s = a, M_, s_

    def put(self, V, F, c, W=None, N=None, occ=0.0, mask=0.0, uv=None, mat="fur", line=True):
        V = np.asarray(V, float)
        c = np.broadcast_to(np.asarray(c, float), (len(V), 3))
        N = None if N is None else np.asarray(N, float) @ self.M[0].T
        p = K.Piece(V * self.s @ self.M[0].T + self.M[1], F).box_uv(self.a.rng)
        base = np.maximum(K.to_lin(T.M.base["fur"]), 1e-4)
        T.Asm.put(self.a, p, "fur", "#FFFFFF", 0, k=c * (1 - .5 * np.broadcast_to(np.asarray(occ, float), (len(V),)))[:, None], smooth=True, nrm=N, occ=.45)


FURC = dict(back="#8F7D66", side="#A6937A", belly="#CBBDA4", tip="#C6B292", face="#B5685C", face2="#9A4E46", hand="#83574B")


def ape(a, J, at=(0, 0, 0), yaw=0.0, s_=1.0, tris=650, locks=50, seed=0, snow=False, cut=None, expr="calm"):
    """一只日本猕猴。J 关节：pel 骨盆、che 胸、hd 头心、look 头的（俯仰, 左右）、aL/aR 肩肘手、lL/lR 胯膝脚。局部朝 −Y。"""
    rng = np.random.default_rng(500 + seed)
    M_ = (K.rot(0, 0, yaw), A3(*at))
    sk = Fur(a, M_, s_)
    f = AN.Body()
    pel, che, hd = A3(*J["pel"]), A3(*J["che"]), A3(*J["hd"])
    f.ell(pel, (.150, .140, .130), "b", k=.08)
    f.ell((pel + che) / 2, (.150, .130, .150), "b", k=.08)
    f.ell(che, (.148, .112, .115), "b", k=.07)
    Rh = K.rot(J["look"][0], 0, J["look"][1])
    h = lambda x, y, z: hd + Rh @ A3(x, y, z)
    f.cone(che + (0, -.01, .06), h(0, .03, -.05), .098, .088, "b", k=.05)
    f.ell(h(0, .014, .016), (.106, .108, .102), "h", k=.04, R=Rh)
    for e in SIDES:
        f.ell(h(e * .076, -.034, -.040), (.050, .050, .062), "h", k=.035, R=Rh)
    limb_ = lambda P, r, k=.03: [f.cone(P[i], P[i + 1], r[i], r[i + 1], "l", k=k) for i in range(len(P) - 1)]
    for q in ("aL", "aR"):
        if J.get(q):
            limb_([A3(*v) for v in J[q]], (.058, .044, .027))
    for q in ("lL", "lR"):
        if J.get(q):
            limb_([A3(*v) for v in J[q]], (.082, .058, .032), .04)
    if cut is None:
        f.ell(pel + (0, .150, -.03), (.030, .036, .028), "b", k=.02)
    def coat(P, N):
        b = np.clip((P[:, 1] - pel[1]) * 5 + .5, 0, 1)
        front = ss(.02, -.09, P[:, 1] - (che[1] + pel[1]) / 2) * ss(.10, .04, np.abs(P[:, 0])) * (P[:, 2] < che[2] + .06)
        c = mix(mix(FURC["side"], FURC["back"], b), FURC["belly"], .85 * front)
        return K.to_lin(np.clip(c, 0, 1)) * AN.dapple(P, .10, 11, seed)
    lo, hi = f.bounds()
    if cut is not None:
        lo = np.maximum(lo, [-9, -9, cut])
    V, F, N = AN.shell(f, .019, tris, lo, hi, 4)
    g = .84 + .16 * ss(-.2, .7, N[:, 2])
    sk.put(V, F, coat(V, N) * g[:, None], N=N, occ=.10 * (N[:, 2] < -.2))
    # ---- 红脸：单独一层贴在头前，眼睛眯成两道弯
    fc = AN.Body()
    fc.ell(h(0, -.084, .004), (.062, .034, .064), "f", k=.02, R=Rh).ell(h(0, -.114, -.028), (.041, .040, .031), "f", k=.022, R=Rh).ell(h(0, -.104, .042), (.052, .018, .012), "f", k=.015, R=Rh)
    for e in SIDES:
        fc.ell(h(e * .030, -.098, -.004), (.024, .018, .022), "f", k=.014, R=Rh)
    V, F, N = AN.shell(fc, .010, 230, it=3)
    L = (V - hd) @ Rh
    c = mix(FURC["face"], "#D2A290", .75 * ss(-.004, -.030, L[:, 2]) * ss(.045, .020, np.abs(L[:, 0])))                # 嘴鼻一带浅
    c = mix(c, FURC["face2"], .70 * ss(.030, .012, np.hypot(np.abs(L[:, 0]) - .028, L[:, 2] - .016)) + .40 * ss(.040, .058, np.abs(L[:, 0])))      # 眼窝和边上深
    sk.put(V, F, K.to_lin(c), N=N)
    def stroke(P, r, col_, n=4):
        P = np.array([h(*q) for q in P])
        P = fc.snap(P, 4) + fc.grad(P) * r * .35
        t = K.tube(P, np.array([.45, 1, 1, .45])[:len(P)] * r, n, caps=False)
        sk.put(t.V, t.F, K.to_lin(col_))
    for e in SIDES:
        bow = .006 if expr == "calm" else -.004
        stroke([(e * .012, -.13, .014), (e * .021, -.13, .014 - bow), (e * .032, -.13, .014 - bow), (e * .042, -.12, .016)], .0042, "#3B211C")
        stroke([(e * .010, -.13, .030), (e * .022, -.13, .034), (e * .034, -.13, .033), (e * .044, -.12, .027)], .0036, "#B04C44", 3)
        stroke([(e * .006, -.15, -.016), (e * .009, -.15, -.014), (e * .0115, -.15, -.017)], .0032, "#5A2A24", 3)
        q = K.stone(rng, .026, .020, .040, n=1, corner=.6, rough=0, cuts=0, wear=0, skew=0)                      # 耳朵
        sk.put((q.V @ Rh.T) + h(e * .100, .012, .004), q.F, K.to_lin("#D98A78"))
    stroke([(-.022, -.15, -.034), (-.008, -.15, -.038), (.008, -.15, -.038), (.022, -.15, -.034)], .0032, "#6A2F2A", 3)
    for q, r_ in (("aL", 1), ("aR", 1), ("lL", 1.35), ("lR", 1.35)):                                              # 手脚
        if J.get(q):
            e_, w = A3(*J[q][1]), A3(*J[q][2])
            d = unit(w - e_) if q[0] == "a" else unit(A3(w[0] * .4, -1, -.12))
            if cut is not None and w[2] < cut + .04:
                continue
            Q = K.stone(rng, .078 * r_, .052, .032, n=1, corner=.55, rough=.02, cuts=0, wear=0, skew=0)
            sk.put(Q.V @ K.frame(d).T + w + d * .026 * r_, Q.F, K.to_lin(FURC["hand"]))
            for k in (-1, 0, 1):
                t = K.tube(np.array([w + d * .045 * r_ + np.cross(d, UP) * k * .016, w + d * .080 * r_ + np.cross(d, UP) * k * .021 - UP * .010]), [.010, .006], 4)
                sk.put(t.V, t.F, K.to_lin(FURC["hand"]) * 1.1)
    # ---- 毛束：脸周一圈往外炸，肩背、手臂、腰侧顺着往下披
    def keep(V):
        L = (V - hd) @ Rh
        near = (np.linalg.norm(L * [1, 1, 1.0], axis=1) < .15)
        face = near & (L[:, 1] < -.052)
        low = V[:, 2] < (cut + .05 if cut is not None else -.0)
        chest = (np.abs(V[:, 0]) < .115) & (V[:, 1] < (pel[1] + che[1]) / 2 - .02) & (V[:, 2] < che[2] + .02)
        return ~face & ~low & ~chest
    pts, _ = AN.scatter(rng, f, .024, lambda V: np.where(np.linalg.norm(V - hd, axis=1) < .15, .050, .092), keep, 2)
    rng.shuffle(pts)
    near = np.linalg.norm(pts - hd, axis=1) < .15
    pts = np.concatenate([pts[near][:int(locks * .50)], pts[~near][:locks - min(int(locks * .50), int(near.sum()))]])
    near = np.linalg.norm(pts - hd, axis=1) < .15
    L = (pts - hd) @ Rh
    flow = lambda p: (Rh @ A3((p - hd) @ Rh[:, 0] * 9, .55, .10 + ((p - hd) @ Rh[:, 2]) * 4)) if np.linalg.norm(p - hd) < .15 else A3((p[0] - pel[0]) * 1.2, .35, -1.0)
    ln_ = np.where(near, .078, .100)
    tip = lambda P, N: np.minimum(coat(P, N) * 1.16, 1)
    AN.locks(sk, rng, f, pts, ln_, np.where(near, .040, .052), flow, tip, "b", thick=.42, lift=.24, seg=1, bulk=.4)
    if snow:                                                                                                          # 头顶、肩上一点雪（单独的雪材质，晴天可以按材质藏掉）
        t = np.arange(8) * TAU / 8
        c0 = h(0, .012, .104)
        V = np.concatenate([np.stack([c0 + Rh @ A3(.062 * cos(q), .060 * sin(q), -.020 - .010 * (i % 2)) for i, q in enumerate(t)]), np.stack([c0 + Rh @ A3(.066 * cos(q), .063 * sin(q), .004) for q in t]), np.stack([c0 + Rh @ A3(.045 * cos(q), .043 * sin(q), .026) for q in t]), [c0 + Rh @ A3(0, .004, .034)]])
        F = [(o + j, o + (j + 1) % 8, o + 8 + (j + 1) % 8, o + 8 + j) for o in (0, 8) for j in range(8)] + [(16 + j, 16 + (j + 1) % 8, 24) for j in range(8)]
        V = V * s_ @ M_[0].T + M_[1]
        a.put(K.Piece(V, F).box_uv(), "snow", "#F2F6FA", 0, smooth=True, nrm=area_normals(V, F), occ=.2)


POSE = dict(
    sit=dict(pel=(0, .06, .13), che=(0, 0, .37), hd=(0, -.045, .555), look=(.10, 0), aL=((.125, -.02, .41), (.185, -.09, .26), (.115, -.215, .205)), aR=((-.125, -.02, .41), (-.185, -.09, .26), (-.115, -.215, .205)),
             lL=((.10, 0, .11), (.165, -.20, .215), (.130, -.225, .045)), lR=((-.10, 0, .11), (-.165, -.20, .215), (-.130, -.225, .045))),
    doze=dict(pel=(0, .06, .13), che=(0, -.03, .34), hd=(0, -.125, .475), look=(.55, .06), aL=((.120, -.05, .37), (.175, -.13, .24), (.060, -.215, .235)), aR=((-.120, -.05, .37), (-.175, -.13, .24), (-.030, -.235, .245)),
              lL=((.10, 0, .11), (.155, -.20, .20), (.110, -.225, .045)), lR=((-.10, 0, .11), (-.155, -.20, .20), (-.110, -.225, .045))),
    groom=dict(pel=(0, .06, .13), che=(0, -.02, .37), hd=(.01, -.085, .545), look=(.38, .10), aL=((.125, -.05, .41), (.155, -.21, .34), (.065, -.350, .375)), aR=((-.125, -.05, .41), (-.160, -.21, .31), (-.055, -.355, .320)),
               lL=((.10, 0, .11), (.195, -.19, .19), (.200, -.235, .045)), lR=((-.10, 0, .11), (-.195, -.19, .19), (-.200, -.235, .045))),
    soak=dict(pel=(0, .10, -.33), che=(0, .02, -.095), hd=(0, -.03, .095), look=(-.10, 0), aL=((.130, 0, -.055), (.205, -.10, -.075), (.115, -.215, -.015)), aR=((-.130, 0, -.055), (-.205, -.10, -.075), (-.115, -.215, -.015))),
    soak2=dict(pel=(0, .10, -.33), che=(0, .02, -.095), hd=(.012, -.035, .085), look=(.30, .28), aL=((.130, 0, -.055), (.200, -.09, -.10), (.150, -.20, -.10)), aR=((-.130, 0, -.055), (-.20, -.06, -.04), (-.085, -.14, .035))),
    hug=dict(pel=(0, .06, .13), che=(0, .01, .37), hd=(0, -.035, .56), look=(.32, -.10), aL=((.125, -.02, .41), (.195, -.13, .28), (.060, -.265, .235)), aR=((-.125, -.02, .41), (-.195, -.13, .28), (-.055, -.270, .200)),
             lL=((.10, 0, .11), (.175, -.20, .175), (.150, -.240, .045)), lR=((-.10, 0, .11), (-.175, -.20, .175), (-.150, -.240, .045))),
    kid=dict(pel=(0, .06, .13), che=(0, .0, .34), hd=(0, -.03, .56), look=(-.08, .25), aL=((.12, -.02, .38), (.17, -.12, .33), (.10, -.21, .38)), aR=((-.12, -.02, .38), (-.17, -.12, .30), (-.08, -.21, .33)),
             lL=((.10, 0, .11), (.17, -.17, .18), (.15, -.21, .05)), lR=((-.10, 0, .11), (-.17, -.17, .18), (-.15, -.21, .05))),
)


def monkeys(coll):
    """六只，原点在坐面或水线，朝 −Y，错开摆在庭院东边外头。"""
    row = lambda i: (28.0 + 1.6 * i, -10.0, 0.0)
    for i, (pose, kw) in enumerate((("soak", dict(snow=True, cut=-.36)), ("soak2", dict(cut=-.36)), ("groom", {}), ("doze", dict(expr="bliss")), ("sit", dict(snow=True)), ("hug", {}))):
        a = Asm("MONKEY_%d" % (i + 1), 60 + i)
        ape(a, POSE[pose], seed=i, **kw)
        if pose == "hug":                                                                                        # 怀里的小猴，露着脑袋往外看
            ape(a, POSE["kid"], at=(.0, -.115, .085), yaw=.15, s_=.52, tris=300, locks=16, seed=11)
        ob = a.close(coll, occ=.12)
        ob.location = row(i)
        ob["pose"] = pose


# ============================================================================ 雪
SN = "#F2F6FA"


def snow(a, V, F, k=None):
    V = np.asarray(V, float)
    N = area_normals(V, F)
    a.put(K.Piece(V, F, None, np.zeros((sum(map(len, F)), 2))), "snow", SN, 0, k=(.90 + .12 * np.clip(N[:, 2], -.3, 1)) if k is None else k, smooth=True, nrm=N, occ=.6)


def pillow(a, ring, T_, over=.03, droop=.03, top=None, inner=(.80, .46)):
    """一团贴着底下造型的厚雪。ring (n,3) 是雪边落在物体上的一圈点；往外鼓一点、边上垂一点，顶上圆圆的。"""
    P = np.asarray(ring, float)
    n = len(P)
    c = P.mean(0) if top is None else A3(*top)
    d = P - c
    d[:, 2] = 0
    e = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    r = a.rng
    T_ = np.broadcast_to(np.asarray(T_, float), (n,)) * r.uniform(.88, 1.12, n)
    V = [P + e * over * .3 - np.outer(droop * r.uniform(.5, 1.5, n), UP), P + e * over + np.outer(T_ * .42, UP)]
    for q in inner:
        h = P[:, 2] * q + c[2] * (1 - q)
        V.append(np.column_stack([c[:2] + d[:, :2] * q, h + T_ * (.94 if q > .7 else 1.04)]))
    V.append([c + UP * T_.mean() * 1.06])
    m = len(V) - 1
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [((m - 1) * n + j, (m - 1) * n + (j + 1) % n, m * n) for j in range(n)]
    snow(a, np.concatenate(V), F)


def bar_snow(a, P, w, T_, ends=True):
    """窄长的顶面（竹垣、栏杆、梁）：一条鼓起来的雪棱，厚薄起伏，偶尔断开。"""
    P = np.asarray(P, float)
    n = len(P)
    t = unit(np.gradient(P, axis=0))
    s_ = unit(np.cross(t, UP))
    k = 1 + .22 * nz(np.arange(n) * .7, P[:, 0] + P[:, 1], 1.0, 87)
    k[[0, -1]] *= .55
    sec = [(-1.0, -.10), (-1.12, .45), (-.55, .98), (.55, .98), (1.12, .45), (1.0, -.10)]
    V = np.concatenate([[P[i] + s_[i] * x * w / 2 + UP * z * T_ * k[i] for x, z in sec] for i in range(n)])
    F = [(i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1, (i + 1) * 6 + j) for i in range(n - 1) for j in range(5)] + ([(0, 1, 2, 3, 4, 5)[::-1], tuple((n - 1) * 6 + j for j in range(6))] if ends else [])
    g = np.cross(V[F[2][1]] - V[F[2][0]], V[F[2][2]] - V[F[2][0]])
    F = [f[::-1] for f in F] if g[2] < 0 else F
    snow(a, V, F)


def slope_snow(a, o, u, v, W, S, T_=.20, ridge=.10, x_in=.9, seed=0):
    """屋面积雪：整面起伏，檐口鼓出一道圆唇垂下来，两头山面也包住。"""
    o, u, v = A3(*o), unit(A3(*u)), unit(A3(*v))
    n = unit(np.cross(u, v))
    n = n if n[2] > 0 else -n
    nx, nq = max(3, int(W / x_in)), max(2, int(S / 1.05))
    xs = np.r_[-.015, -.055, .07, np.linspace(.30, W - .30, nx), W - .07, W + .055, W + .015]
    hx = np.r_[.0, .52, .93, np.ones(nx), .93, .52, .0]
    qs = np.r_[-.04, -.095, -.01, .16, np.linspace(.55, S * .985, nq), S]
    hq = np.r_[-.32, .38, .88, 1.0, np.ones(nq), 1 + ridge / T_]
    V = []
    for j, q in enumerate(qs):
        w = nz(xs * .55, np.full(len(xs), q * .7 + seed), 1.0, 88)
        h = T_ * np.minimum(hx, max(hq[j], 0) if hq[j] < 1 else 1) * (1 + .16 * w) + (T_ * hq[j] if hq[j] < 0 else 0) + (ridge if j == len(qs) - 1 else 0) * np.minimum(hx * 1.0, 1)
        g = q + (.035 * nz(xs * 1.6, xs * 0 + seed, 1.0, 89) if j < 3 else 0)
        dr = (.050 * (1 + 1.2 * nz(xs * 1.1, xs * 0 + seed + 3, 1.0, 90)))[:, None] * UP if j < 2 else 0
        V.append(o + xs[:, None] * u + np.outer(np.broadcast_to(g, (len(xs),)), v) + np.outer(h, n) - dr)
    V = np.concatenate(V)
    m = len(xs)
    F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(qs) - 1) for i in range(m - 1)]
    g = np.cross(V[F[len(F) // 2][1]] - V[F[len(F) // 2][0]], V[F[len(F) // 2][2]] - V[F[len(F) // 2][0]])
    snow(a, V, [f[::-1] for f in F] if g[2] < 0 else F)


def icicles(a, p0, p1, n, seed=0, L=(.10, .42)):
    """檐口的冰柱：几根一簇，中间长两边短。"""
    r = np.random.default_rng(900 + seed)
    p0, p1 = A3(*p0), A3(*p1)
    V, F, cc = [], [], []
    W_ = float(np.linalg.norm(p1 - p0))
    k = max(2, n // 6)
    cen = np.sort(r.uniform(.04, .96, k))
    for i in range(n):
        c = cen[int(r.integers(k))]
        x = np.clip(c + r.normal(0, .20 / W_), .01, .99)
        l_ = (L[0] + (L[1] - L[0]) * r.random() ** 1.6) * (1 - min(abs(x - c) * W_ / .5, .7))
        q = p0 + (p1 - p0) * x + A3(*r.normal(0, .012, 2), 0)
        w = .011 + .030 * l_
        b, t = len(V), r.uniform(0, 2)
        V += [q + A3(w * cos(t + j * TAU / 4), w * sin(t + j * TAU / 4), .03) for j in range(4)] + [q - UP * l_]
        F += [(b + (j + 1) % 4, b + j, b + 4) for j in range(4)]
        cc += [.98] * 4 + [.84]
    snow(a, V, F, np.array(cc))


def snow_houses(coll):
    a = Asm("SNOW_houses", 91)
    for key, T_ in (("house", .21), ("vent", .17)):
        d = ROOF[key]
        W, sl = d["x1"] - d["x0"], d["hy"] * math.hypot(1, d["tan"])
        for s_ in SIDES:
            o = (d["x0"] if s_ < 0 else d["x1"], d["yc"] + s_ * d["hy"], d["ze"] + .02)
            slope_snow(a, o, (-s_, 0, 0), (0, -s_, d["tan"]), W, sl, T_, .13, seed=s_ + (5 if key == "vent" else 0))
            icicles(a, (d["x0"] + .1, d["yc"] + s_ * (d["hy"] + .02), d["ze"] - .02), (d["x1"] - .1, d["yc"] + s_ * (d["hy"] + .02), d["ze"] - .02), 34 if key == "house" else 9, seed=int(s_ + 3 + 7 * (key == "vent")))
    tan, half, zr, top, bot = .36, 1.46, 3.00, .54, -6.62
    for e in SIDES:
        oy = bot if e > 0 else top
        slope_snow(a, (-15 + e * half, oy, zr - half * tan + .02), (0, 1 if e > 0 else -1, 0), (-e, 0, tan), top - bot, half * math.hypot(1, tan), .185, .10, seed=11 + e)
        icicles(a, (-15 + e * (half + .02), bot + .9, zr - half * tan - .02), (-15 + e * (half + .02), top - .1, zr - half * tan - .02), 20, seed=20 + e)
    cx, cy, h, ze, zt = GZ                                                                  # 东屋茅顶
    prof, ring = ROOF["gazebo"]["prof"], ROOF["gazebo"]["ring"]
    m, R_ = 6, []
    for t, dr, dz in ((0, .015, .02), (0, .070, .10), (.03, .0, .215), (.22, 0, .20), (.50, 0, .19), (.80, 0, .17), (.955, .02, .10)):
        r_, z = prof(t)
        q = ring(r_ + dr, z + dz, m, .012, .012)
        R_.append(q)
    n = m * 4
    V = np.concatenate(R_)
    snow(a, V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R_) - 1) for j in range(n)])
    pillow(a, [(cx + .15 * cos(t), cy + .15 * sin(t), zt + .24) for t in np.arange(8) * TAU / 8], .13, .03, .04)
    e = h + .74
    for i in range(4):
        c, d = [(-1, -1), (1, -1), (1, 1), (-1, 1)][i], [(1, -1), (1, 1), (-1, 1), (-1, -1)][i]
        icicles(a, (cx + c[0] * e * .85, cy + c[1] * e * .98, ze + .12) if i % 2 == 0 else (cx + c[0] * e * .98, cy + c[1] * e * .85, ze + .12), (cx + d[0] * e * .85, cy + d[1] * e * .98, ze + .12) if i % 2 == 0 else (cx + d[0] * e * .98, cy + d[1] * e * .85, ze + .12), 9, seed=30 + i, L=(.06, .24))
    return a.close(coll, occ=.5)


def tree_of(*names):
    """几件物体合成一棵求交树。"""
    V, F, n = [], [], 0
    for o in names:
        ob = bpy.data.objects[o]
        M_ = np.array(ob.matrix_world)
        co = X._raw(ob.data.vertices, "co", 3).astype(float) @ M_[:3, :3].T + M_[:3, 3]
        V.append(co)
        F += [tuple(int(v) + n for v in q.vertices) for q in ob.data.polygons]
        n += len(co)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), F)


POOLS = (IWA, NYUTO, MUGEN, YA, YB)


def snow_rocks(coll):
    """石头顶上的雪：从顶点往四周探，坡变陡、掉下去、或者挨到热汤就停。池边的石头只在背水的一侧留雪。"""
    a = Asm("SNOW_rocks", 92)
    T_ = tree_of("ROCKS", "GAZEBO")
    r = a.rng
    cnt = 0
    for q in PUT:
        sz = max(q["size"][:2])
        if q["top"] < q["gz"] + .12 or sz < .44 or q["size"][2] < .2:
            continue
        x, y = q["c"]
        pool = min(float(sdf(np.array([[x, y]]), P)[0]) for P in POOLS)
        if pool < -.25:
            continue                                                                          # 泡在汤里的卧石不积雪
        n = 11 if sz > .9 else 8
        cast = lambda px, py: T_.ray_cast((px, py, q["top"] + .6), (0, 0, -1), 6)
        c = cast(x, y)
        if c[0] is None or c[0].z < q["top"] - .5 * q["size"][2]:
            continue
        near = pool < 1.1
        out, ok = [], True
        for t in (np.arange(n) + .5 * r.random()) * TAU / n:
            last, d = c[0], 0.0
            while d < sz * .85:
                d += .05
                px, py = x + d * cos(t), y + d * sin(t)
                h = cast(px, py)
                if h[0] is None or h[1].z < .50 or last.z - h[0].z > .075 or h[0].z - last.z > .16:
                    break
                if near and min(float(sdf(np.array([[px, py]]), P)[0]) for P in POOLS) < .17 + .10 * r.random():
                    break
                last = h[0]
            out.append([last.x, last.y, last.z, max(d - .05, 0)])
        out = np.array(out)
        rad = out[:, 3]
        if rad.mean() < .12:
            continue
        rs = np.minimum((np.roll(rad, 1) + 2 * rad + np.roll(rad, -1)) / 4, rad + .04)
        t = np.arctan2(out[:, 1] - y, out[:, 0] - x)
        P = []
        for i in range(n):
            tt = math.atan2(out[i, 1] - y, out[i, 0] - x) if rad[i] > .02 else i * TAU / n
            px, py = x + max(rs[i], .05) * cos(tt), y + max(rs[i], .05) * sin(tt)
            h = cast(px, py)
            P.append((px, py, min(h[0].z, out[i, 2] + .02) if h[0] is not None and abs(h[0].z - out[i, 2]) < .12 else out[i, 2]))
        P = np.array(P)
        cc = P.mean(0)
        h = cast(cc[0], cc[1])
        cc[2] = max(cc[2], h[0].z if h[0] is not None else cc[2])
        ang = np.argsort(np.arctan2(P[:, 1] - cc[1], P[:, 0] - cc[0]))
        pillow(a, P[ang], float(np.clip(.055 + .10 * rad.mean() * 1.6, .06, .17)) * (.8 if near else 1.0), .028, .022, top=cc, inner=(.78, .42) if sz > .9 else (.70,))
        cnt += 1
    print("   石上雪 %d 块" % cnt, flush=True)
    return a.close(coll, occ=.4)


def snow_field():
    """雪被到哪里为止：池沿化开一圈，石阶、房子、平台、白砂不盖。值为到这些边的距离。"""
    boxes = [HOUSE, PORCH, (CORR[0] - .12, CORR[1] + .12, CORR[2], 1.4), PLAT, (ASHI[0] - .04, ASHI[1] + .04, ASHI[2] + .04, ASHI[3] + .62)] + [(q[0] - .10, q[1] + .10, q[2], q[3] + .04) for q in (S1, S2, S3)]

    def fn(Q):
        d = sdf(Q, SAND) - .03
        for P, w in ((IWA, .95), (NYUTO, .85), (MUGEN, 1.0), (YA, .45), (YB, .42)):
            d = np.minimum(d, sdf(Q, P) - w - .12 * nz(Q[:, 0], Q[:, 1], .9, 93))
        for b in boxes:
            d = np.minimum(d, sdf(Q, rect(*b)) - .02)
        d = np.minimum(d, line_dist(Q, LA[(LA[:, 0] > -11.9) & (LA[:, 0] < 4.6)]) - .26)          # 这一段没有石垣，是乱石坡：雪收在石头后面
        return np.minimum(d, sdf(Q, rect(-11.9, -8.0, -28, -26.45)) - .05 * nz(Q[:, 0], Q[:, 1], .9, 96))          # 小溪落湖的缺口
    return Field(fn).blur(3)


def snow_blanket(a):
    """贴着地的整床雪：顶点和约束线都取自地面网格，厚度量在真正的地面上。苔地 6–14 厘米，路上薄薄一层、铺石露着头，飞石一线踩得凹下去；边缘收圆、埋进地里。"""
    r, D, E = np.random.default_rng(930), fields(), snow_field()
    st = np.array(STEP)
    drop = dict(up=[LA], mid=[LB], low=[arr2(X0, Y0, X1, Y0)])                                    # 往下跌的那一边：雪在墙头收圆
    side = [arr2(X0, Y0, X0, Y1), arr2(X1, Y0, X1, Y1)]

    def step_near(Q):
        k = np.full(len(Q), 9.0)
        for i in range(0, len(st), 40):
            s_ = st[i:i + 40]
            k = np.minimum(k, (np.hypot(Q[:, None, 0] - s_[None, :, 0], Q[:, None, 1] - s_[None, :, 1]) / s_[None, :, 2]).min(1))
        return k
    lines = E.contour(.0, .30, .8) + E.contour(.07, .32, .8) + E.contour(.20, .42, 1.0) + E.contour(.45, .70, 1.4) + D.contour(-.10, .60, 1.2) + D.contour(.50, .80, 1.6)
    for key, (outer, h) in terraces().items():
        g = GM[key]
        edge = lambda Q: np.min([line_dist(Q, P) for P in drop[key] + side], 0)
        P0 = g["V"][:, :2]
        pts = [P0[(E(*P0.T) > .10) & (sdf(P0, outer) < -.05)]]
        lo, hi = outer.min(0), outer.max(0)
        q = jitter_grid(r, lo[0], hi[0], lo[1], hi[1], .92, .25)                                    # 路上另加密一点，薄雪才有深浅
        pts.append(q[(D(*q.T) < -.16) & (E(*q.T) > .25) & (sdf(q, outer) < -.2)])
        for m, k in ((5, 1.15), (6, 2.0)):                                                          # 飞石四周各绕两圈点
            t = np.arange(m) * TAU / m
            q = (st[:, None, :2] + st[:, None, 2:3] * k * np.stack([np.cos(t), np.sin(t)], 1)[None]).reshape(-1, 2)
            pts.append(q[(E(*q.T) > .08) & (sdf(q, outer) < -.08) & ((step_near(q) > k * .97) if k > 1.5 else True)])
        keep = []
        seen = set()
        for p in np.concatenate(pts[::-1]):                                                         # 离得太近的点去掉，三角片才匀
            c = (int(p[0] // .17), int(p[1] // .17))
            if not any((c[0] + i, c[1] + j) in seen for i in (0,) for j in (0,)):
                seen.add(c)
                keep.append(p)
        ln_ = list(g["lines"])
        for P in drop[key] + side:                                                                  # 墙头内侧 0.13、0.32 米各一道
            for o in (.13, .32):
                P_ = resample(P, .6, False)
                n = unit(np.gradient(P_, axis=0))
                n = np.stack([-n[:, 1], n[:, 0]], 1)
                P_ = P_ + n * o * (1 if sdf((P_ + n * .5)[len(P_) // 2][None], outer)[0] < sdf((P_ - n * .5)[len(P_) // 2][None], outer)[0] else -1)
                ln_ += runs(P_, (sdf(P_, outer) < -.10) & (E(*P_.T) > .04), False)
        for P, c in lines:
            ln_ += runs(P, sdf(P, outer) < -.03, c)
        for p, q in zip(outer, np.roll(outer, -1, 0)):
            t = np.linspace(0, 1, 41)
            c = p + (q - p) * t[:, None]
            e = E(*c.T)
            i = np.nonzero((e[:-1] > 0) != (e[1:] > 0))[0]
            keep += list(p + (q - p) * (t[i] + (t[i + 1] - t[i]) * e[i] / (e[i] - e[i + 1]))[:, None]) + [p + (q - p) * k for k in (1 / 3, 2 / 3) if np.linalg.norm(q - p) > .9 and (e > 0).any()]
        P2, tris, tags = cdt({"T": outer}, ln_, keep)
        tris = bake2([t for t, q in zip(tris, tags) if q], P2)
        cen, ev = P2[np.array(tris)].mean(1), E(*P2.T)
        tris = [t for t, e in zip(tris, E(*cen.T)) if e > .002 and min(ev[list(t)]) > -.045]
        u = np.unique(np.array(tris))
        re = np.full(len(P2), -1)
        re[u] = np.arange(len(u))
        Q, F = P2[u], [tuple(int(re[i]) for i in t) for t in tris]
        x, y = Q.T
        d, e, w = D(x, y), E(x, y), edge(Q)
        t_ = BVHTree.FromPolygons(g["V"].tolist(), g["tris"])                                       # 只量自己这一级台地，别爬到上一级的墙头去
        base = []
        for p in Q:
            c = t_.ray_cast((*p, 3), (0, 0, -1), 12)[0] or t_.find_nearest((*p, float(h(*p))))[0]
            base.append(c.z)
        base = np.array(base)
        m = ss(-.10, .50, d) * ss(1.0, 2.2, step_near(Q))
        deep = np.clip(.100 + .050 * nz(x, y, .7, 94) + .016 * ss(.6, 2.6, e), .062, .135)
        thin = np.clip(.017 + .022 * nz(x, y, 1.3, 95), .006, .030)
        T_ = (thin + (deep - thin) * m) * np.interp(e, [0, .07, .20, .45], [0, .46, .82, 1]) * np.interp(w, [0, .13, .32], [.42, .84, 1])
        z = base + T_ - .035 * (1 - ss(0, .07, e))
        V = np.column_stack([Q, z])
        cnt = {}
        for t in F:
            for i, j in zip(t, t[1:] + t[:1]):
                cnt[(i, j)] = 1
        rim = [(i, j) for i, j in cnt if (j, i) not in cnt and w[i] < .07 and w[j] < .07]            # 墙头：往外再翻一道边，收进石头里
        if rim:
            ids = sorted({i for q in rim for i in q})
            P = Q[ids]
            o = np.zeros_like(P)
            for L in drop[key] + side:
                hit = line_dist(P, L) < .07
                o[hit] += {1: arr2(0, -1)[0], 0: arr2(-1 if L[0, 0] < 0 else 1, 0)[0]}[int(abs(L[-1, 0] - L[0, 0]) > 1)]
            new = {i: len(V) + k for k, i in enumerate(ids)}
            V = np.vstack([V, np.column_stack([P + unit(o) * .055, base[ids] - .045])])
            F += [(j, i, new[i], new[j]) for i, j in rim]
        snow(a, V, F)


def snow_garden(coll):
    """贴着地的雪被，另有灌木、松盖、灯笼、竹垣、桥栏上的雪。"""
    a = Asm("SNOW_garden", 93)
    r = a.rng
    snow_blanket(a)
    log = [("雪被", a.tris)]
    for x, y, z, rx, ry, hh in MOUND:                                                               # 灌木
        t = np.arange(9) * TAU / 9 + r.uniform(0, 1)
        k = r.uniform(.66, .80, 9)
        pillow(a, np.column_stack([x + rx * k * np.cos(t), y + ry * k * np.sin(t), z + hh * np.sqrt(1 - k ** 2) + .01]), .085 + .05 * min(rx, 1), .03, .05, top=(x, y, z + hh))
    for p in PINES:                                                                                  # 松盖
        for c, rx, ry, rz, yaw in p["pads"]:
            t = np.arange(9) * TAU / 9 + yaw
            k = r.uniform(.70, .92, 9)
            pillow(a, np.column_stack([c[0] + rx * k * np.cos(t), c[1] + ry * k * np.sin(t), c[2] + rz * (.55 + .4 * np.sqrt(1 - .9 * k ** 2))]), .10 + .04 * rx, .03, .05, top=c + A3(0, 0, rz * .98), inner=(.68,))
        T_ = p["trunk"]                                                                              # 横着的老干上一道雪
        for i in range(1, len(T_) - 1):
            d = unit(T_[i + 1] - T_[i - 1])
            if d[2] < .72 and i + 1 < len(T_):
                w = .17 * (1 - .6 * i / len(T_))
                bar_snow(a, [T_[i] + UP * w * .55, (T_[i] + T_[i + 1]) / 2 + UP * w * .55, T_[i + 1] + UP * w * .5], w * 1.1, .055, False)
    log.append(("草木", a.tris))
    for kind, q, s_, yaw in CAPS:
        if kind == "yukimi":
            x, y, z = q
            t = np.arange(12) * TAU / 12 + yaw
            k = np.where(np.arange(12) % 2 == 0, .585, .530) * s_
            pillow(a, np.column_stack([x + k * np.cos(t), y + k * np.sin(t), np.full(12, z + .81 * s_)]), .135 * s_, .015, .03, top=(x, y, z + .955 * s_), inner=(.74, .30))
            pillow(a, [(x + .075 * s_ * cos(j), y + .075 * s_ * sin(j), z + 1.12 * s_) for j in np.arange(6) * TAU / 6], .07 * s_, .015, .01, inner=(.6,))
        elif kind in ("andon", "plaque"):
            x, y, z = q
            w, dd = (.115, .115) if kind == "andon" else (.19, .10)
            c = np.array([(-1, -1), (0, -1.05), (1, -1), (1.05, 0), (1, 1), (0, 1.05), (-1, 1), (-1.05, 0)]) * [w, dd]
            c = c @ np.array([[cos(yaw), sin(yaw)], [-sin(yaw), cos(yaw)]])
            pillow(a, np.column_stack([x + c[:, 0], y + c[:, 1], np.full(8, z) - (.06 * (np.abs([-1, 0, 1, 1, 1, 0, -1, -1])) if kind == "plaque" else 0)]), .085, .018, .02, top=(x, y, z), inner=(.72,))
        elif kind == "parasol":
            x, y, z = q
            t = np.arange(14) * TAU / 14
            k = s_ * (.80 + .10 * np.sin(t * 3))
            pillow(a, np.column_stack([x + k * np.cos(t), y + k * np.sin(t), np.full(14, z - .345)]), .11, .03, .03, top=(x, y, z - .02), inner=(.70, .32))
        elif kind == "fence":
            x, y0, y1, z = q
            bar_snow(a, [(x, y, z + .03) for y in np.linspace(y0, y1, max(3, int((y0 - y1) / .75)))], .135, .125)
        elif kind == "rail":
            x0, x1, y, z = q
            bar_snow(a, [(x, y, z) for x in np.linspace(x0, x1, 9)], .085, .075)
        elif kind == "bridge":
            x0, x1, cy, w, rise = q
            zz = lambda x: ZL + .10 + rise * (1 - ((x - (x0 + x1) / 2) / ((x1 - x0) / 2)) ** 2)
            for e in SIDES:
                bar_snow(a, [(x, cy + e * (w / 2 - .06), zz(x) + .50) for x in np.linspace(x0 + .2, x1 - .2, 7)], .080, .070)
    sx0, sx1, sy0, sy1 = PORCH
    for x in (sx0 - .10, sx1 + .10):
        bar_snow(a, [(x, y, ZM + (F2 - ZM) * (y - sy0) / (sy1 - sy0) + .865) for y in np.linspace(sy0, sy1 - .3, 5)], .075, .06)
    log.append(("灯笼竹垣", a.tris))
    print("   雪：" + "，".join("%s %d" % (k, v - w) for (k, v), (_, w) in zip(log, [("", 0)] + log[:-1])), flush=True)
    return a.close(coll, occ=.5)


def yukitsuri(coll):
    """雪吊：树心立一根竹竿，从竿顶往每片松盖的边上拉草绳，像一把撑开的伞。"""
    a = Asm("WINTER_yukitsuri", 94)
    for p in PINES:
        pads = p["pads"]
        c = np.mean([q[0] for q in pads], 0)
        rad = max(np.linalg.norm(q[0][:2] - c[:2]) + q[1] for q in pads)
        zt = max(q[0][2] + q[3] for q in pads) + .9 + rad * .35
        b = p["base"]
        q0, q1 = A3(b[0], b[1], b[2]), A3(c[0] * .5 + b[0] * .5, c[1] * .5 + b[1] * .5, zt)
        bamboo(a, q0 + A3(.12, .10, 0), q1, .040, BAMG, 6, 1.1)
        for i in range(3):
            a.put(K.lathe([(.052, -.03), (.062, 0), (.052, .03)], 7).move(*(q1 - UP * (.10 + .07 * i))), "straw", "#B8965A", .05, smooth=True)
        a.put(K.lathe([(.05, -.05), (.085, .02), (.06, .12), (.012, .26), (.001, .27)], 8, a.rng, .06).move(*q1), "straw", "#C9A768", 0, smooth=True)           # 竿顶的草冠
        top = q1 - UP * .10
        done = []
        for t in np.arange(22) * TAU / 22:
            d = A3(cos(t), sin(t), 0)
            best = None
            for cc, rx, ry, rz, yaw in pads:                                                                                                       # 这个方向上最靠外的松盖边
                e = cc + d * min(rx, ry) * .92
                g = (e - q1)[:2] @ d[:2]
                off = abs(np.cross(np.r_[(e - q1)[:2], 0], d)[2])
                if off < .75 and (best is None or g > best[0]):
                    best = (g, e + UP * rz * .3)
            if best is None or best[0] < .35:
                continue
            m = (top + best[1]) / 2 - UP * .02 * np.linalg.norm(best[1] - top)
            a.put(K.tube(np.array([top, m, best[1]]), .0085, 3, caps=False), "straw", "#CDAE72", .06)
    return a.close(coll, occ=0)


# ============================================================================ 碰撞、可站面、标记
SOAK_IWA = [(-8.6, -10.5, .55), (-5.45, -9.5, .10), (.55, -10.4, -.35), (-9.0, -13.2, .75), (1.9, -12.2, -.60)]


def helpers(coll):
    n = [0]
    def box(x0, x1, y0, y1, z0, z1, yaw=0.0, name="b"):
        T.put_col(coll, name, n[0], (0, 0, 0), x0, x1, y0, y1, z0, z1)
        ob = coll.objects["COL_%s_%d" % (name, n[0])]
        ob.rotation_euler = (0, 0, yaw)
        n[0] += 1
    for x0, x1, y0, y1, z0, z1, yaw in COLS:
        box(x0, x1, y0, y1, z0, z1, yaw)
    bath = [(ccw(BASIN[n_][0]), WL[n_] - BASIN[n_][3], BASIN[n_][1]) for n_ in ("iwa", "nyuto", "mugen")]
    for q in PUT:                                                                                # 石头：矮的踩上去（面已登记），高的一层层挡住；挨着池子的从水下看也要挡
        (x, y), g = q["c"], q["gz"]
        near = next(((zf, zg) for P, zf, zg in bath if sdf(np.array([[x, y]]), P)[0] < .55), None)
        if near is None and max(q["size"][:2]) <= .42:
            continue
        l0 = g + float(np.clip(q["top"] - g - .06, .475, .505))
        lv = [z for z in (l0 + .47 * i for i in range(9)) if z < q["top"]] + ([near[0] + .49, near[1] - .02] if near else [])
        if q["top"] - .08 > max([l0, *lv]) + .05:                                           # 顶上剩下的一截也补一层，地面高低有点出入时照样挡得住
            lv.append(q["top"] - .08)
        for x, y, w, d, z in tiers(q, sorted(lv)):
            box(x - w, x + w, y - d, y + d, q["lo"], z - .01, q["yaw"], "rock")
    for P, zf, zg in bath:                                                                        # 池壁：在池里走到边上会被挡住，只能从石阶上岸；从岸上迈进来不挡
        P = resample(P, .95, True)
        for a_, b_ in zip(P, np.roll(P, -1, 0)):
            c, e = (a_ + b_) / 2, b_ - a_
            if c[1] < -26.3 or sdf(c[None], YA)[0] < .15:                                          # 湖那边另有石沿；小溪口留着能蹚出去
                continue
            l_ = float(np.linalg.norm(e))
            c = c + np.array([e[1], -e[0]]) / l_ * .13
            box(c[0] - l_ / 2 - .02, c[0] + l_ / 2 + .02, c[1] - .08, c[1] + .08, zf - .1, zg - .03, math.atan2(e[1], e[0]), "pool")
    for L, hu, zd, gaps in ((LA, h_up, ZM, [(S1[0], S1[1]), (-20.95, -12.05), (-10.6, 3.0)]), (LB, h_mid, ZL, [(S2[0], S2[1]), (S3[0], S3[1]), (-9.0, -7.9)])):          # 石垣
        xs = sorted({X0, X1, *[g for q in gaps for g in q]})
        for u, v in zip(xs[:-1], xs[1:]):
            if any(q[0] - 1e-6 <= u and v <= q[1] + 1e-6 for q in gaps):
                continue
            m = max(1, int(round((v - u) / (.5 if v - u < 1.6 else 2.4))))
            e = np.linspace(u, v, m + 1)
            for p, q in zip(e[:-1], e[1:]):
                ya, yb = np.interp((p, q), L[:, 0], L[:, 1])
                c, l_ = ((p + q) / 2, (ya + yb) / 2), math.hypot(q - p, yb - ya)
                top = min(ground_z(p + (q - p) * t_, ya + (yb - ya) * t_ + o, 9) for t_ in (0, .25, .5, .75, 1) for o in (.12, .22, .32) if ground_z(p + (q - p) * t_, ya + (yb - ya) * t_ + o, 9) > zd + .30) - .05
                a_ = math.atan2(yb - ya, q - p)
                box(c[0] - l_ / 2, c[0] + l_ / 2, c[1] - .02, c[1] + .34, zd - .4, top, a_, "wall")
                c = c[0] + .055 * sin(a_), c[1] - .055 * cos(a_)                                 # 墙脚的石头鼓出来，外面再贴一片矮的
                box(c[0] - l_ / 2, c[0] + l_ / 2, c[1] - .035, c[1] + .035, zd - .4, top - .5, a_, "wall")
    for x0, x1, yb, yt, zt, zb, m in (S1, S2, S3, (PORCH[0], PORCH[1], PORCH[2], PORCH[2] + (PORCH[3] - PORCH[2]) / 7 * 8, F2 + (F2 - ZM) / 7, ZM, 8)):       # 石阶是实心的，一级一个盒子；切进台地的两侧另有土坎
        rise, run = (zt - zb) / m, (yt - yb) / m
        for i in range(m - (zt > 0)):
            box(x0 - .04, x1 + .04, yb + run * i - .04, yb + run * (i + 1) + .06, zb - .3, zb + rise * (i + 1) - .008, 0, "step")
        if zt > 0:
            continue
        ym = float((yA if zt > -1 else yB)((x0 + x1) / 2))
        for x in (x0 - .16, x1 + .16):
            box(x - .12, x + .12, ym + .1, yt, zb - .2, zt - .02, 0, "wall")
    box(-9.15, -7.68, -17.98, -16.98, ZM - .14, ZM + .09, 0, "slab")                              # 跨小溪的石桥：水里过不去
    box(X0 - .1, X0 + .25, Y0, Y1, -4.9, ZL - .02, 0, "wall")
    box(X1 - .25, X1 + .1, Y0, Y1, -4.9, ZL - .02, 0, "wall")
    box(X0, X1, Y0 - .1, Y0 + .10, -4.9, WL["mugen"] - .06, 0, "wall")
    box(-5.7, 5.7, -27.1, -26.62, -4.9, WL["mugen"] - .06, 0, "wall")                             # 无边汤的南沿
    hx0, hx1, hy0, hy1 = HOUSE                                                                    # 汤屋的石基是实心的
    box(hx0, hx1, hy0, -9.90, ZM - .3, F2 - .06, 0, "base")
    box(hx0, hx1, -9.90, hy1, ZM - .3, F1 - .06, 0, "base")
    # ---- 可站面：地面网格、池底、石板、石阶、矮石头、木地板……都是各件建的时候照实登记的
    polys = [p for p in WALKS if len(p) > 2 and abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) > 1e-4]
    T.put_walk(coll, "garden", 0, (0, 0, 0), polys)
    print("   碰撞盒 %d，可站面 %d 片" % (n[0], sum(len(p) - 2 for p in polys)), flush=True)
    # ---- 标记
    seen = {}
    def mk(kind, p, yaw=0.0, name=None, **kw):
        seen[kind] = seen.get(kind, 0) + 1
        T.mark(coll, "%s_%s" % (kind, name or seen[kind]), p, yaw, **kw)
    for kind, p, yaw, kw in MARKS:
        mk(kind, p, yaw, **kw)
    rk = tree_of("ROCKS") if "ROCKS" in bpy.data.objects else None
    for q, L in dict(iwa=SOAK_IWA, nyuto=[(9.0, -11.75, .05), (11.1, -11.85, -.15)], mugen=[(-3.9, -22.55, .12), (-2.3, -22.35, .05), (.55, -22.55, 0), (2.7, -22.40, -.10)]).items():
        P, bz = ccw(BASIN[q][0]), WL[q] - BASIN[q][2]
        ring = inset(resample(P, .10, True), .34)                                                    # 坐台正中一圈，挑没有石头占着的地方坐
        clear = np.array([not any(h is not None and h.z > bz + .02 for h in (rk.ray_cast((x + a_, y + b_, bz + 1.1), (0, 0, -1), 1.2)[0] for a_, b_ in ((0, 0), (.2, 0), (-.2, 0), (0, .2), (0, -.2)))) for x, y in ring]) if rk else np.ones(len(ring), bool)
        clear &= np.all([np.abs(ring[:, 0] - x) > .75 for x, _, _ in FALLS], 0) | (ring[:, 1] < -10.2)          # 也别坐在瀑布正底下
        for i, (x, y, yaw) in enumerate(L):
            c = ring[clear][np.argmin(np.hypot(*(ring[clear] - [x, y]).T))]
            clear &= np.hypot(*(ring - c).T) > .85                                                     # 两个人之间留出肩膀
            mk("soak", (*c, bz - .004), yaw, "%s_%d" % (q, i + 1), pool=q)
    x0, x1, y0, y1 = TUB
    for i, x in enumerate((x0 + .65, x1 - .65)):
        mk("soak", (x, y1 - .22, WL["hinoki"] - .38), .08 - .16 * i, "hinoki_%d" % (i + 1), pool="hinoki")
    for i, (x, y) in enumerate(TSUBO):
        mk("soak", (x, y + .40, WL["tsubo%d" % (i + 1)] - .40), 0, "tsubo%d_1" % (i + 1), pool="tsubo%d" % (i + 1))
    for i, u in enumerate((.95, 2.62, 3.9)):
        mk("soak", (ASHI[0] + u, ASHI[2] + 1.36, .487), 0, "ashi_%d" % (i + 1), pool="ashi", feet=1)
    for p, sz in (((-4.0, -11.2, WL["iwa"]), 1.7), ((-1.0, -14.2, WL["iwa"]), 1.4), ((-7.0, -13.4, WL["iwa"]), 1.2), ((9.8, -13.2, WL["nyuto"]), 1.6), ((17.7, -13.8, WL["hinoki"]), 1.0), ((*TSUBO[0], WL["tsubo1"]), .6), ((*TSUBO[1], WL["tsubo2"]), .6),
                  ((-3.0, -24.3, WL["mugen"]), 1.5), ((2.8, -24.3, WL["mugen"]), 1.5), ((10.9, -2.55, WL["ashi"]), .8), ((-9.4, -22.8, WL["yukawa_b"]), .7), ((-8.45, -18.9, WL["yukawa_b"]), .9)):
        mk("steam", p, 0, size=sz)
    for x, z, w in FALLS:
        mk("fall", (x, -9.20, z + .02), 0, w=w, h=round(z + .02 - WL["iwa"], 3), pool="iwa")
    mk("fall", (-8.45, -18.78, WL["yukawa_a"]), 0, w=.75, h=round(WL["yukawa_a"] - WL["yukawa_b"], 3), pool="yukawa_b")
    mk("fall", (0, -27.22, WL["mugen"]), 0, w=11.1, h=round(WL["mugen"] - LAKE, 3), pool="lake", film=1)
    mk("fall", (-9.95, -27.32, WL["yukawa_b"]), 0, w=1.0, h=round(WL["yukawa_b"] - LAKE, 3), pool="lake")
    for p, yaw, pose in (((-4.2, -.55), .2, "idle"), ((4.9, -12.6), -1.2, "idle"), ((7.3, -24.6), -.3, "idle")):
        h = rk and rk.ray_cast((*p, 3), (0, 0, -1), 9)[0]                                            # 踩在石板上还是地上，照实取
        mk("guest", (*p, max(Z(*p), h.z if h else -9)), yaw, pose=pose)
    mk("door", (-15, .6, F1), pi, of="corridor")
    if "ROCKS" in bpy.data.objects:                                                                 # 猴子各自的位置：石顶用求交找高度
        t = tree_of("ROCKS")
        for i, (x, y, yaw, water_) in enumerate(((-7.45, -11.15, .55, "iwa"), (-5.75, -11.75, -.65, "iwa"), (-3.62, -16.02, 1.40, None), (-3.12, -16.10, 1.25, None), (-1.35, -12.72, -.55, None), (1.35, -10.35, -.50, None))):
            h = [q[0].z for q in (t.ray_cast((x + dx, y + dy, 3), (0, 0, -1), 9) for dx, dy in ((0, 0), (.12, 0), (-.12, 0), (0, .12), (0, -.12))) if q[0]]
            mk("monkey", (x, y, WL[water_] if water_ else (h[0] - .012 if h else ZM)), yaw, pose=("soak" if water_ else "sit"))


# ============================================================================ 自查：脚下和眼见的是不是一回事（M8_CHECK=1）
def verify(coll, tol=.015, step=.25):
    """照页面 colliders.js 的规矩，从渡廊口和檐廊前出发，按 0.25 米一格把走得到的地方走遍；每个落脚点从上方 0.6 米往下打射线，和看得见的面对高低。再查各个标记和雪被厚度。"""
    R_, H_, UPS = .27, 1.35, .46
    bpy.context.view_layer.update()
    tri, cols = {}, {}
    for ob in coll.objects:
        M_ = np.array(ob.matrix_world)
        if ob.name.startswith("WALK_"):
            ob.data.calc_loop_triangles()
            v = X._raw(ob.data.vertices, "co", 3).astype(float) @ M_[:3, :3].T + M_[:3, 3]
            for t in ob.data.loop_triangles:
                a, b, c = v[list(t.vertices)]
                den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                if abs(den) < 1e-6:
                    continue
                q = (*a, *b, *c, den)
                for i in range(int((min(a[0], b[0], c[0]) - .01) // 1), int((max(a[0], b[0], c[0]) + .01) // 1) + 1):
                    for j in range(int((min(a[1], b[1], c[1]) - .01) // 1), int((max(a[1], b[1], c[1]) + .01) // 1) + 1):
                        tri.setdefault((i, j), []).append(q)
        elif ob.name.startswith("COL_"):
            v = X._raw(ob.data.vertices, "co", 3).astype(float)
            lo, hi, yaw = v.min(0), v.max(0), ob.rotation_euler[2]
            c = M_[:3, :3] @ ((lo + hi) / 2) + M_[:3, 3]
            q = (*c, *((hi - lo) / 2), cos(yaw), sin(yaw), ob.name)
            r = math.hypot(q[3], q[4]) + .4
            for i in range(int((c[0] - r) // 1), int((c[0] + r) // 1) + 1):
                for j in range(int((c[1] - r) // 1), int((c[1] + r) // 1) + 1):
                    cols.setdefault((i, j), []).append(q)

    def gap(q, x, y):
        dx, dy = x - q[0], y - q[1]
        return math.hypot(max(0, abs(dx * q[6] + dy * q[7]) - q[3]), max(0, abs(-dx * q[7] + dy * q[6]) - q[4]))

    def floor(x, y, z):
        best, k = -99, (int(x // 1), int(y // 1))
        for t in tri.get(k, ()):
            a = ((t[4] - t[7]) * (x - t[6]) + (t[6] - t[3]) * (y - t[7])) / t[9]
            b = ((t[7] - t[1]) * (x - t[6]) + (t[0] - t[6]) * (y - t[7])) / t[9]
            if a >= -.002 and b >= -.002 and a + b <= 1.002:
                h = a * t[2] + b * t[5] + (1 - a - b) * t[8]
                if best < h <= z + UPS:
                    best = h
        on = ""
        for q in cols.get(k, ()):
            if best < q[2] + q[5] <= z + UPS and gap(q, x, y) == 0:
                best, on = q[2] + q[5], q[8]
        return best, on

    blocked = lambda x, y, z: any(z + H_ >= q[2] - q[5] and z + UPS <= q[2] + q[5] and gap(q, x, y) < R_ for q in cols.get((int(x // 1), int(y // 1)), ()))
    print("   可走面来自", TALLY)
    # ---- 走遍
    seen, todo, void = {}, [], []
    for x, y, z in ((-15, .25, F1), (5, .25, 0), (-9, 0, 0), (12, 0, 0)):
        k = (round(x / step), round(y / step))
        z = floor(x, y, z)[0]
        seen[(*k, round(z * 5))] = z
        todo.append((*k, z))
    while todo:
        i, j, z = todo.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            x, y = (i + di) * step, (j + dj) * step
            if not (X0 + .25 < x < X1 - .25 and Y0 + .1 < y < Y1 - .02) or blocked(x, y, z):
                continue
            h = floor(x, y, z)[0]
            if h < -50:
                void.append((round(x, 2), round(y, 2), round(z, 2)))
                continue
            k = (i + di, j + dj, round(h * 5))
            if k not in seen and not blocked(x, y, h):
                seen[k] = h
                todo.append((i + di, j + dj, h))
    spots = sorted({(k[0], k[1], round(z, 3)) for k, z in seen.items()})
    zone = lambda z: "上台" if z > -.3 else "中台" if z > -1.75 and z < -1.0 else "下台" if -3.0 < z < -2.5 else "水里或台阶"
    print("   走得到 %d 点；踩空 %d 处 %s" % (len(spots), len(set(void)), sorted(set(void))[:12]))
    # ---- 和看得见的面比：地、石、屋架按最上面一层；家具、木平台里头有小物件，只要脚下那一层真的在
    hard, soft = [tree_of(n) for n in ("GROUND_garden", "ROCKS")], [tree_of(n) for n in ("GARDEN_props", "BATH_house", "CORRIDOR", "GAZEBO")]
    bad = []

    def off(x, y, z):
        z, on = floor(x, y, z)
        who = max(((h[0].z, n) for n, t in zip("地石", hard) for h in [t.ray_cast((x, y, z + .6), (0, 0, -1), 1.6)] if h[0] is not None), default=(0, "空"))[1]
        top = max([h[0].z for h in (t.ray_cast((x, y, z + .6), (0, 0, -1), 1.6) for t in hard) if h[0] is not None], default=-99)
        if abs(top - z) <= tol:
            return None
        ok = False
        for t in soft:
            q = z + .6
            while not ok:
                h = t.ray_cast((x, y, q), (0, 0, -1), 1.6)[0]
                if h is None or h.z < z - tol:
                    break
                ok = abs(h.z - z) <= tol
                q = h.z - 1e-4
        return None if ok and top <= z + tol else (round(x, 2), round(y, 2), round(float(z), 3), round(float(top - z), 3), who, on)
    edge = 0
    for i, j, z in spots:
        x, y = i * step + 1e-4, j * step + 1e-4
        q = off(x, y, z)
        if q and sum(off(x + a, y + b, z) is None for a, b in ((.05, 0), (-.05, 0), (0, .05), (0, -.05), (.035, .035), (-.035, -.035))) >= 2:
            edge += 1                                                                      # 正好压在石棱、板缝上
        elif q:
            bad.append(q)
    print("   压在棱上、缝上的 %d 点" % edge)
    print("   脚下与眼见相差超过 %.1f 厘米：%d / %d 点" % (tol * 100, len(bad), len(spots)))
    for q in bad[:: max(1, len(bad) // 90)]:
        print("      ", *q)
    # ---- 标记
    T_ = tree_of("GROUND_garden", "ROCKS", "GARDEN_props", "BATH_house", "CORRIDOR")
    for ob in coll.objects:
        if ob.name.startswith(("MARK_soak", "MARK_guest", "MARK_monkey", "MARK_door")):
            x, y, z = ob.location
            hs, q = [], z + .7
            for _ in range(8):
                h = T_.ray_cast((x, y, q), (0, 0, -1), 1.4)[0]
                if h is None:
                    break
                hs.append(round(h.z - z, 3))
                q = h.z - 1e-3
            wl = ob.name.startswith("MARK_monkey") and ob.get("pose") == "soak"
            print("   %-20s %s 面差 %s%s" % (ob.name, tuple(round(v, 2) for v in ob.location), hs[:5], "（在水线上）" if wl else "" if any(abs(q) <= .02 for q in hs) else "  ← 不对"))
    # ---- 雪被
    ob = bpy.data.objects.get("SNOW_garden")
    if ob:
        S_, D, G_ = tree_of("SNOW_garden"), fields(), tree_of("GROUND_garden", "ROCKS")
        deep, thin = [], []
        for x in np.arange(X0 + .3, X1, .5):
            for y in np.arange(Y0 + .3, Y1, .5):
                g = ground_z(x, y)
                if g is None:
                    continue
                h = S_.ray_cast((x, y, g + .24), (0, 0, -1), .5)[0]
                if h is None:
                    continue
                d = float(D(np.array([x]), np.array([y]))[0])
                (deep if d > .5 else thin if d < -.1 else []).append(h.z - g)
        for n, q in (("苔地", deep), ("路面", thin)):
            print("   雪厚 %s：最薄 %.3f，中位 %.3f，最厚 %.3f（%d 点）" % (n, *np.percentile(q, [2, 50, 98]), len(q)))


# ============================================================================ 漂在水上的
def floats(coll):
    r = np.random.default_rng(77)
    a = Asm("FLOAT_sake", 34)
    a.B(-.20, .20, -.14, .14, -.018, .004, "#7E3A2C", "paint", b=.008)
    for u0, u1, v0, v1 in ((-.20, .20, -.14, -.125), (-.20, .20, .125, .14), (-.20, -.185, -.125, .125), (.185, .20, -.125, .125)):
        a.b(u0, u1, v0, v1, .004, .030, "#7E3A2C", "paint")
    a.turn([(.030, 0), (.044, .030), (.040, .070), (.016, .105), (.016, .125), (.024, .135), (.018, .133)], -.09, .02, .004, "#E9E4D6", "paint", 10)
    a.cell("sake", [(-.125, -.0245, .030), (-.055, -.0245, .030), (-.055, -.018, .078), (-.125, -.018, .078)], occ=.1)
    for x, y in ((.06, -.05), (.10, .06)):
        R.cup(a, x, y, .004, .026, .030, "#7E9CA6", "#F6F0DC")
    a.puff(.02, .07, .055, .095, .004, .030, "#E9A6B0", "paint", n=1)                                     # 一小朵落在盘里的山茶
    V = A3(-3.75, -11.75, WL["iwa"])
    a.V = [v + V for v in a.V]
    a.close(coll, occ=.12, at=tuple(V))
    X0_, X1_, Y0_, Y1_ = TUB
    for i in range(6):
        b = Asm("FLOAT_yuzu_%d" % (i + 1), 40 + i)
        q = r.uniform(.044, .054)
        p = R.ball(q, q, q * .88, 10, 7)
        d = unit(p.V)
        c = mix("#F0C23E", "#E3A92E", np.clip(.5 + nz(d[:, 0] * 3, d[:, 2] * 3 + d[:, 1], 1.2, 95 + i), 0, 1)) * (.86 + .2 * np.clip(d[:, 2], -.5, 1))[:, None]
        p.V = p.V + [0, 0, q * .12]
        b.paint(p, c, "paint", smooth=True, occ=.1)
        b.put(K.lathe([(.010, q * .92), (.007, q * 1.05), (.001, q * 1.06)], 6), "wood", "#7E8A4A", 0, smooth=True, occ=.1)
        if i in (1, 4):
            b.put(K.Piece([(0, 0, q), (.02, .012, q * 1.1), (.055, 0, q * 1.12), (.02, -.012, q * 1.1)], [(0, 3, 2, 1)]), "plant", "#5E8A44", 0, occ=.1)
        u, v = [(.35, .5), (.62, 1.35), (1.25, .42), (1.62, 1.12), (2.05, .60), (1.05, 1.62)][i]
        P = A3(X0_ + u, Y0_ + v, WL["hinoki"])
        b.V = [w + P for w in b.V]
        b.close(coll, occ=0, at=tuple(P))


# ============================================================================ 检查图
def backdrop():
    """湖、富士山和本馆的替身，只为看构图。"""
    c = bpy.context.scene.collection
    def add(name, V, F, col):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(map(float, v)) for v in V], [], F)
        me.materials.append(K.mat_flat("MAT_" + name, col))
        ob = bpy.data.objects.new(name, me)
        c.objects.link(ob)
        return ob
    add("STAGE_Lake", [(-3000, -3000, LAKE), (3000, -3000, LAKE), (3000, 200, LAKE), (-3000, 200, LAKE)], [(0, 1, 2, 3)], "#7FA9BE")
    n, r = 48, [(0, 1.0), (.10, .80), (.25, .55), (.45, .30), (.72, .10), (1, 0)]
    for name, lo, hi, col in (("STAGE_Fuji", 2, 6, "#7D93AE"), ("STAGE_Snow", 0, 3, "#EEF3F8")):
        q = r[lo:hi]
        V = [(2600 * a_ * cos(t) + 60 * (a_ < .05) * cos(t), -5200 + 2600 * a_ * sin(t), LAKE + 1150 * b_ * (1 + .02 * sin(7 * t)) - (2 if name == "STAGE_Fuji" else 0)) for a_, b_ in q for t in np.arange(n) * TAU / n]
        F = [(i * n + (j + 1) % n, i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n) for i in range(len(q) - 1) for j in range(n)]
        add(name, V, F, col)


VIEWS = {
    "top": ((0, -13.2, 60), (0, -13.21, 0), 40, (1500, 900)),
    "eaves": ((1.0, .2, 2.15), (-.8, -14, -2.2), 21, (1600, 900)),
    "air": ((15, 6, 13), (-1.5, -14.5, -2.5), 26, (1600, 1000)),
    "back": ((1.8, -25.6, -2.15), (-3.0, -8, .3), 23, (1600, 900)),
    "iwa": ((1.6, -14.9, -.78), (-5.2, -9.2, -.55), 26, (1600, 900)),
    "house": ((-9.2, -18.8, .9), (-16.2, -10.0, 1.2), 22, (1600, 900)),
    "house_n": ((-10.5, -.5, 2.0), (-16.0, -7.5, 2.0), 20, (1600, 900)),
    "room": ((-14.2, -6.4, 2.05), (-18.2, -10.8, 1.15), 17, (1600, 900)),
    "room2": ((-17.6, -10.3, 1.9), (-12.6, -8.6, 1.3), 17, (1600, 900)),
    "wash": ((-13.0, -11.2, 1.45), (-20.5, -12.2, .3), 18, (1600, 900)),
    "gaz": ((-3.6, -15.2, -.2), (-8.4, -11.9, .45), 26, (1600, 900)),
    "deck": ((15.0, -18.6, .7), (19.2, -12.8, -.6), 24, (1600, 900)),
    "ashi": ((7.2, -5.4, 1.5), (12.2, -1.6, .55), 26, (1600, 900)),
    "shishi": ((-9.6, -4.1, 1.0), (-11.2, -2.75, .55), 32, (1400, 900)),
    "bridge": ((-6.2, -24.6, -1.4), (-9.6, -20.9, -2.3), 26, (1600, 900)),
    "nyuto": ((6.9, -16.8, -.1), (12.6, -11.4, -.3), 25, (1600, 900)),
    "plum": ((4.6, -4.2, 1.5), (9.5, -7.4, .5), 28, (1600, 900)),
    "wide": ((3.4, 3.4, 4.6), (-2.2, -15.5, -2.6), 19, (1800, 1000)),
    "falls": ((-1.9, -14.4, -.95), (-3.4, -8.9, -.45), 27, (1600, 900)),
    "groom": ((-4.75, -14.3, -.75), (-3.35, -16.0, -.85), 40, (1500, 1000)),
    "mother": ((-.3, -12.4, -.1), (1.35, -10.35, .05), 45, (1500, 1000)),
    "s1": ((6.6, -12.6, .1), (4.8, -7.2, -.5), 26, (1500, 1000)),
    "edge": ((-13.5, -31.5, -2.6), (0, -22, -2.2), 24, (1600, 900)),
    "monkeys": ((31.2, -13.6, .75), (32.0, -10, .28), 30, (1800, 700)),
    "monkey1": ((34.0, -11.3, .55), (34.4, -10, .33), 38, (1200, 1000)),
    "side": ((25, -40, 5), (2, -14, -2), 26, (1600, 900)),
}


def shots(coll, water_=True):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    snow = os.environ.get("M8_LOOK", "clear") == "snow"
    for i in range(1, 7):
        m, k = bpy.data.objects.get("MARK_monkey_%d" % i), bpy.data.objects.get("MONKEY_%d" % i)
        if m and k and "monkeys" not in os.environ.get("M8_VIEWS", "") and "monkey1" not in os.environ.get("M8_VIEWS", ""):
            k.location, k.rotation_euler = m.location, m.rotation_euler
    wm = bpy.data.materials.get("MAT_M8_Bath_Water")
    for m in [o for o in coll.objects if o.name.startswith("MARK_fall")] if wm else []:
        w, h = m["w"], m["h"]
        g = K.Geo()
        V = [(w / 2 * x, -.02 - .10 * math.sin(t * pi / 2) + .03 * math.sin(x * 9), -h * t * t) for t in np.linspace(0, 1, 7) for x in np.linspace(-1, 1, 9)]
        g.add(K.Piece(V, [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(6) for i in range(8)], np.tile(np.random.default_rng(1).uniform(.35, .85, 8), 6)), K.to_lin("#DDF1F0"), 0)
        o = g.to_object("STAGE_" + m.name, bpy.context.scene.collection, [wm])
        o.location, o.rotation_euler = m.location, m.rotation_euler
    for ob in coll.objects:
        if ob.name.startswith(("SNOW_", "WINTER_")):
            ob.hide_render = not snow
    for v in SNOWY:
        v.default_value = 1.0 if snow else 0.0
    only = [q for q in os.environ.get("M8_VIEWS", "").split(",") if q]
    for n, (eye, look, lens, res) in VIEWS.items():
        if not only or n in only:
            K.shoot(os.path.join(SHOT, "%s%s.png" % (n, "_snow" if snow else "")), eye, look, lens, res, samples=16)


def main():
    part = [q for q in os.environ.get("M8_PART", "").split(",") if q]
    want = lambda n: not part or n in part
    K.stage(floor=None)
    T.M = Mats()
    coll = K.ensure_coll("AST_M8_rotenburo")
    g = ground(coll)
    if want("rocks"):
        rocks(coll, (g,))
    solid = [o for o in coll.objects if o.name in ("GROUND_garden", "ROCKS")]
    for n, f in (("corridor", corridor), ("house", bathhouse), ("gazebo", gazebo), ("plants", plants), ("lanterns", lanterns), ("props", props)):
        if want(n):
            f(coll, solid)
    if want("house"):
        norens(coll)
    if want("props"):
        floats(coll)
    if want("monkeys"):
        monkeys(coll)
    if want("snow"):
        snow_garden(coll)
        snow_rocks(coll)
        snow_houses(coll)
        yukitsuri(coll)
    helpers(coll)
    if want("water"):
        water(coll, mat_water())
    if os.environ.get("M8_CHECK"):
        verify(coll)
    if not part:
        X.export("rotenburo", coll)
    if SHOT:
        backdrop()
        shots(coll)


if __name__ == "__main__":
    if "tex" in K.argv():
        K.stage(floor=None)
        for f in (tex_rock, tex_moss, tex_gravel, tex_bark, tex_sign):
            f()
    else:
        main()
