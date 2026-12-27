"""《风过青湾》M16 四个湖的岸边机位 → 资产包 shore（近景小件）、shore_far（栈桥、码头、木平台、船的远景剪影）。

    Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_shore.py -- shore shore_far
M16_SHOT=<目录> 出检查图；M16_ONLY=Pier,Dock 只建这几件（不导出）。

和 m5_pagoda.py 的 lakeside 一样，每件的原点在自身落地中心，物体之间错开摆放；落点由网页 roam/shores.js 按真实地形算。面朝 -Y，-Y 是水的方向，单位米。
z=0：岸上的件是地面；Pier、Dock、MooredBoat 是水面。碰撞、可站面、灯的名字里带着件名，网页按名字取。材质、装配器、字、栏杆借 m13_waters / m5_pagoda，自行车借 m8_shop。

依据
  照片（参考图：小红书上精进湖、本栖湖、西湖、山中湖的列表页，只看比例、颜色）：精进湖砾石滩上的蓝白手划船、黑色靠背长椅、黑石柱和低矮的木湖名牌；西湖的旧木码头、系着的小船、扣着盖蓝布的船、芒草；山中湖的长木栈桥、深棕木栅栏、橙红色共享自行车。
  查到的：子抱き富士指富士山前面抱着大室山，在精进湖北岸他手合浜看（tabi-mag.jp/yn0262、mlit.go.jp/tagengo-db/R1-00135）；本栖湖西北岸是『湖畔の春』的取景地一带，山上的展望台是阶梯状木平台，约站三十人，带解说牌（tabi-mag.jp/yn0343）。
  推测的：各件的具体尺寸；湖岸平台上的石碑、告示的措辞；自行车和天鹅饲料箱的名字是编的。牌子上不画纸币。
"""
import importlib.util
import json
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m13_waters", S + "/m13_waters.py")
W = importlib.util.module_from_spec(spec)
sys.modules["m13_waters"] = W
spec.loader.exec_module(W)
K, X, PG, BA, T = W.K, W.X, W.PG, W.BA, W.T

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
UP, SIDES = A3(0, 0, 1), (-1, 1)
SHOT, ONLY = os.environ.get("M16_SHOT", ""), [q for q in os.environ.get("M16_ONLY", "").split(",") if q]
DARK, OLD, PALE = ["#5B4638", "#66503F", "#523F33"], ["#7A6654", "#6E5B4B", "#85715D", "#746454"], ["#B3A48F", "#A79883", "#BEB09B", "#9F917D", "#AFA28F"]
bar, words, mix, nz = PG.bar, W.words, BA.mix, BA.nz
solid = lambda a, coll, n, c, size, yaw=0.0: PG.solid(a, n, coll, c, size, yaw)


def item(name, seed):
    return W.Asm(name, seed)


def cone(a, p0, p1, r0, r1, col, mat="wood", n=9, jit=.02):
    a.put(K.tube([p0, p1], [r0, r1], n, a.rng, jit), mat, col, .04, smooth=True)


def rope(a, P, r=.011, col="#CDBB92"):
    a.put(K.tube(P, r, 5), "straw", col, .04, smooth=True)


def sagged(p, q, sag, n=9):
    t = np.linspace(0, 1, n)[:, None]
    return np.asarray(p) * (1 - t) + np.asarray(q) * t - np.array([[0, 0, 1.0]]) * sag * 4 * t * (1 - t)


def coil(a, x, y, z, r=.15, n=3):
    for i in range(n):
        t = np.linspace(0, TAU, 15)
        rr = r * (1 - .16 * i)
        rope(a, np.column_stack([x + rr * np.cos(t) * a.rng.uniform(.95, 1.05), y + rr * np.sin(t), z + .012 + .017 * i + 0 * t]), .012)


# ============================================================================ 手划船
class Hull:
    """玻璃钢小艇：船头朝 -Y，龙骨中段在 z=0。b 半宽、zb 龙骨、zs 船舷，都是沿船长的样条。"""

    def __init__(self, L=3.7, B=1.34, D=.47):
        k = L / 3.7
        kn = np.array([-1.85, -1.52, -.95, 0.0, .95, 1.55, 1.85])
        self.y = np.linspace(-1.85, 1.85, 19)
        s = lambda v: PG.spline(self.y, kn, v)
        self.b = np.maximum(s([.02, .27, .52, .66, .63, .55, .50]) * B / 1.34, .012)
        self.zb = s([.36, .115, .03, .0, .012, .045, .07])
        self.zs = s([.66, .60, .52, .465, .47, .49, .505]) * D / .47
        self.y = self.y * k

    def skin(self, g, off=0.0):
        """g 0 龙骨 → 1 船舷。"""
        a_ = g * pi / 2
        return np.stack([(self.b + off) * sin(a_) ** .68, self.y, self.zs - (self.zs - self.zb + off) * cos(a_) ** .95], 1)

    def low(self, R):
        """倾斜以后最低点有多低。"""
        P = np.concatenate([self.skin(g, .012) * (m, 1, 1) for g in np.linspace(0, 1, 9) for m in SIDES])
        return float((P @ np.asarray(R).T)[:, 2].min())


def shell_boat(a, h, top, bottom, trim, inner="#C9BC9F", worn=.5, split=.52, seed=0, floor=True):
    """外壳、内壁、船舷、艉板。外壳逐点上色：吃水线以下另一种漆，磕碰处露出底子，舷下有流下来的水痕。"""
    r, y = a.rng, h.y
    n, G = len(y), np.linspace(0, 1, 9)
    for m in SIDES:
        S_ = (m, 1, 1)
        V = np.concatenate([h.skin(g, .012) * S_ for g in G])
        F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(8) for j in range(n - 1)]
        F = F if m > 0 else [f[::-1] for f in F]
        g = np.repeat(G, n)
        q, q2 = nz(V[:, 1], V[:, 2] + m, 3.1, 160 + seed), nz(V[:, 1], V[:, 2] * .3 + m, 9.0, 161 + seed)
        c = mix(top, bottom, (g < split) * 1.0)
        c = mix(c, "#8C8A72", np.clip(.55 - abs(g - split) * 7, 0, .45))                    # 吃水线上一圈水垢
        c = mix(c, "#D9D2C0", np.clip((q - .12) * 3.2, 0, 1) * worn)                        # 晒褪的漆
        c = mix(c, "#6E675B", np.clip((q2 - .26) * 4 + (g < .2) * .5, 0, 1) * worn * .8)    # 龙骨、磕碰处
        a.paint(K.Piece(V, F).box_uv(), c, "white", smooth=True, occ=.6)
        V = np.concatenate([h.skin(g, -.018) * S_ for g in G])
        F = [f[::-1] for f in F]
        q = nz(V[:, 1], V[:, 2] + 2 * m, 2.6, 170 + seed)
        c = mix(inner, "#8F8470", np.clip(.5 - g * 1.1, 0, .5) + np.clip(q * .9, 0, .3))
        a.paint(K.Piece(V, F).box_uv(), c, "white", smooth=True)
        sec = PG.rrect(.062, .040, .010)
        a.put(PG.loft([p * S_ + np.stack([sec[:, 0], 0 * sec[:, 0], sec[:, 1]], 1) for p in h.skin(1.0, .006)], wear=.7, rng=r), "wood", trim, .02, smooth=True)
        P = h.skin(.80, .014) * S_                                                          # 舷下一道防撞条
        a.put(PG.loft([p + np.stack([sec[:, 0] * .55, 0 * sec[:, 0], sec[:, 1] * .6], 1) for p in P[1:]], wear=.7, rng=r), "wood", trim, .02, smooth=True)
    e = [h.skin(g, .012)[-1] for g in G]                                                    # 艉板
    P = np.array([p * (-1, 1, 1) for p in e[::-1]] + e[1:])
    for d, f in ((.004, True), (-.030, False)):
        idx = tuple(range(len(P)))
        a.paint(K.Piece(P + (0, d, 0), [idx[::-1] if f else idx]).box_uv(), mix(np.tile(K.srgb(top if f else inner), (len(P), 1)), bottom if f else inner, np.array([1.0 if (i > 4 and i < 12) else 0 for i in range(len(P))])), "white")
    bar(a, r, (-.50 * h.b[-1] / .5, y[-1] - .012, h.zs[-1] + .012), (.50 * h.b[-1] / .5, y[-1] - .012, h.zs[-1] + .012), .075, .040, trim, "wood")
    cone(a, (0, y[0] - .006, .36), (0, y[0] - .020, .70), .026, .022, trim)                   # 船头柱、系缆环
    t = np.linspace(0, TAU, 9)
    a.put(K.tube(np.column_stack([.034 * np.cos(t), np.full(9, y[0] - .045), .58 + .034 * np.sin(t)]), .007, 5, caps=False, up=(0, 1, 0)), "iron", "#8E8F8C", .02, smooth=True)
    for yy, w in ((-.90, .22), (.05, .24), (1.02, .26)):                                      # 坐板
        hw = float(np.interp(yy, y, h.b)) - .075
        bar(a, r, (-hw, yy, .345), (hw, yy, .345), w, .032, OLD, "wood", bevel=.008)
        bar(a, r, (0, yy, .05), (0, yy, .33), .05, .05, OLD, "wood", up=(0, -1, 0))
    if floor:                                                                                # 格子踏板
        for i in range(-2, 3):
            hw = .10 * i
            bar(a, r, (hw, -.72, .092), (hw, 1.45, .092), .075, .020, OLD, "wood", bevel=.005)
        for yy in (-.55, .35, 1.25):
            bar(a, r, (-.28, yy, .072), (.28, yy, .072), .06, .018, OLD, "wood")
    for m in SIDES:                                                                          # 桨架
        x = float(np.interp(.42, y, h.b)) + .010
        cone(a, (m * x, .42, .47), (m * x, .42, .575), .016, .014, "#8E8F8C", "iron", 6)
        t = np.linspace(-.4, pi + .4, 8)
        a.put(K.tube(np.column_stack([m * x + .034 * np.cos(t), np.full(8, .42), .60 - .034 * np.sin(t)]), .008, 5, up=(0, 1, 0)), "iron", "#8E8F8C", .02, smooth=True)


