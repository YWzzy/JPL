"""沿线：高校前道口 → 行合桥之间的 630 米。走向、高程、房屋轮廓都来自 route.py（国土地理院）。
断面照实拍（从山到海）：挡墙和坡 → 铁轨 → 混凝土矮栏 → 人行道 → 134 号 → 海侧步道 → 海堤 → 沙滩。
分四段搭：build(u0, u1)。"""
import math
import random

import bpy
import numpy as np

import crossing  # noqa
import green
import jhouse
import land
import mats  # noqa
import route as rt
import yukiai  # noqa  路面、招牌材质
from kit import *
from kit import WEB

SEC = {'c': (-241., -84.), 'd': (-398., -241.), 'e': (-555., -398.), 'f': (-715., -555.)}
f1 = lambda fn, u: float(fn(u))
yaw = lambda fn, u, e=1.5: math.atan2(f1(fn, u + e) - f1(fn, u - e), 2 * e)
walk_v = lambda u: np.minimum(np.maximum(rt.road_c(u) - rt.road_hw(u) - 3.2, rt.rail_v(u) + 2.6), rt.road_c(u) - rt.road_hw(u) - 1.3)   # 陆侧人行道里沿
beside = lambda u: rt.rail_v(u) + 2.6 > rt.road_c(u) - rt.road_hw(u) - 5.0                                                              # 铁路紧贴着路
toe_v = lambda u: np.where((u < -218) & (u > -340), np.minimum(rt.rail_v(u), rt.rail2_v(u)), rt.rail_v(u)) - 2.65                       # 铁路里侧挡墙脚
toe_h = lambda u: np.clip(rt.dem(u, toe_v(u) - 4.2) - rt.rail_z(u) - .4, 0, 4.2)


def sheet(name, us, cols, mats_, idx=None):
    """沿 u 扫出来的面；cols 是一串 (v, z) 数组，从山往海排"""
    n, m = len(us), len(cols)
    V = np.stack([np.stack([us, np.broadcast_to(v, n), np.broadcast_to(z, n)], 1) for v, z in cols], 1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4)
    return obj(name, np_mesh(name, V, F, mat_idx=None if idx is None else np.tile(idx, n - 1)), mats_)


def ground_z(u, v, pads=()):
    """陆侧地面：实测高程，铁路、小巷、宅地按平的来"""
    u, v = np.asarray(u, float), np.asarray(v, float)
    z = rt.dem(u, v)
    for x, y, w, d, t, h in pads:
        c, s = math.cos(t), math.sin(t)
        a, b = np.abs((u - x) * c + (v - y) * s) - w / 2, np.abs(-(u - x) * s + (v - y) * c) - d / 2
        z = z + (h - z) * (1 - rt.smooth(.9, 2.6, np.maximum(a, b)))
    k = (u < -404) * (1 - rt.smooth(1.9, 3.2, np.abs(v - rt.lane_v(u))))
    z = z + (rt.dem(u, rt.lane_v(u)) * .5 + rt.dem(u - 6, rt.lane_v(u - 6)) * .25 + rt.dem(u + 6, rt.lane_v(u + 6)) * .25 - z) * k
    bed = rt.rail_z(u) - .34
    z = np.where(v > toe_v(u), np.where(v < rt.rail_v(u) + 2.3, bed, z), z)
    two = (u < -222) & (u > -338)
    z = np.where(two & (v > toe_v(u)) & (v < rt.rail_v(u) + 2.3), bed, z)
    top = rt.rail_z(u) + toe_h(u)                                              # 挡墙顶往里慢慢接到实测坡面
    q = toe_v(u) - v
    z = np.where(q > 0, top + (np.maximum(z, top) - top) * rt.smooth(0, 5.5, q) + (np.minimum(z, top) - top) * rt.smooth(1.5, 7, q), z)
    e = rt.smooth(-2.5, -.3, v - walk_v(u))                                    # 靠路一侧收到人行道的高度
    return z + (rt.road_z(u) + .06 - z) * e


