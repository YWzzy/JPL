"""《风过青湾》M16 下吉田駅：shimoyoshida（附 shimoyoshida_far）。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m16_shimoyoshida.py -- shimoyoshida shimoyoshida_far
调试的环境变量和 m16_konbini.py 相同（M16_SHOT / M16_VIEWS / M16_PART / M16_DRY / M16_NIGHT / M16_MAP）。

经典机位：站在站台棚东头的露天段沿着铁轨朝 +X 看，铁轨、架线柱、富士山（方位 +X 逆时针 25°）成一条线；另一张（eave）在棚西头，棚檐、球灯压在画面右边，左边场地外 (−0.2, 23.9) 那栋房子会挡住山脚。
铁轨不在这里：地图上自带，中线在 y = +11.2，轨面高 0.25（ways.js）。站台边缘离中线 1.7 m，和河口湖駅一样，所以探出场地框 0.3 m；列车半宽 1.4，两边各留 0.3。
走法：广场 → 门廊三步台阶或坡道 → 站房（地面 0.45）→ 检票口 → 过道 → 三步台阶或 1:12 坡道 → 站台（0.95）；站台西头另有一道坡下到草地。
图集类、自己亮的材质、检查图背景、散件摆放都借 m16_konbini；站台、栅栏、长椅、钟、转向架借 m13_rail。

尺寸来历
  查到的：1929-06-19 开业；站房是木造平屋、左右对称的“楼房式”门脸，仿当时的名古屋駅，记录里 1950 年改建过；2009-07-18 由水戸岡鋭治改修，挑空大厅、天井画、大厅中间一张桌子、照富士山棱线做的长椅
          （tabi-mag.jp/yn0053、serai.jp/tour/104069）；旁边的蓝色寝台客车露台 2011-04-29 开放，摆的是 14 系客车（tabi-mag.jp/yn0220、en.wikipedia Shimoyoshida Station），据前者 2026-04 已关闭。任务里写“约 1929 年建”，和查到的 1950 年改建不一样，外形没有因此改。
          站台实际是一岛两线，地图上只有一条线，所以做成贴着站房的一侧站台。
  按照片估的：站台宽、棚高、棚下球灯和展示角的样子。
  推测的：站房长宽高、门窗、屋里布置、寝台客车 19.6 × 2.9 × 4.1 m（按 20 米级客车）、广场的大小。车名“青湾”、头牌图案是虚构的。
"""
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
_boot = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = _boot
spec.loader.exec_module(_boot)
KB = _boot.load("m16_konbini")
S8, RL, R, T, K, X, PG = KB.S8, KB.RL, KB.R, KB.T, KB.K, KB.X, KB.PG

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
hexk, lerp, box, quad, poly, front, pic, discpic, grid, lined, inside, scatter = KB.hexk, KB.lerp, T.box, T.quad, T.poly, KB.front, KB.pic, KB.discpic, KB.grid, KB.lined, KB.inside, KB.scatter
fill, lay, at, ln, dot, write, shades = R.fill, R.lay, R.at, R.ln, R.dot, R.write, R.shades
KB.INSIDE.update(paver="iwall", rubber="ipaint", signcloth="iprint", stone="iwall")
halo = KB.halo

T.GLYPH.update({
    "き": [[(.14, .78), (.82, .82)], [(.12, .58), (.86, .62)], [(.40, .96), (.72, .40)], [(.20, .28), (.36, .08), (.76, .08)]], "っ": [[(.22, .40), (.60, .52), (.80, .36), (.66, .14), (.40, .06)]],
    "ぷ": [[(.40, .90), (.58, .80)], [(.52, .72), (.36, .56), (.56, .36), (.44, .12), (.28, .16)], [(.16, .40), (.08, .16)], [(.74, .44), (.90, .20)], [(.86, .98), (.78, .90), (.86, .82), (.94, .90), (.86, .98)]],
    "出": [[(.50, .96), (.50, .10)], [(.20, .80), (.20, .54), (.80, .54), (.80, .80)], [(.12, .40), (.12, .08), (.88, .08), (.88, .40)]],
    "江": T._W3 + [[(.44, .84), (.94, .84)], [(.69, .84), (.69, .14)], [(.38, .12), (.98, .12)]], "寺": [[(.22, .84), (.78, .84)], [(.50, .98), (.50, .62)], [(.06, .62), (.94, .62)], [(.06, .42), (.94, .42)], [(.66, .54), (.66, .06), (.52, .10)], [(.28, .32), (.38, .18)]],
    "池": T._W3 + [[(.38, .58), (.92, .70), (.88, .34), (.78, .38)], [(.66, .94), (.66, .28)], [(.50, .80), (.50, .14), (.58, .07), (.96, .08), (.96, .22)]],
    "温": T._W3 + [[(.46, .92), (.46, .56), (.86, .56), (.86, .92), (.46, .92)], [(.46, .74), (.86, .74)], [(.42, .42), (.42, .08)], [(.42, .42), (.90, .42), (.90, .08)], [(.58, .42), (.58, .08)], [(.74, .42), (.74, .08)], [(.34, .07), (.98, .07)]],
    "泉": [[(.46, .98), (.36, .88)], [(.22, .86), (.22, .54), (.78, .54), (.78, .86), (.22, .86)], [(.22, .70), (.78, .70)], [(.50, .54), (.50, .04), (.40, .08)], [(.14, .40), (.40, .40), (.26, .18), (.08, .08)], [(.84, .46), (.60, .32)], [(.58, .36), (.74, .18), (.94, .08)]],
    "葭": [[(.06, .86), (.94, .86)], [(.32, .98), (.32, .76)], [(.68, .98), (.68, .76)], [(.10, .68), (.46, .68), (.46, .50), (.10, .50)], [(.14, .68), (.14, .04)], [(.14, .32), (.46, .32)], [(.14, .16), (.46, .16)], [(.56, .68), (.90, .68), (.90, .50), (.56, .50)],
          [(.54, .36), (.86, .36), (.74, .16), (.52, .04)], [(.58, .30), (.74, .14), (.96, .04)]],
    "刻": [[(.30, .98), (.30, .86)], [(.04, .84), (.58, .84)], [(.30, .82), (.14, .62), (.40, .62)], [(.44, .66), (.22, .36), (.04, .24)], [(.46, .46), (.28, .20), (.06, .04)], [(.34, .24), (.52, .08)], [(.70, .86), (.70, .30)], [(.90, .94), (.90, .06), (.80, .10)]],
    "表": [[(.14, .86), (.86, .86)], [(.20, .70), (.80, .70)], [(.06, .54), (.94, .54)], [(.50, .98), (.50, .54)], [(.46, .54), (.28, .34), (.06, .22)], [(.30, .36), (.30, .06), (.48, .14)], [(.80, .46), (.62, .34)], [(.52, .52), (.66, .24), (.95, .05)]],
    "年": [[(.30, .98), (.10, .68)], [(.24, .82), (.88, .82)], [(.28, .58), (.82, .58)], [(.28, .58), (.28, .34)], [(.04, .34), (.96, .34)], [(.56, .82), (.56, .02)]],
    "X": [[(.12, .95), (.80, .05)], [(.80, .95), (.12, .05)]], "B": [[(.18, .05), (.18, .95), (.56, .92), (.68, .74), (.54, .54), (.18, .52)], [(.54, .54), (.76, .34), (.60, .08), (.18, .05)]],
})

# ============================================================================ 图集
SIGN = KB.Sheet("TEX_M16_shimoyoshida_Sign", 1024)
BRN, CREAMC, NAVY = ["#5B3A2C", "#533427", "#644232"], "#F6EEDC", "#2B3A4C"
FJ = lambda p, r, x, y, w, h, b="#5B7FA6", s="#FBF7EC": R.fuji(p, r, x, y, w, h, b, s)


@SIGN.cell("name", 512, 104, "#5B3A2C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, BRN, n=4); write(p, r, "下吉田駅", .62, .17, .66, CREAMC, gap=1.42, w=.14)


@SIGN.cell("ekimei", 384, 200, "#F3EFE2")
def _(p, r, W):
    """复古站名标：白底，平假名大字，下面一道色带，两头写着隔壁站。"""
    fill(p, 0, 0, W, 1, ["#F5F1E5", "#EFEADB"], n=8); write(p, r, "しもよしだ", .23, .52, .27, NAVY, gap=1.10, w=.14); write(p, r, "下吉田", .62, .355, .125, NAVY, gap=1.25); write(p, r, "SHIMOYOSHIDA", .27, .845, .085, NAVY, gap=1.08, w=.15)
    fill(p, 0, .235, W, .315, ["#8C3B2E", "#96443A"], n=2, over=1.02); at(p, [(W / 2, .275)], .20, .08, "#F0B648", 0, da=0)
    write(p, r, "←月江寺", .08, .07, .115, NAVY, gap=1.05); write(p, r, "葭池温泉前→", 1.06, .07, .115, NAVY, gap=1.05)


@SIGN.cell("lit", 256, 144, "#6B4430")
def _(p, r, W):
    """棚下的灯箱：棕底，山形、站名。"""
    fill(p, 0, 0, W, 1, ["#7A4E34", "#734830", "#83563A"], n=7); FJ(p, r, W / 2, .52, .95, .40, "#C98A55", "#FBE9C6")
    write(p, r, "下吉田", .46, .20, .26, "#FBE9C6", gap=1.18, w=.14); write(p, r, "SHIMOYOSHIDA", .40, .07, .085, "#FBE9C6", gap=1.02, w=.15)
    for q in (.03, .97):
        ln(p, .03, q, W - .03, q, .025, "#D9A868")


@SIGN.cell("post", 56, 288, "#4A3228")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#4A3228", "#442D24", "#523A2E"], n=2, horiz=False); write(p, r, "しもよしだ", .035, .80, .125, CREAMC, gap=1.22, vert=True, w=.15)


@SIGN.cell("time", 224, 176, "#F6F1E4")
def _(p, r, W):
    """时刻表：左右两栏。"""
    fill(p, 0, 0, W, 1, ["#F7F3E8", "#F2EDDF"], n=8); fill(p, 0, .84, W, 1, ["#3E5F8C"], n=2, over=1.02); write(p, r, "時刻表", .42, .86, .115, "#F7F3E8", gap=1.2, w=.14)
    for s in (0, 1):
        x0 = .05 + s * .62; fill(p, x0, .74, x0 + .56, .82, [("#8C3B2E", "#4F7A56")[s]], n=1, over=1.0); write(p, r, ("大月", "河口湖")[s], x0 + .10, .752, .055, "#F7F3E8", gap=1.2)
        for k in range(12):
            y = .69 - k * .055; write(p, r, str(6 + k), x0 + .02 + (.02 if k < 4 else 0), y, .034, "#8C3B2E", gap=.72, w=.16)
            for j in range(int(r.integers(2, 5))):
                write(p, r, "%02d" % int(r.integers(0, 60)), x0 + .16 + j * .10, y, .032, "#33393D", gap=.75, w=.14)


@SIGN.cell("fare", 352, 144, "#EFE6CC")
def _(p, r, W):
    """路线和票价图：一条线串着各站，山和湖画在旁边。"""
    fill(p, 0, 0, W, 1, ["#EFE6CC", "#E9DFC2"], n=7); FJ(p, r, 1.98, .10, .80, .50, "#7F9CBC"); at(p, [(1.02, .20)], .62, .16, "#8FC0D6", .05, "leaf")
    P = [(.14, .80), (.44, .74), (.74, .80), (1.04, .72), (1.34, .74), (1.60, .62), (1.40, .42), (1.10, .34)]
    for a_, b in zip(P[:-1], P[1:]):
        ln(p, *a_, *b, .030, "#8C3B2E")
    for i, q in enumerate(P):
        dot(p, *q, .075 if i != 3 else .13, "#8C3B2E"); dot(p, *q, .045 if i != 3 else .08, "#F6F1E4" if i != 3 else "#F0B648"); write(p, r, "%d0" % (17 + i * 4 % 9), q[0] - .06, q[1] - .13, .055, "#33393D", gap=.72)
    write(p, r, "大月", .05, .88, .08, NAVY); write(p, r, "下吉田", .92, .84, .085, "#8C3B2E"); write(p, r, "河口湖", .84, .20, .08, NAVY)


@SIGN.cell("ceil", 384, 384, "#8FC0D6")
def _(p, r, W):
    """大厅天井画：中间富士，四角的云和花，一圈金线。"""
    fill(p, 0, 0, 1, 1, ["#9CC9DC", "#8FC0D6", "#A9D2E0"], n=9); FJ(p, r, .5, .20, .86, .52, "#4F74A0"); dot(p, .77, .74, .13, "#D9553C")
    for k in range(6):
        R.cloudband(p, r, .06 + .13 * k, .36 + .13 * k, .16 + .055 * (k % 2), .035, "#F6EFDD", 3)
    for i in range(18):
        t = i * TAU / 18; x, y = .5 + .43 * cos(t), .5 + .43 * sin(t); R.petals(p, r, x, y, .085, ("#F3C6CF", "#F6F1E2", "#E9A54A")[i % 3], "#C8503E")
    for a_, b in (((.02, .02), (.98, .02)), ((.98, .02), (.98, .98)), ((.98, .98), (.02, .98)), ((.02, .98), (.02, .02))):
        ln(p, *a_, *b, .028, "#C9A24C")


def _poster(name, cols, fn):
    @SIGN.cell(name, 120, 176, cols[0])
    def _(p, r, W):
        fill(p, 0, 0, W, 1, cols, n=9); fn(p, r, W)
        for q in (.012, .988):
            ln(p, 0, q, W, q, .03, "#EFE3C6")
        for q in (.018, W - .018):
            ln(p, q, 0, q, 1, .03, "#EFE3C6")


def _train(p, r, W):
    FJ(p, r, W * .5, .42, .62, .40, "#5B7FA6"); fill(p, 0, .03, W, .40, ["#8DB167", "#7DA35B"], n=5, over=1.0)
    for k in range(7):
        at(p, [(W * .5, .06 + k * .048)], .30 - k * .026, .016, "#6B5140", 0, da=0)
    fill(p, W * .5 - .095, .24, W * .5 + .095, .46, ["#2F5E9C", "#2A5690"], n=3, over=1.0); fill(p, W * .5 - .07, .37, W * .5 + .07, .44, ["#DCE9EC"], n=1, over=1.0); write(p, r, "富士山", .13, .84, .115, "#8C3B2E", gap=1.2, w=.15)


def _night(p, r, W):
    for _ in range(26):
        dot(p, r.uniform(.06, W - .06), r.uniform(.45, .95), r.uniform(.008, .020), "#F6EFC8")
    dot(p, W * .72, .80, .13, "#F6E7A8"); FJ(p, r, W * .42, .30, .70, .36, "#2F4468", "#DCE6F0"); fill(p, .03, .16, W - .03, .28, ["#2F62A8", "#2A5898"], n=2, over=1.0); at(p, [(.12 + k * .11, .225) for k in range(5)], .070, .045, "#F6E7A8", 0, da=0)
    write(p, r, "青湾", .20, .035, .11, "#F6E7A8", gap=1.3, w=.15)


def _onsen(p, r, W):
    FJ(p, r, W * .5, .46, .62, .34, "#8C5A56", "#FBEBD2"); fill(p, .02, .22, W - .02, .46, ["#7FB0BE", "#8CBBC6"], n=4, over=1.0)
    for dx in (-.12, 0, .12):
        at(p, [(W * .5 + dx, .40)], .17, .030, "#F6F1E4", pi / 2 + .2 * (-1) ** int(dx * 10), "leaf")
    write(p, r, "温泉", .17, .045, .15, "#8C3B2E", gap=1.15, w=.15)


def _fes(p, r, W):
    for x, y, d, c in ((.24, .72, .34, "#E9694A"), (.50, .56, .26, "#F0C34E"), (.20, .44, .20, "#8FC4DA")):
        for k in range(12):
            t = k * TAU / 12; ln(p, x + .25 * d * cos(t), y + .25 * d * sin(t), x + .5 * d * cos(t), y + .5 * d * sin(t), .014, c)
        dot(p, x, y, d * .22, "#F6EFC8")
    fill(p, .02, .02, W - .02, .24, ["#2B3A5C"], n=3, over=1.0); write(p, r, "火祭", .16, .06, .15, "#F6E7A8", gap=1.2, w=.15)


_poster("po_train", ["#BFDDE2", "#B2D4DB", "#CDE5E6"], _train)
_poster("po_night", ["#22335A", "#1E2E52", "#283A64"], _night)
_poster("po_onsen", ["#F0C48E", "#ECBB80", "#F4CF9E"], _onsen)
_poster("po_fes", ["#2E3560", "#293058", "#343C6A"], _fes)


def _head(name, bg, ink, fn):
    @SIGN.cell(name, 104, 104, bg)
    def _(p, r, W):
        fill(p, 0, 0, 1, 1, [bg, K.srgb(bg) * 1.05], n=6); fn(p, r); R.ring(p, .5, .5, .43, .495, ink)


_head("h_wan", "#2A5A9C", "#F6F1E4", lambda p, r: (KB.wave(p, .5, .34, .46, "#DCE9EC"), write(p, r, "青湾", .21, .54, .27, "#F6F1E4", gap=1.12, w=.15)))
_head("h_yama", "#8C3B2E", "#F0D79A", lambda p, r: (FJ(p, r, .5, .22, .66, .36, "#D9A05A", "#FBF7EC"), write(p, r, "山", .38, .60, .24, "#F6EEDC", w=.16)))
_head("h_tsuki", "#2B3450", "#E9C96A", lambda p, r: (dot(p, .62, .62, .34, "#F6E7A8"), dot(p, .70, .67, .29, "#2B3450"), write(p, r, "月", .18, .22, .30, "#F6EEDC", w=.16)))
_head("h_hana", "#4F7A56", "#F6F1E4", lambda p, r: (R.petals(p, r, .5, .60, .46, "#F3C6CF", "#C8503E"), write(p, r, "花", .37, .13, .24, "#F6EEDC", w=.16)))


@SIGN.cell("kippu", 256, 56, "#5B3A2C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, BRN, n=2); write(p, r, "きっぷうりば", .40, .18, .62, CREAMC, gap=1.02, w=.15)


@SIGN.cell("deguchi", 192, 56, "#E0A93A")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#E0A93A", "#D9A030"], n=2); write(p, r, "出口→", .42, .18, .62, "#33302A", gap=1.18, w=.15)


@SIGN.cell("noriba", 192, 56, "#2F5E9C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#2F5E9C", "#2A5690"], n=2); write(p, r, "←大月", .28, .18, .62, "#F6F3E9", gap=1.18, w=.15)


@SIGN.cell("cafe", 256, 80, "#6E8A5E")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#587852", "#527049", "#5F8059"], n=3); write(p, r, "コーヒー", .84, .20, .55, "#F6EEDC", gap=1.02, w=.15)
    for k in range(5):
        at(p, [(.45, .24 + k * .09)], .32 + .03 * k, .11, "#F6EEDC", 0, da=0)
    R.ring(p, .68, .44, .07, .12, "#F6EEDC"); [at(p, [(.45 + dx, .80)], .22, .05, "#F6EEDC", pi / 2 + .2, "leaf") for dx in (-.08, .06)]


@SIGN.cell("menu", 128, 144, "#3F4A42")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#3E4841", "#394239", "#455048"], n=6); write(p, r, "本日", .24, .80, .14, "#F0D79A", gap=1.25)
    for i, (t, y) in enumerate((("コーヒー", "400"), ("アイス", "350"), ("うどん", "600"), ("おにぎり", "180"))):
        write(p, r, t, .07, .62 - i * .15, .085, "#EDE6D2", gap=1.04, w=.13); write(p, r, y, .60, .62 - i * .15, .080, "#F0D79A", gap=.78, w=.13)


@SIGN.cell("taxi", 128, 56, "#F0B648")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F0B648", "#EAAE3C"], n=2); write(p, r, "TAXI", .16, .18, .62, "#33302A", gap=.82, w=.17)


@SIGN.cell("cwin", 160, 144, "#4A6C76")
def _(p, r, W):
    """寝台客车的大窗：拉开一半的窗帘、上下铺、扶梯、小桌。"""
    fill(p, 0, 0, W, 1, ["#5F828C", "#587A84", "#688C95"], n=6); fill(p, .16, .18, W - .16, .90, ["#A9CCD0", "#B6D5D6", "#9CC1C8"], n=5, over=1.0)
    for x in (.16, W - .16):
        fill(p, x - .15, 0, x + .13, 1, ["#C9B07E", "#D3BC8C", "#BEA470"], n=5, horiz=False, over=1.0)
    at(p, [(W / 2, .56)], .72, .07, "#7F6A54", 0, da=0); at(p, [(W / 2, .20)], .66, .14, "#4F6FA0", 0, da=0); at(p, [(W / 2, .90)], .94, .07, "#E6DFC8", 0, da=0)
    for x, y in ((.45, .62), (.72, .55), (.62, .74)):
        at(p, [(x, y)], .34, .030, "#DCEBEA", .95, da=0)


@SIGN.cell("cband", 192, 40, "#F3F1E8")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F3F1E8", "#ECEADF"], n=1); write(p, r, "SEIWAN", .55, .20, .60, "#2A4A80", gap=1.0, w=.17); dot(p, .30, .5, .40, "#F0B648"); dot(p, 4.40, .5, .40, "#F0B648")


@SIGN.cell("cdest", 160, 48, "#23282C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F0EEE4", "#E9E6DA"], n=2); write(p, r, "青湾", .30, .16, .66, "#2A4A80", gap=1.2, w=.15); write(p, r, "大月", 1.95, .20, .58, "#8C3B2E", gap=1.15, w=.14)


@SIGN.cell("kanko", 320, 176, "#DCE3B8")
def _(p, r, W):
    """观光地图：车站、塔、本町的街、湖、富士山，小路连着，几个圆点编号。"""
    fill(p, 0, 0, W, 1, ["#DCE3B8", "#D4DDAE", "#E2E7C2"], n=9); fill(p, 0, .88, W, 1, ["#8C3B2E"], n=2, over=1.02); write(p, r, "下吉田", .10, .895, .085, "#F6F1E4", gap=1.2); FJ(p, r, .52, .12, .82, .46, "#6E8FB0"); at(p, [(1.42, .20)], .60, .18, "#88C0DC", .06, "leaf"); write(p, r, "河口湖", 1.24, .17, .06, "#2F5E86", gap=1.1)
    P = [(1.70, .78), (1.30, .70), (1.02, .60), (.98, .42), (1.14, .30), (1.40, .27)]
    for a_, b in zip(P[:-1], P[1:]):
        ln(p, *a_, *b, .022, "#F6F2E4")
    for a_, b in zip([(0, .74), (.6, .70), (1.2, .52), (1.8, .56)][:-1], [(0, .74), (.6, .70), (1.2, .52), (1.8, .56)][1:]):
        ln(p, *a_, *b, .030, "#4B5254"); ln(p, *a_, *b, .010, "#F6F2E4")
    for i, q in enumerate(P):
        dot(p, *q, .085, ("#C8503E", "#3E5F8C", "#4F7A56")[i % 3]); write(p, r, str(i + 1), q[0] - .018, q[1] - .026, .055, "#F6F2E4", w=.18)
    for k in range(5):                                                       # 五重塔
        at(p, [(1.55, .60 + k * .045)], .12 - .012 * k, .022, "#B5432F", 0, da=0)
    at(p, np.stack([r.uniform(.05, W - .05, 60), r.uniform(.05, .82, 60)], 1), .045, .030, ["#8DB167", "#7DA35B", "#9BBC74"], 1.2, "leaf", da=.6)


@SIGN.cell("cnum", 176, 40, "#24477F")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#24477F", "#214274"], n=1); write(p, r, "B 14 701", .42, .16, .66, "#F1F0E8", gap=.80, w=.16)


def _big(name, cols, fn):
    @SIGN.cell(name, 160, 232, cols[0])
    def _(p, r, W):
        fill(p, 0, 0, W, 1, cols, n=11); fn(p, r, W)


def _lake(p, r, W):
    FJ(p, r, W * .5, .44, .64, .38, "#4F74A0"); fill(p, 0, .10, W, .45, ["#6FA9C4", "#7DB5CC", "#5F9AB8"], n=7, over=1.0)
    for k in range(9):
        at(p, [(W * .5 + r.normal(0, .06), .42 - k * .028)], .46 - .040 * k, .016, "#DCE9EC", 0, "leaf", da=.02)
    at(p, [(.22, .22)], .20, .045, "#6B4630", .04, da=0); ln(p, .22, .24, .22, .36, .010, "#6B4630"); at(p, [(.255, .30)], .12, .055, "#F6F1E4", pi / 2 - .2, "leaf")
    fill(p, 0, 0, W, .10, ["#F6F1E4"], n=1, over=1.02); write(p, r, "河口湖", .13, .018, .062, "#2B3A4C", gap=1.5, w=.14); write(p, r, "湖", .06, .80, .13, "#8C3B2E", w=.14)


def _bloom(p, r, W):
    FJ(p, r, W * .56, .22, .66, .40, "#6E8FB0")
    for k in range(5):
        at(p, [(.20, .30 + k * .075)], .15 - .016 * k, .030, "#B5432F", 0, da=0); at(p, [(.20, .335 + k * .075)], .07, .032, "#F3EADA", 0, da=0)
    ln(p, 0, .95, W * .9, .74, .022, "#5B4238")
    for _ in range(46):
        x = r.uniform(0, W); R.petals(p, r, x, .95 - .24 * x / W + r.normal(0, .055), .062, ("#F3C6CF", "#F6DCE0", "#E9A5B4")[int(r.integers(3))], "#C8503E")
    fill(p, 0, 0, W, .13, ["#8C3B2E", "#96443A"], n=2, over=1.02); write(p, r, "下吉田", .16, .032, .075, "#F6F1E4", gap=1.6, w=.14)


_big("big_lake", ["#F3D9B0", "#EFCF9E", "#F6E2C2"], _lake)
_big("big_bloom", ["#BFE0E6", "#B2D8E0", "#CDE8EA"], _bloom)
SIGN.pack()


def more(pre):
    """铁道那套材质：道砟、橡胶五金、车漆。"""
    for k, t, sp in (("ballast", RL.B8.tex_gravel(), 1.3), ("rubber", RL.C7.tex_trim(), 1.2), ("carpaint", RL.C7.tex_paint(), 3.2)):
        KB.M.put(k, K.mat_paint(pre + k.capitalize(), *t, sp), K.mean_hex(t[0]))
    KB.M.put("carpane", K.mat_paint(pre + "CarPane", *T.tex_glass(), 1.0), np.ones(3))
    for k in ("head", "tail"):
        KB.M.put(k, K.mat_flat(pre + k.capitalize(), "#F4F1E2" if k == "head" else "#C8443A"), np.ones(3), dict(glow=1, glowColor="#FFF0C8" if k == "head" else "#FF4A36"))


