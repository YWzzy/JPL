"""《风过青湾》M7 行人：十八个有职业、有年纪的人，一副骨架、一个材质、一张图集，加一套动作。

    /Applications/Blender.app/Contents/MacOS/Blender -b -t 3 --factory-startup --python-exit-code 1 --python scripts/m7_folk.py -- people

写出 people.json/.bin（网格，m4_export 的格式）和 people-anim.json/.bin（动作）。M7_SHOOT=目录 时，把刚写出的文件读回来、
按动作蒙皮出检查图；M7_PIC 挑要出哪几张（front,back,face,hero,mid,body，或 动作[:人[:格数[:side|front]]]）。
M7_ONLY=名字,名字 只建这几个人（配合 M7_OUT=目录 写到别处，不动正式文件）；参数给 anim 只重写动作，给 shots 只出图。

骨架：基准身高 1.68 m，正面朝 -Y，脚底 z=0；骨头的局部轴全部与角色轴平行（和 m4_hero 一样）。真实身高写在物体属性 h，页面按 scale=h/1.68 缩放。
网格：每人一件，手里拿的东西另成一件（属性 of=谁的、bone=跟哪根骨头、clips=配哪些动作）。五官、扣子、衣纹是贴在面上一两毫米的小片。
图集：TEX_M7_Folk 2048 见方，十六格，每格一种料子（棉、针织、牛仔、呢、工装、冲锋衣、和服、絣、皮肤、头发、皮革、草编、帆布、格子、毛巾、杂），画法照 m4_hero 的多层笔触。
  每格里是一块 0.30 m 的四方连续花样，四周多画一圈；UV 以米为单位沿布纹展开，逐面按 0.30 m 取整挪回格子里，所以衣服上花样连续，又不会跨格。
染色：可换色的衣服主色做成近白，标记写在 aux 第四通道（255=可染）。m4_export 不写这一路，所以先借 sway 带出去，导出后在 people.bin 里挪过去、sway 清零。wear 照旧是棱边磨损。
动作：每帧每骨 3×4 行优先矩阵 = 骨骼世界矩阵 × 静止矩阵的逆；全部由脚的落点反推（腿和手臂两节 IK），所以支撑脚不滑。
人物都是虚构的。
"""
import importlib.util
import json
import math
import os
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
X = K.load("m4_export")
TAU, unit, pi = K.TAU, K.unit, math.pi
D = math.radians
A3 = lambda *a: np.array(a, float)


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def spl(xs, ys, x):
    """过点的三次曲线，端点外取端值。"""
    xs, ys, x = np.asarray(xs, float), np.asarray(ys, float), np.asarray(x, float)
    m = np.gradient(ys, xs, axis=0)
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, len(xs) - 2)
    h = xs[i + 1] - xs[i]
    t = np.clip((x - xs[i]) / h, 0, 1)
    if ys.ndim > 1:
        t, h = t[..., None], h[..., None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (3 * t ** 2 - 2 * t ** 3) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]


# ============================================================================ 骨架（基准 1.68 m）
AA = D(18)                                                       # 静止时手臂离竖直 18°
ARM, OUTV = A3(math.sin(AA), 0, -math.cos(AA)), A3(math.cos(AA), 0, math.sin(AA))
UP, FO, SH = 0.262, 0.232, A3(0.152, 0.008, 1.345)
LEGX = 0.086
BONES = [("root", None, (0, 0, 0)), ("hips", "root", (0, 0, 0.930)), ("spine", "hips", (0, 0.008, 1.045)), ("chest", "spine", (0, 0.012, 1.185)),
         ("neck", "chest", (0, 0.020, 1.385)), ("head", "neck", (0, 0.008, 1.455))]
for s_, k_ in ((1, "L"), (-1, "R")):
    m_ = A3(s_, 1, 1)
    BONES += [("clavicle." + k_, "chest", m_ * (0.022, 0.0, 1.352)), ("upperarm." + k_, "clavicle." + k_, m_ * SH), ("forearm." + k_, "upperarm." + k_, m_ * (SH + ARM * UP)),
              ("hand." + k_, "forearm." + k_, m_ * (SH + ARM * (UP + FO))), ("thigh." + k_, "hips", m_ * (LEGX, 0, 0.885)), ("shin." + k_, "thigh." + k_, m_ * (LEGX, -0.004, 0.475)),
              ("foot." + k_, "shin." + k_, m_ * (LEGX, 0.012, 0.085)), ("toe." + k_, "foot." + k_, m_ * (LEGX + 0.004, -0.125, 0.022))]
BONES = [(n, p, np.asarray(q, float)) for n, p, q in BONES]
IDX = {b[0]: i for i, b in enumerate(BONES)}
REST = np.array([b[2] for b in BONES])
PAR = [IDX[b[1]] if b[1] else -1 for b in BONES]
NB = len(BONES)
MIRB = [IDX[n[:-1] + {"L": "R", "R": "L"}[n[-1]]] if n.endswith((".L", ".R")) else i for i, (n, *_) in enumerate(BONES)]


def wt(n, **kw):
    """逐点权重；键里的双下划线代表点号。"""
    M = np.zeros((n, NB), np.float32)
    for k, v in kw.items():
        M[:, IDX[k.replace("__", ".")]] += np.broadcast_to(v, (n,))
    return M / np.maximum(M.sum(1, keepdims=True), 1e-6)


def w_torso(V, low=0.0):
    """上身：髋→脊→胸，肩头分给锁骨，领口分给脖子；low 是下摆跟大腿走的量。每处最多两根。"""
    z, x = V[:, 2], np.abs(V[:, 0])
    a, b = sm(0.98, 1.10, z), sm(1.12, 1.25, z)
    q, n = sm(0.070, 0.150, x) * sm(1.27, 1.34, z) * 0.85, sm(1.375, 1.43, z) * (x < 0.075) * 0.7
    L = V[:, 0] > 0
    t = low * sm(0.96, 0.80, z)
    return wt(len(V), hips=(1 - a) * (1 - t), thigh__L=(1 - a) * t * L, thigh__R=(1 - a) * t * ~L, spine=a * (1 - b), chest=a * b * (1 - q) * (1 - n), clavicle__L=a * b * q * L, clavicle__R=a * b * q * ~L, neck=a * b * n)


def w_skirt(V, m=0.6, top=(0.98, 0.80)):
    """裙子：腰跟髋，往下左右各跟一条大腿，膝以下再分一部分给小腿（坐下时裙摆才垂得下来）。"""
    z, x = V[:, 2], V[:, 0]
    k, l, s = sm(top[0], top[1], z), sm(-0.055, 0.055, x), m * sm(0.54, 0.36, z)
    return wt(len(V), hips=1 - k, thigh__L=k * l * (1 - s), shin__L=k * l * s, thigh__R=k * (1 - l) * (1 - s), shin__R=k * (1 - l) * s)


def w_leg(z, foot=True):
    h, k, f = sm(0.85, 0.95, z), sm(0.545, 0.405, z), sm(0.125, 0.075, z) * foot
    return wt(len(z), hips=h, thigh__L=(1 - h) * (1 - k), shin__L=(1 - h) * k * (1 - f), foot__L=(1 - h) * k * f)


def w_arm(t, hand=True):
    s, e, h = sm(-0.022, 0.055, t), sm(UP - 0.040, UP + 0.040, t), sm(UP + FO - 0.018, UP + FO + 0.012, t) * hand
    return wt(len(t), clavicle__L=1 - s, upperarm__L=s * (1 - e), forearm__L=s * e * (1 - h), hand__L=s * e * h)


# ============================================================================ 几何：放样、贴片、线条（做法与 m4_hero 相同）
def rings(P, closed=True, cap=(False, False)):
    """P (m, n, 3)：m 圈截面、每圈 n 点；圈从下往上、点逆时针时面朝外。UV 以米为单位。"""
    P = np.asarray(P, float)
    m, n, _ = P.shape
    V, nj = P.reshape(-1, 3), n if closed else n - 1
    seg = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2).mean(0)
    u, v = np.r_[0, np.cumsum(seg)], np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]
    F, uv = [], []
    for i in range(m - 1):
        for j in range(nj):
            j2 = (j + 1) % n
            F.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
            uv += [(u[j], v[i]), (u[j + 1], v[i]), (u[j + 1], v[i + 1]), (u[j], v[i + 1])]
    for e, i in ((cap[0], 0), (cap[1], m - 1)):
        if e:
            V = np.vstack([V, P[i].mean(0)])
            c = len(V) - 1
            for j in range(nj):
                j2 = (j + 1) % n
                F.append((c, i * n + j2, i * n + j) if i == 0 else (c, i * n + j, i * n + j2))
                uv += [(u[j], v[i])] * 3
    return K.Piece(V, F, None, np.asarray(uv))


def flip(p):
    i, out = 0, []
    for f in p.F:
        out.append(p.uv[i:i + len(f)][::-1])
        i += len(f)
    p.F, p.uv = [f[::-1] for f in p.F], np.concatenate(out)
    return p


def outward(p):
    """封口的件按体积判断里外，翻了就翻回来。"""
    V = p.V
    vol = sum(float(V[f[0]] @ np.cross(V[f[i]], V[f[i + 1]])) for f in p.F for i in range(1, len(f) - 1))
    return flip(p) if vol < 0 else p


def sweep(path, rad, n=8, up=(0, -1, 0), sec=None, cap=(True, True)):
    """沿折线放样。rad (m,) 或 (m,2)；sec 截面 (n,2)，缺省为圆。"""
    P = np.asarray(path, float)
    R = np.asarray(rad, float)
    R = np.broadcast_to(R, (len(P),)) if R.ndim < 2 else R
    R = np.stack([R, R], 1) if R.ndim == 1 else R
    t = unit(np.gradient(P, axis=0))
    a = (np.arange(n) + 0.5) * TAU / n
    q = np.stack([np.cos(a), np.sin(a)], 1) if sec is None else np.asarray(sec, float)
    out, sd = [], np.asarray(up, float)
    for i in range(len(P)):
        sd = unit(sd - (sd @ t[i]) * t[i])
        out.append(P[i] + q[:, :1] * R[i, 0] * sd + q[:, 1:] * R[i, 1] * np.cross(t[i], sd))
    p = rings(np.array(out), cap=cap)
    return outward(p) if cap[0] and cap[1] else p


def ball(c, r, n=8, m=5, turn=(0, 0, 0)):
    la = np.linspace(-pi / 2, pi / 2, m + 1)[1:-1]
    a = np.arange(n) * TAU / n
    P = np.stack([np.outer(np.cos(la), np.cos(a)) * r[0], np.outer(np.cos(la), np.sin(a)) * r[1], np.outer(np.sin(la), np.ones(n)) * r[2]], 2)
    p = rings(P, cap=(True, True))
    p.V[-2:] = [[0, 0, -r[2]], [0, 0, r[2]]]
    return p.turn(*turn).move(*c)


def rbox(c, s, b=0.015, turn=(0, 0, 0), taper=1.0, mid=False):
    """圆角盒子：c 中心、s 三边全长、b 倒角。taper 上口相对下底的比例。"""
    x, y, z = np.asarray(s, float) / 2
    e = min(b, x * 0.9, y * 0.9)

    def ring(k, h, q=1.0):
        X_, Y_ = (x - k) * q, (y - k) * q
        E = e * 0.8
        o = [(X_ - E, -Y_), (X_, -Y_ + E), (X_, Y_ - E), (X_ - E, Y_), (-X_ + E, Y_), (-X_, Y_ - E), (-X_, -Y_ + E), (-X_ + E, -Y_)] if not mid else [(X_, -Y_), (X_, Y_), (-X_, Y_), (-X_, -Y_)]
        return [(u, v, h) for u, v in o]
    rows = [ring(b * 0.7, -z), ring(0, -z + b), ring(0, z - b, taper), ring(b * 0.7, z, taper)] if not mid else [ring(0, -z), ring(0, z, taper)]
    return outward(rings(np.array(rows), cap=(True, True))).turn(*turn).move(*c)


def slab(P, th, rim=True, N=None):
    """薄片：P (m,n,3) 是朝外的一面，th 厚度（往里），两面都有。"""
    P = np.asarray(P, float)
    m, n, _ = P.shape
    p = rings(P, closed=False)
    N = vnormals(p).reshape(m, n, 3) if N is None else N
    q = flip(rings(P - N * th, closed=False))
    F, uv, k = list(p.F) + [tuple(i + m * n for i in f) for f in q.F], [p.uv, q.uv], m * n
    if rim:
        b = [i for i in range(n)] + [i * n + n - 1 for i in range(1, m)] + [(m - 1) * n + i for i in range(n - 2, -1, -1)] + [i * n for i in range(m - 2, 0, -1)]
        F += [(b[(i + 1) % len(b)], b[i], b[i] + k, b[(i + 1) % len(b)] + k) for i in range(len(b))]
        uv.append(np.zeros((4 * len(b), 2)))
    return K.Piece(np.vstack([p.V, q.V]), F, None, np.vstack(uv))


def vnormals(p):
    N = np.zeros_like(p.V)
    for k in (3, 4):
        F = np.array([f for f in p.F if len(f) == k])
        if len(F):
            a, b, c, d = p.V[F[:, 0]], p.V[F[:, 1]], p.V[F[:, 2]], p.V[F[:, -1]]
            n = np.cross(c - a, d - b) if k == 4 else np.cross(b - a, c - a)
            for j in range(k):
                np.add.at(N, F[:, j], n)
    return unit(N)


def mirror(p):
    q = K.Piece(p.V * [-1, 1, 1], [f[::-1] for f in p.F], p.wear.copy())
    out, i = [], 0
    for f in p.F:
        out.append(p.uv[i:i + len(f)][::-1])
        i += len(f)
    q.uv = np.concatenate(out)
    return q


def cat(*ps):
    V, F, uv, n = [], [], [], 0
    for p in ps:
        V.append(p.V)
        F += [tuple(i + n for i in f) for f in p.F]
        uv.append(p.uv)
        n += len(p.V)
    return K.Piece(np.vstack(V), F, None, np.vstack(uv))


def loft(fn, zs, n, hem=0.0, top=False, bot=False, half=True, back=0.02):
    """绕竖轴的一圈圈：fn(a, z, off)。zs 从下往上；hem>0 时下摆往里翻一圈，看得出布的厚度。"""
    hem = 0 if n < 12 else hem
    a = (np.arange(n) + (0.5 if half else 0)) * TAU / n
    rows = [fn(a, np.full(n, float(z)), 0.0) for z in zs]
    if hem:
        rows.insert(0, fn(a, np.full(n, zs[0] + back), -hem))
    return rings(np.array(rows), cap=(bot, top))


def patch(fn, vs, a0, a1, nu=2, off=0.004, edge=True):
    """贴在 fn 曲面上的一片：每行 v 从 a0 到 a1；edge=True 时四边落回面上，像一层真布压在上面。"""
    vs = np.asarray(vs, float)
    a0, a1 = np.broadcast_to(np.asarray(a0, float), vs.shape), np.broadcast_to(np.asarray(a1, float), vs.shape)
    rows = []
    for v, l, r in zip(vs, a0, a1):
        a = np.linspace(l, r, nu + 1)
        o = np.full(nu + 1, off)
        if edge:
            a, o = np.r_[l, a, r], np.r_[-0.002, o, -0.002]
        rows.append(fn(a, np.full(len(a), v), o))
    if edge:
        a = np.r_[a0[0], np.linspace(a0[0], a1[0], nu + 1), a1[0]]
        rows.insert(0, fn(a, np.full(len(a), vs[0]), np.full(len(a), -0.002)))
    return rings(np.array(rows), closed=False)


def ribbon(P, N, w, taper=True):
    """单面细带：衣纹线、带子、眉毛都用它。P 路径，N 朝外。"""
    P, N = np.asarray(P, float), unit(N)
    t = unit(np.gradient(P, axis=0))
    b = np.cross(t, N)
    k = np.sin(np.linspace(0.10, pi - 0.10, len(P))) ** 0.7 if taper else np.ones(len(P))
    hw = (np.broadcast_to(w, (len(P),)) / 2 * k)[:, None]
    p = rings(np.stack([P - b * hw, P + b * hw], 1), closed=False)
    f = p.F[0]
    if np.dot(np.cross(p.V[f[1]] - p.V[f[0]], p.V[f[3]] - p.V[f[0]]), N[0]) < 0:
        flip(p)
    return p, np.repeat(N, 2, 0)


def on(fn, pts, n, off):
    """曲面上的一条线：pts [(a, v)…] → 点和朝外方向。"""
    q = np.asarray(pts, float)
    t = np.linspace(0, 1, n)
    s = np.linspace(0, 1, len(q))
    a, v = spl(s, q[:, 0], t), spl(s, q[:, 1], t)
    P = fn(a, v, np.full(n, off))
    return P, unit(fn(a, v, np.full(n, off + 0.02)) - P)


