"""《风过青湾》M11 老村子的马：四匹矮种马（栗、枣骝、青、黑褐）+ 马场的水槽、草料架、拴马桩 → 资产包 horse。

    Blender -b --factory-startup --python-exit-code 1 --python m11_horse.py
M11_SHOT=<目录> 顺手出检查图；M11_ONLY=chestnut 只建这几匹（不导出）。

身体、毛束、眼睛、耳朵沿用 m4_animals.py 的做法。体型照日本本土矮种马（木曽马一类）：肩高 1.32 米，脖子粗、鬃毛厚、蹄上有长毛。
面朝 -Y，左 L = +X，原点在脚底正中，单位米。鞍、毯、马镫、笼头和身体在同一个网格里，跟着同一副骨架走；缰绳要连到人手上，由网页端现画。
网页端要用的几个点（鞍面、马镫、嚼环、摸得到的地方）写在 roam/horses.js 的 AT 里，改了这里的尺寸要一起改。
"""
import importlib.util
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", os.path.join(HERE, "m4_kit.py"))
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
A, X = K.load("m4_animals"), K.load("m4_export")
FIXED, both, Body, Skin, unit = A.FIXED, A.both, A.Body, A.Skin, K.unit
smooth, pick, blotch, dapple = A.smooth, A.pick, A.blotch, A.dapple
SHOT, ONLY = os.environ.get("M11_SHOT", ""), [q for q in os.environ.get("M11_ONLY", "").split(",") if q]

# 毛色：身、背、肚、小腿、鬃（根、梢）、嘴、蹄；socks 白到多高（左前、右前、左后、右后）；blaze 鼻梁白条的半宽；毯子的底色和花边
COATS = dict(
    chestnut=dict(body="#B8703A", back="#96532A", belly="#CF9058", leg="#A8622F", mane=("#D9B06C", "#F1D9A2"), muz="#8E5A3E", hoof="#6B5340", socks=(0.0, 0.20, 0.30, 0.16), blaze=0.021, pad=("#3F6E8C", "#F0E4C8", "#D9923B")),
    bay=dict(body="#8C5230", back="#6B3B22", belly="#A86C42", leg="#33261F", mane=("#2B2220", "#4A3932"), muz="#4A332A", hoof="#3B302A", socks=(0.0, 0.0, 0.17, 0.0), blaze=0.0, star=0.024, pad=("#B5493A", "#F3E3C2", "#3E5E57")),
    grey=dict(body="#CFCCC6", back="#B4B3B2", belly="#E6E2DA", leg="#8F8E90", mane=("#DAD5CB", "#F6F1E6"), muz="#6F6A6C", hoof="#4A4544", socks=(0.0, 0.0, 0.0, 0.0), blaze=0.0, spots="#E9E6E0", pad=("#5E7F4E", "#F2E6CB", "#C8583F")),
    dark=dict(body="#55402F", back="#3D2D24", belly="#6E533D", leg="#2D2320", mane=("#241D1C", "#3F332F"), muz="#7A5F4C", hoof="#322A27", socks=(0.24, 0.0, 0.14, 0.26), blaze=0.034, pad=("#D9A441", "#F6EACD", "#7C4B6A")),
)


def lr(s):
    return "L" if s > 0 else "R"


def along(d):
    """椭球的长轴（局部 Z）沿 d，d 在 YZ 平面里。"""
    z = unit(np.array(d, float))
    x = np.array([1.0, 0, 0])
    return np.stack([x, np.cross(z, x), z], 1)


BONES = both([
    ("body", None, (0, 0.16, 0.99)), ("chest", "body", (0, -0.20, 1.00)), ("neck1", "chest", (0, -0.430, 1.130)), ("neck2", "neck1", (0, -0.615, 1.385)), ("head", "neck2", (0, -0.765, 1.600)),
    ("jaw", "head", (0, -0.860, 1.475)), ("eye", "head", (0, -0.880, 1.585)), ("glint", "head", (0, -0.880, 1.585)), ("ear#", "head", (0.050, -0.768, 1.672)),
    ("mane1", "neck1", (0, -0.450, 1.400)), ("mane2", "neck2", (0, -0.640, 1.590)),
    ("tail1", "body", (0, 0.705, 1.150)), ("tail2", "tail1", (0, 0.800, 1.020)), ("tail3", "tail2", (0, 0.815, 0.760)),
    ("fa#", "chest", (0.135, -0.395, 0.865)), ("fb#", "fa#", (0.135, -0.415, 0.465)), ("fc#", "fb#", (0.135, -0.402, 0.135)),
    ("ha#", "body", (0.135, 0.495, 0.905)), ("hb#", "ha#", (0.135, 0.655, 0.520)), ("hc#", "hb#", (0.135, 0.608, 0.140))])