# ============================================================================ 尺寸
BOX = (-32, 32, -15, 9.2)
TRK, EDGE, PZ, PB, PX0, PX1 = 11.2, 9.5, .95, 4.9, -27.0, 31.4                  # 铁轨中线、站台边、台面高、站台后沿、平的部分两头
FL, BXL, BXR, BF, BB, CL, CR, CF = .45, -11.5, 10.5, -6.6, 2.2, -5.0, 4.0, -7.1    # 站房地面高、左右、两翼前墙、后墙；中间一座的左右、前墙
ZW, ZC = 3.20, 5.75                                                             # 两翼、大厅的天花高
CXX = (-17.0, 11.6)                                                             # 站台棚两头
POSTX, POSTY = [-16.0 + 4.5 * i for i in range(7)], (5.35, 7.5)
CAR = (21.7, 2.35, 9.75)                                                        # 寝台客车中心、半长
DECKB = (13.0, 30.6, -3.7, .35, .45)                                            # 露台
MASTS = (-31.2, -19.5, 12.4, 31.3)                                              # 架线柱
WALL, WOOD, DARK, TRIM = "#EFE9DA", "#6E4A35", "#4B3428", "#D9D0BC"
LOTZ = .04
_UX = np.arange(-32, 33, 2.0)
SOUTH = {-15: (1.81, 1.7, 1.55, 1.39, 1.26, 1.12, 1.29, 1.26, .73, .37, .65, .72, .49, .21, .17, .19, .14, .16, .15, .06, .02, .09, .10, .03, .01, 0, .01, .04, .08, .07, 0, 0, .04),
         -14: (1.45, 1.37, 1.3, 1.16, .86, .76, 1.06, 1.06, .58, .13, .41, .51, .33, .17, .15, .07, .07, .12, .12, .04, 0, .03, .05, 0, 0, 0, 0, .01, .05, .05, 0, 0, 0),
         -13: (1.09, 1.03, 1.11, 1.03, .59, .49, .80, .83, .42, 0, .16, .31, .17, .14, .13, .05, .03, .08, .08, .01, 0, 0, 0, 0, 0, 0, 0, 0, .02, .02, 0, 0, 0),
         -12: (.72, .70, .92, .90, .46, .22, .53, .61, .27, 0, 0, .11, .07, .11, .10, .03, 0, .03, .05, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
         -11: (.38, .48, .73, .73, .33, 0, .26, .38, .12, 0, 0, 0, .03, .08, .08, .01, 0, 0, .01, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .01),
         -10: (.29, .25, .51, .54, .21, 0, 0, .16, 0, 0, 0, 0, 0, .04, .04, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .01),
         -9: (.21, .03, .29, .36, .08, 0, 0, 0, 0, 0, 0, 0, 0, 0, .01) + (0,) * 18, -8: (.12, 0, .07, .17) + (0,) * 29, -7: (0,) * 33}
under = KB.relief((SOUTH,), _UX)
yard = lambda x, y: max(LOTZ, under(x, y) + .045) if y < -7.5 else LOTZ                                     # 广场地面高：边上接着地形


# ============================================================================ 站台
def zramp(x):
    """西头坡道的高度。"""
    return float(np.interp(x, [-31.9, PX0], [.10, PZ]))


def slabs(a, x0, x1, y0, y1, z, col, mat="conc", step=2.4, k=.04):
    grid(a, np.linspace(x0, x1, max(1, int(round((x1 - x0) / step))) + 1), np.linspace(y0, y1, max(1, int(round((y1 - y0) / step))) + 1), lambda x, y: z, mat, col, lambda x, y: 1 + k * np.sin(x * .9 + y * .6) * np.sin(y * 1.1 - x * .3), 3.0)


def platform(a):
    """站台：条石边、白线、黄盲道、柏油面，后沿水泥墙；西头一道坡。"""
    r = a.rng
    n = int(round((PX1 - PX0) / 1.8))
    for i in range(n):                                                                               # 条石一块块
        p, q = lerp(PX0, PX1, i / n), lerp(PX0, PX1, (i + 1) / n)
        a.B(p + .006, q - .006, EDGE - .46, EDGE, PZ - .17, PZ, hexk("#CFCBBF", r.normal(1, .035)), "conc", .018)
    RL.strip(a, [(EDGE - .08, PZ - .16), (EDGE - .08, .1), (EDGE - .08, -.6)], np.linspace(PX0, PX1, 25), "conc", "#A39F93", k=lambda x, y, z: 1 + .07 * np.sin(x * 1.7) - .16 * (z < .2))
    for q in np.arange(PX0 + 1.5, PX1, 3.0):                                                          # 台身的伸缩缝和泄水孔
        a.b(q - .008, q + .008, EDGE - .082, EDGE - .07, .0, PZ - .17, "#7E7A70", "conc", "f", 0), a.b(q + .7, q + .78, EDGE - .083, EDGE - .07, .30, .37, "#3E3B36", "conc", "f", 0)
        a.b(q + .72, q + .76, EDGE - .084, EDGE - .07, .02, .30, "#7F7A6C", "conc", "f", 0)
    y = EDGE - .80 - .30
    for x0, x1, c, y0, y1 in ((PX0, PX1, "#EDEBE2", EDGE - .72, EDGE - .60),):                         # 白线
        lined(a, (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), y1 - y0, lambda *_: PZ, c, "conc", .006)
    grid(a, np.linspace(PX0, PX1, 25), np.array([PB, 6.2, 7.4, EDGE - .46]), lambda x, y_: PZ - .004, "asphalt", "#A5A29B", lambda x, y_: 1 + .06 * np.sin(x * 1.3) * np.sin(x * .37 + y_), 3.0)
    n = int(round((PX1 - PX0) / .30))
    ex = np.linspace(PX0, PX1, n + 1)
    V, k = [], []
    for i in range(n):
        V += [(ex[i] + .005, y + .005, PZ + .006), (ex[i + 1] - .005, y + .005, PZ + .006), (ex[i + 1] - .005, y + .295, PZ + .006), (ex[i] + .005, y + .295, PZ + .006)]
        k += [1 + r.normal(0, .06)] * 4
    a.put(K.Piece(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)]).box_uv(r), "conc", "#E3B23A", 0, k=np.array(k), occ=.4)
    for i in range(0, n):                                                                              # 盲道的凸点只做人常站的那一段
        if -12 < ex[i] < 6 and i % 2 == 0:
            for u in (.075, .225):
                for v in (.075, .225):
                    a.put(K.lathe([(.022, 0), (.016, .006), (.001, .007)], 5).move(ex[i] + u, y + v, PZ + .006), "conc", "#EABB45", 0, smooth=True, occ=.2)
    for x0, x1, y0, y1, c in ((-23.4, -20.8, 5.2, 7.0, "#94918A"), (14.0, 17.4, 5.6, 7.8, "#ACA9A2"), (-9.8, -8.4, 6.0, 7.9, "#97948D")):      # 补过的面
        a.put(quad((x0, y0, PZ + .003), (x1, y0, PZ + .003), (x1, y1, PZ + .003), (x0, y1, PZ + .003)).box_uv(), "asphalt", c, 0, occ=.2)
    for i in range(7):                                                                               # 裂缝
        x, q = r.uniform(-26, 30), r.uniform(5.2, 7.8)
        for _ in range(4):
            x2, q2 = x + r.uniform(.2, .6), q + r.normal(0, .22)
            lined(a, (x, q), (x2, q2), .02, lambda *_: PZ, "#7C7973", up=.005, step=3, wear=False)
            x, q = x2, q2
    for i in range(20):
        p, q = lerp(PX0, PX1, i / 20), lerp(PX0, PX1, (i + 1) / 20)
        a.put(quad((p, PB, -.5), (q, PB, -.5), (q, PB, PZ), (p, PB, PZ)).box_uv(), "conc", hexk("#AAA699", r.normal(1, .03)), 0, k=[.72, .72, 1, 1])
        a.B(p + .004, q - .004, PB - .03, PB + .16, PZ - .10, PZ + .006, "#BDB9AD", "conc", .012)
    a.put(quad((PX1, PB, -.5), (PX1, EDGE - .08, -.5), (PX1, EDGE - .08, PZ), (PX1, PB, PZ)).box_uv(), "conc", "#A9A598", 0)
    xs = np.linspace(-31.9, PX0, 6)                                                                    # 西头坡道
    grid(a, xs, np.array([PB + .9, 7.2, EDGE - .1]), lambda x, y_: zramp(x), "conc", "#B5B1A5", lambda x, y_: 1 + .05 * np.sin(x * 4))
    for p, q in zip(xs[:-1], xs[1:]):
        a.put(quad((p, PB + .9, -.5), (q, PB + .9, -.5), (q, PB + .9, zramp(q)), (p, PB + .9, zramp(p))).box_uv(), "conc", "#A5A194", 0)
        a.put(quad((q, EDGE - .1, -.5), (p, EDGE - .1, -.5), (p, EDGE - .1, zramp(p)), (q, EDGE - .1, zramp(q))).box_uv(), "conc", "#A5A194", 0)
    a.put(quad((PX0, EDGE - .08, -.5), (PX0, PB, -.5), (PX0, PB, PZ), (PX0, EDGE - .08, PZ)).box_uv(), "conc", "#A9A598", 0)
    for y_ in (PB + 1.0, EDGE - .2):                                               # 坡道扶手
        for h in (.50, .92):
            a.tube([(x, y_, zramp(x) + h) for x in xs], .022, "#D9DDD8", "metal", 7)
        for x in xs:
            a.tube([(x, y_, zramp(x) - .02), (x, y_, zramp(x) + .92)], .022, "#D9DDD8", "metal", 7)
    # 站台后沿的木栅：两头没棚的地方；东头一道
    for x0, x1 in ((PX0 + .1, CXX[0] - .3), (CXX[1] + .2, PX1)):
        picket(a, (x0, PB + .10), (x1, PB + .10), PZ, .95)
    picket(a, (PX1 - .06, PB + .1), (PX1 - .06, EDGE - .3), PZ, .95)
    for i in range(16):
        S8.tuft(a, r.uniform(PX0, PX1), PB - .05, LOTZ if r.random() < .7 else .0, 5, r.uniform(.10, .22))


def picket(a, p0, p1, z, h=.95, col="#8A6A50", gap=.155):
    """枕木桩、横档、竖木条的栅栏，条子有长有短。"""
    r = a.rng
    p0, p1 = A3(*p0, z), A3(*p1, z)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    e = A3(-d[1], d[0], 0)
    n = max(1, int(round(L / 2.2)))
    for i in range(n + 1):
        q = p0 + d * L * i / n
        a.beam(q - [0, 0, .25], q + [0, 0, h + .06], .11, .11, hexk(DARK, r.normal(1.15, .08)), "wood", .012, up=tuple(d))
    for q in (.24, h - .18):
        a.beam(p0 + e * .05 + [0, 0, q], p1 + e * .05 + [0, 0, q], .035, .08, col, "wood", .006)
    m = int(L / gap)
    for i in range(m):
        q = p0 + d * (i + .5) * L / m + e * .085
        with a.at(q, math.atan2(d[1], d[0])):
            a.b(-.052, .052, -.011, .011, .07, h + r.normal(0, .014), hexk(col, r.normal(1, .08)), "wood", "", .02, .6)


# ============================================================================ 站台棚
RAFT = lambda y: lerp(4.18, 3.72, (y - 4.2) / (9.15 - 4.2))                      # 棚的椽子底面高


def bay(a):
    """棚的一榀（局部 x = 0）：两根柱、石墩、斜撑、大梁，靠轨道那根柱上挂三只球灯。"""
    r, zr, x = a.rng, RAFT, 0.0
    for y in POSTY:
        a.B(x - .19, x + .19, y - .19, y + .19, PZ - .02, PZ + .20, "#B4AEA0", "stone", .025)
        a.beam((x, y, PZ + .18), (x, y, zr(y) - .16), .19, .19, WOOD, "wood", .016, up=(0, 1, 0), segs=2)
        for s in (-1, 1):
            a.beam((x, y, zr(y) - .95), (x + s * .72, y, zr(y) - .20), .09, .11, WOOD, "wood", .010, up=(0, 1, 0))
        for z in (PZ + .34, zr(y) - .30):                                          # 铁箍和螺栓
            a.B(x - .102, x + .102, y - .102, y + .102, z, z + .045, "#3B3A3A", "metal", .004)
            for s in (-1, 1):
                a.put(K.lathe([(.016, 0), (.012, .012), (.001, .014)], 6).turn(pi / 2 * -s, 0, 0).move(x, y + s * .102, z + .022), "metal", "#6B6A66", 0, smooth=True)
    a.beam((x, 4.25, zr(4.25) - .09), (x, 9.10, zr(9.10) - .09), .14, .18, WOOD, "wood", .014, segs=3)
    a.beam((x, POSTY[1], zr(7.5) - .85), (x, 8.75, zr(8.75) - .20), .09, .11, WOOD, "wood", .010)
    zl = zr(7.5) - 1.02
    a.b(x - .05, x + .05, 7.60, 7.66, zl + .10, zl + .34, "#3B3A3A", "metal", "", 0)
    for u, v in ((-.34, .10), (0, .30), (.34, .10)):
        a.tube([(x, 7.66, zl + .24), (x + u * .6, 7.66 + v * .7, zl + .30), (x + u, 7.66 + v, zl + .20), (x + u, 7.66 + v, zl + .12)], .012, "#3B3A3A", "metal", 5)
        a.put(R.ball(.085, n=9, m=5).move(x + u, 7.66 + v, zl + .03), "lamp", "#FFFFFF", 0, smooth=True)
        a.put(K.lathe([(.045, 0), (.05, .035), (.02, .05)], 8).move(x + u, 7.66 + v, zl + .10), "metal", "#3B3A3A", 0, smooth=True)


def chime(a):
    """一只玻璃风铃：吊线、碗形玻璃、铃舌、写着字的纸条，风一吹就摆。"""
    c = ("#9CC9D6", "#E9A5B4", "#F6D65C")
    a.tube([(0, 0, 0), (0, 0, -.20)], .003, "#5B4238", "cloth", 3, False)
    a.put(K.lathe([(.062, -.31), (.068, -.27), (.060, -.225), (.030, -.20), (.001, -.196)], 12).move(0, 0, 0), "paint", c[0], 0, smooth=True, sway=.004), a.put(K.lathe([(.064, -.312), (.071, -.300), (.068, -.285)], 12), "paint", "#3E6FA8", 0, smooth=True)
    a.tube([(0, 0, -.22), (0, 0, -.40)], .003, "#5B4238", "cloth", 3, False), a.orb(0, 0, -.305, .014, .014, .014, "#C8503E", "paint", 6, 4)
    p = K.sheet(lambda s_, t: np.stack([-.028 + s_ * .056, .006 * np.sin(t * 5), -.62 + t * .22], 1), 1, 3, 1, 1)
    p.uv = SIGN.uv("po_fes", np.stack([.35 + p.uv[:, 0] * .3, .1 + p.uv[:, 1] * .8], 1))
    a.put(p, "ysign", "#FFFFFF", 0, sway=.05 * (1 - (p.V[:, 2] + .62) / .22), smooth=True, occ=.2)


def canopy(a):
    """木站台棚：两排方木柱立在石墩上，斜撑，露明的椽子；屋面往铁轨那边微微低下去，前沿一条棕色波纹铁檐。"""
    r = a.rng
    x0, x1 = CXX
    zr = RAFT
    for y in POSTY:
        a.beam((x0 + .1, y, zr(y) - .10), (x1 - .1, y, zr(y) - .10), .15, .20, hexk(WOOD, .95), "wood", .014, segs=9)
    for x in np.arange(x0 + .12, x1, .47):                                                             # 椽子
        T.bar(a, (x, 4.16, zr(4.16) + .045), (x, 9.14, zr(9.14) + .045), .062, .09, "wood", hexk("#8E6245", r.normal(1, .06)), caps=True)
    n = 12                                                                                             # 望板：暖黄的木板，底下看得见
    ys = np.linspace(4.15, 9.15, n + 1)
    for i in range(n):
        p, q = ys[i] + .004, ys[i + 1] - .004
        for j in range(3):
            u, v = lerp(x0, x1, j / 3), lerp(x0, x1, (j + 1) / 3)
            a.put(quad((u, q, zr(q) + .09), (v, q, zr(q) + .09), (v, p, zr(p) + .09), (u, p, zr(p) + .09)).box_uv(r), "wood", hexk("#B07F56", r.normal(1, .05)), 0, occ=.5)
    a.put(quad((x0, 9.15, zr(9.15) + .105), (x1, 9.15, zr(9.15) + .105), (x1, 4.15, zr(4.15) + .105), (x0, 4.15, zr(4.15) + .105)).box_uv(), "wood", "#6B4832", 0, occ=.3)        # 板缝后头垫一层
    up = unit(A3(0, -(9.22 - 4.08), zr(4.08) - zr(9.22)))
    L = math.hypot(9.22 - 4.08, zr(4.08) - zr(9.22))
    T.sheetroof(a, (x1 + .10, 9.22, zr(9.22) + .13), (-1, 0, 0), up, x1 - x0 + .2, L, "#7B5140", "corr", 14, 4)
    a.b(x0 - .10, x1 + .10, 4.06, 4.10, zr(4.1) - .06, zr(4.1) + .17, "#5E4030", "wood", "", 0, .5)
    for x in (x0 - .08, x1 + .08):
        a.beam((x, 4.08, zr(4.08) + .05), (x, 9.20, zr(9.2) + .05), .045, .24, "#5E4030", "wood", .008)
    y, z = 9.20, zr(9.2)                                                                               # 前沿的波纹铁檐
    n = int((x1 - x0 + .2) / .11)
    X_ = np.linspace(x0 - .10, x1 + .10, 2 * n + 1)
    V = [(x, y + .022 * (i % 2), z + h) for h in (-.22, .20) for i, x in enumerate(X_)]
    m = len(X_)
    P = K.Piece(V, [(i + 1, i, m + i, m + i + 1) for i in range(m - 1)]).box_uv()
    a.put(P, "metal", "#6E4838", 0, k=np.tile(np.where(np.arange(m) % 2, 1.12, .84), 2) * np.repeat([.92, 1.05], m), occ=.3)
    a.put(quad((x0 - .1, y - .004, z - .22), (x1 + .1, y - .004, z - .22), (x1 + .1, y - .004, z + .20), (x0 - .1, y - .004, z + .20)).box_uv(), "wood", "#5E4030", 0)
    a.tube([(x0 - .1, y + .09, z + .17), (x1 + .1, y + .09, z + .13)], .055, "#5E4A40", "metal", 7)       # 檐沟、落水管
    for x in (x0 + 1.0, x1 - .6):
        a.tube([(x, y + .09, z + .12), (x, y - .10, z - .30), (x, 7.72, z - .22), (x, 7.62, z - .40), (x, 7.62, PZ + .05)], .035, "#5E4A40", "metal", 6)
    for x in POSTX[1::2]:                                                                              # 柱子上竖的站名
        for back in (False, True):
            yy = 7.5 + (.108 if back else -.108)
            a.b(x - .088, x + .088, min(yy, yy - (.012 if back else -.012)), max(yy, yy - (.012 if back else -.012)), PZ + .72, PZ + 1.62, DARK, "wood", "", 0, .5)
            front(a, SIGN, "post", x - .08, x + .08, PZ + .74, PZ + 1.60, yy + (.002 if back else -.002), "ysign", back=back, occ=.2)
    # 灯箱站名：横的两块，竖着挂的两块（顺着站台走能看见）
    for x in (-13.75, 4.25):
        for u in (-.55, .55):
            a.bar((x + u, 6.4, zr(6.4) - .04), (x + u, 6.4, 3.30), .02, None, "#3B3A3A", "metal", up=(0, 1, 0))
        a.B(x - .76, x + .76, 6.32, 6.48, 2.46, 3.34, "#5B3E2E", "wood", .018)
        for back in (False, True):
            front(a, SIGN, "lit", x - .72, x + .72, 2.50, 3.30, 6.484 if back else 6.316, "ysignlit", back=back, occ=.1)
    for x, n_ in ((-9.2, "deguchi"), (4.25 + 4.5, "name")):                                             # 朝西的一面（往东走的人看见的）指出口
        with a.at((x, 6.6, 0), pi / 2):
            for u in (-.5, .5):
                a.bar((u, 0, zr(6.6) - .06), (u, 0, 3.24), .018, None, "#3B3A3A", "metal", up=(0, 1, 0))
            a.B(-.68, .68, -.06, .06, 2.86, 3.26, "#3B3A3A", "metal", .012)
            for back in (False, True):
                front(a, SIGN, n_ if back else "name", -.65, .65, 2.89, 3.23, .064 if back else -.064, "ysignlit", (0, 0, 1, 1) if back and n_ == "deguchi" else (.05, 0, .95, 1), back=back, occ=.1)
    with a.at((-.25, 6.42, 0), pi / 2):                                                                 # 双面钟，朝站台两头
        a.bar((0, 0, zr(6.4) - .1), (0, 0, 3.30), .03, None, "#3B3A3A", "metal", up=(0, 1, 0))
        for w in (0.0, pi):
            with a.at((0, 0, 0), w):
                with a.at((0, -.03, 2.98), R=np.eye(3) * .66):
                    RL.clock(a, 0, 0, 0)
    for x in np.arange(x0 + 2.3, x1 - 1, 4.5):                                                          # 喇叭、灯管
        a.B(x - .60, x + .60, 5.95, 6.07, zr(6) - .20, zr(6) - .13, "#D9DDD8", "metal", .01)
        a.put(quad((x - .56, 5.965, zr(6) - .204), (x - .56, 6.055, zr(6) - .204), (x + .56, 6.055, zr(6) - .204), (x + .56, 5.965, zr(6) - .204)).box_uv(), "lamp", "#FFFFFF", 0)
    for x in (-7.0, 6.5):
        a.put(K.lathe([(.04, 0), (.05, .06), (.13, .20), (.135, .21), (.11, .19)], 12).turn(0, pi / 2, 0).move(x + .12, 7.5, PZ + 2.05), "metal", "#B9BDB6", 0, smooth=True)


BENCH, BENCH_IN, POTS, POTS_IN = [], [], [], []                                  # 长椅、花盆只记位置，最后用同一份网格摆


def ridgebench(a, x, y, z, L=1.9, yaw=0.0, col="#A9774E"):
    (BENCH_IN if a.remap else BENCH).append((x, y, z, yaw))


def potted(a, x, y, z, k=0, s=1.0):
    (POTS_IN if a.remap else POTS).append((x, y, z, k * 1.3, k % 3))


POTK = (dict(r_=.17, h=.26, col="#8C5A42", tall=.46, n=34, flower="#E9596A", size=.12), dict(r_=.17, h=.26, col="#5E7F8C", tall=.50, n=36, flower="#F6D65C", size=.12), dict(r_=.18, h=.28, col="#7A8A5E", tall=.74, n=42, flower=None, size=.15))


def benchmesh(a, L=1.9, col="#A9774E", cushion=False):
    """照富士山棱线做的长椅：靠背的上沿就是山的轮廓。cushion 时铺两只坐垫。"""
    if cushion:
        for u, c in ((-.45, "#3F5A78"), (.45, "#A8503E")):
            a.puff(u - .36, u + .36, -.24, .16, .45, .515, c, "cloth", 1), a.b(u - .02, u + .02, -.245, -.235, .47, .49, "#F1EADA", "cloth", "k", 0)
    with a.at((0, 0, 0), 0):
        for q in (-.18, -.02, .14):
            a.beam((-L / 2, q, .43), (L / 2, q, .43), .145, .045, hexk(col, a.rng.normal(1, .04)), "wood", .010)
        for e in (-L / 2 + .16, L / 2 - .16):
            a.B(e - .035, e + .035, -.24, .24, 0, .41, DARK, "wood", .010)
            a.beam((e, .22, .36), (e, .30, .74), .06, .06, DARK, "wood", .008, up=(0, 1, 0))
        u = np.array([-1, -.72, -.44, -.20, -.10, -.03, .04, .12, .22, .46, .74, 1.0]) * L / 2
        h = np.array([.60, .64, .73, .88, .945, .93, .95, .92, .87, .72, .64, .60])
        f = lambda zz, d: .245 + (zz - .50) * .20 + d
        for d, s in ((-.018, -1), (.018, 1)):
            V = [(p, f(.52, d), .52) for p in u] + [(p, f(q, d), q) for p, q in zip(u, h)]
            m = len(u)
            F = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
            a.put(K.Piece(V, F if s < 0 else [q[::-1] for q in F]).box_uv(), "wood", hexk(col, 1.04), 0)
        V = [(p, f(q, d), q) for d in (-.018, .018) for p, q in zip(u, h)]
        a.put(K.Piece(V, [(i, i + 1, len(u) + i + 1, len(u) + i) for i in range(len(u) - 1)], [.8] * (len(u) - 1)).box_uv(), "wood", hexk(col, 1.1), 0)
        w = L / 2
        P = [(u[i], h[i] - .004) for i in range(3, 9)] + [(.17 * w, .835), (.09 * w, .855), (.02 * w, .80), (-.06 * w, .85), (-.13 * w, .815)]      # 山顶的雪
        for d, e in ((-.0205, 1), (.0205, -1)):
            Q = [(p, f(q, d), q) for p, q in P]
            a.put(K.Piece(Q[::-1] if e > 0 else Q, [tuple(range(len(Q)))]).box_uv(), "wood", "#F1ECDF", 0, occ=.2)


