"""《风过青湾》M7：把每种房型一楼的门窗位置导出给网页的室内模块（roam/rooms.json）。改了 m5_town.py 的房子、重新导出普通版或精细版资产包以后重跑。

    Blender -b --factory-startup --python-exit-code 1 --python m7_openings.py

不建新模型：照常调用 m5_town / m5_more 的盖房函数，只在画门窗时记下它落在哪面墙、多高多宽。
每条：[类别, 中心 x, 中心 y, 朝外的方向角, 宽, 下沿 z, 高]；坐标是房子自己的（与 fuji-town.bin 的朝向一致，正面朝 −Y）。
另外把墙外五米以下的东西（花盆、长凳、台阶、空调、屋檐，普通版和精细版合在一起）烘成小盒子写进 skirt，网页摆院子时拿它躲房子：
一串整数，六个一组 [x0, x1, y0, y1, z0, z1]，单位是十厘米。读的是导出好的资产包，不用等网页下载精细版。
"""
import importlib.util
import json
import math
import os
import sys

import numpy as np

S = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m5_more", S + "/m5_more.py")
X5 = importlib.util.module_from_spec(spec)
sys.modules["m5_more"] = X5
spec.loader.exec_module(X5)
T = X5.T
LOW = 2.3                                                              # 下沿低于这个高度才算一楼
rec = []


def spy(kind, fn, z_at, h_at):
    def go(a, x, *p, **k):
        z = k.get("z", p[z_at] if z_at is not None and len(p) > z_at else 0.0)
        w = k.get("w", p[1 if z_at == 0 else 0] if len(p) > (1 if z_at == 0 else 0) else 0.95)
        h = k.get("h", p[h_at] if len(p) > h_at else 2.10)
        R, t = a.st[-1]
        c = R @ [x + w / 2, 0.0, z] + t
        n = R @ [0.0, -1.0, 0.0]
        if c[2] < LOW:
            rec.append([kind, round(float(c[0]), 2), round(float(c[1]), 2), round(math.atan2(n[1], n[0]), 3), round(float(w), 2), round(float(c[2]), 2), round(float(h), 2)])
        return fn(a, x, *p, **k)
    return go


T.window, T.door, T.lattice_door = spy("win", T.window, 0, 2), spy("door", T.door, 2, 1), spy("lattice", T.lattice_door, 2, 1)
X5.K.stage(floor=None)
X5.mats()
out = {}

WEB = os.path.join(os.path.dirname(S), "网页预览", "public")
GRID, HALF, LAYERS = 0.1, 200, (-0.3, 0.25, 1.0, 2.0, 3.2, 5.0)        # 平面一格十厘米；高度分五段，每段里再记实际的上下沿


def load(name):
    with open(f"{WEB}/assets/m4/{name}.json", encoding="utf-8") as h:
        doc = json.load(h)
    with open(f"{WEB}/assets/m4/{doc['bin']}", "rb") as h:
        return doc, h.read()


PACKS = [load(n) for n in ("jtown", "jshops", "jtown_hd", "jshops_hd")]


def cloud(name):
    """这种房型所有版本的表面点（房子自己的坐标，五厘米一个），加上碰撞盒里头（免得以为屋里是空地）。"""
    pts = []
    for doc, raw in PACKS:
        o = next((o for o in doc["objects"] if o["name"] == name), None)
        if not o:
            continue
        for p in o["parts"]:
            lo, hi = np.array(p["min"]), np.array(p["max"])
            v = lo + np.frombuffer(raw, np.uint16, p["v"] * 3, p["position"]).reshape(-1, 3) * (hi - lo) / 65535
            t = v[np.frombuffer(raw, {"u16": np.uint16, "u32": np.uint32}[p["it"]], p["n"], p["index"]).reshape(-1, 3)]
            t = t[t[:, :, 2].min(1) < LAYERS[-1]]
            n = np.maximum(1, np.ceil(np.linalg.norm(t[:, [1, 2, 0]] - t, axis=2).max(1) / 0.05)).astype(int)
            for m in np.unique(n):
                i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
                k = i + j <= m
                u, w = (i[k] / m)[None, :, None], (j[k] / m)[None, :, None]
                q = t[n == m]
                pts.append((q[:, None, 0] * (1 - u - w) + q[:, None, 1] * u + q[:, None, 2] * w).reshape(-1, 3))
        for c in doc.get("cols", []):
            if c["name"].startswith(f"COL_{name}_"):
                ax = [np.arange(-h + 0.05, h, 0.09) for h in c["h"]]
                g, a = np.stack(np.meshgrid(*ax), -1).reshape(-1, 3), c.get("yaw", 0)
                x, y = g[:, 0] * math.cos(a) - g[:, 1] * math.sin(a), g[:, 0] * math.sin(a) + g[:, 1] * math.cos(a)
                pts.append(np.stack([x, y, g[:, 2]], 1) + np.array(c["c"]) - np.array(o["matrix"][12:15]))
    return np.concatenate(pts)


