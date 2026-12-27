"""《风过青湾》M16 冨士山小御嶽神社：富士山五合目（komitake、komitake_far）。

    Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_komitake.py -- komitake komitake_far
    环境变量同 m16_tenku.py（M16_SHOT / M16_VIEWS / M16_DRAFT / M16_PART）。公用件从 m16_tenku（TK）来，屋顶、鸟居、石阶借 m13_shrines（SR），地面、熔岩石垣、木牌借 m13_waters（WT）。

场地坐标：−Y 接五合目停车场（停车场的圆盘铺到 y≈−27.5，所以那以南只铺一层贴地的砂砾），参道往 +Y 走，过鸟居、上石阶到一级台地（高 TH），社殿正中，背后木平台挑向山中湖一侧。
地面是红褐色火山砾，不留草坪。

【查到的】承平 7 年（937）创建；院里的大天狗斧重 375 kg（百貫），游客可以试着抬；屋脊上的“勝男木”，另有两根放在院里，从底下钻过去求姻缘、健康；社旁有看日出和山中湖的展望台
  （tabi-mag.jp/yn0236、mlit.go.jp/tagengo-db R1-00155、yamanashi-kankou.jp p_9503 的检索摘要）。五合目标高 2,305 m。
【按照片估】红鸟居高 5.2 m、柱脚距 4.2 m；白木牌宽 0.62 × 高 2.9 m；社殿山面朝前（妻入）、黑瓦棒顶、坡约 43°、深出檐、朱红圆柱两对、金头的桁和棟木、千木、鰹木 5 根：照着正面仰拍那张定的比例，误差约一到两成。
【推测】社殿侧面和背面、本殿、授与所的样子；石、绘马架、手水舍的位置；台地高 1.05 m（实地石阶更长）。
"""
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m16_tenku", S + "/m16_tenku.py")
TK = importlib.util.module_from_spec(spec)
sys.modules["m16_tenku"] = TK
spec.loader.exec_module(TK)
SR, WT, K, PG, X, BA = TK.SR, TK.WT, TK.K, TK.PG, TK.X, TK.BA

import bpy
import numpy as np

pi, cos, sin, TAU = math.pi, math.cos, math.sin, 2 * math.pi
arr, mix, rgb, pick, unit, ss, nz, UP, SIDES, PART = TK.arr, TK.mix, TK.rgb, TK.pick, TK.unit, TK.ss, TK.nz, TK.UP, TK.SIDES, TK.PART
line, put, close = TK.line, TK.put, TK.close

BOX = (-18, 18, -32, 22)
Y0 = -27.3                                           # 停车场圆盘到这里为止，往里才是能走的地面
TH = 1.05                                            # 台地高
TX, TY = 12.4, (-8.0, 14.0)                          # 台地：|x| ≤ TX，y 从石阶顶到木平台
STEP_ = (-9.9, -8.0)
DK = (-8.0, 8.0, 14.0, 21.4, TH + .15)               # 展望台
PZ = TH + .36                                        # 社殿石台面
RED = ["#C7332A", "#BE2D26", "#D03B30"]
DEEPRED = ["#A8241F", "#9E201C", "#B12A23"]
SLATE = ["#3E4A56", "#38434E", "#45525F"]
DARK = ["#2B323A", "#262C33", "#303840"]
GOLD, INK = SR.GOLD, SR.INK
VOLC = ["#8C8580", "#7F7873", "#989089", "#746D69"]                       # 灰熔岩切石
LAVA = ["#5E5552", "#6B5A52", "#4F4A49", "#74625A", "#5A4C47"]
ROAD = [(0, -27.9), (0, -24.4), (-.5, -20.6), (-1.7, -17.0), (-2.0, -14.0), (-.9, -11.6), (0, -9.75)]
KF = {}


class Black(SR.Style):
    """小御嶽的黑屋顶：瓦棒铜板涂黑，博风、椽子青灰发黑，金件。"""

    def __init__(s):
        super().__init__("n")
        s.red, s.deep, s.tip = SLATE, DARK, GOLD
        r, d, hi = SLATE[2], DARK[0], "#7F8A92"
        s.tin_rim = [(0, .02, .012, -.07, "#59626A", "copper"), (.012, -.07, .05, -.09, "#23282D", "copper"), (.05, -.08, .07, -.22, "#1E2226", "lacquer"), (.07, -.22, .16, -.23, "#15181B", "iron"), (.15, -.21, .165, -.40, r, "lacquer"), (.165, -.40, .31, -.40, d, "lacquer"), (.31, -.40, .31, -.18, d, "lacquer")]
        s.tin_verge = [(0, .10, .012, -.05, "#59626A", "copper"), (.012, -.05, .07, -.07, "#23282D", "copper"), (.06, -.05, .07, -.15, hi, "lacquer"), (.07, -.15, .085, -.17, "#22272C", "lacquer"), (.085, -.16, .095, -.27, "#A3ABB0", "lacquer"), (.095, -.27, .11, -.29, "#22272C", "lacquer"),
                       (.11, -.28, .12, -.40, hi, "lacquer"), (.12, -.40, .17, -.41, "#1A1D21", "iron"), (.16, -.39, .165, -.66, r, "lacquer"), (.165, -.66, .25, -.66, d, "lacquer"), (.25, -.66, .25, -.20, d, "lacquer")]

    def cover(s, kind, seed, moss=0.0):
        def fn(x, a, t):
            n1, n2 = nz(x, a, .30, 3 + seed), nz(x * 1.8, a * .25, 1.0, 4 + seed)
            c = mix("#353B42", "#4D565E", np.clip(.5 + .9 * n1 + .2 * (t - .5), 0, 1))
            c = mix(c, "#6A737A", np.clip(1.5 * (n2 - .12), 0, .5))                         # 晒灰的水道子
            return mix(c, "#5E5048", np.clip(1.4 * (-n2 - .18), 0, .4))
        return fn

    def prep(s, f, kind):
        f.far_rim, f.far_verge = [(0, .02, .16, -.4, "#2B3036", "iron")], [(0, .02, .1, -.6, "#4A545E", "iron")]
        return f


# ============================================================================ 地面
def fields():
    if KF:
        return KF
    P = BA.spline_open(np.array(ROAD, float), .3)
    KF["road"] = BA.Field(lambda Q: BA.line_dist(Q, P) - 1.95, -18.2, 18.2, -32.2, 22.2, .15)
    KF["P"] = P

    def bare(Q):                                                                         # 露出来的熔岩（<0）
        x, y = Q.T
        d = KF["road"](x, y)
        return .52 - nz(x, y, .42, 303) - .45 * nz(x, y, 1.3, 304) + .9 * (1 - ss(.3, 1.6, d)) + .8 * ss(-3, 0, y - 18.5)
    KF["bare"] = BA.Field(bare, -18.2, 18.2, -32.2, 22.2, .15)
    return KF


def zk(x, y):
    """台地外面的地：贴着参道平，两边林地有起伏，外沿落回 0。"""
    x, y = np.asarray(x, float), np.asarray(y, float)
    f = fields()
    off = ss(.0, 1.8, f["road"](x, y))
    k = off * ss(-27.2, -24.6, y) * (1 - ss(-10.8, -9.2, y) * (np.abs(x) < 4))
    z = .045 + .010 * nz(x, y, .8, 305) + k * (.12 + .20 * nz(x, y, .16, 306) + .07 * nz(x, y, .6, 307))
    z = z + k * .22 * np.exp(-(((np.abs(x) - 9.5) / 4) ** 2 + ((y + 17.5) / 5) ** 2))
    e = np.minimum(np.minimum(x + 18, 18 - x), 22 - y)
    return np.maximum(.03 + (z - .03) * ss(.1, 2.6, e), .022)


def z1(x, y):
    return float(zk(np.float64(x), np.float64(y)))


def soil(V, N):
    x, y, z = V.T
    n1, n2 = nz(x, y, .22, 311), nz(x, y, .9, 312)
    c = mix("#6F4C40", "#936A57", np.clip(.5 + n1 + .3 * n2, 0, 1))
    c = mix(c, "#54484A", np.clip(1.2 * (n2 - .10), 0, .55))                                # 黑砂一片片
    return mix(c, "#A87B62", np.clip(1.1 * (-n2 - .12), 0, .45))


def scoria(V, N):
    c = WT.basalt(V, N, 3)
    return mix(c, "#7A5548", np.clip(.35 + .9 * nz(V[:, 0], V[:, 1], .7, 313), 0, .75))


def k_ground(others):
    """参道两边的火山砾地，熔岩成片露头；停车场圆盘底下另铺一层贴地的（不能走，免得盖过车场的路面高度）。"""
    a = WT.Asm("GROUND_komitake", 1701)
    g, f = a.rng, fields()
    hole = WT.rect(-TX + .45, TX - .45, TY[0] + .45, TY[1] - .2, 1.6)
    lines = []
    for P, c in f["bare"].contour(.0, .8):
        lines += BA.runs(P, (WT.sdf(P, hole) > .5) & (P[:, 1] > Y0 + .4), c)
    pts = BA.jitter_grid(g, -18, 18, Y0, 22, .95)
    P2, tris = WT.plate_mesh(WT.rect(-18, 18, Y0, 22, 1.4), [hole], lines, pts, .12)
    S1, bare_, on, edge = WT.snap(P2, tris, f["bare"], relax=2)
    bare_ = WT.islands(S1, tris, bare_, .5)
    S1[:, 0] = np.clip(S1[:, 0], -18, 18)
    V = np.column_stack([S1, zk(*S1.T)])
    V[:, 2] += .05 * ss(0, .35, -f["bare"](*S1.T)) * (.6 + nz(V[:, 0], V[:, 1], 1.4, 314)) * (f["road"](*S1.T) > .3)
    WT.lay(a, V, tris, lambda c, n: np.where(bare_, "lava", "gravel"), {"gravel": soil, "lava": scoria}, occ=.9, steep=())
    WT.strew(a, V, tris, edge, 1702, 260, 0, side=.35, pal=("#6B5249", "#574B49", "#7F6255", "#8C7468"))
    ob = close(a, others, 1.2, walk=1.0)
    b = WT.Asm("APRON_komitake", 1703)
    G = np.stack(np.meshgrid(np.linspace(-18, 18, 25), np.linspace(-32, Y0 + .1, 5)), -1).reshape(-1, 2)
    V = np.column_stack([G, np.full(len(G), .016)])
    F = [(j * 25 + i, j * 25 + i + 1, j * 25 + i + 26, j * 25 + i + 25) for j in range(4) for i in range(24)]
    b.paint(K.Piece(V, F, None, np.array([V[i][:2] for q in F for i in q])), soil(V, None), "gravel")
    close(b, (), 0)
    # 台地面
    c = WT.Asm("TERRACE_komitake", 1704)
    P2, tris = WT.plate_mesh(WT.rect(-TX + .1, TX - .1, TY[0] - .02, TY[1] + .3, 1.4), (), (), BA.jitter_grid(g, -TX, TX, TY[0], TY[1], 1.0), .12)
    V = np.column_stack([P2, TH + .006 * nz(P2[:, 0], P2[:, 1], .7, 315)])
    WT.lay(c, V, tris, lambda q, n: np.full(len(q), "gravel"), {"gravel": lambda V, N: mix(soil(V, N), "#A08E82", .38)}, occ=.9)
    close(c, others, 1.4, walk=TH + .3)
    return ob


def k_plants():
    """高山上零星的草：红褐的虎杖、贴地的枯草，长在石缝和墙脚。"""
    a = WT.Asm("GRASS_komitake", 1711)
    g, f = a.rng, fields()
    Q = np.column_stack([g.uniform(-17.4, 17.4, 5200), g.uniform(Y0 + .6, 21.4, 5200)])
    d = np.minimum(WT.sdf(Q, WT.rect(-TX, TX, *TY)), WT.sdf(Q, WT.rect(DK[0], DK[1], DK[2], DK[3])))
    ok = (f["road"](*Q.T) > .45) & (d > .25) & (g.random(len(Q)) < np.clip(.10 + 1.1 * nz(*Q.T, .6, 321) + .5 * np.exp(-(d - .3) / .4), 0, 1))
    B = np.column_stack([Q[ok], zk(*Q[ok].T) - .02])[:760]
    m = 8
    R = np.repeat(B, m, 0) + np.column_stack([g.normal(0, .06, (len(B) * m, 2)), np.zeros(len(B) * m)])
    c = np.where((np.repeat(g.random(len(B)), m) < .55)[:, None], TK.shades(g, ["#A98F5A", "#BFA468", "#8E7A4C"], len(R)), TK.shades(g, ["#7D8648", "#6E7A42", "#93934F"], len(R)))
    TK.blades(a, R, np.repeat(g.uniform(.10, .26, len(B)), m) * g.uniform(.6, 1.1, len(R)), .020, c, .7, .03, False)
    i = g.permutation(len(B))[:90]                                                        # 虎杖
    for x, y, z in B[i]:
        n = int(g.integers(9, 16))
        t = g.uniform(0, TAU, n)
        L = np.stack([np.cos(t), np.sin(t), g.uniform(.2, .9, n)], 1)
        BA.leaves(a, np.tile([x, y, z + .03], (n, 1)) + L * g.uniform(.02, .12, (n, 1)), L, g.uniform(.08, .14, n), g.uniform(.05, .08, n), BA.shades_of(g, ("#8C4A32", "#A8613A", "#7F7A3E", "#6E7E40"), n, .08), nrm=L + UP, sway=.01, fold=.15)
    return close(a, (), 0)


# ============================================================================ 参道
def red_fence(A, rng, tag, P, zf, h=.92, step=1.55, solid=True):
    """朱红木栅：黑脚黑帽的方柱，上下两道横木，中间一片片竖板，板头留一排小缝。P 平面折线（已按柱距取好点）。"""
    n = len(P)
    z = [float(zf(*q)) if callable(zf) else zf for q in P]
    for i in range(n):
        x, y = P[i]
        if i < n - 1:
            t = math.atan2(P[i + 1][1] - y, P[i + 1][0] - x)
        with A.at((x, y, z[i]), yaw=t):
            SR.beam(A, rng, (0, 0, -.25), (0, 0, h + .08), .115, .115, RED, up=(0, -1, 0), lite=False)
            SR.cube(A, rng, (0, 0, .07), (.135, .135, .16), [INK])
            SR.cube(A, rng, (0, 0, h + .10), (.15, .15, .05), [INK], top=.55)
    for i in range(n - 1):
        p, q = arr(*P[i], z[i]), arr(*P[i + 1], z[i + 1])
        L = float(np.linalg.norm((q - p)[:2]))
        yaw = math.atan2(q[1] - p[1], q[0] - p[0])
        d = (q - p) / L
        for v, w, t in ((h - .02, .085, .07), (h * .60, .05, .055), (.16, .06, .08)):
            SR.beam(A, rng, p + UP * v, q + UP * v, w, t, RED, lite=True)
        m = max(3, int(round((L - .12) / .175)))
        for j in range(m):
            u = .06 + (L - .12) * (j + .5) / m
            c = p + d * u
            SR.beam(A, rng, c + UP * .17, c + UP * (h - .05), (L - .12) / m - .034, .024, RED if j % 5 else DEEPRED, up=(-sin(yaw), cos(yaw), 0), lite=True)
        if solid:
            c = (p + q) / 2
            SR.solid(A, "%s%d" % (tag, i), (c[0], c[1], c[2] + h / 2), (L, .13, h + .3), yaw)


