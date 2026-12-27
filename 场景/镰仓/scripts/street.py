"""电线杆、变压器、电线、接触网、路灯、信号灯。"""
import math

import bpy
import numpy as np

import mats  # noqa
from kit import *
from kit import R, WEB

WIRES, THICK = {}, []


def wire(a, b, s, r=.008, wob=0.):
    P = sag(a, b, s)
    if wob:
        P[:, 2] += wob * np.sin(np.linspace(0, 9, len(P))) * np.linspace(0, 1, len(P)) * np.linspace(1, 0, len(P)) * 4
    WIRES.setdefault(round(r, 4), []).append(P)
    return P


def spiral(P, a, b, r=.035, pitch=.16):
    """吊线上缠的螺旋挂钩，只缠一段"""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    s = np.arange(L[-1] * a, L[-1] * b, pitch / 9)
    Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1)
    t = s / pitch * 2 * np.pi
    d = P[-1] - P[0]
    d /= np.linalg.norm(d)
    n = np.cross(d, (0, 0, 1.))
    n /= np.linalg.norm(n)
    Q += r * np.cos(t)[:, None] * n + r * (np.sin(t) - 1)[:, None] * np.array([0, 0, 1.])
    WIRES.setdefault(.0032, []).append(Q)


def insul(x, y, z, k=3, s=1., rot=(0, 0, 0)):
    p = [(.012, 0), (.012, .02)]
    for i in range(k):
        q = .025 + i * .045
        p += [(.050, q), (.054, q + .008), (.022, q + .026), (.022, q + .042)]
    p += [(.018, .03 + k * .045), (0, .035 + k * .045)]
    return lathe('瓷瓶', [(a * s, b * s) for a, b in p], 'insulator', (x, y, z), rot, 18)


def bracket(x, y, z):
    """架线柱的角钢悬臂 + 斜撑 + 吊瓶"""
    s = 1 if y < 0 else -1
    box('悬臂', (.09, 3.5, .09), (x, y + s * 1.62, z), 'galv_dark', .006)
    a = np.array([x, y + s * .12, z - .95])
    b = np.array([x, y + s * 1.45, z - .05])
    tube('悬臂撑', [a, b], .032, 'galv_dark')
    for h in (z - .98, z):
        cyl('悬臂箍', .185, .09, (x, y, h - .045), 'galv_dark', n=30)
    insul(x, -.0, z - .40, 4, 1.05)
    tube('吊杆', [(x, 0, z - .05), (x, 0, z - .22)], .010, 'galv_dark')
    tube('曲线拉线', [(x, y + s * .2, z - .62), (x, -.35 * s, 5.10)], .006, 'cable')
    insul(x, y + s * .75, z - .74, 3, .9, (-math.radians(62) * s, 0, 0))


