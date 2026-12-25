"""《风过青湾》M5 补充资产：五家新店 jshops / jshops_far、五合目与湖边小件 station。

    Blender -b --factory-startup --python-exit-code 1 --python m5_more.py -- jshops jshops_far station

房屋、招牌、车身的做法全部借用 m5_town.py，这里只换招牌、配色和尺寸，不另起一套。
行人原来也在这里，已换成 m7_folk.py 的骨骼人物。
"""
import importlib.util
import math
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("m4_kit", S + "/m4_kit.py")
K = importlib.util.module_from_spec(spec)
sys.modules["m4_kit"] = K
spec.loader.exec_module(K)
T, X = K.load("m5_town"), K.load("m4_export")

import bpy
import numpy as np

pi, cos, sin, A3, at, fill = math.pi, math.cos, math.sin, T.A3, T.at, T.fill
TAU = 2 * pi

# ============================================================================ 招牌二：4×4 画布
T.GLYPH.update({
    "五": [[(.10, .92), (.90, .92)], [(.42, .92), (.34, .08)], [(.20, .54), (.74, .54), (.72, .08)], [(.05, .08), (.95, .08)]],
    "合": [[(.50, .98), (.28, .74), (.04, .58)], [(.50, .98), (.72, .74), (.96, .58)], [(.30, .57), (.70, .57)], [(.22, .38), (.22, .04), (.78, .04), (.78, .38), (.22, .38)]],
    "目": [[(.22, .94), (.22, .04), (.78, .04), (.78, .94), (.22, .94)], [(.22, .64), (.78, .64)], [(.22, .34), (.78, .34)]],
    "中": [[(.14, .72), (.14, .34), (.86, .34), (.86, .72), (.14, .72)], [(.50, .98), (.50, .02)]],
    "口": [[(.16, .82), (.16, .10), (.84, .10), (.84, .82), (.16, .82)]],
    "河": T._W3 + [[(.34, .88), (.97, .88)], [(.84, .88), (.84, .06), (.72, .12)], [(.42, .64), (.42, .32), (.66, .32), (.66, .64), (.42, .64)]],
    "湖": T._W3 + [[(.36, .72), (.64, .72)], [(.50, .96), (.50, .50)], [(.38, .46), (.38, .12), (.62, .12), (.62, .46), (.38, .46)], [(.72, .92), (.72, .30), (.66, .04)], [(.72, .92), (.95, .92), (.95, .06), (.86, .10)],
                    [(.72, .66), (.95, .66)], [(.72, .42), (.95, .42)]],
})
CELLS = dict(tea=(.05, 3.55, 1.95, 3.95), rice=(2.05, 3.55, 3.95, 3.95), flower=(.05, 3.05, 1.95, 3.45), book=(2.05, 3.05, 3.95, 3.45), food=(.05, 2.55, 1.95, 2.95), lodge=(2.05, 2.55, 3.95, 2.95),
             v_tea=(.05, 1.05, .45, 2.45), v_rice=(.55, 1.05, .95, 2.45), v_flower=(1.05, 1.05, 1.45, 2.45), v_book=(1.55, 1.05, 1.95, 2.45), v_food=(2.05, 1.05, 2.45, 2.45),
             l_tea=(.05, .05, .45, .95), l_rice=(.55, .05, .95, .95), l_flower=(1.05, .05, 1.45, .95), l_book=(1.55, .05, 1.95, .95), l_food=(2.05, .05, 2.45, .95),
             post5=(2.55, 1.65, 3.95, 2.10), postY=(2.55, 1.10, 3.95, 1.55), postK=(2.55, .55, 3.95, 1.0), blooms=(2.55, .05, 3.20, .47), sacks=(3.30, .05, 3.95, .47))


