"""高校前道口的周边：按地理院地图的房屋轮廓、1 米高程和实拍照片落位。
  左（东）：奶油色弧塔楼的房子、黄石框车库前的灰砌块坡道、铁轨上方那一排海景房、岔路、绿坡
  右（西）：人行道、两面凸面镜、病院立牌、医院长楼和挡墙
"""
import math

import bpy
import numpy as np

import crossing
import jhouse  # noqa
import land
from jhouse import House
from kit import *
from kit import R, WEB


def smooth(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# 实测海拔减去轨面 10.2 米；行是 v，列是 u
DU, DV = [-90, -75, -50, -30, -12, 14, 36, 62, 95], [-100, -75, -50, -30, -12]
DEM = np.array([[27, 26, 25, 24, 21, 11.5, 17, 18, 18], [21.6, 21.2, 20.4, 19.9, 18.1, 7.5, 12.7, 12.9, 13], [12.6, 12.3, 13.0, 14.5, 12.2, 7.3, 13.1, 13.3, 13.5], [8.2, 8.3, 9.1, 7.6, 5.1, 2.5, 5.5, 5.5, 5.5], [6.6, 6.7, 7.3, 7.0, 4.6, 1.3, 1.9, 2.0, 2.0]])


def dem(x, y):
    cols = [np.interp(x, DU, r) for r in DEM]
    return float(np.interp(y, DV, cols))


def hill(x, y):
    """左侧台地和坡：岔路贴着实测高程，房子那一排是平的"""
    z = dem(x, max(y, -100))
    if y > -9:                                                                # 台地前沿 → 铁轨边的护坡
        z = z * 1.
    return z + .12 * math.sin(x * .31 + y * .27) * smooth(-34, -44, y)


def terrain():
    use('周边')
    xs, ys = np.arange(-92, -9.4, 1.1), np.arange(-100, -7.0, 1.1)
    X, Y = np.meshgrid(xs, ys)
    Z = np.vectorize(hill)(X, Y)
    near = np.clip((X + 24) / 13, 0, 1) * np.clip((Y + 13) / 5, 0, 1)          # 靠近车库、塔楼一角压到旧台地以下
    Z = Z - near * 3.0
    for i in range(Z.shape[0]):                                               # 岔路口一带跟着路面走
        for j in range(Z.shape[1]):
            x, y = X[i, j], Y[i, j]
            k = smooth(-26, -12, x) * smooth(-10, -15, y) * smooth(-46, -34, y)
            if k > 0:
                Z[i, j] = Z[i, j] * (1 - k) + (ground(x, y) - .06) * k
    n, m = X.shape
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    F = np.stack([i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j], -1).reshape(-1, 4)
    c = np.stack([X, Y], -1).reshape(-1, 2)[F].mean(1)
    lane = np.abs(c[:, 1] - (-29.5 - 1.6 * np.sin((c[:, 0] + 20) / 26))) < 2.7
    yard = (c[:, 1] > -26.5) & (c[:, 1] < -7)
    obj('路面周边', np_mesh('路面周边', np.stack([X, Y, Z], -1).reshape(-1, 3), F, mat_idx=np.where(lane, 0, np.where(yard, 2, 1))), ['asphalt_old', 'turf', 'pavement'])
    # 右侧坡：医院后面
    xs, ys = np.arange(13, 95, 1.2), np.arange(-100, -13.0, 1.2)
    land.grid('路面周边右', xs, ys, lambda x, y: dem(x, y) * smooth(-13, -22, y) + (1 - smooth(-13, -22, y)) * land.right_z(x, max(y, -43)) - .04, 'turf')
    land.grid('路面周边前', np.arange(29, 95.1, 2), np.arange(-13.6, -1.8, .8), lambda x, y: land.right_z(29.5, y), 'asphalt_old')
    apron()
    # 铁轨上方的护坡：下半截混凝土，上半截长草
    use('铁路护坡')
    xs = np.arange(-92, -8.3, .8)
    V = []
    for x in xs:
        t = dem(x, -12) * smooth(-9, -20, x) + 4.7 * (1 - smooth(-9, -20, x))
        for y, z in ((-2.85, -.4), (-3.05, 1.2), (-3.35, 2.7), (-3.55, 2.75), (-4.4, 3.4 + (t - 4) * .15), (-6.0, 4.4 + (t - 4) * .6), (-8.2, t)):
            V.append((x, y, z + (.10 * math.sin(x * .9 + y) if z > 3 else 0)))
    F = [(a * 7 + b, a * 7 + b + 1, (a + 1) * 7 + b + 1, (a + 1) * 7 + b) for a in range(len(xs) - 1) for b in range(6)]
    obj('铁路挡墙', np_mesh('铁路挡墙', V, F, mat_idx=[0 if b < 3 else 1 for a in range(len(xs) - 1) for b in range(6)]), ['concrete', 'turf'])
    for x in np.arange(-90, -9, 6.0):
        box('挡墙扶壁', (.35, .5, 2.8), (x, -2.95, 1.1), 'concrete', .02, (math.radians(-9), 0, 0))
    from plants import bush
    from plants import tufts                                                    # 护坡上补草丛
    T = tufts()
    for _ in range(900 if WEB else 2600):
        x, k = R.uniform(-88, -9), R.random()
        t = dem(x, -12) * smooth(-9, -20, x) + 4.7 * (1 - smooth(-9, -20, x))
        dup(T[R.choice((0, 1, 2, 3))], (x, -3.7 - 4.3 * k, float(np.interp(3.7 + 4.3 * k, [3.55, 4.4, 6.0, 8.2], [2.75, 3.4 + (t - 4) * .15, 4.4 + (t - 4) * .6, t]))), (.3, 0, R.uniform(0, 6)), R.uniform(.9, 1.9))
    for q in T:
        bpy.data.objects.remove(q)
    for x in np.arange(-88, -10, 1.9):
        bush('护坡灌木', (x + R.uniform(-.6, .6), -5.4 + R.uniform(-.7, .5), 4.2 + R.uniform(-.2, .3)), (R.uniform(.7, 1.3), .7, R.uniform(.5, .9)), 210, 8, .12, .045, 'leaf_dark', 700 + int(x), droop=.3, rough=.4)


def apron():
    """车库门前的灰砌块坡道，从路沿一直铺到卷帘门"""
    use('地面')
    xs, ys = np.arange(-12.4, -3.6, .4), np.arange(-13.4, -6.2, .4)

    def z(x, y):
        k = smooth(-4.3, -8.5, x)
        return ground(x, y) * (1 - k) + (1.02 + .035 * (-7 - y)) * k + .012 + .02 * k
    land.grid('路面砌块', xs, ys, z, 'paver_gray', hole=lambda x, y: x > curb_l(y) + .25 or (x > curb_l(y) - 1.9 and y > -8.7))


def cream():
    """弧塔楼那栋：塔楼、褐石壁柱、深绿瓦坡屋面、屋顶露台"""
    z0, S = 4.72, 'cream_wall'
    use('奶油房')
    cyl('塔楼', 2.15, 6.9, (-14.7, -9.9, z0 - .4), S, n=72)
    lathe('塔楼压顶', [(2.02, 0), (2.24, 0), (2.24, .10), (2.02, .10)], 'sash_brown', (-14.7, -9.9, z0 + 6.46), n=72)
    for a, z, w, h, m in ((-1.35, 1.9, .55, 1.5, 'win_warm'), (-.72, 1.9, .55, 1.5, 'win_warm'), (-.05, 4.6, .60, .75, 'glass_dark'), (.45, 4.6, .60, .75, 'win_warm'), (-1.0, 4.6, .5, .75, 'glass_dark')):
        x, y = -14.7 + 2.15 * math.cos(a), -9.9 + 2.15 * math.sin(a)
        r = (0, 0, a + math.pi / 2)
        box('塔窗', (w, .05, h), (x, y, z0 + z), m, .0, r), box('塔窗框', (w + .12, .03, h + .12), (x, y, z0 + z), 'sash_brown', .004, r), box('塔窗台', (w + .2, .12, .05), (x, y, z0 + z - h / 2 - .06), 'sash_brown', .008, r)
    for x, y, w, d, h in ((-17.0, -11.4, 1.05, 1.15, 7.0), (-12.85, -7.6, .75, .75, 6.0)):
        box('褐石壁柱', (w, d, h), (x, y, z0 + h / 2 - .2), 'brick', .015), box('壁柱帽', (w + .12, d + .12, .08), (x, y, z0 + h - .18), 'concrete', .015)
    h = House('奶油主楼', 11.5, 9.0, S, 'sash_brown')                         # 主楼：平屋顶做露台
    h.body(5.6)
    h.flat_roof(5.6)
    for t, m in ((-3.6, 'win_warm'), (0, 'glass_dark'), (3.6, 'win_warm')):
        h.win('s', t, 1.55, 2.3, 2.0, m, 2), h.win('s', t, 4.2, 2.1, 1.35, m if t else 'win_warm', 2)
    h.balcony('s', 0, 3.0, 9.8, 1.2)
    h.win('w', -1.8, 1.7, 1.5, 1.2, 'win_warm', 2), h.win('w', 1.6, 4.3, 1.5, 1.1, 'glass_dark', 2)
    h.ac('w', .4, .2), h.pipe('w', 4.1, .2, 5.5), h.vent('w', -3.4, 4.9)
    T = [[(x, y, 6.0), (x, y, 7.0)] for x in np.arange(-5.5, 5.6, 1.1) for y in (-4.3, 4.3)] + [[(-5.5, y, q), (5.5, y, q)] for y in (-4.3, 4.3) for q in (6.5, 7.0)] + [[(x, -4.3, q), (x, 4.3, q)] for x in (-5.5, 5.5) for q in (6.5, 7.0)]
    obj('露台栏杆', tube_mesh('露台栏杆', [np.array(q, float) for q in T], .018, 8), 'sash_brown')
    h.done(-19.4, -5.4, z0)
    h = House('奶油侧翼', 6.4, 7.4, S, 'sash_brown')                         # 朝坡上的一翼：深绿瓦单坡 + 落水管
    h.body(4.4)
    h.pitched(4.4, 'roof_green', .42, .5, hip=True, ridge='x', rib=.27)
    h.win('n', -1.5, 1.7, 1.5, 1.3, 'win_warm', 2), h.win('n', 1.3, 1.7, 1.3, 1.3, 'glass_dark', 2), h.win('e', 0, 1.7, 1.6, 1.2, 'win_warm', 2)
    h.pipe('n', 2.9, .1, 4.2), h.meter('n', 2.2), h.ac('n', -.2, .15)
    h.done(-21.2, -12.2, z0 + .1)


def row():
    """护坡顶上朝海的一排，轮廓取自地图"""
    h = House('海景房甲', 13.6, 11.5, 'alc', 'sash_silver')                  # 白色现代风，大窗、玻璃栏板阳台
    h.body(6.1)
    h.flat_roof(6.1)
    h.win('s', -3.6, 1.6, 4.6, 2.2, 'win_warm', 3), h.win('s', 2.6, 1.6, 4.2, 2.2, 'glass_dark', 3), h.win('s', -2.9, 4.5, 5.4, 2.0, 'win_warm', 4), h.win('s', 3.8, 4.5, 2.6, 2.0, 'glass_dark', 2)
    h.balcony('s', -1.2, 3.15, 10.6, 1.5, 'frosted', 'sash_silver')
    h.win('w', -3, 4.6, 1.2, .8, 'glass_dark', 2), h.win('w', 2.5, 1.7, 1.6, 1.2, 'win_warm', 2), h.win('e', 1, 4.5, 1.6, 1.1, 'win_warm', 2), h.win('n', -3, 4.4, 1.2, .9, 'win_warm', 2), h.win('n', 2, 4.4, 1.6, 1.0, 'glass_dark', 2)
    h.door('n', -.4), h.ac('w', 0, .15), h.ac('e', -2, .15), h.pipe('w', 5.2, 0, 5.9), h.pipe('e', -5.2, 0, 5.9), h.heater('n', 4.6), h.meter('n', -2.4), h.vent('n', 4.2, 4.9), h.antenna(4, -3, 6.4)
    h.done(-42.3, -16.6, dem(-42, -16) + .1, .06)
    h = House('海景房乙', 13.2, 11.0, 'clapboard', 'sash_brown')            # 米色木板、褐瓦、二层木阳台
    h.body(5.7)
    h.pitched(5.7, 'roof_brown', .40, .65, False, 'x', .27)
    h.win('s', -3.4, 1.55, 3.4, 2.0, 'win_warm', 2, box_=True), h.win('s', 2.9, 1.55, 3.0, 2.0, 'glass_dark', 2, box_=True), h.win('s', -3.0, 4.2, 2.4, 1.6, 'glass_dark', 2), h.win('s', 2.9, 4.2, 2.8, 1.8, 'win_warm', 2)
    h.balcony('s', 2.6, 2.95, 6.2, 1.3, 'clapboard', 'sash_brown')
    h.win('e', -2.5, 4.2, 1.6, 1.1, 'win_warm', 2), h.win('e', 2.2, 1.6, 1.6, 1.1, 'glass_dark', 2), h.win('w', -2, 4.2, 1.2, .9, 'glass_dark', 2), h.win('w', 2, 1.6, 1.6, 1.1, 'win_warm', 2), h.win('n', 3, 4.3, 1.4, .9, 'win_warm', 2)
    h.door('n', 0), h.ac('e', .4, .15), h.ac('s', 5.6, .15), h.pipe('s', -6.3, 0, 5.4), h.pipe('n', 6.2, 0, 5.4), h.vent('w', 4, 4.8), h.vent('w', 4, 2.1), h.heater('n', -4), h.antenna(-4, 0, 7.6)
    h.done(-60.5, -17.6, dem(-60, -17) + .1, -.04)
    h = House('海景房丙', 12.4, 10.4, 'clapboard_blue', 'sash_silver')      # 灰蓝木板、四坡灰瓦
    h.body(5.9)
    h.pitched(5.9, 'roof_dark', .42, .6, True, 'x', .27)
    for t in (-3.6, .2, 3.8):
        h.win('s', t, 1.6, 2.4, 2.0, 'win_warm' if t < 0 else 'glass_dark', 2), h.win('s', t, 4.35, 2.0, 1.4, 'glass_dark' if t < 0 else 'win_warm', 2, grid=True)
    h.balcony('s', .1, 3.05, 10.4, 1.2)
    h.win('w', 1.4, 4.3, 1.6, 1.1, 'win_warm', 2), h.win('w', -2.2, 1.6, 1.3, 1.1, 'glass_dark', 2), h.win('e', 0, 4.3, 1.6, 1.1, 'glass_dark', 2)
    h.door('n', 1.0), h.ac('w', -.4, .15), h.pipe('w', 4.7, 0, 5.6), h.vent('w', 3.4, 4.9)
    h.done(-78.5, -18.2, dem(-78, -18) + .1, -.08)
    # 岔路北侧坡上露头的两栋
    for i, (x, y, w, d, wall, roof_, hip) in enumerate(((-52, -48, 9.5, 8.5, 'clapboard_white', 'roof_dark', True), (-33, -52, 9, 8.5, 'cream_wall', 'roof_brown', False), (-70, -50, 9, 9, 'alc', None, False))):
        h = House(f'坡上房{i}', w, d, wall, ('sash_brown', 'sash_silver')[i % 2])
        h.body(5.6)
        h.pitched(5.6, roof_, .42, .55, hip) if roof_ else h.flat_roof(5.6)
        for t in (-w * .27, w * .25):
            h.win('s', t, 1.6, 2.2, 1.9, ('win_warm', 'glass_dark')[(i + (t > 0)) % 2], 2), h.win('s', t, 4.2, 1.9, 1.4, ('glass_dark', 'win_warm')[(i + (t > 0)) % 2], 2)
        h.balcony('s', w * .2, 2.95, w * .5, 1.1, None if i else wall), h.win('w', .5, 4.2, 1.4, 1.0, 'win_warm', 2), h.ac('w', -1.5, .15), h.pipe('s', w / 2 - .2, 0, 5.3)
        h.done(x, y, dem(x, y) + .1, .12)
    # 院墙、门柱、院树
    use('院墙')
    for x in np.arange(-86, -26, 2.0):
        if abs((x + 86) % 18 - 9) > 1.6:
            z = dem(x, -25.4)
            box('院墙块', (1.98, .14, 1.1), (x, -25.6, z + .5), ('concrete', 'tile_pink')[int((x + 86) // 18) % 2], .01), box('院墙顶', (2.0, .22, .05), (x, -25.6, z + 1.07), 'concrete', .01)
    from plants import bush, tree
    for x, y, r in ((-31, -21, 1.0), (-51.5, -23.5, .9), (-69.5, -22, 1.2), (-34, -12.5, .8), (-52, -11, .7), (-70, -11.5, .8)):
        bush('院里灌木', (x, y, dem(x, y) + r * .7), (r, r * .9, r * .9), 420, 9, .10, .036, 'leaf_shrub', 900 + int(-x), droop=.2, rough=.4, low=-.8)
    for x, y, s in ((-24.5, -36.5, 1.0), (-42, -38, 1.25), (-61, -37, 1.1), (-80, -38, 1.2), (-28, -44, 1.3), (22, -40, 1.2), (30, -45, 1.3), (44, -44, 1.1), (17, -52, 1.2), (-16, -47, 1.15)):
        tree((x, y, dem(x, y) - .1), s, int(-x) + 50)


def right():
    """右侧：人行道立牌、凸面镜、医院长楼、挡墙绿篱"""
    crossing.use('道口设备')
    crossing.curve_mirror(4.75, -5.9, 2.55, .31, 30)
    crossing.curve_mirror(6.9, -7.4, 2.70, .40, -6, land.right_z(6.9, -7.4))
    z = crossing.post(3.95 + .55, -7.2, 2.75, .030, 'galv')
    use('道口设备')
    cyl('圆牌背', .30, .003, (4.5, -7.166, z + 2.45), 'sign_back', (-math.pi / 2, 0, 0), 40)
    box('黄告示', (.62, .012, .26), (4.5, -7.24, z + 1.75), 'yellow_paint', .003)
    text('黄告示字', '撮影は歩道から', .075, (4.5, -7.248, z + 1.76), 'sign_black')
    # 病院立牌挂在坡上的钢管杆上（院名是虚构的）
    x, y = 9.0, -20.5
    z = land.right_z(x, y)
    cyl('钢管杆', .17, 10.4, (x, y, z), 'steel_blue', n=30, r2=.13)
    for h in (2.2, 4.3, 6.1, 8.0, 9.6):
        cyl('抱箍', .18, .05, (x, y, z + h), 'galv_dark', n=30)
    box('立牌', (.86, .16, 2.3), (x - .72, y, z + 6.6), 'sign_white', .07), box('立牌蓝边', (.90, .13, 2.34), (x - .72, y, z + 6.6), 'sign_blue', .07)
    for s in (-1, 1):
        text('院名', ['青', '湾', '病', '院'], .40, (x - .72, y + s * .083, z + 6.75), 'sign_blue', (math.pi / 2, 0, 0 if s < 0 else math.pi), vertical=True)
        box('电话底', (.62, .004, .14), (x - .72, y + s * .083, z + 5.70), 'sign_blue', 0)
    for h in (5.7, 7.5):
        tube('立牌臂', [(x, y, z + h), (x - .4, y, z + h)], .022, 'galv')
    # 医院长楼：地图上 106 × 21 米，屏障里看得到的西段；三层，一间一间的阳台
    use('医院')
    zb = 2.2
    for (x0, x1, y0, y1, hh) in ((32.5, 84, -35.5, -17.5, 10.6), (46, 78, -62, -47, 13.5)):
        z = zb if y1 > -20 else dem(60, -50) - .3
        w, d, cx, cy = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2
        box('医院楼', (w, d, hh), (cx, cy, z + hh / 2), 'beige_alc', .02), box('医院基', (w + .8, d + .8, 4), (cx, cy, z - 1.9), 'concrete_dark', .02)
        box('医院檐', (w + .5, d + .5, .35), (cx, cy, z + hh + .1), 'concrete', .02), box('医院屋面', (w - .4, d - .4, .05), (cx, cy, z + hh + .29), 'concrete_dark', 0)
        nf = int(hh / 3.4)
        for f in range(nf):
            fz = z + 1.75 + f * 3.4
            box('层线', (w + .06, d + .06, .10), (cx, cy, z + (f + 1) * 3.4 - .1), 'concrete', .01)
            for i in range(int(w / 3.4)):
                x = x0 + 1.9 + i * 3.4
                lit = ('win_warm', 'glass_dark', 'win_cool', 'glass_dark', 'win_warm')[(i * 7 + f * 3) % 5]
                box('病房窗', (2.3, .05, 1.5), (x, y1 - .01, fz), lit, 0)
                for q in (-1.17, 0, 1.17):
                    box('窗框', (.06, .12, 1.56), (x + q, y1 + .03, fz), 'sash_silver', .004)
                for q in (-.78, .78):
                    box('窗框', (2.42, .12, .06), (x, y1 + .03, fz + q), 'sash_silver', .004)
                if f and y1 > -20:
                    box('病房阳台板', (3.1, 1.0, .14), (x, y1 + .5, fz - 1.35), 'concrete', .012), box('病房栏板', (3.1, .08, .95), (x, y1 + .97, fz - .82), 'beige_alc', .01), box('栏板帽', (3.14, .13, .05), (x, y1 + .97, fz - .33), 'sash_silver', .008)
                if i % 4 == 1 and y1 > -20:
                    tube('楼落水', [(x + 1.7, y1 + .06, z), (x + 1.7, y1 + .06, z + hh - .1)], .045, 'white_paint')
        for i in range(5):
            box('西窗', (.05, 1.5, 1.4), (x0 + .01, y0 + 2 + i * (d - 4) / 4, z + 1.75 + (i % 3) * 3.4), ('win_warm', 'glass_dark')[i % 2], 0), box('西窗框', (.10, 1.62, .06), (x0 - .02, y0 + 2 + i * (d - 4) / 4, z + 1.0 + (i % 3) * 3.4), 'sash_silver', .004)
        for i in range(int(w / 9)):
            box('屋顶机组', (2.4, 1.5, 1.3), (x0 + 6 + i * 9, cy, z + hh + .95), 'cream_paint', .05)
            box('机组栅', (2.0, .02, .8), (x0 + 6 + i * 9, cy + .76, z + hh + .95), 'steel_black', 0)
        box('水箱', (2.8, 2.2, 2.0), (x1 - 6, cy, z + hh + 1.7), 'gray_paint', .05)
    from plants import bush
    for i in range(24):                                                       # 坡道右侧人行道边的树篱
        y = -9.6 - i * .95
        x = curb_r(y) + 2.4
        bush('坡道树篱', (x, y, land.right_z(x, y) + .75), (.75, .72, R.uniform(.7, 1.0)), 260, 9, .085, .032, 'leaf_shrub', 1200 + i, droop=.15, rough=.35, low=-.95)
    for i in range(16):
        x = 32 + i * 3.2
        bush('医院树篱', (x, -16.1, 2.5), (1.7, .6, .75), 300, 8, .10, .036, 'leaf_dark', 1300 + i, droop=.2, rough=.3, low=-.95)


@mat
def turf():
    import mats
    g = G('草坡')
    n = g.noise(1.2, 7, .66)
    c = g.mix(g.ss(n, .3, .7), '#2f4220', '#5d6b33')
    c = g.mix(g.mul(g.ss(g.noise(5, 6, .7), .5, .72), .5), c, '#6f6238')
    return g.out(g.bsdf(c, .95, nrm=g.bump(g.noise(22, 5), .03, 1.)))


@mat
def steel_blue():
    import mats
    return mats.metal_rust('钢管杆漆', '#33404a', .08, rough=.42, metal=.3)


def build():
    terrain()
    cream()
    row()
    right()
