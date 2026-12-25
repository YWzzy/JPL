"""《风过青湾》M12 银山温泉的室内：七种楼各自的一楼（月見楼多一层二楼谈话室），导出资产包 ginzan_rooms。

    nice -n 10 /Applications/Blender.app/Contents/MacOS/Blender -b -t 4 --factory-startup --python-exit-code 1 --python scripts/m12_rooms.py
调试：M12_ONLY=A,E 只建这几套（导到 M12_OUT 目录）；M4_REPAINT=TEX_M12_Rooms_Art 重画自己的图集。

坐标跟 m12_ginzan.py 的房子一致：正面墙在 y=0 朝 −Y，x 居中，街面 z=0，往里是 +Y。土间 z=0.10，铺板的地 z=0.55，一楼天花 z=3.25。
外壳、门扇在 m12_ginzan.py；门洞的位置两边要一致（DOORS）。家具借 m7_rooms，做法和贴图借 m8_ryokan，所以和青湾荘是一个画风。
参考的是公开照片和报道里的构造和颜色（藤屋：通高的细竹透光屏、灰石地、桧木格子风呂；能登屋：飴色大楼梯、最上层的谈话室），店名和陈设都是原创。
每件家具按自己的外形自动给碰撞盒，建完两两比对，重叠会打印出来。
"""
import ast
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m8_ryokan", S + "/m8_ryokan.py")
Y = importlib.util.module_from_spec(spec)
sys.modules["m8_ryokan"] = Y
spec.loader.exec_module(Y)
R, T, K, X, PG = Y.R, Y.T, Y.K, Y.X, Y.PG

import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
fill, ln, dot, write, at = R.fill, R.ln, R.dot, R.write, R.at
SIDES, FL, CE = (-1, 1), Y.FL, Y.CE
DO = .10                                                                      # 土间
DARK, DARK2, AME, WAL, BRASS, LACQ = "#40302A", "#574036", "#8A4F2C", "#5A3826", R.BRASS, Y.LACQ
SIZE = dict(A=(15.2, 10.4), B=(11.4, 10.8), C=(17.4, 9.8), D=(8.6, 9.6), E=(15.6, 9.6), F=(10.4, 7.6), G=(12.4, 9.8))
DOORS = dict(A=(-2.42, -.08), B=(.09, 2.72), C=(-1.15, 1.15), D=(-1.32, 1.32), E=(1.28, 3.92), F=(.17, 2.40), G=(-.92, .92))

# 字形跟外景共用一份
for _n in ast.parse(open(S + "/m12_ginzan.py", encoding="utf-8").read()).body:
    if isinstance(_n, ast.Assign) and isinstance(_n.targets[0], ast.Name) and _n.targets[0].id in ("_KI", "GLYPH"):
        exec(compile(ast.Module([_n], []), "glyph", "exec"))
GLYPH.update({
    "男": [[(.20, .94), (.20, .48), (.80, .48), (.80, .94), (.20, .94)], [(.20, .71), (.80, .71)], [(.50, .94), (.50, .48)], [(.10, .34), (.84, .34), (.76, .06), (.62, .10)], [(.50, .46), (.40, .18), (.10, .02)]],
    "女": [[(.42, .96), (.26, .46), (.74, .06)], [(.72, .66), (.52, .26), (.16, .04)], [(.06, .62), (.94, .62)]],
    "コ": [[(.16, .82), (.84, .82), (.84, .14)], [(.12, .14), (.90, .14)]], "ヒ": [[(.24, .90), (.24, .16), (.40, .08), (.88, .12)], [(.80, .72), (.26, .52)]],
    "プ": [[(.12, .76), (.72, .76), (.58, .34), (.24, .06)], [(.84, 1.0), (.95, .93), (.93, .80), (.80, .78), (.74, .90), (.84, 1.0)]], "リ": [[(.28, .88), (.28, .34)], [(.72, .92), (.72, .44), (.44, .04)]],
    "ル": [[(.32, .84), (.30, .40), (.08, .08)], [(.58, .92), (.58, .10), (.92, .42)]], "ミ": [[(.24, .92), (.78, .78)], [(.26, .60), (.74, .46)], [(.20, .28), (.82, .06)]], "ク": [[(.36, .96), (.10, .56)], [(.32, .78), (.84, .78), (.66, .32), (.26, .04)]],
    "大": [[(.08, .64), (.92, .64)], [(.50, .96), (.46, .52), (.08, .05)], [(.52, .60), (.92, .05)]], "会": [[(.50, .98), (.06, .58)], [(.50, .98), (.94, .58)], [(.30, .60), (.70, .60)], [(.12, .42), (.88, .42)], [(.42, .42), (.24, .12), (.76, .14)], [(.64, .28), (.84, .04)]],
})
for _c, _g in GLYPH.items():
    T.GLYPH.setdefault(_c, _g)

# ============================================================================ 自己的图集
PAGE2, CELL2, ART2, TWO = 2048, {}, {}, [False]


def cell(name, w, h, base, wrap=False):
    def deco(fn):
        CELL2[name] = (w, h, base, wrap, fn)
        return fn
    return deco


@cell("carpet", 256, 512, "#8E2B2A", True)
def _(p, r, W):
    """楼梯上的红毯：两边金线卷草，中间一串小菱花。竖向可接。"""
    fill(p, 0, 0, W, 1, ["#93302D", "#8A2A29", "#9C3833", "#842625"], n=14, over=1.04, grain=.10)
    R.weave(p, r, W, 900, "#A8433C", "#74201F")
    for x in (.05, W - .05):
        ln(p, x, 0, x, 1, .034, "#C79A48")
        ln(p, x, 0, x, 1, .012, "#6E1E1E")
    for k in range(8):
        y = (k + .5) / 8
        for s in SIDES:
            c = W / 2 + s * .165
            R.ring(p, c, y, .020, .032, "#C79A48", 12)
            at(p, [(c + s * .02, y + .045), (c - s * .02, y - .045)], .05, .018, ["#D9B566"], pi / 2, "leaf", da=.2)
        R.petals(p, r, W / 2, y, .070, "#D9B566", "#93302D", 4)


@cell("persian", 768, 512, "#7A2C2E")
def _(p, r, W):
    """大正客厅的羊毛地毯：深红底、藏青边、中央一枚团花。"""
    fill(p, 0, 0, W, 1, ["#8A3331", "#80302F", "#93393A"], n=16, over=1.04, grain=.10)
    for q, c in ((.0, "#2C3A5C"), (.115, "#D9C08A"), (.13, "#7A2C2E")):
        for a, b, c_, d in ((q, q, W - q, q), (q, 1 - q, W - q, 1 - q), (q, q, q, 1 - q), (W - q, q, W - q, 1 - q)):
            ln(p, a, b, c_, d, .11 if q == 0 else .016, c)
    for i in range(22):
        for y in (.055, .945):
            R.petals(p, r, (i + .5) * W / 22, y, .052, ["#D9C08A", "#B8574A"][i % 2], "#2C3A5C", 5)
    for i in range(1, 13):
        for x in (.055, W - .055):
            R.petals(p, r, x, i / 13, .052, ["#D9C08A", "#B8574A"][i % 2], "#2C3A5C", 5)
    for q, c in ((.56, "#2C3A5C"), (.50, "#D9C08A"), (.46, "#3E5A6E"), (.34, "#A84A40"), (.22, "#E3CFA0"), (.12, "#2C3A5C")):
        dot(p, W / 2, .5, q, c, .82)
    for k in range(16):
        t = k * TAU / 16
        R.petals(p, r, W / 2 + .20 * cos(t), .5 + .165 * sin(t), .05, ["#E9D7A8", "#D98A6A"][k % 2], "#7A2C2E", 5)
    for sx in SIDES:
        for sy in SIDES:
            for k in range(6):
                t = k / 6 * pi / 2
                x, y = W / 2 + sx * (W / 2 - .15 - .30 * cos(t) * .9), .5 + sy * (.5 - .15 - .26 * sin(t))
                at(p, [(x, y)], .10, .026, [["#D9C08A", "#4F7A72", "#C46A55"][k % 3]], t * sx * sy, "leaf", da=.3)
    R.weave(p, r, W, 220, "#93403C", "#7A2C2E")


def _lead(p, r, W, nx, ny, pal, bg):
    """彩玻璃底：一块块深浅不一，铅条分开。"""
    for i in range(nx):
        for j in range(ny):
            fill(p, i * W / nx, j / ny, (i + 1) * W / nx, (j + 1) / ny, [pal[(i * 3 + j * 5 + (i * j) % 3) % len(pal)]], n=2, over=1.02, jit=.004)
    for i in range(nx + 1):
        ln(p, i * W / nx, 0, i * W / nx, 1, .010, bg)
    for j in range(ny + 1):
        ln(p, 0, j / ny, W, j / ny, .010, bg)


@cell("stain_crane", 512, 768, "#DDE8D8")
def _(p, r, W):
    """楼梯平台上的大彩窗：月亮、鹤、芦苇、远山和水。"""
    LEAD = "#3A3430"
    _lead(p, r, W, 6, 9, ["#8FB9C9", "#A6CBD3", "#7FAAC0", "#B5D5D6", "#98C1CC"], LEAD)
    dot(p, W * .66, .76, .27, LEAD)
    dot(p, W * .66, .76, .25, "#F6E3A2")
    dot(p, W * .64, .775, .14, "#FBEFC6")
    for k, (y, c, h) in enumerate(((.44, "#6E93B0", .16), (.36, "#557DA0", .13), (.28, "#3F6A86", .10))):
        for i in range(6):
            x = (i + .5 * (k % 2)) * W / 5
            dot(p, x, y, h * 1.9, LEAD, .8)
            dot(p, x, y - .006, h * 1.8, c, .8)
    fill(p, 0, 0, W, .27, ["#3E7F93", "#4D90A2", "#357186"], n=5, over=1.02)
    for k in range(9):
        ln(p, r.uniform(0, .3), .03 + k * .027, r.uniform(.4, W), .03 + k * .027, .008, ["#BFE0E0", LEAD][k % 2])

    def crane(x, y, s, e):
        q = lambda dx, dy: (x + dx * s * e, y + dy * s)
        for w, c in ((1.0, LEAD), (.80, None)):
            for k in range(8):
                a = .30 + k * .17
                ln(p, *q(-.02, .02), *q(-.32 * cos(a), .34 * sin(a)), .056 * s * w, c or ("#FBF9F1" if k < 6 else "#3A3536"), "leaf")
            for u in np.linspace(0, 1, 9):
                dot(p, *q(-.10 + .21 * u, -.02 + .02 * sin(u * 3)), (.13 * (1 - .4 * abs(u - .4)) + (.022 if c else 0)) * s, c or "#FDFBF4")
            for u in np.linspace(0, 1, 22):                                                 # 脖子一道 S 弯，越往上越细；后半截是黑的
                nx, ny = .06 + .20 * u + .035 * sin(u * 5.2), .01 + .25 * u ** .85 - .018 * sin(u * 6)
                dot(p, *q(nx, ny), (.062 - .034 * u + (.020 if c else 0)) * s, c or ("#FDFBF4" if u < .52 or u > .93 else "#35302F"))
        hx, hy = .06 + .20 + .035 * sin(5.2), .26 - .018 * sin(6)
        dot(p, *q(hx + .005, hy + .004), .044 * s, "#FDFBF4")
        dot(p, *q(hx, hy + .018), .028 * s, "#D2402F")
        ln(p, *q(hx + .02, hy), *q(hx + .14, hy - .012), .013 * s, "#C9A24E")
        for d in (-.04, .01):
            ln(p, *q(d, -.07), *q(d - .12, -.32), .010 * s, LEAD)
    crane(.27, .56, .86, 1)
    crane(.47, .34, .60, -1)
    for k in range(13):
        x = [.03, .06, .10, .58, .62, .65, .14, .54, .60, .02, .08, .64, .12][k]
        h = r.uniform(.22, .44)
        ln(p, x, 0, x + r.normal(0, .02), h, .016, LEAD, "leaf")
        ln(p, x, 0, x + r.normal(0, .02), h, .010, ["#7FA35C", "#5E8A4E", "#A9B766"][k % 3], "leaf")
    for x0, y0, x1, y1 in ((0, 0, W, 0), (0, 1, W, 1), (0, 0, 0, 1), (W, 0, W, 1)):
        ln(p, x0, y0, x1, y1, .05, LEAD)


@cell("stain_rose", 256, 512, "#E8D9A8")
def _(p, r, W):
    """咖啡馆隔断上的彩玻璃：新艺术的长茎花。"""
    LEAD = "#3A3430"
    _lead(p, r, W, 3, 7, ["#EAD9A2", "#F2E6BE", "#DDC98A", "#EFDFAE"], LEAD)
    for k, (x, y, s, c) in enumerate(((.25, .78, .20, "#C8465A"), (.14, .60, .15, "#D9784F"), (.36, .56, .16, "#8C5AA0"))):
        t = np.linspace(0, 1, 7)
        P = [(W / 2 + (x - W / 2) * q ** 1.4 + .03 * sin(q * 6 + k), .02 + (y - .02) * q) for q in t]
        for a, b in zip(P[:-1], P[1:]):
            ln(p, *a, *b, .024, LEAD)
            ln(p, *a, *b, .013, "#4F8A5C")
        for d, cc in ((.62, LEAD), (.52, c)):
            for q in range(5):
                a = q * TAU / 5 + .3
                dot(p, x + s * .34 * cos(a), y + s * .34 * sin(a), s * d, K.srgb(cc) * (1 + .12 * (q % 2)))
        dot(p, x, y, s * .34, LEAD)
        dot(p, x, y, s * .26, "#F4D77A")
    for x, y, a in ((.13, .30, 2.4), (.38, .26, .7), (.16, .44, 2.2), (.36, .40, .9)):
        at(p, [(x, y)], .19, .085, [LEAD], a, "leaf", da=0)
        at(p, [(x, y)], .17, .066, ["#6FA36A"], a, "leaf", da=0)
    for q in (0, W):
        ln(p, q, 0, q, 1, .05, LEAD)
    for q in (0, 1):
        ln(p, 0, q, W, q, .05, LEAD)


@cell("dalle", 384, 512, "#9FC4C4", True)
def _(p, r, W):
    """手吹玻璃的竖条：青绿里带气泡和水纹，深浅不一。"""
    c = ["#8FBFC2", "#A9D0CC", "#7AAEB8", "#BEDCD2", "#6BA0AE", "#9CC8C0"]
    for i in range(12):
        fill(p, i * W / 12, 0, (i + 1) * W / 12, 1, [c[(i * 5) % 6], c[(i * 5 + 1) % 6]], n=6, over=1.02)
        for k in range(12):
            ln(p, (i + r.uniform(.2, .8)) * W / 12, r.random(), (i + r.uniform(.2, .8)) * W / 12, r.random(), .006, "#E3F1EA", "leaf")
    for i in range(13):
        ln(p, i * W / 12, 0, i * W / 12, 1, .012, "#4B4038")


@cell("sumushiko", 512, 512, "#E3B45E", True)
def _(p, r, W):
    """簾虫籠：细得像丝的竹条密密排着，背后打灯，透出琥珀色；横向几道细编绳。"""
    fill(p, 0, 0, W, 1, ["#E6B862", "#DDAE58", "#EBC16E", "#E2B25C"], n=10, horiz=False, over=1.06, grain=.04)
    for k in range(5):
        p.strokes(1, (.45, .55), (.26, .34), [["#F0CB80", "#D9A54E"][k % 2]], xy=np.array([[r.uniform(0, W), r.uniform(0, 1)]]), ang=(pi / 2, 0), brush="wash", alpha=.35, brk=(.4, .6))
    n = 128
    x = (np.arange(n) + .5) / n * W
    p.strokes(n, (.98, 1.04), (.0020, .0032), ["#B98438", "#A8752F", "#C99548"], xy=np.stack([x, np.full(n, .5)], 1), ang=(pi / 2, 0), brush="flat", brk=(.1, .4), jit=.03)
    p.strokes(420, (.10, .40), (.0014, .0024), ["#FBE3AC", "#8E5F24"], xy=np.stack([r.choice(x, 420) + .002, r.uniform(0, 1, 420)], 1), ang=(pi / 2, .003), brush="line", brk=(.2, .9))
    for k in range(6):
        y = (k + .5) / 6
        ln(p, 0, y, W, y, .0055, "#7E5524")
        ln(p, 0, y + .012, W, y + .012, .0035, "#7E5524")


@cell("mural", 1024, 320, "#8FC4DA")
def _(p, r, W):
    """钱汤画：富士、雪中的温泉街、河和松。"""
    fill(p, 0, .40, W, 1, ["#7FBAD6", "#92C7DC", "#6FAECF"], n=10)
    for x, y, L in ((.4, .86, .7), (2.7, .82, .8), (1.5, .93, .5)):
        R.cloudband(p, r, x - L / 2, x + L / 2, y, .06, "#F8F6EE", 5)
    R.fuji(p, r, W * .50, .34, 1.7, .52, "#4F7FA8", "#FBF9F1", shade="#436F96")
    for x in np.linspace(0, W, 15):
        at(p, [(x, .37 + .03 * sin(x * 5))], .36, .10, ["#3E6E62", "#4A7C6C", "#35614F"], 0, "dab")
        at(p, [(x + .05, .41 + .03 * sin(x * 5))], .24, .035, ["#F1F5F6"], 0, "dab")
    fill(p, 0, 0, W, .33, ["#EEF3F6", "#E4ECF1", "#F6F9FA"], n=6)
    for s in SIDES:                                                                        # 两岸的楼
        for k in range(5):
            x0 = W / 2 + s * (.34 + k * .27)
            h, w = .20 + k * .045, .22
            fill(p, min(x0, x0 + s * w), .10 - k * .012, max(x0, x0 + s * w), .10 + h, ["#F0E8D8", "#E8DECA"], n=3, over=1.02)
            for q in np.linspace(0, 1, 4):
                ln(p, x0 + s * w * q, .10 - k * .012, x0 + s * w * q, .10 + h, .012, "#4A372E")
            for j in range(3):
                y = .14 + j * h / 3.4
                ln(p, x0, y, x0 + s * w, y, .014, "#4A372E")
                fill(p, min(x0 + s * .03, x0 + s * (w - .03)), y + .012, max(x0 + s * .03, x0 + s * (w - .03)), y + h / 3.4 - .020, ["#F2C465", "#EDB650"], n=1, over=.98)
            ln(p, x0 - s * .04, .11 + h, x0 + s * (w + .04), .11 + h, .040, "#5E6672")
            ln(p, x0 - s * .04, .135 + h, x0 + s * (w + .04), .135 + h, .030, "#FAFCFD")
    for k in range(10):
        q = k / 9
        ln(p, W / 2 - .05 - .17 * q, .28 - .28 * q, W / 2 + .05 + .17 * q, .28 - .28 * q, .040, ["#3F87A6", "#5BA0BA", "#2F7494"][k % 3])
    ln(p, W / 2 - .16, .17, W / 2 + .16, .17, .024, "#B8392C")
    for q in np.linspace(-.15, .15, 6):
        ln(p, W / 2 + q, .17, W / 2 + q, .215, .010, "#B8392C")
    ln(p, W / 2 - .16, .215, W / 2 + .16, .215, .012, "#B8392C")
    for x, h in ((.10, .66), (.26, .46), (W - .12, .70), (W - .30, .44)):
        R.pine(p, r, x, .02, h)


@cell("post_hanabi", 224, 320, "#1F2A52")
def _(p, r, W):
    """花火大会的海报。"""
    fill(p, 0, 0, W, 1, ["#1F2A52", "#263260", "#1A2347"], n=8)
    for x, y, s, c in ((.40, .66, .30, "#F0C04E"), (.17, .80, .17, "#E8645A"), (.56, .84, .15, "#8FD0E0")):
        for k in range(22):
            a = k * TAU / 22
            ln(p, x + s * .16 * cos(a), y + s * .16 * sin(a), x + s * cos(a), y + s * sin(a) * .98, .010, c, "leaf")
            dot(p, x + s * cos(a), y + s * sin(a), .016, "#FFF6DC")
        for k in range(12):
            a = k * TAU / 12
            ln(p, x, y, x + s * .5 * cos(a), y + s * .5 * sin(a), .008, "#FFF0C0", "leaf")
    R.fuji(p, r, W * .5, .24, .9, .16, "#3A4A7A", "#C9D3E6", n=14)
    fill(p, 0, 0, W, .25, ["#2F4474", "#3A5084"], n=3)
    for k in range(8):
        ln(p, r.uniform(0, .4), .02 + k * .028, r.uniform(.3, W), .02 + k * .028, .006, ["#F0C04E", "#E8645A", "#8FD0E0"][k % 3], "leaf")
    fill(p, .03, .03, .17, .60, ["#F4EBD4"], n=2, horiz=False, over=1.0)
    for k, c in enumerate("花火大会"):
        write(p, r, c, .045, .465 - k * .135, .115, "#B5302A", w=.15)