def tex_sign2():
    def paint():
        p, r = K.Painter("TEX_M5_More_Sign", 2048, 4.0, "#D9D2C2", tile=False, seed=811), np.random.default_rng(8)

        def bg(n, cols, k=5, horiz=True):
            fill(p, *CELLS[n], cols, n=k, horiz=horiz, over=1.03, jit=0.012, grain=0.035)

        def write(text, x, y, h, col, gap=1.14, vert=False, w=0.115):
            for i, ch in enumerate(text):
                ox, oy = (x, y - i * h * gap) if vert else (x + i * h * gap, y)
                for s_ in T.GLYPH[ch]:
                    P = np.asarray(s_, float) + r.normal(0, 0.006, (len(s_), 2))
                    d = P[1:] - P[:-1]
                    n = np.linalg.norm(d, axis=1)
                    q, ww = (P[1:] + P[:-1]) / 2 * h + [ox, oy], w * (0.72 if len(T.GLYPH[ch]) > 9 else 1.0) * h
                    for a in range(len(n)):
                        p.strokes(1, (n[a] * h + ww * 1.05,) * 2, (ww * 0.96, ww * 1.06), [col], xy=q[a:a + 1], ang=(math.atan2(d[a, 1], d[a, 0]), 0), flip=False, brush="flat", grain=0.02, jit=0.005, brk=(0.35, 0.6))
                    if len(n) > 1:
                        p.strokes(len(n) - 1, (ww * 0.98,) * 2, (ww * 0.98,) * 2, [col], xy=P[1:-1] * h + [ox, oy], brush="dab", jit=0.004, brk=(0.35, 0.6))

        def petals(x, y, d, col, heart="#F3CF68", n=5):
            for a in range(n):
                at(p, [(x + d * .27 * cos(a * TAU / n + .3), y + d * .27 * sin(a * TAU / n + .3))], d * .50, d * .33, col, a * TAU / n + .3, "leaf", flip=False)
            at(p, [(x, y)], d * .22, d * .22, heart, 0, "dab")

        def leaf(x, y, d, col):
            for k in (-1, 0, 1):
                at(p, [(x + k * d * .16, y + (d * .06 if k == 0 else 0))], d * .62, d * .20, col, pi / 2 - k * .62, "leaf", flip=False)

        def mount(x, y, w, h, body, snow="#F7F2E4"):
            for k in range(14):
                q = (k + 0.5) / 14
                at(p, [(x, y + q * h)], w * (1 - q) ** 1.25 + w * 0.10, h / 14 * 1.5, snow if q > 0.66 else body, 0, da=0.0, flip=bool(k % 2))

        def bowl(x, y, d, col, steam):
            for k in range(6):
                at(p, [(x, y - k * d * 0.075)], d * (1 - 0.10 * k - 0.02 * k * k), d * 0.10, col, 0, da=0.0)
            for dx in (-0.2, 0, 0.2):
                at(p, [(x + dx * d, y + d * 0.32)], d * 0.42, d * 0.07, steam, pi / 2 + 0.2, "line", da=0.05)

        fill(p, 0, 0, 4, 4, ["#D9D2C2", "#D2CBBA"], n=20, over=1.05)
        G, C = ["#5E7F54", "#577649", "#678A5C"], "#F4EEDC"                       # 茶铺：抹茶绿
        bg("tea", G); write("花茶堂", .62, 3.60, .29, C); leaf(.30, 3.75, .26, "#D8E2A8")
        bg("v_tea", G, 6); write("茶花", .105, 1.66, .29, C, 1.3, True); leaf(.25, 2.20, .28, "#D8E2A8")
        bg("l_tea", ["#F3EDDA", "#EFE7CF"], 5); write("茶", .10, .46, .30, "#577649", w=.13); leaf(.25, .26, .26, "#7FA05E")
        W, C = ["#6B4C36", "#61442F", "#755540"], "#F5EBD2"                       # 米店：深木牌
        bg("rice", W, 6); write("富士米店", 2.42, 3.60, .29, C)
        bg("v_rice", W, 6, False); write("米店", .605, 1.66, .29, C, 1.3, True); at(p, np.stack([.75 + r.normal(0, .07, 24), 2.18 + r.normal(0, .07, 24)], 1), .055, .024, C, .6, "leaf", da=.8)
        bg("l_rice", ["#F5EDD8", "#F0E6CC"], 5); write("米", .60, .40, .30, "#7A3A2C", w=.13)
        P_, C = ["#D98A92", "#D27F88", "#DF979D"], "#FCF5EA"                      # 花店：豆沙粉
        bg("flower", P_); write("青山花店", .42, 3.10, .29, C)
        for x, y in ((.20, 3.26), (1.82, 3.25)):
            petals(x, y, .22, C)
        bg("v_flower", ["#FBF3E6", "#F7ECDD"], 6); write("花店", 1.105, 1.66, .29, "#C66C78", 1.3, True); petals(1.25, 2.20, .28, "#DB8791")
        bg("l_flower", P_, 5); petals(1.25, .66, .30, C); petals(1.20, .30, .20, C); petals(1.33, .42, .14, C)
        Y, C = ["#C9943E", "#C08B36", "#D29E49"], "#FBF3E0"                       # 书铺：芥黄
        bg("book", Y); write("湖山堂", 2.70, 3.10, .29, C); mount(2.38, 3.13, .40, .22, "#6E5A3A", C)
        bg("v_book", Y, 6); write("湖山堂", 1.612, 2.08, .275, C, 1.24, True); mount(1.75, 1.12, .30, .18, "#6E5A3A", C)
        bg("l_book", ["#F5EDD8", "#F0E6CC"], 5); mount(1.75, .48, .32, .22, "#54788C"); write("堂", 1.63, .14, .24, "#8A5F22", w=.12)
        O, C = ["#D8743F", "#CF6A35", "#E08250"], "#FCF3E2"                       # 小食堂：橘
        bg("food", O); write("河口食堂", .46, 2.60, .29, C); bowl(.25, 2.755, .20, C, "#F6D3B4")
        bg("v_food", ["#FBF1DE", "#F6E9D0"], 6); write("食堂", 2.105, 1.66, .29, "#C75F2C", 1.3, True); bowl(2.25, 2.22, .26, "#C75F2C", "#E3A27E")
        bg("l_food", O, 5); bowl(2.25, .60, .28, C, "#F6D3B4"); write("食", 2.13, .14, .24, C, w=.12)
        B, C = ["#5A4636", "#513E2F", "#644F3E"], "#F6ECD4"                       # 山小屋与路牌：烧过的木板
        bg("lodge", B, 6); write("富士五合目", 2.36, 2.61, .28, C, 1.10); mount(2.20, 2.63, .24, .20, "#7C93A6")
        for n, t in (("post5", "五合目"), ("postY", "山中湖"), ("postK", "河口湖")):
            bg(n, B, 6); x0, y0 = CELLS[n][:2]; write(t, x0 + .20, y0 + .065, .31, C, 1.16, w=.13)
        fill(p, *CELLS["blooms"], ["#5F7F4A", "#6B8C54"], n=5, over=1.03)
        for k in range(70):
            petals(r.uniform(2.60, 3.15), r.uniform(.09, .43), r.uniform(.05, .085), ["#E8A0AE", "#F6EFE0", "#F0C75E", "#C986B0", "#E2705C"][k % 5])
        fill(p, *CELLS["sacks"], ["#8E7354", "#836A4C"], n=5, over=1.03)
        for k in range(4):
            x = 3.38 + k * .162
            fill(p, x - .055, .10, x + .055, .42, ["#EDE3C8", "#E5D9BB"], n=3, over=1.0); at(p, [(x, .27)], .08, .05, ["#B5523C", "#54788C"][k % 2], 0, "dab")
        return p.render()
    return K.tex("TEX_M5_More_Sign", paint)


