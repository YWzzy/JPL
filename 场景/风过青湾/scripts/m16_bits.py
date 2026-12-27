"""《风过青湾》M16 小件库：红叶回廊的小摊（m16_momiji.py）和缆车站（m16_rope.py）共用的摆设。

不单独运行。由调用的脚本 `BT = load(...)` 以后先 `BT.setup(W)`，W 是 m13_waters。
每个小件都是 f(a, x, y, z, …, yaw)：站在 (x, y, z) 上、正面朝局部 −Y，只往装配器 a 里加几何，不给碰撞盒（要挡人的由摆的地方自己给）。
"""
import math

import numpy as np

pi, cos, sin, TAU = math.pi, math.cos, math.sin, 2 * math.pi
W = K = T = PG = BA = None
SIDES = (-1, 1)
SHADE = "cloth"                                                                  # 窗帘、卷帘用的材质名：有灯从后面透出来的地方换成会发亮的那种


def setup(waters):
    global W, K, T, PG, BA
    W = waters
    K, T, PG, BA = W.K, W.T, W.PG, W.BA


def A3(*q):
    return np.array(q, float)


UP = A3(0, 0, 1)


class indoor:
    """屋里的盆栽不跟着季节变黄：这一段里 "plant" 换成 "green"（材质表里没有 green 就不换）。"""

    def __enter__(self):
        self.i, self.b = T.M.idx["plant"], T.M.base["plant"]
        T.M.idx["plant"], T.M.base["plant"] = T.M.idx.get("green", self.i), T.M.base.get("green", self.b)

    def __exit__(self, *q):
        T.M.idx["plant"], T.M.base["plant"] = self.i, self.b


def ball(q, n=8, m=5, sz=1.0):
    t = np.linspace(-pi / 2, pi / 2, m)
    return K.lathe([(max(q * cos(k), .001), q * sz * sin(k)) for k in t], n)


def tube(a, P, r_, col, mat="iron", n=6, caps=True, j=.03):
    a.put(K.tube(P, r_, n, caps=caps), mat, col, j, smooth=True)


def turned(a, prof, x, y, z, col, mat="glaze", n=12, j=.02, smooth=True):
    a.put(K.lathe(prof, n).move(x, y, z), mat, col, j, smooth=smooth)


def txt(a, s, c, h, col, y, **k):
    W.words(a, s, c, h, col, y=y, **k)


# ---------------------------------------------------------------------------- 摊子和店里的家伙
def gas(a, x, y, z=0.0, yaw=0.0, col="#8E9694"):
    """煤气罐：灰罐、护圈、阀门和一截橙色软管。"""
    with a.at((x, y, z), yaw=yaw):
        turned(a, [(.10, 0), (.15, .02), (.155, .10), (.155, .52), (.13, .62), (.06, .67), (.03, .68)], 0, 0, 0, col, "glaze", 14)
        turned(a, [(.155, .28), (.158, .285), (.158, .335), (.155, .34)], 0, 0, 0, "#C23A2B", "glaze", 14)
        t = np.linspace(-2.4, 2.4, 12)
        a.put(K.Piece([(.105 * cos(q), .105 * sin(q), v) for v in (.62, .80) for q in t], [(i, i + 1, 13 + i, 12 + i) for i in range(11)] + [(12 + i, 13 + i, i + 1, i) for i in range(11)]).box_uv(), "iron", col, .02)
        turned(a, [(.022, .66), (.022, .74), (.04, .745), (.04, .77), (.002, .78)], 0, 0, 0, "#C9A13E", "iron", 8)
        tube(a, [(.0, -.02, .72), (.0, -.16, .70), (.05, -.24, .50), (.10, -.24, .12), (.30, -.22, .03)], .012, "#D9732E", "glaze", 6)


def chair(a, x, y, z=0.0, yaw=0.0, col="#4E7186"):
    """折叠椅：铁管架、布面坐垫和靠背。"""
    with a.at((x, y, z), yaw=yaw):
        for s in SIDES:
            tube(a, [(s * .20, -.22, 0), (s * .20, .16, .44), (s * .20, .22, .82)], .012, "#B4B9B6")
            tube(a, [(s * .18, .24, 0), (s * .18, -.18, .44)], .012, "#B4B9B6")
        for y0, z0 in ((-.22, .02), (.24, .02), (.22, .81)):
            tube(a, [(-.20, y0, z0), (.20, y0, z0)], .011, "#B4B9B6")
        a.B(-.20, .20, -.20, .17, .425, .46, col, "cloth", b=.012)
        a.B(-.20, .20, .185, .215, .60, .80, col, "cloth", b=.010)


