"""植物：每片叶子都是真的面片。灌木、常春藤、龙血树、野草、绿篱、绣球花。"""
import math

import bpy
import numpy as np

import green
import mats  # noqa
from kit import *
from kit import R, RN, WEB


CORE = .66                      # 灌木中心挡光的芯，占外形几成


@mat
def leaf_core():
    g = G('叶芯')
    return g.out(g.bsdf(g.mix(g.noise(9, 5, .7), '#0e1a0b', '#26391a'), .9))


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def lean_leaves(name, base, d, s, n, L, W, m, droop, fold):
    """省面的叶子：叶尖、叶根、两侧、中脉共 5 点 4 面，对折和下弯都还在"""
    N = len(base)
    k, dd = np.array([[0, 0], [.46, 0], [.42, -.5], [.42, .5], [1, 0]]), np.broadcast_to(droop, N)[:, None]
    v, u = k[None, :, 0], k[None, :, 1]
    along, lift = L * v * (1 - .25 * dd * v), -L * dd * v ** 2 + np.abs(u) * W * fold * 2
    P = base[:, None] + d[:, None] * along[..., None] + s[:, None] * (u * W * 1.12)[..., None] + n[:, None] * lift[..., None]
    F = (np.array([[0, 2, 1], [0, 1, 3], [1, 2, 4], [1, 4, 3]])[None] + np.arange(N)[:, None, None] * 5).reshape(-1, 3)[:, ::-1]
    uv = np.broadcast_to(np.stack([k[:, 1] + .5, k[:, 0]], -1)[None], (N, 5, 2)).reshape(-1, 2)
    return obj(name, np_mesh(name, P.reshape(-1, 3), F, uv), m)


LEAN = [False]


def leaves(name, base, dirs, nrm, L, W, m, rows=5, droop=.25, fold=.18, tip=1.0, shape=.85, wave=0.):
    """N 片叶子一个网格。dirs 叶轴方向，nrm 大致朝上的面；droop 向下弯，fold 中脉对折"""
    N = len(base)
    L, W = np.broadcast_to(L, N)[:, None, None], np.broadcast_to(W, N)[:, None, None]
    d = unit(dirs)
    s = unit(np.cross(d, nrm))
    n = np.cross(s, d)
    if WEB and LEAN[0]:
        return lean_leaves(name, base, d, s, n, L[:, 0], W[:, 0], m, np.atleast_1d(droop), fold)
    v = np.linspace(0, 1, rows)[None, :, None]
    u = np.array([-1., 0, 1.])[None, None, :]
    w = np.sin(np.pi * np.clip(v, 0, 1) ** shape) ** (.75 * tip) * .5
    w = np.where(v == 0, .03, w)
    dd = np.broadcast_to(np.atleast_1d(droop), N)[:, None, None]
    along = L * v * (1 - .25 * dd * v)
    lift = -L * dd * v ** 2 + np.abs(u) * W * w * fold * 2 + (W * wave * np.sin(v * 17 + np.arange(N)[:, None, None]) * np.abs(u) if wave else 0)
    P = base[:, None, None] + d[:, None, None] * along[..., None] + s[:, None, None] * (u * W * w)[..., None] + n[:, None, None] * lift[..., None]
    k = rows * 3
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(2), indexing='ij')
    q = np.stack([i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j], -1).reshape(-1, 4)
    F = (q[None] + np.arange(N)[:, None, None] * k).reshape(-1, 4)
    uv = np.broadcast_to(np.stack(np.broadcast_arrays((u + 1) / 2, v), -1), (N, rows, 3, 2)).reshape(-1, 2)
    return obj(name, np_mesh(name, P.reshape(-1, 3), F, uv), m)


def blob(rx, ry, rz, n, seed, rough=.22, low=-.25):
    """不规则团块表面上的点和外法线"""
    r = np.random.default_rng(seed)
    v = unit(r.normal(size=(int(n * 1.7), 3)))
    v = v[v[:, 2] > low][:n]
    a = r.uniform(0, 6.28, (6, 3))
    f = r.normal(size=(6, 3)) * 2.3
    k = 1 + rough * sum(np.sin(v @ f[i] + a[i, 0]) for i in range(6)) / 2.4
    return v * np.array([rx, ry, rz]) * k[:, None], unit(v / np.array([rx, ry, rz]))


