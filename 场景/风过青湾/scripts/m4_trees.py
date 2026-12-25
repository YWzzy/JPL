"""《风过青湾》M4：阔叶树、白杨、针叶树、灌木、蕨与大叶草、倒木树桩。导出资产包 woods。

    Blender -b --factory-startup --python-exit-code 1 --python m4_trees.py -- [atlas] [bark] [kinds=oak,elm]
    不带参数 = 贴图缺了才画，然后建全部树并导出。
画法（对照 R06）：树冠不是一个球，是十几到三十个「叶团」；每个叶团由一张张「叶簇」卡片铺成。
  叶簇图集只存形状，不存颜色：每片叶子有自己的深浅偏移和叶心位置，网页着色器按「整片叶子」去分亮、中、暗，
  所以明暗交界永远沿着叶形走，同色的叶子会自然并成一整块——这就是原画里平涂的叶团。
图集两张（同一套格子）：_id  R 每片叶的深浅偏移、GB 该像素到叶心的偏移；_sdf R 叶形距离场（0.5 为边）、G 叶内笔触、B 类别（叶/枝/花瓣/花心）。
距离场在放大时边缘依旧利落，缩小时自然并成团，所以远近都不糊。
"""
import math
import os
import struct
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
TEXDIR = os.path.join(BASE, "贴图_M4")
WEBTEX = os.path.join(BASE, "网页预览", "public", "assets", "m4", "tex")
TAU = 2 * math.pi

# ============================================================================ 1) 叶簇图集
CELL, SS, COLS, ROWS = 512, 2, 4, 6
NAMES = ["broad0", "broad1", "broad2", "broad3", "mass0", "mass1", "far0", "far1", "sprig0", "sprig1", "poplar", "poplarmass",
         "willow", "flower", "ivy", "tuft", "bough", "skirt0", "skirt1", "larch", "farskirt", "fern", "bigleaf", "hosta"]
SDF_PX = 12.0       # 距离场覆盖边界两侧各多少像素（按 512 的格子算）


