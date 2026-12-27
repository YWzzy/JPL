"""《风过青湾》M16 富士山夢の大橋（富士市）：资产包 yume（地面、台阶、桥、引道）、yume2（桥台、平台、小件、草木，坐标相同，两包一起载入），附远景 yume_far。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m16_yume.py -- yume yume_far        # yume 和 yume2 一次建完、分开导出
调试：M16_SHOT=<目录> 出检查图；M16_VIEWS=a,b 只出这几张；M16_PART=stair,deck 只建几块（不写资产包）；M16_DRY=1 不写资产包；M4_REPAINT=<贴图名> 重画某张贴图。

场地坐标：原点在场地中心，−Y 是游客来的方向，+Y 正对富士山顶，z=0 是压平的地面。混凝土上的水渍、霉斑、裂缝、苔全部借 m13_ways 的贴面薄片（Pl / stroke / drips / blot / crack / seam / pad）。
布局（y 从南到北）：柏油小路和空地 → 带自行车推行坡的长台阶 → 斜着往右岔开的步道桥 → 北岸平台 → 沿 −X 下去的石阶；右边一条单车道引道从南边爬上来，在平台跟前和步道桥并拢；桥下是干的河道。

尺寸来历
  查到的：日本立体横断施設的“斜路付き階段”标准坡度是 1:4（踢 15 cm、踏 60 cm），中间留推车坡。
  按照片量的：50 级左右，中段一处平台在四成高；两列台阶夹一条约 0.7 m 的坡道；右侧外缘一块块错台的栏板；左侧三根高杆灯；坡顶白色 ∩ 形车挡，上半截是白板；左栏板上接一段磨砂透明板。
  照着这两条，台阶做成高 7.5 m、水平长 30.4 m：同样高度如果只有 20–24 m 长，从台阶脚下往上看，山会被台阶顶挡掉一大半，和照片对不上。
  压缩的：真桥跨潤井川、长一百多米，这里河道做成干的，两岸护岸只有 1.3 m 高；引道坡度约 16%，比真路陡；北岸平台和下去的石阶是为了让桥有头有尾加的，实物没有。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("wb_m13_ways", S + "/m13_ways.py")
W = importlib.util.module_from_spec(spec)
sys.modules["wb_m13_ways"] = W
spec.loader.exec_module(W)
R, T, K, X = W.R, W.T, W.K, W.X

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
box, cbox, bar, rod, quad, poly, disc, fill, at = T.box, T.cbox, T.bar, T.rod, T.quad, T.poly, T.disc, T.fill, T.at
Pl, stroke, drips, blot, crack, seam, hole, pad, tuft, ivy = W.Pl, W.stroke, W.drips, W.blot, W.crack, W.seam, W.hole, W.pad, W.tuft, W.ivy
MOLD, SOOT, RUSTY, LIME, ALGAE, DAMP = W.MOLD, W.SOOT, W.RUSTY, W.LIME, W.ALGAE, W.DAMP
PRE, SHOT = "TEX_M16_yume_", os.environ.get("M16_SHOT", "")
PART = [q for q in os.environ.get("M16_PART", "").split(",") if q]
CON, PALE, DEEP, WARM = "#CBC4B4", "#E1DCCF", "#96907E", "#D6CEBB"                 # 栏板灰、浅色梁、背阴处、旧台阶
GALV = "#BDC0BB"

# ============================================================================ 尺寸
H, R_, D_ = 7.5, .15, .60                                                         # 桥面高、踢、踏
N1, N2, Y0, LAND = 20, 30, -27.0, 1.6
CW, RW = 1.60, .35                                                                # 台阶半宽、推车坡半宽
RY = [Y0 + D_ * i for i in range(N1)] + [Y0 + D_ * (N1 - 1) + LAND + D_ * i for i in range(N2)]      # 每一级踢面的 y
YT = RY[-1]                                                                       # 台阶顶
NOSE = ([Y0 - D_, RY[N1 - 1], RY[N1] - D_, YT], [0.0, R_ * N1, R_ * N1, H])
nose = lambda y: np.interp(y, *NOSE)
SOLID = -15.2                                                                     # 台阶下面从这里往南是实心的
A1, BANK = (5.6, 6.8), (5.0, 7.4, 8.2, 10.4, 19.6, 21.8, 22.6, 25.0)              # 桥台墙；护岸：外脚、顶、顶、里脚、里脚、顶、顶、外脚
PLAZA = (1.0, 15.4, 24.0, 33.7)
BH = 1.30
LOT = (-2.7, 8.2, -5.4)                                                           # 柏油地 x0 x1，右半边铺到 y
GX, GY = np.arange(-16, 17, 4.0), np.arange(-46, -38, 1.0)
GZ = np.array([[-1.49, -.61, -.78, -1.35, -1.25, -1.17, -1.07, -.93, -.92], [-1.34, -.32, -.58, -1.12, -1.02, -.92, -.81, -.66, -.69], [-1.19, -.28, -.45, -.89, -.78, -.67, -.55, -.39, -.46], [-1.01, -.25, -.33, -.67, -.55, -.42, -.28, -.12, -.25],
               [-.83, -.21, -.22, -.44, -.31, -.18, -.02, -.01, -.19], [-.63, -.16, -.13, -.22, -.08, -.01, -.01, -.01, -.15], [-.42, -.10, -.05, -.01, 0, 0, 0, 0, -.10], [-.19, -.02, 0, 0, 0, 0, 0, 0, 0]])      # 场地南缘压平以后的地面高：往马路那边落下去


def gz(x, y):
    """南缘的地面高，别处是 0。"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    u, v = np.clip((x + 16) / 4, 0, 7.999), np.clip(y + 46, 0, 6.999)
    i, j = u.astype(int), v.astype(int)
    p, q = u - i, v - j
    return (GZ[j, i] * (1 - p) + GZ[j, i + 1] * p) * (1 - q) + (GZ[j + 1, i] * (1 - p) + GZ[j + 1, i + 1] * p) * q


RS = .163                                                                         # 引道坡度
RYT = -46 + (H + .98) / RS + 3.0                                                  # 引道爬到顶的 y，末尾 6 m 是竖曲线


def rz(y):
    y = np.asarray(y, float)
    z = -.98 + RS * (y + 46)
    q = np.clip(y - (RYT - 6), 0, 6)
    return np.where(y >= RYT, H, z - RS * q * q / 12)


sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
pcx = lambda y: 5.5 * np.clip((np.asarray(y, float) - YT) / (24.0 - YT), 0, 2) ** 1.25             # 步道桥中线
rcx = lambda y: 11.6 - .55 * sm(-12, 27, y)                                       # 引道中线
nz = lambda x, y, f, s: K.perlin(np.asarray(x, float) * f + s * 1.7, np.asarray(y, float) * f + s * .9, 160 + s)

T.GLYPH.update({
    "の": [[(.54, .80), (.44, .42), (.26, .18), (.12, .34), (.20, .66), (.48, .84), (.78, .74), (.90, .46), (.78, .18), (.54, .06)]],
    "夢": [[(.08, .88), (.92, .88)], [(.32, .98), (.32, .80)], [(.68, .98), (.68, .80)], [(.14, .74), (.14, .58), (.86, .58), (.86, .74), (.14, .74)], [(.38, .74), (.38, .58)], [(.62, .74), (.62, .58)], [(.06, .36), (.06, .48), (.94, .48), (.94, .36)],
          [(.42, .42), (.30, .28), (.12, .18)], [(.36, .34), (.76, .34), (.60, .14), (.16, .01)], [(.38, .24), (.52, .16)]],
    "歩": [[(.50, .98), (.50, .60)], [(.50, .80), (.82, .80)], [(.24, .84), (.24, .60)], [(.06, .60), (.94, .60)], [(.50, .56), (.50, .28), (.42, .24)], [(.28, .48), (.14, .28)], [(.72, .48), (.88, .32)], [(.84, .28), (.60, .10), (.20, .01)]],
    "行": [[(.32, .97), (.08, .74)], [(.36, .70), (.06, .42)], [(.24, .54), (.24, .02)], [(.48, .86), (.92, .86)], [(.42, .58), (.96, .58)], [(.74, .58), (.74, .06), (.60, .10)]],
    "者": [[(.20, .84), (.74, .84)], [(.46, .98), (.46, .64)], [(.06, .64), (.94, .64)], [(.86, .92), (.50, .54), (.08, .32)], [(.32, .42), (.32, .02), (.78, .02), (.78, .42), (.32, .42)], [(.32, .22), (.78, .22)]],
    "専": [[(.14, .88), (.86, .88)], [(.22, .76), (.22, .46), (.78, .46), (.78, .76), (.22, .76)], [(.22, .61), (.78, .61)], [(.50, .98), (.50, .46)], [(.06, .32), (.94, .32)], [(.70, .42), (.70, .04), (.56, .06)], [(.28, .22), (.40, .10)]],
    "用": [[(.20, .92), (.20, .36), (.08, .04)], [(.20, .92), (.82, .92), (.82, .06), (.70, .10)], [(.20, .64), (.82, .64)], [(.20, .36), (.82, .36)], [(.51, .92), (.51, .04)]],
    "道": [[(.44, .96), (.52, .84)], [(.82, .96), (.72, .84)], [(.34, .80), (.96, .80)], [(.66, .80), (.60, .70)], [(.46, .68), (.46, .22), (.84, .22), (.84, .68), (.46, .68)], [(.46, .53), (.84, .53)], [(.46, .38), (.84, .38)], [(.12, .90), (.22, .78)], [(.04, .56), (.24, .56), (.14, .28), (.26, .16)], [(.02, .10), (.20, .20), (.44, .08), (.97, .05)]],
    "立": [[(.50, .98), (.50, .78)], [(.12, .76), (.88, .76)], [(.28, .62), (.38, .20)], [(.72, .64), (.60, .12)], [(.04, .08), (.96, .08)]],
    "入": [[(.34, .92), (.52, .84), (.40, .40), (.06, .06)], [(.50, .70), (.66, .32), (.95, .06)]],
    "禁": [[(.04, .82), (.46, .82)], [(.25, .98), (.25, .50)], [(.24, .78), (.06, .56)], [(.27, .76), (.44, .60)], [(.54, .82), (.96, .82)], [(.75, .98), (.75, .50)], [(.74, .78), (.56, .56)], [(.77, .76), (.95, .58)], [(.22, .42), (.78, .42)], [(.06, .28), (.94, .28)], [(.50, .28), (.50, .02), (.40, .04)], [(.28, .20), (.14, .06)], [(.72, .20), (.88, .06)]],
    "止": [[(.52, .96), (.52, .08)], [(.52, .58), (.86, .58)], [(.22, .66), (.22, .08)], [(.04, .08), (.96, .08)]],
    "水": [[(.50, .97), (.50, .06), (.38, .12)], [(.10, .66), (.40, .66), (.28, .36), (.06, .14)], [(.84, .80), (.58, .56)], [(.52, .60), (.68, .32), (.96, .10)]],
    "位": [[(.32, .96), (.20, .72), (.05, .52)], [(.22, .70), (.22, .02)], [(.64, .96), (.64, .80)], [(.40, .76), (.94, .76)], [(.52, .62), (.58, .22)], [(.82, .64), (.70, .14)], [(.36, .06), (.98, .06)]],
    "年": [[(.30, .98), (.10, .70)], [(.26, .82), (.88, .82)], [(.26, .58), (.84, .58)], [(.26, .58), (.26, .32)], [(.04, .32), (.96, .32)], [(.56, .82), (.56, .00)]],
    "駐": T.GLYPH["駅"][:9] + [[(.74, .98), (.82, .86)], [(.58, .76), (.96, .76)], [(.60, .44), (.94, .44)], [(.54, .08), (.99, .08)], [(.77, .76), (.77, .08)]],
    "輪": [[(.04, .86), (.44, .86)], [(.09, .72), (.09, .40), (.39, .40), (.39, .72), (.09, .72)], [(.09, .56), (.39, .56)], [(.02, .24), (.46, .24)], [(.24, .98), (.24, .02)], [(.72, .98), (.50, .68)], [(.72, .98), (.98, .68)], [(.62, .70), (.84, .70)], [(.54, .54), (.54, .04)], [(.54, .54), (.94, .54), (.94, .06)], [(.54, .32), (.94, .32)], [(.67, .54), (.67, .06)], [(.81, .54), (.81, .06)]],
    "F": [[(.74, .94), (.18, .94), (.18, .05)], [(.18, .52), (.62, .52)]], "Y": [[(.10, .95), (.45, .48), (.80, .95)], [(.45, .48), (.45, .05)]], "E": [[(.74, .94), (.18, .94), (.18, .06), (.76, .06)], [(.18, .52), (.66, .52)]], "M": [[(.10, .05), (.14, .95), (.46, .32), (.78, .95), (.82, .05)]],
})


# ============================================================================ 贴图
ROW = .16                                                                         # 踢面贴图一行多高；踏面一行是四倍


def tex_riser():
    """踢面：一格 2.56 m 见方，16 行、每行一级。旧预制块三块一列，缝里发黑，螺栓孔往下淌锈，上沿是踏板压下来的暗，下沿积土长苔。"""
    def paint():
        p, r = K.Painter(PRE + "Riser", 1024, 2.56, "#CFC9BA", seed=1601), np.random.default_rng(161)
        t = ["#D6D0C1", "#CFC9BA", "#C6C0B1", "#D9D4C7", "#CBC4B2"]
        for j in range(16):
            y = j * ROW
            for i in range(6):                                                    # 一块块深浅不同
                c = ["#DAD5C8", "#D2CCBE", "#C8C1B0", "#DDD8CC", "#C1BAAA"][int(r.integers(5))]
                x = (i + .5) * 2.56 / 6
                at(p, [(x, y + ROW / 2)], .43, .165, c, 0, da=.006, grain=.05)
        p.strokes(520, (.10, .42), (.020, .055), t, ang=(0, .06), brush="dry", grain=.09, jit=.02, brk=(.2, .85))
        for j in range(16):
            y = j * ROW
            n = 20
            p.strokes(n, (.04, .135), (.008, .034), ["#B5AC98", "#ABA28E", "#BFB59E", "#A29A87"], xy=np.stack([r.uniform(0, 2.56, n), y + r.uniform(.07, .13, n)], 1), ang=(pi / 2, .05), brush="dry", grain=.08, brk=(.1, .45))      # 水痕
            n = 9
            p.strokes(n, (.05, .16), (.018, .05), ["#E6E1D5", "#E0DACC"], xy=np.stack([r.uniform(0, 2.56, n), y + r.uniform(.05, .12, n)], 1), ang=(0, .25), brush="dry", grain=.10, brk=(.7, 1))                                    # 磨白的
            for i in range(7):
                x = i * 2.56 / 6 + r.normal(0, .004)
                at(p, [(x, y + ROW / 2)], ROW * .96, .009, "#6F6759", pi / 2, "line", da=.02, brk=(0, .15)); at(p, [(x + .010, y + ROW / 2)], ROW * .8, .006, "#E2DCCE", pi / 2, "line", da=.02, brk=(.7, 1))
                for q in (.11, .316):                                             # 预埋螺栓
                    if r.random() < .62:
                        z = y + .098 + r.normal(0, .004)
                        if r.random() < .45:
                            at(p, [(x + q, z - .022)], r.uniform(.03, .07), .012, ["#B08C6C", "#A8977F", "#9E9684"], pi / 2, "dry", da=.05, brk=(.2, .5))
                        at(p, [(x + q, z)], .013, .012, "#6E6558", 0, "dab", brk=(0, .2))
            at(p, [(1.28, y + ROW - .012)], 2.7, .030, "#7D7565", 0, "wash", da=.002); at(p, [(1.28, y + ROW - .004)], 2.7, .012, "#57504A", 0, da=.001)
            at(p, [(1.28, y + .010)], 2.7, .030, "#8B826D", 0, "wash", da=.002)
            n = 16
            p.strokes(n, (.05, .16), (.012, .030), ["#A09B7C", "#A89F87", "#9A9176", "#929069"], xy=np.stack([r.uniform(0, 2.56, n), y + r.uniform(.002, .016, n)], 1), ang=(0, .08), brush="dry", grain=.08, brk=(.1, .6))
        p.strokes(900, (.004, .010), (.003, .008), ["#A79F8E", "#E4DFD3", "#958D7C"], ang=(0, 2), brush="dab", brk=(.2, .85))
        return p.render()
    return K.tex(PRE + "Riser", paint)


def tex_tread():
    """踏面：一格 2.56 m 见方，4 行、每行一级（v 从前沿往里）。前沿两道黑防滑条、一线磨白的边；中间走得发亮，里角积土。"""
    def paint():
        p, r = K.Painter(PRE + "Tread", 1024, 2.56, "#C6C0B1", seed=1602), np.random.default_rng(162)
        t = ["#CDC7B9", "#C6C0B1", "#BDB7A8", "#D0CBBE", "#C2BAA8"]
        for j in range(4):
            y = j * ROW * 4
            for i in range(6):
                at(p, [((i + .5) * 2.56 / 6, y + .32)], .66, .44, ["#CEC8BA", "#C6C0B1", "#BCB5A5", "#D3CEC2"][int(r.integers(4))], pi / 2, da=.004, grain=.05)
        p.strokes(420, (.12, .45), (.03, .08), t, ang=(0, .12), brush="dry", grain=.08, jit=.02, brk=(.2, .85))
        p.strokes(500, (.10, .5), (.003, .006), ["#B1AA9B", "#DAD5C9"], ang=(0, .02), brush="line", brk=(.2, .8))                                              # 扫毛的细纹
        for j in range(4):
            y = j * ROW * 4
            at(p, [(1.28, y + .60)], 2.7, .10, "#8D8571", 0, "wash", da=.002)
            n = 46
            p.strokes(n, (.05, .20), (.015, .045), ["#9B9676", "#9C947B", "#8E8769", "#A4A47C"], xy=np.stack([r.uniform(0, 2.56, n), y + .64 - np.abs(r.normal(0, .035, n))], 1), ang=(0, .15), brush="dry", grain=.09, brk=(.1, .6))
            n = 16
            p.strokes(n, (.16, .40), (.05, .11), ["#DAD5CA", "#D5D0C4"], xy=np.stack([r.uniform(0, 2.56, n), y + r.uniform(.18, .42, n)], 1), ang=(0, .3), brush="wash", alpha=.7, brk=(.6, .9))                                       # 走亮的地方
            for i in range(7):
                x = i * 2.56 / 6
                at(p, [(x, y + .32)], .62, .010, "#77705F", pi / 2, "line", da=.004, brk=(0, .15))
                for q in (.11, .316):
                    at(p, [(x + q, y + .30 + r.normal(0, .004))], .018, .017, "#8A735C", 0, "dab", brk=(0, .2))
            at(p, [(1.28, y + .012)], 2.7, .026, "#E4DFD3", 0, da=.001, brk=(.8, 1))                                                                        # 磨白的边
            for q in (.045, .105):
                at(p, [(1.28, y + q)], 2.7, .034, "#3E3D3B", 0, da=.001, brk=(0, .15)); at(p, [(1.28, y + q + .008)], 2.7, .006, "#5B5955", 0, "line", da=.001)
                n = 22
                p.strokes(n, (.03, .12), (.006, .016), ["#8B867B", "#A39D90"], xy=np.stack([r.uniform(0, 2.56, n), y + q + r.normal(0, .010, n)], 1), ang=(0, .04), brush="dry", brk=(.5, .9))
        return p.render()
    return K.tex(PRE + "Tread", paint)


CELL = dict(ped=(.05, 2.35, 1.12, 3.95), arrow=(1.22, 3.35, 2.32, 3.95), park=(2.42, 3.35, 3.02, 3.95), tag=(3.12, 3.35, 3.95, 3.95), to=(1.22, 2.35, 3.95, 3.25), name=(.05, 1.55, 2.05, 2.25), round=(2.15, 1.45, 2.95, 2.25),
            photo=(3.05, 1.15, 3.95, 2.25), map=(.05, .55, 2.05, 1.45), warn=(2.15, .80, 2.95, 1.35), chev=(.05, .05, 2.05, .45), blue=(2.15, .05, 2.95, .70), post=(3.05, .05, 3.95, 1.05))


def tex_sign():
    """牌子：步行者专用、红箭头、往夢の大橋、桥名石、圆形禁行、拍照须知、观景说明板。字一笔笔写。"""
    def paint():
        p, r = K.Painter(PRE + "Sign", 1024, 4.0, "#D9D5CA", tile=False, seed=1603), np.random.default_rng(163)
        WR = lambda *a, **k: R.write(p, r, *a, **k)

        def bg(n, cols, k=5, horiz=True):
            x0, y0, x1, y1 = CELL[n]
            fill(p, x0, y0, x1, y1, cols, n=k, horiz=horiz, over=1.03, jit=.012, grain=.03)
            m = max(2, int(round((y1 - y0) / .30)))
            for q in np.linspace(.03, .15, 3) * min(1, (x1 - x0) / 1.2):          # 两头补竖着的短笔，边才齐
                at(p, [(x, y0 + (i + .5) * (y1 - y0) / m) for x in (x0 + q, x1 - q) for i in range(m)], (y1 - y0) / m * 1.25, .075, cols, pi / 2, da=.01)
            return x0, y0, x1, y1

        def frame(n, col, w=.03, m=.03):
            x0, y0, x1, y1 = CELL[n]
            for q in (y0 + m, y1 - m):
                at(p, [((x0 + x1) / 2, q)], x1 - x0 - 2 * m, w, col, 0, da=0)
            for q in (x0 + m, x1 - m):
                at(p, [(q, (y0 + y1) / 2)], y1 - y0 - 2 * m, w, col, pi / 2, da=0)

        def man(x, y, h, col, skirt=False):                                       # 行人图形
            at(p, [(x, y + h * .90)], h * .17, h * .17, col, 0, "dab", da=0); at(p, [(x, y + h * .60)], h * .42, h * (.24 if not skirt else .20), col, pi / 2, da=0)
            for s in (-1, 1):
                at(p, [(x + s * h * .06, y + h * .22)], h * .46, h * .095, col, pi / 2 - s * .04, da=0); at(p, [(x + s * h * .16, y + h * .58)], h * .36, h * .070, col, pi / 2 + s * .12, da=0)
            if skirt:
                at(p, [(x, y + h * .40)], h * .34, h * .12, col, 0, da=0)
        white, blue = ["#F1F0EA", "#E9E8E1"], ["#2C62A8", "#275A9D", "#3369AF"]
        x0, y0, x1, y1 = bg("ped", white, 7); fill(p, x0, y0, x1, y0 + .42, blue, n=3, over=1.02); man(x0 + .38, y0 + .56, .92, "#2C62A8"); man(x0 + .74, y0 + .56, .62, "#2C62A8", True)
        WR("歩行者", x0 + .13, y0 + .20, .17, "#F3F2EC", 1.55, w=.11); WR("専用道", x0 + .13, y0 + .03, .13, "#F3F2EC", 1.55, w=.10)
        x0, y0, x1, y1 = bg("arrow", ["#F2C13A", "#ECB931", "#F5C94A"], 4); at(p, [(x0 + .30, y0 + .30), (x0 + .58, y0 + .30)], .42, .15, "#CF3A2C", 0, da=0)
        for i in range(9):                                                        # 三角箭头：一笔笔竖着收窄
            at(p, [(x0 + .66 + i * .033, y0 + .30)], .44 * (1 - i / 9) + .02, .040, "#CF3A2C", pi / 2, da=0)
        x0, y0, x1, y1 = bg("park", blue, 4); WR("P", x0 + .12, y0 + .16, .36, "#F3F2EC", w=.17); at(p, [(x0 + .30, y0 + .08)], .36, .05, "#F3F2EC", 0, da=0)
        x0, y0, x1, y1 = bg("tag", ["#E9E7DE", "#E1DED3"], 4); WR("12-3", x0 + .10, y0 + .30, .17, "#39424A", 1.0, w=.13); at(p, [((x0 + x1) / 2, y0 + .14)], .6, .10, "#C94434", 0, da=0)
        x0, y0, x1, y1 = bg("to", white, 6); fill(p, x0, y0 + .47, x1, y1, ["#3E86C6", "#3A7FBD", "#478FCE"], n=3, over=1.01); WR("富士山夢の大橋", x0 + .13, y0 + .555, .26, "#F5F4EE", 1.42, w=.105); WR("TO YUMENOOHASHI", x0 + .10, y0 + .13, .22, "#3B4148", .80, w=.12)
        x0, y0, x1, y1 = bg("name", ["#3B3C3E", "#36373A", "#424346"], 6); frame("name", "#7E7A6C", .02, .05); WR("富士山夢の大橋", x0 + .15, y0 + .25, .215, "#E2C987", 1.18, w=.11)
        p.strokes(60, (.03, .14), (.008, .02), ["#5A5B58", "#2E2F31", "#6A6C60"], ang=(.2, .8), brush="leaf", xy=np.stack([r.uniform(x0, x1, 60), r.uniform(y0, y1, 60)], 1), brk=(.2, .7))
        x0, y0, x1, y1 = bg("round", ["#9AA3A6"], 3); c = ((x0 + x1) / 2, (y0 + y1) / 2)
        at(p, [c], .80, .80, "#C93A30", 0, "dab", da=0); at(p, [c], .58, .58, "#F1F0EA", 0, "dab", da=0); at(p, [c], .62, .10, "#C93A30", -.785, da=0); at(p, [c], .30, .15, "#2F5FA8", 0, da=0)
        x0, y0, x1, y1 = bg("photo", white, 6); frame("photo", "#C94434", .025, .03); at(p, [((x0 + x1) / 2, y1 - .20)], .66, .20, "#C94434", 0, da=0); WR("立入禁止", x0 + .14, y1 - .27, .13, "#F5F4EE", 1.18, w=.12)
        at(p, [(x0 + .30, y0 + .50)], .34, .22, "#3B4148", 0, da=0); at(p, [(x0 + .30, y0 + .50)], .13, .13, "#E9E8E1", 0, "dab", da=0); at(p, [(x0 + .22, y0 + .63)], .10, .05, "#3B4148", 0, da=0); at(p, [(x0 + .30, y0 + .50)], .50, .05, "#C94434", -.7, da=0); man(x0 + .66, y0 + .34, .36, "#2F8A56")
        at(p, [((x0 + x1) / 2, y0 + .24 - q * .07) for q in range(3)], .62, .022, "#6D7378", 0, "line", da=.004)
        x0, y0, x1, y1 = bg("map", ["#BFD9E6", "#B3D0DF", "#CBE0E9"], 6)
        for k in range(14):                                                       # 富士山和前面几道山
            q = (k + .5) / 14
            at(p, [(x0 + 1.0, y0 + .30 + q * .46)], 1.5 * (1 - q) ** 1.4 + .10, .052, "#F4F2EC" if q > .60 else "#7C95AE", 0, da=0)
        for cc, yy in (("#6F8F7A", .26), ("#587A62", .19), ("#476953", .12)):
            p.strokes(12, (.24, .5), (.09, .13), [cc], ang=(0, .14), xy=np.stack([np.linspace(x0 + .1, x1 - .1, 12), y0 + yy + r.normal(0, .02, 12)], 1), brush="flat", brk=(.3, .6))
        at(p, [(x0 + q, y0 + .06) for q in (.35, .95, 1.6)], .40, .03, "#39424A", 0, "line", da=0); WR("富士山", x0 + .12, y1 - .19, .12, "#2F4457", 1.15, w=.12)
        x0, y0, x1, y1 = bg("warn", ["#F0C23C", "#E9B932"], 4); frame("warn", "#33353A", .03, .04); WR("車道", x0 + .13, y0 + .17, .22, "#33353A", 1.25, w=.12)
        x0, y0, x1, y1 = bg("chev", ["#EBBE3A", "#E4B531"], 3)
        for i in range(7):
            at(p, [(x0 + .16 + i * .29, y0 + .20)], .56, .13, "#33353A", 1.05, da=0)
        x0, y0, x1, y1 = bg("blue", blue, 4); man(x0 + .28, y0 + .10, .46, "#F3F2EC"); man(x0 + .54, y0 + .10, .34, "#F3F2EC", True)
        x0, y0, x1, y1 = bg("post", ["#F4EFE2", "#EDE7D7"], 6); fill(p, x0 + .06, y0 + .40, x1 - .06, y1 - .06, ["#8EBBD6", "#9CC5DC"], n=4, over=1.0)
        for k in range(9):
            q = (k + .5) / 9
            at(p, [((x0 + x1) / 2, y0 + .46 + q * .34)], .70 * (1 - q) ** 1.3 + .06, .055, "#F6F4EE" if q > .55 else "#6C87A3", 0, da=0)
        WR("富士", x0 + .20, y0 + .11, .20, "#C94434", 1.35, w=.13)
        return p.render()
    return K.tex(PRE + "Sign", paint)