@cell("post_yu", 224, 320, "#E9DCBE")
def _(p, r, W):
    """大正风的温泉海报：打伞的人站在雪桥上。"""
    fill(p, 0, 0, W, 1, ["#EADFC4", "#E4D6B6"], n=7)
    fill(p, 0, .0, W, .30, ["#8FB2BE", "#A3C1C8"], n=4)
    dot(p, .50, .82, .20, "#D9674A")
    for k in range(3):
        R.cloudband(p, r, 0, W, .66 - k * .07, .02, "#F8F3E4", 3)
    ln(p, 0, .24, W, .30, .050, "#B8392C")
    for q in np.linspace(.04, W - .04, 7):
        ln(p, q, .25 + q * .08, q, .40 + q * .06, .014, "#B8392C")
    ln(p, 0, .385, W, .43, .018, "#B8392C")
    for q in range(12):                                                                    # 人
        u = q / 11
        dot(p, .33 - .01 * u, .30 + u * .24, .17 - .075 * u, ["#5A4C86", "#6A5A96"][q % 2], 1)
    ln(p, .25, .44, .42, .44, .040, "#E3B84E")
    dot(p, .325, .60, .095, "#F6E3D0")
    dot(p, .325, .635, .11, "#2A2426")
    at(p, [(.325, .72)], .34, .11, ["#C23B32"], 0, "dab", da=0)
    at(p, [(.325, .735)], .30, .08, ["#D9544A"], 0, "dab", da=0)
    ln(p, .325, .72, .36, .46, .010, "#4A3226")
    for k in range(40):
        dot(p, r.uniform(0, W), r.uniform(.25, 1), .014, "#FFFFFF")
    for k, c in enumerate("銀山温泉"):
        write(p, r, c, .54, .82 - k * .15, .125, "#2F3E5C", w=.15)


@cell("board_cafe", 320, 384, "#2E3A34")
def _(p, r, W):
    """黑板菜单。"""
    fill(p, 0, 0, W, 1, ["#2F3B35", "#2A352F", "#35423B"], n=7, over=1.04, grain=.1)
    for y0, s, c, m in ((.74, "コーヒー", "#F4EFE0", 3), (.55, "ミルク", "#F0C9A8", 2), (.36, "プリン", "#F2D98A", 4), (.17, "カレー", "#E8B08A", 5)):
        for k, q in enumerate(s):
            write(p, r, q, .07 + k * .130, y0, .125, c, w=.105)
        for k in range(m):                                                                  # 价钱画成几枚小铜钱
            R.ring(p, .66 + k * .030, y0 + .055, .008, .014, "#C9CFC6", 10)
    dot(p, W * .5, .93, .05, "#E8B08A")
    for a, b, c_, d in ((.02, .02, W - .02, .02), (.02, .98, W - .02, .98), (.02, .02, .02, .98), (W - .02, .02, W - .02, .98)):
        ln(p, a, b, c_, d, .035, "#7A5236")


