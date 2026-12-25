"""《风过青湾》M4 布局：房屋、樱花、路、羊群、机位的唯一出处。Blender 装配和网页漫游都读它写出的 site.json。

    <Blender 自带的 python3 或任何带 numpy 的 python3> m4_site.py      # 重新生成 网页预览/public/roam/site.json
坐标为世界坐标（米，Z 朝上）；yaw 为弧度，0 = 正面朝南（-Y），正值向东偏。z 是落地高度，按房基四角取。
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
N = 1401
_raw = np.fromfile(os.path.join(BASE, "Godot版", "data", "height.bin"), np.float32, count=N * N * 2)
G, WT = _raw[:N * N].reshape(N, N), _raw[N * N:].reshape(N, N)


def h(x, y):
    gx, gy = (np.asarray(x, float) + 1400) / 2, (np.asarray(y, float) + 1400) / 2
    ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    fx, fy = gx - ix, gy - iy
    return (G[iy, ix] * (1 - fx) + G[iy, ix + 1] * fx) * (1 - fy) + (G[iy + 1, ix] * (1 - fx) + G[iy + 1, ix + 1] * fx) * fy


def water(x, y):
    return WT[np.round((np.asarray(y, float) + 1400) / 2).astype(int), np.round((np.asarray(x, float) + 1400) / 2).astype(int)]


def slope(x, y):
    return float(math.hypot(h(x + 2, y) - h(x - 2, y), h(x, y + 2) - h(x, y - 2)) / 4)


# 名称、位置、朝向（度）、占地（宽, 深）。z 取四角里的高点再抬一点，低的一侧由石基补齐
BUILD = [
    ("cottage", -62, -14, 8, (8.4, 5.2)), ("barn", -76, -21, 4, (6.0, 4.4)), ("loghouse", -98, 22, -12, (7.6, 5.6)),
    ("farmhouse", -122, 52, -8, (9.0, 5.6)), ("mill", -34, 78, 62, (8.0, 6.4)), ("cottage2", -88, 78, 5, (7.6, 5.0)),
    ("hut", -168, -38, -20, (4.6, 3.6)), ("windmill", -124, -66, 40, (6.4, 6.4)),
]


def buildings():
    out = []
    for name, x, y, deg, (w, d) in BUILD:
        a = math.radians(deg)
        c = [(x + sx * w / 2 * math.cos(a) - sy * d / 2 * math.sin(a), y + sx * w / 2 * math.sin(a) + sy * d / 2 * math.cos(a)) for sx in (-1, 1) for sy in (-1, 1)]
        z = [float(h(*p)) for p in c]
        out.append(dict(pack=name, x=x, y=y, z=round(max(z) + 0.06, 2), yaw=round(a, 4), w=w, d=d, drop=round(max(z) - min(z), 2)))
    return out


def bridge():
    """桥：跨在 (-17, 104) 一带，垂直于河道；两端落在两岸高处。"""
    c, best = np.array([-18.0, 104.0]), None
    for deg in range(-40, 60, 2):
        d = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])
        t = np.arange(-24, 24, 0.5)
        p = c + t[:, None] * d
        wet = water(p[:, 0], p[:, 1]) > h(p[:, 0], p[:, 1]) + 0.02
        n = wet.sum()
        if n and (best is None or n < best[0]):
            best = (n, deg, float(t[wet].min()), float(t[wet].max()), d)
    n, deg, t0, t1, d = best
    mid = c + d * (t0 + t1) / 2
    a, b = mid - d * ((t1 - t0) / 2 + 3.2), mid + d * ((t1 - t0) / 2 + 3.2)
    return dict(pack="bridge", x=round(float(mid[0]), 2), y=round(float(mid[1]), 2), yaw=round(math.radians(deg), 4), water=round(float(water(*mid)), 2),
                span=round(t1 - t0, 1), za=round(float(h(*a)), 2), zb=round(float(h(*b)), 2))


PATHS = [
    dict(w=1.7, p=[(-4, -74), (-12, -58), (-24, -46), (-40, -36), (-54, -28), (-66, -27), (-69.5, -20), (-69, -8), (-74, 8), (-80, 22), (-80, 38)]),
    dict(w=1.3, p=[(-54, -28), (-60, -22), (-62.5, -18.6)]),
    dict(w=1.2, p=[(-80, 22), (-90, 15), (-98.5, 16.5)]),
    dict(w=1.3, p=[(-80, 38), (-96, 42), (-112, 44), (-121, 47)]),
    dict(w=1.3, p=[(-80, 38), (-84, 56), (-87.6, 73)]),
    dict(w=1.6, p=[(-80, 38), (-64, 50), (-52, 64), (-44, 82), (-40, 92), (-30, 101)]),
    dict(w=1.4, p=[(-6, 108), (8, 106), (22, 92), (32, 70), (34, 44), (42, 16), (50, -8), (62, -26)]),
    dict(w=1.2, p=[(-66, -27), (-84, -38), (-100, -48), (-114, -58), (-121, -63)]),
    dict(w=1.1, p=[(-24, -46), (-28, -28), (-32, -10), (-33, 2)]),
]


def cherries():
    """巨樱 1 棵；河两岸各一排，枝条伸向水面；村口和院边零星几棵。kind 0 = 巨樱，1–3 = 三种树形。"""
    out = [dict(x=-35.5, y=9.5, s=1.0, yaw=0.6, kind=0)]
    rng = np.random.default_rng(20261224)
    ok = lambda x, y, r: all((x - c["x"]) ** 2 + (y - c["y"]) ** 2 > r * r for c in out) and all(
        (x - b[1]) ** 2 + (y - b[2]) ** 2 > (max(b[4]) * 0.5 + 4.2) ** 2 for b in BUILD) and math.hypot(x + 18, y - 104) > 13
    for side in (-1, 1):
        y = -34.0 if side < 0 else -8.0
        while y < 176:
            xs = np.arange(-90, 60, 0.5)
            wet = water(xs, np.full_like(xs, y)) > h(xs, np.full_like(xs, y)) + 0.02
            if wet.any():
                x = (xs[wet].min() if side < 0 else xs[wet].max()) + side * rng.uniform(5.0, 8.5)
                if ok(x, y, 7.5) and slope(x, y) < 0.62:
                    out.append(dict(x=round(float(x), 1), y=round(y, 1), s=round(rng.uniform(0.82, 1.18), 2), yaw=round(rng.uniform(0, 6.28), 2), kind=int(rng.integers(1, 4))))
            y += rng.uniform(8.0, 13.0)
    for x, y, s, k in ((-9, -36, 1.05, 2), (4, -58, 0.9, 3), (-72, 18, 0.9, 2), (-90, 34, 1.0, 1), (-70, 44, 1.05, 3), (-106, 40, 0.92, 2), (-76, 72, 1.0, 1), (-60, 60, 0.95, 3),
                       (-104, 82, 1.05, 2), (-110, -50, 0.95, 3), (-13, -13, 0.9, 1), (-134, 62, 0.95, 1), (-50, 4, 0.88, 3)):
        if ok(x, y, 6.0):
            out.append(dict(x=x, y=y, s=s, yaw=round(rng.uniform(0, 6.28), 2), kind=k))
    for c in out:
        c["z"] = round(float(h(c["x"], c["y"])), 2)
    return out


def site():
    br = bridge()
    return dict(
        note="由 scripts/m4_site.py 生成，不要手改", spawn=dict(x=-27.2, y=-43.2, yaw=2.04, pitch=0.035),  # 岔路口过一点、走出橡树影子的地方：抬头就是主屋、羊群、巨樱和双峰。pitch 为镜头初始俯仰（弧度）
        buildings=buildings(), bridge=br, paths=PATHS, cherries=cherries(),
        flock=dict(x=-43, y=-22, rx=13, ry=7, n=34, shepherd=[-50.5, -20.5], dog=[-46, -27]),
        horses=dict(x=-90, y=-3, rx=8, ry=8, items=[["TROUGH", -96.2, -8.6, 1.45], ["HITCH", -84.6, 6.6, 0.12]]),  # 谷仓西北的马场：中心、半径；水槽、拴马桩的位置和朝向
        plaza=dict(x=-80, y=33, r=5.5), pier=dict(x=0, y=0), protect=[dict(x=51, y=-84, r=16), dict(x=70, y=-84, r=8)],
        cams=dict(hero=dict(eye=[-11.8, -59.2, 34.3], look=[-46, 1, 46.0], fov=42), village=dict(eye=[-5, -150, 50], look=[-60, 10, 38], fov=45), aerial=dict(eye=[70, -170, 105], look=[-50, 40, 36], fov=48)))


if __name__ == "__main__":
    s = site()
    # 码头：主屋以东、水流平缓处的西岸
    y = 34.0
    xs = np.arange(-60, 60, 0.25)
    wet = water(xs, np.full_like(xs, y)) > h(xs, np.full_like(xs, y)) + 0.02
    s["pier"] = dict(x=round(float(xs[wet].min()), 2), y=y, yaw=round(math.pi / 2, 4), water=round(float(water(xs[wet].min() + 3, y)), 2), z=round(float(h(xs[wet].min() - 1.5, y)), 2))
    out = os.path.join(BASE, "网页预览", "public", "roam", "site.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    print("写出", out, "樱花", len(s["cherries"]), "桥", s["bridge"], "码头", s["pier"])
    for b in s["buildings"]:
        print(b)