def tex_pave():
    """桥面的防滑铺装：一格 2.4 m 见方，30 × 60 公分的灰色水洗石板错缝铺，一行 4 块、共 8 行。细石子露在外面，缝里发黑，个别换过新的。"""
    def paint():
        p, r = K.Painter(PRE + "Pave", 1024, 2.4, "#A9A8A2", seed=1604), np.random.default_rng(164)
        for j in range(8):
            for i in range(-1, 5):
                x, y = (i + .5 + (.5 if j % 2 else 0)) * .6, (j + .5) * .3
                c = ["#B3B2AB", "#ABAAA4", "#A19F98", "#B0AEA5", "#A6A7A4", "#989790", "#BDBBB2"][int(r.integers(7))]
                q = r.random(2)
                if i == -1 or i == 4:                                             # 跨着左右两边的那块，两头要一样
                    c, q = "#A8A7A1", np.r_[.5, .5]
                at(p, [(x, y)], .635, .315, c, 0, da=.002, grain=.03)
        p.strokes(2600, (.010, .022), (.008, .017), ["#C9C6BC", "#8E8C86", "#BEB6A6", "#9FA3A5", "#D3D0C7", "#837F78", "#B3A898"], ang=(0, 2), brush="dab", jit=.03, brk=(.1, .95))
        p.strokes(3600, (.005, .010), (.004, .009), ["#D8D5CC", "#7D7A74", "#C2B7A4"], ang=(0, 2), brush="dab", brk=(.1, .95))
        p.strokes(60, (.2, .6), (.08, .2), ["#BBB9B1", "#98968F"], ang=(0, .6), brush="wash", alpha=.45, brk=(.35, .65))
        for j in range(9):                                                        # 横缝一道暗、上沿一道亮
            at(p, [(1.2, j * .3)], 2.5, .013, "#5F5C55", 0, da=.0004, brk=(0, .15)); at(p, [(1.2, j * .3 + .011)], 2.5, .006, "#CBC9C1", 0, "line", da=.0004, brk=(.8, 1))
        for j in range(8):
            for i in range(5):
                x = i * .6 + (.3 if j % 2 else 0)
                at(p, [(x, (j + .5) * .3)], .30, .012, "#5F5C55", pi / 2, da=.004, brk=(0, .15)); at(p, [(x + .010, (j + .5) * .3)], .27, .005, "#CBC9C1", pi / 2, "line", da=.004, brk=(.8, 1))
        q = np.stack([r.uniform(0, 2.4, 260), np.round(r.uniform(0, 8, 260)) * .3 + r.normal(0, .010, 260)], 1)
        p.strokes(260, (.02, .07), (.008, .018), ["#6F6C55", "#7A7568", "#66684C"], ang=(0, .2), brush="leaf", xy=q, brk=(.1, .5))                              # 缝里的土和苔
        return p.render()
    return K.tex(PRE + "Pave", paint)


CELL2 = dict(p1=(.05, 3.35, .65, 3.95), p2=(.75, 3.35, 1.35, 3.95), p3=(1.45, 3.35, 2.05, 3.95), p4=(2.15, 3.35, 2.75, 3.95), p5=(2.85, 3.35, 3.45, 3.95), stick=(3.55, 3.35, 3.95, 3.95), plaque=(.05, 2.35, 1.65, 3.25), nopark=(1.75, 2.35, 2.55, 3.25), low=(2.65, 2.35, 3.95, 2.80),
             care=(2.65, 2.85, 3.95, 3.25), gauge=(.05, .05, .45, 1.05), paper=(.60, .05, 1.35, 1.05), chart=(1.50, .05, 2.90, 1.05), reflect=(3.05, .60, 3.45, 1.05), seal=(3.55, .60, 3.95, 1.05), tape=(3.05, .05, 3.95, .50))


def tex_mark():
    """第二张牌子：墩号、橋歴板、駐輪禁止、限高、水位标尺、贴纸、告示、反光片。都是自己画的。"""
    def paint():
        p, r = K.Painter(PRE + "Mark", 1024, 4.0, "#B9B6AC", tile=False, seed=1605), np.random.default_rng(165)
        WR = lambda *a, **k: R.write(p, r, *a, **k)

        def bg(n, cols, k=4, horiz=True):
            x0, y0, x1, y1 = CELL2[n]
            fill(p, x0, y0, x1, y1, cols, n=k, horiz=horiz, over=1.03, jit=.012, grain=.03)
            m = max(2, int(round((y1 - y0) / .22)))
            for q in np.linspace(.02, .10, 3) * min(1, (x1 - x0) / .8):
                at(p, [(x, y0 + (i + .5) * (y1 - y0) / m) for x in (x0 + q, x1 - q) for i in range(m)], (y1 - y0) / m * 1.25, .06, cols, pi / 2, da=.01)
            return x0, y0, x1, y1

        def frame(n, c, w=.025, m=.03):
            x0, y0, x1, y1 = CELL2[n]
            for q in (y0 + m, y1 - m):
                at(p, [((x0 + x1) / 2, q)], x1 - x0 - 2 * m, w, c, 0, da=0)
            for q in (x0 + m, x1 - m):
                at(p, [(q, (y0 + y1) / 2)], y1 - y0 - 2 * m, w, c, pi / 2, da=0)
        for n in "12345":
            x0, y0, x1, y1 = bg("p" + n, ["#EDEBE2", "#E5E2D8"]); frame("p" + n, "#33507A", .022, .035); WR("P", x0 + .10, y0 + .17, .27, "#33507A", w=.15); WR(n, x0 + .34, y0 + .17, .27, "#33507A", w=.15)
        x0, y0, x1, y1 = bg("stick", ["#E4B53A", "#DCAC31"]); at(p, [(x0 + .2, y0 + .36)], .26, .26, "#C94434", 0, "dab", da=0); WR("富士", x0 + .05, y0 + .06, .13, "#3A3430", 1.1, w=.13)
        x0, y0, x1, y1 = bg("plaque", ["#5E5A4C", "#565245", "#686353"], 5); frame("plaque", "#A79B74", .022, .045); WR("富士山夢の大橋", x0 + .16, y1 - .30, .165, "#D8C68E", 1.08, w=.115);
        for q in (.12, .20, .28, .36, .44):
            at(p, [((x0 + x1) / 2, y0 + q)], 1.1, .022, "#B9A97A", 0, "line", da=.004)
        x0, y0, x1, y1 = bg("nopark", ["#F0EEE6", "#E8E5DB"], 5); at(p, [(x0 + .40, y1 - .32)], .50, .50, "#C93A30", 0, "dab", da=0); at(p, [(x0 + .40, y1 - .32)], .36, .36, "#2F5FA8", 0, "dab", da=0); at(p, [(x0 + .40, y1 - .32)], .42, .06, "#C93A30", -.785, da=0); WR("駐輪", x0 + .16, y0 + .08, .20, "#C93A30", 1.25, w=.11)
        x0, y0, x1, y1 = bg("low", ["#EDBE3B", "#E6B632"], 3); frame("low", "#33353A", .028, .035); WR("2.2M", x0 + .27, y0 + .13, .20, "#2B2D30", .95, w=.14)
        x0, y0, x1, y1 = bg("care", ["#F2F0E8", "#EAE7DC"], 3); at(p, [(x0 + .18, y0 + .2)], .24, .24, "#E4B53A", 0, "dab", da=0); at(p, [(x0 + .18, y0 + .23)], .13, .04, "#2B2D30", pi / 2, da=0); at(p, [(x0 + .18, y0 + .12)], .035, .035, "#2B2D30", 0, "dab", da=0); WR("立入禁止", x0 + .38, y0 + .11, .18, "#C93A30", 1.18, w=.11)
        x0, y0, x1, y1 = bg("gauge", ["#F1EFE7", "#E9E6DC"], 5, False)
        for i in range(10):                                                       # 一米一段，十公分一格，黑红相间
            c = "#2B2D30" if i < 5 else "#C93A30"
            at(p, [(x0 + (.12 if i % 2 else .28), y0 + (i + .5) * .1)], .17, .098, c, 0, da=0)
        for i in range(0, 10, 2):
            WR(str(i), x0 + .045, y0 + i * .1 + .015, .075, "#2B2D30", w=.15)
        x0, y0, x1, y1 = bg("paper", ["#F6F2E6", "#EFEADC"], 5); at(p, [((x0 + x1) / 2, y1 - .14)], .58, .15, "#33507A", 0, da=0); WR("水位", x0 + .20, y1 - .195, .11, "#F6F2E6", 1.4, w=.12); at(p, [((x0 + x1) / 2, y0 + .62 - q * .085) for q in range(7)], .54, .020, "#7D8286", 0, "line", da=.004)
        x0, y0, x1, y1 = bg("chart", ["#DCE6D2", "#D2DEC6"], 5); at(p, [(x0 + .3 + q * .2, y0 + .42 + .10 * math.sin(q * 1.1)) for q in range(6)], .28, .13, "#7FB2CF", [.1], da=.2); at(p, [(x0 + .72, y0 + .5)], .95, .055, "#D9954A", pi / 2, da=0); at(p, [(x0 + .3, y0 + .75), (x0 + 1.05, y0 + .25), (x0 + 1.1, y0 + .78)], .24, .16, "#A9C08C", 0, da=.3); at(p, [(x0 + .72, y0 + .30)], .09, .09, "#C93A30", 0, "dab", da=0)
        x0, y0, x1, y1 = bg("reflect", ["#D8552F", "#CF4D28"], 3); at(p, [(x0 + .2, y0 + q) for q in (.09, .18, .27, .36)], .34, .014, "#F6B36A", 0, "line", da=0)
        x0, y0, x1, y1 = bg("seal", ["#F1EFE7"], 3); at(p, [(x0 + .2, y0 + .24)], .28, .28, "#3E8E6A", 0, "dab", da=0); at(p, [(x0 + .2, y0 + .24)], .17, .05, "#F1EFE7", .7, da=0)
        x0, y0, x1, y1 = bg("tape", ["#EBBE3A", "#E4B531"], 3)
        for i in range(6):
            at(p, [(x0 + .04 + i * .17, y0 + .22)], .56, .075, "#33353A", 1.05, da=0)
        return p.render()
    return K.tex(PRE + "Mark", paint)


# ============================================================================ 夜里的灯
# 页面同时只照离人最近的六盏灯，整条台阶照不全，所以把高杆灯落在踏面上的一圈圈光和扶手下小灯的光斑直接写进材质（wbO 就是场地坐标）。
# 和页面自己那几盏灯比，谁亮用谁，不相加，不会过曝；白天 wbNight 是 0，什么都不变。
# 页面随后还会把“没被灯照到的地方”往月光蓝里拉（light.js 的 wbMoonlit），所以这里先反着解一遍，出来才是暖的。
def pools():
    """高杆灯照到地上的中心：(x, y, z, 半径)。"""
    P = [(-.75, y, float(nose(y)) + .35, 3.7) for y in (-21.6, -9.4, 1.9)]
    (x, y, z), _ = PED.lie(12.6, .45, .25)
    P += [(x, y, z, 3.7)]
    P += [(*ROADP.lie(float(np.interp(y, ROADP.P[:, 1], ROADP.arc)), .9, .25)[0], 4.6) for y in (-31.0, -13.0, 4.5)] + [(2.8, 30.8, H + .25, 3.8)]
    return P


RAILA, RAILS = -26.3, 3.6                                                         # 扶手小灯：右边从这个 y 起、每隔这么远一盏，左边错开半格


def night():
    big = " ".join("yq = 1.0 - length((o - vec3(%.2f, %.2f, %.2f)) * vec3(1.0, 1.0, 1.3)) / %.1f; yk = max(yk, up * (smoothstep(0.0, .30, yq) * .12 + smoothstep(.30, .46, yq) * .36 + smoothstep(.62, .78, yq) * .26));" % q for q in pools())
    return ("if (wbNight > .01) { vec3 o = wbO; float up = .40 + .60 * clamp(N.z, 0.0, 1.0), yk = 0.0, yq; %s "
            "float nz = o.y < -14.6 ? clamp(.25 * (o.y + 27.6), 0.0, 3.0) : min(3.0 + .25 * (o.y + 14.6), 7.5), u = o.x - 5.5 * pow(max(o.y - 3.4, 0.0) / 20.6, 1.25), on = step(-27.0, o.y) * step(o.y, 23.6) * (1.0 - smoothstep(1.0, 1.4, abs(o.z - nz - .1))); "
            "yq = 1.0 - length(vec3(abs(u) - 1.62, mod(o.y - %.2f + (u > 0.0 ? 0.0 : %.2f) + %.2f, %.2f) - %.2f, (o.z - nz - .25) * .7)) / 1.35; yk = max(yk, on * (smoothstep(0.0, .35, yq) * .16 + smoothstep(.34, .52, yq) * .38 + smoothstep(.70, .85, yq) * .22)); "
            "if (yk > .004) { const vec3 lu = vec3(.2126, .7152, .0722); vec3 m = wbLampOn > .5 ? wbLampMul(P) : vec3(1.0), b = mix(base, vec3(.80, .82, .86), wbSnow.x * step(.6, N.z) * .8), "
            "t = mix(c, dot(c, lu) * vec3(1.25, .95, .60), min(yk * 1.6, .7)) + b * yk * wbNight * vec3(1.30, .82, .34), q; "
            "float a0 = wbNight * wbNight * .66 * (1.0 - min(clamp((m.r - 1.0) / 3.2, 0.0, 1.0) * wbNight * 2.4, 1.0)); "
            "float lo = 0.0, hi = a0, lt = dot(t, lu), a = 0.0; for (int i = 0; i < 8; i++) { a = (lo + hi) * .5; if (a < a0 * (1.0 - smoothstep(.12, .34, (t.r - t.b + 1.25 * a * lt / (1.0 - .109 * a)) / (1.0 - a)))) lo = a; else hi = a; } q = (t - a * lt / (1.0 - .109 * a) * vec3(.50, .92, 1.75)) / (1.0 - a); "
            "c = mix(c, q / m, smoothstep(.85, 1.20, dot(t, lu) / max(dot(c * m, lu), 1e-4))); } }") % (big, RAILA, RAILS / 2, RAILS / 2, RAILS, RAILS / 2)


M = None


def mats():
    global M
    W.mats()
    M = W.M
    sign, moss = tex_sign(), K.tex("TEX_M13_Waters_Grass")
    for k, t, sp, web in (("riser", tex_riser(), 2.56, None), ("tread", tex_tread(), 2.56, None), ("grass", moss, 4.0, dict(body="base = wbGrassYear(base, P.xy);")), ("gravel", W.B8.tex_gravel(), 1.2, None), ("leaf", K.tex("TEX_M8_Yard_Leaf"), .8, None), ("board", sign, 4.0, None), ("boardlit", sign, 4.0, dict(tail=T.Mats.SELF)), ("pave", tex_pave(), 2.4, None), ("mark", tex_mark(), 4.0, None), ("litter", K.tex("TEX_M8_Yard_Leaf"), .8, None), ("steel", K.tex("TEX_M7_Room_Metal"), .8, None)):
        M.put(k, K.mat_paint("MAT_M16_Yume_" + k.capitalize(), *t, sp), np.ones(3) if k in ("board", "boardlit", "mark") else K.mean_hex(t[0]), web)
    M.put("shine", K.mat_flat("MAT_M16_Yume_Shine", "#FFF3D6"), np.ones(3), dict(glow=1, glowColor="#FFE7B8"))
    for m in M.list:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    tail = night()                                                                # 台阶、桥面、栏墙、扶手都接上夜里的灯
    for k in ("riser", "tread", "pave", "con", "road", "paver", "asphalt", "rubber", "trim"):
        m = M.list[M.idx[k]]
        m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), "tail": tail})
    T.LIT = tuple(T.LIT) + ("board", "boardlit", "mark", "shine")


# ============================================================================ 面
def pic(a, n, pl, u0, u1, t0, t1, off=.006, mat="board"):
    """牌面贴在平面上，t0 是上边。名字在第二张图上的自动换材质。"""
    tab, mat = (CELL2, "mark") if n in CELL2 and n not in CELL else (CELL, mat)
    V = [pl.P(np.r_[u], np.r_[t], off)[0] for u, t in ((u0, t1), (u1, t1), (u1, t0), (u0, t0))]
    uv = R.cell_uv([(0, 0), (1, 0), (1, 1), (0, 1)], tab[n], .02)
    F = (0, 1, 2, 3)
    if np.dot(np.cross(V[1] - V[0], V[2] - V[0]), pl.N) < 0:
        V = [V[1], V[0], V[3], V[2]]
    a.put(K.Piece(V, [F], None, np.array(uv)), mat, "#FFFFFF", 0)


def face(a, O, U, N, L, h, col=CON, mat="con", top=0.0, step=1.5, vstep=1.2, dirt=1.0, seed=0, foot=True, hole_=None):
    """一面直立的墙：O 是左上角（z=0 参考高），U 沿墙，N 朝外；h(u)、top(u) 是离参考高往下多少，可以是函数。hole_=(u0,u1,t0,t1) 留洞。返回贴痕迹用的平面。"""
    f, g = (h if callable(h) else lambda u: 0 * u + h), (top if callable(top) else lambda u: 0 * u + top)
    us = np.linspace(0, L, max(1, int(round(L / step))) + 1)
    if hole_:
        us = np.unique(np.r_[us[(np.abs(us - hole_[0]) > .2) & (np.abs(us - hole_[1]) > .2)], hole_[:2]])
    n = max(1, int(round(float(np.max(f(us) - g(us))) / vstep)))
    pl = Pl(O, U, (0, 0, -1), N, col=col, mat=mat)
    ts = np.linspace(0, 1, n + 1)
    if hole_:
        ts = np.unique(np.r_[ts, [q / float(f(np.r_[0.0])[0]) for q in hole_[2:]]])
    n = len(ts) - 1
    Tm = g(us)[None, :] + ts[:, None] * (f(us) - g(us))[None, :]
    Um = np.broadcast_to(us, Tm.shape)
    m = len(us)
    V = pl.P(Um.ravel(), Tm.ravel(), 0.0)
    F = []
    for j in range(n):
        for i in range(m - 1):
            if hole_ and hole_[0] - 1e-6 <= us[i] and us[i + 1] <= hole_[1] + 1e-6 and hole_[2] - 1e-3 <= Tm[j, i] and Tm[j + 1, i] <= hole_[3] + 1e-3:
                continue
            F.append((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i))
    F = F if not pl.flip else [q[::-1] for q in F]
    uv = np.array([pl.uv(Um.ravel()[i], Tm.ravel()[i]) for q in F for i in q])
    low = np.clip(1 - (f(us)[None, :] - Tm) / .9, 0, 1) if foot else 0 * Tm
    k = 1 + .10 * nz(Um + seed * 7, Tm, .45, seed % 9) - .16 * dirt * low - .05 * dirt * np.clip(1 - (Tm - g(us)[None, :]) / .5, 0, 1)
    a.put(K.Piece(V, F, None, uv), mat, col, 0, k=k.ravel(), occ=.7)
    return pl


def aging(a, pl, L, h, top=0.0, busy=1.0, moss=.6, grid=(1.8, .9), holes=True, cracks=2, bottom=True):
    """一面混凝土墙的旧痕：模板缝、螺栓孔、从顶上淌下来的黑水、返碱的裂缝、补过的一块、墙脚的苔。"""
    r = a.rng
    a.clip = (.005, L - .005)
    f, g = (h if callable(h) else lambda u: h), (top if callable(top) else lambda u: top)
    for u in np.arange(grid[0], L - .3, grid[0]):
        seam(a, pl, u, g(u) + .01, u, f(u) - .01, .012, .55)
    lo = min(f(u) for u in np.linspace(0, L, 9))
    for t in np.arange(max(g(0), g(L)) + grid[1], lo - .2, grid[1]):
        seam(a, pl, 0, t, L, t, .009, .38, lip=False)
    if holes:
        for u in np.arange(grid[0] / 2, L - .2, grid[0]):
            for t in np.arange(g(u) + grid[1] / 2, f(u) - .2, grid[1]):
                if r.random() < .75:
                    hole(a, pl, u, t, .020, drip=r.random() < .28)
    for _ in range(int(L * .85 * busy)):
        u = r.uniform(.2, L - .2)
        q = f(u) - g(u)
        drips(a, pl, u, g(u) + .005, min(q * .9, r.uniform(.35, 1.9)), r.uniform(.10, .38), (MOLD, DAMP, SOOT, MOLD)[int(r.integers(4))], r.uniform(.40, .80), int(r.integers(2, 4)))
    for _ in range(int(cracks)):
        u = r.uniform(.5, max(.6, L - .5))
        crack(a, pl, u, g(u) + r.uniform(.05, .4), min(f(u) - g(u) - .5, r.uniform(.6, 1.5)), r.normal(0, .35))
    for _ in range(int(max(1, L * .12 * busy))):                                  # 补过的一块：新砂浆颜色浅，四边一道缝
        w, q = r.uniform(.25, .7), r.uniform(.2, .5)
        u = r.uniform(.3, max(.4, L - .3 - w))
        if f(u) - g(u) > q + .7:
            t = r.uniform(g(u) + .3, f(u) - q - .2)
            W.skin(a, pl, [(u, t), (u + w, t + .02), (u + w * .97, t + q), (u + .02, t + q * .98)], np.full(4, .45), [(0, 1, 2, 3)], "#E2DED2" if r.random() < .6 else "#9A968B", .0040)
            blot(a, pl, u + w * .5, t + q + .06, w * .5, .10, DAMP, .4, off=.0036)
    if bottom:
        for _ in range(int(L * 1.0 * moss)):
            u = r.uniform(.1, L - .1)
            blot(a, pl, u, f(u) - r.uniform(.0, .10), r.uniform(.15, .55), r.uniform(.08, .30), ALGAE if r.random() < .6 else "#6F6A58", r.uniform(.45, .75), m=9)
        for _ in range(int(L * .6 * moss)):
            u = r.uniform(.1, L - .1)
            pad(a, pl, u, f(u) - .02, r.uniform(.05, .13), r.uniform(.03, .07), .025, 7)
    a.clip = None


def groove(a, pl, u0, t0, u1, t1, w=.030):
    """化粧目地：墙上压出来的一道槽，上沿背光、下沿接光。"""
    pl = Pl(pl.O + pl.N * .0026, pl.U, pl.D, pl.N, pl.uv, pl.col, pl.mat)         # 压在水痕上面，槽才不会被盖断
    seam(a, pl, u0, t0, u1, t1, w, .72, lip=False, stain="#5B574E")
    e = w * .74
    seam(a, pl, u0 + (e if u0 == u1 else 0), t0 + (e if t0 == t1 else 0), u1 + (e if u0 == u1 else 0), t1 + (e if t0 == t1 else 0), w * .42, .85, lip=False, stain="#E9E4D6")


def graf(a, pl, word, u, t, w, h, cols, seed=1):
    """喷漆的泡泡字：先喷一圈深边，再填色，再提一道亮；直接贴在墙上，透着混凝土的纹理。cols = 边、填色、亮。"""
    r = np.random.default_rng(seed)
    GL = {**T.GLYPH, "J": [[(.60, .95), (.60, .24), (.44, .04), (.18, .10), (.12, .28)]]}
    e = np.arange(8) * TAU / 8
    for i, ch in enumerate(word):
        o = np.array([u + i * w * 1.12, t + r.uniform(-.06, .06)])
        for k, (wd, c, off) in enumerate(((.34, cols[0], .0085), (.22, cols[1], .0100), (.05, cols[2], .0115))):
            for st in GL[ch]:
                P = np.asarray(st, float) * [w, -h] + o + [0, h] + ([-.025, -.03] if k == 2 else [0, 0])
                q = wd * w
                for p0, p1 in zip(P[:-1], P[1:]):
                    d = p1 - p0
                    n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6) * q / 2
                    W.skin(a, pl, np.stack([p0 + n, p1 + n, p1 - n, p0 - n]), np.full(4, .97), [(3, 2, 1, 0)], c, off)
                for p0 in P:
                    W.skin(a, pl, np.stack([p0[0] + q * .52 * np.cos(e), p0[1] + q * .52 * np.sin(e)], 1), np.full(8, .97), [tuple(range(8))], c, off + .0002)
        for _ in range(2):                                                        # 喷多了往下淌的
            stroke(a, pl, o[0] + r.uniform(.2, .8) * w, o[1] + h * .97, r.uniform(.12, .34), .035, cols[1], .9, n=3, soft=False, off=.0104)


def bigwall(a, pl, L, h, top=None, step=(2.4, 1.2), weep=((1.2, 2.4),), rust=.55, seed=1, foot=True, busy=1.0):
    """大面积的混凝土墙：化粧目地、模板的 P 形孔、成片往下淌的黑水、泄水孔挂的锈和青苔、墙脚一带的绿。top(u) 是墙顶到参考线的距离。"""
    r = np.random.default_rng(1800 + seed)
    a.clip = (.005, L - .005)
    keep, a.rng = a.rng, r
    g = top or (lambda u: 0.0)
    for u in np.arange(step[0], L - .5, step[0]):
        groove(a, pl, u, g(u) + .30, u, h - .02)
    lo = max(g(u) for u in np.linspace(0, L, 9))
    for t in np.arange(lo + step[1] + .28, h - .35, step[1] * 2):
        groove(a, pl, 0, t, L, t)
    for u in np.arange(step[0] / 4, L - .1, step[0] / 2):
        for t in np.arange(g(u) + .28 + step[1] / 2, h - .25, step[1]):
            if r.random() < .82:
                hole(a, pl, u, t, .026, drip=r.random() < .22)
    for _ in range(int(L * 1.05 * busy)):                                         # 压顶下来的黑水：成片，宽窄长短不一
        u = r.uniform(.2, L - .2)
        q = h - g(u)
        ln, w = min(q * .92, r.uniform(.8, 3.8)), r.uniform(.18, .75)
        c = (MOLD, SOOT, DAMP, "#6E7159")[int(r.integers(4))]
        stroke(a, pl, u, g(u) + .29, ln, w, c, r.uniform(.30, .55), n=6, off=.0052)
        for _k in range(int(r.integers(2, 5))):
            stroke(a, pl, u + r.uniform(-.45, .45) * w, g(u) + .29, ln * r.uniform(.4, 1.1) if ln < q * .8 else ln, r.uniform(.03, .09), c, r.uniform(.5, .85), n=5, soft=False, off=.0062)
    for du, dt in weep:                                                           # 泄水孔：塑料管头，往下一道青苔，有的带锈
        for u in np.arange(du, L - .3, step[0]):
            t = dt + r.normal(0, .02)
            if t < g(u) + .5 or t > h - .3:
                continue
            p = pl.P(np.r_[u], np.r_[t], 0)[0]
            a.put(K.tube([p, p + pl.N * .075], .036, 9), "rubber", "#6B7072", 0, smooth=True); a.put(K.Piece(p + pl.N * .0755 + np.stack([.027 * np.cos(e) * pl.U + .027 * np.sin(e) * A3(0, 0, 1) for e in np.arange(9) * TAU / 9]), [tuple(range(9)) if np.dot(np.cross(pl.U, A3(0, 0, 1)), pl.N) > 0 else tuple(range(8, -1, -1))]).box_uv(), "hole", "#FFFFFF", 0)
            iron = r.random() < rust
            ln = min(h - t - .05, r.uniform(.7, 2.2))
            stroke(a, pl, u, t + .03, ln, r.uniform(.16, .30), ALGAE, .75, n=6, off=.0056)
            if iron:
                stroke(a, pl, u + r.normal(0, .02), t + .03, ln * .8, r.uniform(.07, .13), RUSTY, .95, n=6, off=.0066); stroke(a, pl, u - .03, t + .03, ln * .5, .03, "#6E3F22", .9, n=4, soft=False, off=.0072)
            for _k in range(3):
                pad(a, pl, u + r.normal(0, .05), t + r.uniform(.06, .25), r.uniform(.03, .06), r.uniform(.02, .04), .018, 7)
    if foot:                                                                      # 墙脚：潮气往上返，绿里带褐
        for u in np.arange(.2, L, .42):
            blot(a, pl, u + r.normal(0, .1), h - r.uniform(-.05, .28), r.uniform(.28, .75), r.uniform(.20, .62), (ALGAE, "#6B7549", "#6F6A58")[int(r.integers(3))], r.uniform(.45, .72), m=10, off=.0048)
        for _ in range(int(L * 1.6)):
            pad(a, pl, r.uniform(.1, L - .1), h - r.uniform(.0, .16), r.uniform(.06, .16), r.uniform(.035, .08), .03, 8)
    a.clip, a.rng = None, keep


