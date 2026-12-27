"""路面标线、裂缝、补丁的底图（1.25 厘米一个像素），铺在世界坐标 X -16…16、Y -44…14 上。"""
import os

import bpy
import numpy as np

from kit import curb_l, curb_r

X0, X1, Y0, Y1, PX = -16., 16., -44., 14., .0125
W, H = round((X1 - X0) / PX), round((Y1 - Y0) / PX)
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(os.path.dirname(HERE), '贴图')
WHITE, GREEN, OCHRE, BLUE = (.80, .80, .77), (.16, .30, .17), (.72, .33, .07), (.05, .30, .48)


def poly(A, pts, val):
    P = np.array(pts, float)
    P = np.stack([(P[:, 0] - X0) / PX, (P[:, 1] - Y0) / PX], 1)
    x0, y0 = np.floor(P.min(0)).astype(int) - 1
    x1, y1 = np.ceil(P.max(0)).astype(int) + 2
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0:
        return
    cov = np.zeros((y1 - y0, x1 - x0), np.float32)
    for ox, oy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):
        gx, gy = np.arange(x0, x1) + ox, np.arange(y0, y1)[:, None] + oy
        ins = np.zeros(cov.shape, bool)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            c = (ay > gy) != (by > gy)
            if ay != by:
                ins ^= c & (gx < (bx - ax) * (gy - ay) / (by - ay) + ax)
        cov += ins * .25
    S = A[y0:y1, x0:x1]
    v = np.atleast_1d(np.array(val, np.float32))
    S[...] = S * (1 - cov[..., None]) + v * cov[..., None]


def line(A, a, b, w, val):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]]) * w / 2
    poly(A, [a + n, b + n, b - n, a - n], val)


def pline(A, pts, w, val):
    for a, b in zip(pts, pts[1:]):
        line(A, a, b, w, val)