def bush(name, loc, rad, shoots, per, L, W, m, seed, inner=.3, droop=.2, rough=.22, core=True, low=-.25, twig='bark'):
    """灌木：外层每个枝梢一轮叶子，内层稀疏叶片，中心一团黑影挡住穿透"""
    if WEB:                                                                    # 网页端改用枝片（green.py）
        return green.bush(name, loc, rad, m, seed, rough, low)
    r = np.random.default_rng(seed)
    p, n = blob(*rad, shoots, seed, rough, low)
    p = p * r.uniform(.80, 1.04, (len(p), 1))
    k = int(len(p) * inner)
    p[:k] *= r.uniform(.55, .85, (k, 1))
    n = unit(n + r.normal(size=n.shape) * .35 + (0, 0, .35))
    N = len(p)
    a = np.arange(per) * 2.39996 + r.uniform(0, 6.28, (N, 1))
    e = np.linspace(.25, 1.25, per)[None] + r.normal(size=(N, per)) * .12        # 从竖到平铺开
    t = unit(np.cross(n, r.normal(size=n.shape)))
    b = np.cross(n, t)
    dirs = n[:, None] * np.cos(e)[..., None] + (t[:, None] * np.cos(a)[..., None] + b[:, None] * np.sin(a)[..., None]) * np.sin(e)[..., None]
    base = p[:, None] - n[:, None] * (np.linspace(0, .055, per)[None, :, None])
    up = n[:, None] * 1. + dirs * 0
    s = r.uniform(.7, 1.15, N * per)
    o = leaves(name, base.reshape(-1, 3), dirs.reshape(-1, 3), np.broadcast_to(up, dirs.shape).reshape(-1, 3) + r.normal(size=(N * per, 3)) * .12, L * s, W * s, m, 4, droop * r.uniform(.4, 1.8, N * per))
    o['soft'] = 1
    o.location = loc
    if core:
        c = bpy.data.meshes.new(name + '芯')
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.Diagonal((rad[0] * CORE, rad[1] * CORE, rad[2] * CORE, 1)))
        bm.to_mesh(c), bm.free()
        obj(name + '芯', c, 'leaf_core', loc)
    if twig:
        T = [spline(np.array([(q[0] * .12, q[1] * .12, -rad[2] * .85), q * np.array([.45, .45, .3]), q * .97]), 5) for q in p[r.integers(0, N, min(46, N))]]
        o2 = obj(name + '枝', tube_mesh(name + '枝', T, r.uniform(.006, .016, len(T)), 5), twig)
        o2.location = loc
    return o


def tree(loc, s, seed):
    """海边常见的常绿树：斜一点的干、几根主枝、一簇簇叶子"""
    if WEB:
        T, W = green.tree(loc, 5.3 * s, seed, 'pine' if seed % 4 == 1 else 'broad')
        return green.wood(T, W)
    r = np.random.default_rng(seed)
    x, y, z = loc
    P = np.array([(0, 0, 0), (.12, .05, 1.2), (.30, .1, 2.4), (.35, .2, 3.4)]) * s
    T, W = [spline(P, 5)], [.15 * s]
    for i in range(6):
        a, h = i * 1.05 + r.uniform(-.3, .3), r.uniform(1.9, 3.3) * s
        b = np.array([.25 * s, .12 * s, h])
        e = b + np.array([math.cos(a) * 1.5, math.sin(a) * 1.5, r.uniform(.7, 1.5)]) * s
        T.append(spline(np.array([b, (b + e) / 2 + (0, 0, .25 * s), e]), 5)), W.append(.055 * s)
        for k in range(2):
            c = e * (1, 1, 1) + r.normal(0, .35 * s, 3)
            q = r.uniform(.75, 1.15) * s
            bush('树冠', (x + c[0], y + c[1], z + c[2]), (q, q, q * .72), 200, 8, .15, .062, 'leaf_dark', seed * 31 + i * 7 + k, droop=.3, rough=.4, low=-.6, twig=None)
    o = obj('树干', tube_mesh('树干', T, W, 9), 'bark')
    o.location = loc