def ladder(a, p, yaw, z0, z1, cage=2.3):
    """检修梯：两根扁钢、一档档圆钢，两米多以上罩着护笼；踩磨亮的踏棍，脚下带锁的挡板。局部 −Y 朝外。"""
    r = a.rng
    with a.at((p[0], p[1], 0), yaw):
        for x in (-.21, .21):
            a.put(box(x - .006, x + .006, -.235, -.175, z0, z1, "b", .4), "steel", "#A3A8A6", .02)
            for z in np.arange(z0 + .5, z1, 1.6):
                a.put(box(x - .02, x + .02, -.20, .02, z - .025, z + .025, "k", .3), "steel", "#8D9391", .02)
        for z in np.arange(z0 + .28, z1 - .05, .30):
            rod(a, [(-.21, -.205, z), (.21, -.205, z)], .011, "steel", "#BDC1BD", 6)
        t = np.linspace(-.35, pi + .35, 9)
        hoops = np.arange(max(z0 + cage, z0 + .5), z1 + .01, .75)
        for z in hoops:
            a.put(K.tube(np.stack([.34 * np.cos(t), -.30 - .36 * np.sin(t), np.full(9, z)], 1), .010, 4, caps=False), "steel", "#A3A8A6", .02, smooth=True)
        if len(hoops) > 1:
            for k in (1, 3, 5, 7):
                a.put(box(.34 * cos(t[k]) - .012, .34 * cos(t[k]) + .012, -.30 - .36 * sin(t[k]) - .004, -.30 - .36 * sin(t[k]) + .004, hoops[0], hoops[-1], "", .3), "steel", "#A3A8A6", .02)
        a.put(box(-.24, .24, -.262, -.250, z0 + .1, z0 + 1.75, "", .4), "steel", "#C9A23C", .03); a.put(box(.10, .16, -.285, -.262, z0 + .95, z0 + 1.05, "", .5), "steel", "#5F6466", 0)
        pic(a, "care", Pl((-.20, -.2625, z0 + 1.62), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .40, 0, .13, .002)


class Path:
    """一条折线路径：P 是 (x, y, z)，v 往右（+X 侧）为正，转角处按角平分线对齐，侧面都是平的。"""

    def __init__(self, P):
        self.P = np.asarray(P, float)
        d = unit(np.diff(self.P[:, :2], axis=0))
        n = np.stack([d[:, 1], -d[:, 0]], 1)
        m = unit(np.concatenate([n[:1], n[:-1] + n[1:], n[-1:]]))
        c = np.concatenate([[1.0], np.sum(m[1:-1] * n[:-1], 1), [1.0]])
        self.m, self.n, self.d = m / c[:, None], n, d
        self.arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.P, axis=0), axis=1))]

    def at(self, i, v, z):
        return np.array([*(self.P[i, :2] + v * self.m[i]), self.P[i, 2] + z])

    def lie(self, s, v=0.0, z=0.0):
        """沿线里程 s 处的点和朝向（路径方向与 +Y 的夹角，右偏为负）。"""
        i = int(np.clip(np.searchsorted(self.arc, s) - 1, 0, len(self.P) - 2))
        q = (s - self.arc[i]) / (self.arc[i + 1] - self.arc[i])
        return self.at(i, v, z) * (1 - q) + self.at(i + 1, v, z) * q, math.atan2(-self.d[i, 0], self.d[i, 1])


def sweep(a, pt, sec, mat, col, i0=0, i1=None, k=None, wear=0.0, smooth=False, caps=(False, False), occ=.7, ku=None):
    """截面 sec=[(v, z)] 沿路径拉伸；走向的右手边是外面（闭合截面按逆时针给，顶面从右往左、左侧面从上往下）。k：每个截面点的明暗。"""
    i1 = len(pt.P) - 1 if i1 is None else i1
    sec = [tuple(map(float, q)) for q in sec]
    m, n = i1 - i0 + 1, len(sec)
    s = np.r_[0, np.cumsum([math.dist(p, q) for p, q in zip(sec[:-1], sec[1:])])]
    V = np.array([pt.at(i, v, z) for i in range(i0, i1 + 1) for v, z in sec])
    F, uv = [], []
    for i in range(m - 1):
        for j in range(n - 1):
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
            uv += [(pt.arc[i0 + i], -s[j]), (pt.arc[i0 + i + 1], -s[j]), (pt.arc[i0 + i + 1], -s[j + 1]), (pt.arc[i0 + i], -s[j + 1])]
    kk = np.tile(np.ones(n) if k is None else np.asarray(k, float), m) * (1 + .07 * nz(V[:, 0] + V[:, 1] * .7, V[:, 2] * 2 + V[:, 1] * .3, .5, n % 7))
    a.put(K.Piece(V, F, np.full(len(F), wear), np.array(uv)), mat, col, 0, k=kk, smooth=smooth, occ=occ)
    for e, i in ((0, i0), (1, i1)):
        if caps[e]:
            P = [pt.at(i, v, z) for v, z in sec]
            P = P[:-1] if np.allclose(P[0], P[-1]) else P
            a.put(poly(P if e == 0 else P[::-1]), mat, col, 0, k=np.full(len(P), .9), occ=.5)


def side(pt, i, p, q, col=CON, mat="con", s0=0.0):
    """路径第 i 段上截面边 p→q 那一面 → 贴痕迹的平面；t 从高的一头往下量。"""
    hi, lo = (p, q) if p[1] >= q[1] else (q, p)
    A, B, C = pt.at(i, *hi), pt.at(i + 1, *hi), pt.at(i, *lo)
    d, u = unit(C - A), unit(B - A)
    e = np.array([q[0] - p[0], q[1] - p[1]])
    nn = np.array([e[1], -e[0]]) / np.linalg.norm(e)
    N = np.array([*(nn[0] * pt.n[i]), nn[1]])
    g = 1 if hi is p else -1
    return Pl(A, u, d, N, lambda x, t: (pt.arc[i] + x, -(s0 + g * t)), col, mat), float(np.linalg.norm(B - A)), float(np.linalg.norm(C - A))


def settle(a, coll, others=(), dist=1.3, strength=.9, floor=False, sharp=40, walk=None):
    """同 m13_ways.settle，多一样：烘遮蔽时看得见别的物体。贴面的痕迹照它底下那一点取遮蔽，淡到零的地方和底色一模一样。"""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    thin = a.__dict__.get("thin", set())
    core = T.Asm(a.name + "_core", 0)
    body = [i for i in range(len(a.V)) if i not in thin]
    off = np.r_[0, np.cumsum([len(v) for v in a.V])]
    for k in ("V", "T", "uv", "c", "w", "m", "s", "sw", "nr", "og"):
        setattr(core, k, [getattr(a, k)[i] for i in body])
    n = 0
    for i in body:
        core.L.append(a.L[i] - off[i] + n)
        n += len(a.V[i])
    ob = core.to_object(core.name, coll, M.list)
    bpy.context.view_layer.update()
    K.bake_occ(ob, dist=dist, rays=40, floor=floor, others=[o for o in others if o], strength=strength)
    me = ob.data
    v = np.empty(len(me.vertices), np.float32)
    me.attributes["occ"].data.foreach_get("value", v)
    v *= np.concatenate(core.og)
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    for keys, f in ((T.LIT, .25), (("cloth",), .35), (("plant",), .6)):
        slot = {M.idx[k] for k in keys if k in M.idx}
        ii = [q for t in np.nonzero(np.isin(mi, list(slot)))[0] for q in me.polygons[int(t)].vertices]
        if ii:
            v[np.unique(ii)] *= f
    occ = np.zeros(off[-1], np.float32)
    n = 0
    for i in body:
        occ[off[i]:off[i + 1]] = v[n:n + len(a.V[i])]
        n += len(a.V[i])
    if thin:
        co, polys = [q.co.copy() for q in me.vertices], [tuple(q.vertices) for q in me.polygons]
        tree = BVHTree.FromPolygons(co, polys)
        for i in thin:
            for k, q in enumerate(a.V[i]):
                hit = tree.find_nearest(K.Vector(q))
                f = polys[hit[2]]
                occ[off[i] + k] = float(np.dot(poly_3d_calc([co[g] for g in f], hit[0]), v[list(f)]))
    bpy.data.objects.remove(ob)
    ob = a.done(coll, (0, 0, 0), occ=None, sharp=sharp)
    at_ = ob.data.attributes.get("occ") or ob.data.attributes.new("occ", "FLOAT", "POINT")
    at_.data.foreach_set("value", occ)
    if walk is not None:
        ob["walk"] = walk
    print("   %-10s %6d 面" % (ob.name, K.tris_of(ob)), flush=True)
    return ob


def sbox(r, *q):
    """小金属件：六个面的盒，不倒角，省顶点。参数排法和 cbox 一样。"""
    return box(*q[:6], "", .5, r)


NC = {}


def solid(coll, tag, x0, x1, y0, y1, z0, z1, yaw=0.0, c=(0, 0)):
    """碰撞盒。x、y 是以 c 为原点、转过 yaw 的局部范围。"""
    NC[tag] = NC.get(tag, 0) + 1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    T.put_col(coll, tag, NC[tag], (c[0] + mx * cos(yaw) - my * sin(yaw) - mx, c[1] + mx * sin(yaw) + my * cos(yaw) - my, 0), x0, x1, y0, y1, z0, z1)
    bpy.data.objects["COL_%s_%d" % (tag, NC[tag])].rotation_euler = (0, 0, yaw)


def walk(coll, tag, polys):
    NC["w" + tag] = NC.get("w" + tag, 0) + 1
    T.put_walk(coll, tag, NC["w" + tag], (0, 0, 0), polys)


# ============================================================================ 小件
def tactile(a, x0, x1, y0, y1, z, yaw=0.0, c=(0, 0)):
    """点字砖：黄色，30 厘米一块，一块二十五个圆点。"""
    r = a.rng
    with a.at((c[0], c[1], 0), yaw):
        nx, ny = int(round((x1 - x0) / .30)), int(round((y1 - y0) / .30))
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + i * .30, y0 + j * .30
                cc = ["#D9B445", "#D2AB3C", "#DDBC55", "#C9A544"][int(r.integers(4))]
                a.put(box(x + .004, x + .296, y + .004, y + .296, z, z + .010, "b", .5), "trim", cc, .03)
                P = [(x + .03 + .06 * p, y + .03 + .06 * q) for p in range(5) for q in range(5)]
                V = np.array([(u + e * w, v + g * w, z + h) for u, v in P for w, h in ((.017, .010), (.010, .0155)) for e, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                F = [(8 * k + e, 8 * k + (e + 1) % 4, 8 * k + 4 + (e + 1) % 4, 8 * k + 4 + e) for k in range(25) for e in range(4)] + [(8 * k + 4, 8 * k + 5, 8 * k + 6, 8 * k + 7) for k in range(25)]
                a.put(K.Piece(V, F, [.5] * 100 + [.7] * 25).box_uv(), "trim", cc, .03, smooth=True)


def lamp(a, coll, tag, p, h, yaw=0.0, reach=1.05, base="plate", glow=None, glowr=5.2):
    """高杆灯：细钢管、短弯臂、扁平灯头朝局部 +X；杆上有检修口、号码牌、抱箍。base=bracket 时杆脚是挂在栏板外侧的锥形托。"""
    r = a.rng
    x, y, z = p
    with a.at((x, y, z), yaw):
        g = "#B7BDBE"
        a.put(K.lathe([(.086, 0), (.084, .9), (.074, h * .5), (.052, h - .30)], 12), "rubber", g, 0, smooth=True, k=np.tile(1 + .05 * np.sin(np.arange(12) * 1.7), 4))
        t = np.linspace(0, pi / 2, 6)
        rod(a, [(.30 * (1 - cos(q)), 0, h - .32 + .30 * sin(q)) for q in t] + [(reach - .25, 0, h + .01)], .040, "rubber", g, 8, True)
        S_ = [(reach - .42, .10, .040), (reach - .30, .15, .055), (reach + .20, .17, .060), (reach + .46, .13, .035)]                    # 扁灯头：下面平、上面微鼓
        V = [(u, q * w, h + zz) for u, w, d in S_ for q, zz in ((-1, -.035), (1, -.035), (.92, d * .6), (.45, d + .03), (-.45, d + .03), (-.92, d * .6))]
        F = [(i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j) for i in range(3) for j in range(6)] + [(5, 4, 3, 2, 1, 0), (18, 19, 20, 21, 22, 23)]
        a.put(K.Piece(V, [f[::-1] for f in F], [.3] * 20).box_uv(), "rubber", "#D6D8D3", 0)
        a.put(K.Piece([(reach - .26, -.12, h - .040), (reach + .36, -.11, h - .040), (reach + .36, .11, h - .040), (reach - .26, .12, h - .040)], [(3, 2, 1, 0)]).box_uv(), "shine", "#FFFFFF", 0)
        a.put(sbox(r, -.045, .045, -.098, -.080, .55, .90, .006), "rubber", "#949B9D", 0)
        a.put(box(-.11, .11, -.095, -.088, 1.55, 1.71, "k", .3), "rubber", "#C9CDCB", 0)
        pic(a, "tag", Pl((-.105, -.096, 1.705), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .21, 0, .15, .003)
        for q in (1.50, 1.76):
            a.put(K.lathe([(.090, q), (.094, q + .005), (.094, q + .03), (.088, q + .035)], 12), "rubber", "#8F9698", 0, smooth=True)
        for q in range(5):                                                        # 杆脚往上的锈和擦痕
            u = r.uniform(0, TAU)
            a.put(poly([(.0885 * cos(u + e), .0885 * sin(u + e), zz) for e, zz in ((-.12, .02), (.12, .02), (.05, r.uniform(.15, .45)))]), "rubber", "#8C6A50", .05)
        if base == "plate":
            a.put(cbox(r, -.20, .20, -.20, .20, -.02, .035, .008), "rubber", "#8E9597", 0)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                a.put(K.lathe([(.020, .03), (.018, .062), (.001, .064)], 6).move(u * .145, v * .145, 0), "rubber", "#A8AEAF", 0)
                a.put(poly([(u * .06, v * .06, .035), (u * .16, v * .16, .035), (u * .06, v * .06, .24)]), "rubber", "#A2A9AB", 0); a.put(poly([(u * .06, v * .06, .24), (u * .16, v * .16, .035), (u * .06, v * .06, .035)]), "rubber", "#A2A9AB", 0)
        else:
            a.put(K.lathe([(.05, -.62), (.10, -.55), (.25, -.10), (.25, -.02), (.10, .0), (.086, .02)], 12), "con", CON, .02, smooth=True)
            a.put(cbox(r, .05, .42, -.13, .13, -.30, -.04, .02), "con", CON, .02)
    solid(coll, tag, -.10, .10, -.10, .10, z - (.6 if base != "plate" else 0), z + h, yaw, (x, y))
    T.mark(coll, "lantern_%s" % tag, tuple(glow) if glow is not None else (x + reach * cos(yaw), y + reach * sin(yaw), z + 2.6), 0.0, reach=glowr)


def signpost(a, coll, tag, x, y, z, n, w, h, z0, yaw=0.0, two=False, lit=False, back="#9BA2A4", posts=None):
    """立杆的牌子：背板、包边、抱箍，正面朝局部 −Y。"""
    with a.at((x, y, z), yaw):
        for s in (posts if posts is not None else ((-w * .32, w * .32) if two else (0,))):
            rod(a, [(s, 0, -.1), (s, 0, z0 + h + .03)], .030, "rubber", "#B4BABB", 9, True)
            a.put(K.lathe([(.034, z0 + h + .03), (.030, z0 + h + .045), (.001, z0 + h + .05)], 8).move(s, 0, 0), "rubber", "#8F9698", 0)
            a.put(K.lathe([(.075, 0), (.070, .03), (.034, .05)], 9).move(s, 0, 0), "con", CON, .03)
            for q in (.22, .78):
                a.put(box(s - .045, s + .045, -.036, .036, z0 + h * q - .018, z0 + h * q + .018, "", .3), "rubber", "#8F9698", 0)
        a.put(cbox(a.rng, -w / 2, w / 2, -.052, -.034, z0, z0 + h, .006), "rubber", back, 0)
        pic(a, n, Pl((-w / 2, -.052, z0 + h), (1, 0, 0), (0, 0, -1), (0, -1, 0)), .008, w - .008, .008, h - .008, .003, "boardlit" if lit else "board")
    solid(coll, tag, -.06 if not two else -w / 2, .06 if not two else w / 2, -.06, .06, z, z + z0 + h, yaw, (x, y))


def leaf(a, p, L=None, cols=("#9A6B3C", "#B5803F", "#7E5A38", "#C29A4B", "#8C7A45", "#A5583A")):
    """一片落叶：中间折一道，躺在地上。"""
    r = a.rng
    L = L or r.uniform(.045, .095)
    t, w, lift = r.uniform(0, TAU), L * r.uniform(.24, .34), r.uniform(.002, .014)
    d, n = A3(cos(t), sin(t), 0), A3(-sin(t), cos(t), 0)
    p = A3(*p)
    V = [p - d * L * .5, p - n * w + A3(0, 0, lift), p + d * L * .5 + A3(0, 0, lift * .6), p + n * w + A3(0, 0, lift * .7)]
    a.put(K.Piece(V, [(0, 1, 2), (0, 2, 3)]), "plant", pick_c(r, cols), .08, nrm=np.tile([0, 0, 1.0], (4, 1)), occ=.2)


def cone(a, x, y, z=0.0, lean=0.0):
    with a.at((x, y, z), a.rng.uniform(0, 6), None):
        a.put(cbox(a.rng, -.18, .18, -.18, .18, 0, .035, .008), "rubber", "#3E4144", .02)
        P = [(.135, .035), (.108, .20), (.104, .22), (.080, .37), (.076, .39), (.032, .66), (.028, .69), (.001, .692)]
        for i, c in enumerate(("#D9542E", "#D9542E", "#F0EEE6", "#D9542E", "#D9542E", "#D9542E", "#D9542E")):
            a.put(K.lathe(P[i:i + 2], 11), "rubber", c, .01, smooth=True)


def bike(a, x, y, z, yaw, c, lean=.12):
    """自行车：两只辐条轮、弯梁、车把、前筐。局部 +X 是车头。"""
    R0 = K.rot(0, 0, yaw) @ K.rot(lean, 0, 0)
    g = np.linspace(0, TAU, 17)
    with a.at((x, y, z), R=R0):
        for q in (-.52, .52):
            a.put(K.tube(np.stack([q + .33 * np.cos(g), 0 * g, .34 + .33 * np.sin(g)], 1), .017, 5, caps=False, up=(0, 1, 0)), "rubber", "#37393B", 0, smooth=True)
            a.put(K.tube(np.stack([q + .305 * np.cos(g), 0 * g, .34 + .305 * np.sin(g)], 1), .008, 3, caps=False, up=(0, 1, 0)), "rubber", "#C9CDCB", 0, smooth=True)
            for i in range(9):
                t = i * TAU / 9 + .2
                a.put(box(0, .30, -.0022, .0022, -.0022, .0022, "lr").turn(K.rot(0, -t, 0)).move(q, .010 * (-1) ** i, .34), "rubber", "#D2D5D2", 0)
            t = np.linspace(.25, 2.7, 7)
            for s in (-1, 1):
                a.put(K.sheet(lambda u, v: np.stack([q + (.365 + .004 * s) * np.cos(.25 + 2.45 * u), (v - .5) * .056, .34 + (.365 + .004 * s) * np.sin(.25 + 2.45 * u)], 1), 7, 1, 1, .05, flip=s > 0), "rubber", c, 0, smooth=True)
        for P, rr in (([(.36, 0, .80), (.05, 0, .46), (-.10, 0, .30)], .020), ([(.38, 0, .68), (.0, 0, .36), (-.10, 0, .30)], .014), ([(-.10, 0, .30), (-.20, 0, .74), (-.21, 0, .82)], .016), ([(-.52, 0, .34), (-.10, 0, .30)], .011), ([(-.52, 0, .34), (-.19, 0, .64)], .010), ([(.33, 0, .97), (.38, 0, .76), (.52, 0, .34)], .015),
                      ([(-.24, 0, .62), (-.72, 0, .68)], .008)):
            rod(a, P, rr, "rubber", c, 6, True)
        rod(a, [(.10, -.27, .98), (.28, -.22, 1.01), (.33, 0, .97), (.28, .22, 1.01), (.10, .27, .98)], .010, "rubber", "#C9CDCB", 6, True)
        for s in (-1, 1):
            rod(a, [(.20, s * .245, .996), (.09, s * .272, .978)], .016, "rubber", "#4A3A32", 6, True)
        a.put(cbox(a.rng, -.33, -.08, -.075, .075, .82, .88, .02), "cloth", "#3E3530", 0)
        B_ = [[(.40, -.16, .98), (.72, -.16, .98), (.72, .16, .98), (.40, .16, .98)], [(.44, -.12, .74), (.66, -.12, .74), (.66, .12, .74), (.44, .12, .74)]]                          # 前筐：铁丝编的
        for k in range(5):
            q = k / 4
            L_ = [A3(*u) * (1 - q) + A3(*v) * q for u, v in zip(*B_)]
            for e in range(4):
                bar(a, L_[e], L_[(e + 1) % 4], .006 if k else .012, None, "rubber", "#A9AFAF", caps=False)
        for e in range(4):
            for q in (0, .33, .66):
                P0, P1 = [A3(*B[e]) * (1 - q) + A3(*B[(e + 1) % 4]) * q for B in B_]
                bar(a, P0, P1, .005, None, "rubber", "#A9AFAF", caps=False)
        bar(a, (-.12, .02, .28), (-.20, .16, .015), .012, None, "rubber", "#8F9698")


# ============================================================================ 长台阶
def stair(coll, near):
    a = T.Asm("Stair", 1611)
    r = a.rng
    for i, y in enumerate(RY):
        z0, z1 = R_ * i, R_ * (i + 1)
        dep = (LAND if i == N1 - 1 else D_) if i < N1 + N2 - 1 else 0
        old = i < 3                                                               # 最下面三级是现浇的老台阶：没有防滑条，磨圆了，发黄长苔
        for s in (-1, 1):
            x0, x1 = (-CW, -RW) if s < 0 else (RW, CW)
            u0 = 1.28 * int(r.integers(2)) + (.015 if s < 0 else .0)
            v = ROW * int(r.integers(16))
            if old:
                c = pick_c(r, ["#A79C84", "#B0A68E", "#9C937C"])
                a.put(cbox(r, x0 - (.0 if s > 0 else .03), x1 + (.03 if s > 0 else .0), y - .01, y + D_ + .05, z0 - .3, z1 - .002 * i, .022, .004, .9), "con", c, .02)
                pl = Pl((x0, y - .012, z1 - .02), (1, 0, 0), (0, 0, -1), (0, -1, 0), col=c)
                for _ in range(5):
                    drips(a, pl, r.uniform(.1, 1.15), 0, r.uniform(.05, .12), r.uniform(.05, .2), MOLD if r.random() < .5 else DAMP, .7, 2)
                for _ in range(5):
                    pad(a, pl, r.uniform(.05, 1.2), .135, r.uniform(.03, .12), r.uniform(.006, .016), .010, 7, cols=("#7A8450", "#8A8D5C", "#6B7646", "#8F8A5E"))
                continue
            a.put(quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), [(u0, v), (u0 + 1.25, v), (u0 + 1.25, v + ROW), (u0, v + ROW)]), "riser", "#EADFC9", .025, occ=.30)
            if dep:
                v = ROW * 4 * int(r.integers(4))
                w = min(dep, D_)
                a.put(quad((x0, y - .012, z1), (x1, y - .012, z1), (x1, y + w, z1), (x0, y + w, z1), [(u0, v), (u0 + 1.25, v), (u0 + 1.25, v + ROW * 4), (u0, v + ROW * 4)]), "tread", "#DED4C0", .025, occ=.30)
                a.put(quad((x0, y - .012, z1 - .035), (x1, y - .012, z1 - .035), (x1, y - .012, z1), (x0, y - .012, z1), [(u0, v), (u0 + 1.25, v), (u0 + 1.25, v + .02), (u0, v + .02)]).box_uv(), "rubber", "#5A5751", 0, occ=.2)      # 踏板探出来的一线
                a.put(quad((x1, y - .012, z1 - .035), (x0, y - .012, z1 - .035), (x0, y, z1 - .035), (x1, y, z1 - .035)).box_uv(), "con", DEEP, 0, occ=.2)
                for q in (.045, .105):                                            # 铝条里嵌着黑胶条：两边各露一线磨亮的金属
                    cc = pick_c(r, ["#C9CCC8", "#BFC2BE", "#D6D7D1"])
                    a.put(quad((x0 + .02, y + q - .027, z1 + .0030), (x1 - .02, y + q - .027, z1 + .0030), (x1 - .02, y + q + .027, z1 + .0030), (x0 + .02, y + q + .027, z1 + .0030)).box_uv(), "steel", cc, .04, occ=.1)
                    a.put(box(x0 + .024, x1 - .024, y + q - .017, y + q + .017, z1, z1 + .0062, "blr", .3), "rubber", pick_c(r, ["#43423F", "#4C4A46", "#3B3A38"]), .04, occ=.2)
                a.put(quad((x0, y - .013, z1 - .012), (x1, y - .013, z1 - .012), (x1, y + .006, z1 + .0022), (x0, y + .006, z1 + .0022)).box_uv(), "con", "#EFE8D8", .03, occ=.1)       # 前沿踩圆了，发亮
                lip = Pl((x0, y - .012, z1), (1, 0, 0), (0, 0, -1), (0, -1, 0), col="#EADFC9", mat="con")
                tread = Pl((x0, y + w, z1), (1, 0, 0), (0, -1, 0), (0, 0, 1), col="#DED4C0", mat="con")
                if r.random() < .34:                                              # 磕掉的一角：露出骨料，边是清楚的
                    u = (.05, 1.20, r.uniform(.2, 1.05))[int(r.integers(3))]
                    q = r.uniform(.035, .085)
                    blot(a, lip, u, .02, q, .030, "#8F8570", .95, m=8, crisp=.95, off=.0022); blot(a, tread, u, w + .004, q * .9, .024, "#9A8F79", .95, m=8, crisp=.95, off=.0078)
                for _ in range(int(r.integers(0, 4))):                            # 踩黑的口香糖
                    g = np.arange(6) * TAU / 6 + r.uniform(0, 1)
                    u, t, q = r.uniform(.08, 1.18), r.uniform(.06, w - .18), r.uniform(.010, .021)
                    W.skin(a, tread, np.stack([u + q * np.cos(g), t + q * r.uniform(.7, 1.1) * np.sin(g)], 1), np.full(6, .9), [tuple(range(6))], ("#4E4B45", "#5C5850", "#77726A")[int(r.integers(3))], .0040)
    # 中段平台：两列台阶之间铺平
    ys, z = (RY[N1 - 1] + D_, RY[N1]), R_ * N1
    for x0, x1 in ((-CW, -RW), (RW, CW)):
        V = [(x0, ys[0], z), (x1, ys[0], z), (x1, ys[1], z), (x0, ys[1], z)]
        a.put(quad(*V, [(p[0] + 3, p[1]) for p in V]), "con", WARM, 0, occ=.5)
    top = Pl((0, 0, z), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u + 3, -t), WARM)
    for x in (-1.0, 1.0):
        blot(a, top, x, -(ys[0] + .5), .42, .30, DAMP, .5); crack(a, top, x - .3, -(ys[0] + .9), .7, r.uniform(-1, 1), .006, lime=False)
    # 推行坡：压着踏步前沿的一条粗面斜板，两侧露出一个个小三角
    SL = [(Y0 - D_, 0.0), (RY[N1 - 1], R_ * N1), (RY[N1] - D_, R_ * N1), (YT, H)]
    rc = "#BDB39E"
    for (ya, za), (yb, zb) in zip(SL[:-1], SL[1:]):
        n = max(1, int(round((yb - ya) / 1.5)))
        ys = np.linspace(ya, yb, n + 1)
        X_ = np.array([-RW, -RW + .02, -.12, .12, RW - .02, RW])
        dz = np.array([0, .012, .010, .010, .012, 0])
        V = np.array([(x, y, za + (zb - za) * (y - ya) / (yb - ya) + d) for y in ys for x, d in zip(X_, dz)])
        F = [(j * 6 + i, j * 6 + i + 1, j * 6 + 7 + i, j * 6 + 6 + i) for j in range(n) for i in range(5)]
        k = 1 + .10 * nz(V[:, 0] * 2, V[:, 1], 1.1, 3) + .06 * nz(V[:, 0] * 5, V[:, 1], .4, 5)
        a.put(K.Piece(V, F, [.5, 0, 0, 0, .5] * n, np.array([(V[i][0] + 1.6, V[i][1]) for f in F for i in f])), "con", rc, 0, k=k, occ=.4)
        s = (zb - za) / (yb - ya)
        for x, e in ((-RW, -1), (RW, 1)):
            V = [(x, ya, za), (x, yb, zb), (x, yb, zb - .16), (x, ya, za - .16)]
            a.put(poly(V if e < 0 else V[::-1]), "con", "#A39C8C", 0, occ=.4)
        pl = Pl((0, yb, zb + .0115), (1, 0, 0), (0, -1, -s), (0, -s, 1), lambda u, t, yb=yb: (u + 1.6, yb - t), rc)
        L_ = math.hypot(yb - ya, zb - za)
        for _ in range(int(L_ * 1.3)):                                            # 轮子磨出来的两道、滴水的暗斑
            stroke(a, pl, r.uniform(-.22, .22), r.uniform(0, L_ - .8), r.uniform(.4, 1.5), r.uniform(.03, .10), ("#8E8778", "#D8D2C5", DAMP)[int(r.integers(3))], r.uniform(.35, .65), n=4)
        for t in np.arange(1.9, L_ - .5, 2.4):
            seam(a, pl, -.33, t, .33, t, .012, .6)
    # 两侧边梁、下面的板
    ST = [Y0 - .15, Y0 + 2.4, RY[N1 - 1] - 6, RY[N1 - 1], RY[N1] - D_, RY[N1] + 5, RY[N1] + 11, YT + .30]
    pt = Path([(0, y, float(nose(y))) for y in ST])
    for s in (-1, 1):
        E_ = [(1.555, -.55), (1.62, -.75), (1.92, -.75), (1.92, .10), (1.89, .145), (1.63, .145), (1.60, .11), (1.60, -.18)]
        E_ = E_ if s > 0 else [(-v, zz) for v, zz in E_][::-1]
        sweep(a, pt, E_, "con", CON, wear=0, k=[.85, .85, .92, 1.03, 1.06, 1.06, 1.0, .9] if s > 0 else [.9, 1.0, 1.06, 1.06, 1.03, .92, .85, .85])
        for i in range(len(ST) - 1):
            pq = ((1.92, -.75), (1.92, .10)) if s > 0 else ((-1.92, .10), (-1.92, -.75))
            pl, L_, h_ = side(pt, i, *pq, CON, s0=1.0 if s < 0 else 1.85)
            for _ in range(int(L_ * .8)):
                drips(a, pl, r.uniform(.1, L_ - .1), .0, r.uniform(.2, .75), r.uniform(.08, .25), MOLD if r.random() < .6 else SOOT, r.uniform(.45, .8), 2)
            tq = ((1.89, .145), (1.63, .145)) if s > 0 else ((-1.63, .145), (-1.89, .145))
            pt_, L_, h_ = side(pt, i, *tq, CON)
            for _ in range(int(L_ * .8)):
                blot(a, pt_, r.uniform(.2, L_ - .2), .13, r.uniform(.10, .35), .10, (MOLD, ALGAE, "#8E5C3A")[int(r.integers(3))], r.uniform(.35, .6), m=8)
    i2 = 3
    sweep(a, pt, [(-1.58, -.56), (1.58, -.56)], "con", DEEP, i0=i2, k=[.8, .8], occ=.5)
    # 实心段：侧墙、端墙
    zb = lambda y: float(nose(y)) - .74
    for s in (-1, 1):
        y0 = Y0 + 2.3
        L_ = SOLID - y0
        f = lambda u, s=s: 3.0 - (nose(y0 + u if s > 0 else SOLID - u) - .74)
        O, U = ((1.85, y0, 3.0), (0, 1, 0)) if s > 0 else ((-1.85, SOLID, 3.0), (0, -1, 0))
        pl = face(a, O, U, (s, 0, 0), L_, 3.12, "#B7B1A3", top=lambda u, f=f: np.minimum(f(u), 3.05), seed=11 + s)
        aging(a, pl, L_, 3.02, lambda u, f=f: min(float(f(u)), 2.98), busy=1.2, moss=.9)
        if s < 0:                                                                 # 点检口的小铁门
            with a.at((-1.862, -17.4, 0), -pi / 2):
                a.put(cbox(r, -.42, .42, -.03, .0, .12, 1.42, .008), "rubber", "#7E8B86", .02); a.put(cbox(r, -.36, .36, -.045, -.028, .18, 1.36, .006), "rubber", "#8B9892", .02)
                for q in (.35, 1.15):
                    a.put(sbox(r, -.41, -.34, -.062, -.03, q, q + .10, .006), "rubber", "#5F6A66", 0)
                rod(a, [(.24, -.05, .74), (.24, -.085, .74), (.24, -.085, .88), (.24, -.05, .88)], .010, "rubber", "#C9CDCB", 6)
                q = Pl((-.36, -.045, 1.36), (1, 0, 0), (0, 0, -1), (0, -1, 0), col="#8B9892", mat="rubber")
                for _ in range(6):
                    stroke(a, q, r.uniform(.05, .67), r.uniform(.0, .5), r.uniform(.2, .6), r.uniform(.03, .08), "#84553A", .7)
    pl = face(a, (1.84, SOLID, float(nose(SOLID)) - .55), (-1, 0, 0), (0, 1, 0), 3.68, float(nose(SOLID)) - .50, "#A8A294", seed=15)
    aging(a, pl, 3.68, float(nose(SOLID)) - .50, busy=1.3)
    # 栏板、扶手
    fence(a, coll)
    raillights(a, lambda y, v: ((v, y, float(nose(y))), 0.0), RAILA, 1.70)
    # 起步处的端墩
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.56, s * 2.10))
        P = [(x0, Y0 - 1.55, -.3), (x1, Y0 - 1.55, -.3), (x1, Y0 - .10, -.3), (x0, Y0 - .10, -.3)]
        zt = (.62, .62, .98, .98)
        c = "#A2937A" if s < 0 else "#A9A191"
        V = P + [(p[0], p[1], z_) for p, z_ in zip(P, zt)] + [(p[0] + (.03 if p[0] == x0 else -.03), p[1] + (.03 if i < 2 else -.03), z_ + .03) for i, (p, z_) in enumerate(zip(P, zt))]
        F = [(k + j, k + (j + 1) % 4, k + 4 + (j + 1) % 4, k + 4 + j) for k in (0, 4) for j in range(4)] + [(8, 9, 10, 11)]
        a.put(K.Piece(V, F, [.2] * 4 + [.9] * 4 + [.3]).box_uv(r), "con", c, 0, k=np.r_[np.full(4, .8), np.full(4, 1.03), np.full(4, 1.08)], occ=.6)
        for O, U, N, L_ in (((x0, Y0 - 1.55, .62), (1, 0, 0), (0, -1, 0), .54), ((x0 if s > 0 else x1, Y0 - (1.55 if s < 0 else .1), .62), (0, 1 if s < 0 else -1, 0), (-s, 0, 0), 1.45), ((x1 if s > 0 else x0, Y0 - (1.55 if s > 0 else .1), .62), (0, 1 if s > 0 else -1, 0), (s, 0, 0), 1.45)):
            pl = Pl(O, U, (0, 0, -1), N, col=c)
            for _ in range(int(3 + L_ * 5)):
                drips(a, pl, r.uniform(.06, L_ - .06), 0, r.uniform(.2, .6), r.uniform(.08, .22), ("#7A5C3E", MOLD, DAMP)[int(r.integers(3))], r.uniform(.5, .85), 2)
            for _ in range(int(2 + L_ * 4)):
                blot(a, pl, r.uniform(.06, L_ - .06), .58, r.uniform(.06, .22), r.uniform(.04, .12), ALGAE, .7)
        solid(coll, "newel", x0, x1, Y0 - 1.55, Y0 - .10, -.4, .95)
    tactile(a, -1.5, 1.5, Y0 - 1.35, Y0 - .75, .046)
    # 桥墩
    for y in (-8.6, -1.2):
        zt = float(nose(y)) - .74
        n = 24
        with a.at((0, y, 0)):
            a.put(cbox(r, -1.88, 1.88, -.55, .55, zt - .62 - .14, zt + .13, .04, .006), "con", "#B4AEA0", 0, occ=.6)
            oval_pier(a, 1.15, .42, 0, zt - .70, "#ABA597")
        solid(coll, "pierS", -1.15, 1.15, y - .42, y + .42, -.5, zt - .7); solid(coll, "pierS", -1.88, 1.88, y - .55, y + .55, zt - .76, zt)
    # 碰撞与可站面
    for i, y in enumerate(RY):
        z = R_ * (i + 1)
        y1 = (y + (LAND if i == N1 - 1 else D_)) if i < N1 + N2 - 1 else y + .02
        if y1 - y > .1:
            walk(coll, "stair", [[(x0, y - .01, z), (x1, y - .01, z), (x1, y1, z), (x0, y1, z)] for x0, x1 in ((-CW - .04, -RW), (RW, CW + .04))])
    walk(coll, "slope", [[(-RW, p[0], p[1] + .01), (RW, p[0], p[1] + .01), (RW, q[0], q[1] + .01), (-RW, q[0], q[1] + .01)] for p, q in zip(SL[:-1], SL[1:])])
    ys = np.r_[np.arange(Y0, YT - .3, 1.2), YT + .35]
    for p, q in zip(ys[:-1], ys[1:]):
        zlo = -.5 if q < SOLID + .1 else float(nose(p)) - .75
        solid(coll, "body", -1.6, 1.6, p, q, zlo, float(nose(p)) - .30)
        for s in (-1, 1):
            solid(coll, "rail", *sorted((s * 1.60, s * 2.02)), p, q, zlo, float(nose(q)) + 1.0)
    return settle(a, coll, near, floor=True)