def nook(a):
    """棚下的展示角：旧自行车、圆招牌、搪瓷牌、老海报、牛奶桶、皮箱、一只长椅。"""
    r, z = a.rng, PZ
    x0, x1, y = -16.0, -11.5, 5.35
    for i in range(3):                                                                                 # 两柱之间的木板背墙，半人多高
        a.beam((x0 + .1, y, z + .45 + .55 * i), (x1 - .1, y, z + .45 + .55 * i), .05, .09, DARK, "wood", .008)
    for i in range(24):
        u = lerp(x0 + .18, x1 - .18, i / 23)
        a.b(u - .085, u + .085, y + .025, y + .045, z + .12, z + 1.72 + r.normal(0, .01), hexk("#96715A", r.normal(1, .09)), "wood", "", .02, .6)
    for i, (n_, u) in enumerate((("po_train", -15.45), ("po_night", -14.72), ("po_onsen", -13.99), ("po_fes", -13.26))):
        for back in (False, True):
            yy = y + .055 if back else y - .034
            front(a, SIGN, n_, u, u + .56, z + .78, z + 1.60, yy + (.004 if back else -.004), "ysign", back=back, occ=.2)
            a.b(u - .02, u + .58, min(yy, yy + (-.012 if back else .012)), max(yy, yy + (-.012 if back else .012)), z + .76, z + 1.62, "#5B4232", "wood", "f" if back else "k", 0, .5)
    for i, x_, zz in ((0, -12.15, 1.25), (1, -11.75, 1.05), (2, -12.12, .72)):                            # 三块搪瓷牌，朝铁轨
        with a.at((x_, y + .05, z + zz), pi):
            S8.enamel(a, i, 0, 0, .30, .40)
    with a.at((-15.2, 6.05, z), 1.15):
        S8.bike(a, 0, 0, 0, "#3F6C82", .08, True, "#B08E64", False)
    for x_, n_, s in ((-13.2, "h_hana", .30), (-11.95, "h_wan", .36)):                                      # 靠着的圆招牌
        with a.at((x_, 5.95, z + s + .02), R=K.rot(-.22, 0, .12)):
            a.put(K.lathe([(s, -.02), (s, .02)], 24).turn(pi / 2, 0, 0), "metal", "#5B4232", 0, smooth=True)
            discpic(a, SIGN, n_, (0, -.022, 0), s, "ysign", 24), discpic(a, SIGN, n_, (0, .022, 0), s, "ysign", 24, True)
    for x_, y_, c in ((-13.75, 5.95, "#A9AEAB"), (-13.45, 6.18, "#9BA3A0")):                                  # 牛奶桶
        a.put(K.lathe([(.13, 0), (.14, .02), (.14, .36), (.085, .46), (.085, .52), (.105, .53), (.105, .57), (.001, .58)], 14).move(x_, y_, z), "metal", c, 0, smooth=True)
    for i, (w, h, c) in enumerate(((.62, .20, "#7A4A32"), (.54, .17, "#5E4A3A"), (.44, .14, "#A9794E"))):         # 三只皮箱
        zz = z + (0, .20, .37)[i]
        a.B(-12.75 - w / 2, -12.75 + w / 2, 6.35, 6.72, zz, zz + h, c, "wood", .02)
        for u in (-.6, .6):
            a.b(-12.75 + u * w / 2 - .02, -12.75 + u * w / 2 + .02, 6.345, 6.725, zz, zz + h + .004, "#3E2C22", "paint", "b", 0)
        a.b(-12.80, -12.70, 6.338, 6.352, zz + h * .6, zz + h * .75, S8.BRASS, "metal", "k", 0)
    potted(a, -11.85, 6.55, z, 0)


def furniture(a):
    """站台上的其余：站名标、长椅、时刻表、垃圾箱、灭火箱、镜子、扩音箱、号码牌。"""
    r, z = a.rng, PZ
    for x, w in ((-9.3, 0), (-5.0, 0), (3.6, 0), (9.2, 0), (-22.6, 0), (18.6, 0)):
        ridgebench(a, x, 5.75, z, 1.9, w + pi)
    for x in (-25.2, 14.4, 27.4):                                                                       # 站名标：面朝铁轨
        for u in (-1.02, 1.02):
            a.beam((x + u, 5.28, z - .02), (x + u, 5.28, z + 2.05), .10, .10, WOOD, "wood", .012, up=(0, 1, 0))
            a.put(K.lathe([(.075, 0), (.05, .03), (.001, .07)], 4).turn(0, 0, pi / 4).move(x + u, 5.28, z + 2.05), "wood", WOOD, 0)
        a.beam((x - 1.18, 5.28, z + 1.92), (x + 1.18, 5.28, z + 1.92), .14, .06, WOOD, "wood", .010)
        a.b(x - .97, x + .97, 5.25, 5.31, z + .80, z + 1.86, "#E3DCC6", "paint", "", 0, .6)
        front(a, SIGN, "ekimei", x - .95, x + .95, z + .83, z + 1.83, 5.314, "ysign", back=True, occ=.2)
        for zz in (.94, 1.72):                                                                            # 背面：横档、斜撑、站名小牌、贴着的告示
            a.beam((x - .93, 5.232, z + zz), (x + .93, 5.232, z + zz), .07, .036, DARK, "wood", .006, up=(0, 1, 0))
        a.beam((x - .88, 5.236, z + .98), (x + .88, 5.236, z + 1.68), .06, .028, DARK, "wood", .005, up=(0, 1, 0))
        a.b(x - .50, x + .50, 5.205, 5.225, z + 1.20, z + 1.46, DARK, "wood", "", 0, .5), front(a, SIGN, "name", x - .47, x + .47, z + 1.225, z + 1.435, 5.202, "ysign", occ=.2)
        a.front("notes", x + .55, x + .80, z + 1.02, z + 1.33, 5.205, mat="print", occ=.2)
    for x in (-7.0, 6.5):                                                                              # 时刻表牌
        for u in (-.62, .62):
            a.beam((x + 1.5 + u, 5.3, z), (x + 1.5 + u, 5.3, z + 1.75), .07, .07, DARK, "wood", .008, up=(0, 1, 0))
        a.b(x + .92, x + 2.08, 5.27, 5.33, z + .78, z + 1.70, DARK, "wood", "", 0, .5)
        front(a, SIGN, "time", x + .95, x + 2.05, z + .81, z + 1.67, 5.334, "ysign", back=True, occ=.2)
    for x in (-2.88, 11.3):                                                                             # 灭火器箱：红铁箱、玻璃门里看得见瓶子，旁边挂着两只消防桶
        a.B(x - .19, x + .19, 5.50, 5.76, z, z + .86, KB.REDC, "paint", .02), a.b(x - .15, x + .15, 5.758, 5.764, z + .24, z + .78, "#23282A", "paint", "f", 0)
        a.put(K.lathe([(.055, 0), (.062, .01), (.062, .34), (.03, .40), (.022, .44), (.001, .45)], 10).move(x, 5.765, z + .27), "paint", "#D9433E", 0, smooth=True), a.tube([(x, 5.80, z + .70), (x + .07, 5.81, z + .62), (x + .075, 5.80, z + .42)], .010, "#33393B", "paint", 5)
        for q in ((x - .17, x + .17, z + .78, z + .81), (x - .17, x + .17, z + .21, z + .24), (x - .17, x - .14, z + .24, z + .78), (x + .14, x + .17, z + .24, z + .78)):
            a.b(q[0], q[1], 5.762, 5.842, q[2], q[3], hexk(KB.REDC, 1.1), "paint", "", 0, .5)
        S8.glints(a, x - .12, x + .12, z + .30, z + .72, 5.838, 1, "#E9F2F2", 3), a.b(x - .10, x + .10, 5.76, 5.766, z + .07, z + .16, "#F6F1E2", "paint", "f", 0)
        for i in range(2):
            u = x + .36 + i * .26
            a.put(K.lathe([(.075, 0), (.10, .20), (.105, .20), (.092, .195)], 12).move(u, 5.62, z), "paint", KB.REDC, 0, smooth=True)
            t = np.linspace(0, pi, 8)
            a.tube(np.stack([u + .10 * np.cos(t), np.full(8, 5.62), z + .20 + .11 * np.sin(t)], 1), .005, "#C9CECC", "metal", 4, False)
    for i, x in enumerate((-24.0, -21.2, -19.4, 13.0, 16.4, 20.2, 21.0, 24.6, 29.2)):                       # 沿木栅一溜花盆
        potted(a, x, 5.48, z, i)
    for i, x in enumerate((7.1, 7.45, 7.8)):                                                             # 分类桶
        a.put(K.lathe([(.14, 0), (.15, .02), (.15, .62), (.16, .63), (.16, .67), (.12, .72), (.001, .73)], 14).move(x, 5.62, z), "paint", ("#4F7A56", "#3F6C92", "#B5533F")[i], 0, smooth=True)
        a.put(T.disc((x, 5.62, z + .733), .07, 10, "z"), "paint", "#23282A", 0)
    for x in (30.2,):                                                                                   # 发车的反光镜
        a.tube([(x, 7.85, z), (x, 7.85, z + 2.15)], .032, "#D9A33E", "metal", 8)
        with a.at((x, 7.80, z + 2.35), R=K.rot(-.10, 0, -.9)):
            a.put(K.lathe([(.001, -.02), (.24, -.02), (.27, .0), (.26, .05), (.001, .09)], 20).turn(pi / 2, 0, 0), "metal", "#D9A33E", 0, smooth=True)
            a.put(T.disc((0, -.024, 0), .235, 20), "paint", "#BFD6DC", 0, occ=.2)
    for x in np.arange(-24, 31, 6.0):                                                                    # 乘车位置的圆贴
        a.put(T.disc((x, 8.05, PZ + .004), .17, 16, "z"), "paint", "#3E6FA8", 0, occ=.2), a.put(T.disc((x, 8.05, PZ + .007), .11, 14, "z"), "paint", "#F3F1E8", 0, occ=.2)


# ============================================================================ 架线
def mast(a):
    """水泥架线柱：抱箍、黄黑护带、伸过站台的钢管臂、绝缘子、定位管、号码牌。局部 x = 0。"""
    r, x, zc, zm = a.rng, 0.0, 5.30, 6.35
    a.put(K.lathe([(.19, -.5), (.17, 1.2), (.145, 5.0), (.125, 7.3), (.001, 7.32)], 12, r, .003).move(x, 5.20, 0), "conc", "#BDB9AE", 0, smooth=True)
    for k in range(4):
        a.put(K.lathe([(.178, PZ + .5 + .2 * k), (.177, PZ + .7 + .2 * k)], 12).move(x, 5.20, 0), "paint", ("#E3B23A", "#33393B")[k % 2], 0, smooth=True)
    for z in (5.9, 6.75):
        a.put(K.lathe([(.16, -.05), (.17, 0), (.16, .05)], 12).move(x, 5.20, z), "metal", "#7A7F80", 0, smooth=True)
        for s in (-1, 1):
            S8.bolt(a, x + s * .17, 5.20, z, .018, "z")
    for p, q, ts in (((x, 5.20, 5.9), (x, 8.6, 6.55), (.05, .085, .12)), ((x, 5.20, 6.75), (x, 8.9, 6.62), (.05, .085, .12))):
        for t in ts:
            c = A3(*p) + (A3(*q) - A3(*p)) * t
            a.put(K.lathe([(.022, -.05), (.066, -.03), (.03, 0), (.066, .02), (.022, .05)], 9).turn(K.frame(unit(A3(*q) - A3(*p))) @ K.rot(0, pi / 2, 0)).move(*c), "paint", "#E9E4D6", 0, smooth=True)
    a.tube([(x, 5.20, 5.9), (x, 8.6, 6.55), (x, TRK, 6.62)], .034, "#8E9698", "metal", 7), a.tube([(x, 5.20, 6.75), (x, 8.9, 6.62)], .024, "#8E9698", "metal", 6)
    a.tube([(x, 7.6, 6.36), (x, 10.2, 5.72), (x, 10.6, 5.42), (x, TRK + .22, zc + .03)], .020, "#8E9698", "metal", 6), a.bar((x, TRK, 6.62), (x, TRK, zm), .03, None, "#7A7F80", "metal", up=(0, 1, 0))
    a.B(x - .16, x + .16, 5.02, 5.05, 2.55, 2.95, "#F1EFE6", "paint", .004)


def masts(a):
    """架线：接触线、承力索、一根根吊弦、柱顶两根馈线，两头拉到柱上挂平衡锤。"""
    r, zc, zm = a.rng, 5.30, 6.35
    X_ = np.r_[np.linspace(MASTS[0], MASTS[1], 5), np.linspace(MASTS[1], MASTS[2], 13)[1:], np.linspace(MASTS[2], MASTS[3], 8)[1:]]
    span = lambda x: next((p, q) for p, q in zip(MASTS[:-1], MASTS[1:]) if x <= q + 1e-6)
    sag = lambda x: (lambda p, q: zm - .012 * (x - p) * (q - x) * (.32 if q - p > 25 else .45))(*span(x))
    a.tube([(x, TRK, sag(x)) for x in X_], .012, "#33393B", "metal", 4, False), a.tube([(x, TRK + (.12 if i % 2 else -.12) * 0, zc) for i, x in enumerate(X_)], .014, "#4B3A30", "metal", 4, False)
    for x in np.arange(MASTS[0] + 1.6, MASTS[-1], 3.1):
        a.bar((x, TRK, zc), (x, TRK, sag(x)), .008, None, "#33393B", "metal", up=(0, 1, 0), caps=False)
    for y, z in ((5.02, 7.18), (5.38, 7.18)):                                                              # 柱顶两根馈线
        a.tube([(x, y, z - (lambda p, q: .010 * (x - p) * (q - x) * .3)(*span(x))) for x in X_], .010, "#33393B", "metal", 3, False)
    for x, s in ((MASTS[0], -1), (MASTS[-1], 1)):                                                          # 两头：线拉到柱上，挂平衡锤
        for z in (zc, zm):
            a.tube([(x, TRK, z), (x + s * .02, 8.2, z + .22), (x, 5.3, 6.0)], .010, "#33393B", "metal", 4, False)
        a.tube([(x, 5.02, 6.0), (x, 4.98, 3.4)], .010, "#33393B", "metal", 4, False)
        for k in range(6):
            a.put(K.lathe([(.12, 0), (.12, .07), (.02, .075)], 10).move(x, 4.93, 2.9 + k * .085), "conc", "#8E8B83", .04, smooth=False)


# ============================================================================ 腕木信号
def semaphore(a):
    """老腕木信号机：木柱、红白臂、两块彩玻璃、扶梯，立在站台后头当陈列。"""
    a.B(-.35, .35, -.35, .35, -.3, .12, "#B4AEA0", "stone", .03)
    a.beam((0, 0, .1), (0, 0, 6.6), .20, .20, "#E9E4D6", "wood", .02, up=(0, 1, 0), segs=5)
    a.beam((0, 0, .1), (0, 0, 1.3), .215, .215, "#33393B", "wood", .02, up=(0, 1, 0))
    a.put(K.lathe([(.16, 0), (.10, .08), (.03, .30), (.001, .34)], 8).move(0, 0, 6.6), "metal", "#8C3B2E", 0, smooth=True)
    with a.at((0, -.16, 5.75), R=K.rot(0, -.0, 0)):
        a.b(-1.15, -.05, -.012, .012, -.13, .13, "#C23A2C", "paint", "", 0, .6), a.b(-.92, -.74, -.015, .015, -.132, .132, "#F6F1E2", "paint", "", 0)
        for s, c in ((-.10, "#C8443A"), (.16, "#3F8A66")):
            a.put(K.lathe([(.12, -.02), (.13, 0), (.12, .02)], 14).turn(pi / 2, 0, 0).move(.22, 0, s * 1.05), "metal", "#33393B", 0, smooth=True), a.put(T.disc((.22, -.014, s * 1.05), .115, 14), "paint", c, 0)
    for s in (-1, 1):
        a.bar((s * .17, .30, .1), (s * .17, .24, 5.6), .03, None, "#4B4E50", "metal", up=(0, 1, 0))
    for z in np.arange(.4, 5.6, .32):
        a.bar((-.17, .30 - z * .011, z), (.17, .30 - z * .011, z), .02, None, "#4B4E50", "metal", caps=False)
    for z in (2.2, 4.6):
        a.bar((0, .08, z), (0, .28, z), .03, None, "#4B4E50", "metal")
    a.tube([(.12, -.12, 5.7), (.13, -.13, 3.0), (.14, -.16, .5)], .010, "#4B4E50", "metal", 4, False)
    for i in range(7):
        S8.tuft(a, .42 * cos(i * .9), .42 * sin(i * .9), 0, 5, .16)


# ============================================================================ 站房
def pierce(a, u, z, w, h, d, col=WOOD, nx=2, nz=3, arch=False, both=True):
    """看得穿的木窗：墙厚 d 里的窗框、棂子，玻璃只画反光；里外都有窗套。"""
    r = a.rng
    for q in ((u, u + .06, z, z + h), (u + w - .06, u + w, z, z + h), (u + .06, u + w - .06, z, z + .07), (u + .06, u + w - .06, z + h - .06, z + h)):
        a.B(q[0], q[1], d * .35, d * .75, q[2], q[3], col, "wood", .008)
    for i in range(1, nx):
        x = u + w * i / nx
        a.b(x - .020, x + .020, d * .42, d * .68, z + .06, z + h - .06, col, "wood", "tb", .02, .5)
    for i in range(1, nz):
        v = z + h * i / nz
        a.b(u + .06, u + w - .06, d * .44, d * .66, v - .016, v + .016, col, "wood", "lr", .02, .5)
    S8.reveal(a, u, z, w, h, d, "#E4DCC8", "wall", .82)
    a.B(u - .10, u + w + .10, -.11, .02, z - .09, z, TRIM, "stone", .015)
    for q in ((u - .09, u, z, z + h + .10), (u + w, u + w + .09, z, z + h + .10), (u - .13, u + w + .13, z + h, z + h + .13)):
        a.B(q[0], q[1], -.045, .02, q[2], q[3], TRIM, "wall", .012)
    S8.glints(a, u + .1, u + w - .1, z + .1, z + h - .1, d * .40, 2, "#D3E4E6", int(u * 11 + z * 7))


def face(a, L, z0, z1, H, seed, base=1.15, col=WALL):
    """一面外墙：石脚、抹灰、腰线。"""
    S8.plaster(a, L, base, z1, col, [h for h in H if h[1] + h[3] > base], .75, "wall", seed=seed, damp=.12)
    low = [(h[0], max(h[1], -.4), h[2], min(h[1] + h[3], base) - max(h[1], -.4)) for h in H if h[1] < base]
    T.wall(a, L, -.4, base, "#9C9284", low, "stone", 1.2, dirt=False, eave=False)
    for u0, u1 in _gaps(L, [h for h in H if h[1] < base + .05]):
        n = max(1, int(round((u1 - u0) / .62)))
        for i in range(n):
            p, q = lerp(u0, u1, i / n), lerp(u0, u1, (i + 1) / n)
            for j in range(3):
                zz = -.05 + j * .38
                a.b(p + .006 + (.0 if j % 2 else .0), q - .006, -.035, 0, zz + .006, zz + .374, hexk("#A39A8B", a.rng.normal(1, .07)), "stone", "k", 0, .6)
        a.B(u0, u1, -.075, .01, base - .06, base + .03, TRIM, "stone", .015)


def _gaps(L, H):
    x, out = 0.0, []
    for h in sorted(H):
        if h[0] > x + .02:
            out.append((x, h[0]))
        x = max(x, h[0] + h[2])
    return out + ([(x, L)] if L > x + .02 else [])


DOORW = (3.0, 3.0, 2.62)                                                        # 正门：离大厅左角、宽、高
GATE = (-2.3, 1.3)                                                              # 检票口左右（场地 x）
WINF = [(1.0, 1.35, 1.15, 1.70), (3.0, 1.35, 1.15, 1.70), (4.95, 1.35, 1.15, 1.70)]


def outer(a):
    """站房外壳：左右对称的门脸，中间高、两翼矮；大厅三扇长窗、大钟，门廊；背后朝站台一面朴素些。"""
    r = a.rng
    CW, zc, zw = CR - CL, 6.55, 4.45
    a.B(BXL - .1, BXR + .1, BF - .12, BB + .1, -.4, FL - .03, "#A8A093", "stone", .03)
    a.B(CL - .1, CR + .1, CF - .12, BF, -.4, FL - .03, "#A8A093", "stone", .03)
    # 中间一座
    UP = [(1.35, 3.95, 1.35, 1.75), (3.825, 3.95, 1.35, 1.75), (6.30, 3.95, 1.35, 1.75)]
    side = [(.90, 1.35, 1.25, 1.65), (6.85, 1.35, 1.25, 1.65)]
    with a.at((CL, CF, 0)):
        face(a, CW, FL, zc, [(DOORW[0], FL, DOORW[1], DOORW[2])] + side + UP, 3)
        for h in side:
            pierce(a, *h, .22, nx=2, nz=3)
        for h in UP:
            pierce(a, *h, .22, nx=3, nz=4)
        for u in (.0, 2.72, 5.98, CW - .42):                                                         # 壁柱
            a.B(u, u + .30 if 0 < u < 7 else u + .42, -.09, .01, 1.15, zc - .30, hexk(WALL, .97), "wall", .02)
        for z, t, h in ((3.42, .10, .14), (zc - .32, .16, .16), (zc - .10, .22, .14), (zc + .04, .12, .20)):  # 线脚
            a.B(-.10, CW + .10, -t, .06, z, z + h, TRIM, "wall", .025)
        P = [(2.0, zc + .2), (2.0, zc + .62), (2.7, zc + .62), (2.7, zc + .95), (6.3, zc + .95), (6.3, zc + .62), (7.0, zc + .62), (7.0, zc + .2)]                     # 台阶状的女儿墙，正中一只大钟
        for d, s in ((-.10, 1), (.16, -1)):
            Q = [(p, d, q) for p, q in P]
            a.put(poly(Q[::-1] if s > 0 else Q), "wall", WALL, 0)
        for (p0, q0), (p1, q1) in zip(P[:-1], P[1:]):
            V = [(p0, -.10, q0), (p1, -.10, q1), (p1, .16, q1), (p0, .16, q0)]
            a.put(quad(*V).box_uv(), "wall", hexk(WALL, .95), 0)
            if q0 == q1:
                a.B(min(p0, p1) - .06, max(p0, p1) + .06, -.17, .20, q0 - .02, q0 + .09, TRIM, "wall", .02)
        with a.at((CW / 2, -.12, zc + .40), R=np.eye(3) * .82):
            RL.clock(a, 0, 0, 0)
        for u in np.arange(.5, CW, .5):                                                              # 檐下一排小托饰
            a.B(u - .05, u + .05, -.13, .0, zc - .46, zc - .32, TRIM, "wall", .012)
        porch(a, CW)
    for x, yaw, o in ((CL, -pi / 2, (CL, BF, 0)), (CR, pi / 2, (CR, CF, 0))):                          # 大厅探出来的半米和高出两翼的侧墙
        with a.at(o, yaw):
            face(a, BF - CF, FL, zc, [], 5)
        with a.at((x, BB if yaw < 0 else BF, 0), yaw):
            L = BB - BF
            S8.plaster(a, L, zw - .9, zc - .2, WALL, [(1.2 + i * 2.5, 4.75, 1.2, .95) for i in range(3)], .9, "wall", seed=9, damp=0)
            for i in range(3):
                pierce(a, 1.2 + i * 2.5, 4.75, 1.2, .95, .18, nx=3, nz=2)
            a.B(-.05, L + .05, -.12, .05, zc - .32, zc - .16, TRIM, "wall", .02)
    with a.at((CR, BB, 0), pi):                                                                       # 大厅背面：检票口上面一排高窗
        H = [(CR - GATE[1], FL, GATE[1] - GATE[0], 2.55)] + [(1.0 + i * 2.5, 4.3, 1.9, 1.15) for i in range(3)]
        face(a, CW, FL, zc - .2, H, 6)
        for h in H[1:]:
            pierce(a, *h, .20, nx=3, nz=2)
        a.B(-.05, CW + .05, -.12, .05, zc - .32, zc - .16, TRIM, "wall", .02)
        u0, u1 = CR - GATE[1], CR - GATE[0]
        for q in (u0 - .14, u1):
            a.B(q, q + .14, -.06, .24, FL - .05, FL + 2.69, WOOD, "wood", .015)
        a.B(u0 - .14, u1 + .14, -.07, .24, FL + 2.55, FL + 2.71, WOOD, "wood", .015)
        front(a, SIGN, "deguchi", .90, 2.40, 2.58, 3.02, -.03, "ysignlit", occ=.2), a.b(.87, 2.43, -.028, -.004, 2.55, 3.05, DARK, "wood", "k", 0)
        front(a, SIGN, "po_onsen", .55, 1.25, 1.45, 2.47, -.03, "ysign", occ=.2), a.b(.52, 1.28, -.028, -.004, 1.42, 2.50, DARK, "wood", "k", 0)
    # 两翼
    for s, x0, x1 in ((-1, BXL, CL), (1, CR, BXR)):
        W = x1 - x0
        H = WINF
        with a.at((x0, BF, 0)):
            HH = H if s < 0 else [(W - h[0] - h[2], *h[1:]) for h in H]
            face(a, W, FL, zw, HH, 11 + s)
            for i, h in enumerate(HH):
                if s > 0:
                    pierce(a, *h, .22, nx=2, nz=3)
                else:                                                                                # 左翼是办公室：玻璃后面画着的屋子
                    S8.pane(a, h[0], h[0] + h[2], h[1], h[1] + h[3], .12, ("book", "blind", "lace")[i], (.05, .05, .95, .98))
                    pierce(a, *h, .12, nx=2, nz=3)
            for z, t, hh in ((3.42, .09, .13), (zw - .28, .14, .14), (zw - .06, .20, .13), (zw + .07, .11, .16)):
                a.B(-.08 if s < 0 else 0, W + (.08 if s > 0 else 0), -t, .06, z, z + hh, TRIM, "wall", .02)
            for u in ((0, W - .34) if s < 0 else (0, W - .34)):
                a.B(u, u + .34, -.075, .01, 1.15, zw - .28, hexk(WALL, .97), "wall", .02)
            for i in range(6):
                S8.streak(a, r.uniform(.3, W - .3), r.uniform(1.1, 1.35) if i % 2 else zw - .3, r.uniform(.05, .12), r.uniform(.4, 1.0), WALL, r.uniform(.74, .86), "wall", -.008)
        o, yaw = ((x0, BB, 0), -pi / 2) if s < 0 else ((x1, BF, 0), pi / 2)
        with a.at(o, yaw):
            L = BB - BF
            HH = [(1.6, 1.35, 1.15, 1.70), (5.6, 1.35, 1.15, 1.70)]
            face(a, L, FL, zw, HH, 17 + s)
            for i, h in enumerate(HH):
                if s > 0:
                    pierce(a, *h, .22, nx=2, nz=3)
                else:
                    S8.pane(a, h[0], h[0] + h[2], h[1], h[1] + h[3], .12, "drape", (.05, .05, .95, .98)), pierce(a, *h, .12, nx=2, nz=3)
            for z, t, hh in ((3.42, .09, .13), (zw - .28, .14, .14), (zw - .06, .20, .13), (zw + .07, .11, .16)):
                a.B(0, L, -t, .06, z, z + hh, TRIM, "wall", .02)
            S8.pipe(a, [(3.9, -.09, zw - .4), (3.9, -.09, .12)], "#7A6656", .045)
            if s < 0:
                S8.outdoor(a, 4.7, -.36, LOTZ), S8.meterbox(a, 7.8, 1.5), S8.gasset(a, 7.0, -.26, LOTZ, 2)
        with a.at((x1, BB, 0), pi):
            HH = [(1.0, 1.35, 1.3, 1.55), (3.9, 1.35, 1.3, 1.55)] if s > 0 else [(.9, FL, .95, 2.05), (3.2, 1.55, 1.9, 1.35)]
            face(a, W, FL, 3.85, HH, 23 + s)
            if s > 0:
                for h in HH:
                    pierce(a, *h, .20, nx=2, nz=3)
            else:
                S8.sidedoor(a, *HH[0], "#6E5A48"), S8.pane(a, 3.2, 5.1, 1.55, 2.90, .12, "book", (.0, .1, 1, .9)), pierce(a, *HH[1], .12, nx=3, nz=2)
            for n_, u in ((("po_fes", 2.55), ("po_train", 5.55)) if s > 0 else (("po_night", 2.25),)):
                front(a, SIGN, n_, u, u + .62, 1.45, 2.36, -.026, "ysign", occ=.2), a.b(u - .03, u + .65, -.024, -.004, 1.42, 2.39, DARK, "wood", "k", 0)
        # 单坡铁皮屋面：前高后低，藏在女儿墙后头
        o, d = A3(x1 + (.0 if s < 0 else .02), BB + .55, 3.86), unit(A3(0, -1, .062))
        T.sheetroof(a, o, (-1, 0, 0), d, W + .02, 9.05, "#8A5E4C", "corr", 8, 4)
        a.put(quad((x0, BB + .53, 3.77), (x1, BB + .53, 3.77), (x1, BB, 3.80), (x0, BB, 3.80)).box_uv(), "wood", "#A98A6A", 0)
        a.beam((x0, BB + .55, 3.80), (x1, BB + .55, 3.80), .045, .16, DARK, "wood", .008, segs=3)
        a.tube([(x0, BB + .64, 3.80), (x1, BB + .64, 3.78)], .05, "#6E5548", "metal", 6)
        y0 = BF + .02                                                                                # 女儿墙里侧
        a.put(quad((x1, y0 + .16, 4.1), (x0, y0 + .16, 4.1), (x0, y0 + .16, zw + .2), (x1, y0 + .16, zw + .2)).box_uv(), "wall", "#CFC8B8", 0), a.put(quad((x0, y0 - .02, zw + .2), (x1, y0 - .02, zw + .2), (x1, y0 + .16, zw + .2), (x0, y0 + .16, zw + .2)).box_uv(), "wall", TRIM, 0)
        xe = x0 if s < 0 else x1
        P = [(xe, BB, zw + .2), (xe, BF, zw + .2), (xe, BF, 4.3), (xe, BB, 3.8)]
        q = [(p[0] - s * .16, p[1], p[2]) for p in P]
        a.put(poly(q if s < 0 else q[::-1]), "wall", "#CFC8B8", 0), a.put(quad(*[(xe - (.16 if s > 0 else 0), BF, zw + .2), (xe + (.16 if s < 0 else 0), BF, zw + .2), (xe + (.16 if s < 0 else 0), BB, zw + .2), (xe - (.16 if s > 0 else 0), BB, zw + .2)]).box_uv(), "wall", TRIM, 0)
        a.put(quad(*[(xe - (.16 if s > 0 else 0), BB, 3.7), (xe - (.16 if s > 0 else 0), BB, zw + .2), (xe + (.16 if s < 0 else 0), BB, zw + .2), (xe + (.16 if s < 0 else 0), BB, 3.7)]).box_uv(), "wall", WALL, 0)
    # 大厅的人字铁皮屋面，山尖藏在女儿墙后
    with a.at((0, 0, 0), pi / 2):
        T.gable_roof(a, CF + .18, BB, -CR, -CL, .32, .0, 6.30, .30, "#8A5E4C", nu=9, mat="corr", board=DARK, soff="#C9B79A", gutter="#6E5548", barge=False)
    with a.at((CL, CF + .19, 0)):                                                                     # 女儿墙背面
        a.put(quad((CW, 0, 6.0), (0, 0, 6.0), (0, 0, zc + .24), (CW, 0, zc + .24)).box_uv(), "wall", "#CFC8B8", 0), a.put(quad((0, -.2, zc + .24), (CW, -.2, zc + .24), (CW, 0, zc + .24), (0, 0, zc + .24)).box_uv(), "wall", TRIM, 0)
    with a.at((CR, BB + .02, 0), pi):                                                                 # 背面山墙
        T.gable(a, CW, 6.32, .30, WALL, n=8)
    for x in (-8.6, 7.4):                                                                             # 屋面上的排气帽
        a.put(K.lathe([(.15, 0), (.15, .35), (.26, .38), (.24, .46), (.001, .58)], 12).move(x, -.6, 4.02), "metal", "#8E9492", 0, smooth=True)


