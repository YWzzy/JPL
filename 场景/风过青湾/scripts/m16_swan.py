"""《风过青湾》M16 湖上的天鹅和野鸭 → 资产包 swan（SWAN 疣鼻天鹅、DUCKB 褐色野鸭、DUCKK 黑色潜鸭；各三级精度）。

    Blender -b -t 3 --factory-startup --python-exit-code 1 --python m16_swan.py
M16_SHOT=<目录> 顺手出检查图；M16_ONLY=swan,duck 只建这几种（不导出）。

做法照 m12_gull.py、m10_wild.py 的鹤：身体先写成距离场再取表面，面朝 -Y，左 L = +X，原点在脚底正中，单位米。
天鹅一年里绝大多数时候收着翅膀，所以翅膀做两套：FOLD# 骨头上是照形状堆出来的收拢的翅膀，WING# / TIP# 上是平展的翅膀；网页端把用不着的那套缩进身子里。
脖子四节加头，姿势由网页端按“每一节朝哪个方向”反解。
尺寸：查到的——疣鼻天鹅全长 125–160 厘米、翼展 200–240 厘米（Cornell All About Birds、Wikipedia），站高 84–109 厘米（dimensions.com）；这里全长约 1.45 米、展翅 2.15 米、S 形颈时头顶高 1.08 米。
脖子各节长短、翅膀分层、野鸭的尺寸（褐 58 厘米、黑 42 厘米）是按照片比例估的。
"""
import importlib.util
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("m4_kit", os.path.join(HERE, "m4_kit.py"))
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
A, X = K.load("m4_animals"), K.load("m4_export")
FIXED, both, Body, Skin = A.FIXED, A.both, A.Body, A.Skin
smooth, pick, blotch, dapple, unit = A.smooth, A.pick, A.blotch, A.dapple, K.unit
SHOT, ONLY = os.environ.get("M16_SHOT", ""), [q for q in os.environ.get("M16_ONLY", "").split(",") if q]
lr = lambda s: "L" if s > 0 else "R"
UP = (0, 0, 1)


def flat(c):
    return lambda V, N: np.broadcast_to(c, (len(V), 3))


def vane(sk, f, root, tip, width, col, bone, thick=0.004, lift=0.004, n=3, point=0.35, mask=0.0, line=True):
    """贴着身体长的一片羽毛：根、尖先落到表面上，尖端略翘，盖住后一排的根。"""
    P = f.snap(np.array([root, tip], float), 4)
    N = f.grad(P, 0.01)
    r, t = P[0] + N[0] * lift * 0.2, P[1] + N[1] * lift
    m = unit(N[0] + N[1])
    side = unit(np.cross(t - r, m))
    mid = f.snap(((r + t) / 2)[None], 3)[0] + m * lift * 0.8
    bow = max(0.0, float((mid - (r + t) / 2) @ m)) / max(np.linalg.norm(t - r), 1e-6)
    A.blade(sk, r, t, side, width, col, bone, thick, bow, n=n, point=point, up=m, mask=mask, line=line)


# ============================================================================ 疣鼻天鹅
NECK = [(0, -0.300, 0.415), (0, -0.440, 0.535), (0, -0.432, 0.715), (0, -0.352, 0.872), (0, -0.384, 1.018)]      # 四节脖子的关节，S 形
HEAD = (0, -0.446, 1.046)


