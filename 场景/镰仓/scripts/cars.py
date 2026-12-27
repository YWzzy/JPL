"""134 号上的车：五种日本常见车型，车身由一圈圈截面放样成曲面，没有真实车标，车牌是虚构的。
导出：KAM_WEB=1 KAM_AO=0 Blender -b --factory-startup -P cars.py -- <输出目录>            → cars.bin / cars.json
合影：KAM_WEB=1 Blender -b --factory-startup -P cars.py -- <输出目录> shot <图.jpg>
坐标：车头朝 +X，地面 z=0，原点在车身正中。零件：carN_paint 车漆（白的，颜色由实例给）、_body 其余、_head / _tail 灯、_wheel 一只轮子（轴沿 Y，外侧朝 +Y）；carN_fpaint / _fbody 是远看版。"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import kit
import mats  # noqa
from kit import G, mat, np_mesh, obj, box, cyl, lathe, text, tube_mesh, use

FLAT = {'paint': ('车漆', '#ffffff', .3, 0.), 'glass': ('车玻璃', '#0c1012', .1, 0.), 'rubber': ('黑胶', '#0f1011', .8, 0.), 'tyre': ('轮胎', '#131415', .9, 0.), 'dark': ('车底黑', '#08090a', .9, 0.), 'trim': ('黑漆', '#141618', .4, 0.),
        'alloy': ('亮铝', '#b9bdc2', .3, .8), 'seat': ('座椅布', '#3a3c40', .95, 0.), 'dash': ('仪表台', '#1d1f22', .8, 0.), 'plate': ('车牌白', '#e8eae4', .5, 0.), 'plate_y': ('车牌黄', '#e3b81c', .5, 0.), 'ink': ('车牌绿', '#0d4a33', .5, 0.),
        'lens_w': ('车灯罩', '#e9eef2', .2, 0.), 'lens_r': ('尾灯红', '#c01410', .3, 0.), 'lens_o': ('转向灯', '#e08216', .3, 0.), 'taxi': ('顶灯', '#f2f2ea', .4, 0.), 'check': ('车身腰线', '#1f4fa0', .4, 0.)}
for k_, (n_, c_, r_, m_) in FLAT.items():
    def f_(n=n_, c=c_, r=r_, m=m_):
        g = G(n)
        return g.out(g.bsdf(c, r, m))
    f_.__name__ = 'car_' + k_
    kit.MATS['car_' + k_] = f_

# L 长 W 宽 H 高 r 轮半径 xf/xr 前后轴 gc 离地 belt 腰线 nose 机盖前端高 cowl 前风挡脚 rt 车顶前沿 rb 车顶后沿 tb 后窗脚 trunk 后备箱高（没有就到底） tum 上窄多少 rc 圆角 pil 立柱（从后往前 0..1，半宽） color 默认车色
CARS = [
    dict(name='轻厢车', L=3.395, W=1.475, H=1.89, r=.265, xf=1.14, xr=-1.29, gc=.17, belt=1.03, nose=.80, cowl=1.40, rt=.93, rb=-1.60, tb=-1.665, tum=.085, rc=.13, bul=.05, pil=((.36, .035), (.665, .035)), glass0=.05, yel=True, seats=(.42, -.50), z0=.62),
    dict(name='两厢', L=3.70, W=1.665, H=1.50, r=.290, xf=1.17, xr=-1.27, gc=.15, belt=.93, nose=.70, cowl=.98, rt=.22, rb=-1.35, tb=-1.70, tum=.17, rc=.34, bul=.13, pil=((.20, .05), (.55, .03)), glass0=.04, yel=False, seats=(.02, -.85), z0=.50),
    dict(name='MPV', L=4.695, W=1.735, H=1.86, r=.325, xf=1.45, xr=-1.42, gc=.16, belt=1.04, nose=.88, cowl=1.62, rt=.86, rb=-2.02, tb=-2.22, tum=.12, rc=.30, bul=.12, pil=((.22, .035), (.60, .04)), glass0=.04, yel=False, seats=(.62, -.35, -1.25), z0=.62),
    dict(name='旅行车', L=4.63, W=1.780, H=1.485, r=.330, xf=1.42, xr=-1.32, gc=.15, belt=.91, nose=.69, cowl=1.02, rt=.20, rb=-1.75, tb=-2.12, tum=.19, rc=.38, bul=.15, pil=((.27, .045), (.60, .03)), glass0=.04, yel=False, seats=(.00, -.90), z0=.47),
    dict(name='出租', L=4.40, W=1.695, H=1.75, r=.310, xf=1.37, xr=-1.38, gc=.15, belt=.99, nose=.83, cowl=1.18, rt=.58, rb=-1.55, tb=-1.96, tum=.13, rc=.28, bul=.11, pil=((.20, .06), (.57, .035)), glass0=.04, yel=False, seats=(.30, -.62), z0=.55, taxi=True),
]
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


class Car:
    def __init__(s, c, far=False):
        s.c, s.far = c, far
        s.L, s.W = c['L'] / 2, c['W'] / 2
        s.ns = 26 if far else 48
        s.nv = 7 if far else 15

    def top(s, x):
        """下半车身的上沿：机盖往前慢慢低下去，后面是腰线，略微前低后高"""
        c = s.c
        x = np.asarray(x, float)
        t = np.clip((x - c['cowl']) / (s.L - c['cowl']), 0, 1)
        return np.where(x > c['cowl'], c['belt'] - (c['belt'] - c['nose']) * (.45 * t + .55 * t ** 2.4), c['belt'] + .035 * np.clip((c['cowl'] - x) / (c['cowl'] + s.L), 0, 1))

    def plan(s):
        """俯视轮廓：车尾正中 → 左侧 → 车头正中，(x, y≥0)。前脸、转角、侧面的列号记下来"""
        c, L, W, rc = s.c, s.L, s.W, s.c['rc']
        ry = min(rc * .85, W * .45)
        bf, bb = .06 + rc * .28, .03 + rc * .10                                # 车头、车尾中间鼓出来多少
        k = 4 if s.far else 8
        yb = np.linspace(0, W - ry, k)
        a = np.linspace(0, math.pi / 2, 4 if s.far else 9)[1:]
        end = lambda b: np.stack([L - b * (yb / W) ** 2, yb], 1)
        def corner(b):
            x0 = L - b * ((W - ry) / W) ** 2
            return np.stack([x0 - rc * (1 - np.cos(a)), W - ry + ry * np.sin(a)], 1)
        F, CF, B, CB = end(bf), corner(bf), end(bb), corner(bb)
        xs = np.linspace(-CB[-1, 0], CF[-1, 0], s.ns)[1:-1]
        taper = 1 - .028 * (np.abs(xs) / L) ** 2.2
        S = np.stack([xs, W * taper], 1)
        CB[:, 1] *= taper[0]; CF[:, 1] *= taper[-1]; B[:, 1] *= taper[0]; F[:, 1] *= taper[-1]
        P = np.vstack([B * (-1, 1), CB * (-1, 1), S, CF[::-1], F[::-1]])
        n = [len(B), len(CB), len(S), len(CF), len(F)]
        s.cut = np.cumsum([0] + n)
        return P

    def lower(s):
        """下半车身：底边 → 腰线，一层层放样；轮拱挖圆"""
        c, P = s.c, s.plan()
        q = np.linspace(0, 1, s.nv)
        x, y = P[:, 0], P[:, 1]
        t = s.top(x)
        endw = np.abs(x) / s.L
        V = np.zeros((s.nv, len(P), 3))
        for i, k in enumerate(q):
            wd = 1 - .075 * (1 - ss(0, .30, k)) - .040 * ss(.62, 1, k) + .012 * np.exp(-((k - .60) / .05) ** 2) - .010 * np.exp(-((k - .40) / .10) ** 2)
            z = c['gc'] + (t - c['gc']) * k
            push = np.where(x > 0, -.05 * (1 - ss(0, .22, k)) - .085 * ss(.50, 1.0, k) ** 1.5 + .018 * np.exp(-((k - .30) / .12) ** 2), -.04 * (1 - ss(0, .22, k)) - .035 * ss(.55, 1, k) + .016 * np.exp(-((k - .30) / .12) ** 2))
            V[i] = np.stack([x + np.sign(x) * push * ss(.72, 1, endw), y * wd, z], 1)
        s.arch, R = [], c['r'] + .052
        side = np.arange(s.cut[1], s.cut[4])
        for wx in (c['xf'], c['xr']):                                          # 轮拱：圈里的面拿掉，边上的点吸到圆上；外面一圈微微鼓起来
            d = np.hypot(V[..., 0] - wx, V[..., 2] - c['r'])
            V[..., 1] += np.where(V[..., 1] > s.W * .5, .016 * np.exp(-((d - R - .02) / .075) ** 2), 0)
            s.arch.append((wx, R))
        F, gone = [], []
        nc = len(P)
        for i in range(s.nv - 1):
            for j in range(nc - 1):
                m = V[[i, i, i + 1, i + 1], [j, j + 1, j, j + 1]].mean(0)
                inn = any(math.hypot(m[0] - wx, m[2] - c['r']) < r for wx, r in s.arch) and s.cut[1] - 1 <= j < s.cut[4]
                (gone if inn else F).append((i, j))
        G_ = np.zeros((s.nv, nc), int); H_ = np.zeros((s.nv, nc), int)
        for i, j in gone:
            G_[i:i + 2, j:j + 2] += 1
        for i, j in F:
            H_[i:i + 2, j:j + 2] += 1
        for i, j in zip(*np.where((G_ > 0) & (H_ > 0))):
            p = V[i, j]
            wx, r = min(s.arch, key=lambda a: abs(a[0] - p[0]))
            dx, dz = p[0] - wx, p[2] - c['r']
            l = math.hypot(dx, dz)
            if i == 0:                                                         # 底边上的点只左右挪
                V[i, j, 0] = wx + math.copysign(math.sqrt(max(r * r - dz * dz, 0)), dx)
            elif l > 1e-3:
                V[i, j, 0], V[i, j, 2] = wx + dx / l * r, c['r'] + dz / l * r
        s.V, s.F = V, F
        return V, F

    def quads(s, name, V, F, m, off=0., flip=False):
        """一批格子 (i,j) 两侧镜像成面"""
        nv, nc, _ = V.shape
        A = V.copy()
        if off:
            du, dv = np.gradient(V, axis=1), np.gradient(V, axis=0)
            n = np.cross(dv, du); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
            n *= np.where((n * (V - (0, 0, .7))).sum(2, keepdims=True) < 0, -1, 1)
            A = V + n * off
        L_ = A.reshape(-1, 3); R_ = L_ * (1, -1, 1)
        f = np.array([(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i, j in F])
        k = len(L_)
        a, b, d = L_[f[0][0]], L_[f[0][1]], L_[f[0][3]]
        mid = L_[f].mean(1); nn = np.cross(L_[f[:, 1]] - L_[f[:, 0]], L_[f[:, 3]] - L_[f[:, 0]])
        out = (nn * (mid - (0, 0, .7))).sum(1) > 0
        f1 = np.where(out[:, None], f, f[:, ::-1])
        if flip:
            f1 = f1[:, ::-1]
        VV = np.vstack([L_, R_]); FF = np.vstack([f1, f1[:, ::-1] + k])
        used, inv = np.unique(FF, return_inverse=True)
        W_ = VV[used]; FF = inv.reshape(-1, 4)
        kk = np.round(W_ * 5000).astype(np.int64); _, fi, iv = np.unique(kk, axis=0, return_index=True, return_inverse=True)   # 中线两侧并起来，法线才连续
        return obj(name, np_mesh(name, W_[fi], iv.reshape(-1)[FF]), m)

    def deck(s, x0, x1, m='car_paint'):
        """机盖 / 尾部平台：上沿左右两边之间铺平，中间略拱，两条筋"""
        T = s.V[-1]
        k = 7 if s.far else 15
        cols = [j for j in range(s.cut[0], s.cut[5]) if x0 - 1e-6 <= T[j, 0] <= x1 + 1e-6 and (s.cut[1] <= j < s.cut[4])]
        front = x1 > 0
        ends = [j for j in range(s.cut[4], s.cut[5])] if front else [j for j in range(0, s.cut[1])]
        rows = [T[j] for j in cols]
        yy = np.linspace(-1, 1, k)
        A = []
        edge = T[ends][np.argsort(T[ends][:, 1])]
        for p in rows:
            cr = .030 * (1 - yy ** 2) * min(1, 6 * abs((s.L if front else -s.L) - p[0])) + .010 * np.exp(-((np.abs(yy) - .62) / .10) ** 2) * front * min(1, 2.5 * abs(s.L - p[0]))
            A.append(np.stack([np.full(k, p[0]), yy * p[1], p[2] + cr], 1))
        w = edge[-1, 1]
        last = np.stack([np.interp(np.abs(yy) * w, edge[:, 1], edge[:, 0]), yy * w, np.interp(np.abs(yy) * w, edge[:, 1], edge[:, 2])], 1)
        A = np.array(A + [last]) if front else np.array([last] + A)
        n = len(A)
        F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n - 1) for j in range(k - 1)]
        obj('甲板', np_mesh('甲板', A.reshape(-1, 3), F), m)

    def house(s):
        """上半车身：腰线到车顶一圈圈收上去，玻璃和立柱按列分开"""
        c, far = s.c, s.far
        nl = 5 if far else 11
        q = np.r_[0, np.linspace(c['glass0'], .87, nl - 3), .95, 1.0] if not far else np.array([0, c['glass0'], .87, .95, 1.])
        nf, na, nsd = (3, 2, 9) if far else (7, 4, 27)
        zb, zt = c['belt'], c['H']
        pil = c['pil']
        base = np.linspace(0, 1, nsd)
        if not far:                                                            # 让列线正好落在立柱边上
            for p, w in pil:
                for e in (p - w, p + w):
                    base[np.argmin(np.abs(base - e))] = e
            base.sort()
        rows = []
        for t in q:
            e = min(t / .95, 1.)
            xf = c['cowl'] + .02 + (c['rt'] - c['cowl'] - .02) * e ** .93
            xb = c['tb'] + (c['rb'] - c['tb']) * e ** 1.15
            w = (s.W * .945) * (1 - c['tum'] * e ** 1.5)
            z = zb + (zt - .055 - zb) * e
            if t > .95:
                xf, xb, w, z = xf - .10, xb + .07, w - .085, zt - .022
            rx, ry = .16 if c['rc'] < .2 else .24, .17
            bu = c['bul'] * (1 - .35 * e)
            yf = np.linspace(0, w - ry, nf)
            a = np.linspace(0, math.pi / 2, na + 1)[1:]
            Fp = np.stack([xf + bu - bu * (yf / w) ** 2, yf], 1); x0 = Fp[-1, 0]
            Cp = np.stack([x0 - rx * (1 - np.cos(a)), w - ry + ry * np.sin(a)], 1)
            Bp = np.stack([-(xb - .02 + .03 * (yf / w) ** 2), yf], 1); x1 = Bp[-1, 0]
            Dp = np.stack([x1 - .10 * (1 - np.cos(a)), w - ry * .8 + ry * .8 * np.sin(a)], 1); Bp[:, 1] *= (w - ry * .8) / (w - ry)
            xs = -Dp[-1, 0] + (Cp[-1, 0] + Dp[-1, 0]) * base[1:-1]
            Sp = np.stack([xs, np.full(len(xs), w) - .03 * (np.abs(xs - (xf + xb) / 2) / (xf - xb) * 2) ** 3], 1)
            P = np.vstack([Bp * (-1, 1), Dp * (-1, 1), Sp, Cp[::-1], Fp[::-1]])
            belt = s.top(P[:, 0]) if t == 0 else None
            rows.append(np.stack([P[:, 0], P[:, 1], belt - .015 if t == 0 else z + (1 - e) * .02 * np.clip(-P[:, 0], 0, 2)], 1))
        V = np.array(rows)
        nc = V.shape[1]
        k = np.cumsum([0, nf, na, nsd - 2, na, nf])
        paint, glass, rub = [], [], []
        for i in range(len(q) - 1):
            for j in range(nc - 1):
                inl = c['glass0'] <= q[i] + 1e-6 and q[i + 1] <= .871
                rear, side, front = j < k[1] - 1 - (0 if far else 1), k[2] - 1 <= j < k[3], j >= k[4] + (0 if far else 0)
                if side:
                    p = (base[min(j - k[2] + 1, nsd - 2)] + base[min(j - k[2] + 2, nsd - 1)]) / 2
                    g = inl and .035 < p < .965 and not any(abs(p - a) < w for a, w in pil)
                    (glass if g else rub if inl and any(abs(p - a) < w for a, w in pil[1:]) else paint).append((i, j))
                elif front and q[i + 1] <= .871 or (rear and inl):
                    (glass if q[i] >= c['glass0'] - 1e-6 else rub).append((i, j))
                else:
                    paint.append((i, j))
        s.quads('上身', V, paint, 'car_paint'), s.quads('车窗', V, glass, 'car_glass')
        if rub:
            s.quads('黑柱', V, rub, 'car_trim')
        # 车顶
        T = V[-1]; kk = 5 if far else 13
        yy = np.linspace(-1, 1, kk)
        cols = list(range(k[1], k[4]))
        A = [np.stack([np.interp(np.abs(yy) * T[k[1] - 1, 1], T[:k[1], 1], T[:k[1], 0]), yy * T[k[1] - 1, 1], np.full(kk, T[0, 2])], 1)]
        x0, x1 = T[:, 0].min(), T[:, 0].max()
        for j in cols:
            u = (T[j, 0] - x0) / (x1 - x0)
            A.append(np.stack([np.full(kk, T[j, 0]), yy * T[j, 1], T[j, 2] + .024 * (1 - yy ** 4) * min(1, 8 * u * (1 - u))], 1))
        e = T[k[4]:][np.argsort(T[k[4]:, 1])]
        A.append(np.stack([np.interp(np.abs(yy) * e[-1, 1], e[:, 1], e[:, 0]), yy * e[-1, 1], np.full(kk, T[-1, 2])], 1))
        A = np.array(A)
        F = [(i * kk + j, (i + 1) * kk + j, (i + 1) * kk + j + 1, i * kk + j + 1) for i in range(len(A) - 1) for j in range(kk - 1)]
        obj('车顶', np_mesh('车顶', A.reshape(-1, 3), F), 'car_paint')
        s.U, s.uk, s.uq, s.ubase = V, k, q, base

    def patch(s, name, qa, qb, ja, jb, m, off=.006):
        """贴在下半车身上的一块（灯、格栅、保险杠下沿）"""
        q = np.linspace(0, 1, s.nv)
        F = [(i, j) for i, j in s.F if qa - 1e-6 <= q[i] and q[i + 1] <= qb + 1e-6 and ja <= j < jb]
        return s.quads(name, s.V, F, m, off) if F else None

    def seam(s, x, qa=.10, qb=1., w=.007):
        """竖着的门缝：沿车身表面走一条黑线"""
        a, b = s.cut[2], s.cut[3]
        xs = s.V[0, a:b, 0]
        t = np.interp(x, xs, np.arange(a, b)); j = int(t); f = t - j
        q = np.linspace(0, 1, s.nv)
        P = [s.V[i, j] * (1 - f) + s.V[i, min(j + 1, b - 1)] * f for i in range(s.nv) if qa <= q[i] <= qb]
        P = [p for p in P if all(math.hypot(p[0] - wx, p[2] - s.c['r']) > r + .02 for wx, r in s.arch)]
        if len(P) < 2:
            return
        for sg in (1, -1):
            V = [(p[0] + d, sg * (p[1] + .0025), p[2]) for p in P for d in (-w / 2, w / 2)]
            F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) if sg < 0 else (2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(P) - 1)]
            obj('门缝', np_mesh('门缝', V, F), 'car_dark')

    def build(s):
        c, far, L, W = s.c, s.far, s.L, s.W
        V, F = s.lower()
        s.quads('下身', V, F, 'car_paint')
        s.deck(c['cowl'] - (.12 if far else .08), L)
        s.deck(-L, c['tb'] + .14)
        s.house()
        cut = s.cut
        nc = V.shape[1]
        head = s.patch('车头灯', .60, .86, cut[3] + (1 if far else 2), cut[4] + (1 if far else 3), 'car_lens_w', .008)
        tail = s.patch('车尾灯', .55, .93 if c['H'] < 1.6 else 1., cut[1] - (1 if far else 2), cut[2], 'car_lens_r', .008)
        head.name, tail.name = '车头灯', '车尾灯'
        s.patch('进气口', .10, .36, cut[4] + 1, nc, 'car_trim', .004), s.patch('格栅', .50, .72, cut[4] + (1 if far else 3), nc, 'car_trim', .005), s.patch('后保黑', 0., .15, 0, cut[2], 'car_trim', .004), s.patch('裙边', 0, .08, cut[2], cut[3], 'car_trim', .003)
        if c.get('taxi'):
            s.patch('车身腰线', .62, .72, cut[1], cut[4], 'car_check', .003)
        # 底盘和轮拱内衬
        obj('底', np_mesh('底', [(-L + .12, -W * .88, c['gc'] + .01), (L - .12, -W * .88, c['gc'] + .01), (L - .12, W * .88, c['gc'] + .01), (-L + .12, W * .88, c['gc'] + .01)], [(3, 2, 1, 0)]), 'car_dark')
        for wx, r in s.arch:
            for sg in (1, -1):
                a = np.linspace(-.28, math.pi + .28, 8 if far else 18)
                P = [[(wx + r * 1.005 * math.cos(t), sg * y, c['r'] + r * 1.005 * math.sin(t)) for t in a] for y in (W * .985, W * .55)]
                n = len(a)
                q = [(i, i + 1, n + i + 1, n + i) if sg > 0 else (i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
                obj('轮拱衬', np_mesh('轮拱衬', P[0] + P[1], q), 'car_dark')
                obj('轮拱底', np_mesh('轮拱底', [(wx, sg * W * .55, c['r'])] + P[1], [(0, i + 1, i + 2, i + 2) if sg < 0 else (0, i + 2, i + 1, i + 1) for i in range(n - 1)]), 'car_dark') if False else None
                box('轮拱里', (r * 2, .02, r * 1.6), (wx, sg * W * .54, c['r'] + r * .1), 'car_dark', 0)
        # 车内：地板压黑、座椅、仪表台、方向盘（右舵）
        zf = c['belt'] - .10
        obj('车内底', np_mesh('车内底', [(c['tb'] + .1, -W * .86, zf), (c['cowl'] - .05, -W * .86, zf), (c['cowl'] - .05, W * .86, zf), (c['tb'] + .1, W * .86, zf)], [(0, 1, 2, 3)]), 'car_dark')
        hs = min(c['H'] - .22, c['belt'] + .34)
        for i, x in enumerate(c['seats']):
            for y in ((-.36, .36) if i == 0 or c['H'] > 1.8 else (-.40, 0, .40)):
                y *= W / .84
                if far:
                    box('椅', (.14, .40, hs - zf), (x - .1, y, (hs + zf) / 2), 'car_seat', 0)
                else:
                    box('椅背', (.13, .43, hs - .10 - zf), (x - .10, y, (hs - .10 + zf) / 2), 'car_seat', .045, (0, -.16, 0), 2), box('头枕', (.09, .24, .15), (x - .19, y, hs - .02), 'car_seat', .035, (0, -.12, 0), 2)
        box('仪表台', (.42, W * 1.66, .10), (c['cowl'] - .16, 0, c['belt'] - .02), 'car_dash', .03)
        plate = 'car_plate_y' if c['yel'] else 'car_plate'
        zp = c['gc'] + (c['nose'] - c['gc']) * .43
        xfr, xbk = V[int(.43 * (s.nv - 1)), -1, 0], V[int(.55 * (s.nv - 1)), 0, 0]
        zq = c['gc'] + (c['belt'] - c['gc']) * .56
        box('前牌', (.012, .33, .165), (xfr + .016, 0, zp), plate, 0), box('后牌', (.012, .33, .165), (xbk - .016, 0, zq), plate, 0)
        for sg in (1, -1):                                                     # 后视镜
            m = box('后视镜', (.13, .19, .135), (c['cowl'] - (.30 if c['H'] < 1.7 else .16), sg * (W * .95 + .115), c['belt'] + .115), 'car_paint', .04, (0, 0, sg * .10), 2 if not far else 1)
            if not far:
                box('镜面', (.006, .155, .10), (c['cowl'] - (.30 if c['H'] < 1.7 else .16) - .068, sg * (W * .95 + .117), c['belt'] + .115), 'car_alloy', 0, (0, 0, sg * .10)), box('镜座', (.07, .12, .035), (c['cowl'] - (.28 if c['H'] < 1.7 else .14), sg * (W * .95 + .01), c['belt'] + .045), 'car_trim', .012)
        if far:
            for x in (c['xf'], c['xr']):
                for sg in (1, -1):
                    cyl('远轮', c['r'], .19, (x, sg * (W - .02) - (0 if sg < 0 else .19) * 1, c['r']), 'car_tyre', (-math.pi / 2, 0, 0), n=12) if False else lathe('远轮', [(0, .0), (c['r'] * .62, .0), (c['r'] * .64, -.01), (c['r'], .0), (c['r'], -.17)], 'car_tyre', (x, sg * (W - .025), c['r']), (-sg * math.pi / 2, 0, 0), 14, smooth=False)
                    lathe('远毂', [(0, .004), (c['r'] * .60, .004)], 'car_alloy', (x, sg * (W - .025), c['r']), (-sg * math.pi / 2, 0, 0), 12, smooth=False)
            return head, tail
        steer = lathe('方向盘', [(.165 + .013 * math.cos(t), .013 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)], 'car_dash', (c['cowl'] - .52, -.36 * W / .84, c['belt'] + .06), (0, -math.radians(62), 0), 22)
        # 门缝、机盖缝、把手、油箱盖
        wb = c['xf'] - c['xr']
        bx = lambda p: s.U[0, s.uk[2], 0] + (s.U[0, s.uk[3] - 1, 0] - s.U[0, s.uk[2], 0]) * p
        dB, dA, dC = bx(c['pil'][1][0]), min(c['xf'] - c['r'] - .15, bx(.96)), max(bx(c['pil'][0][0]), c['xr'] + (c['r'] + .02 if c['H'] < 1.7 else .10))
        for x in (dA, dB, dC):
            s.seam(x)
        for x0 in (dB + .10, dC + .10):
            for sg in (1, -1):
                y = np.interp(x0, V[int(.74 * (s.nv - 1)), cut[2]:cut[3], 0], V[int(.74 * (s.nv - 1)), cut[2]:cut[3], 1])
                box('门把手', (.17, .028, .032), (x0, sg * (y + .012), c['gc'] + (c['belt'] - c['gc']) * .80), 'car_paint', .012, (0, 0, 0), 2)
        for a, b in ((.62, 1.0), ):                                            # 尾门缝
            for sg in (1, -1):
                j = cut[1]
                P = [V[i, j] for i in range(s.nv) if .30 <= i / (s.nv - 1) <= 1]
                obj('尾门缝', tube_mesh('尾门缝', [np.array([(p[0] - .001, sg * p[1], p[2]) for p in P])], .0035, 4), 'car_dark')
        T = V[-1]                                                              # 机盖和前脸的缝
        e = np.array([(p[0] - .055, p[1], p[2] + .010) for p in T[cut[3] + 3:]]); obj('机盖缝', tube_mesh('机盖缝', [np.vstack([e, e[::-1][1:] * (1, -1, 1)])], .0035, 4), 'car_dark')
        for i in range(4 if c['H'] < 1.6 else 5):                              # 格栅横条
            z = c['gc'] + (c['nose'] - c['gc']) * (.53 + i * .042)
            t = (z - c['gc']) / (c['nose'] - c['gc']); xg = np.interp(t, np.linspace(0, 1, s.nv), V[:, -1, 0])
            P = np.array([(xg + .012 - (.06 + c['rc'] * .28) * (y / W) ** 2, y, z) for y in np.linspace(-W * .50, W * .50, 11)])
            obj('格栅条', tube_mesh('格栅条', [P], .006, 5), 'car_alloy' if i in (0, 3) else 'car_trim')
        for sg in (1, -1):                                                     # 雾灯、反光片
            box('雾灯', (.03, .11, .06), (V[3, cut[4], 0] - .005, sg * (W * .70), c['gc'] + .15), 'car_lens_w', .012), box('反光片', (.012, .13, .035), (V[3, cut[1], 0] - .006, sg * W * .66, c['gc'] + .17), 'car_lens_o', .004)
        # 雨刮、后雨刮、天线、高位刹车灯
        U = s.U; wi = lambda y, t: np.array([np.interp(t, s.uq, [np.interp(abs(y), U[i][s.uk[4]:][::-1][:, 1], U[i][s.uk[4]:][::-1][:, 0]) for i in range(len(s.uq))]) + .012, y, np.interp(t, s.uq, U[:, -1, 2]) + .008])
        for y0, y1 in ((-.52, .06), (.02, .56)):
            y0, y1 = y0 * W / .84, y1 * W / .84
            obj('雨刮', tube_mesh('雨刮', [np.array([wi(y0 + (y1 - y0) * t, .06 + .06 * t) for t in np.linspace(0, 1, 6)])], .007, 5), 'car_rubber'), obj('雨刮臂', tube_mesh('雨刮臂', [np.array([wi(y0 - .06, .005), wi((y0 + y1) / 2, .10) + (.012, 0, .01)])], .008, 5), 'car_rubber')
        x = U[0, 0, 0]
        obj('后雨刮', tube_mesh('后雨刮', [np.array([(np.interp(t, s.uq, U[:, 0, 0]) - .015, y, np.interp(t, s.uq, U[:, 0, 2])) for y, t in ((0, .02), (.12, .11), (.34, .13))])], .008, 5), 'car_rubber')
        box('鲨鳍', (.14, .035, .05), (c['rb'] + .22, 0, c['H'] + .012), 'car_paint', .012, (0, .10, 0), 2)
        # 车牌字
        for px, r_, z in ((xfr + .026, math.pi / 2, zp), (xbk - .026, -math.pi / 2, zq)):
            n = ('・4 83', '72-16', '30-54', '61-07', '58-20')[CARS.index(c)]
            text('牌号', n, .085, (px, 0, z - .018), 'car_ink' if not c['yel'] else 'car_dash', (math.pi / 2, 0, r_), 0), text('牌地', '湘南 5' + '03571'[CARS.index(c)] + '8 さ', .034, (px, 0, z + .052), 'car_ink' if not c['yel'] else 'car_dash', (math.pi / 2, 0, r_), 0)
        if c.get('taxi'):
            box('顶灯', (.13, .34, .12), (.20, 0, c['H'] + .06), 'car_taxi', .03, (0, 0, 0), 2)
            for r_, px in ((math.pi / 2, .27), (-math.pi / 2, .13)):
                text('顶灯字', 'しおかぜ', .058, (px, 0, c['H'] + .055), 'car_check', (math.pi / 2, 0, r_), 0)
        return head, tail

    def wheel(s):
        """一只轮子：胎面、胎侧、轮辋和辐条，外侧朝 +Y"""
        r = s.c['r']; w = .185; ri = r * .66
        rot = (-math.pi / 2, 0, 0)
        o = [lathe('胎', [(ri, -.01), (ri * 1.03, .004), (r * .86, .012), (r * .95, .004), (r * .992, -.018), (r, -.04), (r, -w + .04), (r * .99, -w + .015), (r * .93, -w), (ri, -w + .01)], 'car_tyre', (0, 0, 0), rot, 30)]
        o.append(lathe('辋', [(ri * 1.02, .002), (ri * .97, .006), (ri * .93, -.006), (ri * .91, -.075), (0, -.085)], 'car_alloy' if s.c['H'] < 1.88 else 'car_trim', (0, 0, 0), rot, 30))
        o.append(lathe('毂心', [(r * .15, -.05), (r * .15, -.012), (r * .12, -.004), (0, -.003)], 'car_alloy', (0, 0, 0), rot, 16))
        n = {.265: 8, .29: 7, .325: 10, .33: 5, .31: 9}[r]
        for i in range(n):
            a = i * 2 * math.pi / n
            for d in ((-.13, .13) if n < 8 else (0,)):
                p, q = r * .13, ri * .95
                A = np.array([(p * math.cos(a), p * math.sin(a)), (q * math.cos(a + d), q * math.sin(a + d))]); t = np.array([-math.sin(a), math.cos(a)])
                V = [(*(A[0] + t * e)[[0]], y, (A[0] + t * e)[1]) for e in (-.020, .020) for y in (-.012, -.05)] + [(*(A[1] + t * e)[[0]], y, (A[1] + t * e)[1]) for e in (-.013, .013) for y in (-.004, -.05)]
                o.append(obj('辐', np_mesh('辐', V, [(0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)], smooth=False), 'car_alloy'))
        return o


def make(i, far, at):
    c = CARS[i]
    use(f'车{i}{far}')
    had = set(bpy.context.scene.objects)
    s = Car(c, far)
    head, tail = s.build()
    new = [o for o in bpy.context.scene.objects if o not in had]
    P = [o for o in new if o not in (head, tail) and o.data.materials[0].name.startswith('车漆')]
    B = [o for o in new if o not in (head, tail) and o not in P]
    out = {f'car{i}_{"f" if far else ""}paint': kit.join('车漆件', P), f'car{i}_{"f" if far else ""}body': kit.join('车身件', B)}
    if far:
        bpy.data.objects.remove(head), bpy.data.objects.remove(tail)
    else:
        out[f'car{i}_head'], out[f'car{i}_tail'] = head, tail
        had = set(bpy.context.scene.objects)
        s.wheel()
        out[f'car{i}_wheel'] = kit.join('轮', [o for o in bpy.context.scene.objects if o not in had])
    for o in out.values():
        o.location = (*at, 0)
    if not far:
        out[f'car{i}_wheel'].location = (at[0], at[1] + 3.2, c['r'])
    return out


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    kit.reset()
    if len(a) > 1 and a[1] == 'shot':
        import shot
        for i in range(5):
            p = make(i, False, (0, 0))
            c = CARS[i]
            w = p[f'car{i}_wheel']
            ang, loc = math.radians(148 if i % 2 else -34), ((i - 2) * 2.9 + (.4 if i % 2 else 0), (i % 2) * 5.2)
            q = lambda x, y: (loc[0] + x * math.cos(ang) - y * math.sin(ang), loc[1] + x * math.sin(ang) + y * math.cos(ang))
            for n, o in p.items():
                if o is not w:
                    o.location, o.rotation_euler = (*loc, 0), (0, 0, ang)
            for x in (c['xf'], c['xr']):
                for sg in (1, -1):
                    k = kit.dup(w, (*q(x, sg * (c['W'] / 2 - .028)), c['r']), (0, 0, ang + (0 if sg > 0 else math.pi)))
            w.location = (0, 0, -50)
            m = p[f'car{i}_paint'].data.materials[0].copy(); p[f'car{i}_paint'].data.materials[0] = m
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs[0].default_value = (*[(.72, .74, .72), (.45, .05, .05), (.025, .028, .035), (.22, .26, .31), (.78, .78, .74)][i], 1); b.inputs[22].default_value = 1.
            print(c['name'], {n: sum(len(f.vertices) - 2 for f in o.data.polygons) for n, o in p.items()}, flush=True)
        for m in bpy.data.materials:
            if m.name.startswith('车玻璃'):
                b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs[4].default_value = .55; b.inputs[2].default_value = .02
        use('场'); obj('地', np_mesh('地', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)]), 'car_seat')
        s = shot.setup(1100, 48, 2.0)
        w = bpy.data.worlds.new('天'); w.use_nodes = True; s.world = w
        t = w.node_tree; bg = next(n for n in t.nodes if n.type == 'BACKGROUND'); g = t.nodes.new('ShaderNodeTexGradient'); mp = t.nodes.new('ShaderNodeSeparateXYZ'); tc = t.nodes.new('ShaderNodeTexCoord'); r = t.nodes.new('ShaderNodeValToRGB')
        t.links.new(tc.outputs[0], mp.inputs[0]); t.links.new(mp.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], bg.inputs[0]); r.color_ramp.elements[0].color, r.color_ramp.elements[1].color, r.color_ramp.elements[1].position = (.85, .9, .95, 1), (.18, .34, .7, 1), .7
        l = bpy.data.objects.new('日', bpy.data.lights.new('日', 'SUN')); l.data.energy, l.data.angle = 3.2, .01; l.rotation_euler = (.75, .3, .6); s.collection.objects.link(l)
        cd = bpy.data.cameras.new('机'); co = bpy.data.objects.new('机', cd); s.collection.objects.link(co); s.camera = co; cd.lens = 37
        from mathutils import Vector
        co.location = (.6, -14.5, 3.6); co.rotation_euler = (Vector((.3, 1.5, .55)) - co.location).to_track_quat('-Z', 'Y').to_euler()
        s.render.resolution_x, s.render.resolution_y = 1100, 520
        f = s.render.image_settings
        if hasattr(f, 'media_type'): f.media_type = 'IMAGE'
        f.file_format = 'JPEG'; s.render.filepath = a[2]
        bpy.ops.render.render(write_still=True)
    else:
        import web_export as we
        we.OUT, we.WHO, we.SITE = a[0], 'cars', dict(mid=(0., 0.), coarse=1., fine=(0, 0, 1, 1), wide=(0, 0, 1, 1))
        old = we.klass
        we.klass = lambda n: {'车玻璃': 5, '车灯罩': 7, '亮铝': 1, '黑漆': 1}.get(n.split('.')[0], old(n))
        import shot
        shot.setup(256, 8)
        use('场'); obj('地', np_mesh('地', [(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)]), 'car_seat')
        parts = {}
        for i in range(5):
            parts.update(make(i, False, (i * 9 - 18, -8))), parts.update(make(i, True, (i * 9 - 18, 8)))
        bpy.context.view_layer.update()
        we.bake_all(list(parts.values()), 24)
        we.META.clear()
        for n, o in parts.items():
            we.pack(o, n)
        we.META['cars'] = [dict(L=c['L'], W=c['W'], H=c['H'], r=c['r'], xf=c['xf'], xr=c['xr'], wy=c['W'] / 2 - .028, head=[c['L'] / 2 - .1, c['W'] / 2 - .22, c['gc'] + (c['nose'] - c['gc']) * .72], taxi=bool(c.get('taxi')), driver=[c['seats'][0] - .02, -.36 * c['W'] / 1.68, c['belt'] - .02]) for c in CARS]
        we.flush_bin('cars.bin')
        json.dump(we.META, open(os.path.join(a[0], 'cars.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
