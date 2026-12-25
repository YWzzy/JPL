"""《风过青湾》M12 银山温泉：七种旅馆、街道河渠桥梁、瀑布，导出 ginzan_inns / ginzan_street 两个资产包，并写 roam/ginzan.json。

    B=/Applications/Blender.app/Contents/MacOS/Blender
    nice -n 10 $B -b -t 2 --factory-startup --python-exit-code 1 --python scripts/m12_ginzan.py -- inns     # 或 street / site
只写布局、不建模：-- site。M12_ONLY=A,F 只建这几栋（不覆盖资产包，导到 M12_OUT 目录，看样子用）。
祭典摊位的模型也在这里（build_matsuri），但由 m12_sajiki.py 调用并导出 matsuri；室内在 m12_rooms.py。

全镇的位置只在 SITE、INNS、BRIDGES、WEIRS 里改，跑完把 ginzan.json 一起写出去；网页端 roam/ginzan.js 照它刻山谷、摆房子。
镇子的坐标：s 沿银山川往上游，v 往左岸，z 离镇中心街面多高。河道是一条缓弯，warp() 把直的 (s, v, z) 弯过去，街面每米升 SLOPE。
房子的坐标：正面朝 −Y，正面墙在 y=0，x 居中，街面 z=0。店名、招牌都是原创，外形按大正到昭和初的木造多层旅馆做，不对应真实的哪一家。
瓦、灰泥、纸窗、栏杆、积雪的做法和贴图全部借 m8_ryokan，画风才一致。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
SITE = dict(x=11060.0, y=5770.0, z=168.5, yaw=0.0, slope=.012, amp=4.2, phase=12.0, wave=44.0, half=3.35, street=7.3, s0=-112.0, s1=100.0, fall=133.0, fallH=21.0)
# (种类, s, 哪一岸 1 左 −1 右)
INNS = [("F", -92.5, 1), ("C", -76.5, 1), ("D", -61.2, 1), ("B", -41.0, 1), ("E", -25.0, 1), ("A", -7.2, 1), ("D", 7.0, 1), ("C", 22.3, 1), ("B", 40.0, 1), ("G", 60.4, 1), ("F", 74.2, 1),
        ("G", -92.0, -1), ("B", -77.6, -1), ("C", -60.6, -1), ("E", -37.0, -1), ("D", -22.4, -1), ("F", -10.6, -1), ("G", 3.4, -1), ("C", 21.0, -1), ("B", 39.6, -1)]
BRIDGES = [("brown", -51.0), ("dark", -1.5), ("pale", 48.0), ("red", 88.0)]
WEIRS = [-104.0, -66.0, -28.0, 12.0, 56.0, 98.0, 130.0]      # 每道小堰上下游水面差半米
FRONT = dict(A=(-1.25, 2.4), B=(1.40, 2.5), C=(0, 2.4), D=(0, 1.8), E=(2.6, 2.0), F=(0, 5.4), G=(0, 3.3))     # 各种楼正面不能摆东西的一段：(中心, 半宽)
DEEP = 2.55                                                   # 水面比街面低多少
NAMES = ["月見楼", "白銀屋", "雪見荘", "川音館", "古湯屋", "銀山荘", "松月館"]


def curve(s):
    return SITE["amp"] * math.sin((s + SITE["phase"]) / SITE["wave"])


def slope_y(s):
    return SITE["amp"] / SITE["wave"] * math.cos((s + SITE["phase"]) / SITE["wave"])


def levels():
    """每段水面 [s0, s1, z]。"""
    e = [-240.0] + WEIRS
    return [[a, b, round((max(a, -112) + b) / 2 * SITE["slope"] - DEEP, 3)] for a, b in zip(e[:-1], e[1:])]


def write_site():
    out = os.path.join(os.path.dirname(S), "网页预览", "public", "roam", "ginzan.json")
    doc = dict(note="由 scripts/m12_ginzan.py 生成，不要手改", **SITE, deep=DEEP, inns=[[k, s, e] for k, s, e in INNS], bridges=[[k, s] for k, s in BRIDGES], levels=levels(), names=NAMES)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("写出", out)


if __name__ == "__main__" and sys.argv[-1] == "site":
    write_site()
    sys.exit(0)

spec = importlib.util.spec_from_file_location("m8_ryokan", S + "/m8_ryokan.py")
Y = importlib.util.module_from_spec(spec)
sys.modules["m8_ryokan"] = Y
spec.loader.exec_module(Y)
R, T, K, X, PG = Y.R, Y.T, Y.K, Y.X, Y.PG

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
fill, ln, dot, write, at = R.fill, R.ln, R.dot, R.write, R.at
SIDES = (-1, 1)
PRE = "TEX_M12_Ginzan_"
DARK, DARK2, CREAM, VERM, IRON = "#40302A", "#574036", "#F1E9D8", "#B23A2C", "#33302F"

# ============================================================================ 字
_KI = [[(.04, .70), (.42, .70)], [(.23, .97), (.23, .03)], [(.22, .66), (.04, .30)], [(.25, .62), (.42, .40)]]
GLYPH = {
    "見": [[(.24, .94), (.24, .36), (.76, .36), (.76, .94), (.24, .94)], [(.24, .75), (.76, .75)], [(.24, .56), (.76, .56)], [(.40, .36), (.34, .16), (.08, .03)], [(.60, .36), (.60, .10), (.92, .08), (.94, .24)]],
    "白": [[(.52, .99), (.40, .82)], [(.18, .82), (.18, .05), (.82, .05), (.82, .82), (.18, .82)], [(.18, .44), (.82, .44)]],
    "銀": [[(.24, .97), (.04, .70)], [(.24, .97), (.46, .72)], [(.12, .66), (.36, .66)], [(.08, .46), (.42, .46)], [(.25, .66), (.25, .08)], [(.12, .34), (.17, .20)], [(.37, .34), (.32, .20)], [(.03, .06), (.46, .10)],
          [(.56, .92), (.88, .92), (.88, .52), (.56, .52)], [(.56, .72), (.88, .72)], [(.56, .92), (.56, .06), (.72, .14)], [(.70, .50), (.80, .24), (.97, .05)], [(.90, .38), (.76, .28)]],
    "川": [[(.20, .92), (.20, .40), (.08, .06)], [(.50, .88), (.50, .14)], [(.82, .94), (.82, .04)]],
    "音": [[(.50, .99), (.50, .88)], [(.16, .86), (.84, .86)], [(.34, .80), (.40, .64)], [(.66, .80), (.60, .64)], [(.06, .60), (.94, .60)], [(.26, .46), (.26, .03), (.74, .03), (.74, .46), (.26, .46)], [(.26, .25), (.74, .25)]],
    "楼": _KI + [[(.72, .98), (.72, .52)], [(.48, .76), (.97, .76)], [(.56, .94), (.62, .84)], [(.90, .94), (.82, .84)], [(.70, .74), (.50, .56)], [(.74, .74), (.96, .56)], [(.66, .48), (.54, .20), (.92, .03)], [(.86, .40), (.76, .16), (.48, .03)], [(.46, .34), (.98, .34)]],
    "旅": [[(.24, .98), (.24, .84)], [(.04, .80), (.46, .80)], [(.20, .80), (.16, .36), (.03, .06)], [(.20, .54), (.40, .54), (.36, .10), (.26, .14)], [(.60, .97), (.48, .74)], [(.58, .84), (.96, .84)], [(.90, .68), (.56, .56)], [(.60, .60), (.60, .06), (.70, .14)], [(.74, .60), (.80, .30), (.97, .05)], [(.92, .46), (.80, .34)]],
    "松": _KI + [[(.62, .92), (.50, .60)], [(.78, .92), (.96, .58)], [(.70, .54), (.52, .10), (.90, .14)], [(.82, .30), (.94, .04)]],
    "古": [[(.06, .72), (.94, .72)], [(.50, .96), (.50, .42)], [(.22, .42), (.22, .06), (.78, .06), (.78, .42), (.22, .42)]],
    "氷": [[(.50, .97), (.50, .06), (.40, .12)], [(.24, .88), (.34, .78)], [(.10, .62), (.38, .62), (.26, .34), (.06, .14)], [(.86, .78), (.58, .56)], [(.54, .58), (.70, .30), (.95, .10)]],
    "祭": [[(.30, .97), (.20, .76), (.05, .60)], [(.28, .84), (.46, .84), (.32, .58), (.08, .38)], [(.22, .72), (.32, .66)], [(.54, .88), (.88, .88), (.72, .66)], [(.56, .80), (.72, .56), (.95, .42)], [(.34, .48), (.66, .48)], [(.16, .34), (.84, .34)], [(.50, .34), (.50, .02), (.42, .07)], [(.32, .24), (.20, .08)], [(.68, .24), (.82, .08)]],
    "花": [[(.06, .84), (.94, .84)], [(.34, .97), (.34, .74)], [(.66, .97), (.66, .74)], [(.34, .68), (.22, .44), (.06, .28)], [(.25, .50), (.25, .03)], [(.86, .58), (.52, .36)], [(.54, .68), (.54, .12), (.90, .08), (.93, .26)]],
    "屋": [[(.16, .92), (.86, .92), (.86, .70), (.16, .70)], [(.16, .92), (.16, .40), (.05, .04)], [(.28, .56), (.92, .56)], [(.52, .56), (.36, .38), (.78, .40)], [(.68, .48), (.84, .36)], [(.30, .22), (.88, .22)], [(.58, .36), (.58, .04)], [(.22, .04), (.96, .04)]],
    "館": [[(.24, .98), (.03, .70)], [(.24, .98), (.44, .76)], [(.12, .70), (.36, .70), (.36, .42), (.12, .42)], [(.12, .56), (.36, .56)], [(.12, .70), (.12, .08), (.26, .16)], [(.24, .34), (.42, .08)], [(.74, .99), (.74, .88)], [(.52, .72), (.52, .86), (.97, .86), (.97, .72)], [(.60, .70), (.60, .03)], [(.60, .70), (.90, .70), (.90, .46), (.60, .46)], [(.60, .32), (.92, .32), (.92, .05), (.60, .05)]],
    "山": [[(.50, .95), (.50, .10)], [(.12, .62), (.12, .10), (.88, .10), (.88, .62)]], "月": [[(.28, .94), (.28, .34), (.10, .04)], [(.28, .94), (.78, .94), (.78, .06), (.64, .12)], [(.28, .66), (.78, .66)], [(.28, .40), (.78, .40)]],
    "火": [[(.24, .70), (.16, .46)], [(.82, .74), (.68, .50)], [(.50, .95), (.48, .50), (.08, .04)], [(.50, .52), (.66, .22), (.94, .04)]],
    "そ": [[(.28, .88), (.72, .88), (.20, .52), (.88, .56), (.52, .36), (.48, .16), (.76, .05)]], "ば": [[(.18, .92), (.14, .40), (.20, .08)], [(.38, .66), (.84, .68)], [(.64, .92), (.64, .18), (.48, .08), (.42, .20), (.60, .24), (.86, .08)], [(.82, .96), (.87, .86)], [(.93, .98), (.98, .88)]],
    "カ": [[(.12, .70), (.84, .70), (.78, .10), (.62, .14)], [(.46, .96), (.42, .50), (.12, .06)]], "レ": [[(.26, .92), (.26, .10), (.50, .20), (.86, .52)]], "ー": [[(.10, .50), (.90, .50)]],
    "パ": [[(.36, .76), (.28, .40), (.08, .10)], [(.58, .76), (.74, .44), (.92, .12)], [(.80, 1.04), (.95, .97), (.98, .82), (.84, .72), (.68, .78), (.66, .94), (.80, 1.04)]], "ン": [[(.14, .82), (.38, .66)], [(.12, .12), (.50, .24), (.90, .72)]],
    "や": [[(.10, .62), (.60, .80), (.90, .62), (.72, .40), (.56, .46)], [(.46, .96), (.56, .80)], [(.28, .90), (.52, .03)]], "き": [[(.18, .78), (.80, .84)], [(.16, .58), (.84, .64)], [(.40, .98), (.68, .38)], [(.26, .30), (.34, .10), (.72, .06)]],
    "た": [[(.10, .76), (.58, .80)], [(.36, .97), (.14, .08)], [(.52, .54), (.88, .54)], [(.50, .24), (.60, .08), (.92, .08)]], "こ": [[(.24, .80), (.76, .80), (.62, .66)], [(.22, .30), (.34, .10), (.80, .12)]],
    "り": [[(.30, .90), (.28, .50), (.36, .42)], [(.70, .92), (.72, .46), (.48, .04)]], "ん": [[(.52, .96), (.12, .06), (.38, .42), (.54, .34), (.56, .08), (.74, .06), (.92, .34)]], "ご": [[(.20, .78), (.66, .78), (.54, .66)], [(.18, .30), (.30, .10), (.76, .12)], [(.76, .96), (.82, .84)], [(.90, .98), (.96, .86)]],
    "金": [[(.50, .98), (.06, .60)], [(.50, .98), (.94, .60)], [(.28, .62), (.72, .62)], [(.16, .42), (.84, .42)], [(.50, .62), (.50, .08)], [(.28, .32), (.36, .16)], [(.72, .32), (.64, .16)], [(.06, .06), (.94, .06)]],
    "魚": [[(.38, .98), (.12, .70)], [(.36, .88), (.70, .88), (.58, .72)], [(.20, .70), (.20, .28), (.80, .28), (.80, .70), (.20, .70)], [(.20, .49), (.80, .49)], [(.50, .70), (.50, .28)], [(.16, .18), (.08, .02)], [(.38, .18), (.40, .04)], [(.60, .18), (.64, .04)], [(.82, .18), (.92, .02)]],
}
for _c, _g in GLYPH.items():
    T.GLYPH.setdefault(_c, _g)

# ============================================================================ 图集：只留用得到的，再加自己的
_keep = {k: Y.CELLS[k] for k in ("blank", "mon", "lit_a", "lit_b", "lit_c", "lit_d", "lit_e", "lit_f", "lantern")}
Y.CELLS.clear()
Y.CELLS.update(_keep)
Y.ART.clear()
cell = Y.cell


def _name(i, text):
    lite = i % 3 != 1
    base = "#F0E6CF" if lite else "#3B2B24"

    @cell("sign_%d" % i, 160, 512, base)
    def _(p, r, W):
        fill(p, 0, 0, W, 1, ["#F3E9D1", "#EEE3C9", "#F7EFDC"] if lite else ["#463229", "#3B2B24", "#4E382D"], n=5, horiz=False, over=1.04, grain=.10)
        for q in (.018, W - .018):
            ln(p, q, .02, q, .98, .012, "#6A3A2E" if lite else "#B99652")
        for q in (.018, .982):
            ln(p, .02, q, W - .02, q, .012, "#6A3A2E" if lite else "#B99652")
        for k, c in enumerate(text):
            write(p, r, c, W / 2 - .112, .705 - k * .262, .224, "#2C221E" if lite else "#EBD398", w=.150)
        dot(p, W / 2, .075, .070, "#A8382E", 1.0)


for _i, _t in enumerate(NAMES):
    _name(_i, _t)


@cell("andon", 320, 448, "#F6EBD0")
def _(p, r, W):
    """街角那只大灯箱：旅館。"""
    Y._lit()(p, r, W)
    write(p, r, "旅", W / 2 - .19, .50, .38, "#2A211D", w=.150)
    write(p, r, "館", W / 2 - .19, .09, .38, "#2A211D", w=.150)


@cell("andon2", 320, 448, "#F6EBD0")
def _(p, r, W):
    Y._lit()(p, r, W)
    write(p, r, "湯", W / 2 - .28, .24, .56, "#8E2F2A", w=.150)


def _panel(p, W, sky):
    fill(p, 0, 0, W, 1, sky, n=9, over=1.05, grain=.06)


def _rim(p, W):
    for a in ((.02, .02, W - .02, .02), (.02, .98, W - .02, .98), (.02, .02, .02, .98), (W - .02, .02, W - .02, .98)):
        ln(p, *a, .030, "#5B3B2C")
        ln(p, *a, .010, "#C9A25A")


@cell("kote_fuji", 448, 320, "#E9DFC8")
def _(p, r, W):
    """鏝絵：富士日出。灰泥堆塑再上色，颜色旧旧的。"""
    _panel(p, W, ["#EADFC6", "#E6D6B6", "#F0E8D4"])
    dot(p, W * .76, .72, .25, "#C9473A")
    dot(p, W * .76, .72, .20, "#D65B47")
    R.fuji(p, r, W * .42, .20, W * .84, .62, "#4F7FA0", "#F8F5EC")
    for y, w in ((.40, .08), (.30, .10), (.62, .05)):
        R.cloudband(p, r, .05, W - .05, y, w, "#F6EFDF")
    for k in range(7):
        x = (k + .5) * W / 7
        for q, c in ((.13, "#3F6E8F"), (.095, "#F3EEDF"), (.06, "#4E86A6")):
            dot(p, x, .06, q * 1.7, c, .8)
    R.pine(p, r, W * .13, .10, .52)
    _rim(p, W)


@cell("kote_crane", 448, 320, "#DCE6DF")
def _(p, r, W):
    """鏝絵：松与鹤。"""
    _panel(p, W, ["#DDE6DC", "#D3E0DA", "#E8EDE2"])
    for x, y, s, e in ((.44, .56, 1.0, 1), (.98, .40, .82, -1)):
        q = lambda dx, dy: (x + dx * s * e, y + dy * s)
        for k in range(8):
            a = .35 + k * .16
            ln(p, *q(-.02, .02), *q(-.30 * cos(a), .34 * sin(a)), .050 * s, "#F8F6EF" if k < 6 else "#3A3536", "leaf")
        for k in range(5):
            ln(p, *q(-.10, -.02), *q(-.24 - .02 * k, -.10 - .035 * k), .034 * s, "#332F30", "leaf")
        for u in np.linspace(0, 1, 9):
            dot(p, *q(-.10 + .20 * u, -.02 + .02 * sin(u * 3)), .13 * s * (1 - .4 * abs(u - .4)), "#FBF9F3")
        ln(p, *q(.08, .01), *q(.18, .16), .034 * s, "#F6F3EA")
        ln(p, *q(.18, .16), *q(.27, .21), .026 * s, "#35302F")
        dot(p, *q(.27, .225), .042 * s, "#C23B30")
        ln(p, *q(.28, .21), *q(.38, .20), .012 * s, "#8A7A4E")
        for d in (-.04, .01):
            ln(p, *q(d, -.07), *q(d - .10, -.30), .010 * s, "#4A4440")
    for x, y, h in ((.10, .06, .62), (W - .12, .05, .56), (W * .52, .02, .28)):
        R.pine(p, r, x, y, h)
    _rim(p, W)


@cell("kote_carp", 448, 320, "#CFE0E2")
def _(p, r, W):
    """鏝絵：鲤跃瀑布。"""
    _panel(p, W, ["#BCD6DC", "#CBE0E2", "#A9CAD4"])
    for k in range(26):
        x = r.uniform(0, W)
        ln(p, x, r.uniform(.5, 1.0), x + r.normal(0, .02), r.uniform(.05, .45), r.uniform(.008, .022), ["#EFF5F2", "#7FB0C0", "#5E98AE"][k % 3], "leaf")
    u = np.linspace(0, 1, 40)
    bx, by = .30 + .66 * u, .30 + .34 * np.sin(u * 2.2)
    half = .118 * np.sin(pi * np.clip(.10 + .86 * u, 0, 1)) ** .75 + .012
    for dw, c, off in ((.030, "#7E2A22", 0), (0, "#D2503A", 0), (-.045, "#E07A52", .028)):                 # 一整条流线的身子，不分节
        for x, y, w in zip(bx, by, half):
            dot(p, x, y + off, max(w * 2 + dw, .01), c)
    for x, y, w in zip(bx[4:], by[4:], half[4:]):
        dot(p, x + .010, y - w * .62, w * .80, "#F7E3CF")
    for k in range(4):                                                                                    # 鳞：三排小月牙
        for j in range(8):
            q = 6 + j * 3
            dot(p, bx[q], by[q] + (k - 1.2) * half[q] * .42, .026, ["#B53D2C", "#EE9A70"][(j + k) % 2], .7)
    for a_ in (-.62, .12, .75):
        ln(p, bx[1], by[1], bx[0] - .20 * cos(a_), by[0] - .05 + .20 * sin(a_), .062, "#B53D2C", "leaf")
        ln(p, bx[1], by[1], bx[0] - .16 * cos(a_), by[0] - .05 + .16 * sin(a_), .026, "#EE9A70", "leaf")
    ln(p, .56, by[16] + .10, .72, by[24] + .19, .070, "#B53D2C", "leaf")                                  # 背鳍、胸鳍
    ln(p, .74, by[27] - .08, .62, by[27] - .24, .055, "#B53D2C", "leaf")
    dot(p, bx[-5], by[-5] + .022, .046, "#FFFFFF")
    dot(p, bx[-5] + .004, by[-5] + .022, .024, "#1E1A1A")
    for s_ in (-1, 1):
        ln(p, bx[-1], by[-1] - .02, bx[-1] + .06, by[-1] - .05 + s_ * .035, .010, "#7E2A22", "line")
    for k in range(9):
        x = (k + .5) * W / 9
        dot(p, x, .05, .17, "#EEF4F0", .8)
        dot(p, x, .035, .12, "#6FA6B8", .8)
    _rim(p, W)


@cell("noren_r", 512, 256, "#8E332B")
def _(p, r, W):
    Y._noren("#94382F", "#6E2620", "#F4E8D0", "銀山")(p, r, W)


@cell("noren_b", 512, 256, "#2F4A72")
def _(p, r, W):
    Y._noren("#2F4A72", "#223757", "#F1E9D8", "雪見")(p, r, W)


@cell("stain", 256, 384, "#E8D9A8")
def _(p, r, W):
    """大正玻璃：菱格彩窗。"""
    c = ["#E9C46A", "#7FB59A", "#D9764F", "#F3E7C4", "#6C9DB5", "#EED9A0"]
    for i in range(-1, 6):
        for j in range(-1, 9):
            x, y = (i + .5 * (j % 2)) * W / 4, j / 8 * 1.0
            for k in range(3):
                at(p, [(x + W / 8, y + (k - 1) * .035)], W / 4 * (1 - abs(k - 1) * .5), .05, [c[(i * 2 + j) % 6]], 0, "flat", da=0)
    for i in range(-4, 9):
        ln(p, i * W / 4, 0, i * W / 4 + W, 1.0, .010, "#4A3E36")
        ln(p, i * W / 4, 1.0, i * W / 4 + W, 0, .010, "#4A3E36")


def _stall(name, text, base, ink, stripe=None):
    @cell(name, 768, 192, base)
    def _(p, r, W):
        fill(p, 0, 0, W, 1, R.shades([base], (.95, 1.05), 3), n=6, over=1.05, grain=.08)
        if stripe:
            for k in range(0, 14, 2):
                fill(p, k * W / 14, .0, (k + 1) * W / 14, .16, [stripe], n=1, horiz=False, over=1.0)
                fill(p, k * W / 14, .88, (k + 1) * W / 14, 1.0, [stripe], n=1, horiz=False, over=1.0)
        h = .58
        w0 = len(text) * h * 1.08
        for k, q in enumerate(text):
            for dx, c in ((.018, "#FFFFFF" if ink != "#FFF6E0" else "#5A1E18"), (0, ink)):
                write(p, r, q, W / 2 - w0 / 2 + k * h * 1.08 + dx, .22 - dx, h, c, w=.170 if dx == 0 else .190)


_stall("st_ice", "氷", "#E9F4F6", "#C23B30", "#4E9DB8")
_stall("st_soba", "やきそば", "#D8432F", "#FFF6E0", "#F2C14E")
_stall("st_tako", "たこやき", "#F2B632", "#A3281F", "#D8432F")
_stall("st_fish", "金魚", "#3C86B0", "#FFF6E0", "#F4F1E4")
_stall("st_ringo", "りんご", "#F6E7D0", "#B9271F", "#B9271F")
_stall("st_curry", "カレーパン", "#5A3A28", "#FFF6E0", None)
_stall("st_hanabi", "花火", "#2B2F55", "#FFF6E0", "#D8A43C")
Y.pack()


def tex_art():
    def paint():
        P = R.PAGE
        pages = [np.ones((P, P, 4), np.float32) for _ in range(2)]
        pages[1][..., :3] = .5
        for i, (n, (x, y, w, h)) in enumerate(Y.ART.items()):
            _w, _h, base, wrap, fn = Y.CELLS[n]
            for pg, a in zip(pages, R.painted("M12_" + n, (w, h), (w / h, 1.0), base, wrap, 1260 + i, lambda p: fn(p, np.random.default_rng(190 + i), w / h))):
                pg[y:y + h, x:x + w] = a
        return R.store(PRE + "Art", pages)
    return K.tex(PRE + "Art", paint)


Y.tex_art = tex_art
Y.N8 = "MAT_M12_Ginzan_"
_LID = Y.Roof.lid
Y.Roof.lid = lambda s, f, **k: None                                         # 这里的楼不进人，瓦底下不用再铺望板

# 街灯把两岸的墙和石板照暖。页面同时只亮最近的六盏灯，一条街照不过来，所以这层暖光直接写进材质：按离街多远、多高算，不多花一盏灯。页面随后还要乘上那六盏灯，先除掉，灯下才不会过曝。
_c, _s = math.cos(SITE["yaw"]), math.sin(SITE["yaw"])
WASH = ("{ vec2 gq = P.xy - vec2(%.1f, %.1f); float gs = dot(gq, vec2(%.5f, %.5f)), gv = dot(gq, vec2(%.5f, %.5f)) - %.2f * sin((gs + %.1f) / %.1f), gz = P.z - %.2f - %.4f * gs, ga = abs(gv); "
        "float gw = wbNight * smoothstep(-132.0, -106.0, gs) * (1.0 - smoothstep(92.0, 120.0, gs)) * (1.0 - smoothstep(10.0, 21.0, ga)); "
        "if (gw > .003) { float gp = .5 + .5 * cos(gs * .4833), gn = mix(.46, 1.0, clamp(dot(N.xy, vec2(-%.5f, %.5f)) * -sign(gv) * .9 + .1, 0.0, 1.0)); gn = mix(gn, .62, smoothstep(.6, .9, N.z)); gn = mix(gn, .85, smoothstep(-.5, -.9, N.z)); "
        "float gh = smoothstep(-3.0, .4, gz) * mix(1.0, .36, smoothstep(3.0, 13.0, gz)); c += mix(base, vec3(.62, .60, .56), wbWhite * .8) * vec3(1.66, .96, .37) * gw * gn * gh * mix(.62, 1.12, gp * (1.0 - smoothstep(4.0, 9.0, gz))) * (1.0 - occ * .62) / max(wbLampMul(P).r, 1.0); } }"
        % (SITE["x"], SITE["y"], _c, _s, -_s, _c, SITE["amp"], SITE["phase"], SITE["wave"], SITE["z"], SITE["slope"], _s, _c))


class Mats(Y.Mats):
    def __init__(self, wash=True):
        super().__init__()
        rock = K.tex("TEX_M8_Bath_Rock")
        self.put("rock", K.mat_paint(Y.N8 + "Rock", *rock, 2.4), K.mean_hex(rock[0]))
        grav = K.tex("TEX_M8_Bath_Gravel")
        self.put("gravel", K.mat_paint(Y.N8 + "Gravel", *grav, 1.2), K.mean_hex(grav[0]))
        if wash:
            for m in self.list:
                if m.name.endswith(("Lit", "Light", "Snow", "Water")) or "wb_web" not in m:
                    continue
                w = json.loads(m["wb_web"])
                w["tail"] = (w.get("tail") or "") + WASH
                m["wb_web"] = json.dumps(w)


def _along(p):
    p.uv = np.asarray(p.uv)[:, ::-1].copy()
    return p


def foliage(a, c, rad, n, pal, L=.12, flower=None, m=0, lo=-.25):
    """一团叶子：叶片从里往外一层层长，里头暗、外头和顶上亮；flower 给花色，撒 m 朵五瓣小花。"""
    r, c, rad = a.rng, A3(*c), A3(*rad)
    D = r.normal(0, 1, (n, 3))
    D[:, 2] = np.where(D[:, 2] < lo, -D[:, 2], D[:, 2])
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    q = r.uniform(.45, 1.0, n)
    for d, t in zip(D, q):
        e = unit(d + r.normal(0, .45, 3) + A3(0, 0, .15))
        s = unit(np.cross(e, r.normal(0, 1, 3)))
        l, o = L * r.uniform(.7, 1.25), c + d * rad * t
        b = (.50 + .42 * t) * (1 + .18 * d[2])
        a.put(K.Piece([o - e * l * .4, o + s * l * .27, o + e * l * .6, o - s * l * .27], [(0, 1, 2, 3)]), "plant", pal[int(r.integers(len(pal)))], .05, k=A3(.8 * b, b, 1.12 * b).tolist() + [b], sway=np.array([0, .5, 1, .5]) * .012, nrm=np.tile(unit(d * A3(1, 1, .6) + A3(0, 0, .75)), (4, 1)))
    for _ in range(m):
        d = unit(r.normal(0, 1, 3) + A3(0, 0, .9))
        o = c + d * rad * 1.05
        s = unit(np.cross(d, A3(.3, 1, .2)))
        t, R_ = np.cross(d, s), L * r.uniform(.30, .42)
        P = [o] + [o + (s * cos(b) + t * sin(b)) * R_ * w + d * h for i in range(5) for b, w, h in ((i * TAU / 5 - .42, .72, .004), (i * TAU / 5, 1.05, .012), (i * TAU / 5 + .42, .72, .004))]
        a.put(K.Piece(P, [(0, 1 + 3 * i, 2 + 3 * i, 3 + 3 * i) for i in range(5)]), "plant", flower, .06, k=[.72] + [1.0, 1.08, 1.0] * 5, sway=.010, nrm=np.tile(unit(d + A3(0, 0, .4)), (16, 1)))


class Asm(Y.Asm):
    """多记一件事：哪些小件属于哪个部位（part），建完两两求交，查有没有互相穿插。"""
    def __init__(self, *k):
        super().__init__(*k)
        self.parts, self.now = [], None

    def add(self, piece, *k, **kw):
        super().add(piece, *k, **kw)
        self.parts.append(self.now)
        return self

    def part(self, name):
        self.now = name
        return self

    def turn(self, prof, x, y, z, col, mat="paint", n=10, **k):
        """木料转出来的柱、桶、鼓身：木纹顺着长度走，不绕圈。"""
        if mat not in ("wood", "dark"):
            return super().turn(prof, x, y, z, col, mat, n, **k)
        old = K.lathe
        K.lathe = lambda *q, **w: _along(old(*q, **w))
        try:
            return super().turn(prof, x, y, z, col, mat, n, **k)
        finally:
            K.lathe = old

    def clash(self, skip=()):
        """不该碰到一起的部位：返回 [(甲, 乙, 相交的面数, 大致在哪)]。"""
        T_ = {}
        for V, L, n, q in zip(self.V, self.L, self.T, self.parts):
            if q:
                T_.setdefault(q, []).append((V, L, n))
        trees = {}
        for q, l in T_.items():
            V, F, m = [], [], 0
            for v, ix, n in l:
                lo = ix.min()
                V.append(v)
                F += [tuple(int(i) for i in f - lo + m) for f in np.split(ix, np.cumsum(n)[:-1])]
                m += len(v)
            V = np.concatenate(V)
            trees[q] = (Y.BVHTree.FromPolygons([K.Vector(v) for v in V], F), V, F)
        out, names = [], sorted(trees)
        for i, x in enumerate(names):
            for y in names[i + 1:]:
                if (x, y) in skip or (y, x) in skip:
                    continue
                hit = trees[x][0].overlap(trees[y][0])
                if hit:
                    c = np.array([trees[x][1][list(trees[x][2][h[0]])].mean(0) for h in hit])
                    out.append((x, y, len(hit), np.round(c.min(0), 1).tolist(), np.round(c.max(0), 1).tolist()))
        return out


def roofed(a, f, col=None, lid=False, **k):
    """盖屋面连同它的雪。雪攒在另一件里，要把当前的局部坐标也借给它，不然会落到别处去。
    lid：人能走到底下抬头看的（门廊、凉棚、櫓），瓦底下要铺满望板，不然会看穿到天上。"""
    f.soffit = True
    if lid:
        f.lid = lambda q: _LID(f, q)
    Y.SR.st.append(a.st[-1])
    f.build(*([col] if col else []), **k)
    f.snow()
    Y.SR.st.pop()
    return f


def reset():
    Y.MARKS.clear()
    Y.COLS.clear()
    Y.WALKS.clear()


def helpers(coll, tag, n0=0, **props):
    """这一件的标记、碰撞、可走面：名字里带 tag，页面按它归到各栋房子。"""
    n = {}
    for kind, p, yaw, *kw in Y.MARKS:
        n[kind] = n.get(kind, 0) + 1
        kw = dict(kw[0]) if kw else {}
        T.mark(coll, "%s_%s_%s" % (kind, tag, kw.pop("name", n[kind])), tuple(float(v) for v in p), yaw, b=tag, **kw)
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
    reset()


# ============================================================================ 旅馆
def bulbs(a, x0, x1, y, z, step=2.1, r=.075):
    """檐下一排小灯泡：黑铁帽、暖白玻璃。"""
    n = max(2, int(round((x1 - x0) / step)))
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n
        a.turn([(.055, .05), (.060, .02), (.012, .10)], x, y, z, IRON, "metal", 6)
        a.orb(x, y, z - .02, r, r, r * 1.15, "#FFF0CC", "lamp", 7, 5)


def backing(a, x0, x1, z0, z1, y=.22, gap=None):
    """墙里面衬一层暗木板：格子、板缝、窗边斜着看过去是木头，不会一眼看穿到屋后的山。gap=(门左, 门右, 门顶) 处留空。"""
    for u0, u1, w0 in [(x0, x1, z0)] if not gap else [(x0, gap[0], z0), (gap[1], x1, z0), (gap[0], gap[1], gap[2])]:
        a.put(K.Piece([(u0, y, w0), (u1, y, w0), (u1, y, z1), (u0, y, z1)], [(0, 1, 2, 3)]).box_uv(a.rng), "wood", "#4A382C", 0, occ=.6)


def pent(a, x0, x1, z, out=1.12, tan=.42, y=0.0, pitch=.46, oh=(.45, .45)):
    """两层楼之间的披檐：只有朝街那一面。z 是檐口高；oh 是两头各探出多少。"""
    q = out + .10
    f = Y.Roof(a, x0 - oh[0], x1 + oh[1], y - out, y - out + 2 * q, z, tan, 0, "x", lift=.07, reach=1.6, sag=.02, over=.0, ov=out, pitch=pitch, vis=(1, 0, 0, 0), qmax=q)
    roofed(a, f, ridge=False)
    zt = z + tan * out
    a.b(x0 - max(oh[0] - .05, 0), x1 + max(oh[1] - .05, 0), y - .16, y + .02, zt + .02, zt + .16, K.srgb(Y.KAWARA) * .9, "tile", "kb")
    for s, e in ((-1, x0 - oh[0]), (1, x1 + oh[1])):                                      # 两头的封板
        V = [(e, y - out + .02, z - .16), (e, y, z - .16), (e, y, zt + .10), (e, y - out + .02, z + .05)]
        for k in (1, -1):                                                                  # 里外两面都看得见
            a.put(K.Piece([(x + (0 if k > 0 else -s * .03), y_, z_) for x, y_, z_ in (V if s * k > 0 else V[::-1])], [(0, 1, 2, 3)]).box_uv(a.rng), "wood", DARK2, 0)
    return f


def gable_wall(a, f, x, y0, y1, zb, col):
    """悬山顶两头的三角墙：从墙顶一直封到瓦底，加一根脊瓜柱和一道横木。f 的脊沿 x。"""
    s = 1 if x > 0 else -1
    yy = np.linspace(y0, y1, 13)
    top = lambda y: float(max(f.h(abs(x - f.O[0]), min(y - f.O[1], f.D - (y - f.O[1])), f.W) - .13, zb + .01))
    V = [(x, y, zb) for y in yy] + [(x, y, top(y)) for y in yy]
    n = len(yy)
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    a.put(K.Piece(V, F if s > 0 else [q[::-1] for q in F]).box_uv(a.rng), "plaster", col, 0, occ=.35)
    ym = (y0 + y1) / 2
    o = lambda d: tuple(sorted((x, x + s * d)))
    a.b(*o(.05), ym - .08, ym + .08, zb, top(ym) - .02, DARK, skip="tb", wear=.3)
    a.b(*o(.06), y0, y1, zb - .08, zb + .08, DARK, wear=.3)
    zt = zb + (top(ym) - zb) * .52
    w = (y1 - y0) / 2 * .44
    a.b(*o(.05), ym - w, ym + w, zt - .06, zt + .06, DARK, wear=.3)


def sign_v(a, *k, **kw):
    was, a.now = getattr(a, "now", None), "招牌"
    _sign_v(a, *k, **kw)
    a.now = was


def _sign_v(a, x, y, z, cell_, h=2.5, w=.62, d=.16, side=False):
    """竖招牌：木框、和纸面、里面有灯。side 时侧着挂，两面有字。"""
    if side:
        a.b(x - d / 2, x + d / 2, y - w, y, z, z + h, DARK, wear=.4)
        for s, yaw in ((-1, -pi / 2), (1, pi / 2)):
            with a.at((x + s * (d / 2 + .004), y - w / 2, z), yaw):
                a.front(cell_, -w / 2 + .03, w / 2 - .03, .04, h - .04, 0, mat="lit", occ=.1)
        for zz in (z + .25, z + h - .25):
            a.bar((x, y, zz), (x, y + .14, zz), .05, .05, IRON, "metal")
        a.B(x - d / 2 - .05, x + d / 2 + .05, y - w - .05, y + .02, z + h, z + h + .07, DARK, b=.01)
        Y.snow_bar(Y.SR, a.wp((x, y - w, z + h + .07)), a.wp((x, y, z + h + .07)), d, .09, .03, segs=1)
    else:
        a.B(x - w / 2 - .05, x + w / 2 + .05, y - d, y, z - .05, z + h + .05, DARK, b=.012)
        a.front(cell_, x - w / 2, x + w / 2, z, z + h, y - d - .004, mat="lit", occ=.1)


def andon(a, *k, **kw):
    a.part("灯箱")
    _andon(a, *k, **kw)
    a.part(None)


def _andon(a, x, y, z, w=1.15, h=1.22, cells=("andon", "andon2")):
    """挑在二楼墙角的大灯箱：三面纸、木格、小瓦顶。"""
    for q in (-.36, .36):                                                                # 铁臂，另一头固定在外廊的檐梁上
        a.bar((x + q, y - .02, z + .20), (x + q, y + .92, z + .20), .05, .06, IRON, "metal")
    a.b(x - w / 2, x + w / 2, y - w, y, z, z + h, DARK, skip="flr", wear=.3)
    for t, yaw, c in (((x, y - w - .002, z), 0, cells[0]), ((x - w / 2 - .002, y - w / 2, z), -pi / 2, cells[1]), ((x + w / 2 + .002, y - w / 2, z), pi / 2, cells[1])):
        with a.at(t, yaw):
            a.front(c, -w / 2, w / 2, 0, h, 0, mat="lit", occ=.1)
            for q0, q1, z0, z1 in ((-w / 2 - .04, -w / 2 + .05, -.05, h + .05), (w / 2 - .05, w / 2 + .04, -.05, h + .05), (-w / 2, w / 2, -.05, .06), (-w / 2, w / 2, h - .06, h + .05)):
                a.b(q0, q1, -.05, .01, z0, z1, DARK, skip="k", wear=.5)
            for k in (-1, 1):
                a.b(k * w * .18 - .010, k * w * .18 + .010, -.020, 0, h - .30, h - .06, DARK, skip="ktb")
            a.b(-w / 2, w / 2, -.022, 0, h - .32, h - .295, DARK, skip="klr")
    f = Y.Roof(a, x - w / 2 - .34, x + w / 2 + .34, y - w - .34, y + .34, z + h + .06, .46, .55, "x", lift=.10, reach=.8, sag=.02, over=.08, ov=.32, pitch=.34)
    roofed(a, f, rafters=False)
    a.mark("lantern", (x, y - w - .7, z + h * .4), 0, reach=7.5)


LEAVES, GAP, PORCH = [], [None], [None]


def leaf(x, y, w, h, z=.06, cell_="lit_a", side=1, swing=0.0, col=None, glass=.72):
    """一扇能动的门：木框、腰板、纸面，两面都做。x 是门扇中心（房子的坐标），side 往哪边拉开；swing 给角度时是平开门，转轴在外侧。"""
    LEAVES.append(dict(x=x, y=y, w=w, h=h, z=z, cell=cell_, side=side, swing=swing, col=col or DARK2, glass=glass))


def build_doors(coll, k):
    for i, d in enumerate(LEAVES):
        a = Asm("DOOR_%s_%d" % (k, i), 1900 + i)
        w, h, z, y, x = d["w"], d["h"], d["z"], d["y"], d["x"]
        g = z + d["glass"]
        with a.at((x, y, 0)):
            for q0, q1, w0, w1 in ((-w / 2, -w / 2 + .06, z, z + h), (w / 2 - .06, w / 2, z, z + h), (-w / 2 + .06, w / 2 - .06, z + h - .07, z + h), (-w / 2 + .06, w / 2 - .06, z, z + .10), (-w / 2 + .06, w / 2 - .06, g - .06, g)):
                a.b(q0, q1, -.018, .018, w0, w1, d["col"], wear=.45)
            a.b(-w / 2 + .06, w / 2 - .06, -.010, .010, z + .10, g - .06, K.srgb(d["col"]) * 1.25, skip="lrtb", wear=0)
            for q in np.linspace(-w / 2, w / 2, 6)[1:-1]:
                a.b(q - .006, q + .006, -.014, .014, z + .10, g - .06, d["col"], skip="tb")
            for bk in (False, True):
                Y.lit(a, d["cell"], -w / 2 + .06, w / 2 - .06, g, z + h - .07, .001 if bk else -.001, K.srgb("#FFF4E0"), back=bk)
            for q in np.linspace(-w / 2 + .06, w / 2 - .06, 5)[1:-1]:
                a.b(q - .008, q + .008, -.013, .013, g, z + h - .07, d["col"], skip="tb")
            for q in np.linspace(g, z + h - .07, 6)[1:-1]:
                a.b(-w / 2 + .06, w / 2 - .06, -.012, .012, q - .008, q + .008, d["col"], skip="lr")
            e = -d["side"] if not d["swing"] else -d["side"]
            for s in SIDES:                                                               # 圆拉手
                a.turn([(.034, 0), (.036, .006), (.024, .008), (.002, .003)], e * (w / 2 - .11), s * .018, z + .98, "#B9985A", "metal", 9, rot=(-s * pi / 2, 0, 0))
        o = (x, y, 0) if not d["swing"] else (x + d["side"] * w / 2, y, 0)
        a.done(coll, o, slide=float(d["side"] * (w - .02)) if not d["swing"] else 0.0, swing=float(d["swing"]), w=float(w), cx=float(x))
    LEAVES.clear()


def shell(W, D, z, gaps, front=.24, top=3.42):
    """外壳的碰撞：四面墙，门口留空。gaps = [(x0, x1, 门洞顶)]。楼上只围一圈，里头进不去的层由天花板那张可走面挡住。"""
    xs = [-W / 2]
    for g0, g1, zt in sorted(gaps):
        Y.col(xs[-1], g0, 0.0, front, -1.0, top)
        Y.col(g0, g1, 0.0, front, zt, top)
        xs.append(g1)
    Y.col(xs[-1], W / 2, 0.0, front, -1.0, top)
    Y.col(-W / 2, W / 2, 0.0, front, top, z + .3)
    Y.col(-W / 2, -W / 2 + .14, 0.0, D, -1.0, z + .3)
    Y.col(W / 2 - .14, W / 2, 0.0, D, -1.0, z + .3)
    Y.col(-W / 2, W / 2, D - .14, D, -1.0, z + .3)


def ground(a, L, kinds, noren="noren_r", door=None, porch=None):
    """一楼正面。kinds 每间一种；door 是门口那间的序号。局部 x 0…L。"""
    n = len(kinds)
    px = list(np.linspace(.09, L - .09, n + 1))
    gap = (px[door] + .085, px[door + 1] - .085) if door is not None else None
    Y.frame_wall(a, L, px, gap=gap)
    backing(a, .02, L - .02, .0, GZ, gap=gap and (gap[0] - .02, gap[1] + .02, 2.62))
    for i, k in enumerate(kinds):
        u, v = px[i], px[i + 1]
        if i == door:
            x0, x1 = u + .085, v - .085
            a.b(x0, x1, -.45, .30, -.05, .06, "#A8A296", "stone", "k", wear=.6)
            Y.plast(a, x0, x1, 2.71, 3.18)
            for e, q in ((-1, x0), (1, x1)):                                                  # 门洞两侧：把墙的厚度封上，门扇拉开时藏在里头
                a.b(*sorted((q, q + e * .10)), .0, .28, .06, 2.71, DARK2, skip="tb", wear=.3)
            a.b(x0, x1, .0, .28, 2.60, 2.72, DARK2, skip="lr", wear=.3)
            a.b(x0, x1, .02, .26, .02, .062, "#7E5A40", skip="lrb", wear=.6)
            for j in (-1, 1):
                leaf(-L / 2 + (x0 + x1) / 2 + j * ((x1 - x0) / 4 - .02), .13 + .05 * (j > 0), (x1 - x0) / 2 + .05, 2.54, cell_="lit_b" if j > 0 else "lit_a", side=j)
            GAP[0] = (x0 - L / 2, x1 - L / 2, 2.60)
            c = (x0 + x1) / 2
            w = x1 - x0 - .10
            a.tube([(c - w / 2 - .06, -.16, 2.58), (c + w / 2 + .06, -.16, 2.58)], .022, "#6B4B36", "wood", 6)
            q = max(3, int(round(w / .62)))
            for j in range(q):                                                             # 门帘：一幅幅垂着，自己会轻轻晃
                e0, e1 = c - w / 2 + w * j / q + .012, c - w / 2 + w * (j + 1) / q - .012
                nz = 5
                zz = np.linspace(2.60, 1.86, nz)
                V = [(x, -.16 + .018 * sin(i_ * 1.4 + j * 2 + s_ * 1.2), z) for i_, z in enumerate(zz) for s_, x in enumerate((e0, (e0 + e1) / 2, e1))]
                F = [(3 * i_ + s_ + 3, 3 * i_ + s_ + 4, 3 * i_ + s_ + 1, 3 * i_ + s_) for i_ in range(nz - 1) for s_ in range(2)]
                st = lambda x, z: ((x - (c - w / 2)) / w, (z - 1.86) / .74)
                uv = np.array([st(V[k_][0], V[k_][2]) for f_ in F for k_ in f_])
                a.put(K.Piece(V, F, None, Y.cuv(noren, uv)), "art", "#FFFFFF", 0, sway=np.repeat(np.linspace(0, .045, nz), 3), smooth=True, occ=.2)
            for e in ((x0 - .28, x1 + .28) if porch else (x0 - .30, x1 + .30)):
                Y.lantern_box(a, e, -.20, 1.98, .24, .40)
            a.mark("lantern", (c, -.9, 2.1), 0, reach=6.5)
            a.mark("door", (c, -.35, .06), 0)
        else:
            Y.bay(a, u, v, k)
    PORCH[0] = None
    if porch and door is not None:                                                         # 门廊：山墙朝街，后沿停在外廊外面；披檐在这一段断开，互不相穿
        c, w = (gap[0] + gap[1]) / 2, (gap[1] - gap[0]) / 2 + .55
        PORCH[0] = (c - L / 2 - w - .60, c - L / 2 + w + .60)
        f = Y.Roof(a, c - w - .35, c + w + .35, -2.02, -1.02, 2.62, .34, 0, "y", lift=.04, reach=1.0, sag=-.06, over=0, ov=.9, pitch=.40, vis=(1, 1, 1, 1))
        a.part("门廊顶")
        roofed(a, f, lid=True)
        a.part("门廊")
        for s in SIDES:
            a.put(PG.loft([[(c + s * w + sx * q, -1.62 + sy * q, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, z in ((.20, -.1), (.20, .12), (.13, .20))]), "stone", "#B9B4A8", 0)
            a.B(c + s * w - .08, c + s * w + .08, -1.70, -1.54, .18, 2.38, DARK, b=.016)
            a.beam((c + s * w, -1.54, 2.28), (c + s * w, -.12, 2.28), .12, .14, DARK, b=.012)      # 拉回墙边的枋，落在贴墙的副柱上
            a.B(c + s * w - .065, c + s * w + .065, -.25, -.12, .0, 2.36, DARK, b=.012)
            Y.col(*sorted((c + s * w - .08, c + s * w + .08)), -.26, .0, 0, 2.4, a.yaw(), tuple(a.wp((0, 0, 0))))
            Y.col(*sorted((c + s * w - .14, c + s * w + .14)), -1.76, -1.48, 0, 2.8, a.yaw(), tuple(a.wp((0, 0, 0))))
        a.beam((c - w - .12, -1.62, 2.28), (c + w + .12, -1.62, 2.28), .14, .18, DARK, b=.014)
        top = lambda x: float(f.h(.4, min(x - (c - w - .35), (c + w + .35) - x), f.W)) - .26           # 山花板跟着屋面的斜线裁
        xx = np.linspace(c - w - .06, c + w + .06, 13)
        V = [(x, -1.60, 2.36) for x in xx] + [(x, -1.60, max(top(x), 2.365)) for x in xx]
        for back in (False, True):
            F = [(i, i + 1, 14 + i, 13 + i) for i in range(12)]
            a.put(K.Piece([(x, y + (.05 if back else 0), z) for x, y, z in V], [q[::-1] for q in F] if back else F).box_uv(a.rng), "plaster", Y.PLAS, 0, occ=.35)
        a.b(c - w - .30, c + w + .30, -.882, -.02, 2.72, 2.77, DARK2, wear=.3)                          # 门廊顶和墙之间搭一层平板，进门这一步不露天
        for q in np.linspace(c - w - .1, c + w + .1, 6):
            a.b(q - .03, q + .03, -.875, -.02, 2.66, 2.72, DARK, skip="kt", wear=.3)
        with a.at((c, -1.61, 2.52), 0):
            a.B(-.50, .50, -.045, 0, 0, .24, "#3A2A22", b=.01)
        a.part(None)


def flank(a, side, z0, z1, n, wins=(), base=True):
    """侧面和背面：木骨灰泥，零星几扇亮着的窗。"""
    t, yaw, L = side
    with a.at(t, yaw):
        backing(a, .02, L - .02, z0, z1, .12)
        px = np.linspace(.09, L - .09, n + 1)
        for x in px:
            a.b(x - .075, x + .075, -.045, .02, z0, z1, DARK, skip="ktb", wear=.3)
        for z in (z0 + .06, (z0 + z1) / 2 + .15, z1 - .10):
            a.b(0, L, -.040, .02, z - .07, z + .07, DARK, skip="klr", wear=.3)
        for i in range(n):
            u, v = px[i] + .075, px[i + 1] - .075
            if i in wins and v - u > .8:
                c, w = (u + v) / 2, min(1.3, v - u - .3)
                zc = z0 + .95
                Y.plast(a, u, v, z0, z1, holes=[(c - w / 2, zc, w, 1.15)])
                ce, ti = Y.pick_lit(a)
                Y.lit(a, ce, c - w / 2, c + w / 2, zc, zc + 1.15, .03, ti)
                Y.kumiko(a, c - w / 2, c + w / 2, zc, zc + 1.15, .02, 4, 3, DARK2)
                a.b(c - w / 2 - .06, c + w / 2 + .06, -.10, .02, zc - .07, zc, DARK2, skip="k")
            elif base and i % 2 == 0:
                Y.boards(a, u, v, z0, (z0 + z1) / 2 + .10, DARK2, .26)
                Y.plast(a, u, v, (z0 + z1) / 2 + .10, z1)
            else:
                Y.plast(a, u, v, z0, z1)


GZ, SH = 3.42, 2.85                                                           # 一楼墙顶、往上每层多高


def storeys(a, W, D, floors, nf, blind=(), walls=(), gal=(.70, .70, .70), pents=True, side_n=4):
    """二楼以上：正面整排纸窗和外廊，侧面背面木骨。返回墙顶高。"""
    z = GZ
    sd = T.sides(-W / 2, W / 2, 0.0, D)
    for k in range(1, floors):
        z1 = z + SH
        runs = [(-W / 2, W / 2, (.45, .45))] if k > 1 or not PORCH[0] else [(-W / 2, PORCH[0][0], (.45, 0)), (PORCH[0][1], W / 2, (0, .45))]
        for x0, x1, oh in runs:
            if pents:
                a.part("披檐%d" % k)
                pent(a, x0, x1, z - .50, 1.12 if k == 1 else 1.02, oh=oh)
            a.part("灯泡")
            bulbs(a, x0 + .3, x1 - .3, -.86, z - .80, 2.4)
        g = gal[(k - 1) % len(gal)]
        a.part("外廊%d" % k)
        Y.upper(a, sd["F"], z, z + .30, z + .30 + 2.05, z1, nf, blind=blind if k % 2 else (), walls=walls if k % 2 == 0 else (), gal=g, nz=4)
        a.part(None)
        backing(a, -W / 2 + .02, W / 2 - .02, z, z1)
        for q, w in (("R", (1,)), ("L", (side_n - 2,)), ("B", (1, 3))):
            flank(a, sd[q], z, z1, side_n if q != "B" else max(3, int(W / 3)), w if k == 1 or q == "B" else (w[0] + 1,), base=False)
        z = z1
    bulbs(a, -W / 2 + .3, W / 2 - .3, -.80, z - .42, 2.4)
    for q in "RLB":
        flank(a, sd[q], 0.0, GZ, side_n if q != "B" else max(3, int(W / 3)), (1,) if q == "R" else ())
    a.b(-W / 2 - .05, W / 2 + .05, -.08, D + .05, -1.1, .02, "#8E887C", "stone", "tb", wear=.4)
    shell(W, D, z, [GAP[0]])
    return z


def top_roof(a, W, D, z, axis="x", hip=2.0, tan=.52, ov=1.05, keep=None, pitch=.44):
    f = Y.Roof(a, -W / 2 - ov, W / 2 + ov, -ov - .05, D + ov * .8, z - .46, tan, hip, axis, lift=.26, reach=2.6, sag=.14, ov=ov, keep=keep, pitch=pitch)
    a.part("大屋顶")
    roofed(a, f)
    a.part(None)
    return f


def inn_A(a):
    """月見楼那样的大旅馆：三层外廊，屋顶上再起一座望楼。"""
    W, D = 15.2, 10.4
    with a.at((-W / 2, 0, 0), 0):
        ground(a, W, ["round", "lattice", "door", "shoji", "lattice", "plaster"], "noren_r", 2, True)
    z = storeys(a, W, D, 3, 7, blind=(1, 5))
    tw, tx, ty = 2.35, 2.2, D * .46
    f = top_roof(a, W, D, z, keep=lambda P: not (abs(P[0] - tx) < tw - .35 and abs(P[1] - ty) < tw - .35))
    zr = z - .46 + .52 * (D / 2 + .6)
    zb = zr - 2.0
    for s_ in T.sides(tx - tw, tx + tw, ty - tw, ty + tw).values():                  # 望楼：四面亮窗一圈回廊
        Y.upper(a, s_, zb, zr - .15, zr + 1.75, zr + 2.25, 3, gal=.62, nz=3)
    g = Y.Roof(a, tx - tw - 1.0, tx + tw + 1.0, ty - tw - 1.0, ty + tw + 1.0, zr + 1.86, .62, 1.6, "x", lift=.34, reach=2.0, sag=.12, ov=1.0, pitch=.42)
    roofed(a, g)
    a.tube([(tx, ty, zr + 1.86 + .62 * (tw + 1) + .3), (tx, ty, zr + 1.86 + .62 * (tw + 1) + 1.5)], [.05, .015], "#7E8F78", "metal", 6)
    bulbs(a, tx - tw, tx + tw, ty - tw - .75, zr + 1.90, 1.2)
    andon(a, -W / 2 + 1.0, -1.66, GZ + .38)
    for x, c in ((-W / 2 + 1.36, "kote_crane"), (W / 2 - 1.36, "kote_fuji")):
        kote(a, x, .02, 1.42 if x > 0 else 2.62, c, 1.75 if x > 0 else 0)
    sign_v(a, W / 2 - .55, -.72, GZ + .15, "sign_0", 1.72, .50, side=True)
    a.mark("smoke", (-4.2, D * .7, z + 2.6))
    a.mark("lantern", (3.4, -1.4, 2.6), 0, reach=6.5)
    return W, D


def kote(a, x, y, z, cell_, w=1.7):
    """鏝絵：灰泥堆塑的彩画板，四边木框。"""
    if not w:
        return
    h = w * 320 / 448
    a.B(x - w / 2 - .06, x + w / 2 + .06, y - .10, y, z - .06, z + h + .06, "#4A3429", b=.02)
    a.front(cell_, x - w / 2, x + w / 2, z, z + h, y - .106, mat="art", occ=.2)
    a.b(x - w / 2 - .14, x + w / 2 + .14, y - .24, y, z + h + .10, z + h + .15, DARK, wear=.5)
    a.orb(x, y - .20, z + h + .04, .06, mat="lamp", col="#FFF0CC", n=6, m=4)


def inn_B(a):
    """山墙朝街的三层楼。"""
    W, D = 11.4, 10.8
    with a.at((-W / 2, 0, 0), 0):
        ground(a, W, ["lattice", "shoji", "door", "lattice"], "noren_b", 2, True)
    z = storeys(a, W, D, 3, 5, walls=(0, 4), gal=(.70, 0))
    top_roof(a, W, D, z, "y", hip=1.5, tan=.58)
    sign_v(a, -W / 2 + .6, -.72, GZ + .15, "sign_1", 1.72, .50, side=True)
    kote(a, W / 2 - 1.45, .02, 1.45, "kote_carp", 1.7)
    a.mark("smoke", (2.4, D * .72, z + 2.8))
    return W, D


def inn_C(a):
    """通长外廊的三层大屋，两层栏杆从头连到尾。"""
    W, D = 17.4, 9.8
    with a.at((-W / 2, 0, 0), 0):
        ground(a, W, ["lattice", "lattice", "shoji", "door", "shoji", "lattice", "round"], "noren_b", 3, True)
    z = storeys(a, W, D, 3, 8, blind=(2, 3, 6), pents=True)
    top_roof(a, W, D, z, "x", hip=2.3)
    andon(a, W / 2 - 1.1, -1.66, GZ + .38, cells=("andon2", "andon"))
    sign_v(a, -W / 2 + .7, -.72, GZ + .15, "sign_2", 1.72, .50, side=True)
    kote(a, -W / 2 + 1.32, .02, 2.75, "kote_fuji", 0)
    a.mark("smoke", (-5.0, D * .7, z + 2.4))
    a.mark("smoke", (5.4, D * .7, z + 2.4))
    a.mark("lantern", (-5.6, -1.2, 2.5), 0, reach=6.0)
    return W, D


def inn_D(a):
    """窄而高的四层小楼。"""
    W, D = 8.6, 9.6
    with a.at((-W / 2, 0, 0), 0):
        ground(a, W, ["lattice", "door", "shoji"], "noren_r", 1, False)
    z = storeys(a, W, D, 4, 4, blind=(0,), walls=(3,), gal=(.70, 0, .66))
    top_roof(a, W, D, z, "x", hip=1.8, tan=.55)
    sign_v(a, W / 2 - .5, -.72, GZ + .15, "sign_3", 1.72, .50, side=True)
    a.mark("smoke", (2.2, D * .7, z + 2.2))
    return W, D


def inn_E(a):
    """改建过的那一家：白墙，细密的木格子从二楼一直垂到檐下，夜里透着光。"""
    W, D = 15.6, 9.6
    sl = lambda x0, x1, z0, z1, y, st=.115, col="#C6A06C": [a.b(x - .020, x + .020, y - .075, y, z0, z1, K.srgb(col) * a.rng.uniform(.90, 1.06), skip="ktb", wear=.2, occ=.5) for x in np.arange(x0 + st / 2, x1, st)]
    H = [0, 3.3, 6.2, 9.1]
    sd = T.sides(-W / 2, W / 2, 0.0, D)
    for q in "RLB":
        for k in range(3):
            flank(a, sd[q], H[k], H[k + 1], 4, (1,) if k == 1 else (), base=False)
    a.b(-W / 2 - .05, W / 2 + .05, -.08, D + .05, -1.1, .02, "#8E887C", "stone", "tb", wear=.4)
    shell(W, D, 9.1, [(1.28, 3.92, 2.84)])
    # 一楼：整排浅色竖格，后面是亮着的纸
    dx0, dx1 = 1.2, 4.0
    backing(a, -W / 2 + .02, W / 2 - .02, .0, H[3], gap=(dx0 + .08, dx1 - .08, 2.86))
    a.b(-W / 2, W / 2, .02, .08, 2.86, H[1] + .08, "#A98558", skip="klr", wear=.2)            # 格子上头到披檐底的封板
    for q0, q1 in ((-W / 2, dx0), (dx1, W / 2)):                                              # 纸窗底下的腰板
        a.b(q0, q1, .03, .08, .0, .37, "#8C6B47", skip="klrb", wear=.2)
    for e, q in ((-1, dx0 + .08), (1, dx1 - .08)):                                            # 门洞两侧的门框
        a.b(*sorted((q, q + e * .10)), .0, .28, .06, 2.86, "#8C6B47", skip="tb", wear=.3)
    for x0, x1 in ((-W / 2, dx0), (dx1, W / 2)):
        Y.lit(a, "lit_a", x0 + .1, x1 - .1, .35, 2.86, .06, K.srgb("#FFF4E0"), rect=(0, 0, 1, 1))
        sl(x0 + .08, x1 - .08, .10, 2.90, .0, .125, "#D2AF7B")
        for z in (.08, 1.45, 2.92):
            a.b(x0, x1, -.10, .02, z - .05, z + .05, "#B08A5A", skip="klr", wear=.4)
    for x in (-W / 2 + .06, dx0, dx1, W / 2 - .06):
        a.B(x - .08, x + .08, -.12, .05, 0, 3.05, "#A07C50", b=.012)
    for j in (-1, 1):
        leaf((dx0 + dx1) / 2 + j * .66, .16 + .05 * (j > 0), 1.34, 2.76, cell_="lit_b", side=j, col="#8C6B47", glass=.40)
    a.b(dx0 + .08, dx1 - .08, .0, .28, 2.84, 2.95, "#8C6B47", skip="lr", wear=.3)
    a.mark("door", ((dx0 + dx1) / 2, -.35, .06), 0)
    a.mark("lantern", ((dx0 + dx1) / 2, -1.0, 2.0), 0, reach=7.5)
    a.mark("lantern", (-4.2, -1.0, 1.8), 0, reach=6.0)
    pent(a, -W / 2, W / 2, 2.92, 1.35, .26)
    # 二三楼：白墙和格子筒相间
    cols = [(-7.8, -5.9, 0), (-5.9, -2.7, 1), (-2.7, -1.5, 0), (-1.5, 2.3, 1), (2.3, 3.6, 0), (3.6, 6.8, 1), (6.8, 7.8, 0)]
    for x0, x1, g in cols:
        if g:
            Y.plast(a, x0, x1, H[1], H[3], "#D9CDB6")
            for k in (1, 2):
                Y.lit(a, Y.pick_lit(a)[0], x0 + .06, x1 - .06, H[k] + .45, H[k + 1] - .28, -.06, K.srgb("#FFF0D8"))
            for s_, xx in ((-1, x0), (1, x1)):
                a.b(xx - .05, xx + .05, -.46, .02, H[1] + .42, H[3] - .22, "#5C4636", skip="k", wear=.3)
            sl(x0 + .06, x1 - .06, H[1] + .46, H[3] - .26, -.38, .17, "#8A6A4C")
            for z in (H[1] + .44, H[2] + .10, H[3] - .24):
                a.b(x0, x1, -.47, .02, z - .05, z + .05, "#5C4636", skip="k", wear=.3)
        else:
            Y.plast(a, x0, x1, H[1], H[3], "#F3EEE2")
            a.b((x0 + x1) / 2 - .025, (x0 + x1) / 2 + .025, -.02, .0, H[1] + .4, H[3] - .2, "#D8CFBC", "plaster", "ktb")
    Y.plast(a, -W / 2, W / 2, H[3] - .30, H[3], "#F3EEE2")
    f = Y.Roof(a, -W / 2 - .9, W / 2 + .9, -1.0, D + .8, H[3] - .30, .40, 0, "x", lift=.05, reach=1.6, sag=.05, over=0, ov=1.0, pitch=.46)
    roofed(a, f)
    for x in (-W / 2, W / 2):
        gable_wall(a, f, x, 0.0, D, H[3], "#EFE9DB")
    bulbs(a, -W / 2 + .5, W / 2 - .5, -.70, H[3] - .42, 2.6)
    sign_v(a, dx1 + .9, -.02, .55, "sign_4", 1.9, .50)
    return W, D


def inn_F(a):
    """两层的小店：现炸的咖喱面包、点心和伴手礼，敞着门脸。"""
    W, D = 10.4, 7.6
    px = np.linspace(.09, W - .09, 5)
    with a.at((-W / 2, 0, 0), 0):
        for x in px:
            a.B(x - .09, x + .09, -.06, .12, -.05, GZ, DARK, b=.014)
        a.beam((0, -.03, GZ - .12), (W, -.03, GZ - .12), .15, .26, DARK, segs=3, b=.014)
        a.b(0, W, .0, .06, 2.45, GZ, Y.PLAS, "plaster", "k")
        d0, d1 = px[2] + .16, px[3] - .16                                                   # 通里屋的门
        for u0, u1 in ((0, d0), (d1, W)):
            a.b(u0, u1, 1.6, 1.74, 0, 2.6, "#C9A77A", "wood", "", wear=.1)
            Y.lit(a, "lit_a", max(u0, .2), min(u1, W - .2) - .05, 1.25, 2.55, 1.58, K.srgb("#FFE9C4"))
            for z in (.92, 1.42, 1.92):
                a.b(max(u0, .15), min(u1, W - .15) - .04, 1.30, 1.58, z, z + .04, "#8A6546")
        a.b(d0, d1, 1.6, 1.74, 2.18, 2.6, "#C9A77A", "wood", "lr", wear=.1)
        a.b(0, W, 0, 1.70, 0, .05, "#8E8578", "stone", "bk")
        a.b(0, W, 0, 1.66, 2.60, 2.66, "#A98A62", "wood", "tk")
        for e, q in ((-1, d0), (1, d1)):
            a.b(*sorted((q, q + e * .08)), 1.60, 1.94, .05, 2.20, "#8A6546", skip="tb", wear=.3)
        a.b(d0, d1, 1.62, 1.94, 2.16, 2.20, "#8A6546", skip="lr", wear=.3)
        for j in (-1, 1):
            leaf(-W / 2 + (d0 + d1) / 2 + j * ((d1 - d0) / 4 - .02), 1.80 + .05 * (j > 0), (d1 - d0) / 2 + .05, 2.10, cell_="lit_a", side=j)
        r = a.rng
        for z in (.96, 1.46, 1.96):                                                       # 架上的点心盒、酒瓶、小木偶
            x = .3
            while x < W - .5:
                if d0 - .34 < x < d1 + .06:
                    x = d1 + .10
                    continue
                k = r.random()
                if k < .55:
                    w, h = r.uniform(.16, .30), r.uniform(.08, .24)
                    a.b(x, x + w, 1.33, 1.52, z, z + h, ["#B5432F", "#2F5F7A", "#E7D5A6", "#7A9A5A", "#D98E3A", "#EFE8D8"][r.integers(6)], "paint", "kb")
                elif k < .8:
                    w = .12
                    R.bottle(a, x + .05, 1.42, z, .035, .24, ["#6E8F62", "#5A3A28", "#D9E2DC"][r.integers(3)])
                else:                                                                    # 木芥子
                    w = .14
                    a.turn([(.034, 0), (.036, .10), (.024, .12), (.040, .15), (.044, .19), (.026, .225), (.002, .23)], x + .05, 1.42, z, "#E9C98F", "paint", 8)
                    a.b(x + .015, x + .085, 1.375, 1.386, z + .03, z + .08, "#C0392B", "paint", "k")
                x += w + r.uniform(.03, .10)
        # 柜台：左两间是炸锅和面包，右两间摆礼盒
        for i, c in ((0, "#7A5638"), (1, "#7A5638"), (3, "#6A4A35")):
            u, v = px[i] + .12, px[i + 1] - .12
            a.B(u, v, -.10, .55, 0, .92, c, b=.015)
            a.B(u - .04, v + .04, -.16, .60, .92, .97, "#B98F5E", b=.012)
        for k in range(16):
            a.orb(px[0] + .45 + (k % 8) * .22, .08 + (k // 8) * .22, 1.03, .085, .075, .055, "#C9853E", "paint", 7, 4, .12)
        a.b(px[1] + .3, px[1] + 1.2, .02, .42, .97, 1.22, "#B9BDBC", "metal")
        a.b(px[1] + .36, px[1] + 1.14, .06, .38, 1.21, 1.225, "#C88A2E", "paint", "b")
        for k in range(10):
            a.b(px[3] + .3 + (k % 5) * .38, px[3] + .6 + (k % 5) * .38, .0 + (k // 5) * .26, .22 + (k // 5) * .26, .97, 1.05 + .05 * (k % 3), ["#B5432F", "#E7D5A6", "#2F5F7A"][k % 3], "paint", "b")
        with a.at((px[0] + .2, -1.02, 2.02), 0):
            a.b(0, 2.9, .004, .05, 0, .70, DARK, skip="f")
            a.front("st_curry", 0, 2.9, .0, .70, 0, mat="lit", occ=.1)
            for x in (.3, 2.6):
                a.b(x - .012, x + .012, .02, .04, .70, 1.05, IRON, "metal", "tb")
        w = 2.1
        a.mark("lantern", (W * .3, -.8, 2.0), 0, reach=6.5)
        a.mark("lantern", (W * .76, -.8, 2.0), 0, reach=6.0)
        a.mark("shop", ((px[0] + px[1]) / 2 + 1.0, -.65, 0), 0)
        for i in range(3):
            Y.lantern_box(a, W * (.52 + i * .16), -.42, 2.08, .22, .36, wall_=False)
            a.b(W * (.52 + i * .16) - .008, W * (.52 + i * .16) + .008, -.428, -.412, 2.52, 3.13, IRON, "metal", "tb")      # 吊绳，挂在椽子上
    g0, g1 = px[2] + .16 - W / 2, px[3] - .16 - W / 2
    for q in (px[2], px[3]):
        Y.col(q - W / 2 - .10, q - W / 2 + .10, -.07, .13, -1, GZ)
    for u0, u1, w0, w1 in ((-W / 2, g0, -1, 2.6), (g1, W / 2, -1, 2.6), (g0, g1, 2.18, 2.6)):
        Y.col(u0, u1, 1.30 if w0 < 0 else 1.6, 1.74, w0, w1)
    for q in ((-W / 2, -W / 2 + .14, 0, D, -1, 6.4), (W / 2 - .14, W / 2, 0, D, -1, 6.4), (-W / 2, W / 2, D - .14, D, -1, 6.4), (-W / 2, W / 2, 0, .24, GZ - .3, 6.4)):
        Y.col(*q)
    Y.col(-W / 2, px[2] - W / 2 - .1, -.16, .6, 0, 1.0)
    Y.col(px[3] - W / 2, W / 2, -.16, .6, 0, 1.0)
    sd = T.sides(-W / 2, W / 2, 0.0, D)
    z = GZ
    pent(a, -W / 2, W / 2, z - .50, 1.25)
    bulbs(a, -W / 2 + 3.4, W / 2 - .3, -1.0, z - .74, 1.7)                                  # 让开挂着的大招牌
    Y.upper(a, sd["F"], z, z + .30, z + 2.2, z + 2.7, 5, walls=(2,), gal=0)
    backing(a, -W / 2 + .02, W / 2 - .02, z, z + 2.7)
    for q in "RLB":
        flank(a, sd[q], z, z + 2.7, 3, (1,), base=False)
        flank(a, sd[q], 0, GZ, 3)
    a.b(-W / 2 - .05, W / 2 + .05, 0, D + .05, -1.1, .02, "#8E887C", "stone", "tbf", wear=.4)
    top_roof(a, W, D, z + 2.7, "x", hip=1.6, tan=.50, ov=.95)
    sign_v(a, 0, -.04, GZ + .50, "sign_5", 1.50, .46)
    return W, D


def inn_G(a):
    """大正年间的洋风楼：奶油色拉毛墙、拱窗彩玻璃、二楼铁栏杆阳台。"""
    W, D = 12.4, 9.8
    H, plas = [0, 3.7, 6.7, 9.7], "#E8DCC0"
    sd = T.sides(-W / 2, W / 2, 0.0, D)
    for q in "RLB":
        for k in range(3):
            with a.at(sd[q][0], sd[q][1]):
                L = sd[q][2]
                ws = [(L * .25 - .5, H[k] + 1.0, 1.0, 1.5), (L * .72 - .5, H[k] + 1.0, 1.0, 1.5)] if k else []
                Y.plast(a, 0, L, H[k], H[k + 1], plas, holes=ws)
                for x, z, w, h in ws:
                    Y.lit(a, "lit_b", x, x + w, z, z + h, .05)
                    Y.kumiko(a, x, x + w, z, z + h, .03, 2, 3, "#5C4A3C", frame_=.06)
    a.b(-W / 2 - .06, W / 2 + .06, -.10, D + .05, -1.1, .55, "#A59C8C", "stone", "b", wear=.5)
    shell(W, D, 9.7, [(-.92, .92, 2.95)], top=3.7)
    with a.at((-W / 2, 0, 0), 0):
        xs = [1.75, 4.55, 7.85, 10.65]

        def arch(x, z, w, h, cell_, y=.10):
            """拱顶窗：上半圆、彩玻璃、外圈线脚、窗台。"""
            t = np.linspace(0, pi, 11)
            o = [(x + w / 2, z)] + [(x + w / 2 * cos(q), z + h + w / 2 * sin(q)) for q in t] + [(x - w / 2, z)]
            uv = Y.cuv(cell_, np.array([((px_ - x) / w + .5, (pz - z) / (h + w / 2)) for px_, pz in o]))
            a.put(K.Piece([(px_, y, pz) for px_, pz in o], [tuple(range(len(o)))], None, uv), "lit", "#FFFFFF", 0, occ=.15)
            V = [(px_, -.004, pz) for px_, pz in o] + [(px_, y, pz) for px_, pz in o]
            m = len(o)
            a.put(K.Piece(V, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)] + [(m - 1, 0, m, 2 * m - 1)]).box_uv(), "plaster", "#CDBE9E", 0)      # 窗洞的侧壁，朝里
            a.tube([(px_, -.03, pz) for px_, pz in o], .065, "#F6F0E2", "plaster", 6, False)
            a.b(x - w / 2 - .14, x + w / 2 + .14, -.16, .04, z - .12, z, "#F6F0E2", "plaster", "k", wear=.5)
            a.b(x - .03, x + .03, y - .05, y, z, z + h + w / 2 - .02, "#5C4A3C", skip="ktb")
            for q in (z + h * .5, z + h):
                a.b(x - w / 2, x + w / 2, y - .05, y, q - .025, q + .025, "#5C4A3C", skip="klr")
            return x - w / 2, z, w, h + w / 2
        for k in range(3):
            hs = []
            for i, x in enumerate(xs):
                if k == 0 and i in (1, 2):
                    continue
                hs.append(arch(x, H[k] + 1.0, 1.35, 1.15, "stain" if k != 1 else "lit_a"))
            if k == 0:
                Y.plast(a, 0, 3.55, .5, H[1], plas, holes=[hs[0]])
                Y.plast(a, 8.85, W, .5, H[1], plas, holes=[hs[1]])
                Y.plast(a, 3.55, 8.85, 3.0, H[1], plas)
            else:
                Y.plast(a, 0, W, H[k], H[k + 1], plas, holes=hs)
            for x0, z0, w, h in hs:                                                      # 拱肩：方洞的两个上角补平
                c, top = x0 + w / 2, z0 + h
                for e in SIDES:
                    P = [(c + e * w / 2 * cos(q), 0, z0 + h - w / 2 + w / 2 * sin(q)) for q in np.linspace(0, pi / 2, 7)] + [(c + e * w / 2, 0, top)]
                    F = [(7, k_ + 1, k_) for k_ in range(6)]
                    a.put(K.Piece(P, F if e > 0 else [f_[::-1] for f_ in F]).box_uv(), "plaster", plas, 0, occ=.3)
        # 门厅：两根圆柱、半圆灯、对开门
        for x in (3.9, 8.5):
            a.turn([(.30, 0), (.30, .22), (.22, .30), (.20, .5), (.18, 2.55), (.26, 2.70), (.30, 2.95)], x, -1.05, 0, "#EFE6D2", "plaster", 14)
            Y.col(x - .24, x + .24, -1.29, -.81, 0, 2.9, 0, (-W / 2, 0, 0))
        a.B(3.45, 8.95, -1.45, .02, 2.95, 3.28, "#F1E9D6", "plaster", b=.03)
        a.B(3.55, 8.85, -1.35, .02, 3.28, 3.42, "#D9CCAE", "plaster", b=.02)
        for j in (0, 3):
            q0 = 4.35 + j * .925
            for bk in (False, True):
                Y.lit(a, "stain", q0 + .05, q0 + .87, .94, 2.76, .10 + .002 * bk, back=bk)
            a.b(q0, q0 + .92, .02, .10, .06, .95, "#6A4632", wear=.5)
            for x in (q0, q0 + .86):
                a.b(x, x + .06, .02, .16, .06, 2.95, "#6A4632", wear=.4)
        a.b(4.35, 8.05, .02, .16, 2.75, 3.06, "#6A4632", wear=.4)
        for j in (-1, 1):
            leaf(j * .464, .09, .924, 2.66, z=.08, cell_="stain", side=j, swing=-j * 1.45, col="#6A4632", glass=.90)
        for e in SIDES:                                                                      # 门厅的侧框，从外墙一直接到屋里的墙
            a.b(*sorted((6.2 + e * 1.84, 6.2 + e * 1.94)), .10, .30, .05, 3.06, "#6A4632", skip="b", wear=.3)
        a.b(4.27, 8.13, .10, .30, 2.96, 3.06, "#6A4632", skip="lr", wear=.3)
        for e in SIDES:                                                                      # 门边的压条，盖住门缝
            a.b(*sorted((6.2 + e * .885, 6.2 + e * .935)), .028, .054, .06, 2.76, "#6A4632", wear=.3)
        a.b(3.55, 4.35, 0, .1, .0, 3.0, plas, "plaster", "k")
        a.b(8.05, 8.85, 0, .1, .0, 3.0, plas, "plaster", "k")
        a.B(3.4, 9.0, -1.5, .0, -.05, .06, "#B9B0A0", "stone", b=.02)
        a.mark("door", (6.2, -.5, .06), 0)
        a.mark("lantern", (6.2, -1.2, 2.4), 0, reach=7.5)
        a.orb(6.2, -.8, 2.72, .17, mat="lamp", col="#FFF2D4", n=10, m=7)
        a.turn([(.075, 0), (.070, .03), (.02, .05), (.02, .08)], 6.2, -.8, 2.87, IRON, "metal", 8)
        # 阳台铁栏杆
        a.b(3.4, 9.0, -1.42, -1.38, 3.44, 3.50, IRON, "metal")
        a.b(3.4, 9.0, -1.43, -1.37, 4.34, 4.40, IRON, "metal", wear=.4)
        for i, x in enumerate(np.linspace(3.45, 8.95, 27)):
            a.b(x - .012, x + .012, -1.412, -1.388, 3.48, 4.36, IRON, "metal", "tb")
            if i % 3 == 1:
                a.tube([(x + .075 * cos(q), -1.40, 3.92 + .11 * sin(q)) for q in np.linspace(0, TAU, 9)], .012, "#6E5A34", "metal", 4, False)
        for x in (3.42, 8.98):
            a.b(x - .02, x + .02, -1.40, 0, 4.34, 4.40, IRON, "metal")
            for yy in np.linspace(-1.2, -.15, 5):
                a.b(x - .012, x + .012, yy - .012, yy + .012, 3.44, 4.36, IRON, "metal", "tb")
        # 层间线脚、角石、檐口齿饰
        for z in (H[1], H[2], H[3] - .30):
            a.B(-.10, W + .10, -.14, .02, z - .10, z + .10, "#F6F0E2", "plaster", b=.03)
        for i in range(28):
            x = (i + .5) * W / 28
            a.b(x - .09, x + .09, -.26, 0, H[3] - .20, H[3] - .02, "#F6F0E2", "plaster", "k")
        for x in (0, W):
            for i in range(15):
                z = .6 + i * .60
                if z < H[3] - .5:
                    a.B(x - .06 if x == 0 else x - (.42 if i % 2 else .28), x + (.42 if i % 2 else .28) if x == 0 else x + .06, -.07, .02, z, z + .54, "#D8C9A8", "stone", b=.02)
        for x in (3.15, 9.25):
            Y.lantern_box(a, x, -.22, 2.05, .26, .46)
        a.mark("lantern", (1.6, -1.0, 2.2), 0, reach=5.5)
    for x in (-3.0, 0, 3.0):
        a.orb(x, -.42, 6.45, .10, mat="lamp", col="#FFF0CC", n=7, m=5)
        a.turn([(.05, 0), (.055, .03), (.014, .06), (.014, .12)], x, -.42, 6.53, IRON, "metal", 7)            # 从线脚上伸出来的弯臂
        a.tube([(x, -.42, 6.63), (x, -.40, 6.70), (x, -.30, 6.74), (x, -.12, 6.74)], .014, IRON, "metal", 5)
    f = Y.Roof(a, -W / 2 - .8, W / 2 + .8, -.8, D + .7, H[3] - .02, .62, 3.6, "x", lift=.03, reach=1.0, sag=-.05, ov=.8, pitch=.42)
    roofed(a, f, "#5F8878")
    sign_v(a, W / 2 - .1, -.10, 4.0, "sign_6", 2.4, .58, side=True)
    a.mark("smoke", (3.4, D * .6, H[3] + 2.6))
    return W, D


INN = dict(A=inn_A, B=inn_B, C=inn_C, D=inn_D, E=inn_E, F=inn_F, G=inn_G)


def build_inns(coll, only):
    size = {}
    for i, (k, fn) in enumerate(INN.items()):
        if only and k not in only:
            continue
        a = Asm("INN_" + k, 1201 + i)
        Y.SR = Asm("SNOW_" + k, 1301 + i)
        size[k] = fn(a)
        for q in a.clash():
            if any(u.startswith("外廊") and v.startswith(("外廊", "披檐", "大屋顶", "招牌")) for u, v in (q[:2], q[1::-1])):
                continue                                                                    # 屋檐插进自己的墙、招牌挂在廊柱上，本来就是接在一起的
            print('  !! 穿插 %s：%s × %s，%d 面，%s … %s' % (k, *q), flush=True)
        obs = [a.done(coll, w=size[k][0], d=size[k][1])]
        build_doors(coll, k)
        if Y.SR.V:
            obs.append(Y.SR.done(coll, sharp=None))
        Y.bake(obs[:1])
        if k == "F":
            Y.walk("in", Y.rect(-size[k][0] / 2, size[k][0] / 2, 0, 1.75, .05))
        helpers(coll, k)


# ============================================================================ 街道、河渠、桥
def warp(V):
    """直的 (s, v, z) → 镇子坐标。z 随街面一起抬高。"""
    V = np.array(V, float).reshape(-1, 3)
    s, v = V[:, 0].copy(), V[:, 1].copy()
    q = (s + SITE["phase"]) / SITE["wave"]
    d = SITE["amp"] / SITE["wave"] * np.cos(q)
    n = np.sqrt(1 + d * d)
    V[:, 0] = s - v * d / n
    V[:, 1] = SITE["amp"] * np.sin(q) + v / n
    V[:, 2] += SITE["slope"] * s
    return V


def W3(s, v, z):
    return warp([(s, v, z)])[0]


def yaw_at(s):
    return math.atan(slope_y(s))


def seg_col(s0, s1, v0, v1, z0, z1):
    """沿街一段的碰撞盒，跟着弯。"""
    n = max(1, int(math.ceil((s1 - s0) / 7)))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        c = W3((a + b) / 2, 0, 0)
        L = float(np.linalg.norm(W3(b, (v0 + v1) / 2, 0)[:2] - W3(a, (v0 + v1) / 2, 0)[:2])) + .04
        Y.col(-L / 2, L / 2, v0, v1, z0, z1, yaw_at((a + b) / 2), tuple(c))


def seg_walk(s0, s1, v0, v1, z, step=3.0):
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        Y.walk("street", warp([(a, v0, z), (b, v0, z), (b, v1, z), (a, v1, z)]))


def pave(a, s0, s1, v0, v1, z=0.0, size=(.62, .42), col=("#A7A296", "#9A968C", "#B3AEA2", "#8F8C84", "#A39B8C")):
    """石板路：一块块大小不齐，缝里垫着深色。"""
    r = a.rng
    a.put(K.sheet(lambda u, v: np.stack([s0 + (s1 - s0) * u, v0 + (v1 - v0) * v, np.full_like(u, z - .035)], 1), max(2, int((s1 - s0) / 3)), 1, s1 - s0, v1 - v0), "stone", "#5C574F", 0, occ=.5)
    v = v0
    while v < v1 - .05:
        w = size[1] * r.uniform(.82, 1.2)
        w = v1 - v if v1 - v - w < size[1] * .55 else w
        s = s0 - r.uniform(0, .3)
        while s < s1 - .02:
            l = size[0] * r.uniform(.7, 1.45)
            e0, e1 = max(s, s0), min(s + l, s1)
            if e1 - e0 > .08:
                g, h = .012, z + r.normal(0, .0035)
                t = .010
                V = [(e0 + g, v + g, h - .03), (e1 - g, v + g, h - .03), (e1 - g, v + w - g, h - .03), (e0 + g, v + w - g, h - .03), (e0 + g + t, v + g + t, h), (e1 - g - t, v + g + t, h), (e1 - g - t, v + w - g - t, h), (e0 + g + t, v + w - g - t, h)]
                a.put(K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], [.05, .5, .5, .5, .5]).box_uv(r), "stone", col[r.integers(len(col))], .06, occ=.6)
            s += l
        v += w


def masonry(a, s0, s1, side, z0, z1, batter=.10, col=("#8D8A80", "#9C988C", "#7C7B74", "#A6A091", "#858A7C")):
    """渠壁：一块块鼓出来的乱石，朝着河。side 1 左岸 −1 右岸。"""
    r, H = a.rng, z1 - z0
    v_of = lambda z: side * (SITE["half"] + batter * (z - z0) / H * 2)
    a.put(K.sheet(lambda u, w: np.stack([s0 + (s1 - s0) * u, side * (SITE["half"] + .10 + batter * 2 * w), z0 + H * w], 1), max(2, int((s1 - s0) / 3)), 1, s1 - s0, H, flip=side < 0), "stone", "#45433D", 0, occ=.5)
    for x, z, w, h in K.courses(r, s1 - s0, H, (.62, .42), .38):
        g, b, p = .018, min(w, h) * .24, r.uniform(.05, .13)
        jit = lambda: r.normal(0, .022)
        o = [(x - w / 2 + g, z - h / 2 + g), (x + w / 2 - g, z - h / 2 + g), (x + w / 2 - g, z + h / 2 - g), (x - w / 2 + g, z + h / 2 - g)]
        i_ = [(x - w / 2 + b + jit(), z - h / 2 + b + jit()), (x + w / 2 - b + jit(), z - h / 2 + b + jit()), (x + w / 2 - b + jit(), z + h / 2 - b + jit()), (x - w / 2 + b + jit(), z + h / 2 - b + jit())]
        V = [(s0 + q, v_of(z0 + t) + side * .08, z0 + t) for q, t in o] + [(s0 + q, v_of(z0 + t) - side * (p - .02), z0 + t) for q, t in i_]
        F = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        F = F if side > 0 else [f[::-1] for f in F]
        k = .62 + .38 * min(1, z / 1.1)                                                      # 贴水的几层湿而发绿
        c = K.srgb(col[r.integers(len(col))]) * k * (A3(.90, 1.04, .86) if z < .9 or r.random() < .16 else 1)
        a.put(K.Piece(V, F, [.1, .5, .3, .6, .3]).box_uv(r), "stone", c, .06, occ=.6)


def wing(a, s, side, v0, v1, z0, z1):
    """翼墙：渠壁到镇口拐个直角往两边伸，朝下游的一面砌石，把街面底下封死。"""
    r, L = a.rng, v1 - v0
    a.put(K.sheet(lambda u, w: np.stack([np.full_like(u, s + .10), side * (v0 + L * u), z0 + (z1 - z0) * w], 1), 6, 1, L, z1 - z0, flip=side > 0), "stone", "#45433D", 0, occ=.5)
    for x, z, w, h in K.courses(r, L, z1 - z0 - .20, (.66, .44), .36):
        g, b, p = .018, min(w, h) * .24, r.uniform(.05, .13)
        o = [(x - w / 2 + g, z - h / 2 + g), (x + w / 2 - g, z - h / 2 + g), (x + w / 2 - g, z + h / 2 - g), (x - w / 2 + g, z + h / 2 - g)]
        i_ = [(x - w / 2 + b, z - h / 2 + b), (x + w / 2 - b, z - h / 2 + b), (x + w / 2 - b, z + h / 2 - b), (x - w / 2 + b, z + h / 2 - b)]
        V = [(s + .08, side * (v0 + q), z0 + t_) for q, t_ in o] + [(s - p, side * (v0 + q), z0 + t_) for q, t_ in i_]
        F = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        c = K.srgb(["#8D8A80", "#9C988C", "#7C7B74", "#A6A091", "#858A7C"][r.integers(5)]) * (.7 + .3 * min(1, z / 2.5))
        a.put(K.Piece(V, [f[::-1] for f in F] if side > 0 else F, [.1, .5, .3, .6, .3]).box_uv(r), "stone", c, .06, occ=.6)
    q = v0
    while q < v1 - .05:
        w = min(r.uniform(.9, 1.5), v1 - q)
        w = v1 - q if v1 - q - w < .4 else w
        a.B(s - .16, s + .42, *sorted((side * (q + .008), side * (q + w - .008))), -.20, z1, K.srgb("#A39E92") * r.uniform(.9, 1.06), "stone", b=.025, wear=.7)
        q += w
    c = W3(s, 0, 0)
    Y.col(-.10, .30, *sorted((side * v0, side * v1)), z0, -.05, yaw_at(s), tuple(c))


def solid_at(s, v, hx, hy, z0, z1, turn=0.0):
    """街上立着的一件东西的碰撞盒：s、v 是直的坐标，这里弯过去。画在 a 里的几何由 finish() 弯，碰撞盒要自己换算。"""
    Y.col(-hx, hx, -hy, hy, z0, z1, yaw_at(s) + turn, tuple(W3(s, v, 0)))


def lamp_post(a, x, y, z, arms=2, h=3.35, yaw=0.0, mark=True):
    """瓦斯灯：铸铁柱脚、收分的柱身、横臂和卷草，四方玻璃灯罩里一朵暖火。"""
    solid_at(x, y, .15, .15, z - .3, z + h)                                                  # 灯柱都从这里立，碰撞盒也都从这里给
    with a.at((x, y, z), yaw):
        a.turn([(.21, 0), (.21, .10), (.15, .16), (.16, .42), (.11, .50), (.10, .80), (.075, .90), (.058, h - .5), (.085, h - .46), (.085, h - .40), (.05, h - .36), (.045, h)], 0, 0, 0, "#3B3A3A", "metal", 9)
        heads = [(0, 0, h)] if arms == 1 else [(-.46, 0, h - .06), (.46, 0, h - .06)] + ([(0, 0, h + .34)] if arms == 3 else [])
        if arms > 1:
            a.tube([(-.46, 0, h - .10), (-.30, 0, h - .22), (0, 0, h - .12), (.30, 0, h - .22), (.46, 0, h - .10)], .024, "#3B3A3A", "metal", 6)
            for s in SIDES:
                a.tube([(s * (.16 + .10 * cos(q) * (1 - q / 9)), 0, h - .36 + .10 * sin(q) * (1 - q / 9)) for q in np.linspace(-1.2, 4.6, 9)], .012, "#4C4640", "metal", 4)
        for hx, hy, hz in heads:
            w0, w1, hh = .105, .175, .40
            q = lambda w, zz: [(hx + sx * w, hy + sy * w, zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            a.put(PG.loft([q(w0 - .01, hz + .02), q(w1 - .01, hz + hh)]), "lamp", "#FFF3D2", 0, occ=.1)
            for k in range(4):
                A_, B_ = q(w0, hz)[k], q(w1, hz + hh)[k]
                a.bar(A_, B_, .022, .022, "#2F2D2D", "metal")
            a.b(hx - w0 - .02, hx + w0 + .02, hy - w0 - .02, hy + w0 + .02, hz - .02, hz + .02, "#2F2D2D", "metal")
            a.put(PG.loft([q(w1 + .05, hz + hh), q(w1 + .05, hz + hh + .03), q(.07, hz + hh + .19), q(.07, hz + hh + .24), q(.02, hz + hh + .30)]), "metal", "#3A3838", 0)
            Y.snow_cap(Y.SC, *a.wp((hx, hy, hz + hh + .08)), .20, h=.16, n=7)
        if mark:
            a.mark("lantern", (0, 0, h + .1), 0, reach=8.5)


def stakes(a, s0, s1, v, side, step=1.95, skip=()):
    """河边一排矮木桩，桩头包铁，之间垂着铁链。"""
    n = int((s1 - s0) / step)
    P = [s0 + (i + .5) * (s1 - s0) / n for i in range(n)]
    runs, cur = [], []
    for s in P:
        if any(u0 < s < u1 for u0, u1 in skip):
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append(s)
    runs.append(cur) if cur else None
    for run in runs:
        for i, s in enumerate(run):
            a.turn([(.075, -.05), (.073, .66), (.080, .67), (.080, .80), (.060, .84), (.002, .86)], s, v, 0, "#4A382E", "dark", 7)
            a.turn([(.083, .62), (.083, .70)], s, v, 0, IRON, "metal", 7)
            Y.snow_cap(Y.SC, s, v, .85, .085, h=.10, n=6)
            if i:
                q = run[i - 1]
                t = np.linspace(0, 1, 7)
                a.tube(np.stack([q + (s - q) * t, np.full(7, v), .64 - .26 * 4 * t * (1 - t) * .62], 1), .014, IRON, "metal", 4, False)
        if len(run) > 1:
            seg_col(run[0] - .1, run[-1] + .1, v - .06, v + .06, -.2, .72)


def bridge(a, kind, s, z=0.0):
    """四座桥。跨度从一岸石沿到另一岸石沿，桥中央立一盏双头瓦斯灯。"""
    r, L = a.rng, SITE["half"] + .75
    w = dict(brown=1.75, dark=1.35, pale=1.5, red=1.15)[kind]
    rise = dict(brown=.10, dark=.0, pale=.08, red=.62)[kind]
    hz = lambda v: z + rise * (1 - (np.asarray(v, float) / L) ** 2)
    wood = dict(brown="#7C4434", dark="#40342E", pale="#8C8A84", red="#B8392C")[kind]
    n = 10
    vv = np.linspace(-L, L, n + 1)
    for i in range(n):                                                                       # 桥板
        for j in range(3):
            v0, v1 = vv[i] + (vv[i + 1] - vv[i]) * j / 3, vv[i] + (vv[i + 1] - vv[i]) * (j + 1) / 3
            h0, h1 = float(hz(v0)), float(hz(v1))
            V = [(s - w, v0 + .006, h0 - .06), (s + w, v0 + .006, h0 - .06), (s + w, v1 - .006, h1 - .06), (s - w, v1 - .006, h1 - .06), (s - w, v0 + .006, h0), (s + w, v0 + .006, h0), (s + w, v1 - .006, h1), (s - w, v1 - .006, h1)]
            a.put(K.Piece(V, [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 2, 1, 0)], [.2, .6, .6, 0]).box_uv(r), "wood" if kind != "pale" else "stone", {"red": "#A98A6A", "pale": "#A9A69E", "brown": "#8E6E58", "dark": "#6E5A4C"}[kind], .07, occ=.5)
        Y.walk("bridge", warp([(s - w, vv[i], float(hz(vv[i]))), (s + w, vv[i], float(hz(vv[i]))), (s + w, vv[i + 1], float(hz(vv[i + 1]))), (s - w, vv[i + 1], float(hz(vv[i + 1])))]))
    for e in SIDES:                                                                          # 大梁、栏杆
        x = s + e * (w + .02)
        P = [(x, v, float(hz(v)) - .22) for v in vv]
        for A_, B_ in zip(P[:-1], P[1:]):
            a.beam(A_, B_, .16, .42 if kind != "red" else .34, wood, b=.018)
        m = 6 if kind != "red" else 8
        pv = np.linspace(-L + .12, L - .12, m + 1)
        for i, v in enumerate(pv):
            h = float(hz(v))
            a.B(x - .06, x + .06, v - .06, v + .06, h - .1, h + 1.0, wood, b=.014)
            if kind == "red":
                a.turn([(.050, 0), (.072, .04), (.060, .09), (.016, .14), (.002, .17)], x, v, h + 1.0, "#C9A24E", "metal", 8)
            Y.snow_cap(Y.SC, x, v, h + 1.02, .075, h=.09, n=6)
        for v0, v1 in zip(pv[:-1], pv[1:]):
            h0, h1 = float(hz(v0)), float(hz(v1))
            for q, t in ((.92, .075), (.52, .050), (.16, .050)):
                a.beam((x, v0, h0 + q), (x, v1, h1 + q), t, t, wood, b=.010)
            Y.snow_bar(Y.SC, (x, v0 + .05, h0 + .96), (x, v1 - .05, h1 + .96), .075, .08, .02, segs=1)
            if kind in ("brown", "dark"):
                for k in range(1, 5):
                    v = v0 + (v1 - v0) * k / 5
                    h = float(hz(v))
                    a.b(x - .014, x + .014, v - .014, v + .014, h + .16, h + .92, wood, skip="tb")
        c = W3(s, 0, 0)
        Y.col(e * (w + .02) - .07, e * (w + .02) + .07, -L + .1, L - .1, z - .4, z + rise + .98, yaw_at(s), tuple(c))
    for e in SIDES:                                                                          # 桥台
        a.B(s - w - .2, s + w + .2, e * (L - .55), e * (L + .12), z - .85, z - .06, "#8D887C", "stone", b=.03)
    if kind != "red":
        x = s + (w - .30) if kind != "brown" else s - w + .02
        lamp_post(a, x, 0, float(hz(0)) - .02, 2, 3.3, pi / 2 if kind == "brown" else pi / 2)
        a.B(x - .26, x + .26, -.26, .26, float(hz(0)) - .02, float(hz(0)) + .16, wood, b=.02)
    # 栏杆上的花箱：真街上每座桥都挂着
    if kind in ("dark", "pale"):
        for v in np.linspace(-L * .72, L * .72, 5):
            x = s - w - .20
            h = float(hz(v)) + .56
            a.B(x - .12, x + .12, v - .36, v + .36, h, h + .20, "#5A4334", b=.012)
            foliage(a, (x, v, h + .25), (.15, .38, .15), 70, ("#5F8A46", "#7BA658", "#8FB866"), .10, "#D9657A" if x > 0 else "#F3E7D8", 9)


def planter(a, s, v, z=0.0, k=0):
    """屋前的木桶盆栽。"""
    solid_at(s, v, .22, .22, z - .1, z + .66)
    a.turn([(.20, 0), (.25, .32), (.26, .34), (.22, .33)], s, v, z, "#6B4B36", "wood", 10)
    for h in (.07, .27):                                                                     # 两道箍
        a.turn([(.205 + h * .155, h), (.208 + h * .155, h), (.208 + h * .155 + .004, h + .028), (.205 + h * .155, h + .028)], s, v, z, IRON, "metal", 10)
    a.turn([(.225, .325), (.001, .33)], s, v, z, "#4A3A2C", "paint", 10)
    foliage(a, (s, v, z + .53), (.27, .27, .23), 120, ("#4E7A3E", "#5F8A46", "#7BA658", "#8FB866"), .13, ["#D9657A", "#E9C24C", "#C9A3D8"][k % 3], 9)
    Y.snow_cap(Y.SC, s, v, z + .68, .26, h=.18, n=8)


def bench(a, s, v, z=0.0, yaw=0.0):
    with a.at((s, v, z), yaw):
        for x in (-.62, .62):
            a.B(x - .05, x + .05, -.17, .17, 0, .38, DARK2, b=.01)
        for y in (-.13, 0, .13):
            a.B(-.80, .80, y - .055, y + .055, .38, .42, "#8E6A4C", b=.01)
        a.mark("seat", (0, 0, .42), 0)
    c = W3(s, v, 0)
    Y.col(-.80, .80, -.18, .18, z, z + .42, yaw + yaw_at(s), tuple(c))


def river_bed(a, s0, s1, z):
    """河床：卵石底，水里露头的大石。z 是水面。"""
    r = a.rng
    a.put(K.sheet(lambda u, v: np.stack([s0 + (s1 - s0) * u, -SITE["half"] - .3 + (SITE["half"] + .3) * 2 * v, np.full_like(u, z - .42) - SITE["slope"] * (s0 + (s1 - s0) * u) + .06 * np.sin(u * 37) * np.sin(v * 9)], 1), max(3, int((s1 - s0) / 2)), 5, s1 - s0, 7), "stone", "#6E6A58", .02, occ=.5)
    n = int((s1 - s0) * 1.5)
    for _ in range(n):
        s, v = r.uniform(s0 + .3, s1 - .3), SITE["half"] * r.uniform(-1, 1)
        d = r.uniform(.18, .50) * (1.9 if r.random() < .14 else 1)
        p = K.stone(r, d * r.uniform(1, 1.5), d, d * .66, 1, .45, .10, 1, .5).turn(0, 0, r.uniform(0, 6)).move(s, v, z - .36 - SITE["slope"] * s + d * .12)
        a.put(p, "stone", ["#7C7B72", "#8F8B7E", "#6B6E66", "#98948A"][r.integers(4)], .08, smooth=d < .55)
        if d > .55:
            solid_at(s, v, d * .55, d * .45, z - .9 - SITE["slope"] * s, z - .36 - SITE["slope"] * s + d * .40)
            Y.snow_cap(Y.SC, s, v, z - .36 - SITE["slope"] * s + d * .40, d * .42, h=.16, n=8)


def weir(a, s, up, dn):
    """小堰：一排条石压着半米的落差，石缝里漏下水帘。"""
    r = a.rng
    z = lambda q: q - SITE["slope"] * s
    v = -SITE["half"] - .05
    while v < SITE["half"]:
        w = r.uniform(.5, .95)
        w = SITE["half"] + .05 - v if SITE["half"] - v - w < .3 else w
        lo = r.random() < .42
        a.B(s - .30, s + .34, v + .01, v + w - .01, z(dn) - .5, z(up) + (-.05 if lo else .10), K.srgb("#7F7C72") * r.uniform(.88, 1.1), "stone", b=.04, wear=.7)
        if lo:
            p = W3(s - .30, v + w / 2, z(up) - .02)
            Y.MARKS.append(("fall", p, yaw_at(s) - pi / 2, dict(w=float(w), h=float(up - dn + .02), out=.22)))
        v += w
    c = W3(s, 0, 0)
    Y.col(-.3, .34, -SITE["half"], SITE["half"], dn - .5 - SITE["slope"] * s, up + .05 - SITE["slope"] * s, yaw_at(s), tuple(c))


def waters(coll):
    """各段水面。单独成物体，页面换成会流的水。"""
    M = T.M
    for i, (s0, s1, z) in enumerate(levels()):
        n = max(2, int((s1 - s0) / 3))
        g = K.Geo()
        hw = lambda s: SITE["half"] + .16 if s > SITE["s0"] - .09 else 13.0
        ss = np.linspace(s0 - (.0 if i == 0 else .28), s1 - .28 if i < len(levels()) - 1 else s1 + .5, n + 1)
        if i == 0:
            ss = np.sort(np.r_[ss, SITE["s0"] - .10, SITE["s0"] - .08])
            n = len(ss) - 1
        V, uv, F = [], [], []
        for s in ss:
            for v in (-1, -.5, 0, .5, 1):
                q = warp([(s, v * hw(s), 0)])[0]
                V.append((q[0], q[1], z))
                uv.append((v * hw(s), s))
        for j in range(n):
            for k in range(4):
                F.append((j * 5 + k, (j + 1) * 5 + k, (j + 1) * 5 + k + 1, j * 5 + k + 1))
        g.add(K.Piece(V, F, None, np.array([uv[q] for f in F for q in f])), (1, 1, 1), 0)
        g.to_object("WATER_river_%d" % i, coll, [M.list[M.idx["water"]]])
    # 滝壺
    V = [(0, 0)] + [(cos(t), sin(t)) for t in np.linspace(0, TAU, 25)[:-1]]
    c = W3(SITE["fall"] - 4.5, 0, 0)
    zz = levels()[-1][2] + .5
    P = [(c[0] + x * 6.2, c[1] + y * 6.6, zz) for x, y in V]
    F = [(0, 1 + k, 1 + (k + 1) % 24) for k in range(24)]
    g = K.Geo()
    g.add(K.Piece(P, F, None, np.array([(P[q][1], P[q][0]) for f in F for q in f])), (1, 1, 1), 0)
    g.to_object("WATER_pool", coll, [M.list[M.idx["water"]]])


def cliff(a):
    """白銀滝：一道凹进去的岩壁，层层横裂，瀑布从正中落下。"""
    r = a.rng
    H, f = SITE["fallH"], SITE["fall"]
    o = r.uniform(0, 50, 4)

    def P(u, w):
        v = (u - .5) * 46
        z = -4.0 + (H + 6.5) * w
        back = 1.2 - 9.0 * np.abs(u - .5) ** 1.7 * 2.4 + 3.4 * w ** 1.3
        n1 = K.fbm(v / 5.5 + o[0], z / 4.0 + o[1], 4, seed=5) * 2.0
        led = .75 * np.sin(z * 1.55 + 1.6 * np.sin(v * .23) + n1)                              # 横裂的层
        jag = K.fbm(v / 1.6 + o[2], z / .9 + o[3], 3, seed=9) * .75
        groove = 1.5 * np.exp(-(v / 2.6) ** 2)
        return np.stack([f + back + n1 + led * .6 + jag + groove, v, z - SITE["slope"] * f], 1)
    p = K.sheet(P, 62, 38, 46, H + 6.5, flip=True)
    c = (np.ones(len(p.V)) + r.normal(0, .05, len(p.V))) * .62                              # 网格退到石缝里当暗底，看得见的是外面一层层的岩块
    p.V[:, 0] += .25
    a.put(p, "rock", "#7A766C", 0, k=c, smooth=False, occ=.9)
    w = .045
    while w < .985:
        hh = r.choice([.8, 1.5, 2.4, 3.6], p=[.24, .34, .27, .15]) * r.uniform(.85, 1.15)
        dw = hh / (H + 6.5)
        v = -22.6 + r.uniform(0, 1.6)
        shelf = r.normal(0, .16) + .34 * (r.random() < .28)                                  # 有的层整层探出来一截
        while v < 22.6:
            L_ = hh * r.uniform(1.1, 2.9) + .6
            m_ = v + L_ / 2
            q0, q1, q2 = P(np.array([(m_ - .5) / 46 + .5, m_ / 46 + .5, (m_ + .5) / 46 + .5]), np.full(3, w + dw / 2))
            gut = math.exp(-(m_ / 3.0) ** 2)                                                 # 水道里的石头往里缩，不挡水帘
            if gut < .55 or r.random() < .75:
                dep = r.uniform(1.5, 2.3)
                out_ = np.clip(.30 + shelf + r.normal(0, .16), -.05, .80) * (1 - gut) - .35 * gut
                yaw_ = math.atan2(q2[0] - q0[0], q2[1] - q0[1]) + r.normal(0, .10)
                zj = r.normal(0, .16) * hh
                tone = K.srgb(["#6F695C", "#625D54", "#7A7363", "#69635C", "#7D7565"][int(r.integers(5))]) * r.uniform(.86, 1.08) * (.84 + .18 * w)
                if abs(m_) < 4.6:                                                               # 水边一直湿着
                    tone = tone * (.62 + .38 * min(1, abs(m_) / 4.6))
                st = K.stone(r, L_ * 1.22, dep * 1.15, hh * 1.34, 3 if hh > 2 else 2, .30, .13, 4, .8, .15)
                nz_ = st.V[:, 2] / (hh * .55)
                n1_ = K.fbm(st.V[:, 0] / 1.3 + m_ * .37, st.V[:, 2] / .8 + w * 31, 3, seed=31)
                green = np.clip(.75 * nz_ + 1.6 * n1_ - .28, 0, .85)[:, None] * (1 - .7 * gut)       # 上半边和凹处挂着苔
                st.turn(r.normal(0, .06), 0, pi / 2 - yaw_).move(q1[0] + dep / 2 - out_ - .15, m_, q1[2] + zj)
                a.put(st, "rock", "#FFFFFF", 0, k=(np.outer((1 + .16 * np.clip(nz_, -1, 1)) * (1 + .5 * n1_), tone)) * (1 - green) + K.srgb("#5E6F38") * green, occ=.55)
                top_z = q1[2] + zj + hh * .60
                if out_ > .28 and r.random() < .9 and gut < .5:                                # 台面上的苔和草
                    x_ = q1[0] - out_ + .22
                    Y.snow_cap(Y.SC, x_ + .10, m_, top_z - .06, min(.62, L_ * .22), h=.20, n=9)
                    for _ in range(int(r.integers(1, 4))):
                        u_ = m_ + r.uniform(-.36, .36) * L_
                        foliage(a, (x_, u_, top_z), (.26, .55 * r.uniform(.6, 1.2), .17), int(r.integers(16, 34)), ("#5E7F3A", "#789A48", "#4C6E33", "#93AE5A"), .20, lo=0)
            v += L_ * .95
        w += dw * .92
    for _ in range(46):                                                                     # 滝壺边和崖脚的落石
        t = r.uniform(-1, 1)
        v = t * 15 + np.sign(t) * 2.4
        s = f - 1.5 - 7.5 * r.random() ** 1.4 - abs(v) * .25
        d = r.uniform(.7, 2.3)
        z = -2.4 + max(0, abs(v) - 5.5) * .30
        a.put(K.stone(r, d * 1.3, d, d * .85, 2, .34, .10, 3, .6).turn(0, 0, r.uniform(0, 6)).move(s, v, z), "rock", ["#8E8A80", "#7C7A72", "#9A968C"][r.integers(3)], .08)
        Y.snow_cap(Y.SC, s, v, z + d * .36, d * .46, h=.26, n=9)
        solid_at(s, v, d * .52, d * .42, z - d * .4, z + d * .34)
    for k in range(20):                                                                     # 崖壁本身：照着岩面最靠外的地方挡住
        u0, u1 = k / 20, (k + 1) / 20
        q = P(np.full(9, (u0 + u1) / 2), np.linspace(.08, .5, 9))
        solid_at(float(q[:, 0].min()) + 1.45, float(q[0, 1]), 2.0, 46 / 40 + .05, -5, H + 1)
    zt = H - 1.6 + SITE["slope"] * f
    zb = levels()[-1][2] + .5
    q = W3(f - .2, 0, 0)
    Y.MARKS.append(("cascade", (q[0], q[1], zt), yaw_at(f) - pi / 2, dict(h=float(zt - zb))))


def bank_h(s, v):
    """瀑布前两岸的地面：离河五米以外和街面齐平，往河边落成一道缓坡，到滝壺再凹下去。"""
    s, t_ = np.asarray(s, float), np.abs(np.asarray(v, float))
    k = np.clip((t_ - 3.05) / 1.85, 0, 1)
    z = -3.0 + 3.0 * k * k * (3 - 2 * k)
    e = np.hypot((s - (SITE["fall"] - 4.5)) / 7.4, t_ / 7.8)
    d = np.clip((1.22 - e) / .34, 0, 1)
    z = z * (1 - d * d * (3 - 2 * d)) - 3.3 * d * d * (3 - 2 * d)
    lump = K.fbm(s / 2.6 + 3.1, np.asarray(v, float) / 2.6 + 7.7, 3, seed=21) * .10 * np.clip((t_ - 7.6) / 2.0, 0, 1)     # 路面平，远处才有起伏
    return z + lump


def banks(a):
    """看见的和踩着的是同一张网格。"""
    r_ = np.random.default_rng(1623)
    for e in SIDES:
        S_, V_ = np.linspace(100.0, 132.0, 49), np.r_[np.linspace(3.0, 5.0, 8), np.linspace(5.4, 23.0, 27)] * e
        P = np.array([(s, v, float(bank_h(s, v))) for v in V_ for s in S_])
        n, F = len(S_), []
        for j in range(len(V_) - 1):
            for i in range(n - 1):
                q = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
                F.append(q if e > 0 else q[::-1])
        wet = np.clip((P[:, 2] + 2.6) / 1.6, 0, 1)
        c = (.62 + .38 * wet) * (1 + .10 * K.fbm(P[:, 0] / 3, P[:, 1] / 3, 3, seed=23))
        a.put(K.Piece(P, F).box_uv(), "gravel", "#867F6C", 0, k=c, smooth=True, occ=.5)
        for _ in range(150):                                                                  # 碎石滩上冒出来的草和小石头，靠崖脚、离路远的地方多
            s_, v_ = r_.uniform(101, 127), r_.uniform(8.6, 21.5)
            if r_.random() > .25 + .75 * np.clip((v_ - 9) / 8, 0, 1) or (112 < s_ < 121 and v_ < 9.2 and e > 0):
                continue
            z_ = float(bank_h(s_, v_ * e))
            if r_.random() < .30:
                d_ = r_.uniform(.12, .42)
                a.put(K.stone(r_, d_ * 1.3, d_, d_ * .7, 1, .4, .10, 2, .5).turn(0, 0, r_.uniform(0, 6)).move(s_, v_ * e, z_ + d_ * .16), "rock", ["#8E8A80", "#7C7A72", "#9A968C"][int(r_.integers(3))], .08)
            else:
                foliage(a, (s_, v_ * e, z_ + .02), (r_.uniform(.22, .55), r_.uniform(.22, .55), .16), int(r_.integers(18, 44)), ("#5E7F3A", "#789A48", "#93AE5A", "#A7B867"), .19, "#EFE6D2" if r_.random() < .2 else "#D9B24C", 3 if r_.random() < .3 else 0, lo=0)
        W_ = warp(P)
        Y.walk("bank", *[[W_[q[0]], W_[q[1]], W_[q[2]]] for q in F], *[[W_[q[0]], W_[q[2]], W_[q[3]]] for q in F])


def lookout(a):
    """滝見台：左岸伸出去的木平台。"""
    s0, s1, v0, v1, z = 112.0, 120.0, 3.6, 8.0, .15
    for i in range(24):
        s = s0 + (s1 - s0) * i / 24
        a.B(s + .01, s + (s1 - s0) / 24 - .01, v0, v1, z - .06, z, K.srgb("#8E6E52") * a.rng.uniform(.88, 1.1), b=.010)
    for v in np.linspace(v0 + .1, v1 - .1, 4):
        for s in (s0 + .3, s1 - .3):
            a.B(s - .1, s + .1, v - .1, v + .1, -3.6, z - .06, DARK2, b=.015)
    with a.at((s0, v0 + .05, z), 0):
        Y.rail(a, 0, s1 - s0, 0, 0, .95, 1.6, DARK, False)
    with a.at((s1 - .05, v0, z), pi / 2):
        Y.rail(a, 0, v1 - v0, 0, 0, .95, 1.5, DARK, False)
    Y.walk("look", warp([(s0, v0, z), (s1, v0, z), (s1, v1, z), (s0, v1, z)]))
    seg_col(s0, s1, v0 - .02, v0 + .10, z - .3, z + .9)
    c = W3(s1, 0, 0)
    Y.col(-.10, .04, v0, v1, z - .3, z + .9, yaw_at(s1), tuple(c))
    bench(a, 115.6, 7.2, z, pi)


def footbath(a, b):
    """和楽足湯：河边的木棚，一槽热水，两排矮凳。右岸 s 54–64。"""
    s0, s1, v0, v1 = 54.0, 62.0, -10.4, -7.0
    for s in (s0, (s0 + s1) / 2, s1):
        for v in (v0, v1):
            a.B(s - .09, s + .09, v - .09, v + .09, -.05, 2.75, DARK, b=.014)
            c = W3(s, v, 0)
            Y.col(-.12, .12, -.12, .12, 0, 2.7, 0, tuple(c))
    for v in (v0, v1):
        a.beam((s0 - .3, v, 2.70), (s1 + .3, v, 2.70), .14, .22, DARK, segs=3, b=.014)
    for s in (s0, (s0 + s1) / 2, s1):                                                        # 横拉的梁，木牌挂在头一根上
        a.beam((s, v0, 2.66), (s, v1, 2.66), .12, .20, DARK, segs=2, b=.012)
    f = Y.Roof(a, s0 - .9, s1 + .9, v0 - .9, v1 + .9, 2.62, .44, 0, "x", lift=.05, reach=1.2, sag=.04, over=0, ov=.9, pitch=.44)
    roofed(a, f, lid=True)
    vm = (v0 + v1) / 2
    for v, e in ((vm - .62, -1), (vm + .62, 1)):                                              # 槽沿就是凳子
        a.B(s0 + .5, s1 - .5, v - (.34 if e < 0 else 0), v + (.34 if e > 0 else 0), 0, .42, "#B08A5E", b=.02)
        for k in range(4):
            q = s0 + 1.3 + k * 1.8
            p = W3(q, v + e * .17, .42)
            Y.MARKS.append(("soak", p, yaw_at(q) + (pi if e < 0 else 0), dict(name="ashi_%d%s" % (k, "a" if e < 0 else "b"))))
    for s in (s0 + .5, s1 - .62):
        a.B(s, s + .12, vm - .62, vm + .62, 0, .42, "#B08A5E", b=.012)
    a.b(s0 + .6, s1 - .6, vm - .62, vm + .62, .02, .05, "#7F8A7A", "stone", "b")
    seg_col(s0 + .5, s1 - .5, vm - .96, vm + .96, 0, .42)
    p = W3((s0 + s1) / 2, vm, 0)
    q = [warp([(s, v, 0)])[0] for s, v in ((s0 + .6, vm - .62), (s1 - .6, vm - .62), (s1 - .6, vm + .62), (s0 + .6, vm + .62))]
    g = K.Geo()
    g.add(K.Piece([(x, y, p[2] + .34) for x, y, _ in q], [(0, 1, 2, 3)], None, np.array([(x, y) for x, y, _ in q])), (1, 1, 1), 0)
    b.append(g)
    with a.at((s0 + .1, vm, 1.55), -pi / 2):
        sign_v(a, 0, 0, 0, "sign_5", .95, .30, .06)
    for s in (s0 + 2, s1 - 2):
        Y.lantern_box(a, s, vm, 2.05, .26, .40, wall_=False)
        a.b(s - .008, s + .008, vm - .008, vm + .008, 2.5, 3.4, IRON, "metal", "tb")
    p = W3((s0 + s1) / 2, vm, 2.1)
    Y.MARKS.append(("lantern", p, 0, dict(reach=6.5)))
    for k in range(3):
        Y.MARKS.append(("steam", W3(s0 + 1.8 + k * 2.2, vm, .40), 0, dict(size=.8)))


def stairs(a, s0=66.0, v0=-3.45):
    """下到河滩的石阶，贴着右岸往上游走。"""
    z1 = levels()[5][2] + .10 - SITE["slope"] * s0
    n = 11
    for i in range(n):
        z = -(i + 1) * (-z1) / n
        s = s0 + i * .36
        a.B(s, s + .40, v0, v0 + 1.05, z1 - .75, z, "#9A968A", "stone", b=.02, wear=.7)
        Y.walk("stairs", warp([(s, v0, z), (s + .37, v0, z), (s + .37, v0 + 1.05, z), (s, v0 + 1.05, z)]))


def build_street(coll):
    H = SITE["half"]
    obs, tubs = [], []
    lv = levels()
    cuts = [-112, -78, -44, -10, 24, 58, 100]
    stair = (65.0, 71.0)
    brs = [(s - 2.0, s + 2.0) for _, s in BRIDGES]
    for i, (s0, s1) in enumerate(zip(cuts[:-1], cuts[1:])):
        a = Asm("STREET_%d" % i, 1401 + i)
        Y.SR = Y.SC = Asm("SNOW_street_%d" % i, 1501 + i)
        for e in SIDES:
            v0, v1 = sorted((e * (H + .62), e * (SITE["street"] + .02)))
            pave(a, s0, s1, v0, v1)
            seg_walk(s0, s1, *sorted((e * (H + .02), e * 22.0)), 0.0)
            lo = min(q[2] for q in lv if q[1] > s0 and q[0] < s1) - .5 - SITE["slope"] * (s0 if True else 0)
            masonry(a, s0, s1, e, lo, -.16)
            seg_col(s0, s1, *sorted((e * (H + .16), e * (H + .7))), lo - .4, -.05)
            s = s0
            while s < s1 - .02:                                                               # 岸沿的压顶石
                w = min(a.rng.uniform(.9, 1.5), s1 - s)
                w = s1 - s if s1 - s - w < .4 else w
                q0, q1 = sorted((e * (H + .02), e * (H + .60)))
                a.B(s + .008, s + w - .008, q0, q1, -.20, .02, K.srgb("#A39E92") * a.rng.uniform(.9, 1.06), "stone", b=.025, wear=.7)
                s += w
            q0, q1 = sorted((e * (SITE["street"] + .02), e * 24.0))                           # 房前屋后的碎石地
            a.put(K.sheet(lambda u, v: np.stack([s0 + (s1 - s0) * u, q0 + (q1 - q0) * v, np.full_like(u, -.012)], 1), max(2, int((s1 - s0) / 4)), 4, s1 - s0, q1 - q0), "gravel", "#8B8474", .02, occ=.5)
            stakes(a, s0, s1, e * (H + .30), e, skip=brs + ([stair] if e < 0 else []))
            for k in range(int((s1 - s0) / 5.5)):
                s = s0 + 2.0 + k * 5.5 + a.rng.uniform(0, 1.5)
                door = any(q == e and abs(s - (u + e * FRONT[k_][0])) < FRONT[k_][1] for k_, u, q in INNS)
                if not door and any(q == e and abs(s - u) < 9 for _, u, q in INNS) and not any(abs(s - q) < 3 for _, q in BRIDGES) and not (e < 0 and 52 < s < 72):
                    planter(a, s, e * (SITE["street"] - .34 - a.rng.uniform(0, .10)), 0, k)
        for q0, q1, z in lv:
            u0, u1 = max(q0, s0), min(q1, s1)
            if u1 - u0 > 1:
                river_bed(a, u0, u1, z)
                Y.walk("bed", *[warp([(p, -H - .1, z - .42 - SITE["slope"] * p), (p + 3.0, -H - .1, z - .42 - SITE["slope"] * (p + 3.0)), (p + 3.0, H + .1, z - .42 - SITE["slope"] * (p + 3.0)), (p, H + .1, z - .42 - SITE["slope"] * p)]) for p in np.arange(u0, u1, 3.0)])
        for k, w in enumerate(WEIRS[:-1]):
            if s0 <= w < s1:
                weir(a, w, lv[k + 1][2], lv[k][2])
        for k, s in BRIDGES:
            if s0 <= s < s1:
                bridge(a, k, s)
        e = 1 if i % 2 else -1
        for k in range(int((s1 - s0) / 13)):                                                  # 沿街的单头灯，两岸错开
            s = s0 + 6.5 + k * 13.0
            e = -e
            if any(abs(s - q) < 4 for _, q in BRIDGES) or (e < 0 and 63 < s < 73):
                continue
            lamp_post(a, s, e * (H + .95), 0, 1, 2.9)
        if s0 <= 54 < s1 or s0 <= 58 < s1:
            if i == 5:
                footbath(a, tubs)
                stairs(a)
                bench(a, 77.0, -6.2, 0, pi)
                bench(a, 82.0, 6.4, 0, 0)
                lamp_post(a, 84.5, -6.6, 0, 3, 3.3)                                             # 行人走 v=±4.74、±5.24 两条道，灯柱要让开
        if i == 0:
            for v in (5.6, -5.6):
                lamp_post(a, -110.0, v, 0, 3, 3.5)
            for e in SIDES:
                wing(a, s0, e, H, 13.0, -4.7, .02)
                n = 4
                for q in range(n):                                                             # 断头这一边也有木桩铁链
                    v = e * (H + .75 + q * 1.75)
                    a.turn([(.075, -.05), (.073, .66), (.080, .67), (.080, .80), (.060, .84), (.002, .86)], s0 + .30, v, 0, "#4A382E", "dark", 7)
                    if q:
                        w_, u_ = v - e * 1.75, np.linspace(0, 1, 7)
                        a.tube(np.stack([np.full(7, s0 + .30), w_ + (v - w_) * u_, .64 - .26 * 4 * u_ * (1 - u_) * .62], 1), .014, IRON, "metal", 4, False)
                c = W3(s0 + .30, 0, 0)
                Y.col(-.06, .06, *sorted((e * (H + .60), e * (H + .85 + 1.75 * (n - 1)))), -.2, .72, yaw_at(s0), tuple(c))
            a.B(-109.0, -108.7, 15.0, 17.6, -.1, .7, "#8D887C", "stone", b=.03)               # 镇口的木碑
            a.B(-108.98, -108.72, 15.35, 15.62, .6, 3.2, DARK, b=.02)
            a.B(-108.98, -108.72, 16.98, 17.25, .6, 3.2, DARK, b=.02)
            solid_at(-108.85, 16.3, .17, 1.32, -.2, 3.2)
            with a.at((-109.0, 16.3, 1.0), -pi / 2):
                sign_v(a, 0, .1, 0, "sign_5", 2.0, .92, .10)
        # 路灯、桥、台阶都按直的坐标建；到这里一起弯过去。跟着弯的标记也要换算（堰、足湯、滝自己换过了）
        finish(a, Y.SR, obs, coll)
    a = Asm("FALLS", 1601)
    Y.SR = Y.SC = Asm("SNOW_falls", 1602)
    cliff(a)
    lookout(a)
    banks(a)
    pave(a, 100.0, 124.0, 5.05, 7.45, .025, (.8, .6), ("#8F8A7C", "#7E7B70", "#9A9486"))
    pave(a, 100.0, 110.0, -7.30, -5.05, .025, (.8, .6), ("#8F8A7C", "#7E7B70", "#9A9486"))
    Y.walk("path", warp([(100, 5.05, .025), (124, 5.05, .025), (124, 7.45, .025), (100, 7.45, .025)]), warp([(100, -7.30, .025), (110, -7.30, .025), (110, -5.05, .025), (100, -5.05, .025)]))
    for e in SIDES:
        for row in range(4):                                                                  # 叠石护岸：大石一层压一层，上面的都有下面的托着
            top = -2.45 + row * .74
            s = 99.7 + (row % 2) * .5
            while s < 124.5:
                d = a.rng.uniform(.86, 1.12)
                v_ = 3.18 + row * .40 + a.rng.uniform(-.08, .08)
                k = np.clip((s - 119.0) / 5.5, 0, 1)                                             # 快到滝壺时跟着地面一起低下去
                z = min(top, float(bank_h(s, v_ + .5)) + .10) if k > 0 else top
                a.put(K.stone(a.rng, d * 1.34, d * 1.05, d * .96, 2 if row > 1 else 1, .26, .10, 3, .6).turn(0, 0, a.rng.uniform(-.25, .25)).move(s + d * .5, e * v_, z - d * .36), "rock", ["#8E8A80", "#7C7A72", "#9A968C"][a.rng.integers(3)], .08)
                if row > 1 and a.rng.random() < .8:
                    Y.snow_cap(Y.SC, s + d * .5, e * (v_ - .06), z + d * .06, d * .40, h=.14, n=9)
                s += d * .98
        for q in np.arange(100.0, 124.0, 2.0):                                                 # 碰撞跟着石头一层一层退上去，踩在哪层就站在哪层
            for row in range(4):
                v0, zt = 2.76 + row * .40, min(-2.45 + row * .74, float(bank_h(q + 1.0, 3.68 + row * .40)) + .10)
                solid_at(q + 1.0, e * (v0 + 4.50) / 2, 1.02, (4.50 - v0) / 2, -5.0, min(zt + .03, -.02))
    river_bed(a, 100, 130, lv[-1][2])
    Y.walk("bed", warp([(100, -H, lv[-1][2] - .42 - SITE["slope"] * 100), (128, -H, lv[-1][2] - .42 - SITE["slope"] * 128), (128, H, lv[-1][2] - .42 - SITE["slope"] * 128), (100, H, lv[-1][2] - .42 - SITE["slope"] * 100)]))
    stakes(a, 100.5, 111.5, 4.85, 1)
    lamp_post(a, 106, 8.0, 0, 1, 2.9)
    lamp_post(a, 118.5, 7.4, .15, 1, 2.7)
    finish(a, Y.SR, obs, coll)
    waters(coll)
    for g in tubs:
        g.to_object("WATER_ashi", coll, [T.M.list[T.M.idx["water"]]])
    Y.bake([o for o in obs if not o.name.startswith("SNOW")][:0] or [])
    helpers(coll, "town")


BENT = [0]


def finish(a, snow, obs, coll):
    a.V = [warp(v) for v in a.V]
    for g in (a, snow):
        g.marks = [(k, W3(*p), yaw + yaw_at(float(p[0])), *kw) for k, p, yaw, *kw in g.marks]
    o = a.done(coll)
    K.bake_occ(o, dist=.9, rays=24, floor=False)
    v = np.empty(len(o.data.vertices), np.float32)
    o.data.attributes["occ"].data.foreach_get("value", v)
    o.data.attributes["occ"].data.foreach_set("value", np.clip(v * .75, 0, 1).astype(np.float32))
    obs.append(o)
    if snow.V:
        snow.V = [warp(q) for q in snow.V]
        obs.append(snow.done(coll, sharp=None))


# ============================================================================ 祭典：摊位、灯笼串、台船、观礼垫
def chochin(a, x, y, z, s=1.0, col="#C8402F", ink=None):
    """纸灯笼：红白两色，里头亮着。"""
    pr = [(.055, 0), (.105, .035), (.150, .11), (.160, .19), (.150, .27), (.105, .345), (.055, .38)]
    a.turn([(q * s, (h - .38) * s) for q, h in pr], x, y, z, col, "lamp", 10)
    for h0, h1 in ((-.40, -.375), (-.005, .02)):
        a.turn([(.062 * s, h0 * s), (.062 * s, h1 * s)], x, y, z, "#2A2524", "paint", 8)


def yatai(coll, i, name, sign, cloth, goods):
    a = Asm("YATAI_%d" % i, 1700 + i)
    Y.SR = Y.SC = Asm("SNOW_yatai_%d" % i, 1750 + i)
    r = a.rng
    W, D, h = 3.0, 1.9, 2.35
    for x in (-W / 2, W / 2):
        for y in (0, D):
            a.b(x - .025, x + .025, y - .025, y + .025, 0, h if y == 0 else h + .35, "#C9CCCB", "metal", "tb")
    a.b(-W / 2, W / 2, .0, .62, .0, .86, cloth, "cloth", "tb", wear=0)                              # 台布
    a.B(-W / 2 - .04, W / 2 + .04, -.05, .68, .86, .91, "#B98F5E", b=.01)
    n = 9                                                                                         # 顶篷：一条条红白布，前沿锯齿
    for k in range(n):
        x0, x1 = -W / 2 - .12 + (W + .24) * k / n, -W / 2 - .12 + (W + .24) * (k + 1) / n
        c = cloth if k % 2 == 0 else "#F4EEE0"
        V = [(x0, -.55, h - .05), (x1, -.55, h - .05), (x1, D + .1, h + .42), (x0, D + .1, h + .42), (x0, -.57, h - .34), ((x0 + x1) / 2, -.57, h - .44), (x1, -.57, h - .34)]
        a.put(K.Piece(V, [(0, 1, 2, 3), (4, 5, 6, 1, 0)]).box_uv(r), "cloth", c, .03, sway=np.array([0, 0, 0, 0, .02, .03, .02]), occ=.3)
    a.front(sign, -W / 2 + .05, W / 2 - .05, h + .02, h + .66, -.60, mat="art", occ=.1)
    a.b(-W / 2, W / 2, -.59, -.56, h, h + .68, "#6A4A35", skip="f")
    for k, (x0, x1) in enumerate(((-W / 2, -.5), (-.5, .5), (.5, W / 2))):                          # 背后三幅幕布：深浅相间，微微起褶，下沿离地
        c = cloth if k != 1 else "#F1E8D4"
        for back in (0, 1):
            p = K.sheet(lambda u, v, x0=x0, x1=x1: np.stack([x0 + (x1 - x0) * u, D - .02 + .018 * np.sin(u * 15 + k * 2) * (1 - v * .8) + .004 * back, .10 + (h + .20) * v], 1), 9, 3, x1 - x0, h, flip=bool(back))
            f_ = .80 + .16 * np.sin(p.V[:, 0] * 17 + k) + .10 * p.V[:, 2] / h
            a.put(p, "cloth", c, 0, k=f_ * (.92 if back else 1), smooth=True, sway=.02 * np.clip(1 - p.V[:, 2] / h, 0, 1), occ=.25)
    for s in (-1, 1):                                                                             # 两侧各垂一幅短帘
        for back in (0, 1):
            p = K.sheet(lambda u, v: np.stack([s * (W / 2 + .012 + .012 * np.sin(u * 13)) + .003 * back * s, .10 + (D - .15) * u, h + .42 * (.10 + (D - .15) * u) / D - .62 * (1 - v) - .06], 1), 8, 2, D, .6, flip=bool(back) ^ (s < 0))
            a.put(p, "cloth", "#F1E8D4" if s > 0 else cloth, 0, k=.86 + .12 * np.sin(p.V[:, 1] * 14), smooth=True, sway=.02, occ=.2)
    for x, y, w_, d_, z0, h_, c in ((-1.05, 1.52, .62, .40, 0, .34, "#B08A5C"), (-1.02, 1.54, .56, .36, .34, .30, "#A07A50"), (1.08, 1.50, .58, .42, 0, .40, "#5C8AA0"), (.52, 1.60, .34, .30, 0, .30, "#B9604A")):   # 摊主身后的木箱、冷藏箱
        a.B(x - w_ / 2, x + w_ / 2, y - d_ / 2, y + d_ / 2, z0 + .004, z0 + h_, c, "wood" if c[1] in "BA" and c != "#B9604A" else "paint", b=.012)
        if c in ("#B08A5C", "#A07A50"):
            for q in (.28, .72):
                a.b(x - w_ / 2 - .006, x + w_ / 2 + .006, y - d_ / 2 - .008, y - d_ / 2, z0 + h_ * q - .03, z0 + h_ * q + .03, "#8A6642", "wood")
        else:
            a.b(x - w_ / 2 - .012, x + w_ / 2 + .012, y - d_ / 2 - .012, y + d_ / 2 + .012, z0 + h_, z0 + h_ + .05, "#EEF1EE", "paint")
    for q in range(6):                                                                            # 台布下摆的褶
        x = -W / 2 + (q + .5) * W / 6
        a.b(x - .016, x + .016, -.012, .001, .02, .84, K.srgb(cloth) * .72, "cloth", "k", wear=0)
    for x in (-W / 2 + .3, 0, W / 2 - .3):
        chochin(a, x, -.70, h - .08, .85, "#D8483A" if x else "#F6EBD0")
    for x in (-.8, .8):                                                                           # 光灯泡
        a.orb(x, .35, h - .28, .075, mat="lamp", col="#FFF6DC", n=8, m=6)
        a.b(x - .006, x + .006, .345, .357, h - .2, h + .1, IRON, "metal", "tb")
    goods(a, r, W)
    a.mark("lantern", (0, -.6, 1.9), 0, reach=6.0)
    a.mark("keeper", (0, 1.25, 0), pi)
    a.mark("shop", (0, -.75, 0), 0, name="s")
    Y.col(-W / 2, W / 2, -.05, .68, 0, .92)
    Y.col(-W / 2, W / 2, D - .05, D + .02, 0, 2)
    a.done(coll)
    Y.snow_bar(Y.SR, (0, -.45, h + .06), (0, D, h + .47), W * .98, .10, .06, segs=3)
    Y.SR.done(coll, sharp=None)
    helpers(coll, "y%d" % i)


def g_ice(a, r, W):
    a.B(-.35, .25, .12, .52, .91, 1.42, "#4E9DB8", "paint", b=.03)
    a.turn([(.16, 0), (.17, .10), (.10, .12)], -.05, .32, 1.42, "#C9CCCB", "metal", 10)
    for k, c in enumerate(("#D8433A", "#3E8FC9", "#5DAF5A", "#F0C043")):
        R.bottle(a, .55 + k * .16, .42, .91, .045, .30, c)
    for k in range(5):
        R.cup(a, -1.2 + k * .17, .20, .91, .05, .09, "#F4F6F6", "#F4F6F6")
        a.orb(-1.2 + k * .17, .20, 1.03, .062, .062, .055, ["#E9707A", "#8FC6E8", "#A8D99A", "#F4D77A", "#FFFFFF"][k], "paint", 8, 5)


def g_soba(a, r, W):
    a.B(-1.1, .7, .06, .56, .91, .99, "#3A3838", "metal", b=.01)
    for k in range(70):
        x, y = r.uniform(-1.0, .55), r.uniform(.12, .50)
        q = r.uniform(0, TAU)
        a.tube([(x, y, 1.005), (x + .08 * cos(q), y + .06 * sin(q), 1.03), (x + .15 * cos(q + .6), y + .10 * sin(q + .6), 1.008)], .012, ["#B8823E", "#A06A2E", "#D09A52"][k % 3], "paint", 4, False)
    for k in range(6):
        a.b(.85 + (k % 3) * .20, 1.02 + (k % 3) * .20, .10 + (k // 3) * .22, .28 + (k // 3) * .22, .91, .96, "#F4F1E6", "paint")


def g_tako(a, r, W):
    a.B(-1.0, .5, .08, .56, .91, .98, "#3A3838", "metal", b=.01)
    for i in range(9):
        for j in range(3):
            a.orb(-.90 + i * .165, .17 + j * .15, .995, .055, col=["#C9853E", "#B87432", "#D89A52"][(i + j) % 3], mat="paint", n=7, m=4)
    for k in range(3):
        R.dish(a, .80 + k * .22, .30, .92, .10, "#E9D9B0")
        for q in range(4):
            a.orb(.76 + k * .22 + (q % 2) * .08, .26 + (q // 2) * .08, .955, .038, col="#B87432", mat="paint", n=6, m=4)


def g_fish(a, r, W):
    a.B(-1.3, 1.3, .02, .62, .91, 1.10, "#3C86B0", "paint", b=.02)
    a.b(-1.24, 1.24, .06, .58, 1.06, 1.075, "#8FD0D8", "paint", "b")
    for k in range(26):
        x, y, q = r.uniform(-1.15, 1.15), r.uniform(.12, .52), r.uniform(0, TAU)
        c = ["#E8542F", "#F07A3E", "#F6F0E6", "#2E2A2C"][r.choice(4, p=[.5, .25, .15, .1])]
        a.orb(x, y, 1.085, .042, .018, .012, c, "paint", 6, 4)
        a.b(x + .03, x + .07, y - .015, y + .015, 1.080, 1.086, c, "paint")


def g_ringo(a, r, W):
    a.B(-1.2, 1.2, .10, .50, .91, 1.0, "#F2ECDC", "paint", b=.02)
    for i in range(12):
        for j in range(2):
            x, y = -1.08 + i * .196, .20 + j * .20
            a.tube([(x, y, 1.0), (x, y, 1.17)], .008, "#E9D9B0", "wood", 4)
            a.orb(x, y, 1.22, .062, col="#B9271F" if (i + j) % 4 else "#7DAF4E", mat="paint", n=8, m=6)


def build_matsuri(coll):
    for i, q in enumerate((("氷", "st_ice", "#3E93B4", g_ice), ("やきそば", "st_soba", "#C8402F", g_soba), ("たこやき", "st_tako", "#D8902A", g_tako), ("金魚", "st_fish", "#2F6F98", g_fish), ("りんご", "st_ringo", "#B9271F", g_ringo))):
        yatai(coll, i, *q)
    Y.SR = Y.SC = Asm("SNOW_x", 1799)
    a = Asm("LANTERNS", 1801)                                                                    # 一跨灯笼串：两根柱子之间 8 米，原点在左柱脚，沿 +X
    for x in (0.0,):
        a.turn([(.06, 0), (.045, 3.9), (.002, 3.95)], x, 0, 0, "#8E6A4C", "wood", 7)
    t = np.linspace(0, 1, 13)
    a.tube(np.stack([8 * t, 0 * t, 3.8 - .75 * 4 * t * (1 - t)], 1), .012, IRON, "metal", 4, False)
    for k in range(9):
        u = (k + .5) / 9
        chochin(a, 8 * u, 0, 3.8 - .75 * 4 * u * (1 - u) - .02, .92, "#D8483A" if k % 2 else "#F8EED6")
    a.mark("lantern", (4, 0, 2.7), 0, reach=6.0)
    a.done(coll)
    helpers(coll, "lan")
    a = Asm("BARGE", 1802)                                                                       # 打ち上げ台船：甲板上一排排发射筒
    a.B(-9, 9, -3.6, 3.6, -.5, .55, "#4E5A62", "metal", b=.10)
    a.b(-8.8, 8.8, -3.4, 3.4, .55, .60, "#8A7A62", "wood", "b")
    for i in range(12):
        for j in range(4):
            x, y = -7.6 + i * 1.38, -2.3 + j * 1.5
            q = .13 + .07 * (j == 1) + .10 * (j == 2 and i % 3 == 0)
            a.turn([(q, 0), (q, 1.0 + q * 2.5), (q * .82, 1.0 + q * 2.5), (q * .82, .5)], x, y, .6, "#6A6E70", "metal", 9)
            a.b(x - .3, x + .3, y - q - .06, y - q, .75, .85, "#7A5A3E")
            a.b(x - .3, x + .3, y + q, y + q + .06, .75, .85, "#7A5A3E")
    for x in (-8.7, 8.7):
        a.orb(x, 0, 1.5, .12, mat="lamp", col="#FFB070", n=8, m=6)
        a.b(x - .03, x + .03, -.03, .03, .6, 1.4, IRON, "metal")
    a.done(coll)
    a = Asm("MAT", 1803)                                                                         # 观礼的红毯和坐垫
    a.b(-1.6, 1.6, -1.0, 1.0, .0, .02, "#B5352B", "cloth", "b", wear=0)
    for x in (-1.05, 0, 1.05):
        for y in (-.45, .45):
            a.puff(x - .26, x + .26, y - .26, y + .26, .02, .11, ["#3E5E86", "#D9A441", "#8E9A5A"][int(x + 1.5) % 3], "cloth")
            a.mark("seat", (x, y, .11), 0)
    a.done(coll)
    helpers(coll, "mat")
    a = Asm("YAGURA", 1804)                                                                      # 太鼓櫓：红白幕、四角灯笼、台上一面大鼓
    W, h = 1.7, 2.5
    for sx in SIDES:
        for sy in SIDES:
            a.B(sx * W - .09, sx * W + .09, sy * W - .09, sy * W + .09, 0, h + 2.5, "#A07A54", b=.014)
            chochin(a, sx * (W + .28), sy * (W + .28), h + 2.2, 1.2, "#D8483A")
            Y.col(sx * W - .1, sx * W + .1, sy * W - .1, sy * W + .1, 0, h)
    for t, yaw, L in T.sides(-W, W, -W, W).values():
        with a.at(t, yaw):
            for k in range(8):
                a.b(L * k / 8, L * (k + 1) / 8, -.03, -.01, h - 1.15, h - .05, "#C23A30" if k % 2 else "#F6F1E4", "cloth", "ktb", wear=0, sway=.0)
            a.beam((-.2, -.05, h - .06), (L + .2, -.05, h - .06), .10, .14, "#8A6546")
            Y.rail(a, .1, L - .1, 0, h, .75, 1.1, "#A07A54", False, light=True)
            a.beam((-.3, 0, h + 2.4), (L + .3, 0, h + 2.4), .12, .16, "#8A6546")
    a.b(-W, W, -W, W, h - .08, h, "#B08A60")
    with a.at((0, .2, h + .95), 0):
        a.turn([(.42, -.45), (.52, -.25), (.55, 0), (.52, .25), (.42, .45)], 0, 0, 0, "#8E3A2A", "wood", 18, rot=(pi / 2, 0, 0))
        for e in SIDES:
            a.disc("blank", (0, e * .452, 0), .42, 18, "y", col="#EFE3C6") if False else a.turn([(.42, 0), (.001, .004)], 0, e * .45, 0, "#EFE3C6", "paint", 18, rot=(-e * pi / 2, 0, 0))
        for x in (-.4, .4):
            a.beam((x, -.3, -.95), (x * .7, .3, -.3), .07, .07, "#7A5638")
            a.beam((x, .3, -.95), (x * .7, -.3, -.3), .07, .07, "#7A5638")
    f = Y.Roof(a, -W - .6, W + .6, -W - .6, W + .6, h + 2.45, .55, 1.1, "x", lift=.12, reach=1.2, sag=.03, ov=.6, pitch=.42)
    roofed(a, f, "#6E4A38", lid=True)
    a.mark("lantern", (0, -W - 1, h + 1.6), 0, reach=8)
    a.mark("drum", (0, -.75, h), pi)
    a.done(coll)
    helpers(coll, "yag")


def main():
    args = [q for q in K.argv() if not q.startswith("-")]
    only = [q for q in os.environ.get("M12_ONLY", "").split(",") if q]
    out = os.environ.get("M12_OUT") or None
    write_site()
    K.stage(floor=None)
    for part in args or ("inns", "street"):
        if part not in ("inns", "street"):
            sys.exit("没有这一件：%s（祭典摊位用 m12_sajiki.py 导出）" % part)
        T.M = Mats()
        coll = K.ensure_coll("AST_M12_" + part)
        reset()
        if part == "inns":
            build_inns(coll, only)
        else:
            build_street(coll)
        X.export("ginzan_" + part, coll, out)
        print({o.name: K.tris_of(o) for o in coll.objects if o.type == "MESH" and not o.name.startswith(("COL", "WALK"))}, flush=True)


if __name__ == "__main__":
    main()