def porch(a, CW):
    """门廊：平顶雨棚，两根细木柱，檐口挂站名灯箱；台阶和扶手在 plaza 里。局部坐标沿大厅正面。"""
    z = 3.12
    a.B(1.55, 7.45, -2.05, .02, z, z + .26, "#5E4030", "wood", .02)
    a.b(1.62, 7.38, -1.98, 0, z - .03, z, "#B98A62", "wood", "t", 0)
    a.b(1.60, 7.40, -2.0, 0, z + .26, z + .285, "#8A8F8C", "metal", "b", 0)
    for u in np.linspace(1.9, 7.1, 9):
        a.b(u - .03, u + .03, -1.95, 0, z - .08, z - .03, "#8E6245", "wood", "t", .02)
    for u in (1.78, 7.22):
        a.B(u - .17, u + .17, -1.95, -1.61, FL - .02, FL + .28, "#B4AEA0", "stone", .025)
        a.beam((u, -1.78, FL + .26), (u, -1.78, z), .17, .17, WOOD, "wood", .016, up=(0, 1, 0), segs=2)
        for d in (-1, 1):
            a.beam((u, -1.78, z - .60), (u + d * .42, -1.78, z - .02), .07, .09, WOOD, "wood", .008, up=(0, 1, 0))
        S8.lantern(a, u + (.42 if u < 4 else -.42), -1.62, z - .06, "lant_tea", 1.0)
    front(a, SIGN, "name", 2.35, 6.65, z - .02, z + .85, -2.085, "ysignlit", occ=.1)
    a.B(2.27, 6.73, -2.08, -1.98, z - .08, z + .92, DARK, "wood", .018)
    for u in (2.9, 4.5, 6.1):
        S8.goose(a, u, -2.05, z + .92, "#33393B")
    u0, w, h = DOORW                                                                                  # 正门：木框，两扇开着折在两边
    for q in (u0 - .02, u0 + w - .12):
        a.B(q, q + .14, -.05, .26, FL - .05, FL + h, WOOD, "wood", .015)
    a.B(u0 - .02, u0 + w + .02, -.06, .26, FL + h - .12, FL + h + .02, WOOD, "wood", .015)
    for s, x in ((1, u0 + .12), (-1, u0 + w - .12)):
        with a.at((x, .24, 0), s * pi / 2 + (0 if s > 0 else 0)):
            leaf = lambda p, q: [a.b(m0, m1, -.022, .022, z0, z1, hexk("#7E5438", 1.05), "wood", "", .02, .5) for m0, m1, z0, z1 in ((p, p + .09, FL + .02, FL + h - .14), (q - .09, q, FL + .02, FL + h - .14), (p + .09, q - .09, FL + .02, FL + .75), (p + .09, q - .09, FL + h - .24, FL + h - .14), (p + .09, q - .09, FL + 1.52, FL + 1.58))]
            leaf(.02, .72) if s > 0 else leaf(-.72, -.02)


def hung(a, n_, u, z, w, h, y=-.02):
    """挂在墙上的框画。"""
    a.b(u - .03, u + w + .03, y - .012, y + .006, z - .03, z + h + .03, "#EDE6D2", "paint", "k", 0)
    front(a, SIGN, n_, u, u + w, z, z + h, y - .015, "ysignin", occ=.1)
    for q in ((u - .06, u + w + .06, z + h + .01, z + h + .06), (u - .06, u + w + .06, z - .06, z - .01), (u - .06, u - .01, z - .01, z + h + .01), (u + w + .01, u + w + .06, z - .01, z + h + .01)):
        a.B(q[0], q[1], y - .035, y + .01, q[2], q[3], WOOD, "wood", .008)


FC = "#CDBFA6"                                                                   # 大厅地砖的颜色


def hallmore(a):
    """大厅里的陈设：两面长墙的老海报、观光地图、寄物柜、书架、伞架、纪念章台、镶边和盲道、门里的地垫、行李和猫。"""
    r = a.rng
    t = .20
    with a.at((CL + .02, CF + t, 0), pi / 2):                                                               # 左墙：售票窗上方一排
        for u, n_ in ((.42, "big_bloom"), (2.02, "po_train"), (3.62, "big_lake"), (5.22, "po_night"), (7.10, "po_onsen")):
            hung(a, n_, u, 3.44, .80, 1.16)
    with a.at((CR - .02, BB - t, 0), -pi / 2):                                                              # 右墙：木梁上方一排
        for u, n_ in ((.35, "po_fes"), (2.05, "big_lake"), (3.75, "po_onsen"), (5.45, "big_bloom"), (7.15, "po_train")):
            hung(a, n_, u, 3.44, .80, 1.16)
    with a.at((0, BB - t, 0)):                                                                              # 检票口左边：观光大地图；右边：寄物柜
        hung(a, "kanko", -4.62, 1.52, 1.95, 1.05)
        for i in range(4):
            for j in range(4):
                u, z = 1.66 + i * .41, FL + .08 + j * .44
                a.B(u + .006, u + .404, -.46, -.02, z + .006, z + .434, hexk(("#C8923C", "#B8823A", "#D0A04C")[(i + j) % 3], r.normal(1, .02)), "paint", .010)
                a.slab(u + .03, u + .38, -.472, -.46, z + .03, z + .41, hexk("#D9A54A", r.normal(1, .03)), "paint", .006)
                a.b(u + .31, u + .35, -.485, -.47, z + .17, z + .25, "#8E9698", "metal", "k", 0), a.b(u + .05, u + .13, -.475, -.471, z + .32, z + .38, "#F3EFE4", "paint", "k", 0)
                for q in range(3):
                    a.b(u + .08, u + .24, -.4745, -.471, z + .08 + q * .03, z + .09 + q * .03, "#8A5F2C", "paint", "k", 0)
        a.B(1.64, 3.32, -.48, .0, FL, FL + .08, DARK, "wood", .01), a.B(1.62, 3.34, -.50, .0, FL + 1.85, FL + 1.93, WOOD, "wood", .012)
        for i, (w, h, c) in enumerate(((.46, .22, "#7A4A32"), (.36, .18, "#3F5A78"))):                          # 柜顶的皮箱
            a.B(1.95 + i * .75 - w / 2, 1.95 + i * .75 + w / 2, -.38, -.08, FL + 1.93, FL + 1.93 + h, c, "wood", .02), a.tube([(1.95 + i * .75 - .06, -.39, FL + 1.93 + h * .6), (1.95 + i * .75, -.41, FL + 1.93 + h * .7), (1.95 + i * .75 + .06, -.39, FL + 1.93 + h * .6)], .008, DARK, "wood", 4)
        halo(a, 1.64, 3.32, -.48, 0, FL + .0035, FC)
    # 纪念章台：小木桌、印台、一叠纸、说明牌
    with a.at((-2.95, BB - t - .30, FL)):
        a.B(-.34, .34, -.20, .20, .72, .76, "#A9774E", "wood", .010)
        for u in (-.28, .28):
            for v in (-.15, .15):
                a.bar((u, v, 0), (u, v, .72), .04, None, WOOD, "wood", up=(0, 1, 0))
        a.B(-.24, -.08, -.10, .04, .76, .785, "#8C3B2E", "paint", .006), a.put(K.lathe([(.045, 0), (.045, .03), (.018, .04), (.022, .10), (.001, .115)], 10).move(.04, -.04, .76), "wood", "#7A4A32", 0, smooth=True), a.b(.12, .30, -.14, .10, .76, .78, "#F6F3EA", "paint", "b", 0)
    # 地面：离墙四十厘米一圈深色镶边，中轴一条盲道从正门通到检票口，门里一块红褐地垫
    x0, x1, y0, y1 = CL + .55, CR - .45, CF + .75, BB - .75
    for q in ((x0, x1, y0, y0 + .16), (x0, x1, y1 - .16, y1), (x0, x0 + .16, y0, y1), (x1 - .16, x1, y0, y1)):
        a.put(quad((q[0], q[2], FL + .0025), (q[1], q[2], FL + .0025), (q[1], q[3], FL + .0025), (q[0], q[3], FL + .0025)).box_uv(), "conc", "#7E5F4A", 0, occ=.3)
    for i in range(28):
        y = CF + .32 + i * .30
        a.put(quad((-2.42, y + .006, FL + .006), (-2.13, y + .006, FL + .006), (-2.13, y + .294, FL + .006), (-2.42, y + .294, FL + .006)).box_uv(), "conc", hexk("#D9B04A", r.normal(1, .05)), 0, occ=.3)
        for u in (-2.36, -2.275, -2.19):
            a.b(u - .012, u + .012, y + .03, y + .27, FL + .006, FL + .011, "#E3BC58", "conc", "b", 0)
    a.b(-1.75, .75, CF + .34, CF + 1.34, FL, FL + .012, "#5E2F26", "cloth", "b", 0), a.b(-1.68, .68, CF + .41, CF + 1.27, FL + .012, FL + .0135, "#7E4034", "cloth", "b", 0)
    halo(a, -1.35, .35, -3.0, -2.4, FL + .004, FC, w=.34, k=.62)
    for x, y in ((CL + .62, -5.35), (CL + .62, .95), (3.15, -5.2), (3.15, -.2)):
        halo(a, x - .22, x + .22, y - .9, y + .9, FL + .0036, FC, w=.22, k=.60)
    halo(a, CL + .02, CL + .44, CF + t + 3.35, CF + t + 6.5, FL + .0036, FC, w=.2, k=.66)
    # 伞架、行李、桌上的台灯和旅行簿、长椅上打盹的猫
    with a.at((1.38, CF + .52, FL)):
        a.B(-.20, .20, -.13, .13, 0, .05, DARK, "wood", .008)
        for z in (.30, .56):
            for p, q in (((-.18, -.11), (.18, -.11)), ((.18, -.11), (.18, .11)), ((.18, .11), (-.18, .11)), ((-.18, .11), (-.18, -.11))):
                a.bar((*p, z), (*q, z), .022, None, WOOD, "wood")
        for p in ((-.18, -.11), (.18, -.11), (.18, .11), (-.18, .11)):
            a.bar((*p, 0), (*p, .60), .026, None, WOOD, "wood", up=(0, 1, 0))
        for i, c in enumerate(("#8C3B2E", "#2F4A6E", "#C9A86A")):
            u = A3(-.11 + .10 * i, -.03 + .06 * (i % 2), .05)
            a.tube([u, u + [.01, .01, .42], u + [.02, .02, .66]], [.006, .034, .016], c, "paint", 6), a.tube([u + [.02, .02, .66], u + [.022, .02, .80], u + [.05, .02, .84], u + [.075, .02, .80]], .010, "#8A6242", "wood", 5)
    for x, y, w, h, c in ((2.62, -4.05, .40, .52, "#7A4A32"), (2.70, -3.78, .30, .36, "#4F7A56")):
        a.B(x - .10, x + .10, y - w / 2, y + w / 2, FL + .02, FL + .02 + h, c, "wood", .025), a.tube([(x, y - .07, FL + h + .02), (x, y - .06, FL + h + .08), (x, y + .06, FL + h + .08), (x, y + .07, FL + h + .02)], .010, DARK, "wood", 5)
        for q in (y - w * .3, y + w * .3):
            a.b(x - .104, x + .104, q - .018, q + .018, FL + .02, FL + h + .024, DARK, "wood", "b", 0)
    z = FL + .737
    a.put(K.lathe([(.07, 0), (.06, .02), (.012, .04), (.010, .24)], 10).move(-1.55, -2.72, z), "metal", S8.BRASS, 0, smooth=True), a.put(K.lathe([(.11, 0), (.10, .02), (.05, .12), (.001, .13)], 12).move(-1.55, -2.72, z + .22), "paint", "#3F6A54", 0, smooth=True), a.put(R.ball(.035, n=7, m=5).move(-1.55, -2.72, z + .23), "lamp", "#FFFFFF", 0, smooth=True)
    S8.cat(a, CL + .60, .50, FL + .515, pi / 2 + .4, "loaf", "#D9924E", "#A8602E", "#F4ECDC")