def pads_of(u0, u1):
    P = []
    for x, y, w, d, t, fill, kind in rt.buildings(u0 - 8, u1 + 8):
        if kind == 11 or w * d < 26 or y > f1(walk_v, x) + 1 or abs(y - f1(rt.rail_v, x)) < 3.2 + d / 2:
            continue
        q = [float(rt.dem(x + a * w / 2, y + b * d / 2)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        P.append((x, y, w, d, t, float(np.percentile(q, 60)) + .05))
    return P


def ground(u0, u1, pads):
    use('沿线地面')
    us = np.arange(u0 - 1.5, u1 + 1.6, 1.)
    c, h, z, w = rt.road_c(us), rt.road_hw(us), rt.road_z(us), rt.wall_v(us)
    sheet('路面134', us, [(c + k * h, z - .02 - .05 * k * k) for k in np.linspace(-1, 1, 9)], 'asphalt_plain')
    wl = walk_v(us)
    sheet('左侧步道沿线', us, [(wl + (c - h - .13 - wl) * k, z + .11 + .03 * (1 - k)) for k in np.linspace(0, 1, 4)], 'pavement')
    sheet('海侧步道沿线', us, [(c + h + .13 + (w - .45 - c - h - .13) * k, z + .10) for k in np.linspace(0, 1, 4)], 'seawalk')
    for s in (-1, 1):
        pts = [(u, f1(rt.road_c, u) + s * (f1(rt.road_hw, u) + .06)) for u in np.arange(u0, u1 + .1, 3.)]
        land.curb('沿线路沿', pts, .13, .16, 1.0, lambda x, y: f1(rt.road_z, x) - .02)
    # 坡地和宅地
    uu, vv = np.arange(u0 - 1.5, u1 + 1.6, 1.25), np.arange(-67.5, float(wl.max()) + 1.3, 1.25)
    X, Y = np.meshgrid(uu, vv, indexing='ij')
    Y = np.minimum(Y, walk_v(X))
    Z = ground_z(X, Y, pads)
    n, m = X.shape
    for i, u in enumerate(uu):                                                 # 把挡墙脚那条线上的格点挪到墙背后，地面从那儿直接跳上去，不然斜面会盖在墙前面
        if f1(toe_h, u) > .7:
            t = f1(toe_v, u); j = int(np.argmin(np.abs(Y[i] - t + .35)))
            if 2 < j < m - 3:
                Y[i, j], Z[i, j] = t - .33, f1(rt.rail_z, u) - .34
                Y[i, j - 1], Z[i, j - 1] = t - .62, f1(rt.rail_z, u) + f1(toe_h, u)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij')
    F = np.stack([i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1], -1).reshape(-1, 4)
    C = np.stack([X, Y, Z], -1).reshape(-1, 3)[F]
    e = C.mean(1)
    N = np.cross(C[:, 1] - C[:, 0], C[:, 3] - C[:, 0]); slope = 1 - np.abs(N[:, 2]) / (np.linalg.norm(N, axis=1) + 1e-9)
    near = np.full(len(e), 99.)
    for x, y, w_, d_, t, h_ in pads:
        a, s = math.cos(t), math.sin(t)
        near = np.minimum(near, np.maximum(np.abs((e[:, 0] - x) * a + (e[:, 1] - y) * s) - w_ / 2, np.abs(-(e[:, 0] - x) * s + (e[:, 1] - y) * a) - d_ / 2))
    lane = (e[:, 0] < -404) & (np.abs(e[:, 1] - rt.lane_v(e[:, 0])) < 2.0)
    town = (e[:, 0] < -430) & (e[:, 1] > rt.rail_v(e[:, 0]) + 2)
    idx = np.where(lane, 0, np.where((slope < .06) & ((near < 2.6) | town), 1, 2))
    ok = np.linalg.norm(N, axis=1) > 1e-5
    P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    for name, q, ms, ix in (('坡地', idx == 2, 'turf', None), ('宅地', idx < 2, ['asphalt_old', 'pavement'], idx)):   # 硬地面画进地面贴图，草坡是模型
        q = q & ok
        if q.any():
            vs, f_ = np.unique(F[q], return_inverse=True)
            obj(name, np_mesh(name, P[vs], f_.reshape(-1, 4), mat_idx=None if ix is None else ix[q]), ms)
    # 沙滩
    ts = np.r_[np.linspace(-.02, 1.0, 34), np.linspace(1.06, 2.0, 12)]
    s = rt.shore_v(us)
    sheet('沙滩沿线', us, [(w + (s - w) * t, rt.sand_z(us, w + (s - w) * t)) for t in ts], 'sand')


def rails(u0, u1):
    use('沿线铁轨')
    prof = np.array([(-.061, -.153), (.061, -.153), (.061, -.142), (.012, -.126), (.008, -.05), (.0325, -.036), (.0325, -.006), (.026, 0), (-.026, 0), (-.0325, -.006), (-.0325, -.036), (-.008, -.05), (-.012, -.126), (-.061, -.142)])
    k = len(prof)
    sl = box('枕木', (.21, 2.05, .15), (0, 0, 0), 'sleeper', .012)
    for fn, a, b in ((rt.rail_v, u0, u1), (rt.rail2_v, max(u0, -337.), min(u1, -223.))):
        if b - a < 4:
            continue
        us = np.arange(a - 1, b + 1.01, 1.)
        v, z = fn(us), rt.rail_z(us)
        t = np.gradient(v, us); nn = np.stack([-t, np.ones_like(t)], 1) / np.hypot(t, 1)[:, None]
        for s in (-1, 1):
            q = np.stack([np.stack([us + nn[:, 0] * (s * .566 + p[0]), v + nn[:, 1] * (s * .566 + p[0]), z + p[1]], 1) for p in prof], 1)
            i, j = np.meshgrid(np.arange(len(us) - 1), np.arange(k), indexing='ij')
            F = np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], -1).reshape(-1, 4)
            obj('钢轨', np_mesh('钢轨', q.reshape(-1, 3), F, smooth=False, mat_idx=np.tile([1 if 5 <= x <= 8 else 0 for x in range(k)], len(us) - 1)), ['rail_side', 'rail_top'])
        for u in np.arange(a, b, .62):
            dup(sl, (u, f1(fn, u) + R.gauss(0, .02), f1(rt.rail_z, u) - .235), (0, 0, yaw(fn, u) + R.gauss(0, .012)))
        sheet('道砟床', us, [(v + o, z - .27 - max(0, abs(o) - 1.2) * .28) for o in (-2.2, -1.5, -1.1, 0, 1.1, 1.5, 2.2)], 'ballast')
    bpy.data.objects.remove(sl)
    # 挡墙：贴着铁轨的混凝土墙，顶上压一道边，隔三米一条缝；墙头是锈了的矮栏杆
    us = np.arange(u0, u1 + .1, 1.)
    t, zb, hh = toe_v(us), rt.rail_z(us) - .5, toe_h(us)
    on = hh > .7
    a = None
    for i in range(len(us) + 1):
        if i < len(us) and on[i]:
            a = i if a is None else a
        elif a is not None:
            if i - a > 3:
                s = slice(a, i)
                K = np.linspace(0, 1, 7)
                sheet('铁路挡墙', us[s], [(t[s] - .55 * (1 - q) - .05, zb[s] + (hh[s] + .5) * (1 - q)) for q in K], 'concrete')
                sheet('铁路挡墙顶', us[s], [(t[s] - 1.05, zb[s] + hh[s] + .52), (t[s] - .55, zb[s] + hh[s] + .52), (t[s] - .53, zb[s] + hh[s] + .40)], 'concrete')
                P = [[(u, f1(toe_v, u) - .8, f1(rt.rail_z, u) + f1(toe_h, u)), (u, f1(toe_v, u) - .8, f1(rt.rail_z, u) + f1(toe_h, u) + 1.0)] for u in np.arange(us[a] + 1, us[i - 1], 2.)]
                L = [[(p[0][0], p[0][1], p[0][2] + q) for p in P] for q in (.5, .98)]
                if len(P) > 2:
                    obj('墙头栏杆', tube_mesh('墙头栏杆', [np.array(p) for p in P] + [np.array(p) for p in L], .022, 6), 'cream_rust')
            a = None
    # 混凝土矮栏：铁路和人行道之间
    for u in np.arange(u0, u1 - .5, 2.):
        m = u + 1
        side = [f1(walk_v, m) - .12] if beside(m) else [f1(rt.rail_v, m) + 2.45]
        for v in side:
            z, r = (f1(rt.road_z, m) if beside(m) else f1(rt.rail_z, m) - .1), (0, 0, yaw(walk_v if beside(m) else rt.rail_v, m))
            box('底梁', (2.0, .34, .46), (m, v, z - .10), 'balustrade', .015, r), box('压顶梁', (1.996, .27, .15), (m, v, z + .95 + R.gauss(0, .003)), 'balustrade', .02, r)
            for h in (.36, .62):
                box('横杆', (1.8, .07, .11), (m, v, z + h), 'balustrade_bar', .012, r)
            box('栏柱', (.21, .21, .86), (u + .02, v, z + .49), 'balustrade', .02, r)