def pick_c(r, cols):
    return cols[int(r.integers(len(cols)))]


def raillights(a, at_, y0, v, end=None, z=.83):
    """扶手底下的小灯：灰色的壳、朝下的灯片，左右错开。位置要和 night() 里的光斑对得上。"""
    end = YT - .3 if end is None else end
    for s in (1, -1):
        for y in np.arange(y0 + (0 if s > 0 else RAILS / 2), end, RAILS):
            if end > YT and y < YT + .5:
                continue
            (x, y_, zz), yaw = at_(y, s * v)
            with a.at((x, y_, zz + z), yaw):
                a.put(box(-.030, .030, -.17, .17, -.012, .032, "", .4), "rubber", "#7F878A", .02, occ=.2); a.put(quad((-.022, .155, -.0128), (.022, .155, -.0128), (.022, -.155, -.0128), (-.022, -.155, -.0128)).box_uv(), "shine", "#FFFFFF", 0)
                a.put(quad(*[(-s * .0305, e * .150, q) for e, q in ((s, -.008), (-s, -.008), (-s, .016), (s, .016))]).box_uv(), "shine", "#FFFFFF", 0)


def oval_pier(a, hx, hy, z0, z1, c):
    """圆角墙式墩：表面一竖条一竖条深浅不同，墩脚发潮。"""
    r = a.rng
    n = 22
    zs = np.r_[z0 - .3, np.linspace(z0, z1, max(3, int((z1 - z0) / .9) + 1))]
    R_o = [R.oval(hx, hy, z, n) for z in zs]
    V = np.concatenate(R_o)
    per_ = np.r_[0, np.cumsum(np.linalg.norm(np.roll(R_o[0], -1, 0) - R_o[0], axis=1))]
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n)]
    U = np.array([(per_[i + (q in (1, 2))], zs[j + (q in (2, 3))]) for j in range(len(zs) - 1) for i in range(n) for q in range(4)])
    run = np.clip(r.normal(.4, .4, n), 0, 1)
    k = np.concatenate([1 - .26 * run * np.interp(z, [z0, z1 - 1.8, z1], [.35, .55, 1.0]) - .22 * np.exp(-max(z - z0, 0) / .45) + r.normal(0, .015, n) for z in zs])
    a.put(K.Piece(V, F, None, U), "con", c, 0, k=k, smooth=True, occ=.6)
    for _ in range(17):                                                           # 正面和背面的平处贴几道水痕
        s = (-1, 1)[int(r.integers(2))]
        pl = Pl((-hx * .72, s * hy * 1.0 + s * .004, z1), (1, 0, 0), (0, 0, -1), (0, s, 0), col=c)
        drips(a, pl, r.uniform(.1, hx * 1.35), .02, r.uniform(.5, min(3.4, z1 - z0 - .2)), r.uniform(.1, .34), (MOLD, DAMP, "#7A5C3E", SOOT)[int(r.integers(4))], r.uniform(.5, .85), 3)
    for s in (-1, 1):
        pl = Pl((-hx * .72, s * hy + s * .004, z1), (1, 0, 0), (0, 0, -1), (0, s, 0), col=c)
        for u in np.arange(.1, hx * 1.4, .34):
            blot(a, pl, u + r.normal(0, .06), z1 - z0 - r.uniform(-.02, .22), r.uniform(.22, .42), r.uniform(.18, .46), ALGAE if r.random() < .6 else "#6F6A58", r.uniform(.45, .7), m=9)
        for u in np.arange(.15, hx * 1.4, .55):
            for t in np.arange(.5, z1 - z0 - .3, .9):
                hole(a, pl, u, t, .020, drip=r.random() < .2)


def fence(a, coll):
    """两侧：外面一块块错台的预制栏板，里面立柱、一粗两细的钢管扶手，每隔一段一个抱箍。"""
    r = a.rng
    for s in (-1, 1):
        for j, y in enumerate(np.arange(Y0 + .25, YT - .3, 1.2)):                  # 栏板
            zc = float(nose(y + .6))
            c = pick_c(r, ["#D8CFBB", "#CEC5B1", "#DFD7C5", "#C7BEAA"])
            x0, x1 = sorted((s * 1.935, s * 2.005))
            a.put(cbox(r, x0, x1, y + .008, y + 1.192, zc - .34, zc + 1.02, .012, .003, .8), "con", c, .02, occ=.7)
            for x, N, U, O in ((s * 2.0065, (s, 0, 0), (0, s, 0), y if s > 0 else y + 1.2), (s * 1.9335, (-s, 0, 0), (0, -s, 0), y + 1.2 if s > 0 else y)):
                pl = Pl((x, O, zc + 1.0), U, (0, 0, -1), N, col=c)
                for k in range(2 if (N[0] > 0) == (s > 0) else 1):
                    drips(a, pl, r.uniform(.08, 1.1), 0, r.uniform(.2, .9), r.uniform(.07, .24), (MOLD, DAMP, SOOT)[int(r.integers(3))], r.uniform(.45, .8), 2, broad=k == 0)
                for q in (.14, 1.06):
                    hole(a, pl, q, .85, .018, drip=r.random() < .4)
            for q in (.14, 1.06):                                                 # 角铁和螺栓把栏板锁在边梁上
                a.put(sbox(r, *sorted((s * 1.86, s * 1.937)), y + q - .035, y + q + .035, float(nose(y + q)) + .13, float(nose(y + q)) + .26, .005), "rubber", "#8E9597", .03)
        ys = np.arange(Y0 + .10, YT + .05, 1.8)
        for y in ys:                                                              # 立柱
            z = float(nose(y))
            a.put(box(s * 1.755 - .030, s * 1.755 + .030, y - .007, y + .007, z + .13, z + .97, "b", .4), "rubber", "#9EA5A7", .02)
            a.put(sbox(r, s * 1.755 - .06, s * 1.755 + .06, y - .05, y + .05, z + .135, z + .155, .004), "rubber", "#868D8F", 0)
            for h_, x in ((.72, 1.695), (.46, 1.695)):
                a.put(box(*sorted((s * x, s * 1.76)), y - .012, y + .012, z + h_ - .012, z + h_ + .012, "", .3), "rubber", "#868D8F", 0)
        line = lambda h_, x, e0, e1: [(s * x, Y0 + e0, float(nose(Y0 + e0)) + h_), (s * x, RY[N1 - 1], R_ * N1 + h_), (s * x, RY[N1] - D_, R_ * N1 + h_), (s * x, YT, H + h_), (s * x, YT + e1, H + h_)]
        P = line(1.0, 1.755, -.25, .35)
        a.put(K.tube(P, .050, 10, up=(1, 0, 0)), "rubber", "#B9BCB7", 0, smooth=True, occ=.4)
        for h_ in (.72, .46):
            Q = line(h_, 1.675, -.35, .30)
            Q = [(s * 1.755, Q[0][1] - .05, Q[0][2] - .05), *Q, (s * 1.755, Q[-1][1] + .06, Q[-1][2])]
            a.put(K.tube(Q, .021, 7, up=(1, 0, 0)), "rubber", "#C2C4BF", 0, smooth=True, occ=.4)
        g = K.unit(A3(0, 1, .25))
        for y in np.arange(Y0 + 1.0, YT, 1.8):                                     # 抱箍：扶手一节节的接头
            z = float(nose(y)) + 1.0
            d = g if not (RY[N1 - 1] < y < RY[N1] - D_) else A3(0, 1, 0)
            c = A3(s * 1.755, y, z)
            a.put(K.tube([c - d * .055, c - d * .050, c + d * .050, c + d * .055], [.050, .056, .056, .050], 10, caps=False, up=(1, 0, 0)), "rubber", "#8B9294", 0, smooth=True)


# ============================================================================ 桥：步道桥和引道
PY = np.linspace(YT, 24.05, 11)
PED = Path([(float(pcx(y)), y, H) for y in PY])
QY = np.r_[np.linspace(-46, -18.5, 11), np.linspace(-18.5, 24.05, 22)[1:]]
QS = int(np.argmin(np.abs(QY + 18.5)))                                            # 引道从这一站往北是架空的
ROADP = Path([(float(rcx(y)), y, float(rz(y))) for y in QY])
HW, RWD = 1.60, 2.45                                                              # 步道、车道半宽


def parapet(a, pt, s, hw, out, hi, lo, c, i0=0, i1=None):
    """一侧栏墙：里面、顶、外面。"""
    q = [(hw, 0.0), (hw + .012, hi - .05), (hw + .04, hi), (hw + out - .04, hi), (hw + out, hi - .04), (hw + out, lo)]
    sec = [(-v, z) for v, z in q] if s < 0 else q[::-1]
    k = [.80, 1.0, 1.06, 1.05, 1.0, .93]
    sweep(a, pt, sec, "con", c, i0, i1, k=k if s < 0 else k[::-1], wear=0)
    return q


def grime(a, pt, s, hw, out, hi, lo, c, i0, i1, busy=1.0):
    r = a.rng
    for i in range(i0, i1):
        o = ((s * (hw + out), hi - .04), (s * (hw + out), lo))
        n_ = ((s * hw, 0.0), (s * (hw + .012), hi - .05))
        o, n_ = (o, n_) if s < 0 else (o[::-1], n_[::-1])
        a0 = .30 if s < 0 else .0
        pl, L_, h_ = side(pt, i, *o, c, s0=1.35 if s < 0 else hi - .04 - lo)
        a.clip = (.004, L_ - .004)
        seam(a, pl, L_ - .01, 0, L_ - .01, h_ - .01, .014, .85, stain="#3E3C37")  # 栏墙的伸缩缝
        for _ in range(int(L_ * 1.15 * busy)):
            drips(a, pl, r.uniform(.1, L_ - .1), 0, r.uniform(.25, h_ * .85), r.uniform(.08, .28), (MOLD, MOLD, DAMP, SOOT)[int(r.integers(4))], r.uniform(.45, .85), 3)
        for u in np.arange(.5, L_, 1.0):
            hole(a, pl, u, h_ * .72, .017, drip=r.random() < .35)
        if r.random() < .3:
            crack(a, pl, r.uniform(.3, L_ - .3), .1, h_ * .6, r.normal(0, .3))
        pl, L_, h_ = side(pt, i, *n_, c, s0=0 if s < 0 else 0)
        for _ in range(int(L_ * .75 * busy)):
            drips(a, pl, r.uniform(.1, L_ - .1), 0, r.uniform(.15, .55), r.uniform(.08, .22), DAMP if r.random() < .5 else MOLD, r.uniform(.4, .75), 2)
        for _ in range(int(L_ * .6 * busy)):
            blot(a, pl, r.uniform(.1, L_ - .1), h_ - r.uniform(0, .08), r.uniform(.12, .4), r.uniform(.05, .14), ALGAE if r.random() < .5 else "#7A7362", .6, m=8)
        a.clip = None


def toprail(a, pt, s, v, hi, i0, i1, step=1.0, h_=.16, r_=.030):
    """栏墙顶上的一根钢管和一排黑铁脚。"""
    P = [pt.at(i, s * v, hi + h_) for i in range(i0, i1 + 1)]
    a.put(K.tube(P, r_, 9), "rubber", GALV, 0, smooth=True, occ=.3)
    for q in np.arange(pt.arc[i0] + .3, pt.arc[i1], step):
        p, yaw = pt.lie(q, s * v, hi)
        with a.at(p, yaw):
            a.put(box(-.035, .035, -.09, .09, -.004, .014, "b", .3), "rubber", "#5D6466", 0)
            a.put(box(-.012, .012, -.05, .05, .01, h_ - .02, "b", .3), "rubber", "#6E7577", 0)


def pedway(coll, near):
    a = T.Asm("Footbridge", 1621)
    r = a.rng
    n = len(PED.P) - 1
    c = "#B1AA9D"
    for s in (-1, 1):
        parapet(a, PED, s, HW, .28, 1.04, -.38, c)
        grime(a, PED, s, HW, .28, 1.04, -.38, c, 0, n)
        toprail(a, PED, s, HW + .14, 1.04, 0 if s > 0 else 4, n)
        b = [(HW + .28, -.38), (HW + .235, -.40), (HW + .235, -.84), (HW, -.84), (HW, -.52), (.86, -.52), (.76, -1.30)]                                   # 浅色边梁、翼板、箱梁侧
        k = [.6, .55, 1.0, .95, .75, .62, .72]
        sweep(a, PED, [(-v, z) for v, z in b] if s < 0 else b[::-1], "con", PALE, k=k if s < 0 else k[::-1])
        for i in range(n):
            o = ((s * (HW + .235), -.40), (s * (HW + .235), -.84))
            pl, L_, h_ = side(PED, i, *(o if s < 0 else o[::-1]), PALE, s0=.05 if s < 0 else 2.3)
            for _ in range(int(L_ * 1.3)):
                drips(a, pl, r.uniform(.1, L_ - .1), 0, r.uniform(.12, .40), r.uniform(.06, .22), (MOLD, DAMP, "#8E5C3A")[int(r.integers(3))], r.uniform(.4, .75), 2)
            seam(a, pl, 0, .22, L_, .22, .008, .35, lip=False)
    sweep(a, PED, [(-.76, -1.30), (.76, -1.30)], "con", DEEP, k=[.8, .8])
    for q in np.arange(.45, PED.arc[-1] - .2, .95):                               # 翼板底下的横肋
        for s in (-1, 1):
            p, yaw = PED.lie(q, s * 1.21, 0)
            with a.at(p, yaw):
                x0, x1 = (-.41, .41)
                P = [(x0, -.80 if s < 0 else -.66), (x1, -.66 if s < 0 else -.80), (x1, -.50), (x0, -.50)]
                V = [(x, y, z) for y in (-.09, .09) for x, z in P]
                a.put(K.Piece(V, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5)]).box_uv(), "con", CON, .03, occ=.6)
    # 桥面：灰色水洗石板错缝铺，两边各一道混凝土边；中间走得发亮，靠边积灰
    wear_ = lambda v: 1 + .13 * np.exp(-((np.abs(v) - .38) / .34) ** 2) - .20 * np.exp(-(1.40 - np.abs(v)) / .16)
    for v0, v1, m_, cc in ((1.6, 1.40, "con", "#A5A299"), (1.40, -1.40, "pave", "#ABABA5"), (-1.40, -1.6, "con", "#A5A299")):
        q = np.array([1.40, 1.30, 1.12, .80, .48, .16, -.16, -.48, -.80, -1.12, -1.30, -1.40]) if m_ == "pave" else np.linspace(v0, v1, 2)
        sweep(a, PED, [(v, 0) for v in q], m_, cc, k=wear_(q) if m_ == "pave" else (.86, .78) if v0 > 0 else (.78, .86), occ=.45)
    bare = lambda q: min(abs(q - 1.25), abs(q - .42), abs(q - 10.6), abs(q - (PED.arc[-1] - .25)))
    for i in range(n):
        d = [*PED.d[i], 0]
        pl = Pl(PED.at(i, -1.4, 0), d, [*PED.n[i], 0], (0, 0, 1), lambda u, t, i=i: (PED.arc[i] + u, -2.8 + t), "#ABABA5", "pave")
        for _ in range(5):                                                        # 水渍、污斑、贴着边的泥
            blot(a, pl, r.uniform(.2, 1.8), r.uniform(.3, 2.5), r.uniform(.12, .42), r.uniform(.08, .26), ("#8D8C86", "#C4C2B9", "#7F7D76")[int(r.integers(3))], .42, m=9, off=.0022)
        for t in (.07, 2.73):
            for _ in range(5):
                blot(a, pl, r.uniform(.1, 1.95), t + r.normal(0, .02), r.uniform(.12, .40), r.uniform(.03, .08), ("#7C7059", "#8B7B62", "#6C6A50")[int(r.integers(3))], .8, m=9, off=.0026)
        for _ in range(4):
            g = np.arange(6) * TAU / 6
            u, t, q = r.uniform(.1, 1.9), r.uniform(.5, 2.3), r.uniform(.012, .022)
            W.skin(a, pl, np.stack([u + q * np.cos(g), t + q * np.sin(g)], 1), np.full(6, .9), [tuple(range(6))], "#4E4C47", .0030)
    # 盲道：条形砖一路铺过去，两头是点砖
    for q in np.arange(1.95, PED.arc[-1] - .62, .30):
        if abs(q + .15 - 10.6) < .36:
            continue
        p, yaw = PED.lie(q + .15, -.62)
        cc = pick_c(r, ["#D9B445", "#D2AB3C", "#DDBC55", "#C9A544", "#CDB061"])
        with a.at(p, yaw):
            a.put(box(-.148, .148, -.147, .147, .001, .010, "b", .5), "trim", cc, .03, occ=.2)
            for u in (-.105, -.035, .035, .105):
                V = [(u + e * w, f_ * l, h) for w, l, h in ((.0175, .135, .010), (.0105, .128, .0155)) for e, f_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                a.put(K.Piece(V, [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)] + [(4, 5, 6, 7)], [.4] * 4 + [.8]).box_uv(), "trim", cc, .03, smooth=True, occ=.1)
    p, yaw = PED.lie(PED.arc[-1] - .62, -.62)
    tactile(a, -.30, .30, -.10, .20, H + .001, yaw, p[:2])
    # 伸缩缝：两头是咬合的钢齿，中间那道盖花纹钢板，螺栓拧死
    for q in (.42, PED.arc[-1] - .25):
        p, yaw = PED.lie(q, 0, .009)
        with a.at(p, yaw + pi / 2):
            W.finger_joint(a, 0, 1.58, .26)
    p, yaw = PED.lie(10.6, 0, 0)
    with a.at(p, yaw):
        for x0, x1 in ((-1.585, -.535), (-.525, .525), (.535, 1.585)):
            a.put(box(x0, x1, -.20, .20, .002, .011, "b", .7), "steel", pick_c(r, ["#8E9391", "#878D8C", "#979B98"]), .03, occ=.2)
            for i, u in enumerate(np.arange(x0 + .06, x1 - .03, .075)):           # 防滑的扁豆纹，一横一竖
                for j, v in enumerate(np.arange(-.15, .16, .075)):
                    e = .7 if (i + j) % 2 else -.7
                    a.put(K.Piece([(u - .024 * cos(e), v - .024 * sin(e), .0112), (u + .006 * sin(e), v - .006 * cos(e), .0142), (u + .024 * cos(e), v + .024 * sin(e), .0112), (u - .006 * sin(e), v + .006 * cos(e), .0142)], [(0, 1, 2, 3)]).box_uv(), "steel", "#C6C9C5", 0, occ=.1)
            for u in (x0 + .05, x1 - .05):
                for v in (-.17, .17):
                    a.put(K.lathe([(.013, .011), (.011, .0155), (.001, .016)], 6).move(u, v, 0), "steel", "#7B7F80", 0)
    for s in (-1, 1):                                                             # 栏墙上也有一条盖板
        with a.at(p, yaw):
            a.put(box(*sorted((s * (HW - .010), s * (HW + .002))), -.11, .11, .02, 1.00, "" , .4), "steel", "#A9ADAB", 0, occ=.2)
    # 排水口：右边低，每隔五米一个铁箅
    for q in (2.6, 7.4, 13.0, 18.0):
        p, yaw = PED.lie(q, 1.48, .0)
        with a.at(p, yaw):
            a.put(quad((-.085, -.21, .0022), (.085, -.21, .0022), (.085, .21, .0022), (-.085, .21, .0022)).box_uv(), "hole", "#FFFFFF", 0)
            for u in (-.092, .092):
                a.put(box(u - .008, u + .008, -.22, .22, .001, .010, "b", .5), "steel", "#8B9091", 0)
            for v in np.linspace(-.20, .20, 11):
                a.put(box(-.09, .09, v - .007, v + .007, .001, .009, "b", .5), "steel", "#8B9091", .03)
    raillights(a, lambda y, v: PED.lie(float(np.interp(y, PED.P[:, 1], PED.arc)), v), RAILA, 1.568, 23.4, .90)
    # 角落里的落叶：靠边、伸缩缝旁、车挡脚下聚成一撮撮
    for _ in range(330):
        e = -1 if r.random() < .55 else 1
        q = r.choice([.75, 2.7, 6.0, 9.9, 10.95, 14.2, 17.0, 19.8]) + r.normal(0, .75) if r.random() < .8 else r.uniform(.6, PED.arc[-1] - .3)
        v = e * (1.57 - abs(r.normal(0, .16)))
        if .55 < q < PED.arc[-1] - .1:
            leaf(a, PED.lie(q, v, .004)[0])
    # 左边接一段磨砂板，挡风也挡视线
    f = 4
    for i in range(f):
        A, B = PED.at(i, -(HW + .14), 1.04), PED.at(i + 1, -(HW + .14), 1.04)
        U = unit(B - A)
        L_ = float(np.linalg.norm(B - A))
        Nn = np.array([-PED.n[i][0], -PED.n[i][1], 0])
        for q in (0, .5):
            c0 = A + U * L_ * q
            with a.at(c0, math.atan2(-U[0], U[1])):
                a.put(box(-.045, .045, -.035, .035, -.55, 1.30, "b", .4), "rubber", "#7F888B", .02)
                a.put(sbox(r, .04, .075, -.075, .075, -.50, -.12, .006), "rubber", "#6D7477", 0)
                for zz in (-.42, -.20):
                    a.put(K.lathe([(.016, 0), (.014, .012), (.001, .013)], 6).turn(0, pi / 2, 0).move(.075, 0, zz), "rubber", "#A5AAAC", 0)
            P0, P1 = c0 + U * .035, c0 + U * (L_ / 2 - .035)
            uv = T.glass_uv("frost", *((0, .5) if q == 0 else (.5, 1)))
            for e in (1, -1):
                o = Nn * .012 * e
                V = [P0 + o + [0, 0, .10], P1 + o + [0, 0, .10], P1 + o + [0, 0, 1.20], P0 + o + [0, 0, 1.20]]
                a.put(quad(*(V if e < 0 else [V[1], V[0], V[3], V[2]]), uv), "pane", "#F2FAFA", .02, k=[1.28, 1.28, 1.55, 1.55])
            for zz in (.07, 1.23):
                bar(a, P0 + [0, 0, zz], P1 + [0, 0, zz], .05, .05, "rubber", "#8D979A")
        solid(coll, "screen", -.05, .05, 0, L_, H + .9, H + 2.35, math.atan2(-U[0], U[1]), A[:2])
    under = [(-1.835, -.84), (-1.6, -.84), (-1.6, -.52), (-.86, -.52), (-.76, -1.30), (.76, -1.30), (.86, -.52), (1.6, -.52), (1.6, -.84), (1.835, -.84), (1.835, -.40), (1.88, -.38), (1.88, 0), (-1.88, 0), (-1.88, -.38), (-1.835, -.40)]
    a.put(poly([PED.at(0, v, z) for v, z in under]), "con", CON, 0, occ=.5)
    for s in (-1, 1):
        a.put(poly([PED.at(0, s * v, z) for v, z in ([(HW, 0), (HW + .28, 0), (HW + .28, 1.0), (HW + .24, 1.04), (HW + .04, 1.04), (HW, .99)][::s])]), "con", c, 0)
    # ∩ 形白车挡：上半截是白板
    p, yaw = PED.lie(1.25, 0, 0)
    with a.at(p, yaw):
        g = np.linspace(0, pi / 2, 5)
        P = [(-.50, 0, -.02), (-.50, 0, .80)] + [(-.50 + .16 * (1 - cos(t)), 0, .80 + .16 * sin(t)) for t in g[1:]] + [(.50 - .16 * (1 - cos(t)), 0, .80 + .16 * sin(t)) for t in g[::-1][:-1]] + [(.50, 0, .80), (.50, 0, -.02)]
        a.put(K.tube(P, .043, 11, up=(0, 1, 0)), "carpaint", "#F1F0EA", 0, smooth=True)
        a.put(cbox(r, -.455, .455, -.014, .014, .44, .925, .008), "carpaint", "#F3F2EC", 0)
        for zz in (.47,):
            a.put(box(-.46, .46, -.022, .022, zz - .02, zz + .02, "", .4), "carpaint", "#E4E3DB", 0)
        for s in (-1, 1):
            a.put(K.lathe([(.085, 0), (.080, .012), (.046, .020)], 12).move(s * .50, 0, .002), "rubber", "#A5AAAC", 0)
            q = Pl((-.45, s * .0145, .92), (1, 0, 0), (0, 0, -1), (0, s, 0), col="#F3F2EC", mat="carpaint")
            for _ in range(5):
                stroke(a, q, r.uniform(.05, .85), 0, r.uniform(.1, .4), r.uniform(.02, .06), "#A98B6A", .5, n=4, off=.002)
    solid(coll, "hoop", -.55, .55, -.06, .06, H, H + .98, yaw, p[:2])
    tactile(a, -1.5, 1.5, YT + .66, YT + .96, H + .002)
    # 碰撞、可站面
    for i in range(n):
        A, B = PED.P[i], PED.P[i + 1]
        yaw, L_ = math.atan2(-PED.d[i, 0], PED.d[i, 1]), float(np.linalg.norm(B - A))
        for s in (-1, 1):
            solid(coll, "parapet", *sorted((s * HW, s * (HW + .28))), -.03, L_ + .03, H - .84, H + (1.22 if i >= f or s > 0 else 1.1), yaw, A[:2])
        solid(coll, "girder", -1.85, 1.85, 0, L_, H - .84, H - .20, yaw, A[:2])
        solid(coll, "girder", -.85, .85, 0, L_, H - 1.30, H - .5, yaw, A[:2])
        walk(coll, "ped", [[PED.at(i, -1.62, 0), PED.at(i, 1.62, 0), PED.at(i + 1, 1.62, 0), PED.at(i + 1, -1.62, 0)]])
    for s in (-1, 1):                                                             # 两头和台阶、平台相接的角
        for e, y in ((0, 0.0), (-1, -.5)):
            solid(coll, "corner", *sorted((s * HW, s * (HW + .5))), y, y + .5 + (.45 if e else 0), H - .8, H + 1.2, math.atan2(-PED.d[e, 0], PED.d[e, 1]), PED.P[e, :2])
    # 桥墩：坡顶的丁字墩、河里的独柱墩
    for y, base in ((4.30, 0.0), (14.0, .0)):
        x = float(pcx(y))
        zt = H - 1.31
        with a.at((x, y, 0), -.04 if y < 6 else -.30):
            a.put(cbox(r, -1.75, 1.75, -.85, .60, zt - .62, zt - .02, .04, .006) if y < 6 else cbox(r, -1.25, 1.25, -.55, .55, zt - .55, zt - .10, .04, .006), "con", "#B4AEA0", 0, occ=.6)
            for s in (-1, 1):
                a.put(cbox(r, s * .5 - .2, s * .5 + .2, -.2, .2, zt - .11, zt + .02, .01), "rubber", "#4B5053", 0)
            oval_pier(a, 1.0, .45, base, zt - .60, "#ABA597")
            if y < 6:
                a.put(cbox(r, -1.55, 1.55, -.88, -.50, zt - .05, H - .56, .02), "con", "#ABA597", 0)
        solid(coll, "pierP", -1.0, 1.0, -.45, .45, -.5, zt - .6, 0, (x, y)); solid(coll, "pierP", -1.75 if y < 6 else -1.25, 1.75 if y < 6 else 1.25, -.85 if y < 6 else -.55, .6, zt - .62, zt, 0, (x, y))
    return settle(a, coll, near, floor=True)