def bodies():
    f = Body()
    f.ell((0, -0.195, 0.985), (0.215, 0.300, 0.298), "chest", k=0.10).ell((0, 0.105, 0.960), (0.250, 0.400, 0.272), "body", k=0.10).ell((0, 0.465, 1.040), (0.222, 0.265, 0.252), "body", k=0.10)
    f.ell((0, -0.225, 1.210), (0.072, 0.200, 0.100), "chest", k=0.08).ell((0, -0.465, 0.985), (0.150, 0.110, 0.190), "chest", k=0.08)
    f.pair("ell", (0.128, -0.365, 0.930), (0.085, 0.158, 0.230), "fa#", k=0.07).pair("ell", (0.132, 0.500, 0.935), (0.095, 0.195, 0.265), "ha#", k=0.07)
    f.pair("cone", (0.137, 0.505, 0.790), (0.135, 0.640, 0.545), 0.096, 0.052, "ha#", k=0.05).pair("cone", (0.135, -0.393, 0.790), (0.135, -0.412, 0.490), 0.070, 0.046, "fa#", k=0.05)
    f.ell((0, -0.520, 1.240), (0.112, 0.180, 0.290), "neck1", k=0.09, R=along((0, -0.21, 0.27))).ell((0, -0.672, 1.465), (0.090, 0.132, 0.215), "neck2", k=0.07, R=along((0, -0.17, 0.23)))
    f.cone((0, 0.650, 1.165), (0, 0.750, 1.105), 0.050, 0.034, "tail1", k=0.06)
    g = Body()
    g.pair("ell", (0.135, -0.414, 0.470), (0.049, 0.053, 0.066), "fb#", k=0.02).pair("cone", (0.135, -0.410, 0.460), (0.135, -0.402, 0.150), 0.038, 0.034, "fb#", k=0.02)
    g.pair("ell", (0.135, -0.400, 0.137), (0.042, 0.046, 0.043), "fc#", k=0.02).pair("cone", (0.135, -0.405, 0.130), (0.135, -0.432, 0.072), 0.036, 0.040, "fc#", k=0.02).pair("cone", (0.135, -0.430, 0.062), (0.135, -0.445, 0.000), 0.051, 0.064, "fc#", k=0.006)
    g.pair("ell", (0.135, 0.652, 0.522), (0.046, 0.062, 0.072), "hb#", k=0.02).pair("cone", (0.135, 0.652, 0.500), (0.135, 0.610, 0.160), 0.041, 0.036, "hb#", k=0.02)
    g.pair("ell", (0.135, 0.606, 0.140), (0.043, 0.047, 0.044), "hc#", k=0.02).pair("cone", (0.135, 0.602, 0.132), (0.135, 0.576, 0.072), 0.037, 0.040, "hc#", k=0.02).pair("cone", (0.135, 0.578, 0.062), (0.135, 0.565, 0.000), 0.050, 0.062, "hc#", k=0.006)
    h = Body()
    h.ell((0, -0.800, 1.598), (0.083, 0.106, 0.092), "head", k=0.04).cone((0, -0.845, 1.562), (0, -1.045, 1.366), 0.077, 0.053, "head", k=0.05).pair("ell", (0.040, -0.822, 1.492), (0.041, 0.088, 0.080), "head", k=0.035)
    h.ell((0, -1.074, 1.336), (0.057, 0.055, 0.050), "head", k=0.035).pair("ell", (0.031, -1.102, 1.338), (0.023, 0.023, 0.024), "head", k=0.015)
    h.cone((0, -0.880, 1.452), (0, -1.045, 1.303), 0.044, 0.034, "jaw", k=0.022).ell((0, -1.060, 1.289), (0.033, 0.030, 0.022), "jaw", k=0.014)
    return f, g, h