def cooler(a, x, y, z=0.0, yaw=0.0, col="#4E86A6", w=.56, d=.36, h=.36, open_=False):
    """冰桶：蓝身白盖、提手、放水阀；开着盖就露出冰和瓶子。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        a.B(-w / 2, w / 2, -d / 2, d / 2, 0, h, col, "glaze", b=.03)
        a.b(-w / 2 - .004, w / 2 + .004, -d / 2 - .004, d / 2 + .004, h * .30, h * .36, "#EDEFEA", "glaze", skip="tb", j=0)
        if open_:
            a.b(-w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, h - .02, h + .002, "#DCEAF0", "glaze", skip="b", j=0)
            for k in range(26):
                a.put(K.stone(r, .05, .05, .04, n=1, corner=.2, rough=.05, cuts=0, wear=0, skew=.1).move(r.uniform(-w / 2 + .06, w / 2 - .06), r.uniform(-d / 2 + .06, d / 2 - .06), h + .012), "glaze", "#E9F4F8", .04)
            for k in range(6):
                bottle(a, -w / 2 + .09 + k * (w - .18) / 5, r.uniform(-.06, .06), h - .06, .032, .22, ["#4F8A5A", "#C9702E", "#B9D3DA", "#7A4632"][k % 4])
            with a.at((0, d / 2, h), R=K.rot(-1.75, 0, 0)):
                a.B(-w / 2, w / 2, -.05, 0, 0, d, "#EDEFEA", "glaze", b=.012)
        else:
            a.B(-w / 2 - .012, w / 2 + .012, -d / 2 - .012, d / 2 + .012, h, h + .055, "#EDEFEA", "glaze", b=.02)
        for s in SIDES:
            a.B(s * w / 2 - .02, s * w / 2 + .03, -.07, .07, h * .66, h * .74, "#EDEFEA", "glaze", b=.008)
        turned(a, [(.015, 0), (.02, .02), (.02, .05), (.002, .055)], w * .36, -d / 2 - .04, .05, "#EDEFEA", "glaze", 7)


def bottle(a, x, y, z, r_=.032, h=.22, col="#4F8A5A", cap="#E9E4D6", label=None):
    turned(a, [(r_ * .92, 0), (r_, .012), (r_, h * .58), (r_ * .45, h * .80), (r_ * .40, h * .95)], x, y, z, col, "glaze", 8, .03)
    turned(a, [(r_ * .46, h * .94), (r_ * .46, h), (.001, h + .002)], x, y, z, cap, "glaze", 7, 0)
    if label:
        turned(a, [(r_ * 1.02, h * .18), (r_ * 1.02, h * .46)], x, y, z, label, "paper", 8, 0)


def sauces(a, x, y, z, n=4, dx=.075):
    """一排调料：瓶、罐、挤瓶。"""
    C = [("#7A2E1C", "#E9E4D6"), ("#3A2622", "#C23A2B"), ("#E3B437", "#F1EDE2"), ("#C9402F", "#F1EDE2"), ("#E9E0CC", "#5C7F55"), ("#8A6A3C", "#3A2622")]
    for k in range(n):
        c, q = C[k % 6]
        if k % 3 == 2:
            turned(a, [(.030, 0), (.033, .01), (.033, .13), (.012, .155), (.006, .20)], x + dx * k, y, z, c, "glaze", 8)
        else:
            bottle(a, x + dx * k, y + (.02 if k % 2 else 0), z, .027, .17 + .03 * (k % 2), c, q, "#EFE6CF")


def cups(a, x, y, z, n=3, h=.09, r_=.036, col="#F6F1E4", band="#C23A2B", tall=5):
    """倒扣着摞起来的纸杯几摞。"""
    for k in range(n):
        m = tall - k % 3
        for i in range(m):
            turned(a, [(r_, i * .022), (r_ * .78, i * .022 + h), (.001, i * .022 + h)] if i == m - 1 else [(r_, i * .022), (r_ * .94, i * .022 + .024)], x + (r_ * 2.25) * k, y, z, col if i % 2 == 0 else "#EFE8D8", "paper", 10, 0)
        turned(a, [(r_ * .90, (m - 1) * .022 + h * .45), (r_ * .84, (m - 1) * .022 + h * .72)], x + (r_ * 2.25) * k, y, z, band, "glaze", 10, 0)


def bowls(a, x, y, z, n=3, r_=.075, col=("#7A3B2C", "#2F3E46"), tall=5):
    """摞着的碗。"""
    for k in range(n):
        for i in range(tall - k % 2):
            turned(a, [(r_ * .45, i * .026), (r_ * .85, i * .026 + .028), (r_, i * .026 + .06), (r_ * .93, i * .026 + .058), (.002, i * .026 + .045)], x + r_ * 2.15 * k, y, z, col[k % len(col)], "glaze", 11, .03)


def bags(a, x, y, z, n=5, col="#D9B98C", stamp="#A62C25", w=.13, h=.21, yaw=0.0):
    """折好的纸袋斜靠成一排。"""
    with a.at((x, y, z), yaw=yaw):
        for k in range(n):
            with a.at((0, .022 * k, 0), R=K.rot(-.10 - .02 * k, 0, 0)):
                a.B(-w / 2 + .006 * (k % 2), w / 2 + .006 * (k % 2), 0, .012, 0, h, col, "paper", b=.003)
                if k == 0:
                    t = np.arange(12) * TAU / 12
                    a.put(K.Piece([(.032 * cos(q), -.003, h * .52 + .032 * sin(q)) for q in t], [tuple(range(12))]).box_uv(), "tone", stamp, 0, occ=0)


def openbag(a, x, y, z, col="#D9B98C", w=.10, h=.13, fill=None, yaw=0.0):
    """张着口的小纸袋，里面装着东西。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        q = [(-w / 2, -w * .3), (w / 2, -w * .3), (w / 2, w * .3), (-w / 2, w * .3)]
        V = [(u * .9, v * .9, 0) for u, v in q] + [(u * 1.06, v * 1.06, h + (.012 if i % 2 else 0)) for i, (u, v) in enumerate(q)]
        F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
        a.put(K.Piece(V, F + [f[::-1] for f in F]).box_uv(r), "paper", col, .03)
        if fill:
            for k in range(5):
                a.put(ball(w * .24, 7, 4).move(r.uniform(-w * .28, w * .28), r.uniform(-w * .16, w * .16), h * .95), "glaze", fill[k % len(fill)], .05, smooth=True)


def slats(a, x, y, z, items, dx=.225, h=.64, col="#E9D9B4", ink="#2E2622", price="#B3271F"):
    """一排价目木牌：竖写品名，底下一小行价钱。items=[(名, 价)]，z 是牌子顶。"""
    n = len(items)
    tube(a, [(x - dx * n / 2 - .05, y - .006, z + .015), (x + dx * n / 2 + .05, y - .006, z + .015)], .010, "#8A6A4C", "wood", 6)
    for i, (s, p) in enumerate(items):
        u = x + dx * (i - (n - 1) / 2)
        a.b(u - dx * .42, u + dx * .42, y - .012, y + .004, z - h, z, [col, "#E3CFA4", "#EFE2C2"][i % 3], "wood", skip="k", j=.02)
        q = min(dx * .56, (h - .17) / max(len(s), 1) / 1.06)
        txt(a, s, (u, z - .035 - q * len(s) * .53 - .01), q, ink, y - .016, vert=True)
        txt(a, p, (u, z - h + .065), min(.066, dx * .78 / len(p)), price, y - .016, gap=.80)