def cafemore(a):
    """咖啡角：两头蒸汽咖啡机、磨豆机、玻璃蛋糕柜、杯架、豆罐、吊着的黑板菜单、靠窗的书架和窗台小物。"""
    r = a.rng
    z, y0 = FL + 1.03, .15
    # 咖啡机：镀铬机身、两个冲煮头带手柄、蒸汽棒、压力表、机顶温杯栏
    x = 5.72
    a.B(x - .38, x + .38, y0 + .10, y0 + .52, z + .10, z + .46, "#B9BEBC", "metal", .025), a.B(x - .40, x + .40, y0 + .02, y0 + .52, z, z + .08, "#8E9698", "metal", .012), a.b(x - .38, x + .38, y0 + .015, y0 + .10, z + .08, z + .085, "#3E4548", "metal", "b", 0)
    a.b(x - .36, x + .36, y0 + .092, y0 + .10, z + .30, z + .44, "#8C3B2E", "paint", "k", 0)
    for u in (-.19, .19):
        a.put(K.lathe([(.050, 0), (.050, .05), (.040, .06)], 12).move(x + u, y0 + .07, z + .24), "metal", "#D6DBD9", 0, smooth=True), a.tube([(x + u, y0 + .05, z + .235), (x + u, y0 - .10, z + .22)], [.014, .018], "#33393B", "paint", 6)
        a.put(K.lathe([(.034, 0), (.040, .055), (.036, .055)], 10).move(x + u, y0 + .07, z + .086), "paint", "#F3EFE4", 0, smooth=True), a.put(K.lathe([(.034, 0), (.036, .012), (.001, .014)], 12).turn(pi / 2, 0, 0).move(x + u * .4, y0 + .092, z + .37), "paint", "#F6F3EA", 0, smooth=True)
    for u in (-.36, .36):
        a.tube([(x + u, y0 + .08, z + .32), (x + u * 1.06, y0 + .02, z + .28), (x + u * 1.06, y0 + .0, z + .12)], .009, "#D6DBD9", "metal", 5)
    for q in ((x - .37, x + .37, y0 + .12, y0 + .12), (x - .37, x + .37, y0 + .50, y0 + .50), (x - .37, x - .37, y0 + .12, y0 + .50), (x + .37, x + .37, y0 + .12, y0 + .50)):
        a.bar((q[0], q[2], z + .53), (q[1], q[3], z + .53), .012, None, "#D6DBD9", "metal")
    for i in range(12):
        a.put(K.lathe([(.028, .0), (.034, .05), (.030, .05)], 7).move(x - .30 + (i % 6) * .12, y0 + .21 + .17 * (i // 6), z + .462), "paint", ("#F3EFE4", "#F3EFE4", "#8C3B2E")[i % 3], 0, smooth=True)
    x = 6.32                                                                                               # 磨豆机
    a.B(x - .08, x + .08, y0 + .16, y0 + .42, z, z + .26, "#33393B", "paint", .015), a.put(K.lathe([(.045, .26), (.095, .42), (.095, .46), (.001, .47)], 12).move(x, y0 + .29, z), "paint", "#6B4630", 0, smooth=True), a.b(x - .04, x + .04, y0 + .10, y0 + .16, z + .13, z + .16, "#8E9698", "metal", "", 0)
    # 蛋糕柜：木底座、两层玻璃搁板、弧面玻璃只画边框和反光
    x0, x1 = 6.62, 7.78
    a.B(x0, x1, y0 - .02, y0 + .50, z, z + .07, WOOD, "wood", .012), a.B(x0, x1, y0 + .06, y0 + .50, z + .60, z + .64, WOOD, "wood", .010)
    for zz in (.07, .33):
        a.b(x0 + .02, x1 - .02, y0 + .02 + (zz > .2) * .06, y0 + .48, z + zz, z + zz + .012, "#E3ECEA", "paint", "", 0)
        for i in range(6):
            u, v, c, top = x0 + .13 + i * .18, y0 + .20, ("#F3E2B8", "#5B3A2C", "#F3C9CE", "#E9C98A", "#F6F1E4", "#8C5A3E")[(i + 3 * (zz > .2)) % 6], ("#D8433E", "#F6F1E4", "#8C3B4E", "#7DA84E", "#D8433E", "#E9A54A")[(i * 2 + (zz > .2)) % 6]
            b_ = z + zz + .012
            a.put(K.lathe([(.08, .004), (.001, .007)], 9).move(u, v, b_), "paint", "#F6F3EA", 0)
            P = [(u - .055, v - .045), (u + .055, v), (u - .055, v + .045)]                                       # 三角块，中间夹一道奶油
            for zz0, zz1, cc in ((.007, .035, c), (.035, .043, "#FBF7EC"), (.043, .070, c), (.070, .080, "#FBF7EC")):
                V = [(*p, b_ + zz0) for p in P] + [(*p, b_ + zz1) for p in P]
                a.put(K.Piece(V, [(3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)]).box_uv(), "paint", cc, 0)
            a.orb(u - .02, v, b_ + .090, .014, .014, .013, top, "paint", 6, 4), a.b(u - .035, u + .035, y0 + .045 + (zz > .2) * .06, y0 + .05 + (zz > .2) * .06, b_, b_ + .045, "#F6F3EA", "paint", "", 0)
    for x in (x0 + .015, x1 - .015):
        a.tube([(x, y0 + .0, z + .07), (x, y0 + .0, z + .30), (x, y0 + .04, z + .50), (x, y0 + .10, z + .62)], .010, S8.BRASS, "metal", 5), a.bar((x, y0 + .48, z + .07), (x, y0 + .48, z + .60), .016, None, S8.BRASS, "metal", up=(0, 1, 0))
    S8.glints(a, x0 + .1, x1 - .1, z + .10, z + .50, y0 - .004, 3, "#E9F2F2", 5)
    a.b(x0 + .05, x1 - .05, y0 + .40, y0 + .44, z + .585, z + .60, "#FFFFFF", "paint", "t", 0)
    for i in range(5):                                                                                       # 台上：糖罐、纸巾、小费罐、鲜花
        u = 8.05 + i * .20
        a.put(K.lathe([(.035, 0), (.040, .01), (.038, .10 + .02 * (i % 3)), (.028, .12 + .02 * (i % 3)), (.001, .125 + .02 * (i % 3))], 10).move(u, y0 + .38, z), "paint", ("#C98A4A", "#F3EFE4", "#5E7F8C", "#6B4630", "#E9C98A")[i], 0, smooth=True)
    R.flowers(a, 9.72, y0 + .22, z + .15, 6, .08, .20, ("#E9A5B4", "#F6F2E8"), .05), a.put(K.lathe([(.035, 0), (.05, .06), (.03, .13), (.035, .15), (.028, .15)], 10).move(9.72, y0 + .22, z), "paint", "#8C3B4E", 0, smooth=True)
    # 台前立面的价目小黑板、台上方吊着的大黑板
    for u in (6.85, 8.15):
        a.tube([(u, y0 + .05, 3.0), (u, y0 + .05, ZW)], .005, "#33393B", "metal", 3, False)
    a.b(6.70, 8.30, y0 + .03, y0 + .07, 2.36, 3.02, WOOD, "wood", "", 0, .6), front(a, SIGN, "menu", 6.75, 7.50, 2.41, 2.97, y0 + .026, "ysignin", (0, .15, 1, 1), occ=.1), front(a, SIGN, "cafe", 7.54, 8.25, 2.55, 2.90, y0 + .026, "ysignin", (0, 0, .42, 1), occ=.1)
    with a.at((4.72, -.95, FL), -.5):                                                                          # 立在咖啡角口上的 A 字黑板
        for s_ in (-1, 1):
            with a.at((0, s_ * .16, 0), R=K.rot(s_ * .16, 0, 0)):
                a.B(-.28, .28, -.012, .012, .05, .92, WOOD, "wood", .008)
                front(a, SIGN, "menu", -.24, .24, .16, .86, -.0135 if s_ < 0 else .0135, "ysignin", back=s_ > 0, occ=.1)
    # 杯架：后墙两窗之间，三层，挂钩上一排杯子
    with a.at((0, BB - .21, 0)):
        for j, zz in enumerate((1.62, 2.02, 2.42)):
            a.B(6.74, 8.06, -.24, 0, zz - .03, zz, "#8E6245", "wood", .010)
            for u in (6.80, 8.00):
                a.beam((u, -.01, zz - .20), (u, -.20, zz - .04), .03, .04, DARK, "wood", .005)
            for i in range(7):
                u = 6.86 + i * .184
                if j == 2:
                    a.put(K.lathe([(.05, 0), (.052, .01), (.052, .15), (.045, .16), (.001, .165)], 8).move(u, -.12, zz), "paint", ("#6B4630", "#C9A86A", "#5B3A2C")[i % 3], 0, smooth=True), a.b(u - .025, u + .025, -.176, -.172, zz + .04, zz + .10, "#F6F1E4", "paint", "k", 0)
                elif j == 1:
                    a.put(K.lathe([(.05, 0), (.065, .008), (.062, .012 + .010 * (i % 4)), (.001, .013 + .010 * (i % 4))], 9).move(u, -.12, zz), "paint", ("#F3EFE4", "#DDE6E4")[i % 2], 0, smooth=True)
                a.put(K.lathe([(.026, -.075), (.034, -.02), (.030, -.02)], 7).move(u, -.12, zz - .035), "paint", ("#F3EFE4", "#8C3B2E", "#4F7F8C", "#E9C98A")[(i + j) % 4], 0, smooth=True) if j else None
    with a.at((BXR - .22, -1.68, FL), -pi / 2):                                                                 # 书架
        R.BookShelf(a), halo(a, -.6, .6, -.30, 0, .004, "#A87C55", "wood", .2, .6)
    for x in (4.75, 6.75, 8.7):                                                                                # 窗台上的小盆、杯子
        a.put(K.lathe([(.05, 0), (.07, .08), (.06, .08)], 9).move(x + .35, BF + .12, 1.36), "paint", ("#8C5A42", "#5E7F8C", "#F3EFE4")[int(x) % 3], 0, smooth=True), T.bush(a, (x + .35, BF + .12, 1.50), (.09, .06, .09), 14, S8.LEAF, .07, .006)
    halo(a, 5.1, 9.9, y0, y0 + .5, FL + .004, "#A87C55", "wood", .26, .58)


def hall(a):
    """站房里：挑空大厅（天井画、吊灯、中间一张大桌、富士山棱线长椅、售票窗、检票口），右边一间候车兼咖啡角。"""
    r = a.rng
    t = .20
    with inside(a):
        RL.tiles(a, CL, CR, CF + .1, BB, FL, .60, .60, "#CDBFA6", "conc", .004, .05, "#8C7E69")
        n = 22
        for i in range(n):                                                                           # 右翼的木地板
            y0, y1 = lerp(BF, BB, i / n), lerp(BF, BB, (i + 1) / n)
            a.put(quad((CR, y0 + .004, FL), (BXR, y0 + .004, FL), (BXR, y1 - .004, FL), (CR, y1 - .004, FL)).box_uv(r), "wood", hexk("#A87C55", r.normal(1, .06)), 0, occ=.5)
        PLS, LOW = "#F3EAD6", "#7A5239"

        def wal(o, yaw, L, z0, z1, H=(), dado=True):
            with a.at(o, yaw):
                S8.plaster(a, L, z0 if not dado else FL + 1.0, z1, PLS, [h for h in H if h[1] + h[3] > FL + 1.0 or not dado], 1.2, "wall", damp=0, soot=.04, seed=int(L * 3))
                if dado:
                    S8.planks_v(a, L, FL, FL + 1.0, LOW, [h for h in H if h[1] < FL + 1.0], .20, dirt=.05)
                    for u0, u1 in _gaps(L, [h for h in H if h[1] < FL + 1.05]):
                        a.B(u0, u1, -.05, .0, FL + .98, FL + 1.06, DARK, "wood", .010), a.B(u0, u1, -.03, .0, FL, FL + .12, DARK, "wood", .008)
        inv = lambda H, L: [(L - h[0] - h[2], *h[1:]) for h in H]
        CW = CR - CL
        side, UP = [(.90, 1.35, 1.25, 1.65), (6.85, 1.35, 1.25, 1.65)], [(1.35, 3.95, 1.35, 1.75), (3.825, 3.95, 1.35, 1.75), (6.30, 3.95, 1.35, 1.75)]
        wal((CR, CF + t, 0), pi, CW, FL, ZC, inv([(DOORW[0], FL, DOORW[1], DOORW[2])] + side + UP, CW))
        wal((CL, BB - t, 0), 0, CW, FL, ZC, [(GATE[0] - CL, FL, GATE[1] - GATE[0], 2.55)] + [(CW - 1.0 - i * 2.5 - 1.9, 4.3, 1.9, 1.15) for i in range(3)])
        wal((CL + .02, CF + t, 0), pi / 2, BB - CF - 2 * t, FL, ZC, [(1.7 + i * 2.5, 4.75, 1.2, .95) for i in range(3)] + [(3.6, 1.45, 1.05, 1.15), (5.2, 1.45, 1.05, 1.15)])
        with a.at((CR - .02, BB - t, 0), -pi / 2):                                                    # 大厅和右翼之间：上半截墙，底下三跨敞开
            L = BB - CF - 2 * t
            S8.plaster(a, L, 3.22, ZC, PLS, [(1.2 + i * 2.5, 4.75, 1.2, .95) for i in range(3)], 1.2, "wall", damp=0, soot=.04)
        a.B(CR - .04, CR + .20, BF + .02, BB - .02, 3.02, 3.26, WOOD, "wood", .02)
        for y in (BF + .12, -2.2, BB - .12):
            a.beam((CR + .08, y, FL), (CR + .08, y, 3.04), .22, .22, WOOD, "wood", .018, up=(0, 1, 0), segs=2)
            for s in (-1, 1):
                if BF < y + s * .7 < BB:
                    a.beam((CR + .08, y, 2.42), (CR + .08, y + s * .60, 3.02), .09, .12, WOOD, "wood", .010)
        W = BXR - CR
        wal((BXR, BF + t, 0), pi, W, FL, ZW, inv([(W - h[0] - h[2], *h[1:]) for h in WINF], W))
        wal((CR, BB - t, 0), 0, W, FL, ZW, inv([(1.0, 1.35, 1.3, 1.55), (3.9, 1.35, 1.3, 1.55)], W))
        wal((BXR - t, BB - t, 0), -pi / 2, BB - BF - 2 * t, FL, ZW, inv([(1.6 - t, 1.35, 1.15, 1.70), (5.6 - t, 1.35, 1.15, 1.70)], BB - BF - 2 * t))
        # 大厅天花：木格、中间一幅画；右翼：木板
        a.put(quad((CL, BB, ZC), (CR, BB, ZC), (CR, CF, ZC), (CL, CF, ZC)).box_uv(), "wall", "#EFE4CC", 0, occ=.3)
        cx, cy, q = (CL + CR) / 2, (CF + BB) / 2, 2.55
        pic(a, SIGN, "ceil", [(cx + q, cy - q, ZC - .06), (cx - q, cy - q, ZC - .06), (cx - q, cy + q, ZC - .06), (cx + q, cy + q, ZC - .06)], "ysignin", occ=.1)
        for s in (-1, 1):
            a.B(cx - q - .16, cx + q + .16, cy + s * (q + .08) - .10, cy + s * (q + .08) + .10, ZC - .16, ZC, WOOD, "wood", .02), a.B(cx + s * (q + .08) - .10, cx + s * (q + .08) + .10, cy - q, cy + q, ZC - .16, ZC, WOOD, "wood", .02)
            for k in (-1, 0, 1):
                a.beam((cx + s * (q + .1), cy + k * 2.4, ZC - .08), (CR if s > 0 else CL, cy + k * 2.4, ZC - .08), .12, .14, WOOD, "wood", .012), a.beam((cx + k * 2.3, cy + s * (q + .1), ZC - .08), (cx + k * 2.3, BB if s > 0 else CF, ZC - .08), .12, .14, WOOD, "wood", .012)
        for i in range(11):
            y0, y1 = lerp(BF, BB, i / 11), lerp(BF, BB, (i + 1) / 11)
            a.put(quad((CR, y1 - .004, ZW), (BXR, y1 - .004, ZW), (BXR, y0 + .004, ZW), (CR, y0 + .004, ZW)).box_uv(r), "wood", hexk("#B98A62", r.normal(1, .05)), 0, occ=.3)
        for x in (5.6, 7.2, 8.8):
            a.beam((x, BF, ZW - .06), (x, BB, ZW - .06), .12, .14, WOOD, "wood", .012)
        # 售票处：左墙两个窗口，铜栅，台板，上头一块匾；旁边路线图、时刻表
        with a.at((CL + .02, CF + t, 0), pi / 2):
            for u in (3.6, 5.2):
                S8.pane(a, u, u + 1.05, 1.45, 2.60, .10, "book", (.1, .1, .9, .95))
                S8.reveal(a, u, 1.45, 1.05, 1.15, .10, WOOD)
                a.B(u - .10, u + 1.15, -.05, .02, 2.58, 2.70, WOOD, "wood", .012), a.B(u - .10, u, -.05, .02, 1.42, 2.60, WOOD, "wood", .012), a.B(u + 1.05, u + 1.15, -.05, .02, 1.42, 2.60, WOOD, "wood", .012)
                for k in range(8):
                    a.bar((u + .09 + k * .124, -.005, 1.72), (u + .09 + k * .124, -.005, 2.58), .016, None, S8.BRASS, "metal", up=(0, 1, 0), caps=False)
                a.bar((u, -.005, 1.72), (u + 1.05, -.005, 1.72), .024, None, S8.BRASS, "metal")
            a.B(3.35, 6.50, -.42, .0, 1.36, 1.42, "#B98A5C", "wood", .014)
            for u in (3.5, 4.93, 6.35):
                a.beam((u, -.02, .98), (u, -.34, 1.34), .06, .09, WOOD, "wood", .010)
            a.b(3.95, 5.95, -.06, -.02, 2.80, 3.22, DARK, "wood", "k", 0), front(a, SIGN, "kippu", 3.98, 5.92, 2.82, 3.20, -.064, "ysignin", occ=.1)
            a.b(.35, 2.35, -.04, -.01, 1.72, 2.60, DARK, "wood", "k", 0), front(a, SIGN, "fare", .39, 2.31, 1.76, 2.56, -.044, "ysignin", occ=.1)
            a.b(7.0, 8.32, -.04, -.01, 1.55, 2.62, DARK, "wood", "k", 0), front(a, SIGN, "time", 7.04, 8.28, 1.59, 2.58, -.044, "ysignin", occ=.1)
            a.B(2.52, 3.22, -.48, .0, FL, 2.05, "#8C9A92", "paint", .02), front(a, SIGN, "time", 2.58, 3.16, 1.30, 1.95, -.484, "ysignin", occ=.1)                              # 售票机
            for k in range(6):
                a.b(2.62 + (k % 3) * .17, 2.74 + (k % 3) * .17, -.492, -.48, 1.06 - (k // 3) * .11, 1.14 - (k // 3) * .11, ("#F0C34E", "#F3EFE4")[k % 2], "paint", "k", 0)
            a.b(2.66, 3.08, -.488, -.48, .70, .80, "#23282A", "paint", "k", 0)
        hallmore(a), cafemore(a)
        # 检票口：两只木箱亭、感应柱、牌子
        with a.at((0, BB - .55, FL)):
            for x in (-.5,):
                a.B(x - .26, x + .26, -.40, .40, 0, 1.02, "#8A5F43", "wood", .02), a.B(x - .30, x + .30, -.44, .44, 1.02, 1.07, "#B98A5C", "wood", .014)
                for s in (-1, 1):
                    a.slab(x - .20, x + .20, s * .405 - .006, s * .405 + .006, .14, .90, "#9A6E4E", "wood", .006) if s < 0 else None
            for x in (-2.05, 1.05):
                a.B(x - .10, x + .10, -.16, .16, 0, .92, "#5E6668", "metal", .02), a.B(x - .11, x + .11, -.17, .17, .92, 1.02, "#2F62A8", "paint", .02), a.b(x - .06, x + .06, -.10, .02, 1.02, 1.026, "#8FCB9B", "paint", "b", 0)
        a.b(-1.45, .45, BB - .55, BB - .50, 2.42, 2.80, DARK, "wood", "", 0), front(a, SIGN, "noriba", -1.40, -.52, 2.45, 2.77, BB - .553, "ysignin", occ=.1), front(a, SIGN, "name", -.45, .40, 2.45, 2.77, BB - .553, "ysignin", (.08, 0, .92, 1), occ=.1)
        for x in (-1.3, .3):
            a.bar((x, BB - .52, 2.8), (x, BB - .52, 3.02), .016, None, "#33393B", "metal", up=(0, 1, 0)), a.bar((x, BB - .52, 3.02), (x, BB - .2, 3.02), .016, None, "#33393B", "metal")
        with a.at((cx, BB - t - .04, 3.52), R=np.eye(3) * .74):
            RL.clock(a, 0, 0, 0)
        # 中间的大桌：长圆桌面，两只花瓶、摊开的旅行册
        cy = -2.7
        g = np.linspace(-pi / 2, pi / 2, 9)
        O = [(cx + .85 + .55 * cos(u), cy + .55 * sin(u)) for u in g] + [(cx - .85 - .55 * cos(u), cy - .55 * sin(u)) for u in g]
        n = len(O)
        V = [(*p, FL + .68) for p in O] + [(*p, FL + .735) for p in O]
        a.put(K.Piece(V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], [0, .1] + [.8] * n).box_uv(), "wood", "#A9774E", 0)
        for s in (-1, 1):
            a.put(K.lathe([(.32, 0), (.30, .05), (.09, .12), (.07, .40), (.12, .60), (.24, .68)], 12).move(cx + s * .75, cy, FL), "wood", WOOD, 0, smooth=True)
        for i, (x, y, w) in enumerate(((-.95, -.12, .3), (-.35, .18, -.2), (.42, -.2, .1), (1.0, .12, -.4))):
            with a.at((cx + x, cy + y, FL + .737), w):
                a.b(-.15, .15, -.105, .105, 0, .012 + .006 * (i % 2), "#F3EFE4", "paint", "b", 0)
                pic(a, SIGN, ("po_train", "fare", "po_onsen", "po_fes")[i], [(-.145, -.10, .0205), (.145, -.10, .0205), (.145, .10, .0205), (-.145, .10, .0205)], "ysignin", occ=.1)
        R.flowers(a, cx + .05, cy, FL + .92, 9, .12, .26, ("#E9A5B4", "#F6F2E8", "#F6D65C"), .06), a.put(K.lathe([(.05, 0), (.085, .05), (.08, .13), (.045, .18), (.055, .20), (.04, .2)], 12).move(cx + .05, cy, FL + .737), "paint", "#4F7F8C", 0, smooth=True)
        # 长椅
        for x, y, w in ((CL + .62, -5.35, pi / 2), (3.15, -5.2, -pi / 2), (3.15, -.2, -pi / 2), (CL + .62, .95, pi / 2)):
            ridgebench(a, x, y, FL, 1.9, w)
        # 吊灯：大厅四盏三球灯，右翼三盏搪瓷罩
        for x, y in ((cx - 1.7, cy + 1.9), (cx + 1.7, cy + 1.9), (cx - 1.7, cy - 2.2), (cx + 1.7, cy - 2.2)):
            a.tube([(x, y, ZC - .12), (x, y, 3.95)], .012, "#33393B", "metal", 5)
            for k in range(3):
                u = k * TAU / 3 + .5
                a.tube([(x, y, 4.0), (x + .22 * cos(u), y + .22 * sin(u), 3.94), (x + .34 * cos(u), y + .34 * sin(u), 3.86)], .012, S8.BRASS, "metal", 5)
                a.put(R.ball(.10, n=9, m=5).move(x + .34 * cos(u), y + .34 * sin(u), 3.76), "lamp", "#FFFFFF", 0, smooth=True)
            a.put(K.lathe([(.001, -.06), (.05, -.03), (.05, .03), (.001, .06)], 8).move(x, y, 3.97), "metal", S8.BRASS, 0, smooth=True)
        for x, y in ((5.8, -4.9), (8.6, -4.9), (5.9, -.4), (7.4, -.4), (8.9, -.4)):
            a.tube([(x, y, ZW), (x, y, 2.50)], .008, "#33393B", "metal", 4)
            a.put(K.lathe([(.18, 0), (.17, .03), (.06, .13), (.03, .17), (.001, .18)], 14).move(x, y, 2.32), "paint", "#3F5F58", 0, smooth=True), a.put(K.lathe([(.001, .10), (.06, .11), (.172, .025), (.178, .002)][::-1], 14).move(x, y, 2.32), "paint", "#F6F1E4", 0, smooth=True)
            a.put(R.ball(.055, n=8, m=5).move(x, y, 2.37), "lamp", "#FFFFFF", 0, smooth=True)
        # 咖啡角：木台、高脚凳、后架、菜单
        x0, x1, y0 = 5.1, 9.9, .15
        a.b(x0 + .04, x1 - .04, y0 + .04, y0 + .52, FL, FL + .98, "#7A5239", "wood", "tb", 0)
        n = 24
        for i in range(n):
            u = lerp(x0, x1, (i + .5) / n)
            a.b(u - .088, u + .088, y0, y0 + .04, FL + .06, FL + .97, hexk("#8E6245", r.normal(1, .07)), "wood", "k", .02, .5)
        a.B(x0 - .06, x1 + .06, y0 - .10, y0 + .58, FL + .98, FL + 1.03, "#B98A5C", "wood", .014), a.b(x0, x1, y0 - .008, y0 + .01, FL, FL + .07, DARK, "wood", "", 0)
        front(a, SIGN, "cafe", 6.35, 8.65, FL + .34, FL + .80, y0 - .012, "ysignin", occ=.1)
        for x in (5.6, 6.7, 7.8, 8.9):
            with a.at((x, y0 - .48, FL)):
                R.stool(a, 0, 0, .66, "#7A5239", "#4F7A56", .16)
        x, z = 9.4, FL + 1.03                                                                        # 收银
        a.B(x - .16, x + .16, y0 + .16, y0 + .44, z, z + .10, "#33393B", "paint", .012), a.B(x - .12, x + .12, y0 + .30, y0 + .34, z + .10, z + .30, "#33393B", "paint", .012)
        with a.at((0, BB - t - .01, 0)):                                                              # 后架：瓶罐、杯子、书、菜单黑板、头牌
            for i, n_ in enumerate(("h_wan", "h_yama", "h_tsuki", "h_hana")):
                x = 5.25 + i * 1.32
                a.put(K.lathe([(.21, -.02), (.215, 0), (.21, .02)], 22).turn(pi / 2, 0, 0).move(x, -.03, 3.02 - .27), "metal", S8.BRASS, 0, smooth=True), discpic(a, SIGN, n_, (x, -.053, 2.75), .20, "ysignin", 22)
        with a.at((BXR - t - .02, 0, 0), -pi / 2):
            a.b(-.55, .25, -.035, 0, FL + 1.05, FL + 1.95, DARK, "wood", "k", 0), front(a, SIGN, "menu", -.51, .21, FL + 1.09, FL + 1.91, -.039, "ysignin", occ=.1)
        for x, y, c in ((6.0, -4.9, "#8A5F43"), (8.8, -4.9, "#8A5F43")):                                # 圆桌和椅子
            a.put(K.lathe([(.26, 0), (.24, .03), (.045, .06), (.040, .66), (.10, .69), (.38, .70), (.39, .72), (.38, .74), (.001, .74)], 18).move(x, y, FL), "wood", c, 0, smooth=False)
            for w in (0.1, pi + .2):
                with a.at((x + .72 * sin(w) * -1, y - .72 * cos(w), FL), w + pi):
                    R.chair(a, 0, 0, 0, "#8A5F43", "#4F7A56")
            R.cup(a, x - .12, y + .08, FL + .74, .036, .06, "#F3EFE4", "#5B3A2C"), R.dish(a, x + .13, y - .06, FL + .74, .08)
        # 靠墙的小件：册子架、伞架、盆栽、寄物柜、老式座钟
        with a.at((BXR - t - .02, -3.1, FL), -pi / 2):
            for j in range(4):
                a.b(-.42, .42, -.20 + j * .03, -.0, .30 + j * .36, .32 + j * .36, "#8E6245", "wood", "", 0, .5)
                for k in range(5):
                    front(a, SIGN, ("po_train", "po_night", "po_onsen", "po_fes")[(k + j) % 4], -.40 + k * .162, -.26 + k * .162, .33 + j * .36, .55 + j * .36, -.16 + j * .03, "ysignin", occ=.2)
            for u in (-.43, .43):
                a.B(u - .02, u + .02, -.22, 0, 0, 1.75, "#7A5239", "wood", .008)
        potted(a, 3.45, -3.35, FL, 2), potted(a, CL + .55, -3.55, FL, 2), potted(a, 10.0, -6.05, FL, 0), potted(a, CL + .55, -6.35, FL, 1), potted(a, 3.62, 1.66, FL, 2)


def passage(a):
    """检票口外的过道：木顶、铺面、上站台的台阶和坡道、扶手。"""
    r = a.rng
    x0, x1 = -9.0, 9.8
    RL.tiles(a, x0, x1, BB, 3.9, FL, .60, .57, "#C4B8A2", "conc", .006, .045, "#8C8272")
    for q0, q1 in ((x0, -3.5), (1.5, 2.0)):                                                          # 台阶两边的平台补到站台墙脚
        RL.tiles(a, q0, q1, 3.9, PB - .02, FL, .60, .50, "#C4B8A2", "conc", .006, .045, "#8C8272")
    a.put(quad((x0, PB, -.4), (x0, BB, -.4), (x0, BB, FL), (x0, PB, FL)).box_uv(), "conc", "#A9A598", 0)
    a.put(quad((x1, BB, -.4), (x1, PB, -.4), (x1, PB, FL), (x1, BB, FL)).box_uv(), "conc", "#A9A598", 0)
    for i, (y0, z) in enumerate(((3.9, .6167), (4.25, .7833), (4.6, PZ))):                               # 三步
        for k in range(4):
            p, q = -3.5 + k * 1.25, -2.25 + k * 1.25
            a.B(p + .004, q - .004, y0, 4.92, FL - .02 if i == 0 else z - .19, z, hexk("#C9C4B7", r.normal(1, .04)), "conc", .018)
            a.b(p + .01, q - .01, y0 + .02, y0 + .07, z, z + .004, "#E3B23A", "conc", "b", 0, .5)
    n = 6                                                                                             # 坡道：2 → 8，1:12，尽头平台
    for i in range(n):
        p, q = 2.0 + i, 3.0 + i
        zp, zq = lerp(FL, PZ, i / n), lerp(FL, PZ, (i + 1) / n)
        a.put(quad((p, 3.52, zp + .002), (q, 3.52, zq + .002), (q, 4.92, zq + .002), (p, 4.92, zp + .002)).box_uv(), "conc", hexk("#BDB8AB", r.normal(1, .03)), 0, occ=.4)
        a.put(quad((p, 3.52, FL - .05), (q, 3.52, FL - .05), (q, 3.52, zq + .002), (p, 3.52, zp + .002)).box_uv(), "conc", "#A9A598", 0)
        for k in range(3):
            u = p + .2 + k * .33
            a.b(u - .02, u + .02, 3.60, 4.84, lerp(zp, zq, .2 + k * .33) + .001, lerp(zp, zq, .2 + k * .33) + .008, "#A9A395", "conc", "b", 0, .5)
    a.B(8.0, x1, 3.52, 4.92, FL - .05, PZ, "#BDB8AB", "conc", .015)
    rail = lambda P, posts: [a.tube([(x, y, z + h) for x, y, z in P], .022, "#6E4A35", "metal", 7) for h in (.55, .90)] + [a.tube([(x, y, z - .02), (x, y, z + .90)], .024, "#6E4A35", "metal", 7) for x, y, z in posts]
    rail([(2.0, 3.60, FL), (8.0, 3.60, PZ), (x1 - .06, 3.60, PZ)], [(2.0 + i * 1.5, 3.60, lerp(FL, PZ, i / 4)) for i in range(5)] + [(x1 - .06, 3.60, PZ)])
    rail([(x1 - .06, 3.60, PZ), (x1 - .06, 4.95, PZ)], [(x1 - .06, 4.95, PZ)])
    rail([(2.0, 4.86, FL), (7.2, 4.86, lerp(FL, PZ, 5.2 / 6))], [(2.0 + i * 1.3, 4.86, lerp(FL, PZ, i * 1.3 / 6)) for i in range(5)])
    for x in (-3.42, 1.42):
        rail([(x, 3.8, FL), (x, 4.7, PZ - .1)], [(x, 3.8, FL), (x, 4.7, PZ)])
    for p, q in ((x0 + .1, -3.5), (1.5, 1.98)):                                                       # 台阶旁边：栏杆拦着落差
        a.B(p, q, PB - .10, PB + .02, FL, PZ, "#A9A598", "conc", .01)
    picket(a, (x0 + .15, PB + .10), (-3.6, PB + .10), PZ, .90)
    picket(a, (x0 + .10, BB + .05), (x0 + .10, PB), FL, 1.35)
    picket(a, (x1 - .02, BB + .05), (x1 - .02, 3.55), FL, 1.35)
    zt = lambda y: lerp(3.62, 3.46, (y - BB) / (4.45 - BB))                                             # 木顶：靠墙高、往外低，伸在站台棚底下
    for x in np.arange(x0 + .1, x1 + .01, .62):
        T.bar(a, (x, BB + .02, zt(BB) - .05), (x, 4.43, zt(4.43) - .05), .055, .09, "wood", hexk("#8E6245", r.normal(1, .06)))
    for i in range(5):
        p, q = lerp(BB, 4.45, i / 5) + .003, lerp(BB, 4.45, (i + 1) / 5) - .003
        a.put(quad((x0, q, zt(q)), (x1, q, zt(q)), (x1, p, zt(p)), (x0, p, zt(p))).box_uv(r), "wood", hexk("#B07F56", r.normal(1, .05)), 0, occ=.5)
    a.put(quad((x0 - .05, BB, zt(BB) + .03), (x1 + .05, BB, zt(BB) + .03), (x1 + .05, 4.50, zt(4.5) + .03), (x0 - .05, 4.50, zt(4.5) + .03)).box_uv(), "metal", "#7B5140", 0)
    a.put(quad((x0, 4.45, zt(4.45) + .012), (x1, 4.45, zt(4.45) + .012), (x1, BB, zt(BB) + .012), (x0, BB, zt(BB) + .012)).box_uv(), "wood", "#6B4832", 0, occ=.3)
    a.beam((x0 - .05, 4.47, zt(4.45) - .02), (x1 + .05, 4.47, zt(4.45) - .02), .05, .16, "#5E4030", "wood", .008, segs=5)
    for x in (-8.6, -6.2, 8.9):
        a.beam((x, 4.32, FL if x < 0 else PZ), (x, 4.32, zt(4.32) - .10), .13, .13, WOOD, "wood", .012, up=(0, 1, 0))
    a.beam((x0, 4.32, zt(4.32) - .16), (x1, 4.32, zt(4.32) - .16), .11, .14, WOOD, "wood", .010, segs=6)
    for x in (-7.4, -4.4, 2.6, 5.6):
        a.put(K.lathe([(.06, .10), (.10, .06), (.11, 0), (.10, -.06), (.001, -.09)], 10).move(x, 3.2, zt(3.2) - .14), "lamp", "#FFFFFF", 0, smooth=True)
    ridgebench(a, -7.6, 2.62, FL, 1.8, pi)
    potted(a, -5.0, 2.55, FL, 1), potted(a, 6.9, 2.5, FL, 0), potted(a, 4.6, 2.5, FL, 2)


# ============================================================================ 寝台客车
ROOFP = [(1.45, 3.05), (1.43, 3.35), (1.32, 3.62), (1.08, 3.82), (.70, 3.95), (.30, 4.01), (0.0, 4.02)]            # 车顶：半宽、离轨面高
BLUE = "#24477F"


BERTH = []


def berth(a, k):
    """寝台客车一扇窗后面的小间：左右两层铺、蓝绒坐垫、白枕巾、窗下小桌、梯子、阅读灯，窗帘拉开的多少随 k 变。局部 y = 0 是车窗，往里是 +y。"""
    r, w, d, z0, z1 = a.rng, .805, 1.40, 1.12, 2.98
    CRM, BLU = "#E9DFC4", "#3E5F9A"
    a.put(quad((-w, d, z0), (w, d, z0), (w, d, z1), (-w, d, z1)).box_uv(), "conc", CRM, 0, k=[.70, .70, .92, .92])
    for s in (-1, 1):
        P = [(s * w, .02, z0), (s * w, d, z0), (s * w, d, z1), (s * w, .02, z1)]
        a.put(quad(*(P if s < 0 else P[::-1])).box_uv(), "conc", CRM, 0, k=.88)
    a.put(quad((-w, .02, z0), (w, .02, z0), (w, d, z0), (-w, d, z0)).box_uv(), "conc", "#8C7A62", 0), a.put(quad((-w, d, z1), (w, d, z1), (w, .02, z1), (-w, .02, z1)).box_uv(), "conc", "#F1EAD6", 0)
    a.b(-.10, .10, .25, 1.1, z1 - .03, z1, "#FFFFFF", "paint", "t", 0)
    for s in (-1, 1):
        x0, x1 = sorted((s * w, s * .27))
        for z, c in ((1.50, BLU), (2.24, "#F1EEE4")):                                                      # 下铺蓝绒、上铺白床单
            a.B(x0, x1, .10, d, z - .05, z, "#8A6242", "wood", .008)
            a.puff(x0 + .01, x1 - .01, .12, d - .01, z, z + .11, c, "cloth", 1)
            a.puff(x0 + .06, x1 - .06, d - .42, d - .12, z + .10, z + .19, "#F6F3EA", "cloth", 1)
        a.put(quad((s * .275, .12, 1.12), (s * .275, d, 1.12), (s * .275, d, 1.45), (s * .275, .12, 1.45)).box_uv() if s > 0 else quad((s * .275, d, 1.12), (s * .275, .12, 1.12), (s * .275, .12, 1.45), (s * .275, d, 1.45)).box_uv(), "conc", "#5B4A3A", 0)
        a.b(min(s * w, s * (w - .03)), max(s * w, s * (w - .03)), .35, d - .2, 1.62, 2.02, BLU, "cloth", "", 0)          # 靠背
        a.tube([(s * .275, .14, 2.36), (s * .275, .14, 2.52), (s * .275, .95, 2.52), (s * .275, .95, 2.36)], .010, "#C9CECC", "metal", 5)      # 上铺护栏
        a.put(R.ball(.035, n=7, m=5).move(s * (w - .06), 1.05, 2.12), "lamp", "#FFFFFF", 0, smooth=True), a.B(s * (w - .03) - .02, s * (w - .03) + .02, 1.02, 1.08, 2.08, 2.18, S8.BRASS, "metal", .004)
        q = (.26, .52, .40)[k] if s < 0 else (.26, .24, .46)[k]                                             # 窗帘：一褶一褶
        n, xa = 9, s * w * .96
        u = np.linspace(0, 1, n)
        V = [(xa - s * q * t, .075 + .022 * (i % 2), z) for z in (1.70, 2.88) for i, t in enumerate(u)]
        F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
        a.put(K.Piece(V, F if s < 0 else [f[::-1] for f in F]).box_uv(), "cloth", "#C9A86A", 0, k=np.tile(np.where(np.arange(n) % 2, .74, 1.08), 2))
        a.b(min(xa, xa - s * q), max(xa, xa - s * q), .070, .10, 2.02, 2.06, "#8C3B2E", "cloth", "k", 0) if q < .3 else a.b(xa - .01, xa + .01, .07, .10, 2.0, 2.06, "#8C3B2E", "cloth", "", 0)
    a.b(-w, w, .05, .10, 2.86, 2.91, "#8A6242", "wood", "", 0)
    a.B(-.20, .20, .06, .40, 1.76, 1.79, "#A9774E", "wood", .008), a.b(-.02, .02, .20, .24, 1.12, 1.76, "#8E9698", "metal", "tb", 0)      # 小桌，桌上的茶和便当
    if k != 1:
        a.put(K.lathe([(.026, 0), (.030, .09), (.012, .11), (.012, .13)], 8).move(.09, .22, 1.79), "paint", ("#6E9A56", "#E9E4D6", "#C8503E")[k], 0, smooth=True), a.b(-.14, .02, .14, .28, 1.79, 1.825, "#8C3B2E", "paint", "b", 0)
    for u in (-.13, .13):                                                                                 # 上铺的梯子
        a.bar((u, 1.12, 1.12), (u, 1.12, 2.4), .024, None, "#C9CECC", "metal", up=(0, 1, 0))
    for z in (1.35, 1.62, 1.89, 2.16):
        a.bar((-.13, 1.12, z), (.13, 1.12, z), .020, None, "#C9CECC", "metal", caps=False)


def underkit(a, x=0.0):
    """转向架上再加的零件：螺旋弹簧、闸瓦和拉杆、轴箱螺栓、减振器、踏面磨亮的一圈。"""
    with a.at((x, 0, 0)):
        for s in (-1, 1):
            for e in (-.36, .36):                                                                        # 弹簧：一圈圈
                pr = [(.075 + .016 * (i % 2), .46 + i * .022) for i in range(13)]
                a.put(K.lathe(pr, 10).move(e, s * 1.02, 0), "rubber", "#6B7072", 0, smooth=True)
            a.B(-.52, .52, s * 1.02 - .11, s * 1.02 + .11, .74, .79, "#5D6164", "rubber", .012)
            for e in (-1.05, 1.05):
                a.put(K.lathe([(.055, 0), (.060, .02), (.045, .05), (.001, .055)], 10).turn(-s * pi / 2, 0, 0).move(e, s * 1.11, .44), "rubber", "#7E8385", 0, smooth=True)
                for q in range(4):
                    t = q * pi / 2 + .4
                    S8.bolt(a, e + .10 * cos(t), s * 1.115, .44 + .10 * sin(t), .013, "y", s)
                a.b(e - .035 + (.47 if e < 0 else -.47), e + .035 + (.47 if e < 0 else -.47), min(s * .47, s * .62), max(s * .47, s * .62), .26, .62, "#4B3A30", "rubber", "", 0)      # 闸瓦
                a.put(K.lathe([(.452, -.012), (.456, 0), (.452, .012)], 20).turn(pi / 2, 0, 0).move(e, s * .585, .43), "metal", "#B9BDBC", 0, smooth=True)
            a.tube([(-.62, s * .86, .34), (.62, s * .86, .34)], .020, "#5D6164", "metal", 6), a.tube([(.62, s * 1.06, .60), (1.0, s * 1.10, .92)], .032, "#7E8385", "metal", 7), a.tube([(.80, s * 1.08, .76), (1.0, s * 1.10, .92)], .044, "#D9A33E", "metal", 7)


def carend(a):
    """车端（局部 +x 朝外）：扶梯、跨接线、风管、端梁、车号、脚蹬、缓冲梁上的螺栓。"""
    for z in np.arange(1.20, 3.35, .30):                                                                   # 登车顶的梯子
        a.bar((.075, 1.08, z), (.075, 1.36, z), .020, None, "#C9CECC", "metal", caps=False)
    for y in (1.08, 1.36):
        a.bar((.075, y, 1.12), (.075, y, 3.42), .024, None, "#C9CECC", "metal", up=(1, 0, 0))
        for z in (1.3, 3.2):
            a.bar((0, y, z), (.075, y, z), .02, None, "#C9CECC", "metal", caps=False)
    a.B(-.02, .06, -1.38, 1.38, .92, 1.06, "#2B2F31", "rubber", .012)
    for y in (-1.2, -.9, -.62, .62, .9, 1.2):
        a.put(K.lathe([(.020, 0), (.016, .014), (.001, .016)], 6).turn(0, pi / 2, 0).move(.06, y, .99), "metal", "#5D6164", 0, smooth=True)
    for y, c in ((-.78, "#C8443A"), (-.66, "#E9E4D6"), (.70, "#33393B")):                                     # 风管、跨接线：垂一道弯挂回去
        a.tube([(.05, y, .98), (.17, y, .90), (.25, y + .03, .70), (.24, y + .10, .52), (.16, y + .16, .50)], .024, "#33393B", "rubber", 6), a.put(K.lathe([(.034, -.03), (.034, .03)], 8).turn(0, pi / 2, 0).move(.07, y, .98), "paint", c, 0, smooth=True)
    a.B(.0, .10, -1.30, -1.02, 1.42, 1.62, "#7E8385", "metal", .010), a.tube([(.08, -1.16, 1.44), (.20, -1.10, 1.16), (.27, -.95, .98), (.22, -.82, 1.06)], .026, "#33393B", "rubber", 6)
    pic(a, SIGN, "cnum", [(.012, .52, 3.12), (.012, 1.04, 3.12), (.012, 1.04, 3.24), (.012, .52, 3.24)], "ysign", occ=.1)
    for y in (-1.30, 1.30):
        a.tube([(.03, y - .10, .92), (.03, y - .10, .62), (.03, y + .10, .62), (.03, y + .10, .92)], .014, "#8E9698", "metal", 5)


def sleeper(a):
    """旧蓝色寝台客车一节：蓝底两道白带、大方窗、一端折棚一端亮着的头牌。沿 X，z=0 是轨面，停在一截短轨上，不能进。"""
    r = a.rng
    L, W, z0, z1 = CAR[2], 1.45, 1.02, 3.05
    wins = [-7.2 + i * 1.62 for i in range(10)]
    doors = [-L + .75, L - .75]
    for s in (-1, 1):
        with a.at((0, s * W, 0), 0.0 if s < 0 else pi):
            H = [(c - .60, 1.86, 1.20, .92) for c in wins] + [(d - .37, 1.12, .74, 1.86) for d in doors]
            T.wall(a, L, z0, z1, BLUE, H, "carpaint", 1.3, x0=-L, dirt=False, eave=False)
            for i, (u, z, w, h) in enumerate(H[:-2]):
                c = u + w / 2                                                                         # 窗里是真的铺位：每扇窗后面一间（berth）
                BERTH.append((CAR[0] - .02 + (c if s < 0 else -c), CAR[1] + s * W, RL.RAIL, 0.0 if s < 0 else pi))
                S8.reveal(a, u, z, w, h, .05, "#C9CECC", "metal", .8), S8.glints(a, u + .08, u + w - .08, z + .08, z + h - .06, .012, 2, "#CFE2E4", i + 20)
                a.b(u + w / 2 - .014, u + w / 2 + .014, .016, .05, z, z + h, "#C9CECC", "metal", "tb", 0)
                for q in ((u - .04, u + w + .04, z + h, z + h + .035), (u - .04, u + w + .04, z - .035, z), (u - .04, u, z, z + h), (u + w, u + w + .04, z, z + h)):
                    a.b(q[0], q[1], -.014, 0, q[2], q[3], "#C9CECC", "metal", "k", 0, .4)
            for j, (u, z, w, h) in enumerate(H[-2:]):                                                   # 折门
                a.put(quad((u, .06, z), (u + w, .06, z), (u + w, .06, z + h), (u, .06, z + h)).box_uv(), "carpaint", hexk(BLUE, 1.1), 0), S8.reveal(a, u, z, w, h, .06, "#C9CECC", "metal", .7)
                front(a, SIGN, "cwin", u + .12, u + w - .12, z + .82, z + h - .14, .052, "ysignlit", (.35, .2, .65, .95), occ=.1)
                a.b(u + w / 2 - .01, u + w / 2 + .01, .045, .058, z, z + h, "#16305C", "paint", "k", 0)
                for e in (u - .07, u + w + .05):
                    a.tube([(e, -.0, 1.30), (e, -.05, 1.34), (e, -.05, 2.28), (e, 0, 2.32)], .013, "#C9CECC", "metal", 5)
                a.B(u - .04, u + w + .04, -.10, .02, z - .08, z - .02, "#8E9698", "metal", .008), a.B(u + .05, u + w - .05, -.16, .02, .62, .66, "#5E6668", "metal", .006)
            for z, h in ((1.50, .10), (2.93, .055)):                                                    # 两道白带：窗下一道宽的、檐下一道细的
                for u0, u1 in _gaps(2 * L, [(q[0] + L, 0, q[2], 0) for q in H[-2:]]):
                    a.b(u0 - L, u1 - L, -.006, 0, z, z + h, "#F1F0E8", "carpaint", "k", 0, .2)
            for u in (-2.35, 5.75):                                                                     # 车身字
                front(a, SIGN, "cband", u, u + 1.35, 1.14, 1.42, -.008, "ysign", occ=.1)
            front(a, SIGN, "cdest", -8.45, -7.92, 2.32, 2.48, -.010, "ysignlit", occ=.1), a.b(-8.48, -7.89, -.008, 0, 2.29, 2.51, "#C9CECC", "metal", "k", 0)
            a.b(-L, L, -.03, .02, z1 - .02, z1 + .05, "#8E9698", "metal", "", 0, .5)
            a.b(-L + .1, L - .1, -.03, .01, z0 - .05, z0 + .03, "#16305C", "paint", "", 0, .5)
            for i in range(9):
                S8.streak(a, r.uniform(-L + .3, L - .3), 1.86 if i % 2 else 2.9, .05, r.uniform(.3, .7), BLUE, r.uniform(.72, .86), "carpaint", -.004)
    prof = [(-y, z) for y, z in ROOFP] + [(y, z) for y, z in ROOFP[::-1][1:]]
    xs = np.linspace(-L, L, 14)
    P = K.Piece([(x, y, z) for x in xs for y, z in prof], [(i * 13 + j, i * 13 + 13 + j, i * 13 + 14 + j, i * 13 + 1 + j) for i in range(13) for j in range(12)]).box_uv()
    a.put(P, "carpaint", "#8D9599", 0, smooth=True, k=1 + .06 * np.sin(P.V[:, 0] * 1.7) - .10 * (np.abs(P.V[:, 1]) > 1.2), occ=.4)
    for i in range(6):                                                                                 # 屋顶一排空调
        x = -7.0 + i * 2.8
        a.B(x - .78, x + .78, -.62, .62, 3.92, 4.10, "#7E868A", "metal", .05)
        for e in (-.36, .36):
            a.put(K.lathe([(.24, 0), (.25, .02), (.21, .025)], 14).move(x + e, 0, 4.095), "metal", "#5E6668", 0, smooth=True), a.put(T.disc((x + e, 0, 4.105), .21, 14, "z"), "paint", "#3E4548", 0)
    for e in (-1, 1):                                                                                  # 两端
        with a.at((e * L, 0, 0), 0.0 if e > 0 else pi):
            Q = [(0, y, z) for y, z in [(-1.45, z0), (1.45, z0)] + [(y, z) for y, z in prof[::-1]]]
            p = K.Piece(Q, [tuple(range(len(Q)))])
            p.uv = np.array([(q[1], q[2]) for q in Q])
            a.put(p, "carpaint", BLUE, 0)
            for z, h in ((1.50, .10),):
                for y0, y1 in ((-1.44, -.46), (.46, 1.44)):
                    a.b(0, .006, y0, y1, z, z + h, "#F1F0E8", "carpaint", "l", 0, .2)
            for y in (-.98, .98):
                pic(a, SIGN, "cwin", [(.012, y - .30, 1.95), (.012, y + .30, 1.95), (.012, y + .30, 2.72), (.012, y - .30, 2.72)], "ysignlit", (.3, .1, .7, .95), occ=.1)
                for q in ((y - .34, y + .34, 2.72, 2.76), (y - .34, y + .34, 1.91, 1.95), (y - .34, y - .30, 1.95, 2.72), (y + .30, y + .34, 1.95, 2.72)):
                    a.b(0, .02, q[0], q[1], q[2], q[3], "#C9CECC", "metal", "l", 0)
                a.put(K.lathe([(.075, 0), (.085, .03), (.07, .06)], 12).turn(0, pi / 2, 0).move(0, y * 1.12, 1.30), "metal", "#33393B", 0, smooth=True), a.put(T.disc((.058, y * 1.12, 1.30), .066, 12, "x"), "tail", "#FFFFFF", 0)
            a.B(0, .10, -.44, .44, 1.06, 3.12, "#33393B", "metal", .03)
            if e < 0:                                                                                  # 尾端：贯通门上亮着圆头牌
                a.b(.10, .115, -.36, .36, 1.12, 3.04, hexk(BLUE, 1.1), "carpaint", "l", 0)
                with a.at((.0, 0, 0), pi / 2):
                    a.put(K.lathe([(.40, .10), (.42, .12), (.42, .20), (.40, .22)], 28).turn(pi / 2, 0, 0).move(0, 0, 2.22), "metal", S8.BRASS, 0, smooth=True)
                    discpic(a, SIGN, "h_wan", (0, -.218, 2.22), .40, "ysignlit", 28)
            else:
                for i in range(4):
                    a.B(.10 + i * .055, .15 + i * .055, -.42 - .02 * (i % 2), .42 + .02 * (i % 2), 1.08, 3.10, "#3E4548" if i % 2 else "#4B5254", "paint", .01)
            for y in (-1.25, 1.25):
                a.b(.03, .05, y - .16, y - .13, 1.1, 2.9, "#C9CECC", "metal", "", 0)
    a.b(-L, L, -1.40, 1.40, z0 - .08, z0, "#3A4043", "metal", "t", 0)
    for x, w, s, h in ((-4.6, 2.0, -1, .50), (-2.1, 1.3, -1, .44), (.4, 2.4, -1, .52), (3.3, 1.0, -1, .40), (-4.2, 1.6, 1, .48), (-1.6, 2.4, 1, .52), (1.6, 1.4, 1, .44), (3.6, 1.0, 1, .42)):          # 车底的箱子
        a.B(x, x + w, min(s * .55, s * 1.30), max(s * .55, s * 1.30), z0 - .08 - h, z0 - .08, ("#565C5E", "#4F5557")[int(x) % 2], "metal", .02)
        for q in np.arange(x + .2, x + w - .1, .3):
            a.b(q - .02, q + .02, min(s * 1.296, s * 1.31), max(s * 1.296, s * 1.31), z0 - h, z0 - .15, "#6C7275", "metal", "k" if s < 0 else "f", 0)
    for s in (-1, 1):                                                                                     # 车侧小件：车号、水箱、检修门、油漆编号
        with a.at((0, s * W, 0), 0.0 if s < 0 else pi):
            front(a, SIGN, "cnum", 7.35, 7.95, 1.18, 1.32, -.009, "ysign", occ=.1)
            for u in (-6.0, 1.6, 4.4):
                a.b(u, u + .5, -.007, 0, 1.12, 1.44, hexk(BLUE, .92), "carpaint", "k", 0, .5)
                for q in (u + .04, u + .46):
                    a.b(q - .012, q + .012, -.012, -.006, 1.26, 1.30, "#8E9698", "metal", "k", 0)


def carpark_(a):
    """寝台客车脚下那段轨道和止轮木。"""
    x, y, _ = CAR
    n = 31 * .65 / 2
    with a.at((x - .02, y, 0)):
        RL.track(a, -n, n, 0.0, 1.3, 5.0, seed=7)
        c = [(-2.30, -.55), (2.30, -.55), (2.30, 0.0), (1.90, .055), (1.50, .095), (1.14, .108), (.80, .088), (-.80, .088), (-1.14, .108), (-1.50, .095), (-1.90, .055), (-2.30, 0.0)]
        for e in (-1, 1):
            a.put(K.Piece([(e * n, u, z) for u, z in c], [tuple(range(12))[::e]]).box_uv(), "ballast", "#9C9084", 0)
        for u in (-8.55, 8.55):
            for s in (-1, 1):
                a.B(u - .14, u + .14, s * .565 - .07, s * .565 + .07, .25, .42, "#D9A33E", "wood", .02)
        with a.at((0, 0, RL.RAIL)):
            sleeper(a)


# ============================================================================ 露台
def terrace(a):
    """寝台客车边上的木露台：木板面、台阶、栏杆，三张桌子，一架子头牌，说明牌，头顶一串灯泡。"""
    r = a.rng
    x0, x1, y0, y1, z = DECKB
    n = int((y1 - y0) / .15)
    for j in range(n):
        p, q = lerp(y0, y1, j / n), lerp(y0, y1, (j + 1) / n)
        for i in range(5):
            o = .5 * (j % 2)
            u, v = max(x0, lerp(x0, x1, (i + o) / 5)), min(x1, lerp(x0, x1, (i + 1 + o) / 5))
            if v > u + .1:
                a.b(u + .004, v - .004, p + .005, q - .005, z - .035, z, hexk("#A9815C", r.normal(1, .07)), "wood", "b", .02, .5)
    a.put(quad((x0, y0, z - .05), (x1, y0, z - .05), (x1, y1, z - .05), (x0, y1, z - .05)).box_uv(), "wood", "#3E2F26", 0)
    for y in (y0, y1):
        a.b(x0, x1, y - .02, y + .02, -.05, z - .03, "#7A5A42", "wood", "", 0, .5)
    for x in (x0, x1):
        a.b(x - .02, x + .02, y0, y1, -.05, z - .03, "#7A5A42", "wood", "", 0, .5)
    s0, s1 = 19.5, 24.0                                                                                 # 前面三步，留出进出的口
    for i, zz in enumerate((.177, .313)):
        a.B(s0, s1, y0 - .70 + i * .35, y0 - .34 + i * .35, -.05, zz, hexk("#A9815C", r.normal(1, .04)), "wood", .012)
    rl = lambda p, q: [a.beam((*p, z + h), (*q, z + h), .06 if h > .8 else .035, .09 if h > .8 else .05, WOOD, "wood", .010) for h in (.30, .58, .92)] + [a.beam((*(A3(*p) + (A3(*q) - A3(*p)) * k / max(1, int(round(math.dist(p, q) / 1.6)))), -.02), (*(A3(*p) + (A3(*q) - A3(*p)) * k / max(1, int(round(math.dist(p, q) / 1.6)))), z + .94), .09, .09, DARK, "wood", .010, up=(0, 1, 0)) for k in range(max(1, int(round(math.dist(p, q) / 1.6))) + 1)]
    rl((x0 + .05, y0 + .05), (s0, y0 + .05)), rl((s1, y0 + .05), (x1 - .05, y0 + .05)), rl((x1 - .05, y0 + .05), (x1 - .05, y1 - .05)), rl((x0 + .05, y0 + .05), (x0 + .05, y1 - .05)), rl((x0 + .05, y1 - .05), (x1 - .05, y1 - .05))
    for x in (15.2, 18.0, 26.2):                                                                          # 桌子、板凳
        a.B(x - .75, x + .75, -2.05, -1.35, z + .68, z + .73, "#A9774E", "wood", .012)
        for u in (-.58, .58):
            a.beam((x + u, -1.95, z), (x + u, -1.50, z + .68), .07, .07, WOOD, "wood", .008, up=(1, 0, 0)), a.beam((x + u, -1.45, z), (x + u, -1.90, z + .68), .07, .07, WOOD, "wood", .008, up=(1, 0, 0))
        for y in (-2.42, -.98):
            a.B(x - .72, x + .72, y - .14, y + .14, z + .38, z + .425, "#A9774E", "wood", .010)
            for u in (-.55, .55):
                a.b(x + u - .03, x + u + .03, y - .11, y + .11, z, z + .38, WOOD, "wood", "", 0)
    a.put(K.lathe([(.03, 0), (.03, 2.05)], 7).move(18.0, -1.7, z + .4), "paint", "#E9E4D6", 0, smooth=True)            # 一把遮阳伞
    a.put(K.lathe([(1.30, 0), (.70, .28), (.05, .46), (.001, .50)], 10).move(18.0, -1.7, z + 2.05), "cloth", "#F1E9D6", 0, k=np.repeat([1, 1.05, 1.1, 1.1], 10)), a.put(K.lathe([(.001, .44), (.68, .27), (1.29, -.005)], 10).move(18.0, -1.7, z + 2.05), "cloth", "#C9BFA6", 0)
    for u in (28.05, 30.15):                                                                             # 头牌架
        a.beam((u, -.55, z), (u, -.55, z + 1.85), .10, .10, WOOD, "wood", .012, up=(0, 1, 0))
    for h in (.72, 1.36, 1.86):
        a.beam((27.95, -.55, z + h), (30.25, -.55, z + h), .09, .07, WOOD, "wood", .010)
    for i, n_ in enumerate(("h_wan", "h_yama", "h_tsuki", "h_hana", "h_yama", "h_wan")):
        u, zz, c = 28.48 + (i % 3) * .62, z + (1.04 if i < 3 else 1.62), (-.60, )
        if i >= 3:
            zz = z + 1.61
        a.put(K.lathe([(.255, -.02), (.265, 0), (.255, .02)], 22).turn(pi / 2, 0, 0).move(u, -.62, zz), "metal", S8.BRASS, 0, smooth=True) if i < 3 else None
        discpic(a, SIGN, n_, (u, -.643, zz), .25, "ysign", 22) if i < 3 else None
        discpic(a, SIGN, n_, (u, -.597, zz), .25, "ysign", 22, True) if i < 3 else None
    for i, n_ in enumerate(("po_train", "po_night", "po_onsen", "po_fes")):                                   # 上层四张小画
        u = 28.18 + i * .47
        front(a, SIGN, n_, u, u + .30, z + 1.40, z + 1.83, -.602, "ysign", occ=.2)
    with a.at((14.0, y0 - .55, 0)):                                                                        # 说明牌
        for u in (-.42, .42):
            a.beam((u, 0, 0), (u, 0, 1.45), .07, .07, WOOD, "wood", .008, up=(0, 1, 0))
        a.b(-.52, .52, -.04, .0, .80, 1.40, DARK, "wood", "", 0, .5), front(a, SIGN, "fare", -.48, .48, .86, 1.34, -.043, "ysign", (.0, .0, 1, 1), occ=.2)
    for i, x in enumerate((13.6, 16.6, 19.0, 24.5, 27.4, 30.0)):                                              # 花盆
        potted(a, x, y0 + .42 if i in (2, 3) else -.05, z, i)
    P = [(x0 + .05, y0 + .05), (x0 + 4.4, y1 - .1), (x0 + 8.8, y0 + .05), (x0 + 13.2, y1 - .1), (x1 - .05, y0 + .05)]
    for x, y in P:
        a.beam((x, y, z), (x, y, z + 2.75), .08, .08, DARK, "wood", .010, up=(0, 1, 0))
    S8.bulbs(a, [(x, y, z + 2.70) for x, y in P], 24, .28, "#FFE6B0", .045)


# ============================================================================ 站前
ISL = (20.6, -8.6, 2.7, .85)                                                     # 广场中间的绿岛：中心、半长、半宽
BAYS_ = [25.4 + 2.05 * i for i in range(4)]                                      # 小车位的线


def gtext(a, text, x, y, h, col, gap=.92, w=.13, yaw=0.0):
    """写在路面上的大字，笔画就是标线。"""
    c, s_ = cos(yaw), sin(yaw)
    for i, ch in enumerate(text):
        for st in T.GLYPH[ch]:
            P = np.array(st, float) * h + [i * h * gap, 0]
            P = np.stack([x + P[:, 0] * c - P[:, 1] * s_, y + P[:, 0] * s_ + P[:, 1] * c], 1)
            for p, q in zip(P[:-1], P[1:]):
                e = (q - p) / max(np.linalg.norm(q - p), 1e-6) * w * h * .45
                lined(a, p - e, q + e, w * h, yard, col, up=.013, step=3)


def oval(a, cx, cy, hx, hy, z, n=26, off=0.0):
    t = np.arange(n) * TAU / n
    return [(cx + np.sign(cos(u)) * abs(cos(u)) ** .55 * (hx - off), cy + np.sign(sin(u)) * abs(sin(u)) ** .8 * (hy - off), z) for u in t]


def island(a):
    """绿岛：路缘石一圈，矮灌木和花，刻着站名的石头，一根钟柱，一盏地灯。"""
    r = a.rng
    cx, cy, hx, hy = ISL
    n = 26
    O, I, B_ = oval(a, cx, cy, hx, hy, -.05), oval(a, cx, cy, hx, hy, LOTZ + .17, off=.03), oval(a, cx, cy, hx, hy, LOTZ + .17, off=.18)
    a.put(K.Piece(O + I + B_, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)], [.2] * n + [.5] * n).box_uv(r), "conc", "#C9C4B8", 0, k=[.8] * n + [1.0] * 2 * n)
    a.put(K.Piece([(*p[:2], LOTZ + .13) for p in B_], [tuple(range(n))]).box_uv(), "conc", "#6E5A44", 0)
    P = np.array(B_)
    for i in range(0, n, 2):                                                                             # 路缘石的接缝
        p, q = A3(*O[i]), A3(*B_[i])
        a.put(K.Piece([(p[0], p[1], LOTZ), (*I[i][:2], LOTZ + .172), (*q[:2], LOTZ + .172), (*(q[:2] + [.012, 0]), LOTZ + .172), (I[i][0] + .012, I[i][1], LOTZ + .172), (p[0] + .012, p[1], LOTZ)], [(0, 5, 4, 1), (1, 4, 3, 2)]).box_uv(), "conc", "#8E897C", 0, occ=.2)
    a.put(K.stone(r, 1.7, .55, .95, n=3, corner=.30, rough=.03, cuts=3, wear=.6, skew=.05).move(cx - .55, cy, LOTZ + .52), "stone", "#A9A699", 0, smooth=False)
    a.b(cx - 1.18, cx + .08, cy - .315, cy - .26, LOTZ + .42, LOTZ + .74, DARK, "wood", "", 0, .5), front(a, SIGN, "name", cx - 1.15, cx + .05, LOTZ + .45, LOTZ + .71, cy - .318, "ysign", occ=.2)
    x = cx + 1.05                                                                                         # 钟柱
    a.put(K.lathe([(.13, 0), (.13, .12), (.065, .24), (.05, 2.9), (.07, 2.94), (.04, 3.0)], 12).move(x, cy, LOTZ + .13), "metal", "#3B4A44", 0, smooth=True)
    for w in (0.0, pi):
        with a.at((x, cy, LOTZ + 3.42), w, None):
            with a.at((0, -.03, 0), R=np.eye(3) * .74):
                RL.clock(a, 0, 0, 0)
    for i in range(44):
        u, v = r.uniform(-1, 1), r.uniform(-1, 1)
        if abs(u) ** 2 + abs(v) ** 2 > .92 or (-.62 < u < .10 and abs(v) < .5):
            continue
        T.bush(a, (cx + u * (hx - .35), cy + v * (hy - .28), LOTZ + .24), (.17, .15, .12), 13, S8.LEAF, .10, .010, ("#E9596A", "#F6D65C", "#F6F2E8", "#E9A5B4", "#9A8CC6")[i % 5])


def markings(a):
    """广场的标线和路面零碎：公交湾、小车位和车挡、写在地上的字、沥青补丁、灌缝、油渍、阀门盖。"""
    r = a.rng
    W, Y = "#E9E8E0", "#DDB04A"
    ln_ = lambda p, q, w=.12, c=W: lined(a, p, q, w, yard, c)
    for x in BAYS_:
        ln_((x, -9.2), (x, -4.9))
    ln_((BAYS_[0], -4.9), (BAYS_[-1], -4.9))
    for x in BAYS_[:-1]:
        for s in (-1, 1):
            a.B(x + 1.02 + s * .46 - .36, x + 1.02 + s * .46 + .36, -5.62, -5.48, LOTZ - .01, LOTZ + .11, Y, "conc", .028, wear=1.0)
    P = [(4.9, -9.95), (13.4, -9.95), (12.6, -11.75), (5.7, -11.75)]                                         # 公交湾
    for p, q in zip(P[1:], P[2:] + P[:1]):
        ln_(p, q, .13, Y)
    gtext(a, "BUS", 7.1, -11.45, 1.15, Y)
    for i in range(3):
        gtext(a, "TAXI", 14.2 + i * 5.2, -13.75, .95, W)
    for i in range(7):                                                                                      # 绿岛两头的导流斜线
        u = -1 if i < 3 else 1
        k = i if i < 3 else i - 3
        x = ISL[0] + u * (ISL[2] + .35 + k * .42)
        ln_((x, ISL[1] - .5 + k * .12), (x + u * .28, ISL[1] + .5 - k * .12), .11)
    for x0, x1, y0, y1, c in ((14.6, 17.2, -11.7, -10.2, "#7E8083"), (26.2, 28.9, -12.0, -10.5, "#9C9D9E"), (-6.4, -4.6, -13.6, -11.9, "#7F8184"), (22.4, 24.2, -7.4, -5.6, "#828487")):                 # 挖开又补上的长条
        zz = max(yard(x0, y0), yard(x1, y0), yard(x0, y1), yard(x1, y1)) + .008
        a.put(quad((x0, y0, zz), (x1, y0, zz), (x1, y1, zz), (x0, y1, zz)).box_uv(), "asphalt", c, 0, occ=.2)
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            lined(a, p, q, .045, lambda *_: zz, "#5E6063", up=.003, step=3)
    for i in range(6):                                                                                     # 灌过沥青的长裂缝
        x, y = r.uniform(-4, 28), r.uniform(-13.5, -10)
        for _ in range(6):
            x2, y2 = x + r.uniform(.25, .7), y + r.normal(0, .26)
            lined(a, (x, y), (x2, y2), .035, yard, "#5E6063", up=.007, step=3, wear=False)
            x, y = x2, y2
    for i in range(12):                                                                                    # 油渍、阀门小盖
        x, y, q = (15.8 + (i % 3) * 5.2 + r.uniform(-.4, .4), -13.1 + r.uniform(-.4, .4), r.uniform(.2, .45)) if i < 6 else (r.uniform(-5, 30), r.uniform(-14, -10), .085)
        t = np.arange(10) * TAU / 10
        k = 1 + (.2 * np.sin(2 * t + x) + .14 * np.sin(3 * t + y)) * (i < 6)
        a.put(K.Piece([(x + q * f * cos(u), y + q * f * sin(u), yard(x, y) + (.007 if i < 6 else .012)) for u, f in zip(t, k)], [tuple(range(10))]).box_uv(), "asphalt" if i < 6 else "metal", "#77797C" if i < 6 else "#5E6063", 0, occ=.2)
    for i in range(16):
        S8.tuft(a, *[(r.uniform(-9, 11), -9.68), (r.uniform(12, 31), -3.78), (-9.42, r.uniform(-14, -10))][i % 3], .05, 5, r.uniform(.07, .15))


CABS = ((21.2, -13.15), (26.4, -13.15))                                          # 出租车停的两格（第一格空着）


def taxi(a):
    """候客的出租车：借街上那辆两厢小车，加一道橙腰线、车顶灯、门上的字。车头朝局部 −Y。"""
    a.remap = dict(pane="carpane")
    T.CarSmall(a)
    a.remap = {}
    W, t = 1.62, lambda z: 1 - .30 * max(0.0, z - .90)
    T.flank(a, [(-1.66, .69), (1.74, .69), (1.74, .79), (-1.66, .79)], W, "paint", "#D9722E", t, .010)
    a.B(-.24, .24, .20, .34, 1.50, 1.68, "#33393B", "paint", .02)
    for back in (False, True):
        front(a, SIGN, "taxi", -.21, .21, 1.525, 1.665, .345 if back else .195, "ysignlit", back=back, occ=.1)


def bollard(a):
    """石墩：圆头、一道反光带。"""
    a.put(K.lathe([(.13, -.3), (.13, .52), (.115, .60), (.07, .66), (.001, .68)], 14, a.rng, .004), "conc", "#C9C4B8", 0, smooth=True)
    a.put(K.lathe([(.133, .42), (.133, .48)], 14), "paint", "#E3B23A", 0, smooth=True)


BOLL = [2.6 + 3.2 * i for i in range(10)]


def forecourt(a):
    """站前：铺砖人行道、三步台阶、坡道、柏油小广场、出租车位、花坛、公交牌、灯。"""
    r = a.rng
    xs, ys = np.r_[-9.5, np.arange(-8, 32, 2.0), 31.9], np.array([-14.95, -14, -13, -12, -11, -10, -9.6])
    tone = lambda x, y: 1 + .07 * np.sin(x * .55 + y * .31) * np.sin(y * .42 - x * .17) + .04 * np.sin(x * 1.7 + 1) * np.sin(y * 1.3)
    grid(a, xs, ys, yard, "asphalt", "#8F9091", tone)
    grid(a, np.arange(11.6, 32, 2.03), np.array([-9.6, -8, -6.4, -4.6, .05]), yard, "asphalt", "#8F9091", tone)
    for p, q in zip(xs[:-1], xs[1:]):
        a.put(quad((p, -14.95, -1.0), (q, -14.95, -1.0), (q, -14.95, yard(q, -14.95)), (p, -14.95, yard(p, -14.95))).box_uv(), "conc", "#A9A59A", 0)
    for p, q in zip(ys[:-1], ys[1:]):
        a.put(quad((-9.5, q, -1.0), (-9.5, p, -1.0), (-9.5, p, yard(-9.5, p)), (-9.5, q, yard(-9.5, q))).box_uv(), "conc", "#A9A59A", 0)
    a.put(quad((31.9, -14.95, -1.0), (31.9, .05, -1.0), (31.9, .05, LOTZ), (31.9, -14.95, LOTZ)).box_uv(), "conc", "#A9A59A", 0)
    # 站前人行道
    SW = .16
    RL.tiles(a, -14.0, 11.6, -9.5, BF, SW, .60, .58, "#C3A98C", "paver", .006, .05, "#8E7F70", lambda x, y: -3.6 < x < 2.6 and y > -8.5)
    for i in range(22):
        p, q = lerp(-14.0, 11.6, i / 22), lerp(-14.0, 11.6, (i + 1) / 22)
        a.B(p + .005, q - .005, -9.64, -9.48, -.3, SW + .005, hexk("#C6C2B7", r.normal(1, .04)), "conc", .02)
    for y in np.linspace(-9.5, BF - .7, 4)[:-1]:
        for x in (-14.0, 11.6):
            a.B(x - .07, x + .07, y + .005, y + .70 + .24, -.3, SW + .005, "#C6C2B7", "conc", .02)
    # 台阶、门廊地面、坡道
    for i in range(5):
        p, q = -3.5 + i * 1.2, -2.3 + i * 1.2
        a.B(p + .004, q - .004, -8.86, -8.45, -.1, .305, hexk("#C9C2B2", r.normal(1, .04)), "stone", .018), a.B(p + .004, q - .004, -8.50, CF + .30, -.1, FL, hexk("#C9C2B2", r.normal(1, .04)), "stone", .018)
        a.b(p + .01, q - .01, -8.84, -8.79, .305, .309, "#E3B23A", "conc", "b", 0, .5), a.b(p + .01, q - .01, -8.48, -8.43, FL, FL + .004, "#E3B23A", "conc", "b", 0, .5)
    for i in range(4):
        p, q = 2.5 + i, 3.5 + i
        zp, zq = lerp(FL, SW + .004, i / 4), lerp(FL, SW + .004, (i + 1) / 4)
        a.put(quad((p, -8.45, zp), (q, -8.45, zq), (q, CF - .02, zq), (p, CF - .02, zp)).box_uv(), "conc", hexk("#C4BEB0", r.normal(1, .03)), 0, occ=.4)
        a.put(quad((p, -8.45, 0), (q, -8.45, 0), (q, -8.45, zq), (p, -8.45, zp)).box_uv(), "conc", "#A9A598", 0)
        a.put(quad((q, CF - .02, 0), (p, CF - .02, 0), (p, CF - .02, zp), (q, CF - .02, zq)).box_uv(), "conc", "#A9A598", 0) if i > 1 else None
    for h in (.5, .88):
        a.tube([(2.55, -8.40, FL + h), (6.45, -8.40, SW + h)], .022, "#6E4A35", "metal", 7)
    for i in range(4):
        x = 2.55 + i * 1.3
        a.tube([(x, -8.40, lerp(FL, SW, i / 3) - .02), (x, -8.40, lerp(FL, SW, i / 3) + .88)], .024, "#6E4A35", "metal", 7)
    for i in range(3):                                                                               # 盲道：从广场到台阶
        for j in range(3):
            x, y = -.95 + i * .30, -9.42 + j * .18
            a.put(quad((x + .006, y + .004, SW + .006), (x + .294, y + .004, SW + .006), (x + .294, y + .176, SW + .006), (x + .006, y + .176, SW + .006)).box_uv(), "conc", hexk("#E3B23A", r.normal(1, .06)), 0, occ=.3)
    W = "#E9E8E0"
    ln_ = lambda p, q, w=.12, c=W: lined(a, p, q, w, yard, c)
    for i in range(4):                                                                               # 出租车位
        x = 13.4 + i * 5.2
        ln_((x, -14.3), (x, -12.0))
    ln_((13.4, -12.0), (29.0, -12.0)); ln_((13.4, -14.3), (29.0, -14.3), .12, "#DDB04A")
    for i in range(6):
        ln_((-2.6 + i * .8, -11.6), (-2.6 + i * .8, -9.9), .42)                                         # 门前斑马线
    for x, y, d in ((9.4, -12.9, 1), (20.4, -10.9, -1)):
        c, u, v = A3(x, y, LOTZ + .013), A3(d, 0, 0), A3(0, d, 0)
        a.put(K.Piece([c - u * 1.3 - v * .09, c + u * .4 - v * .09, c + u * .4 + v * .09, c - u * 1.3 + v * .09], [(0, 1, 2, 3)]).box_uv(), "asphalt", W, 0, occ=.2), a.put(K.Piece([c + u * .4 - v * .34, c + u * 1.4, c + u * .4 + v * .34], [(0, 1, 2)]).box_uv(), "asphalt", W, 0, occ=.2)
    for x0, x1, y0, y1_, c in ((-.2, 3.0, -13.9, -12.3, "#7E8083"),):
        a.put(quad((x0, y0, LOTZ + .008), (x1, y0, LOTZ + .008), (x1, y1_, LOTZ + .008), (x0, y1_, LOTZ + .008)).box_uv(), "asphalt", c, 0, occ=.2)
    for i in range(5):
        x, y = r.uniform(-6, 28), r.uniform(-13, -7)
        for _ in range(4):
            x2, y2 = x + r.uniform(.2, .6), y + r.normal(0, .3)
            lined(a, (x, y), (x2, y2), .022, yard, "#66686B", up=.007, step=3, wear=False)
            x, y = x2, y2
    # 花坛：右翼窗下一条、樱花脚下两圈
    for x0, x1, y0, y1_ in ((4.9, 10.2, -7.45, -6.75), (-10.9, -5.9, -7.45, -6.75)):
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1_)), ((x0, y0), (x0, y1_))):
            a.beam((*p, SW + .12), (*q, SW + .12), .12, .30, "#B4886A", "stone", .02, segs=max(1, int(math.dist(p, q) / .5)))
        a.put(quad((x0, y0, SW + .22), (x1, y0, SW + .22), (x1, y1_, SW + .22), (x0, y1_, SW + .22)).box_uv(), "conc", "#6E5A44", 0)
        n = int((x1 - x0) / .62)
        for i in range(n):
            T.bush(a, (x0 + (i + .5) * (x1 - x0) / n, (y0 + y1_) / 2, SW + .40), (.34, .26, .20), 34, S8.LEAF, .12, .012, ("#E9596A", "#F6D65C", "#F6F2E8", "#E9A5B4")[i % 4])
    for x, y in SAKURA:
        z = yard(x, y) if x > -9 else under(x, y)
        n = 14
        for i in range(n):
            t0, t1 = i * TAU / n + .02, (i + 1) * TAU / n - .02
            a.beam((x + 1.15 * cos(t0), y + 1.15 * sin(t0), z + .10), (x + 1.15 * cos(t1), y + 1.15 * sin(t1), z + .10), .16, .34, hexk("#B4AEA0", r.normal(1, .06)), "stone", .025)
        t = np.arange(14) * TAU / 14
        a.put(K.Piece([(x + 1.1 * cos(u), y + 1.1 * sin(u), z + .19) for u in t], [tuple(range(14))]).box_uv(), "conc", "#6E5A44", 0)
        for i in range(9):
            S8.tuft(a, x + r.uniform(.4, .95) * cos(i * .7), y + r.uniform(.4, .95) * sin(i * .7), z + .19, 6, .16)
    # 西边的小路：碎石，通到自行车棚
    grid(a, np.array([-24.4, -22, -19, -16, -14.0]), np.array([-8.7, -7.8, -6.9, -6.3]), lambda x, y: max(.03, under(x, y) + .04), "gravel", "#A79C8C", lambda x, y: 1 + .06 * np.sin(x * 1.9 + y))
    # 出租车牌、公交牌、灯
    for x, y, n_ in ((12.6, -12.9, "taxi"),):
        z = yard(x, y)
        a.put(K.lathe([(.17, 0), (.16, .05), (.035, .08), (.032, 2.35), (.001, 2.37)], 10).move(x, y, z), "metal", "#D9DDD8", 0, smooth=True)
        a.B(x - .42, x + .42, y - .05, y + .05, z + 2.0, z + 2.40, "#33393B", "metal", .012)
        for back in (False, True):
            front(a, SIGN, n_, x - .40, x + .40, z + 2.02, z + 2.38, y + (.053 if back else -.053), "ysignlit", back=back, occ=.1)
    for x, y in LAMPS:
        LAMPZ.append((x, y, SW if y > -9.6 else yard(x, y), 0))
    with a.at((-11.9, -8.9, SW)):                                                                       # 站前的说明牌：路线图
        for u in (-.9, .9):
            a.beam((u, 0, 0), (u, 0, 1.95), .10, .10, WOOD, "wood", .012, up=(0, 1, 0))
        a.b(-.98, .98, -.05, .05, .78, 1.72, DARK, "wood", "", 0, .5), a.beam((-1.15, 0, 1.98), (1.15, 0, 1.98), .34, .06, WOOD, "wood", .010)
        front(a, SIGN, "fare", -.94, .94, .84, 1.61, -.053, "ysign", occ=.2)
    ridgebench(a, -7.6, -8.7, SW, 1.8, pi)
    island(a), markings(a)