def lamp_post(A, rng, tag, p, yaw=0.0, h=1.5):
    """参道灯：朱柱、方灯室、铜绿四坡小顶。"""
    with A.at(p, yaw=yaw):
        SR.stone(A, rng, (0, 0, .03), (.34, .34, .22), VOLC)
        SR.beam(A, rng, (0, 0, .10), (0, 0, h), .135, .135, RED, up=(0, -1, 0), lite=False)
        SR.cube(A, rng, (0, 0, h + .02), (.42, .42, .055), RED)
        w, z0, z1_ = .145, h + .05, h + .38
        for k in range(4):
            with A.at(yaw=k * pi / 2):
                SR.quad(A, -w, w, z0, z1_, -w, "#FFF1CF", "lamp", rng)
                SR.beam(A, rng, (-w, -w, z0 - .01), (-w, -w, z1_ + .02), .034, .034, RED, up=(0, -1, 0))
                SR.rods(A, rng, [(0, z0, 0, z1_), (-w, z0 + .11, w, z0 + .11), (-w, z0 + .22, w, z0 + .22)], -w, .014, .012, RED)
        r0, r1 = .36, .05
        a_, b_ = [(-r0, -r0), (r0, -r0), (r0, r0), (-r0, r0)], [(-r1, -r1), (r1, -r1), (r1, r1), (-r1, r1)]
        V = [(x, y, z1_ + .00) for x, y in a_] + [(x * 1.02, y * 1.02, z1_ + .045) for x, y in a_] + [(x * 2.6, y * 2.6, z1_ + .15) for x, y in b_] + [(x, y, z1_ + .24) for x, y in b_]
        F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(3) for j in range(4)] + [(12, 13, 14, 15), (3, 2, 1, 0)]
        A.add(K.Piece(V, F, [.3] * 14).box_uv(rng), "#4F9A78", "bronze")
        A.add(K.lathe([(.035, 0), (.05, .03), (.03, .07), (.004, .10)], 7).move(0, 0, z1_ + .235), "#4F9A78", "bronze", True)
        SR.solid(A, tag, (0, 0, h / 2 + .2), (.24, .24, h + .5))
        SR.mark(A, "lantern", tag, (0, 0, h + .20), r=5.5, reach=5.5)


def gate_torii(A, rng, H=5.2, S_=4.2, lean=.068, r=.215):
    """参道口的红鸟居：粗柱内倾、黑脚，贯粗而高，岛木和笠木贴得近，上面压一层厚黑顶，两头只微微翘；金框额跨在岛木和贯上。比例照正面照：高 = 柱脚距 × 1.25，笠木 = × 1.52，贯心在 0.78 高处。"""
    zt, zn, x0, n = H * .885, H * .775, S_ / 2, 18
    for s in SIDES:
        zs = np.r_[-.4, 0, .42, .9, 1.6, 2.3, 3.0, 3.7, zt]
        p = K.tube(np.stack([s * (x0 - lean * zs), 0 * zs, zs], 1), np.interp(zs, [0, zt], [r, r * .93]), n, rng, .004, caps=False)
        c = np.repeat(np.stack([pick(rng, RED, .02) for _ in zs]), n, 0)
        f = nz(p.V[:, 0] * 3 + p.V[:, 1] * 4, p.V[:, 2], 1.1, 351 + (s > 0))
        A.paint(p, mix(mix(c, "#DB7B66", np.clip(.8 * (f - .18), 0, .35)), "#7E1C18", np.clip(-1.2 * (f + .14), 0, .45)), "lacquer", True)
        zw = np.r_[-.4, .05, .36, .43, .45]                                                 # 黑脚
        q = K.tube(np.stack([s * (x0 - lean * zw), 0 * zw, zw], 1), r * arr(1.24, 1.24, 1.20, 1.16, 1.02), n, rng, .003, caps=False)
        A.paint(q, np.repeat(np.stack([mix(rgb("#2C292A"), "#7E6A5C", t) for t in (.6, .5, .12, 0, .1)]), n, 0), "iron", True)
        with A.at((s * x0, 0, 0)):
            SR.stone(A, rng, (0, 0, .02), (.80, .80, .14), VOLC)
        for e in SIDES:                                                                     # 楔
            x = s * (x0 - lean * zn) + e * (r + .10)
            SR.cube(A, rng, (x, 0, zn + .20), (.22, .19, .085), RED)
        for q in (1.1, 3.1):
            SR.solid(A, "torii%d%d" % (s > 0, q), (s * (x0 - lean * q), 0, q), (2 * r + .06, 2 * r + .06, 2.1))
    SR.beam(A, rng, (-S_ * .705, 0, zn), (S_ * .705, 0, zn), .17, .33, RED, lite=False)
    SR.beam(A, rng, (0, 0, zn + .1), (0, 0, zt + .05), .19, .16, RED, up=(0, -1, 0))
    SR.lintel(A, rng, S_ * .735, zt + .115, .32, .25, RED, "lacquer", .025, .05, n=14, e=3.4)
    SR.lintel(A, rng, S_ * .755, zt + .300, .40, .13, RED, "lacquer", .030, .03, n=14, e=3.4)
    SR.lintel(A, rng, S_ * .770, zt + .430, .52, .14, [INK, "#2C292B"], "lacquer", .036, .04, n=14, e=3.4)
    V = [(-S_ * .765, 0, zt + .565), (S_ * .765, 0, zt + .565), (S_ * .772, .27, zt + .47), (-S_ * .772, .27, zt + .47), (-S_ * .772, -.27, zt + .47), (S_ * .772, -.27, zt + .47)]
    A.add(K.Piece(V, SR.SH.orient(V, [(0, 1, 2, 3), (4, 5, 1, 0)])).box_uv(rng), "#33373C", "copper")
    SR.plaque(A, rng, (0, -.36, zt + .02), .50, .76, "小御嶽", .10, "#D8C48C", "#2A2320", GOLD, .20)
    SR.solid(A, "torii_n", (0, 0, zn), (S_ * 1.41, .2, .36))
    SR.solid(A, "torii_k", (0, 0, zt + .30), (S_ * 1.54, .5, .60))


def name_board(A, rng, tag, p, yaw=0.0, h=2.9, w=.62, small="参道", stones=True):
    """白木大牌“小御嶽神社”：顶上一道红日弧、一座小富士，下面黑脚。"""
    with A.at(p, yaw=yaw):
        t = .13
        SR.cube(A, rng, (0, 0, h / 2 + .06), (w, t, h - .12), ["#F2EFE7"], "white")
        for s in SIDES:
            SR.beam(A, rng, (s * (w / 2 + .02), 0, -.3), (s * (w / 2 + .02), 0, h + .02), .055, t + .03, ["#DAD5C8", "#E3DED2"], "wood", up=(0, -1, 0), lite=False)
        SR.cube(A, rng, (0, 0, h + .03), (w + .16, t + .10, .05), ["#8F8B82"], "copper", top=.85)
        SR.cube(A, rng, (0, 0, .10), (w + .10, t + .08, .34), [INK])
        y = -t / 2 - .010
        b = np.linspace(.12 * pi, .88 * pi, 13)                                            # 红弧
        c = h - .40
        ring = np.concatenate([np.stack([.215 * np.cos(b), .215 * np.sin(b)], 1), np.stack([.170 * np.cos(b[::-1]), .170 * np.sin(b[::-1])], 1)]) + (0, c - .02)
        m = 13
        V = np.column_stack([ring[:, 0], np.full(2 * m, y), ring[:, 1]])
        A.add(K.Piece(V, [(i, i + 1, 2 * m - 2 - i, 2 * m - 1 - i) for i in range(m - 1)]).box_uv(), "#C62F2A", "iron")
        A.add(SR.face2([(-.15, c), (.15, c), (.05, c + .12), (-.05, c + .12)], y), "#3E5F92", "iron")
        A.add(SR.face2([(-.075, c + .09), (-.02, c + .075), (.02, c + .09), (.075, c + .09), (.05, c + .122), (-.05, c + .122)], y - .006), "#FBFAF5", "iron")
        k = min(w * .66, (h - 1.15) / 5 * .92)
        SR.text(A, "小御嶽神社", k, (0, -t / 2, c - .10 - 5 * k * 1.06 / 2), "#1F1B1C", .012)
        if small:
            for i, ch in enumerate(small):
                SR.text(A, ch, .15, ((i - .5) * .20, -t / 2, .42), "#1F1B1C", .012)
        SR.solid(A, tag, (0, 0, h / 2), (w + .1, t + .1, h))


def k_path():
    """参道：水泥路面，左半深右半浅、三米一道伸缩缝；朱红栅栏夹道，绿顶红灯柱；黑脚红鸟居、金额；白木大牌。"""
    rng = np.random.default_rng(1721)
    A = SR.Asm()
    V, F, s, u, Q, o, ww = TK.ribbon(ROAD, [3.9, 3.9, 3.7, 3.6, 3.7, 4.2, 4.8], 8, .35)
    zf = .074
    c = np.where((u + .10 * np.sin(s * .5) < -.05)[:, None], mix("#7E7C7A", "#8C8986", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 331), 0, 1)), mix("#A9A49B", "#BAB5AB", np.clip(.5 + nz(V[:, 0], V[:, 1], .8, 332), 0, 1)))
    c = mix(c, "#6E5A50", np.clip(.75 * ss(.70, 1.0, np.abs(u)) + .3 * nz(V[:, 0], V[:, 1], 1.7, 333), 0, .75))                    # 两边积的火山灰
    A.paint(K.Piece(np.column_stack([V, np.full(len(V), zf)]), F, None, np.array([(V[i][0], V[i][1]) for q in F for i in q])), c, "step", True)
    n = len(Q)
    for e in SIDES:                                                                         # 路边露出的侧面
        P = Q + o * e * (ww / 2)[:, None]
        E = np.concatenate([np.column_stack([P, np.full(n, zf)]), np.column_stack([P, np.full(n, -.05)])])
        G = [((i, i + 1, n + i + 1, n + i) if e < 0 else (i + 1, i, n + i, n + i + 1)) for i in range(n - 1)]
        A.add(K.Piece(E, G[:]).box_uv(rng), "#8C867C", "step")
    for i in range(6, n - 2, 9):
        a, b = Q[i] - o[i] * ww[i] / 2 * .97, Q[i] + o[i] * ww[i] / 2 * .97
        d = unit(np.array([o[i][1], -o[i][0]])) * .012
        A.add(K.Piece([(*(a - d), zf + .005), (*(a + d), zf + .005), (*(b + d), zf + .005), (*(b - d), zf + .005)], [(0, 1, 2, 3)]).box_uv(), "#5A524C", "step")
        g = A.g
    for x, y in ((.8, -21.2),):                                                            # 井盖
        A.add(K.lathe([(.31, .0), (.31, .012), (.27, .014), (.001, .014)], 16).move(x, y, zf - .002), "#5A5E60", "iron")
        for k in range(8):
            t = k * TAU / 8
            SR.cube(A, rng, (x + .17 * cos(t), y + .17 * sin(t), zf + .014), (.09, .03, .008), ["#6B7072"], "iron", yaw=t)
    path = put(A, "ROAD_komitake", occ=.4, strength=.5, walk=.5)

    A = SR.Asm()
    # 鸟居
    with A.at((0, -23.6, zf)):
        gate_torii(A, rng)
    P = fields()["P"]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = unit(np.gradient(P, axis=0))
    side = np.stack([-t[:, 1], t[:, 0]], 1)
    for e, a0, a1 in ((1, 5.4, 17.6), (-1, 4.0, 17.9)):                                        # e=1 左边
        m = int(round((a1 - a0) / 1.52))
        q = np.linspace(a0, a1, m + 1)
        R = np.array([[np.interp(v, s, P[:, k]) + e * np.interp(v, s, side[:, k]) * (2.26 + .5 * ss(15, 18, v)) for k in (0, 1)] for v in q])
        red_fence(A, rng, "fence%d_" % (e > 0), R, zk)
    for i, (x, y) in enumerate(((2.86, -24.9), (-2.86, -24.9), (2.55, -18.4), (-4.55, -16.2), (1.05, -12.6), (-4.45, -12.9))):
        lamp_post(A, rng, "klamp%d" % i, (x, y, z1(x, y)), rng.uniform(-.04, .04))
    name_board(A, rng, "board0", (-4.75, -25.2, z1(-4.75, -25.2)), .16, 2.9)
    name_board(A, rng, "board1", (1.55, -14.3, z1(1.55, -14.3)), -.04, 2.7, .60, "")
    return [path, put(A, "GATE_komitake", occ=.5)]


def k_wood():
    """参道两旁：熔岩块垒的矮石列、大块火山岩，落叶松露在外面的根盘；林子由 MARK_tree 种。"""
    a = WT.Asm("ROCKS_komitake", 1731)
    r = a.rng
    rows = [[(-4.0, -23.3), (-5.6, -22.0), (-7.9, -21.6), (-10.4, -22.2), (-13.4, -21.8)], [(-5.2, -18.9), (-7.4, -18.2), (-10.2, -18.6), (-13.0, -17.6), (-15.8, -18.0)], [(-5.4, -13.9), (-8.0, -13.2), (-11.0, -13.8), (-14.4, -13.0)],
            [(3.7, -22.0), (6.0, -21.2), (8.6, -21.6), (12.0, -20.8), (15.4, -21.4)], [(3.0, -17.0), (5.8, -16.2), (9.0, -16.8), (12.6, -16.0)], [(2.6, -12.4), (5.4, -12.0), (9.4, -12.6), (13.6, -11.8)]]
    for P in rows:
        for x, y in BA.resample(np.array(P, float), .62, False):
            if r.random() < .16:
                continue
            w = r.uniform(.34, .74)
            h = w * r.uniform(.55, .85)
            x, y = x + r.normal(0, .07), y + r.normal(0, .09)
            WT.stone_at(a, x, y, z1(x, y) - h * .30, (w * 1.15, w * .8, h), base=LAVA[int(r.integers(5))], moss=.0, near=.9)
    big = [(-5.7, -24.6, 1.25, .95, .85), (-3.9, -20.4, .9, .7, .62), (4.6, -24.6, 1.5, 1.1, 1.0), (6.0, -23.7, .9, .7, .6), (-9.2, -24.4, 1.6, 1.2, 1.1), (10.4, -24.2, 1.3, 1.0, .9), (-15.2, -21.8, 1.9, 1.3, 1.35), (15.8, -18.4, 1.8, 1.4, 1.3), (4.4, -13.9, 1.1, .8, .7), (-6.4, -11.2, 1.3, .9, .85), (-15.6, -10.4, 1.7, 1.3, 1.2), (15.4, -7.2, 1.5, 1.2, 1.0),
           (-15.0, 3.2, 1.6, 1.2, 1.1), (15.6, 6.4, 1.8, 1.2, 1.2), (-14.8, 14.6, 1.6, 1.3, 1.1), (14.4, 15.6, 1.5, 1.1, 1.0), (-11.4, 18.8, 1.7, 1.2, 1.1), (11.6, 19.6, 1.4, 1.1, .9)]
    for i, (x, y, w, d, h) in enumerate(big):
        BA.rock(a, r, (x, y, z1(x, y) - .22 * h), (w, d, h * 1.15), r.uniform(0, TAU), base=LAVA[i % 5], moss=.02, n=14, bevel=.07)
        if h > .6:
            WT.solid(a, TK.COLL, "rock", (x, y, h * .4), (w * .8, d * .8, h * .9))
    for x, y, kind, h in TREES:                                                            # 根盘
        if kind != "larch" or y > -10:
            continue
        z = z1(x, y)
        t0 = r.uniform(0, TAU)
        for i in range(6):
            t = t0 + i * TAU / 6 + r.normal(0, .22)
            L = r.uniform(.45, .95)
            e, sd = arr(cos(t), sin(t), 0), arr(-sin(t), cos(t), 0) * r.normal(0, .14)
            Q = [arr(x, y, z + .34) + e * .08, arr(x, y, z + .13) + e * .24, arr(x, y, z + .04) + e * L * .6 + sd, arr(x, y, z - .09) + e * L + sd * 1.6]
            Q = [q if i_ < 2 else arr(q[0], q[1], z1(q[0], q[1]) + (.025 if i_ == 2 else -.06)) for i_, q in enumerate(Q)]
            a.put(K.tube(Q, [.10, .085, .055, .02], 6, r, .05, caps=False), "bark", "#8E8072", .06, smooth=True)
    return close(a, (), .7)


