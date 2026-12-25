"""《风过青湾》富士山周边的真实地理底稿：把下载的公开数据整理成 scripts/geo/，供 m5_fuji.py 读取。只在换数据版本时才要重跑。

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -I m13_geo.py <dem.npy> <seg.json> <water.json> <use.json>

来源（2026-12-24 下载）：
  高程      Copernicus DEM GLO-30，N35E138、N35E139 两块，30 米一格的地表模型（含树冠和屋顶）
  道路铁路  Overture Maps 2026-12-16.0 transportation/segment，底子是 OpenStreetMap，ODbL 许可，公开时要署名 © OpenStreetMap contributors, Overture Maps Foundation
  湖岸、用地 同一版 base/water、base/land_use，同样是 ODbL
写出：
  geo/fuji_dem.npz   u16 高度（分米），北→南、西→东，1 弧秒一格；lat0 / lon0 是左上角格点
  geo/fuji_net.json  坐标一律是真实 (E, N) 公里，以剑峰为原点，没有做任何变形：
      roads  [{k 等级, name, ref, p:[[e,n]…], f:[每个点 0 地面 / 1 桥 / 2 隧道]}]   rails 同   lakes {名: 轮廓}   use {类别: [轮廓…]}
"""
import collections
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LAT, LON = 35.36056, 138.7275
KE, KN = 111.32 * math.cos(math.radians(35.4)), 110.95
BOX = (138.42, 35.05, 139.18, 35.64)
en = lambda c: ((c[0] - LON) * KE, (c[1] - LAT) * KN)
CLASS = {"motorway": 5, "trunk": 4, "primary": 3, "secondary": 2, "tertiary": 1}
EXTRA = ("富士スバルライン", "富士山スカイライン", "あざみライン", "表富士周遊道路", "西臼塚")            # 等级再低也要的观光山路


def flags(seg, key, n, s):
    """逐点标记桥 1 / 隧道 2。between 是沿线的比例区间。"""
    out = np.zeros(n, int)
    for r in seg.get(key) or []:
        v = 2 if "is_tunnel" in r["values"] else 1 if "is_bridge" in r["values"] else 0
        if v:
            a, b = r["between"] or (0, 1)
            a, b = a if a is not None else 0, b if b is not None else 1
            out[(s >= a - 1e-6) & (s <= b + 1e-6)] = v
    return out


def pieces(rows, pick):
    out = []
    for r in rows:
        k = pick(r)
        g = r["geometry"]
        if k is None or g["type"] != "LineString":
            continue
        fl = json.dumps(r.get("road_flags") or [])
        if "is_abandoned" in fl or "is_under_construction" in fl:
            continue
        ll = np.array(g["coordinates"], float)[:, :2]
        P = np.array([en(c) for c in ll])
        d = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
        if d[-1] < 1e-6:
            continue
        ref = next((q.get("ref") for q in r.get("routes") or [] if q.get("ref")), None)
        out.append(dict(k=k, name=(r.get("names") or {}).get("primary"), ref=ref, link="is_link" in fl or r.get("subclass") == "link",
                        p=P, f=flags(r, "road_flags", len(P), d / d[-1]) if r["subtype"] == "road" else flags(r, "rail_flags", len(P), d / d[-1]),
                        ends=[tuple(np.round(ll[0], 6)), tuple(np.round(ll[-1], 6))]))
    return out