def make_swan(coll, mats, ph):
    R = A.rig("RIG_SWAN", both([
        ("body", None, (0, 0.05, 0.38)), ("neck1", "body", NECK[0]), ("neck2", "neck1", NECK[1]), ("neck3", "neck2", NECK[2]), ("neck4", "neck3", NECK[3]), ("head", "neck4", NECK[4]),
        ("eye", "head", (0, -0.480, 1.064)), ("glint", "head", (0, -0.480, 1.064)), ("tail", "body", (0, 0.440, 0.400)),
        ("fold#", "body", (0.125, -0.140, 0.460)), ("wing#", "body", (0.115, -0.150, 0.500)), ("tip#", "wing#", (0.560, -0.215, 0.500)),
        ("la#", "body", (0.100, 0.060, 0.235)), ("lb#", "la#", (0.100, 0.100, 0.115))]))
    f = Body()
    f.ell((0, 0.060, 0.375), (0.198, 0.400, 0.178), "body", k=0.08).ell((0, -0.190, 0.360), (0.165, 0.200, 0.165), "body", k=0.08).ell((0, 0.330, 0.400), (0.115, 0.190, 0.100), "body", k=0.08).ell((0, 0.490, 0.440), (0.062, 0.110, 0.036), "tail", k=0.05)
    f.cone((0, -0.250, 0.375), NECK[1], 0.104, 0.058, "neck1", k=0.07)
    for i, (r0, r1) in enumerate(((0.055, 0.043), (0.043, 0.036), (0.036, 0.034))):
        f.cone(NECK[i + 1], NECK[i + 2], r0, r1, "neck%d" % (i + 2), k=0.03)
    f.cone(NECK[4], HEAD, 0.034, 0.041, "head", k=0.03).ell((0, -0.462, 1.052), (0.0390, 0.0600, 0.0410), "head", k=0.02).cone((0, -0.490, 1.040), (0, -0.536, 1.010), 0.033, 0.0255, "head", k=0.02)
    f.pair("ell", (0.095, 0.065, 0.250), (0.060, 0.080, 0.062), "la#", k=0.04)
    wf = Body()                                                                           # 收着的翅膀：肩头鼓、中段拱过背、尾端收尖搭在尾巴上
    wf.pair("ell", (0.150, -0.050, 0.440), (0.070, 0.180, 0.118), "fold#", k=0.05).pair("ell", (0.128, 0.170, 0.482), (0.082, 0.260, 0.120), "fold#", k=0.07).pair("ell", (0.066, 0.360, 0.512), (0.050, 0.185, 0.058), "fold#", k=0.06)
    lg = Body()
    lg.pair("cone", (0.100, 0.070, 0.215), (0.100, 0.100, 0.115), 0.021, 0.0145, "la#", k=0.012).pair("ell", (0.100, 0.100, 0.115), (0.0180, 0.0190, 0.0200), "lb#", k=0.008).pair("cone", (0.100, 0.100, 0.115), (0.100, 0.060, 0.022), 0.0135, 0.0130, "lb#", k=0.008)
    for a, L in ((-0.46, 0.120), (0.0, 0.140), (0.46, 0.120), (math.pi, 0.040)):
        lg.pair("cone", (0.100, 0.058, 0.014), (0.100 + math.sin(a) * L, 0.058 - math.cos(a) * L, 0.0075), 0.0115, 0.0065, "lb#", k=0.008)
    wht, cool, warm = ph("#FCFAF4"), ph("#E4E7EC"), ph("#F3E8D2")
    org, blk, foot = ph("#E9742B"), ph("#232226"), ph("#3B3C40")

    def coat(P, N):
        y, z = P[:, 1], P[:, 2]
        rust = 0.030 - np.abs(z - 1.04) * 0.4 + blotch(P, 3, 20, 0.012)                    # 头顶、脖子上半截常年埋进水里，染着一点锈黄
        c = pick(P, wht, (cool, np.where(N[:, 2] < -0.35, 0.02, -1)))
        k = (np.clip(rust / 0.05, 0, 1) * (z > 0.80) * 0.45)[:, None]
        c = c * (1 - k) + warm * k
        return pick(P, c, (blk, np.maximum(np.where(z > 0.96, -0.518 - y - (z - 1.02) * 0.35, -1), 0.0085 + np.clip(-y - 0.490, 0, 0.05) * 0.5 - np.abs(z - (1.060 + (y + 0.488) * 0.95)) - np.clip(y + 0.492, 0, 1) * 2))) * dapple(P, 0.035, 9)

    for lod in (0, 1, 2):
        rng, sk = np.random.default_rng(1600 + lod), Skin()
        A.put_shell(sk, f, (0.0150, 0.026, 0.045)[lod], (2300, 620, 170)[lod], coat, s=(0.034, 0.036, 0.040)[lod])
        A.put_shell(sk, wf, (0.0150, 0.028, 0.050)[lod], (900, 260, 84)[lod], lambda V, N: np.broadcast_to(wht * 0.97, (len(V), 3)) * dapple(V, 0.05, 10), s=0.03)
        if lod < 2:
            A.put_shell(sk, lg, (0.0065, 0.0125)[lod], (620, 170)[lod], flat(foot), s=0.008, clip0=True, mask=FIXED)
            for s in (1, -1):                                                               # 蹼：三趾之间一片，略高出地面
                t = [np.array([(0.100 + math.sin(a) * L) * s, 0.058 - math.cos(a) * L, 0.0085]) for a, L in ((-0.46, 0.116), (-0.2, 0.112), (0.0, 0.136), (0.2, 0.112), (0.46, 0.116))]
                V = np.array([(0.100 * s, 0.062, 0.018)] + t)
                F = [(0, i, i + 1) for i in range(1, 5)]
                n = np.cross(V[1] - V[0], V[2] - V[0])
                F = F if n[2] > 0 else [q[::-1] for q in F]
                sk.put(V, F, foot * 1.15, "lb" + lr(s), np.tile(UP, (len(V), 1)), 0.0, FIXED, line=False)
            A.eyes(sk, ph, f, (0.010, -0.482, 1.064), (1, -0.40, 0.12), 0.0064, 0.0068, lod=lod, lift=0.0024, rim="#1B1A1D")
        bill = Body()                                                                      # 橙色的长嘴，边上一道黑，嘴尖一颗黑甲；额头上的疣
        bill.cone((0, -0.520, 1.020), (0, -0.622, 0.948), 0.0260, 0.0150, "head", k=0.01).ell((0, -0.626, 0.942), (0.0195, 0.0230, 0.0105), "head", k=0.014)
        A.put_shell(sk, bill, (0.0055, 0.0095, 0.019)[lod], (300, 100, 26)[lod],
                    lambda V, N: pick(V, org, (blk, 0.004 - np.abs((V[:, 2] - 1.001) - (V[:, 1] + 0.520) * 0.72 + 0.010) * 0.8), (blk, -0.634 - V[:, 1]), (blk, V[:, 1] + 0.524)) * dapple(V, 0.05, 30), s=0.01, mask=FIXED)
        kn = Body()
        kn.ell((0, -0.534, 1.043), (0.0150, 0.0185, 0.0165), "head", k=0.01).cone((0, -0.530, 1.036), (0, -0.560, 1.012), 0.0165, 0.0085, "head", k=0.012)
        A.put_shell(sk, kn, (0.0055, 0.010, 0.020)[lod], (150, 50, 14)[lod], flat(blk), s=0.01, mask=FIXED)
        if lod < 2:
            q = (1, 2)[lod]
            for s in (1, -1):                                                               # —— 收着的翅膀：小覆羽 → 大覆羽 → 次级飞羽拱过背 → 初级飞羽交叉在尾上
                b = "fold" + lr(s)
                for row, (y0, dy, z0, L, wd, m) in enumerate(((-0.165, 0.062, 0.470, 0.105, 0.066, 5), (-0.120, 0.066, 0.545, 0.125, 0.072, 5), (-0.140, 0.074, 0.400, 0.120, 0.070, 5), (0.020, 0.070, 0.440, 0.170, 0.074, 5))):
                    for i in range(0, m, q):
                        y = y0 + dy * i + rng.normal(0, 0.004)
                        z = z0 + rng.normal(0, 0.004) + 0.010 * i
                        vane(sk, wf, (0.260 * s, y, z), (0.235 * s, y + L, z + 0.020 + 0.012 * i), wd * (1, 1.5)[lod], np.array([wht * 0.93, wht]), b, 0.0036, 0.006, n=(3, 2)[lod], point=0.42)
                for i in range(0, 7, q):                                                    # 次级飞羽：一片压一片，往背上收拢
                    k = i / 6
                    vane(sk, wf, ((0.205 - 0.085 * k) * s, 0.115 + 0.020 * i, 0.470 + 0.105 * k), ((0.110 - 0.075 * k) * s, 0.420 + 0.016 * i, 0.505 + 0.050 * k), 0.072 * (1, 1.6)[lod], np.array([wht * 0.94, wht]), b, 0.0040, 0.008, n=(4, 2)[lod], point=0.38)
                for i in range(0, 4, q):                                                    # 初级飞羽的尖
                    A.blade(sk, ((0.085 - 0.008 * i) * s, 0.380 + 0.014 * i, 0.500 - 0.010 * i), ((0.022 - 0.012 * i) * s, 0.590 + 0.016 * i, 0.492 - 0.010 * i), (s, 0.25, 0), 0.046 * (1, 1.6)[lod], np.array([wht * 0.92, wht]), b, 0.0032, 0.02, n=(3, 1)[lod], point=0.45, up=(0.25 * s, 0, 1))
        wide, n = (1.0, 1.7, 3.2)[lod], (4, 2, 1)[lod]
        for s in (1, -1):                                                                   # —— 平展的翅膀
            w, t = "wing" + lr(s), "tip" + lr(s)
            if lod == 2:
                for bone, Q in ((w, ((.10, -.19), (.56, -.255), (.56, .10), (.10, .17))), (t, ((.56, -.255), (.86, -.21), (1.07, .02), (.86, .12), (.56, .10)))):
                    for dz in (.004, -.004):
                        V = np.array([(x * s, y, .500 + dz) for x, y in Q])
                        F = [tuple(range(len(Q)))]
                        if np.cross(V[1] - V[0], V[2] - V[0])[2] * dz < 0:
                            F = [F[0][::-1]]
                        sk.put(V, F, wht if dz > 0 else cool, bone, np.tile((0, 0, np.sign(dz)), (len(Q), 1)).astype(float), 0.0, 0.0)
                continue
            arm = Body()
            arm.cone((0.095 * s, -0.150, 0.500), (0.560 * s, -0.215, 0.502), 0.046, 0.028, w, k=0.01).cone((0.560 * s, -0.215, 0.502), (0.920 * s, -0.150, 0.502), 0.027, 0.009, t, k=0.01)
            A.put_shell(sk, arm, (0.0155, 0.027)[lod], (340, 100)[lod], lambda V, N: np.broadcast_to(wht, (len(V), 3)) * dapple(V, 0.04, 12), s=0.04)
            q = (1, 2)[lod]
            for i in range(0, 10, q):                                                       # 次级飞羽、中覆羽、小覆羽，三层
                x, y = 0.115 + 0.049 * i, -0.140 - 0.0070 * i
                L = 0.300 - 0.0035 * i
                A.blade(sk, (x * s, y, 0.498), ((x + 0.010) * s, y + L, 0.488), (1, 0, 0), 0.068 * wide, np.array([wht * 0.90, wht * 0.98]), w, 0.0030, 0.03, n=n, point=0.28, up=UP)
                A.blade(sk, (x * s, y - 0.010, 0.512), ((x + 0.006) * s, y + 0.165, 0.505), (1, 0, 0), 0.066 * wide, np.array([wht * 0.95, wht]), w, 0.0034, 0.03, n=max(2, n - 1), point=0.32, up=UP)
                if lod == 0:
                    A.blade(sk, (x * s, y - 0.030, 0.524), ((x + 0.004) * s, y + 0.070, 0.518), (1, 0, 0), 0.062, np.array([wht * 0.97, wht]), w, 0.0036, 0.03, n=2, point=0.34, up=UP)
            for i in range(0, 10, q):                                                       # 初级飞羽：扇形张开
                a = 1.40 - i * 0.118
                L = 0.290 + 0.020 * min(i, 6) - 0.012 * max(i - 6, 0)
                p = np.array([(0.570 + 0.040 * i) * s, -0.205 + 0.0085 * i, 0.500 - 0.0006 * i])
                A.blade(sk, p, p + np.array([math.cos(a) * L * s, math.sin(a) * L, -0.006]), (-math.sin(a) * s, math.cos(a), 0), 0.056 * wide, np.array([wht * 0.92, wht * 0.98]), t, 0.0028, 0.03, n=n, point=0.40, up=UP)
                if lod == 0:
                    A.blade(sk, p + (0, -0.012, 0.010), p + np.array([math.cos(a) * L * 0.5 * s, math.sin(a) * L * 0.5, 0.004]), (-math.sin(a) * s, math.cos(a), 0), 0.052, np.array([wht * 0.96, wht]), t, 0.0030, 0.03, n=2, point=0.40, up=UP)
        for i in range(-3, 4, (1, 1, 3)[lod]):                                               # 尾羽：短而尖，微微上翘
            A.blade(sk, (i * 0.020, 0.470, 0.440), (i * 0.026, 0.635 - 0.012 * abs(i), 0.462 - 0.004 * abs(i)), (1, 0, 0), 0.046 * (1, 1.2, 3)[lod], np.array([wht * 0.92, wht]), "tail", 0.0034, 0.02, n=(3, 2, 1)[lod], point=0.5, up=UP)
        sk.build("SWAN_L%d" % lod, coll, mats, R, bake=(0.38, 0.38, 0.2)[lod], dist=0.12)


