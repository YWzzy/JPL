"""《风过青湾》M12 搁浅的「布鲁威斯号」BLUEWAYS（山东荣成马栏湾）→ 资产包 wreck；另有岸边的礁石。

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 --python m12_wreck.py
调试：M12_SHOT=<目录> 出检查图；M12_VIEWS=side,bow,… 选机位；M12_ONLY=ship,rocks 只建一部分（不导出）。

查实的：IMO 9153111，1998 年三井造船建，散货船，总长 189.8 米、型宽 31 米，46658 载重吨，五舱、四台 30 吨吊机；2022 年 9 月台风里走锚搁浅。
型深 16.5 米、满载吃水线 11.6 米按同型船取；吊机、上层建筑、桅杆的位置和高度，按岸上与航拍照片量比例得来，不是图纸。照片只看比例和颜色，没有当贴图。
约定：Z 朝上、米；原点在船中的龙骨底，船头朝 −Y，左舷 +X、右舷 −X。船是正着建的，首尾倾和横倾由页面摆放时加（roam/wreck.js）。
代码里的 d 是离船尾的距离：d=0 尾封板，d=189.8 船首尖；Y(d) 换成坐标。
"""
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, PG, X, B6 = K.load("m5_town"), K.load("m5_pagoda"), K.load("m4_export"), K.load("m6_boats")

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
bar, rod, box, cbox = T.bar, T.rod, T.box, T.cbox
SHOT, ONLY = os.environ.get("M12_SHOT", ""), [q for q in os.environ.get("M12_ONLY", "").split(",") if q]
QUICK = os.environ.get("M12_QUICK")                                               # 只看形状：不烘遮蔽
SIDES = (-1, 1)
LOA, HB, DECK, LINE = 189.8, 15.5, 16.5, 11.6                                     # 总长、半宽、主甲板高、黑红漆分界
CANVAS = (104.0, 52.0)                                                            # 船壳贴图的画布（米）：下面一行画后半条船，上面一行画前半条
CRANES = (55.5, 84.5, 113.7, 143.4)
JIB = (4.95, 28.6)                                                                # 吊臂往旁边偏多少：臂梢从对面那台的平台外侧过去，不穿栏杆
HATCH = ((31.8, 52.2), (58.9, 81.1), (87.9, 110.3), (117.1, 140.0), (146.8, 163.8))
RAILS = (2.2, 8, 16, 24, 36, 60, 85, 110, 135, 151, 156)                         # 主甲板舷边栏杆的转折点
Y = lambda d: LOA / 2 - np.asarray(d, float)
ip = np.interp


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ============================================================================ 船型
def sheer(d):
    """舷顶高：主甲板一路平着，艏楼前那段舷墙斜着抬上去，再往船头翘。"""
    d = np.asarray(d, float)
    return DECK + 3.1 * sm(153, 165, d) + 2.2 * np.clip((d - 165) / 24.8, 0, 1) ** 1.6


def fdeck(d):
    return 18.6 + 1.0 * np.clip((np.asarray(d, float) - 165) / 24.8, 0, 1) ** 1.6


def stem(z):
    return ip(z, [0, 2, 6, 9, 10.5, 12, 14, 16.5, 19.3, 21.8], [175, 179, 181, 181, 181.2, 181.9, 183.2, 185.2, 187.6, 189.8])


def fore(z):
    """船最前端：艏柱，水下接一只球鼻。"""
    s, q = stem(z), 1 - ((np.asarray(z, float) - 4.9) / 4.3) ** 2
    t = np.where(q > 0, 180.5 + 9.1 * np.sqrt(np.maximum(q, 0)), 0) - s
    return s + 0.5 * (t + np.sqrt(t * t + 1.2))


def aft(z):
    return ip(z, [0, 1.5, 3.4, 5, 6.6, 7.6, 8.6, 9.6, 10.5, 12, 14], [16, 14.5, 12.5, 13.5, 13.5, 10, 6.5, 3.4, 1.4, .4, 0])


STERN = ([0, 7.4, 8.4, 9.4, 10.5, 12, 14, 17], [.4, .4, 2.4, 6.5, 10, 12.2, 13.2, 13.7])


def half(d, z):
    """离船尾 d、高 z 处的半宽。"""
    d, z = np.broadcast_arrays(np.asarray(d, float), np.asarray(z, float))
    R, k = 1.7, [0, 6, 12, 22]
    mid = np.where(z < R, HB - R + np.sqrt(np.maximum(R * R - (R - np.minimum(z, R)) ** 2, 0)), HB)
    s0, s1 = ip(z, k, [126, 133, 139, 150]), stem(z)
    s = np.clip((d - s0) / (s1 - s0), 0, 1)
    b = mid * np.maximum(1 - s ** ip(z, k, [1.8, 2.0, 2.3, 2.8]), 0) ** ip(z, k, [1.15, .95, .78, .62])
    u = np.clip((d - 170) / np.maximum(fore(z) - 170, 1), 0, 1)
    bb = 2.75 * np.sqrt(np.maximum(1 - ((z - 4.5) / 4.4) ** 2, 0)) * np.maximum(1 - u ** 2.6, 0) ** .55 * sm(165, 176, d)
    b = (b ** 3 + bb ** 3) ** (1 / 3)
    e, r0, be = aft(z), ip(z, [0, 6, 10, 14, 17], [66, 60, 46, 30, 22]), ip(z, *STERN)
    s, k = np.clip((r0 - d) / (r0 - e), 0, 1), [0, 8, 14]
    return np.where(d < r0, be + (b - be) * np.maximum(1 - s ** ip(z, k, [1.5, 1.9, 2.4]), 0) ** ip(z, k, [1.25, 1.0, .8]), b)


def station(D, z):
    """把 0…189.8 的均匀站位拉到这个高度真正的首尾之间；中段不动。"""
    return np.where(D < 60, aft(z) + (60 - aft(z)) * D / 60, np.where(D > 125, 125 + (fore(z) - 125) * (D - 125) / (LOA - 125), D))


def hull_grid(lite=False):
    n = (12, 6, 16) if lite else (30, 14, 44)
    D = np.unique(np.r_[60 * np.linspace(0, 1, n[0]) ** 1.35, np.linspace(60, 125, n[1]), 95, 125 + (LOA - 125) * (1 - (1 - np.linspace(0, 1, n[2])) ** 1.45)])
    zs = [0, .6, 1.7, 4.4, 7.0, 8.4, 10, LINE] if lite else [0, .2, .6, 1.1, 1.7, 2.6, 3.5, 4.4, 5.3, 6.2, 7.0, 7.6, 8.2, 8.8, 9.4, 10, 10.7, LINE]
    rows = [(station(D, np.full(len(D), z)), np.full(len(D), float(z))) for z in zs]
    for q in ([.5, 1] if lite else [.18, .38, .58, .78, .91, 1]):
        d = station(D, np.full(len(D), LINE + q * (DECK - LINE)))
        for _ in range(8):
            z = LINE + q * (sheer(d) - LINE)
            d = station(D, z)
        rows.append((d, z))
    return D, np.array([r[0] for r in rows]), np.array([r[1] for r in rows])


def hull(a, lite=False):
    D, d, z = hull_grid(lite)
    b, m = half(d, z), int(np.argmin(abs(D - 95)))
    b[:, -1] = 0.0
    P = np.stack([b, Y(d), z], 2)
    arc = np.r_["1", np.zeros((len(z), 1)), np.cumsum(np.linalg.norm(np.diff(P[..., :2], axis=1), axis=2), 1)]
    arc -= arc[:, m:m + 1]
    dent = np.random.default_rng(5).normal(0, .018, b.shape) * (0 if lite else 1) * sm(0, 1.7, z) * sm(LOA - 2, LOA - 30, d) * sm(0, 6, d)     # 老船壳板一格格瘪进去
    for s in SIDES:
        for lo, hi, u, v in ((0, m + 1, 102 + arc, .5 + z), (m, len(D), 2 + arc, 26.5 + z)):
            G = P[:, lo:hi] * A3(s, 1, 1)
            G[..., 0] += s * dent[:, lo:hi] * (G[..., 0] != 0)
            p = B6.grid(G, np.stack([u, v], 2)[:, lo:hi])
            a.put(p if s < 0 else B6.flip(p), "hull", "#FFFFFF", 0, smooth=True, occ=.55)
    e = np.array([P[0] * A3(-1, 1, 1), P[0] * A3(-.4, 1, 1), P[0] * A3(.4, 1, 1), P[0]])                                             # 船底
    a.put(B6.facing(B6.grid(e, np.stack([8 + .4 * d[0] * np.ones((4, 1)), .8 + .05 * (e[..., 0] + 20)], 2)), (0, 0, -1)), "hull", "#D8D2C8", 0, occ=.5)
    i = np.where(z[:, 0] >= 7.4)[0]                                                                                                 # 尾封板，中间微微外鼓
    x = np.linspace(-1, 1, 5 if lite else 11)
    G = np.array([np.stack([x * b[k, 0], P[k, 0, 1] + .45 * (1 - x * x) * sm(9, 12, z[k, 0]), np.full(len(x), z[k, 0])], 1) for k in i])
    a.put(B6.facing(B6.grid(G, np.stack([72 + G[..., 0], 26.5 + G[..., 2]], 2)), (0, 1, 0)), "hull", "#FFFFFF", 0, smooth=True, occ=.4)
    G = P[: i[0] + 1, :1] * np.array([[-1, 1, 1], [1, 1, 1]])                                                                         # 舵前面那道窄的尾柱也封上，不然从水里看得见船舱
    a.put(B6.facing(B6.grid(G, np.stack([72 + G[..., 0], 26.5 + G[..., 2]], 2)), (0, 1, 0)), "hull", "#D8D2C8", 0, occ=.5)


def on_hull(s, d, z, off=.05):
    """船壳上的一点，沿外法线抬起 off。s=-1 右舷，1 左舷。"""
    d, z = np.asarray(d, float), np.asarray(z, float)
    b, e = half(d, z), .15
    n = unit(np.stack([np.ones_like(b), (half(d + e, z) - half(d - e, z)) / (2 * e), -(half(d, z + e) - half(d, z - e)) / (2 * e)], -1))
    return (np.stack([b, Y(d), z], -1) + n * off) * A3(s, 1, 1)