def coast(u0, u1):
    use('沿线海堤')
    us = np.arange(u0 - 1, u1 + 1.1, .75)
    w, z, ft = rt.wall_v(us), rt.road_z(us), rt._ft(us)
    sheet('海堤面', us, [(w + .24 * q, z + .06 + (ft - .7 - z - .06) * q) for q in np.linspace(0, 1, 16)], 'seawall_c')
    sheet('海堤顶', us, [(w - .5, z + .08), (w + .30, z + .08), (w + .30, z - .30)], 'concrete_dark')
    for u in np.arange(u0, u1 - .1, 2.):
        box('海堤压顶', (1.985, .36, .24), (u + 1, f1(rt.wall_v, u + 1) - .30, f1(rt.road_z, u + 1) + .20), 'concrete_dark', .018, (0, 0, yaw(rt.wall_v, u + 1)))
    for u in np.arange(math.ceil(u0 / 6) * 6 + 3, u1, 6.):
        a, b = f1(rt.road_z, u), f1(rt._ft, u) - .6
        box('海堤缝', (.035, .02, a - b), (u, f1(rt.wall_v, u) + .12, (a + b) / 2), 'steel_black', 0)
    for i, u in enumerate(np.arange(math.ceil(u0 / 3) * 3 + 1, u1, 3.)):
        cyl('海堤孔', .045, .05, (u, f1(rt.wall_v, u) + .13, f1(rt._ft, u) + (1.4 if i % 2 else 3.0)), 'steel_black', (-math.pi / 2, 0, 0), n=10)
    base = join('钢索柱', [box('柱', (.20, .20, .86), (0, 0, .43), 'balustrade', .025), box('柱帽', (.17, .17, .05), (0, 0, .87), 'balustrade', .02)] + [box('索夹', (.05, .23, .035), (0, 0, h), 'galv', .006) for h in (.30, .45, .60, .75)])
    ps = [u for u in np.arange(math.ceil(u0 / 3) * 3, u1 + .1, 3.)]
    for u in ps:
        dup(base, (u, f1(rt.wall_v, u) - .67, f1(rt.road_z, u) + .10), (0, 0, yaw(rt.wall_v, u)))
    bpy.data.objects.remove(base)
    obj('钢索', tube_mesh('钢索', [sag((a, f1(rt.wall_v, a) - .77, f1(rt.road_z, a) + .10 + h), (b, f1(rt.wall_v, b) - .77, f1(rt.road_z, b) + .10 + h), .012, 6) for a, b in zip(ps, ps[1:]) for h in (.30, .45, .60, .75)], .008, 6), 'galv')
    for u in (-170., -330., -520., -640.):                                     # 下沙滩的石阶，每隔一段一处
        if u0 <= u < u1:
            a, b = f1(rt.road_z, u), float(rt.sand_z(u, f1(rt.wall_v, u) + 2))
            n = int((a - b) / .19) + 1
            for i in range(n):
                x, z_ = u - .15 - i * .28, a - i * .19
                v = f1(rt.wall_v, x) + .82
                box('台阶', (.30, 1.35, .18), (x, v, z_), 'concrete', .012), box('梯身', (.285, 1.27, z_ - b + .5), (x, v - .01, (z_ + b - .68) / 2), 'seawall_c', 0)
            T = [[(u - k, f1(rt.wall_v, u - k) + 1.44, a + h - k * .678) for k in np.linspace(0, n * .28, 6)] for h in (.55, 1.0)]
            obj('下海扶手', tube_mesh('下海扶手', [np.array(t) for t in T] + [np.array([t0, (t0[0], t0[1], t0[2] - 1.0)]) for t0 in T[1]], .021, 8), 'galv')