TREES = [(-6.0, -23.4, "larch", 7.5), (-8.2, -20.4, "larch", 8.0), (-5.6, -20.9, "larch", 6.6), (-11.6, -23.8, "larch", 7.4), (-13.6, -19.8, "larch", 8.0), (-7.4, -16.2, "larch", 7.2), (-10.6, -15.6, "larch", 7.6), (-15.8, -15.6, "larch", 7.0), (-13.2, -10.8, "larch", 6.6), (-6.7, -13.0, "spruce", 6.4),
         (5.0, -20.2, "larch", 7.4), (7.6, -23.0, "larch", 7.8), (10.2, -19.4, "larch", 8.0), (13.2, -22.8, "larch", 7.4), (7.0, -17.4, "larch", 7.0), (11.0, -14.4, "larch", 7.2), (15.2, -14.8, "larch", 7.4), (6.4, -13.6, "spruce", 6.2), (14.6, -10.0, "larch", 6.6), (16.0, -24.4, "spruce", 6.0),
         (-15.6, -3.6, "larch", 6.4), (-16.0, 7.6, "larch", 6.6), (15.8, 1.0, "larch", 6.4), (15.6, 11.2, "larch", 6.0), (-10.8, 12.4, "spruce", 5.4), (10.9, 11.9, "larch", 6.0), (-13.2, 20.2, "larch", 5.0), (13.4, 20.4, "larch", 5.0)]


# ============================================================================ 台地
def k_terrace():
    """台地：火山石野面墙四面围起，压顶石，正面朱红栅栏，两侧和后面圆木栏；石阶六级，石灯笼一对，狛犬一对；切石参道。"""
    a = WT.Asm("WALL_komitake", 1741)
    r = a.rng
    gate = 2.6
    segs = [((-gate, TY[0]), (-TX, TY[0])), ((-TX, TY[0]), (-TX, TY[1])), ((TX, TY[1]), (TX, TY[0])), ((TX, TY[0]), (gate, TY[0])), ((-TX, TY[1]), (DK[0] - .1, TY[1])), ((DK[1] + .1, TY[1]), (TX, TY[1])), ((DK[0], TY[1]), (DK[1], TY[1]))]
    for i, (p, q) in enumerate(segs):
        BA.rubble(a, r, [p, q], -.12, TH - .04, (.60, .42), .10, .14, "#6A5C56", .08, back="#3A3230") if i < 6 else a.put(K.Piece([(q[0], TY[1] + .02, -.1), (p[0], TY[1] + .02, -.1), (p[0], TY[1] + .02, TH), (q[0], TY[1] + .02, TH)], [(0, 1, 2, 3)]).box_uv(r), "rock", "#5A4E4A", .02)
        c = (arr(*p) + arr(*q)) / 2
        WT.solid(a, TK.COLL, "wall", (c[0], c[1], TH / 2 - .1), (math.dist(p, q) + .3, .34, TH + .1), math.atan2(q[1] - p[1], q[0] - p[0]))
        if i < 6:                                                                          # 压顶
            d = unit(arr(*q) - arr(*p))
            nrm = arr(-d[1], d[0]) * .02
            WT.kerb(a, arr(*p) + nrm, arr(*q) + nrm, .40, .15, 1.0, ["#857B75", "#786F6A", "#918680", "#6C6460", "#7F7570"], z=TH - .05)
    for x, y in ((-TX, TY[0]), (TX, TY[0]), (-TX, TY[1]), (TX, TY[1])):                          # 角石
        for z in (0, .36, .70):
            WT.stone_at(a, x, y, z - .05, (.62, .58, .42), base=LAVA[int(r.integers(5))], moss=.1, yaw=r.normal(0, .08), near=.9)
    zf = TH + .10
    WT.logs(a, TK.COLL, "tlog", [(-TX + .02, TY[0] + 1.6), (-TX + .02, TY[1] - .1)], zf, .78, 1.9, r=.058)
    WT.logs(a, TK.COLL, "tlog", [(TX - .02, TY[0] + 1.6), (TX - .02, TY[1] - .1)], zf, .78, 1.9, r=.058)
    for s in SIDES:
        WT.logs(a, TK.COLL, "tlog", [(s * (TX - .1), TY[1] - .02), (s * (DK[1] + .25), TY[1] - .02)], zf, .78, 1.9, r=.058)
        WT.logs(a, TK.COLL, "olog", [(s * 9.0, 21.3), (s * 13.0, 21.4), (s * 17.0, 20.6), (s * 17.3, 12.0), (s * 17.3, 0.0), (s * 17.3, -12.0), (s * 17.2, -25.6)], zk, .72, 2.2, r=.055)
    ob = close(a, (), .8)

    rng = np.random.default_rng(1742)
    A = SR.Asm()
    SR.stairs(A, rng, "kstep", -2.25, 2.25, STEP_[0], STEP_[1], .074, TH + .03, 6, .36, VOLC, "step", 1.5)
    for s in SIDES:                                                                        # 石阶扶手
        P = [(s * 1.55, STEP_[0] - .25, .074), (s * 1.55, STEP_[1] + .25, TH + .03)]
        SR.beam(A, rng, arr(*P[0]) + UP * .86, arr(*P[1]) + UP * .86, .06, .05, RED, lite=False)
        for q in (0, .5, 1):
            c = arr(*P[0]) + (arr(*P[1]) - arr(*P[0])) * q
            SR.beam(A, rng, c - UP * .05, c + UP * .86, .07, .07, RED, up=(0, -1, 0), lite=False)
        SR.solid(A, "krail%d" % (s > 0), (s * 1.55, (P[0][1] + P[1][1]) / 2, TH / 2 + .4), (.08, 2.4, 1.6))
    for s in SIDES:                                                                        # 正面朱栅
        m = 6
        red_fence(A, rng, "tf%d_" % (s > 0), [(s * (2.75 + (TX - 2.9) * i / m), TY[0] + .02) for i in range(m + 1)], TH + .10, .84)
        red_fence(A, rng, "tg%d_" % (s > 0), [(s * (TX - .02), TY[0] + .1), (s * (TX - .02), TY[0] + 1.55)], TH + .10, .84)
    SR.deck(A, "ktop", [[(-2.25, STEP_[1] - .1, TH + .03), (2.25, STEP_[1] - .1, TH + .03)], [(-2.25, STEP_[1] + .5, TH + .03), (2.25, STEP_[1] + .5, TH + .03)]])
    z = TH + .034
    SR.PG.slabs(A, rng, -1.8, 1.8, TY[0], -2.3, z, (1.05, .72), VOLC)
    A.add(K.Piece([(-1.82, TY[0], TH + .018), (1.82, TY[0], TH + .018), (1.82, -2.3, TH + .018), (-1.82, -2.3, TH + .018)], [(0, 1, 2, 3)]).box_uv(), "#5E514B", "step")
    SR.PG.slabs(A, rng, 1.9, 7.4, -3.7, -2.5, z, (.95, .60), VOLC)
    SR.PG.slabs(A, rng, -7.0, -1.9, -4.5, -3.4, z, (.95, .55), VOLC)
    for s in SIDES:                                                                        # 狛犬座
        with A.at((s * 3.3, -6.3, TH)):
            SR.stone(A, rng, (0, 0, .06), (1.20, 1.40, .34), VOLC)
            SR.stone(A, rng, (0, 0, .42), (.92, 1.12, .40), VOLC)
            SR.stone(A, rng, (0, 0, .70), (1.04, 1.24, .16), VOLC)
            SR.text(A, "奉納", .19, (0, -.560, .42), "#3A3431", .008)
            SR.solid(A, "koma%d" % (s > 0), (0, 0, .9), (1.0, 1.2, 1.9))
    st = put(A, "STEP_komitake", occ=.6)
    SR.toros(rng, "kt", [(s * 3.35, -10.9, z1(s * 3.35, -10.9) - .02, .86) for s in SIDES], "a", col=("#8F8984", "#827C77", "#9A948E"), moss=.25)
    if not TK.DRAFT:                                                                       # 两只石灯笼共用一份网格，省出来的给狛犬
        a_, b_ = (next(o for o in TK.COLL.objects if o.name.startswith("kt_Toro%d" % q)) for q in (0, 1))
        b_.data = a_.data
    return [ob, st]


# ============================================================================ 狛犬
# 一对新雕的石狮（北口本宫等处仍用 m5_pagoda.komainu）：身子连鬃毛只存一份 CLUMP_koma_0，阿形、吽形各一张脸，实例摆在 BED_koma 的 at 里。
# 花岗石灰，斧凿的细麻点画在 TEX_M16_komitake_Koma 上；凹处积灰发暗，青苔只长在朝天的面和窝里。
HEAD = (0, -.175, .865)


def tex_koma():
    """花岗石：一格 0.5 m。浅灰底，黑白细麻点，几道顺着凿的短痕。"""
    def paint():
        p = K.Painter("TEX_M16_komitake_Koma", 512, .5, "#B6B2A7", seed=1641)
        t = ["#BEBAAF", "#ADA99E", "#B3AFA5", "#C3BFB4"]
        p.strokes(60, (.12, .30), (.06, .16), t, ang=(1.2, .8), brush="wash", alpha=.8, brk=(.3, .7))
        p.strokes(420, (.02, .06), (.006, .014), t, ang=(1.3, .5), brush="dry", grain=.10, jit=.02, brk=(.2, .8))
        p.strokes(1300, (.002, .0045), (.0016, .0035), ["#A19D92", "#99958B", "#A6A298"], ang=(0, 2), brush="dab", brk=(.2, .5))
        p.strokes(1100, (.0025, .006), (.002, .005), ["#C8C4B8", "#CCC8BC"], ang=(0, 2), brush="dab", brk=(.5, .9))
        p.strokes(70, (.002, .004), (.0016, .003), ["#7E7B72"], ang=(0, 2), brush="dab", brk=(.1, .3))
        return p.render()
    return K.tex("TEX_M16_komitake_Koma", paint)


def carved(a, p, seed=0, moss=1.0):
    """石雕上色：按每个点是凸是凹定深浅，朝天的面和窝里长苔。"""
    V, F = p.V, p.F
    N = BA.area_normals(V, F)
    s, c, e = np.zeros_like(V), np.zeros(len(V)), np.zeros(len(V))
    for f in F:
        for i, j in zip(f, (*f[1:], f[0])):
            for u, w in ((i, j), (j, i)):
                s[u] += V[w]
                c[u] += 1
                e[u] += np.linalg.norm(V[w] - V[u])
    m = np.maximum(c, 1)
    k = ((s / m[:, None] - V) * N).sum(1) / np.maximum(e / m, 1e-6)                          # >0 凹，<0 凸
    n1, n2 = nz(V[:, 0] + seed, V[:, 2] + V[:, 1], 9.0, 221), nz(V[:, 0] * 1.0 + V[:, 1], V[:, 2] + seed, 26.0, 222)
    col = mix(np.tile(rgb("#A7A398"), (len(V), 1)), "#BDB9AC", np.clip(.5 + .9 * n1, 0, 1))
    col = col * (1 - .50 * ss(.04, .30, k))[:, None] * (1 + .12 * ss(.05, .30, -k))[:, None] * (1 - .16 * ss(-.2, -.8, N[:, 2]))[:, None]
    g = moss * np.clip(.62 * ss(.62, .95, N[:, 2]) * ss(-.25, .15, n1 + .5 * n2) + .55 * ss(.10, .32, k) * ss(-.2, .5, N[:, 2]) * ss(-.2, .2, n2 + .1), 0, .72)
    col = mix(col, mix("#5C6B3C", "#7F8A52", np.clip(.5 + 1.4 * n2, 0, 1)), g)
    a.paint(K.Piece(V, F, None, np.array([(V[i, 0] + V[i, 1], V[i, 2] + .5 * (V[i, 1] - V[i, 0])) for f in F for i in f])), col, "koma", smooth=True, nrm=N, occ=.9)


def curl(a, c, n, R_, hand=1, turns=1.45, seed=0):
    """一卷鬃毛：贴着皮肉盘起来的螺旋棱，中心鼓一个钮。"""
    n = unit(arr(*n))
    u = unit(np.cross(n, (.13, .21, 1.0)))
    v = np.cross(n, u)
    t = np.linspace(0, 1, 12)
    an = hand * turns * TAU * t + 1.2
    rad, h = R_ * (.90 - .82 * t), R_ * (.10 + .46 * t ** .8)
    P = np.asarray(c, float) + np.outer(rad * np.cos(an), u) + np.outer(rad * np.sin(an), v) + np.outer(h, n)
    carved(a, K.tube(P, R_ * (.21 - .05 * t), 4), seed, .8)
    M = np.stack([u, v, n], 1)
    carved(a, K.lathe([(R_ * .96, -.25 * R_), (R_ * .72, .18 * R_), (.001, .40 * R_)], 8).turn(M).move(*c), seed, .5)


def lock(a, P, r0, w=1.0, seed=0):
    """一绺：由粗到尖的一条，弯着收梢。"""
    P = np.asarray(P, float)
    Q = BA.spline_open(P, float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()) / 8)
    t = np.linspace(0, 1, len(Q))
    carved(a, K.tube(Q, r0 * (1 - t) ** .7 + .004, 5), seed, .7)


def koma_body(a):
    """蹲坐的身子：前腿撑直、胸往前挺，后腿盘着，尾巴竖成一把火焰；肩、胯刻着旋纹，颈上一圈圈卷毛。"""
    r, o = a.rng, (0, 0, 0)
    limb = PG.limb
    b = [((0, .19, .25), (.195, .205, .215), o), ((0, .05, .42), (.165, .175, .26), (.42, 0, 0)), ((0, -.10, .56), (.165, .150, .20), (.1, 0, 0)), ((0, -.185, .52), (.120, .095, .150), o), ((0, -.105, .745), (.150, .135, .110), o)]
    for q in SIDES:
        b += [((q * .125, -.130, .50), (.078, .105, .150), (.15, 0, 0))]
        b += limb((q * .118, -.190, .46), (q * .124, -.235, .25), .072, .052) + limb((q * .124, -.235, .25), (q * .126, -.245, .075), .052, .050, 4)
        b += [((q * .126, -.290, .052), (.066, .088, .046), o), ((q * .165, .130, .205), (.105, .185, .175), (.25, 0, q * .10)), ((q * .195, -.030, .110), (.070, .120, .090), (.2, 0, 0)), ((q * .195, -.090, .045), (.062, .130, .042), o)]
        for i in range(4):
            b += [((q * .126 + (-.045 + .030 * i), -.362 + .006 * abs(i - 1.5), .034), (.0175, .034, .028), o), ((q * .195 + (-.042 + .028 * i), -.212 + .006 * abs(i - 1.5), .032), (.0165, .034, .026), o)]
    skin = PG.blob(b, .011, 2450, 2)
    carved(a, skin, 1.0)
    for q in SIDES:                                                                          # 爪尖
        for i in range(4):
            for x, y in ((q * .126 + (-.045 + .030 * i), -.392), (q * .195 + (-.042 + .028 * i), -.242)):
                a.put(K.tube([(x, y, .034), (x, y - .016, .020), (x, y - .020, .006)], [.0085, .0065, .002], 4), "koma", "#8D897E", 0, smooth=True)
        curl(a, (q * .262, .135, .215), (q, .05, .1), .092, q, 1.7, 2)                        # 胯上、肩上的旋纹
        curl(a, (q * .198, -.135, .520), (q, -.25, .1), .062, -q, 1.5, 3)
        for i in range(3):                                                                    # 腿后、肘后的飞毛
            lock(a, [(q * .124, -.190, .40 - .085 * i), (q * .130, -.150, .375 - .085 * i), (q * .134, -.108, .400 - .085 * i)], .030, seed=i)
            lock(a, [(q * .225, .235 + .03 * i, .10 + .075 * i), (q * .245, .300 + .02 * i, .12 + .08 * i), (q * .235, .335 + .01 * i, .19 + .085 * i)], .026, seed=i + 4)
    for i in range(6):                                                                       # 脊骨一节节
        z = .40 + .052 * i
        near = skin.V[(np.abs(skin.V[:, 0]) < .035) & (np.abs(skin.V[:, 2] - z) < .03)]
        carved(a, K.lathe([(.036, -.02), (.028, .010), (.001, .018)], 8).turn(-.95, 0, 0).move(0, float(near[:, 1].max()) - .006, z), 5, .6)
    # 尾：火焰形，当中一大瓣，两边各三瓣往外翻，根上两卷
    o_ = lambda x, y, z: (x, y, z)
    lock(a, [o_(0, .345, .20), o_(0, .420, .48), o_(0, .415, .78), o_(0, .345, 1.02)], .078, seed=7)
    for q in SIDES:
        lock(a, [o_(q * .03, .350, .26), o_(q * .115, .400, .44), o_(q * .165, .385, .58), o_(q * .120, .360, .74)], .058, seed=8)
        lock(a, [o_(q * .03, .370, .46), o_(q * .090, .410, .64), o_(q * .105, .395, .78), o_(q * .055, .360, .92)], .046, seed=9)
        lock(a, [o_(q * .05, .340, .18), o_(q * .150, .375, .28), o_(q * .205, .360, .38), o_(q * .190, .340, .50)], .044, seed=10)
        curl(a, (q * .085, .395, .245), (q * .4, 1, .1), .058, q, 1.5, 11)
    # 鬃毛：后脑、颈侧一排排卷，越往下越大
    H = arr(*HEAD)
    for c, rad, rows in ((H + (0, .055, -.010), (.172, .165, .160), ((.98, 1, .050), (.62, 5, .054), (.18, 7, .058))), (H + (0, .050, -.150), (.188, .176, .150), ((.20, 7, .064), (-.38, 7, .068)))):
        for j, (zz, m, R_) in enumerate(rows):
            for i in range(m):
                t = pi / 2 + (0 if m == 1 else (i / (m - 1) - .5) * (2 * pi * .66))
                d = arr(cos(t) * math.sqrt(1 - min(zz * zz, .99)), sin(t) * math.sqrt(1 - min(zz * zz, .99)), zz)
                p = c + d * rad
                curl(a, p, d / rad, R_, 1 if (i + j) % 2 else -1, 1.45, i + 3 * j)
    for q in SIDES:                                                                          # 胸前垂下来的几绺
        for i in range(2):
            lock(a, [H + (q * (.045 + .06 * i), -.055 + .03 * i, -.215), H + (q * (.055 + .065 * i), -.085 + .03 * i, -.30), H + (q * (.030 + .06 * i), -.105 + .03 * i, -.385)], .040, seed=12 + i)
    lock(a, [H + (0, -.060, -.22), H + (0, -.100, -.32), H + (0, -.118, -.42)], .042, seed=14)
    # 座：连着爪子的一块毛石板
    p = SR.SH.block(r, .56, .84, .075, .016, .005).move(0, -.005, -.034)
    carved(a, p, 15, .7)


