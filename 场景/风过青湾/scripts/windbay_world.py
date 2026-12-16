"""《风过青湾》世界定义：地标锚点、海岸线、山体骨架、河道与高程函数。

纯 numpy 实现（河道最近点查询用 mathutils.kdtree，需在 Blender 的 Python 里运行）。
坐标约定：1 BU = 1 m，Z 向上，X 向东，Y 向北，海平面 Z = 0。
其他模块（村庄、植被、飞行碰撞）应从这里读锚点与高程，而不是各自再写一套。
"""
import math
import numpy as np

S2 = math.sqrt(2.0)
SEA_LEVEL = 0.0
CORE_HALF = 1200.0       # 可飞核心区 ±1200 m
TERRAIN_HALF = 1400.0    # 精细地形网格范围
CELL = 4.0               # 精细网格边长
OUTER_HALF = 5200.0      # 外圈低模范围
OUTER_CELL = 40.0

# 地标锚点 (x, y) 与目标高程，来自总提示词
ANCHORS = {
    "twin_peak_main": ((-860.0, 800.0), 560.0),
    "twin_peak_second": ((-560.0, 930.0), 450.0),
    "spring": ((-690.0, 620.0), 235.0),
    "valley_mouth": ((-380.0, 310.0), 95.0),
    "village_bend": ((0.0, 50.0), 28.0),
    "meadow": ((400.0, -270.0), 8.0),
    "estuary": ((760.0, -550.0), 0.0),
    "spawn": ((-210.0, 20.0), None),
    "village": ((-95.0, 25.0), 39.0),
}

SUN_TO = np.array([-0.52, -0.52, 0.68])  # 指向太阳：西南上方
SUN_TO = SUN_TO / np.linalg.norm(SUN_TO)
WIND_DIR = np.array([0.78, 0.62])        # 主风向：西南 → 东北


# ----------------------------------------------------------------------------- 基础工具
def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out(a, b, x):
    """0→1，起点处斜率不为零：用在水边，让水线在粗网格上也平顺。"""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 2


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 974711) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h ^ (h >> 16)


def perlin(x, y, seed=0):
    x0 = np.floor(x)
    y0 = np.floor(y)
    fx = x - x0
    fy = y - y0
    ix = x0.astype(np.int64)
    iy = y0.astype(np.int64)

    def g(jx, jy, dx, dy):
        a = _hash(jx, jy, seed).astype(np.float64) * (2.0 * np.pi / 4294967296.0)
        return np.cos(a) * dx + np.sin(a) * dy

    u = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    v = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    n00 = g(ix, iy, fx, fy)
    n10 = g(ix + 1, iy, fx - 1, fy)
    n01 = g(ix, iy + 1, fx, fy - 1)
    n11 = g(ix + 1, iy + 1, fx - 1, fy - 1)
    return ((n00 * (1 - u) + n10 * u) * (1 - v) + (n01 * (1 - u) + n11 * u) * v) * 1.41


def fbm(x, y, octaves=4, seed=0, lac=2.0, gain=0.5):
    s = 0.0
    a = 1.0
    f = 1.0
    norm = 0.0
    for i in range(octaves):
        s = s + a * perlin(x * f, y * f, seed + i * 17)
        norm += a
        a *= gain
        f *= lac
    return s / norm * 1.3


def ridged(x, y, octaves=4, seed=0):
    s = 0.0
    a = 1.0
    f = 1.0
    norm = 0.0
    for i in range(octaves):
        n = 1.0 - np.abs(perlin(x * f, y * f, seed + i * 31)) * 1.35
        s = s + a * np.clip(n, 0.0, 1.0) ** 2
        norm += a
        a *= 0.5
        f *= 2.05
    return s / norm