# ============================================================================ 换招牌：m5_town 的店铺函数照旧跑，只把它要的那块画面换掉
SWAP, FLAG = {}, [False]
_uv, _put, _awn = T.sign_uv, T.Asm.put, T.awning


def sign_uv(n, *a, **k):
    if n in SWAP:
        T.SIGN["_"] = CELLS[SWAP[n]]
        FLAG[0] = True
        return _uv("_", *a, **k)
    return _uv(n, *a, **k)


def put(self, p, mat="trim", *a, **k):
    if FLAG[0]:
        FLAG[0], mat = False, {"sign": "sign2", "signlit": "signlit2"}.get(mat, mat)
    return _put(self, p, mat, *a, **k)


T.sign_uv, T.Asm.put = sign_uv, put
T.awning = lambda a, x0, x1, z, d, drop, cols, *r, **k: _awn(a, x0, x1, z, d, drop, SWAP.get("awning", cols), *r, **k)
T.LIT = T.LIT + ("sign2", "signlit2")


def mats():
    M = T.M = T.Mats()
    s = tex_sign2()
    for k, web in (("sign2", {}), ("signlit2", dict(tail=T.Mats.SELF))):
        M.put(k, K.mat_paint("MAT_M5_Town_" + k.capitalize(), *s, 4.0), np.ones(3), web)