# ============================================================================ 贴图
def tex_hull():
    """船壳：上黑下红，老漆一片片剥落露出底漆和锈，从甲板边往下流。照右舷的实拍定剥落的位置：船中一段最厉害，首尾还算完整。"""
    def paint():
        p, r = K.Painter("TEX_M12_Wreck_Hull", (4096, 2048), CANVAS[0], "#232A34", tile=False, seed=1201), np.random.default_rng(12)
        rows = ((102.0 - 95.0, .5), (2.0 - 95.0, 26.5))                                                                           # d → 画布 x，z → 画布 y
        zof = lambda y: np.where(y < 26, y - .5, y - 26.5)
        dof = lambda x, y: np.where(y < 26, x - rows[0][0], x - rows[1][0])
        W, H = CANVAS

        def put(d, z, L, Wd, col, ang=pi / 2, brush="dry", jit=.035, grain=.16, da=.05, flip=False):
            d, z = np.atleast_1d(np.asarray(d, float)), np.atleast_1d(np.asarray(z, float))
            for (dx, dy), pick in ((rows[0], d < 98), (rows[1], d > 92)):                                                        # 船中接头两边各多画几米，接得上
                if pick.any():
                    p.strokes(int(pick.sum()), L if isinstance(L, tuple) else (L * .9, L * 1.1), Wd if isinstance(Wd, tuple) else (Wd * .9, Wd * 1.1), [col] if isinstance(col, str) else col,
                              xy=np.stack([d[pick] + dx, z[pick] + dy], 1), ang=(ang, da), brush=brush, jit=jit, grain=grain, flip=flip, brk=(.32, .68))
        black, red = ["#1F2630", "#27303B", "#2B333D", "#1A2029", "#323A43", "#242C38"], ["#BC5E40", "#C4684A", "#CA7152", "#B25539", "#BE6143", "#CC7A5C"]
        for y0 in (0.0, 26.0):                                                                                                    # 先把底色铺满，后面的笔触才不会漏底
            T.fill(p, 0, y0, W, y0 + .5 + LINE - .2, ["#BE5E40", "#C46646", "#B8573A"], n=22, over=1.02)
            T.fill(p, 0, y0 + .5 + LINE - .2, W, y0 + 26, black[:3], n=20, over=1.02)
        p.strokes(2600, (1.6, 5.0), (.5, 1.3), black, brk=(.36, .64), ang=(0, .05), mask=lambda x, y: (zof(y) > LINE + .55) * 1.0)
        p.strokes(1500, (1.0, 3.4), (.25, .8), ["#2E3742", "#1C232D", "#38414A", "#222A36"], ang=(pi / 2, .04), brush="dry", brk=(.34, .66), mask=lambda x, y: (zof(y) > LINE + 1.6) * .8)
        p.strokes(3400, (1.4, 4.6), (.45, 1.2), red, brk=(.36, .64), ang=(0, .06), mask=lambda x, y: (zof(y) < LINE - .75) * 1.0)
        p.strokes(1500, (.8, 3.2), (.18, .7), ["#D38264", "#AA4C32", "#C87052", "#A0462F", "#D88E72"], ang=(pi / 2, .05), brush="dry", brk=(.34, .66), mask=lambda x, y: (zof(y) < LINE - 1.6) * .75)
        for q in np.arange(1.0, LOA, 1.7):                                                                                        # 分界线：贴着尺子的一排短笔
            put(q + r.uniform(-.2, .2), LINE - .30, 2.2, .62, red, 0, "flat", da=.004)
        n = 900                                                                                                                   # 常年泡水的那截发暗发绿
        put(r.uniform(0, LOA, n), 6.4 * r.random(n) ** 1.3, (1.2, 3.8), (.35, .9), ["#7E3E2E", "#6B3A2C", "#5F4634", "#8A4836", "#55503A", "#4E5638"], 0, "dry")
        put(r.uniform(0, LOA, 420), r.uniform(5.2, 8.2, 420), (1.5, 5), (.10, .30), ["#8C4332", "#7A3B2B", "#A65A44"], 0, "dry", da=.01)
        for z in (2.4, 4.8, 7.2, 9.4, 13.9):                                                                                      # 板缝：横的长、竖的隔十米半
            q = np.arange(2, LOA, 5.0)
            put(q, np.full(len(q), z), 5.2, .055, "#1A2028" if z > LINE else "#833726", 0, "line", da=.001)
        for q in np.arange(4.5, LOA - 6, 10.5):
            put(q, 14.0, 4.6, .055, "#171C24", pi / 2, "line", da=.001)
            put(q, 6.0, 10.6, .055, "#813626", pi / 2, "line", da=.001)
        q = np.arange(9, 172, 2.62)                                                                                               # 一档档肋骨把壳板撑出明暗
        put(q, np.full(len(q), 14.0), 4.2, .55, ["#303945", "#2D3641"], pi / 2, "dry")
        put(q + .5, np.full(len(q), 8.6), 4.6, .5, ["#CC7656", "#C66E4E"], pi / 2, "dry")

        cream, ochre, rust = ["#DCD6C4", "#E7E1D1", "#CDC4AE", "#D2CCBA"], ["#C39B58", "#B0803F", "#CBA76C", "#A9743A"], ["#8C4B2A", "#74402A", "#A05A32", "#633524"]
        heavy = lambda d: .10 + .90 * sm(26, 42, d) * (1 - sm(128, 152, d))
        n = 520                                                                                                                   # 船中一段先整片发灰
        d = r.uniform(24, 156, n)
        d = d[r.random(n) < heavy(d)]
        put(d, r.uniform(12.6, 16.2, len(d)), (.7, 2.8), (.10, .42), ["#4A5257", "#56595A", "#5E5A54", "#424A51", "#6A6258"], brush="dry", da=.04)
        for _ in range(95):                                                                                                       # 一丛丛的锈，疏密、长短都不一样，有的挂在甲板边，有的从半腰开始
            d0 = r.uniform(6, 166)
            if r.random() > heavy(d0):
                continue
            w, drop, top = r.uniform(.25, 1.0) ** 2 * 4.2 + .2, r.uniform(.7, 4.3), 16.45 if r.random() < .6 else r.uniform(13.8, 16.2)
            m = int(3 + w * 5 * r.uniform(.4, 1.2))
            ll = np.clip(drop * r.uniform(.2, 1.1, m) ** 1.4, .3, top - LINE + .8)
            tone = rust if r.random() < .62 else ochre
            for q, l in zip(d0 + r.normal(0, w * .45, m), ll):
                put(q, top - l / 2, l, r.uniform(.07, .34), tone, brush="dry" if r.random() < .6 else "leaf", da=.02)
        for _ in range(64):                                                                                                       # 白的底漆：小片居多，边缘毛糙
            d0 = r.uniform(30, 154)
            if r.random() > heavy(d0):
                continue
            w, h, z0 = r.uniform(.3, 1.0) ** 2 * 2.4 + .15, r.uniform(.5, 2.2), r.uniform(12.6, 15.9)
            k = int(4 + w * 9)
            q, u = d0 + r.normal(0, w * .5, k), z0 + r.normal(0, h * .32, k)
            put(q, u - .2, (.5, 1.8), (.10, .36), ochre + rust[:1], brush="dry", da=.06)
            put(q[: int(k * .8)], u[: int(k * .8)], (.3, 1.5), (.07, .32), cream, brush="dry", da=.08)
        for d0, z0, w, h, k in ((131, 14.0, 2.9, 1.2, 90), (138.8, 14.4, 2.6, .9, 64), (110, 13.5, 2.1, 1.3, 60), (100.5, 13.3, 1.5, 1.4, 44), (72, 13.9, 2.6, 1.4, 74), (60, 14.5, 1.8, 1.0, 44), (46, 13.8, 2.2, 1.3, 52), (90, 14.7, 1.9, .8, 40), (120.5, 15.0, 1.6, .6, 30)):
            q, u = d0 + r.normal(0, w * .55, k), z0 + r.normal(0, h * .5, k)                                                       # 照片上最大的几块白斑
            put(q, u - .35, (.8, 2.6), (.16, .55), rust[:3] + ochre, brush="dry", da=.05)
            put(q[: int(k * .85)], u[: int(k * .85)], (.4, 1.9), (.12, .55), cream, brush="dry", da=.10)
            put(q[: int(k * .3)], u[: int(k * .3)] + .2, (.3, 1.0), (.18, .50), cream[:2], 0, "flat", da=.5)
            put(q[int(k * .6):], u[int(k * .6):] - .8, (.6, 2.0), (.04, .16), ochre, brush="leaf", da=.03)
        n = 300                                                                                                                   # 流下来的锈，长长短短
        d = r.uniform(3, 186, n)
        d = d[r.random(n) < .30 + .70 * heavy(d)]
        l = r.uniform(.8, 5.4, len(d))
        for q, u in zip(d, l):
            put(q, 16.45 - u / 2 + max(0, float(sheer(q)) - DECK) * r.random(), u, r.uniform(.06, .22), rust[int(r.integers(4))], brush="leaf", da=.012)
        d = r.uniform(20, 172, 150)                                                                                               # 流过分界线，在红漆上拖黑
        l = r.uniform(.8, 4.2, len(d))
        put(d, LINE + .3 - l / 2, (.8, 3.6), (.08, .26), ["#5C2C22", "#4A2822", "#6E3526", "#3B2624"], brush="leaf", da=.015)
        put(np.r_[r.uniform(154, 166, 26)], r.uniform(9.6, 11.4, 26), (1.4, 3.6), (.10, .34), ["#3A2523", "#4C2A23"], brush="leaf", da=.02)
        put(r.uniform(8, 178, 120), r.uniform(7.5, 11.2, 120), (.3, 1.4), (.12, .5), ["#D59A80", "#D9A990", "#C98A6C"], 0, "dry", da=.4)
        put(13 + r.normal(0, .55, 44), r.uniform(8.4, 15.4, 44), (.7, 2.2), (.25, .7), ["#B9B6AC", "#A7A49A", "#CFCBBF"], brush="dry", da=.10)      # 船尾那道擦掉漆的白印
        for d0 in (5.5, 94.6, 176.5):                                                                                             # 水尺
            for z in np.arange(4.0, 12.4, .5):
                put(d0, z, .30, .10, "#E6E2D6", 0, "flat", jit=.01, da=0)
                put(d0 + .28, z + .06, .20, .09, "#E6E2D6", pi / 2, "flat", jit=.01, da=0)
        for (x0, z0), (x1, z1) in (((0, .9), (.55, .9)), ((0, .9), (0, .5)), ((0, .5), (.45, .48)), ((.45, .48), (.5, .1)), ((.5, .1), (0, 0))):    # 球鼻记号
            put(172.6 + (x0 + x1) / 2, 13.2 + (z0 + z1) / 2, math.hypot(x1 - x0, z1 - z0) + .1, .12, "#DAD5C6", math.atan2(z1 - z0, x1 - x0), "flat", da=0)
        return p.render()
    return K.tex("TEX_M12_Wreck_Hull", paint)


def tex_steel():
    """刷过白漆、灰漆的旧钢板：漆面一笔笔的，焊缝和小锈点往下流。6 米一格。"""
    def paint():
        p, r = K.Painter("TEX_M12_Wreck_Steel", 1024, 6.0, "#DCD9CF", seed=1202), np.random.default_rng(21)
        p.strokes(620, (.7, 2.2), (.22, .6), ["#E2DFD6", "#D6D3C9", "#DEDACE", "#D0CDC4", "#E6E3DA"], ang=(pi / 2, .08), jit=.012, grain=.05, brk=(.40, .60))
        p.strokes(260, (.4, 1.4), (.06, .2), ["#D2CDC0", "#D6D0C2", "#CEC9BC"], ang=(pi / 2, .03), brush="dry", jit=.015, grain=.06, brk=(.36, .60))
        for q in (.02, 2.02, 4.02):
            T.at(p, [(1.5, q), (4.5, q)], 3.2, .03, "#B9B5AA", 0, "line", da=0)
        for q in (1.1, 4.1):
            T.at(p, [(q, 1), (q, 3), (q, 5)], 2.1, .025, "#BDB9AE", pi / 2, "line", da=0)
        xy = r.uniform(0, 6, (11, 2))
        rust = ["#9A5E3A", "#8A4E30", "#AE7347", "#7A452E"]
        for x, y in xy:
            l = r.uniform(.2, 1.1)
            T.at(p, [(x, y - l / 2)], l, r.uniform(.03, .09), ["#C2A283", "#C9AD92", "#B9967A"], -pi / 2, "leaf", flip=False)
            k = int(r.integers(2, 6))
            T.at(p, np.array([x, y]) + r.normal(0, .06, (k, 2)), r.uniform(.05, .15), r.uniform(.04, .10), rust, r.uniform(0, 3), "dab")
        return p.render()
    return K.tex("TEX_M12_Wreck_Steel", paint)


def tex_rust():
    """锈透的甲板和舱盖：褐里带橙，残漆一片片。5 米一格。"""
    def paint():
        p = K.Painter("TEX_M12_Wreck_Rust", 1024, 5.0, "#94705A", seed=1203)
        q = dict(brk=(.40, .60))
        p.strokes(420, (1.0, 2.8), (.30, .75), ["#947059", "#98755E", "#8F6B55", "#9B7963", "#916E59"], ang=(0, .10), jit=.012, grain=.05, **q)
        p.strokes(150, (.5, 1.8), (.10, .34), ["#A58A76", "#AB927E", "#A18470"], ang=(0, .12), brush="dry", jit=.015, grain=.07, **q)
        p.strokes(120, (.4, 1.6), (.06, .22), ["#7F5B47", "#865F49", "#7A5644"], ang=(0, .12), brush="dry", jit=.015, grain=.05, **q)
        p.strokes(46, (.15, .55), (.05, .16), ["#A8704A", "#B07A52", "#9C6643"], ang=(0, .5), brush="dab", grain=.04, **q)
        return p.render()
    return K.tex("TEX_M12_Wreck_Rust", paint)


def tex_rock():
    """岸边礁石：暖褐，横着的层理，缝里发暗。画布 3 米，贴的时候缩到 1.8 米一格，走近了笔触才不显大。"""
    def paint():
        p, q = K.Painter("TEX_M12_Wreck_Rock", 1024, 3.0, "#AE9274", seed=1204), dict(brk=(.38, .62))
        p.strokes(420, (.7, 1.9), (.18, .46), ["#AE9274", "#B3987B", "#A98C6E", "#B89E82", "#A68A6D"], ang=(.10, .22), jit=.014, grain=.06, **q)
        p.strokes(130, (.4, 1.3), (.05, .16), ["#97795B", "#9D8063", "#927556"], ang=(.10, .16), brush="dry", jit=.015, grain=.05, **q)
        p.strokes(110, (.3, 1.0), (.06, .18), ["#C4AC91", "#CAB398", "#BFA68A"], ang=(.10, .25), brush="dry", jit=.015, grain=.06, **q)
        p.strokes(46, (.5, 1.6), (.015, .035), ["#7F654B", "#866B50"], ang=(.12, .14), brush="line", **q)
        return p.render()
    return K.tex("TEX_M12_Wreck_Rock", paint)


# 水线上下：退潮露出来的那截长满海草、藤壶，发黑发绿；刚被浪打湿的一圈更暗。按离海面多高算，船歪着也对
WET = ("float wl = P.z + (brk - .5) * 1.1 + sin(P.x * .21 + P.y * .17) * .16; base = mix(base, mix(vec3(.060, .085, .040), vec3(.105, .110, .060), step(.55, brk)), (1.0 - smoothstep(.55, 1.55, wl)) * .82);"
       " base *= 1.0 - .38 * (1.0 - smoothstep(.10, .55, wl)) * step(-.6, P.z);")