def cell_uv(name):
    """图集格子 → (u0, v0, 宽, 高)，v 向上。"""
    i = NAMES.index(name)
    return (i % COLS) / COLS, (i // COLS) / ROWS, 1 / COLS, 1 / ROWS


# 叶形：t 从叶柄 0 到叶尖 1，返回半宽（最大为 1）
SHAPES = {
    "round": lambda t: np.sin(np.pi * t ** 0.80) ** 0.62,
    "oval": lambda t: np.sin(np.pi * t ** 0.88) ** 0.85,
    "delta": lambda t: (t ** 0.38 * (1 - t) ** 0.72) / 0.512,
    "lens": lambda t: np.sin(np.pi * t ** 0.9) ** 1.05,
    "stroke": lambda t: np.minimum(1, t / 0.16) ** 0.6 * np.clip((1 - t) / 0.72, 0, 1) ** 0.55,
    "petal": lambda t: np.clip(t / 0.62, 0, 1) ** 0.75 * np.clip((1 - t) / 0.22, 0, 1) ** 0.5,
    "blob": lambda t: np.sqrt(np.maximum(0, 1 - (2 * t - 1) ** 2)),
}
LEAF, TWIG, PETAL, HEART = 0, 85, 170, 255


class Cell:
    """一格图集，坐标 -1..1，y 向上。后盖章的压在上面。"""

    def __init__(self, seed):
        self.n = CELL * SS
        g = (np.arange(self.n) + 0.5) / self.n * 2 - 1
        self.X, self.Y = np.meshgrid(g, g)
        self.on = np.zeros((self.n, self.n), bool)
        self.tone = np.full((self.n, self.n), 0.5, np.float32)
        self.ox, self.oy = np.zeros((self.n, self.n), np.float32), np.zeros((self.n, self.n), np.float32)
        self.det = np.full((self.n, self.n), 0.5, np.float32)
        self.kind = np.zeros((self.n, self.n), np.uint8)
        self.rng = np.random.default_rng(seed)

    def stamp(self, x, y, ang, L, W, shape="round", tone=0.5, bend=0.0, kind=LEAF, vein=1.0, centre=None, rough=0.05, limit=0.965):
        """盖一片叶：(x, y) 是叶柄，ang 朝向，L 长 W 宽。centre 可指定明暗按哪一点算（花瓣按整朵花算）。"""
        ca, sa = math.cos(ang), math.sin(ang)
        ex, ey = (x, x + ca * L), (y, y + sa * L)                                # 会出格的叶子整片往里挪，不切边
        m = limit - 0.01 - W * 0.42
        x += max(0, -m - min(ex)) - max(0, max(ex) - m)
        y += max(0, -m - min(ey)) - max(0, max(ey) - m)
        r = L + W
        k = lambda v: int(np.clip((v + 1) / 2 * self.n, 0, self.n))
        sl = (slice(k(y - r), k(y + r)), slice(k(x - r), k(x + r)))
        X, Y = self.X[sl] - x, self.Y[sl] - y
        if X.size == 0:
            return
        t = (X * ca + Y * sa) / L
        s = (-X * sa + Y * ca) / (W / 2) - bend * L / W * 2 * (4 * t * (1 - t)) * 0.5
        o = self.rng.uniform(0, 6.28, 3)
        wob = 1 + rough * (np.sin(t * 7 + o[0] + np.sign(s)) + 0.6 * np.sin(t * 13 + o[1] - np.sign(s) * 2))      # 手画的边，不是圆规画的
        ok = (t > 0) & (t < 1)
        w = np.where(ok, SHAPES[shape](np.clip(t, 1e-4, 1 - 1e-4)), 0) * wob
        ins = ok & (np.abs(s) < w) & (np.abs(self.X[sl]) < limit) & (np.abs(self.Y[sl]) < limit)
        cx, cy = centre if centre else (x + ca * L * 0.5, y + sa * L * 0.5)
        self.on[sl][ins] = True
        self.tone[sl][ins] = tone
        self.ox[sl][ins] = (cx - self.X[sl])[ins]
        self.oy[sl][ins] = (cy - self.Y[sl])[ins]
        half = np.where(s > 0, 0.60, 0.40)                                      # 叶片沿中脉折一下：两半深浅略不同
        rib = np.abs(s) < 0.10 * (1 - t) + 0.02
        streak = 0.05 * np.sin(s * 9 + o[2]) * (np.abs(s) < 0.8)
        d = 0.5 + (half - 0.5) * vein + streak * vein + np.where(rib, 0.22, 0) * vein
        self.det[sl][ins] = d[ins]
        self.kind[sl][ins] = kind

    def line(self, pts, w0, w1, tone=0.35, kind=TWIG):
        """细枝：沿折线盖一串短笔。"""
        P = np.asarray(pts, float)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        n = max(3, int(seg.sum() / 0.02))
        a = np.r_[0, np.cumsum(seg)] / seg.sum()
        t = np.linspace(0, 1, n)
        q = np.stack([np.interp(t, a, P[:, 0]), np.interp(t, a, P[:, 1])], 1)
        for i in range(n - 1):
            d = q[i + 1] - q[i]
            w = w0 + (w1 - w0) * t[i]
            self.stamp(q[i, 0] - d[0] * 0.4, q[i, 1] - d[1] * 0.4, math.atan2(d[1], d[0]), np.linalg.norm(d) * 1.8, w, "blob" if w < 0.02 else "stroke", tone, kind=kind, vein=0.3, rough=0)

    def hole(self, x, y, r, sq=1.0, ang=0.0):
        X, Y = self.X - x, self.Y - y
        a, b = X * math.cos(ang) + Y * math.sin(ang), -X * math.sin(ang) + Y * math.cos(ang)
        self.on[(a / r) ** 2 + (b / (r * sq)) ** 2 < 1] = False

    def finish(self):
        """求距离场；空白处用最近的叶子填满，免得缩小时边缘发灰。返回 id、sdf 两块 (CELL, CELL, 3) uint8。"""
        n = self.n
        far = 1e6

        def jump(seed):
            yy, xx = np.mgrid[0:n, 0:n].astype(np.int32)
            sx, sy = np.where(seed, xx, -9999), np.where(seed, yy, -9999)
            best = np.where(seed, 0.0, far).astype(np.float32)
            for step in (128, 64, 32, 16, 8, 4, 2, 1):
                for dy in (-step, 0, step):
                    for dx in (-step, 0, step):
                        if dx == dy == 0:
                            continue
                        qx, qy = np.roll(sx, (dy, dx), (0, 1)), np.roll(sy, (dy, dx), (0, 1))
                        d = ((qx - xx) ** 2 + (qy - yy) ** 2).astype(np.float32)
                        m = (d < best) & (qx >= 0)
                        best[m], sx[m], sy[m] = d[m], qx[m], qy[m]
            return np.sqrt(best), sx, sy

        dout, sx, sy = jump(self.on)
        din = jump(~self.on)[0]
        sd = np.where(self.on, din - 0.5, -(dout - 0.5)) / SS
        sdf = np.clip(0.5 + sd / (2 * SDF_PX), 0, 1)
        bad = sx < 0
        sx, sy = np.clip(sx, 0, n - 1), np.clip(sy, 0, n - 1)
        fill = lambda a, v: np.where(bad, v, a[sy, sx])
        tone, det, kind = fill(self.tone, 0.5), fill(self.det, 0.5), fill(self.kind, 0)
        g = self.X[0]
        cx, cy = fill(self.X + self.ox, 0.0), fill(self.Y + self.oy, 0.0)
        ox, oy = np.clip(cx - self.X, -1, 1), np.clip(cy - self.Y, -1, 1)
        pick = lambda a: a[::SS, ::SS]
        avg = lambda a: a.reshape(CELL, SS, CELL, SS).mean((1, 3))
        u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
        far_ = np.where(pick(dout) > 40, 0.0, 1.0)                              # 离叶子太远的地方叶心偏移归零，防止缩小后串味
        return (np.stack([u8(pick(tone)), u8(0.5 + 0.5 * pick(ox) * far_), u8(0.5 + 0.5 * pick(oy) * far_)], -1),
                np.stack([u8(avg(sdf)), u8(avg(det)), pick(kind).astype(np.uint8)], -1))


def _broad(seed, n=38, R=0.80, L=(0.27, 0.41), asp=(0.68, 0.88), shape="round", loose=6, back=0.40, holes=1, twigs=6):
    """阔叶簇：叶子从几根小梢上长出来，先铺偏暗的后层，再压前层；外形有大小瓣，外缘掉出几片单叶。"""
    c = Cell(seed)
    r = c.rng
    a0 = r.uniform(0, 6.28)
    lob = lambda a: 1 + 0.17 * np.sin(3 * a + a0) + 0.11 * np.sin(5 * a + 2 * a0)      # 不是正圆
    node = [(0.0, 0.0)] + [(R * 0.56 * lob(a) * math.cos(a), R * 0.56 * lob(a) * math.sin(a)) for a in a0 + (np.arange(twigs) + r.uniform(-0.25, 0.25, twigs)) * TAU / twigs]
    P = []
    for k in range(n):
        best = None
        for _ in range(12):                                                 # 每片叶挑一处离别的叶最远的落点，疏密才匀
            x0, y0 = node[r.integers(0, len(node))]
            a, d = r.uniform(0, 6.28), R * 0.46 * math.sqrt(r.random())
            x, y = x0 + d * math.cos(a), y0 + d * math.sin(a)
            if math.hypot(x, y) > R * lob(math.atan2(y, x)) * 0.94:
                continue
            g = min([math.hypot(x - q[0], y - q[1]) for q in P[-(n // 2):]] + [9.0])
            if best is None or g > best[0]:
                best = (g, x, y, math.atan2(y - y0 * 0.55, x - x0 * 0.55))
        if best:
            P.append(best[1:])
    for i, (x, y, a) in enumerate(P):
        q, ln, dr = i / len(P), r.uniform(*L), a + r.normal(0, 0.55)
        tone = np.clip(r.normal(0.52, 0.20) - (0.20 if q < back else 0), 0.02, 0.98)
        c.stamp(x - math.cos(dr) * ln * 0.5, y - math.sin(dr) * ln * 0.5, dr, ln, ln * r.uniform(*asp), shape, tone, r.uniform(-0.12, 0.12))
    for _ in range(holes):
        a, rad = r.uniform(0, 6.28), r.uniform(0.35, 0.60)
        c.hole(rad * math.cos(a), rad * math.sin(a), r.uniform(0.028, 0.045), r.uniform(0.55, 0.9), r.uniform(0, 3))
    for _ in range(loose):
        a, ln = r.uniform(0, 6.28), r.uniform(0.12, 0.20)
        rad = min(0.93 - ln / 2, R * lob(a) * r.uniform(1.02, 1.16))
        dr = a + r.normal(0, 0.9)
        c.stamp(rad * math.cos(a) - math.cos(dr) * ln / 2, rad * math.sin(a) - math.sin(dr) * ln / 2, dr, ln, ln * r.uniform(*asp), shape, r.uniform(0.35, 0.95))
    return c


def _far(seed, lumps=9):
    """远景叶团：几个鼓起的圆包，上沿亮、下腹暗（固定朝上使用），外缘是扇贝形的小叶。"""
    c = Cell(seed)
    r = c.rng
    P = [(0.0, -0.05, 0.58), (0.0, -0.42, 0.40)]
    for k in range(lumps):
        a = -0.75 + k / (lumps - 1) * (math.pi + 1.50) + r.normal(0, 0.10)
        P.append((0.60 * math.cos(a) * r.uniform(0.88, 1.06), -0.06 + 0.60 * math.sin(a) * r.uniform(0.88, 1.06), r.uniform(0.24, 0.35)))
    order = sorted(P, key=lambda p: -p[1] + r.normal(0, 0.06))
    for x, y, rad in order:
        m = int(190 * rad)
        for j in range(m):
            q = j / m
            a, d = j * 2.39996 + r.normal(0, 0.2), rad * (0.98 - 0.92 * q)
            ln = r.uniform(0.11, 0.17)
            px, py = x + d * math.cos(a), y + d * math.sin(a) * 0.92
            up = (py - y) / rad                                          # 每个圆包自己也是上亮下暗
            c.stamp(px - math.cos(a) * ln / 2, py - math.sin(a) * ln / 2, a + r.normal(0, 0.5), ln, ln * r.uniform(0.7, 0.95), "round",
                    np.clip(0.50 + 0.30 * up + 0.16 * (y + 0.1) + r.normal(0, 0.07), 0.02, 0.98), vein=0.2)
    for _ in range(4):
        a, d = r.uniform(3.4, 6.0), r.uniform(0.2, 0.5)
        c.hole(d * math.cos(a), d * math.sin(a), r.uniform(0.02, 0.04))
    return c


def _sprig(seed, n=7):
    """单枝小叶：一根细枝带几片叶，露在树冠外缘。"""
    c = Cell(seed)
    r = c.rng
    b = r.uniform(-0.25, 0.25)
    pts = [(b * 1.2 * math.sin(t * 2.2), -0.90 + 1.45 * t) for t in np.linspace(0, 1, 9)]
    c.line(pts, 0.045, 0.018)
    for k in range(n):
        t = 0.34 + 0.66 * k / (n - 1)
        i = t * 8
        p = np.array(pts[min(8, int(i))])
        s = 1 if k % 2 else -1
        ln = r.uniform(0.36, 0.50) * (1.05 - 0.25 * abs(t - 0.6))
        c.stamp(p[0], p[1], math.pi / 2 - s * r.uniform(0.7, 1.15) * (1 if k < n - 1 else 0.1), ln, ln * r.uniform(0.66, 0.8), "round", r.uniform(0.3, 0.95), s * 0.1)
    return c


def _willow(seed):
    """长叶簇：细长叶从上往下披。"""
    c = Cell(seed)
    r = c.rng
    for k in range(52):
        q = k / 51
        x, y = r.uniform(-0.62, 0.62) * (1 - 0.25 * q), 0.80 - r.uniform(0.0, 1.05) * (0.35 + 0.65 * q)
        a = -math.pi / 2 + x * 0.7 + r.normal(0, 0.38)
        ln = r.uniform(0.42, 0.64)
        c.stamp(x, y, a, ln, ln * r.uniform(0.20, 0.28), "lens", np.clip(r.normal(0.5, 0.2) - (0.2 if q < 0.4 else 0), 0, 1), r.uniform(-0.2, 0.2))
    return c


def _flower(seed):
    """花簇：叶子打底，十几朵五瓣小花。每朵花按花心统一受光。"""
    c = _broad(seed, n=26, L=(0.28, 0.40), loose=2, holes=0)
    r = c.rng
    P = []
    for _ in range(400):
        p = r.uniform(-0.78, 0.78, 2)
        if np.hypot(*p) < 0.80 and all(np.hypot(*(p - q)) > 0.24 for q in P):
            P.append(p)
        if len(P) >= 17:
            break
    for p in P:
        s, a0, t = r.uniform(0.115, 0.165), r.uniform(0, 6.28), r.uniform(0.35, 0.95)
        for k in range(5):
            a = a0 + k * TAU / 5 + r.normal(0, 0.06)
            c.stamp(p[0], p[1], a, s, s * 0.92, "petal", np.clip(t + r.normal(0, 0.06), 0, 1), kind=PETAL, vein=0.25, centre=tuple(p))
        c.stamp(p[0] - s * 0.18, p[1], 0, s * 0.36, s * 0.34, "blob", 0.8, kind=HEART, vein=0, centre=tuple(p))
    return c


def _ivy(seed):
    c = Cell(seed)
    r = c.rng
    for k in range(34):
        q = k / 33
        x, y = r.uniform(-0.70, 0.70), r.uniform(-0.75, 0.80)
        if abs(x) > 0.30 + 0.40 * abs(math.sin(y * 3.1 + 0.6)):
            continue
        a, ln = -math.pi / 2 + r.normal(0, 0.6), r.uniform(0.26, 0.40)
        for da, k2 in ((-0.85, 0.72), (0.85, 0.72), (0.0, 1.0)):               # 三裂叶
            t = np.clip(r.normal(0.5, 0.22) - (0.2 if q < 0.35 else 0), 0, 1) if da == -0.85 else t
            c.stamp(x, y, a + da, ln * k2, ln * 0.46, "oval", t, vein=0.6, centre=(x + math.cos(a) * ln * 0.4, y + math.sin(a) * ln * 0.4))
    return c


def _tuft(seed):
    """松针团：几簇针叶从各自中心向上方散开，像一笔笔扫出来的扇子。"""
    c = Cell(seed)
    r = c.rng
    for i in range(11):
        a = i * 2.39996
        rad = 0.56 * math.sqrt((i + 0.4) / 11)
        x, y = rad * math.cos(a) * 1.05, -0.16 + rad * math.sin(a) * 0.80
        t0 = r.uniform(0.25, 0.75) - (0.18 if i < 4 else 0)
        for k in range(17):
            d = math.pi / 2 + (k / 16 - 0.5) * 3.9 + r.normal(0, 0.08)
            ln = r.uniform(0.26, 0.38)
            c.stamp(x, y, d, ln, 0.060, "stroke", np.clip(t0 + 0.20 * math.sin(d) + r.normal(0, 0.08), 0, 1), r.uniform(-0.1, 0.1), vein=0.3,
                    centre=(x + math.cos(d) * 0.1, y + math.sin(d) * 0.1))
    return c


def _bough(seed):
    """云杉枝（沿枝条方向自下而上，左右对称）：主枝两侧一排排斜出的小枝，越往梢头越短。"""
    c = Cell(seed)
    r = c.rng
    for lay in range(3):
        for k in range(26):
            t = k / 25
            y = -0.92 + 1.55 * t
            half = (0.80 * (1 - t) ** 0.70 * min(1, t / 0.32) ** 0.8 + 0.09) * (1 - 0.24 * lay)      # 靠树干一端收尖，不留齐口
            for s in (-1, 1):
                a = math.pi / 2 - s * (1.02 - 0.42 * t + r.normal(0, 0.12))
                ln = max(0.16, half * r.uniform(0.85, 1.20))
                c.stamp(0.02 * s, y + r.normal(0, 0.02), a, ln, 0.125 * r.uniform(0.75, 1.1), "stroke", np.clip(0.36 + 0.14 * lay + r.normal(0, 0.14), 0, 1), s * -0.25, vein=0.5)
    for k in range(9):
        c.stamp(r.normal(0, 0.015), -0.94 + k * 0.16, math.pi / 2 + r.normal(0, 0.12), 0.34, 0.11, "stroke", np.clip(r.normal(0.55, 0.1), 0, 1), vein=0.4)
    c.stamp(0, 0.52, math.pi / 2, 0.42, 0.13, "stroke", 0.7)
    return c


def _skirt(seed, n=74, w=0.70, ragged=0.30):
    """云杉裙片：从上缘披下来的一片，外形像倒扣的扇贝，下缘是长短不一的尖笔触。朝上使用。"""
    c = Cell(seed)
    r = c.rng
    for lay, (cnt, y1, tone) in enumerate(((n, 0.10, 0.30), (int(n * 0.8), 0.46, 0.48), (int(n * 0.55), 0.86, 0.66))):
        for k in range(cnt):
            u = (k + 0.5) / cnt * 2 - 1 + r.normal(0, 0.03)
            top = y1 - 0.42 * abs(u) ** 1.6
            a = -math.pi / 2 + u * 0.80 + r.normal(0, 0.12)
            ln = r.uniform(0.52, 0.52 + ragged * 1.5) * (1 - 0.34 * abs(u))
            x = u * w * 0.72
            c.stamp(x, top, a, ln, 0.115 * r.uniform(0.75, 1.15), "stroke", np.clip(tone + r.normal(0, 0.13), 0, 1), u * 0.18, vein=0.5)
    return c


def _larch(seed):
    """落叶松枝：细枝上挂着一小团一小团柔软的短针，团与团之间漏着天。"""
    c = Cell(seed)
    r = c.rng
    for x0, l in ((0.0, 1.70), (-0.34, 1.05), (0.34, 1.05), (-0.62, 0.62), (0.62, 0.62)):
        y0 = -0.90 + abs(x0) * 0.6
        pts = [(x0 * (0.25 + 0.75 * t), y0 + l * t) for t in np.linspace(0, 1, 6)]
        c.line(pts, 0.026, 0.012)
        for k in range(int(l * 11)):
            t = (k + 0.6) / (l * 11)
            p = (x0 * (0.25 + 0.75 * t) + r.normal(0, 0.05), y0 + l * t)
            tn = np.clip(r.normal(0.50, 0.2), 0, 1)
            for j in range(22):                                              # 一团短针：密而软，不是一颗星
                a, ln = j * 2.39996 + r.normal(0, 0.15), r.uniform(0.07, 0.135)
                c.stamp(p[0], p[1], a, ln, 0.030, "stroke", np.clip(tn + 0.10 * math.sin(a), 0, 1), vein=0.2, centre=p)
    return c


def _farskirt(seed):
    """远景针叶的一层：宽而扁的三角裙，上沿亮，下缘锯齿。"""
    c = Cell(seed)
    r = c.rng
    for lay, (cnt, y1, tone) in enumerate(((40, 0.02, 0.22), (34, 0.42, 0.45), (24, 0.84, 0.74))):
        for k in range(cnt):
            u = (k + 0.5) / cnt * 2 - 1
            a = -math.pi / 2 + u * 1.0 + r.normal(0, 0.10)
            ln = r.uniform(0.52, 0.86) * (1 - 0.34 * abs(u))
            c.stamp(u * 0.46, y1 - 0.40 * abs(u) ** 1.5, a, ln, 0.17 * r.uniform(0.8, 1.1), "stroke", np.clip(tone + r.normal(0, 0.09), 0, 1), u * 0.2, vein=0.2)
    return c


def _fern(seed):
    """蕨叶一整片，自下而上：中轴两侧成对羽片，每片羽片再有锯齿。"""
    c = Cell(seed)
    r = c.rng
    c.line([(0, -0.95), (0.0, 0.88)], 0.040, 0.012, tone=0.6)
    for k in range(19):
        t = k / 18
        y = -0.66 + 1.52 * t
        ln = 0.74 * math.sin(math.pi * (0.16 + 0.84 * t) ** 0.85) ** 0.75 * (1 - 0.35 * t) + 0.05
        tn = np.clip(r.normal(0.52, 0.14), 0, 1)
        for s in (-1, 1):
            a = math.pi / 2 - s * (1.22 - 0.50 * t)
            c.stamp(0.0, y, a, ln, 0.080, "lens", tn, -s * 0.12, vein=0.5)
            for j in range(1, 7):                                           # 小羽片
                q = j / 7
                bx, by = math.cos(a) * ln * q, y + math.sin(a) * ln * q
                for e in (-1, 1):
                    l2 = 0.115 * (1 - q * 0.6) * (0.5 + ln)
                    c.stamp(bx, by, a + e * 0.95, l2, l2 * 0.62, "oval", np.clip(tn + 0.05 * e, 0, 1), vein=0.2, centre=(math.cos(a) * ln * 0.5, y + math.sin(a) * ln * 0.5))
    return c


def _bigleaf(seed, heart=True):
    """一整片大叶：叶脉和分瓣的明暗画在 det 里。"""
    c = Cell(seed)
    r = c.rng
    if heart:
        ang, rad = np.arctan2(c.X, c.Y - 0.02), np.hypot(c.X, c.Y - 0.02)      # 圆叶，叶柄处一个缺口，边缘浅浅起伏
        edge = 0.90 * (1 + 0.025 * np.sin(ang * 9) + 0.015 * np.sin(ang * 17 + 1)) * (1 - 0.62 * np.exp(-((np.abs(ang) - math.pi) / 0.34) ** 2))
        c.on = rad < edge
        c.ox, c.oy = (-c.X).astype(np.float32), (0.1 - c.Y).astype(np.float32)
        X, Y = c.X, c.Y + 0.34
        th, d = np.arctan2(X, Y), np.hypot(X, Y)
        k = 4.2
        ray = np.abs(((th * k / math.pi * 2 + 0.5) % 1) - 0.5)
        c.det[...] = np.where(ray < 0.035 / np.maximum(d, 0.15), 0.80, 0.52 + 0.10 * np.sign(((th * k / math.pi * 2 + 0.5) % 1) - 0.5))
    else:
        c.stamp(0, -0.94, math.pi / 2, 1.86, 0.86, "oval", 0.5, 0.0, centre=(0, 0), rough=0.012)
        q = np.abs(c.X) / (0.43 * np.maximum(SHAPES["oval"](np.clip((c.Y + 0.94) / 1.86, 1e-3, 1 - 1e-3)), 0.05))
        c.det[...] = np.where((q * 4.0) % 1 < 0.10, 0.70, 0.46 + 0.10 * (c.X > 0)) + np.where(np.abs(c.X) < 0.018, 0.2, 0)
    return c


def paint_atlas():
    mk = dict(
        broad0=lambda: _broad(11), broad1=lambda: _broad(12, n=32, R=0.78, L=(0.30, 0.45)), broad2=lambda: _broad(13, n=46, L=(0.24, 0.36), loose=8, twigs=7),
        broad3=lambda: _broad(15, n=27, R=0.76, L=(0.28, 0.42), loose=8, twigs=5),
        mass0=lambda: _broad(21, n=110, R=0.88, L=(0.17, 0.27), loose=12, holes=4, twigs=10), mass1=lambda: _broad(22, n=92, R=0.86, L=(0.19, 0.28), loose=14, holes=5, twigs=9),
        far0=lambda: _far(31), far1=lambda: _far(33, 8), sprig0=lambda: _sprig(41), sprig1=lambda: _sprig(42, 9),
        poplar=lambda: _broad(51, n=54, R=0.84, L=(0.20, 0.30), asp=(0.80, 0.96), shape="delta", loose=9, holes=2, twigs=8),
        poplarmass=lambda: _broad(52, n=140, R=0.90, L=(0.13, 0.20), asp=(0.80, 0.96), shape="delta", loose=16, holes=5, twigs=12),
        willow=lambda: _willow(61), flower=lambda: _flower(62), ivy=lambda: _ivy(63), tuft=lambda: _tuft(64), bough=lambda: _bough(71), skirt0=lambda: _skirt(72),
        skirt1=lambda: _skirt(73, n=60, ragged=0.42), larch=lambda: _larch(74), farskirt=lambda: _farskirt(75), fern=lambda: _fern(81), bigleaf=lambda: _bigleaf(82), hosta=lambda: _bigleaf(83, False))
    A, B = (np.zeros((ROWS * CELL, COLS * CELL, 3), np.uint8) for _ in range(2))
    for i, n in enumerate(NAMES):
        a, b = mk[n]().finish()
        y, x = (i // COLS) * CELL, (i % COLS) * CELL
        A[y:y + CELL, x:x + CELL], B[y:y + CELL, x:x + CELL] = a, b
        print("叶簇", n, "覆盖 %.0f%%" % (100 * (b[..., 0] > 127).mean()), flush=True)
    for d in (TEXDIR, WEBTEX):
        os.makedirs(d, exist_ok=True)
        png(os.path.join(d, "TEX_M4_Woods_Leaf_id.png"), A[::-1])
        png(os.path.join(d, "TEX_M4_Woods_Leaf_sdf.png"), B[::-1])
    return A, B


def png(path, im):
    """写 8 位 RGB 的 PNG（逐行用 Sub 滤波，压得更小）。"""
    h, w, _ = im.shape
    raw = im.reshape(h, -1)
    sub = raw.copy()
    sub[:, 3:] -= raw[:, :-3]
    rows = np.concatenate([np.ones((h, 1), np.uint8), sub], 1)
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(rows.tobytes(), 9)) + ch(b"IEND", b""))



# ============================================================================ 2) 骨架：先有叶团，再让枝条去够它们
unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Skel:
    """枝干骨架。先放主干，再逐个叶团从最顺手的已有枝上伸一根过去；粗细按下游枝梢数量推出来，分叉处自然变细。"""

    def __init__(self, trunk, step=0.35):
        self.P, self.par, self.kind = [], [], []
        T = np.asarray(trunk, float)
        a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]
        n = max(6, int(a[-1] / step))
        t = np.linspace(0, a[-1], n)
        # Catmull-Rom 过每个控制点
        for i, q in enumerate(t):
            k = min(len(T) - 2, int(np.searchsorted(a, q, "right") - 1))
            f = (q - a[k]) / (a[k + 1] - a[k])
            p0, p1, p2, p3 = T[max(k - 1, 0)], T[k], T[k + 1], T[min(k + 2, len(T) - 1)]
            self.P.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
            self.par.append(i - 1)
            self.kind.append(0)
        self.ntrunk = n

    def dir(self, i):
        j = self.par[i]
        return unit(self.P[i] - self.P[j]) if j >= 0 else np.array([0, 0, 1.0])

    def reach(self, target, rng, zmin=1.5, lift=0.35, sag=0.0, only=None, step=0.42, wig=0.05, kind=1, along=0.18):
        """从最顺手的节点伸到 target。返回新枝的节点号。lift：起步时往上抬多少；sag：中段下垂。"""
        target = np.asarray(target, float)
        P = np.array(self.P)
        ok = np.array([p[2] > zmin and k in (only or (0, 1)) for p, k in zip(P, self.kind)])
        d = target - P
        L = np.linalg.norm(d, axis=1)
        D = np.array([self.dir(i) for i in range(len(P))])
        cos = (d * D).sum(1) / np.maximum(L, 1e-6)
        cost = L * (1 + 0.55 * np.maximum(0, 0.35 - cos)) + along * np.hypot(P[:, 0], P[:, 1]) + 1.6 * np.maximum(0, P[:, 2] - target[2])          # 不从高处往下吊
        cost[~ok] = 1e9
        i = int(np.argmin(cost))
        p0, ln = P[i], L[i]
        d0 = unit(unit(d[i]) * 0.65 + D[i] * 0.45 + np.array([0, 0, lift]))
        p1 = p0 + d0 * ln * 0.45
        n = max(2, int(ln / step))
        out, prev = [], i
        o = rng.normal(0, wig * ln ** 0.5, 3)
        for k in range(1, n + 1):
            t = k / n
            q = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t * t * target
            q = q + o * math.sin(t * math.pi * 2) * 0.6 - np.array([0, 0, sag * ln * 4 * t * (1 - t)])
            self.P.append(q)
            self.par.append(prev)
            self.kind.append(kind)
            prev = len(self.P) - 1
            out.append(prev)
        return out

    def limb(self, z, pts, step=0.40):
        """指定走向的主枝：从主干高 z 处出发，依次过 pts。"""
        i = min(range(self.ntrunk), key=lambda k: abs(self.P[k][2] - z))
        T = np.array([self.P[max(0, i - 2)], self.P[i]] + [np.asarray(p, float) for p in pts])
        prev = i
        for k in range(1, len(T) - 1):
            p0, p1, p2, p3 = T[k - 1], T[k], T[k + 1], T[min(k + 2, len(T) - 1)]
            n = max(2, int(np.linalg.norm(p2 - p1) / step))
            for j in range(1, n + 1):
                f = j / n
                self.P.append(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))
                self.par.append(prev)
                self.kind.append(1)
                prev = len(self.P) - 1

    def twig(self, i, target, rng, n=3, kind=2):
        p0, prev = self.P[i], i
        o = rng.normal(0, 0.10, 3)
        for k in range(1, n + 1):
            t = k / n
            self.P.append(p0 + (np.asarray(target) - p0) * t + o * math.sin(t * math.pi) * np.linalg.norm(target - p0))
            self.par.append(prev)
            self.kind.append(kind)
            prev = len(self.P) - 1

    def smooth(self, n=7):
        """把枝条接头处的折角磨圆：每个节点往“父节点和最顺的子节点”中间挪。主干和枝梢不动。"""
        kid = {}
        for i, p in enumerate(self.par):
            kid.setdefault(p, []).append(i)
        P = np.array(self.P)
        for _ in range(n):
            Q = P.copy()
            for i in range(self.ntrunk, len(P)):
                ks = kid.get(i)
                if ks and self.kind[i] < 2:
                    d = unit(P[i] - P[self.par[i]])
                    k = max(ks, key=lambda j: float(d @ unit(P[j] - P[i])) - (self.kind[j] == 2))
                    Q[i] = P[i] * 0.45 + 0.275 * (P[self.par[i]] + P[k])
            P = Q
        self.P = list(P)

    def radii(self, base, tip):
        n = len(self.P)
        kids = np.zeros(n)
        for p in self.par:
            if p >= 0:
                kids[p] += 1
        tips = (kids == 0).astype(float)
        for i in range(n - 1, 0, -1):
            tips[self.par[i]] += tips[i]
        e = math.log(base / tip) / math.log(max(tips[0], 2))
        h = np.arange(n)[:self.ntrunk] / self.ntrunk
        r = tip * tips ** e
        r[:self.ntrunk] = np.minimum(r[:self.ntrunk], base * (1 - 0.30 * h))      # 没分叉的一段主干也要往上收
        for i in np.nonzero(kids == 0)[0]:
            r[i] *= 0.45                                                          # 枝梢收尖
        return r, tips

    def chains(self, tips):
        kid = {}
        for i, p in enumerate(self.par):
            kid.setdefault(p, []).append(i)
        out, stack = [], [(0, None)]
        while stack:
            i, start = stack.pop()
            ch = [i] if start is None else [start, i]
            while kid.get(i):
                ks = sorted(kid[i], key=lambda k: (-(k == i + 1 and self.kind[k] == self.kind[i]) * 1.0 - tips[k] / tips[i]))
                for k in ks[1:]:
                    stack.append((k, i))
                i = ks[0]
                ch.append(i)
            out.append(ch)
        return out


def simplify(P, R, tol):
    """折线抽稀：弯的地方留点多，直的地方留点少。"""
    keep = [0]

    def rec(a, b):
        if b <= a + 1:
            return
        d = P[b] - P[a]
        t = np.clip(((P[a + 1:b] - P[a]) @ d) / max(d @ d, 1e-9), 0, 1)
        e = np.linalg.norm(P[a + 1:b] - (P[a] + t[:, None] * d), axis=1) + 0.7 * np.abs(R[a + 1:b] - (R[a] + t * (R[b] - R[a])))
        k = int(np.argmax(e))
        if e[k] > tol:
            rec(a, a + 1 + k)
            keep.append(a + 1 + k)
            rec(a + 1 + k, b)
    rec(0, len(P) - 1)
    return np.array(sorted(set(keep + [len(P) - 1])))


# ============================================================================ 3) 叶卡片
class Cards:
    """一批卡片。每张：中心、朝上轴、半宽高、受光法线、遮蔽、次序、摆动、冷暖、朝向方式。
    face：1 = 整张朝镜头；0 = 只绕朝上轴转；static = 不转。网页里 col 三个通道分别是 (face, 冷暖, static)。"""

    def __init__(self):
        self.d = {k: [] for k in ("c", "up", "hw", "hh", "n", "ao", "rank", "sway", "hue", "face", "static", "uv", "side")}

    def add(self, c, up, hw, hh, n, cell, ao=0.0, sway=0.1, hue=0.5, face=1.0, static=0.0, side=None, uv=None):
        u0, v0, w, h = cell_uv(cell)
        a, b, cc, d = uv or (0, 0, 1, 1)
        up = unit(up)
        if side is None:
            side = np.cross(up, unit(n))
            side = unit(side) if np.linalg.norm(side) > 1e-3 else unit(np.cross(up, [0.3, 0.5, 0.8]))
        for k, v in dict(c=c, up=up, hw=hw, hh=hh, n=unit(n), ao=ao, sway=sway, hue=hue, face=face, static=static, side=side,
                         uv=(u0 + w * a, v0 + h * b, u0 + w * cc, v0 + h * d)).items():
            self.d[k].append(v)

    def __len__(self):
        return len(self.d["c"])

    def to_object(self, name, coll, mat, seed=0):
        import bpy
        D = {k: np.array(v, float) for k, v in self.d.items() if k != "rank"}
        n = len(D["c"])
        r = np.random.default_rng(seed)
        order = r.permutation(n)
        D = {k: v[order] for k, v in D.items()}
        rank = (np.arange(n) + 0.5) / n
        s, u = D["side"] * D["hw"][:, None], D["up"] * D["hh"][:, None]
        V = np.stack([D["c"] - s - u, D["c"] + s - u, D["c"] + s + u, D["c"] - s + u], 1).reshape(-1, 3)
        me = bpy.data.meshes.new(name)
        me.vertices.add(4 * n)
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(4 * n)
        me.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
        me.polygons.add(n)
        me.polygons.foreach_set("loop_start", np.arange(0, 4 * n, 4, dtype=np.int32))
        me.polygons.foreach_set("loop_total", np.full(n, 4, np.int32))
        me.update(calc_edges=True)
        q = D["uv"]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([q[:, [0, 1]], q[:, [2, 1]], q[:, [2, 3]], q[:, [0, 3]]], 1).astype(np.float32).ravel())
        code = np.stack([D["face"], D["hue"], D["static"], np.full(n, 0.5)], 1)
        me.color_attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.repeat(4 * code ** 2, 4, 0).astype(np.float32).ravel())   # 导出器会开方编码，这里先平方回来
        for k, v in (("occ", D["ao"]), ("sway", D["sway"])):
            me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.repeat(np.clip(v, 0, 1), 4).astype(np.float32))
        me.attributes.new("wear", "FLOAT", "FACE").data.foreach_set("value", rank.astype(np.float32))
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", np.ones(n, bool))
        me.normals_split_custom_set(np.repeat(D["n"], 4, 0).astype(np.float32).tolist())
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def fib(n, rng, jit=0.35):
    k = np.arange(n) + 0.5
    z = 1 - 2 * k / n
    a = k * 2.39996323 + rng.uniform(0, 6.28)
    p = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    return unit(p + rng.normal(0, jit / math.sqrt(n) * 1.6, p.shape))