# ============================================================================ 图集：十六格料子
PX, SPAN = 2048, 1.6                                             # 1280 像素/米
CELL, PAD = 512, 12
ZONES = {n: (i % 4, i // 4) for i, n in enumerate(("cotton", "knit", "denim", "wool", "work", "shell", "kimono", "kasuri", "skin", "hair", "leather", "straw", "canvas", "plaid", "towel", "misc"))}
SUBS = {"metal": (0, 0), "rubber": (1, 0), "plain": (0, 1), "paper": (1, 1)}         # 最后一格再分四小格
GROUND = dict(kimono="#D9D2C6", kasuri="#96928C", plaid="#DCD6CA")                    # 自带花样的料子按底色配色，其余按平均色
WEAR = dict(leather=.9, denim=.8, canvas=.7, work=.65, straw=.5, metal=.8, rubber=.4, shell=.35, wool=.30, cotton=.28, plaid=.28, kasuri=.4, kimono=.2, knit=.2, towel=.2)
ATLAS = {}


def zone_px(n):
    """分区左下角（像素）、周期、整格宽。"""
    if n in SUBS:
        x, y = ZONES["misc"]
        return x * CELL + SUBS[n][0] * 256, y * CELL + SUBS[n][1] * 256, 128, 256
    return ZONES[n][0] * CELL, ZONES[n][1] * CELL, 384, CELL


def paint_zone(n):
    v, r, N = pi / 2, np.random.default_rng(sum(map(ord, n))), 384 if n not in SUBS else 128
    W = N / 1280
    p = K.Painter("TEX_M7_Folk_" + n, N, W, {"kasuri": "#96928C", "kimono": "#D9D2C6", "plaid": "#DCD6CA", "hair": "#CFC6BA", "skin": "#DAD2CA", "denim": "#CBC8C4"}.get(n, "#D9D3C8"), seed=701 + sum(map(ord, n)))
    t = ["#DDD7CC", "#D9D3C8", "#D5CFC4", "#DBD4C7", "#D6D2CA"]
    grid = lambda a, b, ja=0.0, brick=False: np.stack([((np.repeat(np.arange(a), b) + (.5 * (np.tile(np.arange(b), a) % 2) if brick else 0) + .5) / a * W + r.normal(0, ja, a * b)) % W, ((np.tile(np.arange(b), a) + .5) / b * W + r.normal(0, ja, a * b)) % W], 1)
    S = p.strokes
    if n == "cotton":                                             # 棉麻：同主角的罩衫
        S(26, (.12, .28), (.06, .15), t, ang=(1.2, .5), brush="wash", alpha=.85, brk=(.2, .8))
        S(120, (.06, .17), (.012, .030), t, ang=(1.35, .22), brush="dry", grain=.05, jit=.012)
        S(64, (.05, .12), (.009, .020), ["#DFD9CE", "#D2CCC1"], ang=(.25, .25), brush="dry", grain=.06, jit=.012)
        S(60, (.02, .06), (.0012, .0022), ["#CDC6B9", "#CBC4B8", "#E4DED4"], ang=(1.4, .3), brush="line", brk=(.1, .9))
    elif n == "knit":                                            # 平针：一列列小辫子，隔几列深一道
        S(24, (.12, .28), (.05, .12), t, ang=(v, .3), brush="wash", alpha=.8, brk=(.3, .7))
        g = grid(24, 30, .0004)
        for s in (1, -1):
            S(0, (.0118, .0136), (.0052, .0064), ["#E0DACF", "#DAD4C8", "#D4CDC0", "#DDD6CA"], xy=(g + [s * .0030, 0]) % W, ang=(v + s * .46, .06), brush="leaf", flip=False, jit=.016, grain=.05, brk=(.35, .9))
        S(0, (.0100, .0118), (.0011, .0016), ["#BDB5A8", "#C2BAAD"], xy=(g + [W / 48, .002]) % W, ang=(v, .05), brush="line", brk=(.05, .3))
        S(16, (.05, .12), (.008, .016), ["#DFD9CE", "#D3CCC0"], ang=(v, .10), brush="dry", grain=.04, brk=(.3, .7))
    elif n == "denim":                                           # 牛仔：竖向经线、斜纹细线、洗白的条子
        d = ["#CFCCC8", "#C6C3C0", "#BFBDBB", "#D3CFC9", "#C9C5BF"]
        S(26, (.10, .26), (.05, .12), d, ang=(v, .3), brush="wash", alpha=.85, brk=(.2, .8))
        S(260, (.05, .16), (.005, .012), d, ang=(v, .05), brush="dry", grain=.07, jit=.02)
        S(420, (.008, .020), (.0012, .0020), ["#E6E1D8", "#DDD8D0", "#AFADAC", "#B6B4B2"], ang=(.95, .05), brush="line", brk=(.1, .9))
        S(26, (.05, .13), (.004, .010), ["#EDE8DE", "#E6E0D6"], ang=(v, .10), brush="leaf", brk=(.7, 1))
    elif n == "wool":                                            # 呢：细斜纹，长而软的竖笔
        S(24, (.12, .28), (.06, .14), t, ang=(v, .3), brush="wash", alpha=.85, brk=(.25, .75))
        S(110, (.08, .20), (.012, .028), t, ang=(v, .10), brush="dry", grain=.05, jit=.012)
        S(0, (.010, .014), (.0016, .0024), ["#CBC4B9", "#E0DACF", "#CFC9BE"], xy=grid(30, 38, .0005, True), ang=(.82, .06), brush="leaf", jit=.01, brk=(.2, .8), grain=.03)
        S(34, (.05, .13), (.006, .012), ["#E2DCD1", "#CDC6BA"], ang=(v, .08), brush="leaf", brk=(.2, .9))
    elif n == "work":                                            # 工装帆布：粗横竖纹，磨白的斑
        S(26, (.10, .26), (.05, .12), t, ang=(1.3, .5), brush="wash", alpha=.85, brk=(.2, .8))
        S(150, (.04, .12), (.008, .018), t + ["#CCC5B9"], ang=(v, .08), brush="dry", grain=.09, jit=.02)
        S(130, (.04, .12), (.006, .014), t + ["#E1DBD0"], ang=(.0, .08), brush="dry", grain=.09, jit=.02)
        S(110, (.012, .034), (.0012, .0022), ["#BFB8AB", "#E8E2D7", "#C5BEB1"], ang=(.8, .8), brush="line", brk=(.1, .9))
        S(16, (.03, .07), (.012, .026), ["#E6E0D5", "#E2DBCF"], ang=(1.2, .5), brush="dry", grain=.06, brk=(.7, 1))
    elif n == "shell":                                           # 冲锋衣：平滑大笔、清楚的折光，很淡的防撕格
        S(26, (.12, .28), (.06, .14), t, ang=(.9, .4), brush="wash", alpha=.9, brk=(.25, .75))
        S(60, (.08, .22), (.016, .040), t, ang=(1.1, .30), brush="flat", grain=.03, jit=.010)
        S(40, (.05, .16), (.005, .013), ["#E8E3D9", "#E4DED4", "#C8C2B7"], ang=(1.0, .35), brush="leaf", brk=(.1, .95))
        for k in range(20):
            q = (k + .5) / 20 * W
            for x, y, a in ((W / 2, q, 0), (q, W / 2, v)):
                S(0, (W, W), (.0009, .0011), ["#D0C9BD"], xy=[(x, y)], ang=(a, 0), brush="flat", jit=.004, grain=.02, brk=(.4, .6))
    elif n == "kimono":                                          # 和服：竖向绢光，散着大小花、折枝和霞
        k = ["#DDD6CA", "#D9D2C6", "#D5CEC1", "#DBD4C6"]
        S(26, (.12, .28), (.05, .12), k, ang=(v, .2), brush="wash", alpha=.85, brk=(.25, .75))
        S(130, (.06, .18), (.006, .016), k, ang=(v, .06), brush="dry", grain=.04, jit=.010)
        for x, y, a in ((.05, .06, .15), (.20, .15, -.1), (.08, .23, .1)):
            for i in range(4):
                S(0, (.10 - i * .012, .10), (.007, .008), ["#E7E1D5"], xy=[((x + i * .012) % W, (y + i * .010) % W)], ang=(a, 0), brush="leaf", brk=(.6, .8), flip=False)
        for x, y, d, c, h, a0 in ((.070, .085, .036, "#FFFCF4", "#C9A25C", .2), (.215, .045, .026, "#F2D9CF", "#FFF4DC", .9), (.155, .160, .040, "#FFFCF4", "#C9A25C", .6), (.255, .205, .030, "#EBC9BE", "#FFF4DC", .1), (.050, .235, .030, "#F6E6DC", "#C9A25C", 1.2), (.165, .270, .022, "#FFFCF4", "#C9A25C", .4), (.110, .020, .018, "#F2D9CF", "#FFF4DC", .0), (.280, .120, .018, "#FFFCF4", "#C9A25C", .7)):
            for i in (0, 1):                                     # 折枝叶
                for j in range(3):
                    b = a0 + i * 2.6 + j * .35
                    S(0, (.024, .028), (.0075, .009), ["#A9B0A0", "#9CA596"], xy=[((x + math.cos(b) * (d * .85 + j * .010)) % W, (y + math.sin(b) * (d * .85 + j * .010)) % W)], ang=(b + .5 * (-1) ** j, 0), brush="leaf", flip=False, brk=(.2, .5))
            b = a0 + np.arange(5) * TAU / 5
            S(0, (d * .60, d * .66), (d * .50, d * .56), [c], xy=np.stack([(x + np.cos(b) * d * .30) % W, (y + np.sin(b) * d * .30) % W], 1), ang=lambda X_, Y_, b=b: b, brush="dab", jit=.012, brk=(.55, .8))
            S(0, (d * .26, d * .30), (.0010, .0014), ["#D3B7A6"], xy=np.stack([(x + np.cos(b) * d * .26) % W, (y + np.sin(b) * d * .26) % W], 1), ang=lambda X_, Y_, b=b: b, brush="line", flip=False)
            S(0, (d * .20, d * .22), (d * .20, d * .22), [h], xy=[(x, y)], brush="dab", brk=(.4, .6))
    elif n == "kasuri":                                          # 絣：靛底上的十字和井字，边缘毛
        k = ["#9A968F", "#928E88", "#8C8883", "#9E9992"]
        S(24, (.10, .26), (.05, .12), k, ang=(v, .3), brush="wash", alpha=.85, brk=(.2, .8))
        S(170, (.05, .15), (.006, .014), k, ang=(v, .06), brush="dry", grain=.07, jit=.02)
        S(90, (.04, .12), (.004, .010), ["#A5A099", "#85817C"], ang=(0, .06), brush="dry", grain=.07, jit=.02)
        g = grid(6, 6, 0, True)
        for a in (0, v):
            for dy in (-.0022, 0, .0022):
                S(0, (.019, .026), (.0028, .0036), ["#F4F0E6", "#E6E1D6"], xy=(g + ([0, dy] if a == 0 else [dy, 0])) % W, ang=(a, .04), brush="dry", grain=.08, brk=(.6, .95))
        g = (grid(6, 6, 0, True) + [W / 12, 0]) % W
        S(0, (.007, .009), (.0040, .0052), ["#DDD8CD"], xy=g, ang=(v, .05), brush="dab", brk=(.5, .8))
    elif n == "skin":                                            # 皮肤：冷暖两种大晕，几笔顺着走的软痕
        k = ["#DDD4CB", "#DAD2CA", "#D8CFC8", "#DCD5CF", "#DED3C9"]
        S(60, (.06, .18), (.05, .12), k, ang=(1.2, .8), brush="wash", alpha=.8, brk=(.35, .65))
        S(70, (.03, .09), (.010, .024), k, ang=(1.3, .5), brush="wash", alpha=.7, brk=(.35, .65))
        S(26, (.02, .06), (.003, .007), ["#E2DAD1", "#D5CBC3"], ang=(1.3, .4), brush="leaf", brk=(.4, .7), jit=.006, grain=.02)
    elif n == "hair":                                            # 头发：u 沿发丝，同主角
        k = ["#D1C8BC", "#CFC6BA", "#CCC3B7", "#D0C7B9", "#CBC1B5"]
        S(40, (.12, .28), (.020, .042), k, ang=(0, .03), brush="wash", alpha=.9, brk=(.15, .85))
        S(150, (.09, .26), (.007, .018), k, ang=(0, .03), brush="flat", grain=.05, jit=.012)
        S(44, (.08, .22), (.0030, .0070), ["#DCD3C7", "#D7CDBF"], ang=(0, .03), brush="leaf", brk=(.75, 1))
        S(50, (.08, .24), (.0014, .0036), ["#B7AC9F", "#BDB2A4"], ang=(0, .03), brush="line", brk=(0, .25))
    elif n == "leather":                                         # 皮革：油润的斑、细皱、划痕
        S(40, (.05, .16), (.04, .10), t + ["#CBC3B6"], ang=(.6, .9), brush="wash", alpha=.85, brk=(.2, .8))
        S(110, (.02, .07), (.010, .024), t + ["#CFC7BA", "#E0DACE"], ang=(.5, .7), brush="dry", grain=.05, jit=.02)
        S(150, (.006, .020), (.0010, .0018), ["#B9B0A3", "#C0B7AA"], ang=(.9, 1.2), brush="line", brk=(.05, .35))
        S(40, (.010, .040), (.0014, .0030), ["#EDE7DB", "#E7E0D3"], ang=(.4, .8), brush="leaf", brk=(.75, 1))
    elif n == "straw":                                           # 草编：人字编的扁草，缝里压深
        S(16, (.14, .28), (.08, .16), ["#CFC6B4", "#C9BFAC"], ang=(.8, 1), brush="wash", alpha=.9)
        g = grid(20, 30, 0, True)
        i = np.arange(len(g)) % 2
        S(0, (.0165, .0175), (.0098, .0104), ["#A99E8A", "#B0A591"], xy=g, ang=lambda X_, Y_: np.where(i, .62, -.62), brush="flat", flip=False, jit=.01, brk=(.05, .3))
        S(0, (.0160, .0172), (.0072, .0082), ["#E6DDCB", "#DCD2BE", "#D6CBB6", "#E1D7C4"], xy=g, ang=lambda X_, Y_: np.where(i, .62, -.62), brush="flat", flip=False, jit=.03, grain=.14, brk=(.4, .95))
        S(60, (.016, .034), (.0010, .0018), ["#F1EAD9", "#B4A993"], ang=(.6, .5), brush="line", brk=(.2, .9))
    elif n == "canvas":                                          # 帆布包、织带：方平组织，隐约的格
        S(22, (.12, .28), (.06, .14), t, ang=(.8, .9), brush="wash", alpha=.85, brk=(.2, .8))
        g = grid(60, 60, .0002)
        i = (np.repeat(np.arange(60), 60) + np.tile(np.arange(60), 60)) % 2
        S(0, (.0050, .0058), (.0032, .0040), ["#DDD7CC", "#D8D2C6", "#D4CDC1"], xy=g, ang=lambda X_, Y_: i * v, brush="leaf", flip=False, jit=.008, grain=.06, brk=(.2, .9))
        S(70, (.03, .10), (.006, .014), ["#E1DBD0", "#CDC6BA", "#DAD4C8"], ang=(1.3, .3), brush="dry", grain=.06, brk=(.2, .9))
        S(60, (.02, .06), (.0011, .0019), ["#C6BEB1", "#E8E2D7"], ang=(1.4, .5), brush="line", brk=(.1, .9))
    elif n == "plaid":                                           # 格子衬衫：两色条子交叠，压几根细线
        k = ["#DFD9CD", "#DCD6CA", "#D8D2C5"]
        S(24, (.12, .28), (.06, .14), k, ang=(1.2, .5), brush="wash", alpha=.85, brk=(.2, .8))
        S(80, (.05, .14), (.010, .022), k, ang=(1.35, .2), brush="dry", grain=.05, jit=.012)
        for a, xy in ((v, lambda q, s: (q, s)), (0, lambda q, s: (s, q))):
            for i in range(6):
                q = (i + .5) / 6 * W
                for j in range(3):
                    S(0, (.115, .125), (.0125, .0140), ["#A9B6BE", "#A2B0B9"], xy=[xy(q, (j + .5) / 3 * W)], ang=(a, .01), brush="dry", grain=.08, jit=.02, brk=(.3, .7))
                    S(0, (.110, .120), (.0018, .0024), ["#8E6F62"], xy=[xy((q + W / 12) % W, (j + .4) / 3 * W)], ang=(a, .01), brush="flat", grain=.05, brk=(.3, .6))
        S(26, (.04, .10), (.003, .006), ["#E6E1D6"], ang=(1.35, .3), brush="dry", grain=.05, brk=(.6, .9))
    elif n == "towel":                                           # 毛巾：一粒粒毛圈
        S(20, (.12, .28), (.06, .14), t, ang=(.8, .9), brush="wash", alpha=.85, brk=(.3, .7))
        S(0, (.0078, .0100), (.0060, .0076), ["#C9C1B4", "#CDC6B9"], xy=grid(34, 38, .0008, True), ang=(v, .5), brush="dab", jit=.01, brk=(.1, .4))
        S(0, (.0062, .0080), (.0046, .0060), ["#E6E0D5", "#DFD9CD", "#D9D2C6", "#E2DCD0"], xy=(grid(34, 38, .0008, True) + [-.0006, .0010]) % W, ang=(v, .5), brush="dab", jit=.014, brk=(.4, .95))
    elif n == "metal":
        S(20, (.03, .09), (.010, .030), ["#D6D0C6", "#C8C2B8", "#E3DED4"], ang=(.6, .3), brush="flat", grain=.05, brk=(.2, .9))
        S(10, (.03, .07), (.003, .006), ["#F6F2E9", "#A9A39A"], ang=(.6, .2), brush="leaf", brk=(.7, 1))
    elif n == "rubber":
        S(16, (.04, .09), (.03, .06), t, ang=(.3, .6), brush="wash", alpha=.8, brk=(.3, .7))
        S(26, (.02, .06), (.005, .012), t + ["#CCC5B9"], ang=(.05, .2), brush="dry", grain=.06, brk=(.2, .8))
    elif n == "plain":                                           # 眼白、虹膜、扣子：几乎没有笔触
        S(14, (.05, .09), (.04, .07), ["#DAD4C9", "#D8D2C7"], ang=(.3, .6), brush="wash", alpha=.7, brk=(.45, .55))
    else:
        S(14, (.04, .09), (.03, .06), t, ang=(.8, .6), brush="wash", alpha=.8, brk=(.3, .7))
        S(18, (.02, .06), (.004, .010), ["#E1DBD0", "#D0C9BD"], ang=(.8, .3), brush="dry", grain=.05)
    return p.render(save=False)


def paint_atlas():
    A = [np.ones((PX, PX, 4), np.float32) for _ in range(2)]
    for n in [z for z in ZONES if z != "misc"] + list(SUBS):
        x, y, N, C = zone_px(n)
        ix = (np.arange(C) - PAD) % N
        for k, im in enumerate(paint_zone(n)):
            q = np.empty(N * N * 4, np.float32)
            im.pixels.foreach_get(q)
            A[k][y:y + C, x:x + C] = q.reshape(N, N, 4)[np.ix_(ix, ix)]
            bpy.data.images.remove(im)
    out = []
    for k, sfx in enumerate(("_col", "_brk")):
        im = bpy.data.images.new("TEX_M7_Folk" + sfx, PX, PX, alpha=False)
        im.colorspace_settings.name = "Non-Color" if k else "sRGB"
        im.pixels.foreach_set(A[k].ravel())
        im.filepath_raw, im.file_format = os.path.join(K.TEXDIR, "TEX_M7_Folk" + sfx + ".png"), "PNG"
        im.save()
        im.pack()
        out.append(im)
    return out


def load_atlas():
    col, brk = K.tex("TEX_M7_Folk", paint_atlas)
    q = np.empty(PX * PX * 4, np.float32)
    col.pixels.foreach_get(q)
    q = q.reshape(PX, PX, 4)[..., :3]
    for n in [z for z in ZONES if z != "misc"] + list(SUBS):
        x, y, N, C = zone_px(n)
        m = K.to_lin(q[y + PAD:y + PAD + N, x + PAD:x + PAD + N].reshape(-1, 3)).mean(0)
        ATLAS[n] = np.where(m <= .0031308, m * 12.92, 1.055 * m ** (1 / 2.4) - .055) if n not in GROUND else K.srgb(GROUND[n])
    return col, brk


def zone_uv(p, n, shift, scale=1.0):
    """UV（米）→ 图集坐标（米）：逐面按周期取整挪回格子；面比留边还大时整件缩一点。"""
    x, y, N, C = zone_px(n)
    P, M = N / 1280, (C - N - 2 * PAD) / 1280
    uv = np.asarray(p.uv, float) * scale
    L = np.array([len(f) for f in p.F])
    s = np.r_[0, np.cumsum(L)[:-1]]
    ext = np.maximum.reduceat(uv, s) - np.minimum.reduceat(uv, s)
    k = min(1.0, M * .97 / max(ext.max(), 1e-6))
    uv = uv * k + shift
    lo = np.floor(np.minimum.reduceat(uv, s) / P) * P
    return uv - np.repeat(lo, L, 0) + [(x + PAD) / 1280, (y + PAD) / 1280]


# ============================================================================ 攒一个人
DYE = "#F6F3EC"                                                  # 可染色的衣服主色


def split_zone(c, z):
    return tuple(c.split(":")) if isinstance(c, str) and ":" in c else (z, c)


def tint(c, z="skin"):
    """目标色 ÷ 那格料子的底色。"料子:#颜色" 可以直接指定料子。"""
    if not isinstance(c, str):
        return np.asarray(c, float)
    z, c = split_zone(c, z)
    return K.tint_of(DYE if c == "dye" else c, ATLAS[z])


def relief(p, N):
    """每个顶点的凹凸：正的是棱、负的是沟。"""
    E = np.unique(np.sort(np.array([(f[i], f[(i + 1) % len(f)]) for f in p.F for i in range(len(f))]), 1), axis=0)
    S, L, C = np.zeros_like(p.V), np.zeros(len(p.V)), np.zeros(len(p.V))
    d = p.V[E[:, 1]] - p.V[E[:, 0]]
    l = np.linalg.norm(d, axis=1)
    for a, s in ((E[:, 0], 1), (E[:, 1], -1)):
        np.add.at(S, a, s * d)
        np.add.at(L, a, l)
        np.add.at(C, a, 1)
    return -(S * N).sum(1) / np.maximum(L, 1e-9)


def mix(a, b, t):
    t = np.clip(np.asarray(t, float), 0, 1)
    return np.asarray(a) * (1 - t[..., None]) + np.asarray(b) * t[..., None]


class Fig:
    """一个人的全部小件。col 给十六进制或 "dye"（可染色）；k 逐顶点明暗倍率；w 骨头名或权重表；both 左右各一份。"""

    def __init__(self, name, mid=False, hunch=0.0, arm=1.0):
        self.name, self.mid, self.hunch, self.arm = name, mid, hunch, arm
        self.g, self.W, self.N, self.O, self.Y, self.R, self.z = K.Geo(), [], [], [], [], [], "cotton"

    def n(self, hi, mid):
        return mid if self.mid else hi

    def add(self, p, col, w, k=None, both=False, nrm=None, uv=1.0, occ=1.0, dye=None, mat=None, wear=1.0):
        """料子：col 里写 "料子:颜色"，或 mat；都没有时用 self.z（颜色是数组时当皮肤）。"""
        n = len(p.V)
        z, cc = split_zone(col, mat or (self.z if isinstance(col, str) else "skin"))
        dye = isinstance(cc, str) and cc == "dye" if dye is None else bool(dye)
        c = np.broadcast_to(tint(cc, z), (n, 3)).copy()
        if k is not None:
            c *= np.broadcast_to(np.asarray(k, float), (n,))[:, None]
        w = wt(n, **{w.replace(".", "__"): 1.0}) if isinstance(w, str) else w
        nrm = vnormals(p) if nrm is None else unit(nrm)
        if p.uv is None:
            p.box_uv()
        h = relief(p, vnormals(p))
        if z not in ("skin", "hair", "plain"):
            c *= (1 - .30 * np.clip((-h - .03) / .30, 0, 1))[:, None]             # 沟里压深
        m = len(self.W)
        q = K.Piece(p.V, p.F, None, zone_uv(p, z, np.array([m * .0731, m * .1177]) % .3, uv))
        r = wear * WEAR.get(z, 0) * np.clip((h - .30) / .30, 0, 1)
        for i in range(1 + both):
            if i:
                q, w, nrm = mirror(q), w[:, MIRB], nrm * [-1, 1, 1]
            self.g.add(q, c, smooth=True)
            self.W.append(w)
            self.N.append(nrm)
            self.O.append(np.full(n, occ, float))
            self.Y.append(np.full(n, float(dye)))
            self.R.append(r)
        return self

    def line(self, fn, pts, w, wf, col="dye", k=0.72, n=5, off=0.0022, both=False):
        """一笔衣纹：贴着衣面、两头收尖。"""
        if self.mid:
            return
        P, N = on(fn, pts, n, off)
        p, nn = ribbon(P, N, w)
        self.add(p, col, wf(p.V), k, both, nn)

    def patch(self, *a, **k):
        """贴片；mid 里不做四边的厚度。"""
        return patch(*a[:5], (a[5] if len(a) > 5 else .004) * 1.6 + .005, edge=False) if self.mid else patch(*a, **k)

    def build(self, coll, mat, rig, occ=0.80, dist=0.15):
        ob = self.g.to_object(self.name, coll, [mat])
        me, W = ob.data, np.concatenate(self.W).astype(np.float64)
        top = np.argsort(-W, 1)[:, :2]                               # 每点最多两根骨头
        keep = np.zeros_like(W)
        np.put_along_axis(keep, top, np.take_along_axis(W, top, 1), 1)
        W = keep / keep.sum(1, keepdims=True)
        W[W < 0.02] = 0
        W = np.round(W / W.sum(1, keepdims=True), 3)
        me.normals_split_custom_set_from_vertices(np.concatenate(self.N).tolist())
        me.attributes.remove(me.attributes["wear"])                  # 磨损改成逐点；可染色标记先借 sway 带出去
        for k, v in (("wear", self.R), ("sway", self.Y)):
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.concatenate(v).astype(np.float32))
        if occ:
            K.bake_occ(ob, dist, 32, False, (), occ)
            v = np.empty(len(me.vertices), np.float32)
            me.attributes["occ"].data.foreach_get("value", v)
            me.attributes["occ"].data.foreach_set("value", v * np.concatenate(self.O).astype(np.float32))
        for i, (b, *_) in enumerate(BONES):
            v = np.nonzero(W[:, i] > 0)[0]
            if len(v):
                g = ob.vertex_groups.new(name=b)
                for w in np.unique(W[v, i]):
                    g.add(v[W[v, i] == w].tolist(), float(w), "REPLACE")
        ob.modifiers.new("骨架", "ARMATURE").object = rig
        return ob


# ============================================================================ 头
class Head:
    """一圈圈水平截面叠出的头。v 0 下巴 → 1 头顶，f 方位（0 正前，绕向左）。sc/shift 只在最后加到人身上时用。"""
    V_ = [0, .03, .08, .15, .22, .30, .40, .50, .60, .70, .80, .90, .96, 1.0]
    RX = [.12, .30, .47, .635, .755, .85, .925, .975, 1.0, .99, .905, .69, .44, .05]
    YF = [-.62, -.79, -.875, -.905, -.915, -.92, -.925, -.93, -.965, -.955, -.865, -.63, -.38, 0]
    YB = [-.42, -.18, .02, .20, .36, .52, .71, .86, .95, .98, .90, .68, .42, .05]

    def __init__(self, W=.0790, F=.0960, B=.0980, H=.232, jaw=0.0, chin=0.0, cheek=0.0, nose=(.0135, .0090), lips=1.0, brow=0.0, age=0.0, sc=1.09, shift=(0, 0, 0), pitch=0.0):
        self.__dict__.update(W=W, F=F, B=B, H=H, jaw=jaw, chin=chin, cheek=cheek, nose=nose, lips=lips, browr=brow, age=age, sc=sc, shift=A3(*shift), pitch=pitch)
        self.z0, self.c = 1.432, A3(0, 0.0, 1.432 + H * .56)

    def z(self, v):
        return self.z0 + self.H * np.asarray(v, float)

    def skull(self, f, v, off=0.0):
        f, v = np.broadcast_arrays(np.asarray(f, float), np.asarray(v, float))
        a = self.W * spl(self.V_, self.RX, v) * (1 + self.jaw * (1 - sm(.10, .42, v)))
        b, c = self.F * spl(self.V_, self.YF, v), self.B * spl(self.V_, self.YB, v)
        yc = np.clip((b + c) / 2, -.055, 0)
        x, k = np.sin(f), np.cos(f)
        x, k = np.sign(x) * np.abs(x) ** .92, np.sign(k) * np.abs(k) ** .92
        P = np.stack([a * x, np.where(k > 0, yc + (b - yc) * k, yc - (c - yc) * k), self.z(v)], -1)
        return P + self.nrm(P) * np.asarray(off, float)[..., None]

    def nrm(self, P):
        return unit((P - self.c) / A3(self.W, self.F, self.H * .52) ** 2)

    def env(self, f, z, off=0.0, tuck=0.0):
        """头发、帽子贴着走的外轮廓：耳朵以下不跟下巴收，直着往下。"""
        f, z = np.broadcast_arrays(np.asarray(f, float), np.asarray(z, float))
        v = (z - self.z0) / self.H
        P = self.skull(f, np.clip(v, .54, 1.0))
        n = self.nrm(P)
        n = np.where((v < .54)[..., None], unit(n * [1, 1, 0]), n)
        k = 1 - tuck * sm(.54, 0, v)
        P = np.stack([P[..., 0] * k, P[..., 1] * k, z], -1)
        return P + n * np.broadcast_to(np.asarray(off, float), v.shape)[..., None]

    def shape(self, V):
        """鼻、眼窝、嘴唇、下巴、颧骨。"""
        V = V.copy()
        x, v, fr = V[:, 0], (V[:, 2] - self.z0) / self.H, V[:, 1] < -.02
        pr, wn = self.nose
        r = np.interp(v, [.255, .285, .315, .345, .42, .50, .57], [0, .55, 1, .88, .52, .24, .0])
        w = wn * np.interp(v, [.28, .33, .45, .56], [1.15, 1.0, .72, .9])
        d = -pr * r * np.exp(-(x / w) ** 2)
        g = lambda cx, sx, cv, sv: np.exp(-((np.abs(x) - cx) / sx) ** 2 - ((v - cv) / sv) ** 2)
        d += (.0045 + .0025 * self.age) * g(.031, .017, .485, .055) - (.0015 + self.browr) * g(.028, .020, .585, .035)
        d -= .0032 * self.lips * g(0, .017, .185, .030) - .0016 * g(0, .014, .130, .018)
        d -= (.0030 + self.chin) * g(0, .017, .062, .050)
        d -= self.cheek * g(.040, .020, .290, .085)
        d += .0035 * self.age * (g(.050, .014, .235, .06) + g(.030, .010, .20, .05))
        V[:, 1] += d * fr
        return V

    def piece(self, mid=False, hide=lambda f, v: f * 0 > 1):
        d = [0, 6, 12.5, 21, 32, 47, 68, 98, 138, 180] if not mid else [0, 18, 48, 95, 180]
        d = np.array(d, float)
        f = np.radians(np.r_[d, -d[-2:0:-1]])
        v = [0, .03, .08, .135, .185, .235, .275, .300, .325, .38, .45, .52, .60, .72, .86, 1.0] if not mid else [0, .08, .22, .32, .50, .74, 1.0]
        n = len(f)
        p = rings(np.array([self.skull(f, q) for q in v]), cap=(True, True))
        ff, vv = np.r_[np.tile(np.abs((f + pi) % TAU - pi), len(v)), 0, 0], np.r_[np.repeat(v, n), 0, 1]
        keep = [not hide(ff[list(q)], vv[list(q)]).all() for q in p.F]                # 被头发、帽子完全盖住的面不要
        i, uv = 0, []
        for q, k in zip(p.F, keep):
            if k:
                uv.append(p.uv[i:i + len(q)])
            i += len(q)
        p = K.Piece(self.shape(p.V), [q for q, k in zip(p.F, keep) if k], None, np.concatenate(uv))
        used = np.unique([i for q in p.F for i in q])
        re = np.full(len(p.V), -1)
        re[used] = np.arange(len(used))
        p.V, p.F = p.V[used], [tuple(int(re[i]) for i in q) for q in p.F]
        return p

    def place(self, P):
        """头的局部坐标 → 角色坐标（孩子的头大一圈，驼背的头往前探）。"""
        c = A3(0, .008, 1.440)
        return (np.asarray(P, float) - c) * self.sc @ K.rot(self.pitch, 0, 0).T + c + self.shift


SKINS = dict(fair="#F6D3B8", mid="#EFC5A2", tan="#DDA77F", old="#E8BE9C", west="#F5CDB6", brown="#C98F68")


def face(f, H, skin="mid", eye=(.0150, .0088, .0052, .0072, .0), iris="#5A3B28", brow=(.0052, .0250, .10, "#3A2A22"), mouth=(.0170, .0016, "#A9574A"), lip=None, blush=.5, lash=1.0, stub=0.0, wrink=0.0, ears=True, hide=None):
    """脸：头的网格 + 五官小片。eye = (半宽, 上弧高, 下弧高, 虹膜半径, 眼角上挑)；mouth = (半宽, 嘴角上扬, 颜色)。"""
    sk, sp = (tint(SKINS.get(skin, skin), z) for z in ("skin", "plain"))
    p = H.piece(f.mid, *([hide] if hide else []))
    x, v = p.V[:, 0], (p.V[:, 2] - H.z0) / H.H
    fr = p.V[:, 1] < -.02
    warm, dark = sk * [1.0, .80, .72], sk * [.86, .74, .68]
    c = np.broadcast_to(sk, (len(x), 3)).copy()
    c = mix(c, warm, blush * fr * np.exp(-((np.abs(x) - .043) / .017) ** 2 - ((v - .325) / .075) ** 2))
    c = mix(c, warm, .45 * fr * np.exp(-(x / .012) ** 2 - ((v - .305) / .035) ** 2))
    c = mix(c, dark, .45 * sm(.035, .0, v) + .35 * fr * np.exp(-((np.abs(x) - .0075) / .006) ** 2 - ((v - .272) / .014) ** 2))
    c = mix(c, sk * [.80, .80, .84], stub * fr * sm(.27, .16, v) * sm(.064, .045, np.abs(x)))
    n = vnormals(p)
    k = np.where(fr, .62, .35)[:, None]                              # 法线往椭球上靠：脸上只留一条干净的明暗交界
    f.add(K.Piece(H.place(p.V), p.F, None, p.uv), c, "head", None, False, n * (1 - k) + H.nrm(p.V) * k, .15, .55)
    tree = BVHTree.FromPolygons(p.V.tolist(), p.F)

    def at(q, off):
        P, N = [], []
        for a, z in q:
            h, nn, *_ = tree.ray_cast((float(a), -1.0, float(z)), (0, 1, 0))
            h, nn = (np.array(h), np.array(nn)) if h is not None else (H.skull(0, .5), A3(0, -1, 0))
            P.append(h)
            N.append(nn)
        P, N = np.array(P), np.array(N)
        return P + unit(N + [0, -1.2, 0]) * off, unit(N + H.nrm(P))

    def strip(top, bot, off, col, both=True, k=None, mat="plain"):
        """上下两条边之间的小片，正面看 x 从小到大。"""
        q, N = at(np.vstack([bot, top]), off)
        p = rings(q.reshape(2, -1, 3), closed=False)
        f.add(K.Piece(H.place(p.V), p.F, None, p.uv), col, "head", k, both, N, .2, .5, mat=mat)

    T = lambda c: tint(c, "plain")
    ew, eu, el, ir, et = eye
    ex, ez = .0315 * H.W / .079, H.z(.478)
    s = np.linspace(-1, 1, 7 if not f.mid else 4)
    up_ = lambda s: ez + et * s * ew + eu * np.maximum(1 - np.abs(s * .98 - .06) ** 2.4, 0) ** .8
    lo_ = lambda s: ez + et * s * ew - el * np.maximum(1 - np.abs(s * .98 + .04) ** 2.2, 0) ** .8
    X_ = ex + s * ew
    if f.mid:
        strip(np.stack([X_, up_(s)], 1), np.stack([X_, lo_(s)], 1), .0014, mix(T("#F4EADF"), T(iris) * .5, np.tile([.15, 1, 1, .15], 2)))
        strip(np.stack([X_, up_(s) + .0035], 1), np.stack([X_, up_(s) - .0005], 1), .0018, "#33241F")
    else:
        strip(np.stack([X_, up_(s)], 1), np.stack([X_, lo_(s)], 1), .0008, mix(T("#FBF6EE"), T("#CFC2BC"), np.r_[np.zeros(7), np.full(7, .8)]))
        for r, off, top, bot in ((ir, .0013, T(iris) * .42, T(iris) * 1.25), (ir * .50, .0017, T("#1C1412"), T("#241A17"))):
            q = np.linspace(-.96, .96, 6)
            h, cz = np.sqrt(1 - q * q) * r, ez + (eu - el) * .42
            xs = ex - .0006 + q * r
            hi, lo = np.minimum(cz + h, up_((xs - ex) / ew)), np.maximum(cz - h, lo_((xs - ex) / ew))
            strip(np.stack([xs, hi], 1), np.stack([xs, np.minimum(lo, hi)], 1), off, np.vstack([np.broadcast_to(bot, (6, 3)), np.broadcast_to(top, (6, 3))]))
        for sx in (1, -1):                                       # 高光两眼同侧
            cx, cz, r = sx * ex - .0024, ez + (eu - el) * .42 + ir * .36, ir * .27
            q = np.array([-1, 0, 1]) * r
            strip(np.stack([cx + q, cz + np.array([.35, 1, .35]) * r], 1), np.stack([cx + q, cz - np.array([.35, 1, .35]) * r], 1), .0021, "#FFFFFF", False)
        t = np.linspace(-1.02, 1.16, 7)                          # 上睫毛：外眼角粗、略出头
        th = np.interp(t, [-1, -.3, .7, 1.16], [.0008, .0021, .0030, .0004]) * lash
        b = up_(np.clip(t, -1, 1)) - .0006 - np.maximum(t - 1, 0) * .008
        strip(np.stack([ex + t * ew, b + th], 1), np.stack([ex + t * ew, b], 1), .0024, "#2E201C")
        t = np.linspace(-.45, .95, 4)                            # 下眼睑、双眼皮
        b = lo_(t)
        strip(np.stack([ex + t * ew, b + .0002], 1), np.stack([ex + t * ew, b - np.array([.0003, .0009, .0010, .0004])], 1), .0012, sp * [.62, .46, .42])
        t = np.linspace(-.85, 1.0, 5)
        b = up_(t) + .0034 + .0006 * lash
        strip(np.stack([ex + t * ew, b + np.array([.0002, .0008, .0010, .0009, .0002])], 1), np.stack([ex + t * ew, b], 1), .0010, sp * [.72, .56, .50])
    bh, bl, ba, bc = brow
    t = np.linspace(0, 1, 5 if not f.mid else 3)
    bz = H.z(.592) + ba * .030 * (t - .3) - .0045 * np.maximum(t - .62, 0) ** 1.2 * 3.2
    bx = ex - .0135 + t * bl
    hw = bh * np.interp(t, [0, .15, .6, 1], [.55, 1, .85, .12])
    strip(np.stack([bx, bz + hw * .5], 1), np.stack([bx, bz - hw * .5], 1), .0016, bc)
    mw, mu, mc = mouth
    t = np.linspace(-1, 1, 7 if not f.mid else 3)
    mz = H.z(.186) + mu * (t * t * 1.6 - .5) - .0008 * np.cos(t * 5)
    th = .0016 * (1 - t * t * .75)
    strip(np.stack([t * mw, mz + th * .5], 1), np.stack([t * mw, mz - th * .7], 1), .0016, mc, False)
    if not f.mid:
        lc = T(lip) if lip else sp * [.93, .70, .64]
        t = np.linspace(-.72, .72, 5)
        q = H.z(.186) + mu * (t * t * 1.6 - .5)
        strip(np.stack([t * mw, q - .0008], 1), np.stack([t * mw, q - .0020 - .0042 * (1 - (t / .74) ** 2)], 1), .0009, mix(np.broadcast_to(lc, (10, 3)), sp, np.r_[np.full(5, .55), np.zeros(5)]), False)
        strip(np.stack([t * mw * .95, q + .0010 + .0028 * (1 - (t / .74) ** 2) * np.array([1, 1.1, .75, 1.1, 1])], 1), np.stack([t * mw, q + .0004], 1), .0009, lc * .94, False)
        for a in (.0062,):                                       # 鼻孔阴影
            strip([(a - .0030, H.z(.281)), (a + .0026, H.z(.284))], [(a - .0022, H.z(.272)), (a + .0020, H.z(.275))], .0010, sp * [.60, .42, .38])
        if wrink:
            W = [[(.0125, .300), (.0215, .255), (.0265, .185)], [(.036, .425), (.044, .405), (.051, .418)], [(ex / 1 + ew * 1.15, .487), (ex + ew * 1.6, .500)], [(ex + ew * 1.15, .470), (ex + ew * 1.6, .455)]]
            for q in W[:1] + (W[1:] if wrink > .6 else []):
                q = np.array(q)
                q[:, 1] = H.z(q[:, 1])
                P, N = at(q, .0010)
                r, nn = ribbon(P, N, .0017)
                f.add(K.Piece(H.place(r.V), r.F, None, r.uv), sp * mix(A3(.95, .86, .82), A3(.70, .55, .50), A3(wrink)[0]), "head", None, True, nn, .2, .5, mat="plain")
            if wrink > .8:
                for z in (.70, .745):
                    q = [(a, H.z(z) + .002 * math.cos(a * 60)) for a in (-.026, 0, .026)]
                    P, N = at(q, .0010)
                    r, nn = ribbon(P, N, .0015)
                    f.add(K.Piece(H.place(r.V), r.F, None, r.uv), sp * [.76, .62, .56], "head", None, False, nn, .2, .5, mat="plain")
    if ears and not f.mid:
        c = H.skull(D(97), .44)
        if f.mid:
            q = ball(c + [.002, .004, 0], (.007, .013, .025), 3, 2, (0, .12, -.35))
        else:
            q = ball(c + [.003, .005, 0], (.0075, .0155, .0285), 6, 3, (.10, .14, -.38))
            i = (q.V[:, 0] > c[0] + .003) & (np.abs(q.V[:, 2] - c[2]) < .014)
            q.V[i, 0] -= .005
        f.add(K.Piece(H.place(q.V), q.F, None, q.uv), mix(np.broadcast_to(sk, (len(q.V), 3)), warm, .5 * np.ones(len(q.V))), "head", None, True, None, .1, .6)
    return sk


# ============================================================================ 头发
SHORT = [(0, .87), (25, .855), (45, .80), (58, .70), (68, .50), (80, .46), (88, .60), (104, .60), (114, .34), (132, .15), (180, .11)]
TIED = [(0, .885), (30, .865), (50, .79), (64, .64), (78, .52), (96, .46), (116, .28), (140, .15), (180, .13)]


def knots(k):
    k = np.array(k, float)
    return lambda f: np.interp(np.degrees(np.abs((np.asarray(f) + pi) % TAU - pi)), k[:, 0], k[:, 1])


def hair_col(c, dk, lt, t):
    """根和梢深、中段一道亮环。"""
    c, dk, lt = (tint(q, "hair") for q in (c, dk, lt))
    return mix(mix(np.broadcast_to(c, (len(t), 3)), dk, np.clip(1 - t * 2.2, 0, 1) * .55 + sm(.72, 1, t) * .35), lt, .60 * np.exp(-((t - .36) / .13) ** 2))


def shell(f, H, low, col, vol=.010, top=1.0, rows=6, n=20, bone="head", inner=False, wave=.10, tuck=.42, wf=None):
    """贴头的发壳：low(f) 发际线（v，可以是负的，垂到下巴以下），vol 蓬松量（米，数或 fn(f, t)）。"""
    c, dk, lt = col
    fs = (np.arange(n) + .5) * TAU / n
    lo = knots(low)(fs) if not callable(low) else low(fs)
    R, T = [], []
    for t in np.linspace(1, 0, rows) ** (1.7 if top >= .99 else 1.0):
        v = top - (top - lo) * t
        o = (vol(fs, t) if callable(vol) else vol) * (.45 + .55 * sm(1.02, .55, t)) * (1 + wave * np.sin(fs * 9 + 2 * np.sin(fs * 3)) * sm(.1, .7, t))
        R.append(H.env(fs, H.z(v), o, tuck))
        T.append(np.full(n, t))
    R.insert(0, H.env(fs, H.z(lo + .03), -.003, tuck))              # 发际处往里收，看不到壳的边
    T.insert(0, np.full(n, 1.15))
    p = rings(np.array(R), cap=(False, top >= .99))
    p.uv = p.uv[:, ::-1]
    t = np.r_[np.concatenate(T), [0.0] * (top >= .99)]
    k = 1 + .10 * np.sin(np.r_[np.tile(fs * 9 + 2 * np.sin(fs * 3), len(R)), [0.0] * (top >= .99)] + 1.2)
    N = vnormals(p)
    big = unit((p.V - H.c) * [1, 1, .9])
    P = H.place(p.V)
    f.add(K.Piece(P, p.F, None, p.uv), hair_col(c, dk, lt, t), bone if wf is None else wf(P), k, False, N * .4 + big * .6, 1.0, .8, mat="hair")
    if inner:                                                     # 垂下来的头发要有里子
        g = (fs + pi) % TAU - pi
        i = np.argsort(fs)
        i = i[np.abs(g[i]) > D(56)]
        q = np.array([H.env(fs[i], H.z(np.minimum(lo[i] + (.50 - lo[i]) * s, .50)), (vol if np.isscalar(vol) else .01) * .3 - .004, tuck) for s in (0, .5, 1)])
        p = flip(rings(q, closed=False))
        P = H.place(p.V)
        f.add(K.Piece(P, p.F, None, p.uv), "hair:" + dk, bone if wf is None else wf(P), .8, occ=.5)


def lock(f, H, pts, w, col, n=5, bulge=.30, bone="head", tone=1.0, sharp=2.4, wf=None, tuck=.38, keep=False):
    """一束头发：pts [(方位度, 高度 v, 离头面多远)…] 从根到梢，中段鼓、梢收尖。"""
    if f.mid and not keep:                                        # mid 隔一束省一束，剩下的加宽
        f.skip = not getattr(f, "skip", True)
        if f.skip:
            return
        w *= 1.7
    n = f.n(n, 3)
    q = np.array(pts, float)
    s, t = np.linspace(0, 1, len(q)), np.linspace(0, 1, n)
    a, v, o = (spl(s, q[:, i], t) for i in range(3))
    P = H.env(np.radians(a), H.z(v), o, tuck)
    tan = unit(np.gradient(P, axis=0))
    N = unit((P - H.c) * [1, 1, .8])
    N = unit(N - (N * tan).sum(1)[:, None] * tan)
    B = np.cross(tan, N)
    hw = .5 * w * np.minimum(1, .55 + 1.3 * t) * np.maximum(1 - t ** sharp, .02) ** .85
    R = [np.array([P[i] - B[i] * hw[i], P[i] + N[i] * hw[i] * bulge + B[i] * hw[i] * .1, P[i] + B[i] * hw[i], P[i] - N[i] * (.002 + hw[i] * .22)]) for i in range(n)]
    p = outward(rings(np.array(R), cap=(True, True)))
    p.uv = p.uv[:, ::-1]
    tt = np.r_[np.repeat(t, 4), 0, 1]
    k = np.r_[np.tile([.86, 1.06, .86, .70], n), .8, .8] * tone
    c = hair_col(*col, tt * .8 + .08)
    V = H.place(p.V)
    f.add(K.Piece(V, p.F, None, p.uv), c, bone if wf is None else wf(V), k, False, vnormals(p) * .45 + unit((p.V - H.c) * [1, 1, .9]) * .55, 1.0, .7, mat="hair")


def bangs(f, H, L, col, w=.030, off=.012, root=.97):
    """刘海：L [(根方位, 梢方位, 梢高 v[, 宽])…]。"""
    for i, q in enumerate(L):
        a0, a1, v1, ww = (*q, w)[:4]
        lock(f, H, [(a0, root, off * .6), ((a0 * .45 + a1 * .55), (root + v1) / 2 + .055, off + .004), (a1, v1, off - .003)], ww, col, tone=1 + .05 * ((i * 7) % 3 - 1))


def tail(f, H, pts, r, col, n=7, sides=7, wf=None, flat=.8):
    """马尾、辫子、发髻：头局部坐标里的一条粗束。"""
    n, sides = f.n(n, 4), f.n(sides, 4)
    q = np.array(pts, float)
    s, t = np.linspace(0, 1, len(q)), np.linspace(0, 1, n)
    P = np.stack([spl(s, q[:, i], t) for i in range(3)], 1)
    R = spl(np.linspace(0, 1, len(r)), np.array(r, float), t)
    p = sweep(P, np.stack([R * flat, R], 1), sides)
    V = H.place(p.V)
    k = np.r_[np.tile(1 + .10 * np.sin(np.arange(sides) * 2.4), n), 1, 1]
    f.add(K.Piece(V, p.F, None, p.uv[:, ::-1]), hair_col(*col, np.r_[np.repeat(t, sides), 0, 1] * .8 + .1), "head" if wf is None else wf(V), k, occ=.8, mat="hair")


def w_long(V):
    k = sm(1.45, 1.33, V[:, 2])
    return wt(len(V), head=1 - k, chest=k)


# ============================================================================ 身体与衣服的曲面
ZB = [.78, .84, .90, .96, 1.02, 1.08, 1.14, 1.20, 1.26, 1.31, 1.345, 1.37, 1.39, 1.41]
BODY = dict(M=([.150, .163, .167, .160, .148, .142, .147, .157, .165, .166, .160, .120, .081, .058], [.080, .092, .096, .097, .098, .100, .105, .112, .112, .102, .086, .068, .054, .046], [.085, .108, .114, .104, .090, .083, .089, .100, .107, .104, .092, .080, .070, .062]),
            F=([.155, .168, .172, .158, .136, .121, .125, .137, .146, .151, .149, .111, .074, .053], [.078, .088, .092, .088, .082, .082, .095, .117, .115, .094, .078, .062, .049, .042], [.088, .114, .121, .106, .083, .074, .080, .091, .098, .096, .086, .075, .064, .056]))


class Shape:
    """躯干表面。w 胖瘦、ease 衣服放量、fill 腰身填平多少（0 贴身，1 直筒）、belly 肚子、hunch 驼背（上半身往前探多少米）。"""

    def __init__(self, sex="M", w=1.0, ease=.010, fill=.35, belly=0.0, hunch=0.0, bust=0.0, fold=.004, seed=0):
        z = np.array(ZB)
        R = [np.array(r, float) * w * (.955 if sex == "F" else 1) for r in BODY[sex]]
        t, e, m = np.clip((z - .90) / .36, 0, 1), ease * (1 - .75 * sm(1.345, 1.41, z)), (z >= .90) & (z <= 1.26)
        for r in R:
            h = r[2] + (r[8] - r[2]) * t
            r[m] = np.maximum(r[m], r[m] + (h[m] - r[m]) * fill)
            r += e
        R[1] += belly * np.exp(-((z - 1.04) / .10) ** 2) + bust * np.exp(-((z - 1.225) / .045) ** 2)
        R[2] += hunch * .55 * np.exp(-((z - 1.27) / .10) ** 2)
        self.R, self.h, self.f, self.s = R, hunch, fold, seed

    def yc(self, z):
        return -self.h * sm(1.00, 1.40, z)

    def fold(self, a, z):
        """腰间堆起的几道软褶。"""
        s = self.s
        return self.f * (np.sin(5 * a + s + 9 * z) * np.exp(-((z - 1.03) / .07) ** 2) + .6 * np.sin(7 * a + 2 * s - 14 * z) * np.exp(-((z - 1.16) / .06) ** 2))

    def pt(self, a, z, off=0.0):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        rx, rf, rb = (spl(ZB, r, z) for r in self.R)
        o = off + self.fold(a, z)
        s, c = np.sin(a), np.cos(a)
        s, c = np.sign(s) * np.abs(s) ** .90, np.sign(c) * np.abs(c) ** .90
        lift = np.asarray(off, float) * sm(1.33, 1.40, z)        # 肩头上的东西要往上让，不只是往外
        return np.stack([(rx + o) * s, self.yc(z) - (np.where(c > 0, rf, rb) + o) * c, z + lift], -1)

    def ax(self, x, z, back=False):
        """给左右位置 x，求方位角。"""
        q = np.clip(np.asarray(x, float) / spl(ZB, self.R[0], z), -1, 1)
        a = np.sign(q) * np.arcsin(np.abs(q) ** (1 / .90))
        return pi - a if back else a

    def over(self, x0, x1, z0, z1, off=.006, n=6):
        """越过肩头的带子：正面从 (x0, z0) 上到肩头 x1，再从背后下到 (x0, z1)。返回点和朝外方向。"""
        zt = float(np.interp(-abs(x1), -self.R[0][8:], np.array(ZB)[8:]))
        A, Z = [], []
        for z in np.linspace(z0, zt - .004, n):
            A.append(self.ax(x0 + (x1 - x0) * (z - z0) / (zt - z0), z))
            Z.append(z)
        for z in np.linspace(zt - .004, z1, n):
            A.append(self.ax(x1 + (x0 - x1) * (zt - z) / (zt - z1), z, True))
            Z.append(z)
        A, Z = np.array(A), np.array(Z)
        return self.pt(A, Z, off), unit(self.pt(A, Z, off + .02) - self.pt(A, Z, off))

    def cross(self, s, ze, xe=.15, off=.006, n=8):
        """斜挎带：s=1 从她的左肩到右胯。前后两段。"""
        out = []
        for back in (False, True):
            z = np.linspace(ze, 1.386, n)
            x = s * np.interp(z, [ze, 1.386], [-xe, .080])
            a = self.ax(x, z, back)
            P = self.pt(a, z, off)
            out.append((P, unit(self.pt(a, z, off + .02) - P)))
        return out


class Limb:
    """手臂或腿的表面。手臂：v=离肩的距离；腿：v=高度。knots [(v, 左右半径, 前后半径[, 前后偏移])…]。a=0 正前、90° 朝外。"""

    def __init__(self, knots, arm=True, dy=0.0, fold=None):
        k = np.array([(*q, 0.0)[:4] if len(q) == 3 else q for q in knots], float)
        self.k, self.arm, self.dy, self.fold = k[np.argsort(k[:, 0])], arm, dy, fold

    def c(self, v):
        v = np.asarray(v, float)
        if self.arm:
            return SH + A3(0, self.dy, 0) + v[..., None] * ARM
        return np.stack([np.full(v.shape, LEGX), spl([.085, .30, .475, .885], [.012, .004, -.004, 0], v), v], -1)

    def pt(self, a, v, off=0.0):
        a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float))
        r1, r2, o = (spl(self.k[:, 0], self.k[:, i], v)[..., None] for i in (1, 2, 3))
        off = np.asarray(off, float) + (self.fold(a, v) if self.fold else 0)
        off = np.broadcast_to(off, a.shape)[..., None]
        e = OUTV if self.arm else A3(1, 0, 0)
        return self.c(v) + (r1 + off) * np.sin(a)[..., None] * e + ((r2 + off) * np.cos(a)[..., None] - o) * A3(0, -1, 0)