WET_ROCK = WET.replace("smoothstep(.55, 1.55, wl)) * .82", "smoothstep(-.15, .60, wl)) * .70").replace("step(.55, brk)", "smoothstep(.2, .8, brk)").replace("(brk - .5) * 1.1", "(brk - .5) * .5")                                # 礁石矮，海草只长到膝盖高


def mats():
    M = T.M = T.Mats()
    for k, (c, b), span, web in (("hull", tex_hull(), CANVAS, dict(body=WET)), ("steel", tex_steel(), 6.0, {}), ("rust", tex_rust(), 5.0, {}), ("rock", tex_rock(), 1.8, dict(body=WET_ROCK))):
        M.put(k, K.mat_paint("MAT_M12_Wreck_" + k.capitalize(), c, b, span), np.ones(3) if k == "hull" else K.mean_hex(c), dict(cap=.8, **web))
    T.LIT = tuple(k for k in T.LIT if k in M.idx)                                   # 别的脚本往里加过自己的材质名，这里没有的去掉
    M.idx["white"], M.base["white"] = M.idx["steel"], M.base["steel"]               # 借来的救生圈用白漆这个名字


# ============================================================================ 小件
WHITE, GREY, PALE, DARK, SOOT = "#E9E5D9", "#A3A7A6", "#B3B7B5", "#3A3E41", "#2B2D2F"
COAM, COVER, PLATE, RAIL = "#A9502F", "#B0A494", "#866753", "#7C4A38"


def blk(a, x0, x1, d0, d1, z0, z1, mat, col, bev=0.0, **kw):
    y0, y1 = float(Y(d1)), float(Y(d0))
    a.put(cbox(a.rng, x0, x1, y0, y1, z0, z1, bev) if bev else box(x0, x1, y0, y1, z0, z1, rng=a.rng), mat, col, kw.pop("j", .02), **kw)


def pane(a, c, n, w, h, col=SOOT, mat="steel", off=.03, j=.04):
    """竖直面上的一块平板：中心 c，朝 n。"""
    n = unit(A3(*n))
    r, u, c = np.cross((0, 0, 1), n) * w / 2, A3(0, 0, h / 2), A3(*c) + n * off
    a.put(K.Piece([c - r - u, c + r - u, c + r + u, c - r + u], [(0, 1, 2, 3)]).box_uv(a.rng), mat, col, j, occ=.3)


def window(a, c, n, w, h, sill=True):
    pane(a, c, n, w + .16, h + .16, "#8E8A7E", off=.02)
    pane(a, c, n, w, h, "#262B30" if a.rng.random() < .8 else "#4A5458", off=.035)
    if sill and a.rng.random() < .75:
        streak(a, A3(*c) + A3(0, 0, -h / 2 - .02), n, a.rng.uniform(.10, .30), a.rng.uniform(.5, 1.7))


def streak(a, c, n, w, h, col=None):
    """一笔往下流的锈：上宽下尖。"""
    n = unit(A3(*n))
    r, c, q = np.cross((0, 0, 1), n), A3(*c) + n * .045, a.rng.uniform(.75, 1.2, 4)
    V = [c + r * x * w + A3(0, 0, -y * h) for x, y in ((-.5 * q[0], .02), (-.42 * q[1], .35), (-.12, .78), (.06, 1.0), (.20 * q[2], .72), (.45 * q[3], .30), (.42, 0))]
    a.put(K.Piece(V, [tuple(range(7))]).box_uv(a.rng), "rust", col or a.rng.choice(["#A9693C", "#95552F", "#B97F4E", "#8A4A2C"]), .05, occ=.2)


def rail(a, P, h=1.05, step=1.6, mids=(.36, .68), col=RAIL, mat="rust", w=.05, gap=0.0):
    """锈栏杆。gap：断掉几成。"""
    P, up = [A3(*q) for q in P], A3(0, 0, 1)
    for p, q in zip(P[:-1], P[1:]):
        n = max(1, int(round(np.linalg.norm(q - p) / step)))
        on = a.rng.random(n) >= gap
        for i in range(n):
            u, v = p + (q - p) * i / n, p + (q - p) * (i + 1) / n
            if on[i] or on[i - 1]:
                t = u + A3(*a.rng.normal(0, .035 if gap else 0, 3))
                bar(a, u, t + up * h, w * 1.2, None, mat, col, up=(0, 1, 0))
            if on[i]:
                for m, k in [(1, w * 1.3)] + [(m, w * .8) for m in mids]:
                    bar(a, u + up * h * m, v + up * h * m, k, None, mat, col, caps=False)
    bar(a, P[-1], P[-1] + up * h, w * 1.2, None, mat, col, up=(0, 1, 0))


def ladder(a, p, q, w=.42, col=GREY, mat="steel", step=.34):
    p, q = A3(*p), A3(*q)
    s = A3(w / 2, 0, 0)
    for k in (-1, 1):
        bar(a, p + s * k, q + s * k, .05, None, mat, col, up=(0, 1, 0), caps=False)
    n = int(np.linalg.norm(q - p) / step)
    for i in range(1, n):
        c = p + (q - p) * i / n
        bar(a, c - s, c + s, .032, None, mat, col, caps=False)


def stair(a, p0, p1, w=.75, col="#8C8A80"):
    """铁楼梯：两条斜梁、踏步、扶手。"""
    p0, p1 = A3(*p0), A3(*p1)
    s = unit(np.cross(p1 - p0, (0, 0, 1))) * w / 2
    for k in (-1, 1):
        bar(a, p0 + s * k, p1 + s * k, .06, .20, "steel", col, caps=False)
        bar(a, p0 + s * k + (0, 0, .95), p1 + s * k + (0, 0, .95), .05, None, "rust", RAIL, caps=False)
        for q in (0, .5, 1):
            c = p0 + (p1 - p0) * q + s * k
            bar(a, c, c + (0, 0, .95), .05, None, "rust", RAIL, up=(0, 1, 0), caps=False)
    n = max(3, int(round(abs(p1[2] - p0[2]) / .20)))                                 # 一级二十厘米：再高，人还没踩上这一级，就被再上一级挡住了
    for i in range(n):
        c = p0 + (p1 - p0) * (i + .5) / n
        bar(a, c - s, c + s, .24, .03, "steel", col, caps=False)


def drum(a, c, r, L, col, axis="x", sides=14, mat="steel"):
    p = K.lathe([(.002, -L / 2), (r * .8, -L / 2), (r, -L / 2 + .06), (r, -L / 2 + .16), (r * .55, -L / 2 + .2), (r * .55, L / 2 - .2), (r, L / 2 - .16), (r, L / 2 - .06), (r * .8, L / 2), (.002, L / 2)], sides)
    a.put((p.turn(0, pi / 2, 0) if axis == "x" else p.turn(pi / 2, 0, 0) if axis == "y" else p).move(*c), mat, col, .03, smooth=True)


def cyl(a, x, d, z0, z1, r0, r1=None, col=GREY, mat="steel", sides=12, cap=True, smooth=True):
    r1 = r0 if r1 is None else r1
    a.put(K.lathe([(r0, z0), (r1, z1)] + ([(.002, z1)] if cap else []), sides).move(x, float(Y(d)), 0), mat, col, .02, smooth=smooth)


def bollard(a, x, d, z, s=1.0, col="#3F4344"):
    blk(a, x - .32 * s, x + .32 * s, d - .85 * s, d + .85 * s, z, z + .10, "rust", RAIL)
    for k in (-.5, .5):
        a.put(K.lathe([(.20 * s, 0), (.20 * s, .52 * s), (.27 * s, .58 * s), (.27 * s, .68 * s), (.002, .72 * s)], 9).move(x, float(Y(d + k * s)), z), "steel", col, .03, smooth=True)


def goose(a, x, d, z, h=1.1, r=.13, yaw=0.0, col="#9C8F80"):
    c = A3(x, float(Y(d)), z)
    f = A3(cos(yaw), sin(yaw), 0)
    rod(a, [c, c + (0, 0, h * .75), c + f * .12 + (0, 0, h * .95), c + f * .34 + (0, 0, h), c + f * .52 + (0, 0, h * .86)], [r, r, r, r, r * 1.35], "steel", col, 7, True)


def mushroom(a, x, d, z, r=.34, h=1.0, col=PALE):
    a.put(K.lathe([(r * .7, 0), (r * .7, h * .72), (r * 1.25, h * .74), (r * 1.2, h * .92), (r * .7, h), (.002, h * 1.02)], 11).move(x, float(Y(d)), z), "steel", col, .03, smooth=True)


def chain(a, P, r=.10, pitch=.52, col="#4A3A33"):
    """锚链：一节横一节竖。"""
    P = np.array(P, float)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = lambda q: np.array([np.interp(q, arc, P[:, i]) for i in range(3)])
    q0 = B6.donut(1.0, .30, 8, 4)
    for i in range(int(arc[-1] / pitch)):
        c, t = at((i + .5) * pitch), unit(at((i + .9) * pitch) - at((i + .1) * pitch))
        q = q0.copy()
        q.V = q.V * A3(pitch * .62, r * 1.6, pitch * .40)
        R = K.frame(t, (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0))
        q.turn(pi / 2 * (i % 2), 0, 0)
        a.put(q.turn(R).move(*c), "rust", col, .05, smooth=True, occ=.3)


# ============================================================================ 船名
GLYPH = dict(
    B=[[(0, 0), (0, 1), (.42, 1), (.56, .90), (.56, .64), (.42, .54), (0, .54)], [(.42, .54), (.60, .42), (.60, .12), (.44, 0), (0, 0)]], L=[[(0, 1), (0, 0), (.52, 0)]], U=[[(0, 1), (0, .16), (.14, 0), (.44, 0), (.58, .16), (.58, 1)]],
    E=[[(.54, 1), (0, 1), (0, 0), (.54, 0)], [(0, .53), (.44, .53)]], W=[[(0, 1), (.20, 0), (.42, .78), (.64, 0), (.84, 1)]], A=[[(0, 0), (.32, 1), (.64, 0)], [(.12, .34), (.52, .34)]], Y=[[(0, 1), (.32, .48), (.64, 1)], [(.32, .48), (.32, 0)]],
    S=[[(.56, .84), (.44, 1), (.14, 1), (0, .86), (0, .68), (.14, .55), (.44, .46), (.58, .32), (.58, .14), (.44, 0), (.14, 0), (0, .16)]], P=[[(0, 0), (0, 1), (.42, 1), (.57, .88), (.57, .60), (.42, .48), (0, .48)]], N=[[(0, 0), (0, 1), (.56, 0), (.56, 1)]], M=[[(0, 0), (0, 1), (.36, .30), (.72, 1), (.72, 0)]])


def lettering(a, text, h, gap, w, spot, col="#D9D4C6", fade=.10, slant=0.0):
    """焊在船壳上的字。spot(u, v) 把字面上的米数换成船壳上的点（已抬高）。"""
    x = 0.0
    for ch in text:
        for s in GLYPH[ch]:
            P = np.array(s, float) * h + A3(x, 0, 0)[:2]
            P[:, 0] += P[:, 1] * slant
            for p, q in zip(P[:-1], P[1:]):
                L = float(np.linalg.norm(q - p))
                t = (q - p) / L
                n, m = A3(-t[1], t[0], 0)[:2] * w / 2, max(1, int(L / .5))
                e = np.linspace(-w * .42, L + w * .42, m + 1)
                G = np.array([[spot(*(p + t * k + n * sg)) for k in e] for sg in (-1, 1)])
                p_ = B6.grid(G, np.zeros((2, m + 1, 2)))
                p_.box_uv(a.rng)
                yield p_, a.rng.random() < fade
        x += (max(q[0] for s in GLYPH[ch] for q in s) + gap) * h


def names(a):
    width = lambda t, h, g: sum((max(q[0] for s in GLYPH[c] for q in s) + g) * h for c in t) - g * h
    h, g = 1.55, .24
    L = width("BLUEWAYS", h, g)
    for s in SIDES:                                                               # 从舷外看都是从左往右读：右舷往船头写，左舷往船尾写
        d0 = 164.6 if s < 0 else 164.6 + L
        spot = lambda u, v: on_hull(s, d0 + (u if s < 0 else -u), 17.0 + v + .03 * u * (-s), .055)
        for p, off in lettering(a, "BLUEWAYS", h, g, .235, spot, slant=.10):
            a.put(B6.facing(p, (s, -.2, 0)), "steel", "#8F8C84" if off else "#DEDACE", .05, occ=.2)
    for text, h, z in (("BLUEWAYS", 1.25, 14.3), ("PANAMA", .95, 12.6)):
        L = width(text, h, g)
        spot = lambda u, v: A3(L / 2 - u, LOA / 2 + .45 * (1 - ((L / 2 - u) / 13) ** 2) + .05, z + v)
        for p, off in lettering(a, text, h, g, .2, spot):
            a.put(B6.facing(p, (0, 1, 0)), "steel", "#8F8C84" if off else "#D6D2C6", .05, occ=.2)