def road(coll, near):
    a = T.Asm("Ramp", 1622)
    r = a.rng
    n = len(ROADP.P) - 1
    c, OUT = "#B6B0A3", .30
    for s in (-1, 1):
        parapet(a, ROADP, s, RWD, OUT, .92, -.42, c)
        grime(a, ROADP, s, RWD, OUT, .92, -.42, c, 0, n, .55 if s < 0 else .22)
        b = [(RWD + OUT, -.42), (RWD + OUT - .05, -.47), (1.62, -.72), (1.30, -1.15)]
        k = [.75, .8, .75, .7]
        sweep(a, ROADP, [(-v, z) for v, z in b] if s < 0 else b[::-1], "con", "#B0AA9C", QS, n, k=k if s < 0 else k[::-1])
        toprail(a, ROADP, s, RWD + .15, .92, 0, n, 2.0, .14)
        for i in range(0, n, 2):                                                  # 反光片
            p, yaw = ROADP.lie(ROADP.arc[i] + .6, s * (RWD + .002), .62)
            with a.at(p, yaw):
                a.put(sbox(r, *sorted((0, -s * .03)), -.045, .045, -.05, .05, .006), "rubber", "#E8963C", 0)
    sweep(a, ROADP, [(-1.30, -1.15), (1.30, -1.15)], "con", DEEP, QS, n, k=[.8, .8])
    for v0, v1, m_, cc, q in ((RWD, 2.22, "con", "#9D988B", 1), (2.22, 2.08, "road", W.PAINTW, 1), (2.08, -2.08, "road", "#7E7E7E", 8), (-2.08, -2.22, "road", W.PAINTW, 1), (-2.22, -RWD, "con", "#9D988B", 1)):
        vv = np.linspace(v0, v1, q + 1)
        sweep(a, ROADP, [(v, 0) for v in vv], m_, cc, k=1 - .10 * np.exp(-((np.abs(vv) - .8) / .3) ** 2) if q > 1 else None, occ=.6)
    for i in range(n):
        A = ROADP.at(i, -2.08, 0)
        B = ROADP.at(i + 1, -2.08, 0)
        U = unit(B - A)
        Nn = unit(np.cross(U, [*(-ROADP.n[i]), 0]))
        pl = Pl(A, U, [*ROADP.n[i], 0], Nn, lambda u, t, i=i: (ROADP.arc[i] + u, -4.16 + t), "#7E7E7E", "road")
        L_ = float(np.linalg.norm(B - A))
        for _ in range(3):
            blot(a, pl, r.uniform(.2, L_ - .2), r.uniform(.3, 3.8), r.uniform(.1, .5), r.uniform(.08, .25), ("#5F6064", "#929290", "#55565A")[int(r.integers(3))], .55, m=8)
        if i % 4 == 1:
            crack(a, pl, .1, r.uniform(.6, 3.4), L_ * .9, pi / 2 + r.normal(0, .15), .016, "#3C3D40", lime=False)
        if i % 5 == 3:
            UT = [(.3, .9), (L_ - .3, .95), (L_ - .35, 2.3), (.32, 2.2)]
            W.skin(a, pl, UT, np.full(4, .8), [(0, 1, 2, 3)], "#66676A", .0035)
    for y in (6.2, 23.6):
        s_ = float(np.interp(y, ROADP.P[:, 1], ROADP.arc))
        p, yaw = ROADP.lie(s_, 0, .010)
        with a.at(p, yaw + pi / 2):
            W.finger_joint(a, 0, 2.42, .28)
    # 实心段：两侧挡土墙、桥台端面
    xl, xr, y0 = 11.6 - RWD - OUT + .03, 11.6 + RWD + OUT - .03, float(QY[0])
    L_ = -18.5 - y0
    for s, x in ((-1, xl), (1, xr)):
        yy = (lambda u: -18.5 - u) if s < 0 else (lambda u: y0 + u)
        top = lambda u, yy=yy: 4.0 - (rz(yy(np.asarray(u, float))) - .41)
        bot = lambda u, yy=yy, x=x, top=top: np.maximum(4.0 - gz(x, yy(np.asarray(u, float))) + .12, top(u) + .05)
        pl = face(a, (x, yy(0), 4.0), (0, s, 0), (s, 0, 0), L_, bot, "#B3ADA0", top=top, seed=21 + s, step=1.4, vstep=1.0)
        aging(a, pl, L_ * .80 if s < 0 else L_, lambda u, f=bot: float(f(u)), lambda u, f=top: float(f(u)), busy=1.1, moss=.9) if s < 0 else aging(a, pl, L_, lambda u, f=bot: float(f(u)), lambda u, f=top: float(f(u)), busy=.5, moss=.5, cracks=1, holes=False)
        for u in np.arange(2.0, L_ * .7, 2.7):                                    # 泄水管
            if s < 0:
                t = float(bot(u)) - .55
                p = pl.P(np.r_[u], np.r_[t], 0)[0]
                a.put(K.tube([p + [.05, 0, 0], p + [-.09, 0, -.01]], .040, 9), "rubber", "#6B7072", 0, smooth=True)
                a.put(disc((0, 0, 0), .032, 9, "x").move(p[0] - .0905, p[1], p[2] - .01), "hole", "#FFFFFF", 0)
                stroke(a, pl, u, t + .03, .50, .10, ALGAE, .8, n=5)
    zt = float(rz(-18.5))
    pl = face(a, (xr, -18.5, zt - .42), (-1, 0, 0), (0, 1, 0), xr - xl, zt - .38, "#9E988B", seed=23)
    aging(a, pl, xr - xl, zt - .38, busy=.8)
    # 桥墩
    for y in (-6.6, 15.5):
        x, zc = float(rcx(y)), float(rz(y)) - 1.16
        yaw = ROADP.lie(float(np.interp(y, ROADP.P[:, 1], ROADP.arc)))[1]
        with a.at((x, y, 0), yaw):
            V = [(u, v, z) for v in (-.62, .62) for u, z in ((-1.2, zc - .95), (1.2, zc - .95), (2.25, zc - .42), (2.25, zc - .08), (-2.25, zc - .08), (-2.25, zc - .42))]
            a.put(K.Piece(V, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(j, 6 + j, 6 + (j + 1) % 6, (j + 1) % 6) for j in range(6)], [.2] * 8).box_uv(), "con", "#B4AEA0", 0, occ=.6)
            for s in (-1, 1):
                a.put(cbox(r, s * .85 - .25, s * .85 + .25, -.25, .25, zc - .09, zc + .02, .01), "rubber", "#4B5053", 0)
                q = Pl((-2.2, s * .621, zc - .08), (1, 0, 0), (0, 0, -1), (0, s, 0), col="#B4AEA0")
                for _ in range(7):
                    drips(a, q, r.uniform(.8, 3.6), 0, r.uniform(.3, .8), r.uniform(.12, .35), MOLD if r.random() < .6 else DAMP, .75, 3)
            oval_pier(a, 1.15, .52, 0, zc - .94, "#ABA597")
        solid(coll, "pierR", -1.15, 1.15, -.5, .5, -.5, zc - .9, yaw, (x, y)); solid(coll, "pierR", -2.25, 2.25, -.62, .62, zc - .95, zc, yaw, (x, y))
    # 落水管：从车道边下来，贴着墩子
    for y in (-6.6, 15.5):
        x, z = float(rcx(y)) - 1.75, float(rz(y))
        rod(a, [(x - .5, y - .75, z - .50), (x - .5, y - .75, z - .95), (x + .55, y - .66, z - 1.7), (x + .62, y - .60, z - 2.2), (x + .62, y - .60, .12)], .055, "rubber", "#8C9294", 9, True)
        for zz in np.arange(.8, z - 2.2, 1.3):
            a.put(sbox(r, x + .54, x + .70, y - .68, y - .50, zz, zz + .05, .006), "rubber", "#6D7477", 0)
    # 引道口：停止线、路栏
    for i in range(n):
        A, B = ROADP.P[i], ROADP.P[i + 1]
        yaw, L_ = math.atan2(-ROADP.d[i, 0], ROADP.d[i, 1]), float(np.linalg.norm(B[:2] - A[:2]))
        z0, z1 = sorted((A[2], B[2]))
        for s in (-1, 1):
            solid(coll, "rampwall", *sorted((s * RWD, s * (RWD + OUT))), -.02, L_ + .02, z0 - (.5 if i >= QS else 4.0), z1 + .98, yaw, A[:2])
        if i >= QS:
            solid(coll, "rampbody", -2.7, 2.7, 0, L_, z0 - .75, z0 - .25, yaw, A[:2]); solid(coll, "rampbody", -1.6, 1.6, 0, L_, z0 - 1.15, z0 - .7, yaw, A[:2])
        else:
            solid(coll, "rampbody", -2.7, 2.7, 0, L_, -2, z0 - .25, yaw, A[:2])
        walk(coll, "ramp", [[ROADP.at(i, -2.47, 0), ROADP.at(i, 2.47, 0), ROADP.at(i + 1, 2.47, 0), ROADP.at(i + 1, -2.47, 0)]])
    return settle(a, coll, near, floor=False)


# ============================================================================ 桥台、北岸平台、下去的石阶
def flight(a, coll, at_, yaw, n, w, tag, z0=0.0):
    """直跑石阶：局部 +Y 往上，踏面 30 厘米、踢 15 厘米；实心，两侧矮墙加扶手。"""
    r = a.rng
    dep, L_ = .30, n * .30
    with a.at((*at_, z0), yaw):
        for i in range(n):
            y, z = i * dep, i * R_
            u0, v = 1.28 * int(r.integers(2)) * .5, ROW * int(r.integers(16))
            a.put(quad((-w / 2, y, z), (w / 2, y, z), (w / 2, y, z + R_), (-w / 2, y, z + R_), [(u0, v), (u0 + w, v), (u0 + w, v + ROW), (u0, v + ROW)]), "riser", "#CCC6B7", .03, occ=.6)
            v = ROW * 4 * int(r.integers(4))
            a.put(quad((-w / 2, y - .008, z + R_), (w / 2, y - .008, z + R_), (w / 2, y + dep, z + R_), (-w / 2, y + dep, z + R_), [(u0, v), (u0 + w, v), (u0 + w, v + dep), (u0, v + dep)]), "tread", "#C6C0B1", .03, occ=.6)
        for s in (-1, 1):
            x0, x1 = sorted((s * w / 2, s * (w / 2 + .20)))
            P = [(-.25, .55), (L_, L_ * .5 + .68), (L_, L_ * .5 - .4), (-.25, -.35)]
            V = [(x, y, z) for x in (x0, x1) for y, z in P]
            a.put(K.Piece(V, [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3)], [.0, .0, .7, .2, .4]).box_uv(r), "con", CON, 0, k=[1.03, 1.03, .85, .85] * 2, occ=.6)
            for q, h_ in ((s * (w / 2 + .10), .96),):
                rod(a, [(q, -.35, .55 + h_ - .55), (q, -.10, .60 + h_ - .52), (q, L_, L_ * .5 + .62 + h_ - .52)], .026, "rubber", GALV, 9, True)
                for y in np.arange(.2, L_, 1.5):
                    bar(a, (q, y, y * .5 + .55), (q, y, y * .5 + .60 + h_ - .52), .035, .012, "rubber", "#8E9597")
            pl = Pl((s * (w / 2 + .2), 0 if s > 0 else L_, 0), (0, s, 0), (0, 0, -1), (s, 0, 0))
    c_, s_ = cos(yaw), sin(yaw)
    to = lambda x, y: (at_[0] + x * c_ - y * s_, at_[1] + x * s_ + y * c_)
    walk(coll, tag, [[(*to(-w / 2, i * .30 - .01), z0 + (i + 1) * R_), (*to(w / 2, i * .30 - .01), z0 + (i + 1) * R_), (*to(w / 2, i * .30 + .30), z0 + (i + 1) * R_), (*to(-w / 2, i * .30 + .30), z0 + (i + 1) * R_)] for i in range(n)])
    for i in range(0, n, 4):
        m = min(n, i + 4)
        solid(coll, tag, -w / 2, w / 2, i * .30, m * .30, z0 - 1, z0 + i * R_ - .02 if i else z0 - .02, yaw, at_)
        for s in (-1, 1):
            solid(coll, tag, *sorted((s * w / 2, s * (w / 2 + .2))), i * .30, m * .30, z0 - .4 + i * R_ if z0 > 1 else -.4, z0 + m * R_ + .95, yaw, at_)


def guard(a, coll, tag, P, z, h=1.10, gap=(), step=1.6):
    """平台四周的护栏：矮墙墩、立柱、四根横管。"""
    r = a.rng
    for p, q in zip(P[:-1], P[1:]):
        p, q = A3(*p, 0), A3(*q, 0)
        L_, yaw = float(np.linalg.norm(q - p)), math.atan2(q[1] - p[1], q[0] - p[0])
        if L_ < .3:
            continue
        with a.at((p[0], p[1], z), yaw):
            a.put(cbox(r, 0, L_, -.11, .11, -.02, .20, .02), "con", CON, .02, occ=.5)
            n = max(1, int(round(L_ / step)))
            for i in range(n + 1):
                x = min(max(i * L_ / n, .05), L_ - .05)
                a.put(box(x - .035, x + .035, -.030, .030, .20, h, "b", .4), "rubber", "#A5ACAE", .02)
                a.put(sbox(r, x - .07, x + .07, -.07, .07, .195, .215, .004), "rubber", "#868D8F", 0)
            for zz, rr in ((h + .02, .036), (h - .28, .018), (h - .52, .018), (h - .74, .018)):
                a.put(K.tube([(0, 0, zz), (L_, 0, zz)], rr, 9 if rr > .03 else 6, up=(0, 1, 0)), "rubber", GALV, 0, smooth=True, occ=.3)
        solid(coll, tag, 0, L_, -.12, .12, z - .1, z + h + .05, yaw, p[:2])


def works(coll, near):
    a = T.Asm("Abutment", 1631)
    r = a.rng
    # 南桥台：照片里右边那面背阴的浅墙，中间一个方洞
    x0, x1, zt = 2.6, 14.8, 5.72
    y0, y1 = A1
    hh = (4.0, 4.55, zt - 3.35, zt - 2.80)
    pl = face(a, (x0, y0, zt), (1, 0, 0), (0, -1, 0), x1 - x0, zt + .1, "#C9C4B7", seed=31, hole_=hh, dirt=1.2)
    aging(a, pl, x1 - x0, zt, busy=.8, grid=(2.4, 1.2), cracks=3, holes=False); bigwall(a, pl, x1 - x0, zt, weep=((1.2, 2.0), (.6, 3.9)), seed=1, busy=1.2)
    a.put(box(x0 + hh[0], x0 + hh[1], y0, y0 + .45, zt - hh[3], zt - hh[2], "f"), "con", "#5E5B53", 0, occ=1)
    V = [(x0 + hh[0], y0 + .44, zt - hh[3]), (x0 + hh[1], y0 + .44, zt - hh[3]), (x0 + hh[1], y0 + .44, zt - hh[2]), (x0 + hh[0], y0 + .44, zt - hh[2])]
    a.put(poly(V), "hole", "#FFFFFF", 0)
    for u in np.linspace(hh[0] + .07, hh[1] - .07, 5):                            # 洞口的防鸟栅
        rod(a, [(x0 + u, y0 + .03, zt - hh[3]), (x0 + u, y0 + .03, zt - hh[2])], .008, "steel", "#8A6A52", 5)
    stroke(a, pl, (hh[0] + hh[1]) / 2, hh[3], 1.6, .40, MOLD, .75, n=6)
    pl2 = face(a, (x1, y1, zt), (-1, 0, 0), (0, 1, 0), x1 - x0, zt + .1, "#B4AEA1", seed=33)
    aging(a, pl2, x1 - x0, zt, busy=.6, grid=(2.4, 1.2), holes=False); bigwall(a, pl2, x1 - x0, zt - 1.0, weep=((1.2, 2.4),), seed=2)
    graf(a, pl2, "YUME", 6.2, 2.75, .56, .95, ("#23303A", "#3E7FA6", "#E8E3D4"), 3); graf(a, pl2, "FUJI", 1.5, 2.95, .40, .70, ("#3A2A2C", "#C9553F", "#F0C45A"), 5)                                  # 河那一面的涂鸦
    pic(a, "plaque", pl, 1.05, 1.95, 3.15, 3.66, .040); a.put(cbox(r, x0 + 1.02, x0 + 1.98, y0 - .032, y0 + .01, zt - 3.69, zt - 3.12, .006), "steel", "#8F8766", 0)
    for u in (1.07, 1.93):
        for t in (3.17, 3.64):
            a.put(K.lathe([(.012, 0), (.010, .008), (.001, .009)], 6).turn(pi / 2, 0, 0).move(x0 + u, y0 - .034, zt - t), "steel", "#CFC79F", 0)
    ladder(a, (12.0, y0), 0, 1.15, zt + .6)
    for x, N in ((x0, (-1, 0, 0)), (x1, (1, 0, 0))):
        pl3 = face(a, (x, y1 if N[0] < 0 else y0, zt), (0, N[0], 0), N, y1 - y0, zt + .1, "#B9B3A6", seed=35)
        aging(a, pl3, y1 - y0, zt, busy=1.0, holes=False)
    a.put(quad((x0, y0, zt), (x1, y0, zt), (x1, y1, zt), (x0, y1, zt)).box_uv(), "con", "#8F8B7E", 0)
    for x in (3.4, 6.5, 12.9):                                                    # 竖着的排水管
        rod(a, [(x, y0 - .07, zt + .02), (x, y0 - .07, 1.0), (x, y0 - .16, .86)], .045, "rubber", "#A7ADAE", 9, True)
        for zz in (1.5, 3.1, 4.7):
            a.put(sbox(r, x - .07, x + .07, y0 - .125, y0 + .0, zz, zz + .05, .005), "rubber", "#7F8688", 0)
    yaw = -.15
    for s in (-1, 1):                                                             # 支座
        for y in (6.2,):
            xx = float(rcx(y)) + s * .85
            a.put(cbox(r, xx - .38, xx + .38, y - .34, y + .34, zt - .02, zt + .30, .02), "con", "#A8A294", 0); a.put(cbox(r, xx - .24, xx + .24, y - .22, y + .22, zt + .29, float(rz(y)) - 1.14, .01), "rubber", "#4B5053", 0)
    solid(coll, "abut", x0, x1, y0, y1, -.5, zt)
    # 北岸平台
    X0, X1, Q0, Q1 = PLAZA
    E0, E1 = 12.4, 36.0                                                           # 伸出去接石阶的一块
    for O, U, N, L_, sd in (((X0, Q0, H), (1, 0, 0), (0, -1, 0), X1 - X0, 41), ((X0, Q1, H), (0, -1, 0), (-1, 0, 0), Q1 - Q0, 43), ((X1, Q0, H), (0, 1, 0), (1, 0, 0), E1 - Q0, 44), ((X1, E1, H), (-1, 0, 0), (0, 1, 0), X1 - E0, 45), ((E0, Q1, H), (-1, 0, 0), (0, 1, 0), E0 - X0, 46), ((E0, E1, H), (0, -1, 0), (-1, 0, 0), E1 - Q1, 47)):
        pl = face(a, O, U, N, L_, H + .12, "#BBB5A8", seed=sd, vstep=1.5)
        aging(a, pl, L_, H, busy=.45, grid=(2.4, 1.2), cracks=2, moss=.4, holes=False); bigwall(a, pl, L_, H, weep=((1.2, 3.6), (1.2, 6.0)) if sd != 47 else (), seed=sd, busy=1.0 if sd in (41, 43, 44) else .8)
        a.put(poly([pl.P(np.r_[u], np.r_[t], o)[0] for u, t, o in ((0, .0, .05), (L_, .0, .05), (L_, .28, .05), (0, .28, .05))][::-1 if not pl.flip else 1]), "con", PALE, 0, occ=.4)      # 压顶挑出来一线
        a.put(poly([pl.P(np.r_[u], np.r_[t], o)[0] for u, t, o in ((0, .28, .05), (L_, .28, .05), (L_, .28, .0), (0, .28, .0))][::-1 if not pl.flip else 1]), "con", DEEP, 0, occ=.4)
    # 平台面：步道一侧铺砖，车道一侧柏油回头场
    def top(xa, xb, ya, yb, m_, cc, sd):
        xs, ys = np.linspace(xa, xb, max(1, int((xb - xa) / 1.2)) + 1), np.linspace(ya, yb, max(1, int((yb - ya) / 1.2)) + 1)
        X_, Y_ = np.meshgrid(xs, ys)
        m = len(xs)
        V = np.stack([X_.ravel(), Y_.ravel(), np.full(X_.size, H)], 1)
        F = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(ys) - 1) for i in range(m - 1)]
        a.put(K.Piece(V, F, None, np.array([(V[i][0] + 40, V[i][1] + 40) for f in F for i in f])), m_, cc, 0, k=1 + .10 * nz(V[:, 0], V[:, 1], .5, sd) + .05 * nz(V[:, 0], V[:, 1], 1.7, sd + 1), occ=.6)
    xm, ym = 8.0, 29.6
    top(X0, xm, Q0, Q1, "paver", "#B79C84", 1); top(xm, X1, ym, Q1, "paver", "#B79C84", 2); top(E0, X1, Q1, E1, "paver", "#B79C84", 3); top(xm, X1, Q0, ym, "asphalt", "#8D8B88", 4)
    pla = Pl((xm, ym, H), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (xm + 40 + u, ym + 40 - t), "#8D8B88", "asphalt")
    for _ in range(14):
        blot(a, pla, r.uniform(.4, 7.0), r.uniform(.4, 5.2), r.uniform(.2, .7), r.uniform(.15, .4), ("#6F6E6C", "#A3A19C", "#5F5E5C")[int(r.integers(3))], .5, m=9)
    for u, t, L_, g in ((1.0, 1.2, 3.0, 1.3), (3.2, 3.8, 2.4, 1.9)):
        crack(a, pla, u, t, L_, g, .014, "#4B4A48", lime=False)
    for (xa, ya), (xb, yb) in (((xm, Q0 + .1), (xm, ym)), ((xm, ym), (X1 - .2, ym))):      # 路缘石
        L_, yaw = math.dist((xa, ya), (xb, yb)), math.atan2(yb - ya, xb - xa)
        with a.at((xa, ya, H), yaw):
            for q in np.arange(0, L_ - .3, .95):
                a.put(cbox(r, q + .006, min(q + .944, L_), -.08, .08, -.02, .12, .02), "con", pick_c(r, ["#C6C1B4", "#BDB8AB", "#CEC9BD"]), .02)
        solid(coll, "kerb", 0, L_, -.08, .08, H - .1, H + .12, yaw, (xa, ya))
    for i, x in enumerate(np.arange(9.0, 15, 1.6)):                               # 车挡桩
        a.put(K.lathe([(.075, 0), (.072, .70), (.055, .74), (.001, .75)], 11).move(x, ym + .35, H), "rubber", "#C9CDCB", 0, smooth=True); a.put(K.lathe([(.077, .50), (.077, .60)], 11).move(x, ym + .35, H), "rubber", "#D8552F", 0, smooth=True)
        solid(coll, "bollard", x - .08, x + .08, ym + .27, ym + .43, H, H + .75)
    pL, pR, qL, qR = PED.P[-1, 0] - 1.9, PED.P[-1, 0] + 1.95, ROADP.P[-1, 0] - 2.78, ROADP.P[-1, 0] + 2.8
    g0 = .16
    guard(a, coll, "guard", [(max(X0 + g0, pL), Q0 + g0), (X0 + g0, Q0 + g0), (X0 + g0, Q1 - g0), (E0 + .1, Q1 - g0)], H)
    guard(a, coll, "guard", [(X1 - g0, E1 - g0), (X1 - g0, Q0 + g0), (qR, Q0 + g0)], H); guard(a, coll, "guard", [(E0 + .1, E1 - g0), (X1 - g0, E1 - g0)], H)
    guard(a, coll, "guard", [(pR, Q0 + g0), (qL, Q0 + g0)], H)
    walk(coll, "plaza", T.flat_walk(X0, X1, Q0 - .1, Q1, H) + T.flat_walk(E0, X1, Q1, E1, H))
    solid(coll, "plaza", X0, X1, Q0, Q1, -1, H - .12); solid(coll, "plaza", E0, X1, Q1, E1, -1, H - .12)
    # 下去的石阶：沿 −X，中间一处平台
    ym2, w = (Q1 + E1) / 2 + .02, 1.90
    yaw = -pi / 2
    n = 25
    xb = E0 - n * .30                                                             # 上跑的脚
    flight(a, coll, (xb, ym2), yaw, n, w, "north", H / 2)
    xc = xb - 1.5
    flight(a, coll, (xc - n * .30, ym2), yaw, n, w, "north2", 0.0)
    V = [(xc, ym2 - w / 2 - .2, H / 2), (xb, ym2 - w / 2 - .2, H / 2), (xb, ym2 + w / 2 + .2, H / 2), (xc, ym2 + w / 2 + .2, H / 2)]
    a.put(quad(*V, [(p[0], p[1]) for p in V]), "con", WARM, 0, occ=.6)
    walk(coll, "north3", [V]); solid(coll, "north3", xc, xb, ym2 - w / 2 - .2, ym2 + w / 2 + .2, -1, H / 2 - .1)
    guard(a, coll, "guard", [(xb, ym2 + w / 2 + .1), (xc, ym2 + w / 2 + .1)], H / 2, 1.0); guard(a, coll, "guard", [(xc, ym2 - w / 2 - .1), (xb, ym2 - w / 2 - .1)], H / 2, 1.0)
    x9 = xc - n * .30
    line = lambda x: np.interp(x, [x9 - .25, xc, xb, E0], [-.35, H / 2 - .4, H / 2 - .4, H - .4])          # 两侧墙面，接在斜着的矮墙下面
    for s in (-1, 1):
        y = ym2 + s * (w / 2 + .19)
        L_ = E0 - x9
        if s > 0:
            O, U, xx = (E0, y, H), (-1, 0, 0), lambda u: E0 - u
        else:
            O, U, xx = (x9, y, H), (1, 0, 0), lambda u: x9 + u
        tp = lambda u, xx=xx: np.minimum(H - line(xx(np.asarray(u, float))) - .03, H + .05)
        pl = face(a, O, U, (0, s, 0), L_, H + .12, "#B7B1A4", top=tp, seed=51 + s, step=1.5, vstep=1.5)
        if s > 0:
            aging(a, pl, L_ - 1.0, H, lambda u, f=tp: float(f(u)), busy=.4, grid=(2.4, 1.2), cracks=2, holes=False); bigwall(a, pl, L_ - 2.2, H, lambda u, f=tp: float(f(u)), weep=((1.2, 4.6), (.0, 6.4)), seed=77, busy=.9)
    # 桥名石柱：平台口两根
    for x in (pL - .32, pR + .34):
        a.put(cbox(r, x - .28, x + .28, Q0 + .35, Q0 + .91, H, H + 1.28, .03), "con", "#B9B4A8", 0); a.put(cbox(r, x - .34, x + .34, Q0 + .29, Q0 + .97, H + 1.26, H + 1.40, .03), "con", "#C8C3B7", 0)
        solid(coll, "pillar", x - .34, x + .34, Q0 + .29, Q0 + .97, H, H + 1.4)
    x = pR + .34
    pic(a, "name", Pl((x + .24, Q0 + .912, H + 1.06), (-1, 0, 0), (0, 0, -1), (0, 1, 0)), 0, .48, 0, .20, .004); a.put(cbox(r, x - .26, x + .26, Q0 + .905, Q0 + .914, H + .84, H + 1.08, .002), "rubber", "#6B6A64", 0)
    return settle(a, coll, near, floor=False)