def body(f, sh, col, z0, z1=1.408, n=16, hem=.008, low=0.0, wf=None, k=None, bands=None, rows=None):
    """上衣的筒身。bands [(z 起, 颜色)…] 从下往上换色（条纹、拼色）。"""
    wf = wf or (lambda V: w_torso(V, low))
    zs = rows or ([1.03, 1.10, 1.17, 1.24, 1.295, 1.342, 1.376] if not f.mid else [1.10, 1.33])
    if f.mid:
        hem = 0
    zs = np.array([z0] + [z for z in ([.94] if not f.mid else []) + zs if z0 + .025 < z < z1 - .008] + [z1])
    n = f.n(n, 8)
    cuts = [z0] + [b[0] for b in (bands or [])] + [z1]
    cols = [col] + [b[1] for b in (bands or [])]
    for i, c in enumerate(cols):
        lo, hi = cuts[i], cuts[i + 1]
        q = [z for z in zs if lo + .004 < z < hi - .004]
        p = loft(sh.pt, [lo] + q + [hi], n, hem if i == 0 else 0)
        V = p.V
        a = np.arctan2(V[:, 0], -(V[:, 1] - sh.yc(V[:, 2])))
        d = np.clip(-sh.fold(a, V[:, 2]) / max(sh.f, 1e-5), 0, 1)
        kk = 1 - .16 * d - .10 * sm(.05, 0, V[:, 2] - z0)
        if hem and i == 0:
            kk[:n] = .55
        f.add(p, c, wf(V), kk * (1 if k is None else k))


ARM_M = [(-.006, .010, .014), (-.001, .028, .036), (.013, .042, .050), (.034, .050, .057), (.06, .053, .057), (.13, .049, .052), (.20, .046, .048), (.262, .044, .046), (.33, .043, .043), (.41, .038, .038), (.47, .034, .033), (.50, .032, .031)]


def sleeve(f, col, t1=.482, w=1.0, n=8, cuff=None, dy=0.0, knots_=None, k=None, wf=w_arm, folds=True, out=0.0):
    """袖子。t1 袖口位置；cuff (长度, 颜色) 另做一截袖口。返回表面函数。"""
    kn = [(t, r1 * w + out, r2 * w + out) for t, r1, r2 in (knots_ or ARM_M)]
    L = Limb(kn, True, dy, lambda a, t: .0032 * np.sin(3 * a + 40 * t) * np.exp(-((t - .262) / .055) ** 2) + .0022 * np.sin(2 * a + 60 * t) * np.exp(-((t - .44) / .04) ** 2))
    ts = [-.006, -.001, .013, .036, .12, .222, .262, .302, .40] if not f.mid else [-.004, .020, .262]
    ts = [t for t in ts if t < t1 - .02] + [t1]
    n = f.n(n, 5)
    a = np.arange(n) * TAU / n
    R = [L.pt(a, np.full(n, t), 0) for t in ts][::-1]
    if not f.mid:
        R.insert(0, L.pt(a, np.full(n, t1 - .02), -.006))
    p = rings(np.array(R), cap=(False, True))
    t = np.r_[[] if f.mid else t1 - .02, ts[::-1]]
    t = np.r_[np.repeat(t, n), ts[0]]
    kk = 1 - .10 * np.exp(-((t - .262) / .03) ** 2) * (np.r_[np.tile(np.cos(a), len(R)), 0] > .3)
    if not f.mid:
        kk[:n] = .5
    f.add(p, col, wf(t), kk * (1 if k is None else k), True)
    if folds and t1 > .3 and not f.mid:
        for q in ([(-.6, .238), (.2, .250), (.9, .243)], [(-.4, .286), (.4, .274), (1.0, .283)], [(2.4, .225), (3.0, .240), (3.7, .232)]):
            f.line(L.pt, q, .0042, lambda V: wf((V - SH) @ ARM), col, .70, 4, both=True)
    if cuff and not f.mid:
        g = lambda a, t, o: L.pt(a, t, o + .0035)
        q = [t1 - cuff[0], t1 - cuff[0] + .001, t1 + .004]
        R = [g(a, np.full(n, q[2]), -.007), g(a, np.full(n, q[2]), 0), g(a, np.full(n, q[1]), 0), g(a, np.full(n, q[0]), -.004)]
        f.add(rings(np.array(R)), cuff[1], wf(np.repeat([q[2], q[2], q[1], q[0]], n)), np.repeat([.6, 1, 1, .8], n), True)
    return L


def skin_arm(f, sk, t0=.12, w=1.0, dy=0.0, n=7):
    L = Limb([(.05, .042 * w, .046 * w), (.15, .039 * w, .043 * w), (.24, .035 * w, .036 * w), (.30, .036 * w, .035 * w), (.38, .031 * w, .029 * w), (.45, .025, .021), (.50, .0235, .0185)], True, dy)
    n = f.n(n, 5)
    a = np.arange(n) * TAU / n
    ts = [t for t in ([.19, .262, .335, .42, .502] if not f.mid else [.262, .50]) if t > t0 + .015]
    t = np.array([t0] + ts)[::-1]
    f.add(rings(np.array([L.pt(a, np.full(n, q), 0) for q in t])), sk, w_arm(np.repeat(t, n)), None, True, occ=.7)
    return L


def hands(f, sk, sc=1.0, dy=0.0):
    """手：掌、并拢微曲的四指、拇指。先按手臂垂下、掌心朝大腿搭（-Z 指尖，-X 掌心，-Y 拇指），再转到静止姿势。"""
    if f.mid:
        ps = [sweep([(0, 0, .010), (-.001, -.004, -.070), (-.018, .000, -.155)], [(.015, .021), (.016, .040), (.008, .024)], 4, up=(1, 0, 0))]
        kk = None
    else:
        ps = [sweep([(0, 0, .012), (.001, 0, -.018), (.001, .001, -.056), (-.001, .001, -.094)], [(.0165, .0220), (.0165, .0300), (.0170, .0400), (.0125, .0385)], 6, up=(1, 0, 0))]
        for y, L, r, zb in ((-.0285, .066, .0095, -.086), (-.0095, .075, .0098, -.090), (.0095, .070, .0096, -.089), (.0275, .053, .0086, -.084)):
            t = np.array([0, .50, 1.0])
            ps.append(sweep(np.stack([-.001 - .030 * t ** 1.7, y * (1 - .06 * t), zb - L * t * (1 - .10 * t)], 1), r * np.array([1.12, 1.12, .66]), 4, up=(0, 1, 0), cap=(False, True)))
        ps.append(sweep([(-.002, -.018, -.022), (-.011, -.040, -.056), (-.021, -.047, -.090)], [.0150, .0125, .0065], 4, up=(1, 0, 0), cap=(False, True)))
        for q in ps[1:]:
            if np.dot(vnormals(q)[0], q.V[0] - q.V[:4].mean(0)) < 0:
                flip(q)
        kk = np.concatenate([np.ones(len(ps[0].V))] + [np.r_[np.repeat([.82, .97, 1.0], 4), 1] for _ in range(4)] + [np.ones(len(ps[-1].V))])
    p = cat(*ps)
    zl = p.V[:, 2] * sc
    p.V = p.V * sc
    p.turn(0, -AA, 0)
    p.V += SH + ARM * (UP + FO) + A3(0, dy, 0)
    z = split_zone(sk, "skin")[0]                                 # 皮肤色数组，或 "cotton:#颜色"（手套）
    c = np.broadcast_to(tint(sk), (len(zl), 3))
    f.add(p, mix(c, tint(sk) * ([1, .84, .76] if z == "skin" else [1, 1, 1]), .7 * sm(-.12, -.165, zl)), wt(len(zl), forearm__L=.5 * sm(-.012, .010, zl), hand__L=1 - .5 * sm(-.012, .010, zl)), kk, True, occ=.35, mat=z)


TROU = [(.06, .050, .054, .004), (.10, .052, .056, .004), (.20, .053, .057, .006), (.33, .056, .061, .008), (.42, .057, .060, .002), (.48, .060, .063, 0), (.56, .064, .068, 0), (.68, .072, .078, 0), (.80, .083, .090, .002), (.85, .079, .088, .002), (.905, .060, .070, .002)]


def pants(f, sh, col, z0=.085, w=1.0, hem=1.0, knots_=None, n=9, top_=1.045, seat=True, k=None, folds=True, foot=False, cuff=None, wf=None):
    """裤子：胯部一圈 + 两条裤管。w 裤管粗细，hem 裤脚放大。返回裤管表面。"""
    kn = [(z, a * w * (1 + (hem - 1) * sm(.45, .1, z)), b * w * (1 + (hem - 1) * sm(.45, .1, z)), o) for z, a, b, o in (knots_ or TROU)]
    fo = lambda a, z: (.0040 * np.sin(2 * a + 95 * z) * np.exp(-((z - z0 - .05) / .04) ** 2) + .0030 * np.sin(3 * a + 60 * z) * np.exp(-((z - .47) / .05) ** 2)) * folds
    L = Limb(kn, False, 0, fo)
    n1 = f.n(14, 8)
    if seat:
        zs = [.772, .80, .87, .95, top_] if not f.mid else [.78, .87, top_]
        g = lambda a, z, o: sh.pt(a, z, o) * np.stack([np.interp(z, [.77, .80, .86, .93], [.74, .86, .95, 1])] * 2 + [np.ones_like(z)], -1)
        p = loft(g, zs, n1, 0, bot=True)
        f.add(p, col, w_torso(p.V, .55), 1 - .14 * sm(.86, .79, p.V[:, 2]) * (np.abs(p.V[:, 0]) < .06))
    zs = np.array([z0 + .02, z0, z0 + .03, z0 + .065, .26, .41, .47, .53, .66, .79, .90] if not f.mid else [z0, .475, .70, .88])
    zs = np.r_[zs[:3], [z for z in zs[3:] if z > z0 + .05]] if not f.mid else np.r_[zs[0], [z for z in zs[1:] if z > z0 + .05]]
    n = f.n(n, 6)
    a = np.arange(n) * TAU / n
    o = np.r_[-.007, np.zeros(len(zs) - 1)] if not f.mid else np.zeros(len(zs))
    p = rings(np.array([L.pt(a, np.full(n, z), q) for z, q in zip(zs, o)]))
    z = np.repeat(zs, n)
    kk = 1 - .12 * np.exp(-((z - .46) / .03) ** 2) * (np.tile(np.cos(a), len(zs)) < -.2) - .10 * sm(.05, .0, z - z0)
    if not f.mid:
        kk[:n] = .5
    f.add(p, col, w_leg(p.V[:, 2], foot) if wf is None else wf(p.V), kk if k is None else kk * k, True)
    if folds and z0 < .3:
        g = lambda V: w_leg(V[:, 2], foot)
        for q in ([(.9, .885), (.35, .835), (-.3, .815)], [(2.3, .50), (3.1, .485), (3.9, .497)], [(2.5, .455), (3.2, .440), (3.8, .452)], [(-.8, z0 + .065), (0, z0 + .045), (.7, z0 + .06)]):
            f.line(L.pt, q, .0046, g, col, .70, 4, both=True)
    if cuff and not f.mid:
        R = [L.pt(a, np.full(n, z), q) for z, q in ((z0 + .012, -.004), (z0 - .003, .001), (z0 - .001, .005), (z0 + cuff[0], .005), (z0 + cuff[0] + .001, .0))]
        p = rings(np.array(R))
        f.add(p, cuff[1], w_leg(p.V[:, 2], foot), None, True)
    return L


LEG_F = [(.07, .031, .037, .006), (.12, .032, .037, .007), (.20, .038, .045, .013), (.31, .050, .056, .018), (.40, .046, .050, .008), (.47, .049, .052, -.002), (.54, .053, .056, 0), (.66, .066, .070, 0), (.80, .078, .084, 0), (.90, .080, .088, 0)]
LEG_M = [(z, a * 1.06, b * 1.06, o) for z, a, b, o in LEG_F]


def legs(f, col, z0=.07, z1=.60, kn=LEG_F, off=0.0, n=8, foot=True, k=None, occ=.7):
    """光腿、长袜、紧身裤：一段腿。"""
    L = Limb(kn, False)
    zs = [z for z in ([.13, .21, .30, .39, .475, .56, .70] if not f.mid else [.13, .31, .475, .66]) if z0 + .02 < z < z1 - .02]
    zs = np.array([z0] + zs + [z1])
    n = f.n(n, 5 if z1 - z0 > .15 else 4)
    a = np.arange(n) * TAU / n
    f.add(rings(np.array([L.pt(a, np.full(n, z), off) for z in zs])), col, w_leg(np.repeat(zs, n), foot), k, True, occ=occ)
    return L


def skirt(f, sh, col, z0, rx, ry, z1=1.045, n=26, pleat=(9, .010), rows=None, m=.6, k=None, dark=.22, phase=.3):
    """裙子。rx, ry 裙摆左右、前后半径；pleat (道数, 深浅)。返回表面函数。"""
    q, amp = pleat

    def fo(a, z):
        t = np.clip((z1 - z) / (z1 - z0), 0, 1)
        w = np.cos(q * a + phase * np.sin(2 * a + 1)) if amp < .012 else np.sign(np.cos(q * a)) * np.abs(np.cos(q * a)) ** .5
        return amp * t ** .8 * w

    def fn(a, z, o=0.0):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        t = np.clip((z1 - z) / (z1 - z0), 0, 1)
        P = sh.pt(a, np.maximum(z, .90), 0)
        s, c = np.sin(a), np.cos(a)
        Q = np.stack([rx * s, -ry * c + .012, z], -1)
        u = (t ** 1.15)[..., None]
        P = P * (1 - u) + Q * u
        P[..., 2] = z
        return P + np.stack([s, -c, 0 * s], -1) * (np.asarray(o, float) + fo(a, z))[..., None]
    n = f.n(n, 12)
    zs = rows or ([z0, z0 + .06, z0 + (z1 - z0) * .4, z0 + (z1 - z0) * .62, z0 + (z1 - z0) * .82, z1] if not f.mid else [z0, z0 + (z1 - z0) * .5, z1])
    p = loft(fn, zs, n, .006, half=amp < .012, back=.03)
    V = p.V
    a = np.arctan2(V[:, 0], -V[:, 1])
    kk = 1 - dark * np.clip(-fo(a, V[:, 2]) / max(amp, 1e-4), 0, 1)
    kk[:n] = .45
    f.add(p, col, w_skirt(V, m), kk if k is None else kk * k)
    return fn


