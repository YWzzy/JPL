"""左侧：间知石花坛、毛石护坡、车库、赭砖矮墙、阳台、民居；右侧：石墙花坛、饮水台、绿篱矮墙。"""
import math

import bmesh
import bpy
import numpy as np

import mats  # noqa
from kit import *
from kit import R, RN

# 左前花坛石墙的走线（墙脚）
WALL = [(-22, -20.4), (-17, -19.4), (-12.5, -18.3), (-9.6, -17.3), (-8.3, -16.3), (-8.0, -15.2), (-8.5, -14.1), (-9.8, -13.3), (-11.4, -12.85), (-12.7, -12.6)]
RWALL = [(4.95, -3.75), (6.0, -4.05), (7.2, -4.15), (8.4, -3.95), (9.2, -3.4), (9.35, -2.7)]


def path(pts, k=14):
    P = spline(np.array(pts, float), k)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return P, d


def wall_top(x, y):
    """花坛墙顶高度：跟着坡道，略缓"""
    return ground(x, y) + 1.62 + .02 * (x + 4)


def clip(poly, lo, hi):
    """多边形裁到 lo<=v<=hi"""
    for s, c in ((1, lo), (-1, -hi)):
        out = []
        for i, a in enumerate(poly):
            b = poly[(i + 1) % len(poly)]
            fa, fb = s * a[1] - c, s * b[1] - c
            if fa >= 0:
                out.append(a)
            if fa * fb < 0:
                t = fa / (fa - fb)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def stone_wall(name, pts, height, base=ground, size=.43, lean=.16, side=-1, coping=True, diamond=True):
    """间知石墙：45 度菱形块逐块鼓起，后面垫一层勾缝"""
    P, d = path(pts)
    at = lambda s: np.array([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])

    def pos(s, h, out):
        a, b = at(max(0, s - .06)), at(min(d[-1], s + .06))
        t = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        n = np.array([-t[1], t[0]]) * side
        c = at(s) - n * lean * h + n * out
        return (c[0], c[1], base(*at(s)) - .06 + h)
    V, F, M_ = [], [], []
    S = np.arange(0, d[-1] + .2, .2)                                        # 勾缝底面
    for s in S:
        s = min(s, d[-1])
        h = height(s) if callable(height) else height
        for q in np.linspace(0, h, 7):
            V.append(pos(s, q, .0))
    for i in range(len(S) - 1):
        for j in range(6):
            f = [i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1]
            F.append(f if side < 0 else f[::-1])
    o1 = obj(name + '缝', np_mesh(name + '缝', V, F), 'mortar')
    bm = bmesh.new()
    e = size * .7071
    rows = int(6 / e) + 2
    for r in range(-1, rows):
        for c in range(-1, int(d[-1] / (2 * e)) + 2):
            if diamond:
                cx, cy = (c * 2 + r % 2) * e, r * e
                q = [(cx, cy - e), (cx + e, cy), (cx, cy + e), (cx - e, cy)]
            else:
                w = size * 1.3
                cx, cy = (c + (r % 2) * .5) * w, (r + .5) * size * .62
                q = [(cx - w / 2, cy - size * .31), (cx + w / 2, cy - size * .31), (cx + w / 2, cy + size * .31), (cx - w / 2, cy + size * .31)]
            if cx < -e or cx > d[-1] + e:
                continue
            j = R.uniform(.004, .013)
            g = np.array([np.mean([p[0] for p in q]), np.mean([p[1] for p in q])])
            q = [tuple(g + (np.array(p) - g) * (1 - j / size * 2.2) + np.array([R.gauss(0, .009), R.gauss(0, .009)])) for p in q]
            h = height(min(max(cx, 0), d[-1])) if callable(height) else height
            q = clip(q, 0., h - .015)
            q = [(min(max(p[0], 0), d[-1]), p[1]) for p in q]
            if len(q) < 3:
                continue
            g = np.mean(q, 0)
            if np.ptp([p[0] for p in q]) < .06 or np.ptp([p[1] for p in q]) < .05:
                continue
            out = R.uniform(.045, .085)
            rings = []
            for k, o in ((1, -.01), (.988, out * .72), (.945, out * .96), (.5, out * 1.04)):
                ring = []
                for i, p in enumerate(q):                                   # 每边加两点，边缘不死直
                    b = q[(i + 1) % len(q)]
                    for t in (0, .33, .67):
                        m = np.array(p) * (1 - t) + np.array(b) * t
                        m = g + (m - g) * k
                        ring.append(bm.verts.new(pos(m[0], m[1], o + (R.gauss(0, .007) if k < 1 else 0))))
                rings.append(ring)
            n = len(rings[0])
            for a, b in zip(rings, rings[1:]):
                for i in range(n):
                    bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
            cc = bm.verts.new(pos(g[0], g[1], out * 1.05))
            for i in range(n):
                bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], cc))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = from_bm(name, bm)
    o = obj(name, me, 'stone', smooth=True)
    me.set_sharp_from_angle(angle=math.radians(50))
    return o