def oar(a, p, q, col="#C49A66"):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d = unit(q - p)
    a.put(K.tube([p, p + (q - p) * .76], [.019, .023], 7, a.rng), "wood", col, .03, smooth=True)
    bar(a, a.rng, p + (q - p) * .74, q, .135, .020, [col], "wood", bevel=.006)


def decal(a, h, m, text, y, g=.74, size=.135, col="#33506B"):
    """船舷外侧的号码：贴着外壳，朝外。"""
    P = h.skin(g, .020)
    i = int(np.argmin(abs(h.y - y)))
    t = unit((P[i + 1] - P[i - 1]) * (m, 1, 1)) * m
    n = unit(np.cross(t, UP))
    z = np.cross(n, t)
    R = np.stack([t, -n, z], 1)
    with a.at(P[i] * (m, 1, 1) + n * .004, R=R):
        words(a, text, (0, 0), size, col)


def beached(name, seed, top, bottom, trim, heel, coll, at, no, extra=None, pitch=-.035):
    """拉上岸的船：歪着靠一侧船底，船头微抬，龙骨陷进砾石两厘米。"""
    a, h = item(name, seed), Hull()
    R = K.rot(pitch, heel, 0)
    with a.at(at):
        with a.at((0, 0, -h.low(R) - .025), R=R):
            shell_boat(a, h, top, bottom, trim, worn=.65, seed=seed)
            for m in SIDES:
                decal(a, h, m, no, -1.05)
            if extra:
                extra(a, h)
        a.put(K.stone(a.rng, .26, .20, .16).move(math.copysign(.62, heel) * -1, .35, .05), "rock", "#8E8B83", .05)           # 垫着不让它滚
        for i, (y, w) in enumerate(((-1.15, 1.00), (.35, 1.42), (1.35, 1.28))):
            solid(a, coll, "%s_%d" % (name, i), (0, y, .24), (w, (1.35, 1.65, .85)[i], .56))
    return a


def BoatBlue(coll, at):
    def more(a, h):
        oar(a, (.12, 1.30, .39), (.30, -1.15, .47)), oar(a, (-.10, 1.36, .39), (.02, -1.12, .47))
        P = np.array([(0, -1.90, .57), (.10, -2.15, .30), (.30, -2.45, .06), (.62, -2.60, .02)])
        rope(a, P)
    return beached("BoatBlue", 1611, "#3F78A8", "#E9E4D6", "#D8CFB8", .16, coll, at, "No.7", more)


def BoatWhite(coll, at):
    def more(a, h):
        oar(a, (-.20, 1.30, .39), (-.36, -1.10, .48))
        coil(a, 0, -1.05, .37, .13)
    return beached("BoatWhite", 1612, "#EDE9DD", "#5E93B8", "#4E86AE", -.13, coll, at, "No.12", more)


def BoatOld(coll, at):
    def more(a, h):                                                                          # 落叶、积水
        r = a.rng
        P = np.column_stack([r.uniform(-.38, .38, 46), r.uniform(-1.0, 1.4, 46), np.full(46, .112)])
        D = np.column_stack([r.normal(0, 1, 46), r.normal(0, 1, 46), np.full(46, .10)])
        BA.leaves(a, P, D, .070, .050, BA.shades_of(r, ("#B5673A", "#C98B3E", "#8E5B38", "#A8452F"), 46), nrm=np.tile(UP, (46, 1)), sway=0)
    return beached("BoatOld", 1613, "#7FA08D", "#C9C3B0", "#8A7A64", .21, coll, at, "No.3", more)


def MooredBoat(coll, at):
    """系在码头边的小船：奶黄色，z=0 是水面。两只桨收在舱里，船尾挂一台小马达。"""
    a, h = item("MooredBoat", 1614), Hull(3.5, 1.30)
    with a.at(at):
        with a.at((0, 0, -.125)):
            shell_boat(a, h, "#EDE3BF", "#D8D2C0", "#B79B6C", worn=.35, split=.34, seed=4, floor=False)
            zf, G = .195, np.linspace(0, 1, 40)                                                # 舱底板铺在水线以上七厘米，船里才不会露出水面
            I = np.stack([h.skin(g, -.018) for g in G])
            hw = np.array([np.interp(zf, np.maximum.accumulate(I[:, j, 2]), I[:, j, 0]) if I[0, j, 2] < zf else 0 for j in range(len(h.y))]) + .012
            k = [j for j in range(len(h.y)) if hw[j] > .03]
            for i, (u, v) in enumerate(zip(np.linspace(-1, 1, 8)[:-1], np.linspace(-1, 1, 8)[1:])):
                V = np.concatenate([np.stack([hw[k] * (q + o), h.y[k], np.full(len(k), zf)], 1) for q, o in ((u, .010 * (i > 0)), (v, -.010 * (i < 6)))])
                n = len(k)
                a.put(K.Piece(V, [(j, n + j, n + j + 1, j + 1) for j in range(n - 1)]).box_uv(a.rng), "wood", OLD[i % 4], .04)
            V = np.concatenate([np.stack([m * hw[k], h.y[k], np.full(len(k), zf - .008)], 1) for m in SIDES])
            a.put(K.Piece(V, [(j, len(k) + j, len(k) + j + 1, j + 1) for j in range(len(k) - 1)]).box_uv(), "wood", "#3B2F27", 0)
            oar(a, (.16, 1.25, .39), (.34, -1.10, .47)), oar(a, (-.16, 1.25, .39), (-.34, -1.10, .47))
            for m in SIDES:
                decal(a, h, m, "No.5", -1.0)
            y = h.y[-1]
            a.b(-.11, .11, y - .02, y + .20, .56, .86, "#3E4A52", "white")                      # 船外机
            a.b(-.085, .085, y + .0, y + .17, .86, .91, "#C7C9C4", "white")
            a.b(-.045, .045, y + .02, y + .11, -.16, .56, "#4A5358", "iron")
            cone(a, (.0, y - .02, .74), (.10, y - .42, .80), .016, .020, "#2E3134", "iron", 7)
            a.b(-.20, .20, -.12, .20, .365, .44, "#C9543A", "cloth")                             # 坐板上一只橙色浮垫
        for i, (y, w) in enumerate(((-.95, .72), (.60, 1.22))):
            solid(a, coll, "MooredBoat_%d" % i, (0, y, .10), (w, 1.55, .62))
    return a


def TarpBoat(coll, at):
    """扣过来的船，盖着浅蓝防水布，三道绳勒着，边上压着石头。船头露在外面。"""
    a, r = item("TarpBoat", 1615), None
    r, h = a.rng, Hull()
    with a.at(at):
        top = float(h.zs.max())
        R = np.diag([-1.0, 1.0, -1.0])                                                         # 绕船长方向翻过来
        lift = float(h.zs[2:].max()) + .02
        with a.at((0, 0, lift), R=R):
            shell_boat(a, h, "#C9C4B4", "#6F8E9C", "#8D7B62", worn=.6, seed=9, floor=False)
        # 布的高低：船底的剖面 + 褶子，边上摊在地上
        yk, bk, zk = h.y, h.b, lift - h.zb
        nu, nv = 40, 56
        x, y = np.meshgrid(np.linspace(-1.12, 1.12, nu), np.linspace(-1.02, 2.28, nv))
        b, zt, zg = np.interp(y, yk, bk) + .055, np.interp(y, yk, zk), np.interp(y, yk, lift - h.zs)
        end = np.clip((2.06 - y) / .16, 0, 1) ** .5
        q = np.clip(np.abs(x) / b, 0, 1)
        z = (zg + (zt - zg) * (1 - q ** 2.94) ** .475 + .050 * (q < 1)) * np.where(y > 1.88, end, 1)
        ed = np.abs(x) / b - 1
        fold = .022 * np.sin(y * 7.5 + 2.1 * np.sin(x * 2.3)) * np.clip(1.4 - np.abs(ed) * 2.5, 0, 1) + .010 * np.sin(y * 17 + x * 9)
        z = np.maximum(z + (fold + .012 * nz(x, y, 5.0, 31)) * np.clip(.25 + q, 0, 1), .014 + .035 * np.clip(np.sin(y * 9 + np.sign(x) * 1.3) + .3 * np.sin(x * 30), 0, 1) * np.clip(ed * 2.4, 0, 1))
        for y0 in (-.55, .55, 1.50):                                                            # 绳子勒进去一点
            z -= .016 * np.exp(-((y - y0) / .06) ** 2) * (z > .06)
        xx = x * (1 - .05 * np.sin(y * 6 + 1) * (np.abs(x) > .9))
        yy = y + .05 * np.sin(x * 7) * ((y > 2.1) | (y < -.95))
        V = np.stack([xx, yy, z], -1).reshape(-1, 3)
        F = [(i * nu + j, i * nu + j + 1, (i + 1) * nu + j + 1, (i + 1) * nu + j) for i in range(nv - 1) for j in range(nu - 1)]
        shade = nz(V[:, 0], V[:, 1], 2.2, 41)
        c = mix(mix("#8DBFD8", "#BFE0EA", np.clip(.45 + fold.ravel() * 15, 0, 1)), "#6A9DBC", np.clip(shade * 1.3 + .1, 0, .6))
        c = mix(c, "#A9A58C", np.clip(.5 - V[:, 2] * 5, 0, .45))                                 # 布脚沾了泥
        a.paint(K.Piece(V, F).box_uv(), c, "cloth", smooth=True, occ=.55)
        for k, y0 in enumerate((-.55, .55, 1.50)):
            xs = np.linspace(-1.02, 1.02, 19)
            i = np.argmin(abs(y[:, 0] - y0))
            rope(a, np.column_stack([xs, np.full(19, y0) + .02 * np.sin(xs * 4 + k), np.interp(xs, x[0], z[i]) + .016]), .010, "#D9CFB4")
            for m in SIDES:
                a.put(K.stone(r, r.uniform(.20, .30), r.uniform(.16, .24), .15).turn(0, 0, r.uniform(0, 3)).move(m * 1.03, y0 + r.normal(0, .03), .085), "rock", ["#97948B", "#85827A", "#A6A196"][k], .05)
        for x0, y0 in ((-.6, 2.22), (.15, 2.28), (.75, 2.18), (-.75, -.98), (.72, -.96)):
            a.put(K.stone(r, .20, .17, .12).turn(0, 0, r.uniform(0, 3)).move(x0, y0, .07), "rock", "#8E8B83", .06)
        for i, y0 in enumerate((-1.2, .1, 1.3)):
            solid(a, coll, "TarpBoat_%d" % i, (0, y0, .22), ((.75, 1.30, 1.20)[i], 1.25, .50))
    return a