def strokes(segs, same):
    """把首尾相接、方向最顺的线段连成长线。"""
    at = collections.defaultdict(list)
    for i, s in enumerate(segs):
        for e in (0, 1):
            at[s["ends"][e]].append((i, e))
    head = lambda i, e: (lambda q: q / (np.hypot(*q) + 1e-12))((segs[i]["p"][min(2, len(segs[i]["p"]) - 1)] - segs[i]["p"][0]) if e == 0 else (segs[i]["p"][-min(3, len(segs[i]["p"]))] - segs[i]["p"][-1]))
    pair = {}
    for node in at.values():
        c = []
        for a in range(len(node)):
            for b in range(a + 1, len(node)):
                (i, ei), (j, ej) = node[a], node[b]
                if i != j and same(segs[i], segs[j]):
                    dot = float(head(i, ei) @ head(j, ej))                       # −1 是笔直
                    if dot < -0.55:
                        c.append((dot - 0.25 * (segs[i]["name"] == segs[j]["name"]), node[a], node[b]))
        for _, a, b in sorted(c, key=lambda q: q[0]):
            if a not in pair and b not in pair:
                pair[a], pair[b] = b, a
    used, out = set(), []
    order = [i for i in range(len(segs)) if (i, 0) not in pair or (i, 1) not in pair] + list(range(len(segs)))      # 先从断头开始走，剩下的是环
    for i in order:
        if i in used:
            continue
        e, chain = (0 if (i, 0) not in pair else 1), []
        while i not in used:
            used.add(i)
            chain.append((i, e))
            nxt = pair.get((i, 1 - e))
            if nxt is None:
                break
            i, e = nxt
        P, F, name, ref, k = [], [], collections.Counter(), collections.Counter(), collections.Counter()
        for i, e in chain:
            s = segs[i]
            p, f = (s["p"], s["f"]) if e == 0 else (s["p"][::-1], s["f"][::-1])
            L = float(np.hypot(*(p[1:] - p[:-1]).T).sum())
            name[s["name"]] += L
            ref[s["ref"]] += L
            k[s["k"]] += L
            P.append(p if not P else p[1:])
            F.append(f if not F else f[1:])
        out.append(dict(k=k.most_common(1)[0][0], name=name.most_common(1)[0][0], ref=ref.most_common(1)[0][0], link=all(segs[i]["link"] for i, _ in chain), p=np.vstack(P), f=np.concatenate(F)))
    return out


def thin(P, F, tol):
    """道格拉斯-普克抽稀，桥隧起止点保留。"""
    keep = np.zeros(len(P), bool)
    keep[[0, -1]] = True
    keep[1:] |= F[1:] != F[:-1]
    keep[:-1] |= F[1:] != F[:-1]
    stack = [(a, b) for a, b in zip(np.flatnonzero(keep)[:-1], np.flatnonzero(keep)[1:])]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = P[b] - P[a]
        q = P[a + 1:b] - P[a]
        t = np.clip((q @ d) / (d @ d + 1e-15), 0, 1)
        h = np.hypot(*(q - np.outer(t, d)).T)
        i = int(h.argmax())
        if h[i] > tol:
            keep[a + 1 + i] = True
            stack += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[keep], F[keep]


