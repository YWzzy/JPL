"""枝片图集：把真叶片拼成的枝条从正面拍下来，给网页端的灌木、树、藤、草用。
Blender -b --factory-startup -P atlas.py -- <输出目录>   → green_c.webp（颜色+透明） green_n.webp（法线 xy + 遮蔽）
4×4 格，第一行在最上面。每格枝条的根在底边正中，向上长。"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import kit
import mats  # noqa
import plants
from kit import G, MATS, mat, np_mesh, obj, spline, tube_mesh
from plants import unit

CELLS = ['tobira0', 'tobira1', 'tobira2', 'tobira3', 'broad0', 'broad1', 'broad2', 'broad3', 'pine0', 'pine1', 'ivy', 'hyd', 'mop', 'lace', 'weed', 'susuki']
PX, GAP = 1024, 3.                              # 每格先拍 1024 再缩成 512；格子在场景里隔开 3 米，谁也伸不到谁那儿


def leaf_mat(name, dark, mid, vein, tip, blot='#6b5a2a', blotk=.25, sides=9., vk=.55):
    """叶面：中脉亮、侧脉斜着出去、叶缘略浅，片与片深浅不同，少数有黄斑"""
    @mat
    def f():
        g = G(name, 'uv')
        u, v = g.xyz()[0], g.xyz()[1]
        r = g.isl()
        a = g.m2('ABSOLUTE', g.sub(u, .5))
        c = g.mix(r, dark, mid)
        c = g.mix(g.mul(g.noise(3.5, 4, .6, g.geo('Position')), .55), c, tip)
        side = g.m2('ABSOLUTE', g.sub(g.m2('FRACT', g.sub(g.mul(v, sides), g.mul(a, sides * .85))), .5))
        c = g.mix(g.mul(g.ss(side, .10, .0), .30 * vk), c, vein)
        c = g.mix(g.mul(g.ss(a, .035, .006), vk), c, vein)
        c = g.mix(g.mul(g.ss(a, .36, .5), .30), c, tip)
        c = g.mix(g.mul(g.ss(g.noise(14, 5, .7, g.geo('Position')), .64, .74), blotk), c, blot)
        c = g.mix(g.mul(g.ss(g.m2('FRACT', g.mul(r, 7.13)), .955, .97), .8), c, '#8f8a34')    # 偶尔一片黄叶
        return g.out(g.bsdf(c, .5))
    MATS[name] = f


leaf_mat('图集海桐', '#22421a', '#3f6527', '#86a05a', '#5f8238')
leaf_mat('图集阔叶', '#1f3a18', '#3c5c26', '#6d8a48', '#587636')
leaf_mat('图集藤', '#1f3b1b', '#38582a', '#8fa56c', '#4b6a34', vk=.42, sides=3.)
leaf_mat('图集绣球叶', '#2a5420', '#4a7b2e', '#8aa861', '#6a9242', sides=7.)
leaf_mat('图集新叶', '#5b7f2f', '#7e9c40', '#a9ba6e', '#93a94e', blotk=.05)


@mat
def needle():
    g = G('松针', 'uv')
    c = g.mix(g.isl(), '#1c3219', '#42602c')
    c = g.mix(g.mul(g.ss(g.xyz()[1], .55, 1.), .5), c, '#7c8a48')
    c = g.mix(g.mul(g.ss(g.isl(), .94, .96), .9), c, '#7d5a2a')
    return g.out(g.bsdf(c, .5))


@mat
def twig_():
    g = G('图集枝')
    return g.out(g.bsdf(g.mix(g.noise(30, 4, .6), '#3a2f22', '#6b5a44'), .8))


@mat
def bloom():
    g = G('图集花', 'uv')
    c = g.mix(g.isl(), '#c9cbd2', '#ffffff')
    c = g.mix(g.ss(g.xyz()[1], .30, .0, 0, .55), c, '#8d9a86')
    c = g.mix(g.mul(g.ss(g.m2('ABSOLUTE', g.sub(g.xyz()[0], .5)), .05, .0), .25), c, '#9aa0b0')
    return g.out(g.bsdf(c, .5))


@mat
def bud():
    g = G('图集花蕾')
    return g.out(g.bsdf(g.mix(g.noise(60, 3), '#6f8a7a', '#cdd4d8'), .5))


@mat
def blade():
    g = G('图集草', 'uv')
    y, r = g.xyz()[1], g.isl()
    c = g.mix(r, '#3a5a22', '#7a8c3c')
    c = g.mix(g.mul(g.ss(r, .60, .70), .85), c, '#b7a565')
    c = g.mix(g.ss(y, .6, 1.), c, '#a39a58')
    c = g.mix(g.ss(y, .30, .0, 0, .7), c, '#2a2f18')
    return g.out(g.bsdf(c, .5))


@mat
def plume():
    g = G('图集穗', 'uv')
    return g.out(g.bsdf(g.mix(g.isl(), '#a9977a', '#e6dcc8'), .5))


def blades(name, base, dirs, nrm, L, W, wf, m, rows=9, droop=.2, fold=.18, wave=0., twist=0.):
    """叶片网格；wf(v) 给出宽度轮廓，锯齿、倒卵形都从这里来"""
    N = len(base)
    L, W = np.broadcast_to(L, N)[:, None, None], np.broadcast_to(W, N)[:, None, None]
    d = unit(np.asarray(dirs, float))
    s = unit(np.cross(d, nrm))
    n = np.cross(s, d)
    v, u = np.linspace(0, 1, rows)[None, :, None], np.array([-1., 0, 1.])[None, None]
    w = wf(v) * .5
    dd = np.broadcast_to(np.atleast_1d(droop), N)[:, None, None]
    along = L * v * (1 - .25 * dd * v)
    lift = -L * dd * v ** 2 + np.abs(u) * W * w * fold * 2 + W * wave * np.sin(v * 15 + np.arange(N)[:, None, None] * 1.7) * np.abs(u)
    P = np.asarray(base)[:, None, None] + d[:, None, None] * along[..., None] + s[:, None, None] * (u * W * w)[..., None] + n[:, None, None] * lift[..., None]
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(2), indexing='ij')
    q = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], -1).reshape(-1, 4)
    F = (q[None] + np.arange(N)[:, None, None] * rows * 3).reshape(-1, 4)
    uv = np.broadcast_to(np.stack(np.broadcast_arrays((u + 1) / 2, v), -1), (N, rows, 3, 2)).reshape(-1, 2)
    return obj(name, np_mesh(name, P.reshape(-1, 3), F, uv), m)


egg = lambda k, p=.75: (lambda v: np.sin(np.pi * np.clip(v, 0, 1) ** k) ** p * .97 + .03 * (1 - v))      # k 小于 1 近根处宽，大于 1 近叶尖处宽
saw = lambda f, n, a: (lambda v: f(v) * (1 - a * ((v * n) % 1.)))
C = lambda *q: np.array(q, float)


def ring(c, ax, n, r, tilt, k0=0.):
    """枝梢一轮叶子的方向：绕轴一圈圈，外圈摊开、里圈立着"""
    ax = unit(C(*ax))
    t = unit(np.cross(ax, (.31, .17, .93)))
    b = np.cross(ax, t)
    a = np.arange(n) * 2.39996 + k0
    e = np.linspace(tilt[0], tilt[1], n) + r.normal(0, .10, n)
    return ax * np.cos(e)[:, None] + (t * np.cos(a)[:, None] + b * np.sin(a)[:, None]) * np.sin(e)[:, None]


def tobira(at, r, k):
    """海桐：倒卵形厚叶，叶缘微卷，一轮轮聚在枝顶"""
    B, D, U, S, T = [], [], [], [], []
    tips = [((0, .68 + r.uniform(-.03, .05), .06), (r.uniform(-.2, .2), .9, .75))]
    for i in range(5 + k % 2):
        sd = -1 if i % 2 else 1
        tips.append(((sd * r.uniform(.17, .29), .30 + i * .092 + r.uniform(-.03, .03), r.uniform(-.12, .10)), (sd * r.uniform(.5, .9), r.uniform(.3, .8), r.uniform(.4, 1.1))))
    for i, (p, ax) in enumerate(tips):
        p = C(*p)
        T.append(spline(np.array([(0, max(0, p[1] - .42) if i else 0, 0), (p[0] * .35, p[1] - .12, p[2] * .4), p]), 6))
        n = int(r.integers(11, 16))
        d = ring(p, ax, n, r, (1.35, .30), r.uniform(0, 6))
        B.append(p - unit(C(*ax)) * np.linspace(.05, 0, n)[:, None]), D.append(d), U.append(np.tile(unit(C(*ax)), (n, 1)) + r.normal(0, .15, (n, 3)))
        S.append(np.linspace(1.08, .62, n) * r.uniform(.85, 1.12, n))
        m = 5                                                                 # 枝条中段零星几片
        q = np.linspace(.35, .85, m)[:, None]
        B.append(T[-1][0] * (1 - q) + p * q), D.append(r.normal(0, 1, (m, 3)) * (1, .5, .6) + (0, .5, .3)), U.append(np.tile((0, .2, 1.), (m, 1))), S.append(r.uniform(.6, .9, m))
    B, D, U, S = map(np.concatenate, (B, D, U, S))
    blades('海桐', B + at, D, U, .235 * S, .098 * S, egg(1.75, .72), '图集海桐', 10, r.uniform(-.05, .30, len(B)), -.16)
    obj('枝', tube_mesh('枝', [t + at for t in T], .008, 6), 'twig_')


def broad(at, r, k):
    """常绿阔叶（椎、樟一类）：主枝两侧分小枝，叶互生，梢头新叶发黄"""
    main = spline(np.array([(0, 0, 0), (r.uniform(-.05, .05), .35, .05), (r.uniform(-.08, .08), .78, -.03)]), 10)
    T, W, B, D, U, S = [main], [.0062], [], [], [], []
    def leafy(P, n, s0):
        for i in range(n):
            q = .22 + .78 * i / (n - 1)
            f = q * (len(P) - 1); a = min(int(f), len(P) - 2); p = P[a] + (P[a + 1] - P[a]) * (f - a); t = unit(P[a + 1] - P[a])
            sd = unit(np.cross(t, (0, 0, 1.))) * (1 if i % 2 else -1)
            B.append(p), D.append(sd * r.uniform(.5, 1.) + t * r.uniform(.5, 1.0) + C(0, 0, r.uniform(-.1, .5))), U.append(C(r.normal(0, .35), r.normal(0, .35), 1.)), S.append(s0 * (1.05 - .35 * q) * r.uniform(.8, 1.15))
        for j in range(3):
            B.append(P[-1]), D.append(unit(P[-1] - P[-2]) + r.normal(0, .5, 3)), U.append(C(r.normal(0, .3), r.normal(0, .3), 1.)), S.append(s0 * r.uniform(.55, .85))
    leafy(main, 15, 1.05)
    for i in range(13):
        q = .12 + i * .062
        f = q * (len(main) - 1); p = main[int(f)]
        sd = 1 if (i + k) % 2 else -1
        L = (.43 - .40 * abs(q - .36)) * r.uniform(.72, 1.1)
        e = p + C(sd * L * .88, L * r.uniform(.30, .75), r.uniform(-.14, .18))
        P = spline(np.array([p, (p + e) / 2 + C(0, -.015, .03), e]), 5)
        T.append(P), W.append(.0034), leafy(P, 11, .95)
    B, D, U, S = map(np.array, (B, D, U, S))
    new = r.random(len(B)) < .09
    for m, w in (('图集阔叶', ~new), ('图集新叶', new)):
        blades('阔叶', B[w] + at, D[w], U[w], .158 * S[w], .062 * S[w], egg(.92, .85), m, 9, r.uniform(-.05, .5, w.sum()), .16, .05)
    obj('枝', tube_mesh('枝', [t + at for t in T], np.array(W), 6), 'twig_')


def pine(at, r, k):
    """黑松：几根短枝，针叶两针一束，向前斜着张开"""
    T, B, D, S = [], [], [], []
    tips = [(0., .70, .10)] + [((-1) ** i * r.uniform(.14, .32), .30 + i * .075, r.uniform(-.08, .16)) for i in range(6)]
    for i, p in enumerate(tips):
        p = C(*p)
        P = spline(np.array([(0, max(0., p[1] - .40) if i else 0., 0), (p[0] * .5, p[1] - .16, p[2] * .5), p]), 8)
        T.append(P)
        n = 330
        q = r.uniform(.42, 1., n) ** .7
        f = q * (len(P) - 1); a = np.minimum(f.astype(int), len(P) - 2)
        b = P[a] + (P[a + 1] - P[a]) * (f - a)[:, None]
        t = unit(P[a + 1] - P[a])
        o = r.normal(size=(n, 3)); o = unit(o - t * (o * t).sum(1)[:, None])
        B.append(b), D.append(t * r.uniform(.5, 1.1, (n, 1)) + o), S.append(r.uniform(.75, 1.1, n))
    B, D, S = map(np.concatenate, (B, D, S))
    blades('松针', B + at, D, np.tile((0, 0, 1.), (len(B), 1)) + r.normal(0, .3, (len(B), 3)), .205 * S, .0062, lambda v: np.where(v > .85, (1 - v) / .15, 1.) * .95 + .05, 'needle', 4, .12, 0.)
    obj('枝', tube_mesh('枝', [t + at for t in T], .011, 6), 'twig_')


def ivy(at, r, k):
    """常春藤：五裂的叶子一层层叠着，朝外、略往下垂"""
    a = np.linspace(-math.pi, math.pi, 61)[:-1]                               # 叶尖一裂、两侧两裂、基部两小裂
    rad = np.interp(np.abs(a), [0, .30, .58, .80, 1.05, 1.32, 1.58, 1.80, 2.05, 2.40, 2.80, math.pi], [1.0, .74, .55, .70, .86, .66, .47, .56, .64, .52, .40, .16])
    O2 = np.stack([-np.sin(a) * rad, np.cos(a) * rad, .05 * np.cos(a * 3)], 1)                    # y 朝叶尖
    V, F, UV = [], [], []
    n = 230
    lay = r.permutation(n)                                                    # 先后叠放的次序打乱
    for i in range(n):
        th = lay[i] * 2.399963 + r.uniform(-.3, .3); R0 = .40 * math.sqrt((lay[i] + .5) / n) * (.70 + .22 * math.sin(th * 3 + 1.0) + .16 * math.sin(th * 5 + 2.2) + .22 * max(0, -math.sin(th)))   # 轮廓参差，下边拖得长
        c = C(math.cos(th) * R0, .5 + math.sin(th) * R0, .02 + .16 * i / n)
        s = r.uniform(.055, .098)
        t = r.normal(math.pi, .75)
        tilt, roll = r.uniform(-.1, .65), r.normal(0, .30)
        Rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.]])
        Rx = np.array([[1., 0, 0], [0, math.cos(tilt), math.sin(tilt)], [0, -math.sin(tilt), math.cos(tilt)]])
        Ry = np.array([[math.cos(roll), 0, math.sin(roll)], [0, 1., 0], [-math.sin(roll), 0, math.cos(roll)]])
        q = np.vstack([[0, 0, .06], O2]) * s
        k0 = len(V) * 61
        V.append(q @ (Rz @ Rx @ Ry).T + c)
        UV.append(np.vstack([[.5, .35], np.stack([.5 + O2[:, 0] * .5, .35 + O2[:, 1] * .6], 1)]))
        F += [(k0, k0 + 1 + j, k0 + 1 + (j + 1) % 60) for j in range(60)]
    obj('常春藤', np_mesh('常春藤', np.concatenate(V) + at, F, None, smooth=True), '图集藤')
    me = bpy.context.scene.objects['常春藤'].data
    l = me.uv_layers.new(name='UVMap')
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    l.data.foreach_set('uv', np.concatenate(UV)[vi].ravel())


def hyd(at, r, k):
    """绣球的叶枝：大叶对生，边上一圈锯齿"""
    B, D, U, S = [], [], [], []
    for i in range(5):
        y = .24 + i * .115
        for sd in (-1, 1):
            z = .05 * i
            if i % 2:
                d = C(sd * r.uniform(.7, 1.), r.uniform(.2, .7), .25)
            else:
                d = C(sd * r.uniform(.35, .6), r.uniform(.35, .8) if sd > 0 else r.uniform(-.25, .3), .55)
            B.append(C(sd * .012, y, z)), D.append(d), U.append(C(r.normal(0, .2), .35 + r.normal(0, .2), 1.)), S.append((1.12 - .09 * i) * r.uniform(.88, 1.08))
    for i in range(4):
        B.append(C(0, .76, .24)), D.append(C(math.cos(i * 1.57 + .5), .35 + math.sin(i * 1.57 + .5) * .8, .5)), U.append(C(0, .2, 1.)), S.append(r.uniform(.45, .65))
    B, D, U, S = map(np.array, (B, D, U, S))
    blades('绣球叶', B + at, D, U, .36 * S, .235 * S, saw(egg(.80, .80), 17, .10), '图集绣球叶', 69, r.uniform(.08, .38, len(B)), .14, .025)
    obj('枝', tube_mesh('枝', [spline(np.array([(0, 0, 0), (.012, .4, .08), (0, .76, .24)]), 8) + at], .010, 8), 'stem')


def floret(B, D, U, c, s, r, k=4):
    n = len(c)
    t = unit(np.cross(s, r.normal(size=(n, 3)))); b = np.cross(s, t)
    for j in range(k):
        a = j * 2 * math.pi / k
        B.append(c), D.append(t * math.cos(a) + b * math.sin(a) + s * .14), U.append(s)


def mop(at, r, k):
    """花球：两百来朵四瓣小花"""
    n = 230
    i = np.arange(n) + .5
    ph, th = np.arccos(1 - 1.25 * i / n), i * 2.399963
    s = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    lump = 1 + .07 * np.sin(s @ C(5, 3, 2) + 1) + .05 * np.sin(s @ C(-4, 7, 1))
    c = C(0, .5, .0) + s * C(.385, .345, .36) * lump[:, None] * r.uniform(.92, 1.05, (n, 1))
    B, D, U = [], [], []
    floret(B, D, U, c, unit(s + r.normal(0, .16, (n, 3))), r)
    B, D, U = map(np.concatenate, (B, D, U))
    z = np.tile(r.uniform(.82, 1.16, n), 4)
    blades('花', B + at, D, U, .071 * z, .074 * z, egg(1.25, .55), 'bloom', 7, np.tile(r.uniform(-.1, .22, n), 4), .05)


def lace(at, r, k):
    """额绣球：中间一片细碎花蕾，外面一圈大花"""
    n = 300
    q = np.sqrt((np.arange(n) + .5) / n) * .27
    th = np.arange(n) * 2.399963
    p = np.stack([np.cos(th) * q, .5 + np.sin(th) * q * .9, .10 - q ** 2 * 1.4 + r.uniform(-.012, .012, n)], 1)
    kit.tube_mesh
    B, D, U = [], [], []
    floret(B, D, U, p, unit(np.stack([np.cos(th) * q * 2, np.sin(th) * q * 2, np.ones(n)], 1)), r, 5)
    B, D, U = map(np.concatenate, (B, D, U))
    blades('蕾', B + at, D, U, .0125, .011, egg(1., .6), 'bud', 4, .1, .05)
    m = 13
    a = np.arange(m) * 2 * math.pi / m + r.uniform(-.14, .14, m)
    R0 = r.uniform(.33, .40, m)
    c = np.stack([np.cos(a) * R0, .5 + np.sin(a) * R0 * .92, .06 + r.uniform(-.04, .06, m)], 1)
    B, D, U = [], [], []
    floret(B, D, U, c, unit(np.stack([np.cos(a) * .3, np.sin(a) * .3, np.ones(m)], 1) + r.normal(0, .18, (m, 3))), r)
    B, D, U = map(np.concatenate, (B, D, U))
    z = np.tile(r.uniform(.85, 1.15, m), 4)
    blades('花', B + at, D, U, .098 * z, .104 * z, egg(1.3, .55), 'bloom', 8, .08, .05)


def weed(at, r, k):
    """路边野草一丛：狗尾草、茅草，掺几根枯的"""
    n = 85
    a = r.normal(0, .30, n).clip(-.62, .62)
    d = np.stack([np.sin(a), np.cos(a), r.normal(0, .25, n)], 1)
    blades('草', np.stack([r.normal(0, .035, n), np.full(n, .0), r.normal(0, .03, n)], 1) + at, d, np.tile((0, 0, 1.), (n, 1)) + r.normal(0, .5, (n, 3)), r.uniform(.38, .90, n), .017, lambda v: np.clip(1 - v, 0, 1) ** .55 * .9 + .06, 'blade', 12, r.uniform(-.55, .55, n), .10)
    for i in range(7):
        x = r.normal(0, .17); top = C(x * 1.7, r.uniform(.70, .92), .05)
        P = spline(np.array([(x * .1, 0, 0), (x * .7, .45, .03), top]), 8)
        obj('茎', tube_mesh('茎', [P + at], .0035, 5), 'blade')
        m = 90
        q = r.uniform(.80, 1., m); b = P[0] + (P[-1] - P[0]) * 0 + np.array([P[min(int(t * (len(P) - 1)), len(P) - 1)] for t in q])
        o = r.normal(size=(m, 3))
        blades('穗', b + at, unit(o) + unit(P[-1] - P[-2]) * .9, np.tile((0, 0, 1.), (m, 1)), .034, .004, lambda v: 1 - v * .8, 'plume', 3, 0., 0.)


def susuki(at, r, k):
    """芒草：长叶弯成弧，几支花穗"""
    n = 120
    a = r.normal(0, .26, n).clip(-.55, .55)
    d = np.stack([np.sin(a), np.cos(a), r.normal(0, .2, n)], 1)
    blades('芒叶', np.stack([r.normal(0, .03, n), np.zeros(n), r.normal(0, .03, n)], 1) + at, d, np.stack([np.sign(a) * -.9, np.full(n, .3), r.normal(.4, .4, n)], 1), r.uniform(.42, .84, n), .0115, lambda v: np.clip(1 - v, 0, 1) ** .4 * .92 + .05, 'blade', 16, r.uniform(.15, .65, n), .12)
    for i in range(6):
        x = r.normal(0, .13)
        P = spline(np.array([(x * .1, 0, 0), (x * .6, .5, .04), (x * 1.5, r.uniform(.78, .90), .06)]), 10)
        obj('茎', tube_mesh('茎', [P + at], .0032, 5), 'blade')
        for j in range(11):
            b = P[-1] - (P[-1] - P[-3]) * j * .075
            m = 26
            t = unit(P[-1] - P[-2]); sd = C(math.cos(j * 2.4), 0, math.sin(j * 2.4)) * .45 + C(.25 * np.sign(x), 0, 0)
            q = np.linspace(.0, 1., m)[:, None]
            c = b + (t + sd) * .13 * q + C(0, -.05, 0) * q ** 2
            blades('穗', c + at, np.tile(t + sd, (m, 1)) + r.normal(0, .5, (m, 3)), np.tile((0, 0, 1.), (m, 1)), .024, .0042, lambda v: 1 - v * .7, 'plume', 3, 0., 0.)


def emit(kind):
    """整张场景统一换成一种发光：法线或遮蔽"""
    g = G('拍' + kind)
    if kind == 'nor':
        v = g.n('ShaderNodeVectorMath', {0: g.geo('Normal'), 1: (.5, .5, .5)}, operation='MULTIPLY').outputs[0]
        c = g.n('ShaderNodeVectorMath', {0: v, 1: (.5, .5, .5)}, operation='ADD').outputs[0]
    else:
        c = g.n('ShaderNodeAmbientOcclusion', {1: .16}, samples=16).outputs[1]
    return g.out(g.n('ShaderNodeEmission', {0: c}).outputs[0])


def shoot(path, override, spp):
    s = bpy.context.scene
    bpy.context.view_layer.material_override = override
    s.cycles.samples = spp
    H = PX // 2
    out = np.zeros((H * 4, H * 4, 4), np.float32)
    for i in range(16):
        s.camera.location = (i % 4 * GAP + .5, (3 - i // 4) * GAP + .5, 8)
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path, check_existing=False)
        a = np.empty(PX * PX * 4, np.float32)
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        a = a.reshape(H, 2, H, 2, 4).mean((1, 3))                             # 缩一半当抗锯齿；仍是预乘
        m = 3; a[:m] = a[-m:] = 0; a[:, :m] = a[:, -m:] = 0                   # 四边留空，缩小时不串到隔壁
        x, y = i % 4 * H, (3 - i // 4) * H
        out[y:y + H, x:x + H] = a
    return out


def bleed(c, w, n=24):
    """透明处填上邻近叶子的颜色，缩小时叶缘才不发黑"""
    c = np.where(w[..., None] > 1e-3, c / np.maximum(w, 1e-3)[..., None], 0)
    k = (w > .02).astype(np.float32)
    c = c * k[..., None]
    for _ in range(n):
        s, t = c.copy(), k.copy()
        for ax in (0, 1):
            for d in (1, -1):
                s += np.roll(c, d, ax); t += np.roll(k, d, ax)
        f = (k == 0) & (t > 0)
        c[f] = s[f] / t[f][:, None]
        k[f] = 1
    return c


def save(a, path, alpha):
    im = bpy.data.images.new('存', a.shape[1], a.shape[0], alpha=alpha, float_buffer=False)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, 'WEBP'
    im.save(filepath=path, quality=93)
    print(path, os.path.getsize(path) // 1024, 'KB', flush=True)


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    kit.reset()
    kit.use('图集')
    for i, n in enumerate(CELLS):
        k = int(n[-1]) if n[-1].isdigit() else 0
        fn = globals()[n.rstrip('0123456789')]
        fn(C(i % 4 * GAP + .5, (3 - i // 4) * GAP + .02, 0), np.random.default_rng(100 + i), k)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = True
        s.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    s.render.film_transparent, s.cycles.use_denoising = True, False
    s.render.resolution_x = s.render.resolution_y = PX
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = 'Raw'
    s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.color_depth = 'OPEN_EXR', 'RGBA', '32'
    cam = bpy.data.cameras.new('机'); cam.type, cam.ortho_scale = 'ORTHO', 1.
    co = bpy.data.objects.new('机', cam); s.collection.objects.link(co); s.camera = co
    for m in bpy.data.materials:                                               # 底色直接发光
        t = m.node_tree
        if not t: continue
        b, o = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None), next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if b and o:
            e = t.nodes.new('ShaderNodeEmission'); i = b.inputs[0]
            t.links.new(i.links[0].from_socket, e.inputs[0]) if i.links else setattr(e.inputs[0], 'default_value', i.default_value)
            t.links.new(e.outputs[0], o.inputs[0])
    tmp = os.environ.get('TMPDIR', '/tmp') + '/kam_atlas.exr'
    c, n, a = shoot(tmp, None, 8), shoot(tmp, emit('nor'), 4), shoot(tmp, emit('ao'), 12)
    w = c[..., 3]
    srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
    col, nor, ao = bleed(c[..., :3], w), bleed(n[..., :3], n[..., 3]), bleed(a[..., :3], a[..., 3])
    save(np.dstack([srgb(np.clip(col, 0, 1)), w]), os.path.join(out, 'green_c.webp'), True)
    save(np.dstack([np.where(nor.sum(-1, keepdims=True) > 0, nor, .5)[..., :2], np.where(ao[..., :1] > 0, ao[..., :1], 1), np.ones_like(w)]), os.path.join(out, 'green_n.webp'), False)
    for i, q in enumerate(CELLS):
        x, y = i % 4 * 512, (3 - i // 4) * 512
        print(q, '覆盖', round(float(w[y:y + 512, x:x + 512].mean()), 3), end='  ')
