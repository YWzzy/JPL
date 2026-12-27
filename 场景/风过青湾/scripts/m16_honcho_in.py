"""《风过青湾》M16 本町通十二间店的店堂 jhon_in：招牌写什么，里面就是什么。

    BL=/Applications/Blender.app/Contents/MacOS/Blender
    $BL -b -t 3 --factory-startup --python-exit-code 1 --python m16_honcho_in.py -- jhon_in      # 导出；顺带把布置写进 roam/rooms.json
    M16_ONLY=HonA,HonC 只建几间（不导出）；M16_SHOT=<目录> 出检查图（从门口、柜台后、对角看）；M4_REPAINT=<贴图名> 重画

每间一件 SET_<店名>：店堂的地面、四面墙、天花板、家具、货，坐标就是房子自己的（原点在占地正中的地面，正面朝 −Y）。墙上的窗洞、门洞和 indoor.js 按 rooms.json 的 open、plan 挖的一致。
另有 NOREN_<店名>：通里屋的门帘，原点在挂杆正中。碰撞盒 COL_SET_<店名>_n；标记 MARK_seat（坐的人脸朝 yaw）、MARK_staff（店主站哪、脸朝哪）、MARK_lantern（灯，夜里进屋就亮）。
页面走到街口才下载这一包；没下载好时 indoor.js 照旧用通用家具布置。rooms 包里现成的家具（收银台、冰柜、织机……）不重复建，写在 plan.put：[名字, x, y, 转几度, 离地]。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m16_honcho", S + "/m16_honcho.py")
H = importlib.util.module_from_spec(spec)
sys.modules["m16_honcho"] = H
spec.loader.exec_module(H)
Q, K, T, R, X = H.Q, H.K, H.T, H.R, H.X

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit, lerp, hexk, mixc, SIDES = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit, Q.lerp, Q.hexk, Q.mixc, (-1, 1)
WEB, SHOT, ONLY = H.WEB, H.SHOT, H.ONLY
FL, TOP, IN = .04, 2.90, .15                                                                               # 地板、天花板离房子原点多高（和 indoor.js 算出来的一致）；墙面离外墙多远
IRON, BRASS, STEEL, DARK = "#3A3634", "#C2A05C", "#B9BDBB", "#4E3A2C"
WAL, OAK, KEY, HIN = "#7A5A42", "#B98F5E", "#96643F", "#D2B07C"

# ============================================================================ 贴图一：店里的画、花布、唱片、旧广告
ART = H.Page("In", 1024)
W_ = "#F4EEDC"
KIMONO = dict(shima=("#33485F", "#E9E0C8"), kasuri=("#2F4056", "#E6E2D2"), asa=("#B5523C", "#F1E3C4"), nami=("#5E8A94", "#F2EDDC"), hana=("#8C5A7A", "#F3D9DE"), yabane=("#7A3B4A", "#EFE3CC"), ichi=("#5E7348", "#E4DDB8"), kiku=("#D9A441", "#8C3A2E"))


def cloth_(name):
    """和服料子：一格四方连续的花样。"""
    base, ink = KIMONO[name]

    def go(p, r, x, y, W, H_):
        a = lambda pts, L, w, c=ink, t=0, b="flat": T.at(p, [(x + u, y + v) for u, v in pts], L, w, c, t, b, da=.03)
        g = [(u, v) for u in np.arange(.16, W, .32) for v in np.arange(.16, H_, .32)]
        if name == "shima":
            for k, u in enumerate(np.arange(.05, W, .107)):
                a([(u, H_ / 2)], H_ * 1.05, .028 if k % 3 else .055, ink if k % 3 else "#C9704E", pi / 2)
        elif name == "kasuri":
            a(g, .15, .035), a(g, .15, .035, t=pi / 2), a([(u + .16, v + .16) for u, v in g], .05, .05, b="dab")
        elif name == "asa":
            for t in (0, pi / 3, -pi / 3):
                a(g, .34, .022, t=t)
        elif name == "nami":
            for k in range(3):
                for u, v in g:
                    t = np.linspace(.25, pi - .25, 6)
                    a([(u + (.16 - .045 * k) * cos(q), v - .08 + (.16 - .045 * k) * sin(q)) for q in t], .06, .018, t=.0)
        elif name in ("hana", "kiku"):
            for i, (u, v) in enumerate(g):
                for q in range(5 if name == "hana" else 9):
                    t = q * TAU / (5 if name == "hana" else 9) + i
                    a([(u + .05 * cos(t), v + .05 * sin(t))], .075, .045 if name == "hana" else .022, (ink, "#F6EFDD")[i % 2], t, "leaf")
                a([(u, v)], .035, .035, "#E3B24C", b="dab")
        elif name == "yabane":
            for i, u in enumerate(np.arange(.08, W, .16)):
                for v in np.arange(.0 + .08 * (i % 2), H_, .16):
                    a([(u - .035, v)], .11, .040, (ink, "#C98F8A")[i % 2], .9), a([(u + .035, v)], .11, .040, (ink, "#C98F8A")[i % 2], -.9)
        else:
            a([(u, v) for i, u in enumerate(np.arange(.08, W, .16)) for j, v in enumerate(np.arange(.08, H_, .16)) if (i + j) % 2], .16, .16)
    return base, go


for _n in KIMONO:
    _b, _f = cloth_(_n)
    ART.cell("k_" + _n, 128, 128, [_b, "#%02X%02X%02X" % tuple(int(255 * v) for v in np.clip(K.srgb(_b) * 1.05, 0, 1))], _f)


def face_(skin="#E9C9A6", hair="#2E2826", body="#4A5A6A", bg=("#C9BFA8", "#B9AE96"), old=False, two=False):
    """相框里的人像：背景渐变、肩膀、脸、头发，几笔就够。"""
    def go(p, r, x, y, W, H_):
        for k in range(6):
            T.at(p, [(x + W / 2, y + H_ * (k + .5) / 6)], W * 1.05, H_ / 5, bg[0] if k > 2 else bg[1], 0, "wash")
        for dx, s in (((-.13, .82), (.14, .90)) if two else ((0, 1),)):
            cx = x + W * (.5 + dx * 1.3)
            for k in range(4):
                T.at(p, [(cx, y + H_ * (.05 + .075 * k))], W * (.66 - .09 * k) * s, H_ * .10, body, 0, da=0.0)
            T.at(p, [(cx, y + H_ * .36)], W * .12 * s, H_ * .10, skin, pi / 2), T.at(p, [(cx, y + H_ * .55 * (.5 + .5 * s))], H_ * .25 * s, W * .24 * s, skin, pi / 2, "dab")
            T.at(p, [(cx, y + H_ * .655 * (.5 + .5 * s))], W * .30 * s, H_ * .11 * s, hair, 0, "dab")
            for q in SIDES:
                T.at(p, [(cx + q * W * .115 * s, y + H_ * .58 * (.5 + .5 * s))], H_ * .13 * s, W * .055 * s, hair, pi / 2), T.at(p, [(cx + q * W * .05 * s, y + H_ * .545 * (.5 + .5 * s))], W * .03, H_ * .018, "#3A2E28", 0, "dab")
            T.at(p, [(cx, y + H_ * .465 * (.5 + .5 * s))], W * .055, H_ * .013, "#A85A4A", 0)
    return go


for _i, _k in enumerate((dict(), dict(skin="#EACDAE", hair="#5E4030", body="#B5523C", bg=("#D9CDB4", "#C2B596")), dict(body="#F2EEE2", bg=("#8FA3A8", "#7C9197"), two=True), dict(skin="#E3BE98", hair="#D9D5CB", body="#5E4A3C", bg=("#C9B48C", "#B39E78")),
                         dict(body="#8C3A4A", bg=("#E3D9C4", "#CFC3A8")), dict(skin="#EBD0B2", hair="#2E2826", body="#33485F", bg=("#BCC7B4", "#A5B19C")))):
    ART.cell("p_%d" % _i, 80, 112, ["#C9BFA8"], face_(**_k))


def backdrop(p, r, x, y, W, H_):
    """照相馆的布景：褪色的湖、远山、云，两边一丛树影。"""
    for k in range(9):
        q = (k + .5) / 9
        T.at(p, [(x + W / 2, y + H_ * q)], W * 1.05, H_ / 7, ["#8E9A86", "#96A38E", "#9FB0A6", "#B4C2B8", "#C6CEC0", "#D3D3C0", "#D9D2BA", "#D6CBAF", "#CFC2A6"][k], 0, "wash")
    for k in range(12):
        q = (k + .5) / 12
        T.at(p, [(x + W * .56, y + H_ * (.42 + .30 * q))], W * (.62 * (1 - q) ** 1.2 + .05), H_ * .035, "#EFEBDD" if q > .66 else "#8FA3AC", 0, da=0.0)
    for k in range(6):
        T.at(p, [(x + W * (.15 + .14 * k), y + H_ * (.30 - .02 * (k % 2)))], W * .3, H_ * .02, "#C9D3CB", 0, "dry")
    for u, n in ((.06, 26), (.94, 26)):
        for _ in range(n):
            T.at(p, [(x + W * (u + r.normal(0, .06)), y + H_ * r.uniform(.12, .78))], .16, .07, ["#6E7F66", "#7E8E72", "#5E6F5A"][_ % 3], r.uniform(0, 3), "leaf")


ART.cell("backdrop", 256, 256, ["#C6CEC0"], backdrop)
_ad = lambda n, cols, deco, words: ART.cell("ad_" + n, 112, 168, cols, deco, words)
_ad("med", ["#F2E6C4", "#EDDFB8"], H.both(H.edge("#A83A2C", .04, .03), lambda p, r, x, y, W, H_: [T.at(p, [(x + W * .5, y + H_ * .34)], .34, .34, "#C0392B", 0, "dab"), T.at(p, [(x + W * .5, y + H_ * .34)], .20, .06, W_, 0), T.at(p, [(x + W * .5, y + H_ * .34)], .20, .06, W_, pi / 2)] and None), [("胃腸丸", .333, .78, .17, "#8E2F24", "got", False, 1.0), ("食後三粒", .333, .10, .085, "#33485F", "got", False, 1.0)])
_ad("eye", ["#3F7F7A", "#397571"], H.both(H.edge(W_, .04, .025), lambda p, r, x, y, W, H_: [T.at(p, [(x + W / 2, y + H_ * .42)], .62, .26, W_, 0, "leaf"), T.at(p, [(x + W / 2, y + H_ * .42)], .18, .18, "#33485F", 0, "dab")] and None), [("目薬", .333, .78, .20, W_, "min", False, 1.0), ("月しづく", .333, .11, .095, "#F1D27E", "maru", False, 1.0)])
_ad("kaze", ["#E9B64A", "#E2AE40"], H.both(H.edge("#33485F", .04, .03), H.fuji(.333, .26, .44, .26, "#33566F")), [("風邪薬", .333, .78, .17, "#33485F", "got", False, 1.0), ("ふじ散", .333, .11, .11, "#8E2F24", "min", False, 1.0)])
_ad("shoe", ["#E7DCC0", "#E0D4B4"], lambda p, r, x, y, W, H_: [T.at(p, [(x + W * .48, y + H_ * .42)], .62, .16, "#6B3A2A", -.12, da=0.0), T.at(p, [(x + W * .70, y + H_ * .49)], .26, .22, "#6B3A2A", .1), T.at(p, [(x + W * .82, y + H_ * .36)], .10, .12, "#2E2826", 0), T.at(p, [(x + W * .5, y + H_ * .35)], .74, .03, "#2E2826", -.06)] and None, [("本革靴", .333, .80, .17, "#33485F", "got", False, 1.0), ("足にやさしい", .333, .12, .075, "#6B3A2A", "maru", False, 1.0)])
_ad("hair", ["#F3D9D6", "#EECFCC"], face_("#EFD2B4", "#6A3A2A", "#5E8A94", ("#F3D9D6", "#E9C2C4")), [("新しい髪", .333, .92, .085, "#8C3A4A", "maru", False, 1.0)])
_ad("cut", ["#D6E1E6", "#CBD8DE"], face_("#E9C9A6", "#2E2826", "#33485F", ("#D6E1E6", "#B9CAD2")), [("男の整髪", .333, .92, .085, "#2F5A8C", "got", False, 1.0)])
_ad("sake", ["#8E2F24", "#852A20"], H.both(H.edge("#E3B24C", .04, .03), H.fuji(.333, .16, .50, .30, "#E9E0C8", "#FBF7EA")), [("富士の露", .333, .74, .135, "#F3D98E", "min", False, 1.0), ("特級", .333, .56, .10, W_, "min", False, 1.0)])
_ad("clock", ["#2F4056", "#2A3A4E"], H.both(H.edge("#E3B24C", .04, .025), lambda p, r, x, y, W, H_: [T.at(p, [(x + W / 2, y + H_ * .40)], .46, .46, W_, 0, "dab"), T.at(p, [(x + W / 2 + .06, y + H_ * .43)], .18, .03, "#2E2826", .5), T.at(p, [(x + W / 2 - .02, y + H_ * .47)], .14, .035, "#2E2826", 1.9)] and None), [("時を贈る", .333, .84, .115, "#F3D98E", "min", False, 1.0)])
_REC = (("#B5432F", "#F1D27E"), ("#33566F", "#E9A0AE"), ("#2E2826", "#D9A441"), ("#5E7F54", "#F4EEDC"), ("#D9A441", "#8C3A30"), ("#8C5A7A", "#F1E3C4"), ("#EDE3CC", "#B5432F"), ("#3F7F7A", "#F1E6C4"))
for _i, (_a, _c) in enumerate(_REC):
    ART.cell("r_%d" % _i, 64, 64, [_a], (lambda c, i: lambda p, r, x, y, W, H_: [T.at(p, [(x + W * (.35 + .08 * (i % 4)), y + H_ * (.42 + .05 * (i % 3)))], .34 + .04 * (i % 3), .30, c, i * .7, ("dab", "leaf", "flat")[i % 3]), T.at(p, [(x + W / 2, y + H_ * .88)], .46, .05, c, 0)] and None)(_c, _i))
ART.cell("menu", 224, 112, ["#33403A", "#2E3A34"], H.edge("#8A6242", .06, .06), [("珈琲", .42, .74, .20, "#F4EEDC", "maru", False, 1.0), ("三百円", 1.42, .74, .13, "#F1D27E", "maru", False, 1.0), ("ナポリタン", .62, .46, .15, "#F4EEDC", "maru", False, 1.0), ("六百円", 1.52, .46, .12, "#F1D27E", "maru", False, 1.0), ("プリン", .44, .19, .15, "#F6C9C0", "maru", False, 1.0), ("四百円", 1.45, .19, .12, "#F1D27E", "maru", False, 1.0)])
ART.cell("kusuri", 224, 112, ["#8A6242", "#825B3C", "#93694A"], lambda p, r, x, y, W, H_: [[T.at(p, [(x + W * (i + .5) / 4, y + H_ * (j + .62) / 2)], .30, .15, "#F1E9D2", 0, da=0.0), T.at(p, [(x + W * (i + .5) / 4, y + H_ * (j + .22) / 2)], .07, .07, "#2E2826", 0, "dab"), T.at(p, [(x + W * i / 4, y + H_ * (j + .5) / 2)], H_ / 2, .022, "#4E3626", pi / 2, da=0.0)] for i in range(4) for j in range(2)]
         + [T.at(p, [(x + W / 2, y + H_ * q)], W, .024, "#4E3626", 0, da=0.0) for q in (.01, .5, .99)] and None,
         [(t, .25 + .5 * (i % 4), .81 - .5 * (i // 4), .105, "#3A2E28", "min", False, 1.0) for i, t in enumerate(("甘草", "桂皮", "人参", "当帰", "陳皮", "葛根", "芍薬", "生姜"))])
NOR = dict(HonA=("#2F4056", "時", "#E9D9A8"), HonB=("#D9A0A6", "美", "#FBF3E6"), HonC=("#6A3A4A", "織", "#EFE3CC"), HonD=("#5E6A5A", "金", "#F1E9D2"), HonE=("#5A3A2C", "喫", "#F1D9A0"), HonF=("#4F6B7E", "写", "#F1ECDC"),
           HonG=("#8E2F24", "酒", "#F6E9C8"), HonI=("#2F7D55", "薬", "#F6F2E4"), HonJ=("#8A6A3E", "靴", "#F6EED8"), HonK=("#6E7F4E", "菓", "#F6F2E0"))
for _n, (_a, _t, _c) in NOR.items():
    ART.cell("n_" + _n, 160, 96, [_a, "#%02X%02X%02X" % tuple(int(255 * v) for v in np.clip(K.srgb(_a) * 1.07, 0, 1))], (lambda c: lambda p, r, x, y, W, H_: [[T.at(p, [(x + W / 2 + .30 * cos(t), y + H_ * .50 + .30 * sin(t))], .15, .030, c, t + pi / 2, da=0.0) for t in np.linspace(0, TAU, 16)], T.at(p, [(x + W / 2, y + .045)], W, .03, c, 0, da=0.0)] and None)(_c), [(_t, .833, .50, .36, _c, "min", False, 1.0)], 10, False)
print("店内图集用到 %d / 1024 行" % ART.pack(), flush=True)

# ============================================================================ 贴图二：地面、墙纸、天花板，四格，一格一米，四边接得上
ROOM = ("terrazzo", "tin", "paper", "vinyl")


def tex_room():
    def one(n, p, r):
        if n == "terrazzo":                                                                                # 水磨石：浅底里一粒粒碎石，铜条分格
            p.strokes(90, (.2, .5), (.1, .25), ["#D9D3C6", "#D3CDBF", "#DEd9CD".upper()], ang=(0, 2), brush="wash", alpha=.8, brk=(.4, .6))
            for m, L, w in ((900, .010, .008), (420, .020, .014), (120, .034, .022)):
                p.strokes(m, (L * .7, L * 1.2), (w * .7, w * 1.2), ["#A89F90", "#C2A98C", "#8E9A90", "#EFEBE0", "#7E766C", "#B98F7A", "#C9C2B2"], ang=(0, 2), brush="dab", brk=(.3, .7), grain=.03)
        elif n == "tin":                                                                                   # 压花铁皮：半米一格的方框和团花
            p.strokes(60, (.3, .6), (.2, .4), ["#DDD8CB", "#D6D1C3"], ang=(0, .4), brush="wash", alpha=.8, brk=(.4, .6))
            c = [(x, y) for x in (.25, .75) for y in (.25, .75)]
            for d, w, hi, lo in ((.235, .016, "#F2EEE2", "#A8A294"), (.185, .010, "#EFEBDE", "#B3AD9F")):
                for x, y in c:
                    for t, (dx, dy) in enumerate(((0, -d), (d, 0), (0, d), (-d, 0))):
                        T.at(p, [(x + dx, y + dy)], 2 * d, w, hi if t in (2, 3) else lo, 0 if t % 2 == 0 else pi / 2, da=0.0, flip=False)
            for x, y in c:
                for k in range(8):
                    t = k * TAU / 8
                    T.at(p, [(x + .085 * cos(t), y + .085 * sin(t))], .11, .045, "#EAE5D8", t, "leaf"), T.at(p, [(x + .085 * cos(t) + .006, y + .085 * sin(t) - .010)], .09, .012, "#ABA596", t, "leaf")
                T.at(p, [(x, y)], .06, .06, "#F4F0E6", 0, "dab"), T.at(p, [(x + .006, y - .012)], .045, .018, "#A8A294", 0, "leaf")
        elif n == "paper":                                                                                 # 墙纸：竖着排的卷草团花，浅浅的
            p.strokes(140, (.3, .8), (.05, .12), ["#D8D4CA", "#D2CEC3", "#DDD9CF"], ang=(pi / 2, .02), brush="dry", brk=(.4, .6), grain=.05)
            for i in range(4):
                for j in range(4):
                    x, y = (i + .5) * .25, (j + .5 * (i % 2) + .25) * .25 % 1
                    for k in range(6):
                        t = pi / 2 + (k - 2.5) * .42
                        T.at(p, [(x + .052 * cos(t), y + .052 * sin(t))], .070, .024, "#BDB6A6", t, "leaf", da=.02)
                    T.at(p, [(x, y - .045)], .080, .010, "#B3AB9A", pi / 2, "leaf"), T.at(p, [(x, y + .012)], .026, .026, "#EDE8DC", 0, "dab")
                    for s in SIDES:
                        T.at(p, [(x + s * .042, y - .052)], .070, .014, "#C2BBAB", pi / 2 - s * .8, "leaf")
        else:                                                                                              # 塑胶地砖：一块块三分之一米，云纹拖着走
            for i in range(3):
                for j in range(3):
                    x, y, t = (i + .5) / 3, (j + .5) / 3, (i + j) % 2 * pi / 2
                    T.fill(p, x - 1 / 6, y - 1 / 6, x + 1 / 6, y + 1 / 6, ["#D9D5CC", "#D4D0C6", "#DEDAD1"], 5, bool((i + j) % 2), over=1.0)
                    for _ in range(26):
                        T.at(p, [(x + r.uniform(-.13, .13), y + r.uniform(-.13, .13))], r.uniform(.03, .09), .008, ["#C2BDB1", "#EBE8DF", "#CBC6BB"][_ % 3], t + r.normal(0, .15), "leaf")
            for k in range(4):
                T.at(p, [(.5, k / 3)], 1.0, .008, "#A39D90", 0, da=0.0), T.at(p, [(k / 3, .5)], 1.0, .008, "#A39D90", pi / 2, da=0.0)

    def paint():
        pages = [np.ones((1024, 1024, 4), np.float32) for _ in range(2)]
        for i, n in enumerate(ROOM):
            x, y = (i % 2) * 512, (i // 2) * 512
            for pg, a in zip(pages, R.painted("M16_R_" + n, 496, 1.0, "#D6D1C6", True, 1700 + i, lambda p: one(n, p, np.random.default_rng(70 + i)))):
                pg[y:y + 512, x:x + 512] = np.pad(a, ((8, 8), (8, 8), (0, 0)), mode="wrap")
        return R.store(H.PRE + "Room", pages)
    return K.tex(H.PRE + "Room", paint)


def ruv(name, st):
    i = ROOM.index(name)
    return (np.asarray(st, float) * 496 + [(i % 2) * 512 + 8, (i // 2) * 512 + 8]) / 1024


class Mats(H.Mats):
    def __init__(self):
        super().__init__()
        room, art, one = tex_room(), ART.tex(), np.ones(3)
        for k, tx_, web in (("room", room, {}), ("art", art, dict(side="double"))):
            self.put(k, K.mat_paint("MAT_M16_In_" + k.capitalize(), *tx_, 1.0), K.mean_hex(tx_[0]) if k == "room" else one, web)
        old = bpy.data.materials.get("MAT_M7_Room_Skin")
        if old:
            bpy.data.materials.remove(old)
        self.put("skin", R.mat_skin(), one)


T.LIT = T.LIT + ("art",)


# ============================================================================ 店堂：地、墙、顶
class Asm(Q.Asm):
    """刷了漆的木头（白、蓝、绿）不露木筋，换成漆面那张。"""

    def put(self, p, mat="paint", col="#FFFFFF", j=0.02, **k):
        if mat == "wood":
            r, g, b = K.srgb(col) if isinstance(col, str) else col[:3]
            if min(r, g, b) > .78 or max(g, b) > r + .02:
                mat = "paint"
        return super().put(p, mat, col, j, **k)


class Shop:
    """一间店堂。墙的局部坐标：x 沿墙、z 向上、−y 朝屋里。"""

    def __init__(self, name, out, seed, back=None, bw=1.1):
        self.name, self.o, self.a = name, out, Asm("SET_" + name, seed)
        self.x0, self.x1, self.y0 = out.x0 + IN, out.x1 - IN, out.y0 + IN
        self.deep = out.dep > 7
        self.y1 = (1.0 - .05) if self.deep else out.y1 - IN
        self.W, self.L, self.back, self.bw = self.x1 - self.x0, self.y1 - self.y0, back, bw
        self.door = next(q for q in out.open if q[0] == "lattice")[1]
        self.cols, self.seats, self.lamps, self.staff, self.puts = [], [], [], None, []
        self.side = dict(B=((self.x0, self.y1, 0), 0.0, self.W), F=((self.x1, self.y0, 0), pi, self.W), L=((self.x0, self.y0, 0), pi / 2, self.L), R=((self.x1, self.y1, 0), -pi / 2, self.L))
        self.holes = {k: self.cut(k) for k in "BFLR"}

    def cut(self, k):
        """这面墙上的洞 [(x, z, 宽, 高, 类别)]，和 indoor.js 按 rooms.json 挖的一致。"""
        out = []
        for t, x, y, a, w, z, h in self.o.open:
            s = "F" if a < -1 else "B" if 1 < a < 2 else "R" if abs(a) < .5 else "L"
            if s != k or k == "B" and self.deep:
                continue
            c = x if s in "FB" else y
            if t == "lattice":
                e0, e1, z0, z1 = c - w / 2, c + w / 2, FL, z + h
            elif t == "win":
                lo, hi = (self.x0, self.x1) if s in "FB" else (self.y0, self.y1)
                e0, e1, z0, z1 = max(lo + .07, c - w / 2 + .05), min(hi - .07, c + w / 2 - .05), max(z, FL + .05), min(z + h - .05, TOP - .08)
            else:
                continue
            u = {"F": self.x1 - e1, "B": e0 - self.x0, "L": e0 - self.y0, "R": self.y1 - e1}[s]
            out.append((u, z0, e1 - e0, z1 - z0, t))
        if k == "B" and self.back is not None:
            out.append((self.back - self.bw / 2 - self.x0, FL, self.bw, 2.0, "way"))
        return out

    def at(self, k):
        t, yaw, _ = self.side[k]
        return self.a.at(t, yaw)

    # —— 面 ——
    def floor(self, kind, cols=("#FFFFFF",), size=1.0, border=None):
        a, x0, x1, y0, y1 = self.a, self.x0 - .05, self.x1 + .05, self.y0 - .05, self.y1 + .05
        if kind == "check":                                                                                # 两色拼的地砖：一块一片，深浅各抖一点
            n, m = max(1, round((x1 - x0) / size)), max(1, round((y1 - y0) / size))
            xs, ys = np.linspace(x0, x1, n + 1), np.linspace(y0, y1, m + 1)
            for q in range(2):
                V, F, uv = [], [], []
                for i in range(n):
                    for j in range(m):
                        if (i + j) % 2 == q:
                            b, u, v = len(V), i % 3 / 3 + .006, j % 3 / 3 + .006
                            V += [(xs[i], ys[j], FL), (xs[i + 1], ys[j], FL), (xs[i + 1], ys[j + 1], FL), (xs[i], ys[j + 1], FL)]
                            F.append((b, b + 1, b + 2, b + 3))
                            uv += [(u, v), (u + .32, v), (u + .32, v + .32), (u, v + .32)]
                a.put(K.Piece(V, F, None, ruv("vinyl", uv)), "room", cols[q], 0, k=np.repeat(a.rng.normal(1, .035, len(F)), 4), occ=.8)
            return
        n, m = int(math.ceil((x1 - x0) / 1.0)), int(math.ceil((y1 - y0) / 1.0))
        xs, ys = np.minimum(x0 + np.arange(n + 1), x1), np.minimum(y0 + np.arange(m + 1), y1)
        V = [(x, y, FL) for y in ys for x in xs]
        F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        if kind == "terrazzo":
            V, F, uv = [], [], []
            for i in range(n):
                for j in range(m):
                    b = len(V)
                    V += [(xs[i], ys[j], FL), (xs[i + 1], ys[j], FL), (xs[i + 1], ys[j + 1], FL), (xs[i], ys[j + 1], FL)]
                    F.append((b, b + 1, b + 2, b + 3))
                    uv += [(0, 0), (xs[i + 1] - xs[i], 0), (xs[i + 1] - xs[i], ys[j + 1] - ys[j]), (0, ys[j + 1] - ys[j])]
            a.put(K.Piece(V, F, None, ruv("terrazzo", uv)), "room", cols[0], 0, occ=.8)
            for x in xs[1:-1]:                                                                             # 分格的铜条
                a.b(x - .004, x + .004, y0, y1, FL, FL + .002, BRASS, "metal", "bfklr", 0)
            for y in ys[1:-1]:
                a.b(x0, x1, y - .004, y + .004, FL, FL + .002, BRASS, "metal", "bfklr", 0)
        else:
            a.put(K.Piece(V, F, None, R.suv(kind, [(V[i][0] - x0, V[i][1] - y0) for f in F for i in f])), "skin", cols[0], 0, occ=.8)

    def ceil(self, kind, col="#E9E4D6", beam=DARK):
        a, x0, x1, y0, y1 = self.a, self.x0 - .05, self.x1 + .05, self.y0 - .05, self.y1 + .05
        n, m = int(math.ceil(x1 - x0)), int(math.ceil(y1 - y0))
        xs, ys = np.minimum(x0 + np.arange(n + 1), x1), np.minimum(y0 + np.arange(m + 1), y1)
        V, F, uv = [], [], []
        for i in range(n):
            for j in range(m):
                b = len(V)
                V += [(xs[i], ys[j + 1], TOP), (xs[i + 1], ys[j + 1], TOP), (xs[i + 1], ys[j], TOP), (xs[i], ys[j], TOP)]
                F.append((b, b + 1, b + 2, b + 3))
                w, h = xs[i + 1] - xs[i], ys[j + 1] - ys[j]
                uv += [(0, h), (w, h), (w, 0), (0, 0)] if kind == "tin" else [(xs[i] - x0, ys[j + 1] - y0), (xs[i + 1] - x0, ys[j + 1] - y0), (xs[i + 1] - x0, ys[j] - y0), (xs[i] - x0, ys[j] - y0)]
        if kind == "tin":
            a.put(K.Piece(V, F, None, ruv("tin", uv)), "room", col, 0, occ=.5)
        else:
            a.put(K.Piece(V, F, None, R.suv("CeilWood" if kind in ("board", "lattice") else "CeilWhite", uv)), "skin", col, 0, occ=.5)
        if kind == "lattice":                                                                              # 格天井
            for x in np.linspace(x0, x1, max(3, round((x1 - x0) / .75)) + 1)[1:-1]:
                a.b(x - .028, x + .028, y0, y1, TOP - .06, TOP, beam, "wood", "tfk")
            for y in np.linspace(y0, y1, max(3, round((y1 - y0) / .75)) + 1)[1:-1]:
                a.b(x0, x1, y - .028, y + .028, TOP - .052, TOP, beam, "wood", "tlr")
        elif kind in ("beam", "board"):
            for y in np.linspace(y0, y1, max(2, round((y1 - y0) / 1.25)) + 1)[1:-1]:
                a.b(x0, x1, y - .06, y + .06, TOP - .14, TOP, beam, "wood", "tlr")
        for k in "BFLR":                                                                                   # 天花线
            with self.at(k):
                L = self.side[k][2]
                a.b(0, L, -.05, 0, TOP - .07, TOP, beam if kind != "tin" else col, "wood" if kind != "tin" else "paint", "tklr", 0)

    def wall(self, k, paint=None, paper=None, skin=None, dado=None, dadoc=WAL, h=1.0, trim=None, tile=None):
        """一面墙：上半 paint 抹灰 / paper 墙纸 / skin 面材，下半护墙板 dado：board 立板、panel 框板、tile 瓷砖。"""
        a, L, hs = self.a, self.side[k][2], [q[:4] for q in self.holes[k]]
        lo = h if dado else FL
        with self.at(k):
            cells = [(u0, u1, z0, z1) for u, v, p, q in Q.rects(0, L, lo, TOP, hs) for u0, u1 in zip(*(lambda s: (s[:-1], s[1:]))(T.cuts(u, v, 1.0))) for z0, z1 in zip(*(lambda s: (s[:-1], s[1:]))(T.cuts(p, q, 1.0)))]
            V, F, uv = [], [], []
            for u0, u1, z0, z1 in cells:
                b = len(V)
                V += [(u0, 0, z0), (u1, 0, z0), (u1, 0, z1), (u0, 0, z1)]
                F.append((b, b + 1, b + 2, b + 3))
                uv += [(0, 0), (u1 - u0, 0), (u1 - u0, z1 - z0), (0, z1 - z0)] if paper or tile else [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
            if paper:
                a.put(K.Piece(V, F, None, ruv("paper", np.clip(uv, 0, 1))), "room", paper, 0, occ=.7)
            elif tile:
                p = K.Piece(V, F)
                p.uv = np.array([(V[i][0], V[i][2]) for f in F for i in f])
                a.put(p, "mosaic", tile, 0, occ=.7)
            elif skin:
                a.put(K.Piece(V, F, None, R.suv(skin, uv)), "skin", paint or "#FFFFFF", 0, occ=.7)
            else:
                a.put(K.Piece(V, F).box_uv(a.rng), "wall", paint or "#E6DFCE", 0, occ=.7)
            if dado:
                for u, v, p, q in Q.rects(0, L, FL, h, hs):
                    if dado == "tile":
                        n = max(1, round((v - u) / 1.2))
                        pc = K.Piece([(lerp(u, v, i / n), -.006, z) for z in (p, q) for i in range(n + 1)], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
                        pc.uv = np.array([(pc.V[i][0], pc.V[i][2]) for f in pc.F for i in f])
                        a.put(pc, "mosaic", dadoc, 0, occ=.6)
                        continue
                    n = max(1, round((v - u) / (.16 if dado == "board" else .55)))
                    for i in range(n):
                        e0, e1, d = lerp(u, v, i / n), lerp(u, v, (i + 1) / n), .012
                        c = hexk(dadoc, a.rng.normal(1, .07))
                        pc = T.quad((e0, -d, p), (e1, -d, p), (e1, -d, q), (e0, -d, q), [(p, e0 * 2 + i), (p, e1 * 2 + i), (q, e1 * 2 + i), (q, e0 * 2 + i)])
                        a.put(pc, "wood", c, 0, occ=.6)
                        if dado == "board":
                            a.put(T.quad((e1 - .004, -d - .001, p), (e1 + .004, -d - .001, p), (e1 + .004, -d - .001, q), (e1 - .004, -d - .001, q)), "wood", hexk(dadoc, .5), 0, occ=.3)
                        elif e1 - e0 > .3:
                            a.slab(e0 + .07, e1 - .07, -.030, -.010, p + .16, q - .10, hexk(dadoc, 1.06), "wood", .012, .03)
                    if q >= h - .01:
                        a.b(u, v, -.045, 0, h - .015, h + .035, hexk(trim or dadoc, .9), "wood", "klr", 0, .5)
                    if p <= FL + .01:
                        a.b(u, v, -.028, 0, FL, FL + .10, hexk(trim or dadoc, .72), "wood", "kblr", 0)
            elif not tile:
                for u, v, p, q in Q.rects(0, L, FL, FL + .10, hs):
                    a.b(u, v, -.02, 0, FL, FL + .10, trim or DARK, "wood", "kblr", 0)
            for x, z, w, hh, t in self.holes[k]:                                                           # 窗洞、门洞的木套
                c = trim or dadoc
                if t == "win":
                    dep = .15
                    P = [(x, 0, z), (x + w, 0, z), (x + w, 0, z + hh), (x, 0, z + hh), (x, dep, z), (x + w, dep, z), (x + w, dep, z + hh), (x, dep, z + hh)]
                    a.put(K.Piece(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]).box_uv(), "wood", hexk(c, 1.1), 0, occ=.4)
                    for q in np.linspace(x, x + w, max(2, round(w / .75)) + 1)[1:-1]:
                        a.b(q - .016, q + .016, .10, .13, z, z + hh, c, "wood", "ktb", 0)
                    if hh > 1.2:
                        a.b(x, x + w, .10, .13, z + hh * .74 - .016, z + hh * .74 + .016, c, "wood", "klr", 0)
                for q in ((x - .06, x, z, z + hh), (x + w, x + w + .06, z, z + hh), (x - .06, x + w + .06, z + hh, z + hh + .07)) + (((x - .09, x + w + .09, z - .05, z),) if t == "win" else ()):
                    a.b(q[0], q[1], -.03 if q[3] - q[2] > .1 or t != "win" else -.10, 0, q[2], q[3], c, "wood", "k", 0, .4)

    def ledge(self, fn, col=WAL, d=.34, sides=(0, 1)):
        """橱窗底下朝屋里的一溜矮台，太阳进来先落在台上的东西上。fn(a, x0, x1, z) 摆货，局部 −y 朝屋里。"""
        a = self.a
        for i, (x, z, w, h, t) in enumerate(q for q in self.holes["F"] if q[4] == "win" and q[2] > .8):
            if i not in sides:
                continue
            with self.at("F"):
                a.b(x - .05, x + w + .05, -d, 0, FL, z - .03, col, "wood", "kb", .03)
                n = max(1, round(w / .6))
                for k in range(n):
                    a.slab(lerp(x, x + w, k / n) + .03, lerp(x, x + w, (k + 1) / n) - .03, -d - .014, -d, FL + .06, z - .08, hexk(col, 1.1), "wood", .012)
                a.B(x - .08, x + w + .08, -d - .03, -.001, z - .035, z + .012, hexk(col, 1.15), "wood", .010)
                fn(a, x + .06, x + w - .06, z + .012)
            self.solid(self.x1 - x - w - .05, self.x1 - x + .05, self.y0, self.y0 + d, z)

    # —— 登记 ——
    def solid(self, x0, x1, y0, y1, z1, z0=0.0):
        self.cols.append((x0, x1, y0, y1, FL + z0, FL + z1))

    def lamp(self, x, y, z, reach=5.0):
        self.lamps.append((x, y, z, reach))

    def seat(self, x, y, h, yaw):
        self.seats.append((x, y, FL + h, yaw))

    def put(self, name, x, y, turn=0, z=0.0):
        self.puts.append([name, round(x, 2), round(y, 2), turn, round(z, 2)])

    def noren(self, n=2):
        """通里屋的门帘：单独一件，原点在挂杆正中。"""
        if self.back is None:
            return
        b, w = Q.Asm("NOREN_" + self.name, 77), self.bw * .94 / n
        x0 = -self.bw * .47
        for i in range(n):
            f = i * 2.1
            p = K.sheet(lambda s, t: np.stack([x0 + (i + s) * w + (.006 if s is None else 0), .012 * np.sin(s * 9 + f) * (1.3 - t) + .016 * np.sin(s * 4 + f) * (1 - t), -.02 - .66 * (1 - t)], 1), 5, 7, 1, 1)
            p.V[:, 0] = x0 + i * w + .008 + (p.V[:, 0] - x0 - i * w) * (w - .016) / w
            p.uv = ART.uv("n_" + self.name, np.stack([(i + p.uv[:, 0]) / n, p.uv[:, 1]], 1))
            b.put(p, "art", "#FFFFFF", 0, smooth=True)
        b.tube([(-self.bw / 2, 0, 0), (self.bw / 2, 0, 0)], .013, "#B99C6E", "wood", 6)
        for i in range(n * 3):
            u = x0 + (i + .5) * w / 3
            b.b(u - .018, u + .018, -.016, .016, -.03, .018, "#E9E1CC", "cloth", "tb", 0)
        return b


# ============================================================================ 家具和货：面数省着用，靠轮廓、颜色和小件的疏密撑场面
def art(a, key, x0, x1, z0, z1, y=-.012, rect=(0, 0, 1, 1), **k):
    """店内图集里的一格贴在竖直面上，朝 −Y。"""
    u0, v0, u1, v1 = rect
    a.put(T.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), ART.uv(key, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])), "art", "#FFFFFF", 0, occ=.3, **k)


def framed(a, key, x0, x1, z0, z1, col=DARK, w=.025, page="art", mat=0.0):
    """挂墙的画框、告示。y=0 是墙。"""
    if mat:
        a.b(x0, x1, -.012, 0, z0, z1, "#F1ECDC", "paint", "k", 0)
    f = art if page == "art" else (lambda a, c, *p, **k: a.front(c, *p[:5], mat="lit", occ=.3))
    f(a, key, x0 + w + mat, x1 - w - mat, z0 + w + mat, z1 - w - mat, -.014)
    for q in ((x0, x1, z0, z0 + w), (x0, x1, z1 - w, z1), (x0, x0 + w, z0 + w, z1 - w), (x1 - w, x1, z0 + w, z1 - w)):
        a.b(q[0], q[1], -.028, 0, q[2], q[3], col, "wood", "k", 0, .5)


def clock(a, x, z, r, ring="#6B4C36", y=0.0, box=None, h=0.0):
    """挂钟：圆框钟面；box 给颜色时下面带一截钟摆箱。"""
    n = 12
    t = np.arange(n) * TAU / n + .1
    P = K.Piece(np.stack([x + r * np.cos(t), np.full(n, y - .046), z + r * np.sin(t)], 1), [tuple(range(n))], None, H.SIGN.uv("dial", np.stack([.5 + .5 * np.cos(t), .5 + .5 * np.sin(t)], 1)))
    a.put(P, "hsign", "#FFFFFF", 0, occ=.2)
    a.put(K.lathe([(r * 1.16, 0), (r * 1.16, .036), (r * 1.02, .058), (r * .97, .044)], n).turn(pi / 2, 0, 0).move(x, y, z), "wood", ring, .03, smooth=True)
    if box:
        w, z1 = r * .92, z - r * .95
        a.b(x - w, x + w, y - .05, y, z1 - h, z1 + .06, box, "wood", "k", .03, .5)
        a.b(x - w + .025, x + w - .025, y - .053, y - .049, z1 - h + .03, z1 - .02, "#2E3A36", "paint", "k", 0)
        a.put(K.lathe([(.001, -.006), (.028, -.004), (.028, .004), (.001, .006)], 8).turn(pi / 2, 0, 0).move(x + .012, y - .058, z1 - h * .62), "metal", BRASS, 0, smooth=True)
        a.b(x + .004, x + .010, y - .056, y - .054, z1 - h * .60, z1 - .02, BRASS, "metal", "k", 0)
        a.put(K.Piece([(x - w, y - .05, z1 - h), (x + w, y - .05, z1 - h), (x, y - .05, z1 - h - w * .7), (x - w, y, z1 - h), (x + w, y, z1 - h), (x, y, z1 - h - w * .7)], [(0, 2, 1), (0, 3, 5, 2), (2, 5, 4, 1)]).box_uv(), "wood", box, 0)


def tallclock(a, x, y, yaw=0.0, col="#5A3A28", h=2.05):
    """落地钟：箱脚、长身玻璃门、钟头的弧顶。"""
    with a.at((x, y, FL), yaw):
        a.B(-.24, .24, -.15, .14, 0, .30, col, "wood", .012), a.B(-.27, .27, -.17, .15, 0, .07, hexk(col, .85), "wood", .012)
        a.b(-.17, .17, -.11, .13, .30, h - .52, col, "wood", "tb", .03, .5)
        a.b(-.11, .11, -.114, -.11, .42, h - .62, "#2A3633", "paint", "k", 0)
        for q in (-.05, .05):
            a.b(q - .018, q + .018, -.122, -.112, .95, 1.22, BRASS, "metal", "k", 0)
        a.put(K.lathe([(.001, -.006), (.055, -.004), (.055, .004), (.001, .006)], 10).turn(pi / 2, 0, 0).move(.0, -.120, .72), "metal", BRASS, 0, smooth=True)
        a.B(-.25, .25, -.16, .14, h - .52, h - .04, col, "wood", .014)
        clock(a, 0, h - .28, .17, BRASS, -.155)
        t = np.linspace(0, pi, 7)
        V = [(.25 * cos(q), yy, h - .04 + .13 * sin(q)) for yy in (-.16, .14) for q in t]
        a.put(K.Piece(V, [tuple(range(6, -1, -1)), tuple(range(7, 14))] + [(i, i + 1, 8 + i, 7 + i) for i in range(6)]).box_uv(), "wood", hexk(col, 1.1), 0)


def case(s, x0, x1, y0, y1, h=.94, wood=WAL, lit=True, base=.36, front="y0", glass=True):
    """玻璃柜台：木脚座、细木框、中间一层搁板，台面铺着绒布。玻璃只画几道反光。"""
    a = s.a
    a.b(x0, x1, y0, y1, FL, FL + base, wood, "wood", "b", .03, .5)
    n = max(1, round((x1 - x0) / .55))
    if front == "y0":
        for i in range(n):
            a.slab(lerp(x0, x1, i / n) + .04, lerp(x0, x1, (i + 1) / n) - .04, y0 - .014, y0, FL + .06, FL + base - .05, hexk(wood, 1.12), "wood", .008)
    a.b(x0 + .02, x1 - .02, y0 + .02, y1 - .02, FL + base, FL + base + .006, "#7A2E3A" if lit else "#E6DFCB", "cloth", "bklrf", 0)
    zm = FL + base + (h - base) * .52
    a.b(x0 + .03, x1 - .03, y0 + .10, y1 - .03, zm - .008, zm, "#C9D6D2", "paint", "", 0)
    for x in (x0, x1 - .035):
        for y in (y0, y1 - .035):
            a.b(x, x + .035, y, y + .035, FL + base, FL + h - .035, wood, "wood", "tb", .02, .4)
    for q in ((x0, x1, y0, y0 + .04), (x0, x1, y1 - .04, y1), (x0, x0 + .04, y0 + .04, y1 - .04), (x1 - .04, x1, y0 + .04, y1 - .04)):
        a.b(*q, FL + h - .035, FL + h, wood, "wood", "", .02, .5)
    a.b(x0 + .04, x1 - .04, lerp(y0, y1, .42), y1 - .04, FL + h - .030, FL + h - .002, hexk(wood, 1.15), "wood", "", .02)
    if glass:
        for i in range(max(2, int((x1 - x0) / .6))):
            u = lerp(x0 + .2, x1 - .3, (i + .3) / max(2, int((x1 - x0) / .6)))
            a.put(T.quad((u, y0 - .001, FL + base + .08), (u + .007, y0 - .001, FL + base + .08), (u + .207, y0 - .001, FL + h - .07), (u + .195, y0 - .001, FL + h - .07)), "paint", "#C9DADA", 0, occ=.1)
    s.solid(x0, x1, y0, y1, h)
    return FL + base + .006, zm, FL + h


def counter(s, x0, x1, y0, y1, h=.92, col=OAK, top=None, panel="board", face=("y0",)):
    """木柜台：正面立板或框板，厚台面。face 哪几面做面板。"""
    a = s.a
    a.b(x0 + .03, x1 - .03, y0 + .03, y1 - .03, FL, FL + h - .05, hexk(col, .9), "wood", "tb", .02)
    for f in face:
        L = x1 - x0 if f[0] == "y" else y1 - y0
        o, yaw = {"y0": ((x0, y0 + .03, 0), 0), "y1": ((x1, y1 - .03, 0), pi), "x0": ((x0 + .03, y1, 0), -pi / 2), "x1": ((x1 - .03, y0, 0), pi / 2)}[f]
        with a.at(o, yaw):
            n = max(1, round(L / (.14 if panel == "board" else .55)))
            for i in range(n):
                a.slab(lerp(.02, L - .02, i / n) + .004, lerp(.02, L - .02, (i + 1) / n) - .004, -.022, 0, FL + .06, FL + h - .06, hexk(col, a.rng.normal(1.04, .06)), "wood", .006 if panel == "board" else .016)
            a.b(0, L, -.03, 0, FL, FL + .07, hexk(col, .65), "wood", "kb", 0)
    a.B(x0 - .03, x1 + .03, y0 - .03, y1 + .03, FL + h - .05, FL + h, top or hexk(col, 1.12), "wood", .012)
    s.solid(x0, x1, y0, y1, h)
    return FL + h


def shelf(a, x0, x1, zs, d=.32, col=WAL, back="#B9A27E", top=None, z0=FL, doors=0.0, bays=1):
    """靠墙货架：背板、侧板、几层搁板；doors > 0 时下半截是柜门。zs 是每层搁板面离地。墙在 y=0。"""
    zt = top or zs[-1] + .42
    a.put(T.quad((x0, -.012, z0), (x1, -.012, z0), (x1, -.012, zt), (x0, -.012, zt)).box_uv(), "wood", back, 0, occ=.6)
    for i in range(bays + 1):
        x = lerp(x0, x1 - .03, i / bays)
        a.b(x, x + .03, -d, 0, z0, zt, col, "wood", "kb", .03, .4)
    for z in zs:
        a.b(x0 + .02, x1 - .02, -d + .01, 0, z - .024, z, col, "wood", "klr", .03, .5)
    a.b(x0 - .02, x1 + .02, -d - .03, 0, zt, zt + .045, hexk(col, .92), "wood", "k", .02, .5)
    if doors:
        n = max(2, round((x1 - x0) / .45))
        for i in range(n):
            a.slab(lerp(x0 + .02, x1 - .02, i / n) + .006, lerp(x0 + .02, x1 - .02, (i + 1) / n) - .006, -d - .012, -d + .01, z0 + .05, doors - .03, hexk(col, 1.08), "wood", .014)
            a.b(lerp(x0, x1, (i + (.86 if i % 2 == 0 else .14)) / n) - .012, lerp(x0, x1, (i + (.86 if i % 2 == 0 else .14)) / n) + .012, -d - .028, -d - .012, doors * .62, doors * .62 + .025, BRASS, "metal", "k", 0)


PAL = ("#C9583F", "#E3B24C", "#5C8F86", "#F1EADA", "#7E9C5A", "#54788C", "#D98C5F", "#8C5A7A")


def boxes(a, x0, x1, y, z, h=(.12, .22), w=(.08, .16), d=.12, pal=PAL, gap=.10, label=True):
    """一排盒子：高矮不齐，偶尔空一格。"""
    r, x = a.rng, x0
    while x < x1 - .05:
        ww = min(r.uniform(*w), x1 - x)
        if r.random() > gap and ww > .05:
            hh, c = r.uniform(*h), pal[int(r.integers(len(pal)))]
            yy = y + r.uniform(-.015, .015)
            a.b(x + .004, x + ww - .004, yy - d / 2, yy + d / 2, z, z + hh, c, "paint", "kb", .03, .3)
            if label:
                a.put(T.quad((x + ww * .18, yy - d / 2 - .0015, z + hh * .30), (x + ww * .82, yy - d / 2 - .0015, z + hh * .30), (x + ww * .82, yy - d / 2 - .0015, z + hh * .74), (x + ww * .18, yy - d / 2 - .0015, z + hh * .74)), "paint", "#F6EFDD", 0, occ=.2)
        x += ww


def bottles(a, x0, x1, y, z, step=.095, h=.27, r=.036, pal=("#6B4A2E", "#3F6B4A", "#C9D6D2", "#2F5A6E"), label="#F6EFDD", cap="#D9B45C", n=5):
    rr = a.rng
    m = int((x1 - x0) / step)
    for i in range(m):
        if rr.random() < .06:
            continue
        x, c, k = x0 + (i + .5) * step + rr.normal(0, .004), pal[(i * 5 // 3) % len(pal)], rr.uniform(.92, 1.06)
        a.put(K.lathe([(r, 0), (r, h * .60 * k), (r * .36, h * .82 * k)], n).move(x, y, z), "paint", c, .03, smooth=True)
        a.put(T.quad((x - r * .72, y - r - .001, z + h * .16), (x + r * .72, y - r - .001, z + h * .16), (x + r * .72, y - r - .001, z + h * .46), (x - r * .72, y - r - .001, z + h * .46)), "paint", label if i % 3 else "#C9583F", 0, occ=.2)
        a.b(x - r * .38, x + r * .38, y - r * .38, y + r * .38, z + h * .80 * k, z + h * k, cap if i % 2 == 0 else hexk(c, .8), "metal", "bklr", 0)


def jars(a, x0, x1, y, z, step=.17, r=.062, h=.17, fill=("#D98C5F", "#7E9C5A", "#E9DDB8", "#8C5A3C", "#C9583F")):
    """玻璃罐：罐身直接画里头装的东西的颜色，上面白瓷盖。"""
    for i in range(int((x1 - x0) / step)):
        x = x0 + (i + .5) * step
        a.put(K.lathe([(r, 0), (r, h * .62)], 7).move(x, y, z), "paint", fill[i % len(fill)], .05, smooth=True), a.put(K.lathe([(r, h * .62), (r, h * .86), (r * .8, h * .94)], 7).move(x, y, z), "paint", "#C9D6D2", 0, smooth=True)
        a.put(K.lathe([(r * .86, h * .92), (r * .86, h), (r * .2, h * 1.06)], 7).move(x, y, z), "paint", "#F1ECDC", 0, smooth=True), a.b(x - .014, x + .014, y - .014, y + .014, z + h * 1.05, z + h * 1.18, "#F1ECDC", "paint", "b", 0)


def desk(a, x0, x1, y0, y1, h, col=OAK, leg=.05):
    """四腿桌。"""
    a.B(x0, x1, y0, y1, FL + h - .035, FL + h, hexk(col, 1.1), "wood", .010)
    a.b(x0 + .05, x1 - .05, y0 + .05, y1 - .05, FL + h - .11, FL + h - .035, col, "wood", "tb", .02)
    for x in (x0 + .04, x1 - .04 - leg):
        for y in (y0 + .04, y1 - .04 - leg):
            a.b(x, x + leg, y, y + leg, FL, FL + h - .035, col, "wood", "tb", .03, .4)


def stool(s, x, y, yaw=0.0, h=.46, seat="#B5523C", metal=False, r=.17):
    """圆凳。yaw 是坐着的人脸朝的方向。"""
    a = s.a
    if metal:
        a.put(K.lathe([(.18, 0), (.18, .015), (.03, .03), (.026, h - .06)], 9).move(x, y, FL), "metal", STEEL, 0, smooth=True)
    else:
        for i in range(4):
            t = pi / 4 + i * pi / 2
            a.bar((x + r * cos(t), y + r * sin(t), FL), (x + r * .62 * cos(t), y + r * .62 * sin(t), FL + h - .04), .028, .028, OAK, "wood")
    a.put(K.lathe([(r * .8, h - .06), (r, h - .05), (r, h - .01), (r * .8, h), (.001, h)], 11).move(x, y, FL), "cloth" if metal else "wood", seat, 0, smooth=True)
    s.seat(x, y, h, yaw), s.solid(x - .15, x + .15, y - .15, y + .15, h)


def pendant(s, x, y, kind="globe", drop=.62, col="#5E7F74", reach=5.5):
    """吊灯：globe 奶白圆球、enamel 搪瓷罩、stained 彩色玻璃罩、milk 花边碗。"""
    a, z = s.a, TOP - drop
    a.tube([(x, y, TOP), (x, y, z + .06)], .006, IRON, "paint", 3, False)
    a.put(K.lathe([(.05, -.025), (.045, 0)], 8).move(x, y, TOP), "metal", BRASS, 0, smooth=True)
    if kind == "globe":
        a.put(K.lathe([(.05, .05), (.055, .075), (.02, .10)], 8).move(x, y, z), "metal", BRASS, 0, smooth=True)
        a.put(Q.litball(.13, .12, 11, 6).move(x, y, z - .05), "lit", "#FFF1CF", 0, smooth=True)
    elif kind == "enamel":
        a.put(K.lathe([(.19, -.10), (.13, -.02), (.035, .035), (.03, .07)], 13).move(x, y, z), "metal", col, 0, smooth=True)
        a.put(K.lathe([(.032, .03), (.125, -.025), (.185, -.10)], 13).move(x, y, z), "paint", "#F3EFE2", 0, smooth=True)
        a.put(Q.litball(.042, .05, 8, 5).move(x, y, z - .06), "lit", "#FFEFC8", 0, smooth=True)
    else:
        n = 8
        for i in range(n):                                                                                 # 一片片彩色玻璃拼的伞罩
            t0, t1 = i * TAU / n, (i + 1) * TAU / n
            c = ("#D9A441", "#B5432F", "#3F7F7A", "#E9DDB8")[i % 4] if kind == "stained" else "#F6EFDC"
            for (r0, z0), (r1, z1) in zip(((.20, -.12), (.17, -.02)), ((.17, -.02), (.05, .07))):
                p = Q.litpiece(K.Piece([(x + r0 * cos(t0), y + r0 * sin(t0), z + z0), (x + r0 * cos(t1), y + r0 * sin(t1), z + z0), (x + r1 * cos(t1), y + r1 * sin(t1), z + z1), (x + r1 * cos(t0), y + r1 * sin(t0), z + z1)], [(0, 1, 2, 3), (3, 2, 1, 0)]))
                a.put(p, "lit", c, 0, occ=.1)
        a.put(Q.litball(.04, .045, 7, 4).move(x, y, z - .05), "lit", "#FFEFC8", 0, smooth=True)
    s.lamp(x, y, z - .18, reach)


def register(a, x, y, z, yaw=0.0, col="#A83A2C"):
    """老式铜框收银机：斜的键盘、弹起来的数字窗、木抽屉。"""
    with a.at((x, y, z), yaw):
        a.B(-.21, .21, -.20, .20, 0, .13, "#7A4A30", "wood", .010), a.b(-.03, .03, -.212, -.20, .05, .075, BRASS, "metal", "k", 0)
        V = [(-.19, -.17, .13), (.19, -.17, .13), (.19, .18, .13), (-.19, .18, .13), (-.19, -.08, .23), (.19, -.08, .23), (.19, .18, .38), (-.19, .18, .38), (-.19, .02, .38), (.19, .02, .38)]
        a.put(K.Piece(V, [(0, 1, 5, 4), (4, 5, 9, 8), (8, 9, 6, 7), (3, 2, 1, 0), (7, 6, 2, 3), (0, 4, 8, 7, 3), (1, 2, 6, 9, 5)]).box_uv(), "metal", col, .02)
        for i in range(5):
            for j in range(3):
                a.b(-.14 + i * .062, -.11 + i * .062, -.165 + j * .032, -.142 + j * .032, .155 + j * .036, .172 + j * .036, "#F3EEDC", "paint", "b", 0)
        a.B(-.17, .17, .05, .13, .38, .50, BRASS, "metal", .012), a.b(-.14, .14, .046, .05, .40, .48, "#F6F0DC", "paint", "k", 0)
        for i, c in enumerate(("#2E2826", "#A83A2C", "#2E2826")):
            a.b(-.10 + i * .085, -.05 + i * .085, .043, .046, .415, .465, c, "paint", "k", 0)
        a.tube([(.21, .0, .20), (.28, .0, .22), (.28, -.05, .30)], .012, STEEL, "metal", 5)


def abacus(a, x, y, z, yaw=0.0):
    with a.at((x, y, z), yaw):
        for q in ((-.16, .16, -.055, -.045), (-.16, .16, .045, .055), (-.16, .16, .012, .018)):
            a.b(*q, 0, .022, DARK, "wood", "b", 0)
        for i in range(9):
            u = -.14 + i * .035
            a.b(u - .012, u + .012, -.038, -.006, .002, .020, "#8C5A3C", "wood", "b", .06), a.b(u - .012, u + .012, .024, .036, .002, .020, "#8C5A3C", "wood", "b", .06)


def bench(s, x0, x1, y0, y1, h=.43, col=WAL, cush="#8C3A30", yaw=None):
    """长凳；yaw 给了就能坐两个人。"""
    a = s.a
    a.B(x0, x1, y0, y1, FL + h - .09, FL + h - .05, col, "wood", .010)
    a.B(x0 + .015, x1 - .015, y0 + .015, y1 - .015, FL + h - .055, FL + h, cush, "cloth", .02)
    lx = x1 - x0 > y1 - y0
    for t in (.08, .92):
        c = lerp(x0, x1, t) if lx else lerp(y0, y1, t)
        a.b(*((c - .03, c + .03, y0 + .03, y1 - .03) if lx else (x0 + .03, x1 - .03, c - .03, c + .03)), FL, FL + h - .08, col, "wood", "tb", .03)
    if yaw is not None:
        for t in (.28, .72):
            s.seat(lerp(x0, x1, t) if lx else (x0 + x1) / 2, (y0 + y1) / 2 if lx else lerp(y0, y1, t), h, yaw)
    s.solid(x0, x1, y0, y1, h)


def rug(a, x0, x1, y0, y1, col="#8C3A30", edge="#E3D3AC"):
    for d, c, z in ((0, edge, .004), (.05, col, .006), (.13, edge, .0075), (.16, hexk(col, .86), .009)):
        a.b(x0 + d, x1 - d, y0 + d, y1 - d, FL, FL + z, c, "cloth", "bklrf", 0)


def plant(s, x, y, r=.15, tall=.7, col="#8E9A94"):
    Q.pot(s.a, x, y, FL, r, .28, col, tall, 18, shape="blade", saucer=False)
    s.solid(x - r, x + r, y - r, y + r, .6)


def books(a, x0, x1, y, z, h=.22, cell_="books1", s0=0.0, d=.14):
    w = Q.ATLAS[cell_][2] / Q.ATLAS[cell_][3]
    a.front(cell_, x0, x1, z, z + h * .9, y - d, (s0, 0, min(1, s0 + (x1 - x0) / (h * w)), .9), mat="lit", occ=.3)
    a.b(x0, x1, y - d, y, z, z + h * .9 - .003, "#D3C6A8", "paint", "bfk", 0)


def bolt(a, x0, x1, y, z, r, key, axis="x", ends=True):
    """一卷布：图案沿卷身铺，两头看得见纸芯。"""
    n, t = 8, np.linspace(0, TAU, 9)
    V, F, uv = [], [], []
    for i, e in enumerate((x0, x1)):
        V += [(e, y - r * cos(q), z + r * sin(q)) if axis == "x" else (y - r * cos(q), e, z + r * sin(q)) for q in t]
    F = [(i, 9 + i, 10 + i, i + 1) for i in range(n)]
    L = min(1.0, (x1 - x0) / .7)
    uv = [c for i in range(n) for c in ((0, i / n * .8), (L, i / n * .8), (L, (i + 1) / n * .8), (0, (i + 1) / n * .8))]
    P = K.Piece(np.array(V), F)
    f = P.V[list(F[0])]
    if np.cross(f[1] - f[0], f[2] - f[0]) @ (f.mean(0) - P.V.mean(0)) < 0:
        P.F = [q[::-1] for q in F]
        uv = [uv[i * 4 + 3 - k] for i in range(n) for k in range(4)]
    P.uv = ART.uv(key if key[:2] == "k_" else "k_" + key, np.array(uv))
    a.put(P, "art", "#FFFFFF", .04, smooth=True, occ=.4)
    for e in (x0, x1) if ends else ():
        for rr, c in ((r, "#EDE3CC"), (r * .35, "#6A5240")):
            o = .001 if c != "#EDE3CC" else 0
            q = K.Piece([(e + (o if e == x1 else -o), y + rr * cos(k), z + rr * sin(k)) if axis == "x" else (y + rr * cos(k), e + (o if e == x1 else -o), z + rr * sin(k)) for k in np.arange(8) * TAU / 8], [tuple(range(8))])
            g = np.cross(q.V[1] - q.V[0], q.V[2] - q.V[1])
            if g[0 if axis == "x" else 1] * (1 if e == x1 else -1) < 0:
                q.F = [tuple(range(7, -1, -1))]
            a.put(q.box_uv(), "cloth", c, 0, occ=.3)


def kimono(a, x, z, key, w=1.24, h=1.32, y=-.10, lining="#8E2F3A"):
    """挂开来的羽织：身子、两只大袖、领子。双面都看得见。"""
    def pc(P, uv):
        V = np.array([(x + u, y + d, z + v) for u, v, d in P])
        a.put(K.Piece(V, [tuple(range(len(P)))], None, ART.uv(key, np.array(uv))), "art", "#FFFFFF", .02, occ=.4)
    b, s_ = w * .27, w * .5
    for q in SIDES:
        pc([(q * .02, -h, -.01), (q * b, -h, .015), (q * b, 0, 0), (q * .02, .02, -.02)][::q], [(0, 0), (.5, 0), (.5, 1), (0, 1)][::q])
        pc([(q * b, -h * .42, .02), (q * s_, -h * .44, .03), (q * s_, -.02, .0), (q * b, 0, 0)][::q], [(.5, .55), (1, .55), (1, 1), (.5, 1)][::q])
        a.put(K.Piece([(x + q * .015, y - .028, z - h * .8), (x + q * .06, y - .028, z - h * .8), (x + q * .10, y - .02, z + .03), (x + q * .05, y - .02, z + .05)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "cloth", lining, 0, occ=.3)
    a.tube([(x - s_ - .06, y + .01, z + .01), (x + s_ + .06, y + .01, z + .01)], .014, DARK, "wood", 5)


def tatami(s, x0, x1, y0, y1, h=.30, wood=WAL):
    """小上がり：木框高台铺榻榻米，边上坐得下。"""
    a = s.a
    a.B(x0, x1, y0, y1, FL, FL + h - .02, wood, "wood", .012)
    n = max(1, round((x1 - x0) / .9))
    for i in range(n):
        u, v = lerp(x0 + .06, x1 - .06, i / n), lerp(x0 + .06, x1 - .06, (i + 1) / n)
        P = [(u, y0 + .06, FL + h), (v, y0 + .06, FL + h), (v, y1 - .06, FL + h), (u, y1 - .06, FL + h)]
        a.put(T.quad(*P, R.suv("Tatami", [(0, 0), (1, 0), (1, y1 - y0), (0, y1 - y0)])), "skin", "#FFFFFF", 0, occ=.3)
    s.solid(x0, x1, y0, y1, h)
    return FL + h


def chairb(s, x, y, yaw, col="#8C3A30", metal=STEEL, barber=False):
    """理发椅、美发椅：圆盘底座、扶手、脚踏。yaw 是坐着的人脸朝的方向。"""
    a = s.a
    with a.at((x, y, FL), yaw + pi / 2):                                                                   # 局部 −y 是正面
        a.put(K.lathe([(.27, 0), (.27, .025), (.09, .06), (.07, .30)], 14).move(0, .02, 0), "metal", metal, 0, smooth=True)
        a.B(-.27, .27, -.26, .24, .34, .48, col, "cloth", .04), a.B(-.29, .29, -.28, .26, .30, .35, metal, "metal", .012)
        with a.at((0, .22, .46), R=K.rot(-.14, 0, 0)):
            a.B(-.25, .25, 0, .11, .04, .56, col, "cloth", .04)
            a.B(-.12, .12, .01, .10, .60, .78, col, "cloth", .035), a.b(-.02, .02, .05, .07, .54, .62, metal, "metal", "", 0)
        for q in SIDES:
            a.B(q * .31 - .035, q * .31 + .035, -.20, .22, .62, .67, "#EDE7DA" if barber else col, "paint" if barber else "cloth", .016)
            a.tube([(q * .31, -.16, .34), (q * .31, -.17, .62)], .016, metal, "metal", 5), a.tube([(q * .31, .18, .34), (q * .31, .19, .62)], .016, metal, "metal", 5)
        a.tube([(-.16, -.28, .33), (-.17, -.46, .16), (.17, -.46, .16), (.16, -.28, .33)], .014, metal, "metal", 4), a.b(-.17, .17, -.54, -.38, .13, .155, metal, "metal", "", 0)
    s.seat(x, y, .48, yaw), s.solid(x - .27, x + .27, y - .27, y + .27, .9)


def mirror(a, x0, x1, z0, z1, y=0.0, col=DARK, arch=False):
    """镜子：玻璃用天光那格，斜着几道反光。"""
    a.b(x0, x1, y - .025, y, z0, z1, col, "wood", "k", 0, .5)
    a.put(T.quad((x0 + .04, y - .027, z0 + .04), (x1 - .04, y - .027, z0 + .04), (x1 - .04, y - .027, z1 - .04), (x0 + .04, y - .027, z1 - .04)), "paint", "#A9C0C4", 0, k=np.array([.86, .92, 1.1, 1.04]), occ=.1)
    for u, w in ((.24, .035), (.34, .014), (.70, .022)):
        x, h = lerp(x0, x1, u), z1 - z0
        a.put(T.quad((x - .06, y - .0285, z0 + h * .16), (x - .06 + w, y - .0285, z0 + h * .16), (x + .10 + w, y - .0285, z1 - h * .14), (x + .10, y - .0285, z1 - h * .14)), "paint", "#DCE8E8", 0, occ=.05)


def bulbs_row(a, pts):
    for p in pts:
        a.put(Q.litball(.030, .030, 7, 4).move(*p), "lit", "#FFF1D2", 0, smooth=True)


def basin(a, x, y, z, w=.46, d=.36, yaw=0.0, col="#F1EEE4"):
    """陶瓷洗面盆、弯头龙头。"""
    with a.at((x, y, z), yaw):
        a.put(K.lathe([(.5, -.10), (.5, 0), (.44, .01), (.40, -.02), (.26, -.10), (.001, -.11)], 14).size(w, d, 1), "paint", col, 0, smooth=True)
        a.tube([(0, d * .42, 0), (0, d * .42, .16), (0, d * .20, .20), (0, d * .14, .15)], .013, STEEL, "metal", 6)
        for q in SIDES:
            a.put(K.lathe([(.022, 0), (.026, .02), (.001, .035)], 6).move(q * .09, d * .42, .01), "metal", STEEL, 0, smooth=True)


def radio(a, x, y, z, yaw=0.0):
    with a.at((x, y, z), yaw):
        a.B(-.17, .17, -.08, .08, 0, .20, "#7A4A30", "wood", .025), a.b(-.14, .02, -.084, -.08, .04, .16, "#C9B48C", "cloth", "k", 0), a.b(.04, .14, -.084, -.08, .10, .16, "#F1E9CF", "paint", "k", 0)
        for u in (.06, .12):
            a.put(K.lathe([(.014, 0), (.012, .016), (.001, .017)], 7).turn(pi / 2, 0, 0).move(u, -.08, .06), "paint", "#EDE3CC", 0)


def standing(s, x, y, yaw=-pi / 2):
    s.staff = (x, y, yaw)


# ============================================================================ 十二间店堂。房子坐标：门在 −Y，往里是 +Y；墙的局部坐标 x：B 从左往右、L 从门口往里、R 从里往门口、F 从右往左
def inA(s):
    """月見堂時計店：满墙挂钟，三座落地钟，绒布玻璃柜台，靠窗一张修表台。"""
    a, r = s.a, s.a.rng
    s.floor("terrazzo", ("#E3D9C2",)), s.ceil("tin", "#E9E0CA", "#5A4030")
    for k in "BFLR":
        s.wall(k, paper="#8FA38E", dado="panel", dadoc="#6B4630", h=.98, trim="#5A3A28")
    RING = ("#6B4C36", "#4A3226", "#B08A52", "#7A2E24", "#33485F", "#5E7348")
    with s.at("B"):                                                                                        # 里墙：矮柜上头挂得满满的
        shelf(a, 1.40, 5.30, (), .36, "#6B4630", "#6B4630", top=FL + .82, doors=.80)
        x0 = 1.55
        for i, (u, z, rr) in enumerate(((.10, 2.42, .19), (.62, 2.52, .14), (1.12, 2.40, .22), (1.70, 2.50, .15), (2.22, 2.42, .20), (2.78, 2.52, .14), (3.30, 2.42, .19), (.36, 1.90, .13), (.92, 1.86, .15), (1.46, 1.88, .12), (1.94, 1.86, .15), (2.48, 1.88, .13), (3.04, 1.86, .15), (3.55, 1.90, .12))):
            boxy = i in (1, 5, 7, 10, 13)
            clock(a, x0 + u, z - (.06 if boxy else 0), rr, RING[i % 6], 0, RING[(i + 1) % 6] if boxy else None, .20 if boxy else 0)
        for i, u in enumerate(np.linspace(1.62, 5.05, 9)):                                                  # 柜面上一排座钟
            c = RING[(i * 5) % 6]
            if i % 3 == 0:
                a.put(K.lathe([(.075, 0), (.065, .02), (.03, .05)], 9).move(u, -.18, FL + .865), "metal", BRASS, 0, smooth=True), clock(a, u, FL + 1.01, .085, BRASS, -.14)
            else:
                a.b(u - .10, u + .10, -.24, -.10, FL + .865, FL + 1.09, c, "wood", "b", .03, .5), clock(a, u, FL + .99, .075, BRASS, -.24)
        framed(a, "ad_clock", 5.62, 5.98, 1.30, 1.86, "#C2A05C")
    for x, c in ((2.22, "#5A3A28"), (2.90, "#7A4A30")):
        tallclock(a, x, s.y1 - .17, 0, c, 2.15 if x > 2.5 else 2.0)
    s.solid(1.94, 3.19, s.y1 - .35, s.y1, 2.0)
    s.solid(s.x0 + 1.40, s.x0 + 5.30, s.y1 - .37, s.y1, .85)
    with s.at("L"):                                                                                        # 左墙：修表台、工具墙，再往里几只大挂钟
        framed(a, "ad_clock", .24, .60, 1.42, 1.96, "#C2A05C")
        a.b(.78, 2.02, -.02, 0, 1.20, 2.02, "#8A6A4C", "wood", "k")
        for i in range(16):
            u, z = .88 + (i % 8) * .15, 1.88 - (i // 8) * .36
            a.b(u - .006, u + .006, -.034, -.02, z - .16 - .05 * (i % 3), z, STEEL, "metal", "k", 0), a.b(u - .014, u + .014, -.040, -.02, z - .06, z + .04, ("#A83A2C", "#D9A441", "#33485F")[i % 3], "paint", "k", 0)
        for i, (u, z, rr) in enumerate(((2.45, 2.10, .24), (3.02, 2.28, .17), (3.02, 1.80, .15), (3.60, 2.12, .23), (2.45, 1.50, .13), (3.62, 1.50, .15), (1.42, 2.42, .19), (.55, 2.42, .16), (2.10, 2.48, .13))):
            clock(a, u, z, rr, RING[(i + 2) % 6], 0, RING[i % 6] if i in (1, 8) else None, .24)
    yb = s.y0 + .78
    desk(a, s.x0 + .02, s.x0 + .66, yb, yb + 1.30, .78, "#7A5A42")
    s.solid(s.x0, s.x0 + .66, yb, yb + 1.30, .8)
    z = FL + .78
    a.b(s.x0 + .14, s.x0 + .58, yb + .30, yb + .92, z, z + .008, "#3F6B5A", "cloth", "b", 0)
    for i in range(10):                                                                                    # 拆开的表、齿轮、小零件盘
        a.put(K.lathe([(.022, 0), (.022, .004), (.001, .005)], 7).move(s.x0 + .22 + .07 * (i % 5) + r.normal(0, .01), yb + .42 + .16 * (i // 5) + r.normal(0, .015), z + .008), "metal", (BRASS, STEEL)[i % 2], 0)
    a.put(K.lathe([(.07, 0), (.07, .012), (.001, .013)], 12).move(s.x0 + .36, yb + .76, z + .008), "metal", BRASS, 0)
    for i in range(3):
        a.b(s.x0 + .08, s.x0 + .30, yb + 1.0 + i * .001, yb + 1.24, z + i * .055, z + i * .055 + .05, ("#8A5A3C", "#7A4A30", "#96643F")[i], "wood", "b", .03, .5), a.b(s.x0 + .30, s.x0 + .312, yb + 1.10, yb + 1.14, z + i * .055 + .018, z + i * .055 + .032, BRASS, "metal", "", 0)
    a.tube([(s.x0 + .12, yb + .16, z), (s.x0 + .12, yb + .16, z + .30), (s.x0 + .30, yb + .40, z + .46)], .012, BRASS, "metal", 5)
    a.put(K.lathe([(.10, -.08), (.05, 0), (.02, .02)], 10).turn(.4, -.3, 0).move(s.x0 + .33, yb + .43, z + .45), "metal", "#3F6B5A", 0, smooth=True), a.put(Q.litball(.032, .036, 7, 4).move(s.x0 + .35, yb + .45, z + .40), "lit", "#FFEFC8", 0, smooth=True)
    s.lamp(s.x0 + .4, yb + .5, z + .3, 2.4)
    stool(s, s.x0 + .98, yb + .62, pi, .48, "#5A3A28")
    # 柜台：绒布上一只只怀表、手表
    x0, x1, y0, y1 = -.75, 2.35, -.72, -.20
    b, m, t = case(s, x0, x1, y0, y1, .96, "#6B4630")
    for i in range(20):
        u, zz = lerp(x0 + .12, x1 - .12, (i % 10 + .5) / 10), (b, m)[i // 10]
        if i % 3:
            a.b(u - .035, u + .035, y0 + .15, y0 + .26, zz, zz + .035, "#F1E9DA", "cloth", "b", 0), a.put(K.lathe([(.024, 0), (.024, .010), (.001, .012)], 8).turn(.9, 0, 0).move(u, y0 + .19, zz + .035), "metal", (BRASS, STEEL)[i % 2], 0)
            a.b(u - .010, u + .010, y0 + .13, y0 + .27, zz + .036, zz + .042, ("#5A3A28", "#2E2826", "#8C3A30")[i % 3], "cloth", "b", 0)
        else:
            clock(a, u, zz + .075, .060, BRASS, y0 + .24)
    register(a, 1.95, -.44, t, 0, "#8A6A3E")
    a.b(-.55, -.20, -.60, -.36, t, t + .008, "#7A2E3A", "cloth", "b", 0), clock(a, .42, t + .11, .085, "#7A4A30", -.40), a.b(.34, .50, -.42, -.34, t, t + .03, "#7A4A30", "wood", "b")
    standing(s, .75, .14)
    with s.at("R"):                                                                                        # 右墙：玻璃门高柜，里头是音乐盒、座钟
        u0 = s.y1 - .35 - 1.05
        shelf(a, 1.55, 3.15, (FL + .56, FL + .98, FL + 1.40, FL + 1.80), .34, "#6B4630", "#C9B48C", top=FL + 2.20, doors=.52, bays=2)
        for j, zz in enumerate((.56, .98, 1.40, 1.80)):
            for i in range(5):
                u, c = 1.72 + i * .32, RING[(i + j) % 6]
                if (i + j) % 2:
                    a.b(u - .09, u + .09, -.22, -.08, FL + zz, FL + zz + .24, c, "wood", "b", .03, .5), clock(a, u, FL + zz + .14, .07, BRASS, -.22)
                else:
                    a.b(u - .10, u + .10, -.24, -.08, FL + zz, FL + zz + .12, c, "wood", "b", .04, .5), a.b(u - .08, u + .08, -.10, -.085, FL + zz + .12, FL + zz + .23, hexk(c, 1.2), "wood", "", 0), a.b(u - .07, u + .07, -.242, -.24, FL + zz + .03, FL + zz + .09, BRASS, "metal", "k", 0)
        for i, (u, z, rr) in enumerate(((.55, 2.10, .24), (1.12, 2.30, .15), (1.12, 1.80, .16), (3.55, 2.15, .20), (4.10, 2.25, .24), (3.62, 1.58, .16), (4.25, 1.62, .15), (.50, 1.50, .16))):
            clock(a, u, z, rr, RING[(i * 2 + 1) % 6], 0, RING[i % 6] if i == 3 else None, .24)
    s.solid(s.x1 - .36, s.x1, s.y1 - 3.15, s.y1 - 1.55, 2.2)
    rug(a, -.55, 1.85, -2.35, -.95, "#6A3A34")

    def desk_clocks(a, x0, x1, z):
        for i, u in enumerate(np.linspace(x0 + .12, x1 - .12, max(3, round((x1 - x0) / .30)))):
            c, y = RING[(i * 5 + 1) % 6], -.17 + .03 * (i % 2)
            if i % 3 == 1:
                a.put(K.lathe([(.075, 0), (.065, .02), (.03, .05)], 9).move(u, y, z), "metal", BRASS, 0, smooth=True), clock(a, u, z + .14, .085, BRASS, y + .045)
            else:
                a.b(u - .10, u + .10, y - .07, y + .07, z, z + (.26, 0, .34)[i % 3], c, "wood", "b", .03, .5), clock(a, u, z + (.15, 0, .23)[i % 3], .075, BRASS, y - .07)
    s.ledge(desk_clocks, "#6B4630")
    s.put("UmbrellaStand", 1.52, s.y0 + .20, 180)
    for x, y in ((-1.6, -2.2), (.75, -1.55), (2.1, -2.8)):
        pendant(s, x, y, "globe", .60, reach=5)


def inB(s):
    """美容室すみれ：两面圆灯镜台，头罩烘发机，洗头池，粉白格子地。"""
    a, r = s.a, s.a.rng
    s.floor("check", ("#F1E6DC", "#D99AA2"), .36), s.ceil("white", "#F4EEE4", "#E9DCD0")
    for k in "BFLR":
        s.wall(k, paper="#EBD6D0", dado="tile", dadoc="#D6E3DE", h=1.05, trim="#EFE6DA")
    PK = "#C9707C"
    for i, y in enumerate((-2.90, -1.45)):                                                                 # 左墙两个座位
        with s.at("L"):
            u = y - s.y0
            mirror(a, u - .42, u + .42, 1.12, 2.10, 0, "#EFE6DA")
            bulbs_row(a, [(u + q * .47, -.04, z) for q in SIDES for z in (1.25, 1.50, 1.75, 2.0)])
            a.B(u - .56, u + .56, -.36, 0, FL + .80, FL + .84, "#F6F1E6", "paint", .012), a.b(u - .52, u + .52, -.33, 0, FL + .58, FL + .80, PK, "paint", "kt", 0)
            for q in (-.26, .26):
                a.slab(u + q - .24, u + q + .24, -.345, -.33, FL + .60, FL + .78, hexk(PK, 1.12), "paint", .01), a.b(u + q - .03, u + q + .03, -.36, -.345, FL + .68, FL + .70, BRASS, "metal", "k", 0)
            bottles(a, u - .50, u - .14, -.12, FL + .84, .085, .19, .030, ("#D9A0A6", "#8FB3AE", "#F1E3C4", "#B98AC0"), "#FBF6EA", "#F6F1E6")
            a.b(u + .20, u + .44, -.24, -.08, FL + .84, FL + .87, "#F1ECDC", "cloth", "b", 0)
            a.put(K.lathe([(.035, 0), (.035, .09)], 8).move(u + .10, -.14, FL + .84), "paint", "#F6F1E6", 0, smooth=True)
            for q in range(4):
                a.b(u + .085 + .010 * q, u + .092 + .010 * q, -.15 + .006 * q, -.144 + .006 * q, FL + .88, FL + 1.02, ("#2E2826", "#C9707C", STEEL)[q % 3], "paint", "", 0)
        s.lamp(s.x0 + .4, y, 1.7, 2.6)
        s.solid(s.x0, s.x0 + .37, y - .56, y + .56, .85)
        chairb(s, s.x0 + 1.02, y, pi, PK)
    with s.at("B"):                                                                                        # 里墙：两台头罩烘发机，洗头池
        framed(a, "ad_hair", .45, .90, 1.62, 2.30, "#EFE6DA"), framed(a, "p_4", 2.05, 2.42, 1.70, 2.20, "#C9A24E", mat=.03)
        shelf(a, 2.75, 4.05, (FL + 1.52, FL + 1.88), .26, "#EFE6DA", "#F4EEE4", top=FL + 2.24, z0=FL + 1.50)
        bottles(a, 2.85, 3.95, -.13, FL + 1.52, .10, .22, .034, ("#D9A0A6", "#8FB3AE", "#F1E3C4", "#7E9C5A"), "#FBF6EA", "#F6F1E6")
        for i in range(5):
            a.put(K.lathe([(.05, 0), (.05, .20)], 8).turn(0, pi / 2, 0).move(2.90 + i * .22, -.13, FL + 1.94), "cloth", ("#FBF6EA", "#E9B8BE", "#CFE0DA")[i % 3], 0, smooth=True)
        a.b(2.80, 4.0, -.52, 0, FL, FL + .74, "#D6E3DE", "mosaic", "bk", 0), a.B(2.76, 4.04, -.56, 0, FL + .72, FL + .77, "#F6F1E6", "paint", .012)
    basin(a, s.x0 + 3.10, s.y1 - .27, FL + .78, .44, .36, 0), basin(a, s.x0 + 3.70, s.y1 - .27, FL + .78, .44, .36, 0)
    s.solid(s.x0 + 2.76, s.x0 + 4.04, s.y1 - .56, s.y1, .8)
    for x in (-2.25, -1.30):                                                                               # 坐着烘头发：头罩悬在椅背上
        chairb(s, x, .42, -pi / 2, "#8FB3AE")
        a.tube([(x + .33, .66, FL), (x + .33, .66, FL + 1.62), (x + .10, .60, FL + 1.70)], .020, STEEL, "metal", 6), a.put(K.lathe([(.20, 0), (.20, .02), (.03, .04)], 10).move(x + .33, .66, FL), "metal", STEEL, 0, smooth=True)
        a.put(K.lathe([(.235, -.10), (.245, .02), (.21, .15), (.10, .23), (.001, .245)], 14).move(x, .52, FL + 1.52), "metal", "#EFE6DA", 0, smooth=True), a.put(K.lathe([(.001, .20), (.18, .10), (.215, -.10)], 14).move(x, .52, FL + 1.52), "paint", "#C9A0A2", 0, smooth=True)
        a.b(x - .05, x + .05, .28, .30, FL + 1.56, FL + 1.64, PK, "paint", "", 0)
    with s.at("R"):                                                                                        # 右墙：等候沙发、杂志、发型照片
        for i, (q, u) in enumerate((("ad_hair", 1.35), ("p_1", 1.98), ("p_4", 2.48), ("p_5", 2.98))):
            framed(a, q, u, u + (.42 if i == 0 else .36), 1.52, 2.12 if i == 0 else 2.04, "#C9A24E", mat=0 if i == 0 else .03)
        clock(a, .62, 2.05, .18, PK)
    bench(s, s.x1 - .54, s.x1 - .06, s.y1 - 3.65, s.y1 - 1.95, .42, "#EFE6DA", PK, pi)
    a.B(s.x1 - .16, s.x1 - .04, s.y1 - 3.65, s.y1 - 1.95, FL + .42, FL + .86, PK, "cloth", .035)
    with a.at((-.98, -1.72, 0)):                                                                           # 小推车：三层，上头是发卷
        for z, c in ((.10, STEEL), (.52, STEEL), (.76, "#F6F1E6")):
            a.b(.05, .45, -.62, -.30, FL + z, FL + z + .03, c, "metal", "")
        for x in (.07, .43):
            for y in (-.60, -.32):
                a.b(x - .012, x + .012, y - .012, y + .012, FL + .04, FL + .80, STEEL, "metal", "", 0), a.orb(x, y, FL + .025, .025, .025, .025, "#2E2826", n=6, m=4)
        for i in range(6):
            a.put(K.lathe([(.026, -.05), (.026, .05)], 7).turn(0, pi / 2, .3 * i).move(.14 + .09 * (i % 3), -.54 + .12 * (i // 3), FL + .815), "cloth", ("#C9707C", "#8FB3AE", "#E9C46A")[i % 3], 0, smooth=True)
        boxes(a, .08, .42, -.46, FL + .55, (.08, .14), (.07, .10), .10)
    s.solid(-.93, -.53, -2.34, -2.02, .8)
    counter(s, .34, .96, -.95, -.50, .98, "#EFE6DA", "#F6F1E6", "panel"), register(a, .66, -.73, FL + .98, 0, "#8FB3AE")
    standing(s, .66, -.06)
    plant(s, s.x1 - .28, s.y0 + .42, .14, .7, "#F1ECE0")

    def dressing(a, x0, x1, z):
        bottles(a, x0, x0 + .75, -.16, z, .10, .24, .036, ("#D9A0A6", "#8FB3AE", "#F1E3C4", "#B98AC0"), "#FBF6EA", "#C9A24E")
        a.put(K.lathe([(.05, 0), (.075, .08), (.04, .18), (.05, .22)], 10).move(x0 + 1.0, -.17, z), "paint", "#F6F1E6", 0, smooth=True), R.flowers(a, x0 + 1.0, -.17, z + .20, 9, .15, .26, ("#C9707C", "#F6EFE0", "#E9B8BE"), .045)
        for i in range(4):                                                                                 # 杂志摊成一溜
            a.b(x0 + 1.32 + i * .19, x0 + 1.50 + i * .19, -.28, -.05, z, z + .008 + .004 * (i % 2), ("#E9B8BE", "#8FB3AE", "#F1E3C4", "#C9707C")[i], "paint", "b", 0)
    s.ledge(dressing, "#EFE6DA", .30)
    for x, y in ((-1.7, -2.2), (.6, -1.2), (.2, .2)):
        pendant(s, x, y, "milk", .55, reach=5)


def inC(s):
    """織物 山辺屋：一整面布卷墙，裁台，衣架上挂开的羽织，小上がり里摊着样布。"""
    a, r, KK = s.a, s.a.rng, list(KIMONO)
    s.floor("PlankOld", ("#CDBBA0",)), s.ceil("board", "#C9B089", "#4E3A2C")
    for k in "BFLR":
        s.wall(k, skin="Juraku", dado="board", dadoc="#5E4634", h=.92, trim="#4E3A2C")
    with s.at("B"):                                                                                        # 布卷墙：一格三卷，五层
        x0, x1, zs = 1.70, 6.10, [FL + .10 + .50 * i for i in range(5)]
        shelf(a, x0, x1, zs, .46, "#5E4634", "#4A382A", top=FL + 2.58, bays=5)
        w = (x1 - x0) / 5
        for i in range(5):
            for j, z in enumerate(zs):
                for q in range(3):
                    if (i * 7 + j * 3 + q) % 11 == 5:
                        continue
                    key, rr = KK[(i * 3 + j * 5 + q * 2) % 8], .072
                    bolt(a, x0 + i * w + .06, x0 + (i + 1) * w - .04, -.13 - .155 * (q % 2) - (.08 if q == 2 else 0), z + rr + (.135 if q == 2 else 0), rr, key, ends=False)
        for q in SIDES:
            a.b(x0 + (0 if q < 0 else x1 - x0) - .05, x0 + (0 if q < 0 else x1 - x0) + .05, -.50, -.44, FL, FL + 2.62, "#4E3A2C", "wood", "k")
        framed(a, "k_asa", 6.55, 7.25, 1.35, 2.25, "#4E3A2C")
    s.solid(s.x0 + 1.70, s.x0 + 6.10, s.y1 - .48, s.y1, 2.5)
    s.solid(s.x0 + 6.6, s.x1, s.y1 - .40, s.y1, .9)
    with s.at("B"):
        shelf(a, 6.55, 7.60, (), .38, "#5E4634", "#5E4634", top=FL + .84, doors=.82)
        for i in range(4):
            a.b(6.62 + i * .24, 6.82 + i * .24, -.32, -.08, FL + .885, FL + .93 + .03 * (i % 2), ("#8C3A44", "#33485F", "#5E7348", "#D9A441")[i], "cloth", "b", .02)
    # 裁台：铺开的料子、尺、剪刀
    x0, x1, y0, y1 = -2.95, -1.45, -2.95, -1.25
    desk(a, x0, x1, y0, y1, .80, "#8A6A4C", .07), s.solid(x0, x1, y0, y1, .82)
    z = FL + .80
    a.put(T.quad((x0 + .10, y0 + .25, z + .004), (x1 - .12, y0 + .12, z + .004), (x1 - .10, y1 - .50, z + .004), (x0 + .12, y1 - .42, z + .004), ART.uv("k_yabane", [(0, 0), (1, 0), (1, 1), (0, 1)])), "art", "#FFFFFF", 0, occ=.2)
    bolt(a, x0 + .14, x1 - .16, y1 - .26, z + .06, .055, "k_yabane")
    a.b(x0 + .25, x0 + .29, y0 + .10, y1 - .6, z + .006, z + .012, "#D9B06A", "wood", "b", 0)
    for q in SIDES:
        a.bar((x1 - .42, y0 + .42, z + .014), (x1 - .30 + q * .05, y0 + .72, z + .014), .016, .008, STEEL, "metal"), a.put(K.lathe([(.030, -.006), (.036, 0), (.030, .006)], 8).move(x1 - .44 + q * .035, y0 + .36, z + .014), "paint", "#2E2826", 0)
    a.b(x1 - .34, x1 - .14, y1 - .72, y1 - .56, z + .004, z + .05, "#8C3A30", "cloth", "b", 0)
    for i in range(3):
        bolt(a, x0 + .15, x1 - .25, y0 + .30 + .17 * i, FL + .16, .075, "k_" + KK[i * 2])
    a.b(x0 + .06, x1 - .06, y0 + .08, y1 - .08, FL + .06, FL + .085, "#8A6A4C", "wood", "")
    with s.at("L"):                                                                                        # 左墙：线轴架、染色样条
        shelf(a, 2.95, 4.05, [FL + .30 + .34 * i for i in range(6)], .22, "#5E4634", "#C9B48C", top=FL + 2.34)
        for j in range(6):
            for i in range(9):
                c = ("#8C3A44", "#33485F", "#5E7348", "#D9A441", "#8C5A7A", "#EDE3CC", "#3F7F7A", "#C9704E", "#6A4A34")[(i + j * 2) % 9]
                a.put(K.lathe([(.034, 0), (.042, .05), (.042, .10), (.034, .15)], 7).move(3.02 + i * .117, -.11, FL + .30 + .34 * j), "cloth", c, .05, smooth=True)
        for i in range(9):
            a.put(T.quad((.45 + i * .23, -.015, 1.10 + .05 * (i % 2)), (.64 + i * .23, -.015, 1.10 + .05 * (i % 2)), (.64 + i * .23, -.012, 2.30), (.45 + i * .23, -.012, 2.30), ART.uv("k_" + KK[i % 8], [(0, 0), (.3, 0), (.3, 1), (0, 1)])), "art", "#FFFFFF", 0, occ=.2)
        a.bar((.36, -.03, 2.31), (2.60, -.03, 2.31), .030, .020, "#4E3A2C", "wood")
    s.solid(s.x0, s.x0 + .24, s.y0 + 2.95, s.y0 + 4.05, 2.3)
    with s.at("R"):                                                                                        # 右墙：三件羽织
        kimono(a, 1.45, 2.36, "k_hana"), kimono(a, 3.10, 2.40, "k_nami", lining="#33485F")
        art(a, "k_kasuri", 4.10, 4.62, 1.10, 2.30, -.02)
    zt = tatami(s, 1.95, s.x1, -1.95, .35, .32)                                                            # 小上がり
    desk(a, 2.45, 3.20, -1.15, -.55, .62, "#7A5A42"), s.solid(2.45, 3.20, -1.15, -.55, .62)
    for i in range(5):
        a.put(T.quad((2.50 + .13 * i, -1.06, FL + .626 + .002 * i), (2.68 + .13 * i, -1.10, FL + .626 + .002 * i), (2.70 + .13 * i, -.66, FL + .626 + .002 * i), (2.52 + .13 * i, -.62, FL + .626 + .002 * i), ART.uv("k_" + KK[(i * 3) % 8], [(0, 0), (.35, 0), (.35, .8), (0, .8)])), "art", "#FFFFFF", 0, occ=.1)
    for x, y in ((2.82, -1.55), (2.82, -.10)):
        a.B(x - .27, x + .27, y - .26, y + .26, zt, zt + .07, "#8C3A44", "cloth", .03)
    for y in (-1.50, -.10):                                                                                # 坐在台沿上，脚落在地上
        s.seats.append((2.12, y, zt, pi))
    counter(s, .10, 1.45, -.25, .20, .84, "#5E4634", panel="panel"), register(a, 1.12, -.02, FL + .84, 0, "#5E6A5A"), abacus(a, .55, -.06, FL + .84, .2)
    a.b(.20, .42, -.16, .06, FL + .84, FL + .875, "#33485F", "cloth", "b", 0)
    standing(s, -.25, .05, -pi / 2)
    s.put("DressForm", -.95, -.55, 20)

    def folded(a, x0, x1, z):
        for i, u in enumerate(np.arange(x0 + .16, x1 - .10, .34)):
            for q in range(2 + i % 3):
                key = "k_" + KK[(i * 3 + q) % 8]
                a.b(u - .14, u + .14, -.29, -.05, z + q * .045, z + q * .045 + .040, "#E9E1CC", "cloth", "bt", .03)
                a.put(T.quad((u - .14, -.291, z + q * .045 + .002), (u + .14, -.291, z + q * .045 + .002), (u + .14, -.291, z + q * .045 + .040), (u - .14, -.291, z + q * .045 + .040), ART.uv(key, [(0, 0), (.6, 0), (.6, .09), (0, .09)])), "art", "#FFFFFF", 0, occ=.2)
            t, key = z + (2 + i % 3) * .045 - .004, "k_" + KK[(i * 3 + 1 + i % 3) % 8]
            a.put(T.quad((u - .14, -.29, t), (u + .14, -.29, t), (u + .14, -.05, t), (u - .14, -.05, t), ART.uv(key, [(0, 0), (.6, 0), (.6, .5), (0, .5)])), "art", "#FFFFFF", 0, occ=.2)
    s.ledge(folded, "#5E4634")
    for x, y in ((-2.2, -2.1), (.6, -1.9), (2.7, -.8)):
        pendant(s, x, y, "enamel", .72, "#5E4634", 5)
    s.put("FloorLamp", -3.50, -3.38)


def inD(s):
    """荒物金物 マルトミ：工具墙、抽屉柜、从梁上吊下来的锅和水桶、一捆捆绳子。"""
    a, r = s.a, s.a.rng
    s.floor("Concrete", ("#C9C2B4",)), s.ceil("beam", "#D9D0BC", "#6B5344")
    for k in "BFLR":
        s.wall(k, paint="#D6CDB8", dado="board", dadoc="#8A7458", h=1.0, trim="#6B5344")
    TOOLC = ("#A83A2C", "#D9A441", "#33566F", "#6B4C36")

    def tools(k, u0, u1, z0, z1):
        with s.at(k):
            a.b(u0, u1, -.03, 0, z0, z1, "#C9A673", "wood", "k", 0)
            u, j = u0 + .12, 0
            while u < u1 - .12:
                kind, zt, c = ("saw", "hammer", "wrench", "plane", "shears", "driver")[j % 6], z1 - .10 - .52 * (j % 2), TOOLC[j % 4]
                if kind == "saw":
                    a.put(K.Piece([(u - .05, -.036, zt - .42), (u + .02, -.036, zt - .42), (u + .06, -.036, zt - .10), (u - .06, -.036, zt - .10)], [(0, 1, 2, 3)]).box_uv(), "metal", "#C9CCC8", 0), a.b(u - .02, u + .02, -.05, -.03, zt - .12, zt, "#B98F5E", "wood", "k")
                    u += .19
                elif kind == "hammer":
                    a.b(u - .012, u + .012, -.05, -.03, zt - .34, zt, "#B98F5E", "wood", "k"), a.b(u - .06, u + .05, -.060, -.03, zt - .03, zt + .02, "#4A4C4E", "metal", "k", 0)
                    u += .17
                elif kind == "wrench":
                    a.b(u - .012, u + .012, -.042, -.03, zt - .28, zt - .03, STEEL, "metal", "k", 0), a.put(K.lathe([(.032, -.008), (.032, .008)], 7).turn(pi / 2, 0, 0).move(u, -.040, zt - .01), "metal", STEEL, 0)
                    u += .12
                elif kind == "plane":
                    a.b(u - .035, u + .035, -.085, -.03, zt - .26, zt, "#C49A66", "wood", "k"), a.b(u - .025, u + .025, -.10, -.08, zt - .12, zt - .07, STEEL, "metal", "", 0)
                    u += .16
                elif kind == "shears":
                    for q in SIDES:
                        a.bar((u + q * .012, -.04, zt - .34), (u - q * .03, -.04, zt - .06), .018, .008, STEEL, "metal"), a.put(K.lathe([(.026, -.006), (.034, 0), (.026, .006)], 7).turn(pi / 2, 0, 0).move(u - q * .034, -.042, zt - .02), "paint", c, 0)
                    u += .18
                else:
                    for q in range(3):
                        a.b(u - .05 + q * .045, u - .040 + q * .045, -.040, -.03, zt - .24, zt - .09, STEEL, "metal", "k", 0), a.b(u - .057 + q * .045, u - .033 + q * .045, -.052, -.03, zt - .09, zt, c, "paint", "k", 0)
                    u += .18
                j += 1
    tools("L", .55, 2.35, 1.22, 2.42), tools("R", 2.75, 4.55, 1.22, 2.42)
    for k, u0, u1 in (("L", .50, 2.40), ("R", 2.70, 4.60)):                                                 # 工具墙底下的斜口零件槽
        with s.at(k):
            for i in range(int((u1 - u0) / .24)):
                u = u0 + i * .24
                a.b(u, u + .225, -.34, 0, FL + .62, FL + .80, ("#8A6A4C", "#7A5A42")[i % 2], "wood", "k", .04), a.put(T.quad((u + .02, -.35, FL + .74), (u + .205, -.35, FL + .74), (u + .205, -.02, FL + .88), (u + .02, -.02, FL + .88)).box_uv(), "metal", (STEEL, BRASS, "#6E7274", "#9A6A4A")[i % 4], .06, occ=.4)
                a.put(T.quad((u + .05, -.342, FL + .66), (u + .175, -.342, FL + .66), (u + .175, -.342, FL + .73), (u + .05, -.342, FL + .73)), "paint", "#F4EDDA", 0, occ=.2)
            a.b(u0, u1, -.32, 0, FL, FL + .62, "#6B5344", "wood", "kt")
            for i in range(4):
                a.slab(lerp(u0, u1, i / 4) + .02, lerp(u0, u1, (i + 1) / 4) - .02, -.335, -.32, FL + .05, FL + .58, "#7A6048", "wood", .012)
    s.solid(s.x0, s.x0 + .36, s.y0 + .50, s.y0 + 2.40, .9), s.solid(s.x1 - .36, s.x1, s.y1 - 4.60, s.y1 - 2.70, .9)
    with s.at("B"):                                                                                        # 里墙：螺丝抽屉柜，上头油漆桶
        x0, x1 = 1.55, 5.95
        a.b(x0, x1, -.36, 0, FL, FL + 1.62, "#7A5A42", "wood", "kb")
        n, m = 16, 6
        for i in range(n):
            for j in range(m):
                u, z = lerp(x0 + .03, x1 - .03, i / n), FL + .10 + j * .245
                a.b(u + .006, u + (x1 - x0 - .06) / n - .006, -.374, -.36, z, z + .225, ("#A67C52", "#B98F5E", "#96704A")[(i * 3 + j) % 3], "wood", "kb"), a.b(u + .11, u + .16, -.390, -.374, z + .06, z + .085, BRASS, "metal", "kblr", 0)
                a.put(T.quad((u + .07, -.3755, z + .11), (u + .20, -.3755, z + .11), (u + .20, -.3755, z + .19), (u + .07, -.3755, z + .19)), "paint", "#F4EDDA", 0, occ=.2)
        for i in range(17):
            u, c = x0 + .16 + i * .255, ("#E9E4D6", "#A83A2C", "#33566F", "#D9A441", "#5E7348")[i % 5]
            for q in range(2 if i % 3 else 1):
                a.put(K.lathe([(.095, 0), (.095, .19), (.10, .20)], 9).move(u, -.18, FL + 1.62 + q * .21), "metal", STEEL, .02, smooth=True), a.put(K.lathe([(.0965, .04), (.0965, .15)], 9).move(u, -.18, FL + 1.62 + q * .21), "paint", c, .02, smooth=True)
        framed(a, "ad_kaze", .02, .30, 1.45, 1.88)
    s.solid(s.x0 + 1.55, s.x0 + 5.95, s.y1 - .38, s.y1, 1.7)
    y = -.95                                                                                               # 柜台、称、包装纸
    z = counter(s, .75, 2.55, -.90, -.38, .90, "#8A6A4C")
    register(a, 2.20, -.66, z, 0, "#5E6A5A"), a.B(1.10, 1.42, -.78, -.50, z, z + .09, "#5E7F8C", "metal", .02), a.put(K.lathe([(.15, .15), (.13, .13), (.02, .12), (.02, .09)], 13).move(1.26, -.64, z), "metal", STEEL, 0, smooth=True)
    a.put(K.lathe([(.05, 0), (.05, .42)], 9).turn(0, pi / 2, 0).move(1.45, -.48, z + .06), "cloth", "#C9A673", 0, smooth=True)
    standing(s, 1.55, .05)
    # 当中的岛式货架：铁皮桶、水壶、钉子盒
    x0, x1, y0, y1 = -2.05, -.95, -2.75, -1.15
    for q in (FL + .28, FL + .72, FL + 1.12):
        a.b(x0, x1, y0, y1, q - .03, q, "#8A6A4C", "wood", "")
    for x in (x0, x1 - .05):
        for yy in (y0, y1 - .05):
            a.b(x, x + .05, yy, yy + .05, FL, FL + 1.14, "#6B5344", "wood", "tb")
    for i in range(6):
        Q.bucket(a, x0 + .20 + .35 * (i % 3), y0 + .28 + .92 * (i // 3), FL + 1.12, .13, .22, ("#8FA3A8", "#5F8F8C", "#C9583F")[i % 3], "metal", False)
    for i in range(4):
        R.kettle(a, x0 + .24 + .62 * (i % 2), y0 + .40 + .80 * (i // 2), FL + .72, 1.25, ("#C9A24E", "#B9BDBB")[i % 2])
    for yy, f in ((y0 + .14, 1), (y1 - .14, -1)):
        with a.at((0, yy, 0), 0 if f > 0 else pi):
            boxes(a, *((x0 + .06, x1 - .06) if f > 0 else (-x1 + .06, -x0 - .06)), 0, FL + .28, (.14, .28), (.12, .2), .2)
    s.solid(x0, x1, y0, y1, 1.35)
    for i in range(7):                                                                                     # 梁上吊下来的锅、笊篱、水瓢
        x, yy = -1.9 + .62 * i, (-3.15, -.15)[i % 2]
        a.tube([(x, yy, TOP - .14), (x, yy, TOP - .42)], .005, IRON, "metal", 3, False)
        if i % 3 == 0:
            a.put(K.lathe([(.05, -.30), (.15, -.26), (.17, -.12), (.165, -.12), (.14, -.24), (.001, -.27)], 12).move(x, yy, TOP - .34), "metal", "#5E6264", 0, smooth=True)
        elif i % 3 == 1:
            Q.bucket(a, x, yy, TOP - .66, .12, .22, "#8FA3A8", "metal", False)
        else:
            a.put(K.lathe([(.001, -.22), (.12, -.20), (.18, -.10), (.19, -.10), (.13, -.215)], 12).move(x, yy, TOP - .38), "straw", "#C9A66C", 0, smooth=True)
    for i in range(3):                                                                                     # 绳卷靠墙
        g = np.linspace(0, TAU * 3, 22)
        a.put(K.tube(np.stack([s.x0 + .34 + (.20 - .002 * i) * np.cos(g), s.y0 + 3.05 + i * .48 + .20 * np.sin(g), FL + .05 + .012 * g], 1), .026, 4), "straw", ("#C9A66C", "#D9C9A0", "#5E7F8C")[i], .03, smooth=True)
    s.solid(s.x0, s.x0 + .58, s.y0 + 2.8, s.y0 + 4.25, .35)
    with s.at("R"):                                                                                        # 柜台后面的墙：成盒的钉子、胶、灯泡
        zs = (FL + .96, FL + 1.32, FL + 1.68)
        shelf(a, .42, 2.42, zs, .22, "#6B5344", "#C9B48C", top=FL + 2.02, z0=FL + .94, bays=2)
        for j, z in enumerate(zs):
            boxes(a, .48, 2.36, -.11, z, (.12, .28), (.09, .17), .13, ("#D9A441", "#A83A2C", "#33566F", "#EDE3CC", "#5E7348"), .06)
        H.flat(a, "enamel1", .60, .82, 2.14, 2.66, -.014, "hprint"), H.flat(a, "enamel2", 1.02, 1.24, 2.14, 2.66, -.014, "hprint"), H.flat(a, "enamel3", 1.44, 1.66, 2.14, 2.66, -.014, "hprint")

    def pots_(a, x0, x1, z):
        for i, u in enumerate(np.arange(x0 + .16, x1 - .12, .36)):
            if i % 3 == 0:
                R.kettle(a, u, -.17, z, 1.0, ("#C9A24E", "#B9BDBB")[i % 2])
            elif i % 3 == 1:
                a.put(K.lathe([(.09, 0), (.13, .02), (.13, .13), (.135, .135), (.12, .12), (.12, .03), (.001, .025)], 12).move(u, -.17, z), "metal", ("#A83A2C", "#33566F")[i // 3 % 2], 0, smooth=True)
            else:
                Q.bucket(a, u, -.17, z, .12, .20, "#8FA3A8", "metal", False)
    s.ledge(pots_, "#8A6A4C")
    for i in range(5):
        Q.broom(a, s.x0 + .12, s.y0 + 2.62 + .10 * i, FL, (.05, 0))
    for x, y in ((-1.2, -2.0), (1.3, -1.7), (1.2, -.3)):
        pendant(s, x, y, "enamel", .60, "#3F5F58", 5)


def inE(s):
    """喫茶 ロマン：红绒卡座、彩玻璃灯，吧台上虹吸壶咕嘟着，墙边一架唱片。"""
    a, r = s.a, s.a.rng
    s.floor("check", ("#B08A62", "#6A4030"), .42), s.ceil("board", "#8A6446", "#3F2A20")
    for k in "BFLR":
        s.wall(k, paper="#C9A25E", dado="panel", dadoc="#5A3626", h=1.18, trim="#4A2C20")
    RED = "#8E2F30"
    y0 = -.92                                                                                              # 吧台横在里头
    z = counter(s, -.22, 2.42, y0, y0 + .52, 1.02, "#5A3626", "#7A4A30", "panel")
    a.b(-.22, 2.42, y0 - .06, y0 - .02, FL + .20, FL + .23, BRASS, "metal", "", 0)
    for i in range(4):                                                                                     # 虹吸壶：下壶、上壶、酒精灯、木把
        x = -.02 + i * .25
        a.b(x - .05, x + .06, y0 + .20, y0 + .32, z, z + .012, "#3A3634", "metal", "b", 0), a.tube([(x + .055, y0 + .26, z), (x + .055, y0 + .26, z + .30)], .007, STEEL, "metal", 4)
        a.put(K.lathe([(.026, 0), (.026, .035), (.008, .045)], 7).move(x, y0 + .26, z + .01), "metal", BRASS, 0, smooth=True)
        a.put(R.ball(.052, .052, .050, 9, 6).move(x, y0 + .26, z + .125), "paint", "#5A3020" if i % 2 else "#C9D6D2", 0, smooth=True), a.put(K.lathe([(.012, .17), (.044, .205), (.046, .32), (.040, .32)], 9).move(x, y0 + .26, z), "paint", "#C9D6D2" if i % 2 else "#4A281C", 0, smooth=True)
        a.b(x + .05, x + .14, y0 + .25, y0 + .27, z + .19, z + .215, "#3A2018", "wood", "", 0)
    for i in range(5):
        R.cup(a, .98 + i * .095, y0 + .20 + .06 * (i % 2), z, .036, .055, ("#F1ECDC", "#33566F", "#B5432F")[i % 3], "#4A281C")
    register(a, 2.08, y0 + .27, z, 0, "#8A6A3E")
    a.put(K.lathe([(.09, 0), (.10, .015), (.02, .02), (.02, .08), (.11, .085), (.11, .095), (.001, .096)], 12).move(1.62, y0 + .26, z), "paint", "#E9E4D6", 0, smooth=True), a.put(K.lathe([(.075, .096), (.08, .15), (.05, .17), (.001, .175)], 10).move(1.62, y0 + .26, z), "paint", "#D9A24E", 0, smooth=True)
    for i, x in enumerate((.10, .74, 1.38, 2.02)):
        stool(s, x, y0 - .42, pi / 2, .66, RED, True, .165)
    standing(s, .55, .02)
    with s.at("B"):                                                                                        # 里墙：杯架、咖啡罐、菜单
        shelf(a, 1.55, 5.05, (FL + .92, FL + 1.42, FL + 1.80, FL + 2.16), .30, "#5A3626", "#4A2C20", top=FL + 2.52, doors=.88, bays=3)
        for j, zz in enumerate((1.42, 1.80, 2.16)):
            if j < 2:
                for i in range(13):
                    a.put(K.lathe([(.025, 0), (.038, .025), (.038, .062)], 7).move(1.68 + i * .115, -.14, FL + zz), "paint", ("#F1ECDC", "#33566F", "#B5432F", "#5E7348", "#D9A441")[(i * 3 + j) % 5], 0, smooth=True), a.b(1.715 + i * .115, 1.735 + i * .115, -.146, -.134, FL + zz + .02, FL + zz + .05, "#F1ECDC", "paint", "k", 0)
            jars(a, 3.28 if j < 2 else 1.70, 4.95, -.14, FL + zz, .165, .058, .20, ("#5A3020", "#7A4A30", "#3F2418"))
        bottles(a, 1.75, 4.9, -.15, FL + .92, .13, .26, .038, ("#6B4A2E", "#8E2F24", "#D9A441", "#3F6B4A"))
    s.solid(s.x0 + 1.55, s.x0 + 5.05, s.y1 - .32, s.y1, 2.5)
    # 左墙两个卡座
    for y in (-4.02, -2.44):
        with a.at((s.x0, y, FL)):
            for q, f in ((.0, 1), (1.12, -1)):
                b0, b1 = q + (0 if f > 0 else .16), q + (.16 if f < 0 else 0)
                a.B(.02, 1.12, q, q + .42, .10, .44, RED, "cloth", .035), a.b(.02, 1.12, q + .02, q + .40, 0, .10, "#4A2C20", "wood", "tb")
                yy = q - .02 if f > 0 else q + .32
                a.B(.02, 1.12, yy, yy + .12, .40, 1.02, RED, "cloth", .035), a.b(.0, 1.15, yy - .01 if f > 0 else yy + .12, yy if f > 0 else yy + .13, 0, 1.06, "#5A3626", "wood", ""), a.b(.0, 1.15, yy - .02, yy + .14, 1.02, 1.07, "#4A2C20", "wood", "")
                for i in range(4):
                    a.put(R.ball(.014, .008, .014, 6, 3).move(.16 + i * .27, yy + (.122 if f > 0 else -.002), .74), "metal", BRASS, 0)
            a.B(.06, 1.05, .50, 1.04, .66, .70, "#7A4A30", "wood", .012), a.put(K.lathe([(.16, 0), (.15, .02), (.035, .05), (.030, .66)], 9).move(.55, .77, 0), "metal", "#3A3634", 0, smooth=True)
            R.cup(a, .35, .64, .70, .036, .055, "#F1ECDC", "#4A281C"), R.cup(a, .72, .90, .70, .036, .055, "#33566F", "#4A281C"), a.b(.88, .98, .70, .80, .70, .84, "#F4EEDC", "paint", "b", 0)
            a.put(K.lathe([(.035, 0), (.035, .06), (.001, .065)], 8).move(.20, .92, .70), "paint", "#B5432F", 0, smooth=True)
        for yy, w in ((y + .24, pi / 2), (y + 1.30, -pi / 2)):
            s.seat(s.x0 + .62, yy, .45, w)
        s.solid(s.x0, s.x0 + 1.15, y - .04, y + .42, 1.05), s.solid(s.x0, s.x0 + 1.15, y + 1.12, y + 1.58, 1.05), s.solid(s.x0, s.x0 + 1.05, y + .50, y + 1.04, .7)
        pendant(s, s.x0 + .60, y + .77, "stained", 1.05, reach=4)
    with s.at("L"):
        for i, (q, u) in enumerate((("p_2", .35), ("ad_sake", 1.75), ("p_3", 3.0))):
            framed(a, q, u, u + .44, 1.42, 2.02, BRASS, mat=.03 if i != 1 else 0)
        a.b(4.10, 4.86, -.03, 0, 1.30, 2.02, "#5A3626", "wood", "k"), art(a, "menu", 4.14, 4.82, 1.34, 1.98, -.034)
    with s.at("R"):                                                                                        # 右墙：唱片墙、唱机
        u0 = 2.30
        shelf(a, u0, u0 + 1.55, (), .42, "#5A3626", "#5A3626", top=FL + .78, doors=.76)
        a.B(u0 + .12, u0 + .62, -.38, -.04, FL + .825, FL + .95, "#7A4A30", "wood", .02), a.put(K.lathe([(.145, 0), (.145, .008), (.05, .010), (.001, .011)], 18).move(u0 + .34, -.21, FL + .95), "paint", "#26221F", 0), a.put(K.lathe([(.045, .011), (.001, .012)], 10).move(u0 + .34, -.21, FL + .95), "paint", "#B5432F", 0)
        a.tube([(u0 + .56, -.10, FL + .97), (u0 + .55, -.20, FL + .985), (u0 + .45, -.27, FL + .965)], .007, STEEL, "metal", 4)
        g = np.linspace(0, 1, 6)
        a.put(K.lathe([(.02 + .20 * q ** 2.2, .28 * q) for q in g], 12).turn(-1.0, 0, 0).move(u0 + .34, -.08, FL + 1.10), "metal", BRASS, 0, smooth=True), a.put(K.lathe([(.02 + .20 * q ** 2.2, .28 * q) for q in g[::-1]], 12).turn(-1.0, 0, 0).move(u0 + .34, -.082, FL + 1.10), "metal", hexk(BRASS, .7), 0, smooth=True)
        radio(a, u0 + 1.15, -.20, FL + .825)
        for i in range(10):
            u, zz = u0 - .05 + (i % 5) * .34, 1.95 - (i // 5) * .36
            art(a, "r_%d" % (i % 8), u, u + .30, zz, zz + .30, -.012), a.b(u - .02, u + .32, -.05, 0, zz - .02, zz, "#5A3626", "wood", "k")
        clock(a, 1.25, 2.12, .20, "#4A2C20", 0, "#5A3626", .30)
        framed(a, "p_0", .30, .72, 1.50, 2.05, BRASS, mat=.03)
    s.solid(s.x1 - .44, s.x1, s.y1 - 3.85, s.y1 - 2.30, .95)
    plant(s, s.x1 - .30, s.y0 + .36, .16, .9, "#7A4A30")
    for x in (.2, 1.6):
        pendant(s, x, y0 + .25, "stained", .85, reach=4.5)
    s.lamp(.8, -2.6, 2.1, 4)


def inF(s):
    """湖月写真館：里头是摄影间，褪色的布景、木架大相机、反光伞；外间四壁相框。"""
    a, r = s.a, s.a.rng
    s.floor("Plank", ("#C9A87E",)), s.ceil("lattice", "#EDE6D6", "#6E7F88")
    for k in "BFLR":
        s.wall(k, paper="#A9BAC2", dado="panel", dadoc="#E9E4D6", h=.98, trim="#6E8492")
    with s.at("B"):                                                                                        # 布景：从墙头的木轴垂下来，铺到地上一截
        x0, x1 = .25, 3.05
        art(a, "backdrop", x0, x1, FL + .10, 2.62, -.16), a.put(T.quad((x0, -1.05, FL + .010), (x1, -1.05, FL + .010), (x1, -.16, FL + .10), (x0, -.16, FL + .10), ART.uv("backdrop", [(0, .10), (1, .10), (1, 0), (0, 0)])), "art", "#FFFFFF", 0, occ=.2)
        a.put(K.lathe([(.045, 0), (.045, x1 - x0 + .16)], 9).turn(0, pi / 2, 0).move(x0 - .08, -.15, 2.66), "wood", "#7A5A42", 0, smooth=True)
        for u in (x0 - .04, x1 + .04):
            a.b(u - .015, u + .015, -.16, 0, 2.62, 2.70, IRON, "metal", "")
        for i, (q, u) in enumerate((("p_3", 3.35), ("p_2", 3.82))):
            framed(a, q, u, u + .40, 1.35, 1.92, "#C2A05C", mat=.035), framed(a, "p_%d" % (4 + i), u + .02, u + .38, 2.02, 2.52, "#5A4030", mat=.03)
    cx = s.x0 + 1.65
    rug(a, cx - .85, cx + .85, -1.25, .10, "#8C3A44")
    with a.at((cx, -.35, FL)):                                                                             # 坐着拍照的高背椅
        for q in SIDES:
            a.b(q * .20 - .02, q * .20 + .02, -.22, -.18, 0, .43, "#6B4630", "wood", "tb"), a.b(q * .20 - .02, q * .20 + .02, .18, .22, 0, 1.02, "#6B4630", "wood", "b")
        a.B(-.24, .24, -.24, .22, .40, .47, "#8C3A44", "cloth", .025), a.B(-.19, .19, .17, .22, .62, .98, "#8C3A44", "cloth", .025), a.b(-.24, .24, .17, .23, .97, 1.05, "#6B4630", "wood", "")
    s.seat(cx, -.35, .47, -pi / 2), s.solid(cx - .24, cx + .24, -.60, -.12, .9)
    with a.at((cx + .05, -2.62, FL)):                                                                      # 木架大相机，朝 +Y，蒙着黑布
        for t in (pi / 2, pi / 2 + TAU / 3, pi / 2 - TAU / 3):
            a.bar((.36 * cos(t), .36 * sin(t), 0), (.05 * cos(t), .05 * sin(t), 1.12), .040, .026, "#96643F", "wood")
        a.b(-.13, .13, -.20, .16, 1.12, 1.15, "#7A4A30", "wood", ""), a.B(-.16, .16, -.22, -.10, 1.15, 1.47, "#7A4A30", "wood", .012), a.B(-.12, .12, .10, .16, 1.19, 1.43, "#96643F", "wood", .010)
        for i in range(6):
            q = i / 5
            w = lerp(.145, .105, q)
            a.b(-w, w, -.10 + q * .18, -.075 + q * .18, 1.31 - w, 1.31 + w, ("#3A3230", "#52443E")[i % 2], "cloth", "", 0)
        a.put(K.lathe([(.055, 0), (.055, .07), (.042, .075), (.040, .05), (.001, .045)], 12).turn(-pi / 2, 0, 0).move(0, .16, 1.31), "metal", BRASS, 0, smooth=True)
        a.B(-.19, .19, -.42, -.12, 1.10, 1.50, "#26221F", "cloth", .05)
        a.tube([(.16, -.16, 1.20), (.24, -.10, 1.0), (.20, .0, .82)], .006, "#8C3A30", "paint", 3), a.orb(.20, .0, .79, .022, .022, .032, "#8C3A30", n=6, m=4)
    s.solid(cx - .28, cx + .32, -2.98, -2.28, 1.5)
    for q, kind in ((-1, "umb"), (1, "box")):                                                              # 两盏影室灯
        x, y = cx + q * 1.18, -1.42
        for t in (0, TAU / 3, -TAU / 3):
            a.bar((x, y, FL + .42), (x + .28 * cos(t + .5), y + .28 * sin(t + .5), FL), .016, .016, IRON, "metal")
        a.tube([(x, y, FL + .30), (x, y, FL + 1.90)], .014, IRON, "metal", 5)
        with a.at((x, y, FL + 1.92), -q * .55):
            if kind == "umb":
                n = 8
                for i in range(n):
                    t0, t1 = i * TAU / n, (i + 1) * TAU / n
                    P = [(0, .02, 0), (.42 * cos(t0), -.16, .42 * sin(t0)), (.42 * cos(t1), -.16, .42 * sin(t1))]
                    a.put(K.Piece(P, [(0, 1, 2), (2, 1, 0)]).box_uv(), "cloth", ("#F6F2E8", "#EDE8DA")[i % 2], 0, occ=.2)
                a.put(Q.litball(.05, .055, 8, 5).move(0, -.05, 0), "lit", "#FFF6DE", 0, smooth=True)
            else:
                a.B(-.22, .22, -.02, .16, -.28, .28, "#3A3634", "metal", .02)
                a.put(T.quad((-.20, .162, -.25), (-.20, .162, .25), (.20, .162, .25), (.20, .162, -.25), H.PRINT.uv("blank", [(0, 0), (0, 1), (1, 1), (1, 0)])), "hlit", "#FFF6DE", 0, occ=.1)
        s.lamp(x, y + .2, 1.9, 3.2), s.solid(x - .12, x + .12, y - .12, y + .12, 1.9)
    with s.at("L"):                                                                                        # 左右墙：相框高高低低
        P = [(.20, 1.55, .46, .64), (.76, 1.72, .36, .50), (1.22, 1.48, .40, .56), (.30, 2.28, .34, .44), (.78, 2.32, .34, .42), (1.22, 2.18, .46, .60), (1.82, 1.60, .46, .62), (1.86, 2.30, .36, .46)]
        for i, (u, z, w, h) in enumerate(P):
            framed(a, "p_%d" % (i % 6), u, u + w, z, min(z + h, 2.80), ("#C2A05C", "#5A4030", "#3A3634")[i % 3], mat=.035)
    bench(s, s.x0 + .04, s.x0 + .46, -3.75, -2.35, .43, "#6E8492", "#4F6B7E", 0)
    z = counter(s, 1.95, 2.42, -2.55, -1.05, .96, "#E9E4D6", "#6E8492", "panel", ("x0", "y0", "y1"))
    register(a, 2.18, -1.30, z, -pi / 2, "#33566F")
    for i in range(3):                                                                                     # 台面上摊着的相册、取件袋
        a.b(2.02, 2.34, -2.44 + i * .30, -2.22 + i * .30, z, z + .03, ("#6A3A44", "#33485F", "#5E4630")[i], "cloth", "b", 0)
    a.b(2.06, 2.30, -1.72, -1.56, z, z + .12, "#D9B45C", "paint", "b", 0)
    standing(s, 2.74, -1.80, pi)
    with s.at("R"):                                                                                        # 右墙：胶卷柜和相机架
        shelf(a, 2.10, 3.95, (FL + 1.36, FL + 1.72, FL + 2.08), .22, "#6E8492", "#E9E4D6", top=FL + 2.42, z0=FL + 1.34, bays=2)
        boxes(a, 2.18, 3.88, -.12, FL + 1.36, (.10, .16), (.07, .09), .10, ("#D9A441", "#A83A2C", "#3F7F5A"))
        boxes(a, 2.18, 3.88, -.12, FL + 1.72, (.10, .16), (.07, .09), .10, ("#D9A441", "#33566F", "#A83A2C"))
        for i in range(6):
            u = 2.30 + i * .30
            a.B(u - .07, u + .07, -.17, -.09, FL + 2.08, FL + 2.18, ("#26221F", "#5A4030")[i % 2], "paint", .012), a.put(K.lathe([(.034, 0), (.034, .045), (.028, .045), (.001, .03)], 9).turn(pi / 2, 0, 0).move(u, -.17, FL + 2.13), "metal", STEEL, 0, smooth=True)
        for i, (u, z, w, h) in enumerate(((.35, 1.40, .46, .64), (.95, 1.52, .40, .56), (.40, 2.16, .40, .52), (.98, 2.20, .36, .46), (4.20, 1.70, .40, .56))):
            framed(a, "p_%d" % ((i + 3) % 6), u, u + w, z, z + h, ("#5A4030", "#C2A05C")[i % 2], mat=.035)

    def albums(a, x0, x1, z):
        for i, u in enumerate(np.arange(x0 + .14, x1 - .10, .33)):
            if i % 3 == 2:
                a.B(u - .09, u + .09, -.22, -.10, z, z + .13, ("#26221F", "#5A4030")[i // 3 % 2], "paint", .012), a.put(K.lathe([(.042, 0), (.042, .06), (.034, .06), (.001, .04)], 10).turn(pi / 2, 0, 0).move(u, -.22, z + .065), "metal", STEEL, 0, smooth=True)
            else:
                with a.at((u, -.14, z), R=K.rot(-.20, 0, 0)):
                    framed(a, "p_%d" % ((i * 2 + 1) % 6), -.11, .11, 0, .30, ("#C2A05C", "#5A4030")[i % 2], .018, mat=.018), a.b(-.10, .10, 0, .012, .01, .29, "#5A4030", "wood", "f", 0)
    s.ledge(albums, "#6E8492", .30)
    plant(s, s.x0 + .30, .62, .14, .7, "#6E8492")
    for x, y in ((1.6, -2.9), (1.4, -.6)):
        pendant(s, x, y, "globe", .55, reach=5)


def inG(s):
    """大和屋酒店：三面墙的一升瓶，菰樽叠成垛，木桶当桌子，角打ち站着喝一杯。"""
    a, r = s.a, s.a.rng
    s.floor("Doma", ("#CFC4AE",)), s.ceil("beam", "#E3DAC4", "#4E3A2C")
    for k in "BFLR":
        s.wall(k, skin="Juraku", dado="board", dadoc="#6B4C36", h=.9, trim="#4E3A2C")
    SAKE = ("#5A3420", "#2F5A46", "#5A3420", "#7E9AA0", "#26382E")
    with s.at("B"):                                                                                        # 里墙货架
        zs = (FL + .10, FL + .62, FL + 1.12, FL + 1.60, FL + 2.06)
        shelf(a, 1.45, 5.35, zs, .34, "#6B4C36", "#4E3A2C", top=FL + 2.52, bays=4)
        for j, z in enumerate(zs):
            bottles(a, 1.55, 5.28, -.17, z, .128 if j < 3 else .112, .42 if j < 3 else .32, .050 if j < 3 else .040, SAKE[j:] + SAKE[:j], ("#F6EFDD", "#E9DDB8")[j % 2])
        framed(a, "ad_sake", 5.62, 6.16, 1.30, 2.10, "#C2A05C")
    s.solid(s.x0 + 1.45, s.x0 + 5.35, s.y1 - .36, s.y1, 2.5)
    with s.at("L"):                                                                                        # 左墙货架
        zs = (FL + .55, FL + 1.02, FL + 1.46, FL + 1.88)
        shelf(a, .35, 3.05, zs, .32, "#6B4C36", "#4E3A2C", top=FL + 2.28, doors=.52, bays=3)
        for j, z in enumerate(zs):
            if j == 1:
                boxes(a, .45, 2.95, -.16, z, (.16, .30), (.11, .18), .16)
            else:
                bottles(a, .45, 2.98, -.16, z, .118, .33, .043, SAKE[j % 3:] + SAKE[:j % 3], ("#E9DDB8", "#F6EFDD")[j % 2])
        for i in range(5):
            a.b(3.35 + i * .20, 3.50 + i * .20, -.02, 0, 1.35, 2.15, "#F4ECD4", "paint", "k", 0), H.flat(a, "v_G", 3.365 + i * .20, 3.485 + i * .20, 1.60, 2.10, -.022)
    s.solid(s.x0, s.x0 + .34, s.y0 + .35, s.y0 + 3.05, 2.3)
    # 菰樽：草席裹的大酒桶，叠成垛
    for i, (x, y, z) in enumerate(((2.55, .42, 0), (3.12, .40, 0), (2.84, .42, .56), (3.12, -.18, 0))):
        a.put(K.lathe([(.22, 0), (.27, .08), (.27, .46), (.22, .54), (.001, .54)], 14).move(x, y, FL + z), "straw", "#D9C08C", .03, smooth=True)
        for h in (.10, .27, .44):
            a.put(K.lathe([(.272, h - .018), (.285, h), (.272, h + .018)], 14).move(x, y, FL + z), "straw", "#A8844E", 0, smooth=True)
        g = np.linspace(-.8, .8, 6)
        p = K.Piece([(x + .276 * sin(t), y - .276 * cos(t), FL + z + zz) for zz in (.13, .41) for t in g], [(k, k + 1, 7 + k, 6 + k) for k in range(5)])
        p.uv = ART.uv("ad_sake", np.array([(q / 5, v) for k in range(5) for q, v in ((k, .42), (k + 1, .42), (k + 1, .92), (k, .92))]))
        a.put(p, "art", "#FFFFFF", 0, smooth=True, occ=.2)
    s.solid(2.26, s.x1, -.48, s.y1, 1.1)
    z = counter(s, .60, 2.05, -.55, -.10, .92, "#6B4C36")                                                  # 柜台、算盘、收银机
    register(a, 1.72, -.32, z, 0, "#A83A2C"), abacus(a, 1.18, -.36, z, .15), a.b(.70, .98, -.46, -.22, z, z + .03, "#33485F", "cloth", "b", 0)
    standing(s, 1.35, .22)
    for x, y in ((-1.35, -2.55), (-1.10, -1.15)):                                                          # 立饮：酒桶当桌子
        a.put(K.lathe([(.25, 0), (.30, .18), (.32, .42), (.30, .68), (.26, .84), (.001, .84)], 15).move(x, y, FL), "wood", "#8A6242", .03, smooth=True)
        for h, q in ((.12, .285), (.30, .318), (.56, .318), (.74, .285)):
            a.put(K.lathe([(q, h - .022), (q + .008, h), (q, h + .022)], 15).move(x, y, FL), "metal", "#4A4C4E", 0, smooth=True)
        a.put(K.lathe([(.40, .84), (.41, .855), (.40, .875), (.001, .876)], 18).move(x, y, FL), "wood", "#A67C52", 0, smooth=True)
        a.b(x - .16, x - .06, y - .05, y + .05, FL + .876, FL + .93, "#D9B27A", "wood", "b"), a.put(K.lathe([(.030, 0), (.034, .07), (.028, .06), (.001, .05)], 8).move(x - .11, y, FL + .885), "paint", "#E3ECEA", 0, smooth=True)
        R.dish(a, x + .14, y - .08, FL + .876, .075, "#33566F"), bottles(a, x + .02, x + .12, y + .16, FL + .876, .095, .30, .038, ("#2F5A46",))
        for i in range(4):
            a.orb(x + .11 + .02 * i, y - .09 + .015 * (i % 2), FL + .900, .014, .014, .012, "#7E9C5A", n=5, m=3)
        s.solid(x - .32, x + .32, y - .32, y + .32, .87)
    with s.at("R"):                                                                                        # 右墙：旧广告，冰柜从 rooms 包借
        framed(a, "ad_sake", 1.72, 2.16, 1.45, 2.10, "#4E3A2C"), clock(a, 3.92, 2.18, .19, "#4E3A2C", 0, "#6B4C36", .28)
        H.flat(a, "h_4", 4.24, 4.52, 1.35, 2.10, -.014, "hprint"), H.flat(a, "enamel3", 2.40, 2.62, 1.42, 1.98, -.014, "hprint")
    s.put("FridgeShow", s.x1 - .36, -1.75, -90), s.put("FridgeShow", s.x1 - .36, -2.72, -90)
    for i in range(3):
        Q.beercase(a, s.x0 + .34, -.74 + .02 * i, FL + i * .32, ("#D9A33E", "#B5432F", "#D9A33E")[i], .05 * i)
    s.solid(s.x0 + .08, s.x0 + .60, -.98, -.50, .95)

    def big(a, x0, x1, z):
        bottles(a, x0, x1, -.17, z, .135, .42, .050, SAKE, "#F6EFDD")
    s.ledge(big, "#6B4C36")
    for x, y in ((-1.3, -1.9), (1.2, -.4), (1.4, -2.6)):
        pendant(s, x, y, "enamel", .60, "#6B3A2A", 5)


def inH(s):
    """洋品のハナブサ：吊杆上一排排洋装，帽子架，叠好的衬衫，半间罩着防尘布。"""
    a, r = s.a, s.a.rng
    s.floor("check", ("#C9CDB8", "#8FA08C"), .33), s.ceil("board", "#CFC4AA", "#7A6A54")
    for k in "BFLR":
        s.wall(k, paper="#C9C0A2", dado="board", dadoc="#8A7A5E", h=.92, trim="#7A6A54")
    CL = ("#33485F", "#8C3A44", "#D9A441", "#5E7348", "#EDE3CC", "#8C5A7A", "#3F7F7A", "#6B4C36", "#C9CDD0")

    def dress(x, y, z, c, h, w=.38, yaw=pi / 2, collar="#F4EEDC"):
        """挂着的衣服：肩、袖、下摆，厚一点的布片。"""
        with a.at((x, y, z), yaw):
            P = [(-.05, 0), (-w * .5, -.07), (-w * .62, -.42), (-w * .48, -.44), (-w * .40, -.16), (-w * .46, -h), (w * .46, -h), (w * .40, -.16), (w * .48, -.44), (w * .62, -.42), (w * .5, -.07), (.05, 0)]
            for q in SIDES:
                V = np.array([(u, q * .035 * (.5 if v > -.05 else 1), v) for u, v in P])
                a.put(K.Piece(V, [tuple(range(12)) if q < 0 else tuple(range(11, -1, -1))]).box_uv(), "cloth", hexk(c, .94 if q > 0 else 1.05), .02, occ=.4)
            a.b(-.05, .05, -.03, .03, -.05, .012, collar, "cloth", "", 0), a.tube([(0, 0, 0), (0, 0, .05), (.02, 0, .08)], .005, STEEL, "metal", 3, False)
    for x, y0, y1 in ((s.x0 + .36, -1.55, 1.35),):                                                         # 靠墙长挂杆
        a.tube([(x, y0, FL + 1.78), (x, y1, FL + 1.78)], .016, STEEL, "metal", 6)
        for y in (y0, (y0 + y1) / 2, y1):
            a.tube([(x, y, FL), (x, y, FL + 1.78)], .016, STEEL, "metal", 5), a.b(x - .22, x + .22, y - .02, y + .02, FL, FL + .03, STEEL, "metal", "")
        for i, y in enumerate(np.linspace(y0 + .12, y1 - .12, 19)):
            dress(x, y, FL + 1.70, CL[(i * 4) % 9], (.92, 1.05, .78)[i % 3], .40, 0, CL[(i + 3) % 9] if i % 2 else "#F4EEDC")
        s.solid(s.x0, x + .25, y0, y1, 1.8)
        with s.at("L"):
            shelf(a, y0 - s.y0, y1 - s.y0, (FL + 1.98, FL + 2.30), .30, "#8A7A5E", "#C9C0A2", top=FL + 2.62, z0=FL + 1.96)
            for i in range(8):                                                                             # 帽盒、呢帽
                u = y0 - s.y0 + .22 + i * .35
                if i % 2:
                    a.put(K.lathe([(.12, 0), (.12, .16), (.125, .165), (.125, .20), (.001, .20)], 12).move(u, -.15, FL + 1.98), "paint", CL[i % 9], 0, smooth=True)
                else:
                    a.put(K.lathe([(.15, .0), (.145, .012), (.085, .015), (.080, .10), (.05, .12), (.001, .11)], 12).move(u, -.15, FL + 1.98), "cloth", CL[(i * 2 + 1) % 9], 0, smooth=True)
            boxes(a, y0 - s.y0 + .06, y1 - s.y0 - .06, -.15, FL + 2.30, (.10, .20), (.22, .34), .22, ("#EDE3CC", "#C9B48C", "#A9B4AE"))
    with s.at("B"):                                                                                        # 里墙：叠衬衫的格子柜
        hh = [q for q in s.holes["B"] if q[4] == "win"]
        x0, x1 = 1.05, 4.55
        zs = (FL + .78, FL + 1.10)
        shelf(a, x0, x1, zs, .40, "#8A7A5E", "#C9C0A2", top=FL + 1.36, doors=.74, bays=5)
        for j, z in enumerate(zs):
            for i in range(10):
                u = x0 + .20 + i * .338
                for q in range(3 + (i + j) % 2):
                    a.b(u - .13, u + .13, -.34, -.06, z + q * .055, z + q * .055 + .048, CL[(i * 2 + j + q) % 9], "cloth", "kb", .04), a.b(u - .03, u + .03, -.343, -.34, z + q * .055 + .012, z + q * .055 + .044, "#F4EEDC", "cloth", "k", 0)
        H.flat(a, "sale", 2.55, 3.05, 1.98, 2.62, -.014, "hprint"), framed(a, "ad_hair", 3.30, 3.72, 1.98, 2.62, "#7A6A54"), framed(a, "ad_shoe", 3.95, 4.37, 1.98, 2.62, "#7A6A54")
        for i in range(4):
            u = x0 + .5 + i * .82
            a.put(K.lathe([(.05, 0), (.02, .02), (.02, .12), (.07, .14), (.075, .22), (.05, .27), (.001, .28)], 9).move(u, -.20, FL + 1.405), "wood", "#B98F5E", 0, smooth=True), a.put(K.lathe([(.16, .235), (.155, .25), (.088, .252), (.082, .34), (.05, .36), (.001, .35)], 12).move(u, -.20, FL + 1.405), "cloth", CL[(i * 3) % 9], 0, smooth=True)
    s.solid(s.x0 + 1.05, s.x0 + 4.55, s.y1 - .42, s.y1, 1.4)
    z = counter(s, .35, 1.95, .72, 1.15, .90, "#8A7A5E", panel="panel")
    register(a, 1.62, .94, z, 0, "#5E7F74"), a.b(.55, 1.05, .82, 1.06, z, z + .025, "#EDE3CC", "paint", "b", 0), a.b(.60, 1.0, .85, 1.03, z + .025, z + .06, "#33485F", "cloth", "b", 0)
    standing(s, 1.15, 1.55)
    for x, y, c in ((-.55, -1.55, "#8C3A44"), (.10, -2.02, "#33485F")):                                    # 橱窗边两个人台
        a.put(K.lathe([(.18, 0), (.17, .02), (.02, .05), (.02, .80)], 10).move(x, y, FL), "wood", "#6B4C36", 0, smooth=True)
        a.put(K.lathe([(.23, .52), (.17, .86), (.115, 1.02), (.16, 1.22), (.15, 1.38), (.06, 1.46), (.05, 1.54), (.001, 1.55)], 13).size(1, .74, 1).move(x, y, FL), "cloth", c, 0, smooth=True)
        a.put(K.lathe([(.23, .52), (.30, .30), (.285, .30), (.22, .52)], 13).size(1, .8, 1).move(x, y, FL), "cloth", hexk(c, .85), 0, smooth=True), a.put(K.lathe([(.118, 1.00), (.124, 1.02), (.118, 1.04)], 13).size(1, .74, 1).move(x, y, FL), "cloth", "#D9A441", 0, smooth=True)
        s.solid(x - .2, x + .2, y - .2, y + .2, 1.5)
    with s.at("R"):                                                                                        # 右墙：穿衣镜、领带、旧海报
        mirror(a, .75, 1.45, .35, 2.05, 0, "#6B4C36"), framed(a, "ad_shoe", 2.55, 3.0, 1.40, 2.05, "#7A6A54"), framed(a, "p_1", 3.25, 3.65, 1.45, 2.02, "#5A4030", mat=.03)
        a.b(1.72, 2.36, -.05, 0, 1.98, 2.02, "#6B4C36", "wood", "k")
        for i in range(9):
            a.put(K.Piece([(1.76 + i * .066, -.055, 1.44), (1.79 + i * .066, -.055, 1.40), (1.82 + i * .066, -.055, 1.44), (1.80 + i * .066, -.055, 2.0), (1.78 + i * .066, -.055, 2.0)], [(0, 1, 2, 3, 4)]).box_uv(), "cloth", CL[(i * 2 + 1) % 9], 0, occ=.3)
        clock(a, 2.05, 2.36, .16, "#7A6A54")
    # 靠卷帘门那半边：罩着防尘布的旧货、纸箱
    x0, x1, y0, y1 = s.x0 + .10, s.x0 + 1.35, s.y0 + .12, s.y0 + .72
    f = lambda p, q: np.stack([x0 + p * (x1 - x0), y0 + q * (y1 - y0), FL + 1.02 + .10 * np.sin(p * 7) * np.sin(q * 3) - .05 * np.abs(p - .5)], 1)
    a.put(K.sheet(f, 8, 4, 1.2, .6), "cloth", "#D9D5C8", 0, smooth=True, occ=.3)
    for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        t = np.linspace(0, 1, 9)
        d = unit(A3(by - ay, ax - bx, 0))
        w = (.02 + .02 * np.sin(t * 21))[:, None]
        lo = A3(ax, ay, FL + .05) + (A3(bx, by, 0) - A3(ax, ay, 0)) * t[:, None] + d * (w + .03)
        hi = A3(ax, ay, FL + .98) + (A3(bx, by, 0) - A3(ax, ay, 0)) * t[:, None]
        a.put(K.Piece(np.concatenate([lo, hi]), [(i, i + 1, 10 + i, 9 + i) for i in range(8)]).box_uv(), "cloth", "#CFCABC", 0, k=np.tile([.86, 1.0, .92], 6), smooth=True, occ=.4)
    s.solid(x0, x1, y0, y1, 1.0)
    for i, (x, w) in enumerate(((s.x0 + 1.62, .20), (s.x0 + 1.66, .17))):
        a.B(x - w, x + w, s.y0 + .16, s.y0 + .50, FL + i * .30, FL + i * .30 + .29, "#C9A673", "paint", .008), a.b(x - .03, x + .03, s.y0 + .158, s.y0 + .162, FL + i * .30, FL + i * .30 + .29, "#E3D3AC", "paint", "k", 0)
    s.solid(s.x0 + 1.42, s.x0 + 1.84, s.y0 + .16, s.y0 + .50, .6)
    for x, y in ((-.9, -.4), (1.2, -.6)):
        pendant(s, x, y, "milk", .55, reach=5.5)


def inI(s):
    """本町薬局：一整面百味抽屉柜，磁罐玻璃罐，天平和药碾子，墙上是旧广告。"""
    a, r = s.a, s.a.rng
    s.floor("check", ("#E9E9E0", "#7FA890"), .30), s.ceil("tin", "#EFEDE4", "#EFEDE4")
    for k in "BFLR":
        s.wall(k, paint="#EDEBDD", dado="tile", dadoc="#DDE6DC", h=1.15, trim="#5E8A72")
    with s.at("B"):                                                                                        # 百味柜
        x0, x1 = .20, 4.35
        a.b(x0, x1, -.40, 0, FL, FL + 1.52, "#5A3E2A", "wood", "kb")
        n, m = 6, 5
        for i in range(n):
            for j in range(m):
                u0, u1 = lerp(x0 + .03, x1 - .03, i / n), lerp(x0 + .03, x1 - .03, (i + 1) / n)
                z0, z1 = FL + .10 + j * .28, FL + .10 + (j + 1) * .28
                art(a, "kusuri", u0, u1, z0, z1, -.402)
                for q in range(4):
                    for w in range(2):
                        a.b(lerp(u0, u1, (q + .5) / 4) - .013, lerp(u0, u1, (q + .5) / 4) + .013, -.420, -.40, lerp(z0, z1, (w + .16) / 2), lerp(z0, z1, (w + .16) / 2) + .022, BRASS, "metal", "kblr", 0)
        a.B(x0 - .03, x1 + .03, -.44, 0, FL + 1.52, FL + 1.57, "#4E3626", "wood", .012)
        shelf(a, x0 + .05, x1 - .05, (FL + 1.60, FL + 1.98), .26, "#5A3E2A", "#EDE6D2", top=FL + 2.36, z0=FL + 1.57, bays=3)
        jars(a, x0 + .12, x1 - .10, -.13, FL + 1.60, .188, .070, .24, ("#D98C5F", "#7E9C5A", "#E9DDB8", "#8C5A3C", "#C9583F", "#D9C36A"))
        for i in range(21):                                                                                # 青花磁罐
            u = x0 + .20 + i * .19
            a.put(K.lathe([(.045, 0), (.062, .05), (.062, .13), (.042, .165), (.05, .17), (.05, .19), (.001, .20)], 9).move(u, -.13, FL + 1.98), "paint", "#F4F2EA", 0, smooth=True), a.put(K.lathe([(.0628, .065), (.0628, .115)], 9).move(u, -.13, FL + 1.98), "paint", ("#33566F", "#5E8A72", "#8C3A30")[i % 3], 0, smooth=True)
    s.solid(s.x0 + .20, s.x0 + 4.35, s.y1 - .44, s.y1, 2.3)
    b, m_, t = case(s, -2.05, .95, -.98, -.46, .96, "#E3DDCB", False)
    boxes(a, -1.98, .88, -.78, b, (.10, .20), (.09, .16), .14, ("#C0392B", "#2F7D55", "#E9B64A", "#33566F", "#F1EADA")), boxes(a, -1.98, .88, -.76, m_, (.07, .14), (.08, .13), .12, ("#2F7D55", "#E9B64A", "#C0392B", "#8FB3AE"))
    x = -1.35                                                                                              # 天平
    a.B(x - .20, x + .20, -.84, -.62, t, t + .06, "#5A3E2A", "wood", .012), a.tube([(x, -.73, t + .06), (x, -.73, t + .38)], .011, BRASS, "metal", 6), a.bar((x - .19, -.73, t + .36), (x + .19, -.73, t + .36), .014, .010, BRASS, "metal")
    for q in SIDES:
        for w in SIDES:
            a.tube([(x + q * .185, -.73, t + .355), (x + q * .185 + w * .055, -.73, t + .15)], .002, BRASS, "metal", 3, False)
        a.put(K.lathe([(.001, 0), (.05, .006), (.066, .022), (.05, .014), (.001, .008)], 11).move(x + q * .185, -.73, t + .135), "metal", BRASS, 0, smooth=True)
    a.put(K.lathe([(.05, 0), (.075, .05), (.08, .09), (.066, .085), (.04, .03), (.001, .025)], 11).move(-.75, -.72, t), "paint", "#F1EEE4", 0, smooth=True), a.tube([(-.75, -.72, t + .04), (-.66, -.66, t + .17)], [.018, .012], "#F1EEE4", "paint", 6)
    register(a, .58, -.72, t, 0, "#2F7D55"), a.b(-.40, -.10, -.86, -.60, t, t + .012, "#F6EFDD", "paint", "b", 0)
    standing(s, -.55, -.02)
    with s.at("L"):                                                                                        # 左墙：成药柜
        zs = (FL + .60, FL + .98, FL + 1.36, FL + 1.74)
        shelf(a, .45, 2.75, zs, .32, "#5E8A72", "#EDEBDD", top=FL + 2.14, doors=.56, bays=2)
        for z in zs:
            boxes(a, .53, 2.68, -.17, z, (.12, .28), (.08, .16), .15, ("#C0392B", "#2F7D55", "#E9B64A", "#33566F", "#F1EADA", "#D98C5F"), .05)
        for i, q in enumerate(("ad_med", "ad_eye")):
            framed(a, q, 3.05 + i * .60, 3.53 + i * .60, 1.42, 2.14, "#5E8A72")
    s.solid(s.x0, s.x0 + .34, s.y0 + .45, s.y0 + 2.75, 2.1)
    with s.at("R"):                                                                                        # 右墙：旧广告、长椅、体重秤
        for i, (q, u, z) in enumerate((("ad_kaze", 1.10, 1.45), ("ad_med", 1.72, 1.45), ("ad_eye", 2.34, 1.45), ("ad_kaze", 2.96, 1.45))):
            framed(a, q, u, u + .50, z, z + .75, ("#5E8A72", "#8A6242")[i % 2])
        clock(a, .56, 2.10, .19, "#5E8A72"), H.flat(a, "v_I", 3.72, 3.98, 1.40, 2.26, -.02)
    bench(s, s.x1 - .46, s.x1 - .05, s.y1 - 3.25, s.y1 - 1.55, .43, "#5E8A72", "#A9C2B2", pi)
    with a.at((s.x1 - .35, s.y1 - 3.75, FL), -pi / 2):
        a.B(-.20, .20, -.20, .16, 0, .10, "#C9402E", "metal", .02), a.B(-.045, .045, .06, .13, .10, 1.12, "#E9E4D6", "metal", .014), a.put(K.lathe([(.001, -.05), (.17, -.05), (.17, .05), (.001, .05)], 14).turn(pi / 2, 0, 0).move(0, .09, 1.26), "metal", "#E9E4D6", 0), a.disc("scale", (0, .036, 1.26), .15)
    s.solid(s.x1 - .55, s.x1 - .15, s.y1 - 3.95, s.y1 - 3.55, 1.3)
    s.put("PlantBig", s.x0 + .52, .42)

    def remedies(a, x0, x1, z):
        jars(a, x0, x1, -.17, z, .24, .085, .26, ("#D98C5F", "#7E9C5A", "#E9DDB8", "#8C5A3C", "#C9583F"))
    s.ledge(remedies, "#5E8A72")
    for x, y in ((-1.4, -2.3), (.6, -1.9), (-.4, -.3)):
        pendant(s, x, y, "globe", .55, reach=5)


def inJ(s):
    """靴とカバン フジヤ：左墙一双双鞋，右墙挂包，当中试鞋的长凳和脚镜，里头鞋盒码到顶。"""
    a, r = s.a, s.a.rng
    s.floor("Plank", ("#D2B48C",)), s.ceil("lattice", "#F1EADA", "#8A6A4C")
    for k in "BFLR":
        s.wall(k, paper="#E3D3A8", dado="panel", dadoc="#8A6A4C", h=.95, trim="#6B4C36")
    LE = ("#5A3420", "#26221F", "#8C4A36", "#A33F34", "#33485F", "#C9A24E", "#EDE3CC", "#6B4C36")

    def shoe(x, y, z, c, yaw=0.0, k=0, far=False):
        """一双皮鞋、低跟鞋或短靴。"""
        with a.at((x, y, z), yaw):
            for q in (-.052, .052):
                if far:                                                                                    # 架子上的：鞋头、鞋身、鞋口三块
                    a.put(R.ball(.038, .070, .036, 6, 3).move(q, -.050, .030), "paint", c, 0, smooth=True), a.b(q - .034, q + .034, -.01, .100, 0, (.084, .064, .20)[k], c, "paint", "b", 0), a.b(q - .022, q + .022, .0, .085, (.0845, .0645, .2005)[k], (.087, .067, .204)[k], "#2E241E", "paint", "bklr", 0)
                    continue
                a.b(q - .036, q + .036, -.115, .110, 0, .016, "#3A2A20", "paint", "b", 0)
                if k == 1:                                                                                 # 低跟鞋
                    a.put(R.ball(.036, .055, .030, 7, 4).move(q, -.065, .028), "paint", c, 0, smooth=True), a.b(q - .024, q + .024, .055, .100, .0, .066, c, "paint", "", 0), a.b(q - .030, q + .030, -.02, .10, .034, .062, c, "paint", "", 0)
                else:
                    a.put(R.ball(.040, .072, .036, 7, 4).move(q, -.050, .036), "paint", c, 0, smooth=True), a.b(q - .036, q + .036, -.01, .105, .016, .085 if k == 0 else .20, c, "paint", "b", 0)
                    a.b(q - .022, q + .022, -.005, .085, .0855 if k == 0 else .2005, .088 if k == 0 else .204, "#2E241E", "paint", "b", 0)
    with s.at("L"):
        zs = (FL + .34, FL + .70, FL + 1.04, FL + 1.38, FL + 1.72)
        shelf(a, .55, 4.10, zs, .30, "#8A6A4C", "#EDE0BE", top=FL + 2.08, bays=4)
        for j, z in enumerate(zs):
            for i in range(13):
                shoe(.70 + i * .268, -.155, z, LE[(i * 3 + j) % 8], .12 * ((i % 3) - 1), (i // 4 + j) % 3, True)
        for i in range(6):
            a.b(.75 + i * .56, 1.10 + i * .56, -.26, -.06, FL + 2.13, FL + 2.30, ("#EDE3CC", "#C9583F", "#33566F")[i % 3], "paint", "b", .03, .4)
    s.solid(s.x0, s.x0 + .32, s.y0 + .55, s.y0 + 4.10, 2.1)

    def bag(x, z, c, w=.30, h=.24, y=-.09):
        a.b(x - w / 2, x + w / 2, y - .055, y + .055, z - h, z, c, "cloth" if r.random() < .3 else "paint", "k", .03, .5), a.b(x - w * .40, x + w * .40, y - .062, y - .054, z - h * .52, z - .01, hexk(c, .84), "paint", "kb", 0), a.b(x - .022, x + .022, y - .068, y - .060, z - h * .56, z - h * .42, BRASS, "metal", "kblr", 0)
        t = np.linspace(0, pi, 5)
        a.put(K.tube(np.stack([x + w * .28 * np.cos(t), 0 * t + y, z + .13 * np.sin(t)], 1), .010, 3), "paint", hexk(c, .7), 0, smooth=True)
    with s.at("R"):
        for j, z in enumerate((1.36, 1.86, 2.34)):
            a.b(.55, 4.05, -.22, 0, z - .30, z - .275, "#8A6A4C", "wood", "k") if j == 0 else None
            a.tube([(.55, -.09, z + .16), (4.05, -.09, z + .16)], .012, BRASS, "metal", 5)
            for i in range(8):
                bag(.80 + i * .43, z, LE[(i * 5 + j * 3) % 8], (.32, .26, .36)[(i + j) % 3], (.26, .22, .20)[(i * 2 + j) % 3])
        framed(a, "ad_shoe", 4.28, 4.72, 1.40, 2.05, "#6B4C36")
    a.b(s.x1 - .40, s.x1, s.y1 - 4.05, s.y1 - .55, FL, FL + .42, "#8A6A4C", "wood", "b"), s.solid(s.x1 - .40, s.x1, s.y1 - 4.05, s.y1 - .55, .5)
    for i in range(6):                                                                                     # 皮箱
        y, c = s.y1 - .90 - i * .56, LE[(i * 2) % 8]
        a.B(s.x1 - .36, s.x1 - .08, y - .22, y + .22, FL + .42, FL + .42 + (.30, .22, .34)[i % 3], c, "paint", .02), a.b(s.x1 - .372, s.x1 - .36, y - .04, y + .04, FL + .52, FL + .56, BRASS, "metal", "", 0)
    with s.at("B"):                                                                                        # 里墙：鞋盒码到顶
        x0, x1 = 1.62, 5.85
        shelf(a, x0, x1, [FL + .02 + .48 * i for i in range(5)], .34, "#8A6A4C", "#6B4C36", top=FL + 2.46, bays=4)
        for j in range(5):
            for i in range(12):
                u = x0 + .07 + i * .347
                for q in range(3 if (i + j) % 5 else 2):
                    c = ("#EDE3CC", "#C9583F", "#33566F", "#D9A441", "#8FA3A8", "#F6EFDD")[(i * 2 + j + q * 3) % 6]
                    a.b(u, u + .30, -.32, -.03, FL + .02 + .48 * j + q * .125, FL + .02 + .48 * j + q * .125 + .118, c, "paint", "kb", .03), a.put(T.quad((u + .08, -.3215, FL + .06 + .48 * j + q * .125), (u + .22, -.3215, FL + .06 + .48 * j + q * .125), (u + .22, -.3215, FL + .11 + .48 * j + q * .125), (u + .08, -.3215, FL + .11 + .48 * j + q * .125)), "paint", "#F6EFDD", 0, occ=.2)
    s.solid(s.x0 + 1.62, s.x0 + 5.85, s.y1 - .36, s.y1, 2.4)
    z = counter(s, .25, 1.95, -.58, -.12, .92, "#8A6A4C", panel="panel")
    register(a, 1.62, -.35, z, 0, "#33566F"), a.b(.40, .75, -.48, -.22, z, z + .12, "#C9583F", "paint", "b"), shoe(1.02, -.35, z, "#8C4A36", .4)
    standing(s, 1.10, .22)
    rug(a, -1.75, 1.05, -2.75, -1.05, "#5E6A4A")
    bench(s, -1.45, -.15, -2.15, -1.65, .42, "#8A6A4C", "#A33F34", -pi / 2)
    with a.at((-.55, -2.70, FL)):                                                                          # 斜着的脚镜、量脚尺
        with a.at((0, 0, 0), R=K.rot(-.38, 0, 0)):
            a.b(-.22, .22, 0, .03, 0, .46, "#6B4C36", "wood", "", 0), a.put(T.quad((-.19, .032, .03), (-.19, .032, .43), (.19, .032, .43), (.19, .032, .03)), "paint", "#B9CDD0", 0, occ=.1)
    a.b(-1.36, -1.22, -2.58, -2.26, FL + .010, FL + .03, STEEL, "metal", "b", 0)
    shoe(-.95, -2.42, FL + .010, "#5A3420", 2.9), shoe(.42, -1.80, FL + .010, "#A33F34", .3, 1)
    a.put(K.lathe([(.42, .70), (.43, .715), (.42, .735), (.001, .736)], 18).move(.55, -2.35, FL), "wood", "#A67C52", 0, smooth=True), a.put(K.lathe([(.22, 0), (.20, .03), (.04, .06), (.035, .70)], 10).move(.55, -2.35, FL), "wood", "#6B4C36", 0, smooth=True)
    for i in range(4):
        shoe(.55 + .22 * cos(i * 1.57 + .5), -2.35 + .22 * sin(i * 1.57 + .5), FL + .736, LE[(i * 3 + 2) % 8], i * 1.57 + 2.0, i % 3)
    s.solid(.20, .90, -2.70, -2.0, .8)

    def pairs(a, x0, x1, z):
        for i, u in enumerate(np.arange(x0 + .14, x1 - .10, .30)):
            shoe(u, -.17, z, LE[(i * 3 + 1) % 8], .15 * (i % 3 - 1), i % 3)
    s.ledge(pairs, "#8A6A4C")
    for x, y in ((-.9, -1.9), (.9, -1.3), (1.2, -3.0)):
        pendant(s, x, y, "milk", .58, reach=5)


def inK(s):
    """御菓子司 松風堂：玻璃柜里一盘盘上生菓子，墙上挂着木模，靠窗一席茶座撑着红野点伞。"""
    a, r = s.a, s.a.rng
    s.floor("Doma", ("#D6CAB4",)), s.ceil("lattice", "#CDB48C", "#4E3A2C")
    for k in "BFLR":
        s.wall(k, skin="Juraku", dado="board", dadoc="#6B4C36", h=.88, trim="#4E3A2C")
    b, m_, t = case(s, -.75, 2.55, -1.18, -.62, .98, "#6B4C36", False)                                      # 玻璃柜
    SW = ("#E9A0AE", "#F6EFDD", "#9CB56A", "#D9A441", "#C98AA8", "#8C5A3C", "#F3D0C4", "#7FA08C")
    for zz, y in ((b, -.98), (m_, -.92)):
        for i in range(6):
            x = -.52 + i * .56
            a.b(x - .20, x + .20, y - .12, y + .12, zz, zz + .018, ("#2E2826", "#8E2F24")[i % 2], "paint", "b", 0)
            for q in range(6):
                u, v, c = x - .13 + .13 * (q % 3), y - .055 + .11 * (q // 3), SW[(i * 2 + (1 if zz == b else 4)) % 8]
                if i % 3 == 0:
                    a.put(R.ball(.036, .036, .028, 8, 4, 0).move(u, v, zz + .018), "paint", c, .02, smooth=True), a.b(u - .010, u + .010, v - .006, v + .006, zz + .044, zz + .052, "#6E8F4E", "paint", "", 0)
                elif i % 3 == 1:
                    a.b(u - .034, u + .034, v - .026, v + .026, zz + .018, zz + .052, c, "paint", "b", .03, .4)
                else:
                    a.put(K.lathe([(.020, 0), (.040, .012), (.036, .030), (.012, .036), (.001, .034)], 6).turn(0, 0, .5 * q).move(u, v, zz + .018), "paint", c, .02), a.put(R.ball(.010, .010, .008, 5, 3).move(u, v, zz + .054), "paint", "#E9C46A", 0)
            a.b(x - .06, x + .06, y - .150, y - .144, zz, zz + .05, "#F6EFDD", "paint", "", 0)
    register(a, 2.18, -.90, t, 0, "#5E6A4A")
    for i in range(3):                                                                                     # 台面：礼盒、铃、花
        a.b(-.62, -.28, -1.06, -.78, t + i * .065, t + i * .065 + .062, ("#8E2F24", "#F1E9D2", "#6E7F4E")[i], "paint", "b", .03, .4)
    a.b(-.47, -.43, -1.062, -.778, t, t + .197, "#D9B45C", "cloth", "", 0), a.put(K.lathe([(.045, 0), (.06, .06), (.03, .14), (.04, .17)], 9).move(1.45, -.86, t), "paint", "#33566F", 0, smooth=True)
    R.flowers(a, 1.45, -.86, t + .16, 7, .10, .20, ("#E9A0AE", "#F6EFE0", "#C9707C"), .035)
    standing(s, .85, -.20)
    with s.at("B"):                                                                                        # 里墙：木模、礼盒架
        x0, x1 = 1.75, 5.90
        shelf(a, x0, x1, (FL + .92, FL + 1.24), .32, "#6B4C36", "#C9B48C", top=FL + 1.56, doors=.88, bays=4)
        for j, z in enumerate((.92, 1.24)):
            for i in range(11):
                u, c = x0 + .10 + i * .37, ("#8E2F24", "#F1E9D2", "#6E7F4E", "#33485F", "#D9B45C")[(i * 2 + j) % 5]
                a.b(u, u + .30, -.28, -.06, FL + z, FL + z + (.08 + .06 * ((i + j) % 3)), c, "paint", "kb", .02), a.b(u + .13, u + .17, -.283, -.06, FL + z, FL + z + (.082 + .06 * ((i + j) % 3)), "#EDE3CC" if (i * 2 + j) % 5 != 1 else "#8E2F24", "cloth", "kb", 0)
        for i in range(12):                                                                                # 雕着鱼、菊、松的木模
            u, z, w = x0 + .10 + (i % 6) * .70, 2.36 - (i // 6) * .32, .26
            a.B(u, u + w * 1.9, -.045, 0, z, z + .22, ("#A67C52", "#8A6242", "#B98F5E")[i % 3], "wood", .008), a.b(u + w * 1.9, u + w * 1.9 + .10, -.035, -.01, z + .08, z + .14, "#8A6242", "wood", "")
            for q in range(2):
                a.put(K.lathe([(.075, 0), (.062, .012), (.03, .008), (.001, .016)], (5, 8, 6)[i % 3]).turn(pi / 2, 0, 0).move(u + .13 + q * .22, -.045, z + .11), "wood", "#6B4630", 0)
    s.solid(s.x0 + 1.75, s.x0 + 5.90, s.y1 - .34, s.y1, 1.6)
    zt = tatami(s, s.x0, s.x0 + 1.55, -3.35, -1.35, .34)                                                   # 茶席
    cx, cy = s.x0 + .80, -2.35
    a.B(cx - .34, cx + .34, cy - .24, cy + .24, zt + .16, zt + .20, "#3A2018", "wood", .012)
    for q in SIDES:
        a.b(cx + q * .27 - .02, cx + q * .27 + .02, cy - .18, cy + .18, zt, zt + .16, "#3A2018", "wood", "")
    R.bowl(a, cx - .14, cy - .04, zt + .20, .058, .06, "#3A4A3E", "#8FA85A", .004), R.dish(a, cx + .13, cy + .02, zt + .20, .075, "#8E2F24"), a.put(R.ball(.032, .032, .026, 8, 4, 0).move(cx + .13, cy + .02, zt + .215), "paint", "#E9A0AE", 0, smooth=True)
    for y in (cy - .62, cy + .62):
        a.B(cx - .26, cx + .26, y - .25, y + .25, zt, zt + .06, "#8E2F24", "cloth", .028), s.seats.append((s.x0 + 1.38, y, zt, 0.0))
    ux, uy, uz, n = s.x0 + .34, -1.62, FL + 2.38, 14                                                        # 红野点伞
    a.tube([(ux, uy, zt), (ux + .04, uy - .05, uz + .10)], .018, "#4E3A2C", "wood", 6)
    for i in range(n):
        t0, t1 = i * TAU / n, (i + 1) * TAU / n
        P = lambda q, w, z: (ux + .25 + q * cos(w), uy - .35 + q * sin(w), z)
        V = [P(0, 0, uz + .22), P(.80, t0, uz - .06), P(.80, t1, uz - .06)]
        if min(v[0] for v in V) < s.x0 + .02:
            V = [(max(v[0], s.x0 + .02), v[1], v[2]) for v in V]
        a.put(K.Piece(V, [(0, 1, 2), (2, 1, 0)]).box_uv(), "cloth", ("#A8322A", "#B83C32")[i % 2], 0, occ=.2)
    with s.at("L"):
        shelf(a, .75, 2.55, (FL + 1.36, FL + 1.70), .20, "#6B4C36", "#C9B48C", top=FL + 2.04, z0=FL + 1.34)
        for i in range(8):                                                                                 # 茶碗、茶罐
            u, c = .90 + i * .21, ("#3A4A3E", "#8C4A36", "#E9E4D6", "#33566F", "#6E7F4E")[i % 5]
            a.put(K.lathe([(.030, 0), (.056, .025), (.062, .075), (.054, .068), (.02, .02), (.001, .018)], 10).move(u, -.10, FL + 1.36), "paint", c, .03, smooth=True)
            a.put(K.lathe([(.045, 0), (.045, .11), (.040, .12), (.040, .15), (.001, .152)], 9).move(u, -.10, FL + 1.70), "paint", ("#8E2F24", "#D9B45C", "#33485F")[i % 3], .03, smooth=True)
        framed(a, "k_kiku", 3.35, 3.85, 1.30, 2.10, "#4E3A2C"), H.flat(a, "h_2", 4.10, 4.38, 1.30, 2.06, -.014, "hprint")
    with s.at("R"):                                                                                        # 右墙：价目木札、包袱布
        a.b(1.10, 3.30, -.03, 0, 2.02, 2.08, "#4E3A2C", "wood", "k")
        for i in range(12):
            a.b(1.16 + i * .178, 1.30 + i * .178, -.028, -.004, 1.38, 2.02, ("#D9B983", "#CDA96E")[i % 2], "wood", "k", .03)
            for q in range(5):
                a.b(1.195 + i * .178, 1.265 + i * .178, -.030, -.028, 1.88 - q * .095, 1.93 - q * .095, "#2E2826" if (i * 3 + q) % 7 else "#8E2F24", "paint", "k", 0)
        for i, k in enumerate(("k_asa", "k_nami", "k_ichi")):
            framed(a, k, 3.65, 4.15, 1.05 + i * .56, 1.52 + i * .56, "#4E3A2C")
    bench(s, s.x1 - .42, s.x1 - .05, -3.35, -2.05, .42, "#6B4C36", "#8E2F24", pi)

    def gifts(a, x0, x1, z):
        for i, u in enumerate(np.arange(x0 + .16, x1 - .12, .34)):
            if i % 3 == 1:
                a.put(K.lathe([(.05, 0), (.075, .06), (.04, .16), (.05, .20)], 9).move(u, -.17, z), "paint", ("#33566F", "#8E2F24")[i // 3 % 2], 0, smooth=True), R.flowers(a, u, -.17, z + .18, 6, .10, .24, ("#E9A0AE", "#F6EFE0"), .04)
            else:
                c = ("#8E2F24", "#F1E9D2", "#6E7F4E", "#33485F")[i % 4]
                a.b(u - .13, u + .13, -.27, -.07, z, z + .09, c, "paint", "b", .03, .4), a.b(u - .015, u + .015, -.272, -.068, z, z + .093, "#D9B45C", "cloth", "b", 0)
    s.ledge(gifts, "#6B4C36", .30)
    for x, y in ((.9, -2.4), (1.1, -.9), (-1.2, -.6)):
        pendant(s, x, y, "enamel", .66, "#4E3A2C", 5)
    plant(s, s.x1 - .28, .50, .14, .7, "#4E5A54")


def inL(s):
    """理容サトウ：两张白搪瓷理发椅，长镜台，蒸汽毛巾箱，等位的长椅和漫画架。"""
    a, r = s.a, s.a.rng
    s.floor("check", ("#EDEBE2", "#3E4A56"), .36), s.ceil("white", "#F1EFE6", "#DDE3E4")
    for k in "BFLR":
        s.wall(k, paint="#E6E9E4", dado="tile", dadoc="#C9D9E3", h=1.12, trim="#3F6C9A")
    y0, y1 = -1.75, 1.75                                                                                   # 左墙通长的镜台
    with s.at("L"):
        u0, u1 = y0 - s.y0, y1 - s.y0
        a.b(u0, u1, -.44, 0, FL + .10, FL + .78, "#DCE6EA", "paint", "k", 0), a.B(u0 - .03, u1 + .03, -.48, 0, FL + .78, FL + .83, "#F4F2EA", "paint", .014), a.b(u0 + .04, u1 - .04, -.40, 0, FL, FL + .10, "#3E4A56", "paint", "kt", 0)
        n = 7
        for i in range(n):
            a.slab(lerp(u0, u1, i / n) + .015, lerp(u0, u1, (i + 1) / n) - .015, -.455, -.44, FL + .14, FL + .74, "#F1F3EF", "paint", .012), a.b(lerp(u0, u1, (i + .82) / n) - .012, lerp(u0, u1, (i + .82) / n) + .012, -.475, -.455, FL + .56, FL + .64, STEEL, "metal", "", 0)
        for c in (.95, 2.65):
            mirror(a, c - .62, c + .62, 1.0, 2.05, 0, "#3F6C9A"), a.b(c - .60, c + .60, -.10, -.02, 2.10, 2.16, "#F4F2EA", "paint", "", 0), a.put(Q.litpiece(K.tube([(c - .55, -.06, 2.09), (c + .55, -.06, 2.09)], .022, 6)), "lit", "#FFF8E6", 0, smooth=True)
            bottles(a, c - .62, c - .24, -.12, FL + .83, .085, .20, .030, ("#2F5A8C", "#3F7F5A", "#8E2F24", "#D9A441"), "#FBF6EA", "#F4F2EA")
            a.put(K.lathe([(.035, 0), (.035, .10)], 8).move(c + .30, -.14, FL + .83), "paint", "#7FA0B8", 0, smooth=True)
            for q in range(5):
                a.b(c + .275 + .012 * q, c + .283 + .012 * q, -.15 + .006 * q, -.143 + .006 * q, FL + .88, FL + 1.04, ("#26221F", STEEL, "#8E2F24")[q % 3], "paint", "", 0)
            a.b(c + .42, c + .62, -.26, -.08, FL + .83, FL + .86, "#F6F4EC", "cloth", "b", 0)
            s.lamp(s.x0 + .35, s.y0 + c, 2.0, 2.8)
    basin(a, s.x0 + .25, s.y0 + 1.80, FL + .835, .42, .34, pi / 2)
    s.solid(s.x0, s.x0 + .48, y0, y1, .85)
    for y in (s.y0 + .95, s.y0 + 2.65):
        chairb(s, s.x0 + 1.32, y, pi, "#2F4F6E", STEEL, True)
    with s.at("B"):                                                                                        # 里墙：毛巾架、蒸汽箱、海报
        hb = [q for q in s.holes["B"] if q[4] == "win"]
        a.B(1.35, 2.05, -.42, -.02, FL + .92, FL + 1.34, "#D6DAD6", "metal", .03), a.b(1.42, 1.98, -.432, -.42, FL + .98, FL + 1.28, "#3E4A56", "paint", "k", 0), a.b(1.92, 1.95, -.46, -.43, FL + 1.04, FL + 1.22, STEEL, "metal", "", 0)
        shelf(a, 1.30, 2.95, (), .46, "#DCE6EA", "#DCE6EA", top=FL + .88, doors=.86)
        framed(a, "ad_cut", 3.35, 3.95, 1.42, 2.30, "#3F6C9A"), framed(a, "p_2", 4.20, 4.60, 1.50, 2.05, "#5A4030", mat=.03), framed(a, "p_5", 4.20, 4.60, 2.15, 2.62, "#3F6C9A", mat=.03)
        a.b(2.25, 2.95, -.09, 0, 1.40, 1.425, "#DCE6EA", "paint", "k", 0), bottles(a, 2.28, 2.92, -.05, 1.425, .085, .20, .030, ("#2F5A8C", "#3F7F5A", "#8E2F24", "#D9A441"), "#FBF6EA", "#F4F2EA")
        for j in range(3):
            for i in range(5 - j):
                a.put(K.lathe([(.048, 0), (.048, .22)], 8).turn(pi / 2, 0, 0).move(2.22 + (i + j * .5) * .105, -.08, FL + .975 + j * .088), "cloth", ("#F6F4EC", "#B9D0DE", "#F6F4EC", "#E9B8B0")[(i + j) % 4], 0, smooth=True)
    s.solid(s.x0 + 1.30, s.x0 + 2.95, s.y1 - .48, s.y1, .95)
    with s.at("R"):                                                                                        # 右墙：长椅、漫画架、海报
        framed(a, "ad_cut", 1.05, 1.55, 1.42, 2.16, "#3F6C9A"), framed(a, "p_0", 1.78, 2.14, 1.52, 2.02, "#5A4030", mat=.03), framed(a, "ad_cut", 2.36, 2.80, 1.45, 2.10, "#3F6C9A")
        clock(a, .55, 2.05, .19, "#3F6C9A"), H.flat(a, "v_L", 3.02, 3.26, 1.35, 2.15, -.02)
        shelf(a, 3.45, 4.35, (FL + .10, FL + .44, FL + .78), .26, "#8A6A4C", "#C9B48C", top=FL + 1.10)
        for j, z in enumerate((.10, .44, .78)):
            books(a, 3.50, 4.30, -.07, FL + z, .24, ("books1", "books2", "books3")[j], .1 * j, .15)
    s.solid(s.x1 - .28, s.x1, s.y1 - 4.35, s.y1 - 3.45, 1.1)
    bench(s, s.x1 - .52, s.x1 - .06, s.y1 - 2.85, s.y1 - 1.05, .42, "#C9CCC8", "#2F4F6E", pi)
    x, y, z = s.x1 - .20, s.y1 - .30, FL + .2                                                              # 墙角立着的旧三色灯
    a.put(K.lathe([(.14, 0), (.14, .06), (.09, .10)], 12).move(x, y, FL), "metal", STEEL, 0, smooth=True)
    n = 12
    g = np.linspace(-pi, pi, n + 1)
    pc = K.Piece([(x + .085 * sin(q), y - .085 * cos(q), FL + zz) for zz in (.10, .95) for q in g], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
    pc.uv = H.PRINT.uv("pole", np.array([q for i in range(n) for q in ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))]))
    a.put(pc, "hlit", "#FFFFFF", 0, smooth=True, occ=.1), a.put(K.lathe([(.09, .95), (.12, .97), (.12, 1.04), (.06, 1.08), (.001, 1.09)], 12).move(x, y, FL), "metal", STEEL, 0, smooth=True)
    s.solid(x - .14, x + .14, y - .14, y + .14, 1.1)
    register(a, s.x0 + 2.72, s.y1 - .24, FL + .925, 0, "#2F5A8C")
    standing(s, s.x0 + 2.05, .42, pi)
    plant(s, s.x0 + .30, s.y0 + .34, .15, .8, "#3F6C9A")
    for x, y in ((-.9, -.8), (1.2, -.2)):
        pendant(s, x, y, "globe", .5, reach=5.5)
    s.put("FanOld", s.x0 + 3.45, s.y1 - .35, 20)


BACK = dict(HonA=(-2.80, 1.1), HonB=(2.15, 1.1), HonC=(-3.05, 1.1), HonD=(-2.35, 1.1), HonE=(-1.95, 1.1), HonF=(2.42, 1.0), HonG=(-2.75, 1.1), HonI=(2.25, 1.1), HonJ=(-2.50, 1.1), HonK=(-2.45, 1.1))
FNS = {"Hon" + c: globals()["in" + c] for c in "ABCDEFGHIJKL"}
WHO = dict(HonA="GrandpaM", HonB="Mother", HonC="WeaverF", HonD="GrandpaM", HonE="CookM", HonF="OfficeM", HonG="GrandpaM", HonH="GrandmaF", HonI="OfficeF", HonJ="Mother", HonK="GrandmaF", HonL="CookM")
HELLO = dict(HonA="「慢慢看。这一屋子的钟，只有落地那座是准的。」", HonB="「先坐，头发湿一湿再剪。」", HonC="「都是甲斐绢，摸摸看，凉的。」", HonD="「要什么钉子？抽屉上都写着呢。」", HonE="「吧台还是卡座？咖啡现煮，要等一会儿。」", HonF="「要拍照就坐到布景前头去，下巴收一点。」",
             HonG="「站着喝一杯再走？今天开了桶新酒。」", HonH="「门没锁，就是没客人。喜欢就试试。」", HonI="「哪里不舒服？甘草、桂皮都是今年的。」", HonJ="「脚放上来量一量，鞋不能将就。」", HonK="「樱饼刚蒸好，那边茶席空着。」", HonL="「剪短一点？椅子转过去坐。」")


def build(coll, names):
    """盖店堂 → {名: Shop}。"""
    P, out = H.plans(), {}
    H.HD = True
    for i, (n, fn) in enumerate(FNS.items()):
        if n not in names:
            continue
        x, w = BACK.get(n, (None, 1.1))
        s = out[n] = Shop(n, P[n], 1900 + 7 * i, x, w)
        fn(s)
        pos = (i * 14.0, 0, 0)
        ob = s.a.done(coll, pos, None, occ=.75)
        for j, c in enumerate(s.cols):
            T.put_col(coll, "SET_" + n, j + 1, pos, *c)
        for j, (sx, sy, sz, w_) in enumerate(s.seats):
            T.mark(coll, "seat_%s_%d" % (n, j), A3(*pos) + (sx, sy, sz), w_, of=n)
        for j, (lx, ly, lz, rr) in enumerate(s.lamps):
            T.mark(coll, "lantern_%s_%d" % (n, j), A3(*pos) + (lx, ly, lz), 0.0, of=n, reach=rr)
        T.mark(coll, "staff_%s" % n, A3(*pos) + (s.staff[0], s.staff[1], FL), s.staff[2], of=n)
        b, t = s.noren(), s.a.tris
        if b is not None:
            b.done(coll, (i * 14.0, 6.0, 0), None, occ=0)
        print("  %-6s 三角 %6d  碰撞 %2d  座 %d  灯 %d" % (n, t, len(s.cols), len(s.seats), len(s.lamps)), flush=True)
    return out


def plan_json(done):
    """户型和布置写进 rooms.json 的 plan：店堂用 SET_<店名>，里屋照旧用通用家具。"""
    path = WEB + "/roam/rooms.json"
    doc = json.load(open(path, encoding="utf-8"))
    r = lambda *v: [round(float(q), 2) for q in v]
    for n, s in done.items():
        o = s.o
        a, b, c, d = o.x0 + .1, o.x1 - .1, o.y0 + .1, o.y1 - .1
        if s.deep:
            m = round((a + b) / 2, 2)
            left = s.back < m
            plan = dict(rooms=[["shop", *r(a, c, b, 1.0)], ["tatami", *r(a, 1.0, m, d)], ["kitchen", *r(m, 1.0, b, d)]],
                        ways=[["shop", "tatami" if left else "kitchen", *r(s.back, s.bw), "noren"], ["tatami", "kitchen", *r(2.55, 1.0), "fusuma"]])
        else:
            plan = dict(rooms=[["shop", *r(a, c, b, d)]], ways=[])
        doc[n]["plan"] = dict(plan, tall=TOP - FL, set="jhon_in", who=WHO[n], hello=HELLO[n], put=s.puts)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as h:
        json.dump(doc, h, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def borrow(name, coll, at, turn):
    """检查图用：从导出的 rooms 包里把一件家具读回来。"""
    doc = json.load(open(X.OUT + "/rooms.json", encoding="utf-8"))
    raw = open(X.OUT + "/" + doc["bin"], "rb").read()
    for p in next(o for o in doc["objects"] if o["name"] == name)["parts"]:
        get = lambda k, t, n: np.frombuffer(raw, t, n, p[k])
        lo, hi, ul, uh = (np.array(p[k]) for k in ("min", "max", "uvmin", "uvmax"))
        P = lo + get("position", "<u2", p["v"] * 3).reshape(-1, 3) / 65535 * (hi - lo)
        U = ul + get("uv", "<u2", p["v"] * 2).reshape(-1, 2) / 65535 * (uh - ul)
        C = (get("col", "u1", p["v"] * 4).reshape(-1, 4) / 255) ** 2 * 4
        I = get("index", "<u2" if p["it"] == "u16" else "<u4", p["n"]).astype(int)
        me = bpy.data.meshes.new("BORROW")
        me.from_pydata(P.tolist(), [], I.reshape(-1, 3).tolist())
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U[I].astype(np.float32).ravel())
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[C[:, :3], np.ones(len(C))].astype(np.float32).ravel())
        m = bpy.data.materials.get("SHOT_" + p["mat"])
        if m is None:
            spec_ = doc["materials"][p["mat"]]
            m = K.mat_paint("SHOT_" + p["mat"], *K.tex(spec_["tex"]), tuple(spec_["span"]) if isinstance(spec_["span"], list) else spec_["span"])
        me.materials.append(m)
        ob = bpy.data.objects.new("BORROW_" + name, me)
        ob.location, ob.rotation_euler = at, (0, 0, math.radians(turn))
        coll.objects.link(ob)


def rooms_items(coll, done):
    """检查图用：把 plan.put 里从 rooms 包借的家具也摆进来。"""
    for i, n in enumerate(FNS):
        for q in done[n].puts if n in done else ():
            borrow(q[0], coll, (i * 14.0 + q[1], q[2], FL + q[4]), q[3])


def check(done):
    """过道够不够宽：店堂里每十厘米一格，离家具半米以内的不算能走，从门口漫出去，看到得了柜台、座位、里屋门没有。"""
    for n, s in done.items():
        S_ = .1
        nx, ny = int(s.W / S_), int(s.L / S_)
        gx, gy = s.x0 + (np.arange(nx) + .5) * S_, s.y0 + (np.arange(ny) + .5) * S_
        X_, Y_ = np.meshgrid(gx, gy, indexing="ij")
        for pad in (.60, .55, .42):
            ok = np.ones((nx, ny), bool)
            for x0, x1, y0, y1, z0, z1 in s.cols:
                if z0 < FL + 1.5 and z1 > FL + .35:
                    ok &= np.hypot(np.maximum(np.maximum(x0 - X_, X_ - x1), 0), np.maximum(np.maximum(y0 - Y_, Y_ - y1), 0)) > pad
            wall = np.minimum(np.minimum(X_ - s.x0, s.x1 - X_), np.minimum(Y_ - s.y0, s.y1 - Y_)) > min(pad, .3)
            free = ok & wall
            i, j = int((s.door - s.x0) / S_), int(.45 / S_)
            seen, todo = np.zeros_like(free), [(i, j)]
            while todo:
                a, b = todo.pop()
                if 0 <= a < nx and 0 <= b < ny and free[a, b] and not seen[a, b]:
                    seen[a, b] = True
                    todo += [(a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)]
            back = s.back is None or seen[np.abs(gx - s.back) < .35][:, gy > s.y1 - .7].any()
            st = np.hypot(X_ - s.staff[0], Y_ - s.staff[1])[seen].min() if seen.any() else 9
            print("  %s 过道 %.1f 米：能走 %4.1f 平米，到里屋门 %s，离店主最近 %.2f" % (n, pad * 2, seen.sum() * S_ * S_, bool(back), st), flush=True)


VIEW = dict(in_=lambda s: ((s.door, s.y0 + .35, 1.62), ((s.x0 + s.x1) / 2 - (s.door - (s.x0 + s.x1) / 2) * .6, s.y1, 1.25), 19), L=lambda s: ((s.x1 - .5, s.y0 + .5, 1.65), (s.x0, s.y1 - 1.2, 1.15), 19), R=lambda s: ((s.x0 + .7, s.y0 + .6, 1.65), (s.x1, s.y1 - 1.4, 1.15), 19),
            F=lambda s: ((s.staff[0], min(s.staff[1], s.y1 - .3), 1.65), (s.door * .5, s.y0, 1.1), 19), T=lambda s: ((s.staff[0], s.y0 + .8, 2.7), (0, s.y1 - .6, .6), 17))


def look(coll, done):
    for m in bpy.data.materials:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    for ob in coll.objects:
        ob.hide_render = ob.name.startswith(("COL_", "WALK_"))
    lamps = []
    for i, n in enumerate(FNS):
        if n not in done:
            continue
        s, o = done[n], A3(i * 14.0, 0, 0)
        nor = bpy.data.objects.get("NOREN_" + n)
        if nor:
            nor.location = tuple(o + (s.back, s.y1 + .03, FL + 2.0))
        for v in os.environ.get("M16_VIEW", "in_").split(","):
            eye, to, lens = VIEW[v](s)
            K.shoot("%s/%s_%s.png" % (SHOT, n, v), tuple(o + eye), tuple(o + to), lens, (1200, 750), 12)


def main():
    for m in [m for m in bpy.data.materials if m.name.startswith(("MAT_M8_S", "MAT_M16_"))]:
        bpy.data.materials.remove(m)
    K.stage(floor=None)
    Q.M = T.M = Mats()
    if "tex" in K.argv():
        return
    coll = K.ensure_coll("AST_M16_jhon_in")
    done = build(coll, ONLY or list(FNS))
    check(done)
    if not ONLY:
        H.write("jhon_in", coll)
        path = os.path.join(X.OUT, "jhon_in.json")
        doc = json.load(open(path, encoding="utf-8"))
        for m in doc["materials"].values():                                                                # 屋里不积雪（pack.js 的 CAPS 按包名写死，这里直接写进材质）
            m["cap"] = 0
        with open(path + ".tmp", "w", encoding="utf-8") as h:
            json.dump(doc, h, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".tmp", path)
        plan_json(done)
    if SHOT:
        rooms_items(coll, done)
        look(coll, done)


if __name__ == "__main__":
    main()
