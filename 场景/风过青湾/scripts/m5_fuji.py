"""《风过青湾》M5 富士山及周边：地形、植被覆盖、城镇与道路布局的唯一出处。纯 numpy，不需要打开 Blender：

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 m5_fuji.py [--check 目录]

接在原地图东北侧、隔着海湾：旧地图的核心区、旧海岸线、双峰都不动，只替换外圈低模里 x≥2000 且 y≥-3720 的一角。
写出 网页预览/public/assets/fuji/：
  fuji-height.bin   2049² 的 u16 高度（6 m 一格）
  fuji-cover.bin    2048² ×4 的 u8：真实海拔 1300 m 以上是雪（0.5 为雪线）、以下是城镇；林；草原（枯黄）；沟谷
  fuji-far.bin      171² 的 u16 高度（192 m 一格），地图以外的连绵远山
  fuji-town.bin     房屋实例，每栋 6 个 f32：x, y, z, 朝向, 种类, 色调
  fuji.json         尺寸、湖、道路、机位、地点

尺度：平面 1:4、高度 1:3.6，整体逆时针转 20°，让富士山的西麓（现实里是朝雾高原的牧场）正对老村子。
地形、湖岸、主要道路、铁路、哪里有街巷，都来自 scripts/geo/ 的真实数据（Copernicus GLO-30 高程、Overture / OpenStreetMap，整理脚本 m13_geo.py）。
坐标有两套，单位都是公里、以剑峰为原点：真实 (E, N)；图上 (E', N')。东边、北边两者相同；西边和南边要给老村子的海湾让地方，
E < −4.5 往东收到约 0.68 倍，N < −9 往北收，让真实的骏河湾海岸落在图上的海岸线（COAST）上。warp / unwarp 互换，place 直接到世界坐标。
"""
import base64
import hashlib
import json
import math
import os
import pickle
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import windbay_world as W  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "网页预览", "public", "assets", "fuji")
OLD = os.path.join(os.path.dirname(HERE), "网页预览", "public", "assets")
smoothstep, smin, smax = W.smoothstep, W.smin, W.smax
POOL = ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 2))


def banded(fn):
    """大数组按行切开并行算（numpy 会放开 GIL），结果与整块算完全相同。"""
    def run(x, y, *a, **k):
        x = np.asarray(x, float)
        if x.ndim < 2 or x.shape[0] < 256:
            return fn(x, y, *a, **k)
        cut = np.linspace(0, x.shape[0], 17).astype(int)
        return np.concatenate(list(POOL.map(lambda b: fn(x[b[0]:b[1]], y[b[0]:b[1]], *a, **k), zip(cut[:-1], cut[1:]))))
    return run


fbm, ridged = banded(W.fbm), banded(W.ridged)

X0, Y0, CELL, N = 2000.0, -3720.0, 6.0, 2049          # 新区域：左下角、格距、格点数
SIZE = CELL * (N - 1)
CX, CY = 6100.0, 2300.0                                # 山顶在世界里的位置
S = 250.0                                              # 真实 1 km = 250 m
ROT = math.radians(20.0)
ZS = 0.28                                              # 真实 1 m = 0.28 m：比平面比例略拔高 1.12 倍，远看更像印象里的富士山
COS, SIN = math.cos(ROT), math.sin(ROT)
TAU = 2 * math.pi
DECK = 7.6                                             # 观景台比塔基高多少：站上去视线约在塔的第三、四层之间，塔顶高出地平线（图 1）


def world(e, n):
    """真实 (E, N) 公里 → 世界坐标米。"""
    return CX + S * (e * COS - n * SIN), CY + S * (e * SIN + n * COS)


_geo = {}


def geo():
    """真实地理底稿：高程、街巷密度、路网、湖岸、用地。"""
    if not _geo:
        d = np.load(os.path.join(HERE, "geo", "fuji_dem.npz"))
        _geo.update(json.load(open(os.path.join(HERE, "geo", "fuji_net.json"), encoding="utf-8")))
        _geo.update(dem=d["z"].astype(np.float32) / 10, urban=d["urban"].astype(np.float32) / 8, lat0=float(d["lat0"]), lon0=float(d["lon0"]), step=float(d["step"]), ustep=float(d["step"]) * int(d["urban_step"]))
    return _geo


# 真实海岸 E → N（从高程量的）；图上海岸 E' → N'（COAST 换算的）
SEA_REAL = np.array([(-16, -28.0), (-14, -27.9), (-12, -27.4), (-10, -27.3), (-8, -27.1), (-6, -26.3), (-4, -25.3), (-2, -24.9), (0, -24.4), (2, -25.2), (4, -25.9), (6, -26.6), (8, -27.5), (10, -28.8), (12, -29.2)])
SEA_MAP = np.array([(-13.0, -8.5), (-12.3, -13.0), (-11.0, -15.7), (-9.0, -18.4), (-6.2, -20.6), (-2.85, -21.9), (0.86, -22.2), (4.25, -22.3), (6.9, -23.2), (8.9, -25.2), (10.2, -28.8)])
WEST, WK, WS, SOUTH = -4.5, 0.68, 1.2, -9.0


def _bend(e1, e0):
    """南边收多少：t → t / (1 + a t) 里的 a。"""
    nm, nr = np.interp(e1, *SEA_MAP.T), np.interp(e0, *SEA_REAL.T)
    k = np.clip((SOUTH - np.minimum(nm, SOUTH - 1.5)) / (SOUTH - nr), 0.08, 1)
    return (1 / k - 1) / (SOUTH - nr)


def warp(e, n):
    """真实 (E, N) → 图上 (E', N')。"""
    e, n = np.asarray(e, float), np.asarray(n, float)
    t = np.maximum(WEST - e, 0)
    e1 = np.where(e < WEST, WEST - (WK * t + (1 - WK) * WS * (1 - np.exp(-t / WS))), e)
    u = np.maximum(SOUTH - n, 0)
    return e1, np.where(n < SOUTH, SOUTH - u / (1 + _bend(e1, e) * u), n)


def unwarp(e1, n1):
    e1, n1 = np.asarray(e1, float), np.asarray(n1, float)
    f = np.maximum(WEST - e1, 0)
    t = f / WK
    for _ in range(6):
        t = t - (WK * t + (1 - WK) * WS * (1 - np.exp(-t / WS)) - f) / (WK + (1 - WK) * np.exp(-t / WS))
    e = np.where(e1 < WEST, WEST - t, e1)
    u = np.maximum(SOUTH - n1, 0)
    return e, np.where(n1 < SOUTH, SOUTH - u / np.maximum(1 - _bend(e1, e) * u, 0.12), n1)


def place(e, n):
    """真实 (E, N) → 世界坐标。"""
    return world(*warp(e, n))


def sample(grid, step, e, n):
    """按真实 (E, N) 在经纬度网格上双线性取值。"""
    G = geo()
    i = np.clip((G["lat0"] - (G["lat"] + np.asarray(n) / 110.95)) / step, 0, grid.shape[0] - 1.001)
    j = np.clip((G["lon"] + np.asarray(e) / (111.32 * math.cos(math.radians(35.4))) - G["lon0"]) / step, 0, grid.shape[1] - 1.001)
    a, b = i.astype(int), j.astype(int)
    u, v = i - a, j - b
    return (grid[a, b] * (1 - v) + grid[a, b + 1] * v) * (1 - u) + (grid[a + 1, b] * (1 - v) + grid[a + 1, b + 1] * v) * u


def real(x, y):
    """世界坐标 → 图上 (E', N')。"""
    dx, dy = (np.asarray(x, float) - CX) / S, (np.asarray(y, float) - CY) / S
    return dx * COS + dy * SIN, -dx * SIN + dy * COS


# ============================================================================ 布局数据
LAKES = {"河口湖": ("河口湖", 831, 15), "西湖": ("西湖", 900, 72), "精进湖": ("精進湖", 900, 15), "本栖湖": ("本栖湖", 900, 121), "山中湖": ("山中湖", 980, 13)}      # 图上名: (底稿里的名, 湖面海拔, 最深处)，真实米
# 新陆地的海岸（世界坐标，陆地在左手边）。头尾接到旧海岸线上，中间让出一片海湾
COAST = [(1400, 60), (2000, 657), (2320, 1010), (2620, 1420), (2880, 1700), (3130, 1700), (3290, 1390), (3330, 930), (3260, 420), (3370, -120), (3720, -640), (4060, -1180), (4330, -1800),
         (4860, -2330), (5560, -2790), (6400, -3060), (7300, -3080), (8200, -2840), (9000, -2560), (9700, -2560), (10350, -2860), (10900, -3420), (11300, -4300), (11500, -6000), (14000, -9000), (40000, -12000), (40000, 40000), (-9000, 40000), (-9000, 9000), (1400, 5200)]
# 城镇：真实坐标轮廓、街道主方向（指向富士山的那条）、街区宽深（世界米）、栋数上限、中心
CAPES = [(3560, -330, 60, 260), (3760, -760, 58, 240), (3620, 1230, 84, 340), (3420, 780, 40, 170), (4330, -1330, 90, 330)]    # x, y, 高, 半径
TOWNS = {      # poly、core 是真实 (E, N)；made=True 的两个渔村现实里没有，直接写图上坐标
    "富士吉田": dict(poly=[(2.6, 15.0), (4.2, 15.9), (5.9, 15.3), (7.0, 15.7), (8.6, 16.6), (9.4, 15.6), (8.6, 13.6), (7.6, 11.9), (6.4, 12.5), (5.2, 12.7), (3.4, 13.4)], block=(58, 88), dense=0.94, core=(6.2, 14.4), seed=11),
    "御殿场": dict(poly=[(16.4, -2.6), (18.6, -2.2), (21.2, -3.6), (22.2, -6.2), (21.2, -9.4), (18.6, -10.8), (16.4, -9.0), (15.6, -5.4)], block=(62, 92), dense=0.90, core=(18.9, -6.6), seed=23),
    "富士市": dict(poly=[(-8.2, -22.2), (-5.6, -20.6), (-2.0, -20.2), (1.2, -20.0), (3.4, -21.4), (3.2, -23.6), (-0.6, -23.9), (-4.2, -24.6), (-7.2, -25.4)], block=(60, 84), dense=0.92, core=(-2.6, -21.9), seed=37),
    "富士宫": dict(poly=[(-12.4, -13.4), (-10.2, -13.0), (-8.0, -14.2), (-7.6, -16.8), (-9.4, -18.6), (-11.8, -17.6), (-12.8, -15.4)], block=(58, 80), dense=0.90, core=(-10.0, -15.6), seed=59),
    "河口湖畔": dict(poly=[(2.7, 16.2), (3.5, 16.5), (4.1, 16.3), (3.9, 15.5), (2.9, 15.4)], block=(50, 60), dense=0.8, core=(3.3, 15.95), seed=41),
    "松原村": dict(made=True, poly=[(-11.57, 2.13), (-10.98, 2.00), (-10.85, 1.31), (-11.16, 0.57), (-11.67, 0.33), (-12.10, 0.66), (-11.98, 1.47)], block=(46, 60), dense=0.92, core=(-11.52, 1.21), seed=47),
    "矶边村": dict(made=True, poly=[(-12.84, -2.52), (-12.25, -2.65), (-12.11, -3.34), (-12.42, -4.08), (-12.94, -4.32), (-13.37, -3.99), (-13.25, -3.18)], block=(46, 60), dense=0.92, core=(-12.79, -3.43), seed=53),
    "山中湖村": dict(poly=[(10.1, 4.2), (11.3, 4.1), (12.6, 4.5), (11.7, 5.0), (11.05, 5.7), (10.7, 6.7), (10.0, 5.6)], block=(56, 70), dense=0.92, core=(10.75, 5.0), seed=43),
    "忍野村": dict(poly=[(8.4, 11.9), (9.6, 12.3), (10.9, 11.4), (10.9, 10.2), (9.4, 9.7), (8.3, 10.5)], block=(50, 64), dense=0.86, core=(9.95, 11.35), seed=61),
}
for _t in TOWNS.values():                      # 之后一律用图上坐标
    if not _t.get("made"):
        _t["poly"] = np.stack(warp(*np.array(_t["poly"], float).T), 1).tolist()
        _t["core"] = tuple(float(v) for v in warp(*_t["core"]))
# 高原牧场 (E', N', 半径 E, 半径 N, 旋转, 强度)；演习场的枯草原用底稿里的真实范围
MOOR = [(-10.3, 4.4, 1.3, 3.2, 0.1, 0.75)]
# 保留区：别的场景占着的地。区内的高度和覆盖逐格沿用 geo/keep_<编号>.npz 里存下的原样，四周 soft 米过渡到真实地形；路、房子、景点都不进去
KEEP = {"ginzan": dict(name="银山温泉", box=(10650, 11650, 5350, 6150), soft=360)}


# ============================================================================ 小工具
@banded
def pperlin(x, y, nx, seed):
    """x 方向以 nx 为周期的 Perlin 噪声：绕山一圈接得上。"""
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    u, v = fx * fx * fx * (fx * (fx * 6 - 15) + 10), fy * fy * fy * (fy * (fy * 6 - 15) + 10)

    def g(i, j, dx, dy):
        h = (np.mod(i, nx) * 374761393 + j * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        a = ((h ^ (h >> 16)) & 0xFFFF) * (TAU / 65536.0)
        return np.cos(a) * dx + np.sin(a) * dy
    a, b = g(ix, iy, fx, fy), g(ix + 1, iy, fx - 1, fy)
    c, d = g(ix, iy + 1, fx, fy - 1), g(ix + 1, iy + 1, fx - 1, fy - 1)
    return ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v) * 1.5


def blur(a, r):
    """方框模糊三遍，近似高斯。"""
    k = 2 * r + 1
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge").cumsum(ax)
            a = (np.take(p, np.arange(k, p.shape[ax]), ax) - np.take(p, np.arange(0, p.shape[ax] - k), ax)) / k
    return a


@banded
def poly_sd(px, py, poly):
    """到多边形的带号距离，里面为正。"""
    P = np.asarray(poly, float)
    Q = np.roll(P, -1, 0)
    best, inside = np.full(px.shape, 1e18), np.zeros(px.shape, bool)
    for (ax, ay), (bx, by) in zip(P, Q):
        dx, dy = bx - ax, by - ay
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
        best = np.minimum(best, (px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2)
        if ay != by:
            inside ^= ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay) + ax)
    return np.where(inside, 1.0, -1.0) * np.sqrt(best)


def smooth_poly(P, n=6):
    """Catmull-Rom 圆滑闭合轮廓。"""
    P = np.asarray(P, float)
    a, b, c, d = np.roll(P, 1, 0), P, np.roll(P, -1, 0), np.roll(P, -2, 0)
    t = np.arange(n)[:, None, None] / n
    q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
    return q.transpose(1, 0, 2).reshape(-1, 2)


def old_outer():
    """旧外圈低模的高度（40 m 格），用来对接边界。"""
    m = json.load(open(os.path.join(OLD, "world.json"), encoding="utf-8"))
    raw = open(os.path.join(OLD, m["geometry"]), "rb").read()
    me = next(q for q in m["meshes"] if q["name"] == "TER_Outer")
    a = me["attributes"]["position"]
    q = np.frombuffer(raw, "<u2", a["count"] * 3, a["offset"]).reshape(-1, 3)
    p = np.array(me["min"]) + q * (np.array(me["max"]) - np.array(me["min"])) / 65535
    g = np.full((261, 261), -38.0)
    ix, iy = np.round((p[:, 0] + 5200) / 40).astype(int), np.round((p[:, 1] + 5200) / 40).astype(int)
    g[iy, ix] = p[:, 2]
    ax = np.linspace(-5200, 5200, 261)
    return lambda x, y: W.bilinear(g, ax, ax, np.clip(x, -5199.9, 5199.9), np.clip(y, -5199.9, 5199.9))


# ============================================================================ 地形
def ground(X, Y):
    """真实地面（世界高度，米）、街巷密度、离剑峰的图上距离与方位。高程是地表模型，带着树冠和屋顶的毛刺：平处抹匀，陡处留住沟谷和山脊。"""
    G = geo()
    E1, N1 = real(X, Y)
    E, Nn = unwarp(E1, N1)
    z = sample(G["dem"], G["step"], E, Nn) * ZS
    soft = blur(z, 1)
    gy, gx = np.gradient(soft, CELL)
    steep = np.hypot(gx, gy)
    k = smoothstep(0.10, 0.45, steep)
    z = soft * (1 - 0.7 * k) + z * 0.7 * k + fbm(X / 60, Y / 60, 3, seed=157) * 2.2 * smoothstep(0.25, 0.7, steep)
    return z, sample(G["urban"], G["ustep"], E, Nn), steep, np.hypot(E1, N1), np.mod(np.arctan2(E1, N1), TAU)


def kept(x, y, m=0.0):
    """在不在某个保留区里（往外放 m 米）。"""
    out = np.zeros(np.shape(x), bool)
    for k in KEEP.values():
        a, b, c, d = k["box"]
        out |= (x > a - m) & (x < b + m) & (y > c - m) & (y < d + m)
    return out


def keep_out(field, key, scale=1.0):
    """把保留区的旧值盖回去：field 是整张网格，key 是存下来的那一层（height 或 cover）。"""
    for tag, k in KEEP.items():
        d = np.load(os.path.join(HERE, "geo", "keep_%s.npz" % tag))
        i, j = int(d["i"]), int(d["j"])
        old = d[key].astype(np.float32) * scale
        h, w = old.shape[:2]
        x, y = X0 + (i + np.arange(w)) * CELL, Y0 + (j + np.arange(h))[:, None] * CELL
        a, b, c, e = k["box"]
        r = np.hypot(np.maximum(np.maximum(a - x, x - b), 0), np.maximum(np.maximum(c - y, y - e), 0))
        t = 1 - smoothstep(6, k["soft"], r)
        t = t.reshape(t.shape + (1,) * (old.ndim - 2))
        s = np.s_[j:j + h, i:i + w]
        field[s] = np.where(t >= 1, old, field[s] * (1 - t) + old * t).astype(field.dtype)
    return field


def zone(kind, X, Y, soft=26.0):
    """某类用地的范围（0–1，世界坐标网格）。"""
    out = np.zeros(X.shape)
    for poly in geo()["use"].get(kind, []):
        P = np.stack(place(*np.array(poly, float).T), 1)
        lo, hi = P.min(0) - soft * 2, P.max(0) + soft * 2
        j0, j1, i0, i1 = [int(np.clip(v, 0, N)) for v in ((lo[1] - Y0) / CELL, (hi[1] - Y0) / CELL + 1, (lo[0] - X0) / CELL, (hi[0] - X0) / CELL + 1)]
        if j1 > j0 and i1 > i0:
            s = np.s_[j0:j1, i0:i1]
            out[s] = np.maximum(out[s], smoothstep(-soft, soft, poly_sd(X[s], Y[s], P)))
    return out