# 名字、照哪家盖、配色、招牌、雨棚、改哪些尺寸、直接取图的两块布换成老图集里的哪一块
SHOPS = [
    ("ShopC", T.ShopA, "ShopA", dict(wall="#E6E2CF", low="#5F7358", roof="#5E6F72"), dict(shokudo="tea", v_shokudo="v_tea", menu="l_tea", awning=["#6E8F62", "#F1ECD9"]), {}, dict(noren="tea", v_hana="nobori"), "#5E7F54"),
    ("ShopD", T.ShopA, "ShopA", dict(wall="#D8C6A4", low="#5E4634", roof="#4F5660"), dict(shokudo="rice", v_shokudo="v_rice", menu="l_rice", awning=["#40566E", "#E9E2CF"]), dict(z=3.95, tan=0.52), dict(noren="crest", nobori="tea"), "#6B4C36"),
    ("ShopE", T.ShopB, "ShopB", dict(wall="#EFE3D8", low="#C98A86", roof="#9AA79E"), dict(shoten="flower", v_shoten="v_flower", v_hana="l_flower", fruit="blooms", goods="blooms", awning=["#D98A92", "#F6EDE2"]), dict(zf=7.15), dict(nobori="v_hana"), "#D98A92"),
    ("ShopF", T.ShopB, "ShopB", dict(wall="#D9CDAE", low="#A9793E", roof="#8A8F86"), dict(shoten="book", v_shoten="v_book", v_hana="l_book", awning=["#C9943E", "#F2E8CF"]), dict(z=6.35, zf=7.75), dict(), "#C9943E"),
    ("ShopG", T.ShopB, "ShopB", dict(wall="#C9D3D2", low="#B7603F", roof="#7F8F92"), dict(shoten="food", v_shoten="v_food", v_hana="l_food", awning=["#D8743F", "#F5EAD3"]), dict(zf=7.30), dict(nobori="v_shokudo"), "#D8743F"),
]


class theme:
    """在 with 里盖出来的店用这一套招牌和布。"""

    def __init__(self, swap, cloth):
        self.swap, self.cloth = swap, cloth

    def __enter__(self):
        SWAP.update(self.swap)
        self.old = dict(T.SIGN)
        for k, v in self.cloth.items():
            T.SIGN[k] = self.old[v]

    def __exit__(self, *_):
        SWAP.clear()
        T.SIGN.clear()
        T.SIGN.update(self.old)


def jshops(coll):
    for i, (n, fn, base, pal, swap, dim, cloth, _) in enumerate(SHOPS):
        a, pos, w = T.Asm(n, 211 + 9 * i), (i * 11.0, 0, 0), T.warper(311 + i, 0.007, 0.045)
        with theme(swap, cloth):
            cols, walks = fn(a, {**T.DIM[base], **dim}, pal)
        ob = a.done(coll, pos, w)
        for j, q in enumerate(cols):
            T.put_col(coll, n, j + 1, pos, *q)
        for j, q in enumerate(walks):
            T.put_walk(coll, n, j + 1, pos, q, w)
        print("  %-8s 三角 %5d" % (n, a.tris), flush=True)