SKY = unit(np.array([[math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)] for e, m in ((0.12, 7), (0.55, 6), (1.0, 4), (1.5, 1)) for a in np.arange(m) * TAU / m + e]))


def shade_of(pos, balls, own=0.90):
    """看得见多少天：从 pos 向上半球投线，被别的叶团挡住算暗。返回 0 敞开 → 1 全挡。"""
    B, R = np.array([b[0] for b in balls]), np.array([b[1] for b in balls])
    d = (B - pos)[None] / R[None]                                    # 把椭球压成单位球
    s = SKY[:, None] / R[None]
    L = np.linalg.norm(s, axis=2)
    s = s / L[..., None]
    t = (d * s).sum(2)
    m2 = (d * d).sum(2) - t * t
    hit = (t > 0.05) & (m2 < own ** 2)
    w = 0.35 + SKY[:, 2]
    return float((np.where(hit.any(1), w, 0)).sum() / w.sum())


class Tree:
    """一棵树的全部零件：骨架 + 叶团 + 三级卡片。"""

    def __init__(self, name, seed):
        self.name, self.rng = name, np.random.default_rng(seed)
        self.balls, self.cards = [], [Cards(), Cards(), Cards()]
        self.h, self.r = 10.0, 4.0
        self.extra = []

    def sway(self, p):
        """枝叶摆动量（米）：越高、离主干越远越大。枝和叶用同一个式子，风里不会脱开。"""
        return float(np.clip(0.30 * (max(p[2], 0) / self.h) ** 1.6 + 0.16 * (math.hypot(p[0], p[1]) / self.r) ** 1.5, 0, 1))

    def crown(self, sizes=(0.70, 1.45), dens=(1.0, 1.0), cells=(("broad0", "broad1", "broad2", "broad3"), ("mass0", "mass1"), ("far0", "far1")), sprigs=0.10, centre=None,
              radius=None, low=0.45, mix=0.50, hue=0.5, shell=(0.78, 1.04), farsize=1.22, farmin=0.0, up=None, bias=0.10):
        """把叶团铺满卡片。sizes：近、中两级卡片的半边长；low：叶团底部少铺多少；mix：整冠法线占比（越大越像一整团受光）。"""
        r = self.rng
        B = np.array([b[0] for b in self.balls])
        R = np.array([b[1] for b in self.balls])
        cc = np.asarray(centre if centre is not None else (B.min(0) + B.max(0)) / 2, float)
        cr = np.asarray(radius if radius is not None else np.maximum((B + R).max(0) - (B - R).min(0), 1) / 2, float)
        nrm = lambda p, c, rad: unit(unit((p - c) / rad ** 2) * (1 - mix) + unit((p - cc) / cr ** 2) * mix + np.array([0, 0, bias]))
        for lod in (0, 1):
            h = sizes[lod]
            for i, (c, rad) in enumerate(zip(B, R)):
                area = 4 * math.pi * ((rad[0] * rad[1]) ** 1.6 / 3 + 2 * (rad[0] * rad[2]) ** 1.6 / 3) ** (1 / 1.6)
                hb = h * float(np.clip(rad.mean() / 1.5, 0.62, 1.12))
                n = max(5, int(area / (hb * hb) * 0.92 * dens[lod]))
                for p in fib(n, r):
                    if p[2] < -0.35 and r.random() < low:
                        continue
                    pos = c + p * rad * r.uniform(*shell)
                    q = np.linalg.norm((pos - B) / R, axis=1)
                    q[i] = 9
                    if q.min() < 0.70:                                      # 埋在别的叶团里，看不见
                        continue
                    ao = shade_of(pos + p * 0.15, self.balls)
                    N = nrm(pos, c, rad)
                    ha = hb * r.uniform(0.80, 1.18)
                    ax = unit(np.cross(p, r.normal(0, 1, 3))) if up is None else unit(np.asarray(up) + r.normal(0, 0.22, 3))
                    self.cards[lod].add(pos, ax, ha, ha * r.uniform(0.86, 1.06), N, cells[lod][int(r.integers(len(cells[lod])))], ao, self.sway(pos), hue + r.normal(0, 0.16), side=None)
                    if lod == 0 and p[2] > -0.5 and q.min() > 1.02 and r.random() < sprigs:      # 外缘冒出去的单枝
                        o = unit(p + np.array([0, 0, 0.15]) + r.normal(0, 0.25, 3))
                        e = hb * r.uniform(0.62, 0.90)
                        self.cards[0].add(pos + o * e * 0.95, o, e, e, N, ("sprig0", "sprig1")[int(r.integers(2))], ao * 0.6, self.sway(pos), hue + r.normal(0, 0.16), face=0.0)
        for c, rad in zip(B, R):                                               # 远景：一个叶团一张
            if rad.mean() < farmin:
                continue
            q = np.linalg.norm((c - B) / R, axis=1)
            k = farsize * r.uniform(0.94, 1.08)
            self.cards[2].add(c + np.array([0, 0, 0.04 * rad[2]]), (0, 0, 1), rad[:2].mean() * k, rad[2] * k, unit(unit((c - cc) / cr ** 2) * 0.75 + np.array([0, 0, 0.25])), cells[2][int(r.integers(len(cells[2])))],
                              shade_of(c + np.array([0, 0, rad[2] * 0.6]), self.balls) * 0.8, self.sway(c), hue + r.normal(0, 0.14))
        return self