def koma_face(a, opened):
    """脸：额上两道卷眉压着圆眼，塌鼻，宽唇翻着，獠牙；阿形张口露舌、口中含珠，吽形闭口、头顶一支角。"""
    r, o, H = a.rng, (0, 0, 0), arr(*HEAD)
    L = lambda x, y, z: tuple(H + (x, y, z))
    jaw = -.150 if opened else -.098
    b = [(L(0, .020, -.005), (.158, .160, .150), o), (L(0, -.070, .055), (.120, .100, .085), o), (L(0, -.150, -.022), (.098, .078, .046), o), (L(0, -.090, -.060), (.120, .075, .050), o), (L(0, -.226, .014), (.040, .026, .026), o)]
    b += [(L(0, -.120, jaw), (.088, .092, .030), (.30 if opened else .05, 0, 0)), (L(0, -.050, jaw + .020), (.100, .085, .050), o), (L(0, -.185, jaw - .004 + (-.018 if opened else 0)), (.046, .030, .026), o)]
    for q in SIDES:
        b += [(L(q * .032, -.228, .004), (.021, .019, .016), o), (L(q * .058, -.192, -.036), (.046, .038, .030), (0, q * .25, 0)), (L(q * .096, -.128, -.050), (.034, .050, .032), o)]                 # 鼻翼、上唇
        b += [(L(q * .066, -.150, .092), (.056, .036, .022), (0, -q * .42, 0)), (L(q * .122, -.085, .098), (.036, .042, .024), (0, q * .5, 0)), (L(q * .118, -.060, -.030), (.048, .066, .055), o)]            # 眉、颧
        b += [(L(q * .162, .010, .088), (.022, .046, .066), (.45, q * .75, 0)), (L(q * .186, .004, .042), (.018, .038, .040), (.4, q * .35, 0))]                              # 耷拉着的耳
    b += [(L(0, -.205, .050), (.020, .018, .036), o)]
    carved(a, PG.blob(b, .0078, 1950, 2), 21.0, .8)
    for q in SIDES:
        c = arr(*L(q * .066, -.166, .048))
        a.put(K.lathe([(.001, -.024), (.018, -.016), (.0245, 0), (.018, .016), (.001, .024)], 11).move(*c), "koma", "#C3BFB3", 0, smooth=True)                              # 眼珠
        a.put(K.lathe([(.0095, 0), (.0100, .0025), (.001, .0035)], 9).turn(pi / 2, 0, 0).move(c[0] - q * .001, c[1] - .0228, c[2] - .001), "koma", "#3E3B35", 0, smooth=True)            # 瞳孔凿成一个深窝
        for s, k in ((1, .0085), (-1, .0070)):                                                 # 上下眼皮
            t = np.linspace(-.12, pi + .12, 9)
            carved(a, K.tube([(c[0] + .030 * cos(v), c[1] - .012 + .010 * abs(cos(v)), c[2] + s * .021 * sin(v)) for v in t], k, 5), 22, .3)
        curl(a, L(q * .128, -.128, .108), (q * .55, -.75, .45), .034, q, 1.35, 23)              # 眉梢一卷
        curl(a, L(q * .136, -.092, -.070), (q * .85, -.50, -.1), .040, -q, 1.4, 24)             # 腮上一卷
        lock(a, [L(q * .045, -.180, .100), L(q * .085, -.172, .125), L(q * .125, -.140, .150)], .017, seed=25)
        lock(a, [L(q * .080, -.115, jaw - .005), L(q * .098, -.110, jaw - .050), L(q * .080, -.120, jaw - .100)], .028, seed=26)
        # 獠牙：上面两颗往下，下面两颗往上
        a.put(K.tube([L(q * .060, -.205, -.052), L(q * .063, -.212, -.076), L(q * .060, -.208, -.094)], [.0105, .008, .002], 6), "koma", "#CBC7BA", 0, smooth=True)
        if opened:
            a.put(K.tube([L(q * .046, -.196, jaw + .010), L(q * .049, -.204, jaw + .034), L(q * .046, -.200, jaw + .050)], [.0095, .007, .002], 6), "koma", "#CBC7BA", 0, smooth=True)
    lock(a, [L(0, -.165, jaw - .012), L(0, -.185, jaw - .065), L(0, -.160, jaw - .125)], .034, seed=27)               # 颔下的须
    for i in range(6):                                                                        # 门牙
        x = -.0375 + .015 * i
        a.b(H[0] + x - .0062, H[0] + x + .0062, H[1] - .222 + .10 * abs(x), H[1] - .205, H[2] - .070, H[2] - .052, "#C6C2B5", "koma")
        if opened:
            a.b(H[0] + x - .0062, H[0] + x + .0062, H[1] - .212 + .10 * abs(x), H[1] - .196, H[2] + jaw + .012, H[2] + jaw + .028, "#C0BCAF", "koma")
    if opened:
        a.put(K.lathe([(.001, -.030), (.055, -.018), (.070, 0), (.055, .018), (.001, .030)], 12).size(1, 1.05, 1).move(*L(0, -.110, -.092)), "koma", "#35322C", 0, smooth=True)                            # 口腔里的暗
        a.put(K.tube([L(0, -.060, jaw + .036), L(0, -.130, jaw + .040), L(0, -.190, jaw + .026), L(0, -.214, jaw + .008)], [.030, .034, .028, .012], 8).size(1, 1, 1), "koma", "#9B8F84", 0, smooth=True)     # 舌
        a.put(K.lathe([(.001, -.020), (.015, -.013), (.020, 0), (.015, .013), (.001, .020)], 9).move(*L(.0, -.168, jaw + .066)), "koma", "#B9B5A9", 0, smooth=True)                                 # 口中的珠
    else:
        for z, k in ((-.074, "#4A463E"),):                                                     # 唇缝
            a.put(K.tube([L(q_, -.222 + 2.2 * q_ * q_ * 4, z - .012 * abs(q_) / .08) for q_ in np.linspace(-.085, .085, 9)], .0045, 4), "koma", k, 0, smooth=True)
        carved(a, K.tube([L(0, .010, .130), L(0, .002, .185), L(0, .020, .232)], [.030, .021, .004], 8), 28, .8)                 # 角
        for i in range(3):
            carved(a, K.tube([L(.031 * (1 - .22 * i) * cos(t), .008 + .031 * (1 - .22 * i) * sin(t), .150 + .020 * i) for t in np.linspace(0, TAU, 9)], .0055, 4, caps=False), 29, .4)


def k_koma():
    """摆一对：左右相距 6.6 m，都略朝参道中间转一点。右边（+X）阿形，左边吽形。"""
    M = WT.T.M
    if "koma" not in M.idx:
        c, b = tex_koma()
        M.put("koma", K.mat_paint("MAT_M16_Koma", c, b, .5), K.mean_hex(c), {})
    c = WT.Clumps("koma", 1640)
    i0, i1, i2 = c.add(koma_body), c.add(koma_face, True), c.add(koma_face, False)
    for s in SIDES:
        for i in (i0, i1 if s > 0 else i2):
            c.put(i, s * 3.3, -6.3, TH + .78 + .07, -s * .24, 1.04)
    c.close(TK.COLL, at=(0, -6.3, TH - 2.0), occ=.10)
    for o in TK.COLL.objects:                                                                 # 圆转的石雕不留硬棱，点也省一半
        if o.name.startswith("CLUMP_koma"):
            o.data.set_sharp_from_angle(angle=pi)


# ============================================================================ 社殿
def gold_end(A, rng, p, d, w, h, L=.36, up=(0, 0, 1)):
    """桁、棟木、长押端头的金套：比木头大一圈，两道箍，正面一枚六瓣。p 端头中心，d 朝外的方向。"""
    p, d = arr(*p), unit(arr(*d))
    SR.PG.bar(A, rng, p - d * L, p + d * .012, w + .028, h + .028, [GOLD, "#D3A443"], "iron", up=up, lite=False, bevel=.012)
    for q in (.03, L - .04):
        SR.PG.bar(A, rng, p - d * (q + .035), p - d * q, w + .050, h + .050, ["#B98A2E"], "iron", up=up, lite=True)
    R = K.frame(d, up)
    c = K.lathe([(min(w, h) * .30, 0), (min(w, h) * .26, .016), (.004, .022)], 6).turn(0, pi / 2, 0).turn(R).move(*(p + d * .012))
    A.add(c, "#A87B28", "iron")