def big_pole(x, y, z, H):
    """右侧主杆：横担、柱上变压器、低压架、路灯、踏脚钉"""
    use('主电杆')
    rad = lambda h: .175 - .055 * h / H
    cyl('主杆', .175, H, (x, y, z), 'pole_old', n=36, r2=.12)
    top = z + H
    box('横担', (1.75, .085, .085), (x, y - .15, top - .32), 'galv_dark', .006)
    for s in (-1, 1):
        tube('斜撑', [(x + s * .62, y - .15, top - .36), (x + s * .10, y - .13, top - .95)], .018, 'galv_dark')
        insul(x + s * .72, y - .15, top - .28, 4)
    insul(x, y, top - .01, 3)
    # 第二层短横担
    box('横担二', (1.05, .08, .08), (x + .12, y - .15, top - .98), 'galv_dark', .006)
    for q in (-.36, .60):
        insul(x + q, y - .15, top - .94, 3)
    # 伸到铁轨上方的角钢悬臂，接触网就吊在上面（实拍：大电杆兼做架线柱）
    bracket(x, y, z + 6.35)
    # 低压架、开关箱、抱箍、竖管
    for h in (H - 1.0, H - 1.35, H - 2.15, H - 2.55, H - 2.95, H - 3.6, H - 4.4, H - 5.2, H - 6.1, H - 7.2, H - 8.4):
        cyl('抱箍', rad(h) + .008, .045, (x, y, z + h), 'galv_dark', n=30)
        if R.random() < .75:
            box('抱箍耳', (.09, .03, .045), (x + rad(h) + .03, y - .03, z + h + .022), 'galv_dark', .004)
    for h, w in ((H - 1.12, .8), (H - 1.52, .6), (H - 4.0, .9)):
        box('短横担', (w, .05, .05), (x + .18, y - .16, z + h), 'galv_dark', .004)
        for q in (-.25, .45):
            insul(x + q, y - .20, z + h - .02, 1, .9, (math.pi / 2, 0, 0))
    box('开关箱', (.26, .20, .44), (x + .28, y - .10, z + H - 4.35), 'gray_paint', .015)
    box('电缆接头盒', (.34, .16, .22), (x - .30, y - .12, z + H - 6.0), 'gray_paint', .02)
    lathe('接线筒', [(0, 0), (.10, .01), (.11, .05), (.11, .30), (.08, .34), (0, .35)], 'steel_black', (x + .42, y - .16, z + H - 3.55), (0, math.pi / 2, .3), 20)
    for q, r_, h0, h1 in ((.19, .020, 0, H - 2.6), (.23, .024, 0, H - 3.8), (-.16, .010, .4, H - 3.2)):
        k = np.linspace(h0, h1, 14)
        tube('竖管', [(x + (rad(h) + r_ + .01) * math.sin(q * 9), y - (rad(h) + r_ + .01) * math.cos(q * 9), z + h) for h in k], r_, 'steel_black')
    th = np.linspace(-.5, 4.6, 26)
    tube('余缆圈', [(x + .42 + .24 * math.cos(t), y - .19 - .01 * i / 8, z + H - 4.75 + .27 * math.sin(t)) for i, t in enumerate(th)], .010, 'cable')
    tube('支架环', [(x - .12, y - .1, z + H - 7.2), (x - .85, y - .14, z + H - 7.65), (x - .74, y - .14, z + H - 7.72), (x - .12, y - .1, z + H - 7.62)], .012, 'galv_dark')
    for h in np.arange(2.0, H - 1, .45):
        s = 1 if int(h / .45) % 2 else -1
        tube('踏脚钉', [(x + s * rad(h), y, z + h), (x + s * (rad(h) + .13), y, z + h)], .008, 'galv_dark')
    return top


def plain_pole(x, y, z, H, m='pole', r=.15, r2=.11, arms=((-.35, 1.2),)):
    use('电杆')
    cyl('杆', r, H, (x, y, z), m, n=28, r2=r2)
    cyl('杆顶', r2 + .004, .03, (x, y, z + H - .01), 'galv_dark', n=28)
    for h in np.arange(H - .6, 1.5, -.95):
        cyl('抱箍', r - (r - r2) * h / H + .007, .04, (x, y, z + h), 'galv_dark', n=24)
        s = R.choice((-1, 1))
        tube('踏脚钉', [(x + s * r2, y, z + h - .3), (x + s * (r2 + .17), y, z + h - .3)], .009, 'galv_dark')
    for dh, w in arms:
        box('横担', (w, .07, .07), (x, y - r2 - .04, z + H + dh), 'galv_dark', .005)


