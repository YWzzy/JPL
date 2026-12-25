"""《风过青湾》M7 车辆 cars：复古巴士、轻卡、轻厢、小越野、出租车、掀背车、小跑车、面包车、厢货、路线巴士、弯梁摩托、电助力自行车。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python m7_cars.py -- cars
    …… -- racers        跑车包（Hachi 八六、Nana 七号、Soyoku 苍翼），另存 racers.json/.bin，不碰 cars

约定：Z 朝上、米；每辆车原点在四轮中心的地面投影，车头朝 −Y，所以驾驶座（右驾）在 −X，巴士乘客门在 +X。尺寸取公开的外廓、轴距、轮胎规格，外形原创，不放标志和车名。
每辆车的物体：<名> 车身内饰玻璃；_Wheel 一只轮（原点轮心、轴沿 X）；_Steer 方向盘或车把（局部 Z 是转轴）；_Door 驾驶侧前门（原点铰链，绕 Z 转 props.open 弧度为全开；巴士是对开折门，另有 _Door2）；_mid 远景低模。
漆面全在 MAT_M7_Paint，顶点色近白，页面按 props.paint 或自选色乘上去；_mid 只有一种材质，不该染色的顶点把 UV 的 u 平移 −64 米（贴图平铺，看不出来），着色器里用 uv.x < −10（除过 span 之后）就能分开。
贴图：车漆、黑件、镀铬、内饰图集四对是这里画的，铁皮件借 TEX_M4_Props_Metal，层次照 M4 的木料、金属、衣料。
车身做法：水平切面的轮廓一层层叠成曲面 Skin，同一张面有侧、前、后三种展开；门、窗、灯、格栅都是展开图上的多边形，剖分后贴回曲面，所以门缝和窗洞是真的开口。
调试：M7_SHOOT=<目录> 出检查图；M7_ONLY=Taxi,Cub 只建这几辆（不导出）；M7_VIEWS=a,b,c,drv,drvR,drvB,door,doorc,mid 选视角，a:3:0/-1.6/.6 是放大看局部；M7_COUNT=1 列出面数花在哪。
"""
import importlib.util
import json
import math
import os
import sys

S_ = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S_ + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, PG, X = K.load("m5_town"), K.load("m5_pagoda"), K.load("m4_export")
K.load("m5_more")                                                               # 只为它补进 T.GLYPH 的「河口湖」

import bpy
import numpy as np
from mathutils.geometry import delaunay_2d_cdt

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
A2 = lambda *p: np.array(p, float)
WHITE, RUBBER, BLACK, GREY, STEEL, SILVER = "#F2F0EA", "#34373A", "#3B3F42", "#6B7072", "#A9AEAE", "#C9CCCA"
CHROME = "#DDE2E2"
GLASS_MID = "#4A616D"
SHOOT = os.environ.get("M7_SHOOT", "")

# ============================================================================ 贴图：内饰图集
T.GLYPH.update({
    "空": [[(.50, .99), (.50, .88)], [(.10, .72), (.10, .85), (.90, .85), (.90, .72)], [(.36, .76), (.30, .62), (.12, .50)], [(.62, .78), (.62, .58), (.70, .54), (.88, .54), (.90, .62)],
          [(.22, .38), (.78, .38)], [(.50, .38), (.50, .07)], [(.08, .06), (.92, .06)]],
    "車": [[(.12, .86), (.88, .86)], [(.22, .70), (.78, .70), (.78, .32), (.22, .32), (.22, .70)], [(.22, .51), (.78, .51)], [(.05, .17), (.95, .17)], [(.50, .98), (.50, .02)]],
    "0": [[(.5, .95), (.22, .75), (.22, .25), (.5, .05), (.78, .25), (.78, .75), (.5, .95)]], "1": [[(.32, .78), (.54, .95), (.54, .05)]],
    "2": [[(.22, .75), (.35, .95), (.68, .95), (.78, .75), (.68, .5), (.22, .05), (.80, .05)]], "3": [[(.2, .92), (.76, .93), (.46, .58), (.76, .42), (.74, .16), (.45, .04), (.2, .16)]],
    "4": [[(.62, .05), (.62, .95), (.15, .3), (.88, .3)]], "5": [[(.78, .94), (.28, .94), (.24, .55), (.6, .6), (.8, .35), (.65, .08), (.2, .1)]],
    "6": [[(.7, .95), (.35, .65), (.2, .3), (.4, .05), (.7, .1), (.8, .33), (.6, .53), (.27, .42)]], "7": [[(.18, .93), (.82, .93), (.45, .05)]],
    "8": [[(.5, .95), (.25, .75), (.72, .3), (.5, .05), (.28, .3), (.75, .75), (.5, .95)]], "-": [[(.2, .5), (.8, .5)]],
})
CELL = dict(plain=(0, 2.4, 1.6, 4.0), floral=(1.7, 3.0, 2.7, 4.0), moquette=(2.8, 3.0, 3.8, 4.0), lace=(1.7, 2.4, 2.3, 2.95), wood=(2.4, 2.4, 3.9, 2.95), gauge=(.05, 1.9, 1.05, 2.3), radio=(1.15, 1.9, 1.75, 2.3),
            plateW=(1.85, 1.95, 2.51, 2.28), plateY=(2.60, 1.95, 3.26, 2.28), plateG=(3.32, 1.95, 3.98, 2.28), kusha=(.05, 1.3, 1.05, 1.8), led=(1.15, 1.4, 3.15, 1.8), ledS=(3.25, 1.4, 3.95, 1.8),
            retro=(.05, .75, 2.05, 1.2), dial=(2.15, .7, 2.65, 1.2), meter=(2.75, .9, 3.55, 1.2), tweed=(.05, .05, 1.0, .65), canvas=(1.1, .05, 2.05, .65), seatbus=(2.15, .05, 3.0, .60), net=(3.1, .05, 3.9, .80))
PRE = "TEX_M7_Car_"


def tex_paint():
    """车漆：一格 3.2 m，u 沿车长、v 就是离地高度，所以泥尘只画在最下面半米。近中性，三档中间色叠大晕、横向中笔、细干笔，上面几道软反光和竖着的雨痕；颜色由顶点色和实例色乘。"""
    def paint():
        p, r = K.Painter(PRE + "Paint", 2048, 3.2, "#DCD9D2", seed=951), np.random.default_rng(15)
        t = ["#E3E0DA", "#DCD9D2", "#D5D2CA", "#DFDBD1", "#D7D7D4"]
        p.strokes(420, (.22, .85), (.040, .120), t, ang=(0, .10), brush="flat", grain=.04, jit=.008, brk=(.32, .68))
        p.strokes(170, (.6, 1.7), (.22, .60), t, ang=(0, .22), brush="wash", alpha=.8, brk=(.35, .65))
        p.strokes(240, (.20, .70), (.030, .085), t, ang=(0, .09), brush="dry", grain=.04, jit=.008, brk=(.32, .68))
        p.strokes(320, (.10, .36), (.008, .022), ["#E3E1DB", "#D3D0C9", "#DFDBD1"], ang=(0, .10), brush="dry", grain=.05, jit=.010, brk=(.3, .7))
        p.strokes(90, (.4, 1.1), (.16, .40), t, ang=(0, .22), brush="wash", alpha=.5, brk=(.4, .6))
        p.strokes(46, (.5, 1.5), (.020, .055), ["#EFEDE8", "#EBEBE8", "#E6EAEB"], ang=(0, .018), brush="leaf", grain=.04, brk=(.7, .95))          # 软反光
        p.strokes(40, (.4, 1.2), (.014, .036), ["#CBCDCD", "#CCC9C1", "#C6CACC"], ang=(0, .018), brush="leaf", grain=.04, brk=(.1, .35))
        p.strokes(110, (.10, .42), (.005, .011), ["#CFCBC2", "#CDCBC5", "#D1CCC0"], ang=(pi / 2, .025), brush="leaf", grain=.04, brk=(.3, .45))       # 雨痕
        p.strokes(50, (.08, .26), (.004, .008), ["#E9E7E1", "#E6E5E1"], ang=(pi / 2, .025), brush="leaf", brk=(.55, .7))
        p.strokes(60, (.03, .12), (.0022, .0045), ["#BDB9B0", "#F1EFEA"], ang=(.1, .6), brush="line", brk=(.1, .9))
        low = lambda h: (lambda x, y: np.exp(-np.maximum(y - .12, 0) / h) * (y < .8))                                                              # 泥尘：越低越密
        p.strokes(2600, (.10, .40), (.030, .080), ["#CFC2AC", "#C8BBA6", "#D3C8B4"], ang=(0, .12), brush="dry", grain=.06, mask=low(.09), brk=(.1, .6))
        p.strokes(2200, (.03, .12), (.008, .022), ["#BCAD95", "#C5B69D", "#B3A58E"], ang=(.25, .5), brush="leaf", mask=low(.10), brk=(.1, .5))
        p.strokes(2600, (.006, .020), (.005, .014), ["#A89A84", "#B5A68E", "#9E917D"], ang=(0, 2), brush="dab", mask=low(.13), brk=(0, .3))
        return p.render()
    return K.tex(PRE + "Paint", paint)


def tex_trim():
    """黑塑料、橡胶、底盘：一格 1.2 m。颜色乘得很深，所以笔触对比给得比车漆大：晕、斜干笔、磨白的细痕、嵌在缝里的土。"""
    def paint():
        p = K.Painter(PRE + "Trim", 1024, 1.2, "#BDBAB4", seed=952)
        t = ["#C4C1BB", "#BDBAB4", "#B5B3AE", "#C0BCB2", "#B9BABA"]
        p.strokes(260, (.10, .40), (.020, .060), t, ang=(0, .14), brush="flat", grain=.05, jit=.010, brk=(.3, .7))
        p.strokes(110, (.25, .70), (.10, .28), t, ang=(0, .5), brush="wash", alpha=.8, brk=(.3, .7))
        p.strokes(150, (.08, .30), (.012, .034), t, ang=(0, .14), brush="dry", grain=.06, jit=.010, brk=(.3, .7))
        p.strokes(120, (.05, .18), (.005, .012), ["#C9C6BF", "#ADABA6"], ang=(.05, .25), brush="dry", grain=.06, brk=(.2, .8))
        p.strokes(34, (.04, .14), (.003, .006), ["#D8D5CE", "#D2CFC8"], ang=(0, .35), brush="leaf", brk=(.7, .95))
        p.strokes(40, (.03, .10), (.004, .009), ["#C4B59C", "#BFB097"], ang=(.2, .7), brush="leaf", brk=(.3, .5))
        p.strokes(130, (.005, .015), (.004, .010), ["#C8B99F", "#9C978F", "#BBAC93"], ang=(0, 2), brush="dab", brk=(.1, .5))
        return p.render()
    return K.tex(PRE + "Trim", paint)


def tex_chrome():
    """镀铬：一格 0.6 m。一层层横着的冷暖色带：天的青灰、地的暖褐、中间一道深线，再提几笔近白。"""
    def paint():
        p = K.Painter(PRE + "Chrome", 1024, .6, "#C6CBCC", seed=953)
        p.strokes(70, (.20, .50), (.04, .12), ["#C9D2D6", "#D6D6D0", "#B9C3C9", "#D8CFBF"], ang=(0, .04), brush="wash", alpha=.95, brk=(.3, .7))
        p.strokes(110, (.24, .58), (.012, .034), ["#BECAD1", "#D3DADB", "#DBD6C9", "#B9C3C9", "#CEC6B7"], ang=(0, .012), brush="flat", grain=.03, brk=(.35, .65))
        p.strokes(22, (.18, .50), (.004, .009), ["#96A3AB", "#A29E92", "#909CA5"], ang=(0, .010), brush="leaf", brk=(.2, .4))
        p.strokes(34, (.14, .46), (.004, .011), ["#EFEFEA", "#F3F1EA", "#E8EDEE"], ang=(0, .010), brush="leaf", brk=(.7, .9))
        p.strokes(36, (.003, .008), (.003, .006), ["#A19684", "#AAA08F"], ang=(0, 2), brush="dab", brk=(.2, .5))
        return p.render()
    return K.tex(PRE + "Chrome", paint)


def tex_atlas():
    """4×4 画布：素色软晕、花布、绒布、蕾丝、木地板、仪表、收音机、车牌、灯牌、路牌。底色都近中性，要换色的块由顶点色乘。"""
    def paint():
        p, r, at, fill = K.Painter(PRE + "Inner", 2048, 4.0, "#DAD6CC", tile=False, seed=971), np.random.default_rng(11), T.at, T.fill

        def bg(n, cols, k=5, horiz=True, m=0.0):
            x0, y0, x1, y1 = CELL[n]
            fill(p, x0 + m, y0 + m, x1 - m, y1 - m, cols, n=k, horiz=horiz, over=1.02, jit=0.008, grain=0.025)

        def write(text, x, y, h, col, gap=1.14, w=0.115, sq=1.0):
            for i, ch in enumerate(text):
                for s_ in T.GLYPH.get(ch, []):
                    P = (np.asarray(s_, float) + r.normal(0, 0.004, (len(s_), 2))) * [h * sq, h] + [x + i * h * gap, y]
                    d = P[1:] - P[:-1]
                    n, q, ww = np.linalg.norm(d, axis=1), (P[1:] + P[:-1]) / 2, w * (0.74 if len(T.GLYPH[ch]) > 7 else 1.0) * h
                    for a in range(len(n)):
                        p.strokes(1, (n[a] + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.004, brk=(0.4, 0.6))
                    if len(n) > 1:
                        p.strokes(len(n) - 1, (ww,) * 2, (ww,) * 2, [col], xy=P[1:-1], brush="dab", jit=0.004, brk=(0.4, 0.6))

        def disc(x, y, d, col, sq=1.0):
            for q in (0, .5, 1.0, 1.5) if sq == 1.0 else (0,):                                    # 几笔转着叠，边才圆
                p.strokes(1, (d, d), (d * sq, d * sq), [col], xy=[(x, y)], ang=(q, 0), brush="dab", jit=0.0, brk=(0.45, 0.55))

        def dial(x, y, R, a0=-.8, a1=pi + .8, n=9, needle=2.2):
            disc(x, y, R * 2.1, "#EDE9DC")
            disc(x, y, R * 1.92, "#2B3034")
            for t in np.linspace(a0, a1, (n - 1) * 5 + 1):                                        # 细刻度
                at(p, [(x + cos(t) * R * .80, y + sin(t) * R * .80)], R * .09, R * .022, "#BFC3BD", t, "line", da=0)
            for t in np.linspace(a0, a0 + .5, 4):                                                 # 红区
                at(p, [(x + cos(t) * R * .90, y + sin(t) * R * .90)], R * .20, R * .05, "#D2503A", t + pi / 2, da=0)
            for i, t in enumerate(np.linspace(a0, a1, n)):
                at(p, [(x + cos(t) * R * .77, y + sin(t) * R * .77)], R * .17, R * .055, "#F3EFE0", t, da=0)
                if R > .11:
                    write("%d" % ((n - 1 - i) % 10), x + cos(t) * R * .54 - R * .07, y + sin(t) * R * .54 - R * .07, R * .15, "#DAD6C8", w=.18, sq=.9)
            at(p, [(x + cos(needle) * R * .34, y + sin(needle) * R * .34)], R * .72, R * .06, "#E2643E", needle, da=0)
            disc(x, y, R * .26, "#8C9294")

        fill(p, 0, 0, 4, 4, ["#DAD6CC", "#D6D2C7"], n=14, over=1.05, jit=.004, grain=.02)
        x0, y0, x1, y1 = CELL["plain"]                                                            # 素色：晕、斜干笔、几条细丝，和主角衣料同一套层次
        ran = lambda n, m=.02: np.stack([r.uniform(x0 + m, x1 - m, n), r.uniform(y0 + m, y1 - m, n)], 1)
        t = ["#E1DDD4", "#DAD6CC", "#D2CEC4", "#DDD8CB", "#D6D5D0"]
        p.strokes(130, (.22, .55), (.10, .26), t, xy=ran(130, .1), ang=(.2, .5), brush="wash", alpha=.9, brk=(.2, .8))
        p.strokes(620, (.08, .28), (.014, .040), t, xy=ran(620, .06), ang=(.15, .25), brush="dry", grain=.06, jit=.012, brk=(.2, .8))
        p.strokes(260, (.05, .16), (.008, .018), ["#E6E2DA", "#C9C5BB"], xy=ran(260, .05), ang=(1.3, .3), brush="dry", grain=.06, brk=(.15, .85))
        p.strokes(120, (.03, .12), (.0025, .005), ["#BEB9AE", "#ECE9E2"], xy=ran(120, .05), ang=(.1, .5), brush="line", brk=(.1, .9))
        # 花布：深红底，织出来的小菊和叶
        bg("floral", ["#8E3B36", "#883632", "#94413B"], 8)
        for j in range(5):
            for i in range(5):
                x, y = 1.80 + i * .2 + .1 * (j % 2), 3.10 + j * .2
                if x > 2.66:
                    continue
                for a in range(8):
                    at(p, [(x + .034 * cos(a * TAU / 8), y + .034 * sin(a * TAU / 8))], .050, .022, ("#F1DFB6", "#E9C46A")[(i + j) % 2], a * TAU / 8, "leaf", flip=False, da=0)
                disc(x, y, .030, "#C9573D")
                for s in (-1, 1):
                    at(p, [(x + s * .085, y - .02)], .070, .024, "#6E8B5C", s * .7, "leaf", da=0)
        def weave(n, dark, light, k=520):
            """织纹：横竖两层短丝。"""
            X0, Y0, X1, Y1 = CELL[n]
            for a in (0, pi / 2):
                q = np.stack([r.uniform(X0 + .02, X1 - .02, k), r.uniform(Y0 + .02, Y1 - .02, k)], 1)
                p.strokes(k, (.018, .050), (.0030, .0060), [dark, light], xy=q, ang=(a, .03), brush="line", brk=(.2, .8))
        weave("floral", "#742C28", "#A9534A")
        bg("moquette", ["#4F7F86", "#4A7880", "#55868C"], 8)                                    # 路线巴士绒布：青绿底小斜格
        for j in range(9):
            for i in range(9):
                at(p, [(2.86 + i * .11, 3.06 + j * .11)], .050, .018, ("#A9CCC4", "#E3B76A", "#7FAFAE")[(i + 2 * j) % 3], .8 if (i + j) % 2 else -.8, da=0)
        weave("moquette", "#3E6870", "#6E9CA0")
        bg("lace", ["#F4F1E8", "#F1EDE2"], 5)                                                   # 蕾丝：白底，扇形花边和小孔
        for i in range(9):
            x = 1.735 + i * .066
            for a in np.linspace(pi, TAU, 6):
                at(p, [(x + .028 * cos(a), 2.475 + .028 * sin(a))], .020, .008, "#CFC9BB", a + pi / 2, "line", da=0)
            for j in range(4):
                disc(x + .033 * (j % 2), 2.53 + j * .10, .022, "#D9D4C8")
        x0, y0, x1, y1 = CELL["wood"]                                                            # 木地板：六条窄板
        for k in range(6):
            y = y0 + (k + .5) * (y1 - y0) / 6
            c = ["#B98A5E", "#AE8057", "#C09266", "#B58660", "#A97B52", "#BC8E62"][k]
            fill(p, x0, y - .045, x1, y + .045, [c], n=3, over=1.01, jit=.02)
            for m_, w_, cs in ((12, .016, ["#C99C70", "#A2774B", "#BD8F63"]), (16, .0045, ["#8A6039", "#7C5533"]), (5, .006, ["#D9B088"])):       # 宽筋、暗纹、踩亮的地方
                for _ in range(m_):
                    at(p, [(r.uniform(x0 + .15, x1 - .15), y + r.uniform(-.033, .033))], r.uniform(.10, .34), w_, cs[r.integers(len(cs))], 0, "leaf", da=.012)
            q = (x0 + r.uniform(.2, 1.2), y)
            at(p, [q], .060, .026, "#8F653D", 0, "dab")
            at(p, [q], .028, .013, "#6B4729", 0, "dab")
            for nx in (x0 + .02, x1 - .02, (x0 + x1) / 2 - .01, (x0 + x1) / 2 + .01):
                at(p, [(nx, y - .024), (nx, y + .024)], .009, .009, "#5F452E", 0, "dab")
            at(p, [((x0 + x1) / 2, y + .0455)], 1.52, .007, "#6E4D31", 0, da=0)
        bg("gauge", ["#2E3337", "#2A2F33"], 4)
        dial(.33, 2.10, .155, needle=2.5)
        dial(.70, 2.10, .125, needle=1.9, n=7)
        dial(.92, 2.18, .070, needle=.8, n=5)
        at(p, [(.92, 2.00)], .13, .05, "#9DB58C", 0, da=0)
        bg("radio", ["#3A3F43", "#363B3F"], 4)
        fill(p, 1.20, 2.17, 1.70, 2.26, ["#A9C4B2", "#A2BDAC"], n=2, over=1.0)
        write("12-24", 1.31, 2.185, .058, "#2E4038", .80, w=.15)
        for i in range(5):
            at(p, [(1.24 + i * .105, 2.115)], .075, .036, "#7A8083", 0, da=0)
        for x in (1.24, 1.45, 1.66):
            for t in np.linspace(-.6, pi + .6, 9):
                at(p, [(x + .060 * cos(t), 1.985 + .060 * sin(t))], .014, .0045, "#D9D6CA", t, "line", da=0)
            disc(x, 1.985, .096, "#23272A")
            disc(x, 1.985, .084, "#C9CCC8")
            disc(x, 1.989, .060, "#DDDFDA")
            at(p, [(x, 2.005)], .045, .010, "#3A3F43", pi / 2, da=0)
        for n, base, ink, num in (("plateW", "#F4F2E8", "#2E6B52", "23-16"), ("plateY", "#F0C94E", "#33342F", "41-07"), ("plateG", "#2F6F55", "#F4F2E8", "20-35")):
            bg(n, [base], 4)
            x0, y0, x1, y1 = CELL[n]
            for yy in (y0 + .012, y1 - .012):
                at(p, [((x0 + x1) / 2, yy)], .64, .010, ink, 0, "line", da=0)
            write("青湾", x0 + .17, y1 - .102, .078, ink, 1.12, w=.12)
            write("50", x0 + .39, y1 - .100, .072, ink, .80, w=.13, sq=.9)
            write(num, x0 + .060, y0 + .035, .165, ink, .665, w=.15, sq=.86)
        bg("kusha", ["#F8F2DC", "#F6EED4"], 5)                                                   # 出租车灯牌
        write("空車", .145, 1.375, .35, "#B8372B", 1.16, w=.135)
        for n in ("led", "ledS"):
            bg(n, ["#262B2E", "#23282B"], 4)
        write("河口湖", 1.53, 1.45, .30, "#F6B646", 1.42, w=.13)
        write("湖", 3.46, 1.45, .29, "#F6B646", w=.13)
        bg("retro", ["#F5EEDA", "#F2E9D2"], 4)                                                   # 复古巴士的搪瓷路牌
        for yy in (.785, 1.165):
            at(p, [(1.05, yy)], 1.92, .020, "#8E3B36", 0, da=0)
        write("河口湖", .45, .84, .27, "#5A2E28", 1.60, w=.125)
        for x, s in ((.22, 1), (1.88, -1)):
            for k in range(8):
                at(p, [(x, .87 + k * .026)], .24 * (1 - k / 8) ** 1.2 + .03, .034, "#F6F2E6" if k > 5 else "#54788C", 0, da=0)
        bg("dial", ["#33383B", "#2F3437"], 4)
        dial(2.40, .95, .20, needle=2.6)
        bg("meter", ["#2B3033", "#272C2F"], 3)
        write("730", 2.88, .97, .15, "#F0653E", .92, w=.13)
        for i in range(3):
            at(p, [(3.42, .97 + i * .065)], .13, .040, ("#E9E4D4", "#7FB08C", "#D9A441")[i], 0, da=0)
        x0, y0, x1, y1 = CELL["tweed"]                                                           # 粗布：近中性，靠顶点色换色
        bg("tweed", ["#D6D1C7", "#D0CBC0", "#DAD5CB"], 7)
        q = np.stack([r.uniform(x0 + .08, x1 - .08, 70), r.uniform(y0 + .06, y1 - .06, 70)], 1)
        p.strokes(70, (.12, .30), (.06, .14), ["#DDD8CE", "#CFCABF", "#D6D1C7"], xy=q, ang=(.3, .6), brush="wash", alpha=.8, brk=(.3, .7))
        weave("tweed", "#BCB6AA", "#E9E5DC", 1500)
        q = np.stack([r.uniform(x0 + .03, x1 - .03, 90), r.uniform(y0 + .03, y1 - .03, 90)], 1)
        p.strokes(90, (.010, .022), (.007, .012), ["#A9A396", "#F2EFE8"], xy=q, ang=(0, 1), brush="dab", brk=(.1, .9))
        bg("canvas", ["#DAD5C8", "#D3CEC0", "#DFDACE"], 6)
        weave("canvas", "#C2BCAD", "#EAE6DB", 900)
        for i in range(5):
            at(p, [(1.58, .13 + i * .12)], .92, .005, "#B8B2A3", 0, "line", da=0)
        bg("seatbus", ["#5C8F86", "#578880"], 5)
        bg("net", ["#8C7A58", "#857353"], 5)
        for i in range(9):
            at(p, [(3.5, .09 + i * .085)], .78, .010, "#B9A67E", 0, "line", da=0)
            at(p, [(3.13 + i * .092, .425)], .73, .010, "#B9A67E", pi / 2, "line", da=0)
        return p.render()
    return K.tex(PRE + "Inner", paint)


# ============================================================================ 材质
CHROME_WEB = "{ float q = N.z + (brk - .5) * .22; base *= mix(vec3(.50, .54, .58), vec3(1.12, 1.13, 1.12), smoothstep(-.06, .10, q)); base = mix(base, base * vec3(1.30, 1.28, 1.20), smoothstep(-.30, -.55, q)); }"
SIGN_WEB = "if (uv.y > .325 && uv.y < .452) c = mix(c, tx.rgb * wbTint * 1.12, wbNight * .94);"     # 灯牌、电子路牌那一排夜里自己亮


def mats():
    """借 m5_town 的材质表当底，换上车用的七种。"""
    M = T.M = T.Mats()
    w, tr, ch = tex_paint(), tex_trim(), tex_chrome()

    def body(nt, base, brk):
        return nt.mix(1.0, base, K.attr(nt, "paintcol", "Color", "OBJECT"), "MULTIPLY")

    def chrome(nt, base, brk):
        g = nt.node("ShaderNodeSeparateXYZ")
        nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], g.inputs[0])
        q = nt.math("ADD", g.outputs[2], nt.math("MULTIPLY", nt.math("SUBTRACT", brk, .5), .22))
        c = nt.mix(nt.smooth(q, -.06, .10), K.mul(nt, base, (.50, .54, .58)), K.mul(nt, base, (1.12, 1.13, 1.12)))
        return nt.mix(nt.smooth(q, -.30, -.55), c, K.mul(nt, c, (1.30, 1.28, 1.20)))
    metal = K.tex("TEX_M4_Props_Metal")
    for k, t, sp_, web, kw in (("paint", w, 3.2, {}, dict(extra=body)), ("trim", tr, 1.2, {}, {}), ("chrome", ch, .6, dict(body=CHROME_WEB), dict(extra=chrome)), ("metal", metal, .8, {}, {}), ("mid", w, 3.2, {}, {}),
                               ("lampF", ch, .6, dict(glow=1, glowColor="#FFF0C8"), {}), ("lampR", tr, 1.2, dict(glow=1, glowColor="#FF4A36"), {})):
        M.put(k, K.mat_paint("MAT_M7_" + k[0].upper() + k[1:], *t, sp_, **kw), K.mean_hex(t[0]), web)
    c, b = tex_atlas()
    M.put("inner", K.mat_paint("MAT_M7_Inner", c, b, 4.0), np.ones(3), dict(tail=SIGN_WEB))
    n = c.size[0]
    px = np.empty(len(c.pixels), np.float32)
    c.pixels.foreach_get(px)
    px = px.reshape(n, n, 4)[..., :3]
    for k in ("plain", "tweed", "canvas"):
        x0, y0, x1, y1 = [int(q / 4 * n) for q in CELL[k]]
        q = K.to_lin(px[y0 + 20:y1 - 20, x0 + 20:x1 - 20].reshape(-1, 3)).mean(0)
        BASE[k] = np.where(q <= .0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - .055)
    M.put("glass", K.mat_flat("MAT_M7_Glass", "#86A9B2"), np.ones(3), dict(side="double"))
    for k, a in (("glass", .74), ("lampF", .55)):                                                # 只为在 Blender 里看得进去：掺一份透明
        t = M.list[M.idx[k]].node_tree
        out = next(q for q in t.nodes if q.type == "OUTPUT_MATERIAL")
        src = out.inputs["Surface"].links[0].from_socket
        mx, tp = t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent")
        mx.inputs[0].default_value = a
        t.links.new(src, mx.inputs[1])
        t.links.new(tp.outputs[0], mx.inputs[2])
        t.links.new(mx.outputs[0], out.inputs["Surface"])
        M.list[M.idx[k]].surface_render_method = "BLENDED"
    T.LIT = tuple(k for k in T.LIT if k in M.idx) + ("lampF", "lampR", "glass")


BASE = {}


# ============================================================================ 曲线与曲面
class Line:
    """软折线：几个控制点连成折线再磨圆，soft 是磨圆的宽度（米）。两端按端头斜率外推。"""

    def __init__(self, pts, soft=.05, smooth=False):
        p, d = np.array(sorted(tuple(map(float, q)) for q in pts)), .002
        self.x = np.arange(p[0, 0] - .5, p[-1, 0] + .5, d)
        q = np.clip(self.x, p[0, 0], p[-1, 0])
        y = PG.spline(q, p[:, 0], p[:, 1]) if smooth else np.interp(q, p[:, 0], p[:, 1])
        s0, s1 = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in ((p[0], p[1]), (p[-2], p[-1]))]
        y = y + np.minimum(self.x - p[0, 0], 0) * s0 + np.maximum(self.x - p[-1, 0], 0) * s1
        n = int(soft / d)
        for _ in range(2):
            if n > 1:
                y = np.convolve(np.pad(y, n, "edge"), np.ones(n) / n, "same")[n:-n]
        self.y = y

    def __call__(self, v):
        return np.interp(v, self.x, self.y)


line = lambda q, soft=.05: q if callable(q) else (lambda v, q=float(q): np.full(np.shape(v), q)) if np.isscalar(q) else Line(q, soft)


class Chart:
    """曲面的一种展开：fn(a, b) → 点。a × b 朝外。"""

    def __init__(self, fn):
        self.fn = fn

    def N(self, a, b, e=.004):
        return unit(np.cross(self.fn(a + e, b) - self.fn(a - e, b), self.fn(a, b + e) - self.fn(a, b - e)))

    def P(self, a, b, off=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        p = self.fn(a, b)
        return p + np.asarray(off, float)[..., None] * self.N(a, b) if np.any(off) else p


class Cap(Chart):
    """顶面、引擎盖：z = prof(y) − 拱高。"""

    def __init__(self, prof, crown=.03, half=.7, soft=.10, pw=2.0):
        self.prof, self.crown, self.half, self.pw = line(prof, soft), crown, half, pw
        super().__init__(lambda x, y: np.stack([x, y, self.z(x, y)], -1))

    def z(self, x, y):
        return self.prof(y) - self.crown * np.abs(x / self.half) ** self.pw


class Skin(Chart):
    """水平切面叠成的车身。w 半宽、f 车头、r 车尾都是高度的函数；cf/cr 转角长，nf/nr 转角方圆；cap 是盖在上面的 Cap，rad 是两者之间的圆角。展开坐标 u 从车头正中沿 +x 侧绕到车尾（全周长 2U），t 是高度，超过圆角起点后沿圆角走弧长。"""

    def __init__(self, w, f, r, cf=.35, cr=.30, nf=3.0, nr=3.4, bow=.02, cap=None, rad=.06, disp=None, soft=.05, zref=.6, K_=40, ymh=None):
        self.w, self.f, self.r, self.cf, self.cr = line(w, soft), line(f, soft), line(r, soft), line(cf), line(cr)
        self.nf, self.nr, self.bow, self.cap, self.rad, self.disp = nf, nr, bow, cap, rad, disp
        y0, y1 = float(self.f(zref)), float(self.r(zref))
        self.ym, self.yh = ymh or ((y0 + y1) / 2, (y1 - y0) / 2)
        self.q = np.r_[np.linspace(0, 1, K_), np.linspace(1, 2, 24)[1:], np.linspace(2, 3, K_)[1:]]
        x, y = self.con(self.q, np.full(len(self.q), zref))
        self.u = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        self.U, self.ze = float(self.u[-1]), None
        if cap:
            z = np.full(len(self.u), float(cap.prof(self.ym)) - rad)
            for _ in range(40):
                p, n = self.base(self.u, z), self.nb(self.u, z)
                m = cap.N(p[:, 0], p[:, 1])
                e = p - rad * n + rad * m
                z = z + cap.z(e[:, 0], e[:, 1]) - e[:, 2]
            self.ze = z
        super().__init__(self.full)

    def con(self, q, z):
        w, f, r, cf, cr = self.w(z), self.f(z), self.r(z), self.cf(z), self.cr(z)
        th = np.where(q <= 1, q, np.where(q >= 2, 3 - q, 1)) * pi / 2
        n = np.where(q < 1.5, self.nf, self.nr)
        sn, cs = np.abs(np.sin(th)), np.abs(np.cos(th))
        cs = np.where(cs < 1e-9, 0, cs)
        rho = (sn ** n + cs ** n) ** (-1 / n)
        y1, y2 = f + cf, r - cr
        y = np.where(q <= 1, y1 - cf * rho * cs, np.where(q >= 2, y2 + cr * rho * cs, y1 + (y2 - y1) * (q - 1)))
        x = w * rho * sn
        x = x * self.taper(y)
        if self.disp:
            x = x + self.disp(y, z) * np.clip(rho * sn, 0, 1) ** 6
        return x, y

    def taper(self, y):
        return 1 - self.bow * np.clip((y - self.ym) / self.yh, -1.2, 1.2) ** 2

    def xs(self, y, z):
        """侧面某点的半宽。"""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        cf, cr = self.cf(z), self.cr(z)
        a, b = np.clip((self.f(z) + cf - y) / cf, 0, 1), np.clip((y - self.r(z) + cr) / cr, 0, 1)
        v = np.where(a > 0, (1 - a ** self.nf) ** (1 / self.nf), (1 - b ** self.nr) ** (1 / self.nr))
        x = self.w(z) * v * self.taper(y)
        return x + (self.disp(y, z) * v ** 6 if self.disp else 0)

    def ye(self, x, z, rear=False):
        """车头 / 车尾某点的 y。"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        n, c = (self.nr, self.cr(z)) if rear else (self.nf, self.cf(z))
        y = self.r(z) if rear else self.f(z)
        for _ in range(4):
            v = np.clip(np.abs(x) / (self.w(z) * self.taper(y)), 0, 1)
            k = c * (1 - (1 - v ** n) ** (1 / n))
            y = self.r(z) - k if rear else self.f(z) + k
        return y

    def _fold(self, u):
        v = np.mod(np.asarray(u, float) + self.U, 2 * self.U) - self.U
        return np.where(v < 0, -1.0, 1.0), np.abs(v)

    def base(self, u, z):
        g, v = self._fold(u)
        x, y = self.con(np.interp(v, self.u, self.q), z)
        return np.stack([g * x, y, np.broadcast_to(z, np.shape(x))], -1)

    def nb(self, u, z, e=.004):
        return unit(np.cross(self.base(u + e, z) - self.base(u - e, z), self.base(u, z + e) - self.base(u, z - e)))

    def edge(self, u):
        return np.interp(self._fold(u)[1], self.u, self.ze)

    def full(self, u, t):
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float))
        if self.ze is None:
            return self.base(u, t)
        ze = self.edge(u)
        p, over = self.base(u, np.minimum(t, ze)), np.clip((t - ze) / self.rad, 0, pi / 2)
        if (over > 0).any():
            n = self.nb(u, np.minimum(t, ze))
            m = self.cap.N(p[..., 0], p[..., 1])
            d = unit(n * np.cos(over)[..., None] + m * np.sin(over)[..., None])
            p = np.where((over > 0)[..., None], p - self.rad * n + self.rad * d, p)
        return p

    def dirn(self, u, t):
        """顶圈的法线，按圆角直接算；转角比圆角还小的地方差分会翻面。"""
        ze = self.edge(u)
        z, th = np.minimum(t, ze), np.clip((t - ze) / self.rad, 0, pi / 2)[..., None]
        p, n = self.base(u, z), self.nb(u, z)
        return unit(n * np.cos(th) + self.cap.N(p[..., 0], p[..., 1]) * np.sin(th))

    # 展开坐标之间的换算
    def us(self, y, z, g=1):
        """侧面 (y, z) → u。"""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
        cf, cr = self.cf(z), self.cr(z)
        y1, y2 = self.f(z) + cf, self.r(z) - cr
        a, b = np.clip((y1 - y) / cf, 0, 1), np.clip((y - y2) / cr, 0, 1)
        q = np.where(y < y1, np.arctan2((1 - a ** self.nf) ** (1 / self.nf), a) / (pi / 2), np.where(y > y2, 3 - np.arctan2((1 - b ** self.nr) ** (1 / self.nr), b) / (pi / 2), 1 + (y - y1) / (y2 - y1)))
        return g * np.interp(q, self.q, self.u)

    def uf(self, x, z, rear=False):
        """车头（车尾）(x, z) → u。车尾以 U 为正中，x 为从车后看过去朝右。"""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        n = self.nr if rear else self.nf
        v = np.clip(np.abs(x) / (self.w(z) * self.taper(self.ye(x, z, rear))), 0, 1)
        u = np.interp(np.arctan2(v, (1 - v ** n) ** (1 / n)) / (pi / 2), self.q[:40], np.arange(40.0))
        k = np.interp(u, np.arange(40.0), self.u[-40:][::-1] if rear else self.u[:40])
        return self.U + np.sign(x) * (self.U - k) if rear else np.sign(x) * k

    def flank(self, g):
        return Chart(lambda a, b: np.stack([g * self.xs(g * a, b), g * a, np.broadcast_to(b, np.shape(a))], -1))

    rstep = .35                                                                                  # 顶圈直边的采样间距

    def ring(self):
        """顶圈的采样点。侧板上沿和圆角共用，接缝才不会一高一低。"""
        key = ("ring", FINE[0])
        if key not in self.__dict__:
            self.__dict__[key] = self.rows(self.rstep, 6) if FINE[0] else self.rows(.9, 2)
        return self.__dict__[key]

    def rows(self, step, turn=8):
        """绕一圈的采样：转角密、直边按 step。"""
        i = np.r_[np.arange(0, 39, 39 / turn), np.linspace(39, 62, max(2, int((self.u[62] - self.u[39]) / step) + 1)), 62 + np.arange(39 / turn, 39.5, 39 / turn)]
        u = np.interp(np.unique(np.round(i, 3)), np.arange(len(self.u)), self.u)
        return np.r_[u, 2 * self.U - u[-2:0:-1]]


def shoulder(pts, zb, rad, soft=.05):
    """下车身的半宽：主体磨圆折线，到腰线 zb 处按 rad 圆弧收进去，和翼子板上沿的圆角同一个形状。"""
    b = Line(pts, soft)
    return lambda z: b(z) - rad + np.sqrt(np.maximum(rad ** 2 - np.clip(np.asarray(z) - zb + rad, 0, rad) ** 2, 0))


def duo(lo, up, zb):
    """有引擎盖的车：腰线 zb 以下取下车身 lo，以上取驾驶舱 up，两者只有车头轮廓不同，侧面和车尾连成一张。"""
    pw = lambda m, n: (lambda z: np.where(np.asarray(z) < zb, m(z), n(z)))
    S = Skin(pw(lo.w, up.w), pw(lo.f, up.f), pw(lo.r, up.r), pw(lo.cf, up.cf), pw(lo.cr, up.cr), lo.nf, lo.nr, lo.bow, up.cap, up.rad, lo.disp, ymh=(lo.ym, lo.yh))
    S.lo, S.up, S.zb = lo, up, zb
    return S


plane = lambda o, ex, ey: Chart(lambda a, b: A3(*o) + np.asarray(a)[..., None] * A3(*ex) + np.asarray(b)[..., None] * A3(*ey))


# ============================================================================ 展开图上的多边形
def rpoly(P, r=.03, n=None):
    """多边形磨圆角。r 可逐角给。"""
    P, n = np.asarray(P, float), (n or 2) if FINE[0] else 1
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    out = []
    for i in range(len(P)):
        a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        ea, ec = (a - b) / la, (c - b) / lc
        h = math.acos(float(np.clip(ea @ ec, -1, 1))) / 2
        d = min(r[i] / max(math.tan(h), 1e-3), .49 * la, .49 * lc)
        if r[i] <= 0 or d < 1e-4 or h > 1.5:
            out.append(b)
            continue
        for k in np.linspace(0, 1, n + 1):
            out.append((1 - k) ** 2 * (b + ea * d) + 2 * k * (1 - k) * b + k ** 2 * (b + ec * d))
    return np.array(out)


def arcp(y, z, R, a0, a1, n=None):
    """圆弧上的点，角度从 +y 起逆时针（度）。"""
    n = n or (max(3, int(abs(a1 - a0) / 15)) if FINE[0] else max(2, int(abs(a1 - a0) / 40)))
    t = np.radians(np.linspace(a0, a1, n + 1))
    return [(y + R * cos(k), z + R * sin(k)) for k in t]


area = lambda P: .5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))


def inside(Q, loops):
    """奇偶规则：点在不在这些环围出的区域里。"""
    c = np.zeros(len(Q), bool)
    for L in loops:
        a, b = L, np.roll(L, -1, 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            h = ((a[None, :, 1] > Q[:, None, 1]) != (b[None, :, 1] > Q[:, None, 1])) & (Q[:, None, 0] < (b[None, :, 0] - a[None, :, 0]) * (Q[:, None, 1] - a[None, :, 1]) / (b[None, :, 1] - a[None, :, 1]) + a[None, :, 0])
        c ^= h.sum(1) % 2 == 1
    return c


def dens(P, step, closed=True, fl=None):
    """长边按 step 等分，返回点和逐边标记。"""
    P = np.asarray(P, float)
    Q = np.vstack([P, P[:1]]) if closed else P
    out, f = [], []
    for i in range(len(Q) - 1):
        n = max(1, int(math.ceil(np.linalg.norm(Q[i + 1] - Q[i]) / step - .2)))
        out += [Q[i] + (Q[i + 1] - Q[i]) * k / n for k in range(n)]
        f += [1.0 if fl is None else fl[i]] * n
    return np.array(out if closed else out + [Q[-1]]), np.array(f)


def inset(L, d, closed=True):
    """把环往左手边（逆时针环的里面）推 d；d 逐边给，0 就是不动。"""
    e = unit((np.roll(L, -1, 0) if closed else np.vstack([L[1:], 2 * L[-1:] - L[-2:-1]])) - L)
    n = np.stack([-e[:, 1], e[:, 0]], 1)
    d = np.broadcast_to(np.asarray(d, float), (len(L),)) if closed else np.r_[np.broadcast_to(np.asarray(d, float), (len(L) - 1,)), np.broadcast_to(np.asarray(d, float), (len(L) - 1,))[-1:]]
    n0, d0 = np.roll(n, 1, 0).copy(), np.roll(d, 1).copy()
    if not closed:
        n0[0], d0[0] = n[0], d[0]
    det = n0[:, 0] * n[:, 1] - n0[:, 1] * n[:, 0]
    sk = np.abs(det) > .12
    s = np.where(sk, det, 1)
    v = np.stack([(d0 * n[:, 1] - d * n0[:, 1]) / s, (n0[:, 0] * d - n[:, 0] * d0) / s], 1)
    w = unit(n + n0) * (((d + d0) / 2) / np.maximum((unit(n + n0) * n).sum(1), .5))[:, None]
    v = np.where(sk[:, None], v, w)
    m, lim = np.linalg.norm(v, axis=1), 3.5 * np.maximum(np.abs(d), np.abs(d0))
    return L + v * np.minimum(1, lim / np.maximum(m, 1e-9))[:, None]


FINE = [True]
COUNT = {} if os.environ.get("M7_COUNT") else None                                              # 统计每种部件花了多少面


# ============================================================================ 攒件
class Car(T.Asm):
    """一辆车的一个物体。FINE 关掉时只留 mid=True 的大件，全部并进一种材质。"""
    MID = dict(glass=GLASS_MID, lampF="#EFE9D6", lampR="#B5402F", chrome="#B9BFBF")
    split = None                                                                                 # (高度, 材质, 颜色)：漆面在这个高度以上换成固定颜色

    def put(self, p, mat="trim", col=WHITE, j=0.0, k=None, mid=False, cell=None, keep=False, **kw):
        if self.split and mat == "paint":
            z, m2, c2 = self.split
            V = p.V @ self.st[-1][0].T + self.st[-1][1] - self.st[0][1]
            hi = np.array([V[list(f), 2].mean() > z for f in p.F])
            if hi.any():
                L = np.cumsum([0] + [len(f) for f in p.F])
                for sel, m_, c_ in ((hi, m2, c2), (~hi, "paint*", col)):
                    if sel.any():
                        ii = np.where(sel)[0]
                        q = K.Piece(p.V, [p.F[i] for i in ii], p.wear[ii], None if p.uv is None else np.asarray(p.uv)[np.concatenate([np.arange(L[i], L[i + 1]) for i in ii])])
                        self.put(q, m_, c_, j, k, mid, cell, **kw)
                return self
        mat = mat.rstrip("*")
        if COUNT is not None and FINE[0]:
            f = [sys._getframe(i).f_code.co_name for i in (1, 2, 3)]
            f = [q for q in f if q not in ("put", "strip", "soft", "hard", "tube", "turned", "<module>", "build")][:1]
            COUNT[(self.name, *f)] = COUNT.get((self.name, *f), 0) + sum(len(q) - 2 for q in p.F)
        if not FINE[0]:
            if not mid:
                return self
            tone = self.MID.get(mat, col if isinstance(col, str) else WHITE)
            p = p.copy()
            if mat != "paint" or p.uv is None:
                p.uv = p.copy().box_uv().uv
                v = p.uv[:, 1]                                                                    # 避开泥尘那条
                p.uv[:, 1] = .6 + (v - v.min()) * min(1.0, 2.4 / max(np.ptp(v), 1e-6))
            if mat != "paint":
                p.uv[:, 0] -= 64.0                                                               # 3.2 的整数倍
            return super().put(p, "mid", tone, j, k=k, **kw)
        if mat == "inner":
            cell = cell or "plain"
            p = p.copy()
            if not keep:
                p.uv = fit(p, cell, self.rng)
            c = K.tint_of(col, BASE[cell]) if cell in BASE else K.to_lin(col)
            return super().put(p, mat, "#FFFFFF", j, k=np.outer(np.ones(len(p.V)) if k is None else k, c), **kw)
        if mat in ("lampF", "lampR") and col in (WHITE, "#FFFFFF"):
            col = dict(lampF="#F6F2E4", lampR="#C23A2E")[mat]
        if p.uv is None:
            p = p.copy().box_uv(None if mat == "paint" else self.rng)
            if mat == "paint":                                                                    # 小漆件避开贴图最下面那条泥尘
                p.uv[:, 1] += .7 - p.uv[:, 1].min()
        return super().put(p, mat, col, j, k=k, **kw)

    def finish(self, coll, at, occ=.55, sharp=38, tint=None):
        ob = self.done(coll, tuple(at), None, occ=occ, sharp=sharp)
        ob["paintcol"] = [float(v) for v in K.to_lin(tint or "#FFFFFF")]
        return ob


def fit(p, cell, rng=None):
    """盒式投影的 UV 缩放平移到图集的一格里：一米对一格单位的 1.6 倍，放不下才缩；位置在格内随机，免得每件都是同一块笔触。"""
    x0, y0, x1, y1 = CELL[cell]
    q = p.copy().box_uv().uv
    lo, hi = q.min(0), q.max(0)
    s = A2(x1 - x0 - .06, y1 - y0 - .06)
    k = min(1.6, *(s / np.maximum(hi - lo, 1e-6)))
    room = (s - (hi - lo) * k) / 2
    return (q - (lo + hi) / 2) * k + A2((x0 + x1) / 2, (y0 + y1) / 2) + (rng.uniform(-1, 1, 2) * room if rng is not None and cell in BASE else 0)


def pic(a, cell, p, ex, ey, w, h, col=WHITE, mat="inner", m=.010, mid=False, occ=.3):
    """把图集的一格贴在以 p 为中心、ex × ey 朝外的矩形上。"""
    x0, y0, x1, y1 = CELL[cell]
    m = .045 if cell == "wood" else m
    p, ex, ey = A3(*p), unit(A3(*ex)) * w / 2, unit(A3(*ey)) * h / 2
    q = T.quad(p - ex - ey, p + ex - ey, p + ex + ey, p - ex + ey, [(x0 + m, y0 + m), (x1 - m, y0 + m), (x1 - m, y1 - m), (x0 + m, y1 - m)])
    a.put(q, mat, "#FFFFFF" if col is WHITE else col, cell=cell, occ=occ, mid=mid, keep=True)


def cutz(L, z, fl=None):
    """环与横线 b=z 的交点插进去，让换色的线正好落在边上。"""
    out, f = [], []
    for i in range(len(L)):
        p, q = L[i], L[(i + 1) % len(L)]
        out.append(p)
        f.append(1.0 if fl is None else fl[i])
        if (p[1] - z) * (q[1] - z) < -1e-9:
            out.append(p + (q - p) * (z - p[1]) / (q[1] - p[1]))
            f.append(f[-1])
    return np.array(out), np.array(f)


def tri(outer, holes=(), step=.14, rows=(), cut=None):
    """带洞多边形 → 顶点、三角。里面撒交错的点，rows 是要加密的横线。"""
    loops = [outer, *holes]
    B = np.concatenate([dens(L, step * .5)[0] for L in loops])
    lo, hi = outer.min(0), outer.max(0)
    V, E = [], []
    for L in loops:
        n = sum(map(len, V))
        V.append(L)
        E += [(n + i, n + (i + 1) % len(L)) for i in range(len(L))]
    for z in rows:
        n0, xs = sum(map(len, V)), np.arange(lo[0] + step * .3, hi[0], step)
        q = np.stack([xs, np.full(len(xs), z)], 1)
        ok = inside(q, loops) & (np.min(np.linalg.norm(q[:, None] - B[None], axis=2), 1) > .22 * step) if len(q) else np.zeros(0, bool)
        ii = np.where(ok)[0]
        V.append(q[ii])
        E += [(n0 + k, n0 + k + 1) for k in range(len(ii) - 1) if ii[k + 1] == ii[k] + 1]
        B = np.vstack([B, q[ii]]) if len(ii) else B
    if cut is not None:                                                                          # 换色线：边到边的硬约束
        Q = np.concatenate(V)
        ii = np.where(np.abs(Q[:, 1] - cut) < 1e-6)[0]
        ii = ii[np.argsort(Q[ii, 0])]
        for i, j in zip(ii[:-1], ii[1:]):
            n = max(1, int((Q[j, 0] - Q[i, 0]) / step))
            t = np.linspace(0, 1, n + 1)[:, None]
            q = Q[i] * (1 - t) + Q[j] * t
            if Q[j, 0] - Q[i, 0] > 1e-5 and inside(q[:1] * .5 + q[1:2] * .5, loops)[0]:
                n0 = sum(map(len, V))
                V.append(q[1:-1])
                k = [i, *range(n0, n0 + n - 1), j]
                E += list(zip(k[:-1], k[1:]))
                B = np.vstack([B, q])
    gy = np.arange(lo[1] + step * .4, hi[1], step * .87)
    G = [(x + (step / 2 if j % 2 else 0), y) for j, y in enumerate(gy) for x in np.arange(lo[0] + step * .25, hi[0], step)]
    if G:
        G = np.array(G)
        G = G[inside(G, loops)]
        if len(G):
            G = G[np.min(np.linalg.norm(G[:, None] - B[None], axis=2), 1) > .52 * step]
            V.append(G)
    V = np.concatenate([v for v in V if len(v)])
    vs, _, fs, *_ = delaunay_2d_cdt([K.Vector(v) for v in V], E, [], 0, 1e-5)
    vs = np.array([tuple(v) for v in vs])
    F = np.array([f for f in fs if len(f) == 3])
    F = F[inside(vs[F].mean(1), loops)]
    e, f = vs[F[:, 1]] - vs[F[:, 0]], vs[F[:, 2]] - vs[F[:, 0]]
    s = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    F = F[np.abs(s) > 1e-9]
    s = s[np.abs(s) > 1e-9]
    F[s < 0] = F[s < 0][:, ::-1]
    use = np.unique(F)
    mp = np.zeros(len(vs), int)
    mp[use] = np.arange(len(use))
    return vs[use], mp[F]


def panel(a, C, outer, holes=(), mat="paint", col=WHITE, step=.15, rows=(), free=(), lip=True, gap=.0035, ch=.0045, dp=.016, off=0.0, back=False, occ=.30, wear=.40, k=None, mid=True, floor=True, cell=None, lipcol=None, thick=0):
    """展开图上的一块板，贴到曲面 C 上。四周收倒棱、折边和缝底；free 是不收边的边号。holes 直接挖掉（窗、门、灯自己收边）。"""
    if not FINE[0]:
        if not mid:
            return
        step, lip, rows = max(step * (2.2 if isinstance(C, Skin) else 3.4), .30 if isinstance(C, Skin) else .5), False, ()
    outer = np.asarray(outer, float)
    fl = np.ones(len(outer))
    fl[list(free)] = 0
    if area(outer) < 0:
        outer, fl = outer[::-1], np.roll(fl[::-1], -1)
    L, fl = dens(outer, step * 1.35, fl=fl)
    H = [dens(np.asarray(h, float), step * 1.35)[0] for h in holes]
    cut = a.split[0] if a.split and mat == "paint" and not isinstance(C, Cap) else None
    S = inset(L, fl * (gap + ch)) if lip else L
    if cut is not None:
        S, H = cutz(S, cut)[0], [cutz(h, cut)[0] for h in H]
    V, F = tri(S, H, step, rows, cut)
    n = C.N(V[:, 0], V[:, 1])
    P = C.P(V[:, 0], V[:, 1], off)
    if k is None and mat == "paint":
        k = shade(P)
    p = K.Piece(P, [tuple(f[::-1] if back else f) for f in F], None, None)
    if cell is None and mat != "inner":
        p.uv = (V if not isinstance(C, Cap) else np.stack([V[:, 1], V[:, 0] + 1.7], 1))[[i for f in p.F for i in f]]
    a.put(p, mat, col, k=k, smooth=True, nrm=-n if back else n, occ=occ, mid=mid, cell=cell)
    if lip and fl.any():
        strip(a, C, L, [(gap + ch, off), (gap, off - ch * .8), (gap, off - (thick or dp))], mat, lipcol or col, fl=fl, wear=(wear, 0), occ=.5, cell=cell)
        if floor:
            strip(a, C, L, [(gap, off - dp), (-gap * 1.2, off - dp)], "trim", "#2C2F32", fl=fl, occ=.6)


def shade(P):
    """漆面上浅下深，下摆再罩一层土色。"""
    z = P[:, 2] + .03 * np.sin(P[:, 1] * 5.1) + .02 * np.sin(P[:, 1] * 13.7)
    k, m = .90 + .10 * np.clip((z - .20) / .55, 0, 1), np.clip((.46 - z) / .26, 0, 1)[:, None] ** 1.5 * .55
    return k[:, None] * ((1 - m) + m * A3(.86, .76, .60))


def strip(a, C, L, prof, mat="trim", col=RUBBER, closed=True, fl=None, wear=(), ends=False, occ=.35, back=False, mid=False, smooth=True, cell=None, k=None):
    """沿环（或开口折线）L 扫一条截面 prof=[(往左推多少, 抬高多少)]，从左到右。压条、胶条、窗洞侧壁、折边都用它。"""
    L = np.asarray(L, float)
    fl = np.ones(len(L) if closed else len(L) - 1) if fl is None else fl
    R = []
    for d, h in prof:
        q = inset(L, fl * d, closed)
        R.append(C.P(q[:, 0], q[:, 1], h))
    m, n = len(prof), len(L)
    V, F, w = np.stack(R, 1).reshape(-1, 3), [], []
    for i in range(n if closed else n - 1):
        if fl[i] == 0:
            continue
        i2 = (i + 1) % n
        for j in range(m - 1):
            f = (i * m + j, i * m + j + 1, i2 * m + j + 1, i2 * m + j)
            F.append(f[::-1] if back else f)
            w.append(wear[j] if j < len(wear) else 0.0)
    if ends and not closed:
        F += [tuple(range(m))[::-1], tuple((n - 1) * m + j for j in range(m))]
        w += [0, 0]
    if F:
        a.put(K.Piece(V, F, w, None), mat, col, smooth=smooth, occ=occ, mid=mid, cell=cell, k=k)


def cw(H):
    H = np.asarray(H, float)
    return H[::-1] if area(H) > 0 else H


def rib(a, C, P, w=.02, h=.008, mat="trim", col=RUBBER, step=.36, top=.62, mid=False, ends=True, occ=.3, base=-.002, wear=.35):
    """贴着曲面走的压条：装饰线、雨槽、格栅条、导轨。"""
    L = dens(np.asarray(P, float), step if FINE[0] else .8, closed=False)[0]
    strip(a, C, L, [(w / 2, base), (w / 2 * top, h), (-w / 2 * top, h), (-w / 2, base)], mat, col, closed=False, ends=ends, wear=(0, wear, 0), occ=occ, mid=mid, smooth=False)


def seam(a, C, P, w=.006, col="#5C5F62", step=.12):
    """画上去的缝：不需要真开口的地方用。"""
    L = dens(np.asarray(P, float), step, closed=False)[0]
    strip(a, C, L, [(w / 2, .0022), (-w / 2, .0022)], "trim", col, closed=False, occ=.1)


def window(a, C, H, th=.064, seal=.016, frame=RUBBER, trim="#D8D3C8", step=.20, glass=-.012, inner=True, h=.005, chrome=0):
    """一扇窗：外圈胶条、玻璃薄片、朝里的窗洞侧壁。th 是内外两层皮的距离。"""
    L = dens(cw(H), step if FINE[0] else .9)[0]
    if not FINE[0]:
        return panel(a, C, L, mat="glass", off=.002, lip=False)
    if chrome:
        strip(a, C, L, [(seal + chrome, 0), (seal + chrome * .4, h * 1.6), (seal, h * .8)], "chrome", CHROME, wear=(.3, .3))
    strip(a, C, L, [(seal, 0), (seal * .30, h), (-.003, glass)], "trim", frame, wear=(.15, 0))
    if inner:
        strip(a, C, L, [(-.003, glass), (.0, -th)], "inner", trim, occ=.25)
    panel(a, C, inset(L, .004), mat="glass", off=glass, lip=False, step=max(step, .18), occ=.05)


def opening(a, C, H, depth=.055, mat="paint", col=WHITE, ch=.0045, step=.20, cell=None):
    """车身上的门洞：倒棱 + 门框侧壁。"""
    L = dens(cw(H), step)[0]
    strip(a, C, L, [(ch, 0), (0, -ch * .8), (0, -depth * .6)], mat, col, wear=(.4, 0), occ=.35, cell=cell)
    strip(a, C, L, [(0, -depth * .6), (-.008, -depth * .7), (0, -depth)], "trim", RUBBER, occ=.4)


def liner(a, C, outer, holes=(), col="#CFC9BC", off=-.055, step=.34, rows=(), cell=None, occ=.22, k=None):
    """车里那层皮，朝里。"""
    if FINE[0]:
        panel(a, C, outer, holes, "inner", col, step, rows, lip=False, off=off, back=True, occ=occ, mid=False, cell=cell, k=k)


def crown(a, S, mat="paint", col=WHITE, n=4, off=0.0, back=False, r0=-.012, occ=.25, u=None, mid=True, closed=True):
    """车身侧面和顶面之间那圈圆角。返回顶面边界 (x, y)。"""
    us = u if u is not None else S.ring()
    n = n if FINE[0] else 2
    ze = S.edge(us)
    r0 = r0 if FINE[0] else -.035
    t = np.concatenate([(ze + r0)[None]] + [(ze + S.rad * pi / 2 * i / n)[None] for i in range(n + 1)])
    U_ = np.broadcast_to(us, t.shape)
    lift = np.zeros(t.shape)
    lift[0] = .0025 * (-1 if back else 1)                                                        # 压在侧板上的那一圈略抬起来，换色处不打架
    N = S.dirn(U_, t)
    P = S.full(U_, t) + (off + lift)[..., None] * N
    m, q, F = t.shape[0], len(us), []
    for i in range(m - 1):
        for j in range(q if closed else q - 1):
            f = (i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j)
            F.append(f[::-1] if back else f)
    p = K.Piece(P.reshape(-1, 3), F)
    if mat != "inner":
        p.uv = np.stack([U_.ravel(), t.ravel()], 1)[[i for f in F for i in f]]
    a.put(p, mat, col, smooth=True, nrm=(-N if back else N).reshape(-1, 3), occ=occ, mid=mid)
    return P[-1][:, :2]


def roof(a, S, mat="paint", col=WHITE, step=.35, lining="#DAD5C9", holes=(), rows=(), off=-.05):
    """顶圆角 + 顶盖 + 里面的顶棚。"""
    top = crown(a, S, mat, col)
    panel(a, S.cap, top, holes, mat, col, step=step, lip=False, occ=.1, k=1.0)
    if FINE[0]:
        crown(a, S, "inner", lining, off=off, back=True, n=2, occ=.2, mid=False)
        liner(a, S.cap, top, holes, lining, off=off, step=.5)
    return top


def rbox(x0, x1, y0, y1, z0, z1, r=.03, puff=0.0, skip="", seg=1):
    """圆角软块，法线按圆角算，看着是软的。puff 让大面微微鼓起。"""
    c, h = A3((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), np.abs(A3(x1 - x0, y1 - y0, z1 - z0)) / 2
    r = min(r, *(h * .98))
    g = [np.unique(np.r_[-q, -q + r, *([0.0] if puff else []), q - r, q].round(6)) for q in h]
    V, N, F, idx = [], [], [], {}
    for ax in range(3):
        for s in (-1, 1):
            if "xyz"[ax] + "-+"[s > 0] in skip:
                continue
            b, d = (ax + 1) % 3, (ax + 2) % 3
            ii = np.empty((len(g[b]), len(g[d])), int)
            for i, u in enumerate(g[b]):
                for j, v in enumerate(g[d]):
                    p = np.zeros(3)
                    p[ax], p[b], p[d] = s * h[ax], u, v
                    core = np.clip(p, -(h - r), h - r)
                    n = unit(p - core)
                    q = core + r * n
                    if puff:
                        q[ax] += s * puff * max(0, 1 - (u / h[b]) ** 2) * max(0, 1 - (v / h[d]) ** 2)
                        n = unit(n + (0 if abs(n[ax]) < .99 else 1) * np.array([0, 0, 0]))
                    key = tuple(q.round(5))
                    if key not in idx:
                        idx[key] = len(V)
                        V.append(q + c)
                        N.append(n)
                    ii[i, j] = idx[key]
            for i in range(len(g[b]) - 1):
                for j in range(len(g[d]) - 1):
                    f = [ii[i, j], ii[i + 1, j], ii[i + 1, j + 1], ii[i, j + 1]]
                    f = f if s > 0 else f[::-1]
                    f = [v for t, v in enumerate(f) if v != f[t - 1]]
                    if len(f) > 2:
                        F.append(tuple(f))
    p = K.Piece(V, F)
    p.nrm = np.array(N)
    return p


def soft(a, *b, r=.03, puff=0.0, mat="inner", col="#8C8A84", cell=None, mid=False, occ=.35, skip="", **kw):
    if not FINE[0]:
        return a.put(T.box(*b, skip="".join({"x-": "l", "x+": "r", "y-": "f", "y+": "k", "z-": "b", "z+": "t"}[q] for q in ([skip] if skip else []))), mat, col, mid=mid, occ=occ)
    p = rbox(*b, r=r, puff=puff, skip=skip)
    a.put(p, mat, col, smooth=True, nrm=p.nrm, cell=cell, mid=mid, occ=occ, **kw)


def hard(a, *b, r=.01, mat="trim", col=BLACK, mid=False, wear=.35, occ=.45, skip="", **kw):
    """小硬件：倒角盒，44 个三角；r=0 是直角盒。"""
    x0, x1, y0, y1, z0, z1 = b
    b = (min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))
    p = T.box(*b, skip, wear * .5) if r == 0 or not FINE[0] else T.cbox(a.rng, *b, r, 0.0, wear)
    a.put(p, mat, col, occ=occ, mid=mid, **kw)


def tube(a, P, r, mat="trim", col=BLACK, n=6, caps=True, mid=False, occ=.4, **kw):
    p = K.tube(P, r, n if FINE[0] else 3, caps=caps)
    if mat == "inner":
        p.uv = None
    a.put(p, mat, col, smooth=True, occ=occ, mid=mid, **kw)


def turned(a, prof, n, p, d, mat="trim", col=BLACK, mid=False, sq=1.0, occ=.4, smooth=True, up=(0, 0, 1), **kw):
    """旋转体：轴从 p 指向 d。prof=[(半径, 沿轴)]，顺着轴往外写，半径收到 0 封口。"""
    q = K.lathe(prof, n if FINE[0] else max(5, n // 3))
    q.V[:, 1] *= sq
    z = unit(A3(*d))
    x = unit(np.cross(A3(*up), z)) if abs(z @ A3(*up)) < .99 else A3(1, 0, 0)
    q.turn(np.stack([x, np.cross(z, x), z], 1)).move(*p)
    if mat == "inner":
        q.uv = None
    a.put(q, mat, col, smooth=smooth, occ=occ, mid=mid, **kw)


def extr(a, P, x0, x1, b=.012, mat="inner", col="#5B5E60", mid=False, occ=.35, cell=None, smooth=False, wear=.15, S=None, off=.065):
    """(y, z) 截面沿 X 拉成条，两端收一点倒角；给了 S 就把两端修到车壳里面。"""
    P = np.asarray(P, float)
    c = P.mean(0)
    k = lambda x, s: np.column_stack([np.full(len(P), x), c + (P - c) * s])
    e = 1 - 2 * b / max(np.ptp(P[:, 0]), np.ptp(P[:, 1]))
    p = PG.loft([k(x0, e), k(x0 + b, 1), k(x1 - b, 1), k(x1, e)] if b else [k(x0, 1), k(x1, 1)])
    p.wear[:] = 0
    p.wear[:-2:3 if b else 1] = wear
    if S:
        lim = S.xs(p.V[:, 1], p.V[:, 2]) - off
        p.V[:, 0] = np.clip(p.V[:, 0], -lim, lim)
    if mat == "inner":
        p.uv = None
    a.put(p, mat, col, occ=occ, mid=mid, cell=cell, smooth=smooth)


def sheetp(a, fn, nu, nv, mat="paint", col=WHITE, flip=False, both=False, mid=False, occ=.35, cell=None, k=None, nrm=True):
    """参数曲面 fn(u, v)，0–1。both 两面都要。"""
    if not FINE[0]:
        nu, nv = max(2, nu // 3), max(1, nv // 3)
    C = Chart(lambda u, v: np.asarray(fn(u, v), float))
    p = K.sheet(lambda u, v: C.fn(u, v), nu, nv, 1, 1, flip=flip)
    U, V = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))]
    n = C.N(np.clip(U, .006, .994), np.clip(V, .006, .994)) * (-1 if flip else 1)
    p.uv = None
    a.put(p, mat, col, smooth=True, nrm=n, occ=occ, mid=mid, cell=cell, k=k)
    if both:
        q = p.copy()
        q.F = [f[::-1] for f in q.F]
        a.put(q, mat, col, smooth=True, nrm=-n, occ=occ, mid=False, cell=cell, k=k)


# ============================================================================ 通用部件
def lamp(a, C, H, bulbs=(), depth=.075, rim=("trim", RUBBER), lens="lampF", bowl="#C9CED0", step=.14, lift=.004, mid=True, bezel=.010):
    """异形大灯：挖洞、灯腔、反光碗加灯泡，外面盖灯罩。bulbs=[(a, b, 半径)] 在同一张展开图上。"""
    L = dens(cw(H), step if FINE[0] else .5)[0]
    if not FINE[0]:
        return panel(a, C, L, mat=lens, off=.003, lip=False)
    strip(a, C, L, [(bezel, 0), (bezel * .7, .004), (0, .004), (0, -.006)], *rim, wear=(0, .3))
    strip(a, C, L, [(0, -.004), (-.006, -depth)], "chrome", bowl, occ=.3)
    panel(a, C, inset(L, -.004), mat="chrome", col=bowl, off=-depth, lip=False, step=.2, occ=.3)
    for x, z, r in bulbs:
        o, n = C.P(A2(x), A2(z), -depth + .004)[0], C.N(A2(x), A2(z))[0]
        big = r > .055
        turned(a, ([(r * 1.08, r * .1)] if big else []) + [(r * 1.08, r * .62), (r * .92, r * .62), (r * .62, r * .16), (.0, .003)], 10 if big else 8, o, n, "chrome", CHROME, occ=.15)
        turned(a, [(r * .24, .0), (r * .24, r * .45), (0, r * .62)] if big else [(r * .3, 0), (0, r * .5)], 6 if big else 5, o, n, "trim", "#F7EBC4", occ=.1)
    panel(a, C, inset(L, .002), mat=lens, off=lift, lip=False, step=max(step, .12), occ=.05)


def tail(a, C, H, cuts=(), step=.22, lift=.010, rim=("trim", RUBBER), col="lampR", mid=True):
    """尾灯：鼓出来的灯罩，外圈一道黑框。cuts=[(多边形, 颜色)] 是里头的转向灯、倒车灯。"""
    L = dens(cw(H), step if FINE[0] else .4)[0]
    if not FINE[0]:
        return panel(a, C, L, mat=col, off=.004, lip=False)
    strip(a, C, L, [(.010, 0), (.008, lift * .7), (0, lift * .7)], *rim, wear=(0, .3))
    strip(a, C, L, [(0, lift * .7), (-.006, lift * 1.3), (-.009, lift * 1.4)], col, "#FFFFFF", occ=.1)
    panel(a, C, inset(L, -.009), mat=col, off=lift * 1.4, lip=False, step=max(step, .1), occ=.05)
    for P, c in cuts:
        Q = dens(cw(P), step)[0]
        strip(a, C, Q, [(.004, lift * 1.35), (.003, lift * 1.9), (0, lift * 1.9)], "trim", RUBBER, occ=.1)
        panel(a, C, Q, mat="trim", col=c, off=lift * 1.9, lip=False, step=.1, occ=.05)


def grille(a, C, H, n=4, depth=.05, bar=(.020, .010), col=("trim", "#565B5E"), back="#26292B", vert=0, rim=None, step=.12, inset_=.004, mid=True):
    """格栅：深洞里一道道横条（或竖条）。"""
    L = dens(cw(H), step if FINE[0] else .5)[0]
    if not FINE[0]:
        return panel(a, C, L, mat="trim", col="#4A4E50", off=.002, lip=False)
    if rim:
        strip(a, C, L, [(.018, 0), (.015, .012), (.003, .012), (0, .0)], *rim, wear=(0, .4))
    strip(a, C, L, [(0, .0), (0, -depth)], "trim", back, occ=.6)
    panel(a, C, inset(L, -.003), mat="trim", col=back, off=-depth, lip=False, step=.3, occ=.6)
    lo, hi = L.min(0), L.max(0)
    m = vert or n
    for i in range(m):
        q = (i + .5) / m
        t = np.linspace(0, 1, 9)
        P = np.stack([lo[0] + (hi[0] - lo[0]) * t, np.full(9, lo[1] + (hi[1] - lo[1]) * q)], 1) if not vert else np.stack([np.full(9, lo[0] + (hi[0] - lo[0]) * q), lo[1] + (hi[1] - lo[1]) * t], 1)
        ok = np.where(inside(P, [L]))[0]
        if len(ok) > 1:                                                                          # 两端顶到框上
            e = (P[1] - P[0])
            s, f = P[ok[0]].copy(), P[ok[-1]].copy()
            for v, d in ((s, -e), (f, e)):
                for _ in range(12):
                    if inside((v + d / 12)[None], [L])[0]:
                        v += d / 12
            rib(a, C, [s, f], bar[0], -inset_, *col, step=.2, base=-depth * .6, ends=False)


def plate(a, p, back=False, kind="plateW", tilt=0.0, w=.33, h=.165):
    """车牌，p 是牌面中心。"""
    if not FINE[0]:
        return
    s = 1 if back else -1
    with a.at(p, R=K.rot(-tilt * s, 0, pi if back else 0)):
        hard(a, -w / 2 - .008, w / 2 + .008, .002, .012, -h / 2 - .008, h / 2 + .008, r=.004, col="#8E9496")
        pic(a, kind, (0, .0005, 0), (1, 0, 0), (0, 0, 1), w, h)
        for x in (-w * .32, w * .32):
            turned(a, [(.008, 0), (.006, .004), (0, .005)], 6, (x, 0, h * .36), (0, -1, 0), "chrome", CHROME)


def handle(a, C, y, z, g=1, w=.13, col=("trim", BLACK), cup=True):
    """门把手：凹进去的扣手窝，上面横一根弧形把。"""
    if not FINE[0]:
        return
    c = g * y
    if cup:
        H = rpoly([(c - w * .42, z - .030), (c + w * .42, z - .030), (c + w * .42, z + .026), (c - w * .42, z + .026)], .022, 2)
        panel(a, C, H, mat="trim", col="#3A3D40", off=.0015, lip=False, step=.2, occ=.2)
        strip(a, C, cw(H), [(.004, 0), (.002, .003), (0, .001)], *col)
    t = np.linspace(-1, 1, 6)
    P = np.array([C.P(A2(c + q * w / 2), A2(z), .006 + .024 * (1 - q ** 4))[0] for q in t])
    u = A3(0, 0, 1)
    n = C.N(A2(c), A2(z))[0]
    sec = PG.rrect(.013, .026, .004)
    p = PG.loft([P[i] + sec[:, :1] * n + sec[:, 1:] * u for i in range(6)], wear=.3)
    a.put(p, *col, smooth=True, occ=.2)


def mirror(a, p, g=1, w=.17, h=.13, d=.09, arm=((0, 0, 0), (.06, 0, .02)), col=("paint", WHITE), stalk=BLACK, yaw=.18):
    """外后视镜：p 是镜壳中心；壳朝前圆、镜面朝后。arm 是从车身到镜壳的两点（相对 p）。"""
    if not FINE[0]:
        hard(a, p[0] - w / 2, p[0] + w / 2, p[1] - d / 2, p[1] + d / 2, p[2] - h / 2, p[2] + h / 2, r=0, mat=col[0], col=col[1], mid=True)
        return
    with a.at(p, yaw=-g * yaw):
        e = lambda s, r=.034: rpoly([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, 2) * s
        R = []
        for q, s in ((0, .97), (.10, 1), (.55, .96), (.85, .80), (1, .52)):                      # 从后口往前收
            sec = e(s)
            R.append(np.column_stack([sec[:, 0], np.full(len(sec), d * (.5 - q)), sec[:, 1]]))
        a.put(PG.loft(R), *col, smooth=True, occ=.2)
        for s, o, m, c in ((.95, .0010, "trim", RUBBER), (.84, .0025, "chrome", "#B4CCD2")):
            sec = e(s)
            a.put(K.Piece(np.column_stack([sec[:, 0], np.full(len(sec), d * .5 + o), sec[:, 1]]), [tuple(range(len(sec)))[::-1]]), m, c, occ=.05)
    q0, q1 = A3(*p) + A3(*arm[0]), A3(*p) + A3(*arm[1])
    tube(a, [q0, (q0 * .45 + q1 * .55), q1], [.014, .013, .016], "trim", stalk, 6)


def wiper(a, C, p0, p1, L=.42, ang=0.0, lift=.016, col=BLACK, g=1):
    """雨刮：p0 轴心、p1 刮片中点，都在展开图上；刮片贴着玻璃走。"""
    if not FINE[0]:
        return
    p0, p1 = A2(*p0), A2(*p1)
    P = [C.P(A2(*[p0[0]]), A2(p0[1]), .012)[0], C.P(A2((p0 + p1)[0] / 2), A2((p0 + p1)[1] / 2), lift + .016)[0], C.P(A2(p1[0]), A2(p1[1]), lift + .006)[0]]
    tube(a, P, [.010, .007, .005], "trim", col, 5)
    turned(a, [(.016, -.010), (.016, .012), (.010, .018), (0, .019)], 8, P[0], C.N(A2(p0[0]), A2(p0[1]))[0], "trim", col)
    e = A2(cos(ang), sin(ang)) * L / 2
    t = np.linspace(-1, 1, 7)
    rib(a, C, [p1 + e * q for q in t], .010, .013, col=col, step=.2, base=.001)


def ring3(R, r, n=20, m=6, arc=TAU):
    """圆环，轴 Z。"""
    t = np.arange(n + (arc < TAU)) * arc / n
    P = np.stack([R * np.cos(t), R * np.sin(t), 0 * t], 1)
    a = np.arange(m) * TAU / m
    V = np.concatenate([[(cos(q) * (R + r * cos(s)), sin(q) * (R + r * cos(s)), r * sin(s)) for s in a] for q in t])
    q = len(t)
    F = [(i * m + j, ((i + 1) % q) * m + j, ((i + 1) % q) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)]
    return K.Piece(V, F)


def steering(name, R=.18, r=.0125, col="#3E4245", spokes=3, pad="#4A4E51", hub=.05, dish=.045, kind=None):
    """方向盘：中心在原点、局部 Z 朝司机。"""
    a = Car(name + "_Steer", 31)
    a.put(ring3(R, r, 24, 7), "inner", col, smooth=True, occ=.2, cell="plain")
    up = {2: (0, pi), 3: (0, pi, -pi / 2), 4: (.35, pi - .35, -.35, pi + .35)}[spokes]
    for q in up:
        d = A3(cos(q), sin(q), 0)
        s = A3(-sin(q), cos(q), 0)
        P = [d * (hub * .6) - A3(0, 0, dish), d * (R * .55) - A3(0, 0, dish * .7), d * (R - r * .5)]
        W = [.030, .024, .018]
        R_ = [P[i] + PG.rrect(W[i] * 1.5, .012, .004)[:, :1] * s + PG.rrect(W[i] * 1.5, .012, .004)[:, 1:] * A3(0, 0, 1) for i in range(3)]
        p = PG.loft(R_)
        p.uv = None
        a.put(p, "chrome" if kind == "retro" else "inner", CHROME if kind == "retro" else pad, smooth=True, occ=.2)
    turned(a, [(.030, -dish - .16), (.030, -dish - .02), (hub, -dish - .012), (hub, -dish + .012), (hub * .8, -dish + .024), (0, -dish + .028)], 14, (0, 0, 0), (0, 0, 1), "inner", pad, occ=.25)
    turned(a, [(hub * .42, -dish + .026), (hub * .38, -dish + .033), (0, -dish + .034)], 10, (0, 0, 0), (0, 0, 1), "chrome", CHROME, occ=.1)
    return a


def axisR(tilt):
    """转向轴：从竖直面往后仰 tilt 度。返回以轴为 Z 的旋转矩阵，X 保持车身 −X 方向以外的水平轴。"""
    t = math.radians(tilt)
    z = A3(0, cos(t), sin(t))
    x = A3(-1, 0, 0)
    return np.stack([x, np.cross(z, x), z], 1)


def wheel(name, R, w, style="steel", rim=.62, col=SILVER, n=18, seed=41):
    """一只轮：轮心在原点、轴沿 X、外侧朝 +X。"""
    a = Car(name + "_Wheel", seed)
    X_ = (1, 0, 0)
    b, ri, h = w / 2, R * rim, w * .5
    m = n if FINE[0] else 8
    if not FINE[0]:
        a.put(K.lathe([(0, -b), (R * .92, -b), (R, -b * .5), (R, b * .5), (R * .92, b), (ri, b * .95)], m).turn(0, pi / 2, 0), "trim", "#43474A", smooth=True, mid=True)
        a.put(K.lathe([(ri, b * .95), (ri * .3, b * .7), (0, b * .7)], m).turn(0, pi / 2, 0), "trim", col, smooth=True, mid=True)
        return a
    dust = np.repeat([.95, 1.05, 1.32, 1.30, .72, 1.30, 1.32, 1.05, .92, .85], n)                  # 胎面沾土、沟里深
    turned(a, [(ri * .98, -b * .80), (R * .90, -b), (R, -b * .64), (R, -b * .12), (R * .974, 0), (R, b * .12), (R, b * .64), (R * .90, b), (ri * 1.06, b * .95), (ri, b * .84)], n, (0, 0, 0), X_, "trim", "#404447", occ=.35,
           k=np.stack([dust, dust * (1 - .06 * (dust > 1.1)), dust * (1 - .16 * (dust > 1.1))], 1))
    turned(a, [(0, -b * .3), (ri * .5, -b * .45), (ri * .98, -b * .80)], 12, (0, 0, 0), X_, "trim", "#33373A", occ=.5)
    lip = [(ri * 1.02, b * .84), (ri * 1.01, b * .92), (ri * .94, b * .90)]

    def face(prof, c, mt="trim", k=n):
        turned(a, prof, k, (0, 0, 0), X_, mt, c, occ=.3)

    def spoke(q, w0, w1, r0, r1, x0, x1, c, mt="trim", t=.018, tw=0.0):
        d0, d1 = A3(0, cos(q), sin(q)), A3(0, cos(q + tw), sin(q + tw))
        s0, s1 = np.cross(A3(1, 0, 0), d0), np.cross(A3(1, 0, 0), d1)
        P = [(d0 * r0, s0, w0, x0), (d0 * (r0 + r1) / 2 * .5 + d1 * (r0 + r1) / 2 * .5, unit(s0 + s1), (w0 + w1) / 2, (x0 + x1) / 2 + .006), (d1 * r1, s1, w1, x1)]
        V = np.array([[o + s * ww / 2 * f + A3(x + dx, 0, 0) for f, dx in ((-1, -t), (-.72, 0), (.72, 0), (1, -t))] for o, s, ww, x in P])
        F = [(i * 4 + j, i * 4 + j + 1, (i + 1) * 4 + j + 1, (i + 1) * 4 + j) for i in range(2) for j in range(3)]
        p = K.Piece(V.reshape(-1, 3), F, [0, .3, 0] * 2)
        nn = np.cross(p.V[F[1][1]] - p.V[F[1][0]], p.V[F[1][2]] - p.V[F[1][0]])[0]
        if nn < 0:
            p.F = [f[::-1] for f in p.F]
        a.put(p, mt, c, occ=.25)

    def nuts(k, r, x, c="#8E9496", s=.009):
        for i in range(k):
            q = (i + .5) * TAU / k
            turned(a, [(s, 0), (s * .8, .010), (0, .011)], 4 if k > 5 else 5, (x, r * cos(q), r * sin(q)), X_, "trim", c, occ=.3)

    def holes(k, r, d, x, c="#2C2F32", sq=.7, dx=.004):
        for i in range(k):
            q = i * TAU / k
            t = np.arange(8) * TAU / 8
            P = np.stack([np.full(8, 0.0), d * np.cos(t), d * sq * np.sin(t)], 1) @ K.rot(q, 0, 0).T + A3(x, r * cos(q), r * sin(q))
            a.put(K.Piece(P, [tuple(range(8))]), "trim", c, occ=.2)
    if style == "steel":                                                                         # 铁轮：一圈圆孔、鼓起的中心
        face(lip + [(ri * .90, b * .52), (ri * .60, b * .62), (ri * .50, b * .80), (ri * .28, b * .80), (ri * .24, b * .96), (0, b * .98)], col)
        holes(8, ri * .745, ri * .085, b * .572 + .005, sq=1.25)
        nuts(4, ri * .38, b * .80)
    elif style == "cap":                                                                         # 塑料轮盖：扇叶
        face(lip + [(ri * .92, b * .72), (ri * .30, b * .80), (ri * .26, b * .90), (0, b * .92)], col)
        for i in range(10):
            spoke(i * TAU / 10, ri * .13, ri * .20, ri * .42, ri * .80, b * .765 + .004, b * .735 + .004, "#4A4E51", t=.004)
    elif style in ("alloy5", "alloy10", "jeep"):
        k = 5 if style != "alloy10" else 10
        face(lip + [(ri * .92, b * .30), (ri * .2, b * .22), (0, b * .22)], "#3A3E41" if style != "jeep" else "#2E3235")
        for i in range(k):
            q = i * TAU / k + pi / 2
            if style == "alloy10":
                spoke(q, ri * .15, ri * .17, ri * .20, ri * .94, b * .74, b * .80, col, tw=.10 if i % 2 else -.10)
            else:
                spoke(q, ri * .36, ri * .30, ri * .20, ri * .94, b * .70, b * .82, col)
        face([(ri * .27, b * .3), (ri * .27, b * .72), (ri * .22, b * .80), (0, b * .82)], col, k=12)
        nuts(5, ri * .20, b * .78, "#5C6163")
        face([(ri * .11, b * .80), (ri * .10, b * .90), (0, b * .91)], "#5C6163", k=8)
    elif style == "mesh":                                                                        # 八辐老式铝轮
        face(lip + [(ri * .90, b * .55), (ri * .84, b * .30), (0, b * .26)], "#3A3E41")
        for i in range(8):
            spoke(i * TAU / 8, ri * .30, ri * .16, ri * .24, ri * .88, b * .62, b * .60, col)
        face([(ri * .36, b * .3), (ri * .36, b * .62), (ri * .30, b * .70), (ri * .20, b * .70), (ri * .18, b * .84), (0, b * .86)], col, k=14)
        nuts(4, ri * .28, b * .70, "#5C6163")
    elif style == "retro":                                                                       # 老巴士：漆铁轮圈加镀铬轮帽
        face(lip + [(ri * .90, b * .50), (ri * .62, b * .56)], col)
        holes(10, ri * .76, ri * .07, b * .53 + .005, sq=1.2)
        face([(ri * .62, b * .56), (ri * .58, b * .78), (ri * .40, b * .92), (ri * .2, b * .99), (0, b * 1.0)], CHROME, "chrome", 16)
    elif style == "bus":                                                                         # 重型轮：中心深陷、一圈大孔和螺母
        face(lip + [(ri * .90, b * .55), (ri * .84, b * .20), (ri * .58, b * .30), (ri * .52, b * .62), (ri * .36, b * .62), (ri * .32, b * .95), (0, b * .97)], col)
        holes(8, ri * .72, ri * .09, b * .245 + .006, sq=1.1)
        nuts(8, ri * .44, b * .62, s=.013)
    return a


# ============================================================================ 车厢里
def seat(a, x, y, z, w=.47, col="#6F7A80", col2=None, rake=12, hb=.56, head=True, cell="tweed", cell2=None, legs=None, bolster=0.0, dep=.48):
    """一张座椅：坐面高 z、髋点在 (x, y)，朝 −Y。col2/cell2 是中间那块料。legs 给地板高度就画座腿。"""
    if not FINE[0]:
        return
    c2, e2 = col2 or col, cell2 or cell
    soft(a, x - w / 2, x + w / 2, y - dep + .13, y + .13, z - .125, z - .006, r=.040, puff=.010, col=col, cell=cell)
    soft(a, x - w * .34, x + w * .34, y - dep + .165, y + .10, z - .06, z + .010, r=.022, col=c2, cell=e2, skip="z-")
    with a.at((x, y + .085, z - .03), R=K.rot(-math.radians(rake), 0, 0)):
        soft(a, -w / 2, w / 2, 0, .125, 0, hb, r=.045, puff=.010, col=col, cell=cell)
        soft(a, -w * .34, w * .34, -.018, .05, .06, hb - .05, r=.022, col=c2, cell=e2, skip="y+")
        for g in (-1, 1) if bolster else ():
            soft(a, g * w * .5 - .045, g * w * .5 + .045, -.012 - bolster, .10, .04, hb * .74, r=.035, col=col, cell=cell)
        if head:
            for g in (-1, 1):
                tube(a, [(g * .055, .06, hb - .02), (g * .055, .06, hb + .08)], .006, "chrome", CHROME, 5, caps=False)
            soft(a, -.125, .125, .015, .105, hb + .045, hb + .195, r=.038, col=col, cell=cell)
    if bolster:
        for g in (-1, 1):
            soft(a, x + g * w * .5 - .05, x + g * w * .5 + .045, y - dep + .17, y + .10, z - .10, z + bolster, r=.035, col=col, cell=cell)
    if legs is not None:
        hard(a, x - w * .40, x + w * .40, y - dep + .20, y + .08, legs, z - .11, r=.02, mat="inner", col="#4A4D50")


def bench(a, x0, x1, y, z, col="#6F7A80", rake=14, hb=.52, cell="tweed", legs=None, heads=(), split=2, dep=.46, back=None):
    """长条座。"""
    if not FINE[0]:
        return
    for i in range(split):
        q0, q1 = x0 + (x1 - x0) * i / split, x0 + (x1 - x0) * (i + 1) / split
        soft(a, q0, q1, y - dep + .13, y + .13, z - .12, z, r=.035, puff=.012, col=col, cell=cell)
        with a.at(((q0 + q1) / 2, y + .085, z - .03), R=K.rot(-math.radians(rake), 0, 0)):
            soft(a, (q0 - q1) / 2, (q1 - q0) / 2, 0, .11, 0, hb, r=.035, puff=.012, col=col, cell=cell)
    for hx in heads:
        with a.at((hx, y + .085, z - .03), R=K.rot(-math.radians(rake), 0, 0)):
            soft(a, -.12, .12, .015, .095, hb + .03, hb + .16, r=.035, col=col, cell=cell)
    if legs is not None:
        hard(a, x0 + .03, x1 - .03, y - dep + .18, y + .20, legs, z - .11, r=.015, mat="inner", col=back or "#55585A")


def dash(a, S, x0, x1, yf, zt, yw, xd, col="#5A5F62", top="#4B5053", h=.44, gauge=(.30, .12), stack=True, vents=True, glove=True, wood=None, hump=.05, accent=None):
    """仪表台：yf 是朝人那面的 y，zt 台面高，yw 是风挡根，xd 驾驶席的 x。"""
    if not FINE[0]:
        return
    P = rpoly([(yw, zt - .03), (yf - .12, zt), (yf, zt - .035), (yf + .012, zt - .15), (yf - .02, zt - .20), (yf - .09, zt - h), (yw, zt - h)], [.005, .04, .035, .03, .02, .05, .005], 3)
    extr(a, P, x0, x1, .02, col=col, S=S)
    pad = rpoly([(yw, zt - .025), (yf - .11, zt + .012), (yf + .012, zt - .020), (yf + .012, zt - .050), (yf - .03, zt - .045), (yw, zt - .05)], [.0, .03, .012, .012, .0, .0], 2)
    extr(a, pad, x0 + .004, x1 - .004, .01, col=top, wear=.5, S=S, off=.066)
    if wood:
        extr(a, [(yf - .02, zt - .135), (yf + .020, zt - .135), (yf + .016, zt - .075), (yf - .02, zt - .075)], x0 + .02, x1 - .02, .004, col=wood, wear=.4)
    gw, gh = gauge                                                                               # 仪表罩
    B = rpoly([(yf - .16, zt - .02), (yf - .15, zt + hump), (yf + .015, zt + hump + .018), (yf + .035, zt + hump + .006), (yf - .012, zt + hump - .012), (yf - .02, zt - .09)], [.0, .05, .01, .005, .0, .0], 2)
    extr(a, B, xd - gw / 2 - .025, xd + gw / 2 + .025, .012, col=top, wear=.5)
    pic(a, "gauge", (xd, yf + .0165, zt + hump - .012 - gh / 2 - .004), (-1, 0, 0), (0, -.16, 1), gw, gh)
    if stack:
        hard(a, -.115, .115, yf - .03, yf + .024, zt - .215, zt - .055, r=.008, mat="inner", col=accent or top)
        pic(a, "radio", (0, yf + .0255, zt - .135), (-1, 0, 0), (0, 0, 1), .205, .135)
    s = -1 if xd < 0 else 1
    for vx in (x0 + .10, .19 * s, -.19 * s, x1 - .10) if vents else ():
        if abs(vx - xd) < gw / 2 + .02:
            continue
        hard(a, vx - .055, vx + .055, yf - .02, yf + .012, zt - .118, zt - .058, r=0, mat="inner", col="#33373A")
        for i in range(3):
            hard(a, vx - .046, vx + .046, yf + .008, yf + .0165, zt - .110 + i * .017, zt - .104 + i * .017, r=0, mat="inner", col="#7C8284")
    if glove:
        gx0, gx1 = (.16, x1 - .06) if xd < 0 else (x0 + .06, -.16)
        hard(a, gx0, gx1, yf - .05, yf + .004, zt - .30, zt - .175, r=.012, mat="inner", col=col)
        hard(a, (gx0 + gx1) / 2 - .035, (gx0 + gx1) / 2 + .035, yf - .02, yf + .012, zt - .20, zt - .188, r=.004, mat="chrome", col=CHROME)


def lever(a, x, y, z, h=.20, tilt=(.10, .0), knob="#34383B", boot=True, r=.020):
    """档杆：皮套、杆、球头。"""
    top = A3(x + tilt[1], y + tilt[0], z + h)
    tube(a, [(x, y, z), tuple(top)], .007, "chrome", CHROME, 6)
    turned(a, [(r * .5, -.02), (r * .95, .002), (r, .016), (r * .7, .034), (0, .040)], 9, top, (0, .1, 1), "inner", knob)
    if boot:
        turned(a, [(.050, 0), (.046, .012), (.026, .040), (.012, .058), (0, .06)], 8, (x, y, z), (0, 0, 1), "inner", "#3E4245")


def pedals(a, xd, y, z, n=2):
    for i in range(n):
        x = xd - .10 + i * .11
        tube(a, [(x, y - .10, z + .26), (x, y - .03, z + .14)], .008, "trim", GREY, 5)
        hard(a, x - .032, x + .032, y - .04, y - .02, z + .09, z + .16, r=.006, mat="inner", col="#33373A")


def cabin_mirror(a, y, z, col="#33373A", w=.21):
    if FINE[0]:
        tube(a, [(0, y - .05, z + .06), (0, y - .01, z + .015)], .007, "trim", col, 5)
        soft(a, -w / 2, w / 2, y - .012, y + .014, z - .032, z + .034, r=.012, mat="trim", col=col)
        a.put(T.quad((w * .45, y + .0150, z - .025), (-w * .45, y + .0150, z - .025), (-w * .45, y + .0150, z + .027), (w * .45, y + .0150, z + .027)).box_uv(), "chrome", "#B4CCD2", occ=.05)


def visor(a, x, y, z, w=.34, tilt=.25, col="#CFC9BC"):
    if FINE[0]:
        with a.at((x, y, z), R=K.rot(tilt, 0, 0)):
            soft(a, -w / 2, w / 2, -.006, .13, -.010, .008, r=.008, col=col)


def fk(P, g):
    """(y, z) → 侧面展开坐标。"""
    P = np.asarray(P, float).reshape(-1, 2)
    return np.stack([g * P[:, 0], P[:, 1]], 1)


def wide(P, g, d=.022):
    """门内板比门洞大一圈，从里面盖住门缝。"""
    P = fk(P, g)
    return inset(P if area(P) > 0 else P[::-1], -d)


def fr(P, g):
    """开口折线用：换到另一侧时顺便倒序，左右手不变。"""
    return fk(P, g)[::g]


def fo(C, g, y, z, off=0.0):
    return C.P(A2(g * y), A2(z), off)[0]


def card(d, C, g, y0, y1, z0, zb, col="#8D8F8A", pad="#B7B2A6", off=-.062, crank=True, speaker=True):
    """车门内衬：下半截贴一块软包，再装扶手、拉手、摇把、喇叭。"""
    if not FINE[0]:
        return
    ym = (y0 + y1) / 2
    Q = rpoly(fk([(y0 + .09, z0 + .20), (y1 - .05, z0 + .14), (y1 - .05, zb - .05), (y0 + .06, zb - .05)], g), .03, 2)
    panel(d, C, Q, (), "inner", pad, .25, lip=False, off=off - .010, back=True, occ=.2, mid=False, cell="tweed")
    za = z0 + (zb - z0) * .58
    p = lambda y, z, o: fo(C, g, y, z, o)
    xi = min(abs(p(ym - .10, za, off - .01)[0]), abs(p(y1 - .10, za, off - .01)[0]))
    b = sorted((g * (xi + .004), g * (xi - .058)))
    soft(d, b[0], b[1], ym - .14, y1 - .10, za - .045, za + .006, r=.018, col=col)
    hd = p(y0 + .20, za + .085, off - .012)
    hard(d, *sorted((hd[0], hd[0] - g * .010)), hd[1] - .05, hd[1] + .05, hd[2] - .020, hd[2] + .020, r=.004, col="#3E4245")
    hard(d, *sorted((hd[0] - g * .008, hd[0] - g * .022)), hd[1] - .040, hd[1] + .015, hd[2] - .007, hd[2] + .007, r=.004, mat="chrome", col=CHROME)
    if crank:
        c = p(y0 + .24, za - .10, off - .012)
        turned(d, [(.026, 0), (.024, .010), (0, .014)], 10, c, (-g, 0, 0), "inner", "#4A4E51")
        tube(d, [c + A3(-g * .014, 0, 0), c + A3(-g * .024, .055, .035)], .006, "chrome", CHROME, 5)
        turned(d, [(.010, 0), (.012, .018), (0, .024)], 7, c + A3(-g * .024, .055, .035), (-g, 0, 0), "inner", "#33373A")
    if speaker:
        turned(d, [(.066, 0), (.062, .010), (.052, .011), (.048, .004), (0, .010)], 14, p(y0 + .20, z0 + .17, off - .012), (-g, 0, 0), "inner", "#4A4E51")


def well(a, C, g, y, z, R, xi, a0=195, a1=-15, inner="#8F8B82", cab=True, lip=("paint", WHITE), fl=.006, lw=.022):
    """轮拱：卷边、内壁、内侧挡板；cab 时朝车厢那面也包起来。"""
    L = fr(arcp(y, z, R, a0, a1, 14 if FINE[0] else 5), g)
    strip(a, C, L, [(lw, 0), (lw * .65, fl), (.001, fl), (-.002, -.030)], *lip, closed=False, occ=.3, wear=(0, .4))
    P0 = C.P(L[:, 0], L[:, 1], -.028)
    n, P1 = len(L), P0.copy()
    P1[:, 0] = g * xi
    V = np.vstack([P0, P1])
    p = K.Piece(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(n + i for i in range(n))])
    if np.cross(V[1] - V[0], V[n] - V[0]) @ (A3(0, y, z) - A3(0, *V[0][1:])) < 0:              # 朝轮子
        p.F = [f[::-1] for f in p.F]
    a.put(p, "trim", "#4A4B4B", occ=.8, mid=True)
    if cab and FINE[0]:
        q = p.copy()
        q.V[:, 1:] = (q.V[:, 1:] - A2(y, z)) * 1.05 + A2(y, z)
        q.V[n:, 0] -= g * .015
        q.F = [f[::-1] for f in p.F]
        a.put(q, "inner", inner, occ=.3)


def under(a, w, y0, y1, z, axles, col="#55585A", pipe=-.32, mid=True, S=None):
    """底盘：底板（给了 S 就沿车身轮廓裁）、纵梁、前后桥、排气管。axles=[(y, z, 半长)]。"""
    if S:
        P = S.base(S.ring(), np.full(len(S.ring()), z))
        x = np.clip(np.abs(P[:, 0]) - .05, 0, w) * np.sign(P[:, 0])
        P = np.column_stack([x, np.clip(P[:, 1], y0, y1), np.full(len(P), z - .01)])
        a.put(K.Piece(P, [tuple(range(len(P)))[::-1]]), "metal", col, occ=.5, mid=mid)
    else:
        a.put(T.box(-w, w, y0, y1, z - .02, z, "tlr"), "metal", col, occ=.5, mid=mid)
    if not FINE[0]:
        return
    for g in (-1, 1):
        hard(a, g * w * .52 - .035, g * w * .52 + .035, y0 + .15, y1 - .10, z - .09, z - .01, r=0, mat="metal", col="#4A4D4F")
    for y, zz, xx in axles:
        tube(a, [(-xx, y, zz), (xx, y, zz)], .034, "metal", "#4A4D4F", 6)
        turned(a, [(.0, -.09), (.075, -.05), (.085, 0), (.06, .05), (0, .08)], 8, (0, y, zz), (0, -1, 0), "metal", "#4A4D4F")
    if pipe:
        x = pipe
        tube(a, [(x * .5, y0 + .6, z - .06), (x, 0, z - .07), (x, y1 - .5, z - .07), (x, y1 + .02, z - .08)], .022, "metal", "#A5A6A2", 6)
        turned(a, [(0, 0), (.075, .02), (.075, .42), (0, .44)], 8, (x, y1 - .95, z - .08), (0, 1, 0), "metal", "#9C9A94", sq=.6)


# ============================================================================ 一厢车壳：轻厢、面包车、平头驾驶室、巴士共用
def sym(S, half, back=False):
    """+x 半边的点 (种类, 值, z) → 左右对称的展开多边形。种类 x：离车头（尾）中线的距离；y：侧面位置。"""
    c = S.U if back else 0.0
    P = [(float(S.us(v, z)) if k == "y" else float(S.uf(-abs(v), z, True)) if back else float(S.uf(abs(v), z)), z) for k, v, z in half]
    out = []
    for q in P + [(2 * c - u, z) for u, z in P[::-1]]:
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 1e-4:
            out.append(q)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-4:
        out.pop()
    return np.array(out)


def two(S, half, r=.02, back=False, n=None):
    """左右各一个的多边形（灯、雾灯）：+x 半边的点 → [右, 左]，各自磨圆角。"""
    c, P = (S.U if back else 0.0), sym(S, half, back)[:len(half)]
    r = np.broadcast_to(np.asarray(r, float), (len(P),))
    return [rpoly(P, r, n), rpoly(np.stack([2 * c - P[:, 0], P[:, 1]], 1)[::-1], r[::-1], n)]


ys = lambda P: [("y", y, z) for y, z in P]


def topz(S, y):
    """侧面 y 处车身上沿的高度。"""
    z = float(S.cap.prof(y)) - S.rad
    for _ in range(12):
        z = float(S.edge(S.us(y, z)))
    return z


azz = lambda z, zc, R: math.degrees(math.asin(np.clip((z - zc) / R, -1, 1)))
onarc = lambda w, a: (w[0] + w[2] * cos(math.radians(a)), w[1] + w[2] * sin(math.radians(a)))


def freez(L, fn):
    """按边的中点挑出不收边的边。"""
    m = (L + np.roll(L, -1, 0)) / 2
    return [i for i in range(len(L)) if fn(*m[i])]


def ends(S, w, z0, zb, seam_, back, holes, step, rows, col, bump, st):
    """车头或车尾那一片：保险杠 + 上面整张脸（到 seam 为止）。w=(y, z, R) 是挨着的轮拱，没有就给 None 并由 seam 从底边画起。"""
    c, s = (S.U, 1) if back else (0.0, -1)
    k = (lambda q: max(2, int(q / 14))) if FINE[0] else (lambda q: max(1, int(q / 45)))
    if w is not None:
        q = lambda z: azz(z, w[1], w[2]) if back else 180 - azz(z, w[1], w[2])
        e0 = math.degrees(math.atan2(seam_[0][1] - w[1], seam_[0][0] - w[0])) % 360
        lo, up = arcp(*w, q(z0), q(zb), k(abs(q(zb) - q(z0)))), arcp(*w, q(zb), e0, k(abs(e0 - q(zb))))
    else:
        y = np.interp(zb, [p[1] for p in seam_[::1]], [p[0] for p in seam_])
        lo = [(float(np.interp(z0, [p[1] for p in seam_], [p[0] for p in seam_])), z0), (float(y), zb)]
        up = [(float(y), zb)] + [tuple(p) for p in seam_ if p[1] > zb + .01][:1]
    L = sym(S, [("x", 0, z0)] + ys(lo) + [("x", 0, zb)], back)
    panel(a_[0], S, L, holes[0] if holes else (), *bump, step=step, free=freez(L, lambda u, z: z < zb - .004), rows=rows)
    q = S.ring()
    q, e = q[q <= S.U + 1e-6], float(S.us(*seam_[-1]))
    ut = np.r_[e, q[q > e + .02], c] if back else np.r_[e, q[q < e - .02][::-1], c]
    ut = ut[np.r_[True, np.abs(np.diff(ut)) > 1e-4]]
    rest = [tuple(p) for p in seam_[1:-1]] if w is not None else [tuple(p) for p in seam_ if zb + .01 < p[1]][1:-1]
    h = [(c, zb)] + [(float(S.us(y, z)), z) for y, z in list(up) + rest] + [(u, float(S.edge(u))) for u in ut]
    L = np.array(h + [(2 * c - u, z) for u, z in h[-2:0:-1]])
    panel(a_[0], S, L, holes[1] if len(holes) > 1 else (), "paint", col, step=step, rows=rows, free=freez(L, lambda u, z: z > zb + .002))


a_ = [None]


def van(a, S, z0, zf, zr, ar, seamF, seamR, hf=(), hb=(), hs={}, step=.15, rows=(), col=WHITE, xi=.40, cab=True, bump=("paint", WHITE), wellcol="#8F8B82", nose=True, tailend=True, archlip=("paint", WHITE), step2=None):
    """车壳：前保险杠、前脸（到 seamF 为止）、两侧、尾围（seamR 往后）、后保险杠、轮拱。ar=[(y, z, R)…]，从前往后。
    seamF/seamR 是从轮拱（或底边）往上到顶的折线 (y, z)，两边的板在这里无缝相接。"""
    a_[0] = a
    st = step if FINE[0] else .5
    up = lambda P: dens(np.array([q for q in P if q[1] < topz(S, P[-1][0]) - .025] + [(P[-1][0], topz(S, P[-1][0]))]), st, closed=False)[0]
    sf, sr = up(seamF), up(seamR)
    on = lambda p, w: abs(math.hypot(p[0] - w[0], p[1] - w[1]) - w[2]) < .012
    wf, wr = (ar[0] if on(sf[0], ar[0]) else None), (ar[-1] if on(sr[0], ar[-1]) else None)
    if nose:
        ends(S, wf, z0, zf, sf, False, hf, step2 or step, rows, col, bump, st)
    if tailend:
        ends(S, wr, z0, zr, sr, True, hb, step2 or step, rows, col, bump, st)
    q = S.ring()
    q = q[(q > float(S.us(*sf[-1])) + .02) & (q < float(S.us(*sr[-1])) - .02)]
    yt = S.base(q, S.edge(q))[:, 1][::-1]
    k = (lambda q: max(2, int(q / 14))) if FINE[0] else (lambda q: max(1, int(q / 45)))
    for g in (1, -1):
        C = S.flank(g)
        P = [] if wf else [tuple(q) for q in sf[:1]]
        for w in ar:
            e0 = math.degrees(math.atan2(sf[0][1] - w[1], sf[0][0] - w[0])) % 360 if w is wf else 180 - azz(z0, w[1], w[2])
            e1 = math.degrees(math.atan2(sr[0][1] - w[1], sr[0][0] - w[0])) if w is wr else azz(z0, w[1], w[2])
            P += arcp(*w, e0, e1, k(abs(e1 - e0)))
        P += [tuple(q) for q in sr[1 if wr else 0:]] + [(y, topz(S, y)) for y in yt] + [tuple(q) for q in sf[::-1][:-1]]
        panel(a, C, fk(P, g), hs.get(g, ()), "paint", col, step=step, rows=rows, lip=False)
        for y, z, R in ar:
            well(a, C, g, y, z, R, xi, 180 - azz(z0, z, R), azz(z0, z, R), cab=cab, inner=wellcol, lip=archlip)
        cut = ([sf[0][0]] if not wf else []) + [v for w in ar for v in (w[0] - math.sqrt(w[2] ** 2 - (z0 - w[1]) ** 2), w[0] + math.sqrt(w[2] ** 2 - (z0 - w[1]) ** 2))][1 if wf else 0:(-1 if wr else None)] + ([sr[0][0]] if not wr else [])
        for y0, y1 in zip(cut[::2], cut[1::2]):                                                  # 底边往里折
            strip(a, C, dens(fr([(y0, z0), (y1, z0)], g), .5, closed=False)[0], [(0, 0), (0, -.09)], "trim", BLACK, closed=False, occ=.5)


def nose(a, S, z0, zf, W, yd, seamF, ws, hb=(), hf=(), step=.16, rows=(), bump=("paint", WHITE), lid=(.07, .05, .07), hood=True):
    """有引擎盖的车头：保险杠、前脸连翼子板（到 yd 为止）、翼子板上沿的圆角、引擎盖、风挡框。lid=(两侧、前、后) 离边多少是盖板缝。"""
    L, G = S.lo, S.up
    k = (lambda q: max(2, int(q / 14))) if FINE[0] else (lambda q: max(1, int(q / 45)))
    q = lambda z: 180 - azz(z, W[1], W[2])
    e0 = math.degrees(math.atan2(seamF[0][1] - W[1], seamF[0][0] - W[0])) % 360
    P = sym(L, [("x", 0, z0)] + ys(arcp(*W, q(z0), q(zf), k(abs(q(zf) - q(z0))))) + [("x", 0, zf)])
    panel(a, L, P, hb, *bump, step=step, rows=rows, free=freez(P, lambda u, z: z < zf - .004))
    ud = float(L.us(yd, .8))
    for _ in range(3):
        ud = float(L.us(yd, float(L.edge(ud))))
    low = [p for p in seamF[1:] if p[1] < float(L.edge(ud)) - .02]
    h = [(0.0, zf)] + [(float(L.us(y, z)), z) for y, z in arcp(*W, q(zf), e0, k(abs(e0 - q(zf)))) + dens(np.array(low + [(yd, float(L.edge(ud)))]), step if FINE[0] else .5, closed=False)[0][:-1].tolist()]
    h += [(u, float(L.edge(u))) for u in np.linspace(ud, 0, 11 if FINE[0] else 5)]
    P = np.array(h + [(-u, z) for u, z in h[-2:0:-1]])
    panel(a, L, P, hf, "paint", step=step, rows=rows, free=freez(P, lambda u, z: z > zf + .002))
    v = np.mod(L.rows(.30, 7) + L.U, 2 * L.U) - L.U if FINE[0] else np.linspace(-ud, ud, 9)
    v = np.unique(np.r_[-ud, v[np.abs(v) < ud - .02], ud].round(5))
    inner = crown(a, L, u=v, closed=False, r0=-.006, n=3)
    ug = float(G.us(yd, S.zb + .005))
    b = np.linspace(ug, -ug, 15 if FINE[0] else 7)
    z = np.full(len(b), S.zb + .005)
    for _ in range(4):
        p = G.base(b, z)
        z = np.maximum(L.cap.z(p[:, 0], p[:, 1]), S.zb - .10)
    out = np.vstack([inner, p[:, :2]])
    m = len(v)                                                                                   # 盖板：前沿跟车头弧线、后沿跟风挡根
    half = inner[m // 2:]
    o = np.argsort(half[:, 1])
    xin = lambda y: float(np.interp(y, half[o, 1], half[o, 0])) - lid[0]
    fy = lambda x: float(np.interp(abs(x), half[:, 0], half[:, 1])) + lid[1]
    o2 = np.argsort(p[:, 0])
    ry = lambda x: float(np.interp(x, p[o2, 0], p[o2, 1])) - lid[2]
    ya = fy(0) + .05
    for _ in range(6):
        ya = fy(xin(ya)) if xin(ya) > .05 else ya + .05
    yb = ry(xin(ry(0)))
    yy = np.linspace(ya, yb, 7 if FINE[0] else 3)
    side_ = [(xin(y), y) for y in yy]
    fx = np.linspace(-1, 1, 9)[1:-1]
    Q = np.array([(q_ * side_[0][0], fy(q_ * side_[0][0])) for q_ in fx] + side_ + [(q_ * side_[-1][0], ry(q_ * side_[-1][0])) for q_ in fx[::-1]] + [(-x, y) for x, y in side_[::-1]])
    Q = dens(Q, .14 if FINE[0] else .6)[0]                                                       # 盖板和它的洞用同一串点
    if FINE[0]:
        panel(a, L.cap, out, [Q], "paint", step=step * 1.2, lip=False, k=1.0, occ=.15)
        if hood:                                                                                 # 跑车的盖板带翻灯缺口，自己做
            panel(a, L.cap, Q, (), "paint", step=step * 1.3, k=1.0, occ=.10)
    else:
        panel(a, L.cap, out, (), "paint", step=step * 1.2, lip=False, k=1.0)
    bs = [(float(u), float(z_) - .004) for u, z_ in zip(b, z)][::-1]
    st = [tuple(p) for p in seamF if p[1] > S.zb + .015]
    st = dens(np.array([(yd, S.zb)] + st + [(st[-1][0], topz(S, st[-1][0]))]), step if FINE[0] else .5, closed=False)[0][1:]
    ut, q = float(G.us(*st[-1])), S.ring()
    q = np.interp(q[q <= S.U], S.u, G.u)                                                         # 整车顶圈的采样换到驾驶舱自己的弧长上
    q = q[q < ut - .02]
    q = np.r_[ut, q[::-1], -q[q > 1e-6], -ut]
    P = np.array(bs + [(float(G.us(y, z_)), z_) for y, z_ in st[:-1]] + [(u, float(G.edge(u))) for u in q] + [(-float(G.us(y, z_)), z_) for y, z_ in st[:-1][::-1]])
    panel(a, G, P, [ws], "paint", step=step, lip=False, occ=.2)
    return Q


def clipz(P, z, up=True):
    """多边形只留 z 以上（以下）那半。"""
    P = dens(P, .16)[0]
    s = 1 if up else -1
    out = []
    for p, q in zip(P, np.roll(P, -1, 0)):
        if s * (p[1] - z) >= 0:
            out.append(p)
        if (p[1] - z) * (q[1] - z) < 0:
            out.append(p + (q - p) * (z - p[1]) / (q[1] - p[1]))
    return np.array(out)


def cabin(a, S, zl, y0, y1, up, low, col="#CDC8BC", col2="#8D8F8A", y=.0, step=.36, off=-.055):
    """有引擎盖的车：上半圈内壁贴驾驶舱，下半截只做两侧 y0…y1。up 是 (u, z) 的窗洞，low={±1: 侧面门洞}（自动在腰线处切开）。"""
    if not FINE[0]:
        return
    zb, G = S.zb + .004, S.up

    def upu(h):
        """整车面弧长 → 驾驶舱自己的弧长（只有后窗是按整车面画的）。"""
        h = np.asarray(h, float).copy()
        d = h[:, 0] - S.U
        if abs(d.mean()) > .3 * S.U:
            return h
        h[:, 0] = G.U + np.sign(d) * (G.U - np.interp(S.U - np.abs(d), S.u, G.u))
        return h
    lining(a, G, zb, [upu(h) for h in up] + [fu(G, clipz(P, zb + 2e-4), g) for g, P in low.items()], col, y=y, step=step)
    for g in (1, -1):                                                                            # 腰线处上下两层的法线不同，补一条过渡
        e0, e1 = (float(low[g][:, 0].min()), float(low[g][:, 0].max())) if g in low else (0, 0)
        for p0, p1 in ([(y0, e0 + .035), (e1 - .02, y1)] if g in low else [(y0, y1)]):
            yy = np.linspace(max(p0, float(G.f(zb)) + .03), min(p1, float(G.r(zb)) - .04), 7)
            A = S.flank(g).P(g * yy, np.full(7, S.zb - .003), off)
            B = G.P(G.us(yy, np.full(7, zb), g), np.full(7, zb + .001), off)
            p = K.Piece(np.vstack([A, B]), [(i, i + 1, 8 + i, 7 + i) for i in range(6)])
            if np.cross(p.V[1] - p.V[0], p.V[7] - p.V[0])[0] * g > 0:
                p.F = [f[::-1] for f in p.F]
            a.put(p, "inner", col, occ=.2)
    for g in (1, -1):
        H = [fk(clipz(low[g], zb - 2e-4, False), g)] if g in low else []
        liner(a, S.flank(g), fk([(y0, zl - .07), (y1, zl - .07), (y1, zb + .002), (y0, zb + .002)], g), H, col2, off, step)   # 门槛往里收，下沿多伸一点才接得上地板


def lining(a, S, zl, holes, col="#CFC9BC", off=-.055, y=-.0, step=.36):
    """车厢内壁：整圈一张，holes 是展开坐标 (u, z) 的窗洞门洞，接缝放在 −x 侧的 y 处。"""
    if not FINE[0]:
        return
    u0 = float(S.us(y, 1.0, -1))
    us = u0 + np.linspace(0, 2 * S.U, 40)
    L = np.array([(us[0], zl), (us[-1], zl)] + [(u, float(S.edge(u)) + .002) for u in us[::-1]])
    H = []
    for h in holes:
        h = np.asarray(h, float).copy()
        h[:, 0] += 2 * S.U * math.ceil((u0 - h[:, 0].mean()) / (2 * S.U))
        H.append(h)
    liner(a, S, L, H, col, off, step)


def fu(S, P, g):
    """侧面 (y, z) 多边形 → 整圈展开 (u, z)。"""
    P = dens(P, .16)[0]
    return np.stack([S.us(P[:, 0], P[:, 1], g), P[:, 1]], 1)


def floor(a, S, z, y0, y1, off=.05, col="#7E7A72", cell="plain", n=14):
    if FINE[0]:
        y = np.linspace(y0, y1, n)
        x = S.xs(y, z) - off
        panel(a, Chart(lambda p, q: np.stack([p, q, np.full(np.shape(p), z)], -1)), np.vstack([np.stack([x, y], 1), np.stack([-x, y], 1)[::-1]]), (), "inner", col, .5, lip=False, occ=.35, mid=False, cell=cell)


def wall(a, S, y, z0, z1, d=1, off=.05, col="#6B6E70", holes=(), mat="inner", cell=None):
    """横向的隔板，d=1 朝 +Y（朝人），d=−1 朝 −Y。"""
    if FINE[0]:
        z = np.linspace(z0, z1, 8)
        x = S.xs(y, z) - off
        panel(a, Chart(lambda p, q: np.stack([-d * p, np.full(np.shape(p), y), q], -1)), np.vstack([np.stack([x, z], 1), np.stack([-x, z], 1)[::-1]]), holes, mat, col, .5, lip=False, occ=.35, mid=False, cell=cell)


def gutter(a, S, y0, y1, w=.016, h=.006, col="#565B5E"):
    for g in (1, -1):
        rib(a, S.flank(g), fr([(y, topz(S, y) + .004) for y in np.linspace(y0, y1, 12)], g), w, h, "trim", col)


def doorset(a, t, C, g, door, win, hy=None, hz=.9, drv=False, crd=None, rows=(), step=.17, lin="#8D8F8A", winkw={}, cardkw={}, mat=("paint", WHITE), hkw={}):
    """一扇车门。drv 的那扇装在单独的物体 t 上，车身留真门洞；别的门只有真的门缝。"""
    if drv:
        opening(a, C, fk(door, g), mat=mat[0], col=mat[1])
    panel(t, C, fk(door, g), [fk(win, g)] if win is not None else (), *mat, step=step, rows=rows, thick=.060 if drv else 0)
    if win is not None:
        window(t, C, fk(win, g), **winkw)
    if hy is not None:
        handle(t, C, hy, hz, g, **hkw)
    if drv:
        liner(t, C, wide(door, g), [fk(win, g)] if win is not None else (), lin, off=-.060, step=.4)
    if crd:
        card(t, C, g, *crd, **cardkw)


# ============================================================================ 轻型厢车
def KeiWagon(a, d):
    """3.395 × 1.475 × 1.79，轴距 2.43：短鼻方盒子，两侧滑门，大玻璃。"""
    S = Skin([(.19, .672), (.27, .712), (.42, .728), (.62, .7375), (.70, .730), (.98, .724), (1.05, .716), (1.60, .640), (1.75, .612)],
             [(.19, -1.625), (.26, -1.672), (.34, -1.690), (.48, -1.690), (.53, -1.672), (.80, -1.650), (.88, -1.605), (1.005, -1.40), (1.66, -.935), (1.76, -.86)],
             [(.19, 1.66), (.28, 1.700), (.46, 1.705), (.50, 1.690), (1.0, 1.680), (1.62, 1.600), (1.76, 1.57)],
             cf=[(.5, .40), (.95, .36), (1.1, .26), (1.7, .24)], cr=.20, nf=2.7, nr=3.6, bow=.012, cap=Cap([(-.95, 1.765), (-.5, 1.788), (.8, 1.790), (1.6, 1.765)], .028, .62), rad=.075)
    ar = [(-1.215, .266, .318), (1.215, .266, .318)]
    yf = S.f
    seamF = [onarc(ar[0], 112), (-1.33, .72), (-1.30, .90), (-1.235, 1.02), (float(yf(1.12)) + .12, 1.12), (float(yf(1.62)) + .105, 1.62), (-.86, 1.70)]
    seamR = [onarc(ar[1], 52), (1.47, .60), (1.47, 1.0), (1.42, 1.60), (1.41, 1.69)]
    ws = rpoly(sym(S, [("x", 0, 1.035), ("y", float(yf(1.05)) + .075, 1.05), ("y", float(yf(1.62)) + .055, 1.62), ("x", 0, 1.665)]), [0, .06, .06, 0, .06, .06], 4)
    hl = two(S, [("x", .46, .60), ("x", .665, .625), ("y", -1.42, .69), ("y", -1.40, .80), ("x", .60, .815), ("x", .47, .775)], [.03, .05, .02, .03, .05, .05])
    gr = rpoly(sym(S, [("x", 0, .635), ("x", .37, .635), ("x", .405, .70), ("x", 0, .70)]), .012)
    low = rpoly(sym(S, [("x", 0, .27), ("x", .40, .27), ("x", .44, .385), ("x", 0, .385)]), .02)
    fog = two(S, [("x", .53, .30), ("x", .63, .30), ("x", .63, .38), ("x", .53, .38)], .035)
    gate = rpoly(sym(S, [("x", 0, .50), ("x", .56, .50), ("x", .575, 1.02), ("x", .535, 1.655), ("x", 0, 1.685)], True), [0, .05, .06, .09, 0, .09, .06, .05], 4)
    rw = rpoly(sym(S, [("x", 0, 1.06), ("x", .515, 1.06), ("x", .475, 1.575), ("x", 0, 1.595)], True), [0, .05, .06, 0, .06, .05], 4)
    tl = two(S, [("x", .60, .80), ("y", 1.60, .80), ("y", 1.565, 1.30), ("x", .585, 1.30)], .018, True)
    door = rpoly([(-.868, .235), (-.085, .235), (-.085, 1.665), (-.70, 1.665), (-1.06, 1.12), (-1.075, 1.00), (-1.075, .62), (-.985, .535), (-.915, .425)], [.03, .04, .06, .05, .05, .03, .03, .04, .06], 3)
    dw = rpoly([(-.955, 1.045), (-.155, 1.045), (-.155, 1.590), (-.665, 1.590), (-.945, 1.150)], [.03, .04, .05, .06, .04], 4)
    slide = rpoly([(-.055, .235), (.865, .235), (.915, .43), (.985, .535), (.985, 1.665), (-.055, 1.665)], [.04, .03, .06, .05, .06, .06], 3)
    sw = rpoly([(.015, 1.045), (.915, 1.045), (.915, 1.590), (.015, 1.590)], .05, 4)
    qw = rpoly([(1.055, 1.045), (1.40, 1.045), (1.365, 1.575), (1.055, 1.590)], .05, 4)
    tri_ = rpoly([(-1.195, 1.055), (-1.125, 1.055), (-1.115, 1.13), (-1.13, 1.155)], .012, 2)
    van(a, S, .19, .515, .485, ar, seamF, seamR, hf=([low, *fog], [ws, *hl, gr]), hb=((), [gate, *tl]), hs={g: [fk(door, g), fk(slide, g), fk(qw, g)] for g in (1, -1)}, rows=(.69, 1.0), xi=.44)
    # 前脸
    window(a, S, ws)
    ux = lambda x, z: float(S.uf(x, z))
    for h, g in zip(hl, (1, -1)):
        lamp(a, S, h, [(g * ux(.585, .71), .712, .062), (g * ux(.50, .69), .690, .036)], rim=("chrome", CHROME))
    grille(a, S, gr, 2, .04, col=("chrome", CHROME), rim=("trim", "#565B5E"))
    grille(a, S, low, 3, .05)
    for h, g in zip(fog, (1, -1)):
        lamp(a, S, h, [(g * ux(.58, .34), .34, .034)], depth=.05)
    seam(a, S, [(u, .845 + .03 * (abs(u) / .9) ** 3) for u in np.linspace(ux(-.70, .86), ux(.70, .86), 13)])      # 引擎盖缝
    seam(a, S, [(u, 1.012) for u in np.linspace(ux(-.66, 1.012), ux(.66, 1.012), 13)])
    for g in (1, -1):
        seam(a, S, [(g * ux(.70, .875), .875), (g * ux(.66, 1.012), 1.012)])
        turned(a, [(.008, 0), (.006, .008), (0, .010)], 6, S.P(A2(g * .30), A2(.99))[0], S.N(A2(g * .30), A2(.99))[0])
    wiper(a, S, (ux(-.42, 1.03), 1.022), (ux(-.20, 1.12), 1.115), .52, .10)
    wiper(a, S, (ux(.12, 1.03), 1.022), (ux(.34, 1.12), 1.112), .44, .04)
    plate(a, (0, float(S.f(.44)) - .016, .445), kind="plateY")
    # 两侧
    for g in (1, -1):
        C = S.flank(g)
        t = d if g < 0 else a                                                                  # 驾驶侧前门另成一件
        doorset(a, t, C, g, door, dw, -.20, .90, g < 0, (-1.075, -.085, .235, 1.045), rows=(.69, 1.0))
        doorset(a, a, C, g, slide, sw, .08, .90, rows=(.69, 1.0))
        window(a, C, fk(qw, g))
        panel(a, C, fk(tri_, g), mat="trim", col=RUBBER, lip=False, off=.003, step=.1)
        rib(a, C, fr([(1.00, .985), (1.44, .985)], g), .026, .004, col="#7C8183")                       # 滑门导轨
        rib(t, C, fr([(-1.05, .60), (-.10, .60)], g), .030, .008, "paint", WHITE)
        rib(a, C, fr([(-.04, .60), (.97, .60)], g), .030, .008, "paint", WHITE)
        m = fo(C, g, -1.02, 1.10)
        mirror(t, m + A3(g * .115, -.03, .035), g, .165, .185, .08, arm=((-g * .125, .035, -.045), (-g * .03, .01, -.03)))
        s = fo(C, g, -1.25, .82)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .010)), -1.285, -1.225, .805, .830, r=.006, col="#E39A45")
        x = fo(C, g, .20, .86, -.06)[0]
        soft(a, *sorted((x, x - g * .035)), .06, .34, .82, .87, r=.014, col="#6B6E70")
    # 车尾
    panel(a, S, gate, [rw], step=.16, rows=(1.0,))
    window(a, S, rw)
    for h in tl:
        c, lo, hi = h[:, 0].mean(), h[:, 0].min(), h[:, 0].max()
        L = [(c + (x - c) * .70, z) for x, z in ((lo, 1.0), (hi, 1.0), (hi, 1.09), (lo, 1.09))]
        tail(a, S, h, [(rpoly(L, .008), "#E39A45"), (rpoly([(x, z - .115) for x, z in L], .008), "#EFECE2")])
    plate(a, (0, float(S.r(.86)) + .014, .86), True, "plateY")
    hard(a, -.21, .21, float(S.r(.97)) - .01, float(S.r(.97)) + .022, .955, .985, r=.006, mat="chrome", col=CHROME)
    wiper(a, S, (S.U + .02, 1.045), (S.U - .16, 1.11), .34, .06)
    for g in (1, -1):
        hard(a, *sorted((g * .42, g * .52)), 1.685, 1.712, .36, .39, r=.006, mat="lampR", col=WHITE)
    roof(a, S)
    gutter(a, S, -.72, 1.40)
    tube(a, [(.46, -.80, 1.77), (.49, -.70, 1.90), (.50, -.62, 1.98)], .005, "trim", BLACK, 4)
    # 车里
    z = .36
    lining(a, S, z - .02, [ws, rw] + [fu(S, h, g) for g in (1, -1) for h in (sw, qw)] + [fu(S, dw, 1), fu(S, door, -1)], "#CDC8BC", y=-.07)
    floor(a, S, z, -1.30, 1.62, col="#75736C")
    wall(a, S, -1.28, .30, 1.0, 1, .04, "#4E5254")
    dash(a, S, -.665, .665, -.985, 1.045, -1.34, -.34, "#686C6C", "#4F5456", h=.42)
    lever(a, -.09, -.93, .80, .13, (.10, .0))
    pedals(a, -.34, -1.05, z)
    for x in (-.34, .34):
        seat(a, x, -.42, .74, .46, "#71797B", "#A9A493", legs=z)
        visor(a, x, -.83, 1.66)
    bench(a, -.60, .60, .62, .70, "#71797B", legs=z, heads=(-.32, .32))
    hard(a, -.10, .10, -.72, -.25, z, .56, r=.02, mat="inner", col="#5B5F61")
    cabin_mirror(a, -.86, 1.56)
    under(a, .64, -1.60, 1.62, .27, [(-1.215, .24, .55), (1.215, .24, .55)], S=S)
    return dict(hinge=(-float(S.xs(-1.045, .7)) + .035, -1.045, .235), open=1.15, steer=((-.34, -.80, 1.03), 48, .178), seats=[(-.34, -.42, .74), (.34, -.42, .74)], lampF=(.585, .712), lampR=(.63, 1.05), wheel=(.266, .150, "cap", SILVER), wy=(-1.215, 1.215), track=1.30,
                col=[(-.72, .72, -1.68, 1.70, .1, 1.02), (-.66, .66, -1.0, 1.62, 1.0, 1.79)])


# ============================================================================ 商旅面包车
def Van(a, d):
    """4.695 × 1.695 × 1.98，轴距 2.57：短头商旅车改的露营车，车顶架上绑着桨板和帐篷包。"""
    S = Skin([(.22, .775), (.32, .822), (.50, .842), (.74, .8475), (.84, .838), (1.08, .832), (1.16, .822), (1.82, .725), (1.94, .70)],
             [(.22, -2.23), (.31, -2.28), (.42, -2.30), (.60, -2.296), (.65, -2.275), (.98, -2.240), (1.07, -2.185), (1.17, -2.05), (1.84, -1.45), (1.94, -1.36)],
             [(.22, 2.35), (.34, 2.390), (.58, 2.395), (.63, 2.372), (1.10, 2.365), (1.80, 2.285), (1.94, 2.25)],
             cf=[(.5, .42), (1.0, .38), (1.2, .27), (1.9, .25)], cr=.20, nf=2.8, nr=3.8, bow=.012, cap=Cap([(-1.5, 1.945), (-1.0, 1.972), (1.6, 1.98), (2.2, 1.955)], .030, .70), rad=.085)
    ar, yf = [(-1.285, .33, .385), (1.285, .33, .385)], S.f
    ux = lambda x, z: float(S.uf(x, z))
    seamF = [(-1.96, .22), (-1.96, .63), (-1.95, 1.0), (-1.895, 1.14), (float(yf(1.26)) + .13, 1.26), (float(yf(1.80)) + .11, 1.80), (-1.37, 1.88)]
    seamR = [onarc(ar[1], 45), (1.72, .75), (2.16, .80), (2.16, 1.10), (2.10, 1.80), (2.09, 1.88)]
    ws = rpoly(sym(S, [("x", 0, 1.19), ("y", float(yf(1.21)) + .075, 1.21), ("y", float(yf(1.80)) + .06, 1.80), ("x", 0, 1.845)]), [0, .07, .06, 0, .06, .07], 3)
    hl = two(S, [("x", .47, .72), ("x", .70, .74), ("y", -2.00, .80), ("y", -1.97, .965), ("x", .72, .975), ("x", .49, .90)], [.03, .05, .03, .03, .05, .04])
    gr = rpoly(sym(S, [("x", 0, .735), ("x", .44, .735), ("x", .455, .88), ("x", 0, .88)]), .015)
    low = rpoly(sym(S, [("x", 0, .31), ("x", .48, .31), ("x", .53, .44), ("x", 0, .44)]), .02)
    fog = two(S, [("x", .61, .34), ("x", .72, .34), ("x", .72, .44), ("x", .61, .44)], .045)
    gate = rpoly(sym(S, [("x", 0, .64), ("x", .67, .64), ("x", .69, 1.10), ("x", .63, 1.83), ("x", 0, 1.87)], True), [0, .05, .06, .10, 0, .10, .06, .05], 3)
    rw = rpoly(sym(S, [("x", 0, 1.17), ("x", .60, 1.17), ("x", .55, 1.745), ("x", 0, 1.765)], True), [0, .06, .07, 0, .07, .06], 3)
    tl = two(S, [("x", .715, .86), ("y", 2.27, .86), ("y", 2.235, 1.42), ("x", .70, 1.42)], .02, True)
    door = rpoly([(-1.875, .44), (-1.705, .40), *arcp(-1.285, .33, .425, 168, 38, 9), (-.925, .66), (-.925, 1.865), (-1.37, 1.865), (-1.80, 1.24), (-1.875, 1.10)], [.05, .02] + [0] * 10 + [.04, .06, .06, .06, .04], 3)
    dw = rpoly([(-1.745, 1.17), (-.995, 1.17), (-.995, 1.775), (-1.355, 1.775), (-1.725, 1.265)], [.03, .05, .06, .06, .04], 3)
    slide = rpoly([(-.895, .66), (-.93 + .05, .30), (.66, .30), (.66, 1.865), (-.895, 1.865)], [.04, .04, .05, .06, .06], 3)
    sw = rpoly([(-.82, 1.17), (.585, 1.17), (.585, 1.775), (-.82, 1.775)], .06, 3)
    qw = rpoly([(.735, 1.17), (2.08, 1.17), (2.03, 1.76), (.735, 1.775)], .06, 3)
    van(a, S, .22, .63, .61, ar, seamF, seamR, hf=([low, *fog], [ws, *hl, gr]), hb=((), [gate, *tl]), hs={g: [fk(door, g), fk(slide, g), fk(qw, g)] for g in (1, -1)}, rows=(.79, 1.12), xi=.52, step=.18)
    window(a, S, ws)
    for h, g in zip(hl, (1, -1)):
        lamp(a, S, h, [(g * ux(.61, .84), .845, .075), (g * ux(.75, .86), .87, .040)], rim=("chrome", CHROME))
    grille(a, S, gr, 3, .05, bar=(.026, .010), col=("chrome", CHROME), rim=("chrome", CHROME))
    grille(a, S, low, 3, .05)
    for h, g in zip(fog, (1, -1)):
        lamp(a, S, h, [(g * ux(.665, .39), .39, .042)], depth=.05)
    seam(a, S, [(u, 1.02 + .02 * (abs(u) / .9) ** 3) for u in np.linspace(ux(-.76, 1.04), ux(.76, 1.04), 13)])
    wiper(a, S, (ux(-.52, 1.17), 1.165), (ux(-.24, 1.27), 1.27), .62, .08)
    wiper(a, S, (ux(.14, 1.17), 1.165), (ux(.40, 1.27), 1.27), .55, .05)
    plate(a, (0, float(S.f(.55)) - .016, .55))
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, door, dw, -1.05, 1.02, g < 0, (-1.86, -.925, .62, 1.17), rows=(.79, 1.12), cardkw=dict(speaker=False))
        doorset(a, a, C, g, slide, sw, -.72, 1.02, rows=(.79, 1.12))
        window(a, C, fk(qw, g))
        rib(a, C, fr([(.68, 1.10), (2.12, 1.10)], g), .030, .004, col="#7C8183")
        rib(a, C, fr([(-.17, 1.18), (-.17, 1.765)], g), .030, .003, base=-.012)                          # 推拉窗的中梃
        rib(a, C, fr([(1.38, 1.18), (1.38, 1.76)], g), .030, .003, base=-.012)
        rib(a, C, fr([(-.88, .52), (.65, .52)], g), .060, .010, "trim", "#55595B")
        m = fo(C, g, -1.83, 1.24)
        mirror(t, m + A3(g * .135, -.04, .05), g, .17, .24, .09, arm=((-g * .14, .05, -.06), (-g * .03, .01, -.05)), col=("trim", BLACK))
        s = fo(C, g, -1.92, .78)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .010)), -1.945, -1.895, 1.03, 1.055, r=.006, col="#E39A45")
        x = fo(C, g, -.60, .98, -.06)[0]
        soft(a, *sorted((x, x - g * .035)), -.72, -.44, .94, .99, r=.014, col="#6B6E70")
    panel(a, S, gate, [rw], step=.18, rows=(1.12,))
    window(a, S, rw)
    for h in tl:
        c, lo, hi = h[:, 0].mean(), h[:, 0].min(), h[:, 0].max()
        L = [(c + (x - c) * .70, z) for x, z in ((lo, 1.10), (hi, 1.10), (hi, 1.22), (lo, 1.22))]
        tail(a, S, h, [(rpoly(L, .008), "#E39A45"), (rpoly([(x, z - .15) for x, z in L], .008), "#EFECE2")])
    plate(a, (0, float(S.r(.92)) + .014, .93), True)
    hard(a, -.24, .24, float(S.r(1.05)) - .01, float(S.r(1.05)) + .024, 1.035, 1.065, r=.006, mat="chrome", col=CHROME)
    wiper(a, S, (S.U + .02, 1.155), (S.U - .19, 1.235), .40, .06)
    roof(a, S)
    gutter(a, S, -1.25, 2.05)
    # 车顶架、桨板、帐篷包、水桶
    zr = 2.075
    for g in (1, -1):
        tube(a, [(g * .60, -.95, zr), (g * .60, 1.85, zr)], .017, "trim", BLACK, 6)
        for y in (-.80, .45, 1.70):
            tube(a, [(g * .60, y, zr), (g * .655, y, 1.955)], .013, "trim", BLACK, 5, caps=False)
    for y in (-.70, .02, .74, 1.46):
        hard(a, -.60, .60, y - .022, y + .022, zr - .008, zr + .016, r=0, mat="metal", col="#8E9494", mid=True)
    t = np.linspace(0, 1, 11)
    for x0, L0, L1, w_, c1, c2 in ((-.29, -1.20, 1.75, .26, "#E9E2CC", "#D2633F"),):                       # 桨板
        yy, ww = L0 + (L1 - L0) * t, w_ * np.clip(1 - np.abs(2 * t - 1) ** 3.2, .02, 1) ** .6
        zz = zr + .055 + .10 * np.clip(.22 - t, 0, 1) ** 1.5 * 6
        R = []
        for q, y, z in zip(ww, yy, zz):
            sec = rpoly([(-q, -.045), (q, -.045), (q, .045), (-q, .045)], .04, 2)
            R.append(np.column_stack([x0 + sec[:, 0], np.full(len(sec), y), z + sec[:, 1]]))
        a.put(PG.loft(R), "trim", c1, smooth=True, occ=.25, mid=True)
        for q in (-.09, .0, .09):
            a.put(T.box(x0 + q - .022, x0 + q + .022, -.55, 1.15, zr + .099, zr + .1035, "b"), "trim", c2 if q else "#4C86AE", occ=.1)
    turned(a, [(0, -.56), (.10, -.56), (.138, -.51), (.138, .51), (.10, .56), (0, .56)], 10, (.20, .10, zr + .155), (0, 1, .0), "inner", "#7D8B55", cell="canvas", mid=True)
    turned(a, [(0, -.40), (.08, -.40), (.105, -.37), (.105, .37), (.08, .40), (0, .40)], 8, (.44, .20, zr + .125), (0, 1, .0), "inner", "#C8A46A", cell="canvas", mid=True)
    for y in (-.24, .44):
        t_ = np.linspace(pi * 1.02, -.02, 7)
        a.put(K.tube(np.stack([.20 + .149 * np.cos(t_), np.full(7, y), zr + .155 + .149 * np.sin(t_)], 1), .012, 4, caps=False), "trim", "#4A3B30", smooth=True)
        a.put(K.tube(np.stack([.44 + .114 * np.cos(t_), np.full(7, y + .04), zr + .125 + .114 * np.sin(t_)], 1), .010, 4, caps=False), "trim", "#4A3B30", smooth=True)
    for y in (-.62, 1.20):
        tube(a, [(-.60, y, zr + .01), (-.53, y, zr + .118), (-.05, y, zr + .118), (.02, y, zr + .01)], .010, "trim", "#C9573D", 4)
    hard(a, .06, .52, .86, 1.36, zr + .02, zr + .25, r=.03, mat="trim", col="#5F7F8A", mid=True)            # 硬壳箱
    hard(a, .05, .53, .85, 1.37, zr + .185, zr + .20, r=0, col="#3F5661")
    # 车里
    z = .60
    lining(a, S, .55, [ws, rw] + [fu(S, h, g) for g in (1, -1) for h in (sw, qw)] + [fu(S, dw, 1), fu(S, door, -1)], "#CFC8B6", y=-.91)
    floor(a, S, z, -1.90, 2.28, col=WHITE, cell="wood")
    wall(a, S, -1.92, .5, 1.17, 1, .04, "#4E5254")
    dash(a, S, -.76, .76, -1.70, 1.215, -2.0, -.40, "#6C6B64", "#4F5252", h=.45, wood="#A77B4F")
    lever(a, -.10, -1.64, .98, .15, (.12, .0))
    pedals(a, -.40, -1.78, z)
    for x in (-.40, .40):
        seat(a, x, -1.08, .985, .50, "#7C7564", "#B49C6D", legs=z)
        visor(a, x, -1.30, 1.84)
    hard(a, -.12, .12, -1.36, -.86, z, .90, r=.02, mat="inner", col="#5F5C55")
    cabin_mirror(a, -1.36, 1.74)
    hard(a, -.74, -.36, -.55, 1.25, z, 1.02, r=0, mat="inner", col="#E9D2AE", cell="wood")                 # 木柜、炉头
    hard(a, -.755, -.34, -.565, 1.265, 1.02, 1.045, r=.006, mat="inner", col="#D9C7A4")
    for y in (-.25, .35, .95):
        hard(a, -.365, -.352, y - .27, y + .27, .66, .98, r=0, mat="inner", col=WHITE, cell="wood")
        hard(a, -.354, -.340, y - .05, y + .05, .93, .945, r=0, mat="chrome", col=CHROME)
    turned(a, [(.085, 0), (.080, .012), (.03, .014), (.0, .020)], 12, (-.55, .20, 1.045), (0, 0, 1), "trim", BLACK)
    turned(a, [(0, 0), (.06, .0), (.075, .07), (.08, .13), (.03, .15), (0, .155)], 12, (-.55, .20, 1.066), (0, 0, 1), "metal", "#C2563F")
    soft(a, .05, .74, -.40, 2.15, .92, 1.04, r=.04, col="#D9D0BA", cell="tweed")                            # 床垫、毯子、枕头
    soft(a, .03, .755, .55, 2.17, 1.00, 1.065, r=.03, puff=.015, col="#6E8E8C", cell="tweed", skip="z-")
    soft(a, .14, .66, -.36, -.06, 1.03, 1.14, r=.045, puff=.02, col="#EDE6D4", cell="tweed")
    hard(a, .06, .73, -.38, 2.13, z, .92, r=0, mat="inner", col="#E9D2AE", cell="wood")
    for g in (1, -1):                                                                                      # 窗帘束在两边
        C = S.flank(g)
        for y0, y1 in ((-.84, -.70), (.47, .60), (.72, .86), (1.92, 2.05)):
            sheetp(a, lambda u, v, y0=y0, y1=y1, C=C, g=g: C.P(g * (y0 + (y1 - y0) * u), 1.14 + .66 * v, -.075 - .012 * np.sin(u * 14)), 5, 1, "inner", "#C98F5E", cell="canvas", both=True)
    under(a, .74, -2.20, 2.30, .32, [(-1.285, .30, .64), (1.285, .30, .64)], S=S)
    return dict(hinge=(-float(S.xs(-1.845, .9)) + .035, -1.845, .44), open=1.10, steer=((-.40, -1.475, 1.235), 52, .185), seats=[(-.40, -1.08, .985), (.40, -1.08, .985)], lampF=(.62, .845), lampR=(.74, 1.14), wheel=(.33, .195, "steel", SILVER), wy=(-1.285, 1.285), track=1.47,
                col=[(-.83, .83, -2.28, 2.38, .12, 1.2), (-.74, .74, -1.75, 2.30, 1.2, 1.98)])


# ============================================================================ 轻卡
def basket(a, x, y, z, w=.52, d=.36, h=.26, yaw=0.0, crop="cabbage"):
    """塑料菜筐，装着卷心菜或萝卜。"""
    with a.at((x, y, z), yaw=yaw):
        c = "#D9A441" if crop == "cabbage" else "#5F8F9B"
        for g in (-1, 1):
            hard(a, g * w / 2 - .012, g * w / 2 + .012, -d / 2, d / 2, 0, h, r=.006, col=c, mid=True)
            hard(a, -w / 2, w / 2, g * d / 2 - .012, g * d / 2 + .012, 0, h, r=.006, col=c, mid=True)
            for i in range(5):                                                                   # 侧面的漏孔
                q = (i - 2) * w * .18
                a.put(T.box(q - .026, q + .026, g * (d / 2 + .0135) - .001, g * (d / 2 + .0135) + .001, h * .22, h * .72, "tblr" + ("f" if g > 0 else "k")), "trim", "#6A5326" if crop == "cabbage" else "#34525B", occ=.3)
        hard(a, -w / 2, w / 2, -d / 2, d / 2, .0, .015, r=0, col=c)
        r = a.rng
        if crop == "cabbage":
            for i, (u, v) in enumerate(((-.15, -.08), (.02, -.09), (.17, -.07), (-.13, .08), (.04, .08), (.18, .09), (.0, .0))):
                q = .098 * r.uniform(.92, 1.08)
                b = T.K.lathe([(q * .3, -q * .8), (q * .85, -q * .4), (q, .1 * q), (q * .75, q * .62), (0, q * .82)], 9, r, .05).turn(r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6)).move(u * w / .52, v * d / .36, h - .035 + (.075 if i == 6 else 0))
                a.put(b, "trim", ("#A9C66B", "#97B85C", "#BBD182")[i % 3], smooth=True, occ=.5, mid=i == 6)
                o, y0 = A3(u * w / .52, v * d / .36, h - .035 + (.075 if i == 6 else 0)), r.uniform(0, 6)
                for s in range(3):                                                               # 外层翻开的叶子，边缘起皱，中间一道浅色叶脉
                    a0 = y0 + s * TAU / 3
                    leaf = lambda p, t, a0=a0, q=q, o=o: o + np.stack([np.cos(a0 + (p - .5) * 1.75 * (1 - .25 * t)) * np.sin(.35 + 1.5 * (1 - t)), np.sin(a0 + (p - .5) * 1.75 * (1 - .25 * t)) * np.sin(.35 + 1.5 * (1 - t)), np.cos(.35 + 1.5 * (1 - t)) * .85], -1) * (q * (1.05 + .16 * t ** 2 + .05 * t * np.cos(p * 19)))[..., None]
                    sheetp(a, leaf, 6, 3, "trim", ("#7FA24E", "#8FB05A", "#9DBC66")[(i + s) % 3], both=False, flip=False, occ=.35, k=.86 + .30 * np.exp(-((np.tile(np.linspace(0, 1, 7), 4) - .5) / .09) ** 2))
        else:
            for i in range(9):
                u, v = (i % 5 - 2) * .095, (i // 5 - .5) * .13
                a.put(K.tube([(u, v - .13, h - .02), (u + .01, v, h + .02), (u, v + .10, h + .03)], [.006, .030, .034], 7, caps=True), "trim", "#F3EFE4", smooth=True, occ=.4)
                for k in range(3):
                    a.put(K.tube([(u, v + .10, h + .03), (u + (k - 1) * .03, v + .20, h + .075), (u + (k - 1) * .06, v + .29, h + .05)], [.008, .018, .002], 4, caps=False), "trim", ("#6E9A4A", "#7FAA55", "#5F8A40")[k], smooth=True, occ=.3)


def coil(a, x, y, z, R=.15, r=.014, n=4, col="#C9AE7A"):
    """一捆绳。"""
    t = np.linspace(0, TAU * n, 14 * n)
    P = np.stack([x + (R + .012 * np.sin(t * .37)) * np.cos(t), y + (R * .82 + .012 * np.cos(t * .29)) * np.sin(t), z + r + t / TAU * r * 1.25], 1)
    a.put(K.tube(P, r, 5, a.rng, .06), "trim", col, smooth=True, occ=.5)
    a.put(K.tube([(x + R * .6, y - .05, z + .01), (x + R + .03, y - .02, z + .07), (x + R, y + .04, z + .10), (x + R * .55, y + .03, z + .06)], r, 5), "trim", col, smooth=True, occ=.5)


def KeiTruck(a, d):
    """3.395 × 1.475 × 1.78，轴距 1.905：平头轻卡，低栏货斗。"""
    S = Skin([(.22, .69), (.30, .722), (.44, .733), (.60, .7375), (.68, .730), (.96, .724), (1.03, .716), (1.60, .648), (1.74, .624)],
             [(.22, -1.555), (.30, -1.598), (.40, -1.610), (.54, -1.608), (.59, -1.592), (.90, -1.565), (1.00, -1.510), (1.64, -1.085), (1.74, -1.01)],
             [(.2, -.215), (1.0, -.215), (1.74, -.245)], cf=[(.5, .30), (.95, .28), (1.1, .22), (1.7, .20)], cr=.07, nf=2.9, nr=3.0, bow=.0, cap=Cap([(-1.05, 1.752), (-.7, 1.778), (-.3, 1.770)], .028, .62), rad=.070)
    W, yf, ux = (-.9525, .266, .325), S.f, lambda x, z: float(S.uf(x, z))
    seamF = [(-1.385, .22), (-1.385, .60), (-1.385, .90), (-1.345, 1.01), (float(yf(1.12)) + .10, 1.12), (float(yf(1.60)) + .085, 1.60), (-1.02, 1.68)]
    seamR = [(-.285, .22), (-.285, 1.0), (-.30, 1.62), (-.305, 1.69)]
    ws = rpoly(sym(S, [("x", 0, 1.04), ("y", float(yf(1.05)) + .060, 1.05), ("y", float(yf(1.60)) + .045, 1.60), ("x", 0, 1.645)]), [0, .06, .06, 0, .06, .06], 3)
    hl = two(S, [("x", .40, .665), ("x", .60, .655), ("y", -1.475, .70), ("y", -1.465, .835), ("x", .58, .85), ("x", .42, .83)], [.04, .05, .03, .04, .05, .05])
    gr = rpoly(sym(S, [("x", 0, .69), ("x", .355, .69), ("x", .365, .80), ("x", 0, .80)]), .015)
    low = rpoly(sym(S, [("x", 0, .31), ("x", .46, .31), ("x", .48, .42), ("x", 0, .42)]), .02)
    bw = rpoly(sym(S, [("x", 0, 1.10), ("x", .50, 1.10), ("x", .47, 1.53), ("x", 0, 1.545)], True), [0, .05, .05, 0, .05, .05], 3)
    door = rpoly([(-1.335, .455), (-1.29, .41), *arcp(-.9525, .266, .362, 155, 6, 9), (-.345, .30), (-.345, 1.655), (-.94, 1.655), (-1.29, 1.13), (-1.335, 1.0)], [.03, .0] + [0] * 10 + [.05, .05, .05, .05, .04])
    dw = rpoly([(-1.215, 1.045), (-.415, 1.045), (-.415, 1.575), (-.915, 1.575), (-1.20, 1.145)], [.03, .04, .05, .06, .04], 3)
    van(a, S, .22, .565, .30, [W], seamF, seamR, hf=([low], [ws, *hl, gr]), hb=((), [bw]), hs={g: [fk(door, g)] for g in (1, -1)}, rows=(.66, 1.0), xi=.44, bump=("trim", "#E4E2DA"))
    window(a, S, ws)
    window(a, S, bw)
    for h, g in zip(hl, (1, -1)):
        lamp(a, S, h, [(g * ux(.51, .75), .752, .070)], rim=("trim", "#3A3E41"))
        tail(a, S, two(S, [("x", .52, .60), ("x", .64, .60), ("x", .64, .632), ("x", .52, .632)], .01)[0 if g > 0 else 1], lift=.005, col="trim", mid=False)
    grille(a, S, gr, 3, .04, col=("trim", "#7A8083"))
    grille(a, S, low, 3, .05)
    for z in (1.018,):
        seam(a, S, [(u, z) for u in np.linspace(ux(-.62, z), ux(.62, z), 13)])
    seam(a, S, [(u, .90) for u in np.linspace(ux(-.60, .9), ux(.60, .9), 13)])
    wiper(a, S, (ux(-.40, 1.03), 1.028), (ux(-.18, 1.12), 1.115), .50, .08)
    wiper(a, S, (ux(.12, 1.03), 1.028), (ux(.34, 1.12), 1.112), .44, .04)
    plate(a, (0, float(S.f(.50)) - .014, .505), kind="plateY")
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, door, dw, -.47, .92, g < 0, (-1.30, -.345, .47, 1.045), rows=(.66, 1.0), cardkw=dict(speaker=False))
        rib(t, C, fr([(-1.32, .665), (-.36, .665)], g), .014, .004, "paint", WHITE)
        m = fo(C, g, -1.27, 1.11)
        mirror(t, m + A3(g * .115, -.045, .05), g, .155, .20, .07, arm=((-g * .12, .05, -.05), (-g * .03, .01, -.04)), col=("trim", BLACK))
        s = fo(C, g, -1.42, .78)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .010)), -1.445, -1.39, .915, .94, r=.006, col="#E39A45")
    roof(a, S)
    gutter(a, S, -.95, -.35)
    # 车里
    z = .42
    lining(a, S, .36, [ws, bw, fu(S, dw, 1), fu(S, door, -1)], "#C9C5BA", y=-.31)
    floor(a, S, z, -1.42, -.26, col="#5F605C")
    wall(a, S, -1.40, .36, 1.02, 1, .04, "#4E5254")
    dash(a, S, -.66, .66, -1.09, 1.035, -1.42, -.34, "#6A6C69", "#4F5355", h=.42)
    lever(a, -.06, -.92, .58, .26, (.05, .0))
    pedals(a, -.34, -1.13, z, 3)
    for x in (-.34, .34):
        seat(a, x, -.535, .76, .50, "#6B6F70", "#8B8574", legs=z, hb=.52)
        visor(a, x, -.96, 1.655)
    tube(a, [(-.08, -.72, .60), (-.08, -.60, .69)], .011, "trim", BLACK, 6)
    cabin_mirror(a, -1.00, 1.55)
    # 货斗
    y0, y1, zf, zt, h = -.185, 1.785, .665, .955, .7375
    for g in (-1, 1):                                                                            # 三面栏板：外皮压筋，里皮磨花
        C = Chart(lambda p, q, g=g: np.stack([np.full(np.shape(p), g * h), g * np.asarray(p), np.broadcast_to(q, np.shape(p))], -1))
        panel(a, C, fk([(y0 + .02, zf - .045), (y1 - .02, zf - .045), (y1 - .02, zt), (y0 + .02, zt)], g), (), "paint", WHITE, .5, lip=True, dp=.030, floor=False, occ=.4)
        for q in (.735, .845):
            rib(a, C, fr([(y0 + .06, q), (y1 - .06, q)], g), .030, .007, "paint", WHITE, step=1.0)
        hard(a, g * (h - .035), g * h, y0 + .02, y1 - .02, zf, zt - .001, r=0, mat="metal", col="#D3D5CF", skip="b" + ("r" if g > 0 else "l"), wear=1.0, mid=True)
        for y in (.02, .60, 1.18, 1.70):                                                         # 绳钩
            tube(a, [(g * (h - .004), y - .035, zf - .028), (g * (h + .024), y - .025, zf - .055), (g * (h + .024), y + .025, zf - .055), (g * (h - .004), y + .035, zf - .028)], .007, "metal", "#8E9290", 4)
        for y in (y0 + .05, y1 - .05):                                                           # 栏板扣
            hard(a, g * h, g * (h + .016), y - .022, y + .022, .80, .90, r=.004, mat="metal", col="#9DA19E")
        a.put(T.box(g * h - .012 if g > 0 else -h - .012, g * h + .012 if g > 0 else -h + .012, y0 + .02, y1 - .02, zt - .006, zt + .008, "b", 1.0), "metal", "#C9CCC6", occ=.2)
    C = Chart(lambda p, q: np.stack([-np.asarray(p), np.full(np.shape(p), y1), np.broadcast_to(q, np.shape(p))], -1))
    panel(a, C, [(-h + .02, zf - .045), (h - .02, zf - .045), (h - .02, zt), (-h + .02, zt)], (), "paint", WHITE, .5, dp=.030, floor=False, occ=.4)
    for q in (.735, .845):
        rib(a, C, [(-h + .06, q), (h - .06, q)], .030, .007, "paint", WHITE, step=1.0)
    hard(a, -h + .035, h - .035, y1 - .035, y1, zf, zt - .001, r=0, mat="metal", col="#D3D5CF", skip="bk", wear=1.0)
    a.put(T.box(-h + .02, h - .02, y1 - .012, y1 + .012, zt - .006, zt + .008, "b", 1.0), "metal", "#C9CCC6", occ=.2)
    hard(a, -h, h, y0, y0 + .035, zf - .04, zt, r=.008, mat="metal", col="#C9CCC6", wear=.8)
    n = 9                                                                                        # 斗底：波纹钢板，中间磨亮
    q = np.linspace(-h + .035, h - .035, n * 4 + 1)
    prof = [zf + (.0 if (i // 2) % 2 else -.012) for i in range(len(q))]
    V = np.array([(x, y, z_) for y in (y0 + .035, .8, y1 - .035) for x, z_ in zip(q, prof)])
    m = len(q)
    a.put(K.Piece(V, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(2) for i in range(m - 1)], [.8 * (i % 3 == 0) for j in range(2) for i in range(m - 1)]), "metal", "#B9BDB8", occ=.45, mid=False)
    a.put(T.box(-h, h, y0, y1, zf - .05, zf - .013, ""), "metal", "#8E928F", occ=.5, mid=True)
    for g in (-1, 1):                                                                            # 驾驶室后的护架
        tube(a, [(g * .60, y0 + .02, zt - .02), (g * .60, y0 + .02, 1.60), (g * .54, y0 + .02, 1.665)], .019, "trim", "#3E4245", 6, mid=False)
    tube(a, [(-.545, y0 + .02, 1.665), (.545, y0 + .02, 1.665)], .019, "trim", "#3E4245", 6, mid=False)
    for z_ in (1.10, 1.38):
        tube(a, [(-.60, y0 + .02, z_), (.60, y0 + .02, z_)], .012, "trim", "#3E4245", 5, caps=False)
    basket(a, -.34, .20, zf, yaw=.06)
    basket(a, .30, .28, zf, yaw=-.10, crop="daikon")
    coil(a, .18, 1.22, zf)
    # 底盘、灯、挡泥板
    for g in (-1, 1):
        hard(a, g * .36 - .03, g * .36 + .03, -1.35, 1.72, .46, .57, r=0, mat="metal", col="#4A4D4F", mid=True)
        P = arcp(.9525, .266, .335, 170, 10, 8)
        V = np.array([(g * x, y, z_) for x in (.50, .71) for y, z_ in P])
        F = [(i, i + 1, 9 + i + 1, 9 + i) for i in range(8)]
        for f_ in (F, [f[::-1] for f in F]):
            a.put(K.Piece(V, f_), "trim", "#4A4E51", occ=.6)
        hard(a, g * .52, g * .70, 1.31, 1.318, .13, .42, r=0, col="#3E4245", mid=False)
        hard(a, g * .43, g * .70, 1.735, 1.775, .47, .575, r=.012, col="#3A3E41")
        for x0, x1, c, m_ in ((.44, .50, WHITE, "lampF"), (.505, .575, "#E39A45", "trim"), (.58, .69, WHITE, "lampR")):
            hard(a, g * x0, g * x1, 1.77, 1.787, .485, .560, r=.006, mat=m_, col=c, mid=m_ == "lampR", occ=.1)
    hard(a, -.16, .16, 1.745, 1.76, .56, .61, r=.004, col="#3A3E41")
    plate(a, (0, 1.762, .505), True, "plateY")
    for y, xx in ((-.9525, .55), (.9525, .55)):
        tube(a, [(-xx, y, .266), (xx, y, .266)], .032, "metal", "#4A4D4F", 6)
    for g in (-1, 1):
        for i, z_ in enumerate((.300, .318, .336)):                                              # 板簧
            hard(a, g * .46 - .022, g * .46 + .022, .9525 - .38 + i * .08, .9525 + .38 - i * .08, z_ - .008, z_ + .008, r=0, mat="metal", col="#5F6365")
    turned(a, [(0, 0), (.09, .0), (.09, .46), (0, .46)], 10, (.52, .06, .42), (0, 1, 0), "metal", "#7C807E")
    hard(a, -.66, -.42, -.10, .38, .34, .52, r=.02, mat="metal", col="#5F6365")
    under(a, .60, -1.52, -.22, .30, [], pipe=None, S=S)
    tube(a, [(.12, -.4, .36), (.10, .8, .36), (.20, 1.4, .34), (.20, 1.76, .33)], .020, "metal", "#A5A6A2", 6)
    return dict(hinge=(-float(S.xs(-1.31, .8)) + .030, -1.31, .41), open=1.15, steer=((-.34, -.905, 1.045), 54, .175), seats=[(-.34, -.535, .76), (.34, -.535, .76)], lampF=(.51, .752), lampR=(.635, .52), wheel=(.266, .145, "steel", "#D5D6D0"), wy=(-.9525, .9525), track=1.30,
                col=[(-.73, .73, -1.60, -.19, .15, 1.76), (-.74, .74, -.19, 1.785, .3, .96)])


# ============================================================================ 小型厢货
def BoxTruck(a, d):
    """5.0 × 1.9 × 2.7，轴距 2.5：平头驾驶室加铝厢。"""
    S = Skin([(.36, .79), (.46, .835), (.60, .848), (.80, .85), (.88, .842), (1.18, .836), (1.26, .826), (1.92, .762), (2.06, .738)],
             [(.36, -2.225), (.46, -2.268), (.58, -2.280), (.76, -2.278), (.82, -2.258), (1.16, -2.238), (1.26, -2.200), (1.94, -1.900), (2.06, -1.83)],
             [(.3, -.80), (2.1, -.82)], cf=[(.6, .34), (1.1, .30), (1.3, .24), (2.0, .22)], cr=.08, nf=3.0, nr=3.0, bow=.0, cap=Cap([(-1.9, 2.075), (-1.4, 2.105), (-.8, 2.095)], .030, .74), rad=.080)
    W, yf, ux = (-1.25, .37, .425), S.f, lambda x, z: float(S.uf(x, z))
    seamF = [(-2.02, .36), (-2.02, .80), (-2.01, 1.12), (-1.975, 1.24), (float(yf(1.36)) + .10, 1.36), (float(yf(1.88)) + .09, 1.88), (-1.79, 1.99)]
    seamR = [(-.885, .36), (-.885, 1.2), (-.89, 2.00)]
    ws = rpoly(sym(S, [("x", 0, 1.285), ("y", float(yf(1.30)) + .060, 1.30), ("y", float(yf(1.88)) + .050, 1.88), ("x", 0, 1.925)]), [0, .06, .06, 0, .06, .06], 3)
    hl = two(S, [("x", .49, .83), ("x", .72, .845), ("y", -2.10, .88), ("y", -2.09, 1.035), ("x", .70, 1.045), ("x", .51, 1.01)], [.03, .05, .03, .03, .05, .04])
    gr = rpoly(sym(S, [("x", 0, .88), ("x", .45, .88), ("x", .47, 1.05), ("x", 0, 1.05)]), .02)
    low = rpoly(sym(S, [("x", 0, .44), ("x", .40, .44), ("x", .43, .57), ("x", 0, .57)]), .02)
    fog = two(S, [("x", .54, .46), ("x", .66, .46), ("x", .66, .56), ("x", .54, .56)], .03)
    door = rpoly([(-1.955, .66), (-1.655, .62), *arcp(-1.25, .37, .465, 147, 32, 7), (-.955, .70), (-.955, 1.975), (-1.72, 1.975), (-1.915, 1.37), (-1.955, 1.22)], [.05, .02] + [0] * 8 + [.04, .06, .06, .05, .04])
    dw = rpoly([(-1.84, 1.295), (-1.025, 1.295), (-1.025, 1.885), (-1.67, 1.885), (-1.825, 1.40)], [.03, .05, .05, .06, .04], 3)
    van(a, S, .36, .79, .40, [W], seamF, seamR, hf=([low, *fog], [ws, *hl, gr]), hb=((), ()), hs={g: [fk(door, g)] for g in (1, -1)}, rows=(.85, 1.22), xi=.52, bump=("trim", "#DAD8CF"), step=.18)
    window(a, S, ws)
    for h, g in zip(hl, (1, -1)):
        lamp(a, S, h, [(g * ux(.60, .93), .935, .070)], rim=("chrome", CHROME))
    for h, g in zip(fog, (1, -1)):
        lamp(a, S, h, [(g * ux(.60, .51), .51, .038)], depth=.05)
        s = S.P(A2(g * ux(.77, 1.09)), A2(1.10))[0]
        hard(a, s[0] - g * .01, s[0] + g * .012, s[1] - .04, s[1] + .05, 1.075, 1.115, r=.008, col="#E39A45")
    grille(a, S, gr, 3, .05, bar=(.028, .012), col=("trim", "#C6C8C2"))
    grille(a, S, low, 3, .05)
    seam(a, S, [(u, 1.245) for u in np.linspace(ux(-.76, 1.245), ux(.76, 1.245), 13)])
    seam(a, S, [(u, 1.10) for u in np.linspace(ux(-.72, 1.1), ux(.72, 1.1), 13)])
    wiper(a, S, (ux(-.48, 1.28), 1.27), (ux(-.22, 1.37), 1.365), .58, .06)
    wiper(a, S, (ux(.12, 1.28), 1.27), (ux(.38, 1.37), 1.362), .52, .03)
    plate(a, (0, float(S.f(.68)) - .014, .68), kind="plateG")
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, door, dw, -1.08, 1.13, g < 0, (-1.94, -.955, .70, 1.295), rows=(.85, 1.22), cardkw=dict(speaker=False))
        m = fo(C, g, -1.92, 1.40)
        with (t if t is a else d).at((0, 0, 0)):
            tube(t, [m + A3(0, .02, -.05), m + A3(g * .10, -.06, -.02), m + A3(g * .16, -.07, .10), m + A3(g * .16, -.07, .42), m + A3(g * .06, -.02, .48), m + A3(-g * .01, .08, .46)], .010, "trim", BLACK, 5)
        mirror(t, m + A3(g * .17, -.06, .24), g, .18, .30, .07, arm=((-g * .02, -.01, -.08), (-g * .02, -.01, .08)), col=("trim", BLACK), yaw=.12)
        hard(a, g * .60, g * .84, -1.99, -1.72, .40, .43, r=.008, mat="metal", col="#7C807E")                   # 上车踏板
    roof(a, S)
    z = .78
    lining(a, S, .70, [ws, fu(S, dw, 1), fu(S, door, -1)], "#C9C5BA", y=-.90)
    floor(a, S, z, -2.08, -.86, col="#5F605C")
    wall(a, S, -2.06, .70, 1.28, 1, .04, "#4E5254")
    dash(a, S, -.78, .78, -1.76, 1.33, -2.12, -.42, "#6A6C69", "#4F5355", h=.46)
    lever(a, -.10, -1.62, .86, .38, (.06, .0), r=.024)
    pedals(a, -.42, -1.82, z, 3)
    seat(a, -.42, -1.22, 1.13, .50, "#5F7480", "#7E8F94", legs=z, hb=.54)
    bench(a, -.12, .72, -1.22, 1.13, "#5F7480", legs=z, heads=(.10, .50), hb=.54)
    for x in (-.42, .40):
        visor(a, x, -1.72, 1.955)
    # 铝厢
    y0, y1, z0, z1, h = -.68, 2.72, .93, 2.70, .95
    ALU, EDGE = "#ECE9DF", "#C2C6C3"
    walls = [((g * h, 0, 0), (0, g, 0), y0 * g if g > 0 else -y1, y1 * g if g > 0 else -y0) for g in (1, -1)] + [((0, y0, 0), (1, 0, 0), -h, h), ((0, y1, 0), (-1, 0, 0), -h, h)]
    for i, (o, e, s0, s1) in enumerate(walls):
        C = plane(o, e, (0, 0, 1))
        panel(a, C, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], (), "trim", ALU, .9, lip=False, occ=.35)
        if i < 2:                                                                                # 侧面：竖筋、腰线、车身色块
            for q in np.linspace(s0 + .24, s1 - .24, 9):
                rib(a, C, [(q, z0 + .06), (q, z1 - .06)], .034, .010, "trim", ALU, step=3, ends=False, wear=.6)
            panel(a, C, [(s0 + .05, 1.32), (s1 - .05, 1.32), (s1 - .05, 1.50), (s0 + .05, 1.50)], (), "paint", WHITE, .9, lip=False, off=.0125, occ=.15, k=1.0)
            for q in np.linspace(s0 + .35, s1 - .35, 5):                                       # 边灯
                hard(a, *sorted((o[0], o[0] * 1.014)), e[1] * q - .03, e[1] * q + .03, z0 - .03, z0 - .005, r=.004, col="#E39A45")
    a.put(T.box(-h, h, y0, y1, z0, z1, "flrkb"), "trim", "#DEDCD3", occ=.1, mid=True)
    a.put(T.box(-h, h, y0, y1, z0 - .02, z0, "t"), "metal", "#7C807E", occ=.5, mid=True)
    B = .055
    for g in (-1, 1):                                                                            # 包边型材
        for z_ in (z0, z1):
            hard(a, g * h - g * B * .7, g * h + g * .014, y0 - .012, y1 + .012, z_ - B / 2, z_ + B / 2 - (.012 if z_ == z1 else 0), r=.010, mat="metal", col=EDGE, wear=.8, mid=True)
        for y in (y0, y1):
            s = -1 if y == y0 else 1
            hard(a, g * h - g * B, g * h + g * .014, y - s * B * .7, y + s * .014, z0, z1, r=.010, mat="metal", col=EDGE, wear=.8)
    for y, s in ((y0, -1), (y1, 1)):
        for z_ in (z0, z1):
            hard(a, -h, h, y - s * B * .7, y + s * .013, z_ - B / 2, z_ + B / 2 - .008, r=.010, mat="metal", col=EDGE, wear=.8)
    C = plane((0, y1, 0), (-1, 0, 0), (0, 0, 1))                                                  # 后门
    seam(a, C, [(0, z0 + .05), (0, z1 - .05)], .014, "#3E4245", step=2)
    for x in (-.52, -.10, .10, .52):
        tube(a, [(x, y1 + .030, z0 + .05), (x, y1 + .030, z1 - .05)], .012, "metal", "#9DA19E", 6)
        for z_ in (z0 + .10, 1.45, 2.10, z1 - .10):
            hard(a, x - .028, x + .028, y1 + .005, y1 + .038, z_ - .018, z_ + .018, r=.004, mat="metal", col="#8E9290")
    for x, s in ((-.10, -1), (.10, 1), (-.52, 1), (.52, -1)):
        hard(a, x, x + s * .22, y1 + .040, y1 + .052, 1.40, 1.43, r=.004, mat="metal", col="#7C807E")
    for g in (-1, 1):
        for z_ in (1.12, 1.80, 2.48):
            hard(a, g * (h - .15), g * (h + .010), y1 + .004, y1 + .018, z_ - .03, z_ + .03, r=.004, mat="metal", col="#8E9290")
        hard(a, g * .40 - .04, g * .40 + .04, -2.0, 2.62, .66, .80, r=0, mat="metal", col="#4A4D4F", mid=True)
        for z_ in (.52, .70):                                                                    # 侧防护栏
            hard(a, g * .885, g * .915, -.60, .72, z_ - .035, z_ + .035, r=.006, mat="metal", col="#B9BDB8", mid=z_ < .6)
        for y in (-.50, .60):
            hard(a, g * .86, g * .885, y - .02, y + .02, .46, z0, r=0, mat="metal", col="#7C807E")
        P = arcp(1.25, .37, .455, 165, 15, 8)
        V = np.array([(g * x, y, z_) for x in (.60, .93) for y, z_ in P])
        F = [(i, i + 1, 9 + i + 1, 9 + i) for i in range(8)]
        for f_ in (F, [f[::-1] for f in F]):
            a.put(K.Piece(V, f_), "trim", "#4A4E51", occ=.6)
        hard(a, g * .62, g * .92, 1.76, 1.768, .18, .66, r=0, col="#3E4245")
        hard(a, g * .50, g * .90, 2.66, 2.715, .56, .69, r=.012, col="#3A3E41")
        for x0, x1, c, m_ in ((.52, .60, WHITE, "lampF"), (.61, .71, "#E39A45", "trim"), (.72, .88, WHITE, "lampR")):
            hard(a, g * x0, g * x1, 2.71, 2.728, .575, .675, r=.006, mat=m_, col=c, mid=m_ == "lampR", occ=.1)
        for z_ in (.40, .42, .44):
            hard(a, g * .56 - .03, g * .56 + .03, 1.25 - .45 + (z_ - .40) * 5, 1.25 + .45 - (z_ - .40) * 5, z_ - .009, z_ + .009, r=0, mat="metal", col="#5F6365")
    hard(a, -.90, .90, 2.60, 2.66, .44, .54, r=.012, mat="metal", col="#C9CCC6", mid=True)
    plate(a, (0, 2.668, .625), True, "plateG")
    hard(a, -.18, .18, 2.62, 2.665, .53, .72, r=0, mat="metal", col="#5F6365")
    turned(a, [(0, 0), (.17, .0), (.18, .03), (.18, .62), (.17, .65), (0, .65)], 12, (.62, -.45, .64), (0, 1, 0), "metal", "#9DA19E")
    hard(a, -.80, -.48, -.45, .10, .50, .80, r=.02, mat="metal", col="#5F6365")
    for y in (-1.25, 1.25):
        tube(a, [(-.62, y, .37), (.62, y, .37)], .042, "metal", "#4A4D4F", 6)
    turned(a, [(0, -.12), (.10, -.07), (.12, 0), (.08, .07), (0, .11)], 8, (0, 1.25, .37), (0, -1, 0), "metal", "#4A4D4F")
    under(a, .70, -2.18, -.80, .50, [], pipe=None, S=S)
    return dict(hinge=(-float(S.xs(-1.925, 1.0)) + .032, -1.925, .62), open=1.15, steer=((-.42, -1.615, 1.40), 58, .195), seats=[(-.42, -1.22, 1.13), (.40, -1.22, 1.13)], lampF=(.60, .935), lampR=(.80, .625), wheel=(.37, .205, "bus", "#D5D6D0"), wy=(-1.25, 1.25), track=1.50, rim=.60,
                col=[(-.84, .84, -2.27, -.75, .25, 2.10), (-.95, .95, -.70, 2.72, .45, 2.70)])


# ============================================================================ 巴士
def busseat(a, x, y, z, w=.86, col=WHITE, cell="moquette", frame="#8E9290", floor_=.85, hb=.50, grip="#E9A23C", wood=False, n=2):
    """巴士双人座：坐垫、靠背（里外两面）、椅背扶手、椅腿。"""
    if not FINE[0]:
        return
    soft(a, x - w / 2, x + w / 2, y - .34, y + .12, z - .10, z, r=.030, puff=.010, col=col, cell=cell, skip="z-")
    with a.at((x, y + .08, z - .04), R=K.rot(-.20, 0, 0)):
        soft(a, -w / 2, w / 2, 0, .075, 0, hb, r=.030, col=col, cell=cell, skip="z-")
        if wood:
            hard(a, -w / 2 - .012, w / 2 + .012, .060, .100, -.02, hb + .025, r=0, mat="inner", col=WHITE, cell="wood")
        else:
            a.put(T.box(-w / 2 - .006, w / 2 + .006, .055, .088, -.02, hb + .010, "f", .5), "inner", "#C9C6BC", occ=.35)
        for g in (-1, 1) if grip else ():
            tube(a, [(g * w * .36, .045, hb - .02), (g * w * .34, .045, hb + .055), (g * w * .16, .045, hb + .055), (g * w * .14, .045, hb - .02)], .011, "trim", grip, 5, caps=False)
    hard(a, x - w * .40, x + w * .40, y - .26, y + .10, z - .125, z - .095, r=0, mat="metal", col=frame)
    for g in (-1, 1):
        hard(a, x + g * w * .36 - .018, x + g * w * .36 + .018, y - .20, y + .06, floor_, z - .12, r=0, mat="metal", col=frame)


def pole(a, x, y, z0, z1, col="#E9A23C", r=.016):
    tube(a, [(x, y, z0), (x, y, z1)], r, "trim", col, 6, caps=False)


def busleaf(t, C, g, y0, y1, z0, z1, frame=("trim", "#8F9594"), split=None, m=.055, hinge=None, bar="#E9A23C", lin="#B9BDB9"):
    """折门的一扇：铝框、上下两块玻璃、门里的竖扶手。"""
    H = rpoly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], .02)
    s = split or z0 + (z1 - z0) * .46
    W = [rpoly([(y0 + m, a_), (y1 - m, a_), (y1 - m, b_), (y0 + m, b_)], .035) for a_, b_ in ((z0 + .12, s - .03), (s + .03, z1 - .07))]
    panel(t, C, fk(H, g), [fk(w, g) for w in W], *frame, step=.4, thick=.045, floor=False)
    for w in W:
        window(t, C, fk(w, g), th=.045, trim=lin)
    liner(t, C, wide(H, g, .010), [fk(w, g) for w in W], lin, off=-.045, step=.6)
    p, q = fo(C, g, (y0 + y1) / 2, z0 + .45, -.045), fo(C, g, (y0 + y1) / 2, z1 - .45, -.045)
    tube(t, [p, p + A3(-g * .05, 0, .04), q + A3(-g * .05, 0, -.04), q], .012, "trim", bar, 5, caps=False)


def RouteBus(a, d):
    """8.99 × 2.30 × 3.0，轴距 4.4：路线巴士，米白底青绿带，前后电子路牌，左侧前折门、中门。"""
    TEAL, TEAL2 = "#3F8F87", "#2F6F72"
    S = Skin([(.34, 1.095), (.44, 1.135), (.60, 1.148), (1.10, 1.150), (1.30, 1.145), (2.40, 1.095), (2.80, 1.065)],
             [(.34, -4.300), (.44, -4.338), (.78, -4.350), (.86, -4.336), (1.26, -4.325), (2.42, -4.225), (2.80, -4.170)],
             [(.34, 4.59), (.44, 4.63), (.78, 4.640), (.86, 4.625), (1.55, 4.620), (2.45, 4.575), (2.80, 4.540)],
             cf=.30, cr=.20, nf=3.2, nr=3.6, bow=.004, cap=Cap([(-4.1, 2.855), (-3.5, 2.880), (4.0, 2.880), (4.5, 2.860)], .045, 1.06), rad=.115, zref=1.0)
    S.rstep = .9
    ar, ux, SC = [(-2.2, .46, .545), (2.2, .46, .545)], lambda x, z, r=False: float(S.uf(x, z, r)), S.cap
    seamF = [(-4.115, .34), (-4.115, .87), (-4.10, 1.3), (-4.06, 1.9), (-4.015, 2.45), (-4.00, 2.76)]
    seamR = [(4.42, .34), (4.42, .87), (4.41, 1.6), (4.385, 2.45), (4.37, 2.76)]
    ws = rpoly(sym(S, [("x", 0, 1.33), ("x", 1.055, 1.35), ("x", 1.015, 2.36), ("x", 0, 2.385)]), [0, .08, .08, 0, .08, .08], 3)
    sg = rpoly(sym(S, [("x", 0, 2.45), ("x", .92, 2.45), ("x", .90, 2.73), ("x", 0, 2.745)]), [0, .04, .05, 0, .05, .04])
    hl = two(S, [("x", .66, .90), ("x", .98, .915), ("x", 1.05, .96), ("x", 1.05, 1.09), ("x", .94, 1.11), ("x", .68, 1.09)], [.04, .05, .02, .04, .05, .05])
    low = rpoly(sym(S, [("x", 0, .46), ("x", .55, .46), ("x", .58, .58), ("x", 0, .58)]), .02)
    fog = two(S, [("x", .70, .47), ("x", .86, .47), ("x", .86, .60), ("x", .70, .60)], .05)
    rw = rpoly(sym(S, [("x", 0, 1.72), ("x", .90, 1.72), ("x", .87, 2.40), ("x", 0, 2.42)], True), [0, .08, .08, 0, .08, .08], 3)
    eng = rpoly(sym(S, [("x", 0, .90), ("x", .64, .90), ("x", .64, 1.44), ("x", 0, 1.44)], True), [0, .05, .05, 0, .05, .05])
    tl = two(S, [("x", .87, .92), ("x", 1.03, .92), ("x", 1.03, 1.46), ("x", .87, 1.46)], .02, True)
    fd = rpoly([(-3.985, .42), (-3.015, .42), (-3.015, 2.44), (-3.985, 2.44)], .03)
    md = rpoly([(-.62, .42), (.62, .42), (.62, 2.44), (-.62, 2.44)], .03)
    wz0, wz1 = 1.40, 2.36
    pane = lambda y0, y1: rpoly([(y0, wz0), (y1, wz0), (y1, wz1), (y0, wz1)], .06, 2)
    drv = rpoly([(-3.94, 1.30), (-3.02, 1.30), (-3.02, wz1), (-3.94, wz1)], .06, 2)
    ys_ = [(-2.90, -1.82), (-1.74, -.72), (.72, 1.86), (1.94, 3.08), (3.16, 4.28)]
    wins = {1: [pane(*q) for q in ys_], -1: [drv] + [pane(*q) for q in ((-2.90, -1.82), (-1.74, -.66), (-.58, .56), (.64, 1.86), (1.94, 3.08), (3.16, 4.28))]}
    van(a, S, .34, .865, .865, ar, seamF, seamR, hf=([low, *fog], [ws, sg, *hl]), hb=((), [rw, eng, *tl]), hs={1: [fk(fd, 1), fk(md, 1)] + [fk(w, 1) for w in wins[1]], -1: [fk(w, -1) for w in wins[-1]]}, step=.42, step2=.24, rows=(1.12,), xi=.72)
    # 腰带：贴着车身走的一圈青绿
    uF, uR = float(S.us(-4.115, 1.2)), float(S.us(4.42, 1.2))
    def band(C, a0, a1, z0, z1, c):
        n = max(2, int(abs(a1 - a0) / (.09 if isinstance(C, Skin) and FINE[0] else .8)) + 1)
        strip(a, C, np.stack([np.linspace(a0, a1, n), np.full(n, (z0 + z1) / 2)], 1), [((z1 - z0) / 2, .005), ((z0 - z1) / 2, .005)], "trim", c, closed=False, occ=.1, mid=True)
    for z0, z1, c in ((1.135, 1.265, TEAL), (1.285, 1.310, "#D9913F")):
        for q0, q1 in ((-uF, -ux(1.06, 1.2)), (ux(1.06, 1.2), uF)) if z0 < 1.2 else ((-uF, uF),):
            band(S, q0, q1, z0, z1, c)
        band(S, -uF, uF, z0, z1, c)
        band(S, uR, S.U - .66, z0, z1, c) if z1 < 1.45 else None
        band(S, S.U + .66, 2 * S.U - uR, z0, z1, c)
        for g in (1, -1):
            C = S.flank(g)
            for y0, y1 in (((-4.115, -3.99), (-3.01, -.625), (.625, 4.42)) if g > 0 else ((-4.115, 4.42),)):
                band(C, *sorted((g * y0, g * y1)), z0, z1, c)
    for g in (1, -1):
        C = S.flank(g)
        for y0, y1 in (((-1.62, -.65), (.65, 1.62), (2.78, 4.42)) if g > 0 else ((-4.115, -2.78), (-1.62, 1.62), (2.78, 4.42))):
            band(C, *sorted((g * y0, g * y1)), .36, .56, TEAL2)
    window(a, S, ws, step=.5)
    rib(a, S, [(0, 1.335), (0, 2.38)], .030, .008, col=RUBBER, base=-.01)
    window(a, S, sg, frame=BLACK, inner=False, step=.4)
    panel(a, S, inset(np.asarray(sg)[::1] if area(np.asarray(sg)) > 0 else np.asarray(sg)[::-1], -.02), (), "trim", "#23282B", .5, lip=False, off=-.05, occ=.2, mid=False)
    pic(a, "led", (0, float(S.f(2.6)) + .036, 2.595), (1, 0, 0), (0, .16, 1), 1.40, .245)
    for h, g in zip(hl, (1, -1)):
        lamp(a, S, h, [(g * ux(.90, 1.0), 1.005, .078), (g * ux(.75, 1.0), 1.0, .062)], rim=("chrome", CHROME))
    grille(a, S, low, 3, .06)
    for h, g in zip(fog, (1, -1)):
        lamp(a, S, h, [(g * ux(.78, .53), .535, .052)], depth=.05)
        s = fo(S.flank(g), g, -2.86 if g > 0 else -2.92, 1.20)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .012)), s[1] - .04, s[1] + .04, 1.18, 1.22, r=.008, col="#E39A45")
        hard(a, g * .98, g * 1.07, -4.30, -4.27, .70, .79, r=.01, mat="trim", col="#E39A45")
    wiper(a, S, (ux(-.62, 1.30), 1.300), (ux(-.28, 1.52), 1.50), .80, .10)
    wiper(a, S, (ux(.22, 1.30), 1.300), (ux(.56, 1.52), 1.49), .74, .05)
    plate(a, (0, float(S.f(.70)) - .014, .70), kind="plateG")
    for g in (1, -1):
        C = S.flank(g)
        for w in wins[g]:
            window(a, C, fk(w, g), step=.45)
            y0, y1 = w[:, 0].min(), w[:, 0].max()
            if y1 - y0 > 1.0:                                                                    # 上面一截推拉小窗
                rib(a, C, fr([(y0 + .02, 1.98), (y1 - .02, 1.98)], g), .030, .003, base=-.012, step=2)
                rib(a, C, fr([((y0 + y1) / 2, 1.99), ((y0 + y1) / 2, wz1 - .01)], g), .026, .003, base=-.012, step=2)
        tube(a, [fo(C, g, y, topz(S, y) - .012, .012) for y in np.linspace(-3.9, 4.3, 9)], .011, "trim", "#8A8F8E", 4)
    C = S.flank(1)
    opening(a, C, fd, mat="trim", col="#8F9594", step=.5)
    opening(a, C, md, mat="trim", col="#8F9594", step=.5)
    t2 = a
    if FINE[0]:
        t2 = Car("RouteBus_Door2", 77)
    busleaf(d, C, 1, -3.98, -3.505, .425, 2.435)
    busleaf(t2, C, 1, -3.495, -3.02, .425, 2.435)
    busleaf(a, C, 1, -.615, -.005, .425, 2.435)
    busleaf(a, C, 1, .005, .615, .425, 2.435)
    m = A3(1.02, -4.22, 1.95)                                                                    # 前面伸出去的大镜子
    for g in (1, -1):
        q = m * A3(g, 1, 1)
        tube(a, [q + A3(0, .02, .52), q + A3(g * .10, -.16, .50), q + A3(g * .16, -.24, .30)], .015, "trim", BLACK, 5)
        mirror(a, q + A3(g * .16, -.24, .10), g, .20, .38, .08, arm=((0, 0, .17), (0, 0, .24)), col=("trim", BLACK), yaw=.10)
    window(a, S, rw, step=.5)
    grille(a, S, eng, 7, .05, bar=(.050, .012), col=("trim", "#D9D6CB"), back="#3A3E41", rim=("trim", "#B9BDB8"))
    for h, g in zip(tl, (1, -1)):
        lo, hi = h[:, 0].min() + .02, h[:, 0].max() - .02
        tail(a, S, h, [(rpoly([(lo, z0), (hi, z0), (hi, z0 + .12), (lo, z0 + .12)], .02), c) for z0, c in ((1.27, "#E39A45"), (.95, "#EFECE2"))])
    plate(a, (.36, 4.637, .72), True, "plateG")
    y = float(S.r(1.58)) + .012
    hard(a, -.62, .06, y - .03, y + .012, 1.48, 1.68, r=.010, col=BLACK)
    pic(a, "ledS", (-.45, y + .0135, 1.58), (-1, 0, 0), (0, 0, 1), .30, .17)

    roof(a, S, step=1.0, lining="#E2DFD6")
    for y0, y1, x, h in ((-1.6, .6, .74, .105), (2.4, 3.7, .60, .085)):                          # 车顶空调、通风口
        soft(a, -x, x, y0, y1, 2.80, 2.88 + h, r=.05, mat="trim", col="#E4E1D7", mid=True, skip="z-")
        for i in range(5):
            hard(a, -x * .7, x * .7, y0 + .25 + i * .10, y0 + .30 + i * .10, 2.875 + h, 2.888 + h, r=0, col="#8A8F8E")
    # 车里
    zf = .86
    hol = [ws, rw] + [fu(S, w, g) for g in (1, -1) for w in wins[g]] + [fu(S, fd, 1), fu(S, md, 1)]
    lining(a, S, .40, hol, "#D5D3C9", y=.60, step=.9)
    F = Chart(lambda p, q: np.stack([p, q, np.full(np.shape(p), zf)], -1))
    if FINE[0]:                                                                                 # 地板，前门中门处留踏步
        P = [(-1.085, -4.12), (.55, -4.12), (.55, -2.93), (1.085, -2.93), (1.085, -.70), (.62, -.70), (.62, .70), (1.085, .70), (1.085, 4.45), (-1.085, 4.45)]
        panel(a, F, P, (), "inner", "#8A8A80", .9, lip=False, occ=.35, mid=False)
        for y0, y1, x0 in ((-4.12, -2.93, .55), (-.70, .70, .62)):
            for x_, z_, xe in ((x0, .645, x0 + .28), (x0 + .28, .43, 1.12)):
                a.put(T.box(x_, xe, y0, y1, z_ - .02, z_, "bflrk"), "inner", "#7E7E76", occ=.35)
                a.put(T.box(x_ - .01, x_, y0, y1, z_, z_ + .215, "btfkl"), "inner", "#A9A89E", occ=.35)
                a.put(T.box(x_, x_ + .035, y0 + .02, y1 - .02, z_ + .215 - .002, z_ + .2155, "bflrk"), "inner", "#E9B84C", occ=.1)
            for y_, s in ((y0, "tbklr"), (y1, "tbflr")):
                a.put(T.box(x0, 1.09, y_ - .005, y_ + .005, .43, zf, "tblr" + ("f" if y_ == y0 else "k")), "inner", "#A9A89E", occ=.4)
    dash(a, S, -1.06, .52, -4.02, 1.335, -4.28, -.66, "#6A6C69", "#4F5355", h=.46, gauge=(.40, .15), vents=False, glove=False, stack=False, hump=.03)
    hard(a, -.36, -.10, -4.05, -3.99, 1.08, 1.27, r=.01, mat="inner", col="#33373A")
    pic(a, "radio", (-.23, -3.9885, 1.175), (-1, 0, 0), (0, 0, 1), .22, .15)
    for i in range(6):
        turned(a, [(.010, 0), (.010, .010), (0, .012)], 6, (.02 + .075 * i, -4.005, 1.20), (0, 1, 0), "inner", ("#D25A43", "#E9B84C", "#E9E4D4")[i % 3])
    seat(a, -.66, -3.36, 1.33, .50, "#55656E", "#6F8A92", legs=zf, hb=.62)
    hard(a, -1.05, -.36, -2.98, -2.95, zf, 1.75, r=.006, mat="inner", col="#C9C6BC")                 # 驾驶席隔板、扶栏
    tube(a, [(-.36, -2.97, zf), (-.36, -2.97, 2.05), (-1.03, -2.97, 2.05)], .016, "trim", "#E9A23C", 6)
    lever(a, -.28, -3.62, zf + .02, .48, (.04, .0), r=.022)
    pedals(a, -.62, -3.98, zf, 2)
    hard(a, .20, .44, -3.86, -3.62, zf, 1.72, r=.02, mat="inner", col="#D9D6CB")                      # 运賃箱
    hard(a, .18, .46, -3.88, -3.60, 1.72, 1.78, r=.012, mat="inner", col="#4A6E74")
    hard(a, .23, .41, -3.63, -3.612, 1.36, 1.62, r=.006, mat="inner", col="#3A3E41")
    cabin_mirror(a, -4.08, 2.30, w=.34)
    for y in (-1.95, -1.20):
        busseat(a, .66, y, zf + .47)
    for y in (-1.95, -1.20, -.45, .30, 1.05):
        busseat(a, -.66, y, zf + .47)
    for y in (1.72, 2.52, 3.27):
        for x in (-.66, .66):
            busseat(a, x, y, zf + .47 + (.12 if y > 1.4 else 0), grip="#E9A23C" if y < 3 else None)
    if FINE[0]:
        soft(a, -1.02, 1.02, 3.86, 4.36, zf + .36, zf + .56, r=.035, puff=.012, col=WHITE, cell="moquette")
        soft(a, -1.02, 1.02, 4.30, 4.42, zf + .50, zf + 1.02, r=.035, col=WHITE, cell="moquette")
        hard(a, -1.04, 1.04, 1.48, 4.42, zf, zf + .12, r=0, mat="inner", col="#8A8A80")
        for x, y in ((.44, -2.90), (.60, -.72), (.60, .72), (-.24, -.80), (-.24, 1.40), (.24, 1.40)):
            pole(a, x, y, zf, 2.74)
        for x in (-.42, .42):
            tube(a, [(x, -2.8, 2.52), (x, 3.9, 2.52)], .013, "trim", "#C9CCC6", 5)
            for y in (-2.3, -1.6, -.9, 0, .9, 1.7, 2.5):
                a.put(T.box(x - .010, x + .010, y - .014, y + .014, 2.36, 2.51, "tb"), "trim", "#E9E4D4", occ=.1)
                p = ring3(.045, .008, 8, 4).turn(0, pi / 2, pi / 2).move(x, y, 2.315)
                a.put(p, "trim", "#F4F1E6", smooth=True, occ=.1)
        for x in (-.55, .55):
            hard(a, x - .06, x + .06, -2.8, 3.9, 2.775, 2.80, r=0, mat="lampF", col=WHITE, skip="t")
    under(a, 1.02, -4.2, 4.5, .40, [(-2.2, .46, .90), (2.2, .46, .90)], pipe=-.55, S=S)
    out = dict(hinge=(float(S.xs(-3.98, 1.2)) - .035, -3.98, .425), open=1.48, steer=((-.66, -3.80, 1.555), 64, .225), sw=dict(spokes=2, hub=.06), seats=[(-.66, -3.36, 1.33), (.66, -1.20, zf + .47)], lampF=(.88, 1.0), lampR=(.95, 1.19), wheel=(.46, .27, "bus", "#D5D6D0"), wy=(-2.2, 2.2), track=1.92, rim=.60,
               doorat=(1.60, -3.50), col=[(-1.14, 1.14, -4.33, 4.62, .30, 2.88)])
    if t2 is not a:
        out["door2"] = (t2, (float(S.xs(-3.02, 1.2)) - .035, -3.02, .425), -1.48)
    return out


# ============================================================================ 复古巴士
def RetroBus(a, d):
    """7.0 × 2.1 × 2.9，轴距 4.2：昭和鼻头巴士。长引擎盖、独立翼子板、圆大灯、竖条镀铬格栅、一圈圆角窗、车顶行李架、木地板和花布座椅。"""
    CREAM, GOLD = "#F1E7CC", "#D8B25A"
    S = Skin([(.42, .965), (.52, 1.005), (.75, 1.035), (1.25, 1.050), (1.42, 1.046), (2.20, .985), (2.55, .940)],
             [(.42, -1.45), (1.40, -1.45), (1.50, -1.440), (2.20, -1.27), (2.55, -1.18)],
             [(.42, 3.92), (.55, 3.99), (.90, 4.040), (1.35, 4.050), (2.20, 3.94), (2.55, 3.86)],
             cf=.30, cr=.52, nf=3.0, nr=2.5, bow=.012, cap=Cap([(-1.2, 2.585), (-.6, 2.665), (2.6, 2.675), (3.7, 2.590)], .085, .95, soft=.3), rad=.165, zref=1.2)
    S.rstep = .9
    ar, fr_ = [(2.1, .40, .50)], (-2.1, .40)
    ux = lambda x, z, r=False: float(S.uf(x, z, r))
    seamF = [(-1.13, .42), (-1.13, .92), (-1.13, 1.40), (-1.07, 1.8), (-.97, 2.2), (-.92, 2.42)]
    seamR = [(3.40, .42), (3.40, .92), (3.40, 1.40), (3.36, 2.2), (3.33, 2.42)]
    z0, z1 = 1.46, 2.17                                                                          # 一圈窗的上下沿
    ws = two(S, [("x", .045, 1.53), ("x", .80, 1.55), ("x", .765, 2.13), ("x", .045, 2.165)], [.05, .12, .13, .06], n=4)
    cor = two(S, [("y", -1.19, 1.56), ("y", -1.03, 1.56), ("y", -.945, 2.11), ("y", -1.085, 2.11)], .05)
    pane = lambda y0, y1: rpoly([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], .105, 3)
    ry = [(-.18, .50), (.58, 1.26), (1.34, 2.02), (2.10, 2.78), (2.86, 3.34)]
    dw = pane(-.90, -.30)
    fdoor = rpoly([(-.955, .52), (-.245, .52), (-.245, 2.25), (-.925, 2.25)], [.05, .05, .13, .13], 3)
    rw = rpoly(sym(S, [("x", 0, z0 + .02), ("x", .43, z0 + .02), ("x", .41, z1 - .02), ("x", 0, z1)], True), [0, .10, .10, 0, .10, .10], 4)
    rc = two(S, [("x", .52, z0 + .02), ("y", 3.60, z0 + .02), ("y", 3.55, z1 - .03), ("x", .50, z1 - .03)], .10, True, 4)
    van(a, S, .42, .90, .80, ar, seamF, seamR, hf=((), [*ws, *cor]), hb=((), [rw, *rc]), hs={g: ([fk(fdoor, g)] if g > 0 else [fk(dw, g)]) + [fk(pane(*q), g) for q in ry] for g in (1, -1)}, step=.42, step2=.30, rows=(1.30,), xi=.66)
    fkw = dict(frame="#E9DDBE", chrome=.012, step=.5, seal=.022, trim="#A9774A")
    for w in (*ws, *cor):
        window(a, S, w, **fkw)
    for w in (rw, *rc):
        window(a, S, w, **fkw)
    for g in (1, -1):
        C = S.flank(g)
        for q in ry:
            window(a, C, fk(pane(*q), g), **fkw)
            rib(a, C, fr([(q[0] + .03, 1.86), (q[1] - .03, 1.86)], g), .024, .004, "chrome", CHROME, base=-.012, step=2)
        if g < 0:
            window(a, C, fk(dw, g), **fkw)
            mirror(a, fo(C, g, -.98, 1.62) + A3(g * .19, -.10, .10), g, .15, .22, .05, arm=((-g * .19, .06, -.10), (-g * .02, .01, -.08)), col=("chrome", CHROME), stalk=SILVER)
    mirror(a, fo(S.flank(1), 1, -1.08, 1.62) + A3(.17, -.10, .10), 1, .15, .22, .05, arm=((-.17, .06, -.10), (-.02, .01, -.08)), col=("chrome", CHROME), stalk=SILVER)
    C = S.flank(1)
    opening(a, C, fdoor, step=.36)
    t2 = Car("RetroBus_Door2", 78) if FINE[0] else a
    for t, y0, y1 in ((d, -.94, -.603), (t2, -.597, -.255)):                                    # 对开的折门，每扇上下两块圆角玻璃
        H = rpoly([(y0, .53), (y1, .53), (y1, 2.235), (y0 + (.02 if t is d else 0), 2.235)], [.04 if t is d else .01, .01 if t is d else .04, .01 if t is d else .10, .10 if t is d else .01])
        W = [rpoly([(y0 + .065, p), (y1 - .065, p), (y1 - .065, q), (y0 + .065, q)], .07, 3) for p, q in ((z0 - .05, z1 - .04), (.95, 1.26))]
        panel(t, C, fk(H, 1), [fk(w, 1) for w in W], step=.30, thick=.045, floor=False, rows=(1.30,))
        for w in W:
            window(t, C, fk(w, 1), th=.050, **{**fkw, "chrome": 0})
        liner(t, C, wide(H, 1, .010), [fk(w, 1) for w in W], "#A9774A", off=-.045, step=.6)
        q = fo(C, 1, (y0 + y1) / 2, 1.34, -.045)
        tube(t, [q + A3(0, -.09, 0), q + A3(-.045, -.07, 0), q + A3(-.045, .07, 0), q + A3(0, .09, 0)], .011, "chrome", GOLD, 5, caps=False)
    # 腰线、下摆的镀铬条和描金
    def girdle(z, w, h, m, c, k=0):
        for A_ in ([(-1.10, z), (-.97, z)], [(-.23, z), (3.40, z)]):
            rib(a, S.flank(1), fr(A_, 1), w, h, m, c, step=.6, ends=False, mid=k)
        rib(a, S.flank(-1), fr([(-1.10, z), (3.40, z)], -1), w, h, m, c, step=.6, ends=False, mid=k)
        u = np.linspace(float(S.us(3.40, z)), 2 * S.U - float(S.us(3.40, z)), 13 if FINE[0] else 6)
        rib(a, S, np.stack([u, np.full(len(u), z)], 1)[::-1], w, h, m, c, step=.4, ends=False, mid=k)
    girdle(1.375, .040, .012, "chrome", CHROME, True)
    girdle(1.30, .012, .003, "trim", GOLD)
    girdle(.98, .020, .008, "chrome", CHROME)
    girdle(2.285, .026, .008, "trim", CREAM)
    # 尾部：圆尾灯、镀铬保险杠、小梯子
    for g in (1, -1):
        for z, r, m in ((.76, .062, "lampR"), (.93, .050, "trim")):
            p, n = S.P(A2(S.U - g * .62), A2(z))[0], S.N(A2(S.U - g * .62), A2(z))[0]
            turned(a, [(r * 1.25, -.01), (r * 1.25, .014), (r * 1.05, .024)], 12, p, n, "chrome", CHROME, occ=.15)
            turned(a, [(r * 1.05, .016), (r * .85, .036), (0, .046)], 12, p, n, m, WHITE if m == "lampR" else "#E39A45", occ=.1, mid=m == "lampR")
    for yb, s in ((4.10, 1), (-2.90, -1)):                                                       # 前后保险杠：两头往回弯
        x = np.linspace(-1, 1, 11 if FINE[0] else 5)
        R = [np.column_stack([np.full(8, .99 * q) , yb - s * .20 * abs(q) ** 3.5 + PG.rrect(.040, .135, .016)[:, 0], (.52 if s > 0 else .50) + PG.rrect(.040, .135, .016)[:, 1]]) for q in x]
        a.put(PG.loft(R), "chrome", CHROME, smooth=True, occ=.15, mid=True)
        for q in (-.42, .42):
            soft(a, q - .028, q + .028, yb + s * .012 - .022, yb + s * .012 + .034, .40, .66, r=.02, mat="chrome", col=CHROME)
            hard(a, q - .025, q + .025, yb - s * .30, yb, .48, .53, r=0, mat="metal", col="#5F6365")
    plate(a, (0, 4.066, .755), True, "plateG")
    for x in (.50, .78):
        tube(a, [(x, 4.02 - .10 * (x > .6), .80), (x, 4.10 - .10 * (x > .6), .90), (x, 4.09 - .10 * (x > .6), 2.0), (x, 3.92 - .08 * (x > .6), 2.55), (x, 3.70, 2.74)], .013, "chrome", CHROME, 5)
    for i in range(6):
        z = .98 + i * .26
        tube(a, [(.50, 4.095 - max(0, z - 2.0) * .30, z), (.78, 3.995 - max(0, z - 2.0) * .30, z)], .011, "chrome", CHROME, 5, caps=False)
    # 车顶（奶白）、行李架、箱子
    hard(a, -.40, .40, -2.74, -2.70, .47, .60, r=.012, mat="paint", col=WHITE, mid=True)
    roof(a, S, "trim", CREAM, step=1.1, lining="#EFE6CF")
    P = [(-.70, -.55), (.70, -.55), (.70, 1.25), (.70, 3.05), (-.70, 3.05), (-.70, 1.25)]
    ztop = lambda x, y: float(S.cap.z(x, y))
    for dz, r in ((.085, .012), (.165, .015)):
        L = rpoly(P, .16, 3)
        L = np.vstack([L, L[:1]])
        tube(a, [(x, y, ztop(.0, y) + dz) for x, y in L], r, "chrome", CHROME, 5 if dz > .1 else 4, caps=False)
    for g in (-1, 1):
        for y in (-.40, .45, 1.30, 2.15, 2.90):
            tube(a, [(g * .70, y, ztop(.70, y) - .01), (g * .70, y, ztop(0, y) + .165)], .011, "chrome", CHROME, 5, caps=False)
    for y in np.arange(-.35, 3.0, .36):
        hard(a, -.70, .70, y - .030, y + .030, ztop(0, y) + .020, ztop(0, y) + .036, r=0, mat="inner", col=WHITE, cell="wood")
    for x, y, w, dd, h, c, c2 in ((-.28, .55, .62, .40, .20, "#8A5A3C", "#5E3B27"), (.36, .75, .44, .58, .17, "#B98A52", "#7A5232"), (-.10, 1.75, .74, .46, .24, "#6E7F6A", "#47543F")):
        z = ztop(0, y) + (.036 if FINE[0] else -.02)                                             # 旧皮箱
        soft(a, x - w / 2, x + w / 2, y - dd / 2, y + dd / 2, z, z + h, r=.022, mat="inner", col=c, cell="tweed", mid=True)
        for q in (-.30, .30):
            hard(a, x + q * w - .018, x + q * w + .018, y - dd / 2 - .006, y + dd / 2 + .006, z - .002, z + h + .006, r=0, mat="inner", col=c2)
        for q in (-1, 1):
            for v in (-1, 1):
                hard(a, x + q * (w / 2 - .02) - .026, x + q * (w / 2 - .02) + .026, y + v * (dd / 2 - .02) - .026, y + v * (dd / 2 - .02) + .026, z + h - .03, z + h + .004, r=0, mat="chrome", col=GOLD, skip="b")
    zb = float(S.f(2.40))
    hard(a, -.60, .60, zb - .075, zb + .06, 2.235, 2.485, r=.03, mat="trim", col=CREAM, mid=True)              # 路牌盒
    pic(a, "retro", (0, zb - .0765, 2.36), (1, 0, 0), (0, 0, 1), 1.10, .205)
    for x in (-.78, .78):
        q = S.P(A2(ux(x, 2.36)), A2(2.36))[0]
        turned(a, [(.034, -.01), (.034, .02), (.022, .045), (0, .052)], 9, q, (0, -1, .1), "trim", "#E39A45", occ=.1)
    # 引擎盖：前低后高的拱
    hw, zt = Line([(-2.80, .335), (-2.70, .400), (-2.45, .455), (-1.95, .545), (-1.40, .690)], .10), Line([(-2.80, 1.235), (-2.70, 1.315), (-2.45, 1.345), (-1.95, 1.390), (-1.40, 1.460)], .10)
    zs = .74

    def hood(p, y, o=0.0):
        """p：绕拱一圈的参数 −1（−x 侧底）…1（+x 侧底）。"""
        t = (1 - np.asarray(p, float)) * pi / 2
        c, s, n = np.cos(t), np.sin(t), 3.1
        r = (np.abs(c) ** n + np.abs(s) ** n) ** (-1 / n)
        return np.stack([(hw(y) + o) * r * c, np.broadcast_to(y, np.shape(p)), zs + (zt(y) + o - zs) * r * s], -1)
    H = Chart(hood)
    lid = 0.60
    yy = np.linspace(-2.745, -1.46, 9 if FINE[0] else 3)
    panel(a, H, [(-lid, yy[0]), (lid, yy[0]), (lid, yy[-1]), (-lid, yy[-1])], step=.20, occ=.15, mid=True, k=1.0)
    for g in (1, -1):
        panel(a, H, [(g * lid, yy[0]), (g * 1, yy[0]), (g * 1, yy[-1]), (g * lid, yy[-1])], step=.20, occ=.35, mid=True)
        for i in range(6):                                                                       # 侧面百叶
            y = -2.34 + i * .115
            rib(a, H, [(g * .735, y), (g * .90, y)][::g], .034, .016, "paint", WHITE, step=.1, top=.25)
        rib(a, H, np.array([(g * lid, y) for y in yy])[::g], .012, .006, "chrome", CHROME, step=.3)
        hard(a, *sorted((g * .60, g * .69)), -1.62, -1.56, 1.02, 1.05, r=.008, mat="chrome", col=CHROME)
    rib(a, H, [(0, y) for y in yy[::-1]], .022, .010, "chrome", CHROME, step=.3)
    turned(a, [(.0, -.20), (.010, -.12), (.020, .0), (.014, .05), (0, .07)], 8, (0, -2.66, 1.362), (0, -1, .08), "chrome", CHROME, occ=.1)
    # 前脸：散热器罩、竖条格栅
    q = np.linspace(-1, 1, 21 if FINE[0] else 9)
    edge = hood(q, -2.745)[:, [0, 2]]
    lo = [(.36, .62), (.30, .56), (-.30, .56), (-.36, .62)]
    F0 = np.vstack([edge[::-1] if edge[0, 0] > edge[-1, 0] else edge, lo])
    FC = Chart(lambda p, z: np.stack([p, -2.80 + .10 * (np.asarray(p) / .40) ** 2 + .05 * np.clip((np.asarray(z) - .95) / .38, 0, 1.2) ** 3, np.broadcast_to(z, np.shape(p))], -1))
    F0 = F0 if area(F0) > 0 else F0[::-1]
    gr = rpoly([(-.255, .66), (.255, .66), (.285, 1.05), (.235, 1.225), (-.235, 1.225), (-.285, 1.05)], [.05, .05, .10, .10, .10, .10], 3)
    L = dens(F0, .15)[0]
    panel(a, FC, L, [gr], step=.15, lip=False)
    strip(a, FC, L, [(.0, 0), (-.012, -.010), (-.014, -.10)], "paint", WHITE, occ=.3, mid=False)
    grille(a, FC, gr, depth=.07, vert=13, bar=(.018, .014), col=("chrome", CHROME), rim=("chrome", CHROME), inset_=-.004, back="#2A2D2F")
    rib(a, FC, [(-.27, .94), (.27, .94)], .024, .020, "chrome", CHROME)
    turned(a, [(.040, -.01), (.040, .012), (.028, .020), (0, .022)], 12, FC.P(A2(0.), A2(1.262), .0)[0], (0, -1, .2), "chrome", GOLD, occ=.1)
    # 翼子板：皇冠线扫过轮子，外沿往下卷
    cy, cz = fr_
    R0 = .615
    Q = [(cy + R0 * cos(math.radians(q)) * (1.10 if q > 90 else 1.0), cz + R0 * sin(math.radians(q))) for q in range(192, 44, -12)] + [(-1.50, .735), (-1.34, .59), (-1.16, .50), (-1.00, .475)]
    Q = np.array(Q)
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s_ /= s_[-1]
    fy, fz = Line(np.stack([s_, Q[:, 0]], 1), .06), Line(np.stack([s_, Q[:, 1]], 1), .06)
    fin = Line([(0, .46), (.25, .40), (.60, .50), (.85, .72), (1, .90)], .1)
    fout = Line([(0, .88), (.10, .97), (.30, 1.015), (1, 1.025)], .1)

    def fender(g, off=0.0):
        def fn(u, v):
            u, v = np.asarray(u, float), np.asarray(v, float)
            y, z, dy, dz = fy(u), fz(u), fy(u + .01) - fy(u - .01), fz(u + .01) - fz(u - .01)
            l = np.hypot(dy, dz)
            n = np.stack([-dz / l, dy / l])                                                        # 皇冠线的外法线（朝上）
            D = (.185 - .10 * np.clip((u - .62) / .3, 0, 1)) * (1 - np.clip(1 - np.abs(v) ** 2.7, 0, 1) ** (1 / 2.7)) - .028 * np.clip(.25 - v, 0, 1) * 4
            x = fin(u) + (fout(u) - fin(u)) * v ** .92
            return np.stack([g * (x - off), y - n[0] * (D + off), z - n[1] * (D + off)], -1)
        return fn
    for g in (1, -1):
        sheetp(a, fender(g), 19, 7, "paint", WHITE, flip=g > 0, mid=True, occ=.30)
        sheetp(a, fender(g, .014), 11, 4, "trim", "#4A4B4B", flip=g < 0, occ=.7)
        C = Chart(fender(g))
        sheetp(a, lambda u, v, C=C, g=g: (1 - v)[..., None] * C.fn(.02 + .60 * u, 0 * u) + v[..., None] * np.stack([g * hw(np.maximum(C.fn(.02 + .60 * u, 0 * u)[..., 1], -2.74)) * .99, np.maximum(C.fn(.02 + .60 * u, 0 * u)[..., 1], -2.74), np.minimum(.80, .55 + 1.6 * u)], -1), 9, 1, "paint", WHITE, flip=g > 0, mid=True, occ=.5)   # 翼子板与引擎盖之间的内板
        t = np.linspace(.01, .99, 17)
        E = C.fn(t, np.full(17, .999))
        tube(a, E, .011, "paint", WHITE, 4)                                                       # 卷边
        # 踏板
        hard(a, *sorted((g * .92, g * 1.03)), -1.04, (-.98 if g > 0 else 1.50), .425, .480, r=.012, mat="trim", col="#3E4245", mid=g < 0)
        if g > 0:
            hard(a, .92, 1.03, -.22, 1.50, .425, .480, r=.012, mat="trim", col="#3E4245", mid=True)
        # 圆大灯：独立的灯桶
        o = A3(g * .565, -2.63, 1.105)
        turned(a, [(0, -.24), (.06, -.22), (.118, -.12), (.140, .01)], 14, o, (0, -1, 0), "paint", WHITE, occ=.2, mid=True)
        turned(a, [(.140, .0), (.150, .016), (.126, .040), (.122, .024)], 14, o, (0, -1, 0), "chrome", CHROME, occ=.1)
        turned(a, [(.122, .026), (.085, -.034), (0, -.060)], 12, o, (0, -1, 0), "chrome", CHROME, occ=.15)
        turned(a, [(.022, -.05), (.024, -.012), (0, .0)], 6, o, (0, -1, 0), "trim", "#F7EBC4", occ=.1)
        turned(a, [(.125, .028), (.080, .055), (0, .066)], 14, o, (0, -1, 0), "lampF", WHITE, occ=.05, mid=True)
        tube(a, [o + A3(0, .06, -.10), o + A3(-g * .02, .10, -.22)], .035, "paint", WHITE, 7)
        o = A3(g * .80, -2.36, 1.030)                                                             # 翼子板上的小转向灯
        turned(a, [(.030, -.055), (.036, -.01), (.032, .02)], 9, o, (0, -1, 0), "chrome", CHROME, occ=.15)
        turned(a, [(.032, .018), (.022, .042), (0, .050)], 9, o, (0, -1, 0), "trim", "#E39A45", occ=.1)
        o = A3(g * .30, -2.885, .70)                                                              # 雾灯
        turned(a, [(0, -.07), (.048, -.045), (.064, .012), (.054, .018)], 10, o, (0, -1, 0), "chrome", CHROME, occ=.2)
        turned(a, [(.055, .012), (.036, .026), (0, .032)], 10, o, (0, -1, 0), "trim", "#F2D27A", occ=.05)
    plate(a, (0, -2.932, .505), kind="plateG")
    for i, (x, p1, L_) in enumerate(((-.62, (-.36, 1.74), .46), (.18, (.42, 1.74), .46))):
        wiper(a, S, (ux(x, 1.50), 1.497), (ux(*p1), p1[1]), L_, .25)
    # 车里
    zf = .86
    hol = [*ws, *cor, rw, *rc] + [fu(S, pane(*q), g) for q in ry for g in (1, -1)] + [fu(S, dw, -1), fu(S, fdoor, 1)]
    lining(a, S, .50, hol, "#B98A5C", y=.54, step=.8)
    if FINE[0]:
        F = Chart(lambda p, q: np.stack([p, q, np.full(np.shape(p), zf)], -1))
        for x0, x1, y0, y1 in ((-.93, -.32, -1.17, 3.55), (-.32, .32, -1.38, 3.90), (.32, .96, -.18, 3.55)):    # 木地板，三条，木纹顺着车走
            pic(a, "wood", ((x0 + x1) / 2, (y0 + y1) / 2 - (y1 - y0) / 4, zf), (0, 1, 0), (-1, 0, 0), (y1 - y0) / 2, x1 - x0, occ=.4)
            pic(a, "wood", ((x0 + x1) / 2, (y0 + y1) / 2 + (y1 - y0) / 4, zf), (0, 1, 0), (-1, 0, 0), (y1 - y0) / 2, x1 - x0, occ=.4)
        pic(a, "wood", (.62, -1.07, zf), (1, 0, 0), (0, 1, 0), .60, .20, occ=.4)
        pic(a, "wood", (.66, -.60, .56), (0, 1, 0), (-1, 0, 0), .74, .70, occ=.4)                  # 踏步
        pic(a, "wood", (.49, -.60, .71), (0, 1, 0), (-1, 0, 0), .74, .34, occ=.4)
        for x, a0, a1 in ((.66, .56, .71), (.32, .71, zf)):
            a.put(T.box(x - .01, x, -.97, -.23, a0, a1, "btfkl"), "inner", "#8A5F3C", occ=.4)
            a.put(T.box(x - .012, x + .02, -.97, -.23, a1 - .010, a1 + .004, "b"), "chrome", GOLD, occ=.1)
        for y, s in ((-.97, "k"), (-.23, "f")):
            a.put(T.box(.32, .98, y - .004, y + .004, .50, zf, "tblr" + dict(k="f", f="k")[s]), "inner", "#A9774A", occ=.4)
    wall(a, S, -1.36, .50, 1.50, 1, .05, "#A9774A")
    dash(a, S, -.90, .90, -1.10, 1.485, -1.38, -.56, "#B0432F", "#7E3328", h=.40, gauge=(.34, .135), vents=False, glove=False, stack=False, wood="#C08F5C", hump=.045)
    for i in range(4):
        turned(a, [(.014, 0), (.016, .012), (0, .020)], 8, (-.18 + .085 * i, -1.078, 1.40), (0, 1, 0), "chrome", CHROME)
    turned(a, [(.075, 0), (.072, .022), (.060, .024)], 14, (.30, -1.080, 1.40), (0, 1, 0), "chrome", GOLD, occ=.1)
    pic(a, "dial", (.30, -1.062, 1.40), (-1, 0, 0), (0, 0, 1), .10, .10)
    lever(a, -.18, -.98, zf, .56, (.10, .0), knob="#F1E7CC", r=.026)
    pedals(a, -.56, -1.14, zf, 3)
    seat(a, -.56, -.60, 1.31, .50, "#8A3B33", WHITE, legs=zf, hb=.50, head=False, cell2="floral")
    for x, y0 in ((-.24, -.30), (.28, -.16)):
        hard(a, *((-.95, x) if x < 0 else (x, .95)), y0 - .015, y0 + .015, zf, 1.62, r=.008, mat="inner", col=WHITE, cell="wood")
        pole(a, x, y0, zf, 2.60, GOLD, .015)
    tube(a, [(-.24, -.30, 1.95), (-.95, -.30, 1.95)], .013, "trim", GOLD, 5)
    hard(a, .10, .30, -1.02, -.80, zf, 1.60, r=.015, mat="inner", col=WHITE, cell="wood")                  # 木头投币箱
    hard(a, .09, .31, -1.03, -.79, 1.60, 1.64, r=.008, mat="chrome", col=GOLD)
    for i, y in enumerate((.18, .94, 1.70, 2.46)):
        busseat(a, -.60, y, zf + .46, .74, cell="floral", frame=GOLD, floor_=zf, grip=GOLD, wood=True)
        busseat(a, .66, y + .10, zf + .46, .60, cell="floral", frame=GOLD, floor_=zf, grip=None, wood=True)
    if FINE[0]:
        soft(a, -.86, .86, 3.12, 3.62, zf + .33, zf + .47, r=.035, puff=.012, col=WHITE, cell="floral")
        soft(a, -.86, .86, 3.54, 3.66, zf + .42, zf + .94, r=.035, col=WHITE, cell="floral")
        hard(a, -.86, .86, 3.16, 3.70, zf, zf + .33, r=0, mat="inner", col=WHITE, cell="wood")
        for y in np.linspace(-.55, 3.1, 6):                                                      # 顶棚木肋、小吊灯
            x = np.linspace(-.80, .80, 7)
            V = np.array([(q, y + s * .022, ztop(q, y) - .062 - .012 * (s == 0)) for q in x for s in (-1, 1)])
            a.put(K.Piece(V, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2)[::-1] for i in range(6)]), "inner", "#A9774A", occ=.2)
        for y in (.2, 1.5, 2.8):
            turned(a, [(.07, 0), (.075, .010), (.055, .045), (0, .062)], 10, (0, y, ztop(0, y) - .060), (0, 0, -1), "lampF", WHITE, occ=.1)
        for x in (-.36, .36):
            tube(a, [(x, -.2, 2.40), (x, 3.2, 2.40)], .012, "trim", GOLD, 5)
            for y in (.3, 1.1, 1.9, 2.7):
                a.put(T.box(x - .009, x + .009, y - .012, y + .012, 2.26, 2.39, "tb"), "inner", "#7A4A30", occ=.1)
                a.put(ring3(.042, .009, 8, 3).turn(0, pi / 2, pi / 2).move(x, y, 2.22), "trim", CREAM, smooth=True, occ=.1)
    cabin_mirror(a, -1.16, 2.10, w=.30)
    under(a, .90, -1.40, 3.90, .46, [(-2.1, .40, .72), (2.1, .40, .80)], pipe=-.5, S=S)
    for g in (-1, 1):
        hard(a, g * .34 - .04, g * .34 + .04, -2.85, -1.3, .44, .56, r=0, mat="metal", col="#4A4D4F")
    hard(a, -.36, .36, -2.60, -1.40, .50, .78, r=0, mat="metal", col="#3E4143", skip="k")
    out = dict(hinge=(float(S.xs(-.93, 1.2)) - .035, -.93, .53), open=1.48, steer=((-.56, -.945, 1.565), 55, .215), sw=dict(spokes=4, kind="retro", col="#5A3B2A", hub=.055), seats=[(-.56, -.60, 1.31), (.66, .28, zf + .46)], lampF=(.565, 1.105, -2.70), lampR=(.62, .76), wheel=(.40, .20, "retro", "#B0432F"), wy=(-2.1, 2.1), track=1.62, rim=.58,
               doorat=(1.45, -.60), col=[(-1.03, 1.03, -1.45, 4.05, .35, 2.70), (-.95, .95, -2.92, -1.45, .35, 1.40)])
    if t2 is not a:
        out["door2"] = (t2, (float(S.xs(-.265, 1.2)) - .035, -.265, .53), -1.48)
    return out


# ============================================================================ 高顶出租车
def Taxi(a, d):
    """4.40 × 1.695 × 1.75，轴距 2.75：高顶出租车，深靛蓝，翼子板镜、车顶灯牌、后滑门、白蕾丝椅套、计价器。"""
    zb = 1.0
    L = Skin(shoulder([(.20, .775), (.30, .815), (.45, .838), (.62, .8475), (.72, .843), (1.0, .836)], zb, .055),
             [(.20, -2.110), (.30, -2.160), (.42, -2.175), (.55, -2.172), (.60, -2.152), (.80, -2.110)], [(.20, 2.16), (.32, 2.218), (.50, 2.225), (.56, 2.207), (1.0, 2.190)],
             cf=.52, cr=.30, nf=2.7, nr=3.2, bow=.0, cap=Cap([(-2.15, .800), (-1.9, .872), (-1.5, .950), (-1.15, 1.002), (-.955, 1.036), (0, 1.045)], .035, .75), rad=.055)
    G = Skin([(1.0, .781), (1.05, .771), (1.60, .672), (1.72, .642)], [(1.0, -1.13), (1.62, -.50), (1.72, -.40)], [(1.0, 2.190), (1.12, 2.172), (1.62, 2.030), (1.72, 1.995)],
             cf=[(1.0, .165), (1.15, .27), (1.7, .27)], cr=.30, nf=2.7, nr=3.2, bow=.0, cap=Cap([(-.5, 1.700), (0, 1.742), (.8, 1.750), (1.6, 1.722), (2.0, 1.690)], .030, .62), rad=.075, zref=1.2)
    S, ar = duo(L, G, zb), [(-1.375, .30, .358), (1.375, .30, .358)]
    yf, ux, ug = G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.955
    seamF = [onarc(ar[0], 40), (yd, .62), (yd, .85), (yd, zb), (float(yf(1.10)) + .16, 1.10), (float(yf(1.60)) + .115, 1.60)]
    seamR = [onarc(ar[1], 42), (1.70, .60), (1.955, .64), (1.955, 1.0), (1.90, 1.40), (1.85, 1.65)]
    ws = rpoly(sym(G, [("x", 0, 1.035), ("y", float(yf(1.06)) + .075, 1.06), ("y", float(yf(1.60)) + .055, 1.60), ("x", 0, 1.645)]), [0, .06, .06, 0, .06, .06], 3)
    hl = two(L, [("x", .47, .615), ("x", .66, .625), ("y", -1.93, .66), ("y", -1.80, .775), ("x", .62, .770), ("x", .485, .735)], [.03, .05, .03, .02, .06, .04])
    gr = rpoly(sym(L, [("x", 0, .600), ("x", .40, .605), ("x", .425, .715), ("x", 0, .725)]), .02)
    low = rpoly(sym(L, [("x", 0, .25), ("x", .46, .25), ("x", .50, .37), ("x", 0, .37)]), .02)
    fog = two(L, [("x", .58, .28), ("x", .69, .28), ("x", .69, .38), ("x", .58, .38)], .04)
    fdoor = rpoly([(-.91, .30), (.105, .30), (.105, 1.605), (-.36, 1.605), (-.875, 1.075), (-.925, 1.0), (-.925, .60)], [.05, .05, .07, .10, .05, .04, .10], 3)
    fw = rpoly([(-.80, 1.045), (.035, 1.045), (.035, 1.555), (-.345, 1.555), (-.785, 1.115)], [.03, .04, .06, .09, .04], 3)
    rd = rpoly([(.135, .30), (.985, .30), *arcp(1.375, .30, .395, 172, 118, 4), (1.20, .75), (1.20, 1.605), (.135, 1.605)], [.05, .02, 0, 0, 0, 0, .02, .04, .08, .07], 3)
    rwn = rpoly([(.205, 1.045), (1.125, 1.045), (1.125, 1.555), (.205, 1.555)], [.04, .05, .07, .06], 3)
    qw = rpoly([(1.27, 1.045), (1.79, 1.045), (1.70, 1.545), (1.27, 1.555)], [.04, .06, .10, .05], 3)
    gate = rpoly(sym(S, [("x", 0, .58), ("x", .62, .58), ("x", .64, 1.0), ("x", .565, 1.60), ("x", 0, 1.645)], True), [0, .06, .06, .10, 0, .10, .06, .06], 3)
    bw = rpoly(sym(S, [("x", 0, 1.09), ("x", .575, 1.09), ("x", .515, 1.53), ("x", 0, 1.555)], True), [0, .06, .08, 0, .08, .06], 3)
    tl = two(S, [("x", .665, .74), ("y", 2.00, .74), ("y", 1.985, 1.03), ("x", .655, 1.03)], .025, True)
    nose(a, S, .20, .565, ar[0], yd, seamF, ws, hb=[low, *fog], hf=[*hl, gr], rows=(.60,), step=.18)
    van(a, S, .20, .565, .565, ar, seamF, seamR, hb=((), [gate, *tl]), hs={g: [fk(fdoor, g), fk(rd, g), fk(qw, g)] for g in (1, -1)}, rows=(.60, .93), xi=.50, nose=False, step=.18)
    window(a, G, ws)
    for h, g in zip(hl, (1, -1)):
        lamp(a, L, h, [(g * ux(.565, .69), .692, .055), (g * ux(.665, .71), .708, .040)], rim=("chrome", CHROME))
    grille(a, L, gr, 4, .05, bar=(.016, .010), col=("chrome", CHROME), rim=("chrome", CHROME))
    grille(a, L, low, 3, .05)
    for h, g in zip(fog, (1, -1)):
        lamp(a, L, h, [(g * ux(.635, .33), .33, .038)], depth=.05)
        # 翼子板后视镜：日本出租车的老样子
        o = L.P(A2(g * float(L.us(-1.62, .85))), A2(float(L.edge(float(L.us(-1.62, .85)))) + .05))[0]
        tube(a, [o + A3(-g * .02, .04, -.01), o + A3(g * .01, 0, .09), o + A3(g * .03, -.02, .16)], .011, "trim", BLACK, 6)
        mirror(a, o + A3(g * .04, -.03, .215), g, .15, .105, .085, arm=((-g * .01, .01, -.055), (0, 0, -.03)), yaw=.20)
    wiper(a, G, (ug(-.50, 1.03), 1.030), (ug(-.22, 1.13), 1.130), .60, .10)
    wiper(a, G, (ug(.14, 1.03), 1.030), (ug(.40, 1.13), 1.122), .48, .05)
    plate(a, (0, float(L.f(.46)) - .014, .465), kind="plateG")
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, fdoor, fw, -.03, .885, g < 0, (-.91, .105, .30, 1.0), rows=(.60, .93), hkw=dict(col=("chrome", CHROME)))
        doorset(a, a, C, g, rd, rwn, .29 if g > 0 else 1.03, .885, crd=(.135, .98, .30, 1.0), cardkw=dict(crank=False, speaker=False), rows=(.60, .93), hkw=dict(col=("chrome", CHROME)))
        window(a, C, fk(qw, g))
        if g > 0:
            rib(a, C, fr([(1.21, .955), (1.92, .955)], g), .022, .004, col="#7C8183")                   # 左后滑门导轨
        for y0, y1, t_ in ((-.90, .09, t), (.15, .98, a)):
            rib(t_, C, fr([(y0, .455), (y1, .455)], g), .040, .009, "trim", "#3E4245")
        rib(a, C, fr([(1.23, 1.022), (1.80, 1.022)], g), .012, .006, "chrome", CHROME)
        rib(t, C, fr([(-.86, 1.022), (.09, 1.022)], g), .012, .006, "chrome", CHROME)
        rib(a, C, fr([(.15, 1.022), (1.18, 1.022)], g), .012, .006, "chrome", CHROME)
    panel(a, S, gate, [bw], step=.18, rows=(.93,))
    window(a, S, bw)
    for h in tl:
        c, lo, hi = h[:, 0].mean(), h[:, 0].min(), h[:, 0].max()
        Lp = [(c + (x - c) * .78, z) for x, z in ((lo, .90), (hi, .90), (hi, .955), (lo, .955))]
        tail(a, S, h, [(rpoly(Lp, .008), "#E39A45"), (rpoly([(x, z - .075) for x, z in Lp], .008), "#EFECE2")])
    plate(a, (0, float(S.r(.80)) + .014, .80), True, "plateG")
    hard(a, -.24, .24, float(S.r(.91)) - .01, float(S.r(.91)) + .022, .895, .925, r=.006, mat="chrome", col=CHROME)
    wiper(a, S, (S.U + .02, 1.075), (S.U - .17, 1.145), .36, .06)
    roof(a, S)
    gutter(a, G, -.38, 1.80, .012, .004)
    soft(a, -.27, .27, .02, .20, 1.735, 1.905, r=.03, mat="trim", col="#F3ECD6", mid=True, skip="z-")        # 车顶灯牌
    for y, s in ((.0185, -1), (.2015, 1)):
        pic(a, "kusha", (0, y, 1.832), (-s, 0, 0), (0, 0, 1), .44, .125)
    hard(a, -.30, .30, .00, .22, 1.735, 1.760, r=0, col=BLACK)
    # 车里
    z = .27
    cabin(a, S, z, -1.0, 2.12, [ws, bw] + [fu(S.up, w, g) for g in (1, -1) for w in (rwn, qw)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#D5D1C6", "#8D8F8A", y=.12)
    floor(a, S, z, -1.05, 2.05, col="#5F605C")
    wall(a, S, -1.03, .25, 1.0, 1, .04, "#4E5254")
    wall(a, S, 1.52, z, 1.0, -1, .05, "#7E7F79")
    floor(a, S, .985, 1.50, 2.14, .05, "#6B6E6C", "tweed")
    dash(a, S, -.74, .74, -.655, .985, -1.02, -.37, "#696C6D", "#4B5053", h=.42)
    hard(a, -.10, .10, -.72, -.62, 1.0, 1.075, r=.008, mat="inner", col="#33373A")                            # 计价器
    pic(a, "meter", (0, -.6185, 1.0375), (-1, 0, 0), (0, 0, 1), .185, .066)
    hard(a, .20, .46, -.86, -.83, 1.0, 1.085, r=.006, mat="inner", col="#33373A")
    pic(a, "kusha", (.33, -.8615, 1.043), (1, 0, 0), (0, 0, 1), .22, .070)
    lever(a, -.08, -.60, .72, .13, (.08, .0))
    hard(a, -.10, .08, -.70, .10, z, .60, r=.03, mat="inner", col="#55585A")
    pedals(a, -.37, -.74, z)
    for x in (-.37, .37):
        seat(a, x, -.03, .60, .48, "#4C5157", legs=z, hb=.58)
        with a.at((x, .055, .57), R=K.rot(-math.radians(12), 0, 0)):                             # 白蕾丝椅套
            soft(a, -.252, .252, -.032, .138, .27, .592, r=.040, col=WHITE, cell="lace", skip="z-")
            soft(a, -.135, .135, .005, .115, .665, .782, r=.035, col=WHITE, cell="lace", skip="z-")
        visor(a, x, -.40, 1.615)
    bench(a, -.62, .62, .98, .62, "#4C5157", legs=z, heads=(-.32, .32), hb=.56)
    for x in (-.31, .31):
        with a.at((x, 1.065, .59), R=K.rot(-math.radians(14), 0, 0)):
            soft(a, -.295, .295, -.016, .118, .26, .572, r=.035, col=WHITE, cell="lace", skip="z-")
    cabin_mirror(a, -.44, 1.55, w=.25)
    under(a, .72, -2.08, 2.14, .25, [(-1.375, .30, .60), (1.375, .30, .60)], S=S)
    return dict(hinge=(-float(S.xs(-.90, .8)) + .035, -.90, .30), open=1.15, steer=((-.37, -.425, .915), 28, .185), seats=[(-.37, -.03, .60), (.37, -.03, .60), (-.32, .98, .62)], lampF=(.585, .70), lampR=(.72, .88), wheel=(.30, .175, "cap", SILVER), wy=(-1.375, 1.375), track=1.47,
                col=[(-.83, .83, -2.16, 2.21, .12, 1.0), (-.70, .70, -.95, 2.10, 1.0, 1.75)])


# ============================================================================ 混动掀背车
def Hatch(a, d):
    """4.57 × 1.76 × 1.47，轴距 2.70：流线型掀背，低鼻子、长斜尾。"""
    zb = .965
    L = Skin(shoulder([(.18, .775), (.27, .835), (.42, .868), (.60, .880), (.70, .872), (.965, .864)], zb, .060),
             [(.18, -2.130), (.27, -2.215), (.37, -2.250), (.48, -2.245), (.56, -2.215), (.72, -2.110)], [(.18, 2.21), (.30, 2.300), (.46, 2.320), (.56, 2.305), (.90, 2.280), (.965, 2.255)],
             cf=.78, cr=.44, nf=2.25, nr=2.6, bow=.0, cap=Cap([(-2.2, .690), (-1.9, .788), (-1.5, .876), (-1.15, .950), (-.885, 1.008), (0, 1.015)], .040, .78), rad=.060)
    G = Skin([(.965, .804), (1.02, .791), (1.34, .668), (1.43, .625)], [(.965, -1.12), (1.36, -.33), (1.43, -.17)], [(.965, 2.255), (1.02, 2.215), (1.075, 1.99), (1.35, 1.14), (1.43, .87)],
             cf=[(.97, .21), (1.10, .31), (1.35, .30)], cr=[(.965, .44), (1.10, .40), (1.35, .32)], nf=2.25, nr=2.6, bow=.0, cap=Cap([(-.4, 1.372), (0, 1.437), (.4, 1.470), (.8, 1.462), (1.3, 1.430)], .034, .60), rad=.065, zref=1.12)
    S, ar = duo(L, G, zb), [(-1.35, .317, .368), (1.35, .317, .368)]
    yf, ux, ug = G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.885
    seamF = [onarc(ar[0], 38), (yd, .62), (yd, .85), (yd, zb), (float(yf(1.05)) + .20, 1.05), (float(yf(1.30)) + .155, 1.30), (-.135, 1.375)]
    seamR = [onarc(ar[1], 46), (1.70, .70), (1.925, .76), (1.925, .93), (1.80, 1.045), (1.52, 1.12), (1.15, 1.24), (.96, 1.31), (.715, 1.41)]
    ws = rpoly(sym(G, [("x", 0, 1.0), ("y", float(yf(1.01)) + .095, 1.01), ("y", float(yf(1.30)) + .080, 1.30), ("x", 0, 1.355)]), [0, .06, .05, 0, .05, .06], 3)
    hl = two(L, [("x", .50, .560), ("x", .66, .575), ("y", -1.76, .655), ("y", -1.60, .770), ("y", -1.74, .745), ("x", .55, .650)], [.03, .04, .04, .01, .05, .04])
    gr = rpoly(sym(L, [("x", 0, .555), ("x", .42, .560), ("x", .46, .600), ("x", 0, .605)]), .012)
    low = rpoly(sym(L, [("x", 0, .23), ("x", .60, .24), ("x", .50, .40), ("x", 0, .42)]), [0, .03, .04, 0, .04, .03])
    fog = two(L, [("x", .655, .275), ("x", .755, .290), ("x", .755, .385), ("x", .60, .385)], .025)
    fdoor = rpoly([(-.83, .27), (.12, .27), (.12, 1.325), (-.33, 1.300), (-.80, 1.015), (-.850, .945), (-.850, .58)], [.05, .05, .05, .12, .05, .04, .10], 3)
    fw = rpoly([(-.70, 1.000), (.06, 1.000), (.06, 1.285), (-.30, 1.265), (-.68, 1.030)], [.02, .03, .04, .10, .02], 3)
    rd = rpoly([(.15, .27), (.955, .27), *arcp(1.35, .317, .405, 172, 112, 4), (1.225, .76), (1.225, 1.02), (.98, 1.235), (.60, 1.310), (.15, 1.325)], [.05, .02, 0, 0, 0, 0, .02, .05, .06, .12, .10, .05], 3)
    rwn = rpoly([(.21, 1.000), (1.12, 1.000), (.945, 1.180), (.58, 1.260), (.21, 1.285)], [.03, .04, .08, .10, .04], 3)
    qw = rpoly([(1.235, 1.010), (1.60, 1.030), (1.32, 1.125), (1.10, 1.170)], [.03, .02, .05, .03], 3)
    gate = rpoly(sym(S, [("x", 0, .66), ("x", .60, .67), ("x", .66, .96), ("x", .66, 1.045), ("x", .56, 1.29), ("x", 0, 1.355)], True), [0, .06, .06, .08, .08, 0, .08, .08, .06, .06], 3)
    bw = rpoly(sym(S, [("x", 0, 1.085), ("x", .58, 1.075), ("x", .50, 1.275), ("x", 0, 1.335)], True), [0, .05, .07, 0, .07, .05], 3)
    tl = two(S, [("x", .665, .74), ("y", 2.03, .76), ("y", 1.95, .945), ("y", 2.03, .97), ("x", .675, .945)], [.03, .04, .03, .03, .03], True)
    nose(a, S, .18, .515, ar[0], yd, seamF, ws, hb=[low, *fog], hf=[*hl, gr], rows=(.62,), step=.18, lid=(.10, .035, .05))
    van(a, S, .18, .515, .56, ar, seamF, seamR, hb=((), [gate, *tl]), hs={g: [fk(fdoor, g), fk(rd, g), fk(qw, g)] for g in (1, -1)}, rows=(.62, .90), xi=.52, nose=False, step=.18)
    window(a, G, ws, h=.003, seal=.012)
    for h, g in zip(hl, (1, -1)):
        lamp(a, L, h, [(g * ux(.60, .61), .612, .048), (g * ux(.70, .64), .645, .042)], rim=("trim", "#5B6063"), bezel=.007)
    grille(a, L, gr, 1, .04, col=("chrome", CHROME), rim=("chrome", CHROME))
    grille(a, L, low, 5, .07, bar=(.022, .010))
    for h, g in zip(fog, (1, -1)):
        lamp(a, L, h, [(g * ux(.695, .335), .338, .034)], depth=.05)
    wiper(a, G, (ug(-.52, .985), .990), (ug(-.22, 1.065), 1.062), .62, .08)
    wiper(a, G, (ug(.16, .985), .990), (ug(.42, 1.065), 1.055), .46, .03)
    plate(a, (0, float(L.f(.455)) - .012, .462), kind="plateW")
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        sk = dict(winkw=dict(seal=.018, h=.003), rows=(.62, .90))
        doorset(a, t, C, g, fdoor, fw, -.03, .855, g < 0, (-.83, .12, .27, .965), **sk, hkw=dict(col=("paint", WHITE)))
        doorset(a, a, C, g, rd, rwn, .99, .855, crd=(.15, .94, .27, .965), cardkw=dict(crank=False, speaker=False), **sk, hkw=dict(col=("paint", WHITE)))
        window(a, C, fk(qw, g), h=.003)
        for t_, P in ((t, [(-.80, .705), (.10, .745)]), (a, [(.17, .748), (1.20, .795)])):               # 腰上一道斜棱
            rib(t_, C, fr(P, g), .030, .008, "paint", WHITE, top=.15)
        rib(a, C, fr([(-.78, .245), (.90, .245)], g), .050, .012, "trim", "#3E4245")
        m = fo(C, g, -.66, 1.03)
        mirror(t, m + A3(g * .135, -.02, .010), g, .185, .125, .11, arm=((-g * .13, .02, -.02), (-g * .05, .01, -.03)), yaw=.22)
    panel(a, S, gate, [bw], step=.18, rows=(.90, 1.04))
    window(a, S, bw, h=.003)
    rib(a, S, np.stack([np.linspace(S.U - .62, S.U + .62, 11), np.full(11, 1.020)], 1), .070, .030, "paint", WHITE, step=.2, top=.35)   # 尾翼唇
    hard(a, -.14, .14, float(S.r(1.045)) - .035, float(S.r(1.045)) + .012, 1.030, 1.048, r=.004, mat="lampR", col=WHITE)
    for h in tl:
        c, lo, hi = h[:, 0].mean(), h[:, 0].min(), h[:, 0].max()
        Lp = [(c + (x - c) * .55, z) for x, z in ((lo, .855), (hi, .855), (hi, .895), (lo, .895))]
        tail(a, S, h, [(rpoly(Lp, .008), "#EFECE2"), (rpoly([(x, z - .055) for x, z in Lp], .008), "#E39A45")])
    plate(a, (0, float(S.r(.80)) + .014, .805), True, "plateW")
    hard(a, -.30, .30, float(S.r(.91)) - .01, float(S.r(.91)) + .018, .900, .922, r=.005, mat="chrome", col=CHROME)
    panel(a, S, rpoly(sym(S, [("x", 0, .22), ("x", .58, .22), ("x", .62, .40), ("x", 0, .42)], True), .03), mat="trim", col="#3E4245", lip=False, off=.004, step=.3)
    roof(a, S)
    turned(a, [(.030, 0), (.026, .010), (.010, .075), (0, .08)], 7, (0, 1.00, 1.415), (0, .55, 1), "paint", WHITE, sq=2.4)                 # 鳍形天线
    z = .20
    cabin(a, S, z, -.98, 2.15, [ws, bw] + [fu(S.up, w, g) for g in (1, -1) for w in (rwn, qw)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#CFCBC1", "#7C8083", y=.135)
    floor(a, S, z, -1.0, 2.1, col="#4F5254")
    wall(a, S, -.98, .18, .96, 1, .04, "#43474A")
    wall(a, S, 1.50, z, .95, -1, .05, "#6E716F")
    floor(a, S, .945, 1.48, 2.20, .05, "#5F6365", "tweed")
    dash(a, S, -.78, .78, -.60, .945, -1.0, -.38, "#6C7072", "#474C4F", h=.44, accent="#3A3F42")
    hard(a, -.12, .10, -.66, .16, z, .52, r=.035, mat="inner", col="#5B5F61")
    hard(a, -.09, .07, -.10, .22, .52, .60, r=.025, mat="inner", col="#474C4F")
    lever(a, -.01, -.42, .53, .09, (.03, .0), r=.022)
    pedals(a, -.38, -.70, z)
    for x in (-.38, .38):
        seat(a, x, .0, .505, .49, "#5A6066", "#848A8C", legs=z, hb=.56, rake=17, bolster=.022)
        visor(a, x, -.20, 1.335, tilt=.10)
    bench(a, -.62, .62, .98, .50, "#5A6066", legs=z, heads=(-.32, .32), hb=.50, rake=20)
    cabin_mirror(a, -.36, 1.255, w=.23)
    under(a, .74, -2.14, 2.20, .215, [(-1.35, .317, .62), (1.35, .317, .62)], S=S)
    return dict(hinge=(-float(S.xs(-.83, .75)) + .035, -.825, .27), open=1.12, steer=((-.38, -.375, .850), 24, .180), sw=dict(pad="#5B6063"), seats=[(-.38, .0, .505), (.38, .0, .505), (-.32, .98, .50)], lampF=(.62, .62), lampR=(.74, .86), wheel=(.317, .195, "alloy5", SILVER), wy=(-1.35, 1.35), track=1.52,
                col=[(-.86, .86, -2.22, 2.31, .12, .97), (-.68, .68, -.75, 1.75, .97, 1.46)], rim=.66)


# ============================================================================ 八十年代小跑车
def Coupe(a, d):
    """4.2 × 1.625 × 1.335，轴距 2.40：方正的双门掀背跑车，翻盖大灯，上白下深两截色（下半身可染色）。"""
    zb, zs = .885, .520
    a.split = d.split = (zs, "trim", "#F1EEE4")
    L = Skin(shoulder([(.18, .742), (.26, .778), (.40, .792), (.50, .8125), (.56, .8125), (.62, .802), (.885, .794)], zb, .045),
             [(.18, -1.945), (.27, -2.005), (.38, -2.022), (.53, -2.020), (.57, -2.000), (.72, -1.965)], [(.18, 2.09), (.28, 2.165), (.52, 2.180), (.56, 2.162), (.885, 2.110)],
             cf=.30, cr=.26, nf=3.0, nr=3.2, bow=.012, cap=Cap([(-2.05, .722), (-1.6, .782), (-1.0, .850), (-.80, .880), (-.655, .905), (0, .915)], .020, .74, soft=.12), rad=.045)
    G = Skin([(.885, .749), (.92, .735), (1.22, .615), (1.30, .580)], [(.885, -.80), (1.23, -.27), (1.30, -.17)], [(.885, 2.110), (.925, 2.050), (.955, 1.80), (1.22, .93), (1.30, .68)],
             cf=[(.885, .14), (1.0, .22), (1.3, .22)], cr=.26, nf=3.0, nr=3.2, bow=.012, cap=Cap([(-.3, 1.270), (.05, 1.318), (.40, 1.335), (.75, 1.326), (1.1, 1.300)], .026, .56), rad=.055, zref=1.02, ymh=(L.ym, L.yh))
    S, ar = duo(L, G, zb), [(-1.20, .295, .345), (1.20, .295, .345)]
    yf, ux, ug = G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.655
    seamF = [onarc(ar[0], 38), (yd, .56), (yd, .75), (yd, zb), (float(yf(.96)) + .125, .96), (float(yf(1.18)) + .105, 1.18), (-.118, 1.255)]
    seamR = [onarc(ar[1], 50), (1.62, .60), (1.955, .62), (1.955, .86), (1.80, .945), (1.30, 1.085), (.96, 1.180), (.80, 1.235), (.550, 1.300)]
    ws = rpoly(sym(G, [("x", 0, .915), ("y", float(yf(.925)) + .055, .925), ("y", float(yf(1.20)) + .045, 1.20), ("x", 0, 1.240)]), [0, .05, .05, 0, .05, .05], 3)
    gr = rpoly(sym(L, [("x", 0, .555), ("x", .36, .555), ("x", .36, .625), ("x", 0, .625)]), .010)
    turn = two(L, [("x", .40, .555), ("x", .70, .555), ("x", .70, .625), ("x", .40, .625)], .012)
    low = rpoly(sym(L, [("x", 0, .25), ("x", .50, .25), ("x", .50, .34), ("x", 0, .34)]), .015)
    fog = two(L, [("x", .53, .25), ("x", .68, .25), ("x", .68, .33), ("x", .53, .33)], .015)
    fdoor = rpoly([(-.58, .245), (.60, .245), (.60, 1.205), (-.085, 1.190), (-.605, .925), (-.62, .865), (-.62, .50)], [.05, .05, .05, .09, .04, .03, .08], 3)
    fw = rpoly([(-.50, .910), (.545, .910), (.545, 1.170), (-.07, 1.155), (-.49, .945)], [.02, .03, .03, .08, .02], 3)
    qw = rpoly([(.665, .910), (1.40, .925), (1.12, 1.060), (.80, 1.150), (.665, 1.165)], [.03, .02, .06, .06, .03], 3)
    gate = rpoly(sym(S, [("x", 0, .935), ("x", .60, .930), ("x", .52, 1.205), ("x", 0, 1.255)], True), [0, .05, .08, 0, .08, .05], 3)
    bw = rpoly(sym(S, [("x", 0, .965), ("x", .54, .960), ("x", .47, 1.180), ("x", 0, 1.228)], True), [0, .04, .06, 0, .06, .04], 3)
    tl = two(S, [("x", .30, .60), ("x", .74, .60), ("x", .725, .775), ("x", .30, .775)], .018, True)
    bk = dict(bump=("trim", "#3B3F42"))
    nose(a, S, .18, .535, ar[0], yd, seamF, ws, hb=[low, *fog], hf=[gr, *turn], step=.18, lid=(.055, .045, .045), **bk)
    van(a, S, .18, .535, .535, ar, seamF, seamR, hb=((), [gate, *tl]), hs={g: [fk(fdoor, g), fk(qw, g)] for g in (1, -1)}, xi=.46, nose=False, step=.18, **bk)
    window(a, G, ws, seal=.014, chrome=.008)
    grille(a, L, gr, 4, .05, bar=(.008, .006), col=("trim", "#6B7072"))
    grille(a, L, low, 2, .05)
    for h, g in zip(turn, (1, -1)):
        tail(a, L, h, [(rpoly([(g * ux(.58, .59), .568), (g * ux(.69, .59), .568), (g * ux(.69, .59), .612), (g * ux(.58, .59), .612)], .006), "#EFECE2")], lift=.006, col="trim")
        panel(a, L, inset(dens(cw(h), .3)[0], .006), mat="trim", col="#E08E3C", off=.0095, lip=False, step=.3, occ=.1)
    for h, g in zip(fog, (1, -1)):
        lamp(a, L, h, [(g * ux(.605, .29), .29, .030)], depth=.05)
        # 翻盖大灯：掀起一点点的方盒，里面是方形灯碗
        x0, x1, y0, y1 = g * .40, g * .665, -1.905, -1.625
        z0 = float(L.cap.z(.53, y0)) - .012
        with a.at(((x0 + x1) / 2, y1, float(L.cap.z(.53, y1)) + .004), R=K.rot(-.42, 0, 0)):
            w = abs(x1 - x0) / 2
            soft(a, -w, w, y0 - y1, 0, -.110, .012, r=.018, mat="trim", col="#F1EEE4", mid=True)
            hard(a, -w + .022, w - .022, y0 - y1 - .006, y0 - y1 + .01, -.094, -.010, r=.006, col="#33373A")
            hard(a, -w + .034, w - .034, y0 - y1 - .010, y0 - y1 - .002, -.086, -.018, r=.008, mat="chrome", col=CHROME)
            turned(a, [(.022, .0), (.018, .010), (0, .014)], 8, (0, y0 - y1 - .008, -.052), (0, -1, 0), "trim", "#F7EBC4", occ=.1)
            hard(a, -w + .034, w - .034, y0 - y1 - .024, y0 - y1 - .016, -.086, -.018, r=.004, mat="lampF", col=WHITE, mid=True)
        H = [(x0, y0 - .01), (x1, y0 - .01), (x1, y1 + .012), (x0, y1 + .012)]
        strip(a, L.cap, dens(cw(H), .4)[0], [(.004, .0015), (-.004, .0015)], "trim", "#33373A", occ=.1)
    wiper(a, G, (ug(-.48, .905), .908), (ug(-.20, .985), .980), .50, .08)
    wiper(a, G, (ug(.12, .905), .908), (ug(.36, .985), .976), .44, .04)
    plate(a, (0, float(L.f(.43)) - .014, .435), kind="plateW")
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, fdoor, fw, .44, .795, g < 0, (-.58, .60, .245, .885), winkw=dict(seal=.016), hkw=dict(w=.12))
        window(a, C, fk(qw, g))
        for t_, P in ((a, [(-.79, .520), (yd + .01, .520)]), (t, [(-.61, .520), (.59, .520)]), (a, [(.62, .520), (.81, .520)]), (a, [(1.59, .520), (1.93, .520)])):
            rib(t_, C, fr(P, g), .034, .010, "trim", "#3B3F42")                                    # 黑色防擦条压在换色线上
        rib(a, C, fr([(-1.52, .520), (-1.78, .520)][::-1], g), .034, .010, "trim", "#3B3F42")
        s = fo(C, g, -1.68, .60)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .008)), -1.73, -1.62, .575, .610, r=.005, col="#E08E3C")
        m = fo(C, g, -.47, .94)
        mirror(t, m + A3(g * .125, -.03, .010), g, .165, .105, .11, arm=((-g * .12, .03, -.02), (-g * .05, .01, -.03)), col=("trim", BLACK), yaw=.15)
        for i in range(4):                                                                       # C 柱后的排气缝
            rib(a, C, fr([(1.50 + i * .035, .905), (1.46 + i * .035, .955)], g), .014, .003, "trim", BLACK)
    panel(a, S, gate, [bw], step=.18, occ=.2)
    window(a, S, bw, seal=.014)
    u = np.linspace(S.U - .66, S.U + .66, 11)
    rib(a, S, np.stack([u, np.full(11, .893)], 1), .060, .035, "trim", "#3B3F42", step=.3, top=.4, mid=True)                          # 鸭尾
    for h, g in zip(tl, (1, -1)):
        c, lo, hi = h[:, 0].mean(), h[:, 0].min(), h[:, 0].max()
        w = hi - lo
        o = (lo, hi) if g > 0 else (hi, lo)                                                      # g>0 一侧的 lo 朝外
        sp = lambda p, q, z0, z1: rpoly([(o[0] + (o[1] - o[0]) * v, z) for v, z in ((p, z0), (q, z0), (q, z1), (p, z1))], .006)
        tail(a, S, h, [(sp(.05, .27, .62, .755), "#E08E3C"), (sp(.76, .95, .62, .755), "#EFECE2")])
        for z in (.665, .71):
            seam(a, S, [(o[0] + (o[1] - o[0]) * .30, z), (o[0] + (o[1] - o[0]) * .73, z)], .008, "#4A2320")
    panel(a, S, rpoly(sym(S, [("x", 0, .60), ("x", .285, .60), ("x", .285, .775), ("x", 0, .775)], True), .012), mat="trim", col="#3B3F42", lip=False, off=.003, step=.4)
    plate(a, (0, float(S.r(.69)) + .012, .690), True, "plateW")
    a.split = None
    roof(a, S, "trim", "#F1EEE4")
    for x in (-.30, .30):
        tube(a, [(x, 1.9, .30), (x, 2.20, .27)], .028, "chrome", CHROME, 8)
    z = .19
    cabin(a, S, z, -.80, 2.05, [ws, bw] + [fu(S.up, qw, g) for g in (1, -1)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#B9B4AA", "#53585B", y=.625)
    floor(a, S, z, -.86, 2.0, col="#43474A")
    wall(a, S, -.84, .18, .88, 1, .04, "#3E4245")
    wall(a, S, 1.36, z, .88, -1, .05, "#4E5254")
    floor(a, S, .870, 1.34, 2.06, .05, "#4A4E51", "tweed")
    dash(a, S, -.72, .72, -.37, .875, -.74, -.345, "#54595C", "#3E4346", h=.40, gauge=(.34, .12), accent="#33383B")
    hard(a, -.13, .13, -.45, .62, z, .43, r=.03, mat="inner", col="#4A4E51")
    hard(a, -.10, .10, .20, .55, .43, .52, r=.025, mat="inner", col="#5B6063")
    lever(a, .0, -.13, .43, .14, (.05, .0), r=.022)
    tube(a, [(-.07, .10, .44), (-.07, .24, .49)], .012, "trim", BLACK, 6)
    pedals(a, -.345, -.52, z, 3)
    for x in (-.345, .345):
        seat(a, x, .24, .455, .47, "#4E5357", "#B5473A", legs=z, hb=.52, rake=20, bolster=.045)
        visor(a, x, -.12, 1.215, tilt=.08)
    bench(a, -.54, .54, .98, .47, "#4E5357", legs=z, hb=.34, rake=24, dep=.42)
    cabin_mirror(a, -.24, 1.150, w=.21)
    under(a, .68, -1.93, 2.08, .21, [(-1.20, .295, .55), (1.20, .295, .55)], S=S)
    return dict(hinge=(-float(S.xs(-.60, .7)) + .035, -.595, .245), open=1.05, steer=((-.345, -.150, .790), 20, .178), sw=dict(col="#33383B", pad="#3E4346"), seats=[(-.345, .24, .455), (.345, .24, .455)], lampF=(.533, .80, -1.93), lampR=(.52, .69), wheel=(.295, .185, "mesh", SILVER), wy=(-1.20, 1.20), track=1.36,
                col=[(-.79, .79, -2.00, 2.17, .12, .90), (-.62, .62, -.45, 1.45, .90, 1.33)], rim=.60)


# ============================================================================ 轻型小越野
def KeiJeep(a, d):
    """3.395 × 1.475 × 1.725，轴距 2.25：方盒子小越野，圆大灯、竖缝格栅、外挂备胎、黑轮眉。"""
    zb = 1.055
    L = Skin(shoulder([(.38, .655), (.45, .690), (.72, .6975), (1.055, .692)], zb, .040), [(.38, -1.575), (.46, -1.592), (.98, -1.580)], [(.38, 1.500), (.50, 1.520), (1.055, 1.510)],
             cf=.16, cr=.12, nf=2.8, nr=2.8, bow=.0, cap=Cap([(-1.6, 1.012), (-1.2, 1.036), (-.75, 1.060), (-.605, 1.070), (0, 1.075)], .014, .62), rad=.040, zref=.7)
    G = Skin([(1.055, .652), (1.62, .612), (1.72, .600)], [(1.055, -.735), (1.62, -.500), (1.72, -.46)], [(1.055, 1.510), (1.62, 1.465), (1.72, 1.45)],
             cf=[(1.055, .12), (1.2, .15), (1.7, .15)], cr=.12, nf=2.8, nr=2.8, bow=.0, cap=Cap([(-.5, 1.712), (0, 1.725), (1.0, 1.725), (1.4, 1.715)], .016, .58), rad=.050, zref=1.2)
    S, ar = duo(L, G, zb), [(-1.125, .343, .405), (1.125, .343, .405)]
    yf, ux, ug = G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.605
    seamF = [onarc(ar[0], 32), (yd, .72), (yd, .92), (yd, zb), (float(yf(1.16)) + .085, 1.16), (float(yf(1.58)) + .080, 1.58)]
    seamR = [onarc(ar[1], 40), (1.445, .66), (1.445, 1.055), (1.41, 1.60)]
    ws = rpoly(sym(G, [("x", 0, 1.105), ("x", .555, 1.105), ("x", .530, 1.610), ("x", 0, 1.620)]), [0, .05, .05, 0, .05, .05], 3)
    gr = rpoly(sym(L, [("x", 0, .640), ("x", .575, .640), ("x", .575, .925), ("x", 0, .925)]), .06, 3)
    fdoor = rpoly([(-.545, .48), (.345, .48), (.345, 1.625), (-.395, 1.625), (-.565, 1.12), (-.575, 1.05), (-.575, .66)], [.05, .05, .05, .06, .04, .02, .08], 3)
    fw = rpoly([(-.475, 1.095), (.285, 1.095), (.285, 1.575), (-.355, 1.575), (-.470, 1.170)], [.03, .04, .05, .06, .03], 3)
    qw = rpoly([(.47, 1.095), (1.365, 1.095), (1.345, 1.570), (.47, 1.575)], .06, 3)
    gate = rpoly(sym(S, [("x", 0, .50), ("x", .555, .50), ("x", .530, 1.625), ("x", 0, 1.64)], True), [0, .05, .06, 0, .06, .05], 3)
    bw = rpoly(sym(S, [("x", 0, 1.13), ("x", .485, 1.13), ("x", .470, 1.575), ("x", 0, 1.585)], True), [0, .05, .05, 0, .05, .05], 3)
    fkw = dict(archlip=("trim", "#3B3F42"))
    nose(a, S, .38, .60, ar[0], yd, seamF, ws, hf=[gr], step=.20, lid=(.045, .035, .055))
    van(a, S, .38, .60, .47, ar, seamF, seamR, hb=((), [gate]), hs={g: [fk(fdoor, g), fk(qw, g)] for g in (1, -1)}, xi=.40, nose=False, step=.20, rows=(1.0,), **fkw)
    window(a, G, ws)
    # 格栅：黑面板上五道竖缝，两只圆大灯
    LG = dens(cw(gr), .2 if FINE[0] else .5)[0]
    panel(a, L, LG, mat="trim", col="#3B3F42", off=-.012, lip=False, step=.25, occ=.2)
    strip(a, L, LG, [(.012, 0), (.008, .008), (0, .006), (0, -.012)], "trim", "#2F3336", wear=(.3, .3))
    for i in range(5):
        x = (i - 2) * .098
        H = rpoly([(ux(x - .032, .78), .690), (ux(x + .032, .78), .690), (ux(x + .032, .78), .875), (ux(x - .032, .78), .875)], .025)
        if FINE[0]:
            strip(a, L, dens(cw(H), .3)[0], [(.008, -.012), (.004, -.004), (0, -.006), (0, -.045)], "paint", WHITE, wear=(.3, .3))
            panel(a, L, H, mat="trim", col="#1F2224", off=-.045, lip=False, step=.4)
    for g in (1, -1):
        o = A3(g * .435, float(L.f(.79)) + .012, .785)
        turned(a, [(.108, -.012), (.112, .010), (.098, .018), (.094, .004)], 16, o, (0, -1, 0), "trim", "#4A4E51", occ=.2, mid=True)
        turned(a, [(.095, .006), (.070, -.040), (.030, -.056), (0, -.060)], 14, o, (0, -1, 0), "chrome", CHROME, occ=.15)
        turned(a, [(.020, -.055), (.022, -.018), (0, -.008)], 7, o, (0, -1, 0), "trim", "#F7EBC4", occ=.1)
        turned(a, [(.096, .006), (.062, .022), (0, .030)], 14, o, (0, -1, 0), "lampF", WHITE, occ=.05, mid=True)
        o = A3(g * .632, float(L.ye(.632, .84)) + .005, .84)
        turned(a, [(.036, -.02), (.036, .008), (.022, .018), (0, .022)], 10, o, (g * .55, -1, 0), "trim", "#E39A45", occ=.1)
    # 前后黑保险杠、拖钩
    for y0, y1, s in ((-1.665, -1.56, -1), (1.50, 1.60, 1)):
        b = [(-.735, .42), (.735, .42), (.735, .60), (-.735, .60)]
        V = rpoly([(-.70, y1 if s < 0 else y0), (-.735, (y0 + y1) / 2), (-.60, y0 if s < 0 else y1), (.60, y0 if s < 0 else y1), (.735, (y0 + y1) / 2), (.70, y1 if s < 0 else y0)], [0, .03, .04, .04, .03, 0])
        c = V.mean(0)
        p = PG.loft([np.column_stack([c + (V - c) * k, np.full(len(V), z)]) for k, z in ((.97, .415), (1, .43), (1, .585), (.97, .60))])
        a.put(p, "trim", "#3B3F42", occ=.35, mid=True)

    for g in (1, -1):
        turned(a, [(.045, -.01), (.045, .008), (.036, .012), (.034, .004)], 10, (g * .50, -1.662, .505), (0, -1, 0), "chrome", CHROME)
        turned(a, [(.036, .004), (0, .012)], 10, (g * .50, -1.662, .505), (0, -1, 0), "lampF", WHITE, occ=.05)
        ring = K.tube([(g * .30, -1.60, .40), (g * .30, -1.70, .395), (g * .30, -1.70, .345), (g * .30, -1.60, .34)], .011, 6)
        a.put(ring, "trim", "#C9573D", smooth=True)
        x = g * .56                                                                              # 尾灯嵌在后保险杠里
        for x0, x1, c, m in ((.44, .53, WHITE, "lampR"), (.535, .60, "#E39A45", "trim"), (.605, .655, "#EFECE2", "trim")):
            hard(a, g * x0, g * x1, 1.595, 1.612, .465, .560, r=.006, mat=m, col=c, mid=m == "lampR", occ=.1)
    plate(a, (0, -1.670, .515), kind="plateY")
    plate(a, (-.33, 1.606, .515), True, "plateY", w=.25, h=.125)
    wiper(a, G, (ug(-.42, 1.085), 1.082), (ug(-.18, 1.19), 1.185), .42, .06)
    wiper(a, G, (ug(.06, 1.085), 1.082), (ug(.30, 1.19), 1.185), .42, .06)
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        for y, zc, R in ar:                                                                      # 宽轮眉
            L_ = fr(arcp(y, zc, R - .004, 184, -4, 14 if FINE[0] else 5), g)
            strip(a, C, L_, [(.085, .0), (.070, .030), (.012, .042), (.0, .036), (-.004, -.03)], "trim", "#3B3F42", closed=False, ends=True, wear=(.3, .4, 0), mid=True, occ=.3)
        doorset(a, t, C, g, fdoor, fw, .20, .965, g < 0, (-.55, .345, .48, 1.055), rows=(1.0,), hkw=dict(cup=True))
        window(a, C, fk(qw, g))
        rib(t, C, fr([(-.56, .80), (.33, .80)], g), .016, .006, "paint", WHITE)
        rib(a, C, fr([(-.64, .425), (.64, .425)], g), .075, .030, "trim", "#3B3F42", mid=True)              # 侧踏板
        m = fo(C, g, -.50, 1.14)
        mirror(t, m + A3(g * .115, -.02, .055), g, .145, .185, .07, arm=((-g * .115, .02, -.05), (-g * .03, .01, -.05)), col=("trim", BLACK), yaw=.12)
        rib(a, C, fr([(-.44, 1.655), (1.41, 1.655)], g), .022, .016, "trim", "#2F3336", mid=True)             # 雨槽
    panel(a, S, gate, [bw], step=.20, rows=(1.0,))
    window(a, S, bw)
    wiper(a, S, (S.U + .18, 1.115), (S.U + .02, 1.185), .32, .05)
    for z in (.62, .98):
        hard(a, -.585, -.525, 1.505, 1.545, z - .04, z + .04, r=.006, col="#3B3F42")
    hard(a, .46, .52, 1.505, 1.545, .84, .90, r=.008, col="#3B3F42")
    roof(a, S, "trim", "#33373A")
    for x in (-.36, -.12, .12, .36):                                                             # 顶盖压筋
        rib(a, G.cap, [(x, 1.25), (x, -.25)], .05, .007, "trim", "#33373A", step=.6)
    # 外挂备胎
    if FINE[0]:
        w = wheel("KeiJeep", .343, .175, "jeep", rim=.60, col="#5C6266", n=16)
        R = K.rot(0, 0, pi / 2)
        a.V += [v @ R.T + A3(.02, 1.625, .93) for v in w.V]
        a.L += [l + a.n for l in w.L]
        a.n += w.n
        for k in ("T", "uv", "c", "w", "m", "s", "sw", "og"):
            getattr(a, k).extend(getattr(w, k))
        a.nr += [v @ R.T for v in w.nr]
    else:
        turned(a, [(0, -.085), (.32, -.085), (.343, -.05), (.343, .05), (.32, .085), (0, .085)], 24, (.02, 1.625, .93), (0, 1, 0), "trim", "#43474A", mid=True)
    hard(a, -.06, .10, 1.50, 1.56, .85, 1.01, r=.01, col="#3B3F42")
    # 车里
    z = .54
    cabin(a, S, z, -.76, 1.46, [ws, bw] + [fu(S.up, qw, g) for g in (1, -1)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#A9A69C", "#565B5E", y=.40)
    floor(a, S, z, -.78, 1.46, col="#4A4D4F")
    wall(a, S, -.76, .40, 1.06, 1, .04, "#3E4245")
    dash(a, S, -.61, .61, -.445, 1.085, -.70, -.325, "#4F5457", "#3B4043", h=.40, hump=.045, gauge=(.29, .12))
    tube(a, [(.20, -.405, 1.03), (.20, -.375, 1.03), (.50, -.375, 1.03), (.50, -.405, 1.03)], .013, "trim", BLACK, 6)                 # 副驾扶手
    hard(a, -.10, .10, -.44, .40, z, .70, r=.025, mat="inner", col="#43484B")
    lever(a, -.02, -.24, .70, .20, (.06, .0))
    lever(a, .05, -.10, .70, .13, (.04, .0), knob="#4A4E51", r=.017)
    pedals(a, -.325, -.55, z, 3)
    for x in (-.325, .325):
        seat(a, x, .115, .885, .45, "#4B5054", "#777C7C", legs=z, hb=.54)
        visor(a, x, -.42, 1.625, w=.30, tilt=.10)
    bench(a, -.50, .50, .86, .86, "#4B5054", legs=z, heads=(-.25, .25), hb=.46, dep=.42)
    cabin_mirror(a, -.42, 1.545, w=.19)
    # 梯形大梁、整体桥、减震筒
    for g in (-1, 1):
        hard(a, g * .34 - .035, g * .34 + .035, -1.55, 1.50, .37, .47, r=0, mat="metal", col="#43474A", mid=True)
        for y in (-1.125, 1.125):
            tube(a, [(g * .44, y + .06, .36), (g * .40, y + .10, .66)], .030, "trim", "#C9A23E", 7)
            turned(a, [(.075, 0), (.075, .20)], 8, (g * .46, y - .04, .39), (0, 0, 1), "metal", "#33373A")
    under(a, .60, -1.50, 1.48, .41, [(-1.125, .343, .56), (1.125, .343, .56)], pipe=-.42, S=S)
    return dict(hinge=(-float(S.xs(-.56, .9)) + .030, -.560, .48), open=1.15, steer=((-.325, -.255, 1.075), 32, .178), seats=[(-.325, .115, .885), (.325, .115, .885)], lampF=(.435, .785, -1.61), lampR=(.485, .512, 1.61), wheel=(.343, .175, "jeep", "#C2C6C4"), wy=(-1.125, 1.125), track=1.265,
                col=[(-.72, .72, -1.66, 1.74, .30, 1.06), (-.63, .63, -.72, 1.50, 1.06, 1.72)], rim=.60)


# ============================================================================ 两轮车
def spoked(name, R, w, rim, n, tyre="#404447", col=SILVER, hub=(.045, .055), drum=None, seed=41, sr=.0022):
    """辐条轮：外胎、铝圈、花鼓、交叉的细辐条。"""
    a = Car(name + "_Wheel", seed)
    X_, b = (1, 0, 0), w / 2
    m = 24 if FINE[0] else 9
    if not FINE[0]:
        turned(a, [(rim, -b), (R, -b * .2), (R, b * .2), (rim, b)], 27, (0, 0, 0), X_, "trim", "#43474A", mid=True)
        t = np.arange(9) * TAU / 9
        for s in (1, -1):                                                                        # 辐条面：一片圆板
            a.put(K.Piece(np.stack([np.full(9, s * b * .5), rim * np.cos(t), rim * np.sin(t)], 1), [tuple(range(9))[::s]]), "trim", "#8FA08F" if R > .3 else "#9DA19E", mid=True)
        return a
    k = np.repeat([1.0, 1.25, 1.25, 1.0], m)
    turned(a, [(rim, -b * .8), (R - b * .45, -b), (R, -b * .30), (R, b * .30), (R - b * .45, b), (rim, b * .8)], m, (0, 0, 0), X_, "trim", tyre, occ=.2, k=np.r_[np.ones(m), k, np.ones(m)])
    t = .010 if R > .3 else .014
    turned(a, [(rim - t, b * .5), (rim - t, -b * .5), (rim + .004, -b * .8)][::-1], m, (0, 0, 0), X_, "chrome", col, occ=.15)
    turned(a, [(rim + .004, b * .8), (rim - t, b * .5)], m, (0, 0, 0), X_, "chrome", col, occ=.15)
    turned(a, [(rim - t, -b * .5), (rim - t, b * .5)][::-1], m, (0, 0, 0), X_, "chrome", col, occ=.15)
    r, h = hub
    turned(a, [(0, -h), (r * .5, -h), (r, -h * .7), (r * .75, -h * .4), (r * .75, h * .4), (r, h * .7), (r * .5, h), (0, h)], 10, (0, 0, 0), X_, "chrome", "#B9BEBE", occ=.2)
    if drum:
        turned(a, [(0, -h * .9), (drum, -h * .8), (drum, h * .5), (drum * .8, h * .7), (0, h * .75)], 14, (0, 0, 0), X_, "metal", "#B5B9B6", occ=.2)
        r = drum
    for i in range(n):                                                                           # 辐条：三面细柱，左右两排、前后交叉
        s = 1 if i % 2 else -1
        q = i * TAU / n
        q2 = q + (.55 if (i // 2) % 2 else -.55) * (1 if r < .06 else .5)
        p0, p1 = A3(s * h * .62, r * .96 * cos(q2), r * .96 * sin(q2)), A3(s * b * .15, (rim - t * .8) * cos(q), (rim - t * .8) * sin(q))
        a.put(K.tube([p0, p1], sr, 3, caps=False), "chrome", "#D5D9D9", occ=.1)
    return a


def bent(P, n=4):
    """折线过样条，弯管用。"""
    P = np.asarray(P, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], (len(P) - 1) * n + 1) if FINE[0] else s
    return np.stack([PG.spline(t, s, P[:, i]) for i in range(3)], 1)


def rp2(P, r, n=2):
    """两轮车的截面：近景磨圆，低模直接用尖角。"""
    return rpoly(P, r, n) if FINE[0] else np.asarray(P, float)


def Cub(a, d):
    """1.86 × 0.66 × 1.04，轴距 1.21：小型弯梁摩托。圆灯、挡腿板、后货架上一只木箱。"""
    R, w, zc = .275, .066, .275
    yb = .605
    HD, HP = math.radians(26.5), A3(0, -.330, .800)                                              # 转向轴：后倾 26.5 度
    ax = A3(0, sin(HD), cos(HD))
    # 车架主梁：从龙头斜下来，绕到坐垫底，整块冲压件
    P = bent([(0, -.300, .720), (0, -.200, .560), (0, -.040, .440), (0, .140, .440), (0, .330, .540), (0, .560, .600), (0, .760, .585)], 3)
    sec = [rp2([(-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_)], min(w_, h_) * .75, 2) for w_, h_ in zip(np.interp(np.linspace(0, 1, len(P)), [0, .3, .55, .8, 1], [.036, .045, .075, .085, .050]), np.interp(np.linspace(0, 1, len(P)), [0, .3, .55, .8, 1], [.050, .055, .095, .085, .035]))]
    a.put(PG.loft(PG.along(P, (1, 0, 0), [q[:, ::-1] for q in sec])), "paint", WHITE, smooth=True, occ=.3, mid=True, k=1.0)
    # 油箱肚子和两侧护盖
    for g in (1, -1):
        a.put(PG.loft([np.column_stack([np.full(len(q), g * x), q]) for x, q in ((.060, rpoly([(.13, .36), (.44, .40), (.50, .57), (.17, .53)], .05, 2)), (.094, rpoly([(.13, .36), (.44, .40), (.50, .57), (.17, .53)], .05, 2)), (.108, rpoly([(.16, .385), (.42, .42), (.465, .55), (.19, .51)], .04, 2)))]), "paint", WHITE, smooth=True, occ=.25, k=1.0)
    soft(a, -.085, .085, .20, .52, .545, .665, r=.045, mat="paint", col=WHITE, k=1.0, mid=True)
    # 挡腿板：两片向后包的薄壳
    def shield(g, o=0.0):
        def fn(u, v):
            z = .330 + .470 * v
            y0 = -.105 - .245 * v ** 1.15
            x = (.030 + (.195 - .030) * np.sin(np.clip(u, 0, 1) * pi / 2) * (1 - .22 * np.clip((v - .72) / .28, 0, 1) ** 2 - .18 * np.clip((.2 - v) / .2, 0, 1) ** 2))
            return np.stack([g * x, y0 + .105 * np.asarray(u) ** 2.2 + o, np.broadcast_to(z, np.shape(u))], -1)
        return fn
    for g in (1, -1):
        sheetp(a, shield(g), 6, 7, "trim", "#EFEBDF", flip=g < 0, mid=True, occ=.25)
        sheetp(a, shield(g, .006), 6, 7, "trim", "#DAD6CA", flip=g > 0, mid=True, occ=.35)
        E = Chart(shield(g, .003)).fn(np.full(9, 1.0), np.linspace(0, 1, 9))
        tube(a, E, .0065, "trim", "#D3CFC2", 4)
        hard(a, g * .055, g * .135, -.205, -.19, .47, .49, r=0, col="#B9B4A6")
    soft(a, -.040, .040, -.335, -.225, .56, .80, r=.03, mat="trim", col="#EFEBDF")
    # 发动机：横躺的单缸
    turned(a, [(0, -.115), (.075, -.112), (.088, -.085), (.088, .085), (.075, .112), (0, .115)], 14, (0, .075, .285), (1, 0, 0), "metal", "#B9BDB9", occ=.4)
    if not FINE[0]:
        hard(a, -.09, .09, -.20, .17, .20, .37, mat="metal", col="#A9AEAA", mid=True)
    hard(a, -.080, .080, .05, .25, .215, .355, r=.03, mat="metal", col="#AEB3AF")
    for i in range(6):
        y = -.040 - i * .021
        turned(a, [(.052, 0), (.052, .009), (0, .009)], 9, (0, y, .300 + i * .002), (0, -1, .10), "metal", "#A5AAA6", sq=1.0, occ=.5)
    soft(a, -.040, .040, -.215, -.165, .262, .352, r=.018, mat="metal", col="#9DA29E")
    turned(a, [(.048, 0), (.044, .010), (0, .013)], 10, (.112, .075, .285), (1, 0, 0), "chrome", CHROME)
    # 排气管、消声筒
    tube(a, bent([(-.02, -.195, .262), (-.06, -.150, .200), (-.105, .05, .185), (-.118, .25, .205)], 3), .015, "chrome", CHROME, 7)
    turned(a, [(.015, 0), (.036, .06), (.040, .12), (.040, .52), (.030, .56), (.012, .565), (.012, .585)], 10, (-.120, .24, .205), (-.02, 1, .14), "chrome", CHROME, occ=.25)
    if not FINE[0]:
        tube(a, [(-.12, .28, .21), (-.13, .82, .285)], .038, "chrome", CHROME, mid=True)
    hard(a, -.170, -.155, .40, .66, .245, .300, r=.006, mat="chrome", col="#C9CECE")
    # 链罩、后摇臂、减震
    H = rpoly([(.10, .245), (.62, .205), (.70, .275), (.62, .345), (.12, .345)], [.04, .06, .06, .06, .04], 3)
    a.put(PG.loft([np.column_stack([np.full(len(H), x), H.mean(0) + (H - H.mean(0)) * s]) for x, s in ((.062, .97), (.070, 1), (.094, 1), (.102, .94))]), "trim", "#D9D5C9", smooth=False, occ=.35)
    for g in (1, -1):
        tube(a, [(g * .058, .22, .300), (g * .060, .605, .275)], .013, "trim", "#5B6063", 6)
        tube(a, [(g * .092, .600, .300), (g * .092, .515, .545)], .022, "paint", WHITE, 8)
        turned(a, [(.024, 0), (.024, .10), (.015, .12)], 9, (g * .092, .600, .292), (0, -.085, .245), "chrome", CHROME)
        turned(a, [(.020, 0), (.016, .008), (0, .010)], 6, (g * .100, .605, .275), (g, 0, 0), "metal", "#8E9290")
    # 后挡泥板
    t = np.radians(np.linspace(158, 12, 11 if FINE[0] else 5))
    rr = R + .030
    s2 = lambda k: np.array([(-.058, -.035), (-.050, .0), (-.028, .016), (0, .020), (.028, .016), (.050, .0), (.058, -.035)] if FINE[0] else [(-.055, -.03), (-.03, .016), (0, .020), (.03, .016), (.055, -.03)]) * k
    V = np.array([[(x, yb + (rr + h) * cos(q), zc + (rr + h) * sin(q)) for x, h in s2(1)] for q in t])
    m, n = V.shape[:2]
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
    for f_ in (F, [f[::-1] for f in F]):
        p = K.Piece(V.reshape(-1, 3), f_)
        nn = np.cross(p.V[f_[0][1]] - p.V[f_[0][0]], p.V[f_[0][2]] - p.V[f_[0][0]])
        o = nn @ (V[0, 0] - A3(0, yb, zc)) > 0
        a.put(p, "paint" if o else "trim", WHITE if o else "#4A4E51", smooth=True, occ=.3 if o else .6, mid=o)
    # 坐垫、货架、木箱
    soft(a, -.125, .125, .135, .520, .690, .775, r=.040, puff=.014, mat="inner", col="#5B4638", cell="tweed", mid=True)
    hard(a, -.115, .115, .150, .505, .668, .694, r=.006, mat="chrome", col=CHROME)
    for g in (1, -1):
        tube(a, [(g * .115, .500, .688), (g * .125, .60, .695), (g * .125, .985, .695)], .010, "chrome", CHROME, 5)
        tube(a, [(g * .115, .930, .690), (g * .085, .760, .560)], .008, "chrome", CHROME, 5)
    for y in (.56, .66, .76, .86, .975):
        tube(a, [(-.125, y, .695), (.125, y, .695)], .007, "chrome", CHROME, 5, caps=False)
    bx, by0, by1, bz0, bz1 = .170, .585, .955, .706, .925                                          # 木箱：一条条木板钉的
    if FINE[0]:
        for g in (1, -1):
            for i in range(3):
                z0 = bz0 + i * .075
                hard(a, g * bx - .007, g * bx + .007, by0, by1, z0, z0 + .066, r=.003, mat="inner", col=WHITE, cell="wood")
                hard(a, -bx, bx, (by0 if g < 0 else by1) - .007, (by0 if g < 0 else by1) + .007, z0, z0 + .066, r=.003, mat="inner", col=WHITE, cell="wood")
            for y in (by0 + .016, by1 - .016):
                hard(a, g * (bx - .022) - .014, g * (bx - .022) + .014, y - .010, y + .010, bz0, bz1 - .008, r=0, mat="inner", col="#D9B892", cell="wood")
        hard(a, -bx + .008, bx - .008, by0 + .008, by1 - .008, bz0, bz0 + .012, r=0, mat="inner", col=WHITE, cell="wood")
        a.put(PG.loft([np.column_stack([q * (.5 + .5 * s), np.full(len(q), z)]) + A3(0, .77, 0) for z, s, q in ((bz0 + .15, 1.0, rpoly([(-.145, -.16), (.145, -.16), (.145, .16), (-.145, .16)], .05, 2)), (bz0 + .225, .92, rpoly([(-.150, -.165), (.150, -.165), (.150, .165), (-.150, .165)], .06, 2)), (bz0 + .245, .55, rpoly([(-.150, -.165), (.150, -.165), (.150, .165), (-.150, .165)], .06, 2)))]), "inner", "#6E8FA0", cell="canvas", smooth=True, occ=.35)
        for x in (-.06, .06):
            tube(a, [(x, by0 - .012, bz0), (x, by0 - .012, bz1 + .01), (x, .77, bz1 + .032), (x, by1 + .012, bz1 + .01), (x, by1 + .012, bz0)], .007, "trim", "#C9573D", 4)
    else:
        hard(a, -bx, bx, by0, by1, bz0, bz1, r=0, mat="inner", col="#B58A60", mid=True)
    # 尾灯、牌照、脚踏、支架
    soft(a, -.040, .040, .905, .950, .555, .635, r=.016, mat="chrome", col=CHROME)
    soft(a, -.034, .034, .930, .966, .562, .628, r=.014, mat="lampR", col="#C23A2E", mid=True)
    for g in (1, -1):
        turned(a, [(.0, -.03), (.022, -.025), (.027, .012)], 8, (g * .110, .905, .590), (0, 1, 0), "chrome", CHROME)
        turned(a, [(.026, .010), (.016, .026), (0, .030)], 8, (g * .110, .905, .590), (0, 1, 0), "trim", "#E39A45", occ=.1)
        tube(a, [(g * .08, .905, .590), (g * .03, .90, .590)], .007, "chrome", CHROME, 5)
        tube(a, [(g * .07, .105, .205), (g * .215, .105, .205)], .010, "metal", "#8E9290", 6)
        turned(a, [(.017, 0), (.019, .02), (.019, .085), (.014, .092), (0, .093)], 8, (g * .150, .105, .205), (g, 0, 0), "trim", BLACK, mid=False)
        tube(a, [(g * .09, .43, .265), (g * .165, .43, .262)], .009, "metal", "#8E9290", 5)
        turned(a, [(.015, 0), (.015, .075), (0, .078)], 7, (g * .125, .43, .262), (g, 0, 0), "trim", BLACK)
        tube(a, [(g * .075, .235, .22), (g * .115, .245, .10), (g * .135, .31, .055)], .010, "metal", "#7C8183", 5)                    # 收起的中支架
    plate(a, (0, .985, .455), True, "plateW", tilt=.25, w=.20, h=.125)
    hard(a, -.03, .03, .925, .965, .44, .56, r=.005, col="#4A4E51")
    tube(a, [(.075, .17, .255), (.150, .16, .235), (.155, .02, .245)], .008, "chrome", CHROME, 5)                                       # 换挡踏板
    turned(a, [(.040, -.02), (.044, .0), (.040, .02)], 9, HP - ax * .02, ax, "paint", WHITE, mid=False)

    def steer(name):
        s = Car(name + "_Steer", 33)
        # 局部坐标：Z 沿转向轴，−Y 朝前。车身坐标 → 局部
        B = np.stack([A3(1, 0, 0), np.cross(ax, A3(1, 0, 0)), ax], 1)
        q = lambda *v: (A3(*v) - HP) @ B
        hub = q(0, -yb, zc)
        with s.at((0, 0, 0)):
            for g in (1, -1):
                tube(s, [(g * .052, hub[1] + .055, -.060), (g * .058, hub[1] + .060, hub[2] + .10), (g * .054, hub[1] + .030, hub[2] + .005)], [.019, .017, .013], "paint", WHITE, 8, k=1.0, mid=g > 0)
                hard(s, g * .040, g * .066, hub[1] - .02, hub[1] + .05, hub[2] - .02, hub[2] + .025, r=.010, mat="metal", col="#9DA19E")
                turned(s, [(.016, 0), (.012, .010), (0, .012)], 6, (g * .062, hub[1], hub[2]), (g, 0, 0), "metal", "#8E9290")
            soft(s, -.072, .072, hub[1] + .025, hub[1] + .100, -.085, -.030, r=.022, mat="paint", col=WHITE, k=1.0, mid=True)
            # 前挡泥板
            t = np.radians(np.linspace(196, 62, 11 if FINE[0] else 5))
            V = np.array([[(x, *(q(0, -yb + (rr + h) * cos(k_), zc + (rr + h) * sin(k_))[1:])) for x, h in s2(.92)] for k_ in (pi - t)[::-1]])
            m, n = V.shape[:2]
            F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
            for f_ in (F, [f[::-1] for f in F]):
                p = K.Piece(V.reshape(-1, 3), f_)
                nn = np.cross(p.V[f_[0][1]] - p.V[f_[0][0]], p.V[f_[0][2]] - p.V[f_[0][0]])
                o = nn @ (V[0, V.shape[1] // 2] - hub) > 0
                s.put(p, "trim", "#EFEBDF" if o else "#4A4E51", smooth=True, occ=.3 if o else .6, mid=o)
            # 灯头壳连车把罩
            c = q(0, -.415, .865)
            R_ = []
            for y, w_, h_ in ((-.075, .070, .070), (-.055, .083, .082), (0, .088, .084), (.06, .075, .066), (.105, .045, .042)):
                e = rp2([(-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_)], min(w_, h_) * .85, 3)
                p0 = A3(0, -.415 + y, .865 + .25 * y)
                R_.append(np.array([q(x, p0[1], p0[2] + z_) for x, z_ in e]))
            s.put(PG.loft(R_), "paint", WHITE, smooth=True, occ=.2, k=1.0, mid=True)
            fwd = (A3(0, -1, -.25) @ B)
            o = q(0, -.488, .847)
            turned(s, [(.078, -.012), (.083, .004), (.076, .016), (.070, .010)], 16, o, fwd, "chrome", CHROME, occ=.1)
            turned(s, [(.071, .010), (.050, -.022), (0, -.034)], 12, o, fwd, "chrome", CHROME, occ=.15)
            turned(s, [(.071, .011), (.046, .026), (0, .032)], 16, o, fwd, "lampF", WHITE, occ=.05, mid=True)
            up = (A3(0, .55, 1) @ B)
            o = q(0, -.375, .945)
            turned(s, [(.050, -.03), (.052, .006), (.046, .012)], 14, o, up, "chrome", CHROME, occ=.15)
            e1, e2 = A3(-1, 0, 0), np.cross(up / np.linalg.norm(up), A3(-1, 0, 0))
            pic(s, "dial", o + up * .009, e1, e2, .070, .070)
            for g in (1, -1):
                H_ = bent([q(g * .06, -.375, .885), q(g * .16, -.350, .905), q(g * .235, -.285, .935), q(g * .295, -.215, .930)], 2)
                tube(s, H_, .0105, "chrome", CHROME, 6, mid=True)
                e = H_[-1] - H_[-2]
                e = e / np.linalg.norm(e)
                turned(s, [(.0165, -.105), (.0165, .0), (.020, .003), (.017, .010), (0, .011)], 8, H_[-1] + e * .02, e, "trim", BLACK, occ=.2)
                P1 = H_[-1] - e * .10
                fw_ = A3(0, -1, 0) @ B
                tube(s, [P1 + fw_ * .012, P1 + fw_ * .045 + e * .03, P1 + fw_ * .050 + e * .13], [.007, .006, .005], "chrome", CHROME, 5)
                hard(s, *sorted((P1[0] - .012, P1[0] + .012)), P1[1] - .018, P1[1] + .018, P1[2] - .016, P1[2] + .020, r=.005, col="#4A4E51")
                m0 = q(g * .185, -.320, .925)                                                      # 圆后视镜
                m1 = q(g * .255, -.330, 1.075)
                tube(s, [m0, (m0 + m1) / 2 + e * .0, m1], .0055, "chrome", CHROME, 5)
                bk = A3(-g * .10, 1, .05) @ B
                turned(s, [(0, -.022), (.030, -.018), (.045, -.002), (.046, .006), (.042, .008)], 12, m1, bk, "chrome", CHROME, occ=.15)
                turned(s, [(.043, .006), (0, .0065)], 12, m1, bk, "trim", "#A9C3CB", occ=.05)
                o2 = q(g * .125, -.440, .835)
                turned(s, [(0, -.03), (.022, -.022), (.026, .012)], 8, o2, fwd, "chrome", CHROME)
                turned(s, [(.025, .010), (.016, .024), (0, .028)], 8, o2, fwd, "trim", "#E39A45", occ=.1)
            tube(s, bent([q(.10, -.36, .885), q(.06, -.47, .72), q(.05, -.52, .50), hub + A3(.05, .03, .03)], 3), .004, "trim", BLACK, 4, caps=False)      # 刹车线
        return s
    Rz = np.stack([A3(1, 0, 0), np.cross(ax, A3(1, 0, 0)), ax], 1)
    return dict(steer=(tuple(HP), 0, 0), steerfn=steer, steerR=Rz, seats=[(0, .300, .785), (0, .62, .80)], lampF=(0, .847, -.50), lampR=(0, .595, .97), wheel=(R, w, "", SILVER), wheels=[(0, -yb, zc), (0, yb, zc)], wy=(-yb, yb), track=0.0, front=[0],
                wheelfn=lambda n: spoked(n, R, w, R - .052, 20, drum=.052, hub=(.030, .055)), doorat=(-.55, .25), col=[(-.16, .16, -.86, .96, .05, .95)])


def Bike(a, d):
    """1.85 × 0.58 × 1.1，轴距 1.15：带前筐、后座架的电动助力自行车，低跨车架。"""
    R, w, yb = .325, .042, .575
    HD, HP = math.radians(20), A3(0, -.330, .780)
    ax = A3(0, sin(HD), cos(HD))
    BB = A3(0, .080, .285)                                                                       # 中轴
    st0, st1 = BB + A3(0, .035, .06), A3(0, .270, .800)
    tube(a, bent([HP + ax * -.02, (0, -.235, .560), (0, -.090, .385), BB + A3(0, .0, .03)], 3), .026, "paint", WHITE, 8, k=1.0, mid=True)       # 低跨的主管
    tube(a, bent([HP + ax * .05, (0, -.205, .640), (0, -.02, .490), (0, .145, .470)], 3), .019, "paint", WHITE, 7, k=1.0)
    tube(a, [st0, st0 * .35 + st1 * .65], .020, "paint", WHITE, 8, k=1.0, mid=True)
    tube(a, [st0 * .4 + st1 * .6, st1], .0135, "chrome", CHROME, 7, mid=True)
    turned(a, [(.023, -.075), (.025, -.07), (.025, .055), (.023, .06)], 9, HP, ax, "paint", WHITE, k=1.0)
    for g in (1, -1):
        tube(a, bent([BB + A3(g * .035, .02, 0), (g * .055, .20, .290), (g * .060, .40, .320), (g * .058, yb, R)], 2), .011, "paint", WHITE, 6, k=1.0)
        tube(a, [(g * .022, .195, .600), (g * .055, .42, .455), (g * .060, yb, R)], .009, "paint", WHITE, 6, k=1.0, mid=g > 0)
        turned(a, [(.012, 0), (.010, .010), (0, .012)], 6, (g * .064, yb, R), (g, 0, 0), "metal", "#8E9290")
        tube(a, [(g * .055, .605, .650), (g * .070, .61, .48), (g * .064, yb, R)], .006, "chrome", CHROME, 5)                              # 后架支腿
        tube(a, [(g * .055, .25, .655), (g * .060, .34, .668), (g * .060, .80, .668)], .007, "chrome", CHROME, 5, mid=g > 0)
    for y in (.38, .50, .62, .74, .80):
        tube(a, [(-.060, y, .668), (.060, y, .668)], .006, "chrome", CHROME, 4, caps=False)
    soft(a, -.050, .050, .160, .245, .380, .640, r=.018, mat="trim", col="#3E4245", mid=True)                                             # 电池
    hard(a, -.051, .051, .205, .235, .585, .605, r=0, col="#7FB08C")
    soft(a, -.050, .050, BB[1] - .055, BB[1] + .095, .235, .345, r=.030, mat="trim", col="#4A4E51", mid=True)                             # 电机
    # 坐垫
    c = st1 + A3(0, .02, .035)
    R_ = []
    for y, w_, h_ in ((-.135, .018, .020), (-.10, .028, .026), (0, .050, .032), (.07, .095, .038), (.115, .095, .034), (.135, .060, .022)):
        e = rpoly([(-w_, -h_), (w_, -h_), (w_, h_ * .8), (-w_, h_ * .8)], h_ * .9, 2)
        R_.append(np.column_stack([e[:, 0], np.full(len(e), c[1] + y), c[2] + e[:, 1] + .012 * (y > .05)]))
    a.put(PG.loft(R_), "inner", "#7A5235", cell="tweed", smooth=True, occ=.25, mid=True)
    for g in (1, -1):
        tube(a, [c + A3(g * .055, .10, -.035), c + A3(g * .050, .09, -.075)], .012, "chrome", CHROME, 6)
    # 挡泥板
    def guard(s, cy, cz, a0, a1, q=lambda x, y, z: (x, y, z), w_=.030):
        t = np.radians(np.linspace(a0, a1, 12 if FINE[0] else 4))
        V = np.array([[q(x, cy + (R + .022 + h) * cos(k), cz + (R + .022 + h) * sin(k)) for x, h in ((-w_, -.014), (-w_ * .6, .0), (0, .005), (w_ * .6, .0), (w_, -.014))] for k in t])
        m, n = V.shape[:2]
        F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
        for f_ in (F, [f[::-1] for f in F]):
            p = K.Piece(V.reshape(-1, 3), f_)
            nn = np.cross(p.V[f_[0][1]] - p.V[f_[0][0]], p.V[f_[0][2]] - p.V[f_[0][0]])
            o = nn @ (V[0, 2] - A3(*q(0, cy, cz))) > 0
            s.put(p, "chrome" if o else "trim", CHROME if o else "#8E9290", smooth=True, occ=.2, mid=o)
    guard(a, yb, R, 185, 5)
    # 牙盘、曲柄、脚踏、链罩、脚撑、后灯
    H = rp2([(.005, .205), (.08, .175), (.17, .215), (.60, .280), (.60, .360), (.10, .385), (.0, .345)], [.05, .06, .05, .03, .03, .05, .05], 3)
    a.put(PG.loft([np.column_stack([np.full(len(H), x), H]) for x in (-.062, -.078)]), "trim", "#E3DFD2", smooth=False, occ=.3, mid=True)
    turned(a, [(.074, 0), (.070, .006), (.020, .007), (0, .008)], 14, BB + A3(-.078, 0, 0), (-1, 0, 0), "chrome", CHROME, occ=.2)
    for g, q_ in ((1, -.55), (-1, pi - .55)):
        e = A3(0, cos(q_), sin(q_)) * .160
        tube(a, [BB + A3(g * .075, 0, 0), BB + A3(g * .092, 0, 0) + e * .15, BB + A3(g * .100, 0, 0) + e], [.012, .010, .009], "chrome", CHROME, 6)
        p = BB + A3(g * .145, 0, 0) + e
        hard(a, p[0] - .040, p[0] + .040, p[1] - .042, p[1] + .042, p[2] - .011, p[2] + .011, r=.005, col=BLACK)
        for s in (1, -1):
            a.put(T.box(p[0] - .022, p[0] + .022, p[1] + s * .0425 - .001, p[1] + s * .0425 + .001, p[2] - .006, p[2] + .006, ""), "trim", "#E8A33C", occ=.1)
    turned(a, [(.036, -.012), (.036, .012), (0, .013)], 10, (-.052, yb, R), (-1, 0, 0), "metal", "#8E9290")
    tube(a, [(.050, .54, .30), (.120, .50, .14), (.165, .485, .030)], .009, "chrome", CHROME, 5)                                         # 单支撑脚
    soft(a, -.025, .025, .845, .875, .505, .560, r=.010, mat="lampR", col="#C23A2E", mid=True)
    a.put(ring3(.070, .008, 14, 5).turn(0, pi / 2, 0).move(-.055, .47, .555), "trim", BLACK, smooth=True, occ=.2)                         # 马蹄锁

    def steer(name):
        s = Car(name + "_Steer", 34)
        B = np.stack([A3(1, 0, 0), np.cross(ax, A3(1, 0, 0)), ax], 1)
        q = lambda *v: (A3(*v) - HP) @ B
        qq = lambda x, y, z: tuple(q(x, y, z))
        hub = q(0, -yb, R)
        up = A3(0, 0, 1) @ B
        fwd = A3(0, -1, 0) @ B
        for g in (1, -1):
            tube(s, bent([(g * .022, .0, -.095), (g * .040, -.004, -.16), (g * .048, hub[1] * .35, hub[2] * .75), (g * .050, hub[1], hub[2])], 2), [.0135] * 7 if FINE[0] else .013, "paint", WHITE, 6, k=1.0, mid=g > 0) if FINE[0] else tube(s, [(g * .04, 0, -.10), tuple(hub + A3(g * .05, 0, 0))], .013, "paint", WHITE, 6, mid=True)
            turned(s, [(.012, 0), (.010, .010), (0, .012)], 6, hub + A3(g * .054, 0, 0), (g, 0, 0), "metal", "#8E9290")
        hard(s, -.036, .036, -.016, .016, -.115, -.085, r=.008, mat="paint", col=WHITE)
        tube(s, [(0, 0, .055), (0, 0, .20)], .0125, "chrome", CHROME, 8, mid=True)
        guard(s, -yb, R, 178, 20, qq)
        # 车把：往后弯的平把
        top = A3(0, 0, .20)
        for g in (1, -1):
            H_ = bent([top, q(g * .09, -.300, 1.000), q(g * .205, -.215, 1.025), q(g * .262, -.120, 1.010)], 3)
            tube(s, H_, .0105, "chrome", CHROME, 6, mid=True)
            e = H_[-1] - H_[-2]
            e = e / np.linalg.norm(e)
            turned(s, [(.0155, -.10), (.0160, .0), (.0185, .003), (.015, .010), (0, .011)], 8, H_[-1] + e * .01, e, "inner", "#7A5235", occ=.2)
            P1 = H_[-1] - e * .105
            tube(s, [P1 + fwd * .010, P1 + fwd * .038 + e * .02, P1 + fwd * .042 + e * .10], [.006, .0055, .0045], "chrome", CHROME, 5)
            tube(s, bent([P1 + fwd * .02, q(g * .10, -.47, .98), q(g * .03, -.45, .80), (g * .03, -.02, -.10)], 2), .003, "trim", BLACK, 3, caps=False)
        o = q(.125, -.275, 1.030)
        turned(s, [(.024, 0), (.024, .008), (.014, .022), (0, .025)], 10, o, up, "chrome", CHROME, occ=.1)                                # 车铃
        # 前筐：细铁丝编的
        x0, y0, y1, z0, z1 = .165, -.690, -.440, .745, .985
        ring_ = lambda k, z: np.array([q(x, y, z) for x, y in rpoly([(-x0 * k, y0 + (1 - k) * .10), (x0 * k, y0 + (1 - k) * .10), (x0 * k, y1), (-x0 * k, y1)], .035, 2)])
        for k, z, r in ((1.0, z1, .0062), (.965, .905, .0030), (.93, .825, .0030), (.90, z0, .0045)):
            L_ = ring_(k, z)
            tube(s, np.vstack([L_, L_[:1]]), r, "chrome" if r > .004 else "chrome", "#D5D9D9", 4 if r > .004 else 3, caps=False, mid=False)
        A_, C_ = dens(rpoly([(-x0, y0), (x0, y0), (x0, y1), (-x0, y1)], .035, 1), .052)[0], dens(rpoly([(-x0 * .9, y0 + .01), (x0 * .9, y0 + .01), (x0 * .9, y1), (-x0 * .9, y1)], .035, 1), .052)[0]
        n = min(len(A_), len(C_))
        for i in range(n):
            j = i * len(C_) // n
            s.put(K.tube([q(*A_[i * len(A_) // n], z1), q(*C_[j], z0)], .0022, 3, caps=False), "chrome", "#D5D9D9", occ=.1)
        for i in range(5):
            x = (i - 2) * x0 * .34
            s.put(K.tube([q(x, y0 + .012, z0), q(x, y1, z0)], .0022, 3, caps=False), "chrome", "#D5D9D9", occ=.1)
        if not FINE[0]:
            V = np.array([q(x * k_, y, z) for z, k_ in ((z0, .9), (z1, 1.0)) for x, y in ((-x0, y0), (x0, y0), (x0, y1), (-x0, y1))])
            s.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), "trim", "#B9BDB8", mid=True)
        for g in (1, -1):
            tube(s, [q(g * .09, -.60, z0), hub + A3(g * .056, 0, 0)], .0055, "chrome", CHROME, 4)
        hard(s, -.05, .05, *sorted((q(0, y1, .80)[1], 0)), .02, .05, r=.004, mat="metal", col="#8E9290")
        o = q(0, -.665, .700)                                                                     # 筐下的前灯
        turned(s, [(0, -.05), (.024, -.045), (.030, .0), (.030, .008), (.026, .010)], 10, o, fwd, "chrome", CHROME, occ=.15)
        turned(s, [(.027, .006), (.016, .016), (0, .019)], 10, o, fwd, "lampF", WHITE, occ=.05, mid=True)
        tube(s, [o - fwd * .03, q(0, -.60, .745)], .006, "metal", "#8E9290", 4)
        return s
    Rz = np.stack([A3(1, 0, 0), np.cross(ax, A3(1, 0, 0)), ax], 1)
    return dict(steer=(tuple(HP), 0, 0), steerfn=steer, steerR=Rz, seats=[(0, .300, .870)], lampF=(0, .700, -.685), lampR=(0, .53, .88), wheel=(R, w, "", SILVER), wheels=[(0, -yb, R), (0, yb, R)], wy=(-yb, yb), track=0.0, front=[0],
                wheelfn=lambda n: spoked(n, R, w, R - .030, 28, hub=(.020, .040), sr=.0016), doorat=(-.50, .25), col=[(-.14, .14, -.88, .90, .05, .95)])


# ============================================================================ 跑车包 racers：共用部件
MUD, SOOT = K.to_lin("#9A8768"), K.to_lin("#2B2725")


def blotch(P, s=0.0):
    """0–1 的低频斑驳，几道正弦叠出来，跟着位置走。"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    return np.clip(.5 + .28 * np.sin(7.1 * y + 2.3 * np.sin(5.3 * z + s)) + .22 * np.sin(13.7 * y + 9.1 * z + 4.1 * x + s) + .14 * np.sin(23 * z - 17 * x + s), 0, 1)


class Racer(Car):
    """跑车的物体。split=(高度, 材质, 颜色) 和 Car 相反：这个高度以下的漆面换成固定颜色，不跟着染；dirt(P) → (泥灰, 烟熏) 罩在每个外表面顶点上。"""
    dirt = None

    def put(self, p, mat="trim", col=WHITE, j=0.0, k=None, **kw):
        V = p.V @ self.st[-1][0].T + self.st[-1][1] - self.st[0][1]
        if self.split and mat == "paint":
            z, m2, c2 = self.split
            lo = np.array([V[list(f), 2].mean() < z for f in p.F], bool)
            if lo.any():
                L = np.cumsum([0] + [len(f) for f in p.F])
                for sel, m_, c_ in ((lo, m2, c2), (~lo, "paint*", col)):
                    ii = np.where(sel)[0]
                    if len(ii):
                        q = K.Piece(p.V, [p.F[i] for i in ii], p.wear[ii], None if p.uv is None else np.asarray(p.uv)[np.concatenate([np.arange(L[i], L[i + 1]) for i in ii])])
                        self.put(q, m_, c_, j, k, **kw)
                return self
            mat = "paint*"
        if mat.rstrip("*") == "paint" and p.uv is not None and kw.get("nrm") is not None and np.mean(kw["nrm"], 0)[2] > .85:
            p = p.copy()                                                                         # 引擎盖、车顶：笔触放大两倍半，换到贴图里安静的一块，平放着才不像拼起来的木板
            p.uv = p.uv * .4 + A2(3.35, .58)
            k = (1.0 if k is None else k) * (1 - .10 * (1 - blotch(V * .7, 2.0))[:, None] * A3(.8, 1.0, 1.3))
        if self.dirt and mat.rstrip("*") in ("paint", "trim", "metal", "chrome"):
            c, (m, s) = K.to_lin(col), self.dirt(V)
            k = np.ones(len(V)) if k is None else np.broadcast_to(np.asarray(k, float), (len(V), 3) if np.ndim(k) == 2 else (len(V),))
            k = k[:, None] if k.ndim == 1 else k
            k = k * (1 - m[:, None]) + m[:, None] * MUD / c
            k = np.clip(k * (1 - s[:, None]) + s[:, None] * SOOT / c, 0, 3.9)
        return super().put(p, mat, col, j, k, **kw)


def road(ar, y0, y1, ex=(), amt=.80):
    """路上跑出来的脏：门槛、轮拱后面甩起的泥、下巴和车尾的灰；排气口一圈烟熏。ar=[(y, z, R)]，y0/y1 是车头车尾。"""
    def fn(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        n, out = blotch(P), (x > .5) | (y < y0 + .3) | (y > y1 - .35)
        m = np.clip((.38 - z) / .22, 0, 1) ** 1.4 * (.40 + .60 * n)
        for yw, _, R in ar:
            d = y - yw - R * .82
            m = np.maximum(m, np.clip(1 - d / .66, 0, 1) * (d > -.12) * np.clip((.66 - .42 * np.maximum(d, 0) - z) / .34, 0, 1) * (.25 + .75 * n) * (x > .5))
        m = np.maximum(m, np.clip((y - y1 + .30) / .2, 0, 1) * np.clip((.62 - z) / .36, 0, 1) * (.25 + .55 * n))
        m = np.maximum(m, np.clip((y0 + .25 - y) / .2, 0, 1) * np.clip((.42 - z) / .24, 0, 1) * (.20 + .50 * n))
        s = np.zeros(len(P))
        for e in ex:
            s = np.maximum(s, .85 * np.exp(-(np.linalg.norm(P - A3(*e), axis=1) / .15) ** 2))
        return np.clip(m * out * amt, 0, .78), s
    return fn


over = lambda C, d: Chart(lambda a, b: C.P(a, b, d))                                           # 往外抬 d 的一层


def flecks(a, C, P, r, cols, lift=.0016, long=1.5, ang=None, n=5, mat="trim"):
    """崩点、泥点、磨痕：贴着曲面的不规则小片。r=(最小, 最大) 半径，ang 给了就顺着那个方向拉长。"""
    if not FINE[0]:
        return
    for q in P:
        s, t = r[0] + (r[1] - r[0]) * a.rng.uniform() ** 2, a.rng.uniform(0, TAU) if ang is None else ang + a.rng.normal(0, .25)
        th = np.arange(n) * TAU / n + a.rng.uniform(-.3, .3, n)
        e = np.outer(np.cos(th) * s * long, [cos(t), sin(t)]) + np.outer(np.sin(th) * s, [-sin(t), cos(t)])
        u, v = q[0] + e[:, 0], q[1] + e[:, 1]
        a.put(K.Piece(C.P(u, v, lift), [tuple(range(n))]), mat, cols[a.rng.integers(len(cols))], smooth=True, nrm=C.N(u, v), occ=.1)


def drip(a, C, u, z, L, w=.040, d=.30, lean=0.0, n=3):
    """流痕：从 (u, z) 往下淌 L 米，中间深，两边和末端与车漆同色，看不出贴片的边。"""
    if not FINE[0]:
        return
    T_, X_ = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, n + 1), [-1, -.35, .30, 1], indexing="ij")]
    U_, Z_ = u + X_ * w / 2 * (1 - .5 * T_) + lean * T_, z - L * T_
    P = C.P(U_, Z_, .0012)
    f = (np.abs(X_) < .9) * (1 - T_) ** .8 * d * (1 + .25 * np.sin(T_ * 9 + u * 40))
    F = [((i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1, i * 4 + j) for i in range(n) for j in range(3)]
    p = K.Piece(P, F, None, np.stack([U_, Z_], 1)[[i for q in F for i in q]])
    a.put(p, "paint", WHITE, k=shade(P) * (1 - f[:, None] * A3(.85, 1.0, 1.18)), smooth=True, nrm=C.N(U_, Z_), occ=.25)


def steady(*S):
    """顶圈附近的法线按圆角直接算：转角比圆角小的地方差分会翻面，内壁会从车顶戳出去。"""
    for s in S:
        s.N = lambda a, b, e=.004, s=s, f=s.N: np.where((np.asarray(b, float) > s.edge(a) - .006)[..., None], s.dirn(*np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))), f(a, b, e))


def gusset(a, S, seam, w=.018):
    """A 柱根：前脸和侧板在腰线上各走各的，差一两厘米；底下衬一条同色的，盖住那道三角缝。"""
    P = [q for q in seam if q[1] > S.zb - .001][:2]
    P = [(P[0][0] + (P[1][0] - P[0][0]) * t, P[0][1] + (P[1][1] - P[0][1]) * t) for t in (.12, .80)]
    for g in (1, -1) if FINE[0] else ():
        L = dens(fr(P, g), .05, closed=False)[0]
        strip(a, S.flank(g), L, [(w, -.0030), (-.008, -.0030)], "paint", WHITE, closed=False, occ=.3)


def match(L, yd):
    """车头圆角改用前脸上沿那 21 个点（nose 里是 11 个一边），两块板的折线完全重合，翼子板上沿才不裂缝。"""
    u = float(L.us(yd, .8))
    for _ in range(3):
        u = float(L.us(yd, float(L.edge(u))))
    L.rows = lambda step, turn=8: np.linspace(-u, u, 21)


def brow(G, dy, m=.045):
    """前风挡上角的高度：离挡风面往后 dy 处，比顶圈低 m。"""
    z = float(G.edge(0.0)) - m
    for _ in range(9):
        z = float(G.edge(G.us(float(G.f(z)) + dy, z))) - m
    return z


def pillar(S, dy):
    """A 柱接缝的最上一点 (y, z)：始终在挡风面后面 dy，比顶圈低一点，前脸和侧板两边都留得住它。"""
    y = float(S.up.f(float(S.up.edge(0.0)))) + dy
    for _ in range(12):
        y = .5 * y + .5 * (float(S.up.f(topz(S, y))) + dy)
    return y, topz(S, y) - .035


def crest(S, x, m=.02):
    """后窗、尾门上沿的高度：离车尾中线 x 处，比顶圈低 m。"""
    z = float(S.edge(S.U)) - m
    for _ in range(9):
        z = float(S.edge(S.uf(-abs(x), z, True))) - m
    return z


def jamb(a, C, L, step=.16, d=.022):
    """车身这一侧的缝：洞沿往里翻一道边，再垫一条底，斜着看进去才漏不出后面的天。L 是门、盖板的轮廓，和洞同一串点（step 也要和开洞的那块板一样）。"""
    if FINE[0]:
        strip(a, C, dens(cw(L), step * 1.35)[0], [(.0006, -.0006), (0, -d), (-.016, -d - .001)], "trim", "#26292B", occ=.7)


thin = lambda P, s=.08: dens(P, s if FINE[0] else .5)[0]                                      # 洞口和补进去的件先分成同一串点，才没有缝


def kink(P, zb):
    """门的轮廓在腰线那道折的上下各插一点：门、门洞、翻边都跟着折，不会斜着切过去。"""
    return cutz(cutz(np.asarray(P, float), zb - .022)[0], zb + .002)[0] if FINE[0] else P


def spots(rng, n, x0, x1, z0, z1, bias=1.0):
    """随机散点，bias>1 时往 z0 那头挤。"""
    return np.stack([rng.uniform(x0, x1, n), z0 + (z1 - z0) * rng.uniform(0, 1, n) ** bias], 1)


def hp(P, ax, v, s):
    """多边形只留 s·(坐标 − v) ≥ 0 的那边。"""
    out = []
    for p, q in zip(P, np.roll(P, -1, 0)):
        if s * (p[ax] - v) >= -1e-9:
            out.append(p)
        if (p[ax] - v) * (q[ax] - v) < -1e-12:
            out.append(p + (q - p) * (v - p[ax]) / (q[ax] - p[ax]))
    out = np.array(out)
    return out[np.linalg.norm(out - np.roll(out, 1, 0), axis=1) > 1e-5]


def lids(Q, x0, y1):
    """引擎盖轮廓 Q（逆时针）→ 缺了两个前角的盖板、右灯盖、左灯盖。"""
    R = hp(hp(Q, 0, x0, 1), 1, y1, -1)
    top, mid = hp(Q, 1, y1, 1), hp(hp(hp(Q, 1, y1, -1), 0, x0, -1), 0, -x0, 1)
    at = lambda P, x: int(np.argmin(np.abs(P[:, 1] - y1) * 9 - np.sign(x) * P[:, 0]))
    return np.vstack([np.roll(top, -at(top, 1), 0), np.roll(mid, -at(mid, -1), 0)]), R, (R * [-1, 1])[::-1]


def slope(S):
    """车尾的展开：竖向改用弧长（.60 以下就是高度），斜背和尾板上的窗、缝、压条才不会被拉长。to 把 (u, 高度) 换过来，hole 换回去给整片尾板挖洞（先分密，两边才是同一串点）。"""
    z = np.linspace(.60, float(S.edge(S.U)) + .03, 1500)
    s = .60 + np.r_[0, np.cumsum(np.hypot(np.diff(z), np.diff(S.r(z))))]
    zz = lambda b: np.where(np.asarray(b) < .60, b, np.interp(b, s, z))
    C = Chart(lambda a, b: S.fn(a, zz(b)))
    C.to = lambda P: np.stack([P[:, 0], np.where(P[:, 1] < .60, P[:, 1], np.interp(P[:, 1], z, s))], 1)
    C.hole = lambda P: np.stack([P[:, 0], zz(P[:, 1])], 1)
    C.s = lambda q: float(np.interp(q, z, s))
    return C


def popup(a, p, C, L, H, th, face, h, box="#33373A", step=.12, lamps=1):
    """翻灯：车身上挖灯舱，子件 p 上做灯盖、灯盒、方灯。L=[左右灯盖轮廓]，H=(y, z) 转轴，绕 X 转 th（负的）前沿抬起；face=(灯盒左右边界)；灯盒按翻起来的姿态摆。"""
    for P in L:
        panel(p, C, P, (), "paint", step=step, k=1.0, occ=.10, floor=False, dp=.022)
        if not FINE[0]:
            continue
        q = dens(cw(P), .12)[0]
        strip(a, C, q, [(0, 0), (0, -.016), (.004, -.15)], "trim", "#26292B", occ=.6)
        panel(a, C, P, (), "trim", "#26292B", .3, lip=False, off=-.15, occ=.6)
    if not FINE[0]:
        return
    (x0, x1), E = face, L[0][L[0][:, 1] < H[0] - .10]
    E = E[np.argsort(E[:, 0])]
    d = H[0] - .016 - float(np.interp([x0, x1], E[:, 0], E[:, 1]).max())                         # 灯盒前脸不许伸出灯盖
    q = K.rot(th, 0, 0) @ A3(0, -d, float(C.z(x0 * .5 + x1 * .5, H[0] - d)) - H[1])                # 灯盖前沿翻起来以后的位置
    with p.at((0, *H), R=K.rot(-th, 0, 0)):
        for g in (1, -1):
            e = sorted((g * x0, g * x1))
            extr(p, [(q[1] + .010, q[2] - .020), (q[1] + .010, q[2] - .010 - h), (-.03, -.050), (-.01, -.024)], *e, 0, "trim", box, wear=.4)
            hard(p, e[0] + .004, e[1] - .004, q[1] - .004, q[1] + .012, q[2] - .012 - h, q[2] - .018, r=.006, col="#3E4245", wear=.6)
            w = (e[1] - e[0] - .050) / lamps
            for i in range(lamps):
                c = e[0] + .025 + w * (i + .5)
                x_, z_ = (c - w / 2 + .006, c + w / 2 - .006), (q[2] - h + .012, q[2] - .032)
                hard(p, *x_, q[1] - .008, q[1], *z_, r=.004, mat="chrome", col="#8F9596")
                hard(p, x_[0] + .008, x_[1] - .008, q[1] - .013, q[1] - .004, z_[0] + .008, z_[1] - .008, r=.005, mat="lampF", col="#FFF3CF", wear=0)
                for f in (.25, .5, .75):                                                         # 灯玻璃上的竖棱
                    f = x_[0] * (1 - f) + x_[1] * f
                    p.put(T.quad((f - .0016, q[1] - .0135, z_[0] + .014), (f + .0016, q[1] - .0135, z_[0] + .014), (f + .0016, q[1] - .0135, z_[1] - .014), (f - .0016, q[1] - .0135, z_[1] - .014)).box_uv(), "trim", "#A9A48F", occ=.1)


def lens(a, C, H, parts, lift=.005, rim="#26292B", depth=.012, step=.16):
    """小灯：黑框、浅灯腔、一格格有色灯片。parts=[(多边形, 颜色, 材质)]。"""
    if not FINE[0]:
        for P, c, m in parts:
            panel(a, C, P, mat=m, col=c, off=.004, lip=False)
        return
    L = dens(cw(H), step)[0]
    strip(a, C, L, [(.009, 0), (.007, lift), (0, lift), (-.001, -depth)], "trim", rim, wear=(0, .6))
    panel(a, C, inset(L, -.002), mat="trim", col="#1F2224", off=-depth, lip=False, step=.3, occ=.3)
    for P, c, m in parts:
        panel(a, C, P, (), m, c, step, off=lift * .4, lip=False, occ=.1)


def arm(a, q, st, mat, col, t=.020, flat=.62, k=None):
    """轮辐：st=[(半径, 半宽, 往外多少)]，截面是带斜边的平顶。q 是方位角。"""
    d, s = A3(0, cos(q), sin(q)), A3(0, -sin(q), cos(q))
    V = np.array([d * r + s * w * f + A3(x + dx, 0, 0) for r, w, x in st for f, dx in ((-1, -t), (-flat, 0), (flat, 0), (1, -t))])
    F = [(i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1) for i in range(len(st) - 1) for j in range(3)]
    if np.cross(V[F[1][1]] - V[F[1][0]], V[F[1][2]] - V[F[1][0]])[0] < 0:
        F = [f[::-1] for f in F]
    a.put(K.Piece(V, F, [.35, .1, .35] * (len(st) - 1)), mat, col, occ=.25, k=None if k is None else np.repeat(np.asarray(k, float), 4, 0))


DUST = A3(.62, .47, .34)                                                                        # 刹车粉：偏铁锈的褐


def alloy(name, R, w, kind, rim=.66, col=SILVER, lip="#D9DBD8", bolts=5, n=18, seed=41):
    """跑车的轮：轮胎用 wheel()，里面换成深唇、刹车盘和各家轮辐，轮辐根部积着刹车粉。"""
    a = wheel(name, R, w, "", rim, col, n, seed)
    if not FINE[0]:
        return a
    b, ri = w / 2, R * rim
    face = lambda prof, c, mt="trim", m=n, k=None: turned(a, prof, m, (0, 0, 0), (1, 0, 0), mt, c, occ=.3, **({} if k is None else dict(k=np.repeat(np.asarray(k, float), m, 0))))
    face([(ri * 1.02, b * .84), (ri * 1.012, b * .95), (ri * .955, b * .94), (ri * .925, b * .66), (ri * .885, -b * .77)], lip, "chrome", k=[[1, 1, 1], [1, 1, 1], [1, 1, 1], [.86, .80, .74], DUST * .8])
    face([(ri * .66, -b * .16), (ri * .66, -b * .08), (ri * .30, -b * .08)], "#9A9792", "metal", 14, [[.7, .6, .5], [1, .97, .94], [.75, .60, .48]])
    dk, md, lt = DUST * .92, A3(.86, .78, .70), A3(1, 1, 1)
    if kind == "eight":                                                                          # 八辐：根部宽、腰细、到圈上又张开
        for i in range(8):
            arm(a, i * TAU / 8 + TAU / 16, [(ri * .24, ri * .088, b * .40), (ri * .55, ri * .064, b * .40), (ri * .80, ri * .088, b * .50), (ri * .945, ri * .185, b * .60)], "trim", col, .026, k=[dk, md, lt, md])
        hub, nr = .33, .215
    elif kind == "five":                                                                         # 五辐：双股，中间一道槽
        for i in range(5):
            for s in (-1, 1):
                arm(a, i * TAU / 5 + pi / 2 + s * .15, [(ri * .20, ri * .085, b * .46), (ri * .58, ri * .085, b * .50), (ri * .94, ri * .105, b * .72)], "trim", col, .026, k=[dk, md, lt])
        hub, nr = .30, .190
    else:                                                                                        # 多辐：十二根细的
        for i in range(12):
            arm(a, i * TAU / 12, [(ri * .20, ri * .050, b * .52), (ri * .60, ri * .042, b * .56), (ri * .95, ri * .062, b * .70)], "trim", col, .022, k=[dk, md, lt])
        hub, nr = .30, .195
    face([(ri * hub, b * .12), (ri * hub, b * .44), (ri * (hub - .04), b * .50), (ri * .12, b * .50), (ri * .11, b * .64), (0, b * .66)], col, m=10, k=[dk, dk, md, md, lt, lt])
    for i in range(bolts):
        q = (i + .5) * TAU / bolts
        turned(a, [(.010, 0), (.008, .012), (0, .013)], 4, (b * .50, ri * nr * cos(q), ri * nr * sin(q)), (1, 0, 0), "chrome", CHROME, occ=.2)
    return a


def flare(a, C, g, y, z, R, z0, w=.046, h=.016, mat="trim", col="#3B3F42"):
    """轮眉：扣在轮拱外沿的一圈。"""
    e = azz(z0, z, R)
    strip(a, C, fr(arcp(y, z, R, 180 - e, e, 14 if FINE[0] else 5), g), [(w, 0), (w * .84, h * .85), (.002, h), (-.003, -.02)], mat, col, closed=False, ends=True, occ=.3, wear=(.4, .3, .7), mid=True)


def sill(a, C, g, y0, y1, z, w=.105, h=.030, mat="trim", col="#3B3F42"):
    """侧裙：门槛外面那条，下沿外撇。"""
    strip(a, C, dens(fr([(y0, z), (y1, z)], g), .22 if FINE[0] else .9, closed=False)[0], [(w / 2, 0), (w * .30, h * .55), (-w * .30, h), (-w / 2, h * .8), (-w / 2, -.03)], mat, col, closed=False, ends=True, occ=.35, wear=(.2, .7, .5), mid=True)


def spoiler(a, S, z, x1, prof, mat="trim", col="#3B3F42", n=9, taper=.35, off=0.0, mid=True, wear=.5, smooth=False):
    """顺着车尾弧线的一条尾翼。prof=[(离车尾多远, 比 z 高多少)] 是截面，两头按 taper 收薄。"""
    x = np.linspace(-x1, x1, n if FINE[0] else 5)
    y = S.ye(np.abs(x), np.full(len(x), z), True) + off
    s = 1 - taper * np.abs(x / x1) ** 4
    p = PG.loft([np.array([(x[i], y[i] + u * s[i], z + v * s[i]) for u, v in prof]) for i in range(len(x))])
    p.wear[:] = np.where(np.arange(len(p.F)) % len(prof) == 0, wear, 0)
    p.uv = None
    a.put(p, mat, col, occ=.25, mid=mid, smooth=smooth)


def tailpipe(a, p, r=.045, L=.20, tilt=.06, col="#C9C6BE", hue=("#8E7F8C", "#A98F6C")):
    """大口径排气尾段：外筒、卷边、里面熏黑；根部一圈烧蓝。"""
    d = unit(A3(0, cos(tilt), sin(tilt)))
    turned(a, [(r * .78, -L * 1.5), (r * .80, -L), (r, -L * .92), (r, -L * .45), (r, 0), (r * .92, .003), (r * .86, -.004)], 12, p, d, "chrome", col, occ=.3, mid=True, k=np.repeat(np.array([K.to_lin(hue[0]), K.to_lin(hue[0]) * 1.1, K.to_lin(hue[1]), K.to_lin(col), K.to_lin(col) * .75, K.to_lin(col) * .45, K.to_lin(col) * .25]) / K.to_lin(col), 12 if FINE[0] else 5, 0))
    turned(a, [(r * .86, -.004), (r * .84, -L * .6), (0, -L * .62)], 12, p, d, "trim", "#1E1C1B", occ=.5)


def bucket(a, x, y, z, col="#34383B", pad="#A83E34", shell="#2B2E31", belt=None, rail=None, hs=1.0):
    """桶形座椅：一整片壳，两侧包起来，肩部有翼；中间三块软垫，四点式安全带。髋点在 (x, y, z)。"""
    if not FINE[0]:
        return
    c = np.array([(-.340, .030), (-.20, .000), (-.04, -.028), (.070, -.020), (.135, .060), (.185, .25), (.232, .45), (.270, .60), (.300, .73), (.316, .82)])
    c[4:, 1] = .060 + (c[4:, 1] - .060) * hs                                                     # 矮车把靠背压低
    W = [.222, .232, .238, .236, .236, .252, .262, .205, .140, .112]
    H = [.045, .085, .105, .105, .095, .105, .110, .050, .018, .008]
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    s_ /= s_[-1]
    cy, cz, cw_, ch_ = (Line(np.stack([s_, q], 1), .03) for q in (c[:, 0], c[:, 1], W, H))

    def at(u, v, o=0.0):
        t = 2 * np.asarray(u, float) - 1
        ty, tz = cy(v + .01) - cy(v - .01), cz(v + .01) - cz(v - .01)
        q = np.hypot(ty, tz)
        o = o + ch_(v) * np.abs(t) ** 3.2
        return np.stack([x + cw_(v) * t * (1 - .06 * np.abs(t) ** 5), y + cy(v) - tz / q * o, z + cz(v) + ty / q * o], -1)
    thin = lambda u, v: at(u, v, -.045 * (1 - np.abs(2 * np.asarray(u, float) - 1) ** 4) * np.clip(np.sin(pi * np.clip(v, 0, 1)), 0, 1) ** .35)
    n = (8, 12, 6, 8) if belt else (6, 9, 4, 6)                                                  # 副驾那张看得少，省一点
    sheetp(a, at, *n[:2], "inner", col, cell="tweed", occ=.4)
    sheetp(a, thin, *n[2:], "inner", shell, flip=True, occ=.3)
    for v0, v1, w in ((.04, .30, .15), (.44, .66, .135), (.84, .97, .085)):
        sheetp(a, lambda u, v: at(.5 + (u - .5) * w * 2 / cw_(v0 + (v1 - v0) * v) * .98, v0 + (v1 - v0) * v, .020 * np.clip(np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * 9, 0, 1) + .002), 6, 5, "inner", pad, cell="tweed", occ=.2)
    for g in (-1, 1) if belt else ():
        sheetp(a, lambda u, v: at(.5 + g * (.17 - .04 * v) + (u - .5) * .095, .74 - .46 * v, .030 + .012 * np.sin(v * pi)), 1, 6, "inner", belt, occ=.2)
        sheetp(a, lambda u, v: at(.5 + g * (.46 - .42 * v), .30 - (u - .5) * .055, .026 + .020 * np.sin(v * pi)), 1, 4, "inner", belt, occ=.2, flip=g > 0)
    o = at(np.array([.5]), np.array([.285]), .040)[0]
    if belt:
        turned(a, [(.030, 0), (.028, .012), (.012, .016), (0, .016)], 8, o, (0, -.5, 1), "chrome", CHROME, occ=.2)
    if rail is not None:
        for g in (-1, 1):
            hard(a, x + g * .16 - .018, x + g * .16 + .018, y - .28, y + .16, rail, z - .06, r=0, mat="inner", col="#3E4245")


def pod(a, p, r=.040, d=(0, 1, .22), cell="dial"):
    """仪表台上加装的单表。"""
    if not FINE[0]:
        return
    d = unit(A3(*d))
    turned(a, [(r * .55, -.055), (r, -.030), (r, .010), (r * .93, .012), (r * .92, .002)], 12, p, d, "inner", "#2E3235", occ=.2)
    x0, y0, x1, y1 = CELL[cell]
    t = np.arange(12) * TAU / 12
    ex = unit(np.cross(A3(0, 0, 1), d))
    ey = np.cross(d, ex)
    q = K.Piece(A3(*p) + d * .003 + np.outer(np.cos(t) * r * .93, ex) + np.outer(np.sin(t) * r * .93, ey), [tuple(range(12))])
    q.uv = np.stack([(x0 + x1) / 2 + .205 * np.cos(t), (y0 + y1) / 2 + .205 * np.sin(t)], 1)
    a.put(q, "inner", "#FFFFFF", cell=cell, keep=True, occ=.1)


def strap(a, p, col="#C03A2C", w=.030, L=.085, d=-1):
    """拖车带：保险杠上垂下来的一小条织带。"""
    if FINE[0]:
        x, y, z = p
        V = [(x + s * w / 2, y + d * o, z - q) for o, q in ((0, 0), (.022, .012), (.026, .040), (.018, L)) for s in (-1, 1)]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if d > 0 else (2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3) for i in range(3)]
        q = K.Piece(V, F).box_uv()
        a.put(q, "inner", col, cell="canvas", occ=.2)
        a.put(K.Piece(q.V, [f[::-1] for f in F]), "inner", col, cell="canvas", occ=.2)


# ============================================================================ 八六：八十年代两厢小跑车
def Hachi(a, d):
    """4.205 × 1.625 × 1.335，轴距 2.40：楔形车头、翻灯、方正掀背；上白（可染色）下黑，黑保险杠、黑轮眉、黑侧裙。"""
    zb, zs, RB = .860, .525, "#33373A"
    a.split = d.split = (zs, "trim", "#2C2F32")
    ar = [(-1.20, .289, .338), (1.20, .289, .338)]
    ex = (.47, 2.235, .235)
    a.dirt = d.dirt = road(ar, -1.975, 2.23, [ex])
    L = Skin(shoulder([(.18, .748), (.26, .782), (.40, .797), (.50, .8125), (.58, .8125), (.70, .806), (.86, .792)], zb, .038, .03),
             [(.18, -1.880), (.25, -1.930), (.38, -1.945), (.54, -1.940), (.57, -1.920), (.64, -1.895), (.75, -1.850)], [(.18, 2.08), (.28, 2.150), (.50, 2.185), (.57, 2.182), (.74, 2.172), (.79, 2.158), (.86, 2.138)],
             cf=.25, cr=[(.5, .21), (.86, .17)], nf=3.2, nr=3.6, bow=.016, cap=Cap([(-2.05, .650), (-1.88, .676), (-1.5, .748), (-1.1, .816), (-.78, .864), (-.66, .878), (0, .884)], .018, .74, soft=.08), rad=.038)
    G = Skin([(.86, .754), (.90, .738), (1.20, .616), (1.30, .572)], [(.86, -.800), (.90, -.735), (1.21, -.225), (1.30, -.105)], [(.86, 2.138), (.890, 2.105), (.912, 2.030), (.932, 1.860), (1.06, 1.420), (1.22, .930), (1.30, .690)],
             cf=[(.86, .15), (1.0, .21), (1.3, .20)], cr=.17, nf=3.2, nr=3.6, bow=.016, cap=Cap([(-.3, 1.268), (-.05, 1.306), (.25, 1.331), (.55, 1.334), (.80, 1.318), (1.1, 1.285)], .020, .56), rad=.046, soft=.035, zref=1.0, ymh=(L.ym, L.yh))
    S = duo(L, G, zb)
    steady(G, S)
    yf, ux, ug = G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.675
    match(L, yd)
    seamF = [onarc(ar[0], 38), (yd, .56), (yd, .75), (yd, zb), (float(yf(.96)) + .105, .96), (float(yf(1.18)) + .100, 1.18)]
    seamF.append(pillar(S, .085))
    seamR = [onarc(ar[1], 50), (1.62, .60), (2.01, .62), (2.01, .845), (1.93, .905), (1.74, .940), (1.33, 1.060), (.84, 1.222), (.62, 1.290)]
    zt, zc = float(G.edge(0.0)) - .026, brow(G, .062)                                                                # 风挡上沿要留在顶圈下面
    ws = rpoly(sym(G, [("x", 0, .892), ("y", float(yf(.900)) + .075, .900), ("y", float(yf(zc)) + .062, zc), ("x", 0, zt)]), [0, .045, .045, 0, .045, .045], 3)
    # 车头开口：引擎盖下面的黑缝、灯盖下的暗色面板、转角的橙灯
    slot = thin(rpoly(sym(L, [("x", 0, .564), ("x", .676, .564), ("x", .676, .624), ("x", 0, .626)]), .008))
    smk = two(L, [("x", .360, .566), ("x", .672, .566), ("x", .672, .622), ("x", .360, .622)], .008)
    cor = [thin(h) for h in two(L, [("x", .690, .566), ("y", -1.675, .572), ("y", -1.690, .620), ("x", .690, .622)], .010)]
    low = rpoly(sym(L, [("x", 0, .232), ("x", .50, .232), ("x", .54, .330), ("x", 0, .330)]), .02)
    fdoor = kink(rpoly([(-.600, .235), (.640, .235), (.640, 1.212), (-.060, 1.200), (-.590, .915), (-.640, .850), (-.640, .47)], [.05, .05, .045, .07, .03, .04, .09], 3), zb)
    fw = thin(rpoly([(-.530, .888), (.560, .888), (.560, 1.178), (-.050, 1.168), (-.525, .914)], [.012, .02, .022, .05, .02], 3), .18)
    qw = thin(rpoly([(.690, .892), (1.590, .918), (1.50, .960), (1.02, 1.108), (.755, 1.178), (.690, 1.178)], [.02, .035, .03, .10, .03, .02], 3), .18)
    T_ = slope(S)
    gate = thin(rpoly(T_.to(sym(S, [("x", 0, .765), ("x", .640, .765), ("x", .640, .895), ("x", .625, .925), ("x", .505, crest(S, .505, .030)), ("x", 0, crest(S, 0))], True)), [0, .03, .03, .06, .07, 0, .07, .06, .03, .03], 3), .11)
    bw = thin(rpoly(T_.to(sym(S, [("x", 0, .952), ("x", .545, .948), ("x", .445, crest(S, .445, .060)), ("x", 0, crest(S, 0, .048))], True)), [0, .05, .06, 0, .06, .05], 3), .14)
    tl = [thin(h) for h in two(S, [("x", .335, .598), ("y", 2.045, .598), ("y", 2.045, .742), ("x", .335, .742)], .012, True)]
    gar = rpoly(sym(S, [("x", 0, .598), ("x", .325, .598), ("x", .325, .742), ("x", 0, .742)], True), .010)
    bk = dict(bump=("trim", "#33373A"))
    Q = nose(a, S, .18, .552, ar[0], yd, seamF, ws, hb=[low], hf=[slot, *cor], step=.16, lid=(.048, .024, .040), hood=False, **bk)
    van(a, S, .18, .552, .585, ar, seamF, seamR, hb=((), [T_.hole(gate), *tl, gar]), hs={g: [fk(fdoor, g), fk(qw, g)] for g in (1, -1)}, xi=.46, nose=False, step=.16, wellcol="#3B3F42", archlip=("trim", RB), rows=(.62, zb + .002, .905), **bk)
    gusset(a, S, seamF, .010)
    # 引擎盖和翻灯
    p = Racer(a.name + "_Pop", 77) if FINE[0] else a
    p.dirt = a.dirt
    top, *lid = lids(Q, .372, -1.600)
    panel(a, L.cap, top, (), "paint", step=.15, k=1.0, occ=.10, wear=.7)
    jamb(a, L.cap, Q)
    H, th = (-1.612, float(L.cap.z(.52, -1.612)) - .012), -.80
    popup(a, p, L.cap, lid, H, th, (.388, .652), .142)
    window(a, G, ws, seal=.018, frame="#26292B")
    strip(a, L, cw(slot), [(.03, -.034), (-.012, -.036)], "trim", "#1F2224", occ=.6)
    grille(a, L, slot, 2, .035, bar=(.007, .006), col=("trim", "#4A4E51"))
    for h in smk:
        panel(a, L, h, mat="trim", col="#1F2224", off=-.001, gap=0, ch=.004, dp=.03, floor=False, step=.2, occ=.2, wear=.5)
    for h in cor:
        lens(a, L, h, [(inset(h, .006), "#D9822F", "trim")], step=.06)
    grille(a, L, low, 3, .05, bar=(.012, .008), col=("trim", "#4A4E51"))
    # 前保险杠：一条鼓出来的杠，里头嵌格栅和转向灯
    B = over(L, .030)
    e0, e1 = (float(L.us(ar[0][0] - math.sqrt((ar[0][2] + .010) ** 2 - (z - ar[0][1]) ** 2), z)) for z in (.402, .548))
    ub = np.linspace(-1, 1, 17 if FINE[0] else 7)
    bar_ = np.vstack([np.stack([ub * e0, np.full(len(ub), .402)], 1), np.stack([ub[::-1] * e1, np.full(len(ub), .548)], 1)])
    gr = rpoly(sym(L, [("x", 0, .432), ("x", .335, .432), ("x", .335, .500), ("x", 0, .500)]), .008)
    turn = [thin(h) for h in two(L, [("x", .352, .428), ("x", .690, .428), ("x", .690, .504), ("x", .352, .504)], .010)]
    panel(a, B, bar_, [gr, *turn] if FINE[0] else (), "trim", "#383C3F", step=.12, gap=0, ch=.012, dp=.034, wear=.9, floor=False, occ=.2)
    if FINE[0]:
        grille(a, B, gr, 3, .035, bar=(.008, .006), col=("trim", "#5B6063"))
        for h, g in zip(turn, (1, -1)):
            sp = lambda x0, x1: rpoly([(g * ux(x, .46), z) for x, z in ((x0, .437), (x1, .437), (x1, .495), (x0, .495))], .006)
            lens(a, B, h, [(sp(.361, .515), "#D9822F", "trim"), (sp(.519, .681), "#E6E3D8", "trim")])
            for x in (.40, .44, .48, .56, .60, .64):
                seam(a, over(B, .001), [(g * ux(x, .46), .442), (g * ux(x, .46), .490)], .003, "#8E7A5A" if x < .52 else "#A9A79C")
    q = np.linspace(-1, 1, 15 if FINE[0] else 7)
    ul = float(L.us(ar[0][0] - math.sqrt(ar[0][2] ** 2 - (.205 - ar[0][1]) ** 2) - .012, .205))
    strip(a, L, np.stack([q * ul, np.full(len(q), .205)], 1), [(.034, 0), (.012, .034), (-.016, .040), (-.024, .020), (-.022, -.02)], "trim", "#3E4245", closed=False, ends=True, wear=(.3, .9, .6), mid=True)
    plate(a, (0, float(L.f(.33)) - .036, .345), kind="plateW", tilt=-.05)
    hard(a, -.19, .19, float(L.f(.33)) - .026, float(L.f(.33)) + .01, .285, .300, r=0, col="#33373A")
    strap(a, (-.60, float(L.ye(.60, .27)) - .004, .285))
    wiper(a, G, (ug(-.47, .897), .900), (ug(-.20, .985), .985), .50, .08)
    wiper(a, G, (ug(.13, .897), .900), (ug(.38, .985), .980), .44, .04)
    for x in (-.24, .24):                                                                        # 喷水嘴
        hard(a, x - .012, x + .012, -.86, -.835, float(L.cap.z(x, -.85)) - .002, float(L.cap.z(x, -.85)) + .010, r=.003, col=BLACK)
    # 两侧
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, fdoor, fw, .455, .775, g < 0, (-.60, .64, .235, .86), winkw=dict(seal=.020, frame="#26292B", trim="#3E4245"), cardkw=dict(crank=g < 0, speaker=g < 0, col="#4A4E51", pad="#5B5F62"), hkw=dict(w=.12), step=.16, rows=(.62, zb + .002), lin="#4A4E51")
        if g > 0:
            jamb(a, C, fk(fdoor, g))
        window(a, C, fk(qw, g), seal=.026, frame="#26292B", trim="#3E4245", step=.16)
        turned(t, [(.011, 0), (.010, .004), (0, .005)], 7, fo(C, g, .505, .728), C.N(A2(g * .505), A2(.728))[0], "chrome", CHROME)
        for t_, y0, y1 in ((a, -.905, yd + .004), (a, yd + .012, -.652), (t, -.628, .628), (a, .652, .905)):      # 黑色防擦条压着换色线，下面一道车身色细条
            rib(t_, C, fr([(y0, .525), (y1, .525)], g), .042, .013, "trim", "#383C3F", wear=.7)
            y0, y1 = (max(y0, -.862), min(y1, .866))
            rib(t_, C, fr([(y0, .481), (y1, .481)], g), .030, .007, "paint*", WHITE)
        for y, z, R in ar:
            flare(a, C, g, y, z, R, .20 if y > 0 else .24)
        sill(a, C, g, -.858, .858, .232)
        m = fo(C, g, -.50, .925)
        mirror(t, m + A3(g * .130, -.035, .018), g, .170, .110, .105, arm=((-g * .125, .035, -.030), (-g * .05, .01, -.03)), col=("trim", "#33373A"), yaw=.15)
        panel(t, C, fk(rpoly([(-.545, .884), (-.400, .884), (-.400, .945), (-.455, .945)], .008), g), mat="trim", col="#2C2F32", lip=False, off=.006, step=.2)
    # 车尾
    panel(a, T_, gate, [bw], step=.125, rows=[T_.s(q) for q in (zb + .002, .895, .92)], occ=.2, wear=.7)
    jamb(a, T_, gate)
    window(a, T_, bw, seal=.034, frame="#26292B", trim="#3E4245", step=.16)
    prof = [(-.085, .002), (-.030, .030), (.020, .046), (.034, .040), (.018, .022), (-.010, -.004)]
    spoiler(a, S, .898, .660, prof, off=-.012)
    for h, g in zip(tl, (1, -1)):
        lo, hi = h[:, 0].min(), h[:, 0].max()
        o = (lo, hi) if g > 0 else (hi, lo)                                                      # g>0 一侧的 lo 朝外
        sp = lambda p, q, z0, z1: thin(rpoly([(o[0] + (o[1] - o[0]) * v, z) for v, z in ((p, z0), (q, z0), (q, z1), (p, z1))], .005), .06)
        lens(a, S, h, [(sp(.015, .985, .699, .737), "#FFFFFF", "lampR"), (sp(.575, .985, .603, .692), "#FFFFFF", "lampR"), (sp(.015, .375, .603, .692), "#D07A2C", "trim"), (sp(.390, .560, .603, .692), "#E2DFD4", "trim")], lift=.010, depth=.010, step=.10)
        for z in (.626, .648, .670):
            seam(a, over(S, .006), [(o[0] + (o[1] - o[0]) * .60, z), (o[0] + (o[1] - o[0]) * .97, z)], .005, "#5A211D", .3)
    panel(a, S, gar, mat="trim", col="#2C2F32", lip=False, off=-.012, step=.25, occ=.3)
    strip(a, S, dens(cw(gar), .3)[0], [(.004, .006), (0, .006), (0, -.014)], "trim", "#3E4245", wear=(.5,))
    panel(a, S, [(S.U - .31, .706), (S.U + .31, .706), (S.U + .31, .734), (S.U - .31, .734)], mat="trim", col="#8E2F28", off=-.004, dp=.008, gap=0, floor=False, step=.3, occ=.1)
    plate(a, (0, float(S.r(.65)) + .014, .673), True, "plateW", tilt=.03)
    turned(a, [(.016, 0), (.015, .005), (.006, .006), (0, .004)], 10, S.P(A2(S.U), A2(.815))[0], S.N(A2(S.U), A2(.815))[0], "chrome", CHROME)
    BR = over(S, .042)
    e0, e1 = (float(S.us(ar[1][0] + math.sqrt((ar[1][2] + .010) ** 2 - (z - ar[1][1]) ** 2), z)) for z in (.400, .584))
    f = lambda e, z: np.stack([S.U + ub * (S.U - e), np.full(len(ub), z)], 1)
    panel(a, BR, np.vstack([f(e0, .400), f(e1, .584)[::-1]]), (), "trim", "#383C3F", step=.13, gap=0, ch=.014, dp=.048, wear=.9, floor=False, occ=.2)
    rib(a, BR, f(e0 + .06, .482)[1:-1], .012, .005, "trim", "#26292B", step=.3)
    wiper(a, T_, (S.U + .02, T_.s(.948)), (S.U - .15, T_.s(.948) + .13), .34, .05)
    tailpipe(a, ex)
    a.split = None
    roof(a, S, step=.25, lining="#8D8A83")
    turned(a, [(.013, 0), (.012, .010), (.007, .013), (.006, .024), (0, .026)], 7, (0, .60, 1.330), (0, 0, 1), "trim", BLACK)                 # 车顶天线座，天线收着
    # 车里
    z = .19
    cabin(a, S, z, -.80, 2.03, [ws, T_.hole(bw)] + [fu(S.up, qw, g) for g in (1, -1)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#8D8A83", "#4A4E51", y=.665)
    floor(a, S, z, -.86, 1.98, col="#3E4245")
    wall(a, S, -.84, .18, .82, 1, .04, "#33373A")
    wall(a, S, 1.36, z, .84, -1, .05, "#43474A")
    floor(a, S, .835, 1.34, 2.04, .05, "#43474A", "tweed")
    dash(a, S, -.72, .72, -.37, .862, -.72, -.345, "#43484B", "#303437", h=.40, gauge=(.34, .115), accent="#2B2F32")
    pod(a, (-.075, -.42, .912), .040)
    hard(a, -.13, .13, -.45, .62, z, .42, r=.03, mat="inner", col="#3B3F42")
    hard(a, -.10, .10, .22, .56, .42, .50, r=.025, mat="inner", col="#4A4E51")
    lever(a, .0, -.10, .42, .17, (.045, .0), knob="#E6E2D6", r=.022)
    tube(a, [(-.075, .10, .43), (-.075, .22, .475), (-.075, .30, .50)], [.010, .012, .014], "trim", "#2C2F32", 6)
    pedals(a, -.345, -.52, z, 3)
    bucket(a, -.345, .25, .420, belt="#B23A30", rail=z)
    bucket(a, .345, .25, .420, pad="#4E5356", rail=z)
    soft(a, -.54, .54, .69, 1.11, z, .46, r=.04, col="#43484B", cell="tweed", skip="z-")
    with a.at((0, 1.065, .43), R=K.rot(-.42, 0, 0)):
        soft(a, -.54, .54, 0, .11, 0, .33, r=.04, col="#43484B", cell="tweed", skip="z-")
    for x in (-.345, .345):
        with a.at((x, -.10, 1.222), R=K.rot(.08, 0, 0)):
            hard(a, -.17, .17, -.006, .13, -.010, .008, r=.006, mat="inner", col="#8D8A83")
    cabin_mirror(a, -.22, 1.165, w=.21)
    under(a, .68, -1.88, 2.06, .20, [(-1.20, .289, .55), (1.20, .289, .55)], pipe=.42, S=S)
    hachi_wear(a, d, p, S, L, G, T_, ar, fdoor)
    return dict(hinge=(-float(S.xs(-.62, .7)) + .035, -.615, .235), open=1.05, steer=((-.345, -.135, .775), 20, .176), sw=dict(col="#26292B", pad="#33373A", dish=.075, hub=.046), seats=[(-.345, .25, .430), (.345, .25, .430)], lampF=(.520, H[1] + .075, H[0] - .245), lampR=(.56, .67, float(S.ye(.56, .67, True)) + .012), wheel=(.289, .195, "", SILVER), wy=(-1.20, 1.20), track=1.355,
                wheelfn=lambda n: alloy(n, .289, .195, "eight", .69, "#8B9091", bolts=4), subs=[("_Pop", p, (0, *H), th)], exhaust=[(ex[0], ex[1] + .02, ex[2])],
                col=[(-.80, .80, -1.97, 2.22, .12, .87), (-.62, .62, -.45, 1.45, .87, 1.33)])


def hachi_wear(a, d, p, S, L, G, T_, ar, door):
    """使用痕迹：车头崩点、排水槽流痕、油箱盖和门把周围的磨痕、轮拱后的泥点、几处小锈。"""
    if not FINE[0]:
        return
    r, keep = np.random.default_rng(86), (a.split, d.split)
    a.split = d.split = None
    chip, mud = ["#B3AB9C", "#A19A8D", "#8F877A", "#A98B70"], ["#8A7658", "#9A8768", "#77664B"]
    u = float(L.uf(.62, .60))
    flecks(a, over(L, .031), spots(r, 26, -u, u, .505, .542), (.003, .0075), ["#9A958B", "#8A857C", "#A9A499"])
    flecks(a, L, spots(r, 16, -u, u, .625, .640), (.003, .006), chip)
    flecks(a, L.cap, [(x, y) for x, y in spots(r, 30, -.35, .35, -1.80, -1.30, 2.6)], (.0025, .006), chip)
    for x, y in spots(r, 16, .40, .64, -1.80, -1.65, 1.5):
        flecks(p, L.cap, [(x * (1 if r.random() < .5 else -1), y)], (.003, .006), chip)
    flecks(a, G, spots(r, 8, -.50, .50, float(G.edge(0.0)) - .012, float(G.edge(0.0)) - .002), (.003, .006), chip)
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        for y, _, R in ar:                                                                       # 轮子甩起来的泥点
            q = spots(r, 20, y + R + .055, y + R + .52, .27, .60, 1.7)
            q = q[(q[:, 1] < .63 - (q[:, 0] - y - R) * .5) & ((q[:, 0] < .60) | (q[:, 0] > .66)) & (q[:, 0] < 1.95)]
            for y1, z1 in q:
                t_ = t if -.60 < y1 < .62 and inside(np.array([[y1, z1]]), [door])[0] else a
                if y > 0 or abs(y1 + .64) > .03:
                    flecks(t_, over(C, .030 if .185 < z1 < .285 and y < 0 else .0135 if .455 < z1 < .55 and y < 0 else .043 if z1 < .56 and z1 > .40 and y > 0 else .0), [(g * y1, z1)], (.003, .015), mud, long=2.0, ang=g * -.35)
        drip(t, C, g * .455, .742, .15, .075, .20)                                                # 门把下面
        drip(t, C, g * -.47, .868, .20, .045, .26)                                                # 后视镜根
        drip(t, C, g * .52, .872, .17, .030, .20)
        drip(a, C, g * .72, .872, .24, .045, .24)                                                 # 侧窗下角
        drip(a, C, g * 1.52, .898, .22, .050, .28)
        drip(a, L, g * float(L.us(-.725, .80)), .800, .19, .040, .22)                             # 风挡排水槽出口
        flecks(t, C, [(g * y1, z1) for y1, z1 in spots(r, 7, .37, .55, .742, .762)], (.002, .004), ["#BDB9B0", "#A9A59B"], long=5, ang=0)
        flecks(t, C, [(g * (.634), z1) for z1 in (.60, .67, .80)], (.003, .006), chip, long=2.2, ang=pi / 2)                  # 门边磕碰
        flecks(a, over(C, .017), [(g * (ar[1][0] + (R + .012) * cos(q)), ar[1][1] + (R + .012) * sin(q)) for q, R in ((.5, .338), (.9, .338), (2.2, .338), (2.6, .338))], (.004, .007), ["#6B6E6F", "#7C7F80"], long=3, ang=.8)
        flecks(a, C, [(g * y1, z1) for y1, z1 in ((1.565, .60), (1.72, .575), (-.80, .57), (-1.60, .575))], (.004, .008), ["#8C5A3A", "#9C6A46"], long=1.4)
    C = S.flank(-1)                                                                              # 油箱盖在驾驶侧后轮拱上方
    f = rpoly([(1.475, .575), (1.640, .575), (1.640, .745), (1.475, .745)], .022, 3)
    q = fk(f, -1)[::-1]
    strip(a, C, dens(cw(q), .06)[0], [(.0035, .0018), (-.0035, .0018)], "trim", "#5C5A55", occ=.1)
    flecks(a, C, [(-y1, z1) for y1, z1 in ((1.462, .67), (1.458, .64), (1.468, .70), (1.55, .762), (1.655, .66), (1.50, .69), (1.49, .65))], (.002, .0045), ["#BDB9B0", "#A9A59B", "#8E8A81"], long=4, ang=pi / 2)
    drip(a, C, -1.555, .575, .035, .10, .30)
    drip(a, C, -1.590, .742, .16, .060, .24)
    for x in (-.50, .46):                                                                        # 后风挡下角、尾门边
        drip(a, T_, S.U + x, T_.s(.905), .13, .050, .26)
    flecks(a, over(S, .043), [(S.U + x, z) for x, z in spots(r, 12, -.70, .70, .556, .578)], (.003, .007), ["#9A958B", "#A9A499"], long=2.4, ang=0)
    a.split, d.split = keep


# ============================================================================ 七号：九十年代低趴双座跑车
def Nana(a, d):
    """4.28 × 1.76 × 1.23，轴距 2.425：圆润的长鼻子、翻灯、驼背车顶、大弧面后窗、贯穿尾灯、矮尾翼、五辐轮。整车一色，可染。"""
    zb, RB = .800, "#2C2F32"
    ar = [(-1.2125, .316, .358), (1.2125, .316, .358)]
    ex = (-.46, 2.130, .225)
    a.dirt = d.dirt = road(ar, -2.155, 2.125, [ex], .72)
    hip = lambda y, z: np.clip((zb - .03 - z) / .30, 0, 1) * (.014 * np.exp(-((y - 1.25) / .42) ** 2) + .008 * np.exp(-((y + 1.2) / .40) ** 2) - .040 * np.exp(-((y - .02) / .52) ** 2))
    L = Skin(shoulder([(.14, .800), (.22, .842), (.36, .866), (.52, .866), (.66, .856), (.80, .836)], zb, .072, .05),
             [(.14, -1.985), (.21, -2.085), (.32, -2.140), (.44, -2.155), (.53, -2.125), (.61, -2.030), (.70, -1.90)], [(.14, 1.900), (.23, 2.020), (.40, 2.100), (.56, 2.125), (.68, 2.115), (.80, 2.070)],
             cf=[(.2, .60), (.6, .66)], cr=.50, nf=2.35, nr=2.5, bow=.020, cap=Cap([(-2.15, .520), (-2.0, .585), (-1.8, .656), (-1.5, .722), (-1.2, .775), (-.9, .814), (-.6, .838), (0, .850)], .040, .80, soft=.10, pw=2.4), rad=.072, disp=hip)
    G = Skin([(.80, .764), (.86, .742), (1.09, .588), (1.19, .500)], [(.77, -.665), (.805, -.655), (.84, -.590), (1.09, -.110), (1.19, .090)], [(.80, 2.070), (.835, 2.010), (.860, 1.880), (.885, 1.680), (.94, 1.440), (1.03, 1.140), (1.12, .860), (1.19, .610)],
             cf=[(.77, .10), (.81, .10), (.86, .20), (.95, .29), (1.08, .26), (1.2, .18)], cr=[(.80, .50), (1.0, .46), (1.1, .36), (1.2, .22)], nf=2.35, nr=2.5, bow=.020, cap=Cap([(-.2, 1.118), (.05, 1.192), (.32, 1.230), (.55, 1.222), (.85, 1.172)], .040, .50), rad=.075, soft=.045, zref=.95, ymh=(L.ym, L.yh))
    S = duo(L, G, zb)
    steady(G, S)
    T_, yf, ux, ug = slope(S), G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.560
    match(L, yd)
    seamF = [onarc(ar[0], 36), (yd, .50), (yd, .66), (yd, zb), (float(yf(.90)) + .130, .90), (float(yf(1.03)) + .125, 1.03)]
    seamF.append(pillar(S, .115))
    seamR = [onarc(ar[1], 52), (1.62, .60), (1.80, .64), (1.80, .775), (1.60, .845), (1.22, .915), (.86, 1.010), (.60, 1.095)]
    seamR.append((.500, topz(S, .500) - .035))
    zt, zc = float(G.edge(0.0)) - .026, brow(G, .058)
    ws = rpoly(sym(G, [("x", 0, .832), ("y", float(yf(.850)) + .068, .850), ("y", float(yf(zc)) + .058, zc), ("x", 0, zt)]), [0, .06, .06, 0, .06, .06], 3)
    mouth = thin(rpoly(sym(L, [("x", 0, .215), ("x", .40, .220), ("x", .46, .300), ("x", .40, .372), ("x", 0, .378)]), [0, .04, .05, .04, 0, .04, .05, .04], 3), .10)
    duct = [thin(h) for h in two(L, [("x", .560, .235), ("x", .700, .245), ("x", .720, .330), ("x", .600, .335)], .025)]
    sig = [thin(h) for h in two(L, [("x", .480, .420), ("x", .660, .425), ("y", -1.830, .455), ("y", -1.850, .495), ("x", .640, .490), ("x", .500, .470)], [.02, .02, .02, .02, .03, .02])]
    zt_ = topz(S, .20) - .024
    fdoor = kink(rpoly([(-.440, .215), (.430, .215), (.560, .36), (.600, .60), (.605, .80), (.575, .945), (.455, zt_ - .022), (.200, zt_), (.085, zt_ - .030), (-.350, .868), (-.500, .790), (-.500, .40)], [.05, .10, .10, .05, .05, .08, .10, .06, .05, .06, .05, .12], 3), zb)
    fw = thin(rpoly([(-.300, .848), (.490, .848), (.510, .925), (.415, zt_ - .062), (.200, zt_ - .042), (.100, zt_ - .070), (-.285, .886)], [.012, .05, .05, .07, .05, .05, .01], 3), .16)
    gate = thin(rpoly(T_.to(sym(S, [("x", 0, .815), ("x", .610, .815), ("x", .630, .860), ("x", .590, .930), ("x", .430, crest(S, .430, .034)), ("x", 0, crest(S, 0))], True)), [0, .04, .06, .12, .10, 0, .10, .12, .06, .04], 3), .11)
    bw = thin(rpoly(T_.to(sym(S, [("x", 0, .888), ("x", .545, .896), ("x", .375, crest(S, .375, .062)), ("x", 0, crest(S, 0, .046))], True)), [0, .12, .10, 0, .10, .12], 4), .13)
    band = thin(rpoly(sym(S, [("x", 0, .660), ("x", .620, .655), ("y", 1.930, .668), ("y", 1.930, .748), ("x", .620, .775), ("x", 0, .778)], True), [0, .02, .03, .03, .02, 0, .02, .03, .03, .02], 3), .12)
    rec = thin(rpoly(sym(S, [("x", 0, .420), ("x", .210, .420), ("x", .225, .590), ("x", 0, .590)], True), .020), .2)
    Q = nose(a, S, .14, .400, ar[0], yd, seamF, ws, hb=[mouth, *duct], hf=sig, step=.16, rows=(.56,), lid=(.105, .125, .050), hood=False)
    van(a, S, .14, .400, .400, ar, seamF, seamR, hb=((), [T_.hole(gate), band, rec]), hs={g: [fk(fdoor, g)] for g in (1, -1)}, xi=.50, nose=False, step=.16, wellcol="#3B3F42", rows=(.56, zb + .002, .87))
    gusset(a, S, seamF)
    # 引擎盖、翻灯
    p = Racer(a.name + "_Pop", 78) if FINE[0] else a
    p.dirt = a.dirt
    lid = thin(rpoly([(.375, -1.875), (.520, -1.850), (.625, -1.760), (.655, -1.600), (.600, -1.545), (.400, -1.535)], [.05, .06, .07, .05, .05, .05], 3), .10)
    lid = [lid, (lid * [-1, 1])[::-1]]
    panel(a, L.cap, Q, lid, "paint", step=.16, k=1.0, occ=.10, wear=.6)
    jamb(a, L.cap, Q)
    H, th = (-1.560, float(L.cap.z(.50, -1.560)) - .016), -.88
    popup(a, p, L.cap, lid, H, th, (.405, .600), .120, box="#26292B")
    for g in (1, -1):                                                                            # 引擎盖两道通风口
        V_ = [(g * .15, -1.10), (g * .40, -1.18), (g * .40, -1.135), (g * .15, -1.055)]
        for dy in (0, .10):
            v = np.array([(x, y + dy) for x, y in V_])
            panel(a, L.cap, v, (), "trim", "#1F2224", .3, off=.0022, lip=False, occ=.3)
            strip(a, L.cap, dens(v[:2] if g > 0 else v[:2][::-1], .2, closed=False)[0], [(.020, .001), (.006, .012), (-.004, .006)], "paint", WHITE, closed=False, ends=True, occ=.2, wear=(.2, .5))
    window(a, G, ws, seal=.022, frame="#1F2224", trim="#33373A")
    strip(a, L, cw(mouth), [(.03, -.060), (-.012, -.062)], "trim", "#1F2224", occ=.6)
    grille(a, L, mouth, 4, .060, bar=(.010, .008), col=("trim", "#3E4245"))
    for h in duct:
        grille(a, L, h, 2, .045, bar=(.012, .008), col=("trim", "#3E4245"))
    for h, g in zip(sig, (1, -1)):
        c = lambda x0, x1: hp(hp(inset(h if area(h) > 0 else h[::-1], .006), 0, g * ux(x0, .45), g), 0, g * ux(x1, .45), -g)
        lens(a, L, h, [(c(.40, .600), "#E9E6DA", "trim"), (c(.606, .95), "#D9822F", "trim")], step=.07)
        turned(a, [(.024, 0), (.022, .006), (0, .010)], 9, L.P(A2(g * ux(.555, .45)), A2(.452), .002)[0], L.N(A2(g * ux(.555, .45)), A2(.452))[0], "chrome", CHROME, occ=.1)
    q = np.linspace(-1, 1, 17 if FINE[0] else 7)
    ul = float(L.us(ar[0][0] - math.sqrt(ar[0][2] ** 2 - (.165 - ar[0][1]) ** 2) - .014, .165))
    strip(a, L, np.stack([q * ul, np.full(len(q), .165)], 1), [(.030, 0), (.010, .038), (-.014, .044), (-.022, .022), (-.020, -.02)], "trim", "#33373A", closed=False, ends=True, wear=(.3, .9, .6), mid=True)
    plate(a, (0, float(L.f(.40)) - .020, .420), kind="plateW", tilt=.02)
    strap(a, (.30, float(L.ye(.30, .21)) - .004, .205), "#C03A2C")
    wiper(a, G, (ug(-.44, .845), .846), (ug(-.17, .925), .928), .50, .10)
    wiper(a, G, (ug(.12, .845), .846), (ug(.36, .925), .922), .44, .04)
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        doorset(a, t, C, g, fdoor, fw, None, .70, g < 0, (-.46, .56, .215, .80), winkw=dict(seal=.018, frame="#1F2224", trim="#33373A"), cardkw=dict(crank=False, speaker=g < 0, col="#3B3F42", pad="#55595C"), step=.16, rows=(.56, zb + .002), lin="#3B3F42")
        if g > 0:
            jamb(a, C, fk(fdoor, g))
        handle(t, C, .545, .905, g, w=.050, col=("trim", "#26292B"), cup=False)                   # 门把藏在窗后那根柱子上
        turned(t, [(.011, 0), (.010, .004), (0, .005)], 7, fo(C, g, .520, .735), C.N(A2(g * .520), A2(.735))[0], "chrome", CHROME)
        sill(a, C, g, -.838, .838, .190, .090, .026, "trim", RB)
        for t_, y0, y1 in ((t, -.40, .46),):                                                     # 门下部一道凹进去的弧线
            rib(t_, C, fr([(y, .395 + .05 * ((y - .05) / .45) ** 2) for y in np.linspace(y0, y1, 7)], g), .030, .007, "paint", WHITE, top=.15, step=.2)
        v = rpoly([(-.800, .470), (-.640, .500), (-.610, .555), (-.760, .545)], .012, 2)          # 前轮后面的散热口
        panel(a, L, np.stack([g * L.us(v[:, 0], v[:, 1]), v[:, 1]], 1)[::g], (), "trim", "#1F2224", .3, off=.002, lip=False, occ=.3)
        s = fo(C, g, -.665, .640)
        turned(a, [(.017, 0), (.015, .006), (0, .008)], 9, s, C.N(A2(g * -.665), A2(.640))[0], "trim", "#D9822F", occ=.1)
        s = rpoly([(1.66, .465), (1.80, .468), (1.80, .500), (1.66, .497)], .012, 2)
        panel(a, C, fk(s, g), (), "trim", "#B5402F", .2, off=.004, gap=0, ch=.003, dp=.006, floor=False, occ=.1)
        m = fo(C, g, -.32, .885)
        mirror(t, m + A3(g * .125, -.045, .030), g, .175, .110, .135, arm=((-g * .125, .040, -.045), (-g * .04, .01, -.03)), col=("paint", WHITE), stalk="#26292B", yaw=.16)
    # 车尾
    panel(a, T_, gate, [bw], step=.13, rows=[T_.s(q) for q in (zb + .030, .87)], occ=.2, wear=.6)
    jamb(a, T_, gate)
    window(a, T_, bw, seal=.036, frame="#1F2224", trim="#33373A", step=.16)
    strip(a, S, cw(band), [(.006, 0), (.004, .005), (0, .005), (-.002, -.010)], "trim", "#1F2224", wear=(0, .5))
    panel(a, S, band, mat="trim", col="#26292B", off=-.008, lip=False, step=.12, occ=.2)
    for g in (1, -1):                                                                            # 贯穿的暗色灯带里，一边三只圆灯
        for x, r_, m_, c_ in ((.420, .046, "lampR", WHITE), (.545, .046, "lampR", WHITE), (.655, .040, "trim", "#D07A2C")):
            u_, z_ = float(S.uf(g * x, .716, True)), .716
            o, n_ = S.P(A2(u_), A2(z_), -.008)[0], S.N(A2(u_), A2(z_))[0]
            turned(a, [(r_ * 1.16, .0), (r_ * 1.12, .010), (r_, .010), (r_ * .96, .013), (r_ * .5, .018), (0, .019)], 12, o, n_, m_, c_, occ=.1, mid=True)
            turned(a, [(r_ * 1.20, .0), (r_ * 1.18, .011), (r_ * 1.02, .012)], 12, o, n_, "chrome", "#8F9596", occ=.1)
    panel(a, S, rec, mat="trim", col="#26292B", off=-.014, lip=False, step=.3, occ=.4)
    strip(a, S, dens(cw(rec), .3)[0], [(.003, 0), (0, -.004), (0, -.016)], "paint", WHITE, wear=(.5,))
    plate(a, (0, float(S.r(.50)) + .004, .505), True, "plateW", tilt=.03)
    for h in two(S, [("x", .470, .335), ("x", .690, .345), ("x", .690, .385), ("x", .470, .375)], .012, True):
        lens(a, S, h, [(inset(h if area(h) > 0 else h[::-1], .005), "#B5402F", "trim")], lift=.004, step=.12)
    dif = rpoly(sym(S, [("x", 0, .165), ("x", .56, .175), ("x", .50, .275), ("x", 0, .285)], True), .02)
    panel(a, S, dif, (), "trim", "#2C2F32", .3, off=.004, gap=0, ch=.004, dp=.008, floor=False, occ=.3)
    for x in (-.24, -.08, .08, .24):
        hard(a, x - .006, x + .006, float(S.r(.22)) - .06, float(S.r(.22)) + .012, .150, .262, r=0, col="#33373A")
    # 尾翼：两头弯下来接到尾板上
    x = np.linspace(-1, 1, 15 if FINE[0] else 7)
    up_ = lambda v: .955 - .110 * np.abs(v) ** 7
    sec = np.array([(-.115, -.004), (-.060, .014), (.030, .024), (.085, .030), (.090, .020), (.020, .002), (-.060, -.012)])
    R = [np.array([(v * .715, float(S.ye(.45 * abs(v), .80, True)) - .080 - .10 * abs(v) ** 5 + u, up_(v) + w * (1 - .3 * abs(v) ** 6)) for u, w in sec]) for v in x]
    w_ = PG.loft(R)
    w_.wear[:] = np.where(np.isin(np.arange(len(w_.F)) % 7, (2, 3)), .5, 0)
    w_.uv = None
    a.put(w_, "paint", WHITE, smooth=True, occ=.25, mid=True)
    hard(a, -.10, .10, float(S.ye(0, .80, True)) + .004, float(S.ye(0, .80, True)) + .012, .968, .980, r=.002, mat="lampR", col=WHITE)
    for g in (1, -1):
        y_ = float(S.ye(.30, .80, True)) - .100
        extr(a, [(y_ - .055, .850), (y_ + .070, .850), (y_ + .055, .955), (y_ - .030, .955)], *sorted((g * .30 - .014, g * .30 + .014)), .004, "paint", WHITE, occ=.3)
    tailpipe(a, ex, .055, .20, .05)
    wiper(a, T_, (S.U + .02, T_.s(.880)), (S.U - .14, T_.s(.880) + .12), .32, .05)
    roof(a, S, step=.20, lining="#55585A")
    # 车里
    z = .155
    cabin(a, S, z, -.72, 1.70, [ws, T_.hole(bw)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#55585A", "#3B3F42", y=1.0)
    floor(a, S, z, -.76, 1.0, col="#33373A")
    wall(a, S, -.74, .14, .75, 1, .04, "#2E3235")
    wall(a, S, .98, z, .76, -1, .05, "#33373A")
    floor(a, S, .755, .96, 1.86, .06, "#33373A", "tweed")
    dash(a, S, -.70, .70, -.265, .812, -.60, -.350, "#3E4346", "#2B2F32", h=.38, gauge=(.36, .110), accent="#26292B", hump=.045)
    pod(a, (-.060, -.310, .862), .036)
    pod(a, (.030, -.310, .858), .036, cell="dial")
    hard(a, -.13, .13, -.36, .72, z, .40, r=.04, mat="inner", col="#33373A")
    lever(a, .0, .02, .40, .13, (.040, .0), knob="#2B2F32", r=.024)
    tube(a, [(-.085, .16, .41), (-.085, .28, .445), (-.085, .36, .465)], [.010, .012, .014], "trim", "#26292B", 6)
    pedals(a, -.350, -.44, z, 3)
    bucket(a, -.350, .29, .305, col="#2E3235", pad="#3F4548", belt="#3F6FA8", rail=z, hs=.86)
    bucket(a, .350, .29, .305, col="#2E3235", pad="#3F4548", rail=z, hs=.86)
    cabin_mirror(a, -.06, 1.085, w=.21)
    under(a, .74, -2.02, 1.80, .175, [(-1.2125, .316, .58), (1.2125, .316, .58)], pipe=-.42, S=S)
    nana_wear(a, d, p, S, L, G, T_, ar, fdoor)
    return dict(hinge=(-float(S.xs(-.48, .6)) + .040, -.480, .215), open=1.02, steer=((-.350, -.085, .690), 18, .176), sw=dict(col="#26292B", pad="#2E3235", dish=.070, hub=.050), seats=[(-.350, .29, .315), (.350, .29, .315)], lampF=(.503, H[1] + .075, H[0] - .20), lampR=(.48, .716, float(S.ye(.48, .716, True)) + .012), wheel=(.316, .235, "", SILVER), wy=(-1.2125, 1.2125), track=1.46,
                wheelfn=lambda n: alloy(n, .316, .235, "five", .70, "#C4C8C6"), subs=[("_Pop", p, (0, *H), th)], exhaust=[(ex[0], ex[1] + .02, ex[2])],
                col=[(-.86, .86, -2.14, 2.11, .10, .82), (-.60, .60, -.30, 1.30, .82, 1.22)])


def nana_wear(a, d, p, S, L, G, T_, ar, door):
    """使用痕迹：鼻尖和灯盖前沿的崩点、轮拱后的泥点、排水流痕、油箱盖。"""
    if not FINE[0]:
        return
    r = np.random.default_rng(7)
    chip, mud = ["#8A857B", "#A59E90", "#6E6A62", "#B8A878"], ["#8A7658", "#9A8768", "#77664B"]
    u = float(L.uf(.62, .52))
    flecks(a, L, [q for q in spots(r, 46, -u, u, .39, .545) if abs(q[0]) < .20 or q[1] > .505 or q[1] < .41], (.0025, .0065), chip)
    flecks(a, L.cap, spots(r, 22, -.60, .60, -1.985, -1.90), (.0025, .006), chip)
    flecks(a, L.cap, spots(r, 18, -.34, .34, -1.86, -1.45, 2.0), (.0025, .005), chip)
    for x, y in spots(r, 12, .42, .58, -1.835, -1.70, 1.6):
        flecks(p, L.cap, [(x * (1 if r.random() < .5 else -1), y)], (.0025, .005), chip)
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        for y, _, R in ar:
            for y1, z1 in spots(r, 18, y + R + .03, y + R + .46, .25, .56, 1.7):
                if z1 > .56 - (y1 - y - R) * .5 or y1 > 1.80 or abs(y1 + .50) < .03 or (y1 < -.58 and z1 > .45):
                    continue
                flecks(t if y < 0 and inside(np.array([[y1, z1]]), [door])[0] else a, over(C, .027 if z1 < .235 and y < 0 else .0), [(g * y1, z1)], (.003, .014), mud, long=2.0, ang=g * -.35)
        drip(t, C, g * -.29, .835, .17, .045, .22)
        drip(t, C, g * .47, .835, .16, .035, .18)
        flecks(t, C, [(g * y1, z1) for y1, z1 in spots(r, 6, .50, .575, .862, .88)], (.002, .0035), ["#8A857B"], long=4, ang=0)
        flecks(t, C, [(g * .592, z1) for z1 in (.52, .60, .71)], (.003, .006), chip, long=2.2, ang=pi / 2)
    C = S.flank(-1)                                                                              # 油箱盖
    f = rpoly([(1.480, .605), (1.625, .605), (1.625, .735), (1.480, .735)], .045, 3)
    strip(a, C, dens(cw(fk(f, -1)[::-1]), .06)[0], [(.0035, .0018), (-.0035, .0018)], "trim", "#4A3F36", occ=.1)
    flecks(a, C, [(-y1, z1) for y1, z1 in ((1.465, .67), (1.462, .64), (1.640, .66), (1.49, .69))], (.002, .004), ["#8A857B", "#A59E90"], long=4, ang=pi / 2)
    drip(a, C, -1.552, .602, .07, .10, .28)
    for x in (-.42, .40):
        drip(a, T_, S.U + x, T_.s(.872), .10, .050, .22)


# ============================================================================ 苍翼：九十年代四门转全时四驱拉力车
def Soyoku(a, d):
    """4.34 × 1.69 × 1.405，轴距 2.52：紧凑三厢，引擎盖大进气口、一对大圆雾灯、高尾翼、金色多辐轮、红挡泥板。整车一色，可染。"""
    zb, RB = .930, "#2C2F32"
    ar = [(-1.26, .306, .352), (1.26, .306, .352)]
    ex = (.44, 2.215, .245)
    a.dirt = d.dirt = road(ar, -2.135, 2.20, [ex], 1.0)
    L = Skin(shoulder([(.18, .775), (.26, .812), (.42, .840), (.58, .845), (.70, .838), (.93, .822)], zb, .048, .04),
             [(.18, -2.030), (.26, -2.095), (.40, -2.130), (.54, -2.135), (.59, -2.118), (.70, -2.085), (.80, -2.030)], [(.18, 2.08), (.28, 2.155), (.50, 2.195), (.58, 2.190), (.78, 2.172), (.93, 2.135)],
             cf=.40, cr=[(.5, .28), (.93, .22)], nf=2.8, nr=3.2, bow=.012, cap=Cap([(-2.15, .730), (-1.95, .782), (-1.6, .846), (-1.2, .900), (-.95, .926), (-.80, .940), (0, .952)], .030, .76, soft=.08), rad=.048)
    G = Skin([(.93, .774), (.97, .758), (1.29, .632), (1.38, .592)], [(.90, -.925), (.935, -.915), (.98, -.840), (1.29, -.300), (1.38, -.140)], [(.93, 2.135), (.950, 2.090), (.962, 1.960), (.985, 1.560), (1.010, 1.400), (1.10, 1.220), (1.30, .850), (1.38, .690)],
             cf=[(.90, .13), (.94, .13), (1.0, .20), (1.3, .20)], cr=.22, nf=2.8, nr=3.2, bow=.012, cap=Cap([(-.35, 1.332), (-.05, 1.380), (.30, 1.403), (.60, 1.400), (.90, 1.372), (1.1, 1.345)], .026, .58), rad=.058, soft=.035, zref=1.10, ymh=(L.ym, L.yh))
    S = duo(L, G, zb)
    steady(G, S)
    T_, yf, ux, ug = slope(S), G.f, lambda x, z, r=False: float(L.uf(x, z, r)), lambda x, z: float(G.uf(x, z))
    yd = -.790
    match(L, yd)
    seamF = [onarc(ar[0], 38), (yd, .58), (yd, .78), (yd, zb), (float(yf(1.03)) + .110, 1.03), (float(yf(1.22)) + .105, 1.22), pillar(S, .090)]
    seamR = [onarc(ar[1], 50), (1.70, .62), (1.98, .66), (1.98, .915), (1.88, .952), (1.42, .984), (1.24, 1.010), (1.04, 1.105), (.80, 1.225), (.660, 1.295)]
    seamR.append((.600, topz(S, .600) - .035))
    zt, zc = float(G.edge(0.0)) - .026, brow(G, .062)
    ws = rpoly(sym(G, [("x", 0, .958), ("y", float(yf(.970)) + .070, .970), ("y", float(yf(zc)) + .062, zc), ("x", 0, zt)]), [0, .05, .05, 0, .05, .05], 3)
    hl = [thin(h) for h in two(L, [("x", .400, .600), ("x", .650, .605), ("y", -1.860, .630), ("y", -1.830, .725), ("x", .620, .730), ("x", .410, .715)], [.02, .04, .03, .03, .04, .03])]
    gr = thin(rpoly(sym(L, [("x", 0, .600), ("x", .330, .600), ("x", .372, .655), ("x", .335, .708), ("x", 0, .712)]), [0, .02, .03, .02, 0, .02, .03, .02]), .1)
    low = thin(rpoly(sym(L, [("x", 0, .240), ("x", .360, .240), ("x", .400, .300), ("x", .370, .425), ("x", 0, .430)]), [0, .03, .03, .03, 0, .03, .03, .03]), .1)
    ring = lambda x, z, R, n=12: np.stack([ux(x, z) + R * np.cos(np.arange(n) * TAU / n), z + R * np.sin(np.arange(n) * TAU / n)], 1)
    fogs = [ring(g * .575, .350, .098, 12 if FINE[0] else 6) for g in (1, -1)]
    zt_ = topz(S, .20) - .026
    fdoor = kink(rpoly([(-.690, .255), (.230, .255), (.230, zt_), (-.080, zt_ - .012), (-.680, 1.000), (-.745, .920), (-.745, .52)], [.06, .05, .05, .10, .04, .04, .11], 3), zb)
    fw = thin(rpoly([(-.620, .965), (.165, .965), (.165, zt_ - .040), (-.060, zt_ - .050), (-.615, .990)], [.012, .03, .03, .08, .012], 3), .18)
    rd = kink(rpoly([(.258, .255), (.870, .255), *arcp(1.26, .306, .400, 174, 112, 4), (1.140, .780), (1.115, .960), (.955, 1.115), (.700, zt_ - .030), (.500, zt_), (.258, zt_)], [.05, .02, 0, 0, 0, 0, .02, .05, .06, .08, .10, .08, .05], 3), zb)
    rwn = thin(rpoly([(.322, .965), (1.030, .965), (.880, 1.105), (.670, zt_ - .068), (.500, zt_ - .042), (.322, zt_ - .040)], [.03, .03, .08, .08, .06, .03], 3), .18)
    lid_ = thin(rpoly(T_.to(sym(S, [("x", 0, .640), ("x", .400, .640), ("x", .470, .800), ("x", .640, .800), ("x", .650, .930), ("x", .600, .968), ("x", .560, .984), ("x", 0, .986)], True)), [0, .03, .03, .03, .03, .03, .03, 0, .03, .03, .03, .03, .03, .03], 2), .12)
    bw = thin(rpoly(T_.to(sym(S, [("x", 0, 1.020), ("x", .560, 1.022), ("x", .455, crest(S, .455, .055)), ("x", 0, crest(S, 0, .040))], True)), [0, .05, .06, 0, .06, .05], 3), .14)
    tl = [thin(h) for h in two(S, [("x", .415, .640), ("x", .700, .640), ("y", 1.990, .645), ("y", 1.985, .785), ("x", .485, .785)], [.02, .02, .02, .02, .02], True)]
    Q = nose(a, S, .18, .540, ar[0], yd, seamF, ws, hb=[low, *fogs], hf=[*hl, gr], step=.18, rows=(.60,), lid=(.060, .040, .045), hood=False)
    van(a, S, .18, .540, .560, ar, seamF, seamR, hb=((), [T_.hole(lid_), T_.hole(bw), *tl]), hs={g: [fk(fdoor, g), fk(rd, g)] for g in (1, -1)}, xi=.48, nose=False, step=.18, wellcol="#3B3F42", rows=(zb + .002, .972))
    gusset(a, S, seamF, .012)
    # 引擎盖：中间一个大进气口，两侧出风栅
    panel(a, L.cap, Q, (), "paint", step=.19, k=1.0, occ=.10, wear=.6)
    jamb(a, L.cap, Q)
    zc_ = lambda x, y: L.cap.z(x, y)
    prof = [(-1.335, .004, .230), (-1.330, .066, .238), (-1.280, .082, .246), (-1.120, .076, .252), (-.960, .038, .246), (-.900, .004, .236)]
    v = np.linspace(-1, 1, 9 if FINE[0] else 5)
    R = [np.array([(q * w, y, float(zc_(q * w, y)) - .004 + h * (1 - abs(q) ** 5)) for q in v]) for y, h, w in prof[1:]]
    sc = PG.loft(R, closed=False)
    if np.cross(sc.V[sc.F[0][1]] - sc.V[sc.F[0][0]], sc.V[sc.F[0][3]] - sc.V[sc.F[0][0]])[2] < 0:
        sc.F = [f[::-1] for f in sc.F]
    sc.uv = np.stack([sc.V[:, 1], sc.V[:, 0] + 1.7], 1)[[i for f in sc.F for i in f]]
    a.put(sc, "paint", WHITE, smooth=True, occ=.2, mid=True)
    m_ = np.array([(q * .238, -1.330, float(zc_(q * .238, -1.330)) - .004 + .066 * (1 - abs(q) ** 5)) for q in v])       # 进气口
    lo_ = np.array([(q * .238, -1.330, float(zc_(q * .238, -1.330)) - .004) for q in v])
    back = lambda P, dy, s: P * [s, 1, 1] + [0, dy, 0]
    k = len(v)
    a.put(K.Piece(np.vstack([m_, back(m_, .09, .96), back(lo_, .09, .96), lo_]), [(i, k + i, k + i + 1, i + 1) for i in range(k - 1)] + [(k + i, 2 * k + i, 2 * k + i + 1, k + i + 1) for i in range(k - 1)] + [(2 * k + i, 3 * k + i, 3 * k + i + 1, 2 * k + i + 1) for i in range(k - 1)]), "trim", "#1F2224", occ=.6, mid=True)
    tube(a, m_, .007, "trim", "#26292B", 5)
    for x in (-.11, 0, .11):
        hard(a, x - .003, x + .003, -1.322, -1.27, float(zc_(x, -1.33)), float(zc_(x, -1.33)) + .056, r=0, col="#33373A")
    for g in (1, -1):
        w = rpoly([(g * .36, -1.22), (g * .56, -1.20), (g * .56, -1.06), (g * .36, -1.08)], .015, 2)
        w = w if area(w) > 0 else w[::-1]
        panel(a, L.cap, w, (), "trim", "#26292B", .3, off=.003, gap=0, ch=.003, dp=.006, floor=False, occ=.3)
        for i in range(2):
            y = -1.170 + i * .056
            rib(a, L.cap, [(g * .46 - .09, y), (g * .46 + .09, y)], .022, .009, "trim", "#4A4E51", step=.3)
    window(a, G, ws, seal=.020, frame="#1F2224", trim="#3E4245")
    # 前脸
    for h, g in zip(hl, (1, -1)):
        lamp(a, L, h, [(g * ux(.485, .66), .662, .045), (g * ux(.600, .665), .667, .040)], rim=("trim", "#26292B"), depth=.060)
        c = hp(inset(h if area(h) > 0 else h[::-1], .006), 0, g * ux(.685, .67), g)
        panel(a, L, thin(c, .07), mat="trim", col="#D9822F", off=.0065, lip=False, step=.08, occ=.1)
    strip(a, L, cw(gr), [(.012, 0), (.009, .008), (.001, .008), (-.001, -.03)], "paint", WHITE, wear=(0, .5))
    strip(a, L, cw(gr), [(.03, -.043), (-.012, -.046)], "trim", "#1A1C1E", occ=.6)
    grille(a, L, gr, 3, .045, bar=(.012, .010), col=("trim", "#33373A"), back="#1A1C1E")
    strip(a, L, cw(low), [(.03, -.070), (-.012, -.072)], "trim", "#1F2224", occ=.6)
    grille(a, L, low, 3, .070, bar=(.012, .008), col=("trim", "#3E4245"))
    for h, g in zip(fogs, (1, -1)):                                                              # 大圆雾灯，前面扣一圈框
        if FINE[0]:
            strip(a, L, cw(h), [(.010, 0), (.006, .012), (-.006, .012), (-.008, -.030)], "trim", "#26292B", wear=(.2, .6), occ=.3)
            u_, n_ = ux(g * .575, .350), None
            o, n_ = L.P(A2(u_), A2(.350))[0], unit(L.N(A2(u_), A2(.350))[0] * A3(.5, 1, .3))
            turned(a, [(.092, -.030), (.090, -.012), (.050, -.050), (0, -.052)], 12, o, n_, "chrome", "#A9AEAE", occ=.2)
            turned(a, [(.089, -.010), (.060, .002), (0, .008)], 12, o, n_, "lampF", "#FFF0C4", occ=.05)
        else:
            panel(a, L, h, mat="lampF", off=.006, lip=False)
    q = np.linspace(-1, 1, 17 if FINE[0] else 7)
    ul = float(L.us(ar[0][0] - math.sqrt(ar[0][2] ** 2 - (.205 - ar[0][1]) ** 2) - .014, .205))
    strip(a, L, np.stack([q * ul, np.full(len(q), .205)], 1), [(.034, 0), (.012, .036), (-.016, .042), (-.026, .022), (-.024, -.02)], "trim", "#33373A", closed=False, ends=True, wear=(.3, .9, .6), mid=True)
    plate(a, (0, float(L.f(.48)) - .018, .485), kind="plateW")
    strap(a, (-.36, float(L.ye(.36, .25)) - .004, .245), "#D8B23A")
    wiper(a, G, (ug(-.50, .966), .968), (ug(-.22, 1.055), 1.058), .54, .08)
    wiper(a, G, (ug(.12, .966), .968), (ug(.38, 1.055), 1.050), .46, .04)
    # 两侧
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        kw = dict(winkw=dict(seal=.018, frame="#1F2224", trim="#3E4245"), step=.18, rows=(zb + .002,), lin="#4A4E51")
        doorset(a, t, C, g, fdoor, fw, .080, .835, g < 0, (-.70, .23, .255, .93), cardkw=dict(crank=g < 0, speaker=g < 0, col="#4A4E51", pad="#5B5F62"), hkw=dict(w=.12, col=("paint", WHITE)), **kw)
        doorset(a, a, C, g, rd, rwn, .930, .835, hkw=dict(w=.12, col=("paint", WHITE)), **kw)
        for D in (fdoor, rd)[g < 0:]:
            jamb(a, C, fk(D, g), .18)
        for t_, y0, y1 in ((a, -.905, -.765), (t, -.730, .215), (a, .272, .905)):
            rib(t_, C, fr([(y0, .520), (y1, .520)], g), .038, .010, "paint", WHITE, top=.4)
        sill(a, C, g, -.905, .905, .235, .100, .028, "trim", RB)
        for y, z, R in ar:                                                                       # 红挡泥板，两面都看得见
            y0 = y + math.sqrt(R ** 2 - (.30 - z) ** 2) - .040
            x1 = float(S.xs(y0, .34)) - .004
            V = [(g * (x1 - q_ * .12), y0 + dy, zz) for zz, dy in ((.40, -.030), (.24, .004), (.095, .035)) for q_ in (0, 1)]
            F = [(0, 1, 3, 2), (2, 3, 5, 4)]
            if FINE[0]:
                pf = K.Piece(V, F).box_uv()
                a.put(pf, "trim", "#A8352B", occ=.4)
                a.put(K.Piece(np.array(V) + [0, -.006, 0], [f[::-1] for f in F]).box_uv(), "trim", "#8E2E26", occ=.4)
        s = fo(C, g, -.955, .690)
        hard(a, *sorted((s[0] - g * .01, s[0] + g * .008)), -.985, -.925, .675, .705, r=.006, col="#D9822F")
        m = fo(C, g, -.575, 1.005)
        mirror(t, m + A3(g * .125, -.035, .022), g, .175, .120, .110, arm=((-g * .120, .035, -.035), (-g * .05, .01, -.03)), col=("paint", WHITE), stalk="#26292B", yaw=.16)
    # 车尾
    panel(a, T_, lid_, (), step=.17, rows=[T_.s(q_) for q_ in (zb + .002, .96)], occ=.2, wear=.6)
    jamb(a, T_, lid_)
    window(a, T_, bw, seal=.030, frame="#1F2224", trim="#3E4245", step=.16)
    for h, g in zip(tl, (1, -1)):
        h = h if area(h) > 0 else h[::-1]
        U_ = lambda x: float(S.uf(-g * x, .71, True))                                         # 车尾的 x 是从后面看的，方向相反
        cutx = lambda P, x0, x1: hp(hp(P, 0, min(U_(x0), U_(x1)), 1), 0, max(U_(x0), U_(x1)), -1)
        up2, dn = hp(inset(h, .006), 1, .700, 1), hp(inset(h, .006), 1, .692, -1)
        lens(a, S, h, [(thin(up2, .10), "#FFFFFF", "lampR"), (thin(cutx(dn, .560, .90), .10), "#D07A2C", "trim"), (cutx(dn, .30, .552), "#E2DFD4", "trim")], lift=.010, depth=.010, step=.10)
    plate(a, (0, float(S.r(.72)) + .014, .720), True, "plateW", tilt=.05)
    hard(a, -.23, .23, float(S.r(.82)) - .01, float(S.r(.82)) + .024, .812, .836, r=.006, mat="paint", col=WHITE)
    rr = rpoly(sym(S, [("x", 0, .190), ("x", .60, .200), ("x", .56, .300), ("x", 0, .305)], True), .02)
    panel(a, S, rr, (), "trim", "#2C2F32", .3, off=.004, gap=0, ch=.004, dp=.008, floor=False, occ=.3)
    for h in map(thin, two(S, [("x", .500, .350), ("x", .700, .355), ("x", .700, .400), ("x", .500, .400)], .012, True)):
        panel(a, S, h, (), "trim", "#B5402F", .12, off=.005, gap=0, ch=.004, dp=.008, floor=False, occ=.1)
    # 高尾翼：两只立柱托着一片翼，中间一只高位刹车灯
    x = np.linspace(-1, 1, 11 if FINE[0] else 5)
    yw_ = 2.075
    sec = np.array([(-.130, .000), (-.070, .018), (.030, .026), (.080, .038), (.088, .026), (.020, .002), (-.070, -.012)])
    R = [np.array([(q_ * .680, yw_ - .035 * abs(q_) ** 3 + u, 1.215 - .012 * q_ ** 2 + w) for u, w in sec]) for q_ in x]
    w_ = PG.loft(R)
    w_.wear[:] = np.where(np.isin(np.arange(len(w_.F)) % 7, (2, 3)), .5, 0)
    w_.uv = None
    a.put(w_, "paint", WHITE, smooth=True, occ=.25, mid=True)
    for g in (1, -1):
        e = [np.array([(g * .580 + s_ * .020 + g * .025 * (1 - t_), yw_ + u * (1 + .25 * (1 - t_)) - .010, zz) for s_, u in ((-1, -.075), (1, -.075), (1, .055), (-1, .055))]) for t_, zz in ((0, .930), (.4, 1.04), (1, 1.212))]
        a.put(PG.loft(e), "paint", WHITE, occ=.3, mid=True)
    hard(a, -.115, .115, yw_ + .078, yw_ + .092, 1.216, 1.234, r=.004, mat="lampR", col=WHITE)
    tailpipe(a, ex, .050, .20, .06)
    roof(a, S, step=.28, lining="#8D8A83")
    turned(a, [(.013, 0), (.012, .010), (.006, .014), (.005, .040), (0, .042)], 6, (0, .72, 1.388), (0, .5, 1), "trim", BLACK)
    # 车里
    z = .20
    cabin(a, S, z, -.92, 1.42, [ws, T_.hole(bw)] + [fu(S.up, rwn, g) for g in (1, -1)] + [fu(S.up, fw, 1)], {-1: fdoor}, "#8D8A83", "#4A4E51", y=.244)
    floor(a, S, z, -.96, 1.10, col="#3E4245")
    wall(a, S, -.94, .19, .88, 1, .04, "#33373A")
    wall(a, S, 1.10, z, .93, -1, .05, "#43474A")
    floor(a, S, .940, 1.08, 1.44, .06, "#43474A", "tweed")
    dash(a, S, -.74, .74, -.490, .930, -.84, -.360, "#43484B", "#303437", h=.42, gauge=(.34, .115), accent="#2B2F32")
    pod(a, (-.085, -.540, .985), .040)
    hard(a, -.12, .12, -.58, .55, z, .44, r=.03, mat="inner", col="#3B3F42")
    lever(a, .0, -.22, .44, .16, (.045, .0), knob="#2B2F32", r=.022)
    tube(a, [(-.075, .02, .45), (-.075, .14, .495), (-.075, .22, .52)], [.010, .012, .014], "trim", "#2C2F32", 6)
    pedals(a, -.360, -.62, z, 3)
    bucket(a, -.360, .13, .450, col="#2E3235", pad="#2F5FA8", belt="#D8B23A", rail=z)
    bucket(a, .360, .13, .450, col="#2E3235", pad="#2F5FA8", rail=z)
    soft(a, -.60, .60, .62, 1.02, z, .49, r=.04, col="#3E4346", cell="tweed", skip="z-")
    with a.at((0, .985, .46), R=K.rot(-.30, 0, 0)):
        soft(a, -.60, .60, 0, .11, 0, .46, r=.04, col="#3E4346", cell="tweed", skip="z-")
    for x in (-.36, .36):
        with a.at((x, -.20, 1.300), R=K.rot(.10, 0, 0)):
            hard(a, -.17, .17, -.006, .13, -.010, .008, r=.006, mat="inner", col="#8D8A83")
    cabin_mirror(a, -.32, 1.235, w=.22)
    under(a, .70, -2.02, 2.04, .21, [(-1.26, .306, .56), (1.26, .306, .56)], pipe=.40, S=S)
    soyoku_wear(a, d, S, L, G, T_, ar, fdoor)
    return dict(hinge=(-float(S.xs(-.72, .7)) + .035, -.720, .255), open=1.08, steer=((-.360, -.255, .845), 22, .180), sw=dict(col="#26292B", pad="#2E3235", dish=.070, hub=.048), seats=[(-.360, .13, .460), (.360, .13, .460), (-.32, .86, .50)], lampF=(.545, .665, float(L.ye(.545, .665)) - .012), lampR=(.60, .74, float(S.ye(.60, .74, True)) + .012), wheel=(.306, .215, "", "#C39A45"), wy=(-1.26, 1.26), track=1.465,
                wheelfn=lambda n: alloy(n, .306, .215, "multi", .69, "#C39A45", lip="#C9A65A"), exhaust=[(ex[0], ex[1] + .02, ex[2])],
                col=[(-.84, .84, -2.12, 2.19, .12, .94), (-.66, .66, -.55, 1.15, .94, 1.40)])


def soyoku_wear(a, d, S, L, G, T_, ar, door):
    """使用痕迹：跑过土路，下半身泥点最多；车头崩点、门把和油箱盖磨痕、行李厢流痕。"""
    if not FINE[0]:
        return
    r = np.random.default_rng(22)
    chip, mud = ["#8A857B", "#6E6A62", "#A59E90", "#7A6A5C"], ["#8A7658", "#9A8768", "#77664B", "#A59372"]
    u = float(L.uf(.66, .55))
    flecks(a, L, [q for q in spots(r, 34, -u, u, .505, .585) if abs(q[0]) > .19 or q[1] > .575], (.0025, .0065), chip)
    flecks(a, L.cap, [q for q in spots(r, 32, -.55, .55, -2.01, -1.50, 2.4)], (.0025, .006), chip)
    flecks(a, G, spots(r, 6, -.50, .50, float(G.edge(0.0)) - .012, float(G.edge(0.0)) - .002), (.003, .005), chip)
    for g in (1, -1):
        C, t = S.flank(g), d if g < 0 else a
        for y, _, R in ar:
            for y1, z1 in spots(r, 24, y + R + .03, y + R + .62, .29, .66, 1.6):
                if z1 > .66 - (y1 - y - R) * .45 or y1 > 1.90 or abs(y1 + .745) < .03 or abs(y1 - .244) < .03 or (.49 < z1 < .55 and y < 0):
                    continue
                flecks(t if y < 0 and inside(np.array([[y1, z1]]), [door])[0] else a, C, [(g * y1, z1)], (.003, .016), mud, long=2.0, ang=g * -.35)
        drip(t, C, g * .080, .803, .15, .070, .22)
        drip(a, C, g * .930, .803, .15, .070, .22)
        drip(t, C, g * -.60, .950, .17, .040, .16)
        drip(a, C, g * 1.04, .948, .14, .035, .15)
        drip(a, C, g * 1.62, .915, .16, .040, .15)
        flecks(t, C, [(g * y1, z1) for y1, z1 in spots(r, 6, .01, .15, .802, .820)], (.002, .0038), ["#8A857B", "#A59E90"], long=5, ang=0)
        flecks(t, C, [(g * .222, z1) for z1 in (.60, .70, .82)], (.003, .006), chip, long=2.2, ang=pi / 2)
    C = S.flank(-1)
    f = rpoly([(1.560, .690), (1.715, .690), (1.715, .840), (1.560, .840)], .03, 3)
    strip(a, C, dens(cw(fk(f, -1)[::-1]), .07)[0], [(.0035, .0018), (-.0035, .0018)], "trim", "#22314F", occ=.1)
    flecks(a, C, [(-y1, z1) for y1, z1 in ((1.545, .77), (1.542, .74), (1.730, .76), (1.57, .80))], (.002, .0045), ["#8A857B", "#A59E90"], long=4, ang=pi / 2)
    drip(a, C, -1.637, .687, .08, .10, .28)
    for x in (-.45, .43):
        drip(a, T_, S.U + x, T_.s(.940), .12, .050, .24)


# ============================================================================ 出车
CARS = [("KeiWagon", KeiWagon, (6, 0), "#E9E6DA", 16000), ("Van", Van, (18, 0), "#A9BDA6", 16000), ("KeiTruck", KeiTruck, (0, 0), "#EDECE4", 16000), ("BoxTruck", BoxTruck, (24, 0), "#7FA3B8", 16000), ("RouteBus", RouteBus, (36, 0), "#F1ECDD", 20000), ("RetroBus", RetroBus, (30, 0), "#B5352B", 20000),
        ("Taxi", Taxi, (0, 12), "#384B82", 16000), ("Hatch", Hatch, (6, 12), "#8FB3C4", 16000), ("Coupe", Coupe, (12, 12), "#33373B", 16000), ("KeiJeep", KeiJeep, (18, 12), "#D6C257", 16000),
        ("Cub", Cub, (23, 12), "#4E7A6A", 9000), ("Bike", Bike, (26, 12), "#7FA8B5", 6000)]

# 跑车包：python m7_cars.py -- racers，另存 racers.json/.bin，不碰 cars
RACERS = [("Hachi", Hachi, (0, 0), "#F1EFE8", 16000), ("Nana", Nana, (6, 0), "#E8B62C", 16000), ("Soyoku", Soyoku, (12, 0), "#2A4E9C", 16000)]


def build(coll, name, fn, at, tint, limit, seed, cls=Car):
    at = A3(*at, 0)
    FINE[0] = True
    a, d = cls(name, seed), cls(name + "_Door", seed + 1)
    m = fn(a, d)
    R, w, style, rc = m["wheel"]
    q = m["track"] / 2
    W = m.get("wheels") or [(g * q, y, R) for y in m["wy"] for g in (1, -1)]
    P = np.concatenate(a.V)
    ob = a.finish(coll, at, tint=tint)
    ob["paint"], ob["wheels"], ob["steer"] = tint, json.dumps([[round(float(v), 4) for v in p] for p in W]), json.dumps(m.get("front", [0, 1]))
    ob["wheelR"], ob["wheelbase"], ob["track"] = float(R), float(abs(m["wy"][1] - m["wy"][0])), float(m["track"])
    tr = {name: a.tris}

    def child(c, tag, p, occ, R3=None, **kw):
        o = c.finish(coll, (0, 0, 0) if R3 is not None else at + A3(*p), occ=occ, tint=tint)
        if R3 is not None:
            M4 = np.eye(4)
            M4[:3, :3], M4[:3, 3] = R3, at + A3(*p)
            o.matrix_world = K.Matrix(M4.tolist())
        o["of"] = name
        for k, v in kw.items():
            o[k] = v
        tr[tag] = c.tris
    if d.V:
        d.V = [v - A3(*m["hinge"]) for v in d.V]
        child(d, "_Door", m["hinge"], .5, open=float(m["open"]))
    if "door2" in m:
        c, h, op = m["door2"]
        c.V = [v - A3(*h) for v in c.V]
        child(c, "_Door2", h, .5, open=float(op))
    for tag, c, h, op in m.get("subs", ()):                                                     # 翻灯等子件：(后缀, 物体, 转轴, 开到底的角度)
        c.V = [v - A3(*h) for v in c.V]
        child(c, tag, h, .4, open=float(op))
    w_ = m["wheelfn"](name) if "wheelfn" in m else wheel(name, R, w, style, col=rc, rim=m.get("rim", .62), n=m.get("wn", 18))
    child(w_, "_Wheel", W[0], .12)
    if "steer" in m:
        p, tilt, r = m["steer"][:3]
        child(m["steerfn"](name) if "steerfn" in m else steering(name, r, **m.get("sw", {})), "_Steer", p, .15, m["steerR"] if "steerR" in m else axisR(tilt))
    for i, p in enumerate(m["seats"]):
        T.mark(coll, "seat_%s_%d" % (name, i + 1), at + A3(*p), of=name)
    lo, hi = P.min(0), P.max(0)
    for kind, y in (("lampF", lo[1]), ("lampR", hi[1])):
        x, z, *more = m[kind]
        for i, g in enumerate((1, -1) if x else (1,)):
            T.mark(coll, "%s_%s_%d" % (kind, name, i + 1), at + A3(g * x, more[0] if more else y, z), 0.0 if kind == "lampF" else pi, of=name)
    for i, p in enumerate(m.get("exhaust", ())):
        T.mark(coll, "exhaust_%s_%d" % (name, i + 1), at + A3(*p), pi, of=name)
    dx = m.get("doorat") or (lo[0] - .35, m["seats"][0][1])
    T.mark(coll, "door_%s_1" % name, at + A3(dx[0], dx[1], 0), pi / 2 if dx[0] < 0 else -pi / 2, of=name)
    for i, c in enumerate(m["col"]):
        T.put_col(coll, name, i + 1, tuple(at), *c)
    FINE[0] = False
    b = cls(name + "_mid", seed + 2)
    fn(b, b)
    for p in W:
        q = m["wheelfn"](name) if "wheelfn" in m else wheel(name, R, w, style, col=rc, rim=m.get("rim", .62))
        s = 1 if p[0] >= 0 else -1
        b.V += [v * [s, s, 1] + A3(*p) for v in q.V]
        b.L += [l + b.n for l in q.L]
        b.n += q.n
        for k in ("T", "uv", "c", "w", "m", "s", "sw", "og"):
            getattr(b, k).extend(getattr(q, k))
        b.nr += [v * [s, s, 1] for v in q.nr]
    if "steerfn" in m:
        q = m["steerfn"](name)
        R3, p = m["steerR"], A3(*m["steer"][0])
        b.V += [v @ R3.T + p for v in q.V]
        b.L += [l + b.n for l in q.L]
        b.n += q.n
        for k in ("T", "uv", "c", "w", "m", "s", "sw", "og"):
            getattr(b, k).extend(getattr(q, k))
        b.nr += [v @ R3.T for v in q.nr]
    FINE[0] = True
    o = b.finish(coll, at, occ=.5, tint=tint)
    o["of"], o["lod"] = name, 1
    tr["_mid"] = b.tris
    mt = [q.name[7:] for q in ob.data.materials]
    print("  %-9s 长 %.2f 宽 %.2f 高 %.2f  %s  材质 %s" % (name, hi[1] - lo[1], hi[0] - lo[0], hi[2], " ".join("%s %d" % kv for kv in tr.items()), mt), flush=True)
    if COUNT is not None:
        print("    ", sorted(((v, k) for k, v in COUNT.items()), reverse=True)[:26])
        COUNT.clear()
    if a.tris > limit or b.tris > (500 if limit < 10000 else 2000) or tr["_Wheel"] > 900 or len(mt) > 8:
        print("    !! 超限", flush=True)


def racers(coll, only=()):
    for i, (n, fn, at, tint, lim) in enumerate(RACERS):
        if not only or n in only:
            build(coll, n, fn, at, tint, lim, 2001 + 10 * i, Racer)


def cars(coll, only=()):
    for i, (n, fn, at, tint, lim) in enumerate(CARS):
        if not only or n in only:
            build(coll, n, fn, at, tint, lim, 1001 + 10 * i)


VIEWS = dict(d=(-.72, .95, .40), sideL=(-1.0, .02, .08), a=(-.62, -1.0, .40), b=(.72, .95, .46), c=(.62, -1.0, .30), side=(1.0, -.02, .08), front=(.02, -1, .10), rear=(0, 1, .12), top=(-.3, -.5, 1.2), under=(-.5, -.7, -.45))


def shots(coll, only=(), group=CARS):
    want = [q for q in os.environ.get("M7_VIEWS", "a,b").split(",") if q]
    res = tuple(map(int, os.environ.get("M7_RES", "1100x760").split("x")))
    for m in bpy.data.materials:                                                                  # 和网页一样剔掉背面
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    obs = [o for o in coll.objects if o.type == "MESH"]
    for n in [n for n, *_ in group if not only or n in only]:
        body = bpy.data.objects[n]
        kids, extra, wh = [o for o in obs if o.get("of") == n and "lod" not in o], [], bpy.data.objects[n + "_Wheel"]
        for p in json.loads(body["wheels"])[1:]:
            o = bpy.data.objects.new("x", wh.data)
            o.location, o.rotation_euler = np.array(body.location) + p, (0, 0, 0 if p[0] >= 0 else pi)
            o["paintcol"] = list(wh["paintcol"])
            coll.objects.link(o)
            extra.append(o)
        P = np.array([body.matrix_world @ K.Vector(c) for c in body.bound_box])
        lo, hi = P.min(0), P.max(0)
        for v in want:
            key, _, zoom = v.partition(":")                                                       # a:2.0:x/y/z 放大看局部
            zoom, _, look = zoom.partition(":")
            mid, door, key = key == "mid", key.startswith("door"), dict(doorc="c").get(key, key)
            for o in obs:
                o.hide_render = not ((o.name == n + "_mid") if mid else (o == body or o in kids))
            for o in extra:
                o.hide_render = mid
            for o in kids:
                if "_Door" in o.name:
                    o.rotation_euler[2] = o["open"] if door else 0.0
                if o.name.endswith("_Pop"):
                    o.rotation_euler[0] = o["open"] if door or key == "pop" else 0.0
            if key.startswith("drv"):                                                             # drv 朝前，drvR 看右边车门，drvB 回头看车厢
                eye = np.array(bpy.data.objects["MARK_seat_%s_1" % n].location) + A3(0, .02, .66)
                tgt, lens = eye + A3(*dict(drv=(.10, -1, -.22), drvR=(-.62, -1, -.42), drvB=(.7, 1, -.25))[key]), 34 if key == "drvR" else 17
            else:
                c, s = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
                c = np.array(body.location) + A3(*map(float, look.split("/"))) if look else c
                eye, tgt, lens = c + unit(A3(*VIEWS["a" if key in ("mid", "door", "pop") else key])) * s * 1.55 / float(zoom or 1), c, 42
            K.shoot("%s/%s_%s.png" % (SHOOT, n, v.replace(":", "_").replace("/", "_")), tuple(eye), tuple(tgt), lens, res, 20)
        for o in extra:
            bpy.data.objects.remove(o)


def main():
    only = [q for q in os.environ.get("M7_ONLY", "").split(",") if q]
    for n in [q for q in K.argv() if not q.startswith("-")] or ["cars"]:
        K.stage(floor="#6BAC27" if SHOOT else None)
        mats()
        coll = K.ensure_coll("AST_M7_" + n)
        group = RACERS if n == "racers" else CARS
        (racers if n == "racers" else cars)(coll, only)
        if not only:
            X.export(n, coll)
        if SHOOT:
            shots(coll, only, group)


if __name__ == "__main__":
    main()