# ============================================================================ 野鸭：褐的像斑嘴鸭，黑的像凤头潜鸭
def make_duck(coll, mats, ph, kind):
    B = kind == "DUCKB"
    s0 = 1.0 if B else 0.80                                                                 # 黑的小一号、更圆
    S = lambda *p: tuple(np.array(p) * s0)
    R = A.rig("RIG_" + kind, both([
        ("body", None, S(0, 0.0, 0.150)), ("neck1", "body", S(0, -0.125, 0.185)), ("neck2", "neck1", S(0, -0.158, 0.245)), ("head", "neck2", S(0, -0.165, 0.292)), ("eye", "head", S(0, -0.185, 0.305)), ("glint", "head", S(0, -0.185, 0.305)),
        ("tail", "body", S(0, 0.180, 0.165)), ("wing#", "body", S(0.055, -0.060, 0.195)), ("la#", "body", S(0.040, 0.020, 0.095)), ("lb#", "la#", S(0.040, 0.030, 0.040))]))
    f = Body()
    f.ell(S(0, 0.020, 0.155), S(0.082 + 0.008 * (not B), 0.170, 0.072 + 0.006 * (not B)), "body", k=0.03).ell(S(0, -0.095, 0.155), S(0.066, 0.075, 0.066), "body", k=0.03).ell(S(0, 0.185, 0.170), S(0.030, 0.062, 0.018), "tail", k=0.03)
    f.cone(S(0, -0.115, 0.180), S(0, -0.158, 0.245), 0.044 * s0, 0.032 * s0, "neck1", k=0.02).cone(S(0, -0.158, 0.245), S(0, -0.168, 0.290), 0.031 * s0, 0.032 * s0, "neck2", k=0.012).ell(S(0, -0.180, 0.302), S(0.0330, 0.0440, 0.0345), "head", k=0.012)
    if not B:
        f.cone(S(0, -0.160, 0.322), S(0, -0.112, 0.298), 0.012, 0.004, "head", k=0.012)       # 后脑一撮小辫
    lg = Body()
    lg.pair("cone", S(0.040, 0.024, 0.085), S(0.040, 0.030, 0.040), 0.0085, 0.0066, "la#", k=0.004).pair("cone", S(0.040, 0.030, 0.040), S(0.040, 0.018, 0.010), 0.0062, 0.0060, "lb#", k=0.004)
    for a, L in ((-0.44, 0.048), (0.0, 0.056), (0.44, 0.048)):
        lg.pair("cone", S(0.040, 0.018, 0.0085), S(0.040 + math.sin(a) * L, 0.018 - math.cos(a) * L, 0.0050), 0.0066, 0.0048, "lb#", k=0.012)
    dk, br, tan, crm, blk, wht = ph("#4B392B"), ph("#7C6147"), ph("#A98A66"), ph("#DCCBA8"), ph("#24252C"), ph("#F2EFE6")

    def coat(P, N):
        x, y, z = np.abs(P[:, 0]) / s0, P[:, 1] / s0, P[:, 2] / s0
        j = blotch(P, 2, 34, 0.006)
        if not B:
            side = np.where((y > -0.07) & (y < 0.135), 0.030 - np.abs(z - 0.142 + 0.02 * y) + j, -1)     # 黑背白胁
            return pick(P, blk, (wht, side), (ph("#3A3350"), np.where(z > 0.262, 0.02, -1))) * dapple(P, 0.08, 22)
        scale = np.sin(y * 105 + np.sin(z * 90) * 1.3) * np.cos(z * 80 + x * 60 + y * 25)               # 一片片带浅边的褐羽
        c = pick(P, br, (tan, (scale - 0.30) * 0.010), (dk, (-scale - 0.35) * 0.010))
        head = z - 0.236 + j
        c = pick(P, c, (crm, head), (dk, np.minimum(head, z - 0.314 + j)), (dk, np.minimum(head, 0.0075 - np.abs(z - 0.304 - (y + 0.185) * 0.12))))   # 淡黄脸，头顶和过眼线深褐
        return c * dapple(P, 0.06, 24)

    for lod in (0, 1, 2):
        sk = Skin()
        A.put_shell(sk, f, (0.0100, 0.0165, 0.026)[lod] * s0, (1100, 320, 96)[lod], coat, s=0.012)
        if lod < 2:
            A.put_shell(sk, lg, (0.0042, 0.0075)[lod], (300, 90)[lod], flat(ph("#D9772F") if B else ph("#5B6068")), s=0.005, clip0=True, mask=FIXED)
            A.eyes(sk, ph, f, S(0.008, -0.192, 0.307), (1, -0.42, 0.10), 0.0050 * s0, 0.0054 * s0, iris=None if B else "#F0C22E", lod=lod, lift=0.0016, rim="#1E1A18")
        bl = Body()
        bl.cone(S(0, -0.212, 0.296), S(0, -0.262, 0.283), 0.0135 * s0, 0.0110 * s0, "head", k=0.008).ell(S(0, -0.262, 0.281), S(0.0150, 0.0160, 0.0062), "head", k=0.008)
        A.put_shell(sk, bl, (0.0036, 0.0062, 0.010)[lod], (150, 52, 14)[lod], lambda V, N: pick(V, blk if B else ph("#8FA4B4"), (ph("#EDB62F") if B else blk, -(V[:, 1] / s0 + (0.252 if B else 0.266)))), s=0.01, mask=FIXED)
        q = (1, 2, 9)[lod]
        for s in (1, -1):                                                                    # 收着的翅膀：三排羽片，褐鸭露一小块蓝翼镜
            w = "wing" + lr(s)
            if lod == 2:
                continue
            for row, (y0, z0, L, wd, m, cc) in enumerate(((-0.070, 0.190, 0.070, 0.036, 4, br if B else blk), (-0.030, 0.206, 0.085, 0.038, 4, tan if B else blk), (0.040, 0.186, 0.110, 0.034, 3, dk if B else blk))):
                for i in range(0, m, q):
                    y = y0 + 0.036 * i
                    vane(sk, f, S(0.100 * s, y, z0), S((0.088 - 0.010 * i) * s, y + L, z0 + 0.004 * i), wd * s0 * (1, 1.6)[lod], np.array([cc * 0.85, cc * 1.18]), w, 0.0022, 0.0045, n=(2, 1)[lod], point=0.4)
            if B:
                vane(sk, f, S(0.110 * s, 0.050, 0.166), S(0.098 * s, 0.108, 0.170), 0.020, np.array([ph("#2C5AA8"), ph("#3E77C9")]), w, 0.0020, 0.0060, n=1, point=0.2, mask=FIXED)
            for i in range(0, 3, q):                                                          # 翅尖搭在尾上
                A.blade(sk, S((0.052 - 0.006 * i) * s, 0.130 + 0.012 * i, 0.200 - 0.004 * i), S((0.016 - 0.004 * i) * s, 0.232 + 0.010 * i, 0.194 - 0.004 * i), (s, 0.2, 0), 0.024 * s0, np.array([dk, dk * 0.7]) if B else np.array([blk, blk]), w, 0.0018, 0.02, n=2, point=0.5, up=(0.2 * s, 0, 1))
        for i in range(-2, 3, (1, 2, 4)[lod]):
            A.blade(sk, S(i * 0.009, 0.200, 0.172), S(i * 0.013, 0.268 - 0.008 * abs(i), 0.184), (1, 0, 0), 0.020 * s0, np.array([br, crm]) if B else np.array([blk, blk]), "tail", 0.0018, 0.02, n=1, point=0.5, up=UP)
        sk.build("%s_L%d" % (kind, lod), coll, mats, R, bake=0.35, dist=0.05)


