"""《风过青湾》M16 河口湖駅前的蓝白便利店：konbini（附 konbini_far）。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m16_konbini.py -- konbini konbini_far
调试：M16_SHOT=<目录> 顺手出检查图；M16_VIEWS=a,b 只出这几张；M16_PART=store,lot 只建几块（不导出）；M16_DRY=1 不写资产包；M16_OUT=<目录> 资产包先写到这里；M16_NIGHT=1 检查图改成夜里；
      M16_MAP=<fuji 地图目录> 检查图里摆上真地形、真富士山、附近的路和房子；M4_REPAINT=<贴图名> 重画某张贴图。

经典机位：站在 −Y 边马路对面朝 +Y，一层平顶店横在画面中间，灯带招牌贯通店面，富士山从屋顶后面正中升起。
店名 AONAMI、荞麦面馆「麓」都是虚构的；海报、价牌、货物包装全是自己画的。店里是真的能走的空间：门洞净宽 2.1 m，货架间过道 1.3 m。
做法和小件借 m8_shop（印刷品图集、贩卖机、电话亭、旗、店招）、m13_rail（铺地、路缘、栅栏）、m13_shrines（同样的缓冲并成一份）；新画的只有招牌、货物两张图集。
m16_shimoyoshida.py 借这里的图集类、夜里自己亮的材质、检查图的背景，改动时两边一起看。

尺寸来历
  查到的：ローソン河口湖駅前店在船津 3495-2，离河口湖駅步行五分钟以内（funliday.com、news.allabout.co.jp/articles/o/57122）；建筑尺寸、车位数没有查到公开数字。
  按照片估的：店面 20.0 × 11.8 m、灯带下沿 3.0 m、上沿 3.92 m、压顶 4.20 m，车位 2.5 × 5 m；以照片里的人（1.65 m）和面包车为尺，误差约一成。
  推测的：店里的布置、屋顶设备、店后的窄巷、面馆的大小。
场地：停车场前沿顺着地形往马路下降（最低 −0.55 m），店后地面往上抬（+0.3 m），FRONT / BACK 两张表是压平以后地图上量出来的地面高，换了地图要重量。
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
S8, RL = _boot.load("m8_shop"), _boot.load("m13_rail")
R, T, K, X, PG = S8.R, S8.T, S8.K, S8.X, S8.PG

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
SHOT = os.environ.get("M16_SHOT", "")
if os.environ.get("M16_OUT"):                                                    # 先导到别处看过再换进 assets
    X.OUT = os.environ["M16_OUT"]
MAP = os.environ.get("M16_MAP", "")
NIGHT = bool(os.environ.get("M16_NIGHT"))
PART = [q for q in os.environ.get("M16_PART", "").split(",") if q]
hexk, lerp = S8.hexk, S8.lerp
fill, lay, at, ln, dot, write, shades = R.fill, R.lay, R.at, R.ln, R.dot, R.write, R.shades

# ============================================================================ 笔画字：先收齐别处写过的，再补店里要用的
T.GLYPH.update({k: v for k, v in RL.T.GLYPH.items() if k not in T.GLYPH})
_HI, _DAKU = [[(.06, .84), (.06, .16), (.36, .16), (.36, .84), (.06, .84)], [(.06, .50), (.36, .50)]], [[(.76, .97), (.82, .86)], [(.90, 1.0), (.96, .89)]]
T.GLYPH.update({
    "か": [[(.10, .66), (.62, .70), (.56, .20), (.42, .08)], [(.38, .94), (.30, .50), (.10, .10)], [(.74, .78), (.94, .48)]], "ら": [[(.40, .94), (.60, .86)], [(.26, .72), (.24, .34)], [(.24, .36), (.52, .54), (.78, .42), (.74, .18), (.36, .04)]],
    "あ": [[(.14, .78), (.84, .80)], [(.42, .96), (.40, .50), (.46, .14)], [(.66, .64), (.50, .26), (.24, .08), (.12, .26), (.34, .50), (.68, .50), (.88, .32), (.78, .10), (.60, .02)]],
    "お": [[(.10, .72), (.62, .74)], [(.36, .96), (.36, .10), (.20, .08), (.14, .24), (.40, .44), (.72, .42), (.84, .22), (.66, .06)], [(.76, .84), (.92, .66)]],
    "で": [[(.12, .84), (.86, .86), (.48, .60), (.36, .30), (.52, .08), (.76, .06)], [(.68, .56), (.76, .42)], [(.82, .62), (.90, .48)]], "げ": [[(.18, .92), (.12, .50), (.18, .08)], [(.38, .66), (.90, .66)], [(.68, .92), (.68, .40), (.60, .16), (.44, .04)]] + _DAKU,
    "コ": [[(.16, .82), (.80, .82), (.80, .12), (.12, .12)]], "ー": [[(.08, .50), (.92, .50)]], "ヒ": [[(.22, .92), (.22, .14), (.34, .08), (.86, .10)], [(.22, .52), (.80, .64)]],
    "た": [[(.08, .76), (.62, .78)], [(.36, .96), (.28, .50), (.08, .08)], [(.54, .54), (.88, .54)], [(.52, .26), (.60, .10), (.92, .08)]], "だ": [[(.08, .76), (.56, .78)], [(.36, .96), (.28, .50), (.08, .08)], [(.54, .54), (.88, .54)], [(.52, .26), (.60, .10), (.92, .08)]] + _DAKU,
    "こ": [[(.22, .82), (.76, .82)], [(.20, .34), (.28, .12), (.82, .10)]], "ば": [[(.16, .92), (.10, .50), (.16, .08)], [(.36, .66), (.86, .66)], [(.62, .92), (.62, .18), (.46, .06), (.34, .16), (.50, .26), (.86, .08)]] + _DAKU,
    "ま": [[(.16, .82), (.84, .84)], [(.18, .60), (.82, .62)], [(.52, .98), (.52, .16), (.34, .06), (.20, .16), (.36, .28), (.84, .08)]],
    "て": [[(.10, .82), (.88, .84), (.52, .62), (.38, .32), (.52, .08), (.78, .06)]], "に": [[(.18, .92), (.12, .50), (.18, .08)], [(.42, .74), (.84, .74)], [(.40, .28), (.48, .12), (.90, .12)]], "り": [[(.24, .90), (.20, .46)], [(.70, .94), (.72, .44), (.44, .06)]],
    "ぎ": [[(.14, .76), (.80, .80)], [(.12, .54), (.84, .58)], [(.42, .96), (.72, .40)], [(.20, .28), (.36, .08), (.72, .08)]] + _DAKU,
    "し": [[(.34, .92), (.32, .28), (.48, .06), (.82, .24)]], "も": [[(.42, .96), (.40, .24), (.56, .06), (.78, .20), (.76, .40)], [(.16, .70), (.72, .72)], [(.14, .46), (.70, .48)]], "よ": [[(.52, .96), (.52, .14), (.32, .06), (.18, .16), (.34, .28), (.84, .08)], [(.52, .68), (.84, .72)]],
    "時": _HI + [[(.50, .84), (.92, .84)], [(.71, .98), (.71, .64)], [(.44, .64), (.97, .64)], [(.44, .42), (.97, .42)], [(.80, .54), (.80, .06), (.68, .10)], [(.54, .30), (.62, .18)]],
    "間": [[(.10, .94), (.10, .04)], [(.10, .94), (.42, .94), (.42, .62), (.10, .62)], [(.10, .78), (.42, .78)], [(.90, .94), (.90, .06), (.80, .10)], [(.58, .62), (.58, .94), (.90, .94)], [(.58, .62), (.90, .62)], [(.58, .78), (.90, .78)],
          [(.34, .48), (.34, .10), (.66, .10), (.66, .48), (.34, .48)], [(.34, .29), (.66, .29)]],
    "前": [[(.28, .96), (.36, .82)], [(.72, .96), (.62, .82)], [(.06, .78), (.94, .78)], [(.16, .62), (.16, .06)], [(.16, .62), (.46, .62), (.46, .06), (.38, .10)], [(.16, .44), (.46, .44)], [(.16, .26), (.46, .26)], [(.64, .62), (.64, .22)], [(.86, .66), (.86, .06), (.74, .10)]],
    "高": [[(.50, .98), (.50, .86)], [(.08, .84), (.92, .84)], [(.30, .74), (.30, .58), (.70, .58), (.70, .74), (.30, .74)], [(.12, .06), (.12, .48), (.88, .48), (.88, .08), (.78, .10)], [(.34, .34), (.34, .14), (.66, .14), (.66, .34), (.34, .34)]],
    "吉": [[(.10, .84), (.90, .84)], [(.50, .98), (.50, .58)], [(.22, .58), (.78, .58)], [(.24, .40), (.24, .06), (.76, .06), (.76, .40), (.24, .40)]], "田": [[(.14, .88), (.14, .08), (.86, .08), (.86, .88), (.14, .88)], [(.50, .88), (.50, .08)], [(.14, .48), (.86, .48)]],
    "下": [[(.06, .88), (.94, .88)], [(.50, .88), (.50, .04)], [(.54, .62), (.76, .44)]], "新": [[(.24, .98), (.24, .86)], [(.06, .84), (.44, .84)], [(.14, .80), (.18, .66)], [(.36, .80), (.31, .66)], [(.04, .62), (.46, .62)], [(.06, .42), (.44, .42)], [(.25, .62), (.25, .04)], [(.22, .38), (.06, .16)], [(.28, .38), (.42, .22)],
                                                                                                              [(.90, .96), (.58, .84)], [(.58, .84), (.58, .40), (.48, .06)], [(.58, .58), (.97, .58)], [(.80, .58), (.80, .04)]],
    "M": [[(.10, .05), (.10, .95), (.46, .40), (.82, .95), (.82, .05)]], "E": [[(.72, .95), (.18, .95), (.18, .05), (.74, .05)], [(.18, .52), (.64, .52)]], "P": [[(.18, .05), (.18, .95), (.60, .92), (.76, .72), (.60, .50), (.18, .48)]], "L": [[(.20, .95), (.20, .05), (.76, .05)]],
    "R": [[(.18, .05), (.18, .95), (.60, .92), (.76, .72), (.60, .50), (.18, .48)], [(.46, .48), (.78, .05)]], "Y": [[(.10, .95), (.46, .50), (.82, .95)], [(.46, .50), (.46, .05)]], "D": [[(.18, .05), (.18, .95), (.52, .90), (.76, .62), (.74, .34), (.50, .08), (.18, .05)]],
    "m": [[(.10, .06), (.10, .60)], [(.10, .48), (.28, .62), (.46, .48), (.46, .06)], [(.46, .48), (.64, .62), (.82, .48), (.82, .06)]], ".": [[(.34, .06), (.44, .06)]], "%": [[(.80, .94), (.20, .06)], [(.24, .90), (.14, .78), (.24, .66), (.34, .78), (.24, .90)], [(.76, .34), (.66, .22), (.76, .10), (.86, .22), (.76, .34)]],
})


# ============================================================================ 图集：每格一小张画布单独画，拼成一张，格与格不串色
class Sheet:
    def __init__(self, name, page):
        self.name, self.page, self.cells, self.at = name, page if isinstance(page, tuple) else (page, page), {}, {}

    def cell(self, n, w, h, base="#F3EBDA"):
        def deco(fn):
            self.cells[n] = (w, h, base, fn)
            return fn
        return deco

    def pack(self):
        """天际线排格：高的先放，每格落在当下最低、最靠左的位置。"""
        W, H = self.page
        sky = np.zeros(W, int)
        for n, (w, h, *_r) in sorted(self.cells.items(), key=lambda q: (-q[1][1], -q[1][0], q[0])):
            tops = [int(sky[x:x + w].max()) for x in range(0, W - w + 1, 8)]
            i = int(np.argmin(tops))
            self.at[n] = (i * 8, tops[i], w, h)
            sky[i * 8:i * 8 + w] = tops[i] + h
        if sky.max() > H:
            raise ValueError("图集 %s 放不下：需要 %d" % (self.name, sky.max()))
        return self

    def tex(self):
        def paint():
            W, H = self.page
            pages = [np.ones((H, W, 4), np.float32) for _ in range(2)]
            pages[1][..., :3] = .5
            for i, (n, (x, y, w, h)) in enumerate(self.at.items()):
                base, fn = self.cells[n][2:]
                for pg, a in zip(pages, R.painted("M16_" + n, (w, h), (w / h, 1.0), base, False, 2600 + i, lambda p: fn(p, np.random.default_rng(300 + i), w / h))):
                    pg[y:y + h, x:x + w] = a
            return R.store(self.name, pages)
        return K.tex(self.name, paint)

    def uv(self, n, st, m=1.5):
        x, y, w, h = self.at[n]
        st = np.clip(np.asarray(st, float), 0, 1)
        return np.stack([(x + m + st[..., 0] * (w - 2 * m)) / self.page[0], (y + m + st[..., 1] * (h - 2 * m)) / self.page[1]], -1)


SIGN = Sheet("TEX_M16_konbini_Sign", 1024)
GOODS = Sheet("TEX_M16_konbini_Goods", 1024)
BLUE, WHT, REDC = "#1F56A8", "#F4F6F4", "#C8382E"


def wave(p, x, y, s, col, n=3):
    """店标：三道往右推的浪。"""
    for k in range(n):
        for i in range(3):
            at(p, [(x + (i - 1) * s * .30 + k * s * .05, y + (k - 1) * s * .24)], s * .34, s * .115, col, (.42, -.30, .42)[i], "leaf", da=0, flip=False)


@SIGN.cell("logo", 768, 144, WHT)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F6F8F6", "#F1F4F3"], n=5)
    write(p, r, "AONAMI", 1.30, .20, .62, BLUE, gap=1.02, w=.20)
    dot(p, .78, .50, .74, BLUE); wave(p, .78, .50, .60, "#F6F8F6")


@SIGN.cell("band", 384, 96, BLUE)
def _(p, r, W):
    fill(p, 0, 0, W, 1, [BLUE, "#1C4F9E", "#245EB2"], n=4)
    lay(p, r, 0, 0, W, 1, 40, (.2, .6), (.03, .10), ["#2C68BC", "#1A4A94"], brush="dry")


@SIGN.cell("tower", 144, 288, WHT)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F6F8F6", "#F1F4F3"], n=10); fill(p, .03, .40, W - .03, .97, [BLUE, "#1C4F9E", "#245EB2"], n=8)
    dot(p, W / 2, .70, .36, "#F6F8F6"); wave(p, W / 2, .70, .30, BLUE)
    write(p, r, "24", .10, .16, .17, BLUE, gap=.95, w=.17); write(p, r, "時間", .055, .045, .085, BLUE, gap=1.05); ln(p, .03, .375, W - .03, .375, .02, "#E9B64A")


@SIGN.cell("round", 224, 224, REDC)
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#C8382E", "#BF332A", "#D0433A"], n=9)
    fill(p, 0, .30, 1, .70, ["#F7F1E2", "#F2EBD8"], n=4); write(p, r, "そば麓", .115, .385, .235, "#A92B24", gap=1.08, w=.15)
    write(p, r, "うどん", .31, .76, .12, "#F7F1E2", gap=1.05); write(p, r, "11→21", .28, .12, .115, "#F7F1E2", gap=.86, w=.14)


@SIGN.cell("soba", 360, 120, "#F5EFDF")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F7F2E4", "#F2ECDB"], n=5); write(p, r, "そば", .30, .32, .56, "#2E2824", gap=1.02, w=.16); write(p, r, "麓", 1.78, .30, .62, "#2E2824", w=.13)
    fill(p, 0, 0, W, .20, ["#B8382E", "#AE332A"], n=2); write(p, r, "11.00→21.30", .72, .045, .115, "#F7F1E2", gap=1.1, w=.14); dot(p, 2.66, .60, .32, "#B8382E"); write(p, r, "食", 2.555, .50, .20, "#F7F1E2")


@SIGN.cell("door", 640, 80, REDC)
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#C8382E", "#D0433A", "#BF332A"], n=3); fill(p, 0, 0, 2.05, 1, ["#3F9A6A", "#48A574"], n=3)
    write(p, r, "本日", .30, .17, .66, "#F7F1E2", gap=1.12, w=.14); write(p, r, "あげたて", 2.35, .17, .66, "#FCE9A8", gap=1.06, w=.15)
    write(p, r, "150円", 5.55, .20, .60, "#F7F1E2", gap=.95, w=.16)


def _flag(name, cols, ink, text, art):
    @SIGN.cell(name, 104, 264, cols[0])
    def _(p, r, W):
        fill(p, 0, 0, W, 1, cols, n=9); R.weave(p, r, W, 200, K.srgb(cols[0]) * 1.10, K.srgb(cols[0]) * .88)
        h = min(.20, .68 / len(text) / 1.06)
        write(p, r, text, (W - h) / 2, .93 - h, h, ink, gap=1.06, vert=True, w=.15); art(p, r, W)


def _cup(p, r, W, col="#F6F1E2"):
    for k in range(6):
        at(p, [(W / 2, .055 + k * .022)], .13 + .010 * k, .026, col, 0, da=0)
    at(p, [(W / 2, .175)], .19, .022, "#6B4630", 0, da=0)
    for dx in (-.03, .03):
        at(p, [(W / 2 + dx, .225)], .07, .014, "#F6F1E2", pi / 2 + .2, "leaf")


def _pot(p, r, W):
    fill(p, W / 2 - .13, .04, W / 2 + .13, .13, ["#8C4A36"], n=2, over=1.0)
    for x, c in ((-.08, "#E9C98A"), (0, "#F6F1E2"), (.08, "#9A6A48")):
        dot(p, W / 2 + x, .15, .075, c)


def _chick(p, r, W):
    for x, y in ((-.07, .08), (.07, .09), (0, .15)):
        dot(p, W / 2 + x, y, .12, "#C98A4A", .85); dot(p, W / 2 + x - .015, y + .015, .055, "#E3B06A", .8)


_flag("f_oden", ["#D9A33E", "#D39B36", "#E0AC4A"], "#7E2C20", "おでん", _pot)
_flag("f_chicken", ["#C8382E", "#BF332A", "#D0433A"], "#FCE9A8", "からあげ", _chick)
_flag("f_coffee", ["#5B3A2C", "#533427", "#644232"], "#F6EEDC", "コーヒー", _cup)


def _poster(name, cols, head, hc, art, foot="100円", fc="#C8382E"):
    @SIGN.cell(name, 128, 176, cols[0])
    def _(p, r, W):
        fill(p, 0, 0, W, 1, cols, n=8); fill(p, 0, .80, W, 1, [hc], n=2, over=1.02); h = min(.13, .62 / len(head))
        write(p, r, head, (W - h * 1.08 * len(head)) / 2, .835, h, "#F9F5E8", gap=1.08, w=.15); art(p, r, W)
        fill(p, 0, 0, W, .15, ["#F9F5E8"], n=2, over=1.02); write(p, r, foot, .13, .022, .105, fc, gap=.98, w=.16)


def _rice(p, r, W):
    for x, y in ((.24, .36), (.50, .44), (.42, .28)):
        for k in range(5):
            at(p, [(x, y - .08 + k * .035)], .22 - .036 * k, .045, "#F9F6EC", 0, da=0)
        fill(p, x - .05, y - .10, x + .05, y - .01, ["#2F3A34"], n=2, over=1.0)


def _ice(p, r, W):
    for x, c in ((.20, "#E98AA0"), (.37, "#F6E7B0"), (.54, "#8FC4DA")):
        ln(p, x, .24, x, .38, .022, "#D9B98A"); at(p, [(x, .52)], .28, .115, c, pi / 2, da=0); ln(p, x - .02, .44, x - .02, .60, .022, "#FBF7EC", "leaf")


def _bowl(p, r, W):
    S8.bowl_(p, r, W / 2, .50, .46, "#B24A36", "#E3C48A", "#F9F5E8"); dot(p, W / 2 - .06, .53, .10, "#F6F2E6"); dot(p, W / 2 + .07, .52, .09, "#7E9C5A")


def _bigcup(p, r, W):
    for k in range(9):
        at(p, [(W / 2, .24 + k * .035)], .22 + .012 * k, .042, "#F6F1E2" if k not in (3, 4, 5) else BLUE, 0, da=0)
    at(p, [(W / 2, .575)], .36, .05, "#5B3A2C", 0, da=0)


def _cake(p, r, W):
    fill(p, .12, .26, W - .12, .40, ["#F3E2B8", "#EED9A6"], n=2, over=1.0); fill(p, .12, .40, W - .12, .47, ["#C8505A"], n=1, over=1.0); fill(p, .12, .47, W - .12, .56, ["#FBF7EC"], n=1, over=1.0)
    for x in (.22, .37, .52):
        dot(p, x, .61, .10, "#D8433E")


def _mount(p, r, W):
    R.fuji(p, r, W / 2, .20, .78, .46, "#4C6E9A", "#F9F6EC"); dot(p, .56, .68, .10, "#E9694A")


_poster("p_rice", ["#7FB56A", "#77AD62", "#89BE74"], "おにぎり", "#2F6F4E", _rice, "120円")
_poster("p_ice", ["#9FD0E0", "#94C8DA", "#ABD8E6"], "アイス", "#2F6F9C", _ice)
_poster("p_udon", ["#E9C98A", "#E3C07C", "#EFD29A"], "うどん", "#A8362C", _bowl, "350円")
_poster("p_coffee", ["#D9B98A", "#D2B07E", "#E0C296"], "コーヒー", "#5B3A2C", _bigcup)
_poster("p_cake", ["#F3C9CE", "#EFC0C6", "#F6D3D6"], "本日", "#B8505E", _cake, "250円")
_poster("p_fuji", ["#F3C078", "#EFB668", "#F6CB8A"], "富士山", "#3E5F8C", _mount, "祭 7月", "#3E5F8C")


@SIGN.cell("tile", 128, 256, "#EDEFEB")
def _(p, r, W):
    """柱子上的白瓷砖：5 × 10 块，砖面深浅不一，最后压上灰缝。"""
    for j in range(10):
        fill(p, 0, j * .1, W, j * .1 + .1, ["#EFF1ED", "#EAEDE8"], n=1, dens=.3)
        for i in range(5):
            if r.random() < .55:
                at(p, [(i * .1 + .05, j * .1 + .05)], .094, .094, ("#F6F7F4", "#E0E5E1", "#F1F0E8", "#E8ECEC")[int(r.integers(4))], 0, da=0)
            at(p, [(i * .1 + .035, j * .1 + .075)], .045, .014, "#FBFCFA", 0, "leaf")
    for j in range(11):
        ln(p, 0, j * .1, W, j * .1, .010, "#B4B8B1")
    for i in range(6):
        ln(p, i * .1, 0, i * .1, 1, .010, "#B4B8B1")


@SIGN.cell("notice", 160, 112, "#F6F1E2")
def _(p, r, W):
    """路边那块“请勿横穿马路”的牌子：没有字，全是图和几道横线。"""
    fill(p, 0, 0, W, 1, ["#F7F3E6", "#F2EDDC"], n=6); fill(p, 0, .82, W, 1, ["#C8382E"], n=2, over=1.02)
    R.ring(p, .36, .46, .20, .27, "#C8382E"); ln(p, .20, .30, .52, .62, .055, "#C8382E")
    dot(p, .36, .60, .085, "#33393D"); ln(p, .36, .55, .36, .40, .055, "#33393D"); ln(p, .36, .41, .28, .28, .035, "#33393D"); ln(p, .36, .41, .44, .28, .035, "#33393D")
    for k in range(5):
        at(p, [(1.0 - .03 * (k % 2), .70 - k * .115)], .56 - .07 * (k % 2), .040, "#4A4F55", 0, "line")


@SIGN.cell("park", 96, 96, "#2F62A8")
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#2F62A8", "#2B5B9E", "#356AB1"], n=5); write(p, r, "P", .22, .14, .74, "#F6F8F6", w=.20)


@SIGN.cell("high", 96, 96, "#F6F8F6")
def _(p, r, W):
    fill(p, 0, 0, 1, 1, ["#F6F8F6", "#F1F3F1"], n=5); R.ring(p, .5, .5, .36, .47, "#C8382E"); write(p, r, "3.0m", .155, .40, .20, BLUE, gap=.86, w=.16)


@SIGN.cell("road", 256, 80, "#2B5FA6")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#2B5FA6", "#27589C", "#3067B0"], n=3); write(p, r, "河口湖駅前", .26, .42, .46, "#F6F8F6", gap=1.14, w=.13); write(p, r, "KAWAGUCHIKO STA.", .30, .12, .19, "#F6F8F6", gap=.86, w=.16)


@SIGN.cell("bins", 384, 64, "#E4E6E0")
def _(p, r, W):
    """垃圾箱上的分类画：纸杯、空瓶、空罐、报纸。"""
    for i, c in enumerate(("#5F9A5C", "#3F7FB0", "#C8503E", "#D9A33E")):
        x = i * 1.5; fill(p, x + .03, .05, x + 1.47, .95, [c, K.srgb(c) * 1.06], n=3, over=1.0)
        if i == 0:
            at(p, [(x + .75, .50)], .56, .40, "#F6F1E2", pi / 2, da=0)
        elif i == 1:
            at(p, [(x + .75, .42)], .50, .28, "#F6F1E2", pi / 2, da=0); at(p, [(x + .75, .76)], .22, .12, "#F6F1E2", pi / 2, da=0)
        elif i == 2:
            at(p, [(x + .75, .50)], .62, .34, "#F6F1E2", pi / 2, da=0); at(p, [(x + .75, .50)], .32, .16, c, 0, da=0)
        else:
            fill(p, x + .42, .22, x + 1.08, .78, ["#F6F1E2"], n=2, over=1.0)
            for k in range(3):
                at(p, [(x + .75, .36 + k * .14)], .50, .05, "#6B6F72", 0, "line")


@SIGN.cell("rail", 512, 32, "#F3F4EF")
def _(p, r, W):
    """货架前沿的价签条。"""
    fill(p, 0, 0, W, 1, ["#E9ECE6", "#E2E6E0"], n=1)
    for i in range(26):
        x = .32 + i * .61 + r.uniform(-.05, .05); fill(p, x - .20, .14, x + .20, .86, ["#FBFAF4" if i % 4 else "#F6D65C"], n=1, over=1.0, dens=0); at(p, [(x + .04, .44)], .24, .20, "#C8382E" if i % 4 == 0 else "#4A4F55", 0, da=0); at(p, [(x - .02, .72)], .26, .08, "#8A8F92", 0, da=0)


@SIGN.cell("smoke", 224, 112, "#E9ECE8")
def _(p, r, W):
    """收银台后面那面烟柜：一格一包，纯色块。"""
    fill(p, 0, 0, W, 1, ["#C9CEC9"], n=4)
    for j in range(6):
        for i in range(20):
            c = ("#C8382E", "#F3F4EF", "#2F62A8", "#3F8A66", "#D9B45C", "#6B7276", "#F3F4EF", "#8C3A44")[int(r.integers(8))]; x, y = i * .1 + .05, j * .166 + .09
            at(p, [(x, y)], .115, .078, c, pi / 2, da=0); at(p, [(x, y + .015)], .055, .022, "#F6F1E2" if c != "#F3F4EF" else "#C8382E", 0, da=0)


@SIGN.cell("panel", 160, 128, "#D9DCD8")
def _(p, r, W):
    """屏幕和按键：取款机、复印机、咖啡机共用。"""
    fill(p, 0, 0, W, 1, ["#D9DCD8", "#D2D6D2"], n=5); fill(p, .10, .40, .84, .92, ["#3F7FB0", "#4A8ABA"], n=4, over=1.0); fill(p, .16, .74, .78, .85, ["#F6F8F6"], n=1, over=1.0)
    for k in range(4):
        at(p, [(.26 + k * .15, .58)], .10, .10, ("#F6D65C", "#F6F8F6", "#8FCB9B", "#E98A7A")[k], 0, da=0)
    for k in range(9):
        at(p, [(.96 + (k % 3) * .10, .80 - (k // 3) * .14)], .075, .085, "#F6F8F6", 0, da=0)
    fill(p, .16, .12, .80, .22, ["#33393D"], n=1, over=1.0); at(p, [(1.06, .20)], .24, .07, "#33393D", 0, da=0)


@SIGN.cell("oden", 192, 96, "#8C4A36")
def _(p, r, W):
    """关东煮的锅面：格子里的萝卜、鸡蛋、竹轮、海带。"""
    fill(p, 0, 0, W, 1, ["#B98A52", "#C2945A", "#AE7F49"], n=5)
    for i in range(6):
        for j in range(2):
            x, y = .17 + i * .333, .27 + j * .46
            for q in range(3):
                u, v = x + r.uniform(-.08, .08), y + r.uniform(-.10, .10)
                [lambda: dot(p, u, v, .17, "#F3E6C4"), lambda: dot(p, u, v, .15, "#C9945A", .7), lambda: at(p, [(u, v)], .20, .085, "#E3C08A", r.uniform(-1, 1)), lambda: at(p, [(u, v)], .17, .09, "#4A5A3E", r.uniform(-1, 1)), lambda: fill(p, u - .06, v - .06, u + .06, v + .06, ["#D9CDB4"], n=1, over=1.0)][(i + j * 2 + q) % 5]()
    for i in range(1, 6):
        ln(p, i * .333, 0, i * .333, 1, .025, "#C9CECC")
    ln(p, 0, .5, W, .5, .035, "#C9CECC")


@SIGN.cell("mat", 208, 96, "#4E5A66")
def _(p, r, W):
    """门里的吸尘地垫：灰蓝绒面、深边，中间一枚店标。"""
    fill(p, 0, 0, W, 1, ["#56626E", "#505C68", "#5C6874"], n=7); lay(p, r, .06, .10, W - .06, .90, 90, (.02, .06), (.02, .05), ["#667280", "#4A5561"], brush="dab")
    for x0, y0, x1, y1 in ((0, .04, W, .04), (0, .96, W, .96), (.04, 0, .04, 1), (W - .04, 0, W - .04, 1)):
        ln(p, x0, y0, x1, y1, .08, "#323B45")
    dot(p, W / 2, .5, .62, "#C9D3DC"); wave(p, W / 2, .5, .48, "#3E5F8C")


@SIGN.cell("foot", 96, 96, "#F6D65C")
def _(p, r, W):
    """排队的脚印贴。"""
    fill(p, 0, 0, 1, 1, ["#F3D052", "#EFCB48"], n=5); R.ring(p, .5, .5, .42, .49, "#C8382E")
    for x in (.36, .64):
        at(p, [(x, .56)], .34, .15, "#33393D", pi / 2, "leaf", da=0); dot(p, x, .30, .13, "#33393D")


@SIGN.cell("exit", 128, 56, "#3F9A6A")
def _(p, r, W):
    """安全出口：绿底，跑着的小人、门、箭头，没有字。"""
    fill(p, 0, 0, W, 1, ["#3F9A6A", "#48A574"], n=3); fill(p, .95, .12, 1.40, .88, ["#F6F8F6"], n=2, over=1.0)
    dot(p, 1.13, .76, .15, "#2F7F54"); ln(p, 1.12, .66, 1.08, .44, .12, "#2F7F54"); ln(p, 1.08, .46, .98, .22, .08, "#2F7F54"); ln(p, 1.08, .44, 1.26, .30, .08, "#2F7F54"); ln(p, 1.10, .62, 1.28, .54, .06, "#2F7F54")
    write(p, r, "←", .24, .22, .56, "#F6F8F6", w=.16); write(p, r, "→", 1.58, .22, .56, "#F6F8F6", w=.16)


def _board(n, head, price, art, c):
    @SIGN.cell(n, 160, 88, "#F7F2E4")
    def _(p, r, W):
        """柜台上方的灯片菜单：一张画、一个名字、一个价。"""
        fill(p, 0, 0, W, 1, ["#F8F4E8", "#F3EEDF"], n=5); fill(p, 0, .84, W, 1, [c], n=1, over=1.02); art(p, r); h = min(.20, .86 / len(head)); write(p, r, head, .88, .52, h, "#4A2E24", gap=1.04, w=.15); write(p, r, price, .90, .16, .22, "#C8382E", gap=.90, w=.16)


def _nuggets(p, r):
    for x, y in ((.25, .30), (.45, .34), (.62, .28), (.34, .50), (.54, .52)):
        dot(p, x, y, .26, "#B9743A", .8); dot(p, x - .02, y + .03, .13, "#E3AC62", .8)


def _bun(p, r):
    dot(p, .44, .42, .56, "#F6F1E4", .8); dot(p, .44, .52, .10, "#E3D7BE"); [ln(p, .44, .56, .44 + .20 * cos(t), .46 + .16 * sin(t), .02, "#DCD0B6", "leaf") for t in (-.4, .5, 1.5, 2.6, 3.5)]


def _cup2(p, r):
    for k in range(8):
        at(p, [(.42, .16 + k * .07)], .30 + .02 * k, .085, "#F6F1E2" if k not in (3, 4) else BLUE, 0, da=0)
    at(p, [(.42, .72)], .50, .08, "#5B3A2C", 0, da=0)


_board("b_chicken", "からあげ", "150円", _nuggets, "#C8382E")
_board("b_bun", "肉まん", "130円", _bun, "#D9A33E")
_board("b_coffee", "コーヒー", "100円", _cup2, "#5B3A2C")


@SIGN.cell("card", 96, 40, "#F6D65C")
def _(p, r, W):
    fill(p, 0, 0, W, 1, ["#F6D65C", "#F1CF50"], n=2); write(p, r, "98円", .30, .18, .62, "#C8382E", gap=.95, w=.18)


@SIGN.cell("coins", 64, 64, "#DDE6E4")
def _(p, r, W):
    """募捐箱里的硬币和红心。"""
    fill(p, 0, 0, 1, 1, ["#DDE6E4", "#D3DEDC"], n=4)
    for _ in range(26):
        dot(p, r.uniform(.08, .92), r.uniform(.05, .42), .13, ("#C9A24C", "#B9BDB8", "#B9774A")[int(r.integers(3))], .6)
    dot(p, .42, .72, .18, "#D9433E"); dot(p, .58, .72, .18, "#D9433E"); at(p, [(.5, .62)], .20, .20, "#D9433E", pi / 4, da=0)


# ---------------------------------------------------------------------------- 货物：一格一种包装，八行八列
PAL = ("#C8382E", "#E3A93C", "#3F7FB0", "#4F9A5C", "#7A4A8C", "#E98A4A", "#F3EDDA", "#2F4A6E", "#D9607A", "#8FC4DA", "#6B4630", "#9CC06A")


def _pkg(row, i):
    c, d = PAL[(i * 5 + row * 3) % 12], PAL[(i * 7 + row * 5 + 4) % 12]
    d = "#F3EDDA" if d == c else d

    @GOODS.cell("g%d%d" % (row, i), 128, 128, c)
    def _(p, r, W):
        fill(p, 0, 0, 1, 1, [c, K.srgb(c) * 1.06, K.srgb(c) * .95], n=6)
        cream = "#F9F5E8" if c != "#F3EDDA" else "#C8382E"
        if row == 0:                                                             # 薯片袋：上下封口、大圆、斜着的牌子
            for y in (.03, .97):
                ln(p, 0, y, 1, y, .07, K.srgb(c) * .74)
            dot(p, .5, .40, .56, d); at(p, [(.5, .74)], .78, .20, cream, .12 * (-1) ** i, da=0)
            for k in range(4):
                dot(p, .34 + .11 * k, .34 + .10 * (k % 2), .17, ("#E9C064", "#DDAA48")[k % 2], .7)
        elif row == 1:                                                           # 杯面：盖子、碗、一圈花边
            fill(p, 0, .86, 1, 1, ["#F3EFE4"], n=1, over=1.0); fill(p, 0, 0, 1, .10, [K.srgb(c) * .7], n=1, over=1.0); at(p, [(.5, .62)], .86, .26, cream, 0, da=0); at(p, [(.5, .62)], .60, .10, d if d != "#F3EDDA" else "#C8382E", 0, da=0)
            S8.bowl_(p, r, .5, .34, .42, "#F3EFE4", "#E3B45C")
        elif row == 2:                                                           # 巧克力、饼干盒：横带加三块
            fill(p, 0, .30, 1, .62, [d, K.srgb(d) * .95], n=2, over=1.0); at(p, [(.5, .80)], .70, .13, cream, 0, da=0)
            for k in range(3):
                at(p, [(.24 + .26 * k, .44)], .20, .19, "#6B4630" if d != "#6B4630" else "#E9C98A", 0, da=0); at(p, [(.24 + .26 * k, .49)], .13, .04, "#A9785A", 0, da=0)
        elif row == 3:                                                           # 面包、饭团：透明袋里的吃食
            fill(p, 0, 0, 1, 1, ["#EFE9DA", "#E9E2D0"], n=4)
            (dot(p, .5, .42, .74, "#D9A05A", .72), dot(p, .46, .48, .42, "#EBC084", .5)) if i % 2 else [at(p, [(.5, .18 + k * .085)], .80 - .13 * k, .11, "#F9F6EC" if k > 2 else "#2F3A34", 0, da=0) for k in range(6)]
            fill(p, .10, .76, .90, .93, [c], n=2, over=1.0); at(p, [(.5, .845)], .50, .06, cream, 0, da=0)
        elif row == 4:                                                           # 瓶子：盖、颈、瓶身、标
            fill(p, 0, .88, 1, 1, [("#F6F8F6", "#3F7FB0", "#C8382E", "#4F9A5C")[i % 4]], n=1, over=1.0); b = ("#C9DDE2", "#8A5A34", "#6E9A56", "#E9A54A", "#D9E6EA", "#5B3A2C", "#C9B45C", "#E9D9DC")[i]; fill(p, 0, 0, 1, .88, [b, K.srgb(b) * 1.05], n=5, over=1.0)
            fill(p, 0, .26, 1, .60, [c], n=2, over=1.0); at(p, [(.5, .44)], .60, .12, cream, 0, da=0); at(p, [(.5, .33)], .34, .05, d, 0, da=0); at(p, [(.22, .44)], .74, .05, K.srgb(b) * 1.18, pi / 2, "leaf", da=0)
        elif row == 5:                                                           # 日用品：素底、一条色、几行小字
            fill(p, 0, 0, 1, 1, ["#F3F3EC", "#EDEEE6"], n=4); fill(p, 0, .62, 1, .92, [c], n=2, over=1.0); at(p, [(.5, .77)], .62, .10, cream, 0, da=0); dot(p, .30, .34, .30, d)
            for k in range(3):
                at(p, [(.70, .46 - k * .13)], .36, .045, "#7A8084", 0, "line")
        elif row == 6:                                                           # 杂志封面：刊名、人影、侧边标题
            fill(p, 0, .80, 1, 1, [d], n=2, over=1.0); at(p, [(.48, .90)], .78, .11, "#F9F5E8" if d != "#F3EDDA" else "#C8382E", 0, da=0); at(p, [(.55, .28)], .56, .42, K.srgb(d) * .82, pi / 2, da=0); dot(p, .55, .62, .24, "#EFCBA6"); at(p, [(.55, .69)], .26, .10, "#4A3428", 0, "leaf")
            for k in range(3):
                at(p, [(.17, .62 - .15 * k)], .25, .05, "#F9F5E8", 0, da=0)
        else:                                                                    # 便当、甜点、冰柜里的盒子
            fill(p, 0, 0, 1, 1, ["#3A3634", "#433E3A"], n=4)
            if i % 4 == 0:
                fill(p, .06, .08, .56, .92, ["#F6F2E6", "#F1ECDC"], n=3, over=1.0); dot(p, .30, .60, .13, "#C8382E")
            elif i % 4 == 1:                                                     # 面
                fill(p, .06, .08, .94, .92, ["#E3B96A", "#D9AE5E"], n=9, over=1.0); [dot(p, .25 + .25 * k, .55 - .12 * (k % 2), .22, ("#C8503E", "#7E9C5A", "#F3E6C4")[k], .8) for k in range(3)]
            elif i % 4 == 2:                                                     # 沙拉
                [dot(p, r.uniform(.15, .85), r.uniform(.15, .85), .24, ("#8FB85A", "#7DA84E", "#A9CB70")[k % 3], .7) for k in range(14)]; [dot(p, x, y, .15, "#D8433E") for x, y in ((.3, .65), (.7, .4), (.55, .75))]
            else:                                                                # 甜点
                fill(p, .06, .08, .94, .92, ["#F3DDE0", "#EFD3D7"], n=4, over=1.0); [dot(p, .28 + .22 * k, .5, .20, ("#6B4630", "#FBF7EC", "#D8433E")[k]) for k in range(3)]
            for x, y, q in ((.76, .74, "#C98A4A"), (.70, .46, "#7E9C5A"), (.84, .40, "#E9A54A"), (.76, .20, "#D9607A")) if i % 4 == 0 else ():
                dot(p, x, y, .24, q, .8)
            fill(p, .0, .0, 1, .10, [c], n=1, over=1.0)


for _r in range(8):
    for _i in range(8):
        _pkg(_r, _i)
SIGN.pack(), GOODS.pack()


# ============================================================================ 材质
M = None
# 页面夜里的灯是“把底下的颜色乘亮乘暖”（light.js 的 wbLampLit），再给没灯的地方蒙一层月光蓝（wbMoonlit）。本来就亮着的东西被它再乘六倍就成了一片黄白，
# 所以店里、灯箱、窗户先把这两步倒着算一遍：wbHold(想要的颜色, 世界坐标) 过完页面的灯和月光，正好还是想要的颜色；人和没灯的东西照常吃灯光
HOLD = ("vec3 wbHold(vec3 T, vec3 p) { vec3 A = vec3(1.46, .94, .38), B = vec3(.50, .92, 1.75), la = vec3(.30, .59, .11), lb = vec3(.2126, .7152, .0722), m = wbLampOn > .5 ? wbLampMul(p) : vec3(1.0), q = T; "
        "float s = clamp((m.r - 1.0) / 3.2, 0.0, 1.0) * wbNight, g = wbNight * wbNight * .66 * (1.0 - min(s * 2.4, 1.0)), a = min(s * 1.5, .46), h = 1.15 * s; "
        "for (int i = 0; i < 5; i++) { float k = g * (1.0 - smoothstep(.12, .34, q.r - q.b)), l = dot(T, lb) / (1.0 - k * .1093); q = q * .5 + .5 * max((T - k * l * B) / (1.0 - k), 0.0); } "
        "float n = dot(q, la) / (1.0 - a + a * dot(A, la)); q = max((q - a * n * A) / (1.0 - a), 0.0); float l = dot(q, la), y = l > .52 ? l * (1.0 - .52 * h) / max(1.0 - h * l, .12) : l; return q * (y / max(l, 1e-4)) / m; }")
SHAPE = "(.86 + .14 * N.z) * (1.0 - .62 * occ)"                                  # 灯在头顶：朝上的面亮，朝下的暗，角落里压一层遮蔽
DAYIN, NIGHTIN = (1.05, 1.02, .95), (.66, .585, .44)                              # 店里白天、夜里各乘多少：夜里比白天略暗、偏暖
INLIT = "c = mix(c, wbHold(base * %s * mix(vec3(%.3f, %.3f, %.3f), vec3(%.3f, %.3f, %.3f), wbNight), P), mix(.56, .97, wbNight));" % (SHAPE, *DAYIN, *NIGHTIN)
SIGNLIT = "c = mix(c, wbHold(tx.rgb * wbTint * vec3(.97, .93, .84), P), wbNight * .96);"      # 灯箱：夜里按画面的颜色亮
PANELIT = "c = mix(c, wbHold(tx.rgb * vec3(1.02, .82, .52) + vec3(.13, .085, .035), P), wbNight * .95);"      # 画出来的窗：夜里透暖光，画的东西还看得见
BULB = "c = mix(c, wbHold(vec3(1.10, .88, .54), P), wbNight * .96);"               # 灯泡
FARLIT = "c = mix(c, base * 1.12, wbNight * .94);"
_KEY = {}


def selflit(name, col, brk, span, tail, day, night, gain=None, **web):
    """自己会亮的手绘材质。tail 是网页里的那句；day / night 是检查图里白天、夜里亮几成，免得在 Blender 里看成一团黑。"""
    def grab(nt, base, b):
        _KEY["nt"], _KEY["base"] = nt, base
        return base
    m = K.mat_paint(name, col, brk, span, extra=grab)
    show(m, day, night, gain)
    m["wb_web"] = json.dumps({**json.loads(m["wb_web"]), "tail": tail, "helpers": HOLD, **web})
    return m


def show(m, day, night, gain=None):
    """检查图里照网页那句 tail 画：gain 是 (白天, 夜里) 各乘什么颜色；带形状的（店里）按朝向和遮蔽压一压。夜里整张会压暗 2^2.55 倍，这里先补回来。"""
    nt, k = _KEY["nt"], night if NIGHT else day
    if not SHOT or not k:
        return
    e = next(n for n in m.node_tree.nodes if n.type == "EMISSION")
    g = np.array((gain or (DAYIN, NIGHTIN))[NIGHT]) * (2 ** 2.55 if NIGHT else 1)
    T_ = nt.mix(1.0, _KEY["base"], (*g, 1), "MULTIPLY")
    if gain is None:
        q = nt.node("ShaderNodeSeparateXYZ")
        nt.link(nt.node("ShaderNodeNewGeometry").outputs["Normal"], q.inputs[0])
        f = nt.math("MULTIPLY", nt.math("ADD", nt.math("MULTIPLY", q.outputs[2], .14), .86), nt.math("SUBTRACT", 1.0, nt.math("MULTIPLY", K.attr(nt, "occ"), .62)))
        T_ = nt.mix(f, (0, 0, 0, 1), T_)
    sock = e.inputs["Color"]
    nt.link(nt.mix(k, sock.links[0].from_socket, T_), sock)


def tex_fine():
    """店里的大面（地胶、乳胶漆墙、矿棉板、烤漆层板）：一格 1.2 m，短而细的笔，深浅只差一两成，远看是干净的一片，近看有手画的痕迹。"""
    def paint():
        p = K.Painter("TEX_M16_konbini_Fine", 512, 1.2, "#ECEAE3", seed=1631)
        t = ["#EEECE5", "#ECEAE3", "#EAE8E1", "#EDEBE4", "#EBEAE4"]
        p.strokes(60, (.25, .6), (.12, .28), t, ang=(.2, .7), brush="wash", alpha=.8, brk=(.46, .54))
        p.strokes(900, (.035, .11), (.008, .020), t, ang=(0, .5), brush="dry", grain=.02, jit=.006, brk=(.44, .56))
        p.strokes(200, (.008, .018), (.004, .007), ["#E6E4DC", "#F1EFE9"], ang=(0, 1.5), brush="dab", brk=(.45, .55))
        return p.render()
    return K.tex("TEX_M16_konbini_Fine", paint)


def base_mats(pre, sheets):
    """m8_shop 的材质表打底（印刷品图集、釉面漆、五金、石、木、灰墙、植物），补铺地三种、店里一套自己亮的、本景点的图集。
    sheets = {键: 图集}：每张出三种，<键> 白天夜里都按普通的东西画，<键>lit 灯箱，<键>in 摆在店里的。"""
    global M
    M = S8.M = T.M = RL.T.M = S8.Mats()
    fine = tex_fine()
    one, sign, warm = np.ones(3), ((1, 1, 1), (.97, .93, .84)), ((1, 1, 1), (1.15, .90, .56))
    for k, t, sp in (("asphalt", RL.tex_asphalt(), 3.0), ("conc", RL.T.tex_wall(), 5.2), ("paver", RL.H8.tex_brick(), (1.6, 2.8)), ("gravel", RL.B8.tex_gravel(), 1.3), ("panel", fine, 1.2)):
        M.put(k, K.mat_paint(pre + k.capitalize(), *t, sp), K.mean_hex(t[0]))
    metal, wood, prints = K.tex("TEX_M7_Room_Metal"), K.tex("TEX_M4_Wood"), S8.tex_print()
    for k, t, sp, flat in (("ipaint", fine, 1.2, 0), ("iwall", fine, 1.2, 0), ("imetal", metal, 1.5, 0), ("iwood", wood, (2.0, 1.0), 0), ("iprint", prints, 1.0, 1)):      # 名字里带 Goods：做旧时跳过（aging.js）
        M.put(k, selflit(pre + "Goods" + k[1:].capitalize(), *t, sp, INLIT, .56, .97), one if flat else K.mean_hex(t[0]))
    for k, sh in sheets.items():
        t = sh.tex()
        M.put(k, K.mat_paint(pre + k.capitalize(), *t, 1.0), one, dict(side="double"))
        M.put(k + "lit", selflit(pre + k.capitalize() + "Lit", *t, 1.0, SIGNLIT, 0, .96, sign), one)
        M.put(k + "in", selflit(pre + k.capitalize() + "Goods", *t, 1.0, INLIT, .56, .97, side="double"), one)
    M.put("lit", selflit(pre + "PrintLit", *prints, 1.0, SIGNLIT, 0, .96, sign), one)                        # 借来的灯箱、画窗也换成不会过曝的写法
    M.put("signlit", selflit(pre + "TownLit", *K.tex("TEX_M5_Town_Sign"), 4.0, SIGNLIT, 0, .96, sign), one)
    M.put("glass", selflit(pre + "Glass", *S8.tex_glass(), 1.0, PANELIT, 0, .95, warm), one)
    for k, day, night, c in (("lamp", 0, .96, (1.10, .88, .54)), ("tube", 1, 1, (.93, .90, .80))):               # lamp 灯泡，tube 店里的灯管（白天也亮着）
        M.put(k, K.mat_flat(pre + ("Lamp" if k == "lamp" else "GoodsTube"), "#FFF3D2" if k == "lamp" else "#FFFBF0"), one, dict(tail=BULB if k == "lamp" else "c = wbHold(vec3(.93, .90, .80), P);", helpers=HOLD))
        if SHOT and (NIGHT or day):
            m = M.list[-1]
            e, g = next(n for n in m.node_tree.nodes if n.type == "EMISSION"), 2 ** 2.55 if NIGHT else 1
            m.node_tree.links.remove(e.inputs["Color"].links[0])
            e.inputs["Color"].default_value = (*(g * q for q in c), 1)
    M.put("far", PG.mat_vcol(pre + "Far"), one)
    M.put("farlit", PG.mat_vcol(pre + "FarLit"), one, dict(tail=FARLIT))
    T.LIT = RL.T.LIT = ("glass", "pane", "sign", "sign2", "lit", "signlit", "goods", "SigR", "SigY", "SigG", "lamp", "tube") + tuple(k + "lit" for k in sheets)


INSIDE = dict(paint="ipaint", trim="ipaint", metal="imetal", wood="iwood", dark="iwood", print="iprint", atlas="iprint", lit="iprint", goods="ipaint", conc="iwall", wall="iwall", cloth="ipaint", weave="ipaint", lamp="tube")


class inside:
    """with inside(a): 里头放的东西都换成店里那套自己亮的材质；背朝里的面照留。"""

    def __init__(self, a):
        self.a = a

    def __enter__(self):
        self.old, self.a.remap = self.a.remap, INSIDE
        return self.a

    def __exit__(self, *_):
        self.a.remap = self.old


# ============================================================================ 小工具
box, quad, poly = T.box, T.quad, T.poly


def pic(a, sheet, n, P, mat, rect=(0, 0, 1, 1), **k):
    """图集里一格贴到四点上（正面看左下、右下、右上、左上）。"""
    x0, y0, x1, y1 = rect
    a.put(quad(*[tuple(q) for q in P], sheet.uv(n, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])), mat, "#FFFFFF", 0, **{"occ": .3, **k})


def front(a, sheet, n, x0, x1, z0, z1, y, mat, rect=(0, 0, 1, 1), back=False, **k):
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    pic(a, sheet, n, P if not back else [P[1], P[0], P[3], P[2]], mat, rect, **k)


def discpic(a, sheet, n, c, r, mat, m=28, back=False):
    t = (np.arange(m) + .5) * TAU / m
    V = [(c[0] + (-1 if back else 1) * r * cos(q), c[1], c[2] + r * sin(q)) for q in t]
    a.put(K.Piece(V, [tuple(range(m))], None, sheet.uv(n, [(.5 + .5 * cos(q), .5 + .5 * sin(q)) for q in t])), mat, "#FFFFFF", 0, occ=.2)


def grid(a, xs, ys, z, mat, col, tone=None, u0=0.0, occ=.6):
    """一片起伏的地：z(x, y) 给高度，tone(x, y) 给深浅。"""
    X_, Y_ = np.meshgrid(xs, ys)
    x, y = X_.ravel(), Y_.ravel()
    n = len(xs)
    F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    V = np.stack([x, y, np.array([z(p, q) for p, q in zip(x, y)])], 1)
    a.put(K.Piece(V, F, None, np.array([(V[i][0] + u0, V[i][1]) for f in F for i in f])), mat, col, 0, k=None if tone is None else tone(x, y), occ=occ, smooth=True)


def lined(a, p0, p1, w, z, col="#EDEBE2", mat="asphalt", up=.012, step=1.5, wear=True):
    """地上的标线：顺着地面起伏，有一段段磨淡的。"""
    p0, p1 = A3(*p0), A3(*p1)
    L = float(np.linalg.norm(p1 - p0))
    d = (p1 - p0) / L
    e = A3(-d[1], d[0]) * w / 2
    n = max(1, int(math.ceil(L / step)))
    V = []
    for i in range(n + 1):
        c = p0 + d * L * i / n
        V += [(*(c + s * e), z(*(c + s * e)) + up) for s in (-1, 1)]
    k = 1 + (a.rng.normal(0, .07, n + 1) - .05 if wear else np.zeros(n + 1))
    a.put(K.Piece(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]).box_uv(a.rng), mat, col, 0, k=np.repeat(k, 2), occ=.2)


def scatter(coll, name, build, spots, occ=.6, seed=1600, props=None):
    """重复件：建一份、烘一次，照 spots = [(x, y, z, 朝向)] 摆开，共用网格；导出后由 dedupe 在 bin 里并成一份。"""
    a = S8.Asm(name + "_0", seed)
    build(a)
    ob = a.done(coll, (0, 0, 0), None, occ=occ)
    print("   %-14s %6d 面 ×%d" % (name, a.tris, len(spots)), flush=True)
    for i, (x, y, z, yaw) in enumerate(spots):
        o = ob if i == 0 else bpy.data.objects.new("%s_%d" % (name, i), ob.data)
        if i:
            coll.objects.link(o)
        o.location, o.rotation_euler = (x, y, z), (0, 0, yaw)
        for k, v in (props or {}).items():
            o[k] = v
    bpy.context.view_layer.update()
    return ob


class Solids:
    """碰撞盒和能站的面，自动编号。"""

    def __init__(self, coll, name):
        self.c, self.n, self.i, self.j = coll, name, 0, 0

    def box(self, x0, x1, y0, y1, z0, z1):
        self.i += 1
        T.put_col(self.c, self.n, self.i, (0, 0, 0), x0, x1, y0, y1, z0, z1)

    def pole(self, x, y, h, r=.08, z=0.0):
        self.box(x - r, x + r, y - r, y + r, z, h)

    def walk(self, *polys):
        self.j += 1
        T.put_walk(self.c, self.n, self.j, (0, 0, 0), [list(p) for p in polys])

    def flat(self, x0, x1, y0, y1, z):
        self.walk(*T.flat_walk(x0, x1, y0, y1, z))

    def ground(self, xs, ys, z):
        self.walk(*[[(xs[i], ys[j], z(xs[i], ys[j])), (xs[i + 1], ys[j], z(xs[i + 1], ys[j])), (xs[i + 1], ys[j + 1], z(xs[i + 1], ys[j + 1])), (xs[i], ys[j + 1], z(xs[i], ys[j + 1]))] for j in range(len(ys) - 1) for i in range(len(xs) - 1)])


def dedupe(name):
    """用 m13_shrines 的那一份：同样的缓冲在 bin 里只留一份。"""
    return _boot.load("m13_shrines").dedupe(name)


# ============================================================================ 场地
BOX = (-22, 22, -22, 16)
VERGE = 0.0                                                                     # 场地框外、车道边以内那 1.9 m 裸地要不要也铺柏油：填 1.9 就一直铺到车道边（会出框，默认不出）
FRONT = {-24: (-0.31, -0.25, -0.21, -0.31, -0.56, -0.75, -0.73, -0.71, -0.66, -0.59, -0.54, -0.48, -0.42, -0.39, -0.34, -0.3, -0.27, -0.23, -0.2, -0.18, -0.13, -0.13, -0.19),
         -23: (-0.18, -0.11, -0.1, -0.29, -0.54, -0.7, -0.65, -0.6, -0.54, -0.48, -0.44, -0.38, -0.33, -0.3, -0.25, -0.22, -0.2, -0.15, -0.13, -0.11, -0.08, -0.09, -0.16),
         -22: (-.05, 0, 0, -.21, -.42, -.58, -.53, -.49, -.43, -.37, -.34, -.28, -.24, -.21, -.17, -.14, -.12, -.08, -.06, -.04, -.03, -.07, -.14),
         -21: (-.02, 0, 0, -.06, -.28, -.45, -.40, -.37, -.31, -.27, -.24, -.18, -.15, -.13, -.09, -.06, -.04, -.02, 0, 0, 0, -.04, -.10),
         -20: (-.01, 0, 0, 0, -.13, -.33, -.29, -.25, -.19, -.16, -.13, -.09, -.06, -.04, -.01, 0, 0, 0, 0, 0, 0, 0, -.06),
         -19: (0, 0, 0, 0, 0, -.20, -.17, -.13, -.09, -.06, -.03, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -.01),
         -18: (0, 0, 0, 0, 0, -.06, -.05, -.02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)}
BACK = {9: (.03, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .01, .03, .06, .09),
        10: (.07, .02, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .01, .04, .06, .09, .12, .15, .18), 11: (.12, .03, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, .03, .05, .08, .10, .12, .13, .10, .21, .24, .27),
        12: (.14, .04, 0, 0, 0, 0, 0, 0, 0, .02, .04, .08, .11, .12, .15, .17, .18, .20, .21, .09, .26, .33, .36), 13: (.15, .05, 0, 0, 0, 0, .04, .07, .11, .14, .15, .19, .21, .22, .24, .25, .26, .28, .27, .11, .26, .42, .46),
        14: (.16, .05, .01, .06, .10, .14, .18, .20, .24, .26, .26, .29, .30, .31, .34, .34, .35, .36, .29, .12, .24, .42, .54)}
_UX = np.arange(-22, 23, 2.0)
LOT, KERB, FL = .05, .17, .20                                                   # 停车场面、店前走道面、店内地面


def relief(tabs, ux):
    """压平以后的地形高：几张表 {y: (沿 ux 的高度…)} 之间线性插值，表外按 0。"""
    def at_(x, y):
        for tab in tabs:
            ys = sorted(tab)
            if ys[0] <= y <= ys[-1]:
                j = min(int(np.searchsorted(ys, y, "right")) - 1, len(ys) - 2)
                t = (y - ys[j]) / (ys[j + 1] - ys[j])
                return float(lerp(np.interp(x, ux, tab[ys[j]]), np.interp(x, ux, tab[ys[j + 1]]), t))
        return 0.0
    return at_


under = relief((FRONT, BACK), _UX)


def lot(x, y):
    """停车场的地面高：y < −17 往马路顺下去，店后跟着地形抬。"""
    if y < -17:
        t = (-17 - y) / 5
        e = float(np.interp(x, _UX, FRONT[-22])) + .05
        t = t * t * (3 - 2 * t) * .5 + t * .5
        return max(LOT * (1 - t) + e * t, under(x, y) + .035)
    return max(LOT, under(x, y) + .04) if y > 8.9 else LOT


BX0, BX1, BY1 = -13.0, 7.0, 11.8                                                # 店身左右、后墙
RX0, RX1, RY0, RY1 = 11.4, 19.4, 1.2, 8.4                                       # 面馆墙身
FENCE = "#C9CDC8"
XS = np.r_[-22, np.arange(-20, 21, 2.0), 22]


def tone(x, y):
    """柏油的深浅：车道上轮子磨亮两道，车位里积着油渍，大片深浅慢慢变。"""
    k = 1 + .07 * np.sin(x * .55 + y * .31) * np.sin(y * .42 - x * .17) + .04 * np.sin(x * 1.7 + 1) * np.sin(y * 1.3)
    return k + .05 * np.exp(-((y + 9.8) / 1.2) ** 2) - .09 * np.exp(-((y + 4.6) / .8) ** 2) * (np.sin(x * 2.51 + .6) > .3)


def ground(a):
    """整块地：柏油、标线、车挡、排水沟、井盖、绿化带、围墙，和朝马路的人行等候区。"""
    SHRUBS.clear()
    r = a.rng
    ys = np.r_[-22, -21, -20, -19, -18, -17, np.arange(-15.4, -1.6, 1.71)[:-1], -1.7]
    grid(a, XS, ys, lot, "asphalt", "#8B8D8F", tone)
    if VERGE:
        grid(a, XS, np.array([-22 - VERGE, -23, -22]), lambda x, y: under(x, y) + .05, "asphalt", "#8B8D8F", tone)
    grid(a, np.array([-22, -20, -18, -16, -14.4, -12.95]), np.r_[-1.7, 1, 4, 6.5, 8.9, 10, 11, 12, 13.2], lot, "asphalt", "#929391", tone, 3.0)
    grid(a, np.array([-12.95, -10, -6, -2, 2, 5, 6.95]), np.array([11.6, 12.4, 13.2]), lot, "conc", "#ABA79C")
    grid(a, np.array([6.95, 8.6, 10.2]), np.r_[-1.7, 1, 4, 6.5, 8.9, 10, 11, 12, 13.2], lot, "conc", "#B4B0A5", lambda x, y: 1 + .06 * np.sin(y * 1.9) * np.sin(x * 2.3))
    for x0, x1, y0, y1, zt in ((-22, 22, -22, -22, 0),):                                              # 朝马路的断面
        for p, q in zip(XS[:-1], XS[1:]):
            a.put(quad((p, y0, -1.6), (q, y0, -1.6), (q, y0, lot(q, y0)), (p, y0, lot(p, y0))).box_uv(), "conc", "#A9A59A", 0)
    for x, d in ((-22, -1), (22, 1)):
        for p, q in zip(ys[:-1], ys[1:]):
            P = [(x, p, -1.6), (x, q, -1.6), (x, q, lot(x, q)), (x, p, lot(x, p))]
            a.put(quad(*(P if d > 0 else P[::-1])).box_uv(), "conc", "#A9A59A", 0)
    # 补过的柏油：深一块浅一块，四边灌着缝
    for x0, x1, y0, y1, c in ((-9.2, -5.4, -11.9, -9.6, "#7C7E81"), (1.6, 3.4, -16.2, -8.4, "#96979A"), (-19.4, -16.6, -13.2, -10.4, "#7F8184")):
        a.put(quad((x0, y0, LOT + .006), (x1, y0, LOT + .006), (x1, y1, LOT + .006), (x0, y1, LOT + .006)).box_uv(), "asphalt", c, 0, occ=.2)
        for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            lined(a, p, q, .05, lot, "#5E6063", up=.010, step=3)
    for i in range(5):                                                                              # 裂缝
        x, y = r.uniform(-18, 8), r.uniform(-15, -7)
        P = [(x, y)]
        for _ in range(5):
            P.append((P[-1][0] + r.uniform(.15, .6), P[-1][1] + r.normal(0, .28)))
        for p, q in zip(P[:-1], P[1:]):
            lined(a, p, q, .022, lot, "#606265", up=.007, step=3)
    for x, y, q, c in [(x0 + 1.25 + r.uniform(-.3, .3), -4.9 + r.uniform(-.5, .5), r.uniform(.25, .55), "#74767A") for x0 in (-13, -10.5, -1.2, 1.3, 3.8)] + [(-9.9 + r.uniform(-.8, .8), -1.0, .16, "#A7A297") for _ in range(4)]:
        t = np.arange(10) * TAU / 10                                                                # 油渍、垃圾箱前的污渍
        k = 1 + .22 * np.sin(2 * t + x) + .16 * np.sin(3 * t + y)
        zz = (KERB if y > -1.6 else LOT) + .006
        a.put(K.Piece([(x + q * f * cos(u), y + q * .8 * f * sin(u), zz) for u, f in zip(t, k)], [tuple(range(10))]).box_uv(), "asphalt" if y < -1.6 else "conc", c, 0, occ=.2)
    for x0 in (-13, -10.5, -1.2, 3.8):                                                              # 轮胎印
        for e in (.52, 1.98):
            lined(a, (x0 + e, -6.6 - r.uniform(0, 1.2)), (x0 + e + r.uniform(-.05, .05), -3.0), .17, lot, "#7A7C7F", up=.007, step=2)
    for i in range(26):                                                                             # 墙脚、路缘缝里的草
        x, y = [(r.uniform(-13.4, 7.2), -1.72), (-21.74, r.uniform(-16, 12)), (r.uniform(-21, 21), 13.14), (r.uniform(-12, -3.2), -18.86)][i % 4]
        S8.tuft(a, x, y, lot(x, y), 5, r.uniform(.07, .15))
    W, Y = "#E9E8E0", "#DDB04A"
    # 店前一排车位，车头朝店；门口留出画斜线的走道
    stall = [-13.0, -10.5, -8.0] + [-1.2 + 2.5 * i for i in range(4)]
    for x in stall + [-6.9, -2.5]:
        lined(a, (x, -7.0), (x, -2.05), .12, lot, W)
    for x in (-6.9, -2.5):
        lined(a, (x, -7.0), (x, -2.05), .12, lot, W)
    for i in range(9):                                                                             # 斜线
        y = -6.9 + i * .58
        lined(a, (-6.8, y), (-2.6, min(y + .62, -2.1)), .13, lot, W, step=1.1)
    lined(a, (-6.9, -7.0), (-2.5, -7.0), .12, lot, W)
    for x0 in (-13.0, -10.5) + tuple(-1.2 + 2.5 * i for i in range(3)):                             # 车挡：黄的两截一组
        for s in (-1, 1):
            x = x0 + 1.25 + s * .58
            a.B(x - .42, x + .42, -2.92, -2.78, LOT - .01, LOT + .115, Y if (x0 * 2) % 2 else "#D3A640", "conc", .030, wear=1.0)
            for q in (-.30, .30):
                a.put(T.disc((x + q, -2.85, LOT + .1165), .022, 6, "z"), "metal", "#6B6A62", 0)
    # 马路边一排车位，斜着停；左右两个车口
    for i in range(5):
        x = -11.4 + i * 2.7
        lined(a, (x, -16.6), (x + 1.2, -12.2), .12, lot, W)
    lined(a, (-11.4, -16.6), (-.6, -16.6), .12, lot, W)
    for x, y, d in ((-16.2, -14.6, 1), (5.6, -14.6, -1), (-3.6, -9.8, 0)):                           # 箭头：进、出、车道
        u = A3(0, d, 0) if d else A3(1, 0, 0)
        v = A3(-u[1], u[0], 0)
        c = A3(x, y, LOT + .012)
        a.put(K.Piece([c - u * 1.3 - v * .09, c + u * .4 - v * .09, c + u * .4 + v * .09, c - u * 1.3 + v * .09][::-1] if np.cross(u, v)[2] < 0 else [c - u * 1.3 - v * .09, c + u * .4 - v * .09, c + u * .4 + v * .09, c - u * 1.3 + v * .09], [(0, 1, 2, 3)]).box_uv(), "asphalt", W, 0, occ=.2)
        a.put(K.Piece([c + u * .4 - v * .34, c + u * 1.4, c + u * .4 + v * .34], [(0, 1, 2)]).box_uv(), "asphalt", W, 0, occ=.2)
    for x0, x1 in ((-19.6, -12.6), (2.6, 9.6)):                                                      # 车口的停止线
        lined(a, (x0, -18.4), (x1, -18.4), .30, lot, W)
    # 店前走道：抬高 12 厘米的水泥面，前沿一条黄边，门口两米的坡
    for x0, x1 in ((-13.4, -6.585), (-2.815, 7.4)):
        n = max(2, int(round((x1 - x0) / 1.7)))
        for i in range(n):
            p, q = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
            a.B(p + .006, q - .006, -1.70, .02, -.30, KERB, hexk("#BFBBB0", r.normal(1, .03)), "conc", .018)
            a.b(p + .012, q - .012, -1.703, -1.56, KERB, KERB + .004, hexk(Y, r.normal(1, .05)), "conc", "bk", 0, .8)
    P = [(-6.6, -2.75, LOT + .004), (-2.8, -2.75, LOT + .004), (-2.8, -1.55, KERB), (-6.6, -1.55, KERB)]
    a.put(quad(*P).box_uv(), "conc", "#B5B1A6", 0)
    a.put(quad((-6.6, -1.55, KERB), (-2.8, -1.55, KERB), (-2.8, .02, FL - .002), (-6.6, .02, FL - .002)).box_uv(), "conc", "#BFBBB0", 0)
    for x, d in ((-6.6, 1), (-2.8, -1)):
        P = [(x, -2.75, LOT), (x, -1.70, LOT), (x, -1.55, KERB)]
        a.put(poly(P if d < 0 else P[::-1]), "conc", "#A5A196", 0)
    for j in range(3):                                                                             # 盲道：坡顶三排
        for i in range(8):
            x, y = -5.9 + i * .30, -1.45 + j * .30
            zz = lerp(KERB, FL, (y + 1.55) / 1.57) + .008
            a.put(quad((x + .006, y + .006, zz), (x + .294, y + .006, zz), (x + .294, y + .294, zz + .005), (x + .006, y + .294, zz + .005)).box_uv(), "conc", hexk("#E3B23A", r.normal(1, .05)), 0, occ=.3)
    # 绿化带：两条，路缘石围着，矮杜鹃
    for x0, x1 in ((-11.8, -3.4), (-.2, 2.2)):
        for y in (-21.55, -18.95):
            for i in range(int(round((x1 - x0) / 1.2))):
                n = int(round((x1 - x0) / 1.2))
                p, q = lerp(x0, x1, i / n), lerp(x0, x1, (i + 1) / n)
                z0, z1 = lot(p, y), lot(q, y)
                T.beam(a, (p + .008, y, z0 + .05), (q - .008, y, z1 + .05), .15, .26, "conc", "#C6C2B7", bevel=.02)
        for x in (x0, x1):
            T.beam(a, (x, -21.6, lot(x, -21.55) + .05), (x, -18.9, lot(x, -18.95) + .05), .15, .26, "conc", "#C6C2B7", bevel=.02)
        n = int(round((x1 - x0) / 1.05))
        xs = np.linspace(x0 + .05, x1 - .05, n + 1)
        grid(a, xs, np.array([-21.5, -20.2, -19.0]), lambda x, y: lot(x, y) + .11, "conc", "#6E5A44")
        for i in range(n):
            for y in (-20.75, -19.72):
                x = x0 + (i + .5) * (x1 - x0) / n + r.uniform(-.1, .1)
                SHRUBS.append((x, y, lot(x, y), i * 2.1 + y))
    # 左边界：矮砖墙加网格围栏；右边界一排低护栏
    n = 14
    for i in range(n):
        p, q = lerp(-16.8, 13.1, i / n), lerp(-16.8, 13.1, (i + 1) / n)
        a.B(-21.95, -21.80, p + .006, q - .006, -.4, .52, hexk("#BDB8AC", r.normal(1, .035)), "conc", .014)
        a.B(-21.97, -21.78, p + .004, q - .004, .52, .58, "#C9C4B8", "conc", .012)
        T.bar(a, (-21.875, p, .58), (-21.875, p, 1.62), .045, None, "metal", FENCE, up=(0, 1, 0))
        for z in (.68, 1.10, 1.56):
            T.bar(a, (-21.875, p, z), (-21.875, q, z), .022, None, "metal", FENCE, caps=False)
        for k in range(1, 12):
            y = lerp(p, q, k / 12)
            T.bar(a, (-21.875, y, .60), (-21.875, y, 1.58), .010, None, "metal", FENCE, up=(0, 1, 0), caps=False)
    T.bar(a, (-21.875, 13.1, .58), (-21.875, 13.1, 1.62), .045, None, "metal", FENCE, up=(0, 1, 0))
    n = 24                                                                                         # 店后的挡土矮墙：空心砖
    for i in range(n):
        p, q = lerp(-21.9, 21.9, i / n), lerp(-21.9, 21.9, (i + 1) / n)
        for j in range(3):
            o = .0 if j % 2 else .45
            a.B(p + .005, q - .005, 13.20, 13.38, -.3 if j == 0 else .13 + .26 * j, .39 + .26 * j - .006, hexk("#B3AEA2", r.normal(1, .05)), "conc", .010)
        a.B(p + .003, q - .003, 13.17, 13.41, .905, .965, "#C3BEB2", "conc", .012)
    guard(a, (-12.2, -17.3), (-3.2, -17.3)); guard(a, (-.4, -17.3), (2.4, -17.3))


SHRUBS = []


def shrub(k):
    """一丛修剪过的杜鹃：里头垫深绿的团，外面长叶子；k 决定开不开花。"""
    def build(a):
        b = R.ball(.56, .54, .30, 9, 5)
        b.V *= 1 + .10 * np.sin(b.V[:, :1] * 9 + k) * np.cos(b.V[:, 1:2] * 8)
        a.put(b.move(0, 0, .30), "plant", "#4A7436", .06, smooth=True, k=.62 + .5 * np.clip(b.V[:, 2] - .1, 0, .6) / .6)
        T.bush(a, (0, 0, .34), (.66, .62, .38), 100, ("#5E8F42", "#6E9F4C", "#4F7F3A", "#7FAE58"), .14, .012, "#D9708C" if k == 1 else None)
    return build


def guard(a, p, q, h=.78, col="#D9DDD8"):
    """弯头钢管护栏，两米一段，脚上刷着黄黑。"""
    p, q = A3(*p), A3(*q)
    L = float(np.linalg.norm(q - p))
    n = max(1, int(round(L / 2.1)))
    for i in range(n):
        u, v = p + (q - p) * (i + .06) / n, p + (q - p) * (i + .94) / n
        d = (q - p) / L * .10
        zu, zv = lot(*u), lot(*v)
        P = [(*u, zu - .05), (*u, zu + h - .10), (*(u + d * .35), zu + h - .025), (*(u + d), zu + h), (*(v - d), zv + h), (*(v - d * .35), zv + h - .025), (*v, zv + h - .10), (*v, zv - .05)]
        a.tube(P, .030, col, "metal", 7)
        T.bar(a, (*u, zu + .40), (*v, zv + .40), .040, None, "metal", col, caps=False)
        for w, z in ((u, zu), (v, zv)):
            for k in range(2):
                a.put(K.lathe([(.034, .10 + .10 * k), (.034, .20 + .10 * k)], 7).move(*w, z), "paint", ("#E3B23A", "#3A3C3E")[k], 0, smooth=True)
            a.put(K.lathe([(.075, 0), (.07, .018), (.034, .022)], 8).move(*w, z), "metal", "#A9ADA8", 0)


# ============================================================================ 店身
ALU, ALUD, PANELW, GREYM = "#9DA5A6", "#767E80", "#E6E5DE", "#8D9598"
PIERS = ((0, .60), (5.40, 6.10), (10.30, 11.0), (19.40, 20.0))                  # 白瓷砖柱（离店左墙的距离）
BAYS = ((.60, 5.40, 3), (11.0, 19.40, 5))                                       # 玻璃开间和扇数
DOOR = (7.15, 9.25)                                                             # 门洞
ZT, ZH, CEIL, DECK = 2.36, 2.86, 2.92, 3.80                                     # 横档、玻璃顶、店内天花、屋面


def pillar(a, x0, x1, y0=-.05, y1=.22):
    for z0, z1 in ((KERB, 1.52), (1.52, ZH + .02)):
        for (p, q), yaw in (((x0, y0), 0), ((x1, y0), pi / 2), ((x0, y1), -pi / 2)):
            L = x1 - x0 if yaw == 0 else y1 - y0
            with a.at((p, q, 0), yaw):
                front(a, SIGN, "tile", 0, L, z0, z1, 0, "ksign", (0, 0, min(1, L / .70), 1))
        front(a, SIGN, "tile", x0, x1, z0, z1, y1, "ksignin", (0, 0, min(1, (x1 - x0) / .70), 1), back=True)
    a.B(x0 - .015, x1 + .015, y0 - .02, y1, KERB - .02, KERB + .10, "#8E918D", "conc", .010)
    S8.streak(a, x0 + (x1 - x0) * .3, ZH - .1, .05, .8, "#E9ECE8", .82, "paint", y0 - .003)


def glazing(a, x0, x1, n, posters=()):
    """一间落地玻璃：白瓷砖矮台、铝框、上面一排亮窗；玻璃只画几道反光，看得穿。posters = [(第几扇, 海报, 左, 下, 宽)]。"""
    r = a.rng
    a.B(x0, x1, -.05, .12, KERB - .02, .46, "#DADDD8", "conc", .008)
    m = max(1, int(round((x1 - x0) / .70)))
    for i in range(m):
        front(a, SIGN, "tile", lerp(x0, x1, i / m), lerp(x0, x1, (i + 1) / m), KERB + .02, .43, -.053, "ksign", (0, 0, 1, .2))
    a.B(x0, x1, -.075, .14, .455, .50, ALU, "metal", .008)
    for z, h in ((ZT, .06), (ZH - .05, .06)):
        a.B(x0, x1, -.035, .045, z, z + h, ALU, "metal", .008)
    w = (x1 - x0) / n
    for i in range(n + 1):
        u = x0 + i * w
        a.B(u - .028, u + .028, -.045, .055, .50, ZH, ALU if i % n else ALUD, "metal", .008)
    for i in range(n):
        u = x0 + i * w
        S8.glints(a, u + .08, u + w - .08, .6, ZT - .05, -.004, 2, "#D3E4E6", int(u * 7) + 3)
        S8.glints(a, u + .08, u + w - .08, ZT + .10, ZH - .08, -.004, 1, "#D3E4E6", int(u * 5) + 1)
        a.put(quad((u + .028, .0, .50), (u + w - .028, .0, .50), (u + w - .028, .0, .53), (u + .028, .0, .53)).box_uv(), "metal", ALUD, 0)
        a.put(quad((u + .04, -.006, .92), (u + w - .04, -.006, .92), (u + w - .04, -.006, .955), (u + .04, -.006, .955)).box_uv(), "paint", "#2F62A8", 0, occ=.2)      # 防撞的蓝条
    for i, n_, dx, z, pw in posters:
        u, h = x0 + i * w + dx, pw * 176 / 128
        front(a, SIGN, n_, u, u + pw, z, z + h, .012 + .004 * (i % 2), "ksignin", occ=.1)
        for sx in (u + .02, u + pw - .02):
            a.put(quad((sx - .03, .006, z + h - .03), (sx + .03, .006, z + h - .03), (sx + .03, .006, z + h + .012), (sx - .03, .006, z + h + .012)).box_uv(), "paint", "#E9E4C8", 0, occ=.1)


def entrance(a):
    """自动门：两扇开着，停在两边固定玻璃后面；门头滑轨箱、感应器、红横幅、脚垫。"""
    x0, x1, (d0, d1) = 6.10, 10.30, DOOR
    for u in (x0 + .03, d0 - .03, d1 + .03, x1 - .03):
        a.B(u - .03, u + .03, -.05, .05, FL - .03, ZH, ALUD, "metal", .008)
    a.B(x0, x1, -.08, .20, ZT - .06, ZT + .07, ALU, "metal", .012)
    a.B(x0, x1, -.035, .045, ZH - .05, ZH + .01, ALU, "metal", .008)
    a.b((d0 + d1) / 2 - .13, (d0 + d1) / 2 + .13, -.105, -.08, ZT - .035, ZT + .03, "#33393B", "paint", "k")
    a.b((d0 + d1) / 2 - .03, (d0 + d1) / 2 + .03, -.108, -.10, ZT - .015, ZT + .01, "#C8503E", "paint", "k", 0)
    front(a, SIGN, "door", x0 + .10, x1 - .10, ZT + .09, ZH - .06, -.052, "ksignlit", occ=.1)
    a.b(x0 + .08, x1 - .08, -.050, -.02, ZT + .08, ZH - .05, "#A92E25", "paint", "f", 0)
    for u0, u1 in ((x0 + .06, d0 - .06), (d1 + .06, x1 - .06)):                                       # 两边的固定扇
        a.B(u0, u1, -.03, .03, FL - .02, FL + .11, ALU, "metal", .008)
        S8.glints(a, u0 + .05, u1 - .05, .5, ZT - .1, -.004, 2, "#D3E4E6", int(u0 * 9))
    for u0 in (d0 - 1.02, d1 + .02):                                                               # 活动扇
        u1, y = u0 + 1.0, .115
        for p, q, z0, z1 in ((u0, u0 + .05, FL, ZT - .05), (u1 - .05, u1, FL, ZT - .05), (u0 + .05, u1 - .05, FL, FL + .12), (u0 + .05, u1 - .05, ZT - .12, ZT - .05)):
            a.b(p, q, y - .02, y + .02, z0, z1, ALU, "metal", "", .02, .5)
        for z, c in ((1.05, "#2F62A8"), (1.12, "#F3F4EF")):
            a.b(u0 + .05, u1 - .05, y - .004, y + .004, z, z + .045, c, "paint", "tblr", 0)
    a.b(d0 - .04, d1 + .04, -.06, .22, FL - .012, FL + .006, "#9BA09E", "metal", "b", 0, .6)
    for y in (.02, .115):
        a.b(d0, d1, y - .006, y + .006, FL + .006, FL + .011, "#6B7172", "metal", "b", 0)


def shell(a):
    """外墙、灯带、压顶、店名、两侧和背面。"""
    r = a.rng
    with a.at((BX0, 0, 0)):
        L = BX1 - BX0
        for x0, x1 in PIERS:
            pillar(a, x0, x1)
        glazing(a, *BAYS[0], ((0, "p_coffee", .20, 1.02, .62), (0, "p_rice", .92, 1.02, .52), (1, "p_udon", .30, 1.06, .95), (2, "p_ice", .16, 1.02, .56), (2, "p_cake", .84, 1.02, .56)))
        glazing(a, *BAYS[1], ((0, "p_fuji", .16, 1.42, .52), (1, "p_cake", .10, 1.44, .44), (2, "p_coffee", 1.10, 1.44, .46), (4, "p_rice", .14, 1.10, .58), (4, "p_udon", .88, 1.10, .62)))
        entrance(a)
        # 灯带：白灯箱，蓝灯片一格一格
        z0, z1, y, x0, x1 = 3.0, 3.92, -.56, -.15, L + .15
        a.b(x0, x1, y + .004, .02, z0, z1, "#C9CFCD", "paint", "f", 0)
        a.b(x0 + .02, x1 - .02, y + .06, .02, z0 - .03, z0, "#5E6668", "metal", "t", 0)
        a.B(0, L, -.05, .20, ZH, z0 - .01, "#7E8688", "metal", .010)                               # 玻璃顶上的过梁
        for i in range(10):                                                                        # 灯带底下的筒灯
            a.put(K.Piece([(1.0 + i * 2.0 + .07 * cos(-t), -.27 + .07 * sin(-t), z0 - .033) for t in np.arange(9) * TAU / 9], [tuple(range(9))]).box_uv(), "lamp", "#FFFFFF", 0)
        cut = [x0, 2.05, 4.10, 6.10, 10.30, 12.22, 14.14, 16.06, 17.98, x1]
        for i, (p, q) in enumerate(zip(cut[:-1], cut[1:])):
            P = lambda zz0, zz1, dy=0.0: [(p, y + dy, zz0), (q, y + dy, zz0), (q, y + dy, zz1), (p, y + dy, zz1)]
            if i == 3:
                pic(a, SIGN, "logo", P(z0 + .05, z1 - .06), "ksignlit")
            else:
                for zz0, zz1 in ((z0 + .05, z0 + .22), (z1 - .23, z1 - .06)):
                    pic(a, SIGN, "logo", P(zz0, zz1), "ksignlit", (.0, .02, .05, .10))
                for u0, u1 in ((p, p + .045), (q - .045, q)):
                    pic(a, SIGN, "logo", [(u0, y, z0 + .22), (u1, y, z0 + .22), (u1, y, z1 - .23), (u0, y, z1 - .23)], "ksignlit", (.0, .02, .05, .10))
                pic(a, SIGN, "band", [(p + .045, y, z0 + .22), (q - .045, y, z0 + .22), (q - .045, y, z1 - .23), (p + .045, y, z1 - .23)], "ksignlit", (.02, .1, .98, .9))
                a.b(p + .045, q - .045, y - .006, y + .002, z0 + .208, z0 + .222, "#C2CACB", "metal", "k", 0), a.b(p + .045, q - .045, y - .006, y + .002, z1 - .232, z1 - .218, "#C2CACB", "metal", "k", 0)
            a.b(q - .012, q + .012, y - .010, y + .002, z0 + .04, z1 - .05, "#B4BCBD", "metal", "k", 0) if i < len(cut) - 2 else None
        for zz in (z0, z1 - .06):
            a.b(x0 - .01, x1 + .01, y - .022, y + .02, zz, zz + .06, "#D3D8D6", "metal", "", .02, .5)
        # 两头转过去三米九
        for s, X0_ in ((-1, x0), (1, x1)):
            with a.at((X0_, y if s > 0 else 3.4, 0), s * pi / 2):
                m = 2
                for i in range(m):
                    p, q = i * 3.96 / m, (i + 1) * 3.96 / m
                    pic(a, SIGN, "logo", [(p, 0, z0 + .05), (q, 0, z0 + .05), (q, 0, z1 - .06), (p, 0, z1 - .06)], "ksignlit", (.0, .02, .05, .10))
                    pic(a, SIGN, "band", [(p + .045, -.004, z0 + .22), (q - .045, -.004, z0 + .22), (q - .045, -.004, z1 - .23), (p + .045, -.004, z1 - .23)], "ksignlit", (.02, .1, .98, .9))
                for zz in (z0, z1 - .06):
                    a.b(0, 3.96, -.022, .02, zz, zz + .06, "#D3D8D6", "metal", "", .02, .5)
                a.b(3.96, 3.98, -.02, .15, z0, z1, "#C2CACB", "metal", "", 0)
    # 侧墙、后墙：白色波纹板，一道道竖缝，墙脚灰带
    for o, yaw, L in (((BX0, BY1, 0), -pi / 2, BY1), ((BX1, 0, 0), pi / 2, BY1), ((BX1, BY1, 0), pi, BX1 - BX0)):
        with a.at(o, yaw):
            H = [(3.2, .18, .95, 2.05)] if yaw == pi else [(8.55, .18, .95, 2.05)] if yaw < 0 else []
            S8.plaster(a, L, .60, DECK + .28, PANELW, [(h[0], .60, .95, 1.63) for h in H], 1.0, "panel", seed=int(L), bump=0, damp=.12)
            S8.plaster(a, L, -.35, .60, "#8E938F", [(h[0], .18, .95, .42) for h in H], 1.0, "panel", seed=int(L) + 1, bump=0, damp=.30, soot=0)
            for k in range(3 if yaw != pi else 5):                                                    # 小裂纹：从板缝、门窗角上岔出来
                u, v = r.uniform(.6, L - .6), r.choice([r.uniform(.7, 1.3), r.uniform(2.8, 3.6)])
                P = [(u, v)]
                for _ in range(6):
                    P.append((P[-1][0] + r.normal(.02, .06), P[-1][1] + r.uniform(.05, .13) * (1 if v < 2 else -1)))
                S8.crack(a, P, .006, "#A3A199"), S8.crack(a, [P[3], (P[3][0] + .09, P[3][1] + .05), (P[3][0] + .15, P[3][1] + .04)], .004, "#A9A79F")
            for k in range(int(L / 1.1)):                                                            # 墙脚返潮、溅上的泥水
                u, w = r.uniform(.3, L - .3), r.uniform(.25, .6)
                t = np.linspace(0, 1, 6)
                top = .60 + .16 * np.sin(t * pi) * r.uniform(.5, 1.3) + r.normal(0, .012, 6)
                V = [(u + (q - .5) * w, -.0045, .60) for q in t] + [(u + (q - .5) * w, -.0045, z) for q, z in zip(t, top)]
                a.put(K.Piece(V, [(i, i + 1, 7 + i, 6 + i) for i in range(5)]).box_uv(), "panel", PANELW, 0, k=[.80] * 6 + [.97] * 6, occ=.2)
            for k in range(int(L / .8)):
                S8.tuft(a, r.uniform(.2, L - .2), -.06, KERB if yaw == 0 else lot(BX0 if yaw < 0 else BX1, 5) - .02, 5, r.uniform(.08, .20))
            a.b(0, L, -.018, 0, .585, .615, "#767E80", "metal", "k", 0, .5)
            n = int(L / .98)
            for i in range(1, n):
                u = L * i / n
                if not any(h[0] - .15 < u < h[0] + 1.1 for h in H):
                    a.b(u - .008, u + .008, -.010, 0, .62, DECK + .27, "#C3C2BA", "metal", "k", 0, .3)
            for k in range(int(L / 1.7)):
                S8.streak(a, r.uniform(.3, L - .3), r.uniform(2.6, 3.9), r.uniform(.05, .14), r.uniform(.8, 2.0), PANELW, r.uniform(.74, .86), "panel", -.004)
            if yaw < 0:
                backlane(a)
            if yaw == pi:                                                                          # 后门：灰铁门、雨篷、门灯、送货的坡
                S8.sidedoor(a, 3.2, .18, .95, 2.05, "#8A9392")
                a.B(3.0, 4.35, -.75, .0, 2.42, 2.48, "#8D9598", "metal", .012)
                S8.lampbox(a, 4.6, 2.2)
                S8.meterbox(a, 6.2, 1.4), S8.meterbox(a, 6.6, 1.4)
                S8.gasset(a, 8.0, -.24, .25, 3)
                a.B(9.6, 10.9, -.36, -.02, .22, 1.75, "#B9BDB6", "paint", .02)                       # 配电箱
                for u in (10.24, 10.26):
                    a.b(u - .003, u + .003, -.364, -.36, .30, 1.68, "#7E8582", "paint", "k", 0)
                a.b(10.30, 10.34, -.375, -.36, .9, 1.05, "#5E6668", "metal", "k", 0)
                for k in range(3):
                    a.b(9.7, 10.1, -.366, -.36, .42 + k * .06, .45 + k * .06, "#7E8582", "paint", "k", 0)
                for u, h in ((12.2, 3.6), (12.42, 3.6), (15.5, 4.0)):
                    S8.pipe(a, [(u, -.06, .15), (u, -.06, h)], "#C9CCC6", .038, 1.2, (0, 1, 0))
    # 压顶：灰铁皮一圈
    t, zc = .16, DECK + .28
    for x0, x1, y0, y1 in ((BX0 - .06, BX1 + .06, -.40, -.16), (BX0 - .06, BX1 + .06, BY1 - .14, BY1 + .06), (BX0 - .06, BX0 + .14, -.16, BY1 - .14), (BX1 - .14, BX1 + .06, -.16, BY1 - .14)):
        along = x1 - x0 > y1 - y0
        n = max(2, int(round((x1 - x0 if along else y1 - y0) / 1.95)))
        for i in range(n):
            q = [(lerp(x0, x1, i / n) + .004, lerp(x0, x1, (i + 1) / n) - .004, y0, y1), (x0, x1, lerp(y0, y1, i / n) + .004, lerp(y0, y1, (i + 1) / n) - .004)][0 if along else 1]
            a.B(*q, zc - (.24 if y0 < -.3 else .05), zc + .12, hexk(GREYM, r.normal(1, .03)), "metal", .018)
    a.b(BX0, BX1, -.36, .0, 3.90, zc - .1, "#6E7678", "metal", "b", 0)


def backlane(a):
    """店西侧那面墙（局部 x 从后墙往前沿，−y 朝外）：后勤门带雨棚和台阶、电表箱、线管、排烟管、水龙头、告示。"""
    r = a.rng
    u0 = 8.55
    S8.sidedoor(a, u0, .18, .95, 2.05, "#8A9392")
    for i, (w, z) in enumerate(((.55, .16),)):
        a.B(u0 - .20, u0 + 1.15, -.62, -.02, LOT - .1, z, "#B5B1A6", "conc", .02)
    T.sheetroof(a, (u0 - .35, -1.05, 2.44), (1, 0, 0), unit(A3(0, 1, .20)), 1.65, 1.08, "#6F8A96", "corr", 4, 2)
    a.put(quad((u0 - .33, 0, 2.62), (u0 + 1.28, 0, 2.62), (u0 + 1.28, -1.03, 2.42), (u0 - .33, -1.03, 2.42)).box_uv(), "metal", "#9DA5A6", 0)
    for x in (u0 - .28, u0 + 1.23):
        a.bar((x, -.02, 2.02), (x, -.98, 2.40), .035, None, "#7E8586", "metal"), a.bar((x, -.98, 2.42), (x, -.02, 2.60), .035, None, "#7E8586", "metal")
    S8.lampbox(a, u0 - .32, 2.0)
    a.B(u0 + 1.18, u0 + 1.32, -.05, 0, 1.32, 1.54, "#D9DAD4", "paint", .008), a.b(u0 + 1.215, u0 + 1.285, -.054, -.05, 1.44, 1.50, "#33393B", "paint", "k", 0), a.b(u0 + 1.235, u0 + 1.265, -.056, -.05, 1.35, 1.38, "#C8503E", "paint", "k", 0)
    S8.paperon(a, "notes", u0 + 1.16, u0 + 1.36, 1.62, 1.88, -.006)
    # 电：总表箱、分表、三根线管上屋顶
    a.B(.35, 1.25, -.34, -.02, .55, 1.95, "#BDC1BA", "paint", .02), a.B(.31, 1.29, -.38, .0, 1.95, 1.99, "#A9ADA6", "metal", .008)
    for x in (.795, .805):
        a.b(x - .003, x + .003, -.344, -.34, .60, 1.90, "#7E8582", "paint", "k", 0)
    a.b(.84, .88, -.355, -.34, 1.2, 1.36, "#5E6668", "metal", "k", 0), a.b(.45, .72, -.343, -.34, 1.55, 1.74, "#E9C04E", "paint", "k", 0), a.b(.50, .67, -.345, -.342, 1.58, 1.66, "#33393B", "paint", "k", 0)
    for k in range(4):
        a.b(.90, 1.18, -.343, -.34, .68 + k * .05, .70 + k * .05, "#7E8582", "paint", "k", 0)
    S8.meterbox(a, 1.62, 1.30, 3.7), S8.meterbox(a, 2.02, 1.30, 3.7)
    for x in (.55, .70):
        a.tube([(x, -.06, 1.98), (x, -.06, 3.95), (x, .10, 4.05)], .022, "#C9CCC6", "metal", 6)
    # 排烟：墙上的防雨罩、方风管贴墙上屋顶，抱箍，管口滴下来的油渍
    a.B(6.55, 7.15, -.46, -.02, 2.35, 2.85, "#AEB3AE", "metal", .02)
    for q in range(4):
        a.b(6.60, 7.10, -.475, -.46, 2.40 + q * .10, 2.45 + q * .10, "#7E8586", "metal", "k", 0)
    a.B(6.66, 7.04, -.40, -.06, 2.85, 4.75, "#B9BEB9", "metal", .02)
    for z in (3.0, 3.6, 4.2):
        a.B(6.62, 7.08, -.43, .0, z, z + .05, "#8E9492", "metal", .008)
    a.put(K.lathe([(.26, 0), (.26, .12), (.40, .14), (.40, .22), (.12, .36), (.001, .37)], 12).move(6.85, -.23, 4.74), "metal", "#A3A8A4", 0, smooth=True)
    for q in range(4):
        S8.streak(a, 6.62 + q * .15, 2.34, .07, r.uniform(.6, 1.3), PANELW, .66, "panel", -.0048, (1.0, .93, .80))
    # 水龙头、水桶、卷着的软管
    a.tube([(4.35, -.03, .1), (4.35, -.03, .78), (4.35, -.10, .80), (4.35, -.14, .72)], .014, "#C9CECC", "metal", 6), a.b(4.32, 4.38, -.08, -.04, .80, .86, "#3F7FB0", "paint", "", 0)
    for k in range(4):
        t = np.linspace(0, TAU, 15)
        a.tube(np.stack([4.72 + .19 * np.cos(t), np.full(15, -.06 - .022 * k), .78 + .19 * np.sin(t)], 1), .012, "#4F9A6C", "paint", 4, False)
    a.b(4.68, 4.76, -.15, 0, .94, .97, "#7E8586", "metal", "", 0)
    a.put(K.lathe([(.11, 0), (.145, .24), (.15, .24), (.13, .235)], 12).move(4.36, -.22, LOT), "paint", "#3F7FB0", 0, smooth=True)
    S8.outdoor(a, 3.3, -.34, LOT, 0, "#D6D4C8", True, 2.2)


UNITS = ((-9.6, 8.4), (-7.9, 8.4), (3.2, 8.8), (4.9, 8.8))                       # 屋顶外机


def rooftop(a):
    """屋面：灰绿的防水层，一幅幅的缝和积水印；外机、风管、排气帽、管线、检修口、天线，靠后摆，正面看不见。"""
    r = a.rng
    x0, x1, y0, y1 = BX0 + .1, BX1 - .1, -.2, BY1 - .1
    grid(a, np.linspace(x0, x1, 11), np.linspace(y0, y1, 7), lambda x, y: DECK, "conc", "#8FA096", lambda x, y: 1 + .08 * np.sin(x * .9 + 1) * np.sin(y * .7) + .04 * np.sin(x * 2.3 - y))
    for P in ([(x0, y0), (x1, y0)], [(x1, y0), (x1, y1)], [(x1, y1), (x0, y1)], [(x0, y1), (x0, y0)]):                 # 女儿墙里侧
        (u0, v0), (u1, v1) = P
        a.put(quad((u1, v1, DECK), (u0, v0, DECK), (u0, v0, DECK + .30), (u1, v1, DECK + .30)).box_uv(), "conc", "#A3AFA6", 0)
    for i in range(1, 10):
        x = lerp(x0, x1, i / 10)
        a.b(x - .05, x + .05, y0 + .02, y1 - .02, DECK, DECK + .008, "#9FAFA4", "conc", "b", .03, .5)
    for x, y, q in ((-10.4, 1.6, .9), (-2.4, 4.6, 1.3), (4.2, 2.0, .8), (-6.0, 10.4, .7)):            # 积水干掉的印子
        t = np.arange(11) * TAU / 11
        k = 1 + .18 * np.sin(2 * t + x) + .10 * np.sin(3 * t + y)
        a.put(K.Piece([(x + q * f * cos(s), y + q * .6 * f * sin(s), DECK + .010) for s, f in zip(t, k)], [tuple(range(11))]).box_uv(), "conc", "#7F8E84", 0, occ=.2)
    for i, (x, y) in enumerate(UNITS):                                                              # 商用外机：两只大风扇朝上
        for s in (-.62, .62):
            for v in (-.38, .38):
                a.b(x + s - .05, x + s + .05, y + v - .05, y + v + .05, DECK, DECK + .22, "#7E8582", "metal", "b", 0)
        a.B(x - .74, x + .74, y - .46, y + .46, DECK + .20, DECK + .26, "#8E9492", "metal", .01)
        a.B(x - .70, x + .70, y - .42, y + .42, DECK + .26, DECK + 1.16, hexk("#D6D4C8", r.normal(1, .03)), "paint", .03)
        for s in (-.34, .34):
            a.put(K.lathe([(.29, 0), (.30, .05), (.28, .06)], 16).move(x + s, y, DECK + 1.15), "paint", "#C2C0B4", 0, smooth=True)
            a.put(T.disc((x + s, y, DECK + 1.165), .28, 16, "z"), "paint", "#474C4E", 0, occ=.3)
            for q in range(4):
                t = q * pi / 4
                a.bar((x + s - .27 * cos(t), y - .27 * sin(t), DECK + 1.20), (x + s + .27 * cos(t), y + .27 * sin(t), DECK + 1.20), .012, .008, "#B9BDB6", "metal", caps=False)
        for q in range(7):
            a.b(x - .64, x + .64, y - .428, y - .42, DECK + .36 + q * .10, DECK + .40 + q * .10, "#9B9A8F", "paint", "k", 0)
            a.b(x - .64, x + .64, y + .42, y + .428, DECK + .36 + q * .10, DECK + .40 + q * .10, "#9B9A8F", "paint", "f", 0)
        a.tube([(x + .70, y, DECK + .5), (x + .92, y, DECK + .45), (x + .95, y, DECK + .12), (x + .95, y + 1.6, DECK + .12)], .05, "#D9D2BE", "cloth", 7)
    a.B(-1.8, -.4, 7.4, 8.8, DECK, DECK + .55, "#B9BDB6", "metal", .02)                             # 排风机房和帽子
    a.put(K.lathe([(.34, 0), (.34, .30), (.50, .32), (.50, .42), (.20, .62), (.001, .64)], 14).move(-1.1, 8.1, DECK + .54), "metal", "#A3A8A4", 0, smooth=True)
    a.b(-.4, 1.9, 7.8, 8.4, DECK + .12, DECK + .52, "#AEB3AE", "metal", "", .02, .4)
    for x in (.3, 1.2):
        a.b(x - .02, x + .02, 7.77, 8.43, DECK, DECK + .55, "#8E9492", "metal", "", 0)
    for x, y in ((-11.6, 5.4), (5.9, 5.0), (-3.6, 10.6)):                                            # 弯头排气管
        a.tube([(x, y, DECK), (x, y, DECK + .42), (x, y - .06, DECK + .52), (x, y - .18, DECK + .54), (x, y - .26, DECK + .46)], .06, "#B4B8B2", "metal", 8)
        a.put(K.lathe([(.12, 0), (.10, .05), (.062, .07)], 9).move(x, y, DECK), "metal", "#8E9492", 0, smooth=True)
    a.B(-12.4, -11.6, 9.8, 10.6, DECK, DECK + .22, "#8E9492", "metal", .02)                           # 检修口
    a.b(-12.02, -11.98, 9.79, 9.80, DECK + .08, DECK + .14, "#5E6668", "metal", "k", 0)
    T.dish(a, 6.2, 10.6, DECK, pi * .8)                                                              # 天线
    a.tube([(-9.0, 11.3, DECK + .10), (-2.0, 11.3, DECK + .10), (-1.1, 10.6, DECK + .10), (-1.1, 8.8, DECK + .10)], .035, "#C9C4B2", "metal", 6)
    for x in np.arange(-8.6, -2, 1.3):
        a.b(x - .08, x + .08, 11.2, 11.4, DECK, DECK + .07, "#A5A196", "conc", "b", 0)


# ============================================================================ 店里
IX0, IX1, IY0, IY1 = BX0 + .16, BX1 - .16, .14, 9.60                            # 卖场四至；后面是仓库
GOND = (-2.3, -.2, 1.9, 4.0)                                                    # 四列货架的中线
GY0, GY1 = 3.0, 7.2


def pack_(a, n, x0, x1, y0, y1, z0, z1, sides=""):
    """一件包装：正面贴画，顶上取画的上沿那一条；露在外头的侧面（sides 里的 l、r）取边上那一条。"""
    front(a, GOODS, n, x0, x1, z0, z1, y0, "kgoodsin", occ=.25)
    pic(a, GOODS, n, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], "kgoodsin", (.1, .90, .9, .97), occ=.4)
    if "l" in sides:
        pic(a, GOODS, n, [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], "kgoodsin", (.02, .02, .12, .98), occ=.4)
    if "r" in sides:
        pic(a, GOODS, n, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], "kgoodsin", (.88, .02, .98, .98), occ=.4)


SIZE = {0: (.170, .225), 1: (.120, .115), 2: (.110, .170), 3: (.130, .115), 5: (.150, .200), 6: (.215, .285), 7: (.225, .075)}     # 每种货的宽、高


def rowof(a, row, x0, x1, y, z, seed=0, deep=.10, hmax=9.0):
    """一层货：同一种摆两三件再换，偶尔卖空一格。"""
    r, (w, h) = a.rng, SIZE[row]
    m = int((x1 - x0) / w + 1e-6)
    x0 += (x1 - x0 - m * w) / 2
    full = [r.random() > .05 for _ in range(m)]
    H = [min(h * r.uniform(.94, 1.04), hmax) for _ in range(m)]
    for q in range(m):
        if not full[q]:
            continue
        i, d, x = seed + q, r.uniform(0, .02), x0 + q * w
        s = ("l" if q == 0 or not full[q - 1] or H[q - 1] < H[q] - .03 else "") + ("r" if q == m - 1 or not full[q + 1] or H[q + 1] < H[q] - .03 else "")
        pack_(a, "g%d%d" % (row, (i // 2 + seed) % 8), x + .006, x + w - .006, y + d, y + d + deep, z, z + H[q], s)


def bottles(a, x0, x1, y, z, seed=0, h=.225):
    """一排饮料瓶：前半圈，瓶肩收进去。"""
    w, i = .082, seed
    x = x0
    g = np.linspace(-1.35, 1.35, 4)
    while x + w <= x1 + 1e-6:
        n, q = "g4%d" % ((i // 3 + seed) % 8), .035
        rr = ((q, 0), (q, h * .62), (q * .45, h * .86), (q * .48, h))
        V = [(x + w / 2 + p * sin(t), y - p * cos(t), z + zz) for p, zz in rr for t in g]
        F = [(j * 4 + k, j * 4 + k + 1, j * 4 + 5 + k, j * 4 + 4 + k) for j in range(3) for k in range(3)]
        uv = GOODS.uv(n, [((k + u) / 3, lerp(rr[j][1], rr[j + 1][1], v) / h) for j in range(3) for k in range(3) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))])
        a.put(K.Piece(V, F, None, uv), "kgoodsin", "#FFFFFF", 0, smooth=True, occ=.25)
        x += w
        i += 1


def halo(a, x0, x1, y0, y1, z, col, mat="conc", w=.26, k=.52):
    """家具脚下的软影：底下一片暗，往外一圈淡到和地面同色。"""
    V = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0 - w * .45, y0 - w * .45), (x1 + w * .45, y0 - w * .45), (x1 + w * .45, y1 + w * .45), (x0 - w * .45, y1 + w * .45), (x0 - w, y0 - w), (x1 + w, y0 - w), (x1 + w, y1 + w), (x0 - w, y1 + w)]
    F = [(0, 1, 2, 3)] + [(4 * j + 4 + i, 4 * j + 4 + (i + 1) % 4, 4 * j + (i + 1) % 4, 4 * j + i) for j in range(2) for i in range(4)]
    a.put(K.Piece([(*p, z) for p in V], F).box_uv(), mat, col, 0, k=[k] * 4 + [lerp(k, .96, .62)] * 4 + [.96] * 4, occ=.05)


def backing(a, x0, x1, y, z0, z1, col, top=.58, low=.82, mat="conc"):
    """一格层板后面的背板：上沿压在上一层底下，最暗；下沿被货挡着，也暗一点。朝 −y。"""
    zm = lerp(z0, z1, .45)
    V = [(x, y, z) for z in (z0, zm, z1) for x in (x0, x1)]
    a.put(K.Piece(V, [(0, 1, 3, 2), (2, 3, 5, 4)]).box_uv(), mat, col, 0, k=[low, low, .98, .98, top, top], occ=.2)


def rail(a, x0, x1, y, z):
    u = a.rng.uniform(0, .5)
    front(a, SIGN, "rail", x0, x1, z - .034, z + .006, y, "ksignin", (u, 0, min(1, u + (x1 - x0) / 5.2), 1), occ=.15)


def gondola(a, k):
    """双面货架：底座、背板、四层搁板，两头各一组堆头。k 决定摆什么。"""
    L = GY1 - GY0
    kinds = ((0, 0, 0, 2, 2), (1, 1, 1, 2, 3), (5, 5, 2, 5, 2), (3, 3, 3, 1, 2))[k % 4], ((2, 0, 0, 2, 1), (0, 1, 1, 1, 2), (5, 2, 5, 5, 2), (1, 2, 3, 1, 2))[k % 4]
    a.B(-.40, .40, -L / 2, L / 2, 0, .12, "#7E8586", "metal", .012)
    a.b(-.010, .010, -L / 2, L / 2, .12, 1.52, "#ECEDE4", "conc", "blr", 0)
    halo(a, -.40, .40, -L / 2 - .36, L / 2 + .36, .0035, FLOORC)
    for e in (-L / 2, L / 2):
        a.b(-.03, .03, e - .02, e + .02, .1, 1.55, "#C9CFCC", "metal", "b", 0)
    for s, kd in zip((-1, 1), kinds):
        with a.at((0, 0, 0), s * pi / 2):                                         # 面朝 ±x：局部 x 沿货架，−y 朝过道
            tiers = ((.13, .39), (.45, .36), (.77, .33), (1.03, .31), (1.27, .29))
            for j, (z, d) in enumerate(tiers):
                backing(a, -L / 2, L / 2, -.012, z, tiers[j + 1][0] - .02 if j < 4 else 1.52, "#ECEDE4", .56 if j < 4 else 1.0, .70)
                a.b(-L / 2, L / 2, -d, -.014, z - .022, z, "#F1F3EE", "metal", "bk", 0, .5)
                rail(a, -L / 2, L / 2, -d - .003, z)
                rowof(a, kd[j], -L / 2 + .02, L / 2 - .02, -d + .03, z + .002, k * 3 + j * 5 + (s > 0), .16, .235)
    for e in (-1, 1):                                                              # 两头的堆头
        with a.at((0, e * (L / 2 + .02), 0), 0 if e < 0 else pi):
            a.B(-.42, .42, -.34, 0, 0, .10, "#7E8586", "metal", .01)
            a.b(-.42, .42, -.03, 0, .1, 1.5, "#F1F2EA", "conc", "b", 0)
            for j, (z, row) in enumerate(((.11, 5 if e < 0 else 1), (.48, 0), (.86, 2 if e < 0 else 0))):
                backing(a, -.41, .41, -.033, z, (.46, .84, 1.18)[j], "#F1F2EA", .60, .72)
                a.b(-.42, .42, -.32 + j * .02, 0, z - .02, z, "#F1F3EE", "metal", "bk", 0, .5)
                rail(a, -.42, .42, -.324 + j * .02, z)
                rowof(a, row, -.40, .40, -.30 + j * .02, z + .002, k * 2 + j * 3, .18, .32)
            front(a, SIGN, ("p_ice", "p_rice", "p_cake", "p_coffee")[(k + (e > 0)) % 4], -.20, .20, 1.20, 1.75, -.034, "ksignin")
            a.b(-.215, .215, -.032, -.020, 1.185, 1.765, "#F1F3EE", "paint", "", 0)


def fridge(a, x0, x1, y, n):
    """后墙一排饮料冷柜：玻璃门、灯箱额头、五层瓶子。y 是门面。"""
    w = (x1 - x0) / n
    a.b(x0, x1, y + .02, y + .10, FL, FL + .22, "#4B5254", "metal", "k", 0)
    a.b(x0, x1, y, y + .30, 2.18, 2.52, BLUE, "paint", "k", 0)
    for i in range(int((x1 - x0) / 1.9)):
        front(a, SIGN, "band", x0 + .05 + i * 1.9, x0 + 1.9 + i * 1.9, 2.22, 2.48, y - .003, "ksignin", (.02, .1, .98, .9), occ=.1)
    halo(a, x0, x1, y, y + .5, FL + .0035, FLOORC)
    for j in range(5):
        backing(a, x0, x1, y + .62, FL + .24 + j * .335, min(FL + .56 + j * .335, 2.18), "#E9F0EE", .66, .78)
    a.put(quad((x0, y + .02, FL + .22), (x1, y + .02, FL + .22), (x1, y + .62, FL + .22), (x0, y + .62, FL + .22)).box_uv(), "paint", "#C9D3D0", 0, occ=.2)
    for i in range(n):
        u = x0 + i * w
        for j in range(5):
            z = FL + .26 + j * .335
            a.b(u + .03, u + w - .03, y + .10, y + .60, z - .014, z, "#D9DFDC", "metal", "bklr", 0, .4)
            rail(a, u + .03, u + w - .03, y + .096, z)
            bottles(a, u + .04, u + w - .03, y + .17, z, i * 2 + j * 3, (.235, .225, .235, .20, .21)[j])
        for p, q, z0, z1 in ((u, u + .035, FL + .22, 2.18), (u + w - .035, u + w, FL + .22, 2.18), (u + .035, u + w - .035, FL + .22, FL + .27), (u + .035, u + w - .035, 2.12, 2.18)):
            a.b(p, q, y - .012, y + .03, z0, z1, "#8E9698", "metal", "k" if q - p < .1 else "", 0, .5)
        a.bar((u + w - .07 if i % 2 == 0 else u + .07, y - .045, 1.0), (u + w - .07 if i % 2 == 0 else u + .07, y - .045, 1.5), .022, None, "#D6DBD9", "metal", up=(0, 1, 0))
        S8.glints(a, u + .08, u + w - .08, .6, 2.0, y + .004, 1, "#DCE9E8", i)
        a.b(u + .05, u + w - .05, y + .10, y + .13, 2.10, 2.13, "#FFFFFF", "paint", "t", 0)


def open_case(a, L, kinds, seed=0, H=1.92):
    """敞开的冷藏架（便当、乳品、甜点），一层层往里退。局部 −y 朝外，背靠 y=0。"""
    a.B(0, L, -.80, 0, 0, .30, "#5E6668", "metal", .02)
    a.b(0, L, -.80, -.78, .30, .44, "#E9ECE8", "paint", "k", 0)
    a.b(0, L, -.05, 0, .30, H, "#EDF1EE", "conc", "k", 0)
    a.B(0, L, -.62, 0, H, H + .22, "#E9ECE8", "paint", .02)
    front(a, SIGN, "band", 0, L, H + .02, H + .19, -.623, "ksignin", (.02, .2, .98, .8), occ=.1)
    a.b(.04, L - .04, -.52, -.46, H - .03, H, "#FFFFFF", "paint", "t", 0)
    for x in (0, L):
        P = [(x, -.80, .30), (x, -.80, .46), (x, -.52, 1.0), (x, -.52, H), (x, 0, H), (x, 0, .30)]
        for Q in (P, P[::-1]):
            a.put(K.Piece([(q[0] + (.004 if (Q is P) else -.004), *q[1:]) for q in Q], [tuple(range(6))]).box_uv(), "paint", "#DDE2DE", 0)
    halo(a, 0, L, -.80, .3, .0035, FLOORC)
    for j, (z, d) in enumerate(((.36, .74), (.70, .58), (1.02, .52), (1.32, .48), (1.60, .44))):
        backing(a, .02, L - .02, -.054, z, (.68, 1.0, 1.30, 1.58, 1.92)[j], "#EDF1EE", .62, .72)
        a.b(.02, L - .02, -d, -.05, z - .018, z, "#E3E8E5", "metal", "bk", 0, .5)
        rail(a, .02, L - .02, -d - .003, z)
        row = kinds[j % len(kinds)]
        if row == 4:
            bottles(a, .05, L - .04, -d + .06, z, seed + j, .22)
        else:
            rowof(a, row, .05, L - .04, -d + .03, z + .002, seed + j * 3, .20, .28)
            if row == 7:
                rowof(a, row, .05, L - .04, -d + .05, z + .080, seed + j * 3 + 1, .18, .28)


FLOORC = "#E6E4DA"


def counter(a):
    """收银台一线：台面、两台收银机、关东煮、热食柜、咖啡机；身后是烟柜和微波炉。"""
    x0, x1, y0, y1 = -9.95, -9.25, 1.9, 7.9
    a.B(x0, x1, y0, y1, FL, FL + .92, "#E9E6DC", "paint", .02)
    halo(a, x0, x1, y0, y1, FL + .0035, FLOORC, w=.32)
    with a.at((x1, y0, FL), pi / 2):                                               # 正面：踢脚、一块块白烤漆板、一条蓝线和店标、下面一排货钩和提篮架
        L = y1 - y0
        a.b(0, L, -.010, 0, 0, .10, "#4B5254", "metal", "k", 0)
        n = 6
        for i in range(n):
            u, v = lerp(.02, L - .02, i / n) + .006, lerp(.02, L - .02, (i + 1) / n) - .006
            a.slab(u, v, -.024, 0, .12, .60, hexk("#EDEBE2", a.rng.normal(1, .015)), "paint", .006)
            a.slab(u, v, -.024, 0, .612, .70, hexk("#2C5FAE", a.rng.normal(1, .03)), "paint", .005)
            a.slab(u, v, -.024, 0, .712, .88, hexk("#EDEBE2", a.rng.normal(1, .015)), "paint", .006)
        front(a, SIGN, "logo", 2.55, 3.55, .725, .868, -.0265, "ksignin", occ=.1)
        for i, (u, n_) in enumerate(((.30, "p_rice"), (1.02, "p_coffee"), (4.00, "p_cake"), (4.78, "p_ice"), (5.42, "p_udon"))):      # 贴着的小海报
            front(a, SIGN, n_, u, u + .34, .13, .585, -.0275, "ksignin", occ=.1)
            for e in (u + .03, u + .31):
                a.b(e - .02, e + .02, -.029, -.027, .565, .60, "#E9DDB4", "paint", "k", 0)
        for u in (1.75, 4.45):                                                      # 价签卡
            front(a, SIGN, "card", u, u + .22, .745, .835, -.0268, "ksignin", occ=.1)
    a.B(x0 - .04, x1 + .05, y0 - .03, y1 + .03, FL + .92, FL + .965, "#D3CDBE", "paint", .015)
    z = FL + .965
    for y in (3.3, 5.0):                                                           # 收银机：客显、屏幕、扫码枪、读卡器
        with a.at((-9.62, y, z), -pi / 2):
            a.B(-.24, .24, -.20, .22, 0, .10, "#3E4548", "paint", .012)
            a.B(-.03, .03, -.02, .04, .10, .26, "#3E4548", "paint", .008)
            a.B(-.20, .20, -.02, .02, .22, .50, "#33393B", "paint", .012)
            front(a, SIGN, "panel", -.18, .18, .24, .48, -.024, "ksignin", (.06, .38, .54, .94), occ=.1)
            a.b(-.10, .10, .021, .03, .30, .42, "#8FC4DA", "paint", "f", 0)
            a.B(.34, .46, .10, .24, 0, .14, "#4B5356", "paint", .01), a.b(.36, .44, .12, .20, .14, .146, "#8FCB9B", "paint", "b", 0)
            a.B(-.52, -.36, .02, .22, 0, .03, "#2F62A8", "paint", .006)
            for k in range(3):
                a.put(K.lathe([(.011, 0), (.011, .004), (.001, .005)], 7).move(-.48 + k * .035, .10 + .02 * (k % 2), .032), "metal", (S8.BRASS, "#C9CECC")[k % 2], 0, smooth=True)
            a.B(-.05, .20, .06, .20, .10, .16, "#5E6668", "paint", .01), a.b(-.02, .17, .20, .204, .105, .15, "#8FCB9B", "paint", "f", 0)      # 客显
            a.tube([(.28, .12, .02), (.30, .14, .10), (.29, .10, .17)], .018, "#33393B", "paint", 6), a.b(.255, .325, .06, .13, .16, .20, "#33393B", "paint", "", 0)            # 扫码枪
    with a.at((-9.60, 2.45, z), pi / 2):                                           # 关东煮
        a.B(-.42, .42, -.28, .28, 0, .16, "#C9CECC", "metal", .012)
        pic(a, SIGN, "oden", [(-.38, -.24, .166), (.38, -.24, .166), (.38, .24, .166), (-.38, .24, .166)], "ksignin", occ=.1)
        for x in (-.41, .41):
            for y in (-.27, .27):
                a.bar((x, y, .16), (x, y, .46), .014, None, "#C9CECC", "metal", up=(0, 1, 0))
        a.b(-.43, .43, -.29, .29, .46, .475, "#DDE6E4", "metal", "", 0, .5)
        front(a, SIGN, "f_oden", -.36, -.10, .50, .92, -.30, "ksignin", (0, .28, 1, 1), occ=.1)
        a.b(-.375, -.085, -.298, -.285, .475, .935, "#B98A52", "wood", "", 0)
    with a.at((-9.60, 6.3, z), pi / 2):                                            # 热食柜：玻璃罩里三层炸物
        a.B(-.45, .45, -.24, .24, 0, .08, "#C8382E", "paint", .01)
        for q in (-.44, .44):
            a.b(q - .012, q + .012, -.24, .24, .08, .62, "#D6DBD9", "metal", "", 0, .5)
        a.B(-.46, .46, -.25, .25, .62, .72, "#C8382E", "paint", .012)
        front(a, SIGN, "door", -.44, .44, .635, .705, -.254, "ksignin", (.30, 0, .85, 1), occ=.1)
        a.b(-.43, .43, -.16, -.12, .60, .62, "#FFFFFF", "paint", "t", 0)
        for j in range(3):
            zz = .10 + j * .17
            a.b(-.43, .43, -.22, .22, zz - .008, zz, "#C9CECC", "metal", "b", 0, .5)
            for i in range(7):
                x = -.36 + i * .12
                a.orb(x + a.rng.uniform(-.01, .01), -.10 + .16 * ((i + j) % 2), zz + .03, .046, .060, .032, ("#C98A4A", "#B9743A", "#D9A05A")[(i // 2 + j) % 3], "paint", 7, 4)
    with a.at((-9.60, 6.3, z), pi / 2):
        for j in range(3):                                                          # 每层两张价签、一把夹子
            for u in (-.30, .12):
                front(a, SIGN, "card", u, u + .13, .085 + j * .17, .135 + j * .17, -.243, "ksignin", occ=.1)
        a.tube([(.36, -.20, .10), (.33, -.23, .16), (.26, -.23, .17)], .007, "#D6DBD9", "metal", 4)
    with a.at((-9.60, 2.45, z), pi / 2):
        for u in (-.16, .20):
            a.tube([(u, .02, .17), (u + .02, -.02, .30), (u + .03, -.10, .36)], .008, "#C9CECC", "metal", 5)
        for k in range(4):
            a.put(K.lathe([(.045, 0), (.062, .085), (.058, .085)], 10).move(.52, .10, .03 * k), "paint", "#F6F1E2", 0, smooth=True)
        for u in (-.30, .0, .24):
            front(a, SIGN, "card", u, u + .13, .05, .10, -.283, "ksignin", occ=.1)
    with a.at((-9.60, 7.35, z), pi / 2):                                           # 咖啡机两台
        for x in (-.26, .20):
            a.B(x - .19, x + .19, -.18, .22, 0, .62, "#3A3F42", "paint", .02)
            front(a, SIGN, "panel", x - .15, x + .15, .36, .56, -.184, "ksignin", occ=.1)
            a.b(x - .10, x + .10, -.182, -.10, .06, .28, "#23282A", "paint", "k", 0)
            a.put(K.lathe([(.032, 0), (.042, .10), (.040, .10)], 9).move(x, -.16, .06), "paint", "#F6F1E2", 0, smooth=True)
    with a.at((-9.52, 4.15, z), pi / 2):                                            # 两台收银机之间：募捐箱、抽奖筒、棒糖罐、小盆栽
        a.b(-.12, .06, -.10, .06, 0, .02, "#C9CECC", "metal", "b", 0)
        front(a, SIGN, "coins", -.11, .05, .02, .20, -.092, "ksignin", occ=.1), front(a, SIGN, "coins", -.11, .05, .02, .20, .052, "ksignin", back=True, occ=.1)
        for u in (-.115, .055):
            a.b(u - .004, u + .004, -.095, .055, .02, .205, "#DDE6E4", "paint", "b", 0)
        a.b(-.12, .06, -.10, .06, .20, .215, "#C8382E", "paint", "", 0), a.b(-.055, -.005, -.025, -.015, .215, .217, "#23282A", "paint", "b", 0)
        a.put(K.lathe([(.07, 0), (.075, .01), (.075, .15), (.06, .155)], 12).move(.20, -.02, 0), "paint", "#F3EDDA", 0, smooth=True)
        for k in range(9):
            t = k * 2.4
            q = A3(.20 + .035 * cos(t), -.02 + .035 * sin(t), .14)
            a.tube([q, q + [.018 * cos(t), .018 * sin(t), .10]], .004, "#F6F1E2", "paint", 4), a.orb(*(q + [.02 * cos(t), .02 * sin(t), .12]), .020, .020, .020, PAL[(k * 5) % 12], "paint", 6, 4)
    with a.at((x1 + .06, 4.15, FL), pi / 2):                                          # 台前小架子：口香糖
        a.b(-.55, .55, -.22, 0, .0, .10, "#7E8586", "metal", "", 0)
        for j, z_ in enumerate((.30, .56, .80)):
            a.b(-.55, .55, -.22 + j * .04, 0, z_ - .015, z_, "#C9CECC", "metal", "", 0, .5)
            rowof(a, 2, -.52, .52, -.20 + j * .04, z_, j * 2, .10, .20)
            rail(a, -.55, .55, -.223 + j * .04, z_)
        for x in (-.54, .54):
            a.b(x - .01, x + .01, -.03, 0, .1, .98, "#C9CECC", "metal", "", 0)
    with a.at((IX0, 5.0, FL), pi / 2):                                             # 身后靠墙：柜子、微波炉、烟柜
        a.B(-3.0, 3.0, -.48, 0, 0, .90, "#D9DCD6", "paint", .015)
        for i in range(8):
            a.slab(-2.96 + i * .74, -2.26 + i * .74, -.492, -.48, .10, .84, "#E9EBE6", "paint", .008)
        for x in (-2.3, -1.6):
            a.B(x - .27, x + .27, -.42, -.04, .90, 1.24, "#4B5356", "paint", .012), a.b(x - .24, x + .12, -.426, -.42, .94, 1.20, "#23282A", "paint", "k", 0), a.b(x + .15, x + .25, -.426, -.42, .94, 1.20, "#8E9698", "metal", "k", 0)
        for i in range(3):
            front(a, SIGN, "smoke", -1.0 + i * 1.12, .08 + i * 1.12, 1.35, 2.15, -.26, "ksignin", occ=.15)
        a.B(-1.06, 2.36, -.255, 0, 1.30, 2.20, "#C9CEC9", "paint", .012)
        for i, n_ in enumerate(("b_chicken", "b_bun", "b_coffee", "b_chicken", "b_coffee")):                  # 柜台上方一排灯片菜单
            u = -2.95 + i * 1.18
            a.B(u, u + 1.12, -.16, -.06, 2.28, 2.86, "#C9CECC", "metal", .012), front(a, SIGN, n_, u + .02, u + 1.10, 2.30, 2.84, -.164, "ksignin", occ=.05)
            for e in (u + .2, u + .9):
                a.bar((e, -.11, 2.86), (e, -.11, CEIL), .014, None, "#8E9698", "metal", up=(0, 1, 0))


def rack(a, x0, x1):
    """靠窗的杂志架：三层斜放，封面朝店里（+y）。"""
    with a.at((x1, .50, FL), pi):
        L = x1 - x0
        a.B(0, L, -.34, .02, 0, .30, "#7E8586", "metal", .012)
        a.b(0, L, -.0, .03, .30, 1.20, "#8E9698", "metal", "b", 0)
        with a.at((L, .03, 0), pi):                                                # 朝窗外那一面：深灰底，贴着一排画，窗台上摞着日用品
            for i, n_ in enumerate(("p_ice", "p_coffee", "p_udon", "p_rice", "p_fuji", "p_cake", "p_coffee")):
                u = .22 + i * .93
                front(a, SIGN, n_, u, u + .50, .42, 1.10, -.006, "ksignin", occ=.1)
            a.b(0, L, -.29, -.004, 0, .27, "#C9CECC", "metal", "kb", 0, .5)
            rowof(a, 5, .05, L - .05, -.25, .272, 2, .16, .20)
        for j, (z, y) in enumerate(((.30, -.34), (.60, -.22), (.90, -.10))):
            a.b(0, L, y - .015, y + .10, z - .015, z, "#D9DDD9", "metal", "", 0, .5)
            a.b(0, L, y - .02, y - .012, z, z + .05, "#D9DDD9", "metal", "", 0, .5)
            x, i = .03, j * 3
            while x + .22 < L:
                n = "g6%d" % ((i + j) % 8)
                h = .29 * a.rng.uniform(.95, 1.03)
                P = [(x + .004, y - .004, z + .004), (x + .214, y - .004, z + .004), (x + .214, y + .075, z + h), (x + .004, y + .075, z + h)]
                pic(a, GOODS, n, P, "kgoodsin", occ=.2)
                x += .222
                i += 1
        for e in (0, L):
            a.b(e - .012, e + .012, -.34, .02, 0, 1.22, "#8E9698", "metal", "", 0, .5)


def fixtures(a):
    """天花和地上的零碎：排队脚印、杂志架前的地贴、吊旗、监视镜、摄像头、出口牌、喇叭、喷淋头、店门里的回收箱。"""
    r = a.rng
    for x, y in ((-8.45, 3.3), (-8.45, 5.0), (-7.75, 3.3)):
        t = np.arange(18) * TAU / 18
        a.put(K.Piece([(x + .19 * cos(u), y + .19 * sin(u), FL + .004) for u in t], [tuple(range(18))], None, SIGN.uv("foot", [(.5 + .5 * sin(u), .5 - .5 * cos(u)) for u in t])), "ksignin", "#FFFFFF", 0, occ=.1)
    for i, x in enumerate((-.9, 1.5, 3.9)):                                            # 杂志架前：贴在地上的广告
        P = [(x - .42, 1.18, FL + .004), (x + .42, 1.18, FL + .004), (x + .42, 1.72, FL + .004), (x - .42, 1.72, FL + .004)]
        pic(a, SIGN, ("b_coffee", "b_bun", "b_chicken")[i], P[2:] + P[:2], "ksignin", occ=.1)
    for i in range(6):                                                                # 吊旗：过道上方一对对，细线吊着，微微转着
        for j, y in enumerate((3.4, 6.2)):
            x, w = (-5.0, -1.25, .85, 2.95, 5.2, -7.6)[i], r.uniform(-.25, .25)
            n_ = ("p_ice", "p_cake", "p_rice", "p_udon", "p_coffee", "p_fuji")[(i * 2 + j) % 6]
            with a.at((x, y, 0), w):
                for back in (False, True):
                    front(a, SIGN, n_, -.17, .17, 2.28, 2.74, .003 if back else -.003, "ksignin", back=back, occ=.1)
                a.b(-.18, .18, -.005, .005, 2.735, 2.75, "#C9CECC", "metal", "", 0)
                for u in (-.15, .15):
                    a.bar((u, 0, 2.75), (u, 0, CEIL), .004, None, "#8E9698", "metal", up=(0, 1, 0), caps=False)
    for x, y, w in ((IX1 - .12, IY0 + .25, pi * .75), (-3.6, IY1 - .72, pi * .25)):         # 墙角的监视镜
        with a.at((x, y, 2.62), R=K.rot(.35, 0, w)):
            a.put(K.lathe([(.001, .12), (.10, .105), (.19, .055), (.24, 0)][::-1], 18).turn(pi / 2, 0, 0), "metal", "#A9C3CB", 0, smooth=True), a.put(K.lathe([(.24, -.01), (.262, 0), (.24, .012)], 18).turn(pi / 2, 0, 0), "paint", "#D9622E", 0, smooth=True)
    for x, y in ((-7.0, 2.0), (2.95, 4.9), (-10.8, 7.9)):                                  # 半球摄像头
        a.put(K.lathe([(.001, -.085), (.045, -.07), (.065, -.03), (.07, 0)], 12).move(x, y, CEIL), "paint", "#23282A", 0, smooth=True), a.put(K.lathe([(.085, -.02), (.09, 0)], 12).move(x, y, CEIL), "paint", "#E3E5DE", 0, smooth=True)
    a.B(-5.2, -4.4, .30, .40, 2.52, 2.86, "#E3E5DE", "paint", .012), front(a, SIGN, "exit", -5.18, -4.42, 2.54, 2.84, .402, "ksignin", back=True, occ=.05)
    for x, y in ((-3.6, 5.0), (3.4, 5.6), (-8.0, 5.6)):
        a.put(K.lathe([(.10, -.006), (.11, 0)], 14).move(x, y, CEIL), "paint", "#C3C7C0", 0, smooth=True)
    for x in (-11.0, -6.0, -1.0, 4.0):
        for y in (2.2, 6.2):
            a.put(K.lathe([(.012, -.07), (.030, -.055), (.012, -.05), (.012, -.01), (.035, 0)], 8).move(x, y, CEIL), "metal", "#C9A24C", 0, smooth=True)
    with a.at((-6.95, 1.30, FL), pi / 2):                                               # 门里的回收箱
        a.B(-.42, .42, -.20, .20, 0, .92, "#DDE0DA", "paint", .02), halo(a, -.42, .42, -.20, .20, .0035, FLOORC)
        for i in range(2):
            u = -.21 + i * .42
            front(a, SIGN, "bins", u - .17, u + .17, .72, .86, -.203, "ksignin", (i / 4 + .01, .04, (i + 1) / 4 - .01, .96), occ=.1)
            a.put(K.lathe([(.085, 0), (.09, .012), (.075, .016)], 14).turn(pi / 2, 0, 0).move(u, -.20, .56), "paint", "#4B5254", 0, smooth=True), a.put(T.disc((u, -.203, .56), .075, 12), "paint", "#1E2325", 0, occ=.1)
            a.puff(u - .06, u + .05, -.235, -.19, .50, .56, "#E9EEF0", "paint", 1)


def interior(a):
    """地砖、墙、天花、灯管、货架、冷柜、收银台、杂志架、取款机、复印机、伞架。"""
    r = a.rng
    with inside(a):
        RL.tiles(a, IX0 - .16, IX1 + .16, .0, IY1, FL, .60, .60, "#E6E4DA", "conc", .004, .022, "#BDBCB1")
        for x0, y0, yaw, L in ((IX0, IY0, pi / 2, IY1 - IY0), (IX1, IY1, -pi / 2, IY1 - IY0)):         # 两面侧墙，朝里
            with a.at((x0, y0, 0), yaw):
                a.put(quad((0, 0, FL), (L, 0, FL), (L, 0, CEIL), (0, 0, CEIL)).box_uv(), "conc", "#F0EFE6", 0, occ=.4)
                a.b(0, L, -.012, 0, FL, FL + .12, "#8E9698", "paint", "k", 0)
        for u0, u1, z0 in ((IX0, -11.4, FL), (-10.4, IX1, FL), (-11.4, -10.4, 2.24)):                 # 后墙：留员工门
            a.put(quad((u0, IY1, z0), (u1, IY1, z0), (u1, IY1, CEIL), (u0, IY1, CEIL)).box_uv(), "conc", "#F0EFE6", 0, occ=.4)
        a.b(-11.36, -10.44, IY1 + .01, IY1 + .04, FL, 2.22, "#8FA3A8", "paint", "k", 0)
        for q in ((-11.42, -11.34, FL, 2.28), (-10.46, -10.38, FL, 2.28), (-11.34, -10.46, 2.20, 2.28)):
            a.b(q[0], q[1], IY1 - .03, IY1 + .03, q[2], q[3], "#C9CECC", "metal", "k", 0, .5)
        a.b(-11.1, -10.7, IY1 + .004, IY1 + .012, 1.45, 1.95, "#DDE6E4", "paint", "k", 0), a.b(-10.62, -10.56, IY1 - .02, IY1 + .01, 1.08, 1.20, "#D6DBD9", "metal", "", 0)
        xs, ys = np.linspace(IX0, IX1, 9), np.linspace(0, IY1, 6)                                    # 天花：白矿棉板、格缝
        V = [(x, y, CEIL) for y in ys for x in xs]
        a.put(K.Piece(V, [(j * 9 + i, (j + 1) * 9 + i, (j + 1) * 9 + i + 1, j * 9 + i + 1) for j in range(5) for i in range(8)]).box_uv(), "conc", "#F4F3EA", 0, occ=.3)
        for i in range(1, 16):
            x = lerp(IX0, IX1, i / 16)
            a.b(x - .010, x + .010, .02, IY1, CEIL - .006, CEIL, "#CFD2CB", "paint", "tfk", 0, occ=.2)
        for j in range(1, 8):
            y = lerp(0, IY1, j / 8)
            a.b(IX0, IX1, y - .010, y + .010, CEIL - .006, CEIL, "#CFD2CB", "paint", "tlr", 0, occ=.2)
        for x, y in ((-6.6, 6.0), (1.0, 2.6), (5.2, 7.0)):                                             # 空调出风口
            a.B(x - .42, x + .42, y - .42, y + .42, CEIL - .03, CEIL, "#E3E5DE", "paint", .01), a.B(x - .24, x + .24, y - .24, y + .24, CEIL - .042, CEIL - .02, "#D3D6CF", "paint", .01)
            for q in range(5):
                a.b(x - .20, x + .20, y - .17 + q * .085 - .012, y - .17 + q * .085 + .012, CEIL - .047, CEIL - .042, "#8E9698", "paint", "t", 0)
            for q in range(4):
                with a.at((x, y, 0), q * pi / 2):
                    a.b(-.30, .30, -.36, -.30, CEIL - .034, CEIL - .028, "#5E6668", "paint", "t", 0)
        for k, x in enumerate(GOND):
            with a.at((x, (GY0 + GY1) / 2, FL)):
                gondola(a, k)
        fridge(a, -4.2, IX1, 8.96, 12)
        with a.at((-9.0, 9.58, FL)):
            open_case(a, 4.6, (7, 7, 7, 3, 3), 1)
        with a.at((IX1 - .02, 8.7, FL), -pi / 2):
            open_case(a, 6.3, (4, 7, 5, 4, 3), 4)
        counter(a)
        rack(a, -1.8, 4.9)
        for x, w, h, c in ((-8.75, .52, 1.42, "#E9ECE8"), (-7.95, .66, 1.12, "#D9DCD8")):                # 取款机、复印机，靠左边窗
            with a.at((x, .52, FL), pi):
                a.B(-w / 2, w / 2, -.22, .28, 0, h, c, "paint", .02)
                front(a, SIGN, "panel", -w * .42, w * .42, h - .52, h - .08, -.224, "ksignin", occ=.1)
                a.b(-w / 2 + .03, w / 2 - .03, -.226, -.22, h - .60, h - .56, "#2F62A8", "paint", "k", 0), a.b(-w * .36, w * .36, -.226, -.22, .12, .50, hexk(c, .9), "paint", "k", 0)
        for x, y, w, d in ((-6.55, 3.0, .9, .62), (-6.55, 5.2, .9, .62)):                                # 当日面包、点心的矮台
            with a.at((x, y, FL)):
                a.b(-w / 2 + .04, w / 2 - .04, -d / 2 + .04, d / 2 - .04, 0, .70, "#7A5A3E", "wood", "tb", 0)
                for q in range(5):                                                       # 台身：一条条横木板
                    for s in (-1, 1):
                        a.b(-w / 2, w / 2, s * d / 2 - .012, s * d / 2 + .012, .06 + q * .13, .175 + q * .13, hexk("#BF9462", r.normal(1, .05)), "wood", "", 0, .6)
                        a.b(s * w / 2 - .012, s * w / 2 + .012, -d / 2, d / 2, .06 + q * .13, .175 + q * .13, hexk("#BF9462", r.normal(1, .05)), "wood", "", 0, .6)
                a.B(-w / 2 - .02, w / 2 + .02, -d / 2 - .02, d / 2 + .02, .70, .72, "#CBA06C", "wood", .008)
                for s, row in ((-1, 3), (1, 7)):
                    with a.at((0, 0, 0), 0 if s < 0 else pi):
                        for j in range(3):
                            a.b(-w / 2 + .02, w / 2 - .02, -d / 2 + .02 + j * .10, -d / 2 + .12 + j * .10, .72, .74 + j * .07, "#C9A070", "wood", "b", 0, .5)
                            rowof(a, row, -w / 2 + .04, w / 2 - .02, -d / 2 + .04 + j * .10, .742 + j * .07, j * 3 + (s > 0), .07, .12)
                a.b(-.15, .15, -.006, .006, 1.0, 1.36, "#C8382E", "paint", "", 0), a.bar((0, 0, .8), (0, 0, 1.0), .014, None, "#C9CECC", "metal", up=(0, 1, 0))
                front(a, SIGN, "p_cake", -.14, .14, 1.01, 1.35, -.009, "ksignin", (0, .15, 1, 1), occ=.1), front(a, SIGN, "p_rice", -.14, .14, 1.01, 1.35, .009, "ksignin", (0, .15, 1, 1), back=True, occ=.1)
        for i in range(6):                                                                              # 购物篮一摞、伞架
            a.B(-6.36, -5.98, .34, .62, FL + .02 + i * .045, FL + .11 + i * .045, ("#2F62A8", "#2B5B9E")[i % 2], "paint", .012)
        a.b(-3.32, -2.92, .30, .62, FL, FL + .04, "#6B7172", "metal", "", 0)
        for z in (.26, .52):
            for p, q in (((-3.32, .30), (-2.92, .30)), ((-2.92, .30), (-2.92, .62)), ((-2.92, .62), (-3.32, .62)), ((-3.32, .62), (-3.32, .30))):
                a.bar((*p, FL + z), (*q, FL + z), .014, None, "#8E9698", "metal")
        for x in (-3.32, -2.92):
            for y in (.30, .62):
                a.bar((x, y, FL), (x, y, FL + .52), .014, None, "#8E9698", "metal", up=(0, 1, 0))
        for i, c in enumerate(("#F1F3F1", "#2F4A6E", "#F1F3F1", "#C8505A")):
            u = A3(-3.24 + .09 * i, .38 + .15 * (i % 2), FL + .05)
            a.tube([u, u + [.01, .01, .42], u + [.02, .02, .66]], [.006, .032, .016], c, "paint", 6), a.tube([u + [.02, .02, .66], u + [.022, .02, .80], u + [.05, .02, .84], u + [.075, .02, .80]], .010, "#8A6242", "paint", 5)
        a.b(-5.95, -3.65, .22, 1.30, FL, FL + .012, "#3A434C", "paint", "b", .02, .3), pic(a, SIGN, "mat", [(-5.92, .25, FL + .0135), (-3.68, .25, FL + .0135), (-3.68, 1.27, FL + .0135), (-5.92, 1.27, FL + .0135)], "ksignin", occ=.1)      # 门里的吸尘地垫
        fixtures(a)
    for y in (1.2, 3.1, 5.0, 6.9, 8.6):                                                                  # 灯管
        for i in range(8):
            x = lerp(IX0 + .9, IX1 - .9, i / 7)
            a.b(x - .92, x + .92, y - .09, y + .09, CEIL - .045, CEIL - .006, "#E3E5DE", "ipaint", "t", 0)
            a.put(quad((x - .88, y - .07, CEIL - .047), (x - .88, y + .07, CEIL - .047), (x + .88, y + .07, CEIL - .047), (x + .88, y - .07, CEIL - .047)).box_uv(), "tube", "#FFFFFF", 0)


# ============================================================================ 店外的小件
def binset(a):
    """分类垃圾箱：四格不锈钢面，圆口、方口，牌子画着扔什么；箱顶积灰。"""
    n = 4
    a.B(-1.20, 1.20, -.30, .30, 0, .07, "#5E6668", "metal", .01)
    a.B(-1.20, 1.20, -.28, .30, .07, 1.16, "#BDC3C0", "panel", .02)
    a.B(-1.23, 1.23, -.32, .32, 1.16, 1.21, "#8E9698", "metal", .015)
    for i in range(n):
        u = -1.20 + (i + .5) * 2.4 / n
        a.slab(u - .285, u + .285, -.300, -.28, .10, 1.13, "#CDD2CF", "panel", .012, .02)
        front(a, SIGN, "bins", u - .24, u + .24, .92, 1.08, -.3015, "ksign", (i / 4 + .01, .04, (i + 1) / 4 - .01, .96), occ=.2)
        if i in (1, 2):
            a.put(K.lathe([(.105, 0), (.110, .015), (.088, .02)], 14).turn(pi / 2, 0, 0).move(u, -.300, .74), "paint", "#3E4548", 0, smooth=True)
            a.put(T.disc((u, -.3035, .74), .09, 12), "paint", "#1E2325", 0, occ=.1)
        else:
            a.b(u - .20, u + .20, -.312, -.30, .64, .84, "#3E4548", "paint", "k", 0, .5), a.b(u - .17, u + .17, -.3145, -.31, .67, .81, "#1E2325", "paint", "k", 0)
            a.puff(u - .15, u + .13, -.335, -.300, .655, .70, "#DDE3E4", "paint", 1), a.b(u - .10, u + .06, -.322, -.314, .69, .74, ("#C8503E", "#E9C98A")[i % 2], "paint", "", 0)      # 袋口、露出来的包装纸
        a.b(u + .20, u + .24, -.306, -.298, .42, .52, "#5E6668", "metal", "k", 0)
        S8.streak(a, u, .62, .07, .4, "#CDD2CF", .75, "panel", -.302)
    a.puff(-.2, .1, -.1, .1, 1.21, 1.29, "#F1F0E8", "cloth")


def rollcart(a, paper=False):
    """送货的笼车：四轮、铁网，码着塑料周转箱；paper 时装的是压扁的纸板。"""
    c = "#A9AEAC"
    for x in (-.42, .42):
        for y in (-.32, .32):
            a.put(K.lathe([(.001, -.018), (.055, -.016), (.055, .016), (.001, .018)], 8).turn(0, pi / 2, 0).move(x, y, .055), "paint", "#3A3C3E", 0, smooth=True)
            a.bar((x, y, .11), (x, y, 1.62), .028, None, c, "metal", up=(0, 1, 0))
    a.B(-.44, .44, -.34, .34, .11, .15, "#7E8586", "metal", .01)
    for z in np.arange(.40, 1.65, .30):
        for p, q in (((-.42, -.32), (-.42, .32)), ((-.42, .32), (.42, .32)), ((.42, .32), (.42, -.32))):
            a.bar((*p, z), (*q, z), .014, None, c, "metal", caps=False)
    for x in np.arange(-.30, .31, .15):
        a.bar((x, .32, .15), (x, .32, 1.6), .010, None, c, "metal", up=(0, 1, 0), caps=False)
    for i in range(13 if paper else 0):                                                # 竖插着的纸板，高高低低
        y, h, w = -.27 + i * .044, a.rng.uniform(.62, 1.28), a.rng.uniform(.26, .37)
        a.b(-w, w, y - .012, y + .012, .16, .16 + h, hexk(("#C49A68", "#B98F5C", "#CBA676", "#D9BE92")[i % 4], a.rng.normal(1, .05)), "paint", "b", .02, .6)
        if i % 3 == 0:
            a.b(-.03, .03, y - .0135, y - .012, .18, .14 + h, "#E3CFA0", "paint", "k", 0)
    if paper:
        a.tube([(-.42, -.33, .95), (0, -.35, .93), (.42, -.33, .95)], .010, "#E9E4D6", "cloth", 4)
    for i in range(0 if paper else 4):
        z, col = .16 + i * .235, ("#3F7FB0", "#C8923C", "#3F7FB0", "#4F9A6C")[i]
        o = a.rng.normal(0, .012, 2)
        a.B(-.36 + o[0], .36 + o[0], -.27 + o[1], .27 + o[1], z, z + .215, col, "paint", .015)
        for s in (-1, 1):
            a.b(-.12 + o[0], .12 + o[0], s * .274 + o[1] - .004, s * .274 + o[1] + .004, z + .13, z + .17, "#23282A", "paint", "", 0)
        for k in range(3):
            a.b(-.37 + o[0], .37 + o[0], -.279 + o[1], .279 + o[1], z + .02 + k * .035, z + .03 + k * .035, hexk(col, .82), "paint", "tb", 0, .5)
    if not paper:
        a.b(-.34, .34, -.25, .25, 1.10, 1.12, "#D9C9A6", "wood", "", 0)


def tower(a):
    """路边的高杆招牌：两面灯箱、小牌子、限高牌、墩子。"""
    r = a.rng
    a.B(-.55, .55, -.45, .45, -.5, .32, "#B4AFA3", "conc", .05)
    a.put(K.lathe([(.20, .30), (.20, .36), (.13, .38), (.125, 5.0), (.11, 8.2), (.001, 8.22)], 14, r, .002), "metal", "#E3E6E2", 0, smooth=True, k=np.repeat([.7, .75, .9, 1, 1, 1], 14))
    for i in range(6):
        t = i * TAU / 6
        S8.bolt(a, .165 * cos(t), .165 * sin(t), .36, .022, "z")
    a.B(-.85, .85, -.18, .18, 5.0, 8.4, "#D3D8D6", "paint", .04)
    for back in (False, True):
        front(a, SIGN, "tower", -.80, .80, 5.06, 8.34, .186 if back else -.186, "ksignlit", back=back, occ=.1)
    a.B(-.62, .62, -.12, .12, 3.95, 4.62, "#D3D8D6", "paint", .03)
    for back in (False, True):
        front(a, SIGN, "park", -.60, -.02, 3.99, 4.58, .125 if back else -.125, "ksignlit", back=back, occ=.1), front(a, SIGN, "high", .02, .60, 3.99, 4.58, .125 if back else -.125, "ksignlit", back=back, occ=.1)
    for k in range(4):
        a.put(K.lathe([(.137, .40 + .22 * k), (.137, .62 + .22 * k)], 14), "paint", ("#E3B23A", "#3A3C3E")[k % 2], 0, smooth=True)
    a.B(-.11, .11, -.22, -.13, 1.45, 1.85, "#B9BDB6", "metal", .01)
    for i in range(7):
        t = i * .9
        S8.tuft(a, .62 * cos(t), .52 * sin(t), .0, 5, .16)


def lamppost(a):
    """停车场的高杆灯：两盏朝下的平板灯。"""
    a.B(-.28, .28, -.28, .28, -.4, .28, "#B4AFA3", "conc", .04)
    a.put(K.lathe([(.15, .27), (.15, .31), (.085, .33), (.07, 3.5), (.052, 6.6), (.001, 6.62)], 11), "metal", "#8E9698", 0, smooth=True)
    for s in (-1, 1):
        a.tube([(0, 0, 6.45), (s * .35, 0, 6.62), (s * .75, 0, 6.66)], .032, "#8E9698", "metal", 6)
        a.B(s * .62, s * 1.18, -.15, .15, 6.60, 6.69, "#7E8688", "metal", .02)
        a.put(quad((min(s * .66, s * 1.14), .12, 6.597), (max(s * .66, s * 1.14), .12, 6.597), (max(s * .66, s * 1.14), -.12, 6.597), (min(s * .66, s * 1.14), -.12, 6.597)).box_uv(), "lamp", "#FFFFFF", 0)
    a.b(-.06, .06, -.09, -.07, .7, 1.0, "#6B7172", "metal", "k", 0)


def boardsign(a):
    """路边“请勿横穿”的立牌：两根脚、一面图画牌，压着沙袋。"""
    for x in (-.36, .36):
        a.bar((x, 0, 0), (x, 0, 1.5), .035, None, "#A9ADA8", "metal", up=(0, 1, 0)), a.bar((x, -.28, .02), (x, .28, .02), .035, None, "#A9ADA8", "metal")
    a.B(-.44, .44, -.03, -.012, .78, 1.46, "#C9CECB", "metal", .006)
    front(a, SIGN, "notice", -.43, .43, .79, 1.45, -.0315, "ksign", occ=.2)
    a.puff(-.44, -.24, -.12, .12, .03, .14, "#C9B48C", "cloth"), a.puff(.25, .45, -.10, .14, .03, .14, "#BFA980", "cloth")


def cone(a):
    a.B(-.19, .19, -.19, .19, 0, .035, "#3A3C3E", "paint", .02)
    pr = [(.135, .03), (.095, .22), (.082, .29), (.060, .42), (.048, .49), (.028, .62), (.001, .63)]
    a.put(K.lathe(pr[:2], 12), "paint", "#D9622E", 0, smooth=True), a.put(K.lathe(pr[1:3], 12), "paint", "#F3F4EF", 0, smooth=True), a.put(K.lathe(pr[2:4], 12), "paint", "#D9622E", 0, smooth=True), a.put(K.lathe(pr[3:5], 12), "paint", "#F3F4EF", 0, smooth=True), a.put(K.lathe(pr[4:], 12), "paint", "#D9622E", 0, smooth=True)


def extbox(a, x, z):
    """墙上的灭火箱。"""
    a.B(x - .17, x + .17, -.20, 0, z, z + .62, REDC, "paint", .02)
    a.slab(x - .15, x + .15, -.214, -.20, z + .02, z + .60, hexk(REDC, 1.06), "paint", .008)
    a.b(x - .11, x + .11, -.217, -.213, z + .30, z + .54, "#23282A", "paint", "k", 0), a.b(x - .11, x + .11, -.217, -.213, z + .08, z + .20, "#F6F1E2", "paint", "k", 0), a.b(x - .09, x + .09, -.219, -.216, z + .12, z + .16, REDC, "paint", "k", 0)
    a.b(x + .10, x + .13, -.226, -.21, z + .20, z + .30, "#D6D8D4", "metal", "k", 0)


def outside(a):
    """靠店摆的：垃圾箱、旗、灭火箱、笼车、冰柜、烟灰筒、海报架、店门两边的灯。"""
    z = KERB
    with a.at((-9.9, -.42, z)):
        binset(a)
    with a.at((-8.2, -.40, z)):                                                                    # 烟灰筒
        a.put(K.lathe([(.13, 0), (.13, .68), (.15, .70), (.15, .78), (.12, .80), (.11, .76), (.001, .75)], 14), "metal", "#A9AEAC", 0, smooth=True), a.put(T.disc((0, 0, .765), .105, 12, "z"), "paint", "#6B665E", 0)
    for x, f in ((-12.7, "f_chicken"), (-7.35, "f_oden"), (-1.95, "f_coffee"), (6.4, "f_chicken")):
        flag(a, x, -1.18, z, f)
    with a.at((BX1, 0, 0), pi / 2):                                                                # 右侧墙：灭火箱、管线、电表
        extbox(a, 1.0, .62)
        S8.pipe(a, [(3.3, -.07, .15), (3.3, -.07, 3.9)], "#C9CCC6", .042)
        S8.meterbox(a, 4.4, 1.35), S8.lampbox(a, 2.3, 2.5)
    with a.at((BX0, BY1, 0), -pi / 2):                                                             # 左侧墙
        S8.pipe(a, [(5.45, -.07, .15), (5.45, -.07, 3.9)], "#C9CCC6", .042), extbox(a, 10.35, .70)
    for (x, y, w, paper) in ((-13.85, .55, .1, False), (-15.3, 4.6, 1.5, False), (-15.35, 6.2, 1.62, True)):
        with a.at((x, y, lot(x, y)), pi / 2 + w):
            rollcart(a, paper)
    S8.beercase(a, -13.45, 9.15, lot(-13.6, 9), "#3F7FB0", .1), S8.beercase(a, -13.45, 9.17, lot(-13.6, 9) + .31, "#C8923C", .16), S8.beercase(a, -13.47, 9.70, lot(-13.6, 9.6), "#C8923C", 0)
    S8.broom(a, -13.18, 1.85, LOT, (.0, .10))
    with a.at((-15.4, 10.9, lot(-15.4, 10.9)), 0):                                                  # 废纸箱一堆
        for i, (x, y, w, h) in enumerate(((0, 0, .6, .34), (.05, .02, .52, .30), (.72, .05, .5, .42))):
            zz = .34 if i == 1 else 0
            a.B(x - w / 2, x + w / 2, y - .22, y + .22, zz, zz + h, ("#C49A68", "#B98F5C", "#CBA676")[i], "paint", .008), a.b(x - .03, x + .03, y - .222, y + .222, zz + .02, zz + h + .002, "#E3CFA0", "paint", "b", 0)
    with a.at((8.75, 1.05, lot(8.75, 1.05))):                                                         # 冰柜：防雨盖上贴着画
        a.B(-.62, .62, -.34, .34, .05, .82, "#E9ECE8", "paint", .03), a.B(-.64, .64, -.36, .36, .82, .90, "#3F7FB0", "paint", .02)
        a.front("aisu", -.56, .56, .20, .72, -.344, mat="lit", occ=.2)
        for q in (-.3, .3):
            a.b(q - .24, q + .24, -.30, .30, .90, .915, "#C9DDE4", "paint", "b", 0)


def flag(a, x, y, z, n, h=1.95, w=.46):
    """竖旗，布上的画用自己的图集。"""
    with a.at((x, y, z)):
        a.B(-.17, .17, -.17, .17, 0, .08, "#8E918A", "paint", .03)
        a.tube([(0, 0, .07), (.004, 0, 1.0), (.010, 0, h + .10)], .013, "#E9E9E2", "paint", 6), a.tube([(0, 0, h + .05), (w + .02, 0, h + .045)], .007, "#E9E9E2", "paint", 4)
        f, hh = a.rng.uniform(0, 6), h - .72
        p = K.sheet(lambda s, t: np.stack([.022 + s * (w - .03), .05 * np.sin(s * 3.2 + t * 4 + f) * s, h + .035 - hh + t * hh - .02 * s * (1 - t)], 1), 4, 8, 1, 1)
        k = .97 + .07 * np.sin(p.V[:, 0] * 14 + p.V[:, 2] * 3 + f)
        p.uv = SIGN.uv(n, p.uv)
        a.put(p, "ksign", "#FFFFFF", 0, sway=.10 * np.clip(p.V[:, 0] / w, 0, 1), k=k, smooth=True, occ=.3)
        for q in np.linspace(h - hh + .08, h - .02, 5):
            a.b(-.016, .034, -.016, .016, q - .016, q + .016, "#F1EADA", "cloth", "lr", 0)


# ============================================================================ 荞麦面馆：木格子、白墙、深瓦的四坡顶，圆红招牌立在路边
def soba(a):
    r = a.rng
    WOOD, WALL, LOW = "#6B4A34", "#EADFC6", "#7D573D"
    x0, x1, y0, y1, zt = RX0, RX1, RY0, RY1, 2.98
    for i in range(8):                                                                              # 石脚
        p, q = lerp(x0 - .1, x1 + .1, i / 8), lerp(x0 - .1, x1 + .1, (i + 1) / 8)
        a.B(p + .005, q - .005, y0 - .12, y0 + .1, -.4, .30, hexk("#A9A598", r.normal(1, .05)), "stone", .02)
        a.B(p + .005, q - .005, y1 - .1, y1 + .12, -.4, .36, hexk("#A9A598", r.normal(1, .05)), "stone", .02)
    for i in range(6):
        p, q = lerp(y0 - .1, y1 + .1, i / 6), lerp(y0 - .1, y1 + .1, (i + 1) / 6)
        for x in (x0 - .12, x1 - .1):
            a.B(x, x + .22, p + .005, q - .005, -.4, .32, hexk("#A9A598", r.normal(1, .05)), "stone", .02)
    L, D = x1 - x0, y1 - y0
    holes = dict(f=[(.70, .22, 1.80, 2.10), (3.30, .86, 3.90, 1.50)], r=[(1.4, 1.0, 1.7, 1.25), (4.2, 1.0, 1.7, 1.25)], l=[(3.9, .9, 1.7, 1.35)], k=[(1.0, .30, .92, 2.02), (4.2, 1.35, 1.6, .85)])
    for s, o, yaw, W in (("f", (x0, y0, 0), 0, L), ("r", (x1, y0, 0), pi / 2, D), ("k", (x1, y1, 0), pi, L), ("l", (x0, y1, 0), -pi / 2, D)):
        with a.at(o, yaw):
            H = holes[s]
            S8.plaster(a, W, .92, zt, WALL, H, .8, seed=ord(s))
            S8.planks_v(a, W, .28, .95, LOW, H, .22, dirt=.2)
            T.beam(a, (0, -.03, .96), (W, -.03, .96), .08, .10, "wood", WOOD, segs=3) if s != "f" else [T.beam(a, (p, -.03, .84), (q, -.03, .84), .08, .08, "wood", WOOD) for p, q in ((0, .6), (2.6, W))]
            for u in [0.0, W] + ([2.62, 3.16, 7.34] if s == "f" else list(np.linspace(0, W, 4)[1:-1])):
                T.beam(a, (min(max(u, .07), W - .07), -.035, .25), (min(max(u, .07), W - .07), -.035, zt), .15, .15, "wood", WOOD, up=(0, 1, 0), segs=2)
            T.beam(a, (0, -.04, zt - .10), (W, -.04, zt - .10), .16, .20, "wood", WOOD, segs=4)
            if s == "f":
                for q in (.70, 2.41):                                                                # 正门：两扇格子门推在两边墙后，门洞净宽 1.62
                    a.B(q, q + .09, -.065, .16, .20, 2.24, "#7A523A", "wood", .010)
                a.B(.65, 2.55, -.085, .16, 2.22, 2.35, "#7A523A", "wood", .012), a.B(.70, 2.50, -.10, .22, .18, .245, "#A39C8E", "stone", .012)
                n = 4                                                                              # 大格子窗：竖棂密，后面透着暖光
                for i in range(n):
                    p, q = 3.30 + i * 3.90 / n, 3.30 + (i + 1) * 3.90 / n
                    S8.glints(a, p + .05, q - .05, 1.0, 2.25, .048, 1, "#D3E4E6", i)
                    for u in np.linspace(p, q, 9)[1:-1]:
                        a.b(u - .012, u + .012, .0, .05, .90, 2.32, hexk(WOOD, r.normal(1.12, .05)), "wood", "ktb", .03, .4)
                    a.b(p, q, -.01, .055, 1.86, 1.90, WOOD, "wood", "klr", .03, .4)
                S8.reveal(a, 3.30, .86, 3.90, 1.50, .16, WOOD)
                a.B(3.22, 7.28, -.10, .05, .80, .87, WOOD, "wood", .012), a.B(3.22, 7.28, -.08, .05, 2.33, 2.42, WOOD, "wood", .012)
                S8.norens(a, "noren_fuji", .86, 2.40, 1.62, 2.16, -.20, 4)
                with a.at((0, 0, 0)):                                                                # 暖帘的布直接挂在这里（不开门，不用掀）
                    for i in range(4):
                        w, u, f = 1.54 / 4, .86 + i * 1.54 / 4, r.uniform(0, 6)
                        p = K.sheet(lambda s_, t: np.stack([u + .006 + s_ * (w - .012), -.20 + .010 * np.sin(s_ * 11 + f) * (1.4 - t), 1.62 + t * .54], 1), 4, 4, 1, 1)
                        t = np.clip((p.V[:, 2] - 1.62) / .54, 0, 1)
                        p.uv = S8.cuv("noren_fuji", np.stack([(i + p.uv[:, 0]) / 4, p.uv[:, 1]], 1))
                        a.put(p, "print", "#FFFFFF", 0, sway=.030 * (1 - t), smooth=True, occ=.3)
                S8.lantern(a, .36, -.42, 2.52, "lant_red", 1.15), S8.lantern(a, 2.90, -.42, 2.52, "lant_red", 1.15)
                a.front("open", 2.72, 3.06, 1.30, 1.86, -.12, mat="print", occ=.3)
                for u in (.36, 2.90):
                    a.bar((u, 0, 2.56), (u, -.46, 2.54), .02, .026, S8.IRON, "metal")
            else:
                for i, (u, z, w, h) in enumerate(H):
                    if s == "k" and i == 0:
                        S8.sidedoor(a, u, z, w, h, "#7A6A58")
                        continue
                    S8.pane(a, u, u + w, z, z + h, .06, ("diner", "tea", "frost")[i if s != "k" else 2], (0, .1, 1, .96))
                    S8.reveal(a, u, z, w, h, .06, WOOD), S8.sash(a, u, u + w, z, z + h, .06, WOOD, 4, 2, .06, .04, .02)
                    S8.casing(a, u, z, w, h, WOOD, .07, .05)
            if s == "k":                                                                            # 厨房那面：外机、煤气罐、排烟管
                S8.outdoor(a, 2.9, -.30, .28), S8.outdoor(a, 5.9 + 1.0, -.30, .28), S8.gasset(a, 4.4, -.26, .28, 3), S8.meterbox(a, 6.2, 1.5)
                a.B(5.9, 6.3, -.42, -.02, 2.2, 2.6, "#A9AEAC", "metal", .015), a.tube([(6.1, -.22, 2.6), (6.1, -.22, 2.9), (6.1, -1.06, 3.05), (6.1, -1.10, 4.6)], .13, "#B4B8B2", "metal", 9)
                a.put(K.lathe([(.13, 0), (.22, .05), (.22, .10), (.001, .20)], 10).move(6.1, -1.10, 4.62), "metal", "#8E9492", 0, smooth=True)
            if s == "l":
                S8.pipe(a, [(1.0, -.75, 2.85), (1.0, -.10, 2.55), (1.0, -.08, .3)], "#6B5A48", .04)
            if s == "r":
                S8.pipe(a, [(6.6, -.75, 2.85), (6.6, -.10, 2.55), (6.6, -.08, .3)], "#6B5A48", .04)
    T.hip_roof(a, x0, x1, y0, y1, .80, 3.05, .50, "#6E7780", nu=9, curve=.03, sag=.03)
    # 屋面前坡上架着的灯箱店招
    with a.at((14.2, RY0 - .30, 3.62)):
        front(a, SIGN, "soba", 0, 3.9, 0, 1.18, -.16, "ksignlit", occ=.1)
        a.B(-.06, 3.96, -.155, .10, -.06, 1.24, "#4A3A30", "wood", .015), a.b(-.03, 3.93, .10, .11, 0, 1.18, "#6B5140", "wood", "f", 0)
        for u in (.4, 1.95, 3.5):
            a.bar((u, .04, -.42), (u, .04, .02), .06, .06, S8.IRON, "metal", up=(0, 1, 0)), a.bar((u, .08, .9), (u, 1.35, .55), .035, None, S8.IRON, "metal")
        for u in (.9, 3.0):
            S8.goose(a, u, -.05, 1.24, "#33393B", tuck=False)


SF = .245                                                                          # 面馆地面


def sobaroom(a):
    """面馆里面：石板地、木腰墙、梁、吧台五个凳、窗边三张桌、一排木菜单牌、后厨半截布帘、煮面锅和碗架。材质用店里自己亮的那一套。"""
    r = a.rng
    x0, x1, y0, y1, zt, WOOD = RX0 + .14, RX1 - .14, RY0 + .16, RY1 - .14, 2.80, "#6B4A34"
    with inside(a):
        RL.tiles(a, x0 - .02, x1 + .02, RY0 - .02, y1, SF, .55, .55, "#A79A88", "conc", .006, .05, "#6E6457")
        for o, yaw, L in (((x0, y0, 0), pi / 2, y1 - y0), ((x1, y1, 0), -pi / 2, y1 - y0), ((x0, y1, 0), 0, x1 - x0), ((x1, y0, 0), pi, x1 - x0)):
            with a.at(o, yaw):
                H = [(x1 - RX0 - 7.20, .86, 3.90, 1.50), (x1 - RX0 - 2.42, SF - .05, 1.64, 2.0)] if yaw == pi else []
                S8.plaster(a, L, SF + .95, zt, "#EBDDBF", [h for h in H], .9, "wall", damp=0, soot=.10, seed=int(L * 5) + 1)
                S8.planks_v(a, L, SF, SF + .95, "#7D573D", H, .22, dirt=.12)
                for u, v in ([(0, L)] if not H else [(0, H[0][0]), (H[0][0], H[0][0] + 3.9), (H[1][0] + 1.64, L), (H[0][0] + 3.9, H[1][0])]):
                    zz = SF + .93 if not H or u != H[0][0] else .80
                    a.B(u, v, -.04, .0, zz, zz + .07, WOOD, "wood", .010)
                for u in np.linspace(.06, L - .06, 5 if L > 7.3 else 4):
                    if not any(h[0] - .1 < u < h[0] + h[2] + .1 for h in H):
                        a.B(u - .06, u + .06, -.05, .0, SF, zt, WOOD, "wood", .010)
        for h, yaw, o in (((1.4, 1.0, 1.7, 1.25), -pi / 2, (x1 - .01, RY0, 0)), ((4.2, 1.0, 1.7, 1.25), -pi / 2, (x1 - .01, RY0, 0)), ((3.9, .9, 1.7, 1.35), pi / 2, (x0 + .01, RY1, 0))):      # 侧窗里侧：纸拉窗
            u, z, w, hh = h
            yc = o[1] + (u + w / 2) * (1 if yaw < 0 else -1)
            with a.at((o[0], yc, 0), yaw):
                front(a, GOODS, "g57", -w / 2, w / 2, z, z + hh, -.012, "kgoodsin", (.40, .40, .48, .48), occ=.1)
                for i in range(7):
                    q = -w / 2 + w * i / 6
                    a.b(q - .012, q + .012, -.030, -.012, z, z + hh, "#8A6242", "wood", "k", 0)
                for i in range(5):
                    q = z + hh * i / 4
                    a.b(-w / 2, w / 2, -.028, -.012, q - .010, q + .010, "#8A6242", "wood", "k", 0)
                for q in ((-w / 2 - .06, -w / 2, z - .06, z + hh + .06), (w / 2, w / 2 + .06, z - .06, z + hh + .06), (-w / 2, w / 2, z + hh, z + hh + .06), (-w / 2, w / 2, z - .06, z)):
                    a.B(q[0], q[1], -.05, 0, q[2], q[3], WOOD, "wood", .008)
        for i in range(12):                                                         # 天花木板、三根大梁
            p, q = lerp(y0, y1, i / 12) + .003, lerp(y0, y1, (i + 1) / 12) - .003
            a.put(quad((x0, q, zt), (x1, q, zt), (x1, p, zt), (x0, p, zt)).box_uv(r), "wood", hexk("#A87C55", r.normal(1, .06)), 0, occ=.3)
        a.put(quad((x0, y1, zt + .02), (x1, y1, zt + .02), (x1, y0, zt + .02), (x0, y0, zt + .02)).box_uv(), "wood", "#5E4632", 0, occ=.2)
        for x in (13.4, 15.4, 17.4):
            a.beam((x, y0, zt - .10), (x, y1, zt - .10), .18, .20, WOOD, "wood", .016, segs=3)
        # 推在两边的格子门
        for u0, u1 in ((RX0 - .02 + .16, RX0 + .78), (RX0 + 2.52, RX0 + 3.24)):
            y = y0 - .05
            a.b(u0, u1, y + .03, y + .05, SF, 2.2, "#D9C9A6", "paint", "", 0)
            for q in np.linspace(u0, u1, 6):
                a.b(q - .018, q + .018, y + .05, y + .07, SF, 2.2, "#7A523A", "wood", "", .02, .5)
            for q in (SF + .06, SF + .55, 1.45, 2.14):
                a.b(u0, u1, y + .045, y + .065, q - .025, q + .025, "#7A523A", "wood", "", .02, .5)
        # 吧台：厚木台面、竖板、脚踏、五个凳子；台上筷筒、调味瓶、茶杯
        bx0, bx1, by = 14.0, x1, 5.20
        a.b(bx0 + .03, bx1, by + .12, by + .16, SF, SF + .96, "#7A5239", "wood", "tb", 0)
        n = 26
        for i in range(n):
            u = lerp(bx0, bx1, (i + .5) / n)
            a.b(u - .094, u + .094, by + .09, by + .12, SF + .08, SF + .95, hexk("#8E6245", r.normal(1, .07)), "wood", "k", .02, .5)
        a.B(bx0 - .04, bx1, by - .10, by + .42, SF + .96, SF + 1.02, "#B98A5C", "wood", .016), a.tube([(bx0 + .1, by - .02, SF + .20), (bx1 - .05, by - .02, SF + .20)], .022, S8.BRASS, "metal", 6)
        a.b(bx0, bx1, by + .42, by + .46, SF, SF + 1.18, "#7A5239", "wood", "", 0), a.B(bx0 - .02, bx1, by + .40, by + .62, SF + 1.18, SF + 1.22, "#A9774E", "wood", .012)
        for i in range(5):
            x = 14.55 + i * 1.0
            with a.at((x, by - .52, SF)):
                R.stool(a, 0, 0, .68, "#7A5239", "#A8362C", .165)
            z = SF + 1.02
            a.put(K.lathe([(.036, 0), (.040, .10), (.034, .10)], 8).move(x + .42, by + .24, z), "wood", "#7A4A32", 0, smooth=True)
            for k in range(4):
                a.bar((x + .42 + .012 * cos(k * 1.6), by + .24 + .012 * sin(k * 1.6), z + .05), (x + .42 + .022 * cos(k * 1.6), by + .24 + .022 * sin(k * 1.6), z + .21), .005, None, "#D9B98A", "wood", up=(0, 1, 0))
            R.bottle(a, x + .52, by + .26, z, .022, .13, "#5B3A2C", "#C8382E", 6)
            if i in (0, 2, 3):
                bowl(a, x, by + .10, z)
        # 窗边三张桌，两边靠背长凳
        for k, x in enumerate((15.35, 17.05, 18.55)):
            y = 2.25
            a.B(x - .36, x + .36, y - .58, y + .58, SF + .68, SF + .73, "#A9774E", "wood", .014)
            for v in (-.44, .44):
                a.B(x - .05, x + .05, y + v - .05, y + v + .05, SF, SF + .68, WOOD, "wood", .010), a.B(x - .26, x + .26, y + v - .05, y + v + .05, SF, SF + .05, WOOD, "wood", .010)
            halo(a, x - .26, x + .26, y - .5, y + .5, SF + .004, "#A79A88", w=.22, k=.62)
            for s in (-1, 1):
                if x + s * .62 < x1 - .15:
                    a.B(x + s * .62 - .15, x + s * .62 + .15, y - .52, y + .52, SF + .40, SF + .44, "#8E6245", "wood", .012), a.puff(x + s * .62 - .14, x + s * .62 + .14, y - .48, y + .48, SF + .435, SF + .485, "#A8362C" if k % 2 else "#3F5A78", "cloth", 1)
                    for v in (-.42, .42):
                        a.B(x + s * .62 - .11, x + s * .62 + .11, y + v - .03, y + v + .03, SF, SF + .40, WOOD, "wood", .008)
            z = SF + .73
            R.bottle(a, x - .20, y + .46, z, .022, .13, "#5B3A2C", "#C8382E", 6), a.put(K.lathe([(.036, 0), (.040, .10), (.034, .10)], 8).move(x - .08, y + .47, z), "wood", "#7A4A32", 0, smooth=True)
            a.b(x + .06, x + .20, y + .44, y + .455, z, z + .17, "#F6F1E2", "paint", "", 0)
            if k != 1:
                bowl(a, x - .14, y - .18, z), bowl(a, x + .15, y + .12, z), R.cup(a, x + .16, y - .30, z), R.cup(a, x - .18, y + .22, z)
        # 后厨隔墙：左边一截墙和门洞，挂半截蓝布帘；吧台上方横梁挂木牌
        S_ = 5.62
        for face_, yaw in ((0, 0), (1, pi)):
            with a.at((x0 if not face_ else 12.0, S_ - .05 if not face_ else S_ + .05, 0), yaw):
                S8.plaster(a, 12.0 - x0, SF, zt, "#EBDDBF", (), .9, "wall", damp=0, soot=.08)
            with a.at((13.05 if not face_ else 14.0, S_ - .05 if not face_ else S_ + .05, 0), yaw):
                S8.plaster(a, .95, SF, zt, "#EBDDBF", (), .9, "wall", damp=0, soot=.08)
        for x in (12.0, 13.05, 14.0):
            a.beam((x, S_, SF), (x, S_, zt), .14, .14, WOOD, "wood", .014, up=(0, 1, 0), segs=2)
        a.beam((x0, S_, 2.30), (x1, S_, 2.30), .14, .20, WOOD, "wood", .016, segs=5)
        a.tube([(12.0, S_ - .10, 2.17), (13.05, S_ - .10, 2.17)], .014, "#B99C6E", "wood", 6)
        for i in range(3):
            w, u = .985 / 3, 12.04 + i * .985 / 3
            p = K.sheet(lambda s_, t: np.stack([u + .005 + s_ * (w - .01), S_ - .10 + .012 * np.sin(s_ * 9 + i) * (1.4 - t), 1.55 + t * .62], 1), 3, 3, 1, 1)
            t = (p.V[:, 2] - 1.55) / .62
            p.uv = S8.cuv("noren_shoku", np.stack([(i + p.uv[:, 0]) / 3, p.uv[:, 1]], 1))
            a.put(p, "print", "#FFFFFF", 0, sway=.02 * (1 - np.clip(t, 0, 1)), smooth=True, occ=.2)
        a.front("menu", 14.15, 16.55, 1.98, 2.76, S_ - .115, mat="print", occ=.2), a.front("menu", 16.70, 19.10, 1.98, 2.76, S_ - .115, (0, 0, 1, 1), mat="print", occ=.2)                      # 一排木菜单牌
        for u in (14.12, 16.58, 16.67, 19.13):
            a.b(u - .012, u + .012, S_ - .125, S_ - .07, 1.96, 2.78, WOOD, "wood", "", 0)
        # 后厨：灶台、两口大锅、煮面笊篱、案板、碗架、抽油烟罩、冰箱
        ky = y1 - .02
        a.B(14.2, 18.2, ky - .66, ky, SF, SF + .84, "#B9BEBB", "metal", .014), a.B(14.15, 18.25, ky - .70, ky, SF + .84, SF + .88, "#C9CECB", "metal", .010)
        a.B(14.7, 16.9, ky - .72, ky, 2.05, 2.45, "#A9AEAB", "metal", .02)
        for x, q in ((15.2, .27), (16.1, .24)):
            a.put(K.lathe([(q * .92, 0), (q, .04), (q, .30), (q * 1.06, .31), (q * 1.06, .33), (q * .94, .33), (q * .92, .27), (.001, .27)], 18).move(x, ky - .36, SF + .88), "metal", "#8E9698", 0, smooth=True)
            a.put(T.disc((x, ky - .36, SF + 1.165), q * .92, 14, "z"), "paint", "#E3D7B4" if q > .25 else "#8C5A32", 0, occ=.1)
            a.tube([(x - .08, ky - .36, SF + 1.12), (x - .20, ky - .52, SF + 1.42)], .010, "#7A5239", "wood", 5)
        a.B(17.1, 17.9, ky - .56, ky - .16, SF + .88, SF + .92, "#D9C29A", "wood", .010)
        for k in range(5):
            a.tube([(17.2 + k * .13, ky - .50, SF + .93), (17.22 + k * .13, ky - .22, SF + .935)], .018, "#EDE3CC", "paint", 5)
        for z in (1.55, 1.95):
            a.B(17.0, 19.1, ky - .30, ky, z, z + .03, "#8E6245", "wood", .010)
            for k in range(7):
                a.put(K.lathe([(.035, 0), (.075, .045), (.078, .05 + .035 * (k % 4)), (.070, .05 + .035 * (k % 4))], 10).move(17.18 + k * .28, ky - .15, z + .03), "paint", ("#B24A36", "#2F4A6E", "#E9E4D6", "#3A3634")[k % 4], 0, smooth=True)
        a.B(18.35, 19.15, ky - .70, ky, SF, SF + 1.25, "#D3D8D6", "metal", .02), a.b(18.74, 18.76, ky - .705, ky - .70, SF + .1, SF + 1.2, "#7E8586", "metal", "k", 0)
        # 灯、墙上的东西、门边的小件
        for x, y in ((15.35, 2.25), (17.05, 2.25), (18.55, 2.25), (15.0, 4.9), (16.6, 4.9), (18.2, 4.9)):
            a.tube([(x, y, zt), (x, y, 2.02)], .007, "#33393B", "metal", 4)
            a.put(K.lathe([(.15, 0), (.155, .16), (.10, .22), (.02, .225)], 12).move(x, y, 1.82), "paint", "#F3E3BE", 0, smooth=True), a.put(R.ball(.05, n=8, m=5).move(x, y, 1.84), "lamp", "#FFFFFF", 0, smooth=True)
        with a.at((x0, 4.95, 0), pi / 2):
            a.front("calendar", -.20, .20, 1.45, 2.02, -.02, mat="print", occ=.2)
        with a.at((x0, 2.02, 0), pi / 2):
            a.front("fuji_dusk", -.55, .55, 1.45, 2.18, -.028, mat="print", occ=.2), R.frame(a, -.57, .57, 1.43, 2.20, -.02, .04, .03, WOOD, "wood")
        with a.at((13.52, S_ - .055, 0)):
            a.front("clock", -.18, .18, 2.02, 2.38, -.03, mat="print", occ=.1), R.frame(a, -.19, .19, 2.01, 2.39, -.02, .03, .03, WOOD, "wood")
        a.B(13.72, 14.02, 4.92, 5.20, SF, SF + .92, "#7A5239", "wood", .014), a.B(13.74, 13.98, 4.95, 5.16, SF + .92, SF + 1.10, "#3E4548", "paint", .012), a.b(13.77, 13.95, 4.945, 4.95, SF + 1.0, SF + 1.08, "#8FC4DA", "paint", "k", 0)
        S8.pot(a, 11.85, 5.2, SF, .16, .26, "#5E7F8C", .55, 34, S8.LEAF, None, .13)
        for i, c in enumerate(("#2F4A6E", "#F1F3F1")):
            u = A3(14.12, 1.62 + .10 * i, SF + .05)
            a.tube([u, u + [.01, .01, .42], u + [.02, .02, .66]], [.006, .032, .016], c, "paint", 6)
        a.put(K.lathe([(.12, 0), (.13, .42), (.115, .42), (.11, .03)], 12).move(14.12, 1.67, SF), "paint", "#8C5A42", 0, smooth=True)


def bowl(a, x, y, z):
    """一碗荞麦面：深碗、汤、葱花、半个蛋。"""
    a.put(K.lathe([(.040, 0), (.044, .012), (.088, .055), (.094, .075), (.088, .075), (.080, .055)], 12).move(x, y, z), "paint", "#3A3634", 0, smooth=True)
    a.put(T.disc((x, y, z + .062), .084, 12, "z"), "paint", "#8C5A32", 0, occ=.1), a.put(T.disc((x + .01, y - .01, z + .065), .055, 9, "z"), "paint", "#C9B08A", 0, occ=.1)
    a.put(T.disc((x + .035, y + .03, z + .068), .024, 8, "z"), "paint", "#F6F2E6", 0, occ=.1), a.put(T.disc((x + .035, y + .03, z + .070), .012, 7, "z"), "paint", "#E9A93C", 0, occ=.1)
    for k in range(4):
        a.put(T.disc((x - .03 + .014 * (k % 2), y - .03 + .016 * (k // 2), z + .068), .008, 5, "z"), "paint", "#7DA84E", 0, occ=.1)


def forecourt(a):
    """面馆前面：铺石、花箱、长椅、菜单牌、暖帘旗、自行车。"""
    r = a.rng
    RL.tiles(a, 10.2, 21.9, -8.6, RY0 - .1, LOT + .03, .60, .59, "#B9A48C", "paver", .006, .045, "#8E7F70")
    a.B(10.05, 10.2, -8.6, 13.1, -.2, LOT + .10, "#C6C2B7", "conc", .02)
    n = 10
    for i in range(n):
        p, q = lerp(10.2, 21.9, i / n), lerp(10.2, 21.9, (i + 1) / n)
        a.B(p + .005, q - .005, -8.75, -8.60, -.2, LOT + .045, "#C6C2B7", "conc", .02)
    grid(a, np.array([10.2, 11.0, 13, 15, 17, 19, 20.4, 22]), np.r_[RY0 - .1, 4, 6.5, 8.9, 10, 11, 12, 13.2], lambda x, y: lot(x, y) + .01, "gravel", "#A79C8C", lambda x, y: 1 + .06 * np.sin(x * 1.9 + y))
    z = LOT + .03
    with a.at((0, 0, z)):
        S8.bench(a, 17.4, .30, 1.9, .40, .42, "#8A6242", 0, "#A8362C")
        for x, f, c in ((11.9, None, "#8C6B52"), (14.75, "#E9A5B4", "#7C8E86"), (19.0, None, "#8C6B52")):
            S8.pot(a, x, .55, 0, .20, .30, c, .55, 40, S8.LEAF, f, .13)
        flag(a, 11.15, -1.6, 0, "f_oden"), flag(a, 20.2, -1.2, 0, "f_oden")
        with a.at((14.7, -.55, 0), .15):                                                            # 木架菜单牌
            for s in (-1, 1):
                a.bar((s * .30, -.18, 0), (s * .30, .0, 1.15), .035, .03, "#6B4A34", "wood"), a.bar((s * .30, .22, 0), (s * .30, .0, 1.12), .035, .03, "#6B4A34", "wood")
            with a.at((0, -.105, .42), R=K.rot(-.156, 0, 0)):
                a.B(-.33, .33, -.02, .0, 0, .72, "#6B4A34", "wood", .008), a.front("chalk", -.29, .29, .04, .68, -.0215, mat="print", occ=.2)
        a.B(19.6, 21.2, -.05, .35, 0, .42, "#8A6242", "wood", .015)
    for i in range(3):                                                                               # 花箱里的花
        T.bush(a, (19.95 + i * .45, .15, z + .56), (.26, .20, .20), 34, S8.LEAF, .12, .012, ("#E9596A", "#F6D65C", "#F6F2E8")[i])
    # 右边界的矮木栅
    for i in range(11):
        y = lerp(-8.4, 12.9, i / 10)
        zz = lot(21.8, y)
        a.B(21.72, 21.84, y - .06, y + .06, -.3, zz + .92, "#7A5A42", "wood", .015)
        if i < 10:
            y2 = lerp(-8.4, 12.9, (i + 1) / 10)
            for h in (.35, .75):
                T.beam(a, (21.78, y, zz + h), (21.78, y2, lot(21.8, y2) + h), .05, .11, "wood", "#8A6A50", bevel=.01)


def redpole(a):
    """圆红招牌：双面灯箱、下面一块 P 牌。"""
    a.B(-.45, .45, -.38, .38, -.5, .26, "#B4AFA3", "conc", .05)
    a.put(K.lathe([(.16, .25), (.16, .30), (.10, .32), (.09, 5.6), (.001, 5.62)], 12), "metal", "#4A4F52", 0, smooth=True)
    a.put(K.lathe([(.98, -.16), (1.04, -.13), (1.04, .13), (.98, .16)], 32).turn(pi / 2, 0, 0).move(0, 0, 4.75), "paint", "#E3E1D6", 0, smooth=True)
    for back in (False, True):
        discpic(a, SIGN, "round", (0, .162 if back else -.162, 4.75), .985, "ksignlit", 32, back)
    a.B(-.48, .48, -.10, .10, 2.62, 3.56, "#E3E1D6", "paint", .03)
    for back in (False, True):
        front(a, SIGN, "park", -.45, .45, 2.65, 3.53, .105 if back else -.105, "ksignlit", back=back, occ=.1)
    for i in range(6):
        S8.tuft(a, .52 * cos(i * 1.1), .46 * sin(i * 1.1), 0, 5, .15)


def corner(a):
    """朝马路的转角：等过街的人站的铺石、盲道、止步石、信号灯柱、路名牌、护栏。"""
    r = a.rng
    xs, ys = np.linspace(12.0, 21.9, 12), np.linspace(-21.9, -17.8, 5)
    grid(a, xs, ys, lambda x, y: lot(x, y) + .045, "paver", "#BDB3A2", lambda x, y: 1 + .05 * np.sin(x * 2.1) * np.sin(y * 1.7))
    for y in (-17.75,):
        for i in range(8):
            p, q = lerp(12.0, 21.9, i / 8), lerp(12.0, 21.9, (i + 1) / 8)
            a.B(p + .005, q - .005, y - .07, y + .08, -.2, LOT + .09, "#C6C2B7", "conc", .02)
    for i in range(7):                                                                               # 盲道
        n = 12 if i < 2 else 2
        for j in range(n):
            x, y = (16.4 + j * .30, -21.8 + i * .30) if i < 2 else (17.9 + j * .30, -21.8 + i * .30)
            P = [(x + .006, y + .006), (x + .294, y + .006), (x + .294, y + .294), (x + .006, y + .294)]
            a.put(quad(*[(*p, lot(*p) + .056) for p in P]).box_uv(), "conc", hexk("#E3B23A", r.normal(1, .06)), 0, occ=.3)
    for x in (12.6, 21.6):
        for y in (-21.6,):
            a.put(K.lathe([(.085, -.3), (.085, .62), (.07, .70), (.001, .72)], 12).move(x, y, lot(x, y) + .04), "conc", "#C9C4B8", 0, smooth=True)
            a.put(K.lathe([(.088, .48), (.088, .56)], 12).move(x, y, lot(x, y) + .04), "paint", "#E3B23A", 0, smooth=True)


SIG = (15.6, -20.9)                                                              # 信号灯柱


def signal(coll):
    """信号灯：m8_shop 的那一根（臂往 +X 伸），把路口名牌换成河口湖駅前。"""
    class Lens(S8.Asm):                                                          # 只有红灯亮着：另两只换成普通印刷材质，压暗
        def put(self, p, mat="paint", col="#FFFFFF", j=0.02, **k):
            return super().put(p, "print" if mat in ("SigG", "SigY") else mat, "#5A5A5A" if mat in ("SigG", "SigY") else col, j, **k)
    a = Lens("Signal", 1621)
    old = T.picture
    T.picture = lambda *q, **k: None
    try:
        S8.TrafficLight(a)
    finally:
        T.picture = old
    front(a, SIGN, "road", 1.10, 2.90, 5.03, 5.59, -.110, "ksign", occ=.2)
    a.b(1.08, 2.92, -.106, -.07, 5.01, 5.61, "#D9DCD6", "paint", "")
    ob = a.done(coll, (*SIG, lot(*SIG) + .04), None, occ=.6)
    return ob


# ============================================================================ 装配
PIECES = dict(
    lot=lambda c: piece(c, "Lot", 1601, ground, corner, occ=.7), store=lambda c: piece(c, "Store", 1602, shell, occ=.9), roof=lambda c: piece(c, "Rooftop", 1603, rooftop, occ=.7),
    inner=lambda c: piece(c, "Interior", 1604, interior, occ=.45), out=lambda c: piece(c, "Outside", 1605, outside, occ=.7), soba=lambda c: (piece(c, "Soba", 1606, soba, forecourt, occ=.9), piece(c, "SobaRoom", 1607, sobaroom, occ=.5)), props=lambda c: props(c))


def piece(coll, name, seed, *fns, occ=.8):
    a = S8.Asm(name, seed)
    for f in fns:
        f(a)
    ob = a.done(coll, (0, 0, 0), None, occ=occ)
    print("   %-14s %6d 面" % (name, a.tris), flush=True)
    return ob


TOWER, REDP, LAMPS = (10.0, -16.6), (12.0, -15.6), ((-20.6, -9.6), (9.0, -7.6))
CONES = ((-3.05, -18.3), (-.55, -18.2), (2.75, -19.3), (-12.2, -18.4))
NOTES = ((-12.45, -20.2, -.25), (2.75, -20.4, .2))                                # 路边立牌，让开正中
BINS = (-9.9, -.42)


def props(coll):
    s1 = lambda b: (lambda a: b(a) and None)
    for k in range(3):
        if SHRUBS[k::3]:
            scatter(coll, "Shrub%d" % k, shrub(k), SHRUBS[k::3], seed=1650 + k)
    scatter(coll, "Tower", tower, [(*TOWER, lot(*TOWER), 0)])
    scatter(coll, "RedPole", redpole, [(*REDP, lot(*REDP), 0)])
    scatter(coll, "LampPost", lamppost, [(x, y, LOT, w) for (x, y), w in zip(LAMPS, (pi / 2, pi / 2))])
    scatter(coll, "Notice", boardsign, [(x, y, lot(x, y), w) for x, y, w in NOTES])
    scatter(coll, "Cone", cone, [(x, y, lot(x, y), .3 * i) for i, (x, y) in enumerate(CONES)])
    scatter(coll, "Vending", s1(S8.Vending), [(7.95 + .15, 2.6, lot(8.1, 2.6), 0)])
    scatter(coll, "Phone", s1(S8.PhoneBox), [(-15.2, -.9, LOT, 0)])
    scatter(coll, "Bikes", s1(S8.BikeRack), [(-19.6, 2.2, LOT, -pi / 2)])
    scatter(coll, "Hydrant", s1(S8.Hydrant), [(20.6, -16.6, lot(20.6, -16.6), 0)])
    scatter(coll, "Grate", s1(S8.GutterGrate), [(-19.0 + i, -17.0, LOT + .002, 0) for i in range(7)] + [(3.2 + i, -17.0, LOT + .002, 0) for i in range(6)])
    scatter(coll, "Lid", s1(S8.GutterLid), [(-13.9 + .0, 1.2 + i, LOT + .002, pi / 2) for i in (-2, -1, 0, 1)] + [(7.95, 4.6 + i, lot(8.0, 4.6 + i) + .002, pi / 2) for i in range(5)])
    scatter(coll, "Manhole", s1(S8.Manhole), [(-6.1, -13.9, LOT + .003, .4), (7.6, -11.4, LOT + .003, 1.2)])
    signal(coll)


def solids(coll):
    b = Solids(coll, "Konbini")
    c, f = b.box, b.flat
    # 店：前墙留门洞，侧墙、后墙、仓库、屋面
    c(BX0, BX0 + DOOR[0] - .02, -.08, .22, 0, 3.0); c(BX0 + DOOR[1] + .02, BX1, -.08, .22, 0, 3.0)
    c(BX0 + DOOR[0], BX0 + DOOR[1], -.08, .22, ZT - .05, 3.0)
    c(BX0, BX0 + .18, 0, BY1, 0, DECK); c(BX1 - .18, BX1, 0, BY1, 0, DECK); c(BX0, BX1, IY1, BY1, 0, DECK)
    c(BX0 - .15, BX1 + .15, -.56, .10, 2.97, DECK + .40); c(BX0, BX1, 0, BY1, CEIL + .02, DECK)
    for q in ((BX0, BX1, -.4, -.16), (BX0, BX1, BY1 - .14, BY1 + .06), (BX0 - .06, BX0 + .14, 0, BY1), (BX1 - .14, BX1 + .06, 0, BY1)):
        c(*q, DECK, DECK + .40)
    for x, y in UNITS:
        c(x - .74, x + .74, y - .46, y + .46, DECK, DECK + 1.2)
    c(-1.8, 1.9, 7.4, 8.8, DECK, DECK + .9); c(-12.4, -11.6, 9.8, 10.6, DECK, DECK + .25)
    # 店里
    m, h = (GY0 + GY1) / 2, (GY1 - GY0) / 2 + .36
    for x in GOND:
        c(x - .41, x + .41, m - h, m + h, FL, FL + 1.55)
    c(-4.2, IX1, 8.94, IY1, FL, 2.6); c(-9.0, -4.4, 8.78, IY1, FL, 2.4); c(IX1 - .82, IX1, 2.4, 8.7, FL, 2.4)
    c(-10.0, -9.2, 1.85, 7.95, FL, FL + 1.0); c(-9.2, -8.95, 3.6, 4.7, FL, FL + 1.0); c(IX0, IX0 + .50, 2.0, 8.0, FL, FL + 2.3)
    c(-1.8, 4.9, .14, .86, FL, FL + 1.25); c(-9.05, -7.6, .22, .80, FL, FL + 1.45)
    for y in (3.0, 5.2):
        c(-7.0, -6.1, y - .31, y + .31, FL, FL + .85)
    c(-6.36, -5.98, .34, .62, FL, FL + .36); c(-3.34, -2.90, .28, .64, FL, FL + .8)
    # 店外
    c(BINS[0] - 1.24, BINS[0] + 1.24, BINS[1] - .33, BINS[1] + .33, 0, 1.42); b.pole(-8.2, -.40, .95, .15)
    for x in (-12.7, -7.35, -1.95, 6.4):
        b.pole(x, -1.18, 2.2, .08)
    c(-14.25, -13.45, .08, 1.02, 0, 1.75); c(-15.8, -14.85, 4.2, 5.0, 0, 1.75); c(-15.85, -14.88, 5.82, 6.6, 0, 1.75)
    c(-13.62, -13.0, 2.1, 3.45, 0, .16); c(-13.46, -13.0, 4.6, 5.3, 2.35, 4.75); c(-13.5, -13.0, 8.05, 8.95, 0, .75); c(-13.38, -13.0, 10.5, 11.5, .5, 2.0)
    c(-13.75, -13.2, 8.95, 9.95, 0, .7); c(-15.75, -14.4, 10.65, 11.15, 0, .7); c(8.1, 9.4, .68, 1.42, 0, .98)
    c(7.5, 9.0, 2.2, 3.0, 0, 1.95); c(-15.7, -14.7, -1.4, -.4, 0, 2.6); c(-20.4, -19.0, 1.0, 3.4, 0, 1.0)
    for x0 in (-13.0, -10.5, -1.2, 1.3, 3.8):
        c(x0 + .25, x0 + 2.25, -2.93, -2.77, 0, LOT + .115)
    for x0, x1 in ((-11.8, -3.4), (-.2, 2.2)):
        c(x0 - .05, x1 + .05, -21.62, -18.88, -.8, .52)
    for p, q in ((-12.2, -3.2), (-.4, 2.4)):
        c(p, q, -17.35, -17.25, 0, .82)
    c(-21.98, -21.77, -16.8, 13.2, 0, 1.64); c(-22, 22, 13.17, 13.41, -.2, .97); c(21.70, 21.86, -8.5, 13.0, 0, 1.0)
    for (x, y), w in (((TOWER), .55), ((REDP), .45), *((q, .28) for q in LAMPS)):
        c(x - w, x + w, y - w * .82, y + w * .82, -.3, .36); b.pole(x, y, 6.5, .13)
    c(TOWER[0] - .87, TOWER[0] + .87, TOWER[1] - .2, TOWER[1] + .2, 3.95, 8.45); c(REDP[0] - 1.05, REDP[0] + 1.05, REDP[1] - .17, REDP[1] + .17, 2.6, 5.8)
    b.pole(*SIG, 6.4, .16, lot(*SIG)); c(SIG[0], SIG[0] + 4.6, SIG[1] - .3, SIG[1] + .15, 5.0, 6.0); c(SIG[0] - .19, SIG[0] + .19, SIG[1] + .08, SIG[1] + .38, 1.1, 2.0)
    c(20.18, 21.02, -16.76, -16.42, 0, 1.08); b.pole(21.2, -16.56, 2.5, .06); c(19.80, 20.08, -16.76, -16.48, 0, .7)
    for x, y in ((12.6, -21.6), (21.6, -21.6)):
        b.pole(x, y, lot(x, y) + .78, .09, lot(x, y))
    for x, y, _ in NOTES:
        c(x - .45, x + .45, y - .10, y + .10, -.3, lot(x, y) + 1.46)
    # 面馆
    D0, D1 = RX0 + .79, RX0 + 2.41                                                  # 门洞
    c(RX0, D0, RY0 - .05, RY0 + .20, -.2, 3.1); c(D1, RX1, RY0 - .05, RY0 + .20, -.2, 3.1); c(D0, D1, RY0 - .05, RY0 + .2, 2.22, 3.1); c(RX0, RX0 + .16, RY0, RY1, -.2, 3.1); c(RX1 - .16, RX1, RY0, RY1, -.2, 3.1); c(RX0, RX1, RY1 - .16, RY1, -.2, 3.1); c(RX0, RX1, RY0, RY1, 2.82, 3.1)
    c(13.96, RX1, 5.10, 5.84, 0, SF + 1.22); c(RX0, 12.0, 5.55, 5.69, 0, 2.8); c(13.05, 14.0, 5.55, 5.69, 0, 2.8); c(14.15, 19.2, 7.52, RY1, 0, SF + .9); c(13.70, 14.04, 4.90, 5.22, 0, SF + 1.1)
    for x in (15.35, 17.05, 18.55):
        c(x - .36, x + .36, 1.67, 2.83, 0, SF + .73)
        for q in (x - .62, x + .62):
            if q < RX1 - .3:
                c(q - .15, q + .15, 1.73, 2.77, 0, SF + .48)
    for i in range(5):
        b.pole(14.55 + i, 4.68, SF + .7, .15)
    b.pole(11.85, 5.2, .95, .17); b.pole(14.12, 1.67, .95, .13)
    c(RX0 - .12, RX1 + .12, RY0 - .12, RY1 + .12, -.2, SF - .01); c(16.4, 18.4, .08, .52, 0, .55); c(19.6, 21.3, -.05, .36, 0, .9)
    for x in (11.9, 14.75, 19.0):
        b.pole(x, .55, .8, .22)
    c(14.35, 15.05, -.80, -.30, 0, 1.2); b.pole(11.15, -1.6, 2.2, .08); b.pole(20.2, -1.2, 2.2, .08)
    c(14.0, 18.2, RY0 - .5, RY0 - .1, 3.5, 4.9); c(12.0, 14.1, RY1, RY1 + .5, 0, 1.6)
    # 能站的面
    ys = [-22, -21, -20, -19, -18, -17]
    b.ground(XS, np.array(ys, float), lot); f(-22, 22, -17, -1.7, LOT)
    b.ground(np.array([-22, -18, -13.4]), np.array([-1.7, 5, 8.9, 10, 11, 12, 13.2]), lot); b.ground(np.array([-13.4, -8, -2, 2, 7.4]), np.array([11.6, 12.4, 13.2]), lot)
    b.ground(np.array([7.4, 10.2, 11.4, 14, 17, 19.4, 22]), np.array([-1.7, 5, 8.9, 10, 11, 12, 13.2]), lot); f(10.2, 21.9, -8.6, RY0, LOT + .03)
    f(BX0 - .4, BX0 + 6.4, -1.7, 0, KERB); f(BX0 + 10.2, BX1 + .4, -1.7, 0, KERB)
    b.walk([(-6.6, -2.75, LOT), (-2.8, -2.75, LOT), (-2.8, -1.55, KERB), (-6.6, -1.55, KERB)], [(-6.6, -1.55, KERB), (-2.8, -1.55, KERB), (-2.8, .05, FL), (-6.6, .05, FL)])
    b.ground(np.linspace(12.0, 21.9, 6), np.linspace(-21.9, -17.8, 5), lambda x, y: lot(x, y) + .045)
    f(BX0, BX1, 0, IY1, FL); f(BX0, BX1, -.4, BY1, DECK); f(RX0, RX1, RY0 - .10, RY1, SF)
    # 灯、坐的地方、站的人、树
    k = lambda name, p, yaw=0.0, **kw: T.mark(coll, name, p, yaw, **kw)
    # 灯标记会把周围的颜色乘亮乘暖。店里的东西自己亮着，不靠它，只留一盏照人；门前两盏退到车位那边，别把招牌和店面冲黄
    for i, (x, y, z, h) in enumerate([(-9.6, -3.6, 2.6, 6.5), (2.2, -3.6, 2.6, 6.5), (-5.2, 4.6, 2.5, 6.0), (2.2, 5.2, 2.5, 6.0), (*LAMPS[0], 6.3, 11), (*LAMPS[1], 6.3, 11), (8.1, .9, 1.6, 4), (-15.2, -.9, 2.1, 4), (*TOWER, 3.0, 5), (11.8, .3, 2.0, 4.5), (16.4, -1.2, 2.2, 6), (15.4, 4.2, 2.2, 5), (-13.6, 3.6, 2.2, 4)]):
        k("lantern_Konbini_%d" % i, (x, y, z), reach=float(h))
    for i, (x, y) in enumerate(((16.6, .7), (18.0, .7))):
        k("window_Konbini_%d" % i, (x, y, 1.7), reach=5.0)
    for i, (x, y, z, w, hh) in enumerate([(x, .22, LOT + .03, 0, .43) for x in (16.9, 17.9)] + [(14.55 + i, 4.68, SF, pi, .69) for i in range(5)] + [(15.97, 2.25, SF, -pi / 2, .48), (14.73, 2.25, SF, pi / 2, .48), (17.67, 2.25, SF, -pi / 2, .48)]):
        k("seat_Konbini_%d" % i, (x, y, z + hh), w, n=1, high=hh)
    for i, (x, y, z, w) in enumerate(((1.0, -15.9, LOT, pi), (1.75, -15.3, LOT, pi + .15), (-9.0, -1.15, KERB, pi), (-11.3, 4.2, FL, pi / 2), (.9, 1.55, FL, 0.0), (17.3, -19.9, lot(17.3, -19.9) + .045, .1), (19.2, -19.4, lot(19.2, -19.4) + .045, -.2), (13.4, -1.6, LOT + .03, pi), (16.0, 6.5, SF, 0.0), (12.6, 4.2, SF, .3))):
        k("folk_Konbini_%d" % i, (x, y, z), w)
    for i, (x, y, kind, hh) in enumerate(((-18.9, 9.4, "oak", 5.5),)):
        k("tree_%d" % i, (x, y, 0.0), kind=kind, h=hh)
    k("door_Konbini_0", (BX0 + sum(DOOR) / 2, 0, FL))


def konbini(coll):
    for n, fn in PIECES.items():
        if not PART or n in PART:
            fn(coll)
    if not PART or "solids" in PART:
        solids(coll)
    if "Soba" in bpy.data.objects:                                                # 屋面登记给网页：站得住、飞不进去
        bpy.data.objects["Soba"]["roof"] = 2.6


def konbini_far(coll):
    """远景：体块、灯带、屋面、两根招牌。灯带和店面夜里还亮着，隔半里地也认得出。"""
    a = T.Asm("Konbini_far", 1690)
    q = lambda P, col, mat="far": a.put(K.Piece(P, [tuple(range(len(P)))]), mat, col, 0)
    b = lambda x0, x1, y0, y1, z0, z1, col, skip="b", mat="far": a.put(box(x0, x1, y0, y1, z0, z1, skip), mat, col, 0)
    xs, ys = np.array([-22, -18, -16, -14, -12, -10, -4, 2, 8, 14, 18, 22]), np.array([-22, -21, -19.5, -18, -17])
    a.put(K.Piece([(x, y, lot(x, y)) for y in ys for x in xs], [(j * 12 + i, j * 12 + i + 1, j * 12 + 13 + i, j * 12 + 12 + i) for j in range(4) for i in range(11)]), "far", "#7E8082", 0)
    q([(-22, -17, LOT), (22, -17, LOT), (22, 13.2, LOT), (-22, 13.2, LOT)], "#7E8082"); q([(10.2, -8.6, .1), (21.9, -8.6, .1), (21.9, 13, .1), (10.2, 13, .1)], "#A8947E")
    b(BX0, BX1, 0, BY1, -.3, DECK, PANELW, "bf"); b(BX0 - .06, BX1 + .06, -.4, BY1 + .06, DECK, DECK + .38, GREYM, "bt"); q([(BX0, -.3, DECK + .1), (BX1, -.3, DECK + .1), (BX1, BY1, DECK + .1), (BX0, BY1, DECK + .1)], "#8FA096")
    q([(BX0, 0, 0), (BX1, 0, 0), (BX1, 0, .48), (BX0, 0, .48)], "#D5D8D3"); q([(BX0, 0, .48), (BX1, 0, .48), (BX1, 0, 3.0), (BX0, 0, 3.0)], "#E3DCC0", "farlit")
    for x0, x1 in PIERS:
        b(BX0 + x0, BX0 + x1, -.05, 0, .1, 3.0, "#E9ECE8", "bk")
    b(BX0 - .15, BX1 + .15, -.56, 0, 3.0, 3.92, "#F1F4F2", "bk", "farlit")
    for x0, x1 in ((-13.1, -6.95), (-2.65, 7.1)):
        q([(x0, -.575, 3.24), (x1, -.575, 3.24), (x1, -.575, 3.70), (x0, -.575, 3.70)], BLUE, "farlit")
    q([(-6.3, -.575, 3.30), (-3.4, -.575, 3.30), (-3.4, -.575, 3.64), (-6.3, -.575, 3.64)], "#6E93C6", "farlit")
    for i in range(7):
        x = BX0 + 1.4 + i * 2.9
        b(x - .5, x + .5, -.02, -.01, .7, 1.7, ("#C98A6A", "#6E8FB0", "#8FA97A")[i % 3], "bk")
    for x, y in UNITS:
        b(x - .7, x + .7, y - .42, y + .42, DECK, DECK + 1.15, "#C9C7BB")
    b(-1.8, 1.9, 7.4, 8.8, DECK, DECK + .8, "#A9AEAC")
    b(RX0, RX1, RY0, RY1, -.2, .95, "#7D573D", "bt"); b(RX0, RX1, RY0, RY1, .95, 3.05, "#E0D4BA", "bt")
    X0_, X1_, Y0_, Y1_, z, run = RX0 - .8, RX1 + .8, RY0 - .8, RY1 + .8, 3.05, (RY1 - RY0) / 2 + .8
    zr, ym = z + run * .5, (RY0 + RY1) / 2
    A, B_, C, D, E, F = (X0_, Y0_, z), (X1_, Y0_, z), (X1_, Y1_, z), (X0_, Y1_, z), (X0_ + run, ym, zr), (X1_ - run, ym, zr)
    for P in ([A, B_, F, E], [B_, C, F], [C, D, E, F], [D, A, E]):
        q(P, "#626B73")
    q([D, C, B_, A], "#8A7A68")
    q([(14.7, RY0 - .02, .9), (18.6, RY0 - .02, .9), (18.6, RY0 - .02, 2.3), (14.7, RY0 - .02, 2.3)], "#F0D08A", "farlit"); b(14.2, 18.1, RY0 - .46, RY0 - .2, 3.62, 4.8, "#F1EAD8", "", "farlit")
    b(TOWER[0] - .12, TOWER[0] + .12, TOWER[1] - .12, TOWER[1] + .12, 0, 5.0, "#D3D8D6", "bt"); b(TOWER[0] - .85, TOWER[0] + .85, TOWER[1] - .18, TOWER[1] + .18, 6.1, 8.4, BLUE, "", "farlit"); b(TOWER[0] - .85, TOWER[0] + .85, TOWER[1] - .18, TOWER[1] + .18, 5.0, 6.1, "#F1F4F2", "", "farlit")
    b(REDP[0] - .1, REDP[0] + .1, REDP[1] - .1, REDP[1] + .1, 0, 3.8, "#4A4F52", "bt")
    t = np.arange(12) * TAU / 12
    for s in (-1, 1):
        P = [(REDP[0] + cos(u) * 1.0, REDP[1] + s * .16, 4.75 + sin(u)) for u in (t if s < 0 else t[::-1])]
        q(P, REDC, "farlit")
    b(-21.95, -21.8, -16.8, 13.2, 0, 1.3, "#C3C2B8"); b(-22, 22, 13.2, 13.38, 0, .95, "#B3AEA2"); b(-11.8, -3.4, -21.5, -19, -.6, .45, "#5E8F42"); b(-.2, 2.2, -21.5, -19, -.6, .45, "#5E8F42")
    a.done(coll, (0, 0, 0), None, occ=None)


# ============================================================================ 检查图：真地形、真富士山做背景
def backdrop(tag, road="#8A8C8E"):
    """把地图里这块地四周的地形、富士山、附近的路和房子摆进来（只在出图时用，不导出）。"""
    F = _boot.load("m5_fuji")
    D = json.load(open(os.path.join(MAP, "fuji.json"), encoding="utf-8"))
    s, N, C = D["sights"][tag], F.N, F.CELL
    z = np.fromfile(os.path.join(MAP, "fuji-height.bin"), "<u2").reshape(N, N) / 65535 * (D["zmax"] - D["zmin"]) + D["zmin"]
    m = PG.mat_vcol("MAT_STAGE_Land")

    def sheet(name, I, J, col, sink=None):
        X_, Y_ = np.meshgrid(F.X0 + I * C, F.Y0 + J * C)
        Z = z[np.ix_(J, I)].copy()
        u, v = F.local(s, X_, Y_)
        if sink:
            Z[(np.abs(u) < sink) & (np.abs(v) < sink)] -= 40
        n, V = len(I), np.stack([u.ravel(), v.ravel(), (Z - s["z"]).ravel()], 1)
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(J) - 1) for i in range(n - 1)])
        me.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.column_stack([col(Z.ravel()), np.ones(len(V))]).astype(np.float32).ravel())
        me.shade_smooth()
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
    top = D["summit"][2]
    lin = lambda h: K.to_lin(h)

    def tint(Z):
        k = np.clip((Z / top - .52) / .10, 0, 1)[:, None]
        g = np.clip((Z - 260) / 200, 0, 1)[:, None]
        return (lin("#7FA84E") * (1 - g) + lin("#5E7F5A") * g) * (1 - k) + (lin("#5B6F92") * (1 - np.clip((Z / top - .66) / .1, 0, 1)[:, None]) + lin("#F4F6FA") * np.clip((Z / top - .66) / .1, 0, 1)[:, None]) * k
    i0, j0 = int((s["x"] - F.X0) / C), int((s["y"] - F.Y0) / C)
    sheet("STAGE_Near", np.arange(i0 - 60, i0 + 61), np.arange(j0 - 60, j0 + 61), tint)
    sheet("STAGE_Far", np.arange(0, N, 8), np.arange(0, N, 8), tint, 330)
    a = T.Asm("STAGE_Town", 9)
    h = lambda x, y: float(F.height_at(z, x, y)) - s["z"]
    for r in D["roads"] + D["rails"]:
        q = F.resample(np.array(r["p"], float), 3.0)
        q = q[np.hypot(q[:, 0] - s["x"], q[:, 1] - s["y"]) < 170]
        if len(q) < 3:
            continue
        w = r.get("w", 3.0) / 2
        d = np.gradient(q, axis=0)
        d /= np.hypot(*d.T)[:, None]
        for e0, e1, up, col in ((-w, w, .09, road), (w, w + 1.6, .21, "#B9B2A2"), (-w - 1.6, -w, .21, "#B9B2A2")) if "w" in r else ((-1.5, 1.5, .10, "#9C9084"), (-.60, -.53, .25, "#A9ADAE"), (.53, .60, .25, "#A9ADAE")):
            V = []
            for p, t in zip(q, d):
                for e in (e0, e1):
                    x, y = p[0] - t[1] * e, p[1] + t[0] * e
                    V.append((*map(float, F.local(s, x, y)), h(x, y) + up))
            keep = [i for i in range(len(q) - 1) if np.hypot(*(q[i + 1] - q[i])) < 8]
            a.put(K.Piece(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in keep]).box_uv(), "far", col, 0)
    H = np.fromfile(os.path.join(MAP, "fuji-town.bin"), "<f4").reshape(-1, 6)
    P = F.footprints()
    for x, y, zz, yaw, k, _ in H[np.hypot(H[:, 0] - s["x"], H[:, 1] - s["y"]) < 150]:
        (w, dd), n = P[int(k)], D["kinds"][int(k)]
        u, v = F.local(s, x, y)
        with a.at((float(u), float(v), float(zz) - s["z"]), float(yaw) - s["yaw"]):
            tall = 14 if n == "Flat5" else 23 if n == "Flat8" else 5.4
            a.put(box(-w * .42, w * .42, -dd * .42, dd * .42, -2, tall, "b"), "far", "#D9CDB6", .06)
            if tall < 9:
                q4 = [(-w / 2, -dd / 2, tall), (w / 2, -dd / 2, tall), (w / 2, dd / 2, tall), (-w / 2, dd / 2, tall)]
                a.put(K.Piece(q4 + [(-w * .2, 0, tall + dd * .22), (w * .2, 0, tall + dd * .22)], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]), "far", "#7F868C", .08)
    c = K.ensure_coll("STAGE")
    a.done(c, (0, 0, 0), None, occ=None)
    # 替身树：标记点上戳一团，看挡不挡
    for e in [e for e in bpy.data.objects if e.name.startswith("MARK_tree")]:
        t = T.Asm("STAGE_" + e.name, 3)
        hh = float(e.get("h", 6))
        t.put(R.ball(hh * .30, hh * .30, hh * .34, 10, 7).move(*e.location).move(0, 0, hh * .66), "far", "#E9B7C6" if e.get("kind") == "sakura" else "#6E9A4C", 0)
        t.put(K.lathe([(.18, -.3), (.12, hh * .5)], 8).move(*e.location), "far", "#6B5140", 0)
        t.done(c, (0, 0, 0), None, occ=None)
    for e in [e for e in bpy.data.objects if e.name.startswith("MARK_folk")]:                       # 替身人：1.65 米
        t = T.Asm("STAGE_" + e.name, 3)
        with t.at(tuple(e.location), e.rotation_euler[2]):
            t.put(K.lathe([(.13, 0), (.16, .5), (.20, 1.0), (.21, 1.32), (.08, 1.42), (.10, 1.50), (.11, 1.58), (.001, 1.66)], 10), "far", ("#4F5F7A", "#8C4A3E", "#D9C9A6")[len(e.name) % 3], 0, smooth=True)
            t.put(box(-.05, .05, -.24, -.10, 1.50, 1.56), "far", "#E9C9A6", 0)
        t.done(c, (0, 0, 0), None, occ=None)


def snap(pack, coll, views):
    for ob in coll.objects:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    if MAP and not pack.endswith("_far"):
        backdrop(pack)
    elif MAP:
        backdrop(pack[:-4])
    sc = bpy.context.scene
    if NIGHT:                                                                    # 夜：整张压暗、偏蓝，自己亮的材质已经预先提过亮
        sc.view_settings.exposure = -2.55
    only = [q for q in os.environ.get("M16_VIEWS", "").split(",") if q]
    for name, eye, look, lens, res in views:
        if not only or name in only:
            K.shoot(os.path.join(SHOT, "%s_%s%s.png" % (pack, name, "_night" if NIGHT else "")), eye, look, lens, res, int(os.environ.get("M16_SAMPLES", 8)))


CLASSIC = ((-2.6, -30.8, 1.10), (-2.35, 0, 4.4))                                 # 马路对侧的车道边；再往后 1 m 就是对面的店
VIEWS = [("classic", *CLASSIC, 34, (1200, 900)), ("mid", (-3.4, -19.6, 1.5), (-3.2, 0, 3.4), 24, (1200, 900)), ("eye", (-7.6, -6.0, 1.7), (-2.6, 0, 1.75), 24, (1300, 850)), ("door", (-4.6, -3.4, 1.75), (-4.9, 3.0, 1.55), 20, (1300, 900)),
         ("in_a", (-4.6, 1.3, 1.75), (3.6, 8.6, 1.2), 20, (1300, 850)), ("in_b", (-3.6, 2.3, 1.75), (-11.8, 6.2, 1.2), 20, (1300, 850)), ("in_c", (5.2, 8.2, 1.75), (-3.0, 2.2, 1.0), 20, (1300, 850)), ("in_d", (-3.35, 8.2, 1.7), (3.0, 1.4, 1.1), 22, (1200, 800)),
         ("bins", (-11.4, -3.6, 1.6), (-9.2, 0, 1.0), 28, (1200, 850)), ("cross", (20.9, -31.6, 1.35), (17.2, 0, 4.2), 32, (1200, 900)), ("soba", (13.2, -7.2, 1.7), (15.6, 1.2, 2.3), 24, (1300, 850)), ("soba_door", (12.6, -1.5, 1.7), (14.6, 4.0, 1.55), 24, (1300, 850)), ("soba_in", (12.9, 1.7, 1.85), (16.6, 6.2, 1.35), 19, (1300, 850)), ("soba_b", (18.9, 4.4, 1.8), (13.2, 2.4, 1.2), 19, (1300, 850)), ("west", (-19.6, -4.4, 1.75), (-13.2, 6.0, 1.9), 23, (1300, 850)), ("dock", (-17.4, 2.6, 1.65), (-13.0, 3.6, 1.5), 22, (1200, 850)), ("till", (-7.0, 3.4, 1.6), (-9.8, 5.4, 1.2), 24, (1200, 850)), ("corner", (12.2, -26.0, 1.9), (17.6, -18.0, 1.6), 26, (1200, 850)),
         ("top", (-24, -40, 30), (0, -4, 0), 32, (1400, 950)), ("roof", (-19, 24, 13), (-2, 4, 2.6), 30, (1400, 900)), ("back", (13.5, 14.2, 2.9), (0, 11.0, 1.4), 24, (1300, 800)), ("left", (-20.6, -5.5, 1.7), (-14.2, 4.0, 1.4), 22, (1300, 850)), ("alley", (9.0, -4.6, 1.7), (8.6, 5.0, 1.4), 24, (1100, 850)), ("front", (-3, -52, 9), (-1, 0, 1.5), 34, (1500, 750))]
PACKS = dict(konbini=(konbini, VIEWS), konbini_far=(konbini_far, [q for q in VIEWS if q[0] in ("front", "top", "roof")]))


def run(packs, pre, sheets, limit=5_000_000, more=None):
    """命令行入口，两个景点共用：建、导出、并缓冲、出图。more(前缀) 再补本景点自己的材质。"""
    for n in [q for q in K.argv() if not q.startswith("-")] or list(packs):
        build, views = packs[n]
        K.stage(floor=None)
        for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M8_S", pre))]:
            bpy.data.materials.remove(m)
        base_mats(pre, sheets)
        if more:
            more(pre)
        os.environ.pop("M4_REPAINT", None)                                       # 只重画一遍：第二个包再画会画出一张空白，还盖掉磁盘上的
        for m in M.list:                                                         # 和网页一样剔掉背面
            m.use_backface_culling = "double" not in m.get("wb_web", "double")
        coll = K.ensure_coll("AST_M16_" + n)
        print("【%s】" % n, flush=True)
        build(coll)
        if not PART and not os.environ.get("M16_DRY"):
            X.export(n, coll)
            st = dedupe(n)
            print("【%s】三角 %d，bin %d 字节" % (n, st["tris"], st["bytes"]), flush=True)
            if st["bytes"] >= (70_000 if n.endswith("_far") else limit):
                raise SystemExit("超出体积上限")
        if SHOT:
            snap(n, coll, views)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    run(PACKS, "MAT_M16_Kon_", dict(ksign=SIGN, kgoods=GOODS))