def strap(loc, n, L, W, seed, m='leaf_dark', up=.9):
    """龙血树、丝兰这类长条叶丛"""
    r = np.random.default_rng(seed)
    a, e = r.uniform(0, 6.28, n), np.abs(r.normal(0, .62, n)).clip(.08, 1.7)
    d = np.stack([np.cos(a) * np.sin(e), np.sin(a) * np.sin(e), np.cos(e) * up], 1)
    o = leaves('长条叶', np.zeros((n, 3)) + d * .05, d, np.tile((0, 0, 1.), (n, 1)) + r.normal(size=(n, 3)) * .1, L * r.uniform(.65, 1.1, n), W, m, 9, r.uniform(.15, .75, n), .22, 1.0, .55)
    o.location = loc
    return o


def surf(ob, xy):
    """落到某个对象表面"""
    out = []
    for x, y in xy:
        h, l, n, _ = ob.ray_cast((x, y, 30), (0, 0, -1))
        if h:
            out.append((*l, *n))
    return np.array(out)


def tufts():
    """几种草丛：细长弯垂、半枯"""
    T = []
    for k, (n, L, W, sp) in enumerate(((46, .30, .007, .55), (38, .42, .008, .7), (54, .20, .006, .8), (24, .55, .009, .5), (30, .13, .010, 1.0))):
        if WEB:
            n, W, L = int(n * .42), W * 1.9, L * 1.15
            LEAN[0] = True
        r = np.random.default_rng(40 + k)
        a, e = r.uniform(0, 6.28, n), np.abs(r.normal(0, sp, n)).clip(.03, 1.35)
        d = np.stack([np.cos(a) * np.sin(e), np.sin(a) * np.sin(e), np.cos(e)], 1)
        b = np.stack([r.normal(0, .045, n), r.normal(0, .045, n), np.zeros(n) - .015], 1)
        o = leaves('草丛', b, d, np.tile((0, 0, 1.), (n, 1)) + r.normal(size=(n, 3)) * .2, L * r.uniform(.5, 1.15, n), W, 'grass', 6, r.uniform(.2, 1.0, n), .1, 1., .35)
        o.location = (0, 0, -99)
        T.append(o)
    LEAN[0] = False
    return T


def grass_on_mound():
    use('草')
    T = tufts()
    ob = [q for q in bpy.data.objects if q.get('mound')][0]
    bpy.context.view_layer.update()
    ng = 1900 if WEB else 5200
    xy = np.stack([RN.uniform(-22, -7.9, ng), RN.uniform(-20.2, -12.6, ng)], 1)
    for p in surf(ob, xy):
        s = R.uniform(.55, 1.25)
        k = R.choices(range(5), (5, 4, 6, 1.5, 4))[0]
        dup(T[k], (p[0], p[1], p[2] - .01), (R.gauss(0, .16), R.gauss(0, .16), R.uniform(0, 6.28)), s)
    # 墙缝、路边、道砟边缘的野草
    pts = []
    from houses import WALL, path
    P, d = path(WALL)
    for _ in range(70):
        s = R.uniform(0, d[-1])
        x, y = np.interp(s, d, P[:, 0]) + R.gauss(0, .03), np.interp(s, d, P[:, 1]) - .06
        pts.append((x, y, ground(x, y) + .02, .45))
    for _ in range(90):
        x = R.choice((R.uniform(-14, -5.0), R.uniform(5.8, 20)))
        pts.append((x, R.choice((-1.72, 1.72)) + R.gauss(0, .06), -.22, .75))
    for _ in range(60):
        y = R.uniform(-11, -3.6)
        pts.append((curb_l(y) - .22 + R.gauss(0, .02), y, ground(curb_l(y), y) + .08, .28))
    for _ in range(150):                                                     # 枕木间、栏杆脚下的草
        x = R.choice((R.uniform(-30, -6.2), R.uniform(6.8, 34)))
        pts.append((x, R.choice((R.uniform(-.4, .4), -1.55, -1.7, 1.6, R.uniform(-1.4, 1.5))), -.24, R.uniform(.35, .95)))
    for _ in range(26):
        x = R.uniform(-9, 9)
        pts.append((x, 12.62 + R.gauss(0, .015), .10, .32))
    for x, y, z, s in pts:
        dup(T[R.choice((0, 2, 4))], (x, y, z), (0, 0, R.uniform(0, 6.28)), s * R.uniform(.6, 1.3))
    litter()
    for t in T:
        bpy.data.objects.remove(t)
    # 小黄花
    fl = lathe('小花', [(0, 0), (.010, .002), (.016, .006), (.008, .008), (0, .006)], 'flower_yellow', (0, 0, -99), n=8)
    for p in surf(ob, np.stack([RN.uniform(-19, -8.4, 60), RN.uniform(-18.6, -13.2, 60)], 1))[:44]:
        h = R.uniform(.18, .38)
        dup(fl, (p[0], p[1], p[2] + h), (R.gauss(0, .5), R.gauss(0, .5), 0), R.uniform(.8, 1.7))