def box_ridge(A, rng, y0, y1, zr, w=.52, h=.52):
    """箱棟：脊沿 Y，黑漆箱、压顶，两头是一座小屋形的金边脊头。"""
    L = y1 - y0
    c = (y0 + y1) / 2
    SR.cube(A, rng, (0, c, zr + h / 2 - .10), (w, L, h + .16), ["#24282D"], "copper")
    SR.cube(A, rng, (0, c, zr + .02), (w * 1.28, L + .02, .10), ["#4C555D"], "copper")
    for s in SIDES:                                                                        # 压顶两坡
        V = [(0, y0 - .06, zr + h + .20), (0, y1 + .06, zr + h + .20), (s * w * .78, y1 + .06, zr + h + .02), (s * w * .78, y0 - .06, zr + h + .02)]
        V += [(x, y, z - .07) for x, y, z in V]
        A.add(K.Piece(V, SR.SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(rng), "#454E56", "copper")
    for y in np.linspace(y0 + .7, y1 - .7, 4):                                               # 箱面的金菊
        for s in SIDES:
            with A.at((s * (w / 2 + .012), y, zr + h * .50), yaw=s * pi / 2):
                SR.disc(A, (0, 0, 0), .10, GOLD, 10, .015)
    for e, y in ((-1, y0), (1, y1)):
        with A.at((0, y, zr), R=K.rot(0, 0, 0 if e < 0 else pi) @ np.diag([w / .52, w / .52, h / .52])):
            b, t = .3224, .68
            P = [(-b, -.52), (b, -.52), (b, t - .10), (0, t + .22), (-b, t - .10)]
            A.add(SR.cut(np.array(P), .20, .02), "#3B2A24", "lacquer")
            SR.rods(A, rng, [(P[i][0], P[i][1], P[(i + 1) % 5][0], P[(i + 1) % 5][1]) for i in range(5)], -.17, .085, .045, GOLD, "iron")
            SR.rods(A, rng, [(-b, .02, b, .02)], -.17, .07, .04, GOLD, "iron")
            SR.crest(A, (0, -.19, .30), .17)
            SR.disc(A, (0, -.19, -.25), .075, GOLD, 8, .02)
            for s in SIDES:                                                                # 屋形顶的金披檐
                V = [(0, -.26, t + .30), (0, .10, t + .30), (s * (b + .13), .10, t - .08), (s * (b + .13), -.26, t - .08)]
                V += [(x, y_, z - .055) for x, y_, z in V]
                A.add(K.Piece(V, SR.SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(rng), "#D9B45A", "iron")


def chigi(A, rng, y, zr, L=2.25, an=.88, w=.30, t=.11, zb=.05):
    """千木：两根大方木在脊上交叉，外头斜切包金，中间开两道金边的风穴。"""
    for i, s in enumerate(SIDES):
        d = arr(s * cos(an), 0, sin(an))
        p0, p1 = arr(-s * .34, y + (i - .5) * (t + .01), zr + zb - .28), None
        p1 = p0 + d * (L + .40)
        up = arr(-s * sin(an), 0, cos(an))
        SR.PG.bar(A, rng, p0, p1, t, w, ["#2E353C", "#363E46"], "lacquer", up=up, lite=False, bevel=.012)
        SR.PG.bar(A, rng, p1 - d * .42, p1 + d * .015, t + .028, w + .028, [GOLD], "iron", up=up, lite=False, bevel=.010)
        for q in (.46, .66):
            c = p0 + d * (L + .4) * q
            for e in SIDES:
                SR.PG.bar(A, rng, c - d * .15 + (0, e * (t / 2 + .004), 0), c + d * .15 + (0, e * (t / 2 + .004), 0), .008, .105, [GOLD], "iron", up=up, lite=True)
                SR.PG.bar(A, rng, c - d * .115 + (0, e * (t / 2 + .010), 0), c + d * .115 + (0, e * (t / 2 + .010), 0), .008, .055, ["#1C1F22"], "iron", up=up, lite=True)


def katsuogi(A, rng, ys, z, L=.95, r=.165):
    for y in ys:
        n = 10
        q = K.lathe([(r * .74, -L), (r * .92, -L * .8), (r, 0), (r * .92, L * .8), (r * .74, L)], n)
        q.uv = q.uv[:, ::-1]
        A.add(q.turn(0, pi / 2, 0).move(0, y, z), pick(rng, ["#2E353C", "#363E46"]), "lacquer", True)
        for s in SIDES:
            A.add(K.lathe([(r * .86, -.20), (r * .84, .02), (r * .60, .035), (.01, .040)], n).turn(0, s * pi / 2, 0).move(s * (L - .01), y, z), GOLD, "iron")
        SR.cube(A, rng, (0, y, z - r - .03), (.34, .30, .12), ["#24282D"], "copper")


def roof_y(A, rng, st, yc, hx, D, ze, zr, wall, wallx, seed, th=.40, step=.36, sz=(.09, .12), a=.84, gap=.46, nu=8):
    """脊沿 Y 的黑瓦棒两坡顶。返回两片坡（右、左）。"""
    with A.at((0, yc, 0), yaw=pi / 2):
        fs = SR.kirizuma(A, rng, st, "tin", hx, [(0, D, ze, wall), (pi, D, ze, wall)], 0, zr, .10, a, seed, step, sz, nu, 0, 0, wallx, th, .8, False, None, 2, False)
        for f, yaw in zip(fs, (0, pi)):
            with A.at(yaw=yaw):
                SR.battens(A, rng, f, gap, lambda x: f.Q - .05, f.W, ["#4B545C", "#434B53"], .075, .05, 1.8)
    return fs


def under_z(f, d):
    """离脊心 d 处的檐底高。"""
    return float(f.under(0.0, f.D - abs(d))[2])


def k_haiden():
    """社殿正面：山面朝前的黑顶拜殿。两对朱红圆柱顶着金头的桁，长押两端包金、正中金额；深处白帘、神镜和灯。"""
    rng = np.random.default_rng(1751)
    A = SR.Asm()
    st = Black()
    D, ze, zr, hx, yc = 4.75, 2.55, 7.05, 5.35, 2.65                                     # 半进深、檐高、脊高、脊半长、中心 y（z 从石台面算）
    SR.plinth(A, rng, -3.9, 3.9, -1.7, 7.4, PZ, .36, (1.2, .8), VOLC, .15, .36)
    SR.deck(A, "khp", [[(-3.9, -1.7, PZ), (3.9, -1.7, PZ)], [(-3.9, 7.4, PZ), (3.9, 7.4, PZ)]])
    SR.solid(A, "khpl", (0, 2.85, PZ - .25), (7.8, 9.1, .46))
    SR.stairs(A, rng, "khs", -2.0, 2.0, -2.42, -1.7, TH + .03, PZ, 2, 0, VOLC, "step", 1.3)
    with A.at((0, 0, PZ)):
        fs = roof_y(A, rng, st, yc, hx, D, ze, zr, D - 2.95, 1.0, 401)
        box_ridge(A, rng, yc - hx - .12, yc + hx + .12, zr - .02)
        katsuogi(A, rng, np.linspace(yc - hx + 1.35, yc + hx - 1.35, 5), zr + .98)
        chigi(A, rng, yc - hx + .42, zr + .42)
        chigi(A, rng, yc + hx - .42, zr + .42)
        yf = yc - hx                                                                       # 山面檐口 −2.7
        zt = under_z(fs[0], 1.48) - .40
        # 棟木、桁：黑木金头，一直伸到山面外
        SR.beam(A, rng, (0, yf + .12, zr - .78), (0, 1.2, zr - .78), .26, .38, SLATE, lite=False)
        gold_end(A, rng, (0, yf + .06, zr - .78), (0, -1, 0), .26, .38, .52)
        for s in SIDES:
            SR.beam(A, rng, (s * 1.48, yf + .20, zt + .19), (s * 1.48, 1.2, zt + .19), .28, .36, SLATE, lite=False)
            gold_end(A, rng, (s * 1.48, yf + .14, zt + .19), (0, -1, 0), .28, .36, .48)
            x = 3.30
            SR.beam(A, rng, (s * x, yf + .34, under_z(fs[0], x) - .13), (s * x, yc + hx - .34, under_z(fs[0], x) - .13), .18, .22, SLATE, lite=False)
            gold_end(A, rng, (s * x, yf + .30, under_z(fs[0], x) - .13), (0, -1, 0), .18, .22, .30)
        # 圆柱
        for (x, y, r) in ((1.48, -.95, .215), (1.72, .55, .20)):
            for s in SIDES:
                SR.post(A, rng, s * x, y, 0, under_z(fs[0], x) - (.40 if x < 1.6 else .02), r, RED, 18, True, ((.42, .07),))
                SR.solid(A, "khc%d%d" % (s > 0, y > 0), (s * x, y, 1.6), (.44, .44, 3.4))
        for s in SIDES:                                                                    # 檐下的黑方柱
            for y in (-1.3, 2.7, 6.6):
                SR.stone(A, rng, (s * 3.62, y, .04), (.36, .36, .20), VOLC)
                SR.beam(A, rng, (s * 3.62, y, .10), (s * 3.62, y, under_z(fs[0], 3.62) - .02), .19, .19, SLATE, up=(0, -1, 0), lite=False)
                SR.solid(A, "khq%d%d" % (s > 0, y * 10), (s * 3.62, y, 1.2), (.24, .24, 2.5))
        # 长押和额
        zl = 3.98
        SR.beam(A, rng, (-1.70, -.95, zl), (1.70, -.95, zl), .22, .34, SLATE, lite=False)
        for s in SIDES:
            gold_end(A, rng, (s * 1.27, -.95, zl), (s, 0, 0), .22, .34, .55)
            gold_end(A, rng, (s * 2.02, -.95, zl), (s, 0, 0), .22, .30, .30)
            SR.beam(A, rng, (s * 1.60, -.95, zl), (s * 2.0, -.95, zl), .20, .28, SLATE, lite=False)
        SR.beam(A, rng, (-1.8, .55, 3.98), (1.8, .55, 3.98), .20, .30, SLATE, lite=False)
        SR.plaque(A, rng, (0, -1.19, zl + .24), .62, .88, "小御嶽神社", .14, "#C79C3F", "#2C231D", GOLD, .155)
        SR.straw_rope(A, rng, (-1.32, -1.15, 3.50), (1.32, -1.15, 3.50), .16, .085, (.12, .30, .5, .70, .88), (.21, .40, .60, .79), 11, 40, 1.15, 6)
        # 殿身：前墙 y=1.0，两侧 ±2.95，后墙 6.9
        hw, y0, y1_ = 2.95, 1.0, 6.9
        gz = lambda u: np.array([under_z(fs[0], q) for q in np.ravel(u)]).reshape(np.shape(u))
        dw, dh = .98, 2.62                                                                  # 门洞半宽、高
        with A.at((0, y0, 0)):
            for u0, u1, v0 in ((-hw, -dw, 0), (dw, hw, 0), (-dw, dw, dh)):
                SR.panel(A, rng, u0, u1, v0, zr, DEEPRED if v0 == 0 else SLATE, top=gz, step=.45)
            for x in (-dw - .10, dw + .10, -hw, hw):
                SR.post(A, rng, x, 0, 0, gz(x) - .02, .15, RED, 12, True)
            for z, h in ((dh + .13, .24), (3.62, .20), (.12, .20)):
                for u0, u1 in ((-hw - .1, hw + .1),) if z > 1 else ((-hw, -dw), (dw, hw)):
                    SR.beam(A, rng, (u0, -.10, z), (u1, -.10, z), .18, h, SLATE, lite=False)
            SR.nails(A, (-hw, -dw - .1, dw + .1, hw), -.20, dh + .13, .07)
            for u0, u1 in ((-.94, -.03), (.03, .94)):                                         # 门上两扇金框的欄間
                SR.grille(A, rng, u0, u1, 2.92, 3.46, -.03, 12, 3, "#B58A3A", "#1B1B1D", GOLD, .055, .018, .03, "lacquer")
            for s in SIDES:                                                                 # 两边的格子窗、下面朱板
                u0, u1 = sorted((s * (dw + .30), s * (hw - .20)))
                SR.grille(A, rng, u0, u1, 1.0, 2.50, -.02, 7, 7, SLATE, "#FFF0CC", INK, .08, .028, .04, lamp=True, stud=True)
                SR.rods(A, rng, SR.rim4(u0, u1, .28, .92, .07), -.02, .07, .05, INK)
                SR.mark(A, "window", "khw%d" % (s > 0), ((u0 + u1) / 2, -.6, 1.7), r=4.5)
            for x in (-dw, dw):                                                             # 白边门框
                SR.beam(A, rng, (x, -.06, 0), (x, -.06, dh), .16, .10, ["#E9E2D2"], "white", up=(0, -1, 0), lite=False)
            SR.beam(A, rng, (-dw - .05, -.06, dh - .02), (dw + .05, -.06, dh - .02), .16, .10, ["#E9E2D2"], "white", lite=False)
        # 里面的神龛（门洞往里 2.3 米）
        yi, zi = y0 + 2.3, .18
        A.gain = arr(1.75, 1.45, 1.15)
        Q = lambda P, c, m="wood": A.add(K.Piece(P, [(0, 1, 2, 3)]).box_uv(rng), c, m)
        Q([(-dw - .05, y0, zi), (dw + .05, y0, zi), (dw + .05, yi, zi), (-dw - .05, yi, zi)], "#7A4A36")
        Q([(-dw - .05, y0, 0), (dw + .05, y0, 0), (dw + .05, y0, zi), (-dw - .05, y0, zi)], "#4A3A32")
        Q([(-dw - .05, yi, 0), (dw + .05, yi, 0), (dw + .05, yi, dh), (-dw - .05, yi, dh)], "#4A2E28")
        for s in SIDES:
            P = [(s * (dw + .05), y0, 0), (s * (dw + .05), yi, 0), (s * (dw + .05), yi, dh), (s * (dw + .05), y0, dh)]
            Q(P if s < 0 else P[::-1], "#6B3A30")
        Q([(-dw - .05, yi, dh), (dw + .05, yi, dh), (dw + .05, y0, dh), (-dw - .05, y0, dh)], "#33241F")
        A.add(K.Piece([(-.46, y0 + .02, zi + .012), (.46, y0 + .02, zi + .012), (.46, yi - .6, zi + .012), (-.46, yi - .6, zi + .012)], [(0, 1, 2, 3)]).box_uv(rng), "#B5322A", "cloth")
        for i, (w, z, d) in enumerate(((1.60, .42, .66), (1.36, .72, .42), (1.10, 1.02, .22))):          # 三级白木坛
            SR.cube(A, rng, (0, yi - d / 2, zi + z / 2 + .06), (w, d, z + .12), ["#D8BE94", "#CFB486"], "wood")
        A.add(K.lathe([(.20, 0), (.215, .015), (.20, .030), (.001, .034)], 18).turn(pi / 2, 0, 0).move(0, yi - .16, zi + 1.42), "#E8D9A0", "iron", True)               # 神镜
        for s in SIDES:
            A.add(K.lathe([(.075, 0), (.030, .04), (.020, .30), (.045, .34), (.060, .36)], 8).move(s * .36, yi - .30, zi + .84), GOLD, "iron", True)               # 灯台
            A.add(K.lathe([(.060, 0), (.075, .10), (.060, .20), (.02, .21)], 8).move(s * .36, yi - .30, zi + 1.20), "#FFF0CC", "lamp", True)
            for j in range(4):                                                             # 金幣
                V = [(s * .62 - .05 + .03 * (j % 2), yi - .34 - .004 * j, zi + 1.30 - .11 * j), (s * .62 + .05 + .03 * (j % 2), yi - .34 - .004 * j, zi + 1.30 - .11 * j), (s * .62 + .05 + .03 * (j % 2), yi - .35 - .004 * j, zi + 1.18 - .11 * j), (s * .62 - .05 + .03 * (j % 2), yi - .35 - .004 * j, zi + 1.18 - .11 * j)]
                A.add(K.Piece(V, [(3, 2, 1, 0)]).box_uv(), GOLD, "iron")
            for k in range(3):                                                             # 供的酒樽
                A.add(K.lathe([(.15, 0), (.175, .10), (.165, .28), (.13, .32), (.004, .322)], 12).move(s * .70, yi - .86 - .02 * k, zi + .02 + .32 * k), ["#E9E2D0", "#D9CDB2", "#EFE9DA"][k], "white", True) if k < 2 else None
        A.gain = 1.0
        SR.mark(A, "lantern", "khin", (0, yi - 1.0, 1.7), r=5.0, reach=6.0)
        n = 24                                                                             # 白帘：上半截两幅花边帘
        for s in SIDES:
            x0, x1 = sorted((s * .02, s * (dw - .03)))
            u = np.linspace(0, 1, n + 1)
            low = dh - .62 - .05 * np.abs(np.sin(u * pi * 5))
            Vt = np.column_stack([x0 + (x1 - x0) * u, y0 + .16 + .018 * np.sin(u * 26), np.full(n + 1, dh - .05)])
            Vb = np.column_stack([x0 + (x1 - x0) * u, y0 + .16 + .030 * np.sin(u * 26), low])
            A.add(K.Piece(np.concatenate([Vb, Vt]), [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]).box_uv(rng), "#F4F1E8", "cloth", True)
            for j in range(4):                                                             # 帘上一排圆纹
                SR.disc(A, (x0 + (x1 - x0) * (j + .5) / 4, y0 + .118, dh - .36), .085, "#CFC8BA", 10, mat="iron")
                SR.disc(A, (x0 + (x1 - x0) * (j + .5) / 4, y0 + .112, dh - .36), .050, "#F4F1E8", 8, mat="iron")
        SR.solid(A, "khb", (0, (y0 + y1_) / 2 + .10, 2.2), (2 * hw + .2, y1_ - y0, 4.4))
        # 三面墙
        for k in (1, 2, 3):
            b, d, m = ((y1_ - y0) / 2, hw, (y0 + y1_) / 2) if k % 2 else (hw, y1_ - m, m)
            with A.at((0, m, 0), yaw=k * pi / 2):
                top = float(under_z(fs[0], hw)) if k % 2 else None
                if k % 2:
                    SR.panel(A, rng, -b, b, 0, 1.0, DEEPRED, d=d)
                    SR.panel(A, rng, -b, b, 1.0, top + .02, "#E9E1CF", "white", d=d)
                else:
                    SR.panel(A, rng, -b, b, 0, 1.0, DEEPRED, d=d)
                    SR.panel(A, rng, -b, b, 1.0, zr, "#E9E1CF", "white", d=d, top=gz, step=.45)
                P = np.linspace(-b, b, 4)
                for x in P[:-1] if k != 1 else P:
                    SR.post(A, rng, x, -d, 0, (top or gz(x)) - .02, .145, RED, 12, True)
                for z in (1.0, 2.42, .12):
                    SR.beam(A, rng, (-b, -d - .06, z), (b, -d - .06, z), .16, .18, SLATE, lite=False)
                for u0, u1 in zip(P[:-1], P[1:]):
                    if k % 2:
                        SR.grille(A, rng, u0 + .24, u1 - .24, 1.18, 2.24, -d - .02, 12, 2, DARK, "#5A231D", INK, .07, .035, .045)
        # 赛钱箱、铃
        SR.offertory(A, rng, (0, .16, 0), 1.50, .62, .74, ["#7A5038", "#6E4631"], st)
        SR.solid(A, "kho", (0, .16, .45), (1.5, .62, .9))
        A.add(K.tube([(0, -.42, 3.84), (0, -.42, 3.05)], .02, 5, caps=False), "#4A3A32", "wood")
        A.add(K.lathe([(.01, 3.09), (.09, 3.06), (.135, 2.98), (.145, 2.90), (.125, 2.82), (.06, 2.77), (.004, 2.765)][::-1], 14).move(0, -.42, 0), GOLD, "iron", True)
        TK.WT  # noqa
        PG.rope(A, rng, (.0, -.42, 2.78), (.02, -.42, 1.02), .0, .040, n=46, turns=9, col=["#C2392C", "#F1EBDD", "#8E7F6A"], mat="cloth", fat=0, sides=5)
        SR.mark(A, "bell", "komitake", (0, -.42, 1.5))
        for s in SIDES:                                                                    # 檐下吊灯
            SR.hang_lamp(A, rng, "khl%d" % (s > 0), (s * 1.0, -.35, 2.95), 1.05)
    return put(A, "HAIDEN_komitake", occ=1.0)


def k_honden():
    """幣殿和本殿：低一截的黑顶接过去，后面一座架高的朱身小殿，屋脊横着，千木、鰹木、金件。"""
    rng = np.random.default_rng(1761)
    A = SR.Asm()
    st = Black()
    SR.plinth(A, rng, -3.4, 3.4, 7.4, 13.5, PZ, .36, (1.2, .8), VOLC, .15, .36)
    SR.solid(A, "kpl2", (0, 10.45, PZ - .2), (6.8, 6.1, .5))
    SR.deck(A, "kp2", [[(-3.4, 7.4, PZ), (3.4, 7.4, PZ)], [(-3.4, 13.5, PZ), (3.4, 13.5, PZ)]])
    with A.at((0, 0, PZ)):
        fs = roof_y(A, rng, st, 8.55, 1.25, 2.35, 2.45, 4.30, .85, .0, 411, .28, .34, (.07, .09), nu=4)      # 幣殿
        with A.at((0, 8.4, 0)):
            for k in (1, 3):
                with A.at(yaw=k * pi / 2):
                    SR.panel(A, rng, -1.55, 1.55, 0, 2.75, "#E9E1CF", "white", d=1.55)
                    SR.panel(A, rng, -1.55, 1.55, 0, .9, DEEPRED, d=1.565)
                    for z in (.9, 2.3):
                        SR.beam(A, rng, (-1.55, -1.60, z), (1.55, -1.60, z), .12, .16, SLATE)
                    SR.grille(A, rng, -.8, .8, 1.10, 2.10, -1.58, 11, 2, DARK, "#5A231D", INK, .07, .035, .045)
        SR.solid(A, "khei", (0, 8.4, 1.6), (3.3, 3.2, 3.2))
        yh, hx = 11.35, 3.05                                                              # 本殿
        fl = .95
        with A.at((0, yh, 0)):
            SR.cube(A, rng, (0, 0, fl / 2), (3.5, 2.9, fl), DEEPRED)
            SR.cube(A, rng, (0, 0, fl + .02), (4.3, 3.6, .11), DARK)
            for k in range(4):
                b, d = (1.55, 1.25) if k % 2 == 0 else (1.25, 1.55)
                with A.at(yaw=k * pi / 2):
                    if k:
                        for q in (-1, 1):
                            SR.beam(A, rng, (q * (b + .35), -d - .42, -.05), (q * (b + .35), -d - .42, fl), .14, .14, RED, up=(0, -1, 0))
                    SR.rail(A, rng, (-b - .5, -d - .50, fl + .07), (b + .5, -d - .50, fl + .07), .46, RED, GOLD, (True, False), 1.2) if k else None
            f1 = Black()
            fr, bk = SR.kirizuma(A, rng, f1, "tin", hx, [(0, 2.95, 3.35, 1.70), (pi, 2.65, 3.55, 1.40)], 0, 6.15, .10, .80, 421, .30, (.07, .09), 10, 0, 0, 1.55, .32, .7, False, None, 2, True)
            for f, yaw in ((fr, 0), (bk, pi)):
                with A.at(yaw=yaw):
                    SR.battens(A, rng, f, .42, lambda x: f.Q - .05, f.W, ["#4B545C", "#434B53"], .07, .05, 1.6)
            top = lambda k: (lambda u: np.array([min(float(fr.under(0.0, fr.D - abs(q))[2]) if (q if k == 1 else -q) < 0 else 9, float(bk.under(0.0, bk.D - abs(q))[2]) if (q if k == 1 else -q) >= 0 else 9) for q in np.ravel(u)]).reshape(np.shape(u)))
            for k in range(4):
                b, d = (1.55, 1.25) if k % 2 == 0 else (1.25, 1.55)
                with A.at(yaw=k * pi / 2):
                    if k % 2 == 0:
                        SR.panel(A, rng, -b, b, fl, float((fr if k == 0 else bk).under(0, (fr if k == 0 else bk).D - d)[2]) + .02, RED, d=d)
                    else:
                        SR.panel(A, rng, -b, b, fl, 6.1, RED, d=d, top=lambda u, k=k: np.array([float((fr if (q < 0) == (k == 1) else bk).under(0.0, (fr if (q < 0) == (k == 1) else bk).D - abs(q))[2]) for q in np.ravel(u)]).reshape(np.shape(u)), step=.3)
                    for x in (-b, b) if k % 2 == 0 else ():
                        SR.post(A, rng, x, -d, fl, 3.75, .125, RED, 10, False, ((fl + .5, .06), (3.2, .07)))
                    for z in (fl + .14, 2.35, 3.25):
                        SR.beam(A, rng, (-b - .12, -d - .04, z), (b + .12, -d - .04, z), .13, .17, SLATE, tip=GOLD)
                    if k:
                        SR.renji(A, rng, -.7, .7, fl + .5, 2.2, -d - .03, .12, ("#C79C3F", "#B98A2E", "#D0A84E"), INK)
            with A.at(yaw=pi / 2):
                box_ridge(A, rng, -hx - .08, hx + .08, 6.13, .40, .36)
                katsuogi(A, rng, np.linspace(-1.8, 1.8, 4), 6.90, .74, .125)
                for q in (-1, 1):
                    chigi(A, rng, q * (hx - .32), 6.42, 1.35, .82, .22, .085)
        SR.solid(A, "khon", (0, yh, 2.2), (4.3, 3.6, 4.6))
    # 本殿外圈朱栅
    red_fence(A, rng, "kh", [(-3.3, 7.6), (-3.3, 9.5), (-3.3, 11.4), (-3.3, 13.35)], PZ, .86)
    red_fence(A, rng, "ki", [(3.3, 7.6), (3.3, 9.5), (3.3, 11.4), (3.3, 13.35)], PZ, .86)
    return put(A, "HONDEN_komitake", occ=.8)


# ============================================================================ 院里
def k_office():
    """授与所：右手一栋黑顶小屋，柜台朝参道敞着，灯照着一排排御守、绘马、御札，抽签筒摆在台面上。"""
    rng = np.random.default_rng(1771)
    A = SR.Asm()
    st = Black()
    a = WT.Asm("OFFICE_goods", 1772)
    r = a.rng
    at, yaw = (9.35, -.35, TH), -pi / 2
    hx, hy, fl = 3.1, 1.35, .14
    w0, w1, v0, v1 = -2.35, 1.35, .92, 2.10
    with A.at(at, yaw=yaw):
        SR.plinth(A, rng, -hx - .4, hx + .4, -hy - .75, hy + .4, fl, .2, (1.2, .8), VOLC, .1, .2)
        SR.deck(A, "kof", [[(-hx - .4, -hy - .75, fl), (hx + .4, -hy - .75, fl)], [(-hx - .4, hy + .4, fl), (hx + .4, hy + .4, fl)]])
        fr, bk = SR.kirizuma(A, rng, st, "tin", hx + .75, [(0, hy + 1.15, 2.62, 1.15), (pi, hy + .75, 2.80, .75)], 0, 4.15, .06, .86, 431, .34, (.065, .085), 8, 0, 0, hx, .26, .55, False, None, 2, True)
        for f, w in ((fr, 0), (bk, pi)):
            with A.at(yaw=w):
                SR.battens(A, rng, f, .46, lambda x: f.Q - .05, f.W, ["#4B545C", "#434B53"], .07, .045, 1.6)
        with A.at(yaw=pi / 2):
            box_ridge(A, rng, -hx - .80, hx + .80, 4.13, .30, .26)
        uz = lambda q: float(fr.under(0.0, fr.D - abs(q))[2]) if q < 0 else float(bk.under(0.0, bk.D - abs(q))[2])
        for u0, u1, a0, a1 in ((-hx, w0, fl, 2.9), (w1, hx, fl, 2.9), (w0, w1, fl, v0), (w0, w1, v1, 2.9)):
            with A.at((0, -hy, 0)):
                SR.panel(A, rng, u0, u1, a0, min(a1, uz(-hy)), DEEPRED if a1 == v0 or a0 == v1 else "#E9E1CF", "lacquer" if a1 == v0 or a0 == v1 else "white")
        with A.at(yaw=pi):
            SR.panel(A, rng, -hx, hx, fl, uz(hy), "#E9E1CF", "white", d=hy)
            SR.panel(A, rng, -hx, hx, fl, 1.0, DEEPRED, d=hy + .012)
        for k in (1, 3):
            with A.at(yaw=k * pi / 2):
                g = lambda u, k=k: np.array([uz(q if k == 1 else -q) for q in np.ravel(u)]).reshape(np.shape(u))
                SR.panel(A, rng, -hy, hy, fl, 4.1, "#E9E1CF", "white", d=hx, top=g, step=.3)
                SR.panel(A, rng, -hy, hy, fl, 1.0, DEEPRED, d=hx + .012)
                for z in (1.0, 2.35):
                    SR.beam(A, rng, (-hy, -hx - .05, z), (hy, -hx - .05, z), .10, .14, SLATE)
        for x in (-hx, w0 - .06, w1 + .06, hx):
            SR.beam(A, rng, (x, -hy - .02, fl), (x, -hy - .02, uz(-hy)), .15, .15, RED, up=(0, -1, 0), lite=False)
        for x in (-hx, hx):
            SR.beam(A, rng, (x, hy, fl), (x, hy, uz(hy)), .15, .15, RED, up=(0, -1, 0), lite=False)
        for z in (v0 - .06, v1 + .06):
            SR.beam(A, rng, (-hx, -hy - .04, z), (hx, -hy - .04, z), .14, .14, SLATE, lite=False)
        for x in (-hx - .45, hx + .45):                                                      # 檐柱
            SR.beam(A, rng, (x, -hy - .62, fl), (x, -hy - .62, uz(-hy - .62) - .02), .13, .13, SLATE, up=(0, -1, 0), lite=False)
            SR.solid(A, "kop%d" % (x > 0), (x, -hy - .62, 1.3), (.18, .18, 2.5))
        # 右边一扇拉门
        SR.grille(A, rng, 1.70, 2.80, fl + .04, 2.02, -hy - .02, 4, 7, "#6B4A36", "#FFF0CC", "#4A3A30", .07, .03, .04, "lacquer", True)
        # 里面
        yi = -hy + 1.35
        A.gain = arr(1.6, 1.38, 1.05)
        Q = lambda P, c, m="wood": A.add(K.Piece(P, [(0, 1, 2, 3)]).box_uv(rng), c, m)
        Q([(w0, yi, .5), (w1, yi, .5), (w1, yi, v1 + .3), (w0, yi, v1 + .3)], "#E8D3A8")
        Q([(w0, -hy, .5), (w1, -hy, .5), (w1, yi, .5), (w0, yi, .5)], "#8C6E50")
        Q([(w0, -hy, .5), (w0, yi, .5), (w0, yi, v1 + .3), (w0, -hy, v1 + .3)], "#D3BC92")
        Q([(w1, yi, .5), (w1, -hy, .5), (w1, -hy, v1 + .3), (w1, yi, v1 + .3)], "#D3BC92")
        Q([(w0, yi, v1 + .3), (w1, yi, v1 + .3), (w1, -hy, v1 + .3), (w0, -hy, v1 + .3)], "#A98D66")
        A.gain = 1.0
        SR.beam(A, rng, (w0 - .06, -hy - .16, v0), (w1 + .06, -hy - .16, v0), .56, .055, ["#C9A878", "#BE9C6C"], "wood", lite=False)               # 台面
        for x in np.linspace(w0 + .5, w1 - .5, 3):                                             # 里头的吊灯
            A.add(K.tube([(x, -hy + .55, v1 + .3), (x, -hy + .55, v1 + .02)], .008, 4, caps=False), "#3A3632", "iron")
            A.add(K.lathe([(.03, -.17), (.10, -.14), (.115, 0), (.10, .10), (.03, .13)], 10).move(x, -hy + .55, v1 - .10), "#FFF0CC", "lamp", True)
        SR.mark(A, "window", "kow", ((w0 + w1) / 2, -hy - .7, 1.7), r=6.5, reach=6.5)
        SR.cube(A, rng, (-.5, -hy - .125, 2.50), (1.50, .05, .30), ["#F0E9D8"], "white")
        for i, ch in enumerate("授与所"):
            SR.text(A, ch, .23, (-.5 + (i - 1) * .40, -hy - .150, 2.50), "#241F1E", .006)
        for i, (x, s_) in enumerate(((-2.70, "御朱印"), (1.41 + .29 * 0, "おみくじ"))):
            SR.cube(A, rng, (x, -hy - .115, 1.62), (.22, .03, .86), ["#F0E9D8", "#C7332A"][i], "white" if i == 0 else "lacquer")
            SR.text(A, s_, .19 if i == 0 else .165, (x, -hy - .132, 1.62), "#241F1E" if i == 0 else "#F6EFE0", .006)
        SR.solid(A, "kob", (0, .10, 1.5), (2 * hx + .2, 2 * hy + .1, 3.0))
        SR.solid(A, "koc", ((w0 + w1) / 2, -hy - .2, .6), (w1 - w0 + .2, .56, .8))
    with a.at(at, yaw=yaw):
        z = v0 + .028
        pal = ("#C7332A", "#E9E1CF", "#3E5F92", "#D8A83E", "#7E9C5A", "#D98AA0", "#6B4A86", "#F1ECDF")
        for row in range(3):                                                                # 台面上三排木盘，一格格御守
            y = -hy - .34 + .16 * row
            zz = z + .035 * row
            WT.PG.bar(a, r, (w0 + .75, y, zz + .012), (w1 - .05, y, zz + .012), .15, .024, ["#A8825A"], "wood", lite=True)
            n = 22
            for i in range(n):
                x = w0 + .82 + (w1 - w0 - .95) * i / (n - 1)
                c = pal[(i // 3 + row * 3) % 8]
                a.put(WT.stub(r, .058, .085, .016, .004, 0).turn(-.25, 0, r.normal(0, .05)).move(x, y, zz + .036), "cloth", c, .04, occ=.3)
                a.put(WT.stub(r, .014, .02, .008, .002, 0).move(x, y + .048, zz + .042), "cloth", "#F4F0E4", 0, occ=.3)
        with a.at((w0 + .34, -hy - .24, z), yaw=.3):                                           # 六角签筒
            a.put(K.lathe([(.085, 0), (.085, .27), (.075, .285), (.02, .285)], 6), "wood", "#8E5F3E", .02)
            a.put(K.lathe([(.088, .05), (.088, .075)], 6), "iron", "#C99A38", 0)
            a.put(K.lathe([(.088, .20), (.088, .225)], 6), "iron", "#C99A38", 0)
            a.put(K.lathe([(.022, .286), (.001, .287)], 8), "tone", "#1E1A18", 0)
        yi = -hy + 1.33
        for k, zz in enumerate((1.02, 1.40, 1.78)):                                              # 墙上的架子：绘马、破魔矢、御札
            WT.PG.bar(a, r, (w0 + .1, yi - .10, zz), (w1 - .1, yi - .10, zz), .20, .025, ["#A8825A"], "wood", lite=True)
            x = w0 + .20
            while x < w1 - .2:
                w, h = r.uniform(.07, .15), r.uniform(.16, .28)
                a.put(WT.stub(r, w, .05, h, .006, 0).move(x + w / 2, yi - .09, zz + .014 + h / 2), "paper", pal[int(r.integers(8))], .04, occ=.3)
                x += w + r.uniform(.015, .06)
        for i in range(5):                                                                   # 靠墙插着的破魔矢
            x = w1 - .30 + .05 * i
            a.put(K.tube([(x, -hy - .10, z), (x + .03, -hy + .02, z + .62)], .006, 4, caps=False), "wood", "#E6DCC4", 0)
            a.put(WT.stub(r, .035, .008, .13, .002, 0).move(x + .027, -hy + .01, z + .54), "cloth", ["#C7332A", "#F4F0E4"][i % 2], 0)
    return [put(A, "OFFICE_komitake", occ=.8), close(a, (), .4)]


def ema(a, x, z, y, c, r, tilt=0.0):
    """一块绘马：五角木牌、红绳、一点画。"""
    with a.at((x, y, z), R=K.rot(0, tilt, 0)):
        P = [(-.068, -.055), (.068, -.055), (.068, .030), (0, .062), (-.068, .030)]
        V = [(u, -.006, v) for u, v in P] + [(u, .004, v) for u, v in P]
        F = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)]
        a.put(K.Piece(V, F).box_uv(r), "wood", ["#D9B98A", "#CFAC7A", "#E2C598"][int(r.integers(3))], .04, occ=.5)
        a.put(K.Piece([(-.045, -.011, -.036), (.045, -.011, -.036), (.012, -.011, .022), (-.012, -.011, .022)], [(0, 1, 2, 3)]).box_uv(), "tone", c, 0, occ=0)
        a.put(K.tube([(0, 0, .05), (0, .004, .105)], .004, 3, caps=False), "cloth", "#C7332A", 0)


def k_yard():
    """院里：手水舎、大天狗的斧、开运石、绘马架、结签架、勝男木门、小末社，指示牌和火灾用的水桶。"""
    rng = np.random.default_rng(1781)
    A = SR.Asm()
    a = WT.Asm("YARD_props", 1782)
    r = a.rng
    bar = WT.PG.bar
    z = TH
    # 手水舎
    with A.at((-8.4, -4.9, z)):
        SR.graft(A, (0, 0, .02), 0, 1.12)(PG.temizuya)
        for sx in SIDES:
            for sy in SIDES:
                SR.solid(A, "ktem%d%d" % (sx > 0, sy > 0), (sx * 1.18, sy * .82, 1.3), (.2, .2, 2.6))
        SR.solid(A, "ktemb", (0, 0, .45), (1.6, .84, .9))
        SR.deck(A, "ktem", [[(-1.4, -1.06, .13), (1.4, -1.06, .13)], [(-1.4, 1.06, .13), (1.4, 1.06, .13)]])
    # 大天狗的斧：斧头落在石座上，长柄斜靠木架，刃口朝右磨得发亮
    x, y = 5.0, -5.2
    with a.at((x, y, z), yaw=.10):
        a.put(WT.stub(r, 1.75, .95, .34, .04).move(.12, 0, .12), "step", "#847C76", .04)
        a.put(WT.stub(r, 1.15, .60, .16, .03).move(.12, 0, .36), "step", "#8F8781", .04)
        for q in (-.62, .62):                                                                 # 靠架
            bar(a, r, (q, .62, .0), (q, .38, 1.90), .11, .11, ["#5A4636", "#634E3C"], "wood", up=(0, -1, 0), lite=False)
            bar(a, r, (q, 1.05, .0), (q, .46, 1.30), .08, .08, ["#5A4636"], "wood", up=(0, -1, 0), lite=False)
        for v, w in ((1.72, .40), (.92, .52)):
            bar(a, r, (-.80, w, v), (.80, w, v), .09, .12, ["#634E3C"], "wood", lite=False)
        with a.at((-.10, -.06, .40), R=K.rot(-.17, 0, 0) @ K.rot(0, -.05, 0)):
            T_ = np.linspace(-.02, 2.45, 9)
            a.put(K.tube([(.012 * sin(t * 2), 0, t) for t in T_], [.062, .062, .060, .056, .052, .050, .050, .054, .062], 12, r, .01), "wood", "#8A3226", .02, smooth=True)
            for t in (2.40, 1.55, .98):
                a.put(K.lathe([(.058, -.035), (.070, -.028), (.070, .028), (.058, .035)], 12).move(0, 0, t), "iron", "#3E4246", .02, smooth=True)
            P = np.array([(-.20, .26), (.12, .26), (.34, .16), (.60, -.02), (.72, .14), (.77, .38), (.76, .64), (.68, .90), (.56, 1.02), (.34, .80), (.12, .70), (-.20, .70)])
            th = np.interp(P[:, 0], [-.20, .10, .35, .60, .70], [.105, .095, .055, .030, .006])
            n = len(P)
            V = np.concatenate([np.column_stack([P[:, 0], -th, P[:, 1]]), np.column_stack([P[:, 0], th, P[:, 1]])])
            I = np.array([(-.10, .33), (.10, .33), (.34, .30), (.58, .16), (.64, .38), (.64, .62), (.55, .84), (.34, .67), (.10, .63), (-.10, .63)])          # 正背面里圈：做出一道斜棱
            for s_ in SIDES:                                                                  # 两面各一圈斜面加一块平面
                ti = np.interp(I[:, 0], [-.20, .10, .35, .60, .70], [.125, .115, .072, .044, .02])
                Pi = I[[0, 1, 2, 3, 3, 4, 5, 6, 6, 7, 8, 9]]
                tj = ti[[0, 1, 2, 3, 3, 4, 5, 6, 6, 7, 8, 9]]
                W = np.concatenate([np.column_stack([P[:, 0], s_ * th, P[:, 1]]), np.column_stack([Pi[:, 0], s_ * tj, Pi[:, 1]])])
                F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))]
                F = F if s_ < 0 else [f[::-1] for f in F]
                k = np.concatenate([ss(.52, .72, P[:, 0]), .25 * ss(.50, .62, Pi[:, 0])])
                c = mix(np.broadcast_to(rgb("#4C5256"), (2 * n, 3)), "#D3D8D8", k)
                a.paint(K.Piece(W, F, [.6] * n + [0]).box_uv(r), c, "iron", occ=.5)
            a.put(K.Piece(V, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], [.6] * n).box_uv(r), "iron", "#5A6064", .02, occ=.5)
            words = "大天狗"
            WT.words(a, words, (.0, 1.98), .085, "#E8D9A0", y=-.056, vert=True)
        WT.solid(a, TK.COLL, "axe", (.10, .28, .95), (1.75, 1.3, 2.1))
    TK.black_sign(a, x + 1.35, y - .35, z, [("大天狗の斧", 1.25), ("三百七十五キロ", 1.0), ("持ち上げてみよう", .9)], -.12, .98, .66, .42, "#EFE7D4", "#2B2624", .085, "#6B5643")
    # 开运石
    x, y = -4.9, -5.7
    for u, v, w, d, h in ((-.5, .1, .9, .8, .34), (.45, -.05, .95, .85, .32), (0, .5, 1.0, .6, .30)):
        WT.stone_at(a, x + u, y + v, z - .10, (w, d, h), base="#6E645F", moss=.1)
    BA.rock(a, r, (x, y + .08, z + .16), (1.18, .92, 1.05), .3, base="#5A5557", moss=.12, n=15, bevel=.09)
    with A.at((x, y + .08, z + .16), R=K.rot(0, 0, .3) @ np.diag([1.16, .92, .85])):                # 绳贴着石头腰走
        SR.tree_rope(A, rng, (0, 0), .455, .62)
    WT.solid(a, TK.COLL, "luck", (x, y + .1, z + .5), (1.6, 1.3, 1.3))
    TK.black_sign(a, x - 1.15, y - .55, z, [("開運の石", 1.3), ("撫でて福を授かる", .85)], .14, .92, .62, .34, "#EFE7D4", "#2B2624", .085, "#6B5643")
    # 绘马架、结签架：靠左边栏杆，朝 +X
    for k, (y, title) in enumerate(((-.6, "絵馬掛"), (3.2, "おみくじ"))):
        with a.at((-10.6, y, z), yaw=pi / 2):
            for u in (-1.35, 0, 1.35):
                bar(a, r, (u, 0, -.2), (u, 0, 2.05), .11, .11, ["#B23A2C", "#A83427"], "wood", up=(0, -1, 0), lite=False)
                WT.solid(a, TK.COLL, "ema", (u, 0, 1.0), (.14, .14, 2.1))
            WT.solid(a, TK.COLL, "ema", (0, 0, .9), (2.8, .16, 1.7))
            for v in (.62, 1.06, 1.50):
                bar(a, r, (-1.35, -.02, v), (1.35, -.02, v), .045, .06, ["#8E6F4E"], "wood", lite=True)
            for s in SIDES:                                                                  # 小披檐
                V = [(-1.62, 0, 2.34), (1.62, 0, 2.34), (1.62, s * .44, 2.08), (-1.62, s * .44, 2.08)]
                V += [(p, q, w - .04) for p, q, w in V]
                a.put(K.Piece(V, SR.SH.orient(V, [(0, 1, 2, 3), (4, 5, 6, 7), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)])).box_uv(r), "copper", "#3E464D", .03)
            bar(a, r, (-1.64, 0, 2.355), (1.64, 0, 2.355), .10, .07, ["#2C3238"], "wood", lite=True)
            bar(a, r, (-.55, -.10, 1.86), (.55, -.10, 1.86), .03, .24, ["#F0E9D8"], "wood", lite=True)
            line(a, title, (0, 1.86), .20, "#2B2624", y=-.125, bold=.016)
            for v in (.62, 1.06, 1.50):
                if k == 0:
                    for i in range(26):
                        u = -1.24 + 2.48 * (i % 13) / 12 + r.normal(0, .02)
                        if min(abs(u - q) for q in (-1.35, 0, 1.35)) > .10:
                            ema(a, u, v - .10 - .03 * (i > 12), -.050 - .016 * (i > 12) + r.normal(0, .002), ["#5E86A8", "#C7332A", "#7E9C5A", "#3E5F92"][int(r.integers(4))], r, r.normal(0, .10))
                else:
                    for i in range(44):                                                       # 结在横木上的签纸
                        u = r.uniform(-1.26, 1.26)
                        if min(abs(u - q) for q in (-1.35, 0, 1.35)) < .08:
                            continue
                        h = r.uniform(.07, .13)
                        V = np.array([(u - .018, -.050, v + .035), (u + .018, -.050, v + .035), (u + .012, -.058, v - .005), (u - .012, -.058, v - .005), (u + .030, -.050, v - h), (u - .026, -.050, v - h * .9)])
                        a.put(K.Piece(V, [(3, 2, 1, 0), (5, 4, 2, 3)]).box_uv(r), "cloth", "#F6F2E8", .03, occ=.3)
    # 勝男木门：两根带金头的大圆木架在黑柱上，从底下钻过去
    with A.at((-6.2, 5.0, z)):
        for s in SIDES:
            for y in (-.42, .42):
                SR.beam(A, rng, (s * 1.02, y, -.2), (s * 1.02, y, 2.34), .17, .17, SLATE, up=(0, -1, 0), lite=False)
                SR.cube(A, rng, (s * 1.02, y, .08), (.24, .24, .22), [INK])
                SR.solid(A, "kk%d%d" % (s > 0, y > 0), (s * 1.02, y, 1.1), (.2, .2, 2.4))
            SR.beam(A, rng, (s * 1.02, -.72, 2.40), (s * 1.02, .72, 2.40), .18, .16, SLATE, tip=GOLD, lite=False)
        for y in (-.36, .36):
            q = K.lathe([(.15, -1.55), (.19, -1.2), (.205, 0), (.19, 1.2), (.15, 1.55)], 12)
            q.uv = q.uv[:, ::-1]                                                              # 木纹顺着圆木走
            A.add(q.turn(0, pi / 2, 0).move(0, y, 2.67), pick(rng, ["#8A6A4C"]), "wood", True)
            for s in SIDES:
                A.add(K.lathe([(.178, -.30), (.165, .02), (.12, .04), (.01, .045)], 12).turn(0, s * pi / 2, 0).move(s * 1.54, y, 2.67), GOLD, "iron")
        SR.straw_rope(A, rng, (-.92, -.52, 2.32), (.92, -.52, 2.32), .07, .045, (.2, .5, .8), (), 9, 24, .8, 5)
        SR.solid(A, "kkt", (0, 0, 2.62), (3.1, 1.1, .5))
    TK.black_sign(a, -4.75, 4.35, z, [("勝男木", 1.4), ("くぐれば縁結び", .9)], .2, 1.0, .58, .36, "#EFE7D4", "#2B2624", .09, "#6B5643")
    for i in range(5):                                                                       # 从侧面绕到平台的踏石
        WT.stone_at(a, -6.2 + r.normal(0, .12), 6.6 + 1.35 * i, z - .05, (.75, .55, .10), base="#857B75", moss=0)
        WT.stone_at(a, 6.0 + r.normal(0, .12), 3.2 + 1.7 * i, z - .05, (.75, .55, .10), base="#857B75", moss=0)
    # 小末社
    st = Black()
    with A.at((-9.4, 9.2, z)):
        SR.hokora(A, rng, st, "kmas", .62, .55, .55)
        SR.straw_rope(A, rng, (-.55, -.72, 1.62), (.55, -.72, 1.62), .06, .035, (.2, .5, .8), (), 7, 18, .6, 5)
        with A.at((0, -1.95, 0)):
            TK.sky_torii(A, rng, 2.15, ("#C7332A", "#BE2D26", "#D03B30"), 12, wrap=.10)
            for s in SIDES:
                SR.solid(A, "kmt%d" % (s > 0), (s * .66, 0, 1.0), (.16, .16, 2.0))
        for s in SIDES:
            A.add(K.lathe([(.05, 0), (.075, .06), (.06, .16), (.045, .20), (.055, .23)], 10).move(s * .52, -.95, .30), "#EDEAE0", "white", True)
    # 消防桶、扫帚、垃圾分类箱、长凳、告示
    SHOP = K.load("m8_shop")
    with a.at((11.35, -5.2, z)):
        for i in range(3):
            SHOP.bucket(a, 0, .42 * i, .42, .13, .25, "#C2392C", "metal")
        bar(a, r, (0, -.25, .39), (0, 1.1, .39), .30, .05, ["#7D6650"], "wood", lite=False)
        for v in (-.15, 1.0):
            bar(a, r, (0, v, -.02), (0, v, .37), .24, .06, ["#6B5643"], "wood", up=(0, -1, 0), lite=False)
        WT.solid(a, TK.COLL, "bk", (0, .42, .35), (.36, 1.4, .8))
    with a.at((0, 0, z)):
        SHOP.broom(a, 11.9, -3.2, .02, (.14, .02), 1.3)
    for x, y, w in ((7.4, -6.6, 0.0), (-11.2, -7.0 + .3, 0.0)):
        WT.bench(a, TK.COLL, x, y + .1, z, w, 1.6)
    with a.at((5.0, -26.3, z1(5.0, -26.3)), yaw=-.18):                                         # 路口：标高柱
        bar(a, r, (0, 0, -.4), (0, 0, 2.7), .20, .20, ["#7A6450"], "wood", up=(0, -1, 0), lite=False)
        a.put(K.lathe([(.145, 0), (.10, .06), (.001, .10)], 4).turn(0, 0, pi / 4).move(0, 0, 2.7), "wood", "#5E4A3A", .02)
        WT.solid(a, TK.COLL, "post", (0, 0, 1.3), (.24, .24, 2.8))
    with A.at((5.0, -26.3, z1(5.0, -26.3)), yaw=-.18):
        SR.text(A, "富士山五合目", .27, (0, -.10, 1.62), "#F3EDDE", .012)
        SR.text(A, "標高二三〇五米", .10, (.0, -.10, .42), "#F3EDDE", .012)
    WT.signpost(a, TK.COLL, 3.9, -21.0 + .3, z1(3.9, -20.7), [("小御嶽神社", -1), ("展望台", -1), ("吉田口登山道", 1)], .15, 2.0)
    for x, y in ((3.5, -26.7), (-6.9, -26.7)):
        q = z1(x, y)
        a.put(WT.stub(r, .34, .34, .035, .008, 0).move(x, y, q + .02), "paint", "#C95A2C", .03)
        for i, (r0, z0, r1, zz) in enumerate(((.125, .03, .095, .22), (.095, .22, .075, .36), (.075, .36, .045, .55), (.045, .55, .022, .66))):
            a.put(K.lathe([(r0, z0), (r1, zz)] + ([(.001, .665)] if i == 3 else []), 10).move(x, y, q), "paint", "#EDE8DC" if i == 1 else "#D2622E", .02, smooth=True)
        WT.solid(a, TK.COLL, "cone", (x, y, .35), (.3, .3, .8))
    return [put(A, "YARD_komitake", occ=.6), close(a, (), .5)]