SAKURA = ((-12.4, -11.6), (13.6, -7.6))
LAMPZ = []
LAMPS = ((-4.4, -9.1), (4.2, -9.1), (31.3, -10.2), (12.4, -4.9))


def bikeshed(a):
    """自行车棚：木柱、单坡铁皮顶、后面挡板，停着八辆车。局部原点在棚地面正中，开口朝 −y。"""
    r = a.rng
    x0, x1, y0, y1 = -3.4, 3.4, -1.15, 1.2
    RL.tiles(a, x0 - .1, x1 + .1, y0 - .2, y1, .05, 1.13, .85, "#B9B4A8", "conc", .008, .04, "#8C877C")
    a.b(x0 - .1, x1 + .1, y0 - .2, y1, -.3, .04, "#A9A598", "conc", "t", 0)
    for x in np.linspace(x0, x1, 4):
        a.beam((x, y1 - .1, 0), (x, y1 - .1, 2.02), .11, .11, WOOD, "wood", .012, up=(0, 1, 0)), a.beam((x, y0 + .15, 0), (x, y0 + .15, 2.30), .11, .11, WOOD, "wood", .012, up=(0, 1, 0))
        a.beam((x, y1 + .05, 2.06), (x, y0 - .25, 2.42), .08, .11, WOOD, "wood", .010), a.beam((x, y0 + .15, 1.75), (x, y0 + .75, 2.18), .06, .08, WOOD, "wood", .008)
    for i in range(26):
        u = lerp(x0, x1, (i + .5) / 26)
        a.b(u - .12, u + .12, y1 - .05, y1 - .02, .25, 1.45 + r.normal(0, .01), hexk("#96715A", r.normal(1, .08)), "wood", "", .02, .5)
    up = unit(A3(0, 1, -.27))
    T.sheetroof(a, (x0 - .35, y0 - .42, 2.52), (1, 0, 0), up, x1 - x0 + .7, 2.55, "#7B5140", "corr", 7, 2)
    a.put(quad((x0 - .3, y1 + .60 - .55 + .02, 2.07), (x1 + .3, y1 + .07, 2.07), (x1 + .3, y0 - .38, 2.50), (x0 - .3, y0 - .38, 2.50)).box_uv(), "wood", "#A9805C", 0)
    a.B(x0 + .1, x0 + .9, y1 - .02, y1 + .0, 1.55, 1.95, "#F1EFE6", "paint", .004)