def poles(u0, u1):
    """电杆沿陆侧人行道，架线柱在铁轨里侧，高杆灯在海侧"""
    import street as st
    st.WIRES.clear()
    k0, k1 = math.floor(u0 / 32), math.ceil(u1 / 32)
    at = lambda k: (k * 32. + 6, f1(walk_v, k * 32. + 6) + .32, f1(rt.road_z, k * 32. + 6) + .1)
    for k in range(k0, k1 + 1):
        x, y, z = at(k)
        if u0 <= x < u1:
            st.plain_pole(x, y, z, 10.2, 'pole_old' if k % 3 else 'pole', .16, .115, ((-.35, 1.5), (-1.1, 1.1)))
            use('电杆')
            for q in (-.6, .6):
                st.insul(x + q * .2, y - .15 + q, z + 9.9, 3)
            if k % 4 == 1:
                cyl('变压器', .27, .75, (x + .45, y, z + 7.2), 'gray_paint', n=24, bevel=.03), box('变压器架', (.7, .10, .10), (x + .25, y, z + 7.15), 'galv_dark', .006)
            box('接线箱', (.24, .18, .40), (x + .22, y, z + 5.6), 'gray_paint', .015)
        a, b = at(k), at(k + 1)
        if a[0] < u1 + 1 and b[0] > u0 - 1:
            for dy, h, r_, s in ((-.6, 10.05, .010, .45), (.6, 10.05, .010, .45), (-.35, 9.1, .010, .45), (.35, 9.1, .010, .45), (.1, 7.3, .016, .5), (.1, 6.9, .020, .55), (.1, 6.45, .013, .5)):
                P = sag((a[0], a[1] + dy, a[2] + h), (b[0], b[1] + dy, b[2] + h), s)
                P = P[(P[:, 0] >= u0 - .7) & (P[:, 0] <= u1 + .7)]
                if len(P) > 1:
                    st.WIRES.setdefault(round(r_, 4), []).append(P)
    use('接触网')
    for fn, a, b in ((rt.rail_v, u0, u1), (rt.rail2_v, max(u0, -337.), min(u1, -223.))):
        if b - a < 4:
            continue
        us = np.arange(a, b + .1, 2.)
        v, z = fn(us), rt.rail_z(us)
        ph = ((us - 6.95) / 28.) % 1.
        st.WIRES.setdefault(.0075, []).append(np.stack([us, v, z + 5.05], 1)), st.WIRES.setdefault(.0065, []).append(np.stack([us, v, z + 5.98 - .33 * 4 * ph * (1 - ph)], 1))
        for i in range(1, len(us), 2):
            st.WIRES[.0065].append(np.array([(us[i], v[i], z[i] + 5.05), (us[i], v[i], z[i] + 5.98 - .33 * 4 * ph[i] * (1 - ph[i]))]))
    for k in range(math.floor(u0 / 28) - 1, math.ceil(u1 / 28) + 1):
        x = k * 28. + 6.95
        if u0 <= x < u1:
            v, z, b = f1(toe_v, x) + .35, f1(rt.rail_z, x), f1(rt.rail_v, x)
            cyl('架线柱', .165, 9.0, (x, v, z - .3), 'pole_old', n=30, r2=.115)
            box('悬臂', (.09, b - v + 1.0, .09), (x, (v + b + 1.0) / 2, z + 6.35), 'galv_dark', .006), tube('悬臂撑', [(x, v, z + 5.4), (x, v + 1.35, z + 6.3)], .032, 'galv_dark')
            tube('曲线拉线', [(x, v + .3, z + 5.8), (x, b, z + 5.10)], .008, 'cable'), st.insul(x, b, z + 5.95, 4, 1.05)
    use('高杆灯')
    for k in range(math.floor(u0 / 42), math.ceil(u1 / 42) + 1):
        x = k * 42. + 12
        if u0 <= x < u1:
            v, z, r = f1(rt.wall_v, x) - 1.05, f1(rt.road_z, x) + .1, (0, 0, yaw(rt.wall_v, x))
            cyl('高杆灯', .075, 8.2, (x, v, z), 'steel_brown', n=24, r2=.05), box('高杆灯头', (.20, .85, .07), (x, v - .5, z + 8.18), 'steel_brown', .02, r), box('高杆灯面', (.14, .46, .01), (x, v - .6, z + 8.14), 'white_bulb', 0, r)
            LAMPS.append((x, v - .6, z + 8.0))
    use('沿线电线')
    for r_, q in st.WIRES.items():
        obj(f'电线沿{r_}', tube_mesh('电线', q, r_, 6), 'cable')
    st.WIRES.clear()