def k_deck():
    """展望台：木平台挑在台地后面，格栅裙板、斜撑，栏杆前摆投币望远镜、山中湖的斜面导览牌、长凳，角上一块标高牌。"""
    rng = np.random.default_rng(1791)
    A = SR.Asm()
    a = WT.Asm("DECK_props", 1792)
    r = a.rng
    x0, x1, y0, y1, zf = DK
    cols = ("#9C8468", "#8C755B", "#AB9277", "#80694F")
    SR.boards(A, rng, x0, x1, y0 + .02, y1, zf, "y", .165, cols)
    SR.deck(A, "kdk", [[(x0, y0 - .1, zf), (x1, y0 - .1, zf)], [(x0, y1, zf), (x1, y1, zf)]])
    for x in (x0, x1):                                                                      # 边梁
        SR.beam(A, rng, (x, y0, zf - .18), (x, y1, zf - .18), .07, .24, ["#6E5943", "#786149"], "wood", lite=False)
    SR.beam(A, rng, (x0, y1, zf - .18), (x1, y1, zf - .18), .07, .24, ["#6E5943"], "wood", lite=False)
    SR.beam(A, rng, (x0, y0 - .02, zf - .10), (x1, y0 - .02, zf - .10), .06, .17, ["#6E5943"], "wood", lite=False)
    for y in np.linspace(y0 + 1.6, y1 - .3, 4):
        SR.beam(A, rng, (x0, y, zf - .20), (x1, y, zf - .20), .10, .20, ["#5E4B3A"], "wood")
    X_ = np.linspace(x0 + .2, x1 - .2, 7)
    for x in X_:
        for y in (y0 + 2.4, y1 - .15):
            SR.stone(A, rng, (x, y, z1(x, y) + .02), (.34, .34, .26), VOLC)
            SR.beam(A, rng, (x, y, .08), (x, y, zf - .10), .15, .15, ["#66523F", "#5E4B3A"], "wood", up=(0, -1, 0), lite=False)
    for a0, b0 in zip(X_[:-1], X_[1:]):                                                      # 前沿斜撑
        SR.beam(A, rng, (a0, y1 - .15, .20), (b0, y1 - .15, zf - .30), .05, .10, ["#66523F"], "wood")
    TK.wood_rail(A, rng, "kdr", [(x0 + .06, y0 + .35), (x0 + .06, y1 - .06), (x1 - .06, y1 - .06), (x1 - .06, y0 + .35)], zf, 1.02, 1.6, ["#8C6F52", "#7F6449", "#97795B"])
    for i, x in enumerate((-4.6, 4.6)):                                                      # 投币望远镜
        with a.at((x, y1 - .62, zf), yaw=pi + (.18 if i else -.18)):
            a.put(K.lathe([(.20, 0), (.20, .03), (.12, .05), (.065, .10), (.055, 1.02), (.09, 1.06), (.09, 1.12), (.05, 1.14)], 12), "iron", "#5F7F8C", .02, smooth=True)
            a.put(WT.stub(r, .20, .16, .26, .03, 0).move(0, 0, 1.24), "iron", "#5F7F8C", .02)
            for s in SIDES:
                a.put(K.lathe([(.050, -.30), (.055, -.27), (.058, .08), (.075, .10), (.082, .30), (.070, .31)], 10).turn(pi / 2, 0, 0).move(s * .075, 0, 1.40), "iron", "#4F6D79", .02, smooth=True)
                a.put(K.lathe([(.066, .285), (.001, .286)], 10).turn(pi / 2, 0, 0).move(s * .075, 0, 1.40), "tone", "#22303A", 0)
                a.put(K.lathe([(.046, -.285), (.001, -.286)], 10).turn(pi / 2, 0, 0).move(s * .075, 0, 1.40), "tone", "#22303A", 0) if False else None
            a.put(WT.stub(r, .10, .01, .06, .002, 0).move(0, .086, 1.25), "tone", "#E8DFC8", 0)
            WT.solid(a, TK.COLL, "scope", (0, 0, .7), (.36, .36, 1.5))
    WT.PG.view_board(a, r, (0, y1 - .50, zf), 0)
    WT.solid(a, TK.COLL, "vb", (0, y1 - .50, zf + .5), (1.2, .5, 1.1))
    for i, (x, y, w) in enumerate(((-2.6, 16.6, pi), (2.6, 16.6, pi), (-6.6, 18.4, pi / 2))):
        SR.graft(A, (x, y, zf), w)(PG.bench)
        c, s = cos(w), sin(w)
        SR.solid(A, "kdb%d" % i, (x, y, zf + .25), (1.7, .56, .5), w)
        SR.mark(A, "seat", "kd%d" % i, (x + .04 * s, y - .04 * c, zf + .455), w, n=2, high=.45)
    with a.at((6.3, 20.3, zf), yaw=.0):
        for s in SIDES:
            bar = WT.PG.bar
            bar(a, r, (s * .78, 0, -.05), (s * .78, 0, 1.72), .10, .10, ["#5E4B3A"], "wood", up=(0, -1, 0), lite=False)
        bar(a, r, (-.92, -.02, 1.28), (.92, -.02, 1.28), .05, .66, ["#7A5C42"], "wood", lite=False)
        line(a, "富士山五合目展望台", (0, 1.42), .165, "#F3EDDE", y=-.062, bold=.016)
        line(a, "標高2305m", (0, 1.13), .190, "#F3EDDE", y=-.062, bold=.018)
        WT.solid(a, TK.COLL, "alt", (0, 0, .9), (1.8, .14, 1.8))
    for i, (x, y) in enumerate(((x0 + .35, y1 - .35), (x1 - .35, y1 - .35))):                    # 平台角灯
        with A.at((x, y, zf)):
            SR.beam(A, rng, (0, 0, 0), (0, 0, 1.55), .09, .09, ["#5E4B3A"], "wood", up=(0, -1, 0), lite=False)
            A.add(K.lathe([(.075, 1.55), (.085, 1.75), (.075, 1.78)], 8), "#FFF0CC", "lamp", True)
            A.add(K.lathe([(.15, 1.77), (.13, 1.80), (.02, 1.88), (.001, 1.885)], 8), "#4B545C", "copper", True)
            SR.mark(A, "lantern", "kdl%d" % i, (0, 0, 1.66), r=5.0, reach=5.5)
            SR.solid(A, "kdl%d" % i, (0, 0, .9), (.16, .16, 1.9))
    return [put(A, "DECK_komitake", occ=.7), close(a, (), .5)]