# ============================================================================ 入口
def main():
    K.stage(floor=None) if not SHOT else K.stage()
    coll = K.ensure_coll("AST_Swan")
    hc, hb = A.tex_hide()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True)]
    ph = A.Pal(hc)
    if not ONLY or "swan" in ONLY:
        make_swan(coll, mats, ph)
    if not ONLY or "duck" in ONLY:
        make_duck(coll, mats, ph, "DUCKB")
        make_duck(coll, mats, ph, "DUCKK")
    if not ONLY:
        X.export("swan", coll)
    if SHOT:
        shots(coll)


def shots(coll):
    """检查图：收翅、展翅各看一遍。骨头缩放和网页端一致：收着时平展那套缩没，展开时反过来。"""
    def wings(open_):
        for ob in K.bpy.data.objects:
            if ob.type == "ARMATURE" and ob.name.startswith("RIG_SWAN"):
                for b in ob.pose.bones:
                    b.scale = (1, 1, 1) if not b.name.startswith(("fold", "wing")) else ((1, 1, 1) if b.name.startswith("wing") == open_ else (0.001,) * 3)
        K.bpy.context.view_layer.update()
    V, fs = K.Vector, []
    shots_ = [("SWAN_L0", (1.7, -1.9, 1.35), (0, 0.0, 0.52), 42, 0), ("SWAN_L0", (-0.55, -1.35, 1.12), (0, -0.44, 0.95), 60, 0), ("SWAN_L0", (1.4, 1.7, 1.2), (0, 0.1, 0.45), 45, 0), ("SWAN_L0", (1.6, -2.3, 1.9), (0, 0, 0.55), 32, 1), ("SWAN_L1", (1.7, -1.9, 1.35), (0, 0.0, 0.52), 42, 0), ("SWAN_L2", (1.7, -1.9, 1.35), (0, 0.0, 0.52), 42, 0),
              ("DUCKB_L0", (0.62, -0.62, 0.42), (0, 0, 0.17), 45, 0), ("DUCKK_L0", (0.62, -0.62, 0.42), (0, 0, 0.14), 50, 0), ("DUCKB_L2", (0.62, -0.62, 0.42), (0, 0, 0.17), 45, 0)]
    for n, eye, look, lens, open_ in shots_:
        if n not in coll.objects:
            continue
        for o in coll.objects:
            o.hide_render = o.name != n
        wings(bool(open_))
        fs.append(K.shoot(os.path.join(SHOT, "s%d.png" % len(fs)), V(eye), V(look), lens, (800, 620), 10))
    K.montage(os.path.join(SHOT, "swan.png"), fs, 3, (800, 620))


if __name__ == "__main__":
    main()