def streets(rows, shape, k=4):
    """街巷密度：居住区道路每平方公里多少公里，4 弧秒一格。哪里有人住，看这张图。"""
    g = np.zeros((shape[0] // k + 1, shape[1] // k + 1))
    for r in rows:
        if r["subtype"] == "road" and r["class"] in ("residential", "living_street", "unclassified", "service") and r["geometry"]["type"] == "LineString" and r.get("subclass") not in ("parking_aisle", "driveway"):
            c = np.array(r["geometry"]["coordinates"], float)[:, :2]
            for a, b in zip(c[:-1], c[1:]):
                L = math.hypot((b[0] - a[0]) * KE, (b[1] - a[1]) * KN)
                n = max(1, int(L / 0.05))
                t = (np.arange(n) + 0.5)[:, None] / n
                q = a + (b - a) * t
                i, j = ((BOX[3] - q[:, 1]) * 3600 / k).astype(int), ((q[:, 0] - BOX[0]) * 3600 / k).astype(int)
                m = (i >= 0) & (j >= 0) & (i < g.shape[0]) & (j < g.shape[1])
                np.add.at(g, (i[m], j[m]), L / n * (0.35 if r["class"] in ("unclassified", "service") else 1.0))
    g /= (k / 3600 * KE) * (k / 3600 * KN)
    w = np.exp(-0.5 * (np.arange(-6, 7) / 1.7) ** 2)
    w /= w.sum()
    for ax in (0, 1):
        g = np.apply_along_axis(np.convolve, ax, g, w, "same")
    return np.clip(g * 8, 0, 255).astype(np.uint8)


def rings(g):
    if g["type"] == "Polygon":
        return [g["coordinates"][0]]
    return [p[0] for p in g["coordinates"]] if g["type"] == "MultiPolygon" else []


def area(P):
    x, y = np.asarray(P, float).T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def main(dem, seg, water, use):
    out = os.path.join(HERE, "geo")
    os.makedirs(out, exist_ok=True)
    a = np.load(dem)
    r0, r1, c0, c1 = round((36 - BOX[3]) * 3600), round((36 - BOX[1]) * 3600), round((BOX[0] - 138) * 3600), round((BOX[2] - 138) * 3600)
    z = np.clip(np.round(a[r0:r1 + 1, c0:c1 + 1] * 10), 0, 65535).astype(np.uint16)
    rows = json.load(open(seg, encoding="utf-8"))
    np.savez_compressed(os.path.join(out, "fuji_dem.npz"), z=z, lat0=36 - r0 / 3600, lon0=138 + c0 / 3600, step=1 / 3600, urban=streets(rows, z.shape), urban_step=4)
    label = lambda r: str((r.get("names") or {}).get("primary") or "")
    road = lambda r: CLASS.get(r["class"], 1 if any(q in label(r) for q in EXTRA) and r["class"] in ("unclassified", "service", "residential") and r.get("subclass") not in ("parking_aisle", "driveway") else None) if r["subtype"] == "road" else None
    R = strokes(pieces(rows, road), lambda a, b: a["link"] == b["link"] and abs(a["k"] - b["k"]) <= 1 and (a["k"] == 5) == (b["k"] == 5))
    rail = lambda r: ("新幹線" if "新幹線" in label(r) else "rail") if r["subtype"] == "rail" and r["class"] in ("standard_gauge", "narrow_gauge", "unknown") else None
    T = strokes(pieces(rows, rail), lambda a, b: a["k"] == b["k"] and (a["name"] == b["name"] or a["name"] is None or b["name"] is None))
    pack = lambda S, tol, least: [dict(k=s["k"], name=s["name"], ref=s["ref"], **({"link": 1} if s["link"] else {}), p=np.round(p, 4).tolist(), f=f.tolist()) for s in S for p, f in [thin(s["p"], s["f"], tol)] if np.hypot(*(s["p"][1:] - s["p"][:-1]).T).sum() > least]
    R, T = pack(R, 0.0022, 0.10), pack(T, 0.0022, 0.35)
    lakes = {}
    for r in json.load(open(water, encoding="utf-8")):
        n = label(r)
        for g in rings(r["geometry"]):
            P = np.array([en(c) for c in g])
            for k in ("河口湖", "西湖", "精進湖", "本栖湖", "山中湖"):
                if n == k and r["class"] not in ("river", "stream") and abs(area(P)) > abs(area(lakes.get(k, [(0, 0), (0, 0), (0, 0)]))):
                    lakes[k] = P
    lakes = {k: np.round(thin(P, np.zeros(len(P), int), 0.004)[0], 4).tolist() for k, P in lakes.items()}
    U = collections.defaultdict(list)
    want = dict(military="military", golf_course="golf", residential="residential", farmland="farm", orchard="farm", farmyard="farm", industrial="industrial", commercial="commercial", retail="commercial", meadow="meadow", grass="meadow", cemetery="cemetery")
    for r in json.load(open(use, encoding="utf-8")):
        k = want.get(r.get("class")) or want.get(r.get("subtype"))
        for g in rings(r["geometry"]) if k else []:
            P = np.array([en(c) for c in g])
            if abs(area(P)) > (0.02 if k != "farm" else 0.03):
                U[k].append(np.round(thin(P, np.zeros(len(P), int), 0.012)[0], 3).tolist())
    json.dump(dict(note="由 m13_geo.py 生成；道路、湖岸、用地 © OpenStreetMap contributors, Overture Maps Foundation（ODbL）", lat=LAT, lon=LON, roads=R, rails=T, lakes=lakes, use=U), open(os.path.join(out, "fuji_net.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    L = lambda S: sum(math.dist(a, b) for s in S for a, b in zip(s["p"][:-1], s["p"][1:]))
    print("高程", z.shape, "道路", len(R), round(L(R)), "km；铁路", len(T), round(L(T)), "km；湖", {k: (len(v), round(abs(area(v)), 2)) for k, v in lakes.items()}, "用地", {k: (len(v), round(sum(abs(area(q)) for q in v), 1)) for k, v in U.items()})
    for n in ("富士スバルライン", "富士山スカイライン", "あざみライン"):
        print(n, round(L([r for r in R if r["name"] and n in r["name"]]), 1), "km")
    c = collections.Counter()
    for s in T:
        c[s["name"]] += round(L([s]), 1)
    print("铁路", c.most_common(14))


if __name__ == "__main__":
    main(*sys.argv[1:5])