def hair(sk, P, N, width, c0, c1, W, thick=0.34, prof=None):
    """一缕长毛：沿 P 走的扁带子，N 朝外，根宽梢尖。W(P) → {骨头: 权重}。"""
    P, N = np.asarray(P, float), unit(np.asarray(N, float))
    n = len(P)
    q = np.linspace(0, 1, n)
    t = unit(np.gradient(P, axis=0))
    s = unit(np.cross(t, N))
    m = unit(np.cross(s, t))
    w = width * np.interp(q, *(prof or ((0, 0.25, 0.65, 1), (0.55, 1.0, 0.80, 0.10)))) / 2
    V, NN = [], []
    for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        V.append(P + s * (a * w)[:, None] + m * (b * w * thick)[:, None])
        NN.append(unit(m * (0.55 + 0.45 * b) + s * a * 0.55))
    F = [(j * n + i, ((j + 1) % 4) * n + i, ((j + 1) % 4) * n + i + 1, j * n + i + 1) for i in range(n - 1) for j in range(4)]
    F += [(0, n, 2 * n, 3 * n), (4 * n - 1, 3 * n - 1, 2 * n - 1, n - 1)]
    V = np.concatenate(V)
    g = F[0]
    if np.cross(V[g[1]] - V[g[0]], V[g[2]] - V[g[0]]) @ (V[list(g)].mean(0) - P[:2].mean(0)) < 0:
        F = [k[::-1] for k in F]
    qq = np.tile(q, 4)[:, None]
    sk.put(V, F, np.asarray(c0) * (1 - qq) + np.asarray(c1) * qq, W(np.tile(P, (4, 1))), np.concatenate(NN), np.tile(0.26 * (1 - q) ** 2, 4), 0.0)


def comb(f, p, flow, L, n, lift):
    """从 p 起贴着身体往 flow 的方向梳下去，走 L 米，越到梢越离开身体。"""
    P, N, p = [], [], np.asarray(p, float)
    for i in range(n):
        m = f.grad(p[None])[0]
        P.append(p + m * (lift[0] + (lift[1] - lift[0]) * i / (n - 1)))
        N.append(m)
        d = np.asarray(flow(i / (n - 1)), float)
        d = unit(d - m * (d @ m) * 0.92)
        p = f.snap((p + d * L / (n - 1))[None], 3)[0]
    return np.array(P), np.array(N)


def loop(f, c, u, v, lift, n=22, a0=0.0, a1=math.tau):
    """绕身体一圈（或一段）的带子路径：从 c 朝 u·cos + v·sin 的方向碰到表面。"""
    c, u, v = (np.asarray(q, float) for q in (c, u, v))
    P, N = [], []
    for a in np.linspace(a0, a1, n):
        p, m = A.cast(f, c, u * math.cos(a) + v * math.sin(a))
        P.append(p + m * lift)
        N.append(m)
    return np.array(P), np.array(N)