def litter():
    """落叶：顺着路沿和墙脚聚，路中间零星几片"""
    import land
    n = 420 if WEB else 900
    P = []
    for _ in range(n):
        k = RN.random()
        if k < .38:
            y = RN.uniform(-26, -3.5); x = curb_r(y) - abs(RN.normal(.10, .12)) - .09
        elif k < .62:
            y = RN.uniform(-13, -3.8); x = curb_l(y) + abs(RN.normal(.10, .14)) + .22
        elif k < .80:
            y = RN.uniform(-9, -2.8); x = RN.uniform(5.8, 13)
            if x < curb_r(y) + .3: continue
            P.append((x, y, land.right_z(x, y) + .006)); continue
        else:
            y = RN.uniform(-24, -3); x = RN.uniform(-3, 7)
        if abs(y) < 1.8 or x > curb_r(y) - .05: continue
        P.append((x, y, land.road_z(x, y) + .006))
    P = np.array(P); N = len(P)
    a = RN.uniform(0, 6.28, N)
    d = np.stack([np.cos(a), np.sin(a), RN.normal(0, .12, N)], 1)
    s = RN.uniform(.5, 1.2, N)
    leaves('落叶', P, d, np.tile((0, 0, 1.), (N, 1)) + RN.normal(size=(N, 3)) * .16, .062 * s, .034 * s, 'leaf_dead', 4, RN.uniform(-.35, .25, N), .16, .8, .8)


def vine(name, starts, down, m='leaf_ivy', L=.075, dens=26, seed=3, out=(0, -1, 0), wander=.10):
    """从墙头垂下来的藤：茎贴墙往下走，叶子朝外"""
    if WEB:
        return green.vine(starts, down, seed, out, dens)
    dens = dens * (.55 if WEB else 1)
    r = np.random.default_rng(seed)
    out = np.array(out, float)
    T, B, D, N_ = [], [], [], []
    for s in starts:
        n = max(4, int(r.uniform(.35, 1.1) * down / .06))
        p = np.array(s, float)
        side = np.cross(out, (0, 0, 1.))
        pts = [p.copy()]
        v = 0.
        for i in range(n):
            v = v * .8 + r.normal(0, wander * .25)
            p = p + np.array([0, 0, -.06]) + side * v + out * r.normal(.002, .006)
            pts.append(p.copy())
        P = np.array(pts)
        T.append(P)
        k = max(3, int(n * .06 * dens))
        i = r.integers(0, len(P), k)
        B.append(P[i] + r.normal(0, .02, (k, 3)) + out * .012)
        D.append(side * r.normal(0, 1, (k, 1)) + np.array([0, 0, -1.]) * r.uniform(.2, 1.2, (k, 1)) + out * r.uniform(.15, .8, (k, 1)))
        N_.append(out + r.normal(0, .35, (k, 3)))
    obj(name + '茎', tube_mesh(name + '茎', T, .0032, 5), 'bark')
    B, D, N_ = map(np.concatenate, (B, D, N_))
    LEAN[0] = WEB
    s = r.uniform(.55, 1.2, len(B))
    o = leaves(name, B, D, N_, L * s, L * .85 * s, m, 5, r.uniform(-.05, .35, len(B)), .12, .8, .62)
    LEAN[0] = False
    return o