def planter():
    use('左花坛')
    P, d = path(WALL)
    H = lambda s: float(np.interp(s, [0, d[-1] * .55, d[-1] * .80, d[-1]], [1.35, 1.25, 1.25, 1.35]))
    stone_wall('左石墙', WALL, H)
    import land
    # 墙前弧形路沿
    out = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        t = (b - a) / np.linalg.norm(b - a)
        out.append(P[i] - np.array([-t[1], t[0]]) * .42)
    land.curb('花坛路沿', out[::2], .15, .16, .55)
    # 土坡：从墙顶往左后方抬
    n, m = 90, 46
    V, uvs = [], []
    lean = .16
    for i in range(n):
        s = d[-1] * i / (n - 1)
        x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
        a, b = max(0, s - .06), min(d[-1], s + .06)
        t = np.array([np.interp(b, d, P[:, 0]) - np.interp(a, d, P[:, 0]), np.interp(b, d, P[:, 1]) - np.interp(a, d, P[:, 1])])
        t /= np.linalg.norm(t)
        h = H(s)
        n_ = np.array([-t[1], t[0]])
        z0 = ground(x, y) - .06 + h
        cx, cy = -15.5 - 1.5 * (1 - i / n), -12.55                        # 都收向坡顶
        for j in range(m):
            k = j / (m - 1)
            px, py = x + n_[0] * lean * h, y + n_[1] * lean * h
            qx, qy = px + (cx - px) * k, py + (cy - py) * k
            z = z0 - .05 + (3.7 - z0) * (1 - (1 - k) ** 1.7) * .92 + .05 * math.sin(qx * 3.1 + qy * 2.2) * min(1, k * 5) + .035 * math.sin(qx * 7 - qy * 5) * min(1, k * 5)
            V.append((qx, qy, z))
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    o = obj('土坡', np_mesh('土坡', V, [f[::-1] for f in F]), 'soil')
    o['mound'] = 1
    # 坡上的石头
    for x, y, r in ((-10.6, -15.6, .26), (-13.5, -16.4, .30)):
        boulder(x, y, r)
    # 坡后沿岔路的镀锌扶手
    use('扶手')
    A = [(-19.5, -13.0), (-15.5, -12.75), (-12.7, -12.6), (-12.45, -11.0)]
    Q = spline(np.array(A), 8)
    z = lambda i: 4.72 + .9
    T = [[(q[0], q[1], z(i) - k) for i, q in enumerate(Q)] for k in (0, .45)]
    T += [[(Q[i][0], Q[i][1], 3.4), (Q[i][0], Q[i][1], z(i))] for i in range(0, len(Q), 4)]
    obj('岔路扶手', tube_mesh('岔路扶手', T, .024, 12), 'galv')


def boulder(x, y, r):
    ob = [q for q in bpy.data.objects if q.get('mound')][0]
    hit, loc, _, _ = ob.ray_cast((x, y, 20), (0, 0, -1))
    z = loc.z if hit else 3.2
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    from mathutils import noise
    off = Vector((R.uniform(0, 99),) * 3)
    for v in bm.verts:
        n = noise.fractal(v.co * 1.1 + off, 1., 2., 5)
        c = noise.cell(v.co * 1.7 + off)
        v.co = Vector((v.co.x * r * 1.3, v.co.y * r, v.co.z * r * .7)) * (1 + .30 * n + .10 * c)
    obj('石头', from_bm('石头', bm), 'stone', (x, y, z - r * .16), (0, 0, R.uniform(0, 6)), smooth=True)


SLOPE = [(-7.35, -6.75), (-6.7, -7.9), (-5.7, -8.55), (-4.95, -8.0), (-4.72, -6.6), (-4.66, -4.6), (-4.72, -2.9), (-5.1, -1.75), (-6.2, -1.45), (-7.6, -1.4)]


