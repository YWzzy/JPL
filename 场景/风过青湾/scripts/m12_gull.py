"""《风过青湾》M12 海鸥：黑尾鸥 → 资产包 gull（荣成海边最多的一种：深灰背、白头白肚、黄嘴尖上一道红一道黑、尾巴一条黑带）。

    Blender -b --factory-startup --python-exit-code 1 --python m12_gull.py
M12_SHOT=<目录> 顺手出检查图。做法照 m10_wild.py 的鹤：翅膀平展建模，收拢由骨头转；面朝 -Y，左 L = +X，原点在脚底正中，单位米。体长 47 厘米，翼展约 1.2 米。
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
SHOT = os.environ.get("M12_SHOT", "")
lr = lambda s: "L" if s > 0 else "R"


def make_gull(coll, mats, ph):
    R = A.rig("RIG_GULL", both([
        ("body", None, (0, 0.0, 0.165)), ("neck", "body", (0, -0.095, 0.195)), ("head", "neck", (0, -0.140, 0.262)), ("eye", "head", (0, -0.165, 0.282)), ("glint", "head", (0, -0.165, 0.282)),
        ("tail", "body", (0, 0.125, 0.172)), ("wing#", "body", (0.040, -0.062, 0.202)), ("tip#", "wing#", (0.262, -0.098, 0.202)),
        ("la#", "body", (0.026, 0.015, 0.118)), ("lb#", "la#", (0.026, 0.020, 0.016))]))
    f = Body()
    f.ell((0, 0.000, 0.168), (0.062, 0.128, 0.060), "body", k=0.03).ell((0, -0.075, 0.176), (0.052, 0.062, 0.054), "body", k=0.03).ell((0, 0.115, 0.172), (0.032, 0.070, 0.026), "tail", k=0.03)
    f.cone((0, -0.090, 0.192), (0, -0.142, 0.262), 0.044, 0.032, "neck", k=0.025).ell((0, -0.152, 0.277), (0.0315, 0.0400, 0.0330), "head", k=0.012)
    lg = Body()
    lg.pair("cone", (0.026, 0.012, 0.125), (0.026, 0.020, 0.016), 0.0075, 0.0052, "la#", k=0.004)
    for a, L in ((-0.42, 0.042), (0.0, 0.048), (0.42, 0.042)):
        lg.pair("cone", (0.026, 0.018, 0.008), (0.026 + math.sin(a) * L, 0.018 - math.cos(a) * L, 0.0045), 0.0058, 0.0040, "lb#", k=0.012)            # 蹼：三个脚趾融在一起
    wht, slate, dark, blk = ph("#FAF7EE"), ph("#5C636D"), ph("#4C525B"), ph("#22242A")
    yel, red, leg = ph("#EFC23A"), ph("#D2412E"), ph("#E3BE4A")

    def coat(P, N):
        back = np.where((P[:, 1] > -0.085) & (P[:, 1] < 0.135), P[:, 2] - 0.186 + 0.10 * np.abs(P[:, 0]) + A.blotch(P, 4, 40, 0.004), -1)            # 背上一片深灰，白肩白腰
        return A.pick(P, wht, (slate, back)) * A.dapple(P, 0.03, 30)
    tail_y = 0.175

    for lod in (0, 1, 2):
        sk = Skin()
        A.put_shell(sk, f, (0.0080, 0.0135, 0.021)[lod], (1150, 300, 74)[lod], coat, s=0.012)
        if lod < 2:
            A.put_shell(sk, lg, (0.0036, 0.0066)[lod], (420, 110)[lod], lambda V, N: np.broadcast_to(leg, (len(V), 3)), s=0.005, clip0=True, mask=FIXED)
            A.eyes(sk, ph, f, (0.008, -0.166, 0.284), (1, -0.42, 0.10), 0.0046, 0.0050, lod=lod, lift=0.0015, rim="#B8402F")
        bill = Body()
        bill.cone((0, -0.180, 0.274), (0, -0.236, 0.266), 0.0095, 0.0050, "head", k=0.004).ell((0, -0.233, 0.262), (0.0042, 0.0070, 0.0062), "head", k=0.004)
        A.put_shell(sk, bill, (0.0030, 0.0052, 0.0080)[lod], (150, 54, 18)[lod],
                    lambda V, N: np.where(V[:, 1:2] < -0.231, blk, np.where(V[:, 1:2] < -0.222, red, yel)), s=0.01, mask=FIXED)
        up = (0, 0, 1)
        wide, n = (1.0, 1.75, 3.6)[lod], (3, 2, 1)[lod]
        for s in (1, -1):
            w, t = "wing" + lr(s), "tip" + lr(s)
            if lod < 2:
                arm = Body()                                                          # 前缘：肩到腕往前伸，腕到指尖往后掠，飞起来才是一张弓
                arm.cone((0.036 * s, -0.058, 0.202), (0.262 * s, -0.098, 0.203), 0.0165, 0.0105, w, k=0.01).cone((0.262 * s, -0.098, 0.203), (0.470 * s, -0.052, 0.203), 0.0105, 0.0040, t, k=0.01)
                A.put_shell(sk, arm, (0.0062, 0.0105)[lod], (260, 70)[lod], lambda V, N: np.where(N[:, 2:3] > -0.1, slate, wht), s=0.015)
            if lod == 2:                                                              # 最远一档：每边两块整板，上灰下白、尖上黑
                for bone, Q, c in ((w, ((.030, -.070), (.262, -.108), (.262, .050), (.030, .095)), (slate, slate, slate * 1.25, slate * 1.25)), (t, ((.262, -.108), (.420, -.085), (.600, .030), (.420, .040), (.262, .050)), (slate, dark, blk, blk, slate * 1.2))):
                    for dz, cc in ((.0025, c), (-.0025, tuple(wht if k < 3 else ph("#8C9096") for k in range(len(Q))) if bone == w else (wht, ph("#8C9096"), blk, blk, wht))):
                        V = np.array([(x * s, y, .202 + dz) for x, y in Q])
                        N = np.tile((0, 0, np.sign(dz)), (len(Q), 1)).astype(float)
                        F = [tuple(range(len(Q)))]
                        if np.cross(V[1] - V[0], V[2] - V[0])[2] * dz < 0:
                            F = [F[0][::-1]]
                        sk.put(V, F, np.array(cc), bone, N, 0.0, FIXED)
                continue
            q = (1, 2)[lod]
            for i in range(0, 8, q):                                                  # 次级飞羽：上面深灰、后缘一道白，底下整片白
                x, y = 0.052 + 0.0285 * i, -0.055 - 0.0050 * i
                L = 0.158 - 0.0020 * i
                for dz, c0, c1 in ((0.0030, slate, wht), (-0.0015, wht * 0.97, wht)):
                    A.blade(sk, (x * s, y, 0.202 + dz), ((x + 0.006) * s, y + L, 0.199 + dz), (1, 0, 0), 0.042 * wide, np.array([c0, c0 * 0.6 + c1 * 0.4]) if dz > 0 else np.array([c0, c1]), w, 0.0016, 0.03, n=n, point=0.25, up=up, line=dz > 0)
                if lod < 2:
                    A.blade(sk, (x * s, y - 0.012, 0.2085), ((x + 0.004) * s, y + 0.080, 0.2060), (1, 0, 0), 0.042 * wide, np.array([slate * 1.05, dark]), w, 0.0018, 0.04, n=max(1, n - 1), point=0.3, up=up)
                    A.blade(sk, (x * s, y + L * 0.80, 0.2028), ((x + 0.006) * s, y + L * 1.03, 0.2012), (1, 0, 0), 0.040 * wide, np.array([wht, wht]), w, 0.0014, 0.0, n=1, point=0.3, up=up, line=False)
            for i in range(0, 9, q):                                                  # 初级飞羽：黑，越往外越长、越往外指
                a = 1.42 - i * 0.112
                L = 0.150 + 0.0150 * i
                b = np.array([(0.262 + 0.0215 * i) * s, -0.092 + 0.0045 * i, 0.2030 - 0.0004 * i])
                e = b + np.array([math.cos(a) * L * s, math.sin(a) * L, -0.002])
                g = slate * (1 - i / 11) + blk * (i / 11)
                A.blade(sk, b, e, (-math.sin(a) * s, math.cos(a), 0), 0.036 * wide, np.array([g, blk]), t, 0.0016, 0.03, n=n, point=0.42, up=up)
                if lod < 2:
                    A.blade(sk, b - (0, 0, 0.0030), b + (e - b) * 0.55 - (0, 0, 0.0030), (-math.sin(a) * s, math.cos(a), 0), 0.036 * wide, np.array([wht * 0.95, ph("#8C9096")]), t, 0.0014, 0.0, n=1, point=0.4, up=(0, 0, -1), line=False)
        k = (1, 1, 2)[lod]
        for i in range(-3, 4, k):                                                      # 尾羽：白，末端一条黑带
            x, dx = i * 0.0105, i * 0.0100
            r0, r1 = np.array([x, 0.140, 0.176]), np.array([x + dx, 0.268, 0.168])
            m0, m1 = r0 + (r1 - r0) * 0.60, r0 + (r1 - r0) * 0.92
            A.blade(sk, r0, r1, (1, 0, 0), 0.022 * (1, 1.2, 2.2)[lod], np.array([wht, wht]), "tail", 0.0016, 0.03, n=min(n, 2), point=0.2, up=up)
            A.blade(sk, m0 + (0, 0, 0.0016), m1 + (0, 0, 0.0016), (1, 0, 0), 0.026 * (1, 1.2, 2.2)[lod], np.array([blk, blk]), "tail", 0.0015, 0.0, n=1, point=0.1, up=up, line=False)
            if lod < 2:
                A.blade(sk, m0 - (0, 0, 0.0016), m1 - (0, 0, 0.0016), (1, 0, 0), 0.026 * (1, 1.2)[lod], np.array([blk, blk]), "tail", 0.0015, 0.0, n=1, point=0.1, up=(0, 0, -1), line=False)
        ob = sk.build("GULL_L%d" % lod, coll, mats, R, bake=0.35, dist=0.05)
        ob = ob or bpy_ob("GULL_L%d" % lod)
        print("  GULL_L%d 三角 %d" % (lod, K.tris_of(ob)), flush=True)


def bpy_ob(n):
    import bpy
    return bpy.data.objects[n]


def main():
    K.stage(floor=None) if not SHOT else K.stage()
    coll = K.ensure_coll("AST_Gull")
    hc, hb = A.tex_hide()
    mats = [K.mat_paint("MAT_AN_Hide", hc, hb, 0.5, box=True)]
    make_gull(coll, mats, A.Pal(hc))
    X.export("gull", coll)
    if SHOT:
        fs = []
        for n, eye, look, lens in (("GULL_L0", (.95, -1.15, .75), (0, 0, .19), 45), ("GULL_L0", (-.3, -.55, .32), (0, -.08, .21), 45), ("GULL_L0", (.5, -.5, -.75), (0, 0, .19), 40), ("GULL_L1", (.95, -1.15, .75), (0, 0, .19), 45), ("GULL_L2", (.95, -1.15, .75), (0, 0, .19), 45)):
            for o in coll.objects:
                o.hide_render = o.name != n
            fs.append(K.shoot(os.path.join(SHOT, "g%d.png" % len(fs)), K.Vector(eye), K.Vector(look), lens, (800, 560), 16))
        K.montage(os.path.join(SHOT, "gull.png"), fs, 3, (800, 560))


if __name__ == "__main__":
    main()