def jshops_far(coll):
    mat = T.far_mat()
    for i, (n, fn, base, pal, swap, dim, cloth, sign) in enumerate(SHOPS):
        f = T.far_shape(base, {**T.DIM[base], **dim}, pal)
        for old, new in (("#DDA38F" if base == "ShopA" else "#A3BFB6", swap["awning"][0]), ("#DDCFB0" if base == "ShopA" else "#5D8E96", sign), ("#4F8A93", sign)):
            o, v = K.to_lin(old), T.tone(new, 1.08 if old in ("#DDA38F", "#A3BFB6") else 1.0)
            f.c = [K.to_lin(v) if np.allclose(c, o, atol=1e-4) else c for c in f.c]
        f.done(n + "_far", coll, (i * 11.0, 0, 0), T.warper(311 + i, 0.007, 0.045), mat)


# ============================================================================ 行人
def Lodge(a):
    """山小屋：石脚、焦褐木板墙、陡坡板岩顶压着横木，二层一整条阳台；正面挂“富士五合目”。13 × 8。"""
    x0, x1, y0, y1, zf, z, tan, ov, ox = -6.5, 6.5, -3.8, 3.8, 3.05, 5.35, 0.72, 0.95, 0.9
    WOOD, DARKW, WHITE = "#8C6A4C", "#5E4634", "#E9E1CC"
    S_, top = T.sides(x0, x1, y0, y1), z + ov * tan - 0.15
    T.plinth(a, x0, x1, y0, y1, 0.62, "#8D8A88", 0.16)
    F = [dict(x=0.9, z=1.15, w=2.0, h=1.35, cell="warm", lit=True, frame=DARKW, panes=2), dict(kind="lattice", x=3.9, w=2.1, z=0.62, h=2.1, col=DARKW, cell="diner"), dict(x=6.9, z=1.15, w=2.2, h=1.35, cell="diner", lit=True, frame=DARKW, panes=2),
         dict(x=9.9, z=1.15, w=2.0, h=1.35, cell="shop", lit=True, frame=DARKW, panes=2)]
    U = [dict(x=v, z=3.75, w=1.5, h=1.35, cell=c, lit=i % 2 == 0, frame=DARKW, panes=2) for i, (v, c) in enumerate(((0.8, "drape"), (3.3, "warm"), (5.75, "lace"), (8.2, "warm"), (10.7, "drape")))]
    for k, lo, hi in (("F", F, U), ("B", [dict(x=2.0, z=1.4, w=1.6, h=1.0), dict(x=6.0, z=1.4, w=1.6, h=1.0), dict(x=9.6, z=1.4, w=1.6, h=1.0)], [dict(x=v, z=3.85, w=1.4, h=1.1, frame=DARKW) for v in (1.4, 5.8, 10.0)]),
                      ("R", [dict(x=1.4, z=1.4, w=1.5, h=1.1), dict(x=4.8, z=1.4, w=1.5, h=1.1)], [dict(x=1.4, z=3.85, w=1.4, h=1.1, frame=DARKW), dict(x=4.7, z=3.85, w=1.4, h=1.1, frame=DARKW)]),
                      ("L", [dict(kind="door", x=1.2, z=0.62, h=2.0, col=DARKW), dict(x=4.4, z=1.4, w=1.5, h=1.1)], [dict(x=1.4, z=3.85, w=1.4, h=1.1, frame=DARKW), dict(x=4.7, z=3.85, w=1.4, h=1.1, frame=DARKW)])):
        T.face(a, S_[k], 0.55, zf, WHITE, lo, dirt=False)
        T.face(a, S_[k], zf, top, WOOD, hi, dirt=False)
        with a.at(*S_[k][:2]):
            hole = [(i["x"] - .1, i["z"] - .1, i.get("w", .95) + .2, i["h"] + .2) for i in hi]
            T.siding(a, S_[k][2], zf + .06, top, WOOD, hole, 0.24)
            T.beam(a, (0, -.05, zf), (S_[k][2], -.05, zf), .12, .24, "wood", DARKW, segs=3)
            if k in "RL":
                T.gable(a, y1 - y0, top, tan, WOOD)
                for h in (0.9, 1.8):
                    T.beam(a, (h / tan * 1.0 + .1, -.03, top + h), (y1 - y0 - h / tan - .1, -.03, top + h), .05, .13, "wood", DARKW, segs=2)
    T.corners(a, x0, x1, y0, y1, .55, top, DARKW, .20, "wood")
    zr = T.gable_roof(a, x0, x1, y0, y1, ov, ox, z, tan, "#56616A", nu=10, board=DARKW, soff="#B79A76", gutter=None)
    for s, o in ((-1, y0 - ov), (1, y1 + ov)):                                        # 屋面压雪的横木
        for q in (.24, .52, .80):
            d = q * (y1 + ov)
            T.beam(a, (x0 - ox + .2, o - s * d, z + d * tan + .16), (x1 + ox - .2, o - s * d, z + d * tan + .16), .13, .13, "wood", "#7A5C42", segs=4)
            for u in np.arange(x0, x1 + .1, 2.6):
                a.put(K.stone(a.rng, .34, .26, .22).move(u + a.rng.uniform(-.4, .4), o - s * (d - .20), z + (d - .20) * tan + .20), "trim", "#77777B", .06)
    with a.at((x0, y0, 0)):
        T.balcony(a, 0.3, 12.4, zf + .10, 1.25, 1.0, WOOD, DARKW, bars=False, slabc=DARKW, t=.2)
        for u in (.4, 3.4, 6.5, 9.6, 12.6):
            T.beam(a, (u, -1.15, .1), (u, -1.15, zf - .1), .18, .18, "wood", DARKW, up=(0, 1, 0), segs=2)
        T.beam(a, (3.3, -1.36, 3.66), (9.7, -1.36, 3.66), .10, 1.16, "wood", DARKW, segs=2, bevel=.02)
        SWAP["_l"] = "lodge"
        T.picture(a, "_l", 3.42, 9.58, 3.14, 4.18, -1.42, "signlit")
        SWAP.pop("_l")
        a.put(T.cbox(a.rng, 3.4, 6.5, -1.9, 0, .0, .30, .03), "trim", "#9A9692", .02)
        a.put(T.cbox(a.rng, 3.7, 6.2, -1.45, 0, .28, .58, .03), "trim", "#A29E99", .02)
        for u, pic in ((7.2, "goods"), (8.0, "fruit"), (8.8, "goods"), (10.2, "fruit"), (11.0, "goods")):
            T.crate(a, u, -.75, .32, .72, .5, .24, pic, "#8E7354", 0, .14)
            T.crate(a, u, -.72, 0, .6, .4, .32, None, "#6B543E")
    T.lightbox(a, x0 + 3.0, y0 - 2.0, "v_shokudo", yaw=-.3)
    T.banner(a, x0 + 6.9, y0 - 2.1, "nobori")
    a.put(K.lathe([(.26, zr - 1.2), (.24, zr + .9), (.34, zr + .95), (.34, zr + 1.08), (.20, zr + 1.10)], 12).move(3.6, 1.5, 0), "trim", "#8D8A88", .02)
    return [(x0, x1, y0, y1, 0, z + .2), (x0 + .2, x0 + .6, y0 - 1.3, y0 - 1.0, 0, 3), (x1 - .2, x1 + .2, y0 - 1.3, y0 - 1.0, 0, 3)], \
        [T.gable_walk(x0, x1, y0, y1, ov, ox, z, tan, .2), T.flat_walk(x0 + 3.4, x0 + 6.5, y0 - 1.9, y0, .30), T.flat_walk(x0 + 3.7, x0 + 6.2, y0 - 1.45, y0, .58)], dict(smoke=(3.6, 1.5, zr + 1.2))