@cell("velvet", 256, 256, "#8E2F36", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#93333A", "#8A2C33", "#9C3A40", "#822830"], n=8, over=1.06, grain=.03)
    p.strokes(160, (.05, .22), (.02, .06), ["#A8464B", "#7A242C", "#B4555A"], ang=(.4, .5), brush="wash", alpha=.4, brk=(.3, .7))


@cell("velvet_g", 256, 256, "#3E5E4C", True)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#43654F", "#3C5C49", "#4A6E58", "#375443"], n=8, over=1.06, grain=.03)
    p.strokes(160, (.05, .22), (.02, .06), ["#557A62", "#2F4A3C", "#608A6E"], ang=(.4, .5), brush="wash", alpha=.4, brk=(.3, .7))


@cell("damask", 384, 384, "#5F7A66", True)
def _(p, r, W):
    """大正壁纸：灰绿底上一枝枝浅色卷草。"""
    fill(p, 0, 0, W, 1, ["#627E69", "#5C7762", "#688470"], n=8, horiz=False, over=1.05, grain=.05)
    for i in range(3):
        for j in range(3):
            x, y = (i + .25 + .5 * (j % 2)) / 3, (j + .5) / 3
            for s in SIDES:
                for dx, dy, a, L in ((.045, .03, 1.1, .11), (.075, -.02, .3, .10), (.04, -.07, -.5, .10), (.02, .09, 1.4, .09)):
                    at(p, [((x + s * dx) % 1, y + dy)], L, .034, ["#93AC8E", "#86A183"], a if s > 0 else pi - a, "leaf", da=.05)
            ln(p, x, y - .13, x, y + .13, .010, "#8BA487")
            R.petals(p, r, x, y + .005, .075, "#C9CFA6", "#D9B566", 6)


@cell("noren_mw", 512, 256, "#2F4A72")
def _(p, r, W):
    """男汤、女汤：一半藏青一半绛红。"""
    for x0, x1, c, d, g in ((0, W / 2, "#2F4A72", "#223757", "男"), (W / 2, W, "#9E3B34", "#7A2A26", "女")):
        fill(p, x0, 0, x1, 1, R.shades([c], (.93, 1.07), 3), n=8, horiz=False, over=1.03, grain=.10)
        write(p, r, g, (x0 + x1) / 2 - .24, .26, .48, "#F4EAD4", w=.150)
        for k in range(8):
            at(p, [(x0 + (k + .5) * (x1 - x0) / 8, .06)], .13, .035, [d], 0, "dab", da=0)


@cell("sepia", 320, 224, "#C9B08A")
def _(p, r, W):
    """老照片：银山的街。"""
    fill(p, 0, 0, W, 1, ["#F1E8D6"], n=2, over=1.0)
    fill(p, .07, .07, W - .07, .93, ["#C4AA82", "#BCA27A", "#CDB48E"], n=5, over=1.0)
    for k in range(5):
        at(p, [(.2 + k * .26, .66)], .42, .20, ["#9A7F5C", "#8C724F"], 0, "dab")
    for s in SIDES:
        for k in range(4):
            x0 = W / 2 + s * (.12 + k * .13)
            fill(p, min(x0, x0 + s * .12), .16, max(x0, x0 + s * .12), .42 + k * .10, ["#6E563C", "#7A6146"], n=2, over=1.0)
            for j in range(3):
                ln(p, x0 + s * .02, .25 + j * .09 + k * .02, x0 + s * .10, .25 + j * .09 + k * .02, .022, "#D9C6A0")
    for k in range(6):
        ln(p, W / 2 - .02 - k * .03, .32 - k * .04, W / 2 + .02 + k * .03, .32 - k * .04, .036, "#A58C66")


def pack2():
    x = y = row = 0
    for n, (w, h, *_r) in sorted(CELL2.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
        if x + w > PAGE2:
            x, y, row = 0, y + row, 0
        ART2[n] = (x, y, w, h)
        x, row = x + w, max(row, h)
    assert y + row <= PAGE2, y + row


pack2()


def tex_art2():
    def paint():
        pages = [np.ones((PAGE2, PAGE2, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = .5
        for i, (n, (x, y, w, h)) in enumerate(ART2.items()):
            _w, _h, base, wrap, fn = CELL2[n]
            for pg, a in zip(pages, R.painted("M12R_" + n, (w, h), (w / h, 1.0), base, wrap, 1460 + i, lambda p: fn(p, np.random.default_rng(290 + i), w / h))):
                pg[y:y + h, x:x + w] = a
        return R.store("TEX_M12_Rooms_Art", pages)
    return K.tex("TEX_M12_Rooms_Art", paint)


_cuv = Y.cuv


def cuv(cell_, st):
    """先找自己的图集，再找青湾荘的、m7_rooms 的。"""
    TWO[0] = cell_ in ART2
    if not TWO[0]:
        return _cuv(cell_, st)
    x, y, w, h = ART2[cell_]
    st = np.clip(np.asarray(st, float), 0, 1)
    return np.stack([(x + 2 + st[..., 0] * (w - 4)) / PAGE2, (y + 2 + st[..., 1] * (h - 4)) / PAGE2], -1)


Y.cuv = R.cuv = cuv
# 白天灯照出来的一圈圈亮暗在墙上看着像污渍：天亮时屋里的面只用自己那份均匀的光，入夜再让灯叠上去
_q = "if (dot(c * wl, vec3(.2126, .7152, .0722)) < wy)"
assert _q in Y.ROOM_GLSL
Y.ROOM_GLSL = Y.ROOM_GLSL.replace(_q, "if (wbNight < .35 || dot(c * wl, vec3(.2126, .7152, .0722)) < wy)")
Y.IN_GLSL = "if (wbUV.x > 600.0) " + Y.ROOM_GLSL
Y.N8 = "MAT_M12_Rooms_"


class Mats(Y.Mats):
    def __init__(self):
        super().__init__()
        art = tex_art2()
        self.put("art2", Y.mode("room", K.mat_paint, Y.N8 + "Art2", *art, 1.0), np.ones(3), dict(side="double", tail=Y.ROOM_GLSL))
        self.put("lit2", Y.mode("lit", K.mat_paint, Y.N8 + "Lit2", *art, 1.0), np.ones(3), dict(side="double", tail=GLASS_GLSL))
        rock = K.tex("TEX_M8_Bath_Rock")
        self.put("rock", Y.mode("inside", K.mat_paint, Y.N8 + "Rock", *rock, 2.4), K.mean_hex(rock[0]), dict(tail=Y.IN_GLSL))


# 彩玻璃和竹屏自己亮：青湾荘纸窗那套把颜色推得很深，用在有花样的面上会发红发黑，这里只提亮、略偏暖
GLASS_GLSL = "{ vec3 wl = wbLampMul(P); c = max(c, base * vec3(.88, .85, .78) * (1.0 - wbNight)); c = mix(c, pow(tx.rgb, vec3(1.10, 1.22, 1.40)) * wbTint * vec3(1.42, 1.16, .86) / max(wl * .55, vec3(1.0)), wbNight * .96); }"
INS = ("wood", "dark", "cloth", "paint", "metal", "straw", "weave", "stone", "plaster", "art", "rock")


class Asm(Y.Asm):
    def put(self, p, mat="wood", col="#FFFFFF", j=.02, **k):
        if TWO[0] and mat in ("atlas", "art"):
            return T.Asm.put(self, p, "art2", col, j, **k)
        if TWO[0] and mat == "lit":
            return T.Asm.put(self, p, "lit2", col, j, **k)
        return super().put(p, mat, col, j, **k)

    def done(self, coll, at=(0, 0, 0), sharp=40, **props):
        ins = {T.M.idx[q] for q in INS}
        self.uv = [u + [Y.IN_U, 0] if m[0] in ins else u for u, m in zip(self.uv, self.m)]        # 屋里的面自己带一层暖光，靠这个和屋外的分开
        return super().done(coll, at, sharp, **props)


BOX, NOW = {}, [""]


def item(a, fn, x, y, z=FL, yaw=0.0, solid=True, s=1.0, name=None, pad=0.0, top=None):
    """摆一件家具，按它自己的外形登记碰撞盒。"""
    k0 = len(a.V)
    with a.at((x, y, z), yaw, None if s == 1 else K.rot(0, 0, yaw) @ (np.eye(3) * s)):
        fn(a)
        if fn is R.StoveKero:                                                                # 它的热气标记没按当前位置换算
            a.marks[-1] = ("steam", a.wp(a.marks[-1][1]), 0.0)
    V = np.concatenate(a.V[k0:]) - A3(x, y, 0)
    c, n = cos(yaw), sin(yaw)
    U = np.stack([V[:, 0] * c + V[:, 1] * n, -V[:, 0] * n + V[:, 1] * c, V[:, 2] - z], 1)
    U = U[(U[:, 2] > .04) & (U[:, 2] < 1.5)]
    if not len(U) or not solid:
        return
    b = (float(U[:, 0].min()) - pad, float(U[:, 0].max()) + pad, float(U[:, 1].min()) - pad, float(U[:, 1].max()) + pad)
    Y.col(b[0], b[1], b[2], b[3], z - .12, z + (top or max(.62, min(float(U[:, 2].max()), 2.2))), yaw, (x, y, 0))
    BOX.setdefault(NOW[0], []).append((name or getattr(fn, "__name__", "?"), x, y, yaw, b, z))


def block(x0, x1, y0, y1, z0, z1, name=None):
    """不成件的东西（隔墙、台面、楼梯肚子）直接给碰撞盒。"""
    Y.col(x0, x1, y0, y1, z0, z1)
    if name:
        BOX.setdefault(NOW[0], []).append((name, 0, 0, 0.0, (x0, x1, y0, y1), z0))


def overlaps():
    for k, l in BOX.items():
        for i in range(len(l)):
            for j in range(i):
                P = []
                for _n, x, y, yaw, b, z in (l[i], l[j]):
                    P.append((np.array([(x + u * cos(yaw) - v * sin(yaw), y + u * sin(yaw) + v * cos(yaw)) for u, v in ((b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3]))]), z))
                if abs(P[0][1] - P[1][1]) > 1.2:
                    continue
                gap = -9
                for A_ in (P[0][0], P[1][0]):
                    for q in range(4):
                        e = A_[(q + 1) % 4] - A_[q]
                        n = np.array([e[1], -e[0]]) / max(np.linalg.norm(e), 1e-6)
                        a_, b_ = P[0][0] @ n, P[1][0] @ n
                        gap = max(gap, a_.min() - b_.max(), b_.min() - a_.max())
                if gap < -.03:
                    print("重叠 %s：%s 和 %s，%.2f 米" % (k, l[i][0], l[j][0], -gap), flush=True)


# ============================================================================ 房间外壳
def lid(*rects):
    """天花板上面那张可走面：人飞到楼里也掉不下来，屋里起跳会碰头。"""
    for x0, x1, y0, y1, z in rects:
        Y.walk("ceil", Y.rect(x0, x1, y0, y1, z))


def beams(a, x0, x1, ys, z=CE, w=.18, h=.24, col=DARK):
    for y in ys:
        a.beam((x0, y, z - h / 2), (x1, y, z - h / 2), w, h, K.srgb(col) * a.rng.uniform(.94, 1.06), segs=max(2, int((x1 - x0) / 3)), b=.018)


def beams_y(a, y0, y1, xs, z=CE, w=.18, h=.24, col=DARK):
    for x in xs:
        a.beam((x, y0, z - h / 2), (x, y1, z - h / 2), w, h, K.srgb(col) * a.rng.uniform(.94, 1.06), segs=max(2, int((y1 - y0) / 3)), b=.018)


def doma(a, x0, x1, y0, y1, steps=True, col="#8E8F8A", size=.82):
    """土间：石板、一级式台、上框，一溜拖鞋。"""
    r = a.rng
    ys = y1 - (.62 if steps else 0)
    nx, ny = max(1, int(round((x1 - x0) / size))), max(1, int(round((ys - y0) / size)))
    for i in range(nx):
        for j in range(ny):
            u0, u1, v0, v1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (ys - y0) * j / ny, y0 + (ys - y0) * (j + 1) / ny
            a.B(u0 + .006, u1 - .006, v0 + .006, v1 - .006, DO - .07, DO + r.normal(0, .0015), K.srgb(col) * r.uniform(.90, 1.10), "stone", b=.012, wear=.4)
    a.put(T.quad((x0, y0, DO - .008), (x1, y0, DO - .008), (x1, ys, DO - .008), (x0, ys, DO - .008)).box_uv(r), "stone", "#5E5F5A", 0, occ=.5)
    Y.walk("doma", Y.rect(x0, x1, y0 - .28, ys, DO))
    if steps:
        a.B(x0 + .02, x1 - .02, ys, ys + .36, DO - .05, DO + .22, "#9A7350", b=.016)
        a.B(x0 + .02, x1 - .02, ys + .34, y1, DO - .05, FL + .004, "#7E5A40", b=.018)
        Y.walk("step", Y.rect(x0, x1, ys, ys + .35, DO + .22), Y.rect(x0, x1, ys + .33, y1 + .01, FL))
        for q in np.arange(x0 + .35, x1 - .3, .52):
            for s in SIDES:
                a.puff(q + s * .058 - .046, q + s * .058 + .046, y1 - .20, y1, FL + .004, FL + .026, "#7A3A34", n=1)
                a.puff(q + s * .058 - .050, q + s * .058 + .050, y1 - .22, y1 - .12, FL + .014, FL + .062, "#9E4B40", n=1)


def shoes(a, x, y, c="#3F3B39", z=DO, yaw=0.0):
    with a.at((x, y, z), yaw):
        for s in SIDES:
            a.puff(s * .055 - .045, s * .055 + .045, -.13, .13, 0, .066, c, "paint", 1, .4)


def windows_in(a, u, n, skip, z0, z1, e=.26, nx=6, nz=4):
    """正面一间间窗的里侧。u：总宽，n 间，skip 不做的序号。"""
    px = np.linspace(-u / 2 + .09, u / 2 - .09, n + 1)
    for i in range(n):
        if i not in skip:
            Y.inner_window(a, "F", e, px[i] + .14, px[i + 1] - .14, z0, z1, nx, nz, ("lit_a", "lit_b")[i % 2])
            a.b(px[i] + .06, px[i + 1] - .06, e, e + .10, z0 - .06, z0, DARK2, wear=.4)


def koshi_wall(a, x, y0, y1, z0, z1, step=.12, half=None, col=DARK2):
    """沿 y 的格子隔断：上下框、竖棂；half 给高度时下半截做板。"""
    for y in (y0, y1):
        a.B(x - .055, x + .055, y - .055, y + .055, z0, z1, col, b=.012)
    for z in (z0 + (half or .0) + .03, z1 - .04):
        a.b(x - .045, x + .045, y0, y1, z - .04, z + .04, col, wear=.4)
    if half:
        a.b(x - .018, x + .018, y0, y1, z0, z0 + half, K.srgb(col) * 1.3, wear=.2)
    Y.koshi(a, False, x, y0 + .05, y1 - .05, z0 + (half or 0) + .06, z1 - .08, step, .030, .050, col)
    block(x - .06, x + .06, y0, y1, z0 - .1, z1, "格子%.1f" % x)


def way2(a, hz, c, u0, u1, zt, z0=FL, z1=CE, t=.16, col=DARK):
    """隔墙上的门洞框。"""
    B_ = (lambda p, q, w0, w1, a0, a1, **k: a.B(p, q, c + w0, c + w1, a0, a1, col, **k)) if hz else (lambda p, q, w0, w1, a0, a1, **k: a.B(c + w0, c + w1, p, q, a0, a1, col, **k))
    for u in (u0, u1):
        B_(u - .065, u + .065, -t / 2, t / 2, z0, z1, b=.012)
    B_(u0 + .06, u1 - .06, -t / 2 + .015, t / 2 - .015, zt, zt + .12, b=.010)


def partition(a, hz, c, u0, u1, holes=(), sk=("Juraku", "Juraku"), z0=FL, z1=CE, t=.055, cols=("#FFFFFF", "#FFFFFF"), base=.09):
    """一道实隔墙，两面可以不同面材。holes=[(u0, u1, 顶)]。"""
    hs = [(h[0], h[1], z0, h[2]) for h in holes]
    for s, k, cc in zip((1, -1), sk, cols):
        if hz:
            Y.walls(a, k, u0, u1, *((c, c + 1) if s > 0 else (c - 1, c)), z0, z1, holes={"F" if s > 0 else "B": hs}, e={"F": t, "B": t}, sides="F" if s > 0 else "B", col=cc)
        else:
            Y.walls(a, k, *((c, c + 1) if s > 0 else (c - 1, c)), u0, u1, z0, z1, holes={"L" if s > 0 else "R": hs}, e={"L": t, "R": t}, sides="L" if s > 0 else "R", col=cc)
        for w0, w1, d in ((z0, z0 + base, .018), (z1 - .06, z1, .03)):
            Y.strip(a, ("F" if s > 0 else "B") if hz else ("L" if s > 0 else "R"), c + s * t, u0, u1, w0, w1, d, DARK2, [(h[0], h[1]) for h in holes] if w0 == z0 else ())
    q = u0
    for h in sorted(holes):
        if h[0] - q > .02:
            block(*((q, h[0], c - .07, c + .07) if hz else (c - .07, c + .07, q, h[0])), z0 - .1, z1, "墙%.1f/%.1f" % (c, q))
        Y.col(*((h[0], h[1], c - .07, c + .07) if hz else (c - .07, c + .07, h[0], h[1])), h[2], z1)
        way2(a, hz, c, h[0], h[1], h[2], z0, z1)
        q = h[1]
    if u1 - q > .02:
        block(*((q, u1, c - .07, c + .07) if hz else (c - .07, c + .07, q, u1)), z0 - .1, z1, "墙%.1f/%.1f" % (c, q))


def papered(a, s, c, u0, u1, z0, z1, cell_="damask"):
    """贴壁纸：一幅幅 1.2 米宽接起来。"""
    yaw, L = {"L": pi / 2, "R": -pi / 2, "B": 0.0, "F": pi}[s], u1 - u0
    o = {"L": (c, u0), "R": (c, u1), "B": (u0, c), "F": (u1, c)}[s]
    with a.at((*o, 0), yaw):
        m, n = max(1, int(round(L / 1.25))), max(1, int(round((z1 - z0) / 1.25)))
        for i in range(m):
            for j in range(n):
                a.front(cell_, L * i / m, L * (i + 1) / m, z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n, -.004, occ=.5)


# ============================================================================ 大正的家什
def wainscot(a, s, c, u0, u1, z0, h=.95, col=WAL, step=.42, gaps=()):
    """墙裙：一格格凹板。"""
    Y.strip(a, s, c, u0, u1, z0, z0 + h, .016, col, gaps)
    Y.strip(a, s, c, u0, u1, z0 + h - .03, z0 + h + .03, .045, K.srgb(col) * 1.15, gaps)
    Y.strip(a, s, c, u0, u1, z0, z0 + .13, .032, K.srgb(col) * .9, gaps)
    n = max(1, int((u1 - u0) / step))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        if not any(g[0] - .05 < u < g[1] + .05 for g in gaps):
            Y.strip(a, s, c, u - .035, u + .035, z0 + .12, z0 + h - .03, .028, K.srgb(col) * 1.08)


def sofa(a, W=1.7, cell_="velvet", legs="#4A2C1E"):
    """丝绒沙发：雕木框、拉扣靠背、卷扶手。背靠 y=0 朝 −Y。"""
    D, red = .82, cell_ == "velvet"
    dk, md = ("#6E242B", "#7A2830") if red else ("#2F4A3C", "#36543F")
    a.sheet(lambda u, v: np.stack([-W / 2 + .10 + (W - .20) * u, -D + .06 + (D - .22) * v, .30 + .13 * np.minimum(1, 6 * np.minimum(v, 1 - v) + .15) + .012 * np.sin(u * pi * 6) ** 2], 1), 12, 5, cell_, (4, 1), fold=.8)
    a.b(-W / 2 + .10, W / 2 - .10, -D + .06, -D + .09, .16, .34, dk, "cloth", "k")

    def back(u, v):
        arch = .10 * np.sin(np.clip(u, 0, 1) * pi) ** .8
        return np.stack([-W / 2 + .10 + (W - .20) * u, -.22 + .10 * v - .050 * np.abs(np.sin(u * 6 * pi)) * np.abs(np.sin(v * pi * 2)) ** .6, .38 + (.50 + arch) * v], 1)
    a.sheet(back, 24, 8, cell_, (4, 1), fold=1.4)
    for i in range(1, 6):
        a.orb(-W / 2 + .10 + (W - .20) * i / 6, -.178, .65 + .03 * sin(i * pi / 6), .014, col=dk, mat="cloth", n=6, m=4)
    a.tube([(-W / 2 + .06 + (W - .12) * u, -.07, .90 + .11 * max(sin(u * pi), 0) ** .8) for u in np.linspace(0, 1, 13)], .030, legs, "wood", 7)
    a.b(-W / 2 + .08, W / 2 - .08, -.08, -.03, .16, .90, K.srgb(legs) * 1.2, wear=.2)
    for s in SIDES:
        x = s * (W / 2 - .06)
        a.sheet(lambda u, v: np.stack([x + s * (.075 * np.cos(v * 1.5 * pi - pi * .5) - .02), -D + .08 + (D - .16) * u, .52 + .085 * np.sin(v * 1.5 * pi - pi * .5)], 1), 4, 8, cell_, (1, 1), flip=s > 0)
        a.b(x - .055, x + .055, -D + .08, -.08, .16, .52, md, "cloth", "t")
        a.turn([(.10, 0), (.09, .012), (.05, .018), (.001, .022)], x, -D + .085, .53, legs, "wood", 10, rot=(pi / 2, 0, 0))
        for y in (-D + .12, -.10):
            a.turn([(.022, 0), (.034, .05), (.020, .10), (.036, .16)], x, y, 0, legs, "wood", 8)
    a.beam((-W / 2 + .02, -D + .08, .17), (W / 2 - .02, -D + .08, .17), .05, .07, legs, b=.012)
    for q in ((-W / 4, W / 4) if W > 1.2 else (0,)):
        a.seat(q, -.46, .44)


def bentwood(a, col="#6A3A22"):
    """弯木咖啡椅：圆坐面、蒸弯的靠背圈。坐的人朝 −Y。"""
    a.turn([(.20, .435), (.215, .445), (.215, .465), (.19, .472), (.001, .462)], 0, 0, 0, col, "wood", 16)
    a.turn([(.16, .474), (.001, .468)], 0, 0, 0, "#C9A267", "weave", 14)
    for sx in SIDES:
        a.tube([(sx * .155, -.14, .44), (sx * .185, -.19, 0)], [.017, .013], col, "wood", 6)
        a.tube([(sx * .185, .22, 0), (sx * .165, .165, .44), (sx * .175, .215, .70), (sx * .13, .245, .87), (0, .255, .92)], .015, col, "wood", 7)
        a.tube([(sx * .11, .175, .46), (sx * .105, .220, .68), (0, .240, .80)], .010, col, "wood", 6)
    a.tube([(.165 * cos(t), .165 * sin(t), .22) for t in np.linspace(0, TAU, 17)], .010, col, "wood", 5, False)
    a.seat(0, 0, .468)


def marble(a, r=.36, h=.72):
    """大理石圆桌，铸铁脚。"""
    a.turn([(r - .02, h - .03), (r, h - .022), (r, h - .006), (r - .012, h), (.001, h)], 0, 0, 0, "#E9E6DE", "stone", 22)
    a.turn([(.045, .10), (.030, .16), (.040, .30), (.026, .36), (.034, h - .10), (.09, h - .03)], 0, 0, 0, R.IRON, "metal", 10)
    for k in range(3):
        t = k * TAU / 3 + .4
        c, s = cos(t), sin(t)
        a.tube([(.02 * c, .02 * s, .16), (.15 * c, .15 * s, .14), (.24 * c, .24 * s, .05), (.29 * c, .29 * s, .012)], [.022, .020, .016, .020], R.IRON, "metal", 6)


def pudding(a, x, y, z):
    R.dish(a, x, y, z, .075, "#F4F0E6")
    a.turn([(.036, 0), (.028, .040), (.001, .042)], x, y, z + .012, "#EFC35E", "paint", 10)
    a.turn([(.026, 0), (.024, .008), (.001, .010)], x, y, z + .052, "#7A4422", "paint", 10)


def coffee(a, x, y, z):
    R.dish(a, x, y, z, .070, "#F4F0E6")
    R.cup(a, x, y, z + .012, .036, .055, "#F4F0E6", "#4A2C1C")


def cafe_set(a, n=2, r=.36, food=0):
    marble(a, r)
    z = .72
    for k in range(n):
        t = k * TAU / n + .35
        with a.at((cos(t) * (r + .30), sin(t) * (r + .30), 0), t - pi / 2):
            bentwood(a)
        coffee(a, cos(t) * r * .58, sin(t) * r * .58, z)
        if (k + food) % 2:
            pudding(a, cos(t + .7) * r * .55, sin(t + .7) * r * .55, z)
    a.turn([(.028, 0), (.034, .05), (.018, .09), (.022, .10)], 0, 0, z, "#8FB5BC", "paint", 9)
    R.flowers(a, 0, 0, z + .08, 3, .03, .12, ("#E8B8C0", "#F3E7D8"), .024)


def gramophone(a):
    """留声机：雕木柜、转盘、黄铜大喇叭。背靠 y=0。"""
    a.B(-.27, .27, -.50, -.02, .06, .74, WAL, b=.016)
    a.B(-.30, .30, -.53, 0, .74, .80, K.srgb(WAL) * 1.2, b=.014)
    a.B(-.29, .29, -.52, 0, 0, .07, K.srgb(WAL) * .85, b=.012)
    for s in SIDES:
        R.frame(a, *sorted((s * .015, s * .245)), .12, .70, -.505, .035, .02, K.srgb(WAL) * 1.35)
        a.orb(s * .035, -.522, .42, .012, col=BRASS, mat="metal", n=6, m=4)
    a.B(-.24, .24, -.47, -.05, .80, .92, "#6E4128", b=.014)
    a.turn([(.172, 0), (.172, .012)], 0, -.27, .921, "#2A2626", "paint", 22)
    a.disc("record", (0, -.27, .934), .17, 22, "z")
    a.tube([(.20, -.10, .92), (.20, -.10, 1.02), (.14, -.16, 1.02), (.07, -.24, .955)], .012, BRASS, "metal", 6)
    a.turn([(.028, 0), (.028, .03), (.001, .032)], .07, -.245, .94, BRASS, "metal", 9)
    path = np.array([(.20, -.10, 1.02), (.21, -.06, 1.20), (.16, -.08, 1.38), (.05, -.17, 1.50), (-.03, -.27, 1.56), (-.10, -.40, 1.60)])
    rad = np.array([.016, .026, .045, .085, .15, .27])
    a.put(K.tube(path, rad, 14, caps=False), "metal", "#D9A94A", .02, smooth=True)
    q = K.tube(path, rad * .985, 14, caps=False)
    q.F = [f[::-1] for f in q.F]
    a.put(q, "metal", "#8E6428", .02, smooth=True)
    a.tube([(.27, -.27, .87), (.34, -.27, .87), (.34, -.27, .80)], .008, R.IRON, "metal", 5)


def tall_clock(a):
    """落地钟。背靠 y=0。"""
    a.B(-.24, .24, -.30, 0, 0, .42, WAL, b=.016)
    a.B(-.18, .18, -.25, 0, .42, 1.42, K.srgb(WAL) * 1.12, b=.012)
    a.B(-.24, .24, -.30, 0, 1.42, 1.94, WAL, b=.016)
    a.B(-.28, .28, -.34, 0, 1.94, 2.0, K.srgb(WAL) * 1.25, b=.014)
    for s in SIDES:
        a.turn([(.05, 0), (.06, .02), (.02, .05), (.03, .09), (.002, .15)], s * .20, -.16, 2.0, BRASS, "metal", 9)
        a.turn([(.018, 0), (.022, .02), (.016, .04), (.016, .46), (.022, .48)], s * .215, -.305, 1.44, BRASS, "metal", 7)
    a.disc("clock", (0, -.305, 1.68), .175, 24, "y")
    a.tube([(.185 * cos(t), -.308, 1.68 + .185 * sin(t)) for t in np.linspace(0, TAU, 25)], .014, BRASS, "metal", 6, False)
    a.b(-.12, .12, -.256, -.250, .54, 1.32, "#2A1E18", "paint", "k")
    R.frame(a, -.14, .14, .50, 1.36, -.258, .03, .02, K.srgb(WAL) * 1.4)
    a.tube([(0, -.262, 1.30), (.03, -.262, .78)], .006, BRASS, "metal", 4)
    a.turn([(.060, 0), (.060, .012), (.001, .018)], .032, -.262, .74, "#E3B84E", "metal", 14, rot=(pi / 2, 0, 0))
    for s in SIDES:
        a.tube([(s * .07, -.262, 1.30), (s * .07, -.262, 1.0)], .003, BRASS, "metal", 4)
        a.turn([(.018, 0), (.018, .14)], s * .07, -.262, .86, BRASS, "metal", 8)


def tulips(a, x, y, z, n=5, r=.42, reach=5.5, mark=True, zt=CE):
    """大正吊灯：黄铜弯臂，磨砂玻璃的郁金香灯罩。z 是灯臂高，zt 是天花。"""
    a.tube([(x, y, z), (x, y, zt)], .012, BRASS, "metal", 6)
    a.turn([(.06, 0), (.05, .03), (.02, .04)], x, y, zt - .04, BRASS, "metal", 12)
    a.turn([(.02, -.10), (.05, -.06), (.07, 0), (.04, .06), (.02, .12)], x, y, z, BRASS, "metal", 12)
    for k in range(n):
        t = k * TAU / n + .3
        c, s = cos(t), sin(t)
        q = lambda u, h: (x + c * u, y + s * u, z + h)
        a.tube([q(.04, 0), q(r * .5, -.07), q(r * .85, -.02), q(r, .07), q(r, .02)], .010, BRASS, "metal", 6)
        a.turn([(.022, .02), (.050, -.01), (.072, -.06), (.080, -.12), (.098, -.155), (.092, -.155), (.070, -.11)], *q(r, 0), "#FFF1D2", "lamp", 12)
        a.orb(*q(r, -.09), .035, col="#FFF8E6", mat="lamp", n=7, m=5)
    if mark:
        a.mark("lantern", (x, y, z - .9), reach=min(reach, 4.4))


def rose_lamp(a, x, y, z, r=.30, h=.24, stand=None, reach=3.2, zt=CE):
    """彩玻璃伞灯。stand 给高度时立在桌上，不给就吊到天花 zt。"""
    n, m = 18, 5
    t = np.linspace(0, TAU, n + 1)
    V, F, uv = [], [], []
    for j in range(m + 1):
        q = j / m
        rr, zz = r * (.22 + .78 * sin(q * pi / 2) ** .9), z + h * (1 - q ** 1.7)
        V += [(x + rr * cos(k), y + rr * sin(k), zz) for k in t]
    for j in range(m):
        for i in range(n):
            F.append((j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1))
            uv += [((i % 6) / 6, 1 - j / m), ((i % 6) / 6, 1 - (j + 1) / m), ((i % 6 + 1) / 6, 1 - (j + 1) / m), ((i % 6 + 1) / 6, 1 - j / m)]
    a.put(K.Piece(V, F, None, cuv("stain_rose", np.array(uv) * [1, .5] + [0, .5])), "lit", "#FFFFFF", 0, smooth=True, occ=.1)
    a.tube([(x + r * cos(k), y + r * sin(k), z) for k in t], .008, "#4A3A2A", "metal", 5, False)
    a.turn([(.05, 0), (.03, .03), (.01, .06)], x, y, z + h - .01, BRASS, "metal", 9)
    a.orb(x, y, z + .07, .045, col="#FFF4DC", mat="lamp", n=8, m=6)
    if stand:
        a.turn([(.10, 0), (.09, .02), (.03, .05), (.022, .14), (.034, .20), (.018, .26), (.014, stand)], x, y, z - stand, BRASS, "metal", 11)
    else:
        a.tube([(x, y, z + h), (x, y, zt)], .008, BRASS, "metal", 5)
    a.mark("lantern", (x, y, z - .1), reach=reach)


def hibachi(a, col="#3F6A86"):
    """瓷火钵：蓝白釉，灰上埋着红炭，铁壶坐着。"""
    a.turn([(.20, 0), (.27, .06), (.31, .20), (.30, .34), (.27, .38), (.24, .38), (.24, .30), (.001, .29)], 0, 0, 0, col, "paint", 18)
    for z, q in ((.10, .291), (.31, .306)):
        a.turn([(q, z), (q + .004, z + .022)], 0, 0, 0, "#E9ECE6", "paint", 18)
    for i in range(6):
        t = i * 1.05
        a.orb(.09 * cos(t), .09 * sin(t), .315, .036, .028, .026, "#F2803C" if i % 2 else "#4A3E3A", "lamp" if i % 2 else "paint", 6, 4)
    R.kettle(a, 0, 0, .36, .95, "#4B4643", handle="#4B4643")


def yukata_rack(a, W=2.6, H=1.55, n=4):
    """浴衣架：一根长竿，一件件浴衣正面朝外挂着。"""
    for s in SIDES:
        a.B(s * W / 2 - .03, s * W / 2 + .03, -.32, .32, 0, .05, DARK2, b=.01)
        a.B(s * W / 2 - .025, s * W / 2 + .025, -.025, .025, .05, H + .08, DARK2, b=.01)
    a.tube([(-W / 2 - .08, 0, H), (W / 2 + .08, 0, H)], .018, "#8A6242", "wood", 7)
    for i in range(n):
        Y.yukata(a, -W / 2 + W * (i + .5) / n, .05, H - .01, ("yk_nami", "yk_ajisai", "yk_kingyo", "yk_take")[i % 4], 0, ("#C9A04E", "#8E3A34", "#3E5E86", "#A8463A")[i % 4], .50)


def sake_shelf(a, W=2.4, H=2.1, rows=4, d=.30):
    """酒架：一格格清酒瓶、陶壶、猪口。背靠 y=0。"""
    r = a.rng
    a.b(-W / 2, W / 2, -.03, 0, 0, H, "#4A3226", skip="k")
    for i in range(rows + 1):
        z = H * i / rows
        a.B(-W / 2, W / 2, -d, 0, max(z - .035, 0), z + (.0 if i else .035), DARK2, b=.006)
    for s in SIDES:
        a.B(s * W / 2 - .025, s * W / 2 + .025, -d, 0, 0, H, DARK2, b=.008)
    for i in range(rows):
        z, x = H * i / rows + (.035 if not i else 0), -W / 2 + .09
        while x < W / 2 - .08:
            k = r.random()
            if k < .62:
                R.bottle(a, x, -.15, z, .042, .33, ["#3F5A3E", "#4A3226", "#2F4A5A", "#8A5A3C", "#5E7A50"][r.integers(5)], ["#EDE3CC", "#C23B32", "#C9A04E"][r.integers(3)], 8)
                a.b(x - .030, x + .030, -.196, -.190, z + .08, z + .18, "#F4EEDC", "paint", "k", 0)
                x += .115
            elif k < .82:
                a.turn([(.04, 0), (.06, .05), (.062, .12), (.03, .18), (.034, .20)], x + .02, -.15, z, ["#B08A6A", "#7A8E8A", "#D9CDB4"][r.integers(3)], "paint", 10)
                x += .16
            else:
                for q in range(2):
                    R.cup(a, x + q * .07, -.17, z, .030, .045, "#E9E4D6")
                x += .20


def mural_frame(a, cell_, x0, x1, z0, z1, y, w=.06, col=DARK2):
    a.front(cell_, x0, x1, z0, z1, y, occ=.2)
    R.frame(a, x0 - w * .6, x1 + w * .6, z0 - w * .6, z1 + w * .6, y + .005, w, .035, col)


def poster(a, cell_, x, z, w=.42, y=-.012):
    h = w * CELL2[cell_][1] / CELL2[cell_][0]
    a.front(cell_, x - w / 2, x + w / 2, z, z + h, y, occ=.2)
    R.frame(a, x - w / 2 - .012, x + w / 2 + .012, z - .012, z + h + .012, y + .004, .022, .018, DARK2)


def on_wall(a, s, c, u, fn, z=0.0):
    """在某面墙上挂东西：s 是哪面墙 F/B/L/R（房间里看），c 墙面坐标，u 沿墙的位置。局部 −Y 朝屋里。"""
    yaw, p = {"F": (pi, (u, c)), "B": (0.0, (u, c)), "L": (pi / 2, (c, u)), "R": (-pi / 2, (c, u))}[s]
    with a.at((*p, z), yaw):
        fn(a)


def hang_noren(a, cell_, x, y, z, w, h=.86, n=3):
    """固定挂着、会轻轻晃的门帘。"""
    a.tube([(x - w / 2 - .06, y, z), (x + w / 2 + .06, y, z)], .020, "#6B4B36", "wood", 6)
    nz = 6
    for j in range(n):
        e0, e1 = x - w / 2 + w * j / n + .010, x - w / 2 + w * (j + 1) / n - .010
        zz = np.linspace(z + .02, z - h, nz)
        V = [(q, y + .018 * sin(i * 1.4 + j * 2 + s * 1.2), v) for i, v in enumerate(zz) for s, q in enumerate((e0, (e0 + e1) / 2, e1))]
        F = [(3 * i + s + 3, 3 * i + s + 4, 3 * i + s + 1, 3 * i + s) for i in range(nz - 1) for s in range(2)]
        uv = np.array([((V[k][0] - (x - w / 2)) / w, (V[k][2] - z + h) / (h + .02)) for f in F for k in f])
        a.put(K.Piece(V, F, None, cuv(cell_, uv)), "art", "#FFFFFF", 0, sway=np.repeat(np.linspace(0, .030, nz), 3), smooth=True, occ=.2)


# ============================================================================ 浴池
WATERS = []


def tub(a, x0, x1, y0, y1, fl, name, style="hinoki", rim=.42, w=.16, seat="NSEW", deep=.34, spout=None):
    """浴池：槽壁、口沿、水下坐台、池底、水面。rim 离地高。"""
    zr, zw, zs, zb = fl + rim, fl + rim - .075, fl - .02, fl - deep
    wood = style == "hinoki"
    c1, c2, mt = ("#D9B482", "#C99F6C", "wood") if wood else ("#8E9A94", "#7C8A84", "stone")
    for q0, q1, v0, v1 in ((x0, x1, y0, y0 + w), (x0, x1, y1 - w, y1), (x0, x0 + w, y0 + w, y1 - w), (x1 - w, x1, y0 + w, y1 - w)):
        a.B(q0, q1, v0, v1, zr - .06, zr, c1, mt, b=.016, j=.03, wear=.8)
        Y.col(q0, q1, v0, v1, zb - .1, zr)
    n = 3 if wood else 1
    for k in range(n):
        z0, z1 = fl - .02 + k * (rim - .04) / n, fl - .02 + (k + 1) * (rim - .04) / n - (.006 if wood else 0)
        for q0, q1, v0, v1, sk in ((x0 + .03, x1 - .03, y0 + .03, y0 + .06, "ktb"), (x0 + .03, x1 - .03, y1 - .06, y1 - .03, "ftb"), (x0 + .03, x0 + .06, y0 + .03, y1 - .03, "rtb"), (x1 - .06, x1 - .03, y0 + .03, y1 - .03, "ltb")):
            a.b(q0, q1, v0, v1, z0, z1, c2, mt, sk, .06, .3)
    X0, X1, Y0, Y1 = x0 + w - .01, x1 - w + .01, y0 + w - .01, y1 - w + .01
    sk = "BoardWall" if wood else "TileBlue"
    cc = "#E0BE8C" if wood else "#FFFFFF"
    for (ox, oy), (ux, uy), L in (((X0, Y0), (0, 1), Y1 - Y0), ((X1, Y1), (0, -1), Y1 - Y0), ((X1, Y0), (-1, 0), X1 - X0), ((X0, Y1), (1, 0), X1 - X0)):
        Y.pane(a, sk, (ox, oy, zb), (ux, uy, 0), Y.Z_, L, zr - zb - .02, col=cc)
    Y.floor(a, sk, X0, X1, Y0, Y1, zb, col=cc)
    Y.walk("tub", Y.rect(X0, X1, Y0, Y1, zb))
    b = .44
    for s, q in (("S", (X0, X1, Y0, Y0 + b)), ("N", (X0, X1, Y1 - b, Y1)), ("W", (X0, X0 + b, Y0, Y1)), ("E", (X1 - b, X1, Y0, Y1))):
        if s in seat:
            a.b(*q, zb, zs, c2, mt, "b", wear=.4)
            Y.col(*q, zb - .1, zs)
    g = K.Geo()
    nx, ny = max(2, int((X1 - X0) / .35)), max(2, int((Y1 - Y0) / .35))
    V = [(x, y, zw) for y in np.linspace(Y0, Y1, ny + 1) for x in np.linspace(X0, X1, nx + 1)]
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    g.add(K.Piece(V, F, None, np.array([V[k][:2] for f in F for k in f])), (1, 1, 1), 0)
    WATERS.append((name, g, dict(x0=float(X0), x1=float(X1), y0=float(Y0), y1=float(Y1), z=float(zw))))
    if spout:                                                                                # 汤口：木槽里淌出来
        sx, sy, dx, dy = spout
        d = unit(A3(dx, dy, 0))
        s_ = unit(np.cross(Y.Z_, d))
        P0, P1 = A3(sx, sy, zr + .30), A3(sx, sy, zr + .24) + d * .55
        for u, w_, h in ((0, .15, .02), (.075, .02, .09), (-.075, .02, .09)):
            a.beam(P0 + s_ * u + Y.Z_ * (h / 2), P1 + s_ * u + Y.Z_ * (h / 2), w_, h, "#D9B482", b=.005)
        a.put(K.stone(a.rng, .50, .46, .60, 3, .34, .07).move(sx - d[0] * .02, sy - d[1] * .02, zr + .04), "stone", "#8E9A94", .02)
        e = P1 + d * .03 + Y.Z_ * .02
        a.mark("spout", e, math.atan2(d[0], -d[1]), to=round(float(zw), 3), pool=name)
    for q in np.linspace(0, 1, max(1, int((X1 - X0) * (Y1 - Y0) / 3)) + 2)[1:-1]:
        a.mark("steam", (X0 + (X1 - X0) * q, (Y0 + Y1) / 2 + .25 * sin(q * 9), zw), size=.9)


def wash(a, u0, n, step=1.02):
    """洗身位：背靠 y=0 朝 −Y，沿 x 排开。镜子、龙头、花洒、小凳、木桶。"""
    for i in range(n):
        u = u0 + i * step
        a.B(u - .42, u + .42, -.17, 0, .42, .46, "#D8DCD2", "stone", b=.010)
        a.b(u - .20, u + .20, -.022, 0, .62, 1.18, "#CFE0E2", "metal", "k", 0, 0)
        R.frame(a, u - .22, u + .22, .60, 1.20, -.014, .030, .03, "#C99F6C")
        a.tube([(u - .10, 0, .52), (u - .10, -.13, .52), (u - .10, -.14, .47)], .013, BRASS, "metal", 6)
        a.tube([(u + .12, -.012, .52), (u + .20, -.05, .80), (u + .26, -.04, 1.10), (u + .27, -.05, 1.34)], .010, "#C9CDC9", "metal", 5)
        a.turn([(.016, 0), (.040, .02), (.040, .035), (.001, .036)], u + .27, -.08, 1.33, "#C9CDC9", "metal", 9, rot=(pi * .72, 0, 0))
        for k, c in enumerate(("#E9E4D6", "#8FA58C", "#C9A27A")):
            R.bottle(a, u + .02 + k * .085, -.08, .46, .026, .17, c, "#4A3226", 6)
        Y.stool_bath(a, u, -.56, 0, a.rng.normal(0, .3))
        if i % 2 == 0:
            Y.bucket(a, u + .30, -.44, 0)


def lockers(a, W=2.2, H=1.35, nx=4, nz=3):
    """脱衣架：格子里竹篮、叠好的浴衣和毛巾。背靠 y=0。"""
    for i in range(nx + 1):
        u = -W / 2 + W * i / nx
        a.b(u - .014, u + .014, -.40, 0, 0, H, "#C99F6C")
    for k in range(nz + 1):
        z = H * k / nz
        a.b(-W / 2, W / 2, -.40, 0, z - (.014 if k else 0), z + .014, "#D9B482", wear=.4)
    a.b(-W / 2, W / 2, -.02, 0, 0, H, "#B08A5E", skip="k")
    for i in range(nx):
        for k in range(nz):
            u, z = -W / 2 + W * (i + .5) / nx, H * k / nz + .014
            if (i * 3 + k * 2) % 5 != 1:
                Y.basket(a, u, -.20, z, min(.40, W / nx - .10), .30, .17, (i + k) % 2 == 0, ("yk_nami", "yk_ajisai", "yk_take", None)[(i + k * 2) % 4])


def shoe_box(a, W=1.3, H=1.25, nx=5, nz=4):
    """公共浴场的鞋箱：一格格小木门，挂着木牌钥匙，有几格开着。"""
    a.B(-W / 2 - .03, W / 2 + .03, -.36, 0, H, H + .04, "#A8703F", b=.01)
    a.b(-W / 2, W / 2, -.34, 0, 0, H, "#5E4030", skip="kb", wear=.2)
    for i in range(nx):
        for k in range(nz):
            u0, u1, z0, z1 = -W / 2 + W * i / nx + .008, -W / 2 + W * (i + 1) / nx - .008, H * k / nz + .012, H * (k + 1) / nz - .008
            a.b(u0, u1, -.358, -.34, z0, z1, K.srgb("#B98A56") * a.rng.uniform(.92, 1.08), skip="k", wear=.5)
            a.b((u0 + u1) / 2 - .020, (u0 + u1) / 2 + .020, -.372, -.358, z1 - .10, z1 - .02, "#EAD9B4" if (i * 3 + k) % 4 else "#4A3226", wear=.3)


def tile_floor(a, x0, x1, y0, y1, z, size=.6, col="#A9BDB2", hole=None, joint="#7C8A84"):
    """石板铺地，绕开浴池（hole）。"""
    r = a.rng
    nx, ny = max(1, int(round((x1 - x0) / size))), max(1, int(round((y1 - y0) / size)))
    xs, ys = list(np.linspace(x0, x1, nx + 1)), list(np.linspace(y0, y1, ny + 1))

    def cut(q0, q1, w0, w1, hole=hole):
        if not hole:
            return [(q0, q1, w0, w1)]
        h0, h1, v0, v1 = hole
        if q0 >= h1 or q1 <= h0 or w0 >= v1 or w1 <= v0:
            return [(q0, q1, w0, w1)]
        m0, m1 = max(q0, h0), min(q1, h1)
        return [q for q in ((q0, m0, w0, w1), (m1, q1, w0, w1), (m0, m1, w0, v0), (m0, m1, v1, w1)) if q[1] - q[0] > .04 and q[3] - q[2] > .04]
    for i in range(nx):
        for j in range(ny):
            for q0, q1, w0, w1 in cut(xs[i], xs[i + 1], ys[j], ys[j + 1]):
                a.B(q0 + .005, q1 - .005, w0 + .005, w1 - .005, z - .05, z + r.normal(0, .0012), K.srgb(col) * r.uniform(.92, 1.10), "stone", b=.008, wear=.3)
    for q0, q1, w0, w1 in cut(x0, x1, y0, y1, hole and (hole[0] + .07, hole[1] - .07, hole[2] + .07, hole[3] - .07)):       # 垫层往池脚下多伸几厘米，不漏缝
        a.put(T.quad((q0, w0, z - .008), (q1, w0, z - .008), (q1, w1, z - .008), (q0, w1, z - .008)).box_uv(r), "stone", joint, 0, occ=.4)
        Y.walk("floor", Y.rect(q0, q1, w0, w1, z))


# ============================================================================ A 月見楼：玄关、帐场、飴色的大楼梯、地炉、大正客厅，二楼谈话室
def flight(a, x0, x1, y0, z0, rise, run, n, along="y", rail=(1, 1)):
    """一段楼梯：沿 +y（或 +x）往上。踏面、踢面、红毯、铜压条、车旋栏杆、圆扶手。x0、x1 是横向，y0 是起步处。"""
    hz = along == "y"
    f = (lambda u, v, w: (u, v, w)) if hz else (lambda u, v, w: (v, u, w))
    B_ = lambda u0, u1, v0, v1, a0, a1, c, **k: a.B(*((u0, u1, v0, v1) if hz else (v0, v1, u0, u1)), a0, a1, c, **k)
    C_ = lambda u0, u1, v0, v1, a0, a1: Y.col(*((u0, u1, v0, v1) if hz else (v0, v1, u0, u1)), a0, a1)
    end, m, w = y0 + n * run, (x0 + x1) / 2, (x1 - x0) * .33
    for i in range(n):
        p, q, z = y0 + i * run, y0 + (i + 1) * run, z0 + (i + 1) * rise
        B_(x0, x1, p - .03, q + .02, z - .045, z, K.srgb(AME) * a.rng.uniform(.95, 1.08), b=.014, wear=.9)
        B_(x0 + .02, x1 - .02, p, p + .022, z - rise, z - .045, K.srgb(AME) * .82, b=.004, wear=.2)
        v0, vm, v1 = i / n, (i + .35) / n, (i + 1) / n
        for P, r0, r1 in (([(m - w, p - .034, z - rise + .004), (m + w, p - .034, z - rise + .004), (m + w, p - .034, z + .006), (m - w, p - .034, z + .006)], v0, vm), ([(m - w, p - .034, z + .006), (m + w, p - .034, z + .006), (m + w, q, z + .006), (m - w, q, z + .006)], vm, v1)):
            P = [f(*k) for k in P]
            st = [(0, r0), (1, r0), (1, r1), (0, r1)]
            if not hz:
                P, st = P[::-1], st[::-1]
            a.put(T.quad(*P, cuv("carpet", st)), "atlas", "#FFFFFF", 0, occ=.4)
        a.tube([f(m - w - .03, p + .004, z - rise + .012), f(m + w + .03, p + .004, z - rise + .012)], .008, BRASS, "metal", 5)
        C_(x0, x1, p, end, max(z0 - .1, z - 1.1), z)                                       # 高过 1.2 米的盒子会被页面当成顶到屋面的墙，踏步上就走不过去
    for e, on in zip((x0 + .06, x1 - .06), rail):
        if not on:
            continue
        for i in range(n * 2):
            v, z = y0 + (i + .5) * run / 2, z0 + (i // 2 + 1) * rise
            top = z0 + (v - y0) / run * rise + rise * .5 + .80
            a.turn([(.020, 0), (.026, .05), (.014, .10), (.022, .24), (.024, .34), (.013, .46), (.018, top - z - .03)], *f(e, v, z), K.srgb(AME) * 1.05, "wood", 7)
        a.tube([f(e, y0 - .02, z0 + rise * .5 + .80), f(e, end, z0 + n * rise + rise * .5 + .80)], .036, K.srgb(AME) * 1.12, "wood", 8)
        for i in range(n):
            C_(e - .05, e + .05, y0 + i * run, y0 + (i + 1) * run, z0 + (i + 1) * rise - .1, z0 + (i + 1) * rise + .80)
    W_ = lambda v0, v1, a0, a1: [f(x0, v0, a0), f(x1, v0, a0), f(x1, v1, a1), f(x0, v1, a1)]
    Y.walk("stair", W_(y0 - .03, y0 + (n - 1) * run, z0 + rise * .9, z0 + n * rise), W_(y0 + (n - 1) * run, end + .02, z0 + n * rise, z0 + n * rise))


def newel(a, x, y, z, h=1.12, lamp=True):
    """起步的大望柱，顶上一盏铜座灯。"""
    a.B(x - .075, x + .075, y - .075, y + .075, z, z + h, K.srgb(AME) * .95, b=.018, wear=.8)
    for zz in (.10, h - .16):
        a.B(x - .09, x + .09, y - .09, y + .09, z + zz, z + zz + .06, K.srgb(AME) * 1.15, b=.014)
    a.turn([(.10, 0), (.10, .03), (.04, .06)], x, y, z + h, BRASS, "metal", 12)
    if lamp:
        a.turn([(.05, .06), (.095, .12), (.115, .20), (.10, .29), (.05, .34), (.001, .35)], x, y, z + h, "#FFF1D2", "lamp", 14)
        for k in range(6):
            t = k * TAU / 6
            a.tube([(x + q * cos(t), y + q * sin(t), z + h + v) for q, v in ((.055, .06), (.100, .12), (.120, .20), (.104, .29), (.05, .35))], .005, BRASS, "metal", 4)


def balusters(a, x0, x1, z, n, h=.90):
    """平台、楼梯口的横栏：沿局部 x，y=0。"""
    a.beam((x0, 0, z + h), (x1, 0, z + h), .07, .06, K.srgb(AME) * 1.1, b=.016)
    a.beam((x0, 0, z + .06), (x1, 0, z + .06), .06, .05, AME, b=.010)
    for q in np.linspace(x0 + .06, x1 - .06, n):
        a.turn([(.020, .08), (.026, .13), (.014, .22), (.024, .46), (.013, .64), (.018, h - .02)], q, 0, z, K.srgb(AME) * 1.05, "wood", 7)


def desk(a):
    """帐场台：账本、按铃、招财猫、插花；掌柜站在 +X 一侧，客人在 −X。长 2.6，中心在原点。"""
    a.b(-.27, .33, -1.26, 1.26, 0, .96, "#8A5C3C", wear=0, skip="b")
    a.B(-.38, .40, -1.34, 1.34, .96, 1.02, "#A8703F", b=.014)
    a.B(-.33, -.27, -1.30, 1.30, 0, .10, DARK, b=.008)
    Y.koshi(a, False, -.30, -1.26, 1.26, .10, .92, .10, .030, .04, "#6E4A33")
    for y in (-1.30, 1.30):
        a.B(-.34, -.25, y - .045, y + .045, 0, .96, DARK, b=.010)
    t = 1.02
    a.top("ledger", -.20, .20, -.48, -.10, t + .012)
    a.B(-.21, .21, -.50, -.08, t, t + .010, "#5E3E2C", b=.003)
    a.tube([(.16, -.24, t + .02), (.26, -.42, t + .03)], .006, "#2E2723", "wood", 5)
    a.turn([(.055, 0), (.055, .012), (.012, .016), (.042, .022), (.046, .040), (.030, .062), (.006, .070), (.006, .082)], -.08, .42, t, BRASS, "metal", 12)
    Y.cat(a, .02, 1.06, t, -pi / 2, 1.25)
    a.turn([(.05, 0), (.062, .06), (.045, .12), (.05, .13), (.038, .13)], .05, -1.10, t, "#7F9DB4", n=10)
    R.flowers(a, .05, -1.10, t + .10, 9, .09, .20, ("#C94B4B", "#F3E3DE", "#E88C8C"), .034)
    rose_lamp(a, .08, .72, t + .34, .19, .15, .34, 3.0)


def key_wall(a, W=1.7):
    """钥匙格：木牌挂红绳。背靠 y=0。"""
    a.B(-W / 2, W / 2, -.10, 0, 1.45, 2.27, "#6E4A33", b=.010)
    for i in range(7):
        for j in range(3):
            x, z = -W / 2 + .12 + i * (W - .24) / 6, 2.15 - j * .26
            a.b(x - .10, x + .10, -.105, -.098, z - .20, z + .04, "#4A3226", skip="k", wear=0)
            a.orb(x, -.110, z, .009, col=BRASS, mat="metal", n=5, m=3)
            if (i * 5 + j * 3) % 7:
                a.b(x - .032, x + .032, -.124, -.110, z - .155, z - .035, "#D9B482", wear=.4)
                a.b(x - .018, x + .018, -.1255, -.124, z - .135, z - .055, "#2E2723", "paint", "klrtb", 0)
                a.b(x - .005, x + .005, -.118, -.112, z - .035, z, "#B5432F", "cloth", "k", 0)


def zabu_ring(a, x, y, d, z=FL + .004):
    for k, c in enumerate(("cl_kasuri", "yk_nami", "cl_kara", "cl_flower")):
        t = k * pi / 2
        Y.zabu(a, x + d * sin(t), y - d * cos(t), z, t + pi, c, .60)


def irori(a, x, y, z=FL):
    item(a, R.Irori, x, y, z, 0, True, name="囲炉裏", top=.62)
    a.tube([(x, y, z + 2.3), (x, y, CE)], .030, "#8A6A44", "wood", 8)
    for k in range(5):                                                                       # 炉灰里插着的烤鱼
        skewer(a, x, y, z + .07, .5 + k * 1.2, .32, .32)
    a.mark("steam", (x, y, z + .75), size=.5)
    a.mark("lantern", (x, y, z + .5), reach=3.4)


def skewer(a, x, y, z, t, rx, ry, col="#C08E50"):
    c, s = cos(t), sin(t)
    q = A3(x + rx * c, y + ry * s, z)
    a.tube([q, q + A3(-.10 * c, -.10 * s, .34)], .004, "#D9B482", "wood", 4)
    a.tube([q + A3(-.022 * c, -.022 * s, .10), q + A3(-.045 * c, -.045 * s, .16), q + A3(-.065 * c, -.065 * s, .23), q + A3(-.085 * c, -.085 * s, .30)], [.010, .026, .022, .008], col, "paint", 6)


def low_table(a):
    a.turn([(.46, .40), (.48, .41), (.48, .435), (.46, .445), (.001, .445)], 0, 0, 0, AME, "wood", 22)
    for k in range(4):
        t = k * pi / 2 + .78
        a.tube([(.10 * cos(t), .10 * sin(t), .40), (.30 * cos(t), .30 * sin(t), .22), (.34 * cos(t), .34 * sin(t), .0)], [.03, .024, .018], AME, "wood", 7)
    Y.tray_tea(a, -.10, .08, .445, .85, 2, "#4F6A5E")
    a.top("news", .08, .34, -.26, .02, .450)


def rug(a, x0, x1, y0, y1, z):
    a.top("persian", x0, x1, y0, y1, z + .006, occ=.4)


def room_A(a):
    W, D = SIZE["A"]
    x0, x1 = -W / 2, W / 2
    E = dict(F=.26, B=.14, L=.14, R=.14)
    gd = (-2.95, .45)
    F2, H2 = 3.45, 6.10                                                                     # 二楼地面、二楼天花
    vx0, vx1, vy0 = -2.95, 2.55, 5.45                                                        # 楼梯间：通高到二楼
    for q in ((x0, gd[0], .24, 2.72), (gd[1], x1, .24, 2.72), (x0, x1, 2.72, D)):
        Y.floor(a, "PlankOld", *q, FL, col="#F0DCC4")
        Y.walk("floor", Y.rect(*q, FL))
    doma(a, gd[0], gd[1], .24, 2.72)
    dr = [(DOORS["A"][0], DOORS["A"][1], DO, 2.62)]
    Y.walls(a, "Juraku", x0, x1, 0, D, DO, CE, holes=dict(F=dr), e=E, sides="FL", col="#FFF6E8")
    Y.walls(a, "Juraku", x0, vx0, 0, D, FL, CE, e=E, sides="B", col="#FFF6E8")
    Y.walls(a, "Juraku", vx1, x1, vy0, D, FL, CE, e=E, sides="RB", col="#FFF6E8")
    Y.finish(a, x0, x1, 0, D, e=E, sides="L", col=DARK2)
    Y.finish(a, vx1, x1, vy0, D, e=E, sides="RB", col=DARK2)
    windows_in(a, W, 6, (0, 2, 5), .98, 2.60)
    for q in ((x0, vx0, .1, D), (vx0, vx1, .1, vy0), (vx1, x1, .1, D)):
        Y.ceiling(a, "CeilWood", *q, CE)
    beams(a, x0, x1, (2.72, vy0), h=.30, w=.22)
    beams(a, x0, vx0, (7.9,))
    beams_y(a, .2, D, (vx0,), h=.26)
    for x, y in ((gd[0], 2.72), (gd[1], 2.72), (vx0, vy0), (2.62, vy0)):
        a.B(x - .10, x + .10, y - .10, y + .10, DO if y < 3 else FL, CE, DARK, b=.02, wear=.7)
        block(x - .10, x + .10, y - .10, y + .10, 0, CE)
    for x in gd:
        koshi_wall(a, x, .30, 1.98, DO, 2.72, half=.95)
    item(a, R.ShoeCabinet, gd[0] + .07, 1.10, DO, pi / 2)
    item(a, R.UmbrellaStand, gd[1] - .09, 1.62, DO, -pi / 2)
    shoes(a, -1.9, 1.75)
    shoes(a, -.45, 1.62, "#A9764A", yaw=.2)
    Y.lamp_box(a, -1.25, 1.35, 2.42, .70, .30, .50, 5.0, d=.70)
    # 帐场：进门左手
    item(a, desk, -4.15, 3.92, FL, pi, name="帐场")
    on_wall(a, "L", x0 + .14, 3.9, key_wall, FL - .1)
    on_wall(a, "L", x0 + .14, 2.35, R.CalendarWall, 2.2)
    item(a, tall_clock, x0 + .15, 5.62, FL, pi / 2)
    item(a, R.PhoneBlack, x0 + .15, 1.35, FL, pi / 2)
    on_wall(a, "F", .26, -6.3, lambda a: mural_frame(a, "sepia", -.36, .36, 1.75, 2.25, -.01))
    a.mark("guest", (-5.05, 3.95, FL), pi / 2, pose="idle", role="okami")
    # 地炉一角：榻榻米台
    a.B(x0 + .14, -3.15, 6.55, D - .14, FL - .02, FL + .10, "#6E4E3A", b=.014)
    Y.floor(a, "Tatami", x0 + .22, -3.23, 6.63, D - .14, FL + .104, step=1.0)
    Y.walk("tatami", Y.rect(x0 + .14, -3.15, 6.55, D - .14, FL + .105))
    irori(a, -5.35, 8.35, FL + .10)
    zabu_ring(a, -5.35, 8.35, 1.02, z=FL + .108)
    item(a, R.MizuyaTansu, x0 + .15, 8.35, FL + .10, pi / 2)

    def scroll(a):
        a.front("kakejiku", -.26, .26, 1.0, 2.35, -.012)
        for z in (.99, 2.36):
            a.tube([(-.32, -.014, z), (.32, -.014, z)], .015, DARK2, "wood", 6)
    on_wall(a, "B", D - .14, -5.4, scroll, FL)
    item(a, lambda a: Y.ikebana(a, 0, 0, .0, .72, "#8A3F38"), -4.15, D - .42, FL + .10, 0, name="插花")
    item(a, hibachi, -3.62, 7.05, FL + .10)
    # 大楼梯：正对门，红毯铺到平台；平台后面一整面彩窗
    n1, rs, rn = 8, .17, .335
    fx0, fx1, fy = -2.20, -.30, 5.72
    zl, ly = FL + n1 * rs, fy + n1 * rn
    flight(a, fx0, fx1, fy, FL, rs, rn, n1)
    for x in (fx0 + .06, fx1 - .06):
        newel(a, x, fy - .10, FL)
        block(x - .09, x + .09, fy - .19, fy, 0, FL + 1.4)
    for x, s in ((fx0, 1), (fx1, -1)):                                                         # 梯段侧帮：一格格箱阶
        for i in range(n1):
            p, z = fy + i * rn, FL + (i + 1) * rs
            a.b(x - .010, x + .010, p, p + rn, FL, z - .04, K.srgb(AME) * .80, skip="tb", wear=.3)
            if i > 1:
                a.b(*sorted((x - s * .010, x - s * .022)), p + .03, p + rn - .03, FL + .06, z - .10, K.srgb(AME) * .98, wear=.5)
                a.orb(x - s * .028, p + rn / 2, FL + .20, .014, col=BRASS, mat="metal", n=6, m=4)
    a.B(vx0 + .02, fx1 + .02, ly, D - .14, zl - .06, zl, AME, b=.014)                           # 平台
    Y.walk("landing", Y.rect(vx0, fx1 + .03, ly - .02, D - .10, zl))
    a.b(vx0 + .02, fx0, ly, ly + .03, FL, zl - .06, K.srgb(AME) * .80, wear=.2)
    Y.col(vx0, fx1 + .02, ly, D, zl - 1.15, zl)
    rug(a, -2.5, -.5, ly + .22, D - .30, zl)
    with a.at((vx0 + .06, ly + .03, 0)):
        balusters(a, 0, fx0 - vx0 - .02, zl, 4)
    Y.col(vx0, fx0 + .1, ly - .02, ly + .08, zl, zl + .95)
    n2, rn2 = 9, .315
    flight(a, D - 1.42, D - .14, fx1 + .02, zl, (F2 - zl) / n2, rn2, n2, "x", (1, 0))
    newel(a, fx1 - .06, D - 1.36, zl, 1.05, False)
    a.b(fx1, vx1 + .10, D - 1.44, D - 1.41, FL, zl, K.srgb(AME) * .80, wear=.2)                  # 第二段下面：抽屉柜
    for i in range(n2):
        p, z = fx1 + .02 + i * rn2, zl + (i + 1) * (F2 - zl) / n2
        a.b(p, p + rn2, D - 1.44, D - 1.41, zl - .01, z - .04, K.srgb(AME) * .80, skip="tb", wear=.2)
    for i in range(4):
        for j in range(3):
            R.drawer(a, fx1 + .10 + i * .68, fx1 + .74 + i * .68, FL + .08 + j * .42, FL + .46 + j * .42, D - 1.44, K.srgb(AME) * .98)
    block(fx1 + .05, vx1 + .10, D - 1.45, D - .1, zl - 1.18, zl - .02, "箱阶")
    a.b(vx1 + .02, vx1 + .10, D - 1.44, D - .14, FL, F2 - .02, "#EAD9BA", "plaster", "lkb", 0)
    # 楼梯间的墙、彩窗、高处的灯
    Y.walls(a, "Plaster", vx0, vx1, vy0, D, CE, H2, e=dict(F=.06, L=.06), sides="FL", col="#F8EEDC")
    Y.walls(a, "Plaster", vx0, vx1 + .02, vy0, D, FL, H2, e=dict(B=.14), sides="B", col="#F8EEDC")
    a.b(vx0 - .06, vx0 + .06, 6.60, D - .1, FL, CE, "#EFE2C8", "plaster", "tb", 0)                  # 地炉和楼梯之间
    a.B(vx0 - .08, vx0 + .08, 6.52, 6.64, FL, CE, DARK, b=.014)
    Y.col(vx0 - .07, vx0 + .07, 6.55, D, 0, H2)
    Y.col(vx0 - .07, vx0 + .07, vy0, D, CE, H2)
    Y.ceiling(a, "CeilWood", vx0, vx1, vy0, D, H2)
    for s, c, u0, u1 in (("L", vx0 + .06, vy0, D), ("F", vy0 + .06, vx0, vx1), ("B", D - .14, vx0, vx1)):
        for z in (CE - .06, H2 - .12):
            Y.strip(a, s, c, u0, u1, z, z + .12, .05, DARK, [(-2.6, vx1)] if s == "B" and z < 4 else ())
        for u in np.linspace(u0 + .1, u1 - .1, 4):
            if s != "B" or not -2.7 < u < .1:
                Y.strip(a, s, c, u - .06, u + .06, CE, H2, .04, DARK)
    beams(a, vx0, vx1, (6.9, 8.6), z=H2, h=.26)

    def big(a):
        w, h0, h1 = 1.95, zl + .62, 5.35
        a.front("stain_crane", -w / 2, w / 2, h0, h1, -.02, mat="lit", occ=.1)
        R.frame(a, -w / 2 - .07, w / 2 + .07, h0 - .07, h1 + .07, -.015, .10, .07, AME)
        a.B(-w / 2 - .20, w / 2 + .20, -.17, 0, h0 - .13, h0 - .06, AME, b=.014)
        for q in np.linspace(-w / 2, w / 2, 4)[1:-1]:
            a.b(q - .012, q + .012, -.035, -.02, h0, h1, "#4A3A2E", skip="tbk")
    on_wall(a, "B", D - .14, -1.45, big)
    tulips(a, -.9, 7.4, 4.75, 7, .62, 5.5, zt=H2 - .02)
    a.mark("lantern", (-1.3, 8.2, 3.0), reach=4.6)
    # 大正客厅：进门右手
    Y.walls(a, "Juraku", 2.6, x1, .1, vy0, FL, CE, e=E, sides="R")
    papered(a, "R", x1 - .14, .26, vy0 - .06, FL + .9, CE - .06)
    wainscot(a, "R", x1 - .14, .26, vy0 - .06, FL)
    partition(a, True, vy0, 2.72, x1 - .14, [(3.5, 5.1, 2.62)], ("Juraku", "Plaster"), cols=("#FFF6E8", "#F3E7D0"))
    Y.ranma(a, True, vy0, 3.5, 5.1, 2.76, 3.16)
    rug(a, 2.35, 6.15, 1.0, 3.9, FL)
    item(a, lambda a: sofa(a, 1.9), 4.2, 4.42, FL, 0, name="沙发")
    item(a, lambda a: sofa(a, .92, "velvet_g"), 2.05, 2.45, FL, pi / 2, name="单人沙发")
    item(a, lambda a: sofa(a, .92, "velvet_g"), 6.45, 2.65, FL, -pi / 2, name="单人沙发2")
    item(a, low_table, 4.25, 2.35, FL, .2, name="茶几")
    item(a, gramophone, x1 - .16, 4.55, FL, -pi / 2)
    item(a, R.BookShelf, x1 - .16, 1.15, FL, -pi / 2)
    item(a, R.PlantBig, 1.02, 4.72, FL, 0, s=.8)
    rose_lamp(a, 4.25, 2.4, 2.18, .40, .30, None, 4.4)
    a.mark("guest", (4.62, 3.96, FL + .44), 0, pose="sit")
    # 楼梯右侧、二楼底下：浴衣和小卖
    item(a, lambda a: yukata_rack(a, 3.0), 5.7, D - .62, FL, 0, name="浴衣架")
    item(a, R.Chadansu, x1 - .16, 7.0, FL, -pi / 2)
    item(a, R.BenchLong, 3.05, 7.2, FL, pi / 2)
    Y.lamp_round(a, 5.0, 7.6, 2.55, .24, .40, 4.6)
    a.mark("yukata", (5.2, 9.0, FL + .9), 0)
    a.mark("guest", (3.9, 8.7, FL), .5, pose="idle")
    on_wall(a, "R", x1 - .14, 8.5, lambda a: (poster(a, "post_yu", -.42, 1.15), poster(a, "post_hanabi", .22, 1.15)), FL)
    # —— 二楼谈话室 ——
    ux0, ux1 = vx1, x1
    Y.floor(a, "PlankOld", ux0, ux1, .24, D, F2, col="#EBD2B4")
    Y.walk("floor2", Y.rect(ux0 - .02, ux1, .1, D, F2))
    Y.walls(a, "Plaster", ux0, ux1, 0, D, F2, H2, e=E, sides="FBR", col="#F6EBD6")
    Y.finish(a, ux0, ux1, 0, D, e=E, z0=F2, z1=H2, rail_=0, sides="FBR")
    Y.ceiling(a, "CeilWood", ux0, ux1, 0, D, H2)
    Y.walls(a, "Plaster", ux0, ux0 + 1, .1, vy0 + .06, F2, H2, e=dict(L=.06), sides="L", col="#F6EBD6")
    Y.col(ux0 - .08, ux0 + .06, 0, vy0 + .06, CE, H2)
    a.b(ux0 - .02, ux0 + .06, vy0 - .02, D - 1.44, CE, F2, "#6E4E3A", skip="r")
    a.B(ux0 - .11, ux0 + .11, vy0 - .06, vy0 + .13, CE, H2, DARK, b=.016)                             # 楼梯口的角柱，把两道墙的接缝盖住
    block(ux0 - .11, ux0 + .11, vy0 - .06, vy0 + .13, F2, H2)
    wainscot(a, "R", x1 - .14, .26, D - .14, F2, .85)
    beams(a, ux0, ux1, (2.9, 5.45, 8.0), z=H2, h=.26)
    for i in range(2):
        q = ux0 + .35 + i * 2.35
        Y.inner_window(a, "F", .26, q, q + 2.10, F2 + .45, 5.75, 6, 4, ("lit_a", "lit_b")[i % 2])
        a.b(q - .10, q + 2.20, .26, .38, F2 + .39, F2 + .45, AME, wear=.5)
    with a.at((ux0 + .05, vy0 + .1, 0), pi / 2):                                                # 围着楼梯口的栏杆
        balusters(a, 0, D - 1.50 - vy0, F2, 19)
    Y.col(ux0 - .02, ux0 + .12, vy0, D - 1.44, F2 - .1, F2 + .95)
    newel(a, ux0 + .06, D - 1.44, F2, 1.0, True)
    rug(a, 3.4, 6.9, 1.1, 3.7, F2)
    item(a, lambda a: sofa(a, 1.8, "velvet_g"), 5.0, 3.95, F2, 0, name="二楼沙发")
    item(a, low_table, 5.0, 2.25, F2, .7, name="二楼茶几")
    for q, yw in ((3.55, pi / 2), (6.60, -pi / 2)):
        item(a, lambda a: Y.rattan(a, 0, 0, 0, 0), q, 2.2, F2, yw, name="藤椅%.1f" % q)
    item(a, R.PianoUp, x1 - .16, 6.6, F2, -pi / 2)
    item(a, R.BookShelf, 4.2, D - .15, F2, 0, name="书架1")
    item(a, R.BookShelf, 5.5, D - .15, F2, 0, name="书架2")
    item(a, gramophone, 6.75, D - .15, F2, 0, name="二楼留声机")
    item(a, lambda a: cafe_set(a, 3, .38), 4.35, 6.9, F2, 0, name="二楼圆桌", pad=-.10)
    tulips(a, 5.0, 2.5, 5.15, 5, .46, 5.0, zt=H2 - .02)
    Y.lamp_round(a, 4.4, 7.1, 5.35, .26, .40, 4.6, mark=False)
    a.mark("lantern", (4.4, 7.1, F2 + 1.4), reach=4.2)
    on_wall(a, "R", x1 - .14, 4.6, lambda a: (mural_frame(a, "sepia", -.95, -.15, 1.35, 1.91, -.01), mural_frame(a, "fuji_dusk", .10, 1.0, 1.32, 1.92, -.01)), F2)
    a.mark("guest", (4.6, 3.49, F2 + .44), 0, pose="sit")
    lid((x0, vx0, 0, D, CE + .12), (vx0, vx1, 0, vy0, CE + .12), (vx0, x1, 0, D, H2 + .12))


# ============================================================================ B 囲炉裏食事処
def long_hearth(a, cx, cy, L=4.4, wd=1.75):
    """长炉：四米多长的厚木台，中间一槽灰，插着一圈圈鱼串，吊着铁壶和锅。"""
    a.B(cx - L / 2, cx + L / 2, cy - wd / 2, cy + wd / 2, FL, FL + .06, "#4A3226", b=.012)
    for q in ((cx - L / 2, cx + L / 2, cy - wd / 2, cy - .36), (cx - L / 2, cx + L / 2, cy + .36, cy + wd / 2), (cx - L / 2, cx - L / 2 + .46, cy - .36, cy + .36), (cx + L / 2 - .46, cx + L / 2, cy - .36, cy + .36)):
        a.B(*q, FL + .24, FL + .31, K.srgb("#8E5C38") * a.rng.uniform(.94, 1.06), b=.018, wear=.9)
    for q in ((cx - L / 2 + .10, cx + L / 2 - .10, cy - wd / 2 + .22, cy - wd / 2 + .27), (cx - L / 2 + .10, cx + L / 2 - .10, cy + wd / 2 - .27, cy + wd / 2 - .22)):
        a.b(*q, FL + .05, FL + .25, "#5E4030", wear=.3)
    X_ = (cx - L / 2 + .46, cx + L / 2 - .46)
    for q in ((X_[0], X_[1], cy - .36, cy - .33), (X_[0], X_[1], cy + .33, cy + .36), (X_[0], X_[0] + .03, cy - .36, cy + .36), (X_[1] - .03, X_[1], cy - .36, cy + .36)):
        a.b(*q, FL + .10, FL + .30, "#3A302A", "paint", "b")
    a.sheet(lambda s, t: np.stack([X_[0] + (X_[1] - X_[0]) * s, cy - .34 + .68 * t, FL + .20 + .018 * np.sin(s * 23) * np.sin(t * 7)], 1), 12, 4, "ember", (4, 1), occ=.3)
    for u in (-1.05, 0, 1.05):
        x = cx + u
        for i in range(7):
            t = i * TAU / 7
            a.orb(x + .07 * cos(t), cy + .07 * sin(t), FL + .23, .032, .026, .022, "#F2803C" if i % 2 else "#3A3230", "lamp" if i % 2 else "paint", 6, 4)
        for k in range(8):
            skewer(a, x, cy, FL + .20, k * TAU / 8 + .2, .25, .22, ["#C08E50", "#B5803F"][k % 2])
        a.mark("steam", (x, cy, FL + .5), size=.45)
    for u in (-.52, .52):                                                                    # 两根自在钩
        x = cx + u
        a.tube([(x, cy, CE - .1), (x, cy, FL + 1.15)], .028, "#8A6A44", "wood", 8)
        a.tube([(x, cy, FL + 1.2), (x, cy, FL + .75), (x + .035, cy, FL + .69), (x, cy, FL + .66)], .008, R.IRON, "metal", 5)
        if u < 0:
            R.kettle(a, x, cy, FL + .40, 1.15, "#4B4643", handle="#4B4643")
        else:
            a.turn([(.05, 0), (.17, .04), (.20, .13), (.19, .15), (.17, .13), (.14, .05), (.001, .04)], x, cy, FL + .36, "#3E3A38", "metal", 14)
            a.turn([(.165, .115), (.001, .125)], x, cy, FL + .36, "#D9A45E", "paint", 14)
            a.tube([(x + .19 * cos(t), cy, FL + .49 + .19 * sin(t)) for t in np.linspace(0, pi, 9)], .007, R.IRON, "metal", 5)
    block(cx - L / 2, cx + L / 2, cy - wd / 2, cy + wd / 2, 0, FL + .62, "长炉")
    cl = ("cl_kasuri", "yk_nami", "cl_kara", "cl_flower")
    for i in range(4):
        for s in SIDES:
            x = cx - L / 2 + .55 + i * 1.10
            Y.zabu(a, x, cy + s * (wd / 2 + .36), FL + .003, 0 if s > 0 else pi, cl[(i + (s > 0)) % 4], .58)
            z, y = FL + .31, cy + s * .60
            if (i + (s > 0)) % 4 != 3:
                R.dish(a, x - .14, y, z, .085, ["#6F8FA8", "#E9ECE6"][i % 2], .8)
                a.tube([(x - .21, y, z + .022), (x - .14, y, z + .034), (x - .07, y, z + .024)], [.006, .020, .008], "#B5803F", "paint", 6)
                R.bowl(a, x + .10, y + .02, z, .055, .05, "#8E3A2E", "#C98F4E", .0)
                R.cup(a, x + .22, y - .04, z, .032, .055, "#A9B8A0")


def room_B(a):
    W, D = SIZE["B"]
    x0, x1 = -W / 2, W / 2
    E = dict(F=.26, B=.14, L=.14, R=.14)
    gd = (-.30, 3.10)
    for q in ((x0, gd[0], .24, 2.5), (gd[1], x1, .24, 2.5), (x0, x1, 2.5, D)):
        Y.floor(a, "PlankOld", *q, FL, col="#D9BE9E")
        Y.walk("floor", Y.rect(*q, FL))
    doma(a, gd[0], gd[1], .24, 2.5, col="#7E7F7A")
    Y.walls(a, "Juraku", x0, x1, 0, D, DO, CE, holes=dict(F=[(*DOORS["B"], DO, 2.62)]), e=E, col="#F3DFBE")
    Y.finish(a, x0, x1, 0, D, e=E, col=DARK, sides="LRB")
    windows_in(a, W, 4, (2,), .98, 2.60)
    Y.ceiling(a, "BoardWall", x0, x1, 0, D, CE, col="#6E4E3A")
    beams(a, x0, x1, (2.5, 5.1, 7.7), h=.36, w=.28, col="#33251F")
    beams_y(a, .2, D, (-2.9, 0, 2.9), z=CE - .10, h=.22, w=.18, col="#3B2B24")
    for x in gd:
        item(a, R.Daikoku, x, 2.62, FL, 0, name="柱%.1f" % x)
        koshi_wall(a, x, .30, 2.18, DO, 2.7, half=.95, col=DARK)
    item(a, R.UmbrellaStand, gd[1] - .09, 1.2, DO, -pi / 2)
    shoes(a, 1.0, 1.5, "#A9764A")
    Y.lamp_box(a, 1.4, 1.3, 2.42, .62, .28, .5, 5.0)
    cx, cy = -1.95, 5.25
    long_hearth(a, cx, cy)
    a.mark("lantern", (cx - 1, cy, FL + .7), reach=3.8)
    a.mark("lantern", (cx + 1, cy, FL + .7), reach=3.8)
    for x, y, yw in ((cx - 1.65, cy + 1.235, 0), (cx - .55, cy + 1.235, 0), (cx + 1.65, cy - 1.235, pi)):
        a.mark("guest", (x, y, FL + .066), yw, pose="sit")
    # 里头是开着的厨房：吧台、酒架、灶
    item(a, R.CounterBar, -3.2, 8.35, FL, 0, name="吧台")
    item(a, lambda a: sake_shelf(a, 2.9, 2.15), -3.6, D - .15, FL, 0, name="酒架")
    item(a, R.Kamado, -1.25, D - .15, FL, 0)
    item(a, R.MizuyaTansu, .35, D - .15, FL, 0)
    item(a, R.WaterJar, x0 + .55, 8.6, FL, 0)
    a.mark("guest", (-2.6, 9.25, FL), 0, pose="work", role="cook")
    a.mark("lantern", (-2.4, 8.8, 1.9), reach=3.6)
    on_wall(a, "L", x0 + .14, 5.3, R.MenuWall, 2.75)
    on_wall(a, "L", x0 + .14, 7.0, R.StrawSet, 2.7)
    cl = ("cl_kasuri", "yk_nami", "cl_kara", "cl_flower")
    item(a, R.ChabuDai, -3.0, 1.45, FL, 0, name="窗边矮桌")                                       # 临街窗下一桌
    for s in SIDES:
        Y.zabu(a, -3.0 + s * .92, 1.45, FL + .003, -s * pi / 2, cl[s % 4], .56)
    # 右后：小上间两张矮桌
    a.B(2.55, x1 - .14, 5.2, D - .14, FL - .02, FL + .16, "#6E4E3A", b=.014)
    Y.floor(a, "Tatami", 2.63, x1 - .14, 5.28, D - .14, FL + .164, step=1.0)
    Y.walk("koagari", Y.rect(2.55, x1 - .14, 5.2, D - .14, FL + .165))
    for y in (6.65, 9.0):
        item(a, R.ChabuDai, 4.15, y, FL + .165, 0, name="矮桌%.1f" % y)
        for s in SIDES:
            Y.zabu(a, 4.15 + s * .92, y, FL + .168, -s * pi / 2, cl[int(y) % 4], .56)
    a.b(3.2, x1 - .3, 7.80, 7.83, FL + .17, FL + 1.35, "#C9A06E", wear=.3)
    for bk, y in ((False, 7.795), (True, 7.835)):
        Y.lit(a, "lit_e", 3.25, x1 - .35, FL + .45, FL + 1.30, y, back=bk)
    block(3.2, x1 - .3, 7.77, 7.86, 0, FL + 1.35, "衝立")
    on_wall(a, "R", x1 - .14, 6.6, R.ArtFuji, 2.55)
    for x, y in ((-3.6, 5.25), (-.4, 5.25), (4.15, 7.0), (-3.0, 1.5)):
        Y.lamp_round(a, x, y, 2.45, .26, .30, 4.4, mark=x > 3 or y < 2)
    item(a, R.CrateStack, 5.0, .75, FL, 0)
    item(a, R.StoveKero, 4.55, 3.7, FL, 0)
    lid((x0, x1, 0, D, CE + .12))


# ============================================================================ C 客房和家族风呂
def tea_table(a):
    a.turn([(.18, 0), (.19, .02), (.035, .04), (.030, .50), (.30, .52), (.30, .55), (.001, .55)], 0, 0, 0, "#8A5C3C", "wood", 16, smooth=False)
    Y.tray_tea(a, 0, 0, .55, .85, 2, "#4F6A5E")


def vanity(a):
    """洗面台：木台、两只瓷盆、一面长镜。背靠 y=0。"""
    a.B(-.70, .70, -.42, 0, .70, .76, "#D9B482", b=.012)
    a.B(-.66, .66, -.38, 0, 0, .70, "#C99F6C", b=.012)
    for s in SIDES:
        a.turn([(.06, 0), (.16, .05), (.17, .06), (.15, .055), (.02, .015)], s * .33, -.21, .76, "#E9ECE6", "paint", 14)
        a.tube([(s * .33, -.02, .92), (s * .33, -.14, .92), (s * .33, -.15, .87)], .012, BRASS, "metal", 6)
    a.b(-.62, .62, -.012, 0, .98, 1.62, "#CFE0E2", "metal", "k", 0, 0)
    R.frame(a, -.65, .65, .95, 1.65, -.012, .035, .03, "#8A6242")


def room_C(a):
    W, D = SIZE["C"]
    x0, x1 = -W / 2, W / 2
    E = dict(F=.26, B=.14, L=.14, R=.14)
    hl, hr = -1.95, 1.95                                                                     # 中廊
    Y.floor(a, "PlankOld", hl, hr, 2.4, D, FL, col="#F0DCC4")
    Y.walk("floor", Y.rect(hl, hr, 2.4, D, FL))
    doma(a, hl, hr, .24, 2.4)
    Y.walls(a, "Juraku", hl, hr, 0, D, DO, CE, holes=dict(F=[(*DOORS["C"], DO, 2.62)]), e=E, sides="FB", col="#FFF3DE")
    Y.ceiling(a, "CeilWood", hl, hr, 0, D)
    beams(a, hl, hr, (2.4, 4.9, 7.4), h=.22)
    windows_in(a, W, 7, (2, 3, 4, 5, 6), .98, 2.60)
    partition(a, False, hl, .24, D - .14, [(4.6, 6.4, 2.50)], z0=DO)
    partition(a, False, hr, .24, D - .14, [(3.3, 4.5, 2.50)], ("BoardWall", "Juraku"), z0=DO, cols=("#E3C79C", "#FFFFFF"))
    item(a, R.ShoeCabinet, hr - .08, 1.05, DO, -pi / 2)
    item(a, R.UmbrellaStand, hl + .09, 1.4, DO, pi / 2)
    shoes(a, -.6, 1.45)
    shoes(a, .5, 1.5, "#8E3A34")
    Y.lamp_box(a, 0, 1.3, 2.42, .70, .30, .5, 5.0, d=.70)
    for y in (4.9, 7.6):
        Y.lamp_box(a, 0, y, 2.55, .44, .24, .46, 4.0)
    for y in (3.2, 7.2):
        item(a, lambda a: Y.foot_lamp(a, 0, 0, 0, .20, .36), hl + .24, y, FL, 0, name="脚灯%.0f" % y)
    with a.at((0, D - .18, FL)):                                                              # 廊子尽头：一架金屏风、一瓶花
        Y.byobu(a, 5, .66, 1.70, "byobu")
    block(hl + .1, hr - .1, D - .55, D - .1, 0, FL + 1.7, "屏风")
    a.B(-.55, .55, 8.55, 8.95, FL, FL + .32, LACQ, b=.014)
    item(a, lambda a: Y.ikebana(a, 0, 0, .32, 1.05), 0, 8.75, FL, 0, name="插花")
    # —— 左：客房：十二叠、床之间、铺好的被褥、临街的广缘 ——
    rx0, rx1, ye = x0, hl, 2.05
    Y.floor(a, "Plank", rx0, rx1, .24, ye, FL, col="#E9CFAE")
    Y.floor(a, "Tatami", rx0, rx1, ye, D, FL, step=1.0)
    Y.walk("floor", Y.rect(rx0, rx1, .24, D, FL))
    Y.walls(a, "Juraku", rx0, rx1, 0, D, FL, CE, e=E, sides="FLB")
    Y.finish(a, rx0, rx1, 0, D, e=E, base=.05, sides="FLB")
    Y.ceiling(a, "CeilWood", rx0, rx1, 0, D)
    way2(a, True, ye, rx0 + .20, rx1 - .12, 2.50)
    Y.ranma(a, True, ye, rx0 + .20, rx1 - .12, 2.64, 3.16)
    for u, y in ((rx0 + .72, ye + .03), (rx0 + .80, ye - .03), (rx1 - .64, ye + .03), (rx1 - .72, ye - .03)):
        with a.at((u, y, FL + .01)):
            Y.shoji_door(a, .92, 1.94)
    block(rx0 + .1, rx0 + 1.28, ye - .08, ye + .08, 0, CE, "障子左")
    block(rx1 - 1.20, rx1, ye - .08, ye + .08, 0, CE, "障子右")
    for x, yw in ((-6.35, .5), (-4.35, -.5)):
        item(a, lambda a: Y.rattan(a, 0, 0, 0, 0), x, 1.28, FL, yw + pi, name="藤椅%.1f" % x)
    item(a, tea_table, -5.35, 1.15, FL, 0, name="茶桌")
    item(a, R.Tokonoma, -7.0, D - .16, FL, 0)
    a.b(rx0 + .14, -7.92, D - .76, D - .14, FL, CE, "#D9C9A6", "plaster", "tb", 0)
    a.b(-7.92, -6.08, D - .76, D - .72, 2.74, CE, "#E3D3B0", "plaster", "tb", 0)
    for i in range(4):                                                                       # 押入的襖
        u = -6.06 + i * 1.0
        a.front("fusuma_ume", u, u + 1.0, FL + .02, 2.50, D - .74 - .02 * (i % 2), (i / 4, 0, i / 4 + .25, 1), occ=.4)
        R.frame(a, u, u + 1.0, FL + .015, 2.505, D - .75 - .02 * (i % 2), .034, .03, LACQ)
        a.turn([(.036, 0), (.036, .006), (.02, .008), (.001, .004)], u + (.86 if i % 2 == 0 else .14), D - .765 - .02 * (i % 2), 1.35, "#4A3A2E", "metal", 12, rot=(pi / 2, 0, 0))
    a.b(-6.08, rx1 - .06, D - .74, D - .70, 2.60, CE, "#E3D3B0", "plaster", "tb", 0)
    a.B(-7.95, rx1 - .06, D - .78, D - .70, 2.50, 2.61, DARK2, b=.008)
    block(rx0, rx1, D - .74, D, 0, CE)
    item(a, R.Zataku, -6.6, 4.0, FL, 0)
    for s in SIDES:
        Y.zabu(a, -6.6 + s * .90, 4.0, FL + .002, -s * pi / 2, "cl_kasuri", .56, back=True)
    k0 = len(a.V)
    for x in (-4.75, -3.45):
        with a.at((x, 6.95, FL + .004)):
            R.FutonLaid(a)
    Y.drape("futon", a, k0, -5.40, -2.80, 5.90, 8.0, 24, 22)
    item(a, R.Andon, -5.65, 7.75, FL, 0)
    item(a, R.Tansu, rx0 + .16, 6.3, FL, pi / 2)
    on_wall(a, "L", rx0 + .14, 3.4, lambda a: Y.yukata(a, 0, 0, 2.30, "yk_nami", 0, "#8E3A34", .92))
    Y.lamp_box(a, -5.4, 5.0, 2.52, .74, .28, .42, 5.0)
    Y.lamp_round(a, -5.35, 1.15, 2.62, .20, .36, 3.6)
    a.mark("guest", (-6.35, 1.30, FL + .47), .5 + pi, pose="sit")
    # —— 右：脱衣处、家族风呂 ——
    bx0, bx1, yd = hr, x1, 5.1
    Y.floor(a, "Plank", bx0, bx1, .24, yd, FL, col="#E9CFAE")
    Y.walk("floor", Y.rect(bx0, bx1, .24, yd, FL))
    Y.walls(a, "BoardWall", bx0, bx1, 0, yd, FL, CE, e=dict(F=.26, R=.14), sides="FR", col="#E3C79C")
    for u in (2.1, 4.55):
        Y.inner_window(a, "F", .26, u, u + 2.1, .98, 2.60, 6, 4, "lit_a")
        a.b(u - .08, u + 2.18, .26, .36, .92, .98, "#C99F6C", wear=.4)
    Y.ceiling(a, "BoardWall", bx0, bx1, 0, D, CE, col="#E9C799")
    beams_y(a, .2, D, (3.6, 5.3, 7.0), h=.18, w=.15, col="#C99F6C")
    partition(a, True, yd, bx0, bx1 - .14, [(3.0, 4.5, 2.50)], ("Tile", "BoardWall"), cols=("#C9D8D2", "#E3C79C"))
    hang_noren(a, "noren_mw", 3.75, yd - .12, 2.44, 1.36, .84, 2)
    item(a, lockers, 6.8, yd - .08, FL, 0, name="脱衣架")
    item(a, R.BenchLong, 5.6, 1.9, FL, 0)
    item(a, vanity, x1 - .15, 2.6, FL, -pi / 2, name="洗面台")
    Y.lamp_round(a, 5.3, 2.6, 2.58, .24, .38, 4.6)
    hole = (4.7, x1 - .30, 6.5, D - .30)
    tile_floor(a, bx0, bx1 - .1, yd, D - .1, FL, .62, hole=hole)
    Y.walls(a, "Tile", bx0, bx1, yd, D, FL, 1.55, e=E, sides="BR", col="#C9D8D2")
    Y.walls(a, "BoardWall", bx0, bx1, yd, D, 1.55, CE, e=E, sides="BR", col="#F0D2A6")
    for s, c, u0, u1 in (("B", D - .14, bx0, bx1), ("R", x1 - .14, yd, D)):
        Y.strip(a, s, c, u0, u1, 1.53, 1.60, .04, "#C99F6C")
    tub(a, *hole, FL, "kazoku", "hinoki", spout=(x1 - .62, D - .62, -1, -.35))
    for q in ((hole[0], x1 - .12, hole[3], D - .12), (hole[1], x1 - .12, hole[2], hole[3])):
        a.B(*q, FL - .06, FL + .41, "#C99F6C", b=.008)
        Y.col(*q, 0, FL + .41)
    for x, y, yw in ((5.6, 6.88, pi), (6.9, 6.88, pi), (5.08, 8.1, pi / 2)):
        a.mark("soak", (x, y, FL - .02), yw, pool="kazoku")
    with a.at((bx0 + .075, 0, FL), pi / 2):
        wash(a, 6.3, 3, 1.05)
    block(bx0, bx0 + .30, 5.85, 8.85, 0, FL + 1.1, "洗身位")
    on_wall(a, "B", D - .14, 6.5, lambda a: mural_frame(a, "fuji_day", -1.25, 1.25, 1.12, 2.45, -.012, col="#C99F6C"), FL)
    a.mark("lantern", (6.5, 7.6, 2.0), reach=4.4)
    a.mark("lantern", (3.2, 7.2, 2.0), reach=3.6)
    for x, y in ((3.5, 7.4), (7.0, 5.8)):
        Y.lamp_box(a, x, y, 2.58, .36, .22, .42, 4.0, mark=False)
    lid((x0, x1, 0, D, CE + .12))


# ============================================================================ D 共同浴场
def bandai(a):
    """番台：高木台，招财猫、零钱盘、一摞毛巾。"""
    a.B(-.55, .55, -.36, .36, 0, 1.05, "#A8703F", b=.016)
    Y.koshi(a, True, -.38, -.52, .52, .12, .95, .09, .026, .03, "#8A5C3C")
    a.B(-.60, .60, -.42, .42, 1.05, 1.11, "#C08A52", b=.014)
    Y.cat(a, -.36, -.05, 1.11, 0, 1.1)
    a.B(-.02, .26, -.16, .08, 1.11, 1.13, "#5E3E2C", b=.004)
    for k in range(7):
        a.turn([(.013, 0), (.013, .003)], .03 + (k % 4) * .055, -.10 + (k // 4) * .07, 1.132, BRASS, "metal", 8)
    for k in range(4):
        a.puff(.34, .54, -.30, -.06, 1.11 + k * .035, 1.145 + k * .035, ["#F6F3EA", "#7F9DB4", "#F6F3EA", "#E8B8B0"][k], n=1)


def room_D(a):
    W, D = SIZE["D"]
    x0, x1 = -W / 2, W / 2
    E = dict(F=.26, B=.14, L=.14, R=.14)
    y1, y2, y3 = 2.35, 3.75, 5.35                                                              # 上框、门帘、浴室
    doma(a, x0, x1, .24, y1, col="#9A9C94")
    Y.floor(a, "Plank", x0, x1, y1, y3, FL, col="#E3C49A")
    Y.walk("floor", Y.rect(x0, x1, y1, y3, FL))
    Y.walls(a, "BoardWall", x0, x1, 0, y3, DO, CE, holes=dict(F=[(*DOORS["D"], DO, 2.62)]), e=E, sides="FLR", col="#E3C79C")
    windows_in(a, W, 3, (1,), .98, 2.60)
    Y.ceiling(a, "BoardWall", x0, x1, 0, y3, CE, col="#E3C08E")
    beams(a, x0, x1, (y1, y2), h=.24, col="#6B4B36")
    item(a, bandai, 2.75, 3.05, FL, -pi / 2, name="番台")
    a.mark("guest", (3.55, 3.05, FL), -pi / 2, pose="idle", role="okami")
    item(a, shoe_box, x0 + .16, 1.0, DO, pi / 2, name="鞋箱")
    item(a, R.FridgeShow, -3.55, y2 - .10, FL, 0)
    item(a, R.UmbrellaStand, x1 - .16, 1.1, DO, -pi / 2)
    shoes(a, -.7, 1.4)
    shoes(a, .3, 1.45, "#8E3A34")
    Y.lamp_box(a, 0, 1.25, 2.42, .60, .28, .5, 4.6)
    on_wall(a, "R", x1 - .14, 1.75, lambda a: poster(a, "post_hanabi", 0, 1.5, .46), DO)
    partition(a, True, y2, x0, x1, [(-1.75, 1.05, 2.45)], ("BoardWall", "BoardWall"), cols=("#E3C79C", "#E3C79C"))
    hang_noren(a, "noren_mw", -.35, y2 - .14, 2.40, 2.60, .84, 4)
    item(a, lockers, x0 + .16, 4.55, FL, pi / 2, s=.62, name="脱衣架")
    item(a, R.BenchLong, 2.9, 4.20, FL, 0, s=.95)
    Y.lamp_round(a, 0, 4.55, 2.62, .22, .34, 4.0)
    # 浴室：正面墙整幅钱汤画
    Y.ceiling(a, "BoardWall", x0, x1, y3, D, CE, col="#F0D2A6")
    for q0, q1 in ((x0 + .14, -1.1), (1.1, x1 - .14)):
        a.B(q0, q1, y3 - .055, y3 + .055, FL, FL + .85, "#D9B482", b=.012)
        Y.koshi(a, True, y3, q0, q1, FL + .85, 2.62, .14, .034, .06, "#C99F6C")
        a.B(q0, q1, y3 - .07, y3 + .07, FL + .83, FL + .90, "#D9B482", b=.010)
        block(q0, q1, y3 - .07, y3 + .07, 0, CE, "浴室隔断%.1f" % q0)
    a.B(x0 + .14, x1 - .14, y3 - .06, y3 + .06, 2.62, 2.76, "#C99F6C", b=.012)
    for x in (-1.1, 1.1):
        a.B(x - .06, x + .06, y3 - .08, y3 + .08, FL, CE, "#C99F6C", b=.012)
    hole = (-1.75, x1 - .32, 6.95, D - .32)
    tile_floor(a, x0 + .1, x1 - .1, y3, D - .1, FL, .46, "#8FA39C", hole, "#5E6E68")
    Y.walls(a, "TileBlue", x0, x1, y3, D, FL, 1.45, e=E, sides="LRB")
    Y.walls(a, "Plaster", x0, x1, y3, D, 1.45, CE, e=E, sides="LRB", col="#F2EDE0")
    for s, c, u0, u1 in (("B", D - .14, x0, x1), ("L", x0 + .14, y3, D), ("R", x1 - .14, y3, D)):
        Y.strip(a, s, c, u0, u1, 1.42, 1.50, .035, "#E9E6DE", mat="stone")
    on_wall(a, "B", D - .14, 0, lambda a: mural_frame(a, "mural", -3.95, 3.95, 1.0, 2.62, -.012, col="#C99F6C"), FL)
    tub(a, *hole, FL, "yu", "stone", w=.24, spout=(x1 - .85, D - .66, -1, -.15))
    for q in ((hole[0], x1 - .12, hole[3], D - .12), (hole[1], x1 - .12, hole[2], hole[3])):
        a.B(*q, FL - .06, FL + .415, "#7C8A84", "stone", b=.012)
        Y.col(*q, 0, FL + .415)
    r = a.rng
    for k in range(9):                                                                          # 池角码着天然石
        q = (x1 - .45 - (k % 3) * .42, D - .36 + r.uniform(-.06, .06), FL + .50 + (k // 5) * .22)
        a.put(K.stone(r, r.uniform(.40, .62), r.uniform(.32, .44), r.uniform(.30, .46), 3, .34, .08).turn(0, 0, r.uniform(0, 6)).move(*q), "rock", ["#8E9A94", "#7C8A84", "#A3AAA0"][k % 3], .05)
    with a.at((x0 + .15, 0, FL), pi / 2):
        wash(a, 6.0, 3, 1.08)
    block(x0, x0 + .34, 5.55, 8.65, 0, FL + 1.1, "洗身位")
    for x, y, yw in ((-.4, 7.34, pi), (1.2, 7.34, pi), (2.6, 7.34, pi), (-1.25, 8.4, pi / 2)):
        a.mark("soak", (x, y, FL - .02), yw, pool="yu")
    for lv, k in ((0, 4), (1, 3), (2, 2), (3, 1)):                                              # 木桶塔
        for i in range(k):
            Y.bucket(a, -2.35 + (i - (k - 1) / 2) * .26, 5.72, FL + lv * .150, 1.02)
    block(-2.95, -1.75, 5.56, 5.9, 0, FL + .62, "木桶")
    for k in range(10):
        a.orb(-1.0 + r.uniform(0, 4.0), 7.5 + r.uniform(0, 1.4), FL + .36, .040, .040, .038, ["#F0C64E", "#EDB73A"][k % 2], n=7, m=5)
    for x in (-2.4, 0, 2.4):                                                                    # 天花上的木格灯
        a.B(x - .62, x + .62, 6.9, 7.5, CE - .10, CE, "#D9B482", b=.012)
        a.b(x - .56, x + .56, 6.96, 7.44, CE - .115, CE - .10, "#FFF6E2", "lamp", "t")
        Y.koshi(a, True, 7.2, x - .58, x + .58, CE - .14, CE - .11, .12, .02, .56, "#C99F6C")
    a.mark("lantern", (-2.0, 7.2, 2.0), reach=4.2)
    a.mark("lantern", (1.6, 7.6, 2.0), reach=4.6)
    lid((x0, x1, 0, D, CE + .12))


# ============================================================================ E 改建过的那家：灰石地、通高的琥珀色竹屏、桧木格子风呂
def screen(a, s, c, u0, u1, z0, z1, step=1.18, col="#B98A50"):
    """簾虫籠：细竹屏一格格嵌在木框里，背后有灯。贴着墙，朝屋里。"""
    yaw, o = {"L": (pi / 2, (c, u0)), "B": (0.0, (u0, c)), "R": (-pi / 2, (c, u1)), "F": (pi, (u1, c))}[s]
    L = u1 - u0
    n, m = max(1, int(round(L / step))), max(1, int(round((z1 - z0) / 1.35)))
    with a.at((*o, 0), yaw):
        for i in range(n):
            for j in range(m):
                k = .80 - .10 * j / m
                a.front("sumushiko", L * i / n, L * (i + 1) / n, z0 + (z1 - z0) * j / m, z0 + (z1 - z0) * (j + 1) / m, -.02, mat="lit", col=(k, k, k * .98), occ=.08)
        for i in range(n + 1):
            q = L * i / n
            a.b(q - .020, q + .020, -.055, 0, z0, z1, col, skip="ktb", wear=.3)
        for j in range(m * 2 + 1):
            z, t = z0 + (z1 - z0) * j / (m * 2), .012 if j % 2 else .020
            a.b(0, L, -.045, 0, z - t, z + t, col, skip="klr", wear=.2)
        a.b(0, L, -.14, -.06, z0 - .02, z0 + .05, "#FFE3AE", "lamp", "k")                          # 墙脚的一线灯
        a.b(0, L, -.16, -.13, z0 - .04, z0 + .10, col, skip="k", wear=.4)


def steel_chair(a):
    for s in SIDES:
        a.tube([(s * .24, -.24, .43), (s * .24, -.24, .012), (s * .24, .24, .012), (s * .24, .22, .43), (s * .24, .30, .84)], .011, "#3A3838", "metal", 6)
    a.b(-.24, .24, -.25, .22, .415, .44, "#C9A06A", "cloth", wear=0)
    with a.at((0, .22, .44), 0, K.rot(-.18, 0, 0)):
        a.b(-.24, .24, -.012, .012, .06, .42, "#C9A06A", "cloth", wear=0)
    a.seat(0, 0, .44)


def steel_table(a):
    a.B(-.75, .75, -.40, .40, .68, .72, "#3A2A22", b=.008)
    for sx in SIDES:
        for sy in SIDES:
            a.b(sx * .70 - .014, sx * .70 + .014, sy * .35 - .014, sy * .35 + .014, 0, .68, "#3A3838", "metal", "tb")
    a.turn([(.045, 0), (.05, .06), (.046, .08)], 0, 0, .72, "#A9C46A", "paint", 12)
    a.orb(0, 0, .775, .022, .022, .032, "#FFD27A", "lamp", 7, 5)
    for s in SIDES:
        R.cup(a, s * .42, .12 * s, .72, .035, .06, "#5A5450")


def long_counter(a):
    a.B(-1.5, 1.5, -.34, .34, 0, .92, "#3A302C", b=.010)
    a.B(-1.6, 1.6, -.40, .40, .92, .99, "#D2AF7B", b=.012)
    a.b(-1.46, 1.46, -.36, -.342, .04, .07, "#FFE3AE", "lamp", "k")
    a.turn([(.055, 0), (.055, .012), (.012, .016), (.042, .022), (.046, .040), (.030, .062), (.006, .070), (.006, .082)], -.9, -.15, .99, BRASS, "metal", 12)
    a.top("ledger", .1, .5, -.18, .16, 1.002)
    a.turn([(.05, 0), (.07, .10), (.03, .20), (.035, .21)], 1.15, 0, .99, "#4A4644", n=12)
    R.flowers(a, 1.15, 0, 1.17, 4, .06, .34, ("#F3E3DE", "#E88C8C"), .036)


def room_E(a):
    W, D = SIZE["E"]
    x0, x1 = -W / 2, W / 2
    E = dict(F=.26, B=.14, L=.14, R=.14)
    xm, HI, LO = .95, 6.05, 2.98                                                               # 吹き抜け的右边界、两种天花高
    yb, bx = 5.3, 3.35                                                                          # 风呂的前墙和左墙
    r = a.rng
    for i in range(14):                                                                         # 六十乘一百二的灰石，错缝；风呂那一角空出来
        for j in range(9):
            u0, v0 = max(x0 + i * 1.2 - (.6 if j % 2 else 0), x0 + .1), .24 + j * 1.04
            u1, v1 = min(x0 + (i + 1) * 1.2 - (.6 if j % 2 else 0), x1 - .1), min(v0 + 1.04, D - .1)
            parts = [(u0, u1, v0, v1)] if v1 <= yb else [(u0, min(u1, bx), v0, v1), (max(u0, bx), u1, v0, min(v1, yb))]
            for q0, q1, w0, w1 in parts:
                if q1 - q0 > .05 and w1 - w0 > .05:
                    a.B(q0 + .003, q1 - .003, w0 + .003, w1 - .003, DO - .05, DO + r.normal(0, .0008), K.srgb("#8E9490") * r.uniform(.93, 1.06), "stone", b=.005, wear=.2)
    for q in ((x0, x1, .2, yb), (x0, bx, yb, D)):
        a.put(T.quad((q[0], q[2], DO - .008), (q[1], q[2], DO - .008), (q[1], q[3], DO - .008), (q[0], q[3], DO - .008)).box_uv(r), "stone", "#5E6260", 0, occ=.5)
    Y.walk("floor", Y.rect(x0, x1, -.04, yb, DO), Y.rect(x0, bx, yb, D, DO))
    Y.walls(a, "Plaster", x0, x1, 0, yb, DO, LO, holes=dict(F=[(*DOORS["E"], DO, 2.84)]), e=E, sides="FR", col="#EFE6D2")
    Y.walls(a, "Plaster", xm, bx, 0, D, DO, LO, e=E, sides="B", col="#EFE6D2")
    Y.walls(a, "Plaster", x0, xm, 0, D, LO, HI, e=E, sides="F", col="#F3EAD6")
    screen(a, "L", x0 + .14, .30, D - .16, DO + .10, HI - .05)                                  # 通高的竹屏：左墙整面、后墙整面
    screen(a, "B", D - .14, x0 + .16, xm - .05, DO + .10, HI - .05)
    a.b(xm - .02, xm + .06, .2, D, LO - .02, HI, "#EFE4CC", "plaster", "rb", 0)                   # 二楼那道墙，开一排窗
    for i in range(4):
        with a.at((xm - .025, 8.9 - i * 2.15, 0), -pi / 2):
            Y.lit(a, "lit_a", 0, 1.7, 3.55, 5.35, -.012)
            Y.kumiko(a, 0, 1.7, 3.55, 5.35, -.015, 7, 5, "#A8783F", .018)
    Y.col(xm - .05, xm + .1, 0, D, LO, HI)
    a.B(xm - .10, xm + .10, D - .30, D - .12, DO, HI, "#C99F62", b=.014)                            # 竹屏和白墙交角的通柱
    Y.ceiling(a, "BoardWall", x0, xm, 0, D, HI, col="#D9B076")
    Y.ceiling(a, "CeilWhite", xm, x1, 0, D, LO, col="#E3DCCB")
    for y in np.arange(1.1, D, 1.45):                                                             # 高处一排木梁和斜撑
        a.beam((x0 + .1, y, HI - .22), (xm, y, HI - .22), .12, .30, "#B98A50", segs=3, b=.014)
        a.beam((x0 + .1, y, HI - .95), (x0 + 1.5, y, HI - .30), .10, .14, "#A8783F", b=.012)
    for y in (.36, 4.9):
        a.B(xm - .08, xm + .08, y - .08, y + .08, DO, LO, "#C99F62", b=.012)
        block(xm - .08, xm + .08, y - .08, y + .08, 0, LO, "柱%.1f" % y)
    for u0, u1 in ((x0 + .16, -4.2), (-4.1, -.6), (-.5, .82), (4.15, x1 - .16)):                    # 临街：手吹玻璃的竖条
        with a.at((u1, .27, 0), pi):
            L = u1 - u0
            m = max(1, int(round(L / 1.2)))
            for i in range(m):
                a.front("dalle", L * i / m, L * (i + 1) / m, .25, LO - .10, -.012, mat="lit", occ=.1)
            for q in np.arange(0, L + .01, .15):
                a.b(q - .012, q + .012, -.07, -.015, .12, LO - .05, "#B98A50", skip="ktb", wear=.2)
            for z in (.18, LO - .08):
                a.b(0, L, -.08, 0, z - .05, z + .05, "#A8783F", skip="klr")
    n, rn, rs = 15, .30, .20                                                                      # 贴着竹屏往上的木梯：一片片悬着的踏板
    sx0, sy0 = x0 + 2.0, 8.35
    for i in range(n):
        z = DO + (i + 1) * rs
        a.B(sx0 + i * rn - .02, sx0 + (i + 1) * rn + .04, sy0 - .02, D - .32, z - .05, z, "#C99F62", b=.008, wear=.6)
    for y in (sy0, D - .34):
        a.beam((sx0 - .15, y, DO + .02), (sx0 + n * rn, y, DO + n * rs), .05, .24, "#B98A50", b=.010)
        a.tube([(sx0, y, DO + rs + .85), (sx0 + n * rn, y, DO + n * rs + .85)], .018, "#4A4644", "metal", 6)
        for i in range(0, n + 1, 3):
            a.tube([(sx0 + i * rn, y, DO + i * rs + .1), (sx0 + i * rn, y, DO + i * rs + 1.05)], .009, "#4A4644", "metal", 5)
    a.tube([(sx0 - .16, sy0, DO + .82), (sx0 - .16, (sy0 + D) / 2, DO + .66), (sx0 - .16, D - .34, DO + .82)], .012, "#C23B32", "cloth", 6)
    block(sx0 - .2, sx0 + n * rn, sy0 - .06, D, 0, 1.8, "木梯")
    for k, (x, y) in enumerate(((-4.7, 3.0), (-1.6, 5.2))):
        item(a, steel_table, x, y, DO, 0, name="黑桌%d" % k)
        for s in SIDES:
            for q in (-.38, .38):
                item(a, steel_chair, x + q, y + s * .74, DO, 0 if s > 0 else pi, name="钢椅%d%d%d" % (k, s, q > 0))
    for q in ((-4.7, 3.0, 1.6, 4.6), (-1.6, 5.2, 1.6, 4.4), (-5.8, 7.6, 1.2, 4.6), (5.9, 3.0, 1.9, 4.6), (5.9, 7.9, 1.9, 4.2)):
        a.mark("lantern", q[:3], reach=q[3])
    a.mark("guest", (-4.32, 3.74, DO + .44), 0, pose="sit")
    item(a, lambda a: Y.ikebana(a, 0, 0, 0, 1.35, "#4A4644"), -6.7, 6.5, DO, .4, name="大瓮")
    item(a, lounge, -1.75, 1.35, DO, pi, name="长椅")
    item(a, paper_lamp, -3.35, 1.15, DO, 0, name="纸灯")
    # 右边低处：长木柜台，黑墙一线灯
    a.b(bx - .07, x1 - .14, yb - .10, yb - .02, DO, LO, "#2E2826", "wood", "tbk", wear=.1)
    item(a, long_counter, 5.95, 3.75, DO, 0, name="柜台")
    a.mark("guest", (5.6, 4.55, DO), 0, pose="idle", role="okami")
    for x in (4.9, 5.95, 7.0):
        a.turn([(.045, 0), (.05, .16), (.012, .18)], x, 3.6, LO - .55, "#3A3838", "metal", 10)
        a.orb(x, 3.6, LO - .56, .035, col="#FFF0CC", mat="lamp", n=7, m=5)
        a.tube([(x, 3.6, LO - .38), (x, 3.6, LO)], .005, "#2E2A28", "metal", 4)
    # 桧木格子风呂：四面竖格，头顶一块天光
    partition(a, False, bx, yb, D - .14, [(5.75, 6.85, 2.30)], ("BoardWall", "Plaster"), z0=DO, z1=LO, cols=("#C99A5E", "#EFE6D2"), base=.04)
    Y.walls(a, "BoardWall", bx, x1, yb, D, DO, LO, e=dict(F=.0, B=.14, R=.14), sides="FBR", col="#B98A50")
    block(bx + .08, x1, yb - .10, yb + .08, 0, LO, "风呂前墙")
    fz = DO + .06
    lath = lambda q0, q1, v0, v1, z0, z1, sk: a.b(q0, q1, v0, v1, z0, z1, K.srgb("#D2A766") * r.uniform(.90, 1.08), skip=sk, wear=.2, occ=.5)
    for i in range(48):
        q = bx + .16 + i * (x1 - bx - .30) / 48
        lath(q, q + .042, D - .19, D - .14, fz, LO - .02, "ktb")
        lath(q, q + .042, yb, yb + .05, fz, LO - .02, "ftb")
    for i in range(44):
        q = yb + .08 + i * (D - yb - .30) / 44
        lath(x1 - .19, x1 - .14, q, q + .042, fz, LO - .02, "rtb")
        if not 5.70 < q < 6.90:
            lath(bx + .055, bx + .105, q, q + .042, fz, LO - .02, "ltb")
    hole = (4.9, 7.0, 7.05, 9.05)
    for i in range(62):                                                                             # 地上也是一条条木格
        q = bx + .10 + i * (x1 - bx - .26) / 62
        for v0, v1 in ([(yb + .05, hole[2]), (hole[3], D - .16)] if q + .045 > hole[0] and q < hole[1] else [(yb + .05, D - .16)]):
            lath(q, q + .045, v0, v1, fz - .05, fz, "b")
    for q in ((bx, hole[0], yb, D), (hole[1], x1, yb, D), (hole[0], hole[1], yb, hole[2]), (hole[0], hole[1], hole[3], D)):
        a.put(T.quad((q[0], q[2], fz - .045), (q[1], q[2], fz - .045), (q[1], q[3], fz - .045), (q[0], q[3], fz - .045)).box_uv(r), "stone", "#4A443C", 0, occ=.4)
        Y.walk("bath", Y.rect(*q, fz))
    tub(a, *hole, fz, "hinoki", "hinoki", w=.12, rim=.44)
    a.B(hole[0] + .2, hole[1] - .2, hole[2] + .3, hole[3] - .3, LO - .06, LO, "#D2AF7B", b=.012)
    a.b(hole[0] + .25, hole[1] - .25, hole[2] + .35, hole[3] - .35, LO - .075, LO - .06, "#FFF6E2", "lamp", "t")
    Y.koshi(a, True, (hole[2] + hole[3]) / 2, hole[0] + .2, hole[1] - .2, LO - .11, LO - .075, .09, .018, 1.35, "#D2AF7B")
    a.B(3.75, 4.35, 8.2, 9.1, fz, fz + .52, "#D2AF7B", b=.014)                                          # 洗手的木墩和铜龙头
    a.tube([(4.05, 8.9, fz + .52), (4.05, 8.9, fz + .86), (4.05, 8.8, fz + .93), (4.05, 8.62, fz + .90), (4.05, 8.60, fz + .78)], .016, BRASS, "metal", 8)
    for s in SIDES:
        a.turn([(.028, 0), (.028, .05), (.012, .06)], 4.05 + s * .12, 8.9, fz + .52, BRASS, "metal", 9)
    block(3.75, 4.35, 8.2, 9.1, 0, fz + .62, "木墩")
    Y.bucket(a, 4.05, 8.42, fz + .52, 1.0)
    for x, y in ((4.15, 7.55), (6.0, 6.35)):
        Y.stool_bath(a, x, y, fz, .3)
    a.b(x1 - .24, x1 - .20, yb + .1, D - .2, fz + .02, fz + .06, "#FFDFA0", "lamp", "r")                    # 墙脚漏出来的一线光
    for x in (5.6, 6.35):
        a.mark("soak", (x, 7.42, fz - .02), pi, pool="hinoki")
    a.mark("spout", (hole[0] + .10, 8.3, fz + .62), pi / 2, to=round(fz + .365, 3), pool="hinoki")
    a.tube([(hole[0] - .10, 8.3, fz + .40), (hole[0] - .10, 8.3, fz + .66), (hole[0] - .02, 8.3, fz + .70), (hole[0] + .10, 8.3, fz + .64)], .020, BRASS, "metal", 8)
    lid((x0, xm, 0, D, HI + .12), (xm, x1, 0, D, LO + .12))


# ============================================================================ F 面包店里屋
def fryer(a):
    a.B(-1.3, 1.3, -.72, 0, 0, .82, "#8E9494", "metal", b=.014)
    a.B(-1.34, 1.34, -.76, 0, .82, .88, "#B9BDBC", "metal", b=.010)
    for q in (-.72, .10):
        a.B(q - .34, q + .34, -.62, -.12, .88, .99, "#9AA0A0", "metal", b=.010)
        a.b(q - .30, q + .30, -.58, -.16, .975, .993, "#B9781F", "paint", "b")
        for k in range(7):
            a.orb(q - .20 + (k % 4) * .13, -.48 + (k // 4) * .20 + .02 * (k % 2), 1.0, .060, .050, .034, ["#C9853E", "#D8963F", "#B87432"][k % 3], "paint", 7, 4, .1)
        a.mark("steam", (q, -.37, 1.05), size=.6)
    a.b(.62, 1.24, -.64, -.10, .88, .90, "#C9CCCB", "metal")
    for k in range(12):
        a.orb(.72 + (k % 4) * .14, -.56 + (k // 4) * .17, .94, .062, .052, .044, ["#C9853E", "#D8963F"][k % 2], "paint", 7, 4, .1)
    a.B(-1.2, .5, -.60, 0, 1.72, 2.0, "#8E9494", "metal", b=.02)
    a.B(-.55, -.15, -.40, 0, 2.0, 2.78, "#8E9494", "metal", b=.02)
    for q in (-.95, -.5, .1):
        a.tube([(q, -.58, 1.74), (q, -.58, 1.45)], .006, R.IRON, "metal", 4)
        a.turn([(.06, 0), (.07, .02), (.06, .03)], q, -.58, 1.42, "#C9CCCB", "metal", 10)


def dough_board(a):
    a.B(-1.0, 1.0, -.42, .42, .82, .90, "#D9B482", b=.014)
    a.B(-.92, .92, -.36, .36, .18, .22, "#A97C50", b=.010)
    for sx in SIDES:
        for sy in SIDES:
            a.B(sx * .88 - .04, sx * .88 + .04, sy * .32 - .04, sy * .32 + .04, 0, .82, "#A97C50", b=.010)
    for k in range(10):
        a.orb(-.78 + (k % 5) * .19, -.20 + (k // 5) * .20, .93, .070, .060, .036, "#F1E3C4", "paint", 8, 4)
    a.turn([(.06, 0), (.17, .06), (.20, .14), (.185, .14), (.05, .02)], .42, .05, .90, "#C9CCCB", "metal", 14)
    a.turn([(.165, .11), (.001, .13)], .42, .05, .90, "#8A5A22", "paint", 14)
    a.tube([(.20, -.28, .925), (.85, -.24, .925)], .028, "#C99F6C", "wood", 8)
    R.bottle(a, .80, .22, .90, .04, .22, "#F1E3C4", "#8A6242")
    for k in range(3):
        a.puff(-.8 + k * .5, -.38 + k * .5, -.28, .28, .22, .44, "#E9DFC8", n=2)


def kokeshi(a):
    """一墙的小木偶。"""
    for j in range(3):
        z = .95 + j * .36
        a.B(-.95, .95, -.16, 0, z, z + .03, "#A97C50", b=.006)
        for i in range(11):
            x, h = -.86 + i * .172, a.rng.uniform(.8, 1.35)
            a.turn([(.034 * h, 0), (.036 * h, .10 * h), (.024 * h, .12 * h), (.040 * h, .15 * h), (.044 * h, .19 * h), (.026 * h, .225 * h), (.002, .23 * h)], x, -.08, z + .03, ["#E9C98F", "#E3BE80", "#F0D6A4"][i % 3], "paint", 9)
            for q in (.03, .06, .085):
                a.turn([(.0365 * h, q * h), (.0370 * h, (q + .010) * h)], x, -.08, z + .03, ["#C23B32", "#3E6A54", "#C23B32"][(i + int(q * 50)) % 3], "paint", 9)
            a.turn([(.030 * h, .205 * h), (.022 * h, .235 * h), (.001, .240 * h)], x, -.078, z + .03, "#2A2423", "paint", 8)


def bread_island(a):
    """店堂正中的面包台：两层木台，格子桌布，藤篮里堆着刚出炉的咖喱面包、长棍、餐包，插着手写价牌。"""
    r = a.rng
    for sx in SIDES:
        for sy in SIDES:
            a.B(sx * 1.02 - .045, sx * 1.02 + .045, sy * .42 - .045, sy * .42 + .045, 0, .72, "#8A6242", b=.010)
    a.B(-1.12, 1.12, -.52, .52, .72, .78, "#B98A5C", b=.012)
    a.B(-1.02, 1.02, -.42, .42, .18, .22, "#8A6242", b=.010)
    n = 14                                                                                   # 红白格子布，两边垂下来一截
    for i in range(n):
        q0, q1 = -1.0 + 2.0 * i / n, -1.0 + 2.0 * (i + 1) / n
        for j, (v0, v1) in enumerate(((-.53, -.18), (-.18, .18), (.18, .53))):
            a.b(q0, q1, v0, v1, .778, .786, "#C24A3E" if (i + j) % 2 else "#F4ECDC", "cloth", "b", wear=0)
        for s_ in SIDES:
            v = s_ * .535
            a.b(q0, q1, min(v, v + s_ * .008), max(v, v + s_ * .008), .60, .784, "#F4ECDC" if i % 2 else "#C24A3E", "cloth", "", wear=0)
    for sx in SIDES:                                                                         # 上层
        a.B(sx * .52 - .03, sx * .52 + .03, -.13, .13, .786, 1.10, "#8A6242", b=.008)
    a.B(-.66, .66, -.20, .20, 1.10, 1.14, "#B98A5C", b=.010)

    def basket(x, y, z, w, d, kind):
        for k in range(4):                                                                   # 一道道编条，上口外张
            e, h = .012 * k, z + .030 * k
            for q in ((x - w - e, x + w + e, y - d - e, y - d - e + .016), (x - w - e, x + w + e, y + d + e - .016, y + d + e), (x - w - e, x - w - e + .016, y - d - e, y + d + e), (x + w + e - .016, x + w + e, y - d - e, y + d + e)):
                a.b(*q, h, h + .027, K.srgb("#B98F5A") * r.uniform(.82, 1.08), "wood", wear=.4)
        a.b(x - w, x + w, y - d, y + d, z, z + .012, "#EFE4CC", "cloth", "b")
        if kind == "baton":
            for k in range(5):
                p, q = y - d * .62 + k * d * .31, r.uniform(-.02, .02)
                a.tube([(x - w * .92 + q, p, z + .075), (x - w * .5 + q, p, z + .100), (x + w * .5 + q, p + .01, z + .100), (x + w * .92 + q, p + .01, z + .075)], .036, ["#C98A46", "#D69A54", "#BA7A38"][k % 3], "paint", 8)
                for m in range(4):
                    u = x - w * .55 + m * w * .36 + q
                    a.tube([(u, p - .018, z + .134), (u + .035, p + .018, z + .134)], .006, "#F0D9A8", "paint", 4)
        else:
            c = {"curry": ("#B8742E", "#C78436", "#A96526"), "roll": ("#E0A85C", "#D89A4C", "#EBBE7A"), "melon": ("#E9CF7E", "#E2C46C", "#F0DA94")}[kind]
            m = max(3, int(w * 2 / .125))
            for i in range(m):
                for j in range(max(2, int(d * 2 / .12))):
                    for lay in range(2 if r.random() < .55 else 1):
                        a.orb(x - w + .065 + i * (2 * w - .13) / max(1, m - 1) + r.normal(0, .006), y - d + .06 + j * .115 + r.normal(0, .006), z + .062 + lay * .062, .062, .054, .040, c[int(r.integers(3))], "paint", 9, 5, .06)

    def card(x, y, z, s_):
        a.b(x - .05, x + .05, y - .003, y + .003, z, z + .072, "#FBF5E4", "paint")
        for k in range(3):
            a.b(x - .034, x + .034 - .014 * k, y + s_ * .003 - .0008, y + s_ * .003 + .0008, z + .052 - k * .018, z + .057 - k * .018, "#5A3A2A", "paint")
    for x, y, w, d, kind in ((-.72, -.26, .24, .17, "curry"), (-.12, -.28, .22, .15, "roll"), (.55, -.27, .33, .16, "baton"), (-.60, .28, .33, .15, "baton"), (.08, .28, .22, .15, "melon"), (.70, .27, .24, .16, "curry")):
        basket(x, y, .788, w, d, kind)
        s_ = -1 if y < 0 else 1
        card(x, y + s_ * (d + .055), .787, s_)
    for x, kind in ((-.36, "melon"), (.30, "roll")):
        basket(x, 0, 1.142, .24, .13, kind)
    a.turn([(.05, 0), (.055, .10), (.045, .13), (.04, .125)], .60, .06, 1.14, "#E9E2D0", "paint", 12)
    foliage_ = [(.60 + .05 * cos(k * 1.9), .06 + .05 * sin(k * 1.9), 1.30 + .02 * (k % 3)) for k in range(9)]
    for k, p in enumerate(foliage_):
        a.tube([(.60, .06, 1.25), p], .004, "#5F8A46", "paint", 4)
        a.orb(*p, .020, col=["#E8C24C", "#F4EFE2", "#D9657A"][k % 3], mat="paint", n=6, m=4)


def lounge(a):
    """现代和风的靠墙长椅：矮木台、靛蓝长垫、两只靠枕，一盏落地纸灯，一方小几上摆着茶。"""
    a.B(-1.25, 1.25, -.36, .36, .10, .30, "#C99F62", b=.012)
    a.B(-1.15, 1.15, -.28, .28, 0, .10, "#4A443C", b=.006)
    a.puff(-1.20, 1.20, -.33, .33, .30, .42, "#3B5470", n=3)
    for x, c in ((-.92, "#C9A24A"), (-.55, "#E9DFC8"), (.92, "#8E4A3C")):
        a.puff(x - .19, x + .19, .10, .30, .42, .74, c, n=3)
    for x in (-.55, .55):
        a.mark("seat", (x, -.05, .42), 0)


def paper_lamp(a):
    a.B(-.15, .15, -.15, .15, 0, .04, "#2E2826", b=.008)
    for k in range(5):
        a.b(-.125, .125, -.125, .125, .06 + k * .205, .06 + k * .205 + .192, "#FFF1D6", "lamp", "tb")
        a.b(-.132, .132, -.132, .132, .047 + k * .205, .060 + k * .205, "#C99F62", "wood")
    a.B(-.14, .14, -.14, .14, 1.085, 1.105, "#2E2826", b=.005)
    a.mark("lantern", (0, 0, .7), reach=3.4)


def room_F(a):
    W, D = SIZE["F"]
    x0, x1, y0, H = -W / 2, W / 2, 1.74, 2.95
    E = dict(F=.18, B=.14, L=.14, R=.14)
    Y.floor(a, "Doma", x0, x1, y0 - .02, D, DO, col="#D9CBB4")
    Y.walk("floor", Y.rect(x0, x1, 1.60, D, DO))
    Y.walls(a, "Plaster", x0, x1, y0, D, DO, H, holes=dict(F=[(*DOORS["F"], DO, 2.18)]), e=E, col="#F3E9D4")
    Y.finish(a, x0, x1, y0, D, gaps=dict(F=[DOORS["F"]]), e=E, z0=DO, z1=H, rail_=0, col=DARK2)
    Y.ceiling(a, "BoardWall", x0, x1, y0, D, H, col="#C9A27A")
    beams_y(a, y0, D, (-3.1, -.4, 2.7), z=H, h=.22)
    item(a, fryer, -2.9, D - .15, DO, 0, name="炸锅")
    item(a, dough_board, -3.0, 4.35, DO, 0, name="面案")
    a.mark("guest", (-3.0, 5.35, DO), 0, pose="work", role="cook")
    item(a, R.ShelfGoods, x0 + .15, 4.4, DO, pi / 2)
    item(a, R.RiceBins, x0 + .15, 2.75, DO, pi / 2, s=.8)
    for k, (x, y) in enumerate(((3.4, 5.9), (3.4, 3.9))):
        item(a, R.TableShop, x, y, DO, pi / 2, name="桌%d" % k)
    item(a, bread_island, .75, 3.95, DO, 0, name="面包台")
    item(a, R.BookShelf, .9, D - .15, DO, 0, s=.86)
    item(a, R.FridgeShow, 2.1, D - .15, DO, 0)
    item(a, R.StoveKero, x1 - .62, 2.45, DO, 0)
    on_wall(a, "R", x1 - .14, 4.8, lambda a: (poster(a, "post_hanabi", -.75, 1.05, .46), poster(a, "post_yu", -.15, 1.05, .46), poster(a, "board_cafe", .62, 1.0, .62)), DO)
    on_wall(a, "B", D - .14, -.35, R.ClockPendulum, 2.4)
    on_wall(a, "F", y0 + .18, 3.95, kokeshi, DO)
    on_wall(a, "F", y0 + .18, -2.6, R.MenuWall, 2.35)
    for x, y in ((-3.0, 4.4), (3.4, 5.9), (3.4, 3.9), (.8, 3.8)):
        with a.at((x, y, H)):
            R.PendantLamp(a)
        a.mark("lantern", (x, y, 1.7), reach=3.8)
    lid((x0, x1, y0 - .1, D, H + .12))


# ============================================================================ G 大正咖啡馆
def bar(a):
    """吧台：深木台身、铜脚踏，台上虹吸壶、布丁塔、彩玻璃灯。"""
    a.B(-1.9, 1.9, -.36, .36, 0, 1.02, WAL, b=.014)
    a.B(-2.0, 2.0, -.46, .42, 1.02, 1.09, AME, b=.018, wear=.9)
    for i in range(6):
        R.frame(a, -1.84 + i * .62, -1.28 + i * .62, .14, .92, -.362, .05, .025, K.srgb(WAL) * 1.3)
    a.tube([(-1.9, -.50, .20), (1.9, -.50, .20)], .022, BRASS, "metal", 8)
    for q in np.linspace(-1.7, 1.7, 5):
        a.tube([(q, -.36, .20), (q, -.50, .20)], .014, BRASS, "metal", 6)
    t = 1.09
    for q in (-1.2, -.75, -.30):                                                                        # 虹吸壶
        a.turn([(.07, 0), (.07, .015), (.02, .02)], q, .0, t, "#5A3826", "wood", 12)
        a.tube([(q + .06, .0, t), (q + .06, .0, t + .34)], .008, BRASS, "metal", 5)
        a.orb(q, 0, t + .14, .058, col="#5A3018", mat="paint", n=10, m=7)
        a.turn([(.022, .20), (.050, .24), (.054, .34), (.050, .34), (.046, .25)], q, 0, t, "#D9E2DC", "paint", 12)
        a.turn([(.022, .0), (.026, .04), (.010, .06)], q, 0, t, "#D9A24E", "metal", 9)
        a.orb(q, 0, t + .068, .012, .012, .018, "#FF9A3C", "lamp", 6, 4)
    Y.tray_tea(a, .35, .0, t, .8, 2, "#8C4A36")
    a.turn([(.13, 0), (.02, .02), (.02, .16), (.15, .18), (.15, .19)], .95, 0, t, "#E9E6DE", "paint", 16)          # 布丁塔
    for k in range(6):
        q = k * TAU / 6
        x, y = .95 + .085 * cos(q), .085 * sin(q)
        a.turn([(.036, 0), (.028, .040), (.001, .042)], x, y, t + .19, "#EFC35E", "paint", 9)
        a.turn([(.026, 0), (.001, .010)], x, y, t + .23, "#7A4422", "paint", 9)
    rose_lamp(a, 1.55, .05, t + .36, .20, .16, .36, 3.2)


def backbar(a):
    """酒柜：抽屉、当中一面镜子，两边杯子和瓶子。背靠 y=0。"""
    r = a.rng
    a.B(-2.0, 2.0, -.40, 0, 0, .90, WAL, b=.014)
    a.B(-2.05, 2.05, -.44, 0, .90, .95, AME, b=.012)
    for i in range(5):
        for z in (.10, .48):
            R.drawer(a, -1.95 + i * .78, -1.21 + i * .78, z, z + .34, -.40, K.srgb(WAL) * 1.25)
    a.b(-.55, .55, -.03, -.012, 1.08, 2.42, "#CFE0E2", "metal", "k", 0, 0)
    R.frame(a, -.60, .60, 1.03, 2.47, -.02, .07, .04, AME)
    for s in SIDES:
        for j in range(4):
            z = 1.20 + j * .36
            a.B(*sorted((s * .68, s * 1.98)), -.26, 0, z - .03, z, AME, b=.008)
            for k in range(7):
                x = s * (.78 + k * .175)
                if j < 2:
                    R.dish(a, x, -.13, z, .058, ["#F4F0E6", "#E8D9A8", "#CFE0DC"][(k + j) % 3])
                    R.cup(a, x, -.13, z + .010, .034, .052, ["#F4F0E6", "#D98A6A", "#6F9FB0", "#E8D9A8"][(k * 3 + j) % 4], "#F4F0E6")
                else:
                    R.bottle(a, x, -.13, z, .036, r.uniform(.22, .29), ["#5E7A50", "#8A3A2A", "#C9A04E", "#3F5A6E", "#D9E2DC", "#4A3226"][r.integers(6)], ["#EDE3CC", "#C9A04E"][k % 2], 8)
        a.B(*sorted((s * 1.96, s * 2.03)), -.30, 0, .95, 2.60, WAL, b=.010)
    a.B(-2.10, 2.10, -.34, 0, 2.60, 2.70, AME, b=.018)


def bar_stool(a):
    a.turn([(.17, .70), (.18, .72), (.17, .77), (.001, .785)], 0, 0, 0, "#8E2F36", "cloth", 16)
    a.turn([(.16, 0), (.15, .02), (.03, .05), (.026, .70)], 0, 0, 0, BRASS, "metal", 12)
    a.tube([(.12 * cos(t), .12 * sin(t), .26) for t in np.linspace(0, TAU, 15)], .010, BRASS, "metal", 5, False)


def arch_window(a, cell_="stain_rose"):
    """临街拱窗的里侧：彩玻璃、木拱框、窗台、一对丝绒帘。局部 −Y 朝屋里。"""
    z, h, w = 1.0, 1.15, 1.35
    P = [(w / 2, z)] + [(w / 2 * cos(q), z + h + w / 2 * sin(q)) for q in np.linspace(0, pi, 11)] + [(-w / 2, z)]
    a.put(K.Piece([(px, -.012, pz) for px, pz in P], [tuple(range(len(P)))], None, cuv(cell_, np.array([(px / w + .5, (pz - z) / (h + w / 2)) for px, pz in P]))), "lit", "#FFFFFF", 0, occ=.1)
    a.tube([(px, -.03, pz) for px, pz in P], .05, WAL, "wood", 6, False)
    a.B(-w / 2 - .14, w / 2 + .14, -.20, 0, z - .08, z - .02, WAL, b=.012)
    for s in SIDES:
        a.sheet(lambda u, v: np.stack([s * (.66 + (.16 + .14 * np.abs(v - .35) ** .7) * u), -.07 - .035 * np.sin(u * 14), .35 + 2.55 * v], 1), 10, 6, "velvet", (2, 2), flip=s < 0)
        a.b(*sorted((s * .64, s * .84)), -.115, -.045, 1.22, 1.26, "#C9A04E", "cloth", wear=0)
    a.tube([(-1.05, -.08, 2.95), (1.05, -.08, 2.95)], .020, BRASS, "metal", 7)


def room_G(a):
    W, D = SIZE["G"]
    x0, x1, H = -W / 2, W / 2, 3.55
    E = dict(F=.18, B=.14, L=.14, R=.14)
    Y.floor(a, "PlankOld", x0, x1, 0, D, DO, col="#E3BE96")
    Y.walk("floor", Y.rect(x0, x1, -.06, D, DO))
    Y.walls(a, "Plaster", x0, x1, 0, D, DO, H, holes=dict(F=[(-1.85, 1.85, DO, 2.96)]), e=E, col="#EFE2C8")
    for s, c, u0, u1 in (("L", x0 + .14, .2, D - .14), ("R", x1 - .14, .2, D - .14), ("B", D - .14, x0 + .14, x1 - .14)):
        papered(a, s, c, u0, u1, DO + 1.10, H - .10)
        wainscot(a, s, c, u0, u1, DO, 1.10)
        Y.strip(a, s, c, u0, u1, H - .14, H, .10, "#F3EBD8", mat="plaster")
    wainscot(a, "F", .18, x0 + .14, x1 - .14, DO, 1.10, gaps=[(-1.9, 1.9)])
    Y.ceiling(a, "CeilWhite", x0, x1, 0, D, H, col="#F3EBDA")
    for i in range(1, 6):                                                                                 # 天花的格梁
        a.b(x0 + W * i / 6 - .05, x0 + W * i / 6 + .05, .1, D - .1, H - .10, H, WAL, skip="t", wear=.2)
    for j in range(1, 5):
        a.b(x0 + .1, x1 - .1, D * j / 5 - .05, D * j / 5 + .05, H - .10, H, WAL, skip="t", wear=.2)
    for x in (-4.45, 4.45):
        with a.at((x, .19, 0), pi):
            arch_window(a)
    bx, by = -3.55, 6.65
    item(a, bar, bx, by, DO, 0, name="吧台")
    for i in range(4):
        item(a, bar_stool, bx - 1.35 + i * .90, by - .92, DO, 0, name="吧凳%d" % i)
        a.mark("seat", (bx - 1.35 + i * .90, by - .92, DO + .78), pi, high=.78)
    item(a, backbar, bx, D - .15, DO, 0, name="酒柜")
    a.b(x0 + .14, bx - 1.98, by - .30, by + .30, DO + 1.02, DO + 1.09, AME, wear=.5)
    a.b(x0 + .14, bx - 1.9, by - .28, by + .28, DO, DO + 1.02, WAL, wear=.2)
    block(x0, bx - 2.0, by - .30, by + .36, 0, 1.2, "吧台头")
    a.mark("guest", (bx + .3, by + 1.05, DO), 0, pose="work", role="master")
    a.mark("order", (bx + .45, by - .75, DO + 1.0), 0)
    for k, (x, y, m) in enumerate(((-3.9, 2.35, 3), (-1.55, 3.55, 2), (1.75, 3.0, 3), (.35, 6.15, 3))):
        item(a, lambda a: cafe_set(a, m, .38, k), x, y, DO, k * .9, name="咖啡桌%d" % k, pad=-.08)
    a.mark("guest", (-3.9 + .68 * cos(.35), 2.35 + .68 * sin(.35), DO + .468), .35 - pi / 2, pose="sit")
    for i in range(3):                                                                                    # 右墙一排卡座
        y = 2.55 + i * 2.45
        item(a, lambda a: sofa(a, 1.45), x1 - .16, y, DO, -pi / 2, name="卡座%d" % i)
        item(a, lambda a: marble(a, .34), x1 - 1.62, y, DO, 0, name="卡座桌%d" % i)
        with a.at((x1 - 1.62, y, DO + .72)):
            rose_lamp(a, 0, 0, .30, .17, .14, .30, 2.6)
            coffee(a, .18, -.14, 0)
            pudding(a, .12, .18, 0)
        yp = y - 1.23
        a.B(x1 - 1.05, x1 - .14, yp - .03, yp + .03, DO, DO + 1.05, WAL, b=.012)
        for bk in (False, True):
            (a.back if bk else a.front)("stain_rose", x1 - 1.02, x1 - .17, DO + 1.08, DO + 1.98, yp + (.004 if bk else -.004), mat="lit", occ=.1)
        R.frame(a, x1 - 1.05, x1 - .14, DO + 1.05, DO + 2.02, yp, .045, .05, WAL)
        block(x1 - 1.05, x1 - .14, yp - .04, yp + .04, 0, DO + 2.0, "隔断%d" % i)
    a.mark("guest", (x1 - .62, 4.64, DO + .44), -pi / 2, pose="sit")
    item(a, R.PianoUp, 3.3, D - .15, DO, 0)
    item(a, gramophone, 1.75, D - .15, DO, 0)
    item(a, tall_clock, .85, D - .15, DO, 0)
    item(a, R.PlantBig, 5.35, D - .72, DO, 0, s=.85)
    on_wall(a, "B", D - .14, 3.3, lambda a: (mural_frame(a, "sepia", -1.05, -.35, 1.72, 2.21, -.02, .04), mural_frame(a, "sepia", .35, 1.05, 1.72, 2.21, -.02, .04), mural_frame(a, "fuji_dusk", -.26, .26, 1.66, 2.01, -.02, .04)), DO)
    on_wall(a, "L", x0 + .14, 4.3, lambda a: poster(a, "board_cafe", 0, 1.25, .78, -.03), DO)
    on_wall(a, "L", x0 + .14, 2.5, lambda a: (poster(a, "post_yu", -.32, 1.30, .48, -.03), poster(a, "post_hanabi", .32, 1.30, .48, -.03)), DO)
    item(a, R.UmbrellaStand, 2.25, .20, DO, pi)
    rug(a, -1.05, 1.05, .55, 1.95, DO)
    for x, y in ((-3.6, 2.6), (1.1, 3.6), (0.6, 6.6)):
        tulips(a, x, y, 2.55, 5, .44, 5.2, zt=H - .02)
    lid((x0, x1, 0, D, H + .12))


ROOMS = dict(A=room_A, B=room_B, C=room_C, D=room_D, E=room_E, F=room_F, G=room_G)


def helpers(coll, tag):
    """这一套的标记、碰撞、可走面，名字里带房子的编号。"""
    n = {}
    for kind, p, yaw, *kw in Y.MARKS:
        n[kind] = n.get(kind, 0) + 1
        kw = dict(kw[0]) if kw else {}
        kw.pop("name", None)
        T.mark(coll, "%s_%s_%d" % (kind, tag, n[kind]), tuple(float(v) for v in p), float(yaw), b=tag, **kw)
    for i, (x0, x1, y0, y1, z0, z1, yaw, c, *_n) in enumerate(Y.COLS):
        o = A3(*(c or (0, 0, 0)))
        T.put_col(coll, tag, i, o, x0, x1, y0, y1, z0, z1)
        if yaw:
            ob = coll.objects["COL_%s_%d" % (tag, i)]
            m = A3((x0 + x1) / 2, (y0 + y1) / 2, 0)
            ob.location = tuple(o + K.rot(0, 0, yaw) @ m + A3(0, 0, (z0 + z1) / 2))
            ob.rotation_euler = (0, 0, yaw)
    for i, (name, polys) in enumerate(Y.WALKS):
        T.put_walk(coll, tag, i, (0, 0, 0), polys)
    Y.MARKS.clear()
    Y.COLS.clear()
    Y.WALKS.clear()


def main():
    only = [q for q in os.environ.get("M12_ONLY", "").split(",") if q]
    K.stage(floor=None)
    T.M = Mats()
    coll = K.ensure_coll("AST_M12_rooms")
    for i, (k, fn) in enumerate(ROOMS.items()):
        if only and k not in only:
            continue
        NOW[0] = k
        a = Asm("ROOM_" + k, 2101 + i)
        Y.SR = Y.SC = Asm("SNOW_none", 1)                                                    # 借来的件有的会顺手落雪，屋里不要
        fn(a)
        ob = a.done(coll)
        K.bake_occ(ob, dist=.8, rays=20, floor=False)
        v = np.empty(len(ob.data.vertices), np.float32)
        ob.data.attributes["occ"].data.foreach_get("value", v)
        v = np.where(v > .40, .40 + (v - .40) * .32, v) * .85
        ob.data.attributes["occ"].data.foreach_set("value", v.astype(np.float32))
        for name, g, box in WATERS:
            w = g.to_object("WATER_%s_%s" % (k, name), coll, [T.M.list[T.M.idx["water"]]])
            for q, u in box.items():
                w[q] = u
        WATERS.clear()
        helpers(coll, k)
    overlaps()
    X.export("ginzan_rooms", coll, os.environ.get("M12_OUT") or None)


if __name__ == "__main__":
    main()