def signal_arm(x, y, z):
    """134 号的车灯悬臂和路口名牌（公共路牌，写的是真实路口名）"""
    use('信号灯')
    tube('信号臂', [(x, y, z), (x, y + 2.9, z + .05)], .032, 'galv')
    box('信号箱', (.17, 1.12, .36), (x, y + 2.6, z + .02), 'gray_paint', .08)
    for s in (-1, 1):
        for i, m in enumerate(('green_on', 'lens_dark', 'lens_dark')):
            yy = y + 2.24 + i * .36
            lathe('车灯镜', [(.135, 0), (.12, .02), (.06, .035), (0, .04)], m, (x + s * .088, yy, z + .02), (0, s * math.pi / 2, 0), 24)
            a = np.linspace(0, math.pi, 16)
            V = [(x + s * .09, yy + .15 * math.cos(t), z + .02 + .15 * math.sin(t)) for t in a] + [(x + s * .29, yy + .155 * math.cos(t), z + .01 + .155 * math.sin(t)) for t in a]
            obj('车灯檐', np_mesh('车灯檐', V, [(q, q + 1, 17 + q, 16 + q) for q in range(15)]), 'gray_paint')
    box('路口牌', (.02, 1.15, .46), (x, y + 1.25, z + .02), 'sign_white', .004)
    for s in (-1, 1):
        r = (math.pi / 2, 0, s * math.pi / 2)
        text('路口名', '鎌倉高校駅前', .165, (x + s * .012, y + 1.25, z + .09), 'sign_blue', r)
        text('路口英', 'Kamakura koko Sta.', .095, (x + s * .012, y + 1.25, z - .10), 'sign_blue', r)
    box('信号控制箱', (.30, .24, 1.05), (x, y - .22, 1.35), 'gray_paint', .02)
    # 蓝底白箭头 + 货车辅牌
    px, py = 17.6, 4.05
    cyl('箭头牌柱', .028, 2.95, (px, py, .1), 'cream_rust', n=16)
    for s in (-1, 1):
        cyl('箭头牌', .30, .003, (px + s * .032, py, 2.65), 'sign_blue', (0, s * math.pi / 2, 0), 44)
        box('箭杆', (.001, .055, .26), (px + s * .0365, py, 2.60), 'sign_white', 0)
        for q in (-1, 1):
            box('箭翼', (.001, .055, .17), (px + s * .0365, py + q * .05, 2.735), 'sign_white', 0, (q * math.radians(42), 0, 0))
        box('辅牌', (.003, .42, .24), (px + s * .032, py, 2.18), 'sign_white', .001)
        box('货车', (.001, .17, .09), (px + s * .0345, py - .03, 2.19), 'sign_black', 0), box('车头', (.001, .06, .06), (px + s * .0345, py + .10, 2.175), 'sign_black', 0)


def lamp_pole(x, y):
    """道口靠海侧的茶色钢管柱，挑出一盏 LED 路灯"""
    use('主电杆')
    cyl('茶色柱', .085, 7.4, (x, y, 0), 'steel_brown', n=28, r2=.07)
    for h in (2.2, 4.4, 5.9, 6.6, 7.1):
        cyl('抱箍', .092, .05, (x, y, h), 'galv_dark', n=28)
    box('柱上箱', (.20, .16, .34), (x + .14, y - .04, 6.25), 'steel_black', .02)
    tube('灯臂', [(x, y, 5.75), (x - .55, y - .30, 5.98), (x - 1.05, y - .58, 5.95)], .024, 'galv', smooth_pts=6)
    r = (0, math.radians(4), math.radians(29))
    box('路灯壳', (.66, .25, .10), (x - 1.32, y - .73, 5.93), 'white_paint', .035, r)
    box('路灯面', (.40, .17, .012), (x - 1.34, y - .74, 5.872), 'white_bulb', .002, r)
    # 海侧步道上的高杆灯
    for px in (-16.5, 21.5, 46):
        cyl('高杆灯', .075, 8.2, (px, 11.9, .1), 'steel_brown', n=24, r2=.05)
        box('高杆灯头', (.20, .75, .07), (px, 11.45, 8.28), 'steel_brown', .02), box('高杆灯面', (.14, .42, .01), (px, 11.35, 8.24), 'white_bulb', 0)


