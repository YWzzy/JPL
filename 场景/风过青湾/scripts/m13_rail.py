"""《风过青湾》M13 富士山北麓的铁道与大桥：河口湖駅 kstation（附 kstation_far）、列车 ktrain、河口湖大橋 kbridge（附 kbridge_far）。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python scripts/m13_rail.py -- ktrain        # 或 kbridge / kstation
调试：M13_SHOT=<目录> 顺手出检查图；M13_VIEWS=a,b 只出这几张；M13_DRY=1 不写资产包；M4_REPAINT=<贴图名> 重画某张贴图。

做法和贴图借 m5_town（墙、瓦、窗、招牌）、m7_cars（车漆、橡胶）、m8_house（砖）、m8_bath（碎石），新画的只有柏油、站内牌面、车窗三张。
铁道的公用尺寸只在 GAUGE / RAIL / TIE / BED 里改：Track 模块和站内的两股轨道是同一个函数画的，所以首尾对得上。

尺寸来历
  查到的：モ1 形 1929 年日本車輌造、两端都有驾驶室、半钢制两轴转向架，2006-03-24 新站房启用时摆到河口湖駅前（https://tabi-mag.jp/yn0054/）；
          河口湖大橋 1971 年春建成（https://zekkeijapan.com/spot/index/7805/）。
  任务给定：站场范围、两股轨道的位置和轨面高、轨距 1.067、枕木间距 0.65、道床 3.0 / 4.6、桥跨 30.0、桥宽 10.4、车长 20.0、车宽 2.8。
          桥长 1260 m 也是任务给的；网上另有“桥身约 500 m、连引道约 1.6 km”的说法，没有查到官方数字。
  按照片量的（Wikimedia Commons：河口湖駅からの富士山20210220-IMG_1384 / IMG_1400、Kawagutiko_station_1banhome、河口湖大橋_-_panoramio、Kawaguchiko_Bridge_s3、
          Lake_Kawaguchi_&_Kawaguchiko_Bridge_(10863000914)、Fujikyu_6501）：站房檐高约 3.2 m、中央山墙宽约 15.7 m 顶高约 9 m、两翼脊高约 6.5 m；桥栏杆两道粗横管加细竖条、
          步道铺红砖、梁底在墩上加深；6000 系的窗高、车顶高、车头比例。
  推测的：モ1 的长宽高没查到，按同厂同期的上田 5250 形（14.72 × 2.59 × 3.79 m，https://www.agui.net/tasya/ued/ued5250.html）取 14.6 × 2.6 × 3.8；站房进深、大厅里面、站台棚的尺寸；桥墩和桥台看不见的部分。
列车是原创涂装；站牌、告示、路线图都是自己画的，字用 m5_town 的笔画写法。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
_boot = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = _boot
spec.loader.exec_module(_boot)
T = _boot.load("m5_town")
K, X = T.K, T.X
C7, PG, H8, B8 = K.load("m7_cars"), K.load("m5_pagoda"), K.load("m8_house"), K.load("m8_bath")     # 只借贴图、纯顶点色材质和笔画字

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
box, cbox, beam, bar, rod, quad, poly, disc, fill, at = T.box, T.cbox, T.beam, T.bar, T.rod, T.quad, T.poly, T.disc, T.fill, T.at
put_col, put_walk, mark, flat_walk = T.put_col, T.put_walk, T.mark, T.flat_walk
PRE = "TEX_M13_Rail_"
SHOT = os.environ.get("M13_SHOT", "")

# ============================================================================ 公用尺寸
GAUGE, RAIL, TIE = 1.067, 0.25, 0.65                                           # 轨距（两轨头内侧）、轨面高、枕木间距
BED = (1.50, 2.30, 0.095)                                                      # 道床顶半宽、底半宽、顶面高
RY = GAUGE / 2 + 0.0325                                                        # 钢轨中心离线路中心
MOD = 5.2                                                                      # 轨道模块长
RUST, STEELTOP = "#7A5C4A", "#C3C7C8"

# ============================================================================ 笔画字
_K8 = [[(.12, .94), (.12, .42)], [(.12, .94), (.45, .94)], [(.12, .77), (.42, .77)], [(.12, .60), (.42, .60)], [(.28, .94), (.28, .43)], [(.12, .43), (.47, .43), (.45, .12), (.36, .06)],
       [(.05, .27), (.02, .10)], [(.15, .28), (.16, .15)], [(.25, .28), (.28, .16)]]
T.GLYPH.update({
    "駅": _K8 + [[(.60, .56), (.60, .92), (.93, .92), (.93, .56), (.60, .56)], [(.60, .56), (.58, .30), (.50, .05)], [(.74, .54), (.80, .28), (.97, .05)]],
    "大": [[(.08, .64), (.92, .64)], [(.50, .96), (.48, .55), (.30, .24), (.06, .05)], [(.52, .62), (.68, .28), (.94, .05)]],
    "月": [[(.26, .94), (.25, .40), (.08, .04)], [(.26, .94), (.76, .94), (.76, .06), (.62, .10)], [(.26, .66), (.76, .66)], [(.25, .40), (.76, .40)]],
    "橋": [[(.02, .70), (.36, .70)], [(.19, .97), (.19, .03)], [(.18, .66), (.02, .32)], [(.21, .60), (.35, .42)], [(.86, .97), (.50, .89)], [(.42, .78), (.97, .78)], [(.68, .92), (.60, .72), (.42, .58)], [(.71, .78), (.97, .58)],
           [(.57, .62), (.57, .48), (.81, .48), (.81, .62), (.57, .62)], [(.44, .04), (.44, .38), (.95, .38), (.95, .08), (.87, .06)], [(.58, .27), (.58, .12), (.80, .12), (.80, .27), (.58, .27)]],
    "番": [[(.80, .97), (.24, .90)], [(.08, .72), (.92, .72)], [(.50, .92), (.50, .48)], [(.30, .87), (.36, .76)], [(.70, .88), (.64, .76)], [(.48, .72), (.30, .58), (.06, .48)], [(.52, .72), (.72, .58), (.95, .48)],
           [(.24, .42), (.24, .04), (.76, .04), (.76, .42), (.24, .42)], [(.50, .42), (.50, .04)], [(.24, .23), (.76, .23)]],
    "モ": [[(.18, .86), (.82, .86)], [(.08, .56), (.92, .56)], [(.46, .86), (.46, .20), (.56, .10), (.86, .10)]],
    "バ": [[(.34, .78), (.26, .45), (.06, .12)], [(.58, .80), (.76, .48), (.92, .14)], [(.74, .97), (.80, .86)], [(.88, .99), (.94, .88)]],
    "ス": [[(.16, .86), (.80, .86), (.62, .50), (.10, .08)], [(.56, .46), (.90, .10)]],
    "A": [[(.12, .05), (.45, .95), (.78, .05)], [(.24, .36), (.66, .36)]], "C": [[(.76, .80), (.50, .95), (.20, .74), (.16, .40), (.28, .12), (.54, .05), (.78, .20)]],
    "G": [[(.76, .80), (.50, .95), (.20, .74), (.16, .40), (.28, .12), (.54, .05), (.78, .16), (.78, .44), (.52, .44)]], "H": [[(.16, .95), (.16, .05)], [(.76, .95), (.76, .05)], [(.16, .50), (.76, .50)]],
    "I": [[(.46, .95), (.46, .05)]], "K": [[(.16, .95), (.16, .05)], [(.76, .95), (.18, .42)], [(.36, .58), (.80, .05)]], "N": [[(.16, .05), (.16, .95), (.76, .05), (.76, .95)]],
    "O": [[(.46, .96), (.18, .74), (.18, .26), (.46, .04), (.74, .26), (.74, .74), (.46, .96)]], "S": [[(.74, .82), (.46, .96), (.20, .76), (.42, .52), (.72, .30), (.48, .04), (.16, .18)]],
    "T": [[(.08, .94), (.84, .94)], [(.46, .94), (.46, .05)]], "U": [[(.16, .95), (.16, .28), (.46, .04), (.76, .28), (.76, .95)]], "W": [[(.04, .95), (.24, .05), (.46, .70), (.68, .05), (.88, .95)]], " ": [],
})


def write(p, r, text, x, y, h, col, gap=1.10, vert=False, w=0.115, sq=1.0):
    """一笔笔写字：x, y 是第一个字的左下角，h 字高，sq 压扁字宽。"""
    for i, ch in enumerate(text):
        ox, oy = (x, y - i * h * gap) if vert else (x + i * h * gap, y)
        for s_ in T.GLYPH[ch]:
            P = (np.asarray(s_, float) + r.normal(0, 0.005, (len(s_), 2))) * [h * sq, h] + [ox, oy]
            d = P[1:] - P[:-1]
            n, q = np.linalg.norm(d, axis=1), (P[1:] + P[:-1]) / 2
            ww = w * (0.72 if len(T.GLYPH[ch]) > 9 else 1.0) * h
            for a in range(len(n)):
                p.strokes(1, (n[a] + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.005, brk=(0.35, 0.6))
            if len(n) > 1:
                p.strokes(len(n) - 1, (ww * 0.98,) * 2, (ww * 0.98,) * 2, [col], xy=P[1:-1], brush="dab", jit=0.004, brk=(0.35, 0.6))


# ============================================================================ 贴图
def tex_asphalt():
    """柏油：一格 3 m，近中性。大软晕、斜干笔、细石子点，几道补过的深浅。"""
    def paint():
        p = K.Painter(PRE + "Asphalt", 1024, 3.0, "#AFADA8", seed=1301)
        t = ["#B4B2AD", "#AFADA8", "#A8A6A2", "#B1AFA7", "#ACADAC"]
        p.strokes(70, (.8, 2.0), (.4, 1.0), t, ang=(.1, .6), brush="wash", alpha=.9, brk=(.35, .65))
        p.strokes(260, (.25, .8), (.04, .12), t, ang=(0, .25), brush="dry", grain=.05, jit=.010, brk=(.25, .75))
        p.strokes(2200, (.010, .024), (.008, .018), ["#C4C2BB", "#9B9994", "#BDB9AF", "#A3A2A0"], ang=(0, 2), brush="dab", brk=(.2, .8))
        p.strokes(26, (.3, 1.0), (.008, .016), ["#9A9894", "#A09E99"], ang=(.2, .7), brush="line", brk=(.1, .3))
        return p.render()
    return K.tex(PRE + "Asphalt", paint)


CELL = dict(main=(.05, 3.50, 1.95, 3.95), en=(2.05, 3.72, 3.95, 3.95), ledF=(2.05, 3.42, 2.95, 3.64), ledS=(3.05, 3.42, 3.95, 3.64), ekimei=(.05, 2.55, 1.95, 3.40), board=(2.05, 2.75, 3.95, 3.32),
            map=(.05, 1.35, 1.35, 2.45), post1=(1.45, 1.35, 2.15, 2.45), post2=(2.25, 1.35, 2.95, 2.45), bus1=(3.05, 1.35, 3.45, 2.65), bus2=(3.55, 1.35, 3.95, 2.65),
            n1=(.05, .85, .45, 1.25), n2=(.55, .85, .95, 1.25), ticket=(1.05, .35, 1.75, 1.25), plaque=(1.85, .75, 2.85, 1.25), bridge=(2.95, .80, 3.95, 1.25), wave=(.05, .35, .95, .75), gate=(1.85, .30, 2.45, .65))


def tex_sign():
    """站名、发车牌、路线图、海报、公交站牌、售票机、桥名：全是原创图案，字一笔笔写。"""
    def paint():
        p, r = K.Painter(PRE + "Sign", 2048, 4.0, "#D9D2C2", tile=False, seed=1302), np.random.default_rng(13)
        W = lambda *a, **k: write(p, r, *a, **k)

        def bg(n, cols, k=5, horiz=True, m=0.0):
            x0, y0, x1, y1 = CELL[n]
            fill(p, x0 + m, y0 + m, x1 - m, y1 - m, cols, n=k, horiz=horiz, over=1.03, jit=.012, grain=.035)
            return x0, y0, x1, y1

        def mount(x, y, w, h, body, snow="#F7F4EA"):
            for k in range(14):
                q = (k + .5) / 14
                at(p, [(x, y + q * h)], w * (1 - q) ** 1.35 + w * .09, h / 14 * 1.5, snow if q > .62 else body, 0, da=0, flip=bool(k % 2))
            for dx, l in ((-.10, .20), (.02, .26), (.12, .17)):
                at(p, [(x + dx * w, y + h * (.64 - l / 2))], h * l, w * .045, snow, pi / 2 + dx, "leaf")
        fill(p, 0, 0, 4, 4, ["#D9D2C2", "#D2CBBA"], n=20, over=1.05)
        wood = ["#5B3A2C", "#533427", "#644232"]
        bg("main", wood, 6); W("河口湖駅", .17, 3.555, .34, "#F6EEDC", 1.24, w=.125)
        bg("en", wood, 3); W("KAWAGUCHIKO", 2.13, 3.775, .125, "#F6EEDC", .80, w=.15); W("STATION", 3.28, 3.775, .125, "#F6EEDC", .74, w=.15)
        for n, t, x in (("ledF", "河口湖", 2.20), ("ledS", "富士山", 3.20)):
            bg(n, ["#23262A", "#1F2226"], 3); W(t, x, 3.455, .155, "#FFB64A", 1.38, w=.13)
        x0, y0, x1, y1 = bg("ekimei", ["#F3F1E8", "#EFEDE3"], 9)
        fill(p, x0, y0 + .20, x1, y0 + .32, ["#3E7FB8", "#4688C0"], n=2, over=1.02)
        fill(p, .86, y0 + .20, 1.14, y0 + .32, ["#F0B648", "#EDB040"], n=2, over=1.0)
        W("河口湖", .48, 2.985, .32, "#2B3A4C", 1.12); W("KAWAGUCHIKO", .56, 2.90, .070, "#2B3A4C", 1.12, w=.16)
        W("富士山", .22, 2.59, .115, "#2B3A4C", 1.12); W("←", .08, 2.59, .11, "#2B3A4C", w=.14); mount(1.72, 2.59, .36, .14, "#5B86AC")
        x0, y0, x1, y1 = bg("board", ["#262A2E", "#22262A"], 6)
        fill(p, x0 + .03, y1 - .12, x1 - .03, y1 - .03, ["#3E7FB8"], n=2, over=1.0); W("河口湖駅", 2.12, y1 - .115, .080, "#F3F1E8", 1.12)
        for i, (a, b, c) in enumerate((("1", "大月", "10 05"), ("2", "富士山", "10 32"), ("1", "大月", "11 04"))):
            y = y1 - .245 - i * .135
            W(a, 2.13, y, .095, "#7BE08A", w=.13); W(b, 2.36, y, .095, "#FFB64A", 1.16, w=.12); W(c, 3.24, y, .095, "#FFB64A", .82, w=.13)
        # 路线图：湖、山、铁路、桥
        x0, y0, x1, y1 = bg("map", ["#DCE3B8", "#D4DDAE", "#E2E7C2"], 9)
        for q, l, w_ in ((1.98, .90, .16), (2.08, 1.02, .16), (2.17, .78, .14), (1.90, .46, .10)):
            at(p, [(.66 + .1 * (q - 2), q)], l, w_, ["#7FB9D8", "#88C0DC"], .06, "flat")
        mount(.72, 1.42, .72, .36, "#6E8FB0")
        P = np.array([(1.26, 1.86), (1.06, 1.78), (.98, 1.84), (.92, 1.88)])
        for a, b in zip(P[:-1], P[1:]):
            d = b - a
            at(p, [(a + b) / 2], np.hypot(*d) * 1.1, .022, "#C9503E", math.atan2(d[1], d[0]), da=0)
        at(p, [(.92, 1.88)], .06, .06, "#C9503E", 0, "dab"); at(p, [(.78, 2.05)], .34, .020, "#F6F2E4", 1.35, da=0)
        at(p, np.stack([r.uniform(.10, 1.30, 60), r.choice([1.55, 1.62, 2.30, 2.36, 2.40], 60) + r.normal(0, .02, 60)], 1), .050, .036, ["#8DB167", "#7DA35B", "#9BBC74"], 1.2, "leaf", da=.6)
        W("河口湖", .30, 2.02, .10, "#2F5E86", 1.12); fill(p, x0, y1 - .10, x1, y1, ["#5B3A2C"], n=2, over=1.0)
        x0, y0, x1, y1 = bg("post1", ["#A9D0DA", "#B9DAE0", "#9CC6D3"], 8)
        mount(1.80, 1.72, .60, .42, "#5B7FA6"); fill(p, x0, y0, x1, 1.70, ["#7FA9C4", "#74A0BD"], n=4, over=1.02)
        at(p, np.stack([r.uniform(x0 + .04, x1 - .04, 60), r.uniform(2.22, 2.42, 60)], 1), .050, .034, ["#F0B9C8", "#F6D3DB", "#E9A3B6"], 0, "dab", da=1.0); W("湖", 1.70, 1.42, .20, "#F6F2E4", w=.12)
        x0, y0, x1, y1 = bg("post2", ["#E9A55A", "#E39A4D", "#EFB26C"], 8)
        mount(2.60, 1.66, .62, .44, "#8C4F4A", "#FBEBD2"); at(p, [(2.76, 2.26)], .18, .18, "#D8553C", 0, "dab"); fill(p, x0, y0, x1, 1.64, ["#6B3F45", "#74464A"], n=4, over=1.02); W("富士", 2.38, 1.42, .18, "#FBEBD2", 1.2, w=.13)
        for n, d in (("bus1", "1"), ("bus2", "2")):
            x0, y0, x1, y1 = bg(n, ["#6E3A33", "#67352F", "#74403A"], 5, False)
            at(p, [((x0 + x1) / 2, y1 - .20)], .27, .27, "#F6EEDC", 0, "dab", brk=(.5, .6)); W(d, x0 + .115, y1 - .295, .19, "#5B2F29", w=.15, sq=.9)
            W("バス", x0 + .11, y1 - .60, .18, "#F6EEDC", 1.15, True)
            for k in range(6):
                at(p, [((x0 + x1) / 2, y0 + .09 + k * .055)], .28 - .05 * (k % 3), .014, "#E5D7C4", 0, "line")
        for n, d in (("n1", "1"), ("n2", "2")):
            x0, y0, x1, y1 = bg(n, ["#6B4436"], 4); at(p, [((x0 + x1) / 2, (y0 + y1) / 2)], .37, .37, "#F6F3E9", 0, "dab", brk=(.5, .6)); W(d, x0 + .085, y0 + .075, .25, "#2B3A4C", w=.15, sq=.92)
        x0, y0, x1, y1 = bg("ticket", ["#C9CDCB", "#C1C6C5", "#D0D3D0"], 6)
        fill(p, x0 + .05, y1 - .16, x1 - .05, y1 - .04, ["#3E7FB8"], n=2, over=1.0); fill(p, x0 + .06, y0 + .42, x0 + .44, y0 + .70, ["#8FC4DA", "#A4D0E0"], n=4, over=1.0)
        for k in range(6):
            at(p, [(x0 + .115 + .13 * (k % 3), y0 + .63 - .13 * (k // 3))], .095, .080, ["#F3CF68", "#F6F3E9"][k % 2], 0, da=0)
        fill(p, x0 + .50, y0 + .42, x1 - .06, y0 + .70, ["#5B6063"], n=3, over=1.0); at(p, [(x0 + .57, y0 + .62), (x0 + .57, y0 + .50)], .10, .022, "#22262A", 0, da=0); fill(p, x0 + .10, y0 + .10, x1 - .10, y0 + .26, ["#4B4F52", "#43484B"], n=2, over=1.0)
        x0, y0, x1, y1 = bg("plaque", ["#EDE6D2", "#E8E0CA"], 5); W("モ1", x0 + .08, y0 + .27, .17, "#7E3426", 1.05, w=.13)
        for k in range(7):
            at(p, [(x0 + .30 + (.35 if k < 3 else .18), y1 - .08 - k * .058)], (.44 if k < 3 else .76) - .06 * (k % 2), .013, "#6B5B4C", 0, "line")
        bg("bridge", ["#4B5358", "#454D52"], 5); W("河口湖大橋", 3.02, .935, .16, "#EFE9D8", 1.10, w=.12)
        x0, y0, x1, y1 = bg("wave", ["#2F62A8", "#2B5B9E", "#356AB1"], 5)
        for k in range(3):
            for i in range(7):
                at(p, [(x0 + .07 + i * .128, y0 + .08 + k * .10)], .12, .022, "#EAF0F2", .5 * (-1) ** i, "leaf")
        x0, y0, x1, y1 = bg("gate", ["#D8DAD6", "#CFD2CF"], 4); at(p, [(x0 + .30, y0 + .20)], .30, .10, "#4FA36A", 0, da=0); W("↑", x0 + .24, y0 + .13, .13, "#F6F3E9", w=.18)
        return p.render()
    return K.tex(PRE + "Sign", paint)


WIN = dict(seatA=(.04, 2.96, 1.96, 3.96), seatB=(2.04, 2.96, 3.96, 3.96), doorw=(.04, 1.86, .54, 2.86), cab=(.64, 1.86, 2.84, 2.86), side=(2.94, 1.86, 3.96, 2.86), tramA=(.04, .76, .74, 1.76), tramB=(.84, .76, 1.54, 1.76),
           tramF=(1.64, .76, 2.34, 1.76), hall=(2.44, .76, 3.96, 1.76), hall2=(1.04, .04, 2.56, .66), dark=(.04, .04, .96, .66))


def tex_win():
    """车窗和站房的窗：每格一扇，画着玻璃后面的样子。白天是青灰玻璃，夜里 glow 点亮。"""
    def paint():
        p, r = K.Painter(PRE + "Win", 1024, 4.0, "#4A6C76", tile=False, seed=1303), np.random.default_rng(31)
        DARK_, MID_, LITE_ = ["#4A6C76", "#426370", "#54777F"], ["#5F858F", "#6A919A", "#587D88"], ["#8FB7BC", "#A9CCCD", "#7FA9B0"]

        def base(n, cols=DARK_, k=7):
            x0, y0, x1, y1 = WIN[n]
            fill(p, x0, y0, x1, y1, cols, n=k, over=1.02, jit=.03, brk=(.2, .6))
            return x0, y0, x1, y1

        def sheen(n, k, L=(.30, .60), a=.95, lim=1.0):
            x0, y0, x1, y1 = WIN[n]
            q = np.stack([r.uniform(x0 + .18, x1 - .18, k), r.uniform(y0 + .25, y0 + (y1 - y0) * lim - .15, k)], 1) if x1 - x0 > .6 else np.stack([r.uniform(x0 + .12, x1 - .12, k), r.uniform(y0 + .2, y1 - .2, k)], 1)
            p.strokes(k, L, (.030, .080), LITE_, xy=q, ang=(a, .04), brush="flat", grain=.05, brk=(.6, .95))
        for n, xs in (("seatA", (.42, .90, 1.38, 1.80)), ("seatB", (.24, .70, 1.18, 1.64))):                     # 特急的大窗：对面的亮窗、行李架、椅背、收拢的窗帘
            x0, y0, x1, y1 = base(n, MID_, 8)
            fill(p, x0 + .20, y0 + .36, x1 - .20, y1 - .22, ["#9CC3CA", "#AACED2", "#8FB8C1"], n=5, over=1.0)
            at(p, [(x0 + q * 1.92, y0 + .58) for q in (.33, .66)], .52, .060, "#5F7F88", pi / 2, da=0)
            at(p, [((x0 + x1) / 2, y1 - .16)], 1.84, .040, "#C9CCC4", 0, da=0); at(p, [((x0 + x1) / 2, y1 - .06)], 1.70, .050, "#F3EED8", 0, da=0, brk=(.8, 1))
            for q in xs:
                at(p, [(x0 + q, y0 + .20)], .46, .30, ["#355F93", "#3C689C"], pi / 2, da=0); at(p, [(x0 + q, y0 + .40)], .28, .12, "#F1EDE2", 0, da=0); at(p, [(x0 + q - .10, y0 + .20)], .40, .040, "#5B86B8", pi / 2, da=0)
            for a in (x0 + .055, x0 + .125, x1 - .055, x1 - .125):
                at(p, [(a, (y0 + y1) / 2)], 1.0, .075, ["#E4DBC2", "#D8CDB0"], pi / 2, da=.004)
            sheen(n, 4, (.4, .8))
        x0, y0, x1, y1 = base("doorw", MID_); fill(p, x0 + .10, y0 + .30, x1 - .10, y1 - .20, ["#9CC3CA", "#AACED2"], n=3, over=1.0); at(p, [((x0 + x1) / 2, y0 + .45)], .8, .030, "#D9C27A", pi / 2, da=0); sheen("doorw", 2, (.25, .4))
        x0, y0, x1, y1 = base("cab", ["#39525C", "#334A55", "#415A63"], 8)                                     # 驾驶室：后面客室的灯、操纵台、椅背
        fill(p, x0 + .55, y0 + .35, x1 - .55, y1 - .22, ["#587D88", "#5F858F"], n=5, over=1.0); at(p, [((x0 + x1) / 2, y1 - .26)], .9, .040, "#DCE5D8", 0, da=0)
        fill(p, x0, y0, x1, y0 + .20, ["#2B3A42", "#26343B"], n=2, over=1.02); at(p, [(x0 + .55, y0 + .30)], .34, .24, "#2B3A42", pi / 2, da=0); at(p, [(x0 + q, y0 + .16) for q in (.4, .62, .84, 1.5)], .13, .040, ["#8FC4DA", "#D9C27A"], 0, da=0)
        sheen("cab", 7, (.5, .9)); base("side", ["#3F5A65", "#486570"], 6); sheen("side", 4, (.4, .7))
        for n in ("tramA", "tramB"):                                                                         # 老电车：木窗框、绿绒椅背、对面的窗
            x0, y0, x1, y1 = base(n, ["#6B5140", "#745846", "#614839"], 6)
            fill(p, x0 + .08, y0 + .38, x1 - .08, y1 - .16, ["#A9C4C2", "#B7CFCA"], n=4, over=1.0); at(p, [((x0 + x1) / 2 + (.1 if n == "tramA" else -.12), y0 + .62)], .60, .050, "#6B5140", pi / 2, da=0)
            fill(p, x0 + .02, y0 + .02, x1 - .02, y0 + .30, ["#4F6F4E", "#587A56"], n=3, over=1.0); at(p, [(x0 + q, y1 - .22) for q in (.20, .48)], .16, .022, "#E8DFC8", pi / 2, da=0); sheen(n, 2, (.3, .5))
        x0, y0, x1, y1 = base("tramF", ["#5A4638", "#634D3E"], 6); fill(p, x0 + .10, y0 + .36, x1 - .10, y1 - .16, ["#8FAFB3", "#A3BFC0"], n=4, over=1.0); sheen("tramF", 3, (.4, .6))
        for n in ("hall", "hall2"):                                                                          # 站房：木墙、吊灯、人的影子、布帘
            x0, y0, x1, y1 = base(n, ["#6A8189", "#73898F", "#617982"], 7); h = y1 - y0
            fill(p, x0 + .06, y0 + .05 * h, x1 - .06, y0 + .42 * h, ["#8E6C4C", "#97744F"], n=4, over=1.0); at(p, [(x0 + q, y1 - .20 * h) for q in (.30, .76, 1.22)], .10, .085, "#F6E2A6", 0, "dab", brk=(.8, 1))
            for a in (x0 + .07, x0 + .17, x1 - .07, x1 - .17):
                at(p, [(a, (y0 + y1) / 2)], h, .11, ["#E8DFC8", "#DDD2B8"], pi / 2, da=.004)
            sheen(n, 5, (.3 * h, .6 * h))
        base("dark", ["#3A4F58", "#344851", "#425862"], 4); sheen("dark", 3, (.2, .4))
        for x0, y0, x1, y1 in WIN.values():                                                                   # 四边压一道深边，把溢出来的笔收干净
            for q in (x0 - .02, x1 + .02):
                at(p, [(q, (y0 + y1) / 2)], y1 - y0 + .06, .042, "#38535D", pi / 2, da=0)
            for q in (y0 - .02, y1 + .02):
                at(p, [((x0 + x1) / 2, q)], x1 - x0 + .06, .042, "#38535D", 0, da=0)
        return p.render()
    return K.tex(PRE + "Win", paint)


# ============================================================================ 材质
M = None


def mats():
    """m5_town 的材质表打底，补上铁道用的。"""
    global M
    M = T.M = T.Mats()
    sign, win = tex_sign(), tex_win()
    for k, t, sp, web in (("ballast", B8.tex_gravel(), 1.3, None), ("asphalt", tex_asphalt(), 3.0, None), ("conc", T.tex_wall(), 5.2, None), ("paver", H8.tex_brick(), (1.6, 2.8), None), ("carpaint", C7.tex_paint(), 3.2, None), ("rubber", C7.tex_trim(), 1.2, None),
                          ("msign", sign, 4.0, None), ("mled", sign, 4.0, dict(tail=T.Mats.SELF)), ("msigncloth", sign, 4.0, dict(side="double")), ("win", win, 4.0, dict(glow=1, glowColor="#FFDFA0"))):
        M.put(k, K.mat_paint("MAT_M13_Rail_" + k.capitalize(), *t, sp), np.ones(3) if k in ("msign", "mled", "msigncloth", "win") else K.mean_hex(t[0]), web)
    M.put("far", PG.mat_vcol("MAT_M13_Rail_Far"), np.ones(3))
    M.put("farwin", K.mat_flat("MAT_M13_Rail_Farwin", "#66848D"), np.ones(3), dict(glow=1, glowColor="#FFC873"))
    M.put("blink", K.mat_flat("MAT_M13_Rail_Blink", "#FF5038"), np.ones(3), dict(tail="c = base * 1.35;"))              # 踏切的红灯：亮着就是亮的，灭由网页藏掉
    for m in M.list:                                                              # 和网页一样剔掉背面，绕反的面在检查图里就能看出来
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    T.LIT = ("glass", "pane", "lamp", "head", "tail", "sign", "signlit", "mled", "msign", "win", "blink")      # 别的脚本载入时会改 T.LIT，这里重新写全


# ============================================================================ 小工具
def cell_uv(P, tab, m=0.026, flip=False):
    x0, y0, x1, y1 = tab
    x0, y0, x1, y1 = x0 + m, y0 + m, x1 - m, y1 - m
    if flip:
        x0, x1 = x1, x0
    return [(x0 + s * (x1 - x0), y0 + t * (y1 - y0)) for s, t in P]


def pic(a, n, x0, x1, z0, z1, y=0.0, mat="msign", back=False, tab=None, flip=False):
    """图集里的一块贴在竖直面上，朝 -y（back 朝 +y）。"""
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    P = P if not back else [P[1], P[0], P[3], P[2]]
    a.put(quad(*P, cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], (tab or CELL)[n], flip=flip)), mat, "#FFFFFF", 0)


def pane(a, n, x0, x1, z0, z1, y=0.0, flip=False, mat="win"):
    pic(a, n, x0, x1, z0, z1, y, mat, tab=WIN, flip=flip)


def strip(a, pts, xs, mat, col, u0=0.0, v0=0.0, k=None, j=0.0, smooth=False, occ=0.8, wear=0.0, uv=True):
    """截面折线 pts=[(y, z)] 沿 X 拉成面；pts 也可以是 x 的函数。截面按“顶面往 +y 走”的方向给，法线就朝外。k(x, y, z) → 倍率。"""
    f = pts if callable(pts) else (lambda x: pts)
    R = np.array([[(x, *q) for q in f(x)] for x in xs], float)
    m, n = R.shape[:2]
    arc = v0 + np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[0][:, 1:], axis=0), axis=1))]
    V = R.reshape(-1, 3)
    F = [(i * n + q, (i + 1) * n + q, (i + 1) * n + q + 1, i * n + q + 1) for i in range(m - 1) for q in range(n - 1)]
    U = np.array([(V[i][0] + u0, arc[i % n]) for g in F for i in g])
    a.put(K.Piece(V, F, np.full(len(F), wear), U), mat, col, j, k=None if k is None else k(V[:, 0], V[:, 1], V[:, 2]), smooth=smooth, occ=occ)


def finish(a, coll, at=(0, 0, 0), lift=0.0, **kw):
    """lift：悬空的件整体抬高了建（烘遮蔽时 z=0 有一块地面），建完放回去。"""
    ob = a.done(coll, (0, 0, 0), **kw)
    if lift:
        ob.data.transform(K.Matrix.Translation((0, 0, -lift)))
    ob.location = at
    bpy.context.view_layer.update()
    return ob


def report(coll):
    for ob in coll.objects:
        if ob.type == "MESH" and not ob.name.startswith(("COL_", "WALK_")):
            v = np.array([ob.matrix_world @ q.co for q in ob.data.vertices])
            print("   %-12s %6d 面  x %.2f…%.2f  y %.2f…%.2f  z %.2f…%.2f  材质 %d" % (ob.name, K.tris_of(ob), v[:, 0].min(), v[:, 0].max(), v[:, 1].min(), v[:, 1].max(), v[:, 2].min(), v[:, 2].max(), len(ob.data.materials)), flush=True)


# ============================================================================ 轨道
def rail_prof(y):
    """50N 级钢轨截面：先轨头（磨亮），再轨腰轨底（锈）。"""
    top = [(y - .0325, .238), (y - .026, RAIL), (y + .026, RAIL), (y + .0325, .238)]
    side = lambda s: [(y + s * .0325, .238), (y + s * .0325, .220), (y + s * .010, .208), (y + s * .010, .146), (y + s * .0635, .126), (y + s * .0635, .100)]
    return top, side(1), side(-1)[::-1]


def track(a, x0, x1, y=0.0, dx=0.65, stones=9.0, seed=3, skip=None):
    """一股道：道床、枕木、扣件、钢轨。x0…x1 必须是 0.65 的整数倍；两端截面固定，首尾能接。skip(x) 为真的枕木和碎石不做（道口板下面）。"""
    r = np.random.default_rng(seed)
    n = int(round((x1 - x0) / dx))
    xs = np.linspace(x0, x1, n + 1)
    ys = np.array([-BED[1], -BED[1], -1.90, -BED[0], -1.14, -.80, -.30, .30, .80, 1.14, BED[0], 1.90, BED[1], BED[1]])
    zs = np.array([-.55, 0.0, .055, BED[2], .108, .088, .080, .080, .088, .108, BED[2], .055, 0.0, -.55])
    wob = r.normal(0, .013, (n + 1, len(ys))) * (np.abs(ys) < 2.2)
    wob[0] = wob[-1] = 0
    dy = r.normal(0, .035, (n + 1, len(ys))) * ((np.abs(ys) > 1.4) & (np.abs(ys) < 2.2))
    dy[0] = dy[-1] = 0
    tone = 1 + r.normal(0, .05, (n + 1, len(ys)))
    tone[0] = tone[-1] = 1
    ix = {round(x, 4): i for i, x in enumerate(xs)}
    dirt = np.where(np.abs(ys) < .62, .82, np.where(np.abs(ys) < 1.2, .92, 1.0))                        # 轨间落着铁锈和油
    strip(a, lambda x: np.stack([y + ys + dy[ix[round(x, 4)]], zs + wob[ix[round(x, 4)]]], 1), xs, "ballast", "#9C9084", v0=0.0, k=lambda *_: (tone * dirt).ravel(), occ=.6)
    m = int(round((x1 - x0) / TIE))
    for i in range(m):
        x = x0 + (i + .5) * TIE
        if skip and skip(x):
            continue
        t = r.normal(1, .05)
        V = [(x + s * w, y + e * L, z) for z, w, L in ((.02, .135, 1.02), (.128, .092, .985)) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        a.put(K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [.3, .5, .3, .5, .3]).box_uv(r), "trim", "#B3AEA3", 0, k=np.full(8, t))
        for s in (-1, 1):
            for e in (-1, 1):
                a.put(box(x - .045, x + .045, y + s * RY + e * .085 - .035, y + s * RY + e * .085 + .035, .12, .158, "b"), "trim", "#6B5648", 0.03)
    seg = np.linspace(x0, x1, max(1, int(round((x1 - x0) / 2.6))) + 1)
    for s in (-1, 1):
        top, a1, a2 = rail_prof(y + s * RY)
        strip(a, top, seg, "rubber", STEELTOP, smooth=False, occ=.2, wear=.3)
        strip(a, a1, seg, "rubber", RUST, occ=.7)
        strip(a, a2, seg, "rubber", RUST, occ=.7)
    for _ in range(int(stones * (x1 - x0))):                                                         # 散在面上的石子
        x, q = r.uniform(x0 + .08, x1 - .08), r.uniform(-1.75, 1.75)
        if abs(abs(q) - RY) < .11 or (skip and skip(x)):
            continue
        d, z0 = r.uniform(.028, .050), float(np.interp(abs(q), [0, .8, 1.14, 1.5, 1.9], [.080, .088, .108, .095, .055]))
        A = r.uniform(0, TAU) + np.arange(4) * TAU / 4
        V = [(x + d * cos(t) * 1.1, y + q + d * sin(t) * .8, z0 - .01) for t in A] + [(x + d * .45 * cos(t + .5), y + q + d * .4 * sin(t + .5), z0 + d * r.uniform(.6, .9)) for t in A]
        a.put(K.Piece(V, [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]).box_uv(r), "ballast", ("#A79B8E", "#8F877E", "#B3A99A")[int(r.integers(3))], .08)


def track_far(a, x0, x1, y=0.0, ties=True):
    """远看的道床：三条面、两根方轨、一排枕木面。"""
    L = [(-BED[1], -.4), (-BED[1], 0), (-BED[0], .10), (BED[0], .10), (BED[1], 0), (BED[1], -.4)]
    strip(a, [(y + p, q) for p, q in L], [x0, x1], "far", "#847A6F")
    if ties:
        for i in range(int(round((x1 - x0) / TIE))):
            x = x0 + (i + .5) * TIE
            a.put(quad((x - .11, y - 1.0, .128), (x + .11, y - 1.0, .128), (x + .11, y + 1.0, .128), (x - .11, y + 1.0, .128)), "far", "#A49F94", 0)
    for s in (-1, 1):
        q = y + s * RY
        strip(a, [(q - .033, .10), (q - .033, RAIL)], [x0, x1], "far", RUST)
        strip(a, [(q - .033, RAIL), (q + .033, RAIL)], [x0, x1], "far", "#B7BBBC")
        strip(a, [(q + .033, RAIL), (q + .033, .10)], [x0, x1], "far", RUST)


# ============================================================================ 列车：车头朝 +X，z=0 是轨面，编组间距 20.0 m
ZP = [(.92, 1.330), (1.10, 1.385), (1.30, 1.400), (2.90, 1.400), (3.08, 1.372), (3.25, 1.300), (3.40, 1.150), (3.52, .900), (3.60, .550), (3.645, 0.0)]      # 离轨面高 → 车体半宽
XE, X0 = 9.75, 8.05                                                            # 车体端面；车头从 X0 开始收圆
WHITE, NAVY, SKY, PALE, ROOF = "#F3F2EC", "#2C4F8F", "#4E9CD2", "#A9D3EA", "#B4BCC0"
WZ = (1.74, 2.68)                                                              # 侧窗下沿、上沿
half = lambda z: float(np.interp(z, [q[0] for q in ZP], [q[1] for q in ZP]))


def ridge_line(x):
    """侧面下半截的山脊剪影：一座宽缓的富士山，两边跟着矮山。"""
    fuji = lambda c, w, h: h * np.clip(1 - np.abs(x - c) / w, 0, 1) ** 1.45
    return 1.12 + np.maximum.reduce([fuji(0.0, 5.2, .47), fuji(-6.4, 3.0, .25), fuji(5.9, 3.2, .28), fuji(-3.9, 2.2, .20), fuji(9.0, 2.4, .20), fuji(-9.4, 2.2, .20), fuji(3.3, 1.9, .16)])


def side_skin(a, xa, xb, doors, wins, cabdoor=None):
    """两侧车身：下面白底山脊，中间一条深蓝窗带，上面白腰线。doors / wins = 车体坐标里的 (中心 x, 宽)。"""
    for s in (-1, 1):
        with a.at((0, 0, 0), 0.0 if s < 0 else pi):
            ua, ub = (xa, xb) if s < 0 else (-xb, -xa)
            loc = lambda c: c if s < 0 else -c
            xs = np.linspace(ua, ub, int(round((ub - ua) / 1.0)) + 1)
            side = lambda z, d=0.0: (-half(z) - d, z)
            strip(a, [side(.92), side(1.10)], xs, "carpaint", "#3A78B4", v0=.62, occ=.6)
            strip(a, [side(1.10), side(1.30), side(1.62)], xs, "carpaint", WHITE, v0=.80, occ=.6, smooth=True)          # 车漆贴图的 v 是离地高度，泥尘只在最底下
            strip(a, [side(2.90), side(3.08), side(3.25)], xs, "carpaint", WHITE, v0=2.60, occ=.5, smooth=True)
            strip(a, [side(z) for z in (3.25, 3.40, 3.52, 3.60, 3.645)], xs, "carpaint", ROOF, v0=1.10, occ=.6, smooth=True)
            g = np.linspace(ua, ub, int(round((ub - ua) / .4)) + 1)
            for d, off, lift_, col in ((.003, .9, .085, PALE), (.007, 0.0, 0.0, SKY)):                                 # 远近两层山
                y = np.minimum(ridge_line((g if s < 0 else -g) - off) + lift_, 1.615)
                V = [(u, *side(z, d)) for u, t in zip(g, y) for z in (1.10, min(1.30, t), max(min(1.30, t) + .002, t))]
                F = [(3 * i + q, 3 * i + 3 + q, 3 * i + 4 + q, 3 * i + 1 + q) for i in range(len(g) - 1) for q in (0, 1)]
                a.put(K.Piece(V, F, None, np.array([(V[i][0], V[i][2] + .3) for f in F for i in f])), "carpaint", col, 0, occ=.3)
            top = float(ridge_line(np.array(0.0)))                                                                 # 富士山顶的雪
            P = [(-.52, top - .062), (-.30, top - .10), (-.12, top - .060), (.06, top - .11), (.24, top - .065), (.40, top - .10), (.52, top - .062), (.13, top + .003), (-.13, top + .003)]
            a.put(K.Piece([(u, *side(z, .011)) for u, z in P], [tuple(range(len(P)))]).box_uv(), "carpaint", WHITE, 0, occ=.2)
            H = [(loc(c) - w / 2, WZ[0], w, WZ[1] - WZ[0]) for c, w in wins]
            T.wall(a, ub, 1.62, 2.90, NAVY, H, "carpaint", 1.6, y=-1.400, x0=ua, dirt=False, eave=False)
            a.uv[-1][:, 1] += 1.62 - a.uv[-1][:, 1].min()
            for i, (u, z, w, h) in enumerate(H):
                pane(a, "side" if w < .8 else ("seatA", "seatB")[(i + (s > 0)) % 2], u, u + w, z, z + h, -1.372, flip=bool(i % 3 == 1))
                V = [(u, -1.40, z), (u + w, -1.40, z), (u + w, -1.40, z + h), (u, -1.40, z + h), (u, -1.37, z), (u + w, -1.37, z), (u + w, -1.37, z + h), (u, -1.37, z + h)]
                a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "rubber", "#2A3138", 0)
                for q in ((u - .035, u + w + .035, z + h, z + h + .035), (u - .035, u + w + .035, z - .035, z), (u - .035, u, z, z + h), (u + w, u + w + .035, z, z + h)):
                    a.put(box(q[0], q[1], -1.409, -1.40, q[2], q[3], "k", .3), "rubber", "#C4CACC", 0)
            for u0, u1 in ((ua, ub),):                                                                             # 窗带上下各一道细线、雨檐
                a.put(box(u0, u1, -1.406, -1.399, 1.605, 1.640, "klr", .2), "carpaint", "#E9C56A", 0)
                a.put(box(u0, u1, -1.330, -1.290, 3.235, 3.275, "klr", .4), "rubber", "#C4CACC", 0)
            for c, w in doors:
                u = loc(c)
                for d, e, col in ((.004, .035, "#22303F"), (.012, 0.0, SKY)):
                    strip(a, [side(z, d) for z in (1.04 - e * .5, 1.30, 2.84 + e)], [u - w / 2 - e, u, u + w / 2 + e], "carpaint", col, v0=.90, occ=.3)
                a.put(box(u - .008, u + .008, -1.418, -1.408, 1.10, 2.84, "ktb"), "rubber", "#22303F", 0)
                for e in (-1, 1):
                    m = u + e * w / 4
                    a.put(box(m - .225, m + .225, -1.4155, -1.405, 1.70, 2.66, "k", .3), "rubber", "#2A3138", 0)
                    pane(a, "doorw", m - .195, m + .195, 1.73, 2.63, -1.4165)
                a.put(cbox(a.rng, u - w / 2 - .04, u + w / 2 + .04, -1.450, -1.36, .985, 1.030, .008), "rubber", "#A9AEB0", 0)                  # 踏板
                a.put(box(u - .30, u + .30, -1.42, -1.40, 2.895, 2.965, "k"), "rubber", "#2A3138", 0)
            if cabdoor:
                u, w = loc(cabdoor), .62
                for d, e, col in ((.004, .025, "#22303F"), (.010, 0.0, NAVY)):
                    strip(a, [side(z, d) for z in (1.06 - e, 1.30, 2.80 + e)], [u - w / 2 - e, u + w / 2 + e], "carpaint", col, v0=.90, occ=.3)
                pane(a, "doorw", u - .19, u + .19, 1.80, 2.62, -1.4135)
                h = u + (.22 if s < 0 else -.22)
                for q in (-.42, .42):
                    bar(a, (u + q, -1.45, 1.15), (u + q, -1.45, 2.35), .022, None, "rubber", "#C4CACC", up=(0, 1, 0), caps=False)
                    for z in (1.17, 2.33):
                        bar(a, (u + q, -1.45, z), (u + q, -1.39, z), .020, None, "rubber", "#C4CACC", caps=False)


def end_wall(a, x, face):
    """平的车端：端墙、贯通门、折棚。face = ±1 是它朝哪边。"""
    with a.at((face * x, 0, 0), 0.0 if face > 0 else pi):
        P = [(-w, z) for z, w in ZP[:-1]] + [(0.0, ZP[-1][0])] + [(w, z) for z, w in ZP[:-1]][::-1]
        P = P[::-1]
        c = K.Piece([(0, y, z) for y, z in P], [tuple(range(len(P)))])
        c.uv = np.array([(P[i][0], .6 + (P[i][1] - .92) * .9) for i in c.F[0]])
        a.put(c, "carpaint", "#D3D9DB", 0, occ=.5)
        a.put(quad((.012, -.42, 1.08), (.012, .42, 1.08), (.012, .42, 2.95), (.012, -.42, 2.95)).box_uv(), "rubber", "#39434B", 0)
        n = 6
        xs = np.linspace(0, .25, n + 1)
        ring = lambda i: [(-.70 + (i % 2) * .045, 1.02 + (i % 2) * .03), (.70 - (i % 2) * .045, 3.06 - (i % 2) * .045)]
        for outer in (True, False):
            V = []
            for i in range(n + 1):
                (y0, z0), (y1, z1) = ring(i)
                e = 0.0 if outer else .10
                V += [(xs[i], y0 + e, z0 + e), (xs[i], y1 - e, z0 + e), (xs[i], y1 - e, z1 - e), (xs[i], y0 + e, z1 - e)]
            F = [(i * 4 + q, i * 4 + (q + 1) % 4, i * 4 + 4 + (q + 1) % 4, i * 4 + 4 + q) for i in range(n) for q in range(4)]
            a.put(K.Piece(V, F if not outer else [f[::-1] for f in F]).box_uv(), "rubber", "#4A5054" if outer else "#33393D", 0, occ=.5)
        (y0, z0), (y1, z1) = ring(n)
        V = [(.25, y0, z0), (.25, y1, z0), (.25, y1, z1), (.25, y0, z1), (.25, y0 + .1, z0 + .1), (.25, y1 - .1, z0 + .1), (.25, y1 - .1, z1 - .1), (.25, y0 + .1, z1 - .1)]
        a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "rubber", "#33393D", 0)
        coupler(a, 0.0, .25)
        for s in (-1, 1):                                                                             # 车端扶梯、跨接线
            for z in np.arange(1.25, 3.0, .32):
                bar(a, (.05, s * 1.02, z), (.05, s * 1.26, z), .022, None, "rubber", "#9AA1A4", caps=False)
            rod(a, [(.0, s * .85, 1.05), (.16, s * .84, .80), (.25, s * .83, .72)], .024, "rubber", "#33393D", 5)


def coupler(a, x0, L):
    a.put(cbox(a.rng, x0 - .55, x0 + L - .10, -.085, .085, .70, .86, .02), "rubber", "#5D6164", 0)
    a.put(cbox(a.rng, x0 + L - .16, x0 + L, -.15, .15, .63, .93, .03, 0.0), "rubber", "#4B4F52", 0)


def bogie(a, x):
    """两轴转向架：轮径 0.86，轴距 2.1。"""
    r = a.rng
    with a.at((x, 0, 0)):
        for e in (-1, 1):
            rod(a, [(e * 1.05, -.80, .43), (e * 1.05, .80, .43)], .075, "rubber", "#5D6164", 8)
            for s in (-1, 1):
                with a.at((e * 1.05, s * .53, .43), R=K.rot(-s * pi / 2, 0, 0)):
                    a.put(K.lathe([(.20, -.02), (.455, -.02), (.455, .005), (.430, .012), (.425, .135), (.37, .135), (.33, .085), (.16, .085), (.12, .16), (.001, .16)], 18), "rubber", "#6E6A66", 0, smooth=True, occ=.5)
                a.put(cbox(r, e * 1.05 - .16, e * 1.05 + .16, s * .98 - .13, s * .98 + .13, .30, .60, .03), "rubber", "#4F5457", 0)
                for q in (-.23, .23):
                    a.put(K.lathe([(.075, 0), (.075, .22)], 8).move(e * 1.05 + q, s * .98, .42), "rubber", "#3E4346", 0, smooth=True)
        for s in (-1, 1):
            V = [(-1.42, .56), (-1.36, .50), (-.72, .50), (-.48, .36), (.48, .36), (.72, .50), (1.36, .50), (1.42, .56), (1.42, .68), (-1.42, .68)]
            P = [(u, s * .98 + d, z) for d in (-.07, .07) for u, z in V]
            n = len(V)
            F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
            a.put(K.Piece(P, F, [.1, .1] + [.4] * n).box_uv(r), "rubber", "#565B5E", 0)
            a.put(K.lathe([(.21, .66), (.25, .70), (.25, .80), (.21, .84), (.25, .88), (.25, .95), (.001, .96)], 12).move(0, s * .98, 0), "rubber", "#3A3F42", 0, smooth=True)
            rod(a, [(-.55, s * 1.10, .62), (.62, s * 1.10, .72)], .030, "rubber", "#7A7F80", 6, True)
        a.put(cbox(r, -.34, .34, -1.02, 1.02, .52, .76, .03), "rubber", "#4F5457", 0)


def underfloor(a, xa, xb, kit):
    a.put(box(xa, xb, -1.26, 1.26, .86, .925, "t"), "rubber", "#4A4F52", 0, occ=.5)
    for x, L, s, h, c in kit:
        a.put(cbox(a.rng, x, x + L, min(s * .62, s * 1.24), max(s * .62, s * 1.24), .88 - h, .88, .02), "rubber", c, 0.02)
        for q in np.arange(x + .22, x + L - .1, .28):
            a.put(box(q - .02, q + .02, min(s * 1.236, s * 1.248), max(s * 1.236, s * 1.248), .88 - h + .07, .82, "kf" if s > 0 else "k"), "rubber", "#6C7275", 0) if h > .4 else None


def aircon(a, x, L=2.7):
    a.put(cbox(a.rng, x - L / 2, x + L / 2, -.92, .92, 3.42, 3.96, .10), "rubber", "#C6CDD0", 0)
    for i in range(7):
        q = x - L / 2 + .30 + i * (L - .60) / 6
        for s in (-1, 1):
            a.put(box(q - .11, q + .11, min(s * .915, s * .930), max(s * .915, s * .930), 3.62, 3.82, "k" if s < 0 else "f"), "rubber", "#5D6568", 0)
    for e in (-1, 1):
        a.put(K.lathe([(.36, 0), (.38, .025), (.33, .03), (.30, .012), (.001, .012)], 16).move(x + e * L * .24, 0, 3.955), "rubber", "#7A8285", 0, smooth=True)


def pantograph(a, x):
    """单臂受电弓，收着：网页没有接触网，升起来就悬在半空。"""
    c, d = "#8C9396", "#5D6568"
    for sx in (-.55, .55):
        for sy in (-.62, .62):
            a.put(K.lathe([(.05, 3.45), (.075, 3.60), (.045, 3.63), (.07, 3.67), (.04, 3.70), (.04, 3.76)], 8).move(x + sx, sy, 0), "rubber", "#E4DFD2", 0, smooth=True)
        bar(a, (x + sx, -.75, 3.79), (x + sx, .75, 3.79), .06, None, "rubber", d)
    for sy in (-.62, .62):
        bar(a, (x - .68, sy, 3.79), (x + .68, sy, 3.79), .06, None, "rubber", d)
    rod(a, [(x + .50, 0, 3.86), (x - .95, 0, 3.98)], .055, "rubber", c, 8, True)
    for s in (-1, 1):
        rod(a, [(x - .93, s * .05, 4.00), (x + .62, s * .30, 4.10)], .028, "rubber", c, 6, True)
    rod(a, [(x + .62, -.42, 4.11), (x + .62, .42, 4.11)], .030, "rubber", d, 6, True)
    for e in (-.14, .14):
        rod(a, [(x + .62 + e, y, 4.16 - .10 * max(0, abs(y) - .5) / .3) for y in (-.80, -.64, -.5, .5, .64, .80)], .026, "rubber", "#3A3F42", 6, True)


# ---------------------------------------------------------------------------- 车头
NOSE = [(.92, 1.46), (1.10, 1.60), (1.30, 1.67), (1.62, 1.70), (1.90, 1.68), (2.25, 1.58), (2.60, 1.42), (2.90, 1.24), (3.08, 1.10), (3.25, .93), (3.40, .74), (3.52, .55), (3.60, .38), (3.645, .20)]
nose_len = lambda z: float(np.interp(z, [q[0] for q in NOSE], [q[1] for q in NOSE]))
NP = 3.1                                                                       # 平面轮廓的方圆程度


def nose(t, z, off=0.0):
    """车头表面上的点。t：−1 是 −Y 侧面接车身处，0 正前方，+1 是 +Y 侧。"""
    def at_(t, z):
        w, L, th = half(z), nose_len(z), np.clip(t, -1, 1) * pi / 2
        return A3(X0 + L * abs(cos(th)) ** (2 / NP), math.copysign(w * abs(sin(th)) ** (2 / NP), th), z)
    p = at_(t, z)
    if off:
        e = 2e-3
        du, dv = at_(min(t + e, 1), z) - at_(max(t - e, -1), z), at_(t, min(z + e, 3.64)) - at_(t, max(z - e, .92))
        p = p + unit(np.cross(du, dv)) * off
    return p


t_y = lambda f: math.copysign(math.asin(abs(f) ** (NP / 2)) / (pi / 2), f)      # 离中线几成宽 → t
t_x = lambda g: 1 - math.asin(np.clip(g, 0, 1) ** (NP / 2)) / (pi / 2)          # 从车身接缝往前几成 → t


def patch(a, ts, zs, off, mat, col="#FFFFFF", uv=None, flip=False):
    """贴在车头表面上的一片。"""
    V = np.array([nose(t, z, off) for z in zs for t in ts])
    n = len(ts)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n - 1)]
    if uv:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V[:n], axis=0), axis=1))]
        s, q = s / s[-1], (np.array(zs) - zs[0]) / (zs[-1] - zs[0])
        U = np.array(cell_uv([(s[i % n], q[i // n]) for f in F for i in f], (WIN if mat == "win" else CELL)[uv], flip=flip))
    else:
        U = np.array([(V[i][1], .55 + (V[i][2] - .92) * .9) for f in F for i in f])                          # 避开车漆贴图最底下的泥尘
    a.put(K.Piece(V, F, None, U), mat, col, 0, smooth=True, occ=.2)


def nose_shell(a):
    ts = np.r_[-1, [-t_x(g) for g in (.12, .30, .50, .70, .86)], [t_y(f) for f in (-.88, -.74, -.5, -.25, 0, .25, .5, .74, .88)], [t_x(g) for g in (.86, .70, .50, .30, .12)], 1]
    ts = np.unique(np.round(ts, 5))
    Z = [q[0] for q in NOSE]
    for z0, z1, col in ((.92, 1.10, "#3A78B4"), (1.10, 1.62, WHITE), (1.62, 2.90, NAVY), (2.90, 3.25, WHITE), (3.25, 3.645, ROOF)):
        patch(a, ts, [z for z in Z if z0 <= z <= z1], 0.0, "carpaint", col)
    patch(a, ts, [1.605, 1.640], .006, "carpaint", "#E9C56A")
    lin = lambda f0, f1, n: [t_y(f) for f in np.linspace(f0, f1, n)]
    patch(a, lin(-.93, .93, 13), [1.84, 2.25, 2.60, 2.90, 3.08, 3.20], .006, "rubber", "#23292E")            # 一整块黑玻璃面
    patch(a, lin(-.90, -.03, 7), [1.90, 2.25, 2.60, 2.92], .013, "win", uv="cab")
    patch(a, lin(.03, .90, 7), [1.90, 2.25, 2.60, 2.92], .013, "win", uv="cab", flip=True)
    patch(a, lin(-.34, .34, 5), [2.96, 3.15], .013, "mled", uv="ledF")
    for s in (-1, 1):
        q = [s * t_x(g) for g in ((.70, .55, .40, .26) if s < 0 else (.26, .40, .55, .70)[::-1])]
        q = sorted(q)
        patch(a, q, [1.88, 2.25, 2.72], .006, "rubber", "#23292E")
        m = [q[0] + .10 * (q[-1] - q[0]), q[1], q[2], q[-1] - .10 * (q[-1] - q[0])]
        patch(a, m, [1.94, 2.25, 2.66], .012, "win", uv="side")
        patch(a, sorted(lin(s * .50, s * .95, 6)), [1.30, 1.56], .006, "rubber", "#23292E")                    # 灯组的黑底
        rod(a, [nose(t_y(s * .16), 1.88, .03), nose(t_y(s * .34), 2.25, .035), nose(t_y(s * .52), 2.62, .03)], .010, "rubber", "#15191C", 4)     # 雨刷
    # 排障器：车头底下一圈围板
    zs, n = [.24, .33, .62, .90], 13
    V = [A3(X0 + .10 + (nose_len(1.1) - .26 - (.10 if z < .3 else 0)) * abs(cos(th)) ** (2 / 2.6), (1.20 if z > .3 else 1.12) * math.copysign(abs(sin(th)) ** (2 / 2.6), th), z) for z in zs for th in np.linspace(-1, 1, n) * pi / 2]
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(3) for i in range(n - 1)]
    p = K.Piece(V, F, np.repeat([.6, .1, 0], n - 1), np.array([(V[i][1], V[i][2] + .9) for f in F for i in f]))
    a.put(p, "carpaint", "#7F8C95", 0, smooth=True, occ=.4)
    a.put(K.Piece(V, [f[::-1] for f in F]).box_uv(), "rubber", "#33393D", 0, occ=.6)
    coupler(a, 9.62, .38)


KIT = dict(A=[(-4.3, 1.5, -1, .50, "#5A6063"), (-2.5, 2.2, -1, .56, "#62686B"), (.1, 1.1, -1, .40, "#4F5558"), (1.6, 2.4, -1, .56, "#5A6063"), (-4.0, 2.4, 1, .56, "#62686B"), (-1.2, 1.4, 1, .44, "#4F5558"), (.6, 2.6, 1, .56, "#5A6063"), (3.4, .8, 1, .40, "#62686B")],
           M=[(-4.5, 2.6, -1, .56, "#5A6063"), (-1.5, 1.3, -1, .46, "#4F5558"), (.2, 1.8, -1, .56, "#62686B"), (2.4, 1.9, -1, .50, "#5A6063"), (-4.4, 1.2, 1, .44, "#4F5558"), (-2.8, 2.8, 1, .56, "#62686B"), (.4, 1.4, 1, .50, "#5A6063"), (2.2, 2.2, 1, .56, "#62686B")])


def car(kind):
    a = T.Asm("Car" + kind, dict(A=1321, M=1322)[kind])
    if kind == "A":
        doors, wins = [(5.35, 1.3), (-6.65, 1.3)], [(c, 1.72) for c in (3.48, 1.48, -.52, -2.52, -4.52)] + [(-8.62, 1.40)]
        side_skin(a, -XE, X0, doors, wins, cabdoor=7.10)
        nose_shell(a)
    else:
        doors, wins = [(6.65, 1.3), (-6.65, 1.3)], [(c, 1.72) for c in (4.60, 2.76, .92, -.92, -2.76, -4.60)] + [(8.62, 1.40), (-8.62, 1.40)]
        side_skin(a, -XE, XE, doors, wins)
        end_wall(a, XE, 1)
    end_wall(a, XE, -1)
    O = [nose(t, .92)[:2] for t in np.linspace(-1, 1, 17)] if kind == "A" else [(XE, -half(.92)), (XE, half(.92))]          # 车底整块封上，不然影子里会漏光
    a.put(K.Piece([(x, y, .922) for x, y in [(-XE, -half(.92)), *O, (-XE, half(.92))][::-1]], [tuple(range(len(O) + 2))]).box_uv(), "rubber", "#4A4F52", 0, occ=.5)
    for x in (-6.9, 6.9):
        bogie(a, x)
    underfloor(a, -XE + .1, X0 if kind == "A" else XE - .1, KIT[kind])
    for x in (4.0, -4.4) if kind == "A" else (-4.6, .2):
        aircon(a, x)
    for x in (.0, -7.4, 7.0) if kind == "A" else (-7.9, 3.0):                      # 通风帽、天线
        a.put(cbox(a.rng, x - .30, x + .30, -.22, .22, 3.60, 3.76, .05), "rubber", "#C6CDD0", 0)
    if kind == "M":
        pantograph(a, 6.5)
        rod(a, [(5.7, .55, 3.70), (3.2, .60, 3.66), (2.0, .62, 3.64)], .022, "rubber", "#33393D", 5)
    with a.at((0, 0, 0)):                                                          # 侧面目的地牌
        for s in (-1, 1):
            with a.at((0, 0, 0), 0.0 if s < 0 else pi):
                u = -.52 if kind == "A" else 1.84
                u = u if s < 0 else -u
                a.put(box(u - .46, u + .46, -1.412, -1.40, 2.72, 2.885, "k", .2), "rubber", "#23292E", 0)
                pic(a, "ledS", u - .42, u + .42, 2.74, 2.87, -1.4135, "mled")
    return a


def ktrain(coll):
    for k, y in (("A", 0.0), ("M", 6.0)):
        p = (0.0, y, 0.0)
        finish(car(k), coll, p, occ=.75)
        for i, (x0, x1, z1) in enumerate(((-10.0, 8.6 if k == "A" else 10.0, 3.6),) + (((8.6, 10.0, 2.9),) if k == "A" else ())):
            put_col(coll, "Car" + k, i + 1, p, x0, x1, -1.42, 1.42, .2, z1)
        put_walk(coll, "Car" + k, 1, p, [[(-9.7, -1.0, 3.60), (8.4 if k == "A" else 9.7, -1.0, 3.60), (8.4 if k == "A" else 9.7, 1.0, 3.60), (-9.7, 1.0, 3.60)]])
        for i, (x, _) in enumerate(((5.35, 0), (-6.65, 0)) if k == "A" else ((6.65, 0), (-6.65, 0))):
            for s in (-1, 1):
                mark(coll, "door_Car%s_%d" % (k, 2 * i + (s > 0)), (x, y + s * 1.42, 1.03), 0.0 if s < 0 else pi, of="Car" + k)
    lin = lambda f0, f1, n: [t_y(f) for f in np.linspace(f0, f1, n)]
    for n, mat, f0, f1, col in (("LightHead", "head", .68, .92, "#FFFFFF"), ("LightTail", "tail", .53, .65, "#FFFFFF")):   # 头灯、尾灯各一个物体，原点同 CarA，网页按前进方向藏一个
        a = T.Asm(n, 1323)
        for s in (-1, 1):
            patch(a, sorted(lin(s * f0, s * f1, 4)), [1.34, 1.43, 1.52], .013, mat, col)
        ob = finish(a, coll, (0, 0, 0), occ=None)
        ob["of"] = "CarA"
    a = T.Asm("Track", 1331)
    track(a, -MOD / 2, MOD / 2, 0.0)
    finish(a, coll, (0, -8, 0), occ=.5)
    a = T.Asm("TrackFar", 1332)
    track_far(a, -MOD / 2, MOD / 2)
    finish(a, coll, (0, -14, 0), occ=None)
    crossing(coll, (14.0, -8.0, 0.0))


# ---------------------------------------------------------------------------- 踏切
def stripes(a, p0, p1, w, n, cols=("#E9B93C", "#2E3032"), t=None, mat="rubber"):
    """黄黑相间的杆。"""
    p0, p1 = A3(*p0), A3(*p1)
    for i in range(n):
        bar(a, p0 + (p1 - p0) * i / n, p0 + (p1 - p0) * (i + 1) / n, w, t, mat, cols[i % 2], up=(0, 1, 0), caps=i in (0, n - 1))


BOOM_L, PIVOT = 6.2, (.64, -.22, .98)                                          # 横杆长、转轴位置


def crossing(coll, p):
    """警报机 + 遮断机，一侧一套：站在路的左边，正面朝 −Y（朝着开过来的车），横杆往 +X 伸过路面。路对面那一套转 180°。"""
    a = T.Asm("Crossing", 1341)
    r = a.rng
    a.put(cbox(r, -.34, .98, -.36, .42, -.50, .12, .03), "trim", "#B9B5AA", 0)
    n = 13
    for i in range(n):                                                                                  # 警报机立柱：黄黑护套
        a.put(K.lathe([(.062, .12 + i * .24), (.062, .12 + (i + 1) * .24)], 12), "rubber", ("#E9B93C", "#2E3032")[i % 2], 0, smooth=True)
    z = .12 + n * .24
    a.put(K.lathe([(.05, z), (.05, z + .30), (.001, z + .32)], 10), "rubber", "#B7BBBA", 0, smooth=True)
    for s in (-1, 1):                                                                                  # 叉形警标
        with a.at((0, -.085 - .012 * (s > 0), 3.05), R=K.rot(0, s * .72, 0)):
            for i in range(5):
                a.put(box(-.60 + i * .24, -.60 + (i + 1) * .24, -.012, .012, -.085, .085, "" if i in (0, 4) else "lr", .3), "rubber", ("#E9B93C", "#2E3032")[i % 2], 0)
    a.put(cbox(r, -.40, .40, -.07, .07, 2.30, 2.40, .02), "rubber", "#2E3032", 0)                       # 灯架和两盏灯
    for s in (-1, 1):
        for back in (False, True):
            with a.at((s * .30, 0, 2.35), pi if back else 0.0):
                a.put(K.lathe([(.001, 0), (.10, .015), (.115, .05), (.115, .11)], 14).turn(pi / 2, 0, 0), "rubber", "#2E3032", 0, smooth=True)
                a.put(disc((0, -.108, 0), .20, 18), "rubber", "#24272A", 0)
                a.put(disc((0, .0, 0), .20, 18).turn(0, 0, pi), "rubber", "#24272A", 0)
                a.put(disc((0, -.112, 0), .098, 16), "rubber", "#8C2A22", 0)
                q = np.linspace(-.2, pi + .2, 9)
                V = np.concatenate([np.stack([.125 * np.cos(q), 0 * q - .108, .125 * np.sin(q)], 1), np.stack([.128 * np.cos(q), -.27 + .06 * (1 - np.sin(np.clip(q, 0, pi))), .128 * np.sin(q)], 1)])
                F = [(k, k + 1, 10 + k, 9 + k) for k in range(8)]
                a.put(K.Piece(np.concatenate([V, V]), F + [tuple(18 + g for g in f[::-1]) for f in F]).box_uv(), "rubber", "#24272A", 0, occ=.4)
    a.put(cbox(r, -.24, .24, -.10, .07, 1.86, 2.08, .015), "rubber", "#2E3032", 0)                      # 列车方向指示
    for s in (-1, 1):
        a.put(poly([(s * .12 - .07, -.103, 1.95), (s * .12 + .07, -.103, 1.95), (s * .12 + .07, -.103, 1.99), (s * .12 - .07, -.103, 1.99)]), "rubber", "#7E3A32", 0)
        a.put(poly([(s * .20, -.103, 1.92), (s * .20, -.103, 2.02), (s * .26 - .03 * s, -.103, 1.97)][::1 if s < 0 else -1]), "rubber", "#7E3A32", 0)
    a.put(K.lathe([(.05, 0), (.07, .02), (.15, .14), (.155, .15), (.13, .13), (.001, .06)], 14).turn(pi / 2, 0, 0).move(0, -.06, 3.42), "rubber", "#C9CCC8", 0, smooth=True)   # 喇叭
    a.put(cbox(r, .44, .84, -.08, .28, .12, 1.12, .03), "rubber", "#D9B24A", 0)                          # 遮断机箱
    a.put(cbox(r, .41, .87, -.11, .31, 1.10, 1.17, .02), "rubber", "#C49C38", 0)
    a.put(box(.50, .78, -.092, -.08, .40, .84, "k", .3), "rubber", "#C49C38", 0)
    rod(a, [(PIVOT[0], PIVOT[1] - .02, PIVOT[2]), (PIVOT[0], -.06, PIVOT[2])], .055, "rubber", "#5D6164", 10, True)
    rod(a, [(-.02, .10, .30), (-.10, .06, .12), (-.10, .10, -.2)], .02, "rubber", "#33393D", 5)
    ob = finish(a, coll, p, occ=.5)
    b = T.Asm("BOOM", 1342)                                                                          # 横杆：平放是放下，绕 Y 转 −swing 抬起
    with b.at((0, 0, 5.0)):
        for s in (-1, 1):
            b.put(box(-.72, .55, s * .045 - .008, s * .045 + .008, -.05, .05, "", .4), "rubber", "#5D6164", 0)
        b.put(cbox(b.rng, -.82, -.46, -.10, .10, -.13, .13, .03), "rubber", "#4F5457", 0)
        n = 14
        for i in range(n):
            x0, x1 = .30 + (BOOM_L - .30) * i / n, .30 + (BOOM_L - .30) * (i + 1) / n
            b.put(K.tube([(x0, 0, 0), (x1, 0, 0)], [.034 - .014 * i / n, .034 - .014 * (i + 1) / n], 8, caps=i in (0, n - 1)), "rubber", ("#E9B93C", "#2E3032")[i % 2], 0, smooth=True)
        for x in (1.9, 3.4, 4.9):                                                                     # 垂下来的反光布条
            b.put(box(x - .03, x + .03, -.006, .006, -.34, -.02, "t"), "rubber", "#D8503C", 0)
    c = tuple(np.add(p, PIVOT))
    bo = finish(b, coll, c, lift=5.0, occ=.4)
    for k, v in dict(swing=1.40, axis="y", of="Crossing").items():
        bo[k] = v
    for s, n in ((-1, "BLINK_L"), (1, "BLINK_R")):                                                    # 亮着的红灯，左右两只物体轮流显示
        a = T.Asm(n, 1343)
        for back in (False, True):
            with a.at((s * .30, 0, 2.35), pi if back else 0.0):
                a.put(disc((0, -.118, 0), .098, 16), "blink", "#FFFFFF", 0)
        ob = finish(a, coll, p, occ=None)
        ob["of"] = "Crossing"
    put_col(coll, "Crossing", 1, p, -.10, .86, -.12, .30, -.3, 3.4)
    mark(coll, "bell_Crossing", tuple(np.add(p, (0, -.1, 3.42))), 0.0, of="Crossing")


# ============================================================================ 河口湖大橋
# 截面（y，朝 +X 看左边是 +Y）：+Y 栏杆 │ 路缘带 0.5 │ 车道 7.0 │ 步道 2.2 │ −Y 栏杆，共 10.4。桥面 z=0，步道和路缘带 z=+0.15。
SPAN, HW, PAVE, CURB = 30.0, 5.20, (-2.55, 4.45), .15
EDGE_IN = 4.93                                                                 # 边梁内沿
DEPTH = (1.72, 1.24)                                                           # 梁高：端头（墩上）、跨中。墩帽顶 −1.70，压进 2 cm
TONG = .04                                                                     # 两端各伸出 4 cm、四周缩 8 mm 的榫头，坡度变化时露出来的是它，不是空隙
CONCR, LIGHTC, ASPH, LINE, AMBER, BRICKC, ALU = "#C9C7BE", "#E4E5E0", "#74767A", "#ECEAE0", "#D9983C", "#B9785A", "#DCE2E5"
MID = (PAVE[0] + PAVE[1]) / 2                                                  # 车道中线 y=0.95，两条车道中心 y=2.70、−0.80
soffit = lambda x: DEPTH[1] + (DEPTH[0] - DEPTH[1]) * min(abs(x) / 15.0, 1.0) ** 2


def deck_top(a, xs, e=0.0, cut=None):
    """桥面一条条拼起来（标线和柏油在同一层，不会闪）。e 往里缩、往下沉多少，给榫头用。"""
    rows = [(PAVE[0], PAVE[0] + .22, "asphalt", ASPH), (PAVE[0] + .22, PAVE[0] + .37, "asphalt", LINE), (PAVE[0] + .37, MID - .075, "asphalt", ASPH), (MID - .075, MID + .075, "asphalt", AMBER),
            (MID + .075, PAVE[1] - .37, "asphalt", ASPH), (PAVE[1] - .37, PAVE[1] - .22, "asphalt", LINE), (PAVE[1] - .22, PAVE[1], "asphalt", ASPH)]
    r = a.rng
    worn = {}

    def tone(x, y, z):                                                         # 轮迹发亮、边上积灰
        k = 1 - .10 * np.exp(-((np.abs(np.abs(y - MID) - 1.75) - .75) / .30) ** 2)
        return k * np.array([worn.setdefault(round(float(u), 3), 1 + r.normal(0, .02)) for u in x])
    for y0, y1, mat, col in rows:
        n = 4 if y1 - y0 > 1 else 1
        strip(a, [(y, -e) for y in np.linspace(y0, y1, n + 1)], xs, mat, col, v0=y0 + 6, k=tone if col == ASPH else None, occ=.6)
    c = CURB - e
    strip(a, [(PAVE[0] - .20, c), (PAVE[0] - .02, c), (PAVE[0], c - .02), (PAVE[0], -e)], xs, "trim", CONCR, wear=.3)                                              # 路缘石
    strip(a, [(PAVE[1], -e), (PAVE[1], c - .02), (PAVE[1] + .02, c), (EDGE_IN, c)], xs, "trim", CONCR, wear=.3)
    strip(a, [(-4.72, c), (-3.8, c), (PAVE[0] - .20, c)], xs, "paver", BRICKC, v0=.35, occ=.7)
    strip(a, [(-EDGE_IN, c), (-4.72, c)], xs, "trim", "#A9A79C")


def girder(a, xs, e=0.0):
    """箱梁和悬臂板、边梁。涂成白灰色，墩上深、跨中浅。"""
    f = lambda s: (lambda x: [(-s * q, z) for q, z in ((2.45 - e, -soffit(x) + e), (2.80 - e, -.62 + e), (2.95 - e, -.50 + e), (HW - e, -.30 + e), (HW - e, .23 - e), (HW - .03 - e, .26 - e), (EDGE_IN + .03 + e, .26 - e), (EDGE_IN + e, .23 - e), (EDGE_IN + e, .10))])
    for s in (1, -1):
        g = f(s) if s > 0 else (lambda x: f(-1)(x)[::-1])
        strip(a, g, xs, "conc", LIGHTC, k=lambda x, y, z: np.where(z < -.45, .96 - .06 * np.clip(-z / 1.7, 0, 1), 1.0), occ=.7, wear=.12)
    strip(a, lambda x: [(2.45 - e, -soffit(x) + e), (0, -soffit(x) + e), (-2.45 + e, -soffit(x) + e)], xs, "conc", "#C3C4BE", occ=.7)


RAILY = 5.065


def handrail(a, xa, xb, posts, step=.195):
    """两侧栏杆：顶上一根粗扁管、靠里一根粗横管、底下一根细的，中间密竖条，每 2 m 一根铸铝柱。照现场照片。"""
    for s in (-1, 1):
        with a.at((0, s * RAILY, 0), 0.0 if s < 0 else pi):
            ua, ub = (xa, xb) if s < 0 else (-xb, -xa)
            seg = np.linspace(ua, ub, max(1, int(round((ub - ua) / 5))) + 1)
            for y, z, w, h, n in ((-.02, 1.20, .150, .100, 8), (.055, .93, .105, .115, 8), (.055, .36, .060, .060, 4)):
                t = np.arange(n) * TAU / n + pi / n
                P = [(y - w / 2 * cos(q), z + h / 2 * sin(q)) for q in t]
                strip(a, P + P[:1], seg, "rubber", ALU, smooth=n > 4, occ=.4)
            for p in posts:
                u = p if s < 0 else -p
                V = [(u + d, y, z) for d in (-.035, .035) for y, z in ((-.095, .24), (.095, .24), (.105, .98), (.045, 1.16), (-.085, 1.16), (-.055, .80))]
                F = [(0, 5, 4, 3, 2, 1), (6, 7, 8, 9, 10, 11)] + [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(1, 6)]
                a.put(K.Piece(V, F, [.2] * 7).box_uv(), "rubber", "#CBD2D6", 0, occ=.5)
            m = int(round((ub - ua) / step))
            for i in range(m):
                u = ua + (i + .5) * (ub - ua) / m
                if min(abs(u - (p if s < 0 else -p)) for p in posts) < .06:
                    continue
                a.put(box(u - .011, u + .011, .040, .070, .385, .885, "tb"), "rubber", "#CBD2D6", 0, occ=.35)


def bridge_cols(coll, name, p, xa, xb, step=2.5):
    """碰撞盒只认水平的盒子，桥段会倾斜，所以切成 2.5 m 一截，跟着抬升时误差不到 6 cm。"""
    n = int(round((xb - xa) / step))
    k = 1
    for i in range(n):
        x0, x1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
        for y0, y1 in ((-HW, -EDGE_IN), (EDGE_IN, HW)):
            put_col(coll, name, k, p, x0, x1, y0, y1, -.30, 1.28)
            k += 1
        put_col(coll, name, k, p, x0, x1, -HW, HW, -.62, -.10)
        put_col(coll, name, k + 1, p, x0, x1, -2.8, 2.8, -soffit(min(abs(x0), abs(x1))) if name == "Span" else -1.7, -.62)
        k += 2


def bridge_walks(coll, name, p, xa, xb):
    put_walk(coll, name, 1, p, flat_walk(xa, xb, -EDGE_IN, PAVE[0], CURB))
    put_walk(coll, name, 2, p, flat_walk(xa, xb, PAVE[0], PAVE[1], 0.0))
    put_walk(coll, name, 3, p, flat_walk(xa, xb, PAVE[1], EDGE_IN, CURB))


def span(coll, p):
    a, h = T.Asm("Span", 1351), SPAN / 2
    with a.at((0, 0, 9.0)):
        xs = np.linspace(-h, h, 17)
        inner = np.r_[-h + .16, xs[1:-1], h - .16]
        deck_top(a, inner)
        for s in (-1, 1):                                                      # 伸缩缝：两端各一条钢梳齿板
            x0, x1 = sorted((s * h, s * (h - .16)))
            strip(a, [(PAVE[0], 0), (PAVE[1], 0)], [x0, x1], "rubber", "#6E7478", occ=.3)
            for y0, y1, z in ((-EDGE_IN, PAVE[0], CURB), (PAVE[1], EDGE_IN, CURB)):
                strip(a, [(y0, z), (y1, z)], [x0, x1], "rubber", "#7D8386", occ=.3)
            for y, d in ((PAVE[0], 1), (PAVE[1], -1)):
                strip(a, [(y, CURB), (y, 0)][::d], [x0, x1], "trim", CONCR)
            t0, t1 = sorted((s * (h - .10), s * (h + TONG)))                   # 榫头
            deck_top(a, [t0, t1], .008)
            girder(a, [t0, t1], .008)
            P = [(-2.44, -DEPTH[0] + .01), (2.44, -DEPTH[0] + .01), (2.79, -.60), (5.19, -.29), (5.19, .24), (4.94, .24), (4.94, CURB - .01), (-4.94, CURB - .01), (-4.94, .24), (-5.19, .24), (-5.19, -.29), (-2.79, -.60)]
            c = K.Piece([(s * (h + TONG), y, z) for y, z in P], [tuple(range(12)) if s > 0 else tuple(range(11, -1, -1))]).box_uv()
            a.put(c, "trim", "#8F908A", 0)
            for e in (-1, 1):                                                  # 栏杆的套管
                for y, z, r_ in ((-.02, 1.20, .040), (.055, .93, .042)):
                    rod(a, [(s * (h - .3), e * RAILY - e * -y, z), (s * (h + TONG), e * RAILY - e * -y, z)], r_, "rubber", "#B5BDC1", 6, True)
        girder(a, xs)
        handrail(a, -h, h, np.arange(-14, 14.1, 2.0))
        for x in (-10.0, 0.0, 10.0):                                           # 中线上的橡胶分道柱
            a.put(K.lathe([(.075, 0), (.070, .02), (.040, .035), (.038, .66), (.001, .68)], 8).move(x, MID, 0), "rubber", "#C4683A", 0, smooth=True)
            for z in (.42, .54):
                a.put(K.lathe([(.0405, z), (.0405, z + .06)], 8).move(x, MID, 0), "rubber", "#F1EEE4", 0, smooth=True)
        for x in (-9.0, 3.0, 12.0):                                            # 排水：路边的铁箅、梁侧的落水管
            for y in (PAVE[0] + .11, PAVE[1] - .11):
                a.put(quad((x - .25, y - .085, .004), (x + .25, y - .085, .004), (x + .25, y + .085, .004), (x - .25, y + .085, .004)).box_uv(), "rubber", "#4B5053", 0)
            for s in (-1, 1):
                rod(a, [(x, s * 4.6, -.30), (x, s * 4.6, -.75)], .05, "rubber", "#8E9597", 6, True)
    ob = finish(a, coll, p, lift=9.0, occ=.7)
    bridge_cols(coll, "Span", p, -h, h)
    bridge_walks(coll, "Span", p, -h, h)
    return ob


def oval(hx, hy, z, n=20, pw=3.2):
    t = np.arange(n) * TAU / n + TAU / n / 2
    return np.stack([hx * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / pw), hy * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / pw), np.full(n, z)], 1)


def pier(coll, p):
    """圆角矩形的墙式桥墩，上面一圈墩帽。水位由地图定，水渍从墩帽往下淌，不画水线。"""
    a = T.Asm("Pier", 1352)
    LEV = [(-1.70, 1.42, 3.25), (-1.72, 1.50, 3.34), (-2.35, 1.50, 3.34), (-2.75, 1.22, 2.95), (-3.4, 1.20, 2.92), (-4.4, 1.20, 2.92), (-5.6, 1.20, 2.92), (-7.2, 1.20, 2.92), (-9.5, 1.20, 2.92), (-13.0, 1.24, 2.98), (-20.0, 1.36, 3.12), (-30.0, 1.50, 3.30)]
    with a.at((0, 0, 40.0)):
        n, r = 20, a.rng
        R = [oval(hx, hy, z, n) for z, hx, hy in LEV]
        V = np.concatenate(R)
        per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(R[3], -1, 0) - R[3], axis=1))]
        F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(len(LEV) - 1) for i in range(n)]
        U = np.array([(per[i + (q in (2, 3))], LEV[j + (q in (1, 2))][0]) for j in range(len(LEV) - 1) for i in range(n) for q in range(4)])
        run = np.clip(r.normal(.35, .4, n), 0, 1)                              # 每一竖条的水渍深浅
        k = np.concatenate([1 - .30 * run * np.interp(z, [-9.5, -3.4, -2.4, -1.7], [.25, 1.0, .5, 0]) + r.normal(0, .015, n) for z, _, _ in LEV])
        a.put(K.Piece(V, F, np.repeat([.5, .3, .35] + [0] * (len(LEV) - 4), n), U), "conc", "#BDBBB1", 0, k=k, smooth=True, occ=.6)
        a.put(K.Piece(R[0], [tuple(range(n))]).box_uv(), "conc", "#A9A89F", 0)
        for y in (-1.8, 1.8):                                                  # 支座
            a.put(cbox(r, -.45, .45, y - .40, y + .40, -1.72, -1.60, .02), "rubber", "#4B5053", 0)
    finish(a, coll, p, lift=40.0, occ=1.2)
    put_col(coll, "Pier", 1, p, -1.5, 1.5, -3.34, 3.34, -2.75, -1.70)
    put_col(coll, "Pier", 2, p, -1.25, 1.25, -2.95, 2.95, -30.0, -2.75)


ABUT = 7.0


def abut(coll, p, name, d):
    """桥台：x=0 接 Span 端头，朝 d 方向 7 m 上岸。左右岸各一个，步道才在同一侧。"""
    a = T.Asm(name, 1353 + (d < 0))
    r = a.rng
    with a.at((0, 0, 12.0)):
        x0, x1 = sorted((0.0, d * ABUT))
        xs = np.linspace(x0, x1, 5)
        deck_top(a, xs)
        for s in (-1, 1):                                                      # 翼墙连边梁
            with a.at((0, s * HW, 0), 0.0 if s < 0 else pi):
                ua, ub = (x0, x1) if s < 0 else (-x1, -x0)
                T.wall(a, ub, -8.0, -.30, CONCR, (), "conc", 1.2, x0=ua, dirt=False, eave=False)
            strip(a, [(s * q, z) for q, z in ((EDGE_IN, .10), (EDGE_IN, .26), (HW + .04, .26), (HW + .04, -.34), (HW, -.34))][::1 if s > 0 else -1], xs, "trim", LIGHTC, wear=.3)
        f = 1.35                                                               # 台身伸到梁下面当座，顶面 −1.70
        q0, q1 = sorted((-d * f, 0.0))
        a.put(box(q0, q1, -HW, HW, -8.0, -1.70, "b" + ("r" if d > 0 else "l"), .1, r), "conc", "#BDBBB1", 0)
        P = [(-HW, -1.72), (HW, -1.72), (HW, .20), (EDGE_IN, .20), (EDGE_IN, CURB - .01), (PAVE[1], CURB - .01), (PAVE[1], -.01), (PAVE[0], -.01), (PAVE[0], CURB - .01), (-EDGE_IN, CURB - .01), (-EDGE_IN, .20), (-HW, .20)]
        a.put(K.Piece([(0, y, z) for y, z in P], [tuple(range(12))[::-1 if d > 0 else 1]]).box_uv(), "conc", "#8F908A", 0, occ=.15)
        P = [(d * ABUT, -HW, -8.0), (d * ABUT, HW, -8.0), (d * ABUT, HW, -.02), (d * ABUT, -HW, -.02)]
        a.put(poly(P if d > 0 else P[::-1]), "conc", CONCR, 0)
        handrail(a, min(d * 1.35, d * ABUT), max(d * 1.35, d * ABUT), [d * 2.4, d * 4.4, d * 6.4])
        for s in (-1, 1):                                                      # 親柱：方石柱，朝路的一面嵌桥名
            y0, y1 = sorted((s * 4.80, s * 5.36))
            q0, q1 = sorted((d * .42, d * 1.32))
            a.put(cbox(r, q0, q1, y0, y1, .05, 1.52, .03), "trim", "#B4B1A6", 0)
            a.put(cbox(r, q0 - .06, q1 + .06, y0 - .06, y1 + .06, 1.50, 1.64, .03), "trim", "#C6C3B8", 0)
            with a.at((d * .87, s * 4.795, 0), pi if s < 0 else 0.0):
                pic(a, "bridge", -.38, .38, .92, 1.26, -.006)
    finish(a, coll, p, lift=12.0, occ=.9)
    lo, hi = sorted((0.0, d * ABUT))
    bridge_cols(coll, name, p, lo, hi, 3.5)
    put_col(coll, name, 90, p, min(-d * 1.35, d * ABUT), max(-d * 1.35, d * ABUT), -HW, HW, -8.0, -1.70)
    bridge_walks(coll, name, p, lo, hi)


def lamp(coll, p):
    """照明灯：弯臂钢杆，立在 +Y 路缘带上（桥坐标 y=4.70, z=0.15），灯臂朝 −Y 伸到车道上方。"""
    a = T.Asm("Lamp", 1355)
    g = "#A9B0B3"
    a.put(cbox(a.rng, -.16, .16, -.16, .16, -.06, .05, .015), "rubber", "#8E9597", 0)
    a.put(K.lathe([(.085, .04), (.082, 1.2), (.070, 4.0), (.058, 6.6)], 10), "rubber", g, 0, smooth=True)
    q = np.linspace(0, pi / 2, 7)
    rod(a, [(0, -1.35 * (1 - cos(t)), 6.55 + 1.35 * sin(t)) for t in q] + [(0, -1.75, 7.93)], .052, "rubber", g, 8, True)
    a.put(box(-.05, .05, -.10, -.075, .55, .95, "k", .3), "rubber", "#7D8488", 0)
    V = K.lathe([(.001, -.09), (.14, -.075), (.19, -.02), (.17, .05), (.09, .10), (.001, .11)], 12)
    V.V = V.V * [1.0, 1.9, .85] + [0, -2.02, 7.95]
    a.put(V, "rubber", "#5D6468", 0, smooth=True)
    a.put(K.Piece(disc((0, -2.02, 7.868), .135, 12, "z", ry=.25).V, [tuple(range(11, -1, -1))]).box_uv(), "lamp", "#FFFFFF", 0)
    finish(a, coll, p, occ=.4)
    put_col(coll, "Lamp", 1, p, -.10, .10, -.10, .10, 0, 7.9)
    mark(coll, "lantern_Lamp", tuple(np.add(p, (0, -2.02, 7.75))), 0.0, reach=11.0, of="Lamp")


def kbridge(coll):
    span(coll, (0, 0, 0))
    pier(coll, (22, 0, 0))
    abut(coll, (30, 0, 0), "AbutR", 1)
    abut(coll, (-24, 0, 0), "AbutL", -1)
    lamp(coll, (0, 12, 0))


def kbridge_far(coll):
    """远看用的两件，坐标和近景一致。栏杆用两条实带代替竖条。"""
    a, h = T.Asm("SpanFar", 1356), SPAN / 2
    xs = [-h - TONG, -7.5, 0.0, 7.5, h + TONG]
    for y0, y1, z, col in ((-EDGE_IN, PAVE[0], CURB, "#A98672"), (PAVE[0], PAVE[1], 0.0, "#7B7D80"), (PAVE[1], EDGE_IN, CURB, "#BDBBB1")):
        strip(a, [(y0, z), (y1, z)], [xs[0], xs[-1]], "far", col)
    for s in (1, -1):
        P = lambda x: [(-s * 2.45, -soffit(x)), (-s * 2.88, -.56), (-s * HW, -.30), (-s * HW, .26), (-s * EDGE_IN, .26)][::s]
        strip(a, P, xs, "far", "#DCDDD7", k=lambda x, y, z: np.where(z < -.5, .80, 1.0))
        for z0, z1, col in ((1.13, 1.26, "#D3D9DC"), (.86, .99, "#C2CACE")):
            strip(a, [(-RAILY * s, z0), (-RAILY * s, z1)][::s], [xs[0], xs[-1]], "far", col)
            strip(a, [(-RAILY * s, z0), (-RAILY * s, z1)][::-s], [xs[0], xs[-1]], "far", col)
    strip(a, lambda x: [(2.45, -soffit(x)), (-2.45, -soffit(x))], xs, "far", "#9C9D98")
    finish(a, coll, (0, 0, 0), occ=None)
    a = T.Asm("PierFar", 1357)
    n = 8
    LEV = [(-1.70, 1.50, 3.34), (-2.35, 1.50, 3.34), (-2.75, 1.22, 2.95), (-30.0, 1.45, 3.25)]
    V = np.concatenate([oval(hx, hy, z, n) for z, hx, hy in LEV])
    F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(3) for i in range(n)] + [tuple(range(n))]
    a.put(K.Piece(V, F).box_uv(), "far", "#B1AFA6", 0, smooth=False)
    finish(a, coll, (22, 0, 0), occ=None)


# ============================================================================ 河口湖駅
# 站房：中间一座横脊大厅（x ±7.85），两边各一翼，屋脊沿 X。正面朝 −Y。墙是单面的，走得进去的只有大厅和它右侧的候车区。
HX, HF, HB, HT, HOV, HOX = 7.85, -5.6, 5.6, .684, .70, .80                     # 大厅半宽、前墙、后墙、屋面坡度、檐口出挑、山面出挑
WL, WR, WF, WB, WT, WOV, WOX = -19.5, 16.5, -4.6, 5.2, .576, .90, .80          # 两翼：左端、右端、前墙、后墙……
EZ, FL, SW, RD = 3.15, .15, .12, .03                                           # 檐口瓦面高、厅内地面、人行道、路面
HAPEX = EZ + (HX + HOV) * HT                                                   # 大厅脊高 9.0
WYM, WRUN = (WF + WB) / 2, (WB - WF) / 2 + WOV
WAPEX = EZ + WRUN * WT                                                         # 两翼脊高 6.5
RW, DW, PLAS, TILEC, SOFF = "#69392D", "#4E3026", "#F0E9D9", "#8F8782", "#B08A66"            # 红褐木构、深褐裙板、白墙、灰褐瓦、檐底木板
INDOOR = A3(1.55, 1.26, .94)                                                   # 屋里的件整体乘这个倍率
OFFICE = -3.6                                                                  # 厅内售票处隔墙的 x


def tiles(a, x0, x1, y0, y1, z, sx, sy, col, mat="conc", gap=.010, jit=.035, bed="#8C877C", skip=None):
    """铺地：一块块四边形，底下垫一张深色的底，缝就露出来。"""
    r = a.rng
    nx, ny = max(1, int(round((x1 - x0) / sx))), max(1, int(round((y1 - y0) / sy)))
    ex, ey = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)
    V, k = [], []
    for j in range(ny):
        for i in range(nx):
            if skip and skip((ex[i] + ex[i + 1]) / 2, (ey[j] + ey[j + 1]) / 2):
                continue
            V += [(ex[i] + gap, ey[j] + gap, z), (ex[i + 1] - gap, ey[j] + gap, z), (ex[i + 1] - gap, ey[j + 1] - gap, z), (ex[i] + gap, ey[j + 1] - gap, z)]
            k += [1 + r.normal(0, jit)] * 4
    a.put(K.Piece(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(len(V) // 4)]).box_uv(r), mat, col, 0, k=np.array(k), occ=.6)
    a.put(quad((x0, y0, z - .008), (x1, y0, z - .008), (x1, y1, z - .008), (x0, y1, z - .008)).box_uv(), "conc", bed, 0)


def slabtop(a, x0, x1, y0, y1, z, mat, col, step=2.6, down=1.5, edges="frkl", k=None):
    """一片地面：顶面分格（遮蔽才烘得上去），四周往地下多做 down，免得边上悬空。"""
    xs, ys = np.linspace(x0, x1, max(1, int(round((x1 - x0) / step))) + 1), np.linspace(y0, y1, max(1, int(round((y1 - y0) / step))) + 1)
    strip(a, [(y, z) for y in ys], xs, mat, col, v0=y0 + 40, k=lambda x, y, _: 1 + .05 * np.sin(x * .9 + y * .6) * np.sin(y * 1.1 - x * .3), occ=.7)
    if edges:
        a.put(box(x0, x1, y0, y1, z - down, z, "tb" + "".join(q for q in "frkl" if q not in edges)), "conc", CONCR, 0)


def kerb(a, p0, p1, z=SW, w=.16, h=.35):
    p0, p1 = A3(*p0, z - h / 2), A3(*p1, z - h / 2)
    L = float(np.linalg.norm(p1 - p0))
    n = max(1, int(round(L / 1.2)))
    for i in range(n):
        beam(a, p0 + (p1 - p0) * (i / n) + unit(p1 - p0) * .006, p0 + (p1 - p0) * ((i + 1) / n), w, h + .01, "conc", "#C2BFB4", j=.03, bevel=.02)


def lite(a, x, z, w, h, nx=2, nz=2, cell="hall", d=.05, frame=RW, sill=True, inset=True, f=.075):
    """木格窗。inset：墙上开了洞，玻璃缩进去；否则整扇贴在墙面外。"""
    g = d if inset else -.030
    if cell in WIN:
        pane(a, cell, x, x + w, z, z + h, g, flip=bool(a.rng.random() < .5))
    else:
        a.put(quad((x, g, z), (x + w, g, z), (x + w, g, z + h), (x, g, z + h), T.glass_uv(cell)), "glass", "#FFFFFF", 0)
    if inset:
        V = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + h), (x, 0, z + h), (x, d, z), (x + w, d, z), (x + w, d, z + h), (x, d, z + h)]
        a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "wood", frame, 0, k=np.full(8, .72))
    for q in ((x - f, x + w + f, z + h, z + h + f), (x - f, x + w + f, z - f, z), (x - f, x, z, z + h), (x + w, x + w + f, z, z + h)):
        a.put(box(q[0], q[1], -.050, 0.0, q[2], q[3], "k", .5, a.rng), "wood", frame, .03)
    for i in range(1, nx):
        u, t = x + w * i / nx, .034 if (nx % 2 == 0 and i == nx // 2) else .016
        a.put(box(u - t, u + t, g - .030, g, z, z + h, "ktb", .3), "wood", frame, .02)
    for i in range(1, nz):
        v = z + h * i / nz
        a.put(box(x, x + w, g - .026, g, v - .016, v + .016, "klr", .3), "wood", frame, .02)
    if sill:
        a.put(cbox(a.rng, x - f - .05, x + w + f + .05, -.10, .01, z - f - .05, z - f, .012), "wood", frame, .02)


def glassdoor(a, x, z, w, h, n=2, frame=RW, cell="hall", d=.06, inset=True):
    """木框玻璃门，一扇扇带下裙板。"""
    g = d if inset else -.030
    for i in range(n):
        u0, u1 = x + w * i / n, x + w * (i + 1) / n
        pane(a, cell, u0, u1, z + .5, z + h, g, flip=bool(i % 2))
        a.put(box(u0, u1, g - .03, g, z, z + .5, "ktb", 0, a.rng), "wood", DW, .03)
        for q in ((u0, u0 + .08, z, z + h), (u1 - .08, u1, z, z + h), (u0 + .08, u1 - .08, z + h - .10, z + h), (u0 + .08, u1 - .08, z + .46, z + .56), (u0 + .08, u1 - .08, z + h * .62, z + h * .62 + .05)):
            a.put(box(q[0], q[1], g - .055, g - .01, q[2], q[3], "k", .4, a.rng), "wood", frame, .03)
        bar(a, (u1 - .16 if i % 2 == 0 else u0 + .16, g - .09, z + .85), (u1 - .16 if i % 2 == 0 else u0 + .16, g - .09, z + 1.30), .03, None, "rubber", "#C9A24C", up=(0, 1, 0))
    for q in ((x - .11, x + w + .11, z + h, z + h + .13), (x - .11, x, z, z + h), (x + w, x + w + .11, z, z + h)):
        a.put(cbox(a.rng, q[0], q[1], -.075, max(d, .02), q[2], q[3], .012), "wood", frame, .03)


def timber(a, segs, w=.15, t=.07, col=RW):
    """墙面上露出来的木构：segs = [((x, z), (x, z))]。"""
    for p, q in segs:
        beam(a, (p[0], -t * .28, p[1]), (q[0], -t * .28, q[1]), t, w, "wood", col, up=(0, 0, 1) if abs(q[0] - p[0]) > abs(q[1] - p[1]) * .2 else (1, 0, 0), segs=2 if math.dist(p, q) > 3 else 1)


def clad(a, L, zt, holes, posts, base=.12, wz=.95):
    """一面外墙：下截深褐立板，上截白墙，柱和横木露在外面。"""
    T.wall(a, L, base - .25, wz, "#3A2820", holes, "wood", 2.8, dirt=False, eave=False)                # 板缝后面垫一层深色
    T.wall(a, L, wz, zt, PLAS, holes, "wall", 1.4, dirt=False)
    T.siding(a, L, base - .25, wz, DW, holes, .20, vertical=True)
    T.waist(a, L, wz + .02, holes, .10, .13, RW, -.035)
    T.waist(a, L, 2.72, holes, .07, .13, RW)
    beam(a, (0, -.02, zt - .10), (L, -.02, zt - .10), .08, .20, "wood", RW, segs=4)
    timber(a, [((min(max(u, .08), L - .08), base - .1), (min(max(u, .08), L - .08), zt)) for u in posts], .16, .08)


def wing_roof(a, s, xo):
    """一翼的两面坡，在大厅屋面底下按天沟线收住。s = ±1 哪一边，xo 山墙外端 x。"""
    c = 1 / math.hypot(1, WT)
    S_ = WRUN / c
    val = lambda q: HX + HOV - q * c * WT / HT - .13                                                   # 坡面高 q 处，大厅屋面在哪个 x
    X1 = abs(xo) + WOX
    for front in (True, False):
        o, u, d = ((0, WF - WOV, EZ), (1, 0, 0), 1) if front else ((0, WB + WOV, EZ), (-1, 0, 0), -1)
        side = s * u[0]                                                                               # +1：外端在 u 的正方向
        up = unit(A3(0, d, WT))
        lo = (lambda q: val(q)) if side > 0 else (lambda q: -X1)
        hi = (lambda q: X1) if side > 0 else (lambda q: -val(q))
        T.slope(a, o, u, up, X1, S_, TILEC, lo, hi, nu=11)
        w0, w1 = (HX + HOV + .02, X1) if side > 0 else (-X1, -HX - HOV - .02)
        T.eave_tiles(a, A3(*o) + A3(*u) * w0, u, up, w1 - w0, TILEC)
        n = -np.cross(A3(*u), up) * .14                                                               # 望板
        P = [A3(*o) + A3(*u) * m + up * q + n for m, q in ((side * (HX - .05), 0), (side * X1, 0), (side * X1, S_), (side * (val(S_) + .1), S_))]
        P = P if side < 0 else P[::-1]
        a.put(poly(P if np.cross(P[1] - P[0], P[2] - P[0])[2] < 0 else P[::-1]), "wood", SOFF, 0)
        q0, q1 = A3(*o) + A3(*u) * w0, A3(*o) + A3(*u) * w1
        beam(a, q0 + [0, 0, -.09], q1 + [0, 0, -.09], .05, .18, "wood", RW, segs=3)
        g = np.cross(A3(*u), A3(0, 0, 1)) * .09 + [0, 0, -.04]
        rod(a, [q0 + g, q1 + g], .055, "trim", "#5F4A42", 6, True)
        for m in np.arange(w0 + .35, w1 - .1, .62):                                                   # 檐下的椽头
            q = A3(*o) + A3(*u) * m
            bar(a, q + [0, d * .06, -.17], q + up * 1.05 + [0, 0, -.17], .07, .10, "wood", RW, caps=True)
        e = A3(*o) + A3(*u) * side * (X1 - .02)
        beam(a, e + [0, 0, -.06], e + up * S_ + [0, 0, -.06], .06, .24, "wood", RW, up=np.cross(A3(*u), up), segs=3)
        rod(a, [e + up * .02 + [0, 0, .075], e + up * S_ + [0, 0, .075]], .062, "tile", TILEC, 5, True)
    T.ridge(a, (s * (val(S_) + .10), WYM, WAPEX), (s * (X1 + .02), WYM, WAPEX), TILEC, ends=(False, True), sag=.02)


def dormer(a, cx, face=1):
    """屋面上的小老虎窗。face=1 在前坡，−1 在后坡。"""
    yf, hw, h = -3.55, .86, .80
    with a.at((cx, 0, 0) if face > 0 else (cx, 2 * WYM, 0), 0.0 if face > 0 else pi):
        zf = EZ + (yf - (WF - WOV)) * WT
        ze = zf + h
        yb = WF - WOV + (ze + (hw + .26) * .62 - EZ) / WT + .15                                       # 小脊伸进大坡的位置
        with a.at((0, 0, 0), pi / 2):
            T.gable_roof(a, yf, yb - .22, -hw, hw, .26, .22, ze - .26 * .62 + .14, .62, TILEC, nu=4, board=RW, soff=SOFF, gutter=None, sag=0)
        with a.at((-hw, yf, 0)):
            T.wall(a, 2 * hw, zf - .10, ze, PLAS, (), "wall", 1, dirt=False, eave=False)
            T.gable(a, 2 * hw, ze, .62, PLAS, n=4)
            lite(a, .20, zf + .10, 2 * hw - .40, h - .22, 4, 2, "lace" if int(cx * 10) % 2 else "drape", inset=False, sill=False, f=.06)
            timber(a, [((.05, zf - .05), (.05, ze)), ((2 * hw - .05, zf - .05), (2 * hw - .05, ze)), ((0, ze + .02), (2 * hw, ze + .02))], .10, .06)
        for s in (-1, 1):
            zr = lambda y: EZ + (y - (WF - WOV)) * WT
            yk = WF - WOV + (ze - EZ) / WT
            P = [(s * hw, yf, zf - .05), (s * hw, yk, ze), (s * hw, yf, ze)]
            a.put(poly(P if s > 0 else P[::-1]), "wall", PLAS, 0)


def porch(a, cx, y0, hw, d, ez, tan, back, name=False):
    """人字门廊：四根柱、一榀露明的山花。y0 是墙面，d 伸出多少，back 屋脊往后伸到哪个 y。"""
    ov, r = .38, a.rng
    with a.at((cx, 0, 0), pi / 2):
        T.gable_roof(a, y0 - d, back - .34, -hw, hw, ov, .34, ez, tan, TILEC, nu=5, board=RW, soff=SOFF, gutter=None, sag=0)
    yf, zp = y0 - d + .10, ez + ov * tan - .16
    for s in (-1, 1):
        for y in (yf, y0 - .14):
            beam(a, (cx + s * (hw - .12), y, .10), (cx + s * (hw - .12), y, zp), .19, .19, "wood", RW, up=(0, 1, 0), segs=2, bevel=.018)
            if y == yf:
                a.put(cbox(r, cx + s * (hw - .12) - .17, cx + s * (hw - .12) + .17, y - .17, y + .17, .0, .42, .025), "conc", "#B9B3A6", .03)
        beam(a, (cx + s * (hw - .12), y0 - d - .24, zp + .02), (cx + s * (hw - .12), y0, zp + .02), .16, .20, "wood", RW)
        beam(a, (cx + s * (hw - .22), yf, zp - .75), (cx + s * (hw - .85), yf, zp - .02), .10, .11, "wood", RW, up=(0, 1, 0))
    beam(a, (cx - hw + .01, yf, zp + .01), (cx + hw - .01, yf, zp + .01), .16, .20, "wood", RW, segs=2)
    top = zp + (hw + .02) * tan - .06
    with a.at((cx - hw, yf + .03, 0)):
        T.gable(a, 2 * hw, zp + .08, tan, PLAS, n=6)
        q = lambda x: zp + .06 + (hw - abs(x - hw)) * tan
        timber(a, [((hw, zp + .1), (hw, q(hw)))] + [((hw + e * k, zp + .1), (hw + e * k, q(hw + e * k))) for e in (-1, 1) for k in ((hw * .36, hw * .68) if hw > 1.8 else (hw * .5,))], .11, .07)
        timber(a, [((0, zp + .02), (hw, q(hw))), ((2 * hw, zp + .02), (hw, q(hw)))], .14, .07)
    with a.at((cx, yf + .03, 0), pi):                                                                 # 山花背面
        a.put(poly([(-hw, -.02, zp + .08), (hw, -.02, zp + .08), (0, -.02, zp + .08 + hw * tan)]), "wall", PLAS, 0)
    if name:
        w = 1.36
        a.put(cbox(r, cx - w - .07, cx + w + .07, yf - .16, yf - .05, zp + .20, zp + .20 + .66 + .10, .02), "wood", DW, 0)
        pic(a, "main", cx - w, cx + w, zp + .25, zp + .25 + .645, yf - .176, "mled")
        a.put(cbox(r, cx - w - .05, cx + w + .05, yf - .16, yf - .08, zp - .42, zp - .10, .015), "wood", DW, 0)
        pic(a, "en", cx - w, cx + w, zp - .41, zp - .41 + .30, yf - .176, "mled")
        for u in (-1.1, 1.1):
            rod(a, [(cx + u, yf - .12, zp - .12), (cx + u, yf - .12, zp + .0)], .012, "rubber", "#33393D", 4)


def wings(a, s):
    """一翼：前后墙、山墙、屋面、老虎窗、门廊。"""
    xo = WR if s > 0 else WL
    xa, xb = (HX, WR) if s > 0 else (WL, -HX)
    L, zt = xb - xa, EZ + WOV * WT - .14
    r = a.rng
    a.put(cbox(r, xa - .02, xb + .02, WF - .10, WB + .10, -1.5, .20, .03), "conc", "#A8A499", 0)
    if s < 0:
        F, D = [(.55, 1.05, 2.05, 1.50), (6.05, 1.05, 2.15, 1.50), (8.95, 1.05, 2.15, 1.50)], (3.45, FL, 1.80, 2.28)
        B, E = [(.60, 1.05, 2.15, 1.50), (3.40, 1.05, 2.15, 1.50), (8.60, 1.05, 2.15, 1.50)], (6.55, FL, 1.0, 2.15)
        PF, PB = (0, 2.85, 3.20, 5.50, 5.82, 8.58, 11.65), (0, 3.10, 5.95, 8.10, 11.0, 11.65)
    else:
        F, D = [(.62, 1.05, 2.15, 1.50), (6.05, 1.05, 2.05, 1.50)], (3.45, FL, 1.80, 2.28)
        B, E = [(.60, 1.05, 2.05, 1.50), (5.95, 1.05, 2.15, 1.50)], (3.75, FL, 1.0, 2.15)
        PF, PB = (0, 3.05, 5.55, 8.65), (0, 3.10, 5.35, 8.65)
    with a.at((xa, WF, 0)):
        clad(a, L, zt, F + [D], PF)
        for i, h in enumerate(F):
            lite(a, *h, 4, 3, ("hall", "hall2")[i % 2])
        glassdoor(a, *D)
        pc = D[0] + D[2] / 2
    with a.at((xb, WB, 0), pi):
        clad(a, L, zt, B + [E], PB)
        for i, h in enumerate(B):
            lite(a, *h, 4, 3, ("hall2", "hall")[i % 2])
        T.door(a, E[0], E[2], E[3], E[1], DW, "frost", True, RW)
    W, G = WB - WF, [(1.20, 1.05, 2.10, 1.50), (6.40, 1.05, 2.10, 1.50)]
    with a.at((xo, WF if s > 0 else WB, 0), pi / 2 if s > 0 else -pi / 2):                            # 山墙
        clad(a, W, zt, G, (0, W / 2, W))
        T.gable(a, W, zt, WT, PLAS, n=8)
        for h in G:
            lite(a, *h, 4, 3)
        lite(a, W / 2 - .85, 4.10, 1.70, .95, 4, 2, "lace", inset=False)
        q = lambda u: zt - .02 + min(u, W - u) * WT
        timber(a, [((u, zt), (u, q(u))) for u in (1.6, 2.9, W - 2.9, W - 1.6, W / 2)[:4]] + [((3.25, 5.22), (W - 3.25, 5.22)), ((.1, zt), (W / 2, q(W / 2))), ((W - .1, zt), (W / 2, q(W / 2)))], .14, .07)
        timber(a, [((W / 2, 5.25), (W / 2, q(W / 2)))], .14, .07)
        T.pipe(a, .30, -.10, .1, zt - .1, "#5F4A42", .04)
    wing_roof(a, s, xo)
    for x in ((-17.7, -11.2) if s < 0 else (10.3, 14.75)):
        dormer(a, x)
    dormer(a, -14.5 if s < 0 else 12.2, -1)
    porch(a, xa + pc, WF, 2.05, 1.95, 2.62, .66, -2.8)
    T.ac(a, xa + (2.0 if s < 0 else 6.4), WB + .42, SW, pi)


def hall_shell(a):
    """大厅的外壳：前后山墙、屋面、门廊、后门雨棚。"""
    zt, L, r = EZ + HOV * HT - .14, 2 * HX, a.rng
    a.put(cbox(r, -HX - .06, HX + .06, HF - .12, HB + .12, -1.5, FL - .02, .03), "conc", "#A8A499", 0)
    F = [(.62, 1.05, 1.95, 1.50), (3.15, 1.05, 1.95, 1.50), (10.60, 1.05, 1.95, 1.50), (13.13, 1.05, 1.95, 1.50)]
    DF, DB = (5.65, FL - .03, 4.40, 2.62), (5.25, FL - .03, 5.20, 2.62)
    B = [(.62, 1.05, 1.95, 1.50), (13.13, 1.05, 1.95, 1.50)]
    q = lambda u: zt + min(u, L - u) * HT
    for front in (True, False):
        H, D = (F, DF) if front else (B, DB)
        with a.at((-HX, HF, 0) if front else (HX, HB, 0), 0.0 if front else pi):
            clad(a, L, zt, H + [D], (0, 2.86, 5.42, L - 5.42, L - 2.86, L) if front else (0, 2.86, 5.0, L - 5.0, L - 2.86, L))
            T.gable(a, L, zt, HT, PLAS, n=14)
            for i, h in enumerate(H):
                lite(a, *h, 4, 3, ("hall", "hall2")[i % 2])
            for u, z, w, c in ((2.75, 4.02, 1.75, "sky"), (L - 4.50, 4.02, 1.75, "sky"), (HX - 1.93, 5.62, 1.80, "blind"), (HX + .13, 5.62, 1.80, "sky")):
                lite(a, u, z, w, .86, 4, 2, c, inset=False)
            timber(a, [((.42, 3.62), (L - .42, 3.62)), ((2.80, 5.25), (L - 2.80, 5.25)), ((4.95, 6.72), (L - 4.95, 6.72))], .18, .08)
            timber(a, [((u, 3.62), (u, q(u) - .05)) for u in (1.35, 2.45, L - 2.45, L - 1.35)] + [((u, 3.62), (u, 6.72)) for u in (5.05, L - 5.05)] + [((HX, 5.25), (HX, 6.72)), ((HX, 3.62), (HX, 5.25)), ((HX - 1.35, 6.72), (HX - 1.35, q(HX - 1.35))), ((HX + 1.35, 6.72), (HX + 1.35, q(HX + 1.35)))], .15, .075)
            timber(a, [((.05, zt - .02), (HX, q(HX) - .12)), ((L - .05, zt - .02), (HX, q(HX) - .12))], .30, .09)
            clock(a, HX, 7.46, -.05)
            u0, u1, z1 = D[0], D[0] + D[2], D[1] + D[3]                                              # 门洞：木门框裹住墙厚，推拉门停在两边
            for x0, x1, z0, z2 in ((u0 - .14, u0, 0, z1 + .16), (u1, u1 + .14, 0, z1 + .16), (u0, u1, z1, z1 + .16)):
                a.put(cbox(r, x0, x1, -.10, .24, z0, z2, .015), "wood", RW, .03)
            for x0, f in ((u0, 1), (u1 - .95, -1)):
                pane(a, "hall", x0, x0 + .95, FL + .45, z1, .10)
                with a.at((0, .10, 0)):
                    for x2, x3, z0, z2 in ((x0, x0 + .07, FL, z1), (x0 + .88, x0 + .95, FL, z1), (x0, x0 + .95, FL, FL + .45), (x0, x0 + .95, z1 - .09, z1), (x0, x0 + .95, 1.55, 1.61)):
                        a.put(box(x2, x3, -.04, .04, z0, z2, "", .4, r), "wood", RW, .03)
                    b = quad((x0 + .95, .0, FL + .45), (x0, .0, FL + .45), (x0, .0, z1), (x0 + .95, .0, z1), T.glass_uv("sky"))
                    a.put(b, "pane", "#FFFFFF", 0)
    with a.at((0, 0, 0), pi / 2):
        T.gable_roof(a, HF, HB, -HX, HX, HOV, HOX, EZ, HT, TILEC, nu=14, board=RW, soff=SOFF, gutter="#5F4A42", sag=.03)
    for s in (-1, 1):                                                                                # 大厅探出两翼之外的侧墙
        for y0, y1 in ((HF, WF), (WB, HB)):
            P = [(s * HX, y0, .1), (s * HX, y1, .1), (s * HX, y1, zt), (s * HX, y0, zt)]
            a.put(poly(P if s > 0 else P[::-1]), "wall", PLAS, 0)
        for y in (HF, HB):                                                                           # 山面的第二道博风板
            e = .40 if y < 0 else -.40
            p0, p1 = A3(s * (HX + HOV - .1), y - e, EZ - .16), A3(0, y - e, HAPEX - .28)
            beam(a, p0, p1, .07, .26, "wood", RW, up=np.cross(unit(p1 - p0), A3(0, 1, 0)), segs=3)
        for y in (HF - .55, HB + .55):                                                               # 托檩伸出头
            for x, z in ((s * 7.2, EZ + 1.35 * HT - .30), (s * 3.9, EZ + 4.65 * HT - .30)):
                beam(a, (x, y - .22, z), (x, y + .70, z), .16, .20, "wood", RW)
    for y in (HF - .55, HB + .55):
        beam(a, (0, y - .22, HAPEX - .42), (0, y + .70, HAPEX - .42), .16, .22, "wood", RW)
    porch(a, 0.0, HF, 2.75, 2.15, 2.74, .70, HF - .10, name=True)
    n = 7                                                                                            # 门楣下的蓝布帘，画着波纹
    for i in range(n):
        x0, w = -2.15 + 4.30 * i / n + .015, 4.30 / n - .03
        p = K.sheet(lambda u, v: np.stack([x0 + u * w, HF - .13 - .02 * np.sin(u * 5 + i) * (1 - v), 2.42 + v * .36], 1), 3, 2, w, .36)
        c = CELL["wave"]
        p.uv = np.stack([c[0] + .02 + (p.uv[:, 0] / w) * (c[2] - c[0] - .04), c[1] + .02 + p.uv[:, 1] / .36 * (c[3] - c[1] - .04)], 1)
        a.put(p, "msigncloth", "#FFFFFF", 0, sway=.03 * (1 - (p.V[:, 2] - 2.42) / .36))
    # 后门雨棚
    P0, up = A3(-5.4, HB + 2.75, 2.72), unit(A3(0, -1, .16))
    T.sheetroof(a, (5.4, HB + 2.75, 2.66), (-1, 0, 0), up, 10.8, 2.80, "#7A5146", "corr", 8, 3)
    a.put(poly([(5.4, HB + 2.75, 2.60), (-5.4, HB + 2.75, 2.60), (-5.4, HB, 3.03), (5.4, HB, 3.03)][::-1]), "wood", SOFF, 0)
    for x in (-5.0, -1.7, 1.7, 5.0):
        beam(a, (x, HB + 2.45, .10), (x, HB + 2.45, 2.56), .15, .15, "wood", RW, up=(0, 1, 0), bevel=.015)
        beam(a, (x, HB + 2.70, 2.50), (x, HB, 2.90), .10, .15, "wood", RW)
    beam(a, (-5.35, HB + 2.45, 2.52), (5.35, HB + 2.45, 2.52), .13, .17, "wood", RW, segs=3)


def clock(a, x, z, y):
    """大钟：白面、十二道刻、两根针（定在 9:40）。"""
    with a.at((x, y, z)):
        a.put(K.lathe([(.001, .0), (.44, .0), (.50, .02), (.50, .10), (.44, .12), (.44, .085), (.001, .085)], 24).turn(pi / 2, 0, 0), "rubber", "#4B3A33", 0, smooth=False)
        a.put(disc((0, -.092, 0), .435, 24), "trim", "#F6F2E6", 0, occ=.2)
        for i in range(12):
            t = TAU * i / 12
            c, d = A3(sin(t), 0, cos(t)), .10 if i % 3 == 0 else .055
            bar(a, c * .40 + [0, -.10, 0], c * (.40 - d) + [0, -.10, 0], .022, .010, "rubber", "#2E3032", up=(0, -1, 0))
        for t, l, w in ((math.radians(290), .24, .036), (math.radians(240), .35, .024)):
            bar(a, (-sin(t) * .06, -.110, -cos(t) * .06), (sin(t) * l, -.110, cos(t) * l), w, .012, "rubber", "#2E3032", up=(0, -1, 0))


def bench(a, x, y, z, L=1.6, yaw=0.0, back=True, col="#A9794E"):
    with a.at((x, y, z), yaw):
        for q in (-.17, 0.0, .17):
            beam(a, (-L / 2, q, .425), (L / 2, q, .425), .15, .045, "wood", col, bevel=.010)
        for e in (-L / 2 + .22, L / 2 - .22):
            a.put(box(e - .03, e + .03, -.22, .24, 0, .40, "t", .3), "rubber", "#3E4346", 0)
            if back:
                bar(a, (e, .24, .10), (e, .33, .86), .05, None, "rubber", "#3E4346", up=(0, 1, 0))
        if back:
            for q in (.62, .78):
                beam(a, (-L / 2, .28 + (q - .62) * .3, q), (L / 2, .28 + (q - .62) * .3, q), .035, .12, "wood", col, bevel=.010)


def hall_inside(a):
    """大厅里面：地砖、内墙、露明木屋架、售票处、检票口、长椅、发车牌。"""
    r, zt, th = a.rng, EZ + HOV * HT - .16, .17
    x0, x1, y0, y1 = -HX + th, HX - th, HF + th, HB - th
    tiles(a, OFFICE, x1 + .02, y0 - .30, y1 + .30, FL, .92, .90, "#CFC4B2", "conc", .008, .03)
    CRM = "#EADFC8"
    F = [(-HX + u, z, w, h) for u, z, w, h in ((10.60, 1.05, 1.95, 1.50), (13.13, 1.05, 1.95, 1.50))]
    H = dict(f=[(-2.20, FL - .1, 4.40, 2.69)] + F, k=[(-2.60, FL - .1, 5.20, 2.69), (HX - 2.57, 1.05, 1.95, 1.50)], r=[], l=[])
    for k, (o, yaw, L, inv) in dict(f=((x1, y0, 0), pi, x1 - x0, lambda h: (x1 - h[0] - h[2], *h[1:])), k=((x0, y1, 0), 0.0, x1 - x0, lambda h: (h[0] - x0, *h[1:])), r=((x1, y1, 0), -pi / 2, y1 - y0, None), l=((x0, y0, 0), pi / 2, y1 - y0, None)).items():
        with a.at(o, yaw):
            h = [inv(q) for q in H[k]]
            T.wall(a, L, FL, .95, "#5B3E2E", h, "wood", 2.4, dirt=False, eave=False)
            T.wall(a, L, .95, zt, CRM, h, "wall", 1.5, dirt=False)
            T.siding(a, L, FL, .95, "#8A5F43", h, .21, vertical=True)
            T.waist(a, L, .98, h, .06, .11, RW)
            if k in "fk":
                T.gable(a, L, zt, HT, CRM, n=10)
                for u, z, w, hh in h[1:]:
                    a.put(quad((u, .10, z), (u + w, .10, z), (u + w, .10, z + hh), (u, .10, z + hh), T.glass_uv("sky")), "pane", "#FFFFFF", 0)
                    for q in ((u - .07, u + w + .07, z + hh, z + hh + .07), (u - .07, u + w + .07, z - .07, z), (u - .07, u, z, z + hh), (u + w, u + w + .07, z, z + hh), (u + w / 2 - .03, u + w / 2 + .03, z, z + hh)):
                        a.put(box(q[0], q[1], -.03, .10, q[2], q[3], "k", .3), "wood", RW, .02)
                for u, z, w in ((L / 2 - 1.93, 5.62, 1.80), (L / 2 + .13, 5.62, 1.80)):
                    a.put(quad((u, -.03, z), (u + w, -.03, z), (u + w, -.03, z + .86), (u, -.03, z + .86), T.glass_uv("sky")), "pane", "#FFFFFF", 0)
                    for q in ((u - .06, u + w + .06, z + .86, z + .92), (u - .06, u + w + .06, z - .06, z), (u - .06, u, z, z + .86), (u + w, u + w + .06, z, z + .86), (u + w / 2 - .02, u + w / 2 + .02, z, z + .86)):
                        a.put(box(q[0], q[1], -.06, 0, q[2], q[3], "k", .3), "wood", RW, .02)
    WC = "#8B5A3E"
    for y in (-2.8, 0.0, 2.8):                                                                       # 露明屋架
        beam(a, (x0, y, 3.52), (x1, y, 3.52), .20, .28, "wood", WC, segs=4)
        beam(a, (0, y, 3.60), (0, y, HAPEX - .35), .18, .18, "wood", WC, up=(0, 1, 0), segs=2)
        for s in (-1, 1):
            beam(a, (s * (HX - .1), y, EZ + .8 * HT - .32), (0, y, HAPEX - .36), .16, .22, "wood", WC, up=(s * HT, 0, 1), segs=3)
            beam(a, (s * .08, y, 4.2), (s * 3.4, y, EZ + (HX + HOV - 3.4) * HT - .38), .13, .15, "wood", WC, up=(0, 1, 0))
            beam(a, (s * 3.9, y, 3.62), (s * 3.9, y, EZ + (HX + HOV - 3.9) * HT - .36), .13, .13, "wood", WC, up=(0, 1, 0))
    for x in (-6.0, -3.9, -1.9, 1.9, 3.9, 6.0):
        z = EZ + (HX + HOV - abs(x)) * HT - .26
        beam(a, (x, y0, z), (x, y1, z), .10, .13, "wood", WC, segs=3)
    # 售票处：隔墙、两个窗口、台面、售票机
    with a.at((OFFICE, y0, 0), pi / 2):                                                              # 局部 x 沿 +Y，−y 朝大厅
        L, h = y1 - y0, [(5.30, 1.10, 1.50, 1.15), (7.20, 1.10, 1.50, 1.15)]
        T.wall(a, L, FL, .95, "#5B3E2E", (), "wood", 2.4, dirt=False, eave=False)
        T.wall(a, L, .95, 3.0, CRM, h, "wall", 1.4, dirt=False)
        T.siding(a, L, FL, .95, "#8A5F43", (), .21, vertical=True)
        a.put(box(0, L, -.10, .12, 2.96, 3.10, "", .4, r), "wood", RW, 0)
        for u, z, w, hh in h:
            lite(a, u, z, w, hh, 2, 1, "hall2", d=.08, sill=False)
        beam(a, (5.10, -.16, 1.04), (8.90, -.16, 1.04), .36, .06, "wood", "#B98A5C", segs=3)
        for u in (5.2, 7.0, 8.8):
            beam(a, (u, -.05, .80), (u, -.30, 1.0), .06, .08, "wood", RW)
        a.put(cbox(r, 5.15, 8.85, -.14, -.04, 2.42, 2.76, .02), "wood", DW, 0)
        pic(a, "en", 5.35, 8.65, 2.45, 2.73, -.156, "mled")
        for u in (2.0, 3.15):                                                                        # 售票机
            a.put(cbox(r, u, u + .82, -.46, .0, FL, 1.95, .03), "rubber", "#B9BFC0", 0)
            pic(a, "ticket", u + .06, u + .76, .78, 1.70, -.474, "mled")
        a.put(cbox(r, 1.85, 4.10, -.40, -.05, 2.10, 2.40, .02), "rubber", "#3E7FB8", 0)
        for u, n_ in ((.45, "post1"), (4.25, "post2")):
            a.put(box(u - .03, u + .73, -.03, 0, 1.17, 2.33, "k", .3), "wood", RW, 0)
            pic(a, n_, u, u + .70, 1.20, 2.30, -.034)
    # 检票口：y=3.7 一排
    yg = 3.7
    for x in (-1.98, -.72, .72, 1.98):
        a.put(cbox(r, x - .13, x + .13, yg - .62, yg + .62, FL, 1.12, .04), "rubber", "#C6CBCB", 0)
        a.put(box(x - .12, x + .12, yg - .50, yg + .50, 1.12, 1.135, "b", .2), "rubber", "#3E7FB8", 0)
        for s in (-1, 1):
            with a.at((x, yg + s * .625, 0), 0.0 if s < 0 else pi):
                pic(a, "gate", -.11, .11, .82, 1.02, -.002, "mled")
    for xa, xb in ((OFFICE + .02, -2.10), (2.10, x1)):
        for z in (.45, .78, 1.08):
            rod(a, [(xa, yg, z), (xb, yg, z)], .025, "rubber", "#8E9699", 7)
        for x in np.linspace(xa + .1, xb - .1, max(2, int((xb - xa) / 1.4) + 1)):
            rod(a, [(x, yg, FL), (x, yg, 1.10)], .028, "rubber", "#8E9699", 7, True)
    a.put(cbox(r, -1.35, 1.35, yg - .36, yg - .20, 2.42, 3.26, .02), "rubber", "#2E3338", 0)              # 发车牌
    pic(a, "board", -1.29, 1.29, 2.455, 3.225, yg - .374, "mled")
    for x in (-1.1, 1.1):
        rod(a, [(x, yg - .28, 3.24), (x, 2.8, 3.42)], .02, "rubber", "#33393D", 5)
    # 右边候车区：背靠背长椅、路线图、小卖部货架、寄物柜
    for y in (-2.6, .2):
        bench(a, 4.9, y, FL, 2.4, 0.0)
        bench(a, 4.9, y + .72, FL, 2.4, pi)
    with a.at((x1, y1, 0), -pi / 2):                                                                 # 右墙：局部 x 沿 −Y
        for u, n_, w, z0, z1 in ((3.0, "map", 1.75, 1.10, 2.58), (5.3, "post2", .80, 1.15, 2.40), (6.4, "post1", .80, 1.15, 2.40)):
            a.put(box(u - .05, u + w + .05, -.05, 0, z0 - .05, z1 + .05, "k", .3), "wood", RW, 0)
            pic(a, n_, u, u + w, z0, z1, -.054)
        for i in range(4):                                                                           # 寄物柜
            for j in range(3):
                u, z = 7.55 + i * .42, FL + .05 + j * .58
                a.put(cbox(r, u + .01, u + .41, -.45, 0, z, z + .56, .015), "rubber", ("#D9893F", "#E09A52", "#CF7F36")[(i + j) % 3], 0)
                a.put(disc((u + .33, -.456, z + .30), .025, 8), "rubber", "#3E4346", 0)
        a.put(cbox(r, 7.50, 9.28, -.47, 0, 1.94, 2.02, .015), "wood", RW, 0)
    if True:                                                                                         # 特产货架
        a.put(cbox(r, 5.55, 7.45, y1 - .50, y1 - .03, FL, 1.0, .02), "wood", "#A9794E", 0)
        a.put(quad((5.60, y1 - .06, 1.0), (7.40, y1 - .06, 1.0), (7.40, y1 - .06, 2.2), (5.60, y1 - .06, 2.2), T.glass_uv("shop")), "glass", "#FFFFFF", 0)
        for q in ((5.52, 5.60, 1.0, 2.28), (7.40, 7.48, 1.0, 2.28), (5.52, 7.48, 2.2, 2.28)):
            a.put(box(q[0], q[1], y1 - .32, y1 - .03, q[2], q[3], "", .3, r), "wood", RW, 0)
        for i in range(14):
            q = 5.65 + i * .125
            a.put(cbox(r, q, q + .10, y1 - .44, y1 - .30, 1.0, 1.0 + r.uniform(.07, .16), .008), "trim", ("#C9583F", "#F1EADA", "#5C8F86", "#E3B24C")[i % 4], .04)
    for x, y in ((1.6, -2.8), (5.2, -2.8), (1.6, 0.0), (5.2, 0.0), (-1.6, -2.8), (-1.6, 0.0)):         # 吊灯
        rod(a, [(x, y, 2.98), (x, y, 3.40)], .010, "rubber", "#33393D", 4)
        a.put(K.lathe([(.05, .20), (.10, .17), (.26, .02), (.27, 0), (.24, .01), (.08, .15)], 14).move(x, y, 2.80), "rubber", "#5B4238", 0, smooth=True)
        a.put(K.lathe([(.001, -.075), (.055, -.055), (.075, 0), (.055, .055), (.02, .09)], 10).move(x, y, 2.84), "lamp", "#FFFFFF", 0, smooth=True)


# ---------------------------------------------------------------------------- 站前广场
PX, KY, ISL = (-24.0, 18.7), -10.5, (-15.0, 9.0, -16.7, -13.7)                 # 广场左右、人行道外沿、候车岛
TRAM = (21.5, -14.9)                                                           # 老电车停的位置（中心）
TBED = 8.45                                                                    # 它脚下那段轨道的半长（26 根枕木）


def lamp_post(a, x, y, z=SW, twin=True):
    """仿古双头灯。"""
    c = "#3B4A44"
    a.put(K.lathe([(.17, -.1), (.17, .10), (.11, .20), (.085, .85), (.10, .90), (.055, 1.0), (.045, 3.5), (.07, 3.55), (.04, 3.66), (.03, 3.95), (.05, 4.0), (.001, 4.08)], 10).move(x, y, z), "rubber", c, 0, smooth=True)
    for s in (-1, 1) if twin else (1,):
        rod(a, [(x, y, z + 3.42), (x + s * .22, y, z + 3.60), (x + s * .42, y, z + 3.58), (x + s * .48, y, z + 3.46)], .020, "rubber", c, 6)
        q = A3(x + s * .48, y, z + 3.02)
        a.put(K.lathe([(.05, 0), (.075, .03), (.13, .30)], 6).move(*q), "lamp", "#FFFFFF", 0)
        a.put(K.lathe([(.02, -.05), (.06, -.02), (.055, .01)], 6).move(*q), "rubber", c, 0)
        a.put(K.lathe([(.165, .30), (.16, .32), (.07, .41), (.03, .43), (.02, .47), (.001, .47)], 6).move(*q), "rubber", c, 0)
        for t in np.arange(6) * TAU / 6:
            rod(a, [q + [.076 * cos(t), .076 * sin(t), .03], q + [.133 * cos(t), .133 * sin(t), .30]], .008, "rubber", c, 4)


def blooms(a, x, z, w, col):
    """花箱里的一格：底下一层密叶，挑出一朵朵五瓣小花，前沿垂几枝。"""
    r = a.rng
    m = 22                                                                            # 整包离 5 MB 不远，叶子少而大
    q = r.uniform(-1, 1, (m, 2)) * (w * .56, .21)
    for (u, v), t in zip(q, r.random(m)):                                             # 叶
        e = unit(A3(u * .9, v * 1.6, .55) + r.normal(0, .30, 3))
        s = unit(np.cross(e, r.normal(0, 1, 3)))
        L, o = r.uniform(.15, .23), A3(x + u, v, z + .02 + .10 * t)
        a.put(K.Piece([o, o + e * L * .5 + s * L * .24, o + e * L, o + e * L * .5 - s * L * .24], [(0, 1, 2, 3)]), "plant", ("#5E9142", "#79AB54", "#8BBB5C", "#4F7F3A")[int(r.integers(4))], .05, k=A3(.62, .92, 1.1, .92)[[0, 1, 2]].tolist() + [.92], sway=np.array([0, .5, 1, .5]) * .012, nrm=np.tile(unit(e * .5 + A3(0, 0, .8)), (4, 1)))
    for k in range(5):                                                                 # 花：五瓣，花心略暗
        u, v = r.uniform(-.52, .52) * w, r.uniform(-.24, .20)
        c, n = A3(x + u, v, z + .17 + r.uniform(0, .10) - .10 * (v < -.16)), unit(A3(r.normal(0, .25), -.55 + r.normal(0, .25), .9))
        s = unit(np.cross(n, A3(1, .2, 0)))
        t, R_, f = np.cross(n, s), r.uniform(.048, .066), r.uniform(0, 1)
        P = [c + n * .004] + [c + (s * cos(b) + t * sin(b)) * R_ * d + n * h for i in range(5) for b, d, h in (((i + f) * TAU / 5 - .42, .72, .006), ((i + f) * TAU / 5, 1.05, .016), ((i + f) * TAU / 5 + .42, .72, .006))]
        a.put(K.Piece(P, [(0, 1 + 3 * i, 2 + 3 * i, 3 + 3 * i) for i in range(5)]), "plant", col, .06, k=[.80] + [1.0, 1.08, 1.0] * 5, sway=.010, nrm=np.tile(unit(n + A3(0, 0, .4)), (16, 1)))
    for k in range(1):                                                                 # 垂到木板外面的枝
        u = x + r.uniform(-.5, .5) * w
        for i in range(4):
            o, e, L = A3(u + .02 * i, -.25 - .012 * i, z + .02 - .055 * i), unit(A3(r.normal(0, .8), -.6, -.35)), .10
            s = unit(np.cross(e, A3(0, 0, 1)))
            a.put(K.Piece([o, o + e * L * .5 + s * L * .3, o + e * L, o + e * L * .5 - s * L * .3], [(0, 1, 2, 3)]), "plant", ("#5E9142", "#79AB54")[i % 2], .05, sway=np.array([0, .5, 1, .5]) * .012, nrm=np.tile(unit(A3(0, -.7, .6)), (4, 1)))


def planter(a, x, y, z=SW, L=1.6, yaw=0.0, seed=0):
    """木花箱。"""
    r = a.rng
    with a.at((x, y, z), yaw):
        for s in (-1, 1):
            for i in range(3):
                beam(a, (-L / 2, s * .24, .10 + i * .135), (L / 2, s * .24, .10 + i * .135), .04, .128, "wood", "#8A5F43", bevel=.008)
        for e in (-1, 1):
            a.put(box(e * L / 2 - .025, e * L / 2 + .025, -.25, .25, .03, .47, "b", .4, r), "wood", "#7A5239", 0)
        a.put(quad((-L / 2, -.23, .40), (L / 2, -.23, .40), (L / 2, .23, .40), (-L / 2, .23, .40)).box_uv(), "wood", "#5B4636", 0)
        n = max(2, int(L / .42))
        for i in range(n):
            fl = ("#E27A90", "#F2EBDC", "#E9B64A", "#9A8CC6")[(i + seed) % 4]
            blooms(a, -L / 2 + (i + .5) * L / n, .44, L / n, fl)


def shelter(a, cx, cy, L, no):
    """公交站台的木棚：红褐柱梁，椽子上铺平缓的铁皮顶。no 是站牌号。"""
    z, r = SW + .03, a.rng
    hs = np.linspace(-L / 2 + .45, L / 2 - .45, 4)
    for x in hs:
        for s in (-1, 1):
            a.put(cbox(r, cx + x - .13, cx + x + .13, cy + s * .80 - .13, cy + s * .80 + .13, z - .05, z + .22, .02), "conc", "#B9B3A6", .03)
            beam(a, (cx + x, cy + s * .80, z + .2), (cx + x, cy + s * .80, z + 2.42), .14, .14, "wood", RW, up=(0, 1, 0), segs=2, bevel=.014)
            beam(a, (cx + x, cy + s * .80, z + 1.95), (cx + x + (.42 if x < 0 else -.42), cy + s * .80, z + 2.38), .07, .09, "wood", RW, up=(0, 1, 0))
        beam(a, (cx + x, cy - 1.15, z + 2.56), (cx + x, cy + 1.15, z + 2.56), .11, .16, "wood", RW)
    for s in (-1, 1):
        beam(a, (cx - L / 2, cy + s * .80, z + 2.44), (cx + L / 2, cy + s * .80, z + 2.44), .13, .18, "wood", RW, segs=3)
    for x in np.arange(-L / 2 + .12, L / 2, .46):
        bar(a, (cx + x, cy - 1.42, z + 2.66), (cx + x, cy + 1.42, z + 2.76), .06, .09, "wood", "#8A4A3A")
    up = unit(A3(0, 1, .035))
    T.sheetroof(a, (cx - L / 2 - .12, cy - 1.50, z + 2.72), (1, 0, 0), up, L + .24, 3.0, "#8A4F43", "corr", 8, 3)
    a.put(poly([(cx - L / 2 - .1, cy - 1.48, z + 2.71), (cx + L / 2 + .1, cy - 1.48, z + 2.71), (cx + L / 2 + .1, cy + 1.48, z + 2.815), (cx - L / 2 - .1, cy + 1.48, z + 2.815)][::-1]), "wood", "#9A6A4C", 0)
    for s in (-1, 1):
        beam(a, (cx - L / 2 - .15, cy + s * 1.50, z + 2.72 + .05 * (s > 0)), (cx + L / 2 + .15, cy + s * 1.50, z + 2.72 + .05 * (s > 0)), .05, .24, "wood", RW, segs=3)
        beam(a, (cx + s * (L / 2 + .13), cy - 1.5, z + 2.73), (cx + s * (L / 2 + .13), cy + 1.5, z + 2.78), .05, .24, "wood", RW, segs=2)
    for x in (-L / 4 + .1, L / 4 - .1):
        bench(a, cx + x, cy + .48, z - .03, 1.9)
    with a.at((cx - L / 2 + .9, cy + .78, z)):                                                       # 时刻表
        a.put(box(-.38, .42, -.05, .0, .95, 1.95, "", .3), "wood", DW, 0)
        pic(a, "map", -.34, .38, 1.0, 1.90, -.054)
    with a.at((cx - L / 2 - .75, cy - .30, z)):                                                      # 站牌柱
        a.put(cbox(r, -.28, .28, -.16, .16, -.05, 2.62, .03), "wood", "#6B3A30", 0)
        a.put(cbox(r, -.34, .34, -.21, .21, -.05, .16, .03), "conc", "#B4AEA2", 0)
        pic(a, "bus%d" % no, -.24, .24, .72, 2.40, -.174, "mled")
        pic(a, "bus%d" % no, -.24, .24, .72, 2.40, .174, "mled", back=True)


def plaza(a):
    """广场：人行道、柏油环路、候车岛、车位线、灯、花箱、站名牌。"""
    x0, x1 = PX
    r = a.rng
    door = lambda x, y: y > WF - .02 and WL < x < WR
    tiles(a, x0, x1, KY + .16, WF, SW, .60, .59, "#CDB49A", "paver", .006, .045, "#9C8D7C", lambda x, y: y > HF - .1 and abs(x) < HX + .1)
    slabtop(a, x0, x1, -24.0, KY, RD, "asphalt", "#85878A", 2.6)
    a.put(box(x0, x1, KY, WF, -1.5, SW - .02, "tbf" + "r"), "conc", CONCR, 0)
    kerb(a, (x0, KY + .08), (x1, KY + .08))
    # 候车岛：两头收圆
    ix0, ix1, iy0, iy1 = ISL
    R_, cy = (iy1 - iy0) / 2, (iy0 + iy1) / 2
    t = np.linspace(-pi / 2, pi / 2, 9)
    O = np.concatenate([np.stack([ix1 - R_ + R_ * np.cos(t), cy + R_ * np.sin(t)], 1), np.stack([ix0 + R_ - R_ * np.cos(t), cy - R_ * np.sin(t)], 1)])
    I = np.concatenate([np.stack([ix1 - R_ + (R_ - .18) * np.cos(t), cy + (R_ - .18) * np.sin(t)], 1), np.stack([ix0 + R_ - (R_ - .18) * np.cos(t), cy - (R_ - .18) * np.sin(t)], 1)])
    n, zt = len(O), SW + .03
    V = [(*p, RD - .2) for p in O] + [(*p, zt - .02) for p in O] + [(*(p + (q - p) * .15), zt) for p, q in zip(O, I)] + [(*q, zt) for q in I]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(3) for i in range(n)]
    a.put(K.Piece(V, F, np.repeat([0, .7, .1], n)).box_uv(r), "conc", "#CBC7BB", 0)
    tiles(a, ix0 + R_, ix1 - R_, iy0 + .18, iy1 - .18, zt, .60, .59, "#B98C72", "paver", .006, .045, "#8E7A6A")
    for e, k in ((ix0 + R_, slice(9, 18)), (ix1 - R_, slice(0, 9))):
        a.put(K.Piece([(*q, zt) for q in I[k]], [tuple(range(9))]).box_uv(r), "paver", "#B98C72", 0)
    # 标线（抬 1.2 cm）
    zl, WHT, YEL = RD + .012, "#EDEBE2", "#E2B64A"
    line = lambda xa, xb, ya, yb, c=WHT: a.put(quad((xa, ya, zl), (xb, ya, zl), (xb, yb, zl), (xa, yb, zl)).box_uv(r), "asphalt", c, .02, occ=.2)
    for i in range(7):                                                                               # 斑马线：大门正对候车岛
        line(-2.6 + i * .80, -2.15 + i * .80, iy1 + .25, KY - .25)
    for xa, xb in ((-13.6, -8.6), (-7.2, -4.2), (4.0, 8.4)):                                        # 靠站区
        line(xa, xb, KY - .30, KY - .18, YEL)
    for xa in (-13.4, -1.6):
        line(xa, xa + 9.6, iy0 - 2.75, iy0 - 2.63); line(xa, xa + .12, iy0 - 2.63, iy0 - .20); line(xa + 9.48, xa + 9.60, iy0 - 2.63, iy0 - .20)
    line(x0 + .6, x1 - .6, -23.55, -23.42)
    for xa, d in ((12.2, -1), (-19.6, -1), (-6.0, 1)):                                              # 箭头
        y = -12.1 if d < 0 else -21.4
        a.put(K.Piece([(xa - d * 1.5, y - .09, zl), (xa + d * .4, y - .09, zl), (xa + d * .4, y + .09, zl), (xa - d * 1.5, y + .09, zl), (xa + d * .4, y - .34, zl), (xa + d * 1.5, y, zl), (xa + d * .4, y + .34, zl)],
                      [(0, 1, 2, 3)[::d], (4, 5, 6)[::d]]).box_uv(), "asphalt", WHT, 0, occ=.2)
    a.put(disc((14.2, -18.8, RD + .010), .32, 14, "z"), "rubber", "#6B7072", 0)                      # 井盖
    shelter(a, -8.8, cy, 7.4, 1)
    shelter(a, 3.0, cy, 7.4, 2)
    for x, y in ((-18.6, KY + .75), (-10.6, KY + .75), (6.6, KY + .75), (14.4, KY + .75)):
        lamp_post(a, x, y)
    for i, (x, y, L, w) in enumerate(((-20.4, -5.35, 1.7, 0), (-12.3, -5.35, 1.7, 0), (-9.3, -5.35, 1.5, 0), (9.0, -5.35, 1.3, 0), (15.4, -5.35, 1.7, 0), (-4.3, -6.2, 1.5, 0), (4.3, -6.2, 1.5, 0), (-6.6, -6.2, 1.5, 0), (6.6, -6.2, 1.5, 0),
                                      (-22.6, -9.0, 1.7, pi / 2), (9.6, KY + .62, 1.7, 0), (11.6, KY + .62, 1.7, 0), (-14.0, KY + .62, 1.7, 0))):
        planter(a, x, y, SW, L, w, i)
    for x in (-13.6, 7.7):
        planter(a, x, cy + (.55 if x > 0 else -.65), zt, 1.3, 0, 3)
    for x, y in ((-7.6, -7.4), (7.6, -7.4), (-17.0, -7.9)):
        bench(a, x, y, SW, 1.8)
    # 站名牌：石座上一块木牌，两面有字
    with a.at((13.0, KY + 1.35, SW)):
        a.put(cbox(r, -1.75, 1.75, -.30, .30, -.05, .42, .04), "conc", "#B4AEA2", 0)
        for x in (-1.45, 1.45):
            beam(a, (x, 0, .40), (x, 0, 2.00), .16, .16, "wood", RW, up=(0, 1, 0), bevel=.016)
        a.put(cbox(r, -1.36, 1.36, -.07, .07, .72, 1.80, .02), "wood", DW, 0)
        beam(a, (-1.75, 0, 2.05), (1.75, 0, 2.05), .34, .10, "wood", RW, segs=2)
        for back in (False, True):
            pic(a, "main", -1.28, 1.28, 1.12, 1.73, .086 if back else -.086, "mled", back=back)
            pic(a, "en", -1.28, 1.28, .79, 1.08, .086 if back else -.086, "mled", back=back)
    # 小钟柱
    with a.at((-21.8, KY + 1.0, SW)):
        a.put(K.lathe([(.16, -.1), (.16, .12), (.07, .25), (.055, 3.3)], 10), "rubber", "#3B4A44", 0, smooth=True)
        for w in (0.0, pi):
            with a.at((0, 0, 0), w):
                clock(a, 0, 3.72, -.02)
        put = K.lathe([(.50, -.03), (.52, 0), (.50, .03)], 24).turn(pi / 2, 0, 0).move(0, 0, 3.72)
        a.put(put, "rubber", "#4B3A33", 0, smooth=True)


def side_ground(a):
    """站房右侧的通道、后院、铁栅栏，和去站台的平交道口。"""
    r = a.rng
    slabtop(a, WR + .02, 21.0, WF - .0, 11.9, SW, "asphalt", "#9C9A94", 2.4)
    slabtop(a, -21.5, WR + .02, WB + .1, 11.9, SW, "asphalt", "#9C9A94", 2.6)
    fence(a, (-26.0, 12.15), (17.0, 12.15))
    fence(a, (20.6, 12.15), (26.0, 12.15))
    for x, y in ((-12.0, 10.9), (9.4, 10.9)):
        lamp_post(a, x, y)
    bench(a, -9.0, 10.9, SW, 1.8, 0)
    bench(a, 6.2, 10.9, SW, 1.8, 0)
    planter(a, -14.6, WB + .75, SW, 1.7, 0, 1)
    planter(a, 9.9, WB + .75, SW, 1.7, 0, 2)
    with a.at((6.6, HB + .52, SW), pi):
        T.Vending(a)


def fence(a, p0, p1, h=1.05, z=0.0, gap=.17, col="#3B4043", base=.3):
    """黑铁栅栏。"""
    p0, p1 = A3(*p0, z), A3(*p1, z)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    n = max(1, int(round(L / 2.0)))
    up = tuple(np.cross(d, (0, 0, 1)))
    for i in range(n + 1):
        q = p0 + d * L * i / n
        bar(a, q - [0, 0, base], q + [0, 0, h + .06], .06, None, "rubber", col, up=up)
    for q in (.14, h):
        bar(a, p0 + [0, 0, q], p1 + [0, 0, q], .035, .045, "rubber", col, caps=False)
    m = int(round(L / gap))
    for i in range(1, m):
        q = p0 + d * L * i / m
        bar(a, q + [0, 0, .14], q + [0, 0, h], .018, None, "rubber", col, up=up, caps=False)


# ---------------------------------------------------------------------------- 老电车
BRICKRED, TRIMRED, TL = "#9C4C36", "#7C3B2C", 7.10                             # 车身、腰线、侧墙半长


def oldtram(a):
    """モ1：两头都是驾驶室，单圆弧车顶，两扇侧门，十五扇小窗。局部坐标沿 X，z=0 是轨面。"""
    r = a.rng
    W2, Z0, ZS, ZT = 1.30, .92, 1.72, 3.08
    wn, zw, hw = .60, 1.76, .88
    wins = [i * .74 for i in range(-5, 6)] + [s * q for s in (-1, 1) for q in (5.72, 6.46)]
    doors = [-4.88, 4.88]
    for s in (-1, 1):
        with a.at((0, s * W2, 0), 0.0 if s < 0 else pi):
            H = [(c - wn / 2, zw, wn, hw) for c in wins] + [(d - .42, 1.02, .84, 1.82) for d in doors]
            T.wall(a, TL, Z0, ZT, BRICKRED, H, "paint", 1.5, x0=-TL, dirt=False, eave=False)
            for i, (u, z, w, h) in enumerate(H[:-2]):
                pane(a, ("tramA", "tramB")[i % 2], u, u + w, z, z + h, .045)
                V = [(u, 0, z), (u + w, 0, z), (u + w, 0, z + h), (u, 0, z + h), (u, .045, z), (u + w, .045, z), (u + w, .045, z + h), (u, .045, z + h)]
                a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "wood", TRIMRED, 0, k=np.full(8, .75))
                for q in ((u, u + .035, z, z + h), (u + w - .035, u + w, z, z + h), (u, u + w, z + h - .04, z + h), (u, u + w, z, z + .04), (u, u + w, z + h * .52, z + h * .52 + .045)):
                    a.put(box(q[0], q[1], .010, .045, q[2], q[3], "k", .3), "wood", "#9A5236", .02)
            for u, z, w, h in H[-2:]:                                                                # 侧门
                a.put(quad((u, .07, z), (u + w, .07, z), (u + w, .07, z + h), (u, .07, z + h)).box_uv(), "paint", "#9A4529", 0)
                V = [(u, 0, z), (u + w, 0, z), (u + w, 0, z + h), (u, 0, z + h), (u, .07, z), (u + w, .07, z), (u + w, .07, z + h), (u, .07, z + h)]
                a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "wood", TRIMRED, 0, k=np.full(8, .75))
                a.put(box(u + .10, u + w - .10, .045, .07, z + .82, z + h - .12, "k", .3), "wood", "#9A5236", 0)
                pane(a, "tramA", u + .15, u + w - .15, z + .87, z + h - .17, .043)
                a.put(box(u + .10, u + w - .10, .055, .07, z + .10, z + .70, "k", .5), "paint", "#A24B2D", 0)
                bar(a, (u + w - .08, .02, z + .75), (u + w - .08, .02, z + 1.05), .025, None, "rubber", "#C9A24C", up=(0, 1, 0))
                a.put(cbox(r, u - .02, u + w + .02, -.30, -.02, .60, .64, .008), "wood", "#6B4A38", 0)      # 踏脚板
                for e in (u + .06, u + w - .06):
                    bar(a, (e, -.16, .62), (e, -.02, .95), .03, None, "rubber", "#4B4F52")
            for z, h, t in ((ZS - .05, .07, .022), (2.70, .06, .020), (Z0 + .02, .08, .020)):              # 腰线、窗上压条、下沿
                for u0, u1 in ((-TL, -5.32), (-4.44, 4.44), (5.32, TL)):
                    a.put(box(u0, u1, -t, 0, z, z + h, "klr", .5, r), "paint", TRIMRED, 0)
            a.put(box(-.035, .035, -.012, 0, 1.18, 1.48, "k"), "trim", "#F1EADA", 0)                        # 车号 1
            a.put(box(-.075, -.035, -.012, 0, 1.40, 1.44, "k"), "trim", "#F1EADA", 0)
            a.put(box(-TL, TL, -.05, .02, ZT - .02, ZT + .05, "k", .4, r), "paint", TRIMRED, 0)
    F = [(TL, -W2), (7.30, -.46), (7.30, .46), (TL, W2)]
    for d in (1, -1):                                                                                # 车头：三折的面，三扇窗
        with a.at((0, 0, 0), 0.0 if d > 0 else pi):
            for i in range(3):
                p, q = A3(*F[i], 0), A3(*F[i + 1], 0)
                L = float(np.linalg.norm(q - p))
                with a.at(p, math.atan2(q[1] - p[1], q[0] - p[0])):
                    w = .66 if i == 1 else .62
                    u = (L - w) / 2
                    T.wall(a, L, Z0, ZT + .06, BRICKRED, [(u, 1.72, w, .94)], "paint", 1.5, dirt=False, eave=False)
                    pane(a, "tramF", u, u + w, 1.72, 2.66, .045, flip=i == 2)
                    V = [(u, 0, 1.72), (u + w, 0, 1.72), (u + w, 0, 2.66), (u, 0, 2.66), (u, .045, 1.72), (u + w, .045, 1.72), (u + w, .045, 2.66), (u, .045, 2.66)]
                    a.put(K.Piece(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "wood", TRIMRED, 0, k=np.full(8, .75))
                    for q_ in ((u, u + .035, 1.72, 2.66), (u + w - .035, u + w, 1.72, 2.66), (u, u + w, 2.62, 2.66), (u, u + w, 1.72, 1.76), (u, u + w, 2.30, 2.34)):
                        a.put(box(q_[0], q_[1], .012, .045, q_[2], q_[3], "k", .3), "wood", "#9A5236", .02)
                    for z, h, t in ((ZS - .07, .07, .022), (2.74, .06, .020), (Z0 + .02, .08, .020)):
                        a.put(box(0, L, -t, 0, z, z + h, "k", .5, r), "paint", TRIMRED, 0)
                    if i == 1:
                        a.put(box(L / 2 - .035, L / 2 + .035, -.012, 0, 1.06, 1.31, "k"), "trim", "#F1EADA", 0)
                        a.put(box(L / 2 - .072, L / 2 - .035, -.012, 0, 1.245, 1.28, "k"), "trim", "#F1EADA", 0)
                        with a.at((L / 2, .02, 1.53)):                                                # 大灯
                            a.put(K.lathe([(.06, 0), (.10, .03), (.135, .10), (.14, .15), (.126, .155), (.118, .13), (.001, .12)], 16).turn(pi / 2, 0, 0), "rubber", "#33393D", 0, smooth=True)
                            a.put(disc((0, -.140, 0), .120, 16), "head", "#FFFFFF", 0)
                    if i == 0:
                        a.put(K.lathe([(.05, 0), (.07, .04), (.07, .09), (.055, .095)], 12).turn(pi / 2, 0, 0).move(L * .45, 0, 1.25), "rubber", "#33393D", 0, smooth=True)
                        a.put(disc((L * .45, -.093, 1.25), .055, 12), "tail", "#FFFFFF", 0)
            coupler(a, 7.25, .42)
            for s in (-1, 1):
                rod(a, [(7.32, s * .55, .86), (7.42, s * .56, .70), (7.40, s * .58, .52)], .028, "rubber", "#33393D", 6)
                bar(a, (7.22, s * .95, .92), (7.22, s * .95, .26), .05, None, "rubber", "#3E4346", up=(1, 0, 0))
            a.put(cbox(r, 7.16, 7.24, -1.10, 1.10, .22, .46, .02), "rubber", "#3E4346", 0)               # 排障板
    # 车顶：一道圆弧，两头往下收
    def roof(u, v):
        x, t = (u - .5) * 2, (v - .5) * 2
        e = np.sqrt(np.clip(1 - np.clip((np.abs(x) - .84) / .16, 0, 1) ** 2, 0, 1))
        X = x * 7.38
        lim = np.where(np.abs(X) > 7.0, 1.40 - .75 * (np.clip(np.abs(X) - 7.0, 0, 1) / .38) ** 1.7, 1.40)
        return np.stack([X, t * lim, ZT + .02 + .56 * (1 - np.abs(t) ** 2.3) * e], 1)
    uu = np.r_[np.linspace(0, .10, 7), np.linspace(.10, .90, 13)[1:], np.linspace(.90, 1, 7)[1:]]
    p = K.sheet(lambda u, v: roof(np.interp(u, np.linspace(0, 1, len(uu)), uu), v), len(uu) - 1, 14, 14.8, 3.0)
    a.put(p, "conc", "#CFCBC0", 0, smooth=True, occ=.4)
    p = K.sheet(lambda u, v: roof(np.interp(u, np.linspace(0, 1, len(uu)), uu), v) * [1, 1, 0] + [0, 0, ZT + .015], len(uu) - 1, 2, 14.8, 3.0, flip=True)
    a.put(p, "paint", TRIMRED, 0, occ=.4)
    for x in (-4.6, -1.6, 1.4):                                                                       # 通风帽、走行板、受电弓
        for s in (-1, 1):
            a.put(K.lathe([(.05, 0), (.06, .06), (.15, .10), (.16, .15), (.10, .20), (.001, .21)], 10).move(x, s * .52, ZT + .50), "rubber", "#A9AEAB", 0, smooth=True)
    beam(a, (-3.4, 0, ZT + .66), (2.6, 0, ZT + .66), .34, .035, "wood", "#8E8172", segs=4)
    for x in np.arange(-3.2, 2.7, 1.1):
        a.put(box(x - .03, x + .03, -.16, .16, ZT + .54, ZT + .65, "tb"), "wood", "#7A6E61", 0)
    pantograph(a, 4.4)
    for x in (-4.6, 4.6):
        bogie(a, x)
    O = [*F, *[(-x, -y) for x, y in F]]                                                              # 车底整块封上
    a.put(K.Piece([(x, y, Z0 + .01) for x, y in O[::-1]], [tuple(range(8))]).box_uv(), "rubber", "#4A4F52", 0, occ=.5)
    a.put(box(-7.0, 7.0, -1.12, 1.12, .84, .925, "t"), "rubber", "#4A4F52", 0, occ=.5)
    for x, L, s, h in ((-2.4, 1.5, -1, .42), (-.6, .9, -1, .34), (.7, 1.7, -1, .46), (-2.6, 1.9, 1, .44), (-.3, 1.2, 1, .38), (1.3, 1.2, 1, .44)):
        a.put(cbox(r, x, x + L, min(s * .55, s * 1.12), max(s * .55, s * 1.12), .86 - h, .86, .02), "rubber", "#565B5E", .03)
    for s in (-1, 1):                                                                                 # 车底的拉杆
        rod(a, [(-3.3, s * 1.0, .74), (-1.6, s * 1.0, .38), (1.6, s * 1.0, .38), (3.3, s * 1.0, .74)], .022, "rubber", "#5D6164", 6)


def tram_yard(a):
    """陈列老电车的一角：碎石、短轨、石沿、低栅栏、说明牌。"""
    x, y = TRAM
    r, y0, y1 = a.rng, TRAM[1] - TBED, TRAM[1] + TBED
    with a.at((x, y, 0), pi / 2):
        track(a, -TBED, TBED, 0.0, 1.3, 7.0, seed=5)
        c = [(-BED[1], -.55), (BED[1], -.55), (BED[1], 0.0), (1.90, .055), (BED[0], BED[2]), (1.14, .108), (.80, .088), (-.80, .088), (-1.14, .108), (-BED[0], BED[2]), (-1.90, .055), (-BED[1], 0.0)]
        for e in (-1, 1):
            a.put(K.Piece([(e * TBED, u, z) for u, z in c], [tuple(range(12))[::e]]).box_uv(), "ballast", "#9C9084", 0)
            a.put(cbox(r, min(e * 6.55, e * 6.95), max(e * 6.55, e * 6.95), -.72, .72, .13, .42, .03), "wood", "#6B5140", 0)       # 止轮木
        with a.at((0, 0, RAIL), pi):
            oldtram(a)
    xa, xb = x - 2.52, x + 2.52
    a.put(quad((xa, y0 - .1, .01), (xb, y0 - .1, .01), (xb, y1 + .1, .01), (xa, y1 + .1, .01)).box_uv(), "ballast", "#857B70", 0)
    for p, q in (((xa, y0 - .12), (xa, y1 + .12)), ((xb, y0 - .12), (xb, y1 + .12)), ((xa - .10, y0 - .20), (xb + .10, y0 - .20)), ((xa - .10, y1 + .20), (xb + .10, y1 + .20))):
        kerb(a, p, q, .20, .20, .45)
    XW, XE_, YS, YN = PX[1], 25.4, -24.0, WF
    for q in ((XW, xa - .10, YS, YN), (xb + .10, XE_, YS, YN), (xa - .10, xb + .10, YS, y0 - .30), (xa - .10, xb + .10, y1 + .30, YN)):
        tiles(a, *q, SW, .60, .59, "#CDB49A", "paver", .006, .045, "#9C8D7C")
    a.put(box(XW, XE_, YS, YN, -1.5, SW - .02, "tbl" + "k"), "conc", CONCR, 0)
    kerb(a, (XW + .02, -24.0), (XW + .02, KY + .1))
    n = 8                                                                                             # 低栅栏：铁柱、两道横管、一道垂链
    P = [(xa - .22, y0 - .34), (xb + .22, y0 - .34), (xb + .22, y1 + .34), (xa - .22, y1 + .34)]
    for i in range(4):
        p, q = A3(*P[i], SW), A3(*P[(i + 1) % 4], SW)
        m = n if i % 2 else 3
        for j in range(m):
            u, v = p + (q - p) * j / m, p + (q - p) * (j + 1) / m
            a.put(K.lathe([(.045, -.1), (.045, .82), (.055, .84), (.03, .90), (.001, .91)], 8).move(*u), "rubber", "#4A3A34", 0, smooth=True)
            for z in (.42, .76):
                rod(a, [u + [0, 0, z], v + [0, 0, z]], .022, "rubber", "#4A3A34", 6)
    with a.at((xa - .62, -12.4, SW), -pi / 2):                                                        # 说明牌，朝人行道
        for u in (-.36, .36):
            bar(a, (u, .10, -.05), (u, .10, .92), .05, None, "rubber", "#4A3A34", up=(0, 1, 0))
        with a.at((0, .02, .98), R=K.rot(.62, 0, 0)):
            a.put(cbox(r, -.52, .52, -.30, .30, -.03, .0, .01), "wood", DW, 0)
            a.put(quad((-.47, -.25, .004), (.47, -.25, .004), (.47, .25, .004), (-.47, .25, .004), cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], CELL["plaque"])), "msign", "#FFFFFF", 0)


# ---------------------------------------------------------------------------- 站台与股道
T1, T2, PF = 15.0, 21.0, (16.7, 19.3, .95)                                     # 两股道中心线、站台前后沿和台面高
PEND, RAMP, XING = 10.5, 17.3, (17.3, 20.3)                                    # 站台平的部分到哪、坡道脚、平交道口左右


def platform(a):
    r = a.rng
    y0, y1, zt = PF
    xs = np.arange(-25.6, PEND + .01, 1.9)
    xs = np.r_[xs[xs < PEND - .5], PEND]
    cop = lambda x: [(y0 + .06, zt - .16), (y0, zt - .15), (y0, zt - .015), (y0 + .015, zt), (y0 + .40, zt)]
    strip(a, cop, xs, "conc", "#D2CEC3", wear=.3)
    strip(a, lambda x: [(y0 + y1 - q, z) for q, z in cop(x)[::-1]], xs, "conc", "#D2CEC3", wear=.3)
    strip(a, [(y0 + .06, -1.5), (y0 + .06, .1), (y0 + .06, zt - .16)], xs, "conc", "#A5A196")
    strip(a, [(y1 - .06, zt - .16), (y1 - .06, .1), (y1 - .06, -1.5)], xs, "conc", "#A5A196")
    strip(a, [(y, zt) for y in (y0 + .72, 18.0, y1 - .72)], xs, "asphalt", "#A3A19B", v0=3, k=lambda x, y, z: 1 + .06 * np.sin(x * 1.3) * np.sin(x * .37 + y))
    yel = "#E3B23A"
    for ya in (y0 + .40, y1 - .72):                                                                  # 黄色盲道，一块块
        n = int(round((PEND + 25.6) / .32))
        ex = np.linspace(-25.6, PEND, n + 1)
        V, F, k = [], [], []
        for i in range(n):
            b, g = len(V), .004
            V += [(ex[i] + g, ya + g, zt + .004), (ex[i + 1] - g, ya + g, zt + .004), (ex[i + 1] - g, ya + .32 - g, zt + .004), (ex[i] + g, ya + .32 - g, zt + .004)]
            F.append((b, b + 1, b + 2, b + 3))
            k += [1 + r.normal(0, .05)] * 4
        a.put(K.Piece(V, F).box_uv(r), "conc", yel, 0, k=np.array(k), occ=.5)
        a.put(quad((-25.6, ya, zt), (PEND, ya, zt), (PEND, ya + .32, zt), (-25.6, ya + .32, zt)).box_uv(), "conc", "#A9853A", 0)
    P = [(-25.6, y1 - .06, -1.5), (-25.6, y0 + .06, -1.5), (-25.6, y0 + .06, zt), (-25.6, y1 - .06, zt)]
    a.put(poly(P), "conc", "#A5A196", 0)
    zz = lambda x: float(np.interp(x, [PEND, RAMP], [zt, RAIL]))                                      # 坡道下到平交道口
    xs = np.r_[np.linspace(PEND, RAMP, 6), XING[1]]
    strip(a, lambda x: [(y0 + .06, -1.5), (y0 + .06, zz(x) - .04), (y0 + .10, zz(x))], xs, "conc", "#A5A196")
    strip(a, lambda x: [(y1 - .10, zz(x)), (y1 - .06, zz(x) - .04), (y1 - .06, -1.5)], xs, "conc", "#A5A196")
    strip(a, lambda x: [(y, zz(x)) for y in (y0 + .10, 17.4, 18.0, 18.6, y1 - .10)], xs, "conc", "#BDB9AD", k=lambda x, y, z: 1 + .04 * np.sin(x * 3.1))
    a.put(poly([(XING[1], y0 + .06, -1.5), (XING[1], y1 - .06, -1.5), (XING[1], y1 - .06, RAIL), (XING[1], y0 + .06, RAIL)]), "conc", "#A5A196", 0)
    YL = "#E0A92E"                                                                                    # 坡道两侧的黄扶手
    for y, xa, xb in ((y0 + .16, PEND, RAMP), (y1 - .16, PEND, XING[1] - .08)):
        X_ = np.linspace(xa, xb, 6)
        for h in (.52, .95):
            rod(a, [(x, y, zz(x) + h) for x in X_], .024, "rubber", YL, 7, True)
        for x in X_:
            rod(a, [(x, y, zz(x) - .02), (x, y, zz(x) + .95)], .024, "rubber", YL, 7)
    for h in (.52, .95):
        rod(a, [(XING[1] - .08, y0 + .9, RAIL + h), (XING[1] - .08, y1 - .16, RAIL + h)], .024, "rubber", YL, 7, True)
        rod(a, [(-25.5, y0 + .12, zt + h), (-25.5, y1 - .12, zt + h)], .024, "rubber", YL, 7, True)
    rod(a, [(XING[1] - .08, y0 + .9, RAIL), (XING[1] - .08, y0 + .9, RAIL + .95)], .024, "rubber", YL, 7)
    for y in (y0 + .12, 18.0, y1 - .12):
        rod(a, [(-25.5, y, zt), (-25.5, y, zt + .95)], .024, "rubber", YL, 7)
    canopy(a)
    # 站牌、长椅、号码、贩卖机
    with a.at((-9.5, 18.0, zt)):
        for x in (-1.02, 1.02):
            rod(a, [(x, 0, -.02), (x, 0, 2.05)], .045, "rubber", "#6E4032", 8, True)
        a.put(cbox(r, -1.0, 1.0, -.05, .05, .98, 1.92, .015), "rubber", "#6E4032", 0)
        for back in (False, True):
            pic(a, "ekimei", -.95, .95, 1.02, 1.88, .064 if back else -.064, "mled", back=back)
    for x in (-19.4, -4.4, .6):
        bench(a, x, 17.93, zt, 1.9)
    for x in (-14.5, 6.9):
        rod(a, [(x, 18.0, zt), (x, 18.0, zt + 2.45)], .035, "rubber", "#6E4032", 8, True)
        bar(a, (x, 17.55, zt + 2.35), (x, 18.45, zt + 2.35), .04, None, "rubber", "#6E4032")
        for s, n_ in ((-1, "n1"), (1, "n2")):
            for back in (False, True):
                with a.at((x, 18.0 + s * .40, zt + 2.12), pi / 2 if not back else -pi / 2):
                    a.put(box(-.20, .20, -.02, .0, -.20, .20, "k", .3), "rubber", "#6E4032", 0)
                    pic(a, n_, -.19, .19, -.19, .19, -.023, "mled")


def canopy(a):
    """站台雨棚：一排钢柱，Y 形臂，中间低两边高的铁皮顶。"""
    c, zt, x0, x1 = "#6E4032", PF[2], -24.6, 9.4
    for x in np.arange(-22.2, 9.0, 4.9):
        a.put(cbox(a.rng, x - .20, x + .20, 17.80, 18.20, zt - .02, zt + .10, .015), "conc", "#B9B3A6", 0)
        bar(a, (x, 18.0, zt), (x, 18.0, zt + 2.62), .17, None, "rubber", c, up=(0, 1, 0))
        for s in (-1, 1):
            bar(a, (x, 18.0, zt + 2.56), (x, 18.0 + s * 1.30, zt + 2.80), .09, .12, "rubber", c)
            bar(a, (x, 18.0, zt + 1.95), (x, 18.0 + s * .80, zt + 2.66), .06, .07, "rubber", c)
    for y, z in ((16.78, 2.82), (17.42, 2.70), (18.58, 2.70), (19.22, 2.82)):
        bar(a, (x0, y, zt + z + .04), (x1, y, zt + z + .04), .06, .09, "rubber", c)
    for s in (-1, 1):
        y = 18.0 + s * 1.38
        o, u = ((x0, y, zt + 2.92), (1, 0, 0)) if s < 0 else ((x1, y, zt + 2.92), (-1, 0, 0))
        dn = unit(A3(0, -s * 1.38, -.25))
        T.sheetroof(a, o, u, dn, x1 - x0, 1.405, "#7E4A3C", "corr", 12, 2)
        P = [(x0, y, zt + 2.90), (x1, y, zt + 2.90), (x1, 18.0, zt + 2.65), (x0, 18.0, zt + 2.65)]
        a.put(poly(P[::-1] if s < 0 else P), "wood", "#A9825F", 0)
        bar(a, (x0 - .05, y, zt + 2.90), (x1 + .05, y, zt + 2.90), .05, .22, "rubber", c)
    bar(a, (x0 - .02, 18.0, zt + 2.70), (x1 + .02, 18.0, zt + 2.70), .20, .07, "rubber", c)             # 中间的天沟
    for x in (x0, x1):
        for s in (-1, 1):
            bar(a, (x, 18.0, zt + 2.68), (x, 18.0 + s * 1.38, zt + 2.92), .05, .20, "rubber", c)
    for x in np.arange(-19.75, 8.0, 4.9):                                                            # 棚下灯管
        a.put(cbox(a.rng, x - .62, x + .62, 17.93, 18.07, zt + 2.50, zt + 2.58, .01), "rubber", "#C6CBCB", 0)
        a.put(box(x - .58, x + .58, 17.95, 18.05, zt + 2.455, zt + 2.50, "t"), "lamp", "#FFFFFF", 0)


def yard_tracks(a):
    """两股道、过线的木铺面、外侧的矮栅栏。"""
    r = a.rng
    skip = lambda x: XING[0] - .1 < x < XING[1] + .1
    track(a, -26.0, 26.0, T1, 1.3, 4.0, seed=11, skip=skip)
    track(a, -26.0, 26.0, T2, 1.3, 4.0, seed=12)
    xa, xb = XING
    slabs = [(T1 - .46 + i * .23, T1 - .46 + (i + 1) * .23, RAIL - .012) for i in range(4)]              # 轨间
    slabs += [(T1 + .63 + i * .24, T1 + .63 + (i + 1) * .24, RAIL - .012) for i in range(4)]
    slabs += [(T1 - .63 - (i + 1) * .24, T1 - .63 - i * .24, RAIL - .012) for i in range(6)]
    for q0, q1, z in slabs:
        a.put(cbox(r, xa, xb, q0 + .004, q1 - .004, z - .16, z, .012), "wood", "#7C6554", .05)
    strip(a, [(11.88, SW), (T1 - .63 - 6 * .24, RAIL - .012)], [xa, (xa + xb) / 2, xb], "conc", "#BDB9AD")   # 引道
    for x, d in ((xa, -1), (xb, 1)):
        P = [(x, 11.88, -.3), (x, 12.93, -.3), (x, 12.93, RAIL - .012), (x, 11.88, SW)]
        a.put(poly(P if d > 0 else P[::-1]), "conc", "#A5A196", 0)
        for y in (12.35, 13.15):                                                                     # 口上两根黄黑短柱
            for i in range(4):
                a.put(K.lathe([(.055, .20 * i), (.055, .20 * (i + 1))], 10).move(x + d * .10, y, .05), "rubber", ("#E9B93C", "#2E3032")[i % 2], 0, smooth=True)
            a.put(K.lathe([(.055, .80), (.03, .84), (.001, .85)], 10).move(x + d * .10, y, .05), "rubber", "#E9B93C", 0, smooth=True)
    for x in np.arange(-25.0, 26.0, 2.5):                                                             # 北侧：水泥桩、三道铁丝
        a.put(box(x - .05, x + .05, 24.55, 24.65, -.5, 1.0, "b", .4, r), "conc", "#C2BEB3", .03)
    for z in (.35, .62, .90):
        rod(a, [(-25.0, 24.60, z), (0.0, 24.60, z - .02), (25.0, 24.60, z)], .008, "rubber", "#7A7F80", 4)
    a.put(cbox(r, -18.6, -17.8, 25.2, 25.7, -.3, 1.35, .03), "rubber", "#A9B0AE", 0)                  # 信号器材箱
    a.put(cbox(r, -17.6, -16.9, 25.2, 25.7, -.3, 1.10, .03), "rubber", "#B4BAB7", 0)
    for j in range(3):                                                                               # 一垛旧枕木
        for i in range(5 - j):
            beam(a, (18.0 + .15 * j, 25.6 + (i + j * .5) * .27, .10 + j * .19), (20.1 + .15 * j, 25.6 + (i + j * .5) * .27, .10 + j * .19), .23, .17, "wood", "#6E5C4E", j=.10)


# ---------------------------------------------------------------------------- 装配
def kstation(coll):
    O = (0, 0, 0)
    for n, seed, fns, kw in (("Hall", 1361, (hall_shell, hall_inside), {}), ("WingL", 1362, (lambda a: wings(a, -1),), {}), ("WingR", 1363, (lambda a: wings(a, 1),), {}), ("Plaza", 1364, (plaza,), {}), ("Tram", 1365, (tram_yard,), {}),
                             ("Yard", 1366, (side_ground, yard_tracks), {}), ("Platform", 1367, (platform,), {})):
        a = T.Asm(n, seed)
        for f in fns:
            m0 = len(a.c)
            f(a)
            if f is hall_inside:                                                                     # 屋里背阴，冷色会把暖墙压成灰，先抬回来；牌面、玻璃和灯不动
                keep = {M.idx[q] for q in T.LIT if q in M.idx}
                for i in range(m0, len(a.c)):
                    if a.m[i][0] not in keep:
                        a.c[i] = np.clip(np.asarray(a.c[i]) * INDOOR, 0, 4)
        finish(a, coll, O, occ=.95, **kw)
    col = lambda i, *q: put_col(coll, "Station", i, O, *q)
    # 两翼整块；大厅只有墙，走得进去
    col(1, WL, -HX, WF, WB, -1.5, 3.4)
    col(2, HX, WR, WF, WB, -1.5, 3.4)
    zt = 3.4
    col(3, -HX, -2.34, HF, HF + .24, 0, zt); col(4, 2.34, HX, HF, HF + .24, 0, zt)
    col(5, -HX, -2.74, HB - .24, HB, 0, zt); col(6, 2.74, HX, HB - .24, HB, 0, zt)
    col(7, -HX, -HX + .2, HF, HB, 0, zt); col(8, HX - .2, HX, HF, HB, 0, zt)
    col(9, -HX, OFFICE + .02, HF, HB, 0, 3.1)                                                       # 售票处
    col(10, OFFICE, OFFICE + .34, HF + 5.4, HF + 9.2, 0, 1.1); col(11, OFFICE, OFFICE + .48, HF + 2.15, HF + 4.2, 0, 2.0)
    for i, x in enumerate((-1.98, -.72, .72, 1.98)):
        col(12 + i, x - .13, x + .13, 3.08, 4.32, 0, 1.15)
    col(16, OFFICE, -2.10, 3.66, 3.74, 0, 1.12); col(17, 2.10, HX, 3.66, 3.74, 0, 1.12)
    col(18, 3.7, 6.1, -2.85, -1.55, 0, .92); col(19, 3.7, 6.1, -.05, 1.25, 0, .92)
    col(20, HX - .65, HX, -3.90, -2.05, 0, 2.05); col(21, 5.5, 7.5, HB - .70, HB, 0, 2.3)
    i = 22
    for s in (-1, 1):                                                                               # 门廊柱、后棚柱
        col(i, s * 2.63 - .15, s * 2.63 + .15, HF - 2.20, HF - 1.90, 0, 2.6)
        for x in (1.7, 5.0):
            col(i + 1 + (x > 2), s * x - .09, s * x + .09, HB + 2.36, HB + 2.54, 0, 2.6)
        i += 3
    for cx in (-15.15, 12.20):
        for s in (-1, 1):
            col(i, cx + s * 1.93 - .15, cx + s * 1.93 + .15, WF - 2.0, WF - 1.70, 0, 2.5)
            i += 1
    cy = (ISL[2] + ISL[3]) / 2
    for cx in (-8.8, 3.0):
        for x in np.linspace(-3.25, 3.25, 4):
            for s in (-1, 1):
                col(i, cx + x - .10, cx + x + .10, cy + s * .8 - .10, cy + s * .8 + .10, 0, 2.6)
                i += 1
        for x in (-1.75, 1.75):
            col(i, cx + x - .95, cx + x + .95, cy + .25, cy + .85, 0, .95)
            i += 1
        col(i, cx - 4.75, cx - 4.15, cy - .48, cy - .12, 0, 2.7)
        i += 1
    for x, y in ((-18.6, KY + .75), (-10.6, KY + .75), (6.6, KY + .75), (14.4, KY + .75), (-12.0, 10.9), (9.4, 10.9), (-21.8, KY + 1.0)):
        col(i, x - .10, x + .10, y - .10, y + .10, 0, 4.0)
        i += 1
    for x, y, w, d in ((-20.4, -5.35, 1.7, .5), (-12.3, -5.35, 1.7, .5), (-9.3, -5.35, 1.5, .5), (9.0, -5.35, 1.3, .5), (15.4, -5.35, 1.7, .5), (-4.3, -6.2, 1.5, .5), (4.3, -6.2, 1.5, .5), (-6.6, -6.2, 1.5, .5), (6.6, -6.2, 1.5, .5), (-22.6, -9.0, .5, 1.7),
                       (9.6, KY + .62, 1.7, .5), (11.6, KY + .62, 1.7, .5), (-14.0, KY + .62, 1.7, .5), (-13.6, cy - .65, 1.3, .5), (7.7, cy + .55, 1.3, .5), (-14.6, WB + .75, 1.7, .5), (9.9, WB + .75, 1.7, .5)):
        col(i, x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, .60)
        i += 1
    col(i, 11.25, 14.75, KY + 1.05, KY + 1.65, 0, 2.2); i += 1
    col(i, 5.75, 7.20, HB + .1, HB + .95, 0, 2.0); i += 1                                            # 贩卖机
    x, y = TRAM
    col(i, x - 2.80, x + 2.80, y - TBED - .40, y + TBED + .40, 0, 1.05); i += 1                      # 电车围栏和车体
    col(i, x - 1.40, x + 1.40, y - 7.4, y + 7.4, 1.05, 3.9); i += 1
    col(i, -26.0, 17.0, 12.10, 12.20, 0, 1.1); i += 1                                               # 铁栅栏
    col(i, 20.6, 26.0, 12.10, 12.20, 0, 1.1); i += 1
    col(i, -25.0, 25.0, 24.52, 24.68, 0, 1.0); i += 1
    col(i, -25.6, PEND, PF[0] + .02, PF[1] - .02, -1.5, PF[2] - .02); i += 1                         # 站台台身
    for q0, q1, h in ((PEND, 12.8, .70), (12.8, 15.0, .47), (15.0, XING[1], .24)):                    # 坡道底下
        col(i, q0, q1, PF[0] + .02, PF[1] - .02, -1.5, h); i += 1
    col(i, PEND, XING[1] - .06, PF[1] - .20, PF[1] - .10, 0, 1.9); i += 1                            # 坡道扶手（外侧、内侧、尽头）
    col(i, PEND, RAMP, PF[0] + .10, PF[0] + .20, 0, 1.6); i += 1
    col(i, XING[1] - .12, XING[1] - .04, PF[0] + .9, PF[1] - .12, 0, 1.2); i += 1
    col(i, -25.56, -25.44, PF[0], PF[1], 0, 1.9); i += 1
    for x in np.arange(-22.2, 9.0, 4.9):
        col(i, x - .10, x + .10, 17.90, 18.10, .9, 3.5); i += 1
    col(i, -10.6, -8.4, 17.93, 18.07, .9, 2.9); i += 1
    for x, y, z in ((-19.4, 18.0, .95), (-4.4, 18.0, .95), (.6, 18.0, .95), (-7.6, -7.35, .1), (7.6, -7.35, .1), (-17.0, -7.85, .1), (-9.0, 10.95, .1), (6.2, 10.95, .1)):
        col(i, x - .95, x + .95, y - .25, y + .35, z, z + .90); i += 1
    col(i, -18.6, -16.9, 25.2, 25.7, 0, 1.3); i += 1
    col(i, 18.0, 20.5, 25.4, 26.8, 0, .7); i += 1
    # 能站的面
    W = lambda k, *P: put_walk(coll, "Station", k, O, [list(p) for p in P])
    W(1, *flat_walk(PX[0], 25.4, KY, WF, SW))
    W(2, *flat_walk(PX[0], PX[1], -24.0, KY, RD))
    W(3, *flat_walk(ISL[0] + .4, ISL[1] - .4, ISL[2], ISL[3], SW + .03))
    W(4, *flat_walk(PX[1], 25.4, -24.0, KY, SW))
    W(5, *flat_walk(-HX, HX, HF - .1, HB + .1, FL))
    W(6, *flat_walk(-21.5, 21.0, WB, 11.9, SW), *flat_walk(WR, 21.0, WF, WB, SW))
    W(7, [(XING[0], 11.88, SW), (XING[1], 11.88, SW), (XING[1], 12.93, RAIL), (XING[0], 12.93, RAIL)], *flat_walk(XING[0], XING[1], 12.93, PF[1] - .06, RAIL))
    W(8, [(PEND, PF[0], PF[2]), (RAMP, PF[0], RAIL), (RAMP, PF[1], RAIL), (PEND, PF[1], PF[2])])
    W(9, *flat_walk(-25.6, PEND, PF[0], PF[1], PF[2]))
    roof = lambda P: [[(q[1], q[0], q[2]) for q in p] for p in P]
    W(10, *roof(T.gable_walk(HF, HB, -HX, HX, HOV, HOX, EZ, HT)))                                    # 屋面：鸟落脚
    vx = lambda z: HX + HOV - (z - EZ) / HT
    k = 11
    for s, xo in ((-1, abs(WL)), (1, WR)):
        P = []
        for y, d in ((WF - WOV, 1), (WB + WOV, -1)):
            P.append([(s * (HX + HOV), y, EZ + .1), (s * (xo + WOX), y, EZ + .1), (s * (xo + WOX), WYM, WAPEX + .1), (s * vx(WAPEX), WYM, WAPEX + .1)])
        W(k, *P); k += 1
    for cx in (-8.8, 3.0):
        W(k, *flat_walk(cx - 3.8, cx + 3.8, cy - 1.5, cy + 1.5, SW + 2.86)); k += 1
    W(k, *flat_walk(-24.6, 9.4, 16.65, 19.35, PF[2] + 2.92)); k += 1
    W(k, *flat_walk(TRAM[0] - 1.3, TRAM[0] + 1.3, TRAM[1] - 7.2, TRAM[1] + 7.2, 3.85)); k += 1
    # 标记
    for j, (x, y, z, n, w) in enumerate(((4.9, -2.63, FL, 3, 0), (4.9, .17, FL, 3, 0), (4.9, -1.85, FL, 3, pi), (4.9, .95, FL, 3, pi), (-10.55, cy + .45, SW + .03, 2, 0), (-7.05, cy + .45, SW + .03, 2, 0), (1.25, cy + .45, SW + .03, 2, 0), (4.75, cy + .45, SW + .03, 2, 0),
                                         (-7.6, -7.43, SW, 2, 0), (7.6, -7.43, SW, 2, 0), (-17.0, -7.93, SW, 2, 0), (-9.0, 10.87, SW, 2, 0), (6.2, 10.87, SW, 2, 0), (-19.4, 17.9, PF[2], 2, 0), (-4.4, 17.9, PF[2], 2, 0), (.6, 17.9, PF[2], 2, 0))):
        mark(coll, "seat_Station_%d" % j, (x, y, z + .45), w, n=n, high=.45)
    for j, (x, y, z, h) in enumerate([(x, y, SW + 3.2, 8.0) for x, y in ((-18.6, KY + .75), (-10.6, KY + .75), (6.6, KY + .75), (14.4, KY + .75), (-12.0, 10.9), (9.4, 10.9))] + [(1.6, -1.4, 2.8, 8.0), (5.2, 0.0, 2.8, 7.0), (-14.9, 18.0, 3.3, 7.0), (-5.1, 18.0, 3.3, 7.0), (4.8, 18.0, 3.3, 7.0), (0, HF - 1.6, 2.5, 6.0)]):
        mark(coll, "lantern_Station_%d" % j, (x, y, z), 0.0, reach=h)
    for j, (x, y, w) in enumerate(((-17.9, WF - .3, 0), (-12.4, WF - .3, 0), (-5.6, HF - .3, 0), (5.6, HF - .3, 0), (9.6, WF - .3, 0), (14.9, WF - .3, 0))):
        mark(coll, "window_Station_%d" % j, (x, y, 1.8), w, reach=5.0)
    for j, (x, y, z, w) in enumerate(((-1.3, 2.2, FL, 0.0), (1.3, -4.4, FL, pi), (-2.7, 1.0, FL, -pi / 2), (-6.0, cy - .9, SW, 0.0), (.4, cy - .95, SW, .3), (6.2, cy - .9, SW, -.2), (17.6, -13.0, SW, pi / 2), (17.7, -10.0, SW, pi / 2 - .4), (-12.6, 17.45, PF[2], 0.0), (-1.8, 18.6, PF[2], pi), (3.4, 17.45, PF[2], 0.0), (12.9, KY + .5, SW, pi))):
        mark(coll, "folk_Station_%d" % j, (x, y, z), w)
    for j, (x, y, kind, h) in enumerate(((-23.6, 3.2, "sakura", 6.0), (-23.4, 9.0, "oak", 7.0), (24.2, 1.6, "sakura", 6.5), (24.0, 8.6, "spruce", 9.0), (-22.0, 27.6, "birch", 8.0), (-9.0, 27.8, "sakura", 6.0), (7.0, 27.6, "oak", 7.5), (24.0, 27.6, "spruce", 10.0))):
        mark(coll, "tree_%d" % j, (x, y, 0.0), 0.0, kind=kind, h=h)
    mark(coll, "door_Station_0", (0, HF, FL), 0.0)
    mark(coll, "door_Station_1", (0, HB, FL), pi)


def kstation_far(coll):
    """远景：同一套尺寸，只留体量、屋面和大色块；窗另用一种夜里亮的平涂。"""
    a = T.Asm("Station_far", 1371)
    q4 = lambda P, col, mat="far": a.put(K.Piece(P, [tuple(range(len(P)))]), mat, col, 0)
    wall_ = lambda x0, x1, y0, y1, z0, z1, col, skip="tb": a.put(box(x0, x1, y0, y1, z0, z1, skip), "far", col, 0)
    TILE2, PL2, RW2 = T.tone(TILEC, .82), T.tone(PLAS, .92), T.tone(RW, .95)
    # 地面
    wall_(PX[0], PX[1], -24.0, KY, -1.5, RD, "#7E8083", "bk"); wall_(PX[0], 25.4, KY, WF, -1.5, SW, "#BFA992", "b"); wall_(PX[1], 25.4, -24.0, KY, -1.5, SW, "#BFA992", "bk"); wall_(-21.5, 21.0, WB, 11.9, -1.5, SW, "#97958F", "b"); wall_(WR, 21.0, WF, WB, -1.5, SW, "#97958F", "b")
    wall_(ISL[0] + .5, ISL[1] - .5, ISL[2], ISL[3], 0, SW + .03, "#B08B74", "b")
    q4([(PX[0] + .6, -23.55, RD + .02), (PX[1] - .6, -23.55, RD + .02), (PX[1] - .6, -23.40, RD + .02), (PX[0] + .6, -23.40, RD + .02)], "#E4E2D8")
    # 两翼
    zt = EZ + WOV * WT - .14
    for x0, x1, s in ((WL, -HX, -1), (HX, WR, 1)):
        wall_(x0, x1, WF, WB, -1.5, .95, "#6A4335"); wall_(x0, x1, WF, WB, .95, zt, PL2)
        xo, xi = (x1, x0) if s > 0 else (x0, x1)
        P = [(xo, WF, zt), (xo, WB, zt), (xo, WYM, zt + (WB - WF) / 2 * WT)]
        q4(P if s > 0 else P[::-1], PL2)
        vx = HX + HOV - (WAPEX - EZ) / HT
        for y, d in ((WF - WOV, 1), (WB + WOV, -1)):
            P = [(s * (HX + HOV), y, EZ + .03), (xo + s * WOX, y, EZ + .03), (xo + s * WOX, WYM, WAPEX + .03), (s * vx, WYM, WAPEX + .03)]
            q4(P if s * d > 0 else P[::-1], TILE2)
            P = [(p[0], p[1], p[2] - .20) for p in P]
            q4(P[::-1] if s * d > 0 else P, "#8A6A50")
            P = [(s * (HX + HOV), y, EZ - .20), (xo + s * WOX, y, EZ - .20), (xo + s * WOX, y, EZ + .03), (s * (HX + HOV), y, EZ + .03)]
            q4(P if s * d > 0 else P[::-1], RW2)
        for y, d in ((WF, 1), (WB, -1)):
            m = 4 if s < 0 else 3
            for i in range(m):
                c = x0 + (x1 - x0) * (i + .5) / m
                P = [(c - d * .95, y - d * .05, 1.05), (c + d * .95, y - d * .05, 1.05), (c + d * .95, y - d * .05, 2.55), (c - d * .95, y - d * .05, 2.55)]
                q4(P, "#FFFFFF", "farwin")
                a.put(box(c - 1.05, c + 1.05, min(y, y - d * .04), max(y, y - d * .04), 2.55, 2.75, "k" if d > 0 else "f"), "far", RW2, 0)
            a.put(box(x0, x1, min(y, y - d * .06), max(y, y - d * .06), zt - .22, zt, "k" if d > 0 else "f"), "far", RW2, 0)
        for cx in ((-17.7, -11.2) if s < 0 else (10.3, 14.75)):                                    # 老虎窗
            yf, z0 = -3.55, EZ + (-3.55 - (WF - WOV)) * WT
            wall_(cx - .86, cx + .86, yf, yf + 1.4, z0 - .1, z0 + .8, PL2, "tbk")
            q4([(cx - .66, yf - .03, z0 + .12), (cx + .66, yf - .03, z0 + .12), (cx + .66, yf - .03, z0 + .68), (cx - .66, yf - .03, z0 + .68)], "#FFFFFF", "farwin")
            q4([(cx - .86, yf, z0 + .8), (cx + .86, yf, z0 + .8), (cx, yf, z0 + 1.33)], RW2)
            for e in (-1, 1):
                P = [(cx + e * 1.12, yf - .25, z0 + .66), (cx + e * 1.12, yf + 1.3, z0 + .66), (cx, yf + 2.4, z0 + 1.38), (cx, yf - .25, z0 + 1.38)]
                q4(P if e > 0 else P[::-1], TILE2)
        cx = -15.15 if s < 0 else 12.20
        gable_far(a, cx, WF - 2.1, -2.8, 2.05, 2.62, .66, PL2, RW2, TILE2, 1.95)
    # 大厅
    zt = EZ + HOV * HT - .14
    wall_(-HX, HX, HF, HB, -1.5, .95, "#6A4335"); wall_(-HX, HX, HF, HB, .95, zt, PL2)
    for y, d in ((HF, 1), (HB, -1)):
        P = [(-HX, y, zt), (HX, y, zt), (0, y, zt + HX * HT)]
        q4(P if d > 0 else P[::-1], PL2)
        f = lambda x0, x1, z0, z1, col, mat="far", e=.05: q4([(p, y - d * e, z) for p, z in ((d * x0, z0), (d * x1, z0), (d * x1, z1), (d * x0, z1))] if d > 0 else [(p, y - d * e, z) for p, z in ((-x0, z0), (-x1, z0), (-x1, z1), (-x0, z1))], col, mat)
        f(-2.2, 2.2, .12, 2.75, "#4A4440")
        for x0, x1, z0, z1 in ((-7.2, -5.3, 1.05, 2.55), (-4.7, -2.8, 1.05, 2.55), (2.8, 4.7, 1.05, 2.55), (5.3, 7.2, 1.05, 2.55), (-5.1, -3.35, 4.02, 4.88), (3.35, 5.1, 4.02, 4.88), (-1.9, -.13, 5.62, 6.48), (.13, 1.9, 5.62, 6.48)):
            f(x0, x1, z0, z1, "#FFFFFF", "farwin")
        for z, w in ((3.62, HX), (5.25, 5.3), (6.72, 3.2), (2.72, HX)):
            f(-w, w, z - .10, z + .10, RW2, e=.06)
        for x, z1 in ((-2.8, 6.72), (2.8, 6.72), (0, 6.72), (-6.4, 4.4), (6.4, 4.4), (-7.75, 3.6), (7.75, 3.6)):
            f(x - .09, x + .09, 3.62 if abs(x) < 7 else .1, z1, RW2, e=.065)
        a.put(K.Piece(disc((0, y - .10 * d, 7.46), .48, 8).V, [tuple(range(8))[::d]]), "far", "#EDE8DA", 0)
    for s in (-1, 1):
        P = [(s * (HX + HOV), HF - HOX, EZ + .03), (s * (HX + HOV), HB + HOX, EZ + .03), (0, HB + HOX, HAPEX + .03), (0, HF - HOX, HAPEX + .03)]
        q4(P if s > 0 else P[::-1], TILE2)
        P = [(p[0], p[1], p[2] - .22) for p in P]
        q4(P[::-1] if s > 0 else P, "#8A6A50")
        for y, d in ((HF - HOX, 1), (HB + HOX, -1)):
            P = [(s * (HX + HOV), y, EZ - .22), (0, y, HAPEX - .26), (0, y, HAPEX + .06), (s * (HX + HOV), y, EZ + .06)]
            q4(P if (s > 0) != (d > 0) else P[::-1], RW2)
    gable_far(a, 0.0, HF - 2.25, HF, 2.75, 2.74, .70, PL2, RW2, TILE2, 2.15)
    q4([(-1.36, HF - 2.25, 2.95), (1.36, HF - 2.25, 2.95), (1.36, HF - 2.25, 3.55), (-1.36, HF - 2.25, 3.55)], "#4A3026")
    P = [(-5.4, HB, 3.05), (5.4, HB, 3.05), (5.4, HB + 2.75, 2.68), (-5.4, HB + 2.75, 2.68)]
    q4(P[::-1], "#7A5146"); q4([(p[0], p[1], p[2] - .1) for p in P], "#8A6A50")
    # 候车棚
    cy = (ISL[2] + ISL[3]) / 2
    for cx in (-8.8, 3.0):
        a.put(box(cx - 3.85, cx + 3.85, cy - 1.5, cy + 1.5, SW + 2.63, SW + 2.88), "far", "#7E463A", 0)
        for x in (-3.25, 0, 3.25):
            for s in (-1, 1):
                a.put(box(cx + x - .08, cx + x + .08, cy + s * .8 - .08, cy + s * .8 + .08, SW, SW + 2.65, "tb"), "far", RW2, 0)
        a.put(box(cx - 4.73, cx - 4.17, cy - .46, cy - .14, SW, 2.75, "b"), "far", "#6B3A30", 0)
        a.put(box(cx - 2.7, cx + 2.7, cy + .3, cy + .8, SW, .85, "b"), "far", "#9A7350", 0)
    # 站台、雨棚、股道
    wall_(-25.6, PEND, PF[0], PF[1], -1.5, PF[2], "#B2AEA3", "b")
    q4([(PEND, PF[0], PF[2]), (RAMP, PF[0], RAIL), (RAMP, PF[1], RAIL), (PEND, PF[1], PF[2])], "#B2AEA3")
    for ya in (PF[0] + .40, PF[1] - .72):
        q4([(-25.6, ya, .97), (PEND, ya, .97), (PEND, ya + .32, .97), (-25.6, ya + .32, .97)], "#D9A93A")
    for s in (-1, 1):
        P = [(-24.6, 18 + s * 1.38, 3.87), (9.4, 18 + s * 1.38, 3.87), (9.4, 18, 3.62), (-24.6, 18, 3.62)]
        q4(P if s < 0 else P[::-1], "#7E4A3C"); q4([(p[0], p[1], p[2] - .08) for p in (P[::-1] if s < 0 else P)], "#8E6D52")
    for x in np.arange(-22.2, 9.0, 4.9):
        a.put(box(x - .09, x + .09, 17.91, 18.09, .95, 3.6, "tb"), "far", "#6E4032", 0)
    for y in (T1, T2):
        track_far(a, -26.0, 26.0, y, ties=False)
    # 老电车
    with a.at((*TRAM, 0), pi / 2):
        track_far(a, -TBED, TBED, 0.0, ties=False)
        a.put(box(-7.25, 7.25, -1.30, 1.30, 1.15, 3.35, "b"), "far", "#A04B2D", 0)
        a.put(box(-7.1, 7.1, -1.05, 1.05, .30, 1.15, "tb"), "far", "#3E4244", 0)
        for s in (-1, 1):
            with a.at((0, 0, 0), 0.0 if s < 0 else pi):
                q4([(-6.8, -1.32, 2.02), (6.8, -1.32, 2.02), (6.8, -1.32, 2.86), (-6.8, -1.32, 2.86)], "#FFFFFF", "farwin")
                q4([(7.27, -1.1, 2.0), (7.27, 1.1, 2.0), (7.27, 1.1, 2.9), (7.27, -1.1, 2.9)], "#FFFFFF", "farwin")
                L = [(-1.38, 3.33), (-.95, 3.62), (-.45, 3.80), (0, 3.86)]
                strip(a, L, [-7.3, 7.3], "far", "#C6C2B7")
                q4([(7.3, y_, z_) for y_, z_ in ((-1.38, 3.33), (1.38, 3.33), (.95, 3.62), (.45, 3.80), (0, 3.86), (-.45, 3.80), (-.95, 3.62))], "#B9B5AA")
    finish(a, coll, (0, 0, 0), occ=None)


def gable_far(a, cx, y0, y1, hw, ez, tan, wallc, wood, tile, d):
    """远景里的人字门廊。"""
    ov, za = .38, ez + (hw + .38) * tan
    q4 = lambda P, col: a.put(K.Piece(P, [tuple(range(len(P)))]), "far", col, 0)
    zp = ez + ov * tan - .1
    q4([(cx - hw, y0 + .1, zp), (cx + hw, y0 + .1, zp), (cx, y0 + .1, zp + hw * tan)], wallc)
    a.put(box(cx - hw - .1, cx + hw + .1, y0 + .02, y0 + .2, zp - .22, zp + .06, "", 0), "far", wood, 0)
    for s in (-1, 1):
        a.put(box(cx + s * (hw - .12) - .10, cx + s * (hw - .12) + .10, y0 + .05, y0 + .25, 0, zp, "tb"), "far", wood, 0)
        P = [(cx + s * (hw + ov), y0 - .25, ez), (cx + s * (hw + ov), y1, ez), (cx, y1, za), (cx, y0 - .25, za)]
        q4(P if s > 0 else P[::-1], tile)
        q4([(p[0], p[1], p[2] - .18) for p in (P[::-1] if s > 0 else P)], "#8A6A50")
        P = [(cx + s * (hw + ov), y0 - .25, ez - .18), (cx, y0 - .25, za - .20), (cx, y0 - .25, za + .04), (cx + s * (hw + ov), y0 - .25, ez + .04)]
        q4(P[::-1] if s > 0 else P, wood)


# ============================================================================ 入口
def main():
    dry = os.environ.get("M13_DRY")
    for n in [q for q in K.argv() if not q.startswith("-")] or list(PACKS):
        K.stage(floor="#6BAC27" if SHOT else None)
        for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M5_Town_", "MAT_M13_Rail_"))]:
            bpy.data.materials.remove(m)
        mats()
        coll = K.ensure_coll("AST_M13_" + n)
        print("【%s】" % n, flush=True)
        PACKS[n](coll)
        report(coll)
        if not dry:
            st = X.export(n, coll)
            print("【%s】三角 %d，bin %.2f MB" % (n, st["tris"], st["bytes"] / 1e6), flush=True)
            if st["tris"] > 160000 or st["bytes"] > 5e6:
                raise SystemExit("超出面数或体积上限")
        if SHOT:
            shots(n, coll)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


def shots(n, coll):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    ground = bpy.data.objects.get("STAGE_Floor")
    if ground and n.startswith("kbridge"):                                        # 桥：台子换成一片低处的水
        ground.location.z = -9.0
        ground.data.materials[0] = K.mat_flat("MAT_STAGE_Water", "#5FA9CB")
    if n == "kbridge":                                                            # 拼一段起拱的桥，看接缝
        zz = lambda x: 5.0 - 5.0 * (x / 105.0) ** 2
        def copy(name, loc, pitch=0.0):
            ob = bpy.data.objects[name].copy()
            ob.location, ob.rotation_euler = loc, (0, -pitch, 0)
            coll.objects.link(ob)
        for i in range(-3, 4):
            x, z0, z1 = i * 30.0, zz(i * 30.0 - 15), zz(i * 30.0 + 15)
            copy("Span", (x, 80, (z0 + z1) / 2), math.atan2(z1 - z0, 30.0))
            copy("Lamp", (x, 84.7, (z0 + z1) / 2 + .15))
            if i < 3:
                copy("Pier", (x + 15, 80, z1))
        copy("AbutR", (105, 80, 0)); copy("AbutL", (-105, 80, 0))
    if n == "ktrain":                                                             # 三节编组停在拼起来的轨道上
        def copy(name, loc, yaw=0.0):
            ob = bpy.data.objects[name].copy()
            ob.location, ob.rotation_euler = loc, (0, 0, yaw)
            coll.objects.link(ob)
        for i in range(16):
            copy("Track", ((i - 7.5) * MOD, 40, 0))
            copy("TrackFar", ((i - 7.5) * MOD, 46, 0))
        for name in ("CarA", "LightHead"):
            copy(name, (20, 40, RAIL))
        copy("CarM", (0, 40, RAIL)); copy("CarA", (-20, 40, RAIL), pi); copy("LightTail", (-20, 40, RAIL), pi)
    only = [q for q in os.environ.get("M13_VIEWS", "").split(",") if q]
    for name, eye, look, lens, res in VIEWS.get(n, []):
        if not only or name in only:
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, name)), eye, look, lens, res, 12)


ST_VIEWS = [("front", (-1, -45, 7.0), (0, -4, 3.0), 30, (1500, 750)), ("photo", (3.0, -27, 2.3), (-1, -4, 3.6), 24, (1400, 850)), ("eye", (-7.0, -11.6, 1.75), (2.5, -5.0, 2.6), 24, (1300, 850)), ("top", (24, -44, 34), (0, -1, 0), 32, (1500, 950)), ("back", (27, 34, 13), (-2, 6, 1.5), 30, (1500, 850)),
            ("right", (44, -14, 9), (8, -2, 2), 32, (1400, 750)), ("tram", (12.6, -25.0, 2.0), (21.5, -14.5, 2.0), 30, (1300, 850)), ("tram_face", (17.0, -26.5, 1.9), (21.5, -20.0, 2.0), 34, (1100, 850)), ("shelter", (-15.6, -18.6, 1.75), (-6, -14.6, 1.6), 24, (1300, 800)),
            ("hall", (.4, -7.4, 1.7), (.2, 4, 2.3), 20, (1300, 900)), ("hall_r", (-2.9, 2.6, 1.7), (6.5, -2.0, 1.9), 20, (1300, 900)), ("hall_l", (6.6, 1.8, 1.7), (-3.4, -.6, 1.8), 22, (1300, 900)), ("plat", (12.8, 17.9, 2.3), (-10, 18.1, 1.9), 26, (1300, 850)), ("cross", (18.9, 8.2, 1.8), (17.8, 18, .8), 24, (1200, 850)),
            ("plat2", (-6.6, 17.6, 2.6), (-14, 18.6, 2.0), 26, (1200, 800)), ("wingl", (-23.5, -13.5, 1.75), (-14, -4.6, 2.4), 28, (1300, 800)), ("roof", (-16, -17, 11), (-9, -2, 5), 34, (1300, 850)), ("gate", (0, 1.0, 1.7), (0, 6, 1.7), 24, (1100, 800)), ("eave", (-9.6, -9.0, 1.6), (-7.6, -5, 3.4), 30, (1200, 800)), ("rear", (-6, 11.4, 1.8), (2, 5.4, 2.2), 22, (1300, 850))]
VIEWS = {
    "kstation": ST_VIEWS, "kstation_far": ST_VIEWS[:1] + ST_VIEWS[3:6],
    "ktrain": [("front34", (17.5, -9.5, 2.6), (6.0, 0, 1.9), 40, (1200, 750)), ("side", (0, -26, 2.2), (0, 0, 2.0), 42, (1400, 520)), ("nose", (15.5, -2.6, 1.7), (8.5, 0, 1.9), 40, (1000, 800)), ("mid", (12.5, 14.0, 4.6), (4.0, 6.0, 2.2), 38, (1200, 750)),
               ("track", (-4.4, -11.6, 1.5), (.4, -8, .1), 36, (1100, 700)), ("cross", (11.6, -13.2, 1.7), (15.6, -8, 1.7), 34, (1100, 800)), ("top", (3, -11, 15), (1, -1.5, 0), 34, (1200, 800)),
               ("set", (42, 24, 5.0), (6, 40, 1.8), 34, (1500, 700)), ("set_joint", (13.0, 34.0, 1.7), (9.2, 40, 1.9), 28, (1200, 800)), ("set_track", (39.5, 36.2, 1.7), (33.0, 42.0, .2), 30, (1200, 800))],
    "kbridge": [("side", (-6, -34, -3.0), (4, 0, -2.0), 36, (1500, 700)), ("walk", (-13.6, -3.8, 1.75), (6, -2.6, .7), 24, (1200, 800)), ("rail", (-3.0, -3.4, 1.7), (-.4, -5.2, .6), 30, (1000, 750)), ("under", (12.0, -13, -6.5), (17, 0, -1.6), 28, (1200, 800)),
                ("abut", (25.6, -1.0, 1.9), (32.0, -3.6, .7), 26, (1200, 800)), ("abut_out", (20, -17, -2.5), (31, 0, -3), 34, (1200, 800)), ("lamp", (-9, 4, 2.0), (0, 11, 4.6), 32, (800, 1000)), ("top", (-20, -24, 22), (3, 0, 0), 34, (1400, 800)),
                ("join_side", (-30, 20, -2), (6, 80, 0), 32, (1600, 700)), ("join_walk", (-104, 76.2, 1.75), (-60, 78, 3.0), 26, (1200, 800)), ("join_joint", (13.0, 77.6, 6.2), (15.4, 75.2, 4.6), 30, (1100, 750)), ("join_under", (22, 66, -3), (14.5, 79, 3.6), 30, (1100, 750)), ("join_top", (60, 40, 40), (30, 80, 2), 30, (1300, 800))],
    "kbridge_far": [("side", (-6, -34, 5.0), (4, 0, -2.0), 36, (1300, 600))],
}
PACKS = dict(kstation=kstation, kstation_far=kstation_far, ktrain=ktrain, kbridge=kbridge, kbridge_far=kbridge_far)

if __name__ == "__main__":
    main()