def komitake():
    todo = dict(path=k_path, wood=k_wood, terrace=k_terrace, haiden=k_haiden, honden=k_honden, office=k_office, yard=k_yard, deck=k_deck, koma=k_koma, plants=k_plants)
    obs = []
    for k, fn in todo.items():
        if not PART or k in PART:
            q = fn()
            obs += [o for o in (q if isinstance(q, list) else [q]) if o and k != "plants"]
    if not PART or "ground" in PART:
        k_ground(obs)
    if PART and "marks" not in PART:
        return
    rng = np.random.default_rng(1799)
    A = SR.Asm()
    for i, (x, y, kind, h) in enumerate(TREES):
        z = TH if abs(x) < TX and TY[0] < y < TY[1] else z1(x, y)
        SR.mark(A, "tree", "km%d" % i, (x, y, z), rng.uniform(0, TAU), kind=kind, h=h)
    zp = .074
    SR.folk([(.7, -25.8, zp, pi - .1, "visitor"), (-.5, -20.4, zp, pi + .1, "visitor"), (-1.5, -19.7, zp, pi, "visitor"), (-1.2, -13.4, zp, pi - .5, "hiker"), (-.7, -2.9, TH + .03, pi, "pray"), (.5, -3.1, TH + .03, pi, "photo"), (6.9, -.6, TH, pi / 2, "visitor"), (6.8, .5, TH, pi / 2, "visitor"),
             (-8.0, -6.6, TH, pi, "wash"), (3.7, -7.2, TH, pi - .4, "visitor"), (-8.9, -.4, TH, -pi / 2, "visitor"), (-1.7, 20.2, DK[4], pi, "photo"), (3.3, 19.9, DK[4], pi - .2, "visitor"), (-6.2, 2.4, TH, pi, "visitor")], "km")