def pchip(xk, yk, x):
    """单调三次插值（Fritsch–Carlson），保证结点单调时曲线单调。"""
    xk = np.asarray(xk, float)
    yk = np.asarray(yk, float)
    h = np.diff(xk)
    dl = np.diff(yk) / h
    m = np.zeros_like(yk)
    m[0] = dl[0]
    m[-1] = dl[-1]
    for i in range(1, len(xk) - 1):
        if dl[i - 1] * dl[i] > 0:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    x = np.clip(x, xk[0], xk[-1])
    i = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2)
    t = (x - xk[i]) / h[i]
    t2 = t * t
    t3 = t2 * t
    return ((2 * t3 - 3 * t2 + 1) * yk[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
            + (-2 * t3 + 3 * t2) * yk[i + 1] + (t3 - t2) * h[i] * m[i + 1])


def bilinear(grid, xs, ys, x, y):
    """grid[iy, ix] 定义在规则坐标 xs, ys 上；在任意 x, y 处双线性取样。"""
    fx = np.clip((x - xs[0]) / (xs[1] - xs[0]), 0, len(xs) - 1.001)
    fy = np.clip((y - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1.001)
    ix = fx.astype(np.int64)
    iy = fy.astype(np.int64)
    tx = fx - ix
    ty = fy - iy
    return ((grid[iy, ix] * (1 - tx) + grid[iy, ix + 1] * tx) * (1 - ty)
            + (grid[iy + 1, ix] * (1 - tx) + grid[iy + 1, ix + 1] * tx) * ty)


# ----------------------------------------------------------------------------- 海岸与陆地大面
def to_uv(x, y):
    """u 指向海（东南），v 沿岸（东北）。"""
    return (x - y) / S2, (x + y) / S2


def _coast_terms(v):
    cape_ne = 210.0 * np.exp(-((v - 430.0) / 200.0) ** 2)
    cape_sw = 220.0 * np.exp(-((v + 400.0) / 185.0) ** 2)
    wig = 34.0 * np.sin(v / 230.0 + 0.7) + 16.0 * np.sin(v / 97.0 + 2.1)
    return cape_ne + cape_sw + wig


_EST_U, _EST_V = to_uv(*ANCHORS["estuary"][0])
_COAST_BASE = (_EST_U + 30.0) - float(_coast_terms(np.float64(_EST_V)))


def coast_u(v):
    return _COAST_BASE + _coast_terms(v)


HILLS = [  # (x, y, 高, 半径)：几片坡向不同的草甸
    (-340.0, -20.0, 36.0, 190.0),    # 村后草坡（出生坡）
    (-150.0, -520.0, 42.0, 300.0),   # 南草甸长脊
    (330.0, 330.0, 50.0, 330.0),     # 河对岸东北丘
    (820.0, 420.0, 38.0, 280.0),
    (620.0, -130.0, 14.0, 150.0),    # 草甸下游的小丘
    (-700.0, -650.0, 55.0, 420.0),
    (150.0, 850.0, 60.0, 450.0),
]


def land_base(x, y):
    u, v = to_uv(x, y)
    d = coast_u(v) - u                 # >0 为内陆方向的近似离岸距离
    dp = np.maximum(d, 0.0)
    dn = np.maximum(-d, 0.0)
    ramp = (3.0 * (1.0 - np.exp(-dp / 30.0)) + 0.022 * dp + 0.000012 * dp * dp
            + 55.0 * smoothstep(900.0, 1500.0, dp))
    ramp = np.minimum(ramp, 190.0 + 0.01 * dp)
    seabed = -(0.05 * dn + 1.6 * (1.0 - np.exp(-dn / 15.0)))
    seabed = np.maximum(seabed, -38.0)
    base = np.where(d >= 0, ramp, seabed)
    # 海崖：西南海角高、东北海角矮
    cliff = (1.0 * np.exp(-((v + 400.0) / 230.0) ** 2) + 0.36 * np.exp(-((v - 430.0) / 150.0) ** 2))
    cliff_h = 46.0 * cliff * smoothstep(1.0, 24.0, d) * (1.0 - smoothstep(140.0, 520.0, d))
    cliff_h = cliff_h * (0.82 + 0.3 * fbm(x / 90.0, y / 90.0, 2, seed=41))
    land = smoothstep(60.0, 420.0, d)
    wx = x + 70.0 * fbm(x / 260.0, y / 260.0, 2, seed=5)
    wy = y + 70.0 * fbm(x / 260.0, y / 260.0, 2, seed=9)
    hills = 0.0
    for hx, hy, hh, hr in HILLS:
        hills = hills + hh * np.exp(-(((wx - hx) ** 2 + (wy - hy) ** 2) / (hr * hr)))
    roll = (fbm(x / 430.0, y / 430.0, 4, seed=3) * 13.0 * smoothstep(80.0, 520.0, d)
            + fbm(x / 120.0, y / 120.0, 3, seed=7) * 2.6 * smoothstep(30.0, 300.0, d))
    return base + cliff_h + hills * land + roll, d


# ----------------------------------------------------------------------------- 山体骨架
def _ridge(nodes, step):
    pts = []
    for (x0, y0, h0), (x1, y1, h1) in zip(nodes[:-1], nodes[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n):
            t = i / n
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h0 + (h1 - h0) * t))
    pts.append(nodes[-1])
    return pts


_A = (-860.0, 800.0, 560.0)
_B = (-560.0, 930.0, 446.0)
RIDGES_NEAR = [
    # 主峰 → 鞍部（风口）→ 副峰
    [_A, (-800.0, 838.0, 455.0), (-735.0, 872.0, 362.0), (-700.0, 884.0, 338.0), (-650.0, 900.0, 372.0), _B],
    # 支脊一：主峰向东南，河西侧，向谷口降低
    [_A, (-830.0, 690.0, 452.0), (-790.0, 570.0, 372.0), (-700.0, 440.0, 300.0), (-590.0, 330.0, 228.0),
     (-490.0, 235.0, 170.0), (-400.0, 170.0, 122.0), (-320.0, 120.0, 84.0)],
    # 支脊二：副峰向南，河东侧
    [_B, (-520.0, 800.0, 380.0), (-490.0, 670.0, 318.0), (-410.0, 560.0, 262.0), (-310.0, 460.0, 200.0),
     (-235.0, 385.0, 150.0), (-170.0, 310.0, 104.0), (-120.0, 255.0, 72.0)],
    # 主峰背面的短脊，让峰顶可绕到背面
    [_A, (-960.0, 860.0, 440.0), (-1060.0, 960.0, 330.0), (-1130.0, 1080.0, 250.0)],
    [_A, (-930.0, 700.0, 430.0), (-1010.0, 590.0, 320.0), (-1070.0, 470.0, 230.0)],
    [_B, (-470.0, 1010.0, 360.0), (-380.0, 1090.0, 270.0), (-300.0, 1180.0, 200.0)],
]
RIDGES_FAR = [  # 核心区外接到地平线的远山，与双峰之间隔一条谷地
    [(-3100.0, -500.0, 380.0), (-2850.0, 300.0, 600.0), (-2650.0, 1100.0, 760.0), (-2250.0, 1900.0, 820.0),
     (-1600.0, 2500.0, 720.0), (-800.0, 2850.0, 640.0), (100.0, 3000.0, 500.0), (1000.0, 3050.0, 380.0),
     (1900.0, 3150.0, 300.0)],
    [(-4000.0, 400.0, 640.0), (-3700.0, 1500.0, 940.0), (-3100.0, 2600.0, 1020.0), (-2100.0, 3400.0, 900.0),
     (-900.0, 3900.0, 760.0), (500.0, 4100.0, 580.0)],
]


def mountain(xs, ys, far_only=False):
    """沿骨架取 max(H - c·dist^p)。xs, ys 为规则网格的一维坐标，返回 [ny, nx]。"""
    out = np.full((len(ys), len(xs)), -1e3)
    groups = [(RIDGES_FAR, 40.0)] if far_only else [(RIDGES_NEAR, 10.0), (RIDGES_FAR, 40.0)]
    P = 0.82
    for ridges, step in groups:
        for ri, nodes in enumerate(ridges):
            pts = np.array(_ridge(nodes, step))
            jag = 1.0 + 0.07 * fbm(pts[:, 0] / 70.0, pts[:, 1] / 70.0, 2, seed=11 + ri)
            for (px, py, ph), j in zip(pts, jag):
                hh = ph * (j if ph < 0.98 * max(n[2] for n in nodes) else 1.0)
                c = 1.25 + 0.95 * float(smoothstep(100.0, 450.0, hh))
                rad = (max(hh, 1.0) / c) ** (1.0 / P)
                i0, i1 = np.searchsorted(xs, [px - rad, px + rad])
                j0, j1 = np.searchsorted(ys, [py - rad, py + rad])
                if i1 <= i0 or j1 <= j0:
                    continue
                dx = xs[i0:i1][None, :] - px
                dy = ys[j0:j1][:, None] - py
                d2 = dx * dx + dy * dy + 1.0
                cand = hh - c * np.exp(0.5 * P * np.log(d2))
                np.maximum(out[j0:j1, i0:i1], cand, out=out[j0:j1, i0:i1])
    return out


# ----------------------------------------------------------------------------- 河道
RIVER_PTS = [
    (-690, 620), (-642, 572), (-585, 500), (-505, 440), (-432, 378), (-380, 310),
    (-312, 266), (-218, 240), (-122, 206), (-38, 140), (0, 50), (24, -26), (96, -86), (200, -122), (300, -182),
    (400, -270), (468, -350), (512, -430), (592, -490), (680, -522), (760, -550), (850, -592), (935, -650),
]
RIVER_ANCHOR_IDX = [0, 5, 10, 15, 20]
RIVER_ANCHOR_W = [235.0, 95.0, 28.0, 8.0, 0.0]
BRIDGE_BACK = 62.0   # 桥位：村边河弯锚点上游 62 m 处河谷收窄


class River:
    def __init__(self, spacing=0.5):
        p = np.array(RIVER_PTS, float)
        ext = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        segs = []
        knot_s = [0.0]
        total = 0.0
        for i in range(len(p) - 1):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            n = max(8, int(np.linalg.norm(p2 - p1) / 0.25))
            t = np.linspace(0, 1, n, endpoint=False)[:, None]
            c = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            segs.append(c)
        dense = np.vstack(segs + [p[-1][None, :]])
        ds = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
        # 结点对应的弧长
        cnt = np.cumsum([0] + [len(s) for s in segs])
        knot_s = ds[cnt[:-1]].tolist() + [ds[-1]]
        self.length = float(ds[-1])
        self.s = np.arange(0.0, self.length, spacing)
        self.xy = np.stack([np.interp(self.s, ds, dense[:, 0]), np.interp(self.s, ds, dense[:, 1])], axis=1)
        tan = np.gradient(self.xy, axis=0)
        self.tan = tan / np.linalg.norm(tan, axis=1, keepdims=True)
        self.anchor_s = [knot_s[i] for i in RIVER_ANCHOR_IDX]
        a = self.anchor_s
        s = self.s
        # 水面高程：单调插值 + 陡段做成跌水台阶，再强制不回升
        ks = a + [a[4] + 90.0, self.length + 1.0]
        kw = RIVER_ANCHOR_W + [-0.45, -0.6]
        w0 = pchip(ks, kw, s)
        slope = np.abs(np.gradient(w0, s))
        L = 38.0
        amp = 0.8 * slope * L / (2 * np.pi) * smoothstep(0.04, 0.12, slope)
        w = w0 - amp * np.sin(2 * np.pi * s / L)
        self.w = np.minimum.accumulate(w)

        def prof(vals, extra=()):
            xs_ = list(a) + [x for x, _ in extra]
            ys_ = list(vals) + [y for _, y in extra]
            o = np.argsort(xs_)
            return np.interp(s, np.array(xs_)[o], np.array(ys_)[o])

        end = self.length
        hw = prof([3.6, 5.5, 8.5, 11.0, 21.0], [(a[1] - 150, 3.8), (a[4] - 160, 14.0), (end, 46.0)])
        hw = hw * (1.0 + 0.13 * fbm(s / 55.0, s * 0 + 3.3, 2, seed=21))
        hw = hw + 6.5 * np.exp(-(s / 9.0) ** 2)                      # 山泉出水处的小潭
        self.hw = hw
        sb = a[2] - BRIDGE_BACK
        self.bridge_s = sb
        narrows = np.exp(-((s - sb) / 22.0) ** 2)
        # 河谷横剖面：水边外 sd 处允许的最高地面 = 水面 + 岸高 + k·sd + k2·sd²
        self.k = prof([0.55, 0.34, 0.14, 0.07, 0.035], [(a[1] - 180, 0.55), (a[1] + 140, 0.22), (end, 0.03)])
        self.k2 = prof([0.0050, 0.0022, 0.00045, 0.00016, 0.0001], [(a[1] + 140, 0.0009), (end, 0.0001)])
        self.k = self.k + 0.62 * narrows
        self.hw = self.hw * (1.0 - 0.22 * narrows)
        self.bank = prof([2.0, 1.8, 1.8, 1.2, 0.15], [(a[4] - 120, 0.6), (end, 0.0)])
        self.depth = prof([0.6, 0.9, 1.6, 2.2, 3.0], [(end, 4.0)])
        self.lev = 1.0 - smoothstep(a[4] - 260.0, a[4] - 40.0, s)   # 近河口不再垫高河岸
        self.ribbon_end = a[4] + 62.0
        self._kd = None

    def kd(self):
        if self._kd is None:
            from mathutils import kdtree
            kd = kdtree.KDTree(len(self.s))
            for i, (x, y) in enumerate(self.xy):
                kd.insert((x, y, 0.0), i)
            kd.balance()
            self._kd = kd
        return self._kd

    def nearest(self, x, y, max_d=760.0):
        """返回 (到中心线距离, 最近采样索引)；远处点距离记为 max_d。"""
        shp = x.shape
        xf = x.ravel()
        yf = y.ravel()
        coarse = self.xy[::120]
        dmin = np.full(xf.shape, 1e9)
        for cx, cy in coarse:
            np.minimum(dmin, np.hypot(xf - cx, yf - cy), out=dmin)
        sel = np.nonzero(dmin < max_d + 40.0)[0]
        dist = np.full(xf.shape, max_d)
        idx = np.zeros(xf.shape, np.int64)
        kd = self.kd()
        find = kd.find
        dl = []
        il = []
        for px, py in zip(xf[sel].tolist(), yf[sel].tolist()):
            _, i, d = find((px, py, 0.0))
            dl.append(d)
            il.append(i)
        dist[sel] = np.minimum(np.array(dl), max_d)
        idx[sel] = np.array(il, np.int64)
        return dist.reshape(shp), idx.reshape(shp)

    def valley_envelope(self, xs, ys, step=6.0):
        """所有河道采样的河谷剖面取下包络：连续，不会在河弯内侧或端点处出现错台。"""
        out = np.full((len(ys), len(xs)), 1e6)
        rise = np.zeros((len(ys), len(xs)))
        gorge = smoothstep(0.0008, 0.003, self.k2)     # 只有山谷段的谷壁加起伏，草甸段保持平顺
        stride = max(1, int(step / (self.s[1] - self.s[0])))
        for i in range(0, len(self.s), stride):
            k, k2 = self.k[i], self.k2[i]
            R = min(800.0, (-k + math.sqrt(k * k + 4 * k2 * 300.0)) / (2 * k2))
            px, py = self.xy[i]
            rr = R + self.hw[i] + 3.0
            i0, i1 = np.searchsorted(xs, [px - rr, px + rr])
            j0, j1 = np.searchsorted(ys, [py - rr, py + rr])
            if i1 <= i0 or j1 <= j0:
                continue
            dx = xs[i0:i1][None, :] - px
            dy = ys[j0:j1][:, None] - py
            sd = np.maximum(0.0, np.sqrt(dx * dx + dy * dy) - self.hw[i] - 3.0)
            up = k * sd + k2 * sd * sd
            cand = self.w[i] + self.bank[i] + up + 1e3 * smoothstep(0.75 * R, R, sd)
            better = cand < out[j0:j1, i0:i1]
            out[j0:j1, i0:i1][better] = cand[better]
            rise[j0:j1, i0:i1][better] = up[better] * gorge[i]
        # 谷壁起伏：离水越远起伏越大，水边为零
        X, Y = np.meshgrid(xs, ys)
        n = 0.42 * fbm(X / 85.0, Y / 85.0, 3, seed=37) + 0.2 * (ridged(X / 60.0, Y / 60.0, 2, seed=39) - 0.5)
        return out + np.minimum(rise, 260.0) * n

    def carve(self, nat, dist, idx, env):
        """在自然地形上刻出河床与河谷。返回 (地形, s=到水边的有符号距离, 该处水面高程)。"""
        w = self.w[idx]
        hw = self.hw[idx]
        s = dist - hw
        carved = smin(nat, env, 8.0)
        local = w + self.bank[idx] * ease_out(0.0, 7.0, s)
        out = np.minimum(carved, local + 1e4 * smoothstep(4.0, 10.0, s))
        lev = local - 0.35 * np.maximum(0.0, s - 8.0) - (1.0 - self.lev[idx]) * 60.0
        out = np.maximum(out, lev)
        chan = w - self.depth[idx] * ease_out(0.0, np.minimum(hw, 5.0), -s)
        chan = np.minimum(chan, nat + self.lev[idx] * 1e3)
        out = np.where(s < 0.0, chan, out)
        return out, s, w


# ----------------------------------------------------------------------------- 总高程
def build_heightfield(xs, ys, river, with_river=True, near_mountains=True):
    X, Y = np.meshgrid(xs, ys)
    base, d = land_base(X, Y)
    m = mountain(xs, ys, far_only=not near_mountains)
    rock = smoothstep(110.0, 330.0, m)
    # 岩面转折：大尺度脊沟 + 小碎面；峰顶附近收敛，保住骨架给出的剪影
    summit = smoothstep(0.0, 70.0, m.max() - m) if near_mountains else 1.0
    m = m + (ridged(X / 230.0, Y / 230.0, 3, seed=13) - 0.55) * 40.0 * rock * summit \
          + fbm(X / 110.0, Y / 110.0, 2, seed=19) * 13.0 * rock * summit \
          + fbm(X / 60.0, Y / 60.0, 3, seed=17) * 6.0 * smoothstep(90.0, 250.0, m)
    nat = smax(base, m, 34.0)
    # 村庄高台：把河弯西侧一片地压平
    (vx, vy), vh = ANCHORS["village"]
    r = np.hypot((X - vx) * 1.25, (Y - vy) * 0.85) * (1.0 + 0.22 * fbm(X / 90.0, Y / 90.0, 2, seed=29))
    tw = 1.0 - smoothstep(48.0, 135.0, r)
    nat = nat * (1 - tw) + (vh + 0.012 * (vx - X) + 0.4 * fbm(X / 40.0, Y / 40.0, 2, seed=23)) * tw
    out = {"nat": nat, "coast_d": d}
    if with_river:
        dist, idx = river.nearest(X, Y)
        h, s, w = river.carve(nat, dist, idx, river.valley_envelope(xs, ys))
        out.update(h=h, river_s=s, river_w=w, river_idx=idx)
    else:
        out.update(h=nat, river_s=np.full(nat.shape, 760.0), river_w=np.zeros(nat.shape))
    return out


def core_axes():
    n = int(round(2 * TERRAIN_HALF / CELL)) + 1
    a = np.linspace(-TERRAIN_HALF, TERRAIN_HALF, n)
    return a, a.copy()


def outer_axes():
    n = int(round(2 * OUTER_HALF / OUTER_CELL)) + 1
    a = np.linspace(-OUTER_HALF, OUTER_HALF, n)
    return a, a.copy()


def build_world():
    """生成核心与外圈高度场，并把核心边缘 60 m 压到外圈的双线性面上，避免接缝裂开。"""
    river = River()
    xs, ys = core_axes()
    core = build_heightfield(xs, ys, river, with_river=True)
    oxs, oys = outer_axes()
    outer = build_heightfield(oxs, oys, river, with_river=False)
    X, Y = np.meshgrid(xs, ys)
    coarse = bilinear(outer["h"], oxs, oys, X, Y)
    edge = TERRAIN_HALF - np.maximum(np.abs(X), np.abs(Y))
    t = 1.0 - smoothstep(0.0, 60.0, edge)
    core["h"] = core["h"] * (1 - t) + coarse * t
    return {"river": river, "xs": xs, "ys": ys, "core": core, "oxs": oxs, "oys": oys, "outer": outer}


def report(world):
    """打印锚点高程与河道检查，供验收。"""
    river = world["river"]
    xs, ys, h = world["xs"], world["ys"], world["core"]["h"]
    lines = []
    for name, ((x, y), target) in ANCHORS.items():
        z = float(bilinear(h, xs, ys, np.array([x]), np.array([y]))[0])
        lines.append(f"{name:18s} ({x:7.0f},{y:7.0f}) 地面 {z:7.1f}  目标 {target}")
    lines.append(f"地形最高点 {h.max():.1f} m")
    w = river.w
    lines.append(f"河长 {river.length:.0f} m；水面逐点差分最大值 {np.diff(w).max():.4f}（≤0 即不回升）")
    for nm, s_a in zip(["山泉", "谷口", "河弯", "草甸", "河口"], river.anchor_s):
        i = int(np.searchsorted(river.s, s_a))
        i = min(i, len(w) - 1)
        lines.append(f"  {nm}: 弧长 {s_a:6.0f}  水面 {w[i]:7.2f}  河宽 {2 * river.hw[i]:5.1f}")
    # 沿河每 5 m：河心地形须低于水面；水边外 8 m 的两岸须高于水面
    sel = np.arange(0, int(np.searchsorted(river.s, river.anchor_s[4] - 270.0)), 10)
    cx, cy = river.xy[sel, 0], river.xy[sel, 1]
    bed = bilinear(h, xs, ys, cx, cy)
    lines.append(f"  河心高于水面的采样: {(bed > w[sel] - 0.05).sum()} / {len(sel)}")
    nx, ny = -river.tan[sel, 1], river.tan[sel, 0]
    bad = 0
    for sgn in (-1, 1):
        off = river.hw[sel] + 8.0
        z = bilinear(h, xs, ys, cx + sgn * nx * off, cy + sgn * ny * off)
        bad += int((z < w[sel] + 0.2).sum())
    lines.append(f"  两岸(水边外8m)低于水面的采样: {bad} / {2 * len(sel)}")
    return "\n".join(lines)