def post(a, cell):
    """两根圆木夹一块牌，顶上小披檐。"""
    for x in (-1.0, 1.0):
        T.rod(a, [(x, 0, -.4), (x + .01, 0, 1.2), (x, 0, 2.35)], .085, "wood", "#6B4C36", 8, True)
    a.put(T.cbox(a.rng, -1.22, 1.22, -.07, .05, 1.10, 1.96, .025), "wood", "#5A4636", .03)
    SWAP["_p"] = cell
    T.picture(a, "_p", -1.14, 1.14, 1.17, 1.89, -.078, "signlit")
    SWAP.pop("_p")
    for s in (-1, 1):
        a.put(T.slab([(-1.45, s * .42, 2.24), (1.45, s * .42, 2.24), (1.45, 0, 2.50), (-1.45, 0, 2.50)] if s < 0 else [(1.45, .42, 2.24), (-1.45, .42, 2.24), (-1.45, 0, 2.50), (1.45, 0, 2.50)], .06), "wood", "#7A5C42", .03)
    for i in range(7):
        a.put(K.stone(a.rng, .30, .26, .22).move((-1, 1)[i % 2] + a.rng.uniform(-.28, .28), a.rng.uniform(-.24, .24), .06), "trim", "#8D8A88", .08)
    return [(-1.2, 1.2, -.15, .15, 0, 2.4)], [], {}