def ring_tube(K, P, R, sides, rng, uspan, vspan, flare=None, ridge=0.0, seam=0.0):
    """树皮管：根部外撇、棱沟起伏。UV：u 沿长度（米），v 绕一圈取整数格，主干上看不到接缝。"""
    n = len(P)
    tan = unit(np.gradient(P, axis=0))
    side = unit(np.cross(tan[0], (0.31, 0.17, 0.93) if abs(tan[0][2]) < 0.9 else (0.2, 1, 0.1)))
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    a = np.arange(sides) * TAU / sides
    ph = rng.uniform(0, 6.28, 6)
    V = []
    for i in range(n):
        side = unit(side - np.dot(side, tan[i]) * tan[i])
        b = np.cross(tan[i], side)
        rr = R[i] * (1 + ridge * (0.6 * np.sin(5 * a + ph[0] + arc[i] * 0.35) + 0.4 * np.sin(8 * a + ph[1] - arc[i] * 0.5) + 0.35 * rng.normal(0, 1, sides)))
        if flare:
            z0, amt, lobes = flare
            f = max(0.0, 1 - max(P[i][2], 0) / z0) ** 2.2
            rr = rr * (1 + amt * f * (0.45 + 0.85 * np.maximum(0, np.sin(lobes * a * 0.5 + ph[2])) ** 2 + 0.25 * np.sin(2 * a + ph[3])))
        V.append(P[i] + (rr * np.cos(a))[:, None] * side + (rr * np.sin(a))[:, None] * b)
    turns = max(1, round(TAU * R[0] / vspan)) * vspan if TAU * R[0] > 0.6 * vspan else TAU * R[0]
    F, UV, o = [], [], rng.uniform(0, 5, 2)
    for i in range(n - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            F.append((i * sides + j, i * sides + j2, (i + 1) * sides + j2, (i + 1) * sides + j))
            v0, v1 = turns * j / sides, turns * (j + 1) / sides
            UV += [(arc[i], v0), (arc[i], v1), (arc[i + 1], v1), (arc[i + 1], v0)]
    F += [tuple((n - 1) * sides + j for j in range(sides))]
    UV += [(0.0, 0.0)] * sides
    return K.Piece(np.concatenate(V), F, None, np.asarray(UV) + o)


def wood(K, tree, sk, base, tip, mats, colours, flare=(1.3, 0.9, 5), ridge=0.05, sides=(18, 5, 3), names=("wood", "wood1", "wood2"), inner=None):
    """骨架 → 三级枝干网格。colours：(下段色倍率, 上段色倍率, 苔色倍率)，按高度和朝向混合。"""
    sk.smooth()
    rad, tips = sk.radii(base, tip)
    ch = sk.chains(tips)
    P = np.array(sk.P)
    out = []
    lo, hi, moss = (np.asarray(c, float) for c in colours)
    for lod in range(3):
        g = K.Geo()
        rng = np.random.default_rng(len(tree.name) * 131 + 7)
        sw = []
        for k, c in enumerate(ch):
            c = np.array(c)
            r0 = rad[c[1]] if k else rad[c[0]]
            main = k == 0
            if lod == 1 and not main and (r0 < base * 0.10 or sk.kind[c[-1]] == 2):
                continue
            if lod == 2 and not main and r0 < base * 0.34:
                continue
            p, q = P[c].copy(), rad[c].copy()
            if not main:
                a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
                q = np.maximum(q, 0.0125 * (a[-1] - a) * min(1, base / 0.3))            # 长枝不能细得像根铁丝
                r0 = q[1]
                Rp = rad[c[0]]                                                   # 枝条根部的膨大：从母枝表面往外算，越靠近越粗，像长出来的而不是插上去的
                if lod == 0 and r0 > 0.035:
                    b = np.unique(np.r_[a, np.clip(Rp * 0.85 + (0.6 * r0 + 0.06) * np.array([0, 1, 2.2, 4, 6.5]), 0, a[-1])])
                    p, q, a = np.stack([np.interp(b, a, p[:, m]) for m in range(3)], 1), np.interp(b, a, q), b
                lean = float(unit(p[min(3, len(p) - 1)] - p[0]) @ sk.dir(c[0]))                    # 枝和干越顺，膨大越小，否则主干上会多出一圈台阶
                q = np.minimum(q * (1 + 0.85 * float(np.clip(1.05 - lean, 0, 1)) * np.exp(-np.maximum(a - Rp * 0.85, 0) / (0.9 * r0 + 0.05))), max(Rp * 0.80, min(r0, Rp * 0.94)))
            keep = simplify(p, q, (0.018 + r0 * 0.10, 0.05 + r0 * 0.22, 0.25)[lod])
            if main and lod == 0:                                              # 根部要有足够的圈数才撇得开
                keep = np.array(sorted(set(keep) | set(np.nonzero(p[:, 2] < 1.6)[0])))
            p, q = p[keep], q[keep]
            if len(p) < 2:
                continue
            s = int(np.clip(round(4 + (sides[0] - 4) * (r0 / base) ** 0.75), 4, sides[0])) if lod == 0 else (max(4, int(sides[1] * (1.6 if main else 1))) if lod == 1 else sides[2])
            pc = ring_tube(K, p, q, s, rng, 2.4, 1.2, flare if main and lod < 2 else None, ridge if lod == 0 else 0.0)
            v = pc.V
            t = np.clip(v[:, 2] / tree.h * 1.5, 0, 1)[:, None]
            col = lo * (1 - t) + hi * t
            m = np.clip(1.25 - v[:, 2] / 1.6, 0, 1) * 0.8 + 0.35 * np.clip((v[:, 1] - np.interp(v[:, 2], P[:sk.ntrunk, 2], P[:sk.ntrunk, 1])) / base, 0, 1) * np.clip(1 - v[:, 2] / 5, 0, 1)
            m = np.clip(m + 0.30 * np.sin(v[:, 0] * 5.1 + v[:, 2] * 3.3) * m, 0, 1)[:, None]
            col = col * (1 - m) + moss * m
            g.add(pc, col, smooth=True)
            sw += [tree.sway(x) for x in v]
        for piece, col in (tree.extra if lod < 2 else []):
            g.add(piece, col, smooth=True)
            sw += [tree.sway(x) if tree.h > 4 else 0.0 for x in piece.V]
        ob = g.to_object("%s_%s" % (tree.name, names[lod]), tree.coll, mats, sharp=None)
        ob.data.attributes.new("sway", "FLOAT", "POINT").data.foreach_set("value", np.asarray(sw, np.float32))
        if lod < 2:
            K.bake_occ(ob, dist=1.2, rays=24 if lod == 0 else 12, floor=True, strength=0.75)
        if tree.balls:                                                       # 树冠里面的枝干压暗一点
            occ = np.empty(len(ob.data.vertices), np.float32)
            at = ob.data.attributes.get("occ") or ob.data.attributes.new("occ", "FLOAT", "POINT")
            at.data.foreach_get("value", occ)
            v = np.empty(len(occ) * 3, np.float32)
            ob.data.vertices.foreach_get("co", v)
            v = v.reshape(-1, 3)
            u, inv = np.unique(np.round(v / 0.4).astype(int), axis=0, return_inverse=True)
            sh = np.array([shade_of(x * 0.4, tree.balls, 0.8) for x in u])[inv.ravel()]
            at.data.foreach_set("value", np.clip(occ + (inner if inner is not None else 0.42) * sh ** 2, 0, 1).astype(np.float32))
        out.append((ob, g.tris))
    return out


# ============================================================================ 4) 树种
V = lambda *a: np.array(a, float)


def lobes(rng, centre, radius, n, big, small, zmin, per=(2, 4), flat=0.74, top=1.0):
    """伞状树冠的叶团布局：外壳上几个大瓣，每瓣带几只小团，瓣与瓣之间留缝漏天。返回 [(中心, 三轴半径)]。"""
    out = []
    a0 = rng.uniform(0, 6.28)
    for k in range(n):
        q = (k + 0.5) / n
        z = 1 - 1.02 * q ** 0.9
        a = a0 + k * 2.39996 + rng.normal(0, 0.12)
        d = V(math.sqrt(max(0, 1 - z * z)) * math.cos(a), math.sqrt(max(0, 1 - z * z)) * math.sin(a), z)
        r = rng.uniform(*big)
        c = centre + d * (radius - V(r, r, r * flat) * 0.72)
        c[2] = max(c[2], zmin + r * 0.45)
        out.append((c, V(r, r, r * flat)))
        for _ in range(int(rng.integers(per[0], per[1] + 1))):
            e = unit(d * 0.9 + rng.normal(0, 0.62, 3) + V(0, 0, 0.10))
            r2 = rng.uniform(*small)
            p = c + e * r * V(1, 1, flat) * rng.uniform(0.85, 1.12)
            p[2] = max(p[2], zmin)
            out.append((p, V(r2, r2, r2 * flat)))
    return out


def grow(t, sk, rng, zmin, lift=0.35, sag=0.0, twigs=4, wig=0.05, order=None):
    """把骨架接到每个叶团：先接离主干近的，后面的就能从前面的枝上分出去。"""
    B = sorted(t.balls, key=order or (lambda b: math.hypot(b[0][0], b[0][1]) + 0.35 * abs(b[0][2] - t.h * 0.55)))
    for c, rad in B:
        i = sk.reach(c - V(0, 0, rad[2] * 0.25), rng, zmin, lift, sag, wig=wig)
        for d in fib(twigs, rng, 0.8):
            d = unit(d + V(0, 0, 0.35))
            sk.twig(i[-1] if rng.random() < 0.6 else i[max(0, len(i) - 2)], c + d * rad * rng.uniform(0.62, 0.88), rng)
    kid = set(sk.par)
    for i in [i for i in range(sk.ntrunk, len(sk.P)) if sk.kind[i] == 1 and i not in kid]:      # 没接上叶团的主枝头：一路细下去，伸进最近的叶团里收尾
        c, rad = min(B, key=lambda b: float(np.linalg.norm(b[0] - sk.P[i])) * (1.7 - float(sk.dir(i) @ unit(b[0] - sk.P[i]))))
        sk.twig(i, c + V(0, 0, rad[2] * 0.3), rng, 5, kind=1)


def oak(t):
    """伞形老橡树：粗干在三四米处分成五根大枝，横着撑开，冠幅比树还宽。"""
    r = t.rng
    t.h, t.r = 13.2, 8.2
    t.balls = lobes(r, V(0.3, 0, 8.3), V(8.1, 7.6, 4.7), 12, (1.9, 2.6), (1.15, 1.7), 4.9, (1, 3), 0.72)
    t.balls += [(V(0.2, 0.1, 10.2), V(2.3, 2.3, 1.7)), (V(1.8, -1.5, 9.0), V(1.7, 1.7, 1.25)), (V(-2.2, 1.0, 8.4), V(1.6, 1.6, 1.2))]
    sk = Skel([(-0.05, 0, -1.6), (0.02, 0, 0.0), (-0.16, 0.05, 1.2), (0.12, -0.06, 2.4), (0.42, 0.06, 3.5), (0.50, 0.20, 4.6), (0.30, 0.10, 6.4)])
    for k, a in enumerate(np.arange(5) * TAU / 5 + 0.35 + r.normal(0, 0.14, 5)):                # 五根主枝：先平着出去，再翘起来
        d, z0, b = r.uniform(4.2, 5.4), 2.3 + 0.38 * k, a + r.uniform(-0.35, 0.35)
        P = lambda a, d, z: V(math.cos(a) * d + 0.2, math.sin(a) * d, z)
        sk.limb(z0, [P(a, d * 0.28, z0 + 0.75), P(a, d * 0.60, z0 + 1.35 + r.uniform(-0.1, 0.4)), P(b, d, z0 + 2.7 + r.uniform(0, 0.9))])
    grow(t, sk, r, 3.6, 0.28, wig=0.07)
    t.crown((0.70, 1.42), dens=(0.90, 0.88), centre=V(0.3, 0, 7.4), radius=V(8.2, 7.8, 5.4), sprigs=0.13, hue=0.5, low=0.42)
    for k in range(64):                                                        # 常春藤：从树根爬上来，偏背阴一侧，越高越稀
        z = 3.6 * (k / 64) ** 1.25
        j = int(np.argmin([abs(sk.P[q][2] - z) for q in range(sk.ntrunk)]))
        a = 0.6 + 1.0 * math.sin(z * 1.1) + r.normal(0, 0.55 + 0.25 * z)
        d = V(math.cos(a), math.sin(a), 0)
        rr = 0.76 * (1 + 0.55 * max(0, 1 - z / 1.5) ** 2.2) * (1 - 0.05 * z)
        n, e = unit(d + r.normal(0, 0.22, 3)), r.uniform(0.24, 0.40) * (1.1 - 0.12 * z)
        t.cards[0].add(sk.P[j] * V(1, 1, 0) + V(0, 0, z) + d * (rr + 0.05), unit(V(r.normal(0, 0.35), r.normal(0, 0.35), 1)), e, e, n, "ivy", 0.25, 0.01, 0.42 + r.normal(0, 0.14), face=0, static=1)
    return sk, 0.78, 0.021, dict(flare=(1.5, 0.80, 5), ridge=0.055, sides=(22, 6, 4))


def linden(t):
    """椭圆形大树：干不高就分出斜上的主枝，树冠饱满如蛋，下枝低垂到人头顶。"""
    r = t.rng
    t.h, t.r = 14.2, 5.2
    t.balls = lobes(r, V(0, 0, 7.9), V(5.2, 4.9, 6.2), 16, (1.60, 2.30), (0.95, 1.45), 3.3, (1, 3), 0.84)
    t.balls += [(V(0, 0, 8.0), V(2.3, 2.3, 2.4)), (V(0.1, 0, 11.2), V(1.9, 1.9, 1.9))]
    sk = Skel([(0, 0, -1.6), (0, 0, 0), (0.16, -0.05, 1.7), (-0.12, 0.08, 3.6), (0.14, 0, 6.0), (0, 0.05, 11.6)])
    for k, a in enumerate(np.arange(4) * TAU / 4 + 0.7 + r.normal(0, 0.2, 4)):
        d, z0 = r.uniform(2.6, 3.4), 2.1 + 0.55 * k
        P = lambda d, z: V(math.cos(a) * d, math.sin(a) * d, z)
        sk.limb(z0, [P(d * 0.35, z0 + 1.1), P(d * 0.72, z0 + 2.7), P(d, z0 + 4.4)])
    grow(t, sk, r, 2.6, 0.45, wig=0.07)
    t.crown((0.68, 1.36), dens=(0.86, 0.86), centre=V(0, 0, 7.6), radius=V(5.1, 4.9, 6.6), sprigs=0.10, hue=0.42)
    return sk, 0.52, 0.018, dict(flare=(1.2, 0.85, 5), ridge=0.05, sides=(20, 6, 4))


def leaner(t):
    """歪脖子树：主干先斜出去再拐回来，树冠被风吹向一边，分成三四层云片。"""
    r = t.rng
    t.h, t.r = 9.8, 5.2
    P = [((-0.6, 0.2, 7.9), 2.0), ((1.5, -0.8, 8.4), 1.8), ((3.2, 0.5, 7.2), 1.9), ((4.6, -0.5, 6.2), 1.5), ((2.0, 1.9, 6.7), 1.6), ((-2.4, -0.7, 6.7), 1.5), ((-1.5, 1.7, 6.2), 1.35),
         ((5.5, 0.9, 5.4), 1.05), ((0.6, -2.4, 6.6), 1.35), ((3.4, -2.0, 6.0), 1.2), ((-3.4, 0.6, 5.6), 1.05), ((1.0, 0.4, 9.3), 1.25), ((2.6, 0.4, 5.6), 1.15), ((-0.4, -1.4, 4.9), 0.9)]
    t.balls = [(V(*p) + r.normal(0, 0.12, 3), V(q, q, q * 0.68)) for p, q in P]
    sk = Skel([(-0.15, 0, -1.6), (0, 0, 0), (0.55, 0.05, 1.3), (1.05, -0.05, 2.6), (0.75, 0.08, 4.0), (0.35, 0.1, 5.4), (0.6, 0, 7.4)])
    grow(t, sk, r, 2.4, 0.30, wig=0.09)
    t.crown((0.58, 1.22), dens=(1.05, 1.0), centre=V(1.0, 0, 6.2), radius=V(5.4, 3.8, 4.0), sprigs=0.14, hue=0.55)
    return sk, 0.40, 0.016, dict(flare=(1.1, 0.95, 5), ridge=0.06, sides=(18, 6, 4))


def poplar(t):
    """钻天杨：瘦高如笔，一束束往上抱的枝叶，外形像火苗，不是一串球。"""
    r = t.rng
    t.h, t.r = 17.2, 1.8
    n = 34
    for k in range(n):
        q = (k + 0.5) / n
        z = 2.5 + 12.6 * q
        w = 1.62 * math.sin(math.pi * (0.13 + 0.80 * q)) ** 0.70
        a, off = k * 2.39996 + r.normal(0, 0.2), w * r.uniform(0.42, 0.66)
        e = r.uniform(0.62, 0.95) * (0.62 + 0.42 * math.sin(math.pi * q))
        t.balls.append((V(off * math.cos(a), off * math.sin(a), z), V(e, e, r.uniform(1.15, 1.75))))
    t.balls += [(V(0, 0, 15.6), V(0.42, 0.42, 1.35)), (V(0.05, 0, 16.6), V(0.24, 0.24, 0.80))]
    sk = Skel([(0, 0, -1.5), (0, 0, 0), (0.08, 0.05, 4), (-0.08, 0, 9), (0, 0, 15.6)])
    grow(t, sk, r, 1.5, 1.3, twigs=2, wig=0.02, order=lambda b: b[0][2])
    t.crown((0.64, 1.18), dens=(0.92, 0.90), cells=(("poplar", "broad2"), ("poplarmass", "mass0"), ("far0", "far1")), centre=V(0, 0, 8.6), radius=V(1.9, 1.9, 9), sprigs=0.10, mix=0.55, hue=0.52, low=0.2, farsize=1.36, farmin=0.80)
    return sk, 0.32, 0.014, dict(flare=(0.8, 0.7, 5), ridge=0.03, sides=(14, 5, 3))


def birch(t):
    """白杨：灰白树皮带黑眼斑，树冠疏朗，几簇大的带一群小的，缝里看得见白枝和天。"""
    r = t.rng
    t.h, t.r = 13.6, 3.3
    for k in range(10):
        q = (k + 0.4) / 10
        z = 4.6 + 7.6 * q
        w = 2.35 * math.sin(math.pi * (0.16 + 0.74 * q)) ** 0.8
        a = k * 2.39996 + r.normal(0, 0.25)
        e = r.uniform(1.15, 1.75) * (1.0 - 0.34 * q)
        c = V(w * 0.70 * math.cos(a), w * 0.70 * math.sin(a), z + r.normal(0, 0.3))
        t.balls.append((c, V(e, e, e * 0.78)))
        for _ in range(int(r.integers(2, 4))):                                         # 小簇往外、往下挂
            d = unit(V(math.cos(a), math.sin(a), 0) + r.normal(0, 0.7, 3) + V(0, 0, -0.25))
            e2 = r.uniform(0.50, 0.86) * (1.0 - 0.2 * q)
            t.balls.append((c + d * e * r.uniform(0.95, 1.20) * V(1, 1, 0.85), V(e2, e2, e2 * 0.9)))
    t.balls += [(V(0.05, 0, 12.7), V(0.85, 0.85, 1.0)), (V(-0.2, 0.2, 9.0), V(1.4, 1.4, 1.6))]
    sk = Skel([(0, 0, -1.5), (0, 0, 0), (0.22, 0.05, 3.0), (-0.14, 0.02, 6.6), (0.10, 0, 12.4)])
    grow(t, sk, r, 2.8, 0.80, twigs=3, wig=0.05, order=lambda b: b[0][2])
    t.crown((0.58, 1.12), dens=(0.80, 0.86), cells=(("poplar", "broad3", "broad2"), ("poplarmass", "mass1"), ("far0", "far1")), centre=V(0, 0, 8.0), radius=V(3.2, 3.2, 5.6), sprigs=0.16, mix=0.50, hue=0.56, low=0.3, farsize=1.42, farmin=0.62)
    return sk, 0.24, 0.013, dict(flare=(0.7, 0.6, 5), ridge=0.02, sides=(14, 5, 3))


def spruce(t, H=18.0, R=3.5, z0=1.3, n=21, cell=("skirt0", "skirt1"), hue=0.45, droop=0.42):
    """云杉：一层层枝片往下披，下层长、梢头短，层与层之间留暗缝。"""
    r = t.rng
    t.h, t.r = H, R
    sk = Skel([(0, 0, -1.5), (0, 0, 0), (0.05, 0.02, H * 0.35), (-0.04, 0.03, H * 0.7), (0, 0, H * 0.985)])
    prof = lambda z: R * max(0.0, 1 - (z - z0) / (H - z0)) ** 0.86 * (0.72 + 0.28 * min(1, (z - z0) / 2.2)) + 0.10
    zs = z0 + (H - 0.9 - z0) * (np.linspace(0, 1, n) ** 0.90)
    for k, z in enumerate(zs):
        rad = prof(z) * r.uniform(0.88, 1.12)
        m = int(np.clip(round(3.2 + rad * 1.75), 4, 9))
        a0 = r.uniform(0, 6.28)
        q = k / (n - 1)
        for j in range(m):
            a = a0 + j * TAU / m + r.normal(0, 0.10)
            L = rad * r.uniform(0.82, 1.16)
            d = V(math.cos(a), math.sin(a), 0)
            dz = -droop * L * (0.55 + 0.45 * (1 - q)) * 0.62
            tip = d * L + V(0, 0, z + dz)
            ax = unit(tip - V(0, 0, z))
            N = unit(d * 0.85 + V(0, 0, 0.55))
            ao = 0.38 * (1 - q) + 0.10
            hue_ = hue + r.normal(0, 0.12)
            if L > 0.55:
                t.cards[0].add(V(0, 0, z) + ax * L * 0.56, ax, max(0.42, L * 0.40), L * 0.54, unit(V(0, 0, 0.9) + d * 0.5), "bough", ao, t.sway(tip), hue_, face=0.15)
            w = float(np.clip(L * 0.42, 0.40, 0.98))
            for a3, q3, b3 in ((0.30, 0.66, 0.12), (-0.30, 0.62, 0.12)) if L > 1.2 else ():        # 大枝两侧再搭两片小的，下缘才碎
                d3 = V(math.cos(a + a3), math.sin(a + a3), 0)
                t.cards[0].add(d3 * L * q3 + V(0, 0, z + dz * q3), unit(V(0, 0, 1) - d3 * 0.36), w * 0.84, w * 0.78, unit(d3 * 0.85 + V(0, 0, 0.5)), cell[int(r.integers(2))], min(1, ao * 0.8 + b3), t.sway(tip) * 0.85, hue_ + r.normal(0, 0.08))
            t.cards[0].add(d * L * 0.80 + V(0, 0, z + dz * 0.92 - w * 0.10), unit(V(0, 0, 1) - d * 0.32), w, w * 0.88, N, cell[int(r.integers(2))], ao * 0.7, t.sway(tip), hue_)
            if L > 1.5:
                a2 = a + math.pi / m
                d2 = V(math.cos(a2), math.sin(a2), 0)
                t.cards[0].add(d2 * L * 0.50 + V(0, 0, z + dz * 0.45), unit(V(0, 0, 1) - d2 * 0.3), w * 0.95, w * 0.80, unit(d2 * 0.8 + V(0, 0, 0.5)), cell[int(r.integers(2))], min(1, ao + 0.30), t.sway(tip) * 0.7, hue_)
            if L > 0.8 and k < n - 3:
                i = sk.reach(V(0, 0, z) + ax * L * 0.62, r, max(0.4, z - 0.5), 0.1, only=(0,), wig=0.01, step=0.8, kind=1)
        if k % 2 == 0 or q > 0.8:                                               # 中景：隔层铺，更宽的裙片
            m2 = max(3, int(m * 0.72))
            for j in range(m2):
                a = a0 + j * TAU / m2
                d = V(math.cos(a), math.sin(a), 0)
                w = float(np.clip(rad * 0.72, 0.55, 1.95))
                t.cards[1].add(d * rad * 0.62 + V(0, 0, z - droop * rad * 0.40), unit(V(0, 0, 1) - d * 0.30), w, w * 0.92, unit(d * 0.85 + V(0, 0, 0.55)), cell[j % 2], 0.32 * (1 - q) + 0.08, t.sway(d * rad + V(0, 0, z)), hue + r.normal(0, 0.12))
    t.cards[0].add(V(0, 0, H - 0.45), (0, 0, 1), 0.34, 0.85, (0, 0, 1), "bough", 0, 0.3, hue, face=0.0)
    t.cards[1].add(V(0, 0, H - 0.50), (0, 0, 1), 0.42, 0.95, (0, 0, 1), "bough", 0, 0.3, hue, face=0.0)
    m = 8
    for k in range(m):                                                            # 远景：八层裙摞起来
        q = k / (m - 1)
        z = z0 + 0.7 + (H - 1.6 - z0) * q ** 0.92
        w = prof(z - 0.6) * 1.04 + 0.22
        t.cards[2].add(V(0, 0, z), (0, 0, 1), w, max(1.25, w * 0.62) * 1.12, V(0, 0, 1), "farskirt", 0.30 * (1 - q), t.sway(V(0, 0, z)), hue + r.normal(0, 0.1))
    t.cards[2].add(V(0, 0, H - 0.5), (0, 0, 1), 0.45, 1.05, V(0, 0, 1), "bough", 0, 0.3, hue, face=0.0)
    return sk, 0.27, 0.02, dict(flare=(0.7, 0.55, 5), ridge=0.03, sides=(12, 5, 3), inner=0.6)


def larch(t):
    """落叶松：枝条平展稀疏，挂着软软的浅黄绿短针，树形不那么规整。"""
    r = t.rng
    H, R, z0, n = 16.0, 3.4, 2.4, 19
    t.h, t.r = H, R
    sk = Skel([(0, 0, -1.5), (0, 0, 0), (0.14, 0.02, H * 0.3), (-0.10, 0.06, H * 0.65), (0.05, 0, H * 0.98)])
    for k in range(n):
        q = k / (n - 1)
        z = z0 + (H - 1.0 - z0) * q ** 0.92
        rad = (R * (1 - q) ** 0.72 * (0.70 + 0.30 * min(1, q / 0.15)) + 0.35) * r.uniform(0.75, 1.20)
        m, a0 = int(np.clip(round(3 + rad * 1.2), 3, 7)), r.uniform(0, 6.28)
        for j in range(m):
            a = a0 + j * TAU / m + r.normal(0, 0.2)
            L = rad * r.uniform(0.7, 1.2)
            d = V(math.cos(a), math.sin(a), 0)
            tip = d * L + V(0, 0, z - 0.10 * L + 0.05 * L * L * 0.4)
            ax = unit(tip - V(0, 0, z))
            N, ao, hu = unit(d * 0.8 + V(0, 0, 0.6)), 0.22 * (1 - q) + 0.05, 0.5 + r.normal(0, 0.14)
            t.cards[0].add(V(0, 0, z) + ax * L * 0.60, ax, max(0.45, L * 0.42), L * 0.52, unit(N + V(0, 0, 0.6)), "larch", ao, t.sway(tip), hu, face=0.15)
            w = float(np.clip(L * 0.46, 0.45, 1.15))
            t.cards[0].add(d * L * 0.78 + V(0, 0, z - 0.12 * L - w * 0.35), unit(V(0, 0, -1) + d * 0.45), w, w, N, "larch", ao, t.sway(tip), hu)
            t.cards[0].add(d * L * 0.42 + V(0, 0, z - 0.06 * L - w * 0.25), unit(V(0, 0, -1) + d * 0.3), w * 0.9, w * 0.9, N, "larch", ao + 0.25, t.sway(tip) * 0.6, hu)
            if k < n - 2:
                sk.reach(tip * V(0.92, 0.92, 1), r, max(1.0, z - 0.45), 0.05, only=(0,), wig=0.05, step=0.7)
            if (k + j) % 2 == 0:
                w2 = float(np.clip(rad * 0.60, 0.7, 1.6))
                t.cards[1].add(d * rad * 0.55 + V(0, 0, z - 0.25 * rad), unit(V(0, 0, 1) - d * 0.30), w2, w2 * 0.86, N, ("skirt1", "tuft")[j % 2], ao, t.sway(tip), hu)
    t.cards[0].add(V(0, 0, H - 0.4), (0, 0, 1), 0.40, 0.95, (0, 0, 1), "larch", 0, 0.3, 0.5, face=0.0)
    t.cards[1].add(V(0, 0, H - 0.5), (0, 0, 1), 0.45, 1.0, (0, 0, 1), "larch", 0, 0.3, 0.5, face=0.0)
    for k in range(8):
        q = k / 7
        z = z0 + 0.6 + (H - 1.6 - z0) * q ** 0.92
        w = (R * (1 - q) ** 0.72 * (0.70 + 0.30 * min(1, q / 0.15)) + 0.35) * r.uniform(0.92, 1.10)
        t.cards[2].add(V(r.normal(0, 0.15), r.normal(0, 0.15), z), (0, 0, 1), w, max(1.2, w * 0.66), V(0, 0, 1), "farskirt", 0.22 * (1 - q), t.sway(V(0, 0, z)), 0.5 + r.normal(0, 0.12))
    return sk, 0.25, 0.018, dict(flare=(0.7, 0.55, 5), ridge=0.04, sides=(12, 5, 3), inner=0.4)


def pine(t):
    """老松：红褐弯干，大半截是裸的，顶上几片云一样的平顶叶层。"""
    r = t.rng
    t.h, t.r = 12.2, 4.6
    P = [((0.9, 0.2, 11.3), 2.0, 0.42), ((-1.2, -0.7, 10.6), 1.7, 0.42), ((2.9, 0.6, 9.9), 1.8, 0.40), ((-2.9, 0.4, 9.2), 1.75, 0.40), ((1.2, -2.2, 9.6), 1.6, 0.42), ((0.2, 2.3, 9.4), 1.65, 0.42),
         ((3.8, -1.2, 8.3), 1.35, 0.40), ((-2.1, -2.3, 8.2), 1.3, 0.42), ((-3.8, 1.4, 7.4), 1.15, 0.42), ((2.5, 2.4, 7.7), 1.2, 0.42), ((1.9, -0.4, 6.6), 0.95, 0.45)]
    t.balls = [(V(*p) + r.normal(0, 0.1, 3), V(q, q, q * f)) for p, q, f in P]
    sk = Skel([(-0.1, 0, -1.6), (0, 0, 0), (0.45, 0.12, 2.2), (0.25, -0.10, 4.4), (-0.35, 0.05, 6.6), (0.15, 0.1, 8.8), (0.7, 0.15, 10.9)])
    grow(t, sk, r, 5.2, 0.15, twigs=5, wig=0.10)
    t.crown((0.66, 1.16), dens=(1.55, 1.25), cells=(("tuft",), ("tuft",), ("far0", "far1")), centre=V(0.2, 0, 8.4), radius=V(4.8, 4.4, 3.8), sprigs=0, mix=0.30, hue=0.42, low=0.85, up=(0, 0, 1), bias=0.35, farsize=1.5)
    return sk, 0.36, 0.018, dict(flare=(1.0, 0.8, 5), ridge=0.05, sides=(16, 6, 4))


def _bush(t, balls, sizes, cells, base=0.05, **kw):
    r = t.rng
    t.balls = [(V(*c), V(*q)) for c, q in balls]
    sk = Skel([(0, 0, -0.5), (0, 0, 0), (0.02, 0.01, 0.25)], step=0.12)
    for c, q in t.balls:
        i = sk.reach(c, r, -0.1, 0.8, wig=0.05, step=0.22)
        for d in fib(3, r, 0.8):
            sk.twig(i[-1], c + unit(d + V(0, 0, 0.5)) * q * 0.8, r, 2)
    t.crown(sizes, cells=cells, centre=V(0, 0, -t.h * 0.25), radius=V(t.r, t.r, t.h * 1.2), low=0.95, **kw)
    return sk, base, 0.007, dict(flare=(0.2, 0.3, 4), ridge=0.02, sides=(6, 4, 3))


def bush(t):
    """圆灌木：几只叶团挤成一丛，贴着地。"""
    r = t.rng
    t.h, t.r = 1.75, 1.55
    B = [((0, 0, 0.95), (0.95, 0.95, 0.80))]
    for k in range(7):
        a, q = k * TAU / 7 + r.normal(0, 0.15), r.uniform(0.48, 0.74)
        d = r.uniform(0.78, 1.05)
        B.append(((d * math.cos(a), d * math.sin(a), q * 0.62 + r.uniform(0, 0.25)), (q, q, q * 0.86)))
    return _bush(t, B, (0.40, 0.80), (("broad0", "broad1", "broad2", "broad3"), ("mass0", "mass1"), ("far0", "far1")), dens=(1.05, 1.0), sprigs=0.20, hue=0.5, farsize=1.3, farmin=0.5)


def bloom(t):
    """开花灌木：同样的丛，向阳面盖满小花，花色由网页按株给（白或粉）。"""
    r = t.rng
    t.h, t.r = 1.65, 1.50
    B = [((0.05, 0, 0.92), (0.90, 0.90, 0.78))]
    for k in range(6):
        a, q = k * TAU / 6 + r.normal(0, 0.2), r.uniform(0.46, 0.70)
        d = r.uniform(0.75, 1.0)
        B.append(((d * math.cos(a), d * math.sin(a), q * 0.60 + r.uniform(0, 0.30)), (q, q, q * 0.88)))
    return _bush(t, B, (0.40, 0.72), (("flower", "flower", "broad2"), ("flower",), ("flower",)), dens=(1.05, 1.1), sprigs=0.14, hue=0.5, farsize=1.25, farmin=0.5)


def osier(t):
    """河柳灌丛：枝条向外弯成弧，细长叶往下披。"""
    r = t.rng
    t.h, t.r = 3.2, 2.1
    B = [((0, 0, 2.30), (0.95, 0.95, 0.85)), ((0.3, -0.2, 1.3), (1.0, 1.0, 1.0))]
    for k in range(13):
        a, q = k * 2.39996 + r.normal(0, 0.15), r.uniform(0.40, 0.86)
        d, z = r.uniform(0.85, 1.60), r.uniform(0.55, 2.35)
        B.append(((d * math.cos(a) * (1.15 - 0.2 * z), d * math.sin(a) * (1.15 - 0.2 * z), z), (q, q, q * 0.95)))
    return _bush(t, B, (0.36, 0.74), (("willow",), ("willow",), ("far0", "far1")), base=0.07, dens=(1.0, 1.2), sprigs=0.0, hue=0.46, farsize=1.3, up=(0, 0, 1), farmin=0.5)


def fern(t, n=11, L=0.95, seedling=False):
    """蕨丛：一圈羽叶从中心弓出去，叶梢下垂。"""
    r = t.rng
    t.h, t.r = 0.85 * L / 0.95, L
    for i in range(n):
        a = i * 2.39996 + r.normal(0, 0.12)
        ln = L * r.uniform(0.75, 1.12)
        d, s = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        el, p, m = r.uniform(1.05, 1.35), V(0, 0, 0.02) + d * 0.04, 4
        roll = r.normal(0, 0.18)
        s = unit(s + V(0, 0, roll))
        for k in range(m):
            e = el - k * r.uniform(0.38, 0.52)
            ax = unit(d * math.cos(e) + V(0, 0, math.sin(e)))
            h = ln / m / 2
            nn = unit(np.cross(s, ax))
            nn = nn if nn[2] > 0 else -nn
            c = p + ax * h
            t.cards[0].add(c, ax, ln * 0.40, h * 1.04, unit(nn + d * 0.25 + V(0, 0, 0.12)), "fern", 0.34 * (1 - (k + 0.5) / m), 0.02 + 0.09 * (k + 1) / m, 0.5 + r.normal(0, 0.12), face=0, static=1, side=s, uv=(0.02, k / m, 0.98, (k + 1) / m))
            p = p + ax * 2 * h
        if i % 2 == 0:
            t.cards[1].add(d * ln * 0.38 + V(0, 0, ln * 0.40), unit(d + V(0, 0, 0.75)), ln * 0.44, ln * 0.50, unit(d * 0.3 + V(0, 0, 1)), "fern", 0.12, 0.06, 0.5, face=0.3)
    t.cards[2].add(V(0, 0, t.h * 0.45), (0, 0, 1), L * 0.85, t.h * 0.62, (0, 0, 1), "tuft", 0.15, 0.05, 0.5)
    return None


def butterbur(t):
    """大叶草（款冬一类）：叶子圆而大，一片片举在柄上，高低错落。"""
    r = t.rng
    t.h, t.r = 0.85, 0.95
    K = sys.modules["m4_kit"]
    g = K.tint_of("#7FA046", K.mean_hex(K.tex("TEX_M4_Woods_Bark", bark)[0]))
    for i in range(11):
        a, d = i * 2.39996 + r.normal(0, 0.15), 0.16 + 0.66 * math.sqrt((i + 0.3) / 11)
        z, s = r.uniform(0.62, 0.95) * (1.12 - 0.72 * d), r.uniform(0.22, 0.36) * (1.18 - 0.4 * (i / 11))
        o = V(math.cos(a), math.sin(a), 0)
        top = o * d + V(0, 0, z)
        up = unit(o * 0.95 + V(0, 0, 0.12) + r.normal(0, 0.10, 3))
        N = unit(np.cross(up, unit(np.cross(V(0, 0, 1), up)) * -1))
        N = unit(o * 0.45 + V(0, 0, 1) + r.normal(0, 0.22, 3))
        side = unit(np.cross(up, N))
        up = unit(np.cross(N, side))
        t.cards[0].add(top + up * s * 0.40, up, s, s, N, "bigleaf", 0.10 + 0.35 * (z < 0.5), 0.05, 0.44 + r.normal(0, 0.14), face=0, static=1, side=side)
        t.cards[1].add(top + up * s * 0.40, up, s, s, N, "bigleaf", 0.10 + 0.35 * (z < 0.5), 0.05, 0.44 + r.normal(0, 0.14), face=0, static=1, side=side)
        t.extra.append((ring_tube(K, np.array([o * 0.05, o * d * 0.55 + V(0, 0, z * 0.62), top]), np.array([0.016, 0.012, 0.009]), 4, r, 2.4, 1.2), g))
    t.cards[2].add(V(0, 0, 0.5), (0, 0, 1), 0.95, 0.55, (0, 0, 1), "broad2", 0.1, 0.03, 0.62)
    return "extra"


def broadgrass(t):
    """宽叶草丛：长披叶从根部弓出来，像 R06 水边那几丛。"""
    r = t.rng
    t.h, t.r = 0.95, 0.85
    for i in range(19):
        a = i * 2.39996 + r.normal(0, 0.2)
        ln, wd = r.uniform(0.75, 1.25), r.uniform(0.055, 0.095)
        d = V(math.cos(a), math.sin(a), 0)
        s = unit(V(-math.sin(a), math.cos(a), r.normal(0, 0.25)))
        el, p, m = r.uniform(1.10, 1.45), d * r.uniform(0.02, 0.10), 4
        hu = 0.55 + r.normal(0, 0.16)
        for k in range(m):
            e = el - k * r.uniform(0.30, 0.55)
            ax = unit(d * math.cos(e) + V(0, 0, math.sin(e)))
            h = ln / m / 2
            nn = unit(np.cross(s, ax))
            nn = nn if nn[2] > 0 else -nn
            t.cards[0].add(p + ax * h, ax, wd * 2.2, h * 1.07, unit(nn + d * 0.35 + V(0, 0, 0.10)), "hosta", 0.42 * (1 - (k + 0.6) / m), 0.03 + 0.14 * (k + 1) / m, hu, face=0, static=1, side=s, uv=(0, k / m, 1, (k + 1) / m))
            p = p + ax * 2 * h
        if i % 2 == 0:
            t.cards[1].add(d * ln * 0.32 + V(0, 0, ln * 0.42), unit(d * 0.7 + V(0, 0, 1)), wd * 2.8, ln * 0.52, unit(d * 0.3 + V(0, 0, 1)), "hosta", 0.12, 0.08, hu, face=0.2)
    t.cards[2].add(V(0, 0, 0.42), (0, 0, 1), 0.8, 0.52, (0, 0, 1), "tuft", 0.1, 0.05, 0.55)
    return None


def _disc(K, c, ax, r0, rng, rings=8, sides=16):
    """锯口：一圈圈年轮，每圈一种深浅。"""
    ax = unit(ax)
    u = unit(np.cross(ax, V(0.2, 0.9, 0.3)))
    w = np.cross(ax, u)
    a = np.arange(sides) * TAU / sides
    wob = 1 + 0.05 * np.sin(2 * a + 1) + 0.035 * np.sin(5 * a)
    out = []
    lin = K.to_lin
    pal = ["#DDBB86", "#CDA672"]
    rr = np.linspace(1, 0.0, rings + 1) ** 0.85 * r0
    for k in range(rings):
        q = [c + (u[None] * (np.cos(a) * wob)[:, None] + w[None] * (np.sin(a) * wob)[:, None]) * x + ax * 0.004 * k for x in (rr[k], rr[k + 1])]
        F = [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)]
        out.append((K.Piece(np.concatenate(q), F).box_uv(rng), "#8A6440" if k == 0 else pal[k % 2]))
    return out