# ============================================================================ 地面、护岸、河道
def bz(x, y):
    """护岸和桥台脚下土坡的高度。"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    k = 1 - sm(12.4, 15.6, np.abs(x))
    z = np.interp(y, BANK, [0, BH, BH, 0, 0, BH, BH, 0]) * k
    slope = np.interp(y, [2.7, A1[0]], [0, 1.12]) * sm(2.1, 3.2, x) * (1 - sm(14.6, 15.8, x))
    return np.where((y <= A1[0]) & (x > 2.0), np.maximum(slope, 0), z)


CH = (-6.75, -2.62, -21.6, 5.0)                                                   # 台阶西边的干水路：x0 x1 y0 y1，北头穿过护岸下的樋門进河
PUDDLE = [(-4.7, -19.6, 1.35, .85, .2), (-5.0, -10.2, .85, 1.75, -.1), (-4.5, .2, 1.25, .75, .3), (3.4, 14.7, 2.3, .85, .1), (-4.2, 16.4, 1.7, .75, -.2), (11.8, 13.2, 1.3, .8, .4)]      # x y 半径 半径 转角
PWL = .052                                                                        # 积水的水面高


def puddle(x, y):
    """离最近一处积水的水边多深：1 在正中，0 在水边，负的在外面。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    out = np.full(np.broadcast(x, y).shape, -9.0)
    for px, py, ra, rb, w in PUDDLE:
        dx, dy = x - px, y - py
        u, v = (dx * cos(w) + dy * sin(w)) / ra, (-dx * sin(w) + dy * cos(w)) / rb
        g = np.arctan2(v, u)
        out = np.maximum(out, 1 - np.hypot(u, v) / (1 + .14 * np.sin(2 * g + px) + .08 * np.sin(5 * g + py)))
    return out


def chz(x, y):
    """干水路的床面：两边抬起来接草地，中间一道低槽，积水处再低一点。"""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    e = np.minimum(np.minimum(x - CH[0], CH[1] - x), np.minimum(y - CH[2], 99))
    z = .062 + .030 * nz(x, y, .9, 21) + .012 * nz(x, y, 2.6, 22) + .05 * (1 - sm(0, .9, e))
    return np.where(puddle(x, y) > -.5, np.minimum(z, .020 + .034 * sm(.35, -.35, puddle(x, y)) + .008 * nz(x, y, 2.6, 22)), z)


def ground(coll):
    a = T.Asm("Ground", 1641)
    r = a.rng

    def sheet_(xs, ys, zf, m_, cc, sd, kf=None, skip=None, warp=None):
        X_, Y_ = np.meshgrid(xs, ys)
        x, y = X_.ravel(), Y_.ravel()
        x = warp(x, y) if warp else x
        V = np.stack([x, y, zf(x, y)], 1)
        m = len(xs)
        by = {}
        for j in range(len(ys) - 1):
            for i in range(m - 1):
                f = (j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)
                c = V[list(f)].mean(0)
                if skip and skip(c[0], c[1]):
                    continue
                q = m_(c[0], c[1]) if callable(m_) else (m_, cc)
                by.setdefault(q, []).append(f)
        for (mm, c), F in by.items():
            used = sorted({i for f in F for i in f})
            mp = {v: i for i, v in enumerate(used)}
            P = V[used]
            k = 1 + .10 * nz(P[:, 0], P[:, 1], .35, sd) + .06 * nz(P[:, 0], P[:, 1], 1.3, sd + 1)
            if kf:
                k = k * kf(P[:, 0], P[:, 1])
            a.put(K.Piece(P, [tuple(mp[i] for i in f) for f in F], None, np.array([(V[i][0] + 40, V[i][1] + 60) for f in F for i in f])), mm, c, 0, k=k, smooth=mm in ("grass", "gravel"), occ=.6)
    lot = lambda x, y: gz(x, y) + .045
    ASPH, SOOTY = "#8E8D8A", lambda x, y: 1 - .10 * np.exp(-((x) / 1.1) ** 2) * (y < Y0)
    sheet_(np.arange(LOT[0], LOT[1] + .01, 1.09), np.r_[np.arange(-46, -39, 1.0), np.linspace(-39, Y0 - .1, 10)], lot, "asphalt", ASPH, 1, SOOTY)
    sheet_(np.linspace(2.0, LOT[1], 6), np.linspace(Y0 - .1, LOT[2], 17), lot, "asphalt", ASPH, 1)
    sheet_(np.linspace(LOT[0], -2.0, 2), np.linspace(Y0 - .1, Y0 + 2.0, 3), lot, "asphalt", ASPH, 1)
    sheet_(np.linspace(-2.4, 2.0, 5), np.linspace(SOLID, 3.2, 14), lambda x, y: 0 * x + .035, "con", "#9B9689", 5)
    pl = Pl((LOT[0], LOT[2], .045), (1, 0, 0), (0, -1, 0), (0, 0, 1), lambda u, t: (u + LOT[0] + 40, LOT[2] - t + 60), ASPH, "asphalt")
    inlot = lambda u, t: (u + LOT[0] > 2.4 or LOT[2] - t < Y0 - .8) and LOT[2] - t > -40.2
    for _ in range(60):
        u, t = r.uniform(.5, 10.4), r.uniform(.5, 34)
        if inlot(u, t) and inlot(u - .5, t):
            blot(a, pl, u, t, r.uniform(.15, .8), r.uniform(.12, .5), ("#6B6A68", "#A7A49D", "#77756F", "#5D5C5A")[int(r.integers(4))], r.uniform(.35, .6), m=10)
    for u, t, L_, g in ((6.0, 5.0, 4.2, .4), (8.2, 13.0, 3.4, -.5), (3.4, 25.0, 4.0, 1.2), (7.0, 28.0, 3.6, .3), (6.4, 20.4, 2.6, 1.4)):
        crack(a, pl, u, t, L_, g, .016, "#454442", lime=False)
    for u, t, w, q in ((7.2, 9.0, 1.6, 2.3), (3.6, 29.5, 2.2, 1.3)):              # 挖开又补上的一块
        W.skin(a, pl, [(u, t), (u + w, t + .03), (u + w - .02, t + q), (u + .03, t + q)], np.full(4, .85), [(0, 1, 2, 3)], "#6E6D6B", .0035)
        for e in range(4):
            E_ = [(u, t), (u + w, t + .03), (u + w - .02, t + q), (u + .03, t + q)]
            seam(a, pl, *E_[e], *E_[(e + 1) % 4], .03, .8, lip=False, stain="#3E3D3C")
    for x in (-2.25, 2.35):                                                       # 磨掉一半的白边线
        for y in np.arange(-39.5, Y0 - 1.4, 1.05):
            if r.random() < .86:
                a.put(quad((x - .06, y, .0495), (x + .06, y, .0495), (x + .06, y + 1.0, .0495), (x - .06, y + 1.0, .0495)).box_uv(), "road", "#DEDBD0", .05)
    # 路缘、侧沟盖板
    zl = lambda x, y: float(gz(x, y)) + .045
    for x, y0, y1 in ((LOT[0] - .08, -45.9, Y0 + 2.0), (LOT[1] + .08, -45.9, LOT[2])):
        for y in np.arange(y0, y1 - .5, .95):
            z0, z1 = zl(x, y), zl(x, y + .95)
            with a.at((x, y, z0), R=K.rot(math.atan2(z1 - z0, .95), 0, 0)):
                a.put(cbox(r, -.08, .08, .006, .944, -.15, .13 + r.normal(0, .006), .022, .003), "con", pick_c(r, ["#C2BDB0", "#B6B1A3", "#CBC6BA", "#A9A595"]), .03, occ=.6)
        for y in np.arange(y0, y1, 3.8):
            zz = [zl(x, y + q) for q in (0, min(3.8, y1 - y))]
            solid(coll, "curb", x - .08, x + .08, y, min(y + 3.8, y1), min(zz) - .3, max(zz) + .13)
    for i, y in enumerate(np.arange(Y0 + .1, LOT[2] - .4, .62)):                  # 台阶右边一条带盖板的边沟
        cc = "#C9C4B8" if r.random() < .1 else pick_c(r, ["#ACA799", "#B4AFA2", "#A39E90"])
        a.put(sbox(r, 2.09, 2.49, y + .006, y + .612, .02, .068 + r.normal(0, .004), .010, .002), "con", cc, .03, occ=.6)
        for q in (.10, .50):
            a.put(disc((2.29, y + q + .01, .0755), .032, 7, "z", ry=.014), "rubber", "#3F3E3B", 0)
    for x, y in ((5.6, -30.4), (4.4, -12.2)):                                     # 雨水箅、井盖
        a.put(quad((x - .30, y - .22, .0480), (x + .30, y - .22, .0480), (x + .30, y + .22, .0480), (x - .30, y + .22, .0480)).box_uv(), "hole", "#FFFFFF", 0)
        for u in np.linspace(x - .27, x + .27, 10):
            a.put(box(u - .012, u + .012, y - .21, y + .21, .048, .062, "b", .5), "rubber", "#83888A", .03)
        for q in (-.215, .215):
            a.put(box(x - .32, x + .32, y + q - .015, y + q + .015, .046, .063, "b", .5), "rubber", "#777C7E", 0)
    for x, y in ((.9, -34.2), (6.6, -21.0)):
        a.put(K.lathe([(.36, .046), (.355, .052), (.31, .054), (.30, .0505), (.001, .0505)], 22).move(x, y, 0), "rubber", "#6C6F70", 0)
        for k in range(2):
            for q in range(7 + 6 * k):
                t = q * TAU / (6 + 6 * k)
                a.put(box(-.022, .022, -.012, .012, 0, .005, "b", .5).turn(0, 0, t).move(x + (.075 + .085 * k) * cos(t), y + (.075 + .085 * k) * sin(t), .0502), "rubber", "#7D8081", 0)
    # 护岸和桥台脚下的土坡
    ys = np.unique(np.round(np.r_[2.4, np.linspace(2.7, 5.0, 5), 5.6, 6.8, np.linspace(5.0, 7.4, 6), 7.4, 7.8, 8.2, np.linspace(8.2, 10.4, 5), np.linspace(10.4, 19.6, 13), np.linspace(19.6, 21.8, 5), 22.2, 22.6, np.linspace(22.6, 25.2, 6)], 3))
    xs = np.unique(np.round(np.r_[np.linspace(-15.6, -12.4, 9), np.linspace(-12.4, 2.0, 17), 2.6, np.linspace(3.2, 12.6, 11), np.linspace(12.6, 14.6, 5), 14.8, 15.2, 15.6], 3))

    def kind(x, y):
        if 10.3 < y < 19.7:
            return "gravel", "#B5AE9E"
        if (8.2 < y < 10.4 or 19.6 < y < 21.8) and abs(x) < 13.2:
            return "con", "#8D897C"
        if (7.4 < y < 8.2 or 21.8 < y < 22.6) and abs(x) < 13.0:
            return "gravel", "#BBB09A"
        return "grass", "#69A83A"
    X0, X1, Q0, Q1 = PLAZA
    wet = lambda x, y: 1 - .26 * np.exp(-((y - 15.2 - 1.1 * np.sin(x * .32)) / 1.1) ** 2)
    sheet_(xs, ys, lambda x, y: bz(x, y) + .035 + np.where((y > 10.5) & (y < 19.5), .05 * nz(x, y, .5, 9), .04 * nz(x, y, .8, 8) * (bz(x, y) > .15)), kind, None, 3, wet, skip=lambda x, y: 10.4 < y < 19.6 or (x < 2.0 and y < 5.0) or (y > Q0 and x > X0 + .1) or (A1[0] < y < A1[1] and 2.6 < x < 14.8))
    lim = lambda y: 12.4 + 2.9 * np.sqrt(np.clip(1 - ((y - 15) / 4.75) ** 2, 0, 1)) + .30 * nz(y, y * 0, .9, 12)      # 河床两头收成圆的
    sheet_(np.r_[np.linspace(-15.6, -12.4, 5), np.linspace(-11.9, 11.9, 45), np.linspace(12.4, 15.6, 5)], np.linspace(10.4, 19.6, 19), lambda x, y: np.where(puddle(x, y) > -.5, .020 + .040 * sm(.35, -.35, puddle(x, y)), bz(x, y) + .035 + .05 * nz(x, y, .5, 9) * (np.abs(y - 15) < 4.3)), "gravel", "#B5AE9E", 3, lambda x, y: wet(x, y) * (1 - .30 * sm(-.7, .1, puddle(x, y))), warp=lambda x, y: np.where(np.abs(x) > 12.4, np.sign(x) * (12.4 + (np.abs(x) - 12.4) / 3.2 * (lim(y) - 12.4)), x))
    for y0, y1, sg in ((8.2, 10.4, 1), (21.8, 19.6, -1)):                          # 护岸砌块：一块块斜铺的混凝土
        n = 5
        for j in range(n):
            ya, yb = y0 + (y1 - y0) * j / n, y0 + (y1 - y0) * (j + 1) / n
            x = -13.0 + (.45 if j % 2 else 0)
            while x < 13.2:
                w = .90
                if not (abs(x + .45 + 8) < 1.25) and r.random() > .01:
                    xm = x + w / 2
                    za, zb = float(bz(xm, ya)), float(bz(xm, yb))
                    c = A3(xm, (ya + yb) / 2, (za + zb) / 2 + .055 + r.normal(0, .008))
                    L_ = math.hypot(yb - ya, zb - za)
                    q = box(-w / 2 + .012, w / 2 - .012, -L_ / 2 + .012, L_ / 2 - .012, -.05, .05, "b", .35, r)
                    a.put(q.turn(K.rot(math.atan2(zb - za, abs(yb - ya)) * (1 if yb > ya else 1) if yb > ya else math.atan2(za - zb, abs(yb - ya)), 0, 0)).move(*c), "con", pick_c(r, ["#A8A394", "#B4AFA1", "#9C9788", "#A3A189", "#949680"]), .05, occ=.7)
                x += w
    for y0, dy, up in ((5.0, .30, 1), (25.0, -.30, 1), (10.55, -.30, 1), (19.45, .30, 1)):      # 小路翻过护岸的石级
        for i in range(8):
            y = y0 + dy * (i + .5)
            zt = min(BH, .1625 * (i + 1)) + .055
            a.put(cbox(r, -8.75, -7.25, y - .165, y + .165, zt - .24, zt, .022, .005, .9), "con", pick_c(r, ["#B9B3A4", "#AEA898", "#C2BCAE"]), .03, occ=.7)
    for i, y in enumerate(np.arange(11.1, 19.2, .98)):                            # 河床里的踏石板
        a.put(cbox(r, -8.62 + r.normal(0, .04), -7.38 + r.normal(0, .04), y - .40, y + .40, -.1, .20 + r.normal(0, .008), .035, .008, .9), "con", pick_c(r, ["#B5AFA1", "#A9A393", "#BFB9AB"]), .03, occ=.7)
    for _ in range(120):                                                          # 河床的卵石
        x, y = r.uniform(-13.5, 13.8), r.normal(15, 2.2)
        s = r.uniform(.10, .34) * (1.5 if r.random() < .12 else 1)
        if 10.8 < y < 19.2 and abs(x + 8) > .95 and all(math.hypot(x - u, y - v) > 1.6 for u, v in ((float(pcx(14.0)), 14.0), (float(rcx(15.5)), 15.5))):
            a.put(K.stone(r, s * 1.5, s * 1.2, s * .8, 1, .42, .05, 1).turn(0, 0, r.uniform(0, 6)).move(x, y, .035 + s * .22), "con", pick_c(r, ["#A9A79C", "#BDB8AA", "#8F918A", "#B4A892", "#9DA09B"]), .06, smooth=True, occ=.6)
    # 西边的小路：碎石，两边压一条木边
    P = [(-2.75, -33.0), (-6.4, -30.5), (-8.0, -27.4), (-8.0, 5.0)]
    Q = [(-8.0, 25.1), (-8.0, 31.6), (-6.9, 33.9), (-3.95, 34.85)]
    for L_ in (P, Q):
        pt = Path([(*p, .035) for p in np.concatenate([np.linspace(p, q, max(2, int(math.dist(p, q) / 1.6)) + 1)[:-1] for p, q in zip(L_[:-1], L_[1:])] + [[L_[-1]]])])
        sweep(a, pt, [(v, 0) for v in (.72, .3, -.3, -.72)], "gravel", "#C2B69F", k=[.88, 1.05, 1.05, .88])
        for s in (-1, 1):
            sweep(a, pt, [(s * .72 + .045, -.06), (s * .72 + .04, .045), (s * .72 - .04, .045), (s * .72 - .045, -.06)], "con", "#A9A393", wear=.3)
    channel(sheet_)
    ob = settle(a, coll, (), floor=False, walk=1.62)
    return ob


def cobble(a, x, y, z, s, cols=("#A9A79C", "#BDB8AA", "#8F918A", "#B4A892", "#9DA09B", "#C7C1B2", "#7F827E")):
    r = a.rng
    a.put(K.stone(r, s * r.uniform(1.1, 1.6), s * r.uniform(.9, 1.2), s * r.uniform(.6, .9), 1, .42, .06, 1).turn(0, 0, r.uniform(0, 6)).move(x, y, z), "con", pick_c(r, cols), .07, smooth=True, occ=.6)


def channel(sheet_):
    """台阶西边的干水路：卵石滩、积水、西岸一溜护脚石；南头是带栅的出水口，北头穿过护岸下的樋門；护岸的外坡打上混凝土法枠。"""
    # 床面留在 yume 的 Ground 里（草坪遮罩只看 yume.json），石头、闸门、法枠进 yume2
    a, coll = T.Asm("Channel", 1655), K.ensure_coll("AST_M16_yume2")
    r = a.rng
    x0, x1, y0, y1 = CH
    wetc = lambda x, y: (1 - .34 * sm(-.9, .05, puddle(x, y))) * (1 - .14 * np.exp(-((x + 4.7 + .5 * np.sin(y * .35)) / .8) ** 2))
    kind = lambda x, y: ("gravel", "#B9B2A2") if nz(np.r_[x], np.r_[y], .35, 23)[0] > -.13 else ("gravel", "#A69C88")
    sheet_(np.linspace(x0, x1, 15), np.linspace(y0, y1, 68), chz, kind, None, 25, wetc, warp=lambda x, y: np.where(y < y0 + 2.2, -4.7 + (x + 4.7) * np.sqrt(np.clip(1 - ((y0 + 2.2 - y) / 2.35) ** 2, .06, 1)), x + .16 * nz(y * 1.0, x * 0, .55, 24) * (x < -6)))
    for _ in range(330):                                                          # 卵石：沿着低槽和积水边最密
        x, y = r.uniform(x0 + .1, x1 - .1), r.uniform(y0 + .5, y1 - .2)
        p = float(puddle(x, y))
        if p > .12 or r.random() > .35 + .65 * math.exp(-((x + 4.7) / 1.1) ** 2) or (y < y0 + 2 and abs(x + 4.7) > 1.2):
            continue
        q = r.uniform(.05, .13) * (2.3 if r.random() < .09 else 1)
        cobble(a, x, y, float(chz(x, y)) + q * .18, q)
    for y in np.arange(y0 + 1.3, y1 - .4, .47):                                   # 西岸的护脚石，一块挨一块
        q = r.uniform(.26, .42)
        x = x0 - .02 + r.normal(0, .06) + (.55 * ((y0 + 2.2 - y) / 1.0) ** 2 if y < y0 + 2.2 else 0)
        cobble(a, x, y + r.normal(0, .04), .07, q, ("#9A978B", "#8A8A83", "#A9A08E", "#7F807A", "#B0A995"))
    for i, y in enumerate(np.arange(SOLID + .05, 3.1, .95)):                      # 东岸：桥下铺地的边上一道低路缘
        a.put(cbox(r, CH[1] + .05, CH[1] + .22, y + .006, y + .944, -.05, .17 + r.normal(0, .006), .022, .003), "con", pick_c(r, ["#BDB6A6", "#AFA898", "#C7C1B2"]), .03, occ=.6)
    solid(coll, "curb", CH[1] + .05, CH[1] + .22, SOLID, 3.15, -.1, .17)
    # 南头的出水口：集水桝，圆管口带栅，锈水和青苔
    with a.at((-4.7, y0 - .35, 0)):
        c = "#B0A999"
        for q in ((-1.15, -.42, -.35, .35), (.42, 1.15, -.35, .35)):
            a.put(cbox(r, *q, -.2, 1.02, .03, .006), "con", c, .02)
        a.put(cbox(r, -1.15, 1.15, -.41, -.345, -.2, 1.02, .02), "con", c, .02)
        bk = Pl((-1.15, -.4105, 1.0), (1, 0, 0), (0, 0, -1), (0, -1, 0), col=c)
        for _ in range(12):
            drips(a, bk, r.uniform(.05, 2.25), 0, r.uniform(.25, .85), r.uniform(.08, .3), (MOLD, ALGAE, DAMP)[int(r.integers(3))], r.uniform(.5, .8), 2)
        a.put(cbox(r, -.44, .44, -.35, .35, .72, 1.02, .02), "con", c, .02); a.put(cbox(r, -1.25, 1.25, -.42, .42, 1.0, 1.10, .025), "con", "#C2BBAA", .02)
        a.put(box(-.43, .43, -.34, .02, -.05, .73, "bt"), "con", "#5B574C", 0, occ=1)
        t = np.linspace(0, TAU, 21)
        a.put(K.tube(np.stack([.33 * np.cos(t), np.full(21, .36), .38 + .33 * np.sin(t)], 1), .045, 8, caps=False, up=(0, 1, 0)), "con", "#9A9384", 0, smooth=True)
        a.put(disc((0, .352, .38), .33, 20).turn(0, 0, pi).move(0, .704, 0), "hole", "#FFFFFF", 0)
        for u in np.linspace(-.24, .24, 6):                                       # 栅
            h = math.sqrt(max(.33 ** 2 - u * u, 0))
            rod(a, [(u, .375, .38 - h), (u, .375, .38 + h)], .009, "rubber", "#7A5A44", 6)
        pl = Pl((1.15, .3505, 1.0), (-1, 0, 0), (0, 0, -1), (0, 1, 0), col=c)
        for _ in range(13):
            drips(a, pl, r.uniform(.05, 2.25), 0, r.uniform(.25, .9), r.uniform(.08, .3), (MOLD, ALGAE, DAMP, "#7A5C3E")[int(r.integers(4))], r.uniform(.5, .85), 2)
        for u in (.94, 1.15, 1.36):
            stroke(a, pl, u, .88, .14, .16, RUSTY, .85, n=4)
        for u in (-.8, .75):
            a.put(box(u - .16, u + .16, -.24, .24, 1.10, 1.106, "b", .5), "steel", "#8F9594", 0)
    solid(coll, "sump", -5.95, -3.45, y0 - .77, y0 + .07, -.3, 1.10)
    # 北头：护岸下的樋門，混凝土门框、半提着的钢闸、上面的手轮架
    gy = BANK[0] - .10
    with a.at((-4.7, gy, 0)):
        c = "#BBB4A4"
        for sg in (-1, 1):
            a.put(cbox(r, *sorted((sg * .60, sg * .90)), -.30, .75, -.2, 1.46, .025, .005), "con", c, .02)
            V = [(sg * .90, -.30, -.2), (sg * 1.95, -.85, -.2), (sg * 1.95, -.85, .36), (sg * .90, -.30, 1.30)]                                   # 翼墙往外张
            W_ = [(x + sg * .10, y + .20, z) for x, y, z in V]
            q = K.Piece(V + W_, W.SH.orient(V + W_, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (1, 2, 6, 5)])).box_uv(r)
            a.put(q, "con", c, .02)
        a.put(cbox(r, -.92, .92, -.30, .75, 1.10, 1.48, .025, .005), "con", c, .02)
        a.put(box(-.60, .60, .02, .74, -.02, 1.11, "bft"), "con", "#4E4B42", 0, occ=1); a.put(poly([(-.60, .085, -.02), (.60, .085, -.02), (.60, .085, 1.11), (-.60, .085, 1.11)]), "hole", "#FFFFFF", 0)
        a.put(cbox(r, -.57, .57, -.02, .03, .46, 1.36, .008), "steel", "#7F9A94", .02)                                                         # 闸板
        for z in (.52, .82, 1.06):
            a.put(cbox(r, -.57, .57, -.065, -.018, z - .025, z + .025, .006), "steel", "#6F8A84", .02)
        pg = Pl((-.57, -.0215, 1.10), (1, 0, 0), (0, 0, -1), (0, -1, 0), col="#7F9A94", mat="steel")
        for _ in range(8):
            stroke(a, pg, r.uniform(.05, 1.08), r.uniform(0, .2), r.uniform(.15, .45), r.uniform(.03, .10), "#8A4F30", .85, n=4)
        for sg in (-1, 1):
            a.put(box(sg * .54 - .035, sg * .54 + .035, -.05, .05, 1.48, 2.36, "b", .4), "steel", "#7F9A94", .02)
        a.put(box(-.62, .62, -.06, .06, 2.34, 2.42, "", .4), "steel", "#7F9A94", .02); rod(a, [(0, 0, 1.30), (0, 0, 2.78)], .022, "steel", "#B9BDBA", 8, True)
        a.put(K.lathe([(.075, 2.42), (.075, 2.52), (.04, 2.55), (.04, 2.62)], 12), "steel", "#C9553F", 0, smooth=True)
        a.put(K.tube(np.stack([.24 * np.cos(t), .24 * np.sin(t), np.full(21, 2.64)], 1), .016, 6, caps=False), "steel", "#C9553F", 0, smooth=True)
        for g in np.arange(4) * pi / 2:
            bar(a, (0, 0, 2.63), (.235 * cos(g), .235 * sin(g), 2.64), .022, .012, "steel", "#C9553F")
        pl = Pl((-.92, -.3005, 1.46), (1, 0, 0), (0, 0, -1), (0, -1, 0), col=c)
        for u in list(r.uniform(.03, .28, 4)) + list(r.uniform(1.56, 1.80, 4)) + list(r.uniform(.3, 1.5, 4)):
            drips(a, pl, u, 0, r.uniform(.2, .34 if .3 < u < 1.5 else 1.1), r.uniform(.06, .16), (MOLD, DAMP, ALGAE)[int(r.integers(3))], .75, 2)
    solid(coll, "sluice", -5.65, -3.75, gy - .3, gy + .75, -.3, 1.5); solid(coll, "sluice", -5.3, -4.1, gy - .08, gy + .08, 1.4, 2.6)
    for sg in (-1, 1):
        solid(coll, "sluice", -.62, .62, -.12, .12, -.3, .9, -sg * .48, (-4.7 + sg * 1.45, gy - .48))
    # 护岸外坡的法枠：一格格混凝土框，格里是草和卵石
    ya, yb = BANK[0], BANK[1]
    ang = math.atan2(BH, yb - ya)
    L_ = math.hypot(BH, yb - ya)
    for xa, xb in ((-7.05, -5.72), (-3.68, 2.02)):
        nx = max(1, int(round((xb - xa) / .98)))
        us = np.linspace(xa, xb, nx + 1)
        with a.at((0, ya, .045), R=K.rot(ang, 0, 0)):
            for u in us:
                a.put(cbox(r, u - .075, u + .075, .0, L_ + .02, -.06, .085, .016, .003), "con", pick_c(r, ["#B7B0A1", "#ABA495", "#C0BAAB"]), .03, occ=.6)
            for v in (.075, L_ * .5, L_ - .055):
                for u, w in zip(us[:-1], us[1:]):
                    a.put(cbox(r, u + .076, w - .076, v - .075, v + .075, -.06, .078, .016, .003), "con", pick_c(r, ["#B7B0A1", "#ABA495", "#C0BAAB"]), .03, occ=.6)
            for u, w in zip(us[:-1], us[1:]):
                for v0, v1 in ((.17, L_ * .5 - .09), (L_ * .5 + .09, L_ - .15)):
                    if r.random() < .62:
                        for _ in range(17):
                            q = r.uniform(.07, .13)
                            cobble(a, r.uniform(u + .14, w - .14), r.uniform(v0 + .03, v1 - .03), .012, q)
                    else:
                        for _ in range(5):
                            tuft(a, (r.uniform(u + .14, w - .14), r.uniform(v0, v1), .0), r.uniform(.14, .30), 7, (0, sin(ang), cos(ang)), spread=.07)
    settle(a, coll, (), floor=False)