# ============================================================================ 栈桥、码头、木平台
def planks(a, x0, x1, y0, y1, z, w=.19, cols=PALE, th=.045, gap=.012, warp=.004, skip=()):
    """横铺的面板，从 y0（岸）铺到 y1（湖）。skip 里的几块换过新的。"""
    n = int(round((y0 - y1) / w))
    s = (y0 - y1) / n
    for i in range(n):
        y = y0 - (i + .5) * s
        new = i in skip
        bar(a, a.rng, (x0 - a.rng.uniform(0, .025), y, z - th / 2 + a.rng.normal(0, .0025)), (x1 + a.rng.uniform(0, .025), y, z - th / 2 + a.rng.normal(0, .0025)), s - gap, th, ["#CDAF84"] if new else cols, "wood", bevel=.007, warp=warp, chip=.010)
        for m in (x0 + .14, x1 - .14):                                                        # 钉帽
            for d in (-.045, .045):
                a.put(K.Piece([(m - .007, y + d - .007, z + .0035), (m + .007, y + d - .007, z + .0035), (m + .007, y + d + .007, z + .0035), (m - .007, y + d + .007, z + .0035)], [(0, 1, 2, 3)]).box_uv(), "iron", "#5A5048", 0)


def pile(a, x, y, top, low=-2.6, r=.095, col=None, cap=False):
    c = col or OLD[int(a.rng.integers(len(OLD)))]
    P = [(x + a.rng.normal(0, .02), y + a.rng.normal(0, .02), low), (x, y, -.10), (x, y, .07), (x, y, top)]
    p = K.tube(P, [r * 1.1, r * 1.05, r, r * .94], 10, a.rng, .02)
    k = np.interp(p.V[:, 2], [-.6, -.05, .10, .30], [.40, .45, .62, 1.0])                       # 水线以下发黑、挂着青苔
    a.paint(p.box_uv(), mix(np.tile(K.srgb(c), (len(p.V), 1)), "#5E6B45", np.clip(1 - abs(p.V[:, 2] - .04) * 7, 0, .7)), "bark", smooth=True, k=k)
    if cap:
        a.put(K.lathe([(r * .94, 0), (r * 1.10, .012), (r * 1.04, .035), (.01, .055)], 10).move(x, y, top), "wood", OLD[2], .03, smooth=True)


def lantern_post(a, coll, name, x, y, z, h=1.5):
    """矮木柱上一盏方灯。"""
    bar(a, a.rng, (x, y, z - .3), (x, y, z + h), .10, .10, DARK, "wood", up=(0, -1, 0), bevel=.012)
    with a.at((x, y, z + h)):
        for u in SIDES:
            for v in SIDES:
                bar(a, a.rng, (u * .085, v * .085, .0), (u * .085, v * .085, .24), .022, .022, DARK, "wood", up=(0, -1, 0))
        a.b(-.105, .105, -.105, .105, -.012, .018, DARK[0], "wood"), a.b(-.072, .072, -.072, .072, .018, .235, "#FFF0CF", "lamp")
        V = [(-.16, -.16, .24), (.16, -.16, .24), (.16, .16, .24), (-.16, .16, .24), (0, 0, .36)]
        a.put(K.Piece(V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]).box_uv(a.rng), "wood", DARK[1], .03)
    PG.mark(a, "lantern", name, coll, (x, y - .25, z + h + .12), reach=6.5)


def Pier(coll, at):
    """平野の浜的长栈桥：宽 1.9 米、伸进湖里 27 米，头上一个 4.2 × 3.4 米的平台；桥面高出水面 0.80，岸上一段两米半的坡接到沙滩。没有栏杆，两边压着矮边木。"""
    a, z, L = item("Pier", 1621), .80, 27.0
    r = a.rng
    with a.at(at):
        ya, yb, w = 6.2, 3.7, .95                                                              # 坡脚、坡顶
        for i in range(13):                                                                    # 上桥的坡
            y = ya - (i + .5) * .1923
            zz = np.interp(y, [yb, ya], [z, .60])
            bar(a, r, (-w, y, zz - .022), (w, y, zz - .022), .180, .045, PALE, "wood", bevel=.007, warp=.004)
        for m in SIDES:
            bar(a, r, (m * .80, ya + .05, .48), (m * .80, yb, .66), .09, .14, OLD, "wood")
        planks(a, -w, w, yb, -L, z, skip=(21, 58, 59, 104))
        planks(a, -2.1, 2.1, -L, -L - 3.4, z, skip=(7,))
        for x in (-.74, 0, .74):
            bar(a, r, (x, yb, z - .125), (x, -L - .02, z - .125), .10, .15, OLD, "wood", segs=10)
        for x in (-1.85, -.62, .62, 1.85):
            bar(a, r, (x, -L, z - .125), (x, -L - 3.36, z - .125), .10, .15, OLD, "wood", segs=2)
        for m in SIDES:                                                                        # 边木：一段段垫着小木块架空，雨水流得走
            for i in range(9):
                y0 = yb - .15 - i * (yb + L - .3) / 9
                y1 = y0 - (yb + L - .3) / 9 + .06
                bar(a, r, (m * .885, y0, z + .095), (m * .885, y1, z + .095), .10, .09, OLD, "wood", segs=2, bevel=.012)
                for q in (.12, .5, .88):
                    y = y0 + (y1 - y0) * q
                    a.b(m * .885 - .045, m * .885 + .045, y - .05, y + .05, z - .001, z + .052, OLD[1], "wood", skip="b")
        for m, P in ((1, ((2.05, -L - .1), (2.05, -L - 3.3))), (-1, ((-2.05, -L - .1), (-2.05, -L - 3.3))), (0, ((-1.95, -L - 3.35), (-.42, -L - 3.35))), (0, ((.42, -L - 3.35), (1.95, -L - 3.35)))):
            bar(a, r, (*P[0], z + .07), (*P[1], z + .07), .10, .11, OLD, "wood", segs=2, bevel=.012)
        for i, y in enumerate(np.arange(2.2, -L + .5, -3.05)):                                   # 桩和横担
            for m in SIDES:
                pile(a, m * .84, y, z - .20)
            bar(a, r, (-1.02, y, z - .27), (1.02, y, z - .27), .13, .14, OLD, "wood")
            if i > 1:
                s = 1 if i % 2 else -1
                bar(a, r, (-.80 * s, y + .10, -.80), (.80 * s, y + .10, z - .36), .045, .10, OLD, "wood")
        for x in (-1.95, 0, 1.95):
            for y in (-L - .25, -L - 3.15):
                tall = x and y < -L - 1
                pile(a, x, y, 1.42 if tall else z - .06, r=.105 if tall else .095, cap=bool(tall))
                if tall:
                    for q in (.98, 1.013, 1.046):
                        a.put(K.lathe([(.100, -.017), (.122, 0), (.100, .017)], 10).move(x, y, q), "straw", "#CDBB92", .04, smooth=True)
                    solid(a, coll, "Pier_p%d" % (x > 0), (x, y, 1.05), (.22, .22, .80))
        for x in (-.20, .20):                                                                  # 下水的铁梯
            a.put(K.tube([(x, -L - 3.18, z + .62), (x, -L - 3.42, z + .70), (x, -L - 3.58, z + .40), (x, -L - 3.60, -1.1)], .021, 7), "iron", "#A7ABA8", .02, smooth=True)
        for q in np.arange(.62, -1.1, -.29):
            a.put(K.tube([(-.20, -L - 3.60, q), (.20, -L - 3.60, q)], .017, 6), "iron", "#A7ABA8", .02, smooth=True)
        for i, y in enumerate((-2.5, -15.5)):
            lantern_post(a, coll, "Pier_%d" % i, 1.12, y, z, 1.35)
            solid(a, coll, "Pier_l%d" % i, (1.12, y, z + .8), (.14, .14, 1.6))
        lantern_post(a, coll, "Pier_2", -1.80, -L - .55, z, 1.35)
        solid(a, coll, "Pier_l2", (-1.80, -L - .55, z + .8), (.14, .14, 1.6))
        bar(a, r, (1.45, -L - .5, z + .42), (1.45, -L - 2.4, z + .42), .34, .055, PALE, "wood", segs=2, bevel=.012)       # 头上一条长凳
        for y in (-L - .75, -L - 2.15):
            a.b(1.32, 1.58, y - .045, y + .045, z, z + .39, OLD[0], "wood")
        solid(a, coll, "Pier_b", (1.45, -L - 1.45, z + .22), (.36, 1.95, .44))
        PG.mark(a, "seat", "Pier_0", coll, (1.45, -L - 1.45, z + .45), pi / 2 * -1, high=.45)
        for m in (.30, -.30):                                                                  # 系缆铁羊角
            y = -L - 1.7 + m * 4
            a.b(-2.02, -1.96, y - .03, y + .03, z, z + .09, "#6F7472", "iron"), a.put(K.tube([(-1.99, y - .13, z + .115), (-1.99, y, z + .095), (-1.99, y + .13, z + .115)], .016, 6), "iron", "#6F7472", .02, smooth=True)
        coil(a, -1.55, -L - 2.8, z, .17, 4)
        PG.deck(a, "Pier_0", coll, [[(w, ya + .35, .56), (-w, ya + .35, .56)], [(w, yb, z), (-w, yb, z)], [(w, -L, z), (-w, -L, z)]])
        PG.deck(a, "Pier_1", coll, [[(2.1, -L + .02, z), (-2.1, -L + .02, z)], [(2.1, -L - 3.4, z), (-2.1, -L - 3.4, z)]])
    return a