def slope():
    """警报机左边的嵌石护坡：从车库右柱绕过转角，一直到铁轨边。石块之间是灰浆"""
    use('护坡')
    from mathutils import noise
    P, d = path(SLOPE, 16)
    n, m = 420, 190
    V, EG, CL = [], [], []
    for i in range(n):
        s = d[-1] * i / (n - 1)
        a, b = max(0, s - .25), min(d[-1], s + .25)
        x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
        t = np.array([np.interp(b, d, P[:, 0]) - np.interp(a, d, P[:, 0]), np.interp(b, d, P[:, 1]) - np.interp(a, d, P[:, 1])])
        t /= np.linalg.norm(t) + 1e-9
        out = np.array([t[1], -t[0]])                                        # 往路面一侧
        zb = ground(-4.4, min(y, -2.6)) - .3
        for j in range(m):
            k = j / (m - 1)
            z = 3.98 + (zb - 3.98) * k
            q0 = np.array([x, y])
            tx, ty = -6.75 + .15 * math.sin(s), min(max(y, -6.2), -1.9)      # 坡顶线收进去
            lean = (1 - k) ** 1.08
            px, py = q0[0] + (min(tx, q0[0]) - q0[0]) * lean, q0[1] + (ty - q0[1]) * lean * (1 if abs(ty - y) > .01 else 0)
            p = Vector((px * 1.4, py * 1.4, z * 1.4))
            w = Vector((noise.noise(p * 1.1), noise.noise(p * 1.1 + Vector((5, 2, 1))), noise.noise(p * 1.1 + Vector((1, 7, 3))))) * .22
            q = Vector((s * 1.35 * .95, k * 6.2, .3)) + w
            d_, c_ = noise.voronoi(q * 1.45)
            ed, rd = d_[1] - d_[0], noise.cell(c_[0] * 7.31)
            u = min(1, max(0, ed / .16))
            u = u * u * (3 - 2 * u)
            h = noise.fractal(p * .5, 1., 2.1, 4) * .10 + u * (.045 + .085 * rd) + noise.fractal(q * 3.2, .8, 2.1, 6) * .035 * (.4 + u)
            EG.append(ed), CL.append(rd)
            V.append((px + out[0] * h * .88, py + out[1] * h * .88, z + h * .45))
    F = [(i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j, i * m + j) for i in range(n - 1) for j in range(m - 1)]
    me = np_mesh('毛石护坡', V, F)
    for k, v in (('edge', EG), ('cell', CL)):
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.array(v, np.float32))
    obj('毛石护坡', me, 'rock')
    box('护坡芯', (1.6, 4.4, 4.2), (-7.2, -3.9, 1.85), 'concrete_dark', 0)
    box('护坡压顶', (.75, 5.0, .14), (-6.95, -4.1, 4.02), 'concrete', .03)


def garage():
    use('车库')
    y = -6.5
    # 混凝土框：右柱、过梁、出挑的压顶
    box('车库右柱', (1.02, .5, 4.2), (-7.56, y + .25, 2.35), 'ashlar', .015)
    box('车库过梁', (3.9, .4, .30), (-9.9, y + .22, 3.35), 'concrete', .012)
    for i in range(6):
        box('挂板', (.61, .10, .82), (-8.38 - i * .625, y + .16, 3.93), 'concrete', .012)
    box('压顶', (5.0, .95, .36), (-9.45, y + .10, 4.52), 'concrete', .02)
    box('滴水', (5.0, .05, .03), (-9.45, y - .33, 4.335), 'concrete_dark', .004)
    box('卷帘', (3.7, .03, 2.7), (-9.9, y + .34, 1.85), 'shutter', 0)
    box('黄石门框', (3.9, .42, .34), (-9.9, y + .2, 3.36), 'ashlar', .02), box('黄石左柱', (.55, .5, 4.0), (-12.0, y + .22, 2.3), 'ashlar', .015)
    box('卷帘槽', (.08, .10, 2.7), (-8.10, y + .28, 1.85), 'steel_black', .004)
    box('车库顶板', (6.5, 4.6, .3), (-10.4, y + 2.6, 4.55), 'concrete_dark', .01)
    box('车库侧墙', (.3, 4.4, 4.0), (-7.2, y + 2.5, 2.3), 'concrete_dark', .01)
    # 壁灯、电表箱、线管
    x, z = -7.72, 4.02
    lathe('灯罩', [(.02, .10), (.05, .10), (.10, .06), (.125, .0), (.118, .0), (.09, .05), (.02, .085)], 'steel_black', (x, y - .16, z), (math.radians(14), 0, 0), 28)
    lathe('灯泡', [(0, -.012), (.05, .0), (.055, .03), (.03, .06), (0, .07)], 'warm_bulb', (x, y - .16, z - .012), n=20)
    tube('灯臂', [(x, y, z + .06), (x, y - .10, z + .15), (x, y - .16, z + .10)], .012, 'steel_black', smooth_pts=6)
    cyl('灯座', .05, .03, (x, y + .0, z + .06), 'steel_black', (math.pi / 2, 0, 0), 20)
    tube('灯线', [(x + .16, y - .02, z + .22), (x + .16, y - .02, 2.2)], .010, 'steel_black')
    box('电表箱', (.26, .16, .36), (x + .42, y - .08, 3.72), 'gray_paint', .02)
    box('电表窗', (.15, .01, .10), (x + .42, y - .165, 3.79), 'glass_dark', .004)
    tube('电表管', [(x + .42, y - .05, 3.9), (x + .42, y - .05, 4.5)], .014, 'gray_paint')
    box('门灯', (.24, .05, .035), (-8.35, y - .02, 3.23), 'steel_black', .006), box('门灯面', (.20, .03, .006), (-8.35, y - .03, 3.21), 'warm_bulb', 0)
    box('接线盒', (.12, .07, .17), (x + .16, y - .035, 2.7), 'steel_black', .01)
    cyl('镀锌立管', .055, 3.4, (-6.95, y - .25, 1.0), 'galv', n=20)
    for h in (2.6, 3.9):
        cyl('管箍', .062, .05, (-6.95, y - .25, h), 'galv_dark', n=20)