# ============================================================================ 小件、草木
def props(coll, near):
    a = T.Asm("Props", 1651)
    r = a.rng
    # 高杆灯：台阶左外侧三根，越往上越高；桥上、引道右侧、平台各几根
    for i, y in enumerate((-21.6, -9.4, 1.9)):
        lamp(a, coll, "LampS%d" % i, (-2.36, y, float(nose(y)) + .20), 6.0, 0.0, 1.05, "bracket", (-.2, y, float(nose(y)) + 2.0))
    p, yaw = PED.lie(12.6, HW + .28 + .36, -.45)
    lamp(a, coll, "LampB", tuple(p), 6.0, yaw + pi, 1.05, "bracket", PED.lie(12.6, 0, 2.0)[0])
    for i, y in enumerate((-31.0, -13.0, 4.5)):
        p, yaw = ROADP.lie(float(np.interp(y, ROADP.P[:, 1], ROADP.arc)), RWD + .30 + .36, -.10)
        lamp(a, coll, "LampR%d" % i, tuple(p), 6.6, yaw + pi, 1.35, "bracket", ROADP.lie(float(np.interp(y, ROADP.P[:, 1], ROADP.arc)), .4, 2.4)[0], 6.0)
    lamp(a, coll, "LampP", (1.75, 30.8, H), 5.4, 0.0, .95)
    # 台阶左边：步行者专用道的牌子；右边空地北头一道矮栏，挂着红箭头和指路牌
    signpost(a, coll, "SignPed", -4.15, Y0 + .9, 0, "ped", .66, .98, 1.28, .10)
    y = LOT[2] - .1
    for i, x in enumerate(np.linspace(3.5, 8.05, 5)):
        rod(a, [(x, y, -.1), (x, y, 1.02)], .034, "rubber", "#D3D5D0", 9, True)
        solid(coll, "fence", x - .05, x + .05, y - .05, y + .05, 0, 1.05)
    for z, rr in ((1.0, .030), (.62, .022), (.28, .022)):
        rod(a, [(3.5, y, z), (8.05, y, z)], rr, "rubber", "#D3D5D0", 8, True)
    solid(coll, "fence", 3.5, 8.05, y - .05, y + .05, 0, 1.05)
    for n, x, w, h, z in (("to", 5.05, 2.35, .76, .20), ("arrow", 4.35, .80, .42, 1.02), ("arrow", 7.35, .80, .42, .78), ("park", 3.64, .34, .34, .62), ("photo", 6.95, .52, .62, .10)):
        a.put(cbox(r, x - w / 2, x + w / 2, y - .066, y - .040, z, z + h, .006), "rubber", "#A2A9AB", 0)
        pic(a, n, Pl((x - w / 2, y - .067, z + h), (1, 0, 0), (0, 0, -1), (0, -1, 0)), .008, w - .008, .008, h - .008, .003)
        for s in (-1, 1) if z > .9 else ():
            a.put(box(x + s * w * .3 - .015, x + s * w * .3 + .015, y - .045, y - .02, z - .15, z + h * .8, "", .3), "rubber", "#8F9698", 0)
    p, _ = ROADP.lie(ROADP.arc[-1] - .6, -(RWD + .15), .92)                       # 两座桥并拢的地方：圆形禁行牌
    rod(a, [tuple(p), tuple(p + [0, 0, 2.0])], .034, "rubber", "#D3D5D0", 9, True)
    for s in (1,):
        a.put(K.lathe([(.001, -.012), (.30, -.012), (.30, .012), (.001, .012)], 24).turn(pi / 2, 0, 0).move(p[0], p[1] - .05, p[2] + 1.75), "rubber", "#A9AFAF", 0)
        t = np.arange(24) * TAU / 24
        x0, y0, x1, y1 = CELL["round"]
        uv = np.stack([(x0 + x1) / 2 + .385 * np.cos(t), (y0 + y1) / 2 + .385 * np.sin(t)], 1)
        a.put(K.Piece(np.stack([p[0] + .295 * np.cos(t), np.full(24, p[1] - .0655), p[2] + 1.75 + .295 * np.sin(t)], 1), [tuple(range(24))], None, uv), "board", "#FFFFFF", 0)
    # 台阶脚下的桥名石，左边
    with a.at((-3.35, Y0 - 1.35, 0), -.12):
        a.put(cbox(r, -.62, .62, -.20, .20, -.1, .24, .03), "con", "#A9A393", 0)
        a.put(cbox(r, -.52, .52, -.13, .13, .22, .92, .035, .008), "stone", "#A6A298", 0)
        pic(a, "name", Pl((-.43, -.138, .74), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .86, 0, .30, .003); a.put(cbox(r, -.46, .46, -.137, -.12, .41, .77, .003), "rubber", "#5F5E59", 0)
        for u in (-.5, .1, .46):
            W.tuft(a, (u, -.22, 0), .20, 8)
    solid(coll, "stone", -.62, .62, -.2, .2, 0, .92, -.12, (-3.35, Y0 - 1.35))
    # 台阶底下：两辆自行车、隔离墩、清洁柜
    for i, (x, y, yaw, c) in enumerate(((-.9, -5.6, .10, "#5F8F8C"), (-.75, -4.7, .05, "#C9503C"), (-1.0, -3.7, .16, "#D9D5C8"))):
        bike(a, x, y, .035, yaw, c, .13)
        solid(coll, "bike", -.85, .85, -.18, .18, 0, .95, yaw, (x, y))
    with a.at((1.15, -11.6, .035), pi / 2):                                       # 铁皮工具柜
        a.put(cbox(r, -.80, .80, -.38, .38, .10, 1.55, .012), "corr", "#A9B7B2", 0); a.put(cbox(r, -.86, .86, -.44, .44, 1.53, 1.62, .012), "corr", "#8FA09A", 0)
        for s in (-1, 1):
            a.put(cbox(r, *sorted((s * .02, s * .74)), -.395, -.375, .16, 1.48, .006), "corr", "#B4C1BC", .02); a.put(box(s * .06 - .012, s * .06 + .012, -.42, -.39, .75, .95, "", .4), "rubber", "#5F6668", 0)
            a.put(box(s * .6 - .08, s * .6 + .08, -.36, .36, -.05, .11, "t"), "con", CON, 0)
        q = Pl((-.74, -.396, 1.46), (1, 0, 0), (0, 0, -1), (0, -1, 0), col="#B4C1BC", mat="corr")
        for _ in range(9):
            stroke(a, q, r.uniform(.05, 1.42), r.uniform(0, .3), r.uniform(.2, .9), r.uniform(.03, .10), "#8E5C3A", .6)
        pic(a, "warn", Pl((.14, -.397, 1.36), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .42, 0, .28, .003)
    solid(coll, "locker", .75, 1.6, -12.45, -10.75, 0, 1.6)
    for x, y in ((2.75, -8.6), (3.15, -7.2), (7.6, -39.2), (14.0, -44.0), (10.2, -44.4)):
        cone(a, x, y, float(rz(y)) if x > 8.5 else .045)
    # 引道口：一根横杆，写着车道
    z = float(rz(-43.4))
    for x in (10.75, 13.8):
        a.put(cbox(r, x - .16, x + .16, -43.62, -43.18, z - .1, z + .16, .02), "con", "#C2BDB0", 0); rod(a, [(x, -43.4, z), (x, -43.4, z + 1.0)], .035, "rubber", "#E8E6DD", 9, True)
        solid(coll, "gatepost", x - .16, x + .16, -43.62, -43.18, z - .2, z + 1.0)
    for x in np.arange(10.8, 13.75, .5):
        rod(a, [(x, -43.4, z + .92), (min(x + .5, 13.8), -43.4, z + .92)], .036, "rubber", "#D8552F" if int((x - 10.8) / .5 + .01) % 2 else "#EFEDE4", 9, True)
    solid(coll, "gate", 10.75, 13.8, -43.45, -43.35, z + .5, z + 1.0)
    a.put(cbox(r, 11.88, 12.72, -43.452, -43.436, z + .52, z + 1.08, .004), "rubber", "#A2A9AB", 0); pic(a, "warn", Pl((11.88, -43.452, z + 1.08), (1, 0, 0), (0, 0, -1), (0, -1, 0)), .008, .832, .008, .552, .003)
    # 平台：观景说明板、望远镜、长椅、花箱、垃圾箱
    X0, X1, Q0, Q1 = PLAZA
    with a.at((3.4, Q1 - .75, H), 0):                                             # 朝北看山的斜面板
        for s in (-1, 1):
            a.put(cbox(r, s * .62 - .05, s * .62 + .05, -.05, .05, 0, .92, .008), "rubber", "#6D7477", 0)
        Rm = K.rot(-.62, 0, 0)
        a.put(cbox(r, -.88, .88, -.34, .34, -.03, .02, .01).turn(K.rot(.62, 0, 0)).move(0, 0, 1.02), "rubber", "#7F888B", 0)
        n_ = K.rot(.62, 0, 0) @ A3(0, 0, 1)
        d_ = K.rot(.62, 0, 0) @ A3(0, -1, 0)
        O = A3(0, 0, 1.02) + n_ * .021 - d_ * .32 + A3(-.84, 0, 0)
        pic(a, "map", Pl(O, (1, 0, 0), d_, n_), 0, 1.68, 0, .64, .003)
    solid(coll, "board", 2.5, 4.3, Q1 - 1.05, Q1 - .45, H, H + 1.2)
    for x in (7.2,):                                                              # 投币望远镜
        with a.at((x, Q1 - .85, H), .1):
            a.put(K.lathe([(.22, 0), (.21, .05), (.075, .09), (.065, 1.05), (.10, 1.10), (.10, 1.16)], 14), "rubber", "#6E8792", 0, smooth=True)
            a.put(cbox(r, -.17, .17, -.26, .22, 1.16, 1.42, .05), "trim", "#7FA0AE", 0)
            for s in (-1, 1):
                a.put(K.tube([(s * .085, .20, 1.31), (s * .085, .40, 1.33)], [.060, .072], 12), "trim", "#6E8F9D", 0, smooth=True); a.put(disc((0, 0, 0), .058, 12).turn(0, 0, pi).move(s * .085, .4015, 1.33), "hole", "#FFFFFF", 0)
                a.put(K.tube([(s * .045, -.24, 1.32), (s * .045, -.33, 1.32)], [.030, .036], 9), "rubber", "#33383A", 0, smooth=True)
            a.put(cbox(r, -.06, .06, -.29, -.25, 1.17, 1.24, .006), "rubber", "#C2A05C", 0)
        solid(coll, "scope", x - .22, x + .22, Q1 - 1.1, Q1 - .5, H, H + 1.45)
    for i, (x, y, yaw) in enumerate(((9.6, Q1 - .95, 0.0), (2.3, 27.6, -pi / 2))):      # 长椅：混凝土脚、木条面
        with a.at((x, y, H), yaw):
            for s in (-1, 1):
                a.put(cbox(r, s * .62 - .07, s * .62 + .07, -.20, .20, 0, .37, .02), "con", "#B4AEA0", 0)
            for k in range(4):
                T.beam(a, (-.90, -.18 + k * .12, .40), (.90, -.18 + k * .12, .40), .10, .045, "wood", pick_c(r, ["#9B7B5A", "#A98660", "#8E7050"]))
        solid(coll, "bench", -.9, .9, -.24, .24, H, H + .42, yaw, (x, y))
        T.mark(coll, "seat_bench%d" % i, (x, y, H + .42), yaw, high=.42)
    for x, y, L_ in ((11.4, Q1 - .62, 1.5), (1.9, 25.6, .0)):                    # 花箱
        if L_:
            a.put(cbox(r, x - L_ / 2, x + L_ / 2, y - .24, y + .24, H, H + .46, .03), "con", "#C6C0B2", 0); a.put(box(x - L_ / 2 + .06, x + L_ / 2 - .06, y - .18, y + .18, H + .40, H + .465, "b"), "gravel", "#6E5A45", 0)
            for k in range(6):
                T.bush(a, (x - L_ / 2 + .17 + k * .233, y + r.normal(0, .03), H + .58), (.16, .17, .16), 26, W.GREENS, .11, .02, ("#E8A3B4", "#F3EBDD", "#D9C04A")[k % 3])
            solid(coll, "planter", x - L_ / 2, x + L_ / 2, y - .24, y + .24, H, H + .7)
    hut(a, coll, -12.9, -23.0)
    return settle(a, coll, near, floor=False, dist=.9)


PIERS = lambda: ((0, -8.6, .42, 0, 1), (0, -1.2, .42, 0, 2), (float(pcx(4.3)), 4.3, .45, -.04, 3), (float(rcx(-6.6)), -6.6, .52, ROADP.lie(float(np.interp(-6.6, ROADP.P[:, 1], ROADP.arc)))[1], 4), (float(pcx(14)), 14.0, .45, -.30, 5), (float(rcx(15.5)), 15.5, .52, ROADP.lie(float(np.interp(15.5, ROADP.P[:, 1], ROADP.arc)))[1], 5))


def more(coll, near):
    """近看才看得到的一层：墩号、检修梯、水位标尺、限高、贴纸、告示、反光柱、螺栓、落叶。"""
    a = T.Asm("Extras", 1656)
    r = a.rng
    plate = lambda n, w, h, z, y, x=0.0, d=.010: (a.put(cbox(r, x - w / 2 - .008, x + w / 2 + .008, y - d, y + .004, z - .008, z + h + .008, .003), "steel", "#A9AEAB", 0), pic(a, n, Pl((x - w / 2, y - d, z + h), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, w, 0, h, .006))
    for x, y, hy, yaw, no in PIERS():
        with a.at((x, y, 0), yaw):
            plate("p%d" % no, .30, .30, 2.05, -hy - .004)
            for u in (-.13, .13):
                for z in (2.07, 2.33):
                    a.put(K.lathe([(.009, 0), (.007, .006), (.001, .007)], 5).turn(pi / 2, 0, 0).move(u, -hy - .017, z), "steel", "#CFD2CE", 0)
            if no in (1, 4):                                                      # 沿墩子走的电线管和接线盒
                a.put(K.tube([(.62, -hy - .035, .12), (.62, -hy - .035, 3.0)], .022, 7), "rubber", "#A9AFAF", 0, smooth=True); a.put(cbox(r, .53, .71, -hy - .10, -hy, 1.30, 1.58, .012), "rubber", "#A2A8A8", .02)
                for z in (.5, 1.1, 1.9, 2.7):
                    a.put(box(.575, .665, -hy - .062, -hy, z - .012, z + .012, "k", .3), "steel", "#8F9594", 0)
    x, y, hy, yaw, _ = PIERS()[3]                                                 # 引道桥墩西头的检修梯
    ladder(a, (x - 1.17 * cos(yaw), y - 1.17 * sin(yaw)), yaw - pi / 2, 1.0, float(rz(y)) - 1.25)
    x, y, hy, yaw, _ = PIERS()[4]                                                 # 河里那根墩子上的水位标尺，两节
    with a.at((x, y, 0), yaw):
        for i in range(2):
            plate("gauge", .17, 1.0, .10 + i * 1.02, -hy - .004, -.42)
        a.put(quad((-.95, -hy - .006, 1.30), (.95, -hy - .006, 1.30), (.95, -hy - .006, 1.35), (-.95, -hy - .006, 1.35)).box_uv(), "con", "#C94434", 0)            # 计画高水位的红线
    with a.at((0, SOLID, 0), pi):                                                 # 台阶底下低的一头：限高牌、黄黑条
        plate("low", .78, .27, 1.78, -.002); a.put(box(-1.5, 1.5, -.05, -.004, 2.18, 2.30, "k", .3), "rubber", "#A9AEAB", 0)
        for k in range(3):
            pic(a, "tape", Pl((-1.5 + k, -.05, 2.30), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, 1.0, 0, .12, .002)
    with a.at((0, -1.2, 0)):
        plate("nopark", .34, .38, 1.35, -.424, -.55)
    for s_, n, w, h, z in ((-1, "nopark", .26, .29, .30),):            # 端墩正面
        with a.at((s_ * 1.83, Y0 - 1.55, 0)):
            plate(n, w, h, z, -.002, 0, .007)
    p, yaw = PED.lie(1.25, 0, 0)                                                  # 白车挡背面和灯杆上的贴纸
    with a.at(p, yaw):
        for n, u, z, w in (("stick", -.34, .60, .07), ("seal", -.24, .72, .055), ("stick", .28, .52, .06), ("seal", .36, .66, .07)):
            pic(a, n, Pl((u, -.0145, z + w * 1.4), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, w, 0, w * 1.4, .0015)
    for i, y in enumerate((-21.6, -9.4, 1.9)):
        z = float(nose(y)) + .20
        for n, zz, w in (("seal", 1.05, .07), ("stick", 1.22, .06)):
            pic(a, n, Pl((-2.36 + .0855, y - w / 2 * -1, z + zz + w), (0, -1, 0), (0, 0, -1), (1, 0, 0)), 0, w, 0, w * 1.3, .002)
    with a.at((-9.2, 1.0, 0), pi / 2):                                            # 小路边的河道说明牌
        for u in (-.62, .62):
            a.put(cbox(r, u - .05, u + .05, -.05, .05, -.3, 1.78, .010), "wood", "#8A745B", .03)
        a.put(cbox(r, -.72, .72, -.066, -.03, .82, 1.62, .010), "rubber", "#7F888B", 0)
        pic(a, "chart", Pl((-.68, -.067, 1.58), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .92, 0, .72, .003); pic(a, "paper", Pl((-.68, -.067, 1.58), (1, 0, 0), (0, 0, -1), (0, -1, 0)), .96, 1.36, 0, .72, .003)
        a.put(T.slab([(-.84, -.20, 1.76), (.84, -.20, 1.76), (.84, .14, 1.88), (-.84, .14, 1.88)], .028).box_uv(r), "wood", "#7D6850", .03)
    solid(coll, "board", -.75, .75, -.08, .08, 0, 1.8, pi / 2, (-9.2, 1.0))
    for x, y, z in ((-2.46, Y0 - 1.95, .045), (2.46, Y0 - 1.95, .045), (3.05, -6.4, .045), (8.0, -6.7, .045), (8.0, -14.0, .045), (8.0, -21.5, .045)):      # 橙色反光柱
        with a.at((x, y, z)):
            W.post(a, 0, 0)
        solid(coll, "delin", x - .05, x + .05, y - .05, y + .05, 0, .74)
    for s_ in (-1, 1):                                                            # 扶手立柱脚下的螺栓、平台拐弯处的弯头
        for y in np.arange(Y0 + .10, YT + .05, 1.8):
            z = float(nose(y)) + .155
            for u, v in ((-.042, -.034), (.042, .034)):
                a.put(K.lathe([(.010, 0), (.009, .009), (.001, .010)], 5).move(s_ * 1.755 + u, y + v, z), "steel", "#C6C9C5", 0)
        for y, z in ((RY[N1 - 1], R_ * N1 + 1.0), (RY[N1] - D_, R_ * N1 + 1.0), (YT, H + 1.0)):
            a.put(K.lathe([(.001, -.066), (.046, -.050), (.064, 0), (.046, .050), (.001, .066)], 10).move(s_ * 1.755, y, z), "steel", "#A9ADAB", 0, smooth=True)
    # 落叶、碎屑：踏步里角、柏油边、桥下的墙根
    for _ in range(150):
        i = int(r.integers(3, len(RY) - 1))
        s_ = 1 if r.random() < .5 else -1
        dep = LAND if i == N1 - 1 else D_
        leaf(a, (s_ * (CW - abs(r.normal(0, .14)) - .03), RY[i] + dep - .04 - abs(r.normal(0, .09)), R_ * (i + 1) + .006))
    for _ in range(170):
        e = r.random()
        x, y = (8.02 - abs(r.normal(0, .12)), r.uniform(-39, -6)) if e < .4 else (LOT[0] + .10 + abs(r.normal(0, .12)), r.uniform(-39, Y0 - .5)) if e < .65 else (2.56 + abs(r.normal(0, .10)), r.uniform(Y0 - 1, -6)) if e < .85 else (r.uniform(-2.2, 1.9), SOLID + .1 + abs(r.normal(0, .3)))
        leaf(a, (x, y, .050 if e < .85 else .040))
    for _ in range(90):
        x, y = r.uniform(CH[0] + .3, CH[1] - .1), r.uniform(CH[2] + 1.5, CH[3] - .6)
        q = float(puddle(x, y))
        leaf(a, (x, y, max(float(chz(x, y)) + .012, PWL + .003 if q > 0 else 0)))
    return settle(a, coll, near, floor=False, dist=.6)


def puddles(coll):
    """积水：网页按 WATER_ 的名字换成自己的水面。"""
    m = bpy.data.materials.get("MAT_M16_Yume_Water") or K.mat_flat("MAT_M16_Yume_Water", "#8FB4BC")
    for i, (px, py, ra, rb, w) in enumerate(PUDDLE):
        g = np.arange(26) * TAU / 26
        q = 1.02 * (1 + .14 * np.sin(2 * g + px) + .08 * np.sin(5 * g + py))
        u, v = ra * q * np.cos(g), rb * q * np.sin(g)
        P = np.stack([px + u * cos(w) - v * sin(w), py + u * sin(w) + v * cos(w)], 1)
        V = np.column_stack([np.concatenate([[[px, py]], P]), np.zeros(27)])
        F = [(0, 1 + k, 1 + (k + 1) % 26) for k in range(26)]
        geo = K.Geo()
        geo.add(K.Piece(V, F, np.full(26, .6), np.array([V[j][:2] for f in F for j in f])), K.to_lin("#8FB4BC"), 0, True)
        ob = geo.to_object("WATER_yume%d" % i, coll, [m])
        ob.location = (0, 0, PWL)
        ob["depth"], ob["tint"], ob["flow"] = .03, "#5E8486", 0
    bpy.context.view_layer.update()


def hut(a, coll, x, y):
    """左边草地上的小水防仓库：砌块墙、铁皮顶、铁门，墙上挂着浮圈和标语牌。"""
    r = a.rng
    w, d, h = 2.8, 2.2, 2.35
    with a.at((x, y, 0), .10):
        a.put(cbox(r, -w / 2 - .12, w / 2 + .12, -d / 2 - .12, d / 2 + .12, -.2, .14, .02), "con", "#A9A393", 0)
        for k, (L_, D) in enumerate(((w, d), (d, w), (w, d), (d, w))):
            with a.at((0, 0, 0), k * pi / 2):
                pl = face(a, (-L_ / 2, -D / 2, h + .14), (1, 0, 0), (0, -1, 0), L_, h, "#C4BDAB", seed=61 + k, vstep=.8, step=.8)
                for t in np.arange(.0, h, .20):                                   # 砌块缝
                    if t:
                        seam(a, pl, 0, t, L_, t, .010, .45, lip=False)
                    for u in np.arange(.40 if int(t / .2 + .1) % 2 else .20, L_, .40):
                        seam(a, pl, u, t, u, t + .20, .010, .40, lip=False)
                aging(a, pl, L_, h, busy=1.4, holes=False, grid=(9, 9), cracks=1, moss=1.0)
        a.put(cbox(r, -.45, .45, -d / 2 - .045, -d / 2 + .02, .16, 2.06, .01), "rubber", "#6F7D78", 0); a.put(cbox(r, -.39, .39, -d / 2 - .062, -d / 2 - .04, .20, 2.0, .008), "corr", "#8FA39B", 0); a.put(box(.26, .30, -d / 2 - .10, -d / 2 - .06, 1.0, 1.16, "", .5), "rubber", "#C9CDCB", 0)
        T.sheetroof(a, (-w / 2 - .28, -d / 2 - .34, h + .12), (1, 0, 0), (0, d + .68, .36), w + .56, math.hypot(d + .68, .36), "#8C6F5E", "corr")
        a.put(K.Piece([(-w / 2 - .27, -d / 2 - .33, h + .10), (w / 2 + .27, -d / 2 - .33, h + .10), (w / 2 + .27, d / 2 + .33, h + .45), (-w / 2 - .27, d / 2 + .33, h + .45)], [(3, 2, 1, 0)]).box_uv(), "wood", "#7E6A55", 0)
        for s in (-1, 1):                                                         # 山墙上那条三角
            V = [(s * w / 2, -d / 2, h + .12), (s * w / 2, d / 2, h + .12), (s * w / 2, d / 2, h + .45)]
            a.put(poly(V if s > 0 else V[::-1]), "con", "#C4BDAB", 0)
        a.put(poly([(w / 2, d / 2, h + .12), (-w / 2, d / 2, h + .12), (-w / 2, d / 2, h + .45), (w / 2, d / 2, h + .45)]), "con", "#C4BDAB", 0)
        g = np.linspace(0, TAU, 19)                                               # 救生圈
        for k in range(18):
            t = g[k:k + 2]
            a.put(K.tube(np.stack([1.0 + .25 * np.cos(np.linspace(*t, 3)), np.full(3, -d / 2 - .07), 1.45 + .25 * np.sin(np.linspace(*t, 3))], 1), .055, 8, caps=False, up=(0, 1, 0)), "trim", "#E8E5DA" if k % 9 > 3 else "#D8552F", 0, smooth=True)
        a.put(box(-1.22, -.62, -d / 2 - .03, -d / 2 - .005, 1.05, 1.75, "k", .3), "rubber", "#A2A9AB", 0); pic(a, "photo", Pl((-1.21, -d / 2 - .031, 1.74), (1, 0, 0), (0, 0, -1), (0, -1, 0)), 0, .58, 0, .68, .002)
        for u in (-1.2, .2, 1.25):
            W.tuft(a, (u, -d / 2 - .16, .0), .28, 9)
    solid(coll, "hut", -w / 2, w / 2, -d / 2, d / 2, 0, h + .4, .10, (x, y))


def shrub(a, coll, tag, x, y, rx, ry, h, pal, flower=None, n=90):
    """剪过的灌木：叶子画在一团鼓包上，外面再插一层小叶。"""
    r = a.rng
    q = K.lathe([(.90, -.10), (1.0, .16), (1.02, .40), (.92, .64), (.70, .85), (.38, .97), (.002, 1.0)], 11, r, .04)
    t = np.clip(q.V[:, 2], 0, 1)
    g = np.arctan2(q.V[:, 1], q.V[:, 0])
    b = nz(g * 1.4 + x, t * 2 + y, 1.0, 4)
    q.V = q.V * (1 + .18 * b)[:, None] * [rx, ry, h] + [x, y, 0]
    a.put(q.box_uv(r), "leaf", pal[0], .03, k=(.58 + .42 * np.clip(t * 2, 0, 1)) * (1 + .25 * b), smooth=True, occ=.5)
    T.bush(a, (x, y, h * .50), (rx * 1.06, ry * 1.06, h * .56), n, pal, .13, .012, flower)
    if tag:
        solid(coll, tag, x - rx * .7, x + rx * .7, y - ry * .7, y + ry * .7, 0, h * .9)


def plants(coll, near):
    a = T.Asm("Plants", 1661)
    r = a.rng
    G2 = ("#6E9D4C", "#82AE58", "#5C8B46", "#94B862", "#A9B96A")
    dark = ("#4F7844", "#5E8A4C", "#6F9A55", "#466B3C", "#7FA557")
    # 缝里、墙脚的草
    line = [((LOT[0] - .20, Y0 - 16), (LOT[0] - .20, Y0 + 2), 44), ((8.42, -40), (8.42, -6), 70), ((-2.05, SOLID), (-2.05, Y0 + 2.4), 40), ((2.04, SOLID), (2.04, Y0 + .5), 26), ((3.4, LOT[2] + .12), (8.1, LOT[2] + .12), 22), ((PLAZA[0] - .1, 25.4), (PLAZA[0] - .1, 33.4), 18), ((-3.5, 33.6), (.8, 33.6), 14)]
    for p, q, n in line:
        for t in r.uniform(0, 1, n):
            x, y = np.asarray(p) * (1 - t) + np.asarray(q) * t + r.normal(0, .03, 2)
            tuft(a, (x, y, float(gz(x, y)) + .01), r.uniform(.12, .34), int(r.integers(6, 11)), cols=G2, spread=.05)
    # 护岸砌块缝里和坡上的草丛、河床边的芦苇
    for _ in range(110):
        x, y = r.uniform(-14.5, 14.2), r.choice([r.uniform(8.2, 10.6), r.uniform(19.4, 21.8), r.uniform(5.2, 7.3), r.uniform(22.7, 24.8)])
        if abs(x + 8) < 1.0 or (y > 23.9 and x > .9) or (5.4 < y < 7.0 and 2.4 < x < 15):
            continue
        tuft(a, (x, y, float(bz(x, y)) + .05), r.uniform(.14, .42), int(r.integers(7, 12)), cols=G2, spread=.08)
    for _ in range(26):
        x, y = r.uniform(-13.5, 13.5), r.choice([r.uniform(10.5, 11.6), r.uniform(18.4, 19.6)])
        if abs(x + 8) > 1.1:
            for _k in range(3):
                tuft(a, (x + r.normal(0, .15), y + r.normal(0, .12), .04), r.uniform(.6, 1.15), 11, cols=("#8FA85A", "#A9B96A", "#7F9A4C", "#C2B878"), spread=.10, sway=.02)
    # 积水边的芦苇：细长的叶子，有的抽了穗；干水路两岸石缝里的草
    def reed(x, y, z, h):
        tuft(a, (x, y, z), h, 13, cols=("#8FA85A", "#A9B96A", "#7F9A4C", "#C2B878", "#6F8F45"), spread=.09, sway=.02)
        for _ in range(int(r.integers(1, 4))):
            q = A3(x + r.normal(0, .09), y + r.normal(0, .09), z)
            t = q + A3(r.normal(0, .10), r.normal(0, .10), h * r.uniform(1.0, 1.35))
            a.put(K.tube([q, (q + t) / 2 + A3(.02, 0, 0), t], [.006, .005, .003], 3, caps=False), "plant", "#A9A262", .05, sway=np.repeat([0, .006, .02], 3))
            a.put(K.lathe([(.001, -.10), (.017, -.06), (.020, .04), (.001, .13)], 5).turn(r.normal(0, .25), r.normal(0, .25), 0).move(*t), "plant", pick_c(r, ["#B79A6A", "#A5855A", "#C4AB7C"]), .06, sway=.022)
    for i, (px, py, ra, rb, w) in enumerate(PUDDLE):
        for _ in range((9, 11, 7, 13, 11, 9)[i]):
            g = r.uniform(0, TAU)
            q = r.uniform(1.02, 1.45)
            x, y = px + q * (ra * cos(g) * cos(w) - rb * sin(g) * sin(w)), py + q * (ra * cos(g) * sin(w) + rb * sin(g) * cos(w))
            if (i < 3 and CH[0] + .1 < x < CH[1] - .2 and CH[2] + .4 < y < CH[3] - .5) or (i > 2 and 10.8 < y < 19.2 and abs(x + 8) > 1.2):
                reed(x, y, .045, r.uniform(.65, 1.45))
    for _ in range(95):
        y = r.uniform(CH[2] + 1.2, CH[3] - .4)
        x = r.choice([CH[0] + r.normal(-.05, .13), CH[1] - .10 + r.normal(0, .06), r.uniform(CH[0], CH[1])], p=[.55, .22, .23])
        if float(puddle(x, y)) < -.1:
            tuft(a, (x, y, .05), r.uniform(.12, .38), int(r.integers(6, 11)), cols=G2, spread=.05)
    # 右边土坡上的矮草和几丛灌木
    for _ in range(52):
        x, y = r.uniform(2.9, 14.6), r.uniform(2.9, 5.4)
        tuft(a, (x, y, float(bz(x, y)) + .03), r.uniform(.16, .40), 9, cols=G2, spread=.08)
    # 爬藤：台阶西侧墙、平台西墙和南墙、引道西墙
    wl = Pl((-1.85, SOLID, 3.0), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    ivy(a, wl, [[(.6, 3.0), (.7, 2.3), (.5, 1.6), (.8, .95)], [(1.2, 3.0), (1.5, 2.2), (1.4, 1.7)], [(.6, 3.0), (.3, 2.5), (.2, 1.9)], [(1.9, 3.0), (2.4, 2.5), (2.6, 2.2)]], 330, spread=.30, cols=dark, keep=lambda u, t: u > .05 and t > .75 + u * .25)
    wl = Pl((PLAZA[0], PLAZA[3], H), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    ivy(a, wl, [[(2, H), (2.3, 6), (1.8, 4.6), (2.4, 3.4), (2.0, 2.2)], [(3.4, H), (3.2, 6.3), (3.9, 5.0), (3.6, 3.9)], [(5.2, H), (5.6, 6.6), (5.1, 5.6)], [(7.6, H), (7.2, 6.4), (7.9, 5.2), (7.4, 3.8), (7.8, 2.8)], [(1.2, H), (1.0, 6.8), (1.4, 6.2)], [(6.4, H), (6.6, 7.0)]], 640, size=(.11, .20), spread=.46, cols=dark, warm=.09)
    wl = Pl((8.83, -18.5, 4.0), (0, -1, 0), (0, 0, -1), (-1, 0, 0))
    ivy(a, wl, [[(1.0, 4.0), (1.3, 3.1), (1.0, 2.2)], [(2.0, 4.0), (2.4, 3.2), (2.9, 2.7)], [(6.4, 4.0), (6.1, 3.4), (6.6, 3.0)]], 300, spread=.32, cols=dark, keep=lambda u, t: t > 4.0 - float(rz(-18.5 - u)) + .5)
    wl = Pl((14.8, A1[0], 5.72), (-1, 0, 0), (0, 0, -1), (0, -1, 0))                # 南桥台右上角垂下来一大片
    ivy(a, wl, [[(.3, 0), (.5, 1.1), (.3, 2.2), (.6, 3.2)], [(1.0, 0), (1.2, .9), (1.0, 2.0)], [(1.7, 0), (1.9, .8), (2.2, 1.5)], [(2.6, 0), (2.7, .7)], [(.1, .5), (.2, 2.6), (.4, 4.2)]], 620, size=(.10, .19), spread=.42, cols=dark, warm=.08, keep=lambda u, t: u > .02 and t > .04)
    for (x_, y_, hy, yaw, _n), zt in ((PIERS()[1], 3.9), (PIERS()[5], 5.4), (PIERS()[0], 2.3)):                  # 三根墩子，从脚下往上爬
        wl = Pl((x_ - .85 * cos(yaw) + hy * sin(yaw), y_ - .85 * sin(yaw) - hy * cos(yaw), zt), (cos(yaw), sin(yaw), 0), (0, 0, -1), (sin(yaw), -cos(yaw), 0))
        ivy(a, wl, [[(.25, zt), (.35, zt * .7), (.2, zt * .4), (.45, zt * .12)], [(.7, zt), (.62, zt * .65), (.9, zt * .35)], [(.1, zt), (.05, zt * .6)]], int(75 * zt), size=(.08, .15), spread=.24, cols=dark, warm=.07, keep=lambda u, t, zt=zt: -.05 < u < 1.5 and .04 < t < zt)
    wl = Pl((PLAZA[1], 36.0, H), (-1, 0, 0), (0, 0, -1), (0, 1, 0))               # 北面石阶下的墙
    ivy(a, wl, [[(1.0, H), (1.3, 6.2), (.9, 4.8), (1.5, 3.4), (1.2, 2.0)], [(2.2, H), (2.5, 6.4), (2.1, 5.2)], [(6.5, H), (6.2, 6.7), (6.7, 5.9)], [(3.6, H), (3.4, 6.6), (3.9, 5.6), (3.6, 4.6)]], 520, size=(.10, .19), spread=.44, cols=dark, warm=.08)
    # 墙脚的杂草
    for p, q, n in (((2.7, A1[0] - .10), (14.7, A1[0] - .10), 60), ((PLAZA[0] - .12, 24.4), (PLAZA[0] - .12, 33.5), 34), ((-3.4, 36.12), (15.2, 36.12), 60), ((8.62, -40), (8.62, -18.6), 46), ((2.4, 24.0 - .1), (15.2, 24.0 - .1), 30)):
        for t in r.uniform(0, 1, n):
            x, y = np.asarray(p) * (1 - t) + np.asarray(q) * t + r.normal(0, .06, 2)
            tuft(a, (x, y, float(bz(x, y)) + float(gz(x, y)) + .01), r.uniform(.16, .55), int(r.integers(7, 12)), cols=G2, spread=.06)
    # 左边草地：一排剪过的矮篱，后面几丛杜鹃
    for x in np.arange(-14.0, -9.5, .86):
        shrub(a, coll, "", x, -17.6 + r.normal(0, .04), .56, .42, .84 + r.normal(0, .03), dark, None, 70)
    solid(coll, "hedge", -14.5, -9.3, -17.95, -17.2, 0, .85)
    for x, y, q, f in ((-6.2, -24.3, .55, "#E8A3B4"), (-6.9, -23.2, .62, None), (-3.0, -23.9, .50, "#D96F8C"), (-10.8, -26.6, .60, "#E8A3B4"), (-5.0, 27.0, .80, None), (-3.9, 28.3, .60, "#E8A3B4"), (-5.6, 29.6, .70, None), (13.6, 3.6, .62, None), (12.6, 4.2, .5, "#E8A3B4"), (4.0, 4.4, .45, None)):
        shrub(a, coll, "shrub", x, y, q, q * .92, q * 1.05 + float(bz(x, y)), dark, f, int(130 * q))
    return settle(a, coll, near, floor=True, dist=.6, strength=.8)


def marks(coll):
    r = np.random.default_rng(1671)
    for i, (x, y, k, h) in enumerate(((-13.4, -36.5, "sakura", 6.5), (-13.2, -13.0, "sakura", 7.0), (-13.0, -4.6, "sakura", 6.2), (-13.2, 29.0, "sakura", 7.0), (-12.4, 35.2, "birch", 8.5))):
        T.mark(coll, "tree_y%d" % i, (x, y, 0), float(r.uniform(0, TAU)), kind=k, h=h)
    for i, (x, y, z, yaw, role) in enumerate(((-1.15, -33.2, .045, pi, "photo"), (1.5, -31.6, .045, pi - .1, "visitor"), (2.2, -32.4, .045, pi + .25, "visitor"), (.95, -14.9, 3.0, .15, "photo"), (-.4, 9.0, H, pi / 2, "visitor"), (6.2, 32.4, H, pi, "visitor"), (4.9, -9.4, .045, -1.2, "visitor"))):
        T.mark(coll, "folk_y%d" % i, (x, y, z), yaw, role=role)


# ============================================================================ 远景
def yume_far(coll):
    a = T.Asm("Yume_far", 1691)
    q4 = lambda P, c, k=1.0: a.put(K.Piece(P, [tuple(range(len(P)))]), "far", T.tone(c, k), 0)
    bx = lambda x0, x1, y0, y1, z0, z1, c, skip="b": a.put(box(x0, x1, y0, y1, z0, z1, skip), "far", c, 0)
    for (ya, za), (yb, zb) in zip(P := [(Y0, 0.0), (RY[N1 - 1], 3.0), (RY[N1] - D_, 3.0), (YT, H)], P[1:]):
        for x0, x1, c in ((-CW, -RW, "#BEB8AA"), (-RW, RW, "#A9A294"), (RW, CW, "#BEB8AA")):
            q4([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], c)
        for s in (-1, 1):
            for x, e in ((s * 2.0, s), (s * 1.75, -s)):
                V = [(x, ya, za - .7 if e == s else za), (x, yb, zb - .7 if e == s else zb), (x, yb, zb + 1.0), (x, ya, za + 1.0)]
                q4(V if e > 0 else V[::-1], "#B9B3A5", .95)
            q4([(x_, y_, z_) for x_, y_, z_ in ((s * 2.0, ya, za + 1.0), (s * 2.0, yb, zb + 1.0), (s * 1.75, yb, zb + 1.0), (s * 1.75, ya, za + 1.0))][::1 if s > 0 else -1], "#C6C0B3")
        if ya > SOLID - 2:
            q4([(-1.9, yb, zb - .7), (1.9, yb, zb - .7), (1.9, ya, za - .7), (-1.9, ya, za - .7)], "#7E7A70")
    q4([(-1.85, SOLID, 0), (-1.85, SOLID, 2.3), (-1.85, Y0, 0)][::-1], "#A9A395"); q4([(1.85, SOLID, 0), (1.85, SOLID, 2.3), (1.85, Y0, 0)], "#A9A395"); q4([(1.85, SOLID, 0), (-1.85, SOLID, 0), (-1.85, SOLID, 2.3), (1.85, SOLID, 2.3)], "#8F8A7D")

    def deck_(pt, hw, hi, lo, bot, bw, c, idx):
        k = [i for i in idx]
        for i, j in zip(k[:-1], k[1:]):
            A = lambda v, z: pt.at(i, v, z)
            B = lambda v, z: pt.at(j, v, z)
            for p, q, cc in (((hw, lo), (hw, hi), c), ((hw, hi), (hw - .28, hi), T.tone(c, 1.06)), ((hw - .28, hi), (hw - .28, 0), T.tone(c, .9)), ((hw - .28, 0), (-hw + .28, 0), "#8B8880"), ((-hw + .28, 0), (-hw + .28, hi), T.tone(c, .9)), ((-hw + .28, hi), (-hw, hi), T.tone(c, 1.06)), ((-hw, hi), (-hw, lo), c), ((-hw, lo), (-bw, bot), "#7E7A70"), ((-bw, bot), (bw, bot), "#6F6B62"), ((bw, bot), (hw, lo), "#7E7A70")):
                q4([A(*p), B(*p), B(*q), A(*q)], cc)
    deck_(PED, 1.88, 1.04, -.84, -1.30, .8, "#B1AA9D", list(range(0, len(PED.P), 3)) + ([len(PED.P) - 1] if (len(PED.P) - 1) % 3 else []))
    deck_(ROADP, 2.75, .92, -.42, -1.15, 1.3, "#B6B0A3", sorted({0, QS, len(ROADP.P) - 1, *range(QS, len(ROADP.P), 4)}))
    for s, x in ((-1, 8.88), (1, 14.32)):
        V = [(x, -46, -1.4), (x, -18.5, 0), (x, -18.5, float(rz(-18.5)) - .4), (x, -46, -1.35)]
        q4(V if s > 0 else V[::-1], "#ADA799")
    q4([(14.32, -18.5, 0), (8.88, -18.5, 0), (8.88, -18.5, 3.0), (14.32, -18.5, 3.0)], "#8F8A7D")
    bx(2.6, 14.8, *A1, 0, 5.75, "#C2BDB0"); bx(PLAZA[0], PLAZA[1], PLAZA[2], PLAZA[3], 0, H, "#B7B1A4"); bx(12.4, 15.4, 33.7, 36.0, 0, H, "#B7B1A4")
    xb, xc = 12.4 - 7.5, 12.4 - 9.0
    y0, y1 = 33.72, 36.0
    for (xa, za), (xb_, zb) in zip(L_ := [(xc - 7.5, 0), (xc, H / 2), (xb, H / 2), (12.4, H)], L_[1:]):
        q4([(xa, y0, za + .1), (xb_, y0, zb + .1), (xb_, y1, zb + .1), (xa, y1, za + .1)], "#BEB8AA"); q4([(xb_, y1, 0), (xa, y1, 0), (xa, y1, za + .6), (xb_, y1, zb + .6)], "#B1AB9D"); q4([(xa, y0, 0), (xb_, y0, 0), (xb_, y0, zb + .6), (xa, y0, za + .6)], "#A9A395")
    for x, y, z in ((0, -8.6, 3.6), (0, -1.2, 5.4), (0, 4.3, 6.1), (float(pcx(14)), 14, 6.1), (11.5, -6.6, 4.2), (float(rcx(15.5)), 15.5, 6.3)):
        bx(x - 1.05, x + 1.05, y - .45, y + .45, 0, z, "#A9A395", "bt")
    for y in (-21.6, -9.4, 1.9):
        z = float(nose(y)) + .2
        bx(-2.42, -2.30, y - .06, y + .06, z, z + 6.0, "#B7BDBE"); bx(-1.75, -.90, y - .15, y + .15, z + 5.97, z + 6.06, "#D6D8D3", "")
    x, y, z = PED.lie(12.6, 2.24, -.45)[0]
    bx(x - .06, x + .06, y - .06, y + .06, z, z + 6, "#B7BDBE")
    for y in (-31.0, -13.0, 4.5):
        p, _ = ROADP.lie(float(np.interp(y, ROADP.P[:, 1], ROADP.arc)), RWD + .66, -.1)
        bx(p[0] - .06, p[0] + .06, p[1] - .06, p[1] + .06, p[2], p[2] + 6.6, "#B7BDBE"); bx(p[0] - 1.8, p[0] - .9, p[1] - .15, p[1] + .15, p[2] + 6.57, p[2] + 6.66, "#D6D8D3", "")
    xs = [LOT[0], 2.0, LOT[1]]
    q4([(LOT[0], -39, .05), (LOT[1], -39, .05), (LOT[1], Y0, .05), (LOT[0], Y0, .05)], "#8E8D8A"); q4([(2.0, Y0, .05), (LOT[1], Y0, .05), (LOT[1], LOT[2], .05), (2.0, LOT[2], .05)], "#8E8D8A"); q4([(LOT[0], -46, -1.2), (LOT[1], -46, -1.0), (LOT[1], -39, .05), (LOT[0], -39, .05)], "#8E8D8A")
    for y0, y1, y2, y3 in ((5.0, 7.4, 8.2, 10.4), (19.6, 21.8, 22.6, 24.0)):
        g, c = "#6A9F43", "#A3A092"
        q4([(-15, y0, 0), (15, y0, 0), (13, y1, BH), (-13, y1, BH)], g if y0 < 10 else c); q4([(-13, y1, BH), (13, y1, BH), (13, y2, BH), (-13, y2, BH)], "#B3A98F"); q4([(-13, y2, BH), (13, y2, BH), (15, y3, 0), (-15, y3, 0)], c if y0 < 10 else g)
    q4([(-15, 10.4, .05), (15, 10.4, .05), (15, 19.6, .05), (-15, 19.6, .05)], "#ACA595")
    bx(-14.3, -11.5, -24.1, -21.9, 0, 2.4, "#C4BDAB"); bx(-14.6, -11.2, -24.4, -21.6, 2.4, 2.6, "#8C6F5E", "")
    a.done(coll, (0, 0, 0), occ=None)


def yume(coll):
    two = K.ensure_coll("AST_M16_yume2")
    todo = dict(ground=lambda n: ground(coll), road=lambda n: road(coll, n), deck=lambda n: pedway(coll, n), works=lambda n: works(two, n), stair=lambda n: stair(coll, n), props=lambda n: props(two, n), more=lambda n: more(two, n), plants=lambda n: plants(two, n))
    near = []
    for k, fn in todo.items():
        if not PART or k in PART:
            near.append(fn(list(near)))
    if not PART:
        puddles(two)
    marks(coll)


# ============================================================================ 入口
PACKS = {"yume": (yume, 170000, 5e6), "yume_far": (yume_far, 4000, 7e4)}


def main():
    for n in [q for q in K.argv() if q in PACKS] or list(PACKS):
        K.stage(floor=None)
        for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M5_Town_", "MAT_M13_", "MAT_M16_"))]:
            bpy.data.materials.remove(m)
        mats()
        NC.clear()
        coll = K.ensure_coll("AST_M16_" + n)
        fn, tri, size = PACKS[n]
        fn(coll)
        packs = {n: coll} if n == "yume_far" else {"yume": coll, "yume2": bpy.data.collections["AST_M16_yume2"]}
        for name, c in packs.items():
            obs = [o for o in c.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_"))]
            if not obs:
                continue
            P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in obs])
            print("【%s】%d 三角，x %.2f…%.2f y %.2f…%.2f z %.2f…%.2f" % (name, sum(K.tris_of(o) for o in obs), *[q for i in range(3) for q in (P[:, i].min(), P[:, i].max())]), flush=True)
            if not PART and not os.environ.get("M16_DRY"):
                st = X.export(name, c)
                print("【%s】三角 %d，bin %.2f MB" % (name, st["tris"], st["bytes"] / 1e6), flush=True)
                if st["tris"] > tri or st["bytes"] > size:
                    raise SystemExit("超出面数或体积上限")
        if SHOT:
            shots(n, list(packs.values()))
        for ob in [o for c in packs.values() for o in c.objects]:
            bpy.data.objects.remove(ob)


def backdrop():
    """检查图的背景：照网页里的真实比例立一座富士山，地面跟着场地南缘往下落。"""
    sc = bpy.context.scene.collection
    a = T.Asm("STAGE_Fuji", 5)
    prof = [(16000, 0), (15900, 260), (12000, 560), (8000, 1020), (5500, 1480), (3500, 2080), (2000, 2700), (1000, 3300), (380, 3720), (300, 3690)]
    r = np.random.default_rng(3)
    n = 72
    t = np.arange(n) * TAU / n
    V, C = [], []
    for q, z in prof:
        w = 1 + .05 * np.sin(t * 9 + q) * (q < 6000) + .03 * r.normal(0, 1, n) * (q < 9000)
        V.append(np.stack([q / 4 * w * np.cos(t) - .9, 4747 + q / 4 * w * np.sin(t), np.full(n, z / 3.6 + 18.0)], 1))
        snow = np.clip((z + 260 * np.sin(t * 11 + 1) + 180 * np.sin(t * 23) - 2250) / 500, 0, 1)[:, None]
        C.append(K.to_lin("#6F88A6") * (1 - snow) + K.to_lin("#F1F3F6") * snow)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
    a.put(K.Piece(np.concatenate(V), F), "far", "#FFFFFF", 0, k=np.concatenate(C), smooth=True)
    a.done(sc, occ=None)
    col, brk = K.tex("TEX_M4_StageGrass", K._stage_grass)
    m, nt = K.B.new_mat("MAT_STAGE_Floor")
    c, _ = K.tex_pair(nt, col, brk, 9.0, box=True, space="World")
    nt.emit(nt.haze(nt.mix(nt.smooth(K.raw_light(nt), 0.42, 1.30), K.V2._shade(nt, c), c)))
    xs, ys = np.unique(np.r_[-3000, -400, -60, np.arange(-20, 21, 2), 60, 400, 3000]), np.unique(np.r_[-3000, -400, -90, -60, -52, np.arange(-50, -38, 1), np.arange(-38, 41, 6), 60, 400, 3400])
    X_, Y_ = np.meshgrid(xs, ys)
    z = np.where(Y_ < -46, np.interp(Y_, [-90, -50, -46], [-2.6, -1.75, 0]) + np.where(Y_ > -50, gz(np.clip(X_, -16, 16), -46.0) * np.clip((Y_ + 50) / 4, 0, 1), 0), gz(np.clip(X_, -16, 16), np.clip(Y_, -46, 0))) - .012
    k = len(xs)
    me = bpy.data.meshes.new("STAGE_Floor")
    me.from_pydata(np.stack([X_.ravel(), Y_.ravel(), z.ravel()], 1).tolist(), [], [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(ys) - 1) for i in range(k - 1)])
    me.materials.append(m)
    sc.objects.link(bpy.data.objects.new("STAGE_Floor", me))


def shots(n, colls):
    tmp = K.ensure_coll("STAGE_Props")
    g = K.Geo()
    r = np.random.default_rng(5)
    for ob in [o for c in colls for o in c.objects]:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
        elif ob.name.startswith("MARK_folk"):
            x, y, z = ob.location
            g.add(K.lathe([(.20, 0), (.24, .6), (.20, 1.2), (.24, 1.36), (.08, 1.42)], 8).move(x, y, z), K.to_lin(["#E9E2D2", "#5F87A8", "#C98A52"][int(r.integers(3))]), 0, True); g.add(K.lathe([(.01, 1.40), (.11, 1.46), (.12, 1.56), (.01, 1.66)], 8).move(x, y, z), K.to_lin("#4A3A32"), 0, True)
        elif ob.name.startswith("MARK_tree"):
            x, y, z = ob.location
            h = ob["h"]
            g.add(K.tube([(x, y, z - .3), (x + .2, y, z + h * .45)], [.20, .14], 7), K.to_lin("#5E4A42"))
            for _ in range(7):
                q, d = r.uniform(0, TAU), r.uniform(0, h * .26)
                g.add(K.lathe([(.01, -.6), (.8, -.35), (1, .1), (.6, .5), (.01, .62)], 7, r, .12).size(h * .20).move(x + d * cos(q), y + d * sin(q), z + h * r.uniform(.55, .85)), K.to_lin("#F0C3CC" if ob["kind"] == "sakura" else "#7FA557") * r.uniform(.85, 1.1), 0, True)
    if g.n:
        g.to_object("STAGE_Props", tmp, [W.R.PG.mat_vcol("MAT_STAGE_Prop")])
    if "STAGE_Fuji" not in bpy.data.objects:
        backdrop()
    only = [q for q in os.environ.get("M16_VIEWS", "").split(",") if q]
    for name, eye, look, lens, res in VIEWS:
        if (not only or name in only) and (n == "yume" or name in ("photo", "top", "east", "back")):
            K.shoot(os.path.join(SHOT, "%s_%s.png" % (n, name)), eye, look, lens, res, samples=int(os.environ.get("M16_SAMPLES", 8)))
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)


VIEWS = [("photo", (.15, -44.6, 1.25), (.15, 4.0, 6.9), 62, (880, 1180)), ("wide", (-.6, -36.5, 1.65), (.9, 0, 5.2), 26, (900, 1200)), ("eye", (-.9, -30.6, 1.62), (.6, -20, 2.4), 26, (1300, 900)), ("steps", (-.9, -28.6, 1.3), (-.7, -24.5, .8), 30, (1200, 900)), ("mid", (1.0, -13.6, 4.6), (-1.2, -8.0, 4.9), 24, (1200, 950)),
         ("up", (.2, -1.6, 7.9), (.9, 9, 8.4), 24, (1300, 900)), ("deck", (.3, 5.6, 9.1), (2.2, 18, 8.4), 24, (1300, 900)), ("under", (6.6, -15.5, 1.65), (6.0, 6, 3.6), 20, (1300, 900)), ("lot", (7.0, -33, 1.65), (4.0, -8, 3.4), 24, (1300, 900)), ("river", (-13.0, 9.4, 3.2), (6.0, 16.5, 2.6), 22, (1300, 900)),
         ("plaza", (13.8, 25.4, 9.3), (3.6, 32.6, 8.2), 20, (1300, 900)), ("north", (-11, 39.5, 1.9), (6, 33.5, 3.6), 22, (1300, 900)), ("west", (-24, -16, 6.0), (0, -6, 4.0), 30, (1300, 800)), ("top", (-34, -52, 46), (1, -4, 0), 32, (1300, 1000)), ("east", (46, -30, 24), (4, -4, 3), 34, (1300, 900)), ("back", (-26, 62, 22), (3, 14, 4), 34, (1300, 900)), ("left", (-6.4, -29.6, 1.65), (-2.4, -20, 3.2), 24, (1200, 950)), ("g_top", (1.05, 6.6, 9.35), (3.0, 22, 8.4), 24, (1280, 720)), ("g_side", (-11.5, -21.5, 1.7), (-1.0, 3.5, 2.6), 26, (1280, 720)), ("g_wall", (8.4, -5.0, 1.9), (8.4, 5.6, 2.9), 24, (1280, 720)), ("g_back", (-14, 42, 3.4), (5.5, 30, 3.0), 26, (1280, 720)),
         ("g_step", (-.2, -31.4, 1.7), (.3, -20, 2.0), 24, (1280, 720)), ("near", (-1.0, -25.2, 1.75), (-.7, -23.4, .75), 34, (1280, 800)), ("pave", (1.0, 10.8, 9.0), (1.6, 14.0, 7.5), 30, (1280, 800)), ("chan", (-7.6, -15.5, 1.65), (-4.0, 4.0, .4), 24, (1280, 800)), ("sluice", (-6.2, .6, 1.6), (-4.6, 5.0, .9), 28, (1280, 800)), ("pier", (6.6, -10.4, 1.65), (11.2, -6.2, 2.4), 26, (1000, 1000)), ("riverN", (6.8, 18.6, 1.7), (7.2, 6.8, 2.6), 24, (1280, 800))]

if __name__ == "__main__":
    main()