# ============================================================================ 装配
def piece(coll, name, seed, *fns, occ=.8):
    return KB.piece(coll, name, seed, *fns, occ=occ)


def indoors(a, fn):
    with inside(a):
        fn(a)


def props(coll):
    s1 = lambda b: (lambda a: b(a) and None)
    for k in range(3):                                                                                 # 棚里七辆车，三种，朝向各歪一点
        at_ = [(-18.6 - 2.85 + i * .95, -4.95, LOTZ + .05, (.05, -.04, .03, -.06, .02, .05, -.03)[i]) for i in range(7) if i % 3 == k]
        scatter(coll, "Bike%d" % k, lambda a, k=k: S8.bike(a, 0, 0, 0, ("#B5432F", "#5F8F8C", "#E3B85C")[k], (.06, -.05, .07)[k], k != 1, "#B08E64" if k == 2 else None, True), at_, seed=1720 + k)
    scatter(coll, "Bay", bay, [(x, 0, 0, 0) for x in POSTX], occ=.7)
    scatter(coll, "Mast", mast, [(x, 0, 0, 0) for x in MASTS], occ=.4)
    scatter(coll, "Bench", benchmesh, BENCH)
    scatter(coll, "Chime", chime, [(-14.6 + i * 1.45, 8.62, RAFT(8.62) - .02, .4 * i) for i in range(3)] + [(-5.6 + i * 1.6, 8.62, RAFT(8.62) - .02, .7 * i) for i in range(3)] + [(8.0, 8.62, RAFT(8.62) - .02, .2), (9.3, 8.62, RAFT(8.62) - .02, 1.1)], occ=0)
    for k in range(3):
        for inn, L in ((0, POTS), (1, POTS_IN)):
            P = [q[:4] for q in L if q[4] == k]
            if P:
                scatter(coll, "Pot%s%d" % ("In" if inn else "", k), lambda a, k=k, inn=inn: indoors(a, lambda a: S8.pot(a, 0, 0, 0, **POTK[k])) if inn else S8.pot(a, 0, 0, 0, **POTK[k]), P, seed=1730 + k)
    if BENCH_IN:
        scatter(coll, "BenchIn", lambda a: indoors(a, lambda a: benchmesh(a, cushion=True)), BENCH_IN, occ=.45)
    if BERTH:
        for k in range(3):
            scatter(coll, "Berth%d" % k, lambda a, k=k: indoors(a, lambda a: berth(a, k)), BERTH[k::3], occ=.5, seed=1740 + k)
    scatter(coll, "BikeShed", bikeshed, [(-18.6, -5.2, LOTZ, 0)])
    scatter(coll, "Semaphore", semaphore, [(-21.6, 3.3, 0, pi / 2)])
    scatter(coll, "PostBox", s1(S8.PostBox), [(-5.6, -8.3, .16, 0)])
    scatter(coll, "Vending", s1(S8.Vending), [(-12.6, -6.95, .16, 0)])
    scatter(coll, "Manhole", s1(S8.Manhole), [(1.8, -12.2, LOTZ + .003, .3), (24.6, -10.6, LOTZ + .003, 1.4), (12.2, -12.9, LOTZ + .003, 2.1)])
    scatter(coll, "BusStop", s1(S8.BusStop), [(9.7, -8.45, .16, 0)])
    scatter(coll, "Taxi", taxi, [(x, y, yard(x, y) + .012, pi / 2) for x, y in CABS], occ=.5)
    if LAMPZ:
        scatter(coll, "LampPost", lambda a: RL.lamp_post(a, 0, 0, 0), LAMPZ, occ=.4)
    if BERTH:                                                                                          # 客车两头一样的东西各做一份：转向架、车端
        X_, Y_, L = CAR[0] - .02, CAR[1], CAR[2]
        scatter(coll, "Bogie", lambda a: (RL.bogie(a, 0.0), underkit(a)), [(X_ + e * (L - 2.75), Y_, RL.RAIL, 0) for e in (-1, 1)], occ=.6)
        scatter(coll, "CarEnd", lambda a: (RL.coupler(a, .05, .42), carend(a)), [(X_ + e * L, Y_, RL.RAIL, 0 if e > 0 else pi) for e in (-1, 1)], occ=.5)
    scatter(coll, "Bollard", bollard, [(x, -14.62, LOTZ, 0) for x in BOLL])
    for k in range(2):
        scatter(coll, "Shrub%d" % k, KB.shrub(k), [(ISL[0] + u, ISL[1] + v, LOTZ + .10, u * 2) for i, (u, v) in enumerate(((-1.95, .05), (.25, .30), (1.75, -.1), (.35, -.38))) if i % 2 == k], seed=1760 + k)
    scatter(coll, "Grate", s1(S8.GutterGrate), [(-8.4 + i, -9.95, yard(-8.4 + i, -9.95) + .004, 0) for i in range(5)] + [(4.4 + i, -9.78, LOTZ + .003, 0) for i in range(8)])
    scatter(coll, "Notice", s1(S8.NoticeBoard), [(24.6, -4.7, LOTZ, 0)])