def hydrangea(seed, R0=.62, heads=26, palette=0):
    """一丛绣球：大叶成对，花球由百来朵四瓣小花组成"""
    r = np.random.default_rng(seed)
    p, n = blob(R0, R0, R0 * .82, heads, seed, .12, .02)
    n = unit(n + (0, 0, .55))
    B, D, U = [], [], []
    for q, m_ in zip(p, n):                                                   # 小花：费波那契球面
        rad = r.uniform(.070, .105)
        k = int(150 * (rad / .09) ** 2)
        i = np.arange(k) + .5
        ph, th = np.arccos(1 - 1.72 * i / k), i * 2.399963
        s = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
        t = unit(np.cross(m_, (.3, .9, .1)))
        M3 = np.stack([t, np.cross(m_, t), m_], 1)
        s = s @ M3.T
        c = q + m_ * .10 + s * rad * r.uniform(.90, 1.06, (k, 1))
        tt = unit(np.cross(s, r.normal(size=(k, 3))))
        bb = np.cross(s, tt)
        for j in range(4):
            a = j * math.pi / 2
            B.append(c), D.append(tt * math.cos(a) + bb * math.sin(a) + s * .16), U.append(s)
    B, D, U = map(np.concatenate, (B, D, U))
    sz = r.uniform(.85, 1.15, len(B))
    fl = leaves('绣球花瓣', B, D, U, .0165 * sz, .0155 * sz, f'petal{palette}', 4, r.uniform(-.1, .25, len(B)), .06, .55, .95)
    k = heads * 9
    q, m_ = blob(R0 * .97, R0 * .97, R0 * .78, k, seed + 9, .16, -.55)
    q = q * r.uniform(.72, 1.0, (len(q), 1))
    d = unit(m_ * np.array([1, 1, .25]) + r.normal(size=m_.shape) * .4)
    s = r.uniform(.7, 1.2, len(q))
    lf = leaves('绣球叶', q, d, m_ + (0, 0, .9), .15 * s, .10 * s, 'leaf_hyd', 7, r.uniform(.1, .5, len(q)), .16, .8, .72, .06)
    T = [spline(np.array([(a[0] * .15, a[1] * .15, -R0 * .8), a * np.array([.6, .6, .35]), a]), 5) for a in p]
    st = obj('绣球茎', tube_mesh('绣球茎', T, .0065, 6), 'stem')
    o = join(f'绣球丛{seed}', [fl, lf, st])
    o.location = (0, 0, -99)
    return o


def petal(name, a, b, c):
    @mat
    def f():
        g = G(name, 'uv')
        k = g.noise(2.2, 3, .5, g.geo('Position'))
        col = g.mix(g.ss(k, .30, .68), a, b)
        col = g.mix(g.mul(g.isl(), .35), col, c)
        col = g.mix(g.ss(g.xyz()[1], .35, .0, 0, .5), col, '#e8e4d4')
        f_ = g.bsdf(col, .55)
        return g.out(g.n('ShaderNodeMixShader', {0: .35, 1: f_, 2: g.n('ShaderNodeBsdfTranslucent', {0: col}).outputs[0]}).outputs[0])
    return f


MATS['petal0'] = petal('花瓣蓝', '#4a63c4', '#7a86dc', '#a9b4ea')
MATS['petal1'] = petal('花瓣紫', '#7a4fae', '#a57cc9', '#c9b2e2')
MATS['petal2'] = petal('花瓣粉', '#b8508a', '#d98bb4', '#ecc3d6')
MATS['petal3'] = petal('花瓣白蓝', '#8fa6d8', '#c4d2ee', '#e9eef6')


@mat
def flower_yellow():
    g = G('黄花')
    return g.out(g.bsdf('#d8b21c', .5))


@mat
def stem():
    g = G('花茎')
    return g.out(g.bsdf('#3f5426', .6))


def flowerbed():
    """花坛前沿：几丛绣球，杂着芒草和野草；铁路边也零星有"""
    from houses import WALL, path
    ob = [q for q in bpy.data.objects if q.get('mound')][0]
    bpy.context.view_layer.update()
    P, d = path(WALL)
    at = lambda s, off: (float(np.interp(s, d, P[:, 0])) - .25 * off, float(np.interp(s, d, P[:, 1])) + off)
    r = np.random.default_rng(77)
    for i in range(8):
        x, y = at(d[-1] * (.13 + i * .098), r.uniform(.55, .95))
        for p in surf(ob, [(x, y)]):
            R0 = r.uniform(.46, .68)
            green.hydrangea((p[0], p[1], p[2] + R0 * .52), R0, 90 + i, ('blue', 'violet', 'blue', 'pink', 'blue', 'violet', 'white', 'blue')[i])
    for i in range(46):
        x, y = at(d[-1] * r.uniform(.06, .97), r.uniform(.12, 2.6))
        for p in surf(ob, [(x, y)]):
            green.clump(p[:3], r.uniform(.42, .78) if i % 7 else r.uniform(1.1, 1.5), 300 + i, 'weed' if i % 7 else 'susuki')
    for i in range(70):                                                        # 铁路两侧栏杆脚下
        x = r.choice((r.uniform(-34, -6.5), r.uniform(7.2, 40)))
        green.clump((x, r.choice((-1.85, 1.85)) + r.normal(0, .08), -.22), r.uniform(.28, .55), 500 + i)