def coast_shape(X, Y, land):
    """海岸：离海多远决定能长多高。返回高度和离岸距离。"""
    d = poly_sd(X, Y, COAST) + 34 * fbm(X / 330, Y / 330, 3, seed=161) + 9 * fbm(X / 70, Y / 70, 2, seed=163)
    dp, dn = np.maximum(d, 0), np.maximum(-d, 0)
    top = 3.0 * (1 - np.exp(-dp / 30)) + 0.040 * dp + 2.4e-4 * dp * dp
    bed = np.maximum(-(0.05 * dn + 1.6 * (1 - np.exp(-dn / 15))), -38.0)
    return np.where(d >= 0, smin(np.maximum(land, 2.0), top, 10.0), bed), d


def flatten(z, X, Y, cx, cy, half, soft, h, yaw=0.0):
    """把 (cx, cy) 一带压成平台：half 为半宽、半深，soft 为过渡宽。"""
    c, s = math.cos(yaw), math.sin(yaw)
    dx, dy = X - cx, Y - cy
    u, v = np.abs(dx * c + dy * s) - half[0], np.abs(-dx * s + dy * c) - half[1]
    d = np.hypot(np.maximum(u, 0), np.maximum(v, 0))
    w = 1 - smoothstep(0, soft, d)
    return z * (1 - w) + h * w


def ragged(e, n):
    """城镇边缘的参差，单位公里：房子沿着路往外伸，不是一条圆边。"""
    return 1.55 * fbm(e / 1.7, n / 1.7, 3, seed=191) + 0.55 * fbm(e / 0.45, n / 0.45, 2, seed=193) - 0.10


def build():
    ax = X0 + np.arange(N) * CELL
    ay = Y0 + np.arange(N) * CELL
    X, Y = np.meshgrid(ax, ay)
    E, Nn = real(X, Y)
    z, urban, steep, r0, az = ground(X, Y)
    gully = np.clip((blur(z, 6) - z) / 7.0, 0, 1) * smoothstep(12.0, 9.0, r0)
    hilly = smoothstep(0.17, 0.36, steep) * smoothstep(6.5, 9.5, r0)
    # 城镇底下压平起伏
    town, paved, cove = np.zeros_like(z), np.zeros_like(z), np.zeros_like(z)
    rag, reach = ragged(E, Nn), {}
    for name, t in TOWNS.items():
        reach[name] = poly_sd(E, Nn, smooth_poly(t["poly"])) + rag                     # 离城镇边多远（公里，里面为正），摆房子时查它
        t_in = smoothstep(-0.40, 0.20, reach[name])
        town = np.maximum(town, t_in)
        paved = np.maximum(paved, t_in * (0.56 if hamlet(name) else 1.0))      # 村子里多是土路和菜地，铺装少
        if hamlet(name):
            cove = np.maximum(cove, smoothstep(-1.5, 0.0, reach[name]))        # 村子窝在山坳里：西岸的小山到这儿让开
    z = z * (1 - 0.8 * town) + blur(z, 28) * 0.8 * town
    urban = urban * (sample(geo()["dem"], geo()["step"], *unwarp(E, Nn)) > 0.4)
    lived = smoothstep(3.0, 9.0, urban) * (1 - town)                       # 名单以外、真实有街巷的地方：抹掉屋顶的毛刺，铺装按密度给
    z = z * (1 - 0.8 * lived) + blur(z, 5) * 0.8 * lived
    paved = np.maximum(paved, 0.62 * smoothstep(5.0, 13.0, urban))
    z, shore = coast_shape(X, Y, z)
    paved, urban = paved * smoothstep(4, 22, shore), urban * smoothstep(0, 20, shore)
    capes = np.zeros_like(z)                                               # 西岸的几座小山和海角，从老海岸望过来有前后层次
    for x, y, h, r in CAPES:
        d = np.hypot(X - x, (Y - y) * 0.86) / r * (1 + 0.16 * fbm(X / 190, Y / 190, 3, seed=247))
        capes = np.maximum(capes, h * np.exp(-(d * 1.35) ** 2) * (1 + 0.10 * fbm(X / 70, Y / 70, 2, seed=249)))
    capes *= smoothstep(8, 110, shore) * (1 - cove)
    z = z + capes

    # 与旧外圈对接：左边界 900 m 内过渡到旧高度，边上完全相等
    outer = old_outer()
    side = smoothstep(0, 1, np.clip((X - X0) / (520 + 380 * smoothstep(1500, 3200, Y)), 0, 1))
    z = np.where(Y < 5200, outer(X, Y), far_height(X, Y)) * (1 - side) + z * side
    # 其余几边过渡到远山网格的高度，边上完全相等，接得上
    edge = np.minimum(np.minimum(X0 + SIZE - X, Y0 + SIZE - Y), Y - Y0)
    f = smoothstep(0, 1, np.clip(edge / 760, 0, 1))
    z = z * f + far_height(X, Y) * (1 - f)
    # 湖：岸边做缓滩，湖心下切
    lakes, wet, lake_d = [], np.zeros(z.shape, np.uint8), np.full(z.shape, 900.0)      # lake_d：离湖岸多远，湖里为负
    for i, (name, (key, level, deep)) in enumerate(LAKES.items()):
        P = lake_shape(key)
        lo, hi = P.min(0) - 1500, P.max(0) + 1500
        s = np.s_[max(0, int((lo[1] - Y0) / CELL)):int((hi[1] - Y0) / CELL) + 1, max(0, int((lo[0] - X0) / CELL)):int((hi[0] - X0) / CELL) + 1]
        d = poly_sd(X[s], Y[s], P) + 1.5 * fbm(X[s] / 40, Y[s] / 40, 2, seed=171 + i)
        lv = level * ZS
        t = np.maximum(-d, 0)                                              # 离岸多远
        bank = lv + 0.35 + 0.045 * t + 0.0040 * t * t
        k = 1 - smoothstep(24, 130, t)
        out = np.minimum(z[s], bank) * k + z[s] * (1 - k)                  # 高处削成缓滩
        out = np.maximum(out, lv + 0.35 - 0.11 * np.maximum(t - 40, 0) - 0.4 * np.maximum(t - 700, 0))    # 低处垫起来，向外慢慢落下去
        rim = smoothstep(0, 300, X[s] - X0)                                 # 边界那一条不许动，它要和旧外圈对得上
        z[s] = np.where(d > 0, lv - np.minimum(0.07 * d + 0.25, deep * ZS), out * rim + z[s] * (1 - rim))
        wet[s] = np.where(d > -14, i + 1, wet[s])
        lake_d[s] = np.minimum(lake_d[s], -d)
        lakes.append(dict(name=name, level=round(lv, 3), box=[round(float(v), 1) for v in (*(P.min(0) - 20), *(P.max(0) + 20))], shape=[[round(float(a), 1), round(float(b), 1)] for a, b in P]))

    keep_out(z, "height")
    places = pagoda_site(z, X, Y)
    return dict(X=X, Y=Y, lake_d=lake_d, E=E, N=Nn, z=z, gully=gully, r=r0, az=az, town=np.maximum(town, 0.55 * lived), paved=paved, urban=urban, hilly=hilly, army=zone("military", X, Y), golf=zone("golf", X, Y, 12), farm=zone("farm", X, Y, 14), shore=shore, wet=wet, lakes=lakes, places=places, reach=reach, capes=capes)


def lake_shape(key):
    """真实湖岸 → 世界坐标，约 9 米一个点，逆时针。"""
    P = np.stack(place(*np.array(geo()["lakes"][key], float).T), 1)
    P = np.vstack([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    t = np.linspace(0, d[-1], int(d[-1] / 9), endpoint=False)
    P = np.stack([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])], 1)
    P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
    return P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]


FAR_CELL, FAR_N, FAR_X, FAR_Y = 192.0, 171, X0 - 192.0 * 50, Y0 - 192.0 * 30     # 远山：192 m 一格，与新区域的边对齐
FAR_COAST = COAST[1:-3] + [(-26000, 40000), (-26000, -27300)]
_far = {}


def far_grid():
    """地图以外的连绵远山，只在远处当背景。"""
    if not _far:
        ax, ay = FAR_X + np.arange(FAR_N) * FAR_CELL, FAR_Y + np.arange(FAR_N) * FAR_CELL
        X, Y = np.meshgrid(ax, ay)
        d = poly_sd(X, Y, FAR_COAST) + 260 * fbm(X / 2600, Y / 2600, 3, seed=301)
        # 离富士山越远越高，最远处是一道南阿尔卑斯式的高脊
        r = np.hypot(X - CX, Y - CY)
        h = 95 + 420 * ridged(X / 3400, Y / 3400, 4, seed=303) * smoothstep(5200, 11500, r) + 90 * fbm(X / 1500, Y / 1500, 3, seed=305) + 170 * smoothstep(9000, 17000, r)
        top = 4 + 0.05 * np.maximum(d, 0) + 1.2e-4 * np.maximum(d, 0) ** 2
        z = np.where(d > 0, np.minimum(np.maximum(h, 6), top), np.maximum(0.06 * d - 2, -38))
        # 靠近旧外圈时贴到它的边缘高度，压低一点钻到它下面
        ox, oy = np.clip(X, -5200, 5200), np.clip(Y, -5200, 5200)
        q = np.hypot(X - ox, Y - oy)
        near = 1 - smoothstep(0, 1500, q)
        near = near * (1 - smoothstep(X0, X0 + 1400, X))
        z = z * (1 - near) + (old_outer()(ox, oy) - 10 * ((q < 1) & (X < X0 - 1))) * near
        _far.update(ax=ax, ay=ay, z=z)
    return _far


def far_height(X, Y):
    g = far_grid()
    return W.bilinear(g["z"], g["ax"], g["ay"], X, Y)


def resample(P, step):
    d = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    t = np.linspace(0, d[-1], max(2, int(round(d[-1] / step)) + 1))
    return np.stack([np.interp(t, d, P[:, k]) for k in range(P.shape[1])], 1)


def soften(P, rounds=2):
    """去掉小抖动，两端不动。"""
    for _ in range(rounds):
        P = np.vstack([P[:1], (P[:-2] + 2 * P[1:-1] + P[2:]) / 4, P[-1:]])
    return P