def Dock(coll, at):
    """西湖的旧木码头：宽 2.4 米、伸出 6.6 米，桥面高出水面 0.62，板子发黑，边上挂着旧轮胎；岸端埋进坡里。"""
    a, z = item("Dock", 1622), .62
    r, cols = a.rng, ["#6F6153", "#7C6D5D", "#645749", "#867766"]
    with a.at(at):
        planks(a, -1.2, 1.2, 2.7, -6.6, z, .215, cols, .05, .018, .008, skip=(19, 31))
        for x in (-1.0, 0, 1.0):
            bar(a, r, (x, 2.7, z - .14), (x, -6.55, z - .14), .11, .17, DARK, "wood", segs=5)
        for y in (.6, -2.0, -4.4, -6.35):
            for m in SIDES:
                t = y < -4 or (m < 0 and y < -1)
                pile(a, m * 1.10, y, 1.12 if t else z - .06, -2.2, .10, cap=t)
                if t:
                    solid(a, coll, "Dock_p%d%d" % (m > 0, int(-y)), (m * 1.10, y, .9), (.22, .22, .60))
            bar(a, r, (-1.22, y + .16, z - .30), (1.22, y + .16, z - .30), .10, .15, DARK, "wood")
        for y in (-1.2, -3.2, -5.4):                                                           # 轮胎靠垫
            for m in SIDES:
                t = np.linspace(0, TAU, 17)
                a.put(K.tube(np.column_stack([np.full(17, m * 1.27), y + .20 * np.cos(t), .30 + .20 * np.sin(t)]), .062, 8, caps=False, up=(1, 0, 0)), "iron", "#34343A", .04, smooth=True)
                rope(a, [(m * 1.27, y, .44), (m * 1.22, y, z + .01), (m * 1.02, y, z + .012)], .010)
        rope(a, sagged((-1.10, -4.4, .92), (-2.10, -5.82, .47), .12), .012)                      # 拴船的缆：船停在 -X 一侧，中心在 (-2.1, -4.1)
        rope(a, sagged((-1.10, -2.0, .92), (-1.72, -2.42, .42), .08), .012)
        for q in (.86, .89, .92):
            a.put(K.lathe([(.105, -.015), (.124, 0), (.105, .015)], 10).move(-1.10, -4.4, q), "straw", "#CDBB92", .04, smooth=True)
        coil(a, .55, -5.7, z, .18, 4)
        with a.at((.72, -.6, z)):                                                             # 倒扣的水桶和一只旧木箱
            a.put(K.lathe([(.15, 0), (.115, .26), (.105, .265), (.001, .265)], 14), "white", "#5E8FB0", .03, smooth=True)
        with a.at((.70, -2.9, z), yaw=.16):
            W.boards(a, r, -.30, .30, .0, .29, .20, OLD, .097, .02, vertical=False)
            a.b(-.295, .295, -.195, .20, .01, .280, OLD[1], "wood")
            for i in range(4):
                bar(a, r, (-.31, -.155 + .105 * i, .292), (.31, -.155 + .105 * i, .292), .098, .020, OLD, "wood", bevel=.005)
            solid(a, coll, "Dock_box", (0, 0, .15), (.62, .42, .30))
        PG.deck(a, "Dock_0", coll, [[(1.2, 2.75, z), (-1.2, 2.75, z)], [(1.2, -6.6, z), (-1.2, -6.6, z)]])
    return a