def Cairn(a):
    """登山口的石堆。"""
    z = 0.0
    for i, (r, h) in enumerate(((.62, .34), (.50, .30), (.40, .27), (.30, .24), (.21, .20), (.13, .16))):
        for j in range(5 if i < 2 else 3 if i < 4 else 1):
            q = j / (5 if i < 2 else 3 if i < 4 else 1) * TAU + i
            d = r * .55 if i < 4 else 0
            a.put(K.stone(a.rng, r * 1.05, r * .95, h * 1.15).turn(0, 0, a.rng.uniform(0, 6)).move(cos(q) * d, sin(q) * d, z + h * .5), "trim", ("#77747A", "#8A7F7C", "#6C6A70")[(i + j) % 3], .07)
        z += h * .86
    return [(-.6, .6, -.6, .6, 0, 1.2)], [], {}


def Bus(a):
    """观光巴士：8.6 × 2.3 × 3.0，奶油色车身加一道青绿腰线。"""
    W, c, r = 2.30, "#EFE6CF", a.rng
    t = lambda z: 1 - .055 * max(0.0, z - 1.5)
    ar = [(-2.75, .52, .46), (2.35, .52, .46)]
    P = [(-4.20, .42)] + T.arch(*ar[0]) + T.arch(*ar[1]) + [(4.26, .42), (4.30, .9), (4.28, 2.5), (4.14, 2.92), (3.9, 3.02), (-3.72, 3.02), (-4.06, 2.86), (-4.22, 1.55), (-4.30, .95), (-4.28, .6)]
    T.hull(a, P, W, .10, c, tumble=t, arches=ar)
    T.flank(a, [(-4.24, .98), (4.28, .98), (4.28, 1.24), (-4.23, 1.24)], W, "trim", "#4F9088", t, .008)
    T.flank(a, [(-4.23, 1.28), (4.28, 1.28), (4.28, 1.33), (-4.23, 1.33)], W, "trim", "#D8743F", t, .008)
    T.screen(a, (-4.245, 1.42), (-4.075, 2.72), 1.02, .96)
    T.screen(a, (4.315, 1.66), (4.24, 2.56), .92, .88, back=True)
    for y in (-3.05, -1.95, -.85, .25, 1.35, 2.45):
        T.flank(a, [(y, 1.55), (y + .98, 1.55), (y + .98, 2.52), (y, 2.52)], W, "glass" if y in (-1.95, .25, 1.35) else "pane", tumble=t, cell="lace" if y in (-1.95, 1.35) else "sky")
    T.flank(a, [(-3.92, .60), (-3.22, .60), (-3.22, 2.52), (-3.86, 2.52)], W, "pane", tumble=t, d=.012)
    for y0, y1 in ((-4.40, -4.24), (4.26, 4.40)):
        a.put(T.cbox(r, -W / 2 + .04, W / 2 - .04, y0, y1, .42, .74, .04), "trim", "#C6C8C0", 0)
    T.lamps(a, W, -4.295, .84, .30, .20)
    T.lamps(a, W, 4.31, .84, .18, .34, "tail", True)
    a.put(T.cbox(r, -.72, .72, -4.18, -4.06, 2.76, 2.98, .02), "trim", "#4B4D4E", 0)
    SWAP["_b"] = "post5"
    T.picture(a, "_b", -.66, .66, 2.78, 2.965, -4.19, "signlit")
    SWAP.pop("_b")
    T.mirrors(a, W, -3.95, 1.95)
    a.put(T.box(-W / 2 + .2, W / 2 - .2, -4.1, 4.1, .32, .62, "t"), "trim", "#4B4D4E", 0)
    for x in (-W / 2 + .16, W / 2 - .16):
        for y, _, _ in ar:
            T.wheel(a, x, y, .46, .26, n=14)
    a.put(T.cbox(r, -.7, .7, -.6, 1.2, 3.02, 3.18, .05), "trim", "#D8D3C4", 0)
    return [(-W / 2, W / 2, -4.35, 4.35, 0, 3.0)], [T.flat_walk(-W / 2, W / 2, -4.0, 4.1, 3.05)], {}