def tag(a, x, y, z, text, w=.20, ink="#A5382B"):
    a.put(K.Piece([(x - w / 2, y - .01, z), (x + w / 2, y - .01, z), (x + w / 2, y + .03, z + .10), (x - w / 2, y + .03, z + .10)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "paper", "#F6EFDC", 0, occ=.2)
    with a.at((x, y - .012, z), R=K.rot(-.38, 0, 0)):
        txt(a, text, (0, .054), .046, ink, -.004)


def tray(a, x, y, z, yaw=0.0):
    """找零的小盘：毛面、几枚硬币。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.10, .10, -.07, .07, 0, .012, "#3E6A78", "glaze", b=.006)
        a.b(-.085, .085, -.055, .055, .011, .015, "#2F525E", "cloth", skip="b", j=0)
        for k, (u, v, c) in enumerate(((-.04, .01, "#C9CCC8"), (.02, -.02, "#C98B4A"), (.045, .022, "#C9CCC8"), (-.01, .03, "#D9B45E"))):
            turned(a, [(.013, 0), (.013, .004), (.001, .004)], u, v, .015, c, "iron", 9, 0)


def till(a, x, y, z, yaw=0.0):
    """收银机：小屏、按键、抽屉。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.17, .17, -.15, .15, 0, .09, "#DAD5C8", "glaze", b=.01)
        a.b(-.15, .15, -.156, -.15, .02, .07, "#B9B3A4", "glaze", skip="k", j=0)
        with a.at((0, -.02, .09), R=K.rot(.45, 0, 0)):
            a.B(-.15, .15, -.10, .10, 0, .03, "#C9C3B4", "glaze", b=.006)
            for i in range(4):
                for j in range(3):
                    a.b(-.13 + .045 * i, -.095 + .045 * i, -.08 + .045 * j, -.045 + .045 * j, .03, .038, ["#F1EDE2", "#F1EDE2", "#D9706A"][(i + j) % 3 if i == 3 else 0], "glaze", skip="b", j=0)
        a.B(-.07, .13, .08, .11, .12, .24, "#3A3C3E", "glaze", b=.006)
        a.b(-.055, .115, .074, .08, .14, .22, "#BFE0D0", "lamp", skip="k", j=0)


def steamer(a, x, y, z, r_=.17, n=3, lid=True, fill=None):
    """竹蒸笼一摞。"""
    for i in range(n):
        turned(a, [(r_, i * .085), (r_ + .006, i * .085 + .01), (r_ + .006, i * .085 + .07), (r_, i * .085 + .08), (r_ * .92, i * .085 + .08), (r_ * .92, i * .085 + .03)], x, y, z, ["#D9BE8E", "#CFB07C"][i % 2], "wood", 18, .03, False)
        for q in (.018, .058):
            turned(a, [(r_ + .007, i * .085 + q), (r_ + .012, i * .085 + q + .006), (r_ + .007, i * .085 + q + .012)], x, y, z, "#A9814E", "wood", 18, 0)
    top = n * .085
    if lid:
        turned(a, [(r_ + .004, top), (r_ * .9, top + .035), (r_ * .4, top + .055), (.03, top + .058), (.03, top + .08), (.002, top + .085)], x, y, z, "#D9BE8E", "straw", 18, .03)
    else:
        turned(a, [(r_ * .92, top - .03), (.002, top - .03)], x, y, z, "#C9A874", "straw", 18, 0)
        for k in range(7):
            t = k * TAU / 6
            q = 0 if k == 6 else r_ * .58
            a.put(ball(r_ * .25, 9, 5, .75).move(x + q * cos(t), y + q * sin(t), z + top + .012), "glaze", fill or "#F6F1E4", .02, smooth=True)


def stove(a, x, y, z, yaw=0.0, lit=True):
    """单眼燃气灶。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.21, .21, -.17, .17, 0, .10, "#5C6162", "iron", b=.012)
        for k in range(4):
            t = k * pi / 2 + pi / 4
            a.b(.09 * cos(t) - .05, .09 * cos(t) + .05, .09 * sin(t) - .008, .09 * sin(t) + .008, .10, .125, "#2A2A2C", "iron", skip="b")
        turned(a, [(.055, .10), (.060, .112), (.03, .118)], 0, 0, 0, "#C9702E" if lit else "#3A3C3E", "lamp" if lit else "iron", 12, 0)
        a.b(.11, .15, -.19, -.17, .035, .075, "#2A2A2C", "iron", skip="k")


def pot(a, x, y, z, r_=.17, h=.20, col="#8E9694", lid=False, soup=None):
    turned(a, [(r_ * .92, 0), (r_, .02), (r_, h), (r_ + .012, h + .006), (r_ - .01, h + .004), (r_ - .012, h * .5)], x, y, z, col, "iron", 18)
    for s in SIDES:
        a.B(x + s * (r_ + .02) - .02, x + s * (r_ + .02) + .02, y - .05, y + .05, z + h * .72, z + h * .80, "#3A3C3E", "iron", b=.006)
    if lid:
        turned(a, [(r_ + .012, h + .004), (r_ * .6, h + .035), (.02, h + .045), (.022, h + .07), (.002, h + .075)], x, y, z, col, "iron", 18)
    elif soup:
        turned(a, [(r_ - .012, h * .84), (.002, h * .85)], x, y, z, soup, "glaze", 18, 0)


def ladle(a, p, q, col="#B4B9B6"):
    tube(a, [p, q], .007, col, "iron", 5)
    a.put(K.lathe([(.002, -.03), (.03, -.022), (.042, 0), (.036, .001), (.002, -.02)], 10).move(*p), "iron", col, 0, smooth=True)


def bucket(a, x, y, z=0.0, col="#4E86A6", water=True, r_=.15, h=.27):
    turned(a, [(r_ * .78, 0), (r_ * .80, .01), (r_, h), (r_ + .01, h + .004), (r_ - .008, h), (r_ * .76, .02)], x, y, z, col, "glaze", 14)
    if water:
        turned(a, [(r_ * .93, h * .76), (.002, h * .76)], x, y, z, "#8FB9C6", "glaze", 14, 0)
    g = np.linspace(.15, pi - .15, 8)
    tube(a, np.stack([x + (r_ + .006) * np.cos(g), 0 * g + y - .02, z + h - .02 - .10 * np.sin(g)], 1), .005, "#B4B9B6", "iron", 4, False)


def crate(a, x, y, z=0.0, yaw=0.0, col="#D9A33E", w=.44, d=.34, h=.28, fill=None):
    """塑料周转箱：格栅侧壁，里面放瓶子。"""
    with a.at((x, y, z), yaw=yaw):
        for s in SIDES:
            for i in range(3):
                v = .02 + i * h * .36
                a.b(-w / 2, w / 2, s * d / 2 - .012, s * d / 2 + .012, v, v + h * .20, col, "glaze", skip="", j=.02)
                a.b(s * w / 2 - .012, s * w / 2 + .012, -d / 2, d / 2, v, v + h * .20, col, "glaze", skip="", j=.02)
            for t in SIDES:
                a.b(s * w / 2 - .02, s * w / 2 + .02, t * d / 2 - .02, t * d / 2 + .02, 0, h, col, "glaze", skip="b", j=.02)
        a.b(-w / 2, w / 2, -d / 2, d / 2, .01, .03, col, "glaze", skip="b")
        if fill:
            for i in range(4):
                for j in range(3):
                    bottle(a, -w / 2 + .07 + i * (w - .14) / 3, -d / 2 + .07 + j * (d - .14) / 2, .03, .036, .27, fill, "#C9CCC8")


def carton(a, x, y, z=0.0, yaw=0.0, w=.42, d=.32, h=.26, text=None, open_=False, col="#B98F5E"):
    """纸箱：胶带、折缝、箱面一行字。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-w / 2, w / 2, -d / 2, d / 2, 0, h, col, "paper", b=.006)
        a.b(-.028, .028, -d / 2 - .002, d / 2 + .002, h * .72, h + .002, "#D9C49A", "paper", skip="b", j=0)
        a.b(-w / 2, w / 2, -.003, .003, h, h + .003, "#8A6A42", "paper", skip="b", j=0)
        if text:
            txt(a, text, (0, h * .42), min(.075, w / len(text) * .8), "#6B3A2A", -d / 2 - .004)
        if open_:
            for s in SIDES:
                a.put(K.Piece([(-w / 2, s * d / 2, h), (w / 2, s * d / 2, h), (w / 2, s * d / 2 + s * .13, h + .05), (-w / 2, s * d / 2 + s * .13, h + .05)], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "paper", col, .03)


def sack(a, x, y, z=0.0, yaw=0.0, col="#D9C8A4", text=None, w=.36, d=.22, h=.46):
    """扎口的麻袋、米袋。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        a.put(K.stone(r, w, d, h, n=2, corner=.34, rough=.02, cuts=0, wear=0, skew=.04).move(0, 0, h / 2), "cloth", col, .03, smooth=True)
        turned(a, [(.05, 0), (.03, .03), (.06, .08), (.02, .09)], 0, 0, h - .02, col, "cloth", 8)
        if text:
            txt(a, text, (0, h * .52), .085, "#A62C25", -d / 2 - .012, vert=True)


def strings(a, P, n, sag=.12, col="#FFE9BE", r_=.024, cord="#2E2C2A", tint=None):
    """灯串：一根电线、一颗颗小灯泡。P 两头。"""
    p, q = A3(*P[0]), A3(*P[1])
    t = np.linspace(0, 1, 9)
    L = p * (1 - t[:, None]) + q * t[:, None] - np.outer(4 * t * (1 - t) * sag, UP)
    a.put(K.tube(L, .005, 3, caps=False), "iron", cord, 0, smooth=True)
    for i in range(n):
        k = (i + .5) / n
        c = p * (1 - k) + q * k - UP * (4 * k * (1 - k) * sag + .02)
        turned(a, [(.010, .0), (.010, -.018)], *c, "#3A3C3E", "iron", 5, 0)
        a.put(K.lathe([(.008, 0), (r_, -.026), (.002, -.056)][::-1], 6).move(c[0], c[1], c[2] - .016), "lamp", (tint or [col])[i % len(tint or [col])], 0, smooth=True)


def lantern(a, x, y, z, s=1.0, col="#C8402F", ink="#F6EFDC", text=None):
    """小纸灯笼：竹骨一圈圈。z 是挂点。"""
    pr = [(.055, -.04), (.115, -.075), (.140, -.16), (.140, -.24), (.115, -.325), (.055, -.36)]
    a.put(K.lathe([(q * s, v * s) for q, v in pr][::-1], 12).move(x, y, z), "lamp", col, 0, smooth=True)
    for v in (-.03, -.37):
        turned(a, [(.002, v * s - .008), (.060 * s, v * s - .010), (.060 * s, v * s + .010), (.002, v * s + .008)], x, y, z, "#262424", "glaze", 10, 0)
    tube(a, [(x, y, z), (x, y, z - .03 * s)], .004, "#2E2C2A", n=4)
    if text:
        with a.at((x, y, z - .2 * s)):
            txt(a, text, (0, 0), .11 * s / max(1, len(text) * .55), ink, -.143 * s, vert=True)


def rope(a, p, q, r_=.007, col="#D9CDB0", sag=0.0, mat="straw"):
    t = np.linspace(0, 1, 2 if sag == 0 else 7)
    L = A3(*p) * (1 - t[:, None]) + A3(*q) * t[:, None] - np.outer(4 * t * (1 - t) * sag, UP)
    a.put(K.tube(L, r_, 5, caps=False), mat, col, .02, smooth=True)


def extinguisher(a, x, y, z=0.0, yaw=0.0):
    with a.at((x, y, z), yaw=yaw):
        turned(a, [(.06, 0), (.068, .01), (.068, .36), (.045, .42), (.02, .44)], 0, 0, .02, "#C2352B", "glaze", 12)
        a.b(-.05, .05, -.070, -.062, .16, .30, "#F1EDE2", "glaze", skip="k", j=0)
        a.b(-.015, .06, -.02, .02, .46, .50, "#2A2B2D", "iron")
        tube(a, [(-.02, 0, .47), (-.09, -.01, .42), (-.09, -.01, .12)], .010, "#2A2B2D", "glaze", 5)


# ---------------------------------------------------------------------------- 室内陈设
def plant(a, x, y, z=0.0, h=1.1, r_=.16, col="#E9E2D0", pal=("#3F7238", "#578A3C", "#6FA04A", "#2F5F34"), n=22):
    """绿植：白盆、几根茎、一片片宽叶。"""
    r = a.rng
    turned(a, [(r_ * .72, 0), (r_ * .78, .02), (r_, r_ * 1.7), (r_ * 1.06, r_ * 1.75), (r_ * .92, r_ * 1.75), (r_ * .9, r_ * 1.5)], x, y, z, col, "glaze", 14)
    turned(a, [(r_ * .9, r_ * 1.55), (.002, r_ * 1.58)], x, y, z, "#5A4632", "step", 14, 0)
    base = A3(x, y, z + r_ * 1.5)
    P, D, L, C = [], [], [], []
    for i in range(n):
        t, k = i * 2.4 + r.uniform(-.3, .3), (i + .5) / n
        e = A3(cos(t), sin(t), 0)
        top = base + UP * (h - r_ * 1.5) * (.30 + .62 * k) + e * r_ * (1.4 - .9 * k) * 1.1
        tube(a, [base + e * .02, base * .4 + top * .6 + UP * .05, top], .006, "#5E7D3C", "glaze", 3, False)
        P.append(top - e * .02), D.append(e + UP * r.uniform(-.25, .55)), L.append(r.uniform(.17, .27)), C.append(K.srgb(pal[int(r.integers(len(pal)))]) * r.normal(1, .07))
    with indoor():
        BA.leaves(a, np.array(P), np.array(D), np.array(L), np.array(L) * .46, np.array(C), nrm=np.array(D) * .4 + UP, sway=.006, fold=.22)


def belts(a, coll, P, z=0.0, h=.92, col="#B3271F", block=True):
    """隔离带：立柱、圆底盘、红带子。"""
    for x, y in P:
        turned(a, [(.17, 0), (.165, .018), (.05, .03), (.026, .05), (.026, h - .06), (.036, h - .05), (.036, h), (.002, h + .008)], x, y, z, "#B4B9B6", "iron", 14)
    for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        with a.at((x0, y0, z), yaw=math.atan2(y1 - y0, x1 - x0)):
            t = np.linspace(.035, L - .035, 7)
            s = .035 * np.sin((t - t[0]) / (t[-1] - t[0]) * pi)
            for d in (-.003, .003):
                V = [(u, d, h - .025 - k) for u, k in zip(t, s)] + [(u, d, h - .075 - k) for u, k in zip(t, s)]
                F = [(7 + i, 8 + i, i + 1, i) if d < 0 else (i, i + 1, 8 + i, 7 + i) for i in range(6)]
                a.put(K.Piece(V, F).box_uv(), "cloth", col, 0, occ=.1)
            if block:
                W.solid(a, coll, "belt", (L / 2, 0, h / 2), (L, .10, h + .15))


def rack(a, x, z0, w, h, y=0.0, cols=5, rows=3):
    """挂墙的观光册架：一格格斜插着小册子。局部 −Y 朝外。"""
    r = a.rng
    a.b(x - w / 2, x + w / 2, y - .02, y, z0, z0 + h, "#C2A077", "wood", skip="k")
    C = ["#C23A2B", "#2F6E9E", "#5C7F55", "#E3A94C", "#7A5A8E", "#E9E2D0", "#D9706A", "#4E8A8E"]
    for j in range(rows):
        z = z0 + h * j / rows + .02
        a.b(x - w / 2, x + w / 2, y - .10, y - .085, z, z + h / rows * .42, "#A9835C", "wood", skip="")
        a.b(x - w / 2, x + w / 2, y - .10, y, z - .012, z, "#A9835C", "wood", skip="")
        for i in range(cols):
            u = x - w / 2 + w * (i + .5) / cols
            b = w / cols * .40
            c = C[(i * 3 + j * 2) % 8]
            for k in range(3):
                o = -.030 - .016 * k
                V = [(u - b, y + o - .02, z), (u + b, y + o - .02, z), (u + b, y + o + .012, z + h / rows * .82 - .012 * k), (u - b, y + o + .012, z + h / rows * .82 - .012 * k)]
                a.put(K.Piece(V, [(0, 1, 2, 3)]).box_uv(), "paper", c, .05, occ=.2)
            zz = z + h / rows * .70
            a.put(K.Piece([(u - b * .8, y - .066, zz - .04), (u + b * .8, y - .066, zz - .04), (u + b * .8, y - .058, zz + .01), (u - b * .8, y - .058, zz + .01)], [(0, 1, 2, 3)]).box_uv(), "tone", "#F6F1E4", 0, occ=0)
    for i in range(cols + 1):
        u = x - w / 2 + w * i / cols
        a.b(u - .006, u + .006, y - .10, y, z0, z0 + h * .98, "#A9835C", "wood", skip="k")


GOODS = ["#C23A2B", "#E3A94C", "#4F6E86", "#93A45A", "#EFE3CB", "#8A5A5E", "#D9702E", "#5B7C8E", "#F1C6C0", "#6E8E5A"]


def souvenirs(a, x0, x1, y, z, h=.30, seed=0, dense=1.0):
    """架上一排纪念品：礼盒、点心袋、木娃娃、钥匙扣、毛绒兔。y 是架板中线。"""
    r = np.random.default_rng(900 + seed)
    x, k = x0 + .03, 0
    while x < x1 - .08:
        c, kind = GOODS[int(r.integers(10))], int(r.integers(5))
        if kind == 0:                                                            # 礼盒一摞
            w = r.uniform(.16, .26)
            m = int(r.integers(1, 4))
            for i in range(m):
                v = GOODS[int(r.integers(10))] if i else c
                a.b(x, min(x + w, x1), y - .08, y + .07, z + .062 * i, z + .062 * i + .058, v, "paper", skip="b", j=.03)
                a.b(x + w * .36, min(x + w * .64, x1), y - .083, y + .07, z + .062 * i, z + .062 * i + .060, "#F6F1E4", "paper", skip="bk", j=0)
        elif kind == 1:                                                          # 立着的点心袋
            w = r.uniform(.10, .15)
            for i in range(3):
                a.B(x, x + w, y - .07 + .05 * i, y - .04 + .05 * i, z, z + min(h * .8, r.uniform(.17, .24)), c, "paper", b=.008)
            t = np.arange(10) * TAU / 10
            a.put(K.Piece([(x + w / 2 + w * .28 * cos(q), y - .075, z + .10 + w * .28 * sin(q)) for q in t], [tuple(range(10))]).box_uv(), "tone", "#F6F1E4", 0, occ=0)
        elif kind == 2:                                                          # 木娃娃
            w = .075
            turned(a, [(.030, 0), (.035, .05), (.022, .075)], x + w / 2, y, z, c, "glaze", 8)
            a.put(ball(.030, 8, 5).move(x + w / 2, y, z + .10), "glaze", "#EFD9B8", .02, smooth=True)
            turned(a, [(.031, .108), (.020, .13), (.002, .136)], x + w / 2, y, z, "#3A2E2A", "glaze", 8, 0)
        elif kind == 3:                                                          # 毛绒小兔
            w = .13
            a.put(ball(.052, 9, 6).move(x + w / 2, y, z + .05), "cloth", "#F6F1E4", .02, smooth=True)
            a.put(ball(.040, 9, 6).move(x + w / 2, y - .01, z + .125), "cloth", "#F6F1E4", .02, smooth=True)
            for s in SIDES:
                a.put(ball(.013, 6, 5, 3.0).move(x + w / 2 + s * .018, y, z + .185), "cloth", "#F6F1E4", .02, smooth=True)
                a.put(ball(.006, 5, 3).move(x + w / 2 + s * .014, y - .047, z + .13), "glaze", "#2A2220", 0)
        else:                                                                    # 罐子
            w = .095
            turned(a, [(.038, 0), (.042, .01), (.042, .09), (.034, .105)], x + w / 2, y, z, c, "glaze", 10)
            turned(a, [(.036, .102), (.036, .122), (.002, .126)], x + w / 2, y, z, "#D9B45E", "iron", 10, 0)
        x += w + r.uniform(.012, .05) / dense
        k += 1


def shelf(a, x0, x1, y0, y1, z0, h, rows=4, seed=0, back=True, col="#C2A077", goods=True, lit=False):
    """木货架，局部 −Y 朝外：立板、层板、每层一排货、层板边的价签条。"""
    for x in (x0, x1 - .03):
        a.b(x, x + .03, y0, y1, z0, z0 + h, col, "wood")
    if back:
        a.b(x0, x1, y1 - .015, y1, z0, z0 + h, "#A9835C", "wood", skip="k")
    for j in range(rows + 1):
        z = z0 + (h - .03) * j / rows
        a.b(x0 + .03, x1 - .03, y0, y1 - .015, z, z + .025, col, "wood")
        if j < rows:
            a.b(x0 + .03, x1 - .03, y0 - .004, y0, z - .012, z + .028, "#F1EDE2", "glaze", skip="k", j=0)
            for i in range(int((x1 - x0) / .28)):
                u = x0 + .14 + .28 * i
                a.b(u - .05, u + .05, y0 - .007, y0 - .004, z - .008, z + .022, ["#C23A2B", "#2F4E7A"][i % 2], "tone", skip="k", j=0)
            if goods:
                souvenirs(a, x0 + .05, x1 - .05, (y0 + y1) / 2 - .02, z + .025, (h - .03) / rows - .03, seed * 10 + j)
        if lit and j:
            a.b(x0 + .06, x1 - .06, y0 + .02, y0 + .05, z - .012, z - .002, "#FFF3D2", "lamp", skip="t", j=0)


def blind(a, x0, x1, z0, z1, y=0.0, drop=.45, col="#EFE6CF"):
    """卷帘：拉下来一截，底边有压条。y 是帘子所在的平面。"""
    zb = z1 - (z1 - z0) * drop
    p = K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, y + .004 * np.sin(u * 40), z1 - (z1 - zb) * v], 1), 6, 3, x1 - x0, z1 - zb, flip=True)
    a.put(p, SHADE, col, 0, smooth=True, k=np.repeat([.92, 1, 1, .97], 7), occ=.2)
    a.b(x0, x1, y - .012, y + .014, zb - .022, zb, "#A9835C", "wood", j=0)
    a.put(K.tube([(x0, y, z1 - .02), (x1, y, z1 - .02)], .022, 7), "cloth", col, 0, smooth=True)


def curtain(a, x0, x1, z0, z1, y=0.0, col="#C8806A", open_=.62, tie=True):
    """两边束起来的窗帘，波浪褶。open_ 中间空出几成。"""
    w = (x1 - x0) * (1 - open_) / 2
    for s in SIDES:
        e, d = (x0, 1) if s < 0 else (x1, -1)
        def fn(u, v):
            k = 1 - (.45 * np.exp(-((v - .62) / .16) ** 2) if tie else 0)
            return np.stack([e + d * w * u * k, y + .022 * np.sin(u * 19), z1 + (z0 - z1) * v], 1)
        p = K.sheet(fn, 10, 7, w, z1 - z0, flip=s < 0)
        a.put(p, SHADE, col, 0, smooth=True, k=.86 + .14 * np.sin(np.tile(np.linspace(0, 1, 11) * 19, 8)), occ=.2)
        if tie:
            zz = z1 + (z0 - z1) * .62
            a.b(min(e, e + d * w * .58), max(e, e + d * w * .58), y - .03, y + .03, zz - .014, zz + .014, "#E9D9B4", "cloth", j=0)
    a.put(K.tube([(x0 - .04, y, z1 + .02), (x1 + .04, y, z1 + .02)], .012, 6), "wood", "#8A6A4C", 0, smooth=True)


def person(a, x, y, z=0.0, yaw=0.0, col="#4F6E86", hair="#3A2A24", h=1.58, apron=None):
    """柜台后面、窗子里头的人：剪影级的半身，远看够用。"""
    with a.at((x, y, z), yaw=yaw):
        k = h / 1.58
        turned(a, [(.13 * k, 0), (.15 * k, .5 * k), (.13 * k, .92 * k), (.17 * k, 1.12 * k), (.16 * k, 1.24 * k), (.06 * k, 1.30 * k)], 0, 0, 0, col, "cloth", 12)
        turned(a, [(.045 * k, 1.27 * k), (.045 * k, 1.36 * k)], 0, 0, 0, "#EBC9A8", "glaze", 8, 0)
        a.put(ball(.098 * k, 12, 8, 1.12).move(0, -.005, 1.45 * k), "glaze", "#EBC9A8", 0, smooth=True)
        a.put(ball(.106 * k, 12, 8, 1.08).move(0, .022, 1.475 * k), "glaze", hair, 0, smooth=True)
        for s in SIDES:
            tube(a, [(s * .16 * k, 0, 1.18 * k), (s * .20 * k, -.05, .95 * k), (s * .09 * k, -.22, .92 * k)], .042 * k, col, "cloth", 7)
            a.put(ball(.012 * k, 6, 4).move(s * .034 * k, -.098 * k, 1.455 * k), "glaze", "#2A2220", 0)
        if apron:
            a.put(K.Piece([(-.11 * k, -.158 * k, .55 * k), (.11 * k, -.158 * k, .55 * k), (.095 * k, -.165 * k, 1.14 * k), (-.095 * k, -.165 * k, 1.14 * k)], [(0, 1, 2, 3)]).box_uv(), "cloth", apron, 0)


def clock(a, x, z, R_=.24, y=0.0, h=10, m=9):
    """圆挂钟：刻度、指针。"""
    t = np.arange(28) * TAU / 28
    d = lambda q, col, o, mat="glaze": a.put(K.Piece([(x + q * cos(k), y - o, z + q * sin(k)) for k in t], [tuple(range(28))]).box_uv(), mat, col, 0, occ=0)
    a.put(K.lathe([(R_ * .98, 0), (R_ * 1.06, .01), (R_ * 1.06, .045), (R_ * .94, .05)], 28).turn(pi / 2, 0, 0).move(x, y, z), "glaze", "#2E2E30", 0, smooth=True)
    d(R_ * .97, "#F8F5EC", .030)
    for k in range(12):
        q = k * TAU / 12
        u, v, L = sin(q), cos(q), .055 if k % 3 == 0 else .028
        c, e = A3(x + u * R_ * .84, y - .034, z + v * R_ * .84), A3(v, 0, -u) * (.006 if k % 3 else .010)
        o = A3(u, 0, v) * L * R_ / .24
        a.put(K.Piece([c - e, c + e, c + e - o, c - e - o], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "tone", "#2E2E30", 0, occ=0)
    for q, L, w in (((h % 12 + m / 60) * TAU / 12, .50, .011), (m * TAU / 60, .78, .007)):
        o, e = A3(sin(q), 0, cos(q)) * R_ * L, A3(cos(q), 0, -sin(q)) * w
        c = A3(x, y - .038, z)
        a.put(K.Piece([c - e, c + e, c + e + o, c - e + o], [(0, 1, 2, 3), (3, 2, 1, 0)]).box_uv(), "tone", "#2E2E30", 0, occ=0)


def cushion(a, x, y, z, w=.42, d=.38, col="#B5543C", yaw=0.0):
    """坐垫：四角收紧，中间一颗扣。"""
    with a.at((x, y, z), yaw=yaw):
        a.put(K.stone(a.rng, w, d, .065, n=2, corner=.34, rough=.006, cuts=0, wear=0, skew=.01).move(0, 0, .03), "cloth", col, .02, smooth=True)
        turned(a, [(.012, 0), (.002, .006)], 0, 0, .060, "#F1EDE2", "cloth", 6, 0)


def windowbox(a, x, z, w, y=0.0, cols=("#E9596A", "#F6D65C", "#F1EDE2", "#D98AB0")):
    """窗台花槽：木槽、垂下来的叶子、花。局部 −Y 朝外。"""
    r = a.rng
    a.B(x - w / 2, x + w / 2, y - .20, y - .02, z - .17, z, "#8E6C4A", "wood", b=.01)
    for s in SIDES:
        a.b(x + s * w * .36 - .012, x + s * w * .36 + .012, y - .16, y, z - .23, z - .17, "#35383A", "iron")
    n = int(w * 46)
    P = np.column_stack([x + r.uniform(-w / 2 + .03, w / 2 - .03, n), y - .11 + r.uniform(-.07, .06, n), np.full(n, z - .02)])
    D = np.column_stack([r.normal(0, .5, n), r.normal(-.45, .5, n), r.uniform(-.1, 1.0, n)])
    BA.leaves(a, P, D, r.uniform(.07, .15, n), .035, BA.shades_of(r, ("#4F7F3C", "#6B9A45", "#3F6E3E"), n), nrm=D * .3 + UP, sway=.008, fold=.2)
    m = int(w * 17)
    for i in range(m):
        p = A3(x + r.uniform(-w / 2 + .05, w / 2 - .05), y - .12 + r.uniform(-.08, .05), z + r.uniform(.04, .13))
        t = np.arange(5) * TAU / 5
        e = np.column_stack([np.cos(t), np.full(5, -.5), np.sin(t)])
        BA.leaves(a, np.tile(p, (5, 1)), e, .042, .034, np.tile(K.srgb(cols[int(r.integers(len(cols)))]), (5, 1)), nrm=np.tile([0, -.6, .8], (5, 1)), sway=.008, fold=.1)


def downpipe(a, x, z0, z1, y=0.0, col="#D9D2C2", out=.62):
    """雨落管：檐沟下来一个弯，贴墙到底，几道管卡。"""
    tube(a, [(x, y - out, z1 + .10), (x, y - out * .6, z1 - .02), (x, y - .055, z1 - .26), (x, y - .055, z0 + .12), (x, y - .17, z0 + .03)], .038, col, "glaze", 8)
    z = z0 + .5
    while z < z1 - .5:
        a.b(x - .055, x + .055, y - .10, y, z - .012, z + .012, "#8F9694", "iron")
        z += 1.15


def bunting(a, p, q, n=11, sag=.35, cols=("#C23A2B", "#F6F0DF", "#2F6E9E", "#E3A94C"), size=.17):
    """三角小旗串。"""
    p, q = A3(*p), A3(*q)
    t = np.linspace(0, 1, 13)
    a.put(K.tube(p * (1 - t[:, None]) + q * t[:, None] - np.outer(4 * t * (1 - t) * sag, UP), .005, 3, caps=False), "straw", "#E9E2D0", 0)
    d = K.unit((q - p) * [1, 1, 0])
    for i in range(n):
        k = (i + .5) / n
        c = p * (1 - k) + q * k - UP * 4 * k * (1 - k) * sag
        V = [c - d * size * .5, c + d * size * .5, c - UP * size * 1.35 + A3(-d[1], d[0], 0) * .02 * (-1) ** i]
        a.put(K.Piece(V, [(0, 2, 1), (0, 1, 2)]).box_uv(), "cloth", cols[i % len(cols)], .02, sway=np.array([.004, .004, .03]), occ=.1)


def crack(a, P, w=.006, col="#8E8778", y=-.006):
    """墙上一道细裂。P 局部 (u, v) 折线，朝 −Y。"""
    P = np.asarray(P, float)
    for p, q in zip(P[:-1], P[1:]):
        d = K.unit(q - p)
        e = np.array([-d[1], d[0]]) * w / 2
        V = [(*(p - e), 0), (*(q - e), 0), (*(q + e), 0), (*(p + e), 0)]
        a.put(K.Piece([(u, y, v) for u, v, _ in V], [(0, 1, 2, 3)]).box_uv(), "tone", col, .05, occ=0)


def nobori(a, x, y, z, yaw, text, col, ink="#FBF3E0", h=2.35, w=.46, seed=0):
    """插着的幡旗：注水底座、杆、横担、一幅字。正反两面都有字。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.20, .20, -.16, .16, -.02, .12, "#E9E2D0", "glaze", b=.03)
        tube(a, [(0, 0, .10), (0, 0, h + .12)], .013, "#D9D6CC")
        tube(a, [(-.02, 0, h), (w + .03, 0, h)], .009, "#D9D6CC", n=5)
        H = h - .62
        p = K.sheet(lambda u, v: np.stack([.02 + w * u, .018 * np.sin(u * 5 + v * 4 + seed) * u, h - .01 - H * v], 1), 3, 7, w, H, flip=True)
        a.put(p, "cloth", col, .02, smooth=True, occ=.2)
        for k in range(5):
            a.b(.0, .035, -.008, .008, h - .06 - H * k / 4.3, h - .03 - H * k / 4.3, "#F1EDE2", "cloth", j=0)
        q = min(w * .62, (H - .22) / (len(text) * 1.10))
        for s in SIDES:
            with a.at((.02 + w / 2, 0, 0), yaw=0 if s < 0 else pi):
                txt(a, text, (0, h - .10 - H / 2 + .03), q, ink, -.028, vert=True)