def catenary():
    """单线直流接触网：承力索 + 吊弦 + 接触线，左侧墙上伸出的腕臂"""
    use('接触网')
    zc, zm = 5.05, 5.98
    for s in range(-3, 3):
        a, b = s * 28. + 6.95, s * 28. + 34.95
        m = wire((a, .0, zm), (b, .0, zm), .33, .0065)
        wire((a, .0, zc), (b, .0, zc), .015, .0075)
        for t in np.linspace(.06, .94, 8):
            q = m[int(t * 27)]
            WIRES[.0065].append(np.array([(q[0], 0, q[2]), (q[0], 0, zc)]))
    for s in range(-2, 2):                                                   # 沿线的馈电线
        a, b = s * 28. + 6.95, s * 28. + 34.95
        for y, z_, r_ in ((-2.5, 9.35, .010), (-2.0, 7.4, .014), (-2.0, 7.05, .018)):
            wire((a, y, z_), (b, y, z_), .30, r_)
    if WEB:                                                                    # 接上沿线那一段
        wire((-84., 0, 5.734), (-77.05, 0, zm), .02, .0065), wire((-84., 0, zc), (-77.05, 0, zc), .002, .0075)
    for x in (-49.05, -21.05, 34.95, 62.95):
        cyl('架线柱', .165, 9.6, (x, -2.35, -.1), 'pole_old', n=30, r2=.115)
        box('架线柱横担', (1.4, .08, .08), (x, -2.52, 9.1), 'galv_dark', .006)
        for q in (-.6, .6):
            insul(x + q, -2.52, 9.13, 3)
        bracket(x, -2.35, 6.45)


def traffic_light():
    use('信号灯')
    x, y, z = 12.0, 11.0, .10
    cyl('信号柱', .070, 6.2, (x, y, z), 'steel_brown', n=26, r2=.058)
    cyl('信号柱座', .11, .10, (x, y, z), 'steel_brown', n=26)
    # 行人灯，朝坡（-Y）
    for dz in (2.62, 3.52):
        tube('灯架', [(x, y, z + dz), (x - .38, y, z + dz), (x - .40, y - .02, z + dz + (.07 if dz < 3 else -.07))], .018, 'steel_brown')
    box('行人灯箱', (.32, .16, .68), (x - .40, y - .02, z + 3.07), 'steel_brown', .035)
    for k, m in ((.16, 'ped_red'), (-.16, 'lens_dark')):
        box('灯面', (.25, .01, .25), (x - .40, y - .105, z + 3.07 + k), 'lens_dark', .01)
        if k > 0:
            walker_stand(x - .40, y - .112, z + 3.07 + k, .9, m)
    box('押ボタン牌', (.17, .012, .68), (x - .16, y - .02, z + 3.07), 'sign_white', .004)
    text('押', ['押', 'ボ', 'タ', 'ン', '式'], .115, (x - .16, y - .03, z + 3.07), 'sign_black', vertical=True)
    box('按钮盒', (.13, .10, .22), (x - .10, y - .06, z + 1.0), 'yellow_paint', .015)
    # 车灯，朝西（侧对镜头）
    box('车灯箱', (.18, 1.15, .36), (x + .20, y - .35, z + 5.55), 'steel_black', .08)
    for i, m in enumerate(('lens_dark', 'lens_dark', 'green_on')):
        yy = y - .72 + i * .36
        lathe('车灯镜', [(.135, 0), (.12, .02), (.06, .035), (0, .04)], m, (x + .29, yy, z + 5.55), (0, math.pi / 2, 0), 24)
        a = np.linspace(0, math.pi, 16)
        V = [(x + .29, yy + .15 * math.cos(t), z + 5.55 + .15 * math.sin(t)) for t in a] + [(x + .29 + .20, yy + .155 * math.cos(t), z + 5.54 + .155 * math.sin(t)) for t in a]
        obj('车灯檐', np_mesh('车灯檐', V, [(i_, i_ + 1, 17 + i_, 16 + i_) for i_ in range(15)]), 'steel_black')
    tube('车灯臂', [(x, y, z + 5.55), (x + .2, y - .1, z + 5.55)], .025, 'steel_brown')
    # 近侧另一根灯柱上的车灯（朝东）
    # 圆形标志，背对
    cyl('标志杆', .03, 3.3, (14.6, 11.2, .1), 'galv', n=14)
    for h in (2.62, 3.15):
        cyl('圆牌', .24, .003, (14.6, 11.23, .1 + h), 'sign_back', (-math.pi / 2, 0, 0), 36)
        for k in (-.08, .08):
            box('牌撑', (.36, .02, .025), (14.6, 11.215, .1 + h + k), 'galv', .003)