def shoes(f, col, sole="rubber:#F1ECE0", kind="shoe", h=1.0, toe=None, stripe=None, lace=None, len_=1.0, w=1.0, thick=.022):
    """鞋：鞋底一片、鞋帮一片。kind: shoe / boot / pump / zori。左脚建好再镜像。"""
    z0_, col = split_zone(col, "leather")
    sole = sole if ":" in sole else "rubber:" + sole
    x0, m = LEGX + .002, f.n(11, 6)
    a = (np.arange(m) + .5) * TAU / m
    hw = lambda y: w * spl([-.200, -.185, -.150, -.115, -.06, .0, .040, .058, .064], [.012, .028, .041, .044, .037, .031, .030, .022, .010], y)
    cy, ry = -.068, .130
    yy = cy - ry * np.cos(a) * len_
    foot = np.stack([x0 + .004 * sm(-.02, -.12, yy) + np.sign(np.sin(a)) * hw(yy / 1) * np.abs(np.sin(a)) ** .22, yy], 1)
    ctr = foot.mean(0)
    wf = lambda V: wt(len(V), foot__L=1 - sm(-.100, -.145, V[:, 1]), toe__L=sm(-.100, -.145, V[:, 1]))
    R = [np.column_stack([ctr + (foot - ctr) * q, np.full(m, z)]) for z, q in (((0, .97), (thick, 1.0), (thick + .001, .88)) if not f.mid else ((0, 1.0), (thick, 1.0)))]
    p = rings(np.array(R), cap=(True, False))
    if kind == "zori":
        p = rings(np.array(R), cap=(True, True))
    if kind == "pump":                                           # 鞋跟：脚跟一段厚、脚心抬空
        p.V[:, 2] += (p.V[:, 2] < .004) * 0.0
    if not f.mid or kind == "zori":
        f.add(p, sole, wf(p.V), None, True, occ=.4)
    ys = np.array([.060, .040, -.020, -.062, -.108, -.155, -.186, -.198]) if not f.mid else np.array([.058, .0, -.09, -.19])
    ht = {"shoe": [.052, .070, .078, .078, .064, .050, .041, .030, .010], "pump": [.050, .056, .040, .032, .030, .032, .032, .026, .010], "zori": [.030, .046, .062, .066, .055, .042, .034, .026, .008],
          "boot": [.06, .085, .100, .100, .078, .056, .046, .033, .010]}[kind]
    ht = np.interp(-ys, -np.array([.060, .046, .012, -.030, -.070, -.112, -.155, -.186, -.198]), ht) * h
    ys = ys * 1.0
    q = np.linspace(0, pi, f.n(6, 4))
    rows = []
    for y, z in zip(ys * len_, ht):
        r = hw(y / 1) * .955
        c, s = np.cos(q), np.sin(q)
        rows.append(np.stack([x0 + .004 * sm(-.02, -.12, y) + r * np.sign(c) * np.abs(c) ** .75, np.full(len(q), y), (thick - .002 if not f.mid else 0) + z * s ** .8], 1))
    p = rings(np.array(rows), closed=False)
    p = K.Piece(p.V, p.F + [tuple(range(len(q)))[::-1], tuple((len(ys) - 1) * len(q) + i for i in range(len(q)))], None, np.vstack([p.uv, np.zeros((2 * len(q), 2))]))
    if vnormals(p)[len(q) * 1 + len(q) // 2][2] < 0:
        flip(p)
    c = np.broadcast_to(tint(col, z0_), (len(p.V), 3)).copy()
    y, z = p.V[:, 1], p.V[:, 2]
    if toe:
        c = np.where((y < -.14)[:, None], tint(toe, z0_), c)
    if stripe:
        c = np.where(((np.abs(y + .035) < .012) & (z < .075))[:, None], tint(stripe, z0_), c)
    f.add(p, c, wf(p.V), None, True, occ=.5, dye=col == "dye", mat=z0_)
    if lace and not f.mid:
        for y0, z in ((-.052, .0), (-.078, .0), (-.102, .0)):
            zt = np.interp(-y0, -ys, ht) + thick
            P = np.stack([x0 + .004 + np.linspace(-.017, .017, 3), np.full(3, y0), zt - .000 + np.array([-.003, .0022, -.003])], 1)
            r, nn = ribbon(P, np.tile([0, -.4, 1.0], (3, 1)), .006, False)
            f.add(r, "cotton:" + lace, wf(r.V), None, True, nn, occ=.3)


def dot(f, fn, a, v, r, col, wf, n=6, off=.004, both=False, sq=1.0, k=None):
    """面上的一颗扣子、一个圆点。"""
    if f.mid:
        return
    c = fn(np.array([a]), np.array([v]), np.array([off]))[0]
    N = unit(fn(np.array([a]), np.array([v]), np.array([off + .02]))[0] - c)
    u = unit(np.cross([0, 0, 1], N))
    w = np.cross(N, u)
    t = np.arange(n) * TAU / n
    V = np.vstack([c + np.outer(np.cos(t) * r, u) + np.outer(np.sin(t) * r * sq, w), c + N * r * .25])
    p = K.Piece(V, [(i, (i + 1) % n, n) for i in range(n)])
    f.add(p, col if ":" in col else "plain:" + col, wf(V), k, both, np.tile(N, (n + 1, 1)) * .8 + unit(V - c + N * r) * .2)


def flower(f, fn, a, v, r, col, heart, wf, turn=0.0, off=.0032, petals=5):
    """一朵平涂小花：花瓣各一片。"""
    c = fn(np.array([a]), np.array([v]), np.array([off]))[0]
    N = unit(fn(np.array([a]), np.array([v]), np.array([off + .02]))[0] - c)
    u = unit(np.cross([0, 0, 1], N))
    w = np.cross(N, u)
    V, F = [], []
    for i in range(petals):
        t = turn + i * TAU / petals
        for q, rr in ((0, 0.08), (-.52, .72), (0, 1.0), (.52, .72)):
            V.append(c + r * rr * (math.cos(t + q) * u + math.sin(t + q) * w))
        F.append((4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3))
    V = np.array(V)
    f.add(K.Piece(V, F), col if ":" in col else "paper:" + col, wf(V), np.tile([.80, 1, 1.04, 1], petals), False, np.tile(N, (len(V), 1)))
    dot(f, fn, a, v, r * .24, heart, wf, 5, off + .0008)


def collar(f, sh, col, drop=.040, point=.028, gap=.10, r=.0, stand=.030, dye=None, back=.012, wide=.0, out=.009):
    """翻领：一圈立起来再翻下。两片，前面开口，领尖往下。"""
    m = f.n(9, 4)
    for s in (1, -1):
        u = np.linspace(gap, pi, m)
        d = back + (drop - back) * sm(1.35, .35, u) + point * np.exp(-((u - gap - .16) / .26) ** 2)
        z0 = 1.400 + .010 * (1 - np.cos(u)) / 2
        cy = sh.yc(1.40) + .012
        g = lambda rr, z: np.stack([s * rr * np.sin(u) * 1.02, cy - rr * np.cos(u), z], 1)
        rows = [sh.pt(s * (u + (.10 + wide) * np.exp(-((u - gap) / .3) ** 2)), np.maximum(z0 - d, 1.29), out), sh.pt(s * u, z0 - d * .45, out + .003), g(.060 + r, z0 + stand), g(.054 + r, z0 + stand * .9), g(.051 + r, z0 - .012)]
        k = [.92, 1, 1.02, .8, .6]
        if f.mid:
            rows, k = rows[::2], k[::2]
        p = rings(np.array(rows), closed=False)
        p = p if s > 0 else flip(p)
        f.add(p, col, w_torso(p.V), np.repeat(k, m), occ=.5, dye=dye)


def stand_collar(f, sh, col, h=.040, r=.004, gap=.05, dye=None, k=1.0, n=12):
    """立领。"""
    n = f.n(n, 6)
    u = np.linspace(gap, TAU - gap, n + 1)
    cy = sh.yc(1.40) + .012
    z0 = 1.392
    g = lambda rr, z: np.stack([rr * np.sin(u) * 1.02, cy - rr * np.cos(u), np.full(len(u), z) + .006 * (1 - np.cos(u)) / 2], 1)
    R, q = [g(.060 + r, z0 - .012), g(.056 + r, z0 + h), g(.052 + r, z0 + h), g(.050 + r, z0)], [.95, 1.04, .8, .55]
    if f.mid:
        R, q = R[:2], q[:2]
    p = rings(np.array(R), closed=False)
    f.add(p, col, w_torso(p.V), np.repeat(q, n + 1) * k, occ=.5, dye=dye)


def neck(f, sk, sex="M", dy=0.0, H=None):
    r = dict(M=.0520, F=.0435, K=.044)[sex]
    n = f.n(12, 5)
    s = H.shift if H is not None else A3(0, 0, 0)
    P = [A3(0, .016 + dy * .85, 1.355), A3(0, .017 + dy * .95, 1.395), A3(0, .010, 1.430) + s * [1, .95, .9], A3(0, .000, 1.478) + s]
    p = sweep(P if not f.mid else [P[0], P[2], P[3]], [r * 1.12, r * 1.02, r * .98, r * 1.02] if not f.mid else [r * 1.1, r, r], n, cap=(False, False))
    if np.dot(vnormals(p)[0], p.V[0] - p.V[:n].mean(0)) < 0:
        flip(p)
    z = p.V[:, 2] - p.V[:, 2].min()
    z = 1.355 + z * (1.478 - 1.355) / z.max()
    f.add(p, tint(sk) * [.94, .88, .86], wt(len(z), chest=1 - sm(1.37, 1.41, z), neck=sm(1.37, 1.41, z) * (1 - sm(1.42, 1.465, z)), head=sm(1.42, 1.465, z)), occ=.6)


def vneck(f, sh, sk, z0=1.27, a=.42, col=None, off=.003):
    """领口露出的一块（皮肤或里面的衬衫）：下尖上宽。"""
    z = np.linspace(z0, 1.402, f.n(5, 3))
    g = a * sm(z0 - .02, 1.40, z) + .015
    p = f.patch(sh.pt, z, -g, g, f.n(3, 1), off, False)
    f.add(p, col or tint(sk) * [.97, .92, .90], w_torso(p.V), occ=.5)
    return z, g


def lapel(f, sh, zb, col, a=.50, w=.42, off=.009, dye=None, k=1.04):
    """西装领：沿 V 口外侧的两片驳头。"""
    z = np.array([zb - .004, zb + .05, zb + .11, 1.315, 1.345, 1.392]) if not f.mid else np.array([zb, 1.30, 1.392])
    g = a * sm(zb - .03, 1.40, z) + .02
    ww = w * np.interp(z, [zb, zb + .06, 1.315, 1.345, 1.392], [.10, .55, 1.0, .72, .75])
    p = f.patch(sh.pt, z, g, g + ww, 1, off)
    f.add(p, col, w_torso(p.V), k, True, occ=.4, dye=dye)
    if not f.mid:
        f.line(sh.pt, [(g[3] + .06, 1.322), (g[3] + ww[3] * .98, 1.330)], .0030, w_torso, col if isinstance(col, str) else "dye", .55, 3, off + .0025, True)
    return z, g


def strap(f, P, N, w, col, wf=w_torso, k=None, both=False, **kw):
    p, nn = ribbon(P, N, w, False)
    f.add(p, col, wf(p.V), k, both, nn, occ=.5, **kw)


def pack(f, sh, c, s, col, dk, wt_="chest", strapx=.095, sw=.034, zl=1.14, lid=None):
    """双肩包：包身、盖、前袋、两条肩带。"""
    c, s = A3(*c), A3(*s)
    c[1] += sh.yc(c[2])
    p = rbox(c, s, .030, (.04, 0, 0), .90, f.mid)
    f.add(p, col, wt_, np.where(p.V[:, 2] < c[2] - s[2] * .3, .86, 1))
    if not f.mid:
        f.add(rbox(c + [0, s[1] * .5 + .012, -s[2] * .20], (s[0] * .74, .045, s[2] * .42), .016, (.04, 0, 0), mid=True), dk, wt_)
        f.add(rbox(c + [0, .004, s[2] * .5 - .012], (s[0] * .96, s[1] * 1.04, .055), .022, (.10, 0, 0)), lid or dk, wt_)
        P, N = sh.over(strapx + .012, strapx, zl, 1.20, .007, 6)
        strap(f, P, N, sw, dk, both=True)
    else:
        P, N = sh.over(strapx + .012, strapx, zl, 1.28, .008, 3)
        strap(f, P, N, sw, dk, both=True)


def folds_top(f, sh, col="dye", k=.72, low=0.0):
    """上衣的几笔衣纹：腋下斜褶、胸侧、腰间、后背。"""
    g = lambda V: w_torso(V, low)
    for q, w in (([(1.02, 1.262), (.82, 1.222), (.70, 1.17)], .0052), ([(1.16, 1.225), (1.02, 1.175), (.96, 1.12)], .0044), ([(.95, 1.035), (.62, 1.050), (.35, 1.040)], .0046), ([(1.25, 1.075), (.95, 1.085), (.72, 1.075)], .0038),
                 ([(2.05, 1.262), (2.25, 1.215), (2.42, 1.15)], .0052), ([(1.95, 1.060), (2.35, 1.045), (2.75, 1.055)], .0046)):
        f.line(sh.pt, q, w, g, col, k, 4, both=True)


def hat(f, H, prof, col, n=16, ks=None, bone="head", split=None, tilt=(0, 0), dye=None, egg=0.0):
    """帽子：prof [(比头面往外多少, 离帽口线多高)…]，先里后外、再往上；帽口线在 v=.70。split 把剖面切成几段分别上色。"""
    n = f.n(min(n, 16), 7)
    a = (np.arange(n) + .5) * TAU / n
    z0 = H.z(.725)
    if f.mid:                                                     # 剖面隔一点取一点
        keep = sorted({0, len(prof) - 1} | {i for i in range(len(prof)) if i % 2 == 1 or any(i in s[:2] for s in split or [])})
        split = [(keep.index(l), keep.index(h), c) for l, h, c in split] if split else None
        prof, ks = [prof[i] for i in keep], [ks[i] for i in keep] if ks else None

    def ring(o, dz):
        g = f.n(1, 1.07)                                         # 边数少，弦往里缩，补回来
        r = max(H.W + o, .003) * g
        rr = max((H.F + H.B) / 2 * .98 + o, .003) * g
        return np.stack([r * np.sin(a), -rr * np.cos(a) * (1 + egg * np.maximum(np.cos(a), 0)) + .002 + tilt[0] * 0, z0 + dz + tilt[1] * np.cos(a) * max(o + .02, 0)], 1)
    segs = split or [(0, len(prof), col)]
    for i, (lo, hi, c) in enumerate(segs):
        R = np.array([ring(*prof[j]) for j in range(lo, min(hi + 1, len(prof)))])
        last = hi >= len(prof) - 1
        p = rings(R, cap=(False, last))
        k = np.ones(len(p.V))
        if ks is not None:
            k = np.r_[np.repeat(np.array(ks[lo:min(hi + 1, len(prof))], float), n), [ks[-1]] * last]
        f.add(K.Piece(H.place(p.V), p.F, None, p.uv), c, bone, k, occ=.6, dye=dye)
    return ring


def visor(f, H, col, L=.070, w=.92, drop=.020, z=.725, off=.012, dk=.7, dye=None):
    """帽檐：往前伸的一片月牙。"""
    m, r = f.n(7, 4), f.n(3, 2)
    s, t = np.linspace(-1, 1, m), np.linspace(0, 1, r)
    P = []
    for q in t:
        a = s * D(74)
        base = np.stack([(H.W + off) * np.sin(a), -(H.F + off) * np.cos(a), np.full(m, H.z(z))], 1)
        ext = L * q * (1 - np.abs(s) ** 2.6 * .92)
        P.append(base + np.stack([np.sin(a) * ext * .25 * w, -ext, -drop * q * (1 - .2 * s * s) + .008 * (1 - s * s) * (1 - q * .4)], 1))
    p = slab(np.array(P)[::-1], .0035, not f.mid)
    if p.V[:m * r].size and vnormals(rings(np.array(P)[::-1], closed=False))[m // 2][2] < 0:
        p = slab(np.array(P), .0035, not f.mid)
    f.add(K.Piece(H.place(p.V), p.F, None, p.uv), col, "head", np.r_[np.ones(m * r), np.full(m * r, dk)], occ=.4, dye=dye)


def glasses(f, H, col="#3A3432", r=(.0205, .0160)):
    if f.mid:
        return
    y, z, ex = -H.F * .985 - .004, H.z(.468), .0335
    t = np.arange(10) * TAU / 10
    for th, dy, flip_ in ((.0026, 0, False), (.0026, .0012, True)):
        o = np.stack([ex + (r[0] + th) * np.sin(t), np.full(10, y + dy) + .010 * np.sin(t) ** 2 * (np.sin(t) > 0), z + (r[1] + th) * np.cos(t)], 1)
        i = np.stack([ex + r[0] * np.sin(t), np.full(10, y + dy) + .010 * np.sin(t) ** 2 * (np.sin(t) > 0), z + r[1] * np.cos(t)], 1)
        p = rings(np.array([o, i]))
        N = np.tile([0, -1.0 if not flip_ else 1.0, 0], (20, 1))
        if (vnormals(p)[0][1] > 0) != flip_:
            flip(p)
        f.add(K.Piece(H.place(p.V), p.F, None, p.uv), "metal:" + col, "head", None, True, N, occ=0)
    for P, N, w in (([(-.013, y, z + .004), (0, y - .002, z + .006), (.013, y, z + .004)], (0, -1, .2), .0032), ([(ex + r[0], y + .010, z + .004), (H.W + .004, -.045, z + .004), (H.W + .005, .012, z)], (1, -.2, 0), .0036)):
        p, nn = ribbon(P, np.tile(np.array(N, float), (3, 1)), w, False)
        f.add(K.Piece(H.place(p.V), p.F, None, p.uv), "metal:" + col, "head", None, P[0][0] > 0, nn, occ=0)


# ============================================================================ 十八个人
BLACK, DKBR, BROWN, WHITEH = ("#3B302D", "#241D1D", "#6A564C"), ("#4A362C", "#2D211C", "#7F624E"), ("#6E4B34", "#452E21", "#A47A55"), ("#C9C5BC", "#96928C", "#EDEAE2")
under = lambda v0: (lambda f, v: (v > v0) | ((v > .52) & (f > D(75))) | ((v > .30) & (f > D(125))))      # 头上看不见的面


def both_sides(f, make, col, wf, **kw):
    """make(s) 给出一侧的片，s=±1；负的一侧翻面。"""
    for s in (1, -1):
        p = make(s)
        f.add(p if s > 0 else flip(p), col, wf(p.V), **kw)


def ring_strap(f, fn, v, w, col, wf, off=.004, n=19, k=None, span=(0, TAU), **kw):
    """绕身一圈（或一段）的带子。"""
    a = np.linspace(*span, f.n(n, max(5, n // 2)))
    P = fn(a, np.full(len(a), v), np.full(len(a), off))
    p, nn = ribbon(P, fn(a, np.full(len(a), v), np.full(len(a), off + .025)) - P, w, False)
    f.add(p, col, wf(p.V), k, nrm=nn, **kw)


def StudentF(f):
    """水手服、百褶裙、双肩书包、齐肩短发。"""
    H = Head(W=.0785, cheek=.002, nose=(.0110, .0082), jaw=-.03)
    sk = face(f, H, "fair", (.0162, .0104, .0056, .0080, .06), "#4E3527", (.0042, .0240, .10, "#4A3830"), (.0140, .0026, "#B4574F"), "#DE8E84", .75, 1.15, ears=False, hide=under(.86))
    neck(f, sk, "F")
    sh = Shape("F", 1.0, .012, .45, seed=1)
    shell(f, H, [(0, .90), (40, .88), (54, .80), (62, .30), (68, -.12), (100, -.20), (180, -.24)], BLACK, .015, rows=f.n(7, 4), n=f.n(20, 9), inner=True, wave=.12, tuck=.06)
    bangs(f, H, [(-50, -44, .56), (-30, -27, .615), (-10, -10, .600), (10, 7, .625), (28, 25, .600), (50, 43, .555)], BLACK, .034)
    for s in (1, -1):
        lock(f, H, [(s * 50, .94, .010), (s * 60, .60, .016), (s * 62, .22, .013), (s * 58, -.12, .007)], .034, BLACK, tuck=.04, keep=True)
    f.z, WH = "cotton", "#F4F1E8"
    body(f, sh, WH, .925, low=.2)
    folds_top(f, sh, WH, .80, .2)
    vneck(f, sh, sk, 1.285, .36)
    # 水手领：前面两片收到胸口，后面一大块方的；白条压边
    f.z = "wool"
    z = np.array([1.262, 1.300, 1.340, 1.372, 1.398])
    both_sides(f, lambda s: f.patch(sh.pt, z, s * np.array([.03, .14, .26, .36, .44]), s * np.array([.20, .62, 1.02, 1.32, 1.50]), 2, .010), "dye", w_torso, k=.98)
    for s in (1, -1):
        f.line(sh.pt, [(s * .17, 1.268), (s * .55, 1.305), (s * .92, 1.342), (s * 1.2, 1.37)], .0045, w_torso, "#FBF8F0", 1.0, 5, .0135)
    b = np.array([.80, .82, .86, .98, 1.30, 1.66])
    k = slice(None, None, f.n(1, 3))
    p = f.patch(sh.pt, np.array([1.215, 1.26, 1.31, 1.35, 1.378, 1.400])[k], (pi - b)[k], (pi + b)[k], f.n(4, 3), .011)
    f.add(p, "dye", w_torso(p.V))
    f.line(sh.pt, [(pi - .74, 1.30), (pi - .70, 1.232), (pi, 1.228), (pi + .70, 1.232), (pi + .74, 1.30)], .0045, w_torso, "#FBF8F0", 1.0, 9, .0145)
    for s in (1, -1):                                            # 领巾
        P, N = on(sh.pt, [(s * .02, 1.262), (s * .10, 1.21), (s * .16, 1.135)], 4, .013)
        p, nn = ribbon(P, N, np.array([.014, .030, .036, .022]), False)
        f.add(p, "shell:#C9473E", w_torso(p.V), np.repeat([.8, 1, 1.05, .95], 2), nrm=nn)
    if not f.mid:
        f.add(ball(sh.pt(np.array([0.]), np.array([1.262]), .014)[0], (.014, .010, .013), 6, 3), "shell:#B93D35", "chest")
    f.z = "cotton"
    sleeve(f, WH, .30, .92, cuff=(.030, "wool:dye"), folds=False, out=.004)
    skin_arm(f, sk, .27, .92)
    hands(f, sk, .93)
    f.z = "wool"
    skirt(f, sh, "dye", .545, .232, .205, 1.035, f.n(32, 10), (16, .012), [.545, .60, .72, .84, .95, 1.035] if not f.mid else None, .3, dark=.32)
    legs(f, sk, .33, .64)
    legs(f, "knit:#2F3646", .075, .345, off=.0035)
    if not f.mid:
        f.add(rings(np.array([Limb(LEG_F, False).pt(np.arange(8) * TAU / 8, np.full(8, z), o) for z, o in ((.335, .005), (.352, .0055), (.353, .001))])), "knit:#2F3646", w_leg(np.repeat([.335, .352, .353], 8)), 1.1, True)
    shoes(f, "leather:#5A3A2A", "#33241E")
    pack(f, sh, (0, .205, 1.165), (.285, .135, .360), "canvas:#4A5268", "canvas:#39405A")
    if not f.mid:
        f.add(ball((.115, .285, 1.02), (.020, .018, .022), 7, 4), "towel:#EFC24E", "chest")
    return dict(h=1.58, tint="#34466A", tints="#34466A,#3B3F48,#5B3A48,#2F5A58", walk="walkF", idle="idle")


def StudentM(f):
    """黑色立领校服、金扣、斜挎运动包、偏分碎发。"""
    H = Head(W=.0785, jaw=.02, nose=(.0130, .0088), brow=.0006)
    sk = face(f, H, "mid", (.0150, .0086, .0046, .0072, .03), "#3E2A20", (.0056, .0265, .08, "#2E2320"), (.0160, .0012, "#A25A4C"), blush=.35, hide=under(.84))
    neck(f, sk, "M")
    shell(f, H, SHORT, BLACK, lambda a, t: .016 + .006 * np.sin(5 * a), rows=f.n(6, 4), n=f.n(18, 9))
    bangs(f, H, [(-35, -52, .60, .036), (-15, -30, .625, .040), (5, -8, .60, .040), (20, 14, .64, .038), (35, 34, .605, .036), (50, 52, .60, .032)], BLACK, .036, .016)
    for a, b, v in ((-90, -96, .50), (92, 98, .50), (-130, -126, .24), (135, 130, .24), (165, 172, .20), (-165, -170, .18), (-60, -72, .55), (62, 74, .55)):
        lock(f, H, [(a * .8, .97, .012), (a, .72, .024), (b, v, .013)], .046, BLACK)
    sh = Shape("M", .97, .014, .60, seed=2, fold=.003)
    wl = lambda V: w_torso(V, .45)
    f.z = "wool"
    body(f, sh, "dye", .845, low=.45)
    folds_top(f, sh, "dye", .68, .45)
    f.line(sh.pt, [(.05, 1.385), (.05, 1.1), (.05, .86)], .0040, wl, "dye", .55, 6)
    for i in range(5):
        dot(f, sh.pt, 0.0, 1.345 - i * .098, .0088, "metal:#D9B04A", wl, 7)
    f.line(sh.pt, [(.42, 1.255), (.62, 1.262), (.80, 1.258)], .0036, w_torso, "dye", .55, 3)
    stand_collar(f, sh, "dye", .040, .004)
    if not f.mid:
        stand_collar(f, sh, "cotton:#F4F0E6", .044, .0005, .06, n=10)
    sleeve(f, "dye", .487, 1.0)
    for v in (.450, .465):
        dot(f, Limb([(t, a + .002, b + .002) for t, a, b in ARM_M]).pt, 2.2, v, .0058, "metal:#D9B04A", lambda V: w_arm((V - SH) @ ARM), 5, both=True)
    hands(f, sk, 1.0)
    pants(f, Shape("M", .97, .010, .3), "#33363F", .075)
    shoes(f, "canvas:#EDE9DF", "#F7F4EC", stripe="#7F8C9C", lace="#FFFFFF")
    for P, N in sh.cross(-1, 1.00, .165, .008, f.n(8, 4)):       # 右肩到左胯
        strap(f, P, N, .034, "canvas:#46566E")
    f.add(rbox((.085, .195, .945), (.36, .135, .215), .032, (0, 0, .30), 1.0, f.mid), "shell:#EEF0EE", "hips")
    if not f.mid:
        f.add(rbox((.108, .262, .935), (.22, .022, .13), .010, (0, 0, .30), mid=True), "shell:#46566E", "hips")
        f.add(rbox((.085, .195, 1.052), (.34, .110, .020), .008, (0, 0, .30), mid=True), "shell:#46566E", "hips")
    return dict(h=1.70, tint="#2F333D", tints="#2F333D,#34415A,#4B4F57", walk="walk", idle="idlePhone")


def Kid(f):
    """小学生：黄帽、红色双肩书包、短裤、白袜。头大一圈。"""
    H = Head(W=.0830, F=.0960, B=.0980, H=.222, jaw=.03, cheek=.0045, nose=(.0085, .0080), lips=.8, chin=-.002, sc=1.36)
    sk = face(f, H, "fair", (.0170, .0118, .0066, .0090, .0), "#4A3226", (.0040, .0215, .05, "#4A3930"), (.0135, .0034, "#B5574C"), blush=1.0, lash=.9, hide=under(.80))
    neck(f, sk, "K")
    DK = ("#40312B", "#281E1B", "#6B5346")
    shell(f, H, [(0, .80), (25, .80), (45, .76), (60, .66), (72, .42), (82, .44), (92, .52), (106, .50), (118, .28), (140, .10), (180, .08)], DK, .013, .82 if not f.mid else .80, f.n(5, 3), f.n(18, 9))
    bangs(f, H, [(-44, -42, .56), (-24, -22, .60), (-4, -4, .58), (16, 14, .605), (38, 34, .57)], DK, .036, .011, .80)
    Y = "cotton:#F2C540"
    prof = [(.012, -.012), (.045, -.022), (.048, -.018), (.019, .004), (.022, .030), (.018, .055), (-.006, .078), (-.040, .090), (-.075, .092)]
    hat(f, H, prof, Y, 18, [.6, .7, 1, .92, 1, 1.02, 1.04, 1.05, 1.05])
    if not f.mid:
        hat(f, H, [(.0215, .004), (.0235, .016), (.0225, .017)], "cotton:#4A5B76", 18)
        for s in (1, -1):                                        # 帽绳
            P = np.array([H.skull(D(s * 78), .56, .012), H.skull(D(s * 70), .22, .004), H.skull(D(s * 40), .02, .004), H.skull(0, -.0, .004)])
            p, nn = ribbon(P, H.nrm(P), .005, False)
            f.add(K.Piece(H.place(p.V), p.F, None, p.uv), "cotton:#F7F3EA", "head", nrm=nn, occ=.2)
    f.z = "knit"
    sh = Shape("M", .90, .014, .85, belly=.012, seed=3, fold=.003)
    body(f, sh, "dye", .90, low=.4)
    folds_top(f, sh, "dye", .78, .4)
    vneck(f, sh, sk, 1.33, .30)
    collar(f, sh, "cotton:#FBF8F0", .040, .022, .12, -.004)
    f.line(sh.pt, [(0, 1.33), (0, 1.27), (0, 1.22)], .012, w_torso, "dye", .94, 3)
    for z in (1.30, 1.255):
        dot(f, sh.pt, 0, z, .0062, "#FFFFFF", w_torso, 6)
    sleeve(f, "dye", .205, .98, out=.005, cuff=(.018, "cotton:#FBF8F0"), folds=False)
    skin_arm(f, sk, .17, .96)
    hands(f, sk, .95)
    SHT = [(z, a + .012, b + .012, o) for z, a, b, o in TROU]
    pants(f, Shape("M", .88, .006, .6, belly=.004), "work:#3F5272", .555, 1.0, 1.0, SHT, folds=False, cuff=(.022, "work:#4B6084"))
    legs(f, sk, .20, .62, [(z, a * .98, b * .98, o) for z, a, b, o in LEG_F])
    legs(f, "knit:#F6F2E8", .075, .215, LEG_F, .004)
    shoes(f, "canvas:#C9483C", "#F5F1E8", stripe="#F5F1E8", lace="#F5F1E8", h=1.05)
    R, RD = "leather:#B93A34", "leather:#9C2D2B"
    f.add(rbox((0, .205, 1.200), (.300, .165, .330), .030, (.02, 0, 0), 1.0, f.mid), R, "chest")
    P, N = sh.over(.105, .092, 1.14, 1.24, .007, f.n(6, 3))
    strap(f, P, N, .036, RD, both=True)
    if not f.mid:                                                 # 大翻盖和两道扣带
        f.add(rbox((0, .222, 1.285), (.312, .165, .185), .028, (.02, 0, 0)), "leather:#C44339", "chest")
        for s in (1, -1):
            f.add(rbox((s * .085, .306, 1.165), (.022, .008, .110), .004, (.02, 0, 0), mid=True), RD, "chest")
        f.add(rbox((0, .310, 1.118), (.030, .010, .022), .004, mid=True), "metal:#E3C15A", "chest")
        f.add(rbox((.158, .20, 1.15), (.012, .060, .085), .005, mid=True), "canvas:#F2C540", "chest")
    return dict(h=1.22, tint="#86B3C8", tints="#86B3C8,#E9E2D0,#D98A72,#9DB884", walk="walkKid", idle="idle")


def tie(f, sh, col, z0=1.03):
    P, N = on(sh.pt, [(0, z) for z in np.r_[np.linspace(1.372, z0 + .035, 5), z0]], 6, .0085)
    p, nn = ribbon(P, N, np.array([.018, .026, .034, .042, .046, .006]), False)
    f.add(p, col, w_torso(p.V), np.repeat([.8, .95, 1, 1, 1.04, 1.04], 2), nrm=nn)
    c = sh.pt(np.array([0.]), np.array([1.382]), .012)[0]
    f.add(sweep([c + [0, 0, .016], c, c - [0, 0, .018]], [(.011, .017), (.010, .015), (.008, .010)], f.n(6, 4)), col, "chest", .92)


def belt(f, sh, col="leather:#3A2E28", z=1.040, buckle="metal:#C9B47A", off=.004):
    p = loft(lambda a, z_, o: sh.pt(a, z_, off + o), [z - .017, z + .017], f.n(20, 10), .004)
    f.add(p, col, w_torso(p.V))
    if buckle and not f.mid:
        c = sh.pt(np.array([0.]), np.array([z]), off + .003)[0]
        f.add(rbox(c, (.036, .006, .032), .002, mid=True), buckle, w_torso(np.tile(c, (10, 1))))


def OfficeM(f):
    """上班族：衬衫、领带、西裤、眼镜，三七分。公文包另成一件。"""
    H = Head(W=.0790, jaw=.05, nose=(.0140, .0092), brow=.0010, chin=.001)
    sk = face(f, H, "mid", (.0142, .0074, .0042, .0068, .0), "#3A271E", (.0058, .0260, .02, "#30251F"), (.0165, .0008, "#9C5548"), blush=.30, stub=.35, hide=under(.84))
    neck(f, sk, "M")
    C = ("#3C312C", "#262020", "#6C594E")
    shell(f, H, SHORT, C, .013, rows=f.n(6, 4), n=f.n(18, 9))
    bangs(f, H, [(28, 44, .76, .040), (24, 18, .815, .044), (22, -8, .80, .046), (20, -32, .765, .046), (16, -56, .70, .042)], C, .044, .017, .955)
    for a, v in ((-78, .47), (78, .47), (-112, .36), (112, .36), (-150, .16), (150, .16), (180, .15)):
        lock(f, H, [(a * .9, .96, .010), (a, .70, .017), (a, v, .006)], .050, C, 5)
    glasses(f, H)
    f.z = "cotton"
    sh = Shape("M", 1.0, .012, .50, belly=.010, seed=4, fold=.005)
    body(f, sh, "dye", 1.005)
    folds_top(f, sh)
    f.line(sh.pt, [(.06, 1.38), (.06, 1.2), (.06, 1.05)], .0030, w_torso, "dye", .80, 5)
    vneck(f, sh, sk, 1.36, .20)
    tie(f, sh, "wool:#8A3440")
    if not f.mid:                                                 # 领带斜条
        for z in (1.30, 1.24, 1.18, 1.12, 1.07):
            h = np.interp(z, [1.03, 1.37], [.17, .075])
            P = sh.pt(np.array([-h, 0, h]), np.array([z - .009, z, z + .009]), .0102)
            p, nn = ribbon(P, np.tile([0, -1., 0], (3, 1)), .0055, False)
            f.add(p, "wool:#D8B9A0", w_torso(p.V), nrm=nn)
    collar(f, sh, "dye", .044, .030, .10)
    f.line(sh.pt, [(.45, 1.235), (.62, 1.238), (.80, 1.235)], .0032, w_torso, "dye", .76, 3)
    q = f.patch(sh.pt, [1.165, 1.20, 1.235], .46, .80, 1, .003)
    f.add(q, "dye", w_torso(q.V), .97)
    sleeve(f, "dye", .480, 1.0, cuff=(.045, "dye"))
    hands(f, sk, 1.0)
    f.z = "wool"
    pants(f, Shape("M", .95, .008, .35, belly=.006), "#4A505C", .070)
    belt(f, sh, z=1.030)
    f.line(Limb(TROU, False).pt, [(0, .80), (0, .5), (0, .13)], .0034, lambda V: w_leg(V[:, 2], False), "#4A505C", 1.22, 7, .0035, True)
    shoes(f, "leather:#2E2826", "#1F1B1A", h=.95, lace="#1F1B1A")
    if not f.mid:                                                 # 手表
        f.add(sweep([SH + ARM * .488, SH + ARM * .500], [.0275, .0275], 8, cap=(False, False)), "leather:#3A3432", wt(16, forearm__L=1), occ=.3)
        p = ball(SH + ARM * .494 + OUTV * .027, (.006, .013, .013), 7, 3, (0, -AA, 0))
        f.add(p, "metal:#E8E4DA", wt(len(p.V), forearm__L=1), occ=.2)
    return dict(h=1.73, tint="#E9EEF1", tints="#E9EEF1,#BFD0DF,#E9D9D3,#D6DBCF", walk="walkBag", idle="idle")


def OfficeF(f):
    """通勤女士：西装外套、及膝裙、低发髻、肩背托特包。"""
    H = Head(W=.0770, jaw=-.05, nose=(.0120, .0080), cheek=.001)
    sk = face(f, H, "fair", (.0158, .0088, .0048, .0074, .08), "#4A3022", (.0042, .0265, .12, "#4B3830"), (.0145, .0024, "#B0453F"), "#D8655E", .55, 1.25, hide=under(.86))
    neck(f, sk, "F")
    C = ("#57402F", "#35261D", "#8D6C50")
    shell(f, H, TIED, C, .012, rows=f.n(6, 4), n=f.n(20, 10), wave=.06)
    bangs(f, H, [(14, 46, .60, .040), (18, 60, .40, .036), (10, -20, .74, .046), (8, -42, .62, .044), (4, -62, .42, .034)], C, .040, .014, .965)
    for a in (-120, -160, 160, 120):
        lock(f, H, [(a * .85, .95, .010), (a, .62, .018), (180 + (a - 180) * .25 if a > 0 else -180 + (a + 180) * .25, .24, .012)], .060, C, 5)
    tail(f, H, [(0, .082, H.z(.26)), (0, .118, H.z(.25)), (0, .146, H.z(.20)), (0, .140, H.z(.10))], [.018, .040, .040, .014], C, 6, 8, flat=1.0)
    f.z = "wool"
    sh = Shape("F", 1.0, .016, .25, seed=5, fold=.003)
    wl = lambda V: w_torso(V, .4)
    body(f, sh, "dye", .865, low=.40)
    folds_top(f, sh, "dye", .70, .4)
    vneck(f, sh, sk, 1.135, .50, "shell:#F6F2EA", .0045)
    vneck(f, sh, sk, 1.315, .36, None, .0065)
    lapel(f, sh, 1.12, "dye", .50, .44)
    stand_collar(f, sh, "dye", .030, .007, .42, k=1.02, n=12)
    f.line(sh.pt, [(.02, 1.115), (.05, 1.0), (.16, .872)], .0044, wl, "dye", .52, 5)
    for zz in (1.095, 1.035):
        dot(f, sh.pt, .06, zz, .0085, "leather:#3B3634", wl, 6)
    f.line(sh.pt, [(.36, .985), (.62, .990), (.90, .985)], .0070, wl, "dye", .62, 3, both=True)
    sleeve(f, "dye", .478, .92, out=.002)
    if not f.mid:
        a = np.arange(9) * TAU / 9
        L = Limb([(t, q * .92, r * .92) for t, q, r in ARM_M])
        f.add(rings(np.array([L.pt(a, np.full(9, .488), -.002), L.pt(a, np.full(9, .46), -.002)])), "cotton:#F6F2EA", wt(18, forearm__L=1), None, True, occ=.4)
    hands(f, sk, .92)
    skirt(f, sh, "dye", .515, .186, .160, 1.03, f.n(24, 12), (3, .003), m=.35, k=.96)
    legs(f, tint(sk) * [.80, .68, .62], .07, .60)
    shoes(f, "leather:#2F2A2B", "#231F20", "pump")
    # 托特包：挂左肩，贴在胯后外侧
    p = rbox((.176, .152, .955), (.085, .310, .270), .018, (0, .03, .80), 1.06, f.mid)
    f.add(p, "canvas:#D9C3A0", wt(len(p.V), hips=1))
    if not f.mid:                                                 # 皮底、小挂牌
        f.add(rbox((.176, .152, .848), (.089, .314, .060), .016, (0, .03, .80)), "leather:#A5764C", "hips")
        f.add(rbox((.243, .125, .985), (.006, .030, .044), .003, (0, .03, .80), mid=True), "leather:#8A5B38", "hips")
    for dy in (-.045, .045) if not f.mid else (0,):
        P = [A3(.205, .183, 1.088) + A3(-.72, .70, 0) * dy * 1.7, A3(.200, .130, 1.24) + A3(-.5, .60, 0) * dy, A3(.172, .062, 1.345) + A3(-.2, .4, 0) * dy, A3(.132, .016, 1.380) + A3(0, .3, 0) * dy,
             A3(.110, .070, 1.352) + A3(0, .3, 0) * dy, A3(.120, .125, 1.23) + A3(-.4, .5, 0) * dy, A3(.147, .121, 1.088) + A3(-.72, .70, 0) * dy * 1.7]
        N = [(.7, .7, .1), (.8, .5, .3), (.7, .2, .7), (0, 0, 1), (-.1, .8, .6), (0, 1, .1), (-.4, .9, 0)]
        strap(f, P, np.array(N, float), .017, "leather:#A5764C", lambda V: wt(len(V), hips=1 - sm(1.05, 1.30, V[:, 2]), clavicle__L=sm(1.05, 1.30, V[:, 2])))
    return dict(h=1.62, tint="#5C6780", tints="#5C6780,#4A4A50,#A08A72,#7A5560", walk="walkF", idle="idlePhone")


def cardigan(f, sw, zs, g, col, rib, low=.45, n=18):
    """敞开的外套：绕背一整片，前面空着 ±g。"""
    m = f.n(n, 9)
    a = lambda q: np.linspace(q, TAU - q, m + 1)
    P = [sw.pt(a(q), np.full(m + 1, z), 0) for z, q in zip(zs, g)]
    P.insert(0, sw.pt(a(g[0]), np.full(m + 1, zs[0] + .02), -.008))
    p = rings(np.array(P), closed=False)
    wl = lambda V: w_torso(V, low)
    f.add(p, col, wl(p.V), np.repeat(np.r_[.5, .90, np.ones(len(zs) - 1)], m + 1))
    both_sides(f, lambda s: f.patch(sw.pt, zs, s * (g - .02), s * (g + .15), 1, .004), rib, wl, k=.93)
    return wl


def Mother(f):
    """买菜回家的妈妈：针织开衫、长裙、侧扎低马尾。露葱的布袋另成一件。"""
    H = Head(W=.0785, jaw=.00, cheek=.002, nose=(.0118, .0084))
    sk = face(f, H, "mid", (.0154, .0086, .0050, .0074, .02), "#4E3426", (.0044, .0245, .05, "#47352C"), (.0155, .0036, "#B0544A"), "#D7827A", .65, 1.0, hide=under(.86))
    neck(f, sk, "F")
    shell(f, H, TIED, BROWN, .014, rows=f.n(6, 4), n=f.n(20, 10), wave=.12)
    bangs(f, H, [(-20, -52, .56, .040), (-16, -36, .66, .042), (-12, -14, .74, .044), (-10, 14, .72, .044), (-8, 38, .62, .042), (-4, 56, .46, .038)], BROWN, .040, .015, .965)
    tail(f, H, [(.045, .070, H.z(.20)), (.078, .062, H.z(.05)), (.092, .020, H.z(-.22)), (.100, -.030, H.z(-.55)), (.098, -.046, H.z(-.82))], [.020, .030, .034, .028, .006], BROWN, 8, 7, w_long)
    if not f.mid:
        f.add(ball(H.place(np.array([[.058, .070, H.z(.13)]]))[0], (.022, .020, .013), 7, 3), "towel:#D9705C", "head")
    sh = Shape("F", 1.05, .012, .45, seed=6, fold=.004)
    f.z = "cotton"
    body(f, sh, "#F3EEE2", .98, n=16)
    vneck(f, sh, sk, 1.30, .40)
    f.z = "knit"
    sw = Shape("F", 1.07, .032, .60, seed=7, fold=.005)
    zs = np.array([.885, .95, 1.02, 1.09, 1.16, 1.225, 1.28, 1.325, 1.36, 1.388]) if not f.mid else np.array([.885, 1.06, 1.22, 1.33, 1.385])
    g = np.interp(zs, [.885, 1.10, 1.25, 1.39], [.42, .30, .34, .78])
    wl = cardigan(f, sw, zs, g, "dye", "dye")
    for zz in (.93, 1.01, 1.09):
        dot(f, sw.pt, np.interp(zz, zs, g) + .07, zz, .0085, "leather:#8A5F3C", wl, 6, .008)
    folds_top(f, sw, "dye", .76, .45)
    both_sides(f, lambda s: f.patch(sw.pt, [.93, .985, 1.025], s * .62, s * 1.05, 1, .005), "dye", wl, k=.95)
    sleeve(f, "dye", .470, .98, out=.004, cuff=(.035, "dye"))
    hands(f, sk, .94)
    f.z = "cotton"
    fn = skirt(f, sh, "#76879A", .305, .235, .225, 1.03, f.n(26, 10), (9, .011), [.305, .37, .48, .62, .78, .92, 1.03] if not f.mid else [.305, .52, .80, 1.03], .62, dark=.26)
    if not f.mid:                                                 # 裙摆一圈小白点
        for i in range(14):
            dot(f, fn, i * TAU / 14, .345 + .012 * (i % 2), .0085, "paper:#EDEAE0", lambda V: w_skirt(V, .62), 5, .002)
    legs(f, sk, .07, .36)
    shoes(f, "leather:#B98C62", "#EFE8DA", h=.85)
    return dict(h=1.60, tint="#DDA25C", tints="#DDA25C,#A9BF9A,#D98F86,#8FA7BE", walk="walkBag", idle="talk")


def towel(f, sh, col, z=1.385, r=.074, th=.019, stripe=None):
    """搭在脖子上的毛巾。"""
    cy = sh.yc(1.39) + .012
    u = np.linspace(-pi * .86, pi * .86, f.n(13, 6)) + pi
    P = np.stack([r * 1.06 * np.sin(u), cy - r * np.cos(u), z + .020 * (1 - np.cos(u)) / 2], 1)
    p = sweep(P, [(th * 1.35, th * .72)] * len(P), f.n(7, 4), up=(0, 0, 1))
    f.add(p, col, w_torso(p.V), 1 + .08 * np.sin(np.arange(len(p.V)) * 1.7), occ=.5)
    a0 = np.array([.30, .32, .34, .38, .42])
    both_sides(f, lambda s: f.patch(sh.pt, [1.12 if s > 0 else 1.17, 1.20, 1.28, 1.34, 1.385], s * a0, s * (a0 + np.array([.42, .42, .44, .50, .56])), 2, .013), col, w_torso, occ=.5)
    if stripe:
        for s, z0 in ((1, 1.12), (-1, 1.17)):
            for dz in (.022, .036):
                f.line(sh.pt, [(s * .30, z0 + dz), (s * .51, z0 + dz), (s * .72, z0 + dz)], .009, w_torso, stripe, 1.0, 4, .0155)


def FarmerM(f):
    """田里的大叔：草帽、毛巾、长袖工装、及膝胶靴。"""
    H = Head(W=.0800, jaw=.07, nose=(.0145, .0100), brow=.0012, age=.6, chin=.001)
    sk = face(f, H, "tan", (.0140, .0062, .0038, .0062, -.05), "#33231B", (.0062, .0250, -.02, "#4B443F"), (.0180, .0026, "#8F4E40"), blush=.45, stub=.9, wrink=.9, hide=under(.72))
    neck(f, sk, "M")
    shell(f, H, SHORT, ("#57504B", "#3B3633", "#807870"), .008, .74, f.n(4, 3), f.n(18, 9))
    straw = "straw:#DDBE78"
    hat(f, H, [(.006, -.004), (.060, -.016), (.108, -.034), (.110, -.030), (.062, -.006), (.018, .006), (.018, .030), (.012, .064), (-.022, .090), (-.075, .094)], straw, 20, [.62, .60, .66, 1, .96, .88, 1, 1.03, 1.05, 1.05],
        split=[(0, 5, straw), (5, 6, "cotton:#6E5A44"), (6, 9, straw)], tilt=(0, .30))
    f.z = "work"
    sh = Shape("M", 1.02, .016, .65, belly=.018, seed=8, fold=.006)
    wl = lambda V: w_torso(V, .35)
    body(f, sh, "dye", .885, low=.35)
    folds_top(f, sh, "dye", .72, .35)
    f.line(sh.pt, [(.05, 1.37), (.05, 1.15), (.05, .90)], .0038, wl, "dye", .62, 6)
    for i in range(5):
        dot(f, sh.pt, 0, 1.31 - i * .088, .0070, "#EDE6D6", wl, 6)
    vneck(f, sh, sk, 1.345, .30)
    stand_collar(f, sh, "dye", .030, .004, .25)
    both_sides(f, lambda s: f.patch(sh.pt, [1.175, 1.215, 1.262], s * .34, s * .86, 1, .005), "dye", w_torso, k=.95)
    f.line(sh.pt, [(.34, 1.243), (.60, 1.236), (.86, 1.243)], .0032, w_torso, "dye", .66, 3, .0075, True)
    towel(f, sh, "towel:#F3EFE4", stripe="towel:#6E97B5")
    sleeve(f, "dye", .455, 1.04, out=.003, cuff=(.030, "dye"))
    m = f.n(9, 5)
    f.add(sweep([SH + ARM * t for t in (.430, .470, .500)], [.034, .036, .028], m, cap=(False, False)), "knit:#E9E4D6", wt(3 * m, forearm__L=1), None, True, occ=.4)
    hands(f, "knit:#ECE7DA", 1.04)
    pants(f, Shape("M", 1.02, .012, .4, belly=.014), "#6F6A55", .30, 1.06)
    L = Limb([(.05, .042, .050, .0), (.10, .044, .050, .006), (.18, .049, .052, .010), (.26, .055, .058, .012), (.34, .060, .063, .010), (.40, .062, .066, .008)], False)
    n = f.n(10, 6)
    a = np.arange(n) * TAU / n
    zr = [(.06, 0), (.13, 0), (.24, 0), (.345, 0), (.346, .004), (.368, .004), (.369, -.004), (.345, -.012)] if not f.mid else [(.06, 0), (.20, 0), (.365, 0)]
    f.add(rings(np.array([L.pt(a, np.full(n, z), o) for z, o in zr])), "rubber:#3E4A48", w_leg(np.repeat([z for z, _ in zr], n)), np.repeat([1, 1, 1, 1, 1.25, 1.25, .8, .5] if not f.mid else [1, 1, 1], n), True)
    shoes(f, "rubber:#3E4A48", "#B9A888", "boot", 1.02, thick=.024)
    return dict(h=1.62, tint="#8FA0AE", tints="#8FA0AE,#A9A07C,#7E8F78,#B8A593", walk="walk", idle="work")


def GrandmaF(f):
    """推助步车的奶奶：白色割烹着、头巾、扎脚工装裤，背有点驼。车另成一件。"""
    HU = .060
    H = Head(W=.0790, H=.226, jaw=.05, nose=(.0125, .0094), age=1.0, lips=.6, shift=(0, -HU - .010, -.022), pitch=.06)
    sk = face(f, H, "old", (.0136, .0058, .0036, .0060, -.10), "#4A3A32", (.0040, .0225, -.06, "#A29A92"), (.0150, .0040, "#A55A4E"), blush=.75, lash=.6, wrink=1.0, hide=under(.80))
    neck(f, sk, "F", -HU, H)
    G = ("#CFCAC2", "#9D9892", "#F1EEE7")
    shell(f, H, [(0, .82), (40, .78), (58, .68), (68, .46), (80, .42), (90, .58), (104, .56), (116, .30), (140, .12), (180, .10)], G, .012, .86, f.n(4, 3), f.n(20, 10), wave=.2)
    bangs(f, H, [(-8, -48, .60, .040), (-2, -24, .72, .040), (4, 22, .72, .040), (10, 48, .60, .040)], G, .038, .011, .84)
    # 头巾：罩住头顶，后面打结
    hat(f, H, [(.013, .012), (.016, .020), (.020, .036), (.014, .058), (-.010, .076), (-.045, .086), (-.076, .088)], "kimono:dye", 18, [.7, .95, 1, 1, 1.02, 1.03, 1.03])
    if not f.mid:
        for s in (1, -1):
            f.add(sweep(H.place([(0, .104, H.z(.62)), (s * .022, .118, H.z(.55)), (s * .030, .122, H.z(.38))]), [(.007, .012), (.006, .018), (.003, .012)], 5), "kimono:dye", "head", .92)
    f.z = "cotton"
    sh = Shape("F", 1.10, .018, .85, belly=.020, hunch=HU, seed=9, fold=.005)
    WHT = "#F7F3EA"
    body(f, sh, WHT, .93, low=.3)
    folds_top(f, sh, WHT, .82)
    fn = skirt(f, sh, WHT, .555, .208, .195, .99, f.n(24, 10), (8, .010), m=.3, dark=.16)
    vneck(f, sh, sk, 1.325, .42)
    P, N = on(sh.pt, [(-.62, 1.392), (-.36, 1.345), (0, 1.318), (.36, 1.345), (.62, 1.392)], 7, .006)          # 领口花边
    q, nn = ribbon(P, N, .016, False)
    f.add(q, "#FFFFFF", w_torso(q.V), 1.02, nrm=nn, occ=.3)
    ring_strap(f, sh.pt, 1.03, .024, WHT, w_torso, .007, 12, .90, (-1.5, 1.5))
    both_sides(f, lambda s: f.patch(fn, [.76, .80, .845, .885], s * .30, s * .78, 1, .006), WHT, lambda V: w_skirt(V, .3), k=.96)
    KN = [(-.006, .010, .014), (-.001, .028, .036), (.013, .044, .051), (.034, .052, .058), (.06, .055, .060), (.13, .055, .058), (.20, .054, .057), (.262, .054, .056), (.33, .054, .055), (.38, .050, .051), (.415, .036, .035), (.44, .040, .039), (.47, .036, .035)]
    sleeve(f, WHT, .438, 1.0, dy=-HU * .92, knots_=KN)
    skin_arm(f, sk, .40, .95, -HU * .92)
    hands(f, sk, .93, -HU * .92)
    MP = [(.06, .040, .044, .002), (.10, .046, .050, .003), (.14, .062, .066, .004), (.22, .070, .075, .006), (.33, .070, .075, .008), (.42, .068, .072, .004), (.48, .070, .074, 0), (.56, .072, .076, 0), (.68, .076, .082, 0), (.80, .084, .090, .002), (.90, .086, .094, .004)]
    pants(f, Shape("F", 1.05, .010, .5), "kasuri:#5B5C7E", .095, 1.0, 1.0, MP, folds=False)
    legs(f, "knit:#EDE7DA", .06, .115, off=.003)
    shoes(f, "canvas:#8C6A62", "#E9E2D2", h=.9)
    return dict(h=1.48, tint="#B79FC2", tints="#B79FC2,#8FB0B8,#D9A08E,#A9B98A", walk="walkCart", idle="idleCart")


def GrandpaM(f):
    """拄手杖的爷爷：鸭舌帽、开衫背心、格子衬衫、老花镜。手杖另成一件。"""
    HU = .032
    H = Head(W=.0785, H=.230, jaw=.03, nose=(.0150, .0098), brow=.0010, age=1.0, lips=.6, shift=(0, -HU - .004, -.012), pitch=.04)
    sk = face(f, H, "old", (.0136, .0058, .0036, .0060, -.10), "#4A3A32", (.0070, .0245, -.04, "#D3CEC5"), (.0165, .0020, "#9A5548"), blush=.55, lash=.6, wrink=1.0, stub=.3, hide=under(.72))
    neck(f, sk, "M", -HU, H)
    shell(f, H, SHORT, WHITEH, .008, .76, f.n(4, 3), f.n(18, 9))
    glasses(f, H, "#6B5A48", (.0195, .0150))
    CP = "wool:#6F6552"
    hat(f, H, [(.009, -.006), (.012, .000), (.020, .016), (.026, .030), (.018, .044), (-.012, .056), (-.045, .064), (-.075, .066)], CP, 18, [.6, .95, 1, 1.02, 1.05, 1.06, 1.06, 1.06], egg=.10)
    visor(f, H, CP, .044, .9, .016, .715, .013)
    f.add(ball(H.place(np.array([[0, .002, H.z(.70) + .071]]))[0], (.010, .010, .005), 6, 3), CP, "head", .9)
    SHC = "plaid:#DCE0DE"
    f.z = "knit"
    wl = lambda V: w_torso(V, .35)
    sh = Shape("M", .99, .018, .65, belly=.020, hunch=HU, seed=11, fold=.004)
    body(f, sh, "dye", .905, low=.35)
    folds_top(f, sh, "dye", .74, .35)
    vneck(f, sh, sk, 1.12, .52, SHC, .0060)
    vneck(f, sh, sk, 1.35, .24, None, .0080)
    collar(f, sh, SHC, .042, .024, .12)
    z = np.array([.91, .98, 1.05, 1.12, 1.20, 1.28, 1.34, 1.388]) if not f.mid else np.array([.91, 1.12, 1.388])
    g = np.interp(z, [.90, 1.11, 1.13, 1.40], [.0, .0, .04, .56])
    both_sides(f, lambda s: f.patch(sh.pt, z, s * g, s * (g + .17), 1, .006), "dye", wl, k=.88)                # 门襟
    for i in range(3):
        dot(f, sh.pt, .07, 1.09 - i * .065, .0085, "leather:#4E3D2C", wl, 6, .009)
    both_sides(f, lambda s: f.patch(sh.pt, [.955, 1.0, 1.035], s * .55, s * 1.0, 1, .006), "dye", wl, k=.94)
    f.z = "plaid"
    sleeve(f, SHC, .476, .98, dy=-HU * .92, cuff=(.040, SHC))
    f.z = "knit"
    n = f.n(12, 7)                                                # 背心袖窿
    a = np.arange(n) * TAU / n
    LV = Limb([(t, r1 + .003, r2 + .003) for t, r1, r2 in ARM_M], True, -HU * .92)
    f.add(rings(np.array([LV.pt(a, np.full(n, t), o) for t, o in ((.030, -.004), (.032, .005), (.016, .006), (.002, .006), (-.006, .003))])), "dye", w_arm(np.repeat([.030, .032, .016, .002, -.006], n)), np.repeat([.6, .86, .95, 1, 1], n), True)
    hands(f, sk, .98, -HU * .92)
    f.z = "wool"
    pants(f, Shape("M", .98, .010, .4, belly=.012), "#857A68", .072, 1.02)
    shoes(f, "leather:#6A4B38", "#E7DDC8", h=.95, lace="#E7DDC8")
    return dict(h=1.58, tint="#7E6A4C", tints="#7E6A4C,#6E7F6A,#7A4F4A,#5F6C80", walk="walkOld", idle="idle")


def shell_jacket(f, sh, z0=.865, zip_="metal:#4A4D54", yoke=None):
    """冲锋衣：立领、门襟拉链、肩部拼色、压胶线。"""
    f.z = "shell"
    wl = lambda V: w_torso(V, .42)
    body(f, sh, "dye", z0, low=.42)
    folds_top(f, sh, "dye", .72, .42)
    p = f.patch(sh.pt, np.array([z0 + .004, 1.0, 1.12, 1.24, 1.34, 1.395]) if not f.mid else np.array([z0, 1.2, 1.395]), -.050, .050, 1, .005)
    f.add(p, zip_, wl(p.V))
    f.line(sh.pt, [(.075, 1.385), (.075, 1.15), (.075, z0 + .01)], .0050, wl, "dye", .66, 6)
    stand_collar(f, sh, "dye", .055, .012, .055, k=.96)
    if yoke and not f.mid:
        both_sides(f, lambda s: f.patch(sh.pt, [1.305, 1.335, 1.362, 1.388], s * np.array([.10, .10, .12, .2]), s * np.array([1.02, 1.18, 1.36, 1.46]), 3, .0068), yoke, w_torso)
        q = f.patch(sh.pt, [1.295, 1.33, 1.362, 1.388], pi - 1.25, pi + 1.25, 4, .0065)
        f.add(q, yoke, w_torso(q.V))
    for s in (1, -1):
        f.line(sh.pt, [(s * .62, 1.03), (s * .74, .985), (s * .84, .935)], .0062, wl, zip_, 1.0, 3)
    f.line(sh.pt, [(a, z0 + .022) for a in np.linspace(0, TAU, 9)], .0040, wl, "dye", .62, 12)


def hiking_boots(f, col, sole, z1=.165):
    shoes(f, col, sole, "boot", 1.0, toe="#4A4038", lace="#E8C46A", thick=.026, w=1.04)
    n = f.n(9, 6)
    a = np.arange(n) * TAU / n
    L = Limb([(.05, .040, .050), (.10, .043, .049), (.15, .046, .050), (.19, .047, .051)], False)
    zr = [(.09, 0), (z1 - .012, 0), (z1 - .011, .005), (z1 + .012, .005), (z1 + .013, -.006)] if not f.mid else [(.07, 0), (z1, 0)]
    f.add(rings(np.array([L.pt(a, np.full(n, z), o) for z, o in zr])), col, w_leg(np.repeat([z for z, _ in zr], n)), np.repeat([1, 1, .8, .8, .5] if not f.mid else [1, 1], n), True)


def HikerM(f):
    """登富士山的男登山客：圆边登山帽、冲锋衣、大背包。金刚杖另成一件。"""
    H = Head(W=.0795, jaw=.06, nose=(.0145, .0094), brow=.0012, chin=.0015)
    sk = face(f, H, "tan", (.0144, .0076, .0042, .0068, .0), "#38261D", (.0066, .0265, .05, "#2C211D"), (.0175, .0028, "#97503F"), blush=.55, stub=1.0, hide=under(.72))
    neck(f, sk, "M")
    shell(f, H, SHORT, DKBR, .010, .76, f.n(4, 3), f.n(18, 9))
    HC = "work:#8C8A5E"
    hat(f, H, [(.008, -.004), (.045, -.018), (.074, -.030), (.076, -.026), (.046, -.008), (.016, .004), (.020, .026), (.016, .060), (-.014, .082), (-.075, .086)], HC, 20, [.6, .6, .65, 1, .97, .85, 1, 1.03, 1.05, 1.05],
        split=[(0, 5, HC), (5, 6, "canvas:#4E4A38"), (6, 9, HC)], tilt=(0, .30))
    sh = Shape("M", 1.02, .024, .75, seed=12, fold=.006)
    YK = "shell:#4A5058"
    shell_jacket(f, sh, yoke=YK)
    sleeve(f, "dye", .482, 1.05, out=.006, cuff=(.026, YK))
    hands(f, sk, 1.02)
    f.z = "work"
    pants(f, Shape("M", 1.0, .010, .4), "#6A6A62", .135, 1.02)
    hiking_boots(f, "leather:#7A5638", "#3A302A")
    PK, PD = "canvas:#3F6C8C", "canvas:#2F5068"
    pack(f, sh, (0, .235, 1.165), (.330, .205, .520), PK, PD, lid=PD, strapx=.100, sw=.042, zl=1.09)
    f.add(sweep([(-.215, .250, 1.468), (0, .252, 1.472), (.215, .250, 1.468)], .056, f.n(8, 5), up=(0, 0, 1)), "towel:#D9A441", "chest", occ=.7)          # 顶上的防潮垫
    if not f.mid:
        for x in (-.12, .12):
            f.add(sweep([(x - .009, .251, 1.471), (x + .009, .251, 1.471)], .058, 9, up=(0, 0, 1), cap=(False, False)), PD, "chest")
        for s in (1, -1):
            f.add(rbox((s * .186, .235, 1.03), (.050, .120, .190), .018, mid=True), PD, "chest")
        f.add(sweep([(-.186, .235, 1.05), (-.186, .235, 1.22)], [.032, .030], 7), "metal:#DCE3E4", "chest")                                            # 水壶
        ring_strap(f, sh.pt, 1.03, .030, PD, w_torso, .010, 9, None, (-.95, .95))
        ring_strap(f, sh.pt, 1.245, .013, PD, w_torso, .012, 5, None, (-.56, .56))
    return dict(h=1.75, tint="#D9783F", tints="#D9783F,#C24F44,#5E8A6A,#3F7FA0", walk="walkPole", idle="idlePole")


def HikerF(f):
    """女登山客：宽檐遮阳帽、亮色冲锋衣、短裤配紧身裤、两条麻花辫。"""
    H = Head(W=.0780, jaw=-.02, cheek=.002, nose=(.0115, .0082))
    sk = face(f, H, "mid", (.0158, .0094, .0052, .0078, .04), "#4C3124", (.0044, .0245, .10, "#4A362C"), (.0165, .0044, "#B4524A"), "#D9766E", .85, 1.1, hide=under(.76))
    neck(f, sk, "F")
    shell(f, H, [(0, .82), (30, .80), (50, .74), (64, .60), (78, .48), (96, .42), (116, .26), (140, .15), (180, .13)], DKBR, .011, .80, f.n(4, 3), f.n(18, 9))
    bangs(f, H, [(-14, -44, .58, .046), (0, 2, .68, .046), (14, 46, .57, .046)], DKBR, .036, .012, .80)
    for s in (1, -1):                                            # 麻花辫：一鼓一鼓
        t = np.linspace(0, 1, 7)
        q = np.stack([s * np.interp(t, [0, .3, .6, 1], [.052, .080, .092, .088]), np.interp(t, [0, .3, .6, 1], [.058, .030, -.030, -.080]), H.z(.16 - .92 * t)], 1)
        tail(f, H, q, [.015, .021, .014, .020, .013, .018, .004], DKBR, 7, 4, w_long, 1.0)
        if not f.mid:
            f.add(ball(H.place(A3(s * .090, -.074, H.z(-.66))), (.014, .013, .008), 6, 3), "towel:#E9C04E", "chest")
    HC = "straw:#EBDDBF"
    hat(f, H, [(.007, -.004), (.050, -.014), (.092, -.034), (.094, -.030), (.052, -.004), (.016, .006), (.018, .028), (.012, .060), (-.022, .084), (-.075, .088)], HC, 20, [.6, .6, .66, 1, .97, .85, 1, 1.03, 1.05, 1.05],
        split=[(0, 5, HC), (5, 6, "cotton:#B5523C"), (6, 9, HC)], tilt=(0, .34))
    sh = Shape("F", 1.02, .022, .60, seed=13, fold=.005)
    YK = "shell:#F0E3C8"
    shell_jacket(f, sh, .885, yoke=YK)
    sleeve(f, "dye", .478, .98, out=.005, cuff=(.024, YK), folds=False)
    hands(f, sk, .92)
    SP = [(z, a * .94 + .014, b * .94 + .014, o) for z, a, b, o in TROU]
    pants(f, Shape("F", 1.0, .010, .4), "work:#B79A6C", .600, 1.0, 1.0, SP, folds=False, cuff=(.020, "work:#A98B5E"))
    legs(f, "knit:#4B4E58", .12, .63, off=.004, n=7)
    hiking_boots(f, "leather:#A5603F", "#4B3B31", .150)
    pack(f, sh, (0, .205, 1.185), (.285, .160, .420), "canvas:#5F9C93", "canvas:#46776F", lid="canvas:#46776F", strapx=.092, sw=.036, zl=1.12)
    if not f.mid:
        f.add(rbox((-.10, .305, 1.02), (.040, .006, .040), .004, mid=True), "metal:#F2EFE6", "chest")
    return dict(h=1.61, tint="#E0607A", tints="#E0607A,#E9A23E,#7FB4C9,#9A7FB8", walk="walkF", idle="idle")


def TouristM(f):
    """大个子外国游客：络腮胡、短袖短裤、胸前挂相机、背包。"""
    H = Head(W=.0800, F=.0980, B=.1000, H=.236, jaw=.07, nose=(.0195, .0098), brow=.0028, chin=.002)
    BR = ("#8A5A36", "#5D3B24", "#B98452")
    sk = face(f, H, "west", (.0142, .0074, .0044, .0068, -.02), "#4F7F93", (.0070, .0270, .02, "#6A452B"), (.0175, .0024, "#A9574A"), blush=.70, hide=under(.84))
    neck(f, sk, "M")
    shell(f, H, SHORT, BR, lambda a, t: .017 + .005 * np.sin(6 * a + 1), rows=f.n(6, 4), n=f.n(20, 10), wave=.2)
    bangs(f, H, [(-30, -48, .74, .046), (-14, -26, .79, .050), (2, 0, .83, .050), (16, 24, .80, .050), (32, 48, .73, .046)], BR, .046, .022, .95)
    for a, v in ((-80, .52), (80, .52), (-118, .36), (118, .36), (-155, .17), (155, .17)):
        lock(f, H, [(a * .85, .97, .014), (a, .74, .026), (a + 6, v, .012)], .058, BR, 5)
    # 络腮胡：下半张脸外面的一层壳，上沿沿脸颊到鬓角；上唇另有一撮
    m = f.n(17, 7)
    fs = np.linspace(-D(88), D(88), m)
    up_ = np.interp(np.abs(np.degrees(fs)), [0, 9, 14, 24, 40, 60, 88], [.135, .140, .235, .215, .250, .34, .52])
    rows = []
    for t in np.linspace(0, 1, f.n(5, 3)):
        v = -.035 + (up_ + .035) * t
        P = H.skull(fs, np.maximum(v, .002), .013 * np.sin(pi * np.clip(t * .82 + .18, 0, 1)) ** .6 + .0005)
        P[:, 2] += np.minimum(v - .002, 0) * H.H
        rows.append(P)
    rows.insert(0, np.stack([rows[0][:, 0] * .5, rows[0][:, 1] * .5 - .01, rows[0][:, 2] + .012], 1))
    p = rings(np.array(rows), closed=False)
    p.uv = p.uv[:, ::-1]
    V = H.shape(p.V)
    f.add(K.Piece(H.place(V), p.F, None, p.uv), "hair:" + BR[0], "head", 1 + .10 * np.sin(np.arange(len(V)) * 2.3), nrm=vnormals(p) * .5 + H.nrm(V) * .5, occ=.6)
    if not f.mid:
        for s in (1, -1):
            t = np.linspace(0, 1, 5)
            P = H.shape(H.skull(np.arcsin(np.clip(s * (.002 + t * .024) / .075, -1, 1)), .232 - .052 * t ** 1.6, .0045))
            p, nn = ribbon(P, H.nrm(P), .0125, True)
            f.add(K.Piece(H.place(p.V), p.F, None, p.uv), "hair:" + BR[0], "head", .95, nrm=nn, occ=.2)
    f.z = "cotton"
    sh = Shape("M", 1.07, .014, .65, belly=.012, seed=14, fold=.006)
    body(f, sh, "dye", .895, low=.4)
    folds_top(f, sh, "dye", .76, .4)
    vneck(f, sh, sk, 1.345, .52)
    P, N = on(sh.pt, [(-.62, 1.395), (-.34, 1.352), (0, 1.338), (.34, 1.352), (.62, 1.395)], f.n(8, 4), .005)
    q, nn = ribbon(P, N, .012, False)
    f.add(q, "knit:dye", w_torso(q.V), .84, nrm=nn)
    if not f.mid:                                                 # 胸前印的一座小山
        z = np.linspace(1.175, 1.262, 4)
        q = f.patch(sh.pt, z, -(1.27 - z) * 3.6, (1.27 - z) * 3.6, 2, .003, False)
        f.add(q, "#3F6076", w_torso(q.V))
        z = np.array([1.232, 1.262])
        q = f.patch(sh.pt, z, -(1.27 - z) * 3.6, (1.27 - z) * 3.6, 2, .0045, False)
        f.add(q, "#F6F1E4", w_torso(q.V))
    sleeve(f, "dye", .200, 1.08, out=.006, folds=False)
    skin_arm(f, sk, .165, 1.10)
    hands(f, sk, 1.06)
    f.z = "work"
    SP = [(z, a * 1.04 + .012, b * 1.04 + .012, o) for z, a, b, o in TROU]
    L = pants(f, Shape("M", 1.05, .010, .5, belly=.008), "#B9A27A", .500, 1.0, 1.0, SP, folds=False, cuff=(.016, "#A8916A"))
    if not f.mid:
        q = f.patch(L.pt, [.60, .66, .715], 1.05, 2.1, 1, .006)
        f.add(q, "#AF976E", w_leg(q.V[:, 2]), None, True)
    legs(f, sk, .17, .57, LEG_M)
    legs(f, "knit:#E9E4D8", .075, .185, LEG_M, .004)
    shoes(f, "canvas:#6E7C86", "#F2EEE4", stripe="#E08A4A", lace="#F2EEE4", w=1.05)
    pack(f, sh, (0, .215, 1.190), (.310, .170, .440), "canvas:#5D6348", "canvas:#474C38", strapx=.104, sw=.040, zl=1.12)
    # 相机：挂脖、垂在胸口
    c = sh.pt(np.array([0.]), np.array([1.115]), .040)[0]
    f.add(rbox(c, (.128, .052, .082), .010, mid=f.mid), "leather:#3B3836", "chest", occ=.6)
    if not f.mid:
        f.add(sweep([c + [.004, -.020, -.002], c + [.004, -.052, -.002], c + [.004, -.074, -.002]], [.030, .031, .029], f.n(9, 4), up=(0, 0, 1)), "rubber:#2B2928", "chest", occ=.3)
    if not f.mid:
        f.add(sweep([c + [.004, -.0745, -.002], c + [.004, -.0755, -.002]], [.023, .021], 10, up=(0, 0, 1)), "plain:#6E93A6", "chest", occ=0)
        f.add(rbox(c + [0, -.004, .046], (.044, .036, .018), .006, mid=True), "metal:#C9C4BA", "chest")
        f.add(rbox(c + [0, -.0265, .018], (.120, .002, .016), .001, mid=True), "metal:#C9C4BA", "chest")
    for s in (1, -1) if not f.mid else ():
        P, N = on(sh.pt, [(s * .50, 1.150), (s * .50, 1.25), (s * .62, 1.345), (s * .95, 1.392)], f.n(6, 3), .016)
        q, nn = ribbon(P, N, .013, False)
        f.add(q, "canvas:#8A3A34", w_torso(q.V), nrm=nn)
    return dict(h=1.80, tint="#6E9CB4", tints="#6E9CB4,#E6DFCF,#C97B5C,#7F9A6E", walk="walk", idle="photo")


def TouristF(f):
    """女游客：亚麻色长发、牛仔外套、连衣裙、斜挎小包。手机另成一件。"""
    H = Head(W=.0775, F=.0970, H=.234, jaw=-.04, nose=(.0165, .0082), brow=.0008, cheek=.0015)
    BL = ("#C99A5C", "#93683A", "#EBC98C")
    sk = face(f, H, "west", (.0160, .0092, .0050, .0076, .08), "#5F8A6E", (.0044, .0270, .14, "#8A6238"), (.0165, .0036, "#BA4F4A"), "#D8605C", .65, 1.2, ears=False, hide=under(.86))
    neck(f, sk, "F")
    shell(f, H, [(0, .89), (30, .87), (50, .80), (60, .46), (70, .08), (100, -.15), (180, -.28)], BL, .015, rows=f.n(7, 4), n=f.n(18, 9), inner=not f.mid, wave=.14, tuck=.04)
    bangs(f, H, [(10, 40, .66, .040), (14, 62, .34, .040), (8, -30, .74, .044), (4, -56, .46, .042)], BL, .040, .016, .965)
    # 披到背心的长发：一张有厚薄、带波浪的帘子
    n, m = f.n(9, 5), f.n(5, 3)
    a, z = np.linspace(D(82), D(278), n), np.linspace(1.500, 1.175, m)
    R = []
    for i, zz in enumerate(z):
        t = i / (m - 1)
        P = H.env(a, np.full(n, zz), .014 + .006 * np.sin(a * 7 + 3 * t))
        P[:, 0] *= 1 + .18 * sm(0, .5, t) - .12 * sm(.6, 1, t)
        P[:, 1] = P[:, 1] * (1 - .05 * t) + .012 + (.030 * sm(.1, .5, t) + .022 * sm(.15, .5, t)) * sm(.3, -.2, np.cos(a))
        P[:, 2] += .030 * np.cos(a * 5) * sm(.8, 1, t)
        R.append(P)
    p = slab(np.array(R)[::-1], .014, not f.mid)
    if np.dot(vnormals(rings(np.array(R)[::-1], closed=False))[n // 2], [0, 1, 0]) < 0:
        p = slab(np.array(R), .014, not f.mid)
    p.uv = p.uv[:, ::-1]
    t = np.clip((1.50 - p.V[:, 2]) / .325, 0, 1)
    f.add(p, hair_col(*BL, .30 + t * .65), w_long(p.V), 1 + .08 * np.sin(np.arange(len(t)) * 2.4), occ=.7, mat="hair")
    for s in (1, -1):                                            # 从头顶一路垂到胸前的两缕
        lock(f, H, [(s * 40, .955, .012), (s * 58, .60, .020), (s * 66, .16, .020), (s * 60, -.30, .010)], .046, BL, 6, tuck=.04, keep=True)
    f.z = "cotton"
    sh = Shape("F", .99, .012, .40, seed=15, fold=.004)
    skirt(f, sh, "dye", .47, .215, .195, 1.06, f.n(26, 10), (8, .0115), m=.4, dark=.24)
    body(f, sh, "dye", 1.05, n=16)
    vneck(f, sh, sk, 1.27, .50)
    f.z = "denim"
    dn, dd = "#86A3BE", "#6B88A5"
    sw = Shape("F", 1.02, .024, .55, seed=16, fold=.004)
    zs = np.array([1.000, 1.045, 1.10, 1.16, 1.225, 1.28, 1.325, 1.36, 1.388]) if not f.mid else np.array([1.00, 1.12, 1.24, 1.33, 1.385])
    g = np.interp(zs, [1.0, 1.10, 1.25, 1.39], [.52, .46, .48, .85])
    cardigan(f, sw, zs, g, dn, dd, 0.0)
    if not f.mid:
        both_sides(f, lambda s: f.patch(sw.pt, [1.205, 1.268], s * .66, s * 1.08, 1, .005), dd, w_torso)
    for s in (1, -1):
        for zz in (1.06, 1.17):
            dot(f, sw.pt, s * (np.interp(zz, zs, g) + .05), zz, .0062, "metal:#C98F4E", w_torso, 5, .008)
        for a0 in (.95, 1.2):                                    # 明线
            f.line(sw.pt, [(s * a0, 1.20), (s * (a0 - .12), 1.10), (s * (a0 - .2), 1.02)], .0024, w_torso, "cotton:#D8B27C", 1.0, 5, .0030)
    folds_top(f, sw, dn, .80)
    collar(f, sw, dd, .056, .034, .50, .004, back=.024)
    sleeve(f, dn, .468, .98, out=.004, cuff=(.040, dd))
    hands(f, sk, .95)
    legs(f, sk, .13, .56)
    legs(f, "knit:#F4F0E6", .075, .145, off=.004)
    shoes(f, "canvas:#F1EDE4", "#FBF8F1", stripe="#D9776A", lace="#FFFFFF")
    for P, N in sw.cross(1, 1.00, .150, .010, 7)[:f.n(2, 1)]:
        strap(f, P, N, .013, "leather:#7A4B34")
    f.add(rbox((-.176, -.075, .945), (.070, .170, .125), .014, (0, .10, .55), 1.0, f.mid), "leather:#9A6040", "hips")
    if not f.mid:
        f.add(rbox((-.194, -.086, .968), (.050, .176, .080), .012, (0, .10, .55), mid=True), "leather:#86512F", "hips")
        f.add(ball((-.222, -.104, .935), (.008, .008, .008), 6, 3), "metal:#E3C15A", "hips")
    return dict(h=1.70, tint="#CF6F5C", tints="#CF6F5C,#E8C567,#7E9FB8,#F0E9DA", walk="walkF", idle="idlePhone")


def KimonoF(f):
    """穿租借和服逛街的姑娘：小振袖、腰带打太鼓结、盘发插花。小手袋另成一件。"""
    H = Head(W=.0775, jaw=-.04, cheek=.0015, nose=(.0112, .0080))
    sk = face(f, H, "fair", (.0162, .0096, .0050, .0078, .09), "#46301F", (.0042, .0255, .10, "#42322A"), (.0135, .0028, "#B93E3A"), "#D2423F", .70, 1.3, hide=under(.86))
    neck(f, sk, "F")
    C = ("#4A352C", "#2C201C", "#7C5E4B")
    shell(f, H, TIED, C, .015, rows=f.n(6, 4), n=f.n(20, 10), wave=.08)
    bangs(f, H, [(16, 48, .56, .040), (10, 26, .66, .042), (6, 2, .70, .042), (2, -22, .68, .042), (-4, -48, .56, .040)], C, .040, .015, .965)
    tail(f, H, [(-.040, .078, H.z(.52)), (-.020, .120, H.z(.56)), (.020, .124, H.z(.54)), (.046, .082, H.z(.46))], [.020, .044, .046, .020], C, 7, 8, flat=1.0)
    if not f.mid:
        tail(f, H, [(.040, .086, H.z(.70)), (.0, .118, H.z(.74)), (-.040, .086, H.z(.70))], [.014, .032, .014], C, 4, 6, flat=1.0)
    for s in (1, -1) if not f.mid else ():
        lock(f, H, [(s * 56, .60, .010), (s * 66, .34, .010), (s * 62, .06, .004)], .014, C, 5, tuck=.1)
    if not f.mid:                                                 # 发饰：几朵布花、垂下的小穗
        for (a, v, o, r, c) in ((100, .70, .021, .028, "#F4EFE4"), (118, .56, .021, .022, "#E8697A"), (82, .80, .021, .017, "#F0C455")):
            flower(f, lambda a_, v_, o_: H.place(H.env(a_, H.z(v_), o_)), D(a), v, r, c, "#E9B949", lambda V: wt(len(V), head=1), .3, o)
        for i in range(2):
            P = H.place(np.array([H.env(D(100 + i * 7), H.z(q), .021) for q in (.56, .44, .32 - .03 * i)]))
            p, nn = ribbon(P, np.tile([1., .1, 0], (3, 1)), .006, False)
            f.add(p, "paper:#E8697A", "head", nrm=nn)
            f.add(flip(K.Piece(p.V - [.0005, 0, 0], list(p.F), None, p.uv.copy())), "paper:#E8697A", "head", nrm=-nn)
    # 身子：直筒；裹襟从她的左往右压，领口叠出白领和衬领
    f.z = "kimono"
    sh = Shape("F", 1.02, .016, .95, seed=17, fold=.002)

    def kfn(a, z, o=0.0):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        t = np.clip((.98 - z) / .90, 0, 1)
        P = sh.pt(a, np.maximum(z, .90), 0)
        s, c = np.sin(a), np.cos(a)
        Q = np.stack([.150 * s, -.140 * c + .004, z], -1)
        u = (sm(0, 1, t) ** .8)[..., None]
        P = P * (1 - u) + Q * u
        P[..., 2] = z
        return P + np.stack([s, -c, 0 * s], -1) * np.asarray(o, float)[..., None]
    zs = [.075, .13, .24, .35, .47, .60, .73, .86, .98] if not f.mid else [.075, .30, .60, .98]
    n = f.n(18, 9)
    p = loft(kfn, zs, n, .006, back=.03)
    wk = lambda V: w_skirt(V, .80, (.97, .78))
    f.add(p, "dye", wk(p.V), np.r_[np.full(len(p.V) - n * len(zs), .45), np.repeat(np.linspace(.94, 1, len(zs)), n)])
    z = np.array([.078, .15, .25, .35, .45, .55, .65, .75, .85, .98]) if not f.mid else np.array([.078, .5, .98])
    e = np.interp(z, [.075, .98], [-.30, -.75])                    # 前襟的边
    q = f.patch(kfn, z, e, e + .13, 1, .006)
    f.add(q, "dye", wk(q.V), .92)
    if not f.mid:
        P = np.array([kfn(np.array([v]), np.array([zz]), .0085)[0] for v, zz in zip(e, z)])
        p, nn = ribbon(P, np.array([kfn(np.array([v]), np.array([zz]), .03)[0] for v, zz in zip(e, z)]) - P, .006, False)
        f.add(p, "dye", wk(p.V), .60, nrm=nn)
    body(f, sh, "dye", .97)
    vneck(f, sh, sk, 1.315, .40)
    for i, (c, w, off, sh_) in enumerate((("shell:#E8697A", .13, .0050, -.05), ("shell:#FBF7EE", .16, .0075, -.02), ("dye", .26, .0100, .10))):
        zz = np.array([1.185 if i == 2 else 1.245, 1.262, 1.30, 1.345, 1.375, 1.402])
        g = np.interp(zz, [1.185, 1.255, 1.30, 1.345, 1.402], [-.42, -.02, .16, .32, .60]) + sh_
        both_sides(f, lambda s: f.patch(sh.pt, zz, s * g, s * (g + w), 1, off + (.003 if s > 0 else 0)), c, w_torso, k=.90 if c == "dye" else 1.0)      # 左襟压在外面
    p = loft(lambda a, z, o: np.stack([(.066 + o) * np.sin(a), .020 - (.066 + o) * np.cos(a) * 1.05, z + .008 * (1 - np.cos(a))], -1), [1.392, 1.418], f.n(14, 8), .006)
    f.add(p, "shell:#FBF7EE", w_torso(p.V), occ=.4)
    # 腰带、带缔、太鼓结
    OB, OD = "kimono:#C4504A", "kimono:#9E3A38"
    sb = Shape("F", 1.02, .026, 1.0, seed=17, fold=0)
    p = loft(sb.pt, [1.035, 1.036, 1.10, 1.185, 1.186] if not f.mid else [1.035, 1.186], f.n(16, 10), .010)
    f.add(p, OB, w_torso(p.V))
    m = f.n(16, 10)
    p = rings(np.array([sb.pt((np.arange(m) + .5) * TAU / m, np.full(m, 1.186), o) for o in (0, -.014)]))
    f.add(p, OB, w_torso(p.V), .8)
    for zz, w, c in ((1.110, .012, "canvas:#F0D48A"), (1.192, .020, "shell:#8FB8A8")):
        ring_strap(f, sb.pt, zz, w, c, w_torso, .0035, 15)
    f.add(rbox((0, .150, 1.155), (.250, .085, .230), .026, (.05, 0, 0), 1.0, f.mid), OB, "spine")
    if not f.mid:
        f.add(rbox((0, .195, 1.150), (.254, .012, .020), .004, mid=True), "canvas:#F0D48A", "spine")
        f.add(rbox((0, .150, 1.015), (.200, .030, .075), .012, (.1, 0, 0), mid=True), OD, "spine")
        for a, zz, r in ((-.55, 1.142, .020), (.62, 1.146, .024), (.05, 1.075, .018), (1.3, 1.085, .022), (-1.35, 1.14, .022)):
            flower(f, sb.pt, a, zz, r, "#F0D48A", "#FFF6DC", w_torso, a * 3, .0045)
    # 袖：袖筒 + 垂下的袖袋（按小臂平抬时下垂的样子做，所以静止时朝后）
    KN = [(-.006, .010, .014), (-.001, .026, .036), (.013, .042, .052), (.034, .051, .060), (.06, .056, .066), (.13, .056, .068), (.20, .055, .070), (.262, .054, .070), (.33, .052, .070), (.41, .050, .070), (.46, .050, .070)]
    sleeve(f, "dye", .452, 1.0, knots_=KN, folds=False)
    t, d = np.linspace(.225, .452, f.n(4, 2)), np.linspace(0, 1, f.n(4, 2))
    back = unit(A3(0, 1, 0) + ARM * .16)
    P = np.array([[SH + ARM * tt + A3(0, .045, 0) + back * q * .250 + OUTV * (.012 * math.sin(q * 3 + tt * 9)) for tt in t] for q in d])
    N = np.tile(OUTV, (*P.shape[:2], 1))
    q = slab(P + OUTV * .016, .032, True, N)
    if np.dot(np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]), OUTV) < 0:
        q = slab(P[:, ::-1] + OUTV * .016, .032, True, N)
    f.add(q, "dye", w_arm(np.maximum((q.V - SH) @ ARM, .31), False), None, True, occ=.6)
    skin_arm(f, sk, .40, .9)
    hands(f, sk, .90)
    if not f.mid:                                                 # 裙裾、肩头另压几朵大花，不跟着染色
        r = np.random.default_rng(8)
        for a, zz, s, c in ((.45, .20, .040, 0), (1.25, .30, .036, 1), (2.6, .22, .040, 0), (-1.7, .20, .038, 1)):
            flower(f, kfn if zz < .97 else sh.pt, a, zz, s, ("#FBF5EA", "#F0B7B2")[c], "#E9B949", wk if zz < .97 else w_torso, r.uniform(0, 1), .0045)
    legs(f, "cotton:#FAF7F0", .05, .15, off=.004)
    shoes(f, "cotton:#FAF7F0", "straw:#9A6A48", "zori", thick=.034, h=.9)
    if not f.mid:
        for s in (1, -1):
            P = np.array([(LEGX + .004, -.150, .070), (LEGX + .004 + s * .022, -.110, .082), (LEGX + .004 + s * .036, -.055, .062)])
            p, nn = ribbon(P, np.array([(0, -.5, 1), (s * .6, -.3, .8), (s, 0, .4)], float), .010, False)
            f.add(p, OB, wt(len(p.V), foot__L=1), None, True, nn, occ=.2)
    return dict(h=1.59, tint="#7FA6BC", tints="#7FA6BC,#B79FC6,#E6B9A6,#8FB59A", walk="walkKimono", idle="idleKimono")


def apron(f, sh, col, zt=1.27, zb=.55, bib=.42, wide=.95, r=(.205, .168)):
    """围裙：胸前一块、腰以下罩在裤子外面的一大片，颈带、腰带、背后的结。返回下半截的曲面。"""
    def fn(a, z, o=0.0):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        P = sh.pt(a, np.maximum(z, .90), 0)
        t = np.clip((1.0 - z) / .55, 0, 1)
        s, c = np.sin(a), np.cos(a)
        P = P * (1 - t[..., None]) + np.stack([r[0] * s, -r[1] * c, z], -1) * t[..., None]
        P[..., 2] = z
        return P + np.stack([s, -c, 0 * s], -1) * (np.asarray(o, float) + .005 * np.cos(7 * a) * t)[..., None]
    z = np.array([1.06, 1.12, 1.19, zt - .02, zt]) if not f.mid else np.array([1.06, zt])
    b = np.interp(z, [1.06, zt], [.95, bib])
    p = f.patch(sh.pt, z, -b, b, f.n(4, 2), .008)
    f.add(p, col, w_torso(p.V))
    z = np.array([zb, zb + .08, zb + .17, zb + .26, .80, .90, 1.0, 1.065]) if not f.mid else np.array([zb, .75, 1.065])
    p = f.patch(fn, z, -wide, wide, f.n(8, 4), .009)
    f.add(p, col, w_skirt(p.V, .4), 1 - .08 * np.cos(p.V[:, 0] * 60))
    P, N = sh.over(.080, .062, zt - .01, 1.30, .009, f.n(5, 3))
    strap(f, P[:f.n(7, 4)] + N[:f.n(7, 4)] * .004, N[:f.n(7, 4)], .018, col, w_torso, .9, True)
    ring_strap(f, sh.pt, 1.060, .026, col, w_torso, .0115, 19, .84)
    if not f.mid:                                                 # 背后的蝴蝶结
        c = sh.pt(np.array([pi]), np.array([1.060]), .020)[0]
        for s in (1, -1):
            f.add(sweep([c, c + [s * .030, .006, .012], c + [s * .056, .002, -.004]], [(.004, .008), (.006, .020), (.003, .014)], 5), col, "spine", .95)
            f.add(sweep([c, c + [s * .018, .008, -.06], c + [s * .030, .004, -.125]], [(.003, .009), (.003, .011), (.002, .012)], 4), col, "spine", .9)
    return fn


def WeaverF(f):
    """织机旁的师傅：靛蓝围裙、袖套、头带、脖子上一条自己织的条纹巾。"""
    H = Head(W=.0785, jaw=.01, nose=(.0125, .0084), age=.35, cheek=.001)
    sk = face(f, H, "mid", (.0148, .0076, .0044, .0068, .03), "#3F2B20", (.0046, .0250, .08, "#3E312B"), (.0155, .0026, "#A5514A"), "#C9786F", .50, .95, wrink=.55, hide=under(.84))
    neck(f, sk, "F")
    C = ("#443A37", "#2B2524", "#7D736C")
    shell(f, H, TIED, C, .012, rows=f.n(6, 4), n=f.n(20, 10), wave=.08)
    bangs(f, H, [(4, 40, .72, .044), (0, 56, .52, .040), (-4, -36, .74, .044), (-8, -56, .52, .040)], C, .042, .012, .96)
    tail(f, H, [(0, .078, H.z(.72)), (0, .110, H.z(.80)), (0, .124, H.z(.72)), (0, .104, H.z(.60))], [.020, .042, .042, .016], C, 6, 8, flat=1.0)
    a = np.linspace(0, TAU, f.n(19, 10))
    P = np.array([H.skull(q, .80 - .096 * (1 - math.cos(q)), .0175) for q in a])
    p, nn = ribbon(P, H.nrm(P), .024, False)
    f.add(K.Piece(H.place(p.V), p.F, None, p.uv), "kasuri:#3F5F86", "head", np.tile([.92, 1.05], len(a)), nrm=nn, occ=.4)
    f.z = "cotton"
    sh = Shape("F", 1.05, .016, .65, belly=.006, seed=18, fold=.005)
    body(f, sh, "dye", .90, low=.4)
    folds_top(f, sh, "dye", .78, .4)
    vneck(f, sh, sk, 1.33, .34)
    IN, ID = "kasuri:#34507A", "kasuri:#2B4060"
    pants(f, Shape("F", 1.04, .012, .5), "work:#8A8274", .105, .98, 1.05, [(z, a + .010, b + .010, o) for z, a, b, o in TROU])
    fn = apron(f, sh, IN, 1.285, .43, .50, 1.25)
    if not f.mid:                                                 # 口袋、插着的木梭
        q = f.patch(fn, [.70, .78, .86], -.55, .55, 3, .013)
        f.add(q, ID, w_skirt(q.V, .4))
        f.line(fn, [(-.55, .852), (0, .852), (.55, .852)], .004, lambda V: w_skirt(V, .4), "cotton:#C9D2E0", 1.0, 5, .016)
        f.add(sweep([sh.pt(np.array([.34]), np.array([zz]), .016)[0] for zz in (1.19, 1.27)], [.0042, .0042], 5), "leather:#D8A24A", "chest")
    for i, c in enumerate(("#B5523C", "#E9C46A", "#4F7F8C")):          # 条纹领巾：三圈颜色并在一起
        u = np.linspace(0, TAU, f.n(13, 7))[:-1]
        r, z = .062 + .010 * i, 1.420 - .014 * i
        P = np.stack([r * np.sin(u), .012 - r * np.cos(u) * 1.04, z + .010 * (1 - np.cos(u)) / 2 - .014 * np.maximum(np.cos(u), 0) ** 2], 1)
        p = rings(np.array([P + [0, 0, -.012], P + unit(P * [1, 1, 0]) * .010, P + [0, 0, .013]]))
        f.add(p, "knit:" + c, w_torso(p.V), np.repeat([.8, 1.05, .95], len(u)), occ=.4)
    q = f.patch(sh.pt, [1.27, 1.32, 1.365, 1.39], [.10, .06, .02, -.05], [.40, .40, .36, .34], 1, .018)
    f.add(q, "knit:#B5523C", w_torso(q.V))
    sleeve(f, "dye", .30, .98, out=.003, folds=False)
    L = Limb([(.20, .040, .041), (.235, .050, .052), (.262, .053, .055), (.33, .050, .051), (.41, .044, .044), (.455, .040, .040), (.475, .030, .030), (.49, .034, .033)])
    n = f.n(10, 6)
    a = np.arange(n) * TAU / n
    ts = [.490, .474, .455, .41, .34, .262, .232, .215, .214] if not f.mid else [.485, .40, .262, .215]
    f.add(rings(np.array([L.pt(a, np.full(n, t), 0) for t in ts])), IN, w_arm(np.repeat(ts, n)), np.repeat([.9, .7, 1, 1, 1, 1, .95, .8, .5] if not f.mid else np.ones(4), n), True)
    hands(f, sk, .94)
    shoes(f, "canvas:#6B5648", "#D9CDB6", h=.9)
    legs(f, "knit:#EFEADF", .06, .13, off=.004)
    return dict(h=1.60, tint="#E3D3B4", tints="#E3D3B4,#D9A79A,#B9C6B0,#C5B8CC", walk="walkF", idle="work")


def CookM(f):
    """面馆师傅：扎头巾、店名围裙、袖子卷到肘上。"""
    H = Head(W=.0810, jaw=.10, nose=(.0140, .0104), brow=.0014, cheek=.0025)
    sk = face(f, H, "mid", (.0140, .0072, .0042, .0066, .0), "#33231B", (.0076, .0265, .08, "#2B211D"), (.0190, .0036, "#9C5244"), blush=.75, stub=.7, wrink=.35, hide=under(.70))
    neck(f, sk, "M")
    shell(f, H, SHORT, BLACK, .008, .70, f.n(4, 3), f.n(18, 9))
    TW = "towel:#F1EDE2"
    hat(f, H, [(.009, -.012), (.013, -.006), (.017, .014), (.015, .038), (-.002, .062), (-.036, .076), (-.076, .080)], TW, 18, [.6, .92, 1, 1.0, 1.02, 1.03, 1.03])
    if not f.mid:                                                 # 蓝条纹、脑后的结
        for z0, z1 in ((.000, .007), (.016, .020)):
            hat(f, H, [(.0165, z0), (.0195, (z0 + z1) / 2), (.0180, z1)], "towel:#3E5E8C", 18)
        for s in (1, -1):
            f.add(sweep([(0, .108, H.z(.66)), (s * .026, .122, H.z(.60)), (s * .040, .126, H.z(.42))], [(.007, .013), (.006, .018), (.003, .013)], 5), TW, "head", .95)
    f.z = "work"
    sh = Shape("M", 1.06, .014, .70, belly=.028, seed=19, fold=.005)
    body(f, sh, "dye", .90, low=.35)
    folds_top(f, sh, "dye", .76, .35)
    vneck(f, sh, sk, 1.300, .46)
    zz = np.array([1.285, 1.32, 1.355, 1.395])
    g = np.interp(zz, [1.285, 1.395], [.0, .46])
    both_sides(f, lambda s: f.patch(sh.pt, zz, s * (g - .02), s * (g + .24), 1, .007 + .002 * (s > 0)), "dye", w_torso, k=.84)            # 作务衣的交领
    sleeve(f, "dye", .235, 1.08, out=.006, cuff=(.040, "dye"), folds=False)
    skin_arm(f, sk, .20, 1.10)
    hands(f, sk, 1.04)
    pants(f, Shape("M", 1.05, .010, .5, belly=.018), "#4A4C52", .072, 1.02)
    AP, AK, W_ = "canvas:#2F4568", "canvas:#24344F", "cotton:#F3EEDF"
    fn = apron(f, sh, AP, 1.255, .44, .62, 1.30, (.205, .172))
    if not f.mid:                                                 # 店徽：圆圈里一个“山”，下面三道水纹
        t = np.linspace(0, TAU, 17)
        P = sh.pt(.40 * np.sin(t), 1.165 + .048 * np.cos(t), .0135)
        p, nn = ribbon(P, sh.pt(.40 * np.sin(t), 1.165 + .048 * np.cos(t), .04) - P, .0065, False)
        f.add(p, W_, w_torso(p.V), nrm=nn)
        for pts, w in (([(0, 1.198), (0, 1.142)], .010), ([(-.19, 1.176), (-.19, 1.142)], .009), ([(.19, 1.176), (.19, 1.142)], .009), ([(-.20, 1.142), (0, 1.142), (.20, 1.142)], .009)):
            P, N = on(sh.pt, pts, 3, .0140)
            p, nn = ribbon(P, N, w, False)
            f.add(p, W_, w_torso(p.V), nrm=nn)
        for z in (.62, .60, .58):
            f.line(fn, [(-.7 + i * .2, z + .006 * (-1) ** i) for i in range(8)], .0050, lambda V: w_skirt(V, .4), "cotton:#C9D3E0", 1.0, 14, .0125)
        q = f.patch(fn, [.74, .81, .885], .22, .80, 2, .013)
        f.add(q, AK, w_skirt(q.V, .4))
        q = f.patch(fn, [.80, .86, .915], .42, .66, 1, .017)
        f.add(q, TW, w_skirt(q.V, .4))
    shoes(f, "leather:#EDE8DC", "#C9C1AE", h=.95)
    return dict(h=1.71, tint="#E8E1D0", tints="#E8E1D0,#5C6F86,#8A4F46,#6F7F68", walk="walk", idle="work")


def DriverM(f):
    """巴士司机：大盖帽、制服、金扣、领带、白手套。"""
    H = Head(W=.0795, jaw=.06, nose=(.0142, .0096), brow=.0012, age=.4)
    sk = face(f, H, "mid", (.0140, .0068, .0040, .0064, -.02), "#35251D", (.0060, .0255, .01, "#3A302B"), (.0170, .0020, "#985346"), blush=.40, stub=.4, wrink=.65, hide=under(.72))
    neck(f, sk, "M")
    shell(f, H, SHORT, ("#4A433F", "#2F2A28", "#8A827A"), .008, .76, f.n(4, 3), f.n(18, 9))
    NV = "wool:#33415A"
    hat(f, H, [(.008, -.006), (.012, -.002), (.0135, .026), (.030, .040), (.044, .052), (.036, .064), (-.010, .070), (-.076, .072)], NV, 20, [.6, .9, 1, .9, 1.06, 1.10, 1.08, 1.08],
        split=[(0, 1, NV), (1, 2, "wool:#22262F"), (2, 7, NV)], tilt=(0, .10))
    visor(f, H, "leather:#1E2026", .044, .9, .030, .715, .013, 1.4)
    if not f.mid:
        hat(f, H, [(.0140, .000), (.0155, .004), (.0142, .008)], "metal:#D9B04A", 18)
        f.add(ball(H.place(np.array([[0, -H.F * .98 - .024, H.z(.70) + .030]]))[0], (.013, .006, .015), 7, 4), "metal:#E3BD58", "head", occ=0)
    f.z = "wool"
    sh = Shape("M", 1.02, .018, .65, belly=.014, seed=20, fold=.004)
    wl = lambda V: w_torso(V, .45)
    body(f, sh, "dye", .840, low=.45)
    folds_top(f, sh, "dye", .68, .45)
    vneck(f, sh, sk, 1.155, .46, "cotton:#F4F1E8", .0040)
    tie(f, sh, "wool:#6E3038", 1.13)
    collar(f, sh, "cotton:#F4F1E8", .026, .024, .12, -.001, wide=-.04, back=.006, out=.006)
    lapel(f, sh, 1.150, "dye", .46, .46, .0115)
    f.line(sh.pt, [(.10, 1.15), (.10, 1.0), (.12, .845)], .0044, wl, "dye", .50, 5)
    for i in range(3):
        dot(f, sh.pt, 0.0, 1.115 - i * .080, .0095, "metal:#DDB650", wl, 7)
    both_sides(f, lambda s: f.patch(sh.pt, [.930, .975, .990], s * .48, s * .98, 1, .006), "dye", wl, k=.94)
    q = f.patch(sh.pt, [1.222, 1.243], .50, .84, 1, .008)                # 名牌
    f.add(q, "plain:#F3EFE4", w_torso(q.V), occ=.2)
    sleeve(f, "dye", .480, 1.02, out=.003)
    n = f.n(10, 6)
    a = np.arange(n) * TAU / n
    L = Limb([(t, q * 1.02 + .003, r * 1.02 + .003) for t, q, r in ARM_M])
    if not f.mid:                                                 # 袖口金线
        for t in (.440, .455):
            f.add(rings(np.array([L.pt(a, np.full(n, t + dt), o) for dt, o in ((.005, .001), (.0025, .003), (0, .001))])), "metal:#D9B04A", w_arm(np.full(3 * n, t)), None, True, occ=.2)
    m = f.n(9, 5)
    f.add(sweep([SH + ARM * t for t in (.470, .490, .502)], [.0300, .0305, .0280], m, cap=(False, False)), "cotton:#F7F4EC", wt(3 * m, forearm__L=1), None, True, occ=.4)
    hands(f, "cotton:#F7F4EC", 1.04)
    pants(f, Shape("M", 1.0, .010, .4, belly=.010), "#3B465C", .070)
    shoes(f, "leather:#26272C", "#1B1B1E", h=.95, lace="#1B1B1E")
    return dict(h=1.69, tint="#42526E", tints="#42526E,#4E5B52,#6A6F78", walk="walk", idle="sitDrive")


def JoggerF(f):
    """湖边晨跑：运动上衣、紧身裤、高马尾、耳机。"""
    H = Head(W=.0775, jaw=-.02, nose=(.0118, .0082), cheek=.0010)
    sk = face(f, H, "mid", (.0156, .0088, .0048, .0074, .06), "#4A3023", (.0046, .0255, .12, "#3E2F28"), (.0155, .0030, "#AF524A"), "#D5746B", .95, 1.05, hide=under(.86))
    neck(f, sk, "F")
    shell(f, H, [(0, .84), (30, .83), (50, .77), (64, .66), (78, .56), (96, .56), (116, .40), (140, .26), (180, .22)], BLACK, .010, rows=f.n(6, 4), n=f.n(20, 10), wave=.05)
    for a0, a1, v in ((-38, -58, .52), (36, 56, .54)):
        lock(f, H, [(a0, .90, .006), (a1, .70, .010), (a1 * 1.06, v, .004)], .016, BLACK, 5)
    tail(f, H, [(0, .078, H.z(.80)), (0, .122, H.z(.82)), (.004, .158, H.z(.66)), (.010, .168, H.z(.36)), (.006, .156, H.z(.02)), (.010, .164, H.z(-.22))], [.014, .026, .036, .036, .028, .004], BLACK, 9, 8, flat=.85)
    if not f.mid:
        f.add(sweep([(0, .092, H.z(.805)), (0, .108, H.z(.815))], [.0205, .0215], 8), "towel:#E9E45C", "head")
        for s in (1, -1):
            c = H.skull(D(s * 90), .40)
            f.add(ball(c + [s * .010, -.004, .004], (.006, .007, .008), 6, 3), "plain:#FBFAF5", "head", occ=0)
            f.add(sweep([c + [s * .012, -.006, .002], c + [s * .011, -.010, -.020]], [.0032, .0026], 5), "plain:#FBFAF5", "head", occ=0)
    f.z = "shell"
    sh = Shape("F", .98, .008, .20, seed=21, fold=.003)
    body(f, sh, "dye", .925, low=.4)
    folds_top(f, sh, "dye", .78, .4)
    f.line(sh.pt, [(0, 1.38), (0, 1.33), (0, 1.27)], .0060, w_torso, "metal:#4A4E58", 1.0, 3)
    stand_collar(f, sh, "dye", .036, .003, .08, k=.95)
    both_sides(f, lambda s: f.patch(sh.pt, [.930, 1.0, 1.08, 1.16, 1.22] if not f.mid else [.93, 1.08, 1.22], s * 1.30, s * 1.85, 2, .005), "#4A4E58", lambda V: w_torso(V, .4))        # 体侧拼色
    sleeve(f, "dye", .470, .88)
    hands(f, sk, .92)
    if not f.mid:
        f.add(sweep([SH + ARM * .455, SH + ARM * .478], [.0295, .0290], 8, cap=(False, False)), "rubber:#33363E", wt(16, forearm__L=1), occ=.2)
        p = ball(SH + ARM * .467 + OUTV * .029, (.005, .012, .014), 6, 3, (0, -AA, 0))
        f.add(p, "plain:#9FD8C8", wt(len(p.V), forearm__L=1), occ=0)
    L = pants(f, Shape("F", .985, .003, .1), "knit:#3D414C", .125, 1.0, 1.0, [(z, a + .004, b + .004, o) for z, a, b, o in LEG_F], 10, folds=False)
    f.line(L.pt, [(pi / 2, .86), (pi / 2, .5), (pi / 2, .15)], .014, lambda V: w_leg(V[:, 2]), "#E9E45C", 1.0, 8, .0025, True)
    legs(f, sk, .095, .14)
    legs(f, "knit:#F4F1EA", .06, .105, off=.005)
    shoes(f, "canvas:#E9E45C", "#FBF9F2", stripe="#3D414C", lace="#FBF9F2", thick=.028)
    return dict(h=1.64, tint="#E8705E", tints="#E8705E,#6FB3C4,#B08FC8,#F0EADC", walk="jog", idle="idle")


FOLK = dict(StudentF=StudentF, StudentM=StudentM, Kid=Kid, OfficeM=OfficeM, OfficeF=OfficeF, Mother=Mother, FarmerM=FarmerM, GrandmaF=GrandmaF, GrandpaM=GrandpaM,
            HikerM=HikerM, HikerF=HikerF, TouristM=TouristM, TouristF=TouristF, KimonoF=KimonoF, WeaverF=WeaverF, CookM=CookM, DriverM=DriverM, JoggerF=JoggerF)


# ============================================================================ 拿在手里、推在身前的东西：另成一件，跟一根骨头走
GRIP = SH + ARM * (UP + FO + .088)                               # 左手心；右手取镜像
GR = GRIP * [-1, 1, 1]
POLE_AX = A3(0, -1, 0)                                           # 握杖时杖的朝上方向（静止姿势里），小臂平抬后就竖直了
POLE_L = 1.00                                                    # 手心到杖尖
CART = A3(.200, -.385, .860)                                      # 助步车把手（基准骨架尺寸）


def items(coll, mat, rig, only):
    """属性：of 谁的（* 谁都能用）、bone 跟哪根骨头、clips 配哪些动作时画出来。网格都在基准骨架的静止姿势里，照蒙皮画即可。"""
    out = []

    def item(name, of, bone, clips, z="canvas"):
        f = Fig(name)
        f.z = z
        out.append((f, dict(of=of, bone=bone, clips=clips)))
        return f, lambda p, col, k=None, **kw: f.add(p, col, bone, k, **kw)
    c0 = GR + [0, 0, -.004]
    if "OfficeM" in only:                                        # 公文包：手里提着
        f, a = item("OfficeM_case", "OfficeM", "hand.R", "walkBag,idle,bow,wave", "leather")
        c = c0 + [0, 0, -.215]
        a(rbox(c, (.085, .400, .285), .022), "#5E4032")
        a(rbox(c + [0, 0, .050], (.094, .404, .180), .020), "#6E4C3A")
        for y in (-.115, .115):
            a(rbox(c + [-.048, y, -.045], (.008, .030, .040), .003, mid=True), "metal:#D3B36A")
            a(rbox(c + [0, y * .72, .148], (.020, .026, .022), .005, mid=True), "metal:#C9A95E")
        a(sweep([c + [0, y, z] for y, z in ((-.083, .150), (-.074, .195), (-.040, .214), (.040, .214), (.074, .195), (.083, .150))], .0085, 6, up=(1, 0, 0)), "#4E342A")
    if "Mother" in only:                                         # 买菜布袋：葱、面包、番茄
        f, a = item("Mother_bag", "Mother", "hand.R", "walkBag,idle,talk,bow")
        c = c0 + [0, 0, -.330]
        R = []
        for z, x, y in ((-.150, .050, .125), (-.145, .066, .148), (-.02, .085, .165), (.100, .080, .160), (.120, .076, .156), (.118, .070, .150), (.06, .068, .146)):
            u = (np.arange(14) + .5) * TAU / 14
            R.append(c + np.stack([np.sign(np.sin(u)) * np.abs(np.sin(u)) ** .6 * x, -np.sign(np.cos(u)) * np.abs(np.cos(u)) ** .6 * y, z + .008 * np.sin(3 * u) * (z > 0)], 1))
        a(rings(np.array(R), cap=(True, True)), "#EFE6D0", np.r_[np.repeat([.8, .9, 1, 1, 1, .8, .5], 14), .7, .45])
        for s in (1, -1):
            P = [c + [s * .074, y, z] for y, z in ((-.080, .085), (-.070, .20), (-.034, .315), (0, .335), (.034, .315), (.070, .20), (.080, .085))]
            P = np.array(P)
            P[1:-1, 0] = c[0] + s * np.array([.050, .016, .010, .016, .050])
            a(slab(np.stack([P - [0, .011, 0], P + [0, .011, 0]], 1), .004, False), "#D9C7A0")
        for i, (x, y, t) in enumerate(((-.02, -.085, -.16), (.012, -.070, -.30), (.03, -.095, -.05))):                  # 葱
            b = c + [x, y, 0]
            a(sweep([b, b + [0, t * .3, .16], b + [0, t * .7, .26]], [.012, .011, .010], 6), "leather:#F3F2E4", np.r_[np.full(12, 1), np.full(8, .98)])
            for q in (-.05, .03):
                a(sweep([b + [0, t * .68, .25], b + [q * .3, t * 1.0 + q * .3, .33], b + [q * .8, t * 1.5 + q, .37 - abs(q)]], [(.010, .010), (.009, .006), (.002, .002)], 5), "leather:#6E9A4E")
        a(sweep([c + [0, .02, .06], c + [.005, .05, .17], c + [.01, .062, .205]], [.030, .030, .012], 7), "leather:#D9A25E")
        a(ball(c + [-.025, .100, .125], (.034, .036, .032), 8, 5), "leather:#D9533B")
        a(rbox(c + [-.086, 0, .01], (.004, .085, .070), .002, mid=True), "paper:#C96F56")
    if "GrandpaM" in only:                                       # 手杖：手心横握弯柄，杖尖落在地上
        f, a = item("GrandpaM_cane", "GrandpaM", "hand.R", "walkOld,idle,talk,bow", "leather")
        g = c0 + [0, -.0, 0]
        z0 = .012                                                # 站着时手会低几毫米，杖尖留一点余量
        a(sweep([g + [0, .066, -.020], g + [0, .058, .004], g + [0, .030, .012], g + [0, -.030, .010], g + [0, -.056, -.006], g + [0, -.060, -.040], A3(g[0], g[1] - .058, g[2] * .5), A3(g[0], g[1] - .055, z0 + .02)], [.011, .0125, .013, .013, .012, .011, .010, .0092], 7, up=(1, 0, 0)), "#7A4E30")
        a(sweep([A3(g[0], g[1] - .055, z0 + .030), A3(g[0], g[1] - .055, z0)], [.0125, .0135], 7, up=(1, 0, 0)), "rubber:#3A3432")
        a(sweep([A3(g[0], g[1] - .060, g[2] - .055), A3(g[0], g[1] - .060, g[2] - .075)], [.0130, .0130], 7, up=(1, 0, 0)), "metal:#D3B36A")
    if "HikerM" in only:                                         # 金刚杖：五合目买的木杖，八角、烙着印，拴两个小铃
        f, a = item("HikerM_staff", "HikerM", "hand.R", "walkPole,idlePole", "leather")
        # 走路和站着时小臂平抬，手心朝内握竖直的杖：静止姿势里杖就该沿前后方向（小臂转 90° 后变竖直）
        ax = POLE_AX
        P = [GR + ax * t for t in (-POLE_L, -.4, .1, .32)]
        a(sweep(P, [.0125, .0135, .0140, .0145], 8, up=(1, 0, 0)), "#E0C08A")
        for t, h in ((-.30, .030), (-.42, .024), (-.54, .034), (-.66, .022), (.17, .020)):                                # 烙印
            a(sweep([GR + ax * (t - h / 2), GR + ax * (t + h / 2)], [.0146, .0146], 8, up=(1, 0, 0), cap=(False, False)), "#8A5530")
        for t in (.235, .255):
            a(ball(GR + ax * t + [0, 0, .0] + np.cross(ax, [1, 0, 0]) * .020, (.010, .010, .011), 7, 4), "metal:#E3BD58")
        a(sweep([GR + ax * .20, GR + ax * .222], [.0160, .0160], 8, up=(1, 0, 0), cap=(False, False)), "cotton:#C9473E")
    if "KimonoF" in only:                                        # 小手袋：布巾着袋
        f, a = item("KimonoF_purse", "KimonoF", "hand.L", "walkKimono,idleKimono", "kimono")
        ax = POLE_AX * [-1, 1, 1]                                # 前臂平抬时朝下的方向
        dn, sd = -ax, A3(1, 0, 0)
        o = GRIP * 1.0 + dn * .035
        fw = np.cross(sd, dn)
        R = [o + dn * d + np.outer(np.cos((np.arange(10)) * TAU / 10) * r, sd) + np.outer(np.sin((np.arange(10)) * TAU / 10) * r * .72, fw) for d, r in ((.17, .045), (.155, .066), (.10, .070), (.050, .046), (.040, .030), (.022, .040))]
        p = outward(rings(np.array(R), cap=(True, True)))
        a(p, "#C9574E", np.r_[np.repeat([.8, .95, 1, .95, .75, 1.05], 10), .8, .7])
        for s in (1, -1):
            a(sweep([o + dn * .035 + sd * s * .02, o + dn * .010 + sd * s * .024, o - dn * .030 + sd * s * .006], .0042, 5), "canvas:#F0D48A")
    # 手机：谁低头看手机、举手拍照都用这一只
    f, a = item("Phone", "*", "hand.R", "idlePhone,photo", "rubber")
    n_, t_ = A3(math.cos(AA), 0, -math.sin(AA)) * 1.0, ARM * [-1, 1, 1]          # 右手掌心朝向（往身体内侧）、指尖方向
    b_ = np.cross(n_, t_)
    c = SH * [-1, 1, 1] + t_ * (UP + FO + .098) + n_ * .030
    M = np.stack([b_, n_, t_], 1)
    if np.linalg.det(M) < 0:
        M[:, 0] *= -1
    a(rbox((0, 0, 0), (.074, .009, .152), .004).turn(M).move(*c), "#2E3138")
    a(rbox((0, .0050, 0), (.066, .0014, .140), .0006, mid=True).turn(M).move(*c), "plain:#BFD8E2")
    a(rbox((-.020, -.0055, .055), (.022, .004, .026), .002, mid=True).turn(M).move(*c), "metal:#4A4D55")
    if "GrandmaF" in only:                                       # 助步购物车：四个小轮、布箱、可坐的盖、推把
        f, a = item("GrandmaF_cart", "GrandmaF", "root", "walkCart,idleCart")
        x, y0, y1 = .200, CART[1] - .30, CART[1] + .02
        FR = "metal:#B9B4AA"
        for s in (1, -1):
            a(sweep([(s * x, CART[1] + .045, CART[2]), (s * x, CART[1] - .02, CART[2] - .02), (s * x, y1 - .06, .52), (s * x, y1, .10)], .0105, 6), FR)
            a(sweep([(s * x, y1 - .06, .52), (s * x, y0 + .02, .10)], .0095, 6), FR)
            a(sweep([(s * x, CART[1] + .060, CART[2] + .002), (s * x, CART[1] - .012, CART[2] - .003)], .0165, 7), "rubber:#4A3E3A")
            for y in (y0 + .02, y1):
                a(sweep([(s * x - .014, y, .055), (s * x + .014, y, .055)], .055, 10, up=(0, 0, 1)), "rubber:#4B4744")
                a(sweep([(s * x - .016, y, .055), (s * x + .016, y, .055)], .022, 7, up=(0, 0, 1)), "metal:#D8D2C6")
        a(sweep([(-x, CART[1] - .03, CART[2] - .055), (x, CART[1] - .03, CART[2] - .055)], .0085, 6, up=(0, 0, 1)), FR)
        a(sweep([(-x, y1 - .055, .52), (x, y1 - .055, .52)], .0085, 6, up=(0, 0, 1)), FR)
        c = A3(0, (y0 + y1) / 2 - .01, .335)
        a(rbox(c, (.350, .270, .360), .030), "kasuri:#7C5A6E")
        a(rbox(c + [0, -.132, -.04], (.250, .030, .190), .012), "kasuri:#8E6A7E")
        a(rbox(c + [0, 0, .195], (.372, .290, .055), .022), "canvas:#5F4556")
        a(rbox(c + [.02, -.146, .090], (.050, .010, .034), .003, mid=True), "metal:#E3C15A")
        a(ball((-.150, CART[1] - .045, CART[2] - .115), (.020, .017, .026), 7, 4), "towel:#E9C04E")
    for f, pr in out:
        ob = f.build(coll, mat, rig, .6)
        for k, v in pr.items():
            ob[k] = v
        print("  %-14s 三角 %5d" % (f.name, K.tris_of(ob)), flush=True)


# ============================================================================ 动作
FPS = 30
Rx, Ry, Rz = (lambda a: K.rot(a, 0, 0)), (lambda a: K.rot(0, a, 0)), (lambda a: K.rot(0, 0, a))
FWD = A3(0, -1, 0)


def axis_rot(ax, a):
    x, y, z = unit(ax)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def frame3(d, h):
    """主轴 d、铰链轴 h（修正到垂直）→ 正交架。"""
    d = unit(d)
    h = unit(h - (h @ d) * d)
    return np.stack([d, h, np.cross(d, h)], 1)


def aim(d0, h0, d1, h1):
    return frame3(d1, h1) @ frame3(d0, h0).T


def euler(e):
    """(前倾, 向她的左侧倾, 向左转) 角度 → 旋转矩阵。"""
    return Rz(D(e[2])) @ Ry(D(e[1])) @ Rx(D(e[0]))


def two_bone(a, t, l1, l2, pole, leg):
    """两节 IK：返回中间关节、末端、铰链轴。"""
    v = t - a
    d = np.linalg.norm(v)
    m = l1 + l2
    k = min(d, m * .9995)
    u = v / max(d, 1e-9)
    q = pole - (pole @ u) * u
    q = unit(q)
    x = (l1 * l1 - l2 * l2 + k * k) / (2 * k)
    y = math.sqrt(max(l1 * l1 - x * x, 0))
    mid = a + u * x + q * y
    return mid, a + u * k, np.cross(q, u) if leg else np.cross(u, q), d / m


STRETCH, CUR = [], [""]


def solve(p):
    """一帧姿势 → 每根骨头的 3×4 矩阵（作用在静止网格上）。
    p：hip 髋的偏移；hips/chest/head 世界欧拉角；feet {L,R: (踝位置, 脚旋转, 脚趾弯)}；arms {L,R: ("fk", 前摆, 外展, 内旋, 屈肘, 小臂旋, 手矩阵或 None) 或 ("ik", 腕位置, 肘朝向, 手旋转)}；clav {L,R: (上耸, 前伸)}。"""
    R, T = np.tile(np.eye(3), (NB, 1, 1)), REST.copy()
    I = IDX
    eh, ec, ed = (np.array(p[k], float) for k in ("hips", "chest", "head"))

    def put(n, r, t):
        R[I[n]], T[I[n]] = r, t

    def child(n):
        i = I[n]
        j = PAR[i]
        return T[j] + R[j] @ (REST[i] - REST[j])
    put("hips", euler(eh), REST[I["hips"]] + p["hip"])
    es = p.get("spine", (eh + ec) / 2)
    put("spine", euler(es), child("spine"))
    put("chest", euler(ec), child("chest"))
    put("neck", euler(ec * .45 + ed * .55), child("neck"))
    put("head", euler(ed), child("head"))
    for k, s in (("L", 1), ("R", -1)):
        m = A3(s, 1, 1)
        up, fw = p.get("clav", {}).get(k, (0, 0))
        put("clavicle." + k, R[I["chest"]] @ Ry(-s * D(up)) @ Rz(-s * D(fw)), child("clavicle." + k))
        d0, h0 = ARM * m, OUTV * m * s                             # h0 都大致朝 +X：绕它转负角就是往前屈
        a, q = child("upperarm." + k), p["arms"][k]
        if q[0] == "fk":
            _, flex, abd, tw, el, ft, hand = q
            r = R[I["chest"]] @ Rx(-D(flex)) @ Ry(s * (AA - D(abd))) @ axis_rot(d0, s * D(tw))
            put("upperarm." + k, r, a)
            r = r @ axis_rot(h0, -D(el))
            put("forearm." + k, r @ axis_rot(d0, s * D(ft)), child("forearm." + k))
            put("hand." + k, R[I["forearm." + k]] if hand is None else hand, child("hand." + k))
        else:
            _, w, pole, hand = q
            mid, end, h, st = two_bone(a, np.asarray(w, float), UP, FO, unit(np.asarray(pole, float)), False)
            STRETCH.append((CUR[0], "arm", st))
            put("upperarm." + k, aim(d0, h0, mid - a, h), a)
            r = aim(d0, h0, end - mid, h)
            d1 = unit(end - mid)
            rel = r.T @ hand                                     # 手相对小臂的自转，一半分给小臂，手腕才不会拧成麻花
            x = rel @ h0
            x = x - (x @ d0) * d0
            tw = math.atan2(np.cross(h0, x) @ d0, h0 @ x)
            put("forearm." + k, axis_rot(d1, .55 * tw) @ r, mid)
            put("hand." + k, hand, end)
        a = child("thigh." + k)
        w, rf, toe = p["feet"][k]
        pole = R[I["hips"]] @ Rz(D(4) * s) @ FWD * .5 + Rz(math.atan2(rf[1, 0], rf[0, 0])) @ FWD * .5
        th, sh, ft = (REST[I[n + "." + k]] for n in ("thigh", "shin", "foot"))
        l1, l2 = np.linalg.norm(sh - th), np.linalg.norm(ft - sh)
        mid, end, h, st = two_bone(a, np.asarray(w, float), l1, l2, unit(pole + p.get("knee", 0) * A3(s, 0, 0)), True)
        STRETCH.append((CUR[0], "leg", st))
        put("thigh." + k, aim(sh - th, A3(1, 0, 0), mid - a, h), a)
        put("shin." + k, aim(ft - sh, A3(1, 0, 0), end - mid, h), mid)
        put("foot." + k, rf, end)
        put("toe." + k, rf @ Rx(D(toe)), child("toe." + k))
    return np.concatenate([R, (T - np.einsum("nij,nj->ni", R, REST))[..., None]], 2)


ANK, TOE = {k: REST[IDX["foot." + k]] for k in "LR"}, {k: REST[IDX["toe." + k]] for k in "LR"}
HEEL = lambda k: A3(ANK[k][0], .056, 0.0)                          # 脚跟着地点
BALL = lambda k: A3(TOE[k][0], TOE[k][1], 0.0)                    # 前脚掌的支点


def hermite(a, b, va, vb, t):
    return (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * va + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * vb


def foot_path(k, ph, g):
    """步态里的一只脚。ph 0 = 脚跟着地；0–S 踩在地上、相对身体匀速后退；S–1 摆回来。
    支撑期分三段：绕脚跟放平 → 整脚踩实 → 绕前脚掌抬跟。支点钉死，所以不滑。"""
    s = 1 if k == "L" else -1
    S, d = g["S"], g["dist"]
    yaw = Rz(s * D(g["out"]))
    x0 = s * g["w"] - ANK[k][0]                                  # 把脚挪到想要的左右位置

    def stance(q):
        y = -S * d / 2 + g["c"] + q * d                           # 放平时踝的前后位置
        off = A3(x0 + ANK[k][0], y, 0)
        u = q / S
        a = -g["hs"] * (1 - sm(0, g["flat"], u)) if g["hs"] >= 0 else 0
        b = g["to"] * np.clip((u - g["up"]) / (1 - g["up"]), 0, 1) ** 1.7
        z = ANK[k] - [ANK[k][0], ANK[k][1], 0]
        if a < 0:
            pv = HEEL(k) - [ANK[k][0], ANK[k][1], 0]
        else:
            pv = BALL(k) - [ANK[k][0], ANK[k][1], 0]
        r = yaw @ Rx(D(a + b))
        an = off + yaw @ pv + r @ (z - pv)
        return an, a + b, -b if b > 0 else 0.0
    ph %= 1
    if ph <= S:
        an, pit, toe = stance(ph)
        return an, yaw @ Rx(D(pit)), toe
    t = (ph - S) / (1 - S)
    e = 1e-3
    a0, p0, _ = stance(S)
    a1, p1, _ = stance(0)
    v0, v1 = (a0 - stance(S - e)[0]) / e * (1 - S), (stance(e)[0] - a1) / e * (1 - S)
    w0, w1 = (p0 - stance(S - e)[1]) / e * (1 - S), (stance(e)[1] - p1) / e * (1 - S)
    an = hermite(a0, a1, v0 * g.get("vk", 1), v1, t)
    an[2] += g["lift"] * (t * (1 - t) * 4) ** 1.0 * (1.25 - .5 * t)
    an[0] += -s * g.get("arc", .012) * math.sin(pi * t)
    pit = hermite(p0, p1, w0 * .35, w1 * .2, t) + g.get("dors", 0) * math.sin(pi * t)
    toe = -p0 * (1 - sm(.04, .55, t))
    r = Rx(D(pit))                                               # 前掌和脚尖都不许低于地面：不够就整只往上让一点
    tz = min((an + r @ (BALL(k) - ANK[k]))[2], (an + r @ (BALL(k) - ANK[k] + Rx(D(toe)) @ A3(0, -.075, 0)))[2])
    an[2] += max(.012 * math.sin(pi * t) - tz, 0)
    return an, yaw @ r, toe


GAIT = dict(S=.61, out=6, w=.062, c=.075, hs=20, to=52, flat=.20, up=.55, lift=.028, bob=.021, bobp=.31, sway=.020, tilt=3, list=4.0, twist=6, chest=(3.5, 1.2, 6.5), head=(1.0, .3, 1.0), arm=(24, 24, 7, 14, 18), lag=.04, dors=-6)


def gait(**over):
    """步态 → 逐帧姿势。arm = (前摆, 后摆, 外展, 基本屈肘, 前摆时多屈)。髋的高度先照经验给，再压到两条腿都够得着为止。"""
    g = {**GAIT, **over}
    n, F = g["n"], []
    feet = [{"L": foot_path("L", i / n, g), "R": foot_path("R", i / n + .5, g)} for i in range(n)]
    ang = lambda i: i / n * TAU
    z = np.array([g["bob"] * math.cos(2 * (ang(i) - g["bobp"] * TAU)) for i in range(n)])
    rot = lambda i: ((g["tilt"] + 1.0 * math.cos(2 * ang(i) - 1.0)), -g["list"] * math.sin(ang(i) + .35), -g["twist"] * math.cos(ang(i) - .12))
    sway = np.array([g["sway"] * math.sin(ang(i) + .25) for i in range(n)])
    top = 9.0                                                    # 髋最高能到哪儿
    for i in range(n):
        r = euler(rot(i))
        for k in "LR":
            h = r @ (REST[IDX["thigh." + k]] - REST[IDX["hips"]]) + REST[IDX["hips"]] + [sway[i], 0, 0]
            q = feet[i][k][0] - h
            lim = (np.linalg.norm(REST[IDX["shin." + k]] - REST[IDX["thigh." + k]]) + np.linalg.norm(REST[IDX["foot." + k]] - REST[IDX["shin." + k]])) * g.get("reach", .997)
            top = min(top, q[2] + math.sqrt(lim ** 2 - q[0] ** 2 - q[1] ** 2) - z[i])
    base = min(top, -g.get("drop", .0))
    g["z0"] = base
    for i in range(n):
        a = ang(i)
        c, hd = g["chest"], g["head"]
        arms = {}
        for k, s in (("L", 1), ("R", -1)):
            w = -s * math.cos(a - g["lag"] * TAU)                 # 左脚在前时左臂在后
            af, ab, ax, el, ee = g["arm"]
            fl = (af if w > 0 else ab) * w + g.get("armoff", 2)
            we = -s * math.cos(a - (g["lag"] + .05) * TAU)
            arms[k] = ("fk", fl, ax + 1.5 * abs(w), g.get("armtw", 12), el + ee * (.5 + .5 * we), 8, None)
        P = dict(hip=A3(sway[i], g.get("hy", 0), base + z[i]), hips=rot(i), chest=(c[0] + .8 * math.cos(2 * a - .6), c[1] * math.sin(a + .3), c[2] * math.cos(a - .30)),
                 head=(hd[0] - .8 * math.cos(2 * a - .6), hd[1] * math.sin(a), hd[2] * math.cos(a - .5)), feet=feet[i], arms=arms, clav={})
        if g.get("spine"):
            P["spine"] = (np.array(P["hips"]) + P["chest"]) / 2 + [g["spine"], 0, 0]
        if g.get("fix"):
            g["fix"](P, i / n, g)
        F.append(solve(P))
    return np.array(F), g


def hang(pit=0.0, yaw=0.0, roll=0.0):
    """手垂着、手指朝下的朝向；pit>0 往前翘。"""
    return Rz(D(yaw)) @ Ry(D(roll)) @ Rx(-D(pit))


def hand_rot(k, f, n):
    """按指尖方向 f、手心方向 n 定手的朝向。"""
    s = 1 if k == "L" else -1
    d0, n0 = ARM * [s, 1, 1], A3(-s * math.cos(AA), 0, -math.sin(AA))
    return aim(d0, n0, np.array(f, float), np.array(n, float))


def bag_arm(P, ph, g):
    """右手提着东西：手臂只轻轻晃，手始终朝下。"""
    a = ph * TAU
    w = math.cos(a - .5)
    P["arms"]["R"] = ("fk", 2 + 7 * w, 9.5, 6, 7 + 2 * w, 0, hang(4 * math.cos(a - 1.1), 0, 2))
    P["clav"]["R"] = (-3, 0)
    P["chest"] = (P["chest"][0], P["chest"][1] + 1.8, P["chest"][2] * .8)


def cane_arm(P, ph, g):
    """右手拄杖：杖和左脚一起落地、一起钉在地上。"""
    q, S, d = ph % 1, g["S"] * .97, g["dist"]
    h = GR[2]                                                    # 手心离地（杖长）
    y0 = -d * S / 2 + g["c"] - .10
    if q <= S:
        y, lift = y0 + q * d, 0
    else:
        t = (q - S) / (1 - S)
        y, lift = hermite(y0 + S * d, y0, d * (1 - S), d * (1 - S), t), .045 * math.sin(pi * t)
    hy = -.13 + (y + .13) * .42 + g.get("caney", 0)              # 手跟着杖走一点，杖就前后倾一点
    tilt = math.atan2(y - hy, h)
    grip = A3(-.255, hy, h * math.cos(tilt) + lift - .010)
    r = Rx(tilt * -1.0) @ Rz(D(-4))
    P["arms"]["R"] = ("ik", grip - r @ (GR - REST[IDX["hand.R"]]), (-.45, 1, -.2), r)
    P["clav"]["R"] = (3, 3)


def pole_arm(P, ph, g):
    """右手握杖：小臂平抬，杖竖着，和左脚一起落地。"""
    q, S, d = ph % 1, g["S"] * .80, g["dist"]
    y0 = -d * S / 2 + g["c"] - .20
    if q <= S:
        y, lift = y0 + q * d, 0
    else:
        t = (q - S) / (1 - S)
        y, lift = hermite(y0 + S * d, y0, d * (1 - S), d * (1 - S), t), .10 * math.sin(pi * t)
    hy = -.33 + (y - y0 - S * d / 2) * .28
    pole_hold(P, A3(-.265 + 0, y, lift), hy)


def pole_hold(P, tip, hy, x=-.262):
    dz = math.sqrt(POLE_L ** 2 - (hy - tip[1]) ** 2 - (x - tip[0]) ** 2)
    up = unit(A3(x, hy, tip[2] + dz) - tip)
    r = aim(POLE_AX, A3(1, 0, 0), up, A3(1, .10, 0))
    grip = tip + up * POLE_L
    P["arms"]["R"] = ("ik", grip - r @ (GR - REST[IDX["hand.R"]]), (-.55, .55, -1), r)


def kimono_arms(P, a=0.0, breathe=0.0):
    """两手在身前交叠，左手挎着小袋。"""
    c = A3(P["hip"][0] * .8, P["hip"][1], P["hip"][2])
    for k, s, w, f in (("L", 1, (.085, -.225, 1.085), (-.93, -.36, .02)), ("R", -1, (-.080, -.250, 1.070), (.93, -.34, .06))):
        r = aim(ARM * [s, 1, 1], A3(0, -1, 0), np.array(f), A3(0, .12 if k == "L" else .35, 1))
        P["arms"][k] = ("ik", c + w + [0, .004 * math.sin(a), breathe + .004 * math.cos(2 * a)], (s * .55, .55, -1), r)


def cart_arms(P):
    for k, s in (("L", 1), ("R", -1)):
        r = Rz(D(-s * 4)) @ Rx(D(-34)) @ Ry(D(s * 14))
        g = GRIP * [s, 1, 1]
        P["arms"][k] = ("ik", CART * [s, 1, 1] + [0, .012, .012] - r @ (g - REST[IDX["hand." + k]]), (s * .5, .9, -.6), r)
        P["clav"][k] = (2, 8)


# ---------------------------------------------------------------- 站着、坐着
def track(n, keys, loop=True, sg=3.2):
    """关键值 [(秒, 值…)] → 逐帧曲线：折线再磨圆，起落自然；loop 时首尾相接。"""
    k = np.array([(q[0], *np.atleast_1d(q[1]).astype(float)) if len(q) == 2 else q for q in keys], float)
    t, r = np.arange(n) / FPS, int(sg * 4)
    v = np.stack([np.interp(t, k[:, 0], k[:, i], period=n / FPS if loop else None) for i in range(1, k.shape[1])], 1)
    w = np.exp(-.5 * (np.arange(-r, r + 1) / sg) ** 2)
    w /= w.sum()
    q = np.pad(v, ((r, r), (0, 0)), "wrap" if loop else "edge")
    out = np.stack([np.convolve(q[:, i], w, "valid") for i in range(v.shape[1])], 1)
    return out if out.shape[1] > 1 else out[:, 0]


FEET = {"L": (A3(.100, -.012, .085), 9), "R": (A3(-.098, .030, .085), -13)}


def stand(shift=0.0, breathe=0.0, look=(0, 0, 0), lean=0.0, turn=0.0):
    """站姿：shift −1…1 重心在右脚／左脚；look 头的 (低头, 歪头, 转头)。脚钉在地上，膝盖跟着重心自己弯。"""
    s = shift
    P = dict(hip=A3(.034 * s, .010 + lean * .0016, -.017 - .006 * abs(s)), hips=(2.0 + lean * .35, -3.4 * s, turn * .35 + 1.5 * s), chest=(1.0 + lean - 1.0 * breathe, 1.6 * s, turn),
             head=(2 + look[0], .5 * s + look[1], look[2]), clav={"L": (1.2 * breathe, 0), "R": (1.2 * breathe, 0)}, arms={}, feet={})
    for i, k in enumerate("LR"):
        p, yaw = FEET[k]
        P["feet"][k] = (p, Rz(D(yaw)), 0.0)
    for k, q in (("L", 1), ("R", -1)):
        P["arms"][k] = ("fk", 3 + .8 * breathe - lean * .9, 8 + 1.2 * q * s + .5 * breathe, 14, 13, 6, None)
    return P


def arm_pose(k, P):
    """某条手臂此刻（正运动学）的手腕位置和手的朝向，给“从垂下到举起”的过渡当起点。"""
    M = solve(P)
    i = IDX["hand." + k]
    return M[i, :, :3] @ REST[i] + M[i, :, 3], M[i, :, :3]


def reach(P, k, w, tgt, pole, hand, pole0=None):
    """把手从现在的位置带到 tgt：w 0…1，中途走弧线；手的朝向一起转过去。"""
    if w <= 1e-4:
        return
    s = 1 if k == "L" else -1
    p0, r0 = arm_pose(k, P)
    q = p0 * (1 - w) + np.asarray(tgt, float) * w + A3(s * .05, -.05, 0) * math.sin(pi * w)
    d, e = r0[:, 0] * (1 - w) + hand[:, 0] * w, r0[:, 2] * (1 - w) + hand[:, 2] * w
    r = np.stack([unit(d), np.cross(unit(e - (e @ unit(d)) * unit(d)), unit(d)), unit(e - (e @ unit(d)) * unit(d))], 1)
    pl = unit(A3(s * .12, 1, -.1) if pole0 is None else pole0) * (1 - w) + unit(np.asarray(pole, float)) * w
    P["arms"][k] = ("ik", q, pl, r)


def c_idle():
    n = 240
    sh = track(n, [(0, .15), (1.0, .9), (3.4, .9), (4.4, -.85), (7.2, -.85)], sg=9)
    lk = track(n, [(0, 0, 0, 0), (1.2, 0, 0, 2), (1.9, -2, 1, 26), (3.1, -1, 1, 24), (3.8, 2, 0, -4), (4.8, 1, -1, -20), (5.9, 4, -1, -26), (6.6, 3, 0, -6), (7.4, 0, 0, 0)], sg=5)
    F = []
    for i in range(n):
        b = -math.cos(i / n * TAU * 2)
        F.append(solve(stand(sh[i], b, lk[i], 0, lk[i][2] * .12)))
    return np.array(F)


def c_phone():
    n = 240
    sh = track(n, [(0, -.5), (3.6, -.6), (4.6, .5), (7.2, .6)], sg=9)
    up = track(n, [(0, 0), (3.2, 0), (3.7, 1), (5.0, 1), (5.5, 0)], sg=4)                                       # 抬头看一眼
    lk = track(n, [(0, -3), (3.4, -2), (3.9, 20), (4.7, 16), (5.3, -4)], sg=5)
    F = []
    for i in range(n):
        t = i / n
        P = stand(sh[i], -math.cos(t * TAU * 2), (24 * (1 - up[i]) - 1, 1.5, lk[i]), 2.5, -3)
        c = P["hip"] * [1, 1, .6]
        tap = .004 * math.sin(t * TAU * 24) * (1 - up[i]) * (math.sin(t * TAU * 3) > -.2)
        rock = 1.2 * math.sin(t * TAU * 2)
        reach(P, "R", 1, c + [-.085, -.268, 1.115 + .02 * up[i]], (-.75, .35, -1), hand_rot("R", (.36, -.52, .74), (.10, .82, .56)) @ Rx(D(rock)))
        reach(P, "L", 1, c + [.120, -.245 + .003 * math.sin(t * TAU * 2), 1.055 + tap], (.8, .35, -1), hand_rot("L", (-.72, -.42, .52), (-.35, .42, .82)))
        F.append(solve(P))
    return np.array(F)


def c_talk():
    n = 240
    sh = track(n, [(0, -.3), (2.2, -.5), (3.2, .4), (6.0, .5), (7.2, -.2)], sg=9)
    lk = track(n, [(0, 1, 0, 3), (.8, 5, 2, 5), (1.3, 0, 2, 5), (2.4, 4, -1, 2), (3.0, 0, -3, 7), (4.4, 3, 1, 4), (5.0, 7, 1, 4), (5.4, 1, 1, 4), (6.4, 2, 3, 0)], sg=3.5)
    rw = track(n, [(0, 0), (.35, 0), (1.1, 1), (5.2, 1), (6.1, 0)], sg=5)
    rp = track(n, [(0, 0, 0, 0), (1.1, 0, 0, 0), (1.6, .05, -.04, .06), (2.1, -.05, -.02, -.01), (2.6, -.10, -.05, .05), (3.1, .02, 0, -.02), (3.6, -.04, -.07, .03), (4.2, -.12, -.03, .07), (4.8, .0, 0, 0)], sg=3.5)
    lw = track(n, [(0, 0), (2.4, 0), (3.0, 1), (4.6, 1), (5.4, 0)], sg=5)
    lp = track(n, [(0, 0, 0, 0), (3.0, 0, 0, 0), (3.5, .05, -.05, .05), (4.1, .10, -.02, .02), (4.6, 0, 0, 0)], sg=3.5)
    F = []
    for i in range(n):
        t = i / n
        P = stand(sh[i], -math.cos(t * TAU * 2), lk[i], 1.5, 4 * rw[i] - 5 * lw[i] * .6)
        c = P["hip"] * [1, 1, .5]
        op = .5 + .5 * math.sin(t * TAU * 3 + 1)
        reach(P, "R", rw[i], c + [-.165, -.305, 1.110] + rp[i], (-.28, .7, -1), hand_rot("R", (.12 - .25 * op, -.86, .42), (.55 - .2 * op, .10, .75)))
        reach(P, "L", lw[i], c + [.170, -.290, 1.075] + lp[i], (.28, .7, -1), hand_rot("L", (-.05, -.88, .34), (-.60, .05, .78)))
        F.append(solve(P))
    return np.array(F)


def c_photo():
    n = 150
    w = track(n, [(0, 0), (.25, 0), (1.05, 1), (3.9, 1), (4.65, 0)], sg=4)
    lk = track(n, [(0, 0, 0, 0), (.3, 6, 0, 0), (1.1, -1, 4, 0), (3.8, -2, 4, 0), (4.3, 4, 0, 0), (4.8, 0, 0, 0)], sg=4)
    ln = track(n, [(0, 0), (1.0, -1.5), (1.9, 1.5), (3.8, 0), (4.7, 0)], sg=8)
    F = []
    for i in range(n):
        t = i / FPS
        P = stand(.15, -math.cos(i / n * TAU), lk[i], ln[i])
        c = P["hip"] * [1, 1, .4]
        z = .006 * math.sin(t * 2.1) * w[i]
        reach(P, "R", w[i], c + [-.052, -.345, 1.392 + z], (-.60, .15, -1), hand_rot("R", (.30, -.16, .94), (.16, .97, .12)))
        reach(P, "L", w[i], c + [.112, -.320, 1.318 + z], (.60, .15, -1), hand_rot("L", (-.62, -.30, .72), (-.10, .80, .55)))
        F.append(solve(P))
    return np.array(F)


def c_bow():
    n = 78
    b = track(n, [(0, 0), (.15, 0), (.85, 1), (1.35, 1), (2.25, 0)], False, 3.5)
    F = []
    for i in range(n):
        q = b[i]
        P = stand(.15 * (1 - q), 0, (30 * q, 0, 0), 0)
        P["hip"] = P["hip"] + A3(0, .085, -.004) * q
        P["hips"] = (2 + 20 * q, *P["hips"][1:])
        P["chest"] = (1 + 36 * q, *P["chest"][1:])
        for k, s in (("L", 1), ("R", -1)):                       # 两手滑到大腿前
            reach(P, k, sm(0, 1, q) * .999, A3(s * .120, -.215, .842), (s * .5, .9, 0), Rx(D(-24)) @ Ry(D(s * 16)))
        F.append(solve(P))
    return np.array(F)


def c_wave():
    n = 84
    w = track(n, [(0, 0), (.12, 0), (.62, 1), (2.05, 1), (2.6, 0)], False, 3.2)
    F = []
    for i in range(n):
        t, q = i / FPS, w[i]
        P = stand(.15 - .5 * q, 0, (-3 * q, -5 * q, -6 * q), 0, -4 * q)
        a = math.sin((t - .6) * TAU * 1.9) * q
        P["clav"]["R"] = (7 * q, 0)
        d = A3(-.10 - .26 * a, -.16, 1)
        reach(P, "R", q, A3(-.300 - .055 * a, -.190, 1.470), (-.75, .30, -1), hand_rot("R", d, (0, -1, -.12)))
        F.append(solve(P))
    return np.array(F)


SEAT = .42


def sit_base(b=0.0, lean=2.0, sw=0.0, look=(0, 0, 0)):
    P = dict(hip=A3(.010 * sw, 0, SEAT + .088 - .885), hips=(-8 + lean * .5, -1.0 * sw, 0), chest=(lean - .8 * b, 1.5 * sw, 0), head=(3 + look[0], look[1], look[2]), clav={"L": (1.1 * b, 0), "R": (1.1 * b, 0)}, arms={}, feet={}, knee=.12)
    for k, s in (("L", 1), ("R", -1)):
        P["feet"][k] = (A3(s * .105, -.440 + .02 * s, .085), Rz(D(s * 8)), 0.0)
    return P


def c_sit():
    n = 240
    lk = track(n, [(0, 0, 0, 0), (1.0, 2, 1, 10), (2.4, 0, 2, 24), (3.6, 3, 0, 4), (4.6, 9, -1, -8), (6.0, 2, -2, -20), (7.2, 1, 0, -3)], sg=6)
    sw = track(n, [(0, 0), (2.5, .8), (5.0, -.8), (7.4, 0)], sg=10)
    rub = track(n, [(0, 0), (3.6, 0), (4.0, 1), (4.5, 0), (5.0, 1), (5.5, 0)], sg=4)
    ft = track(n, [(0, 0), (1.2, 0), (1.7, 1), (2.6, 1), (3.1, 0)], sg=4)
    F = []
    for i in range(n):
        b = -math.cos(i / n * TAU * 2)
        P = sit_base(b, 3 + 1.5 * rub[i], sw[i], lk[i])
        for k, s in (("L", 1), ("R", -1)):
            P["arms"] = {**{q: ("fk", 20, 9, 14, 40, 6, None) for q in "LR"}, **P["arms"]}
            reach(P, k, 1, A3(s * .092, -.255 - (.060 * rub[i] if s < 0 else 0), .612 + .004 * b), (s * .8, .9, 0), hand_rot(k, (-s * .30, -.92, -.18), (-s * .10, .10, -1)))
        r = Rx(-D(16 * ft[i]))                                   # 左脚尖点一点
        pv = HEEL("L") - ANK["L"]
        a, r0, _ = P["feet"]["L"]
        P["feet"]["L"] = (a + r0 @ (pv - r @ pv), r0 @ r, 0.0)
        F.append(solve(P))
    return np.array(F)


WHEEL = (A3(0, -.470, .745), .185, 32)                          # 方向盘：圆心、半径、往后仰的角度（度，0 为竖直面）


def c_drive():
    n = 120
    st = track(n, [(0, 0), (.8, 9), (1.8, -2), (2.7, -10), (3.5, 0)], sg=7)
    lk = track(n, [(0, 0), (.9, 5), (2.6, -7), (3.5, 0)], sg=7)
    c, r, tl = WHEEL
    ax = unit(A3(0, math.cos(D(tl)), math.sin(D(tl))))            # 盘面朝司机的法线
    F = []
    for i in range(n):
        b = -math.cos(i / n * TAU)
        P = sit_base(b, -7, .15 * math.sin(i / n * TAU), (4, 0, lk[i]))
        P["hips"] = (-14, 0, 0)
        for k, s in (("L", 1), ("R", -1)):
            P["feet"][k] = (A3(s * .105, -.600 - .03 * (s < 0), .100), Rz(D(s * 5)) @ Rx(-D(16)), 0.0)
            a = D(st[i]) + s * D(68)                             # 九点、三点往上一点
            u = Rx(-D(tl)) @ A3(math.sin(a), 0, math.cos(a))
            g = c + u * r
            f = unit(-ax * .72 + A3(-s * .35, 0, .30))
            h = hand_rot(k, f, unit(A3(-s * .75, .25, -.45)))
            P["arms"][k] = ("ik", g + ax * .030 + A3(0, 0, .012) - h @ (GRIP * [s, 1, 1] - REST[IDX["hand." + k]]), (s * .45, .5, -1), h)
            P["clav"][k] = (0, 6)
        F.append(solve(P))
    return np.array(F)


def c_ride(grip, feet, lean=5.0, fore=0.0):
    """骑两轮车：双手搭在车把上，脚踩踏板。grip、feet 都从坐垫量起（米）：把手、左右脚掌着力处；fore 往前坐多少。"""
    n = 120
    lk = track(n, [(0, 0), (.9, 7), (2.6, -9), (3.5, 0)], sg=7)
    F = []
    for i in range(n):
        b = -math.cos(i / n * TAU)
        P = sit_base(b, lean, .25 * math.sin(i / n * TAU), (-lean * .6, 0, lk[i]))
        P["hip"] = P["hip"] + [0, -fore, 0]
        for k, s in (("L", 1), ("R", -1)):
            x, y, z = feet[k]
            P["feet"][k] = (A3(s * x, y + .085, z + SEAT + .090), Rz(D(s * 6)), 0.0)
            h = hand_rot(k, (-s * .12, -.90, -.34), (0, -.30, -1))
            P["arms"][k] = ("ik", A3(s * grip[0], grip[1], grip[2] + SEAT + .020) - h @ (GRIP * [s, 1, 1] - REST[IDX["hand." + k]]), (s * .55, .5, -1), h)
            P["clav"][k] = (1, 5)
        F.append(solve(P))
    return np.array(F)


def c_work():
    n = 180
    sh = track(n, [(0, .2), (1.5, .5), (3.2, -.5), (5.0, -.1)], sg=9)
    lk = track(n, [(0, 27, 0, 0), (1.6, 29, 1, 7), (3.0, 26, 0, -6), (3.9, 10, 0, -12), (4.6, 24, 0, 0)], sg=6)
    mv = track(n, [(0, 1), (2.8, 1), (3.3, 0), (4.3, 0), (4.8, 1)], sg=4)                                         # 中间停下来看一眼、把东西推开
    ps = track(n, [(0, 0), (3.0, 0), (3.6, 1), (4.4, 0)], sg=5)
    F = []
    for i in range(n):
        t = i / FPS
        P = stand(sh[i], -math.cos(i / n * TAU * 2), lk[i], 13, 2 * math.sin(i / n * TAU))
        q = t * TAU * 1.5
        a = A3(-.110 - .07 * ps[i], -.330 + .035 * math.cos(q) * mv[i], 1.020 + .028 * max(math.sin(q), 0) * mv[i] - .004)
        b = A3(.115 + .015 * math.sin(q / 3), -.325 - .012 * math.cos(q / 3), 1.012)
        reach(P, "R", 1, a, (-.6, .8, -.6), hand_rot("R", (.42, -.82, -.30), (.35, .10, -.92)))
        reach(P, "L", 1, b, (.6, .8, -.6), hand_rot("L", (-.55, -.74, -.28), (-.30, .05, -.95)))
        F.append(solve(P))
    return np.array(F)


def idle_with(fix, n=180, look=None, lean=0.0):
    lk = track(n, look or [(0, 0, 0, 0), (1.0, 0, 1, 14), (2.4, -1, 1, 18), (3.4, 2, -1, -12), (4.8, 1, 0, -8), (5.6, 0, 0, 0)], sg=6)
    sh = track(n, [(0, .1), (1.4, .5), (3.6, -.5), (5.4, 0)], sg=9)
    F = []
    for i in range(n):
        P = stand(sh[i], -math.cos(i / n * TAU * 2), lk[i], lean)
        fix(P, i / n)
        F.append(solve(P))
    return np.array(F)


def clips():
    """名字 → (帧数组, 每循环前进米数, 是否循环)。"""
    W = lambda **k: lambda: (lambda q: (q[0], q[1]["dist"], True))(gait(**k))
    S_ = lambda fn, loop=True: lambda: (fn(), 0, loop)
    old = dict(n=40, dist=.74, S=.68, w=.080, c=.050, hs=9, to=34, flat=.16, up=.62, lift=.018, bob=.007, sway=.026, tilt=9, list=3, twist=4, chest=(24, 2.0, 4), head=(8, .6, 1), arm=(12, 10, 10, 24, 8), reach=.975, spine=3, hy=.045, drop=.03, out=11, dors=-3)
    C = dict(
        walk=W(n=32, dist=1.34),
        walkF=W(n=31, dist=1.20, S=.61, w=.045, c=.066, hs=17, to=54, lift=.030, sway=.021, list=5.2, twist=7.5, chest=(2.2, 1.6, 6), arm=(17, 15, 5.5, 16, 12), out=4),
        walkOld=W(**old, fix=cane_arm),
        walkKid=W(n=24, dist=1.18, S=.55, c=.050, hs=15, to=58, lift=.060, bob=.026, bobp=.33, sway=.016, list=4, twist=9, chest=(3, 2.5, 10), head=(-1, 2.5, 2), arm=(36, 34, 11, 22, 26), out=5, w=.066, reach=.985),
        walkBag=W(n=32, dist=1.16, c=.066, fix=bag_arm),
        walkKimono=W(n=28, dist=.70, S=.64, w=.042, c=.035, hs=6, to=27, flat=.14, up=.64, lift=.012, bob=.007, sway=.013, list=2.6, twist=5, chest=(3.5, .8, 2.5), head=(3, .4, .6), out=-5, dors=-2, reach=.988, fix=lambda P, q, g: kimono_arms(P, q * TAU)),
        walkCart=W(**{**old, "n": 38, "dist": .70, "w": .070, "chest": (27, 1.4, 2.5), "head": (6, .5, .8)}, fix=lambda P, q, g: cart_arms(P)),
        walkPole=W(n=34, dist=1.22, c=.070, chest=(8, 1.5, 5), tilt=5, head=(3, .4, 1), lift=.040, arm=(20, 18, 11, 18, 16), fix=pole_arm),
        jog=W(n=21, dist=1.78, S=.34, w=.045, c=.045, hs=7, to=50, flat=.18, up=.42, lift=.20, bob=.022, bobp=.435, sway=.010, tilt=9, list=4, twist=9, chest=(9, 1.5, 11), head=(3, .5, 1.5), arm=(38, 42, 10, 84, 14), armoff=-4, armtw=24, lag=.02, out=4, dors=-10, reach=.992, vk=.6),
        idle=S_(c_idle), idlePhone=S_(c_phone), talk=S_(c_talk), photo=S_(c_photo), bow=S_(c_bow, False), wave=S_(c_wave, False), sit=S_(c_sit), sitDrive=S_(c_drive), work=S_(c_work),
        sitCub=S_(lambda: c_ride((.275, -.560, .165), dict(L=(.200, -.195, -.565), R=(.200, -.195, -.565)), 11.0, .115)),
        idleKimono=S_(lambda: idle_with(lambda P, q: kimono_arms(P, 0, .003 * math.sin(q * TAU * 2)))),
        idleCart=S_(lambda: idle_with(lambda P, q: (P.update(hips=(P["hips"][0] + 8, *P["hips"][1:]), chest=(P["chest"][0] + 23, *P["chest"][1:]), hip=P["hip"] + [0, .040, -.012]), P.update(spine=(np.array(P["hips"]) + P["chest"]) / 2 + [5, 0, 0]), cart_arms(P)), look=[(0, 6, 0, 0), (1.0, 5, 1, 16), (2.4, 3, 1, 22), (3.4, 9, -1, -10), (4.8, 6, 0, -14), (5.6, 6, 0, 0)])),
        idlePole=S_(lambda: idle_with(lambda P, q: pole_hold(P, A3(-.285, -.360, 0), -.325), look=[(0, -3, 0, 0), (1.0, -6, 1, 14), (2.6, -8, 1, 20), (3.6, 0, -1, -14), (4.8, -4, 0, -10), (5.6, -3, 0, 0)], lean=1.0)))
    out = {}
    for k, fn in C.items():
        CUR[0] = k
        out[k] = fn()
    return out


def write_anim(out):
    """写 people-anim.json / .bin。骨头顺序跟 people.json 的骨架一致。"""
    doc = json.load(open(os.path.join(out, "people.json"), encoding="utf-8"))
    names = [b["name"] for b in next(iter(doc["skins"].values()))["bones"]]
    C, A, at = clips(), [], 0
    meta = []
    for k, (F, d, loop) in C.items():
        meta.append(dict(name=k, start=at, frames=len(F), fps=FPS, dist=round(float(d), 4), loop=loop))
        A.append(F[:, [IDX[n] for n in names]])
        at += len(F)
    A = np.concatenate(A).astype("<f4")
    A.tofile(os.path.join(out, "people-anim.bin"))
    hold = {o["name"]: dict(walk=o["props"]["walk"], idle=o["props"]["idle"]) for o in doc["objects"] if o["name"] in FOLK}
    json.dump(dict(bones=names, clips=meta, hold=hold, seat=SEAT, wheel=dict(p=WHEEL[0].tolist(), r=WHEEL[1], tilt=WHEEL[2])), open(os.path.join(out, "people-anim.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    far = {c: tuple(round(max([q for m, n, q in STRETCH if (m, n) == (c, w)] or [0]), 3) for w in ("arm", "leg")) for c in C}
    print("导出 动作：%d 段 %d 帧，%.2f MB" % (len(meta), at, A.nbytes / 1e6), flush=True)
    print("检查 手脚都够得着（1 = 伸直）：%s" % ("✓" if max(max(v) for v in far.values()) <= 1 else "✗ %s" % {c: v for c, v in far.items() if max(v) > 1}), flush=True)


def check(out):
    """读回来核对：首尾相接、支撑脚不滑、骨头数、面数。"""
    obs = read_pack(out, "people")[1]
    A, F = read_anim(out)
    bones = A["bones"]
    who = "StudentM" if "StudentM" in obs else next(n for n in obs if n in FOLK)
    p = obs[who]["parts"][0]
    bad = [o for o, q in obs.items() for r in q["parts"] if ((r["sw"] > .002).sum(1) > 2).any()]
    over = [(o, sum(len(r["idx"]) for r in q["parts"])) for o, q in obs.items() if (o in FOLK and sum(len(r["idx"]) for r in q["parts"]) > 4200) or (o.endswith("_mid") and sum(len(r["idx"]) for r in q["parts"]) > 900)]
    print("检查 每点骨头 ≤ 2：%s；面数：%s" % ("✓" if not bad else "✗ %s" % bad, "✓" if not over else "✗ %s" % over), flush=True)
    pose = lambda M: np.einsum("nij,nj->ni", np.einsum("nk,nkij->nij", p["sw"], M[p["si"]])[..., :3], p["P"]) + np.einsum("nk,nkij->nij", p["sw"], M[p["si"]])[..., 3]
    sole = {}
    for k in "LR":                                               # 鞋底：脚跟一片、前掌一片
        i = bones.index("foot." + k)
        z = p["P"][:, 2] < .010
        own = ((p["si"] == i) * p["sw"]).sum(1) + ((p["si"] == bones.index("toe." + k)) * p["sw"]).sum(1) > .99
        y = p["P"][:, 1]
        sole[k] = [np.nonzero(z & own & (y > .02))[0], np.nonzero(z & own & (y < -.10) & (y > -.150))[0], np.nonzero(z & own)[0]]
    for c in A["clips"]:
        n, G = c["frames"], F[c["start"]:c["start"] + c["frames"]]
        P = np.array([pose(M) for M in G])
        step = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1)
        seam = np.linalg.norm(P[0] + 0 - P[-1], axis=1).max() if c["loop"] else 0.0
        low = min(P[:, sole[k][2], 2].min() for k in "LR")
        ok = (not c["loop"]) or seam < step.max() * 1.3 + 1e-4
        v = c["dist"] / n
        slip = 0.0
        for k in "LR":                                           # 贴地（低于 8 mm）的那片鞋底，相邻两帧在世界里挪了多少，一个支撑期累计
            for q in sole[k][:2]:
                Y = P[:, q].mean(1)
                on_ = P[:, q, 2].mean(1) < .008 + (0 if c["dist"] else .5)
                w = Y - np.outer(np.arange(n), [0, v, 0])         # 世界坐标 = 身体坐标 + 前进（往 -Y）
                run = np.zeros(2)
                for i in range(2 * n):
                    a, b = i % n, (i + 1) % n
                    if on_[a] and on_[b]:
                        dw = (Y[b] - Y[a] - [0, v, 0])[:2]
                        run = run + dw
                        slip = max(slip, np.linalg.norm(run))
                    else:
                        run = np.zeros(2)
        ok &= slip < .02
        print("检查 %-11s %3d 帧 每循环 %.2f m 首尾差 %.1f mm（帧间最大 %.1f）支撑脚滑 %.1f mm 鞋底最低 %.1f mm %s" % (c["name"], n, c["dist"], seam * 1000, step.max() * 1000, slip * 1000, low * 1000, "✓" if ok else "✗"), flush=True)


# ============================================================================ 组装、导出
def rig_object(coll):
    ar = bpy.data.armatures.new("RIG_M7_Folk")
    ob = bpy.data.objects.new("RIG_M7_Folk", ar)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for n, par, p in BONES:
        e = ar.edit_bones.new(n)
        e.head, e.tail, e.roll = p, p + np.array([0, .04, 0]), 0
        if par:
            e.parent = eb[par]
        eb[n] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    for x in ar.bones:
        if np.abs(np.array(x.matrix_local.to_3x3()) - np.eye(3)).max() > 1e-4:
            raise ValueError("骨头 %s 的局部轴没有对齐角色坐标" % x.name)
    return ob


def move_dye(out, name):
    """people.bin 里把可染色标记从 aux.z（sway）挪到 aux.w，sway 清零。"""
    doc = json.load(open(os.path.join(out, name + ".json"), encoding="utf-8"))
    b = bytearray(open(os.path.join(out, name + ".bin"), "rb").read())
    for o in doc["objects"]:
        for p in o["parts"]:
            a = np.frombuffer(b, np.uint8, p["v"] * 4, p["aux"]).reshape(-1, 4).copy()
            a[:, 3], a[:, 2] = a[:, 2], 0
            b[p["aux"]:p["aux"] + p["v"] * 4] = a.tobytes()
    with open(os.path.join(out, name + ".bin"), "wb") as f:
        f.write(bytes(b))


# ============================================================================ 读回与检查图
def read_pack(d, name):
    doc = json.load(open(os.path.join(d, name + ".json"), encoding="utf-8"))
    b = open(os.path.join(d, doc["bin"]), "rb").read()
    out = {}
    for o in doc["objects"]:
        ps = []
        for p in o["parts"]:
            n = p["v"]
            g = lambda t, k, w: np.frombuffer(b, t, n * w, p[k]).reshape(n, w)
            q = lambda k, w, lo, hi: np.array(p[lo]) + g("<u2", k, w) * ((np.array(p[hi]) - p[lo]) / 65535)
            ps.append(dict(P=q("position", 3, "min", "max"), N=g("i1", "normal", 4)[:, :3] / 127.0, uv=q("uv", 2, "uvmin", "uvmax"), col=(g("u1", "col", 4)[:, :3] / 255.0) ** 2 * 4, aux=g("u1", "aux", 4) / 255.0,
                           idx=np.frombuffer(b, "<u2" if p["it"] == "u16" else "<u4", p["n"], p["index"]).reshape(-1, 3).astype(np.int64), mat=p["mat"],
                           si=g("u1", "skinIndex", 4).astype(int) if "skinIndex" in p else None, sw=g("u1", "skinWeight", 4) / 255.0 if "skinIndex" in p else None))
        out[o["name"]] = dict(parts=ps, props=o["props"], skin=o.get("skin"), matrix=np.array(o["matrix"]).reshape(4, 4).T)
    return doc, out


def read_anim(d):
    a = json.load(open(os.path.join(d, "people-anim.json"), encoding="utf-8"))
    F = np.fromfile(os.path.join(d, "people-anim.bin"), "<f4").reshape(-1, len(a["bones"]), 3, 4)
    return a, F


def show(coll, name, part, M=None, at=(0, 0, 0), s=1.0, yaw=0.0, tone=None, mats={}):
    """把读回来的一件（可带动作的一帧 M）摆进场景。"""
    P, N = part["P"], part["N"]
    if M is not None:
        W = np.einsum("nk,nkij->nij", part["sw"], M[part["si"]])
        P, N = np.einsum("nij,nj->ni", W[..., :3], P) + W[..., 3], unit(np.einsum("nij,nj->ni", W[..., :3], N))
    R = K.rot(0, 0, yaw)
    P, N = P * s @ R.T + at, N @ R.T
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], part["idx"].tolist())
    c = part["col"] * (1 if tone is None else np.where(part["aux"][:, 3:] > .5, K.to_lin(tone), 1.0))
    me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.column_stack([c, np.ones(len(P))]).astype(np.float32).ravel())
    for i, k in enumerate(("occ", "wear")):
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", part["aux"][:, i].astype(np.float32))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", part["uv"][part["idx"].ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    me.materials.append(mats[part["mat"]])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def web_mats(doc):
    M = {}
    for k, s in doc["materials"].items():
        M[k] = bpy.data.materials.get(k) or (K.mat_flat(k, s["flat"]) if s.get("flat") else K.mat_paint(k, *K.tex(s["tex"]), s["span"] if np.isscalar(s["span"]) else tuple(s["span"])))
    return M


def stage(floor="#6BAC27"):
    sc = K.stage(floor=floor)
    return sc, K.ensure_coll("SHOW")


def shots(d, pic):
    doc, obs = read_pack(d, "people")
    names = [n for n in obs if n in FOLK]
    want = os.environ.get("M7_PIC", "front,back,face,hero,mid,walk,talk,idlePhone").split(",")
    anim = os.path.exists(os.path.join(d, "people-anim.json"))
    if anim:
        A, F = read_anim(d)
        clip = {c["name"]: c for c in A["clips"]}

    def put(coll, mats, n, at, yaw=0.0, M=None, s=None, tone=True, items=True, c=None):
        o = obs[n]
        t = o["props"].get("tint") if tone else None
        s = o["props"]["scale"] if s is None else s
        for p in o["parts"]:
            show(coll, n, p, M, at, s, yaw, t, mats)
        for k, q in obs.items():
            if items and q["props"].get("of") in (n.replace("_mid", ""), "*") and (c in q["props"]["clips"].split(",") if c else q["props"]["of"] != "*"):
                for p in q["parts"]:
                    show(coll, k, p, M, at, s, yaw, t, mats)
    row = names
    lit = lambda k: k in want
    if lit("front") or lit("back"):
        for k, i0 in (("front", 0), ("back", 1)):
            if not lit(k):
                continue
            for part in range(0, len(row), 9):
                sc, coll = stage()
                mats = web_mats(doc)
                q = row[part:part + 9]
                for i, n in enumerate(q):
                    M = None
                    if anim:
                        c = clip["idleCart" if n == "GrandmaF" else "idleKimono" if n == "KimonoF" else "idlePole" if n == "HikerM" else "idle"]
                        M = F[c["start"] + 10 * i % c["frames"]]
                    put(coll, mats, n, (i * .78, 0, 0), pi * i0 - .18, M, c=c["name"] if anim else None)
                w = (len(q) - 1) * .78 / 2
                y = -9.0
                K.shoot("%s/%s_%d.png" % (pic, k, part // 9 + 1), (w, y, 1.25), (w, 0, .88), 36 * 9.0 / max(2 * w + 1.0, 2.4) * .98, (1800, 640), 24)
    if lit("face"):
        for part in range(0, len(row), 4):
            sc, coll = stage()
            mats = web_mats(doc)
            q = row[part:part + 4]
            for i, n in enumerate(q):
                s = obs[n]["props"]["scale"]
                put(coll, mats, n, (i * .42, 0, 1.50 - 1.545 * s), -.32 + .12 * (i % 3), None, items=False)
            w = (len(q) - 1) * .21
            K.shoot("%s/face_%d.png" % (pic, part // 4 + 1), (w, -5.0, 1.60), (w, 0, 1.52), 36 * 5.0 / (2 * w + .42), (1800, 760), 32)
    if lit("body"):
        for n in (os.environ.get("M7_BODY") or ",".join(row)).split(","):
            sc, coll = stage()
            mats = web_mats(doc)
            for i, y in enumerate((-.35, pi / 2 - .2, pi - .3)):
                put(coll, mats, n, (i * .95, 0, 0), y, None)
            h = obs[n]["props"]["h"]
            K.shoot("%s/body_%s.png" % (pic, n), (.95, -7, 1.2), (.95, 0, h * .5), 36 * 7 / 3.0, (1500, 960), 32)
    if lit("mid"):
        sc, coll = stage()
        mats = web_mats(doc)
        for i, n in enumerate(row):
            put(coll, mats, n + "_mid", (i % 9 * .8, (i // 9) * 1.4, (i // 9) * 0), -.2, None, s=obs[n]["props"]["scale"])
        K.shoot("%s/mid.png" % pic, (3.2, -13, 3.6), (3.2, 0, .95), 58, (1800, 760), 24)
    if lit("hero"):
        sc, coll = stage()
        hd, ho = read_pack(X.OUT, "hero")
        mats = {**web_mats(doc), **web_mats(hd)}
        for n, o in ho.items():
            if n in ("HERO_skin", "HERO_hair", "HERO_cloth"):
                for p in o["parts"]:
                    show(coll, n, p, None, (0, 0, 0), 1.0, -.25, None, mats)
        for i, n in enumerate((os.environ.get("M7_HERO") or "StudentF,TouristF").split(",")):
            if n in obs:
                put(coll, mats, n, (.62 * (1 if i % 2 == 0 else -1), .02, 0), -.25 if i % 2 == 0 else .15, None)
        K.shoot("%s/hero.png" % pic, (0, -4.2, 1.25), (0, 0, 1.08), 60, (1500, 1000), 40)
    if anim:
        for spec_ in want:
            q = spec_.split(":")                                  # 动作[:人[:帧数[:侧/正]]]
            if q[0] not in clip:
                continue
            c = clip[q[0]]
            who = q[1] if len(q) > 1 and q[1] in obs else {**{"walkF": "OfficeF", "walkKid": "Kid", "walkOld": "GrandpaM", "walkBag": "OfficeM", "walkKimono": "KimonoF", "jog": "JoggerF", "walkCart": "GrandmaF", "walkPole": "HikerM", "sitDrive": "DriverM", "work": "CookM", "photo": "TouristM", "idlePhone": "TouristF", "idleKimono": "KimonoF", "idleCart": "GrandmaF", "idlePole": "HikerM"}}.get(q[0], "StudentM")
            who = who if who in obs else names[0]
            k = int(q[2]) if len(q) > 2 else (8 if c["dist"] else 4 if c["frames"] < 200 else 6)
            side = (q[3] if len(q) > 3 else "side" if c["dist"] or q[0].startswith("sit") else "front") == "side"
            sc, coll = stage()
            mats = web_mats(doc)
            s = obs[who]["props"]["scale"]
            gap = (1.25 if q[0] in ("walkCart", "jog", "sitDrive", "sit") else .95) * s if side else .95
            for i in range(k):
                j = c["start"] + int(i * (c["frames"] - (0 if c["loop"] else 1)) / k)
                put(coll, mats, who, (0, i * gap, 0) if side else (i * gap, 0, 0), 0 if side else -.25, F[j], c=q[0])
            w = (k - 1) * gap / 2
            W = 2 * w + 1.5 * s
            r = (1800, int(min(1000, 1800 / W * 2.05 * s)))
            K.shoot("%s/clip_%s_%s.png" % (pic, q[0], who), (12, w, 1.3 * s) if side else (w, -12, 1.3 * s), (0, w, .88 * s) if side else (w, 0, .88 * s), 36 * 12 / W, r, 16)


def main():
    out, pic = os.environ.get("M7_OUT") or X.OUT, os.environ.get("M7_SHOOT")
    os.makedirs(out, exist_ok=True)
    only = [n for n in os.environ.get("M7_ONLY", "").split(",") if n] or list(FOLK)
    if "people" in K.argv():
        K.stage(floor=None)
        coll = K.ensure_coll("AST_M7_people")
        col, brk = load_atlas()
        mat, rig = K.mat_paint("MAT_M7_Folk", col, brk, SPAN), rig_object(coll)
        for n in only:
            for mid in (False, True):
                f = Fig(n + ("_mid" if mid else ""), mid)
                pr = FOLK[n](f)
                ob = f.build(coll, mat, rig)
                for k, v in {**pr, "scale": round(pr["h"] / 1.68, 5)}.items():
                    ob[k] = v
                t, lim = K.tris_of(ob), 900 if mid else 4200
                print("  %-14s 三角 %5d%s" % (f.name, t, "  ← 超了 %d" % (t - lim) if t > lim else ""), flush=True)
        items(coll, mat, rig, only)
        X.export("people", coll, out)
        move_dye(out, "people")
    if "anim" in K.argv() or "people" in K.argv():
        write_anim(out)
        check(out)
    if pic:
        os.makedirs(pic, exist_ok=True)
        shots(out, pic)


if __name__ == "__main__":
    main()