def scale(a, x, y, z, yaw=0.0):
    """台秤：底座、秤盘、表盘。"""
    with a.at((x, y, z), yaw=yaw):
        a.B(-.13, .13, -.11, .11, 0, .13, "#5C8A8E", "glaze", b=.02)
        turned(a, [(.02, .13), (.02, .16), (.15, .165), (.155, .19), (.145, .185), (.002, .172)], 0, 0, 0, "#C9CCC8", "iron", 16)
        t = np.arange(16) * TAU / 16
        a.put(K.Piece([(.052 * cos(q), -.113, .068 + .052 * sin(q)) for q in t], [tuple(range(16))]).box_uv(), "glaze", "#F6F1E4", 0, occ=0)
        a.put(K.Piece([(-.004, -.116, .064), (.004, -.116, .064), (.028, -.116, .104)], [(0, 1, 2)]).box_uv(), "tone", "#C23A2B", 0, occ=0)


def logs(a, x, y, z, yaw=0.0, w=.8, rows=4, L=.38):
    """劈好的柴，码成一垛。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        for j in range(rows):
            n = int(w / .105) - j % 2
            for i in range(n):
                u = -w / 2 + .055 + .105 * i + .052 * (j % 2)
                t, q = r.uniform(0, TAU), .050 * r.uniform(.85, 1.1)
                a.put(K.lathe([(q, -L / 2), (q, L / 2)], 5, r, .10).turn(pi / 2, 0, 0).turn(0, 0, 0).move(u, r.uniform(-.02, .02), .05 + .092 * j), "bark", ["#8A6E52", "#7A6149", "#96785A"][int(r.integers(3))], .06)
                k = np.arange(5) * TAU / 5
                a.put(K.Piece([(u + q * .96 * cos(e), -L / 2 - .012, .05 + .092 * j + q * .96 * sin(e)) for e in k], [tuple(range(5))]).box_uv(), "wood", "#D9BE94", .06, occ=.2)


def papers(a, x, y, z, n=9, w=.28, d=.36, col="#E3DCC8"):
    """一摞旧报纸、油纸。"""
    r = a.rng
    for i in range(n):
        with a.at((x + r.normal(0, .004), y + r.normal(0, .004), z + .009 * i), yaw=r.normal(0, .05)):
            a.b(-w / 2, w / 2, -d / 2, d / 2, 0, .008, [col, "#D6CDB6", "#ECE6D4"][i % 3], "paper", skip="b", j=.02)


def tenugui(a, x0, x1, y, ztop, drop, col, pat, seed=0):
    """挂着的手巾：两面，印着几道纹样。x0→x1 沿局部 X。"""
    p = K.sheet(lambda u, v: np.stack([x0 + (x1 - x0) * u, y + .010 * np.sin(u * 9 + seed) * v, ztop - drop * v], 1), 5, 5, x1 - x0, drop, flip=True)
    a.put(p, "cloth", col, .01, smooth=True, sway=.010 * np.clip((ztop - p.V[:, 2]) / drop, 0, 1), occ=.2)
    r = np.random.default_rng(seed)
    for s, o in ((-1, -.016), (1, .019)):
        for i in range(7):
            t = np.arange(6) * TAU / 6 + (.5 if seed % 2 else 0)
            q, u, v = .028 + .012 * (i % 3), x0 + (x1 - x0) * (.18 + .64 * ((i * .618) % 1)), ztop - drop * (.12 + .125 * i)
            P = [(u + q * cos(e), y + o, v + q * sin(e)) for e in t]
            a.put(K.Piece(P, [tuple(range(6)) if s < 0 else tuple(range(5, -1, -1))]).box_uv(), "tone", pat, 0, sway=np.full(6, .010 * (.12 + .125 * i)), occ=0)


def sunshade(a, x, y, z, R_=1.35, h=2.45, cols=("#C8402F", "#F1EADA")):
    """露台上的大遮阳伞：八幅布红白相间，伞骨、垂边、混凝土座。"""
    n = 8
    turned(a, [(.30, 0), (.30, .05), (.26, .09), (.05, .11), (.05, .22), (.035, .24)], x, y, z, "#A8A296", "step", 14)
    tube(a, [(x, y, z + .1), (x, y, z + h + .10)], .024, "#E3DDCF", "iron", 8)
    t = np.arange(n + 1) * TAU / n + TAU / 16
    for j in range(n):
        V = []
        for q, v in ((.05, h + .04), (.55, h - .10), (1.0, h - .24), (1.0, h - .40)):
            for k in (0, .5, 1):
                e = t[j] * (1 - k) + t[j + 1] * k
                g = R_ * q * (1 if k != .5 else .955)                              # 两骨之间的布往里绷
                V.append((x + g * cos(e), y + g * sin(e), z + v - (.03 if k == .5 and q > .1 else 0) - (.05 if k == .5 and v < h - .3 else 0)))
        F = [(3 * r_ + k, 3 * r_ + 3 + k, 3 * r_ + 4 + k, 3 * r_ + 1 + k) for r_ in range(3) for k in range(2)]
        a.put(K.Piece(V, F).box_uv(a.rng), "cloth", cols[j % 2], .02, smooth=False, sway=np.repeat([0, 0, .004, .014], 3), occ=.2)
        tube(a, [(x, y, z + h + .01), (x + R_ * .98 * cos(t[j]), y + R_ * .98 * sin(t[j]), z + h - .265)], .008, "#8F9694", n=4, caps=False)
        tube(a, [(x, y, z + h - .55), (x + R_ * .5 * cos(t[j]), y + R_ * .5 * sin(t[j]), z + h - .125)], .006, "#8F9694", n=4, caps=False)
    turned(a, [(.05, -.42), (.05, -.50), (.03, -.52)], x, y, z + h, "#8F9694", "iron", 8)
    turned(a, [(.035, .08), (.045, .11), (.002, .15)], x, y, z + h, "#D9B45E", "iron", 8)


def fridge(a, x, y, z=0.0, yaw=0.0, w=.75, h=1.85, col="#C2352B"):
    """立着的饮料冷柜：亮着灯，一层层瓶子，玻璃门只做框和反光。"""
    C = ["#C23A2B", "#2F6E9E", "#E3A94C", "#4F8A5A", "#F1EDE2", "#7A4632", "#D9702E", "#5B7C8E"]
    with a.at((x, y, z), yaw=yaw):
        a.b(-w / 2, w / 2, -.28, .32, 0, .16, "#3A3C3E", "iron", skip="b")
        a.b(-w / 2, w / 2, -.30, .32, h - .22, h, col, "glaze", skip="b")
        txt(a, "ひえてます", (0, h - .11), .085, "#F6F0DF", -.304)
        for s in SIDES:
            a.b(s * w / 2 - .025, s * w / 2 + .025, -.30, .32, .16, h - .22, "#E7E2D4", "glaze", skip="tb")
        a.b(-w / 2 + .02, w / 2 - .02, .28, .32, .16, h - .22, "#EDF4F4", "lamp", skip="tbk", j=0)
        for j in range(4):
            zz = .18 + (h - .42) * j / 4
            a.b(-w / 2 + .025, w / 2 - .025, -.22, .28, zz, zz + .015, "#C9CCC8", "iron")
            for i in range(6):
                for k in range(2):
                    bottle(a, -w / 2 + .09 + i * (w - .18) / 5, -.16 + .16 * k, zz + .015, .038, .25 if j % 2 else .20, C[(i * 3 + j * 5 + k) % 8], "#F1EDE2")
        for u in (-w / 2 + .04, w / 2 - .04):
            a.b(u - .018, u + .018, -.325, -.30, .18, h - .24, "#5C6162", "iron")
        for zz in (.18, h - .26):
            a.b(-w / 2 + .04, w / 2 - .04, -.325, -.30, zz, zz + .03, "#5C6162", "iron")
        tube(a, [(w / 2 - .09, -.36, .85), (w / 2 - .09, -.36, 1.25)], .010, "#C9CCC8", n=5)


def icebox(a, x, y, z=0.0, yaw=0.0, w=1.05, d=.62, h=.88):
    """卧式冰淇淋柜：白箱、斜玻璃盖、花花绿绿的冰棍。"""
    r = a.rng
    with a.at((x, y, z), yaw=yaw):
        a.B(-w / 2, w / 2, -d / 2, d / 2, .05, h - .10, "#F1F2EE", "glaze", b=.02)
        a.b(-w / 2 + .02, w / 2 - .02, -d / 2 - .004, -d / 2, .22, .52, "#7FB6D9", "glaze", skip="k", j=0)
        txt(a, "アイス", (0, .37), .20, "#F6F4EE", -d / 2 - .008)
        for s in SIDES:
            a.b(s * w / 2 - .03, s * w / 2 + .03, -d / 2, d / 2, h - .10, h, "#5B9CC8", "glaze", skip="b")
            a.b(-w / 2, w / 2, s * d / 2 - .03, s * d / 2 + .03, h - .10, h, "#5B9CC8", "glaze", skip="b")
        a.b(-w / 2 + .03, w / 2 - .03, -d / 2 + .03, d / 2 - .03, h - .16, h - .10, "#DCE9EE", "glaze", skip="b", j=0)
        C = ["#E9596A", "#F6D65C", "#7FB6D9", "#93B36A", "#C98B45", "#F1C6C0", "#8E7FC8"]
        for i in range(7):
            for j in range(4):
                with a.at((-w / 2 + .12 + i * (w - .24) / 6, -d / 2 + .11 + j * (d - .22) / 3, h - .10), yaw=r.normal(0, .12)):
                    a.b(-.055, .055, -.045, .045, 0, .03 + .012 * ((i + j) % 2), C[(i * 2 + j) % 7], "paper", skip="b", j=.03)


def routemap(a, x, z, w, h, y=0.0):
    """大幅线路图：山的剖面、索道、两台车、站名、说明。局部 −Y 朝外。"""
    q = lambda P, c, o: a.put(K.Piece([(x + u * w, y - o, z + v * h) for u, v in P], [tuple(range(len(P)))]).box_uv(), "tone", c, 0, occ=0)
    a.b(x - w / 2 - .05, x + w / 2 + .05, y - .035, y, z - h / 2 - .05, z + h / 2 + .05, "#6B5442", "wood", skip="k")
    q([(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)], "#CFE4EA", .038)
    q([(-.5, .33), (.5, .33), (.5, .5), (-.5, .5)], "#B3271F", .041)
    q([(-.12, -.12), (.02, .14), (.09, .23), (.15, .23), (.24, .12), (.40, -.12)], "#8FA9C4", .040)
    q([(.055, .185), (.09, .23), (.15, .23), (.19, .182), (.15, .165), (.12, .19), (.09, .160)], "#F8F6F0", .041)
    q([(-.5, -.5), (.5, -.5), (.5, .02), (.36, .05), (.24, .02), (.10, -.10), (-.06, -.20), (-.22, -.30), (-.5, -.33)], "#7FA85A", .042)
    q([(-.5, -.5), (-.30, -.5), (-.34, -.38), (-.5, -.36)], "#6FA8C4", .044)
    p0, p1 = (-.24, -.24), (.30, .10)
    for d, c, o in ((.013, "#2A2B2D", .046), (.005, "#F6F0DF", .048)):
        q([(p0[0], p0[1] - d), (p1[0], p1[1] - d), (p1[0], p1[1] + d), (p0[0], p0[1] + d)], c, o)
    for k in (.30, .70):
        u, v = p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
        q([(u - .035, v - .10), (u + .035, v - .10), (u + .035, v - .02), (u - .035, v - .02)], "#C2352B", .050)
        q([(u - .028, v - .058), (u + .028, v - .058), (u + .028, v - .028), (u - .028, v - .028)], "#EAF2F2", .052)
    e = np.arange(14) * TAU / 14
    for (u, v), t, dx in ((p0, "山麓駅", -.10), (p1, "山頂駅", .09)):
        a.put(K.Piece([(x + u * w + .032 * w * cos(k), y - .052, z + v * h + .032 * w * sin(k)) for k in e], [tuple(range(14))]).box_uv(), "tone", "#F6D65C", 0, occ=0)
        txt(a, t, (x + (u + dx) * w, z + (v + .075) * h), .048 * w, "#2E2622", y - .054)
    txt(a, "天上山ロープウェイ ご案内", (x, z + .415 * h), .062 * w, "#F6F0DF", y - .044)
    for k, t in enumerate(("全長 460m", "高低差 219m", "約 3分")):
        txt(a, t, (x + (.12 + .0 * k) * w, z + (-.27 - .085 * k) * h), .042 * w, "#F6F4EA", y - .046)
    txt(a, "富士山", (x + .12 * w, z + .275 * h), .038 * w, "#2F4E7A", y - .044)