def build(force=False):
    fp, fw = os.path.join(TEX, '路面标线.png'), os.path.join(TEX, '路面磨损.png')
    if not force and os.path.exists(fp) and os.path.exists(fw):
        return fp, fw
    os.makedirs(TEX, exist_ok=True)
    A = np.zeros((H, W, 4), np.float32)
    P = lambda pts, c: poly(A, pts, (*c, 1))
    L = lambda a, b, w, c=WHITE: line(A, a, b, w, (*c, 1))
    # 道口：停止线、步行者导线、两侧边线、绿色步道
    L((-3.95, -2.35), (-.35, -2.35), .30)
    L((-.9, -3.05), (2.25, -3.05), .10)
    for i in range(7):
        x = -4.55 + i * 1.06
        P([(x, -4.45), (x + .62, -4.45), (x + .82, -3.80), (x + .20, -3.80)], WHITE)
    L((-4.6, -4.85), (-1.2, -4.85), .05)
    pline(A, [(-4.15, -1.9), (-3.45, 1.7)], .15, (*WHITE, 1))
    P([(3.25, -1.95), (3.90, -1.95), (4.50, 1.65), (3.85, 1.65)], GREEN)
    pline(A, [(3.17, -1.95), (3.77, 1.65)], .15, (*WHITE, 1))
    pline(A, [(4.02, -2.6), (4.60, 1.65)], .15, (*WHITE, 1))
    L((.3, 2.05), (3.7, 2.05), .16)
    # 日坂上的分岔箭头
    n = np.array((2.15, -6.6))
    for tip, w in (((1.05, -7.2), .15), ((2.85, -8.6), .20)):
        t = np.array(tip)
        d = (t - n) / np.linalg.norm(t - n)
        s = np.array([-d[1], d[0]])
        b = t - d * .95
        P([n + s * w * .8, b + s * w * .8, b - s * w * .8, n - s * w * .8], WHITE)
        P([t, b + s * w * 2.4, b - s * w * 2.4], WHITE)
    # 日坂车道边线（路沿内 0.35 米）和中央线
    for f, o in ((curb_l, .35), (curb_r, -.35)):
        pline(A, [(f(y) + o, y) for y in np.arange(-43.5, -13.4, 1.)], .13, (*WHITE, 1))
    pline(A, [((curb_l(y) + curb_r(y)) / 2, y) for y in np.arange(-43.5, -14.4, 1.)], .13, (*WHITE, 1))
    # 134 号：近侧停止线、边线、双黄线、远侧边线、导流带、自行车箭羽、过街斑马线
    L((-1.3, 4.45), (2.9, 4.45), .13)
    L((3.6, 4.55), (9.0, 4.75), .13), L((-16, 4.0), (-6.5, 4.0), .13), L((13.6, 4.75), (16, 4.75), .13)
    n_ = 11                                                                  # 实拍：岔口前横贯坡道的大斑马线
    for i in range(n_):
        a0, a1 = curb_l(-9.7) + .55, curb_r(-9.7) - .5
        x = a0 + (a1 - a0) * (i + .5) / n_
        P([(x - .23, -9.6), (x + .23, -9.6), (x + .23 + .40, -12.7), (x - .23 + .40, -12.7)], WHITE)
    for y in (6.82, 7.06):
        L((-16, y), (9.0, y), .09, OCHRE), L((13.6, y), (16, y), .09, OCHRE)
    L((-16, 9.45), (9.0, 9.45), .13), L((13.6, 9.45), (16, 9.45), .13)
    L((-16, 9.05), (1.0, 8.95), .10), L((1.0, 8.95), (8.6, 7.9), .12)
    for i in range(6):
        x = 1.9 + i * 1.05
        y1 = 8.95 - (x - 1) * 1.05 / 7.6
        L((x, y1), (x + .75, 9.35), .14)
    for x in (-12.4, -8, -3.7, .7, 5.1):
        P([(x - .75, 5.25), (x - .15, 5.62), (x + .55, 5.62), (x - .05, 5.25), (x + .55, 4.88), (x - .15, 4.88)], BLUE)
    for i in range(7):
        P([(9.35, 3.75 + i * .9), (13.35, 3.75 + i * .9), (13.35, 4.2 + i * .9), (9.35, 4.2 + i * .9)], WHITE)
    # 左上岔路的白色导流带
    for i in range(9):
        a = -15.2 - i * 1.5
        L((-5.0 - i * .85, a), (-2.6 - i * .35, a - .9), .42)
    save(fp, A)

    B = np.zeros((H, W, 4), np.float32)       # R 裂缝 G 补丁 B 轮迹 A 1
    B[..., 3] = 1
    r = np.random.default_rng(11)

    def patch(pts, v, seal=True):
        T = B[..., 1:2]
        poly(T, pts, v)
        if seal:
            for a, b in zip(pts, pts[1:] + pts[:1]):
                line(B[..., :1], a, b, .03, .75)
    patch([(-2.6, -20.5), (-1.55, -20.4), (-.9, -5.1), (-1.95, -5.1)], .85)
    patch([(4.6, -13.2), (6.6, -13.0), (6.3, -10.4), (4.3, -10.6)], .55)
    patch([(.2, -30), (2.4, -30), (2.2, -24), (.1, -24)], .7)
    patch([(-9, 4.9), (-5.1, 4.9), (-5.1, 6.4), (-9, 6.4)], .7)
    patch([(4.4, 7.4), (8.4, 7.4), (8.4, 8.6), (4.4, 8.6)], .5)
    patch([(-16, 2.95), (16, 2.95), (16, 3.35), (-16, 3.35)], .6)
    patch([(-4.4, -5.35), (3.4, -5.35), (3.4, -4.98), (-4.4, -4.98)], .45)
    C = B[..., :1]
    for _ in range(46):                        # 走一步拐一点的裂缝，偶尔分叉
        p = np.array([r.uniform(-7, 9), r.uniform(-42, -5.5)]) if r.random() < .7 else np.array([r.uniform(-16, 15), r.uniform(3.6, 9.6)])
        a, k = r.uniform(0, 2 * np.pi), int(r.uniform(12, 70))
        for i in range(k):
            a += r.normal(0, .42)
            q = p + .11 * np.array([np.cos(a), np.sin(a)])
            line(C, p, q, r.uniform(.006, .017), r.uniform(.6, 1))
            if r.random() < .05:
                a += r.choice([-1, 1]) * .9
            p = q
    yy = Y0 + (np.arange(H) + .5) * PX
    xx = X0 + (np.arange(W) + .5) * PX
    cl, cr = np.array([curb_l(y) for y in yy]), np.array([curb_r(y) for y in yy])
    up = np.clip((-yy - 4) / 4, 0, 1)
    for c, s in ((.17, 1), (.36, 1), (.64, .8), (.83, .8)):
        x = (cl + (cr - cl) * c)[:, None]
        B[..., 2] = np.maximum(B[..., 2], np.exp(-((xx[None] - x) / .28) ** 2) * up[:, None] * s)
    for y, s in ((4.9, .7), (6.2, .7), (7.7, 1), (9.0, .8)):
        B[..., 2] = np.maximum(B[..., 2], (np.exp(-((yy - y) / .26) ** 2) * s)[:, None])
    save(fw, B)
    return fp, fw


def save(path, A):
    im = bpy.data.images.new('t', A.shape[1], A.shape[0], alpha=True, float_buffer=False)
    im.alpha_mode = 'CHANNEL_PACKED'
    im.pixels.foreach_set(A.ravel())
    im.filepath_raw, im.file_format = path, 'PNG'
    im.save()
    bpy.data.images.remove(im)