def tack(sk, ph, pc, f, h, C, lod):
    """鞍毯、鞍、肚带、马镫、笼头。"""
    leather, dark, brass, girth = ph("#8A5430"), ph("#5E3820"), ph("#C99A45"), ph("#4A3428")
    p0, p1, p2 = (pc(c) for c in C["pad"])

    def spine(P):
        w = smooth(0.02, -0.24, P[:, 1])
        return dict(chest=w, body=1 - w)

    # 鞍毯：搭在背上，两边垂到肋下
    rim = (0, 0.030, 0.033, 0.058, 0.061, 0.078, 0.081, 0.092, 0.095) if lod == 0 else (0, 0.030, 0.034, 0.058, 0.062)
    knots = lambda w, k: np.r_[rim, np.linspace(rim[-1], w - rim[-1], k + 2)[1:-1], [w - q for q in rim[::-1]]]
    ku, kv = knots(1.05, (13, 5)[lod]), knots(0.50, (4, 1)[lod])
    at = lambda q, k: np.interp(q * (len(k) - 1), np.arange(len(k)), k)

    def pad(u, v):
        out = []
        for q, yy in zip((at(u, ku) / 1.05 - 0.5) * 2 * 1.66, -0.262 + at(v, kv)):
            p, m = A.cast(f, (0, yy, 0.985), (math.sin(q), 0, math.cos(q)))
            out.append(p + m * 0.016)
        return np.array(out)

    def pad_c(P, u, v):
        x, y = at(u, ku), at(v, kv)
        e = np.minimum(np.minimum(y, 0.50 - y), np.minimum(x, 1.05 - x)) + 1e-6                     # 离布边多远（米）
        c = np.broadcast_to(p0, (len(P), 3)).copy()
        for col, k in ((p1, (e < 0.0595) & (e > 0.0315)), (p2, e <= 0.0315), (p1, (e > 0.0795) & (e < 0.0935))):
            c[k] = col
        return c * dapple(P, 0.05, 18)
    A.drape(sk, pad, len(ku) - 1, len(kv) - 1, 1.05, 0.5, pad_c, p0 * 0.6, lambda P, u, v: spine(P), 0.010, mat=1)

    top = A.cast(f, (0, 0.0, 0.985), (0, 0, 1))[0][2] + 0.016
    s = Body()
    s.ell((0, 0.010, top + 0.020), (0.138, 0.215, 0.040), "body", k=0.05).ell((0, 0.200, top + 0.066), (0.128, 0.038, 0.062), "body", k=0.05).ell((0, -0.186, top + 0.062), (0.068, 0.040, 0.060), "body", k=0.045)
    s.ell((0, -0.206, top + 0.124), (0.030, 0.024, 0.024), "body", k=0.02).pair("ell", (0.110, 0.0, top - 0.018), (0.050, 0.180, 0.050), "body", k=0.04)

    def hide(P, N):
        edge = np.abs(P[:, 1] - 0.010) / 0.225
        return leather * (1 - 0.16 * smooth(0.7, 1.0, edge))[:, None] * dapple(P, 0.06, 16)
    A.put_shell(sk, s, (0.011, 0.020)[lod], (1300, 320)[lod], hide, s=0.03, mask=FIXED, wfn=spine)
    # 鞍翼：两片皮子盖住大腿内侧的位置
    for sd in (1, -1):
        def flap(u, v, sd=sd):
            out = []
            for a, y in zip(0.52 + v * 0.98, -0.150 + u * 0.265):
                q = a / 1.5
                p, m = A.cast(f, (0, y * (1 - 0.18 * q) - 0.012 * q, 0.985), (sd * math.sin(a), 0, math.cos(a)))
                out.append(p + m * (0.033 - 0.005 * q))
            return np.array(out)
        A.drape(sk, flap, (10, 5)[lod], (12, 6)[lod], 0.27, 0.45, lambda P, u, v: np.where((np.minimum(np.minimum(u, 1 - u), 1 - v)[:, None] < 0.07), dark, leather) * dapple(P, 0.05, 16), dark * 0.7, lambda P, u, v: spine(P), 0.007, mat=0)
    n = (30, 14)[lod]
    P, N = loop(f, (0, -0.095, 0.985), (0, 0, 1), (1, 0, 0), 0.020, n, 1.35, math.tau - 1.35)
    A.ribbon(sk, P, N, 0.080, p0 * 0.62, spine, thick=0.006, mat=1)
    for sd in (1, -1):                                                                         # 马镫：皮带 + 铁环
        x = 0.300 * sd
        P = np.array([(0.268 * sd, -0.040, 1.080), (0.290 * sd, -0.046, 0.990), (x, -0.052, 0.900), (x * 1.01, -0.055, 0.838)])
        A.ribbon(sk, P, np.tile([sd, 0, 0.12], (4, 1)), 0.030, dark, "body", thick=0.006)
        q = np.array([(0, 0.838), (0.030, 0.826), (0.050, 0.785), (0.054, 0.738), (0.0, 0.730), (-0.054, 0.738), (-0.050, 0.785), (-0.030, 0.826), (0, 0.838)])
        pts = [(x * 1.01 + a, -0.055, z) for a, z in q]
        t = K.tube(pts, (0.0070, 0.0085)[lod], (6, 4)[lod], caps=False)
        sk.put(t.V, t.F, brass, "body", None, 0.0, FIXED)
        V, F, N = A.dome((x * 1.01, -0.055, 0.733), (0, 0, 1), (0, 1, 0), 0.052, 0.030, 0.008, 8, 1)
        sk.put(V, F, brass * 0.8, "body", N, 0.0, FIXED)

    # 笼头：鼻圈、颊带、额带、顶带，嘴角一对铜环
    ax = unit(np.array([0, -0.200, -0.196]))
    up = np.cross(ax, [1, 0, 0])
    up = up if up[2] > 0 else -up
    m = (24, 12)[lod]
    P, N = loop(h, (0, -0.965, 1.440), up, (1, 0, 0), 0.0055, m)
    A.ribbon(sk, P, N, 0.022, dark, "head", thick=0.004)
    P, N = loop(h, (0, -0.800, 1.590), unit(np.array([0, 0.26, 0.96])), (1, 0, 0), 0.0060, m, -2.15, 2.15)
    A.ribbon(sk, P, N, 0.022, dark, "head", thick=0.004)
    P, N = loop(h, (0, -0.800, 1.592), unit(np.array([0, -0.80, 0.60])), (1, 0, 0), 0.0060, m // 2 + 2, -1.35, 1.35)
    A.ribbon(sk, P, N, 0.020, C["_trim"](ph), "head", thick=0.004)
    for sd in (1, -1):
        P = h.snap(np.array([(0.075 * sd, y, z) for y, z in np.linspace((-0.815, 1.600), (-0.985, 1.405), 7)]), 5)
        N = h.grad(P)
        A.ribbon(sk, P + N * 0.0055, N, 0.019, dark, "head", thick=0.004)
        c, nn = A.cast(h, (0, -1.012, 1.372), (sd, 0.1, -0.1))
        a = np.linspace(0, math.tau, (11, 7)[lod])
        s2 = unit(np.cross(nn, [0, 0, 1.0]))
        u2 = np.cross(s2, nn)
        t = K.tube([tuple(c + nn * 0.008 + s2 * 0.017 * math.cos(q) + u2 * 0.017 * math.sin(q)) for q in a], 0.0040, (5, 4)[lod], caps=False)
        sk.put(t.V, t.F, brass, "head", None, 0.0, FIXED)
        if lod == 0:
            print("嚼环", np.round(c + nn * 0.010, 3).tolist())
    if lod == 0:
        print("鞍面", round(float(A.cast(s, (0, 0.02, top), (0, 0, 1))[0][2]), 3))


def make(key, coll, mats, ph, pc, R):
    C = dict(COATS[key])
    f, g, h = bodies()
    body, back, belly, leg_c, muz, hoof, white, ink = (ph(c) for c in (C["body"], C["back"], C["belly"], C["leg"], C["muz"], C["hoof"], "#F4EEE2", "#241B1A"))
    m0, m1 = (ph(c) for c in C["mane"])
    C["_trim"] = lambda p: p(C["pad"][2])
    seed = 800 + list(COATS).index(key) * 10

    def marks(P, c):
        """四蹄的白袜、蹄。"""
        x, y, z = P.T
        j = blotch(P, 7, 22, 0.012)
        hgt = np.where(y < 0.1, np.where(x > 0, C["socks"][0], C["socks"][1]), np.where(x > 0, C["socks"][2], C["socks"][3]))
        c = pick(P, c, (white, np.where(hgt > 0, hgt - z + j, -1)))
        return pick(P, c, (np.where((hgt > 0)[:, None], ph("#A98F73"), hoof), 0.064 - z))

    def coat(P, N):
        x, y, z = P.T
        a = np.abs(x)
        c = body + (back - body) * (smooth(1.10, 1.26, z + 0.05 * N[:, 2] - np.clip(-0.42 - y, 0, 1) * 0.9) * 0.9)[:, None]
        c = c + (belly - c) * (smooth(0.86, 0.70, z) * (np.abs(y - 0.08) < 0.42) * smooth(0.24, 0.10, a))[:, None] * 0.8
        c = c + (leg_c - c) * smooth(0.72, 0.46, z)[:, None]
        if "spots" in C:                                                                      # 青马的一朵朵浅斑：臀、腹侧最密
            r = 0.030
            n = np.stack([y / r / 2.3, z / r / 2.3 + 0.5 * (np.floor(y / r / 2.3) % 2)], 1)
            i = np.floor(n)
            h1 = np.modf(np.abs(np.sin(i @ [127.1, 311.7]) * 43758.5))[0]
            d = np.hypot(*(n - i - 0.5 - 0.16 * np.stack([h1 - 0.5, np.modf(h1 * 7)[0] - 0.5], 1)).T) * 2.3 * r
            k = np.where((y > -0.42) & (z > 0.72) & (z < 1.22), (0.55 + 0.45 * h1) * r - d, -1)
            c = c + (ph(C["spots"]) - c) * (smooth(-0.004, 0.006, k) * 0.75)[:, None]
        return marks(P, c * dapple(P, 0.06, 7, seed))

    def leg(P, N):
        z = P[:, 2]
        return marks(P, (leg_c + (body - leg_c) * smooth(0.46, 0.66, z)[:, None]) * dapple(P, 0.05, 16))

    def mug(P, N):
        x, y, z = P.T
        a, j = np.abs(x), blotch(P, 5, 20, 0.006)
        s = (-0.800 - y) * 0.714 + (1.610 - z) * 0.700                                            # 沿鼻梁走了多远（米），0 在额头
        c = body + (back - body) * smooth(1.56, 1.66, z)[:, None] * 0.6
        c = c + (muz - c) * smooth(0.265, 0.345, s + j)[:, None]
        front = N[:, 1] * -0.70 + N[:, 2] * 0.70
        if C["blaze"]:
            c = pick(P, c, (white, np.where((front > 0.15) & (s > 0.005), C["blaze"] * (0.75 + 0.5 * smooth(0.05, 0.02, np.abs(s - 0.05)) + 0.25 * smooth(0.18, 0.34, s)) - a, -1) + j * 0.8))
        if "star" in C:
            c = pick(P, c, (white, np.where(front > 0.15, C["star"] - np.hypot(a, (s - 0.045) * 0.8), -1) + j * 0.6))
        return c * dapple(P, 0.04, 16)

    def neck_w(P):
        """鬃毛：根跟着脖子，越往下垂越跟着飘动的那根骨头。"""
        w = smooth(1.42, 1.30, P[:, 2] + 0.35 * (P[:, 1] + 0.55))
        k = np.clip(np.abs(P[:, 0]) / 0.115, 0, 1) ** 1.5 * 0.85
        c = smooth(-0.46, -0.32, P[:, 1])                                                       # 肩隆上的鬃毛跟着前胸，低头时不会翘起来
        return dict(chest=c, neck1=(1 - c) * w * (1 - k), mane1=(1 - c) * w * k, neck2=(1 - c) * (1 - w) * (1 - k), mane2=(1 - c) * (1 - w) * k)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(seed + lod), Skin()
        A.put_shell(sk, f, (0.021, 0.040)[lod], (3900, 1000)[lod], coat, s=0.032)
        A.put_shell(sk, g, (0.0125, 0.024)[lod], (2300, 700)[lod], leg, s=0.012, clip0=True)
        A.put_shell(sk, h, (0.0115, 0.022)[lod], (2300, 540)[lod], mug, s=0.010)
        A.eyes(sk, ph, h, (0.018, -0.868, 1.572), (1, -0.42, 0.16), 0.0215, 0.0245, iris="#4A2C1C", lod=lod, pupil=0.80, lift=0.0055, rim="#2A1D19", glint=0.36)
        if lod == 0:
            for s in (1, -1):
                V, F, N = A.pen(h, [(0.070 * s, -0.884, 1.600), (0.078 * s, -0.862, 1.601), (0.084 * s, -0.842, 1.588), (0.086 * s, -0.832, 1.570)], 0.0036, lift=0.005)      # 上眼睑：弧线往后眼角垂下去，眼神才温和
                sk.put(V, F, ink, "eye", N, 0.0, FIXED)
                V, F, N = A.pen(h, [(0.020 * s, -1.118, 1.300), (0.044 * s, -1.088, 1.300), (0.052 * s, -1.040, 1.325)], 0.0026)              # 嘴线
                sk.put(V, F, ink, "head", N, 0.0, FIXED)
        for s in (1, -1):
            p, n = A.cast(h, (0.028 * s, -1.095, 1.340), (0.62 * s, -0.78, 0.16))
            V, F, N = A.dome(p - n * 0.0022, n, (0.25 * s, 0, 1), 0.0110, 0.0170, 0.0045, (10, 6)[lod], 1)                                         # 鼻孔
            sk.put(V, F, ink, "head", N, 0.0, FIXED)
            V, F, N, inn = A.leaf_ear((0.048 * s, -0.768, 1.664), (0.068 * s, -0.788, 1.785), np.array([0.42 * s, -1, 0.10]), 0.042, cup=0.42, thick=0.008, nu=(9, 4)[lod], nv=5, tri=True)
            sk.put(V, F, np.where(inn[:, None], (body + ph("#E8CDB2")) * 0.5, body * 0.96) * np.where((V[:, 2] > 1.768)[:, None], 0.62, 1.0), "ear" + lr(s), N, np.where(inn, 0.15, 0.0), 0.0)

        # —— 鬃毛：沿脖子脊线一缕缕往右倒，少数几缕倒向左边；额头一撮刘海 ——
        crest = np.array([(-0.300, 1.290), (-0.420, 1.420), (-0.540, 1.555), (-0.650, 1.660), (-0.735, 1.712)])
        ridge = []
        for t in np.linspace(0, 4, (15, 8)[lod]):
            y, z = (np.interp(t, range(5), crest[:, k]) for k in (0, 1))
            ridge.append(A.cast(f, (0, y + 0.050, z - 0.100), (0, 0.55, 0.85))[0])
        ridge = np.array(ridge)
        rr = np.interp(np.linspace(0, 1, len(ridge)), (0, 0.15, 0.8, 1), (0.012, 0.034, 0.036, 0.020))
        tb = K.tube([tuple(q) for q in ridge], rr, (7, 5)[lod])
        sk.put(tb.V, tb.F, m0 * 0.96, neck_w(tb.V * [0, 1, 1]), None, 0.05, 0.0)
        n = (46, 14)[lod]
        for i in range(n):
            t = (i * 0.618034) % 1
            y, z = (np.interp(t * 4, range(5), crest[:, k]) for k in (0, 1))
            side = 1 if i % 4 == 2 else -1
            root, _ = A.cast(f, (0, y + 0.050, z - 0.100), (0.10 * side, 0.55, 0.85))
            L = (0.310 - 0.10 * abs(t - 0.45)) * rng.uniform(0.80, 1.14) * (0.58 if side > 0 else 1)
            lean = rng.normal(0, 0.10)
            P, N = comb(f, root - np.array([0, 0, 0.012]), lambda q, s=side, e=lean: (s * (1.0 - 0.75 * q), 0.18 + e, -0.25 - 1.1 * q), L, (7, 5)[lod], (0.012, 0.024 + 0.024 * rng.random()))
            k = rng.uniform(0.90, 1.08)
            hair(sk, P, N, (0.082, 0.165)[lod] * rng.uniform(0.85, 1.15), m0 * k, m1 * k, neck_w, thick=0.42)
        for i in range((5, 2)[lod]):
            x = (i - (2, 0.5)[lod]) * (0.017, 0.030)[lod]
            P, N = comb(h, (x, -0.790, 1.690), lambda q, x=x: (x * 3 - 0.10, -0.70, -0.55), 0.185 * rng.uniform(0.85, 1.1), (6, 4)[lod], (0.012, 0.020))
            hair(sk, P, N, (0.036, 0.070)[lod], m0, m1, lambda P: "head", thick=0.45)

        # —— 尾巴：从尾根拱起一点再垂到飞节以下 ——
        def tail_w(P):
            a, b = smooth(1.06, 0.98, P[:, 2]), smooth(0.80, 0.70, P[:, 2])
            return dict(tail1=1 - a, tail2=a * (1 - b), tail3=a * b)
        n = (30, 9)[lod]
        for i in range(n):
            a, r = i * 2.39996, math.sqrt((i + 0.5) / n)
            q = np.linspace(0, 1, (9, 6)[lod])
            L = rng.uniform(0.68, 0.84) - 0.10 * r
            bulge = np.sin(np.clip(q * 1.15, 0, 1) * math.pi) ** 0.8
            P = np.stack([math.cos(a) * r * (0.024 + 0.092 * bulge + 0.020 * q), 0.716 + 0.105 * np.sin(np.minimum(q * 3.0, 1) * math.pi / 2) - 0.030 * q + math.sin(a) * r * (0.016 + 0.076 * bulge + 0.012 * q), 1.165 + 0.018 * np.sin(np.minimum(q * 6, 1) * math.pi) - L * np.maximum(q - 0.05, 0) ** 1.08], 1)
            k = rng.uniform(0.88, 1.06)
            hair(sk, P, np.tile([math.cos(a), math.sin(a) + 0.35, 0.05], (len(q), 1)), (0.074, 0.150)[lod], m0 * k, m1 * k, tail_w, thick=0.50, prof=((0, 0.2, 0.65, 1), (0.5, 1.0, 0.9, 0.12)))

        if lod == 0:                                                                          # 蹄上的长毛
            pts, _ = A.scatter(rng, g, 0.020, lambda V: np.full(len(V), 0.026), lambda V: (V[:, 2] > 0.080) & (V[:, 2] < 0.165), 2)
            A.locks(sk, rng, g, pts, 0.075, 0.030, lambda p: np.array([(p[0] - math.copysign(0.135, p[0])) * 3, 0.35, -1]), leg, lambda P: g.weights(P, 0.012), lift=0.22)
        tack(sk, ph, pc, f, h, C, lod)
        sk.build("%s_L%d" % (key.upper(), lod), coll, mats, R, bake=0.5, dist=0.22)


# ============================================================================ 马场的几样东西
def yard(coll):
    wc, wb = K.tex("TEX_M4_Props_Wood")
    wood = K.mat_paint("MAT_Props_Wood", wc, wb, (2.0, 1.0))
    mean = K.mean_hex(wc)
    T = lambda c: K.tint_of(c, mean)

    def beam(G, rng, a, b, w, t, col, up=(0, 0, 1)):
        a, b = np.asarray(a, float), np.asarray(b, float)
        p = K.plank(rng, float(np.linalg.norm(b - a)), w, t, bevel=min(0.012, 0.16 * min(w, t)), segs=3, warp=0.006, chip=0.02)
        G.add(p.turn(K.frame(b - a, up)).move(*a), T(col) * (1 + rng.normal(0, 0.06)))

    def done(G, name, boxes):
        ob = G.to_object(name, coll, [wood], sharp=42)
        K.bake_occ(ob, dist=0.5)
        for i, (c, h) in enumerate(boxes):
            bpy.ops.mesh.primitive_cube_add(size=2)
            b = bpy.context.object
            b.name, b.location, b.scale = "COL_%s_%d" % (name, i), c, h
            for u in list(b.users_collection):
                u.objects.unlink(b)
            coll.objects.link(b)
        print("%s：%d 面" % (name, G.tris), flush=True)

    rng, G = np.random.default_rng(901), K.Geo()                                                # 水槽：整木挖成的样子，两头垫石墩高
    for s in (-1, 1):
        beam(G, rng, (-0.95, 0.23 * s, 0.42), (0.95, 0.23 * s, 0.42), 0.055, 0.36, "#8E7455", up=(0, 0, 1))
        beam(G, rng, (0.90 * s, -0.24, 0.42), (0.90 * s, 0.24, 0.42), 0.060, 0.34, "#7F674B")
        beam(G, rng, (0.62 * s, -0.27, 0.12), (0.62 * s, 0.27, 0.12), 0.16, 0.26, "#6E5A44")
    beam(G, rng, (-0.93, 0, 0.27), (0.93, 0, 0.27), 0.44, 0.05, "#6B553D")
    a = np.linspace(0, math.tau, 5)[:-1] + math.pi / 4
    q = np.stack([np.cos(a) * 0.87 * math.sqrt(2), np.sin(a) * 0.205 * math.sqrt(2), np.full(4, 0.525)], 1)
    G.add(K.Piece(q, [(0, 1, 2, 3)], None, q[:, :2]), T("#A9D8DE"))
    done(G, "TROUGH", [((0, 0, 0.32), (0.98, 0.29, 0.34))])

    rng, G = np.random.default_rng(902), K.Geo()                                                # 拴马桩：两柱一横
    for s in (-1, 1):
        beam(G, rng, (1.05 * s, 0, -0.4), (1.05 * s, 0, 1.12), 0.12, 0.12, "#8B6F52", up=(0, 1, 0))
    beam(G, rng, (-1.25, 0, 0.98), (1.25, 0, 0.98), 0.10, 0.10, "#9A7D5C")
    done(G, "HITCH", [((0, 0, 0.55), (1.25, 0.08, 0.60))])


def main():
    K.stage(floor=None) if not SHOT else K.stage()
    coll = K.ensure_coll("AST_Horse")
    hc, hb = A.tex_hide()
    cc, cb = A.tex_cloth()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True), K.mat_paint("MAT_AN_Cloth", cc, cb, 1.0)]
    ph, pc = A.Pal(hc), A.Pal(cc)
    R = A.rig("RIG_HORSE", BONES)
    for k in COATS:
        if not ONLY or k in ONLY:
            make(k, coll, mats, ph, pc, R)
    if not ONLY:
        yard(coll)
        X.export("horse", coll)
    if SHOT:
        fs = []
        for k in COATS:
            n = k.upper() + "_L0"
            if n in coll.objects:
                for o in coll.objects:
                    o.hide_render = o.name != n
                for t, (eye, look, lens) in dict(a=((2.6, -2.7, 1.9), (0, -0.10, 0.92), 42), b=((-3.4, 0.2, 1.5), (0, -0.10, 0.92), 42), c=((0.95, -2.1, 1.75), (0, -0.88, 1.50), 62)).items():
                    fs.append(K.shoot(os.path.join(SHOT, "%s_%s.png" % (k, t)), K.Vector(eye), K.Vector(look), lens, (900, 760), 16))
        K.montage(os.path.join(SHOT, "horse.png"), fs, 3, (900, 760))


if __name__ == "__main__":
    main()