class Laid:
    """已经收下的线：每 6 米一个点，按 24 米格子存。新的线先问它：旁边有没有一条差不多平行的。"""
    def __init__(self):
        self.g, self.n = {}, 0

    def add(self, P, half):
        q = resample(P, 6.0)
        d = np.gradient(q, axis=0)
        d /= np.hypot(*d.T)[:, None] + 1e-9
        for (x, y), (u, v) in zip(q.tolist(), d.tolist()):
            self.g.setdefault((int(x // 24), int(y // 24)), []).append((x, y, u, v, half, self.n))
        self.n += 1

    def near(self, x, y, reach):
        k = int(reach // 24) + 1
        cx, cy = int(x // 24), int(y // 24)
        for i in range(cx - k, cx + k + 1):
            for j in range(cy - k, cy + k + 1):
                for q in self.g.get((i, j), ()):
                    r = math.hypot(q[0] - x, q[1] - y)
                    if r < reach:
                        yield r, q

    def beside(self, x, y, u, v, half, gap):
        return min(((r, q) for r, q in self.near(x, y, half + 12 + gap) if abs(q[2] * u + q[3] * v) > 0.80 and r < math.hypot(half + q[4] + gap, 3.1)), key=lambda c: c[0], default=None)


def tangents(P):
    d = np.gradient(P, axis=0)
    return d / (np.hypot(*d.T)[:, None] + 1e-9)


WIDE = {4: 7.6, 3: 7.4, 2: 7.0, 1: 5.6}
SCENIC = {"富士スバルライン": ("登山公路", 6.4), "富士山スカイライン": ("富士宫口登山公路", 5.8)}


TOPS = {"登山公路": (0.3946, 3.8033), "富士宫口登山公路": (0.5201, -2.7069)}      # 两条登山公路的终点，真实 (E, N)


def runs(mask):
    e = np.flatnonzero(np.diff(np.concatenate([[0], mask.astype(int), [0]])))
    return list(zip(e[::2], e[1::2]))


def network(g):
    """真实路网 → 图上的路。平面缩到 1:4 以后，双向分开的车道、并行的辅路会叠在一起，只留等级高的那条；路宽不缩。
    返回 roads（地面路）、rails（地面铁路）、decks（高架和大桥，带高度）、tunnels（洞口）。"""
    z, shore, wet, lake_d = g["z"], g["shore"], g["wet"], g["lake_d"]
    P0, st = g["places"]["pagoda"], g["places"]["steps"]
    at = lambda a, q: height_at(a, q[:, 0], q[:, 1])

    def bring(r):
        """→ 每 6 米一个点的世界坐标；第三列是桥 1 / 隧道 2，取它所在那一小段的标记，不插值。"""
        q = np.array(r["p"], float)
        P = np.stack(place(q[:, 0], q[:, 1]), 1)
        d = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
        t = np.linspace(0, d[-1], max(2, int(round(d[-1] / 6.0)) + 1))
        k = np.clip(np.searchsorted(d, t, "left"), 1, len(d) - 1)
        w = np.column_stack([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1]), np.array(r["f"], float)[k]])
        for a, b in runs(w[:, 2] > 1.4):                        # 立交下的短地道：头顶没有山，照平地画
            h = at(z, w[a:b])
            if (h - np.linspace(h[0], h[-1], b - a)).max() < 3.5 or b - a < 5:
                w[a:b, 2] = 0
        return w

    def usable(q, tag=None):
        """能不能放：图里、陆上、不碰五重塔山头、温泉、预留地。"""
        x, y = q[:, 0], q[:, 1]
        a = (x - st["top"][0]) * st["dir"][0] + (y - st["top"][1]) * st["dir"][1]
        b = -(x - st["top"][0]) * st["dir"][1] + (y - st["top"][1]) * st["dir"][0]
        ok = (x > X0 + 330) & (x < X0 + SIZE - 260) & (y > Y0 + 200) & (y < Y0 + SIZE - 260) & (at(shore, q) > 14)
        ok &= ~((a > -90) & (a < st["run"] + 34) & (np.abs(b) < 74))
        ok &= ~kept(x, y, 16)
        return ok & ~in_pads(g["pads"], x, y, 2.0 if tag != "rail" else 0.0)

    # —— 铁路 ——
    laid_rail, rails, decks, tunnels = Laid(), [], [], []
    ORDER = {"富士急行線": 0, "御殿場線": 1, "JR身延線": 2, "東海道本線": 3, "東海道新幹線": 4}
    pick = []
    for r in geo()["rails"]:
        n = r["name"] or ""
        n = "東海道本線" if n.startswith("ال") else n
        if n in ORDER:
            w = bring(r)
            pick.append((ORDER[n], -float(np.hypot(*(w[1:, :2] - w[:-1, :2]).T).sum()), n, w))
    laid_fast = Laid()
    for o, _, n, w in sorted(pick, key=lambda q: q[:2]):
        fast = n == "東海道新幹線"
        q, tun = soften(w[:, :2], 3), w[:, 2] > 1.4
        if not fast:
            q = skirt(q, g["pads"], 5.0, rail=True)
            for p in g["pads"].values():                                      # 进站：对准站内那股道
                if p["rail"]:
                    u, v = local(p, q[:, 0], q[:, 1])
                    if np.hypot(u, v).min() < 60:
                        side = 1 if u[int(np.argmax(np.hypot(u, v) * (np.hypot(u, v) < 400)))] > 0 else -1
                        goal = spot(p, u, 15.0)
                        k = (1 - smoothstep(26, 120, np.abs(u)))[:, None] * (np.hypot(u, v) < 260)[:, None]
                        q = q * (1 - k) + goal * k
                        keep = u * side > 25.5
                        near = np.hypot(u, v) < 400
                        q, tun = q[keep | ~near], tun[keep | ~near]
                        e = spot(p, 26.0 * side, 15.0)[None]
                        q, tun = (np.vstack([e, q]), np.concatenate([[False], tun])) if np.hypot(*(q[0] - e[0])) < np.hypot(*(q[-1] - e[0])) else (np.vstack([q, e]), np.concatenate([tun, [False]]))
        d = tangents(q)
        book = laid_fast if fast else laid_rail
        free = np.array([book.beside(x, y, u, v, 2.4, 3.0) is None for (x, y), (u, v) in zip(q, d)]) & usable(q, "rail") & ~tun
        for i, j in runs(free):
            if j - i < 14:
                continue
            seg = q[i:j]
            for end, k, inner in ((0, i, min(i + 1, len(q) - 1)), (1, j - 1, max(j - 2, 0))):
                if (k > 0 and end == 0 and tun[k - 1]) or (k < len(q) - 1 and end == 1 and tun[k + 1]):
                    v = q[k] - q[inner]
                    tunnels.append([*q[k], math.atan2(v[1], v[0]), 9.0 if fast else 5.2])
            book.add(seg, 2.4)
            (decks if fast else rails).append(dict(name=n, w=11.0 if fast else 3.4, kind="shinkansen" if fast else "rail", q=seg))

    # —— 公路 ——
    laid, roads = Laid(), []
    for name, t in TOWNS.items():                                           # 城里正对富士山的主街先占位置
        if not hamlet(name):
            m = main_street(name, g)
            laid.add(m, 5.5)
    todo = []
    for r in geo()["roads"]:
        w = bring(r)
        L = float(np.hypot(*(w[1:, :2] - w[:-1, :2]).T).sum())
        scenic = next((v for k, v in SCENIC.items() if r["name"] and k in r["name"]), None)
        if L > 24 and not (r.get("link") and r["k"] != 5):
            todo.append((0 if scenic else 6 - r["k"], -L, r, w, scenic))
    laid_high = Laid()
    for rank, _, r, w, scenic in sorted(todo, key=lambda q: q[:2]):
        high = r["k"] == 5
        if high and r.get("link"):
            continue
        wd = 10.4 if high else scenic[1] if scenic else WIDE[r["k"]]
        q, f = soften(w[:, :2], 2), w[:, 2]
        if not high:                                                         # 贴着铁轨或水边的路往外让：图上缩窄了，路宽没有缩
            for _ in range(5):
                push = np.zeros_like(q)
                d = tangents(q)
                for i, ((x, y), (u, v)) in enumerate(zip(q, d)):
                    hit = laid_rail.beside(x, y, u, v, wd / 2, 2.2)
                    if hit:
                        need = wd / 2 + hit[1][4] + 2.4 - abs((x - hit[1][0]) * -v + (y - hit[1][1]) * u)
                        side = (x - hit[1][0]) * -v + (y - hit[1][1]) * u
                        push[i] = np.array([-v, u]) * (1 if side >= 0 else -1) * max(need, 0) * 0.6
                k = at(lake_d, q)
                e = 6.0
                gx, gy = at(lake_d, q + [e, 0]) - at(lake_d, q - [e, 0]), at(lake_d, q + [0, e]) - at(lake_d, q - [0, e])
                m = np.hypot(gx, gy) + 1e-6
                close = np.clip(wd / 2 + 6.5 - k, 0, 40) * (k > -46) * (f < 0.5)
                push += np.stack([gx / m, gy / m], 1) * (close * 0.7)[:, None]
                if not push.any():
                    break
                push = soften(np.vstack([push[:1], push, push[-1:]]), 2)[1:-1]
                q = soften(q + push, 1)
        q = skirt(q, g["pads"], wd / 2 + 3.5)
        d, tun = tangents(q), f > 1.4
        over = at(lake_d, q) < 2.0
        book = laid_high if high else laid
        gap = 5.0 if high else 2.4
        free = usable(q) & ~tun
        busy = [None] * len(q)
        for i in np.flatnonzero(free):
            busy[i] = book.beside(*q[i], *d[i], wd / 2, gap)
            free[i] = busy[i] is None
        for i, j in runs(free):                                               # 只隔一两个点的断口补上
            pass
        for i, j in runs(free):
            seg = q[i:j]
            head, tail = [], []
            for end, k in ((0, i), (1, j - 1)):
                nb = k - 1 if end == 0 else k + 1
                inside = 0 <= nb < len(q)
                if inside and tun[nb]:
                    v = q[k] - q[k + 1 if end == 0 else k - 1] if j - i > 1 else d[k]
                    tunnels.append([*q[k], math.atan2(v[1], v[0]), wd])
                    continue
                if high:
                    continue
                hit = busy[nb] if inside and busy[nb] else min(((r_, c) for r_, c in laid.near(*q[k], 17.0)), key=lambda c: c[0], default=None) if not inside else None
                if hit and hit[0] > 0.5:                                       # 接到已有的路中线上，成一个路口
                    (head if end == 0 else tail).append(hit[1][:2])
            seg = np.vstack([x for x in (np.array(head).reshape(-1, 2), seg, np.array(tail).reshape(-1, 2)) if len(x)])
            L = float(np.hypot(*(seg[1:] - seg[:-1]).T).sum())
            if L < (170 if high else 26 if head and tail else 52):
                continue
            book.add(seg, wd / 2)
            if high:
                decks.append(dict(name=r["name"] or "高速道路", w=wd, kind="motorway", q=seg))
                continue
            name = scenic[0] if scenic else ("国道%s号" % r["ref"].split(";")[0] if r["ref"] and r["k"] == 4 and r["ref"].split(";")[0].isdigit() else r["name"] or "县道")
            wet_run = [c for c in runs(at(lake_d, seg) < 1.0) if (c[1] - c[0]) * 6 > 90]
            if wet_run:                                                         # 跨湖的长桥（河口湖大橋）：中间一段抬起来单独做
                a, b = wet_run[0][0], wet_run[-1][1]
                a, b = max(a - 3, 1), min(b + 3, len(seg) - 1)
                line = np.array([seg[a], seg[b - 1]])
                decks.append(dict(name="河口湖大橋", w=9.4, kind="bridge", q=resample(line, 6.0)))
                for part in (seg[:a + 1], seg[b - 1:]):
                    if len(part) > 3:
                        roads.append(dict(town=name, w=wd, main=False, k=r["k"], q=part))
                continue
            roads.append(dict(town=name, w=wd, main=False, k=r["k"], q=seg))
    for road, top in TOPS.items():                               # 登山公路：到五合目的那一段排在最前，终点就是停车场
        mine = [r for r in roads if r["town"] == road]
        e = np.array(place(*top))
        best = min(mine, key=lambda r: min(np.hypot(*(r["q"][0] - e)), np.hypot(*(r["q"][-1] - e))))
        if np.hypot(*(best["q"][0] - e)) < np.hypot(*(best["q"][-1] - e)):
            best["q"] = best["q"][::-1]
        roads.remove(best)
        roads.insert(0, best)
    return dict(roads=roads, rails=rails, decks=decks, tunnels=tunnels, laid=laid, laid_rail=laid_rail)


def main_street(name, g=None):
    """城里正对富士山的那条主街：从城心往两头，到城边为止。"""
    t = TOWNS[name]
    c = np.array(world(*t["core"]))
    f = np.array([CX, CY]) - c
    f /= np.hypot(*f)
    P = np.array([world(e, n) for e, n in smooth_poly(t["poly"])])
    u = np.arange(-900, 900, 12.0)
    q = c + np.outer(u, f)
    d = poly_sd(q[:, 0][None], q[:, 1][None], P)[0]
    i = int(np.argmin(np.abs(u)))
    a = b = i
    while a > 0 and d[a - 1] > -6:
        a -= 1
    while b < len(u) - 1 and d[b + 1] > -6:
        b += 1
    return q[a:b + 1]


def grade(z, net):
    """给地面上的路和铁路削出路基。先沿走向抹匀，再把两侧几米压平、外面收成坡；全网来回做三遍，路口两边的高度就对得上。"""
    lines = [(r["q"], r["w"], 5 if r["w"] < 6.9 else 7) for r in net["roads"]] + [(r["q"], 5.0, 12) for r in net["rails"]]
    lines = [(resample(q, 3.0), w, k) for q, w, k in lines]
    for turn in range(3):
        best, level, half = np.full(z.shape, 1e9, np.float32), np.zeros(z.shape, np.float32), np.zeros(z.shape, np.float32)
        for q, w, k in lines:
            h = height_at(z, q[:, 0], q[:, 1])
            k = min(k, max(1, len(h) // 3))
            for _ in range(2):
                h = np.convolve(np.pad(h, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
            i, j = ((q[:, 0] - X0) / CELL).astype(int), ((q[:, 1] - Y0) / CELL).astype(int)
            for di in range(-3, 5):                                             # 一条线的所有点一起往周围 8×8 格写，留最近的
                for dj in range(-3, 5):
                    a, b = np.clip(i + di, 0, N - 1), np.clip(j + dj, 0, N - 1)
                    d = np.hypot(X0 + a * CELL - q[:, 0], Y0 + b * CELL - q[:, 1]).astype(np.float32) - w / 2
                    o = np.argsort(-d, kind="stable")
                    a, b, d, v = a[o], b[o], d[o], h[o]
                    m = d < best[b, a]
                    best[b[m], a[m]], level[b[m], a[m]] = d[m], v[m]
        flat = 1 - smoothstep(4.2, 13.5, best)
        z[:] = z * (1 - flat) + level * flat
    return z


def climb(ground, step, limit):
    """高架的坡度限制：从两头各扫一遍，压到不超过 limit。"""
    h = ground.copy()
    for i in range(1, len(h)):
        h[i] = min(h[i], h[i - 1] + limit * step)
    for i in range(len(h) - 2, -1, -1):
        h[i] = min(h[i], h[i + 1] + limit * step)
    return h


def raise_decks(z, net):
    """高架和大桥的桥面高度；桥面比地低的地方把山切开。"""
    out = []
    X, Y = X0 + np.arange(N) * CELL, Y0 + np.arange(N) * CELL
    low = {}                                                      # 底下穿过的公路、铁路，按 24 米格子
    for r, need in [(r, 6.6) for r in net["roads"]] + [(r, 7.4) for r in net["rails"]]:
        for x, y in resample(r["q"], 5.0):
            low.setdefault((int(x // 24), int(y // 24)), []).append((x, y, need, r["w"] / 2))
    for d in sorted(net["decks"], key=lambda q: q["kind"] == "shinkansen"):      # 新干线最后排，从高速上面跨过去
        q = resample(d["q"], 6.0)
        h = height_at(z, q[:, 0], q[:, 1])
        n = len(q)
        if d["kind"] == "bridge":
            t = np.linspace(0, 1, n)
            v = h[0] * (1 - t) + h[-1] * t + 0.12 + 8.6 * np.sin(np.pi * t) ** 1.35 * smoothstep(0, 0.08, t) * smoothstep(1, 0.92, t)
        else:
            pad = np.pad(h, 7, mode="edge")
            v = np.max([pad[i:i + n] for i in range(15)], 0) + (7.4 if d["kind"] == "motorway" else 8.6)
            v = climb(v, 6.0, 0.055 if d["kind"] == "motorway" else 0.03)
            for _ in range(3):
                v = np.convolve(np.pad(v, 9, mode="edge"), np.ones(19) / 19, "valid")
            must = np.full(n, -1e9)                                              # 跨过别的路时最低要多高：公路上留 4.7 米净空，先排好的高架上留 6.8 米
            for i, (x, y) in enumerate(q):
                a, b = int(x // 24), int(y // 24)
                for u in (-1, 0, 1):
                    for w in (-1, 0, 1):
                        for rx, ry, need, half in low.get((a + u, b + w), ()):
                            if math.hypot(rx - x, ry - y) < d["w"] / 2 + half + 1:
                                must[i] = max(must[i], float(height_at(z, rx, ry)) + need)
            for e in out:
                P = np.array(e["p"])
                if e["kind"] == "bridge" or P[:, 0].max() < q[:, 0].min() - 30 or P[:, 0].min() > q[:, 0].max() + 30 or P[:, 1].max() < q[:, 1].min() - 30 or P[:, 1].min() > q[:, 1].max() + 30:
                    continue
                for i, (x, y) in enumerate(q):
                    r = np.hypot(P[:, 0] - x, P[:, 1] - y)
                    k = int(r.argmin())
                    if r[k] < d["w"] / 2 + e["w"] / 2 + 2:
                        must[i] = max(must[i], P[k, 2] + 7.4)
            slope = 0.05 if d["kind"] == "motorway" else 0.035
            for i in range(1, n):
                must[i] = max(must[i], must[i - 1] - slope * 6)
            for i in range(n - 2, -1, -1):
                must[i] = max(must[i], must[i + 1] - slope * 6)
            v = np.maximum(v, must)
            for (x, y), k in zip(q, v):                                          # 路堑
                i, j = int((x - X0) / CELL), int((y - Y0) / CELL)
                s = np.s_[max(j - 5, 0):j + 7, max(i - 5, 0):i + 7]
                r = np.hypot(X[s[1]] - x, (Y[s[0]] - y)[:, None])
                z[s] = np.minimum(z[s], k - 0.9 + np.maximum(r - d["w"] / 2 - 3.5, 0) * 0.9)
        out.append(dict(name=d["name"], kind=d["kind"], w=d["w"], p=np.column_stack([np.round(q, 1), np.round(v, 2)]).tolist()))
    return out


def pagoda_site(z, X, Y):
    """新仓山：塔的平台、塔后高处的观景台、往城里下去的石阶通道、山脚的停车场。富士山在正南略偏西。
    平台铺地、挡土墙、观景台面都建在 m5_pagoda.py 的 pagoda_ground 里：地形格子 6 米一格，立不起竖直的墙，
    这里只保证地形藏在它们底下——塔平台往后平到 a=−16，观景台的地形从 a=−21 才开始，中间那段坡由墙和台面盖住。"""
    px, py = world(6.72, 15.95)
    dx, dy = CX - px, CY - py
    yaw = math.atan2(dy, dx) + math.pi / 2                    # 塔正面（-Y）朝富士山
    f = np.array([dx, dy]) / math.hypot(dx, dy)               # 朝富士山的方向
    s = np.array([-f[1], f[0]])                               # 左手边（东）
    at = lambda a, b: (px + f[0] * a + s[0] * b, py + f[1] * a + s[1] * b)
    h = lambda x, y: float(z[int(round((y - Y0) / CELL)), int(round((x - X0) / CELL))])
    city = h(*at(330, 20))                                    # 山下城里的地面
    base = round(city + 44.0, 2)                              # 塔基比城里高 44 m，近四百级石阶才有得爬
    deck = at(-17.0, 8.4)                                     # 观景台：塔后偏东，比塔基高 7.6 m
    # 先把整个山头垫起来：背后靠着山脊，朝城里的一面是陡坡
    a, b = (X - px) * f[0] + (Y - py) * f[1], (X - px) * s[0] + (Y - py) * s[1]
    knoll = base + DECK - 0.62 * np.maximum(a + 14, 0) - 0.30 * np.maximum(np.abs(b) - 46, 0) - 0.0011 * np.maximum(np.abs(b) - 30, 0) ** 2 + 2.2 * fbm(X / 38, Y / 38, 2, seed=187)
    z[:] = smax(z, np.where(a > -260, knoll, -1e3), 5)
    z[:] = flatten(z, X, Y, *at(-26, 6), (34, 16), 40, base + DECK, yaw)
    z[:] = flatten(z, X, Y, *at(-2, 0), (15, 14), 9, base, yaw)
    z[:] = flatten(z, X, Y, *at(-4, 22), (14, 12), 10, base, yaw)                    # 拜殿前的平台，前沿正好是石阶顶
    z[:] = flatten(z, X, Y, *at(-31.5, 10), (40, 10.5), 4, base + DECK, yaw)                   # 观景台最后压
    # 石阶：从平台东侧往南下山，坡度 0.47，一直通到城边
    p0 = np.array(at(9, 22))
    run = round((base - city - 1.0) / 0.47, 1)
    low = base - run * 0.47
    t = np.clip(((X - p0[0]) * f[0] + (Y - p0[1]) * f[1]) / run, 0, 1)
    q = np.hypot(X - p0[0] - f[0] * run * t, Y - p0[1] - f[1] * run * t)
    w = 1 - smoothstep(6, 30, q)
    z[:] = z * (1 - w) + (base + (low - base) * t) * w
    # 山脚：石阶下来是停车场，再接一段路进城（路在 towns 里接）
    lot = at(9 + run + 21.5, 6.3)
    level = round(h(*lot), 2)
    z[:] = flatten(z, X, Y, *lot, (14.5, 10), 8, level, yaw)
    z[:] = flatten(z, X, Y, *at(9 + run + 17, 22), (4, 16), 8, level, yaw)
    return dict(parking=dict(x=round(lot[0], 2), y=round(lot[1], 2), z=level, yaw=round(yaw, 4)), pagoda=dict(x=round(px, 2), y=round(py, 2), z=base, yaw=round(yaw, 4)), deck=dict(x=round(deck[0], 2), y=round(deck[1], 2), z=round(base + DECK, 2)),
                steps=dict(top=[round(float(v), 2) for v in p0], dir=[round(float(v), 5) for v in f], run=run, z0=base, z1=round(low, 2)))


# ============================================================================ 景点场地
# 模型是 scripts/m13_*.py 建的，1:1；这里只给位置、朝向，把地压平或挖低。box 是场地范围（x0, x1, y0, y1），正面 −Y。
# face：+1 是 +Y 朝富士山（人往山的方向走进去），−1 是 −Y 朝富士山；shore 是湖边的场地，−Y 边贴着水；rail 是车站，顺着铁路的尽头摆
SIGHTS = {
    "kstation": dict(name="河口湖駅", rail="富士急行線", at=(3.73, 15.27), box=(-26, 26, -24, 30)),
    "yuen": dict(name="青湾ゆうえんち", xy=(6056.0, 5978.0), face=-1, turn=-0.12, box=(-95, 95, -70, 70)),
    "sengen_n": dict(name="北口本宮冨士浅間神社", at=(5.89, 12.23), face=1, box=(-34, 34, -75, 55)),
    "oshino": dict(name="忍野八海", at=(9.45, 10.97), face=1, box=(-42, 42, -36, 36), dig=3.2),
    "oishi": dict(name="大石公園", shore=("河口湖", 5000.0), box=(-46, 46, -20, 24)),
    "shiraito": dict(name="白糸ノ滝", at=(-12.7, -5.3), face=1, box=(-55, 55, -40, 30), fall=20.0),
    "sengen_s": dict(name="富士山本宮浅間大社", at=(-10.66, -14.77), face=1, box=(-36, 36, -55, 45)),
    "hyoketsu": dict(name="鳴沢氷穴", at=(-4.2, 12.6), face=1, box=(-22, 22, -20, 24), dig=7.6),
    "onsen": dict(name="青湾荘", shore=("河口湖", 5323.0), box=(-29, 29, -24, 47), own=True),       # 地基由 onsen_site 做，这里只占地方
}


def shore_at(lake, x):
    """北岸在 x 处的岸点和朝湖的方向（取两边各 40 米的走向）。"""
    P = np.array(lake["shape"])
    Q = np.roll(P, -1, 0)
    def top(v):
        return max(a[1] + (b[1] - a[1]) * (v - a[0]) / (b[0] - a[0]) for a, b in zip(P, Q) if (a[0] - v) * (b[0] - v) <= 0 and a[0] != b[0])
    d = np.array([80.0, top(x + 40) - top(x - 40)])
    d /= np.hypot(*d)
    return np.array([x, top(x)]), np.array([d[1], -d[0]])


def pads_of(g):
    out = {}
    for tag, t in SIGHTS.items():
        b = t["box"]
        if "shore" in t:
            lake = next(l for l in g["lakes"] if l["name"] == t["shore"][0])
            e, out_ = shore_at(lake, t["shore"][1])
            fuji = np.array([CX, CY]) - e
            fuji /= np.hypot(*fuji)
            f = out_ * 0.6 + fuji * 0.4
            f /= np.hypot(*f)
            if tag == "onsen":
                f = fuji
            c, yaw = e + f * (b[2] + (0.0 if tag != "onsen" else 2.7)), math.atan2(f[1], f[0]) + math.pi / 2
        elif "rail" in t:                                                      # 线路尽头那一段拉直，站台顺着它
            w = min((np.stack(place(*np.array(r["p"], float).T), 1) for r in geo()["rails"] if r["name"] == t["rail"]), key=lambda q: min(np.hypot(*(q[0] - place(*t["at"]))), np.hypot(*(q[-1] - place(*t["at"])))))
            if np.hypot(*(w[0] - place(*t["at"]))) > np.hypot(*(w[-1] - place(*t["at"]))):
                w = w[::-1]
            w = resample(w, 4.0)
            d = w[24] - w[2]
            d /= np.hypot(*d)
            left = np.array([-d[1], d[0]])
            flip = left @ (np.array([CX, CY]) - w[0]) < 0                       # +Y（站台那侧）朝富士山
            x = -d if flip else d
            y = np.array([-x[1], x[0]])
            c, yaw = w[0] + d * 27 - y * 15, math.atan2(x[1], x[0])
        else:
            c = np.array(t["xy"] if "xy" in t else place(*t["at"]), float)
            f = np.array([CX, CY]) - c
            yaw = math.atan2(f[1], f[0]) - math.pi / 2 * t["face"] + t.get("turn", 0)
        yaw = (yaw + math.pi) % TAU - math.pi
        out[tag] = dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), yaw=round(yaw, 4), box=b, shore="shore" in t, rail="rail" in t)
    return out


def local(p, x, y):
    c, n = math.cos(p["yaw"]), math.sin(p["yaw"])
    return (x - p["x"]) * c + (y - p["y"]) * n, -(x - p["x"]) * n + (y - p["y"]) * c


def spot(p, u, v):
    c, n = math.cos(p["yaw"]), math.sin(p["yaw"])
    return np.stack([p["x"] + np.asarray(u) * c - np.asarray(v) * n, p["y"] + np.asarray(u) * n + np.asarray(v) * c], -1)


def in_pads(pads, x, y, m=0.0):
    out = np.zeros(np.shape(x), bool)
    for p in pads.values():
        u, v = local(p, x, y)
        b = p["box"]
        out |= (u > b[0] - m) & (u < b[1] + m) & (v > b[2] - m) & (v < b[3] + m)
    return out


def skirt(q, pads, m, deep=36.0, rail=False):
    """路擦着场地边过去的，往外绕；穿得太深的不管，后面会断开。"""
    q = q.copy()
    for p in pads.values():
        if rail and p["rail"]:
            continue
        b = p["box"]
        for _ in range(3):
            u, v = local(p, q[:, 0], q[:, 1])
            e = np.stack([u - b[0] + m, b[1] + m - u, np.full(len(u), 1e3) if p["shore"] else v - b[2] + m, b[3] + m - v], 1)
            w, k = e.min(1), e.argmin(1)
            hit = (w > 0) & (w < deep if not p["shore"] else w < 70)
            if not hit.any():
                break
            u = u + np.where(hit & (k == 0), -w, 0) + np.where(hit & (k == 1), w, 0)
            v = v + np.where(hit & (k == 2), -w, 0) + np.where(hit & (k == 3), w, 0)
            q = np.where(hit[:, None], spot(p, u, v), q)
            q = soften(q, 2)
    return q


def planted(tag, p):
    """景点资产包里的 MARK_tree（种树的点）、MARK_folk（站人的点）→ 世界坐标。包还没建好就先空着。"""
    f = os.path.join(OLD, "m4", tag + ".json")
    if not os.path.exists(f):
        return {}
    trees, folk = [], []
    doc = json.load(open(f, encoding="utf-8"))
    tall = [c for c in doc.get("cols", []) if c["c"][2] + c["h"][2] > 2.6 and max(c["h"][:2]) > 0.6]      # 比人高的房子、鸟居、塔架

    def room(x, y):                                                              # 离最近的房子多远
        best = 99.0
        for c in tall:
            a, dx, dy = c.get("yaw", 0.0), x - c["c"][0], y - c["c"][1]
            u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
            best = min(best, math.hypot(max(abs(u) - c["h"][0], 0), max(abs(v) - c["h"][1], 0)))
        return best
    wide = dict(oak=0.62, linden=0.42, birch=0.25, larch=0.28, sakura=0.62, spruce=0.20)      # 树冠半径和树高的比
    for m in doc.get("marks", []):
        if m["kind"] in ("tree", "folk"):
            x, y = (round(float(v), 2) for v in spot(p, m["p"][0], m["p"][1]))
            z = round(p["z"] + m["p"][2], 2)
            if m["kind"] == "tree":
                kind, h = m["props"].get("kind", "oak"), float(m["props"].get("h", 10))
                if not (kind == "spruce" and h > 20):                            # 参道杉的树冠在屋顶以上，不用让
                    h = min(h, max(3.6, (room(m["p"][0], m["p"][1]) + 0.5) / wide.get(kind, 0.6)))
                trees.append([x, y, z, kind, round(h, 1)])
            else:
                folk.append([x, y, z, round(float(p["yaw"] + m["yaw"] - math.pi / 2), 3)])
    return dict(trees=trees, folk=folk, **lawn(tag, p["box"]))


def lawn(tag, b):
    """景点里哪些地方是草坪：半米一格的位图，网页的草只长在这些格子上。场地自带地面的（dig、fall）另给两米一格的草面高度。
    有铺地、墙、柱、屋檐、石头盖着的不算；花草灌木不挡。"""
    f = os.path.join(OLD, "m4", tag + ".json")
    if not os.path.exists(f):
        return {}
    d, raw = json.load(open(f, encoding="utf-8")), open(os.path.join(OLD, "m4", tag + ".bin"), "rb").read()
    own = bool({**SIGHTS, **LATE}[tag].get("dig") or SIGHTS.get(tag, {}).get("fall"))
    nu, nv = int((b[1] - b[0]) * 2), int((b[3] - b[2]) * 2)
    green, solid = np.full((nv, nu), -1e3), np.zeros((nv, nu), bool)
    rng = np.random.default_rng(5)
    for o in d["objects"]:
        if o["name"].startswith(("CLUMP_", "GONDOLA", "CAR", "FISH_", "SNOW_")):
            continue
        M = np.array(o["matrix"], float).reshape(4, 4).T
        for p in o["parts"]:
            mat = p["mat"].lower()
            if mat.endswith(("plant", "leaf")):
                continue
            q = np.frombuffer(raw, "<u2", p["v"] * 3, p["position"]).reshape(-1, 3) / 65535.0
            V = np.array(p["min"]) + q * (np.array(p["max"]) - np.array(p["min"]))
            V = V @ M[:3, :3].T + M[:3, 3]
            I = np.frombuffer(raw, {"u16": "<u2", "u32": "<u4"}[p["it"]], p["n"], p["index"]).reshape(-1, 3)
            A, B, C = V[I[:, 0]], V[I[:, 1]], V[I[:, 2]]
            n = np.clip(np.ceil(0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1) / 0.05), 1, 60000).astype(int)
            k = np.repeat(np.arange(len(I)), n)
            r = np.sqrt(rng.random(len(k)))[:, None]
            s = rng.random(len(k))[:, None]
            Q = A[k] * (1 - r) + B[k] * (r * (1 - s)) + C[k] * (r * s)
            i, j = ((Q[:, 0] - b[0]) * 2).astype(int), ((Q[:, 1] - b[2]) * 2).astype(int)
            m = (i >= 0) & (j >= 0) & (i < nu) & (j < nv)
            i, j, h = i[m], j[m], Q[m, 2]
            if "grass" in mat or "lawn" in mat:
                np.maximum.at(green, (j, i), h)
            else:
                m = (h > (-1e3 if own else -0.03)) & (h < (1e3 if own else 3.0))      # 过山车轨道底下照样长草
                np.logical_or.at(solid, (j[m], i[m]), True) if not own else np.maximum.at(hard := _hard.setdefault(tag, np.full((nv, nu), -1e3)), (j, i), h)
    if own:
        solid = _hard.pop(tag, np.full((nv, nu), -1e3)) > green - 0.12
    free = (green > -900) & ~solid if own else ~solid
    pad = np.pad(free, 1, constant_values=False)                                 # 往里收半格，草不压到铺地的边
    free &= pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    out = dict(nu=nu, nv=nv, bits=base64.b64encode(np.packbits(free.ravel(), bitorder="little").tobytes()).decode())
    if own:
        g = np.where(green > -900, green, np.nan)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            c = np.nanmean(np.stack([g[a::4, e::4][:nv // 4, :nu // 4] for a in range(4) for e in range(4)]), 0)
        out["z"] = [None if np.isnan(v) else round(float(v), 2) for v in c.ravel()]
    return dict(lawn=out)


_hard = {}


def rim(tag, b):
    """模型地面在场地边上有多高：从资产包能站的面里取靠边 5 米的点，沿四边每 3 米一个值。返回 (周长里程 → 高) 的函数。"""
    f = os.path.join(OLD, "m4", tag + ".json")
    if not os.path.exists(f):
        return None
    P = np.concatenate([np.array(w["tri"], float).reshape(-1, 3) for w in json.load(open(f, encoding="utf-8")).get("walks", [])] or [np.zeros((0, 3))])
    d = np.min([P[:, 0] - b[0], b[1] - P[:, 0], P[:, 1] - b[2], b[3] - P[:, 1]], 0)
    P = P[(d < 5.0) & (d > -1.0)]
    if len(P) < 12:
        return None
    W, H = b[1] - b[0], b[3] - b[2]

    def along(u, v):                                                         # 点投到最近的边上，换成周长里程
        u, v = np.clip(u, b[0], b[1]), np.clip(v, b[2], b[3])
        e = np.stack([v - b[2], b[1] - u, b[3] - v, u - b[0]])
        k = e.argmin(0)
        return np.choose(k, [u - b[0], W + v - b[2], W + H + b[1] - u, 2 * W + H + b[3] - v])
    s, L = along(P[:, 0], P[:, 1]), 2 * (W + H)
    t = np.arange(0, L, 3.0)
    h = np.array([np.median(P[np.argsort(np.abs((s - q + L / 2) % L - L / 2))[:7], 2]) for q in t])
    h = (np.roll(h, 1) + 2 * h + np.roll(h, -1)) / 4
    return lambda u, v: np.interp(along(u, v), np.r_[t, L], np.r_[h, h[0]])


def sight_ground(z, X, Y, pads):
    """压平场地。dig：地面由模型自己铺，地形藏到下面去；fall：瀑布，前面挖成谷、后面垫成台。"""
    for tag, p in pads.items():
        t, b = SIGHTS[tag], p["box"]
        if t.get("own"):
            continue
        u, v = local(p, X, Y)
        inside = (u > b[0]) & (u < b[1]) & (v > b[2]) & (v < b[3])
        level = float(z[inside].mean())
        out = np.hypot(np.maximum(np.maximum(b[0] - u, u - b[1]), 0), np.maximum(np.maximum(b[2] - v, v - b[3]), 0))
        if p["shore"]:
            level = next(l["level"] for l in _lakes if l["name"] == t["shore"][0]) + 1.15
            k = (1 - smoothstep(4, 26, out)) * (v > b[2] - 1.0)
            z[:] = z * (1 - k) + level * k
        elif t.get("fall"):
            level -= 13.0                                                       # 潭面比四周低十几米：前面是切下去的谷，后面是台地
            back, edge = level + t["fall"] - 0.5, rim(tag, b)
            goal = level - 3.0 + (back - level + 3.0) * smoothstep(15.5, 26.5, v + 0.0055 * u * u * (np.abs(u) < 75))
            if edge:                                                            # 场地外面贴着模型的边缘走，里面才往下藏
                goal = np.where(out > 0, level + edge(u, v) - 0.12, goal)
            k = 1 - smoothstep(4, 52, out)
            z[:] = z * (1 - k) + goal * k
            run = np.clip((b[2] - v) / 260, 0, 1)                               # 往下游慢慢浅下去的沟
            w = (1 - smoothstep(6, 26, np.abs(u + 14 * np.sin((v - b[2]) / 55)))) * (v < b[2]) * (v > b[2] - 260) * smoothstep(0, 14, b[2] - v)
            z[:] = np.minimum(z, np.where(w > 0, z * (1 - w) + np.minimum(z, level - 0.4 + 15 * run) * w, z))
        else:
            k, edge = 1 - smoothstep(5, 34, out), rim(tag, b) if t.get("dig") else None
            z[:] = z * (1 - k) + (level + (np.where(out > 0, edge(u, v) - 0.10, 0) if edge else 0)) * k
            if t.get("dig"):
                edge = np.minimum(np.minimum(u - b[0], b[1] - u), np.minimum(v - b[2], b[3] - v))
                z[:] = np.where(edge > 0, z - t["dig"] * smoothstep(0.5, 7.0, edge), z)
        p["z"] = round(level, 2)


_lakes = []

# ============================================================================ 覆盖：雪、林、草原、沟谷
def cover(g):
    E, Nn, r, az, X, Y = g["E"], g["N"], g["r"], g["az"], g["X"], g["Y"]
    zr = g["z"] / ZS
    fine = np.clip((blur(g["z"], 6) - g["z"]) / 3.2, -1, 1)                  # 比四周低为正
    north = np.cos(az)
    turn = az / TAU
    lg = np.log(np.maximum(r, 0.3))
    streak = sum(a * pperlin(turn * n + 0.6 * fbm(E / 0.9, Nn / 0.9, 2, seed=201), lg * k, n, 210 + n) for n, k, a in ((29, 1.6, 0.5), (71, 1.9, 0.55), (163, 2.2, 0.45), (340, 2.6, 0.30)))
    line = 2290 - 170 * north + 90 * np.sin(az * 2 + 0.7)
    snow = (zr - line) / 1500 + 0.30 * g["gully"] * smoothstep(1500, 2200, zr) + 0.40 * streak * smoothstep(3500, 2400, zr) + 0.06 * fine
    snow = np.where(r > 7.5, -1, snow)
    # 宝永火口的内壁和小峰雪少，露出赭色
    hoei = np.exp(-(((E - 1.75) / 0.72) ** 2 + ((Nn + 1.5) / 0.72) ** 2))
    snow -= 0.30 * hoei
    n1 = fbm(E / 1.1, Nn / 1.1, 4, seed=221)
    n2 = fbm(E / 0.33, Nn / 0.33, 3, seed=223)
    tree_top = 2010 + 130 * north + 300 * n1 - 420 * hoei + 260 * pperlin(turn * 37, lg * 2.0, 37, 227)
    forest = smoothstep(tree_top + 90, tree_top - 140, zr) * smoothstep(560, 1000, zr + 420 * n1 + 160 * n2)
    wild = smoothstep(3.4, 1.0, g["urban"] + 2.2 * n2) * smoothstep(-0.34, 0.10, n1 + 0.4 * n2)      # 低处：没有街巷、不是田的地方多是杉林和杂木林，中间漏出空地
    forest = np.maximum(forest, 0.95 * wild * smoothstep(tree_top + 90, tree_top - 140, zr))
    forest = np.maximum(forest, 0.92 * g["hilly"] * smoothstep(tree_top + 90, tree_top - 140, zr))
    aoki = smoothstep(1.2, 0.0, np.hypot((E + 5.6) / 3.8, (Nn - 9.4) / 4.4))            # 青木原树海
    forest = np.maximum(forest, aoki)
    moor = np.zeros_like(zr)
    for e, n, a, b, rot, k in MOOR:
        c, s = math.cos(rot), math.sin(rot)
        u, v = (E - e) * c + (Nn - n) * s, -(E - e) * s + (Nn - n) * c
        moor = np.maximum(moor, k * smoothstep(1.15, 0.80, np.hypot(u / a, v / b) + 0.35 * n1 + 0.16 * n2))
    army = g["army"] * smoothstep(-0.30, 0.05, n1 + 0.5 * n2)                           # 北富士、东富士演习场：大片枯草，边上散着林子
    moor = np.maximum(moor, army) * (1 - g["hilly"]) * smoothstep(2200, 1700, zr)
    # 林间的伐区和条田：一块块带棱角，长边顺坡（图 5 里那种补丁）
    cu, cv = turn * 64, lg * 13
    iu, iv = np.floor(cu + 0.5 * np.floor(cv)), np.floor(cv)
    hsh = np.mod(np.sin(iu * 127.1 + iv * 311.7) * 43758.5453, 1)
    fu, fv = np.abs(np.mod(cu + 0.5 * np.floor(cv), 1) - 0.5), np.abs(np.mod(cv, 1) - 0.5)
    strip = (hsh < 0.12) * smoothstep(0.03, -0.03, fu - 0.20 - 0.26 * np.mod(hsh * 91.7, 1) + 0.12 * n2) * smoothstep(0.03, -0.03, fv - 0.16 - 0.30 * np.mod(hsh * 53.3, 1) + 0.12 * n1) * smoothstep(1500, 1250, zr) * smoothstep(5.0, 6.5, r) * smoothstep(13.5, 11.5, r) * (1 - 0.8 * aoki) * (1 - g["hilly"])
    links = g["golf"] * smoothstep(0.02, 0.16, np.abs(n2))                              # 高尔夫球场：球道之间留着一条条树
    forest *= (1 - 0.95 * moor) * (1 - 0.92 * strip) * (1 - smoothstep(0.05, 0.6, g["town"])) * (1 - 0.95 * links) * (1 - 0.92 * g["farm"])
    forest *= 1 - (1 - smoothstep(60, 1100, X - X0 + 420 * n1)) * smoothstep(6100, 4700, Y + 300 * n1)                 # 与旧外圈相接的一边慢慢变成草坡，不露直边
    forest *= smoothstep(20, 120, g["shore"]) * (g["wet"] == 0)
    # 西岸：沿海一道松原，断断续续；背后的坡上散着杂木林（从老海岸望过来才有层次）
    west = smoothstep(4300, 3700, X) * smoothstep(1650, 1250, Y) * smoothstep(-1900, -1500, Y)
    belt = smoothstep(16, 34, g["shore"]) * smoothstep(120, 86, g["shore"] + 40 * n2) * smoothstep(-0.16, 0.02, fbm(X / 210, Y / 210, 2, seed=241))
    grove = smoothstep(0.10, 0.20, fbm(X / 260, Y / 260, 3, seed=243)) * smoothstep(120, 260, g["shore"])
    forest = np.maximum(forest, west * np.maximum(belt, 0.9 * grove) * (1 - smoothstep(0.05, 0.4, g["town"])))
    forest = np.maximum(forest, smoothstep(9, 24, g["capes"] + 9 * n2) * (1 - smoothstep(0.05, 0.4, g["town"])))
    p, st = g["places"]["pagoda"], g["places"]["steps"]
    a = (X - p["x"]) * st["dir"][0] + (Y - p["y"]) * st["dir"][1]
    behind = smoothstep(-31, -37, a)                                                         # 观景台背后是一片松林，塔从正面看过去衬在林子前
    forest = np.maximum(forest * smoothstep(55, 120, np.hypot(X - p["x"], (Y - p["y"]) * 0.8)), 0.95 * behind * smoothstep(95, 60, np.hypot(X - p["x"], Y - p["y"])))
    q = (X - st["top"][0]) * st["dir"][0] + (Y - st["top"][1]) * st["dir"][1]
    forest *= np.where((q > -20) & (q < st["run"] + 60), smoothstep(14, 60, np.abs((X - st["top"][0]) * -st["dir"][1] + (Y - st["top"][1]) * st["dir"][0])), 1)
    cav = np.clip(0.5 + 0.5 * fine + 0.35 * g["gully"], 0, 1)
    u8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
    # 取格子中心：四个角平均
    mid = lambda a: (a[:-1, :-1] + a[1:, :-1] + a[:-1, 1:] + a[1:, 1:]) / 4
    # 第一通道高处存雪、低处存城镇：两样东西隔着上千米高差，不会碰到一起
    first = np.where(mid(zr) > 1300, np.clip(0.5 + mid(snow), 0, 1), mid(g["paved"]))
    return np.stack([u8(first), u8(mid(forest)), u8(np.clip(mid(moor), 0, 1)), u8(mid(cav))], -1), forest


# ============================================================================ 城镇：街区、道路、房屋
KINDS = ["HouseA", "HouseB", "HouseC", "HouseD", "ShopA", "ShopB", "Flat5", "Flat8", "Depot", "Barnlet", "ShopC", "ShopD", "ShopE", "ShopF", "ShopG"]


def height_at(z, x, y):
    gx, gy = np.clip((np.asarray(x, float) - X0) / CELL, 0, N - 1.001), np.clip((np.asarray(y, float) - Y0) / CELL, 0, N - 1.001)
    i, j = gx.astype(int), gy.astype(int)
    fx, fy = gx - i, gy - j
    return (z[j, i] * (1 - fx) + z[j, i + 1] * fx) * (1 - fy) + (z[j + 1, i] * (1 - fx) + z[j + 1, i + 1] * fx) * fy


def hamlet(name):
    """村和湖畔的小镇：路窄、房子散、不设商店街。"""
    return name.endswith(("村", "畔"))


def lattice(rng, lo, hi, step):
    """街道的位置：从中心往两边排，每个街区宽窄不一。返回位置和是不是大路。"""
    out = [(0.0, True)]
    for sign, end in ((1, hi), (-1, lo)):
        x, k = 0.0, 0
        while abs(x) < abs(end):
            x += sign * step * rng.uniform(0.74, 1.46)
            k += 1
            out.append((x, k % 4 == 0 or rng.random() < 0.07))
    return sorted(out)


def towns(g):
    z = g["z"]
    houses, roads, FOOT, net, pads = [], [], footprints(), g["net"], g["pads"]
    big = [n for n in TOWNS if not hamlet(n)]
    for r in net["roads"]:                                      # 真实道路先进来；穿过大城的那一段算城里的街，配人行道和路灯
        q = resample(r["q"], 6.0)
        inside = np.max([height_at(g["reach"][n], q[:, 0], q[:, 1]) for n in big], 0) > 0.05
        cut = [0] + [i for i in np.flatnonzero(np.diff(inside.astype(int))) + 1] + [len(q)]
        cut = [0] + [c for a, c in zip(cut[:-1], cut[1:-1]) if c - a > 20 and len(q) - c > 20 and r["town"] not in TOPS] + [len(q)]
        for a, b in zip(cut[:-1], cut[1:]):
            part, city = q[a:min(b + 1, len(q))], inside[a:b].mean() > 0.5
            name = max(big, key=lambda n: float(height_at(g["reach"][n], *part[len(part) // 2]))) if city and r["town"] not in ("登山公路", "富士宫口登山公路") else r["town"]
            roads.append(dict(town=name, w=max(r["w"], 7.0) if city and r["w"] > 6.9 else r["w"], main=False, k=r["k"], p=part))
    real_roads, taken = list(roads), {}

    def clash(x, y, r):                                         # 和已经摆下的房子挨得太近
        i, j = int(x // 24), int(y // 24)
        return any(math.hypot(x - a, y - b) < (r + c) * 0.80 for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, c in taken.get((i + u, j + v), ()))
    pg, st = g["places"]["pagoda"], g["places"]["steps"]

    def off_hill(q, m=0.0):                                     # 不上新仓山：山头一圈，加上石阶下来的那条通道
        x, y = q[..., 0], q[..., 1]
        a = (x - st["top"][0]) * st["dir"][0] + (y - st["top"][1]) * st["dir"][1]
        b = -(x - st["top"][0]) * st["dir"][1] + (y - st["top"][1]) * st["dir"][0]
        return ~((a > -260) & (a < st["run"] + 30 + m) & (np.abs(b) < 150 + m))

    def dry(q):
        i, j = np.clip(((q[..., 0] - X0) / CELL).astype(int), 0, N - 1), np.clip(((q[..., 1] - Y0) / CELL).astype(int), 0, N - 1)
        return (height_at(z, q[..., 0], q[..., 1]) > 2.2) & (g["wet"][j, i] == 0) & ~kept(q[..., 0], q[..., 1], 14) & ~in_pads(pads, q[..., 0], q[..., 1], 9)

    def put(k, q, yaw, rng, wd, dp, drop=2.6):
        zz = height_at(z, q[0] + np.array([-1, 1, -1, 1]) * wd * .45, q[1] + np.array([-1, -1, 1, 1]) * dp * .45)
        size = math.hypot(wd, dp) / 2
        if zz.max() - zz.min() > drop or clash(q[0], q[1], size):
            return False
        taken.setdefault((int(q[0] // 24), int(q[1] // 24)), []).append((q[0], q[1], size))
        houses.append((q[0], q[1], float(zz.min()) + 0.12, yaw, float(k), rng.random()))
        return True

    rng = np.random.default_rng(97)                             # 真实道路两旁：街巷越密的地方房子越挤，大路上多店面
    for r in sorted(real_roads, key=lambda r: -r["k"]):
        q = resample(r["p"], 3.0)
        if r["town"].endswith("登山公路") or len(q) < 8:
            continue
        d, U = tangents(q), height_at(g["urban"], q[:, 0], q[:, 1])
        walk = 1.8 if r["town"] in big and r["w"] > 6.9 else 0.0
        for side in (-1, 1):
            i, last = 3, -1
            while i < len(q) - 3:
                u = max(float(U[i]), 9.0 if r["town"] in big else 0.0)
                if rng.random() > smoothstep(0.8, 8.0, u):
                    i += int(rng.integers(3, 9))
                    continue
                if r["w"] > 6.9 and u > 6 and rng.random() < 0.42:
                    kd = int(rng.choice([v for v in (4, 5, 10, 11, 12, 13, 14, 6, 8) if v != last]))
                else:
                    kd = int(rng.choice([0, 1, 2, 3, 9], p=[.30, .25, .24, .13, .08]))
                last, (wd, dp) = kd, FOOT[kd]
                a, b = d[min(i + int(wd / 6), len(q) - 1)], q[min(i + int(wd / 6), len(q) - 1)]
                n, off = np.array([-a[1], a[0]]) * side, r["w"] / 2 + walk + (1.0 if kd in (4, 5, 10, 11, 12, 13, 14) else rng.uniform(1.6, 3.4))
                for row in range(3):
                    p = b + n * (off + dp / 2)
                    if dry(p[None])[0] and off_hill(p[None])[0]:
                        put(kd, p, math.atan2(a[1], a[0]) + (math.pi if side < 0 else 0) + rng.normal(0, .03), rng, wd, dp)
                    if rng.random() > smoothstep(5.0, 15.0, u) * 0.85:
                        break
                    off += dp + rng.uniform(1.6, 4.0)
                    kd = int(rng.choice([0, 1, 2, 3]))
                    wd, dp = FOOT[kd]
                i += int((FOOT[last][0] + rng.uniform(1.0, 3.2 + 14 * (1 - smoothstep(2, 9, u)))) / 3) + 1

    laid = net["laid"]

    under = {}                                                  # 高架快落地的地方，底下钻不过去
    for d in g["decks"]:
        for x, y, h in d["p"]:
            if d["kind"] != "bridge" and h - float(height_at(z, x, y)) < 6.4:
                under.setdefault((int(x // 24), int(y // 24)), []).append((x, y, d["w"] / 2 + 4))

    def ducks(q):
        return any(math.hypot(a - x, b - y) < r for x, y in resample(q, 4.0) for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, r in under.get((int(x // 24) + u, int(y // 24) + v), ()))

    def doubled(q):                                             # 这段小巷是不是和真实的路叠在一起
        d = tangents(q)
        return np.mean([laid.beside(x, y, u, v, 2.3, 5.0) is not None for (x, y), (u, v) in zip(q, d)]) > 0.4
    for name, t in TOWNS.items():
        rng = np.random.default_rng(t["seed"])
        P = np.array([world(e, n) for e, n in smooth_poly(t["poly"])])
        cx, cy = world(*t["core"])
        small = hamlet(name)
        ang = math.atan2(CY - cy, CX - cx)                      # 主街正对富士山
        f, sd = np.array([math.cos(ang), math.sin(ang)]), np.array([-math.sin(ang), math.cos(ang)])
        uv = np.stack([(P - [cx, cy]) @ f, (P - [cx, cy]) @ sd], 1)
        bw, bd = t["block"]
        L0, L1, M0, M1 = uv[:, 0].min() - 160, uv[:, 0].max() + 160, uv[:, 1].min() - 160, uv[:, 1].max() + 160
        reach = lambda q: height_at(g["reach"][name], q[..., 0], q[..., 1])
        ok = lambda q, m=0.0: (reach(q) * S > m) & dry(q) & off_hill(q)

        def pos(a, b):
            """街区坐标 → 世界坐标。主街一带是直的，越往外街道越随地势弯。"""
            a, b = np.asarray(a, float), np.asarray(b, float)
            w, sh = smoothstep(18, 190, np.abs(b)), t["seed"] * 3.7
            n = lambda u, v, k: W.fbm(np.atleast_1d(u + sh), np.atleast_1d(v + sh), 2, seed=k).reshape(np.shape(u))
            da = 40 * n(a / 330, b / 330, 261) + 13 * n(a / 105, b / 105, 263)
            db = 46 * n(a / 300, b / 300, 265) + 14 * n(a / 100, b / 100, 267)
            a, b = a + da * w, b + db * w
            return np.array([cx, cy]) + np.multiply.outer(a, f) + np.multiply.outer(b, sd)
        cols, rows = lattice(rng, M0, M1, bw), lattice(rng, L0, L1, bd)
        # 一段一段铺：小巷随机断掉一些，留出空地、菜园和不对齐的路口
        have = {}

        def lane(kind, k, w, main, runs):
            c = (cols if kind == "a" else rows)[k][0]
            cross = rows if kind == "a" else cols
            line = []

            def flush():
                if len(line) > 3:
                    roads.append(dict(town=name, w=w, main=main, p=np.round(np.array(line), 1).tolist()))
                line.clear()
            for i in range(len(cross) - 1):
                u0, u1 = cross[i][0], cross[i + 1][0]
                u = np.linspace(u0, u1, max(2, int(math.ceil((u1 - u0) / 11))) + 1)
                q = pos(u, np.full_like(u, c)) if kind == "a" else pos(np.full_like(u, c), u)
                keep = runs[i] and ok(q, -6).all() and (main or not doubled(q)) and not ducks(q)
                have[(kind, k, i)] = keep
                if keep:
                    line.extend(q.tolist() if not line else q[1:].tolist())
                else:
                    flush()
            flush()
        for k, (c, big) in enumerate(cols):
            main = c == 0
            w = (7.6 if small else 11.0) if main else 7.0 if big and not small else 4.6
            lane("a", k, w, main and not small, [big or rng.random() > 0.11 for _ in rows])
        for k, (c, big) in enumerate(rows):
            lane("b", k, 7.6 if big and not small else 4.4, False, [big or rng.random() > 0.15 for _ in cols])
        if not small:                                           # 两条斜穿全城的老街
            for da in rng.uniform(0.55, 1.0, 2) * [1, -1]:
                u = np.arange(-900, 900, 11.0)
                q = pos(u * math.cos(da) + rng.uniform(-160, 160), u * math.sin(da))
                on = ok(q, 10)
                i = 0
                while i < len(u):
                    j = i
                    while j < len(u) and on[j]:
                        j += 1
                    if j - i > 12:
                        roads.append(dict(town=name, w=7.0, main=False, p=np.round(q[i:j], 1).tolist()))
                    i = j + 1
        for k, (c, big) in enumerate(cols):
            for side in (-1, 1):
                j = k + side
                half = abs(cols[j][0] - c) / 2 if 0 <= j < len(cols) else bw / 2
                off = ((4.0 if small else 7.9) if c == 0 else 5.7 if big and not small else 2.4) + 0.7      # 大路两边留人行道
                last = -1
                for i in range(len(rows) - 1):
                    if not have.get(("a", k, i)):
                        continue
                    u, end = rows[i][0] + (4.4 if rows[i][1] else 2.9), rows[i + 1][0] - (4.4 if rows[i + 1][1] else 2.9)
                    while u < end - 5:
                        r = float(reach(pos(u, c)[None])[0])
                        centre = 0.0 if small else math.exp(-((u / 440) ** 2 + (c / 320) ** 2))
                        big_one = rng.random()
                        if c == 0 and centre > 0.22:            # 主街：十来种店面，不许挨着重样
                            pool = [v for v in (4, 5, 10, 11, 12, 13, 14, 1, 6, 7) if v != last]
                            pr = np.array([dict(zip((4, 5, 10, 11, 12, 13, 14, 1, 6, 7), (.13, .13, .13, .12, .13, .12, .10, .06, .05, .03)))[v] for v in pool])
                            kd = rng.choice(pool, p=pr / pr.sum())
                        elif big and centre > 0.3 and big_one < 0.30:
                            kd = rng.choice([v for v in (4, 5, 10, 11, 12, 13, 14) if v != last])
                        elif centre > 0.5 and big_one < 0.05:
                            kd = rng.choice([6, 6, 7, 8])
                        elif r < 0.5 and big_one < 0.13:
                            kd = rng.choice([8, 9, 9, 9])
                        else:
                            kd = rng.choice([2, 2, 1, 0, 9] if small else [0, 1, 2, 3], p=[.3, .2, .25, .15, .1] if small else [.33, .28, .21, .18])
                        kd = int(kd)
                        last = kd
                        wd, dp = FOOT[kd]
                        a = u + wd / 2
                        u += wd + (rng.uniform(0.7, 1.7) if centre > 0.3 else rng.uniform(0.9, 3.0) if not small else rng.uniform(1.5, 6.0))
                        if a + wd / 2 > end or rng.random() > t["dense"] * (0.88 + 0.12 * min(1, centre * 3)) * ((0.7 + 0.3 * float(smoothstep(0.0, 0.2, r))) if small else (0.45 + 0.55 * float(smoothstep(0.0, 0.5, r)))):
                            continue
                        b, deep = off, 0
                        while deep < 4 and b + dp < half - 0.6:   # 往街区里面一排排填
                            if deep and rng.random() > (0.90 if not small else 0.55):
                                break
                            q = pos(a + rng.uniform(-0.6, 0.6) * (deep > 0), c + side * (b + dp / 2))
                            if ok(q[None])[0]:
                                e = pos(a + 1.0, c + side * (b + dp / 2)) - q
                                yaw = math.atan2(e[1], e[0]) + (math.pi if side < 0 else 0.0) + rng.normal(0, 0.05) + (math.pi / 2 * rng.integers(0, 4) if deep and dp / wd > .8 and rng.random() < .3 else 0)
                                put(kd if deep == 0 or kd < 4 or kd == 9 else int(rng.choice([0, 1, 2, 3])), q, yaw, rng, wd, dp)
                            b += dp + rng.uniform(1.0, 2.8)
                            deep += 1
                            if deep == 1 and kd in (6, 7, 8):
                                break
    # 原野上的小聚落：真实街巷稀稀拉拉的地方，几户农家围着一小片田
    rng = np.random.default_rng(71)
    spots = []
    for _ in range(4200):
        c = np.array([rng.uniform(X0 + 700, X0 + SIZE - 500), rng.uniform(Y0 + 500, Y0 + SIZE - 500)])
        if 1.4 < float(height_at(g["urban"], *c)) < 7:
            spots.append(c)
    used = []
    for c in spots:
        if not (X0 + 700 < c[0] < X0 + SIZE - 500 and Y0 + 500 < c[1] < Y0 + SIZE - 500) or any(np.hypot(*(c - o)) < 330 for o in used):
            continue
        inside = max(float(height_at(g["reach"][n], c[0], c[1])) for n in TOWNS)
        i, j = int((c[0] - X0) / CELL), int((c[1] - Y0) / CELL)
        if inside > -0.5 or not dry(c[None])[0] or g["forest"][min(j, N - 2), min(i, N - 2)] > .6 or z[j, i] / ZS > 1150 or not off_hill(c[None], 60)[0]:
            continue
        used.append(c)
        turn = rng.uniform(0, TAU)
        for _ in range(int(rng.integers(7, 22))):
            q = c + rng.normal(0, 1, 2) * [44, 30]
            kd = int(rng.choice([2, 1, 9, 0, 8], p=[.34, .26, .24, .12, .04]))
            wd, dp = FOOT[kd]
            if all((h[0] - q[0]) ** 2 + (h[1] - q[1]) ** 2 > 190 for h in houses[-22:]) and dry(q[None])[0]:
                put(kd, q, turn + rng.choice([0, math.pi / 2, math.pi]) + rng.normal(0, .12), rng, wd, dp, 1.8)
    # 新仓山脚的支路：从石阶脚下穿过鸟居往城里走，碰到第一条街为止
    d, o = np.array(st["dir"]), np.array(st["top"])
    street = np.concatenate([resample(np.array(r["p"], float), 2.0) for r in roads])
    way = o + np.outer(np.arange(st["run"] - 2.6, st["run"] + 40, 6.0), d)
    roads.append(dict(town="新仓山道", w=4.6, main=False, p=branch(way, street)))
    for tag, p in pads.items():                                 # 每处景点一条支路，接到最近的街上
        if tag == "onsen":
            continue
        out = -1 if not p["shore"] else 1                       # 湖边的从后面进
        edge = p["box"][2] - 1 if out < 0 else p["box"][3] + 1
        far = street[~in_pads(pads, street[:, 0], street[:, 1], 1.0)]
        roads.append(dict(town="景点道", w=5.0, main=False, p=branch(spot(p, np.zeros(3), edge + out * np.array([0.0, 6.0, 12.0])), far)))
    for r in roads:
        r["p"] = np.round(np.asarray(thin_line(np.array(r["p"], float), 0.22)), 1).tolist()
        r.pop("k", None)
    H = np.array(houses, np.float32)
    lines = [dict(town=r["name"], w=6.4, p=r["q"].tolist()) for r in net["rails"]] + [dict(town=r["name"], w=r["w"] + 3, p=[q[:2] for q in r["p"]]) for r in g["decks"] if r["kind"] != "bridge"]
    return clear_roads(H, roads + lines, FOOT), junctions(roads)


def branch(way, street):
    """从 way 的末端接到最近的街：先顺着原来的方向走，再弯过去。"""
    e, d = way[-1], way[-1] - way[-2]
    d /= np.hypot(*d) + 1e-9
    r = street - e
    k = np.hypot(*r.T) * (1.35 - 0.35 * (r @ d) / (np.hypot(*r.T) + 1e-6))          # 尽量不往回拐
    t = street[int(np.argmin(k))]
    L = np.hypot(*(t - e))
    u = np.linspace(0, 1, max(3, int(L / 6)))[1:, None]
    c = e + d * L * 0.45
    return np.vstack([way, e * (1 - u) ** 2 + 2 * c * u * (1 - u) + t * u * u])


def thin_line(P, tol):
    keep, stack = np.zeros(len(P), bool), [(0, len(P) - 1)]
    keep[[0, -1]] = True
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d, q = P[b] - P[a], P[a + 1:b] - P[a]
        t = np.clip((q @ d) / (d @ d + 1e-12), 0, 1)
        h = np.hypot(*(q - np.outer(t, d)).T)
        i = int(h.argmax())
        if h[i] > tol:
            keep[a + 1 + i] = True
            stack += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[keep]


def clear_roads(H, roads, FOOT):
    """压在路面上的房子去掉：按占地的内切半径查，斜街和国道穿城都靠它。"""
    size = np.array([min(q) for q in FOOT])[H[:, 4].astype(int)] / 2
    grid = {}
    for r in roads:
        P = np.array(r["p"])
        for a, b in zip(P[:-1], P[1:]):
            n = max(1, math.ceil(np.hypot(*(b - a)) / 2.5))
            for t in range(n + 1):
                x, y = a + (b - a) * t / n
                grid.setdefault((int(x // 16), int(y // 16)), []).append((x, y, r["w"] / 2 + (2.9 if r["w"] > 10 else 1.7 if r["w"] > 6.9 and r["town"] in TOWNS else 0)))
    keep = np.ones(len(H), bool)
    for i, (x, y) in enumerate(H[:, :2]):
        cx, cy = int(x // 16), int(y // 16)
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                if keep[i] and any(math.hypot(x - a, y - b) < w + size[i] - 0.4 for a, b, w in grid.get((cx + u, cy + v), ())):
                    keep[i] = False
    return H[keep]


def junctions(roads):
    """每条路上的路口：里程、对方路面的半宽。标线到路口要断开，电线杆和红绿灯也按它避让、摆放。"""
    grid, segs = {}, []
    for ri, r in enumerate(roads):
        P = np.array(r["p"])
        d = np.hypot(*(P[1:] - P[:-1]).T)
        S0 = np.concatenate([[0], np.cumsum(d)])
        for i in range(len(P) - 1):
            if d[i] < 0.05:
                continue
            e = (P[i + 1] - P[i]) / d[i]
            pad0, pad1 = (3.0 if i == 0 else 0.05), (3.0 if i == len(P) - 2 else 0.05)
            k = len(segs)
            segs.append((ri, P[i] - e * pad0, P[i + 1] + e * pad1, S0[i] - pad0, d[i] + pad0 + pad1))
            m = (P[i] + P[i + 1]) / 2
            grid.setdefault((int(m[0] // 24), int(m[1] // 24)), []).append(k)
        r["j"] = []
    for (cx, cy), own in grid.items():
        near = [k for u in (-1, 0, 1) for v in (-1, 0, 1) for k in grid.get((cx + u, cy + v), ())]
        for a in own:
            ra, p, q, s0, la = segs[a]
            for b in near:
                rb, u, v, t0, lb = segs[b]
                if rb <= ra:
                    continue
                r, w = q - p, v - u
                den = r[0] * w[1] - r[1] * w[0]
                if abs(den) < 0.25 * la * lb:                     # 夹角太小的当并行，不算路口
                    continue
                g_ = u - p
                t, h = (g_[0] * w[1] - g_[1] * w[0]) / den, (g_[0] * r[1] - g_[1] * r[0]) / den
                if 0 <= t <= 1 and 0 <= h <= 1:
                    sin = abs(den) / (la * lb)
                    cos = math.sqrt(max(0.0, 1 - sin * sin))
                    def reach(other, own):                      # 斜着交叉时，对方路面在这条路上占的长度要按夹角放大；小巷不放过 3.15，免得被当成大路口装红绿灯
                        v = (roads[other]["w"] / 2 + roads[own]["w"] / 2 * cos) / max(sin, 0.42)
                        return round(min(v, 15.0) if roads[other]["w"] > 6.4 else min(v, 3.15), 2)
                    roads[ra]["j"].append([round(float(s0 + t * la), 1), reach(rb, ra)])
                    roads[rb]["j"].append([round(float(t0 + h * lb), 1), reach(ra, rb)])
    for r in roads:
        out = []
        for s_, w in sorted(r["j"]):
            if out and s_ - out[-1][0] < 5:
                out[-1] = [out[-1][0], max(out[-1][1], w)]
            else:
                out.append([s_, w])
        r["j"] = out
    return roads


CURB, UNDER = 0.10, 2.2                                     # 桥面落地时比地面高多少；桥面到梁底


def link_decks(doc, z, H):
    """高速不能断在半空。真实路网按 1:4 缩进来以后，并行、交叉的地方被切成了一段段，这里收尾：
    ① 隔得不远、方向对得上的断口接成整桥，跨过别的高架时抬高；② 剩下的断头做坡道落地，用一小段匝道接进附近的大路；
    ③ 有一头接不上的，连同洞口一起拆掉。每条高架写上两头的去向 ends：'tunnel' 进洞、'road' 落地。"""
    roads, rails, tunnels = doc["roads"], doc["rails"], doc["tunnels"]
    ground = lambda q: height_at(z, q[..., 0], q[..., 1])
    size = lambda q: float(np.hypot(*(q[1:, :2] - q[:-1, :2]).T).sum())
    miles = lambda q: np.concatenate([[0], np.cumsum(np.hypot(*(q[1:, :2] - q[:-1, :2]).T))])
    mouth = lambda e: next((i for i, t in enumerate(tunnels) if math.hypot(t[0] - e[0], t[1] - e[1]) < 14), None)
    fast = [dict(name=d["name"], w=d["w"], p=np.array(d["p"], float)) for d in doc["decks"] if d["kind"] == "motorway"]
    rest = [d for d in doc["decks"] if d["kind"] != "motorway"]
    segs = [(np.array(r["p"][k], float), np.array(r["p"][k + 1], float), i) for i, r in enumerate(roads) for k in range(len(r["p"]) - 1)]
    A, B, K = np.array([s[0] for s in segs]), np.array([s[1] for s in segs]), np.array([s[2] for s in segs])

    def crossing(p, a=A, b=B):
        """折线 p 和一批线段的交点：[里程, 段号, x, y]。"""
        s, out = miles(p), []
        lo, hi = p[:, :2].min(0) - 1, p[:, :2].max(0) + 1
        own = np.flatnonzero((np.minimum(a, b) < hi).all(1) & (np.maximum(a, b) > lo).all(1))      # 只和附近的线段比
        a, b = a[own], b[own]
        for k in range(len(p) - 1 if len(own) else 0):
            r, e, w = p[k + 1, :2] - p[k, :2], b - a, a - p[k, :2]
            den = r[0] * e[:, 1] - r[1] * e[:, 0]
            den = np.where(np.abs(den) < 1e-9, 1e-9, den)
            t, u = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / den, (w[:, 0] * r[1] - w[:, 1] * r[0]) / den
            out += [[s[k] + t[i] * (s[k + 1] - s[k]), int(own[i]), *(p[k, :2] + r * t[i])] for i in np.flatnonzero((t >= 0) & (t < 1) & (u >= 0) & (u <= 1))]
        return sorted(out)

    # —— ③ 先拆：短碎段、断头悬得太高的，拆掉以后别的才好接 ——
    gone = []
    for d in list(fast):
        loose = [e for e in (d["p"][0], d["p"][-1]) if mouth(e) is None]
        if loose and (size(d["p"]) < 200 or max(e[2] - float(ground(e)) for e in loose) > 40):
            for e in (d["p"][0], d["p"][-1]):
                k = mouth(e)
                if k is not None:
                    tunnels.pop(k)
            gone.append((d["name"], round(size(d["p"]))))
            fast = [q for q in fast if q is not d]

    # —— ① 接桥 ——
    while True:
        best = None
        for i, a in enumerate(fast):
            for ea in (0, 1):
                P = a["p"] if ea else a["p"][::-1]
                if mouth(P[-1]) is not None:
                    continue
                for b in fast[i + 1:]:
                    for eb in (0, 1):
                        Q = b["p"][::-1] if eb else b["p"]
                        g = Q[0, :2] - P[-1, :2]
                        L = float(np.hypot(*g))
                        if mouth(Q[0]) is not None or L > 130 or abs(Q[0, 2] - P[-1, 2]) > 8 or (best and L >= best[0]):
                            continue
                        u, v = P[-1, :2] - P[-4, :2], Q[3, :2] - Q[0, :2]
                        u, v = u / np.hypot(*u), v / np.hypot(*v)
                        if u @ g > 0.8 * L and v @ g > 0.8 * L:
                            best = (L, a, b, P, Q, u, v)
        if not best:
            break
        L, a, b, P, Q, u, v = best
        t = np.linspace(0, 1, max(3, int(L / 6) + 1))[1:-1, None]
        c1, c2 = P[-1, :2] + u * L / 3, Q[0, :2] - v * L / 3
        mid = P[-1, :2] * (1 - t) ** 3 + 3 * c1 * t * (1 - t) ** 2 + 3 * c2 * t * t * (1 - t) + Q[0, :2] * t ** 3
        a["p"] = resample(np.vstack([P, np.column_stack([mid, P[-1, 2] * (1 - t) + Q[0, 2] * t]), Q]), 6.0)
        a["new"] = a.get("new", []) + b.get("new", []) + [mid]
        fast = [q for q in fast if q is not b]
    for d in fast:                                                              # 高速没有急弯：折得太狠的地方抹圆（每 6 米最多转八九度），两头的朝向不动
        q = resample(d["p"], 6.0)
        for _ in range(400):
            g = np.diff(q[:, :2], axis=0)
            turn = np.abs((np.diff(np.arctan2(g[:, 1], g[:, 0])) + np.pi) % (2 * np.pi) - np.pi)
            sharp = np.concatenate([[False], turn > 0.15, [False]])
            sharp = np.convolve(sharp, np.ones(9), "same") > 0
            sharp[:4] = sharp[-4:] = False
            if not sharp.any():
                break
            mid = (q[:-2, :2] + 2 * q[1:-1, :2] + q[2:, :2]) / 4
            q[1:-1, :2] = np.where(sharp[1:-1, None], mid, q[1:-1, :2])
            q = resample(q, 6.0)
        off = np.min(np.hypot(q[:, None, 0] - d["p"][None, :, 0], q[:, None, 1] - d["p"][None, :, 1]), 1) if len(q) < 900 else np.array([np.hypot(*(d["p"][:, :2] - x[:2]).T).min() for x in q])
        if (off > 1.5).any():
            d["new"] = d.get("new", []) + [q[a:b, :2] for a, b in runs(off > 1.5) if b - a > 1]
        d["p"] = q
    for d in fast:                                                              # 接过的重新排高度：缓下来，跨过底下的路和别的高架
        if "new" not in d:
            continue
        q, n = d["p"], len(d["p"])
        s, v = miles(q), q[:, 2].copy()
        must = np.full(n, -1e9)
        for at_, i, x, y in crossing(q):
            k = int(np.argmin(np.abs(s - at_)))
            must[k] = max(must[k], float(height_at(z, x, y)) + 6.6)
        for e in fast:
            if e is not d:
                for at_, i, x, y in crossing(q, e["p"][:-1, :2], e["p"][1:, :2]):
                    k, h = int(np.argmin(np.abs(s - at_))), (e["p"][i, 2] + e["p"][i + 1, 2]) / 2
                    if h - v[k] < 6.8:                                          # 对方已经从上面很高的地方过去的，不用管
                        a, b = max(k - 2, 0), min(k + 3, n)
                        must[a:b] = np.maximum(must[a:b], h + 7.4)
        want = np.maximum(v, must)
        for _ in range(3):
            for i in range(1, n):
                want[i] = max(want[i], want[i - 1] - 0.05 * 6)
            for i in range(n - 2, -1, -1):
                want[i] = max(want[i], want[i + 1] - 0.05 * 6)
            want = np.maximum(np.convolve(np.pad(want, 6, mode="edge"), np.ones(13) / 13, "valid"), must)
        q[:, 2] = want

    # —— ② 落地 ——
    big = np.array([r["w"] > 6.9 and size(np.array(r["p"], float)) > 260 and r["town"] != "登山公路" for r in roads])
    house = {}
    for x, y in H[:, :2]:
        house.setdefault((int(x // 32), int(y // 32)), []).append((x, y))
    def homes(p, r):
        return len({(a, b) for x, y in p[:, :2] for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b in house.get((int(x // 32) + u, int(y // 32) + v), ()) if math.hypot(a - x, b - y) < r})
    cuts, ramps = [], []
    def land(d, hill=0.14, back=150):
        """p[0] 那头落地，最多从桥头退回 back 米。返回 (代价, 新桥面, 匝道, 要截断的小巷)。"""
        P, best = d["p"], None
        out = P[0, :2] - P[4, :2]
        out /= np.hypot(*out)
        for e in range(-150, back + 1, 6):                                             # 从桥头退回多少米落地；负数是再往前伸
            if e < 0:
                ext = np.column_stack([P[0, :2] + out * np.arange(-e, 0, -6)[:, None], np.full(len(np.arange(-e, 0, -6)), P[0, 2])])
                q = np.vstack([ext, P])
            else:
                q = P[int(round(e / 6)):]
            if len(q) < 30:
                continue
            tail_, q = q[90:], q[:90].copy()                                      # 坡道最多动桥头这五百来米
            s = miles(q)
            dv = q[0, :2] - q[3, :2]
            dv /= np.hypot(*dv)
            side = np.column_stack([-np.gradient(q[:, 1]), np.gradient(q[:, 0])])
            side /= np.hypot(*side.T)[:, None]
            bed = np.max([ground(q[:, :2] + side * k * d["w"] / 2) for k in (-1, 0, 1)], 0) + CURB
            bed = np.minimum(bed, np.maximum(q[:, 2], ground(q) + CURB))         # 原来就贴着山坡切进去的地方照旧
            bed = np.max(bed[None] - 0.12 * np.abs(s[:, None] - s[None]), 1)      # 一侧有坎的，提前缓缓抬过去
            if bed[0] > float(ground(q[0])) + 0.3:
                continue
            hits = [(c, K[i], float(height_at(z, x, y))) for c, i, x, y in crossing(q)]
            if any(c < 9 for c, _, _ in hits):                                   # 正好落在别的路口上
                continue
            hits += [(c + k, -1, o["p"][i, 2] + 0.4) for o in fast if o is not d for c, i, x, y in crossing(q, o["p"][:-1, :2], o["p"][1:, :2]) for k in (-9, 0, 9) if np.interp(c, s, q[:, 2]) > o["p"][i, 2]]      # 从别的高架上面跨过去的，照样留足净空
            ok = None
            for slope in np.arange(0.045, 0.112, 0.006):
                v = np.maximum(np.minimum(q[:, 2], float(ground(q[0])) + CURB + slope * s), bed)
                v = np.maximum(np.convolve(np.pad(v, 3, mode="edge"), np.ones(7) / 7, "valid"), bed)
                v[0] = max(float(ground(q[0])) + CURB, bed[0])
                low = [(c, i) for c, i, h in hits if np.interp(c, s, v) - h < (6.4 if i < 0 or roads[i]["w"] > 6 else 5.0)]
                if len(tail_):
                    v[-4:] = q[-4:, 2]
                if all(i >= 0 and roads[i]["w"] < 6 for _, i in low):
                    ok = (slope, v, [(c, i) for c, i in low]) if len(tail_) == 0 or abs(v[-5] - q[-5, 2]) < 0.05 else None
                    if ok:
                        break
            if ok is None or np.abs(np.diff(ok[1]) / 6).max() > 0.125:
                continue
            slope, v, low = ok
            base = abs(e) * (1.2 if e < 0 else 0.5) + (slope - 0.045) * 900 + len(low) * 70 + (homes(q[: max(1, int(-e / 6))], 10) * 45 if e < 0 else 0)
            for k in np.flatnonzero(np.hypot(*((A + B) / 2 - q[0, :2]).T) < 170):   # 匝道接到哪：先顺着桥的方向走，再弯过去
                if not big[K[k]]:
                    continue
                r = roads[K[k]]
                for T in (A[k], (A[k] + B[k]) / 2, B[k]):
                    g = T - q[0, :2]
                    L = float(np.hypot(*g))
                    if L < 14 or L > 160 or g @ dv < 0.25 * L or best and base + L > best[0]:
                        continue
                    t = np.linspace(0, 1, max(4, int(L / 5)))[:, None]
                    c = q[0, :2] + dv * L * 0.5
                    way = (q[0, :2] - dv * 4) * (1 - t) ** 2 + 2 * c * t * (1 - t) + T * t * t
                    dd = tangents(way)
                    bend = np.abs(np.diff(np.unwrap(np.arctan2(dd[:, 1], dd[:, 0])))).max() / (size(way) / len(way))
                    h = ground(way)
                    steep = np.abs(np.diff(h)).max() / (size(way) / (len(way) - 1))
                    e2 = (B[k] - A[k]) / (np.hypot(*(B[k] - A[k])) + 1e-9)
                    sin = abs(dd[-1, 0] * e2[1] - dd[-1, 1] * e2[0])
                    tip = min(np.hypot(*(T - np.array(r["p"][0]))), np.hypot(*(T - np.array(r["p"][-1]))))
                    if bend > 1 / 13 or steep > hill or (sin < 0.5 and tip > 4) or tip < 40 and tip > 4:
                        continue
                    if tip <= 4:                                                 # 接到路头上：那条路得是往前走的，不能掉头
                        o = np.array(r["p"][:3] if np.hypot(*(T - np.array(r["p"][0]))) <= 4 else r["p"][::-1][:3], float)
                        if (o[-1] - o[0]) @ dd[-1] < 0.4 * np.hypot(*(o[-1] - o[0])):
                            continue
                    if (h < 1.0).any():
                        continue
                    if best and base + size(way) + steep * 200 > best[0]:
                        continue
                    trans = [i for c_, i, _, _ in crossing(way[:-1]) if K[i] != K[k]]
                    cost = base + size(way) + homes(way, 9) * 45 + len(trans) * 25 + steep * 200
                    if best is None or cost < best[0]:
                        best = (cost, np.vstack([np.column_stack([q[:, :2], v]), tail_]), way, [(K_, c_) for c_, K_ in low], dict(e=e, slope=round(float(slope), 3), road=r["town"], w=r["w"], L=round(size(way)), sin=round(float(sin), 2), homes=homes(way, 9), steep=round(float(steep), 3)))
        return best

    decks = []
    for d in list(fast):
        ends, mine, cut = [], [], []
        for end in (0, 1):
            if end:
                d["p"] = d["p"][::-1]
            if mouth(d["p"][0]) is not None:
                ends.append("tunnel")
            else:
                got = land(d) or land(d, 0.21) or land(d, 0.21, 900)                              # 山里的路本来就陡，实在没有缓的才用陡的
                if got:
                    d["p"] = got[1]
                    mine.append(got[2])
                    cut += [(i, d["p"][:90]) for i, _ in got[3]]
                    ends.append("road")
                elif d["p"][0, 2] - float(ground(d["p"][0])) < 3:                 # 贴着地、附近又没有路：做成隧道口
                    v = d["p"][0] - d["p"][1]
                    tunnels.append([round(float(d["p"][0, 0]), 3), round(float(d["p"][0, 1]), 3), round(math.atan2(v[1], v[0]), 3), d["w"]])
                    ends.append("tunnel")
                else:
                    ends.append("open")
                print("落地", d["name"], np.round(d["p"][0], 1).tolist(), got and got[4], "代价", got and round(got[0]))
            if end:
                d["p"] = d["p"][::-1]
        if "open" in ends:                                                       # 一头怎么都接不上：整条拆掉，不留断在半空的桥
            for e in (d["p"][0], d["p"][-1]):
                if mouth(e) is not None:
                    tunnels.pop(mouth(e))
            gone.append((d["name"], round(size(d["p"]))))
            fast = [q for q in fast if q is not d]
            continue
        ramps, cuts = ramps + mine, cuts + cut
        q = resample(d["p"], 6.0)
        decks.append(dict(name=d["name"], kind="motorway", w=d["w"], ends=ends, p=np.column_stack([np.round(q[:, :2], 1), np.round(q[:, 2], 2)]).tolist()))
    for i, q in cuts:                                                           # 坡道底下钻不过去的小巷，在两侧断开
        P = resample(np.array(roads[i]["p"], float), 2.0)
        low = q[q[:, 2] - ground(q) < 5.4]
        near = np.min(np.hypot(P[:, None, 0] - low[None, :, 0], P[:, None, 1] - low[None, :, 1]), 1) < 9
        parts = [P[a:b] for a, b in runs(~near) if (b - a) * 2 > 24]
        for k, part in enumerate(parts):
            part = np.round(thin_line(part, 0.22), 1).tolist()
            if k == 0:
                roads[i]["p"] = part
            else:
                roads.append({**roads[i], "p": part})
    roads += [dict(town="高速出入口", w=7.6, main=False, p=np.round(thin_line(w, 0.1), 1).tolist()) for w in ramps]
    doc["roads"], doc["decks"] = junctions(roads), decks + rest
    spans = [dict(town="", w=12.0, p=m.tolist()) for d in fast for m in d.get("new", []) if len(m) > 1] + [dict(town="", w=8.6, p=w.tolist()) for w in ramps] + [dict(town="", w=12.0, p=[q[:2] for q in d["p"][k][:20 if k.start is None else None]]) for d in decks for k in (slice(None, 20), slice(-20, None))]
    print("高架", len(decks), "条，拆掉", gone, "，截断小巷", len(cuts))
    return spans


def mend_roads(doc, z, H, far=230):
    """同名的大路断开不远（场地、水边让出来的口子），在中间找一条走得通的路接上，顺手把路基削平；跨湖大桥两头也接到最近的路。返回新接的几段。"""
    import heapq
    roads, names = doc["roads"], set(doc["towns"])
    line = lambda r: np.array(r["p"], float)
    segs = [(a, b, i) for i, r in enumerate(roads) for a, b in zip(line(r)[:-1], line(r)[1:])]
    A, B, K = np.array([s[0] for s in segs]), np.array([s[1] for s in segs]), np.array([s[2] for s in segs])

    wide = np.array([r["w"] > 6.9 for r in roads])[K]

    def touch(q, own, big=False):                                               # q 离别的路多远、最近点在哪
        w, e = q - A, B - A
        t = np.clip((w * e).sum(1) / ((e ** 2).sum(1) + 1e-9), 0, 1)
        c = A + e * t[:, None]
        d = np.hypot(*(c - q).T) + ((K == own) | (big & ~wide)) * 1e9
        k = int(d.argmin())
        return d[k], c[k], int(K[k])
    tips = []
    for i, r in enumerate(roads):
        p = line(r)
        if r["w"] < 6.9 or r["town"] in names or r["town"] in ("高速出入口", "景点道") or len(p) < 2:
            continue
        for e in (0, 1):
            q, o = (p[-1], p[max(len(p) - 4, 0)]) if e else (p[0], p[min(3, len(p) - 1)])
            if touch(q, i, True)[0] > 5:
                tips.append((i, r["town"], e, q, (q - o) / (np.hypot(*(q - o)) + 1e-9)))
    wet = z < 1.2
    for l in doc["lakes"]:
        a, b, c, d = [int((v - o) // CELL) for v, o in zip(l["box"], (X0, X0, Y0, Y0))] if l.get("box") else (0, N, 0, N)
        s_ = np.s_[max(c - 4, 0):d + 5, max(a - 4, 0):b + 5]
        wet[s_] |= z[s_] < l["level"] + 0.35
    shut = wet.copy()                                                            # 走不得的格子：水、景点场地、温泉、预留地
    X, Y = np.meshgrid(X0 + np.arange(N) * CELL, Y0 + np.arange(N) * CELL)
    own = np.zeros_like(shut)
    for v in doc["sights"].values():
        c, s_ = math.cos(v["yaw"]), math.sin(v["yaw"])
        u, w = (X - v["x"]) * c + (Y - v["y"]) * s_, -(X - v["x"]) * s_ + (Y - v["y"]) * c
        own |= (u > v["box"][0] - 7) & (u < v["box"][1] + 7) & (w > v["box"][2] - 7) & (w < v["box"][3] + 7)
    if doc.get("onsen"):
        own |= np.hypot(X - doc["onsen"]["x"], Y - doc["onsen"]["y"] - 4) < 31
    own |= np.hypot(X - doc["pagoda"]["x"], Y - doc["pagoda"]["y"]) < 90
    blocked = shut | own | kept(X, Y, 20)
    crowd = np.zeros_like(z)
    for x, y in H[:, :2]:
        i, j = int((x - X0) / CELL + .5), int((y - Y0) / CELL + .5)
        crowd[max(j - 1, 0):j + 2, max(i - 1, 0):i + 2] = 2.5
    cell = lambda q: (int(round((q[0] - X0) / CELL)), int(round((q[1] - Y0) / CELL)))
    MOVES = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if math.gcd(a, b) == 1]

    def way(p, q, limit):
        a, b, seen, heap, come = cell(p), cell(q), {}, [], {}
        shut = blocked.copy()
        for c in (a, b):                                                         # 断头本来就贴着场地，起步那两格放行
            shut[c[1] - 2:c[1] + 3, c[0] - 2:c[0] + 3] &= wet[c[1] - 2:c[1] + 3, c[0] - 2:c[0] + 3]
        heapq.heappush(heap, (0, 0.0, a, None))
        while heap:
            _, g, n, m = heapq.heappop(heap)
            if n in come:
                continue
            come[n] = m
            if n == b:
                out = []
                while n:
                    out.append([X0 + n[0] * CELL, Y0 + n[1] * CELL])
                    n = come[n]
                return np.array(out[::-1])
            if g > limit * 6:
                return None
            for dx, dy in MOVES:
                i, j = n[0] + dx, n[1] + dy
                if not (2 < i < N - 3 and 2 < j < N - 3) or shut[j, i] or (i, j) in come or shut[n[1] + dy // 2, n[0] + dx // 2]:
                    continue
                L = math.hypot(dx, dy) * CELL
                rise = abs(z[j, i] - z[n[1], n[0]]) / L
                c = g + L * (1 + 14 * max(0.0, rise - 0.05) + crowd[j, i])
                if c < seen.get((i, j), 1e9):
                    seen[(i, j)] = c
                    heapq.heappush(heap, (c + math.hypot(i - b[0], j - b[1]) * CELL, c, (i, j), n))
        return None
    pairs = sorted((float(np.hypot(*(a[3] - b[3]))), k, m) for k, a in enumerate(tips) for m, b in enumerate(tips[:k]) if a[1] == b[1] and a[0] != b[0])
    used, new = set(), []
    for d, k, m in pairs:
        if d > far or k in used or m in used:
            continue
        a, b = tips[k], tips[m]
        g = (b[3] - a[3]) / (d + 1e-9)
        if a[4] @ g < -0.3 or b[4] @ -g < -0.3:                                  # 得掉头才接得上的不接
            continue
        p0, p1 = a[3] + a[4] * min(12, d / 4), b[3] + b[4] * min(12, d / 4)
        path = way(p0, p1, d) if d > 30 else np.array([p0, p1])
        if path is None:
            print("  没接", a[1], "断口 %.0f 米，走不通" % d, np.round(a[3]).tolist())
            continue
        q = resample(np.vstack([a[3][None], p0[None], path[1:-1] if len(path) > 2 else np.zeros((0, 2)), p1[None], b[3][None]]), 6.0)
        q = resample(soften(q, 14), 6.0)
        L, h = float(np.hypot(*(q[1:] - q[:-1]).T).sum()), height_at(z, q[:, 0], q[:, 1])
        if L > d * 2.4 + 60 or np.abs(np.diff(h)).max() / 6 > 0.55:
            print("  没接", a[1], "断口 %.0f 米，路长 %.0f，最陡 %.2f" % (d, L, np.abs(np.diff(h)).max() / 6), np.round(a[3]).tolist())
            continue
        used |= {k, m}
        new.append(dict(town=a[1], w=min(roads[a[0]]["w"], roads[b[0]]["w"]), main=False, q=q))
        print("接上", a[1], "断口 %.0f 米，新路 %.0f 米" % (d, L), np.round(a[3]).tolist())
    for d in doc["decks"]:                                                       # 桥头到路差几米的
        if d["kind"] == "bridge":
            for e, o in ((d["p"][0], d["p"][1]), (d["p"][-1], d["p"][-2])):
                q, v = np.array(e[:2]), np.array(e[:2]) - np.array(o[:2])
                gap, c, k = touch(q, -1)
                if gap > 4:
                    v = v / np.hypot(*v)
                    t = np.linspace(0, 1, 5)[:, None]
                    new.append(dict(town="桥头", w=7.0, main=False, q=q * (1 - t) ** 2 + 2 * (q + v * gap * .6) * t * (1 - t) + c * t * t))
    if new:
        old = z.copy()
        grade(z, dict(roads=new, rails=[]))
        z[own] = old[own]
        z[wet] = old[wet]
        roads += [dict(town=r["town"], w=r["w"], main=False, p=np.round(thin_line(r["q"], 0.15), 1).tolist()) for r in new]
    return new


def finish_decks(doc, z, H):
    """断开的大路接上，高架收尾；压在新路、新桥、匝道底下的房子去掉，落点文件一起重写。"""
    new = mend_roads(doc, z, H)
    spans = link_decks(doc, z, H) + [dict(town="", w=r["w"] + 1, p=r["q"].tolist()) for r in new]
    kept_ = clear_roads(H, spans, footprints())
    print("让出新桥和匝道的房子", len(H) - len(kept_))
    kept_.astype("<f4").tofile(os.path.join(OUT, "fuji-town.bin"))
    doc["houses"] = len(kept_)
    return kept_


# ============================================================================ 后补的场地
# 2026-12-25 对照小红书的热门机位补的。整张图重跑会让上万栋房子换位置，所以这一批在布局全部定下来以后才放：只压平自己那一块、清掉压着的树和房子，别处一格不动。
# 字段和 SIGHTS 一样，位置直接写世界坐标；都避开了公路、铁轨和湖。只重做这一步：python m5_fuji.py --late <没补过的 assets/fuji 目录>
LATE = {
    "konbini": dict(name="河口湖駅前コンビニ", xy=(5560.2, 6221.8), yaw=-2.997, box=(-22, 22, -22, 16)),                    # 门前马路在 −Y 边外两米，富士山在正 +Y
    "shimoyoshida": dict(name="下吉田駅", rail=("富士急行線", (6497.0, 6557.0), -1), box=(-32, 32, -15, 9.2)),               # 铁轨中线在 v = 11.2，站台贴着 +Y 边
    "yume": dict(name="富士山夢の大橋", xy=(6833.7, -2389.8), yaw=0.155, box=(-16, 16, -46, 40)),                    # −Y 边外是马路，石阶朝 +Y 正对富士山
    "tenku": dict(name="天空の鳥居", xy=(5695.0, 7124.0), yaw=-3.058, box=(-15, 15, -14, 12), view=(12, 60, 10, 0.3), low=150),            # view：看富士山的视野里不长树，从 v0 到 v1，半宽 w + k·(v − v0)
    "momiji": dict(name="もみじ回廊", xy=(5434.0, 6923.0), yaw=-2.999, box=(-15, 15, -48, 48), dig=4.2),
    "nenba": dict(name="西湖いやしの里根場", xy=(3371.0, 5564.0), yaw=0.697, box=(-48, 48, -38, 38), dig=14.0, terraced=True, low=170),               # 坡地：−Y 是坡下、朝富士山，模型自带一级级台地
    "komitake": dict(name="富士山小御嶽神社", xy=(5870.0, 3277.0), yaw=-0.054, box=(-18, 18, -32, 22)),                      # −Y 接五合目停车场
    "otodome": dict(name="音止の滝", xy=(4167.6, 24.9), yaw=-0.5541, box=(-32, 32, -36, 32), dig=6.0, drop=25.2, low=260),           # z=0 是潭面，四周台地高出 drop 米
    "rope_low": dict(name="天上山ロープウェイ 山麓駅", xy=(5695.0, 6435.0), yaw=-3.044, box=(-12, 12, -10, 14), lane=((5706.9, 6436.9), (5776.0, 6447.8), 9)),            # lane：索道底下不长树，两端世界坐标和半宽
    "rope_top": dict(name="天上山ロープウェイ 山頂駅", xy=(5790.0, 6450.0), yaw=-3.067, box=(-16, 16, -18, 16)),
}
# 不压平的地方，只清树和房子。模型由网页按地形铺：chaen 茶园；honcho 是主街两侧（u 沿街、v 离路心）
LATE_SOFT = {
    "chaen": dict(name="大淵笹場", xy=(7077.0, -1493.0), yaw=0.252, box=(-75, 75, -55, 60)),
    "honcho": dict(name="富士吉田 本町通り", street="富士吉田", u=(14.0, 300.0), v=22.0),
}


def late_pad(t):
    if "rail" in t:                                                             # 站台：X 顺着铁轨
        name, near, side = t["rail"]
        q = min((np.array(p, float) for p in t["lines"]), key=lambda q: np.hypot(*(resample(q, 4.0) - near).T).min())
        q = resample(q, 4.0)
        i = int(np.hypot(*(q - near).T).argmin())
        d = (q[i + 8] - q[i - 8]) * side
        d /= np.hypot(*d)
        c = q[i] - np.array([-d[1], d[0]]) * 11.2
        return dict(x=round(float(c[0]), 2), y=round(float(c[1]), 2), yaw=round(math.atan2(d[1], d[0]), 4), box=t["box"])
    return dict(x=t["xy"][0], y=t["xy"][1], yaw=t["yaw"], box=t["box"])


def late_sites(doc, z, H, cov):
    """在成品地图上补场地。z、cov 就地改，返回新的房屋表。"""
    X, Y = np.meshgrid(X0 + np.arange(N) * CELL, Y0 + np.arange(N) * CELL)
    FOOT = np.array(footprints())
    lines = [(r["p"], r["w"] / 2) for r in doc["roads"]] + [(r["p"], 4.0) for r in doc["rails"]] + [([q[:2] for q in d["p"]], d["w"] / 2 + 2) for d in doc["decks"]]
    way = np.concatenate([np.column_stack([q, np.full(len(q), w)]) for p, w in lines for q in [resample(np.array(p, float), 3.0)]])
    keep, moved = np.ones(len(H), bool), np.zeros(len(H), bool)
    size = np.hypot(*FOOT[H[:, 4].astype(int)].T) / 2
    pads = {}
    for tag, t in {**LATE, **{k: v for k, v in LATE_SOFT.items() if "box" in v}}.items():
        p, b, soft = late_pad(dict(t, lines=[r["p"] for r in doc["rails"] if r["name"] == t["rail"][0]]) if "rail" in t else t), t["box"], tag in LATE_SOFT
        s = np.s_[max(0, int((p["y"] - 170 - Y0) / CELL)):int((p["y"] + 170 - Y0) / CELL), max(0, int((p["x"] - 170 - X0) / CELL)):int((p["x"] + 170 - X0) / CELL)]
        x, y, zz = X[s], Y[s], z[s]
        u, v = local(p, x, y)
        out = np.hypot(np.maximum(np.maximum(b[0] - u, u - b[1]), 0), np.maximum(np.maximum(b[2] - v, v - b[3]), 0))
        level = float(zz[out == 0].mean()) - t.get("drop", 0)
        hu, hv = local(p, H[:, 0], H[:, 1])
        gap = np.hypot(np.maximum(np.maximum(b[0] - hu, hu - b[1]), 0), np.maximum(np.maximum(b[2] - hv, hv - b[3]), 0)) - size
        keep &= gap > (0.5 if soft else 1.5)
        if "low" in t:                                                          # 乡下和看山的地方，这么远以内不要高楼
            keep &= ~((gap < t["low"]) & np.isin(H[:, 4].astype(int), [i for i, k in enumerate(doc["kinds"]) if k.startswith("Flat")]))
        if not soft:
            if "rail" in t:                                                     # 站台要和轨面对得上
                level = float(height_at(z, *spot(p, 0, 11.2)))
            near = way[np.hypot(way[:, 0] - p["x"], way[:, 1] - p["y"]) < 190]
            free = np.min([np.hypot(x - a, y - c) - w for a, c, w in near], 0) if len(near) else np.full(x.shape, 99.0)
            k = (1 - smoothstep(3, 24, out)) * np.where(out > 0, smoothstep(1.5, 8.0, free), 1)      # 路和铁轨底下不动
            edge = rim(tag, b) if t.get("dig") else None
            goal = level + (np.where(out > 0, edge(u, v) - 0.10, 0) if edge else 0)
            if edge:                                                            # 棚顶、桌面也会混进“能站的面”里：平地的场地外沿不许抬高，坡地的最多比原来高一米半
                goal = np.where(out > 0, np.minimum(goal, zz + 1.5 if t.get("terraced") or t.get("drop") else level + 0.1), goal)
            new = zz * (1 - k) + goal * k
            if t.get("dig"):
                e = np.minimum(np.minimum(u - b[0], b[1] - u), np.minimum(v - b[2], b[3] - v))
                q = smoothstep(4.0, 7.0, e) if t.get("drop") else None      # 有落差的：里面贴着台地边缘走，再往里才藏下去
                new = np.where(e > 0, new - t["dig"] * smoothstep(0.5, 7.0, e) if q is None else level + (edge(u, v) - 0.5) * (1 - q) - t["dig"] * q, new)
            z[s] = new
            moved |= keep & (gap < 27)
            pads[tag] = dict(p, z=round(level, 2))
        cu, cv = local(p, X[s][:-1, :-1] + 3, Y[s][:-1, :-1] + 3)
        part = cov[s[0].start:s[0].stop - 1, s[1].start:s[1].stop - 1]
        within = lambda m: (cu > b[0] - m) & (cu < b[1] + m) & (cv > b[2] - m) & (cv < b[3] + m)
        part[..., 1][within(4 if soft else 7)] = 0
        if "lane" in t:
            a, d, half = np.array(t["lane"][0]), np.subtract(t["lane"][1], t["lane"][0]), t["lane"][2]
            wx, wy = X[s][:-1, :-1] + 3, Y[s][:-1, :-1] + 3
            q = np.clip(((wx - a[0]) * d[0] + (wy - a[1]) * d[1]) / (d @ d), 0, 1)
            part[..., 1][np.hypot(wx - a[0] - d[0] * q, wy - a[1] - d[1] * q) < half] = 0
        if "view" in t:
            v0, v1, w0, k0 = t["view"]
            part[..., 1][(cv > v0) & (cv < v1) & (np.abs(cu) < w0 + k0 * (cv - v0))] = 0
        if not soft:
            part[..., 0][within(1)] = 0
        else:
            pads[tag] = dict(p, z=round(level, 2), soft=True)
    st = LATE_SOFT["honcho"]                                                    # 主街两侧腾出来
    r = next(r for r in doc["roads"] if r["town"] == st["street"] and r["main"])
    a, d = np.array(r["p"][0], float), np.array(r["p"][-1], float) - np.array(r["p"][0], float)
    d /= np.hypot(*d)
    hu, hv = (H[:, :2] - a) @ d, (H[:, :2] - a) @ np.array([-d[1], d[0]])
    keep &= ~((hu > st["u"][0] - 4) & (hu < st["u"][1] + 4) & (np.abs(hv) < st["v"]))
    H = H.copy()
    for i in np.flatnonzero(moved & keep):                                      # 裙坡上的房子跟着新地面落地
        w, q = FOOT[int(H[i, 4])]
        H[i, 2] = float(height_at(z, H[i, 0] + np.array([-1, 1, -1, 1]) * w * .45, H[i, 1] + np.array([-1, -1, 1, 1]) * q * .45).min()) + 0.12
    old, H = H, H[keep]
    rows = os.path.join(HERE, "geo", "honcho.json")                             # 新街的店面由 m16_honcho.py 排好：[x, y, z, 朝向, 房型名, 色调]
    if os.path.exists(rows):
        L = json.load(open(rows, encoding="utf-8"))
        doc["kinds"] = doc["kinds"] + [k for k in L["kinds"] if k not in doc["kinds"]]
        H = np.concatenate([H, np.array([[*q[:4], float(doc["kinds"].index(q[4])), q[5]] for q in L["rows"]], float)])
    keys = ("x", "y", "z", "yaw", "box")
    doc["sights"].update({k: dict(name=LATE[k]["name"], **{q: p[q] for q in keys}, **{q: LATE[k][q] for q in ("dig", "terraced") if q in LATE[k]}, **planted(k, p)) for k, p in pads.items() if k in LATE})
    for k in ("oshino", "shiraito"):                                            # 这两处改过模型，树、人、草坪重新读
        doc["sights"][k].update(planted(k, doc["sights"][k]))
    doc["late"] = {**{k: dict(name=LATE_SOFT[k]["name"], **{q: p[q] for q in keys}) for k, p in pads.items() if k in LATE_SOFT},
                   "honcho": dict(name=st["name"], a=[round(float(q), 2) for q in a], d=[round(float(q), 5) for q in d], u=list(st["u"]), half=r["w"] / 2)}
    doc["houses"] = len(H)
    print("后补场地", {k: (p["x"], p["y"], p["z"]) for k, p in pads.items()}, "清掉房子", len(old) - int(keep.sum()), "落地", int((moved & keep).sum()))
    return H


def footprints():
    """每种房屋的占地（宽, 深），直接量 m5_town.py、m5_more.py 导出的近景资产。"""
    doc = {o["name"]: o for k in ("jtown", "jshops") for o in json.load(open(os.path.join(OLD, "m4", k + ".json"), encoding="utf-8"))["objects"]}
    size = lambda o, k: max(q["max"][k] for q in o["parts"]) - min(q["min"][k] for q in o["parts"])
    return [(round(size(doc[k], 0), 2), round(size(doc[k], 1), 2)) for k in KINDS]


def views(g, roads):
    """五张参考图对应的机位（世界坐标）。"""
    z = g["z"]
    top = [CX, CY, round(3776 * ZS, 1)]
    h = lambda x, y: float(height_at(z, x, y))
    d = g["places"]["deck"]
    out = {"F01": dict(eye=[d["x"] + (CX - d["x"]) * 0.00048, d["y"] + (CY - d["y"]) * 0.00048, d["z"] + 2.0], look=[CX, CY, 800], fov=39)}
    x, y = world(26.3, -7.6)
    out["F02"] = dict(eye=[round(x, 1), round(y, 1), round(h(x, y) + 26, 1)], look=[CX, CY, 560], fov=16)
    main = max((r for r in roads if r["town"] == "富士市" and r["main"]), key=lambda r: len(r["p"]))["p"]
    x, y = min(main, key=lambda q: abs(math.hypot(CX - q[0], CY - q[1]) - 5240))
    out["F03"] = dict(eye=[x, y, round(h(x, y) + 7.5, 1)], look=[CX, CY, 560], fov=31)
    x, y = world(2.45, 19.2)                                  # 从北岸朝山走到水边为止
    l, dx, dy = math.hypot(CX - x, CY - y), CX - x, CY - y
    wet = lambda a, b: g["wet"][int((b - Y0) / CELL), int((a - X0) / CELL)] > 0 and h(a, b) < 831 * ZS - 0.1
    r = next(q for q in np.arange(0, 900, 1.0) if wet(x + dx / l * q, y + dy / l * q)) - 2.5
    x, y = x + dx / l * r, y + dy / l * r
    out["F04"] = dict(eye=[round(x, 1), round(y, 1), round(831 * ZS + 1.9, 1)], look=[CX, CY, 560], fov=34)
    # 山中湖东岸（平野往南，躲开湖尾的窄湾）：隔着主湖面看山
    x, y = 9330.0, 5246.0
    l, dx, dy = math.hypot(CX - x, CY - y), CX - x, CY - y
    wet = lambda a, b: g["wet"][int((b - Y0) / CELL), int((a - X0) / CELL)] == 5 and h(a, b) < 980 * ZS - 0.1
    r = next(q for q in np.arange(0, 900, 1.0) if wet(x + dx / l * q, y + dy / l * q)) - 2.5
    out["F06"] = dict(eye=[round(x + dx / l * r, 1), round(y + dy / l * r, 1), round(980 * ZS + 1.9, 1)], look=[CX, CY, 600], fov=34, lake="山中湖")
    out["F04"]["lake"] = "河口湖"
    x, y = world(-13.5, -21.5)
    out["F05"] = dict(eye=[round(x, 1), round(y, 1), 3900.0], look=[CX + 160, CY - 120, 140], fov=44)
    return out, top


def onsen_site(g, cov, views_):
    """河口湖北岸的温泉旅馆：湖正好隔在旅馆和富士山之间。垫出前庭和本馆的平台，南边庭院底下压低（庭院自带石垣和地面），
    再从大门铺一条小路接到湖北的公路上。"""
    z, X, Y, p = g["z"], X0 + np.arange(N) * CELL, (Y0 + np.arange(N) * CELL)[:, None], g["pads"]["onsen"]
    level = next(l for l in g["lakes"] if l["name"] == "河口湖")["level"]
    o, yaw, top = np.array([p["x"], p["y"]]), p["yaw"], level + 4.2
    at = lambda a, b: spot(p, a, b)
    z[:] = flatten(z, X, Y, *at(0, 20), (25, 22), 26, top - 0.25, yaw)
    z[:] = flatten(z, X, Y, *at(0, -17), (25, 10.5), 5, level + 0.3, yaw)
    street = np.concatenate([resample(np.array(r["p"], float), 2.0) for r in g["roads"]])
    street = street[~in_pads({"onsen": p}, street[:, 0], street[:, 1], 0.5)]
    line = branch(np.array([at(-5, 41), at(3, 49)]), street)
    d = np.min([np.hypot(X - x, Y - y) for x, y in resample(line, 6.0)], 0)
    clear = np.maximum(1 - smoothstep(6, 20, d), 1 - smoothstep(30, 60, np.hypot(X - at(0, 6)[0], Y - at(0, 6)[1])))
    cov[..., 1] = (cov[..., 1] * (1 - clear[:-1, :-1])).astype(np.uint8)
    return dict(onsen=dict(x=round(float(o[0]), 2), y=round(float(o[1]), 2), z=round(top, 2), yaw=round(yaw, 4), path=[[round(float(u), 1), round(float(v), 1)] for u, v in line]))


def cached(part, make):
    """地形和覆盖要算半分钟。它们的代码没变时直接用系统临时目录里上次的结果，只重算布局。"""
    me = open(os.path.abspath(__file__), encoding="utf-8").read()
    src = me[:me.index("# ============================================================================ " + part)] + open(W.__file__, encoding="utf-8").read()
    tag = "windbay-m5-%s-" % hashlib.sha1(part.encode()).hexdigest()[:6]
    f = os.path.join(tempfile.gettempdir(), tag + hashlib.sha1(src.encode()).hexdigest()[:16] + ".pkl")
    if not os.path.exists(f):
        out = make()
        with open(f + ".part", "wb") as h:
            pickle.dump(out, h, protocol=5)
        os.replace(f + ".part", f)
        for old in os.listdir(tempfile.gettempdir()):                       # 只留最新一份，一份有两百多 MB
            if old.startswith(tag) and old != os.path.basename(f):
                os.remove(os.path.join(tempfile.gettempdir(), old))
        return out
    with open(f, "rb") as h:
        return pickle.load(h)


def main():
    g = cached("覆盖", lambda: {k: v.astype(np.float32) if isinstance(v, np.ndarray) and v.dtype == np.float64 else v for k, v in build().items()})
    cov = cached("城镇：街区", lambda: cover(g)[0])
    cov, z = cov.copy(), g["z"]
    g["forest"] = cov[..., 1] / 255.0
    _lakes[:] = g["lakes"]
    X, Y = np.meshgrid(X0 + np.arange(N) * CELL, Y0 + np.arange(N) * CELL)
    g["pads"] = pads_of(g)
    g["net"] = net = network(g)
    grade(z, net)
    g["decks"] = raise_decks(z, net)
    sight_ground(z, X, Y, g["pads"])
    for road, r in (("登山公路", 27), ("富士宫口登山公路", 25)):                  # 五合目：山坡上垫出一块停车场
        e = next(q for q in net["roads"] if q["town"] == road)["q"][-1]
        k = 1 - smoothstep(r, r + 34, np.hypot(X - e[0], Y - e[1]))
        z[:] = z * (1 - k) + float(height_at(z, *e)) * k
    keep_out(z, "height")
    H, roads = towns(g)
    roads.sort(key=lambda r: list(TOPS).index(r["town"]) if r["town"] in TOPS else 9)      # 稳定排序：终点段仍在各自最前
    g["roads"] = roads
    v, top = views(g, roads)
    for k in ("F04", "F06"):
        x, y, lv = *v[k]["eye"][:2], next(l["level"] for l in g["lakes"] if l["name"] == v[k]["lake"])
        f = np.array([CX - x, CY - y]) / math.hypot(CX - x, CY - y)
        u, q = (X - x) * f[0] + (Y - y) * f[1], -(X - x) * f[1] + (Y - y) * f[0]
        k2 = (1 - smoothstep(24, 60, np.hypot(np.maximum(np.abs(u + 12) - 6, 0), q * 0.8))) * smoothstep(3.0, -4.0, u)
        z[:] = z * (1 - k2) + np.clip(z, lv + 0.45, lv + 0.45 + 0.055 * np.maximum(-u, 0)) * k2
        ahead = [float(height_at(z, x + f[0] * r, y + f[1] * r)) < lv - 0.3 for r in range(300, 561, 20)]
        near = [float(height_at(z, x + a, y + b)) for a in range(-18, 19, 6) for b in range(-18, 19, 6) if a * f[0] + b * f[1] < -4]
        print(k, v[k]["lake"], [round(x, 1), round(y, 1)], "前方 300–560 米水面 %d/%d" % (sum(ahead), len(ahead)), "岸上高差", round(max(near) - min(near), 2))
    g["places"].update(onsen_site(g, cov, v))
    keep_out(z, "height")
    cov[..., 0][in_pads(g["pads"], X[:-1, :-1] + 3, Y[:-1, :-1] + 3, 1)] = 0                       # 也不要城里那种踩秃的野地
    cov[..., 1][in_pads(g["pads"], X[:-1, :-1] + 3, Y[:-1, :-1] + 3, 7)] = 0                       # 场地里的树由景点自己种
    keep_out(cov, "cover")
    rails = [dict(name=r["name"], p=np.round(thin_line(r["q"], 0.12), 1).tolist()) for r in net["rails"]]
    os.makedirs(OUT, exist_ok=True)
    lo, hi = -40.0, 1100.0
    np.clip(np.round((z - lo) / (hi - lo) * 65535), 0, 65535).astype("<u2").tofile(os.path.join(OUT, "fuji-height.bin"))
    cov.tofile(os.path.join(OUT, "fuji-cover.bin"))
    far = far_grid()
    np.clip(np.round((far["z"] - lo) / (hi - lo) * 65535), 0, 65535).astype("<u2").tofile(os.path.join(OUT, "fuji-far.bin"))
    H.astype("<f4").tofile(os.path.join(OUT, "fuji-town.bin"))
    doc = dict(note="由 scripts/m5_fuji.py 生成，不要手改", x0=X0, y0=Y0, cell=CELL, n=N, zmin=lo, zmax=hi, summit=top, zs=ZS, far=dict(file="fuji-far.bin", x=FAR_X, y=FAR_Y, cell=FAR_CELL, n=FAR_N), height="fuji-height.bin", cover="fuji-cover.bin", town="fuji-town.bin", houses=len(H), kinds=KINDS,
               big=[n for n in TOWNS if not hamlet(n)], towns={n: [round(float(c), 1) for c in world(*t["core"])] for n, t in TOWNS.items()}, lakes=g["lakes"], views=v, roads=roads, rails=rails, decks=g["decks"], tunnels=[[round(float(q), 3) for q in t] for t in net["tunnels"]],
               sights={k: dict(name=SIGHTS[k]["name"], **{q: p[q] for q in ("x", "y", "z", "yaw", "box")}, **({"dig": SIGHTS[k]["dig"]} if SIGHTS[k].get("dig") else {}), **planted(k, p)) for k, p in g["pads"].items() if k != "onsen"}, keep={k: dict(name=q["name"], box=q["box"]) for k, q in KEEP.items()},
               credit="高程 Copernicus DEM GLO-30 © DLR / Airbus，由欧盟与 ESA 提供；道路、铁路、湖岸 © OpenStreetMap contributors, Overture Maps Foundation（ODbL）", **g["places"])
    H = late_sites(doc, z, finish_decks(doc, z, H), cov)
    H.astype("<f4").tofile(os.path.join(OUT, "fuji-town.bin"))
    cov.tofile(os.path.join(OUT, "fuji-cover.bin"))
    np.clip(np.round((z - lo) / (hi - lo) * 65535), 0, 65535).astype("<u2").tofile(os.path.join(OUT, "fuji-height.bin"))
    with open(os.path.join(OUT, "fuji.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    for tag in KEEP:                                                            # 保留区一格都不许变
        d = np.load(os.path.join(HERE, "geo", "keep_%s.npz" % tag))
        a, b, c, e = KEEP[tag]["box"]
        i0, i1, j0, j1 = int((a - X0) / CELL), int((b - X0) / CELL) + 1, int((c - Y0) / CELL), int((e - Y0) / CELL) + 1
        got = np.fromfile(os.path.join(OUT, "fuji-height.bin"), "<u2").reshape(N, N)[j0:j1, i0:i1]
        old = d["raw"][j0 - int(d["j"]):j1 - int(d["j"]), i0 - int(d["i"]):i1 - int(d["i"])]
        near = [r["town"] for r in roads if kept(*np.array(r["p"]).T).any()]
        if not np.array_equal(got, old) or near or kept(H[:, 0], H[:, 1]).any():
            raise SystemExit("保留区「%s」被动到了：高度差 %d 格，路 %s，房子 %d" % (KEEP[tag]["name"], int((got != old).sum()), near[:3], int(kept(H[:, 0], H[:, 1]).sum())))
        print("保留区", KEEP[tag]["name"], "原样未动，", got.size, "格")
    print("山顶", round(float(z.max()), 1), "房屋", len(H), "路段", len(roads), "塔", g["places"]["pagoda"], "机位", {k: q["eye"] for k, q in v.items()})
    for l in g["lakes"]:
        print("湖", l["name"], l["level"], l["box"])
    print("路网", round(sum(math.dist(a, b) for r in roads for a, b in zip(r["p"][:-1], r["p"][1:])) / 1000, 1), "km，铁路", len(rails), "高架", len(g["decks"]), "洞口", len(net["tunnels"]))
    if "--check" in sys.argv:
        check(sys.argv[sys.argv.index("--check") + 1], g, cov, H)
    return g


def check(folder, g, cov, H):
    """粗略俯视图，只供自查。"""
    import struct
    import zlib
    os.makedirs(folder, exist_ok=True)
    z = g["z"][:-1, :-1]
    gy, gx = np.gradient(g["z"], CELL)
    n = 1 / np.sqrt(1 + gx * gx + gy * gy)
    lit = np.clip((gx * 0.52 + gy * 0.52 + 0.68) * n, 0, 1)[:-1, :-1, None]
    c = np.where(z[..., None] < 0, [40, 110, 140], [120, 165, 70]).astype(float)
    a = cov / 255.0
    c = c * (1 - a[..., 1:2]) + np.array([38, 78, 52]) * a[..., 1:2]
    m = np.where(a[..., 2:3] < 0.5, a[..., 2:3] / 0.45, 0)
    c = c * (1 - m) + np.array([190, 160, 95]) * m
    rock = np.clip((z[..., None] - 560) / 90, 0, 1)
    c = c * (1 - rock) + np.array([110, 92, 92]) * rock
    s = (a[..., 0:1] > 0.5)
    c = np.where(s, [246, 248, 252], c)
    c = c * (0.42 + 0.75 * lit)
    c[(g["wet"][:-1, :-1] > 0) & (z < 246)] = [70, 130, 170]
    ix, iy = ((H[:, 0] - X0) / CELL).astype(int), ((H[:, 1] - Y0) / CELL).astype(int)
    c[iy, ix] = [205, 190, 180]
    im = np.clip(c, 0, 255).astype(np.uint8)[::-1]
    raw = b"".join(b"\0" + r.tobytes() for r in im)
    ch = lambda t, p: struct.pack(">I", len(p)) + t + p + struct.pack(">I", zlib.crc32(t + p))
    open(os.path.join(folder, "map.png"), "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", im.shape[1], im.shape[0], 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b""))


def late_only(src):
    """只补后补的场地：src 是没补过的那份 assets/fuji。"""
    doc = json.load(open(os.path.join(src, "fuji.json"), encoding="utf-8"))
    raw = np.fromfile(os.path.join(src, "fuji-height.bin"), "<u2").reshape(N, N)
    z0 = raw / 65535 * (doc["zmax"] - doc["zmin"]) + doc["zmin"]
    z, cov = z0.copy(), np.fromfile(os.path.join(src, "fuji-cover.bin"), np.uint8).reshape(N - 1, N - 1, 4)
    H = late_sites(doc, z, np.fromfile(os.path.join(src, "fuji-town.bin"), "<f4").reshape(-1, 6), cov)
    os.makedirs(OUT, exist_ok=True)
    now = np.clip(np.round((z - doc["zmin"]) / (doc["zmax"] - doc["zmin"]) * 65535), 0, 65535).astype("<u2")
    now[z == z0] = raw[z == z0]                                                 # 没碰过的格子原样写回
    open(os.path.join(OUT, "fuji-far.bin"), "wb").write(open(os.path.join(src, "fuji-far.bin"), "rb").read())
    now.tofile(os.path.join(OUT, "fuji-height.bin"))
    cov.tofile(os.path.join(OUT, "fuji-cover.bin"))
    H.astype("<f4").tofile(os.path.join(OUT, "fuji-town.bin"))
    with open(os.path.join(OUT, "fuji.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    if "--late" in sys.argv:
        late_only(sys.argv[sys.argv.index("--late") + 1])
    elif "--decks" in sys.argv:                                                   # 只重做高架的收尾：读一份没收过尾的 fuji.json、fuji-town.bin、fuji-height.bin 所在目录
        SRC = sys.argv[sys.argv.index("--decks") + 1]
        doc = json.load(open(os.path.join(SRC, "fuji.json"), encoding="utf-8"))
        raw = np.fromfile(os.path.join(SRC, "fuji-height.bin"), "<u2").reshape(N, N)
        z = raw / 65535 * (doc["zmax"] - doc["zmin"]) + doc["zmin"]
        finish_decks(doc, z, np.fromfile(os.path.join(SRC, "fuji-town.bin"), "<f4").reshape(-1, 6))
        with open(os.path.join(OUT, "fuji.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        np.clip(np.round((z - doc["zmin"]) / (doc["zmax"] - doc["zmin"]) * 65535), 0, 65535).astype("<u2").tofile(os.path.join(OUT, "fuji-height.bin"))
    else:
        main()