def station(coll):
    for i, (n, fn, x, y) in enumerate((("Lodge", Lodge, 0, 0), ("Post5", lambda a: post(a, "post5"), 12, 0), ("PostY", lambda a: post(a, "postY"), 16, 0), ("PostK", lambda a: post(a, "postK"), 20, 0), ("Cairn", Cairn, 24, 0), ("Bus", Bus, 29, 0))):
        a = T.Asm(n, 801 + 7 * i)
        cols, walks, marks = fn(a)
        ob = a.done(coll, (x, y, 0), T.warper(850 + i, .004, .03) if n == "Lodge" else None)
        for j, q in enumerate(cols):
            T.put_col(coll, n, j + 1, (x, y, 0), *q)
        for j, q in enumerate(walks):
            T.put_walk(coll, n, j + 1, (x, y, 0), q)
        for k, p in marks.items():
            T.mark(coll, "%s_%s" % (k, n), A3(x, y, 0) + p)
        print("  %-8s 三角 %5d" % (n, a.tris), flush=True)


BUILD = dict(jshops=jshops, jshops_far=jshops_far, station=station)


def main():
    out = os.environ.get("M5_SHOOT")
    for n in [q for q in K.argv() if not q.startswith("-")] or list(BUILD):
        K.stage(floor="#6BAC27" if out else None)
        for m in [m for m in bpy.data.materials if m.name.startswith("MAT_M5_Town_")]:
            bpy.data.materials.remove(m)
        mats()
        coll = K.ensure_coll("AST_M5_" + n)
        print("【%s】" % n, flush=True)
        BUILD[n](coll)
        X.export(n, coll)
        if out:
            os.makedirs(out, exist_ok=True)
            for ob in coll.objects:
                ob.hide_render = ob.name.startswith(("COL_", "WALK_"))
            V = dict(jshops=((22, -34, 9), (22, 0, 3), 36), jshops_far=((22, -34, 9), (22, 0, 3), 36), station=((13, -26, 7), (13, 0, 2.6), 30))[n]
            K.shoot("%s/%s.png" % (out, n), *V, (1500, 700), 24)
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