# ============================================================================ 甲板
def deck(a, lite):
    """主甲板、艏楼甲板和舷墙里面。"""
    d = np.r_[np.linspace(0, 30, 6 if lite else 16), np.linspace(36, 150, 6 if lite else 24), np.linspace(154, 165, 3 if lite else 6)]
    x = np.linspace(-1, 1, 5 if lite else 13)
    b = half(d, DECK - .02) - .08
    G = np.array([np.stack([x * w, np.full(len(x), Y(q)), DECK - .02 + .32 * (1 - x * x)], 1) for q, w in zip(d, b)])
    G[0, :, 1] += .45 * (1 - x * x) - .02
    G[0, :, 2] = DECK - .02
    pal = np.random.default_rng(3).uniform(.86, 1.12, G.shape[:2]).ravel()
    p = B6.grid(G, np.stack([G[..., 1], G[..., 0]], 2))
    a.put(B6.facing(p, (0, 0, 1)), "rust", PLATE, 0, k=pal[p.use] if not lite else None, occ=.6)
    d = np.r_[np.linspace(165, 185, 5 if lite else 14), 186.4, 187.2, 189]
    z = fdeck(d)
    d = np.minimum(d, fore(z) - .12)
    b = np.maximum(half(d, z) - .08, .01)
    x = np.linspace(-1, 1, 3 if lite else 9)
    G = np.array([np.stack([x * w, np.full(len(x), Y(q)), np.full(len(x), u)], 1) for q, w, u in zip(d, b, z)])
    a.put(B6.facing(B6.grid(G, np.stack([G[..., 1], G[..., 0]], 2)), (0, 0, 1)), "rust", "#77604F", 0, occ=.6)
    u = np.array([DECK, 17.2, 17.9, 18.6])                                           # 艏楼后壁，两边跟着船壳往外张
    G = np.array([[(k * (float(half(165, q)) - .08), float(Y(165)), q) for k in SIDES] for q in u])
    a.put(B6.facing(B6.grid(G, G[..., [0, 2]]), (0, 1, 0)), "steel", PALE, 0, occ=.5)
    for d, lo in ((np.linspace(153, 165, 4 if lite else 12), lambda d: np.full(len(d), DECK - .2)), (np.r_[np.linspace(165, 186, 6 if lite else 17), 187, 188, 189, 189.6], lambda d: fdeck(d) - .25)):      # 舷墙里面：主甲板一段、艏楼一段，船头两边合拢；下沿插到甲板底下，不留缝
        U = np.array([lo(d) + (sheer(d) - lo(d)) * k for k in ((0, 1) if lite else (0, .35, .7, 1))])
        q = np.minimum(d, fore(U) - .3)
        G = np.stack([np.maximum(half(q, U) - .10, 0), Y(q), U], 2)
        if d[-1] > 180:
            G = np.concatenate([G, G[:, -1:] * A3(0, 1, 1)], 1)
        for s in SIDES:
            p = B6.grid(G * A3(s, 1, 1), np.stack([G[..., 1], G[..., 2]], 2))
            a.put(p if s > 0 else B6.flip(p), "steel", "#8C8B80", 0, smooth=True, occ=.5)
    if lite:
        return
    for s in SIDES:                                                                 # 舷顶压条、舷边角钢
        q = np.r_[np.linspace(.2, 152, 40), np.linspace(154, 189.2, 34)]
        rod(a, np.stack([s * (half(q, sheer(q)) - .02), Y(q), sheer(q) + .03], 1), .10, "rust", "#4B3A34", 5)
        for q in np.r_[np.arange(156, 164, 1.6), np.arange(166.5, 187, 1.55)]:       # 舷墙肘板
            z0, z1, w = DECK if q < 165 else float(fdeck(q)), float(sheer(q)), float(half(q, sheer(q)))
            if z1 - z0 > .5 and w > 1.2:
                y = float(Y(q))
                b0 = float(half(q, z0))
                for e in (0, 1):
                    P = [(s * (w - .12), y, z1 - .08), (s * (b0 - .12), y, z0), (s * (b0 - .85), y, z0)]
                    a.put(B6.facing(K.Piece(P, [(0, 1, 2)]).box_uv(), (0, 1 - 2 * e, 0)), "steel", "#7E7A6E", .05, occ=.4)
        for q, w in ((169.5, 1.2), (175.5, 1.3), (181.0, 1.2), (185.6, .9)):         # 导缆孔：一圈亮边，里头透着天光
            z = float(sheer(q)) - .55
            for r, c, o in ((1.0, "#C9C6BA", .05), (.68, "#8FA3AE" if q < 185 else "#C8B9A8", .075)):
                t = np.arange(12) * TAU / 12
                ex, ez = np.sign(np.cos(t)) * abs(np.cos(t)) ** .7 * w / 2 * r, np.sign(np.sin(t)) * abs(np.sin(t)) ** .7 * .27 * r
                a.put(B6.facing(K.Piece(on_hull(s, q + ex, z + ez, o), [tuple(range(12))]).box_uv(), (s, 0, 0)), "steel", c, 0, occ=.1)
        P = [(s * (float(half(q, DECK)) - .28), float(Y(q)), DECK) for q in RAILS]
        rail(a, P, 1.05, 1.9, gap=.07)
        rail(a, [(s * 12.6, float(Y(.35)), DECK), P[0]], 1.05, 1.2)
        for i, r in enumerate((.11, .09, .07)):                                      # 顺着甲板走的管子
            x = s * (11.4 + .30 * i)
            rod(a, [(x, float(Y(q)), DECK + .52) for q in (31, 60, 90, 120, 150)], r, "rust", ("#7F5240", "#8B8478", "#6B4A3C")[i], 6, True)
        for q in np.arange(33, 150, 6.5):
            blk(a, min(s * 11.2, s * 12.2), max(s * 11.2, s * 12.2), q - .06, q + .06, DECK + .1, DECK + .44, "rust", "#6B4738")
        for q in (3.6, 9.0, 33.5, 56, 85, 114, 142, 150):
            bollard(a, s * (13.6 if q > 12 else 12.9 if q > 5 else 11.6), q, DECK + .05)
        for q in (35.5, 50, 63, 78.5, 92, 107.5, 121, 137, 148):
            goose(a, s * (12.9 + a.rng.uniform(-.3, .3)), q, DECK, a.rng.uniform(.8, 1.3), .12, 0 if s < 0 else pi)
        for q in (46, 72, 99, 128):                                                  # 舱口盖、卷盘、杂物
            blk(a, *(sorted((s * 12.6, s * 13.8))), q, q + 1.2, DECK, DECK + .55, "steel", "#8E877A", .04)
        for q in (40.5, 104, 131):
            drum(a, (s * 13.2, float(Y(q)), DECK + .62), .55, 1.1, "#7C5A45", "y", 12, "rust")


def hatch(a, d0, d1, w, lite, fw=None):
    """一个货舱口：橙红围板加一排白撑脚，上面几块拱一点的钢盖。"""
    fw = fw or w
    y0, y1, z0, z1 = float(Y(d0)), float(Y(d1)), DECK + .1, DECK + 1.95
    at = lambda q: w + (fw - w) * (q - d0) / (d1 - d0)
    C = [(-w, y0), (w, y0), (fw, y1), (-fw, y1)]
    for i in range(4):
        p, q = C[i], C[(i + 1) % 4]
        m = A3((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - (y0 + y1) / 2, 0)
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 3)) if not lite else 1
        G = np.array([[(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z) for t in np.linspace(0, 1, n + 1)] for z in (z0, z1)])
        uv = np.stack([G[..., 0] + G[..., 1], G[..., 2]], 2)
        g = B6.grid(G, uv)
        a.put(B6.facing(g, m), "steel", COAM, 0, k=a.rng.uniform(.82, 1.15, len(g.V)), occ=.7)
        if not lite:
            L, u = math.hypot(q[0] - p[0], q[1] - p[1]), unit(A3(q[0] - p[0], q[1] - p[1], 0))
            o = unit(A3(m[0] if i % 2 else 0, 0 if i % 2 else m[1], 0))
            for t in np.arange(.6, L - .3, 1.25 if i % 2 else 2.1):                     # 撑脚：三角板
                c = A3(p[0], p[1], 0) + u * t
                P = [c + (0, 0, z1 - .12), c + (0, 0, z0), c + o * .62 + (0, 0, z0), c + o * .26 + (0, 0, z1 - .12)]
                for sg in (-1, 1):
                    a.put(B6.facing(K.Piece([v + u * .035 * sg for v in P], [(0, 1, 2, 3)]).box_uv(), u * sg), "steel", "#D3CCBC" if a.rng.random() < .8 else "#9E7258", .06, occ=.4)
                bar(a, P[2], P[3], .07, .035, "steel", "#D3CCBC", caps=False)
            e = A3(p[0], p[1], z1 - .06) + o * .16
            bar(a, e, e + u * L, .34, .12, "steel", "#8E6250")
    n = 4 if d1 - d0 > 18 else 3
    for i in range(n):                                                              # 盖板：每块之间一道缝
        q0, q1 = d0 - .35 + (d1 - d0 + .7) * i / n + .05, d0 - .35 + (d1 - d0 + .7) * (i + 1) / n - .05
        w0, w1 = at(q0) + .42, at(q1) + .42
        zc, col = z1 + .02 + a.rng.uniform(-.03, .03), a.rng.choice([COVER, "#A89C8C", "#B6AB9B", "#AB9A87"])
        x = np.linspace(-1, 1, 3 if lite else 9)
        top = [[(u * ww, float(Y(q)), zc + .72 + .22 * (1 - abs(u))) for u in x] for q, ww in ((q0, w0), (q1, w1))]
        zu = zc - .08                                                                                                                 # 盖沿往下扣住围板，中间不留看得穿的缝
        bot = [[(u * ww, float(Y(q)), zu) for u in x] for q, ww in ((q0, w0), (q1, w1))]
        g = B6.grid(np.array(top), np.array(top)[..., :2])
        a.put(B6.facing(g, (0, 0, 1)), "rust", col, 0, k=a.rng.uniform(.86, 1.12, len(g.V)), occ=.4)
        for A_, B_, nn in ((bot[0], top[0], (0, 1, 0)), (bot[1], top[1], (0, -1, 0)), ([bot[0][0], bot[1][0]], [top[0][0], top[1][0]], (-1, 0, 0)), ([bot[0][-1], bot[1][-1]], [top[0][-1], top[1][-1]], (1, 0, 0))):
            G = np.array([A_, B_])
            a.put(B6.facing(B6.grid(G, np.stack([G[..., 0] + G[..., 1], G[..., 2]], 2)), nn), "rust", "#8D7362", 0, occ=.5)
        e0, e1 = q0 + (.5 if i == 0 else 0), q1 - (.5 if i == n - 1 else 0)                                                                  # 盖比围板宽，伸出去的那一圈有底，抬头看得见
        for P in [[(s * w0, q0), (s * w1, q1), (s * (w1 - .5), q1), (s * (w0 - .5), q0)] for s in SIDES] + ([[(-w0, q0), (w0, q0), (w0, e0), (-w0, e0)]] if i == 0 else []) + ([[(-w1, e1), (w1, e1), (w1, q1), (-w1, q1)]] if i == n - 1 else []):
            a.put(B6.facing(K.Piece([(x, float(Y(q)), zu) for x, q in P], [(0, 1, 2, 3)]).box_uv(), (0, 0, -1)), "rust", "#5E4C40", 0, occ=.5)
        if not lite:
            for u in np.linspace(-.86, .86, 9):                                         # 盖面上的加强筋
                z = zc + .72 + .22 * (1 - abs(u))
                bar(a, (u * w0, float(Y(q0 + .12)), z + .035), (u * w1, float(Y(q1 - .12)), z + .035), .10, .07, "rust", "#8A7768")
            for s in SIDES:
                for q in (q0 + .6, q1 - .6):
                    ww = at(q) + .42
                    blk(a, *sorted((s * ww, s * (ww + .22))), q - .22, q + .22, zc + .05, zc + .42, "rust", "#5E4334")