def tiles(m):
    """一层格子拆成矩形：每次取最大的一块。"""
    m, res = m.copy(), []
    while m.any():
        best, tall = (0,), np.zeros(m.shape[1], int)
        for x in range(m.shape[0]):
            tall, st = np.where(m[x], tall + 1, 0), []
            for y, h in enumerate([*tall.tolist(), 0]):
                s = y
                while st and st[-1][1] >= h:
                    s, hh = st.pop()
                    if hh * (y - s) > best[0]:
                        best = (hh * (y - s), x - hh + 1, x + 1, s, y)
                st.append((s, h))
        _, a, b, c, d = best
        m[a:b, c:d] = False
        res.append((a, b, c, d))
    return res


def skirt(name, dim):
    p, res = cloud(name), []
    p = p[(p[:, 2] >= LAYERS[0]) & (p[:, 2] < LAYERS[-1]) & ~((p[:, 0] > dim["x0"]) & (p[:, 0] < dim["x1"]) & (p[:, 1] > dim["y0"]) & (p[:, 1] < dim["y1"]))]
    ix, iy, iz = np.floor(p[:, 0] / GRID).astype(int) + HALF, np.floor(p[:, 1] / GRID).astype(int) + HALF, np.searchsorted(LAYERS, p[:, 2], "right") - 1
    size = (len(LAYERS) - 1, HALF * 2, HALF * 2)
    lo, hi = np.full(size, 9.0), np.full(size, -9.0)
    np.minimum.at(lo, (iz, ix, iy), p[:, 2])
    np.maximum.at(hi, (iz, ix, iy), p[:, 2])
    for z in range(size[0]):
        m = hi[z] > (0.005 if z == 0 else -9)                          # 埋在地下的不算
        n = np.pad(m, 1).astype(int)
        m |= n[:-2, 1:-1] + n[2:, 1:-1] + n[1:-1, :-2] + n[1:-1, 2:] >= 3   # 填掉零碎的小洞，盒子少一半
        if not m.any():
            continue
        x, y = np.where(m.any(1))[0], np.where(m.any(0))[0]
        for a, b, c, d in tiles(m[x[0]:x[-1] + 1, y[0]:y[-1] + 1]):
            a, b, c, d = int(a + x[0]), int(b + x[0]), int(c + y[0]), int(d + y[0])
            res += [a - HALF, b - HALF, c - HALF, d - HALF, math.floor(lo[z, a:b, c:d].min() * 10 + 0.01), math.ceil(hi[z, a:b, c:d].max() * 10 - 0.01)]
    return res


def one(name, fn, dim, pal, seed):
    rec.clear()
    fn(T.Asm(name, seed), dim, pal)
    out[name] = dict(dim={k: round(v, 2) for k, v in dim.items()}, open=[r[:] for r in rec], skirt=skirt(name, dim))
    print(name, len(rec), [r for r in rec if r[0] != "win"], len(out[name]["skirt"]) // 6, flush=True)


for f in T.HOUSES:
    n = f.__name__
    one(n, f, T.DIM[n], T.PAL[n], T.SEED[n])
for i, (n, fn, base, pal, swap, dim, cloth, _) in enumerate(X5.SHOPS):
    with X5.theme(swap, cloth):
        one(n, fn, {**T.DIM[base], **dim}, pal, 211 + 9 * i)
with open(WEB + "/roam/rooms.json", "w", encoding="utf-8") as h:
    json.dump(out, h, ensure_ascii=False, separators=(",", ":"))