def deadwood(t, log):
    """倒木 / 树桩：树皮、断枝、年轮锯口、苔和常春藤，旁边冒几只蘑菇。"""
    K = sys.modules["m4_kit"]
    r = t.rng
    base = K.mean_hex(K.tex("TEX_M4_Woods_Bark", bark)[0])
    lo, moss = K.tint_of("#8A725A", base), K.tint_of("#7C9A45", base)
    g = K.Geo()

    def bark_piece(P, R, sides, flare=None, ridge=0.05):
        pc = ring_tube(K, np.array(P, float), np.array(R, float), sides, r, 2.4, 1.2, flare, ridge)
        v = pc.V
        n = np.clip((v[:, 2] - (0.30 if log else 0.25)) / 0.32, 0, 1) * np.clip(0.55 + 0.6 * np.sin(v[:, 0] * 2.7 + 1) + 0.3 * np.sin(v[:, 1] * 9), 0, 1)
        g.add(pc, lo * (1 - n[:, None]) + moss * n[:, None], smooth=True)

    if log:
        t.h, t.r = 0.9, 2.7
        xs = np.linspace(-2.6, 2.6, 11)
        P = np.stack([xs, 0.10 * np.sin(xs * 0.9), 0.34 - 0.015 * xs + 0.02 * np.sin(xs * 2)], 1)
        R = 0.40 - 0.030 * (xs + 2.6) + 0.012 * np.sin(xs * 5)
        bark_piece(P, R, 16, ridge=0.045)
        for e, s in ((0, -1), (-1, 1)):
            for pc, c in _disc(K, P[e] + V(s * 0.006, 0, 0), V(s, 0.05, 0.02), R[e] * 1.0, r):
                g.add(pc, K.tint_of(c, base))
        for x, a, l in ((-1.1, 0.9, 0.55), (0.7, 2.3, 0.42), (1.7, 1.2, 0.75)):
            p = V(x, 0.05, 0.36)
            d = V(0.25, math.cos(a), math.sin(a) + 0.2)
            bark_piece([p, p + unit(d) * l * 0.55, p + unit(d) * l + V(0, 0, 0.05)], [0.10, 0.065, 0.05], 7)
        spots = [(-0.2, -0.30, 0.52, 0.10), (-0.05, -0.34, 0.43, 0.07), (0.12, -0.30, 0.53, 0.085), (-1.7, -0.36, 0.02, 0.075), (-1.55, -0.45, 0.0, 0.055)]
        ivy = [(-1.9, 0.0, 0.66), (0.2, 0.12, 0.62), (1.1, -0.05, 0.58), (-0.7, 0.2, 0.60)]
        ob_col = [("COL_log", V(0, 0, 0.36), V(2.6, 0.36, 0.36))]
    else:
        t.h, t.r = 0.75, 0.85
        bark_piece([(0, 0, -0.7), (0, 0, 0), (0.01, 0, 0.14), (0.02, 0, 0.30), (0.02, 0.01, 0.46), (0.03, 0.01, 0.58)], [0.50, 0.48, 0.45, 0.43, 0.42, 0.42], 20, flare=(0.55, 0.85, 5))
        for pc, c in _disc(K, V(0.03, 0.01, 0.575), V(0.06, -0.03, 1), 0.415, r, sides=20):
            g.add(pc, K.tint_of(c, base))
        spots = [(0.58, -0.38, 0.0, 0.085), (0.70, -0.30, 0.0, 0.060), (0.50, -0.50, 0.0, 0.055), (-0.40, -0.34, 0.22, 0.07)]
        ivy = [(-0.42, -0.10, 0.30), (0.10, 0.48, 0.28), (-0.2, 0.42, 0.42)]
    for x, y, z, s in spots:                                                      # 蘑菇：浅柄、赭红伞
        o, tilt = V(x, y, z), V(r.normal(0, 0.1), -0.15, 1)
        stem = K.lathe([(0.30 * s, 0), (0.24 * s, 0.7 * s), (0.22 * s, 1.1 * s)], 7).move(*o)
        cap = K.lathe([(0.30 * s, 1.0 * s), (0.98 * s, 0.92 * s), (1.0 * s, 1.08 * s), (0.72 * s, 1.42 * s), (0.30 * s, 1.60 * s), (0.02, 1.64 * s)], 10).move(*o)
        g.add(stem, K.tint_of("#EADFC4", base), smooth=True)
        g.add(cap, K.tint_of("#C9713C", base), smooth=True)
    for x, y, z in ivy:
        for k in range(3):
            n = unit(V(r.normal(0, 0.4), -0.4 + r.normal(0, 0.5), 0.9))
            t.cards[0].add(V(x, y, z) + r.normal(0, 0.10, 3) * V(1, 0.6, 0.3) + n * 0.03, unit(np.cross(n, r.normal(0, 1, 3))), 0.24, 0.24, n, "ivy", 0.1, 0.01, 0.5, face=0.35)
    if not log:
        for k in range(4):                                                        # 树桩边冒新枝
            d = unit(V(r.normal(0, 0.3), r.normal(0, 0.3), 1))
            t.cards[0].add(V(-0.30 + 0.05 * k, 0.32, 0.55) + d * 0.18, d, 0.24, 0.30, unit(d + V(-0.4, -0.4, 0)), "sprig0", 0, 0.03, 0.65, face=0)
    for k in range(len(t.cards[0]) // 3):
        t.cards[1].add(t.cards[0].d["c"][k * 3], t.cards[0].d["up"][k * 3], 0.32, 0.32, t.cards[0].d["n"][k * 3], "ivy", 0.1, 0.01, 0.5)
    return g


# 名称 → (造型函数, 随机种子, 材质, 下段色, 上段色)。加树种只改这张表和上面的造型函数
SPECIES = dict(
    oak=(oak, 7, "bark", "#A5886A", "#A98C6C"), linden=(linden, 23, "bark", "#94806C", "#9A8468"), leaner=(leaner, 5, "bark", "#A08468", "#AE8E6C"),
    poplar=(poplar, 31, "bark", "#A39880", "#A89C80"), birch=(birch, 37, "birch", "#D8D3C4", "#DCD8CA"),
    spruce=(spruce, 41, "pinebark", "#86705C", "#7E6652"), spruce2=(lambda t: spruce(t, 13.5, 3.1, 0.9, 17, hue=0.55, droop=0.50), 43, "pinebark", "#86705C", "#7E6652"),
    larch=(larch, 47, "pinebark", "#94765C", "#8F7054"), pine=(pine, 53, "pinebark", "#8E7360", "#C08055"),
    bush=(bush, 61, "bark", "#8F7860", "#94795C"), bloom=(bloom, 67, "bark", "#8F7860", "#94795C"), osier=(osier, 71, "bark", "#98885E", "#A09058"),
    fern=(fern, 73, "bark", "#808080", "#808080"), fern2=(lambda t: fern(t, 8, 0.70), 79, "bark", "#808080", "#808080"), butterbur=(butterbur, 83, "bark", "#808080", "#808080"),
    broadgrass=(broadgrass, 89, "bark", "#808080", "#808080"), log=(lambda t: deadwood(t, True), 97, "bark", "#8A725A", "#8A725A"), stump=(lambda t: deadwood(t, False), 101, "bark", "#8A725A", "#8A725A"),
)


# ============================================================================ 5) 树皮（Painter 逐笔画）
def bark():
    """阔叶树皮：一格 2.4 m（顺干）× 1.2 m。照 R06 的树干：大块顺干的平面交错着暖褐、灰褐、冷灰蓝，只留几道深裂沟。"""
    K = sys.modules["m4_kit"]
    p = K.Painter("TEX_M4_Woods_Bark", (2048, 1024), (2.4, 1.2), "#A38D73", seed=61)
    t = ["#AB947A", "#9E8971", "#B59D80", "#96846F", "#A5937F"]
    cool = ["#8E8A80", "#858781", "#96908A"]
    p.strokes(60, (0.8, 1.8), (0.24, 0.50), t, ang=(0, 0.05), brush="wash", alpha=0.95, brk=(0.2, 0.8))
    p.strokes(58, (0.55, 1.40), (0.16, 0.34), t + cool, ang=(0, 0.06), brush="flat", brk=(0.12, 0.88), grain=0.035)
    p.strokes(44, (0.35, 1.00), (0.08, 0.18), t + cool + ["#BDA586", "#C2A88A"], ang=(0, 0.09), brush="leaf", brk=(0.10, 0.90), grain=0.03)
    p.strokes(17, (0.40, 1.10), (0.020, 0.042), ["#75634F", "#6F5E4D", "#7B6852"], ang=(0, 0.10), brush="leaf", brk=(0.0, 0.12), grain=0.03)
    p.strokes(20, (0.20, 0.65), (0.007, 0.013), ["#6D5C4D", "#76644F"], ang=(0, 0.16), brush="line", brk=(0.0, 0.15))
    p.strokes(20, (0.20, 0.55), (0.030, 0.070), ["#C9B08E", "#C4AA88"], ang=(0, 0.08), brush="leaf", brk=(0.7, 1.0), grain=0.03)
    p.strokes(20, (0.10, 0.30), (0.03, 0.07), ["#99996F", "#9C9C78"], ang=(0, 0.25), brush="leaf", brk=(0.2, 0.7), grain=0.05)
    return p.render()


def pinebark():
    """松杉树皮：竖向鳞片，一片压一片，片缝深。"""
    K = sys.modules["m4_kit"]
    p = K.Painter("TEX_M4_Woods_PineBark", (2048, 1024), (2.4, 1.2), "#8F7864", seed=62)
    t = ["#A68B74", "#9A806A", "#B2957A", "#8E7867", "#A18A78"]
    p.strokes(60, (0.6, 1.4), (0.14, 0.30), t, ang=(0, 0.04), brush="wash", alpha=0.9, brk=(0.2, 0.8))
    for k in range(4):
        p.strokes(420, (0.14, 0.34), (0.050, 0.095), ["#6B584A", "#62503F"], ang=(0, 0.10), brush="leaf", brk=(0.0, 0.2), grain=0.04)
        p.strokes(400, (0.13, 0.31), (0.040, 0.078), t + ["#BB9C80"], ang=(0, 0.10), brush="leaf", brk=(0.2, 0.95), grain=0.12)
    p.strokes(260, (0.05, 0.16), (0.010, 0.022), ["#C7AA8B", "#C0A283"], ang=(0, 0.12), brush="dry", brk=(0.75, 1.0))
    return p.render()


def birchbark():
    """白杨树皮：灰白底，横向细皮孔，散着几只黑眼斑。"""
    K = sys.modules["m4_kit"]
    p = K.Painter("TEX_M4_Woods_BirchBark", (2048, 1024), (2.4, 1.2), "#DAD5C8", seed=63)
    t = ["#E2DED2", "#D6D1C4", "#DCD8CE", "#CFCBC0", "#D9D3BE", "#C9C9C4"]
    p.strokes(80, (0.5, 1.3), (0.12, 0.30), t, ang=(0, 0.08), brush="wash", alpha=0.9, brk=(0.15, 0.85))
    p.strokes(300, (0.18, 0.50), (0.05, 0.13), t, ang=(math.pi / 2, 0.25), brush="dry", brk=(0.05, 0.95), grain=0.05)
    p.strokes(190, (0.05, 0.20), (0.006, 0.014), ["#8D877B", "#9A9486", "#7E786D"], ang=(math.pi / 2, 0.06), brush="leaf", brk=(0.0, 0.3))
    r = np.random.default_rng(9)
    k = np.stack([r.uniform(0, 2.4, 15), r.uniform(0, 1.2, 15)], 1)
    p.strokes(15, (0.16, 0.30), (0.09, 0.15), ["#A9A294"], ang=(math.pi / 2, 0.1), brush="leaf", xy=k, brk=(0.1, 0.4))
    p.strokes(15, (0.10, 0.22), (0.045, 0.080), ["#4E4841", "#575047"], ang=(math.pi / 2, 0.1), brush="leaf", xy=k, brk=(0.0, 0.1))
    return p.render()


# ============================================================================ 6) 建造与导出
def main():
    import importlib.util
    import json
    import bpy
    spec = importlib.util.spec_from_file_location("m4_kit", HERE + "/m4_kit.py")
    K = importlib.util.module_from_spec(spec)
    sys.modules["m4_kit"] = K
    spec.loader.exec_module(K)
    X = K.load("m4_export")
    args = K.argv()
    if "atlas" in args or not os.path.exists(os.path.join(WEBTEX, "TEX_M4_Woods_Leaf_id.png")):
        paint_atlas()
    fresh = "bark" in args
    K.stage(floor=None)
    coll = K.ensure_coll("AST_Woods")
    pick = next((a[6:].split(",") for a in args if a.startswith("kinds=")), None)
    M, base = {}, {}
    for key, tx, fn in (("bark", "TEX_M4_Woods_Bark", bark), ("pinebark", "TEX_M4_Woods_PineBark", pinebark), ("birch", "TEX_M4_Woods_BirchBark", birchbark)):
        c, b = K.tex(tx, fn, fresh)
        M[key], base[key] = K.mat_paint("MAT_M4_Woods_" + key, c, b, (2.4, 1.2)), K.mean_hex(c)
    leaf = bpy.data.materials.new("MAT_M4_Woods_Leaf")
    leaf["wb_web"] = json.dumps(dict(side="double"))
    for name, (fn, seed, mt, lo, hi) in SPECIES.items():
        if pick and name not in pick:
            continue
        t = Tree(name, seed)
        t.coll = coll
        got = fn(t)
        tris = []
        moss = K.tint_of("#75904A", base[mt])
        if isinstance(got, tuple):
            sk, r0, tip, kw = got
            tris = [n for _, n in wood(K, t, sk, r0, tip, [M[mt]], (K.tint_of(lo, base[mt]), K.tint_of(hi, base[mt]), moss), **kw)]
        elif got == "extra":
            for lod in (0, 1):
                g = K.Geo()
                for pc, col in t.extra:
                    g.add(pc, col, smooth=True)
                ob = g.to_object("%s_wood%s" % (name, "1" if lod else ""), coll, [M[mt]])
        elif got is not None:
            for sfx in ("", "1", "2"):
                ob = got.to_object("%s_wood%s" % (name, sfx), coll, [M[mt]])
                K.bake_occ(ob, dist=0.5, rays=24)
                tris.append(got.tris)
        n = []
        for lod in range(3):
            if len(t.cards[lod]):
                ob = t.cards[lod].to_object("%s_leaf%d" % (name, lod), coll, leaf, seed + lod)
                ob["h"], ob["r"] = float(t.h), float(t.r)
                n.append(len(t.cards[lod]))
        print("%-10s 枝干三角 %s  叶片卡 %s" % (name, tris, n), flush=True)
    X.export("woods", coll) if not pick else print("只建了部分树种，不覆盖正式资产包")


if __name__ == "__main__":
    if "bpy" in sys.modules or os.path.basename(sys.executable or "").lower().startswith("blender"):
        main()
    else:
        paint_atlas()
