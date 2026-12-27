"""《风过青湾》M16 西湖いやしの里根場：富士山脚下的茅葺屋村落 nenba，远景 nenba_far。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_nenba.py -- nenba nenba_far

坐标：Z 朝上、米；原点在场地正中，−Y 是坡下、入口、富士山方向。z=0 是场地的中间高度，网页里的地形已经挖到下面去了，地面全部由这里铺，四边接回原来的山坡（NAT 表）。
工具借 m13_waters（以及它带进来的 m8_bath、m5_town、m5_pagoda、m4_kit）。地面 = 原坡面 + 一块块台地、路、溪沟按次序盖上去（PATCH），高差超过三十厘米的边自动砌石垣。
房子三种体量（大屋、中屋、小店）各建一份网格，按 HOUSES 摆十处，屋面换三种新旧；碰撞和标记逐栋另给。大屋和小店能走进去。
调试：M16_SHOT=<目录> 出检查图；M16_VIEWS=a,b 只出这几张；M16_PART=ground,houses,works,plants 只建几块（不导出）；M16_DRAFT=1 不烘遮蔽；M16_CHECK=1 沿主要路线走一遍，查可站面、碰撞、头顶。

尺寸依据
  查到的：根場集落 1966 年毁于台风引发的泥石流，2006 年起按原样重建，约二十栋；屋顶是郡内一带的兜造り。旧渡辺住宅（根場 2753，登录文化财）：兜造风茅葺，芝棟，正面 14 m、进深 9.7 m，
    一头土间、中间板间广间、另一头座敷，屋顶里两层养蚕。https://www.pref.yamanashi.jp/bunka/bunkazaihogo/bunkazai_data/yamanashinobunkazai_ty0068.html
  看照片估的：屋顶坡度、檐厚、窗带高、屋脊叉木的间距；石垣、溪沟、水池、望楼的尺寸和相互位置。平面不是测绘的，按 96×76 米的场地重排过。店名都是虚构的。
"""
import contextlib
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
BA, R, T, K, X, PG, SH = W.BA, W.R, W.T, W.K, W.X, W.PG, W.SH

import bpy
import numpy as np

pi, cos, sin, TAU, A3, unit = math.pi, math.cos, math.sin, 2 * math.pi, T.A3, K.unit
mix, nz, ss, sdf, arr2, rect = BA.mix, BA.nz, BA.ss, BA.sdf, BA.arr2, W.rect
solid, mark, deck, words = W.solid, W.mark, W.deck, W.words
ENV = os.environ.get
SHOT, PART = ENV("M16_SHOT", ""), [q for q in ENV("M16_PART", "").split(",") if q]
W.DRAFT = bool(ENV("M16_DRAFT"))
PRE = "TEX_M16_nenba_"
UP, SIDES = A3(0, 0, 1), (-1, 1)
BX, BY = 48.0, 38.0

# ============================================================================ 地形
# 没压平以前的山坡（ctx/nenba.json）：行 v = −38 起每 4 米，列 u = −48 起每 8 米
NAT = np.array([
    [-5.2, -6.0, -7.0, -7.8, -8.3, -8.4, -8.4, -8.2, -8.0, -8.0, -8.1, -8.2, -8.0], [-5.0, -5.8, -6.7, -7.5, -8.0, -8.2, -8.1, -7.8, -7.6, -7.5, -7.6, -7.5, -7.1], [-4.9, -5.5, -6.4, -7.2, -7.7, -7.8, -7.7, -7.4, -7.2, -7.0, -7.0, -6.5, -5.4],
    [-4.6, -5.2, -6.0, -6.8, -7.3, -7.4, -7.3, -7.0, -6.6, -6.4, -6.2, -5.3, -3.6], [-4.5, -5.0, -5.7, -6.4, -6.8, -6.9, -6.8, -6.4, -6.0, -5.7, -5.6, -3.9, -1.2], [-4.3, -4.7, -5.2, -5.9, -6.3, -6.4, -6.2, -5.8, -5.3, -4.9, -4.5, -2.7, 0.4],
    [-4.1, -4.3, -4.7, -5.3, -5.7, -5.8, -5.6, -5.1, -4.5, -4.0, -3.6, -1.7, 1.7], [-3.8, -3.9, -4.2, -4.6, -4.9, -5.0, -4.9, -4.4, -3.7, -2.9, -2.2, -0.6, 2.5], [-3.4, -3.3, -3.5, -3.9, -4.2, -4.2, -4.0, -3.6, -2.8, -1.9, -0.8, 0.4, 3.3],
    [-3.0, -2.8, -2.8, -3.0, -3.2, -3.3, -3.2, -2.7, -1.9, -0.7, 0.6, 1.6, 4.2], [-2.4, -1.9, -1.9, -2.1, -2.0, -2.2, -2.2, -1.7, -0.9, 0.4, 2.0, 3.0, 5.1], [-1.7, -0.7, -0.6, -0.7, -0.7, -1.1, -1.2, -0.7, 0.1, 1.5, 3.3, 4.3, 5.8],
    [-0.4, 0.9, 0.9, 0.7, 0.8, 0.3, 0.0, 0.4, 1.2, 2.5, 4.3, 5.6, 6.9], [1.1, 2.6, 2.6, 2.3, 2.3, 1.8, 1.2, 1.6, 2.2, 3.6, 5.4, 7.1, 8.0], [2.7, 4.4, 4.5, 4.0, 3.9, 3.2, 2.8, 2.9, 3.4, 4.7, 6.6, 8.6, 9.7],
    [4.6, 6.3, 6.4, 5.8, 5.3, 4.5, 4.3, 4.3, 4.6, 5.7, 7.8, 10.2, 11.7], [5.3, 7.9, 8.3, 7.7, 6.8, 6.0, 5.8, 5.8, 5.8, 6.7, 8.7, 11.6, 13.5], [6.1, 9.6, 10.4, 9.6, 8.4, 7.5, 7.2, 7.3, 7.0, 7.5, 9.3, 12.3, 15.0],
    [6.4, 10.6, 12.3, 11.6, 10.0, 9.0, 8.8, 8.7, 8.1, 8.2, 9.6, 12.7, 16.4], [6.4, 11.3, 14.0, 13.7, 12.1, 10.9, 10.5, 10.3, 9.4, 9.1, 10.0, 12.6, 16.4]])


def nat(x, y):
    u, v = np.clip((np.asarray(x, float) + 48) / 8, 0, 11.999), np.clip((np.asarray(y, float) + 38) / 4, 0, 18.999)
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    return (NAT[j, i] * (1 - a) + NAT[j, i + 1] * a) * (1 - b) + (NAT[j + 1, i] * (1 - a) + NAT[j + 1, i + 1] * a) * b


def soft(P, n=2, step=.7):
    """多边形磨圆角。"""
    P = np.asarray(P, float).reshape(-1, 2)
    for _ in range(n):
        Q = np.roll(P, -1, 0)
        P = np.stack([P * .80 + Q * .20, P * .20 + Q * .80], 1).reshape(-1, 2)
    return BA.ccw(BA.resample(P, step, True))


def along(Q, L):
    """点到折线 L（n,2+）的距离、最近处的里程。"""
    A, B = L[:-1, :2], L[1:, :2]
    e = B - A
    l2 = np.maximum((e * e).sum(1), 1e-9)
    s0 = np.r_[0, np.cumsum(np.sqrt(l2))]
    D, M_ = np.empty(len(Q)), np.empty(len(Q))
    for i in range(0, len(Q), 8000):
        q = Q[i:i + 8000, None]
        t = np.clip(((q - A) * e).sum(2) / l2, 0, 1)
        d = np.sqrt((((q - A) - e * t[..., None]) ** 2).sum(2))
        k = d.argmin(1)
        r = np.arange(len(k))
        D[i:i + 8000], M_[i:i + 8000] = d[r, k], s0[k] + t[r, k] * np.sqrt(l2[k])
    return D, M_


class Patch:
    """盖在坡面上的一块。loop 台地（闭合多边形）或 line 带子（路、溪：x, y, z 的折线，半宽 hw）；h 台面高（数或函数）；w 边上多宽之内落回原来的高度。
    ground 这块铺什么；wall 高差大的边要不要砌石垣。"""

    def __init__(self, name, loop=None, h=0.0, line=None, hw=1.0, w=.26, ground="grass", wall=True):
        self.name, self.w, self.ground, self.wall, self.hw = name, w, ground, wall, hw
        self.loop = None if loop is None else soft(loop)
        if line is not None:
            L = np.asarray(line, float)
            self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[:, :2], axis=0), axis=1))]
            self.L = L
        else:
            self.L = None
        q = self.loop if line is None else self.L[:, :2]
        g = w + .1 + (0 if line is None else hw)
        self.lo, self.hi = q.min(0) - g, q.max(0) + g
        self.hf = h if callable(h) else (lambda x, y: np.full(np.shape(x), float(h)))

    def sd(self, Q):
        if self.L is None:
            return sdf(Q, self.loop)
        return along(Q, self.L)[0] - self.hw

    def lay(self, Q, z):
        m = np.flatnonzero((Q >= self.lo).all(1) & (Q <= self.hi).all(1))
        if not len(m):
            return z
        q = Q[m]
        if self.L is None:
            s, h = sdf(q, self.loop), self.hf(q[:, 0], q[:, 1])
        else:
            d, t = along(q, self.L)
            s, h = d - self.hw, np.interp(t, self.s, self.L[:, 2])
        k = 1 - np.clip(s / self.w, 0, 1)
        if self.w > .4:
            k = k * k * (3 - 2 * k)
        z = z.copy()
        z[m] = z[m] * (1 - k) + h * k
        return z


def flat_line(P, step=.5):
    """路的中线：x, y 走样条，z 按节点之间直线插。"""
    P = np.asarray(P, float)
    q = BA.spline_open(P[:, :2], .12)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    at = [0]
    for p in P[1:-1]:                                                            # 每个节点落在曲线的哪一处
        i = at[-1] + int(np.argmin(np.linalg.norm(q[at[-1]:] - p[:2], axis=1)))
        at.append(max(i, at[-1] + 1))
    at.append(len(q) - 1)
    t = np.unique(np.r_[np.arange(0, s[-1], step), s[at], s[-1]])
    return np.column_stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1]), np.interp(t, s[at], P[:, 2])]), s[at]


PLAZA = -8.05
# 主路：x, y, z；FL 里是台阶段（从第几个点到下一个点）
MAIN = [(0, -38, -8.42), (0, -29.5, PLAZA), (-2.4, -24.6, -7.35), (-3.6, -17.6, -6.3), (-3.4, -13.6, -5.75), (-3.0, -9.4, -3.85), (-2.6, -2.2, -3.15), (-2.8, .4, -3.0), (-3.6, 5.5, -.75), (-4.0, 10.4, -.45), (-3.6, 15.2, 1.7), (-.6, 18.6, 2.4), (1.2, 20.8, 2.75), (.8, 26.3, 5.25), (.4, 28.6, 5.4)]
MAIN_FL = (4, 7, 9, 12)
WEST = [(-20.5, -25.4, -6.5), (-25.2, -23.6, -6.35), (-26.8, -18.6, -5.65), (-26.6, -13.0, -4.85), (-26.2, -8.0, -4.2), (-25.4, -2.6, -3.35), (-25.6, .6, -2.95), (-26.6, 5.4, -.75), (-25.2, 7.8, -.5)]
WEST_FL = (6,)
EAST = [(24.2, 3.4, .3), (28.6, 2.2, .05), (30.2, -1.6, -1.0), (30.4, -5.6, -2.6), (29.6, -9.8, -3.1), (27.0, -12.0, -3.3)]
EAST_FL = (2,)
DOWN = [(9.4, -11.9, -3.35), (8.2, -13.6, -3.55), (7.4, -17.6, -5.55), (6.2, -17.9, -5.75), (4.8, -16.2, -5.8), (2.4, -15.2, -5.85), (-3.4, -15.0, -5.92)]
DOWN_FL = (1,)
UPW = [(.2, 19.5, 2.55), (-1.8, 19.8, 2.75), (-5.0, 20.0, 3.9), (-7.4, 20.0, 3.9)]
UPW_FL = (1,)
SHOP = [(12.6, -33.0, PLAZA), (12.6, -31.8, PLAZA), (12.6, -28.2, -6.4), (12.6, -26.6, -6.4)]
SHOP_FL = (1,)
PLAT = [(6.2, 29.2, 5.4), (7.2, 29.2, 5.4), (9.2, 29.0, 4.5), (10.4, 28.8, 4.5)]
PLAT_FL = (1,)
PONDE = [(6.4, 3.55, -.55), (7.8, 3.5, -.55), (9.6, 3.4, .3), (12.0, 3.4, .3)]
PONDE_FL = (1,)
PONDW = [(-4.0, 7.4, -.58), (-2.75, 6.1, -.56), (-1.75, 4.5, -.55), (.4, 3.5, -.55), (3.4, 3.42, -.55), (5.6, 3.48, -.55), (6.8, 3.54, -.55)]
ROUTE = dict(main=(MAIN, MAIN_FL, 1.25, "path"), west=(WEST, WEST_FL, .80, "earth"), east=(EAST, EAST_FL, .80, "earth"), down=(DOWN, DOWN_FL, .85, "earth"), upw=(UPW, UPW_FL, .85, "earth"), shop=(SHOP, SHOP_FL, 1.0, "earth"), plat=(PLAT, PLAT_FL, .9, "earth"), ponde=(PONDE, PONDE_FL, .9, "earth"), pondw=(PONDW, (), .62, "earth"))

# 溪：从观景台石垣脚下的出水口下来，穿过水池，最后钻进广场底下的暗渠。每一段一个水面高，段与段之间是跌水
CREEK = [(4.7, 26.1), (4.9, 23.0), (5.3, 19.4), (4.5, 16.2), (4.2, 12.6), (4.4, 8.0), (4.7, 4.0), (4.8, 1.6), (4.6, -3.0), (3.6, -7.5), (2.7, -12.5), (2.2, -19.0), (2.6, -23.0), (3.3, -28.2)]
CREEK_WL = [(26.6, 3.55), (21.6, 2.35), (17.2, .75), (13.1, None), (2.35, -3.35), (-3.0, -4.15), (-7.6, -5.15), (-12.6, -6.22), (-19.0, -7.15), (-23.6, -8.55), (-28.3, None)]          # (从 y 起, 水面高)，None 是水池和暗渠
CREEK_HW = .66
POND_WL = -.98
POND = BA.spline_loop(arr2(-1.4, 5.6, 1.7, 4.4, 5.3, 4.5, 7.5, 6.3, 7.4, 9.4, 5.7, 11.6, 2.7, 12.2, -.2, 11.0, -1.8, 8.4), .5)

HOUSES = [                                                                       # 名字, 房型, x, y, 地坪高, 朝向, 茅草新旧
    ("ohya", "A", -14.6, -18.7, -6.5, .03, 0), ("sato", "C", 12.6, -21.6, -6.4, pi / 2, 1), ("ori", "B", -13.5, -4.7, -3.7, -.05, 2), ("ueya", "A", 18.7, -5.3, -3.3, -.04, 1), ("kura", "A", -15.4, 8.3, -.5, .02, 2),
    ("soba", "B", 16.2, 8.7, .3, .06, 0), ("sue", "B", -15.4, 23.0, 3.9, .02, 1), ("kaori", "C", 14.2, 23.2, 4.5, pi / 2 + .08, 0), ("nishi", "B", -36.2, -12.6, -4.2, pi / 2 - .12, 1), ("hana", "C", 35.2, -13.6, -3.2, pi / 2 - .1, 2)]
MILL_AT = (7.7, -.9, -2.75)
TOWER = (-10.8, -35.3)


def patches():
    L = []
    t = lambda name, x0, x1, y0, y1, h, **k: L.append(Patch(name, arr2(x0, y0, x1, y0, x1, y1, x0, y1), h, **k))
    L.append(Patch("park", arr2(-43, -37.0, -30, -37.2, -16.0, -37.2, -14.6, -29.0, -29, -28.6, -42, -28.0), lambda x, y: -6.95 - .088 * (np.asarray(x) + 28) + .055 * (np.asarray(y) + 33), w=1.2, ground="asphalt", wall=False))
    L.append(Patch("plaza", arr2(-14.5, -37.4, 17, -37.4, 17.5, -29.4, 8, -27.7, -12, -27.9), PLAZA, ground="gravel"))
    L.append(Patch("t1w", arr2(-23.4, -26.6, -5.4, -26.6, -5.2, -20, -5.6, -12.8, -23.2, -12.6), -6.5))
    t("t1e", 7.9, 19.4, -28.3, -16.4, -6.4)
    t("wf", -44.0, -28.6, -20.6, -4.6, -4.2)
    t("ef", 29.6, 41.6, -21.8, -7.2, -3.2)
    t("t2w", -22.6, -5.4, -12.4, .2, -3.7)
    L.append(Patch("t2e", arr2(9.5, -13.3, 28.2, -13.2, 28.4, 1.6, 10.2, 1.8, 9.6, -3.0), -3.3))
    t("mill", 6.0, 9.6, -3.4, 1.6, MILL_AT[2])
    t("saien", -43.0, -29.2, -2.6, 7.0, lambda x, y: -1.9 + .10 * np.asarray(y), w=1.5, wall=False)
    t("t3w", -25.6, -5.6, .5, 14.9, -.5)
    t("t3c", -7.6, 10.4, 2.6, 13.0, -.55)
    t("t3e", 9.4, 25.4, 2.3, 14.6, .3)
    t("hanaw", -24.4, -6.4, 14.9, 16.5, 1.75)
    t("hanae", 9.4, 24.0, 14.6, 16.4, 2.45)
    t("ue", -5.4, 6.9, 18.2, 26.7, lambda x, y: 2.45 + .29 * (np.asarray(y) - 18.2))
    t("t4w", -23.6, -5.6, 16.6, 28.2, 3.9)
    t("t4e", 7.1, 21.4, 16.4, 30.2, 4.5)
    t("nw", -43.0, -28.4, 10.4, 17.6, lambda x, y: 2.0 + .16 * (np.asarray(y) - 14), w=1.6, wall=False)
    t("dai2", -8.2, 8.0, 33.9, 35.3, 7.0)
    L.append(Patch("dai", arr2(-6.6, 26.7, 6.9, 26.7, 7.1, 33.8, -6.4, 33.8), 5.4, ground="gravel"))
    for n, (P, fl, hw, g) in ROUTE.items():
        line, at = flat_line(P)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line[:, :2], axis=0), axis=1))]
        z = line[:, 2].copy()
        for i in fl:                                                             # 台阶段：地面压低一点，藏在踏步底下
            z -= .07 * np.minimum(ss(at[i], at[i] + .3, s), 1 - ss(at[i + 1] - .3, at[i + 1], s))
        L.append(Patch(n, line=np.column_stack([line[:, :2], z]), hw=hw, w=.30 if n in ("main", "shop", "plat") else .5, ground=g))
    L.append(Patch("pond", POND, POND_WL - .62, w=.24, ground="bed"))
    L[-1].loop = POND
    P, sp = creek()
    L.append(Patch("creek", line=P, hw=CREEK_HW, w=.22, ground="bed"))
    return L


def creek():
    """溪沟的中线（x, y, 沟底高）和各段 [(里程起, 止, 水面高)]。"""
    q = BA.spline_open(np.asarray(CREEK, float), .25)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    at = lambda y: float(np.interp(-y, -q[:, 1], s))
    seg = []
    for (y0, wl), (y1, _) in zip(CREEK_WL[:-1], CREEK_WL[1:]):
        seg.append((at(y0), at(y1), wl))
    t, z = [], []
    for a, b, wl in seg:
        t += [a + (.18 if t else 0), b]
        z += [(POND_WL if wl is None else wl) - (.62 if wl is None else .30)] * 2
    ts = np.unique(np.r_[s, t])
    P = np.column_stack([np.interp(ts, s, q[:, 0]), np.interp(ts, s, q[:, 1]), np.interp(ts, t, z)])
    return P, seg


PT = []


def Z(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    Q = np.stack([x.ravel(), y.ravel()], 1)
    n = nat(*Q.T) + .10 * nz(Q[:, 0], Q[:, 1], .22, 31)
    z = n.copy()
    if not PT:
        PT.extend(patches())
    for p in PT:
        z = p.lay(Q, z)
    e = np.minimum(BX - np.abs(Q[:, 0]), BY - np.abs(Q[:, 1]))
    n = nat(*Q.T)
    return (n + (z - n) * ss(.1, 2.6, e)).reshape(x.shape)


def gz(x, y):
    return float(Z(x, y))


HALF = dict(A=(6.8, 4.3), B=(5.2, 3.5), C=(3.4, 2.8))
YARD = [rect(-22.9, -5.7, -26.3, -23.2), rect(-22.1, -5.7, -12.1, -8.3), rect(9.9, 28.0, -12.9, -9.7), rect(-25.2, -5.4, .8, 3.8), rect(9.8, 25.0, 2.6, 5.0), rect(-23.2, -5.9, 16.9, 19.2), rect(7.4, 21.1, 16.7, 19.2), rect(8.2, 19.1, -28.0, -25.0), rect(30.0, 41.2, -21.4, -17.2), rect(-32.2, -28.9, -20.2, -5.0), rect(7.4, 10.0, 18.8, 29.9), rect(6.3, 9.3, -3.1, 1.3)]


def turned(P, x, y, yaw):
    P = np.asarray(P, float)
    return P @ np.array([[cos(yaw), sin(yaw)], [-sin(yaw), cos(yaw)]]) + [x, y]


def plots():
    """房子底下、院子里：踩实的土。"""
    out = [soft(p, 1, .8) for p in YARD]
    for _, k, x, y, _, yaw, _ in HOUSES:
        hx, hy = HALF[k]
        out.append(turned(rect(-hx - .5, hx + .5, -hy - .5, hy + .5), x, y, yaw))
    g = np.random.default_rng(12)
    for x, y, rx, ry, t in BARE:
        out.append(turned(soft(BA.roundish(g, (0, 0), rx, ry, 0, 11, .22), 1, .7), x, y, t))
    out.append(rect(MILL_AT[0] - 1.6, MILL_AT[0] + 1.6, MILL_AT[1] - 1.5, MILL_AT[1] + 1.5))
    return out


BARE = [(-24.4, -8.4, 1.5, 2.6, .2), (-24.0, -20.6, 1.3, 2.2, -.2), (24.0, 9.6, 1.4, 3.0, .1), (-20.6, 13.6, 2.6, .8, 0), (20.0, -19.8, .9, 2.2, .1), (-3.0, -26.8, 1.5, .8, .3), (1.0, -12.9, 1.3, .8, -.4), (-1.0, -6.0, .9, 1.7, .1),
        (22.6, -26.0, 2.2, 1.0, .3), (29.4, -17.6, 1.0, 2.2, .2), (-29.6, 9.4, 2.0, .9, .1), (31.6, 4.4, 1.5, 1.0, .4), (8.4, 13.2, 1.3, .7, 0), (-26.6, 15.0, 1.0, 1.8, .2), (3.0, 22.8, .7, 1.6, 0), (-9.6, 29.6, 1.8, .8, .2)]          # 踩秃了的草皮：x, y, 半长, 半宽, 朝向
TILL = [rect(-41.6, -30.6, -1.4, 5.6), rect(-41.6, -29.8, 11.6, 16.4), rect(33.2, 42.0, 2.4, 7.4)]           # 菜地、花圃：翻过的土


def walls_of():
    """哪些边要砌石垣：[(墙顶线 (n,2), 各点顶高, 底高, 墙面在线的哪一侧, 哪一块)]。"""
    Z(0, 0)
    out = []
    for p in PT:
        if not p.wall:
            continue
        F = BA.Field(lambda Q: p.sd(Q), p.lo[0] - .4, p.hi[0] + .4, p.lo[1] - .4, p.hi[1] + .4, .15)
        for P, closed in F.contour(0.0, .40):
            g = np.stack([F(P[:, 0] + .1, P[:, 1]) - F(P[:, 0] - .1, P[:, 1]), F(P[:, 0], P[:, 1] + .1) - F(P[:, 0], P[:, 1] - .1)], 1)
            n = unit(g + 1e-9)
            a, b = P - n * .06, P + n * (p.w + .08)
            zi, zo = Z(*a.T), Z(*b.T)
            only = nat(*a.T)
            for q in PT[:PT.index(p) + 1]:
                only = q.lay(a, only)
            own = np.abs(only - zi) < .06
            inbox = (np.abs(P[:, 0]) < BX - 2) & (np.abs(P[:, 1]) < BY - 2.2)
            for sgn, ok in ((1, own & inbox & (zi - zo > .30)), (-1, own & inbox & (zo - zi > .30))):
                idx = np.arange(len(P))
                for I, c in BA.runs(np.column_stack([idx, idx]), ok, closed):
                    i = I[:, 0].astype(int)
                    if c:
                        i = np.r_[i, i[0]]
                    if len(i) < 3:
                        continue
                    L = P[i] if sgn > 0 else P[i] + n[i] * p.w
                    t = unit(np.gradient(L, axis=0))
                    left = np.stack([-t[:, 1], t[:, 0]], 1)
                    face = n[i] * sgn
                    out.append((L, np.maximum(zi, zo)[i], np.minimum(zi, zo)[i], 1 if (left * face).sum() > 0 else -1, p.name, sgn))
    return out


WALLS = []


def wall_lines():
    if not WALLS:
        WALLS.extend(walls_of())
    return WALLS


def near_wall(Q):
    d = np.full(len(Q), 99.0)
    for L, *_ in wall_lines():
        lo, hi = L.min(0) - 2, L.max(0) + 2
        m = ((Q > lo) & (Q < hi)).all(1)
        if m.any():
            d[m] = np.minimum(d[m], BA.line_dist(Q[m], L))
    return d


def ground(coll, others):
    a = W.Asm("GROUND_nenba", 1601)
    Z(0, 0)
    lines = []
    for p in PT:
        F = BA.Field(lambda Q: p.sd(Q), p.lo[0] - .4, p.hi[0] + .4, p.lo[1] - .4, p.hi[1] + .4, .15)
        walled = [w for w in wall_lines() if w[4] == p.name]
        fine = p.name in ("creek", "pond", "main")
        lines += F.contour(0.0, .62 if fine else .85)
        if walled:
            lines += F.contour(p.w, .62 if fine else .85)
        elif p.w > .4:
            lines += F.contour(p.w, 1.1)
    yard = plots()
    lines += [(BA.resample(P, .9, True), True) for P in yard + TILL]
    Q = np.vstack([BA.jitter_grid(a.rng, -BX, BX, -BY, BY, 1.9), BA.jitter_grid(a.rng, -7, 12, -28, 27, 1.2)])
    lp = np.vstack([P for P, _ in lines])
    keep = np.ones(len(Q), bool)                                                  # 离边线太近的散点不要，三角不挤成尖条
    for i in range(0, len(Q), 500):
        keep[i:i + 500] = np.sqrt(((Q[i:i + 500, None] - lp) ** 2).sum(2)).min(1) > .42
    ln = []
    for P, c in lines:
        ok = (np.abs(P[:, 0]) < BX - .3) & (np.abs(P[:, 1]) < BY - .3)
        ln += BA.runs(P, ok, c)
    P2, tris, tags = BA.cdt({"T": rect(-BX, BX, -BY, BY, 1.5)}, ln, Q[keep & (np.abs(Q[:, 0]) < BX - .5) & (np.abs(Q[:, 1]) < BY - .5)])
    tris = BA.bake2([t for t, g in zip(tris, tags) if g == {"T"}], P2)
    V = np.column_stack([P2, Z(*P2.T)])
    c0 = V[np.array(tris)].mean(1)
    lab = np.full(len(tris), "grass", dtype="<U12")
    nw = near_wall(c0[:, :2])
    lab[nw < 1.3] = "turf"
    for P in yard:
        lab[sdf(c0[:, :2], P) < 0] = "earth"
    for P in TILL:
        lab[sdf(c0[:, :2], P) < 0] = "soil"
    for p in PT:
        if p.ground == "grass":
            continue
        m = np.flatnonzero(((c0[:, :2] > p.lo) & (c0[:, :2] < p.hi)).all(1))
        lab[m[p.sd(c0[m, :2]) < .02]] = dict(path="earth", bed="gravel:bed").get(p.ground, p.ground)

    def who(c, n):
        return np.where(n[:, 2] < .62, "rock", lab)

    def grass(V, N):
        x, y = V[:, 0], V[:, 1]
        n1, n2 = nz(x, y, .20, 95), nz(x, y, .9, 96)
        c = mix("#5C9A34", "#74AE40", np.clip(.5 + n1 + .4 * n2, 0, 1))
        c = mix(c, "#9CAE55", .45 * ss(.25, .7, n2 - n1))
        return mix(c, "#7C8246", .45 * (1 - ss(.1, 1.1, near_wall(V[:, :2]))))

    def earth(V, N):
        x, y = V[:, 0], V[:, 1]
        c = mix("#A4937A", "#BBAB90", np.clip(.5 + 1.2 * nz(x, y, .35, 97), 0, 1))
        return mix(c, "#8C8562", .45 * ss(.15, .55, nz(x, y, .8, 98)))

    def under(V, N):
        x, y, z = V.T
        n = nz(x, y, .9, 98)
        c = mix(mix("#7F806E", "#9A957C", np.clip(.5 + n, 0, 1)), "#59734E", .7 * ss(.05, .5, nz(x, y, .55, 99) + .2))
        return mix(c, "#4E6A62", .55 * (sdf(V[:, :2], POND) < -.6))
    solidc = lambda h: (lambda V, N: np.tile(K.srgb(h), (len(V), 1)) * (1 + .10 * nz(V[:, 0], V[:, 1], .5, 91))[:, None])
    W.lay(a, V, tris, who, {"grass": grass, "turf": grass, "earth": earth, "gravel": lambda V, N: mix(earth(V, N), "#B4AD9E", .6), "soil": lambda V, N: mix("#6E5540", "#80654C", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 90), 0, 1)),
                            "asphalt": solidc("#7E7D79"), "gravel:bed": under, "rock": solidc("#5B5C52")}, occ=.8)
    ob = a.close(coll, occ=1.3, others=others)
    # 四边一圈可站面：网页拿它当外面地形要接的高度
    for k, (p, q) in enumerate((((-BX, -BY), (BX, -BY)), ((BX, -BY), (BX, BY)), ((BX, BY), (-BX, BY)), ((-BX, BY), (-BX, -BY)))):
        p, q = np.array(p), np.array(q)
        d = unit(q - p)
        o = np.array([-d[1], d[0]])
        t = np.linspace(0, np.linalg.norm(q - p), int(np.linalg.norm(q - p) / 2) + 1)
        rows = [[(*e, gz(*e)) for e in (p + d * s + o * g for s in t)] for g in (.02, 1.0)]
        V_, F_ = SH.lathe_strip(rows)
        SH.helper("WALK", "rim_%d" % k, coll, V=V_, F=F_)
    return W.walkable(ob, 99.0)


FIELD = ["#8D8A80", "#7E7B73", "#9B978B", "#757770", "#A39C8C", "#86806F"]


class Lean(W.Asm):
    """石头多的件：每块石头只用一个方向投影贴图、磨损取平均，顶点不拆开，体积省一半。"""

    def paint(self, p, rgb, mat, **k):
        if mat == "rock" and p.uv is not None and len(p.F) > 3:
            f = p.F[-1]                                                           # 最后一面是朝外的正面：u 沿墙，v 从墙面一直连到石头顶上
            n = unit(np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[2]] - p.V[f[0]]) * [1, 1, .2])
            t, c = np.cross(UP, n), self.rng.normal(0, .5)
            u = np.column_stack([p.V @ t, p.V[:, 2] - p.V @ n]) @ np.array([[cos(c), sin(c)], [-sin(c), cos(c)]]) + self.rng.uniform(0, 7, 2)
            p.uv = u[[i for f in p.F for i in f]]
            p.wear = np.full(len(p.F), .28)
        return super().paint(p, rgb, mat, **k)


def walls(coll):
    """石垣：野面积，下大上小，缝里长草。溪沟两岸用同一套，石头小一号。"""
    a = Lean("ISHIGAKI_nenba", 1602)
    r, area, by = a.rng, 0, {}
    for L, z1, z0, out, name, sgn in wall_lines():
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
        if s[-1] < .7:
            continue
        H = np.maximum(z1 - z0, .1)
        wet = name in ("creek", "pond")
        k = .24 if not wet else .20
        zt, zb, bat = (lambda t, s=s, z1=z1: np.interp(t, s, z1)), (lambda t, s=s, z0=z0: np.interp(t, s, z0) - .10), float(np.clip(k / np.median(H), .05, .55))
        big = float(np.median(H))
        size = (.80, .48) if wet else (1.14, .74) if sgn < 0 and big > 1.2 else (.90, .56) if big > .9 else (.72, .42)      # 朝路的一面石头小些，房子背后的大些
        wl = None
        if wet:
            m = L[len(L) // 2]
            wl = POND_WL if name == "pond" else level_at(*m)
        area += s[-1] * big
        n0 = a.tris
        with recolor(FIELD):
            BA.rubble(a, r, L, zb, zt, size=size, batter=bat, depth=.13 if not wet else .11, moss=.42, wl=wl, out=out, back=False)
        q = by.setdefault(name, [0, 0])
        q[0], q[1] = q[0] + s[-1] * big, q[1] + a.tris - n0
    print("   石垣 %d 段，约 %.0f 平方米：" % (len(wall_lines()), area), "  ".join("%s %.0f/%d" % (k, *v) for k, v in by.items()), flush=True)
    return a


class recolor:
    """借 m8_bath 的砌石，石色换成这里的灰褐。"""

    def __init__(self, pal):
        self.pal = pal

    def __enter__(self):
        self.old, BA.STONES = BA.STONES, self.pal

    def __exit__(self, *e):
        BA.STONES = self.old


def level_at(x, y):
    """溪水在这一处的水面高。"""
    for (y0, wl), (y1, _) in zip(CREEK_WL[:-1], CREEK_WL[1:]):
        if y1 <= y <= y0:
            return POND_WL if wl is None else wl
    return CREEK_WL[-2][1]


def flights(pv, a, coll):
    """石阶：两三块条石一级，踏面 32 厘米以上、踢面 17.5 厘米以内；一侧砌边石，高的那几段加圆木扶手。"""
    r = pv.rng
    for name, (P, fl, hw, _) in ROUTE.items():
        for i in fl:
            p, q = np.array(P[i], float), np.array(P[i + 1], float)
            up = p if p[2] < q[2] else q
            dn = q if p[2] < q[2] else p
            p, q = up, dn
            d = q[:2] - p[:2]
            L, rise = float(np.linalg.norm(d)), q[2] - p[2]
            n = int(math.ceil(rise / .172))
            tr, ri = L / n, rise / n
            yaw = math.atan2(d[1], d[0])
            w = hw * 2 - .1
            print("   石阶 %-5s 宽 %.2f 踏面 %.2f 踢面 %.3f × %d" % (name, w, tr, ri, n), flush=True)
            with pv.at((*p, ), yaw=yaw), a.at((*p, ), yaw=yaw):
                for j in range(n):
                    e = [-w / 2, w / 2]
                    if w > 1.3:
                        e = np.r_[-w / 2, np.sort(r.uniform(-.28, .28, 1 if w < 2 else 2) * w * [[1], [1, 1]][w >= 2] + (0 if w < 2 else np.array([-.12, .12]) * w)), w / 2]
                    for u, v in zip(e[:-1], e[1:]):
                        c = SLAB[int(r.integers(len(SLAB)))]
                        o = r.uniform(-.012, .012)
                        ashlar(pv, tr + .05, v - u - .014, .34, (j * tr + tr / 2 + o + .015, (u + v) / 2, (j + 1) * ri), col=c)
                for s in SIDES:                                                   # 边石
                    y = s * (hw + .07)
                    m = max(2, int(L / .62))
                    for j in range(m):
                        x = (j + .5) * L / m
                        ashlar(pv, L / m / math.cos(math.atan2(rise, L)) - .015, .25 + r.uniform(-.02, .03), .50, (x, y, x / L * rise + .33 + r.uniform(-.02, .03)), -math.atan2(rise, L), "rock", FIELD[int(r.integers(6))], .045, True)
            if name in ("main", "west", "down") and rise > 1.2:                    # 扶手
                o = np.array([-d[1], d[0]]) / L * (hw + .10) * (1 if name == "main" else -1)
                W.logs(a, coll, "handrail", [p[:2] + o, q[:2] + o], lambda x, y, p=p, q=q, d=d, L=L: p[2] + rise_at(x, y, p, d, L) * (q[2] - p[2]), .82, 1.45, rails=2, over=.05)


def rise_at(x, y, p, d, L):
    return float(np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / L ** 2, 0, 1))


def ashlar(a, sx, sy, sz, at, tilt=0.0, mat="step", col="#A6A294", b=.028, side=False):
    """一块条石，底面不做：十二个点，棱上的法线转过去就是倒角。局部 X 是踏面方向；(x, y, z) 是顶面正中。"""
    r = a.rng
    q = lambda d, z: [(-sx / 2 + d, -sy / 2 + d, z), (sx / 2 - d, -sy / 2 + d, z), (sx / 2 - d, sy / 2 - d, z), (-sx / 2 + d, sy / 2 - d, z)]
    V = np.array(q(0, -sz) + q(0, -b) + q(b, 0)) + r.normal(0, .005, (12, 3))
    F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(2) for j in range(4)] + [(8, 9, 10, 11)]
    o = unit(np.array([(-1, -.8, 0), (1, -.8, 0), (1, .8, 0), (-1, .8, 0)], float) * [1, .6, 1])
    N = np.vstack([o, unit(o * .9 + [0, 0, .45]), unit(o * .12 + [0, 0, 1])])
    uv = (np.column_stack([V[:, 0], V[:, 1] + V[:, 2]]) if side else np.column_stack([V[:, 0] + V[:, 2], V[:, 1]])) + r.uniform(0, 7, 2)          # side：露出来的是长边
    Rm = K.rot(0, tilt, 0)
    a.put(K.Piece(V @ Rm.T + np.asarray(at, float), F, [.25] * 9, uv[[i for f in F for i in f]]), mat, col, .05, k=np.r_[np.full(4, .72), np.ones(8)], smooth=True, nrm=N @ Rm.T)


TREAD = [[(-25.4, 8.8), (-27.2, 10.2), (-29.8, 10.9)], [(19.6, -26.4), (23.0, -25.6), (27.0, -23.6), (30.2, -21.6)], [(28.2, -12.8), (29.8, -14.8), (31.0, -17.4)], [(-29.8, 3.4), (-28.4, 4.0), (-27.2, 5.2)], [(-2.1, -20.2), (-.6, -19.7), (.9, -19.5)], [(25.2, 6.6), (28.2, 7.2), (31.0, 6.4), (33.0, 5.2)],
         [(-28.4, -9.6), (-27.2, -9.4)], [(-1.2, -4.0), (.8, -3.0), (2.6, -3.1)], [(18.8, -32.6), (22.4, -31.6), (25.4, -28.6)]]
SLAB = ["#A6A294", "#989586", "#B3AD9C", "#8E8C80", "#AAA08C"]


def flag(a, poly, z, c, lift=.022, bev=.028, mat="step"):
    """贴着路面的一块石板：外圈埋进土里，里圈是面。z(x, y) 路面高。"""
    P = BA.ccw(poly)
    m = P.mean(0)
    I = m + (P - m) * (1 - bev / np.maximum(np.linalg.norm(P - m, axis=1), .08))[:, None]
    n = len(P)
    V = np.vstack([np.column_stack([P, z(*P.T) - .035]), np.column_stack([I, z(*I.T) + lift])])
    F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [tuple(range(n, 2 * n))]
    N = np.vstack([np.column_stack([unit(P - m) * .7, np.full(n, .7)]), np.tile(UP, (n, 1))])
    k = np.r_[np.full(n, .72), 1 + a.rng.normal(0, .03, n)]
    u = V[:, :2] + a.rng.uniform(0, 7, 2)
    a.put(K.Piece(V, F, [.2] * (n + 1), u[[i for f in F for i in f]]), mat, c, .05, k=k, smooth=True, nrm=unit(N), occ=.6)


def paving(pv):
    """主路的石板：大小不一的自然石拼满路心，边上零碎；观景台和广场入口也铺。"""
    r = pv.rng
    main = next(p for p in PT if p.name == "main")
    P, S_ = main.L, main.s
    _, at = flat_line(MAIN)
    T_ = unit(np.gradient(P[:, :2], axis=0))
    skip = [(at[i] - .1, at[i + 1] + .1) for i in MAIN_FL]
    lo = 1.6
    spans = []
    for a0, a1 in skip:
        spans.append((lo, a0))
        lo = a1
    spans.append((lo, S_[-1] - .6))
    w = main.hw - .12

    def place(t, v):
        q = np.stack([np.interp(t, S_, P[:, k]) for k in (0, 1)], -1)
        g = unit(np.stack([np.interp(t, S_, T_[:, k]) for k in (0, 1)], -1))
        return q + np.stack([-g[..., 1], g[..., 0]], -1) * np.asarray(v)[..., None]
    n = 0
    for a0, a1 in spans:
        if a1 - a0 < .8:
            continue
        for q in SH.rubble(r, a0, a1, -w, w, (.86, .60), bed=1.2):
            if len(q) < 4 or np.ptp(q[:, 0]) < .18 or np.ptp(q[:, 1]) < .16 or (abs(q[:, 1]).max() > w - .05 and r.random() < .16):
                continue
            e = place(*BA.shrink(q, .022).T)
            flag(pv, e, Z, SLAB[int(r.integers(len(SLAB)))])
            n += 1
    for q in SH.rubble(r, -6.1, 6.6, 27.0, 33.4, (1.15, .85), bed=1.6):
        q = BA.shrink(q, .02)
        if len(q) > 3 and np.ptp(q[:, 0]) > .25 and np.ptp(q[:, 1]) > .25:
            flag(pv, q, Z, SLAB[int(r.integers(len(SLAB)))])
            n += 1
    m = 0                                                                         # 草坡上的踏石小径
    for P in TREAD:
        Q = BA.spline_open(np.array(P, float), .60)
        t = unit(np.gradient(Q, axis=0))
        for i, (q, d) in enumerate(zip(Q, t)):
            q = q + np.array([-d[1], d[0]]) * (.10 * (-1) ** i + r.normal(0, .03))
            flag(pv, BA.roundish(r, q, r.uniform(.24, .32), r.uniform(.18, .25), math.atan2(d[1], d[0]) + pi / 2 + r.normal(0, .3), 8, .12), Z, FIELD[int(r.integers(6))], .042, .04)
            m += 1
    print("   石板 %d 块，踏石 %d 块" % (n, m), flush=True)


# ============================================================================ 水
def water(coll, mat):
    grow = BA.inset(BA.ccw(POND), -.20)
    W.surface(coll, mat, "nenba_ike", grow, POND_WL, "#3E7F86", .44, .62, pool="根場の池")
    P, seg = creek()
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
    at = lambda t: np.array([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]).T
    falls, k = [], 0
    for i, (a, b, wl) in enumerate(seg):
        nxt = seg[i + 1][2] if i + 1 < len(seg) else None
        here = POND_WL if wl is None else wl
        if wl is not None:
            k += 1
            q = at(np.arange(a + (.10 if i else -.2), b + (.12 if i < len(seg) - 1 else .25), .3))
            d = unit(q[-1] - q[0])
            W.surface(coll, mat, "nenba_%d" % k, BA.ribbon2(q, 2 * CREEK_HW + .22), wl, "#5B9AA6", .36, .30, flow=(.8 * d[0], .8 * d[1]), pool="根場の小川")
        if i + 1 < len(seg):
            low = POND_WL if nxt is None else nxt
            falls.append((b, here, low))
    for i, (t, hi, lo) in enumerate(falls):
        q = at(np.array([t - .05, t + .6]))
        d = unit(q[1] - q[0])
        o = np.array([-d[1], d[0]])
        m = at(np.array([t + .10]))[0]
        n = 5
        g = K.Geo()
        f = np.linspace(0, 1, n)
        out = .02 + .34 * np.sqrt(f) * min(1.0, (hi - lo) ** .5)
        ex = np.linspace(-1, 1, 5) * CREEK_HW * .86
        V = np.array([(*(m + d * out[j] + o * e), hi + .03 - (hi - lo + .02) * f[j]) for j in range(n) for e in ex])
        F = [(j * 5 + c, j * 5 + c + 1, (j + 1) * 5 + c + 1, (j + 1) * 5 + c) for j in range(n - 1) for c in range(4)]
        nn = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][2]] - V[F[0][0]])
        if nn[:2] @ d < 0:
            F = [x[::-1] for x in F]
        arc = np.repeat((hi - lo) * f, 5)
        uv = np.column_stack([np.tile(ex + 3.0 * i, n), arc])
        g.add(K.Piece(V, F, None, np.array([uv[c] for x in F for c in x])), np.ones(3) * .96, 0, True)
        ob = g.to_object("FALL_nenba_%d" % (i + 1), coll, [FALLMAT])
        ed = np.zeros((n, 5))
        ed[0] = .8
        ed[:, [0, -1]] = np.maximum(ed[:, [0, -1]], .3)
        ob.data.attributes.new("occ", "FLOAT", "POINT").data.foreach_set("value", ed.ravel().astype(np.float32))
        ob["kind"], ob["strips"], ob["top"] = "thin", 1, float(hi)
    return falls


FALLMAT = None


def cascades(a, falls):
    """跌水口：背后一道竖墙、口沿一块横石、两边护石、脚下几块溅水石。"""
    r = a.rng
    P, _ = creek()
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
    at = lambda t: np.array([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]).T
    for t, hi, lo in falls:
        q = at(np.array([t - .05, t + .6]))
        d = unit(q[1] - q[0])
        yaw = math.atan2(d[1], d[0]) + pi / 2                                       # 局部 −Y 朝下游
        m = at(np.array([t + .06]))[0]
        L = np.array([m + e * np.array([-d[1], d[0]]) * (CREEK_HW + .3) for e in (-1, -.33, .33, 1)])
        with recolor(["#6E6F68", "#7C7B71", "#62665F"]):
            BA.rubble(a, r, L, lo - .4, hi - .07, size=(.55, .36), batter=.02, depth=.10, moss=.5, wl=lo, out=-1, back="#3E403A")
        with a.at((*m, 0), yaw=yaw):
            x = -CREEK_HW - .16
            while x < CREEK_HW + .1:                                                # 口沿的石头
                w = r.uniform(.34, .52)
                a.put(W.stub(r, w, .36, .20, .05, .02).move(x + w / 2, .02, hi - .13), "rock", FIELD[int(r.integers(6))], .05)
                x += w
        for e in SIDES:
            c = m + e * np.array([-d[1], d[0]]) * (CREEK_HW + .26)
            W.stone_at(a, c[0], c[1], hi - .30, (.62, .52, .62), wl=hi, moss=.5, near=9)
        for _ in range(3):
            c = m + d * r.uniform(.45, 1.0) + np.array([-d[1], d[0]]) * r.uniform(-.5, .5)
            W.stone_at(a, c[0], c[1], lo - .34, r.uniform(.30, .46), wl=lo, moss=.2, near=9)


# ============================================================================ 贴图和材质
def tex_kaya():
    """老茅草屋面：一格 2 m，草顺 u。灰褐的软晕打底，一把一把的草梢错着压下来，缝里发暗，零星几根新草发黄；中性偏灰，颜色由顶点色给。"""
    def paint():
        p = K.Painter(PRE + "Kaya", 1024, 2.0, "#9C9078", seed=1601)
        t = ["#A3977F", "#978B73", "#8D826C", "#AA9E86", "#9F937A"]
        p.strokes(120, (.6, 1.4), (.14, .36), t, ang=(0, .05), brush="wash", alpha=.85, brk=(.2, .8))
        p.strokes(700, (.22, .55), (.040, .085), t, ang=(0, .07), brush="dry", grain=.14, jit=.03, brk=(.1, .9))
        p.strokes(900, (.16, .46), (.012, .030), t + ["#B5A98F", "#837862"], ang=(0, .07), brush="leaf", jit=.03, brk=(.05, .95))
        p.strokes(760, (.08, .26), (.006, .014), ["#6D634F", "#776C57", "#645B49"], ang=(0, .08), brush="leaf", brk=(0, .22))
        p.strokes(420, (.10, .34), (.005, .012), ["#C6BA9E", "#D0C4A6", "#BDB195"], ang=(0, .07), brush="leaf", brk=(.75, 1))
        p.strokes(160, (.05, .12), (.020, .045), ["#7F775F", "#8B836A", "#A79D82"], ang=(0, .5), brush="dab", brk=(.1, .8))
        return p.render()
    return K.tex(PRE + "Kaya", paint)


def tex_cut():
    """檐口的切面：一格 0.8 m。齐着剪断的茅秆头，一根一厘米不到，密密的短点，成片深浅；远看是一层绒。"""
    def paint():
        p, r = K.Painter(PRE + "Cut", 1024, .8, "#9A8A6B", seed=1602), np.random.default_rng(162)
        t = ["#A29273", "#928263", "#A9997A", "#8B7B5D"]
        p.strokes(90, (.20, .60), (.05, .14), t, ang=(0, .08), brush="wash", alpha=.9, brk=(.2, .75))
        p.strokes(600, (.05, .16), (.010, .028), t, ang=(0, .3), brush="dry", grain=.02, jit=.004, brk=(.15, .8))
        n = 9000
        c = np.array([K.srgb(h) for h in ("#B3A381", "#A39271", "#BFAF8C", "#94845F", "#C9BA96", "#8C7C5D")])[r.integers(0, 6, n)] * r.normal(1, .04, (n, 1))
        q = r.uniform(0, .8, (n, 2))
        p.strokes(n, (.007, .013), (.005, .009), None, rgb=np.clip(c, 0, 1), xy=q, ang=(pi / 2, .5), brush="dab", brk=(.3, .9))
        p.strokes(2600, (.004, .009), (.003, .006), ["#6E6046", "#77694D", "#63563D"], ang=(pi / 2, .6), brush="dab", brk=(0, .2))
        return p.render()
    return K.tex(PRE + "Cut", paint)


def tex_mud():
    """土壁：一格 2.4 m。黄褐的泥抹平，掺着切碎的稻草，几处细裂和水渍。"""
    def paint():
        p = K.Painter(PRE + "Mud", 1024, 2.4, "#B79C76", seed=1603)
        t = ["#BA9F79", "#B59A74", "#B39872", "#BCA27C"]
        p.strokes(90, (.6, 1.5), (.3, .7), t, ang=(.1, .7), brush="wash", alpha=.9, brk=(.25, .75))
        p.strokes(420, (.18, .5), (.05, .14), t, ang=(.1, .9), brush="dry", grain=.10, jit=.008, brk=(.25, .75))
        p.strokes(700, (.025, .075), (.003, .006), ["#D9C59C", "#CDB88D", "#8E7450"], ang=(0, 2), brush="line", brk=(.4, 1))
        p.strokes(34, (.08, .30), (.003, .006), ["#8A6F4E", "#80664A"], ang=(1.2, .8), brush="line", brk=(0, .2))
        p.strokes(40, (.10, .35), (.05, .16), ["#A98E68", "#A48963"], ang=(pi / 2, .3), brush="wash", alpha=.45, brk=(.1, .4))
        return p.render()
    return K.tex(PRE + "Mud", paint)


KAYA_TINT = {"kaya": (1, 1, 1), "kayab": (.82, .84, .82), "kayac": (1.20, 1.08, .88)}                # 老草、更老更湿的、去年刚换过的


# 页面同一刻只有离人最近的六盏灯真的照亮东西，隔远了整个村子就黑成一片。这里把每盏灯照到的范围烘进顶点（aux 第四个数：1–62 屋外，夜里才亮；64–126 屋里，白天也留三成），
# 着色时和真灯取亮的那个，不相加；最后几步是把 light.js 的 wbMoonlit（月光下退成蓝）先抵消掉，烘出来的暖色才和真灯一样
NIGHT = ("if (wbAux.w > .002) { float nq = step(.25, wbAux.w), nk = clamp((wbAux.w * 255.0 - nq * 64.0) / 62.0, 0.0, 1.0), nn = mix(wbNight, max(wbNight, .30), nq); if (nk * nn > .004) {"
         " vec3 nm = wbLampOn > .5 ? wbLampMul(P) : vec3(1.0), nb = 1.0 + nk * vec3(5.6, 3.1, .75) * nn; if (nb.r > nm.r) {"
         " float ns = clamp((nb.r - 1.0) / 3.2, 0.0, 1.0) * max(wbNight, nq * .35), nd = clamp((nm.r - 1.0) / 3.2, 0.0, 1.0) * wbNight; vec3 nT = c * nb; nT /= 1.0 + max(dot(nT, vec3(.30, .59, .11)) - .52, 0.0) * 1.15 * ns; nT = mix(nT, dot(nT, vec3(.30, .59, .11)) * vec3(1.46, .94, .38), min(ns * 1.5, .46));"
         " float nt = .40 * wbNight * wbNight, nL = 0.0; for (int i = 0; i < 4; i++) { nL = dot(nT, vec3(.2126, .7152, .0722)) / (1.0 - .11 * nt); vec3 nc = (nT - nt * nL * vec3(.50, .92, 1.75)) / (1.0 - nt); nt = mix(nt, wbNight * wbNight * .66 * (1.0 - smoothstep(.12, .34, nc.r - nc.b)) * (1.0 - min(nd * 2.4, 1.0)), .5); }"
         " nT = max((nT - nt * nL * vec3(.50, .92, 1.75)) / (1.0 - nt), vec3(0.0)) / nm; c = mix(c, nT, smoothstep(0.0, .05, nb.r - nm.r)); } } }")


class Mats(W.Mats):
    def __init__(self):
        super().__init__()
        c, b = tex_kaya()
        for k, t in KAYA_TINT.items():
            grade = (lambda nt, base, brk, t=t: nt.mix(1.0, base, (*t, 1), "MULTIPLY")) if t != (1, 1, 1) else None
            self.put(k, K.mat_paint("MAT_M16_NB_" + k.capitalize(), c, b, 2.0, extra=grade), K.mean_hex(c), dict(body="base *= vec3(%.2f, %.2f, %.2f);" % t) if grade else {})
        for k, tx, sp in (("cut", tex_cut(), .8), ("mud", tex_mud(), 2.4)):
            self.put(k, K.mat_paint("MAT_M16_NB_" + k.capitalize(), *tx, sp), K.mean_hex(tx[0]), {})
        g = W.tex_grass()
        self.put("turf", K.mat_paint("MAT_M16_NB_Turf", *g, 4.0), K.mean_hex(g[0]), dict(body="base = wbGrassYear(base, P.xy);"))
        e = W.tex_earth()
        self.put("soil", K.mat_paint("MAT_M16_NB_Soil", *e, 1.6), K.mean_hex(e[0]), {})
        cl = K.tex("TEX_M4_Stonehouse_Cloth")
        self.put("fire", K.mat_paint("MAT_M16_NB_FireLight", *cl, 2.0), K.mean_hex(cl[0]), dict(glow=1, glowColor="#FF9A4A", side="double", tail="c = max(c, wbGlowCol * (.80 + .16 * sin(wbTime * 9.0 + P.z * 14.0) + .10 * sin(wbTime * 23.0 + P.x * 5.0)));"))
        self.put("asphalt", K.mat_paint("MAT_M16_NB_Asphalt", *K.tex("TEX_M13_Rail_Asphalt"), 2.0), K.mean_hex(K.tex("TEX_M13_Rail_Asphalt")[0]), {})
        for m in self.list:                                                          # 夜光：灯照到哪儿、多亮，烘在顶点的备用通道里（nightfall）
            q = json.loads(m["wb_web"])
            if not q.get("glow") and not q.get("tail"):
                m["wb_web"] = json.dumps(dict(q, tail=NIGHT))


def use_mats():
    T.M = PG.M = SH.M = Mats()
    for m in T.M.list:
        m.use_backface_culling = json.loads(m["wb_web"]).get("side") != "double"
    T.LIT = ("lamp", "cold", "fire")


# ============================================================================ 兜造り的茅草顶
class Ring:
    """绕屋顶一圈的点位：四边加四个圆角，逆时针从 −Y 边的 −X 头起。每个点各有自己的高度，所以 X、Y、圆角半径都可以逐点给。"""

    def __init__(self, mx, my, cr=3):
        self.side, self.t = [], []
        for q in range(4):
            m = mx if q % 2 == 0 else my
            self.side += [q] * m + [q + 4] * cr
            self.t += list(np.arange(m) / m) + list(np.arange(cr) / cr)
        self.side, self.t = np.array(self.side), np.array(self.t)
        self.n = len(self.t)

    def at(self, Xl, Xr, Y, r):
        n, s, t = self.n, self.side, self.t
        Xl, Xr, Y, r = (np.broadcast_to(np.asarray(q, float), (n,)) for q in (Xl, Xr, Y, r))
        r = np.clip(r, 1e-3, np.minimum(Y, (Xl + Xr) / 2) * .9)
        P = np.zeros((n, 2))
        L, D = Xl + Xr - 2 * r, 2 * (Y - r)
        for q, (ox, oy, dx, dy) in enumerate(((-Xl + r, -Y, L, 0), (Xr, -Y + r, 0, D), (Xr - r, Y, -L, 0), (-Xl, Y - r, 0, -D))):
            m = s == q
            P[m] = np.stack([ox + dx * t, oy + dy * t], 1)[m]
        for q, (cx, cy) in enumerate(((Xr - r, -Y + r), (Xr - r, Y - r), (-Xl + r, Y - r), (-Xl + r, -Y + r))):
            m, a = s == q + 4, -pi / 2 + (q + t) * pi / 2
            P[m] = np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)[m]
        return P

    def end(self):
        """每个点属于哪一头：−1 左、+1 右、0 长边；第二个返回值是它在山面里离正中多远（0 正中，1 到转角外沿）。"""
        s, t = self.side, self.t
        e = np.where(np.isin(s, (1, 4, 5)), 1, np.where(np.isin(s, (3, 6, 7)), -1, 0))
        q = np.where(np.isin(s, (1, 3)), np.abs(2 * t - 1) * .80, 0.0)
        q = np.where(np.isin(s, (4, 6)), 1.0 - .20 * t, np.where(np.isin(s, (5, 7)), .80 + .20 * t, q))
        return e, q


class Kabuto:
    """一栋兜造り的屋顶。脊沿 X。
    hx hy 墙的半长半宽，ov 出檐，ze 檐口上沿高，zr 脊高。ends = (左头, 右头)，每头要么 dict(zs 下檐收头高, z1 兜檐口高, z2 小山花底高, xw 窗墙的位置)，要么 None（整面寄栋，只在顶上留小山花）。"""

    def __init__(self, hx, hy, ov, ze, zr, ends, th=.50, seed=0, moss=.55, mx=24, my=13):
        self.hx, self.hy, self.ze, self.zr, self.ends, self.th, self.seed, self.moss = hx, hy, ze, zr, ends, th, seed, moss
        self.Rx, self.Ry = hx + ov, hy + ov
        self.ring = Ring(mx, my)
        self.e, self.q = self.ring.end()
        self.top = zr - .20                                                      # 到这儿就换屋脊
        self.z2 = [(e or {}).get("z2", zr - 1.25) for e in ends]

    def Y(self, z):
        t = np.clip((z - self.ze) / (self.zr - self.ze), 0, 1)
        return self.Ry * (1 - t) + .16 * 4 * t * (1 - t) + .02

    def Xof(self, z, k):
        """第 k 头（0 左 1 右）在高度 z 处伸到哪儿。"""
        z, e = np.asarray(z, float), self.ends[k]
        if e is None:
            t = np.clip((z - self.ze) / (self.z2[k] - self.ze), 0, 1)
            return self.Rx + (self.Rx * .56 - self.Rx) * t + .30 * t * (1 - t)
        t = np.clip((z - self.ze) / (e["zs"] - self.ze), 0, 1)
        low = self.Rx + (e["xw"] + .16 - self.Rx) * t + .22 * t * (1 - t)
        u = np.clip((z - e["zs"]) / (e["z1"] - e["zs"]), 0, 1)
        mid = e["xw"] + .16 + (e["ov"] - .16) * u ** .75
        v = np.clip((z - e["z1"]) / (e["z2"] - e["z1"]), 0, 1)
        up = e["xw"] + e["ov"] - (e["z2"] - e["z1"]) * e["cot"] * v + .16 * 4 * v * (1 - v) * .5
        return np.where(z < e["zs"], low, np.where(z < e["z1"], mid, up))

    def cr(self, z):
        t = np.clip((np.asarray(z, float) - self.ze) / (self.zr - self.ze), 0, 1)
        return .68 * (1 - t) + .10

    def pts(self, z, out=0.0, dz=0.0):
        """各点在自己高度 z 处的屋面点，往外 out、往上 dz。"""
        z = np.broadcast_to(np.asarray(z, float), (self.ring.n,))
        q = self.ring.at(self.Xof(z, 0) + out, self.Xof(z, 1) + out, self.Y(z) + out, self.cr(z) + out)
        w = .055 * nz(q[:, 0] + self.seed, q[:, 1] + z * .7, .42, 201) + .035 * nz(q[:, 0] - z, q[:, 1] + self.seed, 1.15, 202)
        k = np.clip((z - self.ze) * 3, 0, 1)
        q = q + unit(q) * (w * k)[:, None]
        return np.column_stack([q, z + dz + w * .8 * k])

    def shells(self):
        """两张皮：下檐一圈、上面的兜。每张给出逐点的底高和顶高。"""
        n, zs = self.ring.n, np.zeros(self.ring.n)
        lo2, hi2 = np.zeros(n), np.zeros(n)
        mean = np.mean([(e or {}).get("zs", self.ze + 1.6) for e in self.ends])
        zs[:] = mean
        lo2[:] = mean - .10
        hi2[:] = np.mean(self.z2)
        for k, e in enumerate(self.ends):
            m = self.e == (-1, 1)[k]
            hi2[m] = self.z2[k]
            if e is None:
                lo2[m] = mean - .10
                continue
            zs[m] = e["zs"]
            lo2[m] = e["z1"] - (e["z1"] - e["zs"] + .10) * (lambda u: u ** 1.35 * (1 - .12 * np.sin(np.pi * u)))(np.clip((self.q[m] - .50) / .50, 0, 1))
        return (np.full(n, self.ze), zs), (lo2, hi2)


def moss_at(P, amt, seed):
    """青苔：檐口上一米最厚，背阴的 +Y 坡多，成片；返回 0..1。"""
    x, y, z = P.T
    a = nz(x * .8 + seed, y * .5 + z * .8, .55, 71) + .5 * nz(x - seed, z * 1.3 + y, 1.6, 75)
    return np.clip(.10 + 1.45 * a + .14 * (y > 0), 0, 1) * amt


def kaya_col(a, P, moss, seed, low, base=("#867C67", "#938972", "#756C5A"), patch=()):
    """屋面的颜色：大片深浅、顺坡的雨痕、补过草的浅黄方块、苔。low 檐口高。"""
    x, y, z = P.T
    n1, n2 = nz(x + seed, z * .9 + y * .4, .38, 61), nz(x * 2.2 + seed, z * .25, .9, 62)
    c = mix(mix(base[0], base[1], np.clip(.5 + 1.3 * n1, 0, 1)), base[2], .55 * ss(.10, .55, n2))
    for x0, x1, z0, z1, s in patch:                                              # 差し茅：换过草的一块，边上毛
        w = .10 * nz(x, z, 2.2, 63)
        k = ss(-.10, .12, np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z)) + w) * (y * s > 0)
        c = mix(c, "#B9A478", .62 * k)
    m = moss_at(P, moss, seed) * (1.18 - .45 * ss(0, 3.8, z - low))
    c = mix(c, mix("#66753A", "#8C9A4C", np.clip(.5 + 1.2 * nz(x, y + z, 1.9, 76), 0, 1)), np.clip(m, 0, .88))
    return c


def bundles(a, P, D, N, L, w, rgb, mat="kaya", lift=.042):
    """一束束草：根压在上一层底下，梢头翘起一点、开叉。每束 8 点 6 面。"""
    r, n = a.rng, len(P)
    D, N = unit(D), unit(N)
    S_ = unit(np.cross(N, D))
    L, w = np.broadcast_to(L, (n,))[:, None], np.broadcast_to(w, (n,))[:, None]
    sk = r.normal(0, .10, (n, 1))
    V, k, up = [], [], []
    for t, q, h in ((0, -.5, 0), (0, 0, .4), (0, .5, 0), (1, -.5, .7), (1, 0, 1.1), (1, .5, .7), (None, -.25, 1), (None, .25, 1)):
        tt = 1 + r.uniform(.05, .17, (n, 1)) if t is None else np.full((n, 1), t * 1.0)
        V.append(P + D * L * tt + S_ * w * (q + (r.normal(0, .07, (n, 1)) if t is None else 0)) + S_ * sk * L * tt + N * (.006 + lift * h * np.minimum(tt, 1)))
        k.append(np.where(tt < .5, .62, 1.0 if t == 1 else 1.12) * r.normal(1, .05, (n, 1)))
    V, k = np.stack(V, 1).reshape(-1, 3), np.stack(k, 1).reshape(-1)
    f = [(0, 3, 4, 1), (1, 4, 5, 2), (3, 6, 4), (4, 7, 5)]
    if np.einsum("ij,ij->i", np.cross(V[3::8][:8] - V[0::8][:8], V[1::8][:8] - V[0::8][:8]), N[:8]).mean() < 0:
        f = [q[::-1] for q in f]
    o = r.uniform(0, 7, (n, 2))
    tv = np.array([(0, -.5), (0, 0), (0, .5), (1, -.5), (1, 0), (1, .5), (1.11, -.25), (1.11, .25)])
    uv = np.stack([o[:, None, 0] + tv[None, :, 0] * L, o[:, None, 1] + tv[None, :, 1] * w], -1).reshape(-1, 2)
    F = [tuple(8 * i + q for q in g) for i in range(n) for g in f]
    side = np.repeat(S_, 8, 0) * np.tile([-.35, 0, .35, -.4, 0, .4, -.2, .2], n)[:, None]
    a.paint(K.Piece(V, F, None, uv[[i for g in F for i in g]]), np.repeat(rgb, 8, 0) * k[:, None], mat, smooth=True, nrm=unit(np.repeat(N, 8, 0) + side), occ=.45)


EAVES = [(.0, .16, "#A2906C"), (.16, .27, "#7B6B4C"), (.27, .36, "#BCA87E"), (.36, 1.0, "#8A7857")]                   # 檐口切面自上而下：茅、麻秆、稻草、茅


def edge_band(a, rows, cols, moss=0.0, closed=True, mat="cut", occ=.5, flip=False):
    """几圈点连成的切面：rows 自上而下，cols 每一圈的颜色（十六进制或 (n,3)）。u 沿檐口。"""
    m, n = len(rows), len(rows[0])
    V = np.concatenate(rows)
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([rows[0], rows[0][:1]]), axis=0), axis=1))]
    arc = np.r_[0, np.cumsum([np.linalg.norm(rows[i + 1] - rows[i], axis=1).mean() for i in range(m - 1)])]
    F, uv = [], []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f = f[::-1] if flip else f
            F.append(tuple(p * n + q % n for p, q in f))
            uv += [(per[q], arc[p]) for p, q in f]
    c = np.concatenate([np.tile(K.srgb(q), (n, 1)) if isinstance(q, str) else q for q in cols])
    c = c * a.rng.normal(1, .045, (len(V), 1)) * ((.84, .83, .84) if mat == "cut" else 1.0)            # 老檐口：褪成灰褐
    if moss:
        k = np.clip(moss_at(V, moss, 3) * .8, 0, .7) * np.repeat(np.linspace(1, .1, m), n)
        c = mix(c, "#73803F", k)
    a.paint(K.Piece(V, F, None, np.array(uv)), c, mat, smooth=True, occ=occ)


def shell_piece(a, rows, col, uo, closed, mat="kaya", occ=.45, flip=False):
    """屋面的一层：u 顺坡，v 沿檐。"""
    m, n = len(rows), len(rows[0])
    V = np.concatenate(rows)
    per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([rows[0], rows[0][:1]]), axis=0), axis=1))]
    arc = np.r_[0, np.cumsum([np.linalg.norm(rows[i + 1] - rows[i], axis=1).mean() for i in range(m - 1)])]
    F, uv = [], []
    for i in range(m - 1):
        for j in range(n if closed else n - 1):
            f = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            f = f[::-1] if flip else f
            F.append(tuple(p * n + q % n for p, q in f))
            uv += [(arc[p] + uo, per[q]) for p, q in f]
    a.paint(K.Piece(V, F, None, np.array(uv)), col, mat, smooth=True, occ=occ)


def kabuto_roof(a, K_, patch=(), gap=.42, soffit=True, logs=None):
    """整个屋顶：檐口切面、下檐、兜、小山花、屋脊。返回窗墙的位置给门窗用。"""
    r, ring, th, moss, seed = a.rng, K_.ring, K_.th, K_.moss, K_.seed
    n = ring.n
    col = lambda P, k=1.0: kaya_col(a, P, moss, seed, K_.ze, patch=patch) * (np.asarray(k)[..., None] if np.ndim(k) else k)
    jit = lambda P, s: P + r.normal(0, s, P.shape)
    # ---- 檐口：外沿鼓出来一点，四层草一道一道
    prof = [(.045, .015), (.085, -.05), (.085, -.10), (.055, -.112), (.065, -.165), (.040, -.178), (.045, -.225), (.02, -.238), (.0, -.34), (-.06, -.45), (-.20, -th)]
    tone = ["#9C8A66", "#A89670", "#94835F", "#6F6146", "#83734F", "#6B5D42", "#C2AF86", "#8F7D59", "#94825E", "#857452", "#6A5C42"]
    rows = [jit(K_.pts(K_.ze, o, d), .007) for o, d in prof]
    edge_band(a, rows, tone, moss=moss * .9)
    eave_in = rows[-1]
    # ---- 两张皮
    (l0, h0), (l1, h1) = K_.shells()
    arch = l1 - (h0 - .10)                                                       # 兜檐比下檐收头高出多少：长边 0，两头最高
    lay = [(l0, h0, 2, 0), (l1, h1, 3 if K_.zr - K_.ze > 5.4 else 2, 1)]
    P_, D_, N_ = [], [], []
    for lo, hi, m, which in lay:
        for j in range(m):
            f0, f1 = j / m, (j + 1) / m
            z = lambda f: lo + (hi - lo) * f
            lip = r.uniform(.030, .050)
            dz = (f1 - f0)
            if j == 0 and which == 0:
                R_ = [rows[0], K_.pts(z(.10 * dz), .03, .02), K_.pts(z(.5 * dz), .01, 0), K_.pts(z(min(1, f1 + .06)), 0, 0)]
                k = [.98, 1.05, 1.0, .92]
            elif j == 0:
                R_ = [K_.pts(z(0), .03, -.01), K_.pts(z(.05), .055, .02), K_.pts(z(.35 * dz), .02, 0), K_.pts(z(min(1, f1 + .05)), 0, 0)]
                k = [.90, 1.06, 1.0, .92]
            else:
                R_ = [K_.pts(z(f0), -.01, -.02), K_.pts(z(f0), .03, lip * .5), K_.pts(z(f0 + .14 * dz), .025, lip), K_.pts(z(f0 + .55 * dz), .008, lip * .4), K_.pts(z(min(1, f1 + .05)), 0, 0)]
                k = [.55, .88, 1.08, 1.0, .92]
            R_ = [R_[0]] + [jit(q, .010) for q in R_[1:]]
            shell_piece(a, R_, np.concatenate([col(q, k_) for q, k_ in zip(R_, k)]), .37 * (j + 3 * which), True)
        # 草束的落点：沿一圈按间距撒，三排错开
        per = np.linalg.norm(np.roll(K_.pts(lo + (hi - lo) * .4), -1, 0) - K_.pts(lo + (hi - lo) * .4), axis=1)
        H = np.linalg.norm(K_.pts(hi) - K_.pts(lo), axis=1).mean()
        rowsn = max(3, int(round(H / .56)))
        for q in range(rowsn):
            m_ = max(8, int(per.sum() / gap))
            i = r.choice(n, m_, p=per / per.sum())
            u = r.random(m_)[:, None]
            i2 = (i + 1) % n
            f = np.clip((q + .75 + r.normal(0, .16, m_)) / rowsn, (.27, .17)[which], .99)      # 最下面一排不越过檐口，免得草梢悬在外面
            zz = lambda f, i: lo[i] + (hi[i] - lo[i]) * f

            def pt(f):
                out = []
                for idx in (i, i2):
                    X = np.zeros((m_, 3))
                    zf = zz(f, idx)
                    Xl, Xr, Y, c = K_.Xof(zf, 0), K_.Xof(zf, 1), K_.Y(zf), K_.cr(zf)
                    g = Ring.at(Sub(ring, idx), Xl, Xr, Y, c)
                    X[:, :2], X[:, 2] = g, zf
                    out.append(X)
                return out[0] * (1 - u) + out[1] * u
            p, p1 = pt(f), pt(np.maximum(f - .06, -.02))
            e_ = K_.pts(lo + (hi - lo) * .5)
            side = e_[i2] - e_[i]
            d = p1 - p
            P_.append(p)
            D_.append(d)
            N_.append(np.cross(side, -d))
    P_, D_, N_ = np.concatenate(P_), np.concatenate(D_), unit(np.concatenate(N_))
    N_ = np.where((N_[:, 2] < 0)[:, None], -N_, N_)
    ok = (P_[:, 2] < K_.top - .3) & (N_[:, 2] > .15)
    P_, D_, N_ = P_[ok], D_[ok], N_[ok]
    m = len(P_)
    c = kaya_col(a, P_ + r.normal(0, .12, P_.shape), moss * 1.05, seed, K_.ze, base=("#8D836C", "#9F957C", "#7E7560"), patch=patch) * r.normal(1.02, .09, (m, 1))
    new = r.random(m) < .05
    c[new] = K.srgb("#BDA97E") * r.normal(1, .06, (int(new.sum()), 1))
    bundles(a, P_, D_, N_, r.uniform(.32, .56, m), r.uniform(.20, .36, m), c)
    # ---- 兜檐的切面和窗洞顶
    walls = []
    for k, e in enumerate(K_.ends):
        s = (-1, 1)[k]
        if e is None:
            continue
        idx = np.flatnonzero(K_.e == s)
        base = K_.pts(l1, .03, -.01)[idx]
        w = ss(.0, .45, (l1 - (h0 - .10))[idx])
        yz = base[:, 1:]
        tan = unit(np.gradient(yz, axis=0))
        nn = np.stack([-tan[:, 1], tan[:, 0]], 1)
        mid = np.array([0, (e["zs"] + e["z1"]) / 2])
        nn = np.where((((mid - yz) * nn).sum(1) < 0)[:, None], -nn, nn)
        nn = unit(nn + unit(mid - yz) * .35)
        t2 = .36
        def step(q, x_):
            o = nn * (t2 * q * w)[:, None]
            return np.column_stack([base[:, 0] + s * x_ * w, base[:, 1] + o[:, 0], base[:, 2] + o[:, 1]])
        prof = [(0, 0), (.16, .045), (.30, .035), (.32, .0), (.46, .010), (.48, -.02), (.62, -.02), (.66, -.05), (1.0, -.16)]
        tone2 = ["#9C8A66", "#A89670", "#94835F", "#6F6146", "#BCA87E", "#7B6B4C", "#94825E", "#857452", "#6A5C42"]
        rows2 = [step(q, x_) + r.normal(0, .005, (len(idx), 3)) * w[:, None] for q, x_ in prof]
        edge_band(a, rows2, tone2, moss=moss * .4, closed=False)
        lip = rows2[-1]
        back = lip.copy()
        back[:, 0] = np.where(w > .02, s * (e["xw"] - .06), lip[:, 0])
        edge_band(a, [lip, back], ["#6A5C42", "#4A4030"], closed=False, mat="kaya", occ=.8)
        # 两角：兜檐刚抬起来的那一小段，后面补一道草，免得从缝里看穿
        low_ = K_.pts(h0, -.05, -.10)[idx]
        gapz = (l1 - h0)[idx]
        for run in np.split(np.arange(len(idx)), np.flatnonzero(np.diff((gapz < .75).astype(int))) + 1):
            if gapz[run[0]] < .75 and len(run) > 1:
                up_ = base[run] - [0, 0, .03]
                up_[:, 0] -= s * .10
                up_[:, 1] *= .985
                dn_ = low_[run] - [0, 0, .12]
                dn_[:, 0] -= s * .06
                edge_band(a, [up_, dn_], ["#857452", "#5A4D37"], closed=False, mat="cut", occ=.6)
        # 下檐收头贴到窗墙脚
        top = K_.pts(h0, 0, 0)[idx]
        fin = top.copy()
        fin[:, 0] = np.where(w > .02, s * (e["xw"] - .05), top[:, 0])
        fin[:, 2] += .05 * w
        shell_piece(a, [top, fin], col(np.vstack([top, fin]), .85), 0, False)
        walls.append((k, s, e))
    # ---- 顶上：两片人字坡、小山花
    z2 = np.array(K_.z2)
    xg = [float(K_.Xof(z2[k], k)) for k in (0, 1)]
    m = K_.ring.t[K_.ring.side == 0].size
    nl = 2
    for s in SIDES:
        for j in range(nl):
            f0, f1 = j / nl, (j + 1) / nl
            def row(f, out, dz, jr=0.0):
                t = np.linspace(0, 1, m + 1)[::-s]
                zb = z2[0] + (z2[1] - z2[0]) * t
                z = zb + (K_.zr - zb) * f
                x = -(xg[0] + .16) + (xg[0] + xg[1] + .32) * t
                y = s * (K_.Y(z) * (f < .999) + out)
                w = .045 * nz(x + seed, y + z * .7, .42, 201)
                return np.column_stack([x, y, z + dz + w]) + r.normal(0, jr, (m + 1, 3)) * [0, 1, 1]
            R_ = [row(f0, .02, -.14 if j == 0 else -.02), row(f0 + .02, .045, .02, .012), row(f0 + .14, .02, .05, .010), row(f0 + .3, .006, .02), row(min(1, f1 + .04), 0, 0)]
            shell_piece(a, R_, np.concatenate([col(q, k_) for q, k_ in zip(R_, (.6, .9, 1.06, 1.0, .92))]), .3 * j, False)
        q = int((xg[0] + xg[1]) / gap * 2)
        zz = r.uniform(z2.max() + .35, K_.zr - .25, q)
        p = np.column_stack([r.uniform(-xg[0], xg[1], q), s * K_.Y(zz), zz])
        d = np.column_stack([np.zeros(q), s * (K_.Y(zz - .1) - K_.Y(zz)), np.full(q, -.1)])
        nn = unit(np.column_stack([np.zeros(q), s * -d[:, 2], np.abs(d[:, 1])]))
        bundles(a, p, d, nn, r.uniform(.34, .55, q), r.uniform(.22, .38, q), kaya_col(a, p, moss, seed, K_.ze, base=("#8D836C", "#9F957C", "#7E7560"), patch=patch) * r.normal(1.02, .09, (q, 1)))
    for k, s in enumerate(SIDES):
        z0, x0 = z2[k], s * (xg[k] + .16)
        yb = float(K_.Y(z0)) + .05
        q = np.linspace(-1, 1, 9)
        outl = lambda c, dz: np.column_stack([np.full(9, 0.0), q * yb * c, z0 - .10 + (K_.zr + .02 - z0 + .10) * (1 - np.abs(q)) * c + dz])
        rows3 = [outl(1, 0) + [x0, 0, 0], outl(.93, -.03) + [x0 + s * .03, 0, 0], outl(.80, -.05) + [x0 + s * .02, 0, 0], outl(.78, -.05) + [x0 - s * .02, 0, 0], outl(.62, -.06) + [x0 - s * .05, 0, 0], outl(.60, -.06) + [x0 - s * .55, 0, 0]]
        edge_band(a, rows3, ["#9C8A66", "#A89670", "#94835F", "#7B6B4C", "#857452", "#4A4030"], closed=False, flip=s < 0, moss=moss * .3)
        with a.at((x0 - s * .50, 0, 0), yaw=s * pi / 2):                          # 山花里：木板底、几根竖棂
            h = K_.zr - z0
            a.put(K.Piece([(-yb * .70, 0, z0 - .10), (yb * .70, 0, z0 - .10), (0, 0, z0 + h * .72)], [(0, 1, 2)]).box_uv(r), "dark", "#3A3028", 0)
            for u in np.arange(-.4, .41, .16) * yb:
                W.wbar(a, u - .022, u + .022, z0 - .05, z0 + h * .70 * (1 - abs(u) / (yb * .72)) - .02, .05, 0, W.TIMD, "kb")
        xi = s * (xg[k] - .42)                                                   # 兜的斜面到山花之间那一小块平台
        a.put(K.Piece([(x0, -yb, z0 - .02), (x0, yb, z0 - .02), (xi, yb, z0 + .05), (xi, -yb, z0 + .05)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]).box_uv(r), "kaya", "#7F745D", .02, occ=.6)
    ridge(a, K_, xg, logs)
    # ---- 檐底：从切面收到墙头，椽子和横竹
    if soffit:
        nn, zw = K_.hy, K_.ze - th + .62
        wl = K_.ring.at(K_.hx - .02, K_.hx - .02, K_.hy - .02, .05)
        wt = np.column_stack([wl, np.full(n, zw)])
        edge_band(a, [eave_in, wt], ["#6A5C42", "#54492F"], mat="kaya", occ=.7)
        for s in SIDES:
            for x in np.arange(-K_.hx + .3, K_.hx, .98):
                PG.bar(a, r, (x, s * (K_.hy - .05), zw - .07), (x, s * (K_.Ry - .32), K_.ze - th - .015), .07, .07, ["#6B5442"], "wood", lite=True)
            for y in np.arange(-K_.hy + .3, K_.hy, .98):
                PG.bar(a, r, (s * (K_.hx - .05), y, zw - .07), (s * (K_.Rx - .32), y, K_.ze - th - .015), .07, .07, ["#6B5442"], "wood", lite=True)
            a.put(K.tube([(-K_.Rx + .5, s * (K_.Ry - .42), K_.ze - th - .06), (K_.Rx - .5, s * (K_.Ry - .42), K_.ze - th - .06)], .030, 5, caps=False), "wood", "#9A8658", .04, smooth=True)
            a.put(K.tube([(s * (K_.Rx - .42), -K_.Ry + .5, K_.ze - th - .06), (s * (K_.Rx - .42), K_.Ry - .5, K_.ze - th - .06)], .030, 5, caps=False), "wood", "#9A8658", .04, smooth=True)
    return walls


class Sub:
    """Ring 里挑出来的几个点，复用 Ring.at。"""

    def __init__(self, ring, i):
        self.side, self.t, self.n = ring.side[i], ring.t[i], len(i)


def ridge(a, K_, xg, logs):
    """芝棟 / 杉皮棟：草脊上包一层杉皮，竹竿横压，一对对原木交叉骑在上面，叉口里躺一根长木。"""
    r, z = a.rng, K_.zr
    x0, x1 = -(xg[0] + .24), xg[1] + .24
    m = max(5, int((x1 - x0) / .55))
    xs = np.linspace(x0, x1, m + 1)
    sec = np.array([(-.86, -.62), (-.80, -.42), (-.62, -.12), (-.40, .12), (-.22, .24), (0, .28), (.22, .24), (.40, .12), (.62, -.12), (.80, -.42), (.86, -.62)])
    wob = .03 * np.sin(xs * 1.1 + K_.seed)
    rows = [np.column_stack([xs, np.full(m + 1, y) + r.normal(0, .012, m + 1), z + h + wob + r.normal(0, .010, m + 1)]) for y, h in sec]
    V = np.concatenate(rows)
    F = [(j * (m + 1) + q, j * (m + 1) + q + 1, (j + 1) * (m + 1) + q + 1, (j + 1) * (m + 1) + q) for j in range(len(sec) - 1) for q in range(m)]
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]
    c = mix(np.tile(K.srgb("#6E5B49"), (len(V), 1)), "#8A7560", np.clip(.5 + 1.2 * nz(V[:, 0] * 2.2, V[:, 1], .9, 64), 0, 1))
    g = np.clip(.35 + 1.4 * nz(V[:, 0] * .8, V[:, 1] * 1.5, 1.0, 65), 0, 1) * .75 * K_.moss
    c = mix(c, "#73823F", np.clip(g, 0, .9)) * np.repeat([.6, .85, .95, 1, 1.02, 1.05, 1.02, 1, .95, .85, .6], m + 1)[:, None]
    a.paint(K.Piece(V, F, None, np.array([(arc[f // (m + 1)], V[f][0]) for q in F for f in q])), c, "bark", smooth=True, occ=.5)
    lo = [(y * .84, h - .15 - .06 * (1 - abs(y))) for y, h in sec]                    # 里头那一层的下沿
    for s, x in ((-1, x0), (1, x1)):                                              # 两头的断面，再往里收一截
        k = len(sec)
        p = [(x, y, z + h) for y, h in sec] + [(x, y, z + h) for y, h in lo] + [(x - s * .45, y, z + h) for y, h in lo]
        f = [(q, k + q, k + q + 1, q + 1) for q in range(k - 1)]
        f += [(k + q, 2 * k + q, 2 * k + q + 1, k + q + 1) for q in range(k - 1)]
        a.put(K.Piece(p, f if s > 0 else [q[::-1] for q in f]).box_uv(r), "bark", "#6E5F4C", .02, occ=.4)
    for s in SIDES:                                                               # 横压的竹竿
        for y, h in ((.36, .19), (.66, -.13)):
            a.put(K.tube([(x0 - .05, s * y, z + h - .01), ((x0 + x1) / 2, s * y, z + h + .02), (x1 + .05, s * y, z + h - .01)], .030, 5, r, .02), "wood", ["#8E7C54", "#9C8A60"][int(r.integers(2))], .05, smooth=True)
    k = logs or max(3, int(round((x1 - x0) / .92)))
    for i, x in enumerate(np.linspace(x0 + .28, x1 - .28, k)):
        for s in SIDES:
            t, u = r.normal(0, .03, 2), r.uniform(.92, 1.08)
            d = .055 * s
            a.put(K.tube([(x + d + t[0], s * .92, z - .52), (x + d, s * .02, z + .43), (x + d - t[0], -s * .42 * u, z + .43 + .44 * u)], [.062, .058, .050], 6, r, .05), "bark", ["#6B5A4A", "#7A6856", "#5F5044"][int(r.integers(3))], .06, smooth=True)
        if i % 2 == 0:
            a.put(K.tube([(x - .02, -.10, z + .40), (x - .02, .10, z + .47)], .085, 5, r, .05), "straw", "#8F7E5C", .05, smooth=True)
    n = 5
    a.put(K.tube([(x, 0, z + .545 + .02 * sin(x * 1.7)) for x in np.linspace(x0 - .25, x1 + .25, n)], [.060, .066, .062, .066, .055], 6, r, .03), "bark", "#7A6856", .04, smooth=True)


# ============================================================================ 房子
OLDW, OLDD = ["#655648", "#5A4C40", "#706152"], ["#4A3E35", "#41362E", "#54473C"]          # 日晒雨淋的旧木、熏黑的梁柱
MUD, MUDD = "#B09570", "#C2A77F"


def quad(a, P, mat, col, j=.02, **k):
    a.put(K.Piece(P, [(0, 1, 2, 3)]).box_uv(a.rng), mat, col, j, **k)


def floor(a, x0, x1, y0, y1, z, mat, col, step=.85, j=0.0, **k):
    """分成小格的地面。"""
    nx, ny = max(1, int(round((x1 - x0) / step))), max(1, int(round((y1 - y0) / step)))
    X_, Y_ = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1))
    V = np.column_stack([X_.ravel(), Y_.ravel(), np.full(X_.size, z) + (a.rng.normal(0, j, X_.size) if j else 0)])
    F = [(q * (nx + 1) + i, q * (nx + 1) + i + 1, (q + 1) * (nx + 1) + i + 1, (q + 1) * (nx + 1) + i) for q in range(ny) for i in range(nx)]
    a.put(K.Piece(V, F, None, V[[i for f in F for i in f]][:, :2]), mat, col, 0, smooth=True, **k)


def mud(a, u0, u1, v0, v1, col=MUD, holes=(), step=.6, top=None):
    """土壁：下沿返潮发深，上沿挂灰。"""
    SH.panel(a, a.rng, u0, u1, v0, v1, col, "mud", step=step, wob=.006, holes=holes, top=top, shade=lambda u, v: (1 - .22 * np.exp(-np.maximum(v - v0, 0) / .22) - .14 * np.clip(K.perlin(u * 1.5 + v1, v * .6, 73) * 1.6, 0, 1))[:, None] * np.array([[1.04, 1.0, .96]]))


def side_wall(a, hw, zt, posts, parts, beams=(), tone=OLDW, post=.16, fine=True):
    """一面木构墙：parts = [(种类, u0, u1, v0, v1)]，比 m13 的多一种 mud 土壁。局部 −Y 朝外。"""
    for k, u0, u1, v0, v1 in parts:
        if k == "mud":
            mud(a, u0, u1, v0, v1)
    W.facade(a, hw, .10, zt, posts, [p for p in parts if p[0] != "mud"], beams, post=post, tone=tone, fine=fine)


def window_band(a, K_, k, s, e, lit=True):
    """兜檐底下养蚕的那一排窗：满面木格子，两边收成木板，里头透光。"""
    r = a.rng
    z0, z1 = e["zs"] - .06, e["z1"] + .10
    with a.at((s * e["xw"], 0, 0), yaw=s * pi / 2):
        w0, w1 = float(K_.Y(z0)) - .56, float(K_.Y(z1)) - .32
        quad(a, [(-w0, .03, z0), (w0, .03, z0), (w1, .03, z1), (-w1, .03, z1)], "dark", "#3A2F27")
        hw = w1 - .30
        n = max(2, int(round(hw * 2 / .95)))
        u = np.linspace(-hw, hw, n + 1)
        for i in range(n):
            W.lattice(a, r, u[i] + .05, u[i + 1] - .05, z0 + .20, z1 - .20, -.01, 5, 3, OLDW, paper=lit and i % 3 != 2, t=.026, frame=.05)
        for q in u:
            W.wbar(a, q - .05, q + .05, z0 + .05, z1 - .05, .07, 0, OLDD, "ktb")
        for q0, q1 in ((-w0 + .05, -hw - .05), (hw + .05, w0 - .05)):
            c = np.linspace(q0, q1, max(2, int(abs(q1 - q0) / .22)) + 1)
            for i in range(len(c) - 1):
                h = min(1.0, max(.15, (w0 - max(abs(c[i]), abs(c[i + 1]))) / max(w0 - w1, .25) + .10))
                W.wbar(a, c[i] + .004, c[i + 1] - .004, z0 + .05, z0 + (z1 - z0) * min(h, .93), .025, 0, OLDW, "kb")
        W.wbar(a, -w0 + .30, w0 - .30, z0 + .04, z0 + .20, .10, 0, OLDD, "k")
        W.wbar(a, -hw - .08, hw + .08, z1 - .22, z1 - .08, .09, 0, OLDD, "k")


def footing(a, hx, hy, h=.10):
    """墙脚：一圈礅石，底下往坡里多埋一截。"""
    W.plinth(a, None, hx + .06, hy + .06, h, FIELD, .7)


def inside_roof(a, K_, x0, x1, z0, zt, hip=False):
    """从屋里抬头看到的草顶里面：两面坡、竹椽、横绑的竹竿，交叉处用草绳扎住；越往上熏得越黑。x0 x1 这一截；hip：x1 那头也是斜坡（寄栋），不给就是直着截断。"""
    r = a.rng
    zs = np.linspace(z0, zt, 6)
    y = np.maximum(K_.Y(zs) - .66, .02)
    y[0] = K_.hy - .06
    xe = np.minimum(K_.Xof(zs, 1) - .66, x1) if hip else np.full(6, x1)
    if hip:
        xe[0] = K_.hx - .06
    soot = np.linspace(1.06, .52, 6)
    n = 6 if x1 - x0 > 4 else 4
    for s in SIDES:
        g = np.linspace(0, 1, n + 1)
        V = np.array([(x0 + (xe[i] - x0) * t, s * y[i], zs[i]) for i in range(6) for t in g])
        V[n + 1:, 1] += r.normal(0, .025, 5 * (n + 1)) * (np.arange(5 * (n + 1)) % (n + 1) % n > 0)        # 两头不动，和山面、斜面才接得严
        F = [(i * (n + 1) + j, i * (n + 1) + j + 1, (i + 1) * (n + 1) + j + 1, (i + 1) * (n + 1) + j) for i in range(5) for j in range(n)]
        uv = np.column_stack([V[:, 2] * 1.3, V[:, 0]])
        F = F if s > 0 else [f[::-1] for f in F]
        a.put(K.Piece(V, F, None, uv[[i for f in F for i in f]]), "kaya", "#7E6A4E", 0, k=np.repeat(soot, n + 1) * r.normal(1, .05, len(V)), smooth=True, occ=.45)
        xs = np.arange(x0 + .30, x1 - .1, .82)
        for x in xs:
            top = int(np.sum(xe > x + .05))
            if top > 2:
                a.put(K.tube([(x + r.normal(0, .015), s * (y[i] - .055), zs[i]) for i in (0, top // 2, top - 1)], [.045, .040, .034], 5, caps=False), "wood", ["#6B563D", "#5A4835", "#4C3E30"][int(r.integers(3))], .08, smooth=True)
        for i in (1, 2, 3, 4):
            q = np.array([(x0, s * (y[i] - .115), zs[i]), (xe[i] - .02, s * (y[i] - .115), zs[i])])
            a.put(K.tube(q, .027, 5, caps=False), "wood", "#7A6446" if i < 3 else "#54442F", .06, smooth=True)
            for x in xs:                                                          # 草绳扎的结，留一截绳头
                if x < xe[i] - .1 and i < 4:
                    a.put(K.tube([(x - .05, s * (y[i] - .03), zs[i] - .03), (x, s * (y[i] - .155), zs[i] + .01), (x + .05, s * (y[i] - .05), zs[i] + .05)], .016, 4, caps=False), "straw", "#A08B62", .08, smooth=True)
                    if r.random() < .3:
                        a.put(K.tube([(x, s * (y[i] - .15), zs[i]), (x + .03, s * (y[i] - .17), zs[i] - r.uniform(.10, .22))], [.010, .005], 3, caps=False), "straw", "#A08B62", .08)
    q, top = float(y[-1]) + .03, zs[-1] - .02                                       # 脊缝底下一条压脊的板，挡住天光
    a.put(K.Piece([(x0, -q, top), (x0, q, top), (xe[-1] + .05, q, top), (xe[-1] + .05, -q, top)], [(0, 1, 2, 3)]).box_uv(r), "dark", "#33291F", 0, occ=.6)
    if hip:
        V = [(xe[i], e * y[i], zs[i]) for i in range(6) for e in SIDES]
        a.put(K.Piece(V, [(2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3) for i in range(5)]).box_uv(r), "kaya", "#7E6A4E", 0, k=np.repeat(soot, 2), occ=.45)
        for v in np.arange(-y[0] + .5, y[0] - .3, .82):
            top = int(np.sum(y > abs(v) + .05))
            if top > 1:
                a.put(K.tube([(xe[i] - .06, v, zs[i]) for i in (0, top - 1)], [.045, .036], 5, caps=False), "wood", "#5A4835", .08, smooth=True)


def kabuto_end(a, K_, s, e, z0, zt):
    """兜那一头从屋里看：下檐里的斜面、透光的窗、上头的板。"""
    r = a.rng
    xo, xi, yo = K_.hx - .08, e["xw"] - .06, K_.hy - .06
    yl, yu = float(K_.Y(e["zs"])) - .60, float(K_.Y(e["z1"])) - .50
    zs, z1 = e["zs"] + .10, e["z1"] + .22
    V = np.array([(s * xo, -yo, z0), (s * xo, yo, z0), (s * xi, yl, zs), (s * xi, -yl, zs)])
    a.put(K.Piece(V, SH.orient(V, [(0, 1, 2, 3)], (s * 99, 0, 99))).box_uv(r), "kaya", "#76634A", 0, occ=.6)
    for q in SIDES:                                                               # 坡面和山面之间的尖角
        V = np.array([(s * (xi - .02), q * yo, z0 - .01), (s * (xo + .02), q * yo, z0 - .01), (s * (xi - .02), q * (yl - .08), zs + .06)])
        a.put(K.Piece(V, SH.orient(V, [(0, 1, 2)], (0, q * 99, 99))).box_uv(r), "kaya", "#76634A", 0, occ=.6)
    with a.at((s * (xi - .02), 0, 0), yaw=-s * pi / 2):
        quad(a, [(-yl - .06, 0, zs - .06), (yl + .06, 0, zs - .06), (yu, 0, z1), (-yu, 0, z1)], "dark", "#5C4B3C")
        w = yu - .16
        quad(a, [(-w, -.02, zs + .16), (w, -.02, zs + .16), (w, -.02, z1 - .36), (-w, -.02, z1 - .36)], "lamp", "#F4E6C4", 0)
        for u in np.linspace(-w, w, int(w * 5.4) + 1):
            W.wbar(a, u - .022, u + .022, zs + .14, z1 - .34, .06, 0, OLDD, "ktb")
        for z in (zs + .14, (zs + z1) / 2 - .1, z1 - .36):
            W.wbar(a, -w - .04, w + .04, z - .03, z + .03, .07, 0, OLDD, "k")
        a.put(K.Piece([(-yu - .1, 0, z1), (yu + .1, 0, z1), (.12, 0, zt + .25), (-.12, 0, zt + .25)], [(0, 1, 2, 3)]).box_uv(r), "dark", "#46392F", 0)


def crack(a, u, v, L, ang=-1.2, y=-.012):
    """墙上一道细裂纹，走几步拐一下，半路分一岔。"""
    r = a.rng
    def run(p, th, L, w):
        P = [np.array(p, float)]
        for _ in range(max(2, int(L / .11))):
            th2 = th + r.normal(0, .5)
            P.append(P[-1] + np.array([cos(th2), sin(th2)]) * .11 * r.uniform(.7, 1.2))
        P = np.array(P)
        t = unit(np.gradient(P, axis=0))
        o = np.column_stack([-t[:, 1], t[:, 0]]) * (w * np.linspace(1, .25, len(P)))[:, None]
        m = len(P)
        V = [(*[q[0], y, q[1]],) for q in np.vstack([P - o, P + o])]
        F = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
        n = np.cross(np.subtract(V[1], V[0]), np.subtract(V[m], V[0]))
        a.put(K.Piece(V, F if n[1] < 0 else [f[::-1] for f in F]).box_uv(), "tone", "#5B4A36", 0, occ=0)
        return P
    P = run((u, v), ang, L, .007)
    k = P[len(P) // 2]
    run(k, ang + r.choice([-1, 1]) * .9, L * .45, .005)


def flaked(a, u, v, w, h, y=-.010):
    """剥了一块的土壁：露出底下的粗泥和竹编。"""
    r = a.rng
    n = 11
    t = np.arange(n) * TAU / n
    q = r.uniform(.50, 1.1, n)
    P = np.column_stack([u + w / 2 * q * np.cos(t), np.full(n, y), v + h / 2 * q * np.sin(t)])
    a.put(K.Piece(P, [tuple(range(n))]).box_uv(r), "soil", "#8A6E4C", 0, occ=.3)
    for i in range(3):
        z = v - h * .28 + h * .28 * i
        W.wbar(a, u - w * .30, u + w * .30, z - .011, z + .011, -y + .006, 0, "#A08C5C", "k")
    for i in range(3):
        x = u - w * .22 + w * .22 * i
        W.wbar(a, x - .010, x + .010, v - h * .30, v + h * .30, -y + .012, 0, "#8E7A4E", "ktb")


def log_beam(a, p, q, r0=.13, sag=.10, col=None):
    """弯的大梁：一根原木，中间拱起。"""
    p, q = A3(*p), A3(*q)
    m = (p + q) / 2 + UP * sag
    a.put(K.tube([p, (p + m) / 2 + UP * sag * .3, m, (q + m) / 2 + UP * sag * .3, q], [r0, r0 * .94, r0 * .90, r0 * .94, r0], 8, a.rng, .04), "dark", col or OLDD[int(a.rng.integers(3))], .04, smooth=True)


SPEC = dict(A=dict(ov=1.0, ze=2.95, zr=8.95, th=.50, ends=(dict(zs=4.40, z1=5.78, z2=7.45, xw=6.0, ov=.95, cot=.80),) * 2, mx=24, my=13),
            B=dict(ov=.95, ze=2.80, zr=7.75, th=.46, ends=(dict(zs=3.98, z1=5.16, z2=6.45, xw=4.5, ov=.85, cot=.80),) * 2, mx=19, my=11),
            C=dict(ov=.92, ze=2.78, zr=6.95, th=.42, ends=(dict(zs=3.78, z1=4.86, z2=5.85, xw=2.75, ov=.80, cot=.80), None), mx=14, my=11))


def roof_of(k, seed, moss):
    hx, hy = HALF[k]
    q = SPEC[k]
    return Kabuto(hx, hy, q["ov"], q["ze"], q["zr"], q["ends"], q["th"], seed, moss, q["mx"], q["my"])


def back_side(a, K_, k):
    """灯具；背面的排烟口（百叶、上头一片熏黑）、檐下的竹沟。"""
    r = a.rng
    house_lamps(a, k)
    u, z = dict(A=(-4.0, 1.98), B=(-2.6, 1.94), C=(1.75, 1.90))[k]
    with a.at((0, K_.hy, 0) if k != "C" else (K_.hx, 0, 0), yaw=pi if k != "C" else pi / 2):
        w, h = .40, .22
        a.b(u - w - .05, u + w + .05, -.10, 0, z - h - .05, z + h + .05, OLDD[0], "wood", skip="k")
        quad(a, [(u - w, -.102, z - h), (u + w, -.102, z - h), (u + w, -.102, z + h), (u - w, -.102, z + h)], "dark", "#1E1916", 0)
        for i in range(5):
            v = z - h + .05 + .085 * i
            PG.bar(a, r, (u - w, -.115, v), (u + w, -.115, v), .06, .014, [OLDW[i % 3]], "wood", up=(0, -.6, .8), lite=True)
        for _ in range(3):                                                         # 烟熏的印子
            t = np.arange(9) * TAU / 9
            q = r.uniform(.7, 1.1, 9)
            x0 = u + r.uniform(-.25, .25)
            a.put(K.Piece([(x0 + .30 * q[i] * cos(t[i]), -.016 - .003 * _, z + h + .19 + .13 * q[i] * sin(t[i])) for i in range(9)], [tuple(range(9))]).box_uv(r), "mud", ["#5E4E3E", "#6E5C48", "#54463A"][_], .02, occ=.2)
    zg = K_.ze - K_.th - .09
    P = [(-K_.Rx + 1.0, K_.Ry - .08, zg + .05), (0, K_.Ry - .08, zg), (K_.Rx - 1.0, K_.Ry - .08, zg - .05)] if k != "C" else [(K_.Rx - .08, -K_.Ry + .9, zg + .04), (K_.Rx - .08, 0, zg), (K_.Rx - .08, K_.Ry - .9, zg - .04)]
    tb(a, P, .042, "#A3965E", n=7)
    for i, t in enumerate(np.linspace(.08, .92, 6)):
        p = A3(*P[0]) * (1 - t) + A3(*P[2]) * t
        tb(a, [p + UP * .05, p + UP * .16], .007, "#3A3632", "iron", 3)


AP = [-6.8, -4.9, -3.0, -1.1, .8, 2.7]                                            # 大屋缘侧的柱子


def house_A():
    """大屋：东头土间，中间带地炉的广间，西头座敷，前面一溜缘侧。走得进去。"""
    a = W.Asm("HOUSE_A", 1611)
    r = a.rng
    hx, hy = HALF["A"]
    K_ = roof_of("A", 4, .62)
    walls_ = kabuto_roof(a, K_, patch=((-3.4, -.6, 3.7, 6.0, -1), (1.8, 4.4, 5.2, 7.6, 1), (3.6, 5.4, 3.2, 4.4, -1)), gap=.46)
    for k, s, e in walls_:
        window_band(a, K_, k, s, e)
    footing(a, hx, hy)
    zt = 3.12
    # ---- 正面：缘侧的柱子、土间的门脸
    with a.at((0, -hy, 0)):
        for x in AP:
            PG.bar(a, r, (x, 0, .10), (x, 0, zt), .16, .16, OLDW, "wood", up=(0, -1, 0), bevel=.016, segs=2, warp=.003)
        PG.bar(a, r, (-hx - .1, -.01, 2.78), (hx + .1, -.01, 2.78), .13, .24, OLDD, "wood", bevel=.016, segs=4, warp=.004)
        side = [("board", 2.78, 3.12, .12, 2.66), ("board", 4.68, 4.86, .12, 2.66), ("board", 4.86, 6.72, .12, 1.10), ("lat", 4.92, 6.66, 1.12, 2.20), ("mud", 4.86, 6.72, 2.24, 2.68), ("mud", 3.12, 4.68, 2.36, 2.68)]
        for k, u0, u1, v0, v1 in side:
            if k == "mud":
                mud(a, u0, u1, v0, v1)
            elif k == "board":
                W.boards(a, r, u0, u1, v0, v1, .02, cols=OLDW, w=.24)
            else:
                W.lattice(a, r, u0, u1, v0, v1, -.01, 13, 2, OLDW)
        for x in (3.12, 4.68, 6.8):
            PG.bar(a, r, (x, 0, .10), (x, 0, zt), .15, .15, OLDW, "wood", up=(0, -1, 0), bevel=.014, segs=2)
        PG.bar(a, r, (3.05, -.02, 2.30), (6.9, -.02, 2.30), .13, .15, OLDW, "wood", bevel=.012)
        PG.bar(a, r, (3.05, -.02, 1.12), (3.05, -.02, 1.13), .10, .10, OLDW, "wood", lite=True)
        W.wbar(a, 4.86, 6.72, 1.05, 1.17, .08, 0, OLDD, "k")
        with a.at((3.12, .09, 0)):                                                # 大木门往旁边拉开，贴在里侧
            W.boards(a, r, -.02, .72, .14, 2.24, .0, cols=OLDW, w=.18, both=True)
        # 缘侧的板和底下
        for q in range(4):
            PG.bar(a, r, (-hx, -.06 + .115 + .235 * q, .47), (2.62, -.06 + .115 + .235 * q, .47), .228, .05, ["#857059", "#8F7A62", "#7A6650"], "wood", segs=4, bevel=.010, warp=.002)
        W.wbar(a, -hx, 2.62, .32, .45, .06, 0, OLDD, "k")
        quad(a, [(-hx, .10, .02), (2.62, .10, .02), (2.62, .10, .44), (-hx, .10, .44)], "dark", "#2E261F")
        for x in np.arange(-6.2, 2.4, 1.24):
            W.wbar(a, x - .05, x + .05, .02, .34, .03, 0, OLDD, "ktb")
        a.put(SH.block(r, 1.9, .55, .27, .06, .02).move(-.15, -.42, .11), "step", "#8B8A7F", .02)     # 沓脱石
        a.put(SH.block(r, 1.5, .50, .17, .05, .02).move(3.9, -.36, .03), "step", "#8C8A7E", .02)
    # ---- 缘侧里头的纸门
    with a.at((0, -3.35, 0)):
        for i, (u0, u1) in enumerate(zip(AP[:-1], AP[1:])):
            u0, u1 = u0 + .08, u1 - .08
            mud(a, u0, u1, 2.38, 2.95)
            if i in (0, 1, 4):
                m = (u0 + u1) / 2
                for p, q, o in ((u0, m + .03, .02), (m - .03, u1, .05)):
                    W.boards(a, r, p, q, .50, .96, -o - .03, cols=OLDW, w=.30)
                    W.lattice(a, r, p, q, .94, 2.30, o, 3, 5, OLDW, t=.024, frame=.055)
            elif i == 2:
                W.boards(a, r, u0, u0 + .86, .50, .96, -.05, cols=OLDW, w=.30, both=True)
                W.lattice(a, r, u0, u0 + .86, .94, 2.30, .02, 3, 5, OLDW, t=.024, frame=.055)
        for x in AP:
            PG.bar(a, r, (x, 0, .48), (x, 0, 3.05), .14, .14, OLDW, "wood", up=(0, -1, 0), lite=True)
        PG.bar(a, r, (-hx, 0, 2.34), (2.7, 0, 2.34), .13, .11, OLDW, "wood", lite=True)
        with a.at((0, .06, 0), yaw=pi):                                           # 从屋里看的背面
            mud(a, -2.62, 6.70, 2.38, 3.04, MUDD)
            for i in (0, 1, 4):
                quad(a, [(-AP[i + 1] + .08, -.03, .52), (-AP[i] - .08, -.03, .52), (-AP[i] - .08, -.03, .97), (-AP[i + 1] + .08, -.03, .97)], "wood", OLDW[0])
    quad(a, [(-hx, -hy, 2.90), (-hx, -3.35, 2.90), (2.7, -3.35, 2.90), (2.7, -hy, 2.90)], "wood", "#5F4C3C")       # 缘侧的顶棚
    with a.at((2.7, -3.85, 0), yaw=-pi / 2):                                      # 缘侧东头的挡板
        W.boards(a, r, -.44, .44, .5, 2.7, .01, cols=OLDW, w=.22)
    # ---- 两头和背面
    for s in SIDES:
        with a.at((s * hx, 0, 0), yaw=s * pi / 2):
            Q = [-4.3, -2.15, 0, 2.15, 4.3]
            side_wall(a, hy, zt, Q, [("board", -4.22, 4.22, .12, 1.36), ("mud", -4.22, 4.22, 1.36, zt), ("lat", -1.9, -.25, 1.50, 2.24), ("lat", .25, 1.9, 1.50, 2.24)], ((1.38, .12), (2.36, .13), (2.88, .20)), fine=False)
    with a.at((0, hy, 0), yaw=pi):
        Q = [-6.8, -4.86, -2.91, -.97, .97, 2.91, 4.86, 6.8]
        side_wall(a, hx, zt, Q, [("board", -6.72, 6.72, .12, 1.45), ("mud", -6.72, 6.72, 1.45, zt), ("lat", -6.5, -5.2, 1.6, 2.24), ("lat", -2.7, -1.2, 1.6, 2.24), ("lat", 1.2, 2.7, 1.6, 2.24), ("board", 3.15, 4.6, .12, 2.24)], ((1.47, .12), (2.36, .13), (2.88, .20)), fine=False)
        for x in (3.5, 4.25):
            W.wbar(a, x - .03, x + .03, .2, 2.1, .08, 0, OLDD, "k")
    # ---- 屋里
    for (x, y, yaw, w) in ((0, hy - .09, 0, hx), (-hx + .09, 0, pi / 2, hy), (hx - .09, 0, -pi / 2, hy)):
        with a.at((x, y, 0), yaw=yaw):
            mud(a, -w, w, .08, 3.24, MUDD, step=.9)
            for u in np.linspace(-w + .06, w - .06, 8 if w > 5 else 5):
                W.wbar(a, u - .065, u + .065, .1, 3.1, .05, 0, OLDD, "ktb")
            W.wbar(a, -w, w, 2.30, 2.42, .05, 0, OLDD, "klr")
            for _ in range(3 if w > 5 else 2):
                crack(a, r.uniform(-w + .5, w - .5), r.uniform(1.5, 2.9), r.uniform(.5, 1.0))
            if yaw == 0:
                W.boards(a, r, -2.88, 2.55, .50, 1.22, .015, cols=["#7A6552", "#6E5A49", "#86705B"], w=.26)
                W.wbar(a, -2.9, 2.6, 1.20, 1.28, .06, 0, OLDD, "k")
                flaked(a, 3.5, 1.75, .62, .46)
            elif yaw < 0:
                W.boards(a, r, -w + .1, w - .1, .10, .95, .015, cols=["#75624F", "#6A5746", "#7F6A56"], w=.28)
                W.wbar(a, -w, w, .93, 1.0, .05, 0, OLDD, "k")
                flaked(a, -1.9, 1.9, .5, .62)
    with a.at((4.75, -hy + .09, 0), yaw=pi):
        mud(a, -2.05, -.10, .08, 1.10, MUDD)
        mud(a, -2.05, 1.95, 2.24, 3.24, MUDD)
    floor(a, 2.7, 6.74, -4.28, 4.24, .09, "soil", "#9A876C", occ=.5)
    quad(a, [(2.70, -3.35, .09), (2.70, 4.2, .09), (2.70, 4.2, .47), (2.70, -3.35, .47)], "dark", "#4A3A2E")
    PG.bar(a, r, (2.66, -3.35, .43), (2.66, 4.2, .43), .16, .15, OLDD, "wood", bevel=.02, segs=3)
    a.b(2.74, 3.18, -2.4, 2.2, .09, .28, "#6E5846", "wood", skip="bl")
    e = np.linspace(-2.9, 2.60, 20)
    for u, v in zip(e[:-1], e[1:]):                                               # 广间的地板，走得发亮
        c, zz = ["#A08466", "#92775B", "#AC8F70"][int(r.integers(3))], .50 + r.uniform(-.002, .002)
        V = np.array([(x, y, z) for y in np.linspace(-3.36, 4.2, 9) for x, z in ((u + .004, .46), (u + .008, zz), (v - .008, zz), (v - .004, .46))])
        F = [(4 * i + q, 4 * i + q + 1, 4 * i + q + 5, 4 * i + q + 4) for i in range(8) for q in range(3)]
        o = r.uniform(0, 7, 2)
        a.put(K.Piece(V, F, [.15] * 24, (V[:, [1, 0]] + V[:, [2, 2]] * [0, 1] + o)[[i for f in F for i in f]]), "wood", c, .05, k=np.tile([.6, 1, 1, .6], 9))
    for i in range(2):                                                            # 座敷的榻榻米
        for j in range(4):
            x0, y0 = -6.68 + 1.89 * i, -3.33 + 1.88 * j
            a.b(x0 + .01, x0 + 1.87, y0 + .01, y0 + 1.86, .44, .515, ["#A9A272", "#B3AA78", "#A09A6C"][(i + 2 * j) % 3], "straw", skip="bfklr")
            for q in (x0 + .01, x0 + 1.80):
                a.b(q, q + .07, y0 + .01, y0 + 1.86, .50, .519, "#3E4A3C", "cloth", skip="bfklr")
    for x, y in ((2.7, -1.3), (2.7, 1.7), (-2.95, .3), (-2.95, 2.4)):             # 大黑柱
        PG.bar(a, r, (x, y, .09), (x, y, 3.2), .26 if x > 0 else .17, .26 if x > 0 else .17, OLDD, "dark", up=(0, -1, 0), bevel=.02, segs=2)
    for x in (2.7, -2.95):
        log_beam(a, (x, -4.2, 2.86), (x, 4.2, 2.86), .17, .06)
    log_beam(a, (-6.7, .3, 2.74), (6.7, .3, 2.80), .15, .05)
    for i in range(16):                                                           # 座敷上头是簀子天井，一根根竹子；广间和土间敞到屋顶
        y = -3.30 + 7.5 * i / 16
        a.b(-6.7, -2.98, y, y + .40, 3.06 + .012 * (i % 2), 3.10, ["#8A7350", "#96805A", "#806A48"][i % 3], "wood", skip="tlr")
    quad(a, [(-6.76, 4.26, 3.115), (-2.94, 4.26, 3.115), (-2.94, -3.42, 3.115), (-6.76, -3.42, 3.115)], "dark", "#2B241E", occ=.9)
    z = np.array([3.04, 4.6, 6.2, 8.1])                                           # 座敷上头的隔墙，一直封到草顶
    y = np.maximum(K_.Y(z) - .64, .05)
    V = [(-2.95, -q, h) for q, h in zip(y, z)] + [(-2.95, q, h) for q, h in zip(y, z)]
    a.put(K.Piece(V, [(i, 4 + i, 5 + i, i + 1) for i in range(3)]).box_uv(r), "mud", "#A58C68", 0, k=np.tile([1, .92, .74, .6], 2), occ=.6)
    with a.at((-2.95, 0, 0), yaw=pi / 2):
        for u in np.arange(-3.6, 3.7, .9):
            W.wbar(a, u - .06, u + .06, 3.04, float(np.interp(abs(u), y[::-1], z[::-1])), .05, 0, OLDD, "ktb")
        W.wbar(a, -3.3, 3.3, 4.50, 4.64, .06, 0, OLDD, "k")
        crack(a, 1.3, 4.3, .8)
    inside_roof(a, K_, -2.95, 5.95, 3.04, 8.1)
    kabuto_end(a, K_, 1, K_.ends[1], 3.04, 8.1)
    for x in (-.4, 1.9):                                                          # 广间上空的弯梁和立柱
        log_beam(a, (x, -4.0, 3.42), (x, 4.0, 3.42), .14, .22)
        for y0 in (-1.5, 1.5):
            a.put(K.tube([(x, y0, 3.55), (x, y0, float(np.interp(y0, [0, 9], [8, 0])) - .9)], [.075, .06], 6, r, .04), "dark", OLDD[1], .05, smooth=True)
    log_beam(a, (-2.95, 0, 5.55), (5.9, 0, 5.62), .11, .10)
    back_side(a, K_, "A")
    for y in (-2.0, 1.2):
        log_beam(a, (2.7, y, 3.3), (6.0, y, 3.35), .13, .12)
    for x in (4.4,):
        log_beam(a, (x, -3.9, 3.55), (x, 3.9, 3.55), .15, .16)
    return a, K_


def fit_A(a, coll, tag):
    """大屋的碰撞、标记，按 a 当前的局部坐标。"""
    hx, hy = HALF["A"]
    s = lambda c, z, y=0.0: solid(a, coll, tag, c, z, y)
    s((0, hy, 1.6), (2 * hx + .3, .28, 3.2))
    for e in SIDES:
        s((e * hx, 0, 1.6), (.28, 2 * hy + .3, 3.2))
    s((2.90, -hy, 1.6), (.50, .24, 3.2))
    s((5.75, -hy, 1.6), (2.2, .24, 3.2))
    s((3.9, -hy, 2.75), (1.6, .24, .85))
    s((-4.92, -3.35, 1.8), (3.8, .16, 2.6))
    s((-2.52, -3.33, 1.8), (.94, .16, 2.6))
    s((1.75, -3.35, 1.8), (1.9, .16, 2.6))
    s((-1.1, -3.35, 2.75), (3.8, .16, .75))
    s((2.7, -3.83, 1.7), (.14, .96, 2.9))
    for x in AP[1:-1]:
        s((x, -hy, 1.7), (.18, .18, 3.0))
    for x, y, w in ((2.7, -1.3, .28), (2.7, 1.7, .28), (-2.95, .3, .2), (-2.95, 2.4, .2)):
        s((x, y, 1.6), (w, w, 3.0))
    mark(a, coll, "seat", (-4.6, -hy + .30, .50), 0, n=2, high=.44)
    lamps_of(a, coll, "A")


def house_B():
    """中屋：关着门的住家。格子窗里透着灯，檐下是缘侧。"""
    a = W.Asm("HOUSE_B", 1612)
    r = a.rng
    hx, hy = HALF["B"]
    K_ = roof_of("B", 17, .72)
    for k, s, e in kabuto_roof(a, K_, patch=((-2.4, -.2, 3.4, 5.4, 1), (1.4, 3.2, 4.4, 6.4, -1)), gap=.48):
        window_band(a, K_, k, s, e)
    footing(a, hx, hy)
    zt = 2.98
    P = np.linspace(-hx, hx, 7)
    with a.at((0, -hy, 0)):
        parts = []
        for i, (u0, u1) in enumerate(zip(P[:-1], P[1:])):
            u0, u1 = u0 + .08, u1 - .08
            parts.append(("mud", u0, u1, 2.30, zt))
            if i == 4:                                                            # 入口的板门
                parts += [("board", u0, u1, .12, 2.18)]
            elif i == 5:
                parts += [("board", u0, u1, .12, 1.0), ("lat", u0, u1, 1.02, 2.2)]
            else:
                parts += [("board", u0, u1, .44, .90), ("shoji", u0, u1, .88, 2.2)]
        side_wall(a, hx, zt, P, parts, ((2.28, .14), (2.76, .20)))
        x0, x1 = P[4] + .08, P[5] - .08
        for x in np.linspace(x0 + .15, x1 - .15, 4):
            W.wbar(a, x - .025, x + .025, .2, 2.1, .075, 0, OLDD, "k")
        W.wbar(a, x0, x1, 1.05, 1.13, .08, 0, OLDD, "k")
        for q in range(3):
            PG.bar(a, r, (-hx, -.16 - .24 * q, .42), (P[4] - .1, -.16 - .24 * q, .42), .23, .05, ["#857059", "#8F7A62", "#7A6650"], "wood", segs=3, bevel=.010)
        for x in np.arange(-5.0, P[4] - .1, 1.6):
            PG.bar(a, r, (x, -.70, .02), (x, -.70, .39), .10, .10, OLDW, "wood", up=(0, -1, 0), lite=True)
        PG.bar(a, r, (-hx, -.72, .36), (P[4] - .1, -.72, .36), .06, .10, OLDD, "wood", lite=True)
        a.put(SH.block(r, 1.5, .5, .24, .06, .02).move(-1.6, -1.10, .08), "step", "#8B8A7F", .02)
        a.put(SH.block(r, 1.4, .5, .16, .05, .02).move((x0 + x1) / 2, -.36, .04), "step", "#8C8A7E", .02)
    for s in SIDES:
        with a.at((s * hx, 0, 0), yaw=s * pi / 2):
            Q = np.linspace(-hy, hy, 5)
            side_wall(a, hy, zt, Q, [("board", -hy + .08, hy - .08, .12, 1.30), ("mud", -hy + .08, hy - .08, 1.30, zt), ("lat", -1.55, -.2, 1.42, 2.14), ("lat", .2, 1.55, 1.42, 2.14)], ((1.32, .12), (2.26, .13), (2.76, .20)), fine=False)
    with a.at((0, hy, 0), yaw=pi):
        side_wall(a, hx, zt, P, [("board", -hx + .08, hx - .08, .12, 1.40), ("mud", -hx + .08, hx - .08, 1.40, zt), ("lat", -4.9, -3.7, 1.52, 2.14), ("lat", -1.5, -.2, 1.52, 2.14), ("board", .2, 1.6, .12, 2.14), ("lat", 3.7, 4.9, 1.52, 2.14)], ((1.42, .12), (2.26, .13), (2.76, .20)), fine=False)
    back_side(a, K_, "B")
    return a, K_


def fit_B(a, coll, tag):
    hx, hy = HALF["B"]
    solid(a, coll, tag, (0, 0, 1.55), (2 * hx + .3, 2 * hy + .3, 3.1))
    solid(a, coll, tag, (-1.72, -hy - .42, .22), (6.96, .78, .44))
    deck(a, coll, tag, [[(-hx, -hy - .78, .45), (1.65, -hy - .78, .45)], [(-hx, -hy, .45), (1.65, -hy, .45)]])
    mark(a, coll, "seat", (-3.4, -hy - .45, .45), 0, n=2, high=.42)
    lamps_of(a, coll, "B")


def house_C():
    """小店：妻入，正面就是兜檐那一头。敞开的门脸，里头一间铺子。左头（−X）是正面。"""
    a = W.Asm("HOUSE_C", 1613)
    r = a.rng
    hx, hy = HALF["C"]
    K_ = roof_of("C", 29, .58)
    for k, s, e in kabuto_roof(a, K_, patch=((-.8, 1.0, 3.2, 5.0, -1),), gap=.48):
        window_band(a, K_, k, s, e)
    footing(a, hx, hy)
    zt = 2.96
    with a.at((-hx, 0, 0), yaw=-pi / 2):                                          # 正面：中间敞 2.5 米，两边格子窗
        Q = [-2.8, -1.3, 1.3, 2.8]
        side_wall(a, hy, zt, Q, [("board", -2.72, -1.38, .12, 1.0), ("lat", -2.72, -1.38, 1.02, 2.2), ("board", 1.38, 2.72, .12, 1.0), ("lat", 1.38, 2.72, 1.02, 2.2), ("mud", -2.72, 2.72, 2.42, zt)], ((2.36, .15), (2.76, .20)))
        a.put(SH.block(r, 2.3, .5, .14, .05, .02).move(0, -.32, .03), "step", "#8C8A7E", .02)
        PG.bar(a, r, (-1.3, 0, .13), (1.3, 0, .13), .14, .06, OLDD, "wood", lite=True)
    for s in SIDES:
        with a.at((0, s * hy, 0), yaw=0 if s < 0 else pi):
            Q = np.linspace(-hx, hx, 5)
            side_wall(a, hx, zt, Q, [("board", -hx + .08, hx - .08, .12, 1.20), ("mud", -hx + .08, hx - .08, 1.20, zt), ("shoji", -1.6, -.1, 1.32, 2.14), ("shoji", .1, 1.6, 1.32, 2.14)], ((1.22, .12), (2.26, .13), (2.76, .20)), fine=False)
    with a.at((hx, 0, 0), yaw=pi / 2):
        side_wall(a, hy, zt, [-2.8, -.9, .9, 2.8], [("board", -2.72, 2.72, .12, 1.40), ("mud", -2.72, 2.72, 1.40, zt), ("board", -.8, .8, .12, 2.14)], ((1.42, .12), (2.26, .13), (2.76, .20)), fine=False)
    # ---- 铺子里
    for x, y, yaw, w in ((0, hy - .09, 0, hx), (0, -hy + .09, pi, hx), (hx - .09, 0, -pi / 2, hy)):
        with a.at((x, y, 0), yaw=yaw):
            mud(a, -w, w, .08, 3.08, "#B8A17E", step=.9)
            for u in np.linspace(-w + .06, w - .06, 5):
                W.wbar(a, u - .06, u + .06, .1, 2.94, .05, 0, OLDD, "ktb")
            W.wbar(a, -w, w, 2.24, 2.36, .05, 0, OLDD, "klr")
            W.boards(a, r, -w + .1, w - .1, .10, .98, .015, cols=["#7A6552", "#6E5A49", "#86705B"], w=.26)
            W.wbar(a, -w, w, .96, 1.03, .05, 0, OLDD, "k")
            crack(a, r.uniform(-w + .5, w - .5), 2.1, .7)
    with a.at((-hx + .09, 0, 0), yaw=pi / 2):
        for u0, u1 in ((-2.72, -1.3), (1.3, 2.72)):
            mud(a, u0, u1, .08, 1.02, "#B8A17E")
        mud(a, -2.76, 2.76, 2.34, 3.10, "#B8A17E")
    floor(a, -hx, hx - .05, -hy + .05, hy - .05, .10, "soil", "#A08E70", occ=.5)
    for x in (-1.2, 1.2):
        log_beam(a, (x, -hy + .05, 2.76), (x, hy - .05, 2.76), .12, .08)
    log_beam(a, (-2.6, 0, 3.62), (2.3, 0, 3.66), .10, .10)
    for x in (-1.2, 1.2):
        a.put(K.tube([(x, 0, 2.86), (x, 0, 5.1)], [.07, .055], 6, r, .04), "dark", OLDD[1], .05, smooth=True)
    inside_roof(a, K_, -2.70, hx, 2.92, 6.2, hip=True)
    kabuto_end(a, K_, -1, K_.ends[0], 2.92, 6.2)
    back_side(a, K_, "C")
    return a, K_


def fit_C(a, coll, tag):
    hx, hy = HALF["C"]
    s = lambda c, z: solid(a, coll, tag, c, z)
    for e in SIDES:
        s((0, e * hy, 1.55), (2 * hx + .3, .28, 3.1))
        s((-hx, e * 2.05, 1.55), (.28, 1.5, 3.1))
    s((hx, 0, 1.55), (.28, 2 * hy + .3, 3.1))
    s((-hx, 0, 2.80), (.28, 2.7, .70))
    lamps_of(a, coll, "C")


FIT = dict(A=fit_A, B=fit_B, C=fit_C)


def houses(coll):
    """三种体量各建一次，烘一次遮蔽，再按 HOUSES 摆开；屋面的新旧换材质，网格共用。"""
    out, proto = [], {}
    tm = W.Asm("TMP", 1619)
    want = [q[1] for q in HOUSES]
    for k, fn in (("A", house_A), ("B", house_B), ("C", house_C)):
        if k not in want or (PART and "houses" not in PART and "house" + k not in PART):
            continue
        a, K_ = fn()
        ob = a.close(coll, occ=1.0)
        me = {0: ob.data}
        base = T.M.list[T.M.idx["kaya"]]
        for v, nm in ((1, "kayab"), (2, "kayac")):
            m = ob.data.copy()
            m.name = ob.data.name + nm
            for i, q in enumerate(m.materials):
                if q == base:
                    m.materials[i] = T.M.list[T.M.idx[nm]]
            me[v] = m
        first = True
        for name, kk, x, y, z, yaw, old in HOUSES:
            if kk != k:
                continue
            o = ob if first else bpy.data.objects.new("HOUSE_x", me[old])
            if first:
                o.data = me[old]
            else:
                coll.objects.link(o)
            first = False
            o.name = "HOUSE_" + name
            o.location, o.rotation_euler = (x, y, z), (0, 0, yaw)
            o["walk"], o["roof"], o["low"] = round(z + .56, 2), round(z + SPEC[k]["ze"] - .05, 2), round(z + 1.9, 2)
            with tm.at((x, y, z), yaw=yaw):
                FIT[k](tm, coll, name)
            out.append(o)
    bpy.context.view_layer.update()
    return out


# ============================================================================ 灯
# 每种房型自带的灯：（位置，照多远，在屋里吗）。真灯给 MARK_lantern，页面同一刻只亮离人最近的六盏；GLOW 是窗户漏出来的光，只烘进顶点（见 nightfall）
LAMPS = dict(A=[((4.5, -.7, 2.42), 5.4, 1), ((1.15, 1.55, 2.42), 5.4, 1), ((-4.85, .4, 2.30), 4.8, 1), ((-6.02, -4.86, 1.98), 5.2, 0), ((4.92, -4.80, 1.98), 5.2, 0), ((-3.9, 4.62, 2.12), 4.2, 0)],
             B=[((3.42, -4.02, 1.94), 5.0, 0), ((-5.0, -4.02, 1.94), 5.0, 0), ((-.9, 3.80, 2.06), 4.2, 0)],
             C=[((.1, 0, 2.36), 5.6, 1), ((-4.02, -2.05, 1.86), 4.8, 0), ((-4.02, 2.05, 1.86), 4.8, 0), ((3.72, 0, 2.20), 4.0, 0)])
GLOW = dict(A=[((-5.85, -3.7, 1.6), 3.4, .72), ((-3.95, -3.7, 1.6), 3.4, .72), ((1.75, -3.7, 1.6), 3.4, .72), ((5.75, -4.6, 1.7), 3.0, .60), ((6.75, 0, 5.05), 2.9, .66), ((-6.75, 0, 5.05), 2.9, .66)],
            B=[((-4.33, -3.8, 1.55), 3.2, .72), ((-2.6, -3.8, 1.55), 3.2, .72), ((-.87, -3.8, 1.55), 3.2, .72), ((4.33, -3.8, 1.6), 2.6, .50), ((5.15, 0, 4.55), 2.7, .62), ((-5.15, 0, 4.55), 2.7, .62)],
            C=[((-.85, -3.1, 1.75), 2.9, .62), ((.85, -3.1, 1.75), 2.9, .62), ((-.85, 3.1, 1.75), 2.9, .62), ((.85, 3.1, 1.75), 2.9, .62), ((-3.35, 0, 4.3), 2.5, .60)])


def lamps_of(a, coll, k):
    for p, reach, inner in LAMPS[k]:
        mark(a, coll, "lantern", p, 0, reach=reach, **({"always": 1} if inner else {}))


def chochin(a, x, y, z, r_=.13, h=.34, word=None, drop=.18, col="#F3E6C8"):
    """檐下的纸灯笼，一圈圈竹骨。"""
    n = 9
    q = [r_ * (.55 + .45 * math.sin(pi * min(1, max(0, .08 + .84 * t))) ** .55) * (1 + .035 * (i % 2)) for i, t in enumerate(np.linspace(0, 1, n))]
    a.put(K.lathe([(v, (t - .5) * h) for v, t in zip(q, np.linspace(0, 1, n))], 10).move(x, y, z), "lamp", col, .01, smooth=True, k=np.repeat(1 - .10 * (np.arange(n) % 2), 10))
    for s in SIDES:
        a.put(K.lathe([(.003, -.016), (r_ * .62, -.016), (r_ * .62, .016), (.003, .016)], 9).move(x, y, z + s * h / 2), "iron", "#2F2A27", 0)
    a.put(K.tube([(x, y, z + h / 2), (x, y, z + h / 2 + drop)], .006, 3, caps=False), "iron", "#3A3632", 0)
    if word:
        with a.at((x, y, z)):
            words(a, word, (0, 0), h * .30, "#A5382B", y=-r_ - .012, vert=True)


def pendant(a, x, y, z, top, kind="shade"):
    """梁上垂下来的老电灯：搪瓷罩和灯泡，或者四方纸罩。"""
    a.put(K.tube([(x, y, top), (x, y, z + .14)], .007, 3, caps=False), "iron", "#2E2A27", 0)
    if kind == "shade":
        a.put(K.lathe([(.022, .16), (.03, .13), (.10, .10), (.185, .03), (.19, .022), (.10, .085), (.02, .11)], 12).move(x, y, z), "glaze", "#C9D2C6", 0, smooth=True, k=np.repeat([.8, .8, .9, 1, 1.1, 1.25, 1.3], 12), occ=.2)
        a.put(K.lathe([(.004, -.055), (.032, -.03), (.036, .005), (.016, .055), (.016, .08)], 8).move(x, y, z), "lamp", "#FFF0CC", 0, smooth=True)
    else:
        w, h = .23, .16
        a.b(x - w, x + w, y - w, y + w, z - h, z + h, "#F6EAD0", "lamp", skip="")
        for u in SIDES:
            for v in SIDES:
                a.b(x + u * w - .012, x + u * w + .012, y + v * w - .012, y + v * w + .012, z - h - .02, z + h + .02, OLDD[1], "wood", skip="tb")
        for e in (-h, h):
            for u in SIDES:
                a.b(x - w - .01, x + w + .01, y + u * w - .012, y + u * w + .012, z + e - .012, z + e + .012, OLDD[1], "wood")
                a.b(x + u * w - .012, x + u * w + .012, y - w - .01, y + w + .01, z + e - .012, z + e + .012, OLDD[1], "wood")


def house_lamps(a, k):
    """把 LAMPS 里的灯具画出来：屋里的吊灯、檐下的灯笼、后门上的小壁灯。"""
    for i, ((x, y, z), _, inner) in enumerate(LAMPS[k]):
        if inner:
            pendant(a, x, y, z, 3.0 if x < -3 else 3.45 if k == "A" else 3.62, "paper" if x < -3 else "shade")
        elif (k == "A" and y > 0) or (k == "B" and y > 0) or (k == "C" and x > 0):
            with a.at((x, y, z), yaw=pi / 2 if k == "C" else pi):
                a.b(-.10, .10, -.10, .08, -.13, .11, "#F6EAD0", "lamp", skip="k")
                for u in SIDES:
                    a.b(u * .10 - .012, u * .10 + .012, -.115, -.09, -.15, .13, OLDD[1], "wood")
                a.b(-.15, .15, -.17, .12, .11, .135, OLDD[2], "wood")
        else:
            chochin(a, x, y, z, word=None, drop=.24)


# ============================================================================ 重复的小件：网页按 BED_ 里的位置表成批摆（sights.js 的 clumps），只占一份网格
class Kit:
    """protos 名字 → 建一件的函数；put 记一处。收尾时每种落成 CLUMP_sato_<号>，位置表写在 BED_sato 的 at 里。"""

    def __init__(self):
        self.fn, self.at, self.ob = {}, [], {}

    def __call__(self, fn):
        self.fn[fn.__name__] = (len(self.fn), fn)
        return fn

    def put(self, name, x, y, z=None, yaw=0.0, s=1.0):
        self.at.append((float(x), float(y), gz(x, y) if z is None else float(z), float(yaw), float(s), self.fn[name][0]))

    def close(self, coll, host):
        used = {q[5] for q in self.at}
        for name, (k, fn) in self.fn.items():
            if k not in used:
                continue
            a = W.Asm("CLUMP_sato_%d" % k, 1700 + k)
            fn(a)
            self.ob[k] = a.close(coll, occ=.35)
            print("      %-10s ×%d" % (name, sum(q[5] == k for q in self.at)), flush=True)
        host["at"] = json.dumps([[round(q, 3) for q in e[:5]] + [e[5]] for e in self.at], separators=(",", ":"))

    def preview(self, coll):
        """检查图里替网页把它们摆出来。"""
        c = bpy.context.scene.collection
        for k, ob in self.ob.items():
            ob.hide_render = True
        for x, y, z, yaw, s, k in self.at:
            if k in self.ob:
                o = bpy.data.objects.new("STAGE_clump", self.ob[k].data)
                o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, yaw), (s, s, s)
                c.objects.link(o)


KIT = Kit()


@KIT
def andon(a):
    """路边的木框行灯。"""
    r = a.rng
    PG.bar(a, r, (0, 0, -.3), (0, 0, .62), .10, .10, OLDW, "wood", up=(0, -1, 0), bevel=.012)
    a.b(-.13, .13, -.13, .13, .62, .66, OLDD[0], "wood")
    a.b(-.105, .105, -.105, .105, .66, 1.00, "#F4E7C6", "lamp", skip="tb")
    for x in SIDES:
        for y in SIDES:
            a.b(x * .115 - .015, x * .115 + .015, y * .115 - .015, y * .115 + .015, .66, 1.02, OLDD[1], "wood", skip="tb")
    a.put(K.Piece([(-.19, -.19, 1.0), (.19, -.19, 1.0), (.19, .19, 1.0), (-.19, .19, 1.0), (0, 0, 1.15)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]).box_uv(r), "wood", OLDD[2], .02)


@KIT
def shrub(a):
    W.shrub(a, 0, 0, -.05, .62, .54, .62, n=170)


@KIT
def azalea(a):
    W.shrub(a, 0, 0, -.05, .66, .56, .60, n=150, flower=("#D9718C", "#E58FA5", "#C9587A"))


@KIT
def susuki(a):
    """芒草：一大丛长叶弯下来，顶上银白的穗。"""
    r = a.rng
    W.reeds(a, 0, 0, -.04, 34, 1.30, .22, ("#8C9A4E", "#A3A95A", "#7B8C46", "#BDB46C"), w=.022)
    n = 10
    t = r.uniform(0, TAU, n)
    d = np.column_stack([np.cos(t) * .26, np.sin(t) * .26, np.ones(n)])
    B = np.column_stack([np.cos(t) * .10, np.sin(t) * .10, np.zeros(n)])
    H = r.uniform(1.25, 1.75, n)
    for i in range(n):
        top = B[i] + d[i] * H[i]
        a.put(K.tube([B[i], B[i] + d[i] * H[i] * .6 + (0, 0, .03), top], [.005, .004, .0025], 3, caps=False), "plant", "#A79C5E", .05, smooth=True, sway=np.repeat([0, .05, .12], 3))
        m = 18                                                                    # 一穗二十几根细丝，根在上段的秆子上，朝一边垂
        k = np.linspace(0, 1, m)
        e = top - unit(d[i]) * (.30 * (1 - k))[:, None]
        side = A3(cos(t[i] + .5), sin(t[i] + .5), 0)
        q = unit(d[i]) * .9 + side * (.35 + .5 * (1 - k))[:, None] + r.normal(0, .20, (m, 3)) - UP * (.25 * (1 - k))[:, None]
        L = r.uniform(.15, .25, m) * (1 - .35 * k)
        q = unit(q)
        o = unit(np.cross(q, r.normal(0, 1, (m, 3)))) * .0080
        mid = e + q * (L * .55)[:, None]
        tip = e + q * L[:, None] - UP * (L * .30)[:, None]
        V = np.stack([e - o * .6, e + o * .6, mid + o, mid - o, tip], 1).reshape(-1, 3)
        F = [f for c in range(m) for f in ((5 * c, 5 * c + 1, 5 * c + 2, 5 * c + 3), (5 * c + 3, 5 * c + 2, 5 * c + 4))]
        c = np.repeat(BA.shades_of(r, ("#D9CDAE", "#CBBB98", "#E3DAC0", "#BFAE8C"), m, .05), 5, 0) * np.tile([.78, .78, .98, .98, 1.10], m)[:, None]
        a.paint(K.Piece(V, F, None, np.zeros((7 * m, 2))), c, "plant", nrm=np.tile(unit(UP + side * .4), (5 * m, 1)), sway=np.tile([.11, .11, .13, .13, .16], m), occ=.3)


@KIT
def iris(a):
    W.reeds(a, 0, 0, -.04, 22, .72, .20, ("#6C9443", "#7FA64A", "#5C8238"), w=.034, flower="#6C5FB0")


@KIT
def tuft(a):
    W.reeds(a, 0, 0, -.03, 16, .34, .20, ("#6E9A3E", "#86AE4B", "#9DB65A", "#5D8436"), w=.028)


@KIT
def fern(a):
    BA.ferns(a, [(0, 0, 0, 1.0)], .46)


@KIT
def cosmos(a):
    """一小片秋樱：细茎，粉白的花。"""
    r = a.rng
    W.reeds(a, 0, 0, -.03, 16, .55, .42, ("#6E9A4A", "#82AC58", "#5C8640"), w=.012)
    n = 8
    q, t = .46 * np.sqrt(r.random(n)), r.uniform(0, TAU, n)
    for i in range(n):
        p, h = A3(q[i] * cos(t[i]), q[i] * sin(t[i]), 0), r.uniform(.50, .80)
        a.put(K.tube([p, p + (0, 0, h)], .004, 3, caps=False), "plant", "#6E9A4A", .05, smooth=True, sway=np.repeat([0, .06], 3))
        th = np.arange(6) * TAU / 6 + r.uniform(0, 1)
        D = np.column_stack([np.cos(th), np.sin(th), np.full(6, .28)])
        BA.leaves(a, np.tile(p + (0, 0, h), (6, 1)), D, .052, .034, np.tile(K.srgb(["#E79AB4", "#F4EDEA", "#D36A93"][i % 3]), (6, 1)), nrm=np.tile(UP, (6, 1)), sway=.06, fold=.1)


@KIT
def hakusai(a):
    """菜畦上的一棵白菜。"""
    r = a.rng
    BA.puff(a, (0, 0, .10), (.11, .11, .15), "#D3DE9A", 7, 3, .06)
    for n, L, z, c in ((6, .24, .05, ("#A9C96A", "#9BC05E")), (7, .30, .03, ("#6FA045", "#5F923C"))):
        t = np.arange(n) * TAU / n + r.uniform(0, 1)
        BA.leaves(a, np.column_stack([.05 * np.cos(t), .05 * np.sin(t), np.full(n, z)]), np.column_stack([np.cos(t), np.sin(t), np.full(n, .75 if L < .27 else .35)]), L, L * .72, BA.shades_of(r, c, n), nrm=np.column_stack([np.cos(t) * .4, np.sin(t) * .4, np.ones(n)]), sway=.01, fold=.12)


@KIT
def negi(a):
    W.reeds(a, 0, 0, -.02, 14, .52, .16, ("#6FA06A", "#86B27C", "#5C8C58"), w=.020)


@KIT
def kaki(a):
    """檐下的干柿子：一根竹竿，五串。"""
    r = a.rng
    a.put(K.tube([(-.62, 0, 0), (.62, 0, 0)], .018, 5), "wood", "#A08B5C", 0, smooth=True)
    for x in np.linspace(-.50, .50, 5):
        a.put(K.tube([(x, 0, .02), (x, 0, -.92)], .005, 3, caps=False), "straw", "#BBA573", 0)
        for j in range(6):
            q = r.uniform(.036, .044)
            a.put(K.lathe([(.004, -q), (q, -.05 * q), (q * .55, q * .75), (.004, q * .9)], 5).move(x + r.normal(0, .008), r.normal(0, .008), -.10 - .145 * j), "glaze", ["#D8702C", "#E08238", "#C9602A"][int(r.integers(3))], .05, smooth=True, occ=.3)


@KIT
def kibi(a):
    """玉米：剥开叶子扎成一挂。"""
    r = a.rng
    a.put(K.tube([(-.50, 0, 0), (.50, 0, 0)], .018, 5), "wood", "#A08B5C", 0, smooth=True)
    for x in np.linspace(-.42, .42, 7):
        for k in SIDES:
            z = -.05 + r.uniform(-.03, .03)
            p = K.lathe([(.006, -.27), (.031, -.19), (.032, -.05), (.006, 0)], 5).turn(0, .12 * k, 0).move(x, k * .022, z)
            a.put(p, "glaze", ["#DDAA3E", "#E6BC55", "#C98F34"][int(r.integers(3))], .05, smooth=True, occ=.3)
        BA.leaves(a, np.tile(A3(x, 0, -.02), (4, 1)), np.column_stack([r.normal(0, .5, 4), r.normal(0, .5, 4), np.full(4, .8)]), .16, .05, BA.shades_of(r, ("#D6C79A", "#C4B484"), 4), nrm=np.tile(A3(0, -1, .3), (4, 1)))


@KIT
def maki(a):
    """柴垛：劈开的木头码在两根桩子中间，上面压块树皮。"""
    r = a.rng
    for i in range(5):
        for j in range(8):
            x, z = -.72 + .205 * j + r.uniform(-.02, .02), .12 + .185 * i
            q = r.uniform(.082, .102)
            p = K.tube([(x, -.24 + r.uniform(-.03, .03), z), (x, .24 + r.uniform(-.03, .03), z)], q, 5, up=(sin(i * 3 + j), 0, cos(i * 3 + j)))
            a.put(p, "wood", ["#A98A66", "#8E7052", "#B99A74", "#7A6250"][int(r.integers(4))], .08)
    for x in (-.90, .90):
        PG.bar(a, r, (x, 0, -.3), (x, 0, 1.15), .08, .08, OLDW, "wood", up=(0, -1, 0), lite=True)
    a.b(-.95, .95, -.34, .34, 1.06, 1.10, "#6E5F4C", "bark")


@KIT
def warabo(a):
    """藁ぼっち：割下来的稻草捆站着晒。"""
    r = a.rng
    a.put(K.lathe([(.40, 0), (.30, .40), (.13, .86), (.10, .92), (.17, 1.10), (.06, 1.16), (.004, 1.12)], 11, r, .06), "straw", "#C6AE74", .02, smooth=True, k=np.repeat([.62, .9, 1.0, .72, 1.05, 1.1, 1.0], 11))
    n = 34
    t = r.uniform(0, TAU, n)
    P = np.column_stack([.28 * np.cos(t), .28 * np.sin(t), np.full(n, .46)])
    for q in range(4):
        m = np.floor(t / (pi / 2)) == q
        if m.any():
            c = A3(cos(q * pi / 2 + pi / 4), sin(q * pi / 2 + pi / 4), .3)
            W.stalks(a, P[m], np.column_stack([np.cos(t[m]) * .28, np.sin(t[m]) * .28, np.full(int(m.sum()), -1.0)]), r.uniform(.40, .56, int(m.sum())), .03, BA.shades_of(r, ("#D3BD84", "#B89E66"), int(m.sum())), unit(c))
    a.put(K.lathe([(.125, .87), (.145, .90), (.125, .94)], 9), "straw", "#8F7A50", 0, smooth=True)


@KIT
def ishi(a):
    """路边半埋的石头两三块，脚下一圈草。"""
    r = a.rng
    for x, y, s in ((0, 0, .52), (.44, .16, .32), (-.30, .28, .24)):
        W.stone_at(a, x, y, -.12, s, moss=.55, near=9)
    W.reeds(a, .20, -.24, -.03, 9, .26, .14, ("#6E9A3E", "#86AE4B"), w=.020)


@KIT
def dai(a):
    """半圆木长凳。"""
    W.bench(a, bpy.data.collections.get("TMP_bench") or bpy.data.collections.new("TMP_bench"), 0, 0, 0, 0, 1.7, sit=False)


@KIT
def taru(a):
    """木桶。"""
    a.put(K.lathe([(.22, 0), (.27, .22), (.26, .50), (.235, .52), (.225, .47), (.01, .47)], 12, a.rng, .01), "wood", "#8E7456", .03, smooth=True)
    for z in (.12, .38):
        a.put(K.lathe([(.262, z - .02), (.276, z), (.262, z + .02)], 12), "wood", "#C2AA72", 0, smooth=True)


@KIT
def kago(a):
    """竹篓，里头是柿子和南瓜。"""
    r = a.rng
    a.put(K.lathe([(.17, 0), (.23, .20), (.25, .24), (.235, .25), (.19, .16), (.01, .15)], 11, r, .01), "straw", "#B8996A", .03, smooth=True)
    for i in range(9):
        t, q = i * 2.4, .055 * math.sqrt(i)
        a.put(K.lathe([(.004, -.04), (.050, -.02), (.055, .015), (.03, .045), (.004, .04)], 7).move(q * cos(t), q * sin(t), .22 + .03 * (i % 2)), "glaze", ["#D8702C", "#E08A3C", "#C9A03C"][i % 3], .05, smooth=True, occ=.3)


@KIT
def kabocha(a):
    """南瓜。"""
    n = 14
    p = K.lathe([(.02, .0), (.14, .015), (.19, .09), (.15, .17), (.04, .175), (.01, .15)], n)
    t = np.tile(np.arange(n) % 2, 6)
    p.V[:, :2] *= (1 - .10 * t)[:, None]
    a.put(p, "glaze", "#C9762E", .05, smooth=True, k=1 - .22 * t)
    a.put(K.tube([(0, 0, .15), (.02, 0, .22)], [.022, .016], 5), "bark", "#6E7040", 0)


@KIT
def jizo(a):
    """路边的小地藏，戴着红围兜。"""
    r = a.rng
    a.put(W.stub(r, .42, .36, .22, .03, .006).move(0, 0, .02), "rock", "#8F8E84", .02)
    a.put(K.lathe([(.13, .13), (.15, .20), (.125, .42), (.09, .50), (.06, .53)], 10, r, .02), "rock", "#A3A197", .02, smooth=True)
    a.put(K.lathe([(.05, .50), (.092, .56), (.098, .63), (.07, .70), (.004, .725)], 10, r, .01), "rock", "#A9A79C", .02, smooth=True)
    p = K.lathe([(.075, .52), (.135, .47), (.158, .33)], 12)
    a.put(p, "cloth", "#B5382E", .02, smooth=True)


@KIT
def saku(a):
    """竹篱一段，一米八。"""
    r = a.rng
    for x in (-.88, .88):
        a.put(K.tube([(x, 0, -.3), (x, 0, .72)], .042, 6, r, .02), "bark", OLDW[0], .04, smooth=True)
    for z in (.18, .54):
        a.put(K.tube([(-.92, -.03, z), (.92, -.03, z)], .020, 5), "wood", "#A3905F", .04, smooth=True)
    for x in np.linspace(-.78, .78, 9):
        a.put(K.tube([(x, .005, -.05), (x + r.normal(0, .01), .005, .66 + r.uniform(-.03, .03))], .016, 5), "wood", ["#A9955F", "#968354", "#B7A36C"][int(r.integers(3))], .05, smooth=True)


@KIT
def ajisai(a):
    """紫阳花：圆花球压在大叶子上。"""
    r = a.rng
    W.shrub(a, 0, 0, -.05, .56, .50, .58, ("#5E8C42", "#74A04C", "#4C7838"), n=48)
    for i in range(9):
        t, q = i * 2.4, .16 * math.sqrt(i)
        c = A3(q * cos(t), q * sin(t), .60 - .9 * q * q)
        BA.puff(a, c, (.105, .105, .085), ["#7E8FCB", "#A48CC8", "#8FB0D8"][i % 3], 7, 2, .12, k0=.7)


@KIT
def kakinoki(a):
    """柿子树：叶子落得差不多了，枝头挂满柿子。"""
    r = np.random.default_rng(3)
    b, k = A3(0, 0, 0), 1.0
    Q = BA.branch(a, [b - UP * .2, b + A3(.06, .04, .9) * k, b + A3(-.05, .02, 1.7) * k], .17 * k, .12 * k, "#7D6D60", 7, .4, .04)
    tips = []
    for i in range(7):
        t = i * TAU / 7 + r.normal(0, .25)
        e = A3(cos(t), sin(t), 0) * r.uniform(1.2, 1.9) * k
        p = BA.branch(a, [Q[-1 - (i % 2)], Q[-1] + e * .35 + UP * .55 * k, Q[-1] + e * .8 + UP * r.uniform(.9, 1.4) * k, Q[-1] + e * 1.05 + UP * r.uniform(1.4, 2.4) * k], .075 * k, .016, "#7D6D60", 5, .42, .05)
        for j in range(3, len(p), 2):
            t2 = t + r.normal(0, 1.0)
            c = p[j] + A3(cos(t2), sin(t2), r.uniform(.1, .6)) * r.uniform(.40, .75) * k
            a.paint(K.tube([p[j], (p[j] + c) / 2 + UP * .05, c], [.013, .010, .004], 3, caps=False), np.tile(K.srgb("#7D6D60"), (9, 1)), "bark", smooth=True)
            tips += [c, (p[j] + c) / 2]
        tips.append(p[-1])
    tips = np.array(tips)
    n = 130
    P = tips[r.integers(0, len(tips), n)] + r.normal(0, .14, (n, 3))
    BA.leaves(a, P, np.column_stack([r.normal(0, 1, (n, 2)), r.normal(-.35, .4, n)]), r.uniform(.12, .19, n), .085, BA.shades_of(r, ("#C9813A", "#D89A45", "#B5653A", "#9FA04C", "#7E9A44"), n, .08), nrm=unit(np.column_stack([(P - b)[:, :2], np.full(n, 1.2)])), sway=.03, fold=.25)
    for p in tips[r.permutation(len(tips))[:34]]:
        q = r.uniform(.050, .066)
        c = p - UP * r.uniform(.06, .11)
        a.put(K.lathe([(.004, -q * .8), (q * .85, -q * .45), (q, .1 * q), (q * .6, q * .7), (.004, q * .8)], 6).move(*c), "glaze", ["#E07A2C", "#EA8F38", "#D86A28"][int(r.integers(3))], .04, smooth=True, occ=.2)


@KIT
def momiji(a):
    """红叶枫。"""
    BA.maple(a, (0, 0, 0), 3.2, 330, seed=3)


@KIT
def koro(a):
    """小香炉：三足、圆腹、镂空的盖。"""
    for i in range(3):
        t = i * TAU / 3
        a.put(K.tube([(.045 * cos(t), .045 * sin(t), 0), (.055 * cos(t), .055 * sin(t), .035)], .011, 4), "glaze", "#4E8078", 0)
    a.put(K.lathe([(.03, .03), (.078, .06), (.082, .10), (.060, .125), (.066, .135), (.045, .165), (.016, .175), (.018, .19), (.004, .20)], 9), "glaze", "#5E9088", .02, smooth=True, occ=.4)


@KIT
def tsubo(a):
    """壶。"""
    a.put(K.lathe([(.05, 0), (.095, .08), (.10, .14), (.055, .21), (.045, .235), (.060, .25), (.045, .245), (.004, .20)], 9), "glaze", "#B0693E", .02, smooth=True, k=np.repeat([.7, .85, 1.0, 1.1, 1.0, 1.1, .7, .4], 9), occ=.4)


@KIT
def sara(a):
    """立着的盘子和两只碗。"""
    a.put(K.lathe([(.004, 0), (.10, .006), (.135, .025), (.14, .03), (.10, .016), (.004, .010)], 11).turn(pi / 2 - .25, 0, 0).move(0, .05, .135), "glaze", "#D8CCAE", .02, smooth=True, k=np.repeat([.7, .8, .9, 1.0, .82, .95], 11), occ=.3)
    for x, z, c in ((-.13, 0, "#3E5674"), (-.13, .045, "#4A6484")):
        a.put(K.lathe([(.03, 0), (.055, .03), (.062, .055), (.052, .05), (.004, .02)], 9).move(x, -.02, z), "glaze", c, .02, smooth=True, occ=.3)


# ---------------------------------------------------------------------------- 屋里反复摆的小件
def _basket(a, r_, h, col="#B8996A", n=12):
    a.put(K.lathe([(r_ * .72, 0), (r_ * .92, h * .5), (r_, h), (r_ * .95, h * 1.03), (r_ * .84, h * .55), (.01, h * .45)], n, a.rng, .01), "straw", col, .03, smooth=True, k=np.repeat([.75, .95, 1.05, 1.1, .6, .5], n))


def _mayu(a, P, col=("#F4EFDF", "#EDE5CE", "#F7F3E8")):
    """一堆茧：两头圆的小橄榄。"""
    r = a.rng
    for p in P:
        q = r.uniform(.013, .017)
        a.put(K.lathe([(.002, -q * 1.45), (q * 1.08, 0), (.002, q * 1.45)], 5).turn(*r.uniform(0, 3, 3)).move(*p), "glaze", col[int(r.integers(3))], .02, smooth=True, occ=.2)


def _leaf_heap(a, n, rad, z, pal, L=(.09, .15), up=.5):
    r = a.rng
    t, q = r.uniform(0, TAU, n), np.sqrt(r.random(n)) * rad
    P = np.column_stack([q * np.cos(t), q * np.sin(t), z + (1 - (q / rad) ** 2) * rad * .45 + r.uniform(-.01, .02, n)])
    BA.leaves(a, P, np.column_stack([r.normal(0, 1, (n, 2)), r.uniform(-.1, up, n)]), r.uniform(*L, n), L[1] * .62, BA.shades_of(r, pal, n, .09), nrm=np.tile(UP, (n, 1)), sway=0, fold=.15)


@KIT
def sanpaku(a):
    """蚕匾：浅竹匾，铺着桑叶，白胖的蚕趴在上面。"""
    r = a.rng
    a.b(-.40, .40, -.33, .33, 0, .012, "#C2A66E", "straw", skip="b")
    for y in (-.33, .33):
        a.b(-.42, .42, y - .012, y + .012, 0, .055, "#A88C58", "straw", skip="b")
    for x in (-.41, .41):
        a.b(x - .012, x + .012, -.33, .33, 0, .055, "#A88C58", "straw", skip="b")
    n = 20
    P = np.column_stack([r.uniform(-.34, .34, n), r.uniform(-.27, .27, n), r.uniform(.016, .035, n)])
    BA.leaves(a, P, np.column_stack([r.normal(0, 1, (n, 2)), r.uniform(0, .12, n)]), r.uniform(.13, .19, n), .12, BA.shades_of(r, ("#6E9448", "#7FA654", "#5C823C"), n), nrm=np.tile(UP, (n, 1)), sway=0, fold=.04)
    for _ in range(9):
        x, y, t = r.uniform(-.32, .32), r.uniform(-.25, .25), r.uniform(0, TAU)
        d = np.array([cos(t), sin(t), 0]) * .026
        c = A3(x, y, .052)
        a.put(K.tube([c - d * 1.3, c - d * .4 + UP * .006, c + d * .5 + A3(-d[1], d[0], 0) * .3, c + d * 1.4], [.006, .010, .010, .006], 4), "glaze", ["#EFEBDC", "#E6E0CC"][int(r.integers(2))], .02, smooth=True, occ=.2)


@KIT
def mayuzara(a):
    """一匾摘下来的茧。"""
    r = a.rng
    a.b(-.28, .28, -.33, .33, 0, .012, "#C2A66E", "straw", skip="b")
    for y in (-.33, .33):
        a.b(-.42, .42, y - .012, y + .012, 0, .055, "#A88C58", "straw", skip="b")
    for x in (-.41, .41):
        a.b(x - .012, x + .012, -.33, .33, 0, .055, "#A88C58", "straw", skip="b")
    _mayu(a, np.column_stack([r.uniform(-.35, .35, 28), r.uniform(-.28, .28, 28), r.uniform(.024, .045, 28)]))


@KIT
def mabushi(a):
    """回転蔟：吊着的木框里插着几张格子板，蚕在格子里结茧。原点在吊绳顶上。"""
    r = a.rng
    for x in (-.40, .40):
        a.put(K.tube([(x, 0, 0), (x, 0, -.16)], .006, 3, caps=False), "straw", "#B49B66", 0)
    for y in (-.20, .20):
        for z in (-.16, -.72):
            a.b(-.50, .50, y - .012, y + .012, z - .02, z + .01, OLDW[0], "wood")
        for x in (-.49, .49):
            a.b(x - .014, x + .014, y - .012, y + .012, -.72, -.15, OLDW[1], "wood", skip="tb")
    for q, y in enumerate((-.15, -.05, .05, .15)):
        for s in SIDES:
            quad(a, [(-.46 * s, y - s * .012, -.70), (.46 * s, y - s * .012, -.70), (.46 * s, y - s * .012, -.18), (-.46 * s, y - s * .012, -.18)], "paper", "#C9AE80", 0, occ=.3)
        if q in (0, 3):
            s = -1 if q == 0 else 1
            for x in np.linspace(-.46, .46, 11):
                a.b(x - .004, x + .004, y - .022, y + .022, -.70, -.18, "#B89A6A", "paper", skip="tb")
            for z in np.linspace(-.70, -.18, 8):
                a.b(-.46, .46, y - .020, y + .020, z - .004, z + .004, "#B89A6A", "paper", skip="lr")
            P = [(-.414 + .092 * i, y + s * .018, -.663 + .0743 * j) for i in range(10) for j in range(7) if r.random() < .62]
            _mayu(a, P)


@KIT
def kuwakago(a):
    """竹筐，冒尖的一筐桑叶。"""
    _basket(a, .24, .30)
    _leaf_heap(a, 58, .25, .26, ("#5C823C", "#6E9448", "#7FA654", "#4E7336"), (.12, .19))


@KIT
def mayukago(a):
    _basket(a, .23, .22, "#C2A66E")
    r = a.rng
    n = 62
    t, q = np.arange(n) * 2.4, .026 * np.sqrt(np.arange(n))
    _mayu(a, np.column_stack([q * np.cos(t), q * np.sin(t), .20 + .055 * (1 - (q / .21) ** 2) + r.uniform(0, .010, n)]))


@KIT
def kase(a):
    """一绞生丝，挂在竿上，底下拧了个结。原点在竿上。"""
    t = np.linspace(-.15, 1.15, 9) * pi
    P = [(.045 * cos(q) * (1 if 0 < q < pi else 1.0), 0, (.02 if 0 < q < pi else 0) + .04 * sin(q)) for q in t]
    L = [(-.045, 0, -.34)] + [(-.05, 0, -.12)] + [(x, y, z) for x, y, z in P[::-1]] + [(.05, 0, -.12), (.045, 0, -.34)]
    a.put(K.tube(L, .026, 5), "cloth", "#F1E8CE", .02, smooth=True, occ=.3)
    a.put(K.lathe([(.05, -.50), (.075, -.42), (.06, -.34), (.05, -.31)], 7).move(0, 0, 0), "cloth", "#E9DDBC", .02, smooth=True, occ=.3)
    a.put(K.lathe([(.056, -.33), (.062, -.315), (.056, -.30)], 7), "cloth", "#B23F2D", 0, smooth=True)


@KIT
def tamanegi(a):
    """编成一挂的洋葱和蒜。原点在梁上。"""
    r = a.rng
    a.put(K.tube([(0, 0, .02), (0, 0, -.62)], .016, 4), "straw", "#BBA573", 0, smooth=True)
    for i in range(11):
        t, z = i * 2.2, -.12 - .048 * i
        q = r.uniform(.036, .046)
        a.put(K.lathe([(.004, -q), (q * .9, -q * .45), (q, .1 * q), (q * .45, q * .85), (.006, q * 1.5)], 6).move(.045 * cos(t), .045 * sin(t), z), "glaze", ["#C98A4A", "#D9C9A4", "#B5743C"][i % 3], .05, smooth=True, occ=.3)


@KIT
def daikon(a):
    """晾着的萝卜，一竿五根，带着缨子。原点在竿上。"""
    r = a.rng
    a.put(K.tube([(-.36, 0, 0), (.36, 0, 0)], .016, 5), "wood", "#A08B5C", 0, smooth=True)
    for x in np.linspace(-.28, .28, 5):
        x += r.normal(0, .01)
        a.put(K.tube([(x, 0, .01), (x, 0, -.10)], .005, 3, caps=False), "straw", "#BBA573", 0)
        a.put(K.lathe([(.004, -.46), (.016, -.38), (.032, -.22), (.034, -.13), (.018, -.10)], 6).turn(r.normal(0, .05), r.normal(0, .05), 0).move(x, 0, 0), "glaze", "#E9E2CE", .03, smooth=True, k=np.repeat([.8, .9, 1.0, 1.0, .9], 6), occ=.3)
        BA.leaves(a, np.tile(A3(x, 0, -.10), (4, 1)), np.column_stack([r.normal(0, .5, (4, 2)), np.full(4, .7)]), .14, .035, BA.shades_of(r, ("#8E9A55", "#A3A35E"), 4), sway=0)


@KIT
def yakuso(a):
    """倒挂着风干的草药，三把。原点在梁上。"""
    r = a.rng
    for x, pal in ((-.22, ("#8E9A6A", "#7F8A58")), (0, ("#9A8AA6", "#8E9A6A")), (.22, ("#B09A5E", "#8E8A50"))):
        a.put(K.tube([(x, 0, .02), (x, 0, -.14)], [.006, .014], 4, caps=False), "straw", "#BBA573", 0)
        n = 24
        t = r.uniform(0, TAU, n)
        P = np.column_stack([np.full(n, x) + .02 * np.cos(t), .02 * np.sin(t), r.uniform(-.24, -.12, n)])
        BA.leaves(a, P, np.column_stack([np.cos(t) * .34, np.sin(t) * .34, np.full(n, -1.0)]), r.uniform(.14, .26, n), .030, BA.shades_of(r, pal, n), nrm=np.column_stack([np.cos(t), np.sin(t), np.full(n, .3)]), sway=0)


KIJI = ("#CDB79A", "#C2A98A", "#D6C4A8")


@KIT
def kiji_wan(a):
    for i in range(2):
        a.put(K.lathe([(.035, 0), (.070, .035), (.085, .070), (.076, .066), (.004, .025)], 9).move(0, 0, .042 * i), "soil", KIJI[i], .03, smooth=True, k=np.repeat([.75, .95, 1.1, .7, .55], 9), occ=.3)


@KIT
def kiji_tsubo(a):
    a.put(K.lathe([(.04, 0), (.078, .06), (.085, .12), (.05, .18), (.045, .205), (.055, .22), (.004, .19)], 9), "soil", KIJI[1], .03, smooth=True, k=np.repeat([.7, .9, 1.05, 1.1, 1.0, 1.1, .5], 9), occ=.3)


@KIT
def kiji_sara(a):
    for i in range(3):
        a.put(K.lathe([(.05, 0), (.10, .020), (.104, .026), (.004, .012)], 10).move(0, 0, .020 * i), "soil", KIJI[i % 3], .03, smooth=True, k=np.repeat([.75, 1.0, 1.1, .8], 10), occ=.3)


# ---------------------------------------------------------------------------- 屋外添的小件
@KIT
def toro(a):
    """路边的矮石灯：方座、短柱、四面开窗的火袋、一顶厚笠，长着苔。"""
    r = a.rng
    a.put(W.stub(r, .40, .40, .20, .03, .006).move(0, 0, .02), "rock", "#8F8E84", .02)
    a.put(K.lathe([(.12, .10), (.095, .14), (.09, .30), (.115, .345), (.17, .36), (.17, .40), (.004, .40)], 8), "rock", "#9C9A8E", .02, smooth=False)
    a.b(-.105, .105, -.105, .105, .405, .60, "#F4E3BC", "lamp", skip="tb")
    for u in SIDES:
        for v in SIDES:
            a.b(u * .125 - .030, u * .125 + .030, v * .125 - .030, v * .125 + .030, .40, .61, "#94928A", "rock", skip="tb")
    V = [(x * .25, y * .25, .605) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x * .265, y * .265, .665) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x * .08, y * .08, .79) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    a.put(K.Piece(V, [(3, 2, 1, 0)] + [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(2) for i in range(4)] + [(8, 9, 10, 11)]).box_uv(r), "rock", "#8E9080", .02, k=np.r_[np.full(4, .6), np.ones(8)])
    a.put(K.lathe([(.045, .78), (.062, .82), (.035, .88), (.004, .895)], 7), "rock", "#9C9A8E", .02, smooth=True)
    for x, y in ((-.18, .12), (.15, .17)):
        BA.puff(a, (x, y, .655), (.09, .08, .028), "#7E9248", 6, 2, .1)


@KIT
def tsuri(a):
    """檐下的纸灯笼。原点在吊钩上。"""
    chochin(a, 0, 0, -.34, .125, .32, drop=.20)


@KIT
def koke(a):
    """石缝墙脚的苔：几个扁扁的绿垫子，边上冒几根细草。"""
    r = a.rng
    for i in range(3):
        t, q = i * 2.4, .13 * math.sqrt(i)
        s = r.uniform(.12, .20)
        BA.puff(a, (q * 1.7 * cos(t), q * .7 * sin(t), -.012), (s * 1.25, s, s * .34), ["#7E9248", "#94A656", "#6E8440"][i % 3], 7, 1, .16, k0=.72)
    W.reeds(a, .1, 0, -.02, 7, .16, .16, ("#86A04C", "#6E8E3E"), w=.012)


@KIT
def nogu(a):
    """靠墙立着的锄头、耙子、铁锹、竹扫帚。背靠 +Y。"""
    r = a.rng
    for i, (x, h, k) in enumerate(((-.48, 1.45, "kuwa"), (-.18, 1.62, "kumade"), (.14, 1.38, "suki"), (.46, 1.50, "hoki"))):
        p, q = A3(x, -.34, .06), A3(x + r.normal(0, .03), .10, h)
        a.put(K.tube([p, q], [.016, .013], 5, r, .02), "wood", ["#9A7F5E", "#A98A66", "#8A7050"][i % 3], .05, smooth=True)
        if k == "kuwa":
            a.b(x - .07, x + .07, -.52, -.31, .03, .05, "#5E5B56", "iron")
        elif k == "suki":
            a.put(K.Piece([(x - .09, -.36, .30), (x + .09, -.36, .30), (x + .08, -.40, .06), (x, -.41, .0), (x - .08, -.40, .06)], [(4, 3, 2, 1, 0), (0, 1, 2, 3, 4)]).box_uv(r), "iron", "#6A665F", .02)
        elif k == "kumade":
            for u in np.linspace(-.13, .13, 7):
                a.put(K.tube([(x, -.33, .14), (x + u * .8, -.40, .07), (x + u, -.47, .015)], .006, 3, caps=False), "wood", "#C2AA72", .04)
        else:
            n = 26
            t = r.uniform(-1, 1, n)
            W.stalks(a, np.column_stack([x + .03 * t, np.full(n, -.30), np.full(n, .46)]), np.column_stack([t * .28, r.normal(-.16, .06, n), np.full(n, -1.0)]), r.uniform(.40, .50, n), .014, BA.shades_of(r, ("#B99A56", "#A2843F", "#8E7A48"), n), unit(A3(0, -1, .2)))
            a.put(K.lathe([(.022, .40), (.030, .44), (.022, .50)], 6).move(x, -.29, 0), "straw", "#7E6A44", 0, smooth=True)


@KIT
def zaru(a):
    """墙上挂着晒的竹筛，三个大小不一。背靠 +Y，原点在地上。"""
    for x, z, q in ((-.34, 1.52, .25), (.18, 1.66, .20), (.10, 1.22, .22)):
        p = K.lathe([(.004, .0), (q * .9, .012), (q, .05), (q * 1.03, .055), (q * 1.02, .03), (q * .9, -.008), (.004, -.012)], 14).turn(pi / 2, 0, 0).move(x, -.05, z)
        a.put(p, "straw", ["#C2A66E", "#B08F58", "#CDB57A"][int(x * 7) % 3], .03, smooth=True, k=np.repeat([.95, 1.0, 1.1, 1.1, .8, .7, .7], 14), occ=.3)


@KIT
def tenso(a):
    """接雨水的木桶：竹管从檐下引下来，桶盖掀开一半。背靠 +Y。"""
    r = a.rng
    a.put(K.lathe([(.27, 0), (.33, .30), (.31, .68), (.29, .70), (.28, .60), (.01, .60)], 14, r, .01), "wood", "#7E6A54", .03, smooth=True, k=np.repeat([.7, .95, 1.05, 1.1, .5, .5], 14))
    for z in (.14, .52):
        a.put(K.lathe([(.318, z - .025), (.334, z), (.318, z + .025)], 14), "wood", "#B8A06A", 0, smooth=True)
    a.put(K.lathe([(.004, .605), (.27, .604)], 14), "glaze", "#5E7F86", 0, k=1.0)
    a.put(K.Piece([(.27 * cos(t), .27 * sin(t), .712) for t in np.linspace(-pi / 2, pi / 2, 9)], [tuple(range(9))]).box_uv(r), "wood", OLDW[0], .02)
    a.put(K.tube([(-.14, .16, 2.36), (-.14, .16, .92), (-.13, .02, .80)], .038, 7, r, .02), "wood", "#A3965E", .03, smooth=True)
    for z in (2.0, 1.45):
        a.put(K.lathe([(.040, z - .012), (.047, z), (.040, z + .012)], 7).move(-.14, .16, 0), "wood", "#8E8048", 0, smooth=True)
    a.put(K.tube([(.10, .08, .72), (.44, -.02, .86)], .012, 4), "wood", "#C2AA72", 0)


@KIT
def kame(a):
    """大水缸，木盖，搁着竹舀子。"""
    r = a.rng
    a.put(K.lathe([(.24, 0), (.36, .20), (.39, .46), (.33, .70), (.35, .74), (.30, .75), (.004, .72)], 14, r, .01), "glaze", "#6D5140", .02, smooth=True, k=np.repeat([.7, .9, 1.1, 1.0, 1.15, 1.0, .6], 14))
    a.put(K.lathe([(.004, .752), (.33, .752), (.33, .775), (.004, .778)], 14), "wood", "#9A7F5E", .03)
    a.b(-.03, .03, -.20, .20, .776, .81, OLDW[1], "wood")
    a.put(K.lathe([(.045, 0), (.05, .05), (.046, .05), (.04, .01), (.004, .008)], 8).move(.16, -.10, .776), "wood", "#C2AA72", 0, smooth=True)
    a.put(K.tube([(.16, -.06, .82), (.10, .26, .86)], .009, 4), "wood", "#C2AA72", 0)


@KIT
def hoshidana(a):
    """晒柿子的架子：两头三角木架，四根横竿，挂满剥了皮的柿子。"""
    r = a.rng
    for x in (-1.15, 1.15):
        for s in SIDES:
            a.put(K.tube([(x, s * .42, -.1), (x, -s * .05, 1.95)], .030, 5, r, .02), "wood", OLDW[0], .03, smooth=True)
        a.b(x - .02, x + .02, -.30, .30, .62, .67, OLDW[1], "wood")
    for y, z in ((0, 1.86), (-.18, 1.30), (.18, 1.30)):
        a.put(K.tube([(-1.32, y, z), (1.32, y, z)], .018, 5), "wood", "#A3905F", .03, smooth=True)
        for x in np.linspace(-1.02, 1.02, 11 if y == 0 else 10):
            m = 4 if y == 0 else 5
            a.put(K.tube([(x, y, z), (x, y, z - .11 * m - .02)], .004, 3, caps=False), "straw", "#BBA573", 0)
            for j in range(m):
                q = r.uniform(.034, .042)
                a.put(K.lathe([(.004, -q), (q, -.1 * q), (.004, q * .95)], 5).move(x, y, z - .08 - .11 * j), "glaze", ["#D8702C", "#E08238", "#C0572A"][int(r.integers(3))], .05, smooth=True, occ=.25)


@KIT
def nuno(a):
    """晾着的染布：两根高竿一条绳，四幅长布随风飘。"""
    r = a.rng
    for x in (-2.0, 2.0):
        a.put(K.tube([(x, 0, -.3), (x * .99, 0, 2.55)], .040, 6, r, .02), "bark", OLDW[0], .03, smooth=True)
    a.put(K.tube([(x, 0, 2.46 - .07 * (1 - (x / 2) ** 2)) for x in np.linspace(-2, 2, 7)], .010, 4, caps=False), "straw", "#B49B66", 0)
    for i, (x, w, h, c, b) in enumerate(((-1.42, .62, 1.75, "#35567E", "#E9E1CC"), (-.52, .74, 1.55, "#E3D6BC", "#8C3F38"), (.42, .62, 1.80, "#8C3F38", "#EFE4C8"), (1.34, .70, 1.62, "#5F7F5A", "#E9E1CC"))):
        f = lambda u, v, x=x, w=w, h=h, i=i: np.stack([x + (u - .5) * w, .05 * np.sin(u * 7 + i * 2) * (.3 + v), 2.41 - h * v], 1)
        a.put(K.sheet(f, 5, 5, w, h), "cloth", c, .02, smooth=True, sway=np.repeat(np.linspace(0, .22, 6), 6), occ=.2)
        for v in ((.18, .30) if i % 2 else (.62, .70, .78)):
            g = lambda u, t, v=v, f=f: f(u, v + .045 * t) + [0, -.008, 0]
            p = K.sheet(g, 5, 1, w, .08)
            a.put(p, "cloth", b, .02, smooth=True, sway=np.repeat([.22 * v, .22 * (v + .045)], 6), occ=.2)


def _fuda_animal(a, P, col, marks_):
    """木头剪影牌：插在地里。"""
    r = a.rng
    a.put(K.tube([(0, .01, -.25), (0, .01, .22)], .018, 4), "wood", OLDW[0], 0)
    V = [(x, y, z) for y in (-.014, .014) for x, z in P]
    n = len(P)
    a.put(K.Piece(V, SH.orient(np.array(V), [tuple(range(n)), tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)])).box_uv(r), "wood", col, .02)
    for Q, c in marks_:
        for s in SIDES:
            a.put(K.Piece([(x, s * .017, z) for x, z in (Q if s < 0 else Q[::-1])], [tuple(range(len(Q)))]).box_uv(), "tone", c, 0, occ=0)


@KIT
def neko(a):
    """猫形木牌：坐着，尾巴卷到前面，写着“ねこ注意”。"""
    P = [(-.14, .14), (.13, .14), (.24, .18), (.27, .28), (.23, .29), (.20, .22), (.14, .22), (.13, .38), (.07, .47), (.10, .56), (.10, .69), (.05, .63), (-.03, .63), (-.08, .69), (-.09, .56), (-.06, .47), (-.13, .36)]
    _fuda_animal(a, P, "#3E3A3A", [([(-.05, .55), (-.025, .54), (-.015, .565), (-.04, .575)], "#E9C24D"), ([(.02, .565), (.035, .54), (.06, .55), (.05, .575)], "#E9C24D")])
    a.b(-.17, .17, -.05, -.02, .20, .33, "#D3BE97", "wood")
    words(a, "ねこ道", (0, .265), .085, "#33291F", y=-.056)


@KIT
def tori(a):
    """鸡形木牌：红冠子，翘尾巴。"""
    P = [(-.06, .14), (.08, .14), (.18, .24), (.30, .44), (.26, .52), (.16, .44), (.06, .38), (-.06, .42), (-.09, .54), (-.06, .60), (-.10, .67), (-.16, .66), (-.19, .59), (-.25, .56), (-.18, .53), (-.19, .36), (-.15, .22)]
    _fuda_animal(a, P, "#C98A4A", [([(-.17, .66), (-.15, .74), (-.12, .70), (-.09, .75), (-.06, .69), (-.06, .63), (-.10, .67)], "#B5342C"), ([(-.20, .55), (-.17, .55), (-.165, .47), (-.19, .46)], "#B5342C"), ([(-.145, .595), (-.12, .595), (-.12, .62), (-.145, .62)], "#26211F"), ([(-.06, .24), (.10, .26), (.17, .36), (.02, .34)], "#8E5A30")])
    a.b(-.17, .17, -.05, -.02, .19, .31, "#D3BE97", "wood")
    words(a, "たまご", (0, .25), .085, "#33291F", y=-.056)


@KIT
def ukitoro(a):
    """浮在水上的灯笼，水面底下跟着一份倒影。原点在水面。"""
    a.b(-.15, .15, -.15, .15, -.012, .022, "#8E7354", "wood")
    for k, c in ((1, "#F6E3B8"), (-1, "#E9B45E")):
        z0, z1 = (.022, .25) if k > 0 else (-.27, -.03)
        a.b(-.095, .095, -.095, .095, z0, z1, c, "lamp", skip="b" if k > 0 else "")
    for u in SIDES:
        for v in SIDES:
            a.b(u * .10 - .008, u * .10 + .008, v * .10 - .008, v * .10 + .008, .02, .262, OLDD[1], "wood", skip="tb")


# ============================================================================ 村里的物件
@contextlib.contextmanager
def at_house(*L, name):
    q = next(h for h in HOUSES if h[0] == name)
    with contextlib.ExitStack() as st:
        for a in L:
            st.enter_context(a.at((q[2], q[3], q[4]), yaw=q[5]))
        yield q[1]


def world(name, x, y, z=0.0):
    q = next(h for h in HOUSES if h[0] == name)
    c, s = cos(q[5]), sin(q[5])
    return q[2] + x * c - y * s, q[3] + x * s + y * c, q[4] + z, q[5]


def board_sign(a, x, z, w, h, text, col="#4A3B30", ink="#EFE6D0", y=0.0, size=None, vert=False, mat="wood"):
    a.B(x - w / 2, x + w / 2, y - .05, y, z - h / 2, z + h / 2, col, mat, b=.012)
    words(a, text, (x, z), size or h * .62, ink, y=y - .058, vert=vert)


def dragon_sign(a, coll):
    """碧龍庵的双层木招牌：上面蓝底白字，边沿像撕开的木板；下面暗红的板上浮着一条蓝龙。"""
    r = a.rng
    for x in (-.62, .62):
        PG.bar(a, r, (x, .02, -.4), (x, .02, 1.36), .13, .13, OLDD, "wood", up=(0, -1, 0), bevel=.016)
    top = [(-1.16, .98), (-.70, .92), (-.1, .96), (.5, .90), (1.10, .95), (1.20, 1.18), (1.02, 1.34), (.42, 1.40), (-.12, 1.37), (-.55, 1.44), (-1.0, 1.50), (-1.02, 1.30)]
    V = [(x, y, z) for y in (-.12, -.05) for x, z in top]
    n = len(top)
    a.put(K.Piece(V, SH.orient(V, [tuple(range(n)), tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)])).box_uv(r), "wood", "#34506E", .02)
    words(a, "碧龍庵", (.02, 1.16), .34, "#F2EEE2", y=-.128, gap=1.25)
    a.B(-1.22, 1.22, -.12, -.05, .34, .84, "#5A2F30", "wood", b=.012)
    t = np.linspace(0, 1, 34)                                                     # 龙身：一条粗细变化的波浪带
    x, z = -.86 + 1.86 * t, .585 + .105 * np.sin(t * 13.0 + .6) * (1 - .25 * t)
    w = .062 * np.sin(pi * np.clip(t * .90 + .10, 0, 1)) ** .6 + .006
    d = unit(np.column_stack([np.gradient(x), np.gradient(z)]))
    o = np.column_stack([-d[:, 1], d[:, 0]])
    P = np.column_stack([x, z])
    rows = [P + o * w[:, None], P + o * w[:, None] * .2, P - o * w[:, None]]
    V = np.concatenate([np.column_stack([q[:, 0], np.full(34, yy), q[:, 1]]) for q, yy in zip(rows, (-.124, -.148, -.124))])
    F = [(k * 34 + i, k * 34 + i + 1, (k + 1) * 34 + i + 1, (k + 1) * 34 + i)[::-1] for k in range(2) for i in range(33)]
    a.paint(K.Piece(V, F).box_uv(), np.vstack([np.tile(K.srgb("#5FA9C9"), (34, 1)) * np.where(np.arange(34) % 2, .86, 1.06)[:, None], np.tile(K.srgb("#8CCBE0"), (34, 1)), np.tile(K.srgb("#CFE6EA"), (34, 1))]), "tone", smooth=True, occ=0)
    for i in range(2, 32, 2):                                                     # 背鳍
        q = P[i] + o[i] * w[i]
        a.put(K.Piece([(*q[:1], -.126, q[1]), (q[0] + d[i, 0] * .05, -.126, q[1] + d[i, 1] * .05), (q[0] + o[i, 0] * .035 - d[i, 0] * .01, -.126, q[1] + o[i, 1] * .035)], [(0, 1, 2)]).box_uv(), "tone", "#E9F3F2", 0, occ=0)
    h = P[0]
    a.put(K.Piece([(h[0] - .20, -.150, h[1] - .02), (h[0] - .15, -.150, h[1] - .075), (h[0] + .03, -.150, h[1] - .07), (h[0] + .06, -.150, h[1] + .06), (h[0] - .06, -.150, h[1] + .095), (h[0] - .17, -.150, h[1] + .05)], [(0, 1, 2, 3, 4, 5)]).box_uv(), "tone", "#7DBFD6", 0, occ=0)
    a.put(K.Piece([(h[0] - .10, -.153, h[1] + .025), (h[0] - .065, -.153, h[1] + .02), (h[0] - .08, -.153, h[1] + .05)], [(0, 1, 2)]).box_uv(), "tone", "#20262C", 0, occ=0)
    for (x0, z0), (x1, z1) in (((-.02, .09), (.12, .20)), ((-.07, .09), (.04, .22)), ((-.19, -.01), (-.32, .05)), ((-.18, -.03), (-.33, -.07))):      # 角和须
        a.put(K.tube([(h[0] + x0, -.150, h[1] + z0), (h[0] + x1, -.150, h[1] + z1)], [.012, .004], 4), "tone", "#E9F3F2", 0, occ=0)
    for q in (9, 20):                                                             # 爪
        for k in (-.5, 0, .5):
            p = P[q] - o[q] * w[q]
            a.put(K.tube([(p[0], -.13, p[1]), (p[0] + k * .10, -.13, p[1] - .07)], [.012, .004], 4), "tone", "#8CCBE0", 0, occ=0)
    solid(a, coll, "sign", (0, -.05, .75), (2.4, .3, 1.5))


def fire_tower(a, coll):
    """火の見櫓：四根杉木往上收，斜撑、梯子，顶上一口半钟、一个小板顶。"""
    r = a.rng
    H, b0, b1 = 7.4, .95, .48
    leg = lambda sx, sy, z: A3(sx * (b0 + (b1 - b0) * z / H), sy * (b0 + (b1 - b0) * z / H), z)
    for sx in SIDES:
        for sy in SIDES:
            a.put(K.tube([leg(sx, sy, -.4), leg(sx, sy, H * .5), leg(sx, sy, H + 1.55)], [.095, .080, .065], 7, r, .03), "bark", OLDW[int(r.integers(3))], .04, smooth=True)
            a.put(W.stub(r, .42, .42, .30, .05).move(sx * .95, sy * .95, .02), "step", FIELD[2], .03)
            solid(a, coll, "yagura", (sx * .92, sy * .92, 1.4), (.22, .22, 2.8))
    zs = [.55, 2.2, 3.9, 5.6, H - .05]
    for i, z in enumerate(zs):
        for q in range(4):
            c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q], [(0, 1), (-1, 0), (0, -1), (1, 0)][q]
            w = b0 + (b1 - b0) * z / H
            p = lambda e, zz: A3(c[0] * (b0 + (b1 - b0) * zz / H) + s[0] * e * (b0 + (b1 - b0) * zz / H), c[1] * (b0 + (b1 - b0) * zz / H) + s[1] * e * (b0 + (b1 - b0) * zz / H), zz)
            if i or q != 3:
                PG.bar(a, r, p(-1.12, z), p(1.12, z), .07, .11, OLDW, "wood", lite=True)
            if i < len(zs) - 1 and (i or q != 3):
                PG.bar(a, r, p(-1, z), p(1, zs[i + 1]), .05, .08, OLDD, "wood", lite=True)
                if (i + q) % 2:
                    PG.bar(a, r, p(1, z), p(-1, zs[i + 1]), .05, .08, OLDD, "wood", lite=True)
    a.b(-.72, .72, -.72, .72, H, H + .06, "#7A6650", "wood")
    for s in SIDES:                                                               # 台上的矮栏
        a.b(-.70, .70, s * .68 - .02, s * .68 + .02, H + .50, H + .58, OLDW[0], "wood")
        a.b(s * .68 - .02, s * .68 + .02, -.70, .70, H + .50, H + .58, OLDW[0], "wood")
    for x in (-.17, .17):                                                         # 梯子贴着里侧
        a.put(K.tube([(x, -.62, .0), (x, -.30, H + .3)], .032, 5, r, .02), "wood", OLDW[1], .03, smooth=True)
    for z in np.arange(.35, H, .34):
        y = -.62 + .32 * z / (H + .3)
        a.put(K.tube([(-.17, y, z), (.17, y, z)], .016, 4, caps=False), "wood", OLDW[2], .04)
    zt = H + 1.62                                                                 # 小板顶
    for s in SIDES:
        V = [(-1.0, s * .95, zt - .02), (1.0, s * .95, zt - .02), (.9, 0, zt + .62), (-.9, 0, zt + .62)]
        V = V + [(x, y, z - .05) for x, y, z in V]
        a.put(K.Piece(V, SH.orient(np.array(V), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (0, 3, 7, 4)], (0, s * .4, zt + .2))).box_uv(r), "bark", "#6B5B4A", .02)
        for x in np.linspace(-.85, .85, 5):
            PG.bar(a, r, (x * 1.05, s * .98, zt + .0), (x * .95, 0, zt + .66), .07, .05, OLDW, "wood", lite=True)
    a.put(K.tube([(-1.0, 0, zt + .66), (1.0, 0, zt + .66)], .07, 6, r, .03), "bark", OLDD[0], .02, smooth=True)
    a.put(K.lathe([(.17, 0), (.16, .10), (.145, .26), (.10, .36), (.02, .40)], 12).move(0, 0, H + .92), "iron", "#4F5A52", .02, smooth=True)      # 半钟
    a.put(K.tube([(0, 0, H + 1.30), (0, 0, zt + .3)], .012, 4, caps=False), "iron", "#38342F", 0)
    a.put(K.tube([(0, .02, H + .95), (.05, .35, H * .5), (.12, .55, 1.35)], .010, 4, caps=False), "straw", "#B49B66", 0)
    mark(a, coll, "bell", (.12, .55, 1.4), 0)


def mill(a, coll):
    """水车小屋：小小的寄栋茅顶，西墙外一架水车架在溪上，水从池子出口用木槽引过来，从轮顶落下。"""
    r = a.rng
    mx, my, mz = MILL_AT
    with a.at((mx, my, mz)):
        hx, hy = 1.42, 1.30
        K_ = Kabuto(hx, hy, .62, 2.34, 4.75, (None, None), .34, 41, .75, 9, 8)
        K_.z2 = [3.95, 3.95]
        kabuto_roof(a, K_, gap=.62, logs=4)
        W.plinth(a, coll, hx + .06, hy + .06, .14, FIELD, .8)
        for yaw, w, c in ((0, hx, (0, -hy, 0)), (pi, hx, (0, hy, 0)), (pi / 2, hy, (hx, 0, 0)), (-pi / 2, hy, (-hx, 0, 0))):
            with a.at(c, yaw=yaw):
                parts = [("board", -w + .07, w - .07, .12, 2.62)]
                parts += [("dark", -.42, .42, .14, 1.98)] if yaw == 0 else [("lat", -.45, .45, 1.15, 1.75)]
                W.facade(a, w, .10, 2.66, (-w, -.48, .48, w) if yaw == 0 else (-w, w), parts, ((.22, .12), (2.05, .11), (2.50, .14)), tone=OLDW)
        solid(a, coll, "mill", (0, 0, 1.3), (2 * hx + .3, 2 * hy + .3, 2.6))
        mark(a, coll, "lantern", (0, -hy - .15, 1.8), 0, r=4.0)
        W.paperlamp(a, coll, .85, -hy - .30, 1.80, .11, .28, lit=3.0)
    wx, wy, wz = WHEEL
    for x in (wx - .52, wx + .52):                                                 # 轴承架
        for s in SIDES:
            PG.bar(a, r, (x, wy + s * .55, wz - 1.35), (x, wy + s * .08, wz - .06), .11, .11, OLDD, "wood", up=(1, 0, 0))
        PG.bar(a, r, (x, wy - .30, wz - .12), (x, wy + .30, wz - .12), .13, .13, OLDW, "wood")
    solid(a, coll, "wheel", (wx, wy, wz - .1), (.95, 2.3, 2.4))
    solid(a, coll, "wheel", (wx + .95, wy, wz), (1.0, .3, .4))
    z0, z1 = POND_WL + .07, wz + WHEEL_R + .10                                      # 引水槽
    for s in SIDES:
        PG.bar(a, r, (wx + s * .17, 4.35, z0 + .02), (wx + s * .17, wy + .30, z1 + .02), .04, .20, OLDW, "wood", lite=True)
    PG.bar(a, r, (wx, 4.35, z0 - .07), (wx, wy + .30, z1 - .07), .34, .04, OLDW, "wood", lite=True)
    quad(a, [(wx - .15, wy + .30, z1 + .02), (wx + .15, wy + .30, z1 + .02), (wx + .15, 4.35, z0 + .02), (wx - .15, 4.35, z0 + .02)], "glaze", "#7DB1C2")
    for y in (2.1, .55):
        for s in SIDES:
            PG.bar(a, r, (wx + s * .42, y, gz(wx + s * 1.0, y) - .9), (wx + s * .16, y, z1 - .02), .08, .08, OLDD, "wood", up=(0, 1, 0), lite=True)
        PG.bar(a, r, (wx - .34, y, z1 - .14), (wx + .34, y, z1 - .14), .07, .08, OLDD, "wood", lite=True)


WHEEL_R = 1.18
WHEEL = (4.72, -.95, -3.35 - .14 + WHEEL_R)


def wheel(coll):
    w = W.Asm("WHEEL_nenba", 1625)
    g, Rw, N, b = w.rng, WHEEL_R, 16, .25
    for sy in SIDES:
        y = sy * b
        for i in range(N):
            t0, t1 = i * TAU / N, (i + 1) * TAU / N
            p, q = [A3((Rw - .10) * cos(t), y, (Rw - .10) * sin(t)) for t in (t0 - .01, t1 + .01)]
            PG.bar(w, g, p, q, .045, .19, SH.WET, "wood", up=tuple((p + q) * (1, 0, 1)), lite=True)
        for i in range(6):
            t = (i + .5) * TAU / 6
            PG.bar(w, g, (.08 * cos(t), y * .9, .08 * sin(t)), ((Rw - .18) * cos(t), y * .96, (Rw - .18) * sin(t)), .06, .09, SH.OLD, "wood", up=(0, 1, 0), lite=True)
    for i in range(N):
        t = i * TAU / N
        e, f = A3(cos(t), 0, sin(t)), A3(-sin(t), 0, cos(t))
        p, q = e * (Rw + .02) + f * .06, e * (Rw - .25) - f * .05
        m = (p + q) / 2
        PG.bar(w, g, m - (0, b, 0), m + (0, b, 0), float(np.linalg.norm(p - q)), .026, SH.WET, "wood", up=tuple(np.cross(p - q, (0, 1, 0))), lite=True)
        m = e * (Rw - .26) + f * (Rw * pi / N)
        PG.bar(w, g, m - (0, b, 0), m + (0, b, 0), TAU * (Rw - .26) / N, .022, SH.WET, "wood", up=tuple(e), lite=True)
    w.put(K.tube([(0, -.60, 0), (0, -.3, 0), (0, .3, 0), (0, 1.62, 0)][::-1], [.07, .10, .10, .075], 9, g, .02), "wood", "#5E4A3A", 0, smooth=True)
    ob = w.close(coll, occ=.4)
    ob.location, ob.rotation_euler = WHEEL, (0, 0, -pi / 2)
    ob["spin"], ob["axis"], ob["speed"], ob["radius"] = .5, "y", .5, Rw
    bpy.context.view_layer.update()
    return ob


def ticket(a, coll):
    """入口的票屋：板葺石置き的小屋，朝路和朝南两面开窗，挂价目牌。"""
    r = a.rng
    hx, hy = 1.75, 1.35
    W.plinth(a, coll, hx + .05, hy + .05, .12, FIELD, .3)
    for yaw, w, c, k in ((0, hx, (0, -hy, 0), 1), (pi, hx, (0, hy, 0), 0), (pi / 2, hy, (hx, 0, 0), 0), (-pi / 2, hy, (-hx, 0, 0), 1)):
        with a.at(c, yaw=yaw):
            parts = [("board", -w + .07, w - .07, .12, 1.02 if k else 1.35)]
            if k:
                parts += [("dark", -w * .62, w * .62, 1.05, 2.0), ("board", -w + .07, -w * .62, 1.02, 2.05), ("board", w * .62, w - .07, 1.02, 2.05)]
                a.B(-w * .68, w * .68, -.34, .02, 1.02, 1.07, "#8A6F54", "wood")
                a.put(K.Piece([(-w * .6, -.03, 1.9), (w * .6, -.03, 1.9), (w * .6, -.03, 2.0), (-w * .6, -.03, 2.0)], [(0, 1, 2, 3)]).box_uv(), "lamp", "#F4E7C6", 0)
            else:
                parts += [("lat", -.6, .6, 1.4, 2.0), ("mud", -w + .07, w - .07, 1.35, 2.45)][::-1]
            side_wall(a, w, 2.5, (-w, w), parts + ([("mud", -w + .07, w - .07, 2.05, 2.45)] if k else []), ((1.02 if k else 1.35, .10), (2.06, .11), (2.42, .14)), fine=False)
    zr, ze, ov = 3.55, 2.42, .62                                                   # 两坡板顶，压着石头
    for s in SIDES:
        f = lambda x, t, d=0.0: (x, s * (hy + ov) * (1 - t), ze + (zr - ze) * t + d)
        V = [f(-hx - ov, 0), f(hx + ov, 0), f(hx + ov, 1), f(-hx - ov, 1)]
        V += [(x, y, z - .07) for x, y, z in V]
        a.put(K.Piece(V, SH.orient(np.array(V), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (0, 3, 7, 4)], (0, s * .8, 2.9))).box_uv(r), "wood", "#6E6256", .02)
        for i in range(4):
            e = np.linspace(-hx - ov, hx + ov, 13) + np.r_[0, r.normal(0, .05, 11), 0]
            for u, v in zip(e[:-1], e[1:]):
                V = [f(u + .006, i / 4 - .015, .012), f(v - .006, i / 4 - .015, .012), f(v - .006, (i + 1) / 4 + .03, .035), f(u + .006, (i + 1) / 4 + .03, .035)]
                V = [(x, y, z + (.03 if q < 2 else 0)) for q, (x, y, z) in enumerate(V)]
                a.put(K.Piece(V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]).box_uv(r), "bark", ["#75685A", "#695D50", "#827465"][int(r.integers(3))], .05)
        for t in (.25, .70):
            a.put(K.tube([f(-hx - ov, t, .10), f(hx + ov, t, .10)], .032, 5, r, .03), "wood", "#8E7C5A", .03, smooth=True)
            for x in np.arange(-1.9, 2.0, .76):
                p = f(x + r.uniform(-.12, .12), t + .05, .06)
                W.stone_at(a, p[0], p[1], p[2], (.26, .20, .15), moss=.3, near=9)
    with a.at((0, -hy, 0)):
        board_sign(a, 0, 2.24, 2.0, .30, "総合案内所", y=-.10, size=.22)
    with a.at((-hx, 0, 0), yaw=-pi / 2):
        board_sign(a, 0, 2.24, 1.5, .28, "入場券", y=-.10, size=.20)
    with a.at((-hx - .02, -hy - .45, 0), yaw=-.5):                                # 价目牌
        for x in (-.32, .32):
            PG.bar(a, r, (x, 0, -.2), (x, 0, 1.45), .06, .06, OLDW, "wood", up=(0, -1, 0), lite=True)
        a.B(-.42, .42, -.05, -.01, .62, 1.42, "#E7DCC2", "wood", b=.01)
        for i, (t, h) in enumerate((("入場料", .13), ("大人 500円", .085), ("小人 250円", .085), ("9:00-17:00", .07))):
            words(a, t, (0, 1.30 - .18 * i), h, "#3A2F27", y=-.058)
        solid(a, coll, "price", (0, 0, .7), (.9, .15, 1.4))
    solid(a, coll, "ticket", (0, 0, 1.25), (2 * hx + .4, 2 * hy + .4, 2.5))
    mark(a, coll, "window", (-hx, 0, 1.6), -pi / 2, w=1.6, h=.9)
    mark(a, coll, "lantern", (0, -hy - .3, 1.9), 0, r=5.0)


def scarecrow(a, coll, x, y, z, yaw, robe, hat="#C2A66E"):
    """かかし：十字木架，套着旧短褂、斗笠，白布脸。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        a.put(K.tube([(0, 0, -.3), (0, 0, 1.62)], .030, 5, r, .03), "wood", OLDW[0], .03, smooth=True)
        a.put(K.tube([(-.74, 0, 1.18), (.74, 0, 1.22)], .024, 5, r, .03), "wood", OLDW[1], .03, smooth=True)
        p = K.lathe([(.27, .52), (.235, .80), (.19, 1.16), (.10, 1.30), (.05, 1.34)], 10, r, .05)
        a.put(p, "cloth", robe, .02, smooth=True, k=np.repeat([.8, .95, 1.0, 1.05, 1.0], 10))
        for s in SIDES:
            a.put(K.tube([(s * .12, 0, 1.20), (s * .40, 0, 1.17), (s * .62, 0, 1.13)], [.10, .11, .13], 7, r, .05, caps=False), "cloth", robe, .04, smooth=True)
            BA.leaves(a, np.tile(A3(s * .66, 0, 1.18), (6, 1)), np.column_stack([np.full(6, s * .8), r.normal(0, .5, 6), r.normal(-.3, .5, 6)]), .16, .02, BA.shades_of(r, ("#D3BD84",), 6))
        a.put(K.lathe([(.10, .515), (.28, .525), (.285, .55)], 10), "cloth", "#3D3A46", 0, smooth=True)
        a.put(K.lathe([(.05, 1.34), (.105, 1.42), (.11, 1.52), (.07, 1.60), (.004, 1.62)], 10, r, .02), "cloth", "#EFE6D2", .01, smooth=True)
        a.put(K.lathe([(.33, 1.53), (.18, 1.63), (.03, 1.73), (.004, 1.735)], 12, r, .02), "straw", hat, .02, smooth=True)
        words(a, "へのへの", (0, 1.50), .052, "#2B2622", y=-.118, gap=.9)
        solid(a, coll, "kakashi", (0, 0, .85), (.5, .3, 1.7))


def haza(a, coll, x0, y0, yaw, L=7.2):
    """はざ掛け：三角木架上一根长竿，稻草一把把骑在上面晒。"""
    r = a.rng
    with a.at((x0, y0, 0), yaw=yaw):
        z = lambda x: gz(x0 + x * cos(yaw), y0 + x * sin(yaw))
        E = (-L / 2 + .4, 0, L / 2 - .4)
        for x in E:
            for s in SIDES:
                a.put(K.tube([(x + s * .10, s * .42, z(x) - .2), (x - s * .06, -s * .10, z(x) + 1.62)], .032, 5, r, .02), "wood", OLDW[1], .03, smooth=True)
        zb = max(map(z, E)) + 1.46
        a.put(K.tube([(-L / 2, 0, zb), (0, 0, zb + .03), (L / 2, 0, zb)], .036, 6, r, .03), "wood", "#A3905F", .03, smooth=True)
        for i in range(int(L / .24)):
            x = -L / 2 + .2 + .234 * i
            for s in SIDES:
                p = K.sheet(lambda u, v, x=x, s=s: np.stack([x + (u - .5) * (.20 + .10 * v), s * (.03 + .16 * v + .02 * np.sin(u * 9 + x)), zb + .05 - .82 * v - .05 * np.sin(u * 14 + x * 3) * v], 1), 3, 3, .25, .8, flip=s < 0)
                a.put(p, "straw", ["#CDB57A", "#BFA56A", "#D8C38C"][i % 3], .06, smooth=True, occ=.4)
        solid(a, coll, "haza", (0, 0, zb - .6), (L, .5, 1.5))


def shop_goods(a, coll):
    """三间小店、一间和服屋各自的门面。"""
    r = a.rng
    # ---- 碧龍庵：荞麦面
    with at_house(a, name="sato"):
        with a.at((-3.4, 0, 0), yaw=-pi / 2):
            W.noren(a, -1.22, 1.22, -.22, 2.26, 5, .62, "#2F4A6B", "手打そば")
            board_sign(a, -1.48, 1.56, .32, 1.16, "碧龍庵", "#3A2E27", "#E9C77A", y=-.10, size=.27, vert=True)
            for x, t in ((-2.05, "そば"), (2.05, "二八")):
                words(a, t, (x, 1.86), .105, "#A5382B", y=-.62 - .146, vert=True)
            with a.at((1.95, -.55, 0), yaw=.25):                                  # 立着的黑板菜单
                a.B(-.28, .28, -.02, .02, .10, .92, "#3E2F26", "wood", b=.01)
                a.b(-.24, .24, -.03, -.02, .16, .87, "#2C3A34", "paper")
                for i, t in enumerate(("もりそば", "山菜そば", "とろろ", "甘酒")):
                    words(a, t, (0, .77 - .16 * i), .085, "#F0EBDC", y=-.036)
                solid(a, coll, "menu", (0, 0, .5), (.6, .2, 1.0))
    # ---- 香房 しずく：香炉
    with at_house(a, name="kaori"):
        with a.at((-3.4, 0, 0), yaw=-pi / 2):
            W.noren(a, -1.22, 1.22, -.22, 2.26, 4, .60, "#6B4E78", " 香炉 ")
            board_sign(a, -1.48, 1.52, .30, 1.28, "香房しずく", "#EDE3CC", "#4A3A5C", y=-.10, size=.21, vert=True)
            for x in (-2.05, 2.05):
                words(a, "香", (x, 1.86), .13, "#A5382B", y=-.62 - .146)
    # ---- 陶房 つちや
    with at_house(a, name="hana"):
        with a.at((-3.4, 0, 0), yaw=-pi / 2):
            W.noren(a, -1.22, 1.22, -.22, 2.26, 4, .60, "#8A4E32", " 陶房 ")
            board_sign(a, -1.48, 1.52, .30, 1.28, "陶房つちや", "#5B4434", "#EFE3C8", y=-.10, size=.21, vert=True)
            for q in range(2):                                                    # 门口的陶器台
                a.b(1.45, 2.75, -1.05 + .34 * q, -.75 + .34 * q, .30 + .26 * q, .34 + .26 * q, "#8A6E52", "wood")
            for x in (1.5, 2.7):
                a.b(x - .03, x + .03, -1.05, -.40, 0, .56, OLDW[0], "wood", skip="tb")
            solid(a, coll, "tana", (2.1, -.72, .4), (1.4, .75, .9))
    # ---- 茜や：和服体验，缘侧上支着衣桁
    with at_house(a, name="ueya"):
        with a.at((0, -4.3, 0)):
            W.noren(a, 3.22, 4.58, -.16, 2.22, 3, .60, "#A8382E", "着付処")
            board_sign(a, 2.94, 1.50, .30, 1.36, "茜や着物", "#EDE3CC", "#8E2F28", y=-.12, size=.26, vert=True)
        for x, c, p in ((-4.9, "#C8473C", "#F2DCC0"), (-3.05, "#40608E", "#F0EDE0"), (-1.55, "#D9A24A", "#7A3A2C")):
            with a.at((x, -3.60, .50), yaw=0):
                a.put(K.tube([(-.62, 0, 1.52), (.62, 0, 1.52)], .018, 5), "wood", "#2E2622", 0, smooth=True)
                for e in SIDES:
                    a.put(K.tube([(e * .55, 0, 0), (e * .55, 0, 1.55)], .016, 5), "wood", "#2E2622", 0, smooth=True)
                q = lambda pts, col, y: a.put(K.Piece([(u, y, v) for u, v in pts], [tuple(range(len(pts)))]).box_uv(), "cloth", col, .02, occ=.3)
                q([(-.30, .12), (.30, .12), (.30, 1.50), (-.30, 1.50)], c, -.030)
                for e in SIDES:
                    w = [(e * .30, .82), (e * .60, .78), (e * .62, 1.50), (e * .30, 1.50)]
                    q(w if e > 0 else w[::-1], c, -.028)
                q([(-.035, .12), (.035, .12), (.09, 1.50), (-.09, 1.50)], p, -.036)
                q([(-.30, .78), (.30, .78), (.30, .98), (-.30, .98)], p, -.040)
                for _ in range(9):                                                # 衣料上的花
                    u, v = r.uniform(-.26, .26), r.uniform(.18, .72)
                    t = np.arange(5) * TAU / 5
                    s = r.uniform(.025, .045)
                    a.put(K.Piece([(u + s * cos(k), -.042, v + s * sin(k)) for k in t], [tuple(range(5))]).box_uv(), "tone", p, 0, occ=0)
    # ---- 两处资料馆的门牌
    for nm, t in (("ohya", "囲炉裏の家"), ("kura", "養蚕の家")):
        with at_house(a, name=nm):
            with a.at((3.0, -4.42, 0)):
                a.B(-.13, .13, -.05, .0, 1.05, 2.05, "#C9A878", "wood", b=.012)
                words(a, t, (0, 1.55), .155, "#2B2622", y=-.058, vert=True, gap=1.12)


# ============================================================================ 六间屋子各自的陈设（都在 nenba2 包里，屋壳共用）
def bx(a, x0, x1, y0, y1, z0, z1, c, m="wood", s="", **k):
    a.b(x0, x1, y0, y1, z0, z1, c, m, skip=s, **k)


def tb(a, P, r_, c, m="wood", n=5, caps=True, **k):
    a.put(K.tube(P, r_, n, a.rng, .02, caps=caps), m, c, .04, smooth=True, **k)


def lt(a, prof, x, y, z, c, m="glaze", n=10, tilt=None, **k):
    p = K.lathe(prof, n)
    if tilt:
        p.turn(*tilt)
    a.put(p.move(x, y, z), m, c, .03, smooth=True, **k)


def desk(a, coll, x0, x1, y0, y1, z0, h, c="#8A6E52", leg=.05, tag="desk", lip=0):
    """桌子、台子：面板、四条腿、横撑。"""
    a.B(x0, x1, y0, y1, z0 + h - .045, z0 + h, c, "wood", b=.010)
    for x in (x0 + .07, x1 - .07):
        for y in (y0 + .07, y1 - .07):
            bx(a, x - leg / 2, x + leg / 2, y - leg / 2, y + leg / 2, z0, z0 + h - .045, OLDD[1], s="tb")
        if h > .5:
            bx(a, x - .015, x + .015, y0 + .07, y1 - .07, z0 + .16, z0 + .21, OLDW[1])
    if lip:
        for y in (y0, y1 - .02):
            bx(a, x0, x1, y, y + .02, z0 + h, z0 + h + lip, OLDW[0])
    solid(a, coll, tag, ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2), (x1 - x0, y1 - y0, h))


def rack(a, coll, x0, x1, y0, y1, z0, h, tiers, c=None, plank=True, tag="rack"):
    """架子：四根立柱、几层横杆或搁板。返回各层面高。"""
    c = c or OLDW
    zs = [z0 + h * (i + .35) / tiers for i in range(tiers)]
    for x in (x0, x1):
        for y in (y0, y1):
            bx(a, x - .025, x + .025, y - .025, y + .025, z0, z0 + h, c[1], s="tb")
    for z in zs:
        if plank:
            bx(a, x0, x1, y0, y1, z - .03, z, c[0])
        else:
            for y in (y0, y1):
                tb(a, [(x0 - .06, y, z - .02), (x1 + .06, y, z - .02)], .018, "#A3905F")
            for x in np.linspace(x0 + .12, x1 - .12, max(2, int((x1 - x0) / .5))):
                bx(a, x - .012, x + .012, y0, y1, z - .015, z, "#9A8658")
    solid(a, coll, tag, ((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2), (x1 - x0 + .1, y1 - y0 + .1, h))
    return zs


def zabuton(a, x, y, z, c, w=.27):
    a.puff(x - w, x + w, y - w, y + w, z, z + .07, c)


def scroll(a, x, z, art="fuji", y=-.02):
    """挂轴，贴着墙，局部 −Y 朝屋里。"""
    quad(a, [(x - .32, y, z - .60), (x + .32, y, z - .60), (x + .32, y, z + .60), (x - .32, y, z + .60)], "cloth", "#9FA38C")
    quad(a, [(x - .26, y - .004, z - .42), (x + .26, y - .004, z - .42), (x + .26, y - .004, z + .36), (x - .26, y - .004, z + .36)], "paper", "#EFE6D0")
    p = lambda P, c, o=.008: a.put(K.Piece([(x + u, y - o, z + v) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
    if art == "fuji":
        p([(-.24, -.14), (-.10, .03), (-.04, .13), (.05, .13), (.12, .01), (.25, -.14)], "#5F7286")
        p([(-.075, .075), (-.045, .06), (-.01, .08), (.03, .055), (.085, .065), (.05, .13), (-.04, .13)], "#F6F3EA", .011)
        p([(-.24, -.26), (.02, -.24), (.24, -.27), (.24, -.30), (-.24, -.30)], "#A9B6A0")
    elif art == "kaiko":                                                          # 一片桑叶、一只蚕
        p([(-.02, -.30), (.14, -.16), (.16, .02), (.04, .18), (-.12, .06), (-.14, -.14)], "#6E8F4E")
        for i in range(6):
            t = np.arange(7) * TAU / 7
            p([(-.10 + .045 * i + .030 * cos(q), -.05 + .02 * sin(i * 1.3) + .034 * sin(q)) for q in t], "#EFEBDC" if i else "#D8CDB4", .012 + .001 * i)
    else:
        words(a, art, (x, z - .02), .21, "#2B2622", y=y - .008, vert=True, gap=1.15)
    for q in (-.60, .60):
        tb(a, [(x - .36, y - .01, z + q), (x + .36, y - .01, z + q)], .018, "#3E2E24")


def fudaban(a, x, z, w, h, title, lines=3, y=-.02):
    """说明牌：浅木板，一行题、几道字。"""
    bx(a, x - w / 2, x + w / 2, y - .02, y, z - h / 2, z + h / 2, "#D3BE97")
    words(a, title, (x, z + h * .26), min(h * .22, w / (len(title) + 1)), "#33291F", y=y - .026)
    for i in range(lines):
        v = z + h * .02 - i * h * .14
        a.put(K.Piece([(x - w * .40, y - .024, v - .008), (x + w * (.40 - .12 * (i == lines - 1)), y - .024, v - .008), (x + w * (.40 - .12 * (i == lines - 1)), y - .024, v + .008), (x - w * .40, y - .024, v + .008)], [(0, 1, 2, 3)]).box_uv(), "tone", "#7A6A55", 0, occ=0)


def irori(a, coll, cx, cy, z=.50, hook=3.3, kettle=True, reach=4.4):
    """地炉：黑木框、灰、架起来的柴和火苗，自在钩上吊着铁壶；火边插着几串鱼。"""
    r = a.rng
    for x0, x1, y0, y1 in ((-.70, .70, -.52, -.40), (-.70, .70, .40, .52), (-.70, -.58, -.40, .40), (.58, .70, -.40, .40)):
        a.b(cx + x0, cx + x1, cy + y0, cy + y1, z - .05, z + .04, "#4E3E33", "wood", skip="b")
    n = 7
    V = [(cx - .6 + 1.2 * i / n, cy - .42 + .84 * j / 5, z + .010 + .030 * math.exp(-((i / n - .5) ** 2 + (j / 5 - .5) ** 2) * 14) + r.uniform(0, .008)) for j in range(6) for i in range(n + 1)]
    a.put(K.Piece(V, [(j * 8 + i, j * 8 + i + 1, (j + 1) * 8 + i + 1, (j + 1) * 8 + i) for j in range(5) for i in range(n)]).box_uv(), "soil", "#B9B2A6", 0, smooth=True, occ=.3)
    for t in np.arange(5) * TAU / 5 + .3:
        tb(a, [(cx + .30 * cos(t), cy + .30 * sin(t), z + .05), (cx + .05 * cos(t), cy + .05 * sin(t), z + .12)], [.034, .026], "#3A2F2A", "bark")
    lt(a, [(.12, 0), (.13, .02), (.06, .05), (.004, .055)], cx, cy, z + .045, "#E8622E", "fire", 8)
    for i in range(6):                                                            # 火苗：几片尖叶，朝外散开
        t, h = i * TAU / 6 + .5, r.uniform(.13, .25)
        o = A3(cos(t), sin(t), 0)
        q = A3(-sin(t), cos(t), 0) * .045
        b = A3(cx, cy, z + .07) + o * .045
        a.put(K.Piece([b - q, b + q, b + q * .7 + UP * h * .5 + o * .02, b + UP * h - o * .015, b - q * .8 + UP * h * .45 + o * .02], [(0, 1, 2, 3, 4)]).box_uv(), "fire", ["#FFB24A", "#FF8A34", "#FFD27A"][i % 3], 0, occ=0)
    if hook:
        tb(a, [(cx, cy, hook), (cx, cy, z + 1.10)], .030, "#5B4836", n=6)
        tb(a, [(cx, cy, z + 1.12), (cx, cy, z + .60), (cx + .04, cy, z + .57)], .010, "#38342F", "iron", 4)
        with a.at((cx, cy, z + 1.18), yaw=.4):                                    # 横木做成鱼形
            P = [(-.24, 0), (-.12, -.055), (.08, -.06), (.20, -.02), (.29, -.07), (.29, .07), (.20, .02), (.08, .05), (-.12, .05)]
            V = [(x, y_, q) for y_ in (-.022, .022) for x, q in P]
            a.put(K.Piece(V, SH.orient(V, [tuple(range(9)), tuple(range(9, 18))] + [(j, (j + 1) % 9, 9 + (j + 1) % 9, 9 + j) for j in range(9)])).box_uv(r), "wood", "#6B543E", .02)
    if kettle:
        lt(a, [(.10, 0), (.17, .06), (.18, .14), (.12, .20), (.05, .215), (.03, .24), (.004, .25)], cx, cy, z + .34, "#34312F", "iron")
        tb(a, [(cx + .16, cy, z + .44), (cx + .25, cy, z + .52)], [.028, .018], "#34312F", "iron")
        tb(a, [(cx - .13, cy, z + .52), (cx - .10, cy, z + .61), (cx + .10, cy, z + .61), (cx + .13, cy, z + .52)], .009, "#38342F", "iron", 4)
    for i, t in enumerate((.5, 1.0, 2.2, 2.7)):                                   # 串烤的鱼
        p = A3(cx + .34 * cos(t), cy + .28 * sin(t), z + .02)
        q = p + A3(-.09 * cos(t), -.09 * sin(t), .36)
        tb(a, [p, q], .005, "#C2AA72", n=3)
        m = p + (q - p) * .62
        lt(a, [(.004, -.10), (.026, -.05), (.028, .02), (.012, .07), (.022, .10)], *m, "#8E9490", "glaze", 6, tilt=(0, .22 * cos(t), 0))
    solid(a, coll, "ro", (cx, cy, z + .32), (.44, .44, .56))
    mark(a, coll, "lantern", (cx, cy, z + .42), 0, reach=reach, always=1)


def tansu(a, coll, x0, x1, y0, y1, z, h, rows=3, cols=2, c="#4E382B"):
    """衣柜、药柜：抽屉、铁件。正面朝 −Y。"""
    a.B(x0, x1, y0 + .02, y1, z, z + h, c, "wood")
    w, v = (x1 - x0) / cols, h / rows
    for i in range(rows):
        for j in range(cols):
            p, q = x0 + w * j + .02, x0 + w * (j + 1) - .02
            a.slab(p, q, y0, y0 + .02, z + v * i + .02, z + v * (i + 1) - .015, "#5E4333")
            m = z + v * (i + .5)
            if w > .3:
                bx(a, (p + q) / 2 - .05, (p + q) / 2 + .05, y0 - .014, y0, m - .010, m + .006, "#2E2B28", "iron")
                for u in (p + .02, q - .02):
                    bx(a, u - .014, u + .014, y0 - .006, y0, m - .05, m + .05, "#3A3632", "iron", "k")
            else:
                lt(a, [(.012, 0), (.012, .010), (.002, .012)], (p + q) / 2, y0, m, "#2E2B28", "iron", 6, tilt=(pi / 2, 0, 0))
    solid(a, coll, "tansu", ((x0 + x1) / 2, (y0 + y1) / 2, z + h / 2), (x1 - x0, y1 - y0, h))


def tea_table(a, coll, x, y, z, w=1.15, d=.72, cloths=("#4C5F78", "#7A4A42", "#5F6B4C", "#8A6A3E")):
    """矮桌、茶具、四个坐垫。"""
    desk(a, coll, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, .33, "#5A4131", .06, "zataku")
    lt(a, [(.05, 0), (.085, .03), (.09, .08), (.05, .11), (.02, .115), (.012, .135)], x - .16, y, z + .33, "#6B4A3A")
    tb(a, [(x - .08, y, z + .38), (x - .01, y, z + .42)], [.016, .010], "#6B4A3A", "glaze", 5)
    for u, v in ((.12, .12), (.22, -.10), (.36, .08)):
        lt(a, [(.022, 0), (.036, .02), (.038, .055), (.030, .05), (.004, .02)], x + u, y + v, z + .33, "#A9B7A4", n=8)
    for (u, v), c in zip(((0, d / 2 + .40), (0, -d / 2 - .40), (w / 2 + .38, 0), (-w / 2 - .38, 0)), cloths):
        zabuton(a, x + u, y + v, z, c)
        mark(a, coll, "seat", (x + u, y + v, z + .07), math.atan2(-u, v), n=1, high=.10)


def tokonoma(a, coll, x0, x1, z, art, y1=4.20, d=.62):
    """床の間：抬高一阶的台、挂轴、插着枝条的花瓶。"""
    r = a.rng
    a.B(x0, x1, y1 - d, y1, z, z + .13, "#6A4E3B", "wood", b=.014)
    PG.bar(a, r, (x1 + .05, y1 - d + .06, z), (x1 + .05, y1 - d + .06, 3.0), .12, .12, ["#7E6348"], "bark", up=(0, -1, 0))
    bx(a, x0, x1 + .1, y1 - d + .02, y1 - d + .10, 2.34, 2.46, OLDW[0])
    with a.at(((x0 + x1) / 2 - .15, y1 - .06, 0)):
        scroll(a, 0, 1.62, art)
    x, y = x1 - .32, y1 - .28
    lt(a, [(.05, 0), (.10, .06), (.11, .14), (.05, .24), (.045, .30), (.06, .32), (.04, .31)], x, y, z + .13, "#5E7F86")
    for i in range(3):
        t = i * 2.1
        q = A3(x + .16 * cos(t), y + .08 * sin(t) - .03, z + .13 + r.uniform(.56, .76))
        tb(a, [(x, y, z + .38), (x + .05 * cos(t), y, z + .56), q], [.008, .006, .003], "#6E5A4A", "bark", 4)
        BA.leaves(a, np.array([q - (0, 0, .05 * j) for j in range(5)]) + r.normal(0, .02, (5, 3)), r.normal(0, 1, (5, 3)) + UP * .3, .09, .05, BA.shades_of(r, ("#C9492F", "#D9813C", "#A8412E"), 5), fold=.2)
    solid(a, coll, "toko", ((x0 + x1) / 2, y1 - d / 2, z + .3), (x1 - x0 + .2, d, .6))


def byobu(a, coll, x, y, z, yaw, panels=4, w=.56, h=1.35, ground_="#D8B863", art="pine"):
    """屏风：几扇折着立，金底，画松和云。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        p = np.array([0.0, 0.0])
        for i in range(panels):
            t = .42 * (1 if i % 2 else -1)
            with a.at((p[0], p[1], 0), yaw=t):
                bx(a, 0, w, -.015, .015, .02, h, "#3A2B24", "wood")
                for s in SIDES:
                    with a.at((w / 2, s * .018, 0), yaw=0 if s < 0 else pi):
                        quad(a, [(-w / 2 + .03, 0, .06), (w / 2 - .03, 0, .06), (w / 2 - .03, 0, h - .04), (-w / 2 + .03, 0, h - .04)], "paper", ground_)
                        if s < 0:
                            f = lambda P, c, o=.004: a.put(K.Piece([(u, -o, v) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
                            if art == "pine":
                                f([(-.24, .10), (.24, .10), (.24, .10 + .16 + .05 * (i % 2)), (0, .30 + .07 * (i % 3)), (-.24, .22)], "#7F9A62")
                                f([(-.03 + .05 * i % .1, .25), (.03, .25), (.05, .9), (.0, .92)], "#5B4436", .005)
                                for k in range(3):
                                    u, v = r.uniform(-.12, .12), .62 + .20 * k
                                    f([(u - .14, v), (u + .14, v - .01), (u + .10, v + .07), (u, v + .10), (u - .11, v + .06)], ["#4E7350", "#5E8458", "#446848"][k], .006)
                            else:
                                f([(-.24, .52), (.24, .46 + .05 * (i % 2)), (.24, .06), (-.24, .06)], "#8FA6A8")
                                for k in range(4):
                                    u, v = r.uniform(-.18, .18), r.uniform(.62, 1.2)
                                    g = np.arange(5) * TAU / 5
                                    f([(u + .045 * cos(q), v + .045 * sin(q)) for q in g], ["#C9584A", "#E9D9C4"][k % 2], .006)
            p = p + w * np.array([cos(t), sin(t)])
        solid(a, coll, "byobu", (p[0] / 2, p[1] / 2, h / 2), (p[0], .32, h))


def hung(name, *L):
    """梁上挂的干货：L = [(哪种, x, y, z, 朝向, 大小)]，坐标是那栋屋里的。"""
    for k, x, y, z, yaw, s in L:
        X_, Y_, Z_, w = world(name, x, y, z)
        KIT.put(k, X_, Y_, Z_, w + yaw, s)


def keep(name, k, x, y, z, yaw=0.0, s=1.0):
    X_, Y_, Z_, w = world(name, x, y, z)
    KIT.put(k, X_, Y_, Z_, w + yaw, s)


def room_ohya(a, coll):
    """囲炉裏の家：旧民具陈列。"""
    r, F, D = a.rng, .50, .09
    irori(a, coll, -.15, .10)
    for x, y, c in ((-1.22, .10, "#4C5F78"), (-.15, 1.02, "#7A4A42"), (-.15, -.86, "#5F6B4C"), (.95, .10, "#8A6A3E")):
        zabuton(a, x, y, F, c, .29)
        mark(a, coll, "seat", (x, y, F + .07), math.atan2(-.15 - x, y - .10), n=1, high=.10)
    with a.at((0, 4.15, 0)):                                                      # 后墙：农具墙、神棚、说明牌
        bx(a, -2.72, -.62, -.03, 0, 1.30, 2.26, "#8A7258")
        for z in (1.42, 1.98):
            bx(a, -2.70, -.64, -.06, -.03, z, z + .05, OLDW[1])
        for i, x in enumerate((-2.52, -2.18, -1.84)):                              # 镰刀
            tb(a, [(x, -.08, 1.40), (x + .02, -.08, 1.86)], .016, "#9A7F5E")
            P = [(x, 1.86), (x + .06, 1.94), (x + .17, 1.97), (x + .25, 1.92), (x + .16, 2.02), (x + .02, 1.99)]
            a.put(K.Piece([(u, -.085, v) for u, v in P], [tuple(range(6))]).box_uv(r), "iron", "#5E5B56", .04)
        P = [(-1.42, 1.62), (-.96, 1.50), (-.94, 1.70), (-1.42, 1.70)]            # 锯、曲尺、木槌
        a.put(K.Piece([(u, -.07, v) for u, v in P], [(0, 1, 2, 3)]).box_uv(r), "iron", "#7A7670", .02)
        tb(a, [(-1.42, -.07, 1.66), (-1.60, -.08, 1.72)], .020, "#9A7F5E")
        bx(a, -1.40, -1.02, -.07, -.05, 1.98, 2.01, "#6A665F", "iron")
        bx(a, -1.40, -1.37, -.07, -.05, 1.78, 2.01, "#6A665F", "iron")
        tb(a, [(-.82, -.08, 1.50), (-.82, -.08, 1.92)], .016, "#9A7F5E")
        bx(a, -.91, -.73, -.13, -.03, 1.90, 2.02, "#7E6348")
        fudaban(a, -1.67, 2.52, 1.0, .30, "昔の農具", 1)
        # 神棚
        bx(a, .15, 1.65, -.40, 0, 2.06, 2.11, "#A98A66")
        for x in (.30, 1.50):
            P = [(x, -.34, 2.06), (x, 0, 2.06), (x, 0, 1.84)]
            a.put(K.Piece([(u + e, y, z) for e in (-.015, .015) for u, y, z in P], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]).box_uv(r), "wood", OLDW[0], 0)
        a.B(.66, 1.14, -.30, -.06, 2.11, 2.38, "#D2B98E", "wood", b=.008)
        bx(a, .80, 1.00, -.312, -.29, 2.14, 2.34, "#EFE6D2", "paper")
        for s in SIDES:
            V = [(.90, -.38, 2.54), (.90, .0, 2.54), (.90 + s * .33, .0, 2.37), (.90 + s * .33, -.38, 2.37)]
            V += [(x, y, z - .025) for x, y, z in V]
            a.put(K.Piece(V, SH.orient(np.array(V), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 7, 4), (2, 3, 7, 6)], (.90, -.2, 2.40))).box_uv(r), "bark", "#8A6F56", 0)
        tb(a, [(.90, -.40, 2.56), (.90, .0, 2.56)], .022, "#C9A878")
        P = [(.24, -.36, 2.02), (.55, -.37, 1.95), (.90, -.38, 1.93), (1.25, -.37, 1.95), (1.56, -.36, 2.02)]
        tb(a, P, [.012, .034, .042, .034, .012], "#CDB57A", "straw", 7)
        for x in (.50, .90, 1.30):                                                 # 纸垂
            V = [(x, 1.92), (x + .05, 1.92), (x + .05, 1.86), (x + .10, 1.86), (x + .10, 1.78), (x + .05, 1.78), (x + .05, 1.84), (x, 1.84)]
            a.put(K.Piece([(u - .05, -.392, v) for u, v in V], [(0, 1, 6, 7), (2, 3, 4, 5)]).box_uv(), "cloth", "#F6F3EA", 0, occ=0)
        for x in (.45, 1.35):
            lt(a, [(.02, 0), (.035, .04), (.018, .10), (.022, .12)], x, -.2, 2.11, "#EDEBE2", n=8)
            BA.leaves(a, np.tile(A3(x, -.2, 2.22), (7, 1)), r.normal(0, .5, (7, 3)) + UP * .9, .15, .05, BA.shades_of(r, ("#4F7A45", "#628E50"), 7), fold=.15)
    zs = rack(a, coll, 1.35, 2.40, 2.95, 3.40, F, 1.30, 3, tag="tana")             # 广间东头：旧家什架子
    for i, z in enumerate(zs):
        for j, x in enumerate(np.linspace(1.55, 2.20, 3)):
            k = (i * 3 + j) % 5
            y = 3.17
            if k == 0:
                bx(a, x - .15, x + .13, y - .13, y + .13, z, z + .17, "#B8976A", "straw")
                bx(a, x - .16, x + .14, y - .14, y + .14, z + .17, z + .21, "#A88858", "straw")
            elif k == 1:
                lt(a, [(.08, 0), (.12, .05), (.12, .11), (.04, .15), (.03, .19)], x, y, z, "#3A3633", "iron")
            elif k == 2:
                lt(a, [(.07, 0), (.105, .10), (.10, .20), (.055, .24), (.06, .26), (.004, .25)], x, y, z, "#7A5A44")
            elif k == 3:
                for q in range(3):
                    lt(a, [(.05, 0), (.11, .035), (.115, .045), (.004, .02)], x, y, z + .035 * q, ["#7E2E28", "#2E2A28", "#7E2E28"][q], n=10)
            else:
                bx(a, x - .13, x + .13, y - .09, y + .09, z, z + .22, "#5B4334")
                bx(a, x - .10, x + .10, y - .096, y - .088, z + .03, z + .19, "#C9B07E", "paper", "k")
    # ---- 背篓和背负架
    lt(a, [(.17, 0), (.22, .24), (.27, .50), (.28, .52), (.25, .50), (.18, .10), (.01, .08)], -2.40, 3.56, F, "#B0935E", "straw", 12)
    for x in (-.10, .10):
        tb(a, [(-2.40 + x, 3.34, F + .46), (-2.40 + x * 1.3, 3.22, F + .28), (-2.40 + x, 3.36, F + .08)], .018, "#C2AA72", "straw", 4)
    with a.at((-2.58, -3.05, F), yaw=pi):
        for x in (-.20, .20):
            tb(a, [(x, -.05, 0), (x * .8, -.40, 1.22)], .024, "#8A7050")
        for i in range(6):
            t = .12 + .15 * i
            bx(a, -.21, .21, -.05 - .35 * t - .015, -.05 - .35 * t + .015, 1.22 * t - .03, 1.22 * t + .03, "#9C805E")
        solid(a, coll, "seoiko", (0, -.2, .6), (.5, .5, 1.2))
    # ---- 土间：灶、臼、风车（唐箕）、米俵、蓑笠草鞋
    a.B(5.0, 6.6, 3.0, 4.15, D, .82, "#A08A6A", "mud", b=.06)
    for x in (5.42, 6.18):
        lt(a, [(.004, -.10), (.24, -.06), (.29, .10), (.33, .12), (.33, .15), (.26, .16)], x, 3.55, .84, "#3A3735", "iron", 12)
        lt(a, [(.32, 0), (.32, .04), (.05, .05), (.05, .09), (.004, .09)], x, 3.55, 1.0, "#8F7355", "wood", 12)
        bx(a, x - .16, x + .16, 2.985, 3.02, .16, .46, "#2B2320", "dark", "k")
    lt(a, [(.09, 0), (.10, .03), (.03, .08)], 5.42, 2.99, .17, "#E8622E", "fire", 7)
    solid(a, coll, "kamado", (5.8, 3.58, .6), (1.7, 1.2, 1.1))
    keep("ohya", "kame", 6.25, 2.05, D)
    solid(a, coll, "kame", (6.25, 2.05, .45), (.75, .75, .75))
    lt(a, [(.20, 0), (.25, .10), (.26, .40), (.29, .56), (.24, .56), (.16, .38), (.01, .34)], 3.55, 3.45, D, "#8A6E52", "bark", 12)          # 臼和杵
    tb(a, [(3.52, 3.40, .62), (3.75, 3.62, 1.52)], .030, "#A98A66")
    bx(a, 3.66, 3.86, 3.30, 3.95, 1.46, 1.60, "#9A7C5A")
    solid(a, coll, "usu", (3.55, 3.45, .4), (.6, .6, .7))
    with a.at((6.02, -.55, D), yaw=pi / 2):                                        # 唐箕
        for x in (-.72, .72):
            for y in (-.24, .24):
                bx(a, x - .03, x + .03, y - .03, y + .03, 0, 1.0, OLDW[1], s="tb")
        a.B(-.78, .42, -.25, .25, .52, 1.10, "#8E7354", "wood", b=.012)
        a.put(K.lathe([(.004, -.26), (.37, -.26), (.37, .26), (.004, .26)], 16).turn(pi / 2, 0, 0).move(.52, 0, .80), "wood", "#7E654B", 0, smooth=False)
        P = np.array([(-.62, -.30, 1.34), (-.02, -.30, 1.34), (-.02, .30, 1.34), (-.62, .30, 1.34), (-.44, -.12, 1.10), (-.20, -.12, 1.10), (-.20, .12, 1.10), (-.44, .12, 1.10)])
        a.put(K.Piece(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]).box_uv(r), "wood", "#9A7F5E", .03)
        tb(a, [(.52, -.27, .80), (.52, -.40, .80), (.52, -.40, .60), (.52, -.50, .60)], .014, "#4B4742", "iron", 4)
        bx(a, -1.02, -.78, -.20, .20, .50, .66, "#7E654B")
        solid(a, coll, "tomi", (0, 0, .7), (1.9, .62, 1.35))
    for i, (y, z) in enumerate(((-2.72, .24), (-3.20, .24), (-2.96, .62))):         # 米俵
        p = K.lathe([(.05, -.36), (.19, -.34), (.215, -.12), (.22, .0), (.215, .12), (.19, .34), (.05, .36)], 12, r, .02).turn(0, pi / 2, 0).move(6.12, y, z + .0)
        a.put(p, "straw", "#CDB57A", .04, smooth=True)
        for q in (-.22, 0, .22):
            a.put(K.lathe([(.222, -.016), (.234, 0), (.222, .016)], 12).turn(0, pi / 2, 0).move(6.12 + q, y, z), "straw", "#9C8250", 0, smooth=True)
    solid(a, coll, "tawara", (6.12, -2.96, .5), (.8, 1.0, .85))
    with a.at((6.68, .95, 0), yaw=-pi / 2):                                        # 蓑、笠、草鞋
        lt(a, [(.30, 0), (.18, .09), (.03, .17), (.004, .175)], -.35, -.05, 1.95, "#C2A66E", "straw", 12, tilt=(pi / 2, 0, 0))
        p = K.sheet(lambda u, v: np.stack([-.35 + (u - .5) * (.50 + .34 * v), np.full(len(u), -.10) - .06 * np.sin(u * pi), 1.74 - .92 * v], 1), 7, 5, .6, .95, flip=True)
        a.put(p, "straw", "#A88C58", .05, smooth=True)
        W.stalks(a, np.column_stack([r.uniform(-.68, -.02, 40), np.full(40, -.15), r.uniform(.95, 1.6, 40)]), np.column_stack([r.normal(0, .2, 40), np.full(40, -.12), np.full(40, -1.0)]), .24, .018, BA.shades_of(r, ("#C2A66E", "#A0854F"), 40), unit(A3(0, -1, .3)))
        tb(a, [(.10, -.07, 1.72), (1.02, -.07, 1.72)], .016, "#9A8658")
        for i in range(5):
            x = .18 + .19 * i
            for e in SIDES:
                P = [(x + e * .035 + .032 * cos(q), -.095, 1.52 + .115 * sin(q)) for q in np.arange(8) * TAU / 8]
                a.put(K.Piece(P, [tuple(range(8))]).box_uv(r), "straw", ["#C9B078", "#B89C62"][i % 2], .04)
                tb(a, [(x + e * .035, -.10, 1.62), (x, -.08, 1.72)], .006, "#9C8250", "straw", 3)
        fudaban(a, .55, 2.10, .90, .26, "蓑・草鞋", 1, y=-.05)
    # ---- 座敷
    tea_table(a, coll, -4.85, .15, .515)
    tokonoma(a, coll, -6.55, -4.90, .515, "fuji")
    tansu(a, coll, -4.55, -3.25, 3.72, 4.16, .515, .95, 3, 2)
    lt(a, [(.05, 0), (.10, .07), (.11, .15), (.06, .22), (.07, .25), (.05, .25)], -3.55, 3.94, 1.465, "#6E7F86")
    byobu(a, coll, -6.52, -2.85, .515, 1.02, 4, .50, 1.25)
    hung("ohya", ("kibi", .75, -1.55, 3.20, 0, .95), ("tamanegi", 1.55, -1.45, 3.22, .3, 1.0), ("daikon", -1.35, -1.6, 3.22, 0, 1.0), ("tamanegi", -2.0, 2.2, 3.05, .2, .95), ("kibi", 1.85, .2, 3.30, pi / 2, .9), ("yakuso", 4.4, 1.6, 3.42, 0, 1.0), ("yakuso", 4.4, -2.2, 3.42, .2, 1.0), ("daikon", 4.4, .4, 3.50, pi / 2, .9))


def room_kura(a, coll):
    """養蚕の家：蚕架、蚕匾、族、茧、桑叶筐、缫丝车、织机。"""
    r, F, D = a.rng, .50, .09
    for x0, x1, y0, y1, n, h in ((-2.68, -.30, 3.24, 4.04, 5, 2.15), (-.02, 2.36, 3.24, 4.04, 5, 2.15), (-2.10, 1.30, -.10, .70, 4, 1.62)):          # 三排蚕架，隔着两米多的走道
        zs = rack(a, coll, x0, x1, y0, y1, F, h, n, plank=False, tag="sanka")
        for i, z in enumerate(zs):
            m = int(round((x1 - x0) / .86))
            for j in range(m):
                keep("kura", "sanpaku" if (i + j) % 4 else "mayuzara", x0 + (x1 - x0) * (j + .5) / m, (y0 + y1) / 2 - (.12 if (i * 3 + j) % 5 == 0 else 0), z + .012, r.normal(0, .08), .98)
    for x in (-1.7, -.45, .8):
        keep("kura", "mabushi", x, -1.75, 3.34, r.normal(0, .06))
    for x, y, k, s in ((2.05, .9, "kuwakago", 1.0), (2.05, .25, "kuwakago", .9), (-2.52, 1.35, "mayukago", 1.0), (-2.50, 1.95, "mayukago", .85), (1.75, 2.62, "mayukago", .9), (3.45, 3.45, "kuwakago", 1.1), (4.05, 3.62, "kuwakago", .95)):
        keep("kura", k, x, y, D if x > 2.7 else F, r.uniform(0, 6), s)
        solid(a, coll, "kago", (x, y, (D if x > 2.7 else F) + .2), (.46, .46, .42))
    with a.at((0, 4.15, 0)):
        fudaban(a, -1.45, 2.88, 1.2, .30, "蚕の一生", 1)
        fudaban(a, 1.2, 2.88, 1.2, .30, "春蚕・秋蚕", 1)
    # ---- 土间：座繰り缫丝
    desk(a, coll, 5.05, 6.45, -.95, -.15, D, .60, "#7E654B", tag="zaguri")
    lt(a, [(.16, 0), (.20, .10), (.20, .26), (.17, .27), (.17, .18), (.01, .16)], 5.42, -.55, D + .60, "#8E5E44", "mud", 12)        # 小炭炉、煮茧的锅
    lt(a, [(.10, .0), (.13, .02), (.03, .05)], 5.42, -.55, D + .78, "#E8622E", "fire", 8)
    lt(a, [(.08, 0), (.17, .05), (.19, .11), (.20, .12), (.17, .11), (.004, .085)], 5.42, -.55, D + .88, "#6E5C4E", "iron", 12)
    for i in range(11):
        t, q = i * 2.4, .045 * math.sqrt(i)
        lt(a, [(.004, -.018), (.013, -.010), (.013, .010), (.004, .018)], 5.42 + q * cos(t), -.55 + q * sin(t), D + .985, "#F1EBD8", "glaze", 5, tilt=(pi / 2, t, 0))
    for y in (-.86, -.24):                                                         # 丝框：六根臂的轮子
        bx(a, 6.0, 6.05, y - .025, y + .025, D + .60, D + 1.12, OLDW[0])
    tb(a, [(6.025, -.92, D + 1.05), (6.025, -.18, D + 1.05)], .014, "#5B4836")
    for i in range(6):
        t = i * TAU / 6
        o = A3(cos(t), 0, sin(t)) * .22
        for y in (-.70, -.40):
            tb(a, [(6.025, y, D + 1.05), (6.025 + o[0], y, D + 1.05 + o[2])], .009, "#A98A66", n=4)
        tb(a, [(6.025 + o[0], -.73, D + 1.05 + o[2]), (6.025 + o[0], -.37, D + 1.05 + o[2])], .012, "#A98A66", n=4)
    a.put(K.lathe([(.222, -.10), (.236, -.05), (.238, .05), (.222, .10)], 12).turn(pi / 2, 0, 0).move(6.025, -.55, D + 1.05), "cloth", "#F3EBD2", 0, smooth=True)
    tb(a, [(6.025, -.18, D + 1.05), (6.025, -.10, D + 1.05), (6.12, -.08, D + .96), (6.12, -.02, D + .96)], .010, "#4B4742", "iron", 4)
    for q in (-.62, -.50):
        tb(a, [(5.42, q, D + 1.0), (5.72, -.55, D + 1.30), (5.86, -.55, D + 1.20)], .0022, "#F6F1E2", "cloth", 3)
    tb(a, [(5.72, -.90, D + .62), (5.72, -.90, D + 1.31), (5.72, -.50, D + 1.31)], .010, "#5B4836", n=4)
    lt(a, [(.15, 0), (.16, .02), (.16, .30), (.15, .33), (.004, .33)], 5.75, -1.42, D, "#8A6E52", "wood", 10)
    solid(a, coll, "isu", (5.75, -1.42, .25), (.36, .36, .34))
    with a.at((6.68, 1.35, 0), yaw=-pi / 2):                                       # 生丝一绞绞挂在竿上
        tb(a, [(-1.0, -.12, 1.92), (1.05, -.12, 1.92)], .018, "#9A8658")
        for e in (-.95, 1.0):
            bx(a, e - .02, e + .02, -.14, 0, 1.88, 1.94, OLDW[1])
        fudaban(a, 0, 2.22, 1.0, .26, "生糸", 1, y=-.05)
    for i in range(7):
        keep("kura", "kase", 6.56, 2.14 - .27 * i, 1.91, -pi / 2, r.uniform(.92, 1.08))
    a.B(5.0, 6.6, 3.15, 4.12, D, .74, "#A08A6A", "mud", b=.06)                      # 煮茧的大灶
    lt(a, [(.004, -.10), (.30, -.06), (.36, .10), (.40, .12), (.40, .15), (.32, .16), (.30, .10), (.004, .09)], 5.8, 3.62, .78, "#3A3735", "iron", 14)
    bx(a, 5.62, 5.98, 3.13, 3.17, .15, .44, "#2B2320", "dark", "k")
    lt(a, [(.10, 0), (.11, .03), (.03, .09)], 5.8, 3.14, .16, "#E8622E", "fire", 7)
    solid(a, coll, "kamado", (5.8, 3.62, .6), (1.7, 1.1, 1.1))
    mark(a, coll, "lantern", (5.8, 2.9, .75), 0, reach=3.4, always=1)
    # ---- 座敷：织机、布卷
    with a.at((-5.35, -.35, .515), yaw=pi / 2):
        for x in (-.62, .62):
            for y, h in ((-.85, .95), (.10, 1.55), (.85, 1.15)):
                bx(a, x - .04, x + .04, y - .04, y + .04, 0, h, OLDW[1], s="b")
            bx(a, x - .035, x + .035, -.90, .90, .50, .58, OLDW[0])
            bx(a, x - .03, x + .03, .06, .90, 1.12, 1.18, OLDW[0])
        for y, z, q in ((-.80, .84, .055), (.82, 1.02, .085)):
            tb(a, [(-.70, y, z), (.70, y, z)], q, "#8A6E52", n=8)
        P = lambda y0, z0, y1, z1, c, m, k=.46: a.put(K.Piece([(-k, y0, z0), (k, y0, z0), (k, y1, z1), (-k, y1, z1)], [(0, 1, 2, 3)]).box_uv(r), m, c, .01, occ=.3)
        P(-.80, .90, -.05, .92, "#3E5F86", "cloth")
        for i in range(4):
            a.put(K.Piece([(-.46, -.72 + .17 * i, .906 + .004 * i), (.46, -.72 + .17 * i, .906 + .004 * i), (.46, -.66 + .17 * i, .908 + .004 * i), (-.46, -.66 + .17 * i, .908 + .004 * i)], [(0, 1, 2, 3)]).box_uv(), "cloth", "#E9E1CC", 0, occ=.2)
        for i in range(17):
            x = -.44 + .055 * i
            tb(a, [(x, -.05, .92), (x, .36, .96 + .05 * (i % 2)), (x, .82, 1.10)], .0035, "#EFE8D6", "cloth", 3)
        for y in (.14, .30):                                                       # 综框
            for z in (.72, 1.22):
                bx(a, -.52, .52, y - .012, y + .012, z, z + .03, "#A98A66")
            for i in range(13):
                bx(a, -.48 + .08 * i - .003, -.48 + .08 * i + .003, y - .003, y + .003, .74, 1.23, "#D8CCAE", "cloth", "tb")
        bx(a, -.60, .60, -.10, -.05, .84, 1.06, "#7E654B")                          # 筘
        bx(a, -.58, .58, -1.32, -1.02, .40, .45, "#8A6E52")
        for x in (-.52, .52):
            bx(a, x - .025, x + .025, -1.30, -1.04, 0, .40, OLDD[1], s="tb")
        lt(a, [(.004, -.13), (.022, -.05), (.024, .05), (.004, .13)], .1, -.35, .945, "#8E6A48", "wood", 6, tilt=(0, pi / 2, 0))
        solid(a, coll, "hata", (0, 0, .7), (1.45, 1.9, 1.4))
        solid(a, coll, "hata", (0, -1.17, .22), (1.2, .32, .45))
    zs = rack(a, coll, -6.55, -4.75, 3.60, 4.10, .515, 1.40, 3)
    for i, z in enumerate(zs):
        for j in range(8):
            c = ["#8C3F38", "#3E5F86", "#C9A24A", "#5F7F5A", "#E3D6BC", "#6B4E78", "#C98A7A", "#46546A"][(i * 3 + j) % 8]
            x = -6.42 + .215 * j
            a.put(K.lathe([(.004, -.20), (.062, -.20), (.064, .20), (.004, .20)], 9).turn(pi / 2, 0, 0).move(x, 3.85, z + .064), "cloth", c, .03, smooth=False)
    tansu(a, coll, -4.50, -3.25, 3.72, 4.16, .515, 1.05, 4, 2, "#5A4131")
    with a.at((-6.68, 1.6, 0), yaw=pi / 2):
        scroll(a, 0, 1.70, "kaiko", y=-.05)
    lt(a, [(.13, 0), (.15, .03), (.15, .05), (.004, .05)], -3.6, -2.7, .515, "#5A4131", "wood", 10)
    bx(a, -3.70, -3.50, -2.80, -2.60, .57, .95, "#F4E7C6", "lamp", "b")
    solid(a, coll, "andon", (-3.6, -2.7, .75), (.3, .3, .5))
    hung("kura", ("kibi", 4.4, 1.7, 3.45, 0, .95), ("tamanegi", 4.4, -2.1, 3.45, 0, 1.0), ("yakuso", 1.9, -2.3, 3.40, pi / 2, 1.0), ("yakuso", -.4, -2.5, 3.40, pi / 2, .9), ("daikon", 1.9, 1.9, 3.40, pi / 2, .9))


KIMONO = [("#C8473C", "#F2DCC0", "ume"), ("#40608E", "#F0EDE0", "nami"), ("#D9A24A", "#7A3A2C", "kiku"), ("#6B4E78", "#EFD9C6", "ume"), ("#4F7F6E", "#F3E9CE", "nami"), ("#E3B9BE", "#8E2F48", "kiku"), ("#2F3B52", "#D9B86A", "nami")]


def kimono(a, x, y, z, yaw, i=0, stand=True, s=1.0):
    """衣桁上展开的一件和服：直线剪裁，袖子垂下来，下摆撒着花样，中间一条腰带。"""
    r = a.rng
    c, p, art = KIMONO[i % len(KIMONO)]
    with a.at((x, y, z), yaw=yaw):
        if stand:
            tb(a, [(-.80 * s, 0, 1.62 * s), (.80 * s, 0, 1.62 * s)], .018, "#2E2622")
            for e in SIDES:
                tb(a, [(e * .66 * s, 0, 0), (e * .66 * s, 0, 1.66 * s)], .017, "#2E2622")
                tb(a, [(e * .66 * s, -.20, .03), (e * .66 * s, .20, .03)], .020, "#2E2622")
            tb(a, [(-.66 * s, 0, .34), (.66 * s, 0, .34)], .013, "#2E2622")
        n = 7
        g = np.linspace(-1, 1, n)
        fold = lambda u, v: -.030 - .016 * np.cos(u * 9) * v
        V = np.array([(u * (.40 + .05 * v) * s, float(fold(u, v)), (1.62 - 1.40 * v) * s) for v in (0, .35, .7, 1) for u in g])
        F = [(j * n + k, (j + 1) * n + k, (j + 1) * n + k + 1, j * n + k + 1) for j in range(3) for k in range(n - 1)]
        base, hem = K.srgb(c), K.srgb(c) * .72
        col = np.concatenate([np.tile(base * (1 - q) + hem * q, (n, 1)) for q in (0, .1, .35, 1)])
        a.paint(K.Piece(V, F).box_uv(r), col, "cloth", smooth=True, occ=.25)
        for e in SIDES:                                                           # 两只袖子
            q = np.array([(e * .40, -.026, 1.62), (e * .74, -.022, 1.60), (e * .76, -.030, .92), (e * .43, -.036, .96)]) * [s, 1, s]
            a.put(K.Piece(q, [(0, 1, 2, 3) if e < 0 else (3, 2, 1, 0)]).box_uv(r), "cloth", c, .02, occ=.25)
        f = lambda P, col_, o: a.put(K.Piece([(u * s, -.048 - o, v * s) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", col_, 0, occ=0)
        for e in SIDES:                                                           # 衿
            P = [(e * .02, .98), (e * .07, .98), (e * .13, 1.60), (e * .06, 1.61)]
            f(P if e > 0 else P[::-1], "#F1EADB", .004)
        f([(-.43, .92), (.43, .92), (.42, 1.10), (-.42, 1.10)], p, .010)
        f([(-.43, .995), (.43, .995), (.43, 1.02), (-.43, 1.02)], "#C9503E" if i % 2 else "#D9B86A", .013)
        for _ in range(13):
            u, v = r.uniform(-.40, .40), .26 + .58 * r.random() ** 1.6
            if art == "nami":
                t = np.linspace(0, pi, 5)
                R_ = r.uniform(.05, .08)
                f([(u + R_ * cos(q), v + R_ * sin(q)) for q in t], p, .004)
                f([(u + R_ * .55 * cos(q), v + R_ * .55 * sin(q)) for q in t], c, .007)
            else:
                m, R_ = (5, r.uniform(.028, .045)) if art == "ume" else (8, r.uniform(.034, .055))
                t = np.arange(m * 2) * pi / m
                f([(u + R_ * (1 if j % 2 else .62) * cos(q), v + R_ * (1 if j % 2 else .62) * sin(q)) for j, q in enumerate(t)], p, .004)
                t = np.arange(5) * TAU / 5
                f([(u + R_ * .25 * cos(q), v + R_ * .25 * sin(q)) for q in t], "#E2B24A", .008)


def mirror(a, coll, x, y, z, yaw, h=1.62, w=.52):
    """落地镜：木框，镜面淡青，斜着几道反光。"""
    with a.at((x, y, z), yaw=yaw, R=None):
        for e in SIDES:
            bx(a, e * w / 2 - .025, e * w / 2 + .025, -.03, .02, .10, h, "#5B3F2E")
            bx(a, e * w / 2 - .03, e * w / 2 + .03, -.22, .22, 0, .05, "#5B3F2E")
        for q in (.10, h - .05):
            bx(a, -w / 2, w / 2, -.03, .02, q, q + .05, "#5B3F2E")
        quad(a, [(-w / 2 + .02, -.012, .14), (w / 2 - .02, -.012, .14), (w / 2 - .02, -.012, h - .04), (-w / 2 + .02, -.012, h - .04)], "glaze", "#A9C3C9", 0, occ=.1)
        f = lambda P, c: a.put(K.Piece([(u, -.016, v) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
        f([(-.18, .50), (-.10, .50), (.16, 1.30), (.08, 1.30)], "#D3E4E6")
        f([(-.04, .42), (-.01, .42), (.21, 1.10), (.18, 1.10)], "#DDEBEC")
        solid(a, coll, "kagami", (0, 0, h / 2), (w + .1, .30, h))


def room_ueya(a, coll):
    """茜や：和服体验。衣桁、腰带架、全身镜、更衣的帘子、木屐架、纸伞。"""
    r, F, D = a.rng, .50, .09
    for i, x in enumerate((-2.02, -.36, 1.30)):
        kimono(a, x, 3.86, F, 0, i + 2, s=1.0)
        solid(a, coll, "iko", (x, 3.86, F + .85), (1.50, .30, 1.7))
    kimono(a, -2.62, 1.10, F, pi / 2, 5, s=.96)
    solid(a, coll, "iko", (-2.62, 1.10, F + .8), (.30, 1.42, 1.65))
    mirror(a, coll, 2.28, 2.58, F, -pi / 2 - .35)
    mirror(a, coll, -2.45, -.42, F, pi / 2 + .25, 1.55, .46)
    # ---- 广间正中的台子：腰带卷、发簪、扇子
    desk(a, coll, -1.15, .85, .15, 1.05, F, .62, "#8E6F52", tag="dai")
    bx(a, -1.10, .80, .20, 1.00, F + .621, F + .626, "#A83A30", "cloth", "b")
    for i in range(9):
        c = ["#D9A24A", "#6B4E78", "#C8473C", "#4F7F6E", "#E9DDC2", "#40608E", "#B5563A", "#8FA6A8", "#E3B9BE"][i]
        lt(a, [(.004, -.14), (.055, -.14), (.055, .14), (.004, .14)], -.98 + .15 * i, .78, F + .681, c, "cloth", 9, tilt=(pi / 2, 0, 0))
    for i in range(3):                                                            # 打开的折扇
        cx, c = -.80 + .55 * i, ["#E9D9B8", "#C8473C", "#40608E"][i]
        t = np.linspace(.35, pi - .35, 7)
        P = [(cx + .03 * cos(q), .24 + .03 * sin(q), F + .634) for q in t] + [(cx + .19 * cos(q), .24 + .19 * sin(q), F + .640 + .006 * (j % 2)) for j, q in enumerate(t)]
        a.put(K.Piece(P, [(j + 1, j, 7 + j, 8 + j)[::-1] for j in range(6)]).box_uv(r), "paper", c, 0, k=np.r_[np.full(7, .7), np.where(np.arange(7) % 2, .9, 1.05)], occ=.2)
    for i in range(6):                                                            # 簪子
        x = .42 + .055 * i
        tb(a, [(x, .28, F + .634), (x + .01, .50, F + .636)], .004, "#3A2B24", n=3)
        lt(a, [(.004, -.018), (.020, 0), (.004, .018)], x + .01, .52, F + .648, ["#E0617F", "#F2EBDD", "#D9A24A"][i % 3], "glaze", 6)
    with a.at((2.40, .62, F), yaw=-pi / 2):                                        # 腰带架：一条条垂着
        for x in (-.62, .62):
            tb(a, [(x, 0, 0), (x, 0, 1.55)], .018, "#4A372C")
            tb(a, [(x, -.18, .02), (x, .18, .02)], .020, "#4A372C")
        for z, y in ((1.52, 0), (1.10, -.10)):
            tb(a, [(-.66, y, z), (.66, y, z)], .015, "#4A372C")
            for i in range(6):
                c = ["#B5563A", "#D9B86A", "#46546A", "#8E2F48", "#7F9A62", "#E9DDC2", "#C98A7A"][(i + (z < 1.2) * 3) % 7]
                x = -.50 + .20 * i
                h = r.uniform(.34, .42) if z > 1.2 else r.uniform(.60, .74)
                a.put(K.Piece([(x - .075, y - .02, z - h), (x + .075, y - .02, z - h), (x + .075, y - .02, z + .016), (x - .075, y - .02, z + .016)], [(0, 1, 2, 3)]).box_uv(r), "cloth", c, .02, occ=.2)
                for q in range(3):
                    v = z - h + .06 + .12 * q
                    a.put(K.Piece([(x, y - .024, v - .035), (x + .035, y - .024, v), (x, y - .024, v + .035), (x - .035, y - .024, v)], [(0, 1, 2, 3)]).box_uv(), "tone", "#F1E6CC" if i % 2 else "#2E2A30", 0, occ=0)
        solid(a, coll, "obi", (0, 0, .8), (1.35, .36, 1.55))
    # ---- 土间：柜台、木屐架、伞桶
    desk(a, coll, 5.55, 6.55, -2.45, -.95, D, .92, "#7E5F48", tag="counter")
    bx(a, 5.55, 5.60, -2.45, -.95, D + .06, D + .90, "#6E5341")
    lt(a, [(.03, 0), (.055, .03), (.05, .06), (.01, .075), (.01, .10)], 5.80, -1.25, D + .92, "#C9A24A", "iron", 8)
    bx(a, 5.72, 6.05, -2.05, -1.60, D + .92, D + .945, "#EFE6D2", "paper")
    with a.at((6.66, -1.7, 0), yaw=-pi / 2):
        for i, (t, z) in enumerate((("着物 三千円", 2.12), ("浴衣 二千円", 1.92), ("袴 四千円", 1.72))):
            bx(a, -.55, .55, -.05, -.02, z - .08, z + .08, "#D3BE97")
            words(a, t, (0, z), .10, "#33291F", y=-.056)
    zs = rack(a, coll, 3.05, 4.55, 3.72, 4.12, D, 1.25, 3, tag="getabako")
    for i, z in enumerate(zs):
        for j in range(6):
            x = 3.19 + .245 * j
            c = ["#A47C56", "#2E2622", "#B98C5E"][(i + j) % 3]
            for e in SIDES:
                bx(a, x + e * .045 - .035, x + e * .045 + .035, 3.78, 3.98, z + .035, z + .055, c)
                for y in (3.83, 3.92):
                    bx(a, x + e * .045 - .033, x + e * .045 + .033, y - .010, y + .010, z, z + .035, c, s="t")
                tb(a, [(x + e * .045 - .028, 3.92, z + .058), (x + e * .045, 3.83, z + .078), (x + e * .045 + .028, 3.92, z + .058)], .006, ["#B23F2D", "#40608E", "#D9A24A"][(i * 2 + j) % 3], "cloth", 4)
    lt(a, [(.17, 0), (.21, .22), (.20, .46), (.18, .47), (.17, .40), (.01, .38)], 6.30, 1.05, D, "#7E654B", "wood", 12)      # 伞桶
    for i in range(6):
        t = i * TAU / 6
        c = ["#C4402F", "#40608E", "#6B4E78", "#4F7F6E", "#D9A24A", "#8E2F48"][i]
        p, q = A3(6.30 + .08 * cos(t), 1.05 + .08 * sin(t), D + .20), A3(6.30 + .20 * cos(t), 1.05 + .20 * sin(t), D + 1.05)
        tb(a, [p, p + (q - p) * .30, p + (q - p) * .9, q], [.012, .030, .042, .016], c, "cloth", 7)
        tb(a, [q, q + (q - p) * .10], .009, "#2E2622", n=4)
    solid(a, coll, "kasa", (6.30, 1.05, .5), (.5, .5, .9))
    for x, y, z, c, t in ((5.35, 3.35, 2.45, "#C4402F", (1.10, .2, 0)), (4.0, .3, 3.02, "#6B4E78", (pi - .25, .2, 0)), (5.5, 1.9, 2.98, "#D9A24A", (pi + .2, -.2, 0))):       # 撑开挂着的纸伞
        m = 14
        q = np.arange(m) * TAU / m
        V = [(0, 0, .20)] + [(.30 * cos(e), .30 * sin(e), .11) for e in q] + [(.58 * cos(e), .58 * sin(e), -.02 - .018 * (j % 2)) for j, e in enumerate(q)]
        P = K.Piece(V, [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)] + [(1 + j, 1 + m + j, 1 + m + (j + 1) % m, 1 + (j + 1) % m) for j in range(m)]).box_uv(r).turn(*t).move(x, y, z)
        a.put(P, "cloth", c, .02, k=np.r_[.6, np.tile([.92, 1.05], m)[:2 * m]], occ=.2)
        ring = K.Piece([(e_ * cos(e), e_ * sin(e), .06 - .10 * (e_ - .42)) for e_ in (.40, .46) for e in q], [(j, m + j, m + (j + 1) % m, (j + 1) % m) for j in range(m)] + [((j + 1) % m, m + (j + 1) % m, m + j, j) for j in range(m)]).box_uv(r).move(0, 0, .012).turn(*t).move(x, y, z)
        a.put(ring, "cloth", "#F1E6CC", 0, occ=.2)
        with a.at((x, y, z), R=K.rot(*t)):
            tb(a, [(0, 0, -.55), (0, 0, .24)], .012, "#3A2B24", n=5)
    # ---- 座敷：几帐后面更衣，镜台，屏风
    for i in range(3):                                                            # 几帐
        y = -2.75 + .80 * i
        p = K.sheet(lambda u, v, y=y, i=i: np.stack([np.full(len(u), -3.55) + .035 * np.sin(u * 15 + i), y + (u - .5) * .74, .56 + 1.42 * (1 - v)], 1), 8, 3, .74, 1.4)
        for q in (p, K.Piece(p.V + [-.004, 0, 0], [f[::-1] for f in p.F])):
            a.put(q, "cloth", ["#C9A7B0", "#D9C39A", "#A9B8A6"][i], .02, smooth=True, occ=.25)
    tb(a, [(-3.55, -3.18, 1.99), (-3.55, -.72, 1.99)], .018, "#2E2622")
    for y in (-3.15, -.75):
        tb(a, [(-3.55, y, .515), (-3.55, y, 2.02)], .020, "#2E2622")
    solid(a, coll, "kicho", (-3.55, -1.95, 1.25), (.14, 2.45, 1.45))
    tansu(a, coll, -6.55, -5.35, 3.70, 4.16, .515, .62, 2, 2, "#7A3A2E")            # 镜台
    lt(a, [(.004, 0), (.25, 0), (.27, .012), (.27, .03), (.004, .032)], -5.95, 3.96, 1.50, "#A9C3C9", "glaze", 16, tilt=(pi / 2, 0, 0))
    a.put(K.lathe([(.262, -.02), (.30, -.012), (.30, .035), (.262, .035)], 16).turn(pi / 2, 0, 0).move(-5.95, 3.96, 1.50), "wood", "#5B2E26", 0, smooth=True)
    for e in SIDES:
        tb(a, [(-5.95 + e * .32, 3.96, 1.13), (-5.95 + e * .32, 3.96, 1.52)], .018, "#5B2E26")
    zabuton(a, -5.95, 3.10, .515, "#A83A30")
    byobu(a, coll, -5.05, 3.98, .515, -.05, 4, .48, 1.30, "#DCC27A", "aki")
    zs = rack(a, coll, -6.60, -6.15, .10, 2.10, .515, 1.35, 4, tag="tato")         # 叠好的和服
    for i, z in enumerate(zs):
        for j in range(4):
            for q in range(3):
                bx(a, -6.56, -6.19, .20 + .49 * j, .56 + .49 * j, z + .052 * q, z + .052 * q + .048, ["#C8473C", "#E9DDC2", "#40608E", "#D9A24A", "#6B4E78", "#7F9A62", "#E3B9BE"][(i * 5 + j * 3 + q) % 7], "cloth", "b")
    kimono(a, -4.9, .55, .515, .0, 0, s=.98)
    solid(a, coll, "iko", (-4.9, .55, 1.3), (1.46, .30, 1.6))
    hung("ueya", ("yakuso", -.4, -2.4, 3.40, pi / 2, .9), ("yakuso", 1.9, -1.9, 3.40, pi / 2, .9))


def room_sato(a, coll):
    """碧龍庵：手打荞麦面。左手擀面台，右手小上がり矮桌，里头大锅和蒸笼。"""
    r, D = a.rng, .10
    # ---- 右手（+Y）：榻榻米小上がり两桌
    a.B(-2.15, 1.10, 1.18, 2.66, D, .40, "#6E5341", "wood", b=.012)
    for i in range(2):
        bx(a, -2.12 + 1.61 * i, -.53 + 1.61 * i, 1.24, 2.64, .40, .425, ["#A9A272", "#B3AA78"][i], "straw", "b")
        x = -1.33 + 1.61 * i
        desk(a, coll, x - .46, x + .46, 1.68, 2.26, .425, .32, "#8A6340", tag="zen")
        for u, v in ((-.24, -.12), (.24, .12)):                                    # 一屉荞麦、蘸汁、葱碟、筷子
            z = .745
            bx(a, x + u - .13, x + u + .13, 1.97 + v - .085, 1.97 + v + .085, z, z + .035, "#7E2E28", "glaze")
            for q in range(5):
                P = [(x + u - .10 + .05 * q + .016 * cos(t), 1.97 + v + .055 * sin(t), z + .046 + .006 * sin(3 * t + q)) for t in np.arange(9) * TAU / 8]
                tb(a, P, .008, ["#A08E74", "#B3A084"][q % 2], "straw", 3, caps=False)
            lt(a, [(.022, 0), (.038, .025), (.040, .05), (.034, .046), (.004, .036)], x + u + .17 * (1 if u < 0 else -1), 1.97 + v + .02, z, "#3E4A5C", n=8)
        for y, c in ((1.42, "#40608E"), (2.50, "#8C3F38")):
            zabuton(a, x, y, .425, c, .20)
        mark(a, coll, "seat", (x, 1.42, .495), pi, n=1, high=.10)
    solid(a, coll, "koagari", (-.52, 1.92, .25), (3.25, 1.48, .30))
    # ---- 左手（−Y）：擀面台
    desk(a, coll, -2.05, .15, -2.62, -1.72, D, .74, "#B08A5E", .07, "uchidai")
    P = [(-1.05 + (.52 + .02 * sin(5 * t)) * cos(t), -2.17 + (.36 + .015 * cos(4 * t)) * sin(t)) for t in np.arange(18) * TAU / 18]
    a.put(K.Piece([(u, v, D + .752) for u, v in P], [tuple(range(18))]).box_uv(r), "paper", "#CDBB98", 0, occ=.2)
    for i, (y, l) in enumerate(((-2.02, .62), (-1.86, .70), (-1.79, .66))):          # 擀面杖
        tb(a, [(-1.70 + .05 * i, y, D + .775), (-1.70 + .05 * i + 2 * l * .72, y + .03, D + .775)], .017, "#C9A56E", n=7)
    bx(a, -.42, -.02, -2.52, -2.30, D + .74, D + .80, "#A47C56")                    # 案板、刀、切好的面
    for i in range(11):
        bx(a, -.40 + .016 * i, -.392 + .016 * i, -2.49, -2.34, D + .80, D + .825, ["#A08E74", "#B3A084"][i % 2], "paper", "b")
    P = [(-.16, -2.50), (.10, -2.50), (.10, -2.33), (-.05, -2.30), (-.16, -2.33)]
    a.put(K.Piece([(u, v, D + .835) for u, v in P] + [(u, v, D + .829) for u, v in P], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)]).box_uv(r), "iron", "#A8AAA6", 0)
    bx(a, .10, .24, -2.44, -2.39, D + .825, D + .85, "#3A2B24")
    lt(a, [(.12, 0), (.24, .05), (.30, .13), (.31, .145), (.28, .13), (.22, .07), (.004, .05)], -1.72, -2.30, D + .74, "#8E2F28", "glaze", 16)       # こね鉢
    lt(a, [(.21, .072), (.12, .10), (.004, .115)], -1.72, -2.30, D + .74, "#E9E2D2", "paper", 10)
    solid(a, coll, "uchidai", (-1.72, -2.30, D + .85), (.6, .6, .3))
    # ---- 里头：灶、大锅、蒸笼；碗架；菜单木牌
    a.B(2.10, 3.24, -1.05, .95, D, .80, "#9C9284", "mud", b=.04)
    for y, k in ((-.52, 1), (.42, 0)):
        lt(a, [(.27, 0), (.31, .06), (.38, .08), (.38, .11), (.30, .12), (.29, .20), (.27, .20), (.26, .10), (.004, .09)], 2.66, y, .80, "#3A3735", "iron", 16)
        bx(a, 2.07, 2.12, y - .18, y + .18, .18, .46, "#2B2320", "dark", "r")
        lt(a, [(.10, 0), (.11, .03), (.03, .09)], 2.10, y, .19, "#E8622E", "fire", 7)
        if k:
            lt(a, [(.29, 0), (.29, .05), (.004, .055)], 2.66, y, 1.0, "#A98A66", "wood", 14)
            bx(a, 2.62, 2.70, y - .20, y + .20, 1.05, 1.10, OLDW[0])
        else:
            for q in range(3):
                bx(a, 2.44, 2.88, y - .22, y + .22, 1.0 + .13 * q, 1.115 + .13 * q, "#B8966A")
                bx(a, 2.46, 2.86, y - .20, y + .20, 1.115 + .13 * q, 1.118 + .13 * q, "#8E7350", s="b")
    solid(a, coll, "kama", (2.67, -.05, .7), (1.2, 2.1, 1.3))
    mark(a, coll, "lantern", (1.85, -.05, .80), 0, reach=3.4, always=1)
    with a.at((3.26, 0, 0), yaw=-pi / 2):
        for z in (1.62, 1.98):                                                     # 碗架
            bx(a, -1.05, 1.05, -.26, 0, z, z + .03, "#8E7053")
        for i in range(9):
            for z, h in ((1.65, 3), (2.01, 2)):
                for q in range(h):
                    lt(a, [(.035, 0), (.070, .035), (.075, .055), (.004, .03)], -.92 + .23 * i, -.13, z + .035 * q, ["#3E4A5C", "#8E2F28", "#D8CCAE"][(i + (z > 1.8)) % 3], n=8)
        fudaban(a, 0, 2.62, 1.4, .30, "本日の蕎麦粉 八ヶ岳", 0, y=-.05)
    with a.at((.4, -2.65, 0), yaw=pi):                                              # 菜单：一排竖木牌
        bx(a, -1.0, 1.55, -.05, 0, 2.30, 2.34, OLDD[0])
        for i, t in enumerate(("もりそば", "ざるそば", "天ぷら", "とろろ", "山菜", "鴨南蛮", "甘酒")):
            x = -.85 + .37 * i
            bx(a, x - .085, x + .085, -.035, -.012, 1.52, 2.28, "#D8C39A")
            words(a, t, (x, 1.90), .135 if len(t) > 4 else .15, "#33291F", y=-.041, vert=True, gap=1.04)
    for i, x in enumerate((.55, .82, 1.09, 1.36)):                                 # 酒瓶
        lt(a, [(.05, 0), (.055, .02), (.055, .20), (.02, .27), (.018, .34), (.022, .35), (.004, .36)], x, -2.52, D + 1.0, ["#3E5A44", "#6B4A2E", "#2F4A5E", "#3E5A44"][i], n=9)
    desk(a, coll, .42, 1.55, -2.66, -2.36, D, 1.0, "#7E654B", tag="sakadai")
    lt(a, [(.17, 0), (.20, .10), (.20, .34), (.17, .36), (.16, .30), (.01, .28)], 1.0, -2.0, D, "#B8966A", "wood", 11)
    solid(a, coll, "oke", (1.0, -2.0, .28), (.42, .42, .38))
    hung("sato", ("tamanegi", 1.2, 1.5, 2.62, 0, .8), ("yakuso", 1.2, -1.3, 2.62, 0, .85), ("kibi", -1.2, 1.4, 2.62, 0, .8), ("yakuso", -1.2, -1.2, 2.62, 0, .8))


def room_kaori(a, coll):
    """香房しずく：陈列柜里的香炉、手工线香、一角在抄和纸。"""
    r, D = a.rng, .10
    zs = rack(a, coll, -2.10, .70, 2.28, 2.62, D, 1.75, 4, tag="koro")               # 右手（+Y）：香炉架
    for i, z in enumerate(zs):
        for j in range(8):
            keep("kaori", ("koro", "koro", "tsubo")[int(r.integers(3))], -1.95 + .36 * j + r.normal(0, .02), 2.45, z, pi + r.normal(0, .3), r.uniform(.8, 1.1))
    with a.at((-.7, 2.66, 0)):
        fudaban(a, 0, 2.10, 1.2, .26, "香炉いろいろ", 1)
    # ---- 正中：做香的台子
    with a.at((-.55, 0, 0)):
        desk(a, coll, -1.30, .55, -.42, .38, D, .72, "#8E6F52", tag="kodai")
        z = D + .72
        for i, c in enumerate(("#8E5E3C", "#C9A24A", "#6E7F4E", "#7A3A2E", "#B8A88C")):  # 香粉碗
            x, y = -1.10 + .22 * i, .20
            lt(a, [(.03, 0), (.065, .025), (.072, .045), (.062, .04), (.05, .035)], x, y, z, "#E3DAC6", n=9)
            lt(a, [(.056, .036), (.03, .050), (.004, .058)], x, y, z, c, "soil", 8)
        lt(a, [(.05, 0), (.075, .04), (.08, .07), (.066, .066), (.004, .03)], .32, .16, z, "#4C4A46", n=10)
        tb(a, [(.32, .16, z + .05), (.40, .22, z + .20)], [.018, .012], "#A98A66")
        for i in range(3):                                                            # 晾线香的木框
            x0 = -1.18 + .56 * i
            bx(a, x0, x0 + .48, -.36, -.02, z, z + .015, "#D3BE97")
            for q in range(19):
                u = x0 + .03 + .0235 * q
                tb(a, [(u, -.34, z + .019), (u, -.04, z + .019)], .0036, ["#7A5A3E", "#6E7F4E", "#8E4A3E"][i], "soil", 3)
        lt(a, [(.15, 0), (.16, .02), (.16, .38), (.004, .40)], 1.02, -.02, D, "#8A6E52", "wood", 10)
        solid(a, coll, "isu", (1.02, -.02, .28), (.36, .36, .38))
    # ---- 左手（−Y）：抄纸的水槽、压纸石、晾纸板
    a.B(-2.10, -.30, -2.62, -1.78, .32, .78, "#8A6A4A", "wood", b=.012)
    quad(a, [(-2.04, -2.56, .745), (-.36, -2.56, .745), (-.36, -1.84, .745), (-2.04, -1.84, .745)], "glaze", "#C9D6CE", 0, occ=.15)
    for x in (-1.95, -.45):
        bx(a, x - .06, x + .06, -2.55, -1.85, D, .32, OLDD[1])
    for y in (-2.60, -1.80):
        bx(a, -2.10, -.30, y - .02, y + .02, .745, .80, "#7A5C40")
    with a.at((-1.20, -2.18, .80), R=K.rot(.16, 0, 0)):                            # 竹帘抄出来的一张湿纸
        for u in (-.42, .42):
            bx(a, u - .015, u + .015, -.30, .30, 0, .04, "#A98A66")
        for v in (-.30, .30):
            bx(a, -.43, .43, v - .015, v + .015, 0, .04, "#A98A66")
        quad(a, [(-.40, -.28, .022), (.40, -.28, .022), (.40, .28, .022), (-.40, .28, .022)], "paper", "#EFE9DA", 0, occ=.1)
    solid(a, coll, "sukifune", (-1.20, -2.20, .5), (1.9, .95, .9))
    for i in range(4):                                                            # 靠墙晾着的纸板
        x = .10 + .54 * i
        with a.at((x, -2.44, D), R=K.rot(-.10, 0, 0)):
            bx(a, -.23, .23, -.0, .025, 0, 1.55, "#B8966A")
            quad(a, [(.20, .028, .16), (-.20, .028, .16), (-.20, .028, 1.45), (.20, .028, 1.45)], "paper", ["#F3EEE0", "#E9DCC0", "#D9C2B8", "#C9D3C4"][i], 0, occ=.1)
            for q in range(5):
                u, v = r.uniform(-.13, .13), r.uniform(.3, 1.3)
                BA.leaves(a, np.tile(A3(u, .034, v), (3, 1)), np.column_stack([r.normal(0, 1, 3), np.zeros(3), r.normal(0, 1, 3)]), .08, .035, BA.shades_of(r, ("#C9603A", "#8E9A55", "#B5483E"), 3), nrm=np.tile(A3(0, 1, 0), (3, 1)), sway=0)
    solid(a, coll, "kamiita", (.92, -2.50, .85), (2.2, .32, 1.5))
    # ---- 里头：账台、抽屉柜、和纸灯
    with a.at((3.24, .9, 0), yaw=-pi / 2):
        tansu(a, coll, -.95, .95, -.46, 0, D, 1.62, 6, 6, "#5A4131")
    a.B(1.75, 2.25, -1.55, .55, D, .88, "#6E5341", "wood")
    bx(a, 1.68, 2.32, -1.62, .62, .88, .93, "#8A6B50")
    solid(a, coll, "chodai", (2.0, -.5, .55), (.70, 2.3, .95))
    keep("kaori", "koro", 2.0, .30, .93, 1.2, 1.35)
    for i, c in enumerate(("#7A5A3E", "#6E7F4E", "#8E4A3E", "#46546A")):            # 盒装线香
        bx(a, 1.80 + .11 * i, 1.89 + .11 * i, -1.45, -1.15, .93, .965, c, "paper", "b")
    for i, (x, y, z, h) in enumerate(((2.45, -2.15, D, .95), (2.92, -1.75, D, .62), (2.95, -2.40, D, 1.25))):         # 和纸落地灯
        n = 9
        p = K.lathe([(.10 + .045 * math.sin(pi * t) * (1 + .3 * math.sin(9 * t)), h * t + .05) for t in np.linspace(0, 1, n)], 10)
        a.put(p.move(x, y, z), "lamp", ["#F6E8C8", "#F3D9C0", "#EFE3CC"][i], 0, smooth=True, k=np.repeat(1 - .08 * (np.arange(n) % 2), 10))
        lt(a, [(.13, 0), (.13, .05), (.004, .05)], x, y, z, "#3A2B24", "wood", 10)
        solid(a, coll, "akari", (x, y, z + h / 2), (.28, .28, h))
    mark(a, coll, "lantern", (2.72, -2.05, .95), 0, reach=3.6, always=1)
    for i in range(6):                                                            # 梁上晾着染好的纸
        x = -2.0 + .46 * i
        c = ["#40608E", "#E9DDC2", "#C98A7A", "#7F9A62", "#E9DDC2", "#6B4E78"][i]
        p = K.sheet(lambda u, v, x=x, i=i: np.stack([x + (u - .5) * .36, 1.55 + .05 * np.sin(u * 5 + i) * v, 2.60 - .62 * v], 1), 4, 3, .36, .62, flip=True)
        a.put(p, "cloth", c, .02, smooth=True, occ=.2)
    tb(a, [(-2.3, 1.55, 2.61), (.7, 1.55, 2.61)], .010, "#A3905F")
    hung("kaori", ("yakuso", 1.2, 1.6, 2.62, 0, .85), ("yakuso", 1.2, -1.2, 2.62, 0, .8))


def room_hana(a, coll):
    """陶房つちや：辘轳、素坯架、釉料桶、窑口。"""
    r, D = a.rng, .10
    for x, y, h in ((-1.55, -1.75, .24), (.05, -1.75, .30)):                        # 两台辘轳，边上坐凳
        a.B(x - .42, x + .42, y - .36, y + .36, D, D + .42, "#7E654B", "wood", b=.014)
        lt(a, [(.05, 0), (.05, .05), (.24, .06), (.25, .075), (.25, .095), (.004, .10)], x, y, D + .42, "#A9A39A", "step", 18)
        lt(a, [(.055, 0), (.09, h * .22), (.115, h * .55), (.095, h * .85), (.10, h), (.085, h * .98), (.075, h * .7), (.004, h * .45)], x, y, D + .52, "#9C7F64", "soil", 16)
        lt(a, [(.055, 0), (.085, .06), (.08, .09), (.07, .085), (.004, .05)], x + .32, y + .24, D + .42, "#8E8A80", n=9)
        lt(a, [(.15, 0), (.16, .02), (.16, .36), (.004, .38)], x, y + .72, D, "#8A6E52", "wood", 10)
        solid(a, coll, "rokuro", (x, y, .4), (.86, .74, .7))
        solid(a, coll, "isu", (x, y + .72, .28), (.34, .34, .36))
        mark(a, coll, "seat", (x, y + .72, D + .38), 0, n=1, high=.40)
    # ---- 右手（+Y）：素坯架，一层层没上釉的坯
    for x0, x1 in ((-2.15, -.45), (-.25, 1.45)):
        for i, z in enumerate(rack(a, coll, x0, x1, 2.10, 2.62, D, 1.85, 5, c=["#9C8262", "#8A7256"], tag="kijidana")):
            n = 7 if i % 2 else 6
            for j in range(n):
                for y in (2.24, 2.47):
                    if r.random() < .90:
                        keep("hana", ("kiji_wan", "kiji_tsubo", "kiji_sara")[(i + j // 3) % 3], x0 + .13 + (x1 - x0 - .26) * j / (n - 1), y, z, r.uniform(0, 6), r.uniform(.85, 1.1))
    # ---- 里头：窑
    with a.at((2.48, .55, 0), yaw=-pi / 2):                                        # 局部 −Y 朝铺子里
        a.B(-1.0, 1.0, -.10, .72, D, .42, "#8E7F70", "mud", b=.03)
        n = 13
        t = np.linspace(0, pi, n)
        arch = lambda R_, y: [(R_ * cos(q), y, .42 + R_ * 1.02 * sin(q)) for q in t]
        rows = [arch(.92, .74), arch(.94, .30), arch(.92, -.06), arch(.86, -.10), arch(.44, -.10), arch(.40, -.04), arch(.38, .38)]
        V = np.concatenate(rows)
        F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(6) for i in range(n - 1)]
        N = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][3]] - V[F[0][0]])
        F = F if N @ A3(1, 0, .2) > 0 else [f[::-1] for f in F]
        c = mix(np.tile(K.srgb("#A8674A"), (len(V), 1)), "#7A4A38", np.clip(.5 + 1.4 * nz(V[:, 0] * 2, V[:, 2] * 2 + V[:, 1], 1.0, 67), 0, 1))
        c[4 * n:] *= .55
        a.paint(K.Piece(V, F).box_uv(r), c, "mud", smooth=False, occ=.5)
        for i in range(n - 1):                                                     # 拱口一圈砖缝
            q = (t[i] + t[i + 1]) / 2
            o = A3(cos(q), 0, sin(q))
            PG.bar(a, r, A3(0, -.13, .42) + o * .47, A3(0, -.13, .42) + o * .68, .10, .06, ["#B4745A", "#9C5E46", "#C08468"], "mud", up=(0, -1, 0), lite=True)
        quad(a, [(-.38, .38, .42), (.38, .38, .42), (.38, .38, .82), (-.38, .38, .82)], "fire", "#FF9A44", 0, occ=0)
        for i in range(5):
            x = -.26 + .13 * i
            tb(a, [(x, .30, .45), (x + r.normal(0, .05), -.02, .47)], .036, "#3A2B24", "bark")
            h = r.uniform(.14, .28)
            a.put(K.Piece([(x - .05, .16, .46), (x + .05, .16, .46), (x + .035, .15, .46 + h * .5), (x, .15, .46 + h), (x - .04, .15, .46 + h * .45)], [(0, 1, 2, 3, 4)]).box_uv(), "fire", ["#FFD27A", "#FFB24A"][i % 2], 0, occ=0)
        a.B(-.20, .20, .28, .62, 1.34, 3.6, "#8E5E48", "mud", b=.02)
        solid(a, coll, "kama", (0, .30, .8), (2.0, .95, 1.5))
        mark(a, coll, "lantern", (0, -.38, .85), 0, reach=4.2, always=1)
    # ---- 釉料桶、陶土块、工具板
    for i, (x, y, c) in enumerate(((1.15, -2.42, "#5F7F86"), (1.58, -2.44, "#8E9A6A"), (2.02, -2.40, "#6B3A2C"), (1.36, -2.02, "#D8CCAE"), (1.82, -2.00, "#3E4A5C"))):
        lt(a, [(.15, 0), (.18, .10), (.18, .32), (.165, .335), (.155, .27)], x, y, D, "#8E8A80" if i % 2 else "#A98A66", "glaze" if i % 2 else "wood", 11)
        lt(a, [(.157, .27), (.004, .272)], x, y, D, c, "glaze", 11)
        solid(a, coll, "yuyaku", (x, y, .28), (.38, .38, .36))
    tb(a, [(1.36, -2.02, .32), (1.44, -1.94, .80)], .012, "#C2AA72")
    for i in range(6):                                                            # 包着的陶土
        x, y, z = 2.62 + .32 * (i % 2), -2.38 + .30 * (i % 4 // 2), D + .20 * (i // 4)
        a.B(x - .15, x + .15, y - .13, y + .13, z, z + .19, ["#A08468", "#8E745C"][i % 2], "soil", b=.03)
    solid(a, coll, "tsuchi", (2.78, -2.22, .3), (.72, .72, .45))
    with a.at((-.75, -2.65, 0), yaw=pi):
        bx(a, -1.2, 1.2, -.03, 0, 1.35, 2.05, "#8A7258")
        for i in range(11):
            x = -1.08 + .216 * i
            h = r.uniform(.20, .38)
            tb(a, [(x, -.05, 1.95 - h), (x, -.05, 1.95)], .009, "#A98A66", n=4)
            if i % 3 == 0:
                lt(a, [(.004, -.05), (.022, -.02), (.016, .02), (.006, .03)], x, -.05, 1.92 - h, "#3A2B24", "bark", 6)
            elif i % 3 == 1:
                bx(a, x - .022, x + .022, -.056, -.046, 1.88 - h, 1.96 - h, "#7E7A74", "iron")
            else:
                a.put(K.lathe([(.022, -.004), (.030, 0), (.022, .004)], 9).turn(pi / 2, 0, 0).move(x, -.05, 1.92 - h), "iron", "#7E7A74", 0)
        fudaban(a, 0, 2.62, 1.3, .28, "ろくろ体験", 0, y=-.05)
    # ---- 门边：成品台
    desk(a, coll, -3.00, -2.45, .95, 2.62, D, .58, "#8A6E52", tag="seihin")
    for i in range(10):
        keep("hana", ("tsubo", "sara", "koro")[i % 3], -2.86 + .27 * (i % 2), 1.10 + .33 * (i // 2), D + .58, r.uniform(-.4, .4) - pi / 2, r.uniform(.8, 1.15))
    hung("hana", ("yakuso", -1.2, 1.2, 2.62, 0, .8), ("kibi", 1.2, -1.2, 2.62, 0, .8))


ROOMS = dict(ohya=room_ohya, kura=room_kura, ueya=room_ueya, sato=room_sato, kaori=room_kaori, hana=room_hana)


def rooms(coll):
    out = []
    for i, (name, fn) in enumerate(ROOMS.items()):
        if PART and "rooms" not in PART and "room_" + name not in PART:
            continue
        a = W.Asm("ROOM_" + name, 1640 + i)
        with at_house(a, name=name):
            fn(a, coll)
        out.append(a.close(coll, occ=.45))
    return out


def works(coll):
    """桥、牌、票屋、水车、望楼、田里的东西。"""
    a = W.Asm("WORKS_nenba", 1621)
    r, seen = a.rng, [0]

    def tally(k):
        print("      %-8s %5d 面 %6d 角" % (k, a.tris - seen[0], sum(len(q) for q in a.L) - seen[-1] if len(seen) > 1 else sum(len(q) for q in a.L)), flush=True)
        seen[:] = [a.tris, sum(len(q) for q in a.L)]
    with a.at((5.6, -32.6, PLAZA)):
        ticket(a, coll)
    tally("票屋")
    # ---- 村名石
    with a.at((-5.2, -31.6, PLAZA), yaw=-.12):
        a.put(SH.block(r, 2.5, 1.3, .55, .06, .02).move(0, 0, .02), "rock", "#8D8C82", .02)
        q = [(-.95, .26), (.98, .26), (1.06, .85), (.78, 1.62), (.12, 1.90), (-.60, 1.78), (-1.08, 1.05)]
        V = [(x, y, z) for y in (-.24, .22) for x, z in q]
        a.put(K.Piece(V, SH.orient(V, [tuple(range(7)), tuple(range(7, 14))] + [(j, (j + 1) % 7, 7 + (j + 1) % 7, 7 + j) for j in range(7)]), [0, 0] + [.6] * 7).box_uv(r), "rock", "#767B7C", 0)
        words(a, "根場", (0, 1.22), .52, "#EFEDE2", y=-.250, gap=1.2)
        words(a, "西湖いやしの里", (0, .62), .17, "#EFEDE2", y=-.250)
        solid(a, coll, "monument", (0, 0, .95), (2.4, 1.2, 1.9))
    with a.at((9.6, -30.4, PLAZA), yaw=.10):
        dragon_sign(a, coll)
    tally("石碑招牌")
    # ---- 案内图
    with a.at((-9.0, -30.6, PLAZA), yaw=-.18):
        for x in (-1.15, 1.15):
            PG.bar(a, r, (x, 0, -.3), (x, 0, 2.15), .13, .13, OLDW, "wood", up=(0, -1, 0), bevel=.014)
        a.B(-1.08, 1.08, -.06, .0, .78, 1.92, "#D9CDAF", "wood", b=.012)
        for s in SIDES:
            V = [(-1.45, s * .40, 2.16), (1.45, s * .40, 2.16), (1.45, 0, 2.42), (-1.45, 0, 2.42)]
            a.put(K.Piece(V + [(x, y, z - .05) for x, y, z in V], SH.orient(np.array(V + [(x, y, z - .05) for x, y, z in V]), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (0, 3, 7, 4)], (0, s * .15, 2.2))).box_uv(r), "bark", "#6B5B4A", .02)
        k = 1.0 / 48
        pic = lambda P, c, y=-.064: a.put(K.Piece([(u * k * 1.0, y, 1.32 + v * k * .52 / .52 * .62) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
        pic(rect(-47, 47, -30, 26), "#A9BF7E")
        L = flat_line(MAIN)[0][:, :2] * [1, .78]
        for p, q in zip(L[:-4:4], L[4::4]):
            d = unit(q - p)
            o = np.array([-d[1], d[0]]) * .9
            pic(BA.ccw(np.array([p - o, q - o, q + o, p + o])), "#E9DDC0", -.066)
        pic(BA.ccw(POND[::3] * [1, .78]), "#6FA6B8", -.067)
        for nm, kd, x, y, z, yaw, _ in HOUSES:
            hx, hy = HALF[kd]
            pic(BA.ccw(turned(rect(-hx * .8, hx * .8, -hy * .8, hy * .8), x, y * .78, yaw)), "#7A5E46", -.068)
        words(a, "根場 案内図", (0, 1.80), .13, "#3A2F27", y=-.066)
        solid(a, coll, "map", (0, 0, 1.1), (2.5, .3, 2.2))
    with a.at((*TOWER, PLAZA), yaw=.12):
        fire_tower(a, coll)
    tally("地图望楼")
    mill(a, coll)
    tally("水车")
    # ---- 桥
    W.arch_bridge(a, coll, (4.05, -15.86), (.92, -15.06), 1.5, .20, z0=-5.86, tag="hashi", h=.72, head=-5.3)
    for i in range(5):                                                            # 池子出口上的石板桥
        a.put(W.stub(r, .52, 1.45, .20, .03).move(3.66 + .53 * i, 3.46, -.60), "step", SLAB[i], .03)
    deck(a, coll, "ishibashi", [[(3.2, 2.7, -.50), (3.2, 4.2, -.50)], [(6.2, 2.7, -.50), (6.2, 4.2, -.50)]])
    # ---- 高台边的圆木栏
    zf = lambda x, y: gz(x, y)
    for P in ([(-1.6, 3.0), (.8, 2.92), (3.3, 2.9)], [(6.2, 2.86), (7.4, 2.88)], [(-4.3, 27.05), (-1.5, 27.05)], [(2.6, 27.0), (4.0, 27.0)], [(5.5, 27.0), (6.6, 27.2)], [(-10.6, 1.0), (-15.5, 1.0), (-20.4, 1.0)], [(10.2, -13.0), (18, -12.95), (26.5, -12.9)], [(-8.4, -26.1), (-13, -26.15), (-18.8, -26.1)]):
        W.logs(a, coll, "saku", P, zf, .80, 1.7, rails=2, over=.05)
    tally("桥栏")
    # ---- 指路牌
    for x, y, yaw, it in ((-5.3, -21.3, .3, [("囲炉裏の家", -1), ("水車", 1)]), (-.7, -14.2, -.2, [("茜や", 1), ("火の見櫓", -1)]), (-7.0, 15.7, .2, [("養蚕の家", -1), ("展望台", 1)]), (2.7, 21.4, 0, [("香房", 1), ("展望台", 1)])):
        W.signpost(a, coll, x, y, gz(x, y), it, yaw, 1.95)
    tally("路牌")
    # ---- 菜地：稻草人；晒稻草的横架
    scarecrow(a, coll, -33.2, 4.4, gz(-33.2, 4.4), .4, "#4F6A8A")
    scarecrow(a, coll, -39.4, 1.0, gz(-39.4, 1.0), -.5, "#9A4C3E", "#B79A60")
    scarecrow(a, coll, 7.9, -7.4, gz(7.9, -7.4), 1.2, "#6E7F4E")
    haza(a, coll, -36.0, 9.3, .02)
    haza(a, coll, 37.8, 9.4, .10, 5.0)
    scarecrow(a, coll, 40.2, 5.4, gz(40.2, 5.4), -.8, "#C9A24A")
    tally("稻草人")
    # ---- 大八车、梯子、自行车、消火栓箱、分类垃圾桶
    with a.at((15.4, -30.6, PLAZA), yaw=.5):
        for y in (-.42, .42):
            PG.bar(a, r, (-1.0, y, .62), (1.55, y, .56), .07, .09, OLDW, "wood", lite=True)
        PG.bar(a, r, (1.52, -.42, .56), (1.52, .42, .56), .05, .05, OLDW, "wood", lite=True)
        for x in np.arange(-.95, .75, .21):
            a.b(x, x + .19, -.44, .44, .665, .69, OLDW[int(r.integers(3))], "wood", skip="b")
        for y in (-.56, .56):
            for i in range(14):
                t0, t1 = i * TAU / 14, (i + 1) * TAU / 14
                PG.bar(a, r, (.50 * cos(t0), y, .52 + .50 * sin(t0)), (.50 * cos(t1), y, .52 + .50 * sin(t1)), .05, .07, OLDD, "wood", up=(cos(t0), 0, sin(t0)), lite=True)
            for i in range(7):
                t = i * TAU / 7
                PG.bar(a, r, (0, y, .52), (.47 * cos(t), y, .52 + .47 * sin(t)), .035, .035, OLDW, "wood", up=(0, 1, 0), lite=True)
        a.put(K.tube([(0, -.62, .52), (0, .62, .52)], .05, 6), "wood", OLDD[0], 0)
        for x, y, s in ((-.6, -.15, .30), (-.1, .16, .34), (.35, -.1, .28)):
            a.put(K.tube([(x, y - .30, .69 + s * .5), (x, y + .30, .69 + s * .5)], s * .55, 9, r, .04), "straw", "#CDB57A", .04, smooth=True)
        solid(a, coll, "cart", (.1, 0, .55), (2.4, 1.3, 1.0))
    for nm, x, y, yaw in (("soba", -6.30, -1.2, -pi / 2), ("kura", 5.4, 5.45, pi)):
        with at_house(a, name=nm):                                                # 靠着屋檐的木梯
            with a.at((x, y, 0), yaw=yaw):
                for u in (-.21, .21):
                    a.put(K.tube([(u, -.42, .0), (u * .92, -.02, 3.10)], .034, 5, r, .02), "wood", "#8F7B5E", .03, smooth=True)
                for i in range(9):
                    z = .30 + .30 * i
                    a.put(K.tube([(-.21, -.42 + .40 * z / 3.10, z), (.21, -.42 + .40 * z / 3.10, z)], .017, 4, caps=False), "wood", "#9C876A", .05)
                solid(a, coll, "ladder", (0, -.3, .8), (.5, .4, 1.6))
    with a.at((-13.2, -28.6, PLAZA), yaw=.1):                                     # 分类垃圾桶
        for x, c, t in ((-.62, "#5E7F62", "びん"), (0, "#55728E", "かん"), (.62, "#8E6E4E", "もえる")):
            a.B(x - .27, x + .27, -.26, .26, .04, .82, c, "wood", b=.02)
            a.b(x - .16, x + .16, -.275, -.255, .58, .70, "#24211F", "tone", skip="k")
            words(a, t, (x, .42), .10, "#F2EEE2", y=-.268)
            a.B(x - .29, x + .29, -.28, .28, .82, .87, OLDD[0], "wood", b=.012)
        solid(a, coll, "bin", (0, 0, .45), (1.95, .6, .9))
    with a.at((-6.4, -28.75, PLAZA)):                          # 消火栓
        a.B(-.30, .30, -.14, .14, .30, 1.10, "#B5382E", "iron", b=.015)
        for x in (-.22, .22):
            a.b(x - .03, x + .03, -.04, .04, -.3, .30, "#7E7A74", "iron")
        words(a, "消火栓", (0, .72), .16, "#F6F2E8", y=-.15)
        solid(a, coll, "hydrant", (0, 0, .6), (.62, .34, 1.1))
    tally("杂件")
    # ---- 野点伞和红毡长凳
    for x, y in ((-2.0, 31.3), (4.2, 31.8)):
        BA.parasol(a, x, y, 5.42, 1.30, 2.35)
        solid(a, coll, "kasa", (x, y, 6.4), (.16, .16, 2.0))
        for s in SIDES:
            with a.at((x, y + s * .95, 5.42), yaw=0 if s < 0 else pi):
                a.B(-.80, .80, -.22, .22, .38, .43, "#7A6048", "wood")
                a.b(-.74, .74, -.235, .235, .432, .445, "#B5342C", "cloth", skip="b")
                a.b(-.74, .74, -.24, -.225, .24, .44, "#B5342C", "cloth", skip="tb")
                for u in (-.62, .62):
                    a.b(u - .04, u + .04, -.17, .17, .0, .38, OLDD[1], "wood", skip="tb")
                solid(a, coll, "bench", (0, 0, .22), (1.6, .46, .44))
                mark(a, coll, "seat", (0, 0, .445), 0, n=2, high=.44)
    # ---- 观景台的山名牌
    with a.at((-3.6, 27.75, 5.4), yaw=pi):
        for x in (-.7, .7):
            PG.bar(a, r, (x, 0, -.2), (x, 0, .92), .08, .08, OLDW, "wood", up=(0, -1, 0), lite=True)
        a.put(K.Piece([(-.9, -.20, .86), (.9, -.20, .86), (.9, .16, 1.10), (-.9, .16, 1.10)], [(0, 1, 2, 3)]).box_uv(r), "wood", "#C9A878", .02)
        a.put(K.Piece([(-.9, -.20, .83), (.9, -.20, .83), (.9, .16, 1.07), (-.9, .16, 1.07)], [(3, 2, 1, 0)]).box_uv(r), "wood", "#8A6E52", .02)
        P = [(-.62, -.02), (-.30, .10), (-.10, .235), (-.03, .25), (.05, .25), (.12, .235), (.32, .10), (.64, -.02)]
        pt = lambda u, v, o=.006: (u, -.20 + .36 * (v + .10) / .46, .86 + .24 * (v + .10) / .46 + o)
        a.put(K.Piece([pt(*p) for p in P], [tuple(range(8))[::-1]]).box_uv(), "tone", "#5F7B9C", 0, occ=0)
        a.put(K.Piece([pt(*p, .009) for p in [(-.17, .185), (-.10, .235), (-.03, .25), (.05, .25), (.12, .235), (.19, .185), (.10, .20), (.03, .165), (-.06, .20)]], [tuple(range(9))[::-1]]).box_uv(), "tone", "#F4F4EE", 0, occ=0)
        solid(a, coll, "panel", (0, 0, .5), (1.8, .4, 1.0))
    tally("伞台")
    shop_goods(a, coll)
    tally("店面")
    # ---- 停车场：车位线、车挡、P 牌
    zp = lambda x, y: gz(x, y) + .012
    for i in range(8):
        x = -40.0 + 2.6 * i
        P = [(x, -36.4), (x + .12, -36.4), (x + .12, -31.6), (x, -31.6)]
        a.put(K.Piece([(u, v, zp(u, v)) for u, v in P], [(0, 1, 2, 3)]).box_uv(r), "white", "#E9E6DC", 0, occ=0)
        if i < 7:
            a.put(W.stub(r, 1.7, .16, .24, .03).turn(0, .088, 0).move(x + 1.36, -31.9, gz(x + 1.36, -31.9) + .06), "step", "#B7B3A8", .02)
            solid(a, coll, "stop", (x + 1.36, -31.9, gz(x + 1.36, -31.9) + .05), (1.7, .16, .2))
    with a.at((-21.8, -28.9, gz(-21.8, -28.9))):
        a.put(K.tube([(0, 0, -.3), (0, 0, 2.5)], .035, 7), "iron", "#8E9290", 0, smooth=True)
        a.B(-.32, .32, -.06, -.03, 1.85, 2.49, "#2F5E9E", "iron", b=.02)
        words(a, "P", (0, 2.17), .46, "#F6F6F2", y=-.066)
        solid(a, coll, "pole", (0, 0, 1.2), (.12, .12, 2.5))
    for x, y, w in ((0, -28.4, 2.6), (12.6, -33.2, 2.2)):                           # 横在路上的雨水沟盖
        with a.at((x, y, gz(x, y) + .014)):
            quad(a, [(-w / 2, -.16, 0), (w / 2, -.16, 0), (w / 2, .16, 0), (-w / 2, .16, 0)], "iron", "#2E2D2B", 0)
            for u in np.arange(-w / 2 + .05, w / 2, .085):
                a.b(u, u + .035, -.15, .15, .002, .014, "#6A6864", "iron", skip="b")
            for v in (-.18, .15):
                a.b(-w / 2 - .03, w / 2 + .03, v, v + .03, -.02, .018, "#7A7772", "iron", skip="b")
    with a.at((4.0, -35.2, PLAZA + .010)):                                        # 井盖
        a.put(K.lathe([(.34, -.02), (.33, .012), (.29, .012), (.285, .004), (.004, .006)], 18), "iron", "#6E6B66", 0, smooth=True)
        for i in range(6):
            t = i * TAU / 6
            a.b(.13 * cos(t) - .035, .13 * cos(t) + .035, .13 * sin(t) - .035, .13 * sin(t) + .035, .005, .013, "#7F7B75", "iron", skip="b")
    tally("停车")
    out = [a.close(coll, occ=.6)]
    wheel(coll)
    return out


# ============================================================================ 草木、小件的位置
SPOTS = [(-5.7, 12.9), (-5.2, 11.0), (-.4, 18.4), (.2, 16.6), (0, 30.6), (.2, -13.2)]          # 拍照的机位：镜头前不长高草


def clear(x, y, room=.35):
    """离路、院子、水、房子都有 room 米。"""
    q = arr2(x, y)
    if min(math.hypot(x - u, y - v) for u, v in SPOTS) < 1.7:
        return False
    for p in PT:
        if p.ground != "grass" and p.ground != "bed" and p.sd(q)[0] < room:
            return False
        if p.ground == "bed" and p.sd(q)[0] < room + .15:
            return False
    return min(float(sdf(q, P)[0]) for P in PLOT) > room


PLOT = []


def plants(coll, others):
    host = W.Asm("BED_sato", 1631)
    r = np.random.default_rng(163)
    PLOT.extend(plots())
    PLOT.extend(TILL)
    put = KIT.put
    # ---- 檐下挂着的柿子、玉米
    for nm, L in (("ohya", [(-5.85, 0), (-3.95, 1), (-2.05, 0), (1.75, 1)]), ("ueya", [(-5.85, 0), (1.75, 0)]), ("kura", [(-5.85, 1), (-3.95, 0), (-2.05, 1), (-.15, 0), (1.75, 1)])):
        for x, k in L:
            put(("kaki", "kibi")[k], *world(nm, x, -4.62, 2.36)[:3], world(nm, 0, 0)[3], .9)
    for nm in ("ori", "soba", "sue", "nishi"):
        for i, x in enumerate((-4.2, -2.6, -1.0, .6)):
            put(("kaki", "kibi")[(i + len(nm)) % 2], *world(nm, x, -3.88, 2.26)[:3], world(nm, 0, 0)[3], .82)
    SIZE = dict(maki=(1.9, .55, 1.1), kame=(.75, .75, .8), tenso=(.70, .70, .75), taru=(.5, .5, .52), nogu=(1.2, .5, 1.3))
    def place(nm, k, x, y, t=pi, q=1.0, z=None):
        """摆在某栋屋外：坐标、朝向都按那栋屋的。"""
        X_, Y_, Z_, yw = world(nm, x, y)
        z = max(Z_, gz(X_, Y_)) if z is None else Z_ + z
        if k in SIZE:                                                                # 占地的件：四角都得是平地，挨着石垣（墙脚从墙头线往外斜出六十来厘米）的就不摆
            w, d = SIZE[k][0] / 2, SIZE[k][1] / 2
            c, n = cos(yw + t), sin(yw + t)
            if max(abs(gz(X_ + u * c - v * n, Y_ + u * n + v * c) - z) for u in (-w, w) for v in (-d, d)) > .25 or near_wall(arr2(X_, Y_))[0] < d + .72:
                print("      %s 屋后放不下 %s" % (nm, k), flush=True)
                return
        put(k, X_, Y_, z, yw + t, q)
        if k in SIZE:
            W.solid(host, coll, k, (X_, Y_, z + SIZE[k][2] / 2), SIZE[k], yw + t)
    # ---- 后墙：柴垛、农具、晒着的竹筛、水缸、接雨水的桶，每家不一样
    for nm, L in (("ohya", [("maki", 3.4, 4.75), ("nogu", .0, 4.55), ("kame", -2.1, 4.95), ("zaru", -5.7, 4.40), ("tenso", 5.95, 5.38), ("taru", 1.9, 4.85)]), ("kura", [("maki", .0, 4.75), ("nogu", 4.55, 4.55), ("kame", 2.3, 4.95), ("zaru", 3.45, 4.40), ("tenso", -5.95, 5.38), ("kuwakago", -2.0, 4.85), ("kuwakago", -2.5, 5.0)]),
                  ("ueya", [("maki", -1.9, 4.75), ("nogu", .25, 4.55), ("zaru", 3.9, 4.40), ("zaru", -5.7, 4.40), ("tenso", 5.95, 5.38), ("kame", 2.1, 4.95)]), ("ori", [("maki", 2.7, 3.92), ("zaru", 1.4, 3.60), ("nogu", -4.4, 3.75), ("taru", .55, 3.95)]),
                  ("soba", [("maki", -4.2, 3.95), ("nogu", 2.7, 3.75), ("tenso", 4.4, 4.53), ("kame", .75, 4.10), ("zaru", 1.75, 3.60)]), ("sue", [("maki", 3.0, 3.95), ("nogu", -4.3, 3.75), ("kame", .75, 4.10), ("zaru", 1.55, 3.60)]), ("nishi", [("maki", 3.1, 3.95), ("zaru", 1.55, 3.60), ("tenso", -4.4, 4.53), ("nogu", -3.7 + .0, 3.75), ("kame", .7, 4.10)])):
        for k, x, y in L:
            place(nm, k, x, y)
    for nm in ("sato", "kaori", "hana"):                                             # 小店的背面在 +X 那头
        place(nm, "kame", 3.98, -1.75, pi / 2)
        place(nm, "nogu", 3.66, 1.95 if nm != "kaori" else -.2 + 2.2, pi / 2, .92)
        place(nm, "maki", 1.0, 3.25)
        place(nm, "zaru", -2.55, 3.06, pi)
    for nm, x, y, k in (("ohya", 5.9, -4.95, "taru"), ("ohya", -7.4, -1.0, "taru"), ("ueya", 6.2, -4.95, "taru"), ("kura", 5.8, -4.95, "taru"), ("kura", 5.1, -5.0, "kabocha"), ("ori", 4.3, -4.05, "kago"), ("ori", 3.9, -4.3, "kabocha"), ("ori", 4.6, -4.4, "kabocha"), ("soba", 4.6, -4.1, "taru"), ("sue", 4.4, -4.1, "taru"), ("sue", 3.8, -4.2, "kago"),
                        ("nishi", 4.4, -4.1, "taru"), ("nishi", 5.7, -.6, "kabocha"), ("sato", -3.9, 2.4, "kago"), ("hana", -4.0, -2.3, "taru"), ("kura", -7.35, 1.2, "nogu"), ("ohya", 7.35, 1.4, "zaru")):
        place(nm, k, x, y, r.uniform(0, 6) if k not in ("nogu", "zaru") else pi / 2 * (1 if x > 0 else -1) * -1)
    # ---- 晒柿子的架子、晾着的染布、猫和鸡的木牌
    for x, y, t in ((-20.9, 17.55, .02), (-30.3, -17.4, pi / 2 - .1), (23.6, 10.8, pi / 2)):
        put("hoshidana", x, y, None, t)
        W.solid(host, coll, "hoshi", (x, y, gz(x, y) + .95), (2.7, .8, 1.9), t)
    for x, y, t in ((24.6, -20.2, .22), (26.2, -29.6, -.15)):
        put("nuno", x, y, min(gz(x - 1.9, y), gz(x + 1.9, y)), t)
        for e in (-2.0, 2.0):
            W.solid(host, coll, "sao", (x + e * cos(t), y + e * sin(t), gz(x, y) + 1.1), (.14, .14, 2.4))
    for k, x, y, t in (("neko", -1.75, -22.4, .5), ("neko", -6.2, 7.6, .2), ("tori", -29.6, .6, 1.2), ("tori", 25.4, -12.2, -.3), ("neko", 20.6, -26.9, .4), ("tori", 31.8, 3.2, -.5), ("neko", 8.4, 17.0, .1)):
        put(k, x, y, None, t)
    # ---- 老屋顶上长出来的草和小树：檐口一带、屋脊边上最多
    for nm, n_, big in (("kura", 46, 7), ("ori", 26, 3), ("nishi", 22, 2), ("ohya", 16, 0), ("ueya", 14, 0), ("hana", 14, 2), ("sue", 10, 0)):
        q = next(h for h in HOUSES if h[0] == nm)
        K_, sp = roof_of(q[1], 1, 0), SPEC[q[1]]
        for i in range(n_ + big):
            zz = K_.ze + (K_.zr - K_.ze) * float(r.choice([r.uniform(.05, .34), r.uniform(.05, .9), r.uniform(.86, .95)]))
            xm = float(min(K_.Xof(zz, 0), K_.Xof(zz, 1))) - .9
            x_, sd = r.uniform(-xm, xm), r.choice([-1, 1])
            X_, Y_, Z_, yw = world(nm, x_, sd * (float(K_.Y(zz)) - .02), zz)
            if i < n_:
                put("tuft" if r.random() < .72 else "fern", X_, Y_, Z_ - .02, r.uniform(0, 6), r.uniform(.55, 1.15))
            else:
                put("shrub", X_, Y_, Z_ - .12, r.uniform(0, 6), r.uniform(.45, .80))
    q = next(h for h in HOUSES if h[0] == "sue")                                  # 芝棟：脊上一溜鸢尾
    for x_ in np.arange(-3.6, 3.7, .62):
        X_, Y_, Z_, yw = world("sue", x_, r.uniform(-.2, .2), SPEC["B"]["zr"] + .20)
        put("iris", X_, Y_, Z_, r.uniform(0, 6), r.uniform(.55, .8))
    # ---- 小店货架上的东西
    for q in range(2):
        for x in np.arange(1.60, 2.7, .26):
            X_, Y_, Z_, yw = world("hana", -3.4 + (-.90 + .34 * q), -x, .34 + .26 * q)
            put(("tsubo", "sara")[int(r.integers(2))], X_, Y_, Z_, yw + pi / 2 * 3, r.uniform(.7, 1.0))
    # ---- 柿子树、枫树
    for x, y, t, q in ((-7.0, -25.4, 0, 1.0), (10.8, -10.7, 2.0, 1.08), (-30.2, 9.0, 4.0, 1.0), (23.2, 4.6, 1.0, .95), (31.0, -19.6, 3.0, 1.0)):
        put("kakinoki", x, y, gz(x, y) - .05, t, q)
        W.solid(host, coll, "kaki", (x, y, gz(x, y) + 1.0), (.36, .36, 2.2))
    for x, y, t, q in ((-6.0, 2.0, 0, 1.05), (.5, -4.9, 1.0, .95), (6.8, 14.4, 2.0, 1.0), (-4.6, 23.8, 3.0, .9), (-24.4, -1.4, 4.0, 1.15), (-1.0, -19.0, 5.0, .85)):
        put("momiji", x, y, gz(x, y) - .05, t, q)
        W.solid(host, coll, "maple", (x, y, gz(x, y) + .9), (.24, .24, 1.8))
    # ---- 行灯
    for x, y in ((-1.9, -31.0), (1.9, -31.0), (-4.7, -26.2), (-1.7, -20.6), (-5.0, -17.2), (-1.5, -12.6), (-4.7, -8.7), (-1.2, -4.4), (-4.4, -.6), (-1.8, 6.2), (-5.9, 15.7), (-2.2, 12.0), (-1.9, 16.6), (2.4, 18.8), (-1.0, 23.2), (2.5, 24.6), (-5.9, 27.5), (6.2, 33.0), (-5.8, 33.0), (10.6, -27.7), (14.8, -27.7), (6.6, -16.6), (28.9, -8.0), (31.6, -18.0), (-27.9, -15.4), (-27.3, -4.0), (8.0, 20.0), (8.3, 4.7), (-29.4, -8.6)):
        z = gz(x, y)
        put("andon", x, y, z, r.uniform(-.1, .1))
        W.mark(host, coll, "lantern", (x, y, z + .85), 0, reach=4.6)
        W.solid(host, coll, "andon", (x, y, z + .5), (.26, .26, 1.1))
    # ---- 石板路两侧的矮石灯，一左一右；西、东两条小路上也有几盏
    main = next(p for p in PT if p.name == "main")
    _, at = flat_line(MAIN)
    Tn, side = unit(np.gradient(main.L[:, :2], axis=0)), 1
    spot = []
    for m in np.arange(6.5, main.s[-1] - 1, 3.4):
        if any(at[i] - .5 < m < at[i + 1] + .3 for i in MAIN_FL):
            continue
        p = np.array([np.interp(m, main.s, main.L[:, k]) for k in (0, 1)])
        d = np.array([np.interp(m, main.s, Tn[:, k]) for k in (0, 1)])
        side = -side
        spot.append(tuple(p + side * np.array([-d[1], d[0]]) * (main.hw + .36)))
    spot += [(-25.9, -19.6), (-25.6, -10.8), (-26.5, -1.4), (-23.4, 2.2), (31.4, .8), (31.6, -6.8), (28.6, -13.2), (8.9, -16.0), (-.6, 4.4), (3.4, 12.9), (-9.6, 19.4), (11.0, 17.2), (13.8, -25.3), (30.4, -19.6), (-5.9, 29.6)]
    n = 0
    for x, y in spot:
        z = gz(x, y)
        if min(float(p.sd(arr2(x, y))[0]) for p in PT if p.L is not None and p.name != "creek") < .24 or min(float(BA.line_dist(arr2(x, y), np.array(q, float))[0]) for _, _, q in W.ROUTES["nenba"]) < .72:
            continue
        if max(abs(z - gz(x + e, y + g)) for e, g in ((.3, 0), (-.3, 0), (0, .3), (0, -.3))) > .22 or min(math.hypot(x - q[0], y - q[1]) for q in KIT.at if q[5] == KIT.fn["andon"][0]) < 1.5 or min(math.hypot(x - u, y - v) for u, v in SPOTS) < 1.0:
            continue
        put("toro", x, y, z - .02, r.uniform(-.15, .15), r.uniform(.94, 1.08))
        W.mark(host, coll, "lantern", (x, y, z + .52), 0, reach=4.0)
        W.solid(host, coll, "toro", (x, y, z + .45), (.36, .36, .95))
        n += 1
    print("   石灯 %d 盏" % n, flush=True)
    for x, y, lit in ((1.2, 7.0, 1), (3.6, 9.6, 1), (5.6, 7.4, 1), (2.6, 5.7, 0), (6.4, 9.2, 0), (.2, 9.3, 0), (4.4, 11.0, 0)):       # 池面漂着的灯笼，水里各有一份倒影
        put("ukitoro", x, y, POND_WL + .012, r.uniform(0, 3), r.uniform(.9, 1.1))
        if lit:
            W.mark(host, coll, "lantern", (x, y, POND_WL + .30), 0, reach=3.2)
    # ---- 长凳
    for x, y, t in ((-6.6, 11.4, pi / 2), (-9.4, -28.0, pi), (-.6, -16.6, -pi / 2), (17.2, 17.4, 0), (-11.4, 17.3, 0), (33.0, -19.9, .2)):
        z = gz(x, y)
        put("dai", x, y, z, t)
        W.solid(host, coll, "bench", (x, y, z + .2), (1.7, .42, .44), t)
        W.mark(host, coll, "seat", (x, y, z + .44), t, n=2, high=.44)
    # ---- 地藏、稻草捆、竹篱
    for x, y, t, s in ((-5.35, -14.3, .4, 1.1), (-5.0, -14.0, .3, .95), (-5.75, -14.0, .5, .85), (-6.1, 16.0, -.4, 1.0)):
        put("jizo", x, y, None, t, s)
    for x, y in ((-41.0, 9.0), (-39.6, 8.6), (-31.4, 8.8), (-40.2, 17.6), (-38.6, 18.0), (-27.4, 9.4), (-28.2, 10.3), (30.6, 4.6), (31.6, 5.4)):
        put("warabo", x, y, gz(x, y) - .03, r.uniform(0, 6), r.uniform(.9, 1.1))
        W.solid(host, coll, "wara", (x, y, gz(x, y) + .5), (.55, .55, 1.0))
    for P in ([(-29.6, 7.6), (-29.6, -3.0)], [(-43.0, -3.2), (-31.0, -3.2)], [(-22.4, 16.75), (-7.4, 16.75)], [(10.2, 16.65), (20.4, 16.65)], [(20.6, 18.6), (20.8, 28.0)]):
        p, q = np.array(P[0]), np.array(P[1])
        n = int(np.linalg.norm(q - p) / 1.8)
        d = (q - p) / n
        for i in range(n):
            m = p + d * (i + .5)
            put("saku", *m, None, math.atan2(d[1], d[0]))
            W.solid(host, coll, "takegaki", (*m, gz(*m) + .35), (1.8, .10, .75), math.atan2(d[1], d[0]))
    # ---- 菜地：白菜、葱；花圃：秋樱
    for y in np.arange(-.8, 5.3, .92):
        k = ("hakusai", "negi")[int(round(y / .92)) % 2]
        for x in np.arange(-41.0, -31.0, .62 if k == "hakusai" else .50):
            if min(math.hypot(x + 33.2, y - 4.4), math.hypot(x + 39.4, y - 1.0)) > .6:
                put(k, x + r.normal(0, .04), y + r.normal(0, .04), None, r.uniform(0, 6), r.uniform(.85, 1.15))
    for j, y in enumerate(np.arange(2.95, 7.1, .86)):                                 # 东坡那块：葱、白菜、南瓜
        for x in np.arange(33.7, 41.7, .60):
            if math.hypot(x - 40.2, y - 5.4) > .6:
                put(("negi", "hakusai", "negi", "kabocha", "hakusai")[j % 5], x + r.normal(0, .05), y + r.normal(0, .05), None, r.uniform(0, 6), r.uniform(.8, 1.1) * (.62 if j % 5 == 3 else 1))
    for y in np.arange(12.1, 16.2, .78):
        for x in np.arange(-41.0, -30.2, .82):
            put("cosmos", x + r.normal(0, .12), y + r.normal(0, .12), None, r.uniform(0, 6), r.uniform(.85, 1.2))
    # ---- 石垣沿上、墙脚、溪边的草木
    n = 0
    for L, z1, z0, out, name, _ in wall_lines():
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
        t = unit(np.gradient(L, axis=0))
        nn = np.stack([-t[:, 1], t[:, 0]], 1) * out                                # 墙面朝外
        m = r.uniform(0, .9)
        while m < s[-1]:
            p = np.array([np.interp(m, s, L[:, k]) for k in (0, 1)])
            d = np.array([np.interp(m, s, nn[:, k]) for k in (0, 1)])
            hi = r.random() < .62
            q = p - d * r.uniform(.18, .42) if hi else p + d * r.uniform(.42, .70)
            m += r.uniform(.42, 1.05)
            if abs(q[0]) > 46 or abs(q[1]) > 36 or not clear(*q, .06):
                continue
            z = gz(*q)
            if abs(z - gz(*(q + .15))) > .25 or abs(z - gz(*(q - .15))) > .25:
                continue
            u = r.random()
            wet = name in ("creek", "pond")
            k = ("iris" if u < .28 else "tuft" if u < .62 else "fern" if u < .84 else "koke") if wet else (("tuft" if u < .50 else "koke" if u < .74 else "fern" if u < .90 else "iris") if hi else ("fern" if u < .36 else "koke" if u < .66 else "tuft" if u < .86 else "ajisai" if u < .905 else "ishi"))
            put(k, *q, z, r.uniform(0, 6), r.uniform(.75, 1.25))
            n += 1
    for x, y, k, s in ((-6.9, -24.0, "azalea", 1), (-23.8, -21.0, "shrub", 1.2), (-23.9, -18.6, "azalea", 1.1), (-6.0, -15.6, "shrub", 1), (-5.9, -9.0, "shrub", .9), (-23.0, -6.6, "azalea", 1.1), (-23.0, -3.0, "shrub", 1.2), (-6.5, -2.2, "azalea", 1), (-6.4, 6.6, "azalea", 1), (-7.4, 12.6, "shrub", 1.1), (-9.0, 13.9, "ajisai", 1), (-12, 14.1, "ajisai", 1.1), (-20, 14.2, "shrub", 1),
                       (-24.8, 12.6, "azalea", 1.2), (-.6, 1.6, "susuki", 1), (1.0, -1.6, "susuki", 1.1), (.4, -6.4, "susuki", 1), (6.4, -5.2, "susuki", 1.15), (7.2, -9.4, "susuki", 1), (.2, -11.6, "susuki", .95), (.2, -18.6, "susuki", 1.1), (4.9, -20.6, "susuki", 1.1), (5.2, -24.0, "susuki", 1), (-.4, -23.2, "azalea", 1), (.6, -26.0, "shrub", 1), (9.0, 11.8, "azalea", 1.1), (9.3, 13.9, "shrub", 1.1), (-1.8, 9.4, "ajisai", .9), (-2.0, 10.6, "ajisai", 1),
                       (27.0, 9.0, "shrub", 1.2), (26.8, 12.0, "azalea", 1.1), (12.0, 14.0, "ajisai", 1), (15.0, 14.1, "ajisai", 1), (18.4, 14.0, "shrub", 1), (3.0, 16.4, "azalea", 1), (6.4, 14.6, "azalea", 1), (2.6, 20.0, "shrub", .9), (6.2, 22.4, "azalea", .9), (-3.6, 22.4, "azalea", 1), (-4.0, 24.8, "shrub", 1), (-2.4, 25.4, "azalea", .9), (3.4, 25.6, "ajisai", .9), (-24.4, 20.0, "shrub", 1.2), (-24.6, 24.0, "azalea", 1.2), (22.4, 21.0, "shrub", 1.2), (22.5, 25.0, "azalea", 1.1),
                       (-7.6, 30.0, "shrub", 1.2), (-7.4, 32.6, "azalea", 1.2), (8.2, 32.4, "azalea", 1.2), (-5.4, 35.0, "ajisai", 1.2), (-2.6, 35.2, "azalea", 1.2), (.4, 35.1, "ajisai", 1.2), (3.4, 35.2, "azalea", 1.2), (6.2, 35.0, "shrub", 1.2), (20.4, -20.0, "azalea", 1.1), (20.4, -24.0, "shrub", 1.2), (7.2, -22.4, "azalea", 1), (18.8, -29.4, "shrub", 1.2), (18.6, -32.0, "azalea", 1.2), (18.6, -34.6, "shrub", 1.2), (-15.0, -30.0, "azalea", 1.1),
                       (-15.4, -33.4, "shrub", 1.1), (29.0, -15.2, "shrub", 1.2), (42.6, -12.0, "azalea", 1.3), (42.6, -17.0, "shrub", 1.3), (31.2, -23.0, "susuki", 1.2), (36.0, -24.0, "susuki", 1.3), (25.0, -18.0, "susuki", 1.2), (23.6, -28.0, "susuki", 1.3), (27.6, -33.0, "susuki", 1.2), (-27.6, -24.8, "susuki", 1.2), (-32.0, -24.0, "susuki", 1.3), (-38.6, -24.2, "susuki", 1.2), (-45.0, -14.0, "shrub", 1.3), (-45.0, -8.0, "azalea", 1.3), (-27.4, 13.0, "susuki", 1.2), (-26.8, 18.4, "susuki", 1.2),
                       (33.4, -3.4, "azalea", 1.3), (43.4, 1.0, "susuki", 1.3), (29.6, 8.4, "susuki", 1.2), (31.0, 14.6, "susuki", 1.3), (-40.4, -27.0, "shrub", 1.2), (-20.6, -28.0, "azalea", 1.1), (-25.6, -27.2, "shrub", 1.1), (24.6, 30.0, "susuki", 1.2), (-10.6, 30.4, "susuki", 1.2), (-16.4, 31.4, "susuki", 1.3)):
        if clear(x, y, .30):
            put(k, x, y, None, r.uniform(0, 6), s)
            n += 1
        else:
            print("      让开了 %s (%.1f, %.1f)" % (k, x, y))
    k = 0
    while k < 150:                                                                # 草地里零散的草丛
        x, y = r.uniform(-45, 45), r.uniform(-36, 36)
        if not clear(x, y, .25) or (abs(x) > 26 and r.random() < .4):
            continue
        put("tuft" if r.random() < .8 else "ishi", x, y, None, r.uniform(0, 6), r.uniform(.8, 1.5))
        k += 1
    print("   草木 %d + %d 处" % (n, k), flush=True)
    a = host
    for x, y in ((-1.2, 1.2), (-.4, -8.4), (1.0, -21.4)):                         # 位置表挂在这一件上，它自己是几丛贴地的小花
        BA.tufts(a, [(x, y, gz(x, y), 1.4)], .22, ("#5F8E38", "#78A446", "#93B858"), 7)
    KIT.close(coll, a.close(coll, occ=.3))


# ============================================================================ 夜光：把灯照到的范围烘进顶点
CASE = ("sanpaku", "mayuzara", "mabushi", "kuwakago", "mayukago", "kase", "kiji_wan", "kiji_tsubo", "kiji_sara", "koro", "tsubo", "sara", "tamanegi", "daikon", "yakuso")           # 只摆在屋里的小件：成批画，位置不同，统一给一份屋里的光
SELF = dict(andon=((0, 0, .84), 1.5), toro=((0, 0, .50), 1.1), ukitoro=((0, 0, .13), .8), tsuri=((0, 0, -.34), .8))


def all_lamps(*colls):
    """村里全部的灯：[(位置, 半径, 亮度)]；MARK_lantern 加上窗户漏出来的光。"""
    L = []
    for c in colls:
        for o in c.objects:
            if o.name.startswith("MARK_lantern"):
                L.append((np.array(o.location), float(o.get("reach", 7)) * 1.12, 1.0))
    for name, k, x, y, z, yaw, _ in HOUSES:
        for p, R_, q in GLOW[k]:
            L.append((A3(*world(name, p[0], p[1], p[2])[:3]), R_, q))
    return L


def glow_at(V, N, lamps, tree):
    """逐顶点受到的灯光 0..1：几盏里取最亮的；按距离分三档收，背着灯的面减弱，中间隔着东西的不算。"""
    from mathutils import Vector
    out = np.zeros(len(V))
    for p, R_, q in lamps:
        d = p - V
        l = np.sqrt((d * d).sum(1))
        i = np.flatnonzero(l < R_)
        if not len(i):
            continue
        t = 1 - l[i] / R_
        k = (.13 * ss(0, .22, t) + .50 * ss(.24, .60, t) + .42 * ss(.60, .94, t)) * q
        k = k * (.42 + .58 * np.clip((d[i] * N[i]).sum(1) / np.maximum(l[i], 1e-6), 0, 1))
        for j, w in zip(i, k):
            if w <= out[j] + .01:
                continue
            m = l[j]
            if m > .32:
                o = Vector(V[j] + N[j] * .035 + d[j] / m * .02)
                e = Vector(p) - o
                if tree.ray_cast(o, e.normalized(), max(e.length - .26, .01))[0] is not None:
                    continue
            out[j] = w
    return out


def indoors(V, name=None):
    """这些点在不在能进的屋子里（草顶内侧以下、墙以内）；name 给了就只查那一栋，V 已是那栋的局部坐标。"""
    out = np.zeros(len(V), bool)
    for nm, k, x, y, z, yaw, _ in HOUSES:
        if k == "B" or (name and nm != name):
            continue
        hx, hy = HALF[k]
        P = V if name else (V - (x, y, z)) @ np.array([[cos(yaw), -sin(yaw), 0], [sin(yaw), cos(yaw), 0], [0, 0, 1]])
        m = (np.abs(P[:, 0]) < hx - .04) & (np.abs(P[:, 1]) < hy - .04) & (P[:, 2] > -.05) & (P[:, 2] < SPEC[k]["zr"] - .3)
        if k == "A":
            m &= P[:, 1] > np.where(P[:, 0] < 2.66, -3.36, -9)
        if m.any():
            K_ = roof_of(k, 1, 0)
            h = np.maximum(P[:, 2], K_.ze)
            m &= (np.abs(P[:, 1]) < K_.Y(h) - .44) | (P[:, 2] < 3.0)
            e = np.where(P[:, 0] > 0, K_.Xof(h, 1), K_.Xof(h, 0))
            m &= (np.abs(P[:, 0]) < e - .44) | (P[:, 2] < 3.0)
        out |= m
    return out


def encode(k, inner):
    return np.where(inner, 64 + np.round(np.clip(k, 0, 1) * 62), np.where(k > .008, np.maximum(1, np.round(np.clip(k, 0, 1) * 62)), 0)).astype(np.uint8)


def nightfall(packs, lamps):
    """改写刚导出的 .bin：aux 的第四个字节写上夜光（见 NIGHT）。同一房型的几栋共用网格，只按自己带的灯烘一次。"""
    from mathutils.bvhtree import BVHTree
    docs, tri = {}, []
    for n in packs:
        d, raw = json.load(open(os.path.join(X.OUT, n + ".json"), encoding="utf-8")), bytearray(open(os.path.join(X.OUT, n + ".bin"), "rb").read())
        docs[n] = d, raw
        for o in d["objects"]:
            M = np.array(o["matrix"], float).reshape(4, 4).T
            for p in o["parts"]:
                q = np.frombuffer(raw, "<u2", p["v"] * 3, p["position"]).reshape(-1, 3) / 65535.0
                p["_V"] = np.array(p["min"]) + q * (np.array(p["max"]) - np.array(p["min"]))
                p["_N"] = np.frombuffer(raw, "i1", p["v"] * 4, p["normal"]).reshape(-1, 4)[:, :3] / 127.0
                p["_I"] = np.frombuffer(raw, {"u16": "<u2", "u32": "<u4"}[p["it"]], p["n"], p["index"]).reshape(-1, 3)
                if o["name"].startswith(("CLUMP_", "WATER_", "FALL_", "BED_", "WHEEL_")) or p["mat"].endswith(("Light", "Tone", "Plant", "Cloth", "Iron")):
                    continue
                tri.append((p["_V"] @ M[:3, :3].T + M[:3, 3])[p["_I"]].reshape(-1, 3))
    T_ = np.concatenate(tri)
    tree = BVHTree.FromPolygons(T_.tolist(), np.arange(len(T_)).reshape(-1, 3).tolist())
    kind, done, lit = {h[0]: h for h in HOUSES}, {}, 0
    num = {k: v[0] for v, k in ((v, k) for k, v in KIT.fn.items())}
    for n, (d, raw) in docs.items():
        for o in d["objects"]:
            nm = o["name"]
            if nm.startswith(("WATER_", "FALL_")):
                continue
            M = np.array(o["matrix"], float).reshape(4, 4).T
            for i, p in enumerate(o["parts"]):
                V, N = p["_V"], p["_N"]
                inner = np.zeros(len(V), bool)
                if nm.startswith("CLUMP_"):
                    key = next((k for k in SELF if nm.endswith("_%d" % num[k])), None)
                    if key is None and any(nm.endswith("_%d" % num[k]) for k in CASE):
                        np.frombuffer(raw, np.uint8, p["v"] * 4, p["aux"]).reshape(-1, 4)[:, 3] = encode(np.full(len(V), .42), True)
                    if key is None:
                        continue
                    q = 1 - np.linalg.norm(V - A3(*SELF[key][0]), axis=1) / SELF[key][1]
                    k = .75 * ss(0, .8, q)
                elif nm.startswith("HOUSE_"):
                    h = kind[nm[6:]]
                    if (h[1], i) not in done:                                       # 按第一栋的位置打射线，只用这一型自己的灯
                        own = [(A3(*world(h[0], *q)[:3]), R_ * 1.12, 1.0) for q, R_, _ in LAMPS[h[1]]] + [(A3(*world(h[0], *q)[:3]), R_, w) for q, R_, w in GLOW[h[1]]]
                        k = glow_at(V @ M[:3, :3].T + M[:3, 3], N @ M[:3, :3].T, own, tree)
                        inn = indoors(V, h[0])
                        f = inn[p["_I"]].all(1)                                     # 整片三角都在屋里才算屋里
                        inner[p["_I"][f].ravel()] = True
                        done[(h[1], i)] = encode(k, inner)
                    e = done[(h[1], i)]
                    np.frombuffer(raw, np.uint8, p["v"] * 4, p["aux"]).reshape(-1, 4)[:, 3] = e
                    lit += int((e > 0).sum())
                    continue
                else:
                    P = V @ M[:3, :3].T + M[:3, 3]
                    k = glow_at(P, N @ M[:3, :3].T, lamps, tree)
                    if nm.startswith("ROOM_"):
                        inner[:] = True
                e = encode(k, inner)
                np.frombuffer(raw, np.uint8, p["v"] * 4, p["aux"]).reshape(-1, 4)[:, 3] = e
                lit += int((e > 0).sum())
    for n, (d, raw) in docs.items():
        with open(os.path.join(X.OUT, n + ".bin"), "wb") as f:
            f.write(raw)
    print("   夜光：%d 盏灯，%d 个顶点受光" % (len(lamps), lit), flush=True)
    return tree


def night_view(colls, lamps, tree):
    """M16_NIGHT=1：检查图里的夜景近似。太阳关掉，顶点色乘上夜色和灯光；灯纸、火自己亮。只看灯的分布，准色以网页为准。"""
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    names = {T.M.list[T.M.idx[k]].name for k in ("lamp", "fire")}
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.hide_render and "col" in o.data.attributes]
    raw = {}
    for o in obs:                                                                 # 先把原色都记下，再给每件一份自己的网格
        me = o.data
        if me.name not in raw:
            q = np.empty(len(me.vertices) * 4, np.float32)
            me.attributes["col"].data.foreach_get("color", q)
            raw[me.name] = q
    for o in obs:
        src = o.data.name
        me = o.data = o.data.copy()
        n = len(me.vertices)
        c = raw[src].copy().reshape(-1, 4)
        M = np.array(o.matrix_world)
        V, N = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", V)
        me.vertex_normals.foreach_get("vector", N)
        P, Q = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], N.reshape(-1, 3) @ M[:3, :3].T
        k = glow_at(P, Q, lamps, tree)[:, None]
        up = np.clip(Q @ A3(-.32, .60, .73), 0, 1)[:, None]                          # 月光从 +Y 那边来
        m = A3(.075, .12, .255) * (1 - up) + A3(.36, .48, .73) * up
        lu = lambda q: (q @ A3(.2126, .7152, .0722))[:, None]
        t = m * (1 + k * A3(5.6, 3.1, .75))
        t = t * (1 - np.minimum(k * 2.6, .46)) + lu(t) * A3(1.46, .94, .38) * np.minimum(k * 2.6, .46)
        b = .66 * (1 - np.clip(k * 4.2, 0, 1))
        t = t * (1 - b) + lu(t) * A3(.50, .92, 1.75) * b
        c[:, :3] *= t / A3(.33, .43, .57)
        w = np.zeros(n, bool)
        for p in me.polygons:
            if me.materials[p.material_index].name in names:
                w[list(p.vertices)] = True
        c[w, :3] = A3(4.2, 2.5, 1.0)
        me.attributes["col"].data.foreach_set("color", c.astype(np.float32).ravel())
        me.update()


def marks(coll):
    t = W.Asm("TMP", 77)
    if PART and "marks" not in PART and "plants" not in PART:
        return
    # 中轴两边低、靠外高：往 −Y 看过去要看得见整座富士山
    for k, x, y, h in (("sakura", -26.0, 16.6, 5.5), ("sakura", 23.6, 16.0, 5.5), ("oak", -26.6, 21.8, 9), ("birch", -21.6, 30.4, 8.5), ("spruce", -13.2, 33.4, 10), ("spruce", -9.4, 35.0, 11), ("oak", 11.6, 33.6, 9), ("spruce", 17.8, 34.4, 11), ("birch", 23.6, 27.0, 8.5), ("oak", 27.2, 19.4, 9), ("spruce", 32.6, 25.4, 11), ("oak", 39.6, 12.4, 9), ("birch", 31.4, 11.4, 8),
                       ("oak", 42.0, -1.6, 8.5), ("sakura", 29.6, -26.6, 6.5), ("oak", 41.0, -27.0, 8.5), ("birch", 23.4, -32.4, 7), ("sakura", -25.6, -26.4, 6), ("sakura", 21.8, -31.0, 5.5), ("oak", -45.6, -23.6, 8), ("birch", -45.4, -1.0, 7.5), ("oak", -45.0, 9.4, 8.5), ("spruce", -40.6, 23.6, 10), ("spruce", -33.0, 26.4, 11), ("oak", -36.0, 31.4, 9), ("birch", -27.4, 11.0, 7), ("spruce", 43.6, 22.0, 11), ("oak", 30.6, 33.0, 9),
                       ("spruce", -20.6, 34.6, 11), ("spruce", -26.6, 34.0, 12), ("oak", -31.6, 21.6, 8.5), ("spruce", -44.6, 28.6, 11), ("spruce", -42.0, 34.4, 12), ("birch", -36.4, 20.4, 8), ("oak", -44.6, 17.4, 9), ("spruce", 4.4, 36.6, 10), ("spruce", -2.6, 36.8, 11), ("oak", 24.0, 34.6, 9), ("spruce", 36.6, 30.4, 12), ("spruce", 40.6, 27.0, 11), ("spruce", 44.6, 33.0, 12), ("oak", 45.0, 9.0, 9), ("spruce", 37.0, 18.6, 11),
                       ("spruce", 45.2, 15.6, 11), ("birch", 45.2, 3.4, 8), ("spruce", 45.4, -7.4, 10), ("oak", 45.4, -20.4, 8.5), ("birch", 36.4, -32.0, 7.5), ("oak", 44.6, -34.0, 8.5), ("birch", -45.2, -30.4, 7), ("oak", 28.6, 24.0, 9)):
        room = 99.0                                                                 # 离最近的屋檐多远
        for q in HOUSES:
            hx, hy, ov = *HALF[q[1]], SPEC[q[1]]["ov"]
            p = (arr2(x, y) - [q[2], q[3]]) @ np.array([[cos(q[5]), -sin(q[5])], [sin(q[5]), cos(q[5])]])
            room = min(room, float(sdf(p, rect(-hx - ov, hx + ov, -hy - ov, hy + ov))[0]))
        wide = dict(oak=.62, birch=.25, sakura=.62, spruce=.20)[k]
        if room < wide * h * .8:                                                     # 树冠不许扎进屋檐：先改矮，矮到三米六还不行就不种
            h1 = room / wide / .8
            print("      树 %s (%.1f, %.1f) 离屋檐 %.1f 米，%s" % (k, x, y, room, "改矮到 %.1f" % h1 if h1 > 3.6 else "不种"), flush=True)
            if h1 <= 3.6:
                continue
            h = h1
        W.tree(t, coll, k, x, y, gz(x, y), h)
    for x, y, yaw, kw in ((.6, -34.4, .1, dict(pose="walk")), (3.0, -31.2, -1.4, {}), (12.0, -30.6, 2.6, {}), (-8.2, -29.4, 2.8, {}), (-3.0, -22.6, 0, dict(pose="walk")), (-11.4, -25.0, 2.9, {}), (-3.6, -5.2, pi, dict(pose="walk")), (13.6, -11.6, 2.8, {}), (-1.6, 3.7, 2.6, {}), (-4.6, 11.6, .5, {}), (-1.4, 29.0, .1, {}), (2.8, 28.6, -.2, {}), (10.4, 18.0, -1.9, {}), (34.0, -18.6, 2.9, {})):
        mark(t, coll, "folk", (x, y, gz(x, y) + .03), yaw, **kw)
    for nm, x, sz in (("ohya", -.6, .6), ("kura", .6, .6), ("sue", -1.0, .5)):
        q = next(h for h in HOUSES if h[0] == nm)
        mark(t, coll, "smoke", (*world(nm, x, 0)[:2], q[4] + SPEC[q[1]]["zr"] + .5), 0, size=sz)


# ============================================================================ 入口
def on(k):
    return not PART or k in PART


def nenba(coll, extra):
    """coll：地面、石垣、铺石、水、十栋屋壳、树和站人的点；extra（nenba2）：屋里的陈设、村里的物件、成批摆的草木小件。"""
    global FALLMAT
    FALLMAT = W.mat_view("MAT_M16_NB_Fall", dict(flat="#DCEBEE"), rows=1.0)
    hs = houses(coll) if not PART or any(q.startswith("house") for q in PART) else []
    others = list(hs)
    if on("works"):
        others += works(extra)
    others += rooms(extra)
    if on("plants"):
        plants(extra, others)
    if on("ground"):
        falls = water(coll, W.mat_view("MAT_M16_NB_Water", dict(flat="#7FC0CC")))
        a = walls(coll)
        cascades(a, falls)
        pv, st = W.Asm("PAVE_nenba", 1603), W.Asm("EDGE_nenba", 1604)
        flights(pv, st, coll)
        paving(pv)
        others.append(a.close(coll, occ=.8))
        others.append(st.close(coll, occ=.6, others=others))
        others.append(W.walkable(pv.close(coll, occ=.6, others=others), 99.0))
        ground(coll, others)
    marks(coll)
    for c in (coll, extra):
        for o in c.objects:
            if o.name.startswith("MARK_lantern") and "reach" not in o:
                o["reach"] = float(o.get("r", 5.0))


def backdrop():
    """检查图的四周：接着场地往外的山坡、坡下的树海、远处的富士山（按真方向和仰角缩近了摆）。"""
    c = bpy.context.scene.collection
    g = np.arange(-240, 241, 6.0)
    X_, Y_ = np.meshgrid(g, g)
    cx, cy = np.clip(X_, -48, 48), np.clip(Y_, -38, 38)
    z = nat(cx, cy) + .22 * (Y_ - cy) * (Y_ > cy) + .02 * (Y_ - cy) * (Y_ < cy) + .10 * np.abs(X_ - cx) - .05
    k = len(g)
    V = np.column_stack([X_.ravel(), Y_.ravel(), z.ravel()])
    F = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(k - 1) for i in range(k - 1) if not (-47 < g[i] + 3 < 47 and -37 < g[j] + 3 < 37)]
    me = bpy.data.meshes.new("STAGE_Ring")
    me.from_pydata(V.tolist(), [], F)
    me.materials.append(K.mat_flat("MAT_STAGE_Ring", "#6A9A3C"))
    c.objects.link(bpy.data.objects.new("STAGE_Ring", me))
    s = 1 / 5.0                                                                   # 富士山：水平 4255 米、高 790 米，缩到五分之一
    n, D, H = 48, 4255 * s, 790 * s
    r_ = np.array([1.0, .62, .40, .24, .13, .055, .038, .0]) * 3000 * s
    h_ = np.array([-.06, .10, .24, .43, .67, .955, 1.0, .985]) * H
    a = W.Asm("STAGE_Fuji", 3)
    p = K.lathe(list(zip(np.maximum(r_, .5), h_)), n, a.rng, .02)
    zz = p.V[:, 2] / H + .05 * np.sin(np.arctan2(p.V[:, 1], p.V[:, 0]) * 9)
    p.move(0, -D, 0)
    a.paint(p.box_uv(), mix("#6F87A8", "#F2F5FA", ss(.62, .70, zz)), "tone", smooth=True, occ=0)
    a.done(c, occ=0)
    b = W.Asm("STAGE_Wood", 4)
    q = np.random.default_rng(8)
    for i in range(150):
        x, y = q.uniform(-190, 190), q.uniform(-220, -72)
        BA.puff(b, (x, y, -9 + q.uniform(2, 5)), (q.uniform(4, 8),) * 2 + (q.uniform(4, 7),), ["#4F7A3C", "#5E8A44", "#456E3A"][i % 3], 8, 3, .12)
    b.done(c, occ=0)


VIEWS = {
    "top": ((0, -1, 118), (0, -.8, 0), 36, (1300, 1040)), "air": ((52, -66, 40), (0, -2, -1), 32, (1300, 860)), "front": ((0, -74, 8), (0, 0, 0), 30, (1300, 760)), "back": ((-10, 62, 36), (0, 0, 0), 32, (1300, 800)), "side": ((-78, 4, 24), (0, 0, 0), 32, (1300, 800)),
    "A1": ((-22, -33.5, -4.8), (-14.6, -19, -2.2), 32, (1200, 860)), "A2": ((-3.4, -26.5, -5.0), (-13, -18.6, -2.4), 30, (1200, 860)), "A3": ((-9.6, -25.2, -4.9), (-13.4, -20.5, -4.4), 24, (1200, 860)), "A4": ((-5.0, -11.9, -1.0), (-14, -18.6, -2.0), 30, (1200, 860)),
    "Ain": ((-9.4, -21.2, -4.55), (-17.5, -17.6, -4.6), 17, (1200, 860)), "Ado": ((-15.4, -20.6, -4.35), (-9.0, -17.0, -3.6), 17, (1200, 860)), "Aro": ((-9.6, -19.2, -4.7), (-13.6, -16.2, .4), 18, (1200, 860)),
    "B1": ((-20, -14.5, -1.8), (-14, -4.7, -.6), 30, (1200, 860)), "B2": ((-3.6, 4.0, 1.6), (-13, -4.5, -.2), 30, (1200, 860)), "C1": ((8.0, -34.0, -6.3), (12.6, -22, -3.6), 32, (1200, 860)), "C2": ((21.6, -14.6, -2.6), (12.6, -21, -3.6), 32, (1200, 860)), "Cin": ((12.4, -24.4, -4.7), (12.8, -19, -5.0), 16, (1200, 860)),
    "eaveA": ((-11.0, -26.0, -4.9), (-8.2, -23.2, -3.8), 40, (1200, 860)),
    "R_ohya": ((-8.4, -21.6, -4.55), (-18.0, -17.6, -4.9), 16, (1200, 760)), "R_ohya2": ((-16.6, -21.0, -4.4), (-9.0, -16.0, -4.4), 16, (1200, 760)), "R_kura": ((-9.6, 5.0, 1.45), (-18.6, 10.4, 1.2), 16, (1200, 760)), "R_kura2": ((-17.8, 10.2, 1.7), (-10.2, 6.6, 1.0), 16, (1200, 760)), "R_ueya": ((24.4, -8.4, -1.4), (15.0, -3.4, -1.7), 16, (1200, 760)), "R_ueya2": ((16.0, -7.6, -1.2), (24.6, -3.4, -1.6), 16, (1200, 760)),
    "R_sato": ((12.0, -24.5, -4.75), (13.0, -18.6, -5.1), 15, (1200, 760)), "R_kaori": ((13.8, 20.3, 6.15), (14.4, 26.0, 5.8), 15, (1200, 760)), "R_hana": ((34.6, -16.5, -1.55), (35.4, -10.6, -1.9), 15, (1200, 760)), "R_zash": ((-17.2, -20.6, -4.4), (-20.4, -15.6, -4.9), 16, (1200, 760)), "R_zkura": ((-18.0, 6.0, 1.6), (-21.4, 11.2, 1.1), 16, (1200, 760)), "R_zueya": ((16.1, -7.6, -1.2), (12.2, -2.2, -1.8), 16, (1200, 760)), "R_sato2": ((14.9, -20.0, -4.7), (10.8, -23.6, -5.2), 15, (1200, 760)), "R_kaori2": ((16.3, 24.7, 6.2), (12.0, 21.2, 5.6), 15, (1200, 760)), "R_hana2": ((37.2, -11.9, -1.5), (33.0, -15.8, -2.1), 15, (1200, 760)), "R_up": ((-12.0, -17.2, -5.0), (-15.6, -18.9, 1.2), 15, (1200, 760)),
    "bk_ohya": ((-6.6, -13.6, -4.9), (-15.4, -14.0, -5.3), 21, (1200, 760)), "bk_kura": ((-7.4, 14.2, 1.3), (-16.6, 12.7, .5), 22, (1200, 760)), "bk_hana": ((40.6, -8.2, -1.2), (35.6, -10.6, -2.0), 24, (1200, 760)), "bk_soba": ((23.8, 13.4, 2.1), (14.0, 12.0, 1.1), 22, (1200, 760)), "slopeE": ((28.6, -1.6, .8), (38.6, 7.0, 2.6), 24, (1200, 760)), "slopeS": ((19.0, -30.6, -5.9), (27.6, -21.0, -5.0), 24, (1200, 760)), "seam": ((-1.4, -1.6, -1.6), (-7.4, .8, -2.2), 30, (1200, 760)), "suki": ((1.4, -.6, -2.0), (.2, .2, -1.7), 30, (1200, 760)),
    "lane": ((-2.9, -21.4, -5.2), (-3.0, -8, -4.0), 24, (1200, 760)),
    "classic": ((-.4, 18.4, 4.0), (0.6, -30, 3.0), 23, (1300, 731)), "high": ((0, 30.6, 7.0), (0, -30, 1.6), 23, (1300, 731)), "photo3": ((3.4, 15.4, 3.4), (.4, -30, 2.4), 34, (900, 1150)), "eave": ((-5.7, 12.9, 1.25), (-1.6, -20, 3.4), 23, (900, 1150)), "engawa": ((-14.7, -21.7, -4.75), (-14.7, -50, -1.2), 19, (1300, 860)), "entry": ((-10.6, -27.4, -4.7), (-10.7, -18, -5.2), 24, (1200, 860)), "ladder": ((9.0, 9.6, 1.7), (13, 4, 1.4), 24, (1200, 860)), "pond": ((-5.6, 10.6, 1.2), (6, 5, -.4), 26, (1200, 860)), "mill": ((-1.6, -3.4, -1.4), (6.0, .2, -1.6), 26, (1200, 860)), "cmp5": ((8.7, -34.0, -6.75), (12.2, -23.5, -4.0), 34, (900, 1150)), "cmp7": ((.2, -13.2, -2.6), (13.6, -6.6, -.4), 30, (900, 1150)), "gate": ((-1.5, -37.6, -6.7), (1.5, -18, -4.6), 24, (1300, 860)), "shop": ((8.4, -34.6, -6.5), (12.6, -24, -4.4), 30, (1200, 860)), "yard": ((10.4, -13.6, -1.5), (18, -7, -2.0), 26, (1200, 860)), "path": ((-2.7, -8.0, -2.0), (-1.2, 6, .4), 24, (1200, 860)), "arch": ((-6.2, -.4, 1.2), (-9.6, -4.0, .6), 40, (1200, 860)), "wall": ((-2.0, -4.5, -1.6), (2.5, 3.2, -1.6), 28, (1200, 860)), "terr": ((-26, -16, -3.0), (-14, -2, -1.6), 26, (1200, 860)), "rear": ((26, 26, 12), (0, -4, -2), 28, (1300, 860)), "field": ((-29.8, 8.4, .4), (-38, 1, -1.8), 26, (1200, 860)), "plat": ((-5.6, 33.0, 7.2), (4, 26, 5.6), 24, (1200, 860)), "top_shop": ((9.6, 14.8, 5.6), (14.2, 23, 5.8), 24, (1200, 860)),
}


def shots(n, coll, tree=None):
    for ob in [o for c in coll for o in c.objects]:
        if ob.name.startswith(("COL_", "WALK_")):
            ob.hide_render = True
    backdrop()
    if not n.endswith("_far"):
        W.stand_trees(coll[0])
        KIT.preview(coll)
        g = W.Asm("STAGE_folk", 5)
        for m in [o for o in coll[0].objects if o.name.startswith("MARK_folk") and not ENV("M16_BARE")]:
            x, y, z = m.location
            g.put(K.lathe([(.20, 0), (.24, .6), (.20, 1.2), (.24, 1.36), (.08, 1.42)], 8).move(x, y, z), "wood", ["#E9E2D2", "#5F87A8", "#C98A52"][int(g.rng.integers(3))], 0, smooth=True)
            g.put(K.lathe([(.01, 1.40), (.11, 1.46), (.12, 1.56), (.01, 1.66)], 8).move(x, y, z), "wood", "#4A3A32", 0, smooth=True)
        if g.V:
            g.done(bpy.context.scene.collection, occ=0)
    if ENV("M16_NIGHT") and tree:
        night_view(coll, all_lamps(*coll), tree)
    only = [q for q in ENV("M16_VIEWS", "").split(",") if q]
    k = float(ENV("M16_SCALE", "1"))
    for v, (eye, look, lens, res) in VIEWS.items():
        if v in (only or ("top", "air", "classic")):
            K.shoot(os.path.join(SHOT, "%s_%s%s.png" % (n, v, "_night" if ENV("M16_NIGHT") else "")), eye, look, lens, tuple(int(q * k) for q in res), samples=int(ENV("M16_SAMPLES", "8")))


def dedupe(n):
    """同一份网格只留一份缓冲（m13_shrines 的做法）。"""
    sp = importlib.util.spec_from_file_location("m13_shrines", S + "/m13_shrines.py")
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    m.X.OUT = X.OUT
    return m.dedupe(n)


def far_kabuto(a, k, x, y, z, yaw, tint):
    """远景的一栋：墙、下檐、窗带、兜、脊，二十来个面，尺寸取自同一张 SPEC。"""
    hx, hy = HALF[k]
    K_ = roof_of(k, 1, 0)
    roof = np.clip(K.srgb("#87805F") * tint, 0, 1)

    def f(P, c, k=None):                                                          # 一个面，自动朝外
        P = np.array(P, float)
        n = np.cross(P[1] - P[0], P[2] - P[0])
        o = tuple(range(len(P)))
        a.paint(K.Piece(P, [o if n @ (P.mean(0) - (0, 0, 2.2)) > 0 else o[::-1]]).box_uv(), np.tile(K.srgb(c) if isinstance(c, str) else c, (len(P), 1)) * (np.ones(len(P)) if k is None else np.array(k))[:, None], "tone", occ=.3)
    box = lambda X0, X1, Y, z: [(-X0, -Y, z), (X1, -Y, z), (X1, Y, z), (-X0, Y, z)]
    with a.at((x, y, z), yaw=yaw):
        for z0, z1, c in ((-.7, 1.3, "#5E5146"), (1.3, 3.0, "#8E7A5E")):
            p, q = box(hx, hx, hy, z0), box(hx, hx, hy, z1)
            for i in range(4):
                f([p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i]], c)
        e = K_.ends
        zs = float(np.mean([(q or {}).get("zs", K_.ze + 1.4) for q in e]))
        X = lambda zz: [float(K_.Xof(zz + (1e-3 if zz == zs else 0), i)) for i in (0, 1)]
        r0, r1 = box(K_.Rx, K_.Rx, K_.Ry, K_.ze), box(*X(zs), float(K_.Y(zs)), zs)
        u0 = box(K_.Rx - .1, K_.Rx - .1, K_.Ry - .1, K_.ze - K_.th)
        for i in range(4):
            j = (i + 1) % 4
            f([r0[i], r0[j], r1[j], r1[i]], roof, (.92, .92, 1.04, 1.04))
            f([u0[i], u0[j], r0[j], r0[i]], "#A2906C", (.8, .8, 1, 1))
        z2 = float(np.mean(K_.z2))
        r2 = box(*X(z2), float(K_.Y(z2)), z2)
        top = [(-X(z2)[0], 0, K_.zr + .2), (X(z2)[1], 0, K_.zr + .2)]
        for i, (p, q) in enumerate(((0, 1), (2, 3))):
            f([r1[p], r1[q], r2[q], r2[p]], roof, (.98, .98, 1.05, 1.05))
            f([r2[p], r2[q], top[1 - i], top[i]], roof, (1.0, 1.0, .82, .82))
        for i, s_ in enumerate(SIDES):
            p, q = (3, 0) if s_ < 0 else (1, 2)
            f([r2[p], r2[q], top[i]], "#8F7F5E")
            if e[i]:
                g = e[i]
                yb, yt = float(K_.Y(zs)), float(K_.Y(g["z1"]))
                xv = s_ * (g["xw"] + g["ov"])
                d = 1 if s_ > 0 else -1
                f([(s_ * g["xw"], -d * yb, zs), (s_ * g["xw"], d * yb, zs), (s_ * g["xw"], d * yt, g["z1"] + .2), (s_ * g["xw"], -d * yt, g["z1"] + .2)], "#5A4E44")
                f([(xv, -d * yt, g["z1"]), (xv, d * yt, g["z1"]), r2[q], r2[p]], roof, (.95, .95, 1.05, 1.05))
                for h in SIDES:                                                   # 兜的两个侧角
                    v = [r1[p] if h * d < 0 else r1[q], (xv, h * yt, g["z1"]), r2[p] if h * d < 0 else r2[q]]
                    f(v if h * d > 0 else v[::-1], roof)
            else:
                f([r1[p], r1[q], r2[q], r2[p]], roof, (.98, .98, 1.05, 1.05))


def nenba_far(coll):
    """远景剪影；窗户用发光的材质，夜里隔着湖也看得见村里的灯。"""
    a = W.Asm("NENBA_far", 1691)
    Z(0, 0)
    yard = plots()

    def col(x, y, u, v):
        q = np.column_stack([x, y])
        c = mix("#5C9A34", "#74AE40", np.clip(.5 + nz(u, v, .20, 95), 0, 1))
        for P in yard:
            c = np.where((sdf(q, P) < 0)[:, None], K.srgb("#B0A086"), c)
        for P in TILL:
            c = np.where((sdf(q, P) < 0)[:, None], K.srgb("#77604A"), c)
        for p in PT:
            if p.ground in ("path", "earth", "gravel", "asphalt", "bed"):
                k = p.sd(q) < .25
                c = np.where(k[:, None], K.srgb(dict(asphalt="#7E7D79", bed="#4E8794", path="#A8A190").get(p.ground, "#B0A086")), c)
        return c
    main = next(p for p in PT if p.name == "main")
    lines = []
    for n in ("t1w", "t2w", "t2e", "t3w", "t3e", "t4w", "t4e", "wf", "ef", "dai", "plaza"):              # 台地边：上下各一圈，立面才立得起来
        p = next(q for q in PT if q.name == n)
        F = BA.Field(lambda Q: p.sd(Q), p.lo[0] - 1, p.hi[0] + 1, p.lo[1] - 1, p.hi[1] + 1, .25)
        lines += F.contour(-.05, 6.5, 8) + F.contour(.75, 6.5, 8)
    F = BA.Field(lambda Q: main.sd(Q), main.lo[0] - 1, main.hi[0] + 1, main.lo[1] - 1, main.hi[1] + 1, .25)
    lines += F.contour(.30, 5.0, 8) + [(BA.resample(POND, 4.0, True), True)]
    zf = lambda x, y: Z(x, y) - .05
    W.far_plate(a, rect(-BX, BX, -BY, BY, 12), zf, col, lines, 15.0)
    for _, k, x, y, z, yaw, old in HOUSES:
        far_kabuto(a, k, x, y, z, yaw, (1.0, .88, 1.10)[old])
        hx, hy = HALF[k]
        with a.at((x, y, z), yaw=yaw):
            for u in ((-4.9, 1.75) if k == "A" else (-3.4,) if k == "B" else ()):
                a.put(K.Piece([(u - 1.5, -hy - .03, .95), (u + 1.5, -hy - .03, .95), (u + 1.5, -hy - .03, 2.2), (u - 1.5, -hy - .03, 2.2)], [(0, 1, 2, 3)]).box_uv(), "lamp", "#E9DDC2", 0, occ=0)
            for i, e in enumerate(SPEC[k]["ends"]):
                if e:
                    q = (e["xw"] + .03) * SIDES[i]
                    V = [(q, -1.7, e["zs"] + .2), (q, 1.7, e["zs"] + .2), (q, 1.7, e["z1"] - .15), (q, -1.7, e["z1"] - .15)]
                    a.put(K.Piece(V, [(0, 1, 2, 3) if i else (3, 2, 1, 0)]).box_uv(), "lamp", "#E9DDC2", 0, occ=0)
    x, y, z = MILL_AT
    W.far_house(a, (x, y), 1.42, 1.30, 2.6, 2.0, 1.9, 2.34, 4.75, .8, "#6B5C4E", "#87805F", "#5E5146")
    a.V = [v + ([0, 0, z] if i >= len(a.V) - 11 else 0) for i, v in enumerate(a.V)]
    W.far_house(a, (5.6, -32.6), 1.75, 1.35, 2.5, 2.4, 2.0, 2.42, 3.6, 2.3, "#6B5C4E", "#75685A", "#5E5146")
    a.V = [v + ([0, 0, PLAZA] if i >= len(a.V) - 3 else 0) for i, v in enumerate(a.V)]
    x, y = TOWER                                                                   # 望楼
    for sx in SIDES:
        for sy in SIDES:
            PG.bar(a, a.rng, (x + sx * .95, y + sy * .95, PLAZA), (x + sx * .48, y + sy * .48, PLAZA + 8.9), .16, .16, ["#5E5146"], "tone", up=(0, -1, 0), lite=True)
    a.b(x - 1, x + 1, y - .95, y + .95, PLAZA + 9.0, PLAZA + 9.4, "#6B5B4A", "tone")
    a.close(coll, occ=0)


W.ROUTES["nenba"] = [
    ("主路", -8.3, [(0, -37.6), (0, -30), (-1.6, -26), (-3.0, -21.5), (-3.55, -17), (-3.4, -13.6), (-3.0, -9.4), (-2.6, -2.2), (-2.8, .4), (-3.6, 5.5), (-4.0, 10.4), (-3.6, 15.2), (-1.8, 17.6), (.2, 19.4), (1.2, 21), (.8, 26.3), (.4, 28.8), (0, 32.5)]),
    ("西环", -6.8, [(-3.2, -20.4), (-5.4, -23.6), (-9, -25.0), (-20.5, -25.2), (-25.0, -23.6), (-26.8, -18.6), (-26.6, -13), (-26.2, -8), (-25.4, -2.6), (-25.6, .6), (-26.5, 5.2), (-25.2, 7.6), (-24.7, 4.0), (-22, 2.1), (-10, 2.0), (-7.6, 2.3), (-6.2, 4.6), (-4.4, 7.2)]),
    ("东环", -.5, [(-4.0, 7.4), (-2.75, 6.1), (-1.75, 4.5), (.4, 3.5), (4.7, 3.46), (6.6, 3.55), (9.8, 3.4), (12, 3.5), (24.2, 3.4), (28.4, 2.2), (30.2, -1.6), (30.4, -5.6), (29.6, -9.8), (27, -11.7), (12, -11.6), (9.4, -11.9), (8.2, -13.6), (7.4, -17.6), (6.2, -17.8), (4.6, -16.0), (2.55, -15.44), (0, -15.02), (-3.2, -15.0)]),
    ("上段两侧", 2.7, [(.2, 19.5), (-1.8, 19.8), (-5.0, 20.0), (-7.4, 19.4), (-12, 18.0)]), ("香房", 5.4, [(.4, 29.3), (6.2, 29.2), (9.4, 29.0), (8.7, 26), (8.6, 20.0), (9.4, 18.0), (13.8, 18.4), (13.2, 20.6), (12.9, 21.6), (12.8, 24.2)]),
    ("荞麦面店", -8.05, [(1, -36), (9, -35.6), (12.6, -34.2), (12.6, -31.8), (12.6, -28.2), (12.6, -25.4), (12.9, -21.0)]),
    ("大屋土间", -6.5, [(-9, -25.0), (-10.7, -24.0), (-10.75, -22.4), (-10.6, -20.4), (-10.6, -18.7), (-12.3, -18.6), (-13.1, -20.0), (-14.2, -20.4)]), ("大屋缘侧", -6.5, [(-14.6, -24.6), (-14.75, -23.2), (-14.75, -22.2), (-14.9, -20.8)]),
    ("养蚕屋", -.5, [(-11.6, 2.4), (-11.5, 4.4), (-11.4, 6.6), (-11.4, 8.5), (-13.1, 8.5), (-13.7, 7.0)]), ("和服屋", -3.3, [(22.4, -11.4), (22.4, -9.8), (22.6, -7.6), (22.6, -6.1), (20.9, -6.2), (19.0, -7.0), (17.2, -6.6), (16.6, -4.0)]), ("陶房", -3.2, [(34.0, -19.8), (34.6, -17.4), (35.0, -14.0)]),
    ("停车场", -7.9, [(-3, -33.4), (-9, -32.4), (-14, -31.0), (-20, -31), (-30, -30.6), (-39, -30.4)])]


def main():
    names = K.argv() or ["nenba", "nenba_far"]
    K.stage(floor=None)
    use_mats()
    for n in names:                                                               # nenba 一次建出 nenba、nenba2 两个包：坐标相同，页面叠在一起用
        packs = [n, "nenba2"] if n == "nenba" else [n]
        coll = [K.ensure_coll("AST_M16_" + q) for q in packs]
        globals()[n](*coll)
        bpy.context.view_layer.update()
        for q, c in zip(packs, coll):
            obs = [o for o in c.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_"))]
            for o in obs:
                v = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", v)
                if not np.isfinite(v).all():
                    raise SystemExit("%s 有坏点" % o.name)
            print("【%s】画面三角 %d" % (q, sum(K.tris_of(o) for o in obs)), flush=True)
        tree = None
        if not PART and not W.DRAFT:
            for q, c in zip(packs, coll):
                X.export(q, c)
            if n == "nenba":
                tree = nightfall(packs, all_lamps(*coll))
            for q in packs:
                st = dedupe(q)
                print("【%s】三角 %d，bin %.3f MB%s" % (q, st["tris"], st["bytes"] / 1e6, "" if st["bytes"] < (70e3 if q.endswith("_far") else 5e6) else "！！超限"), flush=True)
        if ENV("M16_CHECK") and n in W.ROUTES:
            W.verify(n, coll[0], coll[1])
            leaks(coll)
        if SHOT:
            if ENV("M16_NIGHT") and not tree:
                tree = scene_tree(coll)
            shots(n, coll, tree)
        for c in coll:
            for ob in list(c.objects):
                bpy.data.objects.remove(ob)


def scene_tree(colls):
    """挡光用的三角面，直接从场景取（只出图、不导出时用）。"""
    from mathutils.bvhtree import BVHTree
    P, F = [], []
    m = 0
    for o in [o for c in colls for o in c.objects if o.type == "MESH" and not o.name.startswith(("COL_", "WALK_", "CLUMP_", "WATER_", "FALL_", "BED_", "WHEEL_"))]:
        M = np.array(o.matrix_world)
        V = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", V)
        P.append(V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        for p in o.data.polygons:
            if not o.data.materials[p.material_index].name.endswith(("Light", "Tone", "Plant", "Cloth", "Iron")):
                F.append([m + i for i in p.vertices])
        m += len(V) // 3
    return BVHTree.FromPolygons(np.concatenate(P).tolist(), F)


def leaks(colls):
    """从六间屋里往上半球打射线，照网页只画正面的规矩：打到单面材质的背面就穿过去接着走。一直没碰到东西的就是漏天。"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    P, F, two = [], [], []
    m = 0
    for o in [o for c in colls for o in c.objects if o.type == "MESH" and o.name.startswith(("HOUSE_", "ROOM_"))]:
        M = np.array(o.matrix_world)
        o.data.calc_loop_triangles()
        P.append(np.array([v.co[:] for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3])
        for t in o.data.loop_triangles:
            F.append([m + i for i in t.vertices])
            two.append(not o.data.materials[t.material_index].use_backface_culling)
        m += len(P[-1])
    tree = BVHTree.FromPolygons(np.concatenate(P).tolist(), F)
    k = np.arange(900) + .5
    zz = 1 - k / 900
    D = np.stack([np.sqrt(1 - zz * zz) * np.cos(k * 2.39996), np.sqrt(1 - zz * zz) * np.sin(k * 2.39996), zz], 1)
    D = D[D[:, 2] > .30]
    for nm, kd, x, y, z, yaw, _ in HOUSES:
        if kd == "B":
            continue
        bad = []
        for u, v, h in (((4.4, 0, 1.7), (0, .8, 2.1), (-1.6, -2.2, 2.1), (-4.8, .4, 2.1)) if kd == "A" else ((0, 0, 1.7), (-2.4, -1.0, 1.7), (1.4, 1.2, 1.7))):
            o0 = Vector(world(nm, u, v, h)[:3])
            for d in D:
                o, d_ = o0.copy(), Vector(d)
                for _ in range(30):
                    hit, nn, i, _q = tree.ray_cast(o, d_, 40)
                    if hit is None:
                        bad.append((round(u, 1), round(v, 1), *np.round((np.array(d) @ np.array([[cos(yaw), -sin(yaw), 0], [sin(yaw), cos(yaw), 0], [0, 0, 1]])), 2)))
                        break
                    if two[i] or nn.dot(d_) < 0:
                        break
                    o = hit + d_ * .002
        print("   漏天 %-6s %d 条 %s" % (nm, len(bad), bad[:6]), flush=True)


if __name__ == "__main__":
    main()
