"""两节铰接的江之电风格电车，绿 + 奶白。尺寸按 1000 形：全长 25.4 m、车体宽 2.4 m、屋顶高 3.4 m、转向架中心距 9.5 m × 2。
车头朝 +X，局部原点在轨面、整列正中。车内有座椅、灯管、吊环、行李架；不放真实标志。"""
import math

import bpy
import numpy as np

import mats  # noqa
from kit import *
from kit import G, R

HW, FLOOR, TOP, SKIRT = 1.2, 1.05, 2.90, .82
L2 = 12.55                                      # 半列长（到铰接中线）
X0 = .30                                        # 车体端头离铰接中线的距离，中间是折棚
ROOT = {}


@mat
def tr_green(): return _paint('车绿', '#12492f')


@mat
def tr_cream(): return _paint('车奶白', '#c9b98c')


@mat
def tr_gold(): return _paint('车金线', '#a8772a')


@mat
def tr_roof(): return _paint('车顶灰', '#6d7274', .6)


@mat
def tr_gray(): return _paint('车灰', '#7f8486', .45)


def _paint(name, col, rough=.26):
    g = G(name, 'object')
    n = g.noise(1.2, 5, .6)
    z = g.xyz()[2]
    c = g.mix(g.mul(g.ss(n, .45, .8), .22), col, '#2a2723')
    c = g.mix(g.mul(g.ss(z, 1.25, .8), .45), c, '#3b3027')                # 下摆的泥灰
    st = g.ss(g.noise(1, 4, .6, g.scale(None, (14, 14, .6))), .5, .8)
    c = g.mix(g.mul(st, .16), c, '#26231f')
    return g.out(g.bsdf(c, g.add(rough, g.mul(n, .12)), coat=.35, nrm=g.bump(g.noise(2.2, 3), .0025, .5)))


@mat
def tr_under(): return mats.metal_rust('车底', '#1d1c1b', .5, 'object', .7, .2)


@mat
def tr_wall(): return _paint('车内壁', '#cdc3ae', .4)


@mat
def tr_floor(): return _paint('车内地板', '#5d4634', .5)


@mat
def tr_seat():
    g = G('座椅', 'object')
    n = g.noise(70, 3)
    s = g.m2('SINE', g.mul(g.xyz()[0], 90))
    c = g.mix(g.add(g.mul(n, .5), g.mul(s, .12)), '#141f16', '#263527')
    return g.out(g.bsdf(c, .9, sheen=.4, nrm=g.bump(n, .002, .7)))


@mat
def tr_tube():
    g = G('车内灯管')
    return g.out(g.bsdf('#ffffff', .3, em=lin('#ffeccb'), ems=60.))


@mat
def tr_head():
    g = G('车头灯')
    return g.out(g.bsdf('#ffffff', .1, em=lin('#ffe9c4'), ems=140.))


@mat
def tr_tail(): return mats.lamp('车尾灯', '#ff1a10', 14)


@mat
def tr_led(): return mats.lamp('车头字幕', '#fff2d8', 5., '#101010')


@mat
def tr_glass():
    g = G('车窗')
    f = g.n('ShaderNodeFresnel', {0: 1.5}).outputs[0]
    t = g.n('ShaderNodeBsdfTransparent', {0: '#ece6dc'}).outputs[0]
    r = g.n('ShaderNodeBsdfGlossy', {0: (1., 1., 1.), 1: .02}).outputs[0]
    return g.out(g.n('ShaderNodeMixShader', {0: g.add(g.mul(f, .9), .03), 1: t, 2: r}).outputs[0])


@mat
def tr_rubber():
    g = G('窗胶条')
    return g.out(g.bsdf('#111111', .6))


def rr(x0, y0, x1, y1, r=.06, n=5):
    """圆角矩形"""
    P = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        P += [(cx + r * math.cos(math.radians(a + t)), cy + r * math.sin(math.radians(a + t))) for t in np.linspace(0, 90, n)]
    return P