PIECES = dict(plat=lambda c: piece(c, "Platform", 1701, platform, occ=.7), canopy=lambda c: piece(c, "Canopy", 1702, canopy, occ=.7), nook=lambda c: piece(c, "Nook", 1703, nook, furniture, occ=.6), masts=lambda c: piece(c, "Masts", 1704, masts, occ=.4),
              outer=lambda c: piece(c, "Station", 1705, outer, occ=.9), hall=lambda c: piece(c, "Hall", 1706, hall, occ=.5), passage=lambda c: piece(c, "Passage", 1707, passage, occ=.6), car=lambda c: piece(c, "Sleeper", 1708, carpark_, occ=.8),
              terrace=lambda c: piece(c, "Terrace", 1709, terrace, occ=.6), yard=lambda c: piece(c, "Yard", 1710, forecourt, occ=.6), props=props)


def solids(coll):
    b = KB.Solids(coll, "Shimoyoshida")
    c, f, pole = b.box, b.flat, b.pole
    # 站台
    c(PX0, PX1, PB, EDGE - .02, -.4, PZ - .02)
    for x in POSTX:
        for y in POSTY:
            c(x - .13, x + .13, y - .13, y + .13, PZ, 4.1)
    for x in MASTS:
        pole(x, 5.20, 7.3, .17)
    c(PX0, CXX[0] - .3, PB + .04, PB + .18, PZ, PZ + 1.0); c(CXX[1] + .2, PX1, PB + .04, PB + .18, PZ, PZ + 1.0); c(PX1 - .12, PX1, PB, EDGE - .3, PZ, PZ + 1.0)
    c(-31.9, PX0, PB + .92, PB + 1.06, 0, 1.6); c(-31.9, PX0, EDGE - .27, EDGE - .13, 0, 1.6)
    c(-16.0, -11.5, 5.30, 5.42, PZ, PZ + 1.7); c(-16.1, -14.3, 5.75, 6.4, PZ, PZ + 1.0); c(-14.0, -11.6, 5.70, 6.75, PZ, PZ + .75)
    for x in (-9.3, -5.0, 3.6, 9.2, -22.6, 18.6):
        c(x - .95, x + .95, 5.45, 6.0, PZ, PZ + .85)
    for x in (-25.2, 14.4, 27.4):
        c(x - 1.1, x + 1.1, 5.20, 5.36, PZ, PZ + 2.1)
    for x in (-5.5, 8.0):
        c(x - .68, x + .68, 5.24, 5.36, PZ, PZ + 1.75)
    for x in (-2.88, 11.3):
        c(x - .2, x + .75, 5.48, 5.85, PZ, PZ + .86)
    c(6.94, 7.96, 5.46, 5.78, PZ, PZ + .75)
    pole(30.2, 7.85, PZ + 2.6, .05, PZ)
    # 过道：木栅、扶手、柱
    c(-9.0, -3.5, PB, PB + .2, FL, PZ + .95); c(-9.0, -8.86, BB, PB, 0, FL + 1.4); c(9.72, 9.86, BB, 3.55, 0, FL + 1.4); c(9.68, 9.80, 3.5, PB + .1, PZ, PZ + .95)
    c(2.0, 8.0, 3.56, 3.64, FL, PZ + .92); c(8.0, 9.8, 3.52, 3.64, FL, PZ + .92); c(2.0, 7.2, 4.82, 4.90, FL, PZ + .80); c(1.38, 1.98, 4.75, PB, FL, PZ + .9); c(-3.5, -3.38, 3.8, 4.8, FL, PZ + .9)
    for x in (-8.6, -6.2, 8.9):
        pole(x, 4.32, 3.4, .08, FL)
    c(-8.5, -6.7, 2.25, 2.9, FL, FL + .8)
    # 站房墙
    zw, zc = 4.6, 6.7
    c(BXL, CL, BF, BB, 0, zw)                                                                          # 左翼：办公室，整块
    c(CL - .02, CL + .20, CF, BB, 0, zc); c(CL, CL + DOORW[0], CF, CF + .24, 0, zc); c(CL + DOORW[0] + DOORW[1], CR, CF, CF + .24, 0, zc); c(CL + 2.98, CL + 6.02, CF, CF + .24, FL + 2.5, zc)
    c(CL, GATE[0], BB - .24, BB, 0, zc); c(GATE[1], BXR, BB - .24, BB, 0, zw); c(GATE[0], GATE[1], BB - .24, BB, FL + 2.55, zc)
    c(CR, BXR, BF, BF + .24, 0, zw); c(BXR - .22, BXR, BF, BB, 0, zw); c(CR - .05, CR + .2, CF, BF + .26, 0, zc); c(CR - .06, CR + .2, BF, BB, 3.02, zc)
    c(CL, CR, CF, CF + .3, zc - .2, 7.45); c(CL, CR, CF, BB, ZC + .1, 6.35); c(CR, BXR, BF, BB, ZW + .05, 3.9); c(1.55 + CL, 7.45 + CL, CF - 2.05, CF, 3.05, 3.42)
    for y in (BF + .12, -2.2, BB - .12):
        pole(CR + .08, y, 3.1, .12, FL)
    for u in (1.78, 7.22):
        pole(CL + u, CF - 1.78, 3.1, .13, FL)
    # 屋里
    c(CL + .2, CL + .68, CF + .2 + 2.5, CF + .2 + 3.25, FL, 2.1); c(CL + .2, CL + .64, CF + .2 + 3.3, CF + .2 + 6.5, FL + .9, 1.45); c(-.78, -.22, BB - .97, BB - .11, FL, FL + 1.08)
    for x in (-2.05, 1.05):
        c(x - .11, x + .11, BB - .73, BB - .38, FL, FL + 1.03)
    c(-1.95, .95, -3.25, -2.15, FL, FL + .74)
    for x, y in ((CL + .62, -5.35), (CL + .62, .95), (3.15, -5.2), (3.15, -.2)):
        c(x - .32, x + .32, y - .95, y + .95, FL, FL + .85)
    c(5.04, 9.96, .04, .74, FL, FL + 1.05); c(7.0, 7.9, 1.7, BB, FL + 1.2, FL + 2.1)
    for x in (5.6, 6.7, 7.8, 8.9):
        pole(x, -.33, FL + .68, .15, FL)
    for x in (6.0, 8.8):
        c(x - .36, x + .36, -5.26, -4.54, FL, FL + .75)
        for w in (.1, pi + .2):
            c(x - .72 * sin(w) - .22, x - .72 * sin(w) + .22, -4.9 - .72 * cos(w) - .22, -4.9 - .72 * cos(w) + .22, FL, FL + .78)
    c(BXR - .46, BXR - .2, -3.55, -2.65, FL, FL + 1.75)
    for x, y in ((3.45, -3.35), (CL + .55, -3.55), (10.0, -6.05), (CL + .55, -6.35), (3.62, 1.66)):
        pole(x, y, FL + .9, .20, FL)
    c(1.62, 3.34, 1.50, 2.0, FL, FL + 2.2); c(-3.30, -2.60, 1.48, 1.92, FL, FL + .85); c(1.16, 1.60, -6.74, -6.42, FL, FL + .8); c(2.50, 2.82, -4.28, -3.62, FL, FL + .55); c(BXR - .54, BXR - .2, -2.30, -1.06, FL, FL + 1.95); c(4.42, 5.02, -1.26, -.64, FL, FL + .95)
    # 站前
    c(2.5, 6.5, -8.44, -8.36, 0, 1.2); c(4.85, 10.25, -7.5, BF, 0, .55); c(-10.95, -5.85, -7.5, BF, 0, .55); c(-5.85, -5.35, -8.55, -8.05, 0, 1.5); c(-13.2, -11.4, -7.35, -6.55, 0, 2.05)
    for x, y in SAKURA:
        z = yard(x, y) if x > -9 else under(x, y)
        c(x - 1.0, x + 1.0, y - 1.0, y + 1.0, z - .3, z + .28); pole(x, y, z + 3, .22, z)
    for x, y in LAMPS:
        pole(x, y, 4.1, .11)
    pole(12.6, -12.9, 2.4, .06); c(-12.95, -10.85, -8.98, -8.82, 0, 2.1)
    c(-8.5, -6.7, -9.0, -8.4, .16, 1.0); c(8.25, 11.15, -7.95, -7.70, 0, 2.6); c(8.25, 8.40, -9.1, -7.7, 0, 2.6); c(11.0, 11.15, -9.1, -7.7, 0, 2.6); c(8.5, 10.9, -8.4, -7.9, 0, .72)
    c(ISL[0] - ISL[2] + .1, ISL[0] + ISL[2] - .1, ISL[1] - ISL[3] + .08, ISL[1] + ISL[3] - .08, -.2, LOTZ + .62); c(ISL[0] - 1.4, ISL[0] + .3, ISL[1] - .32, ISL[1] + .3, 0, 1.05); pole(ISL[0] + 1.05, ISL[1], 3.9, .09)
    for x, y in CABS:
        c(x - 1.95, x + 1.95, y - .84, y + .84, 0, 1.52)
    for x in BOLL:
        pole(x, -14.62, .72, .13)
    c(-22.1, -15.1, -4.15, -3.95, 0, 1.6); c(-21.8, -15.3, -5.4, -4.4, 0, 1.0)
    for x in np.linspace(-3.4, 3.4, 4) - 18.6:
        pole(x, -6.25, 2.3, .06)
    pole(-21.6, 3.3, 6.6, .14); c(-21.95, -21.25, 2.95, 3.65, -.2, .14); c(23.6, 25.6, -4.95, -4.45, 0, 2.0)
    # 寝台客车、露台
    x, y, L = CAR
    c(x - L - .3, x + L + .3, y - 1.5, y + 1.5, 0, 4.4); c(11.6, 31.8, .05, 4.65, -.4, .10)
    x0, x1, y0, y1, z = DECKB
    c(x0, x1, y0, y1, -.3, z - .02); c(19.5, 24.0, y0 - .70, y0 - .34, -.1, .177); c(19.5, 24.0, y0 - .36, y0, -.1, .313)
    for q in ((x0, 19.5, y0, y0 + .1), (24.0, x1, y0, y0 + .1), (x1 - .1, x1, y0, y1), (x0, x0 + .1, y0, y1), (x0, x1, y1 - .1, y1)):
        c(*q, z, z + .96)
    for q in (15.2, 18.0, 26.2):
        c(q - .75, q + .75, -2.05, -1.35, z, z + .73); c(q - .72, q + .72, -2.56, -2.28, z, z + .42); c(q - .72, q + .72, -1.12, -.84, z, z + .42)
    c(27.95, 30.25, -.68, -.48, z, z + 1.9); c(13.5, 14.5, y0 - .62, y0 - .5, 0, 1.45)
    # 能站的面
    f(PX0, PX1, PB, EDGE, PZ); b.walk([(-31.9, PB + .9, zramp(-31.9)), (PX0, PB + .9, PZ), (PX0, EDGE - .1, PZ), (-31.9, EDGE - .1, zramp(-31.9))])
    f(-9.0, 9.8, BB - .05, 3.9, FL); f(-9.0, -3.5, 3.9, PB, FL); f(1.5, 2.0, 3.9, PB, FL); f(-3.5, 1.5, 3.9, 4.25, .6167); f(-3.5, 1.5, 4.25, 4.6, .7833); f(-3.5, 1.5, 4.6, PB + .02, PZ)
    b.walk([(2.0, 3.52, FL), (8.0, 3.52, PZ), (8.0, PB + .02, PZ), (2.0, PB + .02, FL)]); f(8.0, 9.8, 3.52, PB + .02, PZ)
    f(CL, CR, CF, BB, FL); f(CR, BXR, BF, BB, FL)
    f(-14.0, 11.6, -9.6, BF, .16); f(-3.5, 2.5, -8.86, -8.45, .305); f(-3.5, 2.5, -8.5, CF + .05, FL); b.walk([(2.5, -8.45, FL), (6.5, -8.45, .164), (6.5, CF, .164), (2.5, CF, FL)])
    b.ground(np.r_[-9.5, np.arange(-6, 32, 4.0), 31.9], np.array([-14.95, -14, -13, -12, -11, -9.6]), yard); f(11.6, 31.9, -9.6, .05, LOTZ)
    b.ground(np.array([-24.4, -22, -19, -16, -14.0]), np.array([-8.7, -7.8, -6.3]), lambda x, y: max(.03, under(x, y) + .04)); f(-22.1, -15.1, -6.55, -4.0, LOTZ + .05)
    f(x0, x1, y0, y1, z)
    b.walk([(CXX[0] - .1, 4.1, 4.36), (CXX[1] + .1, 4.1, 4.36), (CXX[1] + .1, 9.2, 3.88), (CXX[0] - .1, 9.2, 3.88)])                                                          # 棚顶、屋顶：鸟落脚
    for a0, a1 in ((BXL, CL), (CR, BXR)):
        b.walk([(a0, BF + .2, 4.40), (a1, BF + .2, 4.40), (a1, BB + .55, 3.90), (a0, BB + .55, 3.90)])
    f(x - L, x + L, y - .9, y + .9, 4.28)
    # 标记
    k = lambda name, p, yaw=0.0, **kw: T.mark(coll, name, p, yaw, **kw)
    seats = [(x_, 5.70, PZ, pi) for x_ in (-9.3, -5.0, 3.6, 9.2, -22.6, 18.6)] + [(CL + .62, -5.35, FL, pi / 2), (3.15, -5.2, FL, -pi / 2), (3.15, -.2, FL, -pi / 2), (CL + .62, .95, FL, pi / 2), (-7.6, -8.65, .16, pi), (-7.6, 2.67, FL, pi)] + [(q, -2.42, z, pi) for q in (15.2, 18.0, 26.2)]
    for i, (x_, y_, z_, w) in enumerate(seats):
        k("seat_Shimo_%d" % i, (x_, y_, z_ + .45), w, n=2, high=.45)
    # 灯标记把周围的颜色乘亮乘暖：屋里的东西自己亮着，大厅、咖啡角各留一盏照人；门廊那盏收小，别把灯箱站名冲黄
    for i, (p, h) in enumerate([((x_, 7.76, 2.75), 4.8) for x_ in POSTX] + [((-.5, -3.2, 2.5), 5.5), ((7.4, -2.2, 2.3), 4.8), ((-3.0, 3.3, 2.7), 4), ((5.0, 3.3, 2.7), 4), ((-.5, -9.7, 2.2), 4.8), ((9.7, -9.0, 2.2), 4), ((17.5, -1.7, 2.9), 7), ((26.0, -1.7, 2.9), 7)] + [((x_, y_, 3.3), 7) for x_, y_ in LAMPS]):
        k("lantern_Shimo_%d" % i, p, reach=float(h))
    for i, (x_, y_, w) in enumerate(((-9.9, BF - .3, 0), (-6.5, BF - .3, 0), (6.0, BF - .3, 0), (9.0, BF - .3, 0), (16.5, .7, 0), (26.0, .7, 0))):
        k("window_Shimo_%d" % i, (x_, y_, 2.2), w, reach=5.0)
    for i, (x_, y_, z_, w) in enumerate(((-11.0, 7.0, PZ, pi), (-3.6, 7.0, PZ, pi / 2 + .3), (10.2, 6.7, PZ, pi), (-8.6, 7.9, PZ, pi / 2 + .5), (-.45, 1.0, FL, 0.0), (-3.3, -1.4, FL, -pi / 2), (7.2, 1.15, FL, 0.0), (7.25, -.95, FL, pi), (22.0, -2.8, z, 0.0), (28.9, -1.6, z, pi), (-1.8, -10.0, LOTZ, .2), (12.9, -10.4, LOTZ, pi / 2))):
        k("folk_Shimo_%d" % i, (x_, y_, z_), w)
    for i, (x_, y_) in enumerate(SAKURA):
        k("tree_%d" % i, (x_, y_, (yard(x_, y_) if x_ > -9 else under(x_, y_)) + .15), kind="sakura", h=6.0)
    k("door_Shimo_0", (CL + 4.5, CF, FL)), k("door_Shimo_1", (-.5, BB, FL), pi)


def shimoyoshida(coll):
    for n, fn in PIECES.items():
        if not KB.PART or n in KB.PART:
            fn(coll)
    if not KB.PART or "solids" in KB.PART:
        solids(coll)
    for n, z in (("Station", 3.0), ("Canopy", 3.4), ("Sleeper", 2.6)):
        if n in bpy.data.objects:
            bpy.data.objects[n]["roof"] = z


def shimoyoshida_far(coll):
    """远景：站房、站台、棚、寝台客车、架线柱的体块。"""
    a = T.Asm("Shimoyoshida_far", 1790)
    b = lambda x0, x1, y0, y1, z0, z1, col, skip="b", mat="far": a.put(box(x0, x1, y0, y1, z0, z1, skip), mat, col, 0)
    q = lambda P, col, mat="far": a.put(K.Piece(P, [tuple(range(len(P)))]), mat, col, 0)
    xs, ys = np.array([-9.5, -8, -4, 0, 8, 20, 31.9]), np.array([-14.95, -13, -11, -9.6])
    a.put(K.Piece([(x, y, yard(x, y)) for y in ys for x in xs], [(j * 7 + i, j * 7 + i + 1, j * 7 + 8 + i, j * 7 + 7 + i) for j in range(3) for i in range(6)]), "far", "#828384", 0)
    q([(11.6, -9.6, LOTZ), (31.9, -9.6, LOTZ), (31.9, .05, LOTZ), (11.6, .05, LOTZ)], "#828384"); b(-14, 11.6, -9.6, BF, -.2, .16, "#B39A7F")
    b(PX0, PX1, PB, EDGE, -.3, PZ, "#B2AEA3"); q([(-31.9, 5.8, .1), (PX0, 5.8, PZ), (PX0, 9.4, PZ), (-31.9, 9.4, .1)], "#B2AEA3"); q([(PX0, 8.4, PZ + .02), (PX1, 8.4, PZ + .02), (PX1, 8.7, PZ + .02), (PX0, 8.7, PZ + .02)], "#D9A93A")
    b(BXL, CL, BF, BB, -.2, 3.85, WALL, "bt"); b(CR, BXR, BF, BB, -.2, 3.85, WALL, "bt"); b(CL, CR, CF, BB, -.2, 6.3, WALL, "bt"); b(-9, 9.8, BB, PB, -.2, FL, "#B2A894")
    for x0, x1 in ((BXL, CL), (CR, BXR)):
        b(x0, x1, BF - .04, BF + .12, 3.8, 4.6, TRIM); q([(x0, BF + .1, 4.35), (x1, BF + .1, 4.35), (x1, BB + .55, 3.86), (x0, BB + .55, 3.86)], "#8A5E4C"); b(x0, x1, BF - .05, BF, -.2, 1.15, "#8F8578", "bk")
        for i in range(3):
            u = lerp(x0, x1, (i + .5) / 3)
            q([(u - .55, BF - .03, 1.35), (u + .55, BF - .03, 1.35), (u + .55, BF - .03, 3.05), (u - .55, BF - .03, 3.05)], "#E9C98A", "farlit")
    b(CL + 2.0, CR - 2.0, CF - .08, CF + .12, 6.2, 7.45, WALL); b(CL, CR, CF - .08, CF + .12, 6.2, 6.8, TRIM)
    for s, x in ((-1, CL - .3), (1, CR + .3)):
        P = [(x, CF + .2, 6.28), (x, BB, 6.28), (-.5, BB, 7.65 - .1), (-.5, CF + .2, 7.55)]
        q(P if s > 0 else P[::-1], "#8A5E4C")
    q([(CR, BB, 6.3), (CL, BB, 6.3), (-.5, BB, 7.5)], WALL)
    for u in (1.35, 3.825, 6.30):
        q([(CL + u, CF - .03, 3.95), (CL + u + 1.35, CF - .03, 3.95), (CL + u + 1.35, CF - .03, 5.7), (CL + u, CF - .03, 5.7)], "#E9C98A", "farlit")
    q([(CL + 3, CF - .03, FL), (CL + 6, CF - .03, FL), (CL + 6, CF - .03, 3.05), (CL + 3, CF - .03, 3.05)], "#E9C98A", "farlit"); b(CL + 1.55, CR - 1.55, CF - 2.05, CF, 3.1, 3.9, "#5E4030"); q([(CL + 2.35, CF - 2.08, 3.15), (CL + 6.65, CF - 2.08, 3.15), (CL + 6.65, CF - 2.08, 3.85), (CL + 2.35, CF - 2.08, 3.85)], "#A98A6A", "farlit")
    for x in (CL + 1.78, CL + 7.22):
        b(x - .09, x + .09, CF - 1.87, CF - 1.69, 0, 3.1, WOOD, "bt")
    x0, x1 = CXX
    q([(x0, 9.2, 3.86), (x1, 9.2, 3.86), (x1, 4.1, 4.32), (x0, 4.1, 4.32)][::-1], "#7B5140"); q([(x0, 9.2, 3.70), (x0, 4.1, 4.15), (x1, 4.1, 4.15), (x1, 9.2, 3.70)], "#A97A54"); b(x0, x1, 9.18, 9.22, 3.5, 3.92, "#5E4030"); b(x0, x1, 4.08, 4.12, 4.1, 4.36, "#5E4030")
    for x in POSTX:
        for y in POSTY:
            b(x - .1, x + .1, y - .1, y + .1, PZ, 4.0, WOOD, "bt")
    b(-16, -11.5, 5.3, 5.4, PZ, PZ + 1.7, "#96715A")
    x, y, L = CAR
    RL.track_far(a, x - 10, x + 10, y, ties=False)
    b(x - L, x + L, y - 1.45, y + 1.45, 1.27, 3.30, BLUE, "bt")
    P = [(p, z + .25) for p, z in ROOFP]
    prof = [(-p, z) for p, z in P] + [(p, z) for p, z in P[::-1][1:]]
    for (p0, z0), (p1, z1) in zip(prof[:-1], prof[1:]):
        q([(x - L, y + p0, z0), (x + L, y + p0, z0), (x + L, y + p1, z1), (x - L, y + p1, z1)], "#8A9296")
    for e in (-1, 1):
        Q = [(x + e * L, y + p, z) for p, z in [(-1.45, 1.27), (1.45, 1.27)] + prof[::-1]]
        q(Q if e > 0 else Q[::-1], BLUE)
        yy = y + e * 1.47
        V = [(x - 8.2, yy, 2.12), (x + 8.2, yy, 2.12), (x + 8.2, yy, 3.02), (x - 8.2, yy, 3.02)]
        q(V if e < 0 else V[::-1], "#B9CFD0", "farlit")
        V = [(x - L, yy, 1.75), (x + L, yy, 1.75), (x + L, yy, 1.86), (x - L, yy, 1.86)]
        q(V if e < 0 else V[::-1], "#F1F0E8")
    b(x - 8.5, x + 8.5, y - 1.2, y + 1.2, .5, 1.27, "#3A4043", "bt")
    x0, x1, y0, y1, z = DECKB
    b(x0, x1, y0, y1, 0, z, "#A17A57"); None
    for x in MASTS:
        b(x - .14, x + .14, 5.06, 5.34, 0, 7.3, "#BDB9AE"); b(x - .03, x + .03, 5.2, TRK, 6.5, 6.6, "#8E9698", "")
    b(-22.3, -14.9, -6.8, -3.9, 2.2, 2.35, "#7B5140", ""); b(-22.1, -15.1, -4.1, -3.95, 0, 2.2, "#96715A", "bt")
    a.done(coll, (0, 0, 0), None, occ=None)


# ============================================================================ 机位和入口
CLASSIC = ((12.6, 7.9, 2.60), (33.0, 14.1, 3.55))                                # 棚东头的露天段：铁轨、架线柱、富士山，前面没有房子挡
VIEWS = [("classic", *CLASSIC, 28, (1200, 900)), ("eave", (-18.6, 8.25, 2.60), (0.0, 14.0, 3.35), 28, (1200, 900)), ("canopy", (-9.6, 8.3, 2.6), (4, 6.4, 2.6), 22, (1300, 850)), ("nook", (-13.4, 9.3, 2.5), (-13.8, 5.0, 1.9), 22, (1300, 850)), ("west", (-29.5, 4.0, 2.1), (-14.0, 7.6, 2.6), 26, (1300, 850)),
         ("front", (-3.6, -21.0, 2.2), (-1.2, -6, 3.3), 26, (1400, 900)), ("eye", (4.8, -11.4, 1.7), (-2.2, -6.6, 2.4), 24, (1300, 850)), ("hall", (-.5, -6.7, 2.05), (-.5, 2, 2.7), 18, (1300, 900)), ("hall_l", (2.9, -.9, 2.05), (-5, -2.9, 2.1), 20, (1300, 850)), ("cafe", (-1.6, -4.6, 2.05), (9.0, -.6, 1.7), 21, (1300, 850)),
         ("ceil", (-.5, -5.6, 1.9), (-.5, -.6, 5.6), 18, (1200, 850)), ("gate", (-.6, 5.9, 2.4), (-.5, -2, 1.6), 20, (1200, 850)), ("pass", (-8.2, 3.3, 2.05), (6, 3.6, 1.5), 22, (1300, 850)), ("train", (12.2, -6.4, 1.9), (22, 1.5, 2.0), 24, (1400, 850)), ("deck", (16.6, -3.1, 2.1), (27, .3, 1.9), 22, (1300, 850)), ("car", (11.0, -.6, 2.0), (14.0, 2.4, 2.4), 24, (1100, 850)),
         ("plaza", (6.5, -14.0, 1.7), (22, -6.5, 1.2), 24, (1400, 850)), ("taxi", (15.6, -11.0, 1.7), (22, -13.4, .9), 28, (1200, 850)), ("bus", (13.6, -12.6, 1.65), (8.6, -8.0, 1.3), 24, (1200, 850)), ("board", (-27.4, 2.2, 1.9), (-24.0, 5.2, 2.2), 28, (1200, 850)), ("plats", (10.0, 8.4, 2.45), (15.6, 5.2, 1.7), 24, (1300, 850)), ("berth", (17.8, -.2, 2.1), (18.6, 2.6, 2.5), 26, (1200, 850)), ("bogie", (13.2, -.1, 1.0), (15.0, 1.6, .7), 24, (1200, 850)), ("bar", (6.6, -1.7, 2.0), (6.8, 1.2, 1.75), 20, (1300, 850)), ("shed", (-13.4, -10.4, 1.8), (-19, -5, 1.2), 26, (1200, 800)), ("top", (-20, -38, 26), (0, -1, 0), 30, (1500, 950)), ("back", (-22, 26, 15), (-2, 3, 1.5), 28, (1500, 900)), ("roof", (24, 20, 14), (2, 0, 2), 28, (1500, 900)), ("along", (29.6, 8.7, 2.6), (0, 7.4, 2.4), 26, (1200, 850))]
PACKS = dict(shimoyoshida=(shimoyoshida, VIEWS), shimoyoshida_far=(shimoyoshida_far, [q for q in VIEWS if q[0] in ("front", "top", "back")]))

if __name__ == "__main__":
    KB.run(PACKS, "MAT_M16_Shi_", dict(ysign=SIGN), more=more)