def terrace():
    """赭红面砖矮墙 + 铁艺栅栏 + 磨砂阳台"""
    use('阳台')
    box('赭砖墙', (2.7, 5.0, .95), (-8.0, -1.35, 4.38), 'tile_pink', .008)
    for z in (4.12, 4.45):
        box('砖缝线', (2.712, 5.012, .010), (-8.0, -1.35, z), 'concrete_dark', 0)
    box('砖压顶', (2.78, 5.08, .06), (-8.0, -1.35, 4.88), 'concrete', .012)
    T, S = [], []
    A, B, C_ = (-9.3, -3.86), (-6.68, -3.86), (-6.68, 1.1)
    for a, b in ((A, B), (B, C_)):
        L = math.dist(a, b)
        for h in (.12, .62):
            box('栅栏横', (L, .028, .022) if a[1] == b[1] else (.028, L, .022), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 4.91 + h), 'steel_black', .002)
        for i in range(int(L / .095) + 1):
            t = i * .095 / L
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            T.append([(x, y, 4.92), (x, y, 5.62)])
            S.append((x, y, 5.62))
    obj('栅栏竖', tube_mesh('栅栏竖', T, .0075, 6), 'steel_black')
    tip = lathe('矛尖', [(.0075, 0), (.018, .02), (.010, .045), (0, .11)], 'steel_black', (0, 0, -99), n=8)
    for p in S:
        dup(tip, p)
    # 磨砂板阳台：白铝框
    y0, x1, zb = -3.55, -7.0, 5.0
    for i in range(3):
        box('框柱', (.06, .06, 2.32), (x1, y0 + i * 1.7, zb + 1.16), 'white_paint', .006)
    for i in range(4):
        box('框柱细', (.03, .035, 2.05), (x1, y0 + .57 + i * .9, zb + 1.05), 'white_paint', .004)
    for i in range(2):
        box('框柱', (.06, .06, 2.32), (x1 - 1.35 - i * 1.3, y0, zb + 1.16), 'white_paint', .006)
    for z in (zb + 2.30, zb + 2.08, zb + .12):
        box('框横', (.05, 3.4, .05), (x1, y0 + 1.7, z), 'white_paint', .005), box('框横', (2.65, .05, .05), (x1 - 1.32, y0, z), 'white_paint', .005)
    box('磨砂侧', (.008, 3.36, 1.92), (x1, y0 + 1.7, zb + 1.10), 'frosted', 0), box('磨砂前', (2.6, .008, 1.92), (x1 - 1.32, y0, zb + 1.10), 'frosted', 0)
    # 更远一段弧形磨砂板
    for i in range(4):
        a = (-10.6 + i * .42, -1.2 - i * .10)
        box('框柱', (.05, .05, 2.3), (a[0], a[1], 6.55), 'white_paint', .005)
        if i < 3:
            box('磨砂', (.40, .008, 1.9), (a[0] + .21, a[1] - .05, 6.55), 'frosted', 0, (0, 0, -.234)), box('框横', (.44, .04, .04), (a[0] + .21, a[1] - .05, 7.68), 'white_paint', .004, (0, 0, -.234))


def build():
    planter()
    slope()
    garage()
    terrace()
    use('台地')
    slab('左台地', [(-26, -5.9), (-9.6, -5.9), (-9.6, -1.6), (-26, -1.6)], 4.75, 5.5, 'concrete_dark', .02)
    import town
    town.build()