LAMPS = []
WALLS = ('alc', 'cream_wall', 'clapboard', 'beige_alc', 'clapboard_white', 'clapboard_blue', 'siding_gray', 'tile_beige', 'siding_navy', 'plaster_white')
ROOFS = ('roof_dark', 'roof_dark', 'roof_brown', None, 'roof_dark', 'roof_metal', None, 'roof_green')


def houses(u0, u1, pads):
    """每个真实轮廓一栋：大小、朝向照地图，层数按占地估，外墙、屋顶、开窗每栋不同"""
    H_ = {(round(p[0], 1), round(p[1], 1)): p[5] for p in pads}
    n = 0
    for x, y, w, d, t, fill, kind in rt.buildings(u0, u1):
        z = H_.get((round(x, 1), round(y, 1)))
        if z is None or max(w, d) > 60:
            continue
        n += 1
        sd = int(abs(x) * 10) * 7 + int(abs(y) * 10)
        q = random.Random(sd)
        area = w * d * max(fill, .8)
        fl = 1 if area < 42 else 3 if (area > 175 and q.random() < .8) or kind == 2 else 2
        far = y < f1(rt.rail_v, x) - 34                                        # 坡顶那几排离路五十米以上，用省面的
        jhouse.villa(f'沿线{int(-x)}_{int(-y)}', x, y, z, w - .3, d - .3, t, fl, q.choice(WALLS), None if fl == 3 else q.choice(ROOFS), sd, far=far, front='s')
    print('  沿线房屋', n, flush=True)