def grab(a, x, d, z, yaw=0.0, s=1.0, col="#33363A"):
    """抓斗：两瓣合拢的铲斗，搁在架子上。"""
    with a.at((x, float(Y(d)), z), yaw):
        for k in (-1, 1):
            V = [(-1.2, 0, .1), (1.2, 0, .1), (1.2, k * 1.05, .75), (-1.2, k * 1.05, .75), (-1.2, k * .85, 1.55), (1.2, k * .85, 1.55), (1.2, 0, 1.35), (-1.2, 0, 1.35)]
            p = K.Piece(np.array(V) * s, [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7), (1, 6, 5, 2), (0, 3, 4, 7)]).box_uv()
            c = p.V.mean(0)
            p.F = [f if np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]]) @ (p.V[list(f)].mean(0) - c) > 0 else f[::-1] for f in p.F]
            p.box_uv()
            a.put(p, "steel", col, .05)
            for u in (-.95, .95):
                bar(a, (u * s, k * .85 * s, 1.5 * s), (u * .5 * s, 0, 2.6 * s), .14 * s, None, "steel", col)
        blk2 = box(-.75 * s, .75 * s, -.35 * s, .35 * s, 2.45 * s, 2.95 * s)
        a.put(blk2, "steel", col, .05)
        for u in (-.35, .35):
            drum(a, (u * s, 0, 3.05 * s), .32 * s, .22 * s, "#5A4A40")