def walker_stand(x, y, z, s, m):
    cyl('灯人头', .032 * s, .002, (x, y, z + .085 * s), m, (math.pi / 2, 0, 0), 18)
    for a, b, w, h in ((0, .015, .075, .10), (-.047, .02, .018, .085), (.047, .02, .018, .085), (-.019, -.07, .028, .10), (.019, -.07, .028, .10)):
        box('灯人', (w * s, .002, h * s), (x + a * s, y, z + b * s), m, .0)


def build():
    WIRES.clear(), THICK.clear()
    X, Y = 6.95, -2.2
    z = .12
    H = 10.6
    top = big_pole(X, Y, z, H)
    plain_pole(13.7, 3.35, .0, 8.7, 'steel_brown', .10, .085, arms=())
    signal_arm(13.7, 3.35, 5.75)
    lamp_pole(6.15, 2.55)
    plain_pole(-12.4, 2.6, .0, 11.5, 'wood_pole', .16, .12, ((-.35, .9),))
    plain_pole(-13.9, 11.6, .1, 10.4, r=.14, r2=.11, arms=())
    use('电杆')
    box('拉线横担', (.07, .07, .85), (13.42, 3.2, 8.35), 'galv_dark', .005), box('横担臂', (.4, .06, .06), (13.55, 3.22, 7.9), 'galv_dark', .005)
    tube('横担撑', [(13.45, 3.22, 7.85), (13.68, 3.3, 6.9)], .02, 'galv_dark')
    for h in (6.0, 6.35, 6.7):
        for s in (-1, 1):
            insul(13.7 + s * .14, 3.3, h - .9, 1, 1.1, (0, s * math.pi / 2, 0))
    # 电线：主杆 ↔ 左木杆（跨过道口）、主杆 → 坡上（镜头右后方）、主杆 → 西
    use('电线')
    L = (-12.4, 2.5)
    for h, dz, s in ((-.18, -.25, .35), (-.18, -.40, .45), (-1.05, -.95, .55), (-1.12, -1.15, .75), (-1.55, -1.75, .95)):
        w = wire((L[0], L[1], 11.5 + dz), (X - (.72 if dz > -.5 else .1), Y - .15, top + h), s, .009 if dz > -.5 else .011)
        for q in (.03, .30, .93):                                # 绝缘套管
            i = int(q * 27)
            WIRES.setdefault(.018, []).append(w[i:i + 1 + (q < .1) + 1])
    spiral(w, .55, .72)
    wire((-14, 11.5, 7.2), (X - .1, Y - .1, z + 7.6), .30, .010)
    wire((-30, 11.6, 9.4), (-13.9, 11.6, 9.6), .3, .010), wire((-30, 11.6, 8.0), (-13.9, 11.6, 8.4), .3, .010)
    for zz, r_, s in ((7.15, .017, .30), (6.70, .017, .34)):                 # 实拍里两根粗绞线横过道口
        wire((-21.05, -2.3, zz + .1), (X - .15, Y, zz), s, r_)
    # 道口上方那根缠了护套的粗电缆
    P = sag((-6.9, -3.6, 4.35), (X - .30, Y - .1, 4.42), .55, 60)
    for k in range(3):                                                       # 到电杆前打个弯再贴杆往下
        tube('电缆弯', [(X - .32, Y - .1 + k * .03, 4.42 - k * .03), (X + .05 - k * .04, Y - .24, 4.62 - k * .06), (X + .20 + k * .012, Y - .12, 4.25), (X + .21 + k * .012, Y - .02 + k * .04, 3.4), (X + .20 + k * .012, Y - .02 + k * .05, .2)], .024, 'cable', smooth_pts=8)
    n = 2600
    t = np.linspace(0, 1, n)
    Q = np.stack([np.interp(t, np.linspace(0, 1, 60), P[:, i]) for i in range(3)], 1)
    rr = .037 + .0035 * np.sin(t * n * 1.3)
    a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    d = (P[-1] - P[0]) / np.linalg.norm(P[-1] - P[0])
    n1 = np.cross(d, (0, 0, 1.))
    n1 /= np.linalg.norm(n1)
    n2 = np.cross(n1, d)
    V = (Q[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * n1 + np.sin(a)[None, :, None] * n2)).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(10), indexing='ij')
    obj('粗电缆', np_mesh('粗电缆', V, np.stack([i * 10 + j, i * 10 + (j + 1) % 10, (i + 1) * 10 + (j + 1) % 10, (i + 1) * 10 + j], -1).reshape(-1, 4)), 'cable')
    # 往坡上去的一束：下一根电杆在镜头右后方
    U = (11.6, -36., ground(11.6, -36) + 10.6)
    plain_pole(U[0], U[1], ground(11.6, -36), 10.8, arms=((-.35, 1.7), (-1.6, .8)))
    use('电线')
    for dx, h0, h1, s, r_ in ((-.72, -.06, .25, .5, .009), (0, .10, .35, .5, .009), (.72, -.06, .25, .5, .009), (.3, -1.1, -.9, .9, .009), (.3, -1.5, -1.2, 1.1, .010), (.2, -2.5, -2.0, 1.4, .013), (.2, -2.75, -2.2, 1.7, .022), (.15, -2.95, -2.3, 2.0, .018), (.2, -3.3, -2.8, 1.8, .010)):
        w = wire((X + dx, Y - .15, top + h0), (U[0] + dx, U[1], U[2] + h1), s, r_)
        if r_ == .013:
            spiral(w, .02, .42, .042)
    w = wire((X + .2, Y - .15, top - 5.4), (U[0], U[1], U[2] - 4.4), 1.5, .020)
    spiral(w, .02, .5, .05, .13)
    wire((X + .2, Y - .15, top - 5.2), (U[0], U[1], U[2] - 3.9), 1.3, .010)
    w = wire((X + .35, Y - .2, top - 3.5), (15.5, -14., ground(15, -14) + 9.2), .5, .012)
    spiral(w, .02, .55, .045, .11)
    # 往西的一束，搭到第二根杆再走
    for h, h2, s in ((-2.35, 8.55, .15), (-2.62, 8.3, .2)):
        wire((X + .1, Y, top + h), (40, 4.5, h2), s + .5, .012)
    for h in (8.55, 8.3, 8.05):
        wire((13.42, 3.2, h), (42, 4.2, h + .1), .5, .008)
        wire((X + .1, Y, top - 5.25), (13.42, 3.2, h - .1), .22, .008)
    for h, r_ in ((5.75, .010), (5.45, .012), (5.1, .010)):
        wire((X + .1, Y, h + .25), (13.56, 3.3, h), .08, r_), wire((13.84, 3.3, h), (42, 4.2, h), .35, r_)
    P = wire((X - .1, Y - .1, top - 3.75), (2.2, 8.5, 5.4), .25, .010)
    wire((X - .1, Y - .1, z + 5.2), (-4.95, -1.95, 3.55), .30, .008)
    wire((-13.9, 11.6, 9.0), (42, 11.6, 8.8), 1.2, .009)
    catenary()
    traffic_light()
    use('电线')
    for r_, ps in WIRES.items():
        obj(f'电线{r_}', tube_mesh('电线', ps, r_, 6), 'copper' if r_ == .0075 else 'cable')