def plants(u0, u1, pads):
    import plants as pl
    use('沿线草木')
    r = np.random.default_rng(int(-u0))
    def free(x, y, m):
        if y > f1(walk_v, x) - m or abs(y - f1(rt.rail_v, x)) < 2.9 + m or (x < -404 and abs(y - f1(rt.lane_v, x)) < 2.0 + m) or (-338 < x < -222 and abs(y - f1(rt.rail2_v, x)) < 2.9 + m):
            return False
        for a, b, w, d, t, h in pads:
            c, s = math.cos(t), math.sin(t)
            if abs((x - a) * c + (y - b) * s) < w / 2 + m and abs(-(x - a) * s + (y - b) * c) < d / 2 + m:
                return False
        return True
    gz = lambda x, y: float(ground_z(x, y, pads))
    L = u1 - u0
    for i in range(int(L * 5.2)):
        x, y = r.uniform(u0, u1), r.uniform(-65, 24)
        steep = abs(gz(x + 1, y) - gz(x - 1, y)) + abs(gz(x, y + 1) - gz(x, y - 1))
        wild = min(1, steep / 1.1)
        if r.random() > .16 + .84 * wild:
            continue
        a = r.uniform(.5, 1.15) * (1 + .5 * wild)
        if free(x, y, a * .8):
            pl.bush('坡上灌木', (x, y, gz(x, y) + a * .55), (a * 1.15, a, a * .85), 200, 8, .1, .04, 'leaf_shrub' if r.random() < .55 else 'leaf_dark', int(r.integers(1e6)), rough=.4, low=-.7)
    m = 0
    for i in range(900):
        x, y = r.uniform(u0, u1), r.uniform(-65, 20)
        steep = abs(gz(x + 1, y) - gz(x - 1, y)) + abs(gz(x, y + 1) - gz(x, y - 1))
        if m < L * .24 and r.random() < .15 + steep and free(x, y, 2.0):
            pl.tree((x, y, gz(x, y) - .15), r.uniform(.85, 1.45), int(r.integers(1e6))); m += 1
    for x in np.arange(u0 + 1, u1 - 1, .8):                                    # 墙头垂下来的藤和墙脚的草
        h = f1(toe_h, x)
        if h > 1.4 and r.random() < .5:
            green.vine([(x + q, f1(toe_v, x) - .56 + .12, f1(rt.rail_z, x) + h - .05) for q in (0, .3, .6)], min(h * .6, 1.5), int(r.integers(1e6)), (0, 1, .1), 30)
        if r.random() < .55:
            green.clump((x, f1(toe_v, x) + .35 + r.normal(0, .15), f1(rt.rail_z, x) - .3), r.uniform(.3, .62), int(r.integers(1e6)))
        if beside(x) and r.random() < .4:
            green.clump((x, f1(walk_v, x) - .42, f1(rt.road_z, x) - .05), r.uniform(.25, .5), int(r.integers(1e6)))


def lights(u0, u1):
    from lights import lamp
    use('灯')
    for p in LAMPS:
        lamp('沿线街灯', 'SPOT', p, 480, '#ffcf9c', .15, (0, 0, 0), spot_size=math.radians(150), spot_blend=.8)


def build(sec):
    u0, u1 = SEC[sec]
    LAMPS.clear()
    pads = pads_of(u0, u1)
    ground(u0, u1, pads), rails(u0, u1), coast(u0, u1), poles(u0, u1), houses(u0, u1, pads), plants(u0, u1, pads), lights(u0, u1)