# ============================================================================ 吊机
def crane(a, d, way, lite):
    """甲板吊：圆柱塔座、一圈平台、往上收的塔身，吊臂放平伸到对面那台的平台旁边。way=1 吊臂朝船尾，-1 朝船头。"""
    turn, off = (0.0 if way > 0 else pi), math.atan2(*JIB)
    with a.at((0, float(Y(d)), DECK), turn):
        if not lite:
            for x0, x1, y0, y1, h, c in ((-4.6, 4.6, -1.35, 1.35, 2.35, "#A9A79C"),):                          # 塔座脚下的小舱室
                a.put(cbox(a.rng, x0, x1, y0, y1, .1, h, .05), "steel", c, .02)
                for x in (-3.4, 3.2):
                    for sg in (-1, 1):
                        pane(a, (x, sg * 1.35, 1.12), (0, sg, 0), .8, 1.85, "#7D6D60")
                        pane(a, (x, sg * 1.35, 1.12), (0, sg, 0), .68, 1.72, "#96908A", off=.05)
                for x in (-2.1, 2.3):
                    mushroom(a, x, LOA / 2, h, .28, .7)
                for k in (-1, 1):                                                                           # 中间让开塔座
                    rail(a, [(k * 1.35, -1.25, h), (k * 4.5, -1.25, h), (k * 4.5, 1.25, h), (k * 1.35, 1.25, h)], .95, 1.7, (.5,), gap=.15)
        n = 10 if lite else 20
        a.put(K.lathe([(1.72, 0), (1.66, .4), (1.66, 8.6), (2.0, 9.3), (2.0, 9.65)], n), "steel", GREY, 0, smooth=True)
        a.put(K.lathe([(1.5, 9.65), (2.12, 9.65), (2.12, 10.05), (1.5, 10.05)], n), "steel", DARK, 0, smooth=True)
        P = [(-2.7, -3.6), (2.7, -3.6), (3.3, -2.6), (3.3, 2.7), (2.7, 3.5), (-2.7, 3.5), (-3.3, 2.7), (-3.3, -2.6)]         # 平台
        for z, up in ((9.55, 0), (9.72, 1)):
            a.put(B6.facing(K.Piece([(x, y, z) for x, y in P], [tuple(range(8))]).box_uv(), (0, 0, 1 if up else -1)), "rust", "#6F5D50", 0, occ=.4)
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            m = A3((x0 + x1) / 2, (y0 + y1) / 2, 0)
            for k, u in ((1, 0), (-1, .05)):                                                                                            # 平台的边：里外两面，底下留一圈唇
                e = unit(m) * u
                a.put(B6.facing(K.Piece([(x0 - e[0], y0 - e[1], 9.45), (x1 - e[0], y1 - e[1], 9.45), (x1 - e[0], y1 - e[1], 9.8), (x0 - e[0], y0 - e[1], 9.8)], [(0, 1, 2, 3)]).box_uv(), m * k), "steel", "#8C8C84", 0, occ=.4)
            for z, up in ((9.45, -1), (9.8, 1)):
                a.put(B6.facing(K.Piece([(x0, y0, z), (x1, y1, z), (x1 - e[0], y1 - e[1], z), (x0 - e[0], y0 - e[1], z)], [(0, 1, 2, 3)]).box_uv(), (0, 0, up)), "steel", "#8C8C84", 0, occ=.4)
        # 塔身：下宽上窄，四个角削平
        def ring(z, hx, y0, y1, c=.28):
            return [(-hx + c, y0, z), (hx - c, y0, z), (hx, y0 + c, z), (hx, y1 - c, z), (hx - c, y1, z), (-hx + c, y1, z), (-hx, y1 - c, z), (-hx, y0 + c, z)]
        R = [ring(10.05, 1.62, -2.35, 2.35), ring(13.2, 1.52, -2.28, 2.2), ring(17.0, 1.32, -2.12, 1.9), ring(20.0, 1.12, -1.98, 1.66)]
        body = PG.loft(R if not lite else R[::3], wear=.3, rng=a.rng)
        body.uv = np.asarray(body.uv)[:, ::-1].copy()
        a.put(body, "steel", PALE, 0)
        with a.at((0, 2.1, 10.75), off):                                                                                      # 吊臂：两根箱梁往前并拢
            L, seg = 28.2, 1 if lite else 6
            for s in SIDES:
                q = np.linspace(0, 1, seg + 1)
                rr = [[(s * (1.35 - .92 * t) + dx * .24, L * t, dz * (.46 - .17 * t) - .18 * t) for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for t in q]
                a.put(PG.loft(rr, wear=.4, rng=a.rng), "steel", "#B4B8B4", 0)
            if not lite:
                for t in np.linspace(.04, .96, 9):
                    w = 1.35 - .92 * t
                    bar(a, (-w, L * t, -.18 * t), (w, L * t, -.18 * t), .22, .22, "steel", "#A6AAA6", caps=False)
                for i, t in enumerate(np.linspace(.04, .84, 8)):
                    w0, w1, s = 1.35 - .92 * t, 1.35 - .92 * (t + .115), 1 if i % 2 else -1
                    bar(a, (-w0 * s, L * t, 0), (w1 * s, L * (t + .115), -.05), .13, .13, "steel", "#A6AAA6", caps=False)
                for s in SIDES:
                    drum(a, (s * .22, L + .1, .05), .42, .16, "#4A3F38", sides=14)
                    bar(a, (s * .5, L - .3, -.2), (s * .42, L + .5, .1), .12, .4, "steel", "#8C8F8B")
                rod(a, [(0, L + .35, -.2), (0, L + .4, -2.0)], .05, "steel", DARK, 5)                                              # 吊钩
                a.put(cbox(a.rng, -.26, .26, L + .12, L + .68, -3.0, -2.0, .06), "steel", "#B08C3C", .04)
                a.put(B6.donut(.26, .08, 10, 5).turn(0, 0, pi / 2).move(0, L + .4, -3.3), "steel", "#8A6E34", 0, smooth=True)
        for x, k, t in (((-.62, .34, 1), (-.28, .12, 1), (.28, -.12, 1), (.62, -.34, 1), (-.45, .5, .80), (.45, -.5, .80), (0, 0, .62)) if not lite else ((-.3, .2, 1), (.3, -.2, .8))):      # 钢丝绳：塔顶斜拉到臂梢和臂身，微微下垂
            p0, p1 = A3(x, .9, 20.5 + .25 * (1 - t)), K.rot(0, 0, off) @ A3(k, 28.0 * t, .12) + A3(0, 2.1, 10.75)
            q = np.linspace(0, 1, 2 if lite else 8)[:, None]
            rod(a, p0 + (p1 - p0) * q - A3(0, 0, .45) * 4 * q * (1 - q), .036 if not lite else .07, "steel", "#3E4144", 4)
        if lite:
            return
        for z in (3.0, 6.0):
            a.put(K.lathe([(1.70, z - .06), (1.72, z), (1.70, z + .06)], 20), "steel", "#A3A59F", 0, smooth=True)
        P3 = [(x, y, 9.72) for x, y in P]
        rail(a, [(-2.1, 3.5, 9.72)] + P3[5:] + P3[:5] + [(1.9, 3.5, 9.72)], 1.05, 1.5, (.5,), "#8C8076", "rust", .05, .06)                 # 吊臂从正面伸出去，那一截不围
        for t in np.arange(8) * TAU / 8 + .2:                                                                                   # 平台下的斜撑
            c, s = cos(t), sin(t)
            bar(a, (1.6 * c, 1.6 * s, 8.0), (3.0 * c, 3.1 * s, 9.5), .12, .16, "steel", "#8C8C84", caps=False)
        for z, w, h in ((11.7, 1.15, 1.9), (14.6, 1.0, 1.5)):                                                                      # 正面黑洞洞的绞车口、驾驶室
            y = 2.35 - .062 * (z - 10.05)
            pane(a, (0, y, z), (0, 1, 0), w + .22, h + .22, "#8B857A")
            pane(a, (0, y, z), (0, 1, 0), w, h, "#1F2326", off=.05)
        a.put(cbox(a.rng, -1.05, .15, 2.05, 3.05, 12.7, 14.7, .05), "steel", "#C3C4BC", .02)
        for c, n, w in (((-.45, 3.05, 13.85), (0, 1, 0), .98), ((-1.05, 2.55, 13.85), (-1, 0, 0), .75), ((.15, 2.55, 13.85), (1, 0, 0), .75)):
            pane(a, c, n, w, .95, "#23282D")
        pane(a, (0, -2.35 + .05, 11.6), (0, -1, 0), 1.5, 1.9, "#8A7D70")                                                          # 背面检修门，锈得最重
        pane(a, (0, -2.35 + .05, 11.6), (0, -1, 0), 1.28, 1.68, "#B9A894", off=.05)
        for _ in range(16):
            sg, z = a.rng.choice([-1, 1]), a.rng.uniform(11, 19.6)
            hx, y = 1.62 - .05 * (z - 10.05), a.rng.uniform(-1.6, 1.4)
            if a.rng.random() < .6:
                streak(a, (sg * hx, y, z), (sg, 0, .05), a.rng.uniform(.12, .4), a.rng.uniform(.6, 2.6))
            else:
                streak(a, (a.rng.uniform(-1, 1), -2.33 + .037 * (z - 10.05), z), (0, -1, 0), a.rng.uniform(.12, .5), a.rng.uniform(.6, 2.6))
        for _ in range(12):
            t, z = a.rng.uniform(0, TAU), a.rng.uniform(3, 9)
            streak(a, (1.68 * cos(t), 1.68 * sin(t), z), (cos(t), sin(t), 0), a.rng.uniform(.12, .4), a.rng.uniform(.8, 3))
        ladder(a, (1.45, -2.42, 10.1), (.9, -2.08, 20.0), .4, "#8C8C84")
        ladder(a, (0, -2.16, .2), (0, -2.16, 9.46), .42, "#8C8C84")
        bar(a, (-2.0, -.2, 18.7), (2.0, -.2, 18.7), .16, .16, "steel", "#6D6F6C")                                                # 塔顶：横担、滑轮、栏杆
        for s in SIDES:
            a.put(cbox(a.rng, s * 2.0 - .2, s * 2.0 + .2, -.4, .05, 18.35, 18.7, .04), "steel", DARK, .02)
            for x in (.28, .62):
                drum(a, (s * x, .75, 20.45), .48, .18, "#3B3532", sides=14)
            bar(a, (s * .82, .75, 19.9), (s * .82, .75, 20.6), .12, .5, "steel", "#6D6F6C")
        rail(a, [(-1.0, -1.85, 20.0), (1.0, -1.85, 20.0), (1.0, .2, 20.0)], .9, 1.2, (.5,), "#8C8076", "rust", .045)
        rail(a, [(-1.0, -1.85, 20.0), (-1.0, .2, 20.0)], .9, 1.2, (.5,), "#8C8076", "rust", .045)


# ============================================================================ 艏楼
def bow(a, lite):
    z = lambda d: float(fdeck(d))
    base = z(178)
    a.put(K.lathe([(.62, base), (.50, base + 6), (.36, base + 12.6)], 7 if lite else 12).move(0, float(Y(178)), 0), "steel", PALE, 0, smooth=True)       # 前桅
    a.put(K.lathe([(.20, base + 12.6), (.12, base + 16.6), (.002, base + 16.7)], 6).move(0, float(Y(178)), 0), "steel", "#6D6F6C", 0, smooth=True)
    y = float(Y(178))
    a.put(K.lathe([(.002, base + 12.5), (1.75, base + 12.5), (1.75, base + 12.62), (.002, base + 12.62)], 10).move(0, y, 0), "steel", "#7D7F7A", 0, occ=.3)
    if lite:
        return
    t = np.arange(11) * TAU / 10
    rail(a, [(1.72 * cos(q), y + 1.72 * sin(q), base + 12.62) for q in t], .95, 1.2, (.5,), "#A3A096", "steel", .045)
    for q in (.5, 2.4, 4.1):
        a.put(cbox(a.rng, 1.5 * cos(q) - .2, 1.5 * cos(q) + .2, y + 1.5 * sin(q) - .2, y + 1.5 * sin(q) + .2, base + 12.9, base + 13.3, .04), "steel", DARK, .02)
    for q in (13.9, 15.0, 16.0):
        a.put(cbox(a.rng, -.2, .2, y - .42, y - .08, base + q, base + q + .34, .05), "steel", DARK, .02)
    ladder(a, (0, y + .82, base), (0, y + .52, base + 12.4), .4, "#8C8C84")
    for s in SIDES:
        rod(a, [(0, y, base + 11.8), (s * 5.6, y + 7.5, base + .1)], .035, "steel", "#55585A", 4)
        for q, r in ((172.5, .72), (172.5, .72)):                                                                               # 锚机
            pass
        zz = z(172.5)
        blk(a, *sorted((s * 1.6, s * 7.4)), 171.4, 173.6, zz, zz + .28, "rust", "#5E4536")
        drum(a, (s * 4.4, float(Y(172.5)), zz + 1.15), .95, 1.5, "#6D5344", mat="rust", sides=18)
        drum(a, (s * 2.7, float(Y(172.5)), zz + 1.15), .80, .9, "#4E433D", mat="rust", sides=18)
        drum(a, (s * 6.3, float(Y(172.5)), zz + 1.15), .55, .9, "#7A6B5E", sides=14)
        a.put(cbox(a.rng, *sorted((s * 3.3, s * 3.6)), float(Y(172.5)) - .8, float(Y(172.5)) + .8, zz + .2, zz + 1.9, .05), "steel", "#77806F", .03)
        a.put(cbox(a.rng, *sorted((s * 5.3, s * 5.7)), float(Y(172.5)) - .9, float(Y(172.5)) + .9, zz + .2, zz + 1.9, .05), "steel", "#77806F", .03)
        a.put(K.lathe([(.42, 0), (.42, .5), (.34, .62), (.30, .62), (.28, .20), (.002, .20)], 12).move(s * 4.0, float(Y(176.4)), z(176.4)), "steel", "#5C5148", 0, smooth=True)
        chain(a, [(s * 4.4, float(Y(173.4)), zz + 1.2), (s * 4.1, float(Y(176.4)), z(176.4) + .6)], .11, .46)
        bollard(a, s * 7.6, 169.2, z(169.2), 1.1)
        bollard(a, s * 5.2, 180.6, z(180.6), 1.0)
        mushroom(a, s * 2.2, 181.2, z(181.2), .36, 1.0)
        mushroom(a, s * 9.6, 167.2, z(167.2), .40, 1.1)
        goose(a, s * 8.9, 172.8, z(172.8), 1.0, .13, pi if s > 0 else 0)
        stair(a, (s * 9.6, float(Y(161.6)), DECK), (s * 9.6, float(Y(165.0)), 18.6), .9)
        pane(a, (s * 5.4, float(Y(165)), DECK + 1.0), (0, 1, 0), .95, 1.9, "#7D6D60")
        pane(a, (s * 5.4, float(Y(165)), DECK + 1.0), (0, 1, 0), .8, 1.74, "#97968C", off=.05)
        # 锚链筒：一圈厚边，锚已经放出去了，链子从里头垂下来
        c, n = on_hull(s, 174.6, 15.7, .03), unit(on_hull(s, 174.6, 15.7, 1) - on_hull(s, 174.6, 15.7, 0))
        for R, r, col in ((.86, .20, "#6B4A3A"), (.62, .10, "#3A2B26")):
            q = B6.donut(R, r, 16, 6)
            a.put(q.turn(K.frame(np.cross(n, (0, 0, 1)), n) @ K.rot(pi / 2, 0, 0)).move(*c), "rust", col, 0, smooth=True)
        t = np.arange(14) * TAU / 14
        e, f = unit(np.cross((0, 0, 1), n)), None
        f = np.cross(n, e)
        a.put(B6.facing(K.Piece(c + n * .06 + np.outer(np.cos(t), e) * .78 + np.outer(np.sin(t), f) * .78, [tuple(range(14))]).box_uv(), n), "steel", "#1B1C1E", 0, occ=.1)
        q = np.linspace(0, 1, 26)
        chain(a, [on_hull(s, 174.6 - 4.6 * k ** 1.25, 15.3 - 12.4 * k, .30) + A3(s * 1.4 * k * (1 - k), 0, 0) for k in q], .12, .56)
    d = 188.4
    chain(a, [(.5, float(Y(d + .9)), float(sheer(d)) - 1.2), (.62, float(Y(d + 1.3)), 15), (.7, float(Y(d + 1.45)), 9.5), (.75, float(Y(d + 1.5)), 2.6)], .11, .54)      # 船头另有一根，直直垂进水里
    P = [(x, float(Y(165.3)), 18.6) for x in (-12.4, -10.15)]
    rail(a, P, 1.05, 1.3)
    rail(a, [(-9.05, float(Y(165.3)), 18.6), (9.05, float(Y(165.3)), 18.6)], 1.05, 1.5, gap=.1)
    rail(a, [(10.15, float(Y(165.3)), 18.6), (12.4, float(Y(165.3)), 18.6)], 1.05, 1.3)
    zz = z(186.3)
    rod(a, [(0, float(Y(186.8)), zz), (0, float(Y(187.0)), zz + 4.6)], .06, "steel", "#B9B6AA", 6, True)
    a.put(cbox(a.rng, -1.2, 1.2, float(Y(183.6)) - .5, float(Y(183.6)) + .5, z(183.6), z(183.6) + .6, .05), "rust", "#6B5344", .03)
    blk(a, -3.4, 3.4, 166.6, 169.4, 18.6, 20.4, "steel", "#B9B6A9", .06)                                                       # 水手长库房
    for x in (-2, 1.6):
        pane(a, (x, float(Y(166.6)), 19.45), (0, 1, 0), .8, 1.6, "#7F746A")
    mushroom(a, -1.2, 168, 20.4, .3, .7)
    mushroom(a, 1.7, 168.4, 20.4, .3, .7)


# ============================================================================ 上层建筑
LV = [16.5, 19.3, 22.0, 24.7, 27.4, 30.3]
SX = 12.85                                                                        # 外楼梯的中线


def boat(a, x, d, z, s):
    """封闭式救生艇，挂在吊架上。"""
    N = np.arange(12) * TAU / 12
    y = float(Y(d))
    R = [np.stack([x + 1.22 * (1 - abs(q) ** 2.8 * .92) * np.cos(N), 0 * N + y + 3.7 * q, z + (1.30 if True else 0) * (1 - abs(q) ** 3.2 * .82) * np.where(np.sin(N) > 0, 1.05, .85) * np.sin(N) + .18 * q * q], 1) for q in np.linspace(-1, 1, 11)]
    a.put(PG.loft(R, rng=a.rng), "steel", "#D0502E", 0, smooth=True)
    bar(a, (x + s * 1.24, y - 3.0, z), (x + s * 1.24, y + 3.0, z), .10, .16, "steel", "#8E3A24")
    for q in (-1.7, -.6, .5, 1.6):
        pane(a, (x + s * 1.02, y + q, z + .55), (s, 0, .4), .55, .30, "#2A2F33", off=.10)
    a.put(cbox(a.rng, x - .55, x + .55, y - .2, y + 1.3, z + 1.1, z + 1.65, .10), "steel", "#C94C2C", .02)
    for q in (-2.7, 2.7):                                                                                                      # 吊架：立在甲板上，臂从上一层栏杆外面伸过去
        x0, zd = x - s * 1.15, LV[2] + .06
        bar(a, (x0, y + q, zd), (x0, y + q, z + 2.2), .22, .30, "steel", "#C9C6BA")
        bar(a, (x0, y + q, z + 2.1), (x, y + q, z + 2.55), .20, .28, "steel", "#C9C6BA")
        rod(a, [(x, y + q, z + 2.5), (x, y + q, z + .8)], .035, "steel", DARK, 4)
        bar(a, (x0, y + q, zd + .10), (x + s * .35, y + q, zd + .10), .16, .2, "steel", "#C9C6BA")


def house(a, lite):
    """船尾的白楼：正面一整面平墙，上面一层驾驶台，两翼挑到船边；背后是机舱棚和烟囱。"""
    F, W, IN = 29.0, 11.6, .0
    tiers = [(8.0, W, 16.5, 19.3), (8.0, W, 19.3, 22.0), (10.5, W, 22.0, 24.7), (14.5, W, 24.7, 27.4)]
    OUT = (2.0, 2.0, .7, .7)                                                                                                     # 每层甲板比墙宽出多少：下面两层是能走人的外廊
    WELL = ((6.3, 9.05), (11.3, 13.85), None, None)                                                                              # 楼梯口（离船尾多远），开在外廊靠外那一半
    for i, (d0, w, z0, z1) in enumerate(tiers):
        blk(a, -w, w, d0, F, z0, z1, "steel", WHITE, .0 if lite else .05)
        hw, x0, x1 = w + OUT[i], SX - .5, SX + .5
        cut = [(-hw, hw, d0 - 2.0, F - .3)] if lite or not WELL[i] else [(-x0, x0, d0 - 2.0, F - .3)] + [(*sorted((s * p, s * q)), *e) for s in SIDES for p, q, e in ((x1, hw, (d0 - 2.0, F - .3)), (x0, x1, (d0 - 2.0, WELL[i][0])), (x0, x1, (WELL[i][1], F - .3)))]
        for q in cut:
            blk(a, *q, z1 - .12, z1 + .06, "steel", "#A9A498", occ=.5)                                                            # 每层挑出去的甲板
    zb, zt = LV[4], LV[5]
    G = [(-8.4, 21.4), (8.4, 21.4), (8.4, F + .35), (-8.4, F + .35)]                                                              # 驾驶台
    blk(a, -8.4, 8.4, 21.4, F + .35, zb, zt, "steel", WHITE, .0 if lite else .05)
    blk(a, -8.9, 8.9, 21.0, F + .8, zt, zt + .16, "steel", "#8E8A7E")
    blk(a, -8.7, 8.7, F + .36, F + .62, zt - .42, zt + .30, "steel", "#7C3B35")                                                    # 顶上一道暗红檐
    for s in SIDES:                                                                                                              # 桥翼：越往外越薄，底下斜着收
        x0, x1, x2, y0, y1 = s * 8.4, s * W, s * 15.6, float(Y(F + .3)), float(Y(26.2))
        prof = [(x0, zb - .1), (x1, zb - .1), (x2, zb + .55), (x2, zb + 1.25), (x0, zb + 1.25)]
        for y, n in ((y0, (0, -1, 0)), (y1, (0, 1, 0))):
            a.put(B6.facing(K.Piece([(x, y, z) for x, z in prof], [tuple(range(5))]).box_uv(), n), "steel", WHITE, 0, occ=.5)
        for (xa, za), (xb, zb_), n in ((prof[0], prof[1], (0, 0, -1)), (prof[1], prof[2], (0, 0, -1)), (prof[2], prof[3], (s, 0, 0))):
            a.put(B6.facing(K.Piece([(xa, y0, za), (xb, y0, zb_), (xb, y1, zb_), (xa, y1, za)], [(0, 1, 2, 3)]).box_uv(), n), "steel", WHITE, 0, occ=.5)
        a.put(B6.facing(K.Piece([(x0, y0 + .1, zb + .12), (x2, y0 + .1, zb + .62), (x2, y1 - .1, zb + .62), (x0, y1 - .1, zb + .12)], [(0, 1, 2, 3)]).box_uv(), (0, 0, 1)), "rust", "#6E6255", 0, occ=.5)
        for y, k in ((y0, 1), (y1, -1)):
            a.put(B6.facing(K.Piece([(x0, y + .1 * k, zb), (x2, y + .1 * k, zb + .6), (x2, y + .1 * k, zb + 1.25), (x0, y + .1 * k, zb + 1.25)], [(0, 1, 2, 3)]).box_uv(), (0, k, 0)), "steel", "#C6C2B6", 0, occ=.4)
        for q in ((y0, y0 + .1), (y1 - .1, y1)):
            a.put(B6.facing(K.Piece([(x0, q[0], zb + 1.25), (x2, q[0], zb + 1.25), (x2, q[1], zb + 1.25), (x0, q[1], zb + 1.25)], [(0, 1, 2, 3)]).box_uv(), (0, 0, 1)), "steel", "#C6C2B6", 0, occ=.3)
        xe = x2 - s * .1
        a.put(B6.facing(K.Piece([(xe, y0, zb + .4), (xe, y1, zb + .4), (xe, y1, zb + 1.25), (xe, y0, zb + 1.25)], [(0, 1, 2, 3)]).box_uv(), (-s, 0, 0)), "steel", "#C6C2B6", 0, occ=.4)
        a.put(B6.facing(K.Piece([(xe, y0, zb + 1.25), (x2, y0, zb + 1.25), (x2, y1, zb + 1.25), (xe, y1, zb + 1.25)], [(0, 1, 2, 3)]).box_uv(), (0, 0, 1)), "steel", "#C6C2B6", 0, occ=.3)
        P = [(s * W, zb - .1), (s * 14.4, zb + .35), (s * W, zb - 3.6)]                                                          # 翼下三角肘板
        for y, n in ((float(Y(F - .5)), (0, -1, 0)), (float(Y(F - .9)), (0, 1, 0))):
            a.put(B6.facing(K.Piece([(x, y, z) for x, z in P], [(0, 1, 2)]).box_uv(), n), "steel", WHITE, 0, occ=.5)
        a.put(B6.facing(K.Piece([(P[1][0], float(Y(F - .5)), P[1][1]), (P[1][0], float(Y(F - .9)), P[1][1]), (P[2][0], float(Y(F - .9)), P[2][1]), (P[2][0], float(Y(F - .5)), P[2][1])], [(0, 1, 2, 3)]).box_uv(), (s, 0, -1)), "steel", "#C6C2B6", 0, occ=.4)
    # 机舱棚、烟囱
    blk(a, -4.6, 4.6, 9.5, 21.4, 24.7, 28.6, "steel", WHITE, .0 if lite else .05)
    R = [[(x * w, float(Y(d)), z) for x, d in ((-1, 14.8 + k), (-.82, 14.3 + k), (.82, 14.3 + k), (1, 14.8 + k), (1, 20.4), (.8, 21.0), (-.8, 21.0), (-1, 20.4))] for z, w, k in ((28.6, 2.7, 0), (33.0, 2.6, .25))]
    a.put(PG.loft(R, rng=a.rng), "steel", WHITE, 0)
    R = [[(x * w, float(Y(d)), z) for x, d in ((-1, 14.8 + k), (-.82, 14.3 + k), (.82, 14.3 + k), (1, 14.8 + k), (1, 20.4), (.8, 21.0), (-.8, 21.0), (-1, 20.4))] for z, w, k in ((33.0, 2.62, .25), (35.0, 2.55, .45))]
    a.put(PG.loft(R, rng=a.rng), "steel", "#4A4D50", 0)
    for x, d, r, h in ((-.9, 17.2, .55, 1.4), (.9, 17.4, .55, 1.3), (0, 19.2, .34, 1.7), (-1.4, 19.4, .22, 1.2), (1.4, 19.5, .22, 1.1)):
        cyl(a, x, d, 35.0, 35 + h, r, r * 1.06, SOOT, sides=7 if lite else 12)
    # 主桅、天线塔、球罩
    y, z = float(Y(22.6)), zt + .16
    a.put(K.lathe([(.62, z), (.50, z + 5), (.40, z + 10.4)], 7 if lite else 12).move(0, y, 0), "steel", WHITE, 0, smooth=True)
    a.put(K.lathe([(.16, z + 10.4), (.10, z + 14.2), (.002, z + 14.3)], 6).move(0, y, 0), "steel", "#8C8C86", 0, smooth=True)
    bar(a, (-4.3, y, z + 11.0), (4.3, y, z + 11.0), .16, .16, "steel", "#C9C6BA")
    a.put(K.lathe([(.002, z + 10.2), (1.6, z + 10.2), (1.6, z + 10.32), (.002, z + 10.32)], 10).move(0, y - .5, 0), "steel", "#77797A", 0, occ=.3)
    tx, ty, tz, th = 6.1, float(Y(27.2)), zt + .16, 8.6
    q = lambda h: 1.05 - .62 * h
    for i in range(4):
        c, s = (1, 1, -1, -1)[i], (1, -1, -1, 1)[i]
        bar(a, (tx + c * q(0), ty + s * q(0), tz), (tx + c * q(1), ty + s * q(1), tz + th), .11, None, "steel", WHITE, up=(0, 1, 0), caps=False)
    a.put(K.lathe([(.002, tz + th), (.45, tz + th), (.45, tz + th + .9), (.62, tz + th + 1.0), (.002, tz + th + 1.0)], 8).move(tx, ty, 0), "steel", PALE, 0, smooth=True)
    a.put(K.lathe([(.50, 0), (.80, .28), (.92, .72), (.84, 1.16), (.56, 1.50), (.002, 1.62)], 8 if lite else 16).move(tx, ty, tz + th + .95), "steel", "#F2F0E8", 0, smooth=True)
    boat_at = (13.9, 22.6, 23.45)
    for s in SIDES:
        if lite:
            blk(a, *sorted((s * 12.8, s * 15.0)), 19.0, 26.2, 22.35, 24.7, "steel", "#C24A2C")
        else:
            boat(a, s * boat_at[0], boat_at[1], boat_at[2], s)
    yf = float(Y(F))
    for i in range(9):                                                                                                           # 驾驶台一排大窗
        w = 8.1 * 2 / 9
        pane(a, (-8.1 + w * (i + .5), float(Y(F + .35)), zb + 1.72), (0, -1, 0), w - .28, .98, "#23292E" if i != 6 else "#54626A", off=.04)
    if lite:
        for z in (20.7, 23.4, 26.1):
            for x in (-8.6, -4.4, 0, 4.2, 8.6):
                pane(a, (x, yf, z), (0, -1, 0), .7, .8, "#2A2F33")
        return
    for s in SIDES:
        for d in (22.8, 25.2, 27.6):
            pane(a, (s * 8.4, float(Y(d)), zb + 1.72), (s, 0, 0), 1.7, .95, "#23292E")
        pane(a, (s * 8.4, float(Y(26.4)) + .0, zb + .95), (s, 0, 0), .0 + .02, 1.9, "#8E8A7E")
    for z, X_, wh in ((26.05, (-9.6, -5.1, -.6, 4.3, 8.9), (.72, .82)), (23.35, (-9.2, -2.4, 2.2, 6.9), (.72, .82)), (20.65, (-9.4, -5.0, 1.4, 5.6, 9.6), (.72, .82)), (17.9, (-8.4, 3.0, 7.7), (.62, .62))):      # 正面疏疏落落的小方窗
        for x in X_:
            window(a, (x, yf, z), (0, -1, 0), *wh)
    for s in SIDES:                                                                                                              # 两侧：窗、门、外走廊、楼梯
        for i, (d0, w, z0, z1) in enumerate(tiers):
            for d in np.arange(d0 + 2.0, F - 1, 2.7):
                if a.rng.random() < .22:
                    pane(a, (s * w, float(Y(d)), z0 + 1.03), (s, 0, 0), .95, 2.0, "#8F897C")
                    pane(a, (s * w, float(Y(d)), z0 + 1.03), (s, 0, 0), .80, 1.86, "#C4BFB0", off=.05)
                else:
                    window(a, (s * w, float(Y(d)), z0 + 1.55), (s, 0, 0), .68, .72)
        for i, z in ((0, LV[1]), (1, LV[2]), (2, LV[3]), (3, LV[4])):
            w, back, z = tiers[i][1] + OUT[i], tiers[i][0] - 1.9, z + .06
            at = lambda x, d: (s * x, float(Y(d)), z)
            tail = [at(w, back), at(4.75 if back > 9.5 else 0, back)]                                                            # 后沿拦到正中；有机舱棚挡着的那层拦到棚边
            runs = ([at(W + .05, F - .4), at(w, F - .4)] + tail, [at(W + .05, F - .4), at(w, F - .4), at(w, 26.9)], [at(w, F - 1.0), at(w, 18.55)], [at(w, 26.0)] + tail)[i]
            rail(a, runs, 1.02, 1.6, (.36, .68), "#CFCABC", "steel", .05, .05)
            if i in (1, 2):                                                                                                     # 救生艇那段、上楼梯那段断开
                rail(a, [at(w, (18.3, 17.9)[i - 1])] + tail, 1.02, 1.6, (.36, .68), "#CFCABC", "steel", .05, .05)
            if WELL[i]:                                                                                                         # 楼梯口靠里一侧、下楼的那头
                rail(a, [at(SX - .53, WELL[i][1]), at(SX - .53, WELL[i][0]), at(w, WELL[i][0])], 1.02, 1.4, (.5,), "#CFCABC", "steel", .05)
        for z0, z1, da, db in ((16.5, 19.36, 5.2, 9.0), (19.36, 22.06, 10.2, 13.8), (22.06, 24.76, 14.25, 17.85)):
            stair(a, (s * SX, float(Y(da)), z0), (s * SX, float(Y(db)), z1), .9, "#B4B0A4")
        blk(a, *sorted((s * 12.28, s * 13.35)), 17.85, 18.6, 24.64, 24.76, "steel", "#A9A498", occ=.5)                               # 第三段楼梯顶上的小平台，往里一步就是上一层
        rail(a, [(s * 13.32, float(Y(17.9)), 24.76), (s * 13.32, float(Y(18.56)), 24.76), (s * 12.3, float(Y(18.56)), 24.76)], 1.02, 1.2, (.5,), "#CFCABC", "steel", .05)
        for d in (7.0, 27.6):
            for z, h in ((16.5, 2.68), (19.36, 2.58)):
                bar(a, (s * 13.47, float(Y(d)), z), (s * 13.47, float(Y(d)), z + h), .16, None, "steel", "#CFCABC", up=(0, 1, 0), caps=False)
        B6.ring(a, (s * 11.68, float(Y(26.6)), 20.6), yaw=s * pi / 2, r=.07)
    for x in (-9, -5.4, 0, 5.2, 9.2):                                                                                            # 背面
        for z in (17.9, 20.7):
            window(a, (x, float(Y(8)), z), (0, 1, 0), .66, .7)
    for x in (-7.4, -2.6, 2.8, 7.5):
        window(a, (x, float(Y(10.5)), 23.4), (0, 1, 0), .66, .7)
    for x in (-3, 0, 3):
        pane(a, (x, float(Y(9.5)), 26.6), (0, 1, 0), 1.6, 1.5, "#5D5A54")
        for q in np.linspace(-.6, .6, 6):
            bar(a, (x - .8, float(Y(9.45)), 26.6 + q), (x + .8, float(Y(9.45)), 26.6 + q), .05, .12, "steel", "#8F8B80", caps=False)
    for s in SIDES:                                                                                                              # 烟囱百叶
        for z in np.linspace(33.4, 34.6, 5):
            bar(a, (s * 2.62, float(Y(16)), z), (s * 2.62, float(Y(19.8)), z), .06, .14, "steel", "#2C2E30", caps=False)
        ladder(a, (s * 1.2, float(Y(14.2)), 28.6), (s * 1.1, float(Y(14.55)), 34.8), .4, "#8C8C84")
    n = 78                                                                                                                       # 墙上的流锈，正面最多
    for _ in range(n):
        z = a.rng.uniform(17.5, 30)
        streak(a, (a.rng.uniform(-11.2, 11.2) if z < 27.2 else a.rng.uniform(-8, 8), yf if z < 27.2 else float(Y(F + .35)), z), (0, -1, 0), a.rng.uniform(.05, .34), a.rng.uniform(.4, 2.6) if z > 19 else .9)
    for _ in range(90):
        s, i = a.rng.choice([-1, 1]), int(a.rng.integers(0, 4))
        streak(a, (s * W, float(Y(a.rng.uniform(tiers[i][0] + .4, F - .4))), a.rng.uniform(tiers[i][2] + 1.2, tiers[i][3] - .15)), (s, 0, 0), a.rng.uniform(.05, .28), a.rng.uniform(.3, 1.4))
    # 屋顶上的零碎：桅的平台、雷达、拉索、鞭状天线
    z = zt + .16
    P = [(-8.7, float(Y(F + .6)), z), (8.7, float(Y(F + .6)), z), (8.7, float(Y(21.2)), z), (-8.7, float(Y(21.2)), z), (-8.7, float(Y(F + .6)), z)]
    rail(a, P, 1.0, 1.7, (.5,), "#CFCABC", "steel", .045, .04)
    t = np.arange(11) * TAU / 10
    rail(a, [(1.56 * cos(q), y - .5 + 1.56 * sin(q), z + 10.32) for q in t], .9, 1.2, (.5,), "#CFCABC", "steel", .04)
    bar(a, (-2.3, y - 1.5, z + 11.7), (2.3, y - 1.5, z + 11.7), .30, .22, "steel", "#E9E5D9")                                         # 雷达
    cyl(a, 0, float(LOA / 2 - (y - 1.5)), z + 10.3, z + 11.6, .16, .16, "#C9C6BA")
    bar(a, (-1.4, y + 1.2, z + 8.6), (1.4, y + 1.2, z + 8.6), .26, .20, "steel", "#E9E5D9")
    bar(a, (0, y, z + 8.3), (0, y + 1.3, z + 8.3), .14, .14, "steel", "#C9C6BA")
    for s in SIDES:
        bar(a, (0, y, z + 9.4), (s * 4.3, y, z + 11.0), .10, .10, "steel", "#C9C6BA", caps=False)
        bar(a, (s * 4.3, y - .4, z + 11.0), (s * 1.4, y - 1.2, z + 10.4), .06, .06, "steel", "#C9C6BA", caps=False)
        bar(a, (s * 4.3, y, z + 11.0), (s * 4.3, y, z + 12.0), .05, None, "steel", "#8C8C86", up=(0, 1, 0), caps=False)
        for q in (float(Y(28.6)), float(Y(21.8))):
            rod(a, [(0, y, z + 9.8), (s * 5.6, q, z + .1)], .03, "steel", "#55585A", 4)
        rod(a, [(s * 7.9, float(Y(22.2)), z), (s * 8.0, float(Y(22.2)), z + 6.2)], [.05, .02], "steel", "#D9D6CB", 5)
    for q in (z + 11.6, z + 12.6, z + 13.5):
        a.put(cbox(a.rng, -.16, .16, y - .34, y - .06, q, q + .28, .04), "steel", DARK, .02)
    ladder(a, (0, y + .74, z), (0, y + .52, z + 10.2), .4, "#C9C6BA")
    q = lambda h: 1.05 - .62 * h
    for k in range(7):                                                                                                           # 天线塔的斜杆
        h0, h1 = k / 7, (k + 1) / 7
        for i in range(4):
            c0, s0 = (1, 1, -1, -1)[i], (1, -1, -1, 1)[i]
            c1, s1 = (1, 1, -1, -1)[(i + 1) % 4], (1, -1, -1, 1)[(i + 1) % 4]
            u, v = (tx + c0 * q(h0), ty + s0 * q(h0), tz + th * h0), (tx + c1 * q(h1), ty + s1 * q(h1), tz + th * h1)
            bar(a, u if k % 2 else (tx + c1 * q(h0), ty + s1 * q(h0), tz + th * h0), v if k % 2 else (tx + c0 * q(h1), ty + s0 * q(h1), tz + th * h1), .06, None, "steel", "#DAD6CA", caps=False)
            bar(a, (tx + c0 * q(h1), ty + s0 * q(h1), tz + th * h1), v, .055, None, "steel", "#DAD6CA", caps=False)
    for x, d, h in ((-6.0, 24.0, 1.5), (-3.6, 27.6, .9), (3.2, 25.4, 1.2)):
        mushroom(a, x, d, zt + .16, .34, h)
    a.put(cbox(a.rng, -5.8, -4.2, float(Y(27.6)) - .6, float(Y(27.6)) + .6, zt + .16, zt + 1.2, .06), "steel", "#C9C6BA", .02)


def poop(a):
    """船尾甲板：绞缆机、缆桩、旗杆、伙食吊；水下的舵和螺旋桨。"""
    z = DECK + .2
    for s in SIDES:
        blk(a, *sorted((s * 3.2, s * 7.4)), 3.0, 4.8, z - .1, z + .16, "rust", "#5E4536")
        drum(a, (s * 5.2, float(Y(3.9)), z + .95), .8, 2.2, "#77604F", mat="rust", sides=16)
        a.put(cbox(a.rng, *sorted((s * 3.3, s * 3.8)), float(Y(3.9)) - .7, float(Y(3.9)) + .7, z, z + 1.5, .05), "steel", "#77806F", .03)
        mushroom(a, s * 9.2, 5.8, z - .1, .36, 1.1)
        goose(a, s * 9.8, 2.6, z - .1, 1.0, .13, pi if s > 0 else 0)
    rail(a, [(-12.6, float(Y(.35)), DECK), (12.6, float(Y(.35)), DECK)], 1.05, 1.7, gap=.08)
    rod(a, [(0, float(Y(.6)), DECK), (0, float(Y(-.5)), DECK + 5.2)], .06, "steel", "#C9C6BA", 6, True)
    rod(a, [(-8.6, float(Y(5.4)), DECK), (-8.6, float(Y(5.4)), DECK + 4.6)], .26, "steel", PALE, 9, True)
    bar(a, (-8.6, float(Y(5.4)), DECK + 4.4), (-10.8, float(Y(1.8)), DECK + 6.4), .26, .34, "steel", "#C08F3A")
    rod(a, [(-10.8, float(Y(1.8)), DECK + 6.3), (-10.8, float(Y(1.8)), DECK + 3.2)], .03, "steel", DARK, 4)


def under(a):
    edge = [(2.6, .06), (3.6, .34), (5.2, .44), (7.6, .06)]                                                                       # 舵：水滴形截面，上下封口
    a.put(PG.loft([[(w, float(Y(q)), z) for q, w in edge] + [(-w, float(Y(q)), z) for q, w in edge[::-1]] for z in (1.3, 8.6)], rng=a.rng), "rust", "#7E4635", 0)
    bar(a, (0, float(Y(5.0)), 8.5), (0, float(Y(5.0)), 10.6), .7, .7, "rust", "#6E4334")
    y, z, r = float(Y(10.6)), 3.4, 2.75
    a.put(K.lathe([(.002, -.9), (.34, -.6), (.58, 0), (.62, .9), (.62, 2.4)], 12).turn(pi / 2, 0, 0).move(0, y + .2, z), "rust", "#8A6A3C", 0, smooth=True)
    for i in range(4):
        t = i * TAU / 4 + .5
        e, f = A3(cos(t), 0, sin(t)), A3(-sin(t), 0, cos(t))
        P = np.array([e * .4 - f * .35 + (0, -.3, 0), e * r * .7 - f * r * .30 + (0, -.4, 0), e * r, e * r * .78 + f * r * .32 + (0, .35, 0), e * .4 + f * .35 + (0, .3, 0)]) + A3(0, y, z)
        n = unit(np.cross(P[3] - P[0], P[4] - P[1])) * .035                                                                       # 桨叶有厚度，正反、边上都有面
        F = [q for k in range(1, 4) for q in ((0, k, k + 1), (5, 6 + k, 5 + k))] + [(k, 5 + k, 5 + (k + 1) % 5, (k + 1) % 5) for k in range(5)]
        q = K.Piece(np.concatenate([P + n, P - n]), F)
        if sum(np.dot(q.V[g[0]], np.cross(q.V[g[k]], q.V[g[k + 1]])) for g in F for k in range(1, len(g) - 1)) < 0:
            q.F = [g[::-1] for g in F]
        a.put(q.box_uv(), "rust", "#8F7040", 0)


def ship(name, lite=False):
    import time
    a, t0 = T.Asm(name, 1212), time.time()
    hull(a, lite)
    deck(a, lite)
    print("  船壳甲板 %.1fs %d" % (time.time() - t0, a.tris), flush=True)
    for i, (d0, d1) in enumerate(HATCH):
        hatch(a, d0, d1, 9.2, lite, 7.6 if i == 4 else None)
    for i, d in enumerate(CRANES):
        crane(a, d, -1 if i % 2 == 0 else 1, lite)
    print("  舱口吊机 %.1fs %d" % (time.time() - t0, a.tris), flush=True)
    bow(a, lite)
    house(a, lite)
    print("  艏楼上层 %.1fs %d" % (time.time() - t0, a.tris), flush=True)
    if not lite:
        names(a)
        poop(a)
        under(a)
        for x, d, yaw in ((-3.4, 30.05, 0), (3.2, 30.05, 0), (6.6, 57.2, .3), (6.4, 113.9, -.2), (-6.9, 85.0, .1), (6.8, 143.6, .15)):                    # 抓斗，搁在舱口之间
            grab(a, x, d - .2 if d > 31 else d, DECK + .25, yaw, .92 if d > 31 else .84)
    return a


# 海鸥爱停的地方：栏杆、吊臂、舱盖、桥翼
def perches():
    out = []
    for s in SIDES:
        for d in (160.5, 167.5, 172.5, 178.5, 184.0):
            out.append((s * (float(half(d, sheer(d))) - .04), d, float(sheer(d)) + .12))
        for d in (12.0, 41.0, 68.0, 96.0, 118.0, 139.0):
            out.append((s * (float(half(d, DECK)) - .30), d, DECK + 1.10))
        out += [(s * 14.2, 27.6, 28.7), (s * 5.0, 39.0 + 3 * s, 19.35), (s * 4.2, 70.0 - 4 * s, 19.35), (s * 6.0, 98.0 + 5 * s, 19.30), (s * 3.0, 128.0 - 6 * s, 19.45)]
    off = math.atan2(*JIB)
    for i, d in enumerate(CRANES):
        way, t = -1 if i % 2 == 0 else 1, .34
        x, y = -sin(off) * 28.2 * t + cos(off) * (1.35 - .92 * t), 2.1 + cos(off) * 28.2 * t + sin(off) * (1.35 - .92 * t)           # 吊臂一根箱梁的顶上
        out += [(0.0, d + .8 * way, 37.05), (way * x, d - way * y, DECK + 10.75 + .46 - .35 * t)]
    return out + [(0, 178, 35.7), (3.4, 22.6, 41.6)]


def rocks(coll):
    """礁石：一块块棱角磨圆的暖褐石头，底下长着海草。页面里实例化成一片。"""
    r = np.random.default_rng(1240)
    for i, (sx, sy, sz, n, cuts) in enumerate(((3.4, 2.4, 1.7, 5, 4), (2.5, 2.1, 1.25, 5, 3), (4.4, 2.1, 1.35, 5, 4), (1.5, 1.25, .8, 4, 3), (.85, .7, .48, 3, 2))):
        a = T.Asm("ROCK_%d" % i, 1300 + i)
        p = K.stone(r, sx, sy, sz, n=n, corner=.34, rough=.075, cuts=cuts, wear=.55, skew=.14)
        a.put(p.move(0, 0, sz * .28), "rock", ("#B8936A", "#C09A6E", "#AC8A66", "#C4A27A", "#B08C66")[i], 0, k=r.uniform(.88, 1.10, len(p.V)), smooth=True)
        a.done(coll, (i * 6.0, 60, 0), None, occ=.6, sharp=28)


VIEWS = dict(side=((-1.0, -.10, .10), 235, 40, (0, 0, 17)), bow=((.62, -1.0, .10), 200, 40, (0, -30, 14)), aerial=((.75, -1.0, .55), 210, 40, (0, -10, 12)), stern=((-.75, 1.0, .22), 130, 40, (0, 62, 18)),
             house=((-.45, -1.0, .16), 62, 40, (0, 72, 25)), crane=((-1.0, -.35, .12), 58, 40, (0, -32, 28)), prow=((-1.0, -.62, .02), 62, 40, (-2, -76, 13)), top=((-.5, -.12, 1.0), 150, 40, (0, -20, 18)), deck=((-.62, .72, .34), 46, 35, (0, -20, 20)),
             port=((1.0, .05, .12), 235, 40, (0, 0, 17)), mid=((-1.0, .1, .06), 60, 40, (-8, -15, 15)))


def shots(coll):
    want = [q for q in os.environ.get("M12_VIEWS", "side,bow,house,crane,prow,top").split(",") if q]
    for m in bpy.data.materials:
        m.use_backface_culling = "double" not in m.get("wb_web", "double")
    me = bpy.data.meshes.new("STAGE_Water")
    me.from_pydata([(-900, -900, 7.4), (900, -900, 7.4), (900, 900, 7.4), (-900, 900, 7.4)], [], [(0, 1, 2, 3)])
    me.materials.append(K.mat_flat("MAT_STAGE_Water", "#5FA9CB"))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("STAGE_Water", me))
    who = os.environ.get("M12_WHO", "Blueways")
    for o in coll.objects:
        o.hide_render = o.name != who
    for v in want:
        n, r, lens, look = VIEWS[v]
        look = A3(*look)
        K.shoot("%s/%s_%s.png" % (SHOT, who, v), tuple(look + unit(A3(*n)) * r), tuple(look), lens, (1500, 900), 16)


def main():
    K.stage(floor=None)
    mats()
    coll = K.ensure_coll("AST_M12_wreck")
    if not ONLY or "ship" in ONLY:
        for name, lite in (("Blueways", False), ("Blueways_far", True)):
            a = ship(name, lite)
            ob = a.done(coll, (0, 0, 0), None, occ=0 if lite or QUICK else 2.2)
            lo, hi = np.array(ob.bound_box).min(0), np.array(ob.bound_box).max(0)
            print("  %-13s 三角 %6d  宽 %.1f × 长 %.1f × 高 %.1f" % (name, a.tris, *(hi - lo)), flush=True)
        for i, (x, d, z) in enumerate(perches()):
            T.mark(coll, "perch_%02d" % i, (x, float(Y(d)), z))
    if not ONLY or "rocks" in ONLY:
        rocks(coll)
    if not ONLY:
        X.export("wreck", coll)
    if SHOT:
        shots(coll)


if __name__ == "__main__":
    main()