def build():
    grass_on_mound()
    use('灌木')
    if WEB:
        flowerbed()
    # 车库顶上那一大团暗树和龙血树
    for i, (x, y, z, a, b, c) in enumerate(((-9.6, -5.6, 5.35, 1.15, .85, .95), (-8.35, -5.3, 5.25, .85, .75, .80), (-11.2, -5.7, 5.5, 1.2, .9, 1.0), (-8.9, -4.6, 5.7, .95, .8, .85), (-10.4, -4.4, 5.9, 1.1, .9, .9))):
        for j in range(3):                                                   # 每团拆成几簇大小不一的，轮廓才不圆
            k = R.uniform(.45, .75)
            bush('车库灌木', (x + R.uniform(-.5, .5) * a, y + R.uniform(-.5, .5) * b, z + R.uniform(-.25, .55) * c), (a * k * R.uniform(.8, 1.3), b * k, c * k * R.uniform(.8, 1.35)), 330, 9, .11, .036, 'leaf_dark', 200 + i * 5 + j, droop=.3, rough=.45)
    for i in range(7):                                                       # 玻璃围栏后面的绿植
        bush('阳台后灌木', (-8.4 - R.uniform(0, 1.4), -3.0 + i * .62, 5.45 + R.uniform(0, .5)), (R.uniform(.45, .7), .5, R.uniform(.5, .85)), 220, 9, .10, .034, 'leaf_dark', 400 + i, droop=.3, rough=.45)
    for i, (x, y, z, L) in enumerate(((-8.3, -5.6, 5.85, .95), (-7.75, -5.2, 5.35, 1.15), (-9.5, -5.9, 6.15, .85))):
        strap((x, y, z), 58, L, .040, 60 + i)
    # 广场内侧绿篱
    import land
    for i in range(20):
        x = 12.6 + i * 1.15
        bush('绿篱', (x, -14.35 + R.gauss(0, .06), land.right_z(x, -14) + 1.05 + R.gauss(0, .06)), (.82, .46, R.uniform(.55, .78)), 260, 9, .08, .030, 'leaf_shrub', 50 + i, droop=.12, rough=.30, low=-.95)
    use('藤')
    vine('压顶藤', [(x, -6.86 + R.gauss(0, .02), 4.72) for x in np.arange(-11.6, -7.7, .045)], .62, seed=4, dens=30)
    vine('护坡藤', [(-6.9 + R.uniform(0, .5), y, 4.10) for y in np.arange(-6.2, -2.0, .16)], .55, seed=8, out=(.88, 0, .47), dens=18)
    # 花坛石墙头垂下的藤：沿墙走线
    from houses import WALL, path, wall_top
    P, d = path(WALL)
    for i in range(9):                                                        # 花坛里的树篱
        s = d[-1] * (.10 + i * .085)
        x, y = np.interp(s, d, P[:, 0]) - .5, np.interp(s, d, P[:, 1]) + 1.7
        bush('花坛树篱', (x, y, ground(x, y) + 2.0), (.95, .8, .75), 300, 9, .09, .034, 'leaf_dark', 1500 + i, droop=.2, rough=.35, low=-.9)
    st = []
    for s in np.arange(d[-1] * .25, d[-1] * .97, .05):
        x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
        if R.random() < .55:
            st.append((x - .02, y + .10, ground(x, y) + 1.60))
    front = [q for q in st if q[0] < -9.4]
    vine('石墙藤', front, .55, seed=11, out=(.12, -.98, .12), dens=15, L=.06)
    vine('石墙藤侧', [q for q in st if q[0] >= -9.4], .6, seed=12, out=(.85, -.5, .12), dens=16, L=.06)
