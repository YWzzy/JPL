"""《风过青湾》M10 野外的动物：梅花鹿（母鹿、公鹿）、赤狐、野兔、丹顶鹤 → 资产包 wild。

    Blender -b --factory-startup --python-exit-code 1 --python m10_wild.py
M10_SHOT=<目录> 顺手出检查图；M10_ONLY=deer,fox 只建这几种（不导出）。

身体、毛束、眼睛、耳朵的做法全部沿用 m4_animals.py（同一张皮毛贴图、同一套约定）。四条腿的骨头名与狗、猫相同，网页端共用一套步子；
鹤的翅膀平展建模，收拢由骨头转。面朝 -Y，左 L = +X，原点在脚底正中，单位米。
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
smooth, pick, blotch, dapple = A.smooth, A.pick, A.blotch, A.dapple
SHOT, ONLY = os.environ.get("M10_SHOT", ""), [q for q in os.environ.get("M10_ONLY", "").split(",") if q]


def lr(s):
    return "L" if s > 0 else "R"


# ============================================================================ 梅花鹿
def deer_rig():
    return A.rig("RIG_DEER", both([
        ("body", None, (0, 0.10, 0.74)), ("chest", "body", (0, -0.14, 0.76)), ("neck", "chest", (0, -0.32, 0.84)), ("head", "neck", (0, -0.500, 1.110)),
        ("eye", "head", (0, -0.565, 1.150)), ("glint", "head", (0, -0.565, 1.150)), ("ear#", "head", (0.052, -0.492, 1.172)),
        ("tail1", "body", (0, 0.435, 0.815)), ("tail2", "tail1", (0, 0.470, 0.745)),
        ("fa#", "chest", (0.082, -0.265, 0.640)), ("fb#", "fa#", (0.082, -0.285, 0.385)), ("fc#", "fb#", (0.082, -0.268, 0.080)),
        ("ha#", "body", (0.086, 0.315, 0.670)), ("hb#", "ha#", (0.086, 0.435, 0.360)), ("hc#", "hb#", (0.086, 0.392, 0.080))]))


def make_deer(coll, mats, ph):
    R = deer_rig()
    f = Body()
    f.ell((0, -0.165, 0.735), (0.122, 0.195, 0.160), "chest", k=0.07).ell((0, 0.075, 0.750), (0.116, 0.245, 0.134), "body", k=0.07).ell((0, 0.295, 0.765), (0.114, 0.150, 0.138), "body", k=0.07)
    f.ell((0, -0.295, 0.785), (0.090, 0.090, 0.125), "chest", k=0.06).cone((0, -0.275, 0.835), (0, -0.475, 1.070), 0.096, 0.056, "neck", k=0.06)
    f.pair("ell", (0.078, 0.325, 0.625), (0.058, 0.112, 0.160), "ha#", k=0.05).pair("ell", (0.080, -0.235, 0.620), (0.048, 0.080, 0.145), "fa#", k=0.05)
    f.ell((0, 0.452, 0.775), (0.030, 0.034, 0.072), "tail1", k=0.02)
    lg = A.leg_body(dict(f=((0.082, -0.262, 0.575), (0.082, -0.285, 0.385), (0.082, -0.268, 0.088)), h=((0.086, 0.345, 0.560), (0.086, 0.434, 0.360), (0.086, 0.392, 0.088)), r=0.74))
    h = Body()
    h.ell((0, -0.518, 1.130), (0.060, 0.074, 0.062), "head", k=0.03).cone((0, -0.550, 1.112), (0, -0.662, 1.056), 0.049, 0.029, "head", k=0.035)
    h.pair("ell", (0.032, -0.548, 1.105), (0.030, 0.046, 0.036), "head", k=0.025).ell((0, -0.674, 1.052), (0.026, 0.021, 0.022), "head", k=0.012)
    tan, back, cream, dark, white = ph("#B97C45"), ph("#8D5831"), ph("#EBDABD"), ph("#5A3A26"), ph("#FBF5E8")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 1, 14, 0.010)
        c = tan + (back - tan) * smooth(0.80, 0.90, z + 0.02 * N[:, 2])[:, None] * np.where(y > -0.36, 0.75, 0.35)[:, None]
        belly = np.where((y > -0.30) & (y < 0.36), 0.640 - z + np.clip(0.06 - a, 0, 1) * 0.5, -1)
        rump = np.where(y > 0.36, 0.056 - np.hypot(a * 0.72, (z - 0.755) * 0.62) - np.clip(0.43 - y, 0, 1) * 0.8, -1)
        throat = np.where((y < -0.33) & (N[:, 1] < -0.2), 0.026 - a, -1)
        return pick(P, c, (cream, belly + j), (dark, np.where((y > -0.25) & (y < 0.44) & (z > 0.80), 0.013 - a, -1) + j * 0.3), (white, rump + j * 0.7), (cream, throat + j * 0.6)) * dapple(P, 0.05, 12)

    def leg(P, N):
        z = P[:, 2]
        k = smooth(0.52, 0.18, z)[:, None]
        return pick(P, tan * (1 - k) + ph("#A06C40") * k, (dark, 0.052 - z)) * dapple(P, 0.05, 20)

    def mug(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 3, 22, 0.006)
        chin = np.where(y < -0.55, (1.076 + (y + 0.60) * 0.42) - z, -1)
        brow = np.where((y > -0.60) & (z > 1.13), 0.020 - np.hypot(a - 0.030, (y + 0.566) * 0.7), -1)
        return pick(P, tan + (back - tan) * smooth(1.150, 1.195, z)[:, None] * 0.7, (cream, chin + j), (cream, brow + j * 0.3), (ph("#8A5A36"), np.where(y < -0.60, 0.010 - a, -1) * (z > 1.06))) * dapple(P, 0.04, 20)

    rows = [(0.845, 0.066, 0.0165), (0.800, 0.074, 0.0195), (0.750, 0.082, 0.0205), (0.700, 0.090, 0.0180)]                 # 白斑：背脊两侧成行，往肚子渐大又变稀
    for stag in (0, 1):
        for lod in (0, 1):
            rng, sk = np.random.default_rng(700 + lod), Skin()
            A.put_shell(sk, f, (0.0165, 0.030)[lod], (3600, 900)[lod], coat, s=0.022)
            A.put_shell(sk, lg, (0.0090, 0.017)[lod], (2200, 620)[lod], leg, s=0.010, clip0=True)
            A.put_shell(sk, h, (0.0085, 0.015)[lod], (1300, 380)[lod], mug, s=0.008)
            A.eyes(sk, ph, h, (0.022, -0.548, 1.146), (1, -0.55, 0.08), 0.0128, 0.0150, lod=lod, rim="#3A2419", lift=0.0040)
            for s in (1, -1):
                V, F, N, inn = A.leaf_ear((0.046 * s, -0.496, 1.170), (0.138 * s, -0.462, 1.246), np.array([0.40 * s, -1, 0.10]), 0.034, cup=0.38, thick=0.007, nu=(8, 4)[lod], nv=5)
                sk.put(V, F, np.where(inn[:, None], ph("#E9CDB4"), tan * 0.92) * np.where((V[:, 2] > 1.232)[:, None], 0.62, 1.0), "ear" + lr(s), N, np.where(inn, 0.12, 0.0), 0.0)
            p, n = A.cast(h, (0, -0.64, 1.056), (0, -1, 0.10))
            V, F, N = A.dome(p - n * 0.004, n, (0, 0, 1), 0.0185, 0.0135, 0.0085, 10, 3)
            sk.put(V, F, ph("#2A1F1E"), "head", N, 0.0, FIXED)
            i = 0
            for z, step, r in rows:
                for y in np.arange(-0.20, 0.40, step * (1, 1.5)[lod]):
                    for s in (1, -1):
                        yy, zz = y + rng.normal(0, 0.010) + (i % 2) * step * 0.3, z + rng.normal(0, 0.009) - 0.10 * (y - 0.1) ** 2
                        i += 1
                        try:
                            p, n = A.cast(f, (0.0, yy, zz - 0.02), (s, 0, (zz - 0.765) * 3.2))
                        except Exception:
                            continue
                        rr = r * rng.uniform(0.75, 1.15)
                        V, F, N = A.dome(p - n * 0.0012, n, (0, 1, 0.2), rr * 0.88, rr * 1.12, 0.0026, (8, 5)[lod], 1)
                        sk.put(V, F, white * 0.98, f.weights(V, 0.022), N, 0.0, 0.0, line=False)
            if stag:                                                 # 角：一根主枝往后往外弯，三处分叉
                for s in (1, -1):
                    beam = [(0.028, -0.500, 1.180), (0.052, -0.478, 1.250), (0.105, -0.452, 1.350), (0.142, -0.455, 1.455), (0.138, -0.492, 1.560), (0.118, -0.520, 1.605)]
                    tines = [([beam[1], (0.056, -0.545, 1.292), (0.062, -0.598, 1.360)], 0.0105), ([beam[3], (0.168, -0.505, 1.500), (0.176, -0.560, 1.565)], 0.0095), ([beam[4], (0.158, -0.465, 1.612), (0.172, -0.455, 1.660)], 0.0080)]
                    for path, r0 in [(beam, 0.0195)] + tines:
                        Q = np.array(path) * [s, 1, 1]
                        n_ = len(Q)
                        pc = K.tube([tuple(q) for q in Q], [r0 * (1 - 0.62 * i / (n_ - 1)) for i in range(n_)], (7, 4)[lod])
                        hh = np.clip((pc.V[:, 2] - 1.18) / 0.46, 0, 1)[:, None]
                        sk.put(pc.V, pc.F, ph("#6B4A33") * (1 - hh) + ph("#C9AE86") * hh, "head", None, 0.0, FIXED)
            if lod == 0:
                pts, _ = A.scatter(rng, f, 0.016, lambda V: np.full(len(V), 0.036), None, 2)
                y, z, a = pts[:, 1], pts[:, 2], np.abs(pts[:, 0])
                zone = [((y < -0.27) & (z < 0.86) & (z > 0.66), 0.070, 0.036, (0, 0.15, -1), 0.30), ((y > 0.42) & (z > 0.70), 0.060, 0.030, (0, 0.5, -0.9), 0.35), ((z < 0.635) & (np.abs(y - 0.05) < 0.24) & (a < 0.085), 0.045, 0.030, (0, 0.5, -1), 0.25)]
                if stag:
                    zone.append(((y < -0.30) & (z > 0.84) & (z < 1.02), 0.085, 0.040, (0, 0.55, -1), 0.28))             # 公鹿脖子上的长毛
                for m, L, wd, fl, lf in zone:
                    if m.any():
                        A.locks(sk, rng, f, pts[m], L, wd, lambda p, d=fl: np.array([p[0] * 2, *d[1:]]), coat, lambda P: f.weights(P, 0.02), lift=lf)
            sk.build("%s_L%d" % (("DOE", "STAG")[stag], lod), coll, mats, R, bake=0.5, dist=0.16)


# ============================================================================ 赤狐
def make_fox(coll, mats, ph):
    R = A.rig("RIG_FOX", both([
        ("body", None, (0, 0.05, 0.300)), ("chest", "body", (0, -0.04, 0.305)), ("neck", "chest", (0, -0.160, 0.335)), ("head", "neck", (0, -0.240, 0.412)),
        ("eye", "head", (0, -0.305, 0.446)), ("glint", "head", (0, -0.305, 0.446)), ("ear#", "head", (0.036, -0.245, 0.480)),
        ("tail1", "body", (0, 0.232, 0.322)), ("tail2", "tail1", (0, 0.335, 0.286)), ("tail3", "tail2", (0, 0.455, 0.258)),
        ("fa#", "chest", (0.046, -0.140, 0.285)), ("fb#", "fa#", (0.046, -0.116, 0.170)), ("fc#", "fb#", (0.046, -0.134, 0.028)),
        ("ha#", "body", (0.048, 0.160, 0.285)), ("hb#", "ha#", (0.048, 0.226, 0.116)), ("hc#", "hb#", (0.048, 0.204, 0.028))]))
    f = Body()
    f.ell((0, -0.092, 0.290), (0.062, 0.112, 0.080), "chest", k=0.04).ell((0, 0.035, 0.296), (0.056, 0.135, 0.068), "body", k=0.04).ell((0, 0.148, 0.302), (0.057, 0.085, 0.070), "body", k=0.04)
    f.cone((0, -0.148, 0.338), (0, -0.232, 0.402), 0.056, 0.046, "neck", k=0.03).ell((0, -0.170, 0.300), (0.052, 0.050, 0.070), "chest", k=0.04)
    f.pair("ell", (0.045, 0.160, 0.244), (0.029, 0.058, 0.074), "ha#", k=0.025).pair("ell", (0.047, -0.122, 0.238), (0.026, 0.043, 0.070), "fa#", k=0.025)
    f.pair("cone", (0.046, -0.120, 0.178), (0.046, -0.133, 0.034), 0.0195, 0.0140, "fb#", k=0.012).pair("ell", (0.046, -0.146, 0.0165), (0.0175, 0.0270, 0.0170), "fc#", k=0.010)
    f.pair("cone", (0.047, 0.180, 0.200), (0.048, 0.226, 0.120), 0.028, 0.0165, "ha#", k=0.018).pair("cone", (0.048, 0.226, 0.116), (0.048, 0.206, 0.032), 0.0150, 0.0130, "hb#", k=0.010).pair("ell", (0.048, 0.192, 0.0165), (0.0170, 0.0265, 0.0170), "hc#", k=0.010)
    f.cone((0, 0.222, 0.322), (0, 0.335, 0.286), 0.021, 0.040, "tail1", k=0.02).cone((0, 0.335, 0.286), (0, 0.455, 0.258), 0.043, 0.052, "tail2", k=0.02).cone((0, 0.455, 0.258), (0, 0.575, 0.262), 0.050, 0.010, "tail3", k=0.02)
    h = Body()
    h.ell((0, -0.266, 0.440), (0.056, 0.056, 0.049), "head", k=0.02).cone((0, -0.300, 0.424), (0, -0.384, 0.405), 0.030, 0.0135, "head", k=0.025).pair("ell", (0.034, -0.270, 0.420), (0.032, 0.040, 0.030), "head", k=0.02)
    org, deep, wht, blk = ph("#DB7631"), ph("#B4521F"), ph("#F7EEDF"), ph("#3A2B2A")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 2, 26, 0.007)
        c = org + (deep - org) * (smooth(0.325, 0.368, z) * (y < 0.24))[:, None] * 0.75
        leg = np.where(y < 0.23, 0.150 - z, -1)
        bib = np.minimum(-0.135 - y, 0.372 - z) - np.clip(a - 0.030, 0, 1) * 0.9
        belly = np.where(np.abs(y - 0.02) < 0.15, 0.243 - z - np.clip(a - 0.035, 0, 1), -1)
        return pick(P, c, (wht, bib + j), (wht, belly + j), (blk, leg + j * 1.6), (wht, y - 0.500 + j * 1.6)) * dapple(P, 0.05, 20)

    def mug(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 4, 32, 0.004)
        cheek = np.where(y < -0.235, (0.4175 + np.clip(a - 0.018, 0, 1) * 0.30) - z, -1)
        return pick(P, org + (deep - org) * smooth(0.455, 0.490, z)[:, None] * 0.6, (wht, cheek + j), (ph("#7A3A1E"), np.where((y < -0.315) & (z > 0.408), 0.0085 - np.abs(a - 0.0155), -1))) * dapple(P, 0.04, 28)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(720 + lod), Skin()
        A.put_shell(sk, f, (0.0085, 0.0150)[lod], (4200, 1000)[lod], coat, s=0.012, clip0=True)
        A.put_shell(sk, h, (0.0062, 0.0105)[lod], (1300, 400)[lod], mug, s=0.006)
        A.eyes(sk, ph, h, (0.012, -0.285, 0.445), (0.85, -1, 0.12), 0.0088, 0.0098, iris="#C98A2C", lod=lod, pupil=0.72, lift=0.0028, rim="#2C1B17")
        for s in (1, -1):
            V, F, N, inn = A.leaf_ear((0.034 * s, -0.248, 0.476), (0.054 * s, -0.240, 0.560), np.array([0.34 * s, -1, 0.0]), 0.0290, cup=0.32, thick=0.006, nu=(7, 4)[lod], nv=5, tri=True)
            sk.put(V, F, np.where(inn[:, None], ph("#F0DCC8"), np.where((V[:, 2] > 0.505)[:, None], blk, org)), "ear" + lr(s), N, 0.0, 0.0)
        p, n = A.cast(h, (0, -0.375, 0.408), (0, -1, 0.10))
        V, F, N = A.dome(p - n * 0.002, n, (0, 0, 1), 0.0085, 0.0070, 0.0060, 9, 3)
        sk.put(V, F, ph("#211A1B"), "head", N, 0.0, FIXED)
        if lod == 0:
            pts, _ = A.scatter(rng, f, 0.0095, lambda V: np.full(len(V), 0.023), None, 2)
            y, z, a = pts[:, 1], pts[:, 2], np.abs(pts[:, 0])
            for m, L, wd, fl, lf in (((y < -0.13) & (z > 0.225) & (z < 0.40), 0.050, 0.026, (0, 0.25, -1), 0.30), (y > 0.27, 0.075, 0.030, (0, 1.0, -0.25), 0.34), ((z < 0.250) & (z > 0.20) & (np.abs(y - 0.02) < 0.12) & (a < 0.05), 0.030, 0.020, (0, 0.5, -1), 0.25), ((z > 0.335) & (y > -0.10) & (y < 0.20), 0.036, 0.022, (0, 1, -0.2), 0.10)):
                if m.any():
                    A.locks(sk, rng, f, pts[m], L, wd, lambda p, d=fl: np.array([p[0] * 3, *d[1:]]), coat, lambda P: f.weights(P, 0.014), lift=lf)
            pts, _ = A.scatter(rng, h, 0.0075, lambda V: np.full(len(V), 0.017), lambda V: (np.abs(V[:, 0]) > 0.040) & (V[:, 2] < 0.438), 2)
            A.locks(sk, rng, h, pts, 0.034, 0.017, lambda p: np.array([p[0] * 8, 0.8, -0.5]), mug, "head", lift=0.36)
        sk.build("FOX_L%d" % lod, coll, mats, R, bake=0.5, dist=0.09)


# ============================================================================ 野兔
def make_hare(coll, mats, ph):
    R = A.rig("RIG_HARE", both([
        ("body", None, (0, 0.045, 0.135)), ("chest", "body", (0, -0.015, 0.135)), ("neck", "chest", (0, -0.068, 0.150)), ("head", "neck", (0, -0.100, 0.186)),
        ("eye", "head", (0, -0.126, 0.202)), ("glint", "head", (0, -0.126, 0.202)), ("ear#", "head", (0.0135, -0.098, 0.216)),
        ("tail1", "body", (0, 0.148, 0.146)), ("tail2", "tail1", (0, 0.160, 0.152)),
        ("fa#", "chest", (0.024, -0.052, 0.112)), ("fb#", "fa#", (0.024, -0.038, 0.064)), ("fc#", "fb#", (0.024, -0.052, 0.013)),
        ("ha#", "body", (0.034, 0.078, 0.120)), ("hb#", "ha#", (0.034, 0.118, 0.058)), ("hc#", "hb#", (0.034, 0.090, 0.013))]))
    f = Body()
    f.ell((0, -0.030, 0.130), (0.040, 0.054, 0.045), "chest", k=0.03).ell((0, 0.045, 0.138), (0.049, 0.084, 0.057), "body", k=0.03).ell((0, 0.095, 0.132), (0.052, 0.058, 0.057), "body", k=0.03).cone((0, -0.055, 0.148), (0, -0.094, 0.180), 0.035, 0.028, "neck", k=0.02)
    f.pair("ell", (0.036, 0.084, 0.092), (0.023, 0.047, 0.045), "ha#", k=0.015).pair("cone", (0.034, 0.112, 0.062), (0.034, 0.092, 0.020), 0.0150, 0.0110, "hb#", k=0.010).pair("ell", (0.034, 0.062, 0.0110), (0.0125, 0.0400, 0.0110), "hc#", k=0.008)
    f.pair("cone", (0.024, -0.046, 0.100), (0.024, -0.039, 0.064), 0.0150, 0.0100, "fa#", k=0.012).pair("cone", (0.024, -0.039, 0.064), (0.024, -0.052, 0.014), 0.0095, 0.0080, "fb#", k=0.006).pair("ell", (0.024, -0.060, 0.0085), (0.0095, 0.0155, 0.0085), "fc#", k=0.005)
    f.ell((0, 0.156, 0.148), (0.019, 0.018, 0.021), "tail1", k=0.008)
    h = Body()
    h.ell((0, -0.112, 0.193), (0.0290, 0.0350, 0.0290), "head", k=0.012).ell((0, -0.140, 0.185), (0.0195, 0.0185, 0.0175), "head", k=0.012).pair("ell", (0.0105, -0.150, 0.181), (0.0105, 0.0095, 0.0090), "head", k=0.006)
    fur, back, wht = ph("#B08B62"), ph("#86643F"), ph("#F3E8D6")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 6, 40, 0.004)
        c = fur + (back - fur) * smooth(0.150, 0.190, z)[:, None] * 0.8
        return pick(P, c, (wht, np.where(y < 0.12, 0.092 - z - np.clip(a - 0.024, 0, 1) * 1.4, -1) + j), (wht, np.where(y > 0.138, 0.150 - z + 0.004, -1) + j), (ph("#C79C6B"), np.where((y < -0.05) & (z > 0.10), 0.020 - a, -1) + j)) * dapple(P, 0.09, 46)

    def mug(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 8, 50, 0.002)
        eye = 0.0125 - np.hypot(y + 0.122, z - 0.203)
        return pick(P, fur + (back - fur) * smooth(0.200, 0.222, z)[:, None] * 0.6, (wht, np.where(a > 0.016, eye, -1)), (wht, 0.178 - z + j)) * dapple(P, 0.07, 50)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(740 + lod), Skin()
        A.put_shell(sk, f, (0.0062, 0.0105)[lod], (2600, 700)[lod], coat, s=0.008, clip0=True)
        A.put_shell(sk, h, (0.0042, 0.0072)[lod], (900, 260)[lod], mug, s=0.005)
        A.eyes(sk, ph, h, (0.006, -0.118, 0.203), (1, -0.35, 0.10), 0.0066, 0.0070, lod=lod, lift=0.0024, rim="#4A3222")
        for s in (1, -1):
            V, F, N, inn = A.leaf_ear((0.012 * s, -0.098, 0.214), (0.027 * s, -0.066, 0.322), np.array([0.45 * s, -1, 0.25]), 0.0160, cup=0.42, thick=0.004, nu=(8, 4)[lod], nv=5)
            sk.put(V, F, np.where(inn[:, None], ph("#E8C0A8"), fur * 0.95) * np.where((V[:, 2] > 0.304)[:, None], 0.40, 1.0), "ear" + lr(s), N, np.where(inn, 0.10, 0.0), 0.0)
        p, n = A.cast(h, (0, -0.145, 0.190), (0, -1, 0.10))
        V, F, N = A.dome(p - n * 0.001, n, (0, 0, 1), 0.0042, 0.0030, 0.0022, 7, 2)
        sk.put(V, F, ph("#B9786A"), "head", N, 0.0, FIXED)
        if lod == 0:
            pts, _ = A.scatter(rng, f, 0.0070, lambda V: np.full(len(V), 0.015), lambda V: (V[:, 2] > 0.085) & (V[:, 2] < 0.19), 2)
            A.locks(sk, rng, f, pts, 0.024, 0.015, lambda p: np.array([p[0] * 3, 1.0, -0.45]), coat, lambda P: f.weights(P, 0.010), lift=0.12, thick=0.25)
            for s in (1, -1):
                for k in range(3):
                    r0, _ = A.cast(h, (0.008 * s, -0.14, 0.182), (0.8 * s, -0.8, -0.12 + 0.16 * k))
                    A.blade(sk, r0, r0 + np.array([0.042 * s, -0.004 + 0.006 * k, -0.006 + 0.008 * k]), (0, 0, 1), 0.0009, wht, "head", 0.0003, 0.06, mask=FIXED, n=3, point=0.9, line=False)
        sk.build("HARE_L%d" % lod, coll, mats, R, bake=0.45, dist=0.05)


# ============================================================================ 丹顶鹤
def make_crane(coll, mats, ph):
    R = A.rig("RIG_CRANE", both([
        ("body", None, (0, 0.0, 0.800)), ("neck1", "body", (0, -0.200, 0.850)), ("neck2", "neck1", (0, -0.275, 1.010)), ("head", "neck2", (0, -0.300, 1.190)),
        ("eye", "head", (0, -0.330, 1.215)), ("glint", "head", (0, -0.330, 1.215)), ("tail", "body", (0, 0.215, 0.800)),
        ("wing#", "body", (0.075, -0.110, 0.880)), ("tip#", "wing#", (0.520, -0.120, 0.880)),
        ("la#", "body", (0.045, 0.050, 0.720)), ("lb#", "la#", (0.045, 0.075, 0.400)), ("lc#", "lb#", (0.045, 0.050, 0.025))]))
    f = Body()
    f.ell((0, 0.020, 0.800), (0.108, 0.250, 0.108), "body", k=0.05).ell((0, -0.140, 0.815), (0.085, 0.110, 0.090), "body", k=0.05).ell((0, 0.230, 0.800), (0.050, 0.090, 0.040), "tail", k=0.04)
    f.cone((0, -0.170, 0.835), (0, -0.275, 1.010), 0.062, 0.035, "neck1", k=0.04).cone((0, -0.275, 1.010), (0, -0.300, 1.185), 0.034, 0.0255, "neck2", k=0.02).ell((0, -0.316, 1.210), (0.0290, 0.0440, 0.0300), "head", k=0.012)
    f.pair("ell", (0.045, 0.045, 0.715), (0.036, 0.046, 0.070), "la#", k=0.03)
    lg = Body()
    lg.pair("cone", (0.045, 0.055, 0.670), (0.045, 0.075, 0.400), 0.0135, 0.0095, "la#", k=0.006).pair("ell", (0.045, 0.075, 0.400), (0.0125, 0.0135, 0.0150), "lb#", k=0.006).pair("cone", (0.045, 0.075, 0.400), (0.045, 0.050, 0.025), 0.0085, 0.0080, "lb#", k=0.006)
    for a, L in ((-0.50, 0.085), (0.0, 0.098), (0.50, 0.085), (math.pi, 0.035)):
        lg.pair("cone", (0.045, 0.050, 0.014), (0.045 + math.sin(a) * L, 0.050 - math.cos(a) * L, 0.0070), 0.0085, 0.0050, "lc#", k=0.006)
    wht, blk, red = ph("#F8F5EC"), ph("#2C2B32"), ph("#D53A2E")

    def coat(P, N):
        a, z, y, j = np.abs(P[:, 0]), P[:, 2], P[:, 1], blotch(P, 9, 24, 0.006)
        neck = np.where(y < -0.18, z - 0.925 - (y + 0.24) * 0.25, -1)                 # 脖子黑，后脑到颈后一道白
        nape = np.where((z > 1.06) & (N[:, 1] > 0.05), 0.030 - a + (z - 1.10) * 0.10, -1)
        return pick(P, wht, (blk, neck + j), (wht, nape + j * 0.5), (blk, np.where((z > 1.18) & (y < -0.325), 0.02, -1))) * dapple(P, 0.045, 16)

    for lod in (0, 1):
        rng, sk = np.random.default_rng(760 + lod), Skin()
        A.put_shell(sk, f, (0.0135, 0.024)[lod], (2600, 640)[lod], coat, s=0.016)
        A.put_shell(sk, lg, (0.0062, 0.0115)[lod], (1000, 300)[lod], lambda V, N: np.broadcast_to(ph("#4B4A50"), (len(V), 3)) * dapple(V, 0.08, 40), s=0.006, clip0=True, mask=FIXED)
        A.eyes(sk, ph, f, (0.006, -0.328, 1.214), (1, -0.45, 0.05), 0.0052, 0.0056, lod=lod, lift=0.0018, rim="#1C1B20")
        p, n = A.cast(f, (0, -0.318, 1.212), (0, -0.25, 1))
        V, F, N = A.dome(p - n * 0.004, n, (0, 1, 0), 0.0215, 0.0290, 0.0085, 10, 2)
        sk.put(V, F, red, "head", N, 0.0, FIXED)
        bk = Body()
        bk.cone((0, -0.350, 1.206), (0, -0.500, 1.180), 0.0120, 0.0028, "head", k=0.004)
        A.put_shell(sk, bk, (0.0040, 0.0075)[lod], (180, 60)[lod], lambda V, N: np.broadcast_to(ph("#8F8C5E"), (len(V), 3)) * np.where((V[:, 1:2] < -0.47), 1.2, 1.0), s=0.01, mask=FIXED)
        q = (1, 2)[lod]
        for s in (1, -1):
            w, t = "wing" + lr(s), "tip" + lr(s)
            arm = Body()
            arm.cone((0.060 * s, -0.095, 0.880), (0.520 * s, -0.130, 0.880), 0.036, 0.021, w, k=0.01).cone((0.520 * s, -0.130, 0.880), (0.960 * s, -0.070, 0.880), 0.020, 0.007, t, k=0.01)
            A.put_shell(sk, arm, (0.012, 0.020)[lod], (420, 130)[lod], lambda V, N: np.broadcast_to(wht, (len(V), 3)) * dapple(V, 0.05, 20), s=0.03)
            for i in range(0, 9, q):                                 # 次级飞羽：靠身体那几片是黑的，收翅时垂在尾上
                x = 0.085 + 0.054 * i
                c = blk if i < 6 else wht * 0.96
                A.blade(sk, (x * s, -0.100, 0.878 - 0.0008 * i), ((x + 0.012 * i - 0.02) * s, 0.285 - 0.006 * i * i + 0.03 * (i < 5), 0.872 - 0.0008 * i), (1, 0, 0), 0.088 * (1, 1.7)[lod], np.array([c, c * 0.90]), w, 0.0030, 0.02, n=(4, 2)[lod], up=(0, 0, 1))
            for i in range(0, 8, q):                                 # 覆羽：盖在上面一层，短、白
                x = 0.080 + 0.060 * i
                A.blade(sk, (x * s, -0.118, 0.892), ((x + 0.010 * i) * s, 0.070 - 0.004 * i, 0.886), (1, 0, 0), 0.084 * (1, 1.7)[lod], np.array([wht, wht * 0.94]), w, 0.0032, 0.03, n=(3, 2)[lod], up=(0, 0, 1))
            for i in range(0, 10, q):                                # 初级飞羽：扇形张开，指尖分开
                a = 0.10 + i * 0.148
                L = 0.52 - 0.012 * i
                b = np.array([(0.540 + 0.044 * (9 - i)) * s, -0.105 + 0.004 * (9 - i), 0.880 - 0.0006 * i])
                A.blade(sk, b, b + np.array([math.cos(a) * L * s * 0.92, math.sin(a) * L, -0.004]), (-math.sin(a) * s, math.cos(a), 0), 0.066 * (1, 1.6)[lod], np.array([wht, wht * 0.90]), t, 0.0026, 0.02, n=(4, 2)[lod], up=(0, 0, 1))
        for i in range(0, 5, q):
            x = (i - 2) * 0.020
            A.blade(sk, (x, 0.200, 0.806), (x * 2.2, 0.385, 0.790), (1, 0, 0), 0.050 * (1, 1.6)[lod], np.array([wht, wht * 0.92]), "tail", 0.0030, 0.02, n=3, up=(0, 0, 1))
        sk.build("CRANE_L%d" % lod, coll, mats, R, bake=0.35, dist=0.10)


MAKE = dict(deer=make_deer, fox=make_fox, hare=make_hare, crane=make_crane)


def main():
    K.stage(floor=None) if not SHOT else K.stage()
    coll = K.ensure_coll("AST_Wild")
    hc, hb = A.tex_hide()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True)]
    ph = A.Pal(hc)
    for k, fn in MAKE.items():
        if not ONLY or k in ONLY:
            fn(coll, mats, ph)
    if not ONLY:
        X.export("wild", coll)
    if SHOT:
        views = dict(DOE_L0=((1.5, -1.5, 1.2), (0, -0.08, 0.72), 40), STAG_L0=((1.7, -1.5, 1.3), (0, -0.08, 0.86), 36), FOX_L0=((0.75, -0.72, 0.55), (0, 0.06, 0.27), 40), HARE_L0=((0.34, -0.36, 0.26), (0, 0.0, 0.15), 40), CRANE_L0=((1.5, -2.1, 1.7), (0, 0.0, 0.85), 34))
        fs = []
        for n, (eye, look, lens) in views.items():
            if n in coll.objects:
                for o in coll.objects:
                    o.hide_render = o.name != n
                fs.append(K.shoot(os.path.join(SHOT, n + ".png"), K.Vector(eye), K.Vector(look), lens, (900, 800), 16))
        K.montage(os.path.join(SHOT, "wild.png"), fs, 3, (900, 800))


if __name__ == "__main__":
    main()