def rail(a, coll, tag, p0, p1, z, h=1.05, infill=True):
    """木栏杆一段：柱、扶手、三道横条。"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    n = max(1, int(round(L / 1.55)))
    yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    with a.at((*p0, z), yaw=yaw):
        for i in range(n + 1):
            x = L * i / n
            bar(a, a.rng, (x, 0, -.32), (x, 0, h - .045), .10, .10, OLD, "wood", up=(0, -1, 0), bevel=.012)
        bar(a, a.rng, (-.09, 0, h), (L + .09, 0, h), .17, .050, PALE, "wood", segs=3, bevel=.014)
        for q in (.26, .52, .78) if infill else ():
            bar(a, a.rng, (-.02, -.062, q), (L + .02, -.062, q), .028, .085, OLD, "wood", segs=3, bevel=.008)
        solid(a, coll, tag, (L / 2, 0, h / 2), (L + .1, .14, h + .1))


def ObsDeck(coll, at):
    """本栖湖的看山台：阶梯状木平台，前台 7.2 × 2.6 米、高 0.36，后台高 0.68（站后排也看得见），两侧和后面是木阶；前沿一道栏杆，正中一块斜面解说牌。"""
    a = item("ObsDeck", 1623)
    r, z1, z2 = a.rng, .36, .68
    with a.at(at):
        for (y0, y1, z) in ((0.0, -2.6, z1), (2.3, 0.0, z2)):
            n = int(round((y0 - y1) / .145))
            s = (y0 - y1) / n
            for i in range(n):                                                                  # 面板顺着长边铺，三段接头错开
                y, c = y0 - (i + .5) * s, r.uniform(-1.6, 1.6)
                for x0, x1 in ((-3.6, c), (c, 3.6)):
                    bar(a, r, (x0 + .003, y, z - .02 + r.normal(0, .0015)), (x1 - .003, y, z - .02 + r.normal(0, .0015)), s - .008, .040, PALE, "wood", segs=2, bevel=.006, warp=.002, chip=.006)
            for y in (y0 - .06, y1 + .06):
                bar(a, r, (-3.6, y, z - .11), (3.6, y, z - .11), .06, .15, OLD, "wood", segs=3)
            for m in SIDES:
                bar(a, r, (m * 3.57, y0, z - .11), (m * 3.57, y1, z - .11), .06, .15, OLD, "wood")
            for x in np.linspace(-3.4, 3.4, 5):
                for y in (y0 - .25, y1 + .25):
                    a.b(x - .11, x + .11, y - .11, y + .11, -.22, .06, "#B7B2A6", "step", skip="b"), a.b(x - .055, x + .055, y - .055, y + .055, .06, z - .17, OLD[0], "wood", skip="bt")
        bar(a, r, (-3.6, -.012, z1 + .15), (3.6, -.012, z1 + .15), .022, .30, OLD, "wood", segs=3)       # 后台的踢面：太高，中间和两头加一级踏步
        for x0 in (-3.05, -.55, 1.95):
            bar(a, r, (x0, -.17, z1 + .140), (x0 + 1.1, -.17, z1 + .140), .30, .045, PALE, "wood", bevel=.010)
            for x in (x0 + .12, x0 + .98):
                a.b(x - .03, x + .03, -.31, -.02, z1, z1 + .118, OLD[1], "wood")
        with a.at((0, 2.3, 0)):                                                                # 后面上来的三级木阶
            for i in range(3):
                zt = z2 - .17 * (i + 1)
                bar(a, r, (-1.0, .17 + .31 * i, zt - .022), (1.0, .17 + .31 * i, zt - .022), .305, .045, PALE, "wood", bevel=.010)
                bar(a, r, (-.98, .02 + .31 * i, zt + .075), (.98, .02 + .31 * i, zt + .075), .022, .13, OLD, "wood")
            for m in SIDES:
                a.put(K.Piece([(m * 1.0 + d, *q) for d in (-.025, .025) for q in ((0, -.10), (1.0, -.10), (1.0, .08), (0, .60))], W.SH.orient(np.array([(m * 1.0 + d, *q) for d in (-.025, .025) for q in ((0, -.10), (1.0, -.10), (1.0, .08), (0, .60))]), [(0, 1, 2, 3), (4, 5, 6, 7)] + [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)])).box_uv(r), "wood", OLD[2], .03)
        rail(a, coll, "ObsDeck_f", (-3.5, -2.52), (3.5, -2.52), z1)
        for m in SIDES:
            rail(a, coll, "ObsDeck_s%d" % (m > 0), (m * 3.5, -2.52), (m * 3.5, -.02), z1)
            rail(a, coll, "ObsDeck_t%d" % (m > 0), (m * 3.5, .10), (m * 3.5, 2.22), z2)
            x0, x1 = sorted((m * 3.5, m * 1.12))
            rail(a, coll, "ObsDeck_b%d" % (m > 0), (x0, 2.22), (x1, 2.22), z2)
        with a.at((0, -2.20, z1)):                                                             # 解说牌：矮腿斜面，画着湖、山、水里的倒影
            for m in SIDES:
                bar(a, r, (m * .42, -.06, 0), (m * .42, -.06, .87), .06, .06, "#4A4E50", "iron", up=(0, -1, 0))
            c_, s_ = cos(.95), sin(.95)
            with a.at((0, .06, .72), R=np.stack([A3(-1, 0, 0), A3(0, -s_, -c_), A3(0, -c_, s_)], 1)):
                panel(a, 1.18, .56, "motosu")
            solid(a, coll, "ObsDeck_i", (0, .04, .5), (1.3, .34, 1.0))
        bench2(a, coll, "ObsDeck", (-2.2, 1.55, z2)), bench2(a, coll, "ObsDeck", (2.2, 1.55, z2), 1)
        lantern_post(a, coll, "ObsDeck_0", 3.35, 2.02, z2, 1.55), lantern_post(a, coll, "ObsDeck_1", -3.35, 2.02, z2, 1.55)
        PG.deck(a, "ObsDeck_0", coll, [[(3.6, -.0, z1), (-3.6, -.0, z1)], [(3.6, -2.6, z1), (-3.6, -2.6, z1)]])
        PG.deck(a, "ObsDeck_1", coll, [[(3.6, 2.3, z2), (-3.6, 2.3, z2)], [(3.6, 0, z2), (-3.6, 0, z2)]])
        for i, x0 in enumerate((-3.05, -.55, 1.95)):
            PG.deck(a, "ObsDeck_%d" % (2 + i), coll, [[(x0 + 1.1, -.0, z1 + .162), (x0, -.0, z1 + .162)], [(x0 + 1.1, -.32, z1 + .162), (x0, -.32, z1 + .162)]])
        for i in range(3):
            PG.deck(a, "ObsDeck_%d" % (5 + i), coll, [[(1.0, 2.32 + .31 * (i + 1), z2 - .17 * (i + 1)), (-1.0, 2.32 + .31 * (i + 1), z2 - .17 * (i + 1))], [(1.0, 2.30 + .31 * i, z2 - .17 * (i + 1)), (-1.0, 2.30 + .31 * i, z2 - .17 * (i + 1))]])
    return a


def bench2(a, coll, name, p, k=0):
    """平台上的无背长凳。"""
    with a.at(p):
        for y in (-.10, .10):
            bar(a, a.rng, (-.75, y, .415), (.75, y, .415), .185, .050, PALE, "wood", segs=2, bevel=.012)
        for x in (-.55, .55):
            a.b(x - .045, x + .045, -.17, .17, 0, .39, OLD[1], "wood")
        solid(a, coll, "%s_bench%d" % (name, k), (0, 0, .21), (1.5, .40, .42))
        PG.mark(a, "seat", "%s_%d" % (name, k), coll, (0, -.02, .44), high=.44)


# ============================================================================ 牌子
def hills(a, w, h, kind, y=0.0):
    """牌面上的画：天、远山、湖水，用一层层薄片叠出来（每层往前 4 毫米）。"""
    def flat(P, col, d):
        a.put(K.Piece([(x * w / 2, y - .004 * d, z * h) for x, z in P], [tuple(range(len(P)))]).box_uv(), "tone", col, 0, occ=0)
    flat([(-1, 0), (1, 0), (1, 1), (-1, 1)], "#BFD9E6", 0)
    flat([(-1, .62), (-.55, .70), (-.2, .66), (-.2, .60), (-1, .56)], "#EEF3F2", 1)
    wl = .30
    F = [(-.86, wl), (-.52, wl + .13), (-.26, wl + .35), (-.10, wl + .52), (-.05, wl + .535), (.05, wl + .53), (.10, wl + .515), (.27, wl + .34), (.53, wl + .13), (.88, wl)]
    flat([F[0], F[-1]] + F[-2:0:-1], "#6E87A8", 2)
    flat([(-.215, wl + .40), (-.14, wl + .33), (-.09, wl + .385), (-.03, wl + .30), (.03, wl + .375), (.09, wl + .315), (.14, wl + .385), (.225, wl + .39), (.10, wl + .515), (.05, wl + .53), (-.05, wl + .535), (-.10, wl + .52)], "#F6F6F0", 3)
    if kind == "shoji":                                                                          # 大室山：抱在富士山怀里的那座小山
        flat([(-.40, wl), (.36, wl), (.20, wl + .13), (.05, wl + .195), (-.08, wl + .19), (-.24, wl + .11)], "#4F6E58", 4)
    flat([(-1, wl - .01), (1, wl - .01), (1, wl + .05), (.7, wl + .085), (.45, wl + .03), (-.5, wl + .025), (-.75, wl + .075), (-1, wl + .06)], "#3F5C46", 5)
    flat([(-1, 0), (1, 0), (1, wl), (-1, wl)], "#5C8FB4", 6)
    flat([(-.50, wl - .01), (-.10, wl - .235), (.10, wl - .235), (.52, wl - .01)], "#7E9DBC", 7)
    flat([(-.17, wl - .17), (.17, wl - .17), (.10, wl - .235), (-.10, wl - .235)], "#DCE6EA", 8)
    for i, (x, z, l) in enumerate(((-.7, .08, .22), (.55, .12, .26), (.1, .04, .30), (-.35, .20, .18), (.75, .22, .16))):
        flat([(x - l / 2, z - .006), (x + l / 2, z - .006), (x + l / 2 - .03, z + .006), (x - l / 2 + .03, z + .006)], "#A9C9DB", 9)


def panel(a, w, h, kind):
    """解说牌：金属边框、画、几行小字。面朝 -Y，z 0..h。"""
    a.b(-w / 2 - .025, w / 2 + .025, .0, .035, -.025, h + .025, "#3E4346", "iron")
    a.put(K.Piece([(-w / 2, -.002, 0), (w / 2, -.002, 0), (w / 2, -.002, h), (-w / 2, -.002, h)], [(0, 1, 2, 3)]).box_uv(), "tone", "#F1ECDD", 0, occ=0)
    with a.at((-w * .19, -.004, h * .10)):
        hills(a, w * .56, h * .66, kind)
    t = dict(motosu=("本栖湖と富士山", "湖畔の春"), shoji=("子抱き富士", "精進湖から望む大室山"))[kind]
    words(a, t[0], (-w * .19, h * .875), h * .115, "#2E3B45", y=-.006)
    words(a, t[1], (w * .305, h * .875), min(h * .070, w * .029), "#4A5A66", y=-.006)
    r = np.random.default_rng(7)
    for i in range(9):                                                                          # 小字：远看是一行行，凑近是墨点
        x = w * .13
        z = h * (.76 - .072 * i)
        while x < w * .465:
            l = r.uniform(.012, .030)
            a.put(K.Piece([(x, -.006, z - .007), (x + l, -.006, z - .007), (x + l, -.006, z + .007), (x, -.006, z + .007)], [(0, 1, 2, 3)]).box_uv(), "tone", "#6F7B82", 0, occ=0)
            x += l + .009


def lakename(name, seed, jp, en, coll, at):
    """湖名木牌：两根矮柱夹一块深色厚板，白字刻进去，左上角一座小山。"""
    a = item(name, seed)
    r = a.rng
    w = 1.62
    with a.at(at):
        for m in SIDES:
            pile_ = K.tube([(m * .70, .02, -.35), (m * .70, .02, 1.06)], [.075, .066], 10, r, .02)
            a.put(pile_, "bark", OLD[0], .04, smooth=True)
            a.put(K.lathe([(.066, 0), (.074, .010), (.05, .03), (.004, .042)], 10).move(m * .70, .02, 1.06), "wood", OLD[2], .03, smooth=True)
        for i, (z0, z1) in enumerate(((.38, .575), (.58, .775), (.78, .97))):
            bar(a, r, (-w / 2 + r.uniform(0, .02), -.075, (z0 + z1) / 2), (w / 2 - r.uniform(0, .02), -.075, (z0 + z1) / 2), .055, z1 - z0 - .004, ["#4B3A2E", "#54412F", "#463529"], "wood", segs=3, bevel=.012, chip=.012)
        bar(a, r, (-w / 2 - .07, -.06, 1.015), (w / 2 + .07, -.06, 1.015), .19, .045, OLD, "wood", segs=2, bevel=.012)
        words(a, jp, (.12, .745), .27, "#F2ECDC", y=-.1065, bold=.022, gap=1.12)
        words(a, en, (.12, .475), .092, "#E3DAC4", y=-.1065, gap=.66)
        with a.at((-.62, -.1065, .60)):
            for P, c, d in (([(-.12, 0), (.12, 0), (.035, .17), (-.035, .17)], "#8FB0C8", 0), ([(-.065, .108), (-.03, .088), (0, .115), (.03, .085), (.064, .110), (.035, .17), (-.035, .17)], "#F4F2EA", 1)):
                a.put(K.Piece([(x, -.004 * d, z) for x, z in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
        for k in range(8):                                                                      # 柱脚一圈草
            W.reeds(a, r.uniform(-.85, .85), r.uniform(-.12, .16), 0, 7, r.uniform(.16, .30), .09, w=.014)
        solid(a, coll, name + "_0", (0, -.03, .55), (1.66, .20, 1.10))
    return a


def NameShoji(coll, at):
    return lakename("NameShoji", 1631, "精進湖", "LAKE SHOJI", coll, at)


def NameSai(coll, at):
    return lakename("NameSai", 1632, "西湖", "LAKE SAI", coll, at)


def NameMotosu(coll, at):
    return lakename("NameMotosu", 1633, "本栖湖", "LAKE MOTOSU", coll, at)


def NameYamanaka(coll, at):
    return lakename("NameYamanaka", 1634, "山中湖", "LAKE YAMANAKA", coll, at)


def KodakiBoard(coll, at):
    """「子抱き富士」告示：两柱、小木檐，牌面画着富士山抱着大室山。"""
    a = item("KodakiBoard", 1635)
    r = a.rng
    with a.at(at):
        for m in SIDES:
            bar(a, r, (m * .78, 0, -.4), (m * .78, 0, 1.92), .11, .11, DARK, "wood", up=(0, -1, 0), bevel=.014)
            a.b(m * .78 - .13, m * .78 + .13, -.13, .13, -.06, .07, "#A8A296", "step")
        for z in (.78, 1.70):
            bar(a, r, (-.84, .0, z), (.84, .0, z), .06, .09, DARK, "wood", bevel=.010)
        W.boards(a, r, -.72, .72, .80, 1.68, .012, OLD, .15, .02)
        with a.at((0, -.055, .85)):
            panel(a, 1.34, .78, "shoji")
        for m in SIDES:                                                                        # 两坡小檐
            for i in range(9):
                x = -1.02 + i * .255
                bar(a, r, (x, 0.0, 2.075), (x, m * .36, 1.905), .245, .024, ["#6A5444", "#5F4B3D", "#74604E"], "wood", up=(0, 0, 1), bevel=.006)
        bar(a, r, (-1.17, 0, 2.085), (1.17, 0, 2.085), .12, .05, DARK, "wood", segs=2)
        solid(a, coll, "KodakiBoard_0", (0, 0, 1.0), (1.72, .22, 2.0))
    return a


def ParkPost(coll, at):
    """黑石柱：国立公园的界标，竖着刻白字。"""
    a = item("ParkPost", 1636)
    with a.at(at):
        a.b(-.24, .24, -.20, .20, -.10, .10, "#8D8A82", "step", skip="b")
        V = np.array([(x * s, y * s * .82, z) for z, s in ((.10, .150), (1.44, .150), (1.52, .122)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        a.put(K.Piece(V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(2) for j in range(4)] + [(8, 9, 10, 11)]).box_uv(a.rng), "rock", "#3F4146", .02)
        words(a, "富士箱根伊豆国立公園", (0, .79), .100, "#EFEDE6", vert=True, y=-.127, gap=1.20)
        solid(a, coll, "ParkPost_0", (0, 0, .75), (.34, .30, 1.6))
    return a


def Monument(coll, at):
    """自然石的湖名碑：一块立着的大石头，磨平一片刻字，脚下卧着两块石头和一圈草。"""
    a = item("Monument", 1637)
    r = a.rng
    with a.at(at):
        a.put(BA_stone(r, 1.55, .62, 1.72, 5).move(0, .05, .74), "lava", "#7E7F80", .02, smooth=False)
        a.put(BA_stone(r, .85, .60, .42, 3).move(-.95, -.10, .12), "rock", "#8B887F", .03), a.put(BA_stone(r, .66, .52, .34, 3).move(.98, -.16, .09), "rock", "#97938A", .03)
        n = 20
        t = np.arange(n) * TAU / n
        P = [(.50 * np.sign(cos(q)) * abs(cos(q)) ** .55, -.355, .82 + .56 * np.sign(sin(q)) * abs(sin(q)) ** .55) for q in t]
        Q = [(x * 1.06, -.20, .82 + (z - .82) * 1.05) for x, _, z in P]
        V = np.array(P + Q)
        a.put(K.Piece(V, W.SH.orient(V, [tuple(range(n)), tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)])).box_uv(r), "rock", "#A9A8A2", .01)
        words(a, "本栖湖", (0, .82), .30, "#2F3237", vert=True, y=-.360, bold=.02, gap=1.10)
        for k in range(16):
            q = r.uniform(0, TAU)
            W.reeds(a, 1.05 * cos(q) * r.uniform(.8, 1.15), .52 * sin(q) * r.uniform(.8, 1.2), 0, 9, r.uniform(.18, .42), .10, w=.015)
        solid(a, coll, "Monument_0", (0, .02, .75), (1.45, .66, 1.75)), solid(a, coll, "Monument_1", (0, -.10, .15), (2.4, .60, .34))
    return a


def BA_stone(r, sx, sy, sz, n=3):
    return K.stone(r, sx, sy, sz, n=n, corner=.34, rough=.07, cuts=3, wear=.8, skew=.16)


# ============================================================================ 小件
def LakeBench(coll, at):
    """黑色长椅：扁钢框、竖条靠背、扶手，坐面是磨掉漆的木条。人坐着面朝 -Y。"""
    a = item("LakeBench", 1641)
    r, ir = a.rng, "#2F3134"
    with a.at(at):
        for m in SIDES:
            x = m * .72
            for P in ([(x, -.24, -.04), (x, -.25, .42)], [(x, .20, -.04), (x, .22, .42), (x, .34, .88)], [(x, -.25, .42), (x, -.24, .64), (x, .0, .66), (x, .27, .64)], [(x, -.25, .40), (x, .22, .40)], [(x, -.30, .012), (x, .28, .012)]):
                a.put(K.tube(P, .020, 6), "iron", ir, .02, smooth=True)
        for y in (-.20, -.09, .02, .13):
            bar(a, r, (-.76, y, .435), (.76, y, .435), .092, .030, ["#4A3D34", "#54463B"], "wood", segs=2, bevel=.008, chip=.010)
        for z, y in ((.50, .245), (.86, .335)):
            a.put(K.tube([(-.74, y, z), (.74, y, z)], .017, 6), "iron", ir, .02, smooth=True)
        for i in range(14):
            x = -.655 + i * .1008
            a.put(K.tube([(x, .245, .50), (x, .335, .86)], .0085, 5, caps=False), "iron", ir, .02, smooth=True)
        solid(a, coll, "LakeBench_0", (0, .02, .22), (1.52, .52, .44)), solid(a, coll, "LakeBench_1", (0, .30, .62), (1.52, .12, .56))
        PG.mark(a, "seat", "LakeBench_0", coll, (0, -.06, .455), high=.455)
    return a


def FenceLog(coll, at):
    """湖边深棕木栅栏：一段 2 米，柱在左端，三道横木；首尾相接。"""
    a = item("FenceLog", 1642)
    r = a.rng
    with a.at(at):
        log_post(a, -1.0)
        for z in (.34, .64, .93):
            p = K.tube([(-1.02, r.normal(0, .006), z), (0, r.normal(0, .010), z + r.normal(0, .008)), (1.02, r.normal(0, .006), z)], [.050, .046, .049], 8, r, .02)
            a.put(p, "bark", DARK[int(r.integers(3))], .05, smooth=True)
        solid(a, coll, "FenceLog_0", (0, 0, .55), (2.0, .16, 1.10))
    return a


def log_post(a, x):
    a.put(K.tube([(x, 0, -.40), (x, 0, .5), (x, 0, 1.10)], [.078, .074, .070], 10, a.rng, .02), "bark", DARK[1], .04, smooth=True)
    a.put(K.lathe([(.070, 0), (.066, .018), (.035, .032), (.002, .036)], 10).move(x, 0, 1.10), "wood", "#8A7461", .03, smooth=True)
    for z in (.34, .64, .93):
        a.put(K.lathe([(.013, 0), (.011, .010), (.001, .013)], 6).turn(pi / 2, 0, 0).move(x, -.073, z), "iron", "#77726A", 0, smooth=True)


def FenceEnd(coll, at):
    a = item("FenceEnd", 1643)
    with a.at(at):
        log_post(a, 0)
        solid(a, coll, "FenceEnd_0", (0, 0, .55), (.16, .16, 1.10))
    return a


def LifeRing(coll, at):
    """救生圈：木桩上一块白板，挂着红白救生圈和一捆绳。"""
    a = item("LifeRing", 1644)
    r = a.rng
    with a.at(at):
        bar(a, r, (0, 0, -.4), (0, 0, 1.75), .11, .11, OLD, "wood", up=(0, -1, 0), bevel=.014)
        a.b(-.40, .40, -.085, -.055, .72, 1.62, "#EFEBDF", "white")
        t = np.linspace(0, TAU, 33)
        p = K.tube(np.column_stack([.27 * np.cos(t), np.full(33, -.145), 1.14 + .27 * np.sin(t)]), .062, 9, caps=False, up=(0, 1, 0))
        q = np.arctan2(p.V[:, 2] - 1.14, p.V[:, 0])
        a.paint(p.box_uv(), mix(np.tile(K.srgb("#D9482F"), (len(p.V), 1)), "#F5F1E6", (np.abs(np.sin(2 * q)) < .36) * 1.0), "white", smooth=True)
        words(a, "救命浮環", (0, 1.52), .105, "#B8402C", y=-.0905, gap=1.25)
        a.put(K.lathe([(.016, 0), (.016, .11), (.022, .12), (.001, .125)], 7).turn(pi / 2, 0, 0).move(0, -.08, 1.40), "iron", "#80847F", 0, smooth=True)
        for i in range(4):
            t = np.linspace(0, TAU, 13)
            rope(a, np.column_stack([.30 + .06 * np.cos(t), np.full(13, -.105 - .012 * i), .86 + .10 * np.sin(t)]), .009)
        solid(a, coll, "LifeRing_0", (0, -.05, .95), (.80, .30, 1.7))
    return a


def FeedBox(coll, at):
    """天鹅饲料箱：木柱上一只带斜顶的小木箱，里面码着纸袋，前面投币口。"""
    a = item("FeedBox", 1645)
    r = a.rng
    with a.at(at):
        bar(a, r, (0, .05, -.4), (0, .05, .86), .12, .12, OLD, "wood", up=(0, -1, 0), bevel=.014)
        a.b(-.34, .34, -.20, .24, .84, .87, OLD[2], "wood")
        for x0, x1, y0, y1 in ((-.34, -.315, -.20, .24), (.315, .34, -.20, .24), (-.315, .315, .215, .24)):
            a.b(x0, x1, y0, y1, .87, 1.30, OLD[0], "wood")
        a.b(-.315, .315, -.20, -.18, .87, 1.00, OLD[3], "wood")
        for i in range(10):                                                                   # 一袋袋饲料
            x, y = -.25 + (i % 5) * .125, -.08 + (i // 5) * .15
            a.put(T.box(-.050, .050, -.035, .035, 0, .20, "b").turn(r.normal(0, .06), r.normal(0, .06), r.normal(0, .2)).move(x, y, .872), "paper", ["#F4EACB", "#EBDDB6"][i % 2], .03)
        for i in range(4):
            y0, y1 = .34 - .18 * i, .34 - .18 * i - .195
            z = lambda y: 1.42 - (.34 - y) * .30
            bar(a, r, (-.44, (y0 + y1) / 2, z((y0 + y1) / 2) + .02), (.44, (y0 + y1) / 2, z((y0 + y1) / 2) + .02), .20, .024, DARK, "wood", up=(0, -.29, .957), bevel=.006)
        a.b(-.30, .30, -.225, -.205, .60, .83, "#F2EEDF", "white")
        words(a, "白鳥のえさ", (0, .755), .088, "#33506B", y=-.230, gap=1.12), words(a, "百円", (0, .655), .070, "#B8402C", y=-.230, gap=1.2)
        a.b(.10, .26, -.215, -.198, .905, .975, "#8E9290", "iron"), a.b(.15, .21, -.219, -.214, .936, .944, "#26282A", "tone")
        solid(a, coll, "FeedBox_0", (0, .02, .72), (.72, .50, 1.5))
    return a


def CycleSign(coll, at):
    """共享自行车的站牌：白柱、橙红圆牌画着车轮。湖畔サイクル是编的。"""
    a = item("CycleSign", 1646)
    with a.at(at):
        a.put(K.tube([(0, 0, -.3), (0, 0, 2.12)], .030, 10), "white", "#EDEAE0", .02, smooth=True)
        with a.at((0, -.035, 1.86)):
            a.put(K.lathe([(.27, -.014), (.27, .014), (.001, .015)], 28).turn(pi / 2, 0, 0), "white", "#E2542F", 0)
            a.put(K.lathe([(.27, -.014), (.001, -.014)], 28).turn(-pi / 2, 0, 0).move(0, .0, 0), "white", "#C9482A", 0)
            for x in (-.105, .105):
                t = np.linspace(0, TAU, 17)
                a.put(K.tube(np.column_stack([x + .072 * np.cos(t), np.full(17, -.022), -.05 + .072 * np.sin(t)]), .009, 5, caps=False, up=(0, 1, 0)), "tone", "#FBF7EC", 0, smooth=True)
            for P in ([(-.105, -.022, -.05), (-.05, -.022, .06), (.06, -.022, .06), (.0, -.022, -.05), (-.05, -.022, .06)], [(.0, -.022, -.05), (.105, -.022, -.05), (.06, -.022, .06), (.075, -.022, .11), (.11, -.022, .11)], [(-.05, -.022, .06), (-.055, -.022, .10), (-.085, -.022, .10)]):
                a.put(K.tube(P, .008, 5), "tone", "#FBF7EC", 0, smooth=True)
        a.b(-.36, .36, -.050, -.032, 1.34, 1.52, "#F4F0E4", "white"), a.b(-.36, .36, -.032, -.020, 1.34, 1.52, "#D9D5C9", "white")
        words(a, "湖畔サイクル", (0, 1.43), .092, "#C9482A", y=-.055, gap=1.14)
        solid(a, coll, "CycleSign_0", (0, 0, 1.0), (.10, .10, 2.1))
    return a


def Tripod(coll, at):
    """架在平台上等日出的相机。"""
    a = item("Tripod", 1647)
    with a.at(at):
        for i in range(3):
            t = i * TAU / 3 + pi / 2
            e = A3(cos(t) * .38, sin(t) * .38, 0)
            a.put(K.tube([(cos(t) * .03, sin(t) * .03, 1.16), A3(0, 0, 1.16) * .5 + e * .5], .016, 6), "iron", "#3A3D41", .02, smooth=True), a.put(K.tube([A3(0, 0, 1.16) * .52 + e * .48, e + UP * .01], .011, 6), "iron", "#6E7276", .02, smooth=True)
        a.put(K.tube([(0, 0, .95), (0, 0, 1.36)], .015, 7), "iron", "#4A4E52", .02, smooth=True)
        a.b(-.075, .075, -.035, .040, 1.38, 1.48, "#26282B", "white"), a.b(-.030, .030, -.030, .030, 1.48, 1.515, "#26282B", "white"), a.b(-.03, .03, -.03, .03, 1.355, 1.38, "#4A4E52", "iron")
        a.put(K.lathe([(.040, 0), (.040, .07), (.046, .075), (.046, .13), (.036, .131), (.001, .118)], 14).turn(pi / 2, 0, 0).move(0, -.035, 1.43), "white", "#2B2D31", 0, smooth=True)
        a.put(K.tube([(.075, .0, 1.46), (.12, .05, 1.30), (.06, .09, 1.20), (-.06, .09, 1.22), (-.12, .05, 1.32), (-.075, 0, 1.46)], .006, 5), "cloth", "#C9543A", 0, smooth=True)
        solid(a, coll, "Tripod_0", (0, 0, .7), (.42, .42, 1.4))
    return a


def Stake(coll, at):
    """滩上的系船桩：半截旧木桩，绕着缆，旁边盘一卷。"""
    a = item("Stake", 1648)
    with a.at(at):
        pile(a, 0, 0, .62, -.5, .085, OLD[1], True)
        for q in (.36, .395, .43):
            a.put(K.lathe([(.082, -.018), (.106, 0), (.082, .018)], 10).move(0, 0, q), "straw", "#CDBB92", .04, smooth=True)
        rope(a, [(.09, 0, .36), (.24, -.06, .12), (.34, -.10, .02), (.42, -.12, .015)]), coil(a, .55, -.16, .0, .17, 4)
        solid(a, coll, "Stake_0", (0, 0, .32), (.18, .18, .64))
    return a


def LampPost(coll, at):
    """岸边的木灯柱，两米二。"""
    a = item("LampPost", 1649)
    with a.at(at):
        a.b(-.13, .13, -.13, .13, -.10, .08, "#A8A296", "step", skip="b")
        lantern_post(a, coll, "LampPost_0", 0, 0, .05, 1.95)
        solid(a, coll, "LampPost_0", (0, 0, 1.1), (.18, .18, 2.3))
    return a


def Driftwood(coll, at):
    a = item("Driftwood", 1650)
    r = a.rng
    with a.at(at):
        P = np.array([(-1.15, .10, .10), (-.6, .02, .115), (0, -.05, .10), (.55, .03, .13), (1.05, .18, .20)])
        a.put(K.tube(P, [.055, .095, .105, .085, .040], 9, r, .10), "bark", "#B0A594", .03, smooth=True)
        for p, q, w in (((-.45, .02, .16), (-.62, -.26, .42), .034), ((.35, 0, .15), (.62, -.34, .30), .030), ((.62, .06, .16), (.72, .34, .50), .026), ((-.9, .07, .12), (-1.22, .30, .22), .026)):
            a.put(K.tube([p, (A3(*p) + A3(*q)) / 2 + r.normal(0, .03, 3), q], [w, w * .7, w * .25], 6, r, .08), "bark", "#B8AE9D", .04, smooth=True)
        solid(a, coll, "Driftwood_0", (0, 0, .10), (2.0, .24, .22))
    return a


def pebbles(name, seed, pal, n, rad, big, coll, at):
    """一滩石子：扁圆的卵石，大小掺着，越靠边越小。"""
    a = item(name, seed)
    r = a.rng
    with a.at(at):
        for i in range(n):
            q, t = rad * math.sqrt(r.random()), r.uniform(0, TAU)
            s = r.uniform(.05, big) * (1.15 - .5 * q / rad)
            p = K.stone(r, s, s * r.uniform(.65, .95), s * r.uniform(.40, .62), n=1, corner=.40, rough=.05, cuts=0, wear=.2)
            a.put(p.turn(r.normal(0, .12), r.normal(0, .12), r.uniform(0, 3)).move(q * cos(t), q * sin(t), s * .12), "rock", pal[int(r.integers(len(pal)))], .06, smooth=True)
    return a


def Pebbles_0(coll, at):
    return pebbles("Pebbles_0", 1661, ["#8C8881", "#A19C92", "#77756F", "#B3AC9E", "#948A7C"], 20, 1.0, .19, coll, at)


def Pebbles_1(coll, at):
    return pebbles("Pebbles_1", 1662, ["#A8A297", "#8A867E", "#C1BAAB", "#6E6C68", "#9C8F80"], 24, 1.25, .14, coll, at)


def Rock(name, seed, s, coll, at):
    a = item(name, seed)
    with a.at(at):
        a.put(BA_stone(a.rng, s[0], s[1], s[2], 4).move(0, 0, s[2] * .26), "lava", "#7D7C79", .03)
        a.put(BA_stone(a.rng, s[0] * .45, s[1] * .5, s[2] * .45, 3).move(s[0] * .55, -s[1] * .25, s[2] * .06), "lava", "#8B8984", .03)
        solid(a, coll, name + "_0", (0, 0, s[2] * .3), (s[0] * .86, s[1] * .86, s[2] * .8))
    return a


def Rock_0(coll, at):
    return Rock("Rock_0", 1663, (.95, .72, .62), coll, at)


def Rock_1(coll, at):
    return Rock("Rock_1", 1664, (.62, .50, .38), coll, at)


def susuki(name, seed, n, hmax, plumes, coll, at, green=False):
    """芒草：一丛细长叶往外弯，抽出十来枝穗。穗子是一缕缕往一边垂的银白细毛，开得蓬松，逆光发亮。"""
    a = item(name, seed)
    r = a.rng
    pal = ("#CDB869", "#DBC67F", "#BBA95F", "#A3AC58", "#E6D595")
    with a.at(at):
        for i in range(n):                                                                    # 叶
            t, q = r.uniform(0, TAU), .24 * math.sqrt(r.random())
            h, lean = hmax * r.uniform(.45, .84), r.uniform(.18, .72)
            e, s = A3(cos(t), sin(t), 0), A3(-sin(t), cos(t), 0) * r.uniform(.0085, .0145)
            u = np.linspace(0, 1, 5)
            c = A3(q * cos(t), q * sin(t), -.04) + np.outer(lean * h * u ** 1.8, e) + np.outer(h * (u - .42 * lean * u ** 2.6), UP)
            wd = np.array([.8, 1.0, .85, .5])[:, None]
            V = np.concatenate([c[:-1] - s * wd, c[:-1] + s * wd, c[-1:]])
            F = [(j, 4 + j, 5 + j, j + 1) for j in range(3)] + [(3, 7, 8)]
            tt = np.r_[u[:-1], u[:-1], 1.0]
            a.paint(K.Piece(V, F, None, np.zeros((15, 2))), K.srgb(pal[int(r.integers(5))])[None] * (.70 + .48 * tt)[:, None], "plant", nrm=np.tile(unit(A3(-.5, -.5, .9) + .35 * e), (9, 1)), sway=.17 * tt ** 1.6 * h / 1.6, occ=.4)
        wind = r.uniform(-.4, .4)
        for i in range(plumes):                                                               # 穗
            t, q = r.uniform(0, TAU), .16 * math.sqrt(r.random())
            h, lean = hmax * r.uniform(.84, 1.06), r.uniform(.05, .20)
            e = unit(A3(cos(t), sin(t), 0) + .8 * A3(cos(wind), sin(wind), 0))
            u = np.linspace(0, 1, 5)
            c = A3(q * cos(t), q * sin(t), -.04) + np.outer(lean * h * u ** 2.0, e) + np.outer(h * u, UP)
            a.put(K.tube(c, [.0045, .004, .0035, .003, .002], 3, caps=False), "plant", "#BCA766", .05, sway=np.repeat(.17 * u ** 1.6 * h / 1.6, 3), occ=.3)
            d = unit(c[-1] - c[-2])
            L = hmax * r.uniform(.17, .23)
            m = 66
            k = np.sort(r.uniform(0, 1, m))
            P = c[-1] - np.outer((1 - k) * L * .9, d)
            b = r.uniform(0, TAU, m)
            D = np.column_stack([np.cos(b), np.sin(b), np.zeros(m)]) * .34 + e * .62 + UP * np.linspace(.95, .55, m)[:, None]
            BA.leaves(a, P, D, L * (.98 - .42 * k), .021, BA.shades_of(r, ("#EFE3C8", "#E3D2AE", "#F6EEDC", "#D8C49A"), m), nrm=np.tile(unit(A3(-.5, -.5, .9)), (m, 1)), sway=.20 * h / 1.6, tip=1.16, fold=.40)
    return a


def Susuki_0(coll, at):
    return susuki("Susuki_0", 1671, 104, 1.62, 13, coll, at)


def Susuki_1(coll, at):
    return susuki("Susuki_1", 1672, 84, 1.30, 8, coll, at)


def Susuki_2(coll, at):
    return susuki("Susuki_2", 1673, 66, .88, 2, coll, at)


def ShareBike(coll, at):
    """共享自行车：橙红车架、白前筐，借 m8_shop 的买菜车；斜着支在脚撑上。"""
    s8 = K.load("m8_shop")
    s8.M = s8.T.M = s8.Mats()                                                                # 它自己带着一套 m5_town，和这边互不影响
    a = s8.Asm("ShareBike", 1681)
    with a.at(at):
        s8.bike(a, 0, 0, 0, "#DE4F2C", .07, True, None, False)
        for m in SIDES:                                                                      # 后轮挡板上的白牌
            a.b(m * .052 - .004, m * .052 + .004, .30, .60, .38, .52, "#F4F0E4", "paint")
    W.SH.helper("COL", "ShareBike_0", coll, c=A3(*at) + (0, 0, .50), size=(.36, 1.62, 1.0), yaw=0.0)
    ob = a.done(coll, occ=0)
    ob.data.transform(K.Matrix.Translation(-K.Vector(at)))
    ob.location = at
    bpy.context.view_layer.update()
    K.bake_occ(ob, dist=.5, rays=32, floor=False)
    print("   %-16s %6d 面" % ("ShareBike", K.tris_of(ob)), flush=True)
    return None


# ============================================================================ 入口
ITEMS = [ShareBike, BoatBlue, BoatWhite, BoatOld, MooredBoat, TarpBoat, Pier, Dock, ObsDeck, NameShoji, NameSai, NameMotosu, NameYamanaka, KodakiBoard, ParkPost, Monument, LakeBench, FenceLog, FenceEnd, LifeRing, FeedBox, CycleSign, Tripod, Stake, LampPost, Driftwood,
         Pebbles_0, Pebbles_1, Rock_0, Rock_1, Susuki_0, Susuki_1, Susuki_2]
SLOT = {f.__name__: (6.0 * (i % 7), 9.0 * (i // 7) + (30 if f.__name__ != "Pier" else 0) - (0 if f.__name__ != "Pier" else 12), 0.0) for i, f in enumerate(ITEMS)}


def shore(coll):
    for f in ITEMS:
        n = f.__name__
        if ONLY and n not in ONLY:
            continue
        a = f(coll, SLOT[n])
        if a is not None:
            a.close(coll, .6 if n not in ("Pier", "ObsDeck", "Dock") else .9, at=SLOT[n])


def shore_far(coll):
    """远景剪影：和近景同名，只剩大块。纯顶点色一种材质。"""
    def B(a, x0, x1, y0, y1, z0, z1, col):
        a.b(x0, x1, y0, y1, z0, z1, col, "tone", skip="b")
    def one(name, fn):
        a = item(name, 9)
        fn(a)
        a.close(coll, 0)
    def pier(a):
        B(a, -.95, .95, -27, 3.7, .60, .84, "#A79A86"), B(a, -2.1, 2.1, -30.4, -27, .60, .84, "#A79A86")
        for y in np.arange(2.2, -30.4, -3.05):
            B(a, -.95, .95, y - .10, y + .10, -.3, .60, "#6B5C4E")
        for x, y in ((1.12, -2.5), (1.12, -15.5), (-1.8, -27.5)):
            B(a, x - .09, x + .09, y - .09, y + .09, .8, 2.5, "#5B4638")
    def dock(a):
        B(a, -1.2, 1.2, -6.6, 2.7, .42, .64, "#6F6153")
        for y in (.6, -2.0, -4.4, -6.35):
            for m in SIDES:
                B(a, m * 1.1 - .1, m * 1.1 + .1, y - .1, y + .1, -.3, 1.12, "#5B4638")
    def deck_(a):
        B(a, -3.6, 3.6, -2.6, 0, .18, .37, "#A79A86"), B(a, -3.6, 3.6, 0, 2.3, .30, .69, "#A79A86")
        for z in (.62, .90, 1.18, 1.42):
            B(a, -3.5, 3.5, -2.56, -2.48, z - .04, z + .04, "#7A6654")
        for x in np.linspace(-3.5, 3.5, 6):
            B(a, x - .05, x + .05, -2.57, -2.47, .36, 1.42, "#7A6654")
        for m in SIDES:
            B(a, m * 3.5 - .03, m * 3.5 + .03, -2.5, 2.2, 1.40, 1.60, "#7A6654")
    def boat(col, low=0.0, flip=False):
        def fn(a):
            h = Hull()
            n, G = len(h.y), (0, .35, .7, 1)
            for m in SIDES:
                V = np.concatenate([h.skin(g) * (m, 1, 1) for g in G]) + (0, 0, low)
                F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(3) for j in range(0, n - 1)]
                V[:, 2] = (.55 - V[:, 2]) if flip else V[:, 2]
                F = F if (m > 0) != flip else [f[::-1] for f in F]
                a.put(K.Piece(V, F).box_uv(), "tone", col, 0, smooth=True, occ=0)
            z = float(h.zs.mean()) - .06 + low
            if not flip:
                P = [(x * s, y, z) for s, l in ((-1, list(zip(h.b, h.y))), (1, list(zip(h.b, h.y))[::-1])) for x, y in l]
                a.put(K.Piece(P[::-1] if np.cross(np.subtract(P[3], P[0]), np.subtract(P[12], P[0]))[2] < 0 else P, [tuple(range(len(P)))]).box_uv(), "tone", "#8C7B62", 0, occ=0)
        return fn
    one("Pier", pier), one("Dock", dock), one("ObsDeck", deck_)
    one("BoatBlue", boat("#3F78A8")), one("BoatWhite", boat("#E6E2D6")), one("BoatOld", boat("#7FA08D")), one("MooredBoat", boat("#EDE3BF", -.125)), one("TarpBoat", boat("#8DBFD8", 0, True))
    def fence(a):
        for z in (.34, .64, .93):
            B(a, -1, 1, -.05, .05, z - .045, z + .045, "#5B4638")
        B(a, -1.07, -.93, -.07, .07, 0, 1.12, "#5B4638")
    one("FenceLog", fence)


def main():
    names = K.argv() or ["shore", "shore_far"]
    K.stage(floor="#6BAC27" if SHOT else None)
    W.use_mats()
    for n in names:
        coll = K.ensure_coll("AST_M16_" + n)
        globals()[n](coll)
        bpy.context.view_layer.update()
        for o in coll.objects:
            if o.type == "MESH":
                q = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", q)
                if not np.isfinite(q).all():
                    raise SystemExit("%s 有坏点" % o.name)
        if not ONLY:
            st = X.export(n, coll)
            print("【%s】三角 %d，bin %.2f MB" % (n, st["tris"], st["bytes"] / 1e6), flush=True)
            if st["bytes"] > (7e4 if n.endswith("_far") else 5e6):
                raise SystemExit("超了")
        if SHOT and n == "shore":
            shots(coll)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


def shots(coll):
    """检查图：每件单独看，两三个角度，拼成一张。"""
    for o in coll.objects:
        if o.name.startswith(("COL_", "WALK_")):
            o.hide_render = True
    V, names = K.Vector, [f.__name__ for f in ITEMS if not ONLY or f.__name__ in ONLY]
    eyes = dict(Pier=[((-7.5, 9.5, 3.4), (0, -9, .4), 26), ((-2.2, 7.5, 2.3), (.4, -3, .7), 30), ((-6, -33, 2.6), (0, -28, .7), 34)], Dock=[((-6.5, -9.0, 2.6), (0, -2.2, .4), 32), ((3.8, 3.2, 2.2), (0, -2.8, .4), 30)], ObsDeck=[((-7.5, -8.5, 3.0), (0, 0, .6), 32), ((5.5, 6.8, 3.0), (0, 0, .6), 32), ((0, .9, 2.35), (0, -2.4, 1.1), 32)])
    fs = []
    for n in names:
        o = coll.objects[n]
        at = np.array(o.location)
        d = max(o.dimensions[0], o.dimensions[1], o.dimensions[2])
        for eye, look, lens in eyes.get(n) or [((-d * 1.0, -d * 1.45, d * .62 + .5), (0, 0, o.dimensions[2] * .42), 36)]:
            fs.append(K.shoot(os.path.join(SHOT, "i%02d.png" % len(fs)), V(at + eye), V(at + look), lens, (760, 560), 8))
    for k in range(0, len(fs), 9):
        K.montage(os.path.join(SHOT, "shore_%d.png" % (k // 9)), fs[k:k + 9], 3, (760, 560))


if __name__ == "__main__":
    main()