def plate(name, outer, holes, th, m):
    """带洞的薄板：局部 xy 平面，厚度沿 z"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.fill_mode, cu.extrude = '2D', 'BOTH', th / 2
    for P in [outer] + holes:
        s = cu.splines.new('POLY')
        s.points.add(len(P) - 1)
        for q, p in zip(s.points, P):
            q.co = (*p, 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o), bpy.data.curves.remove(cu)
    me.materials.clear()
    return obj(name, me, m, smooth=False)


# 一侧的开口：(起点, 宽, 种类)，从铰接端往车头数
BAYS = [(.62, .95, 'w'), (1.66, .95, 'w'), (2.78, 1.16, 'd'), (4.12, .98, 'w'), (5.19, .98, 'w'), (6.26, .98, 'w'), (7.33, .98, 'w'), (8.50, 1.16, 'd'), (9.84, .98, 'w'), (11.22, .66, 'c')]
ZW = (1.80, 2.60)


def side(s):
    """s=-1 朝坡（-Y），+1 朝海"""
    wins = [rr(a, ZW[0], a + w, ZW[1], .10) for a, w, k in BAYS if k == 'w']
    doors = [(a, a + w) for a, w, k in BAYS if k == 'd']
    cabs = [rr(a, 1.86, a + w, 2.56, .07) for a, w, k in BAYS if k == 'c']
    y = s * (HW - .02)
    up = (math.pi / 2, 0, 0)

    def put(o, dy=0.):
        o.rotation_euler, o.location = up, (0, y + s * dy, 0)
        return o
    dh = [[(a, SKIRT), (b, SKIRT), (b, 2.66), (a, 2.66)] for a, b in doors]
    # 侧墙按颜色分三段：下绿、窗带奶白、上檐绿
    segs = [(X0, doors[0][0]), (doors[0][1], doors[1][0]), (doors[1][1], L2 - .16)]
    for a, b in segs:
        put(plate('侧墙绿', [(a, SKIRT), (b, SKIRT), (b, 1.66), (a, 1.66)], [], .04, 'tr_green'))
        hs = [h for h in wins + cabs if a < h[0][0] - .1 and h[0][0] < b + .1]
        put(plate('侧墙白', [(a, 1.66), (b, 1.66), (b, 2.72), (a, 2.72)], hs, .04, 'tr_cream'))
    for a, b in doors:
        put(plate('门楣', [(a, 2.66), (b, 2.66), (b, 2.72), (a, 2.72)], [], .04, 'tr_cream'))
    put(plate('上檐', [(X0, 2.72), (L2 - .16, 2.72), (L2 - .16, TOP + .02), (X0, TOP + .02)], [], .04, 'tr_green'))
    for z, h in ((1.675, .022), (1.60, .012), (2.715, .016)):
        for a, b in segs:
            box('金线', (b - a, .004, h), ((a + b) / 2, y + s * .021, z), 'tr_gold', 0)
    box('雨檐', (L2 - .6, .03, .025), (L2 / 2 + .10, y + s * .03, TOP - .02), 'tr_gray', .004)
    for a, w, k in BAYS:
        if k == 'd':
            for i in (0, 1):                                                 # 双开门，稍微内凹
                x0, x1 = a + i * w / 2 + .006, a + (i + 1) * w / 2 - .006
                h = [rr(x0 + .09, 1.52, x1 - .09, 2.50, .07)]
                put(plate('门下', [(x0, SKIRT + .04), (x1, SKIRT + .04), (x1, 1.46), (x0, 1.46)], [], .03, 'tr_green'), -.035)
                put(plate('门上', [(x0, 1.46), (x1, 1.46), (x1, 2.66), (x0, 2.66)], h, .03, 'tr_cream'), -.035)
                put(plate('门玻璃', rr(x0 + .07, 1.50, x1 - .07, 2.52, .07), [], .004, 'tr_glass'), -.035)
                put(plate('门胶条', rr(x0 + .075, 1.505, x1 - .075, 2.515, .08), h, .036, 'tr_rubber'), -.034)
            box('踏步', (w, .05, .04), (a + w / 2, y + s * .02, SKIRT - .02), 'tr_gray', .006)
            box('门灯', (.09, .03, .035), (a + w / 2, y + s * .03, 2.80), 'tr_tail', .004)
        else:
            z0, z1 = ZW if k == 'w' else (1.86, 2.56)
            put(plate('窗胶', rr(a - .025, z0 - .025, a + w + .025, z1 + .025, .12), [rr(a + .02, z0 + .02, a + w - .02, z1 - .02, .08)], .05, 'tr_rubber' if k == 'c' else 'chrome'))
            put(plate('窗玻璃', rr(a, z0, a + w, z1, .10), [], .004, 'tr_glass'), -.008)
            if k == 'w':
                box('窗中梃', (w, .03, .028), (a + w / 2, y - s * .008, 2.29), 'chrome', .004)
    text('车号', '1101', .13, (L2 - 2.5, y + s * .022, 1.36), 'tr_cream', (math.pi / 2, 0, 0 if s < 0 else math.pi))


def shell():
    """车顶弧面、地板、端墙"""
    a = np.linspace(0, math.pi, 25)
    prof = [(HW * math.copysign(abs(math.cos(t)) ** .55, math.cos(t)), TOP + .50 * math.sin(t) ** .72) for t in a]
    xs = [X0, X0 + .02, L2 - .5, L2 - .25, L2 - .1, L2 - .02]
    kz = [1, 1, 1, .90, .66, .25]
    V = [(x, p[0] * (1 - .02 * (1 - k)), TOP + (p[1] - TOP) * k) for x, k in zip(xs, kz) for p in prof]
    n = len(prof)
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n - 1)]
    obj('车顶', np_mesh('车顶', V, F), 'tr_roof')
    box('地板', (L2 - .4, HW * 2 - .08, .10), (L2 / 2 + .15, 0, FLOOR - .05), 'tr_floor', 0)
    p = plate('铰接端墙', [(-1.16, SKIRT), (1.16, SKIRT), (1.16, 3.0), (.9, 3.25), (-.9, 3.25), (-1.16, 3.0)], [rr(-.5, FLOOR, .5, 2.9, .05)], .04, 'tr_cream')
    p.rotation_euler, p.location = (math.pi / 2, 0, math.pi / 2), (X0 + .02, 0, 0)
    box('底架', (L2 - .2, HW * 2 - .3, .16), (L2 / 2, 0, FLOOR - .18), 'tr_under', .02)
    box('天花', (L2 - .3, 1.7, .02), (L2 / 2, 0, 3.04), 'tr_wall', 0)
    for s in (-1, 1):
        box('天花斜', (L2 - .3, .50, .02), (L2 / 2, s * 1.0, 2.90), 'tr_wall', 0, (-s * math.radians(32), 0, 0))
        box('内墙下', (L2 - 1.6, .02, .72), (L2 / 2 - .7, s * (HW - .07), 1.40), 'tr_wall', 0)
    # 客室端墙（驾驶室后）带窗
    p = plate('驾驶室隔墙', [(-1.12, FLOOR), (1.12, FLOOR), (1.12, 3.05), (-1.12, 3.05)], [rr(-.98, 1.85, -.35, 2.6, .05), rr(-.27, 1.75, .27, 2.6, .05), rr(.35, 1.85, .98, 2.6, .05)], .03, 'tr_wall')
    p.rotation_euler, p.location = (math.pi / 2, 0, math.pi / 2), (L2 - 1.55, 0, 0)


def interior():
    for s in (-1, 1):
        for a, b in ((.35, 2.62), (4.05, 8.36), (9.76, 10.85)):
            box('坐垫', (b - a, .50, .13), ((a + b) / 2, s * .87, 1.47), 'tr_seat', .045)
            box('靠背', (b - a, .10, .50), ((a + b) / 2, s * 1.08, 1.80), 'tr_seat', .04, (s * math.radians(-9), 0, 0))
            box('座下', (b - a, .40, .34), ((a + b) / 2, s * .90, 1.23), 'tr_wall', .01)
            for x in (a - .02, b + .02):
                tube('立柱', [(x, s * .60, FLOOR), (x, s * .60, 1.95), (x, s * .70, 2.3), (x, s * .78, 2.98)], .016, 'chrome', smooth_pts=5)
            tube('行李架', [(a, s * .78, 2.66), (b, s * .78, 2.66)], .012, 'chrome')
            for k in (.88, .98, 1.08):
                tube('行李架', [(a, s * k, 2.68), (b, s * k, 2.68)], .008, 'chrome')
        tube('吊环杆', [(.3, s * .55, 2.78), (L2 - 1.8, s * .55, 2.78)], .013, 'chrome')
    ring = [(.052 * math.sin(t) * (1 - .25 * math.cos(t)), 0, -.32 - .055 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 14)]
    T, B = [], []
    for s in (-1, 1):
        for x in np.arange(.6, L2 - 1.9, .36):
            T.append([(x + p[0], s * .55, 2.78 + p[2]) for p in ring])
            B.append([(x, s * .55, 2.78), (x, s * .55, 2.52)])
    obj('吊环', tube_mesh('吊环', T, .010, 6), 'tr_wall'), obj('吊带', tube_mesh('吊带', B, .009, 5), 'tr_cream')
    for s in (-1, 1):
        for i in range(8):
            x = .95 + i * 1.32
            box('灯座', (1.24, .13, .03), (x, s * .42, 3.02), 'tr_wall', .006)
            box('灯管', (1.18, .045, .035), (x, s * .42, 2.99), 'tr_tube', .012)
    for i in range(7):                                                       # 吊挂广告（空白色块，不写真实品牌）
        box('车厢海报', (.006, .50, .34), (1.4 + i * 1.5, 0, 2.80), ('sign_blue', 'sign_white', 'sign_green', 'sign_red')[i % 4], 0)


def face():
    """车头：三块前窗、字幕箱、头灯、尾灯、雨刮、排障器"""
    had = set(coll(CUR[0]).objects)
    W_ = [rr(-1.04, 1.78, -.40, 2.62, .09), rr(-.32, 1.78, .32, 2.62, .09), rr(.40, 1.78, 1.04, 2.62, .09)]
    plate('前脸绿', [(-HW, SKIRT), (HW, SKIRT), (HW, 1.66), (-HW, 1.66)], [], .05, 'tr_green')
    plate('前脸白', [(-HW, 1.66), (HW, 1.66), (HW, 2.72), (-HW, 2.72)], W_, .05, 'tr_cream')
    arc = [(HW * math.copysign(abs(math.cos(t)) ** .55, math.cos(t)), TOP + .42 * math.sin(t) ** .72) for t in np.linspace(0, math.pi, 25)]
    plate('前脸额', [(-HW, 2.72), (HW, 2.72)] + arc, [rr(-.42, 2.78, .42, 3.02, .03)], .05, 'tr_green')
    for h in W_:
        x0, x1 = min(p[0] for p in h), max(p[0] for p in h)
        plate('前窗胶', rr(x0 - .03, 1.75, x1 + .03, 2.65, .11), [rr(x0 + .015, 1.795, x1 - .015, 2.605, .08)], .06, 'tr_rubber')
        plate('前玻璃', rr(x0, 1.78, x1, 2.62, .09), [], .005, 'tr_glass')
    plate('字幕箱', rr(-.42, 2.78, .42, 3.02, .03), [], .02, 'lens_dark')
    for z, h in ((1.672, .022), (1.60, .012)):
        o = box('前金线', (HW * 2, h, .004), (0, z, .027), 'tr_gold', 0)
    obs = [o for o in coll(CUR[0]).objects if o not in had]
    o = join('前脸', obs)
    # 竖起来、朝 +X，并把两侧往后收成弧面
    o.data.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    n = len(o.data.vertices)
    c = np.empty(n * 3, np.float32)
    o.data.vertices.foreach_get('co', c)
    c = c.reshape(-1, 3)
    bend = lambda y, z: -.19 * np.abs(y / HW) ** 2.4 - .10 * np.clip((z - 1.7) / 1.6, 0, 1) ** 1.3
    c[:, 0] += bend(c[:, 1], c[:, 2])
    o.data.vertices.foreach_set('co', c.ravel())
    o.data.update()
    o.location = (L2, 0, 0)
    X = lambda y, z: L2 + float(bend(np.float32(y), np.float32(z)))
    rot = (0, math.pi / 2, 0)
    for s in (-1, 1):
        lathe('头灯圈', [(.125, -.02), (.125, .03), (.105, .035), (.100, .02), (.02, -.01), (0, -.01)], 'chrome', (X(s * .80, 1.36), s * .80, 1.36), rot, 32)
        lathe('头灯', [(.098, .012), (.07, .026), (0, .034)], 'tr_head', (X(s * .80, 1.36), s * .80, 1.36), rot, 32)
        lathe('尾灯', [(.055, 0), (.052, .03), (.03, .04), (0, .042)], 'red_off', (X(s * .80, 1.12) + .02, s * .80, 1.12), rot, 24)
        tube('雨刮', [(X(s * .72, 1.72) + .05, s * .72, 1.72), (X(s * .62, 2.35) + .05, s * .62, 2.35)], .008, 'steel_black')
        tube('扶手', [(X(s * 1.1, 1.75) + .05, s * 1.12, 1.45), (X(s * 1.1, 1.75) + .08, s * 1.12, 1.55), (X(s * 1.1, 2.3) + .06, s * 1.12, 2.4)], .011, 'chrome', smooth_pts=4)
    text('字幕', '鎌 倉', .19, (X(0, 2.9) + .034, 0, 2.90), 'tr_led', (math.pi / 2, 0, math.pi / 2))
    box('排障器', (.10, 1.9, .34), (L2 - .20, 0, .42), 'tr_under', .03)
    box('车钩', (.42, .20, .20), (L2 + .06, 0, .72), 'tr_under', .03)
    for s in (-.45, .45):
        tube('气管', [(L2 - .02, s, .80), (L2 + .12, s, .72), (L2 + .10, s, .52)], .018, 'steel_black', smooth_pts=5)
    box('驾驶台', (.42, 1.9, .55), (L2 - .52, 0, 1.45), 'steel_black', .04)
    box('司机椅', (.40, .45, .12), (L2 - 1.10, .50, 1.55), 'steel_black', .04), box('司机椅背', (.08, .44, .5), (L2 - 1.32, .50, 1.85), 'steel_black', .04)


def bogie(x):
    for ax in (-.82, .82):
        cyl('车轴', .07, 1.5, (x + ax, .75, .43), 'steel_black', (math.pi / 2, 0, 0), 14)
        for s in (-1, 1):
            y = s * .5665
            r = (math.pi / 2 if s < 0 else -math.pi / 2, 0, 0)
            lathe('车轮', [(0, -.02), (.12, .0), (.13, .035), (.33, .03), (.36, .05), (.43, .055), (.43, -.055), (.455, -.065), (.455, -.085), (.36, -.09), (.12, -.05), (0, -.05)], 'rail_side', (x + ax, y, .43), r, 40)
            box('轴箱', (.30, .16, .30), (x + ax, s * .92, .45), 'tr_under', .04)
            for k in (-.10, .10):
                lathe('弹簧', [(.05 + .012 * (i % 2), i * .018) for i in range(13)], 'steel_black', (x + ax + k, s * .92, .58), n=14)
    for s in (-1, 1):
        box('侧梁', (2.25, .13, .17), (x, s * .92, .74), 'tr_under', .035)
        box('摇枕簧', (.52, .20, .26), (x, s * .94, .55), 'tr_under', .04)
        box('闸瓦架', (.10, .10, .5), (x - .30, s * .60, .50), 'tr_under', .02), box('闸瓦架', (.10, .10, .5), (x + .30, s * .60, .50), 'tr_under', .02)
    box('横梁', (.42, 1.8, .20), (x, 0, .66), 'tr_under', .03)


def under():
    for x, w, h, d, m in ((3.0, 1.5, .46, .7, 'tr_under'), (4.8, 1.1, .40, .8, 'tr_gray'), (6.2, .9, .50, .7, 'tr_under'), (7.3, .8, .38, .6, 'tr_gray')):
        for s in (-1, 1):
            box('车底箱', (w, d, h), (x, s * .72, .80 - h / 2 + .06), m, .03)
            for k in range(int(w / .12)):
                box('散热缝', (.02, .006, h * .6), (x - w / 2 + .1 + k * .12, s * (.72 + d / 2 + .003), .80 - h / 2 + .06), 'steel_black', 0)
    for s in (-1, 1):
        cyl('风缸', .16, 1.3, (4.1, s * .35, .56), 'tr_under', (0, math.pi / 2, 0), 20, bevel=.05)


def roof_gear(panto):
    for x, w in ((4.2, 2.1), (8.2, 2.1)):
        box('空调', (w, 1.35, .32), (x, 0, 3.50), 'tr_gray', .07)
        for k in range(9):
            box('空调缝', (.03, 1.0, .012), (x - w * .36 + k * w * .09, 0, 3.665), 'steel_black', 0)
        for k in range(12):
            for s in (-1, 1):
                box('空调侧缝', (w * .06, .01, .014), (x - w * .4 + k * w * .072, s * .677, 3.52), 'steel_black', 0)
    tube('车顶电缆', [(1.2, .5, 3.42), (3, .55, 3.44), (6.3, .55, 3.44), (10.6, .5, 3.42)], .022, 'steel_black')
    cyl('天线', .012, .5, (L2 - 1.4, -.3, 3.35), 'steel_black', n=8)
    if not panto:
        return
    x, z0, zc = 6.2, 3.62, 5.045                                              # 菱形受电弓，弓头贴着接触线
    for a in (-.62, .62):
        for s in (-.52, .52):
            insul(x + a, s, 3.38, 2, .9)
    T = [[(x - .8, s, z0), (x + .8, s, z0)] for s in (-.52, .52)] + [[(x + a, -.52, z0), (x + a, .52, z0)] for a in (-.62, .62)]
    zm = (z0 + zc) / 2 + .02
    for d in (-1, 1):
        for s in (-1, 1):
            T += [[(x + d * .55, s * .50, z0), (x + d * 1.02, s * .42, zm)], [(x + d * 1.02, s * .42, zm), (x + d * .06, s * .36, zc - .09)]]
        T += [[(x + d * 1.02, -.42, zm), (x + d * 1.02, .42, zm)], [(x + d * .55, -.5, z0), (x + d * 1.02, .42, zm)], [(x + d * 1.02, -.42, zm), (x + d * .06, .36, zc - .09)]]
    obj('受电弓', tube_mesh('受电弓', T, .017, 8), 'galv_dark')
    for d in (-.14, .14):
        P = [(x + d, y, zc - .02 - .12 * max(0, abs(y) - .50) ** 1.3 / .25) for y in np.linspace(-.82, .82, 17)]
        obj('弓头', tube_mesh('弓头', [P], .018, 8), 'galv_dark')


from street import insul  # noqa: E402


def half(front):
    """半列：局部 x 0（铰接）→ L2（车头）"""
    use('电车')
    c = coll('电车')
    had = set(c.objects)
    side(-1), side(1), shell(), interior(), face(), under(), roof_gear(front)
    bogie(9.5)
    box('铰接棚内板', (.7, 2.0, .04), (0, 0, FLOOR + .0), 'tr_under', 0)
    o = join('车体前' if front else '车体后', [q for q in c.objects if q not in had])
    return o


def build(x=0., lights=True):
    """整列。x 是列车中点的位置，车头朝 +X"""
    use('电车')
    c = coll('电车')
    root = bpy.data.objects.new('电车', None)
    c.objects.link(root)
    a = half(True)
    b = half(False)
    b.rotation_euler = (0, 0, math.pi)
    # 尾端头灯换成熄灭、尾灯点亮
    for i, m in enumerate(b.data.materials):
        if m.name.startswith('车头灯'):
            b.data.materials[i] = M('lens_dark')
        if m.name.startswith('红灯灭'):
            b.data.materials[i] = M('tr_tail')
    had = set(c.objects)
    bogie(0)
    n = 23                                                                   # 铰接处的折棚
    V, F = [], []
    pr = [(-1.10, .95), (-1.12, 2.8), (-.95, 3.12), (0, 3.26), (.95, 3.12), (1.12, 2.8), (1.10, .95), (-1.10, .95)]
    for i in range(n):
        k = 1 - .045 * (i % 2)
        V += [((i / (n - 1) - .5) * .60, p[0] * k, 2 + (p[1] - 2) * k) for p in pr]
    F = [(i * 8 + j, i * 8 + j + 1, (i + 1) * 8 + j + 1, (i + 1) * 8 + j) for i in range(n - 1) for j in range(7)]
    obj('折棚', np_mesh('折棚', V, F, smooth=False), 'steel_black')
    m = join('铰接部', [q for q in c.objects if q not in had])
    for o in (a, b, m):
        o.parent = root
    if lights:
        import lights as li
        for d in (-1, 1):
            for k in range(4):
                l = li.lamp('车内光', 'AREA', (d * (1.7 + k * 2.75), 0, 2.93), 170, '#ffe6c2', 1., (0, 0, 0), shape='RECTANGLE', size_y=.9)
                l.data.size = 2.2
                l.visible_camera = l.visible_glossy = False
                l.parent = root
        for s in (-1, 1):
            l = li.lamp('车头光', 'SPOT', (L2 + .12, s * .80, 1.36), 900, '#ffe2b4', .09, (0, math.radians(-93), 0), spot_size=math.radians(52), spot_blend=.9)
            l.parent = root
    root.location = (x, 0, 0)
    ROOT['o'] = root
    return root