def komitake_far():
    """远景剪影：红鸟居、台地、黑顶三叠、授与所、平台。"""
    rng = np.random.default_rng(1798)
    A = SR.Asm()
    B = lambda c, s, col, yaw=0.0, top=1.0: SR.cube(A, rng, c, s, [col], "iron", yaw, jit=0, top=top)

    def gable(cx, cy, hx, D, ze, zr, col, wall, yaw=0.0, th=.35):
        """脊沿局部 X 的两坡顶加两片山墙。"""
        with A.at((cx, cy, 0), yaw=yaw):
            V = [(-hx, -D, ze), (hx, -D, ze), (hx, 0, zr), (-hx, 0, zr), (-hx, D, ze), (hx, D, ze)]
            V += [(x, y, z - th) for x, y, z in V]
            F = SR.SH.orient(V, [(0, 1, 2, 3), (3, 2, 5, 4), (6, 7, 8, 9), (9, 8, 11, 10), (0, 1, 7, 6), (4, 5, 11, 10), (0, 3, 9, 6), (3, 4, 10, 9), (1, 2, 8, 7), (2, 5, 11, 8)])
            A.add(K.Piece(V, F).box_uv(), col, "iron")
            for s in SIDES:
                P = [(s * hx * .72, -D * .62, 0), (s * hx * .72, D * .62, 0), (s * hx * .72, D * .62, ze - th + (zr - ze) * .38), (s * hx * .72, 0, zr - th), (s * hx * .72, -D * .62, ze - th + (zr - ze) * .38)]
                A.add(K.Piece(P, [tuple(range(5)) if s > 0 else tuple(range(4, -1, -1))]).box_uv(), wall, "iron")
    for s in SIDES:
        A.add(K.tube([(s * 2.1, -23.6, 0), (s * 1.79, -23.6, 4.6)], .22, 5, caps=False), "#C7332A", "iron", True)
        B((s * 7.5, TY[0], TH + .55), (9.6, .12, .8), "#BE2D26")
        for q in range(3):
            B((s * 2.4 - .8, -20.5 + 3.6 * q, .5), (.12, 3.4, .8), "#BE2D26")
    B((0, -23.6, 4.10), (5.9, .17, .33), "#C7332A"), B((0, -23.6, 4.86), (6.25, .36, .40), "#C7332A"), B((0, -23.6, 5.14), (6.5, .5, .18), "#2A2829")
    B((-4.75, -25.2, 1.45), (.62, .13, 2.9), "#F2EFE7", .16)
    B((0, 3.0, TH / 2), (2 * TX, 22.0, TH), "#6A5C56")
    A.add(K.Piece([(-TX, TY[0], TH + .01), (TX, TY[0], TH + .01), (TX, TY[1], TH + .01), (-TX, TY[1], TH + .01)], [(0, 1, 2, 3)]).box_uv(), "#8C7468", "iron")
    gable(0, 2.65, 5.35, 4.75, PZ + 2.55, PZ + 7.05, "#3C444B", "#7A2A24", pi / 2)
    B((0, 2.65, PZ + 7.3), (.6, 10.9, .6), "#24282D")
    gable(0, 11.35, 3.05, 2.8, PZ + 3.45, PZ + 6.15, "#3C444B", "#B8342A")
    B((0, 11.35, PZ + 6.35), (6.2, .45, .45), "#24282D")
    for y in (-2.28, 7.58):
        for s in SIDES:
            with A.at((0, y, PZ + 7.3), R=K.rot(0, -s * .80, 0)):
                B((s * 1.0, 0, 0), (2.1, .12, .28), "#4A525A")
    for y in np.linspace(-1.3, 6.6, 5):
        B((0, y, PZ + 8.0), (1.9, .3, .3), "#2E353C")
    gable(9.35, -.35, 3.85, 2.4, TH + 2.7, TH + 4.15, "#3C444B", "#E0D6C2", -pi / 2, .25)
    gable(-8.4, -4.9, 1.7, 1.35, TH + 2.5, TH + 3.2, "#5A7A70", "#8A6E50", 0, .15)
    B((0, 17.7, DK[4] - .1), (16, 7.4, .22), "#8C755B"), B((0, DK[3], DK[4] + .5), (16, .1, .9), "#8C6F52")
    for s in SIDES:
        B((s * DK[1], 17.7, DK[4] + .5), (.1, 7.4, .9), "#8C6F52")
    ob = A.g.to_object("Komitake_far", TK.COLL, SR.M.list, sharp=34)
    bpy.context.view_layer.update()
    SR.shade(ob, 1.2, .35, False, [])


VIEWS = {
    "gate": ((.5, -30.6, 1.75), (-.1, -20, 2.45), 27, (900, 1200)), "larch": ((-1.6, -29.4, 1.6), (-5.6, -22.6, 2.3), 26, (900, 1200)), "gable": ((.0, -5.6, 2.65), (0, 1.0, 6.4), 21, (900, 1200)), "front": ((-4.2, -14.6, 2.2), (.6, 0, 4.2), 25, (1200, 900)),
    "court": ((-1.2, -7.2, 2.75), (4.6, -1.0, 2.6), 22, (1250, 850)), "left": ((.2, -6.4, 2.75), (-8.4, 0, 2.0), 22, (1250, 850)), "axe": ((4.6, -7.9, 2.65), (5.4, -5.2, 2.15), 28, (1000, 900)), "kat": ((-4.2, 2.0, 2.7), (-7.8, 7.0, 2.3), 24, (1200, 850)), "ema": ((-8.7, .4, 2.6), (-10.8, -.7, 2.25), 28, (1100, 800)), "luck": ((-3.6, -7.6, 2.6), (-5.2, -5.5, 1.75), 28, (1000, 800)), "shop": ((6.0, -1.4, 2.7), (9.2, -.3, 2.4), 24, (1100, 850)),
    "deck": ((-5.6, 14.9, 2.85), (1.5, 21.0, 1.7), 24, (1250, 850)), "view": ((1.6, 18.0, 2.9), (0, 40, -3), 28, (1250, 850)), "back": ((17, 34, 13), (0, 6, 2.5), 28, (1250, 850)), "side": ((34, -24, 16), (0, -3, 2), 30, (1250, 850)), "top": ((0, -5, 74), (0, -4.9, 0), 36, (1000, 1350)),
    "door": ((0.2, -1.5, 3.0), (0, 1.6, 3.0), 24, (900, 1100)), "path": ((-1.6, -17.4, 1.7), (.2, -9, 1.9), 24, (1200, 850)), "rside": ((6.4, 6.0, 2.7), (.8, 5.2, 4.4), 20, (1200, 900)), "gateback": ((-1.6, -13.8, 1.7), (0, -24, 2.4), 28, (1000, 1000)),
}
ROUTES = [("参道—社殿", .0, [(0, -27.0), (0, -23.6), (-.7, -20), (-2.0, -15), (-1.0, -11.6), (0, -10.2), (0, -7.8), (0, -2.8), (0, -1.0)]), ("授与所", TH, [(0, -5), (3.4, -3.1), (6.8, -2.6), (6.9, .4), (6.0, 3.2), (6.0, 10), (5.4, 13.6), (5.2, 15), (2.6, 18.4), (0, 20.2)]),
          ("左侧", TH, [(0, -4.4), (-3.4, -4.0), (-6.2, -3.4), (-8.0, -2.8), (-8.9, 0), (-8.4, 3), (-6.2, 3.8), (-6.2, 6.2), (-6.2, 13.6), (-5.4, 15.4), (-3.0, 19)]), ("手水", TH, [(-5, -3.6), (-7.2, -3.6), (-8.4, -3.7)])]


def main():
    for n in K.argv() or ["komitake", "komitake_far"]:
        TK.setup(n)
        globals()[n]()
        bpy.context.view_layer.update()
        TK.finish(n, 70000 if n.endswith("_far") else 5e6)
        if not n.endswith("_far"):
            TK.check(n, ROUTES)
        TK.shots(n, VIEWS if not n.endswith("_far") else {k: VIEWS[k] for k in ("side", "back")})
        for o in list(TK.COLL.objects):
            bpy.data.objects.remove(o)


if __name__ == "__main__":
    main()
